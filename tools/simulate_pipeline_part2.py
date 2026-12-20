"""파이프라인 시뮬레이션 — scenario_staff_keywords_pulled ~ scenario_business_rename_keeps_history (17개).

simulate_pipeline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 simulate_pipeline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from simulate_pipeline_common import (  # noqa: E402
    _STATE, _account_one_vid, _accounts, _check, _keywords_in, _ops, _run1, _run2, _run3, _sheets)

import json
from datetime import date
import tempfile
from pathlib import Path

from coupang_analytics import config  # noqa: E402
from coupang_analytics import pipeline as P  # noqa: E402
from coupang_analytics.input_list import Account, InputList, Option, Product  # noqa: E402


def scenario_staff_keywords_pulled():
    print("[시나리오 17] 직원 입력 키워드 역머지(E1) — ① 시작에 결과시트 키워드를 워크북에 넣고 그 뒤에 미러링")
    d = Path(tempfile.mkdtemp(prefix="sim17_"))
    accts = _accounts(["a1"])
    _ops(accts, d, date_from="2026-09-02", date_to="2026-09-02")           # 1일차: 상품·AI 키워드 생성
    order: list[str] = []
    orig_pull, orig_push, orig_fill = P.pull_gsheet_keywords, P.push_gsheet, P.pull_gsheet_blank_cells

    def fake_pull(wb, url, log):                 # 직원이 결과시트에 '직원키워드' 를 타이핑해 둔 상태
        order.append("pull")
        biz = wb.account_sheets()[0]
        wb.add_product_keywords(biz, wb.products_of(biz)[0], ["직원키워드"])

    P.pull_gsheet_keywords = fake_pull
    P.pull_gsheet_blank_cells = lambda wb, url, skip, log: order.append(f"fill:{skip}") or 0   # T-159 실 API 안 부름
    P.push_gsheet = lambda wb, url, log, **k: order.append("push")
    try:
        snap = _run1(accts, d, date_from="2026-09-03", date_to="2026-09-03", carry_forward=True,
                     gsheet_output_url="https://docs.google.com/spreadsheets/d/SIM/edit")
    finally:
        P.pull_gsheet_keywords, P.push_gsheet, P.pull_gsheet_blank_cells = orig_pull, orig_push, orig_fill
    _check(order[:2] == ["fill:['09.03']", "pull"] and "push" in order,
           f"① 시작에 빈 칸 채움(이번 회차 칸 뺌 T-159) → 역머지 → 그 뒤 미러링 {order}")
    _check("직원키워드" in _keywords_in(snap), "① 결과(→ 결과시트 미러링 원본)에 직원 키워드 보존")


def _one_product(opts):
    """상품-P 1개(옵션 목록 [(라벨, vid)]) 계정 — 옵션 구성 변경 검증용."""
    p = Product(name="상품-P", options=[Option(label=l, vendor_item_ids=[v], product_ids=[]) for l, v in opts],
                kind=config.KIND_CONTRACT)
    return InputList(accounts=[Account("a1", "대표-a1", "비즈-a1", [p])], errors=[])


def _ranks_of(wb, biz, pname, label):
    col = wb._date_col.get(biz, {}).get(label)
    return {kw: (wb.wb[biz].cell(wb._kw_row[(biz, pname, kw)], col).value if col else None)
            for kw in wb.product_keywords(biz, pname)}


def scenario_same_day_resume_keeps_stage23():
    print("[시나리오 18] 같은 날 두 번째 실행('이어서 하기')이 앞 실행의 ②키워드·③순위를 지우지 않음")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login={"b1"})
    d = Path(tempfile.mkdtemp())
    from coupang_analytics.workbook import OutputWorkbook
    today = date.today().isoformat()
    il = _accounts(["a1", "b1"])
    _ops(il, d, date_from=today, date_to=today, date_label=today)        # 실행1: b1 차단 → 진행 파일 남음
    _check(bool(P.resumable_progress(d)), "실행1 뒤 진행 파일 남음(b1 미완료)")
    _STATE["block_login"] = set()
    _run1(il, d, date_from=today, date_to=today, date_label=today, resume=True, carry_forward=True)   # 실행2 ①
    wb = OutputWorkbook.load(P._master_path(d))
    biz = "비즈-a1"
    pname = wb.products_of(biz)[0]
    lbl = wb.latest_date(biz)
    _check(wb.product_keywords(biz, pname) == ["kw1", "kw2"], f"실행1 ② 키워드 보존 {wb.product_keywords(biz, pname)}")
    _check(all(v == "3위" for v in _ranks_of(wb, biz, pname, lbl).values()) and _ranks_of(wb, biz, pname, lbl),
           f"실행1 ③ 순위 보존 {_ranks_of(wb, biz, pname, lbl)}")
    _check("비즈-b1" in wb.account_sheets(), "실행2 가 남은 계정(b1) 수집")


def scenario_option_change_keeps_keyword_section():
    print("[시나리오 19] 옵션 구성이 바뀌어 2차 블록만 남아도 대표 블록에 키워드·순위 칸이 생김")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set())
    d = Path(tempfile.mkdtemp())
    from coupang_analytics.workbook import OutputWorkbook
    _ops(_one_product([("화이트", "vA"), ("블랙", "vB")]), d, date_from="2026-09-01", date_to="2026-09-01")
    _ops(_one_product([("블랙", "vB")]), d, date_from="2026-09-02", date_to="2026-09-02", carry_forward=True)
    wb = OutputWorkbook.load(P._master_path(d))
    blocks = [(p, wb.has_keyword_section("비즈-a1", p), wb.product_keywords("비즈-a1", p)) for p in wb.products_of("비즈-a1")]
    _check(len(blocks) == 1 and blocks[0][1], f"남은 대표 블록에 키워드 구역 {blocks}")
    _check(blocks[0][2] == ["kw1", "kw2"], f"② 가 키워드를 채움 {blocks}")
    _check(all(v == "3위" for v in _ranks_of(wb, "비즈-a1", blocks[0][0], "09.02").values()), "③ 순위 기록")


def scenario_rep_swap_moves_keywords():
    print("[시나리오 24] 쿠팡 옵션 순서가 바뀌어 대표가 바뀌면 옛 대표의 키워드·순위 이력이 새 대표로 옮겨짐(C1)")
    # 실측(최문석 팔찌경보기 10-10): 대표가 '(1개 #2)'→'(1개)'로 바뀌어 새 대표 키워드 0개·옛 대표만 계속 ③ 검색.
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set())
    d = Path(tempfile.mkdtemp())
    from coupang_analytics.workbook import OutputWorkbook
    _ops(_one_product([("화이트", "vA"), ("블랙", "vB")]), d, date_from="2026-09-01", date_to="2026-09-01")
    _ops(_one_product([("블랙", "vB"), ("화이트", "vA")]), d, date_from="2026-09-02", date_to="2026-09-02",
         carry_forward=True)
    wb = OutputWorkbook.load(P._master_path(d))
    biz = "비즈-a1"
    rep, old = "상품-P (블랙)", "상품-P (화이트)"
    _check(wb.product_keywords(biz, rep) == ["kw1", "kw2"], f"새 대표 키워드 {wb.product_keywords(biz, rep)}")
    _check(all(v == "3위" for v in _ranks_of(wb, biz, rep, "09.01").values()) and _ranks_of(wb, biz, rep, "09.01"),
           f"옛 대표의 09.01 순위 이력이 새 대표로 {_ranks_of(wb, biz, rep, '09.01')}")
    _check(not wb.has_keyword_section(biz, old) and not wb.product_keywords(biz, old),
           f"옛 대표는 판매정보만(키워드 칸 없음 — ③ 중복 검색 방지) {wb.product_keywords(biz, old)}")


def scenario_rank_label_matches_sales_column():
    print("[시나리오 20] ③에 '2026-09-02'(ISO)가 넘어와도 ①과 같은 '09.02' 칸에 기록·채운 칸은 다시 안 잼")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set())
    d = Path(tempfile.mkdtemp())
    from coupang_analytics.workbook import OutputWorkbook
    _run1(_account_one_vid("vidA"), d, date_from="2026-09-01", date_to="2026-09-01", date_label="2026-09-02")
    _run2(d)
    _run3(d, date_label="2026-09-02")
    wb = OutputWorkbook.load(P._master_path(d))
    _check(list(wb._date_col["비즈-a1"]) == ["09.02"], f"날짜 칸 하나('09.02') {list(wb._date_col['비즈-a1'])}")
    _check(all(v == "3위" for v in _ranks_of(wb, "비즈-a1", "상품-a1", "09.02").values()), "순위가 ①과 같은 칸에")
    _check(all(wb.is_rank_filled("비즈-a1", "상품-a1", kw, "09.02") for kw in wb.product_keywords("비즈-a1", "상품-a1")),
           "채운 칸으로 인식(재측정 안 함)")


def scenario_metrics_not_summed():
    print("[시나리오 21] 판매량·방문자·노출량 = 조회값 그대로(블록에 VID 가 여러 개여도 합치지 않음·D-031)")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set())
    d = Path(tempfile.mkdtemp())
    from coupang_analytics.workbook import OutputWorkbook
    p = Product(name="상품-M", options=[Option(label="", vendor_item_ids=["m1", "m2"], product_ids=[])],
                kind=config.KIND_CONTRACT)
    il = InputList(accounts=[Account("a1", "대표-a1", "비즈-a1", [p])], errors=[])
    _run1(il, d, date_from="2026-09-01", date_to="2026-09-01")
    wb = OutputWorkbook.load(P._master_path(d))
    ws = wb.wb["비즈-a1"]
    col = wb._date_col["비즈-a1"][wb.latest_date("비즈-a1")]
    val = {m: ws.cell(wb._metric_row[("비즈-a1", "상품-M", m)], col).value
           for m in (config.M_SALES, config.M_VISITORS, config.M_VIEWS)}
    _check(val == {config.M_SALES: 7, config.M_VISITORS: 50, config.M_VIEWS: 100},
           f"VID 2개(각 판매7·방문50·노출100)인데 합계 아닌 조회값 그대로 {val}")


def scenario_keyword_stage_proxy():
    print("[시나리오 22] ② 쿠팡 자동완성 브라우저에 노출순위 프록시 적용·프록시 오류면 자동완성만 건너뜀(D-031)")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set())
    from coupang_analytics import proxy_pool
    d = Path(tempfile.mkdtemp())
    _run1(_account_one_vid("vidK"), d, date_from="2026-09-01", date_to="2026-09-01")
    orig = proxy_pool.public_search_proxy
    try:
        proxy_pool.public_search_proxy = lambda log=None: ("http://px:1", True)
        _STATE["browser_kw"] = []
        _run2(d)
        _check(any(k.get("proxy") == "http://px:1" for k in _STATE["browser_kw"]), f"프록시 전달 {_STATE['browser_kw']}")
        proxy_pool.public_search_proxy = lambda log=None: (None, False)
        _STATE["browser_kw"] = []
        logs: list = []
        _run2(d, on_log=logs.append)
        _check(not _STATE["browser_kw"] and any("자동완성" in x and "건너뜀" in x for x in logs),
               "프록시 오류 → 브라우저 안 열고 자동완성만 건너뜀(직접연결 안 함)")
    finally:
        proxy_pool.public_search_proxy = orig


def scenario_keyword_warmup_timeout_keeps_ranks():
    print("[시나리오 22b] ② 자동완성 창 쿠팡 첫 화면 시간 초과(프록시 IP 불량) → 자동완성만 건너뛰고 ③ 순위는 돎(T-21)")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set())
    from coupang_analytics import proxy_pool
    from playwright.sync_api import TimeoutError as PWTimeout
    d = Path(tempfile.mkdtemp())
    _run1(_account_one_vid("vidW"), d, date_from="2026-09-01", date_to="2026-09-01")
    orig_px, orig_wu = proxy_pool.public_search_proxy, P.warmup

    def _timeout(browser):
        raise PWTimeout("Page.goto: Timeout 30000ms exceeded.")
    try:
        proxy_pool.public_search_proxy = lambda log=None: ("http://px:1", True)
        P.warmup = _timeout
        logs: list = []
        try:
            _run2(d, on_log=logs.append)
            raised = None
        except Exception as exc:          # 옛 코드 = 여기서 실행 전체 중단(11-11 18:50 실측)
            raised = exc
        _check(raised is None, f"② 첫 화면 시간 초과가 ② 를 중단시키지 않음 (예외={raised!r})")
        _check(any("❌" in x and "자동완성" in x and "건너뜀" in x for x in logs),
               "시간 초과를 ❌ 줄로 남기고 자동완성만 건너뜀(직접연결 안 함)")
        from coupang_analytics.workbook import OutputWorkbook
        wb = OutputWorkbook.load(_run3(d, on_log=logs.append))
        biz = wb.account_sheets()[0]
        pname = wb.products_of(biz)[0]
        _check(bool(wb.product_keywords(biz, pname)), "자동완성 없이도 키워드 선정됨")
    finally:
        proxy_pool.public_search_proxy, P.warmup = orig_px, orig_wu


def scenario_e2e_warmup_timeout_then_catch_up():
    print("[시나리오 22c] 11-11 재현 종단(run_stages 실제 순서) — 어제 ② 첫 화면 시간 초과로 실행 중단('sales' 남음) → "
          "오늘 전체실행: ② 시간 초과에도 ③ 돎 + 재고 역기록 뒤 어제 칸 ③ 1회 · 단계 기록 'done' (T-21·D-220)")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set())
    import os
    from datetime import timedelta
    from coupang_analytics import pipeline_paths, proxy_pool
    from coupang_analytics.pipeline_stages import StagePlan, run_stages
    from coupang_analytics.workbook import OutputWorkbook
    from playwright.sync_api import TimeoutError as PWTimeout
    y, t = (date.today() - timedelta(days=1)).isoformat(), date.today().isoformat()   # 실행한 날(어제·오늘)
    yc = (date.today() - timedelta(days=2)).isoformat()   # 실행일의 칸 = 전날(판매일 D-368): 어제 실행 → yc · 오늘 → y
    yl, tl = pipeline_paths.column_label(yc), pipeline_paths.column_label(y)
    il, d, cwd = _account_one_vid("vidE"), Path(tempfile.mkdtemp()), os.getcwd()
    orig = (proxy_pool.public_search_proxy, P.warmup, P._warmup_or_skip)

    def _timeout(browser):
        raise PWTimeout("Page.goto: Timeout 30000ms exceeded.")

    def _day(col, logs):   # 운영 전체실행(app_qt·무인 --auto)과 같은 run_stages 호출 — 칸 = 그 실행의 판매일
        return run_stages(il, StagePlan(), ai_key="sim", naver=None, date_from=col, date_to=col, date_label=col,
                          get_password=lambda a: None, carry=True, rank_date_label=col, on_log=logs.append)

    def _marker():
        return json.loads(pipeline_paths._run_stage_path("output").read_text(encoding="utf-8"))
    try:
        os.chdir(d)                                   # run_stages 는 기본 'output' 폴더(운영과 같은 상대경로)
        Path("output").mkdir()
        proxy_pool.public_search_proxy = lambda log=None: ("http://px:1", True)
        P.warmup = _timeout                           # 이틀 다 같은 불량 프록시 IP(첫 화면 30초 초과)
        P._warmup_or_skip = lambda browser, log: (P.warmup(browser), True)[1]   # 어제 = 옛 코드(보호 없이 호출)
        try:
            _day(yc, [])
            raised = None
        except PWTimeout as exc:
            raised = exc
        _check(raised is not None and _marker()["stage"] == "sales", f"어제(옛 코드) = ② 에서 실행 중단·단계 기록 'sales' {_marker()}")
        p = pipeline_paths._run_stage_path("output")   # 기록은 '실행한 날' 날짜 → 어제 실행분으로 되돌림(하루 지남)
        p.write_text(json.dumps({**_marker(), "date": y, "days": {y: _marker()["stage"]}}, ensure_ascii=False),
                     encoding="utf-8")   # 날짜별 기록(days · D-248)도 어제 실행분
        P._warmup_or_skip = orig[2]                   # 오늘 = 배포본 코드(T-21·D-220)
        logs: list = []
        _day(y, logs)
        wb = OutputWorkbook.load(P._master_path(Path("output")))
        biz = wb.account_sheets()[0]
        pname = wb.products_of(biz)[0]
        kws = wb.product_keywords(biz, pname)
        _check(any("❌" in x and "자동완성" in x and "건너뜀" in x for x in logs), "오늘 ② 시간 초과 = ❌ 줄 + 자동완성만 건너뜀")
        _check(bool(kws) and all(wb.is_rank_filled(biz, pname, k, tl) for k in kws), f"오늘 칸({tl}) ③ 순위 채움 {kws}")
        _check(all(wb.is_rank_filled(biz, pname, k, yl) for k in kws), f"어제 칸({yl}) ③ 순위 채움(지난 실행 칸 채우기)")
        i3 = next(i for i, x in enumerate(logs) if "[단계] ③ 반자동 순위" in x)
        ic = next((i for i, x in enumerate(logs) if f"③ 지난 실행({yl})" in x), -1)
        _check(ic > i3, f"어제 칸 ③ = 오늘 ③·재고 역기록 뒤 1회 (오늘 ③ 줄 {i3} · 어제 칸 줄 {ic})")
        _check(sum(f"③ 지난 실행({yl})" in x for x in logs) == 1, "어제 칸 채우기는 1회만")
        _check(_marker()["stage"] == "done" and _marker()["date"] == t, f"오늘 단계 기록 = 'done' {_marker()}")
        judge = next(x for x in logs if x.startswith("판정: "))
        _check(judge != "판정: 오류 발생 --> 중단", f"오늘 실행은 중단 없이 끝남 {judge}")
    finally:
        os.chdir(cwd)
        proxy_pool.public_search_proxy, P.warmup, P._warmup_or_skip = orig

def scenario_manual_keywords_saved():
    print("[시나리오 23] 키워드 추천 탭 [저장] = 결과파일 그 상품 블록에 추가(기존 유지·상한)·결과 구글시트 반영(F2)")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set())
    import json as _json
    from coupang_analytics import manual_keywords as MK
    from coupang_analytics.workbook import OutputWorkbook
    d = Path(tempfile.mkdtemp())
    _ops(_account_one_vid("vidK"), d, date_from="2026-09-01", date_to="2026-09-01")   # 키워드 kw1·kw2 생성
    (d / "_매칭고정.json").write_text(_json.dumps({"a1": {"상품-a1": {"vids": ["vidK"]}}}, ensure_ascii=False),
                                     encoding="utf-8")                                   # ①이 남기는 대장줄→VID 고정
    pushed: list = []
    orig = MK.push_gsheet
    MK.push_gsheet = lambda wb, url, log, **k: pushed.append(url)
    try:
        added = MK.apply_manual_keywords("a1", "비즈-a1", "상품-a1", ["수동1", "kw1", "수동2"], out_dir=str(d),
                                         gsheet_output_url="https://x/result", on_log=lambda m: None)
        wb = OutputWorkbook.load(P._master_path(d))
        _check(added == ["수동1", "수동2"], f"이미 있는 kw1 제외하고 추가 {added}")
        _check(wb.product_keywords("비즈-a1", "상품-a1") == ["kw1", "kw2", "수동1", "수동2"],
               f"기존 키워드 유지 + 추가 {wb.product_keywords('비즈-a1', '상품-a1')}")
        _check(pushed == ["https://x/result"], "결과 구글시트 반영(다음 ① 역머지에서 지워지지 않게)")
        try:
            MK.apply_manual_keywords("a1", "비즈-a1", "매칭 안 된 상품", ["x"], out_dir=str(d), on_log=lambda m: None)
            _check(False, "매칭 기록 없는 상품인데 저장됨")
        except MK.ManualKeywordError as exc:
            _check("①" in str(exc), f"매칭 안 된 상품 = 이유 안내·저장 안 함 ({exc})")
    finally:
        MK.push_gsheet = orig


def scenario_uncollected_still_ranked():
    print("[시나리오 25] 로그인 실패(미수집) 계정도 그날 날짜 칸 생성 → ③ 순위는 측정·판매는 공란(D-084, 실측 10-17·18 반달컴퍼니·와이에이치)")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set())
    from coupang_analytics.workbook import OutputWorkbook
    d = Path(tempfile.mkdtemp())
    master = P._master_path(d)
    accts = _accounts(["a1", "b1"])
    _ops(accts, d, date_from="2026-09-01", date_to="2026-09-01", resume=False)
    _STATE.update(block_login={"b1"})                     # 다음 날 b1 만 로그인 차단(비번 오류 등) → 미수집
    try:
        _ops(accts, d, date_from="2026-09-02", date_to="2026-09-02", carry_forward=True)
    finally:
        _STATE.update(block_login=set())
    wb = OutputWorkbook.load(master)
    _check("09.02" in wb._date_col.get("비즈-b1", {}), f"미수집 계정에도 그날 칸 {sorted(wb._date_col.get('비즈-b1', {}))}")
    _check(wb.is_rank_filled("비즈-b1", "상품-b1", "kw1", "09.02"), "미수집 계정 순위는 그날 칸에 측정됨(로그인 불필요)")
    srow = wb._metric_row.get(("비즈-b1", "상품-b1", config.M_SALES))
    col = wb._date_col.get("비즈-b1", {}).get("09.02")
    _check(bool(srow and col) and wb.wb["비즈-b1"].cell(srow, col).value in (None, ""), "미수집 계정 그날 판매는 공란(0 아님)")


def scenario_promo_start_keeps_daily():
    print("[시나리오 26] 관리대장 체험단 시트 → 체험단 시작일 연결 · 다음 날도 매일 수집 유지(3일 주기 안 켜짐, D-086)")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set())
    from coupang_analytics.promo_sheet import PromoRow
    from coupang_analytics.workbook import OutputWorkbook
    d = Path(tempfile.mkdtemp())
    master = P._master_path(d)
    accts = _accounts(["a1", "b1"])
    _ops(accts, d, date_from="2026-09-01", date_to="2026-09-01", resume=False)
    accts.promo = [PromoRow("2026-09-01", "vid-a1", "", "비즈-a1", "상품-a1")]
    _ops(accts, d, date_from="2026-09-02", date_to="2026-09-02", carry_forward=True)
    wb = OutputWorkbook.load(master)
    _check(wb.promo_start_of("비즈-a1", "상품-a1") == "2026-09-01", "체험단 시작일이 링크 VID 블록에 연결")
    _check(not wb.has_marketing(), "체험단 자동 시작일이 수집 주기 게이팅을 켜지 않음")
    _ops(accts, d, date_from="2026-09-03", date_to="2026-09-03", carry_forward=True)
    wb = OutputWorkbook.load(master)
    for biz, prod in (("비즈-a1", "상품-a1"), ("비즈-b1", "상품-b1")):
        row = wb._metric_row.get((biz, prod, config.M_SALES))
        col = wb._date_col.get(biz, {}).get("09.03")
        _check(bool(row and col) and wb.wb[biz].cell(row, col).value == 7, f"{biz} 다음 날(09.03)도 판매 수집(3일 주기로 안 빠짐)")


def scenario_promo_end_keeps_daily():
    print("[시나리오 26b] 계정목록 '체험단 종료일'만 입력해도 매일 수집·순위 유지(3일 주기 안 켜짐, D-108)")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set())
    from coupang_analytics.workbook import OutputWorkbook
    d = Path(tempfile.mkdtemp())
    master = P._master_path(d)
    accts = _accounts(["a1", "b1"])
    _ops(accts, d, date_from="2026-09-01", date_to="2026-09-01", resume=False)
    for a in accts.accounts:                      # 직원이 계정목록 b1 상품에 체험단 종료일만 입력(read_marketing → apply_marketing)
        if a.account_id == "b1":
            a.products[0].mkt_end = "2026-09-30"
    for day in ("02", "03"):
        _ops(accts, d, date_from=f"2026-09-{day}", date_to=f"2026-09-{day}", carry_forward=True)
    wb = OutputWorkbook.load(master)
    _check(wb.marketing_of("비즈-b1", "상품-b1")[1] == "2026-09-30", "체험단 종료일은 기록됨(체험단중·종료 표시용)")
    _check(not wb.has_marketing(), "종료일만으로는 수집 주기 게이팅을 켜지 않음")
    for biz, prod in (("비즈-a1", "상품-a1"), ("비즈-b1", "상품-b1")):
        row = wb._metric_row.get((biz, prod, config.M_SALES))
        col = wb._date_col.get(biz, {}).get("09.03")
        _check(bool(row and col) and wb.wb[biz].cell(row, col).value == 7, f"{biz} 09.03 도 판매 수집(3일 주기로 안 빠짐)")
        _check(wb.is_rank_filled(biz, prod, "kw1", "09.03"), f"{biz} 09.03 도 순위 측정")


def scenario_ledger_mkt_cleared():
    print("[시나리오 26c] 대장에서 마케팅 날짜를 지우면 마스터에서도 지움 · 마케팅 열 없는 입력(원장)은 기존 값 유지(D-391 ③)")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set())
    from coupang_analytics.workbook import OutputWorkbook
    d = Path(tempfile.mkdtemp())
    master = P._master_path(d)
    accts = _accounts(["a1", "b1"])
    for a in accts.accounts:                      # 첫날: 대장(마케팅 열 있음)에 두 상품 모두 마케팅 날짜
        p = a.products[0]
        p.mkt_from_ledger = True
        p.mkt_start, p.mkt_end, p.mkt_mon = "2026-09-01", "2026-09-20", "2026-09-30"
    _ops(accts, d, date_from="2026-09-01", date_to="2026-09-01", resume=False)
    wb = OutputWorkbook.load(master)
    _check(wb.marketing_of("비즈-a1", "상품-a1") == ("2026-09-01", "2026-09-20", "2026-09-30"), "첫날 대장 마케팅 기록")
    accts.accounts[0].products[0].mkt_end = "2026-09-25"   # 둘째 날: 대장에서 종료일 바꿈 → 마스터도 바뀜(계정목록 옛 칸이 덮지 않음)
    _ops(accts, d, date_from="2026-09-02", date_to="2026-09-02", carry_forward=True)
    wb = OutputWorkbook.load(master)
    _check(wb.marketing_of("비즈-a1", "상품-a1")[1] == "2026-09-25",
           f"대장에서 바꾼 종료일 = 마스터 반영 {wb.marketing_of('비즈-a1', '상품-a1')}")
    for a in accts.accounts:                      # 셋째 날: a1 = 대장에서 지움 · b1 = 마케팅 열 없는 입력(원장 경로)
        p = a.products[0]
        p.mkt_start = p.mkt_end = p.mkt_mon = ""
        p.mkt_from_ledger = a.account_id == "a1"
    _ops(accts, d, date_from="2026-09-03", date_to="2026-09-03", carry_forward=True)
    wb = OutputWorkbook.load(master)
    _check(wb.marketing_of("비즈-a1", "상품-a1") == ("", "", ""),
           f"대장에서 지운 마케팅 = 마스터에서도 지움 {wb.marketing_of('비즈-a1', '상품-a1')}")
    _check(wb.marketing_of("비즈-b1", "상품-b1") == ("2026-09-01", "2026-09-20", "2026-09-30"),
           f"마케팅 열 없는 입력 = 기존 값 유지 {wb.marketing_of('비즈-b1', '상품-b1')}")


def scenario_pwfail_still_ranked():
    print("[시나리오 26] 비밀번호 오류 계정도 그날 날짜 칸 생성 → ③ 순위 측정·판매 공란(D-089, 실측 10-20 유라이프·반달컴퍼니 칸 없음)")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set(), pw_fail=set())
    from coupang_analytics.workbook import OutputWorkbook
    d = Path(tempfile.mkdtemp())
    master = P._master_path(d)
    accts = _accounts(["a1", "b1"])
    _ops(accts, d, date_from="2026-09-01", date_to="2026-09-01", resume=False)
    _STATE.update(pw_fail={"b1"})                         # 다음 날 b1 비밀번호 오류 → '처리됨'(재시도 금지)이지만 미수집
    try:
        _ops(accts, d, date_from="2026-09-02", date_to="2026-09-02", carry_forward=True)
    finally:
        _STATE.update(pw_fail=set())
    wb = OutputWorkbook.load(master)
    _check(P.LAST_SALES.get("pw") == ["비즈-b1"] and P.LAST_SALES.get("ok") == 1,
           f"[실행 결과 종합] ① 재료 — 비밀번호 오류 계정 {P.LAST_SALES.get('pw')}·수집 성공 1(D-168)")
    _check("09.02" in wb._date_col.get("비즈-b1", {}), f"비번 오류 계정에도 그날 칸 {sorted(wb._date_col.get('비즈-b1', {}))}")
    _check(wb.is_rank_filled("비즈-b1", "상품-b1", "kw1", "09.02"), "비번 오류 계정 순위는 그날 칸에 측정됨(로그인 불필요)")
    srow = wb._metric_row.get(("비즈-b1", "상품-b1", config.M_SALES))
    col = wb._date_col.get("비즈-b1", {}).get("09.02")
    _check(bool(srow and col) and wb.wb["비즈-b1"].cell(srow, col).value in (None, ""), "비번 오류 계정 그날 판매는 공란(0 아님)")


def scenario_stale_account_id_pruned():
    print("[시나리오 27] 대장 계정아이디 칸 오입력(비밀번호 등) 하루 → 대장 고치면 결과 계정ID·시트 제목·통합판매현황에서 사라짐(D-093, 실측 10-20 유라이프)")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set(), pw_fail=set())
    from coupang_analytics.workbook import OutputWorkbook
    d = Path(tempfile.mkdtemp())
    master = P._master_path(d)
    good = _accounts(["a1", "b1"])
    good.ledger_account_ids = {"a1", "b1"}
    _ops(good, d, date_from="2026-09-01", date_to="2026-09-01", resume=False)
    bad = _accounts(["a1", "b1"])
    bad.accounts[1].account_id = "PWX!secret"                # 같은 사업자(비즈-b1)·계정아이디 칸에 다른 값
    bad.ledger_account_ids = {"a1", "PWX!secret"}
    _STATE.update(pw_fail={"PWX!secret"})                     # 그 값으로 로그인 → 거부
    try:
        _ops(bad, d, date_from="2026-09-02", date_to="2026-09-02", carry_forward=True)
    finally:
        _STATE.update(pw_fail=set())
    wb = OutputWorkbook.load(master)
    _check("PWX!secret" in wb.account_ids_of("비즈-b1"), f"(재현) 오입력 값이 계정ID로 남음 {len(wb.account_ids_of('비즈-b1'))}개")
    _ops(good, d, date_from="2026-09-03", date_to="2026-09-03", carry_forward=True)   # 대장 고침
    wb = OutputWorkbook.load(master)
    _check(wb.account_ids_of("비즈-b1") == ["b1"], f"대장에 없는 계정ID 제거 — 남은 개수 {len(wb.account_ids_of('비즈-b1'))}")
    texts = [str(c.value) for ws in wb.wb.worksheets for row in ws.iter_rows() for c in row if c.value is not None]
    _check(not any("PWX!secret" in t for t in texts), "결과 파일 어디에도 오입력 값 없음(시트 제목·통합판매현황·숨김 시트)")
    _check(wb.is_rank_filled("비즈-b1", "상품-b1", "kw1", "09.01") and "상품-b1" in wb.products_of("비즈-b1"),
           "그 사업자 이력·상품 보존")


def scenario_business_rename_keeps_history():
    print("[시나리오 24] 대장 사업자명 변경(계정ID 동일) = 같은 시트로 이력·키워드 유지(D-080, 실측 10-16 최문석→셀와니)")
    _STATE.update(discover_calls=0, crash_at=None, error_at=None, need_login=set(), block_login=set())
    from coupang_analytics.workbook import OutputWorkbook
    d = Path(tempfile.mkdtemp())
    master = P._master_path(d)
    _ops(_accounts(["a1"]), d, date_from="2026-09-01", date_to="2026-09-01", resume=False)
    renamed = _accounts(["a1"])
    renamed.accounts[0].business_name = "새상호"              # 담당자가 대장 사업자명만 바꿈
    logs: list[str] = []
    _ops(renamed, d, date_from="2026-09-02", date_to="2026-09-02", carry_forward=True, on_log=logs.append)
    _check(_sheets(master) == {"새상호"}, f"옛 이름 시트 없이 새 이름 시트 하나 ({_sheets(master)})")
    wb = OutputWorkbook.load(master)
    _check({"09.01", "09.02"} <= set(wb._date_col.get("새상호", {})), f"이틀치 이력 유지 {sorted(wb._date_col.get('새상호', {}))}")
    _check(_keywords_in(master) == {"kw1", "kw2"} and "(동결)" in "\n".join(logs), "키워드 동결 유지(AI 재선정 없음)")
    row = wb._kw_row.get(("새상호", "상품-a1", "kw1"))
    col = wb._date_col.get("새상호", {}).get("09.01")
    _check(bool(row and col) and wb.wb["새상호"].cell(row, col).value == "3위", "첫날 순위 이력이 새 이름 시트에 남음")
