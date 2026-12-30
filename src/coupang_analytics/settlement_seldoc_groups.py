"""셀독 정산서 — 계약이 여럿인 계정의 계약별 상품군 위탁정산서(D-152 ⑤ · D-155 ①). T-25 4단계.

D-155 ① 원문 규칙: 상품군 실지급 = 정산서와 같은 규칙으로 범위만 상품군으로 바꿔 직접 합산 · 관리 시작 달은 계정 전체 값으로 고정.
→ 위탁정산서 계산(`settlement_statement_deduct.Account`)을 그대로 쓰고, 관리 상품 판정(`is_mv`·`mpids`)만 판정표의 그 계약 상품으로
좁히며 관리 시작 달(start·fs)은 계정 전체 계산 값으로 고정한다. 결과는 위탁정산서와 같은 모양의 파일(`book`)로 써서
셀독 정산서가 위탁정산서 결과 파일만 읽게 한다(D-225 ①). 위탁정산서 계산 코드 자체는 바꾸지 않음.

상품 → 계약 = 판정표(`셀독_계약상품군_판정.json` '상품' · 등록상품ID 단위 · AI 판정 · 근거 원문 · D-229). 판정 없는 관리 상품·
등록상품을 못 찾는 관리 VID = SeldocInputError(그 계정만 못 만듦 · fallback 없음 · D-399 계정별 격리).
통제 판단 11-24: 판정 '제외'(D-400 ② 제외 유형 품목) = 그 상품만 뺌(어느 계약에도 안 넣음) · 판정표 '근거 없음'(확인 필요 + 사유) 상품 =
계정을 막지 않고 '계약 미배정' 묶음으로 따로 계산(내부용 파일 · 확인 필요 줄 · D-445 소유자 11-30 (나)) — 단 관리대장 블록 계약금과 계약금액이
같은 이 계정 계약이 딱 하나면 그 계약(D-447 · `_대장계약금.json` · 판정표에 사람이 정한 계약이 먼저) · 관리대장 계열 출처(D-227 · D-230)와 판정표가 어긋남 = '판정표 갱신 필요' 한 줄(배정은 판정표만 · 자동 배정 없음).
계약 종료 계정(D-427 · 지금 관리대장에 계정 없음) = 위탁정산서처럼 상품군 정산서도 안 만들고 실패·확인 필요로도 안 올림(안내 로그 한 줄).
계약 1장(D-473 · 소유자 12-23 21:51 "계약이 2건이면 2개가 생성되어야 함. 위탁정산서도 계약 기준임." · 22:29 "옛 계약 실적 0 그대로, 미배정 상품은
따로 1장, 공제는 계약일 기준") = `ContractAccount` — 그 계약 상품만 · 누적 시작·지급 줄·밀크런 창·관리 시작 달 = 그 계약 체결일(계정 값 고정 안 함 ·
D-155 ① 관리 시작 달 고정 부분 대체) · 상품 0건 계약 = 실적 0 장 · 계약 미배정 묶음 = 계정 기준일(가장 이른 체결일)로 내부용 1장(D-445 ① 그대로) ·
장 합 ≠ 계정 1장(계약일 기준이라 · 검산 = 장마다) · 상품 모르는 계정 전체 금액(쿠팡 별도 보상) = 그 달 윙 상품 정산금 비율로 계약 장·미배정 장에
나눔(D-475 · `settlement_contract_share`). 위탁정산서 단계(`settlement_statement_contracts`)와 셀독 손 도구(`run`)가 같은 `contract_plan` 을 씀.
"""
from __future__ import annotations

import json
from pathlib import Path

from coupang_analytics import settlement_contract_share as CSH
from coupang_analytics import settlement_contract_start as CS
from coupang_analytics import settlement_statement_account as AC
from coupang_analytics import settlement_statement_context as CTX
from coupang_analytics import settlement_statement_scope as SCOPE
from coupang_analytics import settlement_statement_source as SRC
from coupang_analytics.match_anchor import LEDGER_AMOUNT_FILE
from coupang_analytics.settlement_seldoc_source import ProductError, SeldocInputError
from coupang_analytics.settlement_statement_book import book
from coupang_analytics.settlement_statement_deduct import Account


