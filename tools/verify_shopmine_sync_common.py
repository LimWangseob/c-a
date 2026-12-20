"""샵마인 비번 동기화 검증 — 공통 준비(경로·가짜 객체·도우미).

verify_shopmine_sync_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_shopmine_sync_offline.py 하나로 한다(게이트 목록도 그 파일).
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

# 결과·리포트·디스크 어디에도 나오면 안 되는 비번 값들
SECRET = "S3cret!login"
SM_VALUES = ["newA", "newD", "oldA", "oldB", "cpw", "dpw1", "dpw2", "fpw"]

HEADER = ["대표자명", "사업자명", "계정아이디", "비밀번호", "상품명"]
# 비번 열 = index 3 → "D". shopA 2줄 같은값 · shopD 2줄 다른값(통일 대상) · shopF 는 샵마인에 없음.
LEDGER_ROWS = [
    HEADER,                                        # row 1
    ["김", "A사", "shopA", "oldA", "상품1"],        # row 2
    ["", "", "shopA", "oldA", "상품2"],             # row 3
    ["이", "B사", "shopB", "oldB", "상품1"],        # row 4
    ["박", "C사", "shopC", "cpw", "상품1"],         # row 5
    ["최", "D사", "shopD", "dpw1", "상품1"],          # row 6
    ["", "", "shopD", "dpw2", "상품2"],               # row 7
    ["정", "F사", "shopF", "fpw", "상품1"],         # row 8
]
SHOPMINE = {
    "shopA": "newA",   # 다름 → 갱신(행 2,3)
    "shopB": "",       # 샵마인 비번 없음 → 건너뜀
    "shopC": "cpw",    # 같음
    "shopD": "newD",   # 다름(d1·d2 둘 다와) → 갱신·통일(행 6,7)
    "shopE": "eee",    # 샵마인에만 → 리포트만
}


def ok(msg):
    print(f"  ✔ {msg}")


class FakeClient:
    def __init__(self):
        self.writes = []
        self.backups = []                       # (source, new_title, 그 시점까지의 쓰기 수)

    def duplicate_sheet(self, source_title, new_title):
        self.backups.append((source_title, new_title, len(self.writes)))   # 쓰기 전이면 셋째=0
        return 999

    def write_values(self, sheet, rows, start, raw=False):
        self.writes.append((sheet, start, rows[0][0], raw))
