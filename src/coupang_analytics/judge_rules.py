"""판정표 규칙(D-501 · T-234 단계 2) — 확정 판정표에 없는 것만 파이썬 규칙으로 정함(남는 것만 AI · `judge_core`).

규칙은 유형 낱말·요율·코드에 이미 있는 처리 규칙만 쓴다 — 계정·상품·금액 조건 금지(D-229·D-410).
판정표마다 확정 판정을 기대값으로 재현율을 재서(`tools/judge_recall.py`) 틀린 것이 0 인 규칙만 둔다(D-501 ④).
"""
from __future__ import annotations

from .judge_core import RULE, Verdict

# ① 본인차감(D-305 처리 판정표 · 감지 항목 = settlement_statement_account.WATCH_WING·WATCH_RG)
# 처리는 계정과 무관하게 코드가 이미 정함(D-312 ①② · D-300 ①) → 감지 항목 이름만으로 처리 판정.
OWN_KIND_ZERO, OWN_KIND_RAW, OWN_KIND_SELF = "±0", "원문 값 공제", "위탁자 본인 차감"
OWN_RULE = {
    "빠른정산 사용액": (OWN_KIND_ZERO, "처리 = 이미 당겨 받은 돈 ±0(공제 아님 · '빠른정산 계좌인출액'과 같은 항목 · D-312 ①)"),
    "채권추심": (OWN_KIND_RAW, "처리 = 원문 값 공제(D-300 ①) · 관리 몫 0"),
    "쿠팡 판매자 성장 대출": (OWN_KIND_SELF, "처리 = '위탁자 본인 차감 — 성장 대출' 줄 · 관리 몫 0(D-312 ②)"),
    "MCA 상환": (OWN_KIND_SELF, "처리 = '위탁자 본인 차감 — MCA 상환' 줄 · 관리 몫 0(D-312 ②)"),
    "체크카드 대금": (OWN_KIND_SELF, "처리 = '위탁자 본인 차감 — 체크카드 대금' 줄 · 관리 몫 0(D-312 ②)"),
}


def own_kind(text: str) -> str | None:
    """처리 판정 글 → 처리 종류(첫 절만 봄 · 재현율 비교용)."""
    head = str(text or "").split(". ")[0].split("원문 값 =")[0]
    for kind in (OWN_KIND_ZERO, OWN_KIND_SELF, OWN_KIND_RAW):
        if kind in head:
            return kind
    return None


def own_deduct(item: str) -> Verdict | None:
    """감지 항목 → 규칙 처리 판정(모르는 항목 = None · 감지 목록 밖은 코드가 처리 안 함)."""
    hit = OWN_RULE.get(item)
    return Verdict(RULE, hit[0], hit[1]) if hit else None


# ② 셀독 계약유형(유형 판정표 `셀독_계약유형_판정.json` = 확정 · 지금 낱말 규칙 `settlement_seldoc_source.contract_kind` 밖 유형만)
# 계약 DB 분류 칸(문서종류·계약유형(대))만 봄 — 계약서가 아닌 문서 · 판매 정산이 아닌 대분류 = 제외 · 그 밖 = 못 정함(→ AI).
# '유통·제휴·운영위탁'·'제품공급(일반 OEM·납품)' 은 관리대상 계약이 있는 대분류라 규칙으로 제외하지 않음(재현율 조사 12-31).
TYPE_NOT_SALES = ("주식·배당", "용역·콘텐츠·광고", "물품거래·증빙")
TYPE_TARGET, TYPE_OUT = "대상", "제외"


def contract_type(doc_kind: str, big: str) -> Verdict | None:
    """계약 DB '문서종류'·'계약유형(대)' → 규칙 유형 판정(제외만 · 못 정함 = None)."""
    d, b = str(doc_kind or "").strip(), str(big or "").strip()
    if d and "계약서" not in d:
        return Verdict(RULE, TYPE_OUT, f"문서종류 '{d}' = 계약서 아님(견적·명세·확인·부대합의 문서 · 정산서는 원계약으로)")
    if b in TYPE_NOT_SALES:
        return Verdict(RULE, TYPE_OUT, f"계약유형(대) '{b}' = 판매 정산 계약 아님")
    return None


def own_lines(judged: dict, watch: dict, where: str = "") -> tuple[list[str], list[str]]:
    """감지 금액 {항목: 원} → (확인 필요 줄, 규칙 판정 근거 줄). 확정 판정표(judged)에 있는 항목은 둘 다 아님."""
    check, notes = [], []
    for k, x in sorted(watch.items()):
        if not round(x) or k in judged:
            continue
        v = own_deduct(k)
        if v is None:
            check.append(f"확인 필요 — 처리 판정표에 없는 {k} {x:,.0f}원{where}(D-305)")
        else:
            notes.append(f"본인차감 처리 [{v.stage} · D-501] {k} {x:,.0f}원{where} — {v.why}")
    return check, notes
