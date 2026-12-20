"""핀(로그인·발견·반자동 순위) — pin_rank_proxy_down_blank ~ pin_rank_two_periods (15개).

pin_login_ranks.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 pin_login_ranks.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from pin_login_ranks_common import (  # noqa: E402
    _COUNT, _FakeWing, _SPEC, _check, _install_rank_fakes, _rank_wb)

import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

from coupang_analytics import config  # noqa: E402
from coupang_analytics import collector_report as CR  # noqa: E402
from coupang_analytics import pipeline as P  # noqa: E402
from coupang_analytics import pipeline_ranks as PR  # noqa: E402  (③순위 분리 — rank 내부 patch 대상)
from coupang_analytics import pipeline_ranks_page as RP  # noqa: E402
from coupang_analytics import rank as R  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402
from playwright.sync_api import TimeoutError as PWTimeout  # noqa: E402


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
    orig = (RP._wait_results_loaded, PR.drive_rank, PR.rotation_can_rotate, RP._connection_down)

    def fake_drive(offscreen, run_once, log, should_stop=None, halt_reason=None, progress=None):
        run_once(_FakeWing(), "ip0")
        _check(halt_reason() == "conn" and progress() == 1, f"장애 사유 conn·잰 수 1 을 drive_rank 에 넘김 {halt_reason()} {progress()}")
        return True   # 연결 장애 30번 연속(카운터·멈춤 판정은 test_proxy_patch test_drive_rank_conn_streak_stop)
    logs: list[str] = []
    try:
        RP._wait_results_loaded, PR.drive_rank, PR.rotation_can_rotate = wait, fake_drive, (lambda: True)
        RP._connection_down = lambda b: down["v"]
        P._track_ranks_semi(wb, path, logs.append, lambda: False)
    finally:
        RP._wait_results_loaded, PR.drive_rank, PR.rotation_can_rotate, RP._connection_down = orig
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
    orig = RP._EVIDENCE_DIR
    try:
        RP._EVIDENCE_DIR = d
        _check(PR._block_marker(_Pg()) == "사용권한", "판정 단어 = 사용권한")
        infos = [RP._save_block_evidence(_Pg(), f"키워드{i}", "사용권한") for i in range(25)]
    finally:
        RP._EVIDENCE_DIR = orig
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
_REAL_SUBMIT_SEARCH = RP._submit_search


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
    orig_wait = CR._wait_new_xlsx
    try:
        CR._wait_new_xlsx = lambda d, t, log, ev, page: Path(d) / "x.xlsx"
        with tempfile.TemporaryDirectory() as tmp:
            pg = _FakeSalesPage()
            CR.download_report(pg, "2026-09-01", "2026-09-30", out_dir=tmp)
            _check(pg.clicked == ["엑셀 다운로드", "상품별 판매"], f"기본 = 상품별 판매 클릭: {pg.clicked}")
            _check("start_date=2026-09-01&end_date=2026-09-30" in pg.url, "조회 기간 주소")
            pg = _FakeSalesPage()
            CR.download_report(pg, "2026-09-01", "2026-09-30", out_dir=tmp, menu="기간별 판매")
            _check(pg.clicked == ["엑셀 다운로드", "기간별 판매"], f"menu=기간별 판매 클릭: {pg.clicked}")
    finally:
        CR._wait_new_xlsx = orig_wait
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
