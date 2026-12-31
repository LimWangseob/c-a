"""판정표 공통 부품(D-501 ⑤ · T-234 단계 2) — 판정 보관소 · AI 판정기 · AI 답 검사기 · 재현율 측정.

층(D-501 ②) = 확정(지금 판정 json · 소유자 확정 · 읽기만 · 전역 D-088) → 규칙(파이썬) → AI(앱 안 호출).
- 확정 json 은 이 모듈이 절대 쓰지 않는다. 규칙·AI 판정은 같은 입력 폴더 `판정_자동\\<표 이름>.json` 에만 덧붙인다
  (배포 입력 묶음에 없는 파일 = 업데이트가 덮지 않음 · 확정 json 에 이미 있는 키는 덧붙이지 않음 = 확정 잠금).
- 줄마다 단계(확정·규칙·AI) 표시(D-501 ②).
- AI = 2번 물어 같은 답일 때만 기록 · 다르면 '확인 필요'(기록 안 함 → 다음 실행에서 다시) · 호출 실패·답 꼴 틀림 =
  그날 판정 없음(기록 안 함 · 사유 로그 · 조용히 넘기지 않음 전역 D-049).
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Callable

FIXED, RULE, AI = "확정", "규칙", "AI"
CHECK = "확인 필요"
AUTO_DIR = "판정_자동"


@dataclass
class Verdict:
    """판정 한 줄 — 단계(확정·규칙·AI) · 값 · 근거."""
    stage: str
    value: Any
    why: str = ""

    def label(self) -> str:
        return f"[{self.stage}] {self.why}".strip()


class JudgeStore:
    """판정 보관소 — fixed = 확정 층 {키: 값}(읽기만) · 덧붙인 규칙·AI 판정 = `판정_자동\\<table>.json`."""

    def __init__(self, folder: Path | str, table: str, fixed: dict | None = None, today: str | None = None):
        self.path = Path(folder) / AUTO_DIR / f"{table}.json"
        self.table = table
        self.fixed = dict(fixed or {})
        self.today = today or date.today().isoformat()
        self.auto: dict[str, dict] = {}
        self.dirty = False
        if self.path.is_file():
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self.auto = {k: v for k, v in (data.get("판정") or {}).items() if k not in self.fixed}

    def get(self, key: str) -> Verdict | None:
        if key in self.fixed:
            return Verdict(FIXED, self.fixed[key], "확정 판정표")
        rec = self.auto.get(key)
        return Verdict(rec["단계"], rec["값"], rec.get("근거", "")) if rec else None

    def put(self, key: str, v: Verdict) -> bool:
        """규칙·AI 판정 덧붙임 · 확정 키·확정 단계·확인 필요는 넣지 않음(False)."""
        if key in self.fixed or v.stage not in (RULE, AI) or v.value == CHECK:
            return False
        old = self.auto.get(key)
        rec = {"단계": v.stage, "값": v.value, "근거": v.why, "날짜": self.today}
        if old and {k: old.get(k) for k in ("단계", "값", "근거")} == {k: rec[k] for k in ("단계", "값", "근거")}:
            return False
        self.auto[key] = rec
        self.dirty = True
        return True

    def save(self) -> None:
        if not self.dirty:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        body = {"_설명": f"D-501 규칙·AI 판정(확정 판정표 '{self.table}' 에 없는 것만 · 앱이 덧붙임 · 줄마다 단계)",
                "판정": dict(sorted(self.auto.items()))}
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(body, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, self.path)
        self.dirty = False


class AnswerError(ValueError):
    """AI 답 꼴이 틀림 — 그날 판정 없음."""


def check_answer(obj: Any, ids: list[str], allowed: set[str]) -> dict[str, tuple[str, str]]:
    """AI 답 검사기 — {"items":[{"id","verdict","reason"}]} 꼴만 받음. 모르는 id·허용 밖 판정 = 그 줄만 버림."""
    items = obj.get("items") if isinstance(obj, dict) else None
    if not isinstance(items, list):
        raise AnswerError("답에 items 목록 없음")
    want, out = set(ids), {}
    for it in items:
        if not isinstance(it, dict):
            continue
        i, v = str(it.get("id", "")), it.get("verdict")
        if i in want and isinstance(v, str) and v in allowed and i not in out:
            out[i] = (v, str(it.get("reason") or "")[:300])
    return out


@dataclass
class AskResult:
    agreed: dict[str, tuple[str, str]] = field(default_factory=dict)    # 2번 같음 → 기록
    differ: dict[str, str] = field(default_factory=dict)                # 2번 다름 → 확인 필요(기록 안 함)
    failed: str = ""                                                     # 호출·답 꼴 실패 사유(그날 판정 없음)


def ask_twice(ask: Callable[[str, str], dict] | None, system: str, items: dict[str, str], allowed: set[str],
              log: Callable[[str], None] = print, tag: str = "[판정 AI]") -> AskResult:
    """AI 판정기 — items {id: 질문 글} 를 2번 묻고 같은 판정만 agreed. ask 없음·실패 = failed(그날 판정 없음)."""
    res = AskResult()
    if not items:
        return res
    if ask is None:
        res.failed = "OpenAI 키 없음"
        log(f"  {tag} ⚠ AI 판정 안 함 — {res.failed} · {len(items)}건 그날 판정 없음(다음 실행에서 다시)")
        return res
    ids = list(items)
    user = "\n".join(f"L{n}: id={i} · {items[i]}" for n, i in enumerate(ids, 1))
    answers = []
    for k in (1, 2):
        try:
            answers.append(check_answer(ask(system, user), ids, allowed))
        except Exception as exc:            # 호출 장애·답 꼴 틀림 = 그날 판정 없음(사유 로그 · 기록 안 함)
            res.failed = f"{k}번째 호출 실패 — {exc.__class__.__name__}: {str(exc)[:120]}"
            log(f"  {tag} ⚠ {res.failed} · {len(items)}건 그날 판정 없음(다음 실행에서 다시)")
            return res
    a, b = answers
    for i in ids:
        if i in a and i in b and a[i][0] == b[i][0]:
            res.agreed[i] = a[i]
        elif i in a or i in b:
            res.differ[i] = f"AI 2번 답 다름({a.get(i, ('답 없음',))[0]} / {b.get(i, ('답 없음',))[0]})"
    log(f"  {tag} AI {len(ids)}건 — 2번 같음 {len(res.agreed)} · 다름(확인 필요) {len(res.differ)} · "
        f"답 없음 {len(ids) - len(res.agreed) - len(res.differ)}")
    return res


def openai_ask_from_store(log: Callable[[str], None] = print, tag: str = "[판정 AI]"):
    """앱 OpenAI 키(credstore '__openai__' · 앱 설정 탭이 저장)로 product_match_ai.openai_ask — 키 없으면 None."""
    from .credstore import CredStore
    from .product_match_ai import openai_ask
    try:
        key = CredStore().get_password("__openai__")
    except Exception as exc:
        log(f"  {tag} ⚠ OpenAI 키 읽기 실패 — {exc.__class__.__name__}")
        return None
    return openai_ask(key) if key else None


@dataclass
class Recall:
    """재현율 — 확정 판정을 기대값으로 규칙을 잼(D-501 ④ · 틀린 것 0 이 아니면 그 규칙 안 씀)."""
    same: int = 0
    diff: list = field(default_factory=list)          # [(키, 기대, 규칙값)]
    undecided: int = 0

    @property
    def total(self) -> int:
        return self.same + len(self.diff) + self.undecided

    def ok(self) -> bool:
        return not self.diff

    def line(self, name: str) -> str:
        return (f"{name}: 기대 {self.total} · 같음 {self.same} · 다름 {len(self.diff)} · 못 정함 {self.undecided}"
                f" → {'규칙 씀' if self.ok() else '규칙 안 씀(틀린 것 있음)'}")


def measure(expected: dict[str, Any], decide: Callable[[str], Any], same: Callable[[Any, Any], bool] | None = None) -> Recall:
    """expected {키: 확정값} 마다 decide(키) → 규칙값(None = 못 정함). same = 같음 비교(기본 ==)."""
    eq = same or (lambda e, r: e == r)
    rc = Recall()
    for k, exp in expected.items():
        got = decide(k)
        if got is None:
            rc.undecided += 1
        elif eq(exp, got):
            rc.same += 1
        else:
            rc.diff.append((k, exp, got))
    return rc
