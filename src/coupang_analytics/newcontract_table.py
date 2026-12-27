"""신규계약자 셀독 정산(T-224) — 엑셀 1개 = 정산표 + 계약별 셀독 정산서 시트 + '계산 방법·확인'(별건 `정산표만들기.py` 표 부분 이식).
숫자는 정산서 시트에만 있고 정산표는 그 칸을 수식으로 끌어옴(소유자 12-23 19:35)."""
from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.properties import PageSetupProperties

from coupang_analytics.newcontract_sheet import build

F = "맑은 고딕"
THIN = Side(style="thin", color="D9D9D9")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAD = ["엑셀 행", "계약자", "사업자", "쿠팡 계정", "계약일", "만기일", "계약금액", "상품\n(관리대장 기준)", "수익분배", "계약자 비율", "판매금액\n(계약일 이후)",
        "입금 완료", "입금 예정", "보류", "쿠팡 실지급\n(완료+예정+보류)", "판 개수\n(낱개)", "생산원가\n(개수×계약 단가)", "판매수익\n(실지급−원가)", "수익률\n(수익÷원가)",
        "계약자가\n받을 금액", "회사 몫", "상태", "계약서의 회사 몫 처리", "확인할 점", "셀독 정산서"]
WID = [7, 9, 17, 14, 11, 11, 13, 30, 8, 8, 14, 13, 13, 11, 15, 9, 14, 14, 10, 14, 13, 11, 24, 58, 11]
FILL = {"정산": None, "단가 필요": "FCE4D6", "분배 없음": "F2F2F2", "합쳐서 정산": "F2F2F2", "실지급 없음": "FFF8E1", "자료 없음": "FDE9E7"}
TOP = 4
TABLE = "정산표"


def lit(text):
    """수식 안에 넣는 글 — 엑셀은 글 하나가 255자까지라 나눠 이음."""
    t = str(text).replace('"', '""')
    return "&".join(f'"{t[k:k + 200]}"' for k in range(0, len(t), 200)) or '""'


def _line(ws, i, x):
    """정산표 한 줄 — 정산서가 있으면 그 칸을 끌어옴."""
    C = x.get("칸")

    def at(n):
        return f"'{x['시트']}'!{C[n]}"
    v = [x["행"], x["계약자"], x["사업자"], x.get("계정", ""), x["계약일"], x["만기일"], x["계약금액"], x["상품칸"], x["분배"], x["비율"]]
    note = x.get("확인", "")
    if C:
        v[4] = f'=TEXT({at("체결일")},"yyyy-mm-dd")'
        v[5] = f'=IF(ISNUMBER({at("만기일")}),TEXT({at("만기일")},"yyyy-mm-dd"),"")'
        v[6] = f"={at('계약금액')}"                              # 계약금액 = 계약서(소유자 12-24 16:26) = 정산서 칸
        v += [f"={at('판매금액')}", f"={at('완료')}", f"={at('예정')}", f"={at('보류')}", f"=SUM(L{i}:N{i})"]
        if x["비율"]:
            v[8] = f'=ROUND({at("비율")}*100,1)&":"&ROUND((1-{at("비율")})*100,1)'
            v[9] = f"={at('비율')}"
            v[14] = f"={at('실지급')}"
            v += [f"={at('판매수량')}", f'=IF(ISNUMBER({at("원가")}),{at("원가")},"단가 필요")', f'=IF(ISNUMBER(Q{i}),O{i}-Q{i},"")', f'=IF(ISNUMBER(Q{i}),IF(Q{i}>0,R{i}/Q{i},""),"")',
                  f'=IF(ISNUMBER(Q{i}),O{i}-U{i},"")', f'=IF(ISNUMBER(Q{i}),ROUND(MAX(R{i},0)*(1-J{i}),0),"")']
            sheet = f"'{x['시트']}'!"
            empty = C["빈단가"].replace("$R", sheet + "$R").replace(":" + sheet, ":")
            note = f'=IF(V{i}="단가 필요","단가 필요 "&{empty}&"개(정산서의 노란 칸)"&{lit(". " + note if note else "")},{lit(note)})'
            state = f'=IF(ISNUMBER(Q{i}),IF(O{i}=0,"실지급 없음","정산"),"단가 필요")'
        else:
            v += [None] * 6
            state = x["상태"]
    else:
        if x["상태"] == "합쳐서 정산":                      # 다른 줄 계약금액에 이미 들어 있음 → 두 번 세지 않음
            v[6] = 0
        v += [None] * 11
        state = x["상태"]
    v += [state, x.get("회사몫", ""), note, "정산서 보기" if C else None]
    for k, y in enumerate(v, 1):
        e = ws.cell(i, k, y)
        e.font = Font(name=F, size=9, bold=k in (20, 21))
        e.border = BOX
        e.alignment = Alignment(vertical="center", wrap_text=k in (3, 8, 22, 23, 24), horizontal="center" if k in (1, 2, 4, 5, 6, 9, 10, 22, 25) else None)
        if k == 10:
            e.number_format = "0%"
        elif k == 19:
            e.number_format = "0.0%;[Red]-0.0%"
        elif k == 7 or 11 <= k <= 21:
            e.number_format = "#,##0;[Red]-#,##0"
    txt = max(len(str(x.get("확인", ""))) / 42, len(str(x["상품칸"])) / 21, len(str(x.get("회사몫", ""))) / 17, 1)
    ws.row_dimensions[i].height = 14 * (int(txt) + 1)
    if C:
        e = ws.cell(i, 25)
        e.hyperlink = f"#'{x['시트']}'!A1"
        e.font = Font(name=F, size=9, color="0563C1", underline="single")


