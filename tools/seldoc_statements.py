"""셀독 정산서 만들기 — 입력 폴더 하나 → 셀독 정산서(계약자(계정)마다 파일 1개 = 전체 요약 + 계약 1건 시트 1장 · D-492). 본체 = `statement_jobs_seldoc.run_job` make 단계(배치 D-399 와 같은 코드).
계산 없음: 숫자 = 위탁정산서 계약 1장 파일(D-225 ① · D-473). 이식 시험(`docs/port.toml`)과 손 실행이 같이 쓴다.

입력 폴더:
  설정.json      = {"기준일": "YYYY-MM-DD", "발행일": "YYYY-MM-DD", "파일 시각": "yymmdd_HHMMSS", "계정": [계정ID, …]}
                   ('파일 시각' = 결과 파일 이름 끝 · 같은 입력 = 같은 이름 · '계정' 빈 목록 = 판정표·이름 후보 계정 전부)
  위탁정산서/    = 위탁정산서 계약 1장 파일(`정산서_{계정ID}_계약_{문서ID}.xlsx`)
  상품군정산서/  = (있으면) 계약이 여럿인 계정의 상품군 위탁정산서(같은 이름 규칙)
  입력_셀독/     = 사업자_대응표.csv · 셀독_계약상품군_판정.json · 계약서_정밀분석_DB*.xlsx 1개
막는 사유(판정 없음·DB 에 없는 계약·위탁정산서 없음·입력 파일 없음 등)가 하나라도 있으면 파일을 만들지 않고 이유를 알리고 멈춘다.
결과는 '_검산전' 폴더에 먼저 쓰고, 검산이 모두 맞을 때만 결과 폴더로 옮긴다(틀린 결과를 완성본 자리에 두지 않음).
검산(만든 파일을 다시 읽음): ① 만든 계약 시트 = 대상 계약(빠짐·겹침 없음) · 파일 = 계정마다 1개 · 첫 시트 = 전체 요약(계약 줄 수 = 시트 수)
② 계약 시트 실적·입금 완료·예정·보류 = 그 계약 위탁정산서 값.

    python tools/seldoc_statements.py --input <입력 폴더> --output <결과 폴더>
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import openpyxl  # noqa: E402

from coupang_analytics import judge_core as JC  # noqa: E402
from coupang_analytics import settlement_seldoc_book as BK  # noqa: E402
from coupang_analytics import settlement_seldoc_groups as G  # noqa: E402
from coupang_analytics import settlement_seldoc_source as SS  # noqa: E402
from coupang_analytics import statement_jobs_seldoc as JOB  # noqa: E402
from coupang_analytics.core import log  # noqa: E402

VERSION = "R323"
SETTINGS = "설정.json"
DRAFT = "_검산전"
SETTLE = ("입금 완료", "입금 예정", "보류")     # 셀독 정산서 '쿠팡 정산 요약' 칸 이름(settlement_seldoc_sheet) · 값 = 같은 줄 Q열


def _settings(inp: Path) -> dict:
    p = inp / SETTINGS
    if not p.is_file():
        raise SS.SeldocInputError(f"{JOB.PREFIX}{SETTINGS} 없음")
    cfg = json.loads(p.read_text(encoding="utf-8"))
    miss = [k for k in ("기준일", "발행일", "파일 시각", "계정") if k not in cfg]
    if miss:
        raise SS.SeldocInputError(f"{JOB.PREFIX}{SETTINGS} 칸 없음 {miss}")
    return cfg


def _source(inp: Path, sid: str) -> Path:
    """그 계약의 위탁정산서 계약 1장 — 상품군정산서·위탁정산서 중 정확히 한 곳(둘 다·없음 = 검산 틀림으로 알림)."""
    aid, doc = sid.split(":", 1)
    found = [p for p in (G.group_path(inp / "상품군정산서", aid, doc), G.group_path(inp / "위탁정산서", aid, doc)) if p.is_file()]
    if len(found) != 1:
        raise SS.SeldocInputError(f"{sid} 위탁정산서 계약 1장 {len(found)}개(1개여야 함)")
    return found[0]


def _made_values(path: Path, sheet: str) -> dict:
    """만든 셀독 정산서 계약 시트에서 실적(F5)·정산 요약 칸(12행부터 · Q열)을 읽음."""
    wb = openpyxl.load_workbook(path)
    try:
        ws = wb[sheet]
        out = {"실적": ws["F5"].value}
        for row in ws.iter_rows(min_row=12):
            for c in row:
                if c.value in SETTLE and c.value not in out:
                    out[c.value] = ws[f"Q{c.row}"].value
    finally:
        wb.close()
    return out


def _book_shape(files: list[Path], sheets: list[dict]) -> list:
    """파일마다 [첫 시트 이름, 요약 계약 줄 수, 계약 시트 수, 계정 수] 가 [전체 요약, n, n, 1] 이 아닌 파일."""
    bad = []
    for f in files:
        mine = [s for s in sheets if Path(s["file"]) == f]
        wb = openpyxl.load_workbook(f)
        try:
            names, ws = wb.sheetnames, wb.worksheets[0]
            total = next((r for r in range(5, ws.max_row + 1) if str(ws.cell(r, 1).value or "").startswith("합계")), None)
            rows = None if total is None else total - 5            # 요약 계약 줄 = 5행 ~ 합계 앞
        finally:
            wb.close()
        got = [names[0], rows, len(names) - 1, len({s["id"].split(":", 1)[0] for s in mine})]
        if got != [BK.SUMMARY, len(mine), len(mine), 1] or names[1:] != [s["sheet"] for s in mine]:
            bad.append((f.name, got))
    return bad


def _checks(inp: Path, res: dict) -> list:
    """[(무엇, 본 값, 맞음)] — 만든 파일을 다시 읽어 위탁정산서와 대조."""
    files = [Path(f) for f in res["files"]]
    sheets = res["sheets"]
    same_count = ([s["id"] for s in sheets] == res["ok"] and len(res["ok"]) == len(set(res["ok"])) and all(f.is_file() for f in files)
                  and len(files) == len({sid.split(":", 1)[0] for sid in res["ok"]}))
    bad = []
    for s in sheets:
        pf = SS.read_statement(_source(inp, s["id"]))
        want = {"실적": pf.result, "입금 완료": pf.done, "입금 예정": pf.due, "보류": pf.hold}
        got = _made_values(Path(s["file"]), s["sheet"])
        if got != want:
            bad.append((s["id"], got, want))
    shape = _book_shape(files, sheets)
    return [("만든 셀독 정산서 = 대상 계약(빠짐·겹침 없음) · 파일 = 계정마다 1개", f"계약 {len(res['ok'])}건 · 파일 {len(files)}개", same_count),
            ("파일 첫 시트 = 전체 요약(계약 줄 = 계약 시트)", f"{len(files)}개 · 다름 {shape}", not shape),
            ("셀독 정산서 실적·입금 완료·예정·보류 = 그 계약 위탁정산서 값", f"{len(sheets)}장 대조 · 다름 {bad}", not bad)]


def main() -> None:
    ap = argparse.ArgumentParser(description="셀독 정산서 만들기(입력 폴더 하나)")
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    inp, out = args.input, args.output
    JC.use_dir(out / JC.AUTO_DIR)          # 판정 보관소 = 결과 쪽(입력 `{input}` 은 안 바꿈 · 전역 D-098 ①)
    with log.start("셀독 정산서", VERSION, out) as run:
        cfg = _settings(inp)
        draft = out / DRAFT
        opts = {"root": None, "seldoc_inputs": inp / "입력_셀독", "db": None, "basis": cfg["기준일"], "issued": cfg["발행일"],
                "accounts": list(cfg["계정"]) or None, "statements": inp / "위탁정산서", "out": draft, "steps": ("make",),
                "strict": True, "stamp": cfg["파일 시각"]}
        if (inp / "상품군정산서").is_dir():
            opts["group_statements"] = inp / "상품군정산서"
        res = JOB.run_job(opts, lambda m: log.ok(m))
        if res["abort"]:
            raise SS.SeldocInputError(res["abort"])
        run.received(len(res["ok"]) + len(res["skipped"]))
        for s in res["skipped"]:                                     # strict = 막는 사유는 abort · 여기 = 막지 않는 확인 필요 줄
            run.skipped(s["id"], s["reason"])
        checks = _checks(inp, res)
        for what, seen, ok in checks:
            run.check(what, seen, ok)
        for s in res["sheets"]:
            run.done(s["id"], f"{Path(s['file']).name} [{s['sheet']}]")
        if all(ok for _, _, ok in checks):
            for f in res["files"]:
                shutil.move(f, out / Path(f).name)
            draft.rmdir()
            log.ok(DRAFT, f"셀독 정산서 {len(res['files'])}개 → 결과 폴더")


if __name__ == "__main__":
    main()
