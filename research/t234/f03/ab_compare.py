"""F-03 전후 대조 — 고치기 전(계약 1건 = 파일 1개 · 숫자 고정) vs 고친 뒤(계약자 파일 1개 · 수식)를 계약마다 칸 대조.

    python ab_compare.py --before <run_make 결과 폴더(옛 코드)> --after <run_make 결과 폴더(새 코드)> --report <md>

- 고친 뒤 파일 = 엑셀(설치된 Microsoft Excel · COM)로 열어 CalculateFull → 계산된 값을 읽음(openpyxl 은 수식 값을 계산 못 함).
- 대조 칸(계약 시트): 카드 A5·F5·K5·P5 · 계약금액 · 목표 정산 총액 · 도달율 글(8행) · '실적 / 목표' 글(10행) · 막대 보라 칸 수(9행 · 화면 색 DisplayFormat)
  · 그 밖 모든 칸(수식 아닌 칸) 값 그대로인지.
- 전체 요약: 계약 줄 = 그 계약 시트 값(계약금액·목표·실적·도달율·남은 금액) · 합계 줄 = 줄 합 · 상태·순서(진행 중 먼저).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import openpyxl

PURPLE = "5B3FA0"
SUMMARY = "전체 요약"


def _old(path: Path) -> dict:
    """옛 파일(시트 1장) — 옛 품목 금액·합계 수식(D-491)도 엑셀로 계산한 값 · 막대 = 칠한 칸 수."""
    return _excel_values(path, ["셀독 정산서"])["셀독 정산서"]


def _excel_values(path: Path, sheets: list[str]) -> dict:
    import win32com.client as w
    xl = w.DispatchEx("Excel.Application")
    xl.Visible, xl.DisplayAlerts = False, False
    try:
        wb = xl.Workbooks.Open(str(path.resolve()), ReadOnly=True)
        xl.CalculateFull()
        out = {}
        for name in sheets:
            ws = wb.Worksheets(name)
            used = ws.UsedRange
            r0, c0 = used.Row, used.Column
            vals = used.Value
            cells = {}
            for i, row in enumerate(vals or ()):
                for j, v in enumerate(row):
                    if v is not None and v != "":
                        col = c0 + j
                        coord = (chr(64 + col) if col <= 26 else "A" + chr(64 + col - 26)) + str(r0 + i)
                        cells[coord] = v
            bar = None
            if name != SUMMARY:
                purple = int(PURPLE[4:6] + PURPLE[2:4] + PURPLE[0:2], 16)          # Excel 색 = BGR
                bar = sum(1 for k in range(1, 21) if ws.Cells(9, k).DisplayFormat.Interior.Color == purple)
            out[name] = {"cells": cells, "bar": bar}
        wb.Close(False)
        return out
    finally:
        xl.Quit()


def _formulas(path: Path) -> dict:
    wb = openpyxl.load_workbook(path)
    out = {ws.title: {c.coordinate for row in ws.iter_rows() for c in row if isinstance(c.value, str) and c.value.startswith("=")}
           for ws in wb.worksheets}
    wb.close()
    return out


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v


def _same(a, b) -> bool:
    a, b = _num(a), _num(b)
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) < 1e-9
    return a == b


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    ap.add_argument("--report", required=True)
    a = ap.parse_args()
    rb = json.loads((Path(a.before) / "_res.json").read_text(encoding="utf-8"))
    ra = json.loads((Path(a.after) / "_res.json").read_text(encoding="utf-8"))
    old = {sid: Path(f) for sid, f in zip(rb["ok"], rb["files"])}
    by_file: dict = {}
    for s in ra["sheets"]:
        by_file.setdefault(s["file"], []).append(s)
    lines = [f"# F-03 전후 대조 — {Path(a.before).name} vs {Path(a.after).name}", "",
             f"- 옛 코드: 계약 {len(rb['ok'])}장 = 파일 {len(rb['files'])}개 · 건너뜀 {len(rb['skipped'])}",
             f"- 새 코드: 계약 {len(ra['ok'])}장 = 파일 {len(ra['files'])}개 · 건너뜀 {len(ra['skipped'])}",
             f"- 만든 계약 같음: {sorted(rb['ok']) == sorted(ra['ok'])} · 건너뜀 id 같음: "
             f"{sorted(s['id'] for s in rb['skipped']) == sorted(s['id'] for s in ra['skipped'])}", ""]
    total_cells = total_diff = formula_cells = 0
    rows = []
    for f, sheets in by_file.items():
        ex = _excel_values(Path(f), [SUMMARY] + [s["sheet"] for s in sheets])
        fx = _formulas(Path(f))
        summ = ex[SUMMARY]["cells"]
        for k, s in enumerate(sheets):
            o = _old(old[s["id"]])
            n = ex[s["sheet"]]
            diff = [(c, v, n["cells"].get(c)) for c, v in o["cells"].items() if not _same(v, n["cells"].get(c))]
            diff += [(c, None, v) for c, v in n["cells"].items() if c not in o["cells"]]
            bar_ok = o["bar"] == n["bar"]
            total_cells += len(o["cells"])
            total_diff += len(diff) + (0 if bar_ok else 1)
            formula_cells += len(fx[s["sheet"]])
            r = 5 + k                                                     # 요약 줄
            summary_row = [summ.get(f"{c}{r}") for c in "EFGHI"]
            sheet_vals = [n["cells"].get(x) for x in ("A5", "F5", "K5", "P5")]
            summary_ok = all(_same(x, y) for x, y in zip(summary_row[1:], sheet_vals))
            rows.append(f"| {s['id'].split(':')[0]} | {s['id'].split(':')[1][:8]} | {s['state']} | {Path(f).name} [{s['sheet']}] | "
                        f"{len(o['cells'])} | {len(fx[s['sheet']])} | {len(diff)} | {o['bar']}→{n['bar']} | "
                        f"{'같음' if summary_ok else '다름 ' + str(summary_row)} | {diff[:4] if diff else ''} |")
        t = 5 + len(sheets)
        sums_ok = all(_same(summ.get(f"{c}{t}"), sum(_num(summ.get(f"{c}{5 + k}")) or 0 for k in range(len(sheets)))) for c in "EFGI")
        states = [summ.get(f"D{5 + k}") for k in range(len(sheets))]
        order_ok = states == sorted(states, key=lambda x: x == "종료")
        rows.append(f"| (요약) | 합계 | {'진행 중 먼저 맞음' if order_ok else '순서 다름'} | {Path(f).name} | | | | | "
                    f"{'합계 = 줄 합' if sums_ok else '합계 다름'} {[summ.get(f'{c}{t}') for c in 'EFGHI']} | |")
        total_diff += (0 if sums_ok else 1) + (0 if order_ok else 1)
    lines += [f"- 계약 시트 칸 {total_cells}개 대조(그중 새 수식 칸 {formula_cells}개 · 엑셀 다시 계산) · 다른 칸 {total_diff}개", "",
              "| 계정 | 계약 | 상태 | 파일 [시트] | 옛 칸 수 | 수식 칸 | 다른 칸 | 막대 칸 | 요약 줄 = 시트 | 다름(앞 4개) |",
              "|---|---|---|---|---|---|---|---|---|---|"] + rows
    Path(a.report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"계약 시트 칸 {total_cells} · 수식 칸 {formula_cells} · 다른 칸 {total_diff} → {a.report}")


if __name__ == "__main__":
    main()