def _totals(ws, i, last):
    i += 1
    ws.cell(i, 1, "합계 — 계산한 계약")
    ws.cell(i + 1, 1, "합계 — 단가 필요한 계약")
    ws.cell(i + 2, 1, "합계 — 분배 없음('-'·빈 칸)")
    st = f"$V${TOP + 1}:$V${last}"
    for k in (*range(11, 19), 20, 21):
        c = L(k)
        rg = f"{c}{TOP + 1}:{c}{last}"
        ws.cell(i, k, f'=SUMIF({st},"정산",{rg})+SUMIF({st},"실지급 없음",{rg})')
        if k <= 16:
            ws.cell(i + 1, k, f'=SUMIF({st},"단가 필요",{rg})')
        if k <= 15:
            ws.cell(i + 2, k, f'=SUMIF({st},"분배 없음",{rg})')
    for rr in (i, i + 1, i + 2):
        for k in range(1, len(HEAD) + 1):
            e = ws.cell(rr, k)
            e.font = Font(name=F, size=10, bold=True)
            e.fill = PatternFill("solid", fgColor="EDE7F6")
            e.border = BOX
            e.number_format = "#,##0;[Red]-#,##0"
    return i


def _lumps(ws, i, lumps):
    if not lumps:
        return
    n = i + 4
    ws.cell(n, 1, "계약별로 나눌 수 없는 쿠팡 별도 보상(위 합계에 없음)").font = Font(name=F, size=10, bold=True, color="5B3FA0")
    for b in lumps:
        n += 1
        ws.cell(n, 2, b["계약자"])
        ws.cell(n, 3, b["내용"])
        ws.cell(n, 15, b["금액"])
        if b["비율"]:
            ws.cell(n, 10, b["비율"]).number_format = "0%"
            ws.cell(n, 20, f"=ROUND(O{n}*J{n},0)")
            ws.cell(n, 21, f"=O{n}-T{n}")
        ws.cell(n, 24, b["설명"]).alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[n].height = 28
        for k in range(1, 25):
            e = ws.cell(n, k)
            e.font = Font(name=F, size=9)
            if k in (15, 20, 21):
                e.number_format = "#,##0;[Red]-#,##0"


def _methods(wb, methods):
    w2 = wb.create_sheet("계산 방법·확인")
    w2.column_dimensions["A"].width, w2.column_dimensions["B"].width = 26, 120
    for n, (a, b) in enumerate(methods, 1):
        for k, t in ((1, a), (2, b)):
            e = w2.cell(n, k, t)
            e.font = Font(name=F, size=10, bold=k == 1, color="5B3FA0" if k == 1 else "000000")
            e.alignment = Alignment(wrap_text=True, vertical="top")
        w2.row_dimensions[n].height = 16 * max(1, -(-int(sum(1.7 if ord(ch) > 0x2E80 else 1 for ch in b)) // 118) + b.count("\n"))
    w2.sheet_view.showGridLines = False


def write(path: Path, rows: list, inp) -> Path:
    """엑셀 1개 저장 → 경로."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = TABLE
    ws["A1"] = "신규계약자 셀독 정산표"
    ws["A1"].font = Font(name=F, size=16, bold=True, color="5B3FA0")
    ws["A2"] = (f"기준 = 쿠팡 정산 자료 {inp.basis}(판매 {inp.sales_end[5:]}까지) · 계약체결일부터 판매분 · 단위 원 · 회사 몫 = (쿠팡 실지급 − 판 개수 × 계약 단가) × 회사 비율 · "
                "입금 예정은 쿠팡이 확정하면 바뀜 · 숫자는 각 정산서 시트에서 고침(단가 = 노란 칸) → 이 표도 자동으로 바뀜")
    ws["A2"].font = Font(name=F, size=9, color="595959")
    for k, (t, w) in enumerate(zip(HEAD, WID, strict=True), 1):
        e = ws.cell(TOP, k, t)
        e.font = Font(name=F, size=9, bold=True, color="FFFFFF")
        e.fill = PatternFill("solid", fgColor="5B3FA0")
        e.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        e.border = BOX
        ws.column_dimensions[L(k)].width = w
    ws.row_dimensions[TOP].height = 32
    for x in rows:                                             # 정산서를 먼저 만들고 정산표는 그 칸을 끌어옴
        if x.get("pf"):
            x["시트"] = f"{x['행']}_{x['계약자']}"
            x["칸"] = build(wb.create_sheet(x["시트"]), x, x["기준일"], inp.issued)
    i = TOP
    for x in rows:
        i += 1
        _line(ws, i, x)
    last = i
    for word, color in FILL.items():                           # 상태가 바뀌면 줄 색도 바뀜
        if color:
            ws.conditional_formatting.add(f"A{TOP + 1}:Y{last}", FormulaRule(formula=[f'$V{TOP + 1}="{word}"'], fill=PatternFill("solid", bgColor=color, fgColor=color)))
    i = _totals(ws, i, last)
    _lumps(ws, i, inp.lumps)
    ws.freeze_panes = ws.cell(TOP + 1, 4)
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation, ws.page_setup.paperSize = "landscape", ws.PAPERSIZE_A3
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.print_title_rows = f"{TOP}:{TOP}"
    _methods(wb, inp.methods)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path
