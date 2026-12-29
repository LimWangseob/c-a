"""T-214 A 실측판(rank_probe · D-487 후보) 오프라인 검증 — 실 브라우저·실 API 없음, 결정적.

판정 기준(인계 12-29)
① 순위 동작 변화 0: 가짜 브라우저(page·context)로 같은 키워드 흐름(세션 3개 · 나중 차단 1번 · 첫 검색 차단 1번)을
   측정 켬/끔 두 번 돌려 검색 탭 메서드 호출 순서·대기 값(random 고정)·요청 수·페이지 evaluate 수·순위 기록이 같고,
   다른 점은 나중 차단 뒤 새 탭 IP 확인 1번(새 탭 열기·인증·에코 1번·닫기)뿐임을 본다.
② 가짜 쿠키 값에 표시 문자열을 넣고 로그·stdout·stderr·logging·예외 메시지 어디에도 그 문자열이 없음을 본다(예외는 이름만).
실행: python tools/verify_rank_probe_offline.py · 게이트 = tools/pin_login_ranks.py 가 main() 을 부름(run_checks CHECKS).
"""
from __future__ import annotations

import contextlib
import io
import logging
import random
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from coupang_analytics import config  # noqa: E402
from coupang_analytics import pipeline_ranks as PR  # noqa: E402
from coupang_analytics import pipeline_ranks_page as RP  # noqa: E402
from coupang_analytics import proxy_blocklist as bl  # noqa: E402
from coupang_analytics import proxy_pool  # noqa: E402
from coupang_analytics import rank as R  # noqa: E402
from coupang_analytics import rank_probe  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402

# 실제 화면 함수(다른 핀이 바꿔 끼우기 전 값 — 이 모듈은 pin_login_ranks 맨 위에서 먼저 import 됨)
_REAL_RP = {n: getattr(RP, n) for n in ("_prefill_search", "_search_box_present", "_connection_down", "_submit_search",
                                         "_wait_results_loaded")}
SECRET = "T214SECRETMARK"
CHROME = "131.0.6778.86"
_PROXIES = ["http://a:1", "http://b:1", "http://c:1"]                # 고르는 순서는 proxy_pool 점수식 — IP 는 세션 순서로 줌
_EGRESS = {"S1": "1.1.1.1", "S2": "2.2.2.2", "S3": "3.3.3.3"}
_TAB_IP = {"S1": "1.1.1.9"}                                          # 나중 차단 뒤 업체가 IP 를 바꾼 경우
_ABCK = {"S1": ("-1", "0"), "S2": (None, "-1"), "S3": ("0", "0")}    # 세션별 (첫 Enter 전, 뒤) 둘째 칸
_JS = {RP._SEARCH_BOX_JS: "검색창?", RP._WATCH_LEAVE_JS: "출발표시", RP._STARTED_JS: "출발?", RP._SUBMIT_JS: "버튼제출",
       PR._SEMI_BANNER_JS: "빨간띠", "() => location.href": "주소", "() => document.readyState": "readyState",
       "() => document.body ? document.body.innerText : ''": "본문"}
EV: list = []      # (탭, 동작, 내용) — 페이지·브라우저 메서드 호출 순서
CDP: list = []     # (탭, CDP 명령) — 측정만 쓰는 CDP(페이지 메서드 아님)
WAITS: list = []   # _interruptible_sleep 대기 값(검색 사이 45~75·Enter 앞 0.5~1.4)
OUTCOMES: list = []


def _check(cond: bool, msg: str) -> None:
    print(f"    {'[통과]' if cond else '[실패]'} {msg}")
    if not cond:
        raise AssertionError(msg)


def _abck(status) -> str | None:
    return None if status is None else f"{SECRET}h~{status}~{SECRET}p~-1~-1~-1"


class _Resp:
    def __init__(self, body: str):
        self.body = body

    def text(self) -> str:
        return self.body


class _Kb:
    def __init__(self, pg):
        self.pg = pg

    def press(self, key):
        EV.append((self.pg.pid, "press", key))
        if key == "Enter":
            self.pg.enters += 1
            self.pg.outcome = OUTCOMES.pop(0)
            self.pg.url = f"https://www.coupang.com/np/search?q={self.pg.typed}"


