"""정산 받기 — 로그인 세션·화면 이동·쿠팡 API 부르기(차단 검사 포함).

settlement_download.py 에서 분리(800줄 상한 D-068 · 행동 불변). 시험이 바꿔 끼우는 대상은 이 모듈의 이름이다(부르는 쪽은 모두 `별칭.이름`).
"""
from __future__ import annotations

import os
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

from coupang_analytics import login_pacer as LP  # noqa: E402
from coupang_analytics import settlement_accounts as SA  # noqa: E402
from coupang_analytics import settlement_retry as TR  # noqa: E402
from coupang_analytics import settlement_runlog as RL  # noqa: E402
from coupang_analytics import settlement_wing_api as API  # noqa: E402

import settlement_dl_core as CORE  # noqa: E402
from settlement_dl_core import BlockDetected, SessionSkip, _try_ok  # noqa: E402
import settlement_dl_accounts as ACCTS  # noqa: E402


def _profile_in_use(profile: str) -> bool:
    """그 프로필로 떠 있는 Chrome 이 있으면 True(①판매수집 등이 사용 중) — 종료하지 않고 확인만."""
    ps = ("(Get-CimInstance Win32_Process -Filter \"Name='chrome.exe'\" | Where-Object { $_.CommandLine -and "
          "$_.CommandLine.ToLower().Contains($env:SM_PROFILE.ToLower()) } | Measure-Object).Count")
    env = dict(os.environ, SM_PROFILE=str(Path(profile).resolve()))
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, timeout=20,
                       env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.stdout.strip() not in ("", "0")


def _profile_busy(profile: str, wait_sec: int = 60, until: CORE.datetime | None = None) -> bool:
    """사용 중이면 5초마다 다시 확인. until(자동 수집의 회차 끝)이 있으면 **그때까지 기다렸다가 앱이 그 계정을 끝내면
    이어서 진행**(D-031 — 건너뛰지 않음), 없으면(직접 실행) 최대 wait_sec. 실측 2026-10-06: 직전 실행의 Chrome 이
    닫히는 데 약 1분 걸려 바로 다음 실행이 '사용 중'으로 잘못 건너뛰던 것도 이 대기로 해소."""
    end_mono = time.monotonic() + wait_sec
    last = 0.0
    while _profile_in_use(profile):
        if (CORE.datetime.now() >= until) if until is not None else (time.monotonic() >= end_mono):
            return True
        if time.monotonic() - last >= 60:
            CORE.log("  (앱이 이 계정 Chrome 을 쓰는 중 — 끝날 때까지 기다렸다가 이어서 진행)")
            last = time.monotonic()
        time.sleep(5)
    return False


def _login(b, a, pws: list, hidden: bool, wait_otp: bool = False, until: CORE.datetime | None = None) -> None:
    """로그인 + 판정 코드 기록. 차단은 '차단', 비번 오류·미완료는 SessionSkip(재시도 안 함). pws = 관리대장 값 먼저
    (SA.login_passwords) — 첫 값이 '비밀번호가 다릅니다'일 때만 다음 값 1회(앱 ①과 같은 _login_with_candidates·D-012).
    wait_otp = login 명령(사람이 고른 계정 1개·보이는 창)만 True — 2단계 인증 화면에서 사람이 끝낼 때까지 기다림.
    D-465: 비번 제출 직전 PC 공용 간격 + 정산 차단 뒤 쉼(settle_scope · until = 회차 끝 — 그 뒤 차례면 PaceStop) ·
    로그인 차단이면 쉼(config.LOGIN_SETTLE_REST_SEC) 기록."""
    from coupang_analytics.pipeline_sales import LoginBlocked, LoginCredentialError
    from coupang_analytics.pipeline_login import _login_with_candidates
    name = ACCTS.name_of(a)
    try:
        with LP.settle_scope(until):
            ok = _login_with_candidates(b, a, pws, CORE.log, login=True, semi=not hidden, wait_otp=wait_otp and not hidden)
    except LoginBlocked as exc:
        CORE.LOG.record(name, "로그인", RL.BLOCK, f"로그인 차단 — {exc}")
        LP.start_settle_rest(CORE.log)
        raise SessionSkip(f"로그인 차단(Akamai Access Denied) {exc}".strip(), TR.BLOCK) from exc
    except LoginCredentialError as exc:
        CORE.LOG.record(name, "로그인", RL.FAIL, f"비밀번호 오류·잠금 의심 — 재시도 안 함 ({exc})")
        raise SessionSkip("비밀번호 오류(재시도 안 함)", TR.PASSWORD) from exc
    code, detail = b.classify_login()
    if not ok:
        blocked = code in ("blocked", "akamai")
        CORE.LOG.record(name, "로그인", RL.BLOCK if blocked else RL.FAIL, f"{code}: {detail}")
        if blocked:
            LP.start_settle_rest(CORE.log)
        raise SessionSkip(f"로그인 미완료({code}: {detail})",
                          TR.HUMAN if code == "otp" else TR.BLOCK if blocked else TR.ERROR)
    CORE.LOG.record(name, "로그인", RL.OK, f"{code}: {detail}")
    _try_ok(name, "로그인")