def group_path(folder: Path, aid: str, doc_id: str) -> Path:
    """계약별 상품군 위탁정산서 파일 이름(셀독 정산서가 이 이름으로 찾음)."""
    return folder / f"정산서_{aid}_계약_{doc_id}.xlsx"


EXCLUDE = "제외"                                  # 판정표 상품 판정 '제외' = 제외 유형 계약의 품목(D-400 ②) → 어느 계약에도 안 넣음
NOT_IN_LEDGER = "관리대장에 없음"                   # 판정표 '사유' 머리(소유자 11-24 D-400 ③ '관리대장에도 없는 상품은 오류')
STALE = "판정표 갱신 필요 — "


def unassigned(managed: set, judged: dict, docs: list) -> list:
    """계약에 못 넣은 관리 상품 [(등록상품ID, 사유, 상품명|None, 금액|None)] — 판정 '제외'는 못 넣은 것이 아님."""
    bad = []
    for pid in sorted(managed):
        j = judged.get(pid) or {}
        doc = j.get("문서ID")
        if doc in docs or j.get("판정") == EXCLUDE:
            continue
        if j.get("결정대기"):
            why = f"확인 필요 — 소유자 결정 대기({j['결정대기']})"
        elif j.get("판정") == "확인 필요" and j.get("사유"):
            why = f"확인 필요 — {j['사유']}"                      # 예: 관리대장에 없음(오류) — 소유자 11-24
        else:
            why = "판정 없음" if doc is None else f"문서ID {doc} = 이 계정 대상 계약 아님"
        amt = j.get("판매금액")
        bad.append((pid, why, j.get("상품명"), amt if isinstance(amt, (int, float)) and not isinstance(amt, bool) else None))
    return bad


INHERIT_KEYS = ("판정", "문서ID", "사유", "결정대기")
PID_STORE = "_상품ID_전체.json"                     # {계정: {VID: 노출상품ID}}(앱 ① 누적 · contractor_sheet.PID_STORE)


def _listings(pids, vids_of: dict, expose: dict) -> set:
    """등록상품ID(또는 노출상품ID 번호) → 노출상품ID 들 — 그 상품 VID 의 노출상품ID + 번호 자체가 노출상품ID 면 그 번호."""
    known = set(expose.values())
    return {expose[v] for p in pids for v in vids_of.get(p, ()) if v in expose} | {p for p in pids if p in known}


def inherit(managed: set, judged: dict, vp: dict, expose: dict) -> tuple[dict, list]:
    """판정표에 없는 관리 상품 = 같은 노출상품ID 의 판정 상품이 모두 같은 판정(대상 문서ID · 확인 필요 사유 · 제외)이면 그 판정을 이어받음
    (D-444 · D-107 같은 상품 원리) → (판정표 복사본 + 이어받은 줄, 로그 줄) · 판정이 갈리거나 같은 노출 판정이 없으면 판정 없음 그대로 · 원래 판정표 안 바꿈."""
    vids_of: dict = {}
    for v, p in vp.items():
        vids_of.setdefault(p, set()).add(v)
    out, log = dict(judged), []
    for pid in sorted(p for p in managed if p not in judged):
        mine = _listings([pid], vids_of, expose)
        src = sorted(q for q in judged if q != pid and mine & _listings([q], vids_of, expose))
        kinds = {tuple(judged[q].get(k) for k in INHERIT_KEYS) for q in src}
        if len(kinds) != 1:
            continue
        j = judged[src[0]]
        out[pid] = {**{k: j[k] for k in INHERIT_KEYS if k in j}, "문서ID": j.get("문서ID"), "상품명": None,
                    "근거": f"같은 노출상품ID {', '.join(sorted(mine))} = 판정 상품 {', '.join(src)} 의 판정 이어받음(D-444 · 자동)"}
        log.append(f"관리 상품 {pid} 판정 이어받음 — 노출상품ID {', '.join(sorted(mine))} · 판정 상품 {', '.join(src)} → "
                   + (j.get("판정") or "대상") + (f" {j['문서ID']}" if j.get("문서ID") else "") + (f" ({j['사유']})" if j.get("사유") else ""))
    return out, log


