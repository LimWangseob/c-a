"""핀(로그인·발견·반자동 순위) — pin_session_reuse ~ pin_rank_unmeasurable_ends (20개).

pin_login_ranks.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 pin_login_ranks.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from pin_login_ranks_common import (  # noqa: E402
    _COUNT, _FILLED, _FakeWing, _SPEC, _check, _install_rank_fakes, _rank_wb)

import os
import tempfile
from pathlib import Path

from coupang_analytics import config  # noqa: E402
from coupang_analytics import collector as C  # noqa: E402
from coupang_analytics import collector_model as CM  # noqa: E402
from coupang_analytics import pipeline as P  # noqa: E402
from coupang_analytics import pipeline_ranks as PR  # noqa: E402  (③순위 분리 — rank 내부 patch 대상)
from coupang_analytics import pipeline_ranks_page as RP  # noqa: E402
from coupang_analytics import pipeline_sales as PS  # noqa: E402  (①판매/로그인 분리 — 로그인 내부 patch 대상)
from coupang_analytics import pipeline_login as PL  # noqa: E402
from coupang_analytics.input_list import Account, Option, Product  # noqa: E402
from coupang_analytics.report import OptionMetric  # noqa: E402
from playwright.sync_api import TimeoutError as PWTimeout  # noqa: E402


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
    CM.sale_status_by_vid = fake_sale_status_by_vid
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
        PL._login_with_candidates(b, _ledger_account(), ["pw"], logs.append, login=True, semi=False, wait_otp=True)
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
    orig = (RP._wait_results_loaded, PR.drive_rank, PR.rotation_can_rotate)
    egresses: list = []

    def fake_drive(offscreen, run_once, log, should_stop=None, halt_reason=None, progress=None):
        n = 0
        while run_once(_FakeWing(), f"ip{n}") and n < 10:
            egresses.append(n)
            n += 1
    try:
        RP._wait_results_loaded, PR.drive_rank, PR.rotation_can_rotate = wait, fake_drive, (lambda: True)
        P._track_ranks_semi(wb, path, lambda m: None, lambda: False)
    finally:
        RP._wait_results_loaded, PR.drive_rank, PR.rotation_can_rotate = orig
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
    orig = RP._wait_results_loaded
    RP._wait_results_loaded = lambda b, kw, s, t: (pg, False) if kw == "kw1" else (None, False)
    logs: list[str] = []
    try:
        P._track_ranks_semi(wb, path, logs.append, lambda: False)
    finally:
        RP._wait_results_loaded = orig
    joined = "\n".join(logs)
    _check(PR.LAST_RANK.get("unfilled") == 1, f"측정 불가 1칸만 남고 끝남: {PR.LAST_RANK}")
    _check("❌" in joined and "kw2" in joined, "측정 불가 키워드 ❌ 기록")
