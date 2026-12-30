"""통합판매현황 다시 그리기 — 입력 폴더(output 사본)로 첫 시트 '통합판매현황'을 새로 그린 통계 엑셀을 결과 폴더에 만든다.

앱 야간 실행과 같은 함수(`workbook_sales.refresh_sales_sheet` · designs/SALES_SUMMARY.md). 원본 입력은 고치지 않는다.
입력 폴더 = 쿠팡데이타분석_통계.xlsx · 판매분석_일별/ · 판매분석_기간/ (있으면 상품정보_일별/ · _상품ID_전체.json) ·
기준.json {"오늘": "YYYY-MM-DD", "갱신": "YYYY-MM-DD HH:MM"}(기준 전일 = 오늘 − 1 · 머리말 갱신 시각).
앱이 시트를 그리지 않으면(판매 기록 못 읽음) 이유를 알리고 멈춘다(결과 파일 안 만듦).
검산 = 상세 전체 합계 = 계정 소계 합(날마다) · 관리대장 밖 등록상품ID 수 = 상품 등록 수 − 관리 상품을 등록상품ID로 센 수 ·
앱의 상품 수 검산(밖 + 섞인 몫 매출 = 직접 관리 − 관리대장 · D-489)이 '검산 실패'를 적지 않음. 하나라도 틀리면 결과 파일 안 만듦.

    python tools/sales_sheet.py --input <입력 폴더> --output <결과 폴더>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from coupang_analytics.core import log  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402
from coupang_analytics.workbook_sales import SALES_SHEET, refresh_sales_sheet  # noqa: E402

VERSION = "D-489"
STATS = "쿠팡데이타분석_통계.xlsx"
NUM = re.compile(r"^([\d,]+)개")
A_IDS = re.compile(r"등록상품ID로 세면 ([\d,]+)개")


def _count(pat: re.Pattern, text: str) -> int | None:
    m = pat.search(text)
    return int(m.group(1).replace(",", "")) if m else None


def _basis(folder: Path) -> tuple[date, datetime]:
    p = folder / "기준.json"
    if not p.is_file():
        raise ValueError(f"기준.json 없음 — {p}")
    b = json.loads(p.read_text(encoding="utf-8"))
    return date.fromisoformat(b["오늘"]), datetime.strptime(b["갱신"], "%Y-%m-%d %H:%M")


def _num(v):
    return v if isinstance(v, int) else None


def _checks(rows: list) -> tuple[list, list]:
    """그린 시트 → ([(무엇, 본 값, 맞음)], [(계정, 최근 날 소계 금액)])."""
    head = next(i for i, r in enumerate(rows) if r[0] == "계정" and r[1] == "상품")
    days = [i for i, h in enumerate(rows[head]) if i >= 3 and h]
    total = rows[next(i for i in range(head, len(rows)) if rows[i][0] == "전체 합계") + 1]
    subs = [(rows[i][0], rows[i + 1]) for i in range(head, len(rows)) if str(rows[i][1] or "").startswith("소계")]
    bad = [rows[head][d] for d in days if (_num(total[d]) or 0) != sum(_num(s[d]) or 0 for _a, s in subs)]
    line = {r[0]: str(r[1]) for r in rows[:head] if r[0] in ("관리 상품 수", "상품 등록 수", "그중 관리대장 밖", "관리 상품과 섞인 몫")}
    a_ids = _count(A_IDS, line.get("관리 상품 수", ""))
    b_ids, out = (_count(NUM, line.get(k, "")) for k in ("상품 등록 수", "그중 관리대장 밖"))
    same = a_ids is not None and b_ids is not None and out == b_ids - a_ids
    checks = [("상세 전체 합계 금액 = 계정 소계 금액 합(날마다 · 미수집 계정 빼고)", f"{len(days)}일 · 계정 {len(subs)} · 다른 날 {bad}", not bad),
              ("관리대장 밖 등록상품ID 수 = 상품 등록 수 − 관리 상품을 등록상품ID로 센 수", f"{out} = {b_ids} − {a_ids}", same),
              ("앱 상품 수 검산(밖 + 섞인 몫 매출 = 직접 관리 − 관리대장) 통과", line.get("관리 상품과 섞인 몫", "줄 없음"),
               "관리 상품과 섞인 몫" in line and not line["관리 상품과 섞인 몫"].startswith("검산 실패"))]
    return checks, [(a, s[days[0]]) for a, s in subs]


def main() -> None:
    ap = argparse.ArgumentParser(description="통합판매현황 다시 그리기")
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    with log.start("통합판매현황 다시 그리기", VERSION, args.output) as run:
        today, now = _basis(args.input)
        owb = OutputWorkbook.load(args.input / STATS)
        before = owb.wb[SALES_SHEET] if SALES_SHEET in owb.wb.sheetnames else None
        msg = refresh_sales_sheet(owb, args.input, log.ok, today=today, now=now)
        if SALES_SHEET not in owb.wb.sheetnames or owb.wb[SALES_SHEET] is before:
            raise ValueError(f"시트를 그리지 않음 — {msg}")
        rows = [list(r) + [None] * 3 for r in owb.wb[SALES_SHEET].iter_rows(values_only=True)]
        checks, accounts = _checks(rows)
        run.received(len(accounts))
        for a, won in accounts:
            run.done(a, {"최근 날 소계 금액": won})
        for what, seen, ok in checks:
            run.check(what, seen, ok)
        if all(ok for _w, _s, ok in checks):
            owb.save(args.output / f"통합판매현황_{today:%Y%m%d}.xlsx")


if __name__ == "__main__":
    main()
