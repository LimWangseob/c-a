"""① 판매수집 — 계정 로그인(비번 후보·반자동·2차 인증·거부 값 안 넣기)과 로그인 오류 종류.

pipeline_sales.py 에서 분리(800줄 상한 D-068 · 행동 불변). 시험 monkeypatch(_ensure_login·_fresh_login 등)는 이 모듈의 심볼을 바꿔야 한다.
"""
from __future__ import annotations

from . import config
from . import login_pacer, login_today, session_state
from .browser import WING_URL
from .input_list import Account
from .pipeline_paths import _PROFILES_DIR


def account_profile(account_id: str) -> str:
    """계정별 로그인 프로필 경로 (한 번 로그인하면 재사용)."""
    return f"{_PROFILES_DIR}/{account_id}"


class NeedLogin(Exception):
    """세션이 없어 로그인이 필요한 계정(세션우선 1차 패스에서 뒤로 미룸)."""


class LoginBlocked(Exception):
    """Akamai 로그인 차단(Access Denied) — 서킷브레이커 카운트 대상."""


class LoginCredentialError(Exception):
    """비밀번호 오류·계정잠금·휴면 등 **확정 자격 실패**(#input-error). 재시도·재제출 금지
    (재제출이 5회 오류 계정잠금을 유발 — 위탁계정). 호출부는 이 계정을 '처리됨'으로 표시해
    같은 실행·야간 재개가 다시 제출하지 않게 한다. 사용자 지시(2026-09-15): 비번 1회 오류면 재시도 안 함."""


class LoginPwRecentlyRefused(LoginCredentialError):
    """이 값은 최근 24시간 안에 거부돼 **넣지 않음**(제출 0 · D-068·D-123) — 다음 후보 안내 문구를 '거부'와 구분(T-160)."""


class AccountSuspended(Exception):
    """로그인은 됐으나 계정이 **정지(승인 반려)** — 윙 홈이 온보딩 화면(/unapproved 라우팅). 수집·받기·광고가
    막혀 오류만 쌓이므로 그 계정을 건너뛰고(재시도 안 함·'처리됨') 관리대장 계정아이디에 취소선을 쳐 표기한다.
    정상화되면 원복(account_suspend·소유자 2026-11-11)."""


PW_MAX_TRIES = 2   # 관리대장 한 계정 여러 줄의 비번이 서로 다를 때 실행당 시도할 최대 값 수(D-012·잠금 5회 대비)


def _pw_list(v) -> list:
    """get_password 반환 → 후보 목록. str=1개, list=대장 줄마다 다른 값(앞 것부터), None/빈 값=[None](비번 없음)."""
    if isinstance(v, (list, tuple)):
        vals = [x for x in v if x]
        return vals[:PW_MAX_TRIES] or [None]
    return [v or None]


def _login_with_candidates(b, a: Account, pws: list, log, *, login: bool, semi: bool,
                           wait_otp: bool = False) -> bool:
    """관리대장 비번 후보를 차례로 — 첫 값은 평소 로그인(_ensure_login), **'비밀번호가 다릅니다'(LoginCredentialError)
    일 때만** 다음 값으로 1회 더(소유자 2026-10-09 D-012). 후보가 1개면 지금과 똑같다(재시도 없음). 모두 거부면 그대로 raise.
    앞뒤 공백은 떼고 입력·공백만 다른 값은 하나로(D-018 을 정산·전환자 확인까지 — D-123 원장 원문 공백으로 정산만 거부).
    지난번 로그인에 성공한 값이 후보에 있으면 그 값 먼저(T-160 · 앱 ①·정산·아침 보충·전환자 확인 모두 이 함수).
    wait_otp = 사람이 계정 하나를 골라 띄운 2차 인증 로그인만 True(_fresh_login 참고 · 배치·무인은 늘 False)."""
    pws = list(dict.fromkeys((p.strip() or None) if isinstance(p, str) else p for p in pws)) or [None]
    pws, orig = _success_first(a, pws, log)
    skipped = False
    for k, pw in enumerate(pws):
        try:
            if k == 0:
                return _ensure_login(b, a, pw, log, login=login, semi=semi, wait_otp=wait_otp)
            why = "은 최근 24시간 안에 거부된 값이라 넣지 않음" if skipped else " 거부"
            log(f"  [{a.label}] ⚠ 관리대장 비밀번호 {k}번째 값{why} → 같은 계정 다른 줄의 {k + 1}번째 값으로 시도"
                f"({k + 1}/{len(pws)}) — 대장의 이 계정 비밀번호를 한 값으로 맞춰 주세요")
            b.goto(WING_URL)
            b.page.wait_for_timeout(1500)
            ok = _fresh_login(b, a, pw, log, config.LOGIN_UNATTENDED and not semi, wait_otp=wait_otp)
            if ok:
                log(f"  [{a.label}] ✅ {k + 1}번째 비밀번호 값으로 로그인 성공(시작 로그의 '[비번] … 값{orig[k] + 1}=행 …' 이 맞는 값)")
            return ok
        except LoginCredentialError as exc:
            skipped = isinstance(exc, LoginPwRecentlyRefused)
            if k + 1 >= len(pws):
                raise
    return False


