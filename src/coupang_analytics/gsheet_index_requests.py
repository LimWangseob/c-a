"""결과 구글시트 '계정목록' — 열 배치·행 계획·서식 요청 만들기(시트 읽기·쓰기 없음).

gsheet_index.py 에서 분리(800줄 상한 D-068 · 행동 불변). gsheet_index 가 다시 import 해 공개 API 를 그대로 유지한다.
"""
from __future__ import annotations

from dataclasses import dataclass


from .gsheet import sheet_link

# 열 인덱스(0-based)
COL_REP = 0                                    # 대표자(2026-09-17 추가)
COL_BUSINESS, COL_ACCOUNT, COL_PRODUCT = 1, 2, 3   # 항목④(2026-09-25): 계정ID(C)를 상품명(D) **왼쪽**으로
COL_STATUS = 4         # 상태(D-106 2026-10-21 소유자: 상품명 바로 오른쪽 — 옛 J)
COL_STOCK, COL_GROWTH = 5, 6   # 회사보유재고·그로스재고(2026-09-29) — 상태 오른쪽·자동열(마케팅 앞)
COL_MKT_START = 7      # 체험단 시작일(자동 D-087) — 모니터링 종료일(D-106)·체험단 종료일(D-109) 열은 삭제
COL_PROMO = 8          # 체험단효과(자동열, 2026-09-24)
N_COLS = 9
HEADER_ROW0 = 1        # 헤더가 있는 0-based 행(=시트 2행). 0행=제목.
DATA_START0 = 2        # 데이터 시작 0-based 행(=시트 3행)
DISCONTINUED = "⛔ 판매중지"
INDEX_SHEET_NAME = "계정목록"   # 결과 구글시트의 계정목록 시트명(openpyxl '계정 목록'과 구분 — 공백 없음)
# 헤더행(제목) = **전체 열 동일 색**(사용자 지정)으로, 데이터 행(은은한 밴드색)보다 진하게 해 명확히 구분.
# 굵은 글씨(_header_request).
_HEAD_FILL = {"red": 0.718, "green": 0.788, "blue": 0.910}  # B7C9E8 헤더 전체(진한 청회색)
# 사업자별 바탕색 밴딩(시각 구분) — **행 전체(A~G) 동일 색**, 사업자마다 다른 색으로 순환.
# 사업자 등장 순서 band(0,1,2,…)를 팔레트 길이로 나눈 나머지에 매핑 → 인접 사업자는 항상 다른 색.
# 중간 채도의 파스텔(검은 글씨 읽힘·너무 진하지 않게, 사용자 지정) + **인접이 웜↔쿨 교대**로 대비를
# 키움(짝=웜, 홀=쿨). 8개 초과 시 색이 다시 순환(웜/쿨 교대라 순환 경계도 대비 유지).
_BAND_FILLS = ({"red": 0.984, "green": 0.867, "blue": 0.753},   # 살구(웜)   FBDDC0
               {"red": 0.776, "green": 0.855, "blue": 0.953},   # 파랑(쿨)   C6DAF3
               {"red": 0.961, "green": 0.906, "blue": 0.659},   # 노랑(웜)   F5E7A8
               {"red": 0.749, "green": 0.890, "blue": 0.871},   # 청록(쿨)   BFE3DE
               {"red": 0.965, "green": 0.812, "blue": 0.871},   # 분홍(웜)   F6CFDE
               {"red": 0.804, "green": 0.910, "blue": 0.784},   # 초록(쿨)   CDE8C8
               {"red": 0.953, "green": 0.788, "blue": 0.761},   # 로즈(웜)   F3C9C2
               {"red": 0.851, "green": 0.812, "blue": 0.937})   # 라벤더(쿨) D9CFEF


def _band_fill(band: int) -> dict:
    return _BAND_FILLS[(band or 0) % len(_BAND_FILLS)]


