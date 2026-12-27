"""T-224 1회 변환(조사용) — 별건 신규계약자 정산(근거 폴더 상수·행설정·결과)을 앱 입력 폴더로 옮긴다.

옮기는 것: 신규계약자현황 엑셀 + 행설정.json + 계약서 DB → 계약표.xlsx · 단가표.py ITEMS·개수세기 SINGLE·대장상품 NAMES/FULL/NO_SALE → 단가표.xlsx
· 계약별계산 ASSIGN(+근거) + 앱 판정표 → 배정표.json · 결과_*.json → 계약별결과.json · 정산서·판매·주문 자료 사본.
값(주석 근거·보상 처리·정산서 폴더) = --map 파일(이관값.json).

    python research/t224/migrate.py --gun <근거 폴더> --excel <신규계약자현황.xlsx> --db <계약서 DB.xlsx> --base <기준본 output>
        --map research/t224/이관값.json --basis 2026-12-22 --issued 2026-12-23 --sales-end 2026-12-21 --out <입력 폴더>
"""
import argparse
import json
import shutil
import sys
from pathlib import Path

import openpyxl

ap = argparse.ArgumentParser()
for k in ("gun", "excel", "db", "base", "out", "map"):
    ap.add_argument(f"--{k}", type=Path, required=True)
for k in ("basis", "issued", "sales-end"):
    ap.add_argument(f"--{k}", required=True)
A = ap.parse_args()
sys.path[:0] = [str(A.gun), str(Path(__file__).resolve().parents[2] / "src")]
from coupang_analytics import settlement_seldoc_source as SS  # noqa: E402
import 단가표 as P  # noqa: E402
import 대장상품 as N  # noqa: E402
from 개수세기 import SINGLE  # noqa: E402

COLS = ("행", "계약자", "사업자", "공급자", "계약일", "만기일", "계약금액", "입금액", "상품", "수익분배", "특이", "계정", "문서", "계약서",
        "정산서 파일", "기준일", "상태", "회사 몫 처리", "확인할 점", "대표", "비고", "정산서 계약금액", "목표 계약금액", "목표 수익금", "목표 %",
        "목표 글", "품목 계약금액", "계약서 ID", "계약서 제목", "계약서 계약자", "계약서 대표", "계약서 회사")
MAP = json.loads(A.map.read_text(encoding="utf-8"))
OUT = A.base
SRC = {k: OUT / v for k, v in MAP["정산서 폴더"].items()} | {"계산": A.gun / "상품군"}
A.out.mkdir(parents=True, exist_ok=True)
(A.out / "정산서").mkdir(exist_ok=True)
C = json.loads((A.gun / "행설정.json").read_text(encoding="utf-8"))
CON = SS.load_contracts(A.db)
xl = openpyxl.load_workbook(A.excel, data_only=True)["신규계약"]


def ymd(v):
    return str(v)[:10] if hasattr(v, "year") else ("" if v in (None, "-") else str(v))


def statement(s):
    kind, _, name = s.partition(":")
    f = sorted(SRC[kind].glob(name))
    assert len(f) == 1, (s, f)
    shutil.copy2(f[0], A.out / "정산서" / f[0].name)
    return f[0].name


wb = openpyxl.Workbook()
ws = wb.active
ws.title = "설정"
for k, v in (("기준일", A.basis), ("발행일", A.issued), ("판매 끝", A.sales_end)):
    ws.append([k, v])
rows, items, accts = wb.create_sheet("계약"), wb.create_sheet("품목"), set()
rows.append(COLS)
items.append(("행", "품목", "단가", "수량"))
for r in sorted(int(k) for k in C if k.isdigit()):
    c = [xl.cell(r, k).value for k in range(2, 13)]
    cf = C[str(r)]
    key = cf.get("계약서") or cf.get("문서")
    con = next((CON[d] for d in CON if key and key in d), None)
    goal = cf.get("목표") or [None, None, None]
    file = statement(cf["출처"]) if cf.get("출처") else ""
    if file:
        accts.add(cf["계정"])
    rows.append([r, c[0], c[1], c[2], cf.get("계약일") or ymd(c[3]), cf.get("만기일") or ymd(c[4]), c[5], c[7], c[8] or "", c[9] or "",
                 c[10] or "", cf["계정"], cf["문서"] or "", cf.get("계약서", ""), file, cf.get("기준일", ""), cf["상태"], cf["회사몫"], cf["확인"],
                 cf.get("대표", ""), cf.get("비고", ""), cf.get("정산서계약금액"), *goal, cf.get("목표글", ""),
                 ",".join(str(v) for v in cf["품목금액"]) if cf.get("품목금액") else "",
                 con.doc_id if con else "", con.title if con else "", con.party if con else "", con.rep if con else "", con.company if con else ""])
    for it in (cf.get("품목") or (con.items if con else [])):
        items.append((r, *it))
