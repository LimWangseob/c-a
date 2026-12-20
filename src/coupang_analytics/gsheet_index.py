"""출력 결과 구글시트의 `계정목록` 시트 생성·동기화 (Sheets API).

스키마(9열, designs/GSHEET_UNIFIED.md 확정 · D-106 상태를 상품명 오른쪽으로·모니터링 종료일 삭제 · D-109 체험단 종료일 삭제):
    A 대표자 | B 사업자 | C 계정ID | D 상품명(클릭 이동·노출명·통계시트 하이퍼링크) | E 상태 |
    F 회사보유재고(칸 안 줄바꿈) | G 그로스재고(헤더 2줄 '그로스재고' + '(자동갱신 MM.DD)') | H 체험단 시작일 |
    I 체험단효과 · 행 고정 2(제목·헤더 — 매 동기화 보정)

- **전 열 자동**(프로그램이 씀·H 체험단 시작일=관리대장 '체험단' 시트 체험단시작일 칸 D-087·D-122). 직원 입력 열 없음(D-109).
- 옛 시트는 sync 시 자동 이전(`_ensure_status_layout`): '모니터링 종료일'(D-106)·'체험단 종료일'(D-109) 열 삭제(지운 값
  개수 로그) → 상태 열을 상품명 오른쪽으로 이동(값·메모·서식 그대로).
- 회사보유재고(E)·그로스재고(F)는 2026-09-29 추가(상품명 오른쪽). 기존 시트는 sync 시 상품명 오른쪽에 **빈 열 2개 삽입**으로 자동 마이그레이션(마케팅·상태·체험단효과 값·메모·서식이 오른쪽으로 밀려 새 위치와 정확히 일치).
- 대표자(A)는 2026-09-17 추가. 기존 7열 시트는 sync 시 **A에 빈 열 1개 삽입**으로 자동 마이그레이션(모든 값·메모·서식이 오른쪽으로 밀려 새 위치와 정확히 일치).
- 신규 상품은 **계정별 그룹 맨 마지막**에 `insertDimension`으로 빈 행을 끼워 넣는다(기존 마케팅 행은
  통째로 아래로 밀리며 D~F 값·서식 그대로 보존 = 동시편집 안전). 관리대장에서 사라진 상품은 행을 지우지
  않고 **상태만 '⛔ 판매중지'**로(데이터 보존, 옵션 B). 다시 나타나면 상태 원복.
- 행 매칭은 **안정 키**(계정ID+vid 앵커, 노출명이 바뀌어도 불변)로 한다. 키는 A열 셀 **메모(note)**에 저장.

fallback 금지: 인증·권한·쿼터 오류는 `gsheet_api.GSheetError`로 올라간다(호출부가 한국어로 표시).
"""
from __future__ import annotations
from .gsheet_index_requests import (  # noqa: F401
    COL_GROWTH, COL_MKT_START, COL_PROMO, _BAND_FILLS, _COL_W_MAX, _COL_W_MIN, _COL_W_MKT, _PROMO_DOWN_FILL,
    _PROMO_UP_FILL, _auto_cells_request, _band_fill, _heads, _mkt_fill_request, _product_cell)
from .gsheet_index_requests import (
    COL_ACCOUNT, COL_BUSINESS, COL_PRODUCT, COL_REP, COL_STATUS, COL_STOCK, DATA_START0, ExistingRow,
    HEADER_ROW0, INDEX_SHEET_NAME, IndexRow, N_COLS, SyncPlan, _END_LABEL, _HEADS, _OBSOLETE_LABELS,
    _START_LABEL, _build_requests_for_plan, _col_width_requests, _full_build_requests, _synth_key,
    _title_request, plan_sync)


def _read_existing(client, sheet: str) -> list[ExistingRow]:
    """계정목록의 기존 데이터 행을 (계정ID, 안정키) 로 읽는다. 키는 A열 메모, 없으면 합성."""
    values, notes = client.read_grid(sheet, notes=True)
    out: list[ExistingRow] = []
    for gi in range(DATA_START0, len(values)):
        row = values[gi]
        biz = row[COL_BUSINESS] if len(row) > COL_BUSINESS else ""
        prod = row[COL_PRODUCT] if len(row) > COL_PRODUCT else ""
        acct = row[COL_ACCOUNT] if len(row) > COL_ACCOUNT else ""
        if not (biz or prod or acct):
            continue                                     # 완전 빈 행은 건너뜀
        note = notes[gi][COL_BUSINESS] if (gi < len(notes) and len(notes[gi]) > COL_BUSINESS) else None
        out.append(ExistingRow(grid_row=gi, account_id=acct, key=note or _synth_key(acct, prod)))
    return out