@dataclass
class IndexRow:
    """계정목록 한 행의 **자동 열** 데이터(프로그램 산출 — 9열 전부 자동·직원 입력 열 없음 D-109)."""
    business: str            # B
    product: str             # D 표시명(노출명)
    account_id: str          # C
    status: str              # E 예: 예정/체험단중/모니터링/종료/미수집/⛔ 판매중지
    key: str                 # 안정 매칭 키(계정ID+vid 앵커). 노출명이 바뀌어도 불변
    link_gid: int | None = None   # D 하이퍼링크 대상 통계시트 gid
    link_row: int | None = None   # D 하이퍼링크 대상 행(상품 블록 헤더)
    band: int = 0            # 사업자 등장 순서 인덱스 → 바탕색 밴딩(사업자별 시각 구분)
    representative: str = ""  # A 대표자(관리대장 대표자명)
    promo_effect: str = ""   # I 체험단효과 표시문자열(예 "판매 +38% · 순위 32→18 ↑"). 없으면 공란
    promo_verdict: str = ""  # 판정: 'up'(개선=초록)·'down'(악화=적색)·''(혼조/무변화=밴드색)
    company_stock: str = ""  # F 회사보유재고(판매자배송 자체재고 '창고 , 수량개'). 없으면 공란
    growth_inv: object = ""  # G 그로스재고(로켓그로스 최신 숫자). 없으면 공란
    promo_start: str = ""    # H 체험단 시작일(자동 — 관리대장 '체험단' 시트 체험단시작일 칸·D-087·D-122). 없으면 공란


@dataclass
class ExistingRow:
    grid_row: int            # 0-based 현재 격자 행
    account_id: str
    key: str                 # A열 메모에서 읽은 안정 키(없으면 합성)


@dataclass
class SyncPlan:
    updates: list[tuple[int, IndexRow]]      # (최종 0-based 행, 데이터) — 기존 매칭행 자동열 갱신
    inserts: list[tuple[int, IndexRow]]      # (최종 0-based 행, 데이터) — 신규(빈 행 삽입 후 기록)
    discontinue: list[tuple[int, str]]       # (최종 0-based 행, 계정ID) — 상태만 ⛔ + 사업자 밴드색만
    total_rows: int                          # 최종 데이터 행 수(검증용)


def _synth_key(account_id: str, product: str) -> str:
    return f"{account_id}␟{product}"    # 메모 키가 없을 때의 폴백(계정ID+상품명)


def plan_sync(existing: list[ExistingRow], desired: list[IndexRow]) -> SyncPlan:
    """기존 행 배치와 원하는 로스터를 비교해 **갱신/삽입/판매중지** 계획을 세운다(순수 함수·테스트 가능).

    규칙: 기존 계정 순서·행 순서 보존 → 각 계정 그룹 끝에 신규 상품 삽입 → 새 계정은 맨 아래. 기존 순서는
    절대 재배치하지 않으므로 삽입만으로 마케팅 행이 안전하게 밀린다.
    """
    existing_by_key = {e.key: e for e in existing}
    desired_by_key = {d.key: d for d in desired}

    # 계정 출력 순서 = 기존 시트의 계정 등장 순서 + (기존에 없던) 신규 계정을 desired 순서로 뒤에.
    existing_acct_order: list[str] = []
    existing_by_acct: dict[str, list[ExistingRow]] = {}
    for e in existing:
        if e.account_id not in existing_by_acct:
            existing_by_acct[e.account_id] = []
            existing_acct_order.append(e.account_id)
        existing_by_acct[e.account_id].append(e)

    desired_by_acct: dict[str, list[IndexRow]] = {}
    desired_acct_order: list[str] = []
    for d in desired:
        if d.account_id not in desired_by_acct:
            desired_by_acct[d.account_id] = []
            desired_acct_order.append(d.account_id)
        desired_by_acct[d.account_id].append(d)

    acct_order = existing_acct_order + [a for a in desired_acct_order if a not in existing_by_acct]

    # 최종 슬롯 순서를 구성: ('keep', ExistingRow) | ('new', IndexRow)
    slots: list[tuple[str, object]] = []
    for acct in acct_order:
        for e in existing_by_acct.get(acct, []):          # 기존 행(순서 보존)
            slots.append(("keep", e))
        for d in desired_by_acct.get(acct, []):           # 이 계정의 신규 상품 → 그룹 끝에
            if d.key not in existing_by_key:
                slots.append(("new", d))

    updates: list[tuple[int, IndexRow]] = []
    inserts: list[tuple[int, IndexRow]] = []
    discontinue: list[int] = []
    for pos, (kind, obj) in enumerate(slots):
        grid = DATA_START0 + pos
        if kind == "keep":
            e: ExistingRow = obj  # type: ignore[assignment]
            d = desired_by_key.get(e.key)
            if d is not None:
                updates.append((grid, d))                 # 자동열 갱신(노출명/상태 변동 반영)
            else:
                discontinue.append((grid, e.account_id))  # 관리대장에서 사라짐 → 상태 ⛔ + 밴드색만
        else:
            inserts.append((grid, obj))                   # type: ignore[arg-type]
    return SyncPlan(updates=updates, inserts=inserts, discontinue=discontinue, total_rows=len(slots))