class _Page:
    def __init__(self, pid: str, ctx):
        self.pid, self.ctx, self.url, self.typed, self.outcome, self.enters = pid, ctx, "about:blank", "", None, 0
        self.keyboard = _Kb(self)

    def goto(self, url, wait_until=None, timeout=None):
        EV.append((self.pid, "goto", url))
        self.url = url
        return _Resp(f'{{"ip":"{_TAB_IP.get(self.ctx.sid, self.ctx.egress)}"}}')

    def evaluate(self, script, *a):
        name = _JS.get(script, "기타")
        EV.append((self.pid, "evaluate", name))
        return {"주소": self.url, "검색창?": True, "출발?": [self.url, True], "readyState": "complete",
                "본문": f'{{"ip":"{self.ctx.egress}"}}'}.get(name)

    def add_init_script(self, script):
        EV.append((self.pid, "add_init_script", _JS.get(script, "기타")))

    def inner_text(self, sel):
        EV.append((self.pid, "inner_text", sel))
        return "Access Denied" if self.outcome == "block" else "정상 화면"

    def title(self):
        EV.append((self.pid, "title", ""))
        return ""

    def bring_to_front(self):
        EV.append((self.pid, "bring_to_front", ""))

    def close(self):
        EV.append((self.pid, "close", ""))
        self.ctx.pages.remove(self)


class _CDP:
    def __init__(self, page, fail=None):
        self.page, self.fail = page, fail

    def send(self, method, params=None):
        CDP.append((self.page.pid, method))
        if self.fail:
            raise self.fail
        before, after = _ABCK[self.page.pid.split("-")[0]]
        value = _abck(after if self.page.enters else before)
        return {"cookies": [{"name": "bm_sz", "value": SECRET}] + ([{"name": "_abck", "value": value}] if value else [])}

    def detach(self):
        CDP.append((self.page.pid, "detach"))


class _Ctx:
    def __init__(self, sid: str, proxy):
        self.sid, self.proxy, self.egress, self.pages = sid, proxy, _EGRESS.get(sid), []
        self.browser = NS(contexts=[self], version=CHROME)

    def new_page(self):
        pg = _Page(f"{self.sid}-새탭", self)
        self.pages.append(pg)
        EV.append((pg.pid, "new_page", ""))
        return pg

    def new_cdp_session(self, page):
        return _CDP(page)


class _Wing:
    """WingBrowser 경계 — 실 Chrome 안 띄움. 세션(열 때)마다 S1·S2… 탭 이름."""
    opened = 0

    def __init__(self, profile_dir=None, offscreen=True, proxy=None, block_images=False, incognito=False):
        _Wing.opened += 1
        sid = f"S{_Wing.opened}"
        self.context = _Ctx(sid, proxy)
        self.page = _Page(sid, self.context)
        self.context.pages.append(self.page)
        EV.append((sid, "open", f"incognito={incognito}"))

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        EV.append((self.page.pid, "exit", ""))
        return False

    def show(self):
        EV.append((self.page.pid, "show", ""))

    def to_front(self):
        EV.append((self.page.pid, "to_front", ""))

    def goto(self, url, timeout=30000):
        self.page.goto(url, wait_until="domcontentloaded", timeout=timeout)
        return self.page.url

    def proxy_auth_for(self, page):
        EV.append((page.pid, "proxy_auth", ""))
        return _CDP(page)


def _type(pg, kw) -> bool:
    EV.append((pg.pid, "type", kw))
    pg.typed = kw
    return True


def _evidence(pg, kw, marker) -> dict:
    """차단 증거 저장 대신 기록만(output/_순위차단 미접촉)."""
    EV.append((pg.pid, "evidence", marker))
    return {"marker": marker, "file": "x"}


class _Catch(logging.Handler):
    """logging 으로 나간 기록 전부(쿠키 값 새는지 보는 용도)."""
    def __init__(self):
        super().__init__(logging.DEBUG)
        self.records: list = []

    def emit(self, record):
        self.records.append(record)


def _workbook(path: Path) -> OutputWorkbook:
    wb = OutputWorkbook.empty()
    wb.ensure_account("비즈T")
    wb.ensure_product_block("비즈T", "상품T", config.KIND_CONTRACT, ["kw1", "kw2", "kw3", "kw4"], registered="상품T")
    wb.set_product_vids("비즈T", "상품T", ["vidT"])
    wb.ensure_date("비즈T", "2026-12-30")
    wb.save(path)
    return wb