def _success_first(a: Account, pws: list, log) -> tuple[list, list[int]]:
    """지난번 성공 값 먼저(login_today.success_first) → (새 순서, 새 순서 각 값의 원래 위치). 기록을 못 읽으면 로그로
    알리고 지금 순서 그대로(_refused_today 와 같은 처리)."""
    keep = list(range(len(pws)))
    try:
        new, k = login_today.success_first(a.account_id, pws)
    except (OSError, ValueError) as exc:
        log(f"  [로그인기록] ⚠ 성공 값 기록 읽기 실패 — 대장 순서대로 시도 · {exc.__class__.__name__}: {str(exc)[:80]}")
        return pws, keep
    if k is None:
        return pws, keep
    log(f"  [{a.label}] [비번] 지난번 로그인에 성공한 값(후보 {k + 1}번째)을 먼저 넣음(T-160 · 값은 기록 안 함)")
    return new, [k] + keep[:k] + keep[k + 1:]


def _ensure_login(b, a: Account, pw, log, *, login: bool = True, semi: bool = False,
                  wait_otp: bool = False) -> bool:
    """로그인 국면 — 세션 판정·(필요시)자동입력·대기·분류·반자동 1회 재시도.

    반환: **True**=로그인됨(호출부가 발견 진행) / **False**=이 계정 건너뜀(호출부가 (None,{},{},{}) 반환:
    무인 비번없음·2차인증(otp)·로그인 미완료). **예외**: NeedLogin(세션우선 1차 미제출)·LoginBlocked(Akamai)·
    LoginCredentialError(비번오류/계정잠금·재시도 금지). 제어흐름은 분해 전과 완전히 동일하다."""
    if semi:
        b.show()
    b.goto(WING_URL)
    b.page.wait_for_timeout(1500)
    if b.authenticated():
        log(f"  [{a.label}] 세션 재사용 → 이미 로그인됨" + (" (보이는 창)" if semi else " (창 안 뜸)"))
        session_state.observe_session_ok(a.account_id, final_url=b.page.url)   # 관측(제어흐름 불변)
        _note_login(log, login_today.record_success, a.account_id)
        return True
    if not login:                  # 세션우선 1차 패스 — 자동제출 안 하고 로그인 대기열로 미룸
        session_state.observe_reauth_required(a.account_id, final_url=b.page.url)
        raise NeedLogin()
    unattended = config.LOGIN_UNATTENDED and not semi   # 반자동이면 사람 대기(무인 아님)
    return _fresh_login(b, a, pw, log, unattended, wait_otp=wait_otp)


