"""T-234 ⑦ 조사 — 셀독 판정표 '상품'(관리 등록상품 → 계약) 규칙 재현율(읽기 전용 · D-501 ④).

기대값 = 확정 판정표 '상품'(문서ID · '제외' · '확인 필요') · 규칙 입력 = 앱이 가진 것만(상품조회 이름·등록일 + 판매분석 이름 · 계약 DB 품목·기간).
사용: python -I -X utf8 recall_products.py <저장소> <셀독 입력 폴더> <관리 output 폴더> <결과.json> [변형 이름…]
"""
import json
import sys
from collections import Counter
from pathlib import Path

repo, inp_s, mout, out_p = sys.argv[1:5]
only = set(sys.argv[5:])
sys.path.insert(0, str(Path(repo) / "src"))
from coupang_analytics import judge_rules as JR  # noqa: E402
from coupang_analytics import judge_seldoc_products as JSP  # noqa: E402
from coupang_analytics import sales_history  # noqa: E402
from coupang_analytics import settlement_seldoc_source as SS  # noqa: E402
from coupang_analytics import settlement_statement_scope as SCOPE  # noqa: E402

inp = Path(inp_s)
judge = json.loads((inp / SS.JUDGE).read_text(encoding="utf-8"))
contracts = SS.load_contracts(next(inp.glob(SS.DB_GLOB)))
people = SS.load_people(inp)
inv = SCOPE.inventory(Path(mout))
periods = sales_history.load_periods(Path(mout))


def expect(j: dict):
    return j.get("문서ID") or j.get("판정") or "판정 없음"


def names_of(aid: str, pid: str) -> list:
    """앱이 가진 이름 = 앱 함수 그대로(`judge_seldoc_products.product_names`)."""
    return JSP.product_names(inv.get(aid) or {}, SCOPE.sales_groups(periods.get(aid) or {}), pid)


res: Counter = Counter()
rows: list = []
for aid, prods in judge["상품"].items():
    docs = sorted(d for d, x in judge["계약"].items() if x.get("계정ID") == aid and x.get("판정") == "대상")
    pool = JR.seldoc_pool(aid, judge["계약"], contracts, SS.candidates(contracts, people.get(aid) or ()) if "이름후보" in only else [])
    for pid, j in prods.items():
        exp = expect(j)
        names = names_of(aid, pid)
        created = (inv.get(aid) or {}).get(pid, {}).get("created") or ""
        v = JR.product_contract(names, pool, docs)
        got = v.value if v else None
        k = "못 정함" if got is None else "같음" if got == exp else "다름"
        res[k] += 1
        res[f"기대 {('계약' if j.get('문서ID') else exp)}"] += 1
        if not names:
            res["이름 없음(앱 자료에 없음)"] += 1
        rows.append({"계정": aid, "상품": pid, "기대": exp, "규칙": got, "결과": k, "이름": names, "등록일": created,
                     "근거": v.why if v else "", "판정표 상품명": j.get("상품명")})
Path(out_p).write_text(json.dumps({"집계": res, "줄": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
for k, n in sorted(res.items()):
    print(k, n)
for r in rows:
    if r["결과"] == "다름":
        print("다름", r["계정"], r["상품"], r["기대"][:8], "→", str(r["규칙"])[:8], r["이름"], r["근거"][:160])
