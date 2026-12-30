"""D-488 조사 — 상품명 바뀐 날 관리 상품 매출 누락: 옛 scope vs 새(ever_managed) 계정·달별 A 금액 차이(읽기만).

사용: python probe1.py <output 폴더> <기준 전일 YYYY-MM-DD> <결과 json>
A 금액 = 계정·달마다 받은 날 전부 합(sales_dashboard._month_received · 매출 현황 세션 monthly_sales 와 같은 규칙) · 4월~기준 달.
"""
from __future__ import annotations

import calendar
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from coupang_analytics import sales_dashboard as SD  # noqa: E402
from coupang_analytics import sales_history as SH  # noqa: E402
from coupang_analytics import sales_summary as SS  # noqa: E402
from coupang_analytics import workbook_sales as WS  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402


def months(basis: date):
    y, m = SS.FIRST_DAY.year, SS.FIRST_DAY.month
    while (y, m) <= (basis.year, basis.month):
        yield f"{y}-{m:02d}", date(y, m, 1), min(date(y, m, calendar.monthrange(y, m)[1]), basis)
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    src, basis, out = Path(sys.argv[1]), date.fromisoformat(sys.argv[2]), Path(sys.argv[3])
    owb = OutputWorkbook.load(src / "쿠팡데이타분석_통계.xlsx")
    daily, per = SH.load_daily(src), SH.load_periods(src)
    man, labels = WS.managed_vids(owb), WS.account_labels(owb)
    lst = SS.managed_listings((daily, per), man)
    logs: list = []
    rel = WS._related(src, man, (daily, per), logs.append)
    if logs:
        raise SystemExit(logs)
    wide = SS.ever_managed((daily, per), man, lst, rel)
    old = (SS.scope(daily, man, lst, rel), SS.scope(per, man, lst, rel))
    new = (SS.scope(daily, wide, lst, rel), SS.scope(per, wide, lst, rel))
    rows, added = [], {a: sorted(wide[a] - set(man[a])) for a in man if wide[a] - set(man[a])}
    for aid in sorted(labels):
        for ym, s, e in months(basis):
            k = "M:" + ym
            a0, c0 = SD._month_received(old[0].get(aid) or {}, (old[1].get(aid) or {}).get(k), s, e)
            a1, c1 = SD._month_received(new[0].get(aid) or {}, (new[1].get(aid) or {}).get(k), s, e)
            if a0 != a1 or c0 != c1:
                rows.append({"계정": aid, "달": ym, "옛": a0, "새": a1, "차이": a1 - a0, "받은날": (c0, c1)})
    opt = []   # 새로 들어온 (계정, 날/기간, VID) 금액 · 그날 이름
    for which, (o_st, n_st) in (("일별", (old[0], new[0])), ("기간", (old[1], new[1]))):
        for aid, recs in n_st.items():
            for key, r in recs.items():
                was = set(((o_st.get(aid) or {}).get(key) or {}).get("옵션") or {})
                for v, o in (r.get("옵션") or {}).items():
                    if v not in was:
                        opt.append({"저장": which, "계정": aid, "키": key, "VID": v, "이름": o.get("상품"),
                                    "금액": int(o.get("판매금액") or 0), "조회기간": r.get("조회기간")})
    out.write_text(json.dumps({"넓힌VID": added, "계정달": rows, "옵션": opt}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("넓힌 VID:", {a: len(v) for a, v in added.items()})
    for r in rows:
        print(r)
    print("옵션 줄", len(opt), "금액 합", sum(o["금액"] for o in opt))


if __name__ == "__main__":
    main()
