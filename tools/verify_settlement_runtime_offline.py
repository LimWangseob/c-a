"""정산 다운로드·검증 런타임 오프라인 검증 — 주소 응답 해석·실행 기록·감시 판단·계정 파일·상태 화면·차단/일시 오류
구분·검증 자료 수집·검증 시트·지급일 대조·계좌 입금·정산캘린더. verify_settlement_offline.py(계산·파싱 골든)에서 분리.

로그인·쿠팡 주소·공휴일 API 호출 없음(결정적·가짜 응답). 실패 시 AssertionError → exit 1. run_checks 게이트.

    python tools/verify_settlement_runtime_offline.py
"""

import verify_settlement_runtime_common  # noqa: F401  (경로·환경 준비)
import tempfile
from pathlib import Path
from verify_settlement_runtime_part1 import (  # noqa: E402
    p10_wing_api_parse, p11_runlog, p12_watch_decide, p13_accounts_file, p14_status_reader,
    p15_browser_closed_transient, p16_cost_by_product, p17_server_busy, p18_verify_collect, p19_verify_sheet,
    p20_rg_payout_dates)
from verify_settlement_runtime_part2 import (  # noqa: E402
    p21_bank_inflows, p22_paydates_verify, p23_calendar, p24_local_store, p25_app_launch, p26_parent_watch,
    p27_cycle, p27b_schedule_one_place, p28_wait_app_profile, p29_monthly_failed_comment, p30_manual_full_run)
from verify_settlement_runtime_part3 import (  # noqa: E402
    p31_keep_originals, p32_evidence_rules, p33_login_password_source, p34_forecast_accuracy,
    p35_amounts_from, p36_same_cycle_done, p37_accounts_from_registry, p38_wing_extra_settlement,
    p39_favorable_refund, p40_orphan_ship_returns, p41_ad_reports)
from verify_settlement_runtime_part4 import (  # noqa: E402
    p42_inbound, p43_collect_throttle_isolation, p44_adcenter_navigation, p45_ad_report_csv,
    p46_verify_keep_previous, p47_settle_sales_coupons, p48_ads_from_december, p49_rg_missing_costs,
    p50_verify_new_items, p54_result_summary)
from verify_settlement_runtime_part5 import (  # noqa: E402
    p51_regular_then_backfill, p52_settlement_docs, p53_vat_detail_requests, p55_rg_vendor_fallback,
    p56_one_failure_not_blocking)
from verify_settlement_runtime_part6 import (  # noqa: E402
    p57_backlog_all_accounts, p58_stats_keep_latest, p59_suspended_pending, p60_memory_floor_finally,
    p61_self_exit_when_taskkill_fails, p62_stats_separate_process, p63_own_chrome_sweep, p64_memory_log_line,
    p65_settlement_memory_lines, p66_openblas_one_thread, p67_manual_start)
from verify_settlement_runtime_part7 import (  # noqa: E402
    p68_evidence_auto, p69_ledger_presync, p70_error_retry_three)
from verify_settlement_runtime_part8 import (  # noqa: E402
    p71_wait_rest_open_to_transfer, p72_rest_pass_left_work_only, p73_evidence_reuse_batch_abort,
    p74_restart_rest_and_finish_now, p75_stale_fail_evidence_cleared)
from verify_settlement_runtime_part9 import (  # noqa: E402
    p76_bracket_account_files, p77_vat_budget_not_pending, p78_stats_skip_shared_verify_file,
    p79_evidence_order_least_recent_first, p80_vat_requested_stall_not_blocking,
    p81_evidence_popup_and_wallet_pages, p82_ads_failed_month_not_blocking_older, p83_evidence_cause_records)
from verify_settlement_runtime_part10 import (  # noqa: E402
    p84_bi_notices_all_closed, p85_adcenter_onboarding_is_none, p86_adcenter_unpaid_notice_closed,
    p87_ads_refetch_keeps_old_until_new, p88_refund_finished_months_only, p89_adcenter_no_account_not_failure,
    p90_promo_box_x_only, p91_login_command_otp_wait, p92_adcenter_visible_month_and_sales_note,
    p93_web_tools_complete)


