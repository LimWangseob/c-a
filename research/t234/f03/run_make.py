"""F-03 전후 대조용 — 셀독 정산서 make 단계만 한 번 돌림(src 를 골라 고치기 전·후 코드를 같은 입력에).

    python run_make.py --src <src 폴더> --statements <위탁 계약 장 폴더> --seldoc-inputs <입력_셀독> --out <결과> --basis YYYY-MM-DD
        --issued YYYY-MM-DD --stamp yymmdd_HHMMSS [--accounts a,b] [--group-statements <폴더>]

판정 AI 끔(judge_ai False · 실 API 금지) · 판정 보관소 = 결과 폴더 아래(입력 폴더 안 바꿈 · 전역 D-098) · 결과 = out\\_res.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    for k in ("src", "statements", "seldoc-inputs", "out", "basis", "issued", "stamp"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--accounts", default="")
    ap.add_argument("--group-statements", default="")
    a = ap.parse_args()
    sys.path.insert(0, a.src)
    from coupang_analytics import judge_core as JC
    from coupang_analytics import statement_jobs_seldoc as JOB
    out = Path(a.out)
    JC.use_dir(out / "판정_자동")
    opts = {"root": None, "seldoc_inputs": Path(a.seldoc_inputs), "db": None, "basis": a.basis, "issued": a.issued,
            "accounts": [x for x in a.accounts.split(",") if x] or None, "statements": Path(a.statements), "out": out / "seldoc",
            "steps": ("make",), "strict": False, "stamp": a.stamp, "judge_ai": False}
    if a.group_statements:
        opts["group_statements"] = Path(a.group_statements)
    logs: list[str] = []
    res = JOB.run_job(opts, logs.append)
    out.mkdir(parents=True, exist_ok=True)
    (out / "_res.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    (out / "_log.txt").write_text("\n".join(logs), encoding="utf-8")
    print(f"ok {len(res['ok'])} · files {len(res['files'])} · skipped {len(res['skipped'])} · abort {res['abort']}")


if __name__ == "__main__":
    main()
