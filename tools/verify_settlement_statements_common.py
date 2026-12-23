"""위탁정산서 계산 규칙 검증 — 공통 준비(경로·가짜 객체·도우미).

verify_settlement_statements_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_settlement_statements_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from coupang_analytics import settlement_ledger as SL  # noqa: E402


# ── test_managed_alloc.py — managed_alloc 시험 — D-116 ② 배분 기준에서 도출(실측 값은 벅스 2026-10-26). ──
MV = {"95425233537", "95501572184", "95501565002"}           # 관리 옵션(벅스 J0058·보냉백)


def row(status, amount, kind="VENDOR_ITEM", order=1):
    return {"vendorId": "A01", "payDate": "2026-10-31", "orderId": order, "vendorItemId": 9, "requestStatusType": status,
            "finalRewardAmount": amount, "requestAmount": amount, "rewardType": kind}


# ── 관리 상품 범위(D-427) — ① 대장 상품(지금 + 예전에 있다가 지운 상품 · 기간 자르지 않음 D-223 ②) ② 같은 상품명 다른 VID(D-107 · 같은 계정만) ──
def _inv(created: str, **types) -> dict:
    return {"created": created, "name": f"상품{created}", "types": {k[1:]: t for k, t in types.items()}}


def _rg_line(**kw):
    base = dict.fromkeys(("totalAdSalesDeductionAmount", "totalMilkRunDeductionAmount", "totalArFactoringDeductionAmount",
                          "totalMerchantCashAdvanceDeductionAmount", "totalDebitCardDeductionAmount", "totalSalesAdjustment",
                          "totalFinalCfsFeeDeductionAmount", "totalCfsInventoryCompensationAmount"), 0)
    return {"채널": "로켓그로스", **base, **kw}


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
    a.daily = daily or {}                                          # 계정 자료 보기(D-471 · 계약일 없음 = 원본)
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
