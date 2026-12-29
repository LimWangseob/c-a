"""③ 순위 T-214 측정 전용(A 실측판 · D-487 후보) — 순위 동작은 그대로 두고 로그 줄만 더한다.

남기는 것(줄 머리 `[T214]` · 조사 파서 = research/t214/parse_rank_sessions.py):
- 세션 시작 Chrome 판: `[T214] 세션시작 chrome=<판>`
- 쿠키 `_abck` 상태 3시점(홈 로드 직후·첫 Enter 직전·첫 검색 결과 뒤): `[T214] 시점=홈|엔터전|결과 abck=<상태> 순번=N`
  상태 = 인정됨 · 미검증 · 없음 · 알수없음 넷뿐. 쿠키 값·길이·일부는 어디에도 남기지 않고(판정 뒤 버림),
  읽기만 한다(재생·저장·변경 없음). 읽기 = 검색 탭에 붙인 CDP 세션의 Network.getCookies(페이지 JS 실행 없음).
  ⚠ context.cookies() 를 쓰지 않는 까닭: Playwright 는 시크릿 창 탭을 기본 컨텍스트(browserContextId 없음)로 묶고
  context.cookies() 는 그 기본 컨텍스트의 Storage.getCookies 를 부른다 → 시크릿 창 쿠키가 아닐 수 있음(설치본 1.60 번들 확인).
- 나중 차단(그 세션에서 결과가 한 번 이상 나온 뒤의 차단) 직후 새 탭에서 IP 한 번 다시 확인: `[T214] 차단뒤IP 같음|바뀜|확인실패 순번=N …`
  검색 탭은 건드리지 않는다(새 탭 → 에코 주소 → 응답 본문만 읽음·페이지 JS 없음 → 닫음). 요청 +1 은 이것뿐.
- 측정 실패는 '알수없음'·'확인실패'와 예외 **이름만** 남기고 순위 진행에는 영향 없음(예외를 밖으로 내보내지 않음).

기한 = T-214 원인 판정까지(판정 뒤 이 모듈과 부르는 줄을 지우거나 새 D 로 대체). ENABLED=False 면 아무것도 안 함.
근거 = 소유자 12-28 20:35 '추천대로 실측 1밤 먼저 하고 쿠키 읽기 허용'.
"""
from __future__ import annotations

from . import config
from . import proxy_blocklist

ENABLED = True
LABELS = ("인정됨", "미검증", "없음", "알수없음")
_COOKIE = "_abck"
_COOKIE_URL = "https://www.coupang.com/"
_ECHO_TIMEOUT_MS = 15000   # 세션 시작 IP 확인(proxy_blocklist.resolve_egress_ip)과 같은 값


def classify(value) -> str:
    """_abck 값 하나 → 상태 이름(순수 함수). 첫 '~' 뒤 칸이 0 = 인정됨 · -1 = 미검증 · 그 밖 = 알수없음.
    (`~0~` 를 아무 데서나 찾으면 미검증 값 뒤쪽 칸 '~-1~-1~' 과 섞여 오판할 수 있어 칸 위치로 본다.)"""
    if value is None:
        return "없음"
    if not isinstance(value, str):
        return "알수없음"
    parts = value.split("~")
    if len(parts) < 3:
        return "알수없음"
    return {"0": "인정됨", "-1": "미검증"}.get(parts[1], "알수없음")


def judge_cookies(cookies) -> str:
    """Network.getCookies 의 cookies 목록 → 상태 하나. _abck 가 없으면 '없음', 여러 개인데 상태가 다르면 '알수없음'."""
    found = {classify(c.get("value")) for c in cookies if isinstance(c, dict) and c.get("name") == _COOKIE}
    if not found:
        return "없음"
    return found.pop() if len(found) == 1 else "알수없음"


def read_abck(browser) -> tuple[str, str]:
    """검색 탭(browser.page)의 쿠팡 쿠키 중 _abck 상태 → (상태, 예외 이름들). 값은 이 함수 밖으로 안 나감."""
    cdp, label, errs = None, "알수없음", []
    try:
        cdp = browser.context.new_cdp_session(browser.page)
        res = cdp.send("Network.getCookies", {"urls": [_COOKIE_URL]})
        label = judge_cookies(res.get("cookies") or [])
    except Exception as exc:
        errs.append(exc.__class__.__name__)
    if cdp is not None:
        try:
            cdp.detach()
        except Exception as exc:
            errs.append(f"분리 {exc.__class__.__name__}")
    return label, "·".join(errs)


