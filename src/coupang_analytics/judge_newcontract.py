"""④ 신규계약자 짝 판정(D-501 · D-500 · T-234 단계 2) — 신규계약자현황 엑셀 행 → 계정 짝 · 계약일 출처 ②(`settlement_contract_start`).

- 확정 = `정산서\\입력\\신규계약자_계약일.json` '계정'(손 입력 · 읽기만 · 계정 단위로 확정 우선) · 근거 글의 '계약자 · 사업자' + 계약일 = 확정 짝 키.
- 엑셀 = 같은 입력 폴더 `신규계약자현황*.xlsx`(손 입력 · 선택 · 없으면 이 판정 없음 = 지금과 같음 · 2개 이상 = 안 읽고 사유).
- 규칙 = 계약자 이름 = 대표자 AND 사업자 이름 같음(법인 표시·띄어쓰기·하이픈 무시) 인 계정이 딱 하나 · 재현율 12-31 = 확정 33 중
  같음 25·다름 0(`research/t234/judge_recall.py` '신규계약자 짝') · 대표자만·사업자만 같음 = 규칙 아님(같은 이름 다른 사람 · AI).
  규칙 판정은 보관소에 안 씀(같은 입력 = 같은 결과).
- AI = 확정·규칙·보관소에 없는 행만 · 배치 꼴에서만(`statement_jobs_consignor.judge_newcontract`) · 답 = 계정ID 또는 '없음' ·
  2번 같을 때만 보관소 `판정_자동\\신규계약자_짝.json`(키 = 계약자|사업자|계약일) · 다름·실패 = 기록 안 함(다음 실행에서 다시).
- 결과 = 확정 json 에 없는 계정만 {계정ID: (가장 이른 계약일, 근거)}.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Callable

from coupang_analytics import judge_core as JC

TABLE = "신규계약자_짝"
TAG = "[판정 신규계약자]"
GLOB = "신규계약자현황*.xlsx"
SHEET = "신규계약"
NONE = "없음"
HEAD = ("계약자", "사업자", "계약일")
_CORP = re.compile(r"\(주\)|㈜|주식회사|\(유\)|유한회사|[\s\-_·]")
_FIXED = re.compile(r"계약자 (.+?) · 사업자 (.+?) ·")


@dataclass(frozen=True)
class Row:
    no: int          # 엑셀 행 번호(근거 글에만)
    person: str      # 계약자
    company: str     # 사업자
    day: str         # 계약일 'YYYY-MM-DD'

    @property
    def key(self) -> str:
        return f"{self.person}|{self.company}|{self.day}"


def norm(s) -> str:
    return _CORP.sub("", str(s or "")).lower()


def find_excel(inputs: Path, notes: list) -> Path | None:
    got = sorted(p for p in Path(inputs).glob(GLOB) if p.is_file() and not p.name.startswith("~$"))
    if len(got) > 1:
        notes.append(f"신규계약자현황 엑셀 {len(got)}개({', '.join(p.name for p in got)}) — 1개여야 함 · 행 짝 판정 안 함")
    return got[0] if len(got) == 1 else None


def _day(v) -> str:
    if isinstance(v, (datetime, date)):
        return v.strftime("%Y-%m-%d")
    s = str(v or "").strip()
    return s[:10] if re.fullmatch(r"\d{4}-\d{2}-\d{2}.*", s) else ""


def read_rows(path: Path, notes: list) -> list[Row]:
    """'신규계약' 시트 — 머리 줄(계약자·사업자·계약일) 아래 행 · 계약일이 날짜가 아닌 행 = 빼고 건수를 사유에."""
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    try:
        if SHEET not in wb.sheetnames:
            notes.append(f"{path.name} 에 '{SHEET}' 시트 없음 — 행 짝 판정 안 함")
            return []
        rows = list(wb[SHEET].iter_rows(values_only=True))
    finally:
        wb.close()
    for h, r in enumerate(rows):
        cells = [str(c or "").strip() for c in r]
        if all(x in cells for x in HEAD):
            ix = {x: cells.index(x) for x in HEAD}
            break
    else:
        notes.append(f"{path.name} '{SHEET}' 머리 줄(계약자·사업자·계약일) 없음 — 행 짝 판정 안 함")
        return []
    out, bad = [], 0
    for n, r in enumerate(rows[h + 1:], h + 2):
        person = str(r[ix["계약자"]] or "").strip() if len(r) > ix["계약자"] else ""
        if not person:
            continue
        d = _day(r[ix["계약일"]]) if len(r) > ix["계약일"] else ""
        if not d:
            bad += 1
            continue
        out.append(Row(n, person, str(r[ix["사업자"]] or "").strip(), d))
    if bad:
        notes.append(f"{path.name} 계약일이 날짜가 아닌 행 {bad}개 — 짝 판정에서 뺌")
    return out


def fixed_pairs(confirmed: dict) -> dict:
    """확정 json '계정' → {짝 키: 계정ID}(근거 글 '계약자 X · 사업자 Y ·' + 계약일 · 근거 꼴이 다른 줄 = 계정 단위 확정만)."""
    out = {}
    for aid, x in (confirmed or {}).items():
        m = _FIXED.search(str(x.get("근거") or ""))
        if m and x.get("계약일"):
            out[f"{m.group(1).strip()}|{m.group(2).strip()}|{str(x['계약일'])[:10]}"] = aid
    return out


def rule(row: Row, people: list[dict]) -> JC.Verdict | None:
    """대표자 = 계약자 AND 사업자 같음(정규화)인 계정이 딱 하나 → 그 계정(둘 이상·없음 = 못 정함)."""
    hits = sorted({p["계정ID"] for p in people
                   if str(p.get("대표자") or "").strip() == row.person and norm(p.get("사업자")) == norm(row.company) and p.get("계정ID")})
    if len(hits) != 1:
        return None
    return JC.Verdict(JC.RULE, hits[0], f"대표자·사업자 이름 같음({row.person} · {row.company})")


def question(r: Row) -> str:
    """AI 에 묻는 줄 = 근거 지문의 근거 글."""
    return f"계약자 '{r.person}' · 사업자 '{r.company}' · 계약일 {r.day}"


def verdicts(store: JC.JudgeStore, rows: list[Row], people: list[dict]) -> tuple[dict, list[Row]]:
    """({짝 키: Verdict}, AI 에 물을 행) — 확정 → 보관소(AI · 근거 지문이 지금 행과 같을 때만 · D-098 ①) → 규칙 순."""
    got, pending = {}, []
    for r in rows:
        v = (None if store.stale(r.key, question(r)) else store.get(r.key)) or rule(r, people)
        if v is None:
            pending.append(r)
        else:
            got[r.key] = v
    return got, pending


def system_text(people: list[dict]) -> str:
    cand = "\n".join(f"- {p['계정ID']}: 대표자 {p.get('대표자') or ''} · 사업자 {p.get('사업자') or ''}"
                     for p in sorted(people, key=lambda p: p["계정ID"]))
    return ("너는 셀독 신규 계약자 현황의 행을 쿠팡 판매자 계정에 짝짓는 담당이다. 줄마다 계약 한 건(계약자 이름 · 사업자 이름 · 계약일)이 있다. "
            "아래 계정 목록에서 그 계약자가 운영하는 계정ID 하나를 고른다 — 대표자 이름이 같고 사업자 이름이 같거나 같은 사업자로 볼 근거"
            "(오타·띄어쓰기·법인 표시 차이)가 있을 때만. 대표자 이름만 같고 사업자가 전혀 다르면 같은 사람이 다른 사업자로 계약했다는 근거가 "
            "이름 말고는 없으므로 reason 에 그 점을 적고 고른다. 맞는 계정이 없으면 '없음'.\n계정 목록:\n" + cand +
            '\nJSON 으로만 답한다: {"items":[{"id":"R1","verdict":"계정ID 또는 없음","reason":"근거 한 줄"}]}')


def judge(store: JC.JudgeStore, pending: list[Row], people: list[dict],
          make_ask: Callable[[], Callable[[str, str], dict] | None], log: Callable[[str], None] = print) -> dict:
    """pending 행을 AI 에 2번 물어 같은 답만 보관소에 → {짝 키: 계정ID 또는 '없음'}(이번에 정한 것)."""
    if not pending:
        log(f"  {TAG} 신규계약자현황 행 짝 판정 빈 곳 없음(보관소 AI {len(store.auto)})")
        return {}
    ids = {f"R{n}": r for n, r in enumerate(pending, 1)}
    items = {i: question(r) for i, r in ids.items()}
    stale = {r.key: items[i] for i, r in ids.items() if r.key in store.auto}
    allowed = {p["계정ID"] for p in people if p.get("계정ID")} | {NONE}
    res = JC.ask_twice(make_ask(), system_text(people), items, allowed, log, TAG)
    got = {}
    for i, (v, why) in res.agreed.items():
        r = ids[i]
        store.put(r.key, JC.Verdict(JC.AI, v, why), items[i])
        got[r.key] = v
        log(f"  {TAG} [AI] {r.no}행 {r.person} · {r.company} = {v} — {why}")
    for i, why in res.differ.items():
        r = ids[i]
        log(f"  {TAG} 확인 필요 {r.no}행 {r.person} · {r.company} — {why}(기록 안 함 · 그 행 = 짝 없음 · 다음 실행에서 다시)")
    JC.drop_stale(store, stale, log, TAG)
    store.save()
    return got


def account_dates(rows: list[Row], got: dict, confirmed: dict, src: str) -> dict:
    """확정 json 에 없는 계정만 {계정ID: (가장 이른 계약일, 근거)} — 규칙·AI 짝(값 '없음' 빼고)."""
    out: dict = {}
    for r in sorted(rows, key=lambda r: (r.day, r.no)):
        v = got.get(r.key)
        if v is None or v.value == NONE or v.value in confirmed or v.value in out:
            continue
        out[v.value] = (r.day, f"{src} '{SHEET}' {r.no}행 계약일 {r.day} · 계약자 {r.person} · 사업자 {r.company} · 행→계정 짝 = "
                               f"[{v.stage} · D-501] {v.why}")
    return out


@dataclass
class Loaded:
    store: JC.JudgeStore
    src: str                 # 엑셀 파일 이름(근거 글)
    rows: list
    got: dict                # {짝 키: Verdict}
    pending: list            # AI 에 물을 행


def load(inputs: Path, confirmed: dict, people: list[dict] | None, notes: list) -> Loaded | None:
    """엑셀·대응표 없음 = None(이 판정 없음 · 지금과 같음)."""
    path = find_excel(inputs, notes)
    if path is None or people is None:
        return None
    rows = read_rows(path, notes)
    store = JC.JudgeStore(inputs, TABLE, fixed_pairs(confirmed))
    got, pending = verdicts(store, rows, people)
    return Loaded(store, path.name, rows, got, pending)


def extra_dates(inputs: Path, confirmed: dict, people: list[dict] | None, notes: list) -> dict:
    """계약일 출처 ② 덧붙임(AI 안 부름) — 확정 json 에 없는 계정의 {계정ID: (계약일, 근거)} · 짝 못 정한 행 수 = 사유."""
    ld = load(inputs, confirmed, people, notes)
    if ld is None:
        return {}
    if ld.pending:
        notes.append(f"신규계약자현황 짝 못 정한 행 {len(ld.pending)}개({', '.join(f'{r.no}행' for r in ld.pending[:8])}"
                     f"{' …' if len(ld.pending) > 8 else ''}) — AI 판정 전(배치에서 물음) · 그 행 계약일 안 씀")
    return account_dates(ld.rows, ld.got, confirmed, ld.src)
