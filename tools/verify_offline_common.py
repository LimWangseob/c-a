"""오프라인 실증 — 공통 준비(경로·가짜 객체·도우미).

verify_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

_REAL_INPUT = Path(r"D:\토탈셀러\셀독\토탈셀러_셀독 관리 대장 (3).xlsx")


def _ok(msg: str) -> None:
    print(f"    [실증] {msg}")


def _skip(msg: str) -> None:
    print(f"    [건너뜀] {msg}")


def _rule_scope(ledger, discovered):
    """글자 규칙 매칭 경로(AI 장애 시 대체·D-009) = 운영 build_tracked(ledger, _assign(ledger, discovered))."""
    from coupang_analytics.product_match import _assign, build_tracked
    return build_tracked(ledger, _assign(ledger, discovered))
