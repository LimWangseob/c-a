"""계약 2건 이상 계정 — 상품을 모르는 계정 전체 금액을 계약 장·미배정 내부용 장에 나눔(D-475 · 소유자 2026-12-24 07:31 "화재 보상금과
우대수수료 환급은 추천대로 해줘").

- 대상 2종 = 쿠팡 별도 보상(상품 구분 없는 입금 · 입력 `쿠팡_별도보상.json` · 달 = 입금일 달) · 월 형식 10 '우대수수료 환급(상품 확인 전 ·
  계정 전체)'(D-241 ② · 달 = 그 월 정산서 달).
- 규칙 = 기존 '상품 모르는 금액' 규칙(상품 모르는 윙 배송비 D-391 ④ · D-269)을 그대로 — 그 달 그 계정 상품별 윙 정산금액
  (`settlement_managed_alloc.wing_month_settle` · 계약 전 결제 = PRE 상품이라 어느 묶음에도 안 듦)을 묶음(계약 문서ID · 미배정)마다 더한 비율.
- 원 단위 — 묶음마다 반올림 · 끝전 = 비율이 가장 큰 장 하나에(합 = 원금 그대로).
- 못 나눔(None) = 그 달 묶음 윙 정산금 합 0 이하 또는 음수 묶음 → 어느 장에도 안 넣고 '확인 필요'(폴백 비율 없음).
- 계약 1건·계약 없는 계정 = 이 모듈 안 씀(계정 1장 = 그 계정 것 전부).
"""
from __future__ import annotations

from collections.abc import Callable

from coupang_analytics import settlement_managed_alloc as MA

RULE = "그 달 윙 상품 정산금 비율로 계약 장·미배정 내부용 장에 나눔(상품 모르는 금액 규칙 D-391 ④ · D-475)"


class Share:
    """계정 하나 — groups = {묶음 키(계약 문서ID · 미배정): 등록상품ID 집합} · rows = 계정 계산의 상품별 월별 줄(dict · 계약 전 결제 = PRE)을
    돌려주는 함수(나눌 금액이 있을 때만 한 번 읽음)."""

    def __init__(self, rows: Callable[[], list], opt2pid: dict, groups: dict):
        self._rows, self.opt2pid, self.groups = rows, opt2pid, groups
        self._p: list | None = None
        self._w: dict = {}

    @property
    def prows(self) -> list:
        if self._p is None:
            self._p = self._rows()
        return self._p

    def weights(self, month: str) -> dict | None:
        """그 달 묶음별 윙 상품 정산금 · 못 나눔 = None."""
        if month not in self._w:
            w = MA.wing_month_settle(self.prows, month, self.opt2pid)
            g = {k: float(sum(w.get(p, 0.0) for p in pids)) for k, pids in self.groups.items()}
            self._w[month] = g if g and sum(g.values()) > 0 and min(g.values()) >= 0 else None
        return self._w[month]

    def split(self, total: int, month: str) -> dict | None:
        """원금(원) → {묶음 키: 원} · 합 = total · 못 나눔 = None."""
        g = self.weights(month)
        if g is None:
            return None
        tot = sum(g.values())
        out = {k: round(total * x / tot) for k, x in g.items()}
        big = max(g, key=lambda k: (g[k], str(k)))
        out[big] += total - sum(out.values())
        return out

    def why_not(self, month: str) -> str:
        g = self.weights(month)
        if g is not None:
            return ""
        w = MA.wing_month_settle(self.prows, month, self.opt2pid)
        g = {k: sum(w.get(p, 0.0) for p in pids) for k, pids in self.groups.items()}
        return f"{month} 묶음별 윙 상품 정산금 {', '.join(f'{str(k)[:8]} {round(v):,}' for k, v in g.items())} — 합 0 이하·음수 묶음이라 비율로 못 나눔"

    def extras(self, rows: list, key: str) -> list:
        """쿠팡 별도 보상 줄 → 이 장 몫 줄(0원·못 나눈 줄 = 빼고 · 못 나눈 줄은 계약 장 단계가 확인 필요로 올림)."""
        out = []
        for x in rows:
            part = self.split(int(x.get("금액") or 0), str(x.get("일자"))[:7])
            amt = (part or {}).get(key, 0)
            if amt:
                out.append({**x, "금액": amt, "근거": f"{x.get('일자')} 대표계좌 입금 {int(x.get('금액') or 0):,}원(상품 구분 없음) 중 이 장 몫 — "
                                                   f"{str(x.get('일자'))[:7]} {RULE}"})
        return out
