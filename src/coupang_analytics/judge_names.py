"""⑤ 상품이름 묶기 판정(D-501 ③ · T-234 단계 2) — 확정 `상품이름_판정.json` → (규칙 없음) → 남는 상품만 AI → 보관소 `판정_자동\\상품이름.json`.

D-501 ③ = 상품이름 묶기는 지금처럼 AI만(글자 같음 규칙 안 씀 · D-241 ③ 유지). 그래서 규칙 층이 없다.
- 확정 = 계정마다 [{표시 이름, 등록상품ID[], 판정, 근거}](읽기만 · 확정 잠금 = 확정 표에 있는 등록상품ID 는 묻지도 덧붙이지도 않음).
- 보관소 키 = '계정ID|등록상품ID' · 값 = 표시 이름(그 상품이 들어갈 줄). 같은 표시 이름 = 한 줄 · 확정 묶음 이름 = 그 묶음에 덧붙임('AI 덧붙임').
- AI = 월 정산서에서 판정 없는 등록상품(`settlement_consignor_month_names.candidate` 근거 원문)만 계정마다 1번(2번 물음) ·
  고를 수 있는 답 = 이 계정의 기존 줄 이름(확정·AI) + 판정 없는 상품마다 지금 표시('상품명 [등록상품ID]' = 혼자 한 줄과 같은 글).
  다른 상품의 표시를 고름 = 그 상품과 한 줄. 2번 같을 때만 기록 · 다름·실패 = 기록 안 함(그 상품 = 지금처럼 혼자 한 줄 · 다음 실행에서 다시) ·
  묶을 짝이 판정 못 받은 상품이면 그 묶음 전체를 기록 안 함(다음 실행에서 같이 다시).
- 금액 계산은 바뀌지 않음(상품 줄 묶음·표시 이름만).
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Callable

from coupang_analytics import judge_core as JC

TABLE = "상품이름"
TAG = "[판정 상품이름]"
SYSTEM = (
    "너는 쿠팡 위탁 판매 정산서의 상품 줄 묶기 담당이다. 한 계정의 윙 등록상품ID 가운데 아직 줄이 정해지지 않은 것이 줄마다 하나 있다"
    "(정산집계·상품조회 이름, 판매분석 옵션 이름). 같은 실물 상품(판매 방식만 다른 등록·옵션 이름만 다른 재등록 등)이면 한 줄로 묶고, "
    "다른 상품이면 따로 둔다. 각 줄의 verdict 는 아래 '고를 수 있는 줄 이름' 가운데 하나를 글자 그대로 고른다 — 기존 줄과 같은 상품이면 그 줄 이름, "
    "아니면 자기 자신의 '지금 표시'(혼자 한 줄), 이번 목록의 다른 상품과 같은 상품이면 그 상품의 '지금 표시'. 이름에 있는 말만 근거로 삼고, "
    "모르겠으면 자기 자신의 '지금 표시'를 고른다. reason 에 근거를 한 줄로 적는다. "
    'JSON 으로만 답한다: {"items":[{"id":"P1","verdict":"고른 줄 이름","reason":"근거 한 줄"}]}'
)


def fixed_keys(names: dict) -> dict:
    """확정 표 {계정ID: [묶음]} → 보관소 확정 층 {'계정ID|등록상품ID': 표시 이름}(확정 잠금 키)."""
    return {f"{aid}|{p}": g["표시 이름"] for aid, groups in names.items() for g in groups for p in g["등록상품ID"]}


def store_for(inputs: Path, names: dict, today: str | None = None) -> JC.JudgeStore:
    return JC.JudgeStore(inputs, TABLE, fixed_keys(names), today)


def with_store(names: dict, inputs: Path) -> dict:
    """판정표 읽을 때(`settlement_consignor_month.load_judge`) — 보관소 파일이 있을 때만 합침 · 없음 = 확정 표 그대로(지금 길 그대로).
    근거 지문 대조 = 배치 판정(`judge_account` · 월 자료 '상품명 AI 판정 근거')에서만 · AI 끔 실행 = 보관소 그대로 읽음."""
    if not JC.has_store(inputs, TABLE):
        return names
    return merged(names, store_for(inputs, names))


def merged(names: dict, store: JC.JudgeStore) -> dict:
    """확정 표 + 보관소 AI 판정 → 같은 꼴의 표(확정 묶음은 그대로 · AI 상품 = 같은 이름 확정 묶음에 덧붙이거나 새 묶음 '단계' AI)."""
    out = copy.deepcopy(names)
    by_aid: dict = {}
    for key, rec in sorted(store.auto.items()):
        aid, pid = key.split("|", 1)
        by_aid.setdefault(aid, []).append((pid, rec))
    for aid, recs in by_aid.items():
        groups = out.setdefault(aid, [])
        index = {g["표시 이름"]: g for g in groups}
        for pid, rec in recs:
            name, why = str(rec["값"]), rec.get("근거", "")
            g = index.get(name)
            if g is None:
                g = index[name] = {"표시 이름": name, "등록상품ID": [], "판정": "혼자", "근거": "", "단계": JC.AI, "AI 덧붙임": {}}
                groups.append(g)
            g["등록상품ID"] = [*g["등록상품ID"], pid]
            g.setdefault("AI 덧붙임", {})[pid] = why
            if g.get("단계") == JC.AI:
                g["판정"] = "합침" if len(g["등록상품ID"]) > 1 else "혼자"
                g["근거"] = " / ".join(dict.fromkeys(w for w in g["AI 덧붙임"].values() if w))[:300]
    return out


def own_label(names: dict, pid: str) -> str:
    """판정 없는 상품의 지금 표시(= `settlement_consignor_month_names._single` 과 같은 글)."""
    return f"{names.get(pid, pid)} [{pid}]"


def _question(pid: str, label: str, cand: dict) -> str:
    known = cand.get("알려진 이름") or {}
    opts = sorted({f"{o.get('상품')}, {o.get('옵션')}" for o in cand.get("판매분석 옵션(VID·구분·상품·옵션 이름)") or []})[:5]
    return (f"등록상품ID {pid} · 지금 표시 '{label}' · 정산집계 이름 {json.dumps(known.get('정산집계 상품별 월별') or [], ensure_ascii=False)} · "
            f"상품조회 이름 '{known.get('상품조회') or ''}' · 판매분석 옵션 이름 {json.dumps(opts, ensure_ascii=False)}")


def _resolve(verdict: dict, own: dict, pending: set) -> dict:
    """{등록상품ID: 들어갈 줄 이름} — 다른 판정 없는 상품의 표시를 고른 것은 그 상품과 한 묶음(짝 따라가기 · 고리 = 가장 작은 표시).
    묶음 안에 2번 같은 답을 못 받은 상품이 있거나 기존 줄을 둘 이상 고르면 그 묶음 전체 = 기록 안 함."""
    parent = {p: p for p in pending}

    def find(p: str) -> str:
        while parent[p] != p:
            parent[p] = parent[parent[p]]
            p = parent[p]
        return p
    for p, lab in verdict.items():
        q = own.get(lab)
        if q is not None and q != p:
            parent[find(p)] = find(q)
    comps: dict = {}
    for p in pending:
        comps.setdefault(find(p), []).append(p)
    out = {}
    for members in comps.values():
        if any(p not in verdict for p in members):
            continue
        outside = {verdict[p] for p in members if verdict[p] not in own}
        if len(outside) > 1:
            continue
        if outside:
            name = outside.pop()
        else:
            targets = sorted(verdict[p] for p in members if own[verdict[p]] != p) or [verdict[members[0]]]
            name = targets[0]
        out.update({p: name for p in members})
    return out


def todo(store: JC.JudgeStore, aid: str, cands: dict, names: dict, kept: dict | None = None) -> tuple[dict, dict]:
    """({등록상품ID: 근거 원문} 물을 것, {보관소 키: 지금 근거 글} 근거 바뀐 보관소 줄) — 판정 없는 후보 + kept(보관소 AI 상품의
    월 자료 '상품명 AI 판정 근거') 중 근거 지문이 지금과 다른 것(D-098 ①)."""
    ask = {p: c for p, c in cands.items() if f"{aid}|{p}" not in store.fixed and f"{aid}|{p}" not in store.auto}
    stale = {}
    for p, c in (kept or {}).items():
        b = _question(p, own_label(names, p), c)
        if store.stale(f"{aid}|{p}", b):
            ask[p], stale[f"{aid}|{p}"] = c, b
    return ask, stale


def judge_account(store: JC.JudgeStore, aid: str, groups: list, cands: dict, names: dict,
                  ask: Callable[[str, str], dict] | None, log: Callable[[str], None] = print, kept: dict | None = None) -> int:
    """계정 하나 — cands {등록상품ID: 근거 원문}(+ kept 중 근거 바뀐 것) 를 AI 에 물어 정한 것만 보관소에 넣음 ·
    근거 바뀐 줄을 다시 판정 못 함 = 지움 → 넣은 수 + 지운 수(0 = 판정표 그대로)."""
    asks, stale = todo(store, aid, cands, names, kept)
    pending = sorted(asks)
    if not pending:
        return 0
    cands = asks
    own = {own_label(names, p): p for p in pending}
    choices = list(dict.fromkeys([g["표시 이름"] for g in groups] + list(own)))
    ids = {f"P{n}": p for n, p in enumerate(pending, 1)}
    items = {i: _question(p, own_label(names, p), cands[p]) for i, p in ids.items()}
    q_of = {p: items[i] for i, p in ids.items()}                 # 근거 지문의 근거 글 = 묻는 줄
    system = SYSTEM + "\n고를 수 있는 줄 이름(글자 그대로):\n" + "\n".join(f"- {c}" for c in choices)
    res = JC.ask_twice(ask, system, items, set(choices), log, f"{TAG} {aid}")
    verdict = {ids[i]: v for i, (v, _w) in res.agreed.items()}
    why = {ids[i]: w for i, (_v, w) in res.agreed.items()}
    put = 0
    for p, name in sorted(_resolve(verdict, own, set(pending)).items()):
        if store.put(f"{aid}|{p}", JC.Verdict(JC.AI, name, why.get(p, "")), q_of[p]):
            put += 1
            log(f"  {TAG} [AI] {aid} {p} → '{name}' — {why.get(p, '')}")
    differ = {ids[i]: w for i, w in res.differ.items()}
    for p in pending:
        if f"{aid}|{p}" not in store.auto or f"{aid}|{p}" in stale and store.stale(f"{aid}|{p}", stale[f"{aid}|{p}"]):
            reason = res.failed or differ.get(p) or ("묶을 짝 판정 없음·기존 줄 둘 이상" if p in verdict else "답 없음")
            log(f"  {TAG} {aid} {p} 판정 없음 — {reason}(기록 안 함 · 그 상품 = 혼자 한 줄 · 다음 실행에서 다시)")
    put += len(JC.drop_stale(store, stale, log, f"{TAG} {aid}"))
    store.save()
    return put
