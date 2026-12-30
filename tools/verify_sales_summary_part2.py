"""통합 판매현황 오프라인 검증 2부 — 관리 상품 범위(이름 바뀐 날 · D-488)·① 상품 수 새 기준(D-489). 로그인·쿠팡 호출 없음.

1부 = tools/verify_sales_summary_offline.py(T1~T13). SSOT = designs/SALES_SUMMARY.md.
    python tools/verify_sales_summary_part2.py
"""
from __future__ import annotations

import sys
import tempfile
from datetime import date

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

from coupang_analytics import config  # noqa: E402
from coupang_analytics import sales_dashboard as SD  # noqa: E402
from coupang_analytics import sales_history as SH  # noqa: E402
from coupang_analytics import sales_summary as SS  # noqa: E402
from coupang_analytics import workbook_sales as WS  # noqa: E402
from coupang_analytics.report import OptionMetric  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402


def ok(msg):
    print(f"  ✔ {msg}")


def _m(vid, name, gmv, inv, reg="RFM"):
    return OptionMetric(vid, name, "기본", "i", 0, 1, 0, registration_type=reg, gmv=gmv, orders=1, inventory_id=inv)


def _wb(aid="a1", vids=("v1",)):
    wb = OutputWorkbook.empty()
    wb.ensure_account("에벤에셀")
    wb.set_account_id("에벤에셀", aid)
    wb.ensure_product_block("에벤에셀", "상품A", config.KIND_CONTRACT, ["kw"], registered="상품A")
    wb.set_product_vids("에벤에셀", "상품A", list(vids))
    wb.apply_style()
    return wb


def _day_amounts(wb, n=3) -> list:
    """상세표 '전체 합계' 금액 줄의 최근 n일(최신이 왼쪽)."""
    cells = [list(r) for r in wb.wb[WS.SALES_SHEET].iter_rows(values_only=True)]
    i = next(k for k, r in enumerate(cells) if r[0] == "전체 합계")
    return cells[i + 1][3:3 + n]


def t14_renamed_day():
    print("[T14] 관리 상품 범위 — 같은 상품명으로 한 번이라도 관리 상품에 든 VID 는 쿠팡 상품명이 바뀐 날에도 셈(D-488)")
    with tempfile.TemporaryDirectory() as d:
        # v1 = 블록 VID · s1 = 같은 등록상품(I1) 다른 옵션 — 10-12 = 이름 같음, 10-13·10-14 = 쿠팡 상품명이 잠깐 바뀜(취소 포함)
        # n1 = 같은 등록상품이지만 관리 상품명을 쓴 적 없음(D-380 범위 밖 그대로 · 매출 0 — 매출이 있으면 ⑥ 검산에서 멈춤 = T15)
        # o1 = 위탁자 본인 상품(등록상품 다름)
        SH.record(d, "a1", "2026-10-12", "2026-10-12", {"v1": _m("v1", "상품A", 100, "I1"), "s1": _m("s1", "상품A", 1000, "I1"),
                                                        "n1": _m("n1", "다른이름", 0, "I1")})
        SH.record(d, "a1", "2026-10-13", "2026-10-13", {"s1": _m("s1", "상품A 임시", 2000, "I1"),
                                                        "o1": _m("o1", "상품A 임시", 700, "I9")})
        SH.record(d, "a1", "2026-10-14", "2026-10-14", {"s1": _m("s1", "상품A 임시", -500, "I1")})
        daily, per = SH.load_daily(d), SH.load_periods(d)
        man = {"a1": {"v1"}}
        lst = SS.managed_listings((daily, per), man)
        rel = SS.related_vids(man, SS.inventory_ids((daily, per)), {})
        assert SS.ever_managed((daily, per), man, lst, rel) == {"a1": {"v1", "s1"}}, "s1 = 10-12 에 관리 상품명 · n1·o1 = 안 들어옴"
        assert SS.ever_managed((daily, per), man, lst, None) == {"a1": {"v1", "s1"}}, "related 없음 = 이름 조건만(D-107)"
        wb = _wb()
        WS.refresh_sales_sheet(wb, d, today=date(2026, 10, 15))
        got = _day_amounts(wb)
    assert got == [-500, 2000, 1100], f"10.14 −500(취소) · 10.13 2,000 · 10.12 1,100 = 이름 바뀐 날도 셈(옛 = None 아닌 0·0): {got}"
    ok("s1 이름 바뀐 10.13 2,000·10.14 −500 도 관리 상품 · 같은 등록상품이라도 관리 상품명을 쓴 적 없는 n1·본인 상품 o1 = 제외")


