"""프록시 통합 수정본의 오프라인 스모크 테스트.

실제 네트워크/Chrome을 사용하지 않는다.
실행: `PYTHONPATH=src python tools/test_proxy_patch.py` 또는 `pytest`(test_* 함수 자동 수집).
"""
from __future__ import annotations

from types import SimpleNamespace
import sys
from pathlib import Path

# pytest 로 수집될 때 PYTHONPATH 가 없어도 import 되도록 src 를 경로에 추가(verify_offline 과 동일 패턴).
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from coupang_analytics import config, proxy_pool
from coupang_analytics.browser import WingBrowser
from coupang_analytics.proxy_manager import ProxyConfigurationError, ProxyManager, ProxyNode


def expect_error(fn, message: str) -> None:
    try:
        fn()
    except ProxyConfigurationError:
        return
    raise AssertionError(message)


def test_fail_closed() -> None:
    old_en, old_file, old_rank = config.PROXY_ENABLED, config.PROXY_FILE, config.PROXY_RANK_URL
    proxy_pool.reset_cache()
    try:
        config.PROXY_ENABLED = True
        config.PROXY_FILE = "__definitely_missing_proxy_file__.txt"
        config.PROXY_RANK_URL = ""
        expect_error(proxy_pool.load_manager, "빈 프록시 설정이 fail-open 됨")
        expect_error(
            lambda: proxy_pool.rank_proxy(None),
            "ON + manager=None이 직접연결로 우회됨",
        )
    finally:
        config.PROXY_ENABLED, config.PROXY_FILE, config.PROXY_RANK_URL = old_en, old_file, old_rank
        proxy_pool.reset_cache()


def test_rank_allocation() -> None:
    """노출순위 프록시 선택 — PROXY_RANK_URL 명시 우선·없으면 풀 결정적(활성만)."""
    old_en, old_rank = config.PROXY_ENABLED, config.PROXY_RANK_URL
    proxy_pool.reset_cache()
    try:
        config.PROXY_ENABLED = True
        mgr = ProxyManager()
        mgr.load_proxies([
            "http://10.0.0.1:8080",
            "http://10.0.0.2:8080",
            "http://10.0.0.9:8080",
        ])
        # 명시 URL = 그 프록시 고정
        config.PROXY_RANK_URL = "http://10.0.0.9:8080"
        assert proxy_pool.rank_proxy(mgr) == "http://10.0.0.9:8080"
        # 명시 없음 = 풀에서 결정적 선택
        config.PROXY_RANK_URL = ""
        pick = proxy_pool.rank_proxy(mgr)
        assert pick and pick == proxy_pool.rank_proxy(mgr), "rank 배정이 결정적이지 않음"
        # 선택 노드 비활성화 → 다른 활성 노드로
        selected = next(n for n in mgr.proxies if n.raw_url == pick)
        selected.is_active = False
        assert proxy_pool.rank_proxy(mgr) != pick, "비활성 프록시가 계속 배정됨"
    finally:
        config.PROXY_ENABLED, config.PROXY_RANK_URL = old_en, old_rank
        proxy_pool.reset_cache()


def test_socks_rules() -> None:
    node = ProxyNode("socks5://127.0.0.1")
    assert node.port == 1080, f"SOCKS 기본 포트 오류: {node.port}"

    old_auth = config.PROXY_ALLOW_AUTH
    try:
        config.PROXY_ALLOW_AUTH = False
        wb = WingBrowser(".", proxy="socks5h://127.0.0.1:1080")
        assert wb._proxy_server == "socks5://127.0.0.1:1080"
        expect_error(
            lambda: WingBrowser(".", proxy="socks5://user:secret@127.0.0.1:1080"),
            "SOCKS5 user/pass가 허용됨",
        )
    finally:
        config.PROXY_ALLOW_AUTH = old_auth


def test_http_auth_and_challenge_source() -> None:
    old_auth = config.PROXY_ALLOW_AUTH
    try:
        config.PROXY_ALLOW_AUTH = False
        expect_error(
            lambda: WingBrowser(".", proxy="http://user:secret@127.0.0.1:8080"),
            "PROXY_ALLOW_AUTH=False인데 HTTP 인증 프록시가 허용됨",
        )

        config.PROXY_ALLOW_AUTH = True
        wb = WingBrowser(".", proxy="http://user:secret@127.0.0.1:8080")
        assert "secret" not in wb._redacted_proxy()

        class FakeCDP:
            def __init__(self):
                self.sent = []
                self.handlers = {}

            def send(self, method, payload=None):
                self.sent.append((method, payload or {}))
                return {}

            def on(self, event, handler):
                self.handlers[event] = handler

            def detach(self):
                pass

        class FakeContext:
            def __init__(self, cdp):
                self.cdp = cdp

            def new_cdp_session(self, page):
                return self.cdp

        cdp = FakeCDP()
        wb.context = FakeContext(cdp)
        wb.page = object()
        wb._maybe_setup_proxy_auth()

        # 웹사이트 자체 인증: Default, 프록시 비밀번호 전송 금지
        cdp.handlers["Fetch.authRequired"]({
            "requestId": "server-1",
            "authChallenge": {"source": "Server"},
        })
        method, payload = cdp.sent[-1]
        assert method == "Fetch.continueWithAuth"
        assert payload["authChallengeResponse"] == {"response": "Default"}

        # Proxy 인증에서만 자격증명 제공
        cdp.handlers["Fetch.authRequired"]({
            "requestId": "proxy-1",
            "authChallenge": {"source": "Proxy"},
        })
        method, payload = cdp.sent[-1]
        assert method == "Fetch.continueWithAuth"
        auth = payload["authChallengeResponse"]
        assert auth["response"] == "ProvideCredentials"
        assert auth["username"] == "user" and auth["password"] == "secret"
    finally:
        config.PROXY_ALLOW_AUTH = old_auth


