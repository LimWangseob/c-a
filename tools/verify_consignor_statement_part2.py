"""위탁자 정산서 검증 — test_t201_cost_unpaid ~ test_d261_e1_pending_not_negative (21개).

verify_consignor_statement_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_consignor_statement_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_consignor_statement_common import (  # noqa: E402
    FIX_COMMON, FIX_FLOW, FIX_KINDS, FIX_SEP, FakeClient, ISSUED, SheetClient, _product, _rg_line,
    decision_text_errors, page_errors, structure_errors, synthetic, texts)

import json
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

from coupang_analytics import settlement_consignor_gsheet as GS  # noqa: E402
from coupang_analytics import settlement_consignor_month as CM  # noqa: E402
from coupang_analytics.settlement_consignor_gsheet_layout import StatementLayoutError  # noqa: E402
from coupang_analytics import settlement_statement_account as AC  # noqa: E402
from coupang_analytics import settlement_fee_rules as FR  # noqa: E402
from coupang_analytics.settlement_consignor_month_cost import BI_CAT, expect_values  # noqa: E402
from coupang_analytics.settlement_consignor_month_dep import dep_rows, flow  # noqa: E402
from coupang_analytics.settlement_consignor_month_sep import separate  # noqa: E402
from coupang_analytics.settlement_consignor_month_out import common_out  # noqa: E402


def test_t201_cost_unpaid() -> None:
    """T-201 ②③(D-443): 밀크런·물류비 중 쿠팡이 아직 안 뺀 몫 = 예정(그 달 최종액 회차 전 · 뒤 달 지급 줄 없음 → 지급일 미정 · 검산 통과) ·
    미납(최종액 회차 뒤 · 뒤 달 지급 줄 최종지급액 모두 0 → 공제 = 쿠팡이 뺀 값 그대로 + 참고 줄) · 확인 필요(뒤 줄에 지급한 돈 있음 → 검산 실패 그대로).
    기대값 = output50 원문 꼴(woolins 2026-10 밀크런 194,000 중 11-13 줄 9,684 · wellbing1107 1월 밀크런 196,900 = 2026-02-06 줄(판매 2025-12-29~31) ·
    kc11345 2026-09 물류비 89,980 중 갚은 22,751)."""
    from coupang_analytics.settlement_consignor_month_calc import unpaid_remarks
    from coupang_analytics.settlement_consignor_month_cost import _milk_by_date, logistics
    from coupang_analytics.settlement_consignor_month_unpaid import milk_settle as _milk_settle

    def milk(lines: list, files: dict, m: str = "2026-10", l25: list | None = None) -> SimpleNamespace:
        st = SimpleNamespace(m=m, d={"milk_files": files, "lines_2025": l25 or []}, lines=lambda: iter(lines), loc=defaultdict(list), chk=[], j=[],
                             cols=defaultdict(lambda: [0.0] * 9), common=[], unpaid={})
        st.cols["P1"][7] = -files[m]
        _milk_settle(st, files[m], _milk_by_date(st), "f.xlsx")
        return st
    octo = [_rg_line("2026-11-06", "2026-10-05", "2026-10-11", 70), _rg_line("2026-11-13", "2026-10-12", "2026-10-18", 70, totalMilkRunDeductionAmount=9_684)]
    st = milk(octo, {"2026-10": 194_000})                                     # 10월 30% 회차 전 = 예정
    assert st.chk[0]["차이"] == 0 and st.chk[0]["지급일 미정"] == 194_000 and not st.unpaid and st.cols["P1"][7] == -194_000, st.chk
    fin30 = [_rg_line("2026-12-01", "2026-10-05", "2026-10-18", 30)]
    st = milk(octo + fin30 + [_rg_line("2026-12-07", "2026-11-02", "2026-11-08", 70)], {"2026-10": 194_000})
    assert st.chk[0]["차이"] == 0 and st.chk[0]["미납"] == 184_316 and st.milk["deducted"] == 9_684, st.chk
    assert round(st.cols["P1"][7]) == -9_684 and [k[0] for k, _a in st.loc["milk"]] == ["2026-11-13"], (st.cols, st.loc)
    assert unpaid_remarks(st) == ["밀크런 미납 184,316원 — 쿠팡 정산에서 빠지지 않은 밀크런(쿠팡 청구 여부 확인 필요 · 이 정산서에 공제하지 않음)"]
    st = milk(octo + fin30 + [_rg_line("2026-12-07", "2026-11-02", "2026-11-08", 70, fin=5_000)], {"2026-10": 194_000})
    assert st.chk[0]["차이"] == 194_000 and not st.unpaid and [j for j in st.j if j.startswith("확인 필요")], st.chk    # 지급한 돈이 있는데 안 뺌
    assert milk([], {"2026-09": 14_960}, "2026-09").chk[0]["차이"] == 0                                    # 픽업 뒤 지급 줄 없음 = 예정
    # 2025 판매 기간 줄(정산일 2026)이 뺀 2026 밀크런 = 대조에 넣음(금액 계산 밖) · 고치기 전 = 못 찾음 196,900
    jan = [_rg_line("2026-02-02", "2026-01-05", "2026-01-11", 70, fin=10)]
    l25 = [(("2026-02-06", "2025-12-29", "2025-12-31", "로켓그로스", 30), {"채널": "로켓그로스", "totalMilkRunDeductionAmount": 196_900})]
    st = milk(jan, {"2026-01": 196_900}, "2026-01", l25)
    assert st.chk[0]["차이"] == 0 and st.chk[0]["공제 지급일"] == "2026-02-06", st.chk

    def cfs(late_fin: float, comp: float = 0) -> SimpleNamespace:
        det = json.dumps([{"settlementPeriodStartDate": "2026-09-05T15:00:00Z", "lastSettlementUnpaidCfsDeductionAmount": 22_751}])
        lines = [_rg_line("2026-10-27", "2026-09-21", "2026-09-27", 70), _rg_line("2026-11-03", "2026-09-28", "2026-09-30", 100),
                 _rg_line("2026-11-13", "2026-10-12", "2026-10-18", 70, fin=late_fin, cfsDeductionDetails=det, totalCfsInventoryCompensationAmount=comp)]
        st = SimpleNamespace(m="2026-09", d={"rg_cost_rows": [{"월(매출인식)": "2026-09", "등록상품ID": "(상품 모름)", "물류비 합계(VAT포함)": 89_980}]},
                             managed=lambda p: False, common=[], loc=defaultdict(list), chk=[], j=[], lines=lambda: iter(lines),
                             pend_line=lambda row, r: False, cols=defaultdict(lambda: [0.0] * 9), unpaid={})
        logistics(st)
        return st
    st = cfs(0)
    assert st.chk[0]["차이"] == 0 and st.chk[0]["미납"] == 67_229 and round(st.common[0][1]) == 22_751, (st.chk, st.common)
    assert cfs(1_707).chk[0]["차이"] == 67_229                                                          # 뒤 줄이 판매 정산금을 지급함 = 확인 필요
    assert cfs(1_707, comp=1_707).chk[0]["미납"] == 67_229                                              # 지급이 재고 보상뿐(11-27 100% 줄) = 뺄 돈 없음 = 미납
    print("test_t201_cost_unpaid OK")


def test_d474_milk_fifo_closed() -> None:
    """D-474 FIFO 닫힘: 원 단위로 맞는 공제가 없는 달(범위 전 옛 청구와 한 줄에 섞임)이라도 뒤 달 밀크런이 원 단위로 빠졌고 그 지급일 전
    다른 달에 안 맞은 달 끝 뒤 공제 ≥ 이 달 파일 합 → 다 빠짐(검산 통과 · 공제 열 그대로) · 뒤 달이 안 맞거나 그 전 공제가 모자라면 확인 필요 그대로.
    기대값 = 실자료 꼴(1월 파일 29,700 · 03-12 줄(판매 01-26~31) 공제 3,194,505 · 2월 파일 35,200 = 04-06 줄 · 노트 T219_tellace83_202601_밀크런29700_원인_261224.md)."""
    from coupang_analytics.settlement_consignor_month_cost import _milk_by_date
    from coupang_analytics.settlement_consignor_month_unpaid import milk_settle as _milk_settle

    def milk(lines: list, files: dict) -> SimpleNamespace:
        st = SimpleNamespace(m="2026-01", d={"milk_files": files, "lines_2025": []}, lines=lambda: iter(lines), loc=defaultdict(list), chk=[], j=[],
                             cols=defaultdict(lambda: [0.0] * 9), common=[], unpaid={})
        st.cols["P1"][7] = -files["2026-01"]
        _milk_settle(st, files["2026-01"], _milk_by_date(st), "f.xlsx")
        return st

    def lines(jan_milk: float, feb_milk: float, late: float = 0) -> list:
        return [_rg_line("2026-03-05", "2026-01-26", "2026-01-31", 70, fin=2_389_802),
                _rg_line("2026-03-12", "2026-01-26", "2026-01-31", 30, fin=5_647_530, totalMilkRunDeductionAmount=jan_milk),
                _rg_line("2026-03-30", "2026-02-23", "2026-02-28", 70, fin=2_647_192),
                _rg_line("2026-04-06", "2026-02-23", "2026-02-28", 30, fin=6_390_202, totalMilkRunDeductionAmount=feb_milk),
                _rg_line("2026-04-20", "2026-03-09", "2026-03-15", 70, fin=1_000, totalMilkRunDeductionAmount=late)]
    files = {"2026-01": 29_700, "2026-02": 35_200}
    st = milk(lines(3_194_505, 35_200), files)
    c = st.chk[0]
    assert c["차이"] == 0 and c["값"] == [29_700, 29_700] and c["공제 지급일"] == "2026-03-12" and c["FIFO 닫힘"] == "2026-02", c
    assert [(k[0], a) for k, a in st.loc["milk"]] == [("2026-03-12", 29_700)] and st.milk["deducted"] == 29_700, st.loc
    assert st.cols["P1"][7] == -29_700 and not st.unpaid and not [j for j in st.j if j.startswith("확인 필요")], (st.cols, st.j)
    st = milk(lines(3_194_505, 35_000), files)                       # 뒤 달이 원 단위로 안 맞음 = 닫힘 확인 안 됨 → 확인 필요 그대로
    assert st.chk[0]["차이"] == 29_700 and not st.loc["milk"] and [j for j in st.j if j.startswith("확인 필요")], st.chk
    st = milk(lines(20_000, 35_200, late=15_000), files)             # 닫힌 지급일 전 안 맞은 공제 20,000 < 29,700(뒤 04-20 줄은 안 셈) → 확인 필요
    assert st.chk[0]["차이"] == 29_700 and not st.loc["milk"], st.chk
    print("test_d474_milk_fifo_closed OK")


def test_t179_cfs_no_line_period() -> None:
    """T-179 ⑩: 지급 줄이 없는 정산주기의 물류비 = 뒤 줄 상세(cfsDeductionDetails)가 갚은 금액과 원 단위로 같으면 통과 · 다르면 실패 그대로.
    기대값 = WBpeak 2026-02 원문(리포트 147,647 = 줄 칸 139,271 + 02-01 하루 주기 8,376)."""
    from coupang_analytics.settlement_consignor_month_cost import logistics

    def run(paid: int, own_start: str = "2026-02-02", late_fin: int = 1) -> SimpleNamespace:
        own = {"채널": "로켓그로스", "totalStorageFeeDeductionAmount": 139_271}
        late = {"채널": "로켓그로스", "cfsDeductionDetails": json.dumps([{"settlementPeriodStartDate": "2026-01-31T15:00:00Z", "settlementPeriodEndDate": "2026-01-31T15:00:00Z",
                                                                    "lastSettlementUnpaidCfsDeductionAmount": paid}]), "최종지급액": late_fin}
        lines = [(("2026-03-12", own_start, "2026-02-08", "로켓그로스", 70), ["", "", "2026-03-12", own_start, "2026-02-08", 70, "지급 완료"], own),
                 (("2026-03-19", own_start, "2026-02-08", "로켓그로스", 30), ["", "", "2026-03-19", own_start, "2026-02-08", 30, "지급 완료"], {"채널": "로켓그로스"}),
                 (("2026-04-06", "2026-03-02", "2026-03-08", "로켓그로스", 70), ["", "", "2026-04-06", "2026-03-02", "2026-03-08", 70, "지급 완료"], late)]
        st = SimpleNamespace(m="2026-02", d={"rg_cost_rows": [{"월(매출인식)": "2026-02", "등록상품ID": "P1", "물류비 합계(VAT포함)": 147_647}]}, managed=lambda p: False,
                             common=[], loc=defaultdict(list), chk=[], j=[], lines=lambda: iter(lines), pend_line=lambda row, r: False,
                             cols=defaultdict(lambda: [0.0] * 9), unpaid={})
        logistics(st)
        return st
    st = run(8_376)
    assert st.chk[0]["차이"] == 0 and st.cfs["noline"] == 8_376 and st.loc["cfs"][-1][0][0] == "2026-04-06", (st.chk, st.loc)
    assert run(8_000).chk[0]["차이"] == 376
    assert run(8_376, "2026-02-01").chk[0]["차이"] == 8_376           # 그 주기 줄이 있으면 줄 칸으로 봐야 함(갚은 금액을 더하지 않음)


def test_t179_cash_reference() -> None:
    """T-179 ⑩: 참고 대조(실제 지급액 = 줄 공식) — 보류 해제액·줄 생성 전 금액·지급 끝난 윙 음수 회차·추가지급 줄을 원문 값으로 넣으면 0 · 그 밖의 차이는 그대로.
    기대값 = 쿠팡 원문(Difpick 5월 해제 9,724,088 · bux1004 11월 생성 전 13,834 · guarisen2024 7월 음수 −52,343 · freewin7777 추가지급 117,960)."""
    from coupang_analytics.settlement_consignor_month_dep import _cash_reference
    from coupang_analytics.settlement_consignor_month_out import cash_gap

    def run(rows: list, gen: dict) -> int:
        lines, info = [], []
        for day, start, status, pay, rel, parts, final, extra in rows:
            row = ["", "윙", day, start, start, 100 if extra else 70, status]
            r = {"채널": "윙", "최종지급액": final, "정산일": day, "기간 시작": start, "기간 끝": start, "지급비율": 100 if extra else 70,
                 "targetAmount": 0 if extra else pay, "paidAmount": 0 if extra else pay, "pendingAmount": rel}
            lines.append(((day, start, start, "윙", 70), row, r))
            info.append((status.split(" ·")[0], "윙", start[:7], pay, rel, Counter(parts), row))
        st = SimpleNamespace(m="2026-05", d={"line_info": info, "L_gen": gen}, lines=lambda: iter(lines), loc={}, pay_ch=Counter({"윙": sum(x[3] for x in rows) + sum(gen.values())}))
        _cash_reference(st)
        return cash_gap(st.cash)
    sale = ("2026-06-30", "2026-05-04", "지급 완료", 100_000, 0, {AC.AD: 30_000}, 70_000, False)
    assert run([sale, ("2026-07-20", "2026-05-11", "지급 완료 · 보류 해제", 0, 9_724_088, {}, 9_724_088, False)], {}) == 0
    assert run([sale], {("윙", "2026-05"): 13_834}) == 0
    assert run([sale, ("2026-07-01", "2026-05-18", "지급 완료", 0, 0, {AC.AD: 52_343, AC.PM3: -52_343}, -52_343, False)], {}) == 0
    assert run([sale, ("2026-05-13", "2026-05-13", "지급 완료 · 추가지급", 0, 0, {}, 117_960, True)], {}) == 0
    assert run([(*sale[:6], 69_990, False)], {}) == 10                       # 설명 안 되는 10원 = 그대로 실패
    assert run([("2026-07-01", "2026-05-18", "예정", 0, 0, {AC.AD: 52_343}, -52_343, False)], {}) == 0      # 예정 음수 = 줄 공식 그대로(D-319)


def test_t179_pending_rg_missing_70() -> None:
    """T-179 ⑩: 정산 예정 로켓그로스 — 70% 줄을 못 받은 판매 주는 30% 줄의 할인·수수료(기간 전체 값 · 두 줄이 같음)로. 정산 금액은 그대로.
    기대값 = bux1004 2026-10 원문(판매 600,930 · 쿠폰 81,630 + 97,700 · 수수료 22,779 + 27,326 · 정산 371,495 → 차 0)."""
    from coupang_analytics.settlement_consignor_month_calc import _pend_rg

    def row(start, end, pct_, coupon, fee):
        return None, ["", "", "x", start, end], {"채널": "로켓그로스", "지급비율": pct_, "totalSellerDiscount": coupon, "totalTakeRateAmountWithVat": fee}
    pl = [row("2026-10-19", "2026-10-25", 30, 81_630, 22_779), row("2026-10-26", "2026-10-31", 70, 97_700, 27_326), row("2026-10-26", "2026-10-31", 30, 97_700, 27_326)]
    st = SimpleNamespace(chk=[])
    cf, est, _how = _pend_rg(st, pl, 600_930, 371_495, SimpleNamespace(opts={"v": (600_930, 371_495)}))
    assert st.chk[0]["차이"] == 0 and cf("v") == (179_330, 50_105) and not est, (st.chk, cf("v"))


def _line(ch: str, s: str, e: str, bi: dict | None = None) -> tuple:
    row = ["", "", "2026-12-01", s, e, "70"]
    return (row[2], s, e, ch, row[5]), row, {"채널": ch, **({BI_CAT[2:]: json.dumps(bi)} if bi else {})}


def _expect_st(m: str, basis: str, common: list, lines: list, pend: bool = True) -> SimpleNamespace:
    """pend = 그 달 정산 예정분(pend_info · 정산서 상태 '정산 예정 포함'과 같은 근거) 있음."""
    return SimpleNamespace(m=m, basis=basis, common=common, j=[], share=0.5, reg_share=0.4, fixed_reg={"비중": 0.4}, lines=lambda: iter(lines),
                           pend_info=[{"항목": "1~4 로켓그로스 정산 예정"}] if pend else [])


def test_expect_values() -> None:
    """T-121: 입력 없음 = 숫자 없이 비고 · 74 = BI 쓰는 계정의 '정산 예정분 남은 달'만(통제 11-19 · 지급 끝난 달 = 없음 · 조각 0 이어도 근거·판단 문장) ·
    9 BI 줄 note = 그 줄 금액 있을 때만(금액 없는 줄 안 만듦 D-081) · 줄 없는 기간 = 근거만 · 금액 변화 0."""
    lines = [_line("로켓그로스", "2026-10-01", "2026-10-26", bi={"2026-10": 20_228}), _line("윙", "2026-10-01", "2026-10-31"),
             _line("윙", "2026-09-28", "2026-09-30")]
    st = _expect_st("2026-10", "2026-11-15", [("비즈니스 인사이트 이용료", 20_228.0, BI_CAT), ("윙 지급 차감 — 판매자서비스이용료", 55_000.0, "w:" + AC.SVC)], lines)
    expect_values(st)
    assert FR.NO_INPUT in st.bi_note and "SV-BI-SUB" in st.bi_note, st.bi_note
    assert any("20,228" in j and FR.NO_INPUT in j for j in st.j), st.j
    assert set(st.expect) == {"74 비즈니스 인사이트 남은 청구", "45·76 보관비(세이버 체험 · 시작 창 B=A)", "신규-03 입출고비·배송비 할인가"}, st.expect
    assert all(v["예상값"] is None and FR.NO_INPUT in v["비고"] for v in st.expect.values()), st.expect
    assert st.expect["45·76 보관비(세이버 체험 · 시작 창 B=A)"]["기간"] == "2026-10-27~2026-10-31"     # 윙 = 달 끝까지 줄 있음 → 4 없음
    items, applied = common_out(st)
    notes = {x["name"]: x.get("note") for x in items}
    assert notes.pop("비즈니스 인사이트 이용료") == st.bi_note and not any(notes.values()), notes
    bi = next(x for x in items if x["key"] == "bi")
    assert (bi["coupang_amount"], bi["applied_amount"]) == (20_228, -8_091) and sum(applied) == -8_091 - 22_000, (bi, applied)
    # 이번 달(기준일 11-15) · BI 조각 없음 · 윙 줄 11-09 까지 → 4 = R1 + '판매자 접수면 편도일 수 있음' · 로켓그로스 줄 없음(채널 안 씀) → 45·76 없음
    st = _expect_st("2026-11", "2026-11-15", [], [_line("윙", "2026-11-03", "2026-11-09")])
    expect_values(st)
    assert st.bi_note == "" and st.j == [] and list(st.expect) == ["4 반품배송비(구매확정 전 · 고객 귀책)"], st.expect
    e4 = st.expect["4 반품배송비(구매확정 전 · 고객 귀책)"]
    assert e4["기간"] == "2026-11-10~2026-11-14" and "판매자 접수면 편도일 수 있음" in e4["비고"] and FR.NO_INPUT in e4["비고"], e4
    assert all(x.get("note") is None for x in common_out(st)[0])
    # 이번 달 첫 주 · 그 달 줄 0개지만 채널은 씀(앞 달 줄) → 달 1일부터 · 기준일이 달 1일 = 줄 없는 기간 없음
    st = _expect_st("2026-11", "2026-11-05", [], [_line("로켓그로스", "2026-10-27", "2026-10-31")])
    expect_values(st)
    assert st.expect["신규-03 입출고비·배송비 할인가"]["기간"] == "2026-11-01~2026-11-04", st.expect
    st = _expect_st("2026-11", "2026-11-01", [], [_line("로켓그로스", "2026-10-27", "2026-10-31")])
    expect_values(st)
    assert st.expect == {}, st.expect
    # 지난 달 구멍(그 주 판매 없음 · 뒤 줄 있음) = 줄 없는 기간 아님 — 기간 = 채널 전체 마지막 줄 끝 뒤(구매확정 전·이번 주 D-279 ③)
    st = _expect_st("2026-08", "2026-11-15", [], [_line("윙", "2026-08-03", "2026-08-09"), _line("윙", "2026-11-02", "2026-11-08")])
    expect_values(st)
    assert st.expect == {}, st.expect
    # 74 ① 지급 끝난 달(정산 예정분 없음) · 조각 있음 = 비고·판단 문장·근거 없음
    bi_lines = [_line("로켓그로스", "2026-09-01", "2026-11-14", bi={"2026-01": 108_900})]
    st = _expect_st("2026-01", "2026-11-15", [("비즈니스 인사이트 이용료", 108_900.0, BI_CAT)], bi_lines, pend=False)
    expect_values(st)
    assert st.bi_note == "" and st.j == [] and "74 비즈니스 인사이트 남은 청구" not in st.expect, (st.bi_note, st.j, st.expect)
    assert all(x.get("note") is None for x in common_out(st)[0])
    # 74 ② 정산 예정분 남은 달 · 조각 0(쿠팡이 아직 안 뺌) · BI 쓰는 계정(다른 달 조각) = 근거·판단 문장 있음 · 9 BI 줄 금액 0 → 줄 비고 없음
    st = _expect_st("2026-10", "2026-11-15", [], bi_lines)
    expect_values(st)
    e74 = st.expect["74 비즈니스 인사이트 남은 청구"]
    assert e74["쿠팡이 뺀 조각"] == 0 and e74["예상값"] is None and FR.NO_INPUT in e74["비고"], e74
    assert any("0원" in j and FR.NO_INPUT in j for j in st.j), st.j
    assert all(x.get("note") is None for x in common_out(st)[0])
    # 74 BI 안 쓰는 계정(어느 줄에도 조각 없음) · 정산 예정분 있음 = 74 없음
    st = _expect_st("2026-10", "2026-11-15", [], [_line("로켓그로스", "2026-09-01", "2026-11-14")])
    expect_values(st)
    assert "74 비즈니스 인사이트 남은 청구" not in st.expect and st.j == [], st.expect


def test_flow_fixed() -> None:
    """D-343: 어디로 갔나요 = 늘 4줄(값 없으면 0)."""
    st = SimpleNamespace(basis="2026-11-15")
    rows = [{"date": "2026-10-10", "desc": "쿠팡 입금 완료", "amount": 1_000, "_status": "지급 완료"}]
    got = flow(st, rows)
    assert [x["name"] for x in got] == FIX_FLOW and [x["amount"] for x in got] == [1_000, 0, 0, 0], got


def _add(day: str, vid: str, amt: int, status: str = "PAID") -> dict:
    return {"지급일": day, "옵션ID": vid, "지급금액": amt, "지급구분": status}


def _sep_st(m: str, rows: list, managed: set, basis: str = "2026-11-15") -> SimpleNamespace:
    return SimpleNamespace(m=m, mk=m.replace("-", ""), basis=basis, j=[], order_pids={}, is_m=lambda p: False, is_mv={v: True for v in managed},
                           d={"v": {"favorable": {}}, "add": {"줄": rows}, "extras": []})


def test_t125_additional_pay() -> None:
    """T-125 A1(D-236 별도 입금 = 정산 금액에 넣음 · D-308 ① 추가지급 = finalRewardAmount · 보류 해제와 따로): 10 셋째 줄 '추가지급 (관리 상품 몫)' =
    이 달 지급일 PAID 줄의 관리 옵션 금액(옛 엑셀과 같은 옵션 → 관리 VID · 계약일로 안 자름 D-427) · '이번 계산에 안 넣음' 문장 없음 · 날짜별 표 = 지급일 줄
    '쿠팡 추가지급' · 기준일 뒤·지급일 없음 = '(지급일 미정)'(D-294 ②) · 지급일 없는 줄 = 확인 필요 문장.
    실자료 모양 = output38 검증자료 roum0502 202610 PAID 16,897(옵션 95878257194 · 10-22) · freewin7777 202611 PAID 117,960(11-13)."""
    rows = [_add("2026-10-22", "95878257194", 16_897), _add("2026-10-30", "111", 5_000), _add("2026-10-25", "95878257194", 7_000, "REJECT"),
            _add("2026-11-13", "96036856804", 117_960)]
    st = _sep_st("2026-10", rows, managed={"95878257194"})
    separate(st)
    assert [n for n, _ in st.sep] == FIX_SEP and st.sep[2][1] == 16_897, st.sep    # 관리 밖 5,000 · 반려 7,000 · 11월 지급 = 안 넣음
    assert not [j for j in st.j if "이번 계산에 안 넣음" in j], st.j
    rows_d = dep_rows(SimpleNamespace(dep_raw={}, unlocated={}, fast={"지급일": []}, fav_rows=[], add_rows=st.add_rows), 0,
                      [(n, round(a)) for n, a in st.sep])
    assert [(r["date"], r["amount"], r["_status"]) for r in rows_d] == [("2026-10-22", 16_897, "지급 완료")], rows_d
    assert [x["amount"] for x in flow(SimpleNamespace(basis="2026-11-15"), rows_d)] == [16_897, 0, 0, 0]
    later = _sep_st("2026-11", [_add("2026-11-13", "96036856804", 117_960), _add("", "96036856804", 300)], managed={"96036856804"}, basis="2026-11-10")
    separate(later)
    assert later.sep[2][1] == 117_960 and later.add_rows == [(None, 117_960)], (later.sep, later.add_rows)
    assert any("지급일 없는 1줄 300원" in j for j in later.j), later.j
    rows_d = dep_rows(SimpleNamespace(dep_raw={}, unlocated={}, fast={"지급일": []}, fav_rows=[], add_rows=later.add_rows), 0,
                      [(n, round(a)) for n, a in later.sep])
    assert [(r["date"], r["amount"], r["_status"]) for r in rows_d] == [("(지급일 미정)", 117_960, "예정")], rows_d
    assert [x["amount"] for x in flow(SimpleNamespace(basis="2026-11-10"), rows_d)] == [0, 0, 117_960, 0]


def _ship_st(m: str, prows: list, file_rows: list) -> SimpleNamespace:
    cols: dict = defaultdict(lambda: [0.0] * 9)
    return SimpleNamespace(m=m, opt2pid={}, j=[], chk=[], ship_stats=0, cols=cols, allsales=defaultdict(float),
                           managed=lambda p: p == "P1", vid_pid=lambda v: "", d={"file_rows": file_rows, "v": {}, "prows": prows})


def test_d391_unknown_ship_same_month_wing_ratio() -> None:
    """D-391 ④(소유자 11-23 "로그인 비번 오류로 안됨, 다른 계정에서 도출된 산출식을 적용할것.") — 같은 주문 상품·반품 조회로도 상품을 못 찾은
    윙 배송비 줄 = 그 달 윙 상품 정산금 비율로 상품에 나눔 → 관리 몫 = '같은 달 윙 상품 정산금 관리 비율'(ⓒ · 다른 계정 반품 조회 169줄 백테스트 오차
    합 최소 `output\\_검증_261117_정산끝난달\\결과_1_배송비.md` 3·6절 · D-269). 그 달 윙 상품 정산이 없으면 금액에 넣지 않고 '확인 필요' 문장.
    기대값 = 손 계산(배송비 6,000 · 수수료 198 · 정산 5,802 = gbseller808 실측 줄 모양 · 관리 비율 30,000/100,000 = 0.3)."""
    from coupang_analytics.settlement_consignor_month_calc import ships

    def prow(ym: str, pid: str, wing_settle: int) -> dict:
        return {"월(매출인식)": ym, "등록상품ID": pid, "윙 정산금액": wing_settle, "쿠팡 정산금액 합계(부가비용 차감 전)": wing_settle}

    def frow(oid: str, day: str) -> tuple:     # (파일, 판매 방식, 종류, 기간 시작, 기간 끝, 주문, 상품, 옵션, 상품명, 수량, 판매, 쿠폰, 수수료, 정산, 구매확정, 구분, 총액)
        return (0, "윙", "주정산", day, day, oid, "", "", "", 0, 6_000, 0, 198, 5_802, day, "판매", 6_000)
    prows = [prow("2026-02", "P1", 30_000), prow("2026-02", "P2", 70_000), prow("2026-02", "배송비", 5_802)]
    st = _ship_st("2026-02", prows, [frow("X", "2026-02-10")])
    ships(st)
    assert [round(x, 1) for x in st.ship_m] == [1_800.0, 1_740.6] and st.ship_all == [6_000, 5_802], (st.ship_m, st.ship_all)
    assert [round(x, 1) for x in st.cols["P1"][1:5]] == [1_800.0, 0.0, -59.4, 0.0] and "P2" not in st.cols, dict(st.cols)
    assert round(st.allsales["P1"], 1) == 1_800.0 and round(st.allsales["P2"], 1) == 4_200.0, st.allsales
    assert any("D-391" in j for j in st.j) and not [j for j in st.j if "금액에 넣지 않음" in j], st.j
    none = _ship_st("2026-04", [prow("2026-04", "P1", 0)], [frow("Z", "2026-04-10")])   # 그 달 윙 상품 정산 없음
    ships(none)
    assert none.ship_m == [0, 0] and any("확인 필요" in j and "금액에 넣지 않음" in j for j in none.j), (none.ship_m, none.j)


def test_failed_checks() -> None:
    cash = "검산(실제 = 정산금액 − 공제 − 판매 조정)"
    d = {"checks": [{"검사": "a", "차이": 0}, {"검사": "b", "차이": 0.6}, {"검사": "c", "차이": -1}, {"검사": "참고", cash: 2}]}
    assert [c["검사"] for c in CM.failed_checks(d)] == ["c", "참고"]


def test_load_judge() -> None:
    """D-478: 판정표 2개 = 필수 — 파일 없음 = JudgeMissing(시작 전 중단 · 사유에 파일 이름) · 빈 표 {} 파일 = 판정 0건(정상) · 입력 확인 = 빠진 이름."""
    with tempfile.TemporaryDirectory() as tmp:
        assert CM.missing_judges(Path(tmp)) == [CM.ADDED_FILE, CM.NAMES_FILE]
        for absent in (CM.ADDED_FILE, CM.NAMES_FILE):
            try:
                CM.load_judge(inputs=Path(tmp))
            except CM.JudgeMissing as exc:
                assert absent in str(exc) and "D-478" in str(exc), exc
            else:
                raise AssertionError("판정표 없는데 계산함")
            (Path(tmp) / absent).write_text("{}", encoding="utf-8")
        assert CM.missing_judges(Path(tmp)) == []
        j = CM.load_judge(inputs=Path(tmp))
        assert j.added == {} and j.names == {}, j
        (Path(tmp) / CM.NAMES_FILE).write_text(json.dumps({"_설명": "x", "aid1": [{"표시 이름": "가"}]}, ensure_ascii=False), encoding="utf-8")
        j = CM.load_judge(inputs=Path(tmp))
        assert j.names == {"aid1": [{"표시 이름": "가"}]} and j.added == {}


def test_sale_months_2025_excluded() -> None:
    """D-328·D-329: 판매 달(매출인식·구매확정)이 2025 = 정산 밖 → 판매 달 목록에도 없음(상품별 월별·정산 예정 둘 다)."""
    def prow(ym: str, wing: int) -> dict:
        return {"월(매출인식)": ym, "윙 판매액": wing, "로켓그로스 매출금액": 0, "쿠팡 정산금액 합계(부가비용 차감 전)": 0}
    src = {"prows": [prow("2025-12", 5_000), prow("2026-01", 3_000), prow("2026-02", 0)],
           "u": [("로켓그로스", "2025-11", 1_000, 900, "예정", ""), ("윙", "2026-03", 2_000, 1_800, "예정", ""),
                 ("윙", "-", 0, 0, "자료 없음", "")]}
    assert CM.sale_months(src) == ["2026-01", "2026-03"], CM.sale_months(src)


def test_render() -> None:
    ds = [synthetic(True), {**synthetic(False), "account": "synth02", "ceo": "합성 위탁자 둘"}]
    for d in ds:
        assert GS.check(d) == [], (d["account"], GS.check(d))
    plan = GS.build_statement(ds, ISSUED)
    assert [t.kind for t in plan.tabs] == ["summary", "consignor", "consignor", "evidence"] and [t.gid for t in plan.tabs] == [1000, 1001, 1002, 1003]
    assert plan.tabs[0].member_gids == [1001, 1002] and plan.tabs[1].title == "9월 합성 위탁자 (synth01)"
    errs = structure_errors(plan) + page_errors(plan) + decision_text_errors(plan)
    assert not errs, errs
    fake = FakeClient()
    GS.write_statement(fake, ds, ISSUED)
    setup = fake.calls[0]
    assert [next(iter(r)) for r in setup] == ["addSheet"] + ["deleteSheet"] * 3 + ["addSheet"] * 4 + ["deleteSheet"]
    assert len(fake.calls) == 1 + len(plan.tabs)


def test_overflow() -> None:
    """상품 40·입금 25줄을 0원으로 늘림(합계 불변) → 3쪽 이상 · 쪽 높이 지킴 · '(계속)' 머리 · 줄 빠짐·중복 없음 · 합계 줄 1번."""
    d = synthetic(True)
    d["products"] += [_product(f"합성 넘침 {i:02d} 이름이 조금 긴 상품 (옵션 포함)", [0] * 8) for i in range(40)]
    d["deposits"] += [{"date": "2026-09-30", "desc": f"합성 입금 {i}", "amount": 0} for i in range(25)]
    plan = GS.build_statement([d], ISSUED)
    t = plan.tabs[1]
    assert t.pages >= 3, t.pages
    assert not (page_errors(plan) + structure_errors(plan))
    cells = [s for s, _ in texts(t.requests)]
    assert "정산 상세 (계속)" in cells
    assert all(sum(s.startswith(f"합성 넘침 {i:02d} ") for s in cells) == 1 for i in range(40))
    assert all(cells.count(f"합성 입금 {i}") == 1 for i in range(25))
    assert cells.count("합계 (= 1쪽)") == 2 and cells.count("상품") >= 2     # 상품 3쪽부터 → 2쪽 합계 + 상품 쪽 합계(승인 샘플)


def _relines(d: dict, prods: list[dict]) -> dict:
    """상품 줄을 바꾸고 1~8·6 종류별·정산 금액·어디로 갔나요·입금 내역을 그 합에 맞춤(검산 통과 유지)."""
    d = json.loads(json.dumps(d))
    d["products"] = prods
    for x in d["lines"]:
        x["amount"] = sum(p[f"c{x['no']}"] for p in prods)
        x["pending"] = sum((p.get("pending") or {}).get(f"c{x['no']}", 0) for p in prods)
    L6, P6 = d["lines"][5]["amount"], d["lines"][5]["pending"]
    for k in d["rg_kinds"]:
        k["amount"] = P6 if k.get("pending") else 0
    d["rg_kinds"][0]["amount"] = L6 - P6
    d["product_subtotal"] = sum(p["subtotal"] for p in prods)
    d["settle_amount"] = d["product_subtotal"] + d["common"]["total_applied"] + sum(x["amount"] for x in d["separate"])
    d["pending_total"] = sum(x["pending"] for x in d["lines"])
    d["status"], d["pending_detail"] = ("정산 예정 포함", [{"방법": "합성"}]) if d["pending_total"] else ("확정", [])
    for f in d["flow"]:
        f["amount"] = 0
    d["flow"][0]["amount"] = d["settle_amount"]
    d["deposits"] = [{"date": "2026-09-10", "desc": "합성 입금", "amount": d["settle_amount"]}]
    return d


def _labels(t) -> list[str]:
    """정산서에서 계정·달마다 같아야 하는 글자(숫자·상품명·날짜·회사 뺌)."""
    fixed = set(FIX_KINDS + FIX_COMMON + FIX_SEP + FIX_FLOW)
    return [s for s, _ in texts(t.requests) if s in fixed]


def test_fixed_render() -> None:
    """D-343: 확정·정산 예정 두 계정 = 고정 줄 이름·순서 같음 · 고정 줄 모두 있음 · 값 0 = 공란(숫자 0 칸 없음) · '이번 기간 없음'·'끝전' 없음 · 바닥 문구."""
    a = synthetic(True)
    b = {**synthetic(False), "account": "synth02", "ceo": "합성 위탁자 둘"}
    b["separate"] = [{"name": FIX_SEP[0], "amount": 0}, {"name": FIX_SEP[1], "amount": 1_000}, {"name": FIX_SEP[2], "amount": 500}]
    plan = GS.build_statement([a, b], ISSUED)
    ta, tb = plan.tabs[1], plan.tabs[2]
    assert _labels(ta) == _labels(tb) and sorted(set(_labels(ta))) == sorted(set(FIX_KINDS + FIX_COMMON + FIX_SEP + FIX_FLOW)), _labels(ta)
    for t in (ta, tb):
        joined = "\n".join(s for s, _ in texts(t.requests))
        assert "이번 기간 없음" not in joined and "끝전" not in joined, t.title
        assert "금액이 없는 항목은 비워 두었습니다" in joined and "쿠팡 미확정 금액 포함" in joined and "별도 입금 포함" in joined, t.title
        zeros = [v for r in t.requests for row in r.get("updateCells", {}).get("rows", []) for v in row["values"]
                 if v.get("userEnteredValue", {}).get("numberValue") == 0]
        assert not zeros, (t.title, len(zeros))
    bad = {**a, "rg_kinds": a["rg_kinds"][:2] + [{"name": "끝전", "amount": a["lines"][5]["amount"] - sum(k["amount"] for k in a["rg_kinds"][:2])}]}
    try:                                                    # 옛 가변 자료(줄이 생기고 빠짐) = 그리지 않고 중단
        GS.build_statement([bad], ISSUED)
        raise AssertionError("고정 형식 아닌 자료인데 그려짐(D-343)")
    except StatementLayoutError:
        pass


def _prods(n: int, pend: bool) -> list[dict]:
    return [_product(f"합성 상품 {i:02d}", [1_000, 0, -100, 0, 0, 0, 0, 0], [1_000, 0, -100, 0, 0, 0, 0, 0] if pend else None) for i in range(n)]


def test_product_pages() -> None:
    """상품 줄 쪽 규칙(승인 샘플): 2쪽에 다 들어가면 2쪽(모두 2쪽) · 아니면 전부 3쪽부터 + 2쪽 안내 · 상품 쪽 한 장 = 이름 한 줄 35개 / 회색 함께 19개."""
    base = synthetic(False)
    for n, pend, pages in ((2, False, 2), (9, True, 3), (35, False, 3), (36, False, 4), (19, True, 3), (20, True, 4)):
        d = _relines(base, _prods(n, pend))
        assert GS.check(d) == [], GS.check(d)
        plan = GS.build_statement([d], ISSUED)
        t = plan.tabs[1]
        cells = [s for s, _ in texts(t.requests)]
        assert t.pages == pages, (n, pend, t.pages)
        assert not (page_errors(plan) + structure_errors(plan)), (n, pend)
        moved = any(f"상품 {n}개 — 상품별 줄은 3쪽부터" in s for s in cells)
        assert moved == (pages > 2), (n, pend, moved)
        assert all(cells.count(f"합성 상품 {i:02d}") == 1 for i in range(n)), (n, pend)
        assert cells.count("합계 (= 1쪽)") == (2 if moved else 1) and cells.count("└ 정산 예정(쿠팡 미확정)") == (2 if moved else 1) + (n if pend else 0)


def test_unsplittable() -> None:
    """한 줄이 한 쪽보다 큼(나눌 수 없음) = 중단(무한 반복 없음)."""
    d = synthetic(True)
    d["products"][1]["name"] = "합성 아주 긴 상품 이름 " * 300
    try:
        GS.build_statement([d], ISSUED)
    except StatementLayoutError:
        return
    raise AssertionError("한 쪽보다 큰 줄인데 중단 안 됨(무한 반복 위험)")


def test_check_reject() -> None:
    d = synthetic(True)
    d["settle_amount"] += 1
    assert len(GS.check(d)) >= 3, GS.check(d)            # 정산 금액 · 어디로 갔나요 · 입금 내역
    fake = FakeClient()
    try:
        GS.write_statement(fake, [d], ISSUED)
        raise AssertionError("검산 실패인데 쓰기 예외 없음")
    except GS.StatementCheckError:
        pass
    assert fake.calls == []


def test_multi_month() -> None:
    fake = FakeClient()
    try:
        GS.write_statement(fake, [synthetic(True), synthetic(False, "2026-10")], ISSUED)
        raise AssertionError("여러 판매 달인데 쓰기 거부 안 됨(D-241 ⑥)")
    except GS.StatementCheckError:
        pass
    assert fake.calls == []


def test_d242_change_log_tab_kept() -> None:
    """D-242 ③ 탭 = 요약 · 위탁자별 · 맨 끝 '변경 기록' — 매일 다시 그려도 '변경 기록' 탭은 지우지 않고 맨 끝 그대로(T-147 ①)."""
    names = ["9월 요약", "9월 합성 위탁자 (synth01)", "9월 근거"]
    for old in ([(1000, names[0]), (1001, names[1]), (1002, names[2]), (77, "변경 기록")],       # 맨 끝
                [(77, "변경 기록"), (1000, names[0]), (5, "옛 탭")],                           # 사람이 앞으로 옮김
                [(77, "변경 기록")]):                                                           # 그 탭만
        c = SheetClient(old)
        GS.write_statement(c, [synthetic(True)], ISSUED)
        assert [t for _, t in c.tabs] == [*names, "변경 기록"], c.tabs
        assert c.tabs[-1][0] == 77 and 77 not in c.deleted, (c.tabs, c.deleted)
    c = SheetClient([(0, "시트1")])                                                           # 없으면 만들지 않음(칸 내용 결정 없음)
    GS.write_statement(c, [synthetic(True)], ISSUED)
    assert [t for _, t in c.tabs] == names, c.tabs
    c = SheetClient([(1001, "변경 기록"), (0, "시트1")])                                        # 번호가 새 탭과 겹침 = 쓰기 전 중단
    try:
        GS.write_statement(c, [synthetic(True)], ISSUED)
        raise AssertionError("'변경 기록' 탭 번호 겹침인데 중단 안 됨")
    except GS.StatementCheckError as exc:
        assert "변경 기록" in str(exc), exc
    assert c.calls == []
    print("test_d242_change_log_tab_kept OK")


def test_d261_e1_pending_not_negative() -> None:
    """D-261 ① E1(CURRENT_RULES 12절): 2쪽 상품 줄(이름 묶은 뒤)의 정산 예정 판매 ≥ 0 — 음수면 검산 실패(사유에 상품·금액) · 0 = 통과 ·
    확정 달(정산 예정 없음)의 확정 판매 음수는 대상 아님 · 다른 열(쿠폰·수수료 음수)은 대상 아님. 관리 비율 0~100% 밖 = D-262 ③(계산 쪽)."""
    assert GS.check(synthetic(True)) == [] and GS.check(synthetic(False)) == []
    d = synthetic(True)
    b = d["products"][1]
    a = d["products"][0]["pending"]
    a["c1"] += 270_499                                                                         # 합계는 맞춘 채 한 상품만 음수(sg0141n 11월 −270,499)
    a["subtotal"] += 270_499
    b["pending"] = {**{f"c{k}": 0 for k in range(1, 9)}, "c1": -270_499, "subtotal": -270_499}
    errs = GS.check(d)
    assert len(errs) == 1 and "합성 상품 나" in errs[0] and "-270,499" in errs[0] and "E1" in errs[0], errs
    fake = FakeClient()
    try:
        GS.write_statement(fake, [d], ISSUED)
        raise AssertionError("E1 검산 실패인데 쓰기 예외 없음")
    except GS.StatementCheckError:
        pass
    assert fake.calls == []
    a["c1"] -= 270_499
    a["subtotal"] -= 270_499
    b["pending"].update(c1=0, subtotal=0)
    assert GS.check(d) == []
    # D-405(소유자 11-25 (가)): 로켓그로스 음수 = 쿠팡 순액 그대로 통과 · 윙 음수 = 막음(합이 양수여도)
    b["pending"].update(c1=-78_000, c2=78_000, wing_c1=0)
    a["c1"] += 78_000
    a["c2"] -= 78_000
    assert GS.check(d) == [], GS.check(d)
    b["pending"].update(c1=200, c2=-200, wing_c1=-1)
    a["c1"] -= 78_200
    a["c2"] += 78_200
    errs = GS.check(d)
    assert len(errs) == 1 and "E1" in errs[0] and "합성 상품 나" in errs[0] and "윙" in errs[0], errs
    print("test_d261_e1_pending_not_negative OK")
