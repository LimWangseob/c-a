"""셀독 정산서 입력 읽기 — 위탁정산서 결과 파일 · 계약서 분석 DB · 셀독 입력 폴더(사업자 대응표 + 계약·상품군 판정표). T-25 4단계.

- D-225 ① 쿠팡 판매·정산 숫자 = 위탁정산서 결과 파일에서만(따로 받거나 계산하지 않음) ② 계약 내용 = 계약서 분석 DB 값 그대로 ③ 없으면 없는 대로.
- 대상 계약 = DB '관리대상' 계약(D-398 · 유형 글자와 관계없음) + DB '계약유형(소)' 규칙(TARGET_TYPES·TARGET_WORDS 대상 · EXCLUDE_WORDS 제외 · 그 밖 = 규칙 밖 → 손 실행 중단·배치는 그 계약만 건너뜀) + 계약자↔계정 판정표(D-229 · AI 판정 · 근거 원문).
  후보 = 계약자 명칭·대표가 계정 사업자·대표자와 이름 글자로 같은 계약(같은 사람인지는 판정표가 정함).
- 판정표 없음·DB 없음 = SeldocInputError(시작 전 중단 · fallback 없음).
- 판정 없는 대상 계약·DB 에 없는 계약·규칙 밖 유형 = 그 계약만 Skip(`plan_isolated` · 배치 D-399) · `plan` = 하나라도 있으면 중단(손 실행).
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

import openpyxl

from coupang_analytics import judge_core as JC
from coupang_analytics import judge_rules as JR
from coupang_analytics.settlement_scope_judge import _norm
from coupang_analytics.settlement_statement_context import MAP_CSV
from coupang_analytics.settlement_statement_sheets import SHIP_LABEL

JUDGE = "셀독_계약상품군_판정.json"
DB_GLOB = "계약서_정밀분석_DB*.xlsx"     # 셀독 입력 폴더의 계약 DB 사본(정확히 1개 · 교체 = deploy/inputs_apply.ps1 옛 DB 보관)
TYPES = "셀독_계약유형_판정.json"         # 규칙 밖 계약유형 확정 판정(소유자 11-24 '제안대로 확정' · {"유형": {원문: {"판정","근거"}}})
TYPE_VERDICTS = ("대상", "제외", "확인 필요")
INVEST = "투자형"                        # 판정표 계약 줄 '양식' — 카드 = 약정 지급·지급 완료·남은 지급(소유자 11-24)
TARGET_TYPES = ("셀독 상품공급 OEM", "보냉백 OEM 생산공급")        # 준비 문서 3절 규칙 — 대상
TARGET_WORDS = ("제로셀",)                                          # D-397 ①(D-206 ③) 제로셀 계약 = 대상(제외 낱말보다 먼저)
EXCLUDE_WORDS = ("제로리스크", "투자", "위임")                       # 같은 규칙 — 제외
RULE_OUT_WAIT = "규칙 밖 유형 확정"                                  # 규칙 밖 유형 = 소유자 결정 대기 항목 이름(보고용)
G_LABEL, EXTRA_PREFIX, HOLD_LABEL = "G 최종 지급액", "쿠팡 별도 보상 — ", "입금 보류"
BOOK_LABELS = (G_LABEL, EXTRA_PREFIX, "입금 ", "월별 판매", "상품별 판매", "계산 근거", "판매 기간", "쿠팡 계정")


class SeldocInputError(Exception):
    """입력이 모자라거나 맞지 않음 — 셀독 정산서를 만들지 않는다(시작 전 중단)."""


class ProductError(SeldocInputError):
    """관리 상품 → 계약 배정이 안 되는 상품들 — items = [(등록상품ID, 사유, 상품명|None, 금액|None)](확인 필요 목록에 상품 단위로)."""

    def __init__(self, msg: str, items: list):
        super().__init__(msg)
        self.items = items


def _int(v) -> int:
    return round(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0


# ── 규칙 ──
def contract_kind(kind: str) -> str:
    """'대상' | '제외' | '규칙 밖'."""
    k = str(kind or "").strip()
    if k in TARGET_TYPES or any(w in k for w in TARGET_WORDS):
        return "대상"
    return "제외" if any(w in k for w in EXCLUDE_WORDS) else "규칙 밖"


def target_kind(c: "Contract", types: dict | None = None) -> str:
    """DB '관리대상'(신규셀독 관리대상 계약) = 유형 글자와 관계없이 '대상'(D-398 · 소유자 '53건 전부') · 그 밖 = contract_kind ·
    규칙 밖 = D-501 층 순서: 유형 판정표 확정('대상'|'제외'|'확인 필요') → DB 분류 규칙(`judge_rules.contract_type`) →
    AI 판정(types 줄 '단계' = AI · `statement_jobs_seldoc.judge_types_for` 가 합침) · 다 없으면 '규칙 밖'."""
    if c.managed:
        return "대상"
    kind = contract_kind(c.kind)
    if kind != "규칙 밖":
        return kind
    got = (types or {}).get(str(c.kind).strip())
    if got and got.get("단계", JC.FIXED) == JC.FIXED:
        return got["판정"]
    rule = JR.contract_type(c.doc_kind, c.big)
    if rule is not None:
        return rule.value
    return got["판정"] if got else kind


def goal_total(amount: int, profit: int | None) -> int:
    """목표 정산 총액 = 계약금액 + 목표수익금(빈 칸 = 0 · D-221 ①·D-225 ③)."""
    return amount + (profit or 0)


def reach(result: int, amount: int, profit: int | None) -> float:
    """목표 도달율 = 정산 기준 실적 ÷ (계약금액 + 목표수익금) (D-221 ①)."""
    total = goal_total(amount, profit)
    return result / total if total else 0.0


ENDED, LIVE = "종료", "진행 중"


def state(c: "Contract", basis: str) -> str:
    """계약 상태(D-492 ②) = 계약종료일이 기준일 앞이면 '종료' · 종료일 없음·같은 날·뒤 = '진행 중'."""
    return ENDED if c.end and c.end < basis else LIVE


# ── 계약서 분석 DB ──
@dataclass
class Contract:
    doc_id: str
    kind: str
    signed: str
    end: str
    amount: int
    profit: int | None
    rate: float | None
    title: str
    party: str
    rep: str
    company: str
    items: list = field(default_factory=list)       # [(품목명(원문), 단가|None, 수량|None)]
    managed: bool = False                           # DB '관리대상' 칸 = '관리대상'(D-398)
    doc_kind: str = ""                              # DB '문서종류'(계약유형 규칙 D-501)
    big: str = ""                                   # DB '계약유형(대)'(계약유형 규칙 D-501)
    pay: str = ""                                   # DB '지급 구조'(계약유형 AI 질문 글)
    basis: str = ""                                 # DB '수익 산정 방법(계약서 조항 요약, T-3)'(계약유형 AI 질문 글)
    amount_set: bool = True                         # DB '계약금액(원금)'에 숫자 있음 — 빈 계약 = 계약금액 칸이 품목 합계 수식(D-502)


def _num_or_none(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _rows(ws) -> tuple[dict, list]:
    it = ws.iter_rows(values_only=True)
    return {str(c): k for k, c in enumerate(next(it)) if c is not None}, list(it)


def load_contracts(db: Path) -> dict:
    """DB '계약 통합'·'품목' → {문서ID: Contract} (읽기만 · 문서ID 는 글자 전체가 같아야 같은 계약)."""
    wb = openpyxl.load_workbook(db, read_only=True, data_only=True)
    h, rows = _rows(wb["계약 통합"])
    ih, irows = _rows(wb["품목"])
    wb.close()
    if "관리대상" not in h:
        raise SeldocInputError(f"시작 전 중단 — {db.name} '계약 통합'에 '관리대상' 칸 없음(전수 DB v6 이상 · D-398)")
    out: dict = {}
    for r in rows:
        def g(k: str):
            return r[h[k]] if k in h else None
        doc = str(g("문서ID(누르면 원문 PDF)") or "")
        if doc:
            out[doc] = Contract(doc, str(g("계약유형(소)") or ""), str(g("계약일(서명일)") or "")[:10], str(g("계약종료일") or "")[:10],
                                _int(g("계약금액(원금)")), _num_or_none(g("수익금")), _num_or_none(g("수익률(%)")),
                                str(g("문서제목(원문)") or ""), str(g("계약자 명칭") or ""), str(g("계약자 대표") or ""), str(g("회사측 명칭") or ""),
                                managed=str(g("관리대상") or "").strip() == "관리대상", doc_kind=str(g("문서종류") or ""),
                                big=str(g("계약유형(대)") or ""), pay=str(g("지급 구조") or ""),
                                basis=str(g("수익 산정 방법(계약서 조항 요약, T-3)") or ""),
                                amount_set=_num_or_none(g("계약금액(원금)")) is not None)
    for r in irows:
        c = out.get(str(r[ih["문서ID"]] or ""))
        if c is not None:
            c.items.append((str(r[ih["품목명(원문)"]] or ""), _num_or_none(r[ih["단가"]]), _num_or_none(r[ih["수량"]])))
    return out


# ── 셀독 입력 폴더 ──
def load_people(inputs: Path, path: Path | None = None) -> dict:
    """사업자_대응표.csv → {계정ID: (사업자, 대표자)} · path = 그 파일(배치 = 같은 배치 위탁 단계가 쓴 대응표 · T-231) · 없음 = 셀독 입력 폴더 것(손 실행)."""
    p = Path(path) if path is not None else inputs / MAP_CSV
    if not p.is_file():
        raise SeldocInputError(f"시작 전 중단 — {p} 없음")
    with open(p, encoding="utf-8-sig", newline="") as f:
        return {r["계정ID"].strip(): (r["사업자"].strip(), r["대표자"].strip()) for r in csv.DictReader(f) if r.get("계정ID")}


def load_judge(inputs: Path) -> dict:
    """판정표 → '상품' = 확정 + 보관소 규칙·AI 판정(`with_products` · D-501 ⑦)."""
    p = inputs / JUDGE
    if not p.is_file():
        raise SeldocInputError(f"시작 전 중단 — 판정표 {p} 없음")
    j = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(j.get("계약"), dict):
        raise SeldocInputError(f"시작 전 중단 — 판정표 {p} 에 '계약' 없음")
    return with_contracts(inputs, with_products(inputs, j))


# ── 셀독 계약 ↔ 관리대장 계약 블록 짝 보관소(D-497 · D-501 · 판정 = `judge_seldoc_contracts`) ──
CONTRACT_TABLE = "셀독_계약"


def with_contracts(inputs: Path, judge: dict) -> dict:
    """판정표 복사본 — '계약' = 확정 + 보관소 관리대장 짝(값 = 문서ID → 그 계정 '대상' · 줄마다 '단계') · 확정에 있는 문서 = 확정 그대로(잠금).
    보관소 없음 = 판정표 그대로."""
    store = JC.JudgeStore(inputs, CONTRACT_TABLE)
    fixed = judge.get("계약") or {}
    add = {rec["값"]: {"계정ID": k.split("|", 1)[0], "판정": "대상", "단계": rec["단계"], "근거": f"[{rec['단계']} · D-497] {rec.get('근거', '')}"}
           for k, rec in store.auto.items() if rec.get("값") and rec["값"] not in fixed}
    return {**judge, "계약": {**fixed, **add}} if add else judge


# ── ⑦ 상품 → 계약 판정 보관소(D-501 · 확정 = 판정표 '상품' · 규칙·AI = `판정_자동\\셀독_상품군.json` · 판정 = `judge_seldoc_products`) ──
PRODUCT_TABLE = "셀독_상품군"


def product_key(aid: str, pid: str) -> str:
    return f"{aid}|{pid}"


def product_store(inputs: Path, products: dict) -> JC.JudgeStore:
    """보관소 — 확정 판정표 '상품' 키(계정ID|등록상품ID · 판정 '확인 필요'·'제외' 포함)는 잠금(확정 값 안 바뀜 · 전역 D-088)."""
    fixed = {product_key(aid, pid): (e.get("문서ID") or e.get("판정") or "") for aid, ps in products.items() for pid, e in ps.items()}
    return JC.JudgeStore(inputs, PRODUCT_TABLE, fixed)


def with_products(inputs: Path, judge: dict) -> dict:
    """판정표 복사본 — '상품' = 확정 + 보관소 계약 배정(줄마다 '단계' · 근거 머리에 [단계 · D-501]) · 보관소 없음 = 판정표 그대로."""
    products = judge.get("상품") or {}
    store = product_store(inputs, products)
    if not store.auto:
        return judge
    out = {aid: dict(ps) for aid, ps in products.items()}
    for k, rec in store.auto.items():
        aid, pid = k.split("|", 1)
        out.setdefault(aid, {})[pid] = {"문서ID": rec["값"], "상품명": None, "단계": rec["단계"],
                                        "근거": f"[{rec['단계']} · D-501] {rec.get('근거', '')}"}
    return {**judge, "상품": out}


def load_types(inputs: Path) -> dict:
    """유형 판정표 → {계약유형 원문: {"판정", "근거"}} · 파일 없음 = {}(규칙 밖 유형은 그대로 '규칙 밖' = 그 계약만 건너뜀) · 모양 틀림 = 중단."""
    p = inputs / TYPES
    if not p.is_file():
        return {}
    t = json.loads(p.read_text(encoding="utf-8")).get("유형")
    if not isinstance(t, dict) or any(not isinstance(v, dict) or v.get("판정") not in TYPE_VERDICTS for v in t.values()):
        raise SeldocInputError(f"시작 전 중단 — 유형 판정표 {p} 모양이 다름('유형' → 원문: {{'판정': {'|'.join(TYPE_VERDICTS)}}})")
    return {str(k).strip(): v for k, v in t.items()}


@dataclass
class Job:
    aid: str
    contract: Contract
    split: bool              # 계정의 대상 계약이 여럿 = 상품군 정산서(D-155)
    people: tuple            # (사업자, 대표자)
    note: str = ""           # 판정표 계약 줄 '비고'(정산서 계약 내용에 한 줄 · 예: 상계 관계)
    form: str = ""           # 판정표 계약 줄 '양식'(INVEST = 투자형 카드)
    paid: int | None = None  # 판정표 계약 줄 '지급완료'(투자형 · 근거 원문과 함께)
    left_check: str = ""     # 판정표 계약 줄 '남은지급확인'(투자형 · 약정−지급 차이 근거 없음 = 정산서 안 만듦 · 확인 필요 탭 · 금액 안 지어냄)


def candidates(contracts: dict, people: tuple) -> list:
    keys = {_norm(x) for x in people if _norm(x)}
    return [c for c in contracts.values() if keys & ({_norm(c.party), _norm(c.rep)} - {""})]


@dataclass
class Skip:
    """계약(또는 계정) 하나를 만들지 않는 사유 — 배치는 이것만 건너뛰고 나머지를 만든다(D-399 · 계약별 격리).
    blocking = 예전 '시작 전 중단' 사유(손 실행 strict 는 하나라도 있으면 중단) · held = 계정 계약 수를 모르게 하는 미확정 계약
    (그 계정의 나머지 계약은 상품군 정산서로만 만든다 — 계정 전체 정산서를 한 계약에 몰아 쓰지 않음) · wait = 판정표의 '결정대기'."""
    aid: str
    doc: str
    reason: str
    blocking: bool = True
    held: bool = False
    wait: str = ""
    unsure: bool = False      # 판정표·유형 판정표의 '확인 필요'(운용자 확인 목록 kind = 확인 필요)


def _candidate(aid: str, c: Contract, judged: dict, picked: list, skips: list, types: dict) -> bool:
    """이름 후보 하나 — 규칙 밖 = Skip(held) · 대상 유형 = 판정표대로 · 처리한 후보면 True(판정표 쪽에서 다시 안 봄)."""
    kind = target_kind(c, types)
    if kind == "규칙 밖":
        skips.append(Skip(aid, c.doc_id, f"{aid} 후보 계약 {c.doc_id} 유형 '{c.kind}' = 대상 규칙 밖", held=True, wait=RULE_OUT_WAIT))
        return True
    if kind == "확인 필요":
        skips.append(Skip(aid, c.doc_id, f"{aid} 후보 계약 {c.doc_id} 유형 '{c.kind}' = 유형 판정표 '확인 필요'", held=True, unsure=True))
        return True
    if kind != "대상":
        return False                                    # 제외 유형 후보를 판정표가 '대상'으로 두면 판정표 쪽에서 '대상 유형 아님'
    j = judged.get(c.doc_id)
    if j is None:
        skips.append(Skip(aid, c.doc_id, f"{aid} 대상 계약 {c.doc_id}({c.signed} {c.kind}) 판정 없음", held=True))
    elif j.get("계정ID") == aid and j.get("판정") == "대상":
        picked.append(c)
    elif j.get("계정ID") == aid and j.get("판정") == "확인 필요":
        skips.append(_unsure(aid, c.doc_id, j))
    return True


def _judged(aid: str, doc: str, j: dict, contracts: dict, picked: list, skips: list, types: dict) -> None:
    """판정표가 이 계정으로 둔 계약(이름 후보 밖) — 결정 대기 = Skip · DB 에 없음·대상 유형 아님 = Skip(held)."""
    if j.get("판정") == "확인 필요" and j.get("결정대기"):
        skips.append(_unsure(aid, doc, j))
    elif j.get("판정") != "대상":
        return
    elif doc not in contracts:
        skips.append(Skip(aid, doc, f"{aid} 판정표 계약 {doc} 계약 못 찾음(DB 에 없음)", held=True))
    elif target_kind(contracts[doc], types) != "대상":
        skips.append(Skip(aid, doc, f"{aid} 판정표 계약 {doc} 유형 '{contracts[doc].kind}' = 대상 유형 아님", held=True))
    else:
        picked.append(contracts[doc])


def _account_plan(aid: str, people: tuple, contracts: dict, judged: dict, types: dict | None = None) -> tuple[list, list]:
    """한 계정 → ([대상 Contract], [Skip]). 후보(이름 같음) 중 규칙 '대상' + 판정표 '이 계정·대상' + 판정표가 이 계정 대상으로 둔 계약."""
    picked: list = []
    skips: list = []
    types = types or {}
    seen = {c.doc_id for c in candidates(contracts, people) if _candidate(aid, c, judged, picked, skips, types)}
    for doc, j in judged.items():
        if j.get("계정ID") == aid and doc not in seen:
            _judged(aid, doc, j, contracts, picked, skips, types)
    if not picked and not any(s.held for s in skips):
        skips.append(Skip(aid, "", f"{aid} 대상 계약 없음"))
    return sorted(picked, key=lambda c: (c.signed, c.doc_id)), skips


def _unsure(aid: str, doc: str, j: dict) -> Skip:
    """판정표 '확인 필요' — '결정대기'(소유자 결정 대기 항목)가 있으면 이 계정 계약으로 보고 계약 수에 셈(held) · 없으면 알림만(예전처럼 뺌)."""
    wait = str(j.get("결정대기") or "")
    if wait:
        return Skip(aid, doc, f"{aid} 계약 {doc} 판정표 '확인 필요'", held=True, wait=wait, unsure=True)
    return Skip(aid, doc, f"{aid} 계약 {doc} 판정표 '확인 필요' — {j.get('근거') or ''}".rstrip(" —"), blocking=False)


def plan_isolated(people: dict, contracts: dict, judge: dict, aids: list) -> tuple[list, list]:
    """계정마다 대상 계약 → ([Job], [Skip]) — 문제 있는 계약만 Skip(중단 없음 · D-399). 미확정 계약(held)이 있는 계정 = 계약 여럿으로 봄."""
    jobs, skips = [], []
    for aid in aids:
        if aid not in people:
            skips.append(Skip(aid, "", f"{aid} 가 사업자 대응표에 없음(셀독 대상 계약을 못 가림)", unsure=True))   # 사유 없이 안 빠지게(T-231)
            continue
        picked, sk = _account_plan(aid, people[aid], contracts, judge["계약"], judge.get("유형"))
        skips += sk
        split = len(picked) + sum(1 for s in sk if s.held) > 1
        jobs += [_job(aid, c, split, people[aid], judge["계약"].get(c.doc_id) or {}) for c in picked]
    return jobs, skips


def _job(aid: str, c: Contract, split: bool, people: tuple, j: dict) -> Job:
    paid = j.get("지급완료")
    return Job(aid, c, split, people, str(j.get("비고") or ""), str(j.get("양식") or ""),
               round(paid) if isinstance(paid, (int, float)) and not isinstance(paid, bool) else None, str(j.get("남은지급확인") or "").strip())


def plan(people: dict, contracts: dict, judge: dict, aids: list) -> list:
    """계정마다 대상 계약 → [Job] (계정 순서 · 계약일 순) · 막는 사유가 하나라도 있으면 SeldocInputError(손 실행 strict)."""
    jobs, skips = plan_isolated(people, contracts, judge, aids)
    first = next((s for s in skips if s.blocking), None)
    if first is not None:
        raise SeldocInputError(f"시작 전 중단 — {first.reason}")
    return jobs


def auto_accounts(people: dict, contracts: dict, judge: dict) -> list:
    """계정을 주지 않은 배치 = 대응표 계정 중 판정표에 계약이 있거나 이름 후보에 대상·규칙 밖 계약이 있는 계정
    + 판정표가 '대상'으로 둔 대응표 밖 계정(→ '대응표에 없음'으로 보고)."""
    judged = judge["계약"]
    owners = {j.get("계정ID") for j in judged.values()}
    out = [aid for aid in people
           if aid in owners or any(target_kind(c, judge.get("유형")) != "제외" for c in candidates(contracts, people[aid]))]
    out += sorted({str(j["계정ID"]) for j in judged.values() if j.get("판정") == "대상" and j.get("계정ID") and j["계정ID"] not in people})
    return out


# ── 위탁정산서 결과 파일 ──
@dataclass
class Perf:
    label: str               # 사업자 (대표 …)
    aid: str
    period: str              # 판매 기간(첫 줄)
    done: int                # 입금 완료
    due: int                 # 입금 예정(보류 뺀 값)
    hold: int                # 보류
    total: int               # G 최종 지급액
    extras: list             # [(보상 내용, 원)] — 쿠팡 별도 보상
    months: list             # [(판매 월, 판매금액, 상태)]
    products: list           # [(상품명, 수량, 판매금액)] — 정산 끝난 판매 · 같은 상품명 합침 · 배송비 줄 뺌

    @property
    def result(self) -> int:
        """정산 기준 실적 = 입금 완료 + 입금 예정 + 보류 + 보상(D-152 ⑥ · D-224)."""
        return self.done + self.due + self.hold + sum(x for _, x in self.extras)

    @property
    def sales(self) -> int:
        return sum(m[1] for m in self.months)

    @property
    def qty(self) -> int:
        return sum(p[1] for p in self.products)


def _table(ws) -> list:
    """표 시트(머리 4행) → 5행부터 '합계' 앞까지."""
    out = []
    for r in ws.iter_rows(min_row=5, values_only=True):
        if r[0] in (None, "합계"):
            break
        out.append(r)
    return out


def _head(ws) -> tuple[dict, list, tuple]:
    info, extras, g = {}, [], None
    for r in ws.iter_rows(min_col=2, max_col=5, values_only=True):
        k = str(r[0] or "")
        if k in ("사업자", "쿠팡 계정", "판매 기간") and k not in info:
            info[k] = str(r[1] or "")
        elif k == G_LABEL and isinstance(r[1], (int, float)):
            g = (_int(r[1]), _int(r[2]), _int(r[3]))
        elif k.startswith(EXTRA_PREFIX):
            extras.append((k[len(EXTRA_PREFIX):], _int(r[1])))
    if g is None or len(info) < 3:
        raise SeldocInputError(f"위탁정산서 모양이 다름 — '{G_LABEL}' 줄 또는 사업자·쿠팡 계정·판매 기간 칸 없음")
    return info, extras, g


def _products(ws) -> list:
    acc: dict = {}
    for name, q, amt, *_ in _table(ws):
        if name != SHIP_LABEL:
            e = acc.setdefault(str(name), [0, 0])
            e[0] += _int(q)
            e[1] += _int(amt)
    return sorted(((n, q, a) for n, (q, a) in acc.items()), key=lambda x: -x[2])


def read_statement(path: Path) -> Perf:
    """위탁정산서 결과 파일 → Perf. G 줄의 칸 합 ≠ G 이면 SeldocInputError."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        info, extras, (done, due_hold, total) = _head(wb["정산서"])
        hold = next((_int(r[3]) for r in wb["계산 근거"].iter_rows(min_row=5, values_only=True) if r[0] == HOLD_LABEL), None)
        months = [(str(r[0]), _int(r[1]), str(r[3] or "").split("(")[0]) for r in _table(wb["월별 판매"])]
        products = _products(wb["상품별 판매"])
    finally:
        wb.close()
    if done + due_hold != total:
        raise SeldocInputError(f"{path.name}: G 입금 완료 {done:,} + 입금 예정 {due_hold:,} ≠ G {total:,}")
    if hold is None:
        raise SeldocInputError(f"{path.name}: '계산 근거' 시트에 '{HOLD_LABEL}' 줄 없음")
    return Perf(info["사업자"], info["쿠팡 계정"], info["판매 기간"].split("\n")[0].strip(), done, due_hold - hold, hold, total,
                extras, months, products)
