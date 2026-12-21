"""정산 런타임 검증 — p84_bi_notices_all_closed ~ p93_web_tools_complete (10개).

verify_settlement_runtime_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_settlement_runtime_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_runtime_common import D, _patched, expect, ok  # noqa: E402

import tempfile
from pathlib import Path


class _BiPage:
    """판매분석 화면 가짜(T-200 ①) — 화면을 열 때마다(받기 시도마다) 공지 n개가 겹쳐 뜸 · 문서 순서상 마지막 = 마지막에 뜬 공지 ·
    sticky = '확인'을 눌러도 안 닫힘 · blocked = 공지 아닌 덮개(정체 미확인 16계정)."""
    url = "https://wing.coupang.com/tenants/business-insight/sales-analysis"

    def __init__(self, n=0, sticky=False, blocked=False):
        self.n, self.sticky, self.blocked = n, sticky, blocked
        self.open, self.clicked, self.handlers, self.logs = [], [], {}, []

    def reload(self):
        self.open = [f"공지{i}" for i in range(1, self.n + 1)]

    def get_by_text(self, t, exact=False):
        return t

    def add_locator_handler(self, loc, fn, **kw):
        self.handlers[loc] = fn

    def remove_locator_handler(self, loc):
        self.handlers.pop(loc, None)

    def get_by_role(self, role, name="", exact=False):
        return f"{role}:{name}"

    def locator(self, sel):
        if sel == "[class*=_overlay_]":             # 덮개 처리기 등록용(D-450 · 이 가짜는 덮개 위 상자 없음)
            return sel
        assert sel == "div", sel
        pg = self

        class Btn:
            def __init__(self, k):
                self.k = k

            def count(self):
                return 1

            def click(self, **kw):
                pg.clicked.append(self.k)
                if not pg.sticky:
                    pg.open.remove(self.k)

        class Notice:
            def __init__(self, k):
                self.k = k

            def get_by_role(self, role, name="", exact=False):
                return Btn(self.k)

            def inner_text(self):
                return f"베타 버전 출시 {self.k} 다시 보지 않기 확인"

        class Box:
            def filter(self, **kw):
                return self

            def count(self):
                return len(pg.open)

            @property
            def last(self):
                return Notice(pg.open[-1])
        return Box()

    def evaluate(self, js, arg=None):
        from coupang_analytics import settlement_evidence_web as EW
        if js == EW._MENU_TEXTS:
            return ["판매분석"]
        return ["_overlay_1lrpb_1 | 쿠팡 윙"]

    def screenshot(self, path):
        Path(path).write_bytes(b"png")


def p84_bi_notices_all_closed():
    print("[P84] T-200 ① 판매분석 BI 공지가 여러 개 겹쳐 뜸(output50 공지 3종 · 4계정 R264 뒤에도 '엑셀 다운로드' 막힘) = 보이는 공지를"
          " 모두 닫은 뒤 클릭 · 6번 닫아도 남음 = 로그+원인 기록 1번(처리기 안 오류 안 올림) · 공지 아닌 덮개 = 3번째 막힘에 화면 캡처(정체 미확인 16계정)")
    from coupang_analytics import collector_report as CR
    from coupang_analytics import settlement_evidence_web as EW

    def fake_download(page, f, t, out_dir, log, menu):  # Playwright 처럼: 화면을 다시 열면 공지가 다시 뜸 → 처리기 → 남은 공지·덮개 = 클릭 막힘
        page.reload()
        if page.open:
            page.handlers["베타 버전 출시"]()
        if page.open or page.blocked:
            raise RuntimeError('<div class="_overlay_1lrpb_1"></div> intercepts pointer events')
        got = Path(out_dir) / "x" / "a.xlsx"
        got.parent.mkdir(parents=True, exist_ok=True)
        got.write_bytes(b"x")
        return got
    olds = (CR.download_report, EW.time.sleep)
    CR.download_report, EW.time.sleep = fake_download, (lambda s: None)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "증빙_휴라엘_쿠팡원본" / "판매분석"
            pg = _BiPage(n=3)
            T = type("T", (), {"log": staticmethod(pg.logs.append), "BASE": Path(tmp)})
            dst = EW._sales_one(T, type("B", (), {"page": pg})(), D("2026-01-01"), D("2026-01-31"), "기간별 판매", "기간별판매", out)
            assert dst.exists() and pg.clicked == ["공지3", "공지2", "공지1"], pg.clicked       # 옛 코드 = 1개씩만 닫혀 3번 막힘
            assert sum("공지 창 닫음" in m for m in pg.logs) == 3 and not any("받기 실패" in m for m in pg.logs), pg.logs
            pg = _BiPage(n=1, sticky=True)
            T = type("T", (), {"log": staticmethod(pg.logs.append), "BASE": Path(tmp)})
            expect(RuntimeError, lambda: EW._sales_one(T, type("B", (), {"page": pg})(), D("2026-01-01"), D("2026-01-31"),
                                                       "기간별 판매", "기간별판매", out), "안 닫히는 공지 = 받기 실패")
            # 처리기 안에서는 오류를 올리지 않음(올리면 처리기만 되풀이·오류 번짐 — 로컬 Chrome 실측) = 로그 + 원인 기록 계정당 1번
            assert sum(f"{EW.BI_MAX}번 닫아도 남음" in m and "원인 기록" in m for m in pg.logs) == 1, pg.logs
            assert len(list((Path(tmp) / "로그" / "증빙_원인기록").glob("판매분석_공지_증빙_휴라엘_*.json"))) == 1
            pg = _BiPage(blocked=True)
            T = type("T", (), {"log": staticmethod(pg.logs.append), "BASE": Path(tmp)})
            expect(RuntimeError, lambda: EW._sales_one(T, type("B", (), {"page": pg})(), D("2026-01-01"), D("2026-01-31"),
                                                       "기간별 판매", "기간별판매", out), "덮개 3번 = 실패")
            rec = list((Path(tmp) / "로그" / "증빙_원인기록").glob("판매분석_덮개_증빙_휴라엘_쿠팡원본_*.json"))
            assert len(rec) == 1 and sum("원인 기록" in m for m in pg.logs) == 1, (rec, pg.logs)     # 3번째 막힘에만 1번
    finally:
        CR.download_report, EW.time.sleep = olds
    ok("겹친 공지 3개 = 모두 닫고 받음 · 안 닫히는 공지 = 상한 뒤 로그+원인 기록 1번 · 공지 아닌 덮개 = 3번째에 화면 캡처 1번")


class _AdQ:
    """광고센터 창 가짜(T-200 ②④) — url · 미납 안내 창(buttons = 그 창 '확인' 버튼 수) · '광고보고서' 글자 없음(Timeout)."""
    def __init__(self, url, unpaid=False, buttons=1):
        self.url, self.unpaid, self.buttons, self.closed, self.clicked = url, unpaid, buttons, False, []

    def wait_for_load_state(self, *a, **k):
        pass

    def wait_for_url(self, pred, timeout=None):
        pass

    def evaluate(self, js, arg=None):
        from coupang_analytics import settlement_evidence_web as EW
        return ["광고 관리"] if js == EW._MENU_TEXTS else None

    def screenshot(self, path):
        Path(path).write_bytes(b"png")

    def close(self):
        self.closed = True

    def get_by_role(self, role, name="", exact=False):
        return f"{role}:{name}"

    def get_by_text(self, t, exact=False):
        from playwright.sync_api import TimeoutError as PwTimeout
        q = self

        class L:
            def count(self):
                return 1 if t == "광고비 미납 안내" and q.unpaid else 0

            def is_visible(self):
                return self.count() > 0

            def click(self, timeout=None):
                raise PwTimeout(f"waiting for get_by_text({t!r})")

            @property
            def first(self):
                return self
        return L()

    def locator(self, sel):
        q = self

        class Btn:
            def count(self):
                return q.buttons

            def click(self, **kw):
                q.clicked.append("확인")
                q.unpaid = False

        class Box:
            def filter(self, **kw):
                return self

            def count(self):
                return 1 if q.unpaid else 0

            @property
            def last(self):
                return self

            def get_by_role(self, role, name="", exact=False):
                return Btn()

            def inner_text(self):
                return "광고비 미납 안내 안녕하세요, 가짜님. 미납 광고비가 발생하여 안내드립니다. 입금 계좌: 은행 000"
        return Box()


def _open_ad(q):
    class Pop:
        value = q

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    return type("B", (), {"page": type("P", (), {"locator": lambda s, *a, **k: type("L", (), {"first": type("F", (), {"click": lambda s: None})()})()})(),
                          "context": type("C", (), {"expect_page": lambda s, timeout=None: Pop()})()})()


def p85_adcenter_onboarding_is_none():
    print("[P85] T-200 ② 광고를 한 번도 안 한 계정(output50 11계정 · 신규 광고주 안내 화면 /on-boarding/ · 정산 광고 자료 '캠페인 없음')"
          " = 광고센터 월별 보고서 '없음'(완료 · 근거 = 주소·화면 캡처) · 옛 = '광고보고서 글자 없음' 실패로 증빙 영원히 미완")
    from coupang_analytics import settlement_evidence_web as EW
    with tempfile.TemporaryDirectory() as tmp:
        logs: list = []
        T = type("T", (), {"BASE": Path(tmp), "log": staticmethod(logs.append), "goto": staticmethod(lambda b, url, label: None)})
        q = _AdQ("https://advertising.coupang.com/on-boarding/basic?internalChannel=WING_LNB&off_site_source=wing.lnb.ads_center")
        sleep, EW.time.sleep = EW.time.sleep, (lambda s: None)
        try:
            res = EW.adcenter_monthly(T, _open_ad(q), "가-유통-kc11345", D("2026-01-01"), D("2026-11-30"), Path(tmp) / "메뉴")
        finally:
            EW.time.sleep = sleep
        rec = list((Path(tmp) / "로그" / "증빙_원인기록").glob("광고센터_광고안함_kc11345_*.json"))
        assert res["결과"] == "없음" and "광고 안 함 — 신규 광고주 안내 화면" in res["내용"] and len(rec) == 1 and str(rec[0]) in res["내용"], res
        assert q.closed and res["파일"] == 0, (q.closed, res)
        # 메뉴 클릭으로 연 광고센터 = 로그인 실패 화면(hellojin) = 같은 '광고 안 함' 경로(D-440·D-442 · '다시 로그인 하기' 안 누름)
        q = _AdQ("https://advertising.coupang.com/user/login-failure")
        EW.time.sleep = lambda s: None
        try:
            res = EW.adcenter_monthly(T, _open_ad(q), "최수진-헬로진-hellojin", D("2026-01-01"), D("2026-11-30"), Path(tmp) / "메뉴")
        finally:
            EW.time.sleep = sleep
        assert res["결과"] == "없음" and "광고 안 함 — 메뉴 클릭 뒤 로그인 실패 화면" in res["내용"] and q.closed, res
        # 광고센터 대시보드인데 '광고보고서' 없음 = 지금처럼 실패(원인 기록)
        q = _AdQ("https://advertising.coupang.com/marketing/dashboard/sales")
        EW.time.sleep = lambda s: None
        try:
            expect(RuntimeError, lambda: EW.adcenter_monthly(T, _open_ad(q), "가-유통-woolins", D("2026-01-01"), D("2026-11-30"), Path(tmp) / "메뉴"),
                   "대시보드 + 광고보고서 없음 = 실패")
        finally:
            EW.time.sleep = sleep
    ok("신규 광고주 안내 화면 = '없음'(근거 주소·캡처 · 창 닫음) · 대시보드에서 글자 없음 = 실패 그대로")


def p86_adcenter_unpaid_notice_closed():
    print("[P86] T-200 ④ 광고센터 '광고비 미납 안내' 창(output50 ski1121 · 버튼 '확인'만)이 '광고보고서' 클릭을 가림 = 그 창 '확인'만 눌러 닫음"
          " · 못 닫으면(버튼 수가 1이 아님) 누르지 않고 창 글자 앞부분 기록(계좌 줄 전까지)")
    from coupang_analytics import settlement_evidence_web as EW
    logs: list = []
    T = type("T", (), {"log": staticmethod(logs.append), "goto": staticmethod(lambda b, url, label: None)})
    sleep, EW.time.sleep = EW.time.sleep, (lambda s: None)
    try:
        q = _AdQ("https://advertising.coupang.com/marketing/dashboard/sales", unpaid=True)
        assert EW.open_adcenter(T, _open_ad(q), "가-디프-ski1121") is q
        assert q.clicked == ["확인"] and not q.unpaid and any("'광고비 미납 안내' 창 닫음" in m for m in logs), (q.clicked, logs)   # 옛 = 안 닫음
        logs.clear()
        q = _AdQ("https://advertising.coupang.com/marketing/dashboard/sales", unpaid=True, buttons=2)
        EW.open_adcenter(T, _open_ad(q), "가-디프-ski1121")
        assert q.clicked == [] and q.unpaid and any("창을 못 닫음" in m and "계좌" not in m for m in logs), (q.clicked, logs)
    finally:
        EW.time.sleep = sleep
    ok("미납 안내 창 = '확인'만 눌러 닫음 · 버튼이 1개가 아니면 안 누르고 글자 앞부분 기록(계좌 줄 없음)")


def p87_ads_refetch_keeps_old_until_new():
    print("[P87] T-200 ⑤ 옛 질의 광고정산 다시 받기 — 새 자료를 받은 뒤에만 옛 파일을 보관으로 옮김(받기 실패 = 옛 파일 그대로) · 옛 코드가 먼저"
          " 옮기고 실패한 달(output50 hk66597582 202605·06 주 폴더에서 빠짐) = 다음 받기 실패 때 되돌림")
    import json
    from coupang_analytics import settlement_ads as AD
    from coupang_analytics import settlement_wing_api as API
    acct, state = "x-hk66597582", {"fail": True}

    def call(method, path, body):
        if "getDailySettlement" in body["query"]:
            if state["fail"]:
                raise API.SiteChangedError("ApiBlocked: /marketing-reporting/v2/graphql")
            return {"data": {"getDailySettlement": {"summary": {}, "items": [], "subtotals": {}}}}
        raise AssertionError(body["query"])

    def setup(d: Path, in_main: bool) -> Path:
        (d / AD.REFETCH).write_text(json.dumps({acct: ["202605"]}), encoding="utf-8")
        for f in (f"{acct}_밀크런_202605.xlsx", f"{acct}_매출성장광고_202605.xlsx"):
            (d / f).write_bytes(b"PK")
        old = (d if in_main else d / AD.OLD_KEEP) / f"{acct}_광고정산_202605.json"
        old.parent.mkdir(exist_ok=True)
        old.write_text(json.dumps({"summary": {"nonRod": {"totalFinalAmount": 5}}, "items": []}), encoding="utf-8")
        return d / f"{acct}_광고정산_202605.json"
    for in_main in (True, False):
        with tempfile.TemporaryDirectory() as tmp:
            main = setup(Path(tmp), in_main)
            state["fail"] = True
            s = AD.collect(call, lambda url: b"PK", Path(tmp), acct, D("2026-05-01"), D("2026-06-10"))
            assert main.exists() and "subtotals" not in json.loads(main.read_text(encoding="utf-8")), (in_main, s)   # 옛 = 보관으로 옮겨져 빠짐
            assert not (Path(tmp) / AD.OLD_KEEP / main.name).exists() and s["실패"] and s["남은 달"] == 0, (in_main, s)
            state["fail"] = False                                                   # 다음 날 받기 성공 = 그때 보관
            s = AD.collect(call, lambda url: b"PK", Path(tmp), acct, D("2026-05-01"), D("2026-06-10"))
            assert "subtotals" in json.loads(main.read_text(encoding="utf-8")) and (Path(tmp) / AD.OLD_KEEP / main.name).exists(), s
            assert s["다시 받음"] == ["202605"] and not s["실패"], s
    ok("다시 받기 실패 = 옛 파일 그대로(먼저 옮겨진 달은 되돌림) · 성공 = 새 파일 + 옛 파일 보관")


def p92_adcenter_visible_month_and_sales_note():
    print("[P92] D-468 광고센터 월 칸 = 보이는 글자만 누름(숨은 aria-live '2026년 11월' 이 먼저 있어 12-02부터 30초 시간 초과) ·"
          " 보이는 칸 없음 = 화면 기록 + 실패 · 판매분석 3번 실패(덮개 아님)도 화면 기록 1번")
    from coupang_analytics import collector_report as CR
    from coupang_analytics import settlement_evidence_web as EW
    from playwright.sync_api import sync_playwright
    html = """<span aria-live="polite" style="display:none">2026년 11월</span>
