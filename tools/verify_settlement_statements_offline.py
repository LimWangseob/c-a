"""위탁정산서 계산 규칙 시험(오프라인) — T-25 이관 전 git 밖 시험 3종(test_managed_alloc·test_settlement_ledger·test_additional_pay)을
본문 그대로 옮김. 기대값 = 각 결정(D-116·D-161·D-185·D-186)의 설계 예시·실측 값(코드에서 뽑지 않음).

    python tools/verify_settlement_statements_offline.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from coupang_analytics import settlement_additional_pay as AP  # noqa: E402
from coupang_analytics import settlement_ledger as SL  # noqa: E402
from coupang_analytics import settlement_managed_alloc as MA  # noqa: E402


# ── test_managed_alloc.py — managed_alloc 시험 — D-116 ② 배분 기준에서 도출(실측 값은 벅스 2026-10-26). ──
MV = {"95425233537", "95501572184", "95501565002"}           # 관리 옵션(벅스 J0058·보냉백)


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


def row(status, amount, kind="VENDOR_ITEM", order=1):
    return {"vendorId": "A01", "payDate": "2026-10-31", "orderId": order, "vendorItemId": 9, "requestStatusType": status,
            "finalRewardAmount": amount, "requestAmount": amount, "rewardType": kind}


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
        rows, err = CTX.settle_only_sheet(snap)
        assert (dict(rows), err) == ({"a1": {"111": "관리", "222": ""}}, ""), rows
    from coupang_analytics import settlement_statement_scope as SCOPE
    so = {"a1": {"111": "관리", "222": ""}}
    ctx = SimpleNamespace(current={"m1"}, ledger={"m1": {"5", "6"}}, listings={"m1": {"노출명"}}, settle_only=so, settle_only_err="",
                          ranked={"a1": SCOPE.ranked(so["a1"], {})}, src_vids={})
    assert AC.scope(ctx, "m1") == ("관리대장 상품", {"5", "6"}, {"노출명"}, {})
    assert AC.scope(ctx, "a1")[0] == AC.scope(ctx, "zz")[0] == "계약 종료(관리대장에 계정 없음)"     # 대장 밖 = 정산전용상품이 있어도(D-427)
    ctx.settle_only_err = "정산전용상품 시트 못 읽음: X"
    assert AC.scope(ctx, "m1")[0] == "관리대장 상품 · 정산전용상품 시트 못 읽음: X"                    # 못 읽은 사유는 조용히 넘기지 않음
    assert (AC.month_add("2026-01", -1), AC.month_add("2026-12", 1), AC.month_add("9999-99", -1)) == ("2025-12", "2027-01", "9999-99")


# ── 관리 상품 범위(D-427) — ① 대장 상품(지금 + 예전에 있다가 지운 상품 · 기간 자르지 않음 D-223 ②) ② 같은 상품명 다른 VID(D-107 · 같은 계정만) ──
def _inv(created: str, **types) -> dict:
    return {"created": created, "name": f"상품{created}", "types": {k[1:]: t for k, t in types.items()}}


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
    ctx = SimpleNamespace(current={"a1"}, ledger=ledger, listings=listings, settle_only={}, settle_only_err="", files={},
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


def test_t189_no_contract_cut() -> None:
    """(라) 계약일로 자르지 않음(소유자 "계약서상 만료가 되어 있어도 관리대장에 계정이 있으면 계약 연장으로 봄") — 계약일 앞 달 관리 상품 판매·배송비도
    관리 몫 · 관리 시작 달 = 관리 상품 첫 판매 달 · '확인 필요' 문구 없음. a.cdate·a.known = 옛 계약일 칸(지금 코드는 읽지 않음 · 줘도 결과 같아야 함)."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_files as SF
    from coupang_analytics import settlement_statement_account as SA
    h = ["계정", "월(매출인식)", "등록상품ID", "상품명", "윙 판매액", "로켓그로스 매출금액", "판매수수료(VAT포함)", "판매자할인쿠폰",
         "쿠팡 정산금액 합계(부가비용 차감 전)", "로켓그로스 물류비(VAT포함)", "재고 손실 보상", "물류비·보상 반영 후(광고비 등 계정 차감 전)",
         "윙 정산금액", "로켓그로스 정산대상액", "윙 수량", "로켓그로스 수량"]
    acct = "가-사업자-x9"
    rows = [[acct, "2026-03", "P1", "상품", 100_000, 0, 10_000, 0, 90_000, 0, 0, 90_000, 90_000, 0, 1, 0],
            [acct, "2026-06", "P1", "상품", 50_000, 0, 5_000, 0, 45_000, 0, 0, 45_000, 45_000, 0, 1, 0]]
    ctx = SimpleNamespace(st={"data": {"상품별 월별": (h, rows)}}, unjudged={"x9": set()}, svc_judge={}, base=Path(tempfile.mkdtemp()))
    a = SA.AccountBase(ctx, acct)
    a.mpids, a.opt2pid, a.vids, a.vid_name, a.mnames, a.marks = {"P1"}, {}, set(), {}, set(), {}
    a.cdate, a.known = "2026-05-14", True                         # 옛 계약일(2026-05) — 3월 판매가 계약 전이어도 관리 몫이어야 함

    def srow(order, pid, day, sales, settle):
        return SF.SettleRow("윙", acct, day, day, order, pid, "o1" if pid else "", "상품", "", 1 if pid else 0, sales, 0, 0, settle, day, "판매")
    a.files = [SF.SettleFile("윙", acct, date(2026, 3, 1), date(2026, 6, 30), kind="주정산",
                             rows=[srow("A", "P1", date(2026, 3, 5), 100_000, 90_000), srow("A", "", date(2026, 3, 5), 3_000, 2_910),
                                   srow("B", "P1", date(2026, 6, 5), 50_000, 45_000)])]
    a._ships()
    a._products()
    a._gross_and_ship()
    a.upend, a.line_info = {}, []
    a._start()
    assert [round(x) for x in a.ship["관리"]] == [3_000, 2_910] and not a.ship["근거"].get("계약 전"), a.ship
    assert (a.tm["sales"], a.tm["settle"]) == (153_000, 137_910) and not a.tx["sales"], (a.tm, a.tx)
    assert a.gross == 150_000 and a.prod[("P1", True)][2] == 150_000 and ("P1", False) not in a.prod, a.prod
    assert (a.start, a.fs) == ("2026-03", "2026-03"), (a.start, a.fs)                              # 관리 시작 = 첫 판매 달
    assert "확인 필요" not in str(getattr(a, "start_note", "")), a.start_note
    print("test_t189_no_contract_cut OK")


# ── 정산 대상 상품 출처 순위(D-230 · D-427) ──
# ① 관리대장(지금 + 사본 + 옛 PC 대장) ② 이력원장('정산전용상품' 시트 > '상품이력') — 상품 단위로 위 순위에 없을 때만 아래 순위 · 아래가 위를 빼지 않음.
# 계약서 품목·쿠팡 등록 로켓그로스 되찾기 = 출처 아님(D-427). 옛 대장·이력원장 → 등록상품 = AI 판정표(관리상품_출처판정.json · D-229).
def test_scope_priority() -> None:
    from types import SimpleNamespace

    from coupang_analytics import sales_summary
    from coupang_analytics import settlement_statement_account as AC
    from coupang_analytics import settlement_statement_context as CTX
    from coupang_analytics import settlement_statement_scope as SCOPE
    assert SCOPE.SOURCE in CTX.REQUIRED                                       # 출처판정 파일 없으면 시작 전 중단
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / SCOPE.SOURCE
        for bad in ({"출처": "카톡", "판정": "관리"}, {"출처": "이력원장", "판정": "아마도"}):
            p.write_text(json.dumps({"계정": {"a1": {"1": bad}}}, ensure_ascii=False), encoding="utf-8")
            try:
                SCOPE.load_sources(p)
                raise AssertionError(f"모르는 출처·판정을 받아들임 {bad}")
            except ValueError:
                pass
    ledger = {"a1": {"11"}}
    stores: tuple = ({"a1": {"2026-06-01": {"옵션": {"11": {"상품": "대장상품", "구분": "로켓그로스"}}}}}, {"a1": {}})
    inv = {"a1": {"16000000001": _inv("2026-06-01", v11="RFM"),                 # 대장 상품 — 정산전용상품 '본인상품'이어도 관리(①>②)
                  "16210000000": _inv("2026-03-01", v21="RFM"),                 # 옛 대장 = 관리
                  "16230000000": _inv("2026-07-01", v41="RFM"),                 # 이력원장 '관리'여도 정산전용상품 '본인상품'이 먼저
                  "16250000000": _inv("2026-07-01", v61="RFM"),                 # 출처판정 '확인 필요' = 금액 밖 · 표시
                  "16260000000": _inv("2026-07-01", v71="RFM"),                 # 정산전용상품 구분 빈 칸 = 확인 필요
                  "16270000000": _inv("2026-07-01", v81="RFM")}}                # 출처 없음 = 관리 아님(되찾기 없음 D-427)
    settle_only = {"a1": {"16000000001": "본인상품", "16260000000": "", "16230000000": "본인상품"}, "x1": {"18000000001": "관리"}}
    sources = {"a1": {"16210000000": {"출처": "옛 대장", "판정": "관리", "상품명": "물총", "근거": "옛 대장 10행"},
                      "16230000000": {"출처": "이력원장", "판정": "관리", "상품명": "샌들", "근거": "상품이력 관리중단 줄"},
                      "16250000000": {"출처": "이력원장", "판정": "확인 필요", "상품명": "모름", "근거": "이름만으로 못 정함"}},
               "y1": {"19000000001": {"출처": "이력원장", "판정": "관리", "상품명": "칫솔", "근거": "상품이력"}}}
    ranked = {a: SCOPE.ranked(settle_only.get(a) or {}, sources.get(a) or {}) for a in set(settle_only) | set(sources)}
    assert ranked["a1"]["16230000000"][:2] == ("원장 정산전용상품", "본인상품"), ranked["a1"]   # 같은 2순위면 시트가 먼저
    assert ranked["a1"]["16210000000"][:2] == ("옛 대장", "관리") and ranked["a1"]["16260000000"][1] == "확인 필요", ranked["a1"]
    src_vids = {a: SCOPE.source_vids(rk, inv.get(a) or {}, SCOPE.sales_groups(stores[1].get(a) or {})) for a, rk in ranked.items()}
    assert src_vids["a1"] == {"21"}, src_vids                                         # '관리' 등록상품 → 그 상품의 VID 전부
    listings = sales_summary.managed_listings(stores, ledger)
    ctx = SimpleNamespace(current={"a1"}, ledger=ledger, listings=listings, settle_only=settle_only, settle_only_err="", ranked=ranked,
                          src_vids=src_vids, files={}, daily=stores[0], periods=stores[1], cost_opts={}, inv=inv)
    sc, vids, _names, marks = AC.scope(ctx, "a1")
    assert sc == "관리대장 상품 + 옛 대장 1개(확인 필요 2개)" and vids == {"11", "21"}, (sc, vids)   # 0개 출처는 안 적음
    assert {p for p, k in marks.items() if k == "관리"} == {"16210000000"}, marks
    acc = AC.AccountBase(ctx, "벅스-a1")
    acc._scope()
    acc.opt2pid = {"11": "16000000001", "21": "90000000021", "41": "16230000000", "61": "16250000000", "71": "16260000000", "81": "16270000000"}
    assert [acc.is_mv(v) for v in ("11", "21", "41", "61", "71", "81")] == [True, True, False, False, False, False]   # ①은 ②가 못 뺌
    assert [p for p, *_ in acc.scope_check] == ["16250000000", "16260000000"], acc.scope_check
    for aid in ("x1", "y1"):                                                          # 대장 밖 계정 = 정산전용상품·이력원장이 있어도 계약 종료
        assert AC.scope(ctx, aid)[0] == "계약 종료(관리대장에 계정 없음)", AC.scope(ctx, aid)
    print("test_scope_priority OK")


