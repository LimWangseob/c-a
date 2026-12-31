"""판정표 7부 — ⑦ 셀독 상품 → 계약(판정표 '상품' · D-501 · T-234 단계 2).

기대(원장 D-501 ①②③④ · D-229 · D-444 · D-472 · D-473 · D-399 · 전역 D-088 · 통제 시작문 ⑦):
  확정 판정표 '상품' 키(계정ID|등록상품ID · 판정 '확인 필요'·'제외' 포함) = 잠금(값 안 바뀜) · 판정표 파일 해시 그대로
  규칙 = 상품 이름 모델 코드·품목 낱말이 맞는 계약이 그 계정 판정표 계약 중 딱 하나 · 그 계약이 '대상'(코드 있는 품목 = 코드로만 · 계정·상품·금액 조건 없음)
  AI = 규칙으로 못 정한 이름 있는 상품만 · 답 = 계약 번호 | '확인 필요' · 2번 같은 계약만 보관소(`판정_자동\\셀독_상품군.json`) · 다름·확인 필요 = 기록 안 함
  읽는 쪽 = 판정표 '상품' = 확정 + 보관소(줄마다 단계 · 근거 머리 [단계 · D-501]) → 계약일(상품 누적 시작 D-472)·계약 1장 배정(D-473)이 같은 판정
  배치 = ⑥ 다음 ⑦ · AI 끔 = ⑦ 안 함 · ⑦ 장애 = ctx 그대로(판정 없음 = 지금처럼 미배정 · 사유 로그)
실 API 호출 없음(가짜 ask).

    python tools/verify_judge_part7.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # 게이트(파이프 cp949)에서 ✓ 출력 오류 방지
except AttributeError:
    pass

from coupang_analytics import judge_core as JC  # noqa: E402
from coupang_analytics import judge_rules as JR  # noqa: E402
from coupang_analytics import judge_seldoc_products as JSP  # noqa: E402
from coupang_analytics import settlement_contract_start as CS  # noqa: E402
from coupang_analytics import settlement_seldoc_groups as G  # noqa: E402
from coupang_analytics import settlement_seldoc_source as SS  # noqa: E402
from coupang_analytics import statement_jobs_consignor as JOB  # noqa: E402

D1, D2, D3, DX = "doc-aaaa1111", "doc-bbbb2222", "doc-cccc3333", "doc-xxxx9999"


def ok(msg: str) -> None:
    print("  ✓", msg)


def _c(doc: str, items: list, signed: str, end: str = ""):
    c = SS.Contract(doc, "셀독 상품공급 OEM", signed, end, 1000, None, None, "제목", "갑상사", "홍길동", "회사")
    c.items = [(i, None, None) for i in items]
    return c


CONTRACTS = {c.doc_id: c for c in (_c(D1, ["아기수영장 HW016"], "2026-01-01", "2026-06-30"),
                                   _c(D2, ["슬라이딩선반", "기저귀가방 (C270)"], "2026-03-01"),
                                   _c(D3, ["가습기 USZK-10"], "2026-04-01"),
                                   _c(DX, ["가습기 USZK-10"], "2025-10-01"))}
JUDGE = {"계약": {D1: {"계정ID": "acc1", "판정": "대상"}, D2: {"계정ID": "acc1", "판정": "대상"},
                  D3: {"계정ID": "acc1", "판정": "대상"}, DX: {"계정ID": "acc1", "판정": "확인 필요"}},
         "상품": {"acc1": {"p-fixed": {"상품명": "아기수영장 HW016 / 이큐나라", "문서ID": D1, "근거": "사람"},
                           "p-check": {"상품명": "슬라이딩선반 블랙", "문서ID": None, "판정": "확인 필요", "사유": "관리대장에 없음(오류)", "근거": "사람"},
                           "p-out": {"상품명": "헤어드라이기 C222", "문서ID": None, "판정": "제외", "근거": "사람"}}}}


def test_rule() -> None:
    assert JR.model_codes("가습기 Uszk-10 / 아기수영장HW016(블랙) 30포 3D 1-43 N8") == {"USZK10", "HW016"}
    assert JR.item_words(["슬라이딩선반", "기저귀가방 (C270)", "폼"]) == {"슬라이딩선반"}, "코드 있는 품목·짧은 낱말 = 낱말 아님"
    pool = JR.seldoc_pool("acc1", JUDGE["계약"], CONTRACTS, [])
    docs = [D1, D2, D3]
    v = JR.product_contract(["이큐나라 아기수영장 HW-016"], pool, docs)
    assert v.stage == JC.RULE and v.value == D1 and "HW016" in v.why, v
    assert JR.product_contract(["다용도 슬라이딩 선반 YG0197"], pool, docs).value == D2, "품목 낱말(코드 없는 품목) = 띄어쓰기 무시"
    assert JR.product_contract(["기저귀가방 CL01"], pool, docs) is None, "같은 이름 다른 모델(C270 품목) = 안 맞음"
    assert JR.product_contract(["가습기 USZK-10"], pool, docs) is None, "같은 코드 계약 둘(대상 D3 · 확인 필요 DX) = 못 정함"
    assert JR.product_contract(["아기수영장 HW016"], pool, [D2, D3]) is None, "맞은 계약이 '대상' 아님 = 못 정함"
    assert JR.product_contract([], pool, docs) is None and JR.product_contract(["무선 청소기"], pool, docs) is None
    ok("규칙 = 모델 코드·품목 낱말 맞는 계약이 후보 중 딱 하나 · '대상'일 때만 · 같은 이름 다른 모델·코드 겹침·이름 없음 = 못 정함")


def _write_db(d: Path) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "계약 통합"
    ws.append(["문서ID(누르면 원문 PDF)", "계약유형(소)", "계약일(서명일)", "계약종료일", "계약금액(원금)", "관리대상"])
    for c in CONTRACTS.values():
        ws.append([c.doc_id, c.kind, c.signed, c.end, c.amount, ""])
    wi = wb.create_sheet("품목")
    wi.append(["문서ID", "품목명(원문)", "단가", "수량"])
    for c in CONTRACTS.values():
        for name, *_ in c.items:
            wi.append([c.doc_id, name, None, None])
    wb.save(d / "계약서_정밀분석_DB_시험.xlsx")


def _seldoc(td: str) -> Path:
    d = Path(td) / "입력_셀독"
    d.mkdir()
    (d / SS.JUDGE).write_text(json.dumps(JUDGE, ensure_ascii=False), encoding="utf-8")
    _write_db(d)
    return d


def test_store_lock_and_merge() -> None:
    with tempfile.TemporaryDirectory() as td:
        d = _seldoc(td)
        before = hashlib.sha256((d / SS.JUDGE).read_bytes()).hexdigest()
        assert SS.load_judge(d)["상품"] == JUDGE["상품"], "보관소 없음 = 판정표 그대로"
        st = SS.product_store(d, JUDGE["상품"])
        for k in ("p-fixed", "p-check", "p-out"):
            assert not st.put(SS.product_key("acc1", k), JC.Verdict(JC.AI, D2, "덮어쓰기 시도"), "b"), f"확정 {k} 잠금"
        assert st.put(SS.product_key("acc1", "p-new"), JC.Verdict(JC.AI, D2, "AI 근거"), "b")
        assert st.put(SS.product_key("acc1", "p-rule"), JC.Verdict(JC.RULE, D3, "규칙 근거"), "b")
        assert not st.put(SS.product_key("acc1", "p-unsure"), JC.Verdict(JC.AI, JC.CHECK, "x"), "b"), "확인 필요 = 기록 안 함"
        st.save()
        got = SS.load_judge(d)["상품"]["acc1"]
        assert {k: got[k] for k in ("p-fixed", "p-check", "p-out")} == JUDGE["상품"]["acc1"], "확정 값 1건도 안 바뀜"
        assert got["p-new"]["문서ID"] == D2 and got["p-new"]["단계"] == JC.AI and got["p-new"]["근거"].startswith("[AI · D-501]"), got
        assert got["p-rule"]["단계"] == JC.RULE and got["p-rule"]["문서ID"] == D3
        assert hashlib.sha256((d / SS.JUDGE).read_bytes()).hexdigest() == before, "확정 판정표 파일 바뀜"
        assert G.unassigned({"p-new", "p-rule", "p-fixed"}, got, [D1, D2, D3]) == [], "보관소 판정 = 계약 배정(D-473)"
        assert [x[0] for x in G.unassigned({"p-none"}, got, [D1, D2, D3])] == ["p-none"], "판정 없음 = 지금처럼 미배정"
        starts, _notes = CS.load(d, Path(td) / "없는_입력")
        s = starts["acc1"]
        assert s.day == "2026-01-01" and s.pdays.get("p-new") == "2026-03-01" and s.pdays.get("p-rule") == "2026-04-01", s.pdays
        assert "p-fixed" not in s.pdays, "확정 D1 = 계정 기준일과 같아 pdays 없음(그대로)"
    ok("확정 키 잠금(확인 필요·제외 포함) · 판정표 해시 그대로 · 읽는 쪽 = 확정 + 보관소(단계 표시) → 계약 배정·계약일(D-472)이 같은 판정")


def _ask_seq(*answers, calls: list | None = None):
    it = iter(answers)

    def ask(system: str, user: str) -> dict:
        if calls is not None:
            calls.append((system, user))
        return next(it)
    return ask


def test_judge_account() -> None:
    with tempfile.TemporaryDirectory() as td:
        d = _seldoc(td)
        st = SS.product_store(d, JUDGE["상품"])
        pool = JR.seldoc_pool("acc1", JUDGE["계약"], CONTRACTS, [])
        todo = {"p-r": (["아기수영장 HW016"], "2026-02-01"), "p-a": (["유아 풀장 대형"], "2026-02-03"),
                "p-b": (["무선 가습기 화이트"], "2026-05-01"), "p-c": (["모르는 상품"], ""), "p-nameless": ([], "")}
        a1 = {"items": [{"id": "P1", "verdict": "C1", "reason": "수영장 = 아기수영장"}, {"id": "P2", "verdict": "C3", "reason": "가습기"},
                        {"id": "P3", "verdict": "확인 필요", "reason": "근거 없음"}]}
        a2 = {"items": [{"id": "P1", "verdict": "C1", "reason": "같음"}, {"id": "P2", "verdict": "C2", "reason": "다름"},
                        {"id": "P3", "verdict": "확인 필요", "reason": "근거 없음"}]}
        calls: list = []
        logs: list = []
        got = JSP.judge_account(st, "acc1", [D1, D2, D3], CONTRACTS, pool, JUDGE["상품"]["acc1"], todo,
                                lambda: _ask_seq(a1, a2, calls=calls), logs.append)
        assert got == {"p-r": D1, "p-a": D1}, got
        assert len(calls) == 2 and "C1: 체결 2026-01-01" in calls[0][0] and "아기수영장 HW016 / 이큐나라 → C1" in calls[0][0], calls[0][0]
        assert "p-r" not in calls[0][1] and "유아 풀장 대형" in calls[0][1] and "모르는" in calls[0][1], "규칙 판정·이름 없음 = 안 물음"
        auto = json.loads((JC.auto_dir(d) / f"{SS.PRODUCT_TABLE}.json").read_text(encoding="utf-8"))["판정"]
        assert {k: v["단계"] for k, v in auto.items()} == {"acc1|p-r": JC.RULE, "acc1|p-a": JC.AI}, auto
        assert any("확인 필요 acc1 p-b" in m for m in logs) and any("확인 필요 acc1 p-c" in m for m in logs), logs
        assert any("이름 없는 관리 상품 1개" in m for m in logs), logs

        def boom():
            raise AssertionError("물을 상품이 없는데 ask 를 만듦")
        st2 = SS.product_store(d, JUDGE["상품"])
        assert JSP.judge_account(st2, "acc1", [D1, D2, D3], CONTRACTS, pool, {}, {"p-r2": (["HW016 수영장"], "")}, boom, logs.append) == {"p-r2": D1}
        # 근거 지문(R321 · D-098 ①) = 이름·등록일·대상 계약 목록 · 같으면 stale 아님 · 바뀌고 다시 못 물음 = 지움
        st3 = SS.product_store(d, JUDGE["상품"])
        assert not st3.stale("acc1|p-a", JSP.basis(["유아 풀장 대형"], "2026-02-03", [D1, D2, D3], CONTRACTS))
        assert st3.stale("acc1|p-a", JSP.basis(["유아 풀장 대형"], "2026-02-03", [D1, D2], CONTRACTS)), "계약 목록 바뀜"
        logs.clear()
        got3 = JSP.judge_account(st3, "acc1", [D1, D2, D3], CONTRACTS, pool, {}, {"p-a": (["유아 풀장 대형 신형"], "2026-02-03")},
                                 lambda: None, logs.append)
        assert got3 == {"p-a": None} and "acc1|p-a" not in st3.auto and any("근거 바뀜" in m for m in logs), (got3, logs)
        assert "acc1|p-a" not in json.loads((JC.auto_dir(d) / f"{SS.PRODUCT_TABLE}.json").read_text(encoding="utf-8"))["판정"]
        assert not (d / JC.AUTO_DIR).exists(), "입력 폴더 그대로"
    ok("규칙 판정 = AI 안 물음 · AI = 2번 같은 계약만 기록 · 다름·확인 필요·이름 없음 = 기록 안 함 · 물을 것 없으면 ask 안 만듦 · 근거 바뀜·못 물음 = 지움")


def test_batch_order() -> None:
    seen: list = []
    real = (JOB.judge_contracts, JOB.judge_digital, JOB.judge_newcontract, JOB.CTX.judge_source_ai, JSP.judge_products_ai)
    ctx = SimpleNamespace(tag="⑥ ctx")
    JOB.judge_contracts = lambda *a, **k: seen.append("계약")             # D-497 셀독 계약 짝 = 판정 단계 맨 앞(8부 시험)
    JOB.judge_digital = lambda *a, **k: seen.append("③")
    JOB.judge_newcontract = lambda *a, **k: seen.append("④")
    JOB.CTX.judge_source_ai = lambda *a, **k: (seen.append("⑥"), ctx)[1]

    def products(c, make, log):
        seen.append(("⑦", c.tag))
        return SimpleNamespace(tag="⑦ ctx")
    JSP.judge_products_ai = products
    try:
        logs: list = []
        got = JOB.judge_before(SimpleNamespace(), {"judge_ask": lambda s, u: {}}, logs.append)
        assert seen == ["계약", "③", "④", "⑥", ("⑦", "⑥ ctx")] and got.tag == "⑦ ctx", seen
        seen.clear()
        got = JOB.judge_before(SimpleNamespace(), {"judge_ai": False}, logs.append)
        assert got is None and ("⑦", "⑥ ctx") not in seen, "AI 끔 = ⑥⑦ 안 함"

        def bad(c, make, log):
            raise RuntimeError("장애")
        JSP.judge_products_ai = bad
        logs.clear()
        got = JOB.judge_before(SimpleNamespace(), {"judge_ask": lambda s, u: {}}, logs.append)
        assert got is ctx and any("셀독 상품군 판정 못 함 — RuntimeError" in m or "셀독 상품군 판정 못 함" in m for m in logs), logs
    finally:
        JOB.judge_contracts, JOB.judge_digital, JOB.judge_newcontract, JOB.CTX.judge_source_ai, JSP.judge_products_ai = real
    ok("배치 판정 순서 계약 짝(D-497)→③→④→⑥→⑦(⑥ ctx 를 ⑦ 이 받아 돌려줌) · AI 끔 = ⑦ 안 함 · ⑦ 장애 = ⑥ ctx 그대로 + 사유 로그")


def main() -> int:
    test_rule()
    test_store_lock_and_merge()
    test_judge_account()
    test_batch_order()
    print("판정표 7부(셀독 상품군) 오프라인 검증 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
