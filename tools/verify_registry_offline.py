"""셀독계정상품이력관리원장 오프라인 검증 — 설계서(designs/LEDGER_REGISTRY.md) 기대 동작을 가짜 대장·가짜 구글시트로 확인.

로그인·실 API 없음(결정적). 실패 시 AssertionError → exit 1. run_checks 게이트 편입.

    python tools/verify_registry_offline.py
"""

import verify_registry_common  # noqa: F401  (경로·환경 준비)
from verify_registry_part1 import (  # noqa: E402
    t10_guard, t11_as_of_and_integrity, t12_managed_between, t13_io_roundtrip,
    t14_ledger_read_fail_and_dry_run, t15_format_equivalence, t16_backfill, t17_write_coupang_check,
    t17b_check_during_pending_rename, t17c_auto_rename_judge, t18_previous_password, t1_initial, t2_no_noise,
    t3_edits, t4_new, t5_product_delete, t6_account_stop, t7_resume, t8_product_rename, t9_account_rename,
    t9b_account_rename_judge)
from verify_registry_part2 import (  # noqa: E402
    t19_to_input_list, t20_write_lock, t21_company_stock, t21b_company_stock_match,
    t21c_company_stock_index_none, t21d_company_stock_ai_decides, t21e_company_stock_option_format,
    t22_name_rules, t23_company_stock_skip_logged, t23b_company_stock_read_fail_is_error,
    t24_mistaken_account_id, t25_settle_only_sheet)


def main():
    t16_backfill()
    t15_format_equivalence()
    reg = t1_initial()
    t2_no_noise(reg)
    acc = t3_edits(reg)
    acc = t4_new(reg, acc)
    acc = t5_product_delete(reg, acc)
    acc = t6_account_stop(reg, acc)
    acc = t7_resume(reg, acc)
    acc = t8_product_rename(reg, acc)
    t9_account_rename(reg, acc)
    t9b_account_rename_judge()
    t10_guard()
    t11_as_of_and_integrity(reg)
    t12_managed_between(reg)
    t13_io_roundtrip()
    t14_ledger_read_fail_and_dry_run()
    t17_write_coupang_check()
    t17b_check_during_pending_rename()
    t17c_auto_rename_judge()
    t18_previous_password()
    t19_to_input_list()
    t20_write_lock()
    t21_company_stock()
    t21b_company_stock_match()
    t21c_company_stock_index_none()
    t21d_company_stock_ai_decides()
    t21e_company_stock_option_format()
    t22_name_rules()
    t23_company_stock_skip_logged()
    t23b_company_stock_read_fail_is_error()
    t24_mistaken_account_id()
    t25_settle_only_sheet()
    print("셀독계정상품이력관리원장 오프라인 검증 통과")


if __name__ == "__main__":
    main()
