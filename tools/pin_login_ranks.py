"""핀 테스트 — `_login_and_discover` / `_track_ranks_semi` 를 **실제 코드로** 오프라인 구동.

배경: `tools/simulate_pipeline.py` 는 이 두 함수를 **통째로 페이크**(`_fake_login_and_discover`·
`_fake_track_ranks_semi`)해서 돌린다 → 실제 함수 본문이 오프라인 검증에서 **0% 실행**된다. 그래서
이 두 괴물함수를 분해(리팩터링)할 때 회귀를 못 잡는다. 이 파일은 **경계만** 페이크하고(브라우저=
`WingBrowser`, 수집=collector 함수, 순위=rank 헬퍼) **실제 함수 본문을 그대로 돌려** 로그인 국면·
발견 국면·반자동 순위 상태기계의 **제어흐름(이른 return·예외·재시도·쿨다운/중단)** 을 고정한다.

분해 전/후로 이 파일이 초록이면 **행동 불변**이 보증된다(§CODE_HEALTH_PLAN 단계4 착수 레시피).
실행: python tools/pin_login_ranks.py   (로그인·네이버·OpenAI·실 브라우저 호출 없음, 결정적)
"""

from pin_login_ranks_common import _FakeWing  # noqa: E402
import verify_rank_probe_offline as T214  # noqa: E402  (T-214 측정 검증 — 핀이 화면 함수를 바꾸기 전에 실제 함수를 잡아 둠)
import os
import tempfile
from pathlib import Path

from coupang_analytics import config  # noqa: E402
from coupang_analytics import pipeline as P  # noqa: E402
from coupang_analytics import pipeline_ranks as PR  # noqa: E402  (③순위 분리 — rank 내부 patch 대상)
from coupang_analytics import pipeline_sales as PS  # noqa: E402  (①판매/로그인 분리 — 로그인 내부 patch 대상)
from pin_login_ranks_part1 import (  # noqa: E402
    pin_credential_error, pin_discover_empty_uses_vendor, pin_discover_failed_then_ok, pin_login_blocked,
    pin_login_reason_otp, pin_need_login, pin_otp_skip, pin_otp_wait_human, pin_pw_refused_same_day,
    pin_pw_success_first, pin_rank_block_then_recover, pin_rank_halt, pin_rank_not_found,
    pin_rank_rotate_next_keyword, pin_rank_success, pin_rank_unmeasurable_ends, pin_sales_history_wiring,
    pin_semi_retry_recover, pin_session_reuse, pin_vendor_fallback_to_discover)
from pin_login_ranks_part2 import (  # noqa: E402
    pin_rank_block_evidence, pin_rank_delay_override, pin_rank_no_vid_error, pin_rank_proxy_down_blank,
    pin_rank_sales_sheet_run_date, pin_rank_same_keyword_once, pin_rank_skip_optionless,
    pin_rank_skip_suspended, pin_rank_split_rest_not_blank, pin_rank_split_schedule, pin_rank_two_periods,
    pin_sales_excel_menu, pin_submit_fallback_on_no_nav, pin_submit_no_double_on_nav,
    pin_submit_slow_response_once)


def main() -> int:
    config.SESSION_STATE_DB = os.path.join(tempfile.gettempdir(), "pin_session_state.db")
    from coupang_analytics import login_today as LT
    LT.DEFAULT_DIR = tempfile.mkdtemp(prefix="pin_login_today_")   # 그날 로그인 기록 = 임시 폴더(운용 output 미접촉)
    LT._key = lambda: b"pin-key"                                    # 실 credstore(DPAPI) 미접촉
    from coupang_analytics import login_pacer as LP
    LP.use(LP.Pacer(Path(tempfile.mkdtemp(prefix="pin_login_pace_")) / "login_pace.json"))   # PC 공용 간격 기록 = 임시(D-465)
    config.LOGIN_PACE_MIN_SEC = 0
    config.LOGIN_PACE_MAX_SEC = 0
    config.RANK_NAV_DELAY_MIN_SEC = 0
    config.RANK_NAV_DELAY_MAX_SEC = 0
    # 경계 교체(브라우저) — collector/rank 는 각 시나리오에서 개별 설치
    P.WingBrowser = _FakeWing        # 키워드-스테이지(pipeline)
    PS.WingBrowser = _FakeWing       # 로그인·발견(pipeline_sales)
    PR.WingBrowser = _FakeWing       # 순위(pipeline_ranks)
    _orig_random = PR.random   # 순위 핀에서 pause=0 으로 바꾸므로 종료 시 원복(순위=pipeline_ranks.random)
    saved = {k: getattr(config, k, None) for k in (
        "RANK_SEMI_AUTO_MAX_MISS")}
    print("=" * 60)
    print("  핀 테스트 — _login_and_discover / _track_ranks_semi (실제 코드)")
    print("=" * 60)
    try:
        pin_session_reuse()
        pin_need_login()
        pin_login_blocked()
        pin_credential_error()
        pin_otp_skip()
        pin_otp_wait_human()
        pin_pw_refused_same_day()
        pin_pw_success_first()
        pin_login_reason_otp()
        pin_semi_retry_recover()
        pin_discover_empty_uses_vendor()
        pin_sales_history_wiring()
        pin_discover_failed_then_ok()
        pin_vendor_fallback_to_discover()
        pin_rank_success()
        pin_rank_not_found()
        pin_rank_block_then_recover()
        pin_rank_halt()
        pin_rank_rotate_next_keyword()
        pin_rank_unmeasurable_ends()
        pin_rank_proxy_down_blank()
        pin_rank_block_evidence()
        pin_rank_no_vid_error()
        pin_rank_skip_optionless()
        pin_rank_skip_suspended()
        pin_submit_no_double_on_nav()
        pin_submit_slow_response_once()
        pin_rank_same_keyword_once()
        pin_submit_fallback_on_no_nav()
        pin_rank_delay_override()
        pin_sales_excel_menu()
        pin_rank_sales_sheet_run_date()
        pin_rank_split_schedule()
        pin_rank_split_rest_not_blank()
        pin_rank_two_periods()
    finally:
        for k, v in saved.items():   # 순위 config 원복(다른 검증 오염 방지 — 별 프로세스지만 방어적)
            setattr(config, k, v)
        PR.random = _orig_random
    T214.main()   # T-214 A 실측판(rank_probe): 측정 켬/끔 동작 같음·쿠키 값 안 남김(D-487 후보 · 원인 판정까지)
    print("=" * 60)
    print("  [완료] 핀 테스트 모두 통과")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
