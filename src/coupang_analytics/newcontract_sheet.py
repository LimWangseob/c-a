"""신규계약자 셀독 정산(T-224) — 계약 1건 = 셀독 정산서 시트 1장(별건 `정산서양식.py` 이식 · 만기 표시 견본 분기는 뺌).
입력 칸(파란 글씨·노란 단가 칸)을 고치면 나머지가 수식으로 따라 바뀜(소유자 12-23 19:35).
build() → {이름: 칸 주소} = 정산표가 그 칸을 끌어다 씀(숫자를 두 곳에 적지 않음)."""
from __future__ import annotations

from dataclasses import replace
from datetime import date

from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Font, PatternFill

from coupang_analytics import settlement_seldoc_sheet as SH
from coupang_analytics.newcontract_count import need

WAIT, LOSS, MID, INPUT, YELLOW = "단가 확인 중", "D9795D", "A996D6", "1F4FD8", "FFF2CC"
SWON, YMD = '#,##0"원";-#,##0"원"', "yyyy-mm-dd"
put = SH.put
GUIDE = (("← 정산표로", "0563C1", None), ("노란 칸 = 계약 단가 입력", INPUT, YELLOW), ("파란 글씨 = 고칠 수 있는 값", INPUT, None),
         ("검정·보라 = 자동 계산(고치지 않음)", SH.GRAY, None), ("계약체결일 = 바꾸면 판매 자료를 다시 합산해야 함", SH.GRAY, None))


def day(text):
    return date.fromisoformat(text) if text else None


def solid(color):
    return PatternFill("solid", bgColor=color, fgColor=color)


def paint(ws, area, formula, fill=None, font=None, stop=False):
    ws.conditional_formatting.add(area, FormulaRule(formula=[formula], fill=solid(fill) if fill else None, font=Font(color=font) if font else None, stopIfTrue=stop))


def cards(ws, r, items):
    """카드 4개[(제목, 값·수식, 설명, 글자색, 서식)] — r~r+2행."""
    for k, (t, v, note, color, fmt) in enumerate(items):
        c = 1 + 5 * k
        put(ws, r, c, c + 4, t, size=9, bold=True, color=SH.GRAY, fill=SH.LIGHT, align="center", border=SH.CARD)
        put(ws, r + 1, c, c + 4, v, size=15, bold=True, color=color, fill=SH.LIGHT, fmt=fmt, align="center", border=SH.CARD)
        put(ws, r + 2, c, c + 4, note, size=8, color=SH.GRAY, fill=SH.LIGHT, align="center", border=SH.CARD)
    for rr, h in ((r, 14), (r + 1, 22), (r + 2, 13)):
        ws.row_dimensions[rr].height = h


def bar(ws, r, first, second, total):
    """20칸 막대 = 조건부 서식(보라 first ÷ total, 이어서 주황 second ÷ total · 0보다 크면 최소 1칸)."""
    def n(cell):
        return f"IF(ISNUMBER({cell}),IF({cell}>0,MAX(1,ROUND(20*{cell}/{total},0)),0),0)"
    for k in range(1, 21):
        ws.cell(r, k).fill = PatternFill("solid", fgColor=SH.LIGHT)
    paint(ws, f"A{r}:T{r}", f"COLUMN()<={n(first)}", SH.PURPLE, stop=True)
    if second:
        paint(ws, f"A{r}:T{r}", f"COLUMN()<={n(first)}+{n(second)}", LOSS)
    ws.row_dimensions[r].height = 12