def test_rank_proxy_or_skip() -> None:
    """proxy_pool.rank_proxy_or_skip: 노출순위 프록시 오류는 전체중단이 아니라 순위 스킵(직접연결 안 함)."""
    saved_en, saved_file, saved_rank = config.PROXY_ENABLED, config.PROXY_FILE, config.PROXY_RANK_URL
    proxy_pool.reset_cache()
    try:
        logs: list[str] = []
        # OFF = 무프록시 정상(None, True)
        config.PROXY_ENABLED = False
        proxy_pool.reset_cache()
        assert proxy_pool.rank_proxy_or_skip(logs.append) == (None, True)
        # ON + 유효 프록시 없음 = fail-closed 로 (None, False) 순위 스킵 · 예외 전파 안 함
        config.PROXY_ENABLED = True
        config.PROXY_FILE = "__definitely_missing_proxy_file__.txt"
        config.PROXY_RANK_URL = ""
        proxy_pool.reset_cache()
        assert proxy_pool.rank_proxy_or_skip(logs.append) == (None, False)
        assert any("프록시" in m for m in logs)
    finally:
        config.PROXY_ENABLED, config.PROXY_FILE, config.PROXY_RANK_URL = saved_en, saved_file, saved_rank
        proxy_pool.reset_cache()


def test_apply_proxy_override_default_on() -> None:
    """config.apply_proxy_override: config.json proxy/* 런타임 적용 — 미설정=기본 ON, false=OFF."""
    from coupang_analytics import appconfig
    saved = (config.PROXY_ENABLED, config.PROXY_RANK_URL, config.PROXY_ALLOW_AUTH)
    orig_get = appconfig.get
    try:
        # 미설정(모든 키 빈값) → 기본 ON
        appconfig.get = lambda k, d="": d
        config.apply_proxy_override()
        assert config.PROXY_ENABLED is True, "미설정 기본값이 ON이 아님(2번 정책)"
        assert config.PROXY_RANK_URL == "" and config.PROXY_ALLOW_AUTH is False
        # proxy/enabled=false → OFF, rank_url/allow_auth 반영
        vals = {"proxy/enabled": "false", "proxy/rank_url": "http://1.2.3.4:8080", "proxy/allow_auth": "true"}
        appconfig.get = lambda k, d="": vals.get(k, d)
        config.apply_proxy_override()
        assert config.PROXY_ENABLED is False
        assert config.PROXY_RANK_URL == "http://1.2.3.4:8080"
        assert config.PROXY_ALLOW_AUTH is True
    finally:
        appconfig.get = orig_get
        config.PROXY_ENABLED, config.PROXY_RANK_URL, config.PROXY_ALLOW_AUTH = saved
        proxy_pool.reset_cache()


def test_pick_rank_proxy_rotation() -> None:
    """proxy_pool.pick_rank_proxy: egress 회전 — 안 쓴 노드 반환·전부 tried면 exhausted·OFF=off."""
    saved_en = config.PROXY_ENABLED
    orig_urls = proxy_pool.rank_proxy_pool_urls
    proxy_pool.reset_cache()
    try:
        # OFF = 회전 안 함
        config.PROXY_ENABLED = False
        assert proxy_pool.pick_rank_proxy(set()) == (None, True, "off")
        # ON + 3노드 풀(주입)
        config.PROXY_ENABLED = True
        pool = ["http://a:8080", "http://b:8080", "http://c:8080"]
        proxy_pool.rank_proxy_pool_urls = lambda: list(pool)
        u1, ok1, st1 = proxy_pool.pick_rank_proxy(set())
        assert ok1 and st1 == "ok" and u1 in pool
        # 결정적: 같은 tried면 같은 선택
        assert proxy_pool.pick_rank_proxy(set())[0] == u1, "첫 선택이 결정적이지 않음"
        # u1 제외 → 다른 노드
        u2, ok2, st2 = proxy_pool.pick_rank_proxy({u1})
        assert ok2 and st2 == "ok" and u2 != u1 and u2 in pool
        # 전부 시도 → exhausted(직접연결 안 함)
        assert proxy_pool.pick_rank_proxy(set(pool)) == (None, False, "exhausted")
        # ON인데 풀 비었음 → error(fail-closed)
        proxy_pool.rank_proxy_pool_urls = lambda: []
        assert proxy_pool.pick_rank_proxy(set()) == (None, False, "error")
    finally:
        proxy_pool.rank_proxy_pool_urls = orig_urls
        config.PROXY_ENABLED = saved_en
        proxy_pool.reset_cache()