def assign(managed: set, judged: dict, docs: list) -> dict:
    """관리 등록상품ID → {문서ID: {등록상품ID}} (판정표대로 · 판정 없거나 이 계정 계약이 아닌 문서ID = 중단 · 문제 상품 전부를 한 번에 알림 ·
    판정 '제외' = 어느 계약에도 안 넣음)."""
    bad = unassigned(managed, judged, docs)
    if bad:
        raise ProductError("시작 전 중단 — " + " · ".join(f"관리 상품 {pid} 상품군 {why}" for pid, why, *_ in bad), bad)
    out: dict = {d: set() for d in docs}
    for pid in managed:
        j = judged.get(pid) or {}
        if j.get("판정") != EXCLUDE:
            out[j["문서ID"]].add(pid)
    return out


def stale(managed: set, judged: dict, ledger: set) -> list:
    """판정표 ↔ 지금 관리대장 계열 출처 대조(통제 판단 11-24 ④) → [(등록상품ID, '판정표 갱신 필요 — …', 상품명, 금액)] · 배정은 안 바꿈."""
    out = []
    for pid in sorted(managed):
        j = judged.get(pid) or {}
        if j.get("문서ID") and pid not in ledger:
            why = "판정표는 계약 배정인데 지금 관리대장 계열 출처에 없음"
        elif pid in ledger and NOT_IN_LEDGER in (j.get("사유") or ""):
            why = f"판정표는 '{j['사유']}'인데 지금 관리대장 계열 출처에 있음"
        else:
            continue
        out.append((pid, STALE + why, j.get("상품명"), j.get("판매금액")))
    return out


def group_filter(base, vid2pid: dict, pids: set, unmapped: set):
    """관리 VID 판정 = 원래 판정(base) AND 그 VID 의 등록상품이 이 계약 상품군 · 등록상품을 모르는 관리 VID = unmapped 에 기록."""
    def f(v) -> bool:
        if not base(v):
            return False
        p = vid2pid.get(str(v))
        if p is None:
            unmapped.add(str(v))
            return False
        return p in pids
    return f


def vid_pids(opt2pid: dict, inv: dict, periods: dict) -> dict:
    """VID → 등록상품ID — 정산 원본 옵션 > 상품조회 > 판매분석(앞이 우선)."""
    out: dict = {}
    for pid, g in SCOPE.sales_groups(periods).items():
        out.update({v: pid for v in g["vids"]})
    for pid, x in inv.items():
        out.update({str(v): pid for v in x["types"]})
    out.update(opt2pid)
    return out


def managed_pids(mpids: set, vp: dict, is_mv, extra_vids=()) -> set:
    """판정해야 할 관리 등록상품 = 정산 원본에서 찾은 관리 등록상품 + 관리 VID 의 등록상품(정산 중 달 판매분석에만 있는 상품 포함)."""
    return set(mpids) | {vp[v] for v in set(vp) | set(extra_vids) if v in vp and is_mv(v)}


class GroupAccount(Account):
    """계정 하나의 계약 상품군 몫 — 위탁정산서 계산 그대로 · 관리 상품만 상품군으로 · 관리 시작 달 고정."""

    g_plan: list | None = None      # 예정 줄 물류비 관리 비율(plan_parts · None = 묶음 혼자 잰 값)
    g_share: CSH.Share | None = None   # 상품 모르는 계정 전체 금액 나누기(D-475 · contract_plan 이 계약 장·미배정 장에 붙임 · 판정 '제외' 묶음 = None)
    g_key: str = ""                    # 이 장 묶음 키(계약 문서ID · 미배정 = UNASSIGNED)
    plan_how = Account.plan_how + " — 계정 관리 몫을 계약 묶음끼리 이 비율로 나눔"

    def __init__(self, ctx, acct: str, pids: set, base: Account, inv: dict, plan: list | None = None, doc: str = ""):
        super().__init__(ctx, acct)
        self.g_pids, self.g_base, self.g_inv, self.g_plan, self.g_doc = pids, base, inv, plan, doc
        self.judge_mv = lambda v: Account.is_mv(base, v)     # 정산 예정분 확인 필요 판정 = 계정 전체(묶음 합 = 계정 · T-201 nicoable −33,672)
        self.unmapped: set = set()
        self._gf = None

    def is_mv(self, v: str) -> bool:
        return self._gf(v) if self._gf is not None else Account.is_mv(self, v)

    def extra_rows(self) -> list:
        """쿠팡 별도 보상(상품 구분 없음) = 이 장 몫만(D-475 · 그 달 윙 상품 정산금 비율) · 나누기 없음(판정 '제외' 묶음) = 없음."""
        return self.g_share.extras(Account.extra_rows(self), self.g_key) if self.g_share is not None else []

    def plan_shares(self) -> list:
        return super().plan_shares() if self.g_plan is None else self.g_plan

    def _scope(self) -> None:
        super()._scope()
        vp = vid_pids(self.opt2pid, self.g_inv, self.ctx.periods.get(self.aid) or {})
        self._gf = group_filter(lambda v: Account.is_mv(self, v), vp, self.g_pids, self.unmapped)
        self.mpids = {p for p in self.mpids if p in self.g_pids}

    def _start(self) -> None:
        super()._start()
        b = self.g_base
        self.start, self.fs, self.active = b.start, b.fs, b.active