<button id="m" onclick="document.getElementById('o').hidden=false">2026년 11월</button>
<ul id="o" hidden><li onclick="document.title='10'">2026년 10월</li><li onclick="document.title='11'">2026년 11월</li></ul>"""
    from coupang_analytics.browser import find_chrome
    sleep, EW.time.sleep = EW.time.sleep, (lambda s: None)
    old = CR.download_report
    try:
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            T = type("T", (), {"log": staticmethod(lambda m: None), "BASE": Path(tmp)})
            br = pw.chromium.launch(executable_path=find_chrome(), headless=True)
            q = br.new_page()
            q.set_content(html)
            assert EW._pick_month(T, q, "가-유통-x1", "202610") and q.title() == "10", q.title()
            q.set_content(html)
            assert EW._pick_month(T, q, "가-유통-x1", "202612") is False                        # 아직 없는 달 = 건너뜀
            q.set_content('<span style="display:none">2026년 11월</span>')
            lim, EW.AD_MONTH_WAIT = EW.AD_MONTH_WAIT, 300
            try:
                expect(RuntimeError, lambda: EW._pick_month(T, q, "가-유통-x1", "202610"), "보이는 월 칸 없음 = 실패")
            finally:
                EW.AD_MONTH_WAIT = lim
                br.close()
            notes = Path(tmp) / "로그" / "증빙_원인기록"
            assert len(list(notes.glob("광고센터_월칸_*.json"))) == 1, list(notes.iterdir())

            def fail(*a, **k):
                raise RuntimeError("내려받기가 시작되지 않음")
            CR.download_report = fail
            pg = _BiPage()
            T = type("T", (), {"log": staticmethod(pg.logs.append), "BASE": Path(tmp)})
            expect(RuntimeError, lambda: EW._sales_one(T, type("B", (), {"page": pg})(), D("2026-01-01"), D("2026-01-31"),
                                                       "상품별 판매", "상품별판매", Path(tmp) / "증빙_a_쿠팡원본" / "판매분석"), "받기 3번 실패")
            assert len(list(notes.glob("판매분석_받기실패_*.json"))) == 1, list(notes.iterdir())
    finally:
        CR.download_report, EW.time.sleep = old, sleep
    ok("숨은 글자 건너뛰고 보이는 월 칸 · 없는 달 = 건너뜀 · 칸 없음 = 기록+실패 · 판매분석 받기 실패 = 화면 기록 1번")


def p88_refund_finished_months_only():
    print("[P88] T-200 ⑥ 우대수수료 환급 요청 = 끝난 달만(진행 중 달은 엑셀 목록에 안 생김 · output50 7계정 매 회차 20분 다 기다리고 실패 ·"
          " 받은 파일 = 1~10월 · 빠진 1건 = 11월)")
    from coupang_analytics import settlement_evidence_web as EW
    assert EW.refund_last_day(D("2026-11-30")) == D("2026-10-31")
    assert EW.refund_last_day(D("2026-12-01")) == D("2026-11-30") and EW.refund_last_day(D("2026-12-02")) == D("2026-11-30")
    got: list = []
    page = type("P", (), {"check": lambda s, sel: None})()
    T = type("T", (), {"goto": staticmethod(lambda b, url, label: None)})
    olds = (EW._refund_request_month, EW.time.sleep)
    EW._refund_request_month, EW.time.sleep = (lambda p, ws, we: got.append((ws, we)) or True), (lambda s: None)
    try:
        res = EW.refund_request(T, type("B", (), {"page": page})(), "x", D("2026-01-01"), D("2026-11-30"))
    finally:
        EW._refund_request_month, EW.time.sleep = olds
    assert len(got) == 10 and got[-1] == (D("2026-10-01"), D("2026-10-31")) and res["요청"] == 10, got   # 옛 = 11개(11-01~11-29 포함)
    ok("환급 요청 = 지난달 말까지 끝난 달만(11-30 실행 = 1~10월 10개)")


def p89_adcenter_no_account_not_failure():
    print("[P89] T-200 ③ 광고 안 함(메뉴로 연 광고센터 = 로그인 실패 화면 hellojin · 질의가 200 HTML hk66597582) = '광고 안 함'(의심 아님 D-442) ·"
          " 광고비 받기 '실패' 아님(3번 셈·정산서 배치 건너뛰기 아님 · 소유자 11-30 · D-440) · 밀크런은 그대로 · 403 차단 = 그대로 실패")
    import json
    from types import SimpleNamespace
    import settlement_dl_collect as COLL
    from coupang_analytics import settlement_ads as AD
    from coupang_analytics import settlement_wing_api as API
    html = API.ApiBlocked("/marketing-reporting/v2/graphql → 200 (text/html; charset=utf-8) '<!DOCTYPE html><html lang=\"ko\">'")
    block = API.ApiBlocked("/marketing-reporting/v2/graphql → 403 (text/html) '<html>'")
    assert AD.html_login(html) and not AD.html_login(block)
    # 창 안 질의: 로그인 실패 화면 = 질의 없이 계정 없음 · 200 HTML = 계정 없음 · 403 = 그대로 차단 의심
    calls: list = []
    olds = API.call
    try:
        API.call = lambda q, m, path, body: calls.append(path) or {"data": {}}
        expect(AD.NoAdCenter, lambda: COLL.ad_call(SimpleNamespace(url="https://advertising.coupang.com/user/login-failure"), "POST", AD.GQL, {}),
               "로그인 실패 화면")
        assert calls == [], calls                                                        # '다시 로그인 하기'·질의 안 함
        for exc, want in ((html, AD.NoAdCenter), (block, API.ApiBlocked)):
            API.call = lambda q, m, path, body, e=exc: (_ for _ in ()).throw(e)
            expect(want, lambda: COLL.ad_call(SimpleNamespace(url="https://advertising.coupang.com/marketing/dashboard/sales"), "POST", AD.GQL, {}),
                   want.__name__)
    finally:
        API.call = olds
    # 수집: 계정 없음 = 실패 0 · 남은 달 = 밀크런만 · 상태 기록 · 다음에 받히면 지움
    state = {"없음": True}

    def call(method, path, body):
        if state["없음"]:
            raise AD.NoAdCenter("메뉴로 연 광고센터 = 로그인 실패 화면")
        q = body["query"]
        if "getDailySettlement" in q:
            return {"data": {"getDailySettlement": {"summary": {}, "items": [], "subtotals": {}}}}
        if "getCampaignList" in q:
            return {"data": {"getCampaignList": []}}
        raise AssertionError(q)
    with tempfile.TemporaryDirectory() as d:
        s = AD.collect(call, lambda url: b"PK", Path(d), "x-hellojin", D("2026-09-01"), D("2026-11-30"))
        assert s["실패"] == [] and "로그인 실패 화면" in s[AD.NO_CENTER] and s["진행 달"] == [], s           # 옛 = 실패 2달(500)·3번 셈
        assert sorted(p_.name[-11:-5] for p_ in Path(d).glob("*_밀크런_*.xlsx")) == ["202609", "202610"] and s["남은 달"] == 0, s
        st_p = Path(d) / "x-hellojin_광고.json"
        assert json.loads(st_p.read_text(encoding="utf-8")).get(AD.NO_CENTER) and AD.left_months(Path(d), "x-hellojin", D("2026-09-01"), D("2026-11-30")) == 0
        state["없음"] = False
        s = AD.collect(call, lambda url: b"PK", Path(d), "x-hellojin", D("2026-09-01"), D("2026-11-30"))
        assert not s[AD.NO_CENTER] and AD.NO_CENTER not in json.loads(st_p.read_text(encoding="utf-8")) and s["진행 달"] == ["202611"], s
    ok("로그인 실패 화면·200 HTML = 광고 안 함(실패 아님 · 질의 안 함) · 403 = 차단 그대로 · 밀크런 그대로 · 받히면 표시 지움")


class _PromoPage:
    """판매분석 덮개 위 광고 권유 상자 가짜(D-450) — boxes = 덮개 위 상자들(JS _PROMO_SCAN 이 돌려주는 모양) · real = 진짜 X (상자 번호,
    누를것 번호) · 화면을 다시 열 때마다 덮개+상자가 다시 뜸(X 를 누르면 그 시도에서 사라짐)."""
    url = "https://wing.coupang.com/tenants/business-insight/sales-analysis"

    def __init__(self, boxes, real=None):
        self.boxes, self.real, self.blocked = boxes, real, False
        self.clicked, self.handlers, self.logs, self.scrolled = [], {}, [], 0

    def reload(self):
        self.blocked = True

    def get_by_text(self, t, exact=False):
        return t

    def locator(self, sel):
        return sel

    def add_locator_handler(self, loc, fn, **kw):
        self.handlers[loc] = (fn, kw)

    def remove_locator_handler(self, loc):
        self.handlers.pop(loc, None)

    def evaluate(self, js, arg=None):
        import copy
        from coupang_analytics import settlement_evidence_web as EW
        if js == EW._MENU_TEXTS:
            return ["판매분석"]
        if "scrollTo" in str(js):
            self.scrolled += 1
            return None
        if js == EW._PROMO_SCAN:
            got = copy.deepcopy(self.boxes) if self.blocked else []
            if arg and arg.get("click") and self.blocked:
                bi, ci = arg["click"]
                got[bi]["누를것"][ci]["눌림"] = True
                self.clicked.append((bi, ci))
                self.blocked = tuple(arg["click"]) != self.real
            return got
        return ["_overlay_1lrpb_1 | 쿠팡 윙"] if js == EW._OVERLAY_TEXT else None

    def screenshot(self, path):
        Path(path).write_bytes(b"png")


def _promo_box(*items):
    return {"글": "매출을 키워보세요! 광고로 노출 늘리기", "위치": [-40, -20, 200, 110],
            "누를것": [dict({"글": "", "aria": "", "title": "", "class": "", "버튼": True, "위치": [0, 0, 20, 20]}, **i) for i in items]}


def p91_login_command_otp_wait():
    print("[P91] R274 2차 인증 로그인 = login 명령 — 계정 1개·보이는 창·2단계 인증이면 사람 대기 · 받기 없음 · 정산 자동 수집 중이면 거부")
    import contextlib
    import settlement_dl_accounts as ACCTS
    import settlement_dl_core as CORE
    import settlement_dl_session as SESS
    from types import SimpleNamespace
    from coupang_analytics import app_process as AP
    from coupang_analytics import settlement_runlog as RLG
    from coupang_analytics.registry_lock import registry_lock
    calls: list = []

    @contextlib.contextmanager
    def fake_session(a, hidden, until=None, wait_otp=False):
        calls.append((a.account_id, hidden, wait_otp))
        if a.account_id == "otp":
            raise CORE.SessionSkip("로그인 미완료(otp: 2단계 인증 화면)", "사람 조치")
        yield None

    def fake_load(only):
        if only - {"lslfgh", "otp"}:
            raise SystemExit(f"정산 계정에 없는 계정: {sorted(only)}")
        return [SimpleNamespace(account_id=x) for x in sorted(only)]
    with tempfile.TemporaryDirectory() as tmp:
        def run(acc):
            CORE.LOG = RLG.RunLog(tmp, echo=lambda m: None)
            return SESS.cmd_login(SimpleNamespace(accounts=acc))

        def status():
            return (Path(tmp) / "로그" / "_현재상태.txt").read_text(encoding="utf-8")

        def body():
            assert run("lslfgh") == 0 and calls == [("lslfgh", False, True)], calls   # 보이는 창 + 사람 대기
            assert "상태: 완료" in status() and "2차 인증 로그인 성공: lslfgh" in status(), status()
            assert run("otp") == 1 and "상태: 종료" in status() and "실패: otp" in status(), status()
            n = len(calls)
            assert run("lslfgh,otp") == 2 and run("") == 2 and run("nobody") == 2 and len(calls) == n, calls  # 1개만
            assert "정산 계정에 없는 계정" in status(), status()
            with registry_lock(Path(tmp) / "_잠금" / "_watch.lock", wait_sec=0):     # 정산 자동 수집이 도는 중
                assert run("lslfgh") == 3 and len(calls) == n, calls                     # 브라우저 안 띄움
            assert "정산 자동 수집이 도는 중" in status(), status()
        _patched([(SESS, "session", fake_session), (ACCTS, "load_accounts", fake_load), (ACCTS, "name_of", lambda a: a.account_id),
                  (CORE, "BASE", Path(tmp)), (CORE, "LOG", None)], body)
    cmd, _cwd = AP.settle_login_cmd("lslfgh")
    assert cmd[-3:] == ["login", "--accounts", "lslfgh"], cmd
    said: list = []
    assert AP.start_settle_login(said.append, " ") is None and AP.start_settle_login(said.append, "a,b") is None
    assert all("계정ID 1개" in s for s in said) and len(said) == 2, said
    ok("login 명령 = 계정 1개만 · session(보이는 창·wait_otp) · 성공/실패/거부 상태 줄 · 정산 자동 수집 중이면 브라우저 안 띄움")


def p90_promo_box_x_only():
    print("[P90] T-202 D-450 판매분석 덮개 위 보라색 광고 권유 상자(output54 67캡처 · 말풍선 7/67 은 덮개 아래) = 그 상자 안 X 가 정확히 1개일 때만"
          " 누름 · '광고로 노출 늘리기'·'30일 동안 무료로 확인하기' 안 누름 · X 0개·2개 = 안 누르고 원인 기록(맨 위 캡처+상자 글자) 계정당 1번")
    import json
    from coupang_analytics import collector_report as CR
    from coupang_analytics import settlement_evidence_web as EW
    ad = {"글": "광고로 노출 늘리기", "버튼": True, "class": "btn-close-cta"}       # 금지 글자 = class 에 close 가 있어도 안 누름
    trial = {"글": "30일 동안 무료로 확인하기", "aria": "닫기"}
    icon = {"class": " icon-close"}
    assert EW._promo_x(_promo_box(ad, icon)) == [1] and EW._promo_x(_promo_box(ad, trial)) == []
    assert EW._promo_x(_promo_box({"글": "×", "버튼": False})) == [0] and EW._promo_x(_promo_box({"aria": "Close"}, {"글": "i"})) == [0]
    menu = {"글": "기간별 판매 상품별 판매", "위치": [0, 0, 100, 60], "누를것": [dict(icon, 글="", aria="", title="", 버튼=True)]}

    def fake_download(page, f, t, out_dir, log, menu):  # Playwright 처럼: 화면 열기 → 덮개 보이면 처리기 → 남아 있으면 클릭 막힘
        page.reload()
        fn, kw = page.handlers[EW.OVERLAY_SEL]
        assert kw.get("no_wait_after") is True, kw              # 막지 않는 덮개에서 처리기 뒤 기다리다 멈추지 않게
        fn()
        if page.blocked:
            raise RuntimeError('<div class="_overlay_1lrpb_1"></div> intercepts pointer events')
        got = Path(out_dir) / "x" / "a.xlsx"
        got.parent.mkdir(parents=True, exist_ok=True)
        got.write_bytes(b"x")
        return got
    olds = (CR.download_report, EW.time.sleep)
    CR.download_report, EW.time.sleep = fake_download, (lambda s: None)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "증빙_휴라엘_쿠팡원본" / "판매분석"
            pg = _PromoPage([menu, _promo_box(ad, icon)], real=(1, 1))   # 다운로드 메뉴 상자는 대상 아님(번호는 거르기 전 그대로)
            T = type("T", (), {"log": staticmethod(pg.logs.append), "BASE": Path(tmp)})
            dst = EW._sales_one(T, type("B", (), {"page": pg})(), D("2026-01-01"), D("2026-01-31"), "기간별 판매", "기간별판매", out)
            assert dst.exists() and pg.clicked == [(1, 1)], pg.clicked           # 옛 코드 = 덮개 3번 막힘 → 실패
            assert sum("덮개 위 상자 X 누름" in m for m in pg.logs) == 1 and not pg.handlers, (pg.logs, pg.handlers)
            for k, items in enumerate(((ad, trial), (ad, icon, {"aria": "닫기"}))):   # X 0개(금지 버튼만) · X 2개 = 안 누름
                out = Path(tmp) / f"증빙_계정{k}_쿠팡원본" / "판매분석"
                pg = _PromoPage([_promo_box(*items)])
                T = type("T", (), {"log": staticmethod(pg.logs.append), "BASE": Path(tmp)})
                noted: set = set()
                for menu_ in EW.SALES_MENUS:                                    # 같은 계정 두 번 받기 = 원인 기록 1번
                    expect(RuntimeError, lambda: EW._sales_one(T, type("B", (), {"page": pg})(), D("2026-01-01"), D("2026-01-31"),
                                                               *menu_, out, noted), "덮개 3번 = 실패")
                assert pg.clicked == [] and pg.scrolled == 1 and sum("누르지 않음(D-450)" in m for m in pg.logs) == 1, pg.logs
            recs = sorted((Path(tmp) / "로그" / "증빙_원인기록").glob("판매분석_덮개위상자_*.json"))
            assert len(recs) == 2, recs
            rec = json.loads(recs[-1].read_text(encoding="utf-8"))
            assert rec["덮개 위 상자"][0]["글"].startswith("매출을 키워보세요") and len(rec["덮개 위 상자"][0]["누를것"]) == 3, rec
            assert recs[-1].with_suffix(".png").exists()
    finally:
        CR.download_report, EW.time.sleep = olds
    ok("덮개 위 상자 X 1개 = 그것만 누르고 받음(메뉴 상자 건너뜀) · 금지 버튼만·X 2개 = 안 누름 + 맨 위 캡처·상자 글자 기록 계정당 1번")


def p93_web_tools_complete():
    print("[P93] R280 광고비 51계정 실패(12-21) — 받기 모듈을 나눈 뒤 광고센터·증빙 화면 단계(settlement_evidence_web)에 넘긴 도구 묶음에"
          " goto·log 등이 없었음 = 실제 부르는 길(collect_ads·cmd_evidence)로 넘긴 묶음에 그 모듈이 쓰는 이름이 전부 있음")
    import ast
    import inspect
    from types import SimpleNamespace
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE
    import settlement_dl_evidence as EVID
    import settlement_dl_fetch as FETCH
    import settlement_dl_session as SESS
    from coupang_analytics import settlement_ads as AD
    from coupang_analytics import settlement_evidence_web as EW
    used = {n.attr for n in ast.walk(ast.parse(inspect.getsource(EW)))
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "T"}
    assert {"goto", "api", "log", "_get_bytes", "BASE"} <= used, used
    acc = SimpleNamespace(account_id="x1", owner="가", business="나", biz_name="나", rep_name="가")
    seen: dict = {}

    def step(label):
        return lambda T, *a, **k: seen.__setitem__(label, T) or {"결과": "정상", "내용": "", "파일": 0}
    steps = ("missing_week_costs", "refund_request", "sales_originals", "wing_statements", "wallet", "rg_ad_milkrun",
             "adcenter_monthly", "refund_fetch")
    errors: list = []
    lg = SimpleNamespace(record=lambda *a, **k: None, saved=lambda *a, **k: None, remaining=lambda *a, **k: None,
                         error=lambda *a: errors.append(a))
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "정산_셀독전환"                      # 저장 폴더는 실행 중 바뀜(셀독전환) — 부를 때 값이어야 함
        args = SimpleNamespace(out=tmp, redo=True, start=D("2026-11-01"), end=D("2026-11-30"), until=None)

        def fake_collect(call, *a, **k):
            call("POST", AD.GQL, {})
            return {"남은 달": 0}

        def body():
            COLL.collect_ads(acc, None, args)
            EVID.cmd_evidence(acc, None, args, [])
        _patched([(CORE, "LOG", lg), (CORE, "BASE", base), (CORE, "ORIGINALS", None), (CORE, "TRIES", None),
                  (EVID.ACCTS, "name_of", lambda a: "가-나-x1"), (AD, "collect", fake_collect), (COLL, "ad_call", lambda *a: {}),
                  (COLL, "cmd_run", lambda *a, **k: None), (FETCH, "past_until", lambda a: False),
                  (EW, "open_adcenter", lambda T, b, label: seen.__setitem__("광고비", T) or SimpleNamespace(close=lambda: None)),
                  *[(EW, n, step(n)) for n in steps]], body)
        assert not errors and set(seen) == {"광고비", *steps}, (errors, sorted(seen))
        for label, T in seen.items():
            assert not [n for n in used if not hasattr(T, n)], (label, sorted(n for n in used if not hasattr(T, n)))
            assert (T.goto, T.api, T._get_bytes, T.log, T.BASE) == (SESS.goto, SESS.api, FETCH._get_bytes, CORE.log, base), label
    ok(f"광고비 1 · 증빙 {len(steps)}단계에 넘긴 묶음 = 쓰는 이름 {len(used)}개 전부 있음 · 저장 폴더 = 부를 때 값")
