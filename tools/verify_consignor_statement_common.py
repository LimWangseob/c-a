"""위탁자 정산서 검증 — 공통 준비(경로·가짜 객체·도우미).

verify_consignor_statement_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_consignor_statement_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from coupang_analytics.settlement_consignor_gsheet_layout import MARGIN, PAGE_H  # noqa: E402
from coupang_analytics.settlement_consignor_month_out import LINE_NAMES  # noqa: E402

ISSUED = "2026-11-18"
# 고정 줄(기대 = 승인 샘플 `_render_fixed_sample.py` KIND_ROWS·COMMON_ROWS·SEP_ROWS·FLOW_ROWS 의 정산서 이름 · 코드에서 뽑지 않음)
FIX_KINDS = ["입출고비 (창고에 넣고 꺼냄)", "고객 배송비", "보관비 (오래 둘수록 비쌈)", "바코드 붙이기", "반품 회수비", "반품 재입고비",
             "창고에서 빼내는 비용 (반출)", "반출 배송비", "종류별 내역 전 (정산 예정·쿠팡 미확정)"]
FIX_COMMON = ["판매자서비스이용료", "로켓그로스 세이버 구독료", "비즈니스 인사이트 이용료", "쿠팡 라이브 수수료", "리뷰 이벤트 (체험단)",
              "3PM 매출채권", "채권추심", "상품 표시 없는 창고·운송·보상 비용", "그 밖의 쿠팡 공제"]
FIX_SEP = ["우대수수료 환급 (관리 상품 몫)", "우대수수료 환급 (상품 확인 전 · 계정 전체)",
           "추가지급 (관리 상품 몫)"]         # 셋째 줄 = 소유자 11-19 "줄 추가 (추천)"(T-125 A1 · 통제 전달)
FIX_FLOW = ["쿠팡 입금 완료", "빠른정산으로 먼저 받음", "쿠팡 입금 예정", "쿠팡페이 환급"]


def _tool():
    spec = importlib.util.spec_from_file_location("settlement_consignor_tool", ROOT / "tools" / "settlement_consignor.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class FakeClient:
    """요청을 모으기만 하는 시트 클라이언트(GSheetClient 모양: meta · batch_update)."""

    def __init__(self, old_ids=(0, 1000, 1001)):
        self.calls: list[list[dict]] = []
        self._old = list(old_ids)

    def meta(self, refresh: bool = False) -> dict:
        return {"sheets": [{"properties": {"sheetId": s, "title": f"old{s}"}} for s in self._old]}

    def batch_update(self, requests: list[dict]) -> dict:
        self.calls.append(json.loads(json.dumps(requests)))
        return {}


# ── 합성 자료(손으로 맞춘 금액 · 실제 계정·사람 아님) ──────────────────
def _product(name: str, cols: list[int], pend: list[int] | None = None) -> dict:
    p: dict = {"name": name, **{f"c{k}": cols[k - 1] for k in range(1, 9)}, "subtotal": sum(cols)}
    if pend and any(pend):
        p["pending"] = {**{f"c{k}": pend[k - 1] for k in range(1, 9)}, "subtotal": sum(pend)}
    return p


def synthetic(pending: bool = True, month: str = "2026-09") -> dict:
    """1~8 = 상품 2개 열 합 · 상품 정산액 748,000 · 9 반영 −33,000 · 10 +1,500 → 이번 정산 금액 716,500 ·
    정산 예정 포함이면 확정 전 168,400(1 +200,000 · 3 −21,600 · 6 −10,000)."""
    a = [600_000, -10_000, -64_800, 3_000, -30_000, -50_000, -7_000, 3_000]
    b = [400_000, 0, -43_200, 2_000, -20_000, -30_000, -5_000, 0]
    pa = [200_000, 0, -21_600, 0, 0, -10_000, 0, 0] if pending else [0] * 8
    lines = [{"no": k, "name": LINE_NAMES[k - 1], "amount": a[k - 1] + b[k - 1], "pending": pa[k - 1]} for k in range(1, 9)]
    kinds = [{"name": n, "amount": 0} for n in FIX_KINDS]
    kinds[0]["amount"], kinds[1]["amount"] = -50_000, -20_000 - (0 if pending else 10_000)
    kinds[-1].update(amount=-10_000 if pending else 0, pending=True)
    common = [{"key": f"k{i}", "name": n, "coupang_amount": 0, "applied_amount": 0} for i, n in enumerate(FIX_COMMON)]
    common[0].update(coupang_amount=55_000, applied_amount=-33_000)
    fl = [{"name": n, "desc": "합성", "amount": 0} for n in FIX_FLOW]
    fl[0]["amount"], fl[2]["amount"] = (548_100, 168_400) if pending else (716_500, 0)
    deps = [{"date": f"{month}-10", "desc": "1주 판매 정산", "amount": 300_000}, {"date": f"{month}-17", "desc": "2주 판매 정산", "amount": 248_100},
            {"date": f"{month}-24", "desc": "3주 판매 정산" + (" (예정)" if pending else ""), "amount": 168_400}]
    return {"account": "synth01", "company": "합성상회", "ceo": "합성 위탁자", "period_start": f"{month}-01", "period_end": f"{month}-30",
            "basis_date": "2026-11-15", "status": "정산 예정 포함" if pending else "확정", "lines": lines, "product_subtotal": 748_000,
            "products": [_product("합성 상품 가", a, pa), _product("합성 상품 나", b)], "rg_kinds": kinds,
            "common": {"items": common,
                       "basis_text": "판매 비중 60.0% · 등록 비중 2/5=40.0% 중 작은 쪽 40.0%", "total_coupang": 55_000, "total_applied": -33_000},
            "separate": [{"name": FIX_SEP[0], "amount": 1_500}, {"name": FIX_SEP[1], "amount": 0}, {"name": FIX_SEP[2], "amount": 0}],
            "settle_amount": 716_500,
            "pending_total": 168_400 if pending else 0, "pending_detail": [{"방법": "합성"}] if pending else [],
            "flow": fl, "deposits": deps, "checks": [], "judgments": [], "remarks": [], "_근거": {"적용 비중": 0.4}}


def _rg_line(day: str, start: str, end: str, pct_: int, fin: float = 0, status: str = "지급 완료", **r) -> tuple:
    """로켓그로스 지급 줄 시험 자료 — (key, 장부 줄, 원본 줄 · 최종지급액 = fin)."""
    return ((day, start, end, "로켓그로스", pct_), ["", "", day, start, end, pct_, status], {"채널": "로켓그로스", "최종지급액": fin, **r})


# ── ② 그리기 쪽 ───────────────────────────────────────────────
def _grid(reqs: list[dict]) -> tuple[int, int]:
    gp = reqs[0]["updateSheetProperties"]["properties"]["gridProperties"]
    return gp["rowCount"], gp["columnCount"]


def _overlap(a: dict, b: dict) -> bool:
    return (a["startRowIndex"] < b["endRowIndex"] and b["startRowIndex"] < a["endRowIndex"]
            and a["startColumnIndex"] < b["endColumnIndex"] and b["startColumnIndex"] < a["endColumnIndex"])


def _range_errors(t, nr: int, nc: int) -> tuple[list[str], list]:
    errs, merges = [], []
    for i, r in enumerate(t.requests):
        kind = next(iter(r))
        if kind not in ("mergeCells", "updateBorders"):
            continue
        rg = r[kind]["range"]
        if rg["sheetId"] != t.gid:
            errs.append(f"{t.title} 요청 {i} 다른 탭 {rg['sheetId']}")
        if not (0 <= rg["startRowIndex"] < rg["endRowIndex"] <= nr and 0 <= rg["startColumnIndex"] < rg["endColumnIndex"] <= nc):
            errs.append(f"{t.title} 요청 {i} {kind} 범위 밖 {rg}")
        if kind == "mergeCells":
            merges.append((i, rg))
    return errs, merges


def _size_errors(t, nr: int, nc: int) -> list[str]:
    errs = []
    for r in t.requests:
        if "updateDimensionProperties" in r:
            rg = r["updateDimensionProperties"]["range"]
            if not (0 <= rg["startIndex"] < rg["endIndex"] <= (nr if rg["dimension"] == "ROWS" else nc)):
                errs.append(f"{t.title} 크기 요청 범위 밖 {rg}")
        if "updateCells" in r:
            rows = r["updateCells"]["rows"]
            if len(rows) != nr or any(len(x["values"]) != nc for x in rows):
                errs.append(f"{t.title} updateCells 크기 ≠ 시트 {nr}×{nc}")
    return errs


def structure_errors(plan) -> list[str]:
    """칸 범위 ⊂ 시트 크기 · updateCells 행·열 수 = 시트 크기 · 병합 겹침 없음 · 요청이 모두 자기 탭."""
    errs: list[str] = []
    for t in plan.tabs:
        nr, nc = _grid(t.requests)
        e, merges = _range_errors(t, nr, nc)
        errs += e + _size_errors(t, nr, nc)
        for k, (i, a) in enumerate(merges):
            errs += [f"{t.title} 병합 겹침 요청 {i} · {j}" for j, b in merges[k + 1:] if _overlap(a, b)]
    return errs


def _row_heights(reqs: list[dict]) -> list[int]:
    return [r["updateDimensionProperties"]["properties"]["pixelSize"] for r in reqs
            if "updateDimensionProperties" in r and r["updateDimensionProperties"]["range"]["dimension"] == "ROWS"]


def page_errors(plan) -> list[str]:
    """위탁자 탭: 높이 = 쪽 수 × (PAGE_H + 위아래 여백) · 쪽 경계 = 행 경계 · 쪽마다 첫·끝 행 = 여백."""
    sheet, errs = PAGE_H + 2 * MARGIN, []
    for t in (t for t in plan.tabs if t.kind == "consignor"):
        hs = _row_heights(t.requests)
        if sum(hs) != t.pages * sheet:
            errs.append(f"{t.title} 높이 {sum(hs)} ≠ {t.pages}쪽 × {sheet}")
        bounds = [0]
        for h in hs:
            bounds.append(bounds[-1] + h)
        idx = {b: i for i, b in enumerate(bounds)}
        for p in range(t.pages):
            top, bottom = idx.get(p * sheet), idx.get((p + 1) * sheet)
            if top is None or bottom is None:
                errs.append(f"{t.title} {p + 1}쪽 경계가 행 경계 아님")
            elif hs[top] != MARGIN or hs[bottom - 1] != MARGIN:
                errs.append(f"{t.title} {p + 1}쪽 위아래 여백 ≠ {MARGIN}")
    return errs


def texts(reqs: list[dict]) -> list[tuple[str, list]]:
    out = []
    for r in reqs:
        for row in r.get("updateCells", {}).get("rows", []):
            for v in row["values"]:
                uv = v.get("userEnteredValue", {})
                s = uv.get("stringValue") or uv.get("formulaValue")
                if s:
                    out.append((s, v.get("textFormatRuns", [])))
    return out


def _bold_at(text: str, runs: list, prefix: str) -> bool:
    i, fmt = text.find(prefix), None
    for r in runs:
        if r.get("startIndex", 0) <= i:
            fmt = r["format"]
    return bool(fmt and fmt.get("bold"))


def _consignor_text_errors(t, tx: list, joined: str) -> list[str]:
    errs = []
    pend = t.data.get("status") == "정산 예정 포함"
    if pend and "쿠팡 미확정 금액 포함" not in joined:
        errs.append(f"{t.title}: 1쪽 '쿠팡 미확정 금액 포함' 없음(D-259)")
    if any(p.get("pending") for p in t.data["products"]) and "└ 정산 예정(쿠팡 미확정)" not in joined:
        errs.append(f"{t.title}: 2쪽 '└ 정산 예정(쿠팡 미확정)' 없음(D-251)")
    if pend and f"자료 기준일 {t.data['basis_date']} · 정산 예정 포함" not in joined:
        errs.append(f"{t.title}: 머리 '자료 기준일 · 정산 예정 포함' 없음(D-242)")
    bolds = [_bold_at(s, runs, "판매 기간") for s, runs in tx if "판매 기간" in s and "발행" in s]
    if not bolds or not all(bolds):
        errs.append(f"{t.title}: '판매 기간 … · 발행 …' 줄 굵지 않음 {bolds}(D-260)")
    return errs


def decision_text_errors(plan) -> list[str]:
    errs = []
    for t in (t for t in plan.tabs if t.kind != "evidence"):     # '{n}월 근거' = 내부용 · PDF 안 냄(D-401 ②) → 위탁자 문구 규칙 밖
        tx = texts(t.requests)
        joined = "\n".join(s for s, _ in tx)
        errs += [f"{t.title}: '{bad}' 글자 있음" for bad in ("검토용", "문의", "확정 전 금액", "아직 반영 안 된") if bad in joined]
        if t.kind == "consignor":
            errs += _consignor_text_errors(t, tx, joined)
    return errs


class SheetClient(FakeClient):
    """탭 추가·삭제를 실제 시트처럼 흉내(순서 = 구글 addSheet index 자리에 끼움 · index 없으면 맨 끝) — 남는 탭·순서를 봄."""

    def __init__(self, tabs: list[tuple[int, str]], spreadsheet_id: str = "합성시트"):
        super().__init__(())
        self.tabs, self.spreadsheet_id, self.deleted = list(tabs), spreadsheet_id, []

    def meta(self, refresh: bool = False) -> dict:
        return {"sheets": [{"properties": {"sheetId": i, "title": t}} for i, t in self.tabs]}

    def _add(self, p: dict) -> None:
        assert p["sheetId"] not in [i for i, _ in self.tabs], f"탭 번호 겹침 {p}"
        assert p["title"] not in [t for _, t in self.tabs], f"탭 이름 겹침 {p}"
        self.tabs.insert(p.get("index", len(self.tabs)), (p["sheetId"], p["title"]))

    def batch_update(self, requests: list[dict]) -> dict:
        super().batch_update(requests)
        for r in requests:
            if "addSheet" in r:
                self._add(r["addSheet"]["properties"])
            if "deleteSheet" in r:
                sid = r["deleteSheet"]["sheetId"]
                assert sid in [i for i, _ in self.tabs], f"없는 탭 삭제 {sid}"
                assert len(self.tabs) > 1, "마지막 탭 삭제(구글 거부)"
                self.deleted.append(sid)
                self.tabs = [x for x in self.tabs if x[0] != sid]
        return {}