class ContractAccount(GroupAccount):
    """위탁정산서 계약 1장(D-473) — 그 계약 상품만 · 누적 시작·지급 줄 0(체결일 전에 끝난 줄)·밀크런 창·월 정산서 첫 달 = 그 계약 체결일 ·
    관리 시작 달 = 그 계약 상품 첫 판매 달(계정 값 고정 안 함 · 소유자 22:29 '공제는 계약일 기준') · 쿠팡 별도 보상(상품 구분 없음) = 이 계약 몫
    (계약이 여럿인 계정만 이 클래스 · 그 달 윙 상품 정산금 비율 D-475 · 못 나눈 달 = 확인 필요 줄 `settlement_statement_contracts`)."""

    def __init__(self, ctx, acct: str, pids: set, base: Account, inv: dict, plan: list | None, doc: str):
        super().__init__(ctx, acct, pids, base, inv, plan, doc)
        day = (base.cs.docs or {}).get(doc) or ""
        how = (f"계약 {doc[:8]} 체결일 {day}(셀독 계약 DB · 계약 1장 D-473) · 이 계약 상품만" if day else
               f"계약일 없음 — 계약 {doc[:8]} 체결일이 셀독 계약 DB 에 없음 → 첫 판매부터(D-473) · 이 계약 상품만")
        self.cs = CS.Start(day, how, docs={doc: day}, prods=base.cs.prods)

    def _start(self) -> None:
        Account._start(self)                        # GroupAccount 의 계정 값 고정을 건너뜀(그 계약 상품 첫 판매 달)

    def run(self) -> dict:
        return {**super().run(), "contract": self.g_doc}


def plan_parts(base: Account, parts: list, vp: dict) -> list:
    """예정 줄(비용 리포트 전) 물류비 — 계정 관리 비율(D-414·D-415)을 묶음(등록상품 집합)의 r×k 비율로 나눔 → 묶음마다 줄별 비율 ·
    parts 가 관리 상품 전부를 빠짐없이 나눈 묶음이면 합 = 계정. r×k 가 모두 0 인 줄 = 그 주기 판매 비율 r 로 · 그것도 0 = None('확인 필요').
    묶음마다 따로 재면 k 의 분모가 묶음 판매라 합이 계정과 안 맞음(ljung0622 +2,378,310 · T-179 ⑪). 예정 줄 없음 = 묶음마다 None."""
    if base.plan_in is None:
        return [None] * len(parts)
    whole = base.plan_shares()
    raw = [base.plan_rates(lambda v, _ym, p=p: vp.get(str(v)) in p and Account.is_mv(base, v),
                           lambda pid, ym, p=p: pid in p and base._is_mpid(pid, ym)) for p in parts]
    out: list = [[] for _ in parts]
    for i, rate in enumerate(whole):
        ws = [x[i] or (0.0, 0.0) for x in raw]
        col = 1 if sum(w[1] for w in ws) > 0 else 0
        tot = sum(w[col] for w in ws)
        for o, w in zip(out, ws, strict=True):
            o.append(None if rate is None or (rate and tot <= 0) else rate * w[col] / tot if tot > 0 else 0.0)
    return out


def _base(ctx, acct: str) -> Account:
    b = Account(ctx, acct)
    b.result = b.run()
    return b


