"""⑦ 셀독 상품군 규칙 판정 전후 — 저장 자료(ctx pkl) 두 벌 · 셀독 입력 사본(임시 폴더 · 실제 입력 폴더 안 씀) · AI 없음(규칙만).

    python research/t234/products_ab.py <저장 이름> <ctx pkl> <결과.txt>
전 = 사본 입력 그대로 계약일 다시 읽음 · 후 = 사본에 규칙 판정 보관소를 넣고 계약일 다시 읽음(`judge_seldoc_products` 가 판정 뒤 하는 것과 같음).
대상 = 대상 계약 2건 이상 계정 · 판정 없는 관리 상품 수(= 첫 배치 AI 에 물을 양) · 규칙 판정 · 계약 장·계정 1장·새 형식 달 금액 비교.
"""
from __future__ import annotations

import pickle
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import settlement_sample as SSAMPLE  # noqa: E402

kit = SSAMPLE.real_kit(ROOT / "src")
from coupang_analytics import judge_core as JC  # noqa: E402
from coupang_analytics import judge_rules as JR  # noqa: E402
from coupang_analytics import judge_seldoc_products as JSP  # noqa: E402
from coupang_analytics import settlement_consignor_month as CM  # noqa: E402
from coupang_analytics import settlement_contract_start as CS  # noqa: E402
from coupang_analytics import settlement_seldoc_source as SS  # noqa: E402
from coupang_analytics import settlement_statement_context as CTX  # noqa: E402
from coupang_analytics import settlement_statement_contracts as SC  # noqa: E402
from coupang_analytics import settlement_statement_scope as SCOPE  # noqa: E402
from coupang_analytics import settlement_statement_source as SRC  # noqa: E402

name, pkl, dst = sys.argv[1], sys.argv[2], Path(sys.argv[3])
lines: list = []


def say(s: str) -> None:
    print(s, flush=True)
    lines.append(s)


def ctx_load():
    with open(ROOT / "output/_표본캐시" / name / pkl, "rb") as f:
        return pickle.load(f)


def copy_inputs(src: Path) -> Path:
    tmp = Path(tempfile.mkdtemp()) / "입력_셀독"
    tmp.mkdir()
    for p in src.iterdir():
        if p.is_file():
            shutil.copy2(p, tmp / p.name)
    return tmp


def reload_start(c, seldoc: Path) -> None:
    c.cstart, c.cstart_notes = CS.load(seldoc, c.args.inputs, CTX.people(c.args))


before, after = ctx_load(), ctx_load()
real = after.args.seldoc_inputs or after.args.inputs.parent / CTX.SELDOC_DIR
seldoc = copy_inputs(real)
reload_start(before, seldoc)
reload_start(after, seldoc)
raw = SS.load_judge(seldoc)
contracts = SS.load_contracts(next(seldoc.glob(SS.DB_GLOB)))
store = SS.product_store(seldoc, raw.get("상품") or {})
accts = {SRC.aid_of(x): x for x in after.accts}
total, hits = 0, {}
for aid in sorted(after.cstart):
    docs = SC.docs_of(after, aid)
    if len(docs) < 2 or aid not in accts:
        continue
    pids = JSP.pending(after, accts[aid], docs)
    inv, groups = (after.inv or {}).get(aid) or {}, SCOPE.sales_groups(after.periods.get(aid) or {})
    pool = JR.seldoc_pool(aid, raw["계약"], contracts, [])
    total += len(pids)
    nameless = 0
    for pid in pids:
        names = JSP.product_names(inv, groups, pid)
        nameless += not names
        v = JR.product_contract(names, pool, docs)
        if v is not None:
            store.put(SS.product_key(aid, pid), v)
            hits.setdefault(aid, []).append((pid, v.value, v.why, names[:1]))
    say(f"{aid} 계약 {len(docs)}건 · 판정 없는 관리 상품 {len(pids)}개(이름 없음 {nameless}) · 규칙 배정 {len(hits.get(aid, []))}")
store.save()
say(f"합계 판정 없는 관리 상품 {total}개 · 규칙 배정 {sum(map(len, hits.values()))}건 · AI 물을 상품 {total - sum(map(len, hits.values()))}개")
for aid, hs in hits.items():
    for pid, doc, why, ns in hs:
        say(f"  [규칙] {aid} {pid} {ns} → {doc[:8]} — {why}")
reload_start(after, seldoc)
n_diff, amt = 0, 0
for aid in sorted(hits):
    for tag, a, b in (("계약 장", SC.sheets(before, accts[aid], lambda s: None), SC.sheets(after, accts[aid], lambda s: None)),):
        pa = {d: round(x["pay_m"]) for d, x in a.sheets} | {"미배정": round(a.inner["pay_m"]) if a.inner else 0}
        pb = {d: round(x["pay_m"]) for d, x in b.sheets} | {"미배정": round(b.inner["pay_m"]) if b.inner else 0}
        for k in sorted(set(pa) | set(pb)):
            same = pa.get(k) == pb.get(k)
            n_diff += not same
            amt += (pb.get(k) or 0) - (pa.get(k) or 0)
            say(f"  {aid} {tag} {k[:8]}: G {pa.get(k)}→{pb.get(k)} {'같음' if same else '❌ 다름'}")
        say(f"  {aid} 막는 상품 {len(a.blocks)}→{len(b.blocks)} · 확인 필요 줄 {len(a.issues)}→{len(b.issues)}")
    for kind in ("old", "new"):
        x, y = kit.compute(before, [aid], kind), kit.compute(after, [aid], kind)
        for k in sorted(set(x[kind]) | set(y[kind])):
            if kind == "old":
                sx, sy = x[kind][k]["요약"], y[kind][k]["요약"]
                ch = {h: (sx.get(h), sy.get(h)) for h in set(sx) | set(sy) if sx.get(h) != sy.get(h)}
                say(f"  옛 형식 {k}: 요약 바뀐 칸 {len(ch)} {ch}")
            else:
                dx, dy = x[kind].get(k) or {}, y[kind].get(k) or {}
                same = (dx.get("settle_amount"), len(CM.failed_checks(dx)) if dx else 0) == (dy.get("settle_amount"), len(CM.failed_checks(dy)) if dy else 0)
                say(f"  새 형식 {k}: 정산 {dx.get('settle_amount')}→{dy.get('settle_amount')} {'같음' if same else '❌ 다름'}")
        if x["오류"] or y["오류"]:
            say(f"  {kind} 오류 전 {x['오류']} · 후 {y['오류']}")
say(f"계약 장 금액 다른 장 {n_diff} · G 차 합 {amt:+,} · 판정 단계 표시 = {JC.RULE}")
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text("\n".join(lines), encoding="utf-8")