def test_proxy_blocklist() -> None:
    """proxy_blocklist: egress IP 기록·조회·TTL 만료·IP 파싱."""
    import os
    import tempfile
    import time as _time

    from coupang_analytics import proxy_blocklist as bl

    # IP 파싱(에코 응답)
    assert bl.parse_ip('{"ip":"203.0.113.9"}') == "203.0.113.9"
    assert bl.parse_ip("198.51.100.7\n") == "198.51.100.7"
    assert bl.parse_ip("no ip here") is None

    orig_path = bl._path
    saved_ttl = config.RANK_PROXY_BLOCKLIST_TTL_SEC
    fd, tmp = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    os.unlink(tmp)   # 아직 없음 상태로 시작
    try:
        bl._path = lambda: tmp
        assert bl.load() == {}, "초기 로드는 빈 목록"
        assert bl.is_blocked("1.2.3.4") is False
        # 기록 → 조회
        bl.record("1.2.3.4", "Akamai Access Denied")
        assert bl.is_blocked("1.2.3.4") is True
        assert bl.is_blocked("9.9.9.9") is False
        assert bl.count() == 1
        # 재기록 → count 증가
        bl.record("1.2.3.4", "재차단")
        assert (bl.entry("1.2.3.4") or {}).get("count") == 2
        # TTL 만료 → 로드 시 제거
        config.RANK_PROXY_BLOCKLIST_TTL_SEC = 1
        data = bl.load()
        data["1.2.3.4"]["last_ts"] = _time.time() - 10   # 10초 전(>1초 TTL)
        bl.save(data)
        assert bl.load() == {}, "TTL 지난 항목이 안 지워짐"
    finally:
        bl._path = orig_path
        config.RANK_PROXY_BLOCKLIST_TTL_SEC = saved_ttl
        if os.path.exists(tmp):
            os.unlink(tmp)


class _FakeCM:
    """drive_rank 가 여는 WingBrowser 대체(실제 Chrome 안 띄움)."""
    def __init__(self, *a, **k):
        pass

    def __enter__(self):
        return "BROWSER"

    def __exit__(self, *a):
        return False


def test_drive_rank_rotation() -> None:
    """pipeline_ranks.drive_rank: egress 선제 skip(차단이력·첫 바퀴) + 차단 시 횟수 제한 없이 풀 회전(D-030) + 기록."""
    from coupang_analytics import pipeline_ranks as PR
    from coupang_analytics import proxy_blocklist as bl

    saved = (config.PROXY_ENABLED, config.RANK_PROXY_ROTATE_ON_BLOCK, config.RANK_PROXY_PRECHECK_EGRESS)
    orig = (PR.WingBrowser, proxy_pool.rank_proxy_pool_urls,
            bl.resolve_egress_ip, bl.is_blocked, bl.record, bl.entry)
    proxy_pool.reset_cache()
    try:
        config.PROXY_ENABLED = True
        config.RANK_PROXY_ROTATE_ON_BLOCK = True
        config.RANK_PROXY_PRECHECK_EGRESS = True
        PR.WingBrowser = _FakeCM
        proxy_pool.rank_proxy_pool_urls = lambda: ["http://a:1", "http://b:1", "http://c:1"]
        bl.entry = lambda ip, data=None: {"last": "T", "count": 1}

        # ── 시나리오 1: 첫 egress 가 차단이력 → skip, 다음 깨끗한 IP 로 진행(run_once 1회) ──
        egress_seq = ["1.1.1.1", "2.2.2.2"]
        bl.resolve_egress_ip = lambda browser, log=None: egress_seq.pop(0)
        bl.is_blocked = lambda ip, data=None: ip == "1.1.1.1"
        recorded: list = []
        bl.record = lambda ip, reason="": recorded.append(ip)
        calls: list = []

        def _ok(b, e) -> bool:
            calls.append(e)
            return False

        PR.drive_rank(offscreen=True, run_once=_ok, log=lambda m: None)
        assert calls == ["2.2.2.2"], f"차단이력 IP skip 실패: {calls}"
        assert recorded == [], "선제 skip 인데 차단기록이 생김"

        # ── 시나리오 2: 매 실행 차단(True) → 풀 3개를 다 쓰고 2바퀴째(차단 이력 무시)까지 계속 회전 + egress 기록 ──
        ips = iter([f"10.0.0.{k}" for k in range(1, 10)])
        bl.resolve_egress_ip = lambda browser, log=None: next(ips)
        bl.is_blocked = lambda ip, data=None: ip in recorded2   # 차단 기록된 IP = 이력(2바퀴째엔 무시돼야)
        recorded2: list = []
        bl.record = lambda ip, reason="": recorded2.append(ip)
        runs: list = []

        def _blocked(b, e) -> bool:
            runs.append(e)   # 항상 차단
            return True

        PR.drive_rank(offscreen=False, run_once=_blocked, log=lambda m: None, should_stop=lambda: len(runs) >= 5)
        # 상한 없이 회전: 중지 요청(5회)까지 계속 — 풀 3개 → 2바퀴째로 넘어가서도 실행
        assert len(runs) == 5, f"풀 회전이 상한 없이 계속되지 않음(run_once {len(runs)}회)"
        assert recorded2 == runs, f"차단 egress 기록 누락: {recorded2} vs {runs}"
    finally:
        (config.PROXY_ENABLED, config.RANK_PROXY_ROTATE_ON_BLOCK, config.RANK_PROXY_PRECHECK_EGRESS) = saved
        (PR.WingBrowser, proxy_pool.rank_proxy_pool_urls,
         bl.resolve_egress_ip, bl.is_blocked, bl.record, bl.entry) = orig
        proxy_pool.reset_cache()


