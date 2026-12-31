"""판정표 5부 — ⑤ 상품이름 묶기(D-501 ③⑤ · T-234 단계 2).

기대(원장 D-501 ①②③ · D-241 ③ · 통제 시작문 T-234 ⓐⓑⓒ):
  층 = 확정 `상품이름_판정.json`(읽기만 · 해시 그대로 · 확정 등록상품은 묻지 않음) → 규칙 없음(D-501 ③ 상품이름 = AI만) →
  AI = 월 정산서 '상품명 판정 후보'(판정 없는 등록상품)만 계정마다 · 답 = 기존 줄 이름 / 자기 지금 표시(혼자) / 다른 후보의 지금 표시(같이 묶음) ·
  2번 같음만 보관소(`판정_자동\\상품이름.json`) · 다름 = 기록 안 함 · 짝이 판정 못 받음 = 그 묶음 전체 기록 안 함(다음 실행에서 같이)
  보관소 없음 = 판정표가 확정과 똑같음 · 기록되면 그 계정만 다시 만듦(월 자료 중복 없음) · 배치·손 실행 모두 AI(D-504) · 끔 = opts judge_ai False
실 API 호출 없음(가짜 ask).

    python tools/verify_judge_part5.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # 게이트(파이프 cp949)에서 ✓ 출력 오류 방지
except AttributeError:
    pass

from coupang_analytics import judge_core as JC  # noqa: E402
from coupang_analytics import judge_names as JNM  # noqa: E402
from coupang_analytics import settlement_consignor_month as CM  # noqa: E402
from coupang_analytics import settlement_consignor_month_names as NM  # noqa: E402
from coupang_analytics import settlement_consignor_month_out as OUT  # noqa: E402
from coupang_analytics import statement_jobs_consignor as JOB  # noqa: E402

AID = "ga1"
FIXED = {"_설명": "시험", AID: [{"표시 이름": "보냉백 BG001", "등록상품ID": ["101", "102"], "판정": "합침", "근거": "확정 근거"}]}
NAMES = {"101": "보냉백 BG001", "102": "보냉백 BG001", "103": "보냉백 BG001 로켓", "104": "텀블러 500", "105": "텀블러 500ml",
         "106": "우산", "107": "모자", "108": "모자 B"}


def ok(msg: str) -> None:
    print("  ✓", msg)


def _inputs() -> Path:
    d = Path(tempfile.mkdtemp()) / "입력"
    d.mkdir()
    for n, body in ((CM.NAMES_FILE, FIXED), (CM.ADDED_FILE, {})):
        (d / n).write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
    return d


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _cand(pid: str) -> dict:
    return {"등록상품ID": pid, "알려진 이름": {"정산집계 상품별 월별": [NAMES[pid]], "상품조회": None},
            "판매분석 옵션(VID·구분·상품·옵션 이름)": [{"상품": NAMES[pid], "옵션": "1개"}]}


def _label(pid: str) -> str:
    return JNM.own_label(NAMES, pid)


def _ask(pick, calls: list):
    """가짜 ask — 질문 줄의 등록상품ID 로 pick(pid, 몇 번째 호출) → 고른 줄 이름(실 API 없음)."""
    def ask(system: str, user: str) -> dict:
        calls.append((system, user))
        items = []
        for line in user.splitlines():
            m = re.match(r"L\d+: id=(\S+) · 등록상품ID (\d+) ·", line)
            if m:
                items.append({"id": m.group(1), "verdict": pick(m.group(2), len(calls)), "reason": f"가짜 {m.group(2)}"})
        return {"items": items}
    return ask


def _pick(pid: str, n: int) -> str:
    return {"103": "보냉백 BG001", "104": _label("105"), "105": _label("105"), "106": _label("106"),
            "107": _label("107") if n % 2 else _label("106"), "108": _label("107")}.get(pid, "")


def test_no_store_same() -> None:
    d = _inputs()
    j = CM.load_judge(inputs=d)
    assert j.names == {AID: FIXED[AID]} and j.names_fixed == j.names
    assert not JC.auto_dir(d).exists()
    ok("보관소 없음 = 판정표가 확정과 똑같음(지금 결과 그대로)")


def test_judge_account_layers() -> None:
    d = _inputs()
    sha = _sha(d / CM.NAMES_FILE)
    fixed = CM.load_judge(inputs=d).names_fixed
    store = JNM.store_for(d, fixed)
    calls: list = []
    logs: list = []
    cands = {p: _cand(p) for p in ("101", "103", "104", "105", "106", "107", "108")}
    put = JNM.judge_account(store, AID, fixed[AID], cands, NAMES, _ask(_pick, calls), logs.append)
    assert len(calls) == 2, "2번 물음"
    system, user = calls[0]
    assert "101" not in user and "- 보냉백 BG001" in system and f"- {_label('108')}" in system, "확정 상품은 안 묻고 답 목록 = 기존 줄 + 후보 표시"
    got = {k.split("|")[1]: v["값"] for k, v in store.auto.items()}
    assert got == {"103": "보냉백 BG001", "104": _label("105"), "105": _label("105"), "106": _label("106")}, got
    assert put == 4 and all(v["단계"] == JC.AI for v in store.auto.values())
    assert any("107 판정 없음 — AI 2번 답 다름" in x for x in logs) and any("108 판정 없음 — 묶을 짝" in x for x in logs)
    assert _sha(d / CM.NAMES_FILE) == sha, "확정 json 안 고침"
    again = JNM.judge_account(store, AID, fixed[AID], cands, NAMES, _ask(_pick, calls), logs.append)
    assert again == 0 and len(calls) == 4, "다음 실행 = 기록 안 된 107·108 만 다시 물음"
    assert "103" not in calls[-1][1] and "107" in calls[-1][1]
    ok("확정 잠금·2번 같음만 기록·다름(107)·짝 판정 없음(108) = 기록 안 함 · 다음 실행에서 그것만 다시 · 확정 해시 그대로")


def test_merged_and_lines() -> None:
    d = _inputs()
    fixed = CM.load_judge(inputs=d).names_fixed
    store = JNM.store_for(d, fixed)
    JNM.judge_account(store, AID, fixed[AID], {p: _cand(p) for p in ("103", "104", "105", "106")}, NAMES, _ask(_pick, []), print)
    j = CM.load_judge(inputs=d)
    assert j.names_fixed == {AID: FIXED[AID]}, "확정 층은 그대로"
    g = {x["표시 이름"]: x for x in j.names[AID]}
    assert g["보냉백 BG001"]["등록상품ID"] == ["101", "102", "103"] and g["보냉백 BG001"]["AI 덧붙임"] == {"103": "가짜 103"}
    assert g[_label("105")]["등록상품ID"] == ["104", "105"] and g[_label("105")]["단계"] == JC.AI and g[_label("105")]["판정"] == "합침"
    assert g[_label("106")]["판정"] == "혼자"
    st = SimpleNamespace(aid=AID, judge=j, j=[], names=NAMES, missing={})
    real = NM.candidate
    NM.candidate = lambda _st, p: _cand(p)
    try:
        groups = NM.name_groups(st, ["101", "103", "104", "105", "106"])
    finally:
        NM.candidate = real
    assert set(st.ai_kept) == {"103", "104", "105", "106"}, st.ai_kept      # 보관소 AI 상품 = 근거 원문(지문 대조 · 확정 101 없음)
    assert groups == {"보냉백 BG001": ["101", "103"], _label("105"): ["104", "105"], _label("106"): ["106"]}, groups
    assert not any("판정 없음" in x for x in st.j)
    st.ext_used, st.added = set(), []
    lines = OUT._judge_tables(st)
    assert any("(Claude 판정): '보냉백 BG001'" in x and "103 = 앱 AI 판정(D-501)으로 덧붙임 — 가짜 103" in x for x in lines), lines
    assert any(x.startswith(f"상품 이름 합침(앱 AI 판정 · D-501): '{_label('105')}' = 104, 105") for x in lines), lines
    ok("합친 판정표 = 확정 묶음에 덧붙임('AI 덧붙임') + 새 AI 묶음 · 상품 줄 묶음·판단 줄 단계 표시(확정 = Claude 판정 · AI = 앱 AI 판정)")


def test_kept_basis() -> None:
    """R321 · D-098 ① — 보관소 AI 상품의 근거(월 자료 '상품명 AI 판정 근거')가 같으면 안 물음 · 바뀌면 다시 물음 · 못 하면 지움."""
    d = _inputs()
    fixed = CM.load_judge(inputs=d).names_fixed
    store = JNM.store_for(d, fixed)
    JNM.judge_account(store, AID, fixed[AID], {"103": _cand("103")}, NAMES, _ask(_pick, []), print)
    assert store.auto[f"{AID}|103"]["지문"]
    assert JNM.todo(store, AID, {}, NAMES, {"103": _cand("103")}) == ({}, {}), "근거 같음 = 안 물음"
    moved = {**_cand("103"), "알려진 이름": {"정산집계 상품별 월별": ["다른 이름 상품"], "상품조회": None}}
    asks, stale = JNM.todo(store, AID, {}, NAMES, {"103": moved})
    assert set(asks) == {"103"} and set(stale) == {f"{AID}|103"}
    calls: list = []
    JNM.judge_account(store, AID, fixed[AID], {}, NAMES, _ask(_pick, calls), print, {"103": moved})
    assert len(calls) == 2 and "다른 이름 상품" in calls[0][1] and not store.stale(f"{AID}|103", stale[f"{AID}|103"]), "다시 물어 새 지문"
    moved2 = {**_cand("103"), "알려진 이름": {"정산집계 상품별 월별": ["또 다른 이름"], "상품조회": None}}

    def broken(system: str, user: str) -> dict:
        raise TimeoutError("응답 없음")
    logs: list = []
    assert JNM.judge_account(store, AID, fixed[AID], {}, NAMES, broken, logs.append, {"103": moved2}) == 1
    assert f"{AID}|103" not in store.auto and any("근거 바뀜" in x for x in logs), logs
    assert f"{AID}|103" not in json.loads((JC.auto_dir(d) / f"{JNM.TABLE}.json").read_text(encoding="utf-8"))["판정"]
    assert not (d / JC.AUTO_DIR).exists(), "입력 폴더 그대로"
    ok("보관소 AI 상품 = 근거 같음 안 물음 · 바뀜 = 다시 물어 새 지문 · 다시 못 함 = 지움(로그 · 옛 값 안 씀) · 입력 폴더 그대로")


def test_hook_and_rebuild() -> None:
    assert JOB.names_hook(SimpleNamespace(inputs=Path(".")), {"judge_ai": False}, print) is None, "끔(judge_ai False) = AI 안 부름(D-504)"
    d = _inputs()
    calls: list = []
    hook = JOB.names_hook(SimpleNamespace(inputs=d), {"judge_ask": _ask(_pick, calls)}, print)
    src = {"aid": AID, "prows": [{"월(매출인식)": "2026-11", "등록상품ID": p, "상품명": n} for p, n in NAMES.items()], "inventory": {}}
    seen: list = []

    def fake_month(_ctx, s, m, judge):
        miss = {p: _cand(p) for p in ("103", "106") if not any(p in g["등록상품ID"] for g in judge.names.get(AID, []))}
        seen.append((m, len(miss)))
        return {"settle_amount": 1000, "pending_total": 0, "checks": [], "_근거": {"상품명 판정 후보": miss} if miss else {}}
    keep = (JOB._sources, JOB.account_months, JOB.CM.build_month, JOB.statement_failures)
    try:
        JOB._sources, JOB.account_months = (lambda _c, _a: [src]), (lambda _s, _m: ["2026-11", "2026-12"])
        JOB.CM.build_month, JOB.statement_failures = fake_month, (lambda _d: [])
        logs: list = []
        out, failed = JOB.build_all(None, ["가-사업자-ga1"], "", CM.load_judge(inputs=d), log=logs.append, empty=[], names_ai=hook)
    finally:
        JOB._sources, JOB.account_months, JOB.CM.build_month, JOB.statement_failures = keep
    assert [(r["month"], bool(r["data"]["_근거"])) for r in out] == [("2026-11", False), ("2026-12", False)], out
    assert seen == [("2026-11", 2), ("2026-12", 2), ("2026-11", 0), ("2026-12", 0)] and not failed and len(calls) == 2
    assert any("다시 만듦" in x for x in logs)
    assert json.loads((JC.auto_dir(d) / f"{JNM.TABLE}.json").read_text(encoding="utf-8"))["판정"][f"{AID}|103"]["값"] == "보냉백 BG001"
    ok("배치 꼴 = 후보 있는 계정만 물음(2번) → 기록되면 그 계정만 새 판정표로 다시 만듦(월 자료 중복 없음) · 끔 = 안 부름(D-504)")


def test_hook_failure_keeps() -> None:
    d = _inputs()

    def broken(system: str, user: str) -> dict:
        raise TimeoutError("응답 없음")
    logs: list = []
    hook = JOB.names_hook(SimpleNamespace(inputs=d), {"judge_ask": broken}, logs.append)
    res = [{"data": {"_근거": {"상품명 판정 후보": {"103": _cand("103")}}}}]
    assert hook([{"aid": AID, "prows": [], "inventory": {}}], res, CM.load_judge(inputs=d)) is None
    assert any("그날 판정 없음" in x for x in logs) and not JC.auto_dir(d).exists()
    ok("AI 호출 실패 = 기록 없음 · 사유 로그 · 그 계정 그대로(판정 없는 상품 = 혼자 한 줄)")


def main() -> int:
    test_no_store_same()
    test_judge_account_layers()
    test_merged_and_lines()
    test_kept_basis()
    test_hook_and_rebuild()
    test_hook_failure_keeps()
    print("판정표 5부(상품이름) 오프라인 검증 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
