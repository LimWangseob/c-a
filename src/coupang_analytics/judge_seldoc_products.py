"""⑦ 셀독 상품 → 계약 판정(D-501 · T-234 단계 2) — 확정 판정표 '상품' → 규칙(`judge_rules.product_contract`) → 남는 것만 AI → 보관소.

대상 = 판정표 대상 계약이 2건 이상인 계정(계약 1장 D-473 · `settlement_statement_contracts.docs_of`)의 관리 등록상품 중 판정 없는 것
(확정 판정표 · 보관소 · 같은 노출상품 이어받기 D-444 로도 못 정한 것 = 지금 '판정 없음' → 미배정 장 + 그 계정 셀독 정산서 막음).
- 확정 판정표 키 = 잠금(`settlement_seldoc_source.product_store` · '확인 필요'·'제외' 확정도 안 바꿈 · 전역 D-088).
- 규칙 = 상품 이름의 모델 코드·품목 낱말이 맞는 계약이 그 계정 판정표 계약 중 딱 하나 · 그 계약이 '대상'
  (재현율 12-31 = 확정 282 중 같음 18 · 다름 0 · 못 정함 264 · `research/t234/recall_products.py`).
- AI = 계정마다 계약 목록(체결·종료·유형·품목) + 이미 정한 상품 예 + 남는 상품(이름·등록일) · 답 = 계약 표시(C1..) | '확인 필요' ·
  2번 같은 계약만 기록 · '확인 필요'·다름·실패 = 기록 안 함(그 상품 = 지금처럼 판정 없음 · 다음 실행에서 다시).
- 판정 '제외'(제외 유형 계약 품목 · 금액에서 빠짐)는 규칙·AI 가 정하지 않음(확정 판정표만).
- 기록 뒤 계약일(`settlement_contract_start.load`)을 다시 읽어 공통 자료 ctx 에 넣음(상품 누적 시작 = 배정 계약 체결일 D-472).
"""
from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Callable

from coupang_analytics import judge_core as JC
from coupang_analytics import judge_rules as JR
from coupang_analytics import settlement_contract_start as CS
from coupang_analytics import settlement_seldoc_groups as G
from coupang_analytics import settlement_seldoc_source as SS
from coupang_analytics import settlement_statement_context as CTX
from coupang_analytics import settlement_statement_contracts as SC
from coupang_analytics import settlement_statement_scope as SCOPE
from coupang_analytics import settlement_statement_source as SRC
from coupang_analytics.settlement_statement_deduct import Account

TAG = "[판정 상품군]"
CHUNK = 120
EXAMPLES = 40                  # AI 에 보이는 '이미 정한 상품' 예 최대 줄 수(계정마다)
SYSTEM = (
    "너는 위탁판매 정산에서 쿠팡 등록상품이 계약자의 어느 상품공급 계약 상품인지 판정한다. 결과는 계약별 정산서 금액이 되므로 추측하지 않는다. "
    "[계약] 줄은 이 계정의 계약(C 번호 · 체결일~종료일 · 유형 · 계약 품목 원문)이고 [정한 상품] 줄은 이미 판정된 상품 이름과 그 계약이다. "
    "줄마다 등록상품(쿠팡 등록명·노출명·등록일)이 어느 계약 품목과 같은 상품인지 고른다. 같은 상품 = 용도·형태가 같은 상품"
    "(브랜드·색상·사이즈·수량·꾸밈말은 무관 · 둘 다 모델 코드가 있고 서로 다르면 다른 상품) · 같은 품목 계약이 여럿이면 등록일에 진행 중인 계약 · "
    "품목에 없어도 [정한 상품]에 같은 상품이 한 계약으로 있으면 그 계약. 근거가 없거나 둘 이상이 똑같이 맞으면 '확인 필요'. "
    "verdict = 계약 번호(예: C1) | '확인 필요'. reason 에 근거 한 줄. "
    'JSON 으로만 답한다: {"items":[{"id":"P1","verdict":"C1|확인 필요","reason":"근거 한 줄"}]}'
)


def product_names(inv: dict, groups: dict, pid: str) -> list:
    """앱이 가진 등록상품 이름 = 상품조회 이름 + 판매분석 노출 이름(규칙·AI·재현율이 같은 이름을 씀)."""
    return list(dict.fromkeys(n for n in ((inv.get(pid) or {}).get("name"), (groups.get(pid) or {}).get("name")) if n))


