"""T-234 단계 2 전후 대조 — 셀독 계획(plan_isolated: 계약별 Job·Skip)을 실제 입력으로 떠 둠(읽기만 · AI 안 부름).
사용: python research/t234/plan_snapshot.py <셀독 입력 폴더> <결과.json> [사업자 대응표.csv] · 환경 SNAP_SRC = 옛 코드 src 폴더(전 대조)"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, os.environ.get("SNAP_SRC") or str(ROOT / "src"))
from coupang_analytics import settlement_seldoc_source as SS  # noqa: E402
from coupang_analytics import statement_jobs_seldoc as JOB  # noqa: E402

inp, out = Path(sys.argv[1]), Path(sys.argv[2])
pm = Path(sys.argv[3]) if len(sys.argv) > 3 else None
judge, people, contracts = SS.load_judge(inp), SS.load_people(inp, pm), SS.load_contracts(JOB.find_db(inp))
judge["유형"] = SS.load_types(inp)
if hasattr(JOB, "judge_types_for"):          # 새 코드 = 보관소의 AI 판정까지 합친 유형(AI 호출 없음)
    judge["유형"] = JOB.judge_types_for(inp, judge, people, contracts, ask=None, on_log=print)
aids = SS.auto_accounts(people, contracts, judge)
jobs, skips = SS.plan_isolated(people, contracts, judge, aids)
body = {"계정": aids, "만듦": sorted(f"{j.aid}|{j.contract.doc_id}|split={j.split}" for j in jobs),
        "건너뜀": sorted(f"{s.aid}|{s.doc}|{s.reason}|held={s.held}" for s in skips)}
out.write_text(json.dumps(body, ensure_ascii=False, indent=1), encoding="utf-8")
print("계정", len(aids), "만듦", len(jobs), "건너뜀", len(skips))
