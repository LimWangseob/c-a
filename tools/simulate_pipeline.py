"""run_full 파이프라인 시뮬레이션 검증 (브라우저·로그인·네트워크 없이) — 셀독 새 서식.

외부 의존(로그인/브라우저/네이버/순위조회/AI)을 **가짜로 대체**하고 `run_full` 실제 로직만 돌려
새 서식 워크북(시트=사업자, 상품블록 계약/개인, 키워드 노출순위, 일자 누적)·재개·동결·발굴을 검증한다.

시나리오: 1)정상 전체실행 2)크래시→이어서 3)로그인 실패 계정 건너뛰기 4)통계 이어쓰기(동결)+발굴추가
  … 10)새 전체실행 조합(①반자동 판매만→②키워드선정(노출측정 없음)→③반자동 순위 + 백필가드).
모든 시나리오는 **운영 호출과 같은 조합**(D-022 B5)으로 돈다 — ①=_run1(run_full 운영 인자) · ②=_run2
(select_keywords_stage) · ③=_run3(track_ranks_stage·반자동) · 전체=_ops(①→②→③). 운영에서 안 도는
인자 조합(인라인 키워드·순위)은 쓰지 않는다(게이트가 운영 경로를 지키게).
실행: python tools/simulate_pipeline.py
"""

import simulate_pipeline_common  # noqa: F401  (경로·환경 준비)
from coupang_analytics import config  # noqa: E402
from coupang_analytics import pipeline_sales as PS  # noqa: E402,F401  (①판매/로그인 분리)
from simulate_pipeline_part1 import (  # noqa: E402
    _install_fakes, scenario_account_error_isolated, scenario_carry_forward, scenario_circuit_breaker,
    scenario_crash_resume, scenario_designated_date, scenario_designated_filled_no_stamp,
    scenario_display_name_rename, scenario_empty_business_name, scenario_full_composition,
    scenario_gsheet_index_tab_excluded, scenario_login_fail, scenario_normal, scenario_option_split,
    scenario_restore_residue_cleanup, scenario_session_first, scenario_vid_change_reset)
from simulate_pipeline_part2 import (  # noqa: E402
    scenario_business_rename_keeps_history, scenario_e2e_warmup_timeout_then_catch_up,
    scenario_keyword_stage_proxy, scenario_keyword_warmup_timeout_keeps_ranks, scenario_ledger_mkt_cleared,
    scenario_manual_keywords_saved, scenario_metrics_not_summed, scenario_option_change_keeps_keyword_section,
    scenario_promo_end_keeps_daily, scenario_promo_start_keeps_daily, scenario_pwfail_still_ranked,
    scenario_rank_label_matches_sales_column, scenario_rep_swap_moves_keywords,
    scenario_same_day_resume_keeps_stage23, scenario_staff_keywords_pulled, scenario_stale_account_id_pruned,
    scenario_uncollected_still_ranked)


def main():
    _install_fakes()
    config.LOGIN_PACE_MIN_SEC = 0   # 시뮬은 로그인 페이싱 sleep 없이(즉시)
    config.LOGIN_PACE_MAX_SEC = 0
    config.RANK_NAV_DELAY_MIN_SEC = 0   # 순위 직렬 네비 간격도 0(즉시)
    config.RANK_NAV_DELAY_MAX_SEC = 0
    import os, tempfile      # 관측 DB는 임시로(실 data/session_state.db 오염 방지)
    config.SESSION_STATE_DB = os.path.join(tempfile.gettempdir(), "sim_session_state.db")
    print("=" * 60)
    print("  run_full 시뮬레이션 검증 (셀독 새 서식)")
    print("=" * 60)
    scenario_normal()
    scenario_crash_resume()
    scenario_login_fail()
    scenario_carry_forward()
    scenario_account_error_isolated()
    scenario_empty_business_name()
    scenario_session_first()
    scenario_circuit_breaker()
    scenario_display_name_rename()
    scenario_full_composition()
    scenario_option_split()
    scenario_vid_change_reset()
    scenario_restore_residue_cleanup()
    scenario_gsheet_index_tab_excluded()
    scenario_designated_date()
    scenario_designated_filled_no_stamp()
    scenario_staff_keywords_pulled()
    scenario_same_day_resume_keeps_stage23()
    scenario_option_change_keeps_keyword_section()
    scenario_rep_swap_moves_keywords()
    scenario_rank_label_matches_sales_column()
    scenario_metrics_not_summed()
    scenario_keyword_stage_proxy()
    scenario_keyword_warmup_timeout_keeps_ranks()
    scenario_e2e_warmup_timeout_then_catch_up()
    scenario_manual_keywords_saved()
    scenario_business_rename_keeps_history()
    scenario_uncollected_still_ranked()
    scenario_pwfail_still_ranked()
    scenario_stale_account_id_pruned()
    scenario_promo_start_keeps_daily()
    scenario_promo_end_keeps_daily()
    scenario_ledger_mkt_cleared()
    print("=" * 60)
    print("  [완료] 모든 시나리오 통과")
    print("=" * 60)


if __name__ == "__main__":
    main()