# ── Sheets API 요청 빌더 ────────────────────────────────────────────
def _s(v: str) -> dict:
    return {"userEnteredValue": {"stringValue": v}}


def _product_cell(row: IndexRow, doc_id: str) -> dict:
    """D 상품명 셀 — 통계시트 링크가 있으면 HYPERLINK 수식(전체 주소 — 모바일 앱에서도 열림), 없으면 텍스트."""
    if row.link_gid is not None and row.link_row is not None:
        loc = sheet_link(doc_id, row.link_gid, row.link_row)
        name = row.product.replace('"', '""')
        return {"userEnteredValue": {"formulaValue": f'=HYPERLINK("{loc}","{name}")'}}
    return _s(row.product)


def _stock_cell(v, bg: dict) -> dict:
    """F 회사보유재고 셀 — 값('창고 , 수량개') 있으면 문자열, 없으면 빈 값(fields 로 클리어). 칸 안에서 줄바꿈
    (D-106 — 옵션 여러 개면 옆 칸으로 넘어가 보이던 것)."""
    fmt = {**bg, "wrapStrategy": "WRAP"}
    return ({**_s(str(v)), "userEnteredFormat": fmt} if v not in (None, "")
            else {"userEnteredFormat": fmt})


def _growth_cell(v, bg: dict) -> dict:
    """F 그로스재고 셀 — 숫자면 numberValue, 아니면 빈 값(fields 로 클리어)."""
    return ({"userEnteredValue": {"numberValue": v}, "userEnteredFormat": bg}
            if isinstance(v, (int, float)) else {"userEnteredFormat": bg})


