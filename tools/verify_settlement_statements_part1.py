"""위탁정산서 계산 규칙 검증 — test_managed_alloc ~ test_t189_ledger_scope (12개).

verify_settlement_statements_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_settlement_statements_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_statements_common import MV, _inv, row  # noqa: E402

import json
import tempfile
from datetime import date
from pathlib import Path

from coupang_analytics import settlement_additional_pay as AP  # noqa: E402
from coupang_analytics import settlement_ledger as SL  # noqa: E402
from coupang_analytics import settlement_managed_alloc as MA  # noqa: E402


def ismv(v):
    return v in MV


def test_managed_alloc() -> None:
    # 배송비: 같은 주문 상품 → 그 상품 · 상품 없음 → 반품 상품(실측 16102026647963 = J0058) · 반품 자료 없음 = 확인 필요
    order_pids = {"1": {"P1"}, "2": {"P2"}, "3": {"P1", "P2"}}
    ret = {"16102026647963": [{"items": [{"vendorItemId": 95425233537}]}], "9": []}
    s = MA.ship_split([("1", 3000, 2910), ("2", 3000, 2910), ("3", 3000, 2910), ("16102026647963", 6000, 5820),
                       ("8", 7000, 6790), ("9", 6000, 5820)], order_pids, {"P1"}, ret, ismv)
    assert s["관리"] == [3000 + 1500 + 6000, 2910 + 1455 + 5820] and s["확인 필요"] == [13000, 12610], s
    assert s["근거"] == {"같은 주문 상품": 3, "반품 조회 상품": 1, "반품 자료 없음": 1, "반품 기록 없음": 1}
    # 판매자서비스이용료(D-161) — 소유자 확정 예시: 구매확정 달 기준·끝난 달만·일반/가전 따로·구분 모름 = 일반
    c = MA.svc_charges({"2026-08": (1000000, 0, 0), "2026-09": (999999, 0, 0), "2026-10": (900000, 4000000, 0),
                        "2026-11": (5000000, 0, 0), "2026-07": (0, 5000000, 0), "2026-06": (900000, 0, 200000)}, "2026-10")
    assert c == {"2026-06": 55000, "2026-07": 55000, "2026-08": 55000}, c
    assert MA.svc_charges({"2026-01": (0, 2670900, 0)}, "2026-02") == {}   # 실측 hk66597582 가전 267만 = 공제 없음
    # 부과 순서로 채움 · 판매 없는 달에 부과돼도 그 구매확정 달 판매로 나눔 · 안 빠진 잔액 = 예정금 차감
    sales = {"2026-08": (400000, 2000000), "2026-09": (1100000, 1100000)}
    c = {"2026-08": 55000, "2026-09": 55000}
    r = MA.svc_settle(c, 55000, sales)
    assert (round(r["공제 관리"]), r["잔액 전체"], round(r["잔액 관리"]), r["규칙 밖"]) == (11000, 55000, 55000, 0), r
    r = MA.svc_settle(c, 165000, sales)                                 # 부과보다 더 빠짐 = 규칙 밖(호출부가 줄 비율로 나눔)
    assert (round(r["공제 관리"]), r["잔액 전체"], r["규칙 밖"]) == (66000, 0, 55000), r
    # 상품 자료 없는 공제(D-162): 공제를 받은 줄의 판매 기간 관리 정산금 비율 · 관리 시작 전 줄 제외
    ln = [("윙", "2026-05", {"물류": 100}), ("윙", "2026-06", {"물류": 30}), ("로켓그로스", "2026-07", {"물류": 70, "광고": 10})]
    rt = {("윙", "2026-06"): .5, ("로켓그로스", "2026-07"): .2}
    assert abs(MA.line_share(ln, "물류", "2026-06", lambda ch, ym: rt[ch, ym]) - .29) < 1e-9
    assert MA.line_share(ln, "없음", "2026-06", lambda ch, ym: rt[ch, ym]) == 0
    # 광고(D-119): 날짜×캠페인 청구가능 × 그날 보고서 옵션 광고비 비율 — 벅스 7월 실측(정산내역·보고서 일별 옵션 광고비)
    bill = {20260712: 30000, 20260713: 30000, 20260714: 50000, 20260715: 50000, 20260716: 46128, 20260717: 51321,
            20260718: 50327, 20260719: 51390, 20260720: 19022}
    pa = {20260712: (4809, 15026, 10317), 20260713: (1810, 19346, 8924), 20260714: (4149, 38439, 7942),
          20260715: (5342, 33005, 11662), 20260716: (1161, 33342, 11629), 20260717: (1439, 31422, 18466),
          20260718: (3386, 42410, 4540), 20260719: (3471, 47158, 767), 20260720: (893, 17811, 320)}
    opts = (95501565002, 95501572184, 95501576583)
    rows = [(d, 105108858.0, float(o), c) for d, cs in pa.items() for o, c in zip(opts, cs)]
    bills = {(d, "105108858"): b for d, b in bill.items()}
    m, t, note = MA.ad_share(rows, {**bills, (20260721, "1"): 100}, ismv) or (0, 0, "")   # 관리 = 565002·572184
    assert t == 378188 + 100 and round(m) == 378188 - 74402 and "20260721" in note, (m, t, note)   # 576583 몫 74,402(날짜별)
    assert MA.ad_share(rows, {}, ismv) is None                          # 청구 자료 없음 = 호출부가 확인 필요로
    # 캠페인 없는 조정(광고 프로모션 할인 등, campaignId 없음) = 그 달 캠페인 청구 관리 비율로 나눔(2026-11-02 output(29) 실측)
    r2 = [(20260601, 1.0, 95501572184.0, 100), (20260602, 2.0, 1.0, 100)]
    m, t, _ = MA.ad_share(r2, {(20260601, "1"): 100, (20260602, "2"): 100, (20260630, ""): -20}, ismv)
    assert (round(m, 6), t) == (90, 180), (m, t)
    m, t, note = MA.ad_share(r2, {(20260701, ""): -5}, ismv)            # 그 달 캠페인 청구 없음 = 메모(관리 몫 0)
    assert (m, t) == (0, -5) and "20260701" in note, (m, t, note)
    # 보고서를 아직 못 받은 달(파일 없음) = 관리 몫 0 이 아니라 비율 계산에서 뺌(2026-11-02 output(29): 6~7월 보고서 미수집)
    m, t, note = MA.ad_share(r2, {(20260601, "1"): 100, (20260602, "2"): 100, (20260705, "1"): 999, (20260731, ""): -9},
                             ismv, have={"202606"})
    assert (round(m, 6), t) == (100, 200) and "202607" in note, (m, t, note)
    assert MA.ad_share(r2, {(20260705, "1"): 999}, ismv, have={"202606"})[1] == 0       # 전부 미수집 = 호출부가 확인 필요로
    # 관리 몫(D-146): 상품별 자료 금액 그대로 · 자료 없는 공제 = 금액 없이(비율로 나누지 않고 '확인 필요'로 돌려줌) · 자료가 공제보다 많으면 공제액까지만
    assert MA.scoped(2139539, 3048006, 3040613) == (2139539, 7393)      # 벅스 물류비 — 자료 없는 7,393 은 관리 몫에 넣지 않음
    assert MA.scoped(0, 1000, 0) == (0, 1000)                           # 자료 없음 = 관리 몫 없음·전부 확인 필요
    assert MA.scoped(70, 50, 100) == (35, 0)                            # 리포트 100 중 공제된 50 까지만
    assert MA.scoped(70, 0, 100) == (0, 0)
    assert MA.scoped(-20, -120, -100) == (-20, -20)                     # 보상(빼는 돈이 음수)도 같은 규칙
    # 관리 시작 뒤 공제(D-154) = 판매 기간 시작 달 기준 — 시작 전 판매분은 시작 뒤에 지급돼도 뺌(벅스 2026-06 시작 · 5월 판매 6월 지급)
    lines = [("2026-05", {"물류": 100}), ("2026-06", {"물류": 30, "광고": 5}), ("2026-07", {"물류": 20})]
    assert MA.due_since(lines, "물류", "2026-06") == 50
    assert MA.due_since(lines, "광고", "2026-07") == 0
    # 밀크런: 밀크런번호(11322007)마다 적치 수량 비율 · 취소 입고 제외 · 입고 없는 밀크런 메모
    ib = [{"milkrunSeq": "11322007", "skus": [{"vendorItemId": 95501572184, "stowedQty": 124},
                                             {"vendorItemId": 1, "stowedQty": 0, "requestedQty": 124}]},
          {"milkrunSeq": "11322007", "cancelled": True, "skus": [{"vendorItemId": 1, "stowedQty": 999}]}]
    m, t, note = MA.milk_share([("11322007", 31350), ("777", 1000)], ib, ismv) or (0, 0, "")
    assert (m, t) == (31350 / 2, 32350) and "777" in note
    assert MA.milk_share([], ib, ismv) is None
    # 환급: 주문 → 상품 / 추가지급: 옵션 → 관리
    assert MA.order_share([("1", 100), ("3", 10), ("x", 5)], order_pids, {"P1"})[:2] == (105, 115)
    assert MA.vid_share([(95425233537, 3000), (5, 1000)], ismv)[:2] == (3000, 4000)
    # 판매 0인 달(관리 시작 달 ~ 관리 첫 판매 전) — 상품 자료 없는 공제는 첫 판매 달부터의 나눌 금액·평균으로만(그 달 관리 비율 0 = 몫 0)
    # 첫 판매 뒤: 공제 200 · 상품 자료 150(관리 60) · 비율 0.5 → 60 + 50 × 0.5 = 85 — 판매 0인 달 공제가 얼마든 같은 값
    assert MA.gap_free(60, 60, 150, 200, 0.5) == (85, 50)
    assert MA.gap_free(70, 60, 150, 200, 0.5) == (95, 50)          # 판매 0인 달 상품별 관리 금액 10 = 그대로 더함
    assert MA.gap_free(60, 60, 300, 200, 0.5) == (40, 0)           # 자료 > 공제 = 공제액까지만(scoped 그대로)
    print("test_managed_alloc OK")


# ── test_settlement_ledger.py — settlement_ledger 시험 — 기준일 스냅샷 로켓그로스 달 경계 겹침(12-01 줄 2벌·2026-10-26 실측) · 70:30 검산 · D-085 유지. ──
def rg(pay, s, e, ratio, payable, fin):
    return {"정산일": pay, "기간 시작": s, "기간 끝": e, "지급비율": ratio, "최종지급액": fin, "totalPayableAmount": payable}


def test_settlement_ledger() -> None:
    # 실측 니코에이블 모양: 10월·11월·12월 조회 이어 붙임 — 11월 조회 끝 경계에 12-01 줄이 한 벌 더
    oct_ = [rg("2026-10-01", "2026-08-03", "2026-08-09", 30, 246501, 229156)]
    nov = [rg("2026-11-06", "2026-10-05", "2026-10-11", 70, 646163, 71958),
           rg("2026-12-01", "2026-10-05", "2026-10-11", 30, 276920, 186587),
           rg("2026-11-20", "2026-10-19", "2026-10-25", 70, 155656, 53554),
           rg("2026-12-01", "2026-10-19", "2026-10-25", 30, 66692, 66692)]
    dec = [rg("2026-12-01", "2026-10-05", "2026-10-11", 30, 276920, 186587),
           rg("2026-12-01", "2026-10-19", "2026-10-25", 30, 90131, 90131)]        # 두 조회 사이 금액 바뀜(ljung0622)
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        (base / "쿠팡지급내역").mkdir()
        snaps = {"x1": {"로켓그로스": oct_ + nov + dec, "윙": [], "수집 끝": "2026-10-19T13:15:28"}}
        L = SL.Ledger(base, None, snaps, date(2026, 10, 19)).account("가-x1", {}, [], {}, {})
        assert round(L["buckets"]["최종 예정"]) == 71958 + 186587 + 53554 + 90131, L["buckets"]      # 12-01 줄 1벌만
        assert not L["e1_bad"], L["e1_bad"]
        # 70:30 검산 — 끝난 주 30% 줄이 2벌(2배)이면 E1 다름 · 진행 중 주(10-19~25)는 검산 안 함
        r30 = rg("2026-11-27", "2026-10-05", "2026-10-11", 30, 276920, 186587)        # 1일 아님 = 겹침 거르기 밖
        dup = SL.Ledger(base, None, {"x1": {"로켓그로스": [nov[0], r30, r30], "윙": []}}, date(2026, 10, 19))
        L = dup.account("가-x1", {}, [], {}, {})
        assert [x[1] for x in L["e1_bad"]] == ["2026-10-05~2026-10-11 30% 줄 ↔ 70% 줄×3/7"], L["e1_bad"]
        ok7 = SL.Ledger(base, None, {"x1": {"로켓그로스": nov[:2], "윙": []}}, date(2026, 10, 19)).account("가-x1", {}, [], {}, {})
        assert not ok7["e1_bad"], ok7["e1_bad"]                                              # 276,920 vs 276,927(차 7원) = 일치
    out = SL.rg_window_overlap(oct_ + nov + dec)
    assert len(out) == 5, len(out)
    assert sorted(r["최종지급액"] for r in out if r["정산일"] == "2026-12-01") == [90131, 186587], out   # 뒤(12월 조회) 1벌
    one = [rg("2026-12-01", "2026-10-05", "2026-10-11", 30, 1, 1)] * 3                # 홀수 벌 = 한 조회 안 여러 줄 → 그대로
    assert len(SL.rg_window_overlap(oct_ + one)) == 4
    first = [rg("2026-10-01", "2026-08-03", "2026-08-09", 30, 1, 1)] * 2              # 첫 달 1일 = 앞 조회 없음 → 그대로
    assert len(SL.rg_window_overlap(first)) == 2

    print("settlement_ledger 시험 통과")


def wg(pay, s, e, ratio, paid, ded, pending=0, target=None):
    return {"정산일": pay, "기간 시작": s, "기간 끝": e, "지급비율": ratio, "paidAmount": paid, "pendingAmount": pending,
            "totalDeductionAmount": ded, "targetAmount": paid / (ratio / 100) if target is None else target,
            "최종지급액": paid + pending - ded, "지급상태": "DONE"}


def test_d329_sale_2025_excluded() -> None:
    """D-328·D-329: 판매 기간(윙 구매확정일 · 로켓그로스 매출인식일)이 전부 2025년인 정산 줄 = 판매·공제·최종 통째 제외(정산일이 2026 이어도) ·
    2026 판매 줄 = 원문 공제 그대로. 줄 모양 = 실측(1단계 s4_①_줄.csv · hk66597582 윙 70% · oopean 보류 해제 2026-02-13 · RG 12월 말 주)."""
    w25 = wg("2026-01-06", "2025-12-08", "2025-12-14", 70, 2_099_065, 10_000)                       # 2026 지급 · 2025 판매
    w25old = wg("2025-12-22", "2025-12-01", "2025-12-07", 70, 500_000, 0)                          # 2025 지급 · 2025 판매
    rel25 = wg("2026-02-13", "2025-11-09", "2025-11-09", 100, 0, 0, pending=68_926, target=0)      # 보류 해제(2025 판매)
    w26 = wg("2026-01-13", "2026-01-05", "2026-01-11", 70, 700_000, 50_000)                        # 2026 판매 = 공제 그대로
    w25h = {**wg("2026-01-19", "2025-12-22", "2025-12-28", 70, 41_314, 0), "지급상태": "PENDING"}    # 보류(oopean 실측 모양)
    w26h = {**wg("2026-01-23", "2026-01-12", "2026-01-18", 70, 46_750, 0), "지급상태": "PENDING"}
    holds = [{"revenueRecognitionDateFrom": s, "revenueRecognitionDateTo": e, "paymentDate": p, "paymentStatus": "P",
              "finalPaymentAmount": f, "pendingReason": "시험"}
             for s, e, p, f in (("2025-12-22", "2025-12-28", "2026-01-19", 41_314), ("2026-01-12", "2026-01-18", "2026-01-23", 46_750))]
    rg25 = {**rg("2026-01-09", "2025-12-22", "2025-12-28", 70, 1_000_000, 600_000), "totalAdditionalDeductionAmount": 400_000}
    rg25old = {**rg("2025-12-12", "2025-11-03", "2025-11-09", 70, 300_000, 300_000)}
    rg26 = {**rg("2026-01-16", "2026-01-01", "2026-01-04", 70, 800_000, 700_000), "totalAdditionalDeductionAmount": 100_000}
    per = {("가-x1", "202512"): {"w_settle": 3_000_000}, ("가-x1", "202601"): {"w_settle": 1_000_000}}
    rgf = {("2025-11-03", "2025-11-09"): 300_000 / 0.7}                     # 2025 주 정산 파일(지금 keep 이 이 주 줄을 넣음)
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        (base / "쿠팡지급내역").mkdir()
        snaps = {"x1": {"윙": [w25, w25old, rel25, w26, w25h, w26h], "로켓그로스": [rg25, rg25old, rg26],
                        "pending": {"pendingReports": holds}}}
        L = SL.Ledger(base, None, snaps, date(2026, 3, 1)).account("가-x1", per, [], rgf, {})
    got = sorted((r[1], r[2], r[3]) for r in L["rows"])
    assert got == [("로켓그로스", "2026-01-16", "2026-01-01"), ("윙", "2026-01-13", "2026-01-05"),
                   ("윙", "2026-01-23", "2026-01-12")], got
    b = L["buckets"]
    assert round(b["최종 지급 완료"]) == 650_000 + 700_000 and round(b["공제"]) == 50_000 + 100_000, b    # 2026 줄 공제 원문 그대로
    assert not any(m < "2026" for _ch, m in L["gen"]) and round(b["줄 생성 전"]) == 1_000_000 - 746_750, L["gen"]   # 2025 달 없음
    assert not [x for x in L["e1"] if x[1] < "2026"], L["e1"]                                            # 2025 주·달 검산 없음
    assert L["e3"] == (46_750, 46_750) and L["ok"], (L["e3"], L["e1_bad"], L["e2_bad"])                 # 2025 판매 보류 = E3 밖
    print("test_d329_sale_2025_excluded OK")


def test_t196_subject_line_not_hold() -> None:
    """T-196: 지급일 당일 수집한 윙 줄은 쿠팡 지급상태 'SUBJECT'(지급 대상 · 처리 전) — 보류(PENDING)가 아니라 예정으로 셈.
    실측 output48(11-27 수집) 9줄 = 정산일 2026-11-27 · output49(11-29) 같은 줄 = DONE·같은 금액 · 보류목록에 없음.
    고치기 전 = '보류'로 세어 E3 보류 줄 179,337 vs 보류목록 0(91white 모양)."""
    sub = {**wg("2026-11-27", "2026-11-02", "2026-11-08", 70, 179_448, 111), "지급상태": "SUBJECT"}
    held = {**wg("2026-06-01", "2026-05-04", "2026-05-10", 70, 769_699, 0), "지급상태": "PENDING"}     # rladygks0221 모양
    holds = [{"revenueRecognitionDateFrom": "2026-05-04", "revenueRecognitionDateTo": "2026-05-10", "paymentDate": "2026-06-01",
              "paymentStatus": "P", "finalPaymentAmount": 769_699, "pendingReason": "AML"}]
    per = {("가-x1", "202605"): {"w_settle": 769_699 / 0.7}, ("가-x1", "202611"): {"w_settle": 179_448 / 0.7}}
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        (base / "쿠팡지급내역").mkdir()
        snaps = {"x1": {"윙": [sub, held], "로켓그로스": [], "pending": {"pendingReports": holds}}}
        L = SL.Ledger(base, None, snaps, date(2026, 11, 27)).account("가-x1", per, [], {}, {})
    st = {r[2]: r[6] for r in L["rows"]}
    assert st == {"2026-11-27": "예정", "2026-06-01": "보류"}, st
    assert L["e3"] == (769_699, 769_699), L["e3"]
    b = L["buckets"]
    assert round(b["최종 예정"]) == 179_337 and round(b["최종 보류"]) == 769_699, b
    print("test_t196_subject_line_not_hold OK")


def test_t196_month_start_gap_day_sales() -> None:
    """T-196: 정산 파일 끝(10-31) ~ 예정 줄 시작(11-02) 사이 빈 하루 11-01(쿠팡이 달 끝에서 주를 자름) — 판매분석 주별 W:10-26 은
    10-26~11-01 전체라 10-31 까지의 판매가 섞임 → 그 주 합으로 '판매 있음' 오탐(output48 nicoable·mrc098·swmall255·rladygks0221).
    11-01 판매 = 그 달 누계 M(11-01~26) − 뒤 주 W(11-02~26) 합(옵션마다) · 0 이면 표시 안 함 · 있으면(gyi0101 582,860) 확인 필요."""
    from coupang_analytics import settlement_statement_source as SRC

    def w(rng, amt, qty):
        return {"조회기간": rng, "옵션": {"9": {"구분": "로켓그로스", "판매금액": amt, "판매수량": qty},
                                         "8": {"구분": "판매자배송", "판매금액": 777, "판매수량": 1}}}
    weeks = {"W:2026-10-26": w(["2026-10-26", "2026-11-01"], 965_760, 30), "W:2026-11-02": w(["2026-11-02", "2026-11-08"], 1_000, 1),
             "W:2026-11-09": w(["2026-11-09", "2026-11-15"], 2_000, 2), "W:2026-11-16": w(["2026-11-16", "2026-11-22"], 3_000, 3),
             "W:2026-11-23": w(["2026-11-23", "2026-11-26"], 4_000, 4)}
    cases: tuple = (("11-01 판매 0", 10_000, 10, []), ("11-01 판매 있음", 592_860, 45, ["판매분석에 판매 있음"]),
             ("달 누계 없음", None, None, ["판매분석에 판매 있음"]))      # 달 누계 없으면 지금처럼 주 합(보수적)
    for name, m_amt, m_qty, want in cases:
        with tempfile.TemporaryDirectory() as d:
            base = Path(d) / "정산"
            (Path(d) / "판매분석_기간").mkdir(parents=True)
            data = dict(weeks)
            if m_amt is not None:
                data["M:2026-11"] = w(["2026-11-01", "2026-11-26"], m_amt, m_qty)
            (Path(d) / "판매분석_기간" / "x1.json").write_text(json.dumps(data), encoding="utf-8")
            got = SRC._rg_gap(base, None, "x1", ["2026-10-31"], "2026-11-02")
        assert [w_ for g in got for w_ in want if w_ in g[5]] == want and len(got) == len(want), (name, got)
    print("test_t196_month_start_gap_day_sales OK")


def test_d328_product_rows_2025_excluded() -> None:
    """D-328(판매 시점 2025 = 정산일이 2026 이어도 위탁정산서 금액에 넣지 않음 · 판매 시점 = 윙 구매확정일 · RG 매출인식일 달):
    장부 줄(T-117)만이 아니라 정산집계 '상품별 월별'·윙 미정산 달·정산 파일 판매 줄·배송비 줄의 2025 판매 달도 계정 합계·관리 몫에서 뺀다.
    실측 근거: 11-15 정산집계(정산집계_재생성_R193) '상품별 월별' 2025-11·12 판매 1,159,473,158 · 정산 852,971,283 가 남아 있었음."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_files as SF
    from coupang_analytics import settlement_statement_account as SA
    from coupang_analytics import settlement_statement_source as SRC
    h = ["계정", "월(매출인식)", "등록상품ID", "상품명", "윙 판매액", "로켓그로스 매출금액", "판매수수료(VAT포함)", "판매자할인쿠폰",
         "쿠팡 정산금액 합계(부가비용 차감 전)", "로켓그로스 물류비(VAT포함)", "재고 손실 보상", "물류비·보상 반영 후(광고비 등 계정 차감 전)",
         "윙 정산금액", "로켓그로스 정산대상액", "윙 수량", "로켓그로스 수량"]
    acct = "가-사업자-x1"
    rows = [[acct, "2025-12", "P1", "상품", 100_000, 0, 10_000, 0, 90_000, 0, 0, 90_000, 90_000, 0, 1, 0],
            [acct, "2026-01", "P1", "상품", 50_000, 0, 5_000, 0, 45_000, 0, 0, 45_000, 45_000, 0, 1, 0]]
    tot, per = SRC.confirmed({"상품별 월별": (h, rows)})
    assert (tot[acct]["sales"], tot[acct]["settle"]) == (50_000, 45_000), tot[acct]          # 계정 합계 = 2026 판매만
    assert (acct, "202512") not in per and per[(acct, "202601")]["w_settle"] == 45_000, dict(per)
    pur = {m: {"purchaseReports": [{"revenueAmount": s, "apAmount": ap}]} for m, s, ap in (("202512", 100_000, 90_000),
                                                                                             ("202601", 60_000, 54_000))}
    un = SRC._wing_unsettled(acct, pur, per, {}, "시험", "2026-02-10")
    assert [x[1] for x in un] == ["2026-01"] and un[0][3] == 54_000 - 45_000, un           # 2025 달 = 미정산(정산 예정) 밖
    ctx = SimpleNamespace(st={"data": {"상품별 월별": (h, rows)}}, unjudged={"x1": set()}, svc_judge={}, base=Path(tempfile.gettempdir()))
    a = SA.AccountBase(ctx, acct)
    a.prows = rows                                                # 계약일 없음 = 상품별 월별 그대로(D-471 _contract_cut)
    a.mpids, a.opt2pid, a.files = {"P1"}, {}, []
    a._products()
    assert (a.tm["sales"], a.tm["settle"]) == (50_000, 45_000), a.tm                        # 관리 몫 = 2026 판매만
    assert not [k for k in a.mset if k[1] < "2026"] and not [k for k in a.msales if k[1] < "2026"], (dict(a.mset), dict(a.msales))
    assert a.prod[("P1", True)][2:4] == [50_000, 45_000], a.prod
    assert a.raw_s["2025-12"] == 100_000, a.raw_s            # 관리 시작 달 = 관리 상품 첫 판매(판매 이력이라 2025 도 그대로 봄)

    def srow(order, pid, day, sales, settle):
        return SF.SettleRow("윙", acct, day, day, order, pid, "o1" if pid else "", "상품", "", 1 if pid else 0, sales, 0, 0, settle, day, "판매")
    f = SF.SettleFile("윙", acct, date(2025, 12, 1), date(2026, 1, 31), kind="주정산",
                      rows=[srow("A", "P1", date(2025, 12, 5), 100_000, 90_000), srow("A", "", date(2025, 12, 5), 3_000, 2_910),
                            srow("B", "P1", date(2026, 1, 5), 50_000, 45_000), srow("B", "", date(2026, 1, 5), 3_000, 2_910)])
    a.files = [f]
    a._ships()
    assert [round(x) for x in a.ship["관리"]] == [3_000, 2_910] and not round(a.ship["제외"][0]), a.ship   # 2025 배송비 = 관리·제외 모두 밖
    a._gross_and_ship()
    assert (a.gross, a.refund) == (50_000, 0), (a.gross, a.refund)                          # 판매액 = 2026 판매 줄만
    print("test_d328_product_rows_2025_excluded OK")


