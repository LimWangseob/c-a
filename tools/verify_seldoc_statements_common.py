"""셀독 정산서 검증 — 공통 준비(경로·가짜 객체·도우미).

verify_seldoc_statements_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_seldoc_statements_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

import csv
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

DOC_A = "aaaaaaaa-0000-0000-0000-000000000001"     # 보냉백 OEM(가나상사 · 한 계약)
DOC_B1 = "bbbbbbbb-0000-0000-0000-000000000001"    # 셀독 OEM 수영장(다라커머스)
DOC_B2 = "bbbbbbbb-0000-0000-0000-000000000002"    # 셀독 OEM 매트(다라커머스)
DOC_B3 = "bbbbbbbb-0000-0000-0000-000000000003"    # 셀독 OEM 가방(다라커머스 · 판매 상품 없음)
DOC_Z = "cccccccc-0000-0000-0000-000000000001"     # 제로리스크(제외)
DOC_INV = "cccccccc-0000-0000-0000-000000000002"   # 투자계약(제외)
DOC_POA = "cccccccc-0000-0000-0000-000000000003"   # 위임장(제외)
DOC_ZS = "cccccccc-0000-0000-0000-000000000004"    # 제로셀(대상 D-397 · 다라커머스 대표 이다라)
HEAD = ["관계그룹ID", "그룹 대표 이름", "문서ID(누르면 원문 PDF)", "파일명", "문서제목(원문)", "문서종류", "계약유형(대)", "계약유형(소)",
        "계약일(서명일)", "계약종료일", "회사측 명칭", "계약자 명칭", "계약자 대표", "계약금액(원금)", "수익금", "수익률(%)", "품목", "관리대상"]
INTERNAL = ("D-", "확인 필요", "출처", "판정", "Claude", "추정", "R1")


# ── 합성 입력(작게) ──
def _contract(doc, kind, signed, end, party, rep, amount, profit=None, rate=None, title="“셀독” 상품공급 OEM 계약서", company="㈜회사",
              managed=None):
    return {"관리대상": managed, "문서ID(누르면 원문 PDF)": doc, "계약유형(소)": kind, "계약일(서명일)": signed, "계약종료일": end, "회사측 명칭": company,
            "계약자 명칭": party, "계약자 대표": rep, "계약금액(원금)": amount, "수익금": profit, "수익률(%)": rate, "문서제목(원문)": title}


CONTRACTS = [
    _contract(DOC_A, "보냉백 OEM 생산공급", "2026-05-14", None, "가나상사", "김가나", 10_000_000, title="상품 공급 OEM 계약서"),
    _contract(DOC_Z, "OEM 제품공급 제로리스크", "2025-02-25", None, "가나상사", "김가나", 50_000_000, 5_000_000, 10),
    _contract(DOC_POA, "토탈셀러 미정산 채권 회수 협의체 위임장", "2026-04-07", None, "가나상사", "김가나", None),
    _contract(DOC_B1, "셀독 상품공급 OEM", "2026-03-27", "2026-09-23", "이다라", None, 20_000_000),
    _contract(DOC_B2, "셀독 상품공급 OEM", "2026-06-09", "2026-12-10", "이다라", None, 16_000_000, 2_000_000, 12.5),
    _contract(DOC_B3, "셀독 상품공급 OEM", "2026-05-21", "2026-11-20", "다라커머스", "이다라", 13_000_000),
    _contract(DOC_INV, "투자계약(확정지급)", "2025-11-28", None, "이다라", None, 10_400_000, 1_664_000, 16),
    _contract(DOC_ZS, "제로셀 상품공급 OEM(3자)", "2026-01-09", "2026-07-07", "스마트", "이다라", 10_000_000, 1_500_000, 15),
]
ITEMS = [(DOC_A, "보냉백 YG1", 6000, 1000), (DOC_A, "보냉백 BG1", 4000, 1000), (DOC_B1, "수영장 HW1", 20000, 1000),
         (DOC_B2, "매트 MN1", 8000, 2000), (DOC_B3, "가방 C1", 6500, 2000)]


def make_db(p: Path, contracts=CONTRACTS, items=ITEMS, head=HEAD) -> Path:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "계약 통합"
    ws.append(head)
    for c in contracts:
        ws.append([c.get(h) for h in head])
    wi = wb.create_sheet("품목")
    wi.append(["문서ID", "파일명", "품목명(원문)", "품목 종류", "모델", "단가", "수량", "금액", "품목별 지급액", "근거"])
    for doc, name, price, qty in items:
        wi.append([doc, "f", name, name.split()[0], name.split()[-1], price, qty, price * qty, None, "1쪽"])
    wi.append([DOC_A + "~2", "다른 문서", "목욕의자", "목욕의자", None, None, 10, 100, None, "1쪽"])     # 문서ID 앞부분만 같은 줄 = 다른 계약
    wb.save(p)
    return p


def make_statement(p: Path, biz: str, aid: str, done: int, due_hold: int, hold: int, extras=(), months=(), prods=()) -> Path:
    """위탁정산서 결과 파일 모양(settlement_statement_book 의 칸 이름) — 정산서·월별 판매·상품별 판매·계산 근거."""
    from coupang_analytics.settlement_statement_sheets import SHIP_LABEL
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "정산서"
    ws["B1"] = f"{biz}님 쿠팡 판매 정산내역서"
    for r, (k, v) in enumerate([("사업자", biz), ("쿠팡 계정", aid), ("판매 기간", "2026-06 ~ 2026-11-03\n관리 시작 2026-05 — 확인 필요"),
                                ("기준일", "2026-11-03  (발행 2026-11-12)")], 2):
        ws.cell(r, 2, k)
        ws.cell(r, 3, v)
    ws["B7"], ws["E7"] = "A 판매금액", "G 최종 지급액"
    ws["E8"] = done + due_hold
    ws["B41"], ws["C41"], ws["D41"], ws["E41"] = "G 최종 지급액", done, due_hold, done + due_hold
    r = 54
    for label, amt in extras:
        ws.cell(r, 2, f"쿠팡 별도 보상 — {label}")
        ws.cell(r, 3, amt)
        r += 1
    m = wb.create_sheet("월별 판매")
    m.append(["월별 판매"])
    m.append(["관리 상품만"])
    m.append([])
    m.append(["판매 월", "판매금액", "쿠팡 정산금액", "상태"])
    for ym, s, st in months:
        m.append([ym, s, round(s * .8), st])
    m.append(["합계", sum(x[1] for x in months), None])
    s = wb.create_sheet("상품별 판매")
    s.append(["상품별 판매"])
    s.append(["정산 끝난 판매만"])
    s.append([])
    s.append(["상품명", "수량", "판매금액", "쿠팡 정산금액"])
    for name, q, amt in list(prods) + [(SHIP_LABEL, 0, 18000)]:
        s.append([name, q, amt, round(amt * .8)])
    s.append(["합계", sum(x[1] for x in prods), sum(x[2] for x in prods) + 18000, None])
    b = wb.create_sheet("계산 근거")
    b.append(["계산 근거"])
    b.append(["관리 상품 = …"])
    b.append([])
    b.append(["항목", "계정 전체", "관리 상품 비율", "관리 상품 몫", "나누는 기준"])
    b.append(["입금 지급 완료", 1, 1, done, ""])
    b.append(["입금 예정", 1, 1, due_hold - hold, ""])
    b.append(["입금 보류", 1, 1, hold, ""])
    wb.save(p)
    return p


def make_inputs(d: Path, judge: dict | None) -> Path:
    from coupang_analytics import settlement_seldoc_source as SS
    inp = d / "입력_셀독"
    inp.mkdir()
    with open(inp / "사업자_대응표.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["정산 계정명", "대표자", "사업자", "계정ID", "출처"])
        w.writerow(["김가나-가나상사-ga1", "김가나", "가나상사", "ga1", "관리대장"])
        w.writerow(["이다라-다라커머스-da1", "이다라", "다라커머스", "da1", "관리대장"])
    if judge is not None:
        (inp / SS.JUDGE).write_text(json.dumps(judge, ensure_ascii=False), encoding="utf-8")
    return inp


JUDGE = {"계약": {DOC_A: {"계정ID": "ga1", "판정": "대상", "근거": "계약자 명칭 '가나상사' = 계정 사업자"},
                  DOC_B1: {"계정ID": "da1", "판정": "대상", "근거": "계약자 '이다라' = 계정 대표자"},
                  DOC_B2: {"계정ID": "da1", "판정": "대상", "근거": "계약자 '이다라' = 계정 대표자"},
                  DOC_B3: {"계정ID": "da1", "판정": "대상", "근거": "계약자 명칭 '다라커머스' = 계정 사업자"},
                  DOC_ZS: {"계정ID": "da1", "판정": "대상", "근거": "계약자 대표 '이다라' = 계정 대표자 · 제로셀 상품공급(D-397)"}},
         "상품": {"da1": {"P1": {"상품명": "수영장 HW1", "문서ID": DOC_B1, "근거": "계약 품목 '수영장 HW1' 과 같은 상품"},
                          "P2": {"상품명": "매트 MN1", "문서ID": DOC_B2, "근거": "계약 품목 '매트 MN1' 과 같은 상품"},
                          "P3": {"상품명": "가습기 N1", "문서ID": DOC_B2, "근거": "계약 외 상품 — 나머지 상품 계약"}}}}


def _raises(fn, *a, word: str = "") -> str:
    from coupang_analytics.settlement_seldoc_source import SeldocInputError
    try:
        fn(*a)
    except SeldocInputError as exc:
        assert word in str(exc), (word, str(exc))
        return str(exc)
    raise AssertionError(f"SeldocInputError 안 남: {fn.__name__}")


# ── 5. 양식 1장(D-221 · D-224 · D-218 · D-225 ③) ──
def _cells(ws) -> dict:
    return {c.coordinate: c.value for row in ws.iter_rows() for c in row if c.value is not None}


def _find(cells: dict, text: str, min_row: int = 1) -> str:
    """text 가 든 첫 칸(min_row 행부터) — 카드 제목과 계약 내용 줄이 같은 글자일 때 구분."""
    return next(k for k, v in cells.items() if v == text and int("".join(ch for ch in k if ch.isdigit())) >= min_row)


def _right_of(ws, coord: str, col: str):
    return ws[f"{col}{ws[coord].row}"].value


def _assert_page(wb):
    """파일 = 첫 시트 '전체 요약' + 계약마다 1장(D-492) · 계약 시트 = A4 세로 1쪽 · 20열 × 4.6 · 내부용 글자 없음(D-221 ② · D-224)
    → 첫 계약 시트."""
    assert wb.sheetnames[0] == "전체 요약" and len(wb.sheetnames) >= 2, wb.sheetnames
    assert not [v for v in _cells(wb.worksheets[0]).values() if isinstance(v, str) and any(w in v for w in INTERNAL)], "내부용 글자(요약)"
    for ws in wb.worksheets[1:]:
        ps = ws.page_setup
        assert (ps.orientation, str(ps.paperSize), ps.fitToWidth, ps.fitToHeight, ws.sheet_properties.pageSetUpPr.fitToPage) == (
            "portrait", "9", 1, 1, True)
        assert ws.print_area.endswith(f"!$A$1:$T${ws.max_row}") and ws.title in ws.print_area, ws.print_area
        assert [ws.column_dimensions[chr(65 + i)].width for i in range(20)] == [4.6] * 20 and "A1:T1" in ws.merged_cells
        assert ws["A1"].value == "셀독 정산서"
        assert not [v for v in _cells(ws).values() if isinstance(v, str) and any(w in v for w in INTERNAL)], "내부용 글자"
        rs = list(ws.merged_cells.ranges)                               # 병합이 겹치면 엑셀이 '읽을 수 없는 내용' 복구 창을 띄움
        overlap = [(str(a), str(b)) for i, a in enumerate(rs) for b in rs[i + 1:]
                   if not (a.max_row < b.min_row or b.max_row < a.min_row or a.max_col < b.min_col or b.max_col < a.min_col)]
        assert not overlap, overlap
    return wb.worksheets[1]


def _sheets(files) -> list:
    """결과 파일들의 계약 시트(첫 시트 '전체 요약' 뺌 · D-492)."""
    out = []
    for f in files:
        wb = openpyxl.load_workbook(f)
        assert wb.sheetnames[0] == "전체 요약", wb.sheetnames
        out += wb.worksheets[1:]
    return out


def _v(ws, cell: str):
    """수식 칸 = 파이썬 재계산 값(verify_seldoc_formula · D-502) · 값 칸 = 그대로."""
    from verify_seldoc_formula import Book
    return Book(ws.parent).value(ws.title, cell)


def _bar(ws) -> int:
    """도달율 막대(9행) 보라 칸 수 = 조건부 서식 수식을 칸마다 계산."""
    from verify_seldoc_formula import Book
    rules = [r for cf in ws.conditional_formatting for r in cf.rules if str(cf.sqref) == "A9:T9"]
    assert len(rules) == 1, rules
    ev = Book(ws.parent)
    return sum(1 for k in range(1, 21) if ev.formula(ws.title, rules[0].formula[0].replace("A9", f"{chr(64 + k)}9")))


# ── 6. 입구(명령줄) — 계약자 1명 = 1파일(계약 1건 = 시트 1장) · 판정표 없음/계약 못 찾음/상품군 정산서 없음 = 시작 전 중단 ──
def _run(argv) -> tuple[int, str]:
    import settlement_seldoc as T
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = T.main(argv)
    return code, buf.getvalue()


# ── 8. 배치(D-399 레인 D) — run_job · 계약별 격리 · 입력 없음 abort · 기본 입력 위치 · 이름 겹침 ──
# 기대값 = 소유자 11-24 '실패 계정 있는 날 = 성공 계정만 생성' · 계획 레인 D '판정 없는 계약 = 건너뛰고 보고' ·
# '입력 자체가 없을 때만 중단' · '같은 이름 파일 = 덮어쓰기 금지·이름 규칙 유지' · 인터페이스 {"ok","skipped","files","abort"}.
def _batch_dir(base: Path, judge: dict | None = JUDGE, contracts=CONTRACTS) -> dict:
    """위탁정산서 결과·상품군 정산서·셀독 입력 폴더(기본 위치 = root 아래 output/정산서/입력_셀독) 합성 → run_job opts."""
    from coupang_analytics import settlement_seldoc_groups as G
    from coupang_analytics import statement_jobs_seldoc as JOB
    st, gs = base / "위탁", base / "상품군"
    st.mkdir()
    gs.mkdir()
    make_statement(G.group_path(st, "ga1", DOC_A), "가나상사 (대표 김가나)", "ga1", 3_000_000, 1_000_000, 0,
                   months=[("2026-06", 4_000_000, "끝남")], prods=[("보냉백 YG1", 300, 4_000_000)])
    for doc, done in ((DOC_B1, 1_000_000), (DOC_B2, 2_000_000), (DOC_ZS, 700_000), (DOC_B3, 0)):
        make_statement(G.group_path(gs, "da1", doc), "다라커머스 (대표 이다라)", "da1", done, 0, 0)
    inp = JOB.default_inputs(base)
    inp.parent.mkdir(parents=True)
    make_inputs(inp.parent, judge)                                        # → base\output\정산서\입력_셀독
    make_db(inp / "계약서_정밀분석_DB_전수_v6.xlsx", contracts)
    return {"root": base, "statements": st, "group_statements": gs, "out": base / "out", "basis": "2026-11-03", "issued": "2026-11-12",
            "accounts": ["ga1", "da1"], "judge_ai": False}                     # 판정 AI 끔 = 실 키·API 안 건드림(AI 길 = verify_judge_part2·7)


def _reasons(res: dict) -> dict:
    return {s["id"]: s["reason"] for s in res["skipped"]}