def _auto_cells_request(sheet_id: int, grid_row: int, row: IndexRow, doc_id: str = "") -> list[dict]:
    """A~G(+B열=사업자 셀에 키 메모·E 상태)·H(체험단 시작일·자동 D-087)·I(체험단효과)를 쓰는 updateCells."""
    bg = {"backgroundColor": _band_fill(row.band)}   # 사업자별 밴드색
    abcd = {
        "updateCells": {
            "start": {"sheetId": sheet_id, "rowIndex": grid_row, "columnIndex": COL_REP},
            "rows": [{"values": [
                {**_s(row.representative), "userEnteredFormat": bg},              # A 대표자
                {**_s(row.business), "note": row.key, "userEnteredFormat": bg},   # B 사업자 + 안정 키 메모
                {**_s(row.account_id), "userEnteredFormat": bg},                  # C 계정ID(항목④: 상품명 왼쪽)
                {**_product_cell(row, doc_id), "userEnteredFormat": bg},                  # D 상품명(링크)
                {**_s(row.status), "userEnteredFormat": bg},                      # E 상태(D-106)
                _stock_cell(row.company_stock, bg),                              # F 회사보유재고(칸 안 줄바꿈)
                _growth_cell(row.growth_inv, bg),                                # G 그로스재고(숫자)
            ]}],
            "fields": "userEnteredValue,note,userEnteredFormat.backgroundColor,userEnteredFormat.wrapStrategy",
        }
    }
    promo_bg = (_PROMO_UP_FILL if row.promo_verdict == "up"
                else _PROMO_DOWN_FILL if row.promo_verdict == "down" else _band_fill(row.band))
    promo = {                                    # I 체험단효과(자동열) — 개선=연초록·악화=연적색·그외=밴드색
        "updateCells": {
            "start": {"sheetId": sheet_id, "rowIndex": grid_row, "columnIndex": COL_PROMO},
            "rows": [{"values": [{**_s(row.promo_effect),
                                  "userEnteredFormat": {"backgroundColor": promo_bg,
                                                        "horizontalAlignment": "CENTER"}}]}],
            "fields": "userEnteredValue,userEnteredFormat.backgroundColor,userEnteredFormat.horizontalAlignment",
        }
    }
    start = {                                    # H 체험단 시작일(자동 — 체험단 시트 체험단시작일 칸·없으면 비움, D-087·D-122)
        "updateCells": {
            "start": {"sheetId": sheet_id, "rowIndex": grid_row, "columnIndex": COL_MKT_START},
            "rows": [{"values": [_s(row.promo_start) if row.promo_start else {}]}],
            "fields": "userEnteredValue",
        }
    }
    return [abcd, start, promo]


def _status_only_request(sheet_id: int, grid_row: int, status: str) -> dict:
    return {
        "updateCells": {
            "start": {"sheetId": sheet_id, "rowIndex": grid_row, "columnIndex": COL_STATUS},
            "rows": [{"values": [_s(status)]}],
            "fields": "userEnteredValue",
        }
    }


def _insert_blank_row_request(sheet_id: int, grid_row: int) -> dict:
    return {
        "insertDimension": {
            "range": {"sheetId": sheet_id, "dimension": "ROWS",
                      "startIndex": grid_row, "endIndex": grid_row + 1},
            "inheritFromBefore": False,
        }
    }


def _mkt_fill_request(sheet_id: int, grid_row: int, band: int) -> dict:
    """행의 H(체험단 시작일)를 그 사업자 밴드색·가운데 정렬로 칠한다 → **행 전체 동일 바탕색**(배경·정렬만·값 불변)."""
    return {
        "repeatCell": {
            "range": {"sheetId": sheet_id, "startRowIndex": grid_row, "endRowIndex": grid_row + 1,
                      "startColumnIndex": COL_MKT_START, "endColumnIndex": COL_MKT_START + 1},
            "cell": {"userEnteredFormat": {"backgroundColor": _band_fill(band),
                                           "horizontalAlignment": "CENTER"}},
            "fields": "userEnteredFormat.backgroundColor,userEnteredFormat.horizontalAlignment",
        }
    }


def _row_band_fill_request(sheet_id: int, grid_row: int, band: int) -> dict:
    """행 **전체(A~G)** 를 사업자 밴드색으로 칠한다(배경만 = 값 보존). 판매중지 행도 사업자별 동일색
    유지용 — 값은 안 건드리므로 ⛔ 상태·마케팅 D~F 값 모두 보존된다."""
    return {
        "repeatCell": {
            "range": {"sheetId": sheet_id, "startRowIndex": grid_row, "endRowIndex": grid_row + 1,
                      "startColumnIndex": 0, "endColumnIndex": N_COLS},
            "cell": {"userEnteredFormat": {"backgroundColor": _band_fill(band)}},
            "fields": "userEnteredFormat.backgroundColor",
        }
    }


