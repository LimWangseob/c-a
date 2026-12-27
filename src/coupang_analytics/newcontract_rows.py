"""신규계약자 셀독 정산(T-224) — 계약 한 줄씩 정산서 숫자·판 개수·생산원가·회사 몫을 만든다(별건 `정산표만들기.py` 행 처리·`단가표.py`·`대장상품.py` 이식).

산식(소유자 12-23 16:54·17:06): 판매수익 = 쿠팡 실지급 − 판 개수(낱개) × 계약 단가 · 회사 몫 = max(판매수익, 0) × (1 − 계약자 비율) · 계약자 = 나머지.
계약일 기준(12-23 19:38): 판매 기간 끝이 계약일 전인 정산 줄은 뺌(빠른정산 계정 = 계약별결과 '앞 항목'에서 빠른정산 상환을 뺀 값),
체결일이 낀 주의 체결일 전 주문 몫도 뺌 · 계약일 전 판매가 있는 계약은 판매도 계약일부터(계약별결과 '일별').
정산서가 이미 체결일 기준(앱 D-471~D-473 형식)인데 위에서 뺄 값이 생기면 두 번 빼게 되므로 멈춤(어느 규칙으로 할지 = 소유자 결정 후보).
계정·상품·금액 조건은 코드에 없다(D-229) — 상품 이름·단가·배정·보상 처리는 모두 입력 표."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

from coupang_analytics import settlement_seldoc_source as SS
from coupang_analytics.newcontract_count import (Sales, contract_sales, count, cut, fast_free, has_pre_sales, need,
                                                pack, pre_sign, scope, start_cut)
from coupang_analytics.newcontract_input import Inputs

SHOW = 3                                   # 정산표 상품 칸 = 판매금액 큰 순 3개 + '외 N'
ZERO: dict[str, Any] = {"완료": 0, "예정": 0, "보류": 0, "월별": {}}


class Row(dict):
    """계약 1줄의 값(엑셀 정산서·정산표가 읽는 이름 그대로)."""


def _row(inp: Inputs, src: dict) -> Row:
    x = Row({"행": src["행"], "계약자": src["계약자"], "사업자": src["사업자"], "공급자": src["공급자"], "계약일": src["계약일"],
             "만기일": src["만기일"], "계약금액": src["계약금액"], "입금액": src["입금액"], "상품": src["상품"], "분배": src["수익분배"],
             "특이": src["특이"], "비율": src["비율"], "계정": src["계정"], "문서": src["문서"] or None, "정산서 파일": src["정산서 파일"],
             "상태": src["상태"], "회사몫": src["회사 몫 처리"], "확인": src["확인할 점"], "대표": src["대표"], "비고": src["비고"],
             "정산서계약금액": src["정산서 계약금액"], "목표": src["목표"], "목표글": src["목표 글"], "품목금액": src["품목 계약금액"],
             "기준일": src["기준일"] or inp.basis})
    x["품목"] = inp.items.get(x["행"]) or [(x["상품"] or "엑셀에 상품 없음", None, None)]
    if src["계약서 ID"]:
        x["계약서"] = SS.Contract(src["계약서 ID"], "", x["계약일"], x["만기일"], 0, None, None, src["계약서 제목"], src["계약서 계약자"],
                                  src["계약서 대표"], src["계약서 회사"])
    else:                                  # 계약서를 못 찾은 계약 = 엑셀 값으로 '상품 공급 계약'
        x["계약서"] = SS.Contract("", "", x["계약일"], x["만기일"], 0, None, None, "상품 공급 계약", x["사업자"], x["계약자"], x["공급자"])
    return x


def _result(inp: Inputs, x: Row) -> dict:
    return inp.results[x["계정"]]


def _daily(res: dict, doc: str | None) -> dict:
    return res["묶음"][doc if doc in res["묶음"] else "전체"]["일별"]


def _statement(inp: Inputs, x: Row, sales: Sales, run_log) -> None:
    """정산서 숫자 → 계약일 전 몫·체결일 전 주문을 뺀 pf."""
    path = inp.statement(x["정산서 파일"])
    pf = orig = SS.read_statement(path)
    x["원래"] = orig
    if not x["계약일"]:
        x["pf"] = pf
        return
    res = _result(inp, x)
    words = tuple(p.word for p in inp.prices.get(x["행"], ()))
    inside = scope(x["행"], x["문서"], res, sales, x["계약일"], words)
    x["inside"] = inside
    off, _, fast, _ = cut(path, x["계약일"])
    if fast and any(off.values()):         # 빠른정산 계정 = 상환(±0)을 뺀 앞 항목 합
        items = (res.get("앞 항목") or {}).get(x["문서"])
        need(items is not None, f"{x['행']}행: 빠른정산 계정인데 계약별결과에 '앞 항목'({x['문서']}) 없음 — 계약일 전 몫을 정할 수 없음")
        off["완료"] = fast_free(items)
    x["뺀값"] = off
    pre = pre_sign(inp.folder / "정산", path, x["계정"], inside, x["계약일"]) if has_pre_sales(sales, inside, x["계약일"]) else None
    x["일별"] = _daily(res, x["문서"]) if has_pre_sales(sales, inside, x["계약일"]) else None
    x["체결일전"] = pre
    started = start_cut(path)               # 앱이 이미 체결일부터 자른 정산서인데 여기서 또 뺄 값이 있음 = 두 번 뺌 → 규칙 정해질 때까지 멈춤
    need(not (started and (any(off.values()) or pre or x["일별"])),
         f"{x['행']}행: 정산서 {path.name} 가 이미 계약 체결일 기준(판매 기간 '{started}' · 앱 D-471~D-473)인데 이 단계가 또 뺄 값이 있음"
         f"(계약일 전 줄 {off} · 체결일 전 주문 {'있음' if pre else '없음'} · 계약일부터 판매 {'있음' if x['일별'] else '없음'}) — "
         "두 번 빼게 되므로 어느 규칙으로 할지 정해질 때까지 멈춤")
    pre = pre or ZERO
    done, due, hold = (n - off[k] - pre[k] for n, k in ((pf.done, "완료"), (pf.due, "예정"), (pf.hold, "보류")))
    pf = replace(pf, done=done, due=due, hold=hold, total=done + due + hold)
    if not x["일별"]:
        pf = replace(pf, months=[(ym, amt - pre["월별"].get(ym, 0), st) for ym, amt, st in pf.months])
    x["판매끝"] = max(sales.daily)
    if x["일별"]:                          # 계약일 전 판매가 있던 계약 — 판매도 계약일부터
        d, ym = x["일별"], x["계약일"][:7]
        head = sum(m[1] for m in pf.months if m[0] <= ym) - d["앞"][0]
        st = next((m[2] for m in pf.months if m[0] == ym), None)
        need(st is not None, f"{x['행']}행: 정산서 월별 판매에 계약 달 {ym} 줄 없음")
        pf = replace(pf, months=[(ym, head, st)] + [m for m in pf.months if m[0] > ym], period=f"{x['계약일']} ~ {inp.sales_end}",
                     products=sorted(((n, q, y) for n, (q, y) in d["상품"].items()), key=lambda t: -t[2]))
    run_log(x, orig, off, x["체결일전"])
    x["pf"] = pf


def _lump(inp: Inputs, x: Row) -> None:
    """보상 표에서 '정산서에서 뺄 계정'이 이 계정인 별도 보상 = 정산서 보상 줄은 비우고 문구만(정산표 아래 줄에 따로)."""
    hit = [b for b in inp.lumps if b["뺄 계정"] and b["뺄 계정"] == x["계정"]]
    if hit:
        need(len(hit) == 1, f"보상 표: 계정 {x['계정']} 이 두 줄 이상")
        x["pf"] = replace(x["pf"], extras=[])
        x["보상글"] = hit[0]["문구"]


def _cost(inp: Inputs, x: Row, sales: Sales) -> list | None:
    """계약체결일부터 판 상품별 {상품, 글자, 판매수량, 개수, 금액, 단가, 근거}(판매금액 큰 순). 단가표·수익분배가 없는 행 = None."""
    prices = inp.prices.get(x["행"])
    if not x["비율"] and prices is None:
        return None
    prices = prices or []
    sold = contract_sales(x["행"], inp.statement(x["정산서 파일"]), sales, x["inside"], x["계약일"])
    t: dict = {}
    for (_, n), (q, amt, opt) in sold.items():
        hit = [p for p in prices if p.word in n]
        need(bool(hit), f"{x['행']}행: 단가표에 없는 상품 '{n}'(단가표 '단가' 시트에 행·글자 추가)")
        p = hit[0]
        e = t.setdefault(p.name, {"상품": p.name, "글자": p.word, "대장": p.ledger, "판매수량": 0, "개수": 0, "금액": 0, "단가": p.price,
                                  "근거": p.why})
        k = 1 if p.single else pack(n, opt)
        e["판매수량"] += q
        e["개수"] += q * k
        e["금액"] += amt
    return sorted(t.values(), key=lambda e: -e["금액"])


def _share(x: Row, items: list) -> None:
    """수익분배 계약 = 생산원가·회사 몫. 단가 모르는 상품이 있으면 '단가 필요'(아는 원가만으로 실지급을 넘으면 회사 몫 0원 확정)."""
    pf = x["pf"]
    x["원가줄"] = items
    known = sum(round(e["개수"] * e["단가"]) for e in items if e["단가"] is not None)
    x["개수"], x["빠짐"] = sum(e["개수"] for e in items), [e["상품"] for e in items if e["단가"] is None]
    tot = pf.done + pf.due + pf.hold
    x["원가"] = known
    x["계산"] = not x["빠짐"] or tot <= known
    if x["계산"]:
        x["회사"] = round(max(tot - known, 0) * (1 - x["비율"]) + 1e-6)
    else:
        x["상태"] = "단가 필요"


def _sold_names(inp: Inputs, x: Row, sales: Sales) -> list:
    """단가표에 없는 행 = '대장 이름' 시트 글자로 계약일부터 팔린 상품의 대장 이름(판매금액 큰 순)."""
    inside = scope(x["행"], x["문서"], _result(inp, x), sales, x["계약일"], ())
    t: dict = {}
    for (_, name), (_, amt, _) in count(sales.daily, sales.months, inside, x["계약일"]).items():
        hit = [n for w, n in inp.names[x["행"]] if w in name]
        need(bool(hit), f"{x['행']}행: 대장 이름을 모르는 상품 '{name}'(단가표 '대장 이름' 시트에 추가)")
        t[hit[0]] = t.get(hit[0], 0) + amt
    return sorted(t, key=lambda n: -t[n])


def short(names: list) -> str:
    return ", ".join(names[:SHOW]) + (f" 외 {len(names) - SHOW}" if len(names) > SHOW else "")


def ledger_cell(inp: Inputs, rows: list, sales_of) -> None:
    """정산표 '상품' 칸 = 관리대장 이름(소유자 12-24 23:05) — 직접 적은 대장 상품 > 단가표 실적 > 대장 이름 시트 > 계약표 '상품'."""
    for x in rows:
        names = None
        if x["행"] in inp.ledger:
            names = inp.ledger[x["행"]]
        elif x.get("원가표"):
            names = [e["대장"] for e in x["원가표"]]
        elif x["행"] in inp.names and x.get("pf") is not None:
            names = _sold_names(inp, x, sales_of(x["계정"]))
        x["상품칸"] = short(names) if names else x["상품"]


def build_rows(inp: Inputs, run_log) -> list:
    """계약표 → [Row]. run_log(x, 원래 pf, 뺀 값, 체결일전) = 줄마다 로그."""
    cache: dict = {}

    def sales_of(aid: str) -> Sales:
        if aid not in cache:
            cache[aid] = Sales(inp.folder, aid)
        return cache[aid]
    rows = []
    for src in inp.rows:
        x = _row(inp, src)
        if x["정산서 파일"]:
            sales = sales_of(x["계정"])
            _statement(inp, x, sales, run_log)
            _lump(inp, x)
            if x["계약일"]:
                items = _cost(inp, x, sales)
                if items is not None:          # 판매수량·상품별 = 판매분석(정산 중 포함) — 정산 끝난 판매만 세면 0개로 보임
                    x["pf"] = replace(x["pf"], products=[(e["상품"], e["판매수량"], e["금액"]) for e in items])
                    x["판매분석"], x["원가표"] = True, items
                    if x["비율"]:
                        _share(x, items)
            else:
                need(not x["비율"] and x["행"] not in inp.prices, f"{x['행']}행: 계약일이 없어 판 개수를 셀 수 없음")
        rows.append(x)
    ledger_cell(inp, rows, sales_of)
    return rows


def check_rows(rows: list) -> list:
    """검산 재료 — [(무엇, 본 값, 맞음)]."""
    out: list[tuple] = []
    moved = [(x["행"], x["원래"].done + x["원래"].due + x["원래"].hold, x["pf"].done + x["pf"].due + x["pf"].hold,
              sum(x.get("뺀값", {}).values()) + sum((x.get("체결일전") or ZERO)[k] for k in ("완료", "예정", "보류"))) for x in rows if x.get("원래")]
    bad = [m for m in moved if m[1] - m[2] != m[3]]
    out.append(("계약마다 정산서 실지급 − 뺀 값(계약일 전 줄·체결일 전 주문) = 남은 실지급", f"{len(moved)}건 · 다름 {bad}", not bad))
    split = [(x["행"], x["회사"], x["pf"].done + x["pf"].due + x["pf"].hold - x["원가"]) for x in rows if "회사" in x]
    wrong = [s for s in split if s[1] < 0 or s[1] > max(s[2], 0)]
    out.append(("회사 몫 = 0 이상·판매수익 이하(수익분배 계산 계약)", f"{len(split)}건 · 벗어남 {wrong}", not wrong))
    cost = [(x["행"], x["원가"], sum(round(e["개수"] * e["단가"]) for e in x["원가줄"] if e["단가"] is not None)) for x in rows if "원가줄" in x]
    off = [c for c in cost if c[1] != c[2]]
    out.append(("생산원가 = Σ(상품 개수 × 계약 단가)", f"{len(cost)}건 · 다름 {off}", not off))
    return out
