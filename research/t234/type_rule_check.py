"""T-234 ② 조사 — 계약 판정표 '대상' 계약(사람 확정)의 문서종류·대분류 분포(규칙이 '제외'로 뒤집지 않는지 · 읽기만).
사용: python research/t234/type_rule_check.py <계약 DB.xlsx> <계약상품군 판정.json>"""
import json
import sys
from collections import Counter
from pathlib import Path

import openpyxl

db, judge_p = sys.argv[1:3]
wb = openpyxl.load_workbook(db, read_only=True, data_only=True)
it = wb["계약 통합"].iter_rows(values_only=True)
h = {c: k for k, c in enumerate(next(it)) if c}
rows = {str(r[h["문서ID(누르면 원문 PDF)"]]): r for r in it}
j = json.loads(Path(judge_p).read_text(encoding="utf-8"))["계약"]
cnt = Counter()
for doc, v in j.items():
    r = rows.get(doc)
    if r is None:
        cnt[(v.get("판정"), "DB 없음")] += 1
        continue
    cnt[(v.get("판정"), r[h["문서종류"]], r[h["계약유형(대)"]], r[h["관리대상"]] or "")] += 1
for k, n in sorted(cnt.items(), key=str):
    print(n, k)
mg = Counter((r[h["문서종류"]], r[h["계약유형(대)"]]) for r in rows.values() if r[h["관리대상"]] == "관리대상")
print("관리대상 분포", mg)