def main():
    import settlement_dl_watch as WATCH
    WATCH._start_statements = lambda cycle, args: None   # 시험이 실제 정산서 배치(구글시트 쓰기 포함)를 띄우지 않게(D-399 · 띄우기 시험 = verify_statement_batch_offline)
    from coupang_analytics import login_pacer as LP    # 정산 로그인 차단 시험이 실 PC 공용 쉼 기록을 쓰지 않게(D-465)
    LP.use(LP.Pacer(Path(tempfile.mkdtemp(prefix="settle_login_pace_")) / "login_pace.json", sleep=lambda s: None))
    p10_wing_api_parse()
    p11_runlog()
    p12_watch_decide()
    p13_accounts_file()
    p14_status_reader()
    p15_browser_closed_transient()
    p16_cost_by_product()
    p17_server_busy()
    p18_verify_collect()
    p19_verify_sheet()
    p20_rg_payout_dates()
    p21_bank_inflows()
    p22_paydates_verify()
    p23_calendar()
    p24_local_store()
    p25_app_launch()
    p26_parent_watch()
    p27_cycle()
    p27b_schedule_one_place()
    p28_wait_app_profile()
    p29_monthly_failed_comment()
    p30_manual_full_run()
    p31_keep_originals()
    p32_evidence_rules()
    p33_login_password_source()
    p34_forecast_accuracy()
    p35_amounts_from()
    p36_same_cycle_done()
    p37_accounts_from_registry()
    p38_wing_extra_settlement()
    p39_favorable_refund()
    p40_orphan_ship_returns()
    p41_ad_reports()
    p42_inbound()
    p43_collect_throttle_isolation()
    p44_adcenter_navigation()
    p45_ad_report_csv()
    p46_verify_keep_previous()
    p47_settle_sales_coupons()
    p48_ads_from_december()
    p49_rg_missing_costs()
    p50_verify_new_items()
    p51_regular_then_backfill()
    p52_settlement_docs()
    p53_vat_detail_requests()
    p54_result_summary()
    p55_rg_vendor_fallback()
    p56_one_failure_not_blocking()
    p57_backlog_all_accounts()
    p58_stats_keep_latest()
    p59_suspended_pending()
    p60_memory_floor_finally()
    p61_self_exit_when_taskkill_fails()
    p62_stats_separate_process()
    p63_own_chrome_sweep()
    p64_memory_log_line()
    p65_settlement_memory_lines()
    p66_openblas_one_thread()
    p67_manual_start()
    p68_evidence_auto()
    p69_ledger_presync()
    p70_error_retry_three()
    p71_wait_rest_open_to_transfer()
    p72_rest_pass_left_work_only()
    p73_evidence_reuse_batch_abort()
    p74_restart_rest_and_finish_now()
    p75_stale_fail_evidence_cleared()
    p76_bracket_account_files()
    p77_vat_budget_not_pending()
    p78_stats_skip_shared_verify_file()
    p79_evidence_order_least_recent_first()
    p80_vat_requested_stall_not_blocking()
    p81_evidence_popup_and_wallet_pages()
    p82_ads_failed_month_not_blocking_older()
    p83_evidence_cause_records()
    p84_bi_notices_all_closed()
    p85_adcenter_onboarding_is_none()
    p86_adcenter_unpaid_notice_closed()
    p87_ads_refetch_keeps_old_until_new()
    p88_refund_finished_months_only()
    p89_adcenter_no_account_not_failure()
    p92_adcenter_visible_month_and_sales_note()
    p90_promo_box_x_only()
    p91_login_command_otp_wait()
    p93_web_tools_complete()
    print("정산 런타임 오프라인 검증 통과")


if __name__ == "__main__":
    main()
