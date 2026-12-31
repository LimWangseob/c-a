"""T-234 ⑦ 조사 — 날짜 규칙 후보(등록일에 진행 중인 '대상' 계약이 딱 하나) 재현율(읽기 전용 · 앱에 넣기 전 측정만).
사용: python -I -X utf8 recall_products_date.py <recall_products 결과.json> <셀독 입력 폴더> <저장소>"""
import json
import sys
from collections import Counter
from pathlib import Path

rec_p, inp_s, repo = sys.argv[1:4]
sys.path.insert(0, str(Path(repo) / "src"))
from coupang_analytics import settlement_seldoc_source as SS  # noqa: E402

inp = Path(inp_s)
judge = json.loads((inp / SS.JUDGE).read_text(encoding="utf-8"))
contracts = SS.load_contracts(next(inp.glob(SS.DB_GLOB)))
rows = json.loads(Path(rec_p).read_text(encoding="utf-8"))["줄"]
res: Counter = Counter()
for r in rows:
    if not r["등록일"]:
        res["등록일 없음"] += 1
        continue
    docs = [d for d, x in judge["계약"].items() if x.get("계정ID") == r["계정"] and x.get("판정") == "대상" and d in contracts]
    live = [d for d in docs if contracts[d].signed <= r["등록일"] and (not contracts[d].end or r["등록일"] <= contracts[d].end)]
    got = live[0] if len(live) == 1 else None
    k = "못 정함" if got is None else "같음" if got == r["기대"] else "다름"
    res[k] += 1
    if k == "다름":
        print("다름", r["계정"], r["상품"], r["등록일"], r["기대"][:8], "→", got[:8], r["이름"][:1])
print(dict(res))
