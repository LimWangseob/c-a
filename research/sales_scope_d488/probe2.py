"""D-489 조사 — 새 상품 세는 기준(sales_dashboard.product_counts)을 실자료로 계산(읽기만). 옛 범위(D-488 전)·새 범위 둘 다.

사용: python probe2.py <output 폴더> <시작 YYYY-MM-DD> <끝 YYYY-MM-DD> [ids 출처: all|periods]
"""
from __future__ import annotations

import sys
from dataclasses import asdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from coupang_analytics import sales_dashboard as SD  # noqa: E402
from coupang_analytics import sales_history as SH  # noqa: E402
from coupang_analytics import sales_summary as SS  # noqa: E402
from coupang_analytics import workbook_sales as WS  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    src, s, e = Path(sys.argv[1]), date.fromisoformat(sys.argv[2]), date.fromisoformat(sys.argv[3])
    which = sys.argv[4] if len(sys.argv) > 4 else "all"
    owb = OutputWorkbook.load(src / "쿠팡데이타분석_통계.xlsx")
    daily, per = SH.load_daily(src), SH.load_periods(src)
    man, labels = WS.managed_vids(owb), WS.account_labels(owb)
    lst = SS.managed_listings((daily, per), man)
    logs: list = []
    rel = WS._related(src, man, (daily, per), logs.append)
    if logs:
        raise SystemExit(logs)
    print("관리 계정·상품·판매중지", WS.managed_counts(owb), "B 계정", len(labels))
    ids = SS.inventory_ids((daily, per) if which == "all" else (per,))
    every = {a: r for a, r in daily.items() if a in man}
    for name, m in (("옛 범위", man), ("새 범위", SS.ever_managed((daily, per), man, lst, rel))):
        mine = (SS.scope(daily, m, lst, rel), SS.scope(per, m, lst, rel))
        try:
            print(name, asdict(SD.product_counts(mine, every, ids, len(labels), s, e)))
        except SD.ScaleError as exc:
            print(name, "멈춤:", exc)


if __name__ == "__main__":
    main()
