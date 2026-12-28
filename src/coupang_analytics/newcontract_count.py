"""신규계약자 셀독 정산(T-224) — 판 개수·계약일 전 몫. 입력 폴더의 판매분석·정산서·주문 자료만 읽는다(별건 `개수세기.py`·`자르기.py`·`체결일전.py` 이식).

판 개수 규칙(소유자 12-23 17:21 "로직을 소스코드에 반영해야 함")
  ① 옵션 = 그 계약 등록상품ID의 모든 옵션 + 앱이 그 계약으로 센 상품명(계약별결과 '일별 상품') — 실지급과 같은 범위
  ② 시작일 = 계약체결일(소유자 12-23 19:38) · 체결일 전 주문의 실지급 몫 = pre_sign() 이 뺌
  ③ 수량 = 일별 합 + (쿠팡 월 합계 − 그 달 일별 합)
  ④ 묶음 = 옵션 글자의 'N개·N개입·N세트·N박스·N팩'을 낱개로(단가표 '묶음 1개' 칸에 근거가 있는 상품은 1)
어긋나면 NewContractError 로 멈춘다(조용히 넘기지 않음)."""
from __future__ import annotations

import json
import re
from datetime import date, timedelta
from pathlib import Path

import openpyxl

from coupang_analytics import sales_history as H

FAST_LABEL = "빠른정산 계좌인출액"           # 정산서 '계산 근거' 줄 · 계약별결과 '앞 항목' 이름 머리
FAST_SHARE = "전체 빠른정산 몫"


class NewContractError(Exception):
    """입력이 틀리거나 규칙이 맞지 않음 — 이유에 행·파일·항목을 적는다."""


def need(ok: bool, why: str) -> None:
    if not ok:
        raise NewContractError(why)


def pack(product: str, option: str) -> int:
    """옵션 글자(상품명 뒤)의 'N개' = 한 번에 파는 낱개 수. 없으면 1."""
    words = (option[len(product):] if option.startswith(product) else option).split(",")
    n = [int(m.group(1)) for w in words if (m := re.fullmatch(r"\s*(\d+)\s*(?:개입|개|세트|박스|팩)\s*", w)) and int(m.group(1)) > 1]
    need(len(n) < 2, f"묶음 개수를 정할 수 없음: {option}")
    return n[0] if n else 1


def pid_map(daily: dict, months: dict) -> dict:
    """{VID: {등록상품ID}} — 옛 날짜 기록에는 ID가 없어 모든 날·달에서 모음."""
    out: dict = {}
    for rec in (*daily.values(), *months.values()):
        for v, o in rec["옵션"].items():
            if o.get("등록상품ID"):
                out.setdefault(str(v), set()).add(str(o["등록상품ID"]))
    return out


def count(daily: dict, months: dict, inside, start: str) -> dict:
    """{(VID, 상품명): [판매수량, 판매금액, 옵션 글자]} — start = 이 날부터('' = 전부)."""
    out: dict = {}

    def add(v, o, q, amt):
        e = out.setdefault((str(v), o["상품"][:60]), [0, 0, o["옵션"]])
        e[0] += q
        e[1] += amt
    for day, rec in daily.items():
        for v, o in rec["옵션"].items():
            if day >= start and inside(str(v)) and (o["판매수량"] or o["판매금액"]):
                add(v, o, o["판매수량"], o["판매금액"])
    for key, rec in months.items():
        a, z = rec["조회기간"]
        if not key.startswith("M:") or z < start:
            continue
        days = [d for d in daily if a <= d <= z]
        for v in {*rec["옵션"], *(v for d in days for v in daily[d]["옵션"])}:
            if not inside(str(v)):
                continue
            mine = [(d, daily[d]["옵션"][v]) for d in days if v in daily[d]["옵션"]]
            m = rec["옵션"].get(v) or {**mine[-1][1], "판매수량": 0, "판매금액": 0}
            q = m["판매수량"] - sum(o["판매수량"] for _, o in mine)
            amt = m["판매금액"] - sum(o["판매금액"] for _, o in mine)
            if q or amt:
                need(not any(d < start and o["판매수량"] for d, o in mine), f"{key} {v}: 월 합계 차이 {q}개가 계약일 앞·뒤 어느 쪽인지 모름")
                add(v, m, q, amt)
    return {k: e for k, e in out.items() if e[0] or e[1]}


