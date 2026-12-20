"""정산 런타임 검증 — 공통 준비(경로·가짜 객체·도우미).

verify_settlement_runtime_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_settlement_runtime_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

D = date.fromisoformat
# 광고센터 일별 광고비 정산내역 화면이 실제로 보낸 질의(2026-11-17 · 공백 한 칸으로 줄임 · 근거 = 통제 세션 메모
# T82_getDailySettlement_화면질의_2026-11-17.md) — settlement_ads._DAILY 칸 이름은 여기 있는 것만 쓴다(짐작 금지).
AD_SCREEN_QUERY = (
    "mutation ($startDate: Int!, $endDate: Int!, $settlementDomain: SettlementDomain!, $reportType: SettlementReportType) { "
    "getDailySettlement( startDate: $startDate endDate: $endDate settlementDomain: $settlementDomain reportType: $reportType ) "
    "{ ...DailySettlement __typename } } fragment DailySettlement on DailySettlement { summary { total { vendorName "
    "deliveredAdcost deliveredAdcostAfterCap promotionAdjustment billableAdjustment billableAmount totalFinalAmount __typename } "
    "nonRod { domain deliveredAdcost deliveredAdcostAfterCap billableAmount promotionAdjustment billableAdjustment "
    "deliveredAdcostAdj deliveredAdcostAfterAdj vat totalFinalAmount __typename } rod { domain deliveredAdcost "
    "deliveredAdcostAfterCap billableAmount promotionAdjustment billableAdjustment deliveredAdcostAdj deliveredAdcostAfterAdj "
    "vat totalFinalAmount __typename } rocketGrowth { domain deliveredAdcost deliveredAdcostAfterCap billableAmount "
    "promotionAdjustment billableAdjustment deliveredAdcostAdj deliveredAdcostAfterAdj vat totalFinalAmount __typename } "
    "__typename } items { date type settlementDomain campaignId campaignName adType goalType deliveredAdcost "
    "deliveredAdcostAdj deliveredAdcostAfterAdj budgetAmount budgetType priorSpend deliveredAdcostAfterCap billableAmount "
    "promotionAdjustment billableAdjustment cumulativeMonthlyDeliveredAdcost monthlyCap priorMonthRollover createdBy "
    "ownership __typename } subtotals { nonRod { date domain deliveredAdcost deliveredAdcostAfterCap deliveredAdcostAdj "
    "deliveredAdcostAfterAdj billableAmount promotionAdjustment billableAdjustment vat totalFinalAmount taxCode __typename } "
    "rod { date domain deliveredAdcost deliveredAdcostAfterCap deliveredAdcostAdj deliveredAdcostAfterAdj billableAmount "
    "promotionAdjustment billableAdjustment vat totalFinalAmount taxCode __typename } rocketGrowth { date domain "
    "deliveredAdcost deliveredAdcostAfterCap deliveredAdcostAdj deliveredAdcostAfterAdj billableAmount promotionAdjustment "
    "billableAdjustment vat totalFinalAmount taxCode __typename } __typename } dailyInvoiceAgencyCampaignAdjustments { "
    "adjustmentType adjustmentAmount invoiceAgencyId campaignId __typename } __typename }")


def ok(msg):
    print(f"  ✔ {msg}")


def expect(exc, fn, what):
    try:
        fn()
    except exc:
        return
    raise AssertionError(f"{what} — {exc.__name__} 안 남")


def _fake_log(record=lambda *a, **k: None):
    """정산 실행 기록(RunLog) 가짜 — record 만 확인하고 받은 파일·남은 소급(D-168)은 버림."""
    from types import SimpleNamespace
    return SimpleNamespace(record=record, saved=lambda *a, **k: None, remaining=lambda *a, **k: None)


def _patched(obj_attrs: list, fn):
    """[(객체, 이름, 값)] 을 잠시 바꿔 fn() 실행 후 되돌림."""
    olds = [(o, n, getattr(o, n)) for o, n, _v in obj_attrs]
    try:
        for o, n, v in obj_attrs:
            setattr(o, n, v)
        return fn()
    finally:
        for o, n, v in olds:
            setattr(o, n, v)
