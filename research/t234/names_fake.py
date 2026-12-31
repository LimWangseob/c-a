"""⑤ 상품이름 AI 판정 — 실제 자료 표본(robincohs 저장 자료)에서 가짜 AI(실 API 없음)로 배치 꼴 묶기·다시 만들기를 돌려
금액·검산이 AI 없음과 같은지 본다(읽기만 · 실제 입력 폴더 안 씀 = 판정표 2개를 임시 폴더로 복사).

    python research/t234/names_fake.py [저장 이름=d488_robincohs] [결과.txt]
"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import settlement_sample as SS  # noqa: E402

name = sys.argv[1] if len(sys.argv) > 1 else "d488_robincohs"
dst = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "research" / "t234" / "names_ab" / "가짜AI.txt"
kit = SS.real_kit(ROOT / "src")
store = SS.Store(SS.default_cache_root(), name)
e = SS.ensure_entry(kit, store)
from coupang_analytics import settlement_consignor_month as CM  # noqa: E402
from coupang_analytics import settlement_statement_source as SRC  # noqa: E402
from coupang_analytics import statement_jobs_consignor as JOB  # noqa: E402

lines: list = []


def say(s: str) -> None:
    print(s)
    lines.append(s)


def fake_ask(system: str, user: str) -> dict:
    """같은 정산집계 이름이 둘 이상이면 첫 상품 표시로 묶음 · 아니면 처음 두 상품을 묶음(시험용) · 나머지 혼자."""
    import re
    rows = [re.match(r"L\d+: id=(\S+) · 등록상품ID (\d+) · 지금 표시 '(.*?)' · 정산집계 이름 (\[.*?\])", x) for x in user.splitlines()]
    rows = [m.groups() for m in rows if m]
    first: dict = {}
    items = []
    for i, pid, label, known in rows:
        tgt = first.setdefault(known, label)
        items.append({"id": i, "verdict": tgt, "reason": "가짜(같은 이름)" if tgt != label else "가짜(혼자)"})
    if all(x["verdict"] == lab for x, (_i, _p, lab, _k) in zip(items, rows)) and len(rows) > 1:
        items[1]["verdict"], items[1]["reason"] = rows[0][2], "가짜(처음 둘 묶음)"
    return {"items": items}


def run(ai: bool, tmp: Path):
    ctx = store.load_ctx(e)
    judge = CM.load_judge(inputs=tmp)
    hook = JOB.names_hook(SimpleNamespace(inputs=tmp), {"judge_ask": fake_ask}, say) if ai else None
    accts = [a for a in ctx.accts if SRC.aid_of(a) in store.meta()["accounts"]]
    return JOB.build_all(ctx, accts, "", judge, log=say, names_ai=hook)


tmp = Path(tempfile.mkdtemp())
for n in (CM.NAMES_FILE, CM.ADDED_FILE):
    shutil.copy2(Path(store.meta()["args"]["inputs"]) / n, tmp / n)
a_out, a_fail = run(False, tmp)
b_out, b_fail = run(True, tmp)
say(f"AI 없음 {len(a_out)}장 실패 {len(a_fail)} · 가짜 AI {len(b_out)}장 실패 {len(b_fail)}")
diff = 0
for x, y in zip(a_out, b_out):
    k = (x["account"], x["contract"], x["month"])
    same = (x["data"]["settle_amount"], x["data"]["pending_total"], x["failures"]) == (y["data"]["settle_amount"], y["data"]["pending_total"], y["failures"])
    gx, gy = x["data"]["_근거"].get("상품 등록상품ID", {}), y["data"]["_근거"].get("상품 등록상품ID", {})
    diff += not same
    say(f"{k} 정산 {x['data']['settle_amount']:,}→{y['data']['settle_amount']:,} · 확정 전 {x['data']['pending_total']:,}→{y['data']['pending_total']:,} · "
        f"검산 실패 {len(x['failures'])}→{len(y['failures'])} · 상품 줄 {len(gx)}→{len(gy)} · 후보 {len(x['data']['_근거'].get('상품명 판정 후보', {}))}→"
        f"{len(y['data']['_근거'].get('상품명 판정 후보', {}))} · {'같음' if same else '❌ 다름'}")
say(f"금액·검산 다른 장 {diff} · 보관소 = {sorted(p.name for p in (tmp / '판정_자동').glob('*'))}")
say(f"판단 줄(AI) 예: {[j for y in b_out[:1] for j in y['data'].get('judgments', []) if 'D-501' in j][:3]}")
dst.write_text("\n".join(lines), encoding="utf-8")