def settled_qty(path: Path) -> tuple:
    """정산서 '상품별 판매'(정산 끝난 판매) 수량 합, 정산 중인 달이 있는지."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        q = sum(r[1] or 0 for r in wb["상품별 판매"].iter_rows(min_row=5, values_only=True) if r[0] and r[0] != "합계")
        wait = any("정산 중" in str(r[3]) for r in wb["월별 판매"].iter_rows(min_row=5, values_only=True) if r[0] and r[0] != "합계")
    finally:
        wb.close()
    return q, wait


def check(row: int, counted: int, before: int, settled: int, waiting: bool) -> None:
    """정산이 끝난 판매가 센 개수보다 많거나, 정산이 다 끝났는데 개수가 다르면 멈춤."""
    need(settled <= counted + before, f"{row}행: 쿠팡 정산 {settled}개 > 센 개수 {counted}개 — 원가에서 빠진 판매가 있음")
    need(waiting or settled == counted + before, f"{row}행: 정산이 끝났는데 쿠팡 정산 {settled}개 ≠ 센 개수 {counted}개")


class Sales:
    """한 계정의 판매분석 자료(입력 폴더 `판매분석_일별/`·`판매분석_기간/`)."""

    def __init__(self, folder: Path, aid: str):
        self.daily = H.load_account(folder, aid)
        p = folder / H.PERIOD_DIRNAME / f"{aid}.json"
        need(p.is_file(), f"판매 자료 없음: {H.PERIOD_DIRNAME}/{aid}.json")
        need(bool(self.daily), f"판매 자료 없음: {H.DIRNAME}/{aid}")
        self.months = json.loads(p.read_text(encoding="utf-8"))
        self.vp = pid_map(self.daily, self.months)


def scope(row: int, doc: str | None, result: dict, sales: Sales, signed: str, words: tuple):
    """계약 1건의 판매 범위 → inside(VID) = 이 계약 상품인가. result = 계약별결과의 그 계정 값."""
    daily, vp = sales.daily, sales.vp
    parts = result.get("배정") or {}
    pids = set(parts.get(doc) or result["관리상품"])
    app = result["묶음"][doc if doc in result["묶음"] else "전체"]["일별"]["상품"]   # {상품명: [수량, 금액]} 앱이 이 계약으로 센 판매
    other = {p for k, ps in parts.items() if k != doc for p in ps} - pids
    named = {str(v) for d, rec in daily.items() if d >= signed for v, o in rec["옵션"].items()
             if o["상품"][:60] in app and o["판매수량"] and not vp.get(str(v), set()) & other}

    def inside(v):
        return bool(vp.get(v, set()) & pids) or v in named
    mine: dict = {}
    for d, rec in daily.items():
        for v, o in rec["옵션"].items():
            if d >= signed and inside(str(v)):
                mine[o["상품"][:60]] = mine.get(o["상품"][:60], 0) + o["판매수량"]
    less = {n: (q, mine.get(n, 0)) for n, (q, _) in app.items() if mine.get(n, 0) < q}
    need(not less, f"{row}행: 앱이 센 개수보다 적음 {less}")
    lost = {(v, o["상품"][:30]) for d, rec in daily.items() if d >= signed for v, o in rec["옵션"].items()
            if o["판매수량"] and v not in vp and any(w in o["상품"] for w in words)}
    need(not lost, f"{row}행: 등록상품ID를 모르는 옵션의 판매 {lost}")
    return inside


def contract_sales(row: int, statement: Path, sales: Sales, inside, signed: str) -> dict:
    """계약 1건의 판매 {(VID, 상품명): [수량, 금액, 옵션 글자]} — 계약체결일부터 + 정산서 개수 점검."""
    out = count(sales.daily, sales.months, inside, signed)
    before = sum(o["판매수량"] for d, rec in sales.daily.items() if d < signed for v, o in rec["옵션"].items() if inside(str(v)))
    check(row, sum(e[0] for e in out.values()), before, *settled_qty(statement))
    return out


def has_pre_sales(sales: Sales, inside, signed: str) -> bool:
    """계약체결일 전에 이 계약 상품 판매가 있었는가."""
    return any(d < signed and o["판매수량"] and inside(str(v)) for d, rec in sales.daily.items() for v, o in rec["옵션"].items())


# ── 계약일 전 몫(정산서 '관리 상품 입금 내역') ──
def cut(path: Path, signed: str) -> tuple:
    """판매 기간 끝 < 계약일인 줄 → ({완료, 예정, 보류} 뺄 값, 걸친 줄, 빠른정산 금액, 줄 합)."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out, over, tot = {"완료": 0, "예정": 0, "보류": 0}, [], 0
    try:
        for r in wb["관리 상품 입금 내역"].iter_rows(min_row=5, values_only=True):
            if r[0] in (None, "합계"):
                break
            s, e, st, amt = str(r[1])[:10], str(r[2])[:10], str(r[5]), r[8] or 0
            tot += amt
            k = "보류" if "보류" in st else "예정" if "예정" in st else "완료"
            if e < signed:
                out[k] += amt
            elif s < signed:
                over.append((s, e, st, round(amt)))
        fast = sum(r[3] or 0 for r in wb["계산 근거"].iter_rows(min_row=5, values_only=True) if r[0] == FAST_LABEL)
    finally:
        wb.close()
    return {k: round(v) for k, v in out.items()}, over, round(fast), round(tot)


