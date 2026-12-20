"""구글시트 검증 — 공통 준비(경로·가짜 객체·도우미).

verify_gsheet_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_gsheet_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

from coupang_analytics import config  # noqa: E402
from coupang_analytics.gsheet_index import IndexRow  # noqa: E402
from coupang_analytics.input_list import parse_password_candidates  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402


def _first_pw(rows) -> dict:
    """로그인 첫 시도 비번 = 운영 parse_password_candidates 의 첫 후보(D-012)."""
    return {aid: c[0].password for aid, c in parse_password_candidates(rows).items()}


_HEAD = ["대표자", "사업자", "계정ID", "상품명(클릭 이동)",
         "체험단 시작일", "체험단 종료일", "모니터링 종료일", "상태"]   # 항목④(2026-09-25): 계정ID를 상품명 왼쪽으로
_HEAD_OLD7 = ["사업자", "상품명(클릭 이동)", "계정ID",
              "체험단 시작일", "체험단 종료일", "모니터링 종료일", "상태"]   # 마이그레이션 대상 옛 7열(상품·계정ID 순)


def _ok(msg: str) -> None:
    print(f"  ✓ {msg}")


def _R(acct, prod, key, status="예정", rep=None):
    return IndexRow(business=f"biz_{acct}", product=prod, account_id=acct, status=status, key=key,
                    representative=(rep if rep is not None else f"대표_{acct}"))


class _FakeClient:
    def __init__(self, values, titles=None, row_count=1000, col_count=26, merges=None, raise_on_merge=False,
                 frozen_cols=0):
        self._v = values; self.batches = []
        self.spreadsheet_id = "DOC1"   # 내부 링크 = 파일 전체 주소(모바일 앱·2026-10-23)
        self._raise_on_merge = raise_on_merge   # mergeCells 400 시뮬(제목 재병합 실패 재현·비치명 검증용)
        self._row_count = row_count   # 그리드 행수(확장 판단용) — 기본 넉넉히
        self._col_count = col_count   # 그리드 열수(확장 판단용) — 기본 넉넉히(신규 시트 26열)
        self._frozen_cols = frozen_cols   # 고정 열 수 — Google 제약(고정 경계 가로지르는 병합=400) 재현용(D8 2026-09-29)
        self._titles = titles if titles is not None else (["계정목록"] if values else [])
        self._ids = {t: 100 + i for i, t in enumerate(self._titles)}
        # 병합 범위 [(r0,r1,c0,c1)] — Google 제약(병합 가로지르는 열 이동=400) 재현용
        self._merges = list(merges) if merges else []
    def sheet_titles(self): return list(self._titles)
    def sheet_id(self, title): return self._ids.get(title)
    def grid_row_count(self, title): return self._row_count
    def grid_col_count(self, title): return self._col_count
    def ensure_sheet(self, name): return self._ids.get(name, 7)

    def ensure_sheets(self, names):   # push_statistics 용(여러 시트 일괄 생성) — 없으면 새 id 부여
        for nm in names:
            if nm not in self._ids:
                self._ids[nm] = 100 + len(self._ids)
                if nm not in self._titles:
                    self._titles.append(nm)
        return {nm: self._ids[nm] for nm in names}

    def read_grid(self, sheet, notes=False): return self._v, [[None] * len(r) for r in self._v]
    def batch_update(self, reqs):
        self.batches.append(reqs)
        # ⚠ Google 실측: moveDimension 은 **배치 시작 시점**의 병합상태로 검증한다(같은 배치 안의 unmergeCells 는
        #   아직 반영 전 → 400). 이 스냅샷으로 라이브 400 을 재현한다(같은 배치 unmerge+move 는 못 통과).
        merges_at_start = list(self._merges)
        frozen_at_start = self._frozen_cols   # ⚠ 병합도 **배치 시작 시점** 고정열 상태로 검증(같은 배치 unfreeze 무효)
        for r in reqs:   # 마이그레이션 재현: A열(0) 컬럼 삽입 → 모든 행 오른쪽으로 밀림(값 유지)
            ins = r.get("insertDimension")
            if ins and ins["range"].get("dimension") == "COLUMNS" and ins["range"].get("startIndex") == 0:
                self._v = [[""] + list(row) for row in self._v]
            usp = r.get("updateSheetProperties")   # 고정 열 변경 반영(다음 배치의 병합 검증에 쓰임)
            if usp:
                fcnt = (usp.get("properties", {}).get("gridProperties", {}) or {}).get("frozenColumnCount")
                if fcnt is not None:
                    self._frozen_cols = fcnt
            mc = r.get("mergeCells")          # 병합 등록(Google 제약 재현용)
            if mc:
                rgm = mc["range"]
                c0m, c1m = rgm.get("startColumnIndex", 0), rgm.get("endColumnIndex", 0)
                if c0m < frozen_at_start < c1m:   # ⚠ 고정/비고정 열 경계 가로지르는 병합 = 400(D8 라이브 2026-09-29)
                    from coupang_analytics.gsheet_api import GSheetError
                    raise GSheetError("구글 시트 API 오류(status=400): You can't merge frozen and non-frozen columns (fake)")
                if self._raise_on_merge:      # mergeCells 400 시뮬(제목 재병합 실패 재현) — GSheetError 로 올림
                    from coupang_analytics.gsheet_api import GSheetError
                    raise GSheetError('구글 시트 API 오류(status=400): Invalid requests[0].mergeCells (fake)')
                self._merges.append((rgm.get("startRowIndex", 0), rgm.get("endRowIndex", 0),
                                     rgm.get("startColumnIndex", 0), rgm.get("endColumnIndex", 0)))
            um = r.get("unmergeCells")        # 병합 해제 — 범위와 겹치는 병합 제거
            if um:
                rg = um["range"]; r0, r1 = rg.get("startRowIndex", 0), rg.get("endRowIndex", 0)
                c0, c1 = rg.get("startColumnIndex", 0), rg.get("endColumnIndex", 0)
                self._merges = [m for m in self._merges
                                if not (m[0] < r1 and m[1] > r0 and m[2] < c1 and m[3] > c0)]
            dd = r.get("deleteDimension")   # D-106 열 삭제 재현(모니터링 종료일) — 그 열 값 제거·오른쪽이 왼쪽으로
            if dd and dd["range"].get("dimension") == "COLUMNS":
                d0, d1 = dd["range"]["startIndex"], dd["range"]["endIndex"]
                for (mr0, mr1, mc0, mc1) in merges_at_start:   # 보수적 재현: 병합 안 열 삭제는 실패로(이전이 먼저 해제해야)
                    if mc0 <= d0 < mc1 and (mc1 - mc0) > 1:
                        raise RuntimeError("deleteDimension across merged range (fake)")
                self._v = [list(row[:d0]) + list(row[d1:]) for row in self._v]
            mv = r.get("moveDimension")   # 항목④ 열 이동 재현: source 열을 destinationIndex 로(값 유지)
            if mv and mv["source"].get("dimension") == "COLUMNS":
                s = mv["source"]["startIndex"]; dest = mv["destinationIndex"]
                # ⚠ Google 제약 재현: 병합을 **가로지르는** 열 이동은 400(병합보다 좁은 이동이 병합을 쪼갬).
                #   검증은 **배치 시작 시점 병합상태**로(같은 배치 안 unmergeCells 는 아직 미반영 — 라이브 400 재현).
                for (mr0, mr1, mc0, mc1) in merges_at_start:
                    if mc0 <= s < mc1 and (mc1 - mc0) > 1:
                        raise RuntimeError("Invalid requests[].moveDimension: cannot move column across merged range (fake)")
                new_v = []
                for row in self._v:
                    row = list(row)
                    if s < len(row):
                        col = row.pop(s)
                        row.insert(dest if dest < s else dest - 1, col)
                    new_v.append(row)
                self._v = new_v
        return {}


def _sample_workbook() -> OutputWorkbook:
    """작은 실제 OutputWorkbook — 계정 1·상품 1(계약)·키워드 2·값 채움 후 서식 적용."""
    wb = OutputWorkbook.empty()
    wb.set_account_id("가게A", "idA")
    wb.set_representative("가게A", "홍길동")
    wb.ensure_product_block("가게A", "텀블러", config.KIND_CONTRACT, ["텀블러", "보온 텀블러"])
    wb.set_product_vids("가게A", "텀블러", ["111", "222"])
    wb.set_product_metric("가게A", "텀블러", config.CONTRACT_METRICS[0], "2026-09-12", 5)
    wb.set_keyword_rank("가게A", "텀블러", "텀블러", "2026-09-12", 3)
    wb.apply_style()
    return wb


class _StatsFake:
    """사업자 시트명→격자 매핑을 돌려주는 최소 클라이언트(merge_staff_keywords 용)."""
    def __init__(self, grids): self._g, self.calls = grids, 0
    def sheet_titles(self): return list(self._g)
    def read_values_batch(self, sheets, unformatted=False):
        self.calls += 1                                   # 묶어 읽기 1번 = 요청 1번(분당 한도 429 회피 — 11-09)
        return {s: self._g.get(s, []) for s in sheets}