def _fresh_login(b, a: Account, pw, log, unattended: bool, wait_otp: bool = False) -> bool:
    """신선 로그인(세션 없음) — 자동입력·대기·반자동 1회 재시도·실패분류·성공 안착.

    wait_otp(사람이 계정 하나를 골라 보이는 창으로 띄운 '2차 인증 로그인'만 True · 무인이면 무시): 2단계 인증 화면이면
    건너뛰지 않고 창을 띄운 채 사람이 휴대폰 인증을 끝낼 때까지 최대 LOGIN_OTP_WAIT_SEC 기다린다. 인증번호는 사람만
    넣는다(자동 우회 없음). 근거: 앱의 모든 로그인 경로가 2단계 인증을 즉시 건너뛰어 이 계정 프로필에서 2차 인증이 한 번도
    끝난 적이 없음(lslfgh 09-21~12-14 매일) — 샵마인은 자체 창에서 사람이 인증을 끝내고 그 쿠키를 다시 씀(R274).
    반환 True/False, 예외 LoginBlocked/LoginCredentialError 는 _ensure_login 규약과 동일."""
    hold_otp = wait_otp and not unattended
    if pw and _refused_today(a, pw, log):   # D-068·D-123: 거부된 값은 거부 시각부터 24시간 다시 넣지 않음
        if _held_value(a, pw, log):          # D-460: 같은 값 서로 다른 2일 거부 = 값이 바뀔 때까지 안 넣음
            log(f"  [{a.label}] ⛔ [비번] 같은 비밀번호가 서로 다른 2일 쿠팡에서 거부됨 — 값이 바뀔 때까지 넣지 않음"
                "(계정 잠금 방지·D-460). 관리대장(정산은 원장)·샵마인 비밀번호를 고치면 바로 다시 시도합니다")
        else:
            log(f"  [{a.label}] ⛔ 이 비밀번호는 최근 24시간 안에 쿠팡에서 거부됨 — 거부 뒤 24시간은 다시 넣지 않음"
                "(계정 잠금 방지·D-068·D-123). 관리대장(정산은 원장) 비밀번호를 고치면 바로 다시 시도합니다")
        raise LoginPwRecentlyRefused(a.account_id)
    shown = {"v": False}

    def _need_user():   # 2차인증·봇챌린지 등 사람이 꼭 필요할 때
        if unattended:  # 무인: 창 안 띄움 — 사람 필요분은 건너뛰고 나중에 반자동/수동으로
            return
        if not shown["v"]:
            shown["v"] = True
            log(f"  [{a.label}] ⚠ 로그인 창을 잠시 띄웁니다(2차인증/직접로그인 필요). 놀라지 마세요")
            b.show()

    if pw and login_pacer.before_submit(log) > 0:   # D-465 PC 공용 간격(정산이면 차단 뒤 쉼도) — 실제 제출 직전에만
        b.goto(WING_URL)                             # 기다리는 동안 열어 둔 로그인 화면 대신 새로 열고 제출
        b.page.wait_for_timeout(1500)
    filled = bool(pw) and b.autofill_login(a.account_id, pw, on_log=log)
    if filled:
        log(f"  [{a.label}] ID/비번 자동입력·제출 — 창 숨긴 채 로그인 확인 중"
            + (" (무인: 사람 필요 시 건너뜀)" if unattended else " (2차인증 필요할 때만 창 표시)"))
    elif unattended:
        # 무인 + 비번없음/자동입력실패 → 사람 개입 불가 → 건너뜀(창 안 띄움)
        log(f"  [{a.label}] 무인 로그인 불가(비번 없음/자동입력 실패) — 건너뜀(나중에 반자동/수동)")
        session_state.observe_reauth_required(a.account_id, final_url=b.page.url)
        return False
    else:
        _need_user()   # 비번 없음/자동입력 실패 → 직접 로그인해야 하니 창 표시
        log(f"  [{a.label}] 직접 로그인이 필요해 창을 띄웠습니다")
    ok, _grace = _wait_login(b, a, log, unattended, hold_otp, _need_user)
    # 비밀번호 오류·계정잠금·휴면(#input-error=classify_login 'error') = **확정 자격 실패**.
    # 사용자 지시(2026-09-15): 비번 1회 오류면 **재시도·재제출 금지**(재제출이 5회 오류 계정잠금 유발).
    cred_fail = (not ok) and b.classify_login()[0] == "error"
    otp_seen = (not ok) and b.classify_login()[0] == "otp"   # 2차인증 → 재시도 없이 건너뜀
    if not ok and not cred_fail and not otp_seen and unattended and pw and config.LOGIN_SEMI_ON_BLOCK:
        ok, cred_fail = _semi_retry_login(b, a, pw, log, _grace)
    if not ok:
        return _resolve_login_failure(b, a, log, cred_fail, pw)   # False 반환 또는 LoginBlocked/CredentialError raise
    session_state.observe_auth_success(a.account_id, final_url=b.page.url)
    _note_login(log, login_today.record_success, a.account_id, pw if filled else None)   # 넣은 값으로 성공 = 그 지문 기억(T-160)
    _note_otp_login(a, log, hold_otp)
    b.goto(WING_URL)                     # 신선 로그인 후 wing 안착(인증 리다이렉트 완료 대기)
    b.page.wait_for_timeout(1500)        # 페이지 안정 — discover fetch 가 진행중 네비에 중단(Failed to fetch)되는 것 방지
    b.hide()   # 로그인 끝나면 다시 숨김
    return True


