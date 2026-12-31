"""판정표 규칙 재현율 측정(D-501 ④ · T-234 단계 2) — 확정 판정 json 을 기대값으로 규칙을 잼(읽기만 · 판정 json 안 고침).

    python research/t234/judge_recall.py [--inputs output/정산서/입력] [--seldoc output/정산서/입력_셀독] [--out 결과.json]

표마다 한 줄 = 기대·같음·다름·못 정함 → '규칙 씀'(다름 0) / '규칙 안 씀'. 다름 목록은 --out 파일에.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from coupang_analytics import judge_core as JC  # noqa: E402
from coupang_analytics import judge_rules as JR  # noqa: E402


def recall_own(inputs: Path) -> JC.Recall | None:
    p = inputs / "본인차감_처리판정.json"
    if not p.is_file():
        return None
    acc = json.loads(p.read_text(encoding="utf-8"))["계정"]
    exp = {f"{a}|{k}": JR.own_kind(t) for a, items in acc.items() for k, t in items.items()}

    def decide(key: str):
        v = JR.own_deduct(key.split("|", 1)[1])
        return v.value if v else None
    return JC.measure(exp, decide)


TABLES = {"본인차감": lambda a: recall_own(a.inputs)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", type=Path, default=ROOT / "output" / "정산서" / "입력")
    ap.add_argument("--seldoc", type=Path, default=ROOT / "output" / "정산서" / "입력_셀독")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    report = {}
    for name, fn in TABLES.items():
        rc = fn(a)
        if rc is None:
            print(f"{name}: 확정 판정표 없음 — 못 잼")
            continue
        print(rc.line(name))
        report[name] = {"같음": rc.same, "다름": rc.diff, "못 정함": rc.undecided}
    if a.out:
        a.out.write_text(json.dumps(report, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
