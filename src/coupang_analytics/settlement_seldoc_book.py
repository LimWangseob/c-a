"""셀독 정산서 파일 1개 = 계약자(계정) 1명(D-492 · T-228) — 첫 시트 '전체 요약' + 계약마다 지금 1장 양식 시트(진행 중 먼저 · 종료 뒤).

- 전체 요약 = 계약마다 한 줄(계약일·만료일·상태 진행 중/종료·계약금액·목표 정산 총액·실적·도달율·남은 금액) + 합계 줄.
  금액 칸 = 그 계약 시트 칸을 가리키는 수식(계약 시트 입력 칸을 채우면 요약도 따라 바뀜 · D-502) · 합계 = SUM · 합계 도달율 = 실적 합 ÷ 목표 합.
- 상태 = `settlement_seldoc_source.state`(만료일이 기준일 앞 = 종료) · 순서 = 진행 중 → 종료, 그 안에서 계약일·문서ID 순.
- 계약 미배정 상품은 넣지 않음(D-221 ② · 계약 시트만 만들고 미배정 위탁 장은 읽지 않음).
- 내부용 글자(출처·확인 필요·D번호) 없음(D-221 ②).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import openpyxl
from openpyxl.styles import Border, Side

from coupang_analytics import settlement_seldoc_sheet as SH
from coupang_analytics.settlement_seldoc_source import ENDED, Contract, Perf

SUMMARY = "전체 요약"
COLS = (("계약", 30), ("계약일", 12), ("만료일", 12), ("상태", 9), ("계약금액", 15), ("목표 정산 총액", 16), ("실적", 15), ("도달율", 10),
        ("남은 금액", 15))
FOOT = "계약마다 다음 시트에 셀독 정산서 1장씩 있습니다. 판매·정산 세부 내역은 위탁정산서를 참고하세요."
TOTAL_LINE = Border(top=Side(style="medium", color=SH.PURPLE))


@dataclass
class Part:
    contract: Contract
    perf: Perf
    state: str                 # 진행 중 | 종료
    note: str = ""             # 판정표 '비고'
    paid: int | None = None    # 투자형 지급 완료(카드 바뀜)


def order(parts: list) -> list:
    """진행 중 먼저 · 종료 뒤(D-492 ③) · 그 안 = 계약일 → 문서ID."""
    return sorted(parts, key=lambda p: (p.state == ENDED, p.contract.signed, p.contract.doc_id))


def label(c: Contract) -> str:
    """요약 줄 계약 이름 = 첫 품목[외 N] · 품목 없음 = 문서 제목."""
    if c.items and c.items[0][0]:
        return c.items[0][0] + (f" 외 {len(c.items) - 1}" if len(c.items) > 1 else "")
    return c.title or "계약"


def titles(parts: list) -> list[str]:
    """시트 이름 = 계약일 yymmdd_첫 품목[외N](지금 파일 이름 꼴) · 엑셀 금지 글자 뺌 · 31자 · 겹치면 뒤에 -2, -3."""
    out: list[str] = []
    for p in parts:
        c = p.contract
        first = c.items[0][0] if c.items and c.items[0][0] else "품목없음"
        base = f"{c.signed[2:].replace('-', '')}_{first}" + (f"외{len(c.items) - 1}" if len(c.items) > 1 else "")
        base = re.sub(r"[\[\]:*?/\\']+", "_", re.sub(r"\s+", "_", base)).strip("_")[:28] or "계약"
        name, k = base, 2
        while name in out or name == SUMMARY:
            name, k = f"{base}-{k}", k + 1
        out.append(name)
    return out


def _ref(title: str, cell: str) -> str:
    return "='" + title.replace("'", "''") + f"'!{cell}"


def _summary(ws, who: str, parts: list, names: list, refs: list, basis: str, issued: str) -> None:
    put = SH.put
    for k, (_, w) in enumerate(COLS, 1):
        ws.column_dimensions[chr(64 + k)].width = w
    put(ws, 1, 1, len(COLS), f"{SH.SHEET} {SUMMARY}", size=20, bold=True, color=SH.PURPLE)
    put(ws, 2, 1, len(COLS), f"계약자  {who}     기준일  {basis}     발행일  {issued}     계약  {len(parts)}건", color=SH.GRAY)
    for k, (head, _) in enumerate(COLS, 1):
        put(ws, 4, k, k, head, size=9, bold=True, color=SH.GRAY, fill=SH.LIGHT, align="center")
    top = 5
    for r, (p, name, ref) in enumerate(zip(parts, names, refs), top):
        c = p.contract
        cell = put(ws, r, 1, 1, label(c), border=SH.THIN)
        cell.hyperlink = f"#'{name.replace(chr(39), chr(39) * 2)}'!A1"
        put(ws, r, 2, 2, c.signed or "없음", align="center", border=SH.THIN)
        put(ws, r, 3, 3, c.end or "없음", align="center", border=SH.THIN)
        put(ws, r, 4, 4, p.state, bold=True, color=SH.PURPLE if p.state != ENDED else SH.GRAY, align="center", border=SH.THIN)
        for col, key, fmt in ((5, "amount", SH.PLAIN), (6, "goal", SH.PLAIN), (7, "result", SH.PLAIN), (8, "rate", SH.PCT),
                              (9, "left", SH.PLAIN)):
            put(ws, r, col, col, _ref(name, ref[key]), fmt=fmt, align="right", border=SH.THIN)
        ws.row_dimensions[r].height = SH._name_height(label(c), per_line=30)
    end, t = top + len(parts) - 1, top + len(parts)
    put(ws, t, 1, 4, f"합계 (계약 {len(parts)}건)", bold=True, color=SH.PURPLE, fill=SH.LIGHT, border=TOTAL_LINE)
    for col in (5, 6, 7, 9):
        a = chr(64 + col)
        put(ws, t, col, col, f"=SUM({a}{top}:{a}{end})", bold=True, fill=SH.LIGHT, fmt=SH.PLAIN, align="right", border=TOTAL_LINE)
    put(ws, t, 8, 8, f"=IF(F{t}=0,0,G{t}/F{t})", bold=True, fill=SH.LIGHT, fmt=SH.PCT, align="right", border=TOTAL_LINE)
    put(ws, t + 2, 1, len(COLS), "단위 원 · 실적 = 쿠팡 정산 기준 · 도달율 = 실적 ÷ 목표 정산 총액 · 종료 = 만료일이 기준일보다 앞선 계약",
        size=8, color=SH.GRAY)
    put(ws, t + 3, 1, len(COLS), FOOT, size=9, color=SH.GRAY)
    ws.row_dimensions[1].height = 34
    ws.print_area = f"A1:{chr(64 + len(COLS))}{t + 3}"
    ps = ws.page_setup
    ps.orientation, ps.paperSize, ps.fitToWidth, ps.fitToHeight = "landscape", ws.PAPERSIZE_A4, 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_options.horizontalCentered = True
    ws.sheet_view.showGridLines = False


def write(path: Path, who: str, parts: list, basis: str, issued: str) -> list[str]:
    """계약자 1명 = 파일 1개(새 파일 · 있으면 덮어쓰지 않고 FileExistsError) · parts = order() 순서 그대로 → 계약별 시트 이름."""
    if path.exists():
        raise FileExistsError(path)
    names = titles(parts)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = SUMMARY
    refs = [SH.draw(wb.create_sheet(name), p.contract, p.perf, basis, issued, note=p.note, paid=p.paid) for p, name in zip(parts, names)]
    _summary(ws, who, parts, names, refs, basis, issued)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return names
