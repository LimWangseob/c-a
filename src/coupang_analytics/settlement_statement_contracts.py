"""위탁정산서 계약 1장(D-473 · 소유자 2026-12-23 21:51 "정산서도 계약서별로 해야함, 계약이 2건이면 2개가 생성되어야 함. 위탁정산서도 계약 기준임." ·
22:29 "옛 계약 실적 0 그대로, 미배정 상품은 따로 1장, 공제는 계약일 기준" · 22:41 "미배정 정산서는 내부용으로 해줘").

- 계약서 = 판정표(`셀독_계약상품군_판정.json` '계약')가 그 계정 '대상'으로 둔 계약 전부(`settlement_contract_start.Start.docs` · D-472 와 같은 목록).
- 계약 0건(계약일 ② 신규계약자현황·③ 없음) = 계정 1장 그대로(D-471·D-472 금액).
- 계약 1건 = 계정 관리 상품 전부가 그 계약(셀독 정산서가 예전부터 계정 1장을 그 계약 숫자로 읽음) → 계정 1장 계산을 그 계약 파일 이름으로.
- 계약 2건 이상 = 계약마다 `settlement_seldoc_groups.ContractAccount`(그 계약 상품만 · 그 계약 체결일 기준) + 계약 미배정 상품 = 내부용 1장
  (구글시트·위탁자·계약자에게 안 나감 · D-445 ①) · 판정 없음·관리대장에 없음·결정 대기 상품도 미배정 장으로(위탁정산서는 막지 않음 ·
  그 계정 셀독 정산서는 셀독 단계가 막음 = `blocks`) · 쿠팡 별도 보상(상품 구분 없음) = 입금일 달 윙 상품 정산금 비율로 계약 장·미배정 장에 나눔
  (D-475 · 소유자 12-24 07:31 · `settlement_contract_share`) · 그 달 비율로 못 나눔 = 어느 장에도 안 넣고 확인 필요 줄.
- 파일 = `정산서_{계정ID}_계약_{문서ID}.xlsx`(셀독 정산서가 이 이름으로 읽음 · D-225 ①) · 미배정 = `정산서_{계정ID}_계약미배정.xlsx`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from coupang_analytics import settlement_contract_share as CSH
from coupang_analytics import settlement_contract_start as CS
from coupang_analytics import settlement_seldoc_groups as G
from coupang_analytics import settlement_statement_account as AC
from coupang_analytics import settlement_statement_source as SRC
from coupang_analytics.match_anchor import LEDGER_AMOUNT_FILE
from coupang_analytics.settlement_statement_deduct import Account

INNER = "계약미배정(내부용)"          # 전체 엑셀 '계약' 칸 · 미배정 장(내부용)


@dataclass
class Sheets:
    """계정 하나의 계약 장 — sheets = [(문서ID, 결과)] · inner = 미배정 장 결과 | None · issues = 확인 필요 줄 · blocks = 셀독 정산서를 막는 상품."""
    sheets: list = field(default_factory=list)
    inner: dict | None = None
    issues: list = field(default_factory=list)       # (계정ID, 문서ID, 등록상품ID, 사유, 상품명, 금액)
    blocks: list = field(default_factory=list)       # (등록상품ID, 사유, 상품명, 금액)


def docs_of(ctx, aid: str) -> list:
    """그 계정 판정표 대상 계약(체결일 순 · 날짜 없음 = 끝) · 계약 종료 계정(D-427) = 없음(계정 1장 '정산서 없음' 그대로)."""
    d = CS.of(ctx, aid).docs or {}
    if not d or AC.ended(ctx, aid):
        return []
    return sorted(d, key=lambda doc: (d[doc] or "9999", doc))


def _amounts(ctx) -> dict | None:
    """관리대장 블록 계약금(`_대장계약금.json` · D-447) — 실행마다 한 번 읽음 · 없음 = None(계정마다 로그)."""
    if not hasattr(ctx, "_ledger_amounts"):
        args = getattr(ctx, "args", None)
        ctx._ledger_amounts = G._store(getattr(args, "managed_output", None), LEDGER_AMOUNT_FILE)
    return ctx._ledger_amounts


def plan(ctx, acct: str, docs: list, issues: list, blocks: list, on_log=print) -> tuple:
    """계약 2건 이상 계정 → `G.contract_plan` (계정 1장, [(문서ID, ContractAccount)], 미배정, 제외) · 막지 않는 판정표 줄 = issues."""
    aid = SRC.aid_of(acct)
    cs = CS.of(ctx, aid)
    amounts = _amounts(ctx)
    notes: list = []
    got = G.contract_plan(ctx, acct, docs, dict(cs.prods or {}), (ctx.inv or {}).get(aid) or {}, (), notes, on_log,
                          (getattr(ctx, "pid_store", None) or {}).get(aid),
                          (None if amounts is None else amounts.get(aid) or {}, dict(cs.amounts or {})), blocks)
    issues += [(aid, "", pid, why, name, amt) for pid, why, name, amt in notes]
    share = got[1][0][1].g_share
    for x in got[0].extra_rows():                   # 계정 1장 = 그 계정 별도 보상 전부 → 장마다 몫(D-475) · 못 나눈 달 = 확인 필요
        ym, what = str(x.get("일자"))[:7], f"쿠팡 별도 보상 {x.get('일자')} {x.get('내용') or ''} {x.get('금액', 0):,}"
        part = share.split(int(x.get("금액") or 0), ym)
        if part is None:
            issues.append((aid, "", "", f"{what} = 계약 {len(docs)}건 계정 — 어느 장에도 안 넣음({share.why_not(ym)} · 확인 필요 D-475)",
                           None, x.get("금액")))
        else:
            on_log(f"{aid} {what} → " + " · ".join(f"{str(k)[:8]} {v:,}" for k, v in part.items()) + f"({CSH.RULE})")
    return got


def sheets(ctx, acct: str, on_log=print) -> Sheets:
    """계정 하나 → 계약 장(계산만 · 파일은 `write`) · 계약 0건 = 빈 sheets(호출부가 계정 1장)."""
    aid = SRC.aid_of(acct)
    docs = docs_of(ctx, aid)
    out = Sheets()
    if len(docs) == 1:
        out.sheets.append((docs[0], {**Account(ctx, acct).run(), "contract": docs[0]}))
    elif docs:
        base, accs, loose, excluded = plan(ctx, acct, docs, out.issues, out.blocks, on_log)
        out.sheets = [(doc, G.run_checked(g)) for doc, g in accs]
        out.inner = G.run_checked(loose) if loose is not None else None
        out_g = round(excluded.run()["pay_m"]) if excluded is not None else 0
        G.sum_log(base, [round(a["pay_m"]) for _d, a in out.sheets],
                  (0, len(loose.g_pids) if loose else 0, round(out.inner["pay_m"]) if out.inner else 0, out_g), on_log)
    return out


def month_accounts(ctx, acct: str, on_log=print) -> list:
    """새 월 형식(구글시트) 계산 객체 → [(문서ID, 안 돌린 계산 객체 | None)] — None = 계정 1장(계약 0건 = [("", None)] · 1건 = [(문서ID, None)]) ·
    2건 이상 = 계약마다 ContractAccount(미배정 장 = 내부용 → 월 형식 안 만듦 · 확인 필요 줄은 엑셀 단계가 이미 올림)."""
    aid = SRC.aid_of(acct)
    docs = docs_of(ctx, aid)
    if len(docs) <= 1:
        return [(docs[0] if docs else "", None)]
    return plan(ctx, acct, docs, [], [], on_log)[1]


def dest(root: Path, aid: str, doc: str, own: bool) -> Path:
    return G.group_path(root / (SRC.OWN_DIR if own else ""), aid, doc)


def inner_dest(root: Path, aid: str, own: bool) -> Path:
    return G.unassigned_path(root / (SRC.OWN_DIR if own else ""), aid)
