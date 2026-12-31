"""셀독 정산서 검증 3부 — D-502 입력 칸 수식 사슬 · D-492 계약자 파일(전체 요약·상태·순서). 실행 = verify_seldoc_statements_offline.py.

기대값 = 결정 문장에서:
- D-502 "입력하면 품목 금액·합계에 더해 계약금액이 빈 계약은 계약금액 → 목표 총액 → 도달율·남은 금액·도달율 막대까지 수식으로 바뀜 ·
  계약금액이 있는 계약은 계약서 금액 그대로(D-497 ③)" · "D-492 요약 시트도 같은 수식 사슬"
- D-492 ① 계약이 여러 건인 계정도 파일 1개 ② 첫 시트 '전체 요약' = 계약마다 한 줄(계약일·만료일·상태 진행 중/종료·계약금액·목표 정산 총액·
  실적·도달율·남은 금액) + 합계 줄 ③ 계약마다 1장 양식 시트(진행 중 먼저·종료 뒤)
- D-221 ① 도달율 = 실적 ÷ (계약금액 + 목표수익금)
"""
from __future__ import annotations

from verify_seldoc_statements_common import DOC_B1, DOC_B2, DOC_B3, DOC_ZS, _batch_dir, _cells, _find, make_db  # noqa: E402

import tempfile
from pathlib import Path

import openpyxl

from verify_seldoc_formula import Book


def _perf(result: int):
    from coupang_analytics import settlement_seldoc_source as SS
    return SS.Perf(label="다라커머스 (대표 이다라)", aid="da1", period="", done=result, due=0, hold=0, total=result, extras=[], months=[],
                   products=[])


def _row_of(ws, label: str) -> int:
    return ws[_find(_cells(ws), label, 12)].row


def test_input_chain_blank_amount() -> None:
    """계약금액이 빈 계약 + 단가·수량 없는 품목 → 처음 = 계약금액 0 · 목표 = 수익금 · 입력하면 금액·합계·계약금액·목표·카드·막대·요약이 따라 바뀜."""
    from coupang_analytics import settlement_seldoc_book as BK
    from coupang_analytics import settlement_seldoc_source as SS
    c = SS.Contract("d1", "셀독 상품공급 OEM", "2026-06-01", "2027-06-01", 0, 500_000, None, "계약", "다라", "이다라", "회사",
                    items=[("목견인기", None, None), ("교정기", 2_000, None)], amount_set=False)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "o.xlsx"
        names = BK.write(path, "다라", [BK.Part(c, _perf(1_000_000), SS.LIVE)], "2026-11-03", "2026-11-12")
        wb = openpyxl.load_workbook(path)
        ws, sm = wb[names[0]], wb[BK.SUMMARY]
        amt, goal = _row_of(ws, "계약금액"), _row_of(ws, "목표 정산 총액")
        top = _row_of(ws, "품목") + 1
        ev = Book(wb)
        assert (ev.value(ws.title, f"F{amt}"), ev.value(ws.title, f"F{goal}"), ev.value(ws.title, "A5")) == (0, 500_000, 500_000)
        assert ev.value(ws.title, "P5") == 0 and ev.value(ws.title, "K5") == 2.0          # 실적 1,000,000 ÷ 목표 500,000
        assert [ev.value(sm.title, f"{x}5") for x in "EFGHI"] == [0, 500_000, 1_000_000, 2.0, 0]
        ws[f"K{top}"], ws[f"N{top}"], ws[f"N{top + 1}"] = 3_000, 1_000, 500                # 담당자 입력(파일 안에서만 · D-491 ④)
        ev = Book(wb)
        items = 3_000 * 1_000 + 2_000 * 500
        assert ev.value(ws.title, f"P{top}") == 3_000_000 and ev.value(ws.title, f"P{top + 2}") == items     # 금액·품목 합계
        assert ev.value(ws.title, f"F{amt}") == items and ev.value(ws.title, f"F{goal}") == items + 500_000 # 빈 계약금액 → 목표
        target = items + 500_000
        assert ev.value(ws.title, "A5") == target and abs(ev.value(ws.title, "K5") - 1_000_000 / target) < 1e-12
        assert ev.value(ws.title, "P5") == target - 1_000_000
        assert ev.value(ws.title, "A8") == "목표 도달율  22.2%" and ev.value(ws.title, "F10") == f"1,000,000원 / {target:,}원"
        bar = ws.conditional_formatting
        rule = next(r for cf in bar for r in cf.rules if str(cf.sqref) == "A9:T9").formula[0]
        assert sum(1 for k in range(1, 21) if ev.formula(ws.title, rule.replace("A9", f"{chr(64 + k)}9"))) == 4   # ROUND(0.222 × 20)
        assert [ev.value(sm.title, f"{x}5") for x in "EFGI"] == [items, target, 1_000_000, target - 1_000_000]   # 요약도 같은 사슬
        assert [ev.value(sm.title, f"{x}6") for x in "EFGI"] == [items, target, 1_000_000, target - 1_000_000]   # 합계 줄
    print("test_input_chain_blank_amount OK")


