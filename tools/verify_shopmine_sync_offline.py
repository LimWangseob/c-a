"""샵마인 비번 ↔ 관리대장 동기화 오프라인 검증 — 실 서버·실 자격 없이 결정적(D-195).

덮는 범위: ①DPAPI 왕복(store_login/load_login·평문 비노출) ②응답 필드 탐색(인증키·레코드 리스트·필드명·비번 추출)
③관리대장 비번 열 탐지·열 문자 ④대조 분류(같음/다름/샵마인에만/대장에만/빈 비번) ⑤갱신 계획(빈 값 제외·여러 줄 통일)
⑥되쓰기(구글시트 셀·credstore 갱신·값2 비움) ⑦end-to-end(리포트에 비번 값 없음·요약 숫자). 비번 평문은 어디에도 안 남는다.
T-160 안전장치(D-455 로 바뀜 — 자격 없음 = 매 실행 ❌) · 샵마인 값 = 24시간 안 쿠팡 거부값이면 대장 안 덮음 · 리포트 '샵마인=대장' 값1/값2 ·
되쓴 뒤 비밀번호 후보 다시 반영(on_applied) · 앱 훅 연결.
D-389(소유자 2026-11-23 '내가 별도 작업 없이 진행되도록 수정해줘'): 설정 탭 입력 = make_login(CLI 와 같은 함수·D-196 기본값) ·
discover 자동(필드 대소문자·0건·없음) · 샵마인 로그인 거부 = 표시 후 다시 입력 전까지 재시도 안 함 ·
D-455: 첫 동기화 날부터 반영 · 실행 시작마다 1번(앱 대장 읽기·정산 회차) · 못 함 = ❌(앱 종합·빨간 안내·정산 회차 종합) ·
⑤ 대장 값 = 지난 로그인 성공값이고 샵마인 값은 아니면 대장 안 덮음 · 설정 탭 화면(비번 칸 가림·값 미노출).
D-456: '샵마인에만(대장 없음)' 정산 계정 = 원장(셀독원장 모든 줄+계정이력 · 정산전용계정 칸)·정산 로그인 후보 갱신 ·
안전장치 3종 · 백업 탭 안 만듦(D-463) · 줄 추가 없음 · 원장 실패 = 관리대장 반영 유지+❌ · 앱·정산 같은 함수.

    python tools/verify_shopmine_sync_offline.py
"""

import verify_shopmine_sync_common  # noqa: F401  (경로·환경 준비)
import tempfile

from coupang_analytics import login_today as LT  # noqa: E402
from verify_shopmine_sync_part1 import (  # noqa: E402
    test_apply_updates, test_classify, test_col_letter, test_dpapi_roundtrip, test_dry_run_no_write,
    test_field_discovery, test_ledger_map, test_login_rejected_marks_and_stops, test_login_rejected_message,
    test_login_strips_fields, test_make_login_defaults, test_no_pw_col_skips,
    test_on_applied_reapplies_candidates, test_proven_guard, test_refused_value_not_written,
    test_report_which_ledger_value, test_resolve_fields, test_run_daily_sync_end_to_end,
    test_run_gate_nocred_every_run, test_unify_all_rows_when_partial_match, test_updates_plan)
from verify_shopmine_sync_part2 import (  # noqa: E402
    test_d460_hold_after_two_days, test_registry_failure_keeps_ledger, test_registry_settle_accounts,
    test_registry_wiring, test_run_start_hook_each_run, test_run_summary_counts_shopmine_error,
    test_settings_tab_ui, test_settlement_cycle_once)


def main():
    print("[verify_shopmine_sync_offline] 샵마인↔관리대장 동기화 오프라인 검증")
    LT.DEFAULT_DIR = tempfile.mkdtemp(prefix="sm_login_today_")   # 쿠팡 로그인 거부 기록 = 임시 폴더(운용 output 미접촉)
    LT._key = lambda: b"sm-test-key"                              # 실 credstore 지문 키 미접촉
    test_dpapi_roundtrip()
    test_field_discovery()
    test_col_letter()
    test_ledger_map()
    test_classify()
    test_updates_plan()
    test_unify_all_rows_when_partial_match()
    test_apply_updates()
    test_run_daily_sync_end_to_end()
    test_login_rejected_message()
    test_login_strips_fields()
    test_dry_run_no_write()
    test_no_pw_col_skips()
    test_run_gate_nocred_every_run()
    test_refused_value_not_written()
    test_report_which_ledger_value()
    test_on_applied_reapplies_candidates()
    test_d460_hold_after_two_days()
    test_make_login_defaults()
    test_resolve_fields()
    test_login_rejected_marks_and_stops()
    test_proven_guard()
    test_run_start_hook_each_run()
    test_run_summary_counts_shopmine_error()
    test_settlement_cycle_once()
    test_settings_tab_ui()
    test_registry_settle_accounts()
    test_registry_failure_keeps_ledger()
    test_registry_wiring()
    print("통과 — 실 API·실 자격 없이 결정적. 비번 평문 비노출 확인.")


if __name__ == "__main__":
    main()
