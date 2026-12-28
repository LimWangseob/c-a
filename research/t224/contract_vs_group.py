"""조사용(T-224 · 12-28) — 같은 계약을 준비 단계 방식(GroupAccount · 계정 기준일)과 앱 배치 방식(ContractAccount · 그 계약 체결일 D-473)으로
돌려 정산서 숫자와 '계약일 전에 끝난 주' 관리 몫을 비교한다. 원 자료에 쓰지 않음(임시 = --output).

    python research/t224/contract_vs_group.py --input <준비 입력> --output <임시 폴더> --account <계정ID> --doc <문서 8자>
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import openpyxl  # noqa: E402

import newcontract_prepare as P  # noqa: E402
from coupang_analytics import settlement_seldoc_groups as G  # noqa: E402
from coupang_analytics import settlement_statement_account as AC  # noqa: E402
from coupang_analytics import settlement_statement_source as SRC  # noqa: E402
from coupang_analytics.newcontract_input import BOOK, COLS, _contract_row, _table  # noqa: E402
from coupang_analytics.settlement_statement_book import book  # noqa: E402
from coupang_analytics.settlement_statement_deduct import Account  # noqa: E402



def pre_items(g, cutd: str) -> dict:
    items = collections.Counter()
    for x in g.line_info:
        if str(x[6][4])[:10] < cutd:
            items["정산금 " + x[0]] += x[3] * AC.ratio(g.mset, x[1], x[2], g.S)
            for q, y in x[5].items():
                sc, rt = g.rates.get(q, ("", 0.0))
                items[q + " " + x[0]] -= g.exact.get((id(x[6]), q), y * (rt if str(x[6][3])[:7] >= sc else 0.0))
    return {q: round(y) for q, y in items.items() if round(y)}


def cells(p: Path) -> dict:
    """정산서 값 = 행 이름으로 읽음(칸 주소 고정 금지 — 공제 줄 수에 따라 행이 밀림)."""
    from compare_g import read
    return read(p)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--account", required=True)
    ap.add_argument("--doc", required=True)
    a = ap.parse_args()
    cfg = json.loads((a.input / "준비설정.json").read_text(encoding="utf-8"))
    wb = openpyxl.load_workbook(a.input / BOOK, read_only=True, data_only=True)
    rows = [_contract_row(r, f"{BOOK} {r['_줄']}줄") for r in _table(wb, "계약", COLS, BOOK)]
    wb.close()
    mine = [x for x in rows if x["계정"] == a.account and x["정산서 파일"].startswith(("계정_", "계약_"))]
    a.output.mkdir(parents=True, exist_ok=True)
    ctx = P._context(cfg, Path(cfg["앱 output"]), {a.account}, a.output)
    P.table_start(ctx, mine)
    acct = {SRC.aid_of(x): x for x in ctx.accts}[a.account]
    base = G._base(ctx, acct)
    inv = ctx.inv.get(a.account) or {}
    vp = G.vid_pids(base.opt2pid, inv, ctx.periods.get(a.account) or {})
    managed = G.managed_pids(base.result["mpids"], vp, lambda v: Account.is_mv(base, v), base.vids)
    judge = json.loads((a.input / "배정표.json").read_text(encoding="utf-8"))["상품"].get(a.account, {})
    pids = {p for p in managed if str((judge.get(p) or {}).get("문서ID", ""))[:8] == a.doc and judge[p].get("판정") != G.EXCLUDE}
    full = next(d for d in base.cs.docs if str(d).startswith(a.doc))
    cutd = next(x["계약일"] for x in mine if x["문서"] == a.doc)
    out = {"계정 기준일(base.cs.day)": base.cs.day, "계약표 계약일": cutd, "DB·계약표 체결일(cs.docs)": base.cs.docs.get(full), "상품 수": len(pids)}
    for name, g in (("준비 단계 GroupAccount", G.GroupAccount(ctx, acct, pids, base, inv, None)),
                    ("앱 배치 ContractAccount", G.ContractAccount(ctx, acct, pids, base, inv, None, full))):
        r = g.run()
        f = a.output / f"{name.split()[-1]}.xlsx"
        book(ctx, r, f)
        out[name] = {"기준일(g.cs.day)": g.cs.day, "pay_m": round(r["pay_m"]), "계약일 전 끝난 주 관리 몫": pre_items(g, cutd), "칸": cells(f)}
    (a.output / "비교.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