@contextmanager
def session(a, hidden: bool, until: CORE.datetime | None = None, wait_otp: bool = False):
    """그 계정 로그인 세션(잠금·사용중 확인[until 까지 대기]·로그인 판정 기록). wait_otp = login 명령만(_login 참고)."""
    from coupang_analytics.browser import WingBrowser
    from coupang_analytics.pipeline_sales import account_profile
    from coupang_analytics.registry_lock import RegistryLockError, registry_lock
    prof = account_profile(a.account_id)
    if _profile_busy(prof, until=until):
        raise SessionSkip("이 계정 Chrome 이 계속 실행 중(①판매수집 등) — 회차 끝/대기 시간 초과")
    pws, src = SA.login_passwords(a)                      # 관리대장(앱 저장) 값 먼저 · 대장에 없으면 원장 값(D-103·D-123)
    if not pws:
        raise SessionSkip("비밀번호 없음(관리대장·원장(또는 정산 계정 파일) 모두)")
    CORE.log(f"  [비번] {ACCTS.name_of(a)}: {src}")
    try:
        with registry_lock(CORE.BASE / "_잠금" / f"{a.account_id}.lock", wait_sec=5, on_log=CORE.log):
            with WingBrowser(profile_dir=prof, offscreen=hidden) as b:
                _login(b, a, pws, hidden, wait_otp, until)
                yield b
    except RegistryLockError as exc:
        raise SessionSkip("다른 정산 다운로드가 이 계정을 쓰는 중") from exc


def cmd_login(args) -> int:
    """2차 인증 로그인(R274) — 사람이 고른 계정 1개를 **보이는 창**으로 로그인만 한다(받기 없음). 2단계 인증 화면이면
    건너뛰지 않고 사람이 창에서 휴대폰 인증을 끝낼 때까지 기다린다(config.LOGIN_OTP_WAIT_SEC · 인증번호 = 사람).
    앱·정산 무인 로그인과 **같은 계정 프로필**(account_profile)을 쓴다 — 이 프로필에서 2차 인증이 한 번도 끝난 적 없는 계정
    (lslfgh 09-21~)을 사람이 한 번 끝내 두는 용도. 정산 자동 수집(watch)이 돌면 거부(브라우저 한 번에 한 세션)."""
    from coupang_analytics.registry_lock import RegistryLockError, registry_lock
    want = [x.strip() for x in args.accounts.split(",") if x.strip()]
    try:
        accts = ACCTS.load_accounts(set(want)) if len(want) == 1 else []
    except SystemExit as exc:                               # 정산 계정에 없는 계정ID — 상태 화면에도 남기고 끝
        accts, why = [], str(exc)
    else:
        why = f"계정ID 1개가 필요합니다(받은 값 {len(want)}개)"
    if len(accts) != 1:
        CORE.log(f"2차 인증 로그인 안 함 — {why}")
        CORE.LOG.heartbeat("종료", f"2차 인증 로그인 안 함 — {why}")
        return 2
    a = accts[0]
    name = ACCTS.name_of(a)
    CORE.LOG.accounts = [name]
    try:
        with registry_lock(CORE.BASE / "_잠금" / "_watch.lock", wait_sec=0, on_log=CORE.log):
            CORE.LOG.heartbeat("작동중", f"2차 인증 로그인: {name} — 열린 창에서 휴대폰 인증을 끝내 주세요")
            with session(a, hidden=False, wait_otp=True):
                pass                                        # 로그인만(받기 없음) — 성공 판정·기록은 _login
    except RegistryLockError:
        CORE.log("정산 자동 수집이 도는 중 — 끝난 뒤(또는 정산 탭 [정산 중지] 뒤) 다시 하세요(브라우저 한 번에 한 세션)")
        CORE.LOG.heartbeat("종료", "2차 인증 로그인 — 정산 자동 수집이 도는 중이라 하지 않음")
        return 3
    except SessionSkip as exc:
        CORE.LOG.record(name, "계정", RL.SKIP, str(exc))
        CORE.LOG.heartbeat("종료", f"2차 인증 로그인 실패: {name} — {exc}")
        return 1
    CORE.LOG.heartbeat("완료", f"2차 인증 로그인 성공: {name} — 다음 자동 로그인에서 2단계 인증이 다시 뜨는지 로그로 확인")
    return 0


def goto(b, url: str, who: str) -> None:
    """정산 화면 열기 + 차단 검사(Access Denied 등). 감지하면 '차단' 기록 후 BlockDetected. 이후 호출은 이 페이지 안에서."""
    b.page.goto(url, wait_until="domcontentloaded", timeout=40000)
    if b._page_blocked():
        CORE.LOG.record(who, "차단감지", RL.BLOCK, f"차단 화면 — {b.page.url[:120]}")
        raise BlockDetected(f"차단 화면 감지: {b.page.url[:120]}")
    b.page.wait_for_timeout(2500)                       # 화면 스크립트가 쿠키(XSRF) 준비할 시간


SERVER_BUSY_RETRY = (15, 2)                            # 쿠팡 서버 일시 오류: 15초 쉬고 최대 2번 더


def api(b, who: str, method: str, path: str, body: dict | None = None):
    """WING 주소 호출. 차단 의심(403·429·HTML)이면 '차단' 기록 후 BlockDetected. 서버 일시 오류(502·503·504)는
    잠시 쉬고 다시 시도, 그래도 안 되면 ServerBusy 를 올림(호출부가 '대기'로 기록·차단으로 세지 않음)."""
    wait, retries = SERVER_BUSY_RETRY
    for attempt in range(retries + 1):
        try:
            return API.call(b.page, method, path, body)
        except API.ApiBlocked as exc:
            CORE.LOG.record(who, "차단감지", RL.BLOCK, str(exc))
            raise BlockDetected(str(exc)) from exc
        except API.ServerBusy:
            if attempt == retries:
                raise
            CORE.log(f"  [서버 일시 오류] {path} — {wait}초 뒤 다시 시도({attempt + 1}/{retries})")
            time.sleep(wait)
