"""핀 테스트 — `_login_and_discover` / `_track_ranks_semi` 를 **실제 코드로** 오프라인 구동.

배경: `tools/simulate_pipeline.py` 는 이 두 함수를 **통째로 페이크**(`_fake_login_and_discover`·
`_fake_track_ranks_semi`)해서 돌린다 → 실제 함수 본문이 오프라인 검증에서 **0% 실행**된다. 그래서
이 두 괴물함수를 분해(리팩터링)할 때 회귀를 못 잡는다. 이 파일은 **경계만** 페이크하고(브라우저=
`WingBrowser`, 수집=collector 함수, 순위=rank 헬퍼) **실제 함수 본문을 그대로 돌려** 로그인 국면·
발견 국면·반자동 순위 상태기계의 **제어흐름(이른 return·예외·재시도·쿨다운/중단)** 을 고정한다.

분해 전/후로 이 파일이 초록이면 **행동 불변**이 보증된다(§CODE_HEALTH_PLAN 단계4 착수 레시피).
실행: python tools/pin_login_ranks.py   (로그인·네이버·OpenAI·실 브라우저 호출 없음, 결정적)
"""
from __future__ import annotations

import os
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

from coupang_analytics import config  # noqa: E402
from coupang_analytics import collector as C  # noqa: E402
from coupang_analytics import pipeline as P  # noqa: E402
from coupang_analytics import pipeline_ranks as PR  # noqa: E402  (③순위 분리 — rank 내부 patch 대상)
from coupang_analytics import pipeline_sales as PS  # noqa: E402  (①판매/로그인 분리 — 로그인 내부 patch 대상)
from coupang_analytics import rank as R  # noqa: E402
from coupang_analytics.input_list import Account, Option, Product  # noqa: E402
from coupang_analytics.report import OptionMetric  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402
from playwright.sync_api import TimeoutError as PWTimeout  # noqa: E402

# 프록시(노출순위 egress)는 외부 의존 — 핀 대상 아님. apply_proxy_override 는 미설정 시 '기본 ON'이라,
# 프록시 인프라가 없는 핀에서 track_ranks 가 순위를 스킵해 버린다 → 무력화해 '프록시 OFF' 기준선으로
# 돈다(프록시 자체 검증은 test_proxy_patch·verify_offline[P]가 전담).
config.apply_proxy_override = lambda log=None: None


def _check(cond: bool, msg: str) -> None:
    print(f"    {'[통과]' if cond else '[실패]'} {msg}")
    if not cond:
        raise AssertionError(msg)


# ── 가짜 브라우저(WingBrowser 경계) ─────────────────────────────
# 로그인 국면이 부르는 것만 구현: goto/show/hide/to_front/authenticated/autofill_login/
# wait_for_login/classify_login + page(wait_for_timeout/url/add_init_script/evaluate/keyboard).
# 동작은 모듈 전역 _SPEC(딕셔너리)로 시험마다 지정한다. 시퀀스 값은 호출 순서대로 소비(마지막 값 유지).
_SPEC: dict = {}
_COUNT: dict = {}
_FILLED: list = []   # 자동입력에 넣은 값 순서(가짜 값만 — 성공 값 먼저 T-160 핀)


def _seq(name: str, calls: int, default):
    seq = _SPEC.get(name, [default])
    return seq[min(calls - 1, len(seq) - 1)]


class _FakeKeyboard:
    def press(self, *a, **k):
        pass


class _FakePage:
    def __init__(self, url: str):
        self.url = url
        self.keyboard = _FakeKeyboard()

    def wait_for_timeout(self, ms):
        pass

    def add_init_script(self, script):
        pass

    def evaluate(self, script):
        return None


class _FakeWing:
    def __init__(self, *a, **k):
        self.page = _FakePage(_SPEC.get("url", "https://wing.coupang.com/"))
        self.context = SimpleNamespace(browser=None, pages=[self.page])
        self._auth = 0
        self._wait = 0

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def show(self):
        _COUNT["show"] = _COUNT.get("show", 0) + 1

    def hide(self):
        pass

    def to_front(self):
        pass

    def goto(self, url):
        pass

    def authenticated(self) -> bool:
        self._auth += 1
        return bool(_seq("authenticated", self._auth, False))

    def is_suspended(self) -> bool:
        return bool(_SPEC.get("suspended", False))   # 기본 정상(정지 아님) — 정지 게이트 통과

    def autofill_login(self, account_id, pw, on_log=None) -> bool:
        _COUNT["autofill"] = _COUNT.get("autofill", 0) + 1
        _FILLED.append(pw)
        return bool(_SPEC.get("autofill", True))

    def wait_for_login(self, **kwargs) -> bool:
        self._wait += 1
        _COUNT["wait_for_login"] = _COUNT.get("wait_for_login", 0) + 1
        _COUNT.setdefault("wait_kwargs", []).append(kwargs)   # skip_on_otp·timeout 확인용(R274 2차 인증 로그인 핀)
        return bool(_seq("wait_for_login", self._wait, False))

    def classify_login(self):
        return tuple(_SPEC.get("classify", ("timeout", "")))


# ── 발견 국면(collector 경계) 가짜 ─────────────────────────────
_LEDGER_NAME = "핀상품"
_VID = "vidPIN"
_LISTINGS: list = []   # fetch_vendor_inventory 반환(빈 리스트=업번들 없음) — 아래 두 함수에 전달·업번들 vid 순회 안전


def _install_collector_fakes(*, vendor_ok=True, discover_behavior="ok"):
    """collector 함수를 시험용으로 교체. discover_behavior: ok|pwtimeout|failed_then_ok."""
    _dstate = {"n": 0}

    def fake_fetch_vendor_inventory(page, log):
        if not vendor_ok:
            raise C.VendorInventoryFetchError("가짜 상품조회 실패")
        return _LISTINGS

    def fake_products_from_vendor_inventory(listings, log):
        opt = Option(label="", vendor_item_ids=[_VID], product_ids=[])
        return [Product(name=_LEDGER_NAME, options=[opt], kind=config.KIND_CONTRACT)]

    def fake_sale_status_by_vid(listings, log):
        return {_VID: "판매중"}

    def fake_discover(page, date_from, date_to, log):
        _dstate["n"] += 1
        if discover_behavior == "pwtimeout":
            raise PWTimeout("가짜 판매분석 데이터 없음")
        if discover_behavior == "failed_then_ok" and _dstate["n"] == 1:
            raise Exception("Failed to fetch")   # 신선 로그인 직후 페이지 미안착 프록시
        metrics = {_VID: OptionMetric(option_id=_VID, product_name=_LEDGER_NAME, option_name="",
                                      item_id="item1", views=100, sales=7, visitors=50,
                                      registration_type="RFM", gmv=125000, orders=6)}
        opt = Option(label="", vendor_item_ids=[_VID], product_ids=[])
        return [Product(name=_LEDGER_NAME, options=[opt], kind=config.KIND_CONTRACT)], metrics

    def fake_fetch_inventory(page, log):
        return {_VID: 42}, {_VID: _LEDGER_NAME}, {_VID: False}, {_VID: "900123"}   # 4번째=productId(항목2)

    def fake_fetch_sales_roster(page, d0, d1, log):
        return []

    C.fetch_vendor_inventory = fake_fetch_vendor_inventory
    C.products_from_vendor_inventory = fake_products_from_vendor_inventory
    C.sale_status_by_vid = fake_sale_status_by_vid
    C.discover = fake_discover
    C.fetch_inventory = fake_fetch_inventory
    C.fetch_sales_roster = fake_fetch_sales_roster
    return _dstate


def _ledger_account() -> Account:
    opt = Option(label="", vendor_item_ids=[_VID], product_ids=[])
    prod = Product(name=_LEDGER_NAME, options=[opt], kind=config.KIND_CONTRACT)
    return Account("pin1", "대표", "비즈핀", [prod])


def _run_login(*, login=True, semi=False):
    from coupang_analytics import login_today as LT
    LT._path(None).unlink(missing_ok=True)   # 시나리오마다 새 날(앞 시나리오의 '오늘 거부된 비번' 기록이 섞이지 않게)
    return P._login_and_discover(_ledger_account(), "2026-09-19", "2026-09-20",
                                 lambda aid: "pw", lambda m: None, login=login, semi=semi)


# ── 로그인/발견 국면 핀 시나리오 ───────────────────────────────
def pin_session_reuse():
    print("[핀 A] 세션 재사용(authenticated=True) → 로그인 안 하고 즉시 발견·수집")
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [True]
    _install_collector_fakes()
    acct, metrics, inventory, sale_status, _ub, _lv, _vm, _pid = _run_login()
    _check(acct is not None and len(acct.products) == 1, "발견·매칭된 계정 반환(상품 1)")
    _check(metrics.get(_VID) is not None, "판매분석 지표(vi-detail) 전달됨")
    _check(inventory.get(_VID) == 42, "로켓그로스 재고 조회됨")
    _check(sale_status.get(_VID) == "판매중", "판매상태=상품조회 productStatus 우선")
    _check(_COUNT.get("autofill", 0) == 0, "세션 있으면 자동입력 안 함(로그인 생략)")


def pin_need_login():
    print("[핀 B] 세션우선 1차 패스 — 세션 없으면 NeedLogin(자동제출 안 함)")
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [False]
    _install_collector_fakes()
    raised = False
    try:
        _run_login(login=False)
    except P.NeedLogin:
        raised = True
    _check(raised, "NeedLogin 예외로 로그인 대기열에 미룸")
    _check(_COUNT.get("autofill", 0) == 0, "1차 패스는 자동입력·제출 안 함")


