"""신규계약자 셀독 정산(T-224) — 입력 폴더(계약표·단가표·계약별결과·정산서·판매 자료)로 정산표 + 계약별 셀독 정산서 엑셀 1개를 만든다.

산식·규칙 = `src/coupang_analytics/newcontract_rows.py` 머리말 · 입력 형식 = `newcontract_input.py` 머리말.
계약별결과·정산서 = 준비 단계 `tools/newcontract_prepare.py`(앱 정산 자료 + 배정표)가 만든다.
입력이 틀리면(파일·시트·칸 없음·숫자 아님·단가표에 없는 상품·개수 불일치 등) 이유를 알리고 멈춘다(결과 파일 안 만듦).
검산이 하나라도 틀리면 결과는 '…_검산전.xlsx' 이름으로만 남는다(완성본 이름으로 내보내지 않음).

    python tools/newcontract_settle.py --input <입력 폴더> --output <결과 폴더>
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import openpyxl  # noqa: E402

from coupang_analytics.core import log  # noqa: E402
from coupang_analytics.newcontract_input import read  # noqa: E402
from coupang_analytics.newcontract_rows import build_rows, check_rows  # noqa: E402
from coupang_analytics.newcontract_table import TABLE, TOP, write  # noqa: E402

VERSION = "T-224"


def _row_log(x, orig, off, pre) -> None:
    log.ok({"행": x["행"], "계정": x["계정"], "정산서": x["정산서 파일"], "계약일": x["계약일"],
            "정산서 완료·예정·보류": (orig.done, orig.due, orig.hold)},
           {"앱이 이미 체결일 기준(빼지 않음)": x.get("앱기준"), "뺀 값(계약일 전 줄)": off, "체결일 전 주문": pre,
            "계약일부터 판매": bool(x.get("일별"))})


def _reread(path: Path, rows: list) -> list:
    """저장한 엑셀을 다시 읽어 검산 — [(무엇, 본 값, 맞음)]."""
    wb = openpyxl.load_workbook(path)
    try:
        ws = wb[TABLE]
        seen = [ws.cell(i, 1).value for i in range(TOP + 1, TOP + 1 + len(rows))]
        want = [x["행"] for x in rows]
        bad: list = []
        for x in rows:
            C = x.get("칸")
            if not C:
                continue
            sh = wb[x["시트"]]
            got = tuple(sh[C[k].replace("$", "")].value for k in ("완료", "예정", "보류"))
            if got != (x["pf"].done, x["pf"].due, x["pf"].hold):
                bad.append((x["행"], got))
            if "원가줄" in x and C.get("단가"):
                a, z = (int(p.replace("$O$", "")) for p in C["단가"].split(":"))
                prices = [sh.cell(k, 15).value for k in range(a, z + 1)]
                if x["원가줄"] and prices != [e["단가"] for e in x["원가줄"]]:
                    bad.append((x["행"], "단가", prices))
    finally:
        wb.close()
    return [("정산표 줄 = 계약표 줄(순서·빠짐·겹침 없음)", f"{len(seen)}줄", seen == want),
            ("정산서 시트 입금 완료·예정·보류·계약 단가 칸 = 계산 값", f"{sum(1 for x in rows if x.get('칸'))}장 · 다름 {bad}", not bad)]


def main() -> None:
    ap = argparse.ArgumentParser(description="신규계약자 셀독 정산표")
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    with log.start("신규계약자 셀독 정산", VERSION, args.output) as run:
        inp = read(args.input)
        run.received(len(inp.rows))
        rows = build_rows(inp, _row_log)
        name = f"신규계약자_셀독정산_{inp.basis.replace('-', '')}기준_발행{inp.issued.replace('-', '')}"
        draft = write(args.output / f"{name}_검산전.xlsx", rows, inp)
        checks = check_rows(rows) + _reread(draft, rows)
        for what, seen, ok in checks:
            run.check(what, seen, ok)
        for x in rows:
            run.done(f"{x['행']}행 {x['계약자']}", {"상태": x["상태"], "시트": x.get("시트"), "회사 몫": x.get("회사")})
        if all(ok for _, _, ok in checks):
            final = args.output / f"{name}.xlsx"
            final.unlink(missing_ok=True)
            draft.rename(final)
            log.ok(str(draft.name), str(final.name))


if __name__ == "__main__":
    main()
