"""④ 신규계약자 짝 규칙 후보 조사(읽기만) — 확정 `신규계약자_계약일.json` 근거의 행 → 계정 을 기대값으로.
    python research/t234/newcontract_probe.py <신규계약자현황.xlsx> <신규계약자_계약일.json> <사업자_대응표.csv>
"""
import csv, json, re, sys
from collections import defaultdict
import openpyxl

xl, conf, pm = sys.argv[1:4]
ws = openpyxl.load_workbook(xl, data_only=True)["신규계약"]
rows = {r: (str(ws.cell(r, 2).value or "").strip(), str(ws.cell(r, 3).value or "").strip()) for r in range(4, ws.max_row + 1) if ws.cell(r, 2).value}
exp = {}
for aid, x in json.loads(open(conf, encoding="utf-8").read())["계정"].items():
    m = re.search(r"'신규계약' (\d+)행", x["근거"])
    exp.setdefault(int(m.group(1)), set()).add(aid)
people = list(csv.DictReader(open(pm, encoding="utf-8-sig")))
print("행", len(rows), "확정 행", len(exp), "확정 계정", sum(len(v) for v in exp.values()), "대응표", len(people))

def norm(s):
    s = re.sub(r"\(주\)|㈜|주식회사|\(유\)|유한회사|\s", "", str(s or ""))
    return s.lower()

by_rep = defaultdict(set); by_co = defaultdict(set); by_both = defaultdict(set)
for p in people:
    by_rep[p["대표자"].strip()].add(p["계정ID"]); by_co[norm(p["사업자"])].add(p["계정ID"])
    by_both[(p["대표자"].strip(), norm(p["사업자"]))].add(p["계정ID"])
for name, f in (("대표+사업자", lambda n, c: by_both.get((n, norm(c)), set())),
                ("대표만", lambda n, c: by_rep.get(n, set())),
                ("사업자만", lambda n, c: by_co.get(norm(c), set()))):
    same = diff = und = 0; bad = []
    for r, want in exp.items():
        got = f(*rows[r])
        if not got: und += 1
        elif got == want: same += 1
        else: diff += 1; bad.append((r, rows[r], sorted(want), sorted(got)))
    print(f"{name}: 같음 {same} 다름 {diff} 못 정함 {und}"); [print("   ", b) for b in bad[:8]]
# 확정 밖 행이 규칙으로 계정에 붙는지
extra = [(r, rows[r], sorted(by_both.get((rows[r][0], norm(rows[r][1])), set()))) for r in rows if r not in exp]
print("확정 밖 행", len(extra), "그중 대표+사업자 규칙이 붙이는 행", sum(1 for e in extra if e[2]))
for e in extra:
    if e[2]: print("   ", e)
print("--- 대표만 같음인데 대표+사업자 못 정함")
for r, want in exp.items():
    n, c = rows[r]
    if not by_both.get((n, norm(c))) and by_rep.get(n):
        ps = [(p["대표자"], p["사업자"], p["계정ID"]) for p in people if p["계정ID"] in by_rep[n]]
        print("   ", r, rows[r], sorted(want), ps)
print("--- 못 정함(대표만)")
for r, want in exp.items():
    if not by_rep.get(rows[r][0]): print("   ", r, rows[r], sorted(want))
