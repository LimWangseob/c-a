"""F-03 판정 기준 ③ 실기 — 셀독 정산서 사본을 엑셀로 열어 입력 칸(단가·수량)을 채우고 다시 계산 → 관련 칸 전후 값 · 사본 저장.

    python input_demo.py --book <셀독정산서.xlsx> --sheet <계약 시트> --price 3000 --qty 1000 --out <사본.xlsx>
색 = 셀독 양식 상수(settlement_seldoc_sheet PURPLE·YELLOW)를 엑셀 BGR 숫자로 바꿔 화면 색(DisplayFormat)과 비교.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
from coupang_analytics import settlement_seldoc_sheet as SH  # noqa: E402


def _bgr(hexrgb: str) -> int:
    return int(hexrgb[4:6] + hexrgb[2:4] + hexrgb[0:2], 16)


def _rows(path: Path, sheet: str) -> tuple[int, int, int]:
    ws = openpyxl.load_workbook(path)[sheet]
    find = {str(ws.cell(r, 1).value): r for r in range(12, ws.max_row + 1) if ws.cell(r, 1).value}
    return find["품목"] + 1, find["계약금액"], find["목표 정산 총액"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", required=True)
    ap.add_argument("--sheet", required=True)
    ap.add_argument("--price", type=float, required=True)
    ap.add_argument("--qty", type=float, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    shutil.copy2(a.book, out)
    top, amt, goal = _rows(out, a.sheet)
    purple, yellow = _bgr(SH.PURPLE), _bgr(SH.YELLOW)
    import win32com.client as w
    xl = w.DispatchEx("Excel.Application")
    xl.Visible, xl.DisplayAlerts = False, False
    try:
        wb = xl.Workbooks.Open(str(out.resolve()))
        ws, sm = wb.Worksheets(a.sheet), wb.Worksheets("전체 요약")
        row = next(r for r in range(5, 200) if sm.Cells(r, 1).Hyperlinks.Count and a.sheet in sm.Cells(r, 1).Hyperlinks(1).SubAddress)
        total = row
        while not str(sm.Cells(total, 1).Value or "").startswith("합계"):
            total += 1

        def snap() -> dict:
            xl.CalculateFull()
            return {"품목 금액(첫 줄)": ws.Range(f"P{top}").Value, "품목 합계": ws.Range(f"P{amt - 1}").Value, "계약금액": ws.Range(f"F{amt}").Value,
                    "목표 정산 총액": ws.Range(f"F{goal}").Value, "카드 목표": ws.Range("A5").Value, "카드 실적": ws.Range("F5").Value,
                    "카드 도달율": ws.Range("K5").Value, "카드 남은 금액": ws.Range("P5").Value, "도달율 글(8행)": ws.Range("A8").Value,
                    "실적/목표 글(10행)": ws.Range("F10").Value,
                    "막대 보라 칸": sum(1 for k in range(1, 21) if ws.Cells(9, k).DisplayFormat.Interior.Color == purple),
                    "단가 칸 노란 바탕": ws.Cells(top, 11).DisplayFormat.Interior.Color == yellow,
                    "요약 줄(계약금액·목표·실적·도달율·남은)": [sm.Cells(row, c).Value for c in range(5, 10)],
                    "요약 합계 줄": [sm.Cells(total, c).Value for c in range(5, 10)]}
        before = snap()
        ws.Range(f"K{top}").Value = a.price
        ws.Range(f"N{top}").Value = a.qty
        after = snap()
        wb.Save()
        wb.Close(False)
    finally:
        xl.Quit()
    print(f"| 칸 | 입력 전 | 입력 후(단가 {a.price:,.0f} · 수량 {a.qty:,.0f}) |\n|---|---|---|")
    for k in before:
        print(f"| {k} | {before[k]} | {after[k]} |")


if __name__ == "__main__":
    main()