def test_rank_block_images() -> None:
    """WingBrowser(block_images) 저장 + config.apply_rank_images_override(config.json 토글)."""
    from coupang_analytics import appconfig
    # __init__ 가 이미지 플래그만 저장(Chrome 실행은 __enter__ 라 여기선 안 뜸)
    assert WingBrowser("x", block_images=True)._block_images is True
    assert WingBrowser("x")._block_images is False
    saved = config.RANK_BLOCK_IMAGES
    orig_get = appconfig.get
    try:
        appconfig.get = lambda k, d="": ("on" if k == "rank/block_images" else d)
        config.apply_rank_images_override()
        assert config.RANK_BLOCK_IMAGES is True, "rank/block_images=on 인데 적용 안 됨"
        appconfig.get = lambda k, d="": d   # 미설정 → 기본 OFF(이미지 유지)
        config.apply_rank_images_override()
        assert config.RANK_BLOCK_IMAGES is False, "미설정 기본이 OFF가 아님"
    finally:
        appconfig.get = orig_get
        config.RANK_BLOCK_IMAGES = saved


def test_semi_block_rotate_signal() -> None:
    """③ 반자동 _semi_on_miss(D-030·2026-10-13): 차단 시 회전 가능하면 halted(새 IP 로 다음 키워드부터)·회전 불가면
    halted 아님(다음 키워드 계속) — 둘 다 쿨다운 sleep 없음. 연결 장애는 차단 집계에 안 넣고 halt_reason='conn'."""
    from coupang_analytics import pipeline_ranks as PR
    orig_can, orig_sleep = PR.rotation_can_rotate, PR._interruptible_sleep
    slept: list = []
    try:
        PR._interruptible_sleep = lambda *a, **k: slept.append(a)
        PR.rotation_can_rotate = lambda: True
        st = PR._SemiState()
        PR._semi_on_miss(st, "kw", {"marker": "사용권한", "file": "x"}, False, lambda m: None)
        assert st.halted is True and st.rotations == 1 and st.halt_reason == "block" and not slept, (st, slept)
        st = PR._SemiState()
        PR._semi_on_miss(st, "kw", False, True, lambda m: None)
        assert st.halted and st.halt_reason == "conn" and st.conn_fail == 1 and st.blocked_total == 0, st
        PR.rotation_can_rotate = lambda: False
        st = PR._SemiState()
        PR._semi_on_miss(st, "kw", {"marker": "사용권한"}, False, lambda m: None)
        assert st.halted is False and st.blocked_total == 1 and st.pass_trouble and not slept, (st, slept)
    finally:
        PR.rotation_can_rotate, PR._interruptible_sleep = orig_can, orig_sleep


def test_semi_dead_ip() -> None:
    """③ IP 불량(D-090 · 실측 10-20 밤 IP 69개 중 31개가 처음부터 쿠팡 검색창 없음 → 그 IP 검색 92/92 '결과 미로딩'·
    마지막 바퀴가 전부 그런 IP 라 '진전 없음'으로 오판해 빈 칸 12개 남기고 마침): 검색창 없음 = 키워드를 미루지 않고 증거
    남긴 뒤 새 IP·이번 바퀴 '장애 있음'(일찍 안 마침)·회전 불가면 기존 미로딩 처리·성공 없이 _DEAD_STREAK_STOP 번이면 마침."""
    from coupang_analytics import pipeline_ranks as PR
    orig = (PR.rotation_can_rotate, PR._save_block_evidence, PR._semi_search_one, PR._semi_prep_product,
            PR._unfilled, PR._connection_down)
    ev: list = []

    class _B:
        page = None

        def to_front(self):
            return None
    def _evidence(pg, kw, marker) -> dict:
        ev.append((kw, marker))
        return {"file": "x"}
    try:
        PR._save_block_evidence = _evidence
        PR.rotation_can_rotate = lambda: True
        PR._connection_down = lambda b: False
        st = PR._SemiState()
        assert PR._semi_on_dead(st, _B(), "kw", lambda m: None) is True
        assert (st.halted, st.halt_reason, st.dead_total, st.rotations, st.pass_trouble, st.gave_up) == \
            (True, "dead", 1, 1, True, False), st
        assert ev == [("kw", "검색창 없음")], f"IP 불량 증거 화면 저장: {ev}"
        # 키워드 루프: 검색창 없음 → 이 IP 는 그만·그 키워드는 뒤로 미룸(바퀴 끝 빈 칸 재검색·소유자 2026-10-21)
        PR._semi_prep_product = lambda st, wb, biz, pname, date, log: (None, ["k1", "k2"])
        PR._semi_search_one = lambda st, browser, kw, should_stop, log: (None, PR._DEAD, False)
        st = PR._SemiState()
        PR._semi_track_product(st, _B(), None, "비즈", "상품", "10.20", None, lambda: False, lambda m: None)
        assert st.halted and st.deferred == {("비즈", "상품", "k1")} and st.dead_total == 1, \
            (st.halted, st.deferred, st.dead_total)
        # 바퀴 끝: 진전 0 이어도 IP 불량이 있었으면 ③ 을 마치지 않고 다음 바퀴(빈 칸 0 까지·D-053)
        PR._unfilled = lambda wb, date_label: [("비즈", "상품", "k1")]
        assert PR._semi_next_pass(st, None, "10.20", None, lambda m: None) is True, "IP 불량 바퀴를 진전 없음으로 오판"
        # 회전 불가(프록시 OFF) → False(호출부가 기존 미로딩 처리 = 키워드 미룸)
        PR.rotation_can_rotate = lambda: False
        st = PR._SemiState()
        assert PR._semi_on_dead(st, _B(), "kw", lambda m: None) is False and not st.halted
        # 성공 없이 연속 _DEAD_STREAK_STOP 번 → 화면 구조 변경 의심으로 마침(무한 회전 방지)
        PR.rotation_can_rotate = lambda: True
        st = PR._SemiState(dead_streak=PR._DEAD_STREAK_STOP - 1)
        assert PR._semi_on_dead(st, _B(), "", lambda m: None) is True and st.gave_up and st.halted
    finally:
        (PR.rotation_can_rotate, PR._save_block_evidence, PR._semi_search_one, PR._semi_prep_product,
         PR._unfilled, PR._connection_down) = orig