# ── 아래쪽(입력이 있는 곳) — 먼저 써서 칸 주소를 모음 ──
def contract(ws, r, x, c, C):
    SH._section(ws, r, 1, 20, "계약 내용")

    def row(label, v, *, fmt=None, bold=False, color=SH.BLACK, c2=20):
        nonlocal r
        r += 1
        put(ws, r, 1, 5, label, bold=True, color=SH.GRAY, border=SH.THIN)
        put(ws, r, 6, c2, v, bold=bold, fmt=fmt, color=color, border=SH.THIN)
        return f"$F${r}"
    C["체결일"] = row("계약 체결일", day(x["계약일"]), fmt=YMD)
    row("계약", f"{c.title or '없음'} (계약자 {c.party or c.rep or '없음'} · 회사 {c.company or '없음'})")
    row("계약 기간", f"={C['체결일']}", fmt=YMD, c2=8)
    put(ws, r, 9, 9, "~", align="center", border=SH.THIN)
    C["만기일"] = f"$J${r}"
    put(ws, r, 10, 13, day(x["만기일"]) or "만기일 없음", fmt=YMD, color=INPUT, border=SH.THIN)
    put(ws, r, 14, 20, None, border=SH.THIN)
    if x.get("비고"):
        row("비고", x["비고"])
        ws.row_dimensions[r].height = SH._name_height(x["비고"], per_line=46)
    r += 1
    own = x.get("품목금액")                                         # own = 단가 없이 상품별 계약금액만 적힌 계약서
    if not own:                                                     # 계약 품목 표 = 앱 셀독 정산서와 같은 표(빈 단가·수량 = 담당자 입력 → 금액·합계 수식 · 소유자 12-30)
        r, C["품목"] = SH.item_table(ws, r, c.items)
        for rr, name, _ in C["품목"]:
            ws.row_dimensions[rr].height = SH._name_height(name or "", per_line=20)
        C["계약금액"] = row("계약금액", c.amount, fmt=SH.WON_VAT, color=INPUT)
    else:
        put(ws, r, 1, 5, "품목", bold=True, color=SH.GRAY, border=SH.THIN, rows=len(c.items) + 1)
        for c1, c2, t in ((6, 11, "품목"), (12, 16, "계약금액 (VAT 포함)"), (17, 20, "수량")):
            put(ws, r, c1, c2, t, size=9, bold=True, color=SH.GRAY, fill=SH.LIGHT, align="center")
        C["품목"], top = [], r + 1
        need(len(own) == len(c.items) and sum(own) == c.amount, f"{x['행']}행: 품목 계약금액 {own} ≠ 품목 수·계약금액 {c.amount}")
        for name, price, qty in c.items:
            r += 1
            put(ws, r, 6, 11, name, border=SH.THIN)
            put(ws, r, 12, 16, own[r - top], fmt=SH.WON, color=INPUT, align="right", border=SH.THIN)
            put(ws, r, 17, 20, "없음" if qty is None else qty, fmt=SH.EA, align="right", border=SH.THIN)
            ws.row_dimensions[r].height = SH._name_height(name, per_line=24)
        C["계약금액"] = row("계약금액", f"=SUM(L{top}:L{r})", fmt=SH.WON_VAT, color=SH.BLACK)
    if x.get("목표"):
        C["목표률"] = row("목표수익률", x["목표"][2] / 100, fmt='0%"  (계약금액 대비)"', color=INPUT)
        profit = f"ROUND({C['계약금액']}*{C['목표률']},0)"
        need(round(x["목표"][0] * x["목표"][2] / 100) == x["목표"][1], f"{x['행']}행: 목표 수익금 {x['목표'][1]} ≠ 목표 계약금액 × 목표 %")
        C["목표총액"] = row("목표 정산 총액", f"={C['계약금액']}+{profit}", fmt=SH.WON_GOAL, bold=True)
        C["도달율"] = row("목표 도달율", None, fmt='0.0%"  (쿠팡 실지급 ÷ 목표 정산 총액)"')
    else:
        text = x.get("목표글") or "없음"
        n, _, tail = text.partition("%")
        C["목표률"] = row("목표수익률", int(n) / 100 if tail else text, fmt=f'0%"{tail}"' if tail else "0%", color=INPUT)
    if x["비율"]:
        C["비율"] = row("수익분배", x["비율"], fmt='"계약자 "0%', bold=True, color=INPUT, c2=9)
        put(ws, r, 10, 13, f"=1-{C['비율']}", bold=True, fmt='"회사 "0%', border=SH.THIN)
        put(ws, r, 14, 20, "판매수익 기준", color=SH.GRAY, border=SH.THIN)
    else:
        row("수익분배", "없음")
    return r + 2