def marketing_key(account_id: str, product: str) -> str:
    """마케팅 병합용 안정 키 = 계정ID + 등록 상품명(노출명이 바뀌어도 불변).

    Phase 3a 가 A열 메모에 저장하는 키와 동일 규약이라, 메모가 있으면 그것으로, 없으면 이 합성 키로 매칭된다.
    """
    return _synth_key(account_id, product)


def read_marketing(client, *, sheet: str = INDEX_SHEET_NAME) -> dict[str, tuple[str, str, str]]:
    """출력 `계정목록`의 **직원 입력 마케팅 값**을 {안정키: (시작, 종료, 모니터링종료)} 로 읽는다. D-109 부터 계정목록에
    직원 입력 열이 없어(체험단 종료일 삭제) 새 시트에선 빈 dict — 아직 이전 전인 옛 시트의 '체험단 종료일'만 읽는다
    (시작=자동값이라 되읽지 않음·D-087 / 모니터링 종료일 D-106 삭제 → 항상 '' / 종료일은 수집 주기 무관·D-108).

    값이 하나도 없는 행은 건너뛴다. 시트가 아직 없으면 빈 dict(첫 실행 대비 — fallback 아님, 정상 상태).
    """
    if sheet not in client.sheet_titles():
        return {}
    values, notes = client.read_grid(sheet, notes=True)
    if len(values) <= HEADER_ROW0:
        return {}
    # 열 위치를 **헤더(2행) 라벨로 탐지** — 대표자 컬럼 추가로 밀린 신규 레이아웃과 옛 레이아웃 모두 안전.
    hdr = [str(h).strip() for h in values[HEADER_ROW0]]

    def _col(label):
        return hdr.index(label) if label in hdr else None

    c_start, c_end = _col(_START_LABEL), _col(_END_LABEL)
    c_biz, c_acct = _col("사업자"), _col("계정ID")
    c_prod = next((i for i, h in enumerate(hdr) if h.startswith("상품명")), None)
    if c_start is None:                     # 마케팅 열이 없으면(레이아웃 이상) 빈 dict
        return {}

    def _cell(row, c):
        return row[c] if (c is not None and len(row) > c) else ""

    out: dict[str, tuple[str, str, str]] = {}
    for gi in range(DATA_START0, len(values)):
        row = values[gi]
        # D-087: 시작일 칸은 체험단 시트 자동값 → 되읽지 않음(되읽으면 마케팅 시작일이 돼 3일 주기 수집이 켜짐)
        # D-106: 모니터링 종료일 열 삭제 → 계정목록에서 읽지 않음(값 형태 (시작, 종료, 모니터링) 은 유지·모니터링 = '')
        start, end, mon = "", _cell(row, c_end), ""
        if not end:
            continue
        note = (notes[gi][c_biz] if (c_biz is not None and gi < len(notes)
                                     and len(notes[gi]) > c_biz) else None)
        key = note or _synth_key(_cell(row, c_acct), _cell(row, c_prod))
        out[key] = (start, end, mon)
    return out


def apply_marketing(accounts, marketing_map: dict[str, tuple[str, str, str]]) -> int:
    """마케팅 맵을 InputList 계정/상품에 병합(직원 입력이 대장/기존값보다 우선). 반영 상품 수 반환.

    accounts 는 `input_list.Account` 시퀀스(덕타이핑 — a.account_id, a.products[*].name/mkt_*). 매칭된 상품만 갱신.
    """
    n = 0
    for a in accounts:
        for p in a.products:
            mk = marketing_map.get(marketing_key(a.account_id, p.name))
            if mk:
                p.mkt_start, p.mkt_end, p.mkt_mon = mk
                n += 1
    return n


