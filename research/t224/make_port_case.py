"""T-224 이식 시험 입력 만들기(조사용) — 변환한 운영 입력 폴더에서 고른 행만 남긴 사본을 만든다.

    python research/t224/make_port_case.py --src <입력 폴더> --rows 5,17,21 --out <시험 입력> [--orders 계정,…] [--drop-price 행:글자]
--orders = 정산/(체결일 전 주문 자료)을 옮길 계정 · --drop-price = 망가진 입력(단가표에서 그 줄을 뺌)
"""
import argparse
import json
import shutil
from pathlib import Path

import openpyxl

ap = argparse.ArgumentParser()
ap.add_argument("--src", type=Path, required=True)
ap.add_argument("--out", type=Path, required=True)
ap.add_argument("--rows", required=True)
ap.add_argument("--orders", default="")
ap.add_argument("--drop-price", default="")
ap.add_argument("--anon", action="store_true", help="계정·이름을 가명으로(저장소에 올리는 시험 자료)")
ap.add_argument("--anon-extra", default="", help="자유 글에만 나오는 이름(쉼표)")
A = ap.parse_args()
keep = {int(r) for r in A.rows.split(",")}
drop = tuple(A.drop_price.split(":", 1)) if A.drop_price else None
if A.out.exists():
    shutil.rmtree(A.out)
(A.out / "정산서").mkdir(parents=True)


def subset(name, sheets_rows):
    """sheets_rows = {시트: 행 번호 칸 위치(없으면 None = 전부 둠)}."""
    wb = openpyxl.load_workbook(A.src / name)
    for ws in wb:
        col = sheets_rows.get(ws.title)
        if col is None:
            continue
        for r in range(ws.max_row, 1, -1):
            v = ws.cell(r, col).value
            if v is not None and (int(v) not in keep or (drop and ws.title == "단가" and int(v) == int(drop[0]) and ws.cell(r, 2).value == drop[1])):
                ws.delete_rows(r)
    wb.save(A.out / name)
    return wb


book = subset("계약표.xlsx", {"계약": 1, "품목": 1, "대장 상품": 1})
subset("단가표.xlsx", {"단가": 1, "대장 이름": 1})
head = [c.value for c in book["계약"][1]]
rows = [dict(zip(head, (c.value for c in r))) for r in book["계약"].iter_rows(min_row=2)]
accts = {x["계정"] for x in rows if x["정산서 파일"]}
lumps = book["보상"]
for r in range(lumps.max_row, 1, -1):                  # 보상 = 남긴 계약자만
    if lumps.cell(r, 1).value not in {x["계약자"] for x in rows}:
        lumps.delete_rows(r)
book.save(A.out / "계약표.xlsx")
res = json.loads((A.src / "계약별결과.json").read_text(encoding="utf-8"))
(A.out / "계약별결과.json").write_text(json.dumps({a: res[a] for a in sorted(accts)}, ensure_ascii=False, indent=1), encoding="utf-8")
for x in rows:
    if x["정산서 파일"]:
        shutil.copy2(A.src / "정산서" / x["정산서 파일"], A.out / "정산서" / x["정산서 파일"])
for a in sorted(accts):
    for p in [*(A.src / "판매분석_일별").glob(f"{a}"), *(A.src / "판매분석_일별").glob(f"{a}.json"), A.src / "판매분석_기간" / f"{a}.json"]:
        d = A.out / p.relative_to(A.src)
        d.parent.mkdir(parents=True, exist_ok=True)
        (shutil.copytree if p.is_dir() else shutil.copy2)(p, d)
for a in filter(None, A.orders.split(",")):
    for p in (A.src / "정산").rglob(f"*{a}*"):
        if p.is_file():
            d = A.out / p.relative_to(A.src)
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, d)


def anonymize():
    """계정 ID·사람·사업자 이름을 모든 파일(내용·경로)에서 같은 가명으로 바꿈 — 계산 규칙은 그대로 시험됨."""
    names = {str(x[k]) for x in rows for k in ("계약자", "사업자", "공급자", "대표", "계약서 계약자", "계약서 대표", "계약서 회사") if x.get(k)}
    names |= {str(c.value) for c in lumps["A"][1:] if c.value}
    names |= set(filter(None, A.anon_extra.split(","))) if A.anon_extra else set()
    pairs = [(a, f"acct{n:02d}") for n, a in enumerate(sorted(accts | {x["계정"] for x in rows if x.get("계정")}), 1)]
    pairs += [(s, f"이름{n:02d}") for n, s in enumerate(sorted(names - {"", "-"}), 1)]
    pairs.sort(key=lambda p: -len(p[0]))

    def sub(t):
        for a, b in pairs:
            t = t.replace(a, b)
        return t
    for p in sorted(A.out.rglob("*"), key=lambda p: -len(p.parts)):
        if p.is_file() and p.suffix == ".json":
            p.write_text(sub(p.read_text(encoding="utf-8")), encoding="utf-8")
        elif p.is_file() and p.suffix == ".xlsx":
            wb = openpyxl.load_workbook(p)
            for ws in wb:
                ws.title = sub(ws.title)
                for row in ws.iter_rows():
                    for c in row:
                        if isinstance(c.value, str):
                            c.value = sub(c.value)
            wb.save(p)
        if sub(p.name) != p.name:
            p.rename(p.with_name(sub(p.name)))
    left = [p for p in A.out.rglob("*") if p.is_file() and any(a in p.read_bytes().decode("utf-8", "ignore") for a, _ in pairs if p.suffix == ".json")]
    assert not left, left
    return len(pairs)


ap2 = A.anon
print(A.out, "행", sorted(keep), "계정", sorted(accts), "가명", anonymize() if ap2 else 0)