def _header_request(sheet_id: int, growth_asof: str = "") -> dict:
    """헤더행(2행)을 현재 헤더 라벨·서식으로 (재)기록. 전체생성·증분 모두에서 호출해 라벨 변경
    (예 그로스재고 자동갱신일자)이 **기존 시트에도** 반영되게 한다(증분은 헤더를 안 건드렸던 문제 보완)."""
    head_vals = []
    for h in _heads(growth_asof):                     # 제목줄 전체 동일 색(_HEAD_FILL) — 열마다 안 다르게
        head_vals.append({**_s(h), "userEnteredFormat": {     # 줄바꿈 허용(그로스재고 헤더 2줄·D-106)
            "textFormat": {"bold": True}, "horizontalAlignment": "CENTER", "verticalAlignment": "MIDDLE",
            "wrapStrategy": "WRAP", "backgroundColor": _HEAD_FILL}})
    return {"updateCells": {
        "start": {"sheetId": sheet_id, "rowIndex": HEADER_ROW0, "columnIndex": 0},
        "rows": [{"values": head_vals}], "fields": "userEnteredValue,userEnteredFormat"}}


def _freeze_rows_request(sheet_id: int) -> dict:
    """제목·헤더 **2행 고정**(스크롤해도 헤더 보임·D-106). 행만 — 열 고정은 제목 병합과 충돌(400)이라 손대지 않음."""
    return {"updateSheetProperties": {
        "properties": {"sheetId": sheet_id, "gridProperties": {"frozenRowCount": 2}},
        "fields": "gridProperties.frozenRowCount"}}


def _rep_cell_request(sheet_id: int, grid_row: int, rep: str, band: int) -> dict:
    """판매중지 행의 **A(대표자) 셀**만 값+밴드색으로 갱신(다른 값·직원 마케팅 미접촉).
    살아있는 계정의 판매중지 상품 행이 대표자 공란이던 문제 보정(2026-09-17)."""
    return {"updateCells": {
        "start": {"sheetId": sheet_id, "rowIndex": grid_row, "columnIndex": COL_REP},
        "rows": [{"values": [{**_s(rep), "userEnteredFormat": {"backgroundColor": _band_fill(band)}}]}],
        "fields": "userEnteredValue,userEnteredFormat.backgroundColor"}}


def _build_requests_for_plan(sheet_id: int, plan: SyncPlan,
                             band_by_acct: dict[str, int] | None = None,
                             rep_by_acct: dict[str, str] | None = None,
                             growth_asof: str = "", doc_id: str = "") -> list[dict]:
    """증분 동기화 요청 묶음. 삽입은 최종 위치 오름차순으로(선삽입이 후위치 인덱스를 맞춰줌).

    band_by_acct: 계정ID→밴드(desired 로스터에서). 판매중지 행을 그 계정 밴드색으로 칠하는 데 쓴다.
    rep_by_acct: 계정ID→대표자(desired 로스터에서). 판매중지 행의 대표자 컬럼(A)을 채운다(공란 방지).
    (계정이 로스터에서 완전히 사라졌으면 없음 → 색·대표자는 그대로 두고 상태만 갱신)."""
    band_by_acct = band_by_acct or {}
    rep_by_acct = rep_by_acct or {}
    reqs: list[dict] = [_header_request(sheet_id, growth_asof),   # 헤더 라벨 항상 최신화(행 1=헤더, 삽입 대상 밖이라 안전)
                        _freeze_rows_request(sheet_id)]            # 제목·헤더 2행 고정(옛 시트·수동 해제도 매번 보정·D-106)
    for grid_row, _row in sorted(plan.inserts, key=lambda t: t[0]):
        reqs.append(_insert_blank_row_request(sheet_id, grid_row))
    for grid_row, row in plan.inserts:
        reqs += _auto_cells_request(sheet_id, grid_row, row, doc_id)
        reqs.append(_mkt_fill_request(sheet_id, grid_row, row.band))
    for grid_row, row in plan.updates:
        reqs += _auto_cells_request(sheet_id, grid_row, row, doc_id)
        reqs.append(_mkt_fill_request(sheet_id, grid_row, row.band))   # 기존 행 D~F도 밴드색으로(행 전체 동일)
    for grid_row, acct in plan.discontinue:
        reqs.append(_status_only_request(sheet_id, grid_row, DISCONTINUED))
        if acct in band_by_acct:                     # 판매중지 행도 계정 밴드색(행 전체 동일) — 값 보존
            reqs.append(_row_band_fill_request(sheet_id, grid_row, band_by_acct[acct]))
            if rep_by_acct.get(acct):                 # 대표자 공란 방지(그 계정 대표자 채움)
                reqs.append(_rep_cell_request(sheet_id, grid_row, rep_by_acct[acct], band_by_acct[acct]))
    return reqs


