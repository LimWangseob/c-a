"""T-231 두 사업자_대응표 대조 — 인자: 옛 csv 새 csv. 계정ID 기준 사업자·대표자 다름·한쪽에만 있음."""
import csv, sys
def load(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return {r["계정ID"].strip(): r for r in csv.DictReader(f) if r.get("계정ID")}
old, new = load(sys.argv[1]), load(sys.argv[2])
print("옛", len(old), "새", len(new))
for a in sorted(set(old) | set(new)):
    o, n = old.get(a), new.get(a)
    if o is None:
        print("새에만", a, n["사업자"], n["대표자"], n["출처"])
    elif n is None:
        print("옛에만", a, o["사업자"], o["대표자"])
    elif (o["사업자"].strip(), o["대표자"].strip()) != (n["사업자"].strip(), n["대표자"].strip()):
        print("다름", a, (o["사업자"], o["대표자"]), "→", (n["사업자"], n["대표자"]))