def test_semi_dead_ip_denied_is_block() -> None:
    """③ '검색창 없음'으로 본 화면이 실제 쿠팡 접근차단(Access Denied)이면 차단으로 기록(T-47 · output (37) 11-15
    _순위차단 '검색창 없음' 14건 = 전부 제목 'Access Denied'): 차단 감지 수에 셈·증거 판정 단어에 차단 단어·drive_rank 가
    그 egress 를 차단 이력에 남김 · 흐름(바로 새 IP·키워드 미룸·15번 연속 마침 D-090)과 검색 간격은 그대로."""
    from types import SimpleNamespace as NS
    from coupang_analytics import pipeline_ranks as PR
    from coupang_analytics import proxy_blocklist as bl
    denied = NS(inner_text=lambda sel: "Access Denied · You don't have permission to access this server.", title=lambda: "Access Denied")
    browser = NS(page=denied, context=NS(browser=NS(contexts=[NS(pages=[denied])])), to_front=lambda: None)
    orig = (PR.rotation_can_rotate, PR._save_block_evidence)
    ev: list = []
    try:
        PR._save_block_evidence = lambda pg, kw, marker: ev.append(marker) or {"file": "x"}
        PR.rotation_can_rotate = lambda: True
        st = PR._SemiState()
        assert PR._semi_on_dead(st, browser, "kw", lambda m: None) is True
        assert (st.halted, st.halt_reason, st.blocked_total, st.dead_total, st.dead_streak, st.rotations) ==             (True, PR._DEAD_BLOCK, 1, 0, 1, 1), st
        assert ev == ["검색창 없음·Access Denied"], ev
        st = PR._SemiState(dead_streak=PR._DEAD_STREAK_STOP - 1)        # 15번 연속 마침 규칙은 그대로
        assert PR._semi_on_dead(st, browser, "", lambda m: None) is True and st.gave_up
    finally:
        PR.rotation_can_rotate, PR._save_block_evidence = orig
    saved = (config.PROXY_ENABLED, config.RANK_PROXY_ROTATE_ON_BLOCK, config.RANK_PROXY_PRECHECK_EGRESS)
    orig = (PR.WingBrowser, proxy_pool.rank_proxy_pool_urls, bl.resolve_egress_ip, bl.is_blocked, bl.record)
    proxy_pool.reset_cache()
    try:
        config.PROXY_ENABLED = config.RANK_PROXY_ROTATE_ON_BLOCK = config.RANK_PROXY_PRECHECK_EGRESS = True
        PR.WingBrowser = _FakeCM
        proxy_pool.rank_proxy_pool_urls = lambda: ["http://a:1", "http://b:1"]
        bl.is_blocked = lambda ip, data=None: False
        recorded: list = []
        bl.record = lambda ip, reason="": recorded.append((ip, reason))
        ips = iter(["9.9.9.5", "9.9.9.6"])
        bl.resolve_egress_ip = lambda browser, log=None: next(ips)
        reasons = iter([PR._DEAD_BLOCK, ""])
        cur: dict = {}

        def _run(b, e) -> bool:
            cur["r"] = next(reasons)
            return bool(cur["r"])
        PR.drive_rank(offscreen=False, run_once=_run, log=lambda m: None, halt_reason=lambda: cur["r"])
        assert [ip for ip, _ in recorded] == ["9.9.9.5"] and "접근차단" in recorded[0][1], recorded
    finally:
        (config.PROXY_ENABLED, config.RANK_PROXY_ROTATE_ON_BLOCK, config.RANK_PROXY_PRECHECK_EGRESS) = saved
        (PR.WingBrowser, proxy_pool.rank_proxy_pool_urls, bl.resolve_egress_ip, bl.is_blocked, bl.record) = orig
        proxy_pool.reset_cache()


