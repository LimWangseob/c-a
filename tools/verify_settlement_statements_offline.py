"""위탁정산서 계산 규칙 시험(오프라인) — T-25 이관 전 git 밖 시험 3종(test_managed_alloc·test_settlement_ledger·test_additional_pay)을
본문 그대로 옮김. 기대값 = 각 결정(D-116·D-161·D-185·D-186·D-471)의 설계 예시·실측 값(코드에서 뽑지 않음).

    python tools/verify_settlement_statements_offline.py
"""

import verify_settlement_statements_common  # noqa: F401  (경로·환경 준비)
import sys
from verify_settlement_statements_part1 import (  # noqa: E402
    test_additional_pay, test_d328_product_rows_2025_excluded, test_d329_sale_2025_excluded,
    test_d391_unknown_ship_same_month_wing_ratio, test_managed_alloc, test_managed_scope,
    test_migration_inputs, test_settlement_ledger, test_t142_inventory_old_pages_ignored,
    test_t189_ledger_scope, test_t196_month_start_gap_day_sales, test_t196_subject_line_not_hold)
from verify_settlement_statements_part2 import (  # noqa: E402
    test_cost_only_scope, test_d304_wing_negative_round, test_d305_watch_warning, test_d308_additional_round,
    test_d312_fast_used, test_d312_own_deduction, test_d319_scheduled_negative_kept, test_scope_judge,
    test_scope_priority, test_status_split_pending_rest, test_t125_forecast_keeps_own_cols,
    test_t130_cfs_periods, test_t189_no_contract_cut)
from verify_settlement_statements_part3 import (  # noqa: E402
    test_account_isolation, test_d271_fixed_fee_old, test_d279_svc_estimate_row_and_d304_note,
    test_d342_deduction_window_2026, test_formula23_late_final_round_flagged,
    test_formula23_status_check_when_final_round_missing, test_t130_cfs_lines, test_t130_plan_lines,
    test_t175_saver_and_forecast_detail, test_t222_hold_release_pairs, test_t179_plan_parts,
    test_t198_fixed_fee_month_old)
from verify_settlement_statements_part4 import (  # noqa: E402
    test_d471_contract_cut, test_d471_month_pay_check, test_d471_month_statements, test_d471_payout_lines, test_d471_rg_paid_column, test_d471_sources,
    test_d486_pre_line_out_of_ratio, test_d490_vid_any_name_managed)
from verify_settlement_statements_part5 import (  # noqa: E402
    test_d472_cut_by_product, test_d472_month_rules, test_d472_sources, test_d473_batch_keys, test_d473_contract_account,
    test_d473_contract_plan, test_d473_fav_unknown_hold, test_d473_statements_run, test_d475_fav_unknown_share, test_d475_share)
from verify_newcontract_offline import test_rg_net_is_settle_target  # noqa: E402  (T-224 신규계약자 체결일 전 주문)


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
    test_d471_sources()
    test_d471_contract_cut()
    test_d471_payout_lines()
    test_d486_pre_line_out_of_ratio()
    test_d490_vid_any_name_managed()
    test_d471_month_statements()
    test_d471_month_pay_check()
    test_d471_rg_paid_column()
    test_d472_sources()
    test_d472_cut_by_product()
    test_d472_month_rules()
    test_d473_contract_account()
    test_d473_contract_plan()
    test_d473_statements_run()
    test_d473_batch_keys()
    test_d473_fav_unknown_hold()
    test_rg_net_is_settle_target()
    test_d475_share()
    test_d475_fav_unknown_share()
    test_scope_judge()
    test_status_split_pending_rest()
    test_t130_cfs_periods()
    test_t130_cfs_lines()
    test_t130_plan_lines()
    test_t179_plan_parts()
    test_formula23_late_final_round_flagged()
    test_t222_hold_release_pairs()
    test_formula23_status_check_when_final_round_missing()
    print("✅ 위탁정산서 계산 규칙 시험 3종 + 이관 입구 + 관리 상품 범위 통과")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
