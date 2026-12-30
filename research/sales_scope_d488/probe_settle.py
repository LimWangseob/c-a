"""D-488 조사 — 정산서 관리 판정(settlement_statement_account.is_mv: VID ∈ 대장 VID 또는 vid_names[VID] ∈ 관리 상품명)이
'이름 바뀐 날' 문제를 갖는지(읽기만). vid_names = VID 하나에 이름 하나(일별·기간 기록을 차례로 읽어 마지막 이름).

판정: ever_managed 로 넓힌 VID(한 번이라도 이름 조건 통과) 중 vid_names 이름이 관리 상품명이 아닌 VID = 정산서가 통째로
관리 밖으로 보는 VID → 그 VID 의 판매분석 금액(달별)을 영향 후보로 적음(정산 금액은 정산 파일로 따로 · 여기선 판매분석만).
사용: python probe_settle.py <output 폴더> <결과 json>
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from coupang_analytics import sales_history as SH  # noqa: E402
from coupang_analytics import sales_summary as SS  # noqa: E402
from coupang_analytics import settlement_statement_scope as SCOPE  # noqa: E402
from coupang_analytics import workbook_sales as WS  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    owb = OutputWorkbook.load(src / "쿠팡데이타분석_통계.xlsx")
    daily, per = SH.load_daily(src), SH.load_periods(src)
    man = WS.managed_vids(owb)
    lst = SS.managed_listings((daily, per), man)
    wide_all = SS.ever_managed((daily, per), man, lst, None)       # 정산서는 D-380(related) 안 씀
    res = {}
    for aid in sorted(man):
        names = SCOPE.vid_names((daily, per), aid)
        miss = sorted(v for v in wide_all[aid] - set(man[aid]) if names.get(v) not in lst.get(aid, set()))
        if not miss:
            continue
        won: Counter = Counter()
        for d, r in (daily.get(aid) or {}).items():
            for v, o in (r.get("옵션") or {}).items():
                if v in miss:
                    won[d[:7]] += int(o.get("판매금액") or 0)
        res[aid] = {"VID": {v: names.get(v) for v in miss}, "달별 판매분석 금액(일별 합)": dict(sorted(won.items()))}
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    for aid, x in res.items():
        print(aid, len(x["VID"]), x["달별 판매분석 금액(일별 합)"])


if __name__ == "__main__":
    main()