def summaries(ws, r, x, pf, basis, C):
    """쿠팡 판매 요약(왼쪽 · 판매 기간 = 계약체결일부터) + 쿠팡 정산 요약(오른쪽)."""
    SH._section(ws, r, 1, 9, "쿠팡 판매 요약")
    SH._section(ws, r, 12, 20, "쿠팡 정산 요약")
    put(ws, r + 1, 1, 3, "판매 기간", bold=True, color=SH.GRAY)
    put(ws, r + 1, 4, 6, f"={C['체결일']}", size=9, bold=True, fmt=YMD, align="right")
    put(ws, r + 1, 7, 9, day(x["판매끝"]), size=9, bold=True, fmt=f'"~ "{YMD}', align="right")
    put(ws, r + 2, 1, 4, "판매금액", bold=True, color=SH.GRAY)
    put(ws, r + 3, 1, 4, "판매수량", bold=True, color=SH.GRAY)
    for c1, c2, t in ((1, 3, "월"), (4, 5, "정산"), (6, 9, "판매금액(원)")):
        put(ws, r + 4, c1, c2, t, size=9, bold=True, color=SH.GRAY, fill=SH.LIGHT, align="center")
    k = r + 4
    for ym, amt, st in pf.months or [("없음", 0, "")]:
        k += 1
        put(ws, k, 1, 3, SH._month_label(ym, basis), size=9, align="center", border=SH.THIN)
        put(ws, k, 4, 5, st, size=9, align="center", border=SH.THIN)
        put(ws, k, 6, 9, amt, size=9, color=INPUT, fmt=SH.PLAIN, align="right", border=SH.THIN)
    C["판매금액"], C["판매수량"] = f"$E${r + 2}", f"$E${r + 3}"
    put(ws, r + 2, 5, 9, f"=SUM(F{r + 5}:F{k})", size=12, bold=True, color=SH.PURPLE, fmt=SH.WON, align="right")
    put(ws, r + 3, 5, 9, None, size=12, bold=True, fmt=SH.EA, align="right")
    left = k
    put(ws, r + 1, 12, 20, x.get("보상글") or "쿠팡 지급 기준 · 단위 원 (입금 예정은 바뀔 수 있음)", size=8, color=SH.GRAY)
    extra = [(f"보상 ({n})", v) for n, v in pf.extras] or [("보상", "따로 표시" if x.get("보상글") else 0)]
    k = r + 1
    for name, v in [("입금 완료", pf.done), ("입금 예정", pf.due), ("보류", pf.hold)] + extra:
        k += 1
        put(ws, k, 12, 16, name, bold=True, color=SH.GRAY, border=SH.THIN)
        put(ws, k, 17, 20, v, color=INPUT, fmt=SH.PLAIN, align="right", border=SH.THIN)
        ws.row_dimensions[k].height = SH._name_height(name, per_line=24)
    C.update(완료=f"$Q${r + 2}", 예정=f"$Q${r + 3}", 보류=f"$Q${r + 4}", 보상=f"$Q${r + 5}:$Q${k}", 실적=f"$Q${k + 1}")
    put(ws, k + 1, 12, 16, "정산 기준 실적", bold=True, color=SH.PURPLE, fill=SH.LIGHT)
    put(ws, k + 1, 17, 20, f"=SUM(Q{r + 2}:Q{k})", size=11, bold=True, color=SH.PURPLE, fill=SH.LIGHT, fmt=SH.PLAIN, align="right")
    k += 1
    return max(left, k) + 2