def test_input_chain_amount_fixed() -> None:
    """계약금액이 있는 계약 = 입력해도 품목 금액·합계만 바뀌고 계약금액·목표·도달율은 계약서 금액 그대로(D-497 ③ · D-491 ③)."""
    from coupang_analytics import settlement_seldoc_book as BK
    from coupang_analytics import settlement_seldoc_source as SS
    c = SS.Contract("d2", "셀독 상품공급 OEM", "2026-06-01", "", 10_000_000, None, None, "계약", "다라", "이다라", "회사",
                    items=[("가방", None, None)])
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "o.xlsx"
        names = BK.write(path, "다라", [BK.Part(c, _perf(2_500_000), SS.LIVE)], "2026-11-03", "2026-11-12")
        wb = openpyxl.load_workbook(path)
        ws = wb[names[0]]
        amt, top = _row_of(ws, "계약금액"), _row_of(ws, "품목") + 1
        assert ws[f"F{amt}"].value == 10_000_000                                          # 숫자 그대로(수식 아님)
        ws[f"K{top}"], ws[f"N{top}"] = 7_000, 2_000
        ev = Book(wb)
        assert ev.value(ws.title, f"P{top + 1}") == 14_000_000                              # 품목 합계는 바뀜
        assert (ev.value(ws.title, "A5"), ev.value(ws.title, "K5"), ev.value(ws.title, "P5")) == (10_000_000, 0.25, 7_500_000)
    print("test_input_chain_amount_fixed OK")


def test_book_summary_order() -> None:
    """계정 da1 계약 4건 = 파일 1개 · 첫 시트 전체 요약 · 진행 중(B3 11-20·B2 12-10 만료) 먼저, 종료(ZS 07-07·B1 09-23 만료) 뒤 ·
    요약 줄 = 계약일·만료일·상태 + 그 계약 시트 값 · 합계 = 줄 합 · 합계 도달율 = 실적 합 ÷ 목표 합."""
    from coupang_analytics import settlement_seldoc_source as SS
    from coupang_analytics import statement_jobs_seldoc as JOB
    with tempfile.TemporaryDirectory() as d:
        opts = _batch_dir(Path(d))
        res = JOB.run_job({**opts, "accounts": ["da1"]}, lambda _m: None)
        assert res["abort"] is None and len(res["files"]) == 1 and len(res["ok"]) == 4, res
        order = [s["id"].split(":")[1] for s in res["sheets"]]
        assert order == [DOC_B3, DOC_B2, DOC_ZS, DOC_B1], order                           # 진행 중(계약일 순) → 종료(계약일 순)
        assert [s["state"] for s in res["sheets"]] == [SS.LIVE, SS.LIVE, SS.ENDED, SS.ENDED]
        wb = openpyxl.load_workbook(res["files"][0])
        assert wb.sheetnames == ["전체 요약"] + [s["sheet"] for s in res["sheets"]], wb.sheetnames
        sm, ev = wb["전체 요약"], Book(wb)
        assert [sm.cell(4, k).value for k in range(1, 10)] == ["계약", "계약일", "만료일", "상태", "계약금액", "목표 정산 총액", "실적", "도달율",
                                                               "남은 금액"]
        db = SS.load_contracts(make_db(Path(d) / "db.xlsx"))
        done = {DOC_B1: 1_000_000, DOC_B2: 2_000_000, DOC_ZS: 700_000, DOC_B3: 0}
        for r, doc in enumerate(order, 5):
            c = db[doc]
            goal = SS.goal_total(c.amount, c.profit)
            want = [c.signed, c.end, SS.state(c, "2026-11-03"), c.amount, goal, done[doc], SS.reach(done[doc], c.amount, c.profit),
                    max(goal - done[doc], 0)]
            got = [sm.cell(r, 2).value, sm.cell(r, 3).value, sm.cell(r, 4).value] + [ev.value(sm.title, f"{x}{r}") for x in "EFGHI"]
            assert got[:6] == want[:6] and abs(got[6] - want[6]) < 1e-12 and got[7] == want[7], (doc, got, want)
        t = 5 + len(order)
        goals = sum(SS.goal_total(db[x].amount, db[x].profit) for x in order)
        assert str(sm.cell(t, 1).value).startswith("합계") and ev.value(sm.title, f"F{t}") == goals
        assert ev.value(sm.title, f"G{t}") == sum(done.values()) and abs(ev.value(sm.title, f"H{t}") - sum(done.values()) / goals) < 1e-12
        assert ev.value(sm.title, f"E{t}") == sum(db[x].amount for x in order)
    print("test_book_summary_order OK")
