"""⑥ 출처 규칙 '관리' 건 전후 — 저장 자료(ctx pkl)를 그대로 두고(전) 보관소에 규칙 판정을 넣은 것처럼 출처 순위를 다시 계산(후) →
옛 형식 요약 줄·새 형식 달마다 정산 금액 비교(읽기만 · 실제 입력 폴더 안 씀 · 보관소 = 임시 폴더 · AI 없음).

    python research/t234/source_ab.py <저장 이름> <ctx pkl> <결과.txt> [--with-old]
--with-old = 옛 대장 근거(T33 판정 요청 묶음)도 씀 · 없으면 원장 상품이력만(지금 배치 = 옛대장_상품.json 입력 없음).
후 = `settlement_statement_context._managed` 240~242줄과 같은 식으로 c.sources·c.ranked·c.src_vids 만 다시 계산(load 의 나머지는 출처를 안 씀).
"""
from __future__ import annotations

import json
import pickle
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import settlement_sample as SS  # noqa: E402

kit = SS.real_kit(ROOT / "src")
from coupang_analytics import judge_core as JC  # noqa: E402
from coupang_analytics import judge_source as JS  # noqa: E402
from coupang_analytics import settlement_scope_judge as SJ  # noqa: E402
from coupang_analytics import settlement_statement_context as CTX  # noqa: E402
from coupang_analytics import settlement_statement_scope as SCOPE  # noqa: E402
from coupang_analytics import settlement_consignor_month as CM  # noqa: E402

name, pkl, dst = sys.argv[1], sys.argv[2], Path(sys.argv[3])
with_old = "--with-old" in sys.argv
PK = ROOT / "output/_분석_261113_T33_전계정판정/판정요청"
hist = SJ.history_rows(json.loads((ROOT / "output/_분석_261112_T25_이관대조/원장_상품이력_스냅샷.json").read_text(encoding="utf-8")))
lines: list = []


def say(s: str) -> None:
    print(s)
    lines.append(s)


def ctx_load():
    with open(ROOT / "output/_표본캐시" / name / pkl, "rb") as f:
        return pickle.load(f)


before = ctx_load()
after = ctx_load()
tmp = Path(tempfile.mkdtemp())
confirmed = SCOPE.load_sources(after.args.inputs / SCOPE.SOURCE)
store = JS.store_for(tmp, confirmed)
hits: dict = {}
for aid in sorted(after.current):
    p = PK / f"요청_{aid}.json"
    old = json.loads(p.read_text(encoding="utf-8"))["근거자료"]["① 옛대장"] if with_old and p.is_file() else []
    ev = JS.evidence(old, hist.get(aid, []))
    for pid, ns in sorted(CTX.source_targets(after, aid).items()):
        r = JS.rule(ns, ev)
        if r:
            store.put(JS.key(aid, pid), JC.Verdict(JC.RULE, r[0], r[1]))
            hits.setdefault(aid, []).append((pid, r[0], r[1], sorted(ns)[:2]))
store.save()
after.source_store = JS.store_for(tmp, confirmed)
after.sources = JS.merged(confirmed, after.source_store)
after.ranked = {aid: SCOPE.ranked(after.settle_only.get(aid) or {}, after.sources.get(aid) or {})
                for aid in set(after.settle_only) | set(after.sources)}
after.src_vids = {aid: SCOPE.source_vids(rk, after.inv.get(aid) or {}, SCOPE.sales_groups(after.periods.get(aid) or {}))
                  for aid, rk in after.ranked.items()}
say(f"저장 자료 {name}/{pkl} · 옛 대장 근거 {'씀' if with_old else '안 씀(지금 배치와 같음)'} · 규칙 '관리' {sum(map(len, hits.values()))}건")
for aid, hs in hits.items():
    for pid, src, why, ns in hs:
        say(f"  {aid} {pid} {ns} = {src} — {why}")
accts = sorted(hits)
diff_n, diff_amt = 0, 0
for kind in ("old", "new"):
    a, b = kit.compute(before, accts, kind), kit.compute(after, accts, kind)
    if a["오류"] or b["오류"]:
        say(f"  {kind} 오류 전 {a['오류']} · 후 {b['오류']}")
    for k in sorted(set(a[kind]) | set(b[kind])):
        x, y = a[kind].get(k), b[kind].get(k)
        if kind == "old":
            sx, sy = (x or {}).get("요약", {}), (y or {}).get("요약", {})
            ch = {h: (sx.get(h), sy.get(h)) for h in set(sx) | set(sy) if sx.get(h) != sy.get(h)}
            say(f"  옛 형식 {k}: 요약 줄 바뀐 칸 {len(ch)} {ch}")
        else:
            dx, dy = x or {}, y or {}             # build_month = 정산서 자료 dict 그대로
            sa, sb = dx.get("settle_amount"), dy.get("settle_amount")
            pa, pb = dx.get("pending_total"), dy.get("pending_total")
            fa, fb = len(CM.failed_checks(dx)) if dx else 0, len(CM.failed_checks(dy)) if dy else 0
            same = (sa, pa, fa) == (sb, pb, fb)
            diff_n += not same
            diff_amt += (sb or 0) - (sa or 0)
            say(f"  새 형식 {k}: 정산 {sa}→{sb} · 확정 전 {pa}→{pb} · 검산 실패 {fa}→{fb} · {'같음' if same else '❌ 다름'}")
say(f"새 형식 금액 다른 장 {diff_n} · 정산 금액 차 합 {diff_amt:+,}")
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text("\n".join(lines), encoding="utf-8")
