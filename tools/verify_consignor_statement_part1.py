"""위탁자 정산서 검증 — test_cum_round ~ test_t201_ad_check_order (20개).

verify_consignor_statement_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_consignor_statement_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_consignor_statement_common import FIX_COMMON, FIX_KINDS  # noqa: E402

import json
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

from coupang_analytics.settlement_consignor_month_calc import cum_round  # noqa: E402
from coupang_analytics import settlement_statement_account as AC  # noqa: E402
from coupang_analytics.settlement_consignor_month_calc import AD_NOCAMP, ads  # noqa: E402
from coupang_analytics.settlement_consignor_month_cost import KINDS, PEND_KIND, _rg_notes  # noqa: E402
from coupang_analytics.settlement_consignor_month_dep import _cost_locs  # noqa: E402
from coupang_analytics.settlement_consignor_month_milk import milk_months  # noqa: E402
from coupang_analytics.settlement_consignor_month_wingad import ad_months  # noqa: E402
from coupang_analytics.settlement_consignor_month_out import (  # noqa: E402
    _product_row, common_out, coupang_by_cat, product_table, rg_kinds)


# ── ① 숫자 쪽 ─────────────────────────────────────────────────
def test_cum_round() -> None:
    assert cum_round([0.4, 0.4, 0.4], 1) == [0, 1, 0]
    assert sum(cum_round([1.25, 2.25, -0.75, 3.5], 6)) == 6
    assert cum_round([], 0) == []


def test_product_table() -> None:
    cols: dict = defaultdict(lambda: [0.0] * 9)
    pend: dict = defaultdict(lambda: [0.0] * 9)
    cols["p1"][1:] = [100.4, -1.2, -10.6, 0.3, 0, -5.5, 0, 0]
    cols["p2"][1:] = [300.4, 0, -30.4, 0.3, -2.5, 0, 0, 0]
    cols["p3"][1:] = [100.4, 0, -10.4, 0.3, 0, 0, 0, 0]
    pend["p3"][1:] = [50.4, 0, -5.4, 0, 0, 0, 0, 0]
    st = SimpleNamespace(cols=cols, pend=pend, pend_wing=Counter({"p3": 20.4}))
    t = product_table(st, {"가": ["p1"], "나": ["p2"], "다": ["p3"], "빈": ["p0"]})
    assert t["names"] == ["나", "가", "다"], t["names"]             # 판매 금액 큰 순 · 같으면 이름 순 · 금액 없는 '빈' 뺌
    for k in range(1, 9):
        exp = round(sum(cols[p][k] for p in ("p1", "p2", "p3")))
        assert t["lines8"][k] == exp == sum(t["int"][n][k] for n in t["names"]), (k, t["lines8"][k], exp)
        assert t["pend8"][k] == sum(t["pint"][n][k] for n in t["names"])
    assert _product_row(t, "다")["pending"]["wing_c1"] == 20 and "pending" not in _product_row(t, "가")   # D-405 윙 예정 판매만 따로
    assert t["lines8"][1] == 501 and t["pend8"][1] == 50 and t["lines8"]["E"] == 501 - 1 - 51 + 1


def test_rg_kinds() -> None:
    """D-343: 늘 9줄(이름·순서 고정 · 값 없으면 0) · 끝전 줄 없음 — 원 단위는 누적 반올림으로 종류 줄 안(합 = 1쪽 6)."""
    kinds: dict = defaultdict(float, {KINDS[0][0]: 0.6, KINDS[1][0]: 0.6})
    got = rg_kinds(SimpleNamespace(kinds=kinds, j=[]), -1)
    assert [x["name"] for x in got] == FIX_KINDS, got
    assert sum(x["amount"] for x in got) == -1 and [x["amount"] for x in got[2:]] == [0] * 7, got
    assert got[-1]["pending"] and not any(x.get("pending") for x in got[:-1])
    kinds[PEND_KIND] = 3.0
    got = rg_kinds(SimpleNamespace(kinds=kinds, j=[]), -4)
    assert len(got) == 9 and got[-1] == {"name": PEND_KIND, "amount": -3, "pending": True}, got
    assert rg_kinds(SimpleNamespace(kinds=defaultdict(float), j=[]), 0) == [{"name": n, "amount": 0, **({"pending": True} if n == PEND_KIND else {})} for n in FIX_KINDS]


def test_common_fixed() -> None:
    """D-343: 9 계정 공통 = 고정 9줄(이름·순서) · 없는 항목 0 · 항목마다 비중(D-271 정액 3종 = 등록 비중) 반올림 뒤 줄로 합침 · 금액 0 항목 뺌."""
    st = SimpleNamespace(share=0.5, reg_share=0.4, fixed_reg={"비중": 0.4}, common=[
        ("윙 지급 차감 — 판매자서비스이용료", 11_000.0, "w:" + AC.SVC),                       # 정액 → 등록 비중 0.4
        ("로켓그로스 세이버 구독료", 9_900.0, "o:subscriptionFeeOffsetYearMonthBreakdown"),
        ("윙 지급 차감 — 리뷰 이벤트", 2_220.0, "w:리뷰 이벤트"),
        ("윙 지급 차감 — 채권추심", 1_000.0, "w:채권추심"),
        ("창고·배송비 중 쿠팡이 상품을 표시하지 않은 금액 (x)", 300.0, "cfs"),
        ("재고 보상 중 쿠팡이 상품을 표시하지 않은 금액", -100.0, "comp"),
        ("윙 지급 차감 — 기타 공제", 50.0, "w:기타 공제"),
        ("광고비 중 쿠팡이 상품을 표시하지 않은 금액", 100.0, "ad"),
        ("반올림 0", 0.2, "w:기타 공제")])
    items, applied = common_out(st)
    assert [x["name"] for x in items] == FIX_COMMON, items
    got = {x["name"]: (x["coupang_amount"], x["applied_amount"]) for x in items}
    assert got == {"판매자서비스이용료": (11_000, -4_400), "로켓그로스 세이버 구독료": (9_900, -3_960), "비즈니스 인사이트 이용료": (0, 0),
                   "쿠팡 라이브 수수료": (0, 0), "리뷰 이벤트 (체험단)": (2_220, -1_110), "3PM 매출채권": (0, 0), "채권추심": (1_000, -500),
                   "상품 표시 없는 창고·운송·보상 비용": (200, -100), "그 밖의 쿠팡 공제": (150, -75)}, got
    assert sum(applied) == sum(x["applied_amount"] for x in items) == -10_145 and len(applied) == len(st.common_items) == 8


def test_t198_fixed_fee_month_reg() -> None:
    """T-198 ③ D-271('그 달에 등록돼 있던 상품'): 계정 정액 3종 비중 = 그 달 말일까지 등록된 상품만 · 9 적용 비중(D-241 작은 쪽)은 정산 기준일 상품표 그대로 ·
    등록일 못 읽는 상품 = 기준일 상품표대로 셈(근거 남김). 기대값 = output48 nicoable 2026-05(11-26 배치 10/17 · 11-27 새 등록상품(등록일 2026-11-26 · 관리)이
    모든 달에 들어가 11/18 → 판매자서비스이용료 관리 몫 32,353 → 33,611)."""
    from coupang_analytics.settlement_consignor_month_cost import item_share, reg_month, shares
    inv = {f"P{i:02d}": {"created": "2026-03-02", "name": f"상품{i}", "types": {f"V{i:02d}": "NORMAL"}} for i in range(17)}
    inv["P17"] = {"created": "2026-11-26", "name": "새 상품", "types": {"V17": "RFM"}}
    mp = {f"P{i:02d}" for i in range(10)} | {"P17"}
    st = SimpleNamespace(m="2026-05", basis="2026-11-27", aid="x1", allsales={"P00": 100.0, "P10": 100.0}, is_m=lambda p: p in mp,
                         d={"inventory": inv}, mpids=mp, is_mv={})
    shares(st)
    svc = "w:" + AC.SVC
    assert round(item_share(st, svc) * 17) == 10 and st.fixed_reg["뺀 상품(그 달 뒤 등록)"] == ["P17"], st.fixed_reg
    assert st.reg_share == 11 / 18 and st.share == 0.5, (st.reg_share, st.share)     # D-241 = 기준일 상품표 그대로
    assert round(55_000 * item_share(st, svc)) == 32_353
    st.m = "2026-11"
    shares(st)
    assert item_share(st, svc) == 11 / 18, st.fixed_reg
    rows = [{"등록상품ID": "A", "등록일": "None", "관리": True}, {"등록상품ID": "B", "등록일": "2026-07-01", "관리": False}]
    got = reg_month(rows, "2026-05")
    assert (got["관리 상품 수"], got["등록 상품 수"]) == (1, 1) and "A" in got["근거"][0], got          # 못 읽는 등록일 = 셈 + 근거
    got = reg_month([rows[1]], "2026-05")
    assert (got["관리 상품 수"], got["등록 상품 수"]) == (0, 1) and "상품표 전체" in got["근거"][0], got   # 그 달까지 등록 없음 = 상품표 전체 + 근거


def test_t221_contract_share_pick() -> None:
    """T-221 · D-476: 계약 장 9 적용 비중 = 계정 전체가 그 달 고른 쪽(D-237 계정×달 · 장 합 = 계정 D-234) · 옛 = 장마다 작은 쪽이라 Σ장 < 계정.
    손 계산: 등록 10개(계약1 A1·A2·A3 · 계약2 B1 · 관리 아님 6) · 판매 A1 5 · B1 45 · 관리 아님 50 → 계정 판매 0.5·등록 0.4 = 등록 고름 ·
    계약1 판매 0.05·등록 0.3(옛 0.05) · 계약2 판매 0.45·등록 0.1 → 새 = 0.3 + 0.1 = 0.4 = 계정."""
    from coupang_analytics.settlement_consignor_month_cost import REG, SALES, shares
    inv = {p: {"created": "2026-03-02", "name": p, "types": {f"V{p}": "NORMAL"}} for p in ("A1", "A2", "A3", "B1", *(f"U{i}" for i in range(6)))}
    sales = {"A1": 5.0, "B1": 45.0, "U0": 50.0}

    def st_of(mp):
        return SimpleNamespace(m="2026-09", basis="2026-12-22", aid="x1", allsales=dict(sales), is_m=lambda p: p in mp, d={"inventory": inv},
                               mpids=set(mp), is_mv={})
    acct = st_of({"A1", "A2", "A3", "B1"})
    shares(acct)
    assert (acct.pick, acct.share, acct.sales_share) == (REG, 0.4, 0.5) and acct.basis_text.endswith("중 작은 쪽"), vars(acct)
    c1, c2 = st_of({"A1", "A2", "A3"}), st_of({"B1"})
    shares(c1)
    shares(c2)
    assert round(c1.share + c2.share, 9) == 0.15 and c1.pick == SALES          # 옛 동작(장마다 작은 쪽) = 계정 0.4 보다 작음
    shares(c1, acct.pick)
    shares(c2, acct.pick)
    assert (round(c1.share, 9), round(c2.share, 9), round(c1.share + c2.share, 9)) == (0.3, 0.1, 0.4) and "계정 전체에서 작은 쪽(등록)" in c1.basis_text
    shares(c1, SALES)
    assert round(c1.share, 9) == 0.05 and c1.pick == SALES                     # 계정이 판매를 고르면 계약 장도 판매 비중


def test_post_purchase() -> None:
    """D-324 ①④: 로켓그로스 리뷰 이벤트 공제(totalPostPurchaseDeductionAmount) = 원문 값 → 9 '리뷰 이벤트' 줄 · 날짜별 표 위치 · 판단 문장만 쓰던 것 없앰."""
    st = SimpleNamespace(own=defaultdict(float), common=[], loc=defaultdict(list), j=[], share=0.5, reg_share=0.4, fixed_reg={"비중": 0.4},
                         pend_line=lambda row, r: False, ad={"deducted": 0, "base": 0}, milk={"deducted": 0},
                         cfs={"line_fees": 0, "adjust": 0, "pending": 0, "noline": 0}, comp={"paid": 0})
    key = ("2026-11-10", "2026-10-01", "2026-10-07", "로켓그로스", "")
    _rg_notes(st, key, list(key), {"totalPostPurchaseDeductionAmount": 8_880.0})
    assert not [j for j in st.j if "PostPurchase" in j], st.j
    items, _ = common_out(st)
    review = next(x for x in items if x["name"] == "리뷰 이벤트 (체험단)")
    assert (review["coupang_amount"], review["applied_amount"]) == (8_880, -4_440), review
    cat = st.common_items[0][2]
    assert st.loc[cat] == [(key, 8_880.0)] and coupang_by_cat(st)[cat] == 8_880


def test_ad_nocamp_d317() -> None:
    """신규-01 · D-317 ②: 캠페인 없는 광고 조정·지원금 = 그 달 옵션별 배분 합 비율(관리 6,000 ÷ 전체 10,000 = 60%)로 나눔 ·
    줄 위치 = 9 '그 밖의 쿠팡 공제'(D-347 ① · 금액 영향 없음) · D-241 비중(0.5)을 쓰지 않음."""
    cols: dict = defaultdict(lambda: [0.0] * 9)
    pa = [(20261005, 111, 7001, 600.0), (20261005, 111, 7002, 400.0)]
    bill = {(20261005, "111"): 10_000.0, (20261031, ""): -2_000.0}
    st = SimpleNamespace(m="2026-10", mk="202610", d={"ads": (pa, bill, {"202610"}), "ad_bills": {"윙": {}, "로켓그로스": {}}, "ad_progress": {}}, cols=cols, common=[], loc=defaultdict(list), j=[], chk=[],
                         share=0.5, reg_share=0.4, fixed_reg={"비중": 0.4}, lines=lambda: iter([]), ad_note="",
                         managed_vid=lambda v: ({"7001": ("P1", True), "7002": ("P2", False)}[str(v)]))
    ads(st)
    assert st.ad_alloc_share == 0.6 and [c for _n, _a, c in st.common] == [AD_NOCAMP], st.common
    assert round(cols["P1"][5]) == -6_600, cols["P1"]                  # 캠페인 광고비 관리 몫 6,000 × 1.1
    items, applied = common_out(st)
    etc = next(x for x in items if x["name"] == "그 밖의 쿠팡 공제")
    assert (etc["coupang_amount"], etc["applied_amount"]) == (-2_200, 1_320), etc     # −2,200 × 60% (D-241 0.5 였으면 1,100)


def _ad_month(m: str, bills: dict, wing: list, rg: list | None = None, charged: float = 0.0, rg_bills: dict | None = None,
              plan: tuple = (), progress: dict | None = None, no_file: bool = False) -> SimpleNamespace:
    """T-186 시험 자료 — 윙 줄 = (지급일, 판매 기간 시작, 차감 사유) · rg = 로켓그로스 줄 (지급일, 시작, 끝, 비율, 광고 공제 · 달 표시 = 판매 달) ·
    charged = 그 달 광고 청구(부가세 전) · bills·rg_bills = 달별 윙·로켓그로스 청구금액 · no_file = 그 달 광고센터 파일 자체가 없음(청구 줄도 없음 · T-200 ③)."""
    lines = []
    for day, start, why, *more in wing:                    # more = (최종지급액(없으면 1 = 지급할 돈 있음 · T-201 미납 판정), 지급비율(없으면 70))
        fin, pw = (more + [1, "70"][len(more):])[:2]
        row = ["", "", day, start, start, pw, "예정" if day in plan else "지급 완료"]
        lines.append(((day, start, start, "윙", pw), row, {"채널": "윙", "차감 사유": [{"사유": k, "금액": v} for k, v in why], "최종지급액": fin}))
    for day, start, end, pct_, amt, *fin in rg or []:
        row = ["", "", day, start, end, pct_, "지급 완료"]
        lines.append(((day, start, end, "로켓그로스", pct_), row, {"채널": "로켓그로스", "adSalesOffsetYearMonthBreakdown": json.dumps({start[:7]: amt} if amt else {}),
                                                              "최종지급액": (fin or [1])[0]}))
    st = SimpleNamespace(m=m, mk=m.replace("-", ""), d={"ads": ([], {} if no_file else {(int(m.replace("-", "") + "15"), ""): charged}, set()),
                                                        "ad_bills": {"윙": bills, "로켓그로스": rg_bills if rg_bills is not None else dict.fromkeys(bills, 0)},
                                                        "ad_progress": progress or {}},
                         cols=defaultdict(lambda: [0.0] * 9), common=[], loc=defaultdict(list), j=[], chk=[], lines=lambda: iter(lines), ad_note="", ad_check=[],
                         managed_vid=lambda v: ("", False), unpaid={}, milk={"deducted": 0}, cfs={"line_fees": 0, "adjust": 0, "pending": 0, "noline": 0}, comp={"paid": 0})
    ads(st)
    return st


def _ad_dates(st: SimpleNamespace, cost: float) -> tuple[dict, float]:
    """관리 몫 100% 로 날짜별 표 광고 위치 — ({지급일: 뺀 금액}, 지급일 미정 금액)."""
    st.common_items, dep = [], Counter()
    st.coupang_cat = coupang_by_cat(st)
    _cost_locs(st, dep, {}, {5: -cost, 6: 0, 7: 0, 8: 0}, [])
    got: Counter = Counter()
    for k, v in dep.items():
        got[k[0]] += -v
    return {k: round(v) for k, v in got.items() if round(v)}, round(st.unlocated["ad"])


def test_t186_wing_ad_deducted() -> None:
    """T-186: 쿠팡이 윙 지급 줄에서 이미 뺀 광고비(달 표시 없음)는 '아직 안 뺀 금액'이 아님 — 광고 달 = 줄의 판매 달(그 달 윙 청구액까지) ·
    기대값 = 쿠팡 원문 금액(광고센터 nonRod 청구 127,478 = 98,095 + 223,665 − 202,522 + 8,240 · 4월 66,000)."""
    ad = "상품/브랜드광고비"
    wing = [("2026-05-26", "2026-04-27", [(ad, 66_000)]), ("2026-05-26", "2026-05-01", [(ad, 98_095)]), ("2026-06-01", "2026-05-04", [(ad, 223_665)]),
            ("2026-06-09", "2026-05-11", [(ad, -202_522)]), ("2026-06-16", "2026-05-18", []),
            ("2026-07-01", "2026-05-01", [(ad, 8_240), ("판매자서비스이용료", 55_000)])]
    bills = {"2026-04": 66_000, "2026-05": 127_478}
    for m, charged, want in (("2026-04", 60_000.0, {"2026-05-26": 66_000}),
                             ("2026-05", 115_889.0, {"2026-05-26": 98_095, "2026-06-01": 223_665, "2026-06-09": -202_522, "2026-07-01": 8_240})):
        st = _ad_month(m, bills, wing, charged=charged)
        assert {k[0]: a for k, a in st.loc["ad"]} == want and st.ad["deducted"] == sum(want.values()), (m, st.loc["ad"])
        assert abs(st.chk[0]["차이"]) < 1 and not [j for j in st.j if "윙 지급 줄" in j], (st.chk, st.j)
        assert _ad_dates(st, sum(want.values())) == (want, 0), m          # 날짜별 표 = 쿠팡이 실제로 뺀 날 · '지급일 미정' 0
    # 로켓그로스 + 윙 = 둘 다
    st = _ad_month("2026-05", bills, wing, rg=[("2026-06-12", "2026-05-04", "2026-05-10", "70", 500), ("2026-05-12", "2026-04-06", "2026-04-12", "70", 70)],
                   charged=(127_478 + 500) / 1.1, rg_bills={"2026-04": 70, "2026-05": 500})
    assert st.ad["deducted"] == 127_978 and abs(st.chk[0]["차이"]) < 1, st.chk


def test_t186_wing_ad_carry() -> None:
    """T-186 · D-289 ②: 그 달 줄에서 모자란 몫은 뒤 달 줄에서 빠짐(지급 순서 누적) — 뒤 달 줄의 그 달 청구를 넘는 금액 = 앞 달 모자란 몫 ·
    같은 금액 먼저(앞 달 미납이 남아도 다음 달들이 자기 청구액 그대로 빠진 실측) · 못 가른 금액 = '확인 필요'(위치에 안 넣음)."""
    def line(day, start, a):
        return start[:7], (day, start, start, "윙", "70"), a
    # 6월 청구 137,530 한 푼도 못 뺌 → 7월 줄 79,273 + 8월 줄 58,257
    got, unk = ad_months({"2026-06": 137_530, "2026-07": 141_730, "2026-08": 90_254},
                              [line("2026-08-10", "2026-07-06", 100_000), line("2026-09-01", "2026-07-01", 121_003),
                               line("2026-09-20", "2026-08-03", 148_511)])
    tot = {m: sum(a for _k, a in v) for m, v in got.items()}
    assert tot == {"2026-06": 137_530, "2026-07": 141_730, "2026-08": 90_254} and not unk, (tot, unk)
    assert [(k[0], a) for k, a in got["2026-06"]] == [("2026-08-10", 79_273), ("2026-09-20", 58_257)], got["2026-06"]
    # 4월 1,108 은 끝내 안 빠짐 · 7월 333 은 8월 줄에서 빠짐(같은 금액) → 4월 위치 0 · 8월 = 청구 그대로
    got, unk = ad_months({"2026-04": 1_108, "2026-07": 333, "2026-08": 1_577}, [line("2026-09-10", "2026-08-10", 1_910)])
    assert {m: sum(a for _k, a in v) for m, v in got.items() if v} == {"2026-07": 333, "2026-08": 1_577} and not unk, (got, unk)
    # 음수 청구(지원금) · 청구 0 인 달의 환급 · 앞 달 미납 없는 넘침 · 청구 자료 없는 달 = 확인 필요(달 모름)
    got, unk = ad_months({"2026-01": -356, "2026-02": 0, "2026-03": 0},
                              [line("2026-02-10", "2026-01-12", -356), line("2026-03-10", "2026-02-12", -80_321), line("2026-04-10", "2026-03-12", 1_802),
                               line("2026-06-10", "2026-05-12", 56_030)])
    assert got["2026-01"] == [(("2026-02-10", "2026-01-12", "2026-01-12", "윙", "70"), -356)], got
    assert [(m, a) for _k, m, a in unk] == [("2026-02", -80_321), ("2026-03", 1_802), ("2026-05", 56_030)] and not any(got[m] for m in ("2026-02", "2026-03", "2026-05")), (got, unk)
    # 같은 것을 한 달 계산에서: 청구 자료 없는 달 = 지금처럼 '확인 필요' 문장만(위치·뺀 금액 0) · 이월 = 설명 한 줄
    st = _ad_month("2026-05", {}, [("2026-06-10", "2026-05-12", [("상품/브랜드광고비", 56_030)])])
    assert st.ad["deducted"] == 0 and not st.loc["ad"] and [j for j in st.j if j.startswith("확인 필요") and "56030" in j.replace(",", "")], st.j
    st = _ad_month("2026-03", {"2026-03": 12_354, "2026-04": 219_996}, [("2026-05-20", "2026-04-13", [("상품/브랜드광고비", 232_350)])], charged=12_354 / 1.1)
    assert st.ad["deducted"] == 12_354 and st.loc["ad"][0][0][0] == "2026-05-20" and [j for j in st.j if "이월" in j and "12,354" in j], (st.loc, st.j)


def test_t186_ad_bills_file() -> None:
    """T-186: 광고 청구액 = 광고정산 json summary(nonRod 윙 · rocketGrowth 로켓그로스) totalFinalAmount(부가세 포함) · null = 0 · 칸 없음 = 모름(달 안 넣음) ·
    2025 판매 달 = 안 씀(정산서 지급 줄에 2025 판매 줄이 없음 D-328 → 남겨 두면 안 빠진 청구로 보여 2026 이월을 가져감) · 괄호 계정 ·
    진행 중 달 파일 = 끝난 달 파일 없는 달만 읽음(T-198 ②-a · 옛 기대 = 안 읽음)."""
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "검증자료" / "광고"
        d.mkdir(parents=True)
        for name, data in (("가짜[나다]-x1_광고정산_202512", {"summary": {"nonRod": {"totalFinalAmount": 8_309}, "rocketGrowth": {"totalFinalAmount": 24_651}}}),
                           ("가짜[나다]-x1_광고정산_202604", {"summary": {"nonRod": None, "rocketGrowth": None}, "items": []}),
                           ("가짜[나다]-x1_광고정산_202605", {"summary": {"nonRod": {"billableAmount": 115_889, "totalFinalAmount": 127_478},
                                                                  "rocketGrowth": {"totalFinalAmount": 500}}, "items": []}),
                           ("가짜[나다]-x1_광고정산_202606", {"summary": {}, "items": []}),
                           ("가짜[나다]-x1_광고정산진행_202607", {"summary": {"nonRod": {"totalFinalAmount": 9}}}),
                           ("가짜나-x1_광고정산_202605", {"summary": {"nonRod": {"totalFinalAmount": 5}}})):
            (d / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
        assert AC.ad_bills(Path(tmp), "가짜[나다]-x1") == {"윙": {"2026-04": 0, "2026-05": 127_478, "2026-07": 9}, "로켓그로스": {"2026-04": 0, "2026-05": 500}}


def test_t198_ad_progress_month() -> None:
    """T-198 ②-a: 진행 중 달(끝난 달 광고정산 파일 없음) = `광고정산진행` 일별 청구(어제까지)로 5 광고비·광고 검산 · 끝난 달 파일이 오면 그것이 우선(대체).
    기대값 = output48 11월 7계정 검산 실패 원인(청구 0 ↔ 쿠팡이 뺀 11월 광고비 · 예 nicoable 진행 청구 1,661,021 · 11-27 지급 줄 공제 842,733)."""
    acct = "가짜-x1"
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "검증자료" / "광고"
        d.mkdir(parents=True)
        def put(name: str, nr: int, rg: int, day: int, period: list | None = None) -> None:
            data = {"summary": {"nonRod": {"totalFinalAmount": nr}, "rocketGrowth": {"totalFinalAmount": rg}},
                    "items": [{"date": day, "campaignId": 7, "billableAmount": round((nr + rg) / 1.1)}]}
            (d / f"{name}.json").write_text(json.dumps({**({"기간": period} if period else {}), **data}), encoding="utf-8")
        put(f"{acct}_광고정산_202610", 1_100, 2_200, 20261015)
        put(f"{acct}_광고정산진행_202610", 1, 2, 20261015, ["2026-10-01", "2026-10-30"])     # 끝난 달 파일 있음 = 안 씀
        put(f"{acct}_광고정산진행_202611", 485_072, 1_175_949, 20261101, ["2026-11-01", "2026-11-26"])
        base = Path(tmp)
        assert AC.ad_bills(base, acct) == {"윙": {"2026-10": 1_100, "2026-11": 485_072}, "로켓그로스": {"2026-10": 2_200, "2026-11": 1_175_949}}, AC.ad_bills(base, acct)
        assert AC.ad_files(base, acct)[1] == {(20261015, "7"): 3_000, (20261101, "7"): 1_510_019}, AC.ad_files(base, acct)
        assert AC.ad_progress(base, acct) == {"2026-11": ["2026-11-01", "2026-11-26"]}, AC.ad_progress(base, acct)
    # 한 달 계산: 진행 청구 = 뺀 것 + 지급일 미정(뒤 달 없음) → 검산 통과 · 판단 문장 = 진행 중 달 청구
    ad = "상품/브랜드광고비"
    st = _ad_month("2026-11", {"2026-11": 485_072}, [("2026-11-27", "2026-11-02", [(ad, 285_763)])], charged=485_072 / 1.1, rg_bills={"2026-11": 0},
                   plan=("2026-11-27",), progress={"2026-11": ["2026-11-01", "2026-11-26"]})
    assert st.chk[0]["차이"] == 0 and st.chk[0]["값"][1:] == [285_763, 199_309], st.chk
    assert "진행 중 달 일별 청구(2026-11-01~2026-11-26" in st.ad_note and "아직 없음" not in st.ad_note, st.ad_note


def test_t200_ad_no_file_as_deducted() -> None:
    """T-200 ③ · D-440: 그 달 광고센터 파일이 아예 없음(광고센터에 못 들어가는 계정 — output50 hellojin 광고센터 로그인 실패 · 정산서 이틀 안 만듦)
    = 5 광고비 = 쿠팡이 지급 줄에서 뺀 금액 그대로(윙 줄 = 판매 달 · 로켓그로스 = 달 표시 · 9 공통 '상품 표시 없음') · 광고 검산 = 차이로 안 셈 +
    '확인 필요'(상태 사유). 옛 = 윙 공제는 '달 못 가름'으로 빠지고 청구 0 ↔ 로켓그로스 공제 = 검산 실패 · 5 광고비 0. 뺀 광고비 없음 = 옛 그대로."""
    from coupang_analytics.settlement_consignor_month_out import check_lists, month_status
    ad = "상품/브랜드광고비"
    st = _ad_month("2026-10", {}, [("2026-11-10", "2026-10-13", [(ad, 56_030)])], [("2026-11-06", "2026-10-01", "2026-10-31", "70", 66_324)],
                   rg_bills={}, no_file=True)
    assert st.ad["deducted"] == 122_354 and sum(a for _k, a in st.loc["ad"]) == 122_354, (st.ad, st.loc)          # 옛 = 66,324(윙 빠짐)
    assert st.chk[-1]["차이"] == 0 and "확인 필요" in st.chk[-1] and len(st.chk) == 1, st.chk                       # 옛 = 차이 −66,324
    assert [(n, a, k) for n, a, k in st.common if "광고센터 청구 자료 없음" in n] == [(st.common[0][0], 122_354, "ad")], st.common
    assert st.ad_check and "122,354" in st.ad_check[0] and "광고 안 함으로 분류했지만 쿠팡이 광고비를 뺌" in st.ad_check[0] and st.ad_check[0] in st.j and "D-440" in st.ad_note, (st.ad_check, st.ad_note)
    assert month_status(False, check_lists(SimpleNamespace(late=[], hold=[], pend_check=[], ad_check=st.ad_check))) == "확인 필요"
    # 파일 없음 + 쿠팡이 뺀 광고비 없음 = 옛 그대로(확인 필요 없음 · 검산 0)
    st = _ad_month("2026-01", {}, [], [], rg_bills={}, no_file=True)
    assert not st.ad_check and st.chk[-1]["차이"] == 0 and not [c for c in st.common if "청구 자료 없음" in c[0]], (st.ad_check, st.chk)
    # 파일은 있는데 요약 칸만 없음(청구 줄 있음) = 옛 그대로(새 규칙 아님)
    st = _ad_month("2026-07", {}, [], [("2026-08-20", "2026-07-06", "2026-07-12", "70", 66_324)])
    assert st.chk[0]["차이"] == -66_324 and not st.ad_check, st.chk


def test_t186_2025_bill_not_owed() -> None:
    """T-186 ②: 정산서 지급 줄에 2025 판매 줄이 없음(D-328) → 2025 청구가 '안 빠진 청구'로 남아 2026 이월을 가져가면 안 됨.
    기대값 = 쿠팡 원문 금액: 9월 줄 866,759 = 9월 청구 854,588 + 7월 남은 8,398 + 8월 남은 3,773(2025-12 청구 8,309 은 2025 줄에서 빠짐)."""
    bill = {"202512": 8_309, "202607": 1_652_221, "202608": 570_706, "202609": 854_588}
    ad = "상품/브랜드광고비"
    wing = [("2026-08-20", "2026-07-06", [(ad, 1_643_823)]), ("2026-09-20", "2026-08-10", [(ad, 566_933)]), ("2026-10-20", "2026-09-07", [(ad, 866_759)])]
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "검증자료" / "광고"
        d.mkdir(parents=True)
        for ym, n in bill.items():
            (d / f"가짜-x1_광고정산_{ym}.json").write_text(json.dumps({"summary": {"nonRod": {"totalFinalAmount": n}, "rocketGrowth": None}}), encoding="utf-8")
        bills = AC.ad_bills(Path(tmp), "가짜-x1")["윙"]
    for m in ("2026-07", "2026-08", "2026-09"):
        want = bill[m.replace("-", "")]
        st = _ad_month(m, bills, wing, charged=want / 1.1)
        assert st.ad["deducted"] == want and _ad_dates(st, want)[1] == 0 and not [j for j in st.j if j.startswith("확인 필요: 윙")], (m, st.loc, st.j)


RG_0930 = [("2026-10-15", "2026-09-07", "2026-09-13", "70", 1_505_014), ("2026-11-03", "2026-09-28", "2026-09-30", "70", 94_419),
           ("2026-11-03", "2026-10-01", "2026-10-04", "70", 272_357), ("2026-11-06", "2026-10-05", "2026-10-11", "70", 1_100_159)]


def test_t186_partly_deducted() -> None:
    """T-186 ②: 일부만 빠진 달 — 안 빠진 몫 = '지급일 미정', 뺀 몫 = 실제 뺀 날. 기대값 = 쿠팡 원문 금액(로켓그로스 청구 9월 1,646,910·10월 1,533,752 ·
    9/30 광고 47,477 은 같은 지급일 10/1~4 줄에서 빠짐 D-308 ② → 10월 안 빠진 몫 = 1,533,752 − (1,372,516 − 47,477) = 208,713)."""
    rb = {"2026-09": 1_646_910, "2026-10": 1_533_752}
    z = dict.fromkeys(rb, 0)
    st = _ad_month("2026-09", z, [], RG_0930, charged=1_646_910 / 1.1, rg_bills=rb)
    assert _ad_dates(st, 1_646_910) == ({"2026-10-15": 1_505_014, "2026-11-03": 141_896}, 0) and abs(st.chk[0]["차이"]) < 1, (st.loc, st.chk)
    st = _ad_month("2026-10", z, [], RG_0930, charged=1_533_752 / 1.1, rg_bills=rb)
    assert _ad_dates(st, 1_533_752) == ({"2026-11-03": 224_880, "2026-11-06": 1_100_159}, 208_713), st.loc
    assert [j for j in st.j if "208,713" in j and "아직 안 뺌" in j], st.j            # 뒤 달 광고 줄 없음 = 아직 안 뺀 것
    # 한 푼도 안 빠진 달 = 전부 미정 · 관리 몫 일부(40%)면 미정도 같은 비율
    st = _ad_month("2026-10", {"2026-10": 0}, [], [], charged=113_050 / 1.1, rg_bills={"2026-10": 113_050})
    assert _ad_dates(st, 113_050 * 0.4) == ({}, 45_220), st.loc
    # 윙 예정 줄에 이미 공제가 잡힌 금액 = 그 예정 줄 날짜(미정으로 또 빼지 않음)
    ad = "상품/브랜드광고비"
    st = _ad_month("2026-10", {"2026-10": 1_291_803}, [("2026-11-13", "2026-10-19", [(ad, 1_006_429)]), ("2026-12-01", "2026-10-01", [(ad, 285_374)])],
                   charged=1_291_803 / 1.1)
    assert _ad_dates(st, 1_291_803) == ({"2026-11-13": 1_006_429, "2026-12-01": 285_374}, 0), st.loc
    # 부호가 섞인 달(지원금 음수 줄) + 마지막 8,240 이 아직 안 빠짐
    st = _ad_month("2026-05", {"2026-05": 127_478}, [("2026-05-26", "2026-05-01", [(ad, 98_095)]), ("2026-06-01", "2026-05-04", [(ad, 223_665)]),
                                                     ("2026-06-09", "2026-05-11", [(ad, -202_522)])], charged=115_889)
    assert _ad_dates(st, 127_478) == ({"2026-05-26": 98_095, "2026-06-01": 223_665, "2026-06-09": -202_522}, 8_240), st.loc
    # 끝전 ±2원 = 다 빠진 것(D-281) · 청구 자료 없는 달(로켓그로스 달 표시만) = 미정 안 지어냄
    st = _ad_month("2026-04", {"2026-04": 51_302}, [("2026-05-20", "2026-04-13", [(ad, 51_300)])], charged=51_302 / 1.1)
    assert _ad_dates(st, 51_302) == ({"2026-05-20": 51_302}, 0), st.loc
    st = _ad_month("2026-07", {}, [], [("2026-08-20", "2026-07-06", "2026-07-12", "70", 66_324)], charged=70_000 / 1.1)
    assert _ad_dates(st, 70_000) == ({"2026-08-20": 70_000}, 0) and st.ad["deducted"] == 66_324, st.loc


def test_t186_rg_month_border() -> None:
    """T-186 ②: 로켓그로스 달 경계 이동 = 누적으로 다 빠진 달은 미정 0 (원문: 6월 +154,216 / 7월 −154,216 · 3월 +182,646 → 4월 −2,023,119 → 5월 +1,840,473)."""
    rg = [("2026-07-20", "2026-06-15", "2026-06-21", "70", 520_374), ("2026-08-03", "2026-06-29", "2026-06-30", "70", 200_000),
          ("2026-09-01", "2026-06-29", "2026-06-30", "30", 0), ("2026-08-03", "2026-07-01", "2026-07-05", "70", 300_000),
          ("2026-08-24", "2026-07-20", "2026-07-26", "70", 1_010_469)]
    rb = {"2026-06": 566_158, "2026-07": 1_464_685}
    z = dict.fromkeys(rb, 0)
    st = _ad_month("2026-06", z, [], rg, charged=566_158 / 1.1, rg_bills=rb)
    assert _ad_dates(st, 566_158) == ({"2026-07-20": 520_374, "2026-08-03": 45_784}, 0) and abs(st.chk[0]["차이"]) < 1, st.loc
    st = _ad_month("2026-07", z, [], rg, charged=1_464_685 / 1.1, rg_bills=rb)
    assert _ad_dates(st, 1_464_685) == ({"2026-08-03": 454_216, "2026-08-24": 1_010_469}, 0) and abs(st.chk[0]["차이"]) < 1, st.loc
    got, unk = ad_months({"2026-03": 4_914_137, "2026-04": 5_461_081, "2026-05": 3_007_045},
                         [("2026-03", ("2026-05-04", "2026-03-30", "2026-03-31", "로켓그로스", "70"), 5_096_783),
                          ("2026-04", ("2026-05-25", "2026-04-20", "2026-04-26", "로켓그로스", "70"), 3_437_962),
                          ("2026-05", ("2026-06-15", "2026-05-11", "2026-05-17", "로켓그로스", "70"), 4_847_518)], rg=True)
    assert {m: sum(a for _k, a in v) for m, v in got.items()} == {"2026-03": 4_914_137, "2026-04": 5_461_081, "2026-05": 3_007_045} and not unk, got
    assert sorted(k[0] for k, _a in got["2026-04"]) == ["2026-05-04", "2026-05-25", "2026-06-15"], got["2026-04"]
    # 짝 없는 넘침·음수 = 쿠팡 달 표시대로 그 달에 둠(지어내지 않음) · 지급일이 다르면 다음 달 첫 줄을 안 가져옴
    k1, k2 = ("2026-02-20", "2026-01-12", "2026-01-18", "로켓그로스", "70"), ("2026-03-20", "2026-02-01", "2026-02-08", "로켓그로스", "70")
    got, unk = ad_months({"2026-01": 1_000, "2026-02": 500}, [("2026-01", k1, 1_300), ("2026-02", k2, 500)], rg=True)
    assert {m: v for m, v in got.items() if v} == {"2026-01": [(k1, 1_000), (k1, 300)], "2026-02": [(k2, 500)]} and not unk, got
    got, unk = ad_months({"2026-01": 0}, [("2026-01", k1, -961)], rg=True)
    assert got["2026-01"] == [(k1, -961)] and not unk, got
    got, _unk = ad_months({"2026-01": 1_000, "2026-02": 500}, [("2026-01", ("2026-03-13", "2026-01-26", "2026-01-31", "로켓그로스", "70"), 700), ("2026-02", k2, 500)], rg=True)
    assert sum(a for _k, a in got["2026-01"]) == 700 and got["2026-02"] == [(k2, 500)], got
    # 두 곳에서 채움 = 앞 달 넘침 100 먼저 + 같은 지급일 다음 달 첫 줄 200 만(두 번 안 채움) · 채운 달은 뒤 달 넘침을 또 안 가져감
    k3, k4 = ("2026-03-27", "2026-02-23", "2026-02-28", "로켓그로스", "70"), ("2026-03-27", "2026-03-01", "2026-03-08", "로켓그로스", "70")
    k5 = ("2026-04-20", "2026-03-16", "2026-03-22", "로켓그로스", "70")
    ls = [("2026-01", k1, 1_100), ("2026-02", k3, 700), ("2026-03", k4, 500), ("2026-03", k5, 900)]
    got, unk = ad_months({"2026-01": 1_000, "2026-02": 1_000, "2026-03": 900}, ls, rg=True)
    assert got["2026-02"] == [(k3, 700), (k1, 100), (k4, 200)] and sum(a for _k, a in got["2026-03"]) == 1_200 and not unk, got
    got, _unk = ad_months({"2026-01": 1_000, "2026-02": 1_000}, ls, rg=True)                 # 3월 청구 자료 없음 = 3월 줄을 안 가져옴
    assert got["2026-02"] == [(k3, 700), (k1, 100)] and got["2026-03"] == [(k4, 500), (k5, 900)], got
    # 뒤 달 광고 줄이 있는데도 남은 몫 = 미정 + '확인 필요'(미납일 수 있음 D-309 · 숫자 안 지어냄)
    st = _ad_month("2026-06", {"2026-06": 0, "2026-07": 0}, [], [("2026-08-24", "2026-07-20", "2026-07-26", "70", 29_990)], charged=73_000 / 1.1,
                   rg_bills={"2026-06": 73_000, "2026-07": 29_990})
    assert _ad_dates(st, 73_000) == ({}, 73_000) and [j for j in st.j if j.startswith("확인 필요: 2026-06 로켓그로스") and "73,000" in j], st.j


def _mk(day: str, start: str, pct_: str, amt: float) -> tuple:
    return (day, start, start, "로켓그로스", pct_), amt


def test_t179_milk_months() -> None:
    """T-179 ⑩: 쿠팡은 한 달 밀크런을 여러 지급일에 나눠 뺌 → 나눠 뺀 합이 파일 합과 원 단위로 같으면 찾은 것 · 1원이라도 다르면 못 찾음(느슨하게 안 맞춤).
    기대값 = 쿠팡 원문 금액(nicoable 5·6·8·10월 · 91white 4·5월 · ski1121 2·3월 · woolins 10월)."""
    nic = {"2026-05": 60_500, "2026-06": 144_760, "2026-07": 59_180, "2026-08": 69_850, "2026-09": 13_200, "2026-10": 25_300}
    lines = [_mk("2026-06-23", "2026-05-18", "70", 52_908), _mk("2026-06-29", "2026-05-25", "70", 7_592), _mk("2026-07-03", "2026-06-01", "70", 144_760),
             _mk("2026-08-10", "2026-07-06", "70", 59_180), _mk("2026-10-07", "2026-09-01", "70", 53_566), _mk("2026-10-15", "2026-09-07", "70", 16_284),
             _mk("2026-11-03", "2026-10-01", "70", 13_200), _mk("2026-11-06", "2026-10-05", "70", 9_983), _mk("2027-01-04", "2026-11-30", "30", 15_317)]
    got = {m: [(k[0], a) for k, a in xs] for m, xs in milk_months(nic, lines).items()}
    assert got == {"2026-05": [("2026-06-23", 52_908), ("2026-06-29", 7_592)], "2026-06": [("2026-07-03", 144_760)], "2026-07": [("2026-08-10", 59_180)],
                   "2026-08": [("2026-10-07", 53_566), ("2026-10-15", 16_284)], "2026-09": [("2026-11-03", 13_200)],
                   "2026-10": [("2026-11-06", 9_983), ("2027-01-04", 15_317)]}, got
    # 1원 다름 = 못 찾음 · 덜 빠짐(woolins 194,000 중 13,834) = 못 찾음 · 달이 끝나기 전 지급 줄 = 그 달 것 아님
    assert milk_months({"2026-08": 69_851}, lines) == {} and milk_months({"2026-10": 194_000}, [_mk("2026-11-13", "2026-10-12", "70", 9_684),
                                                                                               _mk("2026-12-01", "2026-10-12", "30", 4_150)]) == {}
    assert milk_months({"2026-08": 69_850}, [_mk("2026-08-20", "2026-07-06", "70", 53_566), _mk("2026-10-15", "2026-09-07", "70", 16_284)]) == {}
    # 한 지급 줄에 두 달 몫이 섞임(91white 06-09 21,806 = 4월 14,634 + 5월 7,172) → 두 달 합 47,190 이 줄 합과 같고 지급 순서대로 앞 달부터
    w = [_mk("2026-05-19", "2026-04-13", "70", 7_075), _mk("2026-06-01", "2026-04-13", "30", 3_675), _mk("2026-06-02", "2026-05-01", "70", 9_596),
         _mk("2026-06-09", "2026-05-04", "70", 21_806), _mk("2026-06-10", "2026-05-01", "30", 925), _mk("2026-07-01", "2026-05-04", "30", 4_113),
         _mk("2026-07-03", "2026-06-01", "70", 14_080)]
    got = {m: [(k[0], a) for k, a in xs] for m, xs in milk_months({"2026-04": 34_980, "2026-05": 12_210, "2026-06": 14_080}, w).items()}
    assert got["2026-04"] == [("2026-05-19", 7_075), ("2026-06-01", 3_675), ("2026-06-02", 9_596), ("2026-06-09", 14_634)], got
    assert got["2026-05"] == [("2026-06-09", 7_172), ("2026-06-10", 925), ("2026-07-01", 4_113)] and got["2026-06"] == [("2026-07-03", 14_080)], got
    # 사이에 다른 달을 한 번에 뺀 지급일이 끼어도 남은 줄끼리 이어서 봄(ski1121 2월 208,445 + 358,825 · 3월 = 04-03 689,591)
    got = milk_months({"2026-02": 567_270, "2026-03": 689_591}, [_mk("2026-03-05", "2026-01-26", "70", 208_445), _mk("2026-04-03", "2026-03-01", "70", 689_591),
                                                                 _mk("2026-04-06", "2026-02-23", "30", 358_825)])
    assert [a for _k, a in got["2026-02"]] == [208_445, 358_825] and [a for _k, a in got["2026-03"]] == [689_591], got
    # 파일 → 달 합(글자 금액 · 취소수수료) · 2025 달 = 정산 밖 · 괄호 계정 · 없음 = {}
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp) / "검증자료" / "광고"
        d.mkdir(parents=True)
        for ym in ("202512", "202605"):
            (d / f"가짜[나다]-x1_밀크런_{ym}.xlsx").write_bytes(b"")
        real, AC.milk_file = AC.milk_file, lambda p: [("1", 52_908.0), ("2", 7_592.0)]
        try:
            assert AC.milk_totals(Path(tmp), "가짜[나다]-x1") == {"2026-05": 60_500.0} and AC.milk_totals(Path(tmp), "x") == {}
        finally:
            AC.milk_file = real


def test_t179_ad_wait() -> None:
    """T-179 ⑩: 광고 청구 = 뺀 것 + '지급일 미정'(쿠팡이 아직 안 뺀 몫) 이면 검산 통과 · 끝전 ±2원 = 통과(D-281) · 청구 자료 없는 달 = 실패
    (뒤 달 지급이 끝났는데 안 뺀 몫 = 미납·확인 필요 갈래는 test_t201_ad_unpaid · T-201 에서 옮김)."""
    rb = {"2026-09": 1_646_910, "2026-10": 1_533_752}
    z = dict.fromkeys(rb, 0)
    st = _ad_month("2026-10", z, [], RG_0930, charged=1_533_752 / 1.1, rg_bills=rb)
    assert st.chk[0]["차이"] == 0 and st.chk[0]["값"][1:] == [1_325_039, 208_713], st.chk
    ad = "상품/브랜드광고비"
    st = _ad_month("2026-04", {"2026-04": 51_302}, [("2026-05-20", "2026-04-13", [(ad, 51_300)])], charged=51_301.7 / 1.1)
    assert st.chk[0]["차이"] == 0 and st.chk[0]["끝전(±2원 · D-281)"] == 1.7, st.chk
    st = _ad_month("2026-07", {}, [], [("2026-08-20", "2026-07-06", "2026-07-12", "70", 66_324)])
    assert st.chk[0]["차이"] == -66_324, st.chk


def test_t201_ad_unpaid() -> None:
    """T-201 ①·③: 광고 안 빠진 몫 4갈래 — 기대값 = output50 원문 꼴.
    ① 미납(D-309 ①) = 그 달 최종액(30%) 회차 뒤 · 뒤 달 지급 완료 줄 최종지급액 모두 0 → 공제 = 쿠팡이 뺀 값 그대로(theirumlab 2026-04 청구 72,856 ·
    뺀 65,870 · 미납 6,986 · 고치기 전 = 청구 전액 공제 + 검산 실패) · 참고 줄(비고) · 검산 통과.
    뒤 줄에 지급한 돈이 있었는데 안 뺌 = 확인 필요(검산 실패 그대로) · 그 달 30% 회차 전 = 예정(guarisen2024 2026-10 22,000) ·
    ③ 정산 예정 줄의 예상 광고 공제는 '이미 뺐다'가 아님(gyi0101 2026-10 윙 111 · 고치기 전 = 뒤 달 광고 공제 있음으로 셈 → 실패)."""
    from coupang_analytics.settlement_consignor_month_calc import unpaid_remarks
    apr = [("2026-05-12", "2026-04-06", "2026-04-12", "70", 48_686, 0), ("2026-06-01", "2026-04-06", "2026-04-12", "30", 17_184, 0)]
    st = _ad_month("2026-04", {"2026-04": 0}, [], apr + [("2026-07-03", "2026-06-01", "2026-06-07", "70", 0, 0)], charged=72_856 / 1.1,
                   rg_bills={"2026-04": 72_856})
    assert st.chk[0]["차이"] == 0 and st.chk[0]["미납"] == 6_986 and st.chk[0]["값"][1:] == [65_870, 0], st.chk
    assert round(st.ad["charged"]) == 65_870 and round(sum(a for n, a, c in st.common if c in ("ad", "ad:nocamp"))) == 65_870, (st.ad, st.common)
    assert unpaid_remarks(st) == ["광고비 미납 6,986원 — 쿠팡 정산에서 빠지지 않은 광고비(쿠팡 청구 여부 확인 필요 · 이 정산서에 공제하지 않음)"], st.unpaid
    assert _ad_dates(st, 65_870) == ({"2026-05-12": 48_686, "2026-06-01": 17_184}, 0), st.loc          # 미납 = 날짜별 표 '지급일 미정' 아님
    # 뒤 달 줄이 돈을 지급함 = 확인 필요(검산 실패 그대로 · 금액 = 청구 전액)
    st = _ad_month("2026-04", {"2026-04": 0}, [], apr + [("2026-07-03", "2026-06-01", "2026-06-07", "70", 0, 5_000)], charged=72_856 / 1.1,
                   rg_bills={"2026-04": 72_856})
    assert round(st.chk[0]["차이"]) == 6_986 and not st.unpaid and [j for j in st.j if j.startswith("확인 필요") and "6,986" in j], (st.chk, st.j)
    # 그 달 30% 회차 아직(70% 줄만) = 예정 — 뒤 달 줄이 지급돼도(guarisen2024 2026-10 · 11-27 11월 줄 지급)
    wing = [("2026-11-20", "2026-10-26", [(ad := "상품/브랜드광고비", 460_182)]), ("2026-11-27", "2026-11-02", [(ad, 96_936)])]
    for bills in ({"2026-10": 482_182}, {"2026-10": 482_182, "2026-11": 96_936}):
        st = _ad_month("2026-10", bills, wing, charged=482_182 / 1.1)
        assert st.chk[0]["차이"] == 0 and st.chk[0]["값"][2] == 22_000 and not st.unpaid, (bills, st.chk)
    # 30% 회차 지급 끝(뺄 돈 0) 뒤: 뒤 달 줄이 지급함 = 확인 필요 · 뒤 달 줄도 0 = 미납
    for fin, want_gap, want_unpaid in ((96_000, 22_000, 0), (0, 0, 22_000)):
        w30 = [wing[0], ("2026-12-01", "2026-10-31", [], 0, "30"), ("2026-11-27", "2026-11-02", [(ad, 96_936)], fin)]
        st = _ad_month("2026-10", {"2026-10": 482_182, "2026-11": 96_936}, w30, charged=482_182 / 1.1)
        assert round(st.chk[0]["차이"]) == want_gap and round(st.chk[0]["미납"]) == want_unpaid, (fin, st.chk)
    # ③ 정산 예정 줄(12-04 11월 줄)의 예상 광고 공제 = 아직 안 뺀 것 → 30% 지급 끝·뒤 달 지급 완료 줄 없음 = 예정(gyi0101 2026-10 윙 111)
    g = [("2026-11-13", "2026-10-05", [("판매자서비스이용료", 55_000)], 0), ("2026-12-01", "2026-10-31", [], 0, "30"),
         ("2026-12-04", "2026-11-02", [(ad, 463_817)])]
    st = _ad_month("2026-10", {"2026-10": 111, "2026-11": 463_817}, g, charged=111 / 1.1, plan=("2026-12-04",))
    assert st.chk[0]["차이"] == 0 and st.chk[0]["값"][2] == 111 and not st.unpaid, (st.chk, st.j)
    print("test_t201_ad_unpaid OK")


def test_t198_ad_wait_two_channels() -> None:
    """T-198 ②-b: 지급일 미정 = max(0, 두 판매 방식 청구 합 − 뺀 합) — 윙에서 덜 빠진 몫을 쿠팡이 로켓그로스 줄에서 더 뺐으면 또 더하지 않음.
    기대값 = output48 tellace83 2026-10 원문 꼴(청구 합 4,296,030 = 뺀 합 · 로켓그로스 달 표시 3,820,911 > 청구 3,757,074 · 고치기 전 윙 미정을 또 더해 검산 실패)."""
    ad = "상품/브랜드광고비"
    st = _ad_month("2026-10", {"2026-10": 538_956}, [("2026-11-06", "2026-10-26", [(ad, 475_119)])],
                   [("2026-11-06", "2026-10-01", "2026-10-31", "70", 3_820_911)], charged=4_296_030 / 1.1, rg_bills={"2026-10": 3_757_074})
    assert st.chk[0]["차이"] == 0 and st.chk[0]["값"][1:] == [4_296_030, 0], st.chk
    assert [j for j in st.j if "두 방식 합 기준 지급일 미정" in j and "63,837" in j], st.j
    # 한 방식만 덜 빠지고 다른 방식은 청구 그대로 = 지금처럼 그 몫이 지급일 미정(합 기준과 같음)
    st = _ad_month("2026-10", {"2026-10": 538_956}, [("2026-11-06", "2026-10-26", [(ad, 475_119)])],
                   [("2026-11-06", "2026-10-01", "2026-10-31", "70", 3_757_074)], charged=4_296_030 / 1.1, rg_bills={"2026-10": 3_757_074})
    assert st.chk[0]["차이"] == 0 and st.chk[0]["값"][1:] == [4_232_193, 63_837] and not [j for j in st.j if "두 방식 합" in j], (st.chk, st.j)


def test_t201_ad_check_order() -> None:
    """T-201 ③ 광고 검산식(금액 그대로): k2min1201 2026-07 — 2026-08 표시 줄 1,184 = 6월 남은 153 + 7월 남은 1,031(원 단위) = 앞 달 몫
    (고치기 전 = 8월 자기 청구 554 를 먼저 채워 7월 553.7 모자람 → 검산 실패) · tellace83 2026-10 — 두 방식 합이 이미 다 빠졌으면 11월 윙 넘침
    11,462 를 10월로 또 안 옮김(고치기 전 뺀 합 4,307,492 > 청구 4,296,030 → −11,461.8 실패)."""
    rb = {"2026-06": 153, "2026-07": 1_031, "2026-08": 554}
    st = _ad_month("2026-07", dict.fromkeys(rb, 0), [], [("2026-09-14", "2026-08-03", "2026-08-09", "70", 1_184)], charged=1_031 / 1.1, rg_bills=rb)
    assert st.chk[0]["차이"] == 0 and st.chk[0]["값"][1:] == [1_031, 0], (st.chk, st.j)
    ad = "상품/브랜드광고비"
    st = _ad_month("2026-10", {"2026-10": 538_956, "2026-11": 177_083},
                   [("2026-11-06", "2026-10-26", [(ad, 475_119)]), ("2026-11-27", "2026-11-02", [(ad, 188_545)])],
                   [("2026-11-06", "2026-10-01", "2026-10-31", "70", 3_820_911)], charged=4_296_030 / 1.1, rg_bills={"2026-10": 3_757_074, "2026-11": 0})
    assert st.chk[0]["차이"] == 0 and st.chk[0]["값"][1:] == [4_296_030, 0], (st.chk, st.j)
    assert not [k for k, _a in st.loc["ad"] if k[1] == "2026-11-02"], st.loc                  # 11월 줄은 10월 위치에 안 들어감
    print("test_t201_ad_check_order OK")
