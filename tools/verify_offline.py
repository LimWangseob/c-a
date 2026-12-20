"""로그인이 필요 없는 부분만 '실제로' 실행해 실증한다(가짜 아님).

- Tier1 (부작용 없음, 로컬): 입력 엑셀 파싱 · 제목 시드 추출 · 워크북 생성/저장/재로드 ·
  credstore DPAPI 암복호화 왕복 · 판매분석 리포트 파싱(합성 리포트로 실제 파서 실행).
- Tier2 (외부 네트워크, 로그인 아님): 저장된 네이버 검색광고 API 키가 있으면 실제 검색량 조회.

순위 조회/키워드 경쟁(실제 Chrome + 쿠팡 접속)은 별도(브라우저·외부 트래픽)라 여기 넣지 않는다.
실행: python tools/verify_offline.py
"""

import verify_offline_common  # noqa: F401  (경로·환경 준비)
from verify_offline_part1 import (  # noqa: E402
    t1_credstore, t1_kind, t1_parse_input, t1_product_match_precision, t1_report_parse,
    t1_representative_column, t1_sale_status_flag, t1_workbook)
from verify_offline_part2 import (  # noqa: E402
    t1_ai_match_d009, t1_data_quality_summary, t1_exposed_name_current, t1_ledger_dedup,
    t1_login_pw_candidates, t1_product_id_source, t1_vid_source_option_split)
from verify_offline_part3 import (  # noqa: E402
    t1_consolidate_multi_account, t1_date_columns, t1_delete_account, t1_dual_status_source,
    t1_inventory_missing_error, t1_keyword_freeze_boundary, t1_ledger_removal_delete, t1_merge_account,
    t1_preflight_sync_check, t1_reconcile_account_scope, t1_sync_discontinued_ledger,
    t1_validate_multi_account)
from verify_offline_part4 import (  # noqa: E402
    t1_apply_style_migrations, t1_growth_by_ai_match, t1_invalid_product_name, t1_ledger_account_label,
    t1_ledger_full_text_match, t1_ledger_header_variants, t1_multi_account_grouping,
    t1_multiline_product_name, t1_promo_effect, t1_promo_sheet_start, t2_keywords)
from verify_offline_part5 import (  # noqa: E402
    t1_coupang_check_compute, t1_exposed_name_noname_capture, t1_exposed_name_wing_modify,
    t1_file_input_keeps_accounts, t1_gsheet_fail_stops, t1_kw_competition_query, t1_no_vidless_blocks,
    t1_power_keep_awake, t1_proxy_pool, t1_rep_swap_merge_keywords, t1_roster_follows_ledger,
    t1_shared_exposed_option_label, t1_twin_vid_purge, t1_vidless_uncollected)


def main():
    print("=" * 60)
    print("  로그인 불필요 부분 실증 (실제 실행 — 가짜 아님)")
    print("=" * 60)
    il = t1_parse_input()
    t1_workbook()
    store = t1_credstore()
    t1_report_parse()
    t1_kind()
    t1_sale_status_flag()
    t1_representative_column()
    t1_delete_account()
    t1_merge_account()
    t1_multi_account_grouping()
    t1_validate_multi_account()
    t1_consolidate_multi_account()
    t1_preflight_sync_check()
    t1_ledger_removal_delete()
    t1_dual_status_source()
    t1_keyword_freeze_boundary()
    t1_reconcile_account_scope()
    t1_sync_discontinued_ledger()
    t1_product_id_source()
    t1_data_quality_summary()
    t1_product_match_precision()
    t1_ai_match_d009()
    t1_login_pw_candidates()
    t1_exposed_name_current()
    t1_exposed_name_wing_modify()
    t1_exposed_name_noname_capture()
    t1_no_vidless_blocks()
    t1_vidless_uncollected()
    t1_gsheet_fail_stops()
    t1_roster_follows_ledger()
    t1_file_input_keeps_accounts()
    t1_twin_vid_purge()
    t1_rep_swap_merge_keywords()
    t1_shared_exposed_option_label()
    t1_ledger_account_label()
    t1_ledger_header_variants()
    t1_ledger_full_text_match()
    t1_growth_by_ai_match()
    t1_vid_source_option_split()
    t1_ledger_dedup()
    t1_date_columns()
    t1_inventory_missing_error()
    t1_promo_effect()
    t1_promo_sheet_start()
    t1_apply_style_migrations()
    t1_invalid_product_name()
    t1_multiline_product_name()
    t1_proxy_pool()
    t1_power_keep_awake()
    t1_coupang_check_compute()
    t1_kw_competition_query()
    t2_keywords(store, il)
    print("=" * 60)
    print("  [완료] 로그인 불필요 부분 실증 종료")
    print("=" * 60)


if __name__ == "__main__":
    main()
