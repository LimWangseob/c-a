"""구글시트 검증 — t6b_multi_account_roster ~ t18_fill_blank_from_sheet (16개).

verify_gsheet_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_gsheet_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_gsheet_common import (  # noqa: E402
    _FakeClient, _HEAD_OLD7, _R, _StatsFake, _first_pw, _ok, _sample_workbook)

import tempfile
from pathlib import Path
import openpyxl  # noqa: E402

from coupang_analytics import config, gsheet_index as gi, gsheet_stats  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402


def t6b_multi_account_roster() -> None:
    print("[6b] roster 다계정ID — 상품별 계정ID·사업자명 기준 밴드(한 사업자=한 밴드, 항목5)")
    BIZ = "로움컨설팅"
    wb = OutputWorkbook.empty()
    wb.set_representative(BIZ, "김대표")
    for aid, prod in (("loum1", "상품1"), ("loum2", "상품2")):
        wb.set_account_id(BIZ, aid)
        wb.ensure_product_block(BIZ, prod, config.KIND_CONTRACT, ["kw"], registered=prod)
        wb.set_product_vids(BIZ, prod, ["v_" + aid])
        wb.set_product_account_id(BIZ, prod, aid)
        wb.set_keyword_rank(BIZ, prod, "kw", "2026-09-25", 3)
    # 다른 사업자 하나 더(밴드가 사업자별로 달라지는지)
    wb.set_account_id("다른상사", "other1")
    wb.ensure_product_block("다른상사", "상품X", config.KIND_CONTRACT, ["kw"], registered="상품X")
    wb.set_product_account_id("다른상사", "상품X", "other1")
    wb.set_keyword_rank("다른상사", "상품X", "kw", "2026-09-25", 1)
    wb.apply_style()
    roster = gi.roster_from_workbook(wb, {})
    loum = [r for r in roster if r.business == BIZ and r.product]
    other = [r for r in roster if r.business == "다른상사" and r.product]
    # ① 상품별 계정ID = 각자 소속(덮어쓰기 아님)
    by_prod = {r.product: r.account_id for r in loum}
    assert by_prod == {"상품1": "loum1", "상품2": "loum2"}, by_prod
    # ② 같은 사업자 다계정ID = 한 밴드(색), 상품 2줄 동일 밴드
    loum_bands = {r.band for r in loum}
    assert len(loum_bands) == 1, f"다계정ID가 한 밴드로 안 묶임: {loum_bands}"
    # ③ 다른 사업자는 다른 밴드
    assert other[0].band != loum[0].band, "다른 사업자인데 같은 밴드"
    # ④ 안정키 = 상품별 계정ID + 등록명(상품마다 구분)
    assert by_prod["상품1"] != by_prod["상품2"]
    assert loum[0].key == gi.marketing_key("loum1", "상품1"), loum[0].key
    _ok("상품별 계정ID·같은 사업자 다계정ID=한 밴드·다른 사업자=다른 밴드·안정키 계정ID별 구분")


def _grow(c="", g=""):
    """통계 시트 한 행(0-based 격자) — C(3열=index2)=이름, G(7열=index6)=지표."""
    r = [""] * 7
    r[2] = c
    r[6] = g
    return r


def _growA(a="", c="", g=""):
    """레이아웃 v4 격자 행 — A(1열=index0)=키워드명/소헤더, C(index2)=상품명, G(index6)=지표."""
    r = [""] * 7
    r[0] = a
    r[2] = c
    r[6] = g
    return r


def t7_staff_keywords_merge() -> None:
    print("[7] 직원 입력 키워드 역머지(merge_staff_keywords)")
    wb = _sample_workbook()   # 가게A/텀블러, 키워드 [텀블러, 보온 텀블러]
    assert set(wb.product_keywords("가게A", "텀블러")) == {"텀블러", "보온 텀블러"}
    grid = {"가게A": [
        _grow(),                                          # 제목행
        _grow("텀블러", "날짜"),                           # 상품 헤더
        _grow("", config.CONTRACT_METRICS[0]), _grow("", config.CONTRACT_METRICS[1]),  # 지표행(C 병합=빈칸)
        _grow("키워드", "비고"),                           # 키워드 소헤더
        _grow("텀블러", "노출 순위"), _grow("보온 텀블러", "노출 순위"),  # 프로그램 기록
        _grow("국산 텀블러", ""),                          # 직원 직접 입력(G 없음)
    ]}
    n = gsheet_stats.merge_staff_keywords(_StatsFake(grid), wb)
    assert n == 1, n
    kws = wb.product_keywords("가게A", "텀블러")
    assert kws[:2] == ["텀블러", "보온 텀블러"] and "국산 텀블러" in kws, kws   # 기존 보존 + 직원분 추가
    assert gsheet_stats.merge_staff_keywords(_StatsFake(grid), wb) == 0        # 재실행 무증가(idempotent)
    _ok("직원 키워드(옛 C열 폴백) 위치기반 파싱·1개 추가·기존 보존·재실행 idempotent")
    # 레이아웃 v4: 키워드명·소헤더가 **A열**인 결과시트도 정확히 읽어야(2026-09-25 read_staff_keywords A열 수정)
    wb2 = _sample_workbook()   # 가게A/텀블러, 키워드 [텀블러, 보온 텀블러]
    grid4 = {"가게A": [
        _growA(),                                                  # 제목행
        _growA(c="텀블러", g="날짜"),                               # 상품 헤더(상품명=C)
        _growA(a="상품명"), _growA(a="VID"),                        # v4 좌측 라벨(A) — 키워드 아님(소헤더 전)
        _growA(a="키워드", g="비고"),                               # 키워드 소헤더(A열)
        _growA(a="텀블러", g="노출 순위"), _growA(a="보온 텀블러", g="노출 순위"),
        _growA(a="v4직원키워드", g=""),                             # 직원 직접 입력(A열)
    ]}
    staff4 = gsheet_stats.read_staff_keywords(_StatsFake(grid4), wb2)
    assert staff4.get(("가게A", "텀블러")) == ["텀블러", "보온 텀블러", "v4직원키워드"], staff4
    n4 = gsheet_stats.merge_staff_keywords(_StatsFake(grid4), wb2)
    assert n4 == 1 and "v4직원키워드" in wb2.product_keywords("가게A", "텀블러"), wb2.product_keywords("가게A", "텀블러")
    # v4 A열 라벨(상품명/VID)은 키워드로 오인하지 않아야(소헤더 전이라 in_kw=False)
    assert "상품명" not in staff4.get(("가게A", "텀블러"), []) and "VID" not in staff4.get(("가게A", "텀블러"), [])
    _ok("직원 키워드 v4 A열 레이아웃 정확 파싱·좌측 라벨(상품명/VID) 오인 안 함·머지 반영")


def t8_exec_retry() -> None:
    """공통 재시도(_exec) — 일시적 오류(read timeout·429·5xx)는 지수백오프 재시도로 흡수,
    영구오류는 즉시 실패. 판매수집·키워드·순위 등 모든 구글시트 반영이 이 경로를 거친다."""
    import socket
    import time as _t
    from coupang_analytics.gsheet_api import GSheetClient, GSheetError

    class _Req:
        def __init__(self, fail_n, exc):
            self.n = 0
            self.fail_n = fail_n
            self.exc = exc

        def execute(self):
            self.n += 1
            if self.n <= self.fail_n:
                raise self.exc
            return {"ok": True, "tries": self.n}

    logs: list[str] = []
    c = GSheetClient("https://docs.google.com/spreadsheets/d/ABC123def456/edit",
                     sa_info={"client_email": "x@y.z"}, on_log=logs.append)
    orig_sleep = _t.sleep
    _t.sleep = lambda s: None                      # 테스트 즉시 실행(백오프 대기 제거)
    try:
        # (A) read timeout 2회 후 성공 → 재시도로 흡수
        r = c._exec(_Req(2, socket.timeout("The read operation timed out")), "통계 미러링")
        assert r["ok"] and r["tries"] == 3, f"재시도 후 성공 실패: {r}"
        assert sum("재시도" in m for m in logs) >= 2, f"재시도 로그 부족: {logs}"
        # (B) 계속 timeout → 재시도 소진 후 GSheetError
        try:
            c._exec(_Req(99, socket.timeout("timed out")), "영구타임아웃")
            raise AssertionError("영구 timeout인데 예외 안 남")
        except GSheetError:
            pass
        # (C) 비일시적 오류(400류)는 재시도 없이 즉시 실패
        logs.clear()
        try:
            c._exec(_Req(99, ValueError("invalid range 400")), "영구오류")
            raise AssertionError("비일시적인데 예외 안 남")
        except GSheetError:
            pass
        assert not any("재시도" in m for m in logs), f"비일시적인데 재시도함: {logs}"
    finally:
        _t.sleep = orig_sleep
    _ok("공통 재시도(_exec): 일시적 timeout 흡수·영구 timeout 소진 실패·비일시적 즉시 실패")


def t8b_quota_429_batch() -> None:
    """[8b] 분당 읽기 한도(429) — 11-09 재현: 백업이 시트마다 37회 + 직원 키워드 28회째 429·재시도 합 15초로는 1분이 안 지나
    10-11 부터 거의 매일 직원 키워드 미반영. ① 여러 시트 = 묶어 읽기(20시트당 요청 1번) ② 429 는 합 100초 기다림."""
    import time as _t
    from coupang_analytics.gsheet_api import GSheetClient, GSheetError

    class _Http(Exception):
        def __init__(self, status):
            super().__init__(f"HttpError {status}")
            self.resp = type("R", (), {"status": status})()

    class _Svc:                       # 분당 60회 넘으면 429 를 내는 가짜 구글(1분 안 = 이 시험 전체)
        def __init__(self):
            self.n, self.asked = 0, []

        def spreadsheets(self):
            return self

        def values(self):
            return self

        def batchGet(self, spreadsheetId, ranges, valueRenderOption, dateTimeRenderOption):
            svc = self
            self.asked.append(list(ranges))

            class _R:
                def execute(self_):
                    svc.n += 1
                    if svc.n > 60:
                        raise _Http(429)
                    return {"valueRanges": [{"values": [[r.strip("'"), "값"]]} for r in ranges]}
            return _R()

    c = GSheetClient("https://docs.google.com/spreadsheets/d/ABC123def456/edit", sa_info={"client_email": "x@y.z"})
    c._svc, c._HttpError = _Svc(), _Http
    names = [f"계정{i}" for i in range(37)]
    got = c.read_values_batch(names)
    assert c._svc.n == 2 and [len(a) for a in c._svc.asked] == [20, 17], (c._svc.n, c._svc.asked)
    assert list(got) == names and got["계정36"] == [["계정36", "값"]], got
    # 직원 키워드 34시트 = 요청 1~2번(시트마다 읽지 않음)
    wb = _sample_workbook()
    fake = _StatsFake({b: [] for b in wb.account_sheets()})
    gsheet_stats.read_staff_keywords(fake, wb)
    assert fake.calls == 1, fake.calls
    # 429 = 합 100초 기다림(분당 한도 1분이 지나게) · 다른 일시 오류는 그대로 1~8초
    waits: list[float] = []
    orig_sleep = _t.sleep
    _t.sleep = waits.append

    class _Req:
        def __init__(self, status, fail_n):
            self.status, self.fail_n, self.k = status, fail_n, 0

        def execute(self):
            self.k += 1
            if self.k <= self.fail_n:
                raise _Http(self.status)
            return {"ok": self.k}
    try:
        assert c._exec(_Req(429, 3), "묶어 읽기") == {"ok": 4}
        assert [int(w) for w in waits] == [10, 20, 30] and sum(waits) >= 60, waits
        waits.clear()
        try:
            c._exec(_Req(429, 99), "계속 429")
            raise AssertionError("429 가 계속인데 예외 안 남")
        except GSheetError as exc:
            assert "429" in str(exc), exc
        assert sum(waits) >= 100, waits
        waits.clear()
        c._exec(_Req(503, 2), "서버 일시 오류")
        assert [int(w) for w in waits] == [1, 2], waits
    finally:
        _t.sleep = orig_sleep
    _ok("묶어 읽기 37시트=요청 2번·직원 키워드=1번 · 429 기다림 합 100초(10·20·30·40)·5xx 는 1·2·4·8초 그대로")


def t9_legacy_format_mismatch() -> None:
    print("[9] 포맷 불일치 저항성 — 옛 결과 구글 계정목록(7열·상품/계정ID 옛순서)에 새 포맷 갱신이 정상 수렴")
    # 기존 결과 구글시트 = 옛 레거시(7열·대표자 없음·순서 사업자→상품→계정ID→체험단3→상태). 새 포맷과 불일치.
    old = [
        ["계정목록 · 상품 2개"], list(_HEAD_OLD7),
        ["biz_A", "상품1", "A", "2026-09-01", "2026-09-30", "", "체험단중"],   # 옛: 상품 C·계정ID D
        ["biz_A", "상품2", "A", "", "", "", "예정"],
    ]
    fc = _FakeClient(old)
    desired = [_R("A", "상품1", gi.marketing_key("A", "상품1"), "체험단중"),
               _R("A", "상품2", gi.marketing_key("A", "상품2")),
               _R("A", "상품9", gi.marketing_key("A", "상품9"))]   # 신규 1
    plan = gi.sync_index(fc, desired)     # 예외 없이 수렴해야
    kinds = [k for b in fc.batches for r in b for k in r]
    assert any("insertDimension" in x for x in kinds), "옛 7열 → 대표자 열 삽입 마이그레이션 누락"
    assert any("moveDimension" in x for x in kinds), "옛 순서(상품C·계정ID D) → 계정ID 열 이동 마이그레이션 누락"
    assert any("appendDimension" in x or "insertDimension" in x for x in kinds), "그리드 확장/삽입 누락"
    # 마이그레이션 적용 후: 기존 상품1·2는 매칭(update), 상품9만 신규 삽입 → 불일치인데도 중복 재생성 없음
    assert len(plan.inserts) == 1 and plan.inserts[0][1].product == "상품9", f"불일치 수렴 실패: inserts={[(g,r.product) for g,r in plan.inserts]}"
    # 최종 헤더가 새 포맷(대표자·사업자·계정ID·상품…)으로 수렴(_header_request가 라벨 최신화)
    hdr_reqs = [r for b in fc.batches for r in b if "updateCells" in r
                and r["updateCells"]["start"].get("rowIndex") == gi.HEADER_ROW0]
    flat_hdr = str(hdr_reqs)
    assert "계정ID" in flat_hdr and "대표자" in flat_hdr, "헤더 새 포맷 라벨 미기록"
    _ok("옛 7열+옛 순서 계정목록 → rep삽입·열이동·헤더최신화·그리드확장으로 무오류 수렴(중복 재생성 없음)")


def t10_stats_full_replace_mismatch() -> None:
    print("[10] 포맷 불일치 저항성 — 통계 시트는 전체 교체라 옛 치수/병합 무관하게 정상 덮어쓰기")
    wb = _sample_workbook()
    # 기존 통계 시트가 있든 없든 push_statistics 는 ensure_sheets 후 전체교체(unmerge→resize→updateCells→merge)
    fc = _FakeClient([], titles=[])   # 시트 없음(최초) — ensure_sheets 로 생성
    gids = gsheet_stats.push_statistics(fc, wb, on_log=lambda m: None)
    assert "가게A" in gids, "통계 시트 gid 반환 실패"
    kinds = [k for b in fc.batches for r in b for k in r]
    for need in ("unmergeCells", "updateSheetProperties", "updateCells"):
        assert need in kinds, f"통계 전체교체 요청 누락: {need}"
    # 그리드 리사이즈가 데이터 크기로 먼저 설정돼(치수 불일치 흡수) updateCells 가 그 안에 들어감
    gp = next(r for b in fc.batches for r in b if "updateSheetProperties" in r)["updateSheetProperties"]["properties"]["gridProperties"]
    assert gp["rowCount"] >= 1 and gp["columnCount"] >= 1, gp
    _ok("통계 시트 전체교체(unmerge→resize→updateCells→merge) → 기존 포맷/치수/병합 무관 정상 덮어쓰기")


def t11_move_across_title_merge() -> None:
    print("[11] 라이브 400 수정 — 제목 병합(A1:I1) 있는 옛 시트도 계정ID 열이동이 병합해제→이동→재병합으로 무오류")
    # 실측 재현: 옛 8열(체험단효과 없음)·옛 순서(상품 C·계정ID D)·제목 A1:H1 병합. 병합 가로지르는 열이동=Google 400.
    old8 = ["대표자", "사업자", "상품명(클릭 이동)", "계정ID", "체험단 시작일", "체험단 종료일", "모니터링 종료일", "상태"]
    vals = [
        ["계정목록 · 상품 2개"], list(old8),
        ["대표A", "biz_A", "상품1", "A", "", "", "", "예정"],       # 옛 순서: C=상품·D=계정ID
        ["대표A", "biz_A", "상품2", "A", "", "", "", "판매중지"],
    ]
    # 제목 병합 A1:H1(0-based 행0·열0~8) — 이게 있으면 옛 코드의 raw moveDimension 은 FakeClient 가 400 재현
    fc = _FakeClient(vals, col_count=8, merges=[(0, 1, 0, 8)])
    desired = [_R("A", "상품1", gi.marketing_key("A", "상품1"), "체험단중"),
               _R("A", "상품2", gi.marketing_key("A", "상품2"))]
    plan = gi.sync_index(fc, desired)     # 수정 전이면 여기서 RuntimeError(400 재현)·수정 후 무오류
    # ⚠ 3배치 구조(라이브 400 근본수정 2026-09-28·output(9)): ①unmerge(+열확장) ②moveDimension **단독** ③mergeCells 단독.
    #   moveDimension 을 단독 배치로 먼저 확정해야, 재병합(장식) 실패가 열이동까지 롤백하지 않는다(atomic).
    um_bi = next((i for i, b in enumerate(fc.batches) if any("unmergeCells" in r for r in b)), None)
    mv_bi = next((i for i, b in enumerate(fc.batches) if any("moveDimension" in r for r in b)), None)
    mg_bi = next((i for i, b in enumerate(fc.batches) if any("mergeCells" in r for r in b)), None)
    assert um_bi is not None and mv_bi is not None and mg_bi is not None, "unmerge/move/merge 배치 없음"
    assert um_bi < mv_bi < mg_bi, f"순서(unmerge<move<merge) 위반: um={um_bi} mv={mv_bi} mg={mg_bi}"
    assert all("mergeCells" not in r for r in fc.batches[mv_bi]), "moveDimension 배치에 mergeCells 섞임(단독 아님·롤백 위험)"
    assert any("appendDimension" in r for r in fc.batches[um_bi]), "옛 8열 → N_COLS 그리드 확장 누락"
    assert plan.total_rows == 2 and not plan.inserts, f"수렴 실패: total={plan.total_rows} inserts={len(plan.inserts)}"
    _ok("제목 병합 옛 시트 → 3배치(해제·이동단독·재병합)로 400 없이 수렴")


def t11b_merge_failure_nonfatal() -> None:
    print("[11b] 제목 재병합 400 이어도 비치명 — 계정ID 열이동은 확정되고 계정목록 동기화 완주(output(9) 2026-09-28)")
    old8 = ["대표자", "사업자", "상품명(클릭 이동)", "계정ID", "체험단 시작일", "체험단 종료일", "모니터링 종료일", "상태"]
    vals = [["계정목록 · 상품 2개"], list(old8),
            ["대표A", "biz_A", "상품1", "A", "", "", "", "예정"],
            ["대표A", "biz_A", "상품2", "A", "", "", "", "판매중지"]]
    logs: list[str] = []
    fc = _FakeClient(vals, col_count=8, merges=[(0, 1, 0, 8)], raise_on_merge=True)   # mergeCells=400 시뮬
    desired = [_R("A", "상품1", gi.marketing_key("A", "상품1")),
               _R("A", "상품2", gi.marketing_key("A", "상품2"))]
    plan = gi.sync_index(fc, desired, on_log=logs.append)   # 재병합 실패해도 예외 전파 없이 완주해야
    mv_bi = next((i for i, b in enumerate(fc.batches) if any("moveDimension" in r for r in b)), None)
    assert mv_bi is not None, "열이동 배치 없음"
    # move 는 merge(400) 이전에 단독 커밋됐으므로 _v 에 반영(계정ID 가 C(2)로 이동)
    hdr = fc._v[1]
    assert hdr[gi.COL_ACCOUNT] == "계정ID", f"열이동 미확정(계정ID 가 C 로 안 옴): {hdr}"
    assert plan.total_rows == 2, f"재병합 실패로 동기화 중단됨(비치명 아님): total={plan.total_rows}"
    assert any("제목 재병합 건너뜀" in m for m in logs), f"재병합 실패 경고 로그 없음(조용한 실패 금지): {logs}"
    _ok("재병합 400 = 비치명(로그만)·열이동/동기화는 정상 완주(계정목록 갱신 보장)")


def t11c_stock_migration_frozen_cols() -> None:
    print("[11c] 회사재고·그로스재고 삽입 마이그레이션 — 고정 열(frozen=9) 시트도 제목 재병합 400 없이 수렴(D8 2026-09-29)")
    # 옛 포맷(회사재고·그로스재고 없음·rep+계정ID 새 순서) 9열 + 제목 A1:I1 병합 + 고정 열 9.
    hdr9 = ["대표자", "사업자", "계정ID", "상품명(클릭 이동)", "체험단 시작일", "체험단 종료일",
            "모니터링 종료일", "상태", "체험단효과"]
    vals = [["계정목록 · 상품 1개"], list(hdr9),
            ["대표A", "biz_A", "A", "상품1", "", "", "", "예정", ""]]
    fc = _FakeClient(vals, col_count=9, merges=[(0, 1, 0, 9)], frozen_cols=9)   # 라이브 조건 재현(A1:I1·고정 9)
    logs: list[str] = []
    # 직접 마이그레이션 호출(예외 없이 통과해야 — 고정 열을 batch1에서 0으로 리셋하므로 A1:K1 재병합 성공)
    gi._ensure_stock_columns(fc, "계정목록", fc.sheet_id("계정목록"), on_log=logs.append)
    assert fc._frozen_cols == 0, f"고정 열 미리셋(재병합 400 재발): frozen={fc._frozen_cols}"
    assert (0, 1, 0, gi.N_COLS) in fc._merges, f"제목 A1:K1 재병합 안 됨: {fc._merges}"
    assert not any("제목 재병합 건너뜀" in m for m in logs), f"재병합이 400으로 건너뛰어짐(고정 리셋 실패): {logs}"
    # batch1(선커밋)에 고정 해제(updateSheetProperties frozenColumnCount=0)가 있어야
    b1 = fc.batches[0]
    assert any((r.get("updateSheetProperties", {}).get("properties", {})
                .get("gridProperties", {}) or {}).get("frozenColumnCount") == 0 for r in b1), \
        "batch1에 고정 열 해제 요청 없음(재병합 400 회피 실패)"
    _ok("고정 열 시트도 batch1 고정 해제 선커밋으로 제목 A1:K1 재병합 정상(400 없음)·비치명 경고도 안 남음")


def t12_delete_ghost_product_rows() -> None:
    print("[12] 유령 상품 행 삭제 — 마스터에 없는 상품 행만 삭제·미수집 계정/현행 상품/판매중지(대장) 보존(소유자 2026-09-29)")
    heads = gi._heads()
    def _row(rep, biz, aid, prod, st=""):
        r = [rep, biz, aid, prod] + [""] * (gi.N_COLS - 4)
        r[gi.COL_STATUS] = st
        return r
    vals = [["계정목록"], list(heads),
            _row("대표A", "가게A", "idA", "상품1"),                 # 행2(idx2) 현행 → 유지
            _row("대표A", "가게A", "idA", "유령상품", "⛔ 판매중지"),  # 행3(idx3) 마스터에 없음 → 삭제
            _row("대표B", "가게B", "idB", "상품2")]                 # 행4(idx4) 미수집 계정(로스터에 없음) → 유지
    fc = _FakeClient(vals, col_count=gi.N_COLS)
    desired = [gi.IndexRow(business="가게A", product="상품1", account_id="idA", status="",
                           key=gi._synth_key("idA", "상품1"))]   # 로스터=가게A 상품1만
    n = gi._delete_missing_product_rows(fc, "계정목록", desired)
    assert n == 1, f"삭제 행수 {n} (유령상품만 삭제돼야)"
    dels = [r for b in fc.batches for r in b if "deleteDimension" in r]
    assert len(dels) == 1 and dels[0]["deleteDimension"]["range"]["startIndex"] == 3, f"유령상품(idx3) 삭제 아님: {dels}"
    # 미수집 계정(가게B/idB)은 desired 에 없음 → 건드리지 않음(계정 통째 삭제는 delete_accounts 담당)
    _ok("마스터에 없는 유령 상품 행만 삭제 · 현행 상품·미수집 계정 행 보존(원장은 관리중단 이력 보존)")


def t13_backup_result_via_sa() -> None:
    print("[13] 백업 — 결과시트는 SA(Sheets API) 값 스냅샷으로 백업·관리대장은 평문비번이라 로컬백업 생략(보안)")
    from coupang_analytics import pipeline_gsheet as pg
    from coupang_analytics import gsheet_api as ga

    class _FakeBackupClient:
        def __init__(self, url, **kw):
            self.url = url

        def sheet_titles(self):
            return ["계정목록", "가게A"]

        def read_values_batch(self, sheets, unformatted=False):
            g = {"계정목록": [["대표", "사업자"], ["대표A", "biz_A"]], "가게A": [["키워드", "순위"], ["텀블러", "3"]]}
            return {s: g.get(s, []) for s in sheets}

    orig = ga.GSheetClient
    ga.GSheetClient = _FakeBackupClient   # 백업 헬퍼가 gsheet_api.GSheetClient 를 쓰므로 여기 패치
    try:
        d = Path(tempfile.mkdtemp())
        logs: list[str] = []
        pg.backup_sources(str(d), input_url="https://x/ledger", output_url="https://x/result",
                          on_log=logs.append)
    finally:
        ga.GSheetClient = orig
    bdir = d / "백업"
    result_files = list(bdir.glob("결과시트_*.xlsx"))
    ledger_files = list(bdir.glob("관리대장_*.xlsx"))
    joined = "\n".join(logs)
    assert len(result_files) == 1, f"결과시트 SA 백업 안 됨(공개export 401 경로 잔존?): {list(bdir.glob('*'))}"
    assert not ledger_files, f"관리대장이 로컬 백업됨(평문 비번 유출 위험): {ledger_files}"
    assert "관리대장" in joined and "평문" in joined, f"관리대장 생략 사유 로그 없음: {joined}"
    wb = openpyxl.load_workbook(result_files[0])
    assert "계정목록" in wb.sheetnames and "가게A" in wb.sheetnames, wb.sheetnames
    assert wb["가게A"].cell(2, 1).value == "텀블러", "값 스냅샷 보존 실패"
    _ok("결과시트=SA 값 백업(시트·값 보존)·관리대장=로컬백업 생략(평문비번 보안)·공개export 401 폐기")


def t14_sheet_id_robust() -> None:
    print("[14] sheet_id_from_url 보강 — 중복붙여넣기 URL에서도 실제 ID, 깨진 링크는 예외(2026-10-03)")
    from coupang_analytics.gsheet import sheet_id_from_url as f
    ID = "1Fb_G1Jz3EmYbu_SnDVPXiMmO7In7vq6d_lfFPriQYq0"
    base = "https://docs.google.com/spreadsheets/d/"
    assert f(base + ID + "/edit?gid=123#gid=123") == ID, "정상 URL"
    assert f(base + "https://docs.google.com/spreadsheets/d/" + ID + "/edit") == ID, "중복 붙여넣기 URL(과거 'https' 404)"
    assert f(ID) == ID, "순수 ID"
    # 유효 ID 없음(중복/깨진) → ValueError
    for bad in (base + "https", base + "http"):
        try:
            f(bad); raise AssertionError("깨진 URL인데 예외 안 남: " + bad)
        except ValueError:
            pass
    _ok("중복/깨진 URL 방어 — 유효 ID만 채택(마지막)·없으면 명확한 ValueError")


def t15_password_candidates() -> None:
    print("[15] 관리대장 비번 후보(D-012) — 한 계정 여러 줄 값이 다르면 후보 여럿·적은 줄 값 먼저·빈 칸 무시")
    from coupang_analytics.input_list import parse_password_candidates
    hdr = ["사업자", "계정아이디", "비밀번호", "상품명"]
    # 실측 모양: DW커머스 9줄 중 1줄(3행)만 다른 값·반달 2줄 서로 다름·단일 계정·빈 칸 줄
    rows = [["관리대장"], hdr,
            ["DW", "dalbong", "OLD", "p1"], ["DW", "dalbong", "NEW", "p2"]] + [["DW", "dalbong", "OLD", f"p{i}"] for i in range(3, 10)] + [
            ["반달", "mrc", "A57", "q1"], ["반달", "mrc", "B60", "q2"],
            ["단일", "solo", "PW", "s1"], ["단일", "solo", "", "s2"],
            ["빈칸", "empty", "", "e1"]]
    c = parse_password_candidates(rows)
    assert [x.password for x in c["dalbong"]] == ["NEW", "OLD"] and c["dalbong"][0].rows == (4,), c["dalbong"]
    assert [x.password for x in c["mrc"]] == ["A57", "B60"], "같은 줄 수면 위쪽 행 먼저"
    assert [x.password for x in c["solo"]] == ["PW"] and "empty" not in c, "빈 칸은 후보 아님(저장값 유지는 앱)"
    pw = _first_pw(rows)
    assert pw == {"dalbong": "NEW", "mrc": "A57", "solo": "PW"}, f"단일 값 = 첫 후보(예전: 마지막 줄 값): {pw}"
    _ok("후보 여럿(행 번호 포함)·적은 줄 먼저·같으면 위쪽 행·빈 칸 무시·로그인 첫 시도=첫 후보")


def t16_password_trim() -> None:
    print("[16] 관리대장 비번 앞뒤 공백 제거(D-018) — 공백 때문에 로그인 거부되던 실측(DW·플랜잇·반달) 재발 방지")
    from coupang_analytics.input_list import parse_password_candidates
    hdr = ["사업자", "계정아이디", "비밀번호", "상품명"]
    # 실측 모양(2026-10-10): DW = 1줄 옛 값 + 7줄 '새 값 + 끝 공백' · 플랜잇 = 유일 값 끝 공백 ·
    # 반달 = 한 줄만 끝 공백(나머지와 공백만 다름) · 공백만 있는 칸(\xa0 포함) = 빈 칸
    rows = [["관리대장"], hdr,
            ["DW", "dalbong", "NEW ", "p1"], ["DW", "dalbong", "OLD", "p2"]] + [["DW", "dalbong", "NEW ", f"p{i}"] for i in range(3, 9)] + [
            ["플랜잇", "plan", " PLAN\t", "q1"],
            ["반달", "mrc", "SAME ", "m1"], ["반달", "mrc", "SAME", "m2"],
            ["공백", "blank", " \xa0", "b1"]]
    c = parse_password_candidates(rows)
    dw = {x.password: x for x in c["dalbong"]}
    assert set(dw) == {"NEW", "OLD"}, f"제출값 = 공백 뗀 값: {list(dw)}"
    assert dw["NEW"].rows == (3, 5, 6, 7, 8, 9, 10) and dw["NEW"].trimmed == (3, 5, 6, 7, 8, 9, 10), dw["NEW"]
    assert dw["OLD"].trimmed == (), "공백 없던 줄은 경고 대상 아님"
    assert [(x.password, x.trimmed) for x in c["plan"]] == [("PLAN", (11,))], c["plan"]
    assert [(x.password, x.rows, x.trimmed) for x in c["mrc"]] == [("SAME", (12, 13), (12,))], \
        f"공백만 다른 두 값 = 한 후보(불필요한 오답 제출 없음): {c['mrc']}"
    assert "blank" not in c, "공백만 있는 칸 = 빈 칸(후보 아님·저장값 유지)"
    _ok("앞뒤 공백(스페이스·탭·\\xa0) 제거 후 제출·공백만 다른 값 합침·공백만=빈 칸·trimmed 행 기록(경고용)")


def t17_restore_master_via_sa() -> None:
    print("[17] 마스터 복원(E2) — 공개 export(401) 대신 SA 로 읽고 숫자는 숫자 그대로·인덱스 탭 제거")
    from coupang_analytics import pipeline_gsheet as pg
    from coupang_analytics import gsheet_api as ga
    src = Path(tempfile.mkdtemp()) / "src.xlsx"
    _sample_workbook().save(src)
    xl = openpyxl.load_workbook(src)
    grids = {n: [list(r) for r in xl[n].iter_rows(values_only=True)]
             for n in xl.sheetnames if xl[n].sheet_state == "visible"}   # 결과시트 = 가시 시트 미러
    grids["계정목록"] = [["대표자", "사업자"], ["홍길동", "가게A"]]          # 결과시트 인덱스 탭(공백 없음)
    asked: list[bool] = []

    class _FakeRestoreClient:
        def __init__(self, url, **kw):
            pass

        def sheet_titles(self):
            return list(grids)

        def read_values_batch(self, sheets, unformatted=False):
            asked.append(unformatted)
            return {s: grids.get(s, []) if unformatted else [["" if v is None else str(v) for v in r] for r in grids.get(s, [])]
                    for s in sheets}

    orig = ga.GSheetClient
    ga.GSheetClient = _FakeRestoreClient
    try:
        d = Path(tempfile.mkdtemp())
        ok = pg.restore_master_from_gsheet(d, "https://x/result", on_log=lambda m: None)
    finally:
        ga.GSheetClient = orig
    assert ok, "복원 실패(공개 export 경로 잔존?)"
    assert asked and all(asked), f"저장 타입(UNFORMATTED)으로 읽지 않음: {asked}"
    master = pg._master_path(d)
    wb = OutputWorkbook.load(master)
    assert wb.products_of("가게A") == ["텀블러"], wb.products_of("가게A")
    assert "텀블러" in wb.product_keywords("가게A", "텀블러")
    nums = [c.value for ws in openpyxl.load_workbook(master).worksheets for row in ws.iter_rows() for c in row
            if c.value in (5, 3)]
    assert nums, "판매·순위 숫자가 글자로 복원됨"
    assert "계정목록" not in openpyxl.load_workbook(master).sheetnames, "인덱스 탭 잔존"
    _ok("결과시트→마스터 복원 = SA·저장 타입 그대로(숫자 보존)·인덱스 탭 제거")


def _fill_master() -> OutputWorkbook:
    """빈 칸 채움(T-159)용 마스터 — 가게A 상품 2개(텀블러·머그) · 날짜 칸 09.10~09.12 · 09.11 판매량·순위는 비어 있음."""
    wb = OutputWorkbook.empty()
    wb.ensure_product_block("가게A", "텀블러", config.KIND_CONTRACT, ["텀블러", "보온 텀블러"])
    wb.ensure_product_block("가게A", "머그", config.KIND_CONTRACT, ["머그컵"])
    for d in ("09.10", "09.11", "09.12"):
        wb.ensure_date("가게A", d)
    wb.set_product_metric("가게A", "텀블러", config.M_SALES, "09.10", 4)
    wb.set_product_metric("가게A", "텀블러", config.M_SALES, "09.12", 6)
    wb.set_product_metric("가게A", "텀블러", config.M_VISITORS, "09.11", 30)    # 마스터 값 있음(시트 값과 다름)
    wb.set_product_metric("가게A", "머그", config.M_SALES, "09.10", 1)
    return wb


def _mirror(ws) -> list[list]:
    """마스터 시트 → 결과 시트 격자(push_statistics 미러와 같은 위치)."""
    return [[ws.cell(r, c).value for c in range(1, ws.max_column + 1)] for r in range(1, ws.max_row + 1)]


class _FillFake(_StatsFake):
    """읽기 실패 흉내(⑥) — 묶어 읽기에서 예외."""
    def read_values_batch(self, sheets, unformatted=False):
        raise RuntimeError("429 가짜 한도 초과")


def t18_fill_blank_from_sheet() -> None:
    print("[18] 결과 시트 → 마스터 빈 칸 채움(T-159) — 빈 칸만·날짜 글자로 열 찾기·행 다르면 블록 건너뜀·이번 회차 칸 뺌")
    from coupang_analytics import gsheet_fill, pipeline_gsheet
    wb = _fill_master()
    ws = wb.wb["가게A"]
    grid = _mirror(ws)
    c10, c11, c12 = (wb._date_col["가게A"][d] for d in ("09.10", "09.11", "09.12"))
    r_s, r_v = wb._metric_row[("가게A", "텀블러", config.M_SALES)], wb._metric_row[("가게A", "텀블러", config.M_VISITORS)]
    r_k = wb._kw_row[("가게A", "텀블러", "텀블러")]
    r_m = wb._metric_row[("가게A", "머그", config.M_SALES)]
    grid[r_s - 1][c11 - 1] = 5           # ① 다른 PC 가 시트에 채운 11일 판매량(마스터 빈 칸)
    grid[r_v - 1][c11 - 1] = 99          # ② 마스터 값(30) 있는 칸 → 안 바꿈
    grid[r_s - 1][c10 - 1] = 444         # ② 마스터 값(4) 있는 칸 → 안 바꿈
    grid[r_k - 1][c11 - 1] = "7위"        # 순위행(키워드 같음) → 채움
    grid[r_m - 1][c12 - 1] = 2           # ⑤ 이번 회차 칸(09.12) → 안 씀
    grid[r_m - 1][c11 - 1] = ""          # 시트도 빈 칸 → 그대로
    got = gsheet_fill.fill_blank_cells(wb, {"가게A": grid}, skip_labels=["09.12"])
    assert got == {"가게A": 2}, got
    assert ws.cell(r_s, c11).value == 5 and ws.cell(r_k, c11).value == "7위", (ws.cell(r_s, c11).value, ws.cell(r_k, c11).value)
    assert ws.cell(r_v, c11).value == 30 and ws.cell(r_s, c10).value == 4, "마스터 값 있는 칸을 바꿈"
    assert ws.cell(r_m, c12).value is None, "이번 회차 칸을 채움"
    assert gsheet_fill.fill_blank_cells(wb, {"가게A": grid}, skip_labels=["09.12"]) == {"가게A": 0}   # 재실행 무증가
    _ok("① 빈 칸+시트 값 = 채움(판매량·순위) · ② 마스터 값 있는 칸 그대로 · ⑤ 이번 회차 칸 안 씀 · 재실행 0칸")

    # ③ 시트 날짜 칸이 하루 밀림(시트엔 09.13 칸이 H 에 더 있음) → 위치 아닌 머리글 글자로 찾아야
    wb = _fill_master()
    ws = wb.wb["가게A"]
    heads = list(wb._date_rows["가게A"])
    shifted = [row[:7] + ["09.13" if (i + 1) in heads else None] + row[7:] for i, row in enumerate(_mirror(ws))]
    shifted[r_s - 1][c11] = 5            # 시트 09.11 = 한 칸 오른쪽(c11+1, 0-based c11)
    shifted[r_s - 1][c11 - 1] = 777      # 마스터 09.11 위치 칸(시트에선 09.12 칸 · 마스터 09.12 = 6 이라 안 씀)
    got = gsheet_fill.fill_blank_cells(wb, {"가게A": shifted})
    assert got == {"가게A": 1} and ws.cell(r_s, c11).value == 5, (got, ws.cell(r_s, c11).value)
    _ok("③ 시트 날짜 칸 한 칸 밀림 → 머리글 '09.11' 로 찾아 5 채움(위치 값 777 안 씀)")

    # ④ 상품명 다른 블록(시트 행 = 다른 상품) → 그 블록 건너뜀 + 로그 · 다른 블록은 채움
    wb = _fill_master()
    ws = wb.wb["가게A"]
    grid = _mirror(ws)
    grid[heads[0] - 1][2] = "다른상품"
    grid[r_s - 1][c11 - 1] = 5
    grid[r_m - 1][c11 - 1] = 3
    logs: list[str] = []
    got = gsheet_fill.fill_blank_cells(wb, {"가게A": grid}, on_log=logs.append)
    assert got == {"가게A": 1} and ws.cell(r_s, c11).value is None and ws.cell(r_m, c11).value == 3, (got, logs)
    assert any("건너뛴 블록 1개" in m and "상품명 다름" in m for m in logs), logs
    # 지표 칸 글자 다름(행 밀림) → 블록 건너뜀 · 순위행 키워드만 다름 → 그 행만 건너뜀
    wb = _fill_master()
    ws = wb.wb["가게A"]
    grid = _mirror(ws)
    grid[r_v - 1][6] = config.M_VIEWS
    grid[r_s - 1][c11 - 1] = 5
    got = gsheet_fill.fill_blank_cells(wb, {"가게A": grid}, on_log=logs.append)
    assert got == {"가게A": 0} and any("지표 다름" in m for m in logs), (got, logs)
    wb = _fill_master()
    ws = wb.wb["가게A"]
    grid = _mirror(ws)
    grid[r_k - 1][0] = "직원이 바꾼 키워드"
    grid[r_k - 1][c11 - 1] = "3위"
    grid[r_s - 1][c11 - 1] = 5
    got = gsheet_fill.fill_blank_cells(wb, {"가게A": grid})
    assert got == {"가게A": 1} and ws.cell(r_k, c11).value is None and ws.cell(r_s, c11).value == 5, got
    _ok("④ 상품명 다름 = 블록 건너뜀+로그 · 지표 글자 다름 = 블록 건너뜀 · 키워드만 다름 = 그 순위행만 건너뜀")

    # ⑥ 읽기 실패 → ⚠ 로그·0칸·마스터 그대로(실행 진행) / ⑦ 시트에 없는 사업자 → 건너뜀+로그
    import coupang_analytics.gsheet_api as ga
    orig_sa, orig_cl = ga.load_sa_info, ga.GSheetClient
    wb = _fill_master()
    ws = wb.wb["가게A"]
    grid = _mirror(ws)
    grid[r_s - 1][c11 - 1] = 5
    try:
        ga.load_sa_info = lambda *a, **k: {"client_email": "x@y.z"}
        ga.GSheetClient = lambda url, on_log=None: _FillFake({"가게A": grid})
        logs = []
        assert pipeline_gsheet.pull_gsheet_blank_cells(wb, "https://docs.google.com/spreadsheets/d/X", ["09.12"], logs.append) == 0
        assert any("⚠ 결과 시트 → 마스터 빈 칸 채움 실패" in m and "429" in m for m in logs), logs
        assert ws.cell(r_s, c11).value is None
        wb.ensure_product_block("가게B", "컵", config.KIND_CONTRACT, ["컵"])
        fake = _StatsFake({"가게A": grid})
        ga.GSheetClient = lambda url, on_log=None: fake
        logs = []
        assert pipeline_gsheet.pull_gsheet_blank_cells(wb, "https://docs.google.com/spreadsheets/d/X", ["09.12"], logs.append) == 1
        assert fake.calls == 1, fake.calls
        assert any("'가게A' 결과 시트 → 마스터 빈 칸 채움 1칸" in m for m in logs), logs
        assert any("결과 시트에 없는 사업자 1개" in m and "가게B" in m for m in logs), logs
        assert any(m == "== [구글시트] 결과 시트 → 마스터 빈 칸 채움 1칸(1개 사업자) ==" for m in logs), logs
        assert pipeline_gsheet.pull_gsheet_blank_cells(wb, None, [], logs.append) == 0       # 결과 시트 주소 없음 = 생략
    finally:
        ga.load_sa_info, ga.GSheetClient = orig_sa, orig_cl
    _ok("⑥ 읽기 실패 = ⚠ 로그·0칸·마스터 그대로 · ⑦ 시트에 없는 사업자 = 건너뜀+로그 · 묶어 읽기 1번 · 사업자별·합계 로그")
