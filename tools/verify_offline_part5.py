"""오프라인 실증 — t1_coupang_check_compute ~ t1_kw_competition_query (14개).

verify_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_offline_common import _ok, _rule_scope  # noqa: E402

import json
import sys
import tempfile
from pathlib import Path

from coupang_analytics import config  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402


def t1_coupang_check_compute():
    print("[28] 2-2 쿠팡확인 값 산출(compute_coupang_checks·§4-1) — 확인됨/미등록/판매중(불일치)/판매중지·bool폴백·값 계약 정합")
    from coupang_analytics.pipeline import compute_coupang_checks
    from coupang_analytics.input_list import Account, Product, Option
    from coupang_analytics.registry_model import COUPANG_CHECK_VALUES
    D = "2026-09-29"
    acc = Account("a1", "대표", "비즈", [
        Product("A", [Option("", ["v1"])]),                        # 판매중 → 확인됨
        Product("B", [Option("", ["v2"])], discontinued=True),     # 대장 관리중단 + 쿠팡 판매중 → 판매중(불일치)
        Product("C", [Option("", ["v3"])]),                        # productStatus 판매중지 → 판매중지
        Product("D", [Option("", ["v4"])]),                        # RFM isSaleSuspended bool True 폴백 → 판매중지
    ])
    acc.ledger_products = {"A", "B", "C", "D", "E"}                 # E=대장엔 있는데 미매칭 → 미등록
    inv = {"v1": "판매중", "v2": "판매중", "v3": "판매중지", "v4": True}
    r = compute_coupang_checks(acc, inv, D)
    exp = {("a1", "A"): ("확인됨", D), ("a1", "B"): ("판매중(불일치)", D),
           ("a1", "C"): ("판매중지", D), ("a1", "D"): ("판매중지", D), ("a1", "E"): ("미등록", D)}
    assert r == exp, f"쿠팡확인 산출 불일치: {r}"
    vals = {v[0] for v in r.values()}
    assert vals <= set(COUPANG_CHECK_VALUES), f"계약(COUPANG_CHECK_VALUES) 밖 값: {vals - set(COUPANG_CHECK_VALUES)}"
    print("    [통과] 5줄 산출(확인됨·판매중(불일치)·판매중지×2·미등록)·값 6종 계약 정합")
    # 실측(10/09 로그 '원장에 없음 18건'): 매칭되면 이름이 쿠팡명이 돼 원장(대장명 키)과 어긋났고, 그 대장 줄은
    # '미등록'으로 잘못 적혔다. 매칭 안 된(VID 없음) 줄은 '확인됨'으로 잘못 적혔다 → 키=대장명·VID 없음=미등록.
    acc2 = Account("a2", "대표", "비즈", [
        Product("전동눈썹정리기 HS0030", [Option("", ["v9"])], ledger_name="전동눈썹정리기 HS0300"),   # 대장명≠쿠팡명
        Product("접이식 정리함 JK0026", [Option("")], ledger_name="접이식 정리함 JK0026"),             # 미매칭(VID 없음)
    ])
    acc2.ledger_products = {"전동눈썹정리기 HS0300", "접이식 정리함 JK0026"}
    r2 = compute_coupang_checks(acc2, {"v9": "판매중"}, D)
    assert r2 == {("a2", "전동눈썹정리기 HS0300"): ("확인됨", D), ("a2", "접이식 정리함 JK0026"): ("미등록", D)},         f"대장명 키·VID 없음=미등록 실패: {r2}"
    print("    [통과] 키=대장명(쿠팡명과 달라도)·VID 없는 줄=미등록")


def t1_proxy_pool():
    print("[P] 노출순위 전용 프록시 — OFF 보존·fail-closed·rank 결정적·순위 스킵·SOCKS·인증 구분·로그 가림 (2026-10-01)")
    from coupang_analytics import config, proxy_pool
    from coupang_analytics.proxy_manager import (
        ProxyConfigurationError, ProxyManager, ProxyNode,
    )
    from coupang_analytics.browser import WingBrowser

    saved_en = config.PROXY_ENABLED
    saved_rank = config.PROXY_RANK_URL
    saved_file = config.PROXY_FILE
    saved_auth = config.PROXY_ALLOW_AUTH
    proxy_pool.reset_cache()
    try:
        # OFF 기본 = 무프록시(기존 동작 보존) · rank_proxy_or_skip=(None, True)
        config.PROXY_ENABLED = False
        config.PROXY_RANK_URL = ""
        proxy_pool.reset_cache()
        assert proxy_pool.load_manager() is None
        assert proxy_pool.rank_proxy(None) is None
        assert proxy_pool.rank_proxy_or_skip() == (None, True)

        # SOCKS 기본 포트 1080 + 자격증명 분리
        n = ProxyNode(raw_url="socks5://10.0.0.9")
        assert n.endpoint == "socks5://10.0.0.9:1080"

        # ON 상태에서 manager 없음은 직접연결로 우회하지 않고 실패(fail-closed)
        config.PROXY_ENABLED = True
        try:
            proxy_pool.rank_proxy(None)
            raise AssertionError("PROXY ON + manager 없음이 fail-open 됨")
        except ProxyConfigurationError:
            pass
        # ON + 유효 프록시 없음 → rank_proxy_or_skip 는 (None, False) 순위 스킵(직접연결 안 함)
        config.PROXY_FILE = "__definitely_missing_proxy_file__.txt"
        config.PROXY_RANK_URL = ""
        proxy_pool.reset_cache()
        assert proxy_pool.rank_proxy_or_skip() == (None, False)

        # ON + 풀 = rank 결정적 선택(활성만)
        m = ProxyManager()
        m.load_proxies([
            "http://10.0.0.1:8080",
            "http://10.0.0.2:8080",
            "http://10.0.0.3:8080",
        ])
        p1 = proxy_pool.rank_proxy(m)
        assert p1 and p1 == proxy_pool.rank_proxy(m)
        # 선택 노드 비활성화 → 다른 활성 노드
        chosen = next(p for p in m.proxies if p.raw_url == p1)
        chosen.is_active = False
        assert proxy_pool.rank_proxy(m) != p1
        chosen.is_active = True
        # PROXY_RANK_URL 명시 = 그 프록시 고정
        config.PROXY_RANK_URL = "socks5://1.1.1.1:1080"
        m.load_proxies(["socks5://1.1.1.1:1080"])
        assert proxy_pool.rank_proxy(m) == "socks5://1.1.1.1:1080"
        config.PROXY_RANK_URL = ""

        # WingBrowser: HTTP 인증은 명시 허용 시 자격증명 분리·로그 마스킹
        config.PROXY_ALLOW_AUTH = True
        wb = WingBrowser(profile_dir=".", proxy="http://pu:pw@9.9.9.9:3128")
        assert wb._proxy_server == "http://9.9.9.9:3128" and wb._proxy_user == "pu"
        assert "pw" not in wb._redacted_proxy() and "***" in wb._redacted_proxy()

        # socks5h 는 Chrome용 socks5로 변환, SOCKS user/pass는 명시 거부
        ws = WingBrowser(profile_dir=".", proxy="socks5h://9.9.9.8:1080")
        assert ws._proxy_server == "socks5://9.9.9.8:1080"
        try:
            WingBrowser(profile_dir=".", proxy="socks5://u:pw@9.9.9.8:1080")
            raise AssertionError("SOCKS5 user/pass가 허용됨")
        except ProxyConfigurationError:
            pass

        assert WingBrowser(profile_dir=".", proxy=None)._proxy_server is None
    finally:
        config.PROXY_ENABLED = saved_en
        config.PROXY_RANK_URL = saved_rank
        config.PROXY_FILE = saved_file
        config.PROXY_ALLOW_AUTH = saved_auth
        proxy_pool.reset_cache()

    _ok("노출순위 전용 · OFF 보존 · fail-closed · rank 결정적(활성만) · 순위 스킵 · SOCKS 처리 · 인증정보 로그 가림")


def t1_power_keep_awake():
    print("[PW] 절전 억제(power.keep_awake) — 호출이 bool 반환·예외 없음·off/on 토글 (야간 멈춤 차단, 2026-10-03)")
    from coupang_analytics import power
    on = power.keep_awake(True)
    off = power.keep_awake(False)   # 테스트 스레드 상태 복원(디스플레이 요구 해제)
    assert isinstance(on, bool) and isinstance(off, bool), "keep_awake 반환은 bool"
    import sys as _sys
    if _sys.platform == "win32":
        assert on is True, "Windows 에선 SetThreadExecutionState 성공해야(True)"
    print("  ✓ keep_awake 정상(윈도우=True·타OS=no-op False)·예외 없음")


def t1_exposed_name_wing_modify():
    print("[노출명] 판매분석에 없는 상품 = 윙 상품수정 화면 노출상품명(displayProductName)으로 현행화 — 판매 여부 무관")
    from types import SimpleNamespace as NS
    from coupang_analytics import collector as COL
    from coupang_analytics.input_list import Option, Product
    from coupang_analytics.pipeline_sales import _fill_exposed_names
    # 실측(2026-10-12 반달컴퍼니 로그인 진단): 상품수정 화면 /tenants/seller-web/vendor-inventory/modify?vendorInventoryId=
    # 16398213235 의 appData = sellerProductName '허리보호대 LN112'·displayProductName '디프 허리 교정 보호대 헬스 벨트'.
    # 판매분석(당일·30일)엔 판매 없는 상품이 안 나와 21개 블록이 '노출명 확인 실패'(웰빙곳간 16 등).
    html = ('<script>var appData = {"mode": "UPDATE", "sellerProductName": "허리보호대 LN112", '
            '"displayProductName": "디프 허리 교정 보호대 \\"헬스\\" 벨트", "productName": ""};</script>')
    calls: list = []

    class _Page:
        def evaluate(self, js, url):
            calls.append(url)
            return {"status": 200, "body": html} if "16398213235" in url else {"status": 500, "body": ""}
    tp = Product(name="허리보호대 LN112", options=[Option("1개 XXL", ["v992"]), Option("1개 L", ["v993"])])
    tp2 = Product(name="다른상품", options=[Option("", ["v777"])])
    orig = COL.fetch_sales_roster
    COL.fetch_sales_roster = lambda *a, **k: []
    logs: list = []
    try:
        _fill_exposed_names(NS(page=_Page()), NS(label="반달컴퍼니"), [tp, tp2], {}, "2026-10-12", logs.append,
                            vinv_by_vid={"v992": "16398213235", "v993": "16398213235", "v777": "999"})
    finally:
        COL.fetch_sales_roster = orig
    assert tp.exposed_name == '디프 허리 교정 보호대 "헬스" 벨트', f"상품수정 화면 노출상품명으로 못 채움: {tp.exposed_name!r}"
    assert len([u for u in calls if "16398213235" in u]) == 1, f"같은 등록상품은 GET 1회여야: {calls}"
    assert tp2.exposed_name == "" and any("노출명 확인 실패" in m and "다른상품" in m for m in logs),         "모든 출처 실패 상품은 ❌ 기록"
    _ok("판매 없는 상품 노출명 = 윙 상품수정 displayProductName(등록상품당 GET 1회)·실패 상품만 ❌")


def t1_exposed_name_noname_capture():
    print("[노출명] D-449 1단계 — 상품수정 화면 200 인데 노출상품명 못 읽음 = 응답 원본 1개를 원인 기록(output/_raw) · 비200 은 안 남김")
    import gzip as _gz
    from coupang_analytics import collector as COL
    from coupang_analytics.pipeline_sales import _dump_raw
    # 실측(output54 run_log_261204_001006): '상품수정 화면 노출상품명 조회 실패(status=200)' 13번 — 응답 모양 미확인(원본 없음)
    ok_html = '<script>var appData = {"displayProductName": "디프 허리 보호대"};</script>'
    new_html = ('<meta name="_csrf" content="CSRF-SECRET"><script>var appData = {"productNameV2": "바뀐 칸", '
                '"csrfToken": "TOKEN-SECRET"};</script>')

    class _Page:
        def evaluate(self, js, url):
            v = url.rsplit("=", 1)[-1]
            return {"a": {"status": 200, "body": ok_html}, "d": {"status": 500, "body": "err"}}.get(v, {"status": 200, "body": new_html})
    logs: list = []
    COL.reset_raw()
    got = COL.fetch_display_names(_Page(), ["a", "b", "c", "d"], logs.append)
    assert got == {"a": "디프 허리 보호대"}, got                                  # 읽는 법은 그대로(1단계)
    kept = COL.raw_dumps().get(COL.NONAME_API, [])
    assert len(kept) == 1, f"계정·회차당 1개여야: {len(kept)}"                     # b·c 둘 다 못 읽어도 첫 1개만
    rec = json.loads(kept[0])
    assert rec["vendorInventoryId"] == "b" and "modify?vendorInventoryId=b" in rec["주소"] and rec["시각"], rec
    assert '"productNameV2": "바뀐 칸"' in rec["응답"] and "SECRET" not in rec["응답"], rec["응답"]   # 원본 그대로 · 토큰 값만 가림
    assert sum("조회 실패(status=200)" in m for m in logs) == 2 and sum("원인 기록" in m for m in logs) == 1, logs
    d = Path(tempfile.mkdtemp())
    _dump_raw("acctN", lambda m: None, out_dir=str(d))
    f = d / "_raw" / f"acctN_{COL.NONAME_API}_p1.json.gz"
    assert json.loads(_gz.open(f, "rt", encoding="utf-8").read()) == rec, "output/_raw 에 같은 원본 저장"
    COL.reset_raw()                                                               # 다음 계정 = 다시 1개
    COL.fetch_display_names(_Page(), ["d"], logs.append)
    assert COL.NONAME_API not in COL.raw_dumps(), "비200(500) = 원본 안 남김"
    COL.reset_raw()
    _ok("노출명 못 읽은 200 응답 = 원본 1개(첫 실패·토큰 값 가림) → output/_raw/{계정}_modify_page_noname_p1.json.gz · 비200 안 남김")


def t1_no_vidless_blocks():
    print("[35] VID 없는 블록 금지(D-008) — 색상 괄호 오매칭 차단·미매칭 블록 미생성·VID 없는 잔재 정리")
    from coupang_analytics.input_list import Option, Product
    from coupang_analytics.pipeline_process import _purge_vidless_blocks, _skip_unmatched

    def disc(title, vids):
        return Product(name=title, title=title, kind=config.KIND_CONTRACT, options=[Option("", list(vids), [])])

    def vids_of(tp):
        return sorted(v for o in tp.options for v in o.vendor_item_ids)

    # ① 실측(woolins 2026-10-06): 대장 '크리스마스트리 R060 (골드)'의 색상 괄호 '골드'가 쿠팡 '크리스마스풍선세트 (골드)'를
    #    괄호 일치로 가져가 진짜 풍선세트 줄이 미매칭(VID 없는 블록)이 됐다 → 색상 괄호는 다른 상품을 끌어오면 안 된다.
    d_w = [disc("크리스마스 미니트리", ["v_tree_g", "v_tree_s"]), disc("크리스마스풍선세트 (골드)", ["v_bal_g", "v_bal_s"])]
    t, _ = _rule_scope([Product(name="크리스마스 풍선세트 (골드)"), Product(name="크리스마스트리 R060 (골드)")], d_w)
    assert vids_of(t[0]) == ["v_bal_g", "v_bal_s"], f"풍선세트 줄이 풍선세트에 매칭돼야 함: {vids_of(t[0])}"
    assert "v_bal_g" not in vids_of(t[1]), f"트리 줄이 색상 괄호로 풍선세트를 가져감(오매칭): {vids_of(t[1])}"
    t1b, _ = _rule_scope([Product(name="크리스마스트리 R060 (골드)")], d_w)
    assert "v_bal_g" not in vids_of(t1b[0]), "트리 줄 단독도 풍선세트에 붙으면 안 됨(괄호 '골드'만으로 매칭)"
    # 회귀: 괄호=실제 노출제목(정확일치·본문이 제목과 일치하는 포함)은 그대로 최우선 매칭
    t2, _ = _rule_scope([Product(name="목견인기(의료용 경추 거북목 교정기 견인기 넥 스트레쳐 넥메딕스)")],
                            [disc("의료용 경추 거북목 교정기 견인기 넥 스트레쳐 넥메딕스", ["v_neck"]), disc("무지외반증 교정기", ["v_toe"])])
    assert vids_of(t2[0]) == ["v_neck"], f"괄호 노출제목 정확일치 매칭이 깨짐: {vids_of(t2[0])}"
    t3, _ = _rule_scope([Product(name="LED 스탠드 HJ123(디프 듀얼 와이드 시력보호 LED 스탠드)")],
                            [disc("디프 듀얼 와이드 시력보호 LED 스탠드 블랙", ["v_led"]), disc("너프건 P90", ["v_gun"])])
    assert vids_of(t3[0]) == ["v_led"], f"괄호 노출제목 포함 매칭이 깨짐: {vids_of(t3[0])}"
    _ok("색상 괄호(골드)로 다른 상품 매칭 차단·풍선세트 정매칭·괄호=노출제목 매칭 유지")

    # ③ 미매칭(VID 없음) 상품은 블록을 만들지 않는다. 같은 이름의 VID 있는 기존 블록은 '이번 대장에 있음'으로 보존.
    BIZ = "VID테스트"
    wb = OutputWorkbook.empty()
    seen, unmatched = [], []
    assert _skip_unmatched(wb, BIZ, Product(name="접이식 정리함 JK0026", options=[Option("")]), seen, unmatched)
    assert "접이식 정리함 JK0026" not in wb.products_of(BIZ), "미매칭 상품 블록이 생김"
    assert unmatched == ["접이식 정리함 JK0026"] and seen == [], f"미매칭 기록/seen 오류: {unmatched} {seen}"
    wb.ensure_product_block(BIZ, "휘핑기 CT0064", config.KIND_CONTRACT, ["kw"], registered="휘핑기 CT0064")
    wb.set_product_vids(BIZ, "휘핑기 CT0064", ["v_whip"])
    assert _skip_unmatched(wb, BIZ, Product(name="휘핑기 CT0064", options=[Option("")]), seen, unmatched)
    assert seen == ["휘핑기 CT0064"], "VID 있는 기존 블록이 오늘 미매칭으로 판매중지/삭제 대상이 되면 안 됨"
    assert not _skip_unmatched(wb, BIZ, Product(name="무드등 CT0229", options=[Option("", ["v_mood"])]), seen, unmatched), \
        "VID 있는(매칭) 상품을 건너뜀"
    _ok("미매칭=블록 미생성·로그 기록·같은 이름 VID 블록 보존·매칭 상품은 정상 처리")

    # ③-2 대장 취소선·판매중지 상품이 쿠팡에서 안 찾아짐 = 당연 → '매칭 안 된 새 상품'(확인 필요)에 세지 않음(소유자 11-24)
    #     실측 R249 11-24 회차: kc11345 '접이식 정리함 JK0026'(대장 취소선)이 확인 필요 3개 중 하나로 섞임
    from types import SimpleNamespace
    from coupang_analytics.pipeline_process import _record_unmatched
    from coupang_analytics import run_result as _rr
    _rr.LAST_SALES.pop("unmatched", None)
    acc = SimpleNamespace(products=[Product(name="접이식 정리함 JK0026", options=[Option("")], discontinued=True),
                                    Product(name="가습기 HJ093", options=[Option("")])])
    msgs: list[str] = []
    _record_unmatched(BIZ, acc, ["접이식 정리함 JK0026", "가습기 HJ093"], msgs.append)
    assert _rr.LAST_SALES.get("unmatched") == {BIZ: ["가습기 HJ093"]}, \
        f"취소선 상품이 확인 필요에 섞임: {_rr.LAST_SALES.get('unmatched')}"
    assert any("확인 필요 아님" in m and "JK0026" in m for m in msgs) and \
        not any("⚠" in m and "JK0026" in m for m in msgs), f"취소선 상품 로그 오류: {msgs}"
    _rr.LAST_SALES.pop("unmatched", None)
    _record_unmatched(BIZ, SimpleNamespace(products=acc.products[:1]), ["접이식 정리함 JK0026"], msgs.append)
    assert "unmatched" not in _rr.LAST_SALES, "취소선 상품만 있으면 확인 필요 0 이어야"
    _ok("대장 취소선·판매중지 상품 미매칭 = 정보 줄만·확인 필요 아님 · 활성 상품 미매칭은 그대로 확인 필요")

    # ② VID 없는 잔재 블록 정리(실측: 웨이브텍 '문어발선풍기m10 (대체요망)' — 9/29 M10 VID 블록으로 매칭된 뒤에도 잔존)
    wb2 = OutputWorkbook.empty()
    for name, vids, acct in (("문어발선풍기 M10", ["v_m10"], "wavetech"), ("문어발선풍기m10 (대체요망)", [], "wavetech"),
                             ("다른계정 VID없음", [], "other_id")):
        wb2.ensure_product_block(BIZ, name, config.KIND_PERSONAL, ["kw"], registered=name)
        if vids:
            wb2.set_product_vids(BIZ, name, vids)
        wb2.set_product_account_id(BIZ, name, acct)
    assert _purge_vidless_blocks(wb2, BIZ, ["문어발선풍기 M10"], "wavetech", set(), lambda m: None) == [], \
        "상품조회 실패(live_vids 비어 있음)인데 정리함 — 복원 마스터 등 오삭제 위험"
    removed = _purge_vidless_blocks(wb2, BIZ, ["문어발선풍기 M10"], "wavetech", {"v_m10"}, lambda m: None)
    assert removed == ["문어발선풍기m10 (대체요망)"], f"VID 없는 잔재 정리 실패: {removed}"
    assert "문어발선풍기 M10" in wb2.products_of(BIZ), "VID 있는 블록이 지워짐"
    assert "다른계정 VID없음" in wb2.products_of(BIZ), "다른 계정ID 소속 블록을 지움(다계정 스코핑 위반)"
    _ok("VID 없는 잔재 정리·VID 블록 보존·상품조회 실패 시 미정리·다른 계정ID 미접촉")


def t1_vidless_uncollected():
    print("[B1] 미수집(로그인 실패) 계정도 VID 없는 잔재 정리 — 대장에 없는 블록만·메타 없는 복원 블록 보존")
    from coupang_analytics.input_list import Account, InputList, Product
    from coupang_analytics.pipeline import _reconcile_ledger_accounts
    # 실측(운용 PC 마스터 10-11 23:38): 하성진(lslfgh·매번 로그인 실패) 시트에 다른 계정(벅스) 상품명 블록 3개가
    # VID 없이 남음(보냉백 BG001·YG0209(판매부진)·변신큐브 A003). 정리는 수집 성공 계정(_finish_account)만이라 계속 잔존.
    BIZ = "하성진"
    wb = OutputWorkbook.empty()
    for name, vids, acct in (("토탈사이언스", [], ""), ("보냉백 BG001", [], ""), ("보냉백 YG0209(판매부진)", [], ""),
                             ("변신큐브 A003", [], ""), ("토탈사이언스 노출명 긴 제목", ["v_ts"], "lslfgh"),
                             ("복원 블록(메타 없음)", [], ""), ("다른계정 잔재", [], "other_id")):
        wb.ensure_product_block(BIZ, name, config.KIND_PERSONAL, ["kw"], registered=name)
        if vids:
            wb.set_product_vids(BIZ, name, vids)
        if acct:
            wb.set_product_account_id(BIZ, name, acct)
    wb.set_account_id(BIZ, "lslfgh")
    mws = wb.wb["_상품ID"]                                  # 구글시트 복원 마스터 흉내: 숨김 메타 행이 없는 블록
    for r in range(mws.max_row, 1, -1):
        if mws.cell(r, 2).value == "복원 블록(메타 없음)":
            mws.delete_rows(r)
    wb._reindex()
    acc = Account("lslfgh", BIZ, BIZ, products=[Product(name="토탈사이언스")], ledger_products={"토탈사이언스"})
    il = InputList(accounts=[acc], errors=[], ledger_account_ids={"lslfgh"})
    logs: list[str] = []
    _reconcile_ledger_accounts(wb, il, [acc], logs.append)
    left = wb.products_of(BIZ)
    for gone in ("보냉백 BG001", "보냉백 YG0209(판매부진)", "변신큐브 A003"):
        assert gone not in left, f"미수집 계정의 VID 없는·대장에 없는 잔재가 남음: {gone} (남은 블록 {left})"
    for keep in ("토탈사이언스", "토탈사이언스 노출명 긴 제목", "복원 블록(메타 없음)", "다른계정 잔재"):
        assert keep in left, f"지우면 안 되는 블록이 지워짐: {keep}"
    _ok("미수집 계정 잔재 3개 삭제·대장 상품·VID 블록·메타 없는 복원 블록·다른 계정ID 보존")


def t1_gsheet_fail_stops():
    print("[D-134] 구글 관리대장을 못 읽으면 오류·실행 중단 — PC 엑셀로 대신 돌리지 않음")
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ui"))
    import registry_ui
    calls: list[str] = []
    logs: list[str] = []

    def fail(*_a):
        calls.append("구글")
        raise OSError("Unable to find the server")

    def from_file(_p):
        calls.append("엑셀")
        return True

    with tempfile.TemporaryDirectory() as d:
        old = Path(d) / "옛대장.xlsx"
        old.write_bytes(b"x")
        for src, url in (("gsheet", "u"), ("gsheet", ""), (registry_ui.SOURCE_REGISTRY, "u")):
            calls.clear()
            got = registry_ui.auto_load_input(src, url, "r", str(old), from_registry=fail, from_ledger=fail,
                                              from_file=from_file, log=logs.append)
            assert got is False and "엑셀" not in calls, f"구글 실패인데 PC 엑셀로 돌림: {src}/{url!r} {calls}"
        assert any("❌" in m and "중단" in m for m in logs), logs
        calls.clear()
        assert registry_ui.auto_load_input("file", "u", "r", str(old), from_registry=fail, from_ledger=fail,
                                           from_file=from_file, log=logs.append) is True
        assert calls == ["엑셀"], calls                      # 사람이 PC 엑셀을 고른 경우만 엑셀
        got: list = []
        assert registry_ui.auto_load_input("gsheet", "u", "r", "", from_registry=fail,
                                           from_ledger=lambda u, p: got.append(p) or True,
                                           from_file=from_file, log=logs.append) is True
        assert got == [True], got                            # 관리대장 소스 = 설정 저장
    _ok("구글 소스 실패(서버 못 찾음·링크 없음·원장+관리대장 실패) = ❌ 로그·실행 안 함 · PC 엑셀 소스만 엑셀")


def t1_roster_follows_ledger():
    print("[D-135] 계정목록 계정 = 관리대장 — 시트 없이 남은 줄 삭제·미수집 대장 계정 유지·계정 수 일치")
    from coupang_analytics import workbook_sales as WS
    from coupang_analytics.input_list import Account, InputList, Product
    from coupang_analytics.pipeline import _reconcile_ledger_accounts
    # 실측(11-01 옛 PC 엑셀 폴백): 온라이프·플랜잇·하성진이 시트 없이 로스터에 남음 — 삭제 고리는 사업자 시트만 봐서 계속 잔존
    wb = OutputWorkbook.empty()
    wb.ensure_product_block("가게A", "상품A", config.KIND_PERSONAL, ["kw"], registered="상품A")
    wb.set_account_id("가게A", "a1")
    for biz, aid in (("온라이프", "hide4u"), ("장성원", "hide4u"), ("플랜잇", "plan_it"), ("새계정", "new1")):
        wb.set_account_id(biz, aid)
    assert WS.managed_counts(wb)[0] == 4, WS.managed_counts(wb)   # 옛 동작 = 대장에 없는 2개 포함
    a1 = Account("a1", "대표", "가게A", products=[Product(name="상품A")], ledger_products={"상품A"})
    new = Account("new1", "대표", "새계정", products=[Product(name="새상품")], ledger_products={"새상품"})
    il = InputList(accounts=[a1, new], errors=[], ledger_account_ids={"a1", "new1"})
    logs: list[str] = []
    removed, _renamed = _reconcile_ledger_accounts(wb, il, [new], logs.append)
    assert sorted(removed) == [("온라이프", "hide4u"), ("장성원", "hide4u"), ("플랜잇", "plan_it")], removed
    assert [b for b, *_ in wb.product_roster()] == ["가게A", "새계정"], wb.product_roster()   # 미수집 대장 계정 = 유지
    assert WS.managed_counts(wb)[0] == 2, WS.managed_counts(wb)
    _ok("대장에 없는 시트 없는 줄 3개 삭제 · 대장에 있는 미수집 계정 유지 · 계정 수 = 대장 2")


def t1_file_input_keeps_accounts():
    print("[D-134] PC 엑셀 입력 = 계정 삭제·판매중지 표기 안 함(옛 파일에 없다고 지우지 않음)")
    from coupang_analytics.input_list import Account, InputList, Product
    from coupang_analytics.pipeline import _reconcile_ledger_accounts
    wb = OutputWorkbook.empty()
    for biz, aid in (("가게A", "a1"), ("옛파일에없음", "b1")):
        wb.ensure_product_block(biz, f"상품{aid}", config.KIND_PERSONAL, ["kw"], registered=f"상품{aid}")
        wb.set_account_id(biz, aid)
    wb.set_account_id("시트없음", "c1")
    a1 = Account("a1", "대표", "가게A", products=[Product(name="상품a1")], ledger_products={"상품a1"})
    il = InputList(accounts=[a1], errors=[], ledger_account_ids={"a1"}, from_file=True)
    logs: list[str] = []
    removed, _renamed = _reconcile_ledger_accounts(wb, il, [], logs.append)
    assert removed == [] and "옛파일에없음" in wb.account_sheets(), (removed, wb.account_sheets())
    assert not wb.is_discontinued("옛파일에없음", "상품b1")
    assert "시트없음" in [b for b, *_ in wb.product_roster()]
    assert any("PC 엑셀" in m for m in logs), logs
    _ok("PC 엑셀 입력 = 삭제 0·판매중지 표기 0·로그 표시")


def t1_twin_vid_purge():
    print("[B3] 추적 VID 와 같은 리스팅·같은 옵션의 다른 배송방식 VID 블록(추적 안 됨) = 정리 → 노출명 현행화")
    from coupang_analytics.input_list import Account, Option, Product
    from coupang_analytics.pipeline_process import _purge_twin_blocks
    # 실측((DW)커머스 10-11 원문): 'PHARMIZEN…기능성 영양제' 블록 = VID 96075356361(NORMAL)·10.03 이후 공란,
    # 추적은 같은 리스팅(16389437656)·같은 옵션('1개 60정')의 RFM 96075356358 → 옛 블록이 노출명을 차지해 이름 충돌·③ 4회 낭비.
    BIZ = "(DW)커머스"
    wb = OutputWorkbook.empty()
    for name, vid, acct in (("파미젠 60정", "v358", "dal"), ("PHARMIZEN 기능성 영양제", "v361", "dal"),
                            ("다른 옵션 블록", "v900", "dal"), ("다른계정 twin", "v362", "other")):
        wb.ensure_product_block(BIZ, name, config.KIND_CONTRACT, ["kw"], registered=name)
        wb.set_product_vids(BIZ, name, [vid])
        wb.set_product_account_id(BIZ, name, acct)
    acc = Account("dal", "서달원", BIZ, products=[Product(name="파미젠 60정", options=[Option("", ["v358"], [])])])
    live = {"v358": ("16389437656", "1개 60정"), "v361": ("16389437656", "1개 60정"),
            "v362": ("16389437656", "1개 60정"), "v900": ("16389437656", "2개 120정")}
    assert _purge_twin_blocks(wb, BIZ, acc, {"v358", "v361"}, lambda m: None) == [], "옛 형식(VID 집합)이면 정리 안 함"
    removed = _purge_twin_blocks(wb, BIZ, acc, live, lambda m: None)
    assert removed == ["PHARMIZEN 기능성 영양제"], f"같은 옵션 다른 배송방식 VID 블록 정리 실패: {removed}"
    left = wb.products_of(BIZ)
    for keep in ("파미젠 60정", "다른 옵션 블록", "다른계정 twin"):
        assert keep in left, f"지우면 안 되는 블록이 지워짐: {keep}"
    _ok("추적 VID 의 다른 배송방식 twin 블록 삭제·다른 옵션·다른 계정ID·옛 형식 입력 보존")


def t1_rep_swap_merge_keywords():
    print("[C1+] 대표 옵션이 바뀐 뒤 두 블록 모두 키워드가 있으면 옛 대표 키워드·이력을 새 대표로 합치고 옛 칸 삭제")
    from coupang_analytics.pipeline_process import _carry_rep_keywords
    # 실측(운용 마스터 10-11): 에벤에셀 CL01 옛 대표(베이지) 4키워드 8일·새 대표(베이비) 4키워드 2일(겹침 3) /
    # 고로켓 팜픽 옛 대표(60개) 10일·새 대표(30개) 2일 → 같은 상품 ③ 2번 검색·계정목록 2줄.
    BIZ, NEW, OLD = "에벤에셀", "가방 (베이비)", "가방 (베이지)"
    wb = OutputWorkbook.empty()
    for b, kws in ((OLD, ["기저귀가방", "피닉키기저귀가방"]), (NEW, ["기저귀가방", "백팩기저귀가방"])):
        wb.ensure_product_block(BIZ, b, config.KIND_CONTRACT, kws, registered="기저귀가방 CL01")
    for d in ("2026-10-01", "2026-10-10"):
        wb.ensure_date(BIZ, d)
    cols = wb._date_col[BIZ]
    d1, d2 = sorted(cols)[0], sorted(cols)[-1]       # 사이 날짜는 자동 갭필
    ws = wb.wb[BIZ]
    ws.cell(wb._kw_row[(BIZ, OLD, "기저귀가방")], cols[d1], "7위")
    ws.cell(wb._kw_row[(BIZ, OLD, "피닉키기저귀가방")], cols[d1], "3위")
    ws.cell(wb._kw_row[(BIZ, OLD, "기저귀가방")], cols[d2], "9위")      # 같은 날 새 대표도 측정 → 새 대표 값 유지
    ws.cell(wb._kw_row[(BIZ, NEW, "기저귀가방")], cols[d2], "8위")
    _carry_rep_keywords(wb, BIZ, [NEW, OLD], lambda m: None)
    assert wb.product_keywords(BIZ, NEW) == ["기저귀가방", "백팩기저귀가방", "피닉키기저귀가방"], \
        f"옛 대표 키워드가 새 대표로 합쳐지지 않음: {wb.product_keywords(BIZ, NEW)}"

    def val(kw, d):
        return wb.wb[BIZ].cell(wb._kw_row[(BIZ, NEW, kw)], wb._date_col[BIZ][d]).value
    assert (val("기저귀가방", d1), val("기저귀가방", d2), val("피닉키기저귀가방", d1)) == ("7위", "8위", "3위"), \
        "이력 합치기 오류(빈 칸만 옛 값·같은 날은 새 대표 값)"
    assert not wb.has_keyword_section(BIZ, OLD), "옛 대표 키워드 칸이 남음(③ 중복 검색·계정목록 중복 줄)"
    _ok("두 블록 모두 키워드 = 새 대표로 합침(없는 키워드 추가·빈 날짜만 채움)·옛 칸 삭제")


def t1_shared_exposed_option_label():
    print("[타프] 대장 여러 줄이 같은 노출명(한 상품의 다른 옵션)이면 다중옵션처럼 '노출명 (옵션)' — ①·③ 모두 유지")
    import tempfile as _tf
    from coupang_analytics.input_list import Account, Option, Product
    from coupang_analytics.pipeline_process import _process_account
    from coupang_analytics.product_naming import rename_to_exposed
    # 실측(휴라엘 10-11): 대장 '신형타프 R008 (블랙 Free)'·'(베이지 Free)' = 쿠팡 한 리스팅(16337885026)의 두 옵션 →
    # 블랙만 노출명 '캠핑 타프 … OUTDOOR', 베이지는 '이미 다른 상품 블록 이름'으로 등록명 유지(소유자: 다른 상품처럼 기본+옵션).
    BIZ, T = "휴라엘", "캠핑 타프 아웃도어 대형 중형 코팅 방수 그늘막 OUTDOOR"
    wb = OutputWorkbook.empty()
    for name, vid, reg in ((T, "v451", "신형타프 R008 (블랙 Free)"),
                           ("신형타프 R008 (베이지 Free)", "v448", "신형타프 R008 (베이지 Free)")):
        wb.ensure_product_block(BIZ, name, config.KIND_CONTRACT, ["타프"], registered=reg)
        wb.set_product_vids(BIZ, name, [vid])
    prods = [Product(name="신형타프 R008 (블랙 Free)", options=[Option("블랙 Free", ["v451"])], exposed_name=T,
                     kind=config.KIND_CONTRACT),
             Product(name="신형타프 R008 (베이지 Free)", options=[Option("베이지 Free", ["v448"])], exposed_name=T,
                     kind=config.KIND_CONTRACT)]
    acc = Account("sg0141n", "안재영", BIZ, products=prods)
    _process_account(acc, wb, {}, {}, "2026-10-12", lambda m: None, Path(_tf.mkdtemp()) / "t.xlsx")
    want = {f"{T} (블랙 Free)", f"{T} (베이지 Free)"}
    assert want <= set(wb.products_of(BIZ)), f"① 이름이 '노출명 (옵션)'이 아님: {wb.products_of(BIZ)}"
    assert wb.product_vids(BIZ, f"{T} (블랙 Free)") == ["v451"], "같은 VID 블록 이름 변경(이력 승계)이 아님"
    assert wb.product_keywords(BIZ, f"{T} (베이지 Free)") == ["타프"], "베이지 블록 키워드(이력) 유실"
    assert rename_to_exposed(wb, BIZ, f"{T} (블랙 Free)", f"{T}, 블랙 Free", lambda m: None) == f"{T} (블랙 Free)", \
        "③ 검색 노출명 현행화가 옵션 라벨을 떼어 ①과 이름이 번갈아 바뀜"
    _ok("같은 노출명을 나눈 대장 줄 = '노출명 (옵션)'·이력 승계·③ 현행화도 라벨 유지")


def t1_kw_competition_query() -> None:
    print("[F1] 키워드 추천 탭 쿠팡 1페이지 경쟁 조회 — 검색창에 **검색어 그대로** 입력(URL 문자열 아님)")
    from types import SimpleNamespace
    from coupang_analytics import kw_metrics as KM
    from coupang_analytics.rank import SearchItem
    seen: list = []
    orig = (KM._load_results, KM.extract_items)
    try:
        KM._load_results = lambda browser, kw, *a, **k: seen.append(kw) or True
        KM.extract_items = lambda page: [SearchItem(False, "p1", "v1", "a", True), SearchItem(True, "p2", "v2", "b"),
                                         SearchItem(False, "p3", "v3", "c")]
        comp = KM.page1_competition(SimpleNamespace(page=None), "캠핑 타프")
    finally:
        KM._load_results, KM.extract_items = orig
    assert seen == ["캠핑 타프"], f"검색어가 아닌 값으로 검색: {seen}"
    assert comp.found and comp.organic_count == 2 and comp.ad_count == 1 and comp.rocket_count == 1, comp
    _ok("검색어 그대로 조회·오가닉 2·광고 1·로켓 1")
