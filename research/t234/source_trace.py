"""⑥ 전후 차이 출처 — ljung0622 2026-10 에서 규칙 '관리' 상품(16401394459) 하나를 더하면 바뀌는 자료 칸과 그 상품의 정산 파일·비용 줄(읽기만).

    python research/t234/source_trace.py
"""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import settlement_sample as SS  # noqa: E402

kit = SS.real_kit(ROOT / "src")
from coupang_analytics import judge_core as JC  # noqa: E402
from coupang_analytics import judge_source as JS  # noqa: E402
from coupang_analytics import settlement_statement_scope as SCOPE  # noqa: E402

AID, PID, MON = "ljung0622", "16401394459", "2026-10"
pk = ROOT / "output/_표본캐시/d488_robincohs/ctx_6.pkl"
b = pickle.load(open(pk, "rb"))
a = pickle.load(open(pk, "rb"))
import tempfile  # noqa: E402
tmp = Path(tempfile.mkdtemp())
conf = SCOPE.load_sources(a.args.inputs / SCOPE.SOURCE)
st = JS.store_for(tmp, conf)
st.put(JS.key(AID, PID), JC.Verdict(JC.RULE, SCOPE.HIST, "H193"))
st.save()
a.sources = JS.merged(conf, JS.store_for(tmp, conf))
a.ranked = {k: SCOPE.ranked(a.settle_only.get(k) or {}, a.sources.get(k) or {}) for k in set(a.settle_only) | set(a.sources)}
a.src_vids = {k: SCOPE.source_vids(rk, a.inv.get(k) or {}, SCOPE.sales_groups(a.periods.get(k) or {})) for k, rk in a.ranked.items()}
print("src_vids 늘어난 VID", sorted(set(a.src_vids.get(AID) or ()) - set(b.src_vids.get(AID) or ())))
print("비용 짝(cost_opts) 이 상품 VID", {v: x for v, x in (b.cost_opts.get(AID) or {}).items() if x[0] == PID})
for f in b.files.get(AID, []):
    for r in f.rows:
        if str(getattr(r, "product_id", "")) == PID:
            print("정산 파일 줄", f.channel, getattr(f, "path", ""), {k: v for k, v in vars(r).items() if v not in (None, "", 0)})
x, y = kit.compute(b, [AID], "new")["new"][f"{AID} {MON}"], kit.compute(a, [AID], "new")["new"][f"{AID} {MON}"]


def walk(p, u, v, out):
    if isinstance(u, dict) and isinstance(v, dict):
        for k in set(u) | set(v):
            walk(f"{p}.{k}", u.get(k), v.get(k), out)
    elif isinstance(u, list) and isinstance(v, list) and len(u) == len(v):
        for i, (s, t) in enumerate(zip(u, v)):
            walk(f"{p}[{i}]", s, t, out)
    elif u != v:
        out.append((p, u, v))


d: list = []
walk("", x, y, d)
for p, u, v in d[:60]:
    print("다름", p, "|", json.dumps(u, ensure_ascii=False, default=str)[:300], "→", json.dumps(v, ensure_ascii=False, default=str)[:300])
print("다른 칸 수", len(d))