def pin_login_blocked():
    print("[핀 C] Akamai 로그인 차단(classify 'blocked') → LoginBlocked(서킷브레이커)")
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [False]
    _SPEC["wait_for_login"] = [False]
    _SPEC["classify"] = ("blocked", "Access Denied")
    _install_collector_fakes()
    raised = False
    try:
        _run_login()
    except P.LoginBlocked:
        raised = True
    _check(raised, "LoginBlocked 예외 발생(차단 계정 건너뜀)")


def pin_credential_error():
    print("[핀 D] 비번오류/계정잠금(classify 'error') → LoginCredentialError, **재시도 안 함**")
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [False]
    _SPEC["wait_for_login"] = [False]
    _SPEC["classify"] = ("error", "비밀번호가 올바르지 않습니다")
    _install_collector_fakes()
    raised = False
    try:
        _run_login()
    except P.LoginCredentialError:
        raised = True
    _check(raised, "LoginCredentialError 예외(확정 자격 실패)")
    _check(_COUNT.get("wait_for_login", 0) == 1, "로그인 대기 1회뿐 — 재제출 안 함(계정잠금 방지)")


def pin_otp_skip():
    print("[핀 E] 2차 인증(classify 'otp') → 대기 없이 건너뜀(None 반환)")
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [False]
    _SPEC["wait_for_login"] = [False]
    _SPEC["classify"] = ("otp", "인증번호를 입력하세요")
    _install_collector_fakes()
    acct, metrics, inv, status, _ub, _lv, _vm, _pid = _run_login()
    _check(acct is None and metrics == {} and inv == {} and status == {} and _ub == set() and _lv == set() and _vm == {},
           "(None,{},{},{},set(),set()) 반환 — 다음 계정 진행(다음 실행에서 재시도)")
    _check(_COUNT.get("wait_for_login", 0) == 1, "otp는 재시도 없이 1회 후 건너뜀")
    _check(all(k.get("skip_on_otp") is True for k in _COUNT["wait_kwargs"]), "배치 로그인 = 2단계 인증 즉시 건너뜀 그대로")


def pin_otp_wait_human():
    print("[핀 E3] 2차 인증 로그인(R274) — 사람이 고른 계정 1개·보이는 창만 2단계 인증에서 기다림 · 배치·무인은 그대로 건너뜀")
    from coupang_analytics import login_today as LT
    logs: list = []
    # ① 사람용 진입점(try_login_once wait_otp=True): 건너뛰지 않고 LOGIN_OTP_WAIT_SEC 이상 기다림 → 사람이 끝내면 성공
    LT._path(None).unlink(missing_ok=True)
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [False]
    _SPEC["wait_for_login"] = [True]
    ok = PS.try_login_once("pin1", "pw", on_log=logs.append, wait_otp=True)
    kw = _COUNT["wait_kwargs"]
    _check(ok is True and len(kw) == 1, "사람이 창에서 인증을 끝내면 로그인 성공(대기 1회 · 재제출 없음)")
    _check(kw[0].get("skip_on_otp") is False, "2단계 인증 화면에서 건너뛰지 않음(사람 대기)")
    _check(kw[0].get("timeout", 0) >= config.LOGIN_OTP_WAIT_SEC, f"대기 상한 ≥ {config.LOGIN_OTP_WAIT_SEC}초")
    _check(_COUNT.get("autofill", 0) == 1, "ID/비번 자동입력 1회(인증번호는 넣지 않음 — 사람)")
    _check(any("2차 인증 로그인 성공" in x for x in logs), "성공 줄을 남김")
    # ② 사람이 시간 안에 못 끝내면(classify otp) = 실패·재제출 없음
    LT._path(None).unlink(missing_ok=True)
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [False]
    _SPEC["wait_for_login"] = [False]
    _SPEC["classify"] = ("otp", "2단계 인증")
    ok = PS.try_login_once("pin1", "pw", on_log=logs.append, wait_otp=True)
    _check(ok is False and _COUNT.get("wait_for_login", 0) == 1 and _COUNT.get("autofill", 0) == 1,
           "시간 안에 인증 못 끝냄 = 실패(재시도·재제출 없음)")
    # ③ 기본값(wait_otp 없음) = 지금 그대로 — 사람 화면 [이전 비밀번호로 1회 시도]도 2단계 인증 즉시 건너뜀
    LT._path(None).unlink(missing_ok=True)
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [False]
    _SPEC["wait_for_login"] = [False]
    _SPEC["classify"] = ("otp", "2단계 인증")
    PS.try_login_once("pin1", "pw", on_log=logs.append)
    _check(_COUNT["wait_kwargs"][0].get("skip_on_otp") is True, "wait_otp 안 주면 지금처럼 즉시 건너뜀")
    # ④ 무인(semi=False·LOGIN_UNATTENDED)은 wait_otp=True 여도 무시 — 사람 없는 창에서 기다리지 않음
    LT._path(None).unlink(missing_ok=True)
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [False]
    _SPEC["wait_for_login"] = [False]
    _SPEC["classify"] = ("otp", "2단계 인증")
    with PS.WingBrowser("x") as b:
        PS._login_with_candidates(b, _ledger_account(), ["pw"], logs.append, login=True, semi=False, wait_otp=True)
    _check(config.LOGIN_UNATTENDED and _COUNT["wait_kwargs"][0].get("skip_on_otp") is True,
           "무인 경로는 wait_otp 를 무시하고 즉시 건너뜀")


def _run_login_pw(pw: str):
    return P._login_and_discover(_ledger_account(), "2026-09-19", "2026-09-20",
                                 lambda aid: pw, lambda m: None, login=True, semi=True)


def pin_pw_refused_same_day():
    print("[핀 D2] 거부된 비밀번호는 거부 뒤 24시간 다시 넣지 않음·고친 값은 바로 시도·24시간 지나면 다시(D-068·D-123)")
    from datetime import date, datetime, timedelta
    from coupang_analytics import login_today as LT
    LT._path(None).unlink(missing_ok=True)
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [False]
    _SPEC["wait_for_login"] = [False]
    _SPEC["classify"] = ("error", "아이디 또는 비밀번호가 다릅니다.")
    _install_collector_fakes()
    for k in (1, 2):   # 1회차 = 제출 후 거부 · 2회차(같은 날 재실행) = 제출 없이 바로 비밀번호 오류
        raised = False
        try:
            _run_login_pw("pw")
        except P.LoginCredentialError:
            raised = True
        _check(raised, f"{k}회차 LoginCredentialError(그 계정 처리됨·수집 안 함)")
    _check(_COUNT.get("autofill", 0) == 1 and _COUNT.get("wait_for_login", 0) == 1,
           "같은 날 2회차는 비밀번호를 다시 넣지 않음(자동입력 1회뿐 — 실측 plan_it 24회·gyi0101 13회 재제출 차단)")
    _check(LT.reasons_today() == {"pin1": LT.PW_WRONG}, "그날 사유 = 로그인 비밀번호 오류")
    _SPEC["wait_for_login"] = [True]
    acct = _run_login_pw("pw-고친값")[0]
    _check(acct is not None and _COUNT.get("autofill", 0) == 2, "대장에서 고친 값은 같은 날 바로 시도·로그인되면 수집")
    _check(LT.reasons_today() == {} and LT.refused_today("pin1", "pw"), "로그인 되면 사유 지움·거부된 옛 값은 그날 계속 막음")
    # D-123: 막는 기간 = 거부 시각부터 24시간(자정 넘는 밤 실행이 다시 넣던 결함 — 실측 plan_it 22:32→04:33 재제출)
    now = datetime.now()
    _check(LT.refused_today("pin1", "pw", now=now + timedelta(hours=23)), "거부 뒤 23시간(날짜 바뀜) = 아직 막음")
    _check(not LT.refused_today("pin1", "pw", now=now + timedelta(hours=25)), "24시간 지나면 다시 시도")
    night = datetime.combine(date.today(), datetime.min.time()) - timedelta(hours=1, minutes=28)   # 어제 22:32
    LT.record_failure("pin2", LT.PW_WRONG, "pw2", now=night)
    _check(LT.refused_today("pin2", "pw2", now=night + timedelta(hours=4)), "어제 22:32 거부 → 오늘 02:32 정산도 다시 넣지 않음")
    LT.record_success("pin2", now=night + timedelta(hours=4))
    _check(LT.refused_today("pin2", "pw2", now=night + timedelta(hours=5)), "다른 값으로 로그인돼도 거부된 값은 24시간 막음")


