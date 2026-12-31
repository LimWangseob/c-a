"""T-234 ② 조사 — 계약유형(소)마다 DB 문서종류·계약유형(대)·지급 구조 모음(읽기만).
사용: python research/t234/type_attrs.py <계약 DB.xlsx> <유형 판정.json> <결과.json>"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import openpyxl

db, judge_p, out_p = sys.argv[1:4]
wb = openpyxl.load_workbook(db, read_only=True, data_only=True)
it = wb["계약 통합"].iter_rows(values_only=True)
h = {c: k for k, c in enumerate(next(it)) if c}
acc = defaultdict(lambda: defaultdict(set))
for r in it:
    k = str(r[h["계약유형(소)"]] or "").strip()
    for col in ("문서종류", "계약유형(대)", "지급 구조", "관리대상", "정산유형"):
        acc[k][col].add(str(r[h[col]] or ""))
    acc[k]["n"].add(str(r[h["문서ID(누르면 원문 PDF)"]])[:8])
fixed = json.loads(Path(judge_p).read_text(encoding="utf-8"))["유형"]
out = {}
for t, v in fixed.items():
    a = acc.get(t.strip())
    out[t] = {"판정": v["판정"], **({c: sorted(s) for c, s in a.items() if c != "n"} if a else {"DB": "없음"}),
              "건수": len(a["n"]) if a else 0}
allk = {t: {c: sorted(s) for c, s in a.items() if c != "n"} | {"건수": len(a["n"])} for t, a in acc.items()}
Path(out_p).write_text(json.dumps({"확정 유형": out, "DB 전체 유형": allk}, ensure_ascii=False, indent=1), encoding="utf-8")
for t, v in out.items():
    print(v["판정"], "|", t, "|", v.get("문서종류"), v.get("계약유형(대)"), v.get("지급 구조"), v.get("관리대상"), v.get("건수"))
print("DB 유형 수", len(allk))
