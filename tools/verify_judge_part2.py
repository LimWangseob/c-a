"""판정표 2부 — ② 셀독 계약유형(D-501 · T-234 단계 2).

기대(원장 D-501 ①②④ · D-398 · D-229 · 통제 시작문 T-234 ⓐⓑ):
  층 순서 = 관리대상(D-398) → 낱말 규칙(contract_kind) → 확정 유형 판정표 → DB 분류 규칙(문서종류·계약유형(대)) → AI 판정 → '규칙 밖'
  규칙 = 계약서가 아닌 문서·판매 정산 아닌 대분류만 '제외' · 계정·상품·금액 조건 없음 · 그 밖은 못 정함
  AI = 확정·규칙으로 못 정한 유형만 · 2번 같음만 보관소(`판정_자동\\셀독_계약유형.json`)에 · 다름 = 기록 안 함(다음 실행에서 다시)
  AI = 배치·손 실행 꼴 모두 켬(D-504) · 키는 물을 유형이 있을 때만 읽음 · opts judge_ai False = 끔(로그 한 줄) · 확정 유형 json 해시 그대로 · 규칙 판정은 보관소에 안 씀
실 API 호출 없음(가짜 ask).

    python tools/verify_judge_part2.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # 게이트(파이프 cp949)에서 ✓ 출력 오류 방지
except AttributeError:
    pass

from coupang_analytics import judge_core as JC  # noqa: E402
from coupang_analytics import judge_rules as JR  # noqa: E402
from coupang_analytics import judge_seldoc as JS  # noqa: E402
from coupang_analytics import settlement_seldoc_source as SS  # noqa: E402
from coupang_analytics import statement_jobs_seldoc as JOB  # noqa: E402


def ok(msg: str) -> None:
    print("  ✓", msg)


def _c(doc: str, kind: str, doc_kind: str = "계약서", big: str = "제품공급(셀독·제로셀형)", party: str = "갑상사", managed: bool = False,
       rep: str = "홍길동"):
    return SS.Contract(doc, kind, "2026-01-01", "", 1000, None, None, "제목", party, rep, "회사", managed=managed,
                       doc_kind=doc_kind, big=big, pay="조건부", basis="판매수익 70:30 분배")


def test_type_rule() -> None:
    assert JR.contract_type("견적서", "제품공급(셀독·제로셀형)").value == "제외"
    assert JR.contract_type("확인서(입금·물품대금 등)", "주식·배당").value == "제외"
    assert JR.contract_type("계약서", "용역·콘텐츠·광고").value == "제외"
    assert JR.contract_type("계약서+부대합의서", "제품공급(셀독·제로셀형)") is None, "계약서+부대합의서 = 계약서"
    assert JR.contract_type("계약서", "유통·제휴·운영위탁") is None, "관리대상 있는 대분류 = 못 정함"
    assert JR.contract_type("계약서", "제품공급(일반 OEM·납품)") is None
    assert JR.contract_type("", "") is None
    assert JR.contract_type("견적서", "x").stage == JC.RULE
    ok("계약유형 규칙 = 계약서 아닌 문서·판매 정산 아닌 대분류만 제외 · 계약서+부대합의서·운영위탁·일반 OEM = 못 정함")


def test_target_kind_order() -> None:
    quote = _c("d1", "새 견적 유형", doc_kind="견적서")
    fixed = {"새 견적 유형": {"판정": "대상", "근거": "사람", "단계": JC.FIXED}}
    assert SS.target_kind(quote, fixed) == "대상", "확정이 규칙보다 먼저"
    assert SS.target_kind(quote, {"새 견적 유형": {"판정": "대상", "근거": "ai", "단계": JC.AI}}) == "제외", "규칙이 AI보다 먼저"
    assert SS.target_kind(quote, {"새 견적 유형": {"판정": "대상"}}) == "대상", "단계 없는 줄(확정 json) = 확정"
    plain = _c("d2", "새 유형")
    assert SS.target_kind(plain, {}) == "규칙 밖"
    assert SS.target_kind(plain, {"새 유형": {"판정": "제외", "근거": "ai", "단계": JC.AI}}) == "제외", "규칙 못 정함 = AI 판정"
    assert SS.target_kind(_c("d3", "새 유형", doc_kind="견적서", managed=True), {}) == "대상", "관리대상 = 대상(D-398)"
    assert SS.target_kind(_c("d4", "셀독 상품공급 OEM", doc_kind="견적서"), {}) == "대상", "낱말 규칙이 먼저"
    ok("계약유형 층 = 관리대상 → 낱말 → 확정 → DB 분류 규칙 → AI → 규칙 밖")


def _ask_seq(*answers, calls: list | None = None):
    it = iter(answers)

    def ask(system: str, user: str) -> dict:
        if calls is not None:
            calls.append(user)
        return next(it)
    return ask


def _setup(d: Path) -> tuple[dict, dict, dict, dict]:
    d.mkdir(exist_ok=True)
    contracts = {c.doc_id: c for c in (
        _c("a1", "확정 유형"), _c("a2", "새 유형 가"), _c("a3", "새 유형 나"), _c("a4", "견적 유형", doc_kind="견적서"),
        _c("a5", "관리 유형", managed=True), _c("a6", "셀독 상품공급 OEM"), _c("b1", "다른 계정 유형", party="을상사", rep="김철수"))}
    people = {"acc1": ("갑상사", "홍길동")}
    fixed = {"확정 유형": {"판정": "제외", "근거": "사람"}}
    p = d / SS.TYPES
    p.write_text(json.dumps({"유형": fixed}, ensure_ascii=False), encoding="utf-8")
    return contracts, people, fixed, {}


def test_judge_types() -> None:
    with tempfile.TemporaryDirectory() as td:
        d = Path(td) / "입력"
        d.mkdir()
        contracts, people, fixed, judged = _setup(d)
        before = hashlib.sha256((d / SS.TYPES).read_bytes()).hexdigest()
        pend = JS.types_pending(contracts, people, judged, {"확정 유형": fixed["확정 유형"]})
        assert sorted(pend) == ["새 유형 가", "새 유형 나"], pend     # 확정·규칙(견적)·관리대상·낱말·다른 계정 = 안 물음
        logs: list[str] = []
        a1 = {"items": [{"id": "T1", "verdict": "대상", "reason": "판매수익 분배"}, {"id": "T2", "verdict": "제외", "reason": "x"}]}
        a2 = {"items": [{"id": "T1", "verdict": "대상", "reason": "같음"}, {"id": "T2", "verdict": "대상", "reason": "y"}]}
        calls: list = []
        merged = JS.judge_types(d, fixed, contracts, people, judged, _ask_seq(a1, a2, calls=calls), logs.append)
        assert len(calls) == 2 and "새 유형 가" in calls[0] and "판매수익 70:30" in calls[0], calls
        assert merged["새 유형 가"] == {"판정": "대상", "근거": "판매수익 분배", "단계": JC.AI}, merged
        assert "새 유형 나" not in merged, "2번 다름 = 기록 안 함"
        assert merged["확정 유형"]["단계"] == JC.FIXED and merged["확정 유형"]["판정"] == "제외"
        auto = json.loads((JC.auto_dir(d) / f"{JS.TYPE_TABLE}.json").read_text(encoding="utf-8"))["판정"]
        assert set(auto) == {"새 유형 가"} and auto["새 유형 가"]["단계"] == JC.AI, auto      # 규칙 판정(견적) 안 씀
        assert hashlib.sha256((d / SS.TYPES).read_bytes()).hexdigest() == before, "확정 유형 json 바뀜"
        assert any("확인 필요 '새 유형 나'" in m for m in logs), logs
        # 다음 실행 = 보관소 판정은 그대로 쓰고 다른 것만 다시 물음
        calls2: list = []
        a3 = {"items": [{"id": "T1", "verdict": "제외", "reason": "z"}]}
        merged2 = JS.judge_types(d, fixed, contracts, people, judged, _ask_seq(a3, a3, calls=calls2), logs.append)
        assert len(calls2) == 2 and "새 유형 나" in calls2[0] and "새 유형 가" not in calls2[0], calls2
        assert merged2["새 유형 가"]["판정"] == "대상" and merged2["새 유형 나"]["판정"] == "제외"
        # 근거 바뀜(R321 · D-098 ①) = 그 유형 판정 안 씀 → AI 끔이면 지움(옛 값 안 씀) · 입력 폴더 그대로
        import dataclasses
        changed = {**contracts, "a2": dataclasses.replace(contracts["a2"], basis="고정 수수료 월 10만원")}
        logs.clear()
        m4 = JS.judge_types(d, fixed, changed, people, judged, None, logs.append, ai_off="시험")
        assert "새 유형 가" not in m4 and m4["새 유형 나"]["판정"] == "제외", m4
        assert any("근거 바뀐 보관소 유형 1개" in m for m in logs) and any("근거 바뀜" in m for m in logs), logs
        assert "새 유형 가" not in json.loads((JC.auto_dir(d) / f"{JS.TYPE_TABLE}.json").read_text(encoding="utf-8"))["판정"]
        assert not (d / JC.AUTO_DIR).exists(), "입력 폴더 그대로"
        # judge_ai False(소유자 검증 지시 · 시험) = AI 안 부름(로그 · D-504)
        logs.clear()
        judge = {"계약": judged, "유형": SS.load_types(d)}
        if (JC.auto_dir(d) / f"{JS.TYPE_TABLE}.json").exists():
            (JC.auto_dir(d) / f"{JS.TYPE_TABLE}.json").unlink()
        m3 = JOB.judge_types_for(d, judge, people, contracts, None, logs.append, ai=False)
        assert set(m3) == {"확정 유형"} and any("AI 판정 안 함 — 판정 AI 끔" in m for m in logs), logs
        assert not (JC.auto_dir(d) / f"{JS.TYPE_TABLE}.json").exists()
    ok("계약유형 AI = 남는 유형만 · 2번 같음만 보관소 · 다름 = 다음 실행에서 다시 · 확정 json 해시 그대로 · 배치 아님 = AI 안 부름")


def test_plan_uses_ai_verdict() -> None:
    with tempfile.TemporaryDirectory() as td:
        d = Path(td) / "입력"
        d.mkdir()
        contracts, people, fixed, judged = _setup(d)
        judge = {"계약": {"a6": {"계정ID": "acc1", "판정": "대상"}}, "유형": fixed}
        _, skips = SS.plan_isolated(people, contracts, judge, ["acc1"])
        assert {s.doc for s in skips if s.wait == SS.RULE_OUT_WAIT} == {"a2", "a3"}, skips
        a = {"items": [{"id": "T1", "verdict": "제외", "reason": "r"}, {"id": "T2", "verdict": "제외", "reason": "r"}]}
        judge["유형"] = JS.judge_types(d, fixed, contracts, people, judge["계약"], _ask_seq(a, a), lambda s: None)
        jobs, skips = SS.plan_isolated(people, contracts, judge, ["acc1"])
        assert not [s for s in skips if s.wait == SS.RULE_OUT_WAIT], skips
        assert [(j.contract.doc_id, j.split) for j in jobs] == [("a6", True)], jobs   # 관리대상 a5(판정 없음 = held) 가 남아 split
    ok("계획 = AI '제외' 유형 계약은 '규칙 밖' 건너뜀 줄에서 빠짐 · 나머지는 그대로")


def test_batch_ai_lazy_key() -> None:
    with tempfile.TemporaryDirectory() as td:
        d = Path(td) / "입력"
        d.mkdir()
        contracts, people, fixed, judged = _setup(d)

        def boom():
            raise AssertionError("물을 유형이 없는데 키 저장소를 읽음")
        only_fixed = {k: v for k, v in contracts.items() if k in ("a1", "a4", "a5", "a6")}
        JS.judge_types(d, fixed, only_fixed, people, judged, None, lambda s: None, "", boom)       # 물을 것 없음 = 키 안 읽음
        made: list = []
        a = {"items": [{"id": "T1", "verdict": "제외", "reason": "r"}, {"id": "T2", "verdict": "제외", "reason": "r"}]}

        def make():
            made.append(1)
            return _ask_seq(a, a)
        m = JS.judge_types(d, fixed, contracts, people, judged, None, lambda s: None, "", make)
        assert made == [1] and m["새 유형 가"]["단계"] == JC.AI
    opts = JOB._batch({"consignor": {"accounts_dir": "x", "people_map": "p"}, "basis": "2026-12-01"})
    assert "judge_ai" not in opts and "judge_ai" not in JOB._batch({"basis": "2026-12-01"})   # 배치 꼴만 켜는 칸 없음(D-504)
    a = {"items": [{"id": "T1", "verdict": "제외", "reason": "r"}, {"id": "T2", "verdict": "제외", "reason": "r"}]}
    made: list = []
    real = JC.openai_ask_from_store
    JC.openai_ask_from_store = lambda log=print, tag="": (made.append(tag), _ask_seq(a, a))[1]   # 앱 키 ask 자리 = 가짜(실 API 없음)
    try:
        for ai, want in ((None, 1), (False, 0)):
            made.clear()
            logs: list = []
            with tempfile.TemporaryDirectory() as td:
                contracts, people, fixed, judged = _setup(Path(td) / "입력")
                kw = {} if ai is None else {"ai": ai}
                JOB.judge_types_for(Path(td) / "입력", {"유형": fixed, "계약": judged}, people, contracts, None, logs.append, **kw)   # 손 실행 꼴(ask 없음)
            assert len(made) == want, (ai, made, logs)
            assert want or any("판정 AI 끔" in x for x in logs), logs
    finally:
        JC.openai_ask_from_store = real
    ok("배치·손 실행 꼴 = AI 켬(D-504 · 손 실행 꼴에서 앱 키 ask 만들어짐) · judge_ai False = 끔(로그) · 키는 물을 유형이 있을 때만 읽음")


def main() -> int:
    test_type_rule()
    test_target_kind_order()
    test_judge_types()
    test_plan_uses_ai_verdict()
    test_batch_ai_lazy_key()
    print("판정표 2부(계약유형) 오프라인 검증 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