def pin_pw_success_first():
    print("[핀 D3] 지난번 로그인에 성공한 값 먼저(T-160) · 대장에서 사라지면 기억 무시 · 성공/거부 최신 우선 · 평문 없음 · 24시간 막힘 문구")
    import json
    from datetime import datetime, timedelta
    from coupang_analytics import login_today as LT
    OLD, NEW, OTHER, NEW2 = "fake-OLD-x", "fake-NEW-y", "fake-OTHER-z", "fake-NEW2-w"   # 가짜 값(실제 비밀번호 아님)
    f = LT._path(None)
    f.unlink(missing_ok=True)

    def run(pws, waits, logs):
        _SPEC.clear(); _COUNT.clear(); _FILLED.clear()
        _SPEC["authenticated"] = [False]
        _SPEC["wait_for_login"] = waits
        _SPEC["classify"] = ("error", "아이디 또는 비밀번호가 다릅니다.")
        _install_collector_fakes()
        try:
            return P._login_and_discover(_ledger_account(), "2026-09-19", "2026-09-20",
                                         lambda aid: list(pws), logs.append, login=True, semi=True)[0]
        except P.LoginCredentialError:
            return "cred"

    def age(hours):   # 기록 시각을 hours 만큼 앞으로(24시간 지남 흉내)
        d = json.loads(f.read_text(encoding="utf-8"))
        back = lambda t: (datetime.fromisoformat(t) - timedelta(hours=hours)).isoformat(timespec="seconds")
        for v in d.values():
            v["fp_at"] = {fp: back(t) for fp, t in (v.get("fp_at") or {}).items()}
            if v.get("ok_at"):
                v["ok_at"] = back(v["ok_at"])
        f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")

    logs: list = []
    acct = run([OLD, NEW], [False, True], logs)   # 대장 순서 = 1줄 옛 값 먼저(D-012) → 거부 → 둘째 값 성공
    _check(acct not in (None, "cred") and _FILLED == [OLD, NEW], "1회차 = 대장 순서(옛 값 거부 → 둘째 값으로 성공)")
    rec = json.loads(f.read_text(encoding="utf-8"))["pin1"]
    _check(rec.get("ok_fp") == LT.fingerprint("pin1", NEW), "성공한 값의 지문 기록(ok_fp)")
    age(25)
    logs = []
    acct = run([OLD, NEW], [True], logs)
    _check(acct not in (None, "cred") and _FILLED == [NEW], "① 24시간 뒤에도 성공 기록 있는 값 먼저 → 옛 값 제출 0")
    _check(any("지난번 로그인에 성공한 값(후보 2번째)을 먼저" in x for x in logs), "먼저 넣는다는 로그(값 없이 위치만)")
    age(25)
    logs = []
    acct = run([OLD, OTHER], [False, True], logs)   # 대장에서 NEW 가 사라짐
    _check(acct not in (None, "cred") and _FILLED == [OLD, OTHER], "② 기록 값이 대장에서 사라지면 지금 순서 그대로")
    _check(not any("지난번 로그인에 성공한" in x for x in logs), "② 사라진 값은 앞세우지 않음(로그 없음)")
    _check(json.loads(f.read_text(encoding="utf-8"))["pin1"]["ok_fp"] == LT.fingerprint("pin1", OTHER), "새로 성공한 값으로 기억 갱신")
    logs = []
    acct = run([OLD, NEW2], [True], logs)   # OLD = 방금(24시간 안) 거부 → 넣지 않고 둘째 값
    _check(acct not in (None, "cred") and _FILLED == [NEW2], "24시간 안 거부값은 넣지 않고 둘째 값만 제출")
    _check(any("1번째 값은 최근 24시간 안에 거부된 값이라 넣지 않음" in x for x in logs)
           and not any("1번째 값 거부" in x for x in logs), "넣지 않은 값을 '거부'라고 적지 않음(사실대로 문구)")
    # ③ 성공 값이 24시간 거부 목록에도 있는 모순 → 더 최신 쪽을 따름
    fp = LT.fingerprint("pin3", NEW)
    now = datetime.now()
    t1, t2 = ((now - timedelta(hours=h)).isoformat(timespec="seconds") for h in (2, 1))
    d = json.loads(f.read_text(encoding="utf-8"))
    d["pin3"] = {"reason": "", "fp_at": {fp: t1}, "ok_fp": fp, "ok_at": t2}
    f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    _check(LT.success_first("pin3", [OLD, NEW]) == ([NEW, OLD], 1) and not LT.refused_today("pin3", NEW),
           "③ 거부 뒤 성공(성공이 최신) → 그 값 먼저·막지 않음")
    d["pin3"] = {"reason": "", "fp_at": {fp: t2}, "ok_fp": fp, "ok_at": t1}
    f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    _check(LT.success_first("pin3", [OLD, NEW]) == ([OLD, NEW], None) and LT.refused_today("pin3", NEW),
           "③ 성공 뒤 거부(거부가 최신) → 앞세우지 않음·24시간 막음")
    LT.record_failure("pin3", LT.PW_WRONG, OLD)
    _check(json.loads(f.read_text(encoding="utf-8"))["pin3"].get("ok_fp") == fp, "실패 기록이 성공 기억을 지우지 않음")
    text = f.read_text(encoding="utf-8")
    _check(not any(v in text for v in (OLD, NEW, OTHER, NEW2)), "④ 기록 파일에 비밀번호 평문 없음(지문만)")
    f.unlink(missing_ok=True)


def pin_login_reason_otp():
    print("[핀 E2] 2단계 인증 화면 — 사유 '2단계 인증 필요' 기록 + 실제 classify_login 이 '2단계 인증' 화면을 otp 로 봄")
    from coupang_analytics import login_today as LT
    from coupang_analytics.browser import WingBrowser
    LT._path(None).unlink(missing_ok=True)
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [False]
    _SPEC["wait_for_login"] = [False]
    _SPEC["classify"] = ("otp", "2단계 인증")
    _install_collector_fakes()
    _run_login_pw("pw")
    _check(LT.reasons_today() == {"pin1": LT.OTP}, "사유 = 2단계 인증 필요")

    class _Pg:   # capture.zip 실측 화면 글자(lslfgh 2026-10-15 19:54) — 인증번호 칸 없는 '방법 선택' 단계
        def __init__(self, url, body):
            self.url, self._body = url, body

        def title(self):
            return "쿠팡 윙"

        def inner_text(self, sel):
            return self._body

        def query_selector(self, sel):
            return None
    xauth = "https://xauth.coupang.com/auth/realms/seller/login-actions/authenticate?execution=x"
    wb = object.__new__(WingBrowser)
    wb.authenticated = lambda: False
    for body, want in (("2단계 인증 계정 보호를 위해 추가 인증을 진행해주세요. 휴대폰번호로 인증하기 취소", "otp"),
                       ("", "transition"),
                       ("Access Denied You don't have permission Reference #18.1d", "blocked")):
        wb.page = _Pg(xauth, body)
        _check(wb.classify_login()[0] == want, f"화면 '{body[:12] or '(빈 화면)'}' → {want}")


def pin_semi_retry_recover():
    print("[핀 F] 무인 소프트차단 → 반자동 1회 재시도로 로그인 성공 → 발견·수집")
    _SPEC.clear(); _COUNT.clear()
    # 초기 미인증 → 자동입력·대기 실패(soft) → 재시도에서 authenticated True 로 회복
    _SPEC["authenticated"] = [False, True]
    _SPEC["wait_for_login"] = [False]
    _SPEC["classify"] = ("timeout", "")
    _install_collector_fakes()
    acct, metrics, inventory, sale_status, _ub, _lv, _vm, _pid = _run_login()
    _check(acct is not None and len(acct.products) == 1, "반자동 재시도 후 수집 성공(상품 1)")
    _check(_COUNT.get("autofill", 0) == 1, "자동입력 1회(재시도는 authenticated로 회복 — 재제출 없음)")


def pin_discover_empty_uses_vendor():
    print("[핀 G] 판매분석 데이터 없음(PWTimeout) → 상품조회 vid로 계속(지표 0)")
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [True]
    _install_collector_fakes(discover_behavior="pwtimeout")
    acct, metrics, inventory, sale_status, _ub, _lv, _vm, _pid = _run_login()
    _check(acct is not None and len(acct.products) == 1, "상품조회 vid로 상품 추적(건너뛰지 않음)")
    _check(metrics == {}, "판매분석 지표는 비어 있음(당일 판매 0)")
    _check(sale_status.get(_VID) == "판매중", "판매상태는 상품조회에서 확보")


def pin_sales_history_wiring():
    print("[핀 S] 하루 단위 ① 수집 직후 판매분석 금액을 날짜별로 기록(output/판매분석_일별/{계정}/{YYYY-MM}.json)")
    import json
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [True]
    _install_collector_fakes()
    old = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            acct, metrics, *_ = P._login_and_discover(_ledger_account(), "2026-09-20", "2026-09-20",
                                                      lambda aid: "pw", lambda m: None)
            path = Path(tmp) / "output" / "판매분석_일별" / "pin1" / "2026-09.json"   # 계정 × 달 파일(D-243)
            _check(acct is not None and path.exists(), "수집 성공 뒤 날짜별 기록 파일 생성")
            day = json.loads(path.read_text(encoding="utf-8")).get("2026-09-20", {})
            _check(day.get("옵션", {}).get(_VID, {}).get("판매금액") == 125000, "그날 옵션 판매금액 = 판매분석 값")
            P._login_and_discover(_ledger_account(), "2026-09-19", "2026-09-20", lambda aid: "pw", lambda m: None)
            _check(list(json.loads(path.read_text(encoding="utf-8"))) == ["2026-09-20"], "기간 조회는 쌓지 않음")
        finally:
            os.chdir(old)


def pin_discover_failed_then_ok():
    print("[핀 H] discover 'Failed to fetch' → wing 재안착 후 1회 재시도 성공")
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [True]
    dstate = _install_collector_fakes(discover_behavior="failed_then_ok")
    acct, metrics, inventory, sale_status, _ub, _lv, _vm, _pid = _run_login()
    _check(acct is not None and metrics.get(_VID) is not None, "재시도로 지표 수집 성공")
    _check(dstate["n"] == 2, "discover 정확히 2회 호출(첫 실패→재시도)")


def pin_vendor_fallback_to_discover():
    print("[핀 I] 상품조회 실패(VendorInventoryFetchError) → 판매분석 발견으로 폴백")
    _SPEC.clear(); _COUNT.clear()
    _SPEC["authenticated"] = [True]
    _install_collector_fakes(vendor_ok=False, discover_behavior="ok")
    acct, metrics, inventory, sale_status, _ub, _lv, _vm, _pid = _run_login()
    _check(acct is not None and len(acct.products) == 1, "폴백(판매분석 발견)으로 상품 확보")
    _check(metrics.get(_VID) is not None, "판매분석 지표 전달됨")
    _check(sale_status.get(_VID) is False, "상품조회 실패 → 판매상태 RFM(isSaleSuspended=False) 폴백")