def managed_pending(c: SimpleNamespace, acct: str) -> tuple[list, list]:
    """계정 하나 → (판정 없는 관리 등록상품, 관리 등록상품 전체) — 계약 1장 계산(`contract_plan`)과 같은 관리 상품·이어받기."""
    base = G._base(c, acct)
    aid = base.aid
    vp = G.vid_pids(base.opt2pid, (c.inv or {}).get(aid) or {}, c.periods.get(aid) or {})
    managed = G.managed_pids(base.result["mpids"], vp, lambda v: Account.is_mv(base, v), base.vids)
    judged, _log = G.inherit(managed, dict(CS.of(c, aid).prods or {}), vp, (getattr(c, "pid_store", None) or {}).get(aid) or {})
    return sorted(p for p in managed if p not in judged), sorted(managed)


def pending(c: SimpleNamespace, acct: str, docs: list) -> list:
    """계정 하나 → 판정 없는 관리 등록상품 [등록상품ID]."""
    return managed_pending(c, acct)[0]


def basis(names: list, day: str, docs: list, contracts: dict) -> str:
    """근거 지문의 근거 글 = 묻는 줄(이름·등록일) + 그 계정 대상 계약 목록(규칙·AI 모두 · 바뀌면 다시 판정 · D-098 ①)."""
    lines = [_contract_line(d, contracts[d]) for d in docs if d in contracts]
    return f"쿠팡 이름: {' / '.join(names)} · 등록일 {day or '모름'} · 계약 {JC.fingerprint(chr(10).join(lines))}"


def _contract_line(mark: str, x) -> str:
    return (f"{mark}: 체결 {x.signed or '?'} ~ 종료 {x.end or '없음'} · 유형 '{x.kind}' · 품목 "
            + (" ; ".join(i[0] for i in x.items) or "(품목 없음)"))


def _examples(prods: dict, marks: dict) -> list:
    out = [f"- {str(e.get('상품명') or '')[:80]} → {marks[e['문서ID']]}" for _p, e in sorted(prods.items())
           if e.get("문서ID") in marks and e.get("상품명")]
    return out[:EXAMPLES]


def judge_account(store: JC.JudgeStore, aid: str, docs: list, contracts: dict, pool: dict, prods: dict, todo: dict,
                  make_ask: Callable, log: Callable[[str], None] = print) -> dict:
    """계정 하나 — todo {등록상품ID: (이름 목록, 등록일)} → 규칙 → 남는 것 AI(CHUNK 개씩) → 보관소. 반환 = {등록상품ID: 문서ID}(이번에 정한 것).
    pool = `judge_rules.seldoc_pool`(판정표 '계약'이 이 계정에 둔 계약 전부 · 판정 무관 · 재현율과 같은 범위) · docs = 그중 '대상'."""
    got: dict = {}
    why_of = {pid: basis(names, day, docs, contracts) for pid, (names, day) in todo.items()}
    stale = {SS.product_key(aid, p): why_of[p] for p in todo if SS.product_key(aid, p) in store.auto}
    for pid, (names, _day) in sorted(todo.items()):
        v = JR.product_contract(names, pool, docs)
        if v is not None:
            store.put(SS.product_key(aid, pid), v, why_of[pid])
            got[pid] = v.value
            log(f"  {TAG} [규칙] {aid} {pid} = 계약 {str(v.value)[:8]} — {v.why}")
    rest = [p for p in sorted(todo) if p not in got and todo[p][0]]
    nameless = [p for p in sorted(todo) if not todo[p][0]]
    if nameless:
        log(f"  {TAG} {aid} 이름 없는 관리 상품 {len(nameless)}개 = 판정 못 함(그대로 판정 없음) {', '.join(nameless)}")
    known = [d for d in docs if d in contracts]
    if rest and known:
        marks = {d: f"C{n}" for n, d in enumerate(known, 1)}
        system = (SYSTEM + "\n[계약]\n" + "\n".join(_contract_line(marks[d], contracts[d]) for d in known)
                  + "\n[정한 상품]\n" + ("\n".join(_examples(prods, marks)) or "(없음)"))
        back = {m: d for d, m in marks.items()}
        for i in range(0, len(rest), CHUNK):
            part = rest[i:i + CHUNK]
            ids = {f"P{n}": pid for n, pid in enumerate(part, 1)}
            items = {k: f"쿠팡 이름: {' / '.join(todo[p][0])} · 등록일 {todo[p][1] or '모름'}" for k, p in ids.items()}
            res = JC.ask_twice(make_ask(), system, items, set(back) | {JC.CHECK}, log, TAG)
            for k, (v, why) in res.agreed.items():
                if v in back:
                    store.put(SS.product_key(aid, ids[k]), JC.Verdict(JC.AI, back[v], why), why_of[ids[k]])
                    got[ids[k]] = back[v]
                    log(f"  {TAG} [AI] {aid} {ids[k]} = 계약 {back[v][:8]} — {why}")
                else:
                    log(f"  {TAG} 확인 필요 {aid} {ids[k]} — AI '{v}' {why}(기록 안 함 · 판정 없음 그대로 · 다음 실행에서 다시)")
            for k, why in res.differ.items():
                log(f"  {TAG} 확인 필요 {aid} {ids[k]} — {why}(기록 안 함 · 판정 없음 그대로 · 다음 실행에서 다시)")
    for k in JC.drop_stale(store, stale, log, f"{TAG} {aid}"):
        got[k.split("|", 1)[1]] = None                  # 지운 줄 = 판정 없음(계약일 다시 읽게 알림)
    store.save()
    return got


