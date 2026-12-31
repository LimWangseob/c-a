"""셀독 계약 = 관리대장 기준(D-497) — 관리대장 셀독리스트 계약 블록 ↔ 셀독 계약 DB 문서 짝(D-501 '셀독 계약' · T-234 단계 3-가).

- 블록 = 관리대장 사본(`registry_snapshot` contracts · 실행마다 읽음 D-495) · 후보 = 그 계정 '대상' 계약
  (확정 판정표 '계약'이 이 계정 '대상'으로 둔 계약 + 계약자 이름 후보 중 확정 판정표에 없는 대상 유형 계약).
- 규칙(D-497 ⑥) = 후보 중 계약일·계약금이 둘 다 같은 계약이 딱 하나(다른 블록과 겹치지 않음) → 짝.
- 남는 블록(후보 있음) = AI(2번 같은 답만 · 계약 표시 C1.. | '확인 필요') · 못 정함·다름·실패 = '확인 필요'(D-497 ⑥ · 기록 안 함 · 다음 실행에서 다시).
- 후보 없음(계약 DB 에 그 계정 대상 계약 없음) = '확인 필요' 사유 줄(D-497 ⑥).
- 보관소 = `판정_자동\\셀독_계약.json`(키 = 계정ID|블록 지문 · 값 = 문서ID · 근거 지문 = 블록 + 후보 목록) — 규칙·AI 짝 모두 기록
  (위탁 단계의 계약일 ① D-472·계약 1장 D-473 과 셀독 정산서가 같은 '계약'을 읽음 · `settlement_seldoc_source.with_contracts`).
  확정 판정표에 있는 문서 = 확정 그대로(잠금 · 전역 D-088 · 합칠 때 건너뜀).
- 짝 된 계약의 품목 단가·수량 = 관리대장(D-497 ② · 계약서 품목이 여러 개여도) · 관리대장 품목에 단가·수량 값이 하나도 없으면 계약서 그대로
  (둘 다 없으면 결과 엑셀 입력 칸 D-502) · 계약금액 = 계약서(D-497 ③ · 관리대장 계약금은 짝짓기에만) · 관리대장 밖 계약 = 계약 DB 값(④).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from coupang_analytics import judge_core as JC
from coupang_analytics import settlement_seldoc_source as SS

TAG = "[판정 계약]"
SYSTEM = (
    "너는 위탁판매 정산에서 관리대장의 셀독 계약 한 건이 계약서 분석 DB 의 어느 계약서인지 판정한다. 결과는 계약별 정산서가 되므로 추측하지 않는다. "
    "[계약] 줄은 이 계정의 대상 계약서(C 번호 · 체결일~종료일 · 계약금액 · 유형 · 계약 품목 원문)다. "
    "줄마다 관리대장 계약(계약일·계약금·종료일·품목·비고 원문)과 같은 계약서를 고른다. 날짜는 서명일과 하루 이틀 다를 수 있고 계약금은 부가세 포함·제외로 다를 수 있다. "
    "품목·금액·날짜를 함께 보고 하나로 정해지지 않거나 근거가 없으면 '확인 필요'. verdict = 계약 번호(예: C1) | '확인 필요'. reason 에 근거 한 줄. "
    'JSON 으로만 답한다: {"items":[{"id":"B1","verdict":"C1|확인 필요","reason":"근거 한 줄"}]}'
)


@dataclass
class Pairs:
    """계정 하나의 짝 결과 — paired {문서ID: 블록} · unsure [(블록, 사유)](확인 필요 줄) · got {문서ID: 단계}(이번 실행 규칙·AI)."""
    paired: dict = field(default_factory=dict)
    unsure: list = field(default_factory=list)
    stage: dict = field(default_factory=dict)


def block_core(b: dict) -> str:
    """블록 원문(행 번호 뺌 = 줄이 옮겨져도 같은 블록) — 보관소 키 지문의 근거."""
    items = " ; ".join(f"{i['상품명']} 단가 {i['공급단가'] or '빈 칸'} 수량 {i['수량_글'] or '빈 칸'}" for i in b.get("품목") or [])
    return (f"계약일 {b.get('계약일') or '빈 칸'} · 계약금 {b.get('계약금') or '빈 칸'} · 종료 {b.get('계약종료일') or '빈 칸'} · "
            f"품목 {items or '(없음)'} · 비고 {b.get('비고') or '-'}")


def block_text(b: dict) -> str:
    return f"관리대장 {b.get('행')}행 " + block_core(b)


def key(aid: str, b: dict) -> str:
    return f"{aid}|{JC.fingerprint(block_core(b))}"


def contract_line(mark: str, c: SS.Contract) -> str:
    return (f"{mark}: 체결 {c.signed or '?'} ~ 종료 {c.end or '없음'} · 계약금액 {c.amount:,} · 유형 '{c.kind}' · 품목 "
            + (" ; ".join(str(i[0]) for i in c.items) or "(품목 없음)"))


def basis(b: dict, cands: list) -> str:
    """근거 지문의 근거 글 = 블록 원문 + 후보 계약 목록(바뀌면 다시 판정 · 전역 D-098 ①)."""
    return block_core(b) + " | " + JC.fingerprint("\n".join(contract_line(c.doc_id, c) for c in cands))


def store_for(seldoc: Path) -> JC.JudgeStore:
    """보관소 — 키(계정ID|블록 지문)는 확정 판정표 키(문서ID)와 겹치지 않음 · 확정 문서 잠금 = 합칠 때(`SS.with_contracts`)."""
    return JC.JudgeStore(seldoc, SS.CONTRACT_TABLE)


def candidates(aid: str, person: tuple, contracts: dict, fixed: dict, types: dict | None) -> list:
    """그 계정 '대상' 계약 = 확정 판정표가 이 계정 '대상'으로 둔 계약(DB 에 있는 것) + 이름 후보 중 확정 판정표에 없는 대상 유형 계약."""
    out = {d: contracts[d] for d, j in fixed.items() if j.get("계정ID") == aid and j.get("판정") == "대상" and d in contracts}
    for c in SS.candidates(contracts, person):
        if c.doc_id not in fixed and SS.target_kind(c, types) == "대상":
            out[c.doc_id] = c
    return sorted(out.values(), key=lambda c: (c.signed, c.doc_id))


def rule(b: dict, cands: list) -> tuple[str | None, str]:
    """(문서ID | None, 근거·못 정한 까닭) — 계약일·계약금 둘 다 같은 후보 딱 하나."""
    day, amt = b.get("계약일_값"), b.get("계약금_값")
    both = [c for c in cands if day and amt is not None and c.signed == day and c.amount == amt]
    if len(both) == 1:
        return both[0].doc_id, f"규칙 · 계약일 {day} · 계약금 {amt:,} 같음(후보 {len(cands)}건 중 하나)"
    one = [c for c in cands if (day and c.signed == day) or (amt is not None and c.amount == amt)]
    return None, f"계약일·계약금 둘 다 같은 후보 {len(both)}건 · 하나만 같은 후보 {len(one)}건(후보 {len(cands)}건)"


def pair_account(store: JC.JudgeStore, aid: str, blocks: list, cands: list, make_ask: Callable | None,
                 log: Callable[[str], None] = print) -> Pairs:
    """계정 하나 → Pairs · 보관소 기록(규칙·AI) · 지금 블록에 없는 이 계정 보관소 줄 = 지움(관리대장에서 바뀜·없어짐)."""
    out = Pairs()
    by_doc = {c.doc_id: c for c in cands}
    why_of = {key(aid, b): basis(b, cands) for b in blocks}
    rest: list = []
    ruled: dict = {}
    for b in blocks:
        if not cands:
            out.unsure.append((b, "계약 DB 에 이 계정 대상 계약 없음(계약 DB 갱신·계약 판정 필요)"))
            continue
        doc, why = rule(b, cands)
        if doc is not None:
            ruled.setdefault(doc, []).append((b, why))
        else:
            rest.append((b, why))
    for doc, bs in ruled.items():
        if len(bs) == 1:
            b, why = bs[0]
            store.put(key(aid, b), JC.Verdict(JC.RULE, doc, why), why_of[key(aid, b)])
            out.paired[doc], out.stage[doc] = b, JC.RULE
        else:
            rest += [(b, f"같은 계약서 {doc[:8]} 에 관리대장 블록 {len(bs)}개가 맞음") for b, _ in bs]
    asks: dict = {}
    for b, why in rest:
        k = key(aid, b)
        rec = store.auto.get(k)
        if rec and rec.get("단계") == JC.AI and not store.stale(k, why_of[k]) and rec["값"] in by_doc and rec["값"] not in out.paired:
            out.paired[rec["값"]], out.stage[rec["값"]] = b, JC.AI
        elif cands:
            asks[k] = (b, why)
    if asks and make_ask is not None:
        marks = {c.doc_id: f"C{n}" for n, c in enumerate(cands, 1)}
        back = {m: d for d, m in marks.items()}
        system = SYSTEM + "\n[계약]\n" + "\n".join(contract_line(marks[c.doc_id], c) for c in cands)
        ids = {f"B{n}": k for n, k in enumerate(asks, 1)}
        res = JC.ask_twice(make_ask(), system, {i: block_text(asks[k][0]) for i, k in ids.items()}, set(back) | {JC.CHECK}, log, TAG)
        for i, (v, why) in res.agreed.items():
            k = ids[i]
            if v in back and back[v] not in out.paired:
                store.put(k, JC.Verdict(JC.AI, back[v], why), why_of[k])
                out.paired[back[v]], out.stage[back[v]] = asks.pop(k)[0], JC.AI
                log(f"  {TAG} [AI] {aid} 관리대장 {out.paired[back[v]]['행']}행 = 계약 {back[v][:8]} — {why}")
            else:
                asks[k] = (asks[k][0], f"AI '{v}' {why}".strip())
        for i, why in res.differ.items():
            asks[ids[i]] = (asks[ids[i]][0], why)
        if res.failed:
            asks = {k: (b, f"{why} · AI 판정 못 함({res.failed})") for k, (b, why) in asks.items()}
    elif asks:
        asks = {k: (b, f"{why} · AI 끔") for k, (b, why) in asks.items()}
    out.unsure += list(asks.values())
    keep = {key(aid, b) for b in out.paired.values()}
    for k in [k for k in store.auto if k.startswith(aid + "|") and k not in keep]:
        store.drop(k)                                   # 관리대장에서 바뀐·없어진 블록 · 이번에 짝 못 한 블록 = 옛 짝 안 씀
    return out


def pair_all(seldoc: Path, reg: dict, people: dict, contracts: dict, fixed: dict, types: dict | None,
             make_ask: Callable | None, log: Callable[[str], None] = print) -> dict:
    """관리대장 계약 블록 전 계정 → {계정ID: Pairs} · 보관소 저장 · 대응표(people)에 없는 계정 = 이름 후보 없이 확정 판정표만."""
    store = store_for(seldoc)
    held: list = []

    def ask_once():
        if not held:
            held.append(make_ask())
        return held[0]
    out = {aid: pair_account(store, aid, blocks, candidates(aid, people.get(aid) or ("", ""), contracts, fixed, types),
                             ask_once if make_ask is not None else None, log)
           for aid, blocks in sorted(reg.items())}
    for k in [k for k in store.auto if k.split("|", 1)[0] not in reg]:
        store.drop(k)                                   # 관리대장에 계약 블록이 없어진 계정 = 옛 짝 안 씀
    store.save()
    for aid, p in out.items():
        for b, why in p.unsure:
            log(f"  {TAG} 확인 필요 {aid} 관리대장 {b['행']}행(계약일 {b['계약일_값'] or b['계약일'] or '빈 칸'} · 계약금 "
                f"{b['계약금'] or '빈 칸'}) — {why}")
    n_rule = sum(1 for p in out.values() for s in p.stage.values() if s == JC.RULE)
    n_ai = sum(1 for p in out.values() for s in p.stage.values() if s == JC.AI)
    n_un = sum(len(p.unsure) for p in out.values())
    log(f"  {TAG} 관리대장 계약 블록 {sum(len(b) for b in reg.values())}개({len(reg)}계정) — 짝 규칙 {n_rule} · AI {n_ai} · "
        f"확인 필요 {n_un}(D-497 ⑥)")
    return out


def registry_items(b: dict) -> list | None:
    """짝 된 블록 품목 → [(상품명, 단가|None, 수량|None)] · 단가·수량 값이 하나도 없으면 None(= 계약서 품목 그대로 · D-497 ②⑤ · D-502)."""
    items = [(i["상품명"], i["단가"], i["수량"]) for i in b.get("품목") or []]
    return items if any(p is not None or q is not None for _n, p, q in items) else None


def merged_types(seldoc: Path) -> dict:
    """계약유형 판정 = 확정 유형 판정표 + 보관소 AI(묻지 않음 · `judge_seldoc.judge_types` 가 셀독 단계에서 물음)."""
    from coupang_analytics import judge_seldoc as JS              # 순환 import 피함(셀독 판정 모듈이 셀독 입력 모듈을 import)
    fixed = SS.load_types(seldoc)
    store = JC.JudgeStore(seldoc, JS.TYPE_TABLE, fixed)
    return {**{k: {**v, "단계": JC.FIXED} for k, v in fixed.items()},
            **{k: {"판정": r["값"], "근거": r.get("근거", ""), "단계": r["단계"]} for k, r in store.auto.items()}}


def pair_inputs(seldoc: Path, ledger: Path, people_rows: list, make_ask: Callable | None, log: Callable[[str], None] = print) -> dict:
    """위탁 단계(정산서 읽기 전 · 배치·손 실행 같음 D-504) — 관리대장 사본 계약 블록 + 셀독 입력(확정 판정표·계약 DB·유형) → `pair_all`.
    people_rows = [{계정ID, 사업자, 대표자}](입력 대응표 + 관리대장 계정 · 계정마다 이름 전부를 이름 후보로)."""
    reg = json.loads(Path(ledger).read_text(encoding="utf-8")).get("contracts") or {}
    if not reg:
        log(f"  {TAG} 관리대장 사본에 셀독 계약 블록 없음 — 짝 안 함(보관소 그대로)")
        return {}
    dbs = sorted(p for p in Path(seldoc).glob(SS.DB_GLOB) if p.is_file())
    if len(dbs) != 1:
        raise SS.SeldocInputError(f"{seldoc} 계약 DB {len(dbs)}개(1개여야 함)")
    fixed = json.loads((Path(seldoc) / SS.JUDGE).read_text(encoding="utf-8")).get("계약") or {}
    people: dict = {}
    for r in people_rows:
        people.setdefault(str(r.get("계정ID") or ""), [])
        people[str(r.get("계정ID") or "")] += [str(r.get("사업자") or ""), str(r.get("대표자") or "")]
    return pair_all(Path(seldoc), reg, {a: tuple(dict.fromkeys(n for n in ns if n)) for a, ns in people.items() if a},
                    SS.load_contracts(dbs[0]), fixed, merged_types(Path(seldoc)), make_ask, log)


def stored_pairs(seldoc: Path, reg: dict) -> tuple[dict, list]:
    """셀독 단계 — 같은 관리대장 사본 블록의 보관소 짝(위탁 단계가 정함 · 다시 묻지 않음) → ({문서ID: (계정ID, 블록)}, [(계정ID, 짝 없는 블록)])."""
    store = store_for(seldoc)
    paired: dict = {}
    loose: list = []
    for aid, blocks in sorted(reg.items()):
        for b in blocks:
            rec = store.auto.get(key(aid, b))
            if rec and rec.get("값"):
                paired[rec["값"]] = (aid, b)
            else:
                loose.append((aid, b))
    return paired, loose