# 출처 AI 판정(소유자 2026-11-13 "상품 판정은 AI가 최종 확정하고 그 이후부터는 프로그램이 처리") — 프로그램 = 후보·자료 모으기 + 답 검사만.
def test_scope_judge() -> None:
    import openpyxl

    from coupang_analytics import settlement_scope_judge as J
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "옛대장.xlsx"
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "(신)계정정보"
        ws.append(["7:3 셀독정보"])
        ws.append(["대표자명", "연락처", "사업자명", "계정명", "비밀번호", "상품명", "계약여부"])
        ws.append(["홍길동", "010-0000-0000", "가나상회", "ga1", "pw-secret!", "물총 TTGW02", "정상계약"])
        ws.append(["", "", "", "", "", "이어진 줄", ""])
        ws2 = wb.create_sheet("셀독관리")
        ws2.append(["대표자명", "계정명", "아이디", "상품", "계약일"])          # '계정명' = 상호 · '아이디' = 계정ID → 값으로 고름
        ws2.append(["홍길동", "가나상회", "ga1", "보냉백 YG0209", "2026-05-14"])
        wb.save(p)
        rows = J.old_ledger_rows([p], {"ga1"})
    got = rows["ga1"]
    assert [(r["시트"], r["행"], r["상품"]) for r in got] == [("(신)계정정보", 3, "물총 TTGW02"), ("셀독관리", 2, "보냉백 YG0209")], got
    blob = json.dumps(rows, ensure_ascii=False)
    assert "pw-secret" not in blob and "010-0000" not in blob, blob                      # 비밀번호·연락처 칸은 안 읽음
    hist = J.history_rows([["번호", "효력일", "계정아이디", "사업자명", "상품명", "변동유형", "비고"],
                           ["7", "2026-10-01", "ga1", "가나상회", "칫솔살균기 DP77", "관리중단", "x"], ["8", "", "", "", "", "", ""]])
    assert hist == {"ga1": [{"번호": "7", "효력일": "2026-10-01", "상품명": "칫솔살균기 DP77", "변동유형": "관리중단"}]}, hist
    pk = J.packet("ga1", ("가나상회", "홍길동"), [{"등록상품ID": "161", "상품명": "UZI 충전식 물총", "등록일": "", "판매방식": ["RFM"]},
                                                  {"등록상품ID": "162", "상품명": "칫솔 살균기", "등록일": "", "판매방식": ["NORMAL"]}],
                  got, hist["ga1"])
    good = {"계정ID": "ga1", "판정": [
        {"등록상품ID": "161", "상품명": "UZI 충전식 물총", "출처": "옛 대장", "판정": "관리", "근거": "옛대장 3행 모델 TTGW02", "원문": "물총 TTGW02"},
        {"등록상품ID": "162", "상품명": "칫솔 살균기", "출처": "이력원장", "판정": "확인 필요", "근거": "모델 없음", "원문": "칫솔살균기 DP77"}]}
    ok, errs = J.check_answer(pk, good)
    assert not errs and set(ok) == {"161", "162"} and ok["161"]["출처"] == "옛 대장", (ok, errs)
    bad = {"계정ID": "ga1", "판정": [
        {"등록상품ID": "999", "출처": "옛 대장", "판정": "관리", "근거": "x", "원문": "물총 TTGW02"},          # 판정대상 밖
        {"등록상품ID": "161", "출처": "카톡", "판정": "관리", "근거": "x", "원문": "물총 TTGW02"},             # 출처 모름
        {"등록상품ID": "162", "출처": "이력원장", "판정": "관리", "근거": "x", "원문": "칫솔살균기 DP99"}]}      # 원문 지어냄
    ok, errs = J.check_answer(pk, bad)
    assert not ok and len(errs) == 3 and "원문이 근거자료에 없음" in errs[2], errs
    assert J._norm("(주)가나 상회") == J._norm("㈜가나상회") == "가나상회"
    print("test_scope_judge OK")


# ── 판매 없이 비용만 있는 관리 상품(D-244 · 소유자 2026-11-15) — 근거 T-42 보고: dalbong1849 16258713629 보관비(옵션 = 대장 VID)가
# 관리 상품ID 를 주문 줄 짝에서만 만들어 '관리 밖'으로 빠짐. (ljung0622 TTGW02 반출비 = 옛 되찾은 VID → D-427 뒤 대장·출처에 없으면 '비용만' 확인 필요)
def test_cost_only_scope() -> None:
    from types import SimpleNamespace

    import openpyxl

    from coupang_analytics import settlement_files as SF
    from coupang_analytics import settlement_scope_judge as J
    from coupang_analytics import settlement_statement_account as AC
    from coupang_analytics import settlement_statement_source as SRC
    from coupang_analytics import settlement_stats as SS
    acct = "서달원-(DW)커머스-d1"
    lines = [SF.CostLine(acct, "2026-09", "16258713629", "95609464754", "아기수영장 HW016", "보관비", 5408, 540),
             SF.CostLine(acct, "2026-10", "", "95609464754", "", SF.COMPENSATION, 100),           # 보상 = 옵션만 → 같은 짝으로 상품
             SF.CostLine(acct, "2026-05", "16157622592", "95273555059", "전동물총 TTGW02", "반출비", 166800, 16680),
             SF.CostLine(acct, "2026-09", "16377117417", "95700000001", "빔프로젝터거치대 LN167", "보관비", 2200, 220),
             SF.CostLine(acct, "2026-09", "16400000000", "95700000002", "판정표 관리 상품", "보관비", 100, 10),
             SF.CostLine(acct, "2026-09", "16500000000", "95700000003", "상품조회에 있는 상품", "보관비", 100, 10),
             SF.CostLine(acct, "2026-09", SF.MULTI_PRODUCT, "", "", "반출 배송 서비스비", 1000, 100),
             # 옵션ID 없이 등록상품ID 만 있는 비용 줄(R191 시뮬레이션 B8 — seankim137 16377117417 반출 배송 서비스비 2,420원이 짝 없이 빠짐)
             SF.CostLine(acct, "2026-09", "16600000000", "", "반출비만 상품", "반출 배송 서비스비", 2200, 220),
             SF.CostLine(acct, "2026-10", "", "95700000009", "", SF.COMPENSATION, 300),            # 상품 못 찾은 보상(tellace83 13,474원 꼴)
             # 비용 줄도 있고 정산 파일 주문 줄(판매)도 있는 상품 — 상품조회·판매분석에는 없음(T-53 · R192 시뮬레이션 B8 ④-2 ski1121·Difpick 꼴)
             SF.CostLine(acct, "2026-09", "16700000000", "95700000010", "판매도 있는 상품", "보관비", 100, 10)]
    res = SS.aggregate([], lines)
    with tempfile.TemporaryDirectory() as d:
        p = SS.write_stats(Path(d) / "정산집계_new.xlsx", res)
        wb = openpyxl.load_workbook(p, read_only=True)
        assert SRC.COST_OPTIONS in wb.sheetnames, wb.sheetnames                        # ① 새 시트
        opts = SRC.cost_options(wb)
        wb.close()
        assert opts == {"d1": {"95609464754": ("16258713629", "아기수영장 HW016"), "95273555059": ("16157622592", "전동물총 TTGW02"),
                               "95700000001": ("16377117417", "빔프로젝터거치대 LN167"), "95700000002": ("16400000000", "판정표 관리 상품"),
                               "95700000003": ("16500000000", "상품조회에 있는 상품"),
                               SRC.no_option_key("16600000000"): ("16600000000", "반출비만 상품"),
                               "95700000009": ("옵션 95700000009", ""),
                               "95700000010": ("16700000000", "판매도 있는 상품")}}, opts   # 묶음 줄(여러 상품) 짝 없음
        empty = SS.write_stats(Path(d) / "정산집계_0.xlsx", SS.aggregate([], []))     # 비용 없어도 머리 줄만 있는 시트
        wb = openpyxl.load_workbook(empty, read_only=True)
        assert SRC.COST_OPTIONS in wb.sheetnames and SRC.cost_options(wb) == {}, wb.sheetnames
        wb.close()
        old = Path(d) / "정산집계_old.xlsx"                                             # ② 옛 집계(시트 없음) = 시작 전 중단
        wb = openpyxl.Workbook()
        wb.active.title = "상품별 월별"
        wb.save(old)
        try:
            SRC.read_stats(old)
            raise AssertionError("옛 정산집계를 받아들임")
        except FileNotFoundError as exc:                                               # 두 도구가 '❌ 시작 전 중단'으로 받는 종류
            assert isinstance(exc, SRC.StatsTooOld) and "정산집계를 다시 만드세요" in str(exc), exc
    # ③ 관리 VID 옵션의 등록상품 = 관리(판매 줄 짝 opt2pid 는 그대로)
    ledger = {"d1": {"95609464754", "95322412626"}}
    files = {"d1": [SimpleNamespace(channel="로켓그로스", rows=[SimpleNamespace(option_id="95322412626", product_id="16142251017", product_name="관리 상품"),
                                          SimpleNamespace(option_id="95111", product_id="8758835645", product_name="판매만 상품"),
                                          # 판매 + 같은 달 취소(합 0 · 정산집계 '상품별 월별' 주문 칸은 0) — 그래도 주문 줄이 있는 상품(T-53)
                                          SimpleNamespace(option_id="95700000010", product_id="16700000000", product_name="비용+판매 상품"),
                                          SimpleNamespace(option_id="95700000010", product_id="16700000000", product_name="")])]}
    rk = {"16400000000": ("옛 대장", "관리", "옛 대장 3행", "판정표 관리 상품")}
    inv = {"d1": {"16142251017": _inv("2026-04-08", v95322412626="RFM"), "16500000000": _inv("2026-08-01", v95700000003="RFM")}}
    ctx = SimpleNamespace(current={"d1"}, ledger=ledger, listings={}, settle_only={}, settle_only_err="", files=files,
                          daily={}, periods={}, ranked={"d1": rk}, src_vids={}, cost_opts=opts, inv=inv)
    acc = AC.AccountBase(ctx, acct)
    acc._scope()
    assert acc.opt2pid == {"95322412626": "16142251017", "95111": "8758835645", "95700000010": "16700000000"}, acc.opt2pid
    assert acc.mpids == {"16142251017", "16258713629", "16400000000"}, acc.mpids
    # ⑤ 판정 전(출처판정에 없음 · 상품조회·판매분석에 없음) = '관리 상품 확인 필요'(금액 밖) — 16500000000 은 상품조회 경로
    chk = {p: (n, w) for p, n, w in acc.scope_check}
    assert set(chk) == {"16377117417", "16600000000", "옵션 95700000009", "16157622592"} and chk["16377117417"][0] == "빔프로젝터거치대 LN167", acc.scope_check
    assert chk["16600000000"][0] == "반출비만 상품", chk                          # 옵션ID 없는 비용 줄도 조용히 빠지지 않음
    assert "비용만" in chk["16377117417"][1] and "금액 밖" in chk["16377117417"][1], chk
    # ④ 출처 AI 판정 대상 = 상품조회 + 판매분석 + 비용만 있는 등록상품(관리 VID 옵션 상품은 뺌 · 정산 파일 주문 줄에 나온 상품은 뺌 =
    #    정산서 seen 의 opt2pid 값과 같은 기준 · T-53) — 16700000000 = 비용 줄 + 주문 줄 → '비용만' 아님
    assert "16700000000" not in chk, chk
    vids = ledger["d1"]
    from coupang_analytics import settlement_statement_scope as SCOPE
    sold = SCOPE.sold_products(files["d1"])                                     # prepare 가 쓰는 판매 줄 상품 = 정산서 seen 의 판매 줄 몫
    assert set(sold) == set(acc.opt2pid.values()) == {"16142251017", "8758835645", "16700000000"}, sold
    tg = J.targets("d1", inv, {}, lambda v: v in vids, {}, opts["d1"], sold)
    got = {t["등록상품ID"]: t for t in tg}
    # 판매 줄은 있는데 상품조회·판매분석에 없는 상품도 판정 대상(관리 VID 옵션 상품 16142251017 은 뺌 · 소유자 2026-11-16 D-256)
    assert set(got) == {"16377117417", "16400000000", "16500000000", "16600000000", "옵션 95700000009", "8758835645", "16700000000",
                        "16157622592"}, got
    assert got["16700000000"] == {"등록상품ID": "16700000000", "상품명": "비용+판매 상품", "노출명": [], "등록일": "",
                                  "판매방식": ["RFM"]}, got["16700000000"]
    assert got["16600000000"]["노출명"] == [] and got["16600000000"]["상품명"] == "반출비만 상품", got["16600000000"]
    assert got["16377117417"] == {"등록상품ID": "16377117417", "상품명": "빔프로젝터거치대 LN167", "노출명": [], "등록일": "",
                                  "판매방식": ["RFM"]}, got["16377117417"]
    print("test_cost_only_scope OK")


# ── 지급 줄 공제 분류 — 기대값 = 결정 원문 실측 값(D-312 · D-304 · D-305 · 코드에서 뽑지 않음) ──
def _wing(paid, why, pending=0, ratio=70, day="2026-08-24"):
    return {"채널": "윙", "정산일": day, "기간 시작": "2026-08-01", "기간 끝": "2026-08-07", "지급비율": ratio, "targetAmount": paid,
            "paidAmount": paid, "pendingAmount": pending, "차감 사유": [{"사유": k, "금액": v} for k, v in why],
            "totalDeductionAmount": sum(v for _, v in why), "최종지급액": paid + pending - sum(v for _, v in why)}


