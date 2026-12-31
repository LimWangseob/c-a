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


def _seldoc(seldoc: Path):
    from coupang_analytics import settlement_seldoc_source as SS
    from coupang_analytics import statement_jobs_seldoc as JOB
    return SS, SS.load_contracts(JOB.find_db(seldoc))


def recall_types(seldoc: Path) -> JC.Recall | None:
    """② 계약유형 — 확정 유형 36개(대상·제외·확인 필요) 기대 · 유형의 관리대상 아닌 계약마다 DB 분류 규칙 → 모두 같은 값일 때만 그 값."""
    p = seldoc / "셀독_계약유형_판정.json"
    if not p.is_file():
        return None
    SS, contracts = _seldoc(seldoc)
    exp = {k.strip(): v["판정"] for k, v in json.loads(p.read_text(encoding="utf-8"))["유형"].items()}

    def decide(t: str):
        got = {(v.value if (v := JR.contract_type(c.doc_kind, c.big)) else None)
               for c in contracts.values() if c.kind.strip() == t and not c.managed}
        return got.pop() if len(got) == 1 else None
    return JC.measure(exp, decide)


def recall_types_contract(seldoc: Path) -> JC.Recall | None:
    """② 계약유형 보조 — 계약 판정표가 '대상'으로 둔 계약(사람 확정)을 규칙이 '제외'로 뒤집지 않는지(관리대상·낱말 규칙 계약 = 규칙 안 닿음)."""
    p = seldoc / "셀독_계약상품군_판정.json"
    if not p.is_file():
        return None
    SS, contracts = _seldoc(seldoc)
    judged = json.loads(p.read_text(encoding="utf-8"))["계약"]
    exp = {d: "대상" for d, j in judged.items() if j.get("판정") == "대상" and d in contracts}

    def decide(d: str):
        c = contracts[d]
        if c.managed or SS.contract_kind(c.kind) != "규칙 밖":
            return None
        v = JR.contract_type(c.doc_kind, c.big)
        return v.value if v else None
    return JC.measure(exp, decide)


def _digital(inputs: Path) -> dict | None:
    p = inputs / "svc_digital_judge.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def recall_digital(inputs: Path) -> JC.Recall | None:
    """③ 가전 — 쓰는 규칙 = 요율 거름(가전 요율 밖 = 일반 · 지금 코드 `DIGITAL_RATES`) · 가전 요율 상품 = 못 정함(→ AI)."""
    from coupang_analytics.settlement_statement_context import DIGITAL_RATES
    d = _digital(inputs)
    if d is None:
        return None
    return JC.measure({k: bool(v["가전"]) for k, v in d.items()}, lambda k: None if d[k]["요율"] in DIGITAL_RATES else False)


def recall_digital_rate(inputs: Path) -> JC.Recall | None:
    """③ 가전 후보(안 씀) — 요율 5.8·6.4 = 가전 · 7.8 = 못 정함(표본 수를 보이려고만 잼)."""
    d = _digital(inputs)
    if d is None:
        return None
    return JC.measure({k: bool(v["가전"]) for k, v in d.items() if v["요율"] in (5.8, 6.4, 7.8)},
                      lambda k: True if d[k]["요율"] in (5.8, 6.4) else None)


def recall_newcontract(inputs: Path, xlsx: Path | None, people_csv: Path | None) -> JC.Recall | None:
    """④ 신규계약자 짝 — 확정 `신규계약자_계약일.json` 근거(계약자·사업자·계약일) → 계정 기대 · 규칙 = 대표자·사업자 이름 같음 한 계정."""
    import csv
    from coupang_analytics import judge_newcontract as JN
    p = inputs / "신규계약자_계약일.json"
    if not (p.is_file() and xlsx and xlsx.is_file() and people_csv and people_csv.is_file()):
        return None
    exp = JN.fixed_pairs(json.loads(p.read_text(encoding="utf-8"))["계정"])
    rows = {r.key: r for r in JN.read_rows(xlsx, [])}
    with people_csv.open(encoding="utf-8-sig") as f:
        people = list(csv.DictReader(f))

    def decide(k: str):
        v = JN.rule(rows[k], people) if k in rows else None
        return v.value if v else None
    return JC.measure(exp, decide)


TABLES = {"본인차감": lambda a: recall_own(a.inputs), "계약유형": lambda a: recall_types(a.seldoc),
          "계약유형(계약 판정표 대상)": lambda a: recall_types_contract(a.seldoc),
          "가전(요율 거름 · 씀)": lambda a: recall_digital(a.inputs), "가전(5.8·6.4 = 가전 · 후보 안 씀)": lambda a: recall_digital_rate(a.inputs),
          "신규계약자 짝": lambda a: recall_newcontract(a.inputs, a.newxlsx, a.people)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", type=Path, default=ROOT / "output" / "정산서" / "입력")
    ap.add_argument("--seldoc", type=Path, default=ROOT / "output" / "정산서" / "입력_셀독")
    ap.add_argument("--newxlsx", type=Path, help="신규계약자현황 엑셀(④ · 입력 폴더 밖 원본)")
    ap.add_argument("--people", type=Path, help="사업자_대응표.csv(④ · 정산서 실행이 쓴 것)")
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
