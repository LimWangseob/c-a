"""오프라인 실증 — t1_parse_input ~ t1_product_match_precision (8개).

verify_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_offline_common import _REAL_INPUT, _ok, _rule_scope, _skip  # noqa: E402

import tempfile
from pathlib import Path
import openpyxl  # noqa: E402

from coupang_analytics import config  # noqa: E402
from coupang_analytics.collector import kind_of  # noqa: E402
from coupang_analytics.credstore import CredStore  # noqa: E402
from coupang_analytics.input_list import parse_input_list  # noqa: E402
from coupang_analytics.report import parse_by_option  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402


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
    from coupang_analytics.collector import sale_status_of, VendorInventoryListing, VendorInventoryOption
    from coupang_analytics.collector_model import sale_status_by_vid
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