def _wait_login(b, a: Account, log, unattended: bool, hold_otp: bool, need_user) -> tuple[bool, float]:
    """제출 뒤 로그인 완료 대기 → (완료 여부, 차단 유예초). 무인 45초·사람 90초 · hold_otp(2차 인증 로그인)면 최소
    LOGIN_OTP_WAIT_SEC 이고 2단계 인증 화면에서 건너뛰지 않음(사람이 인증번호를 넣을 때까지 · R274)."""
    wait_to = config.LOGIN_UNATTENDED_WAIT_SEC if unattended else config.LOGIN_ATTENDED_WAIT_SEC
    grace = config.LOGIN_BLOCK_GRACE_SEC if unattended else 60.0
    if hold_otp:   # 사람이 고른 계정 1개 · 보이는 창 — 2단계 인증 화면이면 사람이 끝낼 때까지 기다림(인증번호 = 사람)
        wait_to = max(wait_to, config.LOGIN_OTP_WAIT_SEC)
        log(f"  [{a.label}] 2차 인증 로그인 — 2단계 인증 화면이 뜨면 열린 창에서 휴대폰 인증을 끝내 주세요"
            f"(최대 {wait_to // 60}분 기다림 · 인증번호는 사람만 넣음)")
    # skip_on_otp=True(배치·무인): 2차 인증(인증번호) 화면이 뜨면 **대기하지 않고 이 계정 건너뜀**(다음 계정 진행).
    ok = b.wait_for_login(timeout=wait_to, on_log=log, tag=a.account_id,
                          on_need_user=need_user, blocked_grace=grace, skip_on_otp=not hold_otp)
    return ok, grace


def _note_otp_login(a: Account, log, hold_otp: bool) -> None:
    """2차 인증 로그인(R274) 성공 줄 — 다음 자동 로그인에서 2단계 인증이 다시 뜨는지가 운용 확인 대상."""
    if hold_otp:
        log(f"  [{a.label}] ✅ 2차 인증 로그인 성공 — 이 계정의 앱 Chrome 프로필로 로그인됨. 다음 자동 로그인에서 2단계 인증 "
            "화면이 다시 뜨는지는 다음 실행 로그로 확인")


def _semi_retry_login(b, a: Account, pw, log, grace) -> tuple[bool, bool]:
    """반자동(무인) **1회** 재시도 — 무인 오프스크린 자동입력이 소프트 차단/폼 정체로 실패했을 때만.

    (비번오류는 호출부 cred_fail 로 이미 배제.) 창을 띄우고 앱이 자동입력·클릭으로 딱 1번 더 시도한다.
    ⚠ 제출이 1회 추가되므로 **계정당·실행당 정확히 1회**. Akamai IP 차단은 이걸로도 대부분 못 뚫음.
    반환: (ok, cred_fail) — cred_fail 은 재시도가 비번오류를 드러냈을 때도 재큐 금지용."""
    log(f"  [{a.label}] 로그인 차단/미완료 → 반자동 1회 재시도(창 표시, 앱이 자동입력·클릭)")
    login_pacer.before_submit(log)        # D-465 재제출도 PC 공용 간격 뒤(아래 goto 가 로그인 화면을 새로 엶)
    b.show()
    b.goto(WING_URL)                      # 신선 로그인 폼으로 리다이렉트 유도
    b.page.wait_for_timeout(1200)
    ok = False
    if b.authenticated():                 # 그새 로그인 완료됐을 수도
        ok = True
    elif b.autofill_login(a.account_id, pw, on_log=log):
        ok = b.wait_for_login(timeout=config.LOGIN_SEMI_WAIT_SEC, on_log=log,
                              tag=a.account_id, on_need_user=lambda: None,
                              blocked_grace=grace, skip_on_otp=True)
    log(f"  [{a.label}] 반자동 재시도 {'성공' if ok else '실패 — 이 계정 건너뜀'}")
    b.hide()
    cred_fail = (not ok) and b.classify_login()[0] == "error"   # 재시도가 비번오류를 드러냈을 때도 재큐 금지
    return ok, cred_fail


