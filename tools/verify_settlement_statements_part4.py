"""위탁정산서 계산 규칙 검증 — D-471 관리대상 계약 체결일부터 누적(소유자 2026-12-23 19:39·19:52 답 1~4).

기대값 = 소유자 답에서 뽑음(코드에서 뽑지 않음): ① 기준일 = 관리대상 계약 중 가장 이른 체결일 ② 출처 = 셀독 계약 DB(판정표 대상) → 신규계약자현황 → 없음
③ 체결일 전 결제 주문 = 관리 판매·정산금에서 뺌 · 월 단위 공제 = 계약 달 통째로 · 계약 달 앞 달·체결일 전에 끝난 지급 줄 = 뺌 ④ 계약 전 달 월 정산서 없음.
실행은 verify_settlement_statements_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_statements_common import _Led  # noqa: F401,E402  (경로·환경 준비)

import json
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path

H = ["계정", "월(매출인식)", "등록상품ID", "상품명", "윙 판매액", "로켓그로스 매출금액", "판매수수료(VAT포함)", "판매자할인쿠폰",
     "쿠팡 정산금액 합계(부가비용 차감 전)", "로켓그로스 물류비(VAT포함)", "재고 손실 보상", "물류비·보상 반영 후(광고비 등 계정 차감 전)",
     "윙 정산금액", "로켓그로스 정산대상액", "윙 수량", "로켓그로스 수량"]


def _cut_account(day: str):
    """3월(계약 달 앞) · 5월(계약 달: C 윙 5-10 결제 · D 로켓그로스 5-16 결제 · E 윙 결제일 모름) · 6월 판매 — 체결일 day."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_contract_start as CS
    from coupang_analytics import settlement_files as SF
    from coupang_analytics import settlement_statement_account as SA
    acct = "가-사업자-x9"
    base = Path(tempfile.mkdtemp())
    od = base / "검증자료" / "월자료" / acct
    od.mkdir(parents=True)
    (od / "주문별매출_202605.json").write_text(json.dumps({"줄": [{"orderId": "C", "vendorItemId": "o1", "paidDate": "2026-05-10",
                                                                  "confirmDate": "2026-05-20", "productGmv": 30_000}]}), encoding="utf-8")
    (od / "주문별매출_202606.json").write_text(json.dumps({"줄": [{"orderId": "B", "vendorItemId": "o1", "paidDate": "2026-06-01",
                                                                  "confirmDate": "2026-06-05", "productGmv": 50_000}]}), encoding="utf-8")
    rows = [[acct, "2026-03", "P1", "상품", 100_000, 0, 10_000, 0, 90_000, 0, 0, 90_000, 90_000, 0, 1, 0],
            [acct, "2026-05", "P1", "상품", 40_000, 20_000, 6_000, 0, 54_000, 5_000, 0, 49_000, 36_000, 18_000, 2, 1],
            [acct, "2026-06", "P1", "상품", 50_000, 0, 5_000, 0, 45_000, 0, 0, 45_000, 45_000, 0, 1, 0]]
    cs = {"x9": CS.Start(day, "시험")} if day else {}
    ctx = SimpleNamespace(st={"data": {"상품별 월별": (H, rows)}}, unjudged={"x9": set()}, svc_judge={}, base=base, cstart=cs,
                          daily={"x9": {"2026-05-13": {"옵션": {"o1": {"판매금액": 1}}}, "2026-05-14": {"옵션": {"o1": {"판매금액": 2}}}}},
                          periods={"x9": {"M:2026-04": {"옵션": {"o1": {}}}, "M:2026-05": {"옵션": {"o1": {}}}}})
    a = SA.AccountBase(ctx, acct)
    a.mpids, a.opt2pid, a.vids, a.vid_name, a.mnames, a.marks = {"P1"}, {"o1": "P1"}, {"o1"}, {}, set(), {}

    def srow(ch, order, pid, rec, sales, fee, settle, paid=None):
        return SF.SettleRow(ch, acct, rec, rec, order, pid, "o1" if pid else "", "상품", "", 1 if pid else 0, sales, 0, fee, settle, rec,
                            "판매", paid=paid)
    a.files = [SF.SettleFile("윙", acct, date(2026, 3, 1), date(2026, 6, 30), kind="주정산",
                             rows=[srow("윙", "A", "P1", date(2026, 3, 5), 100_000, 10_000, 90_000), srow("윙", "A", "", date(2026, 3, 5), 3_000, 90, 2_910),
                                   srow("윙", "C", "P1", date(2026, 5, 20), 30_000, 3_000, 27_000),
                                   srow("윙", "E", "P1", date(2026, 5, 25), 10_000, 1_000, 9_000),
                                   srow("윙", "B", "P1", date(2026, 6, 5), 50_000, 5_000, 45_000)]),
               SF.SettleFile("로켓그로스", acct, date(2026, 5, 11), date(2026, 5, 24), kind="주정산",
                             rows=[srow("로켓그로스", "D", "P1", date(2026, 5, 18), 20_000, 2_000, 18_000, paid=date(2026, 5, 16))])]
    a._contract_cut()
    a._ships()
    a._products()
    a._gross_and_ship()
    a.upend, a.line_info = {}, []
    a._start()
    return a


