"""T-231 셀독 전·후 대조 — 인자: <배치 원본 폴더> <전 출력> <후 출력> <보고 md>.

- ok·사유 줄(계약·계정 단위 · 상품 단위 줄 '계정:상품:ID' 는 따로 셈 — 재실행은 상품군 계산을 안 돌려 상품 줄이 없음)
- 만든 정산서: 배치 파일 ↔ 전 ↔ 후 이름·모든 칸 값 대조
- 8계정 각각 결과 · 위탁 계약 장(내부 파일 `정산서_{계정}_계약_{문서ID}.xlsx`) ↔ 셀독 ok+사유 계정별 대조
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import openpyxl

raw, pre, post, md = (Path(a) for a in sys.argv[1:5])
EIGHT = sys.argv[5].split(",")
batch = json.loads((raw / "_seldoc_결과.json").read_text(encoding="utf-8"))
A = json.loads((pre / "_결과.json").read_text(encoding="utf-8"))
B = json.loads((post / "_결과.json").read_text(encoding="utf-8"))


def lines(res: dict) -> dict:
    return {x["id"]: x for x in res["skipped"] if ":상품:" not in x["id"]}


def cells(p: Path) -> dict:
    wb = openpyxl.load_workbook(p, data_only=False)
    out = {(ws.title, c.coordinate): c.value for ws in wb for row in ws.iter_rows() for c in row if c.value is not None}
    wb.close()
    return out


def files(res: dict) -> dict:
    return dict(zip(res["ok"], (Path(f) for f in res["files"])))


out: list[str] = ["# T-231 셀독 정산서 12-29 배치 입력 다시 돌리기 — 전(HEAD 0e38726) · 후(수정)", ""]
lb, la, lp = lines(batch), lines(A), lines(B)
out += ["## 1. 건수", "", "| | 배치 기록(운용 PC) | 전 | 후 |", "|---|---|---|---|",
        f"| ok(만든 정산서) | {len(batch['ok'])} | {len(A['ok'])} | {len(B['ok'])} |",
        f"| 사유 줄(계약·계정 단위 · 고유 id) | {len(lb)} | {len(la)} | {len(lp)} |",
        f"| 상품 단위 줄 | {sum(':상품:' in x['id'] for x in batch['skipped'])} | {sum(':상품:' in x['id'] for x in A['skipped'])} | "
        f"{sum(':상품:' in x['id'] for x in B['skipped'])} |",
        f"| 확인 필요 kind(계약·계정) | {sum(x['kind'] == '확인 필요' for x in lb.values())} | {sum(x['kind'] == '확인 필요' for x in la.values())} | "
        f"{sum(x['kind'] == '확인 필요' for x in lp.values())} |", ""]
out += [f"- ok 같음: 배치=전 {set(batch['ok']) == set(A['ok'])} · 전=후 {set(A['ok']) == set(B['ok'])}",
        f"- 사유 id: 배치에만 {sorted(set(lb) - set(la))} · 전에만 {sorted(set(la) - set(lb))}",
        f"- 후에 새로 생긴 사유 id {len(set(lp) - set(la))}개 · 후에 없어진 id {sorted(set(la) - set(lp))}",
        f"- 전·후 같은 id 의 사유 글자 다름: {[i for i in set(la) & set(lp) if la[i]['reason'] != lp[i]['reason']]}", ""]

fb, fa, fp = files(batch), files(A), files(B)
diff_rows = []
for i in batch["ok"]:
    nb, na, np_ = fb[i].name, fa.get(i), fp.get(i)
    cb = cells(raw / "seldoc" / nb)
    ca, cp = cells(na), cells(np_)
    da = sorted(k for k in set(cb) | set(ca) if cb.get(k) != ca.get(k))
    dp = sorted(k for k in set(ca) | set(cp) if ca.get(k) != cp.get(k))
    diff_rows.append((i, nb == na.name == np_.name, len(cb), da, dp))
out += ["## 2. 만든 정산서 38장 — 이름·모든 칸 대조", "",
        f"- 이름 같음 {sum(r[1] for r in diff_rows)}/{len(diff_rows)} · 칸 수 합 {sum(r[2] for r in diff_rows)}",
        f"- 배치 ↔ 전 칸 다름 장 {sum(bool(r[3]) for r in diff_rows)} · 전 ↔ 후 칸 다름 장 {sum(bool(r[4]) for r in diff_rows)}", ""]
for i, same, n, da, dp in diff_rows:
    if da or dp or not same:
        out.append(f"  - {i}: 이름 같음 {same} · 배치↔전 {da[:6]} · 전↔후 {dp[:6]}")

out += ["", "## 3. 8계정 결과(후)", "", "| 계정 | 전 줄 | 후 ok | 후 사유 줄 |", "|---|---|---|---|"]
for a in EIGHT:
    pre_n = [i for i in la if i.split(":")[0] == a] + [i for i in A["ok"] if i.split(":")[0] == a]
    oks = [i for i in B["ok"] if i.split(":")[0] == a]
    why = [f"{x['kind']} · {x['reason']}" for i, x in lp.items() if i.split(":")[0] == a]
    out.append(f"| {a} | {len(pre_n)} | {len(oks)} | {'<br>'.join(why) or '없음'} |")

sheets = defaultdict(set)
for p in (raw / "consignor" / "_내부_계정별").glob("정산서_*_계약_*.xlsx"):
    m = re.fullmatch(r"정산서_(.+)_계약_(.+)\.xlsx", p.name)
    if m:
        sheets[m.group(1)].add(m.group(2))
seldoc = defaultdict(set)
for i in list(B["ok"]) + list(lp):
    a, _, d = i.partition(":")
    seldoc[a].add(d)
out += ["", "## 4. 위탁 계약 장 ↔ 셀독(후) 계정별", "", "| 계정 | 위탁 계약 장 | 셀독 ok+사유(계약) | 계정 단위 사유 | 빠진 계약 |", "|---|---|---|---|---|"]
miss_all = 0
for a in sorted(sheets):
    got = {d for d in seldoc.get(a, set()) if d}
    miss = sheets[a] - got
    miss_all += len(miss)
    out.append(f"| {a} | {len(sheets[a])} | {len(got & sheets[a])} | {'있음' if '' in seldoc.get(a, set()) else ''} | {', '.join(x[:8] for x in sorted(miss)) or '0'} |")
out += ["", f"- 위탁 계약 장 {sum(len(v) for v in sheets.values())}장 · 셀독에서 사유 없이 빠진 계약 {miss_all}건", ""]

md.write_text("\n".join(out), encoding="utf-8")
print("\n".join(out[:12]))
