"""신규계약자 셀독 정산(T-224) 오프라인 검증 — 체결일 전 주문의 로켓그로스 정산금액.

기대값 = 쿠팡 판매수수료 원본의 칸 뜻에서 뽑음(코드에서 뽑지 않음): 정산대상액 = 매출금액 − 판매자할인쿠폰 − 판매수수료 − 판매수수료 VAT
(이식 시험 입력 `tests/port/newcontract/체결일전_보상` 원본 줄 49,900 − 10,000 − 4,309 − 431 = 35,160) → 정산금액 = 정산대상액 그대로.
소유자 2026-12-28 T-224 ① "추천 수용"(수수료 두 번 빼기 고침). 배송비 줄 = 원본 머리글 '(VAT 별도)' → ×1.1.
게이트 = verify_settlement_statements_offline.py 가 이 시험을 부름(따로 등록 안 함).
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from coupang_analytics import newcontract_count as NC  # noqa: E402

HEAD = ["정산유형", "발생일(결제완료일)", "매출인식일", "주문ID", "옵션ID", "매출금액(A*B-C)", "판매자할인쿠폰(D+E)", "정산대상액",
        "판매수수료", "판매수수료 VAT"]


def _fee_file(folder: Path) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append([None])
    ws.append(HEAD)
    ws.append(["주정산", "2026-05-25", "2026-05-27", "o1", "v1", 49900, 10000, 35160, 4309, 431])   # 체결일 전 결제
    ws.append(["주정산", "2026-05-26", "2026-05-27", "o2", "v1", 49900, 10000, 35160, 4309, 431])   # 체결일 당일 = 안 셈
    wb.save(folder / "acct01_20260629_로켓그로스_주정산_판매수수료_20260525-20260531.xlsx")


def test_rg_net_is_settle_target() -> None:
    """체결일 전 결제 1주문 = (로켓그로스, 매출인식일, 매출금액, 정산대상액) · 수수료를 다시 빼지 않음."""
    with tempfile.TemporaryDirectory() as d:
        settle = Path(d) / "정산"
        (settle / "파일").mkdir(parents=True)
        _fee_file(settle / "파일")
        got = NC.orders(settle, "acct01", lambda _v: True, "2026-05-26", "2026-05-25")
    assert got == [("로켓그로스", "2026-05-27", 49900, 35160)], got


if __name__ == "__main__":
    test_rg_net_is_settle_target()
    print("OK verify_newcontract_offline 1")
