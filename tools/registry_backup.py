"""셀독원장 로컬 백업 — 원장 값(json)으로 백업 xlsx 를 만든다(비밀번호 값은 비움, D-479 ② · T-226).

실제 동기화(`registry_sync.py`)는 구글시트에서 읽은 값으로 `registry_gsheet.backup_local` 을 부른다. 이 도구는 같은 함수를
저장된 원장 값으로 돌려, 백업 형식·비밀번호 비우기를 빈 폴더에서 검산한다(이식 시험 `docs/port.toml` · 전역 D-083·D-084).

입력 폴더: `원장값.json` = {시트 이름: [[머리글…], [값…], …]}(원장 시트 5개 전부) · `기준시각.txt` = `YYYY-MM-DD HH:MM:SS`
결과 폴더: `원장_yymmdd_hhmmss.xlsx` + `logs/`(공통 로그·요약)
입력이 틀리면(시트 없음·머리글 없음·셀독원장에 '비밀번호' 열 없음·기준시각 형식) 이유를 알리고 멈춘다(결과 파일 안 만듦).

    python tools/registry_backup.py --input <입력 폴더> --output <결과 폴더>
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import openpyxl  # noqa: E402

from coupang_analytics.core import log  # noqa: E402
from coupang_analytics.registry_gsheet import blank_passwords, backup_local  # noqa: E402
from coupang_analytics.registry_model import ALL_SHEETS, SHEET_MAIN  # noqa: E402

VERSION = "T-226"


def read_input(folder: Path) -> tuple[dict, datetime]:
    """입력 검사 — 틀리면 ValueError(무엇이 어디서 틀렸는지)."""
    raws = json.loads((folder / "원장값.json").read_text(encoding="utf-8"))
    if not isinstance(raws, dict):
        raise ValueError("원장값.json 이 {시트 이름: 값 격자} 형식이 아님")
    for sheet in ALL_SHEETS:
        grid = raws.get(sheet)
        if not isinstance(grid, list) or not grid or not isinstance(grid[0], list) or not grid[0]:
            raise ValueError(f"원장값.json 에 '{sheet}' 시트(머리글 줄)가 없음")
    if "비밀번호" not in [str(h) for h in raws[SHEET_MAIN][0]]:
        raise ValueError(f"'{SHEET_MAIN}' 머리글에 '비밀번호' 열이 없음 — 비울 칸을 찾을 수 없음")
    text = (folder / "기준시각.txt").read_text(encoding="utf-8").strip()
    try:
        now = datetime.strptime(text, "%Y-%m-%d %H:%M:%S")
    except ValueError as exc:
        raise ValueError(f"기준시각.txt '{text}' 가 YYYY-MM-DD HH:MM:SS 형식이 아님") from exc
    return raws, now


def _cells(grid: list) -> list[list[str]]:
    """비교용 — 빈 칸(None)을 ''로, 줄 끝의 빈 칸은 뗌(엑셀은 줄 길이를 가장 긴 줄에 맞춰 읽음)."""
    out = []
    for row in grid:
        r = ["" if c is None else str(c) for c in row]
        while r and r[-1] == "":
            r.pop()
        out.append(r)
    return out


def _reread(path: Path) -> dict:
    wb = openpyxl.load_workbook(path, read_only=True)
    try:
        return {ws.title: [list(r) for r in ws.iter_rows(values_only=True)] for ws in wb.worksheets}
    finally:
        wb.close()


def main() -> None:
    ap = argparse.ArgumentParser(description="셀독원장 로컬 백업(비밀번호 비움)")
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    with log.start("셀독원장 로컬 백업", VERSION, args.output) as run:
        raws, now = read_input(args.input)
        run.received(sum(len(raws[s]) - 1 for s in ALL_SHEETS))
        path = backup_local(raws, args.output, now, lambda m: log.ok(m))
        back = _reread(path)
        expect = {s: blank_passwords(raws[s])[0] for s in ALL_SHEETS}
        left = sum(blank_passwords(back.get(s) or [])[1] for s in ALL_SHEETS)
        shape_in = {s: len(raws[s]) for s in ALL_SHEETS}
        shape_out = {s: len(back.get(s) or []) for s in ALL_SHEETS}
        diff = [s for s in ALL_SHEETS if _cells(back.get(s) or []) != _cells(expect[s])]
        run.check("시트·시트별 줄 수 = 입력", shape_out, list(back) == list(ALL_SHEETS) and shape_out == shape_in)
        run.check("백업에 남은 비밀번호 값 칸 = 0", left, left == 0)
        run.check("비밀번호 아닌 칸 = 입력 그대로(다른 시트)", diff, not diff)
        for s in ALL_SHEETS:
            run.done(s, f"{len(raws[s]) - 1}줄", count=len(raws[s]) - 1)


if __name__ == "__main__":
    main()
