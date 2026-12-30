"""D-488 정산서 후보 다시 찾기(읽기만) — 정산서 관리 판정 `is_mv` 의 이름 조건(VID 의 '마지막으로 읽힌 이름' ∈ 관리 상품명)이
'한 번이라도 관리 상품명' 으로 바뀌면 새로 관리가 되는 VID(블록 VID 아님 · 마지막 이름 ∉ 관리 상품명 · 다른 이름 ∈ 관리 상품명).

사용: python probe_settle2.py <managed_output 폴더> <결과 json>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from coupang_analytics import sales_history as SH  # noqa: E402
from coupang_analytics import sales_summary as SS  # noqa: E402
from coupang_analytics import settlement_statement_scope as SCOPE  # noqa: E402


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    current, ledger = SCOPE.ledger_scope(src)
    daily, periods = SH.load_daily(src), SH.load_periods(src)
    listings = SS.managed_listings((daily, periods), ledger)
    out: dict = {}
    for aid in sorted(current):
        mn = listings.get(aid) or set()
        last = SCOPE.vid_names((daily, periods), aid)
        names: dict = {}
        amount: dict = {}
        for store in (daily, periods):
            for key, rec in (store.get(aid) or {}).items():
                for v, o in (rec.get("옵션") or {}).items():
                    names.setdefault(str(v), set()).add(SS._listing(o))
                    if store is daily:
                        ym = key[:7]
                        amount.setdefault(str(v), {}).setdefault(ym, 0)
                        amount[str(v)][ym] += int(o.get("판매금액") or 0)
        for v, ns in names.items():
            if v in (ledger.get(aid) or ()) or last.get(v) in mn or not (ns & mn):
                continue
            out.setdefault(aid, {})[v] = {"마지막 이름": last.get(v), "관리 상품명과 같은 이름": sorted(ns & mn),
                                          "달별 판매분석 일별 금액": dict(sorted(amount.get(v, {}).items()))}
    dst.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"후보 계정 {len(out)} · VID {sum(len(x) for x in out.values())} → {dst}")


if __name__ == "__main__":
    main()