def test_d391_unknown_ship_same_month_wing_ratio() -> None:
    """D-391 ④(소유자 11-23 "로그인 비번 오류로 안됨, 다른 계정에서 도출된 산출식을 적용할것.") — 같은 주문 상품·반품 조회로도 상품을 못 찾은
    윙 배송비 줄 = 그 줄 달(구매확정 달)의 '같은 달 윙 상품 정산금 관리 비율'(ⓒ)로 나눔. 산식 근거 = 다른 계정 반품 조회 169줄을 정답으로 한
    백테스트 오차 합 최소(ⓒ 61,554 < 계정 관리 비율 ⓐ 174,442 < 확인 필요 ⓑ 208,872 · `output\\_검증_261117_정산끝난달\\결과_1_배송비.md` 3·6절 ·
    D-269 근거). 그 달 윙 상품 정산금이 없으면 관리 몫 0(백테스트와 같음). 기대값 = 손 계산(코드에서 뽑지 않음)."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_files as SF
    from coupang_analytics import settlement_statement_account as SA
    h = ["계정", "월(매출인식)", "등록상품ID", "상품명", "윙 판매액", "로켓그로스 매출금액", "판매수수료(VAT포함)", "판매자할인쿠폰",
         "쿠팡 정산금액 합계(부가비용 차감 전)", "로켓그로스 물류비(VAT포함)", "재고 손실 보상", "물류비·보상 반영 후(광고비 등 계정 차감 전)",
         "윙 정산금액", "로켓그로스 정산대상액", "윙 수량", "로켓그로스 수량"]
    acct = "가-사업자-x2"
    rows = [[acct, "2026-02", "P1", "관리", 33_000, 0, 3_000, 0, 30_000, 0, 0, 30_000, 30_000, 0, 1, 0],
            [acct, "2026-02", "P2", "비관리", 77_000, 0, 7_000, 0, 70_000, 0, 0, 70_000, 70_000, 0, 1, 0],
            [acct, "2026-03", "P1", "관리", 0, 110_000, 10_000, 0, 100_000, 0, 0, 100_000, 0, 100_000, 0, 1],   # 로켓그로스만 = 윙 비율엔 안 듦
            [acct, "2026-03", "P2", "비관리", 55_000, 0, 5_000, 0, 50_000, 0, 0, 50_000, 50_000, 0, 1, 0]]
    ctx = SimpleNamespace(st={"data": {"상품별 월별": (h, rows)}}, unjudged={"x2": set()}, svc_judge={}, base=Path(tempfile.mkdtemp()))
    a = SA.AccountBase(ctx, acct)
    a.prows = rows                                                # 계약일 없음 = 상품별 월별 그대로(D-471 _contract_cut)
    a.mpids, a.opt2pid = {"P1"}, {}

    def srow(order, pid, day, sales, settle):
        return SF.SettleRow("윙", acct, day, day, order, pid, "o1" if pid else "", "상품", "", 1 if pid else 0, sales, 0, 0, settle, day, "판매")
    a.files = [SF.SettleFile("윙", acct, date(2026, 2, 1), date(2026, 4, 30), kind="주정산",
                             rows=[srow("X", "", date(2026, 2, 10), 6_000, 5_802),       # 상품 줄·반품 자료 없음(검증자료 파일 없음)
                                   srow("Y", "", date(2026, 3, 10), 6_000, 5_802),
                                   srow("Z", "", date(2026, 4, 10), 6_000, 5_802)])]    # 그 달 윙 상품 정산 없음
    a._ships()
    assert a.ship["확인 필요"] == [18_000, 17_406] and a.ship["근거"]["반품 자료 없음"] == 3, a.ship
    a._products()
    a._gross_and_ship()
    # ⓒ 2026-02 = 30,000 / (30,000+70,000) = 0.3 · 2026-03 = 0 / 50,000 = 0 · 2026-04 = 윙 상품 정산 없음 → 0
    # (현행 ⓐ 계정 비율 = 130,000 / 250,000 = 0.52 → 17,406 × 0.52 = 9,051 — 이 값이면 실패)
    assert [round(x, 1) for x in a.ship_u] == [1_800.0, 1_740.6], a.ship_u
    assert round(a.tm["settle"], 1) == 130_000 + 1_740.6 and round(a.tx["settle"], 1) == 120_000 + 17_406 - 1_740.6, (a.tm, a.tx)
    assert round(a.tm["sales"]) == 33_000 + 110_000 + 1_800 and round(a.tx["sales"]) == 77_000 + 55_000 + 18_000 - 1_800, (a.tm, a.tx)
    print("test_d391_unknown_ship_same_month_wing_ratio OK")


# ── test_additional_pay.py — additional_pay 시험 — D-116 ③①: 없으면 '없음', 있으면 지급금액 + '확인 필요(첫 실제 자료로 칸 확정)'. ──
EMPTY = {"reports": [], "page": 1, "pageSize": 100, "totalPages": 0}      # 실측 응답(전 계정 0건)


def test_additional_pay() -> None:
    s = AP.summarize({"202609": EMPTY, "202610": EMPTY})
    assert (s["상태"], s["지급금액"], s["메모"]) == ("없음", 0, "추가지급 없음"), s
    s = AP.summarize({"202610": {**EMPTY, "reports": [row("PAID", 3000), row("REJECTED", 5000, order=2),
                                                      row("PAID", 1500, "DELIVERY_FEE", 3)], "totalPages": 1}})
    assert s["상태"] == "있음" and s["지급금액"] == 4500 and len(s["줄"]) == 3, s
    assert s["줄"][0]["주문번호"] == 1 and s["줄"][2]["지급항목"] == "DELIVERY_FEE"
    s = AP.summarize({"202610": {**EMPTY, "reports": [row("PAID", 10)], "totalPages": 2}, "202609": None})
    assert "202610 2쪽 중 1쪽만 수집" in s["메모"] and "202609 조회 실패" in s["메모"], s
    s = AP.summarize({"202609": None})
    assert s["상태"] == "자료 없음" and "조회 실패" in s["메모"], s
    assert AP.summarize(None)["상태"] == "자료 없음"
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        (base / "검증자료").mkdir()
        (base / "검증자료" / "x-a1.json").write_text(json.dumps({"additional": {"202609": EMPTY}}), encoding="utf-8")
        m = AP.months_of(base, "x-a1", {"additional": {"202610": {**EMPTY, "reports": [row("PAID", 7)]}}})
        assert m is not None and set(m) == {"202609", "202610"} and AP.summarize(m)["지급금액"] == 7
        assert AP.months_of(base, "x-none", None) is None
    print("test_additional_pay OK")


# ── T-25 이관으로 생긴 입구(설계: docs/plans/T25-step1-statements-migration-2026-11-12.md 3절) ──
def test_migration_inputs() -> None:
    from types import SimpleNamespace

    from coupang_analytics import settlement_statement_account as AC
    from coupang_analytics import settlement_statement_context as CTX
    with tempfile.TemporaryDirectory() as d:
        inp = Path(d)
        assert CTX.missing_inputs(inp) == list(CTX.REQUIRED)                 # 손 입력 6종 없으면 전부 이름으로 알림
        for n in CTX.REQUIRED:
            (inp / n).write_text("", encoding="utf-8")
        assert CTX.missing_inputs(inp) == []                                 # 계약 기간 보강(선택)은 없어도 됨
        snap = inp / "정산전용상품.json"                                      # 원장 '정산전용상품' 사본 = A 계정ID · C 등록상품ID · E 구분
        snap.write_text(json.dumps([["계정ID", "", "등록상품ID", "", "구분"], ["a1", "x", " 111 ", "", "관리"], ["a1", "", "222"],
                                    ["", "", "333", "", "관리"]]), encoding="utf-8")
        rows = CTX.settle_only_sheet(snap)
        assert dict(rows) == {"a1": {"111": "관리", "222": ""}}, rows
        try:                                                                 # D-478 시트 못 읽음 = 멈춤(빈 값으로 계속 안 함 · 사본 안 만듦)
            CTX.save_settle_only(inp / "사본.json", lambda: (_ for _ in ()).throw(PermissionError("합성 권한 없음")))
            raise AssertionError("시트 못 읽었는데 계속함")
        except CTX.SettleOnlyError as exc:
            assert "정산전용상품 시트 못 읽음" in str(exc) and "합성 권한 없음" in str(exc) and not (inp / "사본.json").exists(), exc
    from coupang_analytics import settlement_statement_scope as SCOPE
    so = {"a1": {"111": "관리", "222": ""}}
    ctx = SimpleNamespace(current={"m1"}, ledger={"m1": {"5", "6"}}, listings={"m1": {"노출명"}}, settle_only=so,
                          ranked={"a1": SCOPE.ranked(so["a1"], {})}, src_vids={})
    assert AC.scope(ctx, "m1") == ("관리대장 상품", {"5", "6"}, {"노출명"}, {})
    assert AC.scope(ctx, "a1")[0] == AC.scope(ctx, "zz")[0] == "계약 종료(관리대장에 계정 없음)"     # 대장 밖 = 정산전용상품이 있어도(D-427)
    assert (AC.month_add("2026-01", -1), AC.month_add("2026-12", 1), AC.month_add("9999-99", -1)) == ("2025-12", "2027-01", "9999-99")


def test_t142_inventory_old_pages_ignored() -> None:
    """T-142 실측(rladygks0221 output44): 쪽 수가 줄면(192→72) `_raw` 옛 뒤쪽 파일이 남음 — 1쪽이 말한 전체 쪽까지만 등록 상품으로 셈."""
    import gzip
    import json

    from coupang_analytics import settlement_statement_scope as SCOPE

    def page(d: Path, aid: str, n: int, total: int, ids: list) -> None:
        body = {"success": True, "data": {"pagination": {"page": n, "totalPages": total}, "productList": [
            {"vendorInventoryId": i, "createdOn": "2026-01-02T00:00:00", "productName": f"상품{i}",
             "vendorInventoryItems": [{"vendorItemId": i * 10, "registrationType": "RFM"}]} for i in ids]}}
        (d / f"{aid}_vendor_inventory_p{n}.json.gz").write_bytes(gzip.compress(json.dumps(body, ensure_ascii=False).encode("utf-8")))

    with tempfile.TemporaryDirectory() as t:
        raw = Path(t) / "_raw"
        raw.mkdir()
        for n, total, ids in ((1, 2, [1, 2]), (2, 2, [3]), (3, 11, [98]), (11, 11, [99])):   # 11쪽이던 계정이 2쪽으로 줄어듦
            page(raw, "a1", n, total, ids)
        for n in range(1, 12):                                                               # 쪽 수가 그대로인 계정 = 전부
            page(raw, "b1", n, 11, [100 + n])
        page(raw, "c1", 1, 1, [])                                                            # 등록 상품 0
        inv = SCOPE.inventory(Path(t))
    assert set(inv.get("a1", {})) == {"1", "2", "3"}, inv.get("a1")
    assert set(inv["b1"]) == {str(100 + n) for n in range(1, 12)} and not inv.get("c1")
    assert inv["a1"]["3"] == {"created": "2026-01-02", "name": "상품3", "types": {"30": "RFM"}}


def test_managed_scope() -> None:
    from types import SimpleNamespace

    from coupang_analytics import settlement_statement_account as AC
    from coupang_analytics import settlement_statement_scope as SCOPE
    # ① 대장 = 지금 결과 엑셀 + 날짜별 사본(지운 상품) — 파일 고르기 · 합치기
    with tempfile.TemporaryDirectory() as d:
        for n in ("쿠팡데이타분석_통계.xlsx", "쿠팡데이타분석_통계_261001.xlsx", "쿠팡데이타분석_통계_보관_261002_101010.xlsx",
                  "쿠팡데이타분석_진행중.xlsx", "~$쿠팡데이타분석_통계_261001.xlsx", "쿠팡데이타분석_통계_261001.json"):
            (Path(d) / n).write_text("", encoding="utf-8")
        assert [p.name for p in SCOPE.ledger_files(Path(d))] == [
            "쿠팡데이타분석_통계.xlsx", "쿠팡데이타분석_통계_261001.xlsx", "쿠팡데이타분석_통계_보관_261002_101010.xlsx"]
    ledger = SCOPE.merge_ledgers([{"a1": {11}, "e1": {"901"}, "f1": {"911"}, "c1": {"951"}, "d1": {"961"}},
                                  {"a1": {"21"}, "gone": {"31"}}])
    assert ledger["a1"] == {"11", "21"} and ledger["gone"] == {"31"}, ledger           # 지운 상품도 대장 상품(계정 범위 = 지금 대장 · D-427)
    assert SCOPE.merge_ledgers([{"x": {"1|2 ", 3}}]) == {"x": {"1", "2", "3"}}          # 옛 결과 엑셀 'a|b' 한 칸 = 옵션 2개
    stores = ({"a1": {"2026-06-01": {"옵션": {"11": {"상품": "보냉백 A", "구분": "로켓그로스"},
                                               "13": {"상품": "보냉백  A", "구분": "윙"}}}},
               "b1": {"2026-06-01": {"옵션": {"91": {"상품": "보냉백 A", "구분": "윙"}}}}}, {})
    inv = {"a1": {"16000000001": _inv("2026-01-01", v11="RFM", v12="NORMAL"), "16250000000": _inv("2026-07-01", v41="RFM", v42="NORMAL")}}
    from coupang_analytics import sales_summary
    listings = sales_summary.managed_listings(stores, ledger)
    ctx = SimpleNamespace(current={"a1"}, ledger=ledger, listings=listings, settle_only={}, files={},
                          daily=stores[0], periods=stores[1], ranked={}, src_vids={}, cost_opts={}, inv=inv)
    sc, vids, names, marks = AC.scope(ctx, "a1")
    assert (sc, vids, names, marks) == ("관리대장 상품", {"11", "21"}, {"보냉백 A"}, {}), (sc, vids, names, marks)
    acc = AC.AccountBase(ctx, "벅스-a1")
    acc._scope()
    assert acc.is_mv("13") and not acc.is_mv("91") and not acc.is_mv("41") and acc.scope_check == [], acc.scope_check   # ② 같은 이름 윙 VID
    print("test_managed_scope OK")


def _inv_page(raw: Path, aid: str, prods: dict) -> None:
    """상품조회 원문 1쪽(`_raw/{계정}_vendor_inventory_p1.json.gz`) — prods = {등록상품ID: {VID: RFM|NORMAL}}."""
    import gzip
    body = {"data": {"pagination": {"page": 1, "totalPages": 1}, "productList": [
        {"vendorInventoryId": int(p), "createdOn": "2026-01-02T00:00:00", "productName": f"상품{p}",
         "vendorInventoryItems": [{"vendorItemId": int(v), "registrationType": t} for v, t in vs.items()]} for p, vs in prods.items()]}}
    raw.mkdir(exist_ok=True)
    (raw / f"{aid}_vendor_inventory_p1.json.gz").write_bytes(gzip.compress(json.dumps(body, ensure_ascii=False).encode("utf-8")))


def test_t189_ledger_scope() -> None:
    """(가) 날짜별 사본에만 있는 계정 = 지금 대장에서 빠짐 = '계약 종료(관리대장에 계정 없음)' · 정산서 없음
    (나) 지금 대장 밖 계정은 원장 정산전용상품·출처판정 '관리'가 있어도 정산서 없음 (다) 출처판정 '계약서' 출처 = ValueError(③ 계약서 출처 없음)
    (마) 대장에서 이력 없이 사라진 로켓그로스 등록 상품 = 관리 아님 · '확인 필요'도 아님(④ 되찾기 없음) · 계약 입력(관리시작달 차이표)·되찾기 판정표 = 필수 입력 아님."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_statement_account as AC
    from coupang_analytics import settlement_statement_context as CTX
    from coupang_analytics import settlement_statement_scope as SCOPE
    assert "관리시작달_차이표.xlsx" not in CTX.REQUIRED and "관리상품_되찾기_판정.json" not in CTX.REQUIRED, CTX.REQUIRED
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        snap_name = "쿠팡데이타분석_통계_261001.xlsx"
        for n in (SCOPE.MASTER, snap_name):
            (d / n).write_bytes(b"x")
        blocks = {SCOPE.MASTER: {"a1": {"11"}}, snap_name: {"a1": {"21"}, "gone": {"31"}}}    # gone = 사본에만(지금 대장에서 빠짐)
        _inv_page(d / "_raw", "a1", {"16000000001": {"11": "RFM"}, "16250000000": {"41": "RFM"}, "16210000000": {"51": "RFM"},
                                    "16220000000": {"52": "NORMAL"}, "16260000000": {"53": "RFM"}})
        _inv_page(d / "_raw", "gone", {"18000000001": {"61": "RFM"}})
        inp = d / "입력"
        inp.mkdir()
        (inp / SCOPE.SOURCE).write_text(json.dumps({"계정": {
            "a1": {"16210000000": {"출처": "옛 대장", "판정": "관리", "근거": "옛 대장 3행"},
                   "16220000000": {"출처": "이력원장", "판정": "관리", "근거": "상품이력 7"}},
            "gone": {"18000000001": {"출처": "이력원장", "판정": "관리", "근거": "상품이력 8"}},
            "x1": {"17000000001": {"출처": "이력원장", "판정": "관리", "근거": "상품이력 9"}}}}, ensure_ascii=False), encoding="utf-8")
        so = d / "정산전용상품.json"
        so.write_text(json.dumps([["계정ID", "", "등록상품ID", "", "구분"], ["a1", "", "16260000000", "", ""],
                                  ["gone", "", "18000000002", "", "관리"], ["x1", "", "17000000002", "", "관리"]]), encoding="utf-8")
        args = CTX.StatementArgs(out=d / "출력", managed_output=d, settle_dir=d, stats=d / "x.xlsx", basis="2026-11-26", inputs=inp,
                                 issued="2026-11-26", settle_only=so)
        real, SCOPE._ledger_blocks = SCOPE._ledger_blocks, lambda p: blocks[p.name]
        try:
            c = SimpleNamespace()
            CTX._managed(args, c)
        finally:
            SCOPE._ledger_blocks = real
        bad = d / "bad.json"
        bad.write_text(json.dumps({"계정": {"a1": {"16220000000": {"출처": "계약서", "판정": "관리"}}}}, ensure_ascii=False), encoding="utf-8")
        try:
            SCOPE.load_sources(bad)
            raise AssertionError("(다) 계약서 출처를 받아들임")
        except ValueError:
            pass
    assert c.current == {"a1"} and c.ledger["a1"] == {"11", "21"}, (c.current, c.ledger)       # 지금 대장 계정 · 관리 VID = 지금 + 사본
    sc, vids, _names, marks = AC.scope(c, "a1")
    assert sc == "관리대장 상품 + 옛 대장 1개 + 이력원장 1개(확인 필요 1개)" and AC.issued(sc), sc
    assert vids == {"11", "21", "51", "52"} and "41" not in vids, vids                            # (마) 이력 없이 사라진 RG = 관리 아님
    assert {p for p, k in marks.items() if k == "관리"} == {"16210000000", "16220000000"}, marks
    for aid in ("gone", "x1"):                                                                    # (가) 사본에만 · (나) 대장 밖 + 정산전용·출처 '관리'
        assert AC.scope(c, aid) == ("계약 종료(관리대장에 계정 없음)", set(), set(), {}), AC.scope(c, aid)
        assert not AC.issued(AC.scope(c, aid)[0]), aid
    c.files, c.cost_opts = {}, {}
    acc = AC.AccountBase(c, "가-a1")
    acc._scope()
    assert [p for p, *_ in acc.scope_check] == ["16260000000"], acc.scope_check                  # (마) 사라진 RG 는 '확인 필요'도 아님
    assert not acc.is_mv("41") and acc.is_mv("52"), acc.vids
    print("test_t189_ledger_scope OK")