def ledger_pids(ctx, base: Account, inv: dict, vp: dict, managed: set) -> set:
    """관리 등록상품 중 관리대장 계열 출처(대장 VID·같은 이름 D-107 · 옛 대장·정산전용상품·이력원장 D-227·D-230)로 관리 상품이 된 것
    (D-427 뒤 관리 상품 출처 = 이것뿐 · 판정표 대조 '판정표 갱신 필요'에 씀)."""
    aid = base.aid
    led, names = set(ctx.ledger.get(aid) or ()), ctx.listings.get(aid) or set()
    fam = {p: e for p, e in (ctx.ranked.get(aid) or {}).items() if e[0] in (SCOPE.OLD, SCOPE.SETTLE, SCOPE.HIST) and e[1] in SCOPE.KEEP}
    famv = SCOPE.source_vids(fam, inv, SCOPE.sales_groups(ctx.periods.get(aid) or {}))
    vids: dict = {}
    for v, p in vp.items():
        vids.setdefault(p, set()).add(v)
    return {p for p in managed
            if p in fam or vids.get(p, set()) & (led | famv) or any(base.vid_name.get(v, set()) & names for v in vids.get(p, ()))}


def no_basis(pid: str, judged: dict) -> bool:
    """판정표가 '근거 없음'으로 둔 상품(확인 필요 · 관리대장에 없음(오류)·소유자 결정 대기·판정 없음은 아님) — 금액 영향 0 이면 계정을 안 막음."""
    j = judged.get(pid) or {}
    return j.get("판정") == "확인 필요" and bool(j.get("사유")) and not j.get("결정대기") and NOT_IN_LEDGER not in j["사유"]


def no_basis_pids(loose: list, judged: dict) -> set:
    """못 넣은 상품 중 '근거 없음'(no_basis) = 계정을 막지 않고 '계약 미배정' 묶음으로(판매·금액 있어도 · D-445 · 소유자 11-30 (나)) ·
    그 밖의 사유(판정 없음·관리대장에 없음(오류)·소유자 결정 대기) = assign 에서 그 계정을 막음(예전 그대로)."""
    return {x[0] for x in loose if no_basis(x[0], judged)}


def block_contracts(pids: set, vp: dict, amounts: dict, doc_amt: dict) -> tuple[dict, dict]:
    """근거 없는 관리 상품 → 관리대장 블록 계약금(그 상품 VID 들의 `_대장계약금.json` 값)과 계약금액이 같은 이 계정 계약이 딱 하나면 그 계약
    (D-447 · 소유자 11-30 '넣어줘') → ({등록상품ID: (문서ID, 계약금)}, {등록상품ID: 못 정한 사유}) · 빈칸·계약금 여럿·같은 금액 계약 0개/2개 이상 = 못 정함."""
    vids_of: dict = {}
    for v, p in vp.items():
        vids_of.setdefault(p, set()).add(v)
    got, miss = {}, {}
    for pid in sorted(pids):
        amts = sorted({amounts[v] for v in vids_of.get(pid, ()) if amounts.get(v)})
        if len(amts) != 1:
            miss[pid] = "관리대장 블록 계약금 " + ("빈칸" if not amts else f"여럿({', '.join(amts)})")
            continue
        docs = sorted(d for d, x in doc_amt.items() if amts[0].isdigit() and x == int(amts[0]))
        if len(docs) == 1:
            got[pid] = (docs[0], amts[0])
        else:
            miss[pid] = f"관리대장 블록 계약금 {amts[0]} = 같은 금액 이 계정 계약 {len(docs)}개"
    return got, miss


def _by_block(aid: str, free: set, judged: dict, vp: dict, amounts, doc_amt: dict, on_log) -> tuple[set, dict, dict]:
    """블록 계약금 배정(D-447) → (남은 미배정 상품, 판정표 복사본 + 배정, {상품: 못 정한 사유}) · amounts None = 자료 없음 로그 한 줄."""
    if not free:
        return free, judged, {}
    if amounts is None:
        on_log(f"{aid} 관리대장 계약금 자료({LEDGER_AMOUNT_FILE}) 없음 — 블록 계약금 배정 안 함(D-447)")
        return free, judged, {}
    got, miss = block_contracts(free, vp, amounts, doc_amt)
    out = dict(judged)
    for pid, (doc, amt) in got.items():
        out[pid] = {"문서ID": doc, "상품명": (judged.get(pid) or {}).get("상품명"),
                    "근거": f"관리대장 블록 계약금 {int(amt):,} = 계약 {doc} 계약금액(이 계정에서 하나 · D-447 · 자동)"}
        on_log(f"{aid} 관리 상품 {pid} 계약 배정 — 관리대장 블록 계약금 {int(amt):,} = 계약 {doc[:8]} 계약금액(D-447)")
    return free - set(got), out, miss