def test_drive_rank_conn_not_block() -> None:
    """drive_rank(2026-10-13): IP 확인 실패 = 연결 장애 → 검색 안 하고 다음 IP·차단 목록 기록 없음. 3번 연속이면
    쉬고(sleep) 다음 IP 는 확인 실패여도 실행. 검색 중 연결 장애(halt_reason 'conn')도 차단 기록 없음."""
    from coupang_analytics import pipeline_ranks as PR
    from coupang_analytics import proxy_blocklist as bl

    saved = (config.PROXY_ENABLED, config.RANK_PROXY_ROTATE_ON_BLOCK, config.RANK_PROXY_PRECHECK_EGRESS)
    orig = (PR.WingBrowser, proxy_pool.rank_proxy_pool_urls, bl.resolve_egress_ip, bl.is_blocked, bl.record,
            PR._interruptible_sleep)
    proxy_pool.reset_cache()
    try:
        config.PROXY_ENABLED = True
        config.RANK_PROXY_ROTATE_ON_BLOCK = True
        config.RANK_PROXY_PRECHECK_EGRESS = True
        PR.WingBrowser = _FakeCM
        proxy_pool.rank_proxy_pool_urls = lambda: ["http://a:1", "http://b:1", "http://c:1"]
        bl.is_blocked = lambda ip, data=None: False
        recorded: list = []
        bl.record = lambda ip, reason="": recorded.append(ip)
        slept: list = []
        PR._interruptible_sleep = lambda sec, *a, **k: slept.append(sec)
        bl.resolve_egress_ip = lambda browser, log=None: None    # 에코 전부 실패(프록시 끊김)
        runs: list = []

        def _ok(b, e) -> bool:
            runs.append(e)
            return False

        PR.drive_rank(offscreen=False, run_once=_ok, log=lambda m: None)
        assert runs == [None], f"확인 실패 3번 뒤 4번째 IP 는 실제 실행: {runs}"
        assert slept == [PR._CONN_WAIT_SEC], f"3번 연속 장애 뒤 1번 쉼: {slept}"
        assert recorded == [], f"연결 장애는 차단 목록에 안 남김: {recorded}"

        ips = iter(["9.9.9.1", "9.9.9.2"])
        bl.resolve_egress_ip = lambda browser, log=None: next(ips)
        reasons = iter(["conn", ""])
        cur: dict = {}

        def _conn_then_ok(b, e) -> bool:
            cur["r"] = next(reasons)
            return cur["r"] == "conn"

        PR.drive_rank(offscreen=False, run_once=_conn_then_ok, log=lambda m: None, halt_reason=lambda: cur["r"])
        assert recorded == [], f"검색 중 연결 장애도 차단 기록 없음: {recorded}"

        ips = iter(["9.9.9.3", "9.9.9.4"])
        reasons = iter(["dead", ""])
        PR.drive_rank(offscreen=False, run_once=_conn_then_ok, log=lambda m: None, halt_reason=lambda: cur["r"])
        assert recorded == [], f"IP 불량(검색창 없음)은 차단 목록에 안 남김(D-090): {recorded}"
    finally:
        (config.PROXY_ENABLED, config.RANK_PROXY_ROTATE_ON_BLOCK, config.RANK_PROXY_PRECHECK_EGRESS) = saved
        (PR.WingBrowser, proxy_pool.rank_proxy_pool_urls, bl.resolve_egress_ip, bl.is_blocked, bl.record,
         PR._interruptible_sleep) = orig
        proxy_pool.reset_cache()


