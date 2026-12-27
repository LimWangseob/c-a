"""신규계약자 셀독 정산(T-224) — 입력 폴더 읽기·검사. 틀리면 NewContractError(파일·시트·행·칸)로 멈춘다.

입력 폴더
  계약표.xlsx   = 계약 정보 표 — '설정'(기준일·발행일·판매 끝) · '계약'(한 줄 = 계약 1건) · '품목'(정산서 품목 칸) · '보상' · '방법' · '대장 상품'
  단가표.xlsx   = 운영자 단가 엑셀 — '단가'(쿠팡 상품명 글자 → 상품·대장 이름·계약 단가(노란 칸)·묶음 1개 근거) · '대장 이름'(단가 안 쓰는 행)
  배정표.json   = 상품 → 계약 배정(앱 판정표 형식 · 근거 = '사유') — 준비 단계(newcontract_prepare)가 씀
  계약별결과.json = 준비 단계 결과 {계정: {관리상품·배정·묶음{문서: {G·일별}}·앞 항목}}
  정산서/       = 계약·계정 정산서 엑셀(계약표 '정산서 파일')
  판매분석_일별/·판매분석_기간/ = 판매 자료 · 정산/ = 체결일 전 주문 자료(주문별매출·로켓그로스 주정산)"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any
from datetime import date, datetime
from pathlib import Path

import openpyxl

from coupang_analytics.newcontract_count import NewContractError, need

BOOK, PRICE, RESULT = "계약표.xlsx", "단가표.xlsx", "계약별결과.json"
STATEMENTS = "정산서"
SETTINGS = ("기준일", "발행일", "판매 끝")
COLS = ("행", "계약자", "사업자", "공급자", "계약일", "만기일", "계약금액", "입금액", "상품", "수익분배", "특이", "계정", "문서", "계약서",
        "정산서 파일", "기준일", "상태", "회사 몫 처리", "확인할 점", "대표", "비고", "정산서 계약금액", "목표 계약금액", "목표 수익금", "목표 %",
        "목표 글", "품목 계약금액", "계약서 ID", "계약서 제목", "계약서 계약자", "계약서 대표", "계약서 회사")
PRICE_COLS = ("행", "글자", "상품", "대장 이름", "계약 단가", "단가 근거", "묶음 1개 근거")
NAME_COLS = ("행", "글자", "대장 이름")


@dataclass
class Price:
    row: int
    word: str             # 쿠팡 상품명에 든 글자(앞 줄부터 맞춤)
    name: str             # 정산서에 보이는 상품 이름
    ledger: str           # 관리대장 이름(정산표 상품 칸)
    price: float | None   # 계약 단가(빈 칸 = 단가 필요)
    why: str
    single: str           # 묶음 옵션도 1개로 셈(근거) · 빈 칸 = 옵션 글자대로 낱개 환산


@dataclass
class Inputs:
    folder: Path
    basis: str
    issued: str
    sales_end: str
    rows: list            # [dict] 계약표 '계약' 한 줄씩(엑셀 행 순)
    items: dict           # {행: [(품목, 단가, 수량)]}
    lumps: list           # 보상 [dict]
    methods: list         # [(항목, 설명)]
    ledger: dict          # {행: [대장 이름]} — 직접 적은 대장 상품
    prices: dict          # {행: [Price]}
    names: dict           # {행: [(글자, 대장 이름)]}
    results: dict         # 계약별결과
    sheets: dict = field(default_factory=dict)

    def statement(self, name: str) -> Path:
        return self.folder / STATEMENTS / name


def _text(v) -> str:
    if isinstance(v, (datetime, date)):
        return v.isoformat()[:10]
    return "" if v is None else str(v).strip()


def _num(v, where: str, *, blank_ok: bool = True):
    if v is None or (isinstance(v, str) and not v.strip()):
        need(blank_ok, f"{where}: 숫자 칸이 비어 있음")
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise NewContractError(f"{where}: 숫자가 아님 '{v}'")
    return v


def _table(wb, sheet: str, cols: tuple, file: str) -> list:
    """머리 1행 + 자료 → [{칸: 값, '_줄': 엑셀 줄}]. 칸이 빠지면 멈춤."""
    need(sheet in wb.sheetnames, f"{file}: '{sheet}' 시트 없음")
    it = wb[sheet].iter_rows(values_only=True)
    head = [_text(c) for c in next(it, ())]
    miss = [c for c in cols if c not in head]
    need(not miss, f"{file} '{sheet}': 머리글에 {miss} 칸 없음")
    out = []
    for n, r in enumerate(it, 2):
        if all(c is None or str(c).strip() == "" for c in r):
            continue
        out.append({**{c: r[head.index(c)] if head.index(c) < len(r) else None for c in cols}, "_줄": n})
    return out


def _row_no(v, where: str) -> int:
    n = _num(v, where, blank_ok=False)
    need(float(n).is_integer(), f"{where}: 행 번호가 정수가 아님 '{v}'")
    return int(n)


def ratio(v) -> float | None:
    """수익분배 '70:30' → 계약자 비율 0.7. '-'·빈 칸 = None."""
    p = str(v or "").split(":")
    return int(p[0]) / 100 if len(p) == 2 else None


def _contract_row(r: dict, where: str) -> dict:
    x: dict[str, Any] = {"행": _row_no(r["행"], where + " '행'")}
    for k in ("계약자", "사업자", "공급자", "계약일", "만기일", "상품", "수익분배", "특이", "계정", "문서", "계약서", "정산서 파일", "기준일",
              "상태", "회사 몫 처리", "확인할 점", "대표", "비고", "목표 글", "계약서 ID", "계약서 제목", "계약서 계약자", "계약서 대표", "계약서 회사"):
        x[k] = _text(r[k])
    for k in ("계약일", "만기일", "기준일"):
        need(not x[k] or len(x[k]) == 10 and x[k][4] == "-" and x[k][7] == "-", f"{where} '{k}': 날짜 형식(YYYY-MM-DD)이 아님 '{x[k]}'")
    x["계약금액"], x["입금액"] = r["계약금액"], r["입금액"]
    x["정산서 계약금액"] = _num(r["정산서 계약금액"], where + " '정산서 계약금액'")
    goal = [_num(r[k], f"{where} '{k}'") for k in ("목표 계약금액", "목표 수익금", "목표 %")]
    need(all(g is None for g in goal) or all(g is not None for g in goal), f"{where}: 목표 3칸(계약금액·수익금·%)은 다 채우거나 다 비움")
    x["목표"] = goal if goal[0] is not None else None
    own = _text(r["품목 계약금액"])
    try:
        x["품목 계약금액"] = [int(t) for t in own.replace(" ", "").split(",")] if own else None
    except ValueError as exc:
        raise NewContractError(f"{where} '품목 계약금액': 숫자를 쉼표로 이은 글이 아님 '{own}'") from exc
    need(x["상태"] != "", f"{where} '상태': 비어 있음")
    need(not x["정산서 파일"] or bool(x["계정"]), f"{where}: 정산서 파일이 있는데 '계정'이 비어 있음")
    x["비율"] = ratio(x["수익분배"])
    return x


def read(folder: Path) -> Inputs:
    """입력 폴더 → Inputs. 파일·시트·칸이 없거나 값이 틀리면 NewContractError."""
    for f in (BOOK, PRICE, RESULT):
        need((folder / f).is_file(), f"입력 파일 없음: {f}")
    wb = openpyxl.load_workbook(folder / BOOK, read_only=True, data_only=True)
    try:
        need("설정" in wb.sheetnames, f"{BOOK}: '설정' 시트 없음")
        conf = {_text(r[0]): _text(r[1]) for r in wb["설정"].iter_rows(values_only=True) if r and r[0]}
        for k in SETTINGS:
            need(len(conf.get(k, "")) == 10, f"{BOOK} '설정': '{k}' 값이 YYYY-MM-DD 가 아님 '{conf.get(k, '')}'")
        rows = [_contract_row(r, f"{BOOK} '계약' {r['_줄']}줄") for r in _table(wb, "계약", COLS, BOOK)]
        items: dict = {}
        for r in _table(wb, "품목", ("행", "품목", "단가", "수량"), BOOK):
            w = f"{BOOK} '품목' {r['_줄']}줄"
            items.setdefault(_row_no(r["행"], w), []).append((_text(r["품목"]), _num(r["단가"], w + " '단가'"), _num(r["수량"], w + " '수량'")))
        lumps = []
        for r in _table(wb, "보상", ("계약자", "내용", "금액", "비율", "설명", "정산서에서 뺄 계정", "정산서 문구"), BOOK):
            w = f"{BOOK} '보상' {r['_줄']}줄"
            lumps.append({"계약자": _text(r["계약자"]), "내용": _text(r["내용"]), "금액": _num(r["금액"], w + " '금액'", blank_ok=False),
                          "비율": _num(r["비율"], w + " '비율'"), "설명": _text(r["설명"]), "뺄 계정": _text(r["정산서에서 뺄 계정"]),
                          "문구": _text(r["정산서 문구"])})
        methods = [(_text(r["항목"]), _text(r["설명"])) for r in _table(wb, "방법", ("항목", "설명"), BOOK)]
        ledger: dict = {}
        for r in _table(wb, "대장 상품", ("행", "대장 이름"), BOOK):
            ledger.setdefault(_row_no(r["행"], f"{BOOK} '대장 상품' {r['_줄']}줄"), []).append(_text(r["대장 이름"]))
    finally:
        wb.close()
    seen = [x["행"] for x in rows]
    need(len(seen) == len(set(seen)), f"{BOOK} '계약': 같은 행 번호가 두 번 {sorted({n for n in seen if seen.count(n) > 1})}")
    need(bool(rows), f"{BOOK} '계약': 계약 줄이 없음")
    prices, names = _prices(folder / PRICE)
    for got, what in ((items, "품목"), (ledger, "대장 상품"), (prices, "단가")):
        stray = sorted(set(got) - set(seen))
        need(not stray, f"{'단가표' if what == '단가' else BOOK} '{what}': 계약 시트에 없는 행 {stray}")
    try:
        results = json.loads((folder / RESULT).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise NewContractError(f"{RESULT}: JSON 형식 오류 {exc}") from exc
    for x in rows:
        if x["정산서 파일"]:
            need(x["계정"] in results, f"{RESULT}: {x['행']}행 계정 {x['계정']} 결과 없음(준비 단계를 다시 돌림)")
            need((folder / STATEMENTS / x["정산서 파일"]).is_file(), f"{STATEMENTS}/{x['정산서 파일']} 없음({x['행']}행)")
    return Inputs(folder, conf["기준일"], conf["발행일"], conf["판매 끝"], sorted(rows, key=lambda x: x["행"]), items, lumps, methods,
                  ledger, prices, names, results)


def _prices(path: Path) -> tuple[dict, dict]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        prices: dict = {}
        for r in _table(wb, "단가", PRICE_COLS, PRICE):
            w = f"{PRICE} '단가' {r['_줄']}줄"
            p = Price(_row_no(r["행"], w), _text(r["글자"]), _text(r["상품"]), _text(r["대장 이름"]) or _text(r["상품"]),
                      _num(r["계약 단가"], w + " '계약 단가'"), _text(r["단가 근거"]), _text(r["묶음 1개 근거"]))
            need(bool(p.word) and bool(p.name), f"{w}: '글자'·'상품' 칸이 비어 있음")
            need(p.price is None or p.price > 0, f"{w} '계약 단가': 0 이하 {p.price}")
            prices.setdefault(p.row, []).append(p)
        names: dict = {}
        for r in _table(wb, "대장 이름", NAME_COLS, PRICE):
            w = f"{PRICE} '대장 이름' {r['_줄']}줄"
            names.setdefault(_row_no(r["행"], w), []).append((_text(r["글자"]), _text(r["대장 이름"])))
    finally:
        wb.close()
    for row, ps in prices.items():
        same = {p.name for p in ps if [q.name for q in ps].count(p.name) > 1 and len({(q.price, q.single) for q in ps if q.name == p.name}) > 1}
        need(not same, f"{PRICE} '단가': {row}행 같은 상품 {sorted(same)}의 단가·묶음 칸이 줄마다 다름")
    return prices, names