def test_d312_fast_used() -> None:
    """D-312 ①: 윙 '빠른정산 사용액' = 이미 당겨 받은 돈(±0) = 빠른정산 계좌인출액과 같은 항목(FAST) — 공제 항목으로 따로 두지 않음.
    실측 seankim137 2026-08-24 줄: 사용액 491,416 + 인출 254,512 + 광고 424,164 = 지급가능 1,170,092 · 최종 0."""
    from coupang_analytics import settlement_statement_account as SA
    r = _wing(1170092, [("빠른정산 사용액", 491416), ("빠른정산 계좌인출액", 254512), ("상품광고비", 424164)])
    pay, rel, parts = SA.deductions(r)
    assert "빠른정산 사용액" not in parts, parts
    assert parts == {"빠른정산 계좌인출액": 491416 + 254512, "광고비": 424164}, parts
    assert round(pay + rel - sum(parts.values())) == 0
    print("test_d312_fast_used OK")


OWN_LOAN, OWN_MCA, OWN_CARD = "위탁자 본인 차감 — 성장 대출", "위탁자 본인 차감 — MCA 상환", "위탁자 본인 차감 — 체크카드 대금"


def _rg_line(**kw):
    base = dict.fromkeys(("totalAdSalesDeductionAmount", "totalMilkRunDeductionAmount", "totalArFactoringDeductionAmount",
                          "totalMerchantCashAdvanceDeductionAmount", "totalDebitCardDeductionAmount", "totalSalesAdjustment",
                          "totalFinalCfsFeeDeductionAmount", "totalCfsInventoryCompensationAmount"), 0)
    return {"채널": "로켓그로스", **base, **kw}


def test_d312_own_deduction() -> None:
    """D-312 ②: 26 성장 대출(윙 사유) · 80 MCA 상환 · 81 체크카드(RG 칸) = 정산금액에서 차감(쿠팡 실지급과 같음) · '위탁자 본인 차감'
    줄(D-305 따로 줄 · 기타 공제에 섞지 않음) · 관리 몫 0. 실측 tellace83 26 798,784 · 80 8,121,756 · seankim137 81 82,870."""
    from collections import Counter
    from types import SimpleNamespace
    from coupang_analytics import settlement_statement_account as SA
    from coupang_analytics.settlement_statement_deduct import Account
    pay, rel, parts = SA.deductions(_wing(798784, [("쿠팡 판매자 성장 대출", 798784)]))
    assert parts == {OWN_LOAN: 798784}, parts
    add = 8121756 + 82870 + 5000                                     # 추가공제 = MCA + 체크카드 + 그 밖 5,000
    pay, rel, parts = SA.deductions(_rg_line(totalPayableAmount=10_000_000, totalMerchantCashAdvanceDeductionAmount=8121756,
                                             totalDebitCardDeductionAmount=82870, totalAdditionalDeductionAmount=add))
    assert (parts[OWN_MCA], parts[OWN_CARD], parts["기타 공제"]) == (8121756, 82870, 5000), parts
    assert round(pay - sum(parts.values())) == 10_000_000 - add      # 계정 지급액 = 쿠팡 실지급 그대로
    # 관리 몫: 위탁자 본인 차감 = 0 · 다른 공제는 그대로(기타 공제 관리 비율 0.5 → 2,500)
    a = Account.__new__(Account)
    a.D = Counter({OWN_LOAN: 798784, OWN_MCA: 8121756, OWN_CARD: 82870, "기타 공제": 5000})
    a.share, a.rates = {"기타 공제": (0.5, "시험", "쿠팡 자료")}, {"기타 공제": ("", 0.5)}
    a.sv, a.start, a.active, a.line_info = {"잔액 관리": 0}, "2025-01", False, []
    a.L, a.mset, a.S, a.settle_m = {"gen": {}}, {}, 0.0, 100_000.0
    a.ctx = SimpleNamespace()
    a._rest_and_status()
    assert all(a.share[k][0] == 0 and a.share[k][2] == "위탁자 본인 차감" for k in (OWN_LOAN, OWN_MCA, OWN_CARD)), a.share
    assert {k: round(x) for k, x in a.Dm.items() if round(x)} == {"기타 공제": 2500}, a.Dm
    assert round(a.pay_m) == 97_500, a.pay_m
    print("test_d312_own_deduction OK")


def test_t125_forecast_keeps_own_cols() -> None:
    """T-125 A2(80·81 · D-305 · D-312 ②): 정산 예정 기록에 MCA·체크카드 칸이 남아야 예정 줄도 '위탁자 본인 차감'(관리 몫 0)·D-305 감지.
    칸 이름 = 쿠팡 원문(output38 `정산현황_원문\\…tellace83\\2026-11-16.json.gz` 51줄 · 예정 MCA 263,040 · 추가공제 1,006,565 ·
    seankim137 2026-09-14 70% 줄 체크카드 6,500 · `debitCardOffsetYearMonthBreakdown` {'2026-08': 6500}). 옛 기록(칸 없음) = 지금 처리 그대로."""
    from datetime import date
    from coupang_analytics import settlement_forecast as FC
    from coupang_analytics import settlement_statement_account as SA
    own = ("totalMerchantCashAdvanceDeductionAmount", "totalDebitCardDeductionAmount", "debitCardOffsetYearMonthBreakdown")
    add = 1_006_565 + 6_500
    raw = {**_rg_line(totalPayableAmount=3_000_000, totalAdditionalDeductionAmount=add, totalMerchantCashAdvanceDeductionAmount=263_040,
                      totalDebitCardDeductionAmount=6_500),
           "debitCardOffsetYearMonthBreakdown": {"2026-11": 6_500},
           "정산일": "2026-11-24", "기간 시작": "2026-11-10", "기간 끝": "2026-11-16", "지급비율": 70, "최종지급액": 3_000_000 - add, "지급상태": "예정"}
    raw.pop("채널")
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / FC.FORECAST_FILE
        FC.record(f, "x-y-tellace83", "로켓그로스", [raw], date(2026, 11, 16))
        got = FC.load(f)
    assert len(got) == 1 and all(k in got[0] for k in own), sorted(got[0])
    r = {**got[0], "채널": "로켓그로스"}
    _pay, _rel, parts = SA.deductions(r, False)
    assert (parts[OWN_MCA], parts[OWN_CARD], parts["기타 공제"]) == (263_040, 6_500, add - 263_040 - 6_500), parts
    assert dict(SA.watched(r)) == {"MCA 상환": 263_040, "체크카드 대금": 6_500}, SA.watched(r)
    assert r["debitCardOffsetYearMonthBreakdown"] == {"2026-11": 6_500}             # 새 정산서 체크카드 = 달 칸(cost.py OWN_BR)
    old = {k: v for k, v in r.items() if k not in own}                              # 옛 기록 = 칸 없음 → 기타 공제(지금 처리 그대로)
    _pay, _rel, parts = SA.deductions(old, False)
    assert (parts[OWN_MCA], parts[OWN_CARD], parts["기타 공제"]) == (0, 0, add), parts
    print("test_t125_forecast_keeps_own_cols OK")


class _Led:
    """장부 가짜(지급 줄만) — 윙·로켓그로스 원본 줄 → Ledger.account 의 rows 모양."""

    def __init__(self, wing, rg=()):
        self.w, self.r = list(wing), list(rg)

    def wing_rows(self, aid):
        return self.w

    def rg_rows(self, aid):
        return self.r

    def account(self, acct, per, un, rgf, aps):
        rows = [[acct, ch, *SL._key(r), r.get("상태", "지급 완료"), 0, 0, r["최종지급액"]]
                for ch, rs in (("윙", self.w), ("로켓그로스", self.r)) for r in rs]
        return {"rows": rows, "buckets": {"줄 생성 전": 0}, "e1_bad": [], "e2_bad": [], "e3": (0, 0)}


def _acct(wing, rg=(), judge=None):
    from types import SimpleNamespace
    from coupang_analytics.settlement_statement_deduct import Account
    ctx = SimpleNamespace(led=_Led(wing, rg), per={}, un={"가-x1": []}, rgf={}, aps={"가-x1": {}}, tot={"가-x1": {"settle": 0}},
                          own_judge=judge or {})
    a = Account(ctx, "가-x1")
    a._payouts()
    return a


def test_d304_wing_negative_round() -> None:
    """D-304: 윙 회차 최종액(paid − 공제)이 음수면 그 음수만큼 '3PM_매출채권'에 되돌려 넣고(공제 −), 뒤 회차 3PM 회수 줄 = 같은 항목
    공제 → 짝이면 합 0 · 정산금액 = Σmax(회차 최종액, 0) = 쿠팡 실지급(이중 차감 없음). 실측 guarisen2024 이중 차감 52,343."""
    from coupang_analytics import settlement_statement_account as SA
    neg = _wing(1_001_000, [("상품광고비", 1_053_343)], day="2026-08-24")
    back = {**_wing(500_000, [("3PM_매출채권", 52_343)], day="2026-08-31"), "기간 시작": "2026-08-08", "기간 끝": "2026-08-14"}
    pay, rel, parts = SA.deductions(neg)
    assert (round(parts["3PM_매출채권"]), round(parts["광고비"])) == (-52_343, 1_053_343), parts
    assert round(pay + rel - sum(parts.values())) == 0
    assert round(SA.deductions(back)[2]["3PM_매출채권"]) == 52_343
    a = _acct([neg, back])
    assert a.bad == 0, a.bad
    assert round(a.D["3PM_매출채권"]) == 0 and round(a.D["광고비"]) == 1_053_343, a.D
    assert sorted(round(x[8]) for x in a.rows_out) == [0, 447_657], a.rows_out          # 음수 회차 = 0 지급
    assert round(a.fin["지급 완료"]) == 447_657 == round(a.paid_total), a.fin              # = 쿠팡 실지급(0 + 447,657)
    print("test_d304_wing_negative_round OK")


def test_d319_scheduled_negative_kept() -> None:
    """D-319: D-304 되돌림은 '지급 완료' 회차만 — 예정(지급 전) 윙 음수 회차는 음수 그대로(뒤 회차 3PM 회수 공제가 아직 자료에 없어
    0 으로 두면 예정 합이 부풂 · 실측 oopean 예정 +1,813,986)."""
    from coupang_analytics import settlement_statement_account as SA
    neg = {**_wing(1_001_000, [("상품광고비", 1_053_343)]), "상태": "예정"}
    pay, rel, parts = SA.deductions(neg, done=False)
    assert round(parts["3PM_매출채권"]) == 0 and round(pay + rel - sum(parts.values())) == -52_343, parts
    a = _acct([neg])
    assert a.bad == 0, a.bad
    assert round(a.D["3PM_매출채권"]) == 0 and [round(x[8]) for x in a.rows_out] == [-52_343], a.rows_out
    assert round(a.fin["예정"]) == -52_343, a.fin
    print("test_d319_scheduled_negative_kept OK")


def _wing_one_day(pay_day, day, fin, pending=0):
    return {"정산일": pay_day, "기간 시작": day, "기간 끝": day, "지급비율": 100, "최종지급액": fin, "지급상태": "DONE", "차감 사유": [],
            "targetAmount": 0, "paidAmount": 0, "pendingAmount": pending, "totalDeductionAmount": 0}


def test_d308_additional_round() -> None:
    """D-308 ①(T-105): 윙 추가지급 줄(정산대상·paid·pending 0 · 기간 = 정산일 하루) = 보류 해제(pending > 0)와 따로 분류 · 검산 =
    같은 날 추가지급 메뉴 PAID finalRewardAmount(짝 없으면 E2 다름). 실측 roum0502 2026-10-22 16,897 · freewin7777 11-13 117,960."""
    add = _wing_one_day("2026-10-22", "2026-10-22", 16_897)
    rel = _wing_one_day("2026-10-20", "2026-08-16", 277_218, pending=277_218)
    assert SL.additional(add) and not SL.release(add), "추가지급 줄 = 보류 해제 아님"
    assert SL.release(rel) and not SL.additional(rel), "보류 해제 줄 = 추가지급 아님"
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        (base / "쿠팡지급내역").mkdir()
        snaps = {"x1": {"윙": [add, rel], "로켓그로스": []}}
        led = SL.Ledger(base, None, snaps, date(2026, 11, 15))
        L = led.account("가-x1", {}, [], {}, {})
        assert [x[1:3] for x in L["e2_bad"]] == [("2026-10-22", "2026-10-22")], L["e2_bad"]        # 추가지급 메뉴 짝 없음
        (base / "검증자료").mkdir()
        rep = {"reports": [{**row("PAID", 16_897), "payDate": "2026-10-22"}, {**row("REJECTED", 500), "payDate": "2026-10-22"}],
               "totalPages": 1}
        (base / "검증자료" / "가-x1.json").write_text(json.dumps({"additional": {"202610": rep}}), encoding="utf-8")
        L = led.account("가-x1", {}, [], {}, {})
        assert not L["e2_bad"], L["e2_bad"]
        lab = {x[2]: x[6] for x in L["rows"]}
        assert lab == {"2026-10-22": "지급 완료 · 추가지급", "2026-10-20": "지급 완료 · 보류 해제 지급"}, lab
        assert round(L["buckets"]["최종 지급 완료"]) == 16_897 + 277_218 and not round(L["buckets"]["지급대상 지급 완료"]), L["buckets"]
    a = _acct([add, rel])
    assert a.bad == 0, a.bad                                    # 추가지급 줄 검산은 장부 E2(메뉴 짝)에서
    assert round(a.paid_total) == 16_897 + 277_218 and round(a.D["보류됐다 풀린 돈"]) == -277_218, (a.paid_total, a.D)
    print("test_d308_additional_round OK")