def test_drive_rank_conn_streak_stop() -> None:
    """drive_rank(D-457 · output56 12-08 03:14~16:14 '연결 장애 109회 연속'·③ 안 끝남): 연결 장애 30번 연속 → 쉬지 않고
    멈춤(True) · 29번 뒤 성공 → 계속(False) · 한 IP 에서 한 건이라도 재면 연속 수 0 부터 · 쿠팡 차단은 안 셈."""
    from coupang_analytics import pipeline_ranks as PR
    from coupang_analytics import proxy_blocklist as bl

    saved = (config.PROXY_ENABLED, config.RANK_PROXY_ROTATE_ON_BLOCK, config.RANK_PROXY_PRECHECK_EGRESS)
    orig = (PR.WingBrowser, proxy_pool.rank_proxy_pool_urls, bl.resolve_egress_ip, bl.is_blocked, bl.record,
            PR._interruptible_sleep, PR._identity_follows_ip)
    proxy_pool.reset_cache()
    try:
        config.PROXY_ENABLED = True
        config.RANK_PROXY_ROTATE_ON_BLOCK = True
        config.RANK_PROXY_PRECHECK_EGRESS = True
        PR.WingBrowser = _FakeCM
        PR._identity_follows_ip = lambda *a, **k: None
        proxy_pool.rank_proxy_pool_urls = lambda: ["http://a:1", "http://b:1", "http://c:1"]
        bl.is_blocked = lambda ip, data=None: False
        recorded: list = []
        bl.record = lambda ip, reason="": recorded.append(ip)
        slept: list = []
        PR._interruptible_sleep = lambda sec, *a, **k: slept.append(sec)
        assert PR._CONN_STREAK_STOP == 30, PR._CONN_STREAK_STOP

        # ① 프록시가 죽어 있음: IP 확인 실패 3번 + 실제 화면도 크롬 연결 오류(halt 'conn') → 30번째에서 멈춤
        bl.resolve_egress_ip = lambda browser, log=None: None
        runs: list = []
        logs: list = []

        def _conn(b, e) -> bool:
            runs.append(e)
            return True   # 검색 중 연결 장애(halt_reason 'conn')
        down = PR.drive_rank(offscreen=False, run_once=_conn, log=logs.append, halt_reason=lambda: "conn",
                             should_stop=lambda: len(runs) > 100)
        assert down is True, f"30번 연속 → 멈춤(True): {down}"
        assert len(runs) == 30 - PR._CONN_STREAK_WAIT, f"4번째부터 실제 화면 판정 · 30번째에서 끝: {len(runs)}"
        waits = [m for m in logs if "분 쉬고" in m]
        assert len(waits) == 30 - PR._CONN_STREAK_WAIT, f"3~29번째만 쉼(30번째는 안 쉼): {len(waits)}"
        assert "연결 장애 30회 연속" in logs[-1] and "순위 멈춤" in logs[-1], f"마지막 줄 = 멈춤(뒤에 쉼·검색 없음): {logs[-1]}"
        assert recorded == [], f"연결 장애는 차단 목록에 안 남김: {recorded}"

        # ② 29번 연속 장애 뒤 그 IP 가 통함(끝까지 잼) → 멈추지 않음
        runs.clear(); slept.clear(); logs.clear()   # noqa: E702

        def _conn29_then_ok(b, e) -> bool:
            runs.append(e)
            return len(runs) < 29 - PR._CONN_STREAK_WAIT + 1   # 26번 장애(3+26=29) 뒤 27번째 실행 = 성공 종료
        down = PR.drive_rank(offscreen=False, run_once=_conn29_then_ok, log=logs.append, halt_reason=lambda: "conn",
                             should_stop=lambda: len(runs) > 100)
        assert down is False, f"29번 뒤 성공 → 계속(멈춤 아님): {down}"
        assert any("연결 장애 29회 연속" in m for m in logs) and not any("30회 연속" in m for m in logs), logs[-3:]

        # ③ 한 IP 에서 1건 재고 나서 연결 장애 → 연속 수 0 부터(성공 뒤 1회) · 앞 29번과 합쳐 30 으로 멈추지 않음
        runs.clear(); logs.clear()   # noqa: E702
        done = {"n": 0}

        def _measure_then_conn(b, e) -> bool:
            runs.append(e)
            if len(runs) == 29 - PR._CONN_STREAK_WAIT + 1:
                done["n"] += 1   # 이 IP 에서 1건 잼 → 그 뒤 연결 장애
            return True
        down = PR.drive_rank(offscreen=False, run_once=_measure_then_conn, log=logs.append, halt_reason=lambda: "conn",
                             progress=lambda: done["n"], should_stop=lambda: len(runs) >= 29 - PR._CONN_STREAK_WAIT + 5)
        assert down is False, f"잰 뒤 장애는 1회부터(30 안 됨): {down}"
        assert "  [프록시] 🔌 연결 장애 1회 연속 — 차단 아님(차단 목록에 안 남김) → 다음 IP" in logs, "잰 뒤 연속 수 리셋"
        assert not any("30회 연속" in m for m in logs), "리셋 뒤 30 안 됨"

        # ④ 쿠팡 차단(halt 'block')은 연결 장애로 안 셈 — 40번 차단이어도 멈추지 않고 차단 목록 기록(지금 규칙 그대로)
        ips = iter([f"7.7.7.{k}" for k in range(1, 60)])
        bl.resolve_egress_ip = lambda browser, log=None: next(ips)
        runs.clear(); slept.clear(); logs.clear()   # noqa: E702

        def _blocked(b, e) -> bool:
            runs.append(e)
            return True
        down = PR.drive_rank(offscreen=False, run_once=_blocked, log=logs.append, halt_reason=lambda: "block",
                             should_stop=lambda: len(runs) >= 40)
        assert down is False and len(runs) == 40, f"차단 40번 → 멈춤 아님(중지 요청까지): {down} {len(runs)}"
        assert recorded == runs and slept == [], f"차단 = 목록 기록 · 연결 장애 쉼 없음: {len(recorded)} {slept}"
        assert not any("연결 장애" in m for m in logs), "차단은 연결 장애 줄 없음"
    finally:
        (config.PROXY_ENABLED, config.RANK_PROXY_ROTATE_ON_BLOCK, config.RANK_PROXY_PRECHECK_EGRESS) = saved
        (PR.WingBrowser, proxy_pool.rank_proxy_pool_urls, bl.resolve_egress_ip, bl.is_blocked, bl.record,
         PR._interruptible_sleep, PR._identity_follows_ip) = orig
        proxy_pool.reset_cache()


