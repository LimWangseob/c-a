"""위탁정산서(옛·새 형식)·셀독 정산서 누적 시작 = 관리대상 계약 체결일(D-471 · D-427 ③ 부분 대체 · 소유자 2026-12-23 19:39 "쿠팡 정산서도
계약체결일부터 누적이 되도록 수정해줘." · 19:52 질문 답).

- 기준일 = 그 계정의 관리대상 계약 중 가장 이른 체결일. 출처 순서(답 2 · 폴백 아님 = 소유자가 정한 순서 · 쓴 출처를 정산서에 적음):
  ① 셀독 계약 DB(`입력_셀독\\계약서_정밀분석_DB*.xlsx` '계약 통합' '계약일(서명일)') 중 '관리대상' 칸 = 관리대상이고 판정표
     (`셀독_계약상품군_판정.json` '계약')가 그 계정 '대상'으로 둔 계약 — 셀독 정산서와 같은 계약↔계정 짝(D-229 · D-398)
  ② 없으면 `정산서\\입력\\신규계약자_계약일.json`(신규계약자현황 엑셀 '신규계약' E열 '계약일' · 행 → 계정 짝 = AI 판정 근거 원문)
  ③ 둘 다 없으면 자르지 않음 — 정산서에 '계약일 없음 — 첫 판매부터'(확인 필요로 막지 않음).
- 자르기(답 3): 체결일 전에 결제한 관리 상품 주문 = 관리 판매·정산금에서 뺌. 방법 = 그 주문 줄의 등록상품ID·옵션ID 앞에 `PRE` 를 붙여
  '계약 전 결제' 상품(관리 밖)으로 바꾼 자료 보기를 만듦 → 정산 파일 줄·상품별 월별·판매분석 일별·기간·주문별매출을 쓰는 계산이 모두 그대로 관리 밖으로 셈.
  결제일 = 로켓그로스 정산 파일 '발생일(결제완료일)' · 윙 = 구매확정 달 주문별매출 paidDate(주문ID) · 매출인식일(구매확정일)이 체결일 전이면 결제도 전.
  결제일을 모르는 줄(매출인식일 ≥ 체결일) = 관리로 두고, 매출인식일이 체결일 뒤 LAG_SEEN 일 안이면 '확인 필요' 사유(조용히 넘기지 않음).
- 월 단위 공제·기간 합계만 있는 금액(광고·물류비·이용료·판매분석 기간 합계 등) = 계약 달 것은 통째로 넣음(일할 안 함 D-146) · 계약 달 앞 달 = 뺌 ·
  계약일 전에 끝난 지급 줄(판매 기간 끝 < 체결일) = 관리 몫 0(그 줄 판매 달 = PRE_YM).
"""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path

PRE = "계약전:"                   # '계약 전 결제' 표시 — 등록상품ID·옵션ID 앞에 붙임(관리 판정 자료 어디에도 없는 값 = 관리 밖)
PRE_YM = "0000-00"                # 계약일 전에 끝난 지급 줄의 판매 달 — 모든 달 창(≥ 2026-01) 밖 · 관리 비율 0
INPUT = "신규계약자_계약일.json"   # ② 출처(정산서 입력 폴더)
DB_GLOB = "계약서_정밀분석_DB*.xlsx"
JUDGE = "셀독_계약상품군_판정.json"
LAG_SEEN = 120                    # 결제→구매확정 지연 실측 최대 100일대(주문별매출 30,107줄 · 2026-12-23) — 이 안의 결제일 모르는 줄만 '확인 필요'
NO_DATE = "계약일 없음 — 첫 판매부터(셀독 계약 DB 관리대상 계약·신규계약자현황 모두 없음)"
P_SALES = ("윙 수량", "윙 판매액", "윙 정산금액", "로켓그로스 수량", "로켓그로스 매출금액", "로켓그로스 정산대상액", "판매자할인쿠폰",
           "판매수수료(VAT포함)")
P_SETTLE, P_AFTER = "쿠팡 정산금액 합계(부가비용 차감 전)", "물류비·보상 반영 후(광고비 등 계정 차감 전)"


@dataclass(frozen=True)
class Start:
    day: str = ""                 # 'YYYY-MM-DD' — 빈 값 = 계약일 없음(자르지 않음)
    how: str = NO_DATE            # 출처 글(정산서 표시)

    @property
    def month(self) -> str:
        return self.day[:7]


def _db_dates(seldoc_inputs: Path, notes: list) -> dict:
    """① {계정ID: (체결일, 문서ID)} — 판정표 '대상' + DB '관리대상' 계약 중 가장 이른 체결일."""
    from coupang_analytics import settlement_seldoc_source as SSRC     # 순환 import 피함(셀독 입력 모듈이 정산서 공통 자료를 import)
    dbs = sorted(p for p in seldoc_inputs.glob(DB_GLOB) if p.is_file())
    judge = seldoc_inputs / JUDGE
    if len(dbs) != 1 or not judge.is_file():
        notes.append(f"계약일 ① 못 읽음 — {seldoc_inputs} 계약 DB {len(dbs)}개(1개여야 함)·판정표 {'있음' if judge.is_file() else '없음'}")
        return {}
    contracts = SSRC.load_contracts(dbs[0])
    out: dict = {}
    for doc, j in (json.loads(judge.read_text(encoding="utf-8")).get("계약") or {}).items():
        c = contracts.get(doc)
        if j.get("판정") == "대상" and c is not None and c.managed and len(c.signed) == 10:
            aid = str(j.get("계정ID") or "")
            if aid and (aid not in out or (c.signed, doc) < out[aid]):
                out[aid] = (c.signed, doc)
    return out


