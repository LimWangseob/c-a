"""④ 신규계약자 짝 전후(읽기만) — 입력 폴더 사본에 엑셀을 넣기 전·후 `settlement_contract_start.load` 계정별 계약일·출처 비교.
    python research/t234/newcontract_ab.py <입력 폴더> <입력_셀독> <신규계약자현황.xlsx> <임시 폴더>
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from coupang_analytics import settlement_contract_start as CS  # noqa: E402
from coupang_analytics import settlement_statement_context as CTX  # noqa: E402

inp, sel, xlsx, tmp = map(Path, sys.argv[1:5])
if tmp.exists():
    shutil.rmtree(tmp)
shutil.copytree(inp, tmp / "입력")
a = CTX.StatementArgs(out=tmp / "out", managed_output=tmp, settle_dir=tmp, stats=tmp, basis="2026-12-31", inputs=tmp / "입력", issued="2026-12-31")
ppl = CTX.people(a)
before, nb = CS.load(sel, a.inputs)
shutil.copy2(xlsx, a.inputs / xlsx.name)
after, na = CS.load(sel, a.inputs, ppl)
print("계정 목록", len(ppl), "전 계정", len(before), "후 계정", len(after))
print("후 사유:", [n for n in na if n not in nb])
for aid in sorted(set(before) | set(after)):
    b, x = before.get(aid), after.get(aid)
    if (b.day if b else None) != (x.day if x else None) or (b.how if b else None) != (x.how if x else None):
        print("바뀜", aid, "|", b.day if b else "-", "→", x.day if x else "-", "|", x.how if x else "")
