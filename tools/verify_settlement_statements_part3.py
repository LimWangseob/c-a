"""위탁정산서 계산 규칙 검증 — test_t130_cfs_lines ~ test_t175_saver_and_forecast_detail (12개).

verify_settlement_statements_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_settlement_statements_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_statements_common import _Led, _cfs_row, _sales, _t130_account, _wk  # noqa: E402

import tempfile
from pathlib import Path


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


def test_t222_hold_release_pairs() -> None:
    """21 보류 해제(T-176 → D-477 T-222): 해제 줄과 짝 맞은 '지급 줄 보류형' 보류 = 확인 필요 없음 · 입금 = 해제 날 지급 완료 · 금액 그대로(해제액 안 더함 ·
    이중 계상 없음) · 짝 없는 해제(공제형 보류·압류) = '확인 필요 — 보류 해제 짝 없음' 그대로. 기대값 = 쿠팡지급내역 원문 줄 손으로 옮김(12-24 전 계정 판독 ·
    코드에서 뽑지 않음): roum0502 10-20 해제 5줄 중 4줄 짝(277,218·272,651·451,452·757,462) · 1,192,946 = 09-14~20 줄 공제 '보류해제지급'(공제형) ·
    fe3276 11-13 해제 4줄 전부 짝(같은 금액 261,724 두 줄 = 기간으로 나뉨) · 해제 줄 공제로 0 지급(ski1121 채권추심)·해제 줄 자체 보류 = 짝 없음."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_consignor_month_dep as DEP
    from coupang_analytics import settlement_consignor_month_out as OUT
    from coupang_analytics import settlement_ledger as SL

    def hold(day, s, e, pct, pay, ded):                   # 판매 회차 보류 줄(장부 줄 10칸)
        return ("보류", "윙", s[:7], float(pay), 0.0, {}, ["a", "윙", day, s, e, pct, "보류", pay, ded, pay - ded])

    def rel(day, end, amt, stt="지급 완료", ded=0):       # 보류 해제 줄 = 정산금액 0 · 해제액 = pendingAmount
        return (stt, "윙", end[:7], 0.0, float(amt), {}, ["a", "윙", day, end, end, 100, stt + SL.REL_LABEL, amt, ded, amt - ded])
    roum = [hold("2026-09-07", "2026-08-10", "2026-08-16", 70, 290_383, 13_165), hold("2026-09-11", "2026-08-17", "2026-08-23", 70, 474_136, 22_684),
            hold("2026-09-18", "2026-08-24", "2026-08-30", 70, 99_498, 99_498), hold("2026-10-01", "2026-08-10", "2026-08-31", 30, 380_484, 107_833),
            hold("2026-10-07", "2026-09-07", "2026-09-13", 70, 986_425, 228_963), hold("2026-10-15", "2026-09-14", "2026-09-20", 70, 1_409_023, 1_409_023),
            rel("2026-10-20", "2026-08-16", 277_218), rel("2026-10-20", "2026-08-16", 272_651), rel("2026-10-20", "2026-08-23", 451_452),
            rel("2026-10-20", "2026-09-13", 757_462), rel("2026-10-20", "2026-09-20", 1_192_946),
            ("지급 완료", "로켓그로스", "2026-09", 10.0, 5.0, {}, ["a", "로켓그로스", "2026-10-20", "2026-09-01", "2026-09-07", 70, "지급 완료", 15, 0, 15])]
    assert SL.release_pairs([x[6] for x in roum]) == {0: 6, 3: 7, 1: 8, 4: 9}
    moves, done = DEP.release_moves(roum)
    assert done == {6, 7, 8, 9} and set(moves.values()) == {"2026-10-20"} and len(moves) == 4, moves
    assert DEP.hold_release_notes(roum, "2026-08", done) == []
    n9 = DEP.hold_release_notes(roum, "2026-09", done)
    assert len(n9) == 1 and n9[0].startswith("확인 필요 — 보류 해제 짝 없음(공제형 보류·압류 등 · 해제 1건 · 합 1,192,946원 · 지급 완료 1건"), n9
    assert "해제 3건 · 합 1,001,321원" in DEP.hold_release_notes(roum, "2026-08")[0]              # 짝 모름(옛 동작) = 8월 해제 3줄 전부
    fe = [hold("2026-10-07", "2026-09-07", "2026-09-13", 70, 261_724, 0), hold("2026-10-20", "2026-09-21", "2026-09-27", 70, 523_448, 0),
          hold("2026-10-30", "2026-10-05", "2026-10-11", 70, 261_724, 0), hold("2026-11-02", "2026-09-07", "2026-09-27", 30, 336_501, 55_000),
          rel("2026-11-13", "2026-09-13", 261_724), rel("2026-11-13", "2026-09-27", 523_448), rel("2026-11-13", "2026-09-27", 281_501),
          rel("2026-11-13", "2026-10-11", 261_724)]
    assert SL.release_pairs([x[6] for x in fe]) == {0: 4, 1: 5, 3: 6, 2: 7}
    assert DEP.hold_release_notes(fe, "2026-09", DEP.release_moves(fe)[1]) == []
    seized = [hold("2026-04-24", "2026-04-01", "2026-04-30", 70, 247_097, 0), rel("2026-05-04", "2026-04-29", 247_097, ded=247_097),
              rel("2026-05-12", "2026-04-29", 247_097, "보류")]       # 해제 줄 공제(채권추심) 0 지급 · 해제 줄 자체 보류 = 짝 없음
    assert SL.release_pairs([x[6] for x in seized]) == {}
    # 금액 그대로 · 입금 = 해제 날 지급 완료 · 상태 확정(짝 없는 해제가 남은 달 = 확인 필요)
    st = SimpleNamespace(m="2026-08", basis="2026-11-24", d={"line_info": roum, "L_gen": {}, "v": {}},
                         settle_by_ch={"윙": {}, "로켓그로스": {}}, chk=[], j=[], pend_check=[], ad_check=[], pre_line=lambda row: False)
    items = DEP._pay_items(st, {"윙": 1.0, "로켓그로스": 0.0})
    assert round(sum(a for _k, _s, a in items)) == 290_383 + 474_136 + 99_498 + 380_484 and st.hold == [], (items, st.j)
    k1 = ("2026-09-07", "2026-08-10", "2026-08-16", "윙", 70)
    assert DEP._at(st, k1, "보류") == ("2026-10-20", "지급 완료") and DEP._at(st, k1, "지급 완료") == ("2026-09-07", "지급 완료")
    assert DEP._at(st, ("2026-09-18", "2026-08-24", "2026-08-30", "윙", 70), "보류") == ("2026-09-18", "보류")    # 최종 0 = 해제 없음
    assert len(st.j) == 1 and st.j[0].startswith("보류 해제 짝 3줄(D-477)"), st.j
    assert OUT.month_status(False, st.late + st.hold) == "확정"
    st9 = SimpleNamespace(**{**vars(st), "m": "2026-09", "j": [], "chk": []})
    DEP._pay_items(st9, {"윙": 1.0, "로켓그로스": 0.0})
    assert st9.hold == n9 and OUT.month_status(False, st9.late + st9.hold) == "확인 필요" and OUT.month_status(True, st9.hold) == "정산 예정 포함"
    txt = OUT._judge_status(st9, {"status": "확인 필요"})
    assert "짝이 안 맞음" in txt and "최종액" not in txt, txt
    print("test_t222_hold_release_pairs OK")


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

    def summary_book(ctx, res, skipped, inner=None):
        p = ctx.out / "전체_합성.xlsx"
        p.write_text(f"{len(res)}/{len(skipped)}", encoding="utf-8")
        return p

    ctx = SimpleNamespace(accts=accts, out=out, issued="2026-11-24", basis="2026-11-24", cstart={}, cstart_notes=[])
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
        acc = base / "출력2" / "_내부_계정별"                          # D-470: 계정별 폴더 따로 = 계정별만 그 폴더 · 전체 = 결과 폴더
        args2 = CTX.StatementArgs(out=base / "출력2", managed_output=base, settle_dir=base, stats=base / "x.xlsx", basis="2026-11-24",
                                  inputs=base / "입력", issued="2026-11-24")
        with fake_statement_layer(args2.out, accts, bad=set()), contextlib.redirect_stdout(io.StringIO()):
            got2 = ST.run(args2, accounts_dir=acc)
        assert sorted(p.name for p in args2.out.iterdir() if p.is_file()) == ["전체_합성.xlsx"], list(args2.out.iterdir())
        assert sorted(p.name for p in acc.iterdir()) == [f"정산서_상회{x}_합성_{x}_관리상품.xlsx" for x in ("a1", "b2", "c3", "d4")], got2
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