UNASSIGNED = "계약미배정"                         # 계약 미배정 묶음 파일 이름 꼬리(내부용 · 셀독 정산서는 계약 문서ID 파일만 읽음)


def unassigned_path(folder: Path, aid: str) -> Path:
    return folder / f"정산서_{aid}_{UNASSIGNED}.xlsx"


def run_checked(g: GroupAccount) -> dict:
    """묶음 계산 → 결과 · 등록상품을 못 찾는 관리 VID = 그 계정 중단(fallback 없음)."""
    a = g.run()
    if g.unmapped:
        raise SeldocInputError(f"시작 전 중단 — {g.aid} 등록상품을 못 찾는 관리 VID {sorted(g.unmapped)}")
    return a


def _inherit_log(aid: str, managed: set, judged: dict, vp: dict, expose, on_log) -> dict:
    """같은 노출상품 판정 이어받기(D-444) + 로그 · expose None = 자료 없음 로그 한 줄."""
    if expose is None:
        on_log(f"{aid} 노출상품ID 자료({PID_STORE}) 없음 — 같은 노출상품 판정 이어받기 안 함(D-444)")
    judged, got = inherit(managed, judged, vp, expose or {})
    for line in got:
        on_log(f"{aid} {line}")
    return judged


def sum_log(base: Account, gs: list, extra: tuple, on_log) -> None:
    """계약 장 G 합 + 계약 미배정 장 G + 제외 묶음 G 와 계정 1장 G 참고 로그(D-473 · 장마다 그 계약 체결일 기준이라 차이 0 아닐 수 있음 ·
    검산 = 장마다) · extra = (못 만든 같은 계정 계약 수, 미배정 상품 수, 미배정 G, 제외 G)."""
    held_n, free_n, loose_g, out_g = extra
    total, whole = sum(gs), round(base.result["pay_m"])
    rest = f" · 못 만든 같은 계정 계약 {held_n}개" if held_n else ""
    rest += f" · 계약 미배정 장 {free_n}개 상품 G {loose_g:,}(내부용 · D-445) · 판정 '제외' 묶음 G {out_g:,}" if free_n else ""
    on_log(f"{base.aid} 계약 장 {len(gs)}개 G 합 {total:,} · 계정 1장 G {whole:,} · 차이 {total + loose_g + out_g - whole:,}"
           f"(미배정·제외 포함 · 계약 체결일 기준이라 0 아닐 수 있음 D-473){rest}")


