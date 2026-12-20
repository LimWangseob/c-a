"""상품이력관리원장 검증 — 공통 준비(경로·가짜 객체·도우미).

verify_registry_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_registry_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass
from coupang_analytics import registry_model as M  # noqa: E402

# 원장 잠금 격리 — 테스트가 실제 output/_원장.lock 을 건드리지 않게(임시 폴더).
LOCK = str(Path(tempfile.mkdtemp(prefix="reglock_")) / "_원장.lock")

# ── 가짜 관리대장 ─────────────────────────────────────────────────
# 실제 셀독리스트처럼 1행=예시, 2행=헤더. '완료일자'가 뒤(체험단)에 한 번 더 있다(앞쪽=그로스를 써야 함).
HDR = ["구분", "대표자명", "사업자명", "계정아이디", "비밀번호", "계약금", "체험단 주체", "상품명",
       "그로스 재고 (자동갱신 09.20)", "요청수량", "작업수량", "박스", "파레트", "완료일자", "출고일자",
       "1차체험단", "완료일자"]
W = len(HDR)
C_ACCT, C_PROD = 3, 7


def P(name, growth=("", "", "", "", "", ""), stock="", struck=False):
    return {"name": name, "growth": growth, "stock": stock, "struck": struck}


def A(aid, rep, biz, pw, dep="", exp="", products=(), struck=False):
    return {"aid": aid, "rep": rep, "biz": biz, "pw": pw, "dep": dep, "exp": exp,
            "products": list(products), "struck": struck}


def ledger(accounts):
    rows = [["예시"] + [""] * (W - 1), list(HDR)]
    strike = [[False] * W, [False] * W]
    for a in accounts:
        items = a["products"] or [None]
        for i, p in enumerate(items):
            row, srow = [""] * W, [False] * W
            if i == 0:
                row[1:7] = [a["rep"], a["biz"], a["aid"], a["pw"], a["dep"], a["exp"]]
                srow[C_ACCT] = a["struck"]
            if p:
                row[7], row[8] = p["name"], p["stock"]
                row[9:15] = list(p["growth"])
                row[16] = "체험단완료"          # 뒤쪽 '완료일자'(체험단) — 그로스 완료일자로 잡히면 안 됨
                srow[C_PROD] = p["struck"]
            rows.append(row)
            strike.append(srow)
    return rows, strike


def snap_of(accounts):
    rows, strike = ledger(accounts)
    return M.parse_ledger(rows, strike, "셀독리스트")


def day(d, h=18):
    return datetime(2026, 10, d, h, 0, 0)


def base():
    return [
        A("example01", "홍길동", "(주)예시상사", "pass!123", "300만", "셀독", [
            P("예시 비타민C 120정", ("100", "80", "3", "", "26.09.10", "26.09.12"), "418"),
            P("예시 오메가3 60캡슐", ("", "", "", "", "", ""), "5"),
            P("--"),                                        # 상품명 아님 → 제외
        ]),
        A("sample22", "김예시", "예시마켓", "0012", "-", "판매자", [
            P("예시 캠핑테이블", struck=True)]),             # 상품 취소선
        A("demo333", "이샘플", "샘플스토어", "demo#77", "200만", "셀독", [
            P("예시 마스카라")], struck=True),                # 계정 취소선
        A("nopd", "박없음", "무상품상사", "np!1"),              # 상품 없는 계정
    ]


def kinds(events, sheet=None):
    return [(e.sheet, e.kind, e.account_id, e.product, e.item) for e in events
            if sheet is None or e.sheet == sheet]


def status(reg, aid, prod):
    return reg.row_status(aid, prod)


def ok(msg):
    print(f"  ✔ {msg}")


# ── 구글시트 입출력(가짜 클라이언트) ─────────────────────────────
class FakeClient:
    def __init__(self):
        self.grids: dict[str, list[list[str]]] = {}
        self.writes: list = []
        self.batches: list = []

    def sheet_titles(self):
        return list(self.grids)

    def sheet_id(self, title):
        return (list(self.grids).index(title) + 1) if title in self.grids else None

    def ensure_sheets(self, titles):
        for t in titles:
            self.grids.setdefault(t, [])
        return {t: self.sheet_id(t) for t in titles}

    def read_values(self, sheet, cell_range=None):
        out = []
        for r in self.grids[sheet]:
            r = list(r)
            while r and r[-1] in ("", None):
                r.pop()
            out.append(r)
        while out and not out[-1]:
            out.pop()
        return out

    def write_values(self, sheet, rows, start="A1", raw=False):
        self.writes.append((sheet, start, raw))
        g = self.grids[sheet]
        r0 = int(re.sub(r"\D", "", start)) - 1
        c0 = 0
        for ch in re.sub(r"\d", "", start):
            c0 = c0 * 26 + ord(ch) - 64
        c0 -= 1
        while len(g) < r0 + len(rows):
            g.append([])
        for i, row in enumerate(rows):
            vals = [("" if v is None else str(v)) for v in row]
            if c0 == 0:
                g[r0 + i] = vals
            else:                                       # 열 범위 쓰기 = 그 칸들만 덮어씀(나머지 열 보존)
                cur = list(g[r0 + i]) + [""] * max(0, c0 + len(vals) - len(g[r0 + i]))
                cur[c0:c0 + len(vals)] = vals
                g[r0 + i] = cur

    def read_grid(self, sheet, *, notes=False):
        vals = self.read_values(sheet)
        return vals, [[None] * len(r) for r in vals]

    def batch_update(self, requests):
        self.batches.append(requests)
        titles = list(self.grids)
        for q in requests:
            ins = q.get("insertDimension")
            if ins and ins["range"]["dimension"] == "ROWS":
                g = self.grids[titles[ins["range"]["sheetId"] - 1]]
                s, e = ins["range"]["startIndex"], ins["range"]["endIndex"]
                for _ in range(e - s):
                    g.insert(s, [])
        return {}


def reader(accounts):
    rows, strike = ledger(accounts)
    return lambda: ("셀독리스트", rows, strike)


def _expect(exc, fn, what):
    try:
        fn()
    except exc:
        return
    raise AssertionError(f"{what} — {exc.__name__} 안 남")