# ── 반자동 순위 상태기계 핀 ────────────────────────────────────
def _rank_wb(path: Path, *, keywords=("kw1", "kw2"), second_optionless=False, vids=("vidR",)) -> OutputWorkbook:
    """반자동 순위 구동용 최소 워크북 — 계정1·상품1(vid·키워드·최신 일자)."""
    wb = OutputWorkbook.empty()
    biz = "비즈R"
    wb.ensure_account(biz)
    wb.ensure_product_block(biz, "상품R", config.KIND_CONTRACT, list(keywords), registered="상품R")
    wb.set_product_vids(biz, "상품R", list(vids))
    if second_optionless:   # 다중옵션 2차 블록(키워드 없음) → 순위 대상 아님(건너뜀 검증)
        wb.ensure_product_block(biz, "상품R (그레이)", config.KIND_CONTRACT, [],
                                rank_rows=False, registered="상품R")
        wb.set_product_vids(biz, "상품R (그레이)", ["vidGray"])
    wb.ensure_date(biz, "2026-09-20")
    wb.save(path)
    return wb


def _install_rank_fakes(wait_results, serp=None):
    """반자동 순위 헬퍼 경계 페이크. wait_results=키워드마다 (page, blocked) 반환할 리스트(순서 소비).
    serp=(parse_serp_rank 반환 result, scanned) — 기본은 3위 발견. 미발견은 ({'제품':(None,None)}, 개수)."""
    state = {"i": 0, "kws": []}

    def fake_wait(browser, kw, should_stop, timeout):
        i = state["i"]
        state["i"] += 1
        state["kws"].append(kw)
        return wait_results[min(i, len(wait_results) - 1)]

    serp = serp if serp is not None else ({"제품": (3, None)}, 3)
    # ③순위는 pipeline_ranks 로 분리 — rank 내부 호출은 PR 네임스페이스로 resolve 되므로 PR 을 패치한다.
    PR._prefill_search = lambda browser, kw: True
    PR._search_box_present = lambda browser: True   # 정상 쿠팡 화면(검색창 있음) — IP 불량 판정은 test_proxy_patch(D-090)
    PR._submit_search = lambda browser, kw: None
    PR._wait_results_loaded = fake_wait
    PR.human_mouse = SimpleNamespace(browse_serp=lambda pg: None)
    PR.random = SimpleNamespace(uniform=lambda a, b: 0.0)   # 타이핑 후 '짧게 멈춤' pause 를 0으로(시험 단축)
    R.parse_serp_rank = lambda pg, matcher, max_rank=None: serp   # (result, scanned) 튜플
    return state


def pin_rank_success():
    print("[핀 J] 반자동 순위 정상 — 자동검색·결과로드·파싱으로 순위 기록")
    _SPEC.clear(); _COUNT.clear()
    d = Path(tempfile.mkdtemp()); path = d / "m.xlsx"
    wb = _rank_wb(path)
    pg = object()
    _install_rank_fakes([(pg, False), (pg, False)])
    logs: list[str] = []
    P._track_ranks_semi(wb, path, logs.append, lambda: False)
    joined = "\n".join(logs)
    dt = wb.latest_date("비즈R")   # apply_style 이 ISO→'월.일'로 재라벨 → 실행 후 라벨로 검증
    _check(wb.is_rank_filled("비즈R", "상품R", "kw1", dt), "kw1 순위 기록됨")
    _check(wb.is_rank_filled("비즈R", "상품R", "kw2", dt), "kw2 순위 기록됨")
    # B-1 종료 요약: 무차단이면 유지 판단·되돌림 권고 없음
    _check("[순위요약]" in joined and "차단 0" in joined, "무차단 종료 요약(측정·차단 집계)")
    _check("RANK_NAV_DELAY" not in joined, "무차단 시 간격 상향 안내 없음")


def pin_rank_not_found():
    print("[핀 J2] 반자동 순위 미발견 → '센 개수 위밖' 기록(예 '44위밖', 공란 아님=재측정 안 함)")
    _SPEC.clear(); _COUNT.clear()
    config.RANK_SEMI_AUTO_MAX_MISS = 3
    d = Path(tempfile.mkdtemp()); path = d / "m.xlsx"
    wb = _rank_wb(path)
    pg = object()
    # 페이지는 정상 로드(차단 아님)인데 상품이 그 페이지에 없음 → scanned=44 개까지 셈
    _install_rank_fakes([(pg, False), (pg, False)], serp=({"제품": (None, None)}, 44))
    P._track_ranks_semi(wb, path, lambda m: None, lambda: False)
    dt = wb.latest_date("비즈R")
    _check(wb.is_rank_filled("비즈R", "상품R", "kw1", dt), "미발견도 '기록됨'(공란 아님=같은 날 재측정 안 함)")
    row = wb._kw_row[("비즈R", "상품R", "kw1")]
    col = wb._date_col["비즈R"][dt]
    val = wb.wb["비즈R"].cell(row, col).value
    _check(val == "44위밖", f"미발견 = 센 개수 위밖('44위밖') — 실제 {val!r}")


def pin_rank_block_then_recover():
    print("[핀 K] 차단(프록시 없음) → 다음 키워드 계속 → 한 바퀴 뒤 빈 칸 다시 = 공란 없이 완주(2026-10-13)")
    _SPEC.clear(); _COUNT.clear()
    config.RANK_SEMI_AUTO_MAX_MISS = 1     # 1회 미로딩이면 곧장 차단 판정(빠른 시험)
    d = Path(tempfile.mkdtemp()); path = d / "m.xlsx"
    wb = _rank_wb(path)
    pg = object()
    logs: list[str] = []
    passes: list = []
    state = _install_rank_fakes([(None, True), (pg, False)])   # kw1 차단, 그 뒤는 모두 정상
    P._track_ranks_semi(wb, path, logs.append, lambda: False, on_pass=lambda: passes.append(1))
    joined = "\n".join(logs)
    dt = wb.latest_date("비즈R")
    _check(state["kws"] == ["kw1", "kw2", "kw1"], f"kw1 막힘 → kw2 → 다음 바퀴에 kw1 다시: {state['kws']}")
    _check(wb.is_rank_filled("비즈R", "상품R", "kw1", dt), "kw1 다음 바퀴에 채워짐(공란 없음)")
    _check(wb.is_rank_filled("비즈R", "상품R", "kw2", dt), "kw2 바로 이어서 측정됨")
    _check("2바퀴째" in joined, "빈 칸 다시 도는 바퀴 로그")
    _check(passes, "바퀴가 끝날 때 결과 반영(on_pass) 호출")
    _check("쿨다운" not in joined, "30분 쿨다운 없음")
    _check("[순위요약]" in joined and "차단감지 1회" in joined and "빈 칸 0" in joined, "요약에 차단·빈 칸 집계")
    _check("RANK_NAV_DELAY" in joined, "차단 발생 시 간격 상향 검토 안내")


def pin_rank_halt():
    print("[핀 L] 계속 차단이어도 한 키워드에 갇히지 않고 키워드를 돌아가며 시도 — 당일 중단 없음(중지 요청까지)")
    _SPEC.clear(); _COUNT.clear()
    config.RANK_SEMI_AUTO_MAX_MISS = 1
    d = Path(tempfile.mkdtemp()); path = d / "m.xlsx"
    wb = _rank_wb(path)
    logs: list[str] = []
    state = _install_rank_fakes([(None, True)])   # 계속 차단(실측 10-12 밤 '밀키트' 569회)
    P._track_ranks_semi(wb, path, logs.append, lambda: state["i"] >= 6)
    joined = "\n".join(logs)
    dt = wb.latest_date("비즈R")
    _check(state["kws"][:4] == ["kw1", "kw2", "kw1", "kw2"], f"한 키워드에 갇히지 않고 번갈아 시도: {state['kws']}")
    _check("IP 회복 불가" not in joined and "당일 중단" not in joined, "당일 중단 없음")
    _check(not wb.is_rank_filled("비즈R", "상품R", "kw1", dt), "kw1 공란(중지)")
    _check(PR.LAST_RANK.get("unfilled") == 2, f"끝 요약 빈 칸 수 {PR.LAST_RANK}")


def pin_rank_rotate_next_keyword():
    print("[핀 K2] 프록시 회전 시 막힌 키워드는 뒤로 — 새 IP 는 다음 키워드부터, 막힌 키워드는 다음 바퀴(10-12 밤 '밀키트' 13시간 갇힘 재현)")
    _SPEC.clear(); _COUNT.clear()
    config.RANK_SEMI_AUTO_MAX_MISS = 3
    d = Path(tempfile.mkdtemp()); path = d / "m.xlsx"
    wb = _rank_wb(path, keywords=("kw1", "kw2", "kw3"))
    pg = object()
    _install_rank_fakes([(pg, False)])
    seen: list = []

    def wait(browser, kw, should_stop, timeout):
        seen.append(kw)
        return (None, True) if seen.count("kw1") == 1 and kw == "kw1" else (pg, False)
    orig = (PR._wait_results_loaded, PR.drive_rank, PR.rotation_can_rotate)
    egresses: list = []

    def fake_drive(offscreen, run_once, log, should_stop=None, halt_reason=None, progress=None):
        n = 0
        while run_once(_FakeWing(), f"ip{n}") and n < 10:
            egresses.append(n)
            n += 1
    try:
        PR._wait_results_loaded, PR.drive_rank, PR.rotation_can_rotate = wait, fake_drive, (lambda: True)
        P._track_ranks_semi(wb, path, lambda m: None, lambda: False)
    finally:
        PR._wait_results_loaded, PR.drive_rank, PR.rotation_can_rotate = orig
    dt = wb.latest_date("비즈R")
    _check(seen == ["kw1", "kw2", "kw3", "kw1"], f"새 IP 는 kw2 부터·kw1 은 다음 바퀴: {seen}")
    _check(egresses == [0], f"IP 전환 1번: {egresses}")
    _check(all(wb.is_rank_filled("비즈R", "상품R", k, dt) for k in ("kw1", "kw2", "kw3")), "세 칸 모두 채워짐")


