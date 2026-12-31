"""⑥ 출처 판정 — 저장 자료 하나(ctx pkl)의 대장 계정 전부에서 묻는 상품 수·규칙 결과(읽기만 · AI 없음 · 보관소 안 씀).

    python research/t234/source_probe_all.py <저장 이름> <ctx pkl 이름>
근거 = 옛 대장 줄(T33 판정 요청 묶음 '① 옛대장') + 원장 상품이력 스냅샷(11-12 · output/_분석_261112_T25_이관대조).
"""
from __future__ import annotations

import json
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
from coupang_analytics import judge_source as JS  # noqa: E402
from coupang_analytics import settlement_scope_judge as SJ  # noqa: E402
from coupang_analytics import settlement_statement_context as CTX  # noqa: E402

PK = ROOT / "output/_분석_261113_T33_전계정판정/판정요청"
hist = SJ.history_rows(json.loads((ROOT / "output/_분석_261112_T25_이관대조/원장_상품이력_스냅샷.json").read_text(encoding="utf-8")))
name, pkl = sys.argv[1], sys.argv[2]
with open(ROOT / "output/_표본캐시" / name / pkl, "rb") as f:
    ctx = pickle.load(f)
tot = {"계정": 0, "근거 있음": 0, "묻는 상품": 0, "묻는 상품(근거 있음 계정)": 0, "규칙 관리": 0}
print("files 계정", len(ctx.files), "· 대장 계정", len(ctx.current))
for aid in sorted(ctx.current):
    p = PK / f"요청_{aid}.json"
    old = json.loads(p.read_text(encoding="utf-8"))["근거자료"]["① 옛대장"] if p.is_file() else []
    ev = JS.evidence(old, hist.get(aid, []))
    tg = CTX.source_targets(ctx, aid)
    hits = {pid: JS.rule(ns, ev) for pid, ns in tg.items()}
    nh = sum(1 for h in hits.values() if h)
    tot["계정"] += 1
    tot["근거 있음"] += bool(ev)
    tot["묻는 상품"] += len(tg)
    tot["묻는 상품(근거 있음 계정)"] += len(tg) if ev else 0
    tot["규칙 관리"] += nh
    if tg:
        print(f"{aid}: 근거 줄 {len(ev)}(옛 대장 {len(old)}) · 묻는 상품 {len(tg)} · 규칙 관리 {nh}")
        for pid, h in sorted(hits.items()):
            if h:
                print("   규칙", pid, sorted(tg[pid])[:2], "→", h)
print("합계", tot)