_HEADS = ["대표자", "사업자", "계정ID", "상품명(클릭 이동)", "상태", "회사보유재고", "그로스재고",
          "체험단 시작일", "체험단효과"]   # D-106: 상태=상품명 오른쪽·모니터링 종료일 삭제 · D-109: 체험단 종료일 삭제
_START_LABEL = _HEADS[COL_MKT_START]
_END_LABEL = "체험단 종료일"          # 옛 직원 입력 열(D-109 삭제) — 옛 시트 되읽기·이전 판정용
_OBSOLETE_LABELS = ("모니터링 종료일", _END_LABEL)   # 옛 레이아웃에만 있는 열(D-106·D-109) → 이전 때 삭제


def _heads(growth_asof: str = "") -> list[str]:
    """헤더 라벨 — 그로스재고(F)에 자동갱신일자('월.일')를 붙인다(있으면). 나머지는 `_HEADS` 그대로."""
    heads = list(_HEADS)
    if growth_asof:
        heads[COL_GROWTH] = f"그로스재고\n(자동갱신 {growth_asof})"   # 2줄(D-106 — 한 줄이면 칸을 넘음)
    return heads
# 항목④(2026-09-25): 셀 폭 **내용 길이 기반 자동맞춤**(엑셀 패리티). 자동열은 헤더+데이터 최장 길이로,
# 마케팅 E~G(직원 입력)는 고정. 한글=2폭으로 계산하고 열별 최소·최대로 클램프(과도한 폭 방지).
_COL_W_MIN = {COL_REP: 80, COL_BUSINESS: 100, COL_ACCOUNT: 80, COL_PRODUCT: 140,
              COL_STOCK: 130, COL_GROWTH: 100, COL_STATUS: 70, COL_PROMO: 130}
_COL_W_MAX = {COL_REP: 170, COL_BUSINESS: 260, COL_ACCOUNT: 170, COL_PRODUCT: 430,   # 회사보유재고=칸 안 줄바꿈이라
              COL_STOCK: 190, COL_GROWTH: 120, COL_STATUS: 150, COL_PROMO: 280}       # 약간만 넓게(D-106)
_COL_W_MKT = {COL_MKT_START: 95}   # 체험단 시작일=고정


def _disp_len(s) -> int:
    """표시 폭(한글·전각=2, 그 외=1) — 열 너비 자동맞춤 계산용."""
    return sum(2 if ord(ch) > 0x2000 else 1 for ch in str(s or ""))