def _sheet_dates(inputs: Path, notes: list) -> dict:
    """② {계정ID: (계약일, 근거)} — 정산서 입력 `신규계약자_계약일.json` '계정'."""
    p = inputs / INPUT
    if not p.is_file():
        notes.append(f"계약일 ② 파일 없음 — {p}")
        return {}
    got = json.loads(p.read_text(encoding="utf-8")).get("계정") or {}
    return {aid: (str(x["계약일"])[:10], str(x.get("근거") or "")) for aid, x in got.items() if len(str(x.get("계약일") or "")) >= 10}


def load(seldoc_inputs: Path | None, inputs: Path) -> tuple[dict, list]:
    """({계정ID: Start}, 못 읽은 출처 안내) — ① → ② 순서 · 둘 다 없는 계정은 사전에 없음(= `of` 가 Start() 계약일 없음)."""
    notes: list = []
    first = _db_dates(seldoc_inputs, notes) if seldoc_inputs is not None else {}
    if seldoc_inputs is None:
        notes.append("계약일 ① 셀독 입력 폴더 모름")
    out = {aid: Start(d, f"관리대상 계약 체결일 {d}(셀독 계약 DB 문서 {doc[:8]} · 판정표 대상)") for aid, (d, doc) in first.items()}
    for aid, (d, why) in _sheet_dates(inputs, notes).items():
        out.setdefault(aid, Start(d, f"계약일 {d}(신규계약자현황 E열 · {why})" if why else f"계약일 {d}(신규계약자현황 E열)"))
    return out, notes


def of(ctx, aid: str) -> Start:
    """그 계정 누적 시작 — 공통 자료(`settlement_statement_context.load`)가 채운 ctx.cstart · 없는 계정 = 계약일 없음."""
    got = (getattr(ctx, "cstart", None) or {}).get(aid)
    if got is not None:
        return got
    miss = getattr(ctx, "cstart_notes", None)
    return Start("", NO_DATE + (" · " + " · ".join(miss) if miss else ""))


# ── 자료 보기 바꾸기(계약 전 결제 = 관리 밖) ──
def wing_paid(orders: dict) -> dict:
    """주문별매출 {YYYYMM: 줄} → {주문ID: 결제일 'YYYY-MM-DD'}."""
    return {str(r["orderId"]): str(r["paidDate"])[:10] for rows in orders.values() for r in rows
            if r.get("orderId") is not None and r.get("paidDate")}


