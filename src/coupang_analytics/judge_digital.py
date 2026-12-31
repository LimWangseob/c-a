"""③ 가전 판정(D-501 · T-234 단계 2) — 확정 `svc_digital_judge.json` → 규칙 → 남는 것만 AI → 보관소 `판정_자동\\가전.json`.

판정이 쓰이는 곳 = 윙 구매확정 달 판매의 일반·가전·구분 모름(판매자서비스이용료 기준 100만/500만 · D-161 · D-309 ③).
- 규칙 층 = 요율 거름(`settlement_statement_context.DIGITAL_RATES` 밖 요율 = 일반 · 판정을 묻지 않음 · 지금 코드 그대로).
  가전 요율(5.8·6.4·7.8) 상품은 규칙으로 정하지 않음 — 7.8 = 확정 가전 51·일반 15 섞임 · 5.8·6.4 = 4건 모두 가전이지만
  표본 4건이고 확정 근거가 '요율 + 상품명'(재현율 12-31 = `research/t234/judge_recall.py` '가전').
- AI = 가전 요율인데 확정·보관소에 없는 등록상품(+ 보관소 근거 지문 = 상품명·요율이 바뀐 것)만 · 상품명 + 요율로 물음 · 2번 같을 때만 기록 · 다름·실패 = 기록 안 함
  (그 상품 = 지금처럼 '구분 모름' · 다음 실행에서 다시) · 배치 꼴에서만 부름(`statement_jobs_consignor.run_job`).
"""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from coupang_analytics import judge_core as JC

TABLE = "가전"
TAG = "[판정 가전]"
YES, NO = "가전", "일반"
ALLOWED = {YES, NO}
SYSTEM = (
    "너는 쿠팡 판매자서비스이용료 구분 담당이다. 줄마다 윙 등록상품 하나(상품명 · 윙 서비스이용율)가 있다. "
    "'가전' = 가전/컴퓨터/디지털 상품 — 전기·배터리·충전으로 작동하는 전기·전자 제품과 디지털 기기 액세서리(태블릿·휴대폰 파우치, 충전기, 케이블 등). "
    "'일반' = 그 밖(전원 없는 도구·운동·건강·의료 보조기구, 의류·가방·깔창, 식품·영양제 등 — 이름에 '마사지'가 있어도 전원이 없으면 일반). "
    "상품명에 있는 말만 근거로 삼고, 판단이 어려우면 더 가까운 쪽을 고르되 reason 에 까닭을 적는다. "
    'JSON 으로만 답한다: {"items":[{"id":"P1","verdict":"가전|일반","reason":"근거 한 줄"}]}'
)


def merged(inputs: Path, fixed: dict) -> tuple[JC.JudgeStore, dict]:
    """(보관소, 합친 판정 {등록상품ID: {"가전": bool, ...}}) — 확정 줄은 그대로 · 보관소(AI) 줄은 '단계'·'근거' 붙임."""
    store = JC.JudgeStore(inputs, TABLE, fixed)
    out = dict(fixed)
    out.update({pid: {"가전": r["값"] == YES, "근거": r.get("근거", ""), "단계": r["단계"]} for pid, r in store.auto.items()})
    return store, out


def product_names(stats_data: dict) -> dict:
    """정산집계 '상품별 월별' → {등록상품ID: 상품명}(처음 보인 이름 · 질문 글에만 씀)."""
    h, rows = stats_data["상품별 월별"]
    ix = {str(c): i for i, c in enumerate(h)}
    out: dict = {}
    for r in rows:
        pid = str(r[ix["등록상품ID"]])
        if pid not in out and r[ix["상품명"]]:
            out[pid] = str(r[ix["상품명"]])
    return out


def question(pid: str, rate, names: dict) -> str:
    """AI 에 묻는 줄 = 근거 지문의 근거 글."""
    return f"상품명 '{names.get(pid) or '(이름 없음)'}' · 윙 서비스이용율 {rate}%"


def judge(store: JC.JudgeStore, judged: dict, pending: dict, names: dict,
          make_ask: Callable[[], Callable[[str, str], dict] | None], log: Callable[[str], None] = print) -> dict:
    """pending {등록상품ID: 요율}(판정 없음 + 보관소 근거 지문 다름) 을 AI 에 물어 2번 같은 것만 보관소·judged 에 넣음 →
    {등록상품ID: 가전 bool}(이번에 정한 것). 근거 바뀐 보관소 줄을 다시 판정 못 함 = 지움(judged 에서도 뺌 · 구분 모름).
    make_ask = 물을 상품이 있을 때만 부름(앱 키 읽기)."""
    if not pending:
        log(f"  {TAG} 가전 요율 상품 판정 빈 곳 없음(확정 {sum(1 for v in judged.values() if '단계' not in v)} · AI {len(store.auto)})")
        return {}
    ids = {f"P{n}": pid for n, pid in enumerate(sorted(pending), 1)}
    items = {i: question(pid, pending[pid], names) for i, pid in ids.items()}
    stale = {pid: items[i] for i, pid in ids.items() if pid in store.auto}
    if stale:
        log(f"  {TAG} 근거 바뀐 보관소 판정 {len(stale)}건 다시 물음")
    res = JC.ask_twice(make_ask(), SYSTEM, items, ALLOWED, log, TAG)
    got = {}
    for i, (v, why) in res.agreed.items():
        pid = ids[i]
        store.put(pid, JC.Verdict(JC.AI, v, why), items[i])
        judged[pid] = {"가전": v == YES, "근거": why, "단계": JC.AI}
        got[pid] = v == YES
        log(f"  {TAG} [AI] {pid} {names.get(pid, '')} = {v} — {why}")
    for i, why in res.differ.items():
        log(f"  {TAG} 확인 필요 {ids[i]} {names.get(ids[i], '')} — {why}(기록 안 함 · 그 상품 = 구분 모름 · 다음 실행에서 다시)")
    for pid in JC.drop_stale(store, stale, log, TAG):
        judged.pop(pid, None)
    store.save()
    return got