def _col_width_requests(sheet_id: int, desired: list[IndexRow]) -> list[dict]:
    """자동열을 **내용 최장 길이**에 맞춰 픽셀 폭 설정(열별 min~max 클램프)·마케팅 E~G는 고정(항목④)."""
    getters = {COL_REP: lambda r: r.representative, COL_BUSINESS: lambda r: r.business,
               COL_ACCOUNT: lambda r: r.account_id, COL_PRODUCT: lambda r: r.product,
               COL_STOCK: lambda r: r.company_stock, COL_GROWTH: lambda r: r.growth_inv,
               COL_STATUS: lambda r: r.status, COL_PROMO: lambda r: r.promo_effect}
    widths: dict[int, int] = {}
    for c, get in getters.items():
        longest = _disp_len(_HEADS[c])
        for r in desired:
            longest = max(longest, _disp_len(get(r)))
        widths[c] = min(_COL_W_MAX[c], max(_COL_W_MIN[c], longest * 8 + 16))
    widths.update(_COL_W_MKT)
    return [{"updateDimensionProperties": {
        "range": {"sheetId": sheet_id, "dimension": "COLUMNS", "startIndex": c, "endIndex": c + 1},
        "properties": {"pixelSize": w}, "fields": "pixelSize"}} for c, w in sorted(widths.items())]
# 체험단효과 셀 배경 — 개선(연초록)·악화(연적색). 무판정/공란은 사업자 밴드색.
_PROMO_UP_FILL = {"red": 0.788, "green": 0.902, "blue": 0.788}     # C9E6C9 연초록
_PROMO_DOWN_FILL = {"red": 0.957, "green": 0.800, "blue": 0.800}   # F4CCCC 연적색


def _title_request(sheet_id: int, desired: list[IndexRow]) -> dict:
    """제목(A1) '계정목록 · 상품 N개'(판매중지·상품 없는 계정 줄 제외·D-135) — 최초 생성·증분 동기화 공통(예전엔 최초만 써서
    N 이 낡음·2026-10-12)."""
    n_prod = sum(1 for d in desired if d.product and d.status != DISCONTINUED)
    return {"updateCells": {
        "start": {"sheetId": sheet_id, "rowIndex": 0, "columnIndex": 0},
        "rows": [{"values": [{**_s(f"계정목록 · 상품 {n_prod}개"),
                              "userEnteredFormat": {"textFormat": {"bold": True, "fontSize": 14},
                                                    "horizontalAlignment": "CENTER"}}]}],
        "fields": "userEnteredValue,userEnteredFormat"}}


def _full_build_requests(sheet_id: int, desired: list[IndexRow], growth_asof: str = "", doc_id: str = "") -> list[dict]:
    """빈 계정목록 최초 생성 — 제목·헤더·전체 행·서식(틀고정·마케팅색·열너비)."""
    reqs: list[dict] = []
    # 제목(A1:K1 병합)
    reqs.append({"mergeCells": {"range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1,
                                          "startColumnIndex": 0, "endColumnIndex": N_COLS},
                                "mergeType": "MERGE_ALL"}})   # 제목 A1:K1 한 칸으로(‘MERGE_ROW’는 무효값)
    reqs.append(_title_request(sheet_id, desired))
    reqs.append(_header_request(sheet_id, growth_asof))    # 헤더(2행) 라벨·서식
    # 데이터 행
    for i, row in enumerate(desired):
        grid = DATA_START0 + i
        reqs += _auto_cells_request(sheet_id, grid, row, doc_id)
        reqs.append(_mkt_fill_request(sheet_id, grid, row.band))
    # 틀고정(제목·헤더 2행 + A~C 3열) + 열너비
    # 틀고정: 제목·헤더 2행만. ⚠ 열 고정은 넣지 않는다 — 제목이 A1:G1 병합이라 열 고정(예 3열)이 그 병합을
    # '일부만' 자르면 구글 시트가 400 거부(엑셀과 달리 병합 셀을 가로지르는 틀고정 불가). 계정목록은 7열뿐이라
    # 가로 스크롤이 거의 없어 열 고정 실익도 작다.
    reqs.append({"updateSheetProperties": {
        "properties": {"sheetId": sheet_id,
                       "gridProperties": {"frozenRowCount": 2, "frozenColumnCount": 0}},
        "fields": "gridProperties.frozenRowCount,gridProperties.frozenColumnCount"}})
    reqs += _col_width_requests(sheet_id, desired)   # 항목④: 내용 길이 기반 자동맞춤(마케팅 고정)
    return reqs