def contract_plan(ctx, acct: str, docs: list, judged: dict, inv: dict, held, notes: list, on_log, expose=None,
                  block=(None, {}), blocked: list | None = None) -> tuple:
    """계정 하나 → (계정 1장 계산, [(문서ID, ContractAccount)], 계약 미배정 묶음 | None, 판정 '제외' 묶음 | None) — 아직 안 돌림.
    계정 전체 계산(관리 상품·비율) → 판정표대로 계약 묶음(판정 없는 상품 = 같은 노출상품 판정 이어받기 D-444 · 근거 없음 = 블록 계약금 D-447 →
    못 정하면 미배정 묶음 D-445).
    expose = 이 계정 {VID: 노출상품ID}(None = 자료 없음 → 이어받기 없음 · 로그 한 줄).
    block = (이 계정 {VID: 대장 블록 계약금} | None(자료 없음), {만들 계약 문서ID: 계약금액}).
    held = 아직 못 만드는 같은 계정 계약(상품 배정에만 씀 · 장 안 만듦).
    notes = 계정을 막지 않는 확인 필요 줄(판정표 갱신 필요 · 미배정 상품)이 들어감.
    blocked = None(셀독 손 도구) → 판정 없음·관리대장에 없음·결정 대기 = ProductError(그 계정 중단) · 목록(위탁정산서 D-473) → 그 상품을
    목록에 넣고 미배정 묶음으로(위탁정산서는 막지 않음 · 셀독 단계가 그 계정 셀독 정산서를 막음)."""
    base = _base(ctx, acct)
    vp = vid_pids(base.opt2pid, inv, ctx.periods.get(base.aid) or {})
    all_docs = list(docs) + [d for d in held if d not in docs]
    managed = managed_pids(base.result["mpids"], vp, lambda v: Account.is_mv(base, v), base.vids)
    judged = _inherit_log(base.aid, managed, judged, vp, expose, on_log)
    notes += stale(managed, judged, ledger_pids(ctx, base, inv, vp, managed))
    loose = unassigned(managed, judged, all_docs)
    free, judged, miss = _by_block(base.aid, no_basis_pids(loose, judged), judged, vp, *block, on_log)
    notes += [(pid, f"{why} · {miss[pid] + ' · ' if pid in miss else ''}계약 미배정 묶음으로 따로 계산(계약별 정산서에서 뺌 · 내부용 · "
               "판정표에 계약을 넣으면 다음 배치부터 그 계약 · D-445)", name, amt) for pid, why, name, amt in loose if pid in free]
    if blocked is not None:
        hard = unassigned(managed - free, judged, all_docs)
        blocked += hard
        free = free | {x[0] for x in hard}
        notes += [(pid, f"{why} · 계약 미배정 장으로 따로 계산(내부용 · 셀독 정산서는 판정 뒤 · D-473)", name, amt) for pid, why, name, amt in hard]
    groups = assign(managed - free, judged, all_docs)
    out_pids = sorted(p for p in managed if (judged.get(p) or {}).get("판정") == EXCLUDE)
    if out_pids:
        on_log(f"{base.aid} 판정표 '제외' 상품 {len(out_pids)}개(어느 계약에도 안 넣음) {', '.join(out_pids)}")
    rest = managed.difference(*groups.values(), free)                 # 어느 계약에도 안 넣는 상품('제외' · 금액 영향 0) = 자기 몫만 갖고 정산서 없음
    plans = dict(zip([*all_docs, None, UNASSIGNED], plan_parts(base, [*(groups[d] for d in all_docs), rest, free], vp), strict=True))
    accs = [(doc, ContractAccount(ctx, acct, groups[doc], base, inv, plans[doc], doc)) for doc in docs]
    loose = GroupAccount(ctx, acct, free, base, inv, plans[UNASSIGNED]) if free else None
    excluded = GroupAccount(ctx, acct, rest, base, inv, plans[None]) if rest and free else None
    _share(ctx, base, {**{d: groups[d] for d in all_docs}, **({UNASSIGNED: free} if free else {})}, accs, loose)
    return base, accs, loose, excluded


def _share(ctx, base: Account, groups: dict, accs: list, loose) -> None:
    """상품 모르는 계정 전체 금액 나누기(D-475)를 계약 장·미배정 장에 붙임 — 묶음 = 판정표 계약 전부(못 만드는 같은 계정 계약 포함) + 미배정 ·
    판정 '제외' 상품 = 묶음 밖(금액 영향 0 · 어느 장에도 안 넣음)."""
    share = CSH.Share(lambda: [dict(zip(ctx.st["data"]["상품별 월별"][0], r)) for r in base.prows], base.opt2pid, groups)
    for doc, g in accs:
        g.g_share, g.g_key = share, doc
    if loose is not None:
        loose.g_share, loose.g_key = share, UNASSIGNED


def _account(ctx, acct: str, docs: list, judged: dict, inv: dict, out_dir: Path, held, notes: list, on_log, expose=None,
             block=(None, {})) -> list:
    """셀독 손 도구 — 계약마다 위탁정산서 계약 1장(`contract_plan` · D-473) + 계약 미배정 장(내부용) · 모두 계산해 맞는지 본 뒤에만 파일을 씀."""
    base, accs, loose, excluded = contract_plan(ctx, acct, docs, judged, inv, held, notes, on_log, expose, block)
    done = [(doc, run_checked(g)) for doc, g in accs]
    la = run_checked(loose) if loose is not None else None
    made = []
    for doc, a in done:
        dest = group_path(out_dir, base.aid, doc)
        book(ctx, a, dest)
        made.append((base.aid, doc, dest, round(a["pay_m"])))
    if la is not None:
        book(ctx, la, unassigned_path(out_dir, base.aid))
    out_g = round(excluded.run()["pay_m"]) if excluded is not None else 0
    sum_log(base, [x[3] for x in made], (len(set(held) - set(docs)), len(loose.g_pids) if loose else 0,
                                         round(la["pay_m"]) if la else 0, out_g), on_log)
    return made


