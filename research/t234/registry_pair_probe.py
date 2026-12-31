"""D-497 짝 실측(조사용 · 읽기만) — 관리대장 계약 블록 ↔ 계약 DB(규칙만 · AI 끔) · 보관소 = 결과 폴더 아래(실제 판정_자동 안 씀).

사용: python research/t234/registry_pair_probe.py <관리대장 사본 json> <셀독 입력 폴더> <대응표 csv> <결과 폴더>
결과 = <결과>/D497_짝.csv·.md(블록마다 짝·단계·확정 판정표와 같은지 · 새 '대상' 문서 · 확인 필요 사유)
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from coupang_analytics import judge_core as JC                    # noqa: E402
from coupang_analytics import judge_seldoc_contracts as JSC       # noqa: E402
from coupang_analytics import settlement_seldoc_source as SS      # noqa: E402


def main() -> None:
    snap_p, seldoc, map_p, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
    out.mkdir(parents=True, exist_ok=True)
    JC.use_dir(out / "판정_자동")
    reg = json.loads(snap_p.read_text(encoding="utf-8"))["contracts"]
    fixed = json.loads((seldoc / SS.JUDGE).read_text(encoding="utf-8"))["계약"]
    contracts = SS.load_contracts(sorted(seldoc.glob(SS.DB_GLOB))[0])
    people = SS.load_people(seldoc, map_p)
    types = SS.load_types(seldoc)
    logs: list = []
    got = JSC.pair_all(seldoc, reg, people, contracts, fixed, types, None, logs.append)
    rows = []
    for aid, p in got.items():
        for doc, b in p.paired.items():
            f = fixed.get(doc)
            same = ("확정 없음(새 대상)" if f is None else "확정 같음" if (f.get("계정ID"), f.get("판정")) == (aid, "대상")
                    else f"확정 다름({f.get('계정ID')} {f.get('판정')})")
            items = JSC.registry_items(b)
            rows.append({"계정": aid, "행": b["행"], "계약일": b["계약일"], "계약금": b["계약금"], "짝": doc, "단계": p.stage[doc],
                         "확정 판정표": same, "관리대장 품목 씀": "예" if items else "아니오(값 없음 → 계약서 품목)",
                         "DB 계약금액": contracts[doc].amount, "DB 체결일": contracts[doc].signed, "사유": ""})
        for b, why in p.unsure:
            rows.append({"계정": aid, "행": b["행"], "계약일": b["계약일"], "계약금": b["계약금"], "짝": "", "단계": "확인 필요",
                         "확정 판정표": "", "관리대장 품목 씀": "", "DB 계약금액": "", "DB 체결일": "", "사유": why})
    rows.sort(key=lambda r: (r["계정"], r["행"]))
    with open(out / "D497_짝.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    cnt = Counter(r["단계"] for r in rows)
    cnt2 = Counter(r["확정 판정표"] for r in rows if r["짝"])
    md = [f"# D-497 관리대장 계약 블록 ↔ 계약 DB 짝(규칙만 · AI 끔) — {snap_p.name}", "",
          f"- 블록 {len(rows)} · {dict(cnt)} · 짝의 확정 판정표 대조 {dict(cnt2)}",
          f"- DB {len(contracts)}계약 · 확정 판정표 '계약' {len(fixed)} · 대응표 {len(people)}계정", "",
          "| 계정 | 행 | 계약일 | 계약금 | 짝 | 단계 | 확정 판정표 | 관리대장 품목 | 사유 |", "|---|---|---|---|---|---|---|---|---|"]
    md += [f"| {r['계정']} | {r['행']} | {str(r['계약일']).replace(chr(10), ' ')} | {str(r['계약금']).replace(chr(10), ' ')} | "
           f"{r['짝'][:8]} | {r['단계']} | {r['확정 판정표']} | {r['관리대장 품목 씀']} | {r['사유']} |" for r in rows]
    md += ["", "로그:"] + [f"- {x.strip()}" for x in logs]
    (out / "D497_짝.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(dict(cnt), dict(cnt2))


if __name__ == "__main__":
    main()
