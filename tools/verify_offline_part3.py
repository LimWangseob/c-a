"""오프라인 실증 — t1_reconcile_account_scope ~ t1_preflight_sync_check (12개).

verify_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_offline_common import _ok  # noqa: E402

import tempfile
from pathlib import Path
import openpyxl  # noqa: E402

from coupang_analytics import config  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402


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
