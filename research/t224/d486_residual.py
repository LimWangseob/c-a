"""조사용(T-224 · 12-28 D-486) — 준비 단계를 그대로 돌리면서 입금 나누기(status_split) 입력을 (방식, 달)마다 기록한다:
관리 정산금 m · 전체 a · 체결일 전에 끝난 줄 지급대상 pre · 체결일 뒤 줄 지급대상 합 · 줄 생성 전 · 고치기 전/뒤 잔액(m − 나눈 몫).
원 자료에 쓰지 않음(결과 = --output 폴더).

    python research/t224/d486_residual.py --input <준비 입력> --output <결과 폴더> --accounts 계정,… --json <결과 json>
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from coupang_analytics import settlement_contract_start as CS  # noqa: E402
from coupang_analytics import settlement_statement_account as SA  # noqa: E402
from coupang_analytics import settlement_statement_deduct as DED  # noqa: E402

OUT: list = []
_orig = DED.status_split


def _spy(line_info, gen, mset, settle_m, rates, S, exact=None):
    me = sys._getframe(1).f_locals.get("self")
    pre = DED.pre_pays(line_info)
    pays: Counter = Counter()
    for _st, ch, ym, pay, _rel, _p, _row in line_info:
        if ym != CS.PRE_YM:
            pays[(ch, ym)] += pay
    rows = []
    for key in sorted(set(pays) | set(pre) | {k for k, v in gen.items() if v}):
        ch, ym = key
        m, a = mset.get(key, (0.0, 0.0))
        base = pays[key] + gen.get(key, 0.0)
        old = base * SA.ratio(mset, ch, ym, S)
        new = base * DED.split_ratio(mset, ch, ym, S, pre)
        rows.append({"방식": ch, "달": ym, "관리 m": round(m), "전체 a": round(a), "체결일 전 줄 pre": round(pre[key]),
                     "체결일 뒤 줄+줄 생성 전": round(base), "고치기 전 잔액": round(m - old) if a else None, "고친 뒤 잔액": round(m - new) if a else None})
    st, ded, lm = _orig(line_info, gen, mset, settle_m, rates, S, exact)
    OUT.append({"계정": getattr(me, "aid", ""), "계약": getattr(me, "g_doc", "") or "계정", "settle_m": round(settle_m),
                "지급일 미정(= settle_m − 줄·줄 생성 전 몫)": round(settle_m - sum(x[2] for x in lm[:len(line_info) + sum(1 for v in gen.values() if v)])),
                "달별 잔액 합(고친 뒤)": sum(r["고친 뒤 잔액"] or 0 for r in rows), "달": rows})
    return st, ded, lm


def main() -> None:
    dst = Path(sys.argv[sys.argv.index("--json") + 1])
    i = sys.argv.index("--json")
    sys.argv = sys.argv[:i] + sys.argv[i + 2:]
    DED.status_split = _spy
    import newcontract_prepare
    try:
        newcontract_prepare.main()
    finally:
        dst.write_text(json.dumps(OUT, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
