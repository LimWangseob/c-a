"""구글 시트 통합(Phase 1·2·3a·3c) 오프라인 회귀 검증 — 네트워크·구글 인증 없이 실제 로직 실행.

검증 범위(가짜 아님, 실제 함수 호출):
  1) 관리대장 rows 파싱(`parse_input_rows`) + **상태 컬럼**으로 삭제/판매중지 감지 + 비번 rows 추출.
  2) PC 엑셀 파싱(`parse_input_list`) 회귀 — 취소선 + 상태 컬럼 동시 감지.
  3) `계정목록` 동기화 계획(`plan_sync`) — 그룹 내 신규 삽입·새 계정 맨아래·삭제=상태만·마케팅열 값 미기록.
  4) 마케팅 역방향 머지(`read_marketing`/`apply_marketing`) — 직원 입력 우선, 미입력 스킵, 시트 없으면 빈 dict.

라이브(서비스계정+실제 시트) 검증은 사무실에서만. 실행: python tools/verify_gsheet_offline.py
"""

import verify_gsheet_common  # noqa: F401  (경로·환경 준비)
from verify_gsheet_part1 import (  # noqa: E402
    t1_ledger_rows, t1b_ledger_strike, t1c_real_ledger_shape, t1d_ledger_hidden_rows, t2_file_regression,
    t3_index_sync, t3b_full_and_incremental, t3c_delete_accounts, t3d_grid_autogrow, t3e_delete_renamed,
    t3f_find_renamed_orphans, t4_marketing_merge, t5_stats_mirror, t6_roster_from_workbook,
    t6c_content_col_widths, t6d_status_layout_migration)
from verify_gsheet_part2 import (  # noqa: E402
    t10_stats_full_replace_mismatch, t11_move_across_title_merge, t11b_merge_failure_nonfatal,
    t11c_stock_migration_frozen_cols, t12_delete_ghost_product_rows, t13_backup_result_via_sa,
    t14_sheet_id_robust, t15_password_candidates, t16_password_trim, t17_restore_master_via_sa,
    t18_fill_blank_from_sheet, t6b_multi_account_roster, t7_staff_keywords_merge, t8_exec_retry,
    t8b_quota_429_batch, t9_legacy_format_mismatch)


def main() -> int:
    print("=== 구글 시트 통합 오프라인 검증 ===")
    for fn in (t1_ledger_rows, t1b_ledger_strike, t1d_ledger_hidden_rows, t1c_real_ledger_shape, t2_file_regression, t3_index_sync, t3b_full_and_incremental,
               t3d_grid_autogrow, t3c_delete_accounts, t3e_delete_renamed, t3f_find_renamed_orphans, t4_marketing_merge, t5_stats_mirror, t6_roster_from_workbook,
               t6b_multi_account_roster, t6c_content_col_widths, t6d_status_layout_migration, t7_staff_keywords_merge,
               t8_exec_retry, t8b_quota_429_batch, t9_legacy_format_mismatch, t10_stats_full_replace_mismatch,
               t11_move_across_title_merge, t11b_merge_failure_nonfatal, t11c_stock_migration_frozen_cols,
               t12_delete_ghost_product_rows, t13_backup_result_via_sa, t14_sheet_id_robust,
               t15_password_candidates, t16_password_trim, t17_restore_master_via_sa,
               t18_fill_blank_from_sheet):
        fn()
    print("=== 전부 통과 ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