def chrome_version(browser) -> str:
    """세션 시작 때 연결된 Chrome 판(CDP 연결이 이미 받은 값 — 페이지 조작 없음)."""
    try:
        return str(browser.context.browser.version)
    except Exception as exc:
        return f"알수없음({exc.__class__.__name__})"


def recheck_ip(browser) -> tuple[str | None, str]:
    """새 탭에서 공인 IP 한 번 다시 확인 → (IP 또는 None, 예외 이름들). 검색 탭은 안 건드림·새 탭은 꼭 닫음.
    에코 주소 = 세션 시작 확인과 같은 목록(앞 주소가 되면 거기서 끝). 새 탭에도 같은 프록시 인증을 붙인다."""
    page, cdp, ip, errs = None, None, None, []
    try:
        page = browser.context.new_page()
        cdp = browser.proxy_auth_for(page)
        for url in getattr(config, "RANK_PROXY_EGRESS_ECHO_URLS", ("https://api.ipify.org?format=json",)):
            try:
                resp = page.goto(url, wait_until="domcontentloaded", timeout=_ECHO_TIMEOUT_MS)
                ip = proxy_blocklist.parse_ip(resp.text() if resp is not None else "")
            except Exception as exc:
                errs.append(exc.__class__.__name__)
                continue
            if ip:
                break
            errs.append("IP없음")
    except Exception as exc:
        errs.append(exc.__class__.__name__)
    for what, close in (("인증 분리", getattr(cdp, "detach", None)), ("탭 닫기", getattr(page, "close", None))):
        if close is None:
            continue
        try:
            close()
        except Exception as exc:
            errs.append(f"{what} {exc.__class__.__name__}")
    return ip, "·".join(errs)


class Session:
    """순위 브라우저 세션 하나의 측정 — 검색 순번(세션 안 Enter 수)을 세고 정해진 때만 로그를 남긴다."""

    def __init__(self, browser, log, enabled: bool | None = None):
        self.on = ENABLED if enabled is None else enabled
        self.browser, self.log, self.searches, self.passed = browser, log, 0, 0
        if self.on:
            self.log(f"  [T214] 세션시작 chrome={chrome_version(browser)}")

    def check(self, when: str, ordinal: int | None = None) -> None:
        """when = 홈·엔터전·결과 — 그때 _abck 상태 한 줄. 순번 = 그 검색의 세션 안 순번(홈 = 0)."""
        if not self.on:
            return
        label, err = read_abck(self.browser)
        n = self.searches if ordinal is None else ordinal
        self.log(f"  [T214] 시점={when} abck={label} 순번={n}" + (f" 오류={err}" if err else ""))

    def before_enter(self) -> None:
        if self.searches == 0:
            self.check("엔터전", 1)

    def submitted(self) -> None:
        self.searches += 1

    def after_result(self, ok: bool) -> None:
        """검색 1건 끝(ok = 결과 화면이 나옴). 세션 첫 검색이면 '결과' 시점 한 줄."""
        self.passed += bool(ok)
        if self.searches == 1:
            self.check("결과")

    def after_block(self, blocked: bool, start_ip) -> None:
        """나중 차단(이 세션에서 결과가 한 번이라도 나온 뒤 차단으로 멈춤) 직후 새 탭에서 IP 다시 확인 — 시작 IP 와 비교.
        순번 = 이 세션에서 지금까지 Enter 한 수(검색창 없는 차단 화면이면 그 앞 검색까지)."""
        if not (self.on and blocked and self.passed >= 1):
            return
        if not start_ip:
            self.log(f"  [T214] 차단뒤IP 확인실패 순번={self.searches} 까닭=시작IP미확인")
            return
        ip, err = recheck_ip(self.browser)
        verdict = "확인실패" if not ip else ("같음" if ip == start_ip else "바뀜")
        self.log(f"  [T214] 차단뒤IP {verdict} 순번={self.searches} 시작={start_ip} 지금={ip or '-'}"
                 + (f" 오류={err}" if err else ""))


def off() -> Session:
    """측정 없는 자리표(직접 만든 _SemiState·시험용) — 아무 로그도 남기지 않음."""
    return Session(None, None, enabled=False)