def test_d471_contract_cut() -> None:
    """답 3 — 체결일 2026-05-14: 3월(계약 달 앞) 전부·5월 C(5-10 결제 · 5-20 구매확정) = 관리 밖 · 5월 D(5-16 결제)·E(결제일 모름)·6월 = 관리 ·
    5월 물류비 5,000 = 통째로 관리 · 3월 주문 A 배송비 = 관리 밖 · 관리 시작 = 계약 달 · E = '확인 필요' 사유 · 계약일 없음 = 옛 결과(D-427)."""
    from coupang_analytics import settlement_contract_start as CS
    a = _cut_account("2026-05-14")
    assert (a.tm["sales"], a.tm["settle"]) == (80_000, 72_000), a.tm             # E 10,000 + D 20,000 + 6월 50,000
    assert (a.tx["sales"], a.tx["settle"]) == (133_000, 119_910), a.tx           # 3월 100,000 + 배송비 3,000 + C 30,000
    assert a.gross == 80_000 and a.ship["관리"][0] == 0, (a.gross, a.ship)
    assert a.by_m["2026-05"]["m_logi"] == 5_000 and a.by_m["2026-03"]["m_logi"] == 0, a.by_m
    assert (a.start, a.fs) == ("2026-05", "2026-05"), (a.start, a.fs)
    pre = CS.PRE + "P1"
    assert a.prod[(pre, False)][0] == "[계약 2026-05-14 전 결제] 상품" and a.prod[(pre, False)][2] == 130_000, a.prod
    assert a.prod[("P1", True)][2] == 80_000, a.prod
    note = a.cut.notes()
    assert len(note) == 1 and "1줄" in note[0] and "10,000원" in note[0], note
    assert list(a.daily["2026-05-13"]["옵션"]) == [CS.PRE + "o1"] and list(a.daily["2026-05-14"]["옵션"]) == ["o1"], a.daily
    assert list(a.periods["M:2026-04"]["옵션"]) == [CS.PRE + "o1"] and list(a.periods["M:2026-05"]["옵션"]) == ["o1"], a.periods
    assert a.orders["202605"][0]["vendorItemId"] == CS.PRE + "o1", a.orders
    b = _cut_account("")                                                          # 계약일 없음 = 첫 판매부터(D-427 그대로)
    assert (b.tm["sales"], b.start, b.cut) == (213_000, "2026-03", None), (b.tm, b.start)
    print("test_d471_contract_cut OK")


def test_d471_payout_lines() -> None:
    """답 3 — 체결일 전에 끝난 지급 줄(판매 달 PRE_YM) = 관리 정산금·공제 몫 0 · 계약 달 그 뒤 줄 = 그 달 관리 비율 그대로."""
    from coupang_analytics import settlement_contract_start as CS
    from coupang_analytics import settlement_statement_account as SA
    from coupang_analytics import settlement_statement_deduct as DED
    mset = {("윙", "2026-05"): (60.0, 100.0)}
    assert SA.ratio(mset, "윙", CS.PRE_YM, 0.5) == 0.0 and SA.ratio(mset, "윙", "2026-05", 0.5) == 0.6
    pre_row, post_row = ("가", "윙", "2026-05-20", "2026-05-04", "2026-05-10", 70), ("가", "윙", "2026-05-27", "2026-05-11", "2026-05-17", 70)
    info = [("지급 완료", "윙", CS.PRE_YM, 1_000.0, 0.0, Counter({SA.ETC: 100.0}), pre_row),
            ("지급 완료", "윙", "2026-05", 1_000.0, 0.0, Counter({SA.ETC: 100.0}), post_row)]
    st, ded, lines = DED.status_split(info, {}, mset, 600.0, {SA.ETC: ("2026-05", 0.6)}, 0.5)
    got = {x[0]: (round(x[2]), round(x[3])) for x in lines if x[0]}
    assert got == {pre_row: (0, 0), post_row: (600, 60)}, got
    assert round(st["지급 완료"]) == 600 and round(ded["지급 완료"][SA.ETC]) == 60, (st, ded)
    st2, _d, lines2 = DED.status_split(info, {}, mset, 600.0, {SA.ETC: ("", 0.6)}, 0.5)      # 창 없는 항목(since "")도 PRE 줄 = 0
    assert {x[0]: round(x[3]) for x in lines2 if x[0]}[pre_row] == 0, lines2
    print("test_d471_payout_lines OK")