def goods(ws, r, x, pf, C):
    """상품 표 — 수익분배 계약 = 개수 × 계약 단가(노란 칸) = 원가."""
    cost = bool(x["비율"])
    items = x["원가줄"] if cost else [{"상품": n, "개수": q, "금액": a} for n, q, a in pf.products]
    items = items or [{"상품": "아직 판매 없음", "개수": 0, "금액": 0, "단가": None}]
    SH._section(ws, r, 1, 20, "판매한 상품과 생산원가" if cost else "판매한 상품")
    cols = ((1, 8, "상품"), (9, 10, "개수"), (11, 14, "쿠팡 판매금액(원)"), (15, 17, "계약 단가(원)"), (18, 20, "원가(원)")) if cost else ((1, 12, "상품"), (13, 15, "개수"), (16, 20, "쿠팡 판매금액(원)"))
    for c1, c2, t in cols:
        put(ws, r + 1, c1, c2, t, size=9, bold=True, color=SH.GRAY, fill=SH.LIGHT, align="center")
    a = r + 2
    for k, e in enumerate(items, a):
        for (c1, c2, _), v in zip(cols, (e["상품"], e["개수"], e["금액"])):
            put(ws, k, c1, c2, v, size=9, color=SH.BLACK if c1 == 1 else INPUT, fmt=None if c1 == 1 else SH.PLAIN, align="left" if c1 == 1 else "right", border=SH.THIN)
        if cost:
            frac = e["단가"] is not None and not float(e["단가"]).is_integer()
            put(ws, k, 15, 17, e["단가"], size=9, bold=True, color=INPUT, fill=YELLOW, fmt="#,##0.0#" if frac else SH.PLAIN, align="right", border=SH.THIN)
            put(ws, k, 18, 20, f'=IF(ISNUMBER(O{k}),ROUND(I{k}*O{k},0),IF(I{k}=0,0,"{WAIT}"))', size=9, fmt=SH.PLAIN, align="right", border=SH.THIN)
        ws.row_dimensions[k].height = SH._name_height(e["상품"], per_line=35 if cost else 52)
    z = a + len(items) - 1
    qty, amt = ("I", "K") if cost else ("M", "P")
    C["상품금액"] = f"${amt}${a}:${amt}${z}"
    ws[C["판매수량"].replace("$", "")].value = f"=SUM({qty}{a}:{qty}{z})"
    if cost:
        C["단가"], C["원가줄"] = f"$O${a}:$O${z}", f"$R${a}:$R${z}"
        C["빈단가"] = f"(ROWS({C['원가줄']})-COUNT({C['원가줄']}))"
        for rr, name, price in C["품목"]:                      # 계약 품목 단가 = 같은 단가 상품(여럿이면 단가표 글자가 품목 이름에 든 것)의 노란 칸을 따라감
            hit = [k for k, e in enumerate(items, a) if price is not None and e["단가"] is not None and round(e["단가"]) == round(price)]
            if len(hit) > 1:
                hit = [k for k in hit if items[k - a]["글자"] in name]
            if len(hit) == 1:
                ws.cell(rr, 11).value = f'=IF(ISNUMBER(O{hit[0]}),O{hit[0]},"계약서에 없음")'   # K = 품목 표 단가 칸(SH.ITEM_COLS)
    r = z + 1
    put(ws, r, 1, 20, f'=IF(SUM({C["상품금액"]})=SUM({C["판매금액"]}),"","상품별 = 쿠팡 판매분석 기준, 월별 = 쿠팡 정산 기준이라 합계가 조금 다를 수 있음")', size=8, color=SH.GRAY)
    return r + 2


