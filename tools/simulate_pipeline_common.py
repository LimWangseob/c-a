"""파이프라인 시뮬레이션 — 공통 준비(경로·가짜 객체·도우미).

simulate_pipeline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 simulate_pipeline.py 하나로 한다(게이트 목록도 그 파일).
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

import openpyxl  # noqa: E402

from coupang_analytics import config  # noqa: E402
from coupang_analytics import pipeline as P  # noqa: E402
from coupang_analytics.input_list import Account, InputList, Option, Product  # noqa: E402

# 프록시(노출순위 egress)는 외부 의존 — 시뮬/게이트 대상 아님. config.apply_proxy_override 는 미설정 시
# '기본 ON'이라, 프록시 인프라가 없는 게이트에서 순위가 스킵돼 버린다 → 무력화해 '프록시 OFF' 기준선으로
# 돈다(프록시 자체 검증은 test_proxy_patch·verify_offline[P]가 전담).
config.apply_proxy_override = lambda log=None: None

_LOGIN_FAIL_ID = "FAIL"
_STATE = {"discover_calls": 0, "crash_at": None, "error_at": None,
          "need_login": set(), "block_login": set(), "pw_fail": set()}


# ── 운영 조합 실행 헬퍼(D-022 B5 — 운영 호출과 같은 인자) ──────────────────
def _run1(il, d: Path, **kw) -> Path:
    """① 판매수집 = 운영 run_full(키워드·순위 없음). 반환 = 그날 스냅샷."""
    kw.setdefault("on_log", lambda m: None)
    return P.run_full(il, out_dir=str(d), ai_key="sim", **kw)


def _run2(d: Path, grow: bool = False, on_log=None) -> Path:
    """② 키워드 선정 = 운영 select_keywords_stage(노출측정 없음)."""
    return P.select_keywords_stage(naver=None, ai_key="sim", out_dir=str(d), grow=grow,
                                   on_log=on_log or (lambda m: None))


def _run3(d: Path, date_label=None, on_log=None) -> Path:
    """③ 반자동 순위 = 운영 track_ranks_stage. 반환 = 마스터."""
    return P.track_ranks_stage(out_dir=str(d), on_log=on_log or (lambda m: None),
                               date_label=date_label)


def _ops(il, d: Path, grow: bool = False, **kw) -> Path:
    """전체실행 = ①→②→③(운영 do_run_full 전체실행 분기와 같은 순서). 반환 = ③ 이후 마스터."""
    log = kw.setdefault("on_log", lambda m: None)
    _run1(il, d, **kw)
    _run2(d, grow=grow, on_log=log)
    return _run3(d, on_log=log)


# ── 검증 헬퍼 ─────────────────────────────────────────────────
def _accounts(ids) -> InputList:
    """ids 순서대로 계정(상품 1개·옵션 1개). 첫 계정=계약(로켓그로스), 나머지=개인."""
    accts = []
    for idx, aid in enumerate(ids):
        opt = Option(label=f"옵-{aid}", vendor_item_ids=[f"vid-{aid}"], product_ids=[])
        kind = config.KIND_CONTRACT if idx == 0 else config.KIND_PERSONAL
        prod = Product(name=f"상품-{aid}", options=[opt], kind=kind)
        accts.append(Account(aid, f"대표-{aid}", f"비즈-{aid}", [prod]))
    return InputList(accounts=accts, errors=[])


def _account_one_vid(vid: str, name: str = "상품-a1") -> InputList:
    """상품 1개·옵션 1개(vid 지정) 계정 — vid 변경 마이그레이션 검증용."""
    opt = Option(label="", vendor_item_ids=[vid], product_ids=[])
    prod = Product(name=name, options=[opt], kind=config.KIND_CONTRACT)
    return InputList(accounts=[Account("a1", "대표-a1", "비즈-a1", [prod])], errors=[])


def _sheets(path: Path) -> set[str]:
    # 계정(사업자) 시트만 — 특수 시트(상품ID·목차·계정정보·수집스탬프·중단·순위묶음 D-257·날짜기준 D-369)는 제외
    return set(openpyxl.load_workbook(path).sheetnames) - {
        "_상품ID", "목차", "계정 목록", "_계정정보", "_수집스탬프", "_마케팅", "_중단", "통합판매현황", "_순위묶음",
        "_날짜기준"}


def _keywords_in(path: Path) -> set[str]:
    wb = openpyxl.load_workbook(path)
    out = set()
    for ws in wb.worksheets:
        for r in range(1, ws.max_row + 1):
            # 키워드명 = A열(레이아웃 v4 좌측확장·G=노출순위 행)
            if _n(ws.cell(r, 7).value) == config.M_RANK and ws.cell(r, 1).value:
                out.add(ws.cell(r, 1).value)
    return out


def _date_headers(path: Path) -> set[str]:
    wb = openpyxl.load_workbook(path)
    out = set()
    for ws in wb.worksheets:
        for r in range(1, ws.max_row + 1):
            if _n(ws.cell(r, 7).value) == "날짜":
                for c in range(8, ws.max_column + 1):
                    if ws.cell(r, c).value:
                        out.add(ws.cell(r, c).value)
    return out


def _n(v):
    return str(v).strip() if v is not None else ""


def _check(cond: bool, msg: str) -> None:
    print(f"    {'[통과]' if cond else '[실패]'} {msg}")
    if not cond:
        raise AssertionError(msg)