def pin_rank_unmeasurable_ends():
    print("[핀 K3] 차단·연결 장애 없이 화면만 계속 빈 키워드(검색결과 0개 등) = 한 바퀴 진전 없으면 ❌ 기록하고 ③ 마침(무한 반복 방지)")
    _SPEC.clear(); _COUNT.clear()
    config.RANK_SEMI_AUTO_MAX_MISS = 3
    d = Path(tempfile.mkdtemp()); path = d / "m.xlsx"
    wb = _rank_wb(path)
    pg = object()
    _install_rank_fakes([(pg, False)])
    orig = PR._wait_results_loaded
    PR._wait_results_loaded = lambda b, kw, s, t: (pg, False) if kw == "kw1" else (None, False)
    logs: list[str] = []
    try:
        P._track_ranks_semi(wb, path, logs.append, lambda: False)
    finally:
        PR._wait_results_loaded = orig
    joined = "\n".join(logs)
    _check(PR.LAST_RANK.get("unfilled") == 1, f"측정 불가 1칸만 남고 끝남: {PR.LAST_RANK}")
    _check("❌" in joined and "kw2" in joined, "측정 불가 키워드 ❌ 기록")


def pin_rank_proxy_down_blank():
    print("[핀 K5] 프록시 연결 장애 30번 연속(drive_rank 멈춤 True) → 못 잰 칸 = 빈 칸(❌·회색 아님) · 잰 칸 유지 · "
          "❌ '프록시 연결 장애로 순위 중단 · 못 잰 키워드 N개' 1줄 · LAST_RANK proxy_down (D-457)")
    from coupang_analytics import rank_schedule as RS
    _SPEC.clear(); _COUNT.clear()   # noqa: E702
    config.RANK_SEMI_AUTO_MAX_MISS = 3
    d = Path(tempfile.mkdtemp()); path = d / "m.xlsx"   # noqa: E702
    wb = _rank_wb(path, keywords=("kw1", "kw2", "kw3"))
    pg = object()
    _install_rank_fakes([(pg, False)])
    down = {"v": False}

    def wait(browser, kw, should_stop, timeout):   # kw1 만 재고 그 뒤 프록시 끊김(크롬 연결 오류 화면)
        down["v"] = down["v"] or kw != "kw1"
        return (pg, False) if not down["v"] else (None, False)
    orig = (PR._wait_results_loaded, PR.drive_rank, PR.rotation_can_rotate, PR._connection_down)

    def fake_drive(offscreen, run_once, log, should_stop=None, halt_reason=None, progress=None):
        run_once(_FakeWing(), "ip0")
        _check(halt_reason() == "conn" and progress() == 1, f"장애 사유 conn·잰 수 1 을 drive_rank 에 넘김 {halt_reason()} {progress()}")
        return True   # 연결 장애 30번 연속(카운터·멈춤 판정은 test_proxy_patch test_drive_rank_conn_streak_stop)
    logs: list[str] = []
    try:
        PR._wait_results_loaded, PR.drive_rank, PR.rotation_can_rotate = wait, fake_drive, (lambda: True)
        PR._connection_down = lambda b: down["v"]
        P._track_ranks_semi(wb, path, logs.append, lambda: False)
    finally:
        PR._wait_results_loaded, PR.drive_rank, PR.rotation_can_rotate, PR._connection_down = orig
    dt = wb.latest_date("비즈R")
    sh, col = wb.wb["비즈R"], wb._date_col["비즈R"][dt]
    cells = {k: sh.cell(wb._kw_row[("비즈R", "상품R", k)], col) for k in ("kw1", "kw2", "kw3")}
    _check(wb.is_rank_filled("비즈R", "상품R", "kw1", dt), "장애 전 잰 kw1 은 기록 유지")
    _check(all(cells[k].value in (None, "") for k in ("kw2", "kw3")),
           f"못 잰 칸 = 빈 칸(❌ 아님) {[cells[k].value for k in ('kw2', 'kw3')]}")
    _check(all(str(cells[k].fill.fgColor.rgb or "")[-6:] != RS.REST_RGB for k in ("kw2", "kw3")),
           "못 잰 칸은 '안 재는 칸' 회색(F2F2F2) 아님")
    errs = [m for m in logs if "❌" in m]
    _check(len(errs) == 1 and "프록시 연결 장애로 순위 중단 · 못 잰 키워드 2개" in errs[0], f"❌ 1줄 {errs}")
    _check(PR.LAST_RANK.get("proxy_down") is True and PR.LAST_RANK.get("unfilled") == 2, f"요약 {PR.LAST_RANK}")


def pin_rank_block_evidence():
    print("[핀 K4] 차단 판정 증거 저장 — 판정 단어·주소·본문 앞부분·화면 캡처, 최근 20건만")
    _SPEC.clear(); _COUNT.clear()
    d = Path(tempfile.mkdtemp())

    class _Pg:
        def inner_text(self, sel):
            return "Access Denied — 요청하신 페이지의 사용권한이 없습니다"

        def title(self):
            return "Access Denied"

        def evaluate(self, js):
            return "https://www.coupang.com/np/search?q=x"

        def screenshot(self, path):
            Path(path).write_bytes(b"png")
    orig = PR._EVIDENCE_DIR
    try:
        PR._EVIDENCE_DIR = d
        _check(PR._block_marker(_Pg()) == "사용권한", "판정 단어 = 사용권한")
        infos = [PR._save_block_evidence(_Pg(), f"키워드{i}", "사용권한") for i in range(25)]
    finally:
        PR._EVIDENCE_DIR = orig
    _check(all(i.get("file") for i in infos), f"증거 파일 이름 반환: {infos[-1]}")
    txts = sorted(d.glob("*.txt"))
    _check(len(txts) == 20 and len(list(d.glob("*.png"))) == 20, f"최근 20건만 보관: {len(txts)}")
    _check("판정 단어: 사용권한" in txts[-1].read_text(encoding="utf-8"), "판정 단어 기록")


def pin_rank_no_vid_error():
    print("[핀 R] VID 없는 상품 = ❌오류 기록·상품명으로 검색 안 함(D-030 — 쿠팡 상품은 VID 가 반드시 있음)")
    _SPEC.clear(); _COUNT.clear()
    config.RANK_SEMI_AUTO_MAX_MISS = 3
    d = Path(tempfile.mkdtemp()); path = d / "m.xlsx"
    wb = _rank_wb(path, vids=())
    logs: list[str] = []
    state = _install_rank_fakes([(object(), False)])
    P._track_ranks_semi(wb, path, logs.append, lambda: False)
    joined = "\n".join(logs)
    _check(state["i"] == 0, f"검색하지 않음({state['i']}회)")
    _check("❌" in joined and "VID 없음" in joined, "VID 없음 오류 로그")
    _check("VID 없음 1" in joined, "요약에 VID 없음 집계")


def pin_rank_skip_optionless():
    print("[핀 M] 키워드 없는 2차 옵션 블록은 순위 대상 아님(건너뜀·크래시 없음)")
    _SPEC.clear(); _COUNT.clear()
    config.RANK_SEMI_AUTO_MAX_MISS = 3
    d = Path(tempfile.mkdtemp()); path = d / "m.xlsx"
    wb = _rank_wb(path, second_optionless=True)
    pg = object()
    _install_rank_fakes([(pg, False), (pg, False)])
    P._track_ranks_semi(wb, path, lambda m: None, lambda: False)
    dt = wb.latest_date("비즈R")
    _check(wb.is_rank_filled("비즈R", "상품R", "kw1", dt), "대표 블록 순위 기록됨")
    _check(not wb.has_keyword_section("비즈R", "상품R (그레이)"), "2차 블록=키워드 구역 없음(건너뜀)")


def pin_rank_skip_suspended():
    print("[핀 P2] 판매중지 상품은 순위 검색 제외(rank_suppressed)")
    _SPEC.clear(); _COUNT.clear()
    config.RANK_SEMI_AUTO_MAX_MISS = 3
    d = Path(tempfile.mkdtemp()); path = d / "m.xlsx"
    wb = _rank_wb(path)                                  # 상품R · kw1/kw2 · vid vidR
    wb.apply_sale_status("비즈R", {"vidR": True})        # True → 판매중지
    wb.save(path)
    _check(wb.rank_suppressed("비즈R", "상품R"), "판매중지 → rank_suppressed True")
    pg = object()
    _install_rank_fakes([(pg, False), (pg, False)])
    P._track_ranks_semi(wb, path, lambda m: None, lambda: False)
    dt = wb.latest_date("비즈R")
    _check(not wb.is_rank_filled("비즈R", "상품R", "kw1", dt), "판매중지 상품 kw1 순위 미기록(건너뜀)")
    _check(not wb.is_rank_filled("비즈R", "상품R", "kw2", dt), "판매중지 상품 kw2 순위 미기록(건너뜀)")