def roster_from_workbook(wb, stats_gids: dict[str, int]) -> list[IndexRow]:
    """openpyxl `OutputWorkbook` → 계정목록 IndexRow 로스터(자동열만). 파이프라인이 sync_index 에 투입.

    - 순서·집합 = `wb.product_roster()`(openpyxl `계정 목록`과 동일).
    - **안정 키 = marketing_key(계정ID + 등록상품명)**(노출명이 바뀌어도 불변, 3c 마케팅 머지와 매칭 — §7).
      등록명이 없으면(옛 마스터) 노출명으로 폴백.
    - B 하이퍼링크 = 그 사업자 통계 시트 gid(`stats_gids`) + 블록 헤더행(있을 때만).
    """
    rows: list[IndexRow] = []
    band_by_biz: dict[str, int] = {}                 # **사업자명** 등장 순서 → 밴드 인덱스(항목5: 사업자별 바탕색·다계정ID=한 밴드)
    for biz, prod, hdr, has_sheet in wb.product_roster():
        # 항목5: 계정ID = 상품(줄) 속성(다계정ID 사업자). 상품별 계정ID 우선, 없으면 사업자 첫 계정ID 폴백.
        acct = (wb.product_account_id(biz, prod) if prod else "") or wb.account_id_of(biz)
        registered = wb.registered_name(biz, prod) or prod
        key = marketing_key(acct, registered)
        linkable = bool(has_sheet and prod and hdr)
        gid = stats_gids.get(biz) if linkable else None
        band = band_by_biz.setdefault(biz, len(band_by_biz))   # 사업자명 기준(항목5: 같은 사업자 다계정ID=한 밴드색)
        effect, verdict = wb.promo_effect(biz, prod) if has_sheet else ("", "")   # 체험단효과(시작일 직전→최신)
        promo_start = (wb.marketing_of(biz, prod)[0] or wb.promo_start_of(biz, prod)) if prod else ""   # G(D-087)
        stock = wb.company_stock_of(biz, prod) if (has_sheet and prod) else ""   # E 회사보유재고(주입값)
        inv = wb.product_inventory(biz, prod) if (has_sheet and prod) else None  # F 그로스재고(최신 숫자)
        disp = wb.index_display_name(biz, prod) if prod else prod   # 표시명=옵션 접미 정리(정체성/키는 불변)
        rows.append(IndexRow(business=biz, product=disp, account_id=acct,
                             status=wb.status_of(biz, prod, has_sheet), key=key,
                             link_gid=gid, link_row=(hdr if (linkable and gid is not None) else None),
                             band=band, representative=wb.representative_of(biz),
                             promo_effect=effect, promo_verdict=verdict,
                             company_stock=stock, growth_inv=(inv if inv is not None else ""),
                             promo_start=promo_start))
    return rows


def _ensure_rep_column(client, sheet: str, sheet_id: int) -> None:
    """기존 7열(대표자 없음) 계정목록을 8열로 **자동 마이그레이션** — A에 빈 열 1개 삽입(2026-09-17).

    insertDimension(COLUMNS 0) 은 모든 값·메모·서식·직원 마케팅을 오른쪽으로 밀어 새 위치와 정확히
    일치시킨다(안정 키 메모도 옛 A '사업자'→새 B '사업자'로 이동 = COL_BUSINESS 와 일치). 이미 대표자
    열이면 no-op. 헤더/데이터가 없으면(신규 시트) 생략 → full build 가 새 레이아웃으로 만든다."""
    values, _ = client.read_grid(sheet)
    if len(values) <= HEADER_ROW0:
        return
    hdr = [str(h).strip() for h in (values[HEADER_ROW0] or [])]
    if hdr and len(hdr) > COL_REP and hdr[COL_REP] == _HEADS[COL_REP]:
        return                                        # 이미 대표자 열 있음
    client.batch_update([{"insertDimension": {
        "range": {"sheetId": sheet_id, "dimension": "COLUMNS", "startIndex": 0, "endIndex": 1},
        "inheritFromBefore": False}}])


def _unfreeze_cols_request(sheet_id: int) -> dict:
    """계정목록 **열 고정 해제**(frozenColumnCount=0) 요청. 제목(A1:K1) 병합이 고정 열 경계를 가로지르면
    Google 이 "can't merge frozen and non-frozen columns" 400(D8 라이브 2026-09-29). 전체생성도 열 고정 0이
    설계 의도(제목이 전 열 병합이라)라, 마이그레이션 선커밋에서 0으로 맞춰 재병합 400을 없앤다(행 고정 2는 유지)."""
    return {"updateSheetProperties": {
        "properties": {"sheetId": sheet_id, "gridProperties": {"frozenColumnCount": 0}},
        "fields": "gridProperties.frozenColumnCount"}}