def start_cut(path: Path) -> str | None:
    """정산서가 이미 계약 체결일부터 잘린 형식(앱 D-471~D-473 · '판매 기간' 둘째 줄 '누적 시작 = …')이면 그 첫 줄, 아니면 None."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        for r in wb["정산서"].iter_rows(min_row=1, max_row=8, values_only=True):
            if "판매 기간" in r:
                text = str(r[r.index("판매 기간") + 1] or "")
                return text.split("\n")[0] if "\n누적 시작 = " in text else None
    finally:
        wb.close()
    return None


def fast_free(items: dict) -> int:
    """계약일 전에 끝난 판매 주의 관리 몫 항목(계약별결과 '앞 항목') 중 빠른정산 상환(±0)을 뺀 합 = 뺄 입금 완료."""
    return sum(v for q, v in items.items() if not q.startswith(FAST_LABEL) and q != FAST_SHARE)


# ── 계약체결일 전 주문(체결일이 낀 정산 주) ──
def rows_of(ws) -> tuple:
    """'주문ID' 머리글이 있는 시트 → ({칸 이름: 위치}, 자료 줄들). 두 줄 머리글이면 아랫줄 이름을 더함."""
    rows = list(ws.iter_rows(values_only=True))
    k = next((i for i, r in enumerate(rows) if "주문ID" in r), None)
    if k is None:
        return {}, []
    head = {str(c): i for i, c in enumerate(rows[k]) if c}
    body = rows[k + 1:]
    if body and not body[0][head["주문ID"]]:
        head = {str(c): i for i, c in enumerate(body[0]) if c} | head
        body = body[1:]
    return head, [r for r in body if r[head["주문ID"]]]


def _growth(settle: Path, aid: str, kind: str, monday: str) -> list:
    """로켓그로스 주정산 파일(같은 주 하나씩) — 주 끝이 monday 이후."""
    out: dict = {}
    for f in (*sorted((settle / "파일").glob(f"*{aid}_*로켓그로스_주정산_{kind}_*.xlsx")),
              *sorted((settle / "증빙").glob(f"**/*{aid}_*로켓그로스_주정산_{kind}_*.xlsx"))):
        m = re.search(r"_(\d{8})-(\d{8})\.xlsx$", f.name)
        if m and m[2] >= monday.replace("-", ""):
            out.setdefault((m[1], m[2]), f)
    return [f for _, f in sorted(out.items())]


def _sheets(path: Path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        return [rows_of(ws) for ws in wb]
    finally:
        wb.close()


def orders(settle: Path, aid: str, inside, signed: str, monday: str) -> list:
    """체결일 전에 결제하고 monday 이후에 정산된 주문 [(방식, 매출인식일, 판매금액, 정산금액)]."""
    out, ids = [], {}
    for f in sorted((settle / "검증자료" / "월자료").glob(f"*-{aid}/주문별매출_*.json")):
        if f.stem[-6:] >= monday[:7].replace("-", ""):
            for o in json.loads(f.read_text(encoding="utf-8"))["줄"]:
                if inside(str(o["vendorItemId"])) and o["paidDate"] < signed and (o["confirmDate"] or "") >= monday:
                    out.append(("윙", o["confirmDate"], o["productGmv"], o["apAmount"]))
    for f in _growth(settle, aid, "판매수수료", monday):
        for h, rows in _sheets(f):
            for r in rows:
                if str(r[h["발생일(결제완료일)"]])[:10] < signed and inside(str(r[h["옵션ID"]])):
                    # 정산대상액 = 매출금액 − 판매자할인쿠폰 − 판매수수료 − VAT(쿠팡 원본 · 수수료를 다시 빼지 않음 · 소유자 12-28 T-224 ①)
                    out.append(("로켓그로스", str(r[h["매출인식일"]])[:10], r[h["매출금액(A*B-C)"]], r[h["정산대상액"]]))
                    ids[str(r[h["주문ID"]]), str(r[h["옵션ID"]])] = 1
    for f in _growth(settle, aid, "입출고-배송비", monday) if ids else []:
        for h, rows in _sheets(f):
            fee = h.get("최종비용", h.get("할인적용가(A-B)"))
            for r in rows:
                if (str(r[h["주문ID"]]), str(r[h["옵션ID"]])) in ids if "옵션ID" in h else any(str(r[h["주문ID"]]) == a for a, _ in ids):
                    out.append(("로켓그로스", str(r[h["매출인식일"]])[:10], 0, -(r[fee] or 0) * 1.1))
    return out


def share(path: Path, found: list) -> dict:
    """주문들의 정산금액 → {완료, 예정, 보류}(정산서 입금 내역의 그 주·방식 줄 비율대로) — 100% 가 안 되면 멈춤."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        lines = [r for r in wb["관리 상품 입금 내역"].iter_rows(min_row=5, values_only=True) if r[0] not in (None, "합계")]
    finally:
        wb.close()
    out = {"완료": 0.0, "예정": 0.0, "보류": 0.0}
    for how, day, _, amt in found:
        hit = [r for r in lines if str(r[1])[:10] <= day <= str(r[2])[:10] and r[3] == how]
        need(sum(r[4] for r in hit) == 100, f"{path.name}: {how} {day} 주문의 입금 내역 줄 비율 합 ≠ 100% {[r[:6] for r in hit]}")
        for r in hit:
            out["보류" if "보류" in r[5] else "예정" if "예정" in r[5] else "완료"] += amt * r[4] / 100
    return {k: round(v) for k, v in out.items()}


def pre_sign(settle: Path, statement: Path, aid: str, inside, signed: str) -> dict | None:
    """체결일이 낀 주에 섞인 체결일 전 주문의 몫 {완료, 예정, 보류, 월별, 주문} — 없으면 None."""
    day = date.fromisoformat(signed)
    found = orders(settle, aid, inside, signed, str(day - timedelta(days=day.weekday())))
    if not found:
        return None
    months: dict = {}
    for _, d, gmv, _ in found:
        months[d[:7]] = months.get(d[:7], 0) + round(gmv)
    return {**share(statement, found), "월별": months, "주문": sum(1 for x in found if x[2] > 0)}
