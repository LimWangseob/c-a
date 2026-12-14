"""로그인이 필요 없는 부분만 '실제로' 실행해 실증한다(가짜 아님).

- Tier1 (부작용 없음, 로컬): 입력 엑셀 파싱 · 제목 시드 추출 · 워크북 생성/저장/재로드 ·
  credstore DPAPI 암복호화 왕복 · 판매분석 리포트 파싱(합성 리포트로 실제 파서 실행).
- Tier2 (외부 네트워크, 로그인 아님): 저장된 네이버 검색광고 API 키가 있으면 실제 검색량 조회.

순위 조회/키워드 경쟁(실제 Chrome + 쿠팡 접속)은 별도(브라우저·외부 트래픽)라 여기 넣지 않는다.
실행: python tools/verify_offline.py
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

import openpyxl  # noqa: E402

from coupang_analytics import config  # noqa: E402
from coupang_analytics.collector import kind_of  # noqa: E402
from coupang_analytics.credstore import CredStore  # noqa: E402
from coupang_analytics.input_list import parse_input_list  # noqa: E402
from coupang_analytics.kw_recommend import select_keywords_light  # noqa: E402
from coupang_analytics.kw_volume import NaverAdApi, NaverCredentials  # noqa: E402
from coupang_analytics.report import parse_by_option  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402

_REAL_INPUT = Path(r"D:\토탈셀러\셀독\토탈셀러_셀독 관리 대장 (3).xlsx")


def _ok(msg: str) -> None:
    print(f"    [실증] {msg}")


def _skip(msg: str) -> None:
    print(f"    [건너뜀] {msg}")


def _rule_scope(ledger, discovered):
    """글자 규칙 매칭 경로(AI 장애 시 대체·D-009) = 운영 build_tracked(ledger, _assign(ledger, discovered))."""
    from coupang_analytics.product_match import _assign, build_tracked
    return build_tracked(ledger, _assign(ledger, discovered))


# ── Tier1 ─────────────────────────────────────────────────────
def t1_parse_input():
    print("[1] 입력 엑셀 파싱 (input_list.parse_input_list)")
    if not _REAL_INPUT.exists():
        _skip(f"입력 파일 없음: {_REAL_INPUT}")
        return None
    il = parse_input_list(str(_REAL_INPUT))
    n_prod = sum(len(a.products) for a in il.accounts)
    n_opt = sum(len(p.options) for a in il.accounts for p in a.products)
    n_vid = sum(len(o.vendor_item_ids) for a in il.accounts for p in a.products for o in p.options)
    _ok(f"계정 {len(il.accounts)}개 · 상품 {n_prod}개 · 옵션 {n_opt}개 · vendorItemId {n_vid}개 파싱")
    if il.errors:
        _ok(f"파싱 경고 {len(il.errors)}건(첫 항목: {il.errors[0][:40]})")
    if il.accounts:
        a0 = il.accounts[0]
        title = a0.products[0].name if a0.products else "(상품 없음)"
        _ok(f"예시 계정 '{a0.business_name}' 첫 상품: {title[:40]}")
    return il


def t1_workbook():
    print("[3] 워크북 생성/저장/재로드 (workbook, 셀독 서식 실제 xlsx I/O)")
    d = Path(tempfile.mkdtemp())
    wb = OutputWorkbook.empty()
    wb.ensure_product_block("비즈A", "상품A", config.KIND_CONTRACT, ["kw1", "kw2"])
    wb.set_keyword_rank("비즈A", "상품A", "kw1", "2026-09-02", 3)
    wb.set_keyword_rank("비즈A", "상품A", "kw2", "2026-09-02", None, scanned=44)   # 못찾음=센 개수 위밖
    wb.set_keyword_search("비즈A", "상품A", "kw1", 1200)
    wb.set_product_metric("비즈A", "상품A", config.M_VIEWS, "2026-09-02", 123)
    path = d / "실증_워크북.xlsx"
    wb.apply_style()
    wb.save(path)
    size = path.stat().st_size
    ws = openpyxl.load_workbook(path)["비즈A"]   # 시트명 = 사업자명
    flat = [c.value for row in ws.iter_rows() for c in row]
    assert "3위" in flat and 123 in flat and 1200 in flat, "값 재로드 실패"
    assert "44위밖" in flat, "미발견 순위 '44위밖'(센 개수) 미기록/유실"
    # 재로드 후 재개 조회(_reindex)도 실제로 동작하는지
    wb2 = OutputWorkbook.load(path)
    # 저장 시 apply_style→normalize_date_columns 가 라벨을 년도 없는 '월.일'(09.02)로 통일 → 그 라벨로 조회.
    assert wb2.is_rank_filled("비즈A", "상품A", "kw1", "09.02")
    assert wb2.product_keywords("비즈A", "상품A") == ["kw1", "kw2"]
    _ok(f"셀독 워크북 생성({size} bytes) → 재로드 → 값(순위3위·노출123·검색량1200)·재개조회 정상")


def t1_credstore():
    print("[4] credstore DPAPI 암복호화 왕복 (credstore, 실제 Windows DPAPI)")
    d = Path(tempfile.mkdtemp())
    store = CredStore(path=d / "creds_test.json")   # 실제 저장소는 안 건드림(임시 경로)
    secret = "비밀-테스트-!@#123"
    store.set_password("__probe__", secret)
    got = CredStore(path=d / "creds_test.json").get_password("__probe__")  # 새 인스턴스로 재로드
    assert got == secret, "DPAPI 왕복 불일치"
    raw = (d / "creds_test.json").read_text(encoding="utf-8")
    assert secret not in raw, "평문이 파일에 노출됨(암호화 실패)"
    _ok("임시 저장소에 set→저장→재로드→복호화 일치, 파일엔 평문 없음(암호화 확인)")
    # 실제 저장소의 키 '존재 여부'만 확인(값은 절대 출력 안 함)
    real = CredStore()
    present = [name for name in ("__naver__", "__openai__") if real.get_password(name)]
    _ok(f"실제 저장소에 보관된 키: {present if present else '없음'} (값은 표시 안 함)")
    return real


def t1_report_parse():
    print("[5] 판매분석 리포트 파싱 (report.parse_by_option, 합성 리포트로 실제 파서 실행)")
    d = Path(tempfile.mkdtemp())
    path = d / "합성리포트.xlsx"
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append([config.RP_COL_PRODUCT, config.RP_COL_ITEM_ID, config.RP_COL_OPTION_ID,
               "옵션명", config.RP_COL_VIEWS, config.RP_COL_SALES, config.RP_COL_VISITORS])
    ws.append(["테스트상품", "ITEM1", "OPT100", "옵-그린", 111, 9, 55])
    ws.append(["테스트상품", "ITEM1", "OPT200", "옵-레드", 222, 4, 88])
    wb.save(path)
    metrics = parse_by_option(path)
    assert set(metrics) == {"OPT100", "OPT200"}, "옵션ID 파싱 실패"
    m = metrics["OPT100"]
    assert (m.views, m.sales, m.visitors) == (111, 9, 55), "지표 파싱 실패"
    _ok("리포트 2옵션 파싱 정상 (OPT100 노출111/판매9/방문55, OPT200 노출222/판매4/방문88)")


def t1_kind():
    print("[7] 상품 구분(로켓그로스/판매자배송/둘 다) 판별 + 워크북 재고행·라벨 마이그레이션")
    # kind_of 3분기(API registration_type)
    assert kind_of(["RFM", "RFM"]) == config.KIND_CONTRACT           # 전부 RFM=로켓그로스
    assert kind_of(["NORMAL"]) == config.KIND_PERSONAL               # RFM 없음=판매자배송
    assert kind_of([""]) == config.KIND_PERSONAL                     # 빈값=판매자배송
    assert kind_of(["RFM", "NORMAL"]) == config.KIND_BOTH            # 섞임=둘 다
    _ok(f"kind_of: RFM→{config.KIND_CONTRACT} · NORMAL→{config.KIND_PERSONAL} · 섞임→{config.KIND_BOTH}")
    # 둘 다(로켓그로스+판매자배송) 블록은 재고현황 행 포함(로켓그로스 파트)
    wb = OutputWorkbook.empty()
    wb.ensure_product_block("가게A", "상품B", config.KIND_BOTH, ["키워드1"])
    assert wb.has_product("가게A", "상품B")
    assert (wb._metric_row.get(("가게A", "상품B", config.M_INVENTORY)) is not None), "둘 다=재고행 있어야"
    # 판매방식 마이그레이션(레이아웃 v4): 구분은 A열이 아니라 **메타 col11**(product_kind)에 저장·갱신
    assert wb.product_kind("가게A", "상품B") == config.KIND_BOTH, "판매방식 메타 저장 실패"
    wb.ensure_product_block("가게A", "상품B", config.KIND_CONTRACT, ["키워드1"])   # 재호출=판매방식 갱신
    assert wb.product_kind("가게A", "상품B") == config.KIND_CONTRACT, "판매방식 최신화 실패"
    _ok("둘 다 블록=재고행 포함 · 재호출 시 판매방식(메타 col11) 최신화(마이그레이션)")
    # 개인→로켓그로스 마이그레이션 = **재고행 자동 추가**(역기록 공란 근본원인 수정, 2026-09-17)
    wb.ensure_product_block("가게A", "상품P", config.KIND_PERSONAL, ["kwP"])
    assert ("가게A", "상품P", config.M_INVENTORY) not in wb._metric_row, "개인은 재고행 없어야"
    wb.ensure_product_block("가게A", "상품P", config.KIND_CONTRACT, ["kwP"])   # 구분 변경
    assert ("가게A", "상품P", config.M_INVENTORY) in wb._metric_row, "개인→로켓그로스=재고행 추가돼야"
    assert wb.set_product_metric("가게A", "상품P", config.M_INVENTORY, "2026-09-16", 99)
    assert wb.product_inventory("가게A", "상품P") == 99, "추가된 재고행에 값 기록 실패"
    wb.ensure_product_block("가게A", "상품P", config.KIND_CONTRACT, ["kwP"])   # 멱등(중복 안 생김)
    assert sum(1 for k in wb._metric_row
               if k[:2] == ("가게A", "상품P") and k[2] == config.M_INVENTORY) == 1, "재고행 중복"
    _ok("개인→로켓그로스 재호출 시 재고행 자동 추가·값 기록·멱등(공란 역기록 수정)")


def t1_sale_status_flag():
    print("[8] 판매상태 불일치 경고 (collector 상태파서 + workbook 판정·렌더, 실제 xlsx I/O)")
    from coupang_analytics.collector import _parse_inventory_status
    # 상태 파서: listingDetails.isSaleSuspended(bool)만 채택, 필드없음·vid없음은 제외(미상)
    props = [{"vendorItemId": "V1", "listingDetails": {"isSaleSuspended": False}},
             {"vendorItemId": "V2", "listingDetails": {"isSaleSuspended": True}},
             {"vendorItemId": "V3", "listingDetails": {}},          # 필드 없음 → 제외
             {"listingDetails": {"isSaleSuspended": False}}]        # vid 없음 → 제외
    assert _parse_inventory_status(props) == {"V1": False, "V2": True}, "상태 파서 오류"
    # 상품단위 판정: 전부중지=판매중지·전부아님=판매중·섞임=부분판매중·맵에없음=미상
    wb = OutputWorkbook.empty()
    biz = "비즈판정"
    for nm, vids in [("판매중품", ["A1", "A2"]), ("부분품", ["B1", "B2"]),
                     ("중지품", ["C1"]), ("미상품", ["D1"])]:
        wb.ensure_product_block(biz, nm, config.KIND_CONTRACT, ["kw"])
        wb.set_product_vids(biz, nm, vids)
    wb.apply_sale_status(biz, {"A1": False, "A2": False, "B1": False, "B2": True, "C1": True})
    assert wb.sale_status(biz, "판매중품") == "판매중"
    assert wb.sale_status(biz, "부분품") == "부분판매중"
    assert wb.sale_status(biz, "중지품") == "판매중지"
    assert wb.sale_status(biz, "미상품") == ""            # 맵에 vid 없음 → 미상(빈값·기존 보존)
    _ok("상태파서·상품단위 판정(판매중/부분판매중/판매중지/미상) 정상")
    # 상품조회/수정 productStatus → 판매상태 매핑(판매자배송 포함 전 상품·방어적 해석)
    from coupang_analytics.collector import (sale_status_of, sale_status_by_vid,
                                             VendorInventoryListing, VendorInventoryOption)
    assert sale_status_of("ON_SALE") == "판매중"
    assert sale_status_of("PARTIAL_ON_SALE") == "부분판매중"
    assert sale_status_of("판매중") == "판매중"
    assert sale_status_of("DRAFT") == "임시저장"            # 소유자 2026-09-22: 판매중지로 안 뭉갬
    assert sale_status_of("REJECTED") == "승인반려"
    assert sale_status_of("UNDER_REVIEW") == "검토중"       # 라이브 nicoable 확인
    assert sale_status_of("SALE_STOP") == "판매중지"        # 미지 enum → 판매중지(안전한 실패=경보 누락)
    assert sale_status_of("") == ""                          # 빈값=미상
    # ── '둘다' 상품의 판매자배송(NORMAL) 중복 옵션 제외 = RFM(로켓그로스) vid 만 채택(재고 공란 방지) ──
    from coupang_analytics.collector import products_from_vendor_inventory

    def _opt(vid, rt, valid="VALID", up=False):
        return VendorInventoryOption(vendor_item_id=vid, item_name="베이지", registration_type=rt,
                                     valid=valid, is_upbundle=up)
    both = VendorInventoryListing(product_name="기저귀가방", vendor_inventory_id="g1",
                                  registration_type="", product_status="ON_SALE",
                                  options=[_opt("N_dup", "NORMAL"), _opt("R_real", "RFM")])
    prods = products_from_vendor_inventory([both])
    vids = [v for p in prods for o in p.options for v in o.vendor_item_ids]
    assert vids == ["R_real"], f"둘다 상품 NORMAL 중복 미제외(재고 공란 원인): {vids}"
    assert prods[0].kind == config.KIND_BOTH, "구분은 둘다 보존"
    # ── 업번들(자동번들) 옵션 제외 = 실입고 원상품만 추적(소유자 2026-09-24) ──
    ub = VendorInventoryListing(product_name="비타민", vendor_inventory_id="g2",
                                registration_type="RFM", product_status="ON_SALE",
                                options=[_opt("R_base", "RFM"), _opt("R_2pack", "RFM", up=True),
                                         _opt("R_3pack", "RFM", up=True)])
    ubv = [v for p in products_from_vendor_inventory([ub]) for o in p.options for v in o.vendor_item_ids]
    assert ubv == ["R_base"], f"업번들 옵션 미제외(원상품만 남아야): {ubv}"
    # 업번들만 있는 리스팅(원상품 없음·이론상 없음)은 제외돼 상품 0
    only_ub = VendorInventoryListing(product_name="번들만", vendor_inventory_id="g3",
                                     registration_type="RFM", product_status="ON_SALE",
                                     options=[_opt("R_only2", "RFM", up=True)])
    assert products_from_vendor_inventory([only_ub]) == [], "업번들만 있는 리스팅은 제외"
    # ── #2(2026-09-27): 다중옵션 라벨 = 노출명 첫 콤마 뒤(옵션부분)만 → 블록명 "등록명 (등록명, …)" 중복 방지 ──
    def _mopt(vid, item):
        return VendorInventoryOption(vendor_item_id=vid, item_name=item, registration_type="RFM", valid="VALID")
    multi = VendorInventoryListing(product_name="변신큐브", vendor_inventory_id="g4",
                                   registration_type="RFM", product_status="ON_SALE",
                                   options=[_mopt("R_a", "변신큐브 아기 블럭, 1개, 블랙, 80x80"),
                                            _mopt("R_b", "변신큐브 아기 블럭, 1개, 핑크, 80x80")])
    mlabels = [o.label for p in products_from_vendor_inventory([multi]) for o in p.options]
    assert mlabels == ["1개, 블랙, 80x80", "1개, 핑크, 80x80"], f"#2 옵션라벨 제품명 접두 미제거: {mlabels}"
    # ── 재고 표기(소유자 2026-09-24 개정): 재고현황 있으면 값(0=품절)·**없으면 판매중지 무관 미입고** ──
    from coupang_analytics.pipeline import (_fill_product_metrics, _block_sale_status,
                                            _purge_upbundle_blocks)
    from coupang_analytics.workbook import _norm, _key
    # 판매상태 블록 판정: 모두 같으면 그 상태·섞이면 부분판매중·없으면 ''(미상)·bool 폴백 지원
    assert _block_sale_status(None, ["x"]) == ""
    assert _block_sale_status({"x": "판매중"}, ["x"]) == "판매중"
    assert _block_sale_status({"x": "판매중지"}, ["x"]) == "판매중지"
    assert _block_sale_status({"a": "판매중", "b": "판매중지"}, ["a", "b"]) == "부분판매중"
    assert _block_sale_status({"x": False}, ["x"]) == "판매중" and _block_sale_status({"x": True}, ["x"]) == "판매중지"
    assert _block_sale_status({"y": "판매중지"}, ["x"]) == ""     # 이 블록 vid 상태 없음 → 미상
    # ── #8(2026-09-27): 대장 판매중지/취소선도 **수집**(discontinued 이월)·순위만 제외(rank_suppressed) ──
    from coupang_analytics.input_list import Option as _O8, Product as _P8
    _led8 = [_P8("살아있는상품", options=[_O8("", ["Vx"])]),
             _P8("중지상품", options=[_O8("", ["Vy"])], discontinued=True)]
    _sc8, _ = _rule_scope(_led8, [])                                  # 발견 없음(미매칭 분기)에도 discontinued 이월돼야
    assert _sc8[1].discontinued and not _sc8[0].discontinued, "build_tracked discontinued 이월 실패"
    wb8 = OutputWorkbook.empty()
    wb8.ensure_product_block("비즈8", "중지상품", config.KIND_CONTRACT, ["kw8"])
    wb8.set_discontinued("비즈8", "중지상품", True)
    assert wb8.rank_suppressed("비즈8", "중지상품"), "판매중지=rank_suppressed(순위 제외)"
    wb8.set_product_metric("비즈8", "중지상품", config.M_SALES, "2026-09-27", 5)   # 판매정보는 채움
    assert wb8.rank_suppressed("비즈8", "중지상품"), "지표 채워도 순위는 계속 제외"
    _ok("#8 판매중지/취소선 수집(discontinued 이월)·지표 채움·순위만 제외")
    # D-084(실측 10-18 에벤에셀 기저귀 백팩): 대표 블록(키워드 있음)=쿠팡 판매중지·2차 옵션 블록(키워드 없음)=부분판매중
    # → 대표가 순위 제외되면 판매 중인 상품인데 순위를 아무 데서도 안 잼. 같은 등록명 옵션이 판매 중이면 대표도 측정.
    wbO = OutputWorkbook.empty()
    bzO = "옵션비즈"
    wbO.ensure_product_block(bzO, "기저귀 백팩 (베이지)", config.KIND_CONTRACT, [], rank_rows=False, registered="기저귀가방 CL01")
    wbO.ensure_product_block(bzO, "기저귀 백팩 (베이비)", config.KIND_CONTRACT, ["기저귀가방"], registered="기저귀가방 CL01")
    wbO.set_sale_status(bzO, "기저귀 백팩 (베이지)", "부분판매중")
    wbO.set_sale_status(bzO, "기저귀 백팩 (베이비)", "판매중지")
    assert not wbO.rank_suppressed(bzO, "기저귀 백팩 (베이비)"), "같은 상품 옵션이 판매 중이면 대표 블록 순위 측정"
    wbO.set_sale_status(bzO, "기저귀 백팩 (베이지)", "판매중지")
    assert wbO.rank_suppressed(bzO, "기저귀 백팩 (베이비)"), "옵션 전부 판매중지면 순위 제외(기존 동작)"
    wbO.set_sale_status(bzO, "기저귀 백팩 (베이지)", "판매중")
    wbO.set_discontinued(bzO, "기저귀 백팩 (베이비)", True)
    assert wbO.rank_suppressed(bzO, "기저귀 백팩 (베이비)"), "대장 판매중지(취소선·숨김)는 옵션과 무관하게 순위 제외"
    wbO.ensure_product_block(bzO, "다른 상품", config.KIND_CONTRACT, ["kw"], registered="다른상품 X1")
    wbO.set_sale_status(bzO, "다른 상품", "판매중지")
    assert wbO.rank_suppressed(bzO, "다른 상품"), "다른 등록명 상품은 영향 없음"
    _ok("다중옵션: 대표 블록 판매중지여도 같은 상품 옵션이 판매 중이면 순위 측정 · 전부 중지/대장 중지/타 상품은 제외 유지")
    wbI = OutputWorkbook.empty()
    bzI = "재고비즈"
    for nm in ("입고품", "품절품", "미입고품", "중지품"):
        wbI.ensure_product_block(bzI, nm, config.KIND_CONTRACT, ["kw"])
        wbI.set_keyword_rank(bzI, nm, "kw", "2026-09-24", 1)     # 날짜 컬럼 생성

    def _raw_metric(nm, metric):
        row = wbI._metric_row.get((_norm(bzI), _key(nm), metric))
        dt = wbI.latest_date(bzI)
        col = wbI._date_col.get(bzI, {}).get(dt)
        return wbI.wb[bzI].cell(row, col).value if (row and col) else None

    def _raw_inv(nm):
        return _raw_metric(nm, config.M_INVENTORY)
    _fill_product_metrics(wbI, bzI, "입고품", ["V1"], config.KIND_CONTRACT, {}, {"V1": 7}, "2026-09-24",
                          sale_status={"V1": "판매중"})
    _fill_product_metrics(wbI, bzI, "품절품", ["V2"], config.KIND_CONTRACT, {}, {"V2": 0}, "2026-09-24")
    _fill_product_metrics(wbI, bzI, "미입고품", ["V3"], config.KIND_CONTRACT, {}, {}, "2026-09-24",
                          sale_status={"V3": "판매중"})
    _fill_product_metrics(wbI, bzI, "중지품", ["V4"], config.KIND_CONTRACT, {}, {}, "2026-09-24",
                          sale_status={"V4": "판매중지"})
    assert _raw_inv("입고품") == 7, "입고=재고현황 값"
    assert _raw_inv("품절품") == 0, "입고됐지만 품절=0(공란 아님)"
    assert _raw_inv("미입고품") == config.INV_NOT_INBOUND, f"미입고 표기: {_raw_inv('미입고품')!r}"
    # 개정: 판매중지여도 재고현황 없으면 **미입고**(옛 공란 폐기 — 소유자 2026-09-24)
    assert _raw_inv("중지품") == config.INV_NOT_INBOUND, f"판매중지+재고없음=미입고: {_raw_inv('중지품')!r}"
    # 판매상태 지표행(실행일마다 쿠팡 판매상태 기록·쿠팡 존중·재고칸과 별도) — 소유자 2026-09-24
    assert _raw_metric("입고품", config.M_SALE_STATUS) == "판매중", "판매상태행=판매중"
    assert _raw_metric("중지품", config.M_SALE_STATUS) == "판매중지", "판매상태행=판매중지(쿠팡 존중)"
    assert _raw_metric("품절품", config.M_SALE_STATUS) in (None, ""), "상태맵 없으면 판매상태 공란(미상)"
    # 역기록 가드: product_inventory 는 숫자만 반환('미입고' 문자열은 None → 대장 미접촉)
    assert wbI.product_inventory(bzI, "미입고품") is None, "'미입고' 문자열은 역기록 대상 아님"
    assert wbI.product_inventory(bzI, "품절품") == 0 and wbI.product_inventory(bzI, "입고품") == 7
    # 결과파일 표기 보장: apply_style + 저장 + 재로드 후에도 '미입고'·판매상태 문자열이 유지
    _dtmp = Path(tempfile.mkdtemp())
    wbI.apply_style()
    wbI.save(_dtmp / "재고표기.xlsx")
    wbR = OutputWorkbook.load(_dtmp / "재고표기.xlsx")
    _rowI = wbR._metric_row.get((_norm(bzI), _key("미입고품"), config.M_INVENTORY))
    _colI = wbR._date_col.get(bzI, {}).get(wbR.latest_date(bzI))
    assert wbR.wb[bzI].cell(_rowI, _colI).value == config.INV_NOT_INBOUND, "결과파일 저장 후 '미입고' 유실"
    _rowS = wbR._metric_row.get((_norm(bzI), _key("중지품"), config.M_SALE_STATUS))
    assert wbR.wb[bzI].cell(_rowS, _colI).value == "판매중지", "결과파일 저장 후 판매상태 유실"
    _ok("재고 표기(입고 값/품절 0/판매중지 무관 미입고)·판매상태 지표행(쿠팡 존중)·역기록 숫자가드·저장 후 유지")
    # ── 업번들 잔재 블록 매 수집 자동삭제(vid 기준·소유자 2026-09-24) ──
    wbU = OutputWorkbook.empty()
    bzU = "업번들비즈"
    wbU.ensure_product_block(bzU, "원상품", config.KIND_CONTRACT, ["kw"]); wbU.set_product_vids(bzU, "원상품", ["R_base"])
    wbU.ensure_product_block(bzU, "묶음잔재 (2개)", config.KIND_CONTRACT, [], rank_rows=False)
    wbU.set_product_vids(bzU, "묶음잔재 (2개)", ["R_2pack"])
    wbU.ensure_product_block(bzU, "블랙변형", config.KIND_CONTRACT, [], rank_rows=False); wbU.set_product_vids(bzU, "블랙변형", ["R_black"])
    _purge_upbundle_blocks(wbU, bzU, {"R_2pack"}, lambda m: None)   # 이번 상품조회 업번들 = R_2pack
    _left = set(wbU.products_of(bzU))
    assert "묶음잔재 (2개)" not in _left, "업번들 vid 블록 미삭제"
    assert "원상품" in _left and "블랙변형" in _left, "실vid 블록(원상품·변형)은 보존돼야"
    _purge_upbundle_blocks(wbU, bzU, set(), lambda m: None)         # 빈 집합(상품조회 실패) → no-op
    assert set(wbU.products_of(bzU)) == _left, "업번들 집합 비면 삭제 안 함(잘못된 삭제 방지)"
    _ok("업번들 잔재 블록 vid 기준 자동삭제(변형·실vid 보존)·빈 집합=no-op")
    # ── 죽은 중복 블록 sweep(안전 규칙·소유자 2026-09-24): live 형제 + vid 소멸 둘 다일 때만 삭제 ──
    from coupang_analytics.pipeline import _sweep_dead_duplicates
    wbS = OutputWorkbook.empty(); bzS = "죽은중복비즈"

    def _mk(nm, vid, reg):
        wbS.ensure_product_block(bzS, nm, config.KIND_CONTRACT, [], rank_rows=False, registered=reg)
        wbS.set_product_vids(bzS, nm, [vid])
    _mk("운동기구 (R601)", "V_live", "운동기구")       # 이번 추적된 대표(live)
    _mk("운동기구 (R601_)", "V_dead", "운동기구")      # 죽은 중복(같은 등록명·vid 소멸)
    _mk("운동기구 (블랙)", "V_variant", "운동기구")    # 변형(같은 등록명·vid 코팡에 남음)
    _mk("단종상품", "V_gone", "단종상품")             # 판매중지 단독(live 형제 없음·vid 소멸)
    live_vids = {"V_live", "V_variant"}   # 이번 상품조회 존재 vid(대표+변형만)
    _sweep_dead_duplicates(wbS, bzS, live_vids, lambda m: None)
    _rem = set(wbS.products_of(bzS))
    assert "운동기구 (R601_)" not in _rem, "죽은 중복(live 형제+vid 소멸) 미삭제"
    assert "운동기구 (R601)" in _rem and "운동기구 (블랙)" in _rem, "대표·변형(코팡 잔존 vid) 보존 실패"
    assert "단종상품" in _rem, "판매중지 단독(live 형제 없음)은 보존해야(데이터 유실 방지)"
    # 상품조회 실패(live_vids 비면) → no-op(오삭제 방지)
    wbS.ensure_product_block(bzS, "운동기구 (R601__)", config.KIND_CONTRACT, [], rank_rows=False, registered="운동기구")
    wbS.set_product_vids(bzS, "운동기구 (R601__)", ["V_dead2"])
    _sweep_dead_duplicates(wbS, bzS, set(), lambda m: None)
    assert "운동기구 (R601__)" in set(wbS.products_of(bzS)), "live_vids 비면 삭제 안 함(상품조회 실패 보호)"
    _ok("죽은 중복 sweep: live형제+vid소멸만 삭제 · 판매중지단독·변형·신규 보존 · 상품조회실패 no-op(엣지 5종)")
    # ── 응답 원문 보관(가공 없음·분석용, 소유자 2026-09-24): collector 버퍼 + pipeline gzip 사이드카 ──
    import gzip as _gz
    from coupang_analytics import collector as _col
    from coupang_analytics.pipeline import _dump_raw
    _col.reset_raw()
    _col._raw_add("vendor_inventory", '{"success":true,"data":{"x":1}}')
    _col._raw_add("inventory", '{"viProperties":[]}')
    _col._raw_add("sales", '{"vendorItems":[]}')
    dumps = _col.raw_dumps()
    assert set(dumps) == {"vendor_inventory", "inventory", "sales"}, f"원문 버퍼 키 오류: {list(dumps)}"
    assert dumps["vendor_inventory"] == ['{"success":true,"data":{"x":1}}'], "원문이 가공됨(그대로 보관 아님)"
    _draw = Path(tempfile.mkdtemp())
    _dump_raw("acctX", lambda m: None, out_dir=str(_draw))
    _f = _draw / "_raw" / "acctX_vendor_inventory_p1.json.gz"
    assert _f.exists(), "원문 gzip 파일 미생성"
    assert _gz.open(_f, "rt", encoding="utf-8").read() == '{"success":true,"data":{"x":1}}', "저장 원문이 원본과 불일치"
    _col.reset_raw()
    assert _col.raw_dumps() == {}, "reset_raw 후 버퍼 비어야"
    # 설정 끄면 no-op(파일 안 만듦)
    _sv = config.SAVE_RAW_RESPONSES
    config.SAVE_RAW_RESPONSES = False
    _col._raw_add("sales", "x"); assert _col.raw_dumps() == {}, "설정 끄면 원문 수집 안 함"
    config.SAVE_RAW_RESPONSES = _sv
    _ok("응답 원문 보관: 3 API 원문 그대로 버퍼→gzip 사이드카 저장·재로드 일치·reset·설정 off no-op")
    # ── 레이아웃 v4 헤더 렌더: 좌측 A:B 라벨 / C:F 값(상품명·VID·판매방식·로켓그로스 판매일·요청·출고·수량) ──
    def _hdr_row(ws, base):
        for r in range(1, ws.max_row + 1):
            if _norm(ws.cell(r, 7).value) == "날짜" and _key(ws.cell(r, 3).value) == base:
                return r
        raise AssertionError(f"헤더행 못 찾음: {base}")
    wbH = OutputWorkbook.empty(); bzH = "헤더비즈"
    _inb2 = "그로스요청일자 : 09.11 · 출고일 : 09.07\n요청수량 : 200 · 작업수량 : 128 · 박스 : 32 · 파레트 : 2"
    wbH.ensure_product_block(bzH, "운동기구", config.KIND_CONTRACT, ["kw"])
    wbH.set_product_vids(bzH, "운동기구", ["V1", "V2"])
    wbH.set_product_extra(bzH, "운동기구", inbound_date="2026-06-25", inbound_summary=_inb2)
    from coupang_analytics.pipeline import _apply_vid_meta
    _apply_vid_meta(wbH, bzH, "운동기구", config.KIND_CONTRACT, ["V1"], {"V1": (35700, "2026-06-25")}, "2026-09-24")
    wbH.set_keyword_rank(bzH, "운동기구", "kw", "2026-09-24", 1)   # 날짜칸 확보
    # _display_name = 상품명만(v4)
    assert wbH._display_name(bzH, "운동기구") == "운동기구", f"_display_name 은 상품명만이어야: {wbH._display_name(bzH, '운동기구')!r}"
    wbH.apply_style()
    wsH = wbH.wb[bzH]; hrH = _hdr_row(wsH, "운동기구")   # KIND_CONTRACT → 7줄
    assert _norm(wsH.cell(hrH + 2, 1).value) == "VID" and _norm(wsH.cell(hrH + 2, 3).value) == "V1 / V2", "pos2 VID 렌더 실패"
    assert _norm(wsH.cell(hrH + 3, 1).value) == "판매방식" and _norm(wsH.cell(hrH + 3, 3).value) == config.KIND_CONTRACT, "pos3 판매방식 렌더 실패"
    assert _norm(wsH.cell(hrH + 4, 3).value) == "쿠팡 등록 로켓그로스 판매일 : 2026-06-25", f"pos4 판매일 렌더 실패: {wsH.cell(hrH + 4, 3).value!r}"
    assert _norm(wsH.cell(hrH + 5, 3).value) == "그로스요청일자 : 09.11 · 출고일 : 09.07", f"pos5 요청·출고 렌더 실패: {wsH.cell(hrH + 5, 3).value!r}"
    assert _norm(wsH.cell(hrH + 6, 3).value) == "요청수량 : 200 · 작업수량 : 128 · 박스 : 32 · 파레트 : 2", f"pos6 수량 렌더 실패: {wsH.cell(hrH + 6, 3).value!r}"
    # 판매가는 헤더 아니라 '판매가' 지표행(재고현황 아래)에 일자별
    _pr = wbH._metric_row.get((_norm(bzH), _key("운동기구"), config.M_SALE_PRICE))
    _pc = wbH._date_col.get(bzH, {}).get(wbH.latest_date(bzH))
    assert _pr and wbH.wb[bzH].cell(_pr, _pc).value == 35700, "판매가 지표행 일자별 기록 실패"
    assert wbH.product_vids(bzH, "운동기구") == ["V1", "V2"], "product_vids 오염"
    # 저장→재로드 후에도 vid(메타 col3)·판매방식·판매일·최근입고 유지(라운드트립)
    _dh = Path(tempfile.mkdtemp()); wbH.apply_style(); wbH.save(_dh / "헤더.xlsx")
    wbH2 = OutputWorkbook.load(_dh / "헤더.xlsx")
    assert wbH2.product_vids(bzH, "운동기구") == ["V1", "V2"], "재로드 후 vid 유실(메타 col3)"
    assert wbH2.product_kind(bzH, "운동기구") == config.KIND_CONTRACT, "재로드 후 판매방식 유실"
    ws2 = wbH2.wb[bzH]; hr2 = _hdr_row(ws2, "운동기구")
    assert _norm(ws2.cell(hr2 + 4, 3).value) == "쿠팡 등록 로켓그로스 판매일 : 2026-06-25", "재로드 후 판매일 유실"
    # 판매자배송(개인·6줄) → 로켓그로스 3줄 생략(pos4~ 공란)
    wbP = OutputWorkbook.empty()
    wbP.ensure_product_block("개인비즈", "개인상품", config.KIND_PERSONAL, ["kw"])
    wbP.set_product_vids("개인비즈", "개인상품", ["P1"])
    _apply_vid_meta(wbP, "개인비즈", "개인상품", config.KIND_PERSONAL, ["P1"], {"P1": (9900, "2026-06-25")}, "2026-09-24")
    wbP.apply_style()
    wsP = wbP.wb["개인비즈"]; hrP = _hdr_row(wsP, "개인상품")
    assert _norm(wsP.cell(hrP + 3, 1).value) == "판매방식" and _norm(wsP.cell(hrP + 3, 3).value) == config.KIND_PERSONAL, "개인 pos3 판매방식 렌더 실패"
    assert not any("로켓그로스" == _norm(wsP.cell(r, 1).value) for r in range(hrP, hrP + 6)), "판매자배송에 로켓그로스 라벨 오출력"
    assert wbP._metric_row.get((_norm("개인비즈"), _key("개인상품"), config.M_SALE_PRICE)), "개인상품도 판매가 지표행 있어야"
    _ok("v4 헤더 렌더(A:B 라벨/C:F 값·VID·판매방식·로켓그로스 판매일/요청·출고/수량)·재로드 유지·판매자배송 로켓그로스 생략")
    # vid별 전개 + apply_sale_status 문자열 경로(판매자배송 NORMAL 상품도 상태 커버)
    def _li(name, vid, status, rt="NORMAL"):
        return VendorInventoryListing(product_name=name, vendor_inventory_id="g_" + vid,
                                      registration_type=rt, product_status=status,
                                      options=[VendorInventoryOption(vendor_item_id=vid, item_name="",
                                                                     registration_type=rt)])
    listings = [_li("판매자배송중지품", "N1", "판매중지", "NORMAL"),   # 개인상품도 판정됨(옛 한계 해소)
                _li("판매자배송판매품", "N2", "ON_SALE", "NORMAL")]
    smap = sale_status_by_vid(listings)
    assert smap == {"N1": "판매중지", "N2": "판매중"}, f"vid별 전개 오류: {smap}"
    wb2 = OutputWorkbook.empty()
    for nm, vid in [("판매자배송중지품", "N1"), ("판매자배송판매품", "N2")]:
        wb2.ensure_product_block("개인가게", nm, config.KIND_PERSONAL, ["kw"])
        wb2.set_product_vids("개인가게", nm, [vid])
    wb2.apply_sale_status("개인가게", smap)                  # 문자열 맵(productStatus)
    assert wb2.sale_status("개인가게", "판매자배송중지품") == "판매중지"
    assert wb2.sale_status("개인가게", "판매자배송판매품") == "판매중", "판매자배송 상품 판매상태 미커버(옛 한계)"
    _ok("productStatus → 판매상태(판매자배송 포함 전 상품 커버)·apply_sale_status 문자열 경로 정상")
    # 렌더 왕복: 대장=판매중지 + 쿠팡=판매중 → 최신 날짜칸에 '판매중' 적색·굵게 (멱등)
    d = Path(tempfile.mkdtemp())
    wb2 = OutputWorkbook.empty()
    bz, nm = "비즈렌더", "손세정기"
    wb2.ensure_product_block(bz, nm, config.KIND_CONTRACT, ["소독"])
    wb2.set_product_vids(bz, nm, ["Z1"])
    wb2.set_keyword_rank(bz, nm, "소독", "2026-09-16", 5)   # 날짜 컬럼 생성
    wb2.set_discontinued(bz, nm, True)                       # 대장에서 빠짐 = 판매중지
    wb2.apply_sale_status(bz, {"Z1": False})                 # 쿠팡 실제 = 판매중
    path = d / "판매상태.xlsx"
    wb2.apply_style(); wb2.save(path)
    ws = openpyxl.load_workbook(path)[bz]
    kh = next(r for r in range(1, ws.max_row + 1)
              if str(ws.cell(r, 7).value or "").strip() == "⛔ 판매중지")
    warn = ws.cell(kh, ws.max_column)
    assert warn.value == "판매중", f"경고셀 값={warn.value!r}"
    rgb = warn.font.color.rgb if warn.font and warn.font.color else None
    assert warn.font.bold and str(rgb).endswith("C00000"), f"서식 미적용(rgb={rgb})"
    # 멱등: 재로드→apply_style 재적용에도 유지
    wb3 = OutputWorkbook.load(path); wb3.apply_style(); wb3.save(path)
    ws3 = openpyxl.load_workbook(path)[bz]
    kh3 = next(r for r in range(1, ws3.max_row + 1)
               if str(ws3.cell(r, 7).value or "").strip() == "⛔ 판매중지")
    assert ws3.cell(kh3, ws3.max_column).value == "판매중", "멱등 재적용 실패"
    _ok(f"대장=판매중지+쿠팡=판매중 → 최신 날짜칸 '판매중'(적색 {rgb}·굵게) 렌더·멱등 확인")


def t1_representative_column():
    print("[9] 계정목록 대표자 컬럼 (workbook set/representative_of + _build_index A열, 실제 xlsx I/O)")
    wb = OutputWorkbook.empty()
    wb.set_account_id("가게A", "idA")
    wb.set_representative("가게A", "홍길동")
    wb.mark_sales_collected("가게A", "09.17")   # 3열=판매수집일과 4열=대표자 충돌 없어야
    assert wb.representative_of("가게A") == "홍길동", "대표자 저장/조회 실패(3열 판매수집일과 충돌?)"
    assert wb.has_sales("가게A", "09.17"), "판매수집일(3열) 손상"
    wb.ensure_product_block("가게A", "텀블러", config.KIND_CONTRACT, ["텀블러"])
    wb.set_keyword_rank("가게A", "텀블러", "텀블러", "2026-09-17", 3)
    d = Path(tempfile.mkdtemp()); path = d / "대표자.xlsx"
    wb.apply_style(); wb.save(path)
    ws = openpyxl.load_workbook(path)["계정 목록"]
    heads = [ws.cell(2, c).value for c in range(1, 12)]
    # 대표자·사업자·계정ID(C)·상품명(D)·회사보유재고(E)·그로스재고(F)·체험단3(G~I)·상태(J)·체험단효과(K)
    assert heads[0] == "대표자" and heads[1] == "사업자" and heads[2] == "계정ID" and heads[9] == "상태", heads
    assert heads[3].startswith("상품명"), heads
    assert heads[4] == "회사보유재고" and heads[5].startswith("그로스재고"), heads
    assert ws.cell(3, 1).value == "홍길동" and ws.cell(3, 2).value == "가게A" and ws.cell(3, 3).value == "idA"
    wb2 = OutputWorkbook.load(path)
    assert wb2.representative_of("가게A") == "홍길동" and wb2.has_sales("가게A", "09.17")
    # 항목④ 셀 폭 내용길이 자동맞춤(엑셀): C=계정ID 좁게·D=상품명 넓게·열별 min~max 클램프
    wC = ws.column_dimensions["C"].width; wD = ws.column_dimensions["D"].width
    assert 10 <= wC <= 20 and 16 <= wD <= 55, f"열너비 클램프 벗어남: C={wC} D={wD}"
    assert wD >= wC, "상품명(D)이 계정ID(C)보다 넓어야(내용 기반)"
    _ok("계정목록 헤더 8열(A=대표자·C=계정ID·D=상품명 항목④)·대표자 렌더·판매수집일 무충돌·폭 자동맞춤·재로드 보존")


def t1_product_match_precision():
    print("[11] 대장↔쿠팡 정밀 매칭 (product_match — 오매칭 차단·미달=미매칭 공란)")
    from coupang_analytics.input_list import Option, Product

    def disc(title, vid, kind=config.KIND_CONTRACT, sale_status=""):
        return Product(name=title, title=title, kind=kind, sale_status=sale_status,
                       options=[Option("", [vid], [])])

    # 발견(쿠팡) = 관리 상품 + 비관리(직접판매) 상품 섞임
    discovered = [
        disc("웰빙곳간 활력 볶은 맥문동 환 프리미엄 30포 국산", "v_maek"),      # 관리(맥문동)
        disc("웰빙곳간 프리미엄 사과초모식초 애플사이다비니거 600mg", "v_sacho"),  # 비관리(사과초모식초)
        disc("웰빙곳간 프리미엄 베타글루칸 MAX 4개월분 베타글루칸분말 88%", "v_beta"),  # 관리(베타글루칸)
        disc("블루투스 이어폰 프로", "v_ear1"),                                # 애매쌍 A
        disc("블루투스 이어폰 라이트", "v_ear2"),                              # 애매쌍 B
    ]
    ledger = [
        Product(name="웰빙곳간 활력 볶은 맥문동 환 프리미엄 30포"),   # → v_maek (핵심어 맥문동)
        Product(name="웰빙곳간 베타글루칸 프리미엄 MAX 120정"),       # → v_beta (핵심어 베타글루칸)
        Product(name="웰빙곳간 동결건조 로얄제리 120정"),            # 핵심어(로얄제리) 발견에 없음 → 미매칭
        Product(name="블루투스 이어폰"),                            # A·B 동점 → 애매 → 미매칭
    ]
    tracked, n = _rule_scope(ledger, discovered)
    vids = [sorted(v for o in tp.options for v in o.vendor_item_ids) for tp in tracked]
    assert vids[0] == ["v_maek"], f"맥문동 매칭 실패: {vids[0]}"
    assert vids[1] == ["v_beta"], f"베타글루칸 매칭 실패: {vids[1]}"
    assert vids[2] == [], "핵심어 없는 상품이 매칭됨(오매칭)"
    assert vids[3] == [], "애매쌍이 매칭됨(마진 미달인데 매칭)"
    # 비관리 상품(사과초모식초)은 어떤 대장 행에도 안 붙음
    assert not any("v_sacho" in vs for vs in vids), "비관리 상품이 대장에 붙음(오매칭)"
    assert n == 2, f"매칭 수 {n} (기대 2)"
    # 미매칭 행은 대장명으로 추적(공란 통계) — 이름 보존
    assert tracked[2].name == "웰빙곳간 동결건조 로얄제리 120정"
    assert tracked[3].name == "블루투스 이어폰"
    _ok("핵심어 게이트·마진으로 오매칭 차단(비관리·애매 미매칭=공란)·정매칭 2건·미매칭은 대장명 유지")
    # 규격 타이브레이커: 핵심어 동점(변형)일 때 규격(120정/30포)으로 vid 확정 — 규격 다르면 각 변형에 정확 배정
    disc2 = [
        disc("웰빙곳간 루바브 치커리 뿌리 추출물 정 120정", "v_120"),   # 변형 A(120정)
        disc("웰빙곳간 루바브 치커리 뿌리 추출물 정", "v_none"),        # 변형 B(규격 없음)
        disc("웰빙곳간 퀘르세틴 브로멜라인 MAX 120정", "v_q120"),      # 퀘르세틴 120정
        disc("웰빙곳간 퀘르세틴 브로멜라인 로얄 30포", "v_q30"),       # 퀘르세틴 30포
    ]
    led2 = [
        Product(name="웰빙곳간 루바브 치커리 뿌리 추출물 정 120정"),   # → v_120 (규격 120정)
        Product(name="웰빙곳간 퀘르세틴 브로멜라인 MAX 120정"),        # → v_q120 (규격 120정)
        Product(name="웰빙곳간 퀘르세틴 브로멜라인 로얄 30포"),        # → v_q30  (규격 30포)
    ]
    t2, n2 = _rule_scope(led2, disc2)
    v2 = [sorted(v for o in tp.options for v in o.vendor_item_ids) for tp in t2]
    assert v2[0] == ["v_120"], f"루바브 규격 타이브레이커 실패: {v2[0]}"
    assert v2[1] == ["v_q120"], f"퀘르세틴 120정 타이브레이커 실패: {v2[1]}"
    assert v2[2] == ["v_q30"], f"퀘르세틴 30포 타이브레이커 실패: {v2[2]}"
    # 규격이 서로를 못 가르면(둘 다 120정) 여전히 미매칭(오매칭 방지)
    disc3 = [disc("웰빙곳간 진세노사이드 홍삼 120정", "v_h1"), disc("웰빙곳간 진세노사이드 홍삼정 120정", "v_h2")]
    t3, _ = _rule_scope([Product(name="웰빙곳간 진세노사이드 홍삼 120정")], disc3)
    assert not any(o.vendor_item_ids for o in t3[0].options), "규격 동일 애매쌍이 매칭됨(오매칭)"
    _ok("규격 타이브레이커: 변형(120정/30포) vid 정확 확정·규격 동일 애매쌍은 미매칭 유지")
    # 모델코드 타이브레이커(원인①·2026-09-29): 한글접두가 중복이라 애매(마진 0)한데 구분 코드가
    # 문자로 시작(ST6645·BG001)해 규격 타이브레이커(_SPEC=숫자시작)로 못 가르던 미매칭 버그.
    # 발견제목에 대장 모델코드가 실제로 있고 그 코드를 담은 후보가 정확히 1개면 그것으로 확정.
    disc4 = [
        disc("차량용청소기 ST6645", "v_st"),      # 대장과 같은 코드
        disc("차량용청소기 Q808", "v_q8"),        # 같은 한글접두·다른 코드
        disc("보냉백 BG001", "v_bg1"),
        disc("보냉백 BG002", "v_bg2"),
        disc("보냉백 YG0209", "v_yg"),
        disc("무드등 CT0229", "v_ct"),
        disc("디프 휴대용 무선 LED 캠핑랜턴 무드등 보조배터리 3in1", "v_long"),  # '무드등' 접두 공유·코드 없음
    ]
    led4 = [
        Product(name="차량용청소기 ST6645"),   # → v_st (Q808 아님)
        Product(name="보냉백 BG001"),          # → v_bg1
        Product(name="보냉백 BG002"),          # → v_bg2
        Product(name="무드등 CT0229"),         # → v_ct (긴 무드등 아님)
    ]
    t4, n4 = _rule_scope(led4, disc4)
    v4 = [sorted(v for o in tp.options for v in o.vendor_item_ids) for tp in t4]
    assert v4[0] == ["v_st"], f"차량용청소기 모델코드 타이브레이커 실패: {v4[0]}"
    assert v4[1] == ["v_bg1"], f"보냉백 BG001 실패: {v4[1]}"
    assert v4[2] == ["v_bg2"], f"보냉백 BG002 실패: {v4[2]}"
    assert v4[3] == ["v_ct"], f"무드등 CT0229 실패: {v4[3]}"
    assert n4 == 4, f"모델코드 매칭 수 {n4} (기대 4)"
    # 동일 코드 중복 리스팅(같은 코드 2개)은 코드로도 못 가름 → 미매칭 유지(오매칭 방지)
    # 판매중지 제외(소유자 2026-09-29): 같은 이름·코드 중복 리스팅 중 판매중지(재등록 죽은 것)를 빼고 live 유일→매칭.
    disc5 = [disc("트렁크정리함 YG0204", "v_live", sale_status="부분판매중"),
             disc("트렁크정리함 YG0204", "v_dead", sale_status="판매중지")]
    t5, _ = _rule_scope([Product(name="트렁크정리함 YG0204")], disc5)
    assert [v for o in t5[0].options for v in o.vendor_item_ids] == ["v_live"], "판매중지 제외 후 live 매칭 실패"
    # 같은 이름 별도 상품(둘 다 live·다른 vid/가격): 대장 한 줄 → 둘 다 별도 블록으로(옵션 분리) 병합(소유자 2026-09-29)
    disc5b = [disc("기저귀가방 CL01", "v_a", sale_status="판매중"),
              disc("기저귀가방 CL01", "v_b", sale_status="부분판매중")]
    t5b, n5b = _rule_scope([Product(name="기저귀가방 CL01")], disc5b)
    v5b = sorted(v for o in t5b[0].options for v in o.vendor_item_ids)
    assert v5b == ["v_a", "v_b"], f"같은 이름 별도 상품 둘 다 추적 실패: {v5b}"
    assert len(t5b[0].options) == 2, "옵션 2개(별도 블록용)로 병합 안 됨"
    assert len({o.label for o in t5b[0].options}) == 2, "병합 옵션 라벨이 안 갈림(블록명 충돌)"
    _ok("모델코드+판매중지제외+같은이름별도상품: 코드로 확정·live 유일→매칭·둘 다 live=별도 블록 병합")
    # 원인②(2026-09-29): 대장 본문에 정체성 토큰이 있으면 본문 우선(괄호=색상/옵션/메모는 무시),
    # 본문이 코드뿐이면 괄호(노출제목)로 폴백 — 담당자 대장 본문명을 최대한 존중.
    disc6 = [
        disc("신형타프 R008", "v_tarp"),
        disc("문어발선풍기 M10", "v_fan"),
        disc("웰빙곳간 프리미엄 무선 안마기 대형 HB100", "v_massage"),   # 본문 코드뿐 대장의 괄호=이 노출제목
    ]
    led6 = [
        Product(name="신형타프 R008 (블랙)"),         # 괄호=색상 → 본문 '신형타프 R008' 로 매칭
        Product(name="문어발선풍기m10 (대체요망)"),    # 괄호=메모 → 본문으로 매칭
        Product(name="HB100 (웰빙곳간 프리미엄 무선 안마기 대형)"),  # 본문 코드뿐 → 괄호(노출제목) 폴백
    ]
    t6, n6 = _rule_scope(led6, disc6)
    v6 = [sorted(v for o in tp.options for v in o.vendor_item_ids) for tp in t6]
    assert v6[0] == ["v_tarp"], f"신형타프(블랙) 본문 매칭 실패: {v6[0]}"
    assert v6[1] == ["v_fan"], f"문어발선풍기(대체요망) 본문 매칭 실패: {v6[1]}"
    assert v6[2] == ["v_massage"], f"괄호 노출제목 폴백 매칭 실패: {v6[2]}"
    assert n6 == 3, f"원인② 매칭 수 {n6} (기대 3)"
    _ok("원인②: 괄호=색상/메모면 본문명으로 매칭·본문이 코드뿐이면 괄호(노출제목) 폴백")
    # 색상별 대장 줄 분리(소유자 2026-09-29): 대장 (블랙)/(베이지) 2줄 → 쿠팡 1상품의 색상 옵션(vid)별 별도 블록.
    disc_c = [Product(name="신형타프 R008", title="신형타프 R008", kind=config.KIND_CONTRACT,
                      options=[Option("블랙 Free", ["v_black"], []), Option("베이지 Free", ["v_beige"], [])])]
    tc, nc = _rule_scope([Product(name="신형타프 R008 (블랙)"), Product(name="신형타프 R008 (베이지)")], disc_c)
    vc = {tp.name: sorted(v for o in tp.options for v in o.vendor_item_ids) for tp in tc}
    assert vc.get("신형타프 R008 (블랙 Free)") == ["v_black"], f"블랙 색상분리 실패: {vc}"
    assert vc.get("신형타프 R008 (베이지 Free)") == ["v_beige"], f"베이지 색상분리 실패: {vc}"
    assert nc == 2, f"색상분리 매칭 수 {nc} (기대 2)"
    # #2 없는 색상(초록)=미매칭(오매칭 방지). #3 단일 괄호(메모)·색상 지정 없는 줄은 기존 전체 매칭 유지(원인② 위에서 확인).
    tc2, nc2 = _rule_scope([Product(name="신형타프 R008 (블랙)"), Product(name="신형타프 R008 (초록)")], disc_c)
    green = next(tp for tp in tc2 if "초록" in tp.name)
    assert not [v for o in green.options for v in o.vendor_item_ids] and nc2 == 1, "없는 색상(초록)은 미매칭이어야(오매칭 방지)"
    _ok("색상별 대장 줄 → 색상 옵션(vid)별 별도 블록(계정목록 별도 줄)·없는 색상=미매칭·메모 괄호 불변")


def t1_ai_match_d009():
    print("[36] AI 중심 매칭 + VID 고정(D-009) — 의미 매칭·색상 필터·고정·실패 대체·충돌·동명 병합")
    import json as _json
    from coupang_analytics import product_match_ai as PMA
    from coupang_analytics.input_list import Option, Product
    from coupang_analytics.match_anchor import load_anchors, save_anchors
    from coupang_analytics.product_match import build_tracked

    def cand(title, opts, status="판매중"):
        return Product(name=title, title=title, kind=config.KIND_CONTRACT, sale_status=status,
                       options=[Option(lbl, [vid], []) for lbl, vid in opts])

    def vids(tp):
        return sorted(v for o in tp.options for v in o.vendor_item_ids)

    def run(ledger, disc, ask, anchors=None, vendor_ok=True):
        out = PMA.match_ledger(ledger, disc, anchors=anchors or {}, vendor_ok=vendor_ok, ask=ask, today="2026-10-09")
        tracked, n = build_tracked(ledger, PMA.resolved(out))
        return out, tracked, n

    calls = []

    def fake(answer):
        def ask(system, user):
            calls.append(user)
            return {"matches": answer}
        return ask

    def boom(system, user):
        calls.append(user)
        raise RuntimeError("가짜 AI 장애")

    # ① 실측(봄날 10/09): 대장 약칭 '크리스마스트리 R060 (골드)' ↔ WING 등록명 '크리스마스 미니트리'(골드/실버 옵션)
    #    글자 규칙은 못 잡음 → AI 가 고르고, 색상 필터로 골드 옵션만(실버 섞임 금지).
    disc = [cand("크리스마스 미니트리", [("골드 Free", "v_g"), ("실버 Free", "v_s")]),
            cand("크리스마스풍선세트 (골드)", [("1세트 골드세트", "v_bal")])]
    led = [Product(name="크리스마스 풍선세트 (골드)"), Product(name="크리스마스트리 R060 (골드)")]
    out, t, n = run(led, disc, fake([{"line": 1, "pick": "C0", "confidence": "medium", "reason": "트리"}]))
    assert vids(t[1]) == ["v_g"], f"트리 줄은 골드 옵션만이어야: {vids(t[1])}"
    assert vids(t[0]) == ["v_bal"] and out.picks[0].how == "exact", "풍선세트 = 정확일치(AI 불필요)"
    assert t[1].ledger_name == "크리스마스트리 R060 (골드)" and n == 2, "대장명 이월·매칭 수"
    assert set(out.anchors) == {"크리스마스 풍선세트 (골드)", "크리스마스트리 R060 (골드)"}, "정확·medium 은 고정"
    assert "C1" not in calls[-1] or "L0." not in calls[-1], "정확일치 줄/후보는 AI 질문에서 빠져야"
    _ok("의미 매칭(약칭↔등록명)·색상 필터(골드만)·정확일치는 AI 없이·대장명 이월·고정 저장")

    # ② 고정: 다음 날 AI 가 죽어도 같은 VID(호출 0) / 상품조회 실패일=스냅샷 유지 / VID 사라짐=재매칭
    anchors = out.anchors
    calls.clear()
    _o2, t2, _ = run(led, disc, boom, anchors=anchors)
    assert vids(t2[1]) == ["v_g"] and vids(t2[0]) == ["v_bal"] and not calls, "고정이면 AI 호출 없이 같은 VID"
    _o3, t3, _ = run(led, [], boom, anchors=anchors, vendor_ok=False)
    assert vids(t3[1]) == ["v_g"], f"상품조회 실패일에도 고정 VID 유지(스냅샷): {vids(t3[1])}"
    disc_new = [cand("크리스마스 미니트리 NEW", [("골드 Free", "v_g2")]), disc[1]]
    o4, t4, _ = run(led, disc_new, fake([{"line": 1, "pick": "C0", "confidence": "high", "reason": "재등록"}]),
                    anchors=anchors)
    assert vids(t4[1]) == ["v_g2"] and any("사라짐" in x for x in o4.notes), "고정 VID 가 사라지면 다시 매칭"
    _ok("고정: AI 장애에도 같은 VID·상품조회 실패일 스냅샷 유지·VID 사라지면 재매칭")

    # ③ AI 실패 → 글자 규칙 결과로 대체(고정 안 함) / null=미매칭 / low=매칭하되 고정 안 함
    led5 = [Product(name="헬스매트 HM001"), Product(name="접이식 정리함 JK0026")]
    disc5 = [cand("헬스매트 HM001 대형", [("", "v_mat")]), cand("수납 바구니", [("", "v_box")])]
    o5, t5, _ = run(led5, disc5, boom)
    assert vids(t5[0]) == ["v_mat"] and o5.picks[0].how == "rule" and not o5.anchors, "AI 실패 = 규칙 대체·고정 안 함"
    assert any("AI 매칭 실패" in x for x in o5.notes), "AI 실패는 로그로 명시"
    o6, t6, _ = run(led5, disc5, fake([{"line": 0, "pick": "C0", "confidence": "low"}, {"line": 1, "pick": None}]))
    assert vids(t6[0]) == ["v_mat"] and not o6.anchors, "low = 매칭하되 고정 안 함(다음 날 재판단)"
    assert vids(t6[1]) == [], "null = 미매칭(VID 없음 → 블록 미생성 D-008)"
    _ok("AI 실패=규칙 대체(고정 안 함)·null=미매칭·낮은 확신=고정 안 함")

    # ④ 충돌: 색상 다른 같은 상품군은 한 상품 공유 허용, 다른 상품 두 줄이 같은 후보 → 하나만
    disc7 = [cand("신형타프", [("블랙 Free", "v_b"), ("베이지 Free", "v_e")]), cand("기타", [("", "v_x")])]
    led7 = [Product(name="신형타프 R008 (블랙)"), Product(name="신형타프 R008 (베이지)"), Product(name="캠핑의자 CH01")]
    ans = [{"line": 0, "pick": "C0", "confidence": "high"}, {"line": 1, "pick": "C0", "confidence": "high"},
           {"line": 2, "pick": "C0", "confidence": "low"}]
    o7, t7, _ = run(led7, disc7, fake(ans))
    assert vids(t7[0]) == ["v_b"] and vids(t7[1]) == ["v_e"], f"색상 줄은 같은 상품 공유·색상별 옵션: {vids(t7[0])} {vids(t7[1])}"
    assert vids(t7[2]) == [] and any("먼저 차지" in x for x in o7.notes), "다른 상품 줄의 중복 선택은 미매칭+경고"
    _ok("색상 줄은 한 상품 공유(색상별 옵션)·다른 상품 중복 선택=미매칭+경고")

    # ⑤ 동명 병합 유지(2026-09-29): 같은 등록명 판매중 리스팅은 함께(별도 블록) · 판매중지 리스팅은 제외
    disc8 = [cand("팔찌경보기 JN104", [("1개", "v_1")]), cand("팔찌경보기 JN104", [("1개", "v_2")]),
             cand("팔찌경보기 JN104", [("1개", "v_dead")], status="판매중지")]
    _o8, t8, _ = run([Product(name="팔찌경보기 JN104")], disc8, boom)
    assert vids(t8[0]) == ["v_1", "v_2"], f"같은 이름 판매중 리스팅 함께·판매중지 제외: {vids(t8[0])}"
    _ok("동명 판매중 리스팅 함께 추적(별도 블록)·판매중지 리스팅 제외")

    # ⑥ 큰 계정(후보 > 30): 줄마다 추린 후보에 진짜 상품이 들어가야 + 응답 방어(범위 밖·형식 오류 무시)
    big = [cand(f"무관 상품 {i:03d}", [("", f"v{i}")]) for i in range(200)] + [cand("디프 고주파마사지기 DYM046", [("", "v_dym")])]
    calls.clear()
    _o9, t9, _ = run([Product(name="EMS고주파마시지기 DYM046")], big,
                     fake([{"line": 0, "pick": "C200", "confidence": "high"}, {"line": 9, "pick": "C1"}, "x"]))
    n_cands = sum(1 for ln in calls[-1].splitlines() if ln.startswith("C"))
    assert vids(t9[0]) == ["v_dym"] and "C200." in calls[-1] and n_cands <= PMA.SHORTLIST_K, \
        f"후보 추리기에 진짜 상품 포함·후보 수 제한({n_cands})"
    assert PMA.parse_response({"matches": [{"line": "L0", "pick": "C999"}, {"line": 0, "pick": "zz"}]}, [0], [1]) == {}
    _ok("큰 계정 후보 추리기(진짜 상품 포함·15개 이내)·잘못된 AI 응답 방어")

    # ⑧ 소유자 2026-10-09 "첫째 상품명 동일, 둘째 글자보다 문구 전체의 의미"
    #  (a) 상품명 동일 = AI 없이 확정 — 대장 본문/괄호가 쿠팡 '노출명'과 같아도(등록명이 달라도) 동일로 본다
    disc10 = [cand("내부등록명 A", [("", "v_a")]), cand("헬스 장갑", [("", "v_g")])]
    calls.clear()
    o10 = PMA.match_ledger([Product(name="HM001 (디프 두꺼운 헬스매트)")], disc10, anchors={}, vendor_ok=True,
                           ask=boom, expo={"v_a": "디프 두꺼운 헬스매트"}, today="2026-10-09")
    assert o10.picks[0].how == "exact" and o10.picks[0].di == 0 and not calls, "괄호 속 이름=노출명 → 상품명 동일(AI 없음)"
    #      색상만 다른 줄(본문=등록명)은 둘 다 상품명 동일로 같은 상품 공유(실측 휴라엘 신형타프 블랙/베이지) → 색상별 옵션
    taf = [cand("신형타프 R008", [("블랙 Free", "v_bk"), ("베이지 Free", "v_be")])]
    o10b, t10b, _ = run([Product(name="신형타프 R008 (블랙 Free)"), Product(name="신형타프 R008 (베이지 Free)")], taf, boom)
    assert [o10b.picks[i].how for i in (0, 1)] == ["exact", "exact"] and vids(t10b[1]) == ["v_be"] and len(o10b.anchors) == 2, \
        "색상 줄 둘 다 상품명 동일·고정·색상 옵션"
    #  (b) 의미 매칭 프롬프트: 글자 규칙 결과는 AI 에 보여 주지 않음 + '의미' 판단 규칙이 들어 있음
    calls.clear()
    run([Product(name="목견인기")], [cand("의료용 경추 거북목 교정기 견인기", [("", "v_n")]), cand("목베개", [("", "v_p")])],
        fake([{"line": 0, "pick": "C0", "confidence": "medium"}]))
    assert "규칙 후보" not in calls[-1] and "문구 전체의 의미" in PMA.MATCH_SYSTEM and "상품명이 같은지 먼저" in PMA.MATCH_SYSTEM
    #  (c) 후보가 많은 계정은 '의미'(임베딩)로 추림 — 글자가 하나도 안 겹치는 같은 상품도 후보에 들어가야
    many = [cand(f"무관 상품 {i:03d}", [("", f"w{i}")]) for i in range(200)] + [cand("의료용 경추 넥 스트레쳐", [("", "w_neck")])]

    def fake_embed(texts):
        return [[1.0, 0.0] if ("목견인기" in t or "넥 스트레쳐" in t) else [0.0, 1.0] for t in texts]
    calls.clear()
    o11 = PMA.match_ledger([Product(name="목견인기")], many, anchors={}, vendor_ok=True, today="2026-10-09",
                           ask=fake([{"line": 0, "pick": "C200", "confidence": "medium"}]), embed=fake_embed)
    assert "C200." in calls[-1] and o11.picks[0].di == 200, "의미 추리기가 글자 안 겹치는 같은 상품을 후보에 넣어야"
    calls.clear()
    o12 = PMA.match_ledger([Product(name="목견인기")], many, anchors={}, vendor_ok=True, today="2026-10-09",
                           ask=fake([]), embed=lambda t: (_ for _ in ()).throw(RuntimeError("임베딩 장애")))
    assert any("의미 추리기(임베딩) 실패" in x for x in o12.notes) and calls, "임베딩 장애 = 글자 추리기로 계속(로그)"
    _ok("상품명 동일(등록명·노출명·괄호·본문)=AI 없이·프롬프트=의미 우선·규칙 결과 비표시·큰 계정 의미 추리기·임베딩 장애 대체")

    # ⑦ 고정 파일: 계정별 저장·다른 계정 보존·손상 파일 감지
    d = Path(tempfile.mkdtemp())
    f = d / "_매칭고정.json"
    save_anchors("acc1", {"a": {"vids": ["v1"]}}, f)
    save_anchors("acc2", {"b": {"vids": ["v2"]}}, f)
    assert load_anchors("acc1", f) == {"a": {"vids": ["v1"]}} and load_anchors("acc2", f)["b"]["vids"] == ["v2"]
    f.write_text("{깨짐", encoding="utf-8")
    try:
        load_anchors("acc1", f)
        raise AssertionError("손상 파일을 조용히 넘김")
    except Exception as exc:
        assert exc.__class__.__name__ == "AnchorFileError", exc
    save_anchors("acc1", {"a": {"vids": ["v1"]}}, f)
    assert _json.loads(f.read_text(encoding="utf-8")) == {"acc1": {"a": {"vids": ["v1"]}}}
    _ok("고정 파일: 계정별 저장·다른 계정 보존·손상 감지 후 재생성")


def t1_login_pw_candidates():
    print("[37] 대장 비번 후보 로그인(D-012) — 거부되면 다른 줄 값으로 1회 더·후보 1개면 재시도 없음·최대 2개")
    from coupang_analytics import pipeline_sales as PS
    from coupang_analytics.input_list import Account
    acc = Account("dalbong", "대표", "DW커머스", [])
    assert PS._pw_list("x") == ["x"] and PS._pw_list(None) == [None] and PS._pw_list(["a", "b", "c"]) == ["a", "b"]
    tried, logs = [], []

    class _Page:
        def wait_for_timeout(self, ms): pass

    class _B:
        page = _Page()
        def goto(self, url): pass

    def fake_ensure(b, a, pw, log, login=True, semi=False, wait_otp=False):
        tried.append(pw)
        if pw != "NEW":
            raise PS.LoginCredentialError()
        return True

    def fake_fresh(b, a, pw, log, unattended, wait_otp=False):
        return fake_ensure(b, a, pw, log)
    old = PS._ensure_login, PS._fresh_login
    try:
        PS._ensure_login, PS._fresh_login = fake_ensure, fake_fresh
        assert PS._login_with_candidates(_B(), acc, ["OLD", "NEW"], logs.append, login=True, semi=False) is True
        assert tried == ["OLD", "NEW"] and any("2번째 비밀번호 값으로 로그인 성공" in x for x in logs), (tried, logs)
        tried.clear()
        try:
            PS._login_with_candidates(_B(), acc, ["OLD"], logs.append, login=True, semi=False)
            raise AssertionError("후보 1개 거부는 그대로 실패해야")
        except PS.LoginCredentialError:
            pass
        assert tried == ["OLD"], "후보 1개면 재시도 없음(잠금 방지)"
        tried.clear()
        try:
            PS._login_with_candidates(_B(), acc, ["X1", "X2"], logs.append, login=True, semi=False)
            raise AssertionError("모두 거부면 실패")
        except PS.LoginCredentialError:
            pass
        assert tried == ["X1", "X2"], "후보 2개 모두 거부 = 2회만 제출"
        tried.clear()   # D-123: 정산·전환자 확인도 앱 ①처럼 앞뒤 공백 떼고 입력(원장 원문 공백 → 정산만 거부된 실측 dalbong1849)
        assert PS._login_with_candidates(_B(), acc, [" OLD ", "NEW  "], logs.append, login=True, semi=False) is True
        assert tried == ["OLD", "NEW"], f"앞뒤 공백 떼고 입력: {tried}"
        tried.clear()
        assert PS._login_with_candidates(_B(), acc, ["NEW", " NEW "], logs.append, login=True, semi=False) is True
        assert tried == ["NEW"], f"공백만 다른 같은 값 = 한 번만: {tried}"
    finally:
        PS._ensure_login, PS._fresh_login = old
    _ok("거부 시 다른 줄 값으로 1회 더·성공 로그·후보 1개=재시도 없음·모두 거부=최대 2회 후 실패")


def t1_exposed_name_current():
    print("[38] 상품명 현행화(D-013·D-015) — 결과 블록=노출상품명·같은 VID 개명 이력 승계·③검색 노출명 현행화 + 시트 1행 순위 안내 + 날짜 지정")
    from coupang_analytics.input_list import Option, Product
    from coupang_analytics.pipeline_process import _block_names
    BIZ = "현행화"
    wb = OutputWorkbook.empty()
    wb.ensure_product_block(BIZ, "기저귀가방 CHMM01", config.KIND_CONTRACT, ["kw"], registered="기저귀가방 CHMM01")
    wb.set_product_vids(BIZ, "기저귀가방 CHMM01", ["v1"])
    wb.ensure_date(BIZ, "2026-10-08")
    wb.set_product_metric(BIZ, "기저귀가방 CHMM01", config.M_SALES, "2026-10-08", 7)
    p = Product(name="기저귀가방 CHMM01", options=[Option("", ["v1"])], exposed_name="기저귀가방 출산선물 캔버스 백")
    logs: list = []
    assert _block_names(wb, BIZ, p, "기저귀가방 CHMM01", p.options, False, logs.append) == ["기저귀가방 출산선물 캔버스 백"]
    assert wb.products_of(BIZ) == ["기저귀가방 출산선물 캔버스 백"] and any("현행화" in x for x in logs), "같은 VID 블록 이름 교체"
    assert wb.product_vids(BIZ, "기저귀가방 출산선물 캔버스 백") == ["v1"], "VID 유지"
    # 검색용으로 노출명을 또 바꿈(같은 VID) → 다시 현행화
    p.exposed_name = "아기 기저귀가방 백팩 대용량"
    assert _block_names(wb, BIZ, p, "기저귀가방 CHMM01", p.options, False, logs.append) == ["아기 기저귀가방 백팩 대용량"]
    # 오늘 노출명을 모름 → 기존 이름 유지(등록명으로 되돌리지 않음)
    p.exposed_name = ""
    assert _block_names(wb, BIZ, p, "기저귀가방 CHMM01", p.options, False, logs.append) == ["아기 기저귀가방 백팩 대용량"]
    # 등록상품명 자체가 바뀌고 노출명 모름 → 새 등록상품명(기존 핀 동작)
    assert _block_names(wb, BIZ, p, "기저귀가방 CHMM02", p.options, False, logs.append) == ["기저귀가방 CHMM02"]
    # 다른 상품 블록이 이미 그 이름 → 바꾸지 않고 경고(병합 방지)
    wb.ensure_product_block(BIZ, "다른상품", config.KIND_CONTRACT, [], registered="다른상품")
    wb.set_product_vids(BIZ, "다른상품", ["v9"])
    p.exposed_name = "다른상품"
    assert _block_names(wb, BIZ, p, "기저귀가방 CHMM02", p.options, False, logs.append) == ["기저귀가방 CHMM02"]
    assert any("이미 다른 상품" in x for x in logs)
    # 다중옵션: 옵션별로 노출명 + 라벨
    q = Product(name="신형타프 R008", options=[Option("블랙 Free", ["b1"]), Option("베이지 Free", ["b2"])],
                exposed_name="캠핑 타프 그늘막")
    assert _block_names(wb, BIZ, q, "신형타프 R008", q.options, True, logs.append) ==         ["캠핑 타프 그늘막 (블랙 Free)", "캠핑 타프 그늘막 (베이지 Free)"]
    # 이력 보존: 이름이 여러 번 바뀌어도 10/08 판매 값 그대로(apply_style 렌더 후 재로드까지)
    d = Path(tempfile.mkdtemp())
    wb.apply_style()
    wb.save(d / "m.xlsx")
    wb2 = OutputWorkbook.load(d / "m.xlsx")
    assert "기저귀가방 CHMM02" in wb2.products_of(BIZ) and wb2.product_vids(BIZ, "기저귀가방 CHMM02") == ["v1"]
    ws = wb2.wb[BIZ]
    srow = wb2._metric_row[(BIZ, "기저귀가방 CHMM02", config.M_SALES)]
    assert 7 in [ws.cell(srow, c).value for c in range(8, ws.max_column + 1)], "개명 여러 번 뒤에도 10/08 판매 이력 유지"
    assert ws.cell(1, 8).value == config.RANK_NOTE_TEXT, f"1행 H열 순위 안내: {ws.cell(1, 8).value!r}"
    assert ws.cell(1, 8).font.b and str(ws.cell(1, 8).font.color.rgb).endswith(config.RANK_NOTE_COLOR), "파랑 굵게"
    assert "옵션 상품과 판매중지건은 노출순위를 조사 안함" in config.RANK_NOTE_TEXT
    # ③순위 검색결과 노출명으로 그날 현행화(①판매분석에 없던 상품) — 제목=첫 콤마 앞·옵션 블록 라벨 유지·충돌 경고
    from coupang_analytics.product_naming import rename_to_exposed, serp_title
    assert serp_title("디프 캠핑 타프  대형, 블랙, Free") == "디프 캠핑 타프 대형"
    wb3 = OutputWorkbook.empty()
    for nm, vid in (("신형타프 R008 (블랙 Free)", "b1"), ("신형타프 R008 (베이지 Free)", "b2")):
        wb3.ensure_product_block(BIZ, nm, config.KIND_CONTRACT, ["kw"] if vid == "b1" else [], registered="신형타프 R008")
        wb3.set_product_vids(BIZ, nm, [vid])
    lg3: list = []
    new = rename_to_exposed(wb3, BIZ, "신형타프 R008 (블랙 Free)", "캠핑 타프 그늘막, 블랙, Free", lg3.append)
    assert new == "캠핑 타프 그늘막 (블랙 Free)" and sorted(wb3.products_of(BIZ)) ==         ["캠핑 타프 그늘막 (베이지 Free)", "캠핑 타프 그늘막 (블랙 Free)"], wb3.products_of(BIZ)
    assert wb3.product_keywords(BIZ, new) == ["kw"] and wb3.product_vids(BIZ, "캠핑 타프 그늘막 (베이지 Free)") == ["b2"]
    wb3.ensure_product_block(BIZ, "단일상품", config.KIND_CONTRACT, ["k"], registered="단일상품")
    wb3.set_product_vids(BIZ, "단일상품", ["s1"])
    assert rename_to_exposed(wb3, BIZ, "단일상품", "단일상품 검색용 새이름, 1개", lg3.append) == "단일상품 검색용 새이름"
    wb3.ensure_product_block(BIZ, "다른것", config.KIND_CONTRACT, ["k"], registered="다른것")
    wb3.set_product_vids(BIZ, "다른것", ["o1"])
    assert rename_to_exposed(wb3, BIZ, "다른것", "단일상품 검색용 새이름", lg3.append) == "다른것" and         any("현행화 못 함" in x for x in lg3), "다른 상품 이름과 충돌 = 바꾸지 않고 경고"
    _ok("노출명 블록·같은 VID 개명 이력 승계·등록명 바뀌면 갱신·이름 충돌 경고·다중옵션 라벨·③검색 노출명 현행화·1행 순위 안내(파랑 굵게)")
    # 날짜 지정(2026-10-10): ③순위는 지정 칸에 기록(최신 칸 아님)·칸이 없으면 추가
    from coupang_analytics.pipeline_ranks import _rank_date
    wb4 = OutputWorkbook.empty()
    wb4.ensure_product_block(BIZ, "상품", config.KIND_CONTRACT, ["k"], registered="상품")
    wb4.ensure_date(BIZ, "10.09")                               # ①이 만드는 칸 이름 = '월.일'
    wb4.ensure_date(BIZ, "10.10")
    assert _rank_date(wb4, BIZ, None) == wb4.latest_date(BIZ) == "10.10", "지정 없으면 최신 칸(기존)"
    assert _rank_date(wb4, BIZ, "2026-10-09") == "10.09", "지정하면 그 칸(ISO 로 넘어와도 ①과 같은 '월.일' 칸)"
    assert list(wb4._date_col[BIZ]) == ["10.09", "10.10"], "ISO 이름의 별도 칸을 만들지 않음"
    wb4.set_keyword_rank(BIZ, "상품", "k", "10.09", 5)
    assert wb4.is_rank_filled(BIZ, "상품", "k", "10.09") and not wb4.is_rank_filled(BIZ, "상품", "k", "10.10")
    # 판매수집 완료 표시 = 칸별 이력: 10.09 수집 → 10.10 수집 → 10.09 지정 실행 시 '이미 수집'으로 건너뜀
    wb4.mark_sales_collected("acc", "2026-10-09")
    wb4.mark_sales_collected("acc", "2026-10-10")
    assert wb4.has_sales("acc", "2026-10-09") and wb4.has_sales("acc", "2026-10-10") and not wb4.has_sales("acc", "2026-10-08")
    wb4.mark_sales_collected("acc", "2026-10-08")              # 옛 칸을 나중에 채워도 '판매수집일'은 최신 유지
    assert wb4.sales_collected_on("acc") == "2026-10-10" and wb4.has_sales("acc", "2026-10-08")
    assert wb4.clear_sales_stamps() == 1 and not wb4.has_sales("acc", "2026-10-09"), "다시 수집=이력까지 해제"
    _ok("날짜 지정: ③순위=지정 칸(최신 칸 아님)·채워진 칸 판정·판매수집 완료=칸별 이력(빈 칸만 채움)")


def t1_vid_source_option_split():
    print("[12] VID 출처=이름칸 + 옵션 분리 블록 + 마이그레이션 (workbook, 실제 xlsx I/O)")
    d = Path(tempfile.mkdtemp())
    biz = "옵션가게"
    base = "캠핑 타프 그늘막"
    rep, sec = base, f"{base} (그레이)"
    wb = OutputWorkbook.empty()
    # 대표(첫 옵션)=키워드+순위행 / 2차 옵션=판매정보만(rank_rows=False)·등록상품명 기준명 공유
    wb.ensure_product_block(biz, rep, config.KIND_CONTRACT, ["타프"], rank_rows=True, registered=base)
    wb.set_product_vids(biz, rep, ["v_beige"])
    wb.ensure_product_block(biz, sec, config.KIND_CONTRACT, [], rank_rows=False, registered=base)
    wb.set_product_vids(biz, sec, ["v_gray"])
    assert wb.has_keyword_section(biz, rep), "대표 블록에 키워드 구역 없음"
    assert not wb.has_keyword_section(biz, sec), "2차 옵션 블록에 키워드 구역이 생김(순위행 없어야)"
    # ③ 리스팅 순위 매칭 = 같은 등록상품명 두 블록의 vid 합집합
    assert sorted(wb.sibling_vids(biz, rep)) == ["v_beige", "v_gray"], f"sibling_vids 합집합 오류: {wb.sibling_vids(biz, rep)}"
    assert sorted(wb.sibling_vids(biz, sec)) == ["v_beige", "v_gray"], "2차 블록 sibling_vids 오류"
    # vid 출처(A안·레이아웃 v4)=숨김 메타시트 3열 → 저장·재로드 왕복 복원
    path = d / "옵션.xlsx"
    wb.apply_style(); wb.save(path)
    meta = openpyxl.load_workbook(path)["_상품ID"]
    col3 = {meta.cell(r, 3).value for r in range(2, meta.max_row + 1) if meta.cell(r, 3).value}
    assert col3 == {"v_beige", "v_gray"}, f"숨김시트 3열 vid 저장 실패(vid 출처): {col3}"
    wb2 = OutputWorkbook.load(path)
    assert wb2.product_vids(biz, rep) == ["v_beige"], f"대표 vid 메타 복원 실패: {wb2.product_vids(biz, rep)}"
    assert wb2.product_vids(biz, sec) == ["v_gray"], "2차 vid 메타 복원 실패"
    assert sorted(wb2.sibling_vids(biz, rep)) == ["v_beige", "v_gray"], "재로드 후 sibling_vids 오류"
    _ok("옵션 분리(대표=키워드+순위·2차=판매정보만)·sibling_vids 합집합·vid 출처=메타 col3 저장·재로드 왕복")
    # 마이그레이션: 옛 블록(옛 이름·전 옵션 vid·키워드·과거 순위) → 대표 등록상품명으로 정규화(이력 승계)
    wb3 = OutputWorkbook.empty()
    old = "옛노출명 캠핑타프"
    wb3.ensure_product_block(biz, old, config.KIND_CONTRACT, ["타프", "그늘막"], registered=base)
    wb3.set_product_vids(biz, old, ["v_beige", "v_gray"])
    wb3.set_keyword_rank(biz, old, "타프", "09.01", 5)          # 과거 이력
    assert wb3.set_display_name(biz, old, base), "마이그레이션 리네임 실패"
    assert wb3.product_vids(biz, base) == ["v_beige", "v_gray"], f"리네임 후 vid 이동 실패: {wb3.product_vids(biz, base)}"
    assert wb3.product_keywords(biz, base) == ["타프", "그늘막"], "리네임에 키워드(이력) 보존 실패"
    assert old not in wb3.products_of(biz), "옛 블록명 잔존(중복)"
    p2 = d / "마이그.xlsx"; wb3.apply_style(); wb3.save(p2)
    wb4 = OutputWorkbook.load(p2)
    assert wb4.product_vids(biz, base) == ["v_beige", "v_gray"], "재로드 후 이관 vid 유실"
    _ok("마이그레이션: 옛 블록 → 등록상품명 정규화(vid·키워드·과거 순위 승계)·재로드 보존")
    # 단일 블록 삭제(vid 변경 시 이전 데이터 리셋용) — 대상만 삭제·나머지 블록 온전·재로드 보존
    wb5 = OutputWorkbook.empty()
    bz2 = "리셋가게"
    for nm, vid in [("유지품", "K1"), ("삭제품", "K2")]:
        wb5.ensure_product_block(bz2, nm, config.KIND_CONTRACT, ["kw"], registered=nm)
        wb5.set_product_vids(bz2, nm, [vid])
        wb5.set_keyword_rank(bz2, nm, "kw", "09.01", 4)
    assert wb5.blocks_with_registered_name(bz2, "삭제품") == ["삭제품"], "등록명 매칭 조회 오류"
    assert wb5.delete_product_block(bz2, "삭제품"), "블록 삭제 실패"
    assert "삭제품" not in wb5.products_of(bz2), "삭제 블록 잔존"
    assert wb5.product_vids(bz2, "삭제품") == [], "삭제 블록 vid 잔존(메타)"
    assert "유지품" in wb5.products_of(bz2) and wb5.product_vids(bz2, "유지품") == ["K1"], "다른 블록 손상"
    p3 = d / "리셋.xlsx"; wb5.apply_style(); wb5.save(p3)
    wb6 = OutputWorkbook.load(p3)
    assert wb6.products_of(bz2) == ["유지품"] and wb6.product_vids(bz2, "유지품") == ["K1"], "재로드 후 삭제/유지 불일치"
    _ok("단일 블록 삭제(delete_product_block): 대상만 제거·나머지 온전·메타 정리·재로드 보존")
    # ── 같은 등록상품명(기본+옵션) 블록 인접 정렬(분산 치유·소유자 2026-09-25) ──
    # 옵션이 나중에 발견돼 시트 끝에 붙어 형제와 분산된 마스터를 apply_style 이 형제끼리 인접하게 재배치(값 무손실).
    from coupang_analytics.workbook import _norm, _key, _unmerge_all
    bz3 = "정렬가게"
    wbR = OutputWorkbook.empty()
    wbR.ensure_product_block(bz3, "도마 (대)", config.KIND_CONTRACT, ["도마kw"], registered="도마"); wbR.set_product_vids(bz3, "도마 (대)", ["D1"])
    wbR.ensure_product_block(bz3, "비누", config.KIND_PERSONAL, ["비누kw"], registered="비누"); wbR.set_product_vids(bz3, "비누", ["S1"])
    wbR.ensure_product_block(bz3, "도마 (소)", config.KIND_CONTRACT, ["소kw"], registered="도마"); wbR.set_product_vids(bz3, "도마 (소)", ["D2"])   # 뒤늦게 발견=끝에 붙음(분산)
    wbR.set_keyword_rank(bz3, "도마 (대)", "도마kw", "09.25", 7)
    wbR.set_keyword_rank(bz3, "도마 (소)", "소kw", "09.25", 9)
    wbR.set_product_metric(bz3, "비누", config.M_SALES, "09.25", 222)
    pR = d / "정렬.xlsx"; wbR.apply_style(); wbR.save(pR)
    wbR2 = OutputWorkbook.load(pR)
    wsR = wbR2.wb[bz3]
    order = [_key(wsR.cell(r, 3).value) for r in range(1, wsR.max_row + 1) if _norm(wsR.cell(r, 7).value) == "날짜"]
    assert order == ["도마 (대)", "도마 (소)", "비누"], f"형제 블록 인접 정렬 실패(분산): {order}"
    assert wbR2.product_keywords(bz3, "도마 (소)") == ["소kw"], "재배치 후 키워드 유실"
    assert sorted(wbR2.sibling_vids(bz3, "도마 (대)")) == ["D1", "D2"], "재배치 후 sibling_vids 오류"
    _rr = wbR2._kw_row[(bz3, "도마 (소)", "소kw")]; _cc = wbR2._date_col[bz3]["09.25"]
    assert wsR.cell(_rr, _cc).value == "9위", "재배치 후 순위값 유실"
    _mr = wbR2._metric_row[(bz3, "비누", config.M_SALES)]
    assert wsR.cell(_mr, _cc).value == 222, "재배치 후 지표값 유실"
    _ok("형제(같은 등록상품명) 블록 인접 정렬: 분산→인접 재배치·키워드/vid/순위/지표 값 무손실·재로드 보존")
    # ── 옛 마스터(v3) → v4 마이그레이션 무손실(치명적 회귀 방지·소유자 정밀분석 2026-09-25) ──
    # v3 포맷(vid=헤더 C셀 'VID :' 꼬리·판매방식=A열·키워드/소헤더=C열)을 openpyxl 로 직접 합성 → v4 로드+저장 후
    # 키워드·순위·vid·판매방식이 전부 보존돼야(실측: 수정 전엔 키워드·순위 전멸). 값 이동만·손실 0.
    import openpyxl as _op
    SEP = config.NAME_ID_SEP
    bz4 = "옛포맷가게"
    wbO = _op.Workbook(); wsO = wbO.active; wsO.title = bz4
    wsO.cell(1, 1, config.SELDOC_SHEET_TITLE)
    wsO.cell(3, 1, config.KIND_CONTRACT); wsO.cell(3, 3, f"상품X{SEP}\nVID : vidX"); wsO.cell(3, 7, "날짜"); wsO.cell(3, 8, "09.24")
    for j, m in enumerate(config.CONTRACT_METRICS):   # 지표행(값은 H열)
        wsO.cell(4 + j, 7, m)
    wsO.cell(4, 8, 100)                               # 판매량=100
    kh = 4 + len(config.CONTRACT_METRICS)
    wsO.cell(kh, 1, bz4); wsO.cell(kh, 3, "키워드"); wsO.cell(kh, 6, "검색량"); wsO.cell(kh, 7, "비고")   # 옛 소헤더(A=사업자·C='키워드')
    wsO.cell(kh + 1, 3, "베개커버"); wsO.cell(kh + 1, 7, config.M_RANK); wsO.cell(kh + 1, 8, "7위")       # 옛 키워드행(C=키워드명)
    wsO.cell(kh + 2, 3, "무형광 베개"); wsO.cell(kh + 2, 7, config.M_RANK); wsO.cell(kh + 2, 8, "12위")
    mO = wbO.create_sheet("_상품ID"); mO.cell(1, 1, "사업자"); mO.cell(1, 2, "상품명"); mO.cell(1, 6, "등록상품명")
    mO.cell(2, 1, bz4); mO.cell(2, 2, "상품X"); mO.cell(2, 6, "상품X")   # col3(vid)·col11(판매방식)=공란(옛)
    _pv3 = d / "옛포맷.xlsx"; wbO.save(_pv3)
    wv4 = OutputWorkbook.load(_pv3)                   # v4 코드로 로드
    assert wv4.product_keywords(bz4, "상품X") == ["베개커버", "무형광 베개"], f"로드 시 키워드 유실(동결 깨짐): {wv4.product_keywords(bz4, '상품X')}"
    wv4.apply_style(); _pv4 = d / "옛→v4.xlsx"; wv4.save(_pv4)
    wv5 = OutputWorkbook.load(_pv4)                   # 저장·재로드 후에도 무손실
    assert wv5.product_keywords(bz4, "상품X") == ["베개커버", "무형광 베개"], "v4 저장 후 키워드 유실"
    assert wv5.product_vids(bz4, "상품X") == ["vidX"], "옛 헤더꼬리 vid → 메타 col3 이관 실패"
    assert wv5.product_kind(bz4, "상품X") == config.KIND_CONTRACT, "옛 A열 판매방식 → 메타 col11 이관 실패"
    _wr = wv5._kw_row[(bz4, "상품X", "베개커버")]; _wc = wv5._date_col[bz4]["09.24"]
    assert wv5.wb[bz4].cell(_wr, _wc).value == "7위", "옛 순위값 유실"
    _mr2 = wv5._metric_row[(bz4, "상품X", config.M_SALES)]
    assert wv5.wb[bz4].cell(_mr2, _wc).value == 100, "옛 판매량 유실"
    # 키워드명이 실제로 A열(v4)로 이동했는지
    assert _norm(wv5.wb[bz4].cell(_wr, 1).value) == "베개커버" and not _norm(wv5.wb[bz4].cell(_wr, 3).value), "키워드 C→A 물리이전 실패"
    _ok("옛 마스터(v3)→v4 마이그레이션: 키워드·순위·vid·판매방식·판매량 전부 무손실(C→A 이전·헤더꼬리→메타)·재로드 보존")
    # ── 손상된 키워드 소헤더('키워드'@A 소실) 자가복원(2026-09-25 유실 사고 재발 방지) ──
    # 마이그레이션 누락 빌드가 저장한 손상 마스터 = 키워드행(M_RANK)은 있는데 소헤더 A='키워드'가 사라진 상태.
    # 그대로 apply_style 하면 키워드 구역을 못 찾아 키워드가 뭉개진다 → apply_style 이 소헤더를 자가복원해야.
    wbC = OutputWorkbook.empty(); bzC = "손상가게"
    wbC.ensure_product_block(bzC, "베개", config.KIND_CONTRACT, ["베개커버", "무형광베개"], registered="베개")
    wbC.set_product_vids(bzC, "베개", ["vidP"])
    wbC.set_keyword_rank(bzC, "베개", "베개커버", "09.24", 3)
    wbC.apply_style()
    wsC = wbC.wb[bzC]
    kh = next(r for r in range(1, wsC.max_row + 1) if _norm(wsC.cell(r, 1).value) == "키워드")  # 소헤더행
    _unmerge_all(wsC); wsC.cell(kh, 1).value = None                 # 소헤더 마커 A='키워드' 제거(손상 재현)
    wbC._reindex()
    assert not wbC.has_keyword_section(bzC, "베개"), "손상 재현 실패(소헤더 여전히 인식)"
    pC = d / "손상.xlsx"; wbC.apply_style(); wbC.save(pC)           # apply_style 자가복원 기대
    wbC2 = OutputWorkbook.load(pC)
    assert wbC2.has_keyword_section(bzC, "베개"), "소헤더 자가복원 실패"
    assert wbC2.product_keywords(bzC, "베개") == ["베개커버", "무형광베개"], f"자가복원 후 키워드 유실: {wbC2.product_keywords(bzC, '베개')}"
    _rr2 = wbC2._kw_row[(bzC, "베개", "베개커버")]; _cc2 = wbC2._date_col[bzC]["09.24"]
    assert wbC2.wb[bzC].cell(_rr2, _cc2).value == "3위", "자가복원 후 순위 유실"
    _ok("손상 소헤더 자가복원: A='키워드' 소실 블록 → apply_style 이 복원 → 키워드·순위 무손실(유실 사고 재발 방지)")


def t1_ledger_dedup():
    print("[13] 대장 중복 상품 제거 (같은 상품명 2줄 이상 = 담당자 오입력 → 첫 줄만 추적)")
    from coupang_analytics.input_list import parse_input_rows
    rows = [
        ["대표자명", "사업자명", "계정아이디", "상품명"],
        ["홍길동", "테스트샵", "acctA", "웰빙 알부민 120정"],
        ["", "", "", "웰빙 알부민 120정"],       # 중복(오입력) 2줄째
        ["", "", "", "웰빙  알부민  120정"],     # 공백만 다른 중복(3줄째) — 공백정리 후 동일
        ["", "", "", "웰빙 베타글루칸"],
    ]
    il = parse_input_rows(rows)
    a = next(x for x in il.accounts if x.account_id == "acctA")
    names = [p.name for p in a.products]
    assert names == ["웰빙 알부민 120정", "웰빙 베타글루칸"], f"중복 제거 실패: {names}"
    assert any("중복" in s for s in il.struck), "중복 경고 로그 없음"
    _ok(f"같은 상품명 3줄(공백차이 포함) → 1개만 추적 {names}·중복 경고 남김")


def t1_product_id_source():
    print("[26] 노출상품ID(productId) 소스 — 전 상품 vendor-inventory-items GET 파싱 + pid_by_vid 병합 우선순위(2026-09-28)")
    import json as _json
    from coupang_analytics import collector
    from coupang_analytics.pipeline_sales import _pid_by_vid

    # (a) collector.fetch_product_ids: 라이브 실측 응답(기저귀가방 CHMM01) 형태로 vid→productId 파싱
    resp = {"success": True, "message": None, "data": [
        {"vendorInventoryId": 16213436874, "vendorItemId": 95462666213, "productId": 9555958648,
         "registrationType": "NORMAL"},
        {"vendorInventoryId": 16213436874, "vendorItemId": 95468098380, "productId": 9555958648,
         "registrationType": "RFM"}]}

    class _FakePage:
        def __init__(self): self.calls = []
        def evaluate(self, js, arg):
            self.calls.append(arg)               # arg = 조회 URL(vendorInventoryId 포함)
            return {"status": 200, "body": _json.dumps(resp), "hasToken": True}
    fp = _FakePage()
    pids = collector.fetch_product_ids(fp, ["16213436874"], log=lambda m: None)
    assert pids == {"95462666213": "9555958648", "95468098380": "9555958648"}, f"파싱 오류: {pids}"
    assert fp.calls and "16213436874" in fp.calls[0] and "vendor-inventory-items-with-vendorItems" in fp.calls[0], \
        f"조회 URL(등록상품ID 경로) 오류: {fp.calls}"

    # (b) 비200이어도 비치명(그 상품만 건너뜀·전체 진행)
    class _FailPage:
        def evaluate(self, js, arg): return {"status": 404, "body": "not found", "hasToken": True}
    assert collector.fetch_product_ids(_FailPage(), ["999"], log=lambda m: None) == {}, "실패 시 빈 map(비치명)"

    # (c) _pid_by_vid 병합 우선순위: item_pids(전 상품) > 재고 > 판매분석, 없는 것만 보강
    class _OM:
        def __init__(self, p): self.product_id = p
    item_pids = {"vNORMAL": "P_ALL"}                       # ① 전 상품(판매자배송도 커버)
    inv_pids = {"vRFM": "P_INV", "vNORMAL": "P_INV_DUP"}   # ② 재고(vNORMAL 은 ①이 우선)
    metrics = {"vSALES": _OM("P_SALES"), "vRFM": _OM("P_SALES_DUP")}  # ③ 판매분석(vRFM 은 ②가 우선)
    merged = _pid_by_vid(inv_pids, metrics, item_pids)
    assert merged == {"vNORMAL": "P_ALL", "vRFM": "P_INV", "vSALES": "P_SALES"}, f"병합 우선순위 오류: {merged}"
    # item_pids 없이도(옛 경로) 재고∪판매분석 동작(하위호환)
    assert _pid_by_vid({"a": "1"}, {"b": _OM("2")}) == {"a": "1", "b": "2"}, "하위호환(item_pids 생략) 실패"
    # (d) 조회 대상 = 추적(대장 매칭) 상품이 든 등록상품만(2026-10-09 실측: 와이에이치 3,146건 중 옵션 있는 건 소수·
    #     추적 1~3개인데 전부 GET 해 하루 ~58분). 옵션 없는 리스팅·추적 vid 없는 리스팅은 조회 안 함.
    from types import SimpleNamespace as _NS
    from coupang_analytics.pipeline_sales import _vinv_ids_for_pid

    def _lst(vinv, vids):
        return _NS(vendor_inventory_id=vinv, options=[_NS(vendor_item_id=v) for v in vids])
    lsts = [_lst("L1", ["t1", "n1"]), _lst("L2", ["x1"]), _lst("L3", [])] + [_lst(f"Z{i}", []) for i in range(3000)]
    assert _vinv_ids_for_pid(lsts, {}, {}, {"t1"}) == ["L1"], "추적 상품 든 등록상품만 조회해야"
    assert _vinv_ids_for_pid(lsts, {}, {}, set()) == [], "추적 vid 없으면 조회 0"
    _ok("productId 소스: 전 상품 GET 파싱·실패 비치명·pid_by_vid 병합 우선순위·조회 대상=추적 상품 든 등록상품만")


def t1_data_quality_summary():
    print("[27] 데이터 품질 자가점검(data_quality_summary) — 판매중 순위공란·pid미확보·미매칭 카운트(2026-09-28)")
    BIZ = "품질비즈"
    wb = OutputWorkbook.empty()
    wb.ensure_account(BIZ)
    # ① 정상 + 순위 채움 → 이상 아님
    wb.ensure_product_block(BIZ, "정상랭크", config.KIND_CONTRACT, ["kwA"], registered="정상랭크")
    wb.set_product_vids(BIZ, "정상랭크", ["v1"]); wb.set_product_pid(BIZ, "정상랭크", "111")
    wb.set_keyword_rank(BIZ, "정상랭크", "kwA", "2026-09-28", 5)
    # ② 정상(판매중)인데 순위 공란 → active_blank_rank(핵심 이상치)
    wb.ensure_product_block(BIZ, "공란랭크", config.KIND_CONTRACT, ["kwB"], registered="공란랭크")
    wb.set_product_vids(BIZ, "공란랭크", ["v2"]); wb.set_product_pid(BIZ, "공란랭크", "222")
    wb.ensure_date(BIZ, "2026-09-28")   # 일자칸만 만들고 값은 공란
    # ③ 판매중지(억제) + 순위 공란 → 이상 아님(억제라 당연히 공란)
    wb.ensure_product_block(BIZ, "중지랭크", config.KIND_CONTRACT, ["kwC"], registered="중지랭크")
    wb.set_product_vids(BIZ, "중지랭크", ["v3"]); wb.set_product_pid(BIZ, "중지랭크", "333")
    wb.set_discontinued(BIZ, "중지랭크", True)
    # ④ pid·vid 없음 → 검색링크(search_link)+미매칭(miss_vid), 순위는 채워 blank 오탐 배제
    wb.ensure_product_block(BIZ, "미매칭품", config.KIND_PERSONAL, ["kwD"], registered="미매칭품")
    wb.set_keyword_rank(BIZ, "미매칭품", "kwD", "2026-09-28", 9)
    wb.apply_style()
    q = wb.data_quality_summary()
    assert q["active_blank_rank"] == 1, f"판매중 순위공란=1(공란랭크만·중지/채움 제외): {q}"
    assert q["search_link"] == 1, f"검색폴백(pid없음)=1(미매칭품만): {q}"
    assert q["miss_vid"] == 1, f"미매칭(vid없음)=1(미매칭품만): {q}"
    _ok("데이터 품질: 판매중 순위공란·pid미확보·미매칭 카운트 정확(억제/채움 상품은 제외)")


def t1_reconcile_account_scope():
    print("[24] reconcile 계정ID 스코핑 — 다계정ID 사업자에서 계정 B 대조가 계정 A 상품 미접촉 (항목5·2026-09-26 버그수정)")
    BIZ = "로움컨설팅"
    wb = OutputWorkbook.empty()
    # 한 사업자 시트에 계정 A(타프)·계정 B(매트) 상품 공존(다계정ID)
    wb.ensure_product_block(BIZ, "타프", config.KIND_CONTRACT, ["kw"], registered="타프")
    wb.set_product_account_id(BIZ, "타프", "acctA")
    wb.ensure_product_block(BIZ, "매트", config.KIND_PERSONAL, ["kw"], registered="매트")
    wb.set_product_account_id(BIZ, "매트", "acctB")
    # 계정 B(매트) 대조: seen=[매트]·ledger={매트}·delete_missing — **타프(acctA)는 건드리면 안 됨**
    newly, deleted = wb.reconcile_account(BIZ, ["매트"], {"매트"}, delete_missing=True, account_id="acctB")
    assert "타프" in wb.products_of(BIZ), "계정 B 대조가 계정 A 상품(타프)을 삭제함(스코핑 실패)"
    assert not wb.is_discontinued(BIZ, "타프"), "계정 B 대조가 계정 A 상품(타프)을 판매중지 처리함(스코핑 실패)"
    assert deleted == [] and newly == [], f"계정 B는 매트만 활성이라 변동 없어야: newly={newly} deleted={deleted}"
    # 반대로 계정 A(타프) 대조에서 타프가 대장에 없으면 삭제(스코핑 내 정상 동작)·매트는 미접촉
    _n2, del2 = wb.reconcile_account(BIZ, [], {"딴상품"}, delete_missing=True, account_id="acctA")
    assert del2 == ["타프"], f"계정 A 대조: 줄 사라진 타프 삭제해야: {del2}"
    assert "매트" in wb.products_of(BIZ) and not wb.is_discontinued(BIZ, "매트"), "계정 A 대조가 계정 B(매트) 침범"
    _ok("다계정ID reconcile: 각 계정 대조가 자기 상품만 처리·타 계정 상품 미접촉(교차 삭제/중지 방지)")


def t1_sync_discontinued_ledger():
    print("[25] 대장 기준 판매중지 플래그 동기화 — 이어쓰기/미수집으로 낡은 '판매중지'가 정상 상품에 남던 문제 교정(2026-09-27)")
    BIZ = "동기화비즈"
    wb = OutputWorkbook.empty()
    # A=정상인데 낡은 'Y'(오표기)·B=진짜 판매중지·C=대장에 없는 블록(노출명 잔재 등)
    wb.ensure_product_block(BIZ, "정상상품A", config.KIND_CONTRACT, ["kw"], registered="정상상품A")
    wb.set_discontinued(BIZ, "정상상품A", True)       # 낡은 오표기(이전 실행 잔재 모사)
    wb.ensure_product_block(BIZ, "중지상품B", config.KIND_PERSONAL, ["kw"], registered="중지상품B")
    wb.ensure_product_block(BIZ, "모르는블록C", config.KIND_PERSONAL, ["kw"], registered="모르는블록C")
    assert wb.is_discontinued(BIZ, "정상상품A"), "사전조건: A에 낡은 Y"
    # 대장: A=활성·B=판매중지·C=대장에 없음
    flipped = wb.sync_discontinued_from_ledger(BIZ, ["정상상품A"], ["중지상품B"], "")
    assert not wb.is_discontinued(BIZ, "정상상품A"), "대장 활성 A의 낡은 '판매중지'가 해제돼야(핵심)"
    assert wb.is_discontinued(BIZ, "중지상품B"), "대장 판매중지 B는 표기돼야"
    assert not wb.is_discontinued(BIZ, "모르는블록C"), "대장에 없는 블록 C는 건드리면 안 됨(불변)"
    assert flipped == ["중지상품B"], f"새로 판매중지된 건 B만: {flipped}"
    # 옵션 블록도 등록명(base)으로 대조 — '정상상품A (옵션)' 이 대장 활성명 '정상상품A' 로 해제되는지
    wb.ensure_product_block(BIZ, "정상상품A (블랙)", config.KIND_CONTRACT, [], rank_rows=False, registered="정상상품A")
    wb.set_discontinued(BIZ, "정상상품A (블랙)", True)
    wb.sync_discontinued_from_ledger(BIZ, ["정상상품A"], [], "")
    assert not wb.is_discontinued(BIZ, "정상상품A (블랙)"), "옵션 블록도 등록명으로 대조해 해제돼야"
    # D-082(실측 10-19): 블록 등록명=쿠팡 이름('웰빙곳간 맛있는 마시는 알부민 활력 오리지널 30포')·대장='맛있는 마시는 알부민'
    # (취소선) → 이름으로 못 찾아 결과가 계속 판매중으로 남았다. ① 매칭 결과(대장명 → VID)로도 대조.
    wb.ensure_product_block(BIZ, "웰빙곳간 맛있는 마시는 알부민 활력 오리지널", config.KIND_CONTRACT, ["kw"],
                            registered="웰빙곳간 맛있는 마시는 알부민 활력 오리지널 30포")
    wb.set_product_vids(BIZ, "웰빙곳간 맛있는 마시는 알부민 활력 오리지널", ["v_alb"])
    wb.ensure_product_block(BIZ, "런닝머신 층간 소음 방지 매트", config.KIND_CONTRACT, ["kw"], registered="헬스매트 HM001 (블랙)")
    wb.set_product_vids(BIZ, "런닝머신 층간 소음 방지 매트", ["v_mat"])
    wb.set_discontinued(BIZ, "런닝머신 층간 소음 방지 매트", True)
    vids_of = {"맛있는 마시는 알부민": ["v_alb"], "헬스매트 HM001  (블랙)": ["v_mat"]}   # 공백 차이도 같은 대장명
    flipped = wb.sync_discontinued_from_ledger(BIZ, ["헬스매트 HM001 (블랙)"], ["맛있는 마시는 알부민"], "", vids_of=vids_of)
    assert wb.is_discontinued(BIZ, "웰빙곳간 맛있는 마시는 알부민 활력 오리지널"), "VID 로 이어진 대장 판매중지가 반영돼야"
    assert not wb.is_discontinued(BIZ, "런닝머신 층간 소음 방지 매트"), "등록명 일치(활성)는 그대로 해제"
    assert flipped == ["웰빙곳간 맛있는 마시는 알부민 활력 오리지널"], flipped
    assert not wb.is_discontinued(BIZ, "모르는블록C"), "VID 도 이름도 대장에 없는 블록은 불변"
    _ok("대장 동기화: 활성=낡은 판매중지 해제·판매중지=표기·미상 블록 불변·옵션은 등록명 대조·이름 다르면 ① 매칭 VID 대조")


def t1_date_columns():
    print("[14] 일자 컬럼 — 연말/연초 경계 보정 (workbook _parse_date nearest-year·정규화 폭발 방지)")
    import coupang_analytics.workbook as wbmod
    from datetime import date as _rdate

    class _FakeJan(_rdate):
        @classmethod
        def today(cls):
            return cls(2027, 1, 5)   # '오늘'을 1월로 고정(연초)

    orig = wbmod._date
    wbmod._date = _FakeJan
    try:
        wb = OutputWorkbook.empty()
        wb.ensure_product_block("경계", "상품", config.KIND_CONTRACT, ["kw"])
        wb.set_keyword_rank("경계", "상품", "kw", "12.30", 3)   # 작년 12/30 → 오늘(1/5)과 가까운 연도=2026
        wb.set_keyword_rank("경계", "상품", "kw", "01.02", 4)   # 올해 1/2 → 2027
        wb.normalize_date_columns()
        cols = wb._date_col.get("경계", {})
    finally:
        wbmod._date = orig
    # 12/30~1/2 = 연속 4일. 버그(월.일=무조건 올해)면 1/2~12/30 = 363칸 폭발.
    assert len(cols) <= 8, f"연말/연초 경계에서 일자 컬럼 폭발: {len(cols)}개(기대 ≤8)"
    _ok(f"연말/연초 경계: 12월+1월 라벨 → 일자 컬럼 {len(cols)}개(폭발 없음)")

    # (B) 같은 날짜가 옛 라벨('26.09.14')+신 라벨('09.14') 두 컬럼으로 공존 → 정규화가 하나로
    #     합칠 때 나중(오늘 새로 쓴) 값이 유실되면 안 됨(버그: 첫 컬럼만 스냅샷).
    wb2 = OutputWorkbook.empty()
    wb2.ensure_product_block("중복", "상품", config.KIND_CONTRACT, ["kw"])
    wb2.set_keyword_rank("중복", "상품", "kw", "26.09.14", 3)   # 옛 라벨 컬럼(과거값 3위)
    wb2.set_keyword_rank("중복", "상품", "kw", "09.14", 5)      # 신 라벨 컬럼(오늘 새로 쓴 5위)
    assert len(wb2._date_col.get("중복", {})) == 2, "같은 날 두 라벨이 두 컬럼으로 안 만들어짐(전제 실패)"
    wb2.normalize_date_columns()
    cols2 = wb2._date_col.get("중복", {})
    assert list(cols2) == ["09.14"], f"같은 날 두 컬럼이 하나로 안 합쳐짐: {list(cols2)}"
    row = wb2._kw_row[("중복", "상품", "kw")]
    val = wb2.wb["중복"].cell(row, cols2["09.14"]).value
    assert val == "5위", f"합칠 때 오늘 값(5위) 유실 — 남은 값: {val!r}"
    _ok("같은 날 옛/신 라벨 2컬럼 → 하나로 합치되 최신(오늘) 값 보존")

    # (C) 최신 날짜가 항상 맨 왼쪽 날짜칸(H열)·오래된 날짜는 오른쪽 = 내림차순(소유자 2026-09-23)
    wb3 = OutputWorkbook.empty()
    wb3.ensure_product_block("정렬", "상품", config.KIND_CONTRACT, ["kw"])
    wb3.set_keyword_rank("정렬", "상품", "kw", "09.01", 1)
    wb3.set_keyword_rank("정렬", "상품", "kw", "09.02", 2)
    wb3.set_keyword_rank("정렬", "상품", "kw", "09.03", 3)   # 최신
    wb3.set_product_metric("정렬", "상품", config.M_VIEWS, "09.01", 50)
    wb3.set_product_metric("정렬", "상품", config.M_VIEWS, "09.03", 100)   # 지표 최신
    wb3.normalize_date_columns()
    cols3 = wb3._date_col["정렬"]
    assert cols3["09.03"] == min(cols3.values()), f"최신(09.03)이 맨 왼쪽 칸 아님: {cols3}"
    assert cols3["09.03"] < cols3["09.02"] < cols3["09.01"], f"내림차순(최신←오래된→오른쪽) 아님: {cols3}"
    assert wb3.latest_date("정렬") == "09.03", f"latest_date 날짜기준 아님: {wb3.latest_date('정렬')}"
    assert wb3.product_latest_date("정렬", "상품") == "09.03", "product_latest_date 날짜기준 아님"
    _ok("최신 날짜=맨 왼쪽(H열)·오래된=오른쪽(내림차순)·latest_date/product_latest_date 날짜기준")

    # (D) 1행 순위 안내(H1)는 날짜 값이 아님 — 날짜 칸 재정렬 때 날짜를 따라 오른쪽으로 밀리면 안 됨.
    #     라이브 output(22) 2026-10-15: 하루 한 칸씩 밀려 H1~N1 에 안내 7개 반복(D-014 도입 10-09 이후).
    d4 = Path(tempfile.mkdtemp())
    wb4 = OutputWorkbook.empty()
    wb4.ensure_product_block("안내", "상품", config.KIND_CONTRACT, ["kw"])
    for i, lbl in enumerate(("10.13", "10.14", "10.15")):   # 매일 저장·다시 읽기(마스터 이어쓰기)
        wb4.set_keyword_rank("안내", "상품", "kw", lbl, i + 1)
        wb4.apply_style()
        wb4.save(d4 / "m.xlsx")
        wb4 = OutputWorkbook.load(d4 / "m.xlsx")
    ws4 = wb4.wb["안내"]
    notes = [c.coordinate for c in ws4[1] if c.value == config.RANK_NOTE_TEXT]
    assert notes == ["H1"], f"1행 순위 안내가 날짜 칸마다 반복: {notes}"
    for c in (9, 10):   # 이미 밀려 쌓인 마스터(운용 파일) → 다음 날짜 재정렬 때 저절로 정리
        ws4.cell(1, c, config.RANK_NOTE_TEXT)
    wb4.set_keyword_rank("안내", "상품", "kw", "10.16", 4)
    wb4.apply_style()
    notes = [c.coordinate for c in wb4.wb["안내"][1] if c.value == config.RANK_NOTE_TEXT]
    assert notes == ["H1"], f"이미 쌓인 1행 안내가 다음 날짜에 정리 안 됨: {notes}"
    _ok("1행 순위 안내 = H1 하나(날짜 칸 재정렬에 따라 밀려 반복되지 않음·쌓인 것도 다음 날짜에 정리)")


def t1_inventory_missing_error():
    print("[15] 재고 표기 규칙 (재고현황 값/0=품절/**판매중지 무관 미입고**·재고=재고현황 API만·소유자 2026-09-24 개정)")
    from coupang_analytics.pipeline import _fill_product_metrics
    from coupang_analytics.workbook import _norm, _key
    wb = OutputWorkbook.empty()
    for nm in ("로켓상품", "품절상품", "중지상품", "개인상품"):
        kd = config.KIND_PERSONAL if nm == "개인상품" else config.KIND_CONTRACT
        wb.ensure_product_block("재고샵", nm, kd, ["kw"])
        wb.set_keyword_rank("재고샵", nm, "kw", "09.21", 1)   # 날짜 컬럼 생성(재고 셀 대상)

    def _inv(nm):
        row = wb._metric_row.get((_norm("재고샵"), _key(nm), config.M_INVENTORY))
        col = wb._date_col.get("재고샵", {}).get(wb.latest_date("재고샵"))
        return wb.wb["재고샵"].cell(row, col).value if (row and col) else None
    logs: list[str] = []
    # (A) 로켓그로스인데 재고현황에 vid 없음 + 판매중(기본) → '미입고'(실입고 안 됨). [재고오류] 아님.
    _fill_product_metrics(wb, "재고샵", "로켓상품", ["v1"], config.KIND_CONTRACT, {}, {}, "09.21", log=logs.append)
    assert _inv("로켓상품") == config.INV_NOT_INBOUND, f"미입고 표기 아님: {_inv('로켓상품')!r}"
    assert not any("[재고오류]" in m for m in logs), f"미입고인데 재고오류 뜸: {logs}"
    # (B) 재고현황에 vid 있음 → 값 기록(0=품절도 기록)
    logs.clear()
    _fill_product_metrics(wb, "재고샵", "로켓상품", ["v1"], config.KIND_CONTRACT, {}, {"v1": 5}, "09.21", log=logs.append)
    assert _inv("로켓상품") == 5 and any("재고 5" in m for m in logs), f"재고 값 기록 실패: {logs}"
    _fill_product_metrics(wb, "재고샵", "품절상품", ["v2"], config.KIND_CONTRACT, {}, {"v2": 0}, "09.21")
    assert _inv("품절상품") == 0, "입고됐지만 품절=0(공란·미입고 아님)"
    # (C) 판매중지 + 재고현황 없음 → **미입고**(소유자 2026-09-24 개정: 옛 공란 폐기·판매상태 무관). 판매상태는 별도 지표행에.
    _fill_product_metrics(wb, "재고샵", "중지상품", ["v3"], config.KIND_CONTRACT, {}, {}, "09.21",
                          sale_status={"v3": "판매중지"})
    assert _inv("중지상품") == config.INV_NOT_INBOUND, f"판매중지+재고없음=미입고 아님: {_inv('중지상품')!r}"
    _srow = wb._metric_row.get((_norm("재고샵"), _key("중지상품"), config.M_SALE_STATUS))
    _scol = wb._date_col.get("재고샵", {}).get(wb.latest_date("재고샵"))
    assert wb.wb["재고샵"].cell(_srow, _scol).value == "판매중지", "판매상태는 별도 지표행에 판매중지 기록"
    # (D) 판매자배송(개인)=재고 개념 없음 → 미입고/재고 표기 안 함
    logs.clear()
    _fill_product_metrics(wb, "재고샵", "개인상품", ["v4"], config.KIND_PERSONAL, {}, {}, "09.21", log=logs.append)
    assert _inv("개인상품") in (None, ""), "개인상품 재고칸 표기 오탐"
    assert all("vid=" in m for m in logs), f"항목 로그에 vid 누락(공통함수 _ilog): {logs}"
    _ok("재고=재고현황(값/0=품절)·없으면 판매중지 무관 미입고·판매상태는 별도 지표행·개인상품 미표기·항목로그 vid 필수")


def t1_delete_account():
    print("[10] 삭제된 계정 완전 제거 (workbook.delete_account — 시트+메타 삭제)")
    wb = OutputWorkbook.empty()
    for biz, aid in (("가게A", "idA"), ("가게B", "idB")):
        wb.set_account_id(biz, aid)
        wb.set_representative(biz, "대표" + biz[-1])
        wb.ensure_product_block(biz, "상품" + biz[-1], config.KIND_CONTRACT, ["kw"])
        wb.set_product_vids(biz, "상품" + biz[-1], ["1" + biz[-1]])
        wb.set_keyword_rank(biz, "상품" + biz[-1], "kw", "2026-09-17", 3)
        wb.set_marketing(biz, "상품" + biz[-1], "2026-09-01", "", "")
    assert "가게A" in wb.account_sheets() and "가게B" in wb.account_sheets()
    # 가게A 완전 삭제
    assert wb.delete_account("가게A") is True
    assert "가게A" not in wb.account_sheets(), "시트 삭제 실패"
    assert wb.account_id_of("가게A") == "" and wb.representative_of("가게A") == "", "계정정보 메타 잔존"
    assert wb.product_vids("가게A", "상품A") == [], "상품ID 메타 잔존"
    assert not wb.marketing_of("가게A", "상품A")[0], "마케팅 메타 잔존"
    # 가게B는 온전
    assert "가게B" in wb.account_sheets() and wb.account_id_of("가게B") == "idB"
    assert wb.product_keywords("가게B", "상품B") == ["kw"]
    # 저장/재로드 왕복(구조 정합)
    d = Path(tempfile.mkdtemp()); path = d / "삭제.xlsx"
    wb.apply_style(); wb.save(path)
    wb2 = OutputWorkbook.load(path)
    assert "가게A" not in wb2.account_sheets() and "가게B" in wb2.account_sheets()
    idx = openpyxl.load_workbook(path)["계정 목록"]
    bizs = {idx.cell(r, 2).value for r in range(3, idx.max_row + 1)}   # B열=사업자
    assert "가게A" not in bizs and "가게B" in bizs, bizs
    _ok("가게A 시트·이력·메타(계정정보/상품ID/마케팅) 완전 삭제·가게B 온전·계정목록에서도 사라짐")


def t1_merge_account():
    print("[16] 시트명 변경 계정 일원화 (workbook.merge_account — 계정ID 동일·이력 보존)")

    def _kwcell(wb, biz, product, kw, dlabel):             # 키워드 행 · 일자칸 원값(순위 문자열)
        row = wb._kw_row.get((biz, product, kw))
        col = wb._date_col.get(biz, {}).get(dlabel)
        return wb.wb[biz].cell(row, col).value if row and col else None

    def _mcell(wb, biz, product, metric, dlabel):          # 지표 행 · 일자칸 원값
        row = wb._metric_row.get((biz, product, metric))
        col = wb._date_col.get(biz, {}).get(dlabel)
        return wb.wb[biz].cell(row, col).value if row and col else None

    # (A) dst 없음 → rename 분기
    wb = OutputWorkbook.empty()
    wb.set_account_id("이종훈", "oopean"); wb.set_representative("이종훈", "이종훈")
    wb.ensure_product_block("이종훈", "옛상품", config.KIND_CONTRACT, ["kwA", "kwB"])
    wb.set_product_vids("이종훈", "옛상품", ["v1"])
    wb.set_keyword_rank("이종훈", "옛상품", "kwA", "2026-09-17", 5)
    wb.set_product_metric("이종훈", "옛상품", config.M_SALES, "2026-09-17", 42)
    moved = wb.merge_account("이종훈", "원더폴리")           # dst 없음 → rename
    assert "이종훈" not in wb.account_sheets() and "원더폴리" in wb.account_sheets(), wb.account_sheets()
    assert wb.account_id_of("원더폴리") == "oopean", "rename 후 계정ID 유실"
    assert wb.product_keywords("원더폴리", "옛상품") == ["kwA", "kwB"], "rename 후 키워드 유실"
    assert _kwcell(wb, "원더폴리", "옛상품", "kwA", "2026-09-17") == "5위", "rename 후 순위 유실"
    assert moved >= 1

    # (B) dst 존재 → 병합(dst 없는 상품만 이력 보존 이관 + src 삭제)
    wb = OutputWorkbook.empty()
    wb.set_account_id("이종훈", "oopean")                    # 옛 이름 시트(고아·판매중지)
    wb.ensure_product_block("이종훈", "옛A", config.KIND_CONTRACT, ["k1"])
    wb.set_discontinued("이종훈", "옛A", True)
    wb.set_keyword_rank("이종훈", "옛A", "k1", "2026-09-10", 12)
    wb.set_product_metric("이종훈", "옛A", config.M_SALES, "2026-09-10", 7)
    wb.set_keyword_search("이종훈", "옛A", "k1", 3300)
    wb.ensure_product_block("이종훈", "공통상품", config.KIND_CONTRACT, ["old"])  # dst에도 있음 → 스킵
    wb.set_account_id("원더폴리", "oopean")                  # 현재 이름 시트(더 최신)
    wb.ensure_product_block("원더폴리", "신A", config.KIND_CONTRACT, ["n1"])
    wb.ensure_product_block("원더폴리", "공통상품", config.KIND_CONTRACT, ["new"])
    moved = wb.merge_account("이종훈", "원더폴리")
    assert "이종훈" not in wb.account_sheets(), "src 미삭제"
    prods = set(wb.products_of("원더폴리"))
    assert {"신A", "공통상품", "옛A"} <= prods, prods          # 옛A 이관·신A 유지·공통 1개
    assert moved == 2, f"합친 상품 수 {moved}(옛A 이관 + 공통상품 이력 합침)"
    assert wb.is_discontinued("원더폴리", "옛A") is True, "판매중지 이력 유실"
    assert _kwcell(wb, "원더폴리", "옛A", "k1", "2026-09-10") == "12위", "순위 이력 유실"
    assert _mcell(wb, "원더폴리", "옛A", config.M_SALES, "2026-09-10") == 7, "판매 이력 유실"
    assert wb.keyword_search("원더폴리", "옛A", "k1") == 3300, "검색량 이력 유실"
    # D-080(실측 10-16 최문석→셀와니): 같은 상품이 양쪽에 있으면 건너뛰면 옛 이력·동결 키워드가 통째로 사라졌다
    # → dst 키워드 유지 + 옛 키워드 추가(동결 복원), dst 값은 그대로.
    assert wb.product_keywords("원더폴리", "공통상품") == ["new", "old"], \
        f"같은 상품 키워드 합침(dst 먼저): {wb.product_keywords('원더폴리', '공통상품')}"

    # (C) dst 에 같은 상품이 이미 있음(① 이 새 이름으로 먼저 수집) → 날짜별 이력 합침(dst 빈 칸만) · VID 같은 다른 이름도 합침
    wbC = OutputWorkbook.empty()
    wbC.set_account_id("최문석", "swmall255")
    wbC.ensure_product_block("최문석", "눈썹정리기", config.KIND_CONTRACT, ["전동눈썹정리기", "눈썹정리기"])
    wbC.set_product_vids("최문석", "눈썹정리기", ["v1"])
    wbC.set_product_metric("최문석", "눈썹정리기", config.M_SALES, "09.20", 5)
    wbC.set_product_metric("최문석", "눈썹정리기", config.M_SALES, "10.16", 99)      # 같은 날짜 = dst 값 우선
    wbC.set_keyword_rank("최문석", "눈썹정리기", "전동눈썹정리기", "09.20", 8)
    wbC.ensure_product_block("최문석", "손세정기 옛이름", config.KIND_CONTRACT, ["손세정기"])
    wbC.set_product_vids("최문석", "손세정기 옛이름", ["v2"])
    wbC.set_keyword_rank("최문석", "손세정기 옛이름", "손세정기", "09.20", 4)
    wbC.set_account_id("셀와니", "swmall255")
    wbC.ensure_product_block("셀와니", "눈썹정리기", config.KIND_CONTRACT, ["전동눈썹정리기"])
    wbC.set_product_vids("셀와니", "눈썹정리기", ["v1"])
    wbC.set_product_metric("셀와니", "눈썹정리기", config.M_SALES, "10.16", 3)
    wbC.ensure_product_block("셀와니", "손세정기 새이름", config.KIND_CONTRACT, ["주방세제디스펜서"])
    wbC.set_product_vids("셀와니", "손세정기 새이름", ["v2"])
    moved = wbC.merge_account("최문석", "셀와니")
    assert "최문석" not in wbC.account_sheets() and moved == 2, (wbC.account_sheets(), moved)
    assert set(wbC.products_of("셀와니")) == {"눈썹정리기", "손세정기 새이름"}, f"VID 같은 옛 이름 블록 중복: {wbC.products_of('셀와니')}"
    assert _mcell(wbC, "셀와니", "눈썹정리기", config.M_SALES, "09.20") == 5, "옛 날짜 판매 이력 유실"
    assert _mcell(wbC, "셀와니", "눈썹정리기", config.M_SALES, "10.16") == 3, "dst 최신 값이 옛 값으로 덮임"
    assert _kwcell(wbC, "셀와니", "눈썹정리기", "전동눈썹정리기", "09.20") == "8위", "옛 순위 이력 유실"
    assert wbC.product_keywords("셀와니", "눈썹정리기") == ["전동눈썹정리기", "눈썹정리기"], "동결 키워드 복원 안 됨"
    assert wbC.product_keywords("셀와니", "손세정기 새이름") == ["주방세제디스펜서", "손세정기"], "VID 합침 키워드"
    assert _kwcell(wbC, "셀와니", "손세정기 새이름", "손세정기", "09.20") == "4위", "VID 합침 순위 이력"
    # 저장/재로드 왕복
    d = Path(tempfile.mkdtemp()); path = d / "일원화.xlsx"
    wb.apply_style(); wb.save(path)
    wb2 = OutputWorkbook.load(path)
    assert "이종훈" not in wb2.account_sheets() and set(wb2.products_of("원더폴리")) >= {"신A", "공통상품", "옛A"}
    _ok("rename 분기·병합 분기(같은 상품=빈 칸만 합침·옛 키워드 복원·VID 같은 이름 합침·이력 보존·src 삭제·왕복 정합)")


def t1_validate_multi_account():
    print("[18] 입력 검증 완화 — 같은 사업자명 다계정ID = 치명 아님·[SYNC] 경고 (항목5, 소유자 2026-09-25)")
    from coupang_analytics.input_list import Account, InputList, validate_input_list
    # 같은 사업자명 '로움컨설팅' 을 계정ID 2개가 공유(다계정ID) — 예전엔 치명 차단, 이제 병합 경고
    accts = [Account("loum1", "김대표", "로움컨설팅", [object()]),
             Account("loum2", "김대표", "로움컨설팅", [object()])]
    il = InputList(accounts=accts, errors=[], struck=[], ledger_account_ids={"loum1", "loum2"})
    fatals, warnings = validate_input_list(il)
    assert not any("시트명 충돌" in f for f in fatals), f"다계정ID가 아직 치명 차단됨: {fatals}"
    assert not fatals, f"다계정ID로 치명 오류 발생: {fatals}"
    assert any("[SYNC]" in w and "다계정ID" in w for w in warnings), f"[SYNC] 병합 경고 없음: {warnings}"
    # 단일 계정은 경고 없이 통과(회귀 방지)
    il2 = InputList(accounts=[Account("solo", "박대표", "단독상사", [object()])],
                    errors=[], struck=[], ledger_account_ids={"solo"})
    f2, w2 = validate_input_list(il2)
    assert not f2 and not any("[SYNC]" in w for w in w2), f"단일계정 오탐: {f2} / {w2}"
    _ok("같은 사업자명 다계정ID=치명 아님·[SYNC] 병합 경고·단일계정 무경고(회귀 방지)")


def t1_consolidate_multi_account():
    print("[19] 일원화 다계정ID 인지 (_consolidate_renamed_accounts — 전 계정 한 이름 동의 시만 병합·발산=보류, 항목5)")
    from coupang_analytics.input_list import Account, InputList
    from coupang_analytics.pipeline import _consolidate_renamed_accounts

    def _il(accts):
        return InputList(accounts=accts, errors=[], struck=[],
                         ledger_account_ids={a.account_id for a in accts})

    # (A) 단일 계정 rename — 옛 시트 '이종훈'(oopean) → 대장 현재 이름 '원더폴리' 로 병합(회귀 방지)
    wbA = OutputWorkbook.empty()
    wbA.set_account_id("이종훈", "oopean")
    wbA.ensure_product_block("이종훈", "옛상품", config.KIND_CONTRACT, ["kw"])
    wbA.set_product_account_id("이종훈", "옛상품", "oopean")
    renamedA = _consolidate_renamed_accounts(wbA, _il([Account("oopean", "이종훈", "원더폴리", [object()])]), lambda m: None)
    assert "이종훈" not in wbA.account_sheets() and "원더폴리" in wbA.account_sheets(), wbA.account_sheets()
    assert ("이종훈", "oopean") in renamedA, renamedA

    # (B) 다계정ID·이름 안 바뀜 — 두 계정 모두 현재 이름 = 시트명 → 병합 없음
    wbB = OutputWorkbook.empty()
    for aid, prod in (("loum1", "상품1"), ("loum2", "상품2")):
        wbB.set_account_id("로움컨설팅", aid)
        wbB.ensure_product_block("로움컨설팅", prod, config.KIND_CONTRACT, ["kw"])
        wbB.set_product_account_id("로움컨설팅", prod, aid)
    renamedB = _consolidate_renamed_accounts(
        wbB, _il([Account("loum1", "김", "로움컨설팅", [object()]), Account("loum2", "김", "로움컨설팅", [object()])]),
        lambda m: None)
    assert renamedB == [] and "로움컨설팅" in wbB.account_sheets(), (renamedB, wbB.account_sheets())

    # (C) 다계정ID 발산 — 한 시트의 두 계정이 서로 다른 사업자명으로 → 자동 병합 보류 + [SYNC] 경고
    wbC = OutputWorkbook.empty()
    for aid, prod in (("x1", "p1"), ("x2", "p2")):
        wbC.set_account_id("혼합상사", aid)
        wbC.ensure_product_block("혼합상사", prod, config.KIND_CONTRACT, ["kw"])
        wbC.set_product_account_id("혼합상사", prod, aid)
    logs = []
    renamedC = _consolidate_renamed_accounts(
        wbC, _il([Account("x1", "a", "혼합상사", [object()]), Account("x2", "b", "갈라진상사", [object()])]),
        logs.append)
    assert renamedC == [], f"발산인데 병합됨: {renamedC}"
    assert "혼합상사" in wbC.account_sheets() and "갈라진상사" not in wbC.account_sheets()
    assert any("[SYNC]" in m and "갈림" in m for m in logs), f"[SYNC] 발산 경고 없음: {logs}"
    _ok("단일 rename 병합(회귀)·다계정ID 무변경 무병합·발산=자동병합 보류+[SYNC] 경고")


def t1_ledger_removal_delete():
    print("[21] ⑥ 이력무관 완전삭제 — 줄 사라진 상품=삭제·판매중지로 남은(줄 존재)=유지 (소유자 2026-09-25)")
    BIZ = "삭제테스트"
    wb = OutputWorkbook.empty()
    for prod in ("상품활성", "상품판매중지", "상품삭제"):
        wb.ensure_product_block(BIZ, prod, config.KIND_CONTRACT, ["kw"], registered=prod)
        wb.set_product_vids(BIZ, prod, ["v_" + prod])
        wb.set_keyword_rank(BIZ, prod, "kw", "2026-09-25", 3)
    # seen=활성만 · ledger(줄 존재)=활성+판매중지(삭제는 줄 사라짐=없음) · delete_missing
    newly, deleted = wb.reconcile_account(BIZ, ["상품활성"], {"상품활성", "상품판매중지"}, delete_missing=True)
    assert deleted == ["상품삭제"], f"줄 사라진 상품 완전삭제 실패: {deleted}"
    assert "상품삭제" not in wb.products_of(BIZ), "삭제 상품 블록 잔존"
    assert newly == ["상품판매중지"], f"판매중지로 남은 상품 표기 실패: {newly}"
    assert wb.is_discontinued(BIZ, "상품판매중지") and not wb.is_discontinued(BIZ, "상품활성")
    assert "상품판매중지" in wb.products_of(BIZ), "판매중지(줄 존재) 상품이 삭제됨(유지 위반)"
    # 무결성 안전장치: ledger_products 비면(데이터 미전달) 완전삭제 스킵 → 판매중지 표기(대량 오삭제 방지)
    wb2 = OutputWorkbook.empty()
    wb2.ensure_product_block(BIZ, "상품X", config.KIND_CONTRACT, ["kw"], registered="상품X")
    wb2.set_product_vids(BIZ, "상품X", ["vX"])
    n2, d2 = wb2.reconcile_account(BIZ, [], None, delete_missing=True)   # ledger 비어있음
    assert d2 == [] and "상품X" in wb2.products_of(BIZ), f"빈 ledger 안전장치 실패(오삭제): {d2}"
    assert n2 == ["상품X"], "빈 ledger → 판매중지 표기로 폴백해야"
    _ok("줄 사라진 상품=완전삭제·판매중지(줄 존재)=유지·빈 ledger 안전장치(오삭제 방지)")


def t1_dual_status_source():
    print("[22] ⑦⑧ 이중 상태 표기 — 계정목록/비고=대장 상태·판매상태 지표행=쿠팡 상태(독립)")
    BIZ = "상태테스트"
    wb = OutputWorkbook.empty()
    wb.ensure_product_block(BIZ, "상품", config.KIND_CONTRACT, ["kw"], registered="상품")
    wb.set_product_vids(BIZ, "상품", ["vv"])
    # ⑦ 계정목록 상태 = 대장 상태만: 대장에서 빠져 판매중지(reconcile) → status_of='⛔ 판매중지'
    wb.reconcile_account(BIZ, [], {"상품"})    # 줄 존재하나 비활성 → 판매중지 표기(삭제 아님)
    assert wb.is_discontinued(BIZ, "상품")
    # 쿠팡 실제 상태는 '판매중'(대장과 불일치) — 판매상태 지표행(M_SALE_STATUS)에 기록
    wb.apply_sale_status(BIZ, {"vv": "판매중"})
    assert wb.sale_status(BIZ, "상품") == "판매중", "쿠팡 판매상태(지표행 소스) 저장 실패"
    # ⑦ status_of(계정목록)=대장 상태(판매중지) — 쿠팡 판매중이 계정목록으로 새지 않음
    assert wb.status_of(BIZ, "상품") == "⛔ 판매중지", f"계정목록 상태가 대장만이 아님: {wb.status_of(BIZ, '상품')}"
    # ⑧ 두 소스가 독립: 계정목록=대장(판매중지) ≠ 판매상태 지표행=쿠팡(판매중)
    assert wb.status_of(BIZ, "상품") != wb.sale_status(BIZ, "상품"), "대장/쿠팡 상태가 한 소스로 뭉개짐"
    _ok("계정목록 상태=대장(판매중지)·판매상태 지표행=쿠팡(판매중)·두 소스 독립(이중 표기)")


def t1_keyword_freeze_boundary():
    print("[23] ⑨ 키워드 동결 — 1건이라도 있으면 담당자 간주(AI 생략)·가변개수(>4)·공란 미검색 (소유자 2026-09-25)")
    import coupang_analytics.pipeline as pl   # ② 운영 경로(_select_product_keywords)는 pipeline 소속 → 여기서 select_keywords_light 패치
    BIZ = "키워드테스트"
    # (A) 워크북 레벨: 가변개수·공란 — product_keywords 는 이름 있는 행만(공란 미추적/미검색)
    wb = OutputWorkbook.empty()
    wb.ensure_product_block(BIZ, "상품", config.KIND_CONTRACT, ["k1"], registered="상품")   # 1건
    assert wb.product_keywords(BIZ, "상품") == ["k1"], "1건 동결 신호"
    added = wb.add_product_keywords(BIZ, "상품", ["k2", "k3", "k4", "k5", "k6"])            # 총 6건(>4)
    assert added == ["k2", "k3", "k4", "k5", "k6"]
    assert wb.product_keywords(BIZ, "상품") == ["k1", "k2", "k3", "k4", "k5", "k6"], "가변개수(>4) 추적 실패"
    wb.pad_keyword_rows(BIZ, "상품2" if False else "상품")   # 이미 6행 → 4행 하한 초과, no-op
    wb.ensure_product_block(BIZ, "빈상품", config.KIND_CONTRACT, [], registered="빈상품")   # 키워드 0
    wb.pad_keyword_rows(BIZ, "빈상품")                                                       # 빈 순위행 생성
    assert wb.product_keywords(BIZ, "빈상품") == [], "공란 순위행이 키워드로 잡힘(미검색이어야)"
    # (B) 동결 규칙: existing 있으면 ② _select_product_keywords 가 AI(select_keywords_light) 미호출·기존 그대로 유지
    wb2 = OutputWorkbook.empty()
    wb2.ensure_product_block(BIZ, "동결상품", config.KIND_CONTRACT, ["kA", "kB"], registered="동결상품")
    wb2.set_keyword_search(BIZ, "동결상품", "kA", 100)   # 검색량 채워둠 → _fill_frozen 이 네이버 미호출
    wb2.set_keyword_search(BIZ, "동결상품", "kB", 200)
    _orig = pl.select_keywords_light
    pl.select_keywords_light = lambda *a, **k: (_ for _ in ()).throw(AssertionError("동결인데 AI 선정 호출됨"))
    try:
        pl._select_product_keywords(wb2, BIZ, "동결상품", None, "x", None, False, lambda m: None)
    finally:
        pl.select_keywords_light = _orig
    kws = wb2.product_keywords(BIZ, "동결상품")
    assert kws == ["kA", "kB"], f"동결 키워드 그대로 유지 실패: {kws}"
    # (C) 항목6: 키워드 **공란**(product_keywords 비어있음) → AI 선정 **실시**(select_keywords_light 호출)
    from collections import namedtuple
    _Trk = namedtuple("_Trk", "keyword volume")
    wb3 = OutputWorkbook.empty()
    wb3.ensure_product_block(BIZ, "공란상품", config.KIND_CONTRACT, [], registered="공란상품")   # 키워드 0(공란)
    wb3.pad_keyword_rows(BIZ, "공란상품")                          # 4행 빈 순위행(공란) 생성
    assert wb3.product_keywords(BIZ, "공란상품") == [], "공란상품 키워드 0(선정 트리거 조건)"
    _called = {"n": 0}
    def _fake_sel(*a, **k):
        _called["n"] += 1
        return [_Trk("고른키워드", 500)]
    pl.select_keywords_light = _fake_sel
    try:
        pl._select_product_keywords(wb3, BIZ, "공란상품", None, "x", None, False, lambda m: None)
    finally:
        pl.select_keywords_light = _orig
    kws3 = wb3.product_keywords(BIZ, "공란상품")
    assert _called["n"] == 1, "공란(4키워드 비어있음)인데 AI 선정 미호출(항목6 위반)"
    assert kws3 == ["고른키워드"], f"공란 → AI 선정 키워드 적재 실패: {kws3}"
    # (D) D-096(소유자 2026-10-21 '매일 앱 실행 시 매번 다시 조사'): 동결 키워드도 검색량을 **매 실행 네이버로 새로** 받음
    #     — 값 있던 칸도 갱신 · 네이버가 못 준 키워드는 기존값 유지(날조 금지) · 네이버 실패면 전부 기존값 유지(비치명)
    _V = namedtuple("_V", "keyword total")

    class _Naver:
        def __init__(self, vols=None, fail=False):
            self.vols, self.fail, self.calls = vols or {}, fail, []

        def related_keywords_multi(self, hints):
            self.calls.append(list(hints))
            if self.fail:
                raise RuntimeError("네이버 429")
            return [_V(k, v) for k, v in self.vols.items()]
    wb4 = OutputWorkbook.empty()
    wb4.ensure_product_block(BIZ, "갱신상품", config.KIND_CONTRACT, ["kA", "k B", "kC"], registered="갱신상품")
    for kw, v in (("kA", 100), ("k B", 200), ("kC", 300)):
        wb4.set_keyword_search(BIZ, "갱신상품", kw, v)
    nv = _Naver({"kA": 150, "kB": 260})                      # 네이버는 공백 없이 돌려줌 · kC 는 안 줌
    pl._select_product_keywords(wb4, BIZ, "갱신상품", nv, "x", None, False, lambda m: None)
    assert nv.calls == [["kA", "k B", "kC"]], f"값 있는 키워드도 전부 다시 조회해야: {nv.calls}"
    got = [wb4.keyword_search(BIZ, "갱신상품", k) for k in ("kA", "k B", "kC")]
    assert got == [150, 260, 300], f"새 검색량으로 갱신·못 받은 키워드는 기존값 유지: {got}"
    pl._select_product_keywords(wb4, BIZ, "갱신상품", _Naver(fail=True), "x", None, False, lambda m: None)
    got = [wb4.keyword_search(BIZ, "갱신상품", k) for k in ("kA", "k B", "kC")]
    assert got == [150, 260, 300], f"네이버 실패 = 기존값 유지: {got}"
    _ok("1건=동결(AI 생략)·가변개수(>4)·공란 순위행 미검색·동결시 AI 미호출·**공란시 AI 선정 실시(항목6)**"
        "·동결 키워드 검색량 매 실행 갱신(D-096)")


def t1_preflight_sync_check():
    print("[20] 시작 프리플라이트 싱크체크 (preflight_sync_check — 대장↔결과 [SYNC] 비변경 진단, 항목②③)")
    from coupang_analytics.input_list import Account, InputList
    from coupang_analytics.pipeline import preflight_sync_check
    wb = OutputWorkbook.empty()
    # 결과 워크북: 가게A(acctA·일치)·옛이름(acctOld·이름변경 예정)·폐업상사(acctGone·대장에 없음=삭제 예정)
    for biz, aid, prod in (("가게A", "acctA", "상품A"), ("옛이름", "acctOld", "상품O"), ("폐업상사", "acctGone", "상품G")):
        wb.set_account_id(biz, aid)
        wb.ensure_product_block(biz, prod, config.KIND_CONTRACT, ["kw"])
        wb.set_product_account_id(biz, prod, aid)
    accts = [Account("acctA", "김", "가게A", [object()]),        # 일치
             Account("acctNew", "박", "신규상사", [object()]),    # 대장O·결과X(신규)
             Account("acctOld", "이", "새이름", [object()])]      # 계정ID 동일·이름 변경(일원화 예정)
    il = InputList(accounts=accts, errors=[], struck=["취소상품 — 판매중지"],
                   ledger_account_ids={"acctA", "acctNew", "acctOld"})
    logs = []
    s = preflight_sync_check(wb, il, logs.append)
    assert s["new"] == ["acctNew"], s["new"]                       # 대장O·결과X
    assert s["gone"] == ["acctGone"], s["gone"]                    # 결과O·대장X(삭제 예정)
    assert s["renamed"] == [("옛이름", "새이름", "acctOld")], s["renamed"]   # 이름 변경(일원화 예정)
    assert s["struck"] == ["취소상품 — 판매중지"], s["struck"]
    assert any("[SYNC]" in m for m in logs), "SYNC 로그 없음"
    assert not any("가게A" in m and "변경" in m for m in logs), "일치 계정을 이름변경으로 오탐"
    # 완전 일치 → 단일 '일치' 로그(비변경)
    wb2 = OutputWorkbook.empty()
    wb2.set_account_id("가게A", "acctA")
    wb2.ensure_product_block("가게A", "상품A", config.KIND_CONTRACT, ["kw"])
    wb2.set_product_account_id("가게A", "상품A", "acctA")
    logs2 = []
    s2 = preflight_sync_check(wb2, InputList(accounts=[Account("acctA", "김", "가게A", [object()])],
                                             errors=[], struck=[], ledger_account_ids={"acctA"}), logs2.append)
    assert not any(s2[k] for k in ("new", "gone", "renamed", "struck")), s2
    assert any("일치" in m for m in logs2), logs2
    _ok("대장O/결과X(신규)·결과O/대장X(삭제예정)·이름변경(일원화예정)·취소선 [SYNC] 진단·완전일치=일치 로그·비변경")


def t1_multi_account_grouping():
    print("[17] 사업자명 그룹핑 — 다계정ID 한 시트·상품별 계정ID·계정 단위 수집 스탬프 (항목5, 소유자 2026-09-25)")
    BIZ = "로움컨설팅"
    wb = OutputWorkbook.empty()
    # 같은 사업자명 + 다른 계정ID 2개 → 한 시트에 상품 병합(항목5 그룹키=사업자명)
    for aid, prod in (("loum1", "상품1"), ("loum2", "상품2")):
        wb.set_account_id(BIZ, aid)
        wb.ensure_product_block(BIZ, prod, config.KIND_CONTRACT, ["kw"], registered=prod)
        wb.set_product_vids(BIZ, prod, ["v_" + aid])
        wb.set_product_account_id(BIZ, prod, aid)          # 상품별 계정ID 태깅
        wb.mark_sales_collected(aid, "09.25")              # 계정 단위 수집 스탬프
    # ① 한 시트로 그룹핑(사업자명 1개), 두 계정 상품이 한 시트에
    assert wb.account_sheets().count(BIZ) == 1, "다계정ID가 한 사업자 시트로 안 묶임"
    assert set(wb.products_of(BIZ)) == {"상품1", "상품2"}, wb.products_of(BIZ)
    # ② 계정ID 집합 누적(덮어쓰기 아님)·첫 개 후방호환
    assert wb.account_ids_of(BIZ) == ["loum1", "loum2"], wb.account_ids_of(BIZ)
    assert wb.account_id_of(BIZ) == "loum1", "account_id_of=첫 계정ID(후방호환)"
    # ③ 상품별 계정ID 정확
    assert wb.product_account_id(BIZ, "상품1") == "loum1" and wb.product_account_id(BIZ, "상품2") == "loum2"
    # ④ 계정 단위 스탬프 — 첫 계정 수집돼도 둘째 계정은 '미완료'(예전 사업자단위 스킵 버그 해결)
    assert wb.has_sales("loum1", "09.25") is True, "loum1 스탬프 유실"
    assert wb.has_sales("loum2", "09.25") is True, "loum2 스탬프 유실"
    wb2b = OutputWorkbook.empty()
    wb2b.set_account_id(BIZ, "onlyA"); wb2b.set_account_id(BIZ, "onlyB")
    wb2b.mark_sales_collected("onlyA", "09.25")            # A만 수집
    assert wb2b.has_sales("onlyA", "09.25") and not wb2b.has_sales("onlyB", "09.25"), \
        "계정 단위 스탬프 실패(둘째 계정이 이미완료로 오판)"
    # ⑤ 저장/재로드 왕복 — 계정ID 집합·상품별 계정ID·스탬프 보존
    wb.set_representative(BIZ, "김대표")                       # 제목 검증용(대표자)
    d = Path(tempfile.mkdtemp()); path = d / "그룹핑.xlsx"
    wb.apply_style(); wb.save(path)
    # 항목5(제목): 상단 제목 = 대표자·사업자·계정ID(다계정ID 모두) 순서(2026-09-26)
    _title = openpyxl.load_workbook(path)[BIZ].cell(1, 1).value
    assert _title == f"{config.SELDOC_SHEET_TITLE}(김대표, {BIZ}, loum1 / loum2)", f"제목 순서/다계정 표기 오류: {_title}"
    wb2 = OutputWorkbook.load(path)
    assert wb2.account_ids_of(BIZ) == ["loum1", "loum2"], "재로드 후 계정ID 집합 유실"
    assert wb2.product_account_id(BIZ, "상품2") == "loum2", "재로드 후 상품별 계정ID 유실"
    assert wb2.has_sales("loum2", "09.25"), "재로드 후 계정 스탬프 유실"
    assert BIZ in wb2.account_sheets() and "_수집스탬프" not in wb2.account_sheets(), "스탬프 시트가 계정시트로 노출"
    # ⑤-b 엑셀 계정 목록 = **상품별** 계정ID(항목④ 열순서: C=계정ID·D=상품명)
    idx = openpyxl.load_workbook(path)["계정 목록"]
    acc_by_prod = {idx.cell(rr, 4).value: idx.cell(rr, 3).value    # D=상품명 → C=계정ID
                   for rr in range(3, idx.max_row + 1) if idx.cell(rr, 2).value == BIZ}
    assert acc_by_prod.get("상품1") == "loum1" and acc_by_prod.get("상품2") == "loum2", \
        f"계정목록 상품별 계정ID(C열) 아님: {acc_by_prod}"
    # ⑥ delete_account = 그 사업자 계정ID 스탬프도 정리
    wb2.delete_account(BIZ)
    assert not wb2.has_sales("loum1", "09.25") and not wb2.has_sales("loum2", "09.25"), "삭제 후 스탬프 잔존"
    _ok("다계정ID 한 시트·계정ID 집합 누적·상품별 계정ID·계정 단위 스탬프(둘째 계정 버그 해결)·왕복·삭제 정리")


def t1_promo_effect():
    print("[13] 체험단효과(promo_effect) — 시작일 직전값→최신값 점 비교·최고순위·판정색")
    wb = OutputWorkbook.empty()
    wb.ensure_product_block("가게P", "상품P", config.KIND_CONTRACT, ["kw1", "kw2"])
    wb.set_marketing("가게P", "상품P", "2026-09-10", "", "")          # 체험단 시작일
    # 판매량: 시작 직전(09.05)=100 → 최신(09.20)=138  → +38%
    wb.set_product_metric("가게P", "상품P", config.M_SALES, "2026-09-05", 100)
    wb.set_product_metric("가게P", "상품P", config.M_SALES, "2026-09-20", 138)
    # 순위(최고=숫자 최소): 09.05 kw1=32·kw2=40 → 32, 09.20 kw1=18·kw2=25 → 18  → 32→18 ↑(개선)
    wb.set_keyword_rank("가게P", "상품P", "kw1", "2026-09-05", 32)
    wb.set_keyword_rank("가게P", "상품P", "kw2", "2026-09-05", 40)
    wb.set_keyword_rank("가게P", "상품P", "kw1", "2026-09-20", 18)
    wb.set_keyword_rank("가게P", "상품P", "kw2", "2026-09-20", 25)
    eff, verdict = wb.promo_effect("가게P", "상품P")
    assert eff == "판매 +38% · 순위 32→18 ↑", eff
    assert verdict == "up", verdict
    # 체험단 시작일 없음 → 공란(해당없음)
    wb.ensure_product_block("가게P", "상품Q", config.KIND_CONTRACT, ["kw"])
    wb.set_product_metric("가게P", "상품Q", config.M_SALES, "2026-09-05", 10)
    assert wb.promo_effect("가게P", "상품Q") == ("", ""), "체험단 없으면 공란"
    # 시작 전 데이터 없음 → 공란(after만 있음)
    wb.ensure_product_block("가게P", "상품R", config.KIND_CONTRACT, ["kw"])
    wb.set_marketing("가게P", "상품R", "2026-09-01", "", "")
    wb.set_product_metric("가게P", "상품R", config.M_SALES, "2026-09-20", 50)
    assert wb.promo_effect("가게P", "상품R") == ("", ""), "시작 전 데이터 없으면 공란"
    # 악화(판매↓·순위↓=숫자↑) → verdict down
    wb.ensure_product_block("가게P", "상품S", config.KIND_CONTRACT, ["kw"])
    wb.set_marketing("가게P", "상품S", "2026-09-10", "", "")
    wb.set_product_metric("가게P", "상품S", config.M_SALES, "2026-09-05", 100)
    wb.set_product_metric("가게P", "상품S", config.M_SALES, "2026-09-20", 60)
    wb.set_keyword_rank("가게P", "상품S", "kw", "2026-09-05", 10)
    wb.set_keyword_rank("가게P", "상품S", "kw", "2026-09-20", 40)
    eff_s, verdict_s = wb.promo_effect("가게P", "상품S")
    assert eff_s == "판매 -40% · 순위 10→40 ↓" and verdict_s == "down", (eff_s, verdict_s)
    # '위밖'(미발견)은 정확 순위 아님 → 순위부분 제외(판매만 표기)
    wb.ensure_product_block("가게P", "상품T", config.KIND_CONTRACT, ["kw"])
    wb.set_marketing("가게P", "상품T", "2026-09-10", "", "")
    wb.set_product_metric("가게P", "상품T", config.M_SALES, "2026-09-05", 100)
    wb.set_product_metric("가게P", "상품T", config.M_SALES, "2026-09-20", 110)
    wb.set_keyword_rank("가게P", "상품T", "kw", "2026-09-05", None, scanned=50)   # 50위밖
    wb.set_keyword_rank("가게P", "상품T", "kw", "2026-09-20", None, scanned=50)
    eff_t, _ = wb.promo_effect("가게P", "상품T")
    assert eff_t == "판매 +10%", eff_t
    _ok("체험단효과: +38%·32→18↑=개선 / 데이터부족=공란 / 악화=down / 위밖=순위 제외")


def t1_promo_sheet_start():
    print("[13b] 관리대장 '체험단' 시트 → 체험단 시작일 자동(D-086·D-122) — '체험단시작일' 칸·링크 VID 로 블록·최근 회차·수집 주기 불변")
    from coupang_analytics import promo_sheet as PS
    # 실측 시트 모양(10-27): 1행 제목·3행 헤더·요청일 '26.08.11'(업체 의뢰일 — 시작일 아님)·체험단시작일 '9.17'(년도 없음)
    rows = [["체험단 진행 명단"], [],
            ["열1", "요청일", "고객", "상호", "제품명", "링크", "키워드", "포토/텍스트", "체험단시작일", "완료여부"], [],
            ["1", "26.08.11", "대표A", "가게P", "기저귀가방", "https://www.coupang.com/vp/products/111?itemId=9&vendorItemId=8001", "기저귀가방", "텍스트", "8.20", "완료"],
            ["2", "26.09.10", "대표A", "가게P", "기저귀가방", "https://www.coupang.com/vp/products/111?vendorItemId=8001", "기저귀가방 토트백", "텍스트", "9.15", "완료"],
            ["3", "26.08.25", "대표A", "가게P", "상품P", "https://www.coupang.com/vp/products/222", "kw1", "텍스트", "09.01 완료", ""],   # 상품번호만·옛 진행여부 표기
            ["4", "26.09.20", "대표B", "모르는가게", "없는상품", "https://www.coupang.com/vp/products/999?vendorItemId=8999", "x", "", "9.22", ""],
            ["5", "26.09.25", "대표C", "가게P", "시작일없음", "https://www.coupang.com/vp/products/111?vendorItemId=8001", "x", "", "", ""],   # 요청일만 → 제외
            ["6", "26.09.21", "대표D", "가게P", "링크없음", "", "x", "", "9.21", ""],                                                   # 링크 없음 → 제외
            ["7", "", "대표E", "가게P", "완료만", "https://www.coupang.com/vp/products/111?vendorItemId=8001", "x", "", "완료", ""]]  # 날짜 없음 → 제외
    promo = PS.parse_promo_rows(rows)
    assert [(p.date_iso, p.vid, p.pid) for p in promo] == [
        ("2026-08-20", "8001", "111"), ("2026-09-15", "8001", "111"), ("2026-09-01", "", "222"),
        ("2026-09-22", "8999", "999")], promo
    assert PS.parse_promo_rows([["요청일", "링크"], ["26.09.01", "https://www.coupang.com/vp/products/1"]]) == [],         "체험단시작일 칸 없는 시트 = 요청일로 대신하지 않음"
    assert PS._start_iso("1.05", "2026-12-20") == "2027-01-05", "연말 요청·연초 시작 = 다음 해"
    wb = OutputWorkbook.empty()
    wb.ensure_product_block("가게P", "기저귀 백팩 (베이비)", config.KIND_CONTRACT, ["기저귀가방"], registered="기저귀가방 CL01")
    wb.set_product_vids("가게P", "기저귀 백팩 (베이비)", ["8000"])
    wb.ensure_product_block("가게P", "기저귀 백팩 (베이지)", config.KIND_CONTRACT, [], rank_rows=False, registered="기저귀가방 CL01")
    wb.set_product_vids("가게P", "기저귀 백팩 (베이지)", ["8001"])                       # 체험단 링크 = 2차 옵션 VID
    wb.ensure_product_block("가게P", "상품P", config.KIND_CONTRACT, ["kw1"], registered="상품P")
    wb.set_product_pid("가게P", "상품P", "222")
    linked, missed = PS.apply_promo_starts(wb, promo, lambda m: None)
    assert wb.promo_start_of("가게P", "기저귀 백팩 (베이비)") == "2026-09-15", "옵션 링크 → 대표 블록·가장 최근 회차"
    assert wb.promo_start_of("가게P", "상품P") == "2026-09-01", "상품번호(pid)로도 연결"
    assert linked == 2 and [m.vid for m in missed] == ["8999"], (linked, missed)
    assert not wb.has_marketing(), "체험단 자동 시작일은 수집 주기(3일 주기 게이팅)를 켜면 안 됨"
    wb.set_product_metric("가게P", "상품P", config.M_SALES, "2026-08-30", 100)
    wb.set_product_metric("가게P", "상품P", config.M_SALES, "2026-09-10", 150)
    assert wb.promo_effect("가게P", "상품P")[0] == "판매 +50%", wb.promo_effect("가게P", "상품P")
    wb.set_marketing("가게P", "상품P", "2026-09-05", "", "")                                # 직원 입력이 있으면 우선
    wb.set_product_metric("가게P", "상품P", config.M_SALES, "2026-09-04", 120)
    assert wb.promo_effect("가게P", "상품P")[0] == "판매 +25%", "직원 입력 시작일(09.05) 우선"
    # D-087: 로컬 계정 목록 '체험단 시작일' 칸 = 자동값 표시 · 저장/재로드(계정 목록 회수) 뒤에도 수집 주기 안 켜짐
    import tempfile as _tf
    from coupang_analytics.workbook_common import _INDEX_SHEET
    wb.set_marketing("가게P", "상품P", "", "", "")
    wb.apply_style()
    ws = wb.wb[_INDEX_SHEET]
    hdr = {str(ws.cell(2, c).value or "").strip(): c for c in range(1, ws.max_column + 1)}
    shown = {str(ws.cell(r, hdr["체험단 시작일"]).value or "") for r in range(3, ws.max_row + 1)}
    assert "2026-09-01" in shown and "2026-09-15" in shown, shown
    _p = Path(_tf.mkdtemp()) / "promo.xlsx"; wb.save(_p)
    wb2 = OutputWorkbook.load(_p); wb2.apply_style()
    assert not wb2.has_marketing() and wb2.marketing_of("가게P", "상품P")[0] == "", "계정 목록 시작일이 마케팅으로 되읽힘"
    assert wb2.promo_start_of("가게P", "상품P") == "2026-09-01"
    # 시트에 내용이 있는데 한 줄도 인식 못 함 = 기존 시작일 유지 + ❌ 로그(실측 11-02·03 '0줄' → 시작일 전부 삭제·D-158)
    import coupang_analytics.gsheet_api as _GA

    class _FakeSheet:
        grid: list = []

        def __init__(self, *_a, **_k):
            pass

        def sheet_titles(self):
            return ["셀독리스트", PS.PROMO_SHEET]

        def read_values(self, _t):
            return self.grid
    _real, _GA.GSheetClient = _GA.GSheetClient, _FakeSheet
    try:
        seen: list = []
        _FakeSheet.grid = [["체험단 진행 명단"], [], ["요청일", "시작", "링크"], ["26.09.01", "9.17", "https://www.coupang.com/vp/products/1"]]
        assert PS.read_promo_sheet("u", log=seen.append) is None, "머리글 못 찾음 = 반영 안 함"
        assert any("❌" in m and "체험단시작일" in m for m in seen), seen
        _FakeSheet.grid = []
        assert PS.read_promo_sheet("u", log=seen.append) == [], "완전히 빈 시트 = 0줄(오류 아님)"
    finally:
        _GA.GSheetClient = _real
    PS.apply_promo_starts(wb, [], lambda m: None)                                            # 체험단 시트 비면 자동값 지움
    assert wb.promo_start_of("가게P", "상품P") == "" and wb.promo_start_of("가게P", "기저귀 백팩 (베이비)") == ""
    _ok("체험단 시트: 체험단시작일(빈 칸 제외·요청일 미사용)·링크 VID/상품번호 해석 · 옵션→대표 블록 · 최근 회차 · 직원 입력 우선 · 수집 주기 불변")


def t1_apply_style_migrations():
    print("[14] apply_style 자가치유 — 판매가/판매상태 지표행 보정(항목4/6)·빈 키워드행 낡은순위 삭제(항목5)·"
          "비고=관리대장 판매상태(항목3)")
    from coupang_analytics.workbook import _norm, _key
    wb = OutputWorkbook.empty()
    wb.ensure_product_block("가게M", "상품M", config.KIND_CONTRACT, ["kw1"])   # kw1 + 빈 순위행 3
    ws = wb.wb["가게M"]
    # (a) 옛 마스터 모사 — 판매가·판매상태 지표행을 물리 삭제(2026-09-24 이전 블록엔 없었음)
    rows = sorted((wb._metric_row[("가게M", "상품M", m)]
                   for m in (config.M_SALE_PRICE, config.M_SALE_STATUS)), reverse=True)
    for r in rows:
        ws.delete_rows(r, 1)
    wb._reindex()
    assert ("가게M", "상품M", config.M_SALE_PRICE) not in wb._metric_row, "사전조건: 판매가행 없음"
    # (b) 빈(이름 공란) 키워드 순위행에 낡은 '50위' 심기
    blanks = [r for r, name in wb._kw_block_rows("가게M", "상품M") if not name]
    assert blanks, "빈 키워드행이 있어야(사전조건)"
    dcol = max(wb._date_col.get("가게M", {}).values(), default=8)
    ws.cell(blanks[0], dcol, "50위")
    # (c) 판매중지 블록(비고=⛔ 판매중지 검증용) — 대장에서 빠짐
    wb.ensure_product_block("가게M", "상품D", config.KIND_PERSONAL, ["kwd"])
    wb.set_discontinued("가게M", "상품D", True)
    wb.apply_style()
    # 검증 (a) 판매가·판매상태 자동 보정
    assert ("가게M", "상품M", config.M_SALE_PRICE) in wb._metric_row, "판매가행 미보정(항목4/6)"
    assert ("가게M", "상품M", config.M_SALE_STATUS) in wb._metric_row, "판매상태행 미보정(항목4/6)"
    # 검증 (b) 빈 키워드행 낡은 순위값 삭제
    ws = wb.wb["가게M"]
    mc = ws.max_column
    stale = [(r, c) for r, name in wb._kw_block_rows("가게M", "상품M") if not name
             for c in range(8, mc + 1) if ws.cell(r, c).value not in (None, "")]
    assert not stale, f"빈 키워드행 낡은순위 잔존(항목5): {stale}"
    # 검증 (c) 비고 소헤더 = 관리대장 판매상태
    def _sub_g(pname):
        hr = next(r for r in wb._date_rows["가게M"] if _key(ws.cell(r, 3).value) == pname)
        kh = next(r for r in range(hr, ws.max_row + 1)
                  if _key(ws.cell(r, 1).value) == "키워드")
        return _norm(ws.cell(kh, 7).value)
    assert _sub_g("상품M") == "판매중", f"비고=판매중 아님(항목3): {_sub_g('상품M')}"
    assert _sub_g("상품D") == "⛔ 판매중지", f"판매중지 블록 비고 오류: {_sub_g('상품D')}"
    # 검증 (d) 항목2 product_url = vendorItemId 기반(미입고·판매자배송 커버) — 라이브 실증: vid만으로 상품페이지 열림
    wb.set_product_vids("가게M", "상품M", ["V100"])
    wb.set_product_pid("가게M", "상품M", "P900")
    assert wb.product_url("가게M", "상품M") == "https://www.coupang.com/vp/products/P900?vendorItemId=V100", \
        f"pid+vid 정규 URL 오류: {wb.product_url('가게M','상품M')}"
    wb.ensure_product_block("가게M", "미입고품", config.KIND_CONTRACT, ["kw"])   # pid 없음(미입고/판매자배송)
    wb.set_product_vids("가게M", "미입고품", ["V200"])
    # pid 없으면 vid-only URL 은 실측상 서버오류(/0)·301 → 노출명 검색 폴백(불가피 조건부, 2026-09-27). 근본=수집으로 pid 확보(#8)
    assert "np/search?q=" in wb.product_url("가게M", "미입고품"), \
        f"pid 없으면 검색 폴백이어야(vid-only URL 불가): {wb.product_url('가게M','미입고품')}"
    wb.ensure_product_block("가게M", "미매칭품", config.KIND_PERSONAL, ["kw"])   # vid 없음
    assert "np/search?q=" in wb.product_url("가게M", "미매칭품"), "vid 없으면 검색 폴백이어야"
    _ok("자가치유: 판매가/판매상태 보정 · 빈 키워드행 낡은순위 삭제 · 비고=판매중/판매중지 · product_url=vid기반(미입고/판매자배송 커버)")


def t1_invalid_product_name():
    print("[15] 상품명 아닌 행('--' 등) 파싱 제외 — 블록/시트/계정목록 생성 안 함(소유자 2026-09-26)")
    from coupang_analytics.input_list import parse_input_rows
    rows = [
        ["대표자명", "사업자명", "계정아이디", "상품명"],       # 헤더
        ["김대표", "벅스", "bux1004", "보냉백 BG001"],
        ["", "", "", "--"],            # 상품명 아님(자리표시)
        ["", "", "", "  -  "],         # 공백+대시만 = 상품명 아님
        ["", "", "", "변신큐브 A003"],
    ]
    il = parse_input_rows(rows)
    a = next(x for x in il.accounts if x.account_id == "bux1004")
    names = [p.name for p in a.products]
    assert names == ["보냉백 BG001", "변신큐브 A003"], f"상품명 아닌 행 미제외: {names}"
    # 자리표시는 ledger_products 에도 없어야(완전삭제 판정 오염·기존 잔재 블록 reconcile 삭제 유도)
    assert not any("-" == p or "--" == p for p in a.ledger_products), \
        f"자리표시가 ledger_products 에 포함됨: {a.ledger_products}"
    assert "보냉백 BG001" in a.ledger_products, "실상품명 누락"
    _ok("상품명 아님('--'·기호만) 파싱 제외 · ledger_products 미포함(잔재 블록 reconcile 삭제 유도)")


def t1_multiline_product_name():
    print("[C] 여러 줄 대장 상품명 — 첫 줄만 채택(담당자가 '담당자명\\n\\n(노출명)' 입력 시 중복 블록 방지, 2026-09-27)")
    from coupang_analytics.input_list import parse_input_rows
    rows = [
        ["대표자명", "사업자명", "계정아이디", "상품명"],       # 헤더
        ["김대표", "비엔케이", "bnk01", "손목마사지기 W102\n\n(디프 3D 에어 온열 손목 발목 마사지기)"],
        ["", "", "", "근막마사지기 MS007\n\n(&picks 전동 근막 마사지기 MS007)"],
        ["", "", "", "정상상품 A1"],   # 여러 줄 아님 = 그대로
    ]
    il = parse_input_rows(rows)
    a = next(x for x in il.accounts if x.account_id == "bnk01")
    names = [p.name for p in a.products]
    assert names == ["손목마사지기 W102", "근막마사지기 MS007", "정상상품 A1"], \
        f"여러 줄 상품명 첫 줄 미채택(중복 블록 원인): {names}"
    # ledger_products(완전삭제 판정용)에도 첫 줄만 — 노출명 꼬리가 남으면 잔재 블록 유발
    assert "손목마사지기 W102" in a.ledger_products, "첫 줄 이름 누락"
    assert not any("\n" in p or "디프 3D" in p for p in a.ledger_products), \
        f"노출명 꼬리가 ledger_products 에 남음: {a.ledger_products}"
    _ok("여러 줄 대장 상품명 = 첫 줄(담당자명)만 채택 · 노출명 꼬리 폐기(중복 블록 방지)")


def t1_ledger_account_label():
    print("[B4·3] 대장 계정 라벨 — 사업자명 줄바꿈=한 줄 · 역기록(그로스·회사재고)도 파싱과 같은 라벨(사업자명 빈 계정)")
    from coupang_analytics import company_stock as CS
    from coupang_analytics.input_list import _find_growth_column, _growth_col_values, parse_input_rows
    # 실측(관리대장 10-12): 봄날의햇살 사업자명 셀 = '봄날의햇살⏎주식회사' → 결과 시트 이름에 줄바꿈 그대로(B4).
    # 최문석(swmall255)·하성진(lslfgh)은 사업자명 칸이 비어 라벨=대표자명인데, 역기록은 계정ID+사업자명 둘 다 있는
    # 줄에서만 사업자를 바꿔 바로 위 계정(브릿지웍스·비엔케이미디어)으로 찾음 → 최문석 그로스 재고 역기록 0건(항목 3).
    rows = [
        ["대표자명", "사업자명", "계정아이디", "상품명", "그로스 재고 (8.26 기준)", "회사보유재고"],
        ["최진하\n(최서린)", "봄날의햇살\n주식회사", "woolins", "크리스마스 풍선세트 (골드)", "", ""],
        ["백민기", "주식회사 브릿지웍스", "bws247", "스타냉동밀키트", "", ""],
        ["최문석", "", "swmall255", "전동눈썹정리기 HS0030", "5", ""],
    ]
    il = parse_input_rows(rows)
    labels = {a.account_id: a.label for a in il.accounts}
    assert labels["woolins"] == "봄날의햇살 주식회사", f"사업자명 줄바꿈이 라벨(시트명)에 남음: {labels['woolins']!r}"
    assert labels["swmall255"] == "최문석", f"사업자명 빈 계정 라벨 = 대표자명이어야: {labels['swmall255']!r}"
    header = rows[0]
    inv = {("최문석", "v30"): 69, ("주식회사 브릿지웍스", "v_kit"): 7}      # (결과 시트, VID) → 재고
    matches = {"swmall255": {"전동눈썹정리기 HS0030": ["v30"]}, "bws247": {"스타냉동밀키트": ["v_kit"]}}
    col_out, updated, _m, _u = _growth_col_values(rows, 1, 1, 2, 3, _find_growth_column(header),
                                                  lambda biz, vids: inv.get((biz, vids[0])), matches)
    assert col_out[2] == [69], f"사업자명 빈 계정(최문석) 그로스 재고가 역기록 안 됨: {col_out}"
    assert col_out[1] == [7] and updated == 2, f"다른 계정 역기록이 깨짐: {col_out} {updated}"
    _h, _c, prods = CS._ledger_rows(rows)
    by_prod = {p: b for _r, b, p, _aid in prods}   # 4번째 = 계정ID(D-072 쿠팡 상품명 매칭용)
    assert by_prod["전동눈썹정리기 HS0030"] == "최문석", f"회사재고 로그 사업자 오표기: {by_prod}"
    assert by_prod["크리스마스 풍선세트 (골드)"] == "봄날의햇살 주식회사", f"회사재고 라벨 줄바꿈: {by_prod}"
    _ok("사업자명 줄바꿈=한 줄 라벨 · 사업자명 빈 계정=대표자명 라벨로 그로스 역기록·회사재고 표기")


def t1_ledger_header_variants():
    print("[헤더] 관리대장 헤더 '대표자 (사업자)'·'상품명(관리상품명, 노출상품명)' — 소유자 2026-10-19 대장 개편")
    from coupang_analytics import company_stock as CS
    from coupang_analytics import registry_model as RM
    from coupang_analytics.input_list import parse_input_rows
    # 실측(관리대장 10-19): 헤더 '대표자명'→'대표자 (사업자)'(값 '송창호⏎(웰빙곳간)') · '상품명'→'상품명(관리상품명, 노출상품명)'
    # (값 '관리상품명⏎(노출상품명)'). 예전 코드는 헤더를 못 찾아 대장 전체를 읽지 못했다(필수 컬럼 상품명 누락).
    rows = [["", "", "", "", "그로스 재고 (자동갱신 10.19)", "회사보유재고"],
            ["대표자 (사업자)", "상품명(관리상품명, 노출상품명)", "사업자명", "계정아이디",
             "그로스 재고 (자동갱신 10.19)", "회사보유재고"],
            ["송창호\n(웰빙곳간)", "알부민 맥스\n(웰빙곳간 알부민 프리미엄 맥스 120정)", "(주)웰빙곳간", "wellbing1107", "", ""],
            ["하성진\n(lslfgh)", "토퍼 매트리스 Q", "", "lslfgh", "", ""]]
    il = parse_input_rows(rows)
    by = {a.account_id: a for a in il.accounts}
    assert set(by) == {"wellbing1107", "lslfgh"}, f"새 헤더 대장 파싱 실패: {list(by)} {il.errors}"
    assert by["wellbing1107"].representative == "송창호", f"대표자 = 괄호(사업자) 앞 이름: {by['wellbing1107'].representative!r}"
    assert by["lslfgh"].label == "하성진", f"사업자명 빈 계정 라벨 = 대표자 이름: {by['lslfgh'].label!r}"
    p = by["wellbing1107"].products[0]
    assert p.name == "알부민 맥스", f"블록 기준 = 첫 줄(관리상품명): {p.name!r}"
    assert "웰빙곳간 알부민 프리미엄 맥스 120정" in p.ledger_text, f"노출상품명이 칸 전체 문구에 없음: {p.ledger_text!r}"
    _h, _c, prods = CS._ledger_rows(rows)
    assert {(b, n) for _r, b, n, _a in prods} == {("(주)웰빙곳간", "알부민 맥스"), ("하성진", "토퍼 매트리스 Q")}, \
        f"회사재고 대장 읽기: {prods}"
    snap = RM.parse_ledger(rows, None, "셀독리스트")
    assert snap.accounts["wellbing1107"].fields["대표자명"] == "송창호", \
        f"원장 대표자명: {snap.accounts['wellbing1107'].fields['대표자명']!r}"
    assert "알부민 맥스" in snap.accounts["wellbing1107"].products, f"원장 상품: {list(snap.accounts['wellbing1107'].products)}"
    _ok("새 헤더 '대표자 (사업자)'·'상품명(관리상품명, 노출상품명)' — 앱·회사재고·원장 모두 읽음 · 대표자=괄호 앞 이름")


def t1_ledger_full_text_match():
    print("[괄호] 대장 칸 전체 문구(둘째 줄 '(노출명)' 포함)로 매칭 — 블록 기준은 첫 줄·괄호 용도는 AI 판단(2026-10-12)")
    from coupang_analytics import product_match_ai as PMA
    from coupang_analytics.input_list import Option, Product, parse_input_rows
    # 소유자(10-12): '전동눈썹정리기 HS0300'=내부관리명, 줄바꿈 뒤 '(모노노모 …)'=쿠팡 노출명. 괄호는 옵션 또는 노출명
    # (2개일 수도) → AI 가 판단. 예전엔 여러 줄 칸의 첫 줄만 남겨 노출명이 매칭에 전달되지 않았다.
    rows = [["대표자명", "사업자명", "계정아이디", "상품명"],
            ["최문석", "", "swmall255", "전동눈썹정리기 HS0300\n(모노노모 휴대용 눈썹 얼굴 잔털 정리 전동 눈썹 정리기)"],
            ["", "", "", "신형타프 R008 (블랙 Free)\n\n(캠핑 타프 아웃도어 OUTDOOR)"]]
    a = parse_input_rows(rows).accounts[0]
    assert [p.name for p in a.products] == ["전동눈썹정리기 HS0300", "신형타프 R008 (블랙 Free)"], "블록 기준=첫 줄 유지"
    assert a.products[0].ledger_text == "전동눈썹정리기 HS0300 (모노노모 휴대용 눈썹 얼굴 잔털 정리 전동 눈썹 정리기)", \
        f"대장 칸 전체 문구 보존 안 됨: {a.products[0].ledger_text!r}"
    # 상품명 동일(D-011 ①): 둘째 줄 괄호 = 쿠팡 노출명 → AI 없이 확정
    cands = [Product(name="전동눈썹정리기 HS0030", title="전동눈썹정리기 HS0030", options=[Option("", ["v30"], [])]),
             Product(name="자동센서 디스펜서 600ml", title="자동센서 디스펜서 600ml", options=[Option("", ["v53"], [])])]
    expo = {"v30": "모노노모 휴대용 눈썹 얼굴 잔털 정리 전동 눈썹 정리기"}
    asked: list = []
    out = PMA.match_ledger([a.products[0]], cands, anchors={}, vendor_ok=True, expo=expo,
                           ask=lambda s, u: asked.append(u) or {"matches": []}, today="2026-10-12")
    assert 0 in out.picks and out.picks[0].di == 0 and out.picks[0].how == "exact", \
        f"둘째 줄 노출명으로 상품명 동일 매칭 실패: {out.picks}"
    # AI 질문: 줄의 전체 문구(괄호 전부)를 보여 줘야 AI 가 괄호 용도를 판단
    lp = Product(name="자동손세정기 HB153(젤타입손세정기 HB153)",
                 ledger_text="자동손세정기 HB153(젤타입손세정기 HB153) (대용량 비접촉 자동센서 디스펜서)")
    PMA.match_ledger([lp], cands, anchors={}, vendor_ok=True, expo={},
                     ask=lambda s, u: asked.append(u) or {"matches": []}, today="2026-10-12")
    assert asked and "대용량 비접촉 자동센서 디스펜서" in asked[-1], f"AI 질문에 대장 둘째 줄이 없음: {asked[-1:]}"
    _ok("대장 전체 문구 보존(블록 기준=첫 줄)·둘째 줄 노출명으로 상품명 동일·AI 질문에 괄호 전부 전달")


def t1_growth_by_ai_match():
    print("[역기록] 그로스 재고 = ① AI 매칭 결과(대장 줄→VID)로 블록 재고 — 이름 유사도 없음·매칭 없으면 기존값 보존")
    from coupang_analytics import input_list as IL
    from coupang_analytics import match_anchor as MA
    from coupang_analytics.input_list import _find_growth_column, _growth_col_values
    rows = [["대표자명", "사업자명", "계정아이디", "상품명", "그로스 재고 (8.26 기준)"],
            ["최문석", "", "swmall255", "전동눈썹정리기 HS0300\n(모노노모 휴대용 눈썹 얼굴 잔털 정리 전동 눈썹 정리기)", "5"],
            ["", "", "", "자동손세정기 HB153(젤타입손세정기 HB153)\n(대용량 비접촉 디스펜서)", "3"],
            ["", "", "", "없는상품 Z1", "9"]]
    matches = {"swmall255": {"전동눈썹정리기 HS0300": ["v30"], "자동손세정기 HB153(젤타입손세정기 HB153)": ["v53"]}}
    inv = {"v30": 69, "v53": 0}
    col_out, n, _m, unmatched = _growth_col_values(rows, 1, 1, 2, 3, _find_growth_column(rows[0]),
                                                   lambda biz, vids: inv.get(vids[0]) if biz == "최문석" else None,
                                                   matches)
    assert col_out == [[69], [0], ["9"]] and n == 2, f"AI 매칭 결과로 역기록 안 됨: {col_out} {n}"
    assert unmatched == ["없는상품 Z1"], f"매칭 없는 줄 보고 누락: {unmatched}"
    # ① 저장 ↔ 역기록 읽기 왕복 + write_ledger_inventory(실제 워크북 블록 재고)
    d = Path(tempfile.mkdtemp())
    MA.save_match_result("swmall255", matches["swmall255"], d / MA.MATCH_RESULT_FILE)
    assert MA.load_match_results(d / MA.MATCH_RESULT_FILE) == matches, "매칭 결과 저장/읽기 불일치"
    wb = OutputWorkbook.empty()
    wb.ensure_product_block("최문석", "모노노모 휴대용 눈썹 얼굴 잔털 정리 전동 눈썹 정리기", config.KIND_CONTRACT, [])
    wb.set_product_vids("최문석", "모노노모 휴대용 눈썹 얼굴 잔털 정리 전동 눈썹 정리기", ["v30"])
    wb.set_product_metric("최문석", "모노노모 휴대용 눈썹 얼굴 잔털 정리 전동 눈썹 정리기", config.M_INVENTORY,
                          "2026-10-12", 69)

    class _Client:
        wrote: list = []

        def read_grid(self, sheet):
            return rows, None

        def write_values(self, sheet, values, start):
            self.wrote.append((start, values))
    # 대장 한 줄 = 옵션 여러 개(실측 속싸개 핑크 0·그레이 미입고 / 웰빙곳간 알파CD 첫 옵션 '3개'=미입고) →
    # 옵션별로 함께 표기 '라벨 값 / 라벨 값'(소유자 2026-10-12 1번 — 결과 시트처럼 옵션마다·합산 안 함)
    for blk, vid, val in (("손세정기 (3개)", "v53x", "미입고"), ("손세정기 (1개)", "v53", 0)):
        wb.ensure_product_block("최문석", blk, config.KIND_CONTRACT, [])
        wb.set_product_vids("최문석", blk, [vid])
        wb.set_product_metric("최문석", blk, config.M_INVENTORY, "2026-10-12", val)
    m2 = {"swmall255": {"전동눈썹정리기 HS0300": ["v30"], "자동손세정기 HB153(젤타입손세정기 HB153)": ["v53x", "v53"]}}
    orig = MA.load_match_results
    MA.load_match_results = lambda path=None: m2
    try:
        n2 = IL.write_ledger_inventory(_Client(), wb, sheet="셀독리스트")
    finally:
        MA.load_match_results = orig
    assert n2 == 2 and _Client.wrote[0][1][:2] == [[69], ["3개 미입고 / 1개 0"]], \
        f"워크북 블록 재고 역기록 실패(단일=숫자·다중옵션=옵션별 표기): {n2} {_Client.wrote[:1]}"
    _ok("① AI 매칭 결과로 그로스 재고 역기록(최문석 HS0300→69)·매칭 없는 줄 보존·결과 파일 왕복")


# ── [6] 키워드 Phase B 선정 로직 ───────────────────────────────
# 기본 = **결정적 모킹**(네이버·OpenAI 경계만 페이크, 실제 select_keywords_light 로직 그대로 실행).
#        회귀 게이트가 빠르고(<2s) 결정적이려면 실 API 호출 금지(비용·네트워크·비결정성 제거).
# 실 API 실증이 필요하면 VERIFY_REAL_API=1 로 실행하면 저장된 키로 진짜 호출(옵트인).
class _FakeNaver:
    """NaverAdApi 대역 — related_keywords_multi 만 쓰인다. 모든 힌트를 고검색량으로 되돌려
    후보 하한(≥500/≥30)을 전부 통과시켜 선정 파이프라인 전 구간이 도는지 검증한다."""

    def related_keywords_multi(self, hints):
        from coupang_analytics.kw_volume import KeywordVolume
        out = []
        for h in hints:
            h = str(h).strip()
            if h:
                out.append(KeywordVolume(keyword=h, pc=900, mobile=900, comp_idx="중간",
                                         pc_clicks=10.0, mobile_clicks=20.0, pl_avg_depth=3))
        return out

    def related_keywords(self, hint):
        return self.related_keywords_multi([hint])


def _fake_ask(_client, _model, system, user, *_a, **_kw):
    """kw_ai._ask 대역 — system 프롬프트로 호출 지점을 식별해 유효 JSON을 되돌린다.
    판정/선정은 프롬프트 안의 후보를 되받아(echo) 후보 집합과 항상 일관되게 만든다."""
    import re as _re

    from coupang_analytics import kw_ai
    if system == kw_ai._ANALYZE_SYSTEM:
        return json.dumps({"core": "테스트상품", "use": "테스트 용도",
                           "identities": ["테스트상품", "테스트제품"],
                           "attributes": ["소형"],
                           "anchors": ["테스트상품", "테스트키워드"]}, ensure_ascii=False)
    if system == kw_ai._GEN_SYSTEM:
        return json.dumps({"candidates": ["테스트상품", "테스트키워드", "테스트상품추천"]},
                          ensure_ascii=False)
    if system == kw_ai._JUDGE_SYSTEM:      # user 안 '후보 키워드: [...]' 를 되받아 CORE/RELATED 판정
        m = _re.search(r"후보 키워드:\s*(\[[^\]]*\])", user)
        cands = json.loads(m.group(1)) if m else []
        judged = [{"k": k, "label": ("CORE" if i == 0 else "RELATED"), "match": max(50, 90 - i)}
                  for i, k in enumerate(cands)]
        return json.dumps({"judged": judged}, ensure_ascii=False)
    if system == kw_ai._SELECT_SYSTEM:     # items 의 "keyword" 값을 되받아 우선순위대로 선정
        kws = _re.findall(r'"keyword":\s*"([^"]+)"', user)
        selected = [{"k": k, "role": ("REP" if i == 0 else "SALES"), "priority": i + 1}
                    for i, k in enumerate(kws)]
        return json.dumps({"selected": selected}, ensure_ascii=False)
    return "{}"


def _t2_keywords_mocked():
    print("[6] 키워드 Phase B 선정 로직 (결정적 모킹 — 네이버·OpenAI 경계만 페이크, 실 API 호출 없음)")
    from coupang_analytics import kw_ai
    orig_ask, orig_client = kw_ai._ask, kw_ai._client
    kw_ai._ask = _fake_ask
    kw_ai._client = lambda _key=None: object()   # OpenAI 인스턴스 생성 회피(오프라인)
    try:
        lines: list[str] = []
        picked = select_keywords_light("테스트상품 프리미엄 소형 30개입", _FakeNaver(),
                                       ai_key="__mock__", n=config.KW_MAX_TRACK,
                                       browser=None,
                                       log=lambda m: lines.append(m))
    finally:
        kw_ai._ask, kw_ai._client = orig_ask, orig_client
    assert picked, "선정 결과가 비었음(파이프라인 어딘가에서 후보가 전멸)"
    assert len(picked) <= config.KW_MAX_TRACK, f"선정 개수 초과: {len(picked)} > {config.KW_MAX_TRACK}"
    assert picked[0].role == "REP", f"첫 키워드 역할이 REP가 아님: {picked[0].role}"
    assert all(k.keyword.strip() for k in picked), "빈 키워드 포함"
    _ok(f"선정 로직 완주(후보조립→판정→점수압축→AI종합선정) → {len(picked)}개")
    _ok("최종: " + ", ".join(f"[{k.relevance or '?'}]{k.keyword}({k.role})" for k in picked))


# ── Tier2 (외부 네트워크·AI, 로그인 아님) — VERIFY_REAL_API=1 옵트인 ─────────────
def t2_keywords(store, il):
    if os.environ.get("VERIFY_REAL_API") != "1":
        _t2_keywords_mocked()
        return
    print("[6] 키워드 Phase B 실제 실행 (AI 앵커→네이버확장→AI판정→점수압축→AI종합선정, 브라우저 없이)")
    nj = store.get_password("__naver__")
    if not nj:
        _skip("저장된 네이버 API 키 없음 → 앱 설정 탭에서 키 넣으면 이 항목도 실증됨")
        return
    ak = store.get_password("__openai__")
    if not ak:
        _skip("저장된 OpenAI 키 없음 → AI 앵커/판정 실증 생략(AI 필수 정책)")
        return
    d = json.loads(nj)
    api = NaverAdApi(NaverCredentials(d["customer_id"], d["api_key"], d["secret_key"]))
    title = next((p.name for a in (il.accounts if il else []) for p in a.products), None)
    if not title:
        _skip("입력 상품이 없어 키워드 실증 생략")
        return
    lines: list[str] = []
    try:
        # browser=None → 쿠팡 자동완성/실노출 측정 건너뜀(순수 오프라인: 네이버+OpenAI만). Phase B 선정 경로 그대로 실행.
        picked = select_keywords_light(title, api, ak, n=config.KW_MAX_TRACK,
                                       browser=None,
                                       log=lambda m: lines.append(m))
    except Exception as exc:
        _skip(f"키워드 실행 실패({exc.__class__.__name__}: {str(exc)[:60]})")
        return
    _ok(f"제목 '{title[:40]}'")
    for m in lines:
        _ok(m.strip())
    _ok(f"최종 추적 키워드({len(picked)}): " +
        ", ".join(f"[{k.relevance or '?'}]{k.keyword}(월{k.volume},{k.grade})" for k in picked))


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


def main():
    print("=" * 60)
    print("  로그인 불필요 부분 실증 (실제 실행 — 가짜 아님)")
    print("=" * 60)
    il = t1_parse_input()
    t1_workbook()
    store = t1_credstore()
    t1_report_parse()
    t1_kind()
    t1_sale_status_flag()
    t1_representative_column()
    t1_delete_account()
    t1_merge_account()
    t1_multi_account_grouping()
    t1_validate_multi_account()
    t1_consolidate_multi_account()
    t1_preflight_sync_check()
    t1_ledger_removal_delete()
    t1_dual_status_source()
    t1_keyword_freeze_boundary()
    t1_reconcile_account_scope()
    t1_sync_discontinued_ledger()
    t1_product_id_source()
    t1_data_quality_summary()
    t1_product_match_precision()
    t1_ai_match_d009()
    t1_login_pw_candidates()
    t1_exposed_name_current()
    t1_exposed_name_wing_modify()
    t1_exposed_name_noname_capture()
    t1_no_vidless_blocks()
    t1_vidless_uncollected()
    t1_gsheet_fail_stops()
    t1_roster_follows_ledger()
    t1_file_input_keeps_accounts()
    t1_twin_vid_purge()
    t1_rep_swap_merge_keywords()
    t1_shared_exposed_option_label()
    t1_ledger_account_label()
    t1_ledger_header_variants()
    t1_ledger_full_text_match()
    t1_growth_by_ai_match()
    t1_vid_source_option_split()
    t1_ledger_dedup()
    t1_date_columns()
    t1_inventory_missing_error()
    t1_promo_effect()
    t1_promo_sheet_start()
    t1_apply_style_migrations()
    t1_invalid_product_name()
    t1_multiline_product_name()
    t1_proxy_pool()
    t1_power_keep_awake()
    t1_coupang_check_compute()
    t1_kw_competition_query()
    t2_keywords(store, il)
    print("=" * 60)
    print("  [완료] 로그인 불필요 부분 실증 종료")
    print("=" * 60)


if __name__ == "__main__":
    main()