class _FakeSubmitPage:
    """_submit_search 구동용 최소 페이지 — Enter·evaluate 호출 기록(이중 제출 방지 핀 전용).

    nav_on_enter=True 면 Enter 가 검색 네비를 성공시킨 것으로 보고 location.href 를 /np/search?q=kw 로 바꾼다
    (실제 Enter 통과 재현). evaluate 가 location.href 를 묻는 JS 면 현재 href 를, 그 외(=_SUBMIT_JS 폴백)면
    submit_fallback 을 센다 — '네비가 됐는데도 폼 재제출' 을 관측한다."""
    def __init__(self, kw: str, nav_on_enter: bool, slow: bool = False, destroyed: bool = False):
        from urllib.parse import quote
        self._kw, self._nav, self._quote = kw, nav_on_enter, quote
        self._slow, self._leaving, self._watch = slow, False, False   # slow = 검색은 나갔는데 응답이 아직(주소 그대로)
        self._destroyed = destroyed           # 출발 뒤 첫 읽기가 응답까지 멈췄다가 오류(실제 Chrome 실측)
        self._href = "https://www.coupang.com/"
        self.enter_pressed = 0
        self.submit_fallback = 0
        self.keyboard = SimpleNamespace(press=self._press)

    def _press(self, key):
        if key == "Enter":
            self.enter_pressed += 1
            self._leaving = self._watch and self._nav   # 표시를 Enter 앞에 걸었을 때만 '떠남'이 보임
            if self._nav and not self._slow:
                self._href = f"https://www.coupang.com/np/search?q={self._quote(self._kw)}&page=1"

    def evaluate(self, js, *a):
        if js == PR._STARTED_JS:
            if self._destroyed:
                self._destroyed, self._leaving = False, False   # 새 화면 = 표시 없음
                time.sleep(config.RANK_SUBMIT_CONFIRM_SEC + 0.1)
                raise RuntimeError("Execution context was destroyed, most likely because of a navigation")
            return [self._href, self._leaving]
        if js == PR._WATCH_LEAVE_JS:
            self._watch = True
            return None
        self.submit_fallback += 1   # _SUBMIT_JS = 버튼클릭/폼submit 폴백
        return True

    @property
    def url(self):
        return self._href


# 모듈 로드 시점의 **진짜** _submit_search(앞 핀들이 _install_rank_fakes 로 스텁을 덮어쓰므로 캡처해 둔다).
_REAL_SUBMIT_SEARCH = PR._submit_search


def pin_submit_no_double_on_nav():
    print("[핀 Q] 자동제출 — Enter로 네비 시작되면 JS submit 폴백 안 함(이중 검색요청 방지)")
    saved = getattr(config, "RANK_SUBMIT_CONFIRM_SEC", 2.0)
    try:
        config.RANK_SUBMIT_CONFIRM_SEC = 2.0
        pg = _FakeSubmitPage("무선 이어폰", nav_on_enter=True)
        _REAL_SUBMIT_SEARCH(SimpleNamespace(page=pg), "무선 이어폰")
        _check(pg.enter_pressed == 1, "Enter 1회 입력")
        _check(pg.submit_fallback == 0, "네비 확인됨 → 폼 submit 폴백 미발생(이중요청 없음)")
    finally:
        config.RANK_SUBMIT_CONFIRM_SEC = saved


def pin_submit_slow_response_once():
    print("[핀 Q3] 자동제출 — 검색은 나갔는데 응답이 2초보다 늦음(주소 그대로) → 다시 제출 안 함(D-467 · 12-15 재현 = 요청 2번)")
    saved = getattr(config, "RANK_SUBMIT_CONFIRM_SEC", 2.0)
    try:
        config.RANK_SUBMIT_CONFIRM_SEC = 0.3
        for destroyed in (False, True):
            pg = _FakeSubmitPage("무선 이어폰", nav_on_enter=True, slow=True, destroyed=destroyed)
            again = _REAL_SUBMIT_SEARCH(SimpleNamespace(page=pg), "무선 이어폰")
            _check(pg.enter_pressed == 1 and pg.submit_fallback == 0 and again is False,
                   f"느린 응답({'읽기가 멈췄다 오류' if destroyed else '떠나는 중 표시'}) = 요청 1번(버튼 제출 {pg.submit_fallback})")
    finally:
        config.RANK_SUBMIT_CONFIRM_SEC = saved


def pin_rank_same_keyword_once():
    print("[핀 Q4] 같은 키워드를 쓰는 다른 상품 = 검색 1번으로 함께 기록 · 띄어쓰기 다르면 따로 · VID 없음·판매중지 = 안 적음(D-467)")
    _SPEC.clear(); _COUNT.clear()
    d = Path(tempfile.mkdtemp()); path = d / "m.xlsx"
    wb = _rank_wb(path, keywords=("타프", "캠핑타프"))
    for biz, vids, kws in (("비즈S", ["v2"], ["타프", "캠핑 타프"]), ("비즈없음", [], ["타프"]), ("비즈중지", ["v4"], ["타프"])):
        wb.ensure_account(biz)
        wb.ensure_product_block(biz, "상품", config.KIND_CONTRACT, kws, registered="상품")
        if vids:
            wb.set_product_vids(biz, "상품", vids)
        wb.ensure_date(biz, "2026-09-20")
    wb.set_sale_status("비즈중지", "상품", "판매중지")
    wb.save(path)
    pg = object()
    logs: list[str] = []
    state = _install_rank_fakes([(pg, False)])
    R.parse_serp_rank = lambda pg, matcher, max_rank=None: ({"제품": (7 if "v2" in matcher else 3, None)}, 50)
    old, PR._rank_matcher = PR._rank_matcher, (lambda vids: list(vids))
    try:
        P._track_ranks_semi(wb, path, logs.append, lambda: False)
    finally:
        PR._rank_matcher = old
    _check(sorted(state["kws"]) == ["캠핑 타프", "캠핑타프", "타프"], f"'타프' 검색 1번 · 띄어쓰기 다른 키워드는 따로: {state['kws']}")

    def val(biz, pname, kw):
        col = wb._date_col[biz][wb.latest_date(biz)]
        return wb.wb[biz].cell(wb._kw_row[(biz, pname, kw)], col).value
    _check((val("비즈R", "상품R", "타프"), val("비즈S", "상품", "타프")) == ("3위", "7위"), "상품마다 자기 순위로 기록")
    _check(val("비즈없음", "상품", "타프") in (None, "") and val("비즈중지", "상품", "타프") in (None, ""), "VID 없음·판매중지 = 빈 칸 그대로")
    joined = "\n".join(logs)
    _check("측정 4건" in joined and "검색 3번" in joined and "함께 읽음 1건" in joined, "요약 = 측정 4 · 검색 3 · 함께 1")


def pin_submit_fallback_on_no_nav():
    print("[핀 Q2] 자동제출 — Enter가 폼을 못 넘기면 JS submit 폴백 1회(진짜 폴백 유지)")
    saved = getattr(config, "RANK_SUBMIT_CONFIRM_SEC", 2.0)
    try:
        config.RANK_SUBMIT_CONFIRM_SEC = 0.0   # 네비 대기 없이 즉시 폴백 판정(시험 단축)
        pg = _FakeSubmitPage("무선 이어폰", nav_on_enter=False)
        _REAL_SUBMIT_SEARCH(SimpleNamespace(page=pg), "무선 이어폰")
        _check(pg.enter_pressed == 1, "Enter 1회 입력")
        _check(pg.submit_fallback == 1, "네비 안 됨 → 폼 submit 폴백 1회(검색 보장)")
    finally:
        config.RANK_SUBMIT_CONFIRM_SEC = saved


def pin_rank_delay_override():
    """설정 탭 순위 간격(config.json rank/nav_delay_min|max) → config.apply_rank_nav_delay_override 가
    파이프라인 간격을 덮어씀. 미설정=기본 유지·무효값=기본 유지+로그(silent 아님). appconfig.get 만 모킹."""
    from coupang_analytics import appconfig
    saved = (config.RANK_NAV_DELAY_MIN_SEC, config.RANK_NAV_DELAY_MAX_SEC)
    orig_get = appconfig.get
    logs: list = []
    try:
        store = {}
        appconfig.get = lambda k, d="": store.get(k, d)
        # 미설정 = 기본 유지·no-op
        config.RANK_NAV_DELAY_MIN_SEC, config.RANK_NAV_DELAY_MAX_SEC = 45, 75
        _check(config.apply_rank_nav_delay_override(logs.append) is False, "미설정 → False(기본 유지)")
        _check((config.RANK_NAV_DELAY_MIN_SEC, config.RANK_NAV_DELAY_MAX_SEC) == (45, 75), "미설정 시 간격 불변")
        # 유효값 적용
        store = {"rank/nav_delay_min": "90", "rank/nav_delay_max": "120"}
        _check(config.apply_rank_nav_delay_override(logs.append) is True, "유효 설정 → True")
        _check((config.RANK_NAV_DELAY_MIN_SEC, config.RANK_NAV_DELAY_MAX_SEC) == (90, 120), "간격 90~120 적용")
        # 무효값(정수 아님) = 기본 유지 + 로그(silent 아님)
        config.RANK_NAV_DELAY_MIN_SEC, config.RANK_NAV_DELAY_MAX_SEC = 45, 75
        store = {"rank/nav_delay_min": "abc", "rank/nav_delay_max": "x"}
        _check(config.apply_rank_nav_delay_override(logs.append) is False, "무효(정수 아님) → False")
        _check((config.RANK_NAV_DELAY_MIN_SEC, config.RANK_NAV_DELAY_MAX_SEC) == (45, 75), "무효 시 간격 불변")
        # 범위 밖(min>max)
        store = {"rank/nav_delay_min": "100", "rank/nav_delay_max": "50"}
        _check(config.apply_rank_nav_delay_override(logs.append) is False, "min>max → False")
        _check(any("순위간격" in m for m in logs), "무효/미설정 아닌 문제는 로그로 알림(조용히 넘기지 않음)")
    finally:
        appconfig.get = orig_get
        config.RANK_NAV_DELAY_MIN_SEC, config.RANK_NAV_DELAY_MAX_SEC = saved
    print("  ✅ pin_rank_delay_override — 설정 순위 간격 오버라이드(적용·미설정·무효·범위밖)")


