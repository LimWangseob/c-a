"""위탁정산서(관리 상품만) 만들기 — 명령줄 입구. 계산 = `src/coupang_analytics/settlement_statements.py`(T-25 이관 · 행동 불변).

    python tools/settlement_statements.py --out <출력 폴더> --managed-output <관리기준 output> --settle-dir <output/정산>
        --stats <정산집계.xlsx> --basis YYYY-MM-DD [--inputs <입력 폴더>] [--issued YYYY-MM-DD] [--settle-only <json>]

- 입력 폴더(기본 `output/정산서/입력`) 고정 이름 = settlement_statement_context.REQUIRED.
- 장부 기준일 = 받은 지급 줄의 정산일이 빠지지 않는 날(D-137 ⑤) · 관리기준 = 마지막 정상 실행의 결과(D-137 ⑥).
- `--settle-only` 를 안 주면 원장 '정산전용상품' 시트를 구글에서 실시간으로 읽음(옛 동작).
- 정산서를 만드는 계정 = 지금 관리대장(관리기준 output 의 결과 엑셀) 계정 · 없으면 계약 종료(D-427).
"""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from coupang_analytics import settlement_statement_context as CTX  # noqa: E402
from coupang_analytics import settlement_statements as ST  # noqa: E402
from coupang_analytics import statement_jobs_consignor as JOB  # noqa: E402


def _args(argv: list[str] | None = None) -> tuple[ST.ARGS, dict]:
    ap = argparse.ArgumentParser(description="위탁정산서(관리 상품만) 만들기")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--managed-output", required=True, type=Path)
    ap.add_argument("--settle-dir", required=True, type=Path)
    ap.add_argument("--stats", required=True, type=Path)
    ap.add_argument("--basis", required=True)
    ap.add_argument("--inputs", type=Path, default=ROOT / "output" / "정산서" / "입력")
    ap.add_argument("--issued", default=f"{date.today():%Y-%m-%d}")
    ap.add_argument("--settle-only", type=Path)
    ap.add_argument("--supp", type=Path)
    ap.add_argument("--snap", type=Path)
    ap.add_argument("--only", default="", help="쉼표로 나눈 계정ID 만(시험용)")
    ap.add_argument("--no-judge-ai", action="store_true", help="판정 AI 끔(소유자 검증 지시 때만 · 기본 = 배치와 같이 켬 D-504)")
    a = ap.parse_args(argv)
    date.fromisoformat(a.basis)
    date.fromisoformat(a.issued)
    return ST.ARGS(out=a.out, managed_output=a.managed_output, settle_dir=a.settle_dir, stats=a.stats, basis=a.basis,
                   inputs=a.inputs, issued=a.issued, settle_only=a.settle_only, supp=a.supp, snap=a.snap,
                   only=tuple(x.strip() for x in a.only.split(",") if x.strip())), {"judge_ai": not a.no_judge_ai}


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    args, opts = _args(argv)
    try:
        miss = CTX.missing_inputs(args.inputs)
        if miss:
            raise FileNotFoundError(f"입력 폴더 {args.inputs} 에 없음: {', '.join(miss)}")
        args = CTX.with_settle_only(args)            # 한 실행 = 정산전용상품 사본 1개(판정 단계·정산서가 같은 사본 · D-478)
        JOB.judge_before(args, opts, print)          # ③④⑥ 판정 = 배치와 같은 단계·같은 조건(D-504)
        ST.run(args)
    except FileNotFoundError as exc:
        print(f"❌ 시작 전 중단 — {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