def judge_products_ai(c: SimpleNamespace, make_ask: Callable, log: Callable[[str], None] = print) -> SimpleNamespace:
    """정산서 읽기 전에 1번 — 대상 계약 2건 이상 계정마다 판정 없는 관리 상품을 규칙 → AI → 보관소 → 계약일 다시 읽어 ctx 에 넣음(새로 정한 것 있을 때만)."""
    a = c.args
    seldoc = a.seldoc_inputs or a.inputs.parent / CTX.SELDOC_DIR
    accts = {SRC.aid_of(x): x for x in c.accts}
    todo_all: dict = {}
    raw: dict = {}
    store = None
    for aid in sorted(c.cstart or {}):
        docs = SC.docs_of(c, aid)
        if len(docs) < 2 or aid not in accts or (a.only and aid not in a.only):
            continue
        if store is None:
            raw = json.loads((seldoc / SS.JUDGE).read_text(encoding="utf-8"))
            store = SS.product_store(seldoc, raw.get("상품") or {})     # 확정 = 보관소 합치기 전 원문(잠금 키)
        todo, managed = managed_pending(c, accts[aid])
        kept = [p for p in managed if SS.product_key(aid, p) in store.auto]       # 보관소 줄 = 근거 지문 대조(judge_account)
        if todo or kept:
            todo_all[aid] = (docs, sorted({*todo, *kept}))
    if not todo_all:
        log(f"  {TAG} 판정 없는 관리 상품 0개(계약 2건 이상 계정) — 물을 것 없음")
        return c
    dbs = sorted(p for p in seldoc.glob(SS.DB_GLOB) if p.is_file())
    if len(dbs) != 1:
        raise SS.SeldocInputError(f"{seldoc} 계약 DB {len(dbs)}개(1개여야 함)")
    contracts, merged = SS.load_contracts(dbs[0]), SS.load_judge(seldoc).get("상품") or {}
    held: list = []

    def ask_once():
        if not held:
            held.append(make_ask())
        return held[0]
    got: dict = {}
    for aid, (docs, pids) in todo_all.items():
        inv, groups = (c.inv or {}).get(aid) or {}, SCOPE.sales_groups(c.periods.get(aid) or {})
        asks = {p: (product_names(inv, groups, p), (inv.get(p) or {}).get("created") or "") for p in pids}
        asks = {p: t for p, t in asks.items()
                if SS.product_key(aid, p) not in store.auto or store.stale(SS.product_key(aid, p), basis(*t, docs, contracts))}
        if not asks:
            continue
        redo = sum(1 for p in asks if SS.product_key(aid, p) in store.auto)
        log(f"  {TAG} {aid} 판정 없는 관리 상품 {len(asks) - redo}개{f' · 근거 바뀐 보관소 줄 {redo}개' if redo else ''}(계약 {len(docs)}건)")
        got.update({SS.product_key(aid, p): d for p, d in
                    judge_account(store, aid, docs, contracts, JR.seldoc_pool(aid, raw.get("계약") or {}, contracts, []),
                                  merged.get(aid) or {}, asks, ask_once, log).items()})
    log(f"  {TAG} 새 계약 배정 {sum(1 for d in got.values() if d)}건(규칙·AI · 보관소 {SS.PRODUCT_TABLE}) · 나머지 = 판정 없음 그대로(미배정 장 · 셀독 정산서 막음)")
    if got:
        c.cstart, c.cstart_notes = CS.load(seldoc, a.inputs, CTX.people(a))     # 보관소 저장 뒤 = 새 `load` 의 계약일과 같은 값
    return c