def test_d486_pre_line_out_of_ratio() -> None:
    """D-486 (가) — 체결일 전에 끝난 줄(PRE_YM) 지급대상은 그 (방식·달) 입금 나눔 비율 분모에서 뺌 → 체결일 뒤 줄에 관리 몫 전부 · '지급일 미정' 잔액 0 ·
    공제 몫 그대로(G 같음). 숫자 = 36행 rladygks0221 2026-05 로켓그로스(조사 보고 261228: 관리 80,812 ÷ 전체 202,030 · 5/11~17 줄 40,406 PRE)."""
    from coupang_analytics import settlement_contract_start as CS
    from coupang_analytics import settlement_statement_account as SA
    from coupang_analytics import settlement_statement_deduct as DED
    rg = "로켓그로스"
    mset = {(rg, "2026-05"): (80_812.0, 202_030.0)}
    pre_row, post_row = ("가", rg, "2026-05-20", "2026-05-11", "2026-05-17", 100), ("가", rg, "2026-06-29", "2026-05-25", "2026-05-31", 100)
    info = [("지급 완료", rg, CS.PRE_YM, 40_406.0, 0.0, Counter({SA.LOGI: 1_000.0}), pre_row),
            ("지급 완료", rg, "2026-05", 161_624.0, 0.0, Counter({SA.LOGI: 2_000.0}), post_row)]
    st, ded, lines = DED.status_split(info, {}, mset, 80_812.0, {SA.LOGI: ("2026-05", 0.5)}, 0.4)
    got = {x[0]: (round(x[2]), round(x[3])) for x in lines}
    assert got == {pre_row: (0, 0), post_row: (80_812, 1_000)}, got          # 고치기 전 = post 64,650 + (None, 예정 16,162)
    assert round(st["지급 완료"]) == 80_812 and round(st["예정"]) == 0, st
    assert round(ded["지급 완료"][SA.LOGI]) == 1_000, ded                     # 공제 몫(비율 rates) = 그대로
    # 줄 생성 전(gen) 몫도 같은 비율 · 체결일 전 줄 없는 달 = 옛 비율 그대로
    mset2 = {**mset, ("윙", "2026-05"): (30.0, 100.0)}
    info2 = info + [("지급 완료", "윙", "2026-05", 70.0, 0.0, Counter(), ("가", "윙", "2026-05-27", "2026-05-01", "2026-05-31", 70))]
    st2, _d, _l = DED.status_split(info2, {(rg, "2026-05"): 0.0, ("윙", "2026-05"): 30.0}, mset2, 80_812.0 + 30.0, {}, 0.4)
    assert round(st2["지급 완료"]) == 80_812 + 21 and round(st2["예정"]) == 9, st2
    # 체결일 전 줄이 그 달 전체 이상 = 분모 안 줄임(옛 비율) + 확인 필요 한 줄
    short = {(rg, "2026-05"): (10.0, 100.0)}
    assert DED.split_ratio(short, rg, "2026-05", 0.4, DED.pre_pays(info)) == 0.1
    assert len(DED.pre_short(short, DED.pre_pays(info))) == 1 and DED.pre_short(mset, DED.pre_pays(info)) == []
    print("test_d486_pre_line_out_of_ratio OK")


def _db(path: Path, rows: list) -> None:
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "계약 통합"
    ws.append(["문서ID(누르면 원문 PDF)", "계약유형(소)", "계약일(서명일)", "계약종료일", "계약금액(원금)", "관리대상", "계약자 명칭"])
    for r in rows:
        ws.append(r)
    wb.create_sheet("품목").append(["문서ID", "품목명(원문)", "단가", "수량"])
    wb.save(path)