def test_drive_rank_profile_per_ip() -> None:
    """drive_rank(2026-10-13 · 10-13 밤 실측: 막힌 IP 재사용 55번 중 53번 즉시 차단·같은 IP 를 다른 프로필로는 통과):
    프록시 주소(sessid)마다 순위 프로필 따로(data/chrome-rank/<sessid>)·이번 실행에 막힌 (주소, IP)는 그 주소의 IP 가
    바뀔 때까지 건너뜀·주소가 전부 막힌 IP 면 새 IP 를 기다림(헛 검색 없음)."""
    from coupang_analytics import pipeline_ranks as PR
    from coupang_analytics import proxy_blocklist as bl

    saved = (config.PROXY_ENABLED, config.RANK_PROXY_ROTATE_ON_BLOCK, config.RANK_PROXY_PRECHECK_EGRESS)
    orig = (PR.WingBrowser, proxy_pool.rank_proxy_pool_urls, bl.resolve_egress_ip, bl.is_blocked, bl.record,
            PR._interruptible_sleep)
    proxy_pool.reset_cache()
    urls = ["http://u;sessid.s01:p@gw:10000", "http://u;sessid.s02:p@gw:10000"]
    sticky = {urls[0]: "1.1.1.1", urls[1]: "2.2.2.2"}     # 업체가 주소마다 일정 시간 같은 IP 를 줌
    opened: list = []

    class _CM:
        def __init__(self, *a, **k):
            self.proxy, self.profile = k.get("proxy"), k.get("profile_dir")
            opened.append(self.profile)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    try:
        config.PROXY_ENABLED = True
        config.RANK_PROXY_ROTATE_ON_BLOCK = True
        config.RANK_PROXY_PRECHECK_EGRESS = True
        PR.WingBrowser = _CM
        proxy_pool.rank_proxy_pool_urls = lambda: list(urls)
        bl.is_blocked = lambda ip, data=None: False
        bl.record = lambda ip, reason="": None
        bl.resolve_egress_ip = lambda browser, log=None: sticky[browser.proxy]
        slept: list = []

        def _sleep(sec, *a, **k):                         # 기다리는 동안 업체가 IP 를 새로 줌
            slept.append(sec)
            sticky[urls[0]], sticky[urls[1]] = "3.3.3.3", "4.4.4.4"
        PR._interruptible_sleep = _sleep
        runs: list = []

        def _always_blocked(b, e) -> bool:
            runs.append((b.profile, e))
            return True

        PR.drive_rank(offscreen=False, run_once=_always_blocked, log=lambda m: None,
                      should_stop=lambda: len(runs) >= 4, halt_reason=lambda: "block")
        ips = [e for _, e in runs]
        assert set(ips[:2]) == {"1.1.1.1", "2.2.2.2"} and set(ips[2:]) == {"3.3.3.3", "4.4.4.4"}, f"막힌 IP 재검색 없음: {runs}"
        assert slept == [PR._FRESH_IP_WAIT_SEC], f"주소가 전부 막힌 IP 면 새 IP 대기 1번: {slept}"
        profs = {p for p, _ in runs}
        assert profs == {"data/chrome-rank/s01", "data/chrome-rank/s02"}, f"주소마다 프로필 따로: {profs}"
        assert PR._rank_profile(None) == PR._PROFILE, "프록시 없으면 기존 프로필"
        assert "p@" not in PR._rank_profile("http://u:secret@gw:1") and "secret" not in PR._rank_profile("http://u:secret@gw:1")
    finally:
        (config.PROXY_ENABLED, config.RANK_PROXY_ROTATE_ON_BLOCK, config.RANK_PROXY_PRECHECK_EGRESS) = saved
        (PR.WingBrowser, proxy_pool.rank_proxy_pool_urls, bl.resolve_egress_ip, bl.is_blocked, bl.record,
         PR._interruptible_sleep) = orig
        proxy_pool.reset_cache()


def test_rank_identity_follows_ip() -> None:
    """D-058(2026-10-13): 순위 프로필 흔적(쿠키·저장소)은 같은 IP 동안만 유지 — 그 프로필이 지난번과 다른 IP 로 나가면
    쿠팡 접속 전에 비우고 시작(새 프로필도 비움). 같은 IP 면 그대로(누적=신용)."""
    import tempfile
    from coupang_analytics import pipeline_ranks as PR
    from coupang_analytics import proxy_blocklist as bl

    saved = config.RANK_PROXY_PRECHECK_EGRESS
    orig = (PR.WingBrowser, bl.resolve_egress_ip, bl.is_blocked, PR._RANK_PROFILE_ROOT)
    cleared: list = []
    sent: list = []

    class _Ctx:
        def clear_cookies(self):
            cleared.append("cookies")

        def new_cdp_session(self, page):
            return SimpleNamespace(send=lambda m, p=None: sent.append((m, (p or {}).get("origin"))), detach=lambda: None)

    class _CM:
        def __init__(self, *a, **k):
            self.profile, self.context, self.page = k.get("profile_dir"), _Ctx(), object()

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    egress = {"ip": "1.1.1.1"}
    try:
        config.RANK_PROXY_PRECHECK_EGRESS = True
        PR._RANK_PROFILE_ROOT = tempfile.mkdtemp()
        PR.WingBrowser = _CM
        bl.resolve_egress_ip = lambda browser, log=None: egress["ip"]
        bl.is_blocked = lambda ip, data=None: False
        px = "http://u;sessid.s01:p@gw:10000"
        ran = lambda b, e: False
        PR._run_on_egress(False, px, ran, lambda m: None)            # 새 프로필 → 비우고 시작
        assert cleared == ["cookies"] and ("Storage.clearDataForOrigin", "https://www.coupang.com") in sent, (cleared, sent)
        PR._run_on_egress(False, px, ran, lambda m: None)            # 같은 IP → 흔적 유지
        assert cleared == ["cookies"], f"같은 IP 면 비우지 않음: {cleared}"
        egress["ip"] = "2.2.2.2"
        PR._run_on_egress(False, px, ran, lambda m: None)            # 업체가 IP 를 바꿈 → 비움
        assert cleared == ["cookies", "cookies"], f"IP 바뀌면 비움: {cleared}"
    finally:
        config.RANK_PROXY_PRECHECK_EGRESS = saved
        (PR.WingBrowser, bl.resolve_egress_ip, bl.is_blocked, PR._RANK_PROFILE_ROOT) = orig


def main() -> None:
    tests = [
        test_fail_closed,
        test_rank_allocation,
        test_socks_rules,
        test_http_auth_and_challenge_source,
        test_rank_proxy_or_skip,
        test_apply_proxy_override_default_on,
        test_pick_rank_proxy_rotation,
        test_proxy_blocklist,
        test_drive_rank_rotation,
        test_rank_block_images,
        test_semi_block_rotate_signal,
        test_semi_dead_ip,
        test_semi_dead_ip_denied_is_block,
        test_drive_rank_conn_not_block,
        test_drive_rank_conn_streak_stop,
        test_drive_rank_profile_per_ip,
        test_rank_identity_follows_ip,
    ]
    for test in tests:
        test()
        print(f"[PASS] {test.__name__}")
    print(f"ALL PASS: {len(tests)}")


if __name__ == "__main__":
    main()
