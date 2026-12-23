"""위탁정산서·셀독 정산서 계산 규칙 검증 — D-472 계약서별 누적 시작(소유자 2026-12-23 21:41 "셀독 계약 정산서는 계약 건별로 해줘." ·
21:46 "위탁정산서도 계약서 기준으로 해줘.").

기대값 = 소유자 답·통제 해석에서 뽑음(코드에서 뽑지 않음): ① 계약서 = 판정표 '대상' 계약 전부(DB 관리대상 여부 무관) · 상품 = 배정 계약 체결일부터 ·
계약 미배정·제외 상품 = 가장 이른 체결일부터 ② 대상 계약 체결일이 DB 에 없으면 자르지 않고 표시 ③ 날짜가 하나뿐이면 D-471 그대로
④ 월 단위 자료(광고·밀크런·등록 비율·비용 리포트·월 정산서) = 그 상품 계약 달 통째로 · 계약 달 앞 = 관리 밖 ⑤ 판정표 밖 배정 상품 날짜 다름 = 확인 필요.
실행은 verify_settlement_statements_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_statements_common import _Led  # noqa: F401,E402  (경로·환경 준비)

import json
import tempfile
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from verify_settlement_statements_part4 import _db


def test_d472_sources() -> None:
    """① 계약서별 — 상품 = 판정표 배정 계약 체결일 · 미배정·제외 = 가장 이른 날 · ② DB 에 없는 대상 계약 = 자르지 않고 표시 · ③ 날짜 하나 = 계약 체결일 글."""
    from coupang_analytics import settlement_contract_start as CS
    with tempfile.TemporaryDirectory() as d:
        sel, inp = Path(d) / "입력_셀독", Path(d) / "입력"
        sel.mkdir()
        inp.mkdir()
        _db(sel / "계약서_정밀분석_DB_전수_v6.xlsx", [
            ["docA0", "제로셀", "2025-12-22", "2026-06-19", 1, "", "가"], ["docA1", "물품 공급", "2026-05-26", "", 1, "관리대상", "가"],
            ["docB1", "물품 공급", "2026-04-13", "", 1, "관리대상", "나"]])
        (sel / CS.JUDGE).write_text(json.dumps({
            "계약": {"docA0": {"계정ID": "a1", "판정": "대상"}, "docA1": {"계정ID": "a1", "판정": "대상"},
                     "docB1": {"계정ID": "b1", "판정": "대상"}, "docC9": {"계정ID": "c1", "판정": "대상"}},
            "상품": {"a1": {"P0": {"문서ID": "docA0"}, "P1": {"문서ID": "docA1"}, "P2": {"문서ID": "docA1", "판정": "제외"},
                            "P3": {"판정": "확인 필요", "사유": "근거 없음"}},
                     "b1": {"Q1": {"문서ID": "docB1"}}}}), encoding="utf-8")
        (inp / CS.INPUT).write_text(json.dumps({"계정": {"a1": {"계약일": "2026-01-01"}}}), encoding="utf-8")    # ① 이 있으면 ② 안 씀
        got, notes = CS.load(sel, inp)
        a, b, c = got["a1"], got["b1"], got["c1"]
        assert a.day == "2025-12-22" and a.pdays == {"P1": "2026-05-26"}, a
        assert [a.pday(p) for p in ("P0", "P1", "P2", "P3", "P9")] == ["2025-12-22", "2026-05-26", "2025-12-22", "2025-12-22", "2025-12-22"]
        assert "계약서별" in a.how and "docA1 2026-05-26(상품 1개)" in a.how, a.how
        assert (b.day, b.pdays, b.how.startswith("계약 체결일 2026-04-13")) == ("2026-04-13", {}, True), b
        assert c.day == "" and "docC9" in c.how and "DB 에 없음" in c.how, c                  # 자르지 않음 · 계약을 적음
        assert notes == [] and b == CS.Start("2026-04-13", b.how), notes
    print("test_d472_sources OK")


def _cut():
    from coupang_analytics import settlement_contract_start as CS
    st = CS.Start("2026-03-02", "시험", {"P2": "2026-05-14"}, {"dA": "2026-03-02", "dB": "2026-05-14"})
    return CS, CS.Cut(st, {"C": "2026-05-10", "D": "2026-05-16", "X": "2026-03-05"}, {"P1", "P2"}.__contains__,
                      {"o1", "o2"}.__contains__, {"o1": "P1", "o2": "P2"})


def test_d472_cut_by_product() -> None:
    """① 상품마다 자기 계약 체결일 — P1(계약 03-02)·P2(계약 05-14): P2 의 3월 판매·05-10 결제 = 관리 밖 · 05-16 결제·P1 3월(03-05 결제) = 관리 ·
    ④ 판매분석·주문별매출·광고·밀크런 = 그 옵션 상품 계약 달 앞 = 관리 밖 · 계약 달 통째로."""
    from coupang_analytics import settlement_files as SF
    CS, cut = _cut()

    def row(order, pid, rec):
        return SF.SettleRow("윙", "가", rec, rec, order, pid, "o1" if pid == "P1" else "o2", "상품", "", 1, 100, 0, 10, 90, rec, "판매")
    f = SF.SettleFile("윙", "가", date(2026, 3, 1), date(2026, 5, 31), kind="주정산",
                      rows=[row("X", "P1", date(2026, 3, 10)), row("Y", "P2", date(2026, 3, 10)), row("C", "P2", date(2026, 5, 20)),
                            row("D", "P2", date(2026, 5, 20))])
    got = [r.product_id for r in cut.files([f])[0].rows]
    assert got == ["P1", CS.PRE + "P2", CS.PRE + "P2", "P2"], got
    day = cut.daily({"2026-04-01": {"옵션": {"o1": {}, "o2": {}}}, "2026-05-14": {"옵션": {"o2": {}}}})
    assert list(day["2026-04-01"]["옵션"]) == ["o1", CS.PRE + "o2"] and list(day["2026-05-14"]["옵션"]) == ["o2"], day
    per = cut.periods({"M:2026-04": {"옵션": {"o1": {}, "o2": {}}}, "M:2026-05": {"옵션": {"o2": {}}}})
    assert list(per["M:2026-04"]["옵션"]) == ["o1", CS.PRE + "o2"] and list(per["M:2026-05"]["옵션"]) == ["o2"], per
    od = cut.orders({"202604": [{"vendorItemId": "o1", "paidDate": "2026-04-02"}, {"vendorItemId": "o2", "paidDate": "2026-04-02"}]})
    assert [r["vendorItemId"] for r in od["202604"]] == ["o1", CS.PRE + "o2"], od
    ads = cut.ads([(20260420, "c", "o2", 100), (20260420, "c", "o1", 50), (20260501, "c", "o2", 10)])
    assert [x[2] for x in ads] == [CS.PRE + "o2", "o1", "o2"], ads
    from coupang_analytics import settlement_managed_alloc as MA
    assert MA._ad_cost([(20260420, "1", CS.PRE + "7", 100.0), (20260420, "1", 8.0, 50.0)], {"7", "8"}.__contains__) == {MA._key(20260420, "1"): [50.0, 150.0]}
    inb = cut.inbound([{"milkrunSeq": "m1", "skus": [{"vendorItemId": "o1"}, {"vendorItemId": "o2"}]},
                       {"milkrunSeq": "m2", "skus": [{"vendorItemId": "o2"}]}], {"m1": "2026-04", "m2": "2026-05"})
    assert [k["vendorItemId"] for s in inb for k in s["skus"]] == ["o1", CS.PRE + "o2", "o2"], inb
    assert cut.late() == {"P2": "2026-05"} and cut.tag("상품", "2026-05-14") == "[계약 2026-05-14 전 결제] 상품"
    one = CS.Cut(CS.Start("2026-03-02", "시험"), {}, {"P1", "P2"}.__contains__, {"o1", "o2"}.__contains__, {"o1": "P1", "o2": "P2"})
    assert one.late() == {} and [x[2] for x in one.ads(ads)] == [x[2] for x in ads], "날짜 하나 = D-471 그대로"
    print("test_d472_cut_by_product OK")


def test_d472_month_rules() -> None:
    """④ 비용 리포트 관리 판정·등록 상품 비율(D-271)·월 정산서 = 그 상품 계약 달 앞 달엔 관리 아님 · 계정 기준 달 앞(창 밖)은 예전 그대로."""
    from coupang_analytics import settlement_consignor_month_calc as CALC
    from coupang_analytics import settlement_statement_deduct as DED
    _cs, cut = _cut()
    a = SimpleNamespace(mpids={"P1", "P2"}, cut=cut)
    assert [DED.Account._is_mpid(a, p, ym) for p, ym in (("P2", "2026-04"), ("P2", "2026-05"), ("P1", "2026-03"), ("P1", "2026-02"))] \
        == [False, True, True, False]
    rows = [{"등록상품ID": p, "이름": p, "등록일": "2026-01-01", "관리": m} for p, m in (("P1", True), ("P2", True), ("P3", False))]
    r = SimpleNamespace(ctx=SimpleNamespace(inv={"x": {"P1": {}}}), aid="x", cut=cut, _reg_rows=rows)
    assert [DED.Account.reg_count(r, ym) for ym in ("2026-04", "2026-05", "2026-02")] == [(1, 3), (2, 3), (2, 3)]
    st = SimpleNamespace(d={"late": cut.late()}, m="2026-04", mpids={"P1", "P2"}, vid2pid={"o1": "P1", "o2": "P2"}, is_mv={"o1": True, "o2": True})
    CALC.MonthState._late(st)
    assert (st.mpids, st.is_mv) == ({"P1"}, {"o1": True, "o2": False}), st
    st5 = SimpleNamespace(d={"late": cut.late()}, m="2026-05", mpids={"P1", "P2"}, vid2pid={"o2": "P2"}, is_mv={"o2": True})
    CALC.MonthState._late(st5)
    assert st5.mpids == {"P1", "P2"} and st5.is_mv == {"o2": True}
    print("test_d472_month_rules OK")


def test_d472_group_date_notes() -> None:
    """⑤ 판정표 밖 배정(D-444·D-447)으로 계약에 든 상품의 누적 시작이 그 계약 체결일과 다름 = 확인 필요 한 줄(막지 않음 · 조용히 넘기지 않음)."""
    from coupang_analytics import settlement_contract_start as CS
    from coupang_analytics import settlement_seldoc_groups as G
    st = CS.Start("2026-03-02", "시험", {"P2": "2026-05-14"}, {"dA": "2026-03-02", "dB": "2026-05-14"})
    got = G.date_notes(st, {"dA": {"P1"}, "dB": {"P2", "P9"}})
    assert [x[0] for x in got] == ["P9"] and "2026-03-02" in got[0][1] and "2026-05-14" in got[0][1], got
    st2 = CS.Start("2026-03-02", "시험", {"P2": "2026-05-14"}, {"dA": "2026-03-02", "dB": "2026-05-14"}, {"P2": {"문서ID": "dB"}})
    inh = CS.inherited(st2, {"P2", "P9"}, {"v2": "P2", "v9": "P9"}, {"v2": "E1", "v9": "E1"})       # 같은 노출상품 = 판정 이어받음(D-444)
    assert inh.pday("P9") == "2026-05-14" and G.date_notes(inh, {"dB": {"P2", "P9"}}) == [], inh.pdays
    assert CS.inherited(st2, {"P2", "P9"}, {"v2": "P2", "v9": "P9"}, None).pday("P9") == "2026-03-02"     # 노출상품ID 자료 없음 = 이어받기 없음
    print("test_d472_group_date_notes OK")