def _counts_fixture():
    """12-01~12-02 일별(판매 0 포함) + 12월 쿠팡 월 합계 이름 — a1 관리 v1·v2·v3·v4·v6·v7 · 관리 밖 x1·x2 · a2 관리 상품 없음."""
    def o(name, won, inv=""):
        return {"상품": name, "판매금액": won, "등록상품ID": inv}
    every = {
        "a1": {"2026-11-30": {"옵션": {"v1": o("캠핑테이블", 99999, "I1")}},             # 기간 밖 = 안 셈
               "2026-12-01": {"옵션": {"v1": o("캠핑테이블", 10000, "I1"), "v2": o("캠핑테이블", 5000, "I2"),   # 색상 옵션(다른 ID·같은 이름)
                                     "v4": o("보호대", 1000, "I4"), "v7": o("보호대", 0, "I7"),
                                     "x1": o("남의상품", 7000, "I9"), "x2": o("안팔림", 0, "I8")}},
               "2026-12-02": {"옵션": {"v1": o("캠핑테이블 새이름", 0, "I1"), "v3": o("캠핑테이블 새이름", 3000, "I3"),   # v1 이 두 이름을 이음
                                     "v6": o("보호대 리뉴얼", 2000, "I6")}}},
        "a2": {"2026-12-01": {"옵션": {"y1": o("딴상품", 4000, "J1"), "y2": o("딴상품", 0)}}}}               # y2 = 등록상품ID 모름
    per = {"a1": {"M:2026-12": {"옵션": {"v4": o("보호대 리뉴얼", 1000, "I4")}}}}          # 월 합계 이름이 v4·v6 을 이음
    mine_vids = {"v1", "v2", "v3", "v4", "v6", "v7"}
    mine = ({"a1": {k: {"옵션": {v: x for v, x in r["옵션"].items() if v in mine_vids}} for k, r in every["a1"].items()}},
            {"a1": {k: {"옵션": {v: x for v, x in r["옵션"].items() if v in mine_vids}} for k, r in per["a1"].items()}})
    return mine, every, per


def t15_product_counts():
    print("[T15] ① 상품 수 새 기준 — A 판매 발생 = 쿠팡 상품 묶음 · B·밖 = 등록상품ID · 밖 매출 = B − A · 다르면 멈춤(D-489)")
    mine, every, per = _counts_fixture()
    ids = SS.inventory_ids((every, per))
    c = SD.product_counts(mine, every, ids, 2, date(2026, 12, 1), date(2026, 12, 2))
    # A 묶음: 캠핑테이블 {v1·v2·v3}(v1 이 '새이름'과 이음) 18,000 · 보호대 {v4·v7·v6}(월 합계 이름 '보호대 리뉴얼'로 이음) 3,000 = 2
    # A ID: I1·I2·I3·I4·I6·I7 = 6 중 매출 5 · B: + I9·I8·J1·VID:y2 = 10 중 매출 7 · 밖 4 중 매출 2 = 7,000 + 4,000
    assert (c.a_sold, c.a_ids, c.a_ids_sold) == (2, 6, 5), c
    assert (c.b_accounts, c.b_ids, c.b_sold) == (2, 10, 7), c
    assert (c.out_ids, c.out_sold, c.out_amount) == (4, 2, 11000), c
    assert SD.sold_groups(mine[0], {}, date(2026, 12, 1), date(2026, 12, 2)) == 3, "월 합계 이름 없으면 보호대 둘로 나뉨"
    every["a1"]["2026-12-02"]["옵션"]["z1"] = {"상품": "다른이름", "판매금액": 500, "등록상품ID": "I1"}   # 관리 I1 에 관리 밖 옵션
    try:
        SD.product_counts(mine, every, SS.inventory_ids((every, per)), 2, date(2026, 12, 1), date(2026, 12, 2))
        raise AssertionError("관리·관리 밖 옵션이 섞인 등록상품ID = 멈춰야 함")
    except SD.ScaleError as exc:
        assert "관리대장 밖 매출 합 11,000 ≠ B − A 11,500" in str(exc) and "a1 I1 관리 10,000 · 전체 10,500" in str(exc), exc
    with tempfile.TemporaryDirectory() as d:                               # 시트 = 그리지 않음(지난 시트 유지)·❌ 로그
        SH.record(d, "a1", "2026-12-01", "2026-12-01", {"v1": _m("v1", "상품A", 1000, "I1")})
        wb, logs = _wb(), []
        WS.refresh_sales_sheet(wb, d, log=logs.append, today=date(2026, 12, 2))
        before = wb.wb[WS.SALES_SHEET]
        SH.record(d, "a1", "2026-12-01", "2026-12-01", {"v1": _m("v1", "상품A", 1000, "I1"), "z1": _m("z1", "다른이름", 500, "I1")})
        msg = WS.refresh_sales_sheet(wb, d, log=logs.append, today=date(2026, 12, 2))
    assert msg.startswith("[통합판매현황] ❌ 상품 수 검산 실패 — 지난 시트 유지") and wb.wb[WS.SALES_SHEET] is before, msg
    assert any("❌" in x for x in logs), logs
    ok("A 판매 발생 2(같은 이름·같은 VID·월 합계 이름으로 묶음) · ID 6/5 · B 10/7 · 밖 4/2·11,000 = B − A · 기간 밖 제외 · 섞인 ID = 멈춤·지난 시트 유지")


def main() -> int:
    t14_renamed_day()
    t15_product_counts()
    print("통합 판매현황 오프라인 검증 2부 통과")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
