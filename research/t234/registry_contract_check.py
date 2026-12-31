"""D-503 대조(조사용 · 읽기만) — 계약일 출처 ②(신규계약자_계약일.json)를 쓰는 계정 ↔ 관리대장 셀독리스트 계약 블록 계약일.

사용: python research/t234/registry_contract_check.py <관리대장 xlsx> <정산서 입력 폴더> <셀독 입력 폴더> <결과 폴더>
- 관리대장 xlsx(개발 PC 저장본) → 앱과 같은 사본 꼴(`registry_snapshot.snapshot` · 취소선·숨김 줄 반영) → <결과>/관리대장_사본_xlsx.json
- ① = `settlement_contract_start._db_dates`(판정표 대상 계약 + DB 체결일) 계정 · ② = json '계정' 중 ① 에 없는 계정
- 대조표 = <결과>/D503_계약일_대조.csv·.md (계정 · json 계약일 · 관리대장 계약일(블록 전부 · 가장 이른 날) · 같음/다름/없음)
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from coupang_analytics import input_list as IL                       # noqa: E402
from coupang_analytics import registry_snapshot as RS                # noqa: E402
from coupang_analytics import settlement_contract_start as CS        # noqa: E402


def xlsx_grid(path: Path) -> tuple[str, list, list]:
    """구글 읽기(read_ledger_rows)와 같은 (시트명, 값 격자, 취소선 격자) — 필수 머리 있는 시트 · 숨긴 줄 반영."""
    wb = openpyxl.load_workbook(path, data_only=True)
    for ws in wb.worksheets:
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        _, hrow = IL._find_header_row(rows, lambda h: all(n in h for n in IL._REQUIRED))
        if hrow < 0:
            continue
        strike = [[bool(getattr(c.font, "strike", False)) for c in r] for r in ws.iter_rows()]
        hidden = {r for r, d in ws.row_dimensions.items() if d.hidden}
        rows, strike = IL.apply_hidden_rows(rows, strike, hidden)
        return ws.title, rows, strike
    raise SystemExit(f"필수 머리 시트 없음: {path}")


def main() -> None:
    src, inputs, seldoc, out = (Path(a) for a in sys.argv[1:5])
    out.mkdir(parents=True, exist_ok=True)
    title, rows, strike = xlsx_grid(src)
    snap = RS.snapshot(rows, strike)
    snap["시트"], snap["원본"] = title, str(src)
    (out / "관리대장_사본_xlsx.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1), encoding="utf-8")
    blocks = snap["contracts"]
    notes: list = []
    one = CS._db_dates(seldoc, notes)
    sheet = CS.confirmed_sheet(inputs, notes)
    two = {a: str(x.get("계약일") or "")[:10] for a, x in sheet.items() if a not in one}
    active = set(snap["ledger_ids"]) | {a["id"] for a in snap["accounts"]}
    lines = []
    for aid in sorted(two):
        jd = two[aid]
        bl = blocks.get(aid) or []
        days = [b["계약일_값"] for b in bl if b.get("계약일_값")]
        raw = [b["계약일"] for b in bl if b.get("계약일") and not b.get("계약일_값")]
        first = min(days) if days else ""
        if not bl:
            verdict = "없음(대장에 계정 없음)" if aid not in active else "없음(계약 블록 없음)"
        elif not days:
            verdict = "없음(계약일 칸 날짜 꼴 아님)"
        elif first == jd:
            verdict = "같음"
        else:
            verdict = "다름" + ("(json 날짜가 다른 블록에 있음)" if jd in days else "")
        lines.append({"계정": aid, "json 계약일": jd, "관리대장 가장 이른 계약일": first,
                      "관리대장 블록 계약일": " · ".join(f"{b['행']}행 {(b['계약일'] or '-').replace(chr(10), ' ')}" for b in bl),
                      "글 꼴 계약일": " · ".join(raw), "판정": verdict})
    with open(out / "D503_계약일_대조.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(lines[0]) if lines else ["계정"])
        w.writeheader()
        w.writerows(lines)
    md = [f"# D-503 계약일 출처 ② 대조 — 관리대장 `{src.name}` 시트 '{title}'", "",
          f"- ① 계정(판정표 대상 계약 + DB) {len(one)} · json '계정' {len(sheet)} · ② 사용 계정(json 중 ① 밖) {len(two)}",
          f"- 관리대장 계약 블록 있는 계정 {len(blocks)} · 블록 {sum(len(v) for v in blocks.values())}", "",
          "| 계정 | json 계약일 | 관리대장 가장 이른 계약일 | 관리대장 블록(행 계약일) | 판정 |", "|---|---|---|---|---|"]
    md += [f"| {x['계정']} | {x['json 계약일']} | {x['관리대장 가장 이른 계약일'] or '-'} | {x['관리대장 블록 계약일'] or '-'} | {x['판정']} |"
           for x in lines]
    md += ["", "읽기 안내: " + " · ".join(notes) if notes else ""]
    (out / "D503_계약일_대조.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    from collections import Counter
    print("② 계정", len(two), dict(Counter(x["판정"].split("(")[0] for x in lines)))


if __name__ == "__main__":
    main()