def _failed(exc: Exception) -> str:
    return str(exc).removeprefix("시작 전 중단 — ") if isinstance(exc, SeldocInputError) else f"{type(exc).__name__}: {exc}"


def run(args: CTX.StatementArgs, jobs: list, judge: dict, out_dir: Path, held: dict | None = None,
        on_log=print) -> tuple[list, dict, dict]:
    """계약이 여럿인 계정(Job.split)마다 계약별 상품군 위탁정산서 → ([(계정ID, 문서ID, 경로, G)], {계정ID: {"reason", "products"}},
    {계정ID: [(등록상품ID, 사유, 상품명, 금액)]} = 막지 않는 확인 필요).
    계정별 격리(D-399) — 한 계정이 막혀도 다른 계정은 만든다 · held = {계정ID: [미확정 같은 계정 문서ID]}(상품 배정에만) ·
    계약 종료 계정(D-427) = 계산하지 않고 안내 한 줄(실패 목록에 안 넣음)."""
    split = [j for j in jobs if j.split]
    aids = list(dict.fromkeys(j.aid for j in split))
    if not aids:
        return [], {}, {}
    try:
        ctx = CTX.load(args)
        inv = SCOPE.inventory(args.managed_output)
    except (FileNotFoundError, SeldocInputError) as exc:
        return [], {aid: {"reason": f"상품군 정산서 입력을 못 읽음 — {exc}", "products": []} for aid in aids}, {}
    accts = {SRC.aid_of(a): a for a in ctx.accts}
    expose = _store(args.managed_output, PID_STORE) or {}                     # 없음 = 계정마다 '이어받기 안 함' 로그
    amounts = _store(args.managed_output, LEDGER_AMOUNT_FILE)                 # 없음(None) = 계정마다 '블록 계약금 배정 안 함' 로그(D-447)
    out, failed, notes = [], {}, {}
    for aid in aids:
        if AC.ended(ctx, aid):
            on_log(f"{aid} {AC.ENDED} — 상품군 정산서 안 만듦(D-427)")
            continue
        try:
            if aid not in accts:
                raise SeldocInputError(f"{aid} 정산 자료 없음")
            mine = [j.contract for j in split if j.aid == aid]
            out += _account(ctx, accts[aid], [c.doc_id for c in mine], _products(judge, aid),
                            inv.get(aid) or {}, out_dir, (held or {}).get(aid, ()), notes.setdefault(aid, []), on_log, expose.get(aid),
                            _block(amounts, aid, mine))
        except Exception as exc:                                    # 계정 하나의 계산 오류 = 그 계정만 못 만듦(사유를 보고 · 삼키지 않음)
            failed[aid] = {"reason": _failed(exc), "products": getattr(exc, "items", [])}
            on_log(f"❌ {aid} 상품군 정산서 못 만듦 — {failed[aid]['reason']}")
    return out, failed, notes


def _block(amounts: dict | None, aid: str, contracts: list) -> tuple:
    """_account 의 block = (이 계정 {VID: 블록 계약금} | None(파일 없음), {만들 계약 문서ID: 계약금액}) (D-447)."""
    return (None if amounts is None else amounts.get(aid) or {}), {c.doc_id: c.amount for c in contracts}


def _store(folder, name: str) -> dict | None:
    """앱 ① 누적 파일(output 폴더) 읽기 — 폴더·파일 없음 = None(호출부가 계정마다 로그)."""
    p = Path(folder) / name if folder else None
    return json.loads(p.read_text(encoding="utf-8")) if p and p.is_file() else None


def _products(judge: dict, aid: str) -> dict:
    return (judge.get("상품") or {}).get(aid) or {}