_PATCHED = [(RP, "human_mouse"), (RP, "human_type_query"), (RP, "_interruptible_sleep"), (RP, "_save_block_evidence"),
            (R, "extract_items"), (R, "parse_serp_rank"), (PR, "human_mouse"), (PR, "WingBrowser"), (PR, "random"),
            (proxy_pool, "rank_proxy_pool_urls"), (bl, "is_blocked"), (bl, "record"), (rank_probe, "ENABLED"),
            *((RP, n) for n in _REAL_RP)]
_CONFIG = ("PROXY_ENABLED", "RANK_PROXY_ROTATE_ON_BLOCK", "RANK_PROXY_PRECHECK_EGRESS", "RANK_NAV_DELAY_MIN_SEC",
           "RANK_NAV_DELAY_MAX_SEC")


def _run(enabled: bool) -> dict:
    """같은 흐름 1번: S1 = kw1·kw2 통과 → kw3 차단(나중 차단) · S2 = kw4 첫 검색 차단 · S3 = 2바퀴째 kw3·kw4 통과."""
    for buf in (EV, CDP, WAITS):
        buf.clear()
    OUTCOMES[:] =["ok", "ok", "block", "block", "ok", "ok"]
    _Wing.opened = 0
    recorded: list = []
    for n, f in _REAL_RP.items():
        setattr(RP, n, f)
    RP.human_mouse = NS(approach_search=lambda pg: EV.append((pg.pid, "approach", "")))
    RP.human_type_query = _type
    RP._interruptible_sleep = lambda sec, *a, **k: WAITS.append(round(sec, 9))
    RP._save_block_evidence = _evidence
    R.extract_items = lambda pg: ["item"] if pg.outcome == "ok" else []
    R.parse_serp_rank = lambda pg, matcher, max_rank=None: ({"제품": (3, None)}, 3)
    PR.human_mouse = NS(browse_serp=lambda pg: EV.append((pg.pid, "browse", "")))
    PR.WingBrowser, PR.random = _Wing, random
    proxy_pool.rank_proxy_pool_urls = lambda: list(_PROXIES)
    proxy_pool.reset_cache()
    bl.is_blocked = lambda ip, data=None: False
    bl.record = lambda ip, reason="": recorded.append(ip)
    rank_probe.ENABLED = enabled
    config.PROXY_ENABLED = config.RANK_PROXY_ROTATE_ON_BLOCK = config.RANK_PROXY_PRECHECK_EGRESS = True
    config.RANK_NAV_DELAY_MIN_SEC, config.RANK_NAV_DELAY_MAX_SEC = 45, 75
    path = Path(tempfile.mkdtemp(prefix="t214_probe_")) / "m.xlsx"
    wb = _workbook(path)
    logs: list = []
    out, err, handler = io.StringIO(), io.StringIO(), _Catch()
    root = logging.getLogger()
    old_level = root.level
    root.addHandler(handler)
    root.setLevel(logging.DEBUG)
    random.seed(214)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            PR._track_ranks_semi(wb, path, logs.append, lambda: False)
    finally:
        root.removeHandler(handler)
        root.setLevel(old_level)
    dt = wb.latest_date("비즈T")
    return {"ev": list(EV), "cdp": list(CDP), "waits": list(WAITS), "logs": logs, "recorded": recorded,
            "filled": [wb.is_rank_filled("비즈T", "상품T", k, dt) for k in ("kw1", "kw2", "kw3", "kw4")],
            "stdout": out.getvalue(), "stderr": err.getvalue(),
            "logging": [r.getMessage() + repr(r.args) + repr(r.exc_info) for r in handler.records]}


def _requests(ev) -> int:
    return sum(1 for _, m, d in ev if m == "goto" or (m == "press" and d == "Enter"))