def test_d471_sources() -> None:
    """답 1·2 — ① 셀독 계약 DB 판정표 '대상'(D-472 = 관리대상 여부 무관) 중 가장 이른 체결일 → ② 신규계약자_계약일.json → ③ 없음(자르지 않음 · 표시)."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_contract_start as CS
    with tempfile.TemporaryDirectory() as d:
        sel, inp = Path(d) / "입력_셀독", Path(d) / "입력"
        sel.mkdir()
        inp.mkdir()
        _db(sel / "계약서_정밀분석_DB_전수_v6.xlsx", [
            ["docA1", "물품 공급", "2026-04-14", "", 1, "관리대상", "가"], ["docA2", "물품 공급", "2026-04-13", "", 1, "관리대상", "가"],
            ["docA0", "제로셀", "2025-09-01", "", 1, "", "가"],                    # 관리대상 아님 = D-472(소유자 12-23 21:46 계약서 기준)부터 씀
            ["docB1", "셀독", "2026-04-10", "", 1, "관리대상", "나"]])            # 판정표 '확인 필요' = 안 씀
        (sel / CS.JUDGE).write_text(json.dumps({"계약": {"docA1": {"계정ID": "a1", "판정": "대상"}, "docA2": {"계정ID": "a1", "판정": "대상"},
                                                        "docA0": {"계정ID": "a1", "판정": "대상"},
                                                        "docB1": {"계정ID": "b1", "판정": "확인 필요"}}}), encoding="utf-8")
        (inp / CS.INPUT).write_text(json.dumps({"계정": {"a1": {"계약일": "2026-04-14", "근거": "9행"}, "b1": {"계약일": "2026-04-13", "근거": "40행"}}},
                                               ensure_ascii=False), encoding="utf-8")
        got, notes = CS.load(sel, inp)
        assert (got["a1"].day, got["b1"].day, notes) == ("2025-09-01", "2026-04-13", []), (got, notes)    # D-472 판정표 대상 전부
        assert "셀독 계약 DB" in got["a1"].how and "신규계약자현황" in got["b1"].how and "40행" in got["b1"].how, got
        ctx = SimpleNamespace(cstart=got, cstart_notes=notes)
        assert CS.of(ctx, "c1") == CS.Start() and "첫 판매부터" in CS.Start().how
        (inp / CS.INPUT).unlink()
        got2, notes2 = CS.load(Path(d) / "없음", inp)                         # 출처 둘 다 못 읽음 = 사유를 남김(조용히 넘기지 않음)
        assert got2 == {} and len(notes2) == 2, notes2
        assert "계약일 ② 파일 없음" in CS.of(SimpleNamespace(cstart=got2, cstart_notes=notes2), "a1").how
    print("test_d471_sources OK")


def test_d471_month_statements() -> None:
    """답 4 — 계약 달 앞 달의 월 정산서 없음 · 계약일 없음 = 판매 달 전부."""
    from coupang_analytics import settlement_consignor_month as CM
    from coupang_analytics import settlement_contract_start as CS

    def p(m, s):
        return {"월(매출인식)": m, "윙 판매액": s, "로켓그로스 매출금액": 0, "쿠팡 정산금액 합계(부가비용 차감 전)": 0}
    src = {"prows": [p("2026-03", 1), p("2026-05", 1), p("2026-06", 1)], "u": [], "cstart": CS.Start("2026-05-14", "시험")}
    assert CM.sale_months(src) == ["2026-05", "2026-06"], CM.sale_months(src)
    assert CM.sale_months({**src, "cstart": CS.Start()}) == ["2026-03", "2026-05", "2026-06"]
    print("test_d471_month_statements OK")


def test_d471_month_pay_check() -> None:
    """계약 달 — 체결일 전에 끝난 지급 줄(line_info 달 PRE_YM)도 '지급 줄 정산금액 합 = 상품별 정산금액 합(계정 전체)'에 셈 ·
    날짜별 표(관리 몫) 줄에서는 뺌(실자료 rladygks0221 5월 윙 0 ↔ 1,793,703 재현)."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_consignor_month_dep as DEP
    from coupang_analytics import settlement_contract_start as CS
    pre = ["k", "", "2026-05-20", "2026-05-01", "2026-05-07", "x", "지급 완료"]
    post = ["k", "", "2026-05-27", "2026-05-25", "2026-05-31", "y", "지급 완료"]
    st = SimpleNamespace(m="2026-05", basis="2026-12-22", j=[], chk=[], pend_check=[],
                         d={"line_info": [("지급 완료", "윙", CS.PRE_YM, 700.0, 0.0, {}, pre), ("지급 완료", "윙", "2026-05", 300.0, 0.0, {}, post)],
                            "L_gen": {}, "v": {}},
                         settle_by_ch={"윙": {"계약전:1": 700.0, "1": 300.0}, "로켓그로스": {}},
                         pre_line=lambda row: str(row[4])[:10] < "2026-05-14")
    items = DEP._pay_items(st, {"윙": 0.3, "로켓그로스": 0.0})
    wing = next(c for c in st.chk if c["검사"].startswith("윙 "))
    assert wing["차이"] == 0 and wing["값"] == [1000.0, 1000], wing
    assert [k[2] for k, _s, _w in items] == ["2026-05-31"], items          # 날짜별 표 = 체결일 뒤 줄만
    print("test_d471_month_pay_check OK")