def test_d305_watch_warning() -> None:
    """D-305: 감지 목록(윙 사유 채권추심·빠른정산 사용액·쿠팡 판매자 성장 대출 + 로켓그로스 MCA·체크카드 칸) 중 처리 판정표(파일)에 없는
    계정×항목 = '확인 필요' 불일치 사유 · 판정표에 있는 항목은 경고 없음."""
    wing = _wing(1_000_000, [("채권추심", 10_000), ("쿠팡 판매자 성장 대출", 798_784), ("상품광고비", 1_000)])
    rg = {**_rg_line(totalPayableAmount=10_000_000, totalMerchantCashAdvanceDeductionAmount=8_121_756,
                     totalAdditionalDeductionAmount=8_121_756),
          "정산일": "2026-08-26", "기간 시작": "2026-08-01", "기간 끝": "2026-08-07", "지급비율": 70, "최종지급액": 1_878_244}
    a = _acct([wing], [rg], judge={"x1": {"채권추심": "시험 근거"}})
    a.ucheck = []
    assert a.bad == 0, a.bad
    assert a._why() == ["확인 필요 — 처리 판정표에 없는 MCA 상환 8,121,756원(D-305)",
                        "확인 필요 — 처리 판정표에 없는 쿠팡 판매자 성장 대출 798,784원(D-305)"], a._why()
    print("test_d305_watch_warning OK")


# ── 관리 몫 입금 나누기(D-294 · 2026-11-17) — 근거 = 샘플검증2 1절 aehee5505(관리 100%): ② 1,270,470 · 있는 줄 1,153,573 · gen 6,609 →
# 지금 방식은 배율 1.09506 으로 끝난 줄에 퍼뜨려 10-07 지급 RG 70% 107,947 → 118,209(+10,262). D-294 = 끝난 줄 = 그 줄 실제 관리 몫 ·
# 지급 줄·gen 이 없는 잔액 110,288 = '입금 예정(지급일 미정)' 한 줄.
def test_status_split_pending_rest() -> None:
    from collections import Counter

    from coupang_analytics.settlement_statement_deduct import status_split
    r1 = ("x", "로켓그로스", "2026-10-07", "2026-09-01", "2026-09-06", 70, "지급 완료")
    r2 = ("x", "로켓그로스", "2026-11-10", "2026-09-07", "2026-10-31", 70, "지급 완료")
    r3 = ("x", "윙", "2026-10-20", "2026-09-21", "2026-09-27", 70, "보류")          # 관리 일부 달(관리 6,890 / 계정 10,274)
    line_info = [("지급 완료", "로켓그로스", "2026-09", 107_947.0, 0.0, Counter({"광고비": 9_570.0}), r1),
                 ("지급 완료", "로켓그로스", "2026-09", 1_045_626.0, 0.0, Counter(), r2),
                 ("보류", "윙", "2026-09", 10_274.0, 0.0, Counter(), r3)]
    gen = {("로켓그로스", "2026-11"): 6_609.0}
    mset = {("로켓그로스", "2026-09"): (1_153_573.0, 1_153_573.0), ("로켓그로스", "2026-11"): (6_609.0, 6_609.0),
            ("윙", "2026-09"): (6_890.0, 10_274.0)}
    settle_m = 1_270_470.0 + 6_890.0
    st, ded, lines = status_split(line_info, gen, mset, settle_m, {"광고비": ("2026-09", 1.0)}, 1.0)
    got = {(row[2], s): round(sm) for row, s, sm, _dm in lines if row}
    assert got == {("2026-10-07", "지급 완료"): 107_947, ("2026-11-10", "지급 완료"): 1_045_626, ("2026-10-20", "보류"): 6_890}, got
    assert sorted((s, round(sm)) for row, s, sm, _dm in lines if row is None) == [("예정", 6_609), ("예정", 110_288)], lines
    assert round(st["지급 완료"]) == 1_153_573 and round(st["보류"]) == 6_890 and round(st["예정"]) == 116_897, st
    assert round(sum(st.values())) == round(settle_m), st                                  # 합 = ② 그대로
    assert ded["지급 완료"] == Counter({"광고비": 9_570.0}) and not ded["예정"], ded      # 공제 몫은 그대로
    # 잔액 0 이면 지급일 미정 잔액 줄 없음
    _st, _d, lines0 = status_split(line_info[:2], {}, mset, 1_153_573.0, {}, 1.0)
    assert all(row is not None for row, *_ in lines0) and round(_st["지급 완료"]) == 1_153_573, lines0
    print("test_status_split_pending_rest OK")


# ── 지급 끝난 줄 물류비 = 그 줄 실제 관리 몫(T-130 · D-294 ①) — 기대값 = 쿠팡 지급 줄 원문·비용 리포트 실측(output44 · 기준일 2026-11-23) ──
def _cfs_row(pay, s, e, pct, fin, unpaid, det=(), **kw):
    """로켓그로스 지급 줄 원문 모양 — det = [(갚은 주기 시작, 끝, 금액)](쿠팡 시각 = 한국 날짜 전날 15:00Z)."""
    from datetime import date as D
    from datetime import timedelta
    z = lambda d: f"{D.fromisoformat(d) - timedelta(days=1)}T15:00:00Z"  # noqa: E731
    return {**_rg_line(totalFinalCfsFeeDeductionAmount=fin), "정산일": pay, "기간 시작": s, "기간 끝": e, "지급비율": pct, "최종지급액": -fin,
            "totalLastSettlementUnpaidCfsDeductionAmount": unpaid, "totalStorageFeeDeductionAmount": 0,
            "cfsDeductionDetails": [{"settlementPeriodStartDate": z(a), "settlementPeriodEndDate": z(b), "lastSettlementUnpaidCfsDeductionAmount": x}
                                    for a, b, x in det], **kw}


def test_t130_cfs_periods() -> None:
    from coupang_analytics import settlement_statement_cfs as CFS
    P26 = ("2026-07-20", "2026-07-26")
    # 줄 → 갚은 주기(한국 날짜) · 자기 주기 몫 = 공제 − 미납 칸(WBpeak 10-07 지급 줄 12,522 · 91white 05-01 주기 4,400)
    assert CFS.paid_periods(_cfs_row("2026-10-07", "2026-09-01", "2026-09-06", 70, 12522, 12522, [(*P26, 12522)])) == [("2026-07-26", 12522)]
    assert CFS.paid_periods(_cfs_row("2026-06-02", "2026-05-01", "2026-05-03", 70, 9000, 4400, [("2026-04-13", "2026-04-19", 4400)])) == [
        ("2026-04-19", 4400), ("2026-05-03", 4600)]
    # 상세 합 ≠ 미납 칸 · 예정 기록(미납 칸 없음) · 이월이 물류비 칸에서 빠진 줄(Difpick 11-03 · 공제 61,495 < 상세 64,199) = 정하지 않음
    assert CFS.paid_periods(_cfs_row("2026-10-07", "2026-09-01", "2026-09-06", 70, 12522, 12522, [(*P26, 12000)])) is None
    fc = _cfs_row("2026-11-24", "2026-11-02", "2026-11-08", 70, 35771, 0)
    assert CFS.paid_periods({k: v for k, v in fc.items() if k != "totalLastSettlementUnpaidCfsDeductionAmount"}) is None
    assert CFS.paid_periods(_cfs_row("2026-11-03", "2026-10-01", "2026-10-04", 70, 61495, 64199,
                                     [("2026-09-07", "2026-09-13", 42799), ("2026-09-01", "2026-09-06", 21400)])) is None
    # 마이너스 물류비 날(hk66597582 04-13~19 · 리포트 순액 47,667 · 04-15 −3,390 = 조정 3,390 · 쿠팡이 갚게 한 금액 51,057 = 뺀 날 밖 합)
    days = [("2026-04-13", 22395), ("2026-04-14", 17763), ("2026-04-15", -3390), ("2026-04-16", 9976), ("2026-04-17", 301),
            ("2026-04-18", 307), ("2026-04-19", 315)]
    own = _cfs_row("2026-05-19", "2026-04-13", "2026-04-19", 70, 0, 0, totalStorageFeeDeductionAmount=47667, totalCfsFeeAdjustment=3390,
                   cfsFeeAdjustmentDetails=[{"recognitionDate": "2026-04-15", "totalReconciledCfsAmount": 3390}])
    late = [_cfs_row("2026-06-10", "2026-05-11", "2026-05-17", pct, x, x, [("2026-04-13", "2026-04-19", x)]) for pct, x in ((70, 37968), (30, 13089))]
    logi = {"2026-04-19": [(d, "A" if d == "2026-04-13" else "B", float(x)) for d, x in days]}
    p = CFS.periods([own, *late], logi)["2026-04-19"]
    assert (p.why(), p.paid, sum(x[2] for x in p.base())) == ("", 51057, 51057), p
    assert abs(p.shares(lambda pid, ym: pid == "A")[0] - 22395 / 51057) < 1e-12
    assert p.refund(lambda pid, ym: pid == "B") == (3390, 3390)
    # 리포트가 쿠팡 줄 칸과 다름(hk 09-07~13 = 조정일 줄이 리포트에 없음) · 리포트 없음 · 갚은 금액보다 적음(jazzdream7 = 반출 배송 리포트 안 받음)
    bad = _cfs_row("2026-10-12", "2026-09-07", "2026-09-13", 70, 0, 0, totalStorageFeeDeductionAmount=188375, totalCfsFeeAdjustment=3575,
                   cfsFeeAdjustmentDetails=[{"recognitionDate": "2026-09-09", "totalReconciledCfsAmount": 3575}])
    assert "쿠팡 줄" in CFS.periods([bad], {"2026-09-13": [("2026-09-07", "A", 188375.0)]})["2026-09-13"].why()
    jz = _cfs_row("2026-08-03", "2026-06-01", "2026-06-07", 30, 7260, 7260, [("2026-07-01", "2026-07-05", 7260)])
    assert "리포트 없음" in CFS.periods([jz], {})["2026-07-05"].why()
    assert "적은" in CFS.periods([jz], {"2026-07-05": []})["2026-07-05"].why()
    # 비용 리포트 시트 → 날·상품 줄(세액 = 금액 비율 · 합 = 최종비용)
    sheet = [["보관비"], ["", ""], ["정산주기(종료일)", "합계", "세액", "최종비용"], ["2026-06-28", 148, 16, 164], [],
             ["정산유형", "정산주기(종료일)", "매출인식일", "등록상품 ID", "비용"], ["", "", "", "", "최종비용"],
             ["WEEKLY", "2026-06-28", "2026-06-22", "16131930801", 100], ["WEEKLY", "2026-06-28", "2026-06-23", "16131928633", 48]]
    got = CFS.day_lines({"보관비": sheet})
    assert [x[:2] for x in got] == [("2026-06-22", "16131930801"), ("2026-06-23", "16131928633")] and round(sum(x[2] for x in got), 6) == 164, got
    # 계정명에 '[ ]'(가짜 이름) = 글자 그대로 찾음(못 찾으면 '리포트 없음'으로 잘못 드러남)
    from types import SimpleNamespace
    with tempfile.TemporaryDirectory() as td:
        d = Path(td) / "파일" / "비용"
        d.mkdir(parents=True)
        (d / "가나다[라마바]-시험상사-x1_20260901_로켓그로스_주정산_보관비_20260803-20260809.xlsx").write_bytes(b"")
        saved = CFS.SF
        CFS.SF = SimpleNamespace(**{**vars(saved), "read_sheets": lambda p: {"보관비": sheet}})
        try:
            got = CFS.read_costs(Path(td), "가나다[라마바]-시험상사-x1")
        finally:
            CFS.SF = saved
    assert list(got[0]) == ["2026-08-09"] and len(got[0]["2026-08-09"]) == 2, got
    print("test_t130_cfs_periods OK")


def _wk(end):
    """로켓그로스 정산주기 끝 → (시작, 끝) — 월요일 시작 · 달이 바뀌면 1일(쿠팡 리포트 파일 이름 기간)."""
    from datetime import date as D
    from datetime import timedelta
    e = D.fromisoformat(end)
    return str(max(e - timedelta(e.weekday()), e.replace(day=1))), end


def _sales(*weeks):
    """(시작, 끝, 관리 판매, 전체 판매) … → 판매분석 일별 — 기간 판매 전부를 첫날에, 나머지 날 = 판매 0(빠진 날 없음)."""
    from datetime import date as D
    from datetime import timedelta
    out = {}
    for a, b, k, t in weeks:
        d, z = D.fromisoformat(a), D.fromisoformat(b)
        first = True
        while d <= z:
            out[str(d)] = {"옵션": {"777": {"구분": "로켓그로스", "판매금액": k if first else 0}, "888": {"구분": "로켓그로스", "판매금액": (t - k) if first else 0},
                                  "777w": {"구분": "윙", "판매금액": 9_999_999}}}
            first, d = False, d + timedelta(days=1)
    return out


