"""⑥ 관리상품 출처 판정(D-501 · T-234 단계 2) — 확정 `관리상품_출처판정.json` → 이름 같음 규칙 → 남는 것만 AI → 보관소 `판정_자동\\출처.json`.

판정 = 지금 관리대장(VID·같은 상품명)에 없는 등록상품이 옛 대장·이력원장 근거 줄의 '같은 상품'인지(D-230 · D-427 · 같은 상품 = '관리').
- 근거 줄 = ① 옛 PC 관리대장(선택 입력 `옛대장_상품.json` = `settlement_scope_judge.old_ledger_rows` 꼴 · 없으면 안 씀)
  ② 원장 '상품이력'(배치 때 한 번 읽어 출력 폴더 사본 · D-495 · D-478).
- 묻는 상품 = 돈이 걸린 것만 = 정산 파일 주문 줄·비용만 있는 등록상품(정산서 금액은 이 둘로만 정해짐) 중 대장 관리·확정·보관소에 없는 것.
- 규칙 = 근거 줄 이름이 등록명·노출명과 띄어쓰기·대소문자·하이픈만 다름(옛 PROMPT 기준 1 · 재현율 12-31 = 확정 108 중 같음 7·다름 0
  `research/t234/recall_source.py`) · 옛 대장 줄 먼저(출처 순위 D-230).
- AI = 계정마다 근거 줄 목록 + 남는 상품 · 2번 같을 때만 기록 · '관리' 답은 근거 줄 표시(O1·H3)가 그 출처에 있어야 함 ·
  '없음' 도 기록(근거 지문과 함께 — 근거 줄이 바뀌면 다시 물음) · '확인 필요'·다름·실패 = 기록 안 함(그 상품 = 금액 밖 · 다음 실행에서 다시).
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Callable

from coupang_analytics import judge_core as JC
from coupang_analytics import settlement_scope_judge as SJ
from coupang_analytics import settlement_statement_scope as SCOPE

TABLE = "출처"
TAG = "[판정 출처]"
OLD_FILE = "옛대장_상품.json"            # 선택 입력 {계정ID: [옛 대장 줄]}
HIST_COPY = "원장_상품이력_사본.json"    # 출력 폴더 · 실행 때 1번 읽은 원장 '상품이력'(머리 줄 포함 격자)
NONE = "없음"
ALLOWED = {SCOPE.OLD, SCOPE.HIST, NONE, SCOPE.CHECK}
CHUNK = 120
SYSTEM = (
    "너는 위탁 판매 정산에서 '정산 대상 상품'을 판정한다. 결과는 정산서 금액이 되므로 추측하지 않는다. "
    "아래 [근거 줄]은 한 계정의 옛 관리대장(O 번호)·원장 상품이력(H 번호) 줄이다. 줄마다 들어오는 쿠팡 등록상품(등록명·노출명)이 "
    "근거 줄 중 '같은 상품'을 가리키는지 정한다. 같은 상품 = 용도·대상·형태가 같은 상품(근거 이름은 담당자가 쓴 약칭 · 쿠팡 이름은 길고 꾸밈말이 많음 · "
    "오타·띄어쓰기·브랜드·색상·사이즈·수량은 의미에 영향 없음 · 둘 다 모델 코드가 있고 서로 다르면 다른 상품 · 묶음에 없는 지식은 근거로 쓰지 않음). "
    "verdict = '옛 대장'(O 줄에서 찾음 · O 줄을 H 줄보다 먼저 봄) | '이력원장'(H 줄에서만 찾음) | '없음'(어느 줄과도 다른 상품) | "
    "'확인 필요'(근거 이름이 '전자제품'처럼 종류를 알 수 없어 정할 수 없음). "
    "'옛 대장'·'이력원장'이면 reason 을 그 근거 줄 번호(예: O2, H15)로 시작하고 왜 같은 상품인지 적는다. "
    'JSON 으로만 답한다: {"items":[{"id":"P1","verdict":"옛 대장|이력원장|없음|확인 필요","reason":"근거 한 줄"}]}'
)


def norm(s) -> str:
    return re.sub(r"[\s\-]", "", str(s or "")).lower()


def evidence(old: list, hist: list) -> list[tuple[str, str, str]]:
    """[(표시, 출처, 이름)] — 옛 대장 줄 O1.. · 이력원장 줄 H1..(원장 번호가 있으면 그 번호)."""
    out = [(f"O{n}", SCOPE.OLD, str(r.get("상품") or "")) for n, r in enumerate(old, 1)]
    out += [(f"H{r.get('번호') or n}", SCOPE.HIST, str(r.get("상품명") or "")) for n, r in enumerate(hist, 1)]
    return [e for e in out if e[2].strip()]


def fingerprint(ev: list) -> str:
    return hashlib.sha1(json.dumps(ev, ensure_ascii=False).encode("utf-8")).hexdigest()[:10]


def rule(names: set, ev: list) -> tuple[str, str] | None:
    """(출처, 근거) — 근거 줄 이름이 상품 이름(등록명·노출명) 중 하나와 띄어쓰기·대소문자·하이픈만 다르면 그 출처(옛 대장 먼저)."""
    want = {norm(n) for n in names if norm(n)}
    for src in (SCOPE.OLD, SCOPE.HIST):
        for mark, s, name in ev:
            if s == src and norm(name) in want:
                return src, f"{mark} '{name}' = 상품 이름과 띄어쓰기·대소문자·하이픈만 다름"
    return None


def key(aid: str, pid: str) -> str:
    return f"{aid}|{pid}"


def store_for(inputs: Path, confirmed: dict) -> JC.JudgeStore:
    """보관소 — 확정 판정표 키(계정ID|등록상품ID)는 잠금(D-501 ②)."""
    fixed = {key(aid, pid): e["판정"] for aid, prods in confirmed.items() for pid, e in prods.items()}
    return JC.JudgeStore(inputs, TABLE, fixed)


def merged(confirmed: dict, store: JC.JudgeStore) -> dict:
    """확정 출처판정 + 보관소의 '관리' 판정(규칙·AI · 근거에 단계 표시) → `load_sources` 와 같은 꼴."""
    out = {aid: dict(prods) for aid, prods in confirmed.items()}
    for k, rec in store.auto.items():
        if rec["값"] in SCOPE.SOURCES:
            aid, pid = k.split("|", 1)
            out.setdefault(aid, {})[pid] = {"출처": rec["값"], "판정": SCOPE.KEEP[0], "상품명": "",
                                            "근거": f"[{rec['단계']} · D-501] {rec.get('근거', '')}"}
    return out


def pending(store: JC.JudgeStore, aid: str, targets: dict, fp: str) -> dict:
    """targets {등록상품ID: 이름 집합} 중 판정 없는 것 — 보관소 '없음'은 근거 지문이 같을 때만 판정 있음으로 봄."""
    out = {}
    for pid, names in targets.items():
        v = store.get(key(aid, pid))
        if v is None or (v.value == NONE and f"지문 {fp}" not in v.why):
            out[pid] = names
    return out


def _agreed(src: str, why: str, ev: list) -> bool:
    """'관리' 답의 근거 줄 표시가 그 출처 줄에 있는지(없는 줄을 지어낸 답 = 기록 안 함)."""
    m = re.match(r"\s*([OH]\d+)", why)
    if m is None:
        return False
    return any(mark == m.group(1) and s == src for mark, s, _n in ev)


def judge_account(store: JC.JudgeStore, aid: str, targets: dict, ev: list, make_ask: Callable,
                  log: Callable[[str], None] = print) -> dict:
    """계정 하나 — 규칙 → 남는 것 AI(CHUNK 개씩) → 보관소. 반환 = {등록상품ID: 출처}(이번에 '관리'로 정한 것)."""
    fp = fingerprint(ev)
    todo = pending(store, aid, targets, fp)
    if not todo or not ev:
        return {}
    got: dict = {}
    for pid in sorted(todo):
        r = rule(todo[pid], ev)
        if r:
            store.put(key(aid, pid), JC.Verdict(JC.RULE, r[0], r[1]))
            got[pid] = r[0]
            log(f"  {TAG} [규칙] {aid} {pid} = {r[0]} — {r[1]}")
    rest = sorted(p for p in todo if p not in got)
    if rest:
        ask = make_ask()
        system = SYSTEM + "\n[근거 줄]\n" + "\n".join(f"{m}: {n}" for m, _s, n in ev)
        for i in range(0, len(rest), CHUNK):
            part = rest[i:i + CHUNK]
            ids = {f"P{n}": pid for n, pid in enumerate(part, 1)}
            items = {k: "쿠팡 이름: " + " / ".join(sorted(todo[p])) for k, p in ids.items()}
            res = JC.ask_twice(ask, system, items, ALLOWED, log, TAG)
            for k, (v, why) in res.agreed.items():
                pid = ids[k]
                if v == NONE:
                    store.put(key(aid, pid), JC.Verdict(JC.AI, NONE, f"근거 줄과 다른 상품 · 지문 {fp}"))
                elif v in SCOPE.SOURCES and _agreed(v, why, ev):
                    store.put(key(aid, pid), JC.Verdict(JC.AI, v, why))
                    got[pid] = v
                    log(f"  {TAG} [AI] {aid} {pid} = {v} — {why}")
                else:
                    log(f"  {TAG} 확인 필요 {aid} {pid} — AI '{v}' {why}(기록 안 함 · 금액 밖 · 다음 실행에서 다시)")
            for k, why in res.differ.items():
                log(f"  {TAG} 확인 필요 {aid} {ids[k]} — {why}(기록 안 함 · 금액 밖 · 다음 실행에서 다시)")
    store.save()
    return got


def old_rows(inputs: Path) -> dict:
    """선택 입력 `옛대장_상품.json` → {계정ID: [줄]} · 없으면 {}(옛 대장 근거 안 씀)."""
    p = inputs / OLD_FILE
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}


def read_history_live() -> list:
    """원장 '상품이력' 시트 값(머리 줄 포함 격자) — 실 시트 읽기(시험은 가짜를 넘김)."""
    from coupang_analytics import appconfig, gsheet_api
    return gsheet_api.GSheetClient(appconfig.get("registry/url", "")).read_values("상품이력")


def history_rows(out: Path, read=None) -> dict:
    """실행 때 원장 '상품이력'을 한 번 읽어 출력 폴더 사본(있으면 사본 · 같은 입력 = 같은 결과 D-478) → {계정ID: [줄]}."""
    p = out / HIST_COPY
    if not p.is_file():
        rows = (read or read_history_live)()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return SJ.history_rows(json.loads(p.read_text(encoding="utf-8")))