def check_same_behavior() -> list:
    """① 측정 켬/끔 — 동작 같음 · 다른 점 = 나중 차단 뒤 새 탭 1번. 반환 = 켬 쪽 [T214] 줄."""
    print("[T214 ①] 측정 켬/끔 같은 흐름 — 검색 탭 호출·대기·요청 수·evaluate 수 같음, 새 탭 1번만 다름")
    off, on = _run(False), _run(True)
    tab = [e for e in on["ev"] if e[0].endswith("새탭")]
    main_on = [e for e in on["ev"] if not e[0].endswith("새탭")]
    _check(off["filled"] == on["filled"] == [True] * 4, f"순위 기록 같음(4칸 모두): {on['filled']}")
    _check(off["recorded"] == on["recorded"] == ["1.1.1.1", "2.2.2.2"], f"차단 목록 기록 같음: {on['recorded']}")
    _check(main_on == off["ev"], f"검색 탭·브라우저 메서드 호출 순서 같음({len(off['ev'])}건)")
    _check(on["waits"] == off["waits"] and len(off["waits"]) == 11,   # 검색 6번 = Enter 앞 멈춤 6 + 검색 사이 45~75초 5
           f"대기 값 같음(random 고정 · {len(off['waits'])}개)")
    _check(sum(m == "evaluate" for _, m, _ in on["ev"]) == sum(m == "evaluate" for _, m, _ in off["ev"]),
           "페이지 evaluate 호출 수 같음(측정이 페이지 JS 를 안 늘림)")
    _check(_requests(on["ev"]) == _requests(off["ev"]) + 1, f"요청 수 = 끔 {_requests(off['ev'])} · 켬 +1(새 탭 IP 확인)")
    want_tab = [("S1-새탭", "new_page", ""), ("S1-새탭", "proxy_auth", ""),
                ("S1-새탭", "goto", config.RANK_PROXY_EGRESS_ECHO_URLS[0]), ("S1-새탭", "close", "")]
    _check(tab == want_tab, f"새 탭 = 열기·인증·에코 1번·닫기 뿐: {tab}")
    _check(off["cdp"] == [] and {m for _, m in on["cdp"]} == {"Network.getCookies", "detach"},
           f"측정 CDP = 쿠키 읽기·분리만(끔 0건): {sorted({m for _, m in on['cdp']})}")
    _check(sum(m == "Network.getCookies" for _, m in on["cdp"]) == 9, "쿠키 읽기 = 세션 3개 × 3시점")
    def same(logs):   # [메모리] 줄 = 그 순간 PC 메모리 값(실행마다 다름)이라 뺌
        return [ln for ln in logs if "[T214]" not in ln and "[메모리]" not in ln]
    _check(same(on["logs"]) == same(off["logs"]) and not any("[T214]" in ln for ln in off["logs"]),
           "[T214] 줄 말고 로그 같음([메모리] 값 줄 뺌) · 끔이면 [T214] 줄 없음")
    t214 = [ln.strip() for ln in on["logs"] if "[T214]" in ln]
    want = [f"[T214] 세션시작 chrome={CHROME}", "[T214] 시점=홈 abck=미검증 순번=0", "[T214] 시점=엔터전 abck=미검증 순번=1",
            "[T214] 시점=결과 abck=인정됨 순번=1", "[T214] 차단뒤IP 바뀜 순번=3 시작=1.1.1.1 지금=1.1.1.9",
            f"[T214] 세션시작 chrome={CHROME}", "[T214] 시점=홈 abck=없음 순번=0", "[T214] 시점=엔터전 abck=없음 순번=1",
            "[T214] 시점=결과 abck=미검증 순번=1",
            f"[T214] 세션시작 chrome={CHROME}", "[T214] 시점=홈 abck=인정됨 순번=0", "[T214] 시점=엔터전 abck=인정됨 순번=1",
            "[T214] 시점=결과 abck=인정됨 순번=1"]
    _check(t214 == want, "[T214] 줄 = 세션 3개 × (Chrome 판·홈·엔터전·결과) + 나중 차단 1번 IP 바뀜(첫 검색 차단은 IP 확인 없음)")
    print("[T214 ②-a] 흐름 전체에서 쿠키 값 표시 문자열이 어디에도 없음")
    for name in ("logs", "stdout", "stderr", "logging"):
        _check(SECRET not in repr(on[name]), f"{name} 에 쿠키 값 없음")
    return t214


class _BadVersion:
    @property
    def version(self):
        raise KeyError(SECRET)