def _t130_account(rows, by_m, logi, comp=None, mpids=frozenset({"15467003062"}), daily=None, vids=("777",), cls=None,
                  **attrs):
    """지급 줄 원본 → 물류비·보상 단계만 돌린 계정(비용 리포트 = logi·comp · 판매분석 일별 = daily · 관리 옵션 = "777")."""
    from collections import Counter
    from types import SimpleNamespace

    from coupang_analytics import settlement_statement_account as SA
    from coupang_analytics import settlement_statement_deduct as DED
    cls = cls or DED.Account
    a = cls.__new__(cls)
    a.ctx = SimpleNamespace(base=Path(tempfile.gettempdir()), led=_Led([], rows), cost_opts={"x1": {"777": ("15467003062", "")}},
                            basis="2026-11-12", daily={"x1": daily or {}})
    a.acct, a.aid, a.mpids, a.opt2pid = "가-x1", "x1", set(mpids), {"888": "15468930091"}
    a.vids, a.vid_name, a.mnames, a.marks = set(vids), {}, set(), {}
    a.__dict__.update(attrs)
    a.start = a.fs = "2026-01"
    a.active, a.S, a.mset, a.share, a.rates = ["2026-01"], 0.5, {}, {}, {}
    a.lines, a.line_info = [], []
    for r in rows:
        row = ("가-x1", "로켓그로스", *SL._key(r), r.get("상태", "지급 완료"))
        a.lines.append((row, r))
        a.line_info.append((row[6], "로켓그로스", str(row[3])[:7], 0.0, 0.0, SA.deductions(r)[2], row))
    a.deduct_lines = [(x[1], x[2], x[5]) for x in a.line_info]
    a.D, a.by_m = Counter(), {k: Counter(v) for k, v in by_m.items()}
    for x in a.line_info:
        a.D.update(x[5])
    saved = getattr(DED, "CFS", None) and DED.CFS.read_costs
    if saved:
        DED.CFS.read_costs = lambda base, acct: (logi, comp or {}, {e: _wk(e)[0] for e in logi})
    try:
        a._logi_comp()
    finally:
        if saved:
            DED.CFS.read_costs = saved
    args = (a.line_info, {}, {}, 0.0, a.rates, 0.0) + ((a.exact,) if saved else ())
    _st, ded, lines = DED.status_split(*args)
    return a, ded, {(x[0][2], x[0][3], x[0][5]): x[3] for x in lines if x[0]}


def test_t130_cfs_lines() -> None:
    """WBpeak 2026-09 판매 줄 물류비 공제 64,203 = 전부 2026-07-20~26 주기(비용 104,023 중 관리 9,644)를 갚음 → 관리 공제 5,952
    (고치기 전 = 전 기간 비율 0.7742 → 49,709) · 예정 줄(비용 리포트 없는 주기 · 35,771 · 판매 전부 관리 r = 1) = 35,771 × 9,644/104,023 = 3,316(D-415)."""
    from coupang_analytics.settlement_statement_account import COMP, LOGI
    sep = [("2026-10-07", "2026-09-01", "2026-09-06", 70, 12522), ("2026-10-15", "2026-09-01", "2026-09-06", 30, 5366),
           ("2026-10-15", "2026-09-07", "2026-09-13", 70, 7065), ("2026-10-22", "2026-09-14", "2026-09-20", 70, 4081),
           ("2026-10-27", "2026-09-21", "2026-09-27", 70, 17327), ("2026-11-02", "2026-09-07", "2026-09-13", 30, 4587),
           ("2026-11-02", "2026-09-14", "2026-09-20", 30, 1749), ("2026-11-02", "2026-09-21", "2026-09-27", 30, 7425),
           ("2026-11-03", "2026-09-28", "2026-09-30", 70, 4081)]
    done = [_cfs_row(*k, x, x, [("2026-07-20", "2026-07-26", x)]) for *k, x in sep]
    cost_row = _cfs_row("2026-08-18", "2026-07-20", "2026-07-26", 70, 0, 0, totalStorageFeeDeductionAmount=104023)
    plan = {**_cfs_row("2026-12-02", "2026-11-02", "2026-11-08", 70, 35771, 0), "상태": "예정"}
    for k in ("totalLastSettlementUnpaidCfsDeductionAmount", "totalStorageFeeDeductionAmount"):      # 예정 기록 = 이 칸 저장 안 함
        plan.pop(k)
    logi = {"2026-07-26": [("2026-07-20", "15467003062", 9644.0), ("2026-07-21", "15468930091", 94379.0)]}
    a, ded, line = _t130_account([cost_row, *done, plan], {"2026-07": {"logi": 99974, "m_logi": 77405}}, logi,
                                 daily=_sales(("2026-07-20", "2026-07-26", 500, 500), ("2026-11-02", "2026-11-08", 300, 300)))
    assert round(line["2026-10-07", "2026-09-01", 70]) == 1161 and round(line["2026-10-27", "2026-09-21", 70]) == 1606, line
    assert round(ded["지급 완료"][LOGI]) == 5952 and round(ded["예정"][LOGI]) == 3316, ded
    assert round(a.share[LOGI][0] * a.D[LOGI]) == 9269 and not a.cfs_why, (a.share, a.cfs_why)      # 관리 몫 합 = (64,203 + 35,771) × 9,644/104,023

    # 원문으로 못 정함(jazzdream7 = 반출 배송 리포트 안 받음 · 상세 합 ≠ 미납 칸) = 지금 비율 그대로 + '확인 필요'(0 으로 숨기지 않음)
    jz = _cfs_row("2026-08-03", "2026-06-01", "2026-06-07", 30, 7260, 7260, [("2026-07-01", "2026-07-05", 7260)])
    nodet = _cfs_row("2026-08-10", "2026-06-08", "2026-06-14", 30, 1000, 1000)
    a, ded, _line = _t130_account([jz, nodet], {"2026-06": {"logi": 8260, "m_logi": 4130}}, {"2026-07-05": []})
    assert round(ded["지급 완료"][LOGI]) == 4130, ded
    assert len(a.cfs_why) == 1 and a.cfs_why[0].startswith("확인 필요") and "8,260원" in a.cfs_why[0] and "2026-07-05" in a.cfs_why[0], a.cfs_why

    # 재고 보상 = 자기 주기 보상 리포트(옵션 → 상품) · 리포트 합 ≠ 쿠팡 줄 = 전 기간 비율 + '확인 필요'
    cp = _cfs_row("2026-08-31", "2026-07-27", "2026-07-31", 70, 0, 0, totalCfsInventoryCompensationAmount=10000)
    by = {"2026-07": {"comp": 10000, "m_comp": 5000}}
    a, ded, _line = _t130_account([cp], by, {}, {"2026-07-31": [("777", "2026-07", 3000.0), ("888", "2026-07", 7000.0)]})
    assert round(ded["지급 완료"][COMP]) == -3000 and round(a.share[COMP][0] * a.D[COMP]) == -3000 and not a.cfs_why, (ded, a.cfs_why)
    a, ded, _line = _t130_account([cp], by, {}, {"2026-07-31": [("777", "2026-07", 3000.0)]})
    assert round(ded["지급 완료"][COMP]) == -5000 and "≠ 쿠팡 줄" in a.cfs_why[0], (ded, a.cfs_why)
    print("test_t130_cfs_lines OK")


def _plan_row(pay, end, pct, fin, st="예정"):
    """예정 기록 줄 = 비용 칸·미납 상세를 저장하지 않음."""
    r = {**_cfs_row(pay, *_wk(end), pct, fin, 0), "상태": st}
    for k in ("totalLastSettlementUnpaidCfsDeductionAmount", "totalStorageFeeDeductionAmount", "cfsDeductionDetails"):
        r.pop(k)
    return r


def test_t130_plan_lines() -> None:
    """예정 줄(비용 리포트 없는 주기) 관리 몫 = 공제 × min(1, r × k)(D-414 ①②③ · D-415 직전 3주기) — 기대값 = 결정문 식 손계산."""
    from coupang_analytics.settlement_statement_account import LOGI
    M, X = "15467003062", "15468930091"
    # 리포트 있는 주기(끝, 관리 비용, 전체 비용, 관리 판매, 전체 판매) — 09-06 주기는 3주기 밖(4주기로 재면 값이 달라짐)
    cyc = [("2026-09-06", 90_000, 100_000, 50, 100), ("2026-09-13", 2_000, 10_000, 50, 100),
           ("2026-09-20", 3_000, 20_000, 25, 100), ("2026-09-27", 5_000, 20_000, 50, 100)]
    by = {"2026-09": {"logi": 150_000, "m_logi": 100_000}}

    def run(cs, plan, sales, extra=(), **kw):
        logi = {e: [(e, M, float(m)), (e, X, float(t - m))] for e, m, t, _k, _a in cs}
        daily = _sales(*[(*_wk(e), k, t) for e, _m, _t, k, t in cs], *sales)
        rows = [_cfs_row("2026-10-20", *_wk(e), 70, 0, 0, totalStorageFeeDeductionAmount=t) for e, _m, t, _k, _a in cs]
        return _t130_account([*rows, *extra, *plan], by, logi, daily=daily, **kw)

    def one(cs, sales, end="2026-11-08", **kw):
        a, ded, _l = run(cs, [_plan_row("2026-12-02", end, 70, 100_000)], sales, **kw)
        assert round(a.share[LOGI][0] * a.D[LOGI]) == round(sum(d[LOGI] for d in ded.values())), (a.share, ded)      # 관리 몫 합 = 줄 합
        return a, round(ded["예정"][LOGI])

    nov = ("2026-11-02", "2026-11-08", 60, 100)
    # ② k = (2,000+3,000+5,000) ÷ (10,000×.5 + 20,000×.25 + 20,000×.5 = 20,000) = 0.5 → 100,000 × .6 × .5 = 30,000
    a, got = one(cyc, [nov])
    assert got == 30_000 and not a.cfs_why and "D-415" in a.share[LOGI][1], (got, a.share, a.cfs_why)
    # 두 주기만 있으면 두 주기로: (3,000+5,000) ÷ (5,000+10,000) = .5333 → 32,000
    assert one(cyc[2:], [nov])[1] == 32_000
    # 그 주기보다 뒤 주기 리포트는 '직전'이 아님 — 뒤 주기(11-15) 리포트가 있어도 30,000
    assert one([*cyc, ("2026-11-15", 900_000, 900_000, 0, 0)], [nov])[1] == 30_000
    # min(1, r×k): 관리 비용 48,000 ÷ (50,000 × .1) = 9.6 → 상한 9 · r .05 → 0.45 = 45,000 · r .6 → 1 = 100,000
    hi = [("2026-09-27", 48_000, 50_000, 10, 100)]
    assert one(hi, [("2026-11-02", "2026-11-08", 5, 100)])[1] == 45_000
    assert one(hi, [nov])[1] == 100_000
    # 분모 0(직전 3주기 관리 판매 0) = k 1 — 앞에 관리 이력은 있음
    zero = [cyc[0], *[(e, 0, t, 0, 100) for e, _m, t, _k, _a in cyc[1:]]]
    assert one(zero, [nov])[1] == 60_000
    # ③ 시작기(관리 판매 비율>0 이고 관리 비용>0 인 앞 주기 0개) = k 1: 관리 판매는 있고 관리 비용 0 / 관리 비용은 있고 관리 판매 0
    start = [("2026-09-20", 0, 20_000, 25, 100), ("2026-09-27", 5_000, 20_000, 0, 100)]
    assert one(start, [nov])[1] == 60_000
    assert one(zero[1:], [nov])[1] == 60_000
    # 시작기 여부는 3주기 밖 앞 주기까지 봄 — 09-06 이력 있음 + 3주기 관리 비용 0 = k 0 → 0원
    dry = [cyc[0], *[(e, 0, t, k, 100) for e, _m, t, k, _a in cyc[1:]]]
    assert one(dry, [nov])[1] == 0 and one(dry[1:], [nov])[1] == 60_000
    # 앞 리포트가 하나도 없음 = k 1
    assert one([], [nov])[1] == 60_000

    # ① r: 그 주기가 기준일(11-12) 전날까지만 — 11-09~15 주기는 09~11 사흘(12일 판매는 안 봄) 40/100 → ×.5 = 20,000
    late = [("2026-11-09", "2026-11-11", 40, 100), ("2026-11-12", "2026-11-15", 9_000, 9_000)]
    assert one(cyc, late, "2026-11-15")[1] == 20_000
    # 그 주기가 기준일 뒤 → 그 달(11-01~11) (60+40)/200 = .5 → 25,000 · 그 주기 판매 0 → 그 달 · 0~100% 밖 → 그 달
    mon = [("2026-11-01", "2026-11-01", 0, 0), nov, late[0]]
    assert one(cyc, mon, "2026-11-22")[1] == 25_000
    assert one(cyc, [("2026-11-01", "2026-11-01", 40, 200), ("2026-11-02", "2026-11-08", 0, 0), ("2026-11-09", "2026-11-11", 0, 0)])[1] == 10_000
    assert one(cyc, [("2026-11-01", "2026-11-01", 80, 200), ("2026-11-02", "2026-11-08", 120, 100), ("2026-11-09", "2026-11-11", -80, 100)])[1] == 15_000
    # 그 달 판매 없음 → 앞 달(10월 70/100) → 35,000 · 판매분석 빠진 날이 있는 기간은 그 달 비율도 못 냄 → 앞 달
    oct_ = ("2026-10-01", "2026-10-31", 70, 100)
    assert one(cyc, [oct_, ("2026-11-01", "2026-11-11", 0, 0)])[1] == 35_000
    assert one(cyc, [oct_, ("2026-11-02", "2026-11-07", 1, 100)])[1] == 35_000
    # 앞 주기의 r 도 같은 정의 — 09-20 주기 판매 없음 → 9월 비율 (50+0+50+50)/300 = .5 → k = 10,000 ÷ (5,000+10,000+10,000) = .4 → 24,000
    gap = [cyc[0], cyc[1], ("2026-09-20", 3_000, 20_000, 0, 0), cyc[3]]
    assert one(gap, [("2026-09-28", "2026-09-30", 0, 0), nov])[1] == 24_000
    # 판매분석이 아예 없음 = 비율을 못 냄 → 0 으로 숨기지 않고 전 기간 비율(100,000/150,000) + '확인 필요'
    a, _ded, _l = run([], [_plan_row("2026-12-02", "2026-11-08", 70, 150_000)], [])
    assert round(a.share[LOGI][0] * a.D[LOGI]) == 100_000 and "확인 필요" in a.cfs_why[0] and "150,000원" in a.cfs_why[0], (a.share, a.cfs_why)

    # 다른 줄은 그대로: 지급 끝난 줄(상세 = 09-27 주기 5,000/20,000) · 비용 리포트 있는 예정 줄 · 보류 줄 = 전 기간 비율(100,000/150,000)
    paid = _cfs_row("2026-11-03", *_wk("2026-10-04"), 70, 4_000, 4_000, [(*_wk("2026-09-27"), 4_000)])
    has, hold = _plan_row("2026-11-20", "2026-09-27", 30, 30_000), _plan_row("2026-11-21", "2026-11-01", 70, 60_000, "보류")
    rest = 56_000                                   # 공제 합 150,000 = 리포트 합 150,000 이 되게(전 기간 비율 = 100,000/150,000)
    a, ded, line = run(cyc, [has, hold, _plan_row("2026-12-02", "2026-11-08", 70, rest)], [nov], extra=[paid])
    assert round(a.rates[LOGI][1], 6) == round(100_000 / 150_000, 6), a.rates
    assert round(ded["지급 완료"][LOGI]) == 1_000, ded
    assert round(line["2026-11-20", "2026-09-21", 30]) == 20_000 and round(line["2026-11-21", "2026-11-01", 70]) == 40_000, line
    assert round(line["2026-12-02", "2026-11-02", 70]) == round(rest * .6 * .5) == 16_800, line
    assert round(a.share[LOGI][0] * a.D[LOGI]) == 1_000 + 20_000 + 40_000 + 16_800, a.share
    # 70%·30% 두 줄 = 줄마다 같은 비율
    a, ded, line = run(cyc, [_plan_row("2026-12-02", "2026-11-08", 70, 70_000), _plan_row("2026-12-15", "2026-11-08", 30, 30_000)], [nov])
    assert [round(x) for x in line.values() if round(x)] == [21_000, 9_000], line
    print("test_t130_plan_lines OK")