lump = wb.create_sheet("보상")
lump.append(("계약자", "내용", "금액", "비율", "설명", "정산서에서 뺄 계정", "정산서 문구"))
for b in C["보상"]:
    cut = MAP["보상 정산서에서 뺌"].get(b["계약자"], {})
    lump.append((b["계약자"], b["내용"], b["금액"], b["비율"], b["설명"], cut.get("계정", ""), cut.get("문구", "")))
m = wb.create_sheet("방법")
m.append(("항목", "설명"))
for a, b in C["방법"]:
    m.append((a, b))
led = wb.create_sheet("대장 상품")
led.append(("행", "대장 이름"))
for r, names in N.NO_SALE.items():
    for n in names:
        led.append((r, n))
wb.save(A.out / "계약표.xlsx")

pw = openpyxl.Workbook()
ps = pw.active
ps.title = "단가"
ps.append(("행", "글자", "상품", "대장 이름", "계약 단가", "단가 근거", "묶음 1개 근거"))
for r, lst in P.ITEMS.items():
    for word, name, price, why in lst:
        base = name.split(" (계약서")[0]
        full = N.FULL.get(base, base)
        ps.append((r, word, name, "" if full == name else full, price, why, SINGLE.get(name, "")))
nm = pw.create_sheet("대장 이름")
nm.append(("행", "글자", "대장 이름"))
for r, lst in N.NAMES.items():
    for w, n in lst:
        nm.append((r, w, n))
pw.save(A.out / "단가표.xlsx")

judge = json.loads((OUT / "정산서/입력_셀독/셀독_계약상품군_판정.json").read_text(encoding="utf-8"))
src = (A.gun / "계약별계산.py").read_text(encoding="utf-8")
ns: dict = {}
exec(src[src.index("ASSIGN = {"):src.index("# 계정 전체 = 계약 1건")], ns)
for aid, m_ in ns["ASSIGN"].items():
    for pid, doc in m_.items():
        judge["상품"].setdefault(aid, {})[pid] = {"상품명": "", "문서ID": doc, "근거": f"T-224 별건 ASSIGN 이관 — {MAP['배정 근거'][aid]}"}
judge["설명"] = str(judge["설명"]) + " · 2026-12-27 T-224: 별건 신규계약자 정산 ASSIGN 배정을 근거와 함께 더함(계약별계산.py:19-32)"
(A.out / "배정표.json").write_text(json.dumps(judge, ensure_ascii=False, indent=1), encoding="utf-8")

res = P.results()                                   # 단가표·정산표가 쓴 순서(ABCDEFNG)
for f in sorted((A.gun / "기타").glob("결과_*.json")):   # 빠른정산 계정 '앞 항목'(행설정_보정 FASTPRE 의 원천) — 결과에 없을 때만 더함
    for aid, r in json.loads(f.read_text(encoding="utf-8")).items():
        if isinstance(r, dict) and r.get("앞 항목") and aid in res and not res[aid].get("앞 항목"):
            res[aid]["앞 항목"] = r["앞 항목"]
(A.out / "계약별결과.json").write_text(json.dumps({a: res[a] for a in sorted(accts)}, ensure_ascii=False, indent=1), encoding="utf-8")

for aid in sorted(accts):
    sub = "판매분석_일별"
    if (OUT / sub / aid).is_dir():
        shutil.copytree(OUT / sub / aid, A.out / sub / aid, dirs_exist_ok=True)
    if (OUT / sub / f"{aid}.json").is_file():
        shutil.copy2(OUT / sub / f"{aid}.json", A.out / sub / f"{aid}.json")
    (A.out / "판매분석_기간").mkdir(exist_ok=True)
    shutil.copy2(OUT / "판매분석_기간" / f"{aid}.json", A.out / "판매분석_기간" / f"{aid}.json")
    for f in (OUT / "정산/검증자료/월자료").glob(f"*-{aid}/주문별매출_*.json"):
        d = A.out / "정산/검증자료/월자료" / f.parent.name
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, d / f.name)
    for kind in ("판매수수료", "입출고-배송비"):
        for f in [*(OUT / "정산/파일").glob(f"*{aid}_*로켓그로스_주정산_{kind}_*.xlsx"), *(OUT / "정산/증빙").glob(f"**/*{aid}_*로켓그로스_주정산_{kind}_*.xlsx")]:
            d = A.out / "정산" / f.parent.relative_to(OUT / "정산")
            d.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, d / f.name)
print("계정", len(accts), "→", A.out)