def _resolve_login_failure(b, a: Account, log, cred_fail: bool, pw=None) -> bool:
    """로그인 미완료(not ok) 뒤처리 — 실패 유형 관측 후 제어흐름 분기(분해 전과 동일).
    그날 실패 사유·거부된 비밀번호 지문을 남김(D-068 — 결과 파일 사유 표시·그날 같은 값 재제출 금지).

    반환 False(otp·일반 미완료=이 계정 건너뜀). raise LoginBlocked(Akamai)·LoginCredentialError(비번오류)."""
    code, detail = b.classify_login()
    ftype = session_state.failure_type_of(code, detail)   # 세분 실패분류(탐지코드는 불변)
    session_state.observe_auth_failure(a.account_id, ftype, final_url=b.page.url)
    reason = (login_today.BLOCKED if code == "blocked" else login_today.PW_WRONG if cred_fail
              else login_today.OTP if code == "otp" else login_today.UNFINISHED)
    _note_login(log, login_today.record_failure, a.account_id, reason, pw)
    if code == "blocked":   # Akamai 차단 → 서킷브레이커가 세도록 신호
        log(f"  [{a.label}] Akamai 로그인 차단 — 이 계정 건너뜀")
        raise LoginBlocked()
    if cred_fail:           # 비번오류/계정잠금/휴면 → 재시도 금지(계정잠금 방지), 이번 주기 완료처리
        log(f"  [{a.label}] 로그인 거부(비밀번호 오류/계정 상태: {detail[:60]}) — "
            "재시도 안 함(계정잠금 방지), 이 계정 건너뜀")
        raise LoginCredentialError(a.account_id)
    if code == "otp":       # 2차 인증(인증번호) 화면 → 대기 없이 건너뜀(다음 계정 진행, 다음 실행에서 재시도)
        log(f"  [{a.label}] ⚠ 2차 인증(인증번호) 필요 — 대기하지 않고 이 계정 건너뜀"
            " (다음 계정 진행 · 미완료로 남겨 다음 실행에서 재시도)")
        return False
    log(f"  [{a.label}] 로그인 미완료 — 이 계정 건너뜀")
    return False


def _refused_today(a: Account, pw: str, log) -> bool:
    """오늘 거부된 비밀번호인가(D-068). 기록을 못 읽으면 로그로 알리고 '아님'(평소대로 1회 시도)."""
    try:
        return login_today.refused_today(a.account_id, pw)
    except (OSError, ValueError) as exc:
        log(f"  [로그인기록] ⚠ 그날 로그인 기록 읽기 실패 — 평소대로 시도 · {exc.__class__.__name__}: {str(exc)[:80]}")
        return False


def _held_value(a: Account, pw: str, log) -> bool:
    """같은 값 2일 거부로 멈춘 값인가(D-460) — 안내 문구만 가름. 기록을 못 읽으면 로그로 알리고 '아님'."""
    try:
        return login_today.held_value(a.account_id, pw)
    except (OSError, ValueError) as exc:
        log(f"  [로그인기록] ⚠ 멈춘 비번 기록 읽기 실패 · {exc.__class__.__name__}: {str(exc)[:80]}")
        return False


def _note_login(log, fn, *args) -> None:
    """그날 로그인 기록(login_today) 쓰기 — 실패해도 로그인 흐름은 그대로(로그로 명시·비치명)."""
    try:
        fn(*args)
    except (OSError, ValueError) as exc:
        log(f"  [로그인기록] ⚠ 그날 로그인 기록 실패(비치명) — {exc.__class__.__name__}: {str(exc)[:80]}")