def test_t179_plan_parts() -> None:
    """예정 줄 물류비 — 계약 묶음 몫 = 계정 관리 몫(D-414·D-415)을 묶음의 r×k 비율로 나눔 → 묶음 합('제외'·못 만든 계약 묶음까지) = 계정(T-179 ⑪).
    단일 계약 계정(묶음 없음) = 그대로."""
    from coupang_analytics import settlement_seldoc_groups as G
    from coupang_analytics.settlement_statement_account import LOGI
    M, X, VP = "15467003062", "15468930091", {"777": "15467003062", "888": "15468930091"}
    cyc = [("2026-09-06", 90_000, 100_000, 50, 100), ("2026-09-13", 2_000, 10_000, 50, 100),
           ("2026-09-20", 3_000, 20_000, 25, 100), ("2026-09-27", 5_000, 20_000, 50, 100)]
    by = {"2026-09": {"logi": 150_000, "m_logi": 150_000}}
    plan = [_plan_row("2026-12-02", "2026-11-08", 70, 70_000), _plan_row("2026-12-15", "2026-11-08", 30, 30_000)]
    nov = ("2026-11-02", "2026-11-08", 60, 100)

    def run(cs, sales, **kw):
        logi = {e: [(e, M, float(m)), (e, X, float(t - m))] for e, m, t, _k, _a in cs}
        daily = _sales(*[(*_wk(e), k, t) for e, _m, _t, k, t in cs], *sales)
        rows = [_cfs_row("2026-10-20", *_wk(e), 70, 0, 0, totalStorageFeeDeductionAmount=t) for e, _m, t, _k, _a in cs]
        return _t130_account([*rows, *plan], by, logi, daily=daily, **kw)

    def whole(cs, sales):
        return run(cs, sales, mpids={M, X}, vids=("777", "888"))

    def part(cs, sales, mine, shares, vid):
        _a, ded, _l = run(cs, sales, mpids=mine, vids=(vid,), cls=G.GroupAccount, g_plan=shares, _gf=None)
        return round(ded["예정"][LOGI])

    # 관리 상품 2개(계약 묶음 둘) · 계정 = 전부 관리 → 100,000 · 묶음 따로 재면 M .6×.5 = .3 · X .4×(8+17+15천 ÷ (5+15+10천)) = .5333 → 합 83,333 ≠ 계정
    base, ded, _l = whole(cyc, [nov])
    assert round(ded["예정"][LOGI]) == 100_000, ded
    m, x = G.plan_parts(base, [{M}, {X}], VP)
    assert (part(cyc, [nov], {M}, m, "777"), part(cyc, [nov], {X}, x, "888")) == (36_000, 64_000)      # .3 : .5333 = 36 : 64
    # 어느 계약에도 안 들어가는 묶음('제외')도 자기 몫을 가짐 — 계약 묶음 {M} + 제외 {X} 합 = 계정
    for i in range(2):
        assert abs(m[i] + x[i] - base.plan_shares()[i]) < 1e-12
    # 계약 하나에 전부 = 계정 그대로
    assert G.plan_parts(base, [{M, X}, set()], VP) == [base.plan_shares(), [0.0, 0.0]]
    # r×k 가 모두 0(M = 그 주기에 팔리나 직전 비용 0 · X = 안 팔림)인데 계정 몫이 있음 → 그 주기 판매 비율로(M 이 전부)
    dry = [cyc[0], *[(e, 0, t, k, 100) for e, _m, t, k, _a in cyc[1:]]]
    all_m = ("2026-11-02", "2026-11-08", 100, 100)
    b2, d2, _l = whole(dry, [all_m])
    assert round(d2["예정"][LOGI]) == 100_000
    m2, x2 = G.plan_parts(b2, [{M}, {X}], VP)
    assert (part(dry, [all_m], {M}, m2, "777"), part(dry, [all_m], {X}, x2, "888")) == (100_000, 0)
    # 판매분석이 없어 계정도 비율을 못 냄 = 묶음도 못 냄(전 기간 비율 + '확인 필요' 그대로) · 예정 줄 없음 = 나눌 것 없음(None)
    b3, _d, _l = whole([], [])
    assert G.plan_parts(b3, [{M}, {X}], VP) == [[None, None], [None, None]] and "확인 필요" in b3.cfs_why[0], b3.cfs_why
    b4, _d, _l = _t130_account([], by, {}, mpids={M, X}, vids=("777", "888"))
    assert G.plan_parts(b4, [{M}, {X}], VP) == [None, None]
    print("test_t179_plan_parts OK")


def test_d342_deduction_window_2026() -> None:
    """D-342: 공제 관리 몫(광고·밀크런 등)을 나눌 자료 창 시작 = max(관리 시작 달, 2026-01) · 밀크런 '시작 전달부터'(D-154)는 그 전달이
    2025 면 적용 안 함(안 (나)) · 관리 시작 표시(D-185)는 그대로. 실측 ljung0622(관리 시작 2025-10 · 2025 판매 줄 통째 빠짐 D-329):
    2025-10~12 관리 광고·밀크런이 '판매 0인 달'(D-186) 금액으로 2026 줄 공제 위에 통째 더해지면 안 됨 · 관리 밀크런 = 2026-01 이후 밀크런의 관리 몫."""
    from collections import Counter
    from types import SimpleNamespace

    from coupang_analytics import settlement_statement_deduct as DED
    from coupang_analytics.settlement_statement_account import AD, LOGI, MILK
    a = DED.Account.__new__(DED.Account)
    a.ctx, a.acct = SimpleNamespace(base=Path(tempfile.gettempdir()), led=_Led([]), cost_opts={}), "가-x1"
    a.vids, a.vid_name, a.mnames, a.marks, a.opt2pid = {"111"}, {}, set(), {}, {}
    a.start, a.fs, a.active, a.S = "2025-10", "2026-01", ["2026-01"], 0.5
    a.mset = {("로켓그로스", "2026-01"): (500.0, 1000.0)}
    parts = Counter({AD: 2_200.0, MILK: 600.0, LOGI: 1_000.0})                 # 2026 판매 줄 공제(2025 줄 = D-329 로 이미 빠짐)
    a.line_info = [("지급 완료", "로켓그로스", "2026-01", 10_000.0, 0.0, parts, ("x", "로켓그로스", "2026-02-10", "2026-01-01"))]
    a.deduct_lines = [(x[1], x[2], x[5]) for x in a.line_info]
    a.lines, a.aid = [], "x1"                                                # 지급 줄 원본 없음 = 물류비는 전 기간 비율(T-130 확인 필요)
    a.D, a.share, a.rates = Counter(parts), {}, {}
    a.by_m = {"2026-01": Counter({"logi": 1_000.0, "m_logi": 400.0})}        # 상품별 물류비 = 2026 만(D-328)
    a.v = {"inbound": [{"milkrunSeq": s, "skus": [{"vendorItemId": 111, "stowedQty": q1}, {"vendorItemId": 222, "stowedQty": q2}]}
                       for s, q1, q2 in (("M11", 1, 0), ("M12", 1, 0), ("M01", 1, 1))]}
    days = {"20251015": (1_000.0, 1.0), "20251115": (1_000.0, 1.0), "20251215": (1_000.0, 1.0), "20260115": (2_000.0, 0.5)}
    pa = [(d, 1, 111, c * r) for d, (c, r) in days.items()] + [(d, 1, 222, c * (1 - r)) for d, (c, r) in days.items()]
    bill = {(int(d), "1"): c for d, (c, _r) in days.items()}
    milk = {"202511": [("M11", 400.0)], "202512": [("M12", 500.0)], "202601": [("M01", 600.0)]}
    saved = DED.ad_files, DED.milk_rows
    DED.ad_files = lambda base, acct: (pa, bill, {d[:6] for d in days})
    DED.milk_rows = lambda base, acct, since="": [x for m, xs in sorted(milk.items()) if m >= since for x in xs]
    try:
        a._logi_comp()
        a._ads()
        a._milk()
    finally:
        DED.ad_files, DED.milk_rows = saved
    got = {k: round(a.share[k][0] * a.D[k]) for k in (AD, MILK, LOGI)}
    # 광고 = 2026-01 청구 2,000 × 관리 0.5 × 1.1 (2025-10~12 관리 3,300 안 더함) · 밀크런 = M01 600 × 0.5(2025-11·12 밀크런 = 2025 줄에서 공제 · 안 (나))
    assert got == {AD: 1_100, MILK: 300, LOGI: 400}, got
    assert a.rates[AD][0] == a.rates[MILK][0] == "2026-01", a.rates                 # 입금 나누기도 2026-01 판매 줄부터
    assert "관리 시작 2025-10" in a.share[AD][1], a.share[AD]                        # D-185 표시 그대로
    print("test_d342_deduction_window_2026 OK")