class _FakeSalesPage:
    """판매분석 화면 페이크 — 실측(2026-10-14 wavetech) 메뉴: '엑셀 다운로드' → '기간별 판매'·'상품별 판매'.
    get_by_text 는 Playwright 기본처럼 부분 일치 — 화면에 없는 글자면 wait_for 가 PWTimeout."""
    LABELS = ("엑셀 다운로드", "기간별 판매", "상품별 판매")

    def __init__(self):
        self.clicked: list = []
        self.url = ""
        self.context = SimpleNamespace(new_cdp_session=lambda pg: SimpleNamespace(send=lambda *a, **k: None,
                                                                                    on=lambda *a, **k: None))

    def expect_response(self, pred, timeout=0):
        from contextlib import nullcontext
        return nullcontext()

    def goto(self, url, **kw):
        self.url = url

    def wait_for_timeout(self, ms):
        pass

    def get_by_text(self, text):
        page, hit = self, next((x for x in self.LABELS if text in x), None)

        class _Loc:
            def wait_for(self, **kw):
                if hit is None:
                    raise PWTimeout(f"'{text}' 화면에 없음")

            def click(self, **kw):
                page.clicked.append(hit)
        return SimpleNamespace(first=_Loc())


def pin_sales_excel_menu():
    print("[핀 X] 판매분석 엑셀 받기 — 메뉴 이름 실측('상품별 판매'·'기간별 판매')·menu 인자로 둘 다 받음")
    orig_wait = C._wait_new_xlsx
    try:
        C._wait_new_xlsx = lambda d, t, log, ev, page: Path(d) / "x.xlsx"
        with tempfile.TemporaryDirectory() as tmp:
            pg = _FakeSalesPage()
            C.download_report(pg, "2026-09-01", "2026-09-30", out_dir=tmp)
            _check(pg.clicked == ["엑셀 다운로드", "상품별 판매"], f"기본 = 상품별 판매 클릭: {pg.clicked}")
            _check("start_date=2026-09-01&end_date=2026-09-30" in pg.url, "조회 기간 주소")
            pg = _FakeSalesPage()
            C.download_report(pg, "2026-09-01", "2026-09-30", out_dir=tmp, menu="기간별 판매")
            _check(pg.clicked == ["엑셀 다운로드", "기간별 판매"], f"menu=기간별 판매 클릭: {pg.clicked}")
    finally:
        C._wait_new_xlsx = orig_wait
    print("  ✅ pin_sales_excel_menu — 상품별(기본)·기간별 메뉴 클릭")


def pin_rank_sales_sheet_run_date():
    print("[핀 T47-1] ③ 이 자정 넘어 시작해도 통합판매현황 '전일' = 실행 날짜 전날(달력 날짜 아님 · output (37) 11-13 06:22 0원 덮임)")
    from datetime import date
    got: list = []
    names = ("_load_latest_wb", "inject_company_stock", "refresh_sales_sheet", "_track_ranks_semi", "push_gsheet",
             "_log_quality_summary", "ensure_sales_date_basis")
    orig = {n: getattr(PR, n) for n in names + ("rank_schedule",)}
    groups: list = []
    try:
        PR._load_latest_wb = lambda out: (SimpleNamespace(apply_style=lambda: None, save=lambda p: None), Path("m.xlsx"))
        PR.rank_schedule = SimpleNamespace(refresh_groups=lambda wb, day, log: groups.append(day))   # 묶음 = 그 실행의 칸(D-368)
        PR.ensure_sales_date_basis = lambda out, log: "이미 판매일 기준"
        PR.inject_company_stock = lambda *a, **k: None
        PR.refresh_sales_sheet = lambda wb, out, log, today=None: got.append(today)
        PR._track_ranks_semi = lambda *a, **k: Path("m.xlsx")
        PR.push_gsheet = lambda *a, **k: None
        PR._log_quality_summary = lambda *a, **k: None
        PR.track_ranks_stage(on_log=lambda m: None, date_label="2026-11-11", run_date=date(2026, 11, 12))
        _check(got == [date(2026, 11, 12)], f"실행 날짜(11-12)를 넘김 → 전일 = 11-11 {got}")
        _check(groups == [date(2026, 11, 11)], f"묶음 갱신 날짜 = 실행(11-12)의 칸 11-11(D-368·D-369) {groups}")
        PR.track_ranks_stage(on_log=lambda m: None)
        _check(got[-1] is None, "순위 탭 단독(실행 날짜 없음) = 기존대로 오늘 기준")
    finally:
        for n, f in orig.items():
            setattr(PR, n, f)


def _split_wb(start, *, measured=True):
    """계정 3개(같은 무게 · 상품 1·키워드 2) + 가상사에 체험단 상품 1 — 시작일 전 날짜에 기록이 있으면 '잰 적 있음'."""
    from datetime import timedelta
    from coupang_analytics import rank_schedule as RS
    wb = OutputWorkbook.empty()
    before = (start - timedelta(days=1)).isoformat()
    for biz, aid in (("가상사", "id_a"), ("나상사", "id_b"), ("다상사", "id_c")):
        wb.ensure_account(biz)
        wb.set_account_id(biz, aid)
        wb.ensure_product_block(biz, f"{biz}상품", config.KIND_CONTRACT, ["k1", "k2"], registered=f"{biz}상품")
        wb.set_product_vids(biz, f"{biz}상품", [f"v_{aid}"])
        if measured:
            for kw in ("k1", "k2"):
                wb.set_keyword_rank(biz, f"{biz}상품", kw, before, 5)
    wb.ensure_product_block("가상사", "체험", config.KIND_CONTRACT, ["t1"], registered="체험")
    wb.set_product_vids("가상사", "체험", ["v_t"])
    wb.set_keyword_rank("가상사", "체험", "t1", before, 9)
    RS.refresh_groups(wb, start)
    return wb


def pin_rank_split_schedule():
    print("[핀 R1] ③ 순위 계정 2묶음 격일 — 처음 배정 = 키워드 수 고르게 · 날짜마다 한 묶음 · 체험단 시작일 포함 10일 매일 · "
          "새 키워드 첫 측정 · 시작일 전 = 전부 · 새 계정 = 가벼운 묶음 · 사라진 계정 줄 지움 (D-257 · 격일 D-362)")
    from datetime import date, timedelta
    from coupang_analytics import rank_schedule as RS
    from coupang_analytics.workbook_common import _RANKGRP_SHEET
    start = date.today() - timedelta(days=20)
    day = lambda n: (start + timedelta(days=n)).isoformat()   # noqa: E731
    _check(RS.GROUPS == 2 and RS.PROMO_DAYS == 10, f"격일 · 체험단 10일 {RS.GROUPS} {RS.PROMO_DAYS}")
    _check(RS.assign({"a": 10, "b": 9, "c": 8, "d": 7, "e": 1}, {}) == {"a": 0, "b": 1, "c": 1, "d": 0, "e": 0},
           "큰 것부터 가장 가벼운 묶음(10+7+1 | 9+8 · 동률 = 앞 묶음)")
    _check(RS.assign({"a": 10, "b": 9, "c": 8, "d": 7, "e": 1}, {}, 3) == {"a": 0, "b": 1, "c": 2, "d": 2, "e": 1},
           "묶음 수 3(옛 기간 함수 그대로) = 10 | 9+1 | 8+7")
    _check(RS.assign({"a": 10, "b": 9, "n": 50}, {"a": 1, "b": 0}) == {"a": 1, "b": 0, "n": 0},
           "기존 배정 그대로 · 새 열쇠만 가벼운 묶음")
    wb = _split_wb(start)
    plan = RS.load_plan(wb)
    _check(plan.start is None and plan.start2 == start and sorted(plan.groups2.values()) == [0, 1, 1],
           f"처음 = 격일 시작일만·3계정 2묶음 {plan.start} {plan.groups2}")
    _check(plan.groups2["id_a"] == 0, f"가장 무거운 계정(체험단 포함 3키워드) = 가 묶음 {plan.groups2}")
    _check(_RANKGRP_SHEET not in wb.account_sheets() and wb.wb[_RANKGRP_SHEET].sheet_state == "hidden",
           "숨긴 시트 · 계정 시트 아님(구글시트에 안 올라감)")
    turn: dict = {}
    for k, biz in (("id_a", "가상사"), ("id_b", "나상사"), ("id_c", "다상사")):
        turn.setdefault(plan.groups2[k], []).append(biz)
    promo = start + timedelta(days=4)
    wb.set_promo_start("가상사", "체험", promo.isoformat())   # 체험단 시작 = 4일째 → 4~13일째 매일
    for n in range(0, 16):
        got = sorted({(b, p) for b, p, _k in PR._unfilled(wb, day(n))})
        want = {(b, f"{b}상품") for b in turn[n % 2]}
        if 4 <= n <= 13 or n % 2 == plan.groups2["id_a"]:
            want.add(("가상사", "체험"))
        _check(got == sorted(want), f"{n}일째 = {turn[n % 2]} 묶음만 + 체험단(4~13일째 매일) {got}")
    old = sorted({b for b, _p, _k in PR._unfilled(wb, (start - timedelta(days=2)).isoformat())})
    _check(old == ["가상사", "나상사", "다상사"], f"시작일 전 날짜 = 전부 잼 {old}")
    wb.ensure_product_block("나상사", "새상품", config.KIND_CONTRACT, ["new1"], registered="새상품")
    wb.set_product_vids("나상사", "새상품", ["v_new"])
    rest_day = next(n for n in range(1, 4) if "나상사" not in turn[n % 2])
    got = [(p, k) for b, p, k in PR._unfilled(wb, day(rest_day)) if b == "나상사"]
    _check(got == [("새상품", "new1")], f"쉬는 날에도 기록 없는 새 키워드는 잼 · 기존 키워드는 안 잼 {got}")
    wb.ensure_account("라상사")
    wb.set_account_id("라상사", "id_d")
    wb.ensure_product_block("라상사", "라상품", config.KIND_CONTRACT, ["d1"], registered="라상품")
    wb.set_product_vids("라상사", "라상품", ["v_d"])
    del wb.wb["다상사"]
    logs: list = []
    p2 = RS.refresh_groups(wb, start + timedelta(days=30), logs.append)
    _check(p2.start2 == start and p2.groups2["id_a"] == plan.groups2["id_a"]
           and p2.groups2["id_b"] == plan.groups2["id_b"], f"다시 불러도 격일 시작일·기존 묶음 그대로 {p2.groups2}")
    _check("id_c" not in p2.groups2 and p2.groups2["id_d"] == 0,
           f"사라진 계정 줄 지움 · 새 계정 = 가장 가벼운 묶음(가 3 = 나 3 동률 → 앞 묶음) {p2.groups2}")
    _check(any("[순위 묶음]" in m and "새 계정 라상사" in m for m in logs), f"로그에 오늘 묶음·새 계정 {logs}")