# ── 위쪽(카드) — 전부 수식 ──
def two_parts(ws, C):
    """① 계약금액 = 회수한 원금 + 회수 못 한 원가 + 안 팔린 상품 원금 ② 판매수익 분배 → 계약자가 받을 금액. 생산원가 칸(F13)이 숫자일 때만 계산."""
    amt, r = C["계약금액"], C["비율"]
    known = f"SUM({C['원가줄']})"

    def on(f):
        return f'=IF(ISNUMBER($F$13),{f},"{WAIT}")'
    co = f"ROUND(MAX($K$13,0)*(1-{r}),0)"

    def won(v):
        return f'TEXT({v},"#,##0")&"원"'
    SH._section(ws, 4, 1, 20, "① 원금 회수")
    cards(ws, 5, [("계약금액", f"={amt}", "투입한 원금", SH.BLACK, SWON), ("회수한 원금", on("MIN(MAX($A$13,0),$F$13)"), "판매한 상품 원가 중 회수", SH.PURPLE, SWON),
                  ("회수 못 한 원가", on("$F$13-$F$6"), "원가보다 적게 받은 금액", SH.BLACK, SWON),
                  ("안 팔린 상품 원금", on("MAX($A$6-$F$13,0)"), f'=IF(ISNUMBER($F$13),IF($F$13>$A$6,"판 원가가 계약금액을 "&{won("$F$13-$A$6")}&" 넘음",IF({C["빈단가"]}>0,"단가 아는 상품만","계약금액 − 판매한 상품 원가")),"계약금액 − 판매한 상품 원가")', SH.BLACK, SWON)])

    def pct(v):
        return f'TEXT({v}/$A$6,"0.0%")'
    put(ws, 8, 1, 7, f'="원금 회수율  "&IF(ISNUMBER($F$6),{pct("$F$6")},"{WAIT}")', bold=True)
    put(ws, 8, 8, 20, f'=IF(ISNUMBER($F$6),"보라 = 회수 "&{pct("$F$6")}&"   ·   "&IF($K$6>0,"주황 = 회수 못 함 "&{pct("$K$6")}&"   ·   ","")&"연한 색 = 안 팔림 "&TEXT(IF($F$13>$A$6,0,1-ROUND($F$6/$A$6,3)-ROUND($K$6/$A$6,3)),"0.0%"),"노란 칸에 단가를 입력하면 표시")', size=8, color=SH.GRAY, align="right")
    bar(ws, 9, "$F$6", "$K$6", "$A$6")
    SH._section(ws, 11, 1, 20, "② 판매수익 분배")
    goal = C["목표률"]
    cards(ws, 12, [("쿠팡 실지급", f"={C['실적']}", "수수료·광고비·배송비 뺀 금액", SH.BLACK, SWON),
                   ("생산원가 (빼기)", f'=IF(OR({C["빈단가"]}=0,$A$13<={known}),{known},"{WAIT}")', f'=IF(AND(ISNUMBER($F$13),{C["빈단가"]}>0),"단가 아는 상품만","판매 개수 × 계약 단가")', SH.BLACK, SWON),
                   ("판매수익 (남은 돈)", on("$A$13-$F$13"), '=IF(ISNUMBER($K$13),IF($K$13>0,"나누는 금액","나눌 수익 없음"),"실지급 − 생산원가")', SH.PURPLE, SWON),
                   ("수익률", on('IF($F$13>0,$K$13/$F$13,"-")'), f'=IF(ISNUMBER({goal}),"목표 "&ROUND({goal}*100,1)&"%","계약서에 목표 숫자 없음")', SH.BLACK, "0.0%;-0.0%")])
    n = min(16, max(4, round(20 * ws[r.replace("$", "")].value)))
    for c1, c2, who, share, fill, font in ((1, n, f'"계약자 "&ROUND({r}*100,1)&"%"', f"MAX($K$13,0)-{co}", SH.PURPLE, "FFFFFF"), (n + 1, 20, f'"회사 "&ROUND((1-{r})*100,1)&"%"', co, MID, SH.BLACK)):
        put(ws, 16, c1, c2, f'={who}&"   "&IF(ISNUMBER($K$13),{won(share)},"{WAIT}")', size=10 if c2 - c1 > 3 else 8, bold=True, color=SH.GRAY, fill=SH.LIGHT if c1 == 1 else "F3F0FA", align="center")
        paint(ws, f"{ws.cell(16, c1).coordinate}:{ws.cell(16, c2).coordinate}", "IF(ISNUMBER($K$13),$K$13>0,FALSE)", fill, font)
    put(ws, 18, 1, 11, "계약자가 받을 금액  (① 회수한 원금 + ② 수익 몫)", size=11, bold=True, color="FFFFFF", fill=SH.PURPLE)
    put(ws, 18, 12, 20, on(f"$A$13-{co}"), size=15, bold=True, color="FFFFFF", fill=SH.PURPLE, fmt=SWON, align="right")
    put(ws, 19, 1, 20, f'=IF(ISNUMBER($F$13),"회수한 원금 "&{won("$F$6")}&" + 수익 몫 "&{won(f"MAX($K$13,0)-{co}")},"노란 칸에 단가를 입력하면 계산")&"   ·   쿠팡 실지급 중 입금 완료 "&{won(C["완료"])}&", 입금 예정 "&{won(C["예정"])}&"(바뀔 수 있음)"&IF({C["보류"]}<>0,", 보류 "&{won(C["보류"])},"")', size=8, color=SH.GRAY)
    paint(ws, "K6:O6", "IF(ISNUMBER($K$6),$K$6>0,FALSE)", font=LOSS)
    paint(ws, "K13:O13", "IF(ISNUMBER($K$13),$K$13<0,FALSE)", font=LOSS)
    for k, h in ((3, 5), (8, 16), (10, 6), (15, 3), (16, 18), (17, 4), (18, 24), (19, 13), (20, 6)):
        ws.row_dimensions[k].height = h
    C.update(실지급="$A$13", 원가="$F$13", 받을="$L$18")