def test_d279_svc_estimate_row_and_d304_note() -> None:
    """D-279 ②: 쿠팡 예정 줄에 아직 안 붙은 이용료(규칙 잔액 · 우리 계산값) = 따로 '경고값' 줄 · 쿠팡 줄 몫 줄엔 경고 없음 · 합계 그대로.
    D-304: 3PM_매출채권 줄 설명 = 원문 값 + '이월'."""
    from collections import Counter

    import openpyxl

    from coupang_analytics import settlement_statement_book as BK
    from coupang_analytics import settlement_statement_sheets as SH
    from coupang_analytics.settlement_statement_account import PM3, SVC
    a = {"Dm": {SVC: 110_000.0 + 55_000.0, PM3: 20_000.0}, "sv": {"잔액 관리": 55_000.0},
         "st_settle": {"지급 완료": 1_000_000.0, "예정": 0.0, "보류": 0.0},
         "st_ded": {"지급 완료": Counter({SVC: 55_000.0, PM3: 20_000.0}), "예정": Counter({SVC: 55_000.0 + 55_000.0}), "보류": Counter()}}
    ded = [(SVC, 165_000), (PM3, 20_000)]
    tbl = SH._status_table(a, 1_000_000, ded)
    rows = {label: (c, total) for label, c, total in tbl}
    assert rows[SVC] == ({"지급 완료": -55_000, "보류": 0, "예정": -55_000}, -110_000), rows[SVC]      # 쿠팡 줄 몫(완료 + 예정 줄)
    assert rows[SH.SVC_EST] == ({"지급 완료": 0, "보류": 0, "예정": -55_000}, -55_000), rows          # 규칙 잔액 = 예정만
    assert sum(t for _l, _c, t in tbl[1:]) == -185_000, tbl                                             # 공제 합 그대로
    assert "D-279 ②" in SH.SVC_EST and "경고값" in SH.SVC_EST
    assert "이월" in SH.NOTES[PM3] and "D-304" in SH.NOTES[PM3] and "경고값" not in SH.NOTES[SVC]
    ws = openpyxl.Workbook().active
    v = {"tbl": tbl, "cost": 185_000, "fast": 0, "보류": 0, "지급 완료": 925_000, "예정": -110_000, "pay": 815_000, "settle": 1_000_000}
    share = {SVC: (110_000 / 165_000, "", "쿠팡 자료 비율"), PM3: (1.0, "", "쿠팡 자료")}
    BK._blocks_fg(ws, 1, {"D": {SVC: 165_000.0, PM3: 20_000.0}, "share": share}, v, [], "")
    notes = {ws.cell(r, 2).value: str(ws.cell(r, 6).value) for r in range(1, ws.max_row + 1)}
    assert "D-279 ②" in notes[SH.SVC_EST] and "경고값" in notes[SH.SVC_EST], notes
    assert "경고값" not in notes[SVC] and "이월" in notes[PM3], notes
    print("test_d279_svc_estimate_row_and_d304_note OK")


def test_formula23_late_final_round_flagged() -> None:
    """산식 23(정산차감 = 매출내역 F) 남은 차이 — 매출내역 deductionAmount = apAmount − finalPaidAmount(운용 사본 output44 검증자료
    258/258줄 · 독립 공제 값이 아님). seankim137 2026-09 +230,722 = 그 달 정산대상 769,074 − 받은 70% 3회차 538,352 = 받지 못한 최종액(30%)
    회차(쿠팡 정산 달력 '9월 최종액 정산' 2026-11-02 · 마지막 조회 10-30 뒤 로그인 막힘). 장부는 이 몫을 '30% 줄 생성 전' 예정으로 둠 →
    달력 정산일이 기준일 이하면 '확인 필요 — 사유'로 드러냄(금액은 그대로 · 숨기지 않음 · 지급·공제 추정 없음).
    기대값 = 위 실측 숫자 손 계산(코드에서 뽑지 않음)."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_consignor_month_dep as DEP
    from coupang_analytics import settlement_statement_account as SA
    cal = [{"title": "9월 최종액 정산", "start": "2026-11-02 00:00:00", "transactionCycleCode": "R",
            "recognitionFrom": "2026-09-01", "recognitionTo": "2026-09-30"},
           {"title": "11월 최종액 정산", "start": "2027-01-04 00:00:00", "transactionCycleCode": "R",
            "recognitionFrom": "2026-11-01", "recognitionTo": "2026-11-30"},
           {"title": "[주정산]\n09/21 ~ 09/27", "start": "2026-10-22 00:00:00", "transactionCycleCode": "W",
            "recognitionFrom": "2026-09-21", "recognitionTo": "2026-09-27"}]
    v = {"수집일": "2026-10-30", "calendar": cal}
    gen = {("윙", "2026-09"): 769_074.0 - 538_352.0, ("윙", "2026-11"): 5_000.0, ("로켓그로스", "2026-09"): 100.0}
    notes = SA.late_final_notes(gen, v, "2026-11-24")
    assert len(notes) == 1 and notes[0].startswith("확인 필요"), notes
    assert all(s in notes[0] for s in ("윙 2026-09", "2026-11-02", "230,722", "2026-10-30")), notes
    assert SA.late_final_notes(gen, v, "2026-11-01") == []                     # 정산일 전 = 정상 예정
    assert SA.late_final_notes(gen, {"수집일": "2026-10-30"}, "2026-11-24") == []  # 달력 없음 = 날짜를 지어내지 않음
    assert SA.late_final_notes(gen, v, "2026-11-24", "2026-11") == []           # 달 지정 = 그 달만
    # 새 위탁정산서(날짜별 입금) — 금액은 그대로 '(지급일 미정) 예정' · 판정 글에 사유 한 줄
    st = SimpleNamespace(m="2026-09", basis="2026-11-24", d={"line_info": [], "L_gen": gen, "v": v},
                         settle_by_ch={"윙": {}, "로켓그로스": {}}, chk=[], j=[], pend_check=[], ad_check=[])
    items = DEP._pay_items(st, {"윙": 0.5, "로켓그로스": 0.0})
    assert [(k[0], s, round(a)) for k, s, a in items] == [(DEP.NO_DATE, "예정", 115_361), (DEP.NO_DATE, "예정", 0)], items
    assert st.j == notes, st.j
    print("test_formula23_late_final_round_flagged OK")


def test_t176_hold_release_flagged() -> None:
    """21 보류 해제(T-176 ① · 통제 11-24 D-288 · 추정 금지): 차이 0 후보가 하나로 안 정해짐(T-175 후보 대조 표) → 보류 해제 줄(pendingAmount)이
    있는 판매 달 = 금액 그대로(해제액 안 더함) + '확인 필요 — 보류 해제 규칙 미확정(해제 n건 · 합 금액)' + 상태 '확인 필요'.
    기대값 = 운용 사본 output44 실측 줄 손 계산(코드에서 뽑지 않음): roum0502 10-20 해제 5줄(기간 08-16 277,218·272,651 · 08-23 451,452 ·
    09-13 757,462 · 09-20 1,192,946 · 모두 DONE) · ski1121 3월 해제 2줄(05-12 보류 상태 03-25 1,805,804 · 06-16 지급 완료 03-14 1,805,804)."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_consignor_month_dep as DEP
    from coupang_analytics import settlement_consignor_month_out as OUT

    def rel(st_, ym, a):                                   # 보류 해제 줄 = 정산금액 0 · 보류 해제액 = pendingAmount
        return (st_, "윙", ym, 0.0, float(a), {}, ["윙", "윙", "2026-10-20", f"{ym}-16", f"{ym}-16", "", st_])
    roum = [rel("지급 완료", "2026-08", 277_218), rel("지급 완료", "2026-08", 272_651), rel("지급 완료", "2026-08", 451_452),
            rel("지급 완료", "2026-09", 757_462), rel("지급 완료", "2026-09", 1_192_946),
            ("지급 완료", "윙", "2026-09", 2_487_143.0, 0.0, {}, ["윙", "윙", "2026-10-15", "2026-09-01", "2026-09-07", "", "지급 완료"]),
            ("지급 완료", "로켓그로스", "2026-09", 10.0, 5.0, {}, ["로켓그로스"] * 7)]        # 로켓그로스 = 윙 보류 해제 아님
    n9 = DEP.hold_release_notes(roum, "2026-09")
    assert len(n9) == 1 and n9[0].startswith("확인 필요 — 보류 해제 규칙 미확정(해제 2건 · 합 1,950,408원 · 지급 완료 2건 1,950,408원)"), n9
    assert "해제 3건 · 합 1,001,321원" in DEP.hold_release_notes(roum, "2026-08")[0]
    assert DEP.hold_release_notes(roum, "2026-10") == []                                   # 해제 줄 없는 달 = 문장 없음
    ski = [rel("보류", "2026-03", 1_805_804), rel("지급 완료", "2026-03", 1_805_804)]
    assert "해제 2건 · 합 3,611,608원 · 지급 완료 1건 1,805,804원 · 보류 1건 1,805,804원" in DEP.hold_release_notes(ski, "2026-03")[0]
    # 금액 그대로: 날짜별 입금 항목 = 정산금액 × 비율만(해제액 0 더함) · 판정 글에 사유 · 상태 '확인 필요'(정산 예정 포함이 먼저)
    st = SimpleNamespace(m="2026-09", basis="2026-11-24", d={"line_info": roum, "L_gen": {}, "v": {}},
                         settle_by_ch={"윙": {}, "로켓그로스": {}}, chk=[], j=[], pend_check=[], ad_check=[])
    items = DEP._pay_items(st, {"윙": 1.0, "로켓그로스": 0.0})
    assert round(sum(a for _k, _s, a in items)) == 2_487_143 and st.hold == n9 and st.j == n9, (items, st.j)
    assert OUT.month_status(False, st.late + st.hold) == "확인 필요" and OUT.month_status(True, st.hold) == "정산 예정 포함"
    txt = OUT._judge_status(st, {"status": "확인 필요"})
    assert "보류 해제" in txt and "최종액" not in txt, txt
    print("test_t176_hold_release_flagged OK")


def test_formula23_status_check_when_final_round_missing() -> None:
    """통제 세션 11-24 판단(D-288 · 추정 금지 CURRENT_RULES 13절): 정산일 지난 최종액 회차 지급 줄이 없는 달 = 정산서 상태 '확인 필요'(금액 그대로).
    정산 예정분이 있는 달 = '정산 예정 포함' 유지(그리기 검산 = 상태 ↔ 확정 전 금액 · settlement_consignor_gsheet 레인 B) · 사유는 판정 글에 그대로."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_consignor_month_out as OUT
    late = ["확인 필요 — 윙 2026-09 최종액(30%) 회차 지급 줄 없음"]
    assert OUT.month_status(False, late) == "확인 필요"
    assert OUT.month_status(False, []) == "확정"
    assert OUT.month_status(True, late) == "정산 예정 포함" == OUT.month_status(True, [])
    st = SimpleNamespace(m="2026-09", basis="2026-11-24", late=late, hold=[], pend_check=[], ad_check=[])
    txt = OUT._judge_status(st, {"status": "확인 필요"})
    assert "상태 '확인 필요'" in txt and "최종액" in txt and "확정" not in txt.split("—")[0], txt
    print("test_formula23_status_check_when_final_round_missing OK")


# ── 계정별 격리(D-399 계획 설계 5 · 소유자 11-24 '성공 계정만 생성') — 계산은 가짜(경계만) · 반복·보고·파일만 봄 ──
class _Patch:
    """모듈 속성 잠깐 바꾸기(끝나면 되돌림)."""

    def __init__(self, *items):
        self.items, self.old = items, []

    def __enter__(self):
        for mod, name, val in self.items:
            self.old.append((mod, name, getattr(mod, name)))
            setattr(mod, name, val)
        return self

    def __exit__(self, *exc):
        for mod, name, val in reversed(self.old):
            setattr(mod, name, val)


def fake_statement_layer(out: Path, accts: list[str], bad: set, none: frozenset | set = frozenset()):
    """settlement_statements 의 계산 경계(CTX.load·account·shown·summary_row·book·summary_book)를 가짜로 — 반환 = _Patch."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_statement_context as CTX
    from coupang_analytics import settlement_statements as ST

    def account(ctx, acct):
        aid = acct.rsplit("-", 1)[-1]
        if aid in bad:
            raise KeyError(f"합성 오류 {aid}")
        return {"aid": aid, "info": {"사업자": f"상회{aid}", "대표자": "합성"}, "mpids": set() if aid in none else {"1"},
                "scope": "계약 종료(관리대장에 계정 없음)" if aid in none else "관리대장 상품", "ship_stats": 0,
                "ship": {"관리": (0, 0), "제외": (0, 0), "확인 필요": (0, 0)}}

    def row(a, v):
        return [a["info"]["사업자"], "합성", a["aid"], a["scope"], *([0] * 10), "일치", ""]

    def book(ctx, a, dest):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(f"정산서 {a['aid']}", encoding="utf-8")

    def summary_book(ctx, res, skipped):
        p = ctx.out / "전체_합성.xlsx"
        p.write_text(f"{len(res)}/{len(skipped)}", encoding="utf-8")
        return p

    ctx = SimpleNamespace(accts=accts, out=out, issued="2026-11-24", basis="2026-11-24")
    return _Patch((CTX, "load", lambda a, rows=None: ctx), (ST, "account", account), (ST, "shown", lambda a: {}), (ST, "summary_row", row),
                  (ST, "book", book), (ST, "summary_book", summary_book))


