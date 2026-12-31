"""⑥ 출처 판정 — 실제 자료 표본에서 '돈 걸린 대장 밖 상품'(묻는 상품) 수와 규칙 결과를 봄(읽기만 · AI 없음 · 보관소 안 씀).

    python research/t234/source_probe.py <저장 이름> [...]
근거 = 옛 대장 줄(T33 판정 요청 묶음 '① 옛대장') + 원장 상품이력 스냅샷(11-12 · output/_분석_261112_T25_이관대조).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import settlement_sample as SS  # noqa: E402

kit = SS.real_kit(ROOT / "src")
from coupang_analytics import judge_source as JS  # noqa: E402
from coupang_analytics import settlement_scope_judge as SJ  # noqa: E402
from coupang_analytics import settlement_statement_context as CTX  # noqa: E402

PK = ROOT / "output/_분석_261113_T33_전계정판정/판정요청"
hist = SJ.history_rows(json.loads((ROOT / "output/_분석_261112_T25_이관대조/원장_상품이력_스냅샷.json").read_text(encoding="utf-8")))
for name in sys.argv[1:]:
    store = SS.Store(SS.default_cache_root(), name)
    ctx = store.load_ctx(SS.ensure_entry(kit, store))
    for aid in sorted(store.meta()["accounts"]):
        p = PK / f"요청_{aid}.json"
        old = json.loads(p.read_text(encoding="utf-8"))["근거자료"]["① 옛대장"] if p.is_file() else []
        ev = JS.evidence(old, hist.get(aid, []))
        tg = CTX.source_targets(ctx, aid)
        hits = {pid: JS.rule(ns, ev) for pid, ns in tg.items()}
        print(f"{name} {aid}: 대장계정 {aid in ctx.current} · 근거 줄 {len(ev)} · 묻는 상품 {len(tg)} · 규칙 관리 {sum(1 for h in hits.values() if h)}")
        for pid, h in sorted(hits.items()):
            print("   ", pid, sorted(tg[pid])[:2], "→", h)
