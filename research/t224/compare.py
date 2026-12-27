"""T-224 ③ 대조(조사용) — 두 엑셀의 모든 시트·칸(수식 글자·값)을 비교해 다른 칸을 적는다.

    python research/t224/compare.py <별건 결과.xlsx> <앱 결과.xlsx> <차이.json>
"""
import json
import sys
from pathlib import Path

import openpyxl

old, new, out = (Path(a) for a in sys.argv[1:4])
a = openpyxl.load_workbook(old)
b = openpyxl.load_workbook(new)
va = openpyxl.load_workbook(old, data_only=True)
diff = {"시트_별건만": [s for s in a.sheetnames if s not in b.sheetnames], "시트_앱만": [s for s in b.sheetnames if s not in a.sheetnames],
        "시트순서_같음": a.sheetnames == b.sheetnames, "칸": []}
for s in a.sheetnames:
    if s not in b.sheetnames:
        continue
    x, y, vx = a[s], b[s], va[s]
    for r in range(1, max(x.max_row, y.max_row) + 1):
        for c in range(1, max(x.max_column, y.max_column) + 1):
            p, q = x.cell(r, c).value, y.cell(r, c).value
            if p != q and not (p in (None, "") and q in (None, "")):
                diff["칸"].append([s, x.cell(r, c).coordinate, repr(p)[:200], repr(q)[:200], repr(vx.cell(r, c).value)[:60]])
diff["칸 수"] = len(diff["칸"])
out.write_text(json.dumps(diff, ensure_ascii=False, indent=1), encoding="utf-8")
print("다른 칸", len(diff["칸"]), "시트 별건만", diff["시트_별건만"], "앱만", diff["시트_앱만"], "순서 같음", diff["시트순서_같음"])
