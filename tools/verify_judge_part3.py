"""판정표 3부 — ③ 가전(D-501 · T-234 단계 2).

기대(원장 D-501 ①②④ · D-161 · D-309 ③ · 통제 시작문 T-234 ⓐⓑⓒ):
  층 = 확정 `svc_digital_judge.json`(읽기만 · 해시 그대로 · 확정 우선) → 규칙 = 요율 거름(가전 요율 밖 = 일반 · 지금 코드) →
  AI = 가전 요율인데 판정 빈 등록상품만 · 2번 같음만 보관소(`판정_자동\\가전.json`) · 다름 = 기록 안 함(그 상품 = 구분 모름 그대로)
  보관소 없음 = 합친 판정이 확정과 똑같음(지금 결과 그대로) · AI = 배치·손 실행 모두 켬(D-504) · opts judge_ai False = 끔(소유자 검증 지시) · 키는 물을 상품 있을 때만
실 API 호출 없음(가짜 ask).

    python tools/verify_judge_part3.py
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
from coupang_analytics import judge_digital as JD  # noqa: E402
from coupang_analytics import settlement_statement_context as CTX  # noqa: E402
from coupang_analytics import statement_jobs_consignor as JOB  # noqa: E402

FIXED = {"111": {"가전": True, "요율": 7.8, "상품명": "전동 마사지기", "근거": "확정"},
         "222": {"가전": False, "요율": 7.8, "상품명": "괄사", "근거": "확정"}}


def ok(msg: str) -> None:
    print("  ✓", msg)


def _ask(verdict_of, calls: list | None = None):
    """가짜 ask — 질문 줄의 상품명으로 판정(실 API 없음)."""
    def ask(system: str, user: str) -> dict:
        if calls is not None:
            calls.append(user)
        items = []
        for line in user.splitlines():
            m = re.match(r"L\d+: id=(\S+) · 상품명 '(.*)' ·", line)
            if m:
                items.append({"id": m.group(1), "verdict": verdict_of(m.group(2), len(calls or [])), "reason": "가짜"})
        return {"items": items}
    return ask


def _inputs() -> Path:
    d = Path(tempfile.mkdtemp()) / "입력"
    d.mkdir()
    (d / "svc_digital_judge.json").write_text(json.dumps(FIXED, ensure_ascii=False), encoding="utf-8")
    return d


STATS = {"상품별 월별": (["계정", "등록상품ID", "상품명"],
                        [["가-x1", "333", "USB 충전 손난로"], ["가-x1", "444", "실리콘 깔창"], ["나-x2", "555", "흔들 전기 램프"]])}
WING = {"w1": ("가-x1", [("111", 7.8), ("333", 7.8), ("444", 7.8), ("666", 10.8)]), "w2": ("나-x2", [("555", 6.4)])}


class _Patch:
    """정산 파일·윙 요율·정산집계 읽기를 가짜로(실 자료 없이 `judge_digital_ai`·`unjudged` 를 돌림)."""

    def __init__(self):
        self.stats_read = 0

    def __enter__(self):
        self.old = (CTX.settle_files, CTX.RF.wing_rates, CTX.SRC.read_stats)
        CTX.settle_files = lambda base: [(Path(k), SimpleNamespace(channel=CTX.SF.CH_WING, account=acc)) for k, (acc, _r) in WING.items()]
        CTX.RF.wing_rates = lambda p: WING[p.name][1]

        def stats(_p):
            self.stats_read += 1
            return {"data": STATS}
        CTX.SRC.read_stats = stats
        return self

    def __exit__(self, *_):
        CTX.settle_files, CTX.RF.wing_rates, CTX.SRC.read_stats = self.old


def _args(d: Path, only: tuple = ()) -> CTX.StatementArgs:
    return CTX.StatementArgs(out=d / "o", managed_output=d, settle_dir=d, stats=d / "s.xlsx", basis="2026-12-01", inputs=d,
                             issued="2026-12-01", only=only)


def test_merged_no_store_same() -> None:
    d = _inputs()
    fixed = json.loads((d / "svc_digital_judge.json").read_text(encoding="utf-8"))
    store, m = JD.merged(d, fixed)
    assert m == fixed and not store.auto
    ok("보관소 없음 = 합친 판정이 확정 json 과 똑같음(지금 결과 그대로)")


def test_judge_ai_layers() -> None:
    d = _inputs()
    h0 = hashlib.sha256((d / "svc_digital_judge.json").read_bytes()).hexdigest()
    fixed = json.loads((d / "svc_digital_judge.json").read_text(encoding="utf-8"))
    store, m = JD.merged(d, fixed)
    names = {"333": "USB 충전 손난로", "444": "실리콘 깔창", "555": "흔들 전기 램프"}
    calls: list = []
    differ = _ask(lambda n, k: ("가전" if "충전" in n else "일반") if "램프" not in n else ("가전" if k == 1 else "일반"), calls)
    got = JD.judge(store, m, {"333": 7.8, "444": 7.8, "555": 6.4}, names, lambda: differ, lambda s: None)
    assert got == {"333": True, "444": False} and len(calls) == 2
    assert m["333"] == {"가전": True, "근거": "가짜", "단계": JC.AI} and "555" not in m
    saved = json.loads(store.path.read_text(encoding="utf-8"))["판정"]
    assert set(saved) == {"333", "444"} and saved["444"]["값"] == "일반" and saved["333"]["단계"] == JC.AI
    assert hashlib.sha256((d / "svc_digital_judge.json").read_bytes()).hexdigest() == h0
    ok("AI 2번 같음만 보관소 · 다름(555) = 기록 안 함 · 확정 json 해시 그대로")
    store2, m2 = JD.merged(d, fixed)
    assert m2["333"]["가전"] is True and m2["444"]["가전"] is False and m2["111"] == FIXED["111"]
    fixed2 = {**fixed, "333": {"가전": False, "요율": 7.8, "상품명": "USB 충전 손난로", "근거": "사람 확정"}}
    _s3, m3 = JD.merged(d, fixed2)
    assert m3["333"]["가전"] is False and "단계" not in m3["333"]
    ok("다음 실행 = 보관소 AI 판정 합쳐 읽음 · 뒤에 확정에 생긴 키 = 확정 우선")
    made: list = []
    JD.judge(store2, m2, {}, names, lambda: made.append(1), lambda s: None)
    assert made == []
    ok("물을 상품 없음 = ask(키 읽기) 안 만듦")


def test_ai_stage_then_load_merges() -> None:
    d = _inputs()
    with _Patch() as pt:
        calls: list = []
        got = CTX.judge_digital_ai(_args(d), lambda: _ask(lambda n, k: "가전" if "충전" in n else "일반", calls), lambda s: None)
        assert got == {"333": True, "444": False, "555": False} and len(calls) == 2 and calls[0].count("id=P") == 3 and "전동 마사지기" not in calls[0]
        _st, judged = CTX.digital_judged(d)
        assert CTX.unjudged(Path("w1"), judged) == set() and CTX.unjudged(Path("w2"), judged) == set()
        assert CTX.unjudged(Path("w1"), FIXED) == {"333", "444"}
        ok("AI 단계 = 가전 요율 + 판정 빈 상품만 물음(확정 111·요율 10.8 666 안 물음) · 뒤 읽기 = 보관소 합쳐 '구분 모름'에서 빠짐")
        made: list = []
        pt.stats_read = 0
        assert CTX.judge_digital_ai(_args(d), lambda: made.append(1), lambda s: None) == {} and made == [] and pt.stats_read == 1
        ok("다음 실행 = 근거(상품명·요율) 같음 → 키 안 읽음 · 지문 대조에 정산집계 1번(R321 · D-098 ①)")
        old_stats = dict(STATS)
        STATS["상품별 월별"] = (STATS["상품별 월별"][0], [["가-x1", "333", "USB 충전 손난로 2세대"], *STATS["상품별 월별"][1][1:]])
        try:
            logs: list = []
            calls3: list = []
            got3 = CTX.judge_digital_ai(_args(d), lambda: _ask(lambda n, k: "가전", calls3), logs.append)
            assert got3 == {"333": True} and len(calls3) == 2 and calls3[0].count("id=P") == 1 and "2세대" in calls3[0], calls3
            assert any("근거 바뀐 보관소 판정 1건" in x for x in logs), logs
            STATS["상품별 월별"] = (STATS["상품별 월별"][0], [["가-x1", "333", "USB 충전 손난로 3세대"], *old_stats["상품별 월별"][1][1:]])
            logs.clear()
            CTX.judge_digital_ai(_args(d), lambda: None, logs.append)          # 다시 못 물음(키 없음) = 그 줄 지움
            _st, judged3 = CTX.digital_judged(d)
            assert "333" not in judged3 and "333" in CTX.unjudged(Path("w1"), judged3) and any("근거 바뀜" in x for x in logs), logs
        finally:
            STATS.clear()
            STATS.update(old_stats)
        assert not (d / JC.AUTO_DIR).exists(), "입력 폴더 그대로"
        ok("상품명 바뀜 = 그 상품만 다시 물음 · 다시 못 물음 = 보관소 줄 지움(구분 모름 · 옛 값 안 씀) · 입력 폴더 그대로")
        d2 = _inputs()
        calls2: list = []
        CTX.judge_digital_ai(_args(d2, ("x2",)), lambda: _ask(lambda n, k: "가전", calls2), lambda s: None)
        assert "램프" in calls2[0] and "손난로" not in calls2[0]
        ok("only = 그 계정 상품만 물음")
    assert JD.product_names(STATS) == {"333": "USB 충전 손난로", "444": "실리콘 깔창", "555": "흔들 전기 램프"}
    ok("질문 상품명 = 정산집계 '상품별 월별'")


def test_batch_switch() -> None:
    assert JOB.judge_ask_maker({}, print) is not None                          # 손 실행 꼴(cycle 없음)도 켬(D-504)
    assert JOB.judge_ask_maker({"cycle": "2026-12-01 00:10"}, print) is not None
    assert JOB.judge_ask_maker({"cycle": "c", "judge_ai": False}, print) is None
    assert JOB.judge_ask_maker({"judge_ai": False}, print) is None
    fake = _ask(lambda n, k: "일반")
    assert JOB.judge_ask_maker({"judge_ask": fake}, print)() is fake
    d = _inputs()
    logs: list = []
    with _Patch():
        CTX.SRC.read_stats = lambda _p: (_ for _ in ()).throw(OSError("정산집계 잠김"))
        JOB.judge_digital(_args(d), {"judge_ask": fake}, logs.append)
    assert any("가전 AI 판정 못 함" in x for x in logs) and not (JC.auto_dir(d) / "가전.json").exists()
    ok("배치·손 실행 꼴 = AI 켬(D-504) · judge_ai False = 끔 · 판정 단계 장애 = 사유 로그 · 기록 없음(정산서는 구분 모름 그대로)")


def main() -> int:
    test_merged_no_store_same()
    test_judge_ai_layers()
    test_ai_stage_then_load_merges()
    test_batch_switch()
    print("판정표 3부(가전) 오프라인 검증 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