def test_d471_rg_paid_column() -> None:
    """로켓그로스 정산 파일 '발생일(결제완료일)' = 결제일(있을 때만 · 없으면 None)."""
    from coupang_analytics import settlement_files as SF
    head = ["정산유형", "정산주기(종료일)", "발생일(결제완료일)", *[h for h in SF._RG_COLS.values() if h != "정산주기(종료일)"]]
    val = {"주문ID": "1", "등록상품 ID": "11", "등록상품명": "n", "옵션ID": "22", "옵션명": "", "판매가(A)": 100, "판매수량(B)": 1,
           "판매액(A*B)": 100, "매출금액(A*B-C)": 100, "판매자할인쿠폰(D+E)": 0, "판매수수료": 10, "판매수수료 VAT": 1, "정산대상액": 89,
           "매출인식일": "2026-05-18", "거래유형": "주문 정산", "정산유형": "주정산", "정산주기(종료일)": "2026-05-24", "발생일(결제완료일)": "2026-05-16"}
    f = SF.parse_rg_fee([head, [val[h] for h in head]], account="가", period_start=date(2026, 5, 18), period_end=date(2026, 5, 24))
    assert f.rows[0].paid == date(2026, 5, 16), f.rows[0]
    h2 = [h for h in head if h != "발생일(결제완료일)"]
    f2 = SF.parse_rg_fee([h2, [val[h] for h in h2]], account="가", period_start=date(2026, 5, 18), period_end=date(2026, 5, 24))
    assert f2.rows[0].paid is None
    print("test_d471_rg_paid_column OK")


def test_d490_vid_any_name_managed():
    """D-490(소유자 2026-12-30 13:41 '질문 6 … 추천 수용'): 정산서 관리 판정 is_mv = VID 의 판매 기록 이름 중 하나라도 관리 상품명이면
    관리(통합판매현황 D-488 과 같은 규칙) — 옛 = 마지막으로 읽힌 이름 하나만 봐서 이름이 바뀐 VID 를 통째로 뺌(실측 robincohs 96090136493)."""
    from types import SimpleNamespace
    from coupang_analytics import settlement_statement_scope as SCOPE
    from coupang_analytics.settlement_statement_account import AccountBase
    daily = {"a1": {"2026-09-22": {"옵션": {"v9": {"상품": "와사비잎 추출물  PLUS MAX"}, "x1": {"상품": "남의 상품"}}},
                    "2026-11-16": {"옵션": {"v9": {"상품": "와사비잎추출물 새 이름"}}}}}
    stores = (daily, {})
    assert SCOPE.vid_all_names(stores, "a1") == {"v9": {"와사비잎 추출물 PLUS MAX", "와사비잎추출물 새 이름"}, "x1": {"남의 상품"}}
    assert SCOPE.vid_names(stores, "a1")["v9"] == "와사비잎추출물 새 이름", "마지막 이름 = 관리 상품명 아님(옛 판정이 빼던 경우)"
    base = SimpleNamespace(vids={"v1"}, mnames={"와사비잎 추출물 PLUS MAX"}, marks={}, opt2pid={}, vid_name=SCOPE.vid_all_names(stores, "a1"))
    assert AccountBase.is_mv(base, "v9"), "이름 중 하나라도 관리 상품명 = 관리"
    assert AccountBase.is_mv(base, "v1") and not AccountBase.is_mv(base, "x1") and not AccountBase.is_mv(base, "모름")
    # 셀독 상품군 대장 계열 판정(ledger_pids)도 같은 규칙 — 이름 바뀐 VID 의 등록상품 = 대장 계열(옛 = 마지막 이름만 · 집합이면 TypeError)
    from coupang_analytics import settlement_seldoc_groups as G
    ctx = SimpleNamespace(ledger={"a1": {"v1"}}, listings={"a1": base.mnames}, ranked={}, periods={})
    got = G.ledger_pids(ctx, SimpleNamespace(aid="a1", vid_name=base.vid_name), {}, {"v1": "P1", "v9": "P9", "x1": "PX"}, {"P1", "P9", "PX"})
    assert got == {"P1", "P9"}, got
    print("test_d490_vid_any_name_managed OK")
