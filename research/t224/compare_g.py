"""조사용(T-224 · 12-28 D-485) — 두 준비 결과 폴더의 정산서를 행 이름으로 읽어 판매 기간·A·E·F·G·입금 완료·예정을 비교한다.

    python research/t224/compare_g.py <옛 정산서 폴더> <새 정산서 폴더> <결과 json>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl


def read(p: Path) -> dict:
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    try:
        rows = list(wb["정산서"].iter_rows(values_only=True))
    finally:
        wb.close()
    out: dict = {}
    for i, r in enumerate(rows):
        b = r[1] if len(r) > 1 else None
        if b == "판매 기간":
            out["판매 기간"] = str(r[2] or "").split("\n")[0]
        elif b == "A 판매금액" and i + 1 < len(rows) and "A" not in out:
            v = rows[i + 1]
            out.update(A=v[1], E=v[2], F=v[3], G=v[4])
        elif b == "G 최종 지급액" and isinstance(r[2], (int, float)):
            out.update(입금완료=r[2], 입금예정=r[3])
    return out


def main() -> None:
    old, new, dst = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    res = {}
    for f in sorted({p.name for p in old.glob("*.xlsx")} | {p.name for p in new.glob("*.xlsx")}):
        a = read(old / f) if (old / f).is_file() else {}
        b = read(new / f) if (new / f).is_file() else {}
        diff = {k: (a.get(k), b.get(k)) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}
        res[f] = {"옛": a, "새": b, "다름": diff}
        g = (b.get("G") or 0) - (a.get("G") or 0)
        print(f"{f}: G {a.get('G')} → {b.get('G')} ({g:+,.0f}) · 다른 칸 {sorted(diff)}")
    dst.write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
