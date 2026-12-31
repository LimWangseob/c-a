"""F-03 실측 — 셀독 대상 계약 중 계약종료일이 기준일보다 앞선 계약(D-492 ③ 종료) 세기.  python ended_contracts.py YYYY-MM-DD <입력_셀독>"""
import sys; sys.path.insert(0, "src")
from pathlib import Path
from coupang_analytics import settlement_seldoc_source as SS
inp = Path(sys.argv[2])
db = sorted(inp.glob(SS.DB_GLOB))[0]
judge, people, contracts = SS.load_judge(inp), SS.load_people(inp), SS.load_contracts(db)
judge["유형"] = SS.load_types(inp)
aids = SS.auto_accounts(people, contracts, judge)
jobs, skips = SS.plan_isolated(people, contracts, judge, aids)
basis = sys.argv[1]
from collections import defaultdict
by = defaultdict(list)
for j in jobs: by[j.aid].append(j.contract)
print("jobs", len(jobs), "accounts", len(by))
for aid, cs in by.items():
    ended = [c for c in cs if c.end and c.end < basis]
    if ended:
        print(aid, len(cs), "ended", [(c.doc_id[:8], c.signed, c.end) for c in ended], "live", [(c.doc_id[:8], c.signed, c.end) for c in cs if c not in ended])
print("no end:", sum(1 for cs in by.values() for c in cs if not c.end))
print("multi:", [(a, len(cs)) for a, cs in by.items() if len(cs) > 1])