class Cut:
    """계정 하나의 자르기 — day = 체결일 · managed_pid(등록상품ID)·is_mv(옵션ID) = 바꾸기 전 관리 판정."""

    def __init__(self, day: str, wpaid: dict, managed_pid, is_mv):
        self.day, self.month = day, day[:7]
        self.wpaid, self.managed_pid, self.is_mv = wpaid, managed_pid, is_mv
        self.unknown: Counter = Counter()        # 결제일 모르는 관리 줄(LAG_SEEN 안) — 'n' 건수 · 'sales' 판매
        self.moved: Counter = Counter()          # 관리 밖으로 바꾼 정산 파일 줄 — 'n' · 'sales' · 'settle'

    def pre_row(self, f, r) -> bool:
        """정산 파일 줄이 체결일 전 결제 관리 주문인가."""
        if not (r.product_id and self.managed_pid(str(r.product_id))):
            return False
        rec = r.recognized or f.period_end
        if str(rec) < self.day:
            return True                          # 매출인식(구매확정)이 체결일 전 = 결제도 전
        paid = str(r.paid) if getattr(r, "paid", None) else self.wpaid.get(str(r.order_id)) if f.channel == "윙" else None
        if paid is None:
            if (rec - date.fromisoformat(self.day)).days < LAG_SEEN:
                self.unknown["n"] += 1
                self.unknown["sales"] += r.sales
            return False
        return paid < self.day

    def files(self, files: list) -> list:
        """정산 파일 → 계약 전 결제 관리 주문 줄의 등록상품ID·옵션ID 앞에 PRE(파일·줄은 새 사본 · 원본 그대로)."""
        out = []
        for f in files:
            rows = []
            for r in f.rows:
                if self.pre_row(f, r):
                    self.moved.update({"n": 1, "sales": r.sales, "settle": r.settle})
                    r = replace(r, product_id=PRE + str(r.product_id), option_id=PRE + str(r.option_id) if r.option_id else r.option_id)
                rows.append(r)
            out.append(replace(f, rows=rows))
        return out

    def prows(self, h: list, rows: list, pre: dict, opt2pid: dict) -> list:
        """상품별 월별(그 계정 줄) → 계약 달 앞 달의 관리 상품 줄 = 통째로 PRE · 계약 달부터 = 계약 전 결제 금액(pre {(달, 등록상품ID): Counter})을
        빼고 PRE 줄로 따로(물류비·재고 보상은 그 달 통째로 관리)."""
        ix = {c: h.index(c) for c in h}
        out = []
        for row in rows:
            pid = str(row[ix["등록상품ID"]])
            pid = opt2pid.get(pid[3:], pid) if pid.startswith("옵션 ") else pid
            ym = str(row[ix["월(매출인식)"]])[:7]
            if pid.startswith("(") or pid == "배송비" or not self.managed_pid(pid):
                out.append(row)
            elif ym < self.month:
                out.append(_with(row, ix, {"등록상품ID": PRE + pid, "상품명": self.tag(row[ix["상품명"]])}))
            elif (ym, pid) in pre:
                take = pre[(ym, pid)]
                out.append(_with(row, ix, {c: (row[ix[c]] or 0) - take[c] for c in (*P_SALES, P_SETTLE, P_AFTER)}))
                out.append(_with([None] * len(h), ix, {"계정": row[0], "월(매출인식)": row[ix["월(매출인식)"]], "등록상품ID": PRE + pid,
                                                       "상품명": self.tag(row[ix["상품명"]]), **{c: take[c] for c in (*P_SALES, P_SETTLE, P_AFTER)}}))
            else:
                out.append(row)
        return out

    def tag(self, name) -> str:
        return f"[계약 {self.day} 전 결제] {name or ''}".rstrip()

    def daily(self, daily: dict) -> dict:
        """판매분석 일별 {날짜: 기록} → 체결일 전 날의 관리 옵션 = PRE(판매분석 날짜 = 결제일)."""
        return {d: (self._opts(rec) if d < self.day else rec) for d, rec in daily.items()}

    def periods(self, periods: dict) -> dict:
        """판매분석 기간 합계 {'M:YYYY-MM'|'W:월요일': 기록} → 계약 달 앞 달·체결일 전에 끝난 주 = PRE · 계약 달·체결일 낀 주 = 통째로 관리."""
        def before(k: str) -> bool:
            if k.startswith("M:"):
                return k[2:9] < self.month
            return k.startswith("W:") and str(date.fromisoformat(k[2:12]) + timedelta(days=6)) < self.day
        return {k: (self._opts(rec) if before(k) else rec) for k, rec in periods.items()}

    def orders(self, orders: dict) -> dict:
        """주문별매출 {YYYYMM: 줄} → 결제일이 체결일 전인 관리 옵션 줄 = vendorItemId 앞에 PRE."""
        return {ym: [({**r, "vendorItemId": PRE + str(r["vendorItemId"])}
                      if r.get("vendorItemId") is not None and str(r.get("paidDate") or "")[:10] < self.day and self.is_mv(str(r["vendorItemId"]))
                      else r) for r in rows] for ym, rows in orders.items()}

    def _opts(self, rec: dict) -> dict:
        if not isinstance(rec, dict) or not isinstance(rec.get("옵션"), dict):
            return rec
        return {**rec, "옵션": {(PRE + str(v) if self.is_mv(str(v)) else v): o for v, o in rec["옵션"].items()}}

    def notes(self) -> list[str]:
        """정산서 '확인 필요' 사유 — 결제일 모르는 관리 줄."""
        if not self.unknown["n"]:
            return []
        return [f"확인 필요 — 체결일 {self.day} 뒤 {LAG_SEEN}일 안에 매출인식된 관리 주문 {self.unknown['n']}줄(판매 {self.unknown['sales']:,.0f}원)은 "
                f"결제일 자료가 없어(윙 주문별매출 그 달 없음·로켓그로스 결제완료일 칸 없음) 관리로 둠 — 계약 전 결제였으면 그만큼 많음(D-471)"]


def _with(row: list, ix: dict, vals: dict) -> list:
    out = list(row)
    for c, v in vals.items():
        out[ix[c]] = v
    return out


def pre_amounts(pairs, cut: Cut) -> dict:
    """정산집계와 같은 줄((파일, 줄) — `settlement_stats._order_rows`) 중 계약 전 결제 관리 줄 → {(매출인식 달, 등록상품ID): 상품별 월별 칸 Counter}."""
    out: dict = {}
    for f, r in pairs:
        if not str(r.product_id).startswith(PRE):
            continue
        day = r.recognized or f.period_end
        c = out.setdefault((f"{day:%Y-%m}", str(r.product_id)[len(PRE):]), Counter())
        w = f.channel == "윙"
        c.update({"윙 수량" if w else "로켓그로스 수량": r.qty, "윙 판매액" if w else "로켓그로스 매출금액": r.sales,
                  "윙 정산금액" if w else "로켓그로스 정산대상액": r.settle, "판매자할인쿠폰": r.coupon, "판매수수료(VAT포함)": r.fee,
                  P_SETTLE: r.settle, P_AFTER: r.settle})
    return out
