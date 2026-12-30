"""D-488·D-489 전후 대조 — 주어진 src 폴더(앱 소스)로 통합판매현황을 메모리에서 다시 그려 ① 요약 줄·월별 누계를 적음(저장 안 함).

사용: python screen_compare.py <앱 src 폴더> <output 폴더> <오늘 YYYY-MM-DD> <결과 json>
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    app_src, out_dir, today, dst = Path(sys.argv[1]), Path(sys.argv[2]), date.fromisoformat(sys.argv[3]), Path(sys.argv[4])
    sys.path.insert(0, str(app_src))
    from coupang_analytics import workbook_sales as WS
    from coupang_analytics.workbook import OutputWorkbook
    owb = OutputWorkbook.load(out_dir / "쿠팡데이타분석_통계.xlsx")
    logs: list = []
    msg = WS.refresh_sales_sheet(owb, out_dir, log=logs.append, today=today)
    cells = [list(r) for r in owb.wb[WS.SALES_SHEET].iter_rows(values_only=True)]
    band = next(i for i, r in enumerate(cells) if str(r[0]).startswith("① 요약"))
    rows = []
    for r in cells[band + 1:]:
        if r[0] == "미수집 계정(전일)":
            break
        rows.append([r[0], r[1], r[2] if len(r) > 2 else None])
    month = [[r[0], r[1], r[2]] for r in cells if r[0] and ("월 " in str(r[0]) or str(r[0]).startswith(("전일", "지난주", "이번 달")))
             and isinstance(r[1], int)]
    tot = next(i for i, r in enumerate(cells) if r[0] == "전체 합계")
    res = {"msg": msg, "logs": logs, "요약": rows, "월별": month, "상세 전체 합계 금액(최신 31일)": cells[tot + 1][3:34]}
    dst.write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(msg)
    for r in rows:
        print(r)
    for r in month:
        print(r)


if __name__ == "__main__":
    main()
