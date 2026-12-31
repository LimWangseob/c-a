"""판정표 8부 — 셀독 계약 = 관리대장 기준(D-497 · D-501 '셀독 계약' · T-234 단계 3-가).

기대(원장 D-497 ①~⑥ · D-501 ①② · D-472 · D-495 · 전역 D-088 · D-098 ①):
  짝 후보 = 그 계정 '대상' 계약(확정 판정표가 이 계정 '대상'으로 둔 계약 + 이름 후보 중 확정 판정표에 없는 대상 유형 계약)
  규칙 = 계약일·계약금 둘 다 같은 후보 딱 하나(다른 블록과 겹치면 못 정함) · 남는 블록(후보 있음) = AI 2번 같은 답만 · 나머지 = '확인 필요'(기록 안 함)
  후보 없음 = '확인 필요'(계약 DB 갱신·계약 판정 필요) · 보관소 = `판정_자동\\셀독_계약.json`(입력 폴더 안 바뀜) · 확정 문서 = 확정 그대로
  읽는 쪽 = 판정표 '계약' = 확정 + 보관소 짝('대상') → 계약일 ①(D-472)이 같은 계약을 봄
  관리대장 블록이 바뀌거나 없어짐 = 옛 짝 지움 · 짝 된 계약 품목 = 관리대장 단가·수량(값 없으면 계약서 품목) · 계약금액 = 계약서
실 API 호출 없음(가짜 ask).

    python tools/verify_judge_part8.py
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
from coupang_analytics import judge_seldoc_contracts as JSC  # noqa: E402
from coupang_analytics import settlement_contract_start as CS  # noqa: E402
from coupang_analytics import settlement_seldoc_source as SS  # noqa: E402
from coupang_analytics import statement_jobs_consignor as JOB  # noqa: E402
from coupang_analytics import statement_jobs_seldoc as SJ  # noqa: E402

F1, N1, N2, X1 = "doc-fixed111", "doc-new11111", "doc-new22222", "doc-other999"
PEOPLE = {"acc1": ("갑상사", "홍길동"), "acc2": ("을상사", "김철수")}
DB = [(F1, "2026-01-01", 1000, "갑상사"), (N1, "2026-11-24", 2000, "갑상사"), (N2, "2026-11-24", 3000, "갑상사"),
      (X1, "2026-11-24", 2000, "병상사")]
JUDGE = {"계약": {F1: {"계정ID": "acc1", "판정": "대상"}}, "상품": {}}


def ok(msg: str) -> None:
    print("  ✓", msg)


def _block(row: int, day: str, amt: str, items: list | None = None) -> dict:
    val = SS_day(day)
    return {"행": row, "계약일": day, "계약일_값": val, "계약종료일": "", "계약종료일_값": None,
            "계약금": amt, "계약금_값": int(amt) if amt.isdigit() else None, "비고": "",
            "품목": [{"상품명": n, "공급단가": str(p or ""), "단가": p, "수량_글": str(q or ""), "수량": q} for n, p, q in (items or [])]}


def SS_day(t: str):
    from coupang_analytics import registry_snapshot as RS
    return RS.day_value(t)


def _seldoc(td: str) -> Path:
    d = Path(td) / "입력" / "입력_셀독"
    d.mkdir(parents=True)
    (d / SS.JUDGE).write_text(json.dumps(JUDGE, ensure_ascii=False), encoding="utf-8")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "계약 통합"
    ws.append(["문서ID(누르면 원문 PDF)", "계약유형(소)", "계약일(서명일)", "계약종료일", "계약금액(원금)", "관리대상", "계약자 명칭", "계약자 대표"])
    for doc, day, amt, party in DB:
        ws.append([doc, "셀독 상품공급 OEM", day, "", amt, "", party, ""])
    wi = wb.create_sheet("품목")
    wi.append(["문서ID", "품목명(원문)", "단가", "수량"])
    for doc, *_ in DB:
        wi.append([doc, f"계약서 품목 {doc[-3:]}", 10, 100])
    wb.save(d / "계약서_정밀분석_DB_시험.xlsx")
    return d


def _ask(*answers, calls: list | None = None):
    it = iter(answers)

    def ask(system: str, user: str) -> dict:
        if calls is not None:
            calls.append(user)
        return next(it)
    return ask


def _ans(verdict: str) -> dict:
    return {"items": [{"id": "B1", "verdict": verdict, "reason": "품목·금액 근거"}]}


REG = {"acc1": [_block(5, "26.01.01", "1000", [("관리대장 품목 가", 17690, 840)]),     # 규칙 → F1(확정 문서 · 확정 그대로)
                _block(6, "26.11.24", "2000", [("관리대장 품목 나", 5000, "x")]),        # 규칙 → N1(새 '대상')
                _block(7, "26.11.24", "9999", [("품목 다", None, None)])],              # 날짜만 같은 후보 2(N1·N2) → AI
       "acc2": [_block(9, "26.12.01", "500")]}                                          # 후보 없음 → 확인 필요


def _fix(reg: dict) -> dict:
    out = json.loads(json.dumps(reg))
    out["acc1"][1]["품목"][0]["수량"] = None                                            # '-'·글 = 빈 칸(D-497 ⑤ · registry_snapshot.num_value)
    return out


def test_rule_ai_store() -> None:
    with tempfile.TemporaryDirectory() as td:
        d = _seldoc(td)
        JC.use_dir(Path(td) / "판정_자동")
        try:
            before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in d.iterdir()}
            contracts = SS.load_contracts(next(d.glob(SS.DB_GLOB)))
            assert [c.doc_id for c in JSC.candidates("acc1", PEOPLE["acc1"], contracts, JUDGE["계약"], {})] == [F1, N1, N2], "후보 = 확정 대상 + 이름 후보(병상사 X1 아님)"
            logs: list = []
            calls: list = []
            got = JSC.pair_all(d, _fix(REG), PEOPLE, contracts, JUDGE["계약"], {}, lambda: _ask(_ans("C3"), _ans("C3"), calls=calls), logs.append)
            p1 = got["acc1"]
            assert p1.stage == {F1: JC.RULE, N1: JC.RULE, N2: JC.AI}, p1.stage
            assert len(calls) == 2 and "관리대장 7행" in calls[0], "AI = 규칙으로 못 정한 블록만 2번"
            assert got["acc2"].unsure and "계약 DB 에 이 계정 대상 계약 없음" in got["acc2"].unsure[0][1]
            assert any("확인 필요 acc2 관리대장 9행" in m for m in logs) and any("짝 규칙 2 · AI 1 · 확인 필요 1" in m for m in logs), logs
            assert {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in d.iterdir()} == before, "입력 폴더 안 바뀜(D-098 ①)"
            assert (Path(td) / "판정_자동" / f"{SS.CONTRACT_TABLE}.json").is_file()
            judged = SS.load_judge(d)["계약"]
            assert judged[F1] == JUDGE["계약"][F1], "확정 문서 = 확정 그대로"
            assert judged[N1]["계정ID"] == "acc1" and judged[N1]["판정"] == "대상" and judged[N1]["단계"] == JC.RULE
            assert judged[N2]["단계"] == JC.AI and judged[N2]["근거"].startswith("[AI · D-497]")
            starts, _n = CS.load(d, Path(td) / "없는_입력")
            assert starts["acc1"].docs == {F1: "2026-01-01", N1: "2026-11-24", N2: "2026-11-24"}, "계약일 ① = 같은 '계약'(D-472)"
            paired, loose = JSC.stored_pairs(d, _fix(REG))
            assert set(paired) == {F1, N1, N2} and [(a, b["행"]) for a, b in loose] == [("acc2", 9)]
            items, lo = SJ.registry_items(d, _fix(REG), contracts, logs.append)
            assert items[F1].items == [("관리대장 품목 가", 17690, 840)] and items[N1].items == [("관리대장 품목 나", 5000, None)], "단가·수량 = 관리대장(D-497 ②⑤)"
            assert items[N2].items == contracts[N2].items, "관리대장 품목 값 없음 = 계약서 품목(D-502 입력 칸 몫)"
            assert items[N1].amount == 2000 and items[X1] is contracts[X1], "계약금액 = 계약서 · 관리대장 밖 = 계약 DB(D-497 ③④)"
            assert contracts[F1].items == [("계약서 품목 111", 10, 100)], "원래 계약 사전은 안 바뀜"
        finally:
            JC.use_dir(None)
    ok("규칙(계약일·계약금 둘 다 같은 후보 하나) → 남는 블록만 AI 2번 → 보관소(입력 폴더 그대로) · 확정 문서 그대로 · 계약일 ①·셀독 품목이 같은 짝")


def test_unsure_and_drop() -> None:
    with tempfile.TemporaryDirectory() as td:
        d = _seldoc(td)
        JC.use_dir(Path(td) / "판정_자동")
        try:
            contracts = SS.load_contracts(next(d.glob(SS.DB_GLOB)))
            logs: list = []
            got = JSC.pair_all(d, _fix(REG), PEOPLE, contracts, JUDGE["계약"], {}, lambda: _ask(_ans("C3"), _ans("C2")), logs.append)
            assert N2 not in got["acc1"].paired and "AI 2번 답 다름" in got["acc1"].unsure[0][1], "AI 다름 = 확인 필요 · 기록 안 함"
            same = {"acc1": [_block(6, "26.11.24", "2000"), _block(8, "26.11.24", "2000")]}
            got = JSC.pair_all(d, same, PEOPLE, contracts, JUDGE["계약"], {}, None, logs.append)
            assert not got["acc1"].paired and all("블록 2개가 맞음" in w for _b, w in got["acc1"].unsure), "한 계약서에 블록 둘 = 못 정함"
            got = JSC.pair_all(d, _fix(REG), PEOPLE, contracts, JUDGE["계약"], {}, lambda: _ask(_ans("C3"), _ans("C3")), logs.append)
            assert N2 in got["acc1"].paired
            got = JSC.pair_all(d, _fix(REG), PEOPLE, contracts, JUDGE["계약"], {}, None, logs.append)
            assert got["acc1"].stage.get(N2) == JC.AI, "AI 끔 = 근거 같은 보관소 AI 짝 그대로 씀"
            moved = _fix(REG)
            moved["acc1"][2]["계약금"] = "8888"                         # 관리대장 블록이 바뀜 = 키 바뀜 → 옛 AI 짝 지움
            del moved["acc2"]
            got = JSC.pair_all(d, moved, PEOPLE, contracts, JUDGE["계약"], {}, None, logs.append)
            assert N2 not in got["acc1"].paired and "AI 끔" in got["acc1"].unsure[0][1]
            assert N2 not in SS.load_judge(d)["계약"], "바뀐 블록의 옛 짝 = 안 씀(D-098 ①)"
            assert not any(k.startswith("acc2|") for k in JSC.store_for(d).auto)
        finally:
            JC.use_dir(None)
    ok("AI 2번 다름·한 계약서에 블록 둘 = 확인 필요(기록 안 함) · AI 끔 = 근거 같은 AI 짝만 그대로 · 관리대장 블록 바뀜·없어짐 = 옛 짝 지움")


def test_batch_step() -> None:
    logs: list = []
    JOB.judge_contracts(SimpleNamespace(ledger=None), {"judge_ai": False}, logs.append)
    assert any("관리대장 사본 없음" in m for m in logs), logs
    with tempfile.TemporaryDirectory() as td:
        d = _seldoc(td)
        JC.use_dir(Path(td) / "판정_자동")
        try:
            led = Path(td) / "관리대장_사본.json"
            led.write_text(json.dumps({"accounts": [], "contracts": _fix(REG)}, ensure_ascii=False), encoding="utf-8")
            args = SimpleNamespace(ledger=led, seldoc_inputs=d, inputs=Path(td) / "입력")
            real = JOB.CTX.people
            JOB.CTX.people = lambda a: [{"계정ID": "acc1", "사업자": "갑상사", "대표자": "홍길동"}, {"계정ID": "acc2", "사업자": "을상사", "대표자": ""}]
            try:
                logs.clear()
                JOB.judge_contracts(args, {"judge_ai": False}, logs.append)
                assert any("짝 규칙 2 · AI 0 · 확인 필요 2" in m for m in logs), logs
                JOB.judge_contracts(SimpleNamespace(ledger=Path(td) / "없음.json", seldoc_inputs=d, inputs=d), {"judge_ai": False}, logs.append)
                assert any("셀독 계약 짝 못 함 — " in m for m in logs), "장애 = 사유 로그(멈추지 않음)"
            finally:
                JOB.CTX.people = real
        finally:
            JC.use_dir(None)
    ok("위탁 단계 짝 = 관리대장 사본 있을 때만(없음 = 로그) · AI 끔 = 규칙만 · 장애 = 사유 로그")


def main() -> int:
    test_rule_ai_store()
    test_unsure_and_drop()
    test_batch_step()
    print("판정표 8부(셀독 계약 = 관리대장 기준) 오프라인 검증 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
