"""셀독 판정표 연결(D-501 · T-234 단계 2) — 확정 판정표 → 규칙(`judge_rules`) → 남는 것만 AI(`judge_core.ask_twice`) → 보관소.

② 계약유형: 이번 실행 계정 후보 계약 중 낱말 규칙(`contract_kind`) 밖 · 확정 유형 판정표 밖 · DB 분류 규칙(`contract_type`)도 못 정한
   유형만 AI 에 물음(유형마다 1줄 · 2번 같을 때만 `판정_자동\\셀독_계약유형.json` 에 기록 · 다름·실패 = 기록 안 함 → 그 계약은 지금처럼
   '규칙 밖' 건너뜀 · 다음 실행에서 다시). 규칙 판정은 코드가 늘 같게 내므로 보관소에 쓰지 않음(`target_kind` 가 그 자리에서 정함).
   보관소 유형의 근거 지문(물은 줄)이 지금과 다르면 그 판정은 안 씀 → 다시 물음 · 못 하면(AI 끔·다름·실패) 지움(D-098 ①).
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from coupang_analytics import judge_core as JC
from coupang_analytics import judge_rules as JR
from coupang_analytics import settlement_seldoc_source as SS

TYPE_TABLE = "셀독_계약유형"
TYPE_TAG = "[판정 계약유형]"
TYPE_ALLOWED = {JR.TYPE_TARGET, JR.TYPE_OUT}
TYPE_SYSTEM = (
    "너는 위탁판매 회사의 계약 분류 담당이다. 줄마다 계약서 분석 DB 의 계약 하나(계약유형 이름·문서종류·대분류·지급 구조·수익 산정 조항 요약)가 있다. "
    "'대상' = 계약자의 쿠팡 계정 판매 실적으로 계약금액 대비 판매수익(분배·보장·목표수익률)을 정산하는 상품공급 계약(셀독·제로셀·OEM 공급 등). "
    "'제외' = 판매 실적 정산이 아닌 것(주식·투자·배당, 용역·광고·커미션, 견적·명세·확인 문서, 판매수익 조항 없는 단순 납품, 자사몰 판매, "
    "구독료만 받는 운영대행, 계약금액 없는 수익 배분 위탁운영 등). 조항 요약에 있는 말만 근거로 삼고, 판단이 어려우면 더 가까운 쪽을 고르되 reason 에 까닭을 적는다. "
    'JSON 으로만 답한다: {"items":[{"id":"T1","verdict":"대상|제외","reason":"근거 한 줄"}]}'
)


def _seen(contracts: dict, people: dict, judged: dict) -> list:
    """이번 실행에서 계획이 보는 계약 = 대응표 계정마다 이름 후보 + 판정표가 계정에 둔 계약(문서ID 순 · 같은 입력 = 같은 순서)."""
    docs = {c.doc_id for p in people.values() for c in SS.candidates(contracts, p)} | {d for d in judged if d in contracts}
    return [contracts[d] for d in sorted(docs)]


def _question(t: str, cs: list) -> str:
    c = cs[0]
    basis = " ".join(str(c.basis or "").split())[:400]
    return (f"계약유형 '{t}' · 같은 유형 계약 {len(cs)}건 중 첫 계약 {c.doc_id[:8]} · 문서종류 '{c.doc_kind}' · 대분류 '{c.big}' · "
            f"지급 구조 '{c.pay}' · 계약금액 {c.amount:,}원 · 문서제목 '{c.title}' · 수익 산정 조항 요약: {basis or '(없음)'}")


def types_pending(contracts: dict, people: dict, judged: dict, merged: dict, redo: set = frozenset()) -> dict:
    """AI 에 물을 유형 {유형 원문: [계약]} — 관리대상·낱말 규칙·확정/AI 판정·DB 분류 규칙으로 못 정한 계약의 유형만
    (redo = 보관소 AI 유형 · 근거 지문 대조용으로 함께 모음)."""
    out: dict = {}
    for c in _seen(contracts, people, judged):
        t = str(c.kind).strip()
        if (c.managed or not t or (t in merged and t not in redo) or SS.contract_kind(t) != "규칙 밖"
                or JR.contract_type(c.doc_kind, c.big)):
            continue
        out.setdefault(t, []).append(c)
    return out


def judge_types(inp: Path, fixed: dict, contracts: dict, people: dict, judged: dict,
                ask: Callable[[str, str], dict] | None, log: Callable[[str], None] = print, ai_off: str = "",
                make_ask: Callable[[], Callable[[str, str], dict] | None] | None = None) -> dict:
    """유형 판정 합침 {유형: {"판정","근거","단계"}} = 확정 + 보관소 AI + 이번 AI(2번 같음만 기록).
    ai_off = AI 를 이번에 안 부르는 까닭(손 실행·시험) — 남는 유형 수와 함께 로그(조용히 넘기지 않음 · 전역 D-049).
    make_ask = 물을 유형이 있을 때만 ask 를 만듦(앱 키 읽기 · 물을 것이 없으면 키 저장소를 건드리지 않음)."""
    store = JC.JudgeStore(inp, TYPE_TABLE, fixed)
    merged = {k: {**v, "단계": JC.FIXED} for k, v in fixed.items()}
    merged.update({k: {"판정": r["값"], "근거": r.get("근거", ""), "단계": r["단계"]} for k, r in store.auto.items()})
    pend = types_pending(contracts, people, judged, merged, set(store.auto))
    stale = {t: _question(t, cs) for t, cs in pend.items() if t in store.auto and store.stale(t, _question(t, cs))}
    pend = {t: cs for t, cs in pend.items() if t not in store.auto or t in stale}
    for t in stale:                      # 근거(유형의 첫 계약 조항 요약 등) 바뀜 = 다시 판정 전엔 안 씀(D-098 ①)
        merged.pop(t, None)
    if stale:
        log(f"  {TYPE_TAG} 근거 바뀐 보관소 유형 {len(stale)}개 = 다시 판정할 것({', '.join(sorted(stale))[:200]})")
    asked = 0
    if pend and ask is None and make_ask is not None:
        ask = make_ask()
    if pend and ai_off and ask is None:
        log(f"  {TYPE_TAG} AI 판정 안 함 — {ai_off} · 규칙 밖 유형 {len(pend)}개 그대로 '규칙 밖'(그 계약만 건너뜀)")
    elif pend:
        asked = len(pend)
        ids = {f"T{n}": t for n, t in enumerate(sorted(pend), 1)}
        items = {i: _question(t, pend[t]) for i, t in ids.items()}
        res = JC.ask_twice(ask, TYPE_SYSTEM, items, TYPE_ALLOWED, log, TYPE_TAG)
        for i, (v, why) in res.agreed.items():
            store.put(ids[i], JC.Verdict(JC.AI, v, why), items[i])
            merged[ids[i]] = {"판정": v, "근거": why, "단계": JC.AI}
            log(f"  {TYPE_TAG} [AI] '{ids[i]}' = {v} — {why}")
        for i, why in res.differ.items():
            log(f"  {TYPE_TAG} 확인 필요 '{ids[i]}' — {why}(기록 안 함 · 다음 실행에서 다시)")
    if stale:
        JC.drop_stale(store, stale, log, TYPE_TAG)
    if store.dirty:
        store.save()
    n = {s: sum(1 for v in merged.values() if v["단계"] == s) for s in (JC.FIXED, JC.AI)}
    log(f"  {TYPE_TAG} 확정 {n[JC.FIXED]} · AI {n[JC.AI]} · 이번에 물은 유형 {asked} (규칙 판정은 계약마다 코드가 정함 · D-501)")
    return merged
