"""위탁자 정산서 3차 형식(구글시트) — 숫자 만들기: 계정 1개 × 판매 달 1개 → 정산서 자료 dict + 자동 검산. T-38 계획 S2
(샘플 `output\\_샘플_261115_위탁자정산서\\_scripts\\s01_extract.py`·`s03_compute.py` 를 옮김 · 계산식·순서 그대로 · 샘플 뒤 확정 규칙 반영).

- 기존 위탁정산서 계산(`settlement_statement_deduct.Account`)을 같은 프로세스에서 돌려 중간값을 꺼냄(기존 코드 수정 없음 · pkl 없음).
- 판정표 2개(AI·소유자 근거 · D-229 — 계정·상품 조건은 코드에 쓰지 않음): 관리 상품 추가(`관리상품_추가_판정.json`) ·
  상품 이름 묶기(`상품이름_판정.json`). 기본 위치 = 정산서 입력 폴더(`StatementArgs.inputs`). 파일 없음 = 시작 전 중단(D-478 · 판정 0건 = 빈 표 `{}` 파일) ·
  파일에 계정이 없음 = judgments 에 적고 묶지 않음.
- 계산 단계: 1~4 판매(확정 + 정산 예정 D-242 A안) → 5 광고 → 6 창고·배송비 → 7 밀크런 → 8 재고 보상 → 6·7·8 상품 자료 전 금액 나누기 →
  9 계정 공통 → 비중(D-237·D-241·D-271) → 10 별도 입금(D-236) → 상품표·날짜별 입금·어디로 갔나요·검산·판단.
- 공개: `load_judge` · `account_source` · `sale_months` · `build_month` · `failed_checks`.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from pathlib import Path

from coupang_analytics import judge_names as JNM
from coupang_analytics import settlement_ledger as SL
from coupang_analytics import settlement_statement_account as AC
from coupang_analytics import settlement_statement_source as SRC
from coupang_analytics.settlement_consignor_month_calc import MonthState, ads, pending_sales, sales, settle_by_channel
from coupang_analytics.settlement_consignor_month_cost import (
    alloc_pending_costs, compensation, expect_values, logistics, milkrun, other_common, shares)
from coupang_analytics.settlement_consignor_month_out import assemble
from coupang_analytics.settlement_consignor_month_sep import separate
from coupang_analytics.settlement_statement_deduct import Account

NAMES_FILE = "상품이름_판정.json"
ADDED_FILE = "관리상품_추가_판정.json"
STATS_COST = "로켓그로스 비용 상품별"
DIFF_KEYS = ("차이", "검산(실제 = 정산금액 − 공제 − 판매 조정)")


@dataclass
class ConsignorJudge:
    """판정표 2개 — added = {계정ID: [{등록상품ID, 이름, 근거}]} · names = {계정ID: [{표시 이름, 등록상품ID[], 판정, 근거}]}(파일 없음 = load_judge 가 멈춤 · D-478)."""
    added: dict = field(default_factory=dict)
    names: dict = field(default_factory=dict)
    added_path: str = ""
    names_path: str = ""
    names_fixed: dict | None = None      # 상품이름 확정 표 그대로(D-501 ⑤ 보관소 확정 잠금 키 · None = names 가 곧 확정)


class JudgeMissing(FileNotFoundError):
    """판정표 파일 없음 = 위탁자정산서 시작 전 중단(빈 판정표로 계산하지 않음 · D-478 · 전역 D-049)."""


def missing_judges(inputs: Path) -> list[str]:
    """입력 폴더에 없는 판정표 이름(위탁자정산서 필수 · 판정 0건 = 빈 표 `{}` 파일 · D-478)."""
    return [n for n in (ADDED_FILE, NAMES_FILE) if not (inputs / n).is_file()]


def _table(p: Path | None, what: str) -> dict:
    if p is None or not p.is_file():
        raise JudgeMissing(f"{what} 판정표 파일 없음({p or '경로 없음'}) — 판정 0건이면 빈 표 {{}} 파일을 둠(D-478)")
    d = json.loads(p.read_text(encoding="utf-8"))
    return {k: v for k, v in d.items() if not k.startswith("_")}


def load_judge(inputs: Path | None = None, added: Path | None = None, names: Path | None = None) -> ConsignorJudge:
    """판정표 경로 = 인자 → 없으면 입력 폴더(inputs)의 고정 이름. 파일이 없으면 JudgeMissing(시작 전 중단 · D-478).
    상품이름 = 확정 표 + 입력 폴더 옆 보관소 `판정_자동\\상품이름.json` AI 판정(D-501 ⑤ · 확정에 없는 등록상품만 · 보관소 없음 = 확정 그대로)."""
    added = added or (inputs / ADDED_FILE if inputs else None)
    names = names or (inputs / NAMES_FILE if inputs else None)
    a = _table(added, "관리 상품 추가")
    fixed = _table(names, "상품이름(상품명 묶기)")
    n = JNM.with_store(fixed, inputs) if inputs is not None else fixed
    return ConsignorJudge(added=a, names=n, added_path=str(added or ""), names_path=str(names or ""), names_fixed=fixed)


def _file_rows(files: list) -> list:
    out = []
    for fi, f in enumerate(files):
        for r in f.rows:
            out.append((fi, f.channel, f.kind, str(f.period_start), str(f.period_end), str(r.order_id), str(r.product_id or ""),
                        str(r.option_id or ""), r.product_name, r.qty, r.sales, r.coupon, r.fee, r.settle,
                        str(r.recognized) if r.recognized else "", r.kind, r.gross))
    return out


def _all_vids(a: Account, pa: list, inv: dict, orders: dict) -> set:
    """관리 판정을 미리 구해 둘 VID — 정산 파일·판매분석·광고 보고서·입고·상품조회·주문별매출에 나온 옵션 전부(샘플 s01 과 같은 범위 + 주문별매출 T-178)."""
    allv = set(a.opt2pid) | set(a.vid_name) | {str(int(float(x[2]))) for x in pa if x[2] not in (None, "")}
    allv |= {str(k.get("vendorItemId")) for s in (a.v.get("inbound") or []) for k in s.get("skus") or []}
    for p in inv.values():
        allv |= set(p["types"])
    allv |= {str(r["vendorItemId"]) for rs in orders.values() for r in rs if r.get("vendorItemId") is not None}
    allv |= {str(x["옵션ID"]) for x in a.add["줄"]}                  # 10 추가지급 = 옵션 → 관리 VID(T-125 A1)
    return allv


def _rows_of(ctx, sheet: str, acct: str) -> list:
    h, rows = ctx.st["data"][sheet]
    return [dict(zip(h, row)) for row in rows if row[0] == acct]


def lines_2025(led, aid: str) -> list:
    """정산일이 2026 이후인 2025 판매 기간 로켓그로스 줄 [(key, 원본 줄)] — 정산 밖(D-328)이지만 2026 밀크런을 뺀 줄이 있어 밀크런 대조에만 씀(T-201 ③)."""
    out, seen = [], set()
    for r in led.rg_rows(aid):
        day, start, end, pct_ = SL._key(r)
        key = (day, start, end, "로켓그로스", pct_)
        if day >= SL.SALE_FROM > end and (key, r.get("totalMilkRunDeductionAmount")) not in seen:
            seen.add((key, r.get("totalMilkRunDeductionAmount")))
            out.append((key, {**r, "채널": "로켓그로스"}))
    return out


def account_source(ctx, acct: str, a: Account | None = None) -> dict:
    """계정 하나 — 기존 위탁정산서 계산(Account.run)을 돌려 한 달 정산서에 필요한 중간값(샘플 s01 extract 와 같은 내용 + 지급 줄 공제 항목).
    a = 안 돌린 계산 객체(계약 1장 `settlement_seldoc_groups.ContractAccount` · D-473) · None = 계정 1장."""
    a = Account(ctx, acct) if a is None else a
    a.run()
    lines, _dup = AC.payout_lines(ctx.led, a.aid, a.L)
    if len(lines) != len(a.line_info):
        raise ValueError(f"{acct} 지급 줄 수가 기존 계산과 다름: {len(lines)} vs {len(a.line_info)}")
    pa, bill, have = AC.ad_files(ctx.base, acct)
    inv = ctx.inv.get(a.aid) or {}
    orders = a.orders                         # 계정 자료 보기(계약 전 결제 = 관리 밖 · D-471) — 상품별 월별·일별·기간·정산 파일도 같은 보기
    return {
        "acct": acct, "aid": a.aid, "info": ctx.names.get(acct), "base": str(ctx.base), "basis": ctx.basis,
        "mpids": set(a.mpids), "is_mv": {v: a.is_mv(v) for v in _all_vids(a, pa, inv, orders)}, "opt2pid": dict(a.opt2pid),
        "files_meta": [(i, f.channel, f.kind, str(f.period_start), str(f.period_end)) for i, f in enumerate(a.files)],
        "file_rows": _file_rows(a.files),
        "lines": [(list(row), dict(r), li[5]) for (row, r), li in zip(lines, a.line_info)], "lines_2025": lines_2025(ctx.led, a.aid),
        "line_info": [(st, ch, ym, pay, rel, dict(parts), list(row)) for st, ch, ym, pay, rel, parts, row in a.line_info],
        "prows": [dict(zip(ctx.st["data"]["상품별 월별"][0], row)) for row in a.prows], "rg_cost_rows": _rows_of(ctx, STATS_COST, acct),
        "ads": (pa, bill, sorted(have)), "ad_bills": AC.ad_bills(ctx.base, acct), "ad_progress": AC.ad_progress(ctx.base, acct), "milk_files": AC.milk_totals(ctx.base, acct), "v": a.v, "add": a.add, "periods": a.periods, "inventory": inv,
        "daily": a.daily, "orders": orders, "files": a.files, "cstart": a.cs,
        "late": a.cut.late() if a.cut else {},     # {등록상품ID: 계약 달} 늦게 시작하는 계약 상품(D-472 · 그 달 앞 월 정산서 = 관리 밖)
        "u": [tuple(x) for x in a.u], "extras": a.extra_rows(), "L_gen": dict(a.L["gen"]),
        "contract": getattr(a, "g_doc", ""), "pids": set(a.g_pids) if hasattr(a, "g_pids") else None,     # 계약 1장(D-473) · None = 계정 1장
        "share": (a.g_share, a.g_key) if getattr(a, "g_share", None) is not None else None,    # 상품 모르는 계정 전체 금액 나누기(D-475)
        "pur": dict(a.pur), "wconf": {k: tuple(v) for k, v in a.wconf.items()}, "own_judge": ctx.own_judge.get(a.aid, {}),
    }


def sale_months(src: dict) -> list[str]:
    """계정의 판매 달(YYYY-MM) — 정산집계 '상품별 월별' 판매·정산 금액이 있는 달 + 정산 예정(쿠팡 정산 줄) 판매가 있는 달 ·
    2025 판매 달 = 정산 밖(D-328 · settlement_ledger.sold_2025) · 관리대상 계약 달 앞 달 = 정산서 없음(D-471)."""
    ms = {str(p["월(매출인식)"])[:7] for p in src["prows"]
          if (p["윙 판매액"] or 0) or (p["로켓그로스 매출금액"] or 0) or (p["쿠팡 정산금액 합계(부가비용 차감 전)"] or 0)}
    ms |= {x[1] for x in src["u"] if len(str(x[1])) == 7 and (x[2] or x[3])}
    since = src["cstart"].month if src.get("cstart") else ""
    return sorted(m for m in ms if not SL.sold_2025(m) and m >= since)


def _resolve(ctx, account) -> dict:
    if isinstance(account, dict):
        return account
    hit = [a for a in ctx.accts if a == account or SRC.aid_of(a) == account]
    if len(hit) != 1:
        raise ValueError(f"계정을 정산집계에서 하나로 못 찾음: {account} → {hit}")
    return account_source(ctx, hit[0])


def contract_judge(judge: ConsignorJudge, src: dict) -> ConsignorJudge:
    """계약 1장(D-473 · src 'pids' = 그 계약 상품) = 관리 상품 추가 판정을 그 계약 상품만으로 좁힌 사본 · 계정 1장 = 그대로."""
    if src.get("pids") is None:
        return judge
    aid, keep = src["aid"], src["pids"]
    return replace(judge, added={**judge.added, aid: [x for x in judge.added.get(aid, []) if str(x["등록상품ID"]) in keep]})


def drop_late(st: MonthState) -> None:
    """계약서별(D-472) — 그 상품 계약 달이 이 달 뒤 = 이 달 관리 밖(관리 상품·옵션 판정에서 뺌 · 판매는 자료 보기에서 이미 계약 전 결제) ·
    MonthState 를 만든 바로 뒤(계산 전) 한 번(옛 MonthState._late · 계산 파일 MI B 유지로 옮김 · 동작 같음)."""
    late = {p for p, ym in (st.d.get("late") or {}).items() if ym > st.m}
    if late:
        st.mpids -= late
        for v, p in st.vid2pid.items():
            if p in late:
                st.is_mv[v] = False


def account_pick(src: dict, month: str, judge: ConsignorJudge) -> str | None:
    """계약 장(D-473)이 쓸 9 적용 비중 쪽(D-476 T-221 · D-237 '계정×달마다 작은 쪽' = 고르는 단위는 계정) — src['whole'] = 같은 계정 1장
    `account_source()` 결과로 그 달 1~9·비중까지 계산해 계정이 고른 쪽('판매'·'등록') · 계정 1장(whole 없음) = None(이 장이 고름) · 달마다 한 번."""
    whole = src.get("whole")
    if whole is None:
        return None
    got = whole.setdefault("_pick", {})
    if month not in got:
        got[month] = _state(whole, month, judge).pick
    return got[month]


def _state(src: dict, month: str, judge: ConsignorJudge) -> MonthState:
    """1~9 계산 + 비중(계약 장 = 계정이 고른 쪽 · D-476)까지 — 10 별도 입금·정리는 `build_month`."""
    st = MonthState(src, month, contract_judge(judge, src))
    drop_late(st)
    sales(st)
    settle_by_channel(st)
    pending_sales(st)
    ads(st)
    logistics(st)
    milkrun(st)
    compensation(st)
    alloc_pending_costs(st)
    other_common(st)
    expect_values(st)
    shares(st, account_pick(src, month, judge))
    return st


def build_month(ctx, account, month: str, judge: ConsignorJudge) -> dict:
    """계정 1개 × 판매 달 1개 → 정산서 자료 dict(키 = 샘플 data_*.json 과 같음).
    account = 계정 이름('이름-사업자-계정ID')·계정ID 또는 `account_source()` 결과(여러 달을 부를 때 한 번만 계산) · ctx = 정산서 공통 자료
    (`settlement_statement_context.load` · account 가 source 면 None 가능) · 계약 장 source 에 'whole'(계정 1장 source)이 있으면 9 비중 = 계정이 고른 쪽."""
    st = _state(_resolve(ctx, account), month, judge)
    separate(st)
    return assemble(st)


def failed_checks(data: dict) -> list[dict]:
    """자동 검산 중 차이가 1원 이상인 항목 — 비면 통과(시트 쓰기 전 입구에서 확인)."""
    out = []
    for c in data["checks"]:
        dv = next((c[k] for k in DIFF_KEYS if k in c), 0)
        if isinstance(dv, (int, float)) and abs(dv) >= 1:
            out.append(c)
    return out
