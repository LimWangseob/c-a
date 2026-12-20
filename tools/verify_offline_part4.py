"""오프라인 실증 — t1_multi_account_grouping ~ t2_keywords (11개).

verify_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_offline_common import _ok, _skip  # noqa: E402

import json
import os
import tempfile
from pathlib import Path
import openpyxl  # noqa: E402

from coupang_analytics import config  # noqa: E402
from coupang_analytics.kw_recommend import select_keywords_light  # noqa: E402
from coupang_analytics.kw_volume import NaverAdApi, NaverCredentials  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402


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
