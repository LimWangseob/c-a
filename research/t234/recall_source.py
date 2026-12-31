"""⑥ 출처 판정 규칙 재현율(D-501 ④ · T-234 단계 2) — 읽기만.

규칙 후보 = 근거 줄 이름이 판정대상 상품명(등록명)·노출명과 띄어쓰기·대소문자·하이픈만 다름(PROMPT 기준 1) → '관리'(①옛대장 먼저).
기대 = 입력 `관리상품_출처판정.json`(확정) · 판정대상·근거 = T33 전계정 판정 요청 묶음(11-13 · 같은 판정의 입력).

    python research/t234/recall_source.py [--inputs output/정산서/입력] [--packets output/_분석_261113_T33_전계정판정/판정요청]
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def norm(s) -> str:
    return re.sub(r"[\s\-]", "", str(s or "")).lower()


def rule(pk: dict) -> dict:
    """{등록상품ID: 출처} — 이름 같음 규칙."""
    rows = [("옛 대장", r.get("상품")) for r in pk["근거자료"]["① 옛대장"]] + \
           [("이력원장", r.get("상품명")) for r in pk["근거자료"]["② 이력원장"]]
    out = {}
    for t in pk["판정대상"]:
        names = {norm(t["상품명"])} | {norm(x) for x in t.get("노출명") or []}
        for src, n in rows:
            if n and norm(n) in names:
                out[t["등록상품ID"]] = src
                break
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", type=Path, default=ROOT / "output/정산서/입력")
    ap.add_argument("--packets", type=Path, default=ROOT / "output/_분석_261113_T33_전계정판정/판정요청")
    a = ap.parse_args()
    conf = json.loads((a.inputs / "관리상품_출처판정.json").read_text(encoding="utf-8"))["계정"]
    c: Counter = Counter()
    rows: list = []
    for aid, exp in sorted(conf.items()):
        p = a.packets / f"요청_{aid}.json"
        if not p.is_file():
            c["묶음 없음 계정"] += 1
            continue
        pk = json.loads(p.read_text(encoding="utf-8"))
        got = rule(pk)
        for pid in sorted(set(exp) | set(got)):
            e, g = exp.get(pid), got.get(pid)
            if g is None:
                c["못 정함"] += 1
                continue
            ok = e is not None and e["판정"] == "관리" and e["출처"] == g
            c["같음" if ok else "다름"] += 1
            if not ok:
                rows.append((aid, pid, g, e and (e["출처"], e["판정"], e.get("원문"))))
    print(dict(c), "기대 건수", sum(len(v) for v in conf.values()))
    for r in rows:
        print("다름", r)


if __name__ == "__main__":
    main()
