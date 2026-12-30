"""T-231 셀독 단계 다시 돌리기 — 12-29 배치 입력(_seldoc_입력.json) 그대로 · 경로만 이 PC 사본으로 바꿈.

인자: <src 폴더(전 = HEAD 사본 · 후 = 작업 트리)> <배치 원본 폴더> <셀독 입력 폴더> <출력 폴더>
- consignor.accounts_dir = 배치 원본 consignor\\_내부_계정별 · consignor.people_map = 배치 원본 consignor\\사업자_대응표.csv(후 코드만 읽음)
- stamp = 배치 파일 이름의 것(같은 입력 = 같은 이름 → 파일·칸 대조)
- steps = make 만 · group_statements = 배치 원본 seldoc\\상품군(상품군 계산 입력이 이 PC 에 없음 · 이번 수정과 무관한 단계)
- 계약 종료 계정(_ended) = 배치 전체 엑셀 '전체 요약'의 '(정산서 없음)' 줄 계정(운용 PC 관리대장 결과 엑셀이 여기 없음 → current_accounts 만 바꿔 끼움)
결과 = <출력 폴더>\\_결과.json(run_job 반환 그대로) · 로그 = _로그.txt
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

src, raw, sel, out = (Path(a) for a in sys.argv[1:5])
sys.path.insert(0, str(src))

import openpyxl  # noqa: E402

from coupang_analytics import settlement_statement_scope as SCOPE  # noqa: E402
from coupang_analytics import statement_jobs_seldoc as JOB  # noqa: E402

opts = json.loads((raw / "_seldoc_입력.json").read_text(encoding="utf-8"))
cons = raw / "consignor"
opts["consignor"]["accounts_dir"] = str(cons / "_내부_계정별")
opts["consignor"]["people_map"] = str(cons / "사업자_대응표.csv")
opts["consignor"]["out"] = str(cons)
opts.update({"seldoc_inputs": str(sel), "out": str(out), "stamp": "261229_144937", "log": None,
             # 상품군 계산(groups) 입력 = 운용 PC 정산 자료·정산전용상품 시트 → 이 PC 에 없음 · 배치가 만든 상품군 파일을 그대로 읽음(make 만)
             "steps": ("make",), "group_statements": str(raw / "seldoc" / "상품군")})

book = next(cons.glob("전체_위탁정산서_*.xlsx"))
wb = openpyxl.load_workbook(book, read_only=True, data_only=True)
rows = list(wb["전체 요약"].iter_rows(values_only=True))
wb.close()
ended = {str(r[2]) for r in rows if r and any(str(c or "").strip() == "(정산서 없음)" for c in r)}
with open(cons / "사업자_대응표.csv", encoding="utf-8-sig") as f:
    import csv
    every = {r["계정ID"].strip() for r in csv.DictReader(f)}
SCOPE.current_accounts = lambda _output: every - ended

out.mkdir(parents=True, exist_ok=True)
lines: list[str] = []
res = JOB.run_job(opts, lines.append)
(out / "_결과.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
(out / "_로그.txt").write_text("\n".join(lines + [f"계약 종료(바꿔 끼움) = {sorted(ended)}"]), encoding="utf-8")
print(f"ok {len(res['ok'])} · skipped {len(res['skipped'])} · files {len(res['files'])} · abort {res['abort']} · 종료 {sorted(ended)}")