def one_part(ws, x, C):
    """수익분배 없는 계약 — 목표가 있으면 목표 대비, 없으면 원금 대비 실지급."""
    amt, got = C["계약금액"], C["실적"]
    if x.get("목표"):
        total, word = C["목표총액"], "목표 도달율"
        items = [("목표 정산 총액", f"={total}", "계약금액 + 목표수익금", SH.BLACK, SWON), ("정산 기준 실적", f"={got}", "쿠팡 정산 기준", SH.PURPLE, SWON),
                 (word, "=$F$5/$A$5", "실적 ÷ 목표 정산 총액", SH.PURPLE, "0.0%"), ("남은 금액", "=MAX($A$5-$F$5,0)", "목표까지 남은 금액", SH.BLACK, SWON)]
    else:
        total, word = amt, "원금 대비 실지급"
        items = [("계약금액", f"={amt}", "투입한 원금", SH.BLACK, SWON), ("쿠팡 실지급", f"={got}", "쿠팡 정산 기준", SH.PURPLE, SWON),
                 (word, "=$F$5/$A$5", "쿠팡 실지급 ÷ 계약금액", SH.PURPLE, "0.0%"), ("판매금액", f"={C['판매금액']}", "계약체결일부터", SH.BLACK, SWON)]
    cards(ws, 4, items)
    put(ws, 7, 1, 7, f'="{word}  "&TEXT($K$5,"0.0%")', bold=True)
    put(ws, 7, 8, 20, '=TEXT($F$5,"#,##0")&"원 / "&TEXT($A$5,"#,##0")&"원"', size=8, color=SH.GRAY, align="right")
    bar(ws, 8, "$F$5", None, "$A$5")
    for k, h in ((3, 5), (7, 16), (9, 6)):
        ws.row_dimensions[k].height = h


def build(ws, x, basis, issued):
    pf = replace(x["pf"], label=f"{x['사업자']} (대표 {x.get('대표') or x['계약자']})")
    for k in range(20):
        ws.column_dimensions[chr(65 + k)].width = 4.6
    c = replace(x["계약서"], amount=x["목표"][0] if x.get("목표") else x.get("정산서계약금액") or x["계약금액"], items=[tuple(i) for i in x["품목"]])
    C, start = {}, 21 if x["비율"] else 10
    put(ws, 1, 1, 20, SH.SHEET, size=20, bold=True, color=SH.PURPLE)
    put(ws, 2, 1, 20, f"계약자  {pf.label}     기준일  {basis}     발행일  {issued}", color=SH.GRAY)
    ws.row_dimensions[1].height = 27
    r = contract(ws, start, x, c, C)
    r = summaries(ws, r, x, pf, basis, C)
    r = goods(ws, r, x, pf, C)
    if C.get("도달율"):
        ws[C["도달율"].replace("$", "")].value = f"={C['실적']}/{C['목표총액']}"
    if x["비율"]:
        two_parts(ws, C)
    else:
        one_part(ws, x, C)
    put(ws, r, 1, 20, SH.FOOT, size=9, color=SH.GRAY, align="center")
    used = {k for m in ws.merged_cells.ranges for k in range(m.min_row, m.max_row + 1)}
    for k in range(2, r + 1):                                 # 빈 줄 = 좁게, 나머지 = 15 → A4 1장에 크게
        d = ws.row_dimensions[k]
        if k not in used and k >= start:
            d.height = 7
        elif d.height is None:
            d.height = 15
    SH._page(ws, r)
    ws.column_dimensions["V"].width = 44                       # 인쇄 범위 밖 안내
    for k, (t, color, fill) in enumerate(GUIDE, 1):
        put(ws, k, 22, 22, t, size=9, color=color, fill=fill)
    ws["V1"].hyperlink = "#'정산표'!A1"
    return C
