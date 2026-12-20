"""구글시트 검증 — t1_ledger_rows ~ t6c_content_col_widths (16개).

verify_gsheet_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_gsheet_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_gsheet_common import (  # noqa: E402
    _FakeClient, _HEAD, _HEAD_OLD7, _R, _first_pw, _ok, _sample_workbook)

import dataclasses
import os
import tempfile
import openpyxl  # noqa: E402
from openpyxl.styles import Font  # noqa: E402

from coupang_analytics import gsheet_index as gi, gsheet_stats  # noqa: E402
from coupang_analytics.gsheet_index import DATA_START0, ExistingRow, IndexRow  # noqa: E402
from coupang_analytics.input_list import Account, Product, parse_input_list, parse_input_rows  # noqa: E402


def t1_ledger_rows() -> None:
    print("[1] 관리대장 rows 파싱 + 상태 컬럼 감지")
    rows = [
        ["old", "pw", "대표A", "사업A", "acc1", "상품X"],                       # 잔여 예시행(무시)
        ["대표자명", "비밀번호", "대표자명", "사업자명", "계정아이디", "상품명", "상태",
         "마케팅시작일", "마케팅종료일", "모니터링종료일"],
        ["홍길동", "pass1", "홍길동", "가게1", "id_a", "텀블러", "정상", "2026-09-01", "2026-09-30", "2026-10-31"],
        ["", "", "", "", "", "보온병", "판매중지"],                              # 상태=판매중지 → 상품 제외
        ["김철수", "pass2", "김철수", "가게2", "id_b", "우산", "판매중"],          # '판매중'=유지
        ["이영희", "sec9", "이영희", "가게3", "id_c", "장갑", "삭제"],            # 계정행 상태=삭제 → 계정 제외
    ]
    il = parse_input_rows(rows)
    assert [a.account_id for a in il.accounts] == ["id_a", "id_b"], [a.account_id for a in il.accounts]
    # 줄이 존재하는 계정ID는 모두 ledger_account_ids(삭제/판매중지 상태여도 '줄은 있음' → 완전삭제 대상 아님)
    assert il.ledger_account_ids >= {"id_a", "id_b", "id_c"}, il.ledger_account_ids
    assert il.accounts[0].products[0].mkt_mon == "2026-10-31"
    # D-391 ③: 대장에 마케팅 열이 있으면 빈 칸도 '대장 값'(=지움 반영) · 열 자체가 없는 대장은 모름(=기존 값 유지)
    assert all(p.mkt_from_ledger for a in il.accounts for p in a.products), "마케팅 열 있는 대장 = mkt_from_ledger"
    assert il.accounts[1].products[0].mkt_start == "" and il.accounts[1].products[0].mkt_from_ledger
    il_nomkt = parse_input_rows([["대표자명", "사업자명", "계정아이디", "상품명"], ["홍길동", "가게1", "id_a", "텀블러"]])
    assert not il_nomkt.accounts[0].products[0].mkt_from_ledger, "마케팅 열 없는 대장 = 지움 판단 안 함"
    assert any("보온병" in s for s in il.struck) and any("id_c" in s for s in il.struck)
    pw = _first_pw(rows)
    assert pw["id_a"] == "pass1" and pw["id_b"] == "pass2"
    _ok("계정 2개(id_c 삭제·보온병 판매중지 제외), '판매중' 유지, 비번 추출")


def t1b_ledger_strike() -> None:
    print("[1b] 관리대장 취소선(Sheets API strike_grid) 감지 — 상태 컬럼 없이도 제외")
    from coupang_analytics.gsheet_api import _cell_strikethrough
    # 셀 dict 파싱: 셀 전체 취소선 / 부분(run) 취소선 / 없음
    assert _cell_strikethrough({"effectiveFormat": {"textFormat": {"strikethrough": True}}}) is True
    assert _cell_strikethrough({"textFormatRuns": [{"format": {"strikethrough": True}}]}) is True
    assert _cell_strikethrough({"formattedValue": "정상"}) is False
    # 상태 컬럼이 아예 없는 대장 — 취소선만으로 제외 판정
    rows = [
        ["대표자명", "사업자명", "계정아이디", "상품명"],
        ["홍길동", "가게1", "id_a", "텀블러"],
        ["", "", "", "보온병"],                 # 상품명 취소선 → 상품 제외
        ["이영희", "가게3", "id_c", "장갑"],     # 계정ID 취소선 → 계정 제외
    ]
    W = len(rows[0])
    strike = [[False] * W for _ in rows]
    strike[2][3] = True                          # '보온병' 상품명 칸(col 3) 취소선
    strike[3][2] = True                          # 'id_c' 계정ID 칸(col 2) 취소선
    il = parse_input_rows(rows, strike)
    assert [a.account_id for a in il.accounts] == ["id_a"], [a.account_id for a in il.accounts]
    assert any("보온병" in s for s in il.struck) and any("id_c" in s for s in il.struck)
    # strike_grid 미제공(None)이면 취소선 무시 → 전부 유지(하위호환)
    il2 = parse_input_rows(rows)
    assert [a.account_id for a in il2.accounts] == ["id_a", "id_c"]
    _ok("셀/부분 취소선 파싱 + 취소선-only 제외(상태 컬럼 없음) + None이면 하위호환")


def t1d_ledger_hidden_rows() -> None:
    print("[1d] 관리대장 숨긴 행(D-082·소유자 2026-10-19) — 숨긴 계정 줄=대장에 없음 · 숨긴 상품 줄=판매중지(취소선과 같음)")
    from coupang_analytics.gsheet_api import hidden_rows_from_response
    from coupang_analytics.input_list import apply_hidden_rows
    # 사용자가 숨긴 행만(필터로 가려진 행은 담당자 보기용이라 제외 — 필터 한 번에 계정 대량 삭제 방지)
    resp = {"sheets": [{"data": [{"rowMetadata": [{}, {"hiddenByUser": True}, {"hiddenByFilter": True}, {}]}]}]}
    assert hidden_rows_from_response(resp) == {2}, hidden_rows_from_response(resp)
    # 실측 10-19: 실제 대장은 **상품 줄마다 계정아이디를 반복** — 40행 (DW)커머스 헬스매트(계정ID 있음) 숨김 =
    # 그 상품만 판매중지(계정은 그대로) · 75행 lslfgh(하성진) = 그 계정 줄 **전부** 숨김 = 계정 없음.
    rows = [
        ["대표자 (사업자)", "사업자명", "계정아이디", "상품명(관리상품명, 노출상품명)"],
        ["서달원", "(DW)커머스", "dalbong1849", "햄스트링 기구 R010"],   # 2행
        ["서달원", "(DW)커머스", "dalbong1849", "헬스매트 HM001 (블랙)"],  # 3행 숨김 → 그 상품만 판매중지
        ["하성진", "", "lslfgh", "토탈사이언스"],                        # 4행 숨김
        ["", "", "", "토탈 부속상품"],                                   # 5행 숨김(같은 계정 블록) → 계정 줄 전부 숨김
        ["연다인", "벅스", "bux1004", "보냉백 BG001"],                   # 6행
        ["", "", "", "변신큐브 A003"],                                   # 7행 숨김(계정ID 없는 상품 줄) → 판매중지
    ]
    strike = [[False] * 4 for _ in rows]
    rows2, strike2 = apply_hidden_rows(rows, strike, {3, 4, 5, 7})
    il = parse_input_rows(rows2, strike2)
    assert [a.account_id for a in il.accounts] == ["dalbong1849", "bux1004"], [a.account_id for a in il.accounts]
    assert "lslfgh" not in il.ledger_account_ids, "줄이 전부 숨겨진 계정 = 줄 없음(완전 삭제 대상)"
    got = [[(p.name, p.discontinued) for p in a.products] for a in il.accounts]
    assert got == [[("햄스트링 기구 R010", False), ("헬스매트 HM001 (블랙)", True)],
                   [("보냉백 BG001", False), ("변신큐브 A003", True)]], got
    assert rows[3][2] == "lslfgh" and strike[2][3] is False, "원본 격자는 그대로(사본 반환)"
    assert apply_hidden_rows(rows, strike, set()) == (rows, strike), "숨긴 행 없으면 그대로"
    # 계정 줄 일부만 숨김 → 계정 유지(첫 줄이 숨겨져도 남은 줄이 있으면 그 계정은 대장에 있음)
    il3 = parse_input_rows(*apply_hidden_rows(rows, strike, {2}))
    assert "dalbong1849" in [a.account_id for a in il3.accounts], "일부 줄만 숨긴 계정이 사라짐"
    _ok("숨긴 줄=그 상품 판매중지 · 계정 줄이 전부 숨겨진 계정만 대장에 없음 · 필터 숨김 제외 · 원본 불변")


def t1c_real_ledger_shape() -> None:
    print("[1c] 실제 셀독리스트 구조 재현 — 행1 잔여값·행2 헤더·식별열 세로병합(상속)·우측 컬럼·취소선·판매상태")
    # 실측 구조(토탈셀러_셀독 관리 대장): 좌측에 관리열들, 우측에 대표자명/사업자명/계정아이디/비밀번호/상품명/판매상태.
    # 계정 식별열(대표자명·사업자명·계정아이디·비밀번호)은 그 계정의 여러 상품 행에 걸쳐 **세로 병합** →
    # 다운로드 xlsx/Sheets API 모두 **상단 행에만 값**, 아래 행은 빈칸 → 파서의 '빈 계정칸=상속'이 그룹핑.
    H = ["구분", "담당자", "대표자명", "사업자명", "계정아이디", "비밀번호", "상품명", "판매상태"]
    rows = [
        ["0", "박명진", "totalseller@x", "", "id@stray", "pw@stray", "", ""],   # 행1 잔여 예시값(무시)
        H,                                                                       # 행2 헤더
        ["0", "박명진", "송창호", "웰빙곳간", "wellbing", "pw1", "볶은맥문동환", ""],   # 계정A 첫 상품(식별열 값)
        ["",  "",     "",     "",       "",         "",    "알부민맥스",   ""],   # 병합 상속(빈 계정칸)
        ["",  "",     "",     "",       "",         "",    "커큐민플러스", "판매중지"],  # 상태=판매중지 → #8: 수집·순위만 제외
        ["",  "",     "",     "",       "",         "",    "퀘르세틴",     ""],   # 취소선 → #8: 수집·순위만 제외
        ["0", "박명진", "이재필", "커스텀존", "unipang",  "pw2", "불멍화로",     ""],   # 계정B 첫 상품
        ["",  "",     "",     "",       "",         "",    "NMN정",       ""],   # 병합 상속
    ]
    W = len(H)
    strike = [[False] * W for _ in rows]
    strike[5][6] = True                              # '퀘르세틴' 상품명 취소선(col 6)
    il = parse_input_rows(rows, strike)
    got = {a.account_id: [p.name for p in a.products] for a in il.accounts}
    assert list(got.keys()) == ["wellbing", "unipang"], list(got.keys())
    # #8(2026-09-27): 판매중지·취소선도 **수집 포함**(discontinued=True)·순위만 제외 → 4개 모두 파싱
    assert got["wellbing"] == ["볶은맥문동환", "알부민맥스", "커큐민플러스", "퀘르세틴"], got["wellbing"]
    disc = {p.name: p.discontinued for a in il.accounts for p in a.products}
    assert disc["커큐민플러스"] and disc["퀘르세틴"] and not disc["볶은맥문동환"], disc   # 판매중지=discontinued 플래그
    assert got["unipang"] == ["불멍화로", "NMN정"], got["unipang"]
    assert il.accounts[0].business_name == "웰빙곳간" and il.accounts[0].representative == "송창호"
    assert any("커큐민플러스" in s for s in il.struck) and any("퀘르세틴" in s for s in il.struck)
    pw = _first_pw(rows)
    assert pw.get("wellbing") == "pw1" and pw.get("unipang") == "pw2", pw
    _ok("행2 헤더·세로병합 상속·취소선+판매상태 동시제외·계정식별·비번(우측 컬럼)까지 실구조 재현 통과")


def t2_file_regression() -> None:
    print("[2] PC 엑셀 파싱 회귀(취소선 + 상태)")
    p = os.path.join(tempfile.gettempdir(), "verify_ledger.xlsx")
    wb = openpyxl.Workbook(); ws = wb.active
    ws.append(["대표자명", "사업자명", "계정아이디", "비밀번호", "상품명", "상태"])
    ws.append(["홍길동", "가게1", "id1", "pw1", "텀블러", "정상"])
    ws.append(["", "", "", "", "해지상품", "판매중지"])            # 상태 제외
    ws.append(["김철수", "가게2", "id2", "pw2", "우산", "정상"])
    ws.append(["이영", "가게3", "id3", "pw3", "장갑", "정상"])     # 계정ID 취소선 → 계정 제외
    ws.cell(5, 3).font = Font(strike=True)
    wb.save(p)
    il = parse_input_list(p)
    os.remove(p)
    assert [a.account_id for a in il.accounts] == ["id1", "id2"], [a.account_id for a in il.accounts]
    assert any("해지상품" in s for s in il.struck) and any("id3" in s for s in il.struck)
    _ok("취소선(id3)·상태(해지상품) 동시 감지, 계정 2개")


def _touched_data_mkt(req) -> set:
    uc = req.get("updateCells")
    if not uc or uc["start"].get("rowIndex", 0) < DATA_START0:
        return set()
    start = uc["start"]["columnIndex"]; ncol = len(uc["rows"][0]["values"])
    # D-109: 직원 입력 열 없음(체험단 종료일 삭제) → 데이터 행 기록이 9열(A~I) 밖으로 나가면 안 됨
    return {c for c in range(start, start + ncol) if c >= gi.N_COLS}


def t3_index_sync() -> None:
    print("[3] 계정목록 동기화 계획(plan_sync) + 마케팅열 값 미기록")
    existing = [ExistingRow(2, "A", "kA1"), ExistingRow(3, "A", "kA2"), ExistingRow(4, "B", "kB3")]
    desired = [_R("A", "상품1", "kA1", "체험단중"), _R("A", "상품4", "kA4"),
               _R("B", "상품3", "kB3"), _R("C", "상품5", "kC5")]
    plan = gi.plan_sync(existing, desired)
    kinds = {}
    for g, r in plan.updates: kinds[g] = ("upd", r.key)
    for g, r in plan.inserts: kinds[g] = ("new", r.key)
    for g, _acct in plan.discontinue: kinds[g] = ("disc", None)
    assert kinds[DATA_START0 + 0] == ("upd", "kA1")
    assert kinds[DATA_START0 + 1] == ("disc", None)          # kA2 사라짐 → 판매중지(행 보존)
    assert kinds[DATA_START0 + 2] == ("new", "kA4")          # A 그룹 끝 삽입
    assert kinds[DATA_START0 + 3] == ("upd", "kB3")
    assert kinds[DATA_START0 + 4] == ("new", "kC5")          # 새 계정 맨 아래
    band_by_acct = {r.account_id: r.band for r in desired}
    rep_by_acct = {r.account_id: r.representative for r in desired}
    reqs = gi._build_requests_for_plan(99, plan, band_by_acct, rep_by_acct)
    ins = [r["insertDimension"]["range"]["startIndex"] for r in reqs if "insertDimension" in r]
    assert ins == sorted(ins) == [DATA_START0 + 2, DATA_START0 + 4], ins
    assert not [c for r in reqs for c in _touched_data_mkt(r)], "마케팅열 값 기록 침범"
    # D-087(소유자 2026-10-19 '체험단 시트 요청일 = 계정목록 체험단 시작일'): 시작일 칸은 자동 칸 — 값 기록
    rq = gi._auto_cells_request(99, DATA_START0, IndexRow(business="b", product="p", account_id="a", status="",
                                                          key="k", promo_start="2026-09-15"))
    starts = [r["updateCells"] for r in rq if "updateCells" in r and r["updateCells"]["start"]["columnIndex"] == gi.COL_MKT_START]
    assert starts and starts[0]["rows"][0]["values"][0]["userEnteredValue"]["stringValue"] == "2026-09-15", starts
    rq0 = gi._auto_cells_request(99, DATA_START0, IndexRow(business="b", product="p", account_id="a", status="", key="k"))
    s0 = [r["updateCells"] for r in rq0 if "updateCells" in r and r["updateCells"]["start"]["columnIndex"] == gi.COL_MKT_START]
    assert s0 and "userEnteredValue" not in s0[0]["rows"][0]["values"][0], "체험단 없으면 시작일 칸 비움(자동 칸)"
    # 판매중지 행(kA2, DATA_START0+1)도 계정 밴드색으로 행 전체(A~H) 배경만 칠함(값 보존)
    disc_row = DATA_START0 + 1
    fullrow_bg = [r for r in reqs if "repeatCell" in r
                  and r["repeatCell"]["range"].get("startRowIndex") == disc_row
                  and r["repeatCell"]["range"].get("startColumnIndex", 0) == 0
                  and r["repeatCell"]["range"].get("endColumnIndex") == gi.N_COLS]
    assert len(fullrow_bg) == 1, "판매중지 행 전체 밴드색 누락"
    assert fullrow_bg[0]["repeatCell"]["fields"] == "userEnteredFormat.backgroundColor"  # 값 미기록
    # 판매중지 행 A(대표자) 셀은 그 계정 대표자로 채워짐(공란 방지) — 값+밴드색만
    rep_cells = [r for r in reqs if "updateCells" in r
                 and r["updateCells"]["start"].get("rowIndex") == disc_row
                 and r["updateCells"]["start"].get("columnIndex") == gi.COL_REP]
    assert len(rep_cells) == 1, "판매중지 행 대표자 채움 누락"
    assert rep_cells[0]["updateCells"]["rows"][0]["values"][0]["userEnteredValue"]["stringValue"] == "대표_A"
    _ok("그룹내 삽입·새계정 맨아래·판매중지=상태+계정밴드색+대표자채움(공란방지)·마케팅 E~G 값 미기록")


def t3b_full_and_incremental() -> None:
    print("[3b] sync_index 전체빌드 + 증분(FakeClient)")
    desired = [_R("A", "상품1", gi.marketing_key("A", "상품1"), "체험단중"),
               _R("A", "상품4", gi.marketing_key("A", "상품4")),
               _R("B", "상품3", gi.marketing_key("B", "상품3"))]
    fc = _FakeClient([])
    p = gi.sync_index(fc, desired)
    assert p.inserts and not p.updates and any("mergeCells" in r for r in fc.batches[0])
    assert not [c for r in fc.batches[0] for c in _touched_data_mkt(r)]
    # 구글 API 계약 방어(라이브에서 400으로 드러났던 버그 재발 방지):
    valid_merge = {"MERGE_ALL", "MERGE_ROWS", "MERGE_COLUMNS"}
    for r in fc.batches[0]:
        if "mergeCells" in r:
            assert r["mergeCells"]["mergeType"] in valid_merge, r["mergeCells"]["mergeType"]
        if "updateSheetProperties" in r:   # 제목 A1:G1 병합과 충돌하는 열 고정 금지(부분 병합 틀고정=400)
            gp = r["updateSheetProperties"]["properties"].get("gridProperties", {})
            assert gp.get("frozenColumnCount", 0) == 0, gp
    _ok("빈 시트 → 전체 생성(제목 병합=MERGE_ALL·열 고정 없음·마케팅 값 미기록)")

    existing_vals = [
        ["계정목록 · 상품 3개"], list(_HEAD),
        ["대표A", "biz_A", "A", "상품1", "2026-09-01", "2026-09-30", "", "체험단중"],
        ["대표A", "biz_A", "A", "상품2", "", "", "", "예정"],
        ["대표B", "biz_B", "B", "상품3", "", "", "", "예정"],
    ]
    fc2 = _FakeClient(existing_vals)
    p2 = gi.sync_index(fc2, desired)
    assert len(p2.inserts) == 1 and p2.inserts[0][1].product == "상품4"
    assert len(p2.discontinue) == 1                          # 상품2 사라짐
    # 제목 '상품 N개'도 증분마다 현재 수로(실측 10-12: 첫 생성 때 76 그대로·실제 88줄 — 증분이 제목을 안 씀)
    titles = [c.get("userEnteredValue", {}).get("stringValue", "") for b in fc2.batches for r in b
              if "updateCells" in r and r["updateCells"]["start"].get("rowIndex") == 0
              for row in r["updateCells"]["rows"] for c in row["values"]]
    assert "계정목록 · 상품 3개" in titles, f"증분 동기화가 제목 상품 수를 갱신 안 함: {titles}"
    # 상품 없는 계정 줄(미수집)은 상품이 아님(D-135 — 실측 11-03: 판매 중 101 인데 제목 105)
    with_blank = [*desired, dataclasses.replace(desired[0], product="", status="미수집", key="blank")]
    head = gi._title_request(0, with_blank)["updateCells"]["rows"][0]["values"][0]
    assert head["userEnteredValue"]["stringValue"] == "계정목록 · 상품 3개", head
    _ok("기존 시트(8열) → 증분(상품4 신규 삽입, 상품2 판매중지)·제목 상품 수 갱신(빈 계정 줄 제외)")

    # 옛 7열 시트 → 대표자 컬럼 자동 마이그레이션(A에 빈 열 삽입 후 증분)
    old_vals = [
        ["계정목록 · 상품 3개"], list(_HEAD_OLD7),
        ["biz_A", "상품1", "A", "2026-09-01", "2026-09-30", "", "체험단중"],
        ["biz_A", "상품2", "A", "", "", "", "예정"],
        ["biz_B", "상품3", "B", "", "", "", "예정"],
    ]
    fc3 = _FakeClient(old_vals)
    p3 = gi.sync_index(fc3, desired)
    inserted_col = any("insertDimension" in r and r["insertDimension"]["range"].get("dimension") == "COLUMNS"
                       for batch in fc3.batches for r in batch)
    assert inserted_col, "옛 7열 → 대표자 열 삽입(마이그레이션) 누락"
    assert len(p3.inserts) == 1 and p3.inserts[0][1].product == "상품4"
    assert len(p3.discontinue) == 1

    # 항목④: 옛 열순서(상품 C·계정ID D) 8열 시트 → moveDimension 으로 계정ID 를 C 로 물리 이전 후 정상 매칭
    old_order = [
        ["계정목록 · 상품 3개"],
        ["대표자", "사업자", "상품명(클릭 이동)", "계정ID", "체험단 시작일", "체험단 종료일", "모니터링 종료일", "상태"],
        ["대표A", "biz_A", "상품1", "A", "", "", "", "예정"],       # 옛 순서: C=상품·D=계정ID
        ["대표B", "biz_B", "상품3", "B", "", "", "", "예정"],
    ]
    fc4 = _FakeClient(old_order)
    p4 = gi.sync_index(fc4, desired)
    moved = any("moveDimension" in r and r["moveDimension"]["source"].get("dimension") == "COLUMNS"
                for batch in fc4.batches for r in batch)
    assert moved, "옛 열순서(상품 C·계정ID D) → 계정ID 를 C 로 moveDimension 마이그레이션 누락"
    assert len(p4.inserts) == 1 and p4.inserts[0][1].product == "상품4"   # 이전 후 상품1/3 매칭·상품4만 신규
    assert len(p4.discontinue) == 0
    _ok("항목④ 옛 열순서(상품C·계정ID D) → moveDimension 으로 계정ID를 C로 이전·매칭 정상")
    assert len(p3.inserts) == 1 and p3.inserts[0][1].product == "상품4"   # 삽입 후 위치 매칭 정상
    assert len(p3.discontinue) == 1
    _ok("옛 7열 시트 → 대표자 열 자동 삽입(마이그레이션) 후 증분 정상")


def t3d_grid_autogrow() -> None:
    print("[3d] 그리드 자동 확장 — 여유 없으면 삽입 전 appendDimension(라이브 400 방지), 있으면 안 함")
    desired = [_R("A", "상품1", gi.marketing_key("A", "상품1")),
               _R("A", "상품9", gi.marketing_key("A", "상품9")),        # 신규 → 삽입
               _R("B", "상품3", gi.marketing_key("B", "상품3"))]
    existing_vals = [
        ["계정목록 · 상품 2개"], list(_HEAD),
        ["대표A", "biz_A", "A", "상품1", "", "", "", "예정"],
        ["대표B", "biz_B", "B", "상품3", "", "", "", "예정"],
    ]
    # 그리드가 데이터로 꽉 참(rowCount=4=헤더2+데이터2) → 신규 삽입이 그리드 끝을 넘어 400 위험 → 확장 필요
    fc = _FakeClient(existing_vals, row_count=4)
    gi.sync_index(fc, desired)
    grow = [r for b in fc.batches for r in b if "appendDimension" in r]
    assert grow, "여유 없는 그리드인데 appendDimension(행 확장) 누락 — insertDimension 400 재발 위험"
    assert grow[0]["appendDimension"]["dimension"] == "ROWS" and grow[0]["appendDimension"]["length"] > 0
    _ok("여유 없는 그리드 → 삽입 전 행 자동 확장(appendDimension)")

    fc2 = _FakeClient(existing_vals, row_count=1000)          # 여유 충분 → 확장 불필요
    gi.sync_index(fc2, desired)
    grow2 = [r for b in fc2.batches for r in b if "appendDimension" in r]
    assert not grow2, "여유 충분한데 불필요한 그리드 확장(멱등성 위반)"
    _ok("여유 충분한 그리드 → 확장 안 함")

    # 열 확장: 옛 계정목록이 N_COLS(체험단효과 I열=9) 보다 좁으면 기록 전 COLUMNS 확장(라이브 400 방지)
    fc3 = _FakeClient(existing_vals, row_count=1000, col_count=8)
    gi.sync_index(fc3, desired)
    cgrow = [r for b in fc3.batches for r in b
             if r.get("appendDimension", {}).get("dimension") == "COLUMNS"]
    assert cgrow and cgrow[0]["appendDimension"]["length"] == gi.N_COLS - 8, "좁은 그리드 열 확장 누락(400 재발)"
    fc4 = _FakeClient(existing_vals, row_count=1000, col_count=gi.N_COLS)   # 이미 충분
    gi.sync_index(fc4, desired)
    assert not [r for b in fc4.batches for r in b
                if r.get("appendDimension", {}).get("dimension") == "COLUMNS"], "충분한 열인데 불필요 확장"
    _ok("좁은 열 그리드 → 체험단효과 I열 기록 전 열 자동 확장(넓으면 안 함)")


def t3e_delete_renamed() -> None:
    print("[3e] 일원화 옛 이름 정리(delete_renamed_accounts) — 같은 계정ID 공유해도 옛 이름 행만 삭제")
    vals = [
        ["계정목록 · 상품 3개"], list(_HEAD),
        ["이종훈", "이종훈", "oopean", "옛상품", "체험", "", "", "판매중지"],   # 옛 이름(삭제 대상)
        ["이종훈", "원더폴리", "oopean", "신상품", "체험", "", "", "예정"],     # 새 이름(계정ID·대표자 동일·보존)
        ["대표B", "가게B", "idB", "상품3", "", "", "", "예정"],
    ]
    fc = _FakeClient(vals, titles=["계정목록", "이종훈", "원더폴리", "가게B"])
    n = gi.delete_renamed_accounts(fc, [("이종훈", "oopean")])
    del_rows = [r for b in fc.batches for r in b
               if "deleteDimension" in r and r["deleteDimension"]["range"]["dimension"] == "ROWS"]
    del_sheets = [r for b in fc.batches for r in b if "deleteSheet" in r]
    assert len(del_rows) == 1, del_rows                                   # 이종훈 행 1개만(원더폴리 아님)
    assert del_rows[0]["deleteDimension"]["range"]["startIndex"] == 2     # 0-based 격자행(옛 이름 행)
    assert len(del_sheets) == 1 and del_sheets[0]["deleteSheet"]["sheetId"] == fc._ids["이종훈"]
    # 새 이름(원더폴리)·타 계정 통계 시트 미접촉
    assert not any(r for b in fc.batches for r in b if "deleteSheet" in r
                   and r["deleteSheet"]["sheetId"] in (fc._ids["원더폴리"], fc._ids["가게B"]))
    assert n == 2
    _ok("계정ID(oopean) 공유해도 사업자명(B)로 옛 이름 '이종훈' 행·통계 시트만 삭제·원더폴리 보존")


def t3f_find_renamed_orphans() -> None:
    print("[3f] 구글에만 남은 옛 이름 통계 시트 찾기(find_renamed_orphans) — D-080 실측 10-19 최문석·봄날의햇살⏎주식회사")
    vals = [
        ["계정목록 · 상품 3개"], list(_HEAD),
        ["최문석", "최문석", "swmall255", "눈썹정리기", "", "", "", "예정"],             # 옛 이름 행(마스터엔 셀와니)
        ["최진하", "봄날의햇살 주식회사", "woolins", "풍선", "", "", "", "예정"],          # 줄바꿈 옛 시트 = 공백 무시로 계정 확인
        ["대표X", "유령상호", "nobody", "상품", "", "", "", "예정"],                     # 마스터에 없는 계정 → 건드리지 않음
    ]
    titles = ["계정목록", "통합판매현황", "셀와니", "최문석", "봄날의햇살 주식회사", "봄날의햇살\n주식회사", "유령상호"]
    fc = _FakeClient(vals, titles=titles)
    logs: list[str] = []
    got = gi.find_renamed_orphans(fc, ["셀와니", "봄날의햇살 주식회사"], {"swmall255", "woolins"},
                                  skip=("통합판매현황",), on_log=logs.append)
    assert got == [("최문석", "swmall255"), ("봄날의햇살\n주식회사", "woolins")], got
    assert any("유령상호" in m for m in logs), "계정 확인 못 한 시트는 로그로 알려야"
    assert not fc.batches, "찾기만 — 삭제는 delete_renamed_accounts 담당"
    # 같은 반영에서 삭제하는 계정 시트(removed_accounts)는 skip → 잘못된 '그대로 둠' 경고 없음(실측 10-19 플랜잇·lslfgh)
    logs2: list[str] = []
    gi.find_renamed_orphans(fc, ["셀와니", "봄날의햇살 주식회사"], {"swmall255", "woolins"},
                            skip=("통합판매현황", "유령상호"), on_log=logs2.append)
    assert not any("유령상호" in m for m in logs2), logs2
    _ok("마스터에 없는 옛 이름 시트 = 계정목록 계정ID가 마스터에 있을 때만 정리 대상 · 모르는 시트는 로그만")


def t3c_delete_accounts() -> None:
    print("[3c] 삭제된 계정 완전 제거(delete_accounts) — 계정목록 행 + 통계 시트")
    vals = [
        ["계정목록 · 상품 3개"], list(_HEAD),
        ["대표A", "가게A", "idA", "상품1", "", "", "", "예정"],
        ["대표X", "가게X", "idX", "상품9", "", "", "", "예정"],     # 삭제 대상
        ["대표B", "가게B", "idB", "상품3", "", "", "", "예정"],
    ]
    fc = _FakeClient(vals, titles=["계정목록", "가게A", "가게X", "가게B"])
    n = gi.delete_accounts(fc, [("가게X", "idX")])
    # 계정목록 행 삭제 요청 + 통계 시트 삭제 요청
    del_rows = [r for b in fc.batches for r in b
               if "deleteDimension" in r and r["deleteDimension"]["range"]["dimension"] == "ROWS"]
    del_sheets = [r for b in fc.batches for r in b if "deleteSheet" in r]
    assert len(del_rows) == 1, del_rows                                   # idX 행 1개
    assert del_rows[0]["deleteDimension"]["range"]["startIndex"] == 3     # 0-based 격자행(가게X)
    assert len(del_sheets) == 1 and del_sheets[0]["deleteSheet"]["sheetId"] == fc._ids["가게X"]
    assert n == 2
    # 삭제 안 할 계정은 안 건드림
    assert not any(r for b in fc.batches for r in b if "deleteSheet" in r
                   and r["deleteSheet"]["sheetId"] in (fc._ids["가게A"], fc._ids["가게B"]))
    _ok("계정목록 idX 행 1개 + 통계 시트 '가게X' 삭제·타 계정 미접촉")


def t4_marketing_merge() -> None:
    print("[4] 마케팅 역방향 머지(read_marketing/apply_marketing)")
    values = [
        ["계정목록 · 상품 3개"], list(_HEAD),
        ["대표A", "가게A", "idA", "텀블러", "2026-09-01", "2026-09-30", "2026-10-31", "체험단중"],
        ["대표A", "가게A", "idA", "보온병", "", "", "", "예정"],        # 마케팅 없음 → 스킵
        ["대표B", "가게B", "idB", "우산", "2026-09-10", "", "", "예정"],
    ]
    fc = _FakeClient(values)
    m = gi.read_marketing(fc)
    assert gi.marketing_key("idA", "텀블러") in m and gi.marketing_key("idA", "보온병") not in m
    accts = [Account("idA", "대표A", "가게A", products=[Product("텀블러"), Product("보온병")]),
             Account("idB", "대표B", "가게B", products=[Product("우산")])]
    n = gi.apply_marketing(accts, m)
    # D-087: 시작일 칸은 체험단 시트 자동값이라 되읽지 않음(되읽으면 마케팅 시작일 → 3일 주기 수집이 켜짐)
    assert n == 1, n                                          # 우산(시작일만 있음) = 직원 입력 없음
    # D-106: 모니터링 종료일 열 삭제 → 옛 시트에 값이 남아 있어도 읽지 않음(모니터링 = '')
    assert accts[0].products[0].mkt_start == "" and accts[0].products[0].mkt_mon == ""
    assert accts[0].products[0].mkt_end == "2026-09-30" and accts[1].products[0].mkt_start == ""
    mon_only = [["계정목록"], list(_HEAD), ["대표A", "가게A", "idA", "텀블러", "", "", "2026-10-31", "예정"]]
    assert gi.read_marketing(_FakeClient(mon_only)) == {}    # 모니터링만 있는 행 = 직원 입력 없음
    assert gi.read_marketing(_FakeClient([])) == {}          # 시트 없으면 빈 dict
    _ok("직원 입력(체험단 종료일) 반영·시작일 칸(자동)·모니터링(D-106 삭제) 되읽지 않음·미입력 스킵·시트 없으면 빈 dict")


def t5_stats_mirror() -> None:
    print("[5] 통계 시트 미러링(worksheet_to_requests) + 등록명 보존")
    wb = _sample_workbook()
    assert wb.registered_name("가게A", "텀블러") == "텀블러"
    assert wb.set_display_name("가게A", "텀블러", "스텐 텀블러 500ml")
    assert wb.registered_name("가게A", "스텐 텀블러 500ml") == "텀블러"   # 노출명 변경에도 등록명 보존

    ws = wb.wb["가게A"]
    reqs = gsheet_stats.worksheet_to_requests(ws, 42, index_gid=7, doc_id="DOC1")
    kinds = [next(iter(r)) for r in reqs]
    for need in ("unmergeCells", "updateSheetProperties", "updateCells", "mergeCells"):
        assert need in kinds, (need, kinds)
    gp = next(r for r in reqs if "updateSheetProperties" in r)["updateSheetProperties"]["properties"]["gridProperties"]
    assert gp["frozenRowCount"] == 1 and gp["frozenColumnCount"] == 7, gp   # freeze_panes 'H2'
    for r in reqs:                       # 병합 타입 유효값(라이브 400 방지) — 통계는 7열 전체 고정이라 병합 안 잘림
        if "mergeCells" in r:
            assert r["mergeCells"]["mergeType"] in {"MERGE_ALL", "MERGE_ROWS", "MERGE_COLUMNS"}
    flat = str(next(r for r in reqs if "updateCells" in r))
    # 모바일 앱(소유자 2026-10-23): 상대 링크 '#gid=' 는 앱에서 안 열림 → 파일 전체 주소 + 탭(구글 '시트 링크 복사' 형식)
    assert "https://docs.google.com/spreadsheets/d/DOC1/edit?gid=7#gid=7&range=A1" in flat and "계정목록으로 이동" in flat
    assert 'HYPERLINK("#gid' not in flat, "상대 링크(#gid) 남음 — 모바일에서 안 열림"
    try:
        gsheet_stats.worksheet_to_requests(ws, 42, index_gid=7)
        raise AssertionError("파일 ID 없이 내부 링크를 만들면 안 됨(상대 링크로 조용히 대체 금지)")
    except ValueError:
        pass
    # 항목3: 상품명 헤더의 **외부 쿠팡 링크**가 =HYPERLINK 로 미러링(내부 점프뿐 아니라 http 외부 링크도)
    wb.set_product_pid("가게A", "스텐 텀블러 500ml", "98765")
    wb.apply_style()
    reqs2 = gsheet_stats.worksheet_to_requests(wb.wb["가게A"], 42, index_gid=7, doc_id="DOC1")
    flat2 = str(next(r for r in reqs2 if "updateCells" in r))
    assert 'HYPERLINK("https://www.coupang.com/vp/products/98765' in flat2, "상품명 외부 쿠팡 링크 미러링 실패"
    _ok("전체교체 요청(병합해제·틀고정 H2·복귀 HYPERLINK) + 등록명 보존 + 상품명 쿠팡 외부링크 미러링(항목3)")
    # D-080(실측 10-16~10-19 반영 실패 8회): 상품 블록 0개 시트(꿈꾸는아재 = 1행·틀고정 H2) → rowCount 1 = 고정 1행 →
    # Google 400 "You can't freeze all visible rows" 로 그 뒤 시트·계정목록 반영이 전부 멈췄다. 고정보다 한 줄·한 칸 크게.
    import openpyxl
    empty = openpyxl.Workbook().active
    empty.cell(1, 1, "계정목록으로 이동")
    empty.freeze_panes = "H2"
    gp0 = next(r for r in gsheet_stats.worksheet_to_requests(empty, 43)
               if "updateSheetProperties" in r)["updateSheetProperties"]["properties"]["gridProperties"]
    assert gp0["rowCount"] > gp0["frozenRowCount"] and gp0["columnCount"] > gp0["frozenColumnCount"], \
        f"빈 시트 = 모든 행/열 고정(400): {gp0}"
    _ok("상품 0개 시트(1행·틀고정 H2) = 고정보다 한 줄·한 칸 큰 그리드(Google 400 방지)")


def t6_roster_from_workbook() -> None:
    print("[6] roster_from_workbook — 등록명 기반 안정키·노출명 표시·통계링크")
    wb = _sample_workbook()
    wb.set_display_name("가게A", "텀블러", "스텐 텀블러 500ml")
    roster = gi.roster_from_workbook(wb, {"가게A": 42})
    r0 = next(r for r in roster if r.product)
    assert r0.business == "가게A" and r0.account_id == "idA"
    assert r0.representative == "홍길동"                                  # A=대표자(관리대장)
    assert r0.product == "스텐 텀블러 500ml"                              # C=노출명(표시)
    assert r0.key == gi.marketing_key("idA", "텀블러")                    # 안정키=계정ID+등록명(노출명 아님)
    assert r0.link_gid == 42 and r0.link_row is not None
    assert r0.promo_start == "", "체험단 없으면 시작일 공란"
    wb.set_promo_start("가게A", "스텐 텀블러 500ml", "2026-09-15")                 # D-087 체험단 시트 자동 시작일
    assert next(r for r in gi.roster_from_workbook(wb, {"가게A": 42}) if r.product).promo_start == "2026-09-15"
    # 상품 링크 수식 = 사업자 통계시트(#gid)+블록 헤더행. ⚠ '계정목록!A1' 자가참조 아님(어제 gsheet 버그).
    _cell = gi._product_cell(r0, "DOC1")
    _fml = _cell["userEnteredValue"]["formulaValue"]
    assert _fml == (f'=HYPERLINK("https://docs.google.com/spreadsheets/d/DOC1/edit?gid=42#gid=42&range=A{r0.link_row}",'
                    f'"{r0.product}")'), _fml   # 모바일 앱에서도 열리는 전체 주소(2026-10-23)
    try:
        gi._product_cell(r0, "")
        raise AssertionError("파일 ID 없이 상품 링크를 만들면 안 됨")
    except ValueError:
        pass
    assert "!A1" not in _fml and "계정목록" not in _fml, _fml   # 자기 탭 A1 자가참조(버그) 아님
    # 사업자별 바탕색 밴딩: 인접 사업자는 다른 색 + 팔레트 길이마다 순환(행 전체 A~G 동일색)
    assert gi._band_fill(0) != gi._band_fill(1) != gi._band_fill(2)          # 인접 밴드는 서로 다름
    assert gi._band_fill(0) == gi._band_fill(len(gi._BAND_FILLS))            # 팔레트 길이마다 순환
    reqs = gi._auto_cells_request(1, DATA_START0, IndexRow("사업B", "상품", "idB", "예정", "k", band=1))
    bg_cols = set()
    for rq in reqs:
        uc = rq["updateCells"]; start = uc["start"]["columnIndex"]
        for j, cell in enumerate(uc["rows"][0]["values"]):
            if cell.get("userEnteredFormat", {}).get("backgroundColor"):
                bg_cols.add(start + j)
    assert bg_cols == {0, 1, 2, 3, 4, 5, 6, 8}, bg_cols   # D-109: A~G(대표자·사업자·계정ID·상품·상태·회사재고·그로스) + I(체험단효과) · H 체험단 시작일 바탕은 _mkt_fill_request
    # D-106: 회사보유재고(F) = 칸 안 줄바꿈(옆 칸으로 넘어가지 않게) · 상태(E) = 상품명 바로 오른쪽
    vals = reqs[0]["updateCells"]["rows"][0]["values"]
    assert vals[gi.COL_STATUS]["userEnteredValue"]["stringValue"] == "예정", vals[gi.COL_STATUS]
    assert vals[gi.COL_STOCK]["userEnteredFormat"].get("wrapStrategy") == "WRAP", vals[gi.COL_STOCK]
    assert "userEnteredFormat.wrapStrategy" in reqs[0]["updateCells"]["fields"]
    # I열 체험단효과 색: 개선=연초록·악화=연적색·그외=밴드색(값도 기록)
    def _promo_cell(verdict):
        rq = gi._auto_cells_request(1, DATA_START0,
                                    IndexRow("s", "p", "id", "예정", "k", band=2,
                                             promo_effect="판매 +38% · 순위 32→18 ↑", promo_verdict=verdict))
        pc = next(r for r in rq if r["updateCells"]["start"]["columnIndex"] == gi.COL_PROMO)
        v = pc["updateCells"]["rows"][0]["values"][0]
        return v["userEnteredValue"]["stringValue"], v["userEnteredFormat"]["backgroundColor"]
    txt, up_bg = _promo_cell("up")
    assert txt == "판매 +38% · 순위 32→18 ↑" and up_bg == gi._PROMO_UP_FILL
    assert _promo_cell("down")[1] == gi._PROMO_DOWN_FILL
    assert _promo_cell("")[1] == gi._band_fill(2)    # 무판정 → 사업자 밴드색
    # E~G는 _mkt_fill_request가 같은 밴드색으로(행 전체 동일 바탕색) + 값은 안 건드림(repeatCell)
    mreq = gi._mkt_fill_request(1, DATA_START0, 1)
    rc = mreq["repeatCell"]
    assert rc["cell"]["userEnteredFormat"]["backgroundColor"] == gi._band_fill(1)
    assert "userEnteredValue" not in str(rc["fields"])   # 배경/정렬만 — 값 미기록(직원 입력 보존)
    _ok("노출명·안정키·통계링크 + 행 전체 사업자 밴드색(A~G, D~F는 값 보존한 채 배경만)")


def t6d_status_layout_migration() -> None:
    print("[6d] 계정목록 옛 11열·10열 → 새 9열(D-106·D-109: 모니터링·체험단 종료일 삭제·상태=상품명 오른쪽·행 고정 2·그로스재고 헤더 2줄)")
    old11 = ["대표자", "사업자", "계정ID", "상품명(클릭 이동)", "회사보유재고", "그로스재고 (자동갱신 10.20)",
             "체험단 시작일", "체험단 종료일", "모니터링 종료일", "상태", "체험단효과"]
    vals = [["계정목록 · 상품 2개"], list(old11),
            ["대표A", "가게A", "idA", "텀블러", "검단 , 5개", 3, "2026-09-01", "2026-09-30", "", "예정", "순위 9→3 ↑"],
            ["대표A", "가게A", "idA", "보온병", "", 0, "", "", "", "⛔ 판매중지", ""]]
    fc = _FakeClient(vals, col_count=26, merges=[(0, 1, 0, 11)])
    logs: list = []
    gi._ensure_status_layout(fc, "계정목록", fc.sheet_id("계정목록"), on_log=logs.append)
    hdr = fc._v[1]
    assert "모니터링 종료일" not in hdr and "체험단 종료일" not in hdr and hdr[gi.COL_STATUS] == "상태", hdr
    assert hdr[gi.COL_STOCK] == "회사보유재고" and hdr[gi.COL_MKT_START] == "체험단 시작일" and hdr[gi.COL_PROMO] == "체험단효과", hdr
    row = fc._v[2]   # 값이 열과 함께 이동(체험단 시작일·체험단효과 보존)
    assert (row[gi.COL_STATUS], row[gi.COL_STOCK], row[gi.COL_MKT_START], row[gi.COL_PROMO]) == \
        ("예정", "검단 , 5개", "2026-09-01", "순위 9→3 ↑"), row
    assert fc._v[3][gi.COL_STATUS] == "⛔ 판매중지", fc._v[3]
    assert (0, 1, 0, gi.N_COLS) in fc._merges, f"제목 재병합(A1:J1) 안 됨: {fc._merges}"
    assert any("'모니터링 종료일'" in m and "값 0칸" in m for m in logs) and \
        any("'체험단 종료일'" in m and "값 1칸" in m for m in logs), logs
    # D-106 10열(체험단 종료일 남음) → 9열: 종료일 열만 지움(상태는 이미 E)
    new10 = ["대표자", "사업자", "계정ID", "상품명(클릭 이동)", "상태", "회사보유재고", "그로스재고\n(자동갱신 10.21)",
             "체험단 시작일", "체험단 종료일", "체험단효과"]
    fc10 = _FakeClient([["계정목록"], list(new10), ["대표A", "가게A", "idA", "텀블러", "", "", 3, "2026-09-01", "", "순위 9→3 ↑"]],
                       col_count=26, merges=[(0, 1, 0, 10)])
    gi._ensure_status_layout(fc10, "계정목록", fc10.sheet_id("계정목록"))
    assert fc10._v[1][gi.COL_PROMO] == "체험단효과" and len([h for h in fc10._v[1] if h]) == gi.N_COLS, fc10._v[1]
    assert fc10._v[2][gi.COL_MKT_START] == "2026-09-01" and fc10._v[2][gi.COL_PROMO] == "순위 9→3 ↑", fc10._v[2]
    n = len(fc.batches)
    gi._ensure_status_layout(fc, "계정목록", fc.sheet_id("계정목록"))   # 멱등 — 이미 새 배치면 손대지 않음
    assert len(fc.batches) == n, "새 배치인데 다시 이전함"
    # 증분 동기화 = 행 고정 2 매번 보정 · 그로스재고 헤더 2줄(줄바꿈 허용)
    reqs = gi._build_requests_for_plan(7, gi.SyncPlan(updates=[], inserts=[], discontinue=[], total_rows=0),
                                       growth_asof="10.21")
    fz = [r["updateSheetProperties"] for r in reqs if "updateSheetProperties" in r]
    assert fz and fz[0]["properties"]["gridProperties"] == {"frozenRowCount": 2}, fz   # 열 고정은 안 건드림(병합 400)
    head = reqs[0]["updateCells"]["rows"][0]["values"]
    assert head[gi.COL_GROWTH]["userEnteredValue"]["stringValue"] == "그로스재고\n(자동갱신 10.21)", head[gi.COL_GROWTH]
    assert head[gi.COL_GROWTH]["userEnteredFormat"]["wrapStrategy"] == "WRAP"
    _ok("모니터링 열 삭제·상태 E로 이동(값 함께)·제목 재병합·멱등 + 증분마다 행 고정 2·그로스재고 헤더 2줄")


def t6c_content_col_widths() -> None:
    print("[6c] 셀 폭 내용길이 자동맞춤(_col_width_requests) — 긴 상품명=넓게(상한)·짧은 계정ID=좁게·마케팅 고정 (항목④)")
    short = IndexRow(business="가", product="짧", account_id="id1", status="예정", key="k")
    long_prod = "아주아주기이이인상품명" * 4                      # 매우 긴 노출명
    longr = IndexRow(business="사업자명아주긴것", product=long_prod, account_id="acct_아주_긴_계정ID_1234567890",
                     status="예정", key="k", representative="대표자아주긴이름",
                     promo_effect="판매 +38% · 순위 32→18 ↑")
    reqs = gi._col_width_requests(7, [short, longr])
    px = {r["updateDimensionProperties"]["range"]["startIndex"]:
          r["updateDimensionProperties"]["properties"]["pixelSize"] for r in reqs}
    # 상품명(D=COL_PRODUCT)=긴 내용 → 최대 클램프, 계정ID(C=COL_ACCOUNT)=상한 클램프(긴 것도 max 이하)
    assert px[gi.COL_PRODUCT] == gi._COL_W_MAX[gi.COL_PRODUCT], f"긴 상품명 폭 상한 아님: {px[gi.COL_PRODUCT]}"
    assert px[gi.COL_ACCOUNT] <= gi._COL_W_MAX[gi.COL_ACCOUNT], "계정ID 폭 상한 초과"
    assert px[gi.COL_PRODUCT] > px[gi.COL_ACCOUNT], "상품명이 계정ID보다 넓어야(내용 기반)"
    # 마케팅 E~G=고정
    assert px[gi.COL_MKT_START] == gi._COL_W_MKT[gi.COL_MKT_START], "마케팅 열은 고정 폭"
    # 짧은 내용만이면 최소 클램프
    reqs2 = gi._col_width_requests(7, [short])
    px2 = {r["updateDimensionProperties"]["range"]["startIndex"]:
           r["updateDimensionProperties"]["properties"]["pixelSize"] for r in reqs2}
    assert px2[gi.COL_ACCOUNT] >= gi._COL_W_MIN[gi.COL_ACCOUNT], "짧은 내용 최소 폭 미달"
    _ok("긴 상품명=상한·계정ID 좁게·상품명>계정ID·마케팅 고정·짧은 내용=최소 클램프")