def touch_inputs(inp: Path) -> None:
    from coupang_analytics import settlement_statement_context as CTX
    inp.mkdir(parents=True, exist_ok=True)
    for n in CTX.REQUIRED:
        (inp / n).write_text("", encoding="utf-8")


def test_account_isolation() -> None:
    import contextlib
    import io

    from coupang_analytics import settlement_statement_context as CTX
    from coupang_analytics import settlement_statements as ST
    accts = ["가-상회-a1", "나-상회-b2", "다-상회-c3", "라-상회-d4"]
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        touch_inputs(base / "입력")
        args = CTX.StatementArgs(out=base / "출력", managed_output=base, settle_dir=base, stats=base / "x.xlsx", basis="2026-11-24",
                                 inputs=base / "입력", issued="2026-11-24")
        buf = io.StringIO()
        with fake_statement_layer(args.out, accts, bad={"b2"}, none={"c3"}), contextlib.redirect_stdout(buf):
            got = ST.run(args, skip=("d4",))
        assert got["made_ids"] == ["a1"], got                       # b2 예외 = 그 계정만 · d4 = 건너뜀 · c3 = 계약 종료(정산서 없음 D-427)
        assert [x[0] for x in got["failed"]] == ["b2"] and "합성 오류 b2" in got["failed"][0][1], got
        assert got["none"] == [("c3", "계약 종료(관리대장에 계정 없음)")] and got["made"] == 1 and got["skipped"] == 1, got
        names = sorted(Path(f).name for f in got["files"])
        assert names == ["전체_합성.xlsx", "정산서_상회a1_합성_a1_관리상품.xlsx"], names
        assert (args.out / "정산서_상회a1_합성_a1_관리상품.xlsx").is_file() and not list(args.out.glob("*b2*")), list(args.out.iterdir())
        assert "❌ 정산서 못 만듦 b2" in buf.getvalue(), buf.getvalue()
    print("test_account_isolation OK")


def test_d271_fixed_fee_old() -> None:
    """D-271(소유자 11-17 "등록 상품 비율로 하자." · 등록상품 ID 개수 · 판매중지 포함 · 판매 비중과 비교 안 함): 옛 위탁정산서도
    판매자서비스이용료(17)·비즈니스 인사이트(74) 관리 몫 = 쿠팡 공제 × (관리 등록상품 수 ÷ 등록상품 수) · 관리 시작 전 달 줄 = 0 ·
    로켓그로스 BI 는 추가공제의 '기타 공제'에서 따로 뗌(합 그대로) · D-161 규칙 잔액(쿠팡 줄 없음) = 공제 예정 그대로(관리 몫 = 등록 비율)."""
    from collections import Counter
    from types import SimpleNamespace

    from coupang_analytics.settlement_statement_account import BI, ETC, SVC, deductions
    from coupang_analytics.settlement_statement_deduct import Account
    _pay, _rel, parts = deductions({"채널": "로켓그로스", "totalPayableAmount": 100_000, "totalAdditionalDeductionAmount": 40_000,
                                    "totalBusinessInsightsDeductionAmount": 30_000})
    assert (parts[BI], parts[ETC], sum(parts.values())) == (30_000, 10_000, 40_000), parts
    inv = {p: {"created": "2026-01-01", "name": p, "types": {v: "판매중"}} for p, v in (("P1", "V1"), ("P2", "V2"), ("P3", "V3"), ("P4", "V4"))}
    a = Account.__new__(Account)
    a.ctx = SimpleNamespace(inv={"x1": inv}, basis="2026-11-15")
    a.aid, a.start, a.active, a.fs = "x1", "2026-02", ["2026-02"], "2026-02"
    a.mpids, a.is_mv = {"P1"}, lambda v: v == "V2"            # 관리 = P1(목록) · P2(옵션 관리) → 2/4
    lines = [("윙", "2026-01", Counter({SVC: 55_000})), ("윙", "2026-10", Counter({SVC: 55_000})),
             ("로켓그로스", "2026-10", Counter({BI: 30_000}))]
    a.line_info = [("지급 완료", ch, ym, 0.0, 0.0, pt, None) for ch, ym, pt in lines]
    a.deduct_lines = lines
    a.D = Counter({SVC: 110_000, BI: 30_000})
    a.rates, a.share = {}, {}
    a.wconf, a.v = {"2026-10": (1_200_000.0, 0.0, 0.0)}, {"purchase": {}}
    a._svc()
    assert round(a.D[SVC] * a.share[SVC][0]) == 27_500, a.share[SVC]     # 관리 시작(2026-02) 전 2026-01 줄 0 + 2026-10 55,000 × 2/4
    assert a.sv["잔액 관리"] == 0 and "D-271" in a.share[SVC][1], a.sv   # 10월 부과 55,000 = 쿠팡이 이미 뺌
    assert round(a.fixed_fee(BI)) == 15_000 and a.share[BI][2] == "등록 상품 비율", a.share[BI]
    a.D, a.rates, a.share = Counter(), {}, {}                    # 쿠팡 줄 없음 → 규칙 부과 55,000 = 공제 예정 · 관리 몫 = 2/4
    a._svc()
    assert (a.sv["잔액 전체"], a.sv["잔액 관리"]) == (55_000, 27_500), a.sv


def test_t198_fixed_fee_month_old() -> None:
    """T-198 ③ D-271('그 달에 등록돼 있던 상품'): 옛 위탁정산서 계정 정액 관리 몫 = 줄 판매 달 말일까지 등록 상품 비율(달마다) · 정산 기준일 뒤에 새로 등록한
    상품이 지난 달 비율을 바꾸지 않음. 기대값 = output48 nicoable(2026-11-26 등록 관리 상품 1개 → 5월 10/17 · 11월 11/18)."""
    from collections import Counter
    from types import SimpleNamespace

    from coupang_analytics.settlement_statement_account import BI, SVC
    from coupang_analytics.settlement_statement_deduct import Account
    inv = {f"P{i:02d}": {"created": "2026-03-02", "name": f"P{i}", "types": {f"V{i:02d}": "NORMAL"}} for i in range(17)}
    inv["P17"] = {"created": "2026-11-26", "name": "새", "types": {"V17": "RFM"}}
    a = Account.__new__(Account)
    a.ctx = SimpleNamespace(inv={"x1": inv}, basis="2026-11-27")
    a.aid, a.start, a.active, a.fs = "x1", "2026-01", ["2026-01"], "2026-01"
    a.mpids, a.is_mv = {f"P{i:02d}" for i in range(10)} | {"P17"}, lambda v: False
    lines = [("윙", "2026-05", Counter({SVC: 55_000})), ("윙", "2026-11", Counter({SVC: 55_000})), ("로켓그로스", "2026-05", Counter({BI: 17_000}))]
    a.line_info = [("지급 완료", ch, ym, 0.0, 0.0, pt, None) for ch, ym, pt in lines]
    a.deduct_lines = lines
    a.D, a.rates, a.share = Counter({SVC: 110_000, BI: 17_000}), {}, {}
    assert round(a.fixed_fee(SVC)) == round(55_000 * 10 / 17 + 55_000 * 11 / 18), a.share[SVC]
    assert "10/17(2026-05) · 11/18(2026-11)" in a.share[SVC][1], a.share[SVC]
    assert round(a.fixed_fee(BI)) == 10_000, a.share[BI]
    assert a.reg_count() == (11, 18) and a.reg_count("2026-05") == (10, 17)
    print("test_t198_fixed_fee_month_old OK")


def test_t175_saver_and_forecast_detail() -> None:
    """T-175 ② D-271(소유자 11-17 "등록 상품 비율로 하자." · 3종 = 판매자서비스이용료·세이버 구독료·비즈니스 인사이트): 옛 위탁정산서
    세이버 구독료도 '기타 공제'에서 떼고 관리 몫 = 등록 비율. 실측 = output44 gyi0101 로켓그로스 2026-03-05 줄(기간 01-26~31 ·
    추가공제 2,587,570 = 광고 271,619 + 빠른정산 2,207,051 + 세이버 108,900 · 고치기 전 기타 공제 108,900).
    ③ 예정 기록 = RG_DETAIL 8칸 저장(output44 예정 RG 29,709줄 중 0) · 옛 기록 = '확인 필요'(0 으로 숨기지 않음)."""
    from collections import Counter
    from datetime import date
    from types import SimpleNamespace

    from coupang_analytics import settlement_forecast as FC
    from coupang_analytics.settlement_statement_account import ETC, SAVER, deductions
    from coupang_analytics.settlement_statement_deduct import Account
    raw = {"채널": "로켓그로스", "totalPayableAmount": 3_110_470, "totalAdditionalDeductionAmount": 2_587_570.0,
           "totalAdSalesDeductionAmount": 271_619.0, "totalArFactoringDeductionAmount": 2_207_051.0,
           "totalSubscriptionFeeDeductionAmount": 108_900.0, "totalBusinessInsightsDeductionAmount": 0, "totalCoupangLiveDeductionAmount": 0,
           "totalPostPurchaseDeductionAmount": 0, "totalSalesAdjustment": 0, "subscriptionFeeOffsetYearMonthBreakdown": {"2026-01": 108_900.0}}
    _pay, _rel, parts = deductions(raw)
    assert (parts[SAVER], parts[ETC], sum(parts.values())) == (108_900, 0, 2_587_570), parts
    inv = {p: {"created": "2026-01-01", "name": p, "types": {v: "판매중"}} for p, v in (("P1", "V1"), ("P2", "V2"), ("P3", "V3"), ("P4", "V4"))}
    a = Account.__new__(Account)
    a.ctx = SimpleNamespace(inv={"x1": inv}, basis="2026-11-15")
    a.aid, a.start, a.active, a.fs = "x1", "2026-01", ["2026-01"], "2026-01"
    a.mpids, a.is_mv = {"P1"}, lambda v: v == "V2"            # 관리 2/4
    a.deduct_lines = [("로켓그로스", "2026-01", Counter({SAVER: 108_900}))]
    a.line_info = [("지급 완료", ch, ym, 0.0, 0.0, pt, None) for ch, ym, pt in a.deduct_lines]
    a.D, a.rates, a.share = Counter({SAVER: 108_900}), {}, {}
    assert round(a.fixed_fee(SAVER)) == 54_450 and a.share[SAVER][2] == "등록 상품 비율", a.share[SAVER]
    fut = {**{k: v for k, v in raw.items() if k != "채널"}, "정산일": "2026-12-01", "기간 시작": "2026-11-10", "기간 끝": "2026-11-16",
           "지급비율": 70, "최종지급액": 522_900, "지급상태": "예정"}
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / FC.FORECAST_FILE
        FC.record(f, "x-y-gyi0101", "로켓그로스", [fut], date(2026, 11, 24))
        got = FC.load(f)[0]
    assert all(k in got for k in FC.RG_DETAIL if k in fut) and got["subscriptionFeeOffsetYearMonthBreakdown"] == {"2026-01": 108_900.0}, sorted(got)
    assert not FC.old_record(got)
    old = {k: v for k, v in got.items() if k not in FC.RG_DETAIL}           # 옛 기록(T-175 전) = 칸 없음
    assert FC.old_record(old) and not FC.old_record(raw)                     # 쿠팡 원문 줄(수집일 없음) = 옛 기록 아님
    assert deductions(old, False)[2][ETC] == 108_900                         # 옛 기록 = 기타 공제에 남음 → '확인 필요' 사유로
    print("test_t175_saver_and_forecast_detail OK")


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    test_account_isolation()
    test_d342_deduction_window_2026()
    test_d279_svc_estimate_row_and_d304_note()
    test_d271_fixed_fee_old()
    test_t198_fixed_fee_month_old()
    test_t175_saver_and_forecast_detail()
    test_d312_fast_used()
    test_d312_own_deduction()
    test_t125_forecast_keeps_own_cols()
    test_d304_wing_negative_round()
    test_d319_scheduled_negative_kept()
    test_d308_additional_round()
    test_d305_watch_warning()
    test_cost_only_scope()
    test_managed_alloc()
    test_settlement_ledger()
    test_d329_sale_2025_excluded()
    test_t196_subject_line_not_hold()
    test_t196_month_start_gap_day_sales()
    test_d328_product_rows_2025_excluded()
    test_d391_unknown_ship_same_month_wing_ratio()
    test_additional_pay()
    test_migration_inputs()
    test_t142_inventory_old_pages_ignored()
    test_managed_scope()
    test_scope_priority()
    test_t189_ledger_scope()
    test_t189_no_contract_cut()
    test_scope_judge()
    test_status_split_pending_rest()
    test_t130_cfs_periods()
    test_t130_cfs_lines()
    test_t130_plan_lines()
    test_t179_plan_parts()
    test_formula23_late_final_round_flagged()
    test_t176_hold_release_flagged()
    test_formula23_status_check_when_final_round_missing()
    print("✅ 위탁정산서 계산 규칙 시험 3종 + 이관 입구 + 관리 상품 범위 통과")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