def _ensure_column_order(client, sheet: str, sheet_id: int, on_log=None) -> None:
    """항목④(2026-09-25): 옛 열순서(상품명 C·계정ID D)를 새 순서(계정ID C·상품명 D)로 **물리 이전**.

    `_header_request`+증분 updates 는 활성 행의 C/D 만 새로 쓰지만, **판매중지 행**은 C/D 를 안 건드려
    옛 순서가 남는다 → 열 전체를 옮겨야 전 행(값·메모·서식·너비·하이퍼링크)이 일관된다. `moveDimension`으로
    현재 '계정ID' 열을 COL_ACCOUNT(2) 위치로 이동한다(이미 새 순서면 no-op·신규/빈 시트도 no-op)."""
    values, _ = client.read_grid(sheet)
    if len(values) <= HEADER_ROW0:
        return
    hdr = [str(h).strip() for h in (values[HEADER_ROW0] or [])]
    if "계정ID" not in hdr:
        return                                            # 계정ID 열 라벨 못 찾음(옛 레이아웃 아님) → 손대지 않음
    idx = hdr.index("계정ID")
    if idx == COL_ACCOUNT:
        return                                            # 이미 새 순서(C=계정ID)
    # ⚠ 라이브 400 수정(2026-09-27): 1행 제목이 A1:I1 로 **병합**돼 있어, 그 병합을 가로지르는 열 이동을
    # Google 이 거부한다. ⚠**Google 은 moveDimension 을 배치 시작 시점 병합상태로 검증**하므로, 같은 배치 안에서
    # unmergeCells 를 먼저 둬도 소용없다(라이브 실측 `Invalid requests[2].moveDimension`). → **2배치로 분리**:
    # 배치1(열확장+제목 병합 해제)을 **먼저 커밋**한 뒤, 배치2(열 이동+제목 재병합)를 보낸다(이동 시점엔 병합 없음).
    title = {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": N_COLS}
    pre: list[dict] = []
    ccur = client.grid_col_count(sheet)
    if ccur is not None and ccur < N_COLS:   # 재병합이 그리드를 벗어나지 않게(엣지: 옛 8열 시트) 먼저 열 확장
        pre.append({"appendDimension": {"sheetId": sheet_id, "dimension": "COLUMNS", "length": N_COLS - ccur}})
    pre.append({"unmergeCells": {"range": title}})        # 제목 병합 해제(없으면 no-op) — **배치1로 선커밋**
    pre.append(_unfreeze_cols_request(sheet_id))          # 열 고정 해제(재병합 A1:K1이 고정 경계 가로질러 400 방지)
    client.batch_update(pre)
    # 배치2: **열 이동만 단독 커밋** — 성공 시 계정ID 위치(#3)가 확정된다. batchUpdate 는 원자적이라, 아래
    # 재병합(장식)을 같은 배치에 두면 그 실패가 열 이동까지 롤백해 계정목록이 옛 순서로 방치되고 매 실행
    # 재시도·재실패했다(라이브 실측 `Invalid requests[1].mergeCells`, output(9) 2026-09-28). → 이동을 먼저 확정.
    client.batch_update([
        {"moveDimension": {
            "source": {"sheetId": sheet_id, "dimension": "COLUMNS", "startIndex": idx, "endIndex": idx + 1},
            "destinationIndex": COL_ACCOUNT}}])
    # 배치3: 제목 재병합(A1:I1)은 **장식** — 실패해도 계정ID 이동·데이터 동기화는 이미 성공이므로 비치명 처리
    # (로그만 남기고 진행). 재병합 실패의 정확한 Google 사유는 로그(pipeline_gsheet)가 전체 표시한다.
    from .gsheet_api import GSheetError
    try:
        client.batch_update([{"mergeCells": {"range": title, "mergeType": "MERGE_ALL"}}])
    except GSheetError as exc:
        (on_log or (lambda m: None))(
            f"  [구글시트] ⚠ 계정목록 제목 재병합 건너뜀(장식·비치명) — {str(exc)[:200]}")


def _ensure_stock_columns(client, sheet: str, sheet_id: int, on_log=None) -> None:
    """2026-09-29: 회사보유재고(E)·그로스재고(F)를 상품명(D) 오른쪽에 **빈 열 2개 삽입**으로 자동 마이그레이션.

    삽입은 마케팅(직원 입력)·상태·체험단효과를 값·메모·서식 그대로 오른쪽으로 민다. 판정=마케팅 시작 라벨
    위치: COL_MKT_START(6)면 이미 완료(no-op)·옛 위치(4)면 삽입. ⚠ 제목 병합(A1:*)을 가로지르는 삽입은
    Google 400 → `_ensure_column_order`와 같은 **다배치 패턴**(병합 해제 선커밋 → 삽입 → 재병합)으로 회피."""
    values, _ = client.read_grid(sheet)
    if len(values) <= HEADER_ROW0:
        return                                            # 신규/빈 시트 → full build 가 새 레이아웃으로 생성
    hdr = [str(h).strip() for h in (values[HEADER_ROW0] or [])]
    if _START_LABEL not in hdr or _HEADS[COL_STOCK] in hdr:
        return                                            # 마케팅 라벨 없음(이상) or 이미 회사재고·그로스재고 열 있음
    ccur = client.grid_col_count(sheet) or N_COLS
    # 배치1: 제목 병합 해제(삽입이 병합 가로지르지 않게) + 열 고정 해제 — **선커밋**(Google 은 삽입을 배치 시작
    # 병합상태로 검증). 열 고정 해제는 재병합 A1:K1이 고정 경계(예 frozen=9)를 가로질러 400 나는 것 방지(D8 라이브).
    client.batch_update([
        {"unmergeCells": {"range": {
            "sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1,
            "startColumnIndex": 0, "endColumnIndex": max(ccur, N_COLS)}}},
        _unfreeze_cols_request(sheet_id)])
    # 배치2: 상품명 오른쪽(D 다음)에 빈 열 2개 삽입 — 마케팅·상태·체험단효과가 값·서식 그대로 오른쪽으로 밀림
    # (옛 11열 레이아웃이 되고, 상태 위치·모니터링 열은 이어서 `_ensure_status_layout` 이 정리)
    client.batch_update([{"insertDimension": {
        "range": {"sheetId": sheet_id, "dimension": "COLUMNS",
                  "startIndex": COL_PRODUCT + 1, "endIndex": COL_PRODUCT + 3},
        "inheritFromBefore": False}}])
    # 배치3: 제목 재병합(A1:K1)은 장식 — 실패해도 열 삽입·동기화는 이미 성공(비치명·로그).
    from .gsheet_api import GSheetError
    title = {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": N_COLS}
    try:
        client.batch_update([{"mergeCells": {"range": title, "mergeType": "MERGE_ALL"}}])
    except GSheetError as exc:
        (on_log or (lambda m: None))(
            f"  [구글시트] ⚠ 계정목록 제목 재병합 건너뜀(장식·비치명) — {str(exc)[:200]}")


def _drop_obsolete_columns(client, sheet_id: int, values: list, hdr: list, log) -> None:
    """옛 직원 입력 열('모니터링 종료일' D-106·'체험단 종료일' D-109) 삭제 — 오른쪽부터(인덱스 안정)·지운 값 개수 로그."""
    for i in sorted((hdr.index(lb) for lb in _OBSOLETE_LABELS if lb in hdr), reverse=True):
        n_val = sum(1 for r in values[DATA_START0:] if len(r) > i and str(r[i]).strip())
        client.batch_update([{"deleteDimension": {"range": {
            "sheetId": sheet_id, "dimension": "COLUMNS", "startIndex": i, "endIndex": i + 1}}}])
        log(f"  [구글시트] 계정목록 '{hdr[i]}' 열 삭제(D-106·D-109·값 {n_val}칸)")


def _remerge_title(client, sheet_id: int, log) -> None:
    """제목 A1:I1 재병합 = 장식 — 실패해도 열 이전은 이미 성공(비치명·로그)."""
    from .gsheet_api import GSheetError
    title = {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1, "startColumnIndex": 0, "endColumnIndex": N_COLS}
    try:
        client.batch_update([{"mergeCells": {"range": title, "mergeType": "MERGE_ALL"}}])
    except GSheetError as exc:
        log(f"  [구글시트] ⚠ 계정목록 제목 재병합 건너뜀(장식·비치명) — {str(exc)[:200]}")


def _ensure_status_layout(client, sheet: str, sheet_id: int, on_log=None) -> None:
    """D-106·D-109(2026-10-21 소유자): 옛 시트를 새 9열로 이전 — **모니터링 종료일·체험단 종료일 열 삭제** + **상태 열을
    상품명 오른쪽(E)으로 이동**(값·메모·서식 그대로). 헤더 라벨로 판정해 멱등(이미 새 배치면 no-op·신규/빈 시트도 no-op).
    ⚠ 제목 병합을 가로지르는 삭제·이동은 Google 400 → `_ensure_column_order` 와 같은 다배치 패턴(병합 해제 선커밋
    → 삭제 → 이동 → 재병합[장식·비치명])."""
    log = on_log or (lambda m: None)
    values, _ = client.read_grid(sheet)
    if len(values) <= HEADER_ROW0:
        return
    hdr = [str(h).strip() for h in (values[HEADER_ROW0] or [])]
    kept = [h for h in hdr if h not in _OBSOLETE_LABELS]   # 옛 열을 지운 뒤의 머리줄 — 상태 열 위치는 이것 기준
    has_old = len(kept) != len(hdr)
    st_i = kept.index(_HEADS[COL_STATUS]) if _HEADS[COL_STATUS] in kept else None
    if not has_old and st_i in (None, COL_STATUS):
        return                                            # 이미 새 배치(또는 상태 라벨 없음 = 손대지 않음)
    ccur = client.grid_col_count(sheet) or N_COLS
    client.batch_update([                                 # 배치1: 제목 병합·열 고정 해제 — 선커밋
        {"unmergeCells": {"range": {"sheetId": sheet_id, "startRowIndex": 0, "endRowIndex": 1,
                                    "startColumnIndex": 0, "endColumnIndex": max(ccur, N_COLS + 1)}}},
        _unfreeze_cols_request(sheet_id)])
    if has_old:                                           # 배치2: 옛 직원 입력 열 삭제(모니터링·체험단 종료일)
        _drop_obsolete_columns(client, sheet_id, values, hdr, log)
    if st_i is not None and st_i != COL_STATUS:          # 배치3: 상태 열 → 상품명 오른쪽(E)
        client.batch_update([{"moveDimension": {
            "source": {"sheetId": sheet_id, "dimension": "COLUMNS", "startIndex": st_i, "endIndex": st_i + 1},
            "destinationIndex": COL_STATUS}}])
        log("  [구글시트] 계정목록 '상태' 열을 상품명 오른쪽으로 이동(D-106)")
    _remerge_title(client, sheet_id, log)                 # 배치4: 제목 재병합(장식)


def delete_accounts(client, removed, *, sheet: str = INDEX_SHEET_NAME, on_log=None) -> int:
    """관리대장에서 **줄이 사라진 계정**을 결과 구글시트에서 완전 삭제 — 계정목록 행 + 그 사업자 통계 시트.

    removed = [(사업자, 계정ID), …]. ⚠ 되돌릴 수 없음. '판매중지'로 남은 계정은 여기 오지 않는다(호출부가 구분).
    계정목록 행은 **계정ID 열(헤더로 탐지)** 로 매칭해 아래→위로 deleteDimension(인덱스 안정). 삭제 요청 수 반환.
    """
    log = on_log or (lambda m: None)
    if not removed:
        return 0
    ids = {str(a).strip() for _b, a in removed if str(a).strip()}
    n = 0
    titles = client.sheet_titles()
    # 1) 계정목록 행 삭제(계정ID 열 헤더 탐지)
    if ids and sheet in titles:
        sid = client.sheet_id(sheet)
        values, _ = client.read_grid(sheet)
        if sid is not None and len(values) > HEADER_ROW0:
            hdr = [str(h).strip() for h in values[HEADER_ROW0]]
            c_acct = hdr.index("계정ID") if "계정ID" in hdr else None
            if c_acct is not None:
                del_rows = []
                for gi in range(DATA_START0, len(values)):
                    row = values[gi]
                    acct = str(row[c_acct]).strip() if len(row) > c_acct and row[c_acct] else ""
                    if acct in ids:
                        del_rows.append(gi)
                reqs = [{"deleteDimension": {"range": {"sheetId": sid, "dimension": "ROWS",
                        "startIndex": gi, "endIndex": gi + 1}}} for gi in sorted(del_rows, reverse=True)]
                if reqs:
                    client.batch_update(reqs)      # 아래→위라 한 배치 내 인덱스 안정
                    n += len(reqs)
                    log(f"  [구글시트] 계정목록 행 {len(reqs)}개 삭제(삭제된 계정)")
    # 2) 통계 시트 삭제(그 사업자 시트)
    for biz, _a in removed:
        sid = client.sheet_id(biz)
        if sid is not None:
            client.batch_update([{"deleteSheet": {"sheetId": sid}}])
            n += 1
            log(f"  [구글시트] 통계 시트 '{biz}' 삭제")
    return n


def _delete_index_rows_by_name(client, sheet: str, pairs: set, log) -> int:
    """계정목록에서 (사업자명 B, 계정ID D) 가 pairs 에 든 행을 아래→위로 삭제. 삭제 행 수 반환(헬퍼)."""
    if sheet not in client.sheet_titles():
        return 0
    sid = client.sheet_id(sheet)
    values, _ = client.read_grid(sheet)
    if sid is None or len(values) <= HEADER_ROW0:
        return 0
    hdr = [str(h).strip() for h in values[HEADER_ROW0]]
    c_biz = hdr.index("사업자") if "사업자" in hdr else COL_BUSINESS
    c_acct = hdr.index("계정ID") if "계정ID" in hdr else COL_ACCOUNT
    del_rows = []
    for gi in range(DATA_START0, len(values)):
        row = values[gi]
        biz = str(row[c_biz]).strip() if len(row) > c_biz and row[c_biz] else ""
        acct = str(row[c_acct]).strip() if len(row) > c_acct and row[c_acct] else ""
        if (biz, acct) in pairs:
            del_rows.append(gi)
    reqs = [{"deleteDimension": {"range": {"sheetId": sid, "dimension": "ROWS",
            "startIndex": gi, "endIndex": gi + 1}}} for gi in sorted(del_rows, reverse=True)]
    if not reqs:
        return 0
    client.batch_update(reqs)      # 아래→위라 한 배치 내 인덱스 안정
    log(f"  [구글시트] 계정목록 옛 이름 행 {len(reqs)}개 삭제(일원화)")
    return len(reqs)


def delete_renamed_accounts(client, renamed, *, sheet: str = INDEX_SHEET_NAME, on_log=None) -> int:
    """시트명 변경으로 **일원화**된 계정의 **옛 이름** 잔재를 계정목록에서 제거 — 옛 이름 행 + 옛 이름 통계 시트.

    renamed = [(옛사업자명, 계정ID), …]. `delete_accounts` 와 달리 **계정ID 아니라 사업자명(B열)** 으로 행을
    매칭한다 — 병합 후 옛·새 계정이 **같은 계정ID를 공유**하므로 ID로 지우면 살아남을 새 이름 행(직원 마케팅
    E~G 포함)까지 지워진다. 계정ID 일치를 **함께** 요구해 동명 타 계정 오삭제 방지. 새 이름 시트/행은 이후
    push_statistics·sync_index 가 미러링·갱신하므로 건드리지 않는다. ⚠ 되돌릴 수 없음. 삭제 요청 수 반환."""
    log = on_log or (lambda m: None)
    if not renamed:
        return 0
    pairs = {(str(nm).strip(), str(a).strip()) for nm, a in renamed if str(nm).strip()}
    n = _delete_index_rows_by_name(client, sheet, pairs, log)   # 1) 옛 이름 행(B+D 일치)
    for nm, _a in renamed:                                       # 2) 옛 이름 통계 시트(새 이름은 미러링)
        sid = client.sheet_id(nm)
        if sid is not None:
            client.batch_update([{"deleteSheet": {"sheetId": sid}}])
            n += 1
            log(f"  [구글시트] 옛 통계 시트 '{nm}' 삭제(일원화)")
    return n


def find_renamed_orphans(client, master_sheets, master_account_ids, *, skip=(), sheet: str = INDEX_SHEET_NAME,
                         on_log=None) -> list[tuple[str, str]]:
    """결과 구글시트에만 남은 **옛 이름 통계 시트**(마스터엔 없음)를 찾는다 — D-080.

    통계 시트는 마스터 미러라, 마스터에 없는 사업자 시트 = 이름 변경 잔재(실측 10-19: 최문석·안재현·원더폴리·
    봄날의햇살⏎주식회사가 새 이름 시트와 함께 남음). 계정목록(B=사업자·C=계정ID, 줄바꿈·공백 무시)에서 그 이름의
    계정ID 를 찾아 **그 계정ID 가 마스터에 있으면** [(옛 이름, 계정ID)…] 반환(delete_renamed_accounts 가 정리).
    계정ID 를 못 찾거나 마스터에 없는 계정이면 지우지 않고 로그로 알린다(계정 통째 삭제는 delete_accounts 담당)."""
    log = on_log or (lambda m: None)

    def _nz(s) -> str:
        return " ".join(str(s or "").split())

    keep = {*master_sheets, sheet, *skip}
    orphans = [t for t in client.sheet_titles() if t not in keep]
    if not orphans:
        return []
    values, _ = client.read_grid(sheet) if sheet in client.sheet_titles() else ([], None)
    aid_of: dict[str, str] = {}
    for row in values[DATA_START0:]:
        if len(row) > COL_ACCOUNT and str(row[COL_ACCOUNT]).strip():
            aid_of.setdefault(_nz(row[COL_BUSINESS]), str(row[COL_ACCOUNT]).strip())
    out = []
    for t in orphans:
        aid = aid_of.get(_nz(t), "")
        if aid and aid in set(master_account_ids):
            out.append((t, aid))
        else:
            log(f"  [구글시트] ⚠ 마스터에 없는 통계 시트 '{t}' — 계정을 확인하지 못해 그대로 둠(계정ID '{aid}')")
    return out


def _delete_missing_product_rows(client, sheet: str, desired: list[IndexRow], on_log=None) -> int:
    """마스터 로스터에 **없는 상품 행**을 계정목록에서 삭제 — 유령(옛 노출명·옛 옵션) 행 정리(소유자 2026-09-29).

    구글시트 계정목록은 상품 행을 지우지 않고 판매중지로만 표기해, 노출명 변경·옵션 재등록 때마다 **옛 행이
    판매중지로 쌓였다**(마스터는 이미 정리됨). 규칙: **그 계정이 로스터에 있고(=이번에 처리됨) 그 행의 안정키가
    로스터에 없으면** 유령으로 보고 행 삭제. 로스터에 아예 없는 계정(미수집 등)은 건드리지 않는다(계정 통째
    삭제는 delete_accounts 담당). 삭제분 이력은 셀독계정상품이력관리원장이 '관리중단'으로 보존한다. 삭제 행 수 반환.

    ⚠ 삭제는 아래→위(deleteDimension)로 한 배치 — 인덱스 안정. plan_sync 전에 선행 실행해 정리된 시트를 만든다."""
    log = on_log or (lambda m: None)
    existing = _read_existing(client, sheet)
    if not existing:
        return 0
    desired_keys = {d.key for d in desired}
    desired_accts = {d.account_id for d in desired}
    ghosts = [e.grid_row for e in existing
              if e.account_id in desired_accts and e.key not in desired_keys]
    if not ghosts:
        return 0
    sid = client.sheet_id(sheet)
    reqs = [{"deleteDimension": {"range": {"sheetId": sid, "dimension": "ROWS",
             "startIndex": g, "endIndex": g + 1}}} for g in sorted(ghosts, reverse=True)]
    client.batch_update(reqs)
    log(f"  [구글시트] 계정목록 유령 상품 행 {len(reqs)}개 삭제(마스터에 없음·원장은 관리중단 보존)")
    return len(reqs)


_GRID_ROW_BUFFER = 50   # 삽입 여유행(매 실행 재확장 방지 — 신규 상품/계정 몇 개는 그리드 확장 없이 소화)


def _grid_grow_requests(client, sheet: str, sheet_id: int, n_data_rows: int) -> list[dict]:
    """삽입/기록이 그리드 끝을 넘어 400 나지 않게, 부족하면 **미리 행을 늘린다**(appendDimension).

    insertDimension(inheritFromBefore=False)은 startIndex < 현재 rowCount 라야 한다 — 데이터가 그리드를
    꽉 채우면 신규 삽입이 그리드 끝(==rowCount)을 넘어 400(라이브 2026-09-23 실측). 삽입 전 rowCount 를
    `헤더2 + 데이터행수 + 여유(_GRID_ROW_BUFFER)` 이상으로 맞춘다. rowCount 를 못 읽으면(폴백) 확장 생략."""
    reqs: list[dict] = []
    need = DATA_START0 + n_data_rows + _GRID_ROW_BUFFER
    cur = client.grid_row_count(sheet)
    if cur is not None and cur < need:
        reqs.append({"appendDimension": {"sheetId": sheet_id, "dimension": "ROWS", "length": need - cur}})
    # 열 확장: 옛 계정목록 그리드가 N_COLS(체험단효과 I열 추가로 9) 보다 좁으면 updateCells 가 그리드 폭을
    # 넘어 400(2026-09-24 라이브 실측). 기록 전 columnCount 를 N_COLS 이상으로 맞춘다(못 읽으면 생략).
    ccur = client.grid_col_count(sheet)
    if ccur is not None and ccur < N_COLS:
        reqs.append({"appendDimension": {"sheetId": sheet_id, "dimension": "COLUMNS", "length": N_COLS - ccur}})
    return reqs


def sync_index(client, desired: list[IndexRow], *, sheet: str = INDEX_SHEET_NAME, on_log=None,
               growth_asof: str = "") -> SyncPlan:
    """결과 구글시트의 `계정목록`을 원하는 로스터에 맞춰 생성/동기화하고 계획을 반환.

    비어 있으면 전체 생성, 아니면 증분(자동열 갱신·신규 삽입·판매중지 표기).
    삽입이 그리드 끝을 넘지 않게 **미리 그리드를 확장**한다(부족할 때만 — insertDimension 400 방지).
    growth_asof = 그로스재고 헤더 자동갱신일자('월.일').
    """
    sheet_id = client.ensure_sheet(sheet)
    _ensure_rep_column(client, sheet, sheet_id)   # 옛 7열 시트면 A에 대표자 빈 열 삽입(멱등) → 아래 읽기는 새 레이아웃
    _ensure_column_order(client, sheet, sheet_id, on_log)  # 항목④: 옛 순서(상품C·계정ID D)면 계정ID를 C로 물리 이전(멱등)
    _ensure_stock_columns(client, sheet, sheet_id, on_log)  # 2026-09-29: 상품명 오른쪽에 회사재고·그로스재고 2열 삽입(멱등)
    _ensure_status_layout(client, sheet, sheet_id, on_log)  # D-106·D-109: 옛 종료일 열 삭제·상태를 상품명 오른쪽으로(멱등)
    _delete_missing_product_rows(client, sheet, desired, on_log)   # 2026-09-29: 마스터에 없는 유령 상품 행 삭제(그다음 증분)
    existing = _read_existing(client, sheet)
    if not existing:
        grow = _grid_grow_requests(client, sheet, sheet_id, len(desired))
        client.batch_update(grow + _full_build_requests(sheet_id, desired, growth_asof, client.spreadsheet_id))
        # 최초 생성도 계획 형태로 반환(삽입=전체)
        return SyncPlan(updates=[], inserts=[(DATA_START0 + i, d) for i, d in enumerate(desired)],
                        discontinue=[], total_rows=len(desired))
    plan = plan_sync(existing, desired)
    band_by_acct = {r.account_id: r.band for r in desired}   # 판매중지 행도 계정 밴드색으로 칠하기 위함
    rep_by_acct = {r.account_id: r.representative for r in desired if r.representative}  # 판매중지 행 대표자 채움
    grow = _grid_grow_requests(client, sheet, sheet_id, plan.total_rows)
    width = _col_width_requests(sheet_id, desired)   # 항목④: 증분도 내용 길이 기반 폭 갱신(신규 상품 반영)
    client.batch_update(grow + [_title_request(sheet_id, desired)]   # 제목 상품 수도 매번 최신(행 0 = 삽입 대상 밖)
                        + _build_requests_for_plan(sheet_id, plan, band_by_acct, rep_by_acct, growth_asof,
                                                   client.spreadsheet_id) + width)
    return plan