def pin_rank_split_rest_not_blank():
    print("[핀 R2] 쉬는 칸 = ③ 검색 안 함 · 빈 칸 수에 안 셈 · 데이터점검 '순위 공란' 제외 (D-257)")
    from datetime import date, timedelta
    from coupang_analytics import rank_schedule as RS
    _SPEC.clear(); _COUNT.clear()
    start = date.today() - timedelta(days=1)               # 오늘 = 2일째 → 오늘 차례 = (1 mod 2) 묶음
    d = Path(tempfile.mkdtemp()); path = d / "s.xlsx"
    wb = _split_wb(start)
    plan = RS.load_plan(wb)
    on = [b for k, b in (("id_a", "가상사"), ("id_b", "나상사"), ("id_c", "다상사")) if plan.groups2[k] == 1]
    _check(on == ["나상사", "다상사"], f"나 묶음 = 가벼운 두 계정 {plan.groups2}")
    for b in ("가상사", "나상사", "다상사"):
        wb.ensure_date(b, date.today().isoformat())
    wb.save(path)
    pg = object()
    st = _install_rank_fakes([(pg, False)] * 10)
    P._track_ranks_semi(wb, path, lambda m: None, lambda: False)
    _check(sorted(st["kws"]) == ["k1", "k2"], f"오늘 묶음({on})만 잼 · 두 계정이 같은 키워드 = 검색 1번씩(D-467) {st['kws']}")
    today = wb.latest_date("가상사")
    filled = [(b, p, k) for b in ("가상사", "나상사", "다상사") for p in wb.products_of(b) for k in wb.product_keywords(b, p)
              if wb.is_rank_filled(b, p, k, wb.latest_date(b))]
    _check(len(filled) == 4 and not [x for x in filled if x[0] == "가상사"],
           f"칸은 4개 다 채움 · 쉬는 계정 칸(키워드 {wb.product_keywords('가상사', wb.products_of('가상사')[0])} · {today})은 함께 읽기로도 안 채움 {filled}")
    _check(PR.LAST_RANK.get("unfilled") == 0, f"쉬는 계정 빈 칸은 빈 칸 수 0 {PR.LAST_RANK}")
    q = wb.data_quality_summary()
    _check(q["products"] == 4 and q["active_blank_rank"] == 0, f"쉬는 상품(가상사 2개)은 '판매중인데 순위 공란'에 안 셈 {q}")


def pin_rank_two_periods():
    print("[핀 R3] 3일 간격 → 격일 두 기간 보존(D-362 · 통제 세션 11-19) — 옛 숨긴 시트(B1·C열) 그대로 · 격일 시작일 전 칸 = 옛 3묶음 "
          "판정(회색 유지) · 그 뒤 = 격일 · 새 계정은 옛 기간에 안 들어감 · 옛 코드가 읽는 칸 안 바뀜(되돌려도 안전)")
    from datetime import date, timedelta
    from coupang_analytics import rank_schedule as RS
    from coupang_analytics.workbook_common import _RANKGRP_SHEET
    start3, start2 = date.today() - timedelta(days=20), date.today() - timedelta(days=10)
    wb = OutputWorkbook.empty()
    before = (start3 - timedelta(days=1)).isoformat()
    for biz, aid in (("가상사", "id_a"), ("나상사", "id_b"), ("다상사", "id_c")):
        wb.ensure_account(biz)
        wb.set_account_id(biz, aid)
        wb.ensure_product_block(biz, f"{biz}상품", config.KIND_CONTRACT, ["k1", "k2"], registered=f"{biz}상품")
        wb.set_product_vids(biz, f"{biz}상품", [f"v_{aid}"])
        for kw in ("k1", "k2"):
            wb.set_keyword_rank(biz, f"{biz}상품", kw, before, 5)
    ws = wb.wb.create_sheet(_RANKGRP_SHEET)          # 옛 코드(3일 간격)가 쓴 꼴 그대로
    ws.sheet_state = "hidden"
    ws.cell(1, 1, "시작일"); ws.cell(1, 2, start3.isoformat())
    for c, h in enumerate(("사업자", "계정ID", "묶음", "배정일"), 1):
        ws.cell(2, c, h)
    old = {"id_a": "가", "id_b": "나", "id_c": "다"}
    for i, (key, biz) in enumerate((("id_a", "가상사"), ("id_b", "나상사"), ("id_c", "다상사")), 3):
        for c, v in enumerate((biz, key, old[key], start3.isoformat()), 1):
            ws.cell(i, c, v)
    wb.ensure_account("라상사")                       # 격일 뒤에 생긴 계정
    wb.set_account_id("라상사", "id_d")
    wb.ensure_product_block("라상사", "라상품", config.KIND_CONTRACT, ["d1"], registered="라상품")
    wb.set_product_vids("라상사", "라상품", ["v_d"])
    wb.set_keyword_rank("라상사", "라상품", "d1", before, 7)
    logs: list = []
    plan = RS.refresh_groups(wb, start2, logs.append)
    ws = wb.wb[_RANKGRP_SHEET]
    _check(plan.start == start3 and plan.start2 == start2 and plan.groups == {"id_a": 0, "id_b": 1, "id_c": 2},
           f"옛 시작일·옛 3묶음 그대로 + 격일 시작일 {plan.start} {plan.start2} {plan.groups}")
    _check(ws.cell(1, 2).value == start3.isoformat() and ws.cell(1, 4).value == start2.isoformat(),
           "숨긴 시트 B1 = 옛 시작일 그대로 · D1 = 격일 시작일")
    rows = {ws.cell(r, 2).value: (ws.cell(r, 3).value, ws.cell(r, 5).value) for r in range(3, ws.max_row + 1)}
    _check({k: v[0] for k, v in rows.items() if v[0]} == old, f"C열(옛 코드가 읽는 칸) = 옛 묶음 그대로 {rows}")
    _check(rows["id_d"][0] in (None, "") and rows["id_d"][1] in RS.NAMES, f"새 계정 = 격일 묶음만(옛 기간 없음) {rows}")
    _check(set(plan.groups2) == {"id_a", "id_b", "id_c", "id_d"} and set(plan.groups2.values()) == {0, 1},
           f"격일 = 전 계정 2묶음 새 배정 {plan.groups2}")
    _check(any("처음 배정(격일 시작일" in m for m in logs), f"로그 = 격일 처음 배정 {logs}")
    biz_of = {"id_a": "가상사", "id_b": "나상사", "id_c": "다상사", "id_d": "라상사"}

    def due(n):
        return sorted({b for b, _p, _k in PR._unfilled(wb, (start3 + timedelta(days=n)).isoformat())})
    for n in range(0, 10):                           # 3일 간격 기간 = 옛 묶음 차례 + 새 계정은 매일(그 기간 배정 없음)
        want = sorted({biz_of[k] for k, g in plan.groups.items() if g == n % 3} | {"라상사"})
        _check(due(n) == want, f"옛 기간 {n}일째 = 옛 3묶음 차례 {due(n)} ≠ {want}")
    for n in range(10, 16):                          # 격일 기간
        want = sorted(biz_of[k] for k, g in plan.groups2.items() if g == (n - 10) % 2)
        _check(due(n) == want, f"격일 {n - 10}일째 = 격일 묶음 차례 {due(n)} ≠ {want}")
    _check(due(-2) == ["가상사", "나상사", "다상사", "라상사"], "옛 시작일 전 = 전부 잼")
    again = RS.refresh_groups(wb, start2 + timedelta(days=3))
    _check(again.start2 == start2 and again.groups2 == plan.groups2 and again.groups == plan.groups,
           "다시 불러도 두 기간 그대로")
    ws2 = wb.wb[_RANKGRP_SHEET]                      # 옛 코드 읽기(B1 + C열 가·나·다)로 새 시트를 읽어도 옛 배정 그대로
    legacy = {ws2.cell(r, 2).value: ("가", "나", "다").index(ws2.cell(r, 3).value)
              for r in range(3, ws2.max_row + 1) if ws2.cell(r, 3).value in ("가", "나", "다")}
    _check(ws2.cell(1, 2).value == start3.isoformat() and legacy == {"id_a": 0, "id_b": 1, "id_c": 2},
           f"되돌림 안전 — 옛 코드가 읽는 값 {legacy}")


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
    print("=" * 60)
    print("  [완료] 핀 테스트 모두 통과")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