def check_no_leak_on_errors() -> None:
    """② 예외 메시지에 쿠키 값이 들어도 이름만 남김 · 판정 함수 · IP 다시 확인 3가지 결과."""
    print("[T214 ②-b] 측정 실패 = 알수없음·확인실패 + 예외 이름만(메시지·값 안 남김)")
    logs: list = []
    pg = _Page("E1", NS(proxy=None, egress="5.5.5.5"))

    class _FailCtx:
        browser = _BadVersion()

        def new_cdp_session(self, page):
            return _FailCDP(page, RuntimeError(f"값 {SECRET}"))

        def new_page(self):
            raise RuntimeError(f"탭 {SECRET}")

    class _FailCDP(_CDP):
        def detach(self):
            raise ValueError(SECRET)
    browser = NS(context=_FailCtx(), page=pg)
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        s = rank_probe.Session(browser, logs.append, enabled=True)
        s.check("홈")
        s.submitted()
        s.after_result(True)
        s.submitted()
        s.after_block(True, "5.5.5.5")
    joined = "\n".join(logs) + out.getvalue() + repr(vars(s))
    _check(SECRET not in joined, "예외 메시지의 값이 로그·출력·측정 객체 어디에도 없음")
    _check(logs == ["  [T214] 세션시작 chrome=알수없음(KeyError)",
                    "  [T214] 시점=홈 abck=알수없음 순번=0 오류=RuntimeError·분리 ValueError",
                    "  [T214] 시점=결과 abck=알수없음 순번=1 오류=RuntimeError·분리 ValueError",
                    "  [T214] 차단뒤IP 확인실패 순번=2 시작=5.5.5.5 지금=- 오류=RuntimeError"], f"실패 줄: {logs}")
    print("[T214 ②-c] _abck 판정(순수 함수) — 둘째 칸 0=인정됨·-1=미검증·없음·그 밖 알수없음")
    cases = [(_abck("0"), "인정됨"), (_abck("-1"), "미검증"), (None, "없음"), ("깨진값", "알수없음"),
             (f"{SECRET}~1~p~-1", "알수없음"), (b"h~0~p", "알수없음"), ("h~-1~p~0~-1~-1", "미검증")]
    _check(all(rank_probe.classify(v) == want for v, want in cases), "값 7가지 판정")
    _check(rank_probe.judge_cookies([{"name": "_abck", "value": _abck("0")}, {"name": "_abck", "value": _abck("-1")}])
           == "알수없음" and rank_probe.judge_cookies([{"name": "bm_sz", "value": "x"}]) == "없음",
           "_abck 여러 개 상태 다름 = 알수없음 · _abck 없음 = 없음")
    print("[T214 ②-d] 나중 차단 뒤 IP 다시 확인 — 같음·바뀜·확인실패·시작 IP 없음·첫 검색 차단(확인 안 함)")
    EV.clear()
    ctx = _Ctx("R1", "http://z:1")
    ctx.egress = "7.7.7.7"
    wing = NS(context=ctx, page=_Page("R1", ctx), proxy_auth_for=lambda page: None)
    ctx.pages.append(wing.page)
    lines: list = []
    for start, passed in (("7.7.7.7", 1), ("6.6.6.6", 1), (None, 1), ("7.7.7.7", 0)):
        s = rank_probe.Session(wing, lines.append, enabled=True)
        s.searches, s.passed = 3, passed
        s.after_block(True, start)
    _check([ln for ln in lines if "차단뒤IP" in ln] == [
        "  [T214] 차단뒤IP 같음 순번=3 시작=7.7.7.7 지금=7.7.7.7",
        "  [T214] 차단뒤IP 바뀜 순번=3 시작=6.6.6.6 지금=7.7.7.7",
        "  [T214] 차단뒤IP 확인실패 순번=3 까닭=시작IP미확인"], f"결과 줄: {lines}")
    _check(sum(m == "new_page" for _, m, _ in EV) == 2 and ctx.pages == [wing.page],
           "새 탭은 시작 IP 가 있을 때만 열고 늘 닫음(통과 없는 세션의 차단 = 확인 안 함)")
    rank_probe.off().check("홈")   # 자리표 = 아무것도 안 함(log=None 이라 부르면 오류)
    _check(True, "측정 끔 자리표(rank_probe.off)는 아무것도 안 부름")


def main() -> int:
    saved = [(o, n, getattr(o, n)) for o, n in _PATCHED] + [(config, k, getattr(config, k)) for k in _CONFIG]
    print("=" * 60)
    print("  T-214 A 실측판(rank_probe) 오프라인 검증")
    print("=" * 60)
    try:
        lines = check_same_behavior()
        check_no_leak_on_errors()
    finally:
        for o, n, v in saved:
            setattr(o, n, v)
        proxy_pool.reset_cache()
    print("  [T214 줄 예]")
    for ln in lines:
        print(f"    {ln}")
    print("  [완료] T-214 측정 검증 모두 통과")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    raise SystemExit(main())
