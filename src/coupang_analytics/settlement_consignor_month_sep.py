"""위탁자 정산서 3차 형식 — 10 별도 입금(D-236 · 정산 금액에 넣음): 우대수수료 환급 2줄 + 추가지급 1줄(D-343 고정 3줄).
`settlement_consignor_month_cost.py` 에서 옮김(T-125 A1 · 파일 MI 유지 · 우대수수료 계산 그대로) · 추가지급 = 소유자 11-19 "줄 추가 (추천)".
"""
from __future__ import annotations

from coupang_analytics import settlement_additional_pay as AP
from coupang_analytics import settlement_contract_share as CSH
from coupang_analytics import settlement_managed_alloc as MA
from coupang_analytics.settlement_consignor_month_calc import MonthState
from coupang_analytics.settlement_statement_account import num

# 10 고정 3줄(D-343 · 추가지급 줄 = 소유자 11-19 "줄 추가 (추천)" · T-125 A1)
SEP_NAMES = ("우대수수료 환급 (관리 상품 몫)", "우대수수료 환급 (상품 확인 전 · 계정 전체)", "추가지급 (관리 상품 몫)")


# ── 10 별도 입금 ──
def _fav_split(st: MonthState, rows: list) -> tuple[float, float, float, list]:
    """우대수수료 환급 줄 → (관리 몫, 상품 모르는 주문 금액, 계정 전체, 상품 모르는 주문 날짜별 줄) · 날짜별 표 줄(st.fav_rows = 상품 아는 주문 ·
    상품 모르는 주문 줄은 `separate` 가 이 장 몫만큼 붙임)."""
    st.fav_rows = []
    unk_rows: list = []
    m = unk = tot = 0.0
    for x in rows:
        a = num(x.get("refundAmount"))
        tot += a
        pids = sorted(st.order_pids.get(str(x.get("orderId"))) or [])
        dt = x.get("realTransferDateStr") or x.get("expectedTransferDateStr")
        if pids:
            sh = sum(st.is_m(p) for p in pids) / len(pids)
            m += a * sh
            st.fav_rows.append((dt, x.get("transferStatus"), a * sh))
        else:
            unk += a
            unk_rows.append((dt, x.get("transferStatus"), a))
    return m, unk, tot, unk_rows


def _additional(st: MonthState) -> float:
    """10 추가지급(D-236 · D-308 ① finalRewardAmount · 보류 해제와 따로) — 이 달 지급일 PAID 줄 · 관리 몫 = 옛 엑셀과 같은 옵션 → 관리 VID
    (`MA.vid_share`) · 날짜별 표 줄(st.add_rows: 지급 끝 = 지급일 · 그 밖 = 지급일 미정 D-294 ②)."""
    st.add_rows = []
    rows = [x for x in st.d["add"]["줄"] if x["지급구분"] == AP.PAID]
    nodate = [x for x in rows if not x.get("지급일")]
    if nodate:
        st.j.append(f"확인 필요: 추가지급 지급일 없는 {len(nodate)}줄 {sum(num(x['지급금액']) for x in nodate):,.0f}원 — 정산서 달을 못 정해 넣지 않음")
    tot = m = 0.0
    for x in rows:
        day = str(x.get("지급일") or "")[:10]
        if day[:7] != st.m:
            continue
        am = MA.vid_share([(x["옵션ID"], num(x["지급금액"]))], lambda v: bool(st.is_mv.get(v)))[0]
        tot, m = tot + num(x["지급금액"]), m + am
        st.add_rows.append((day if day <= st.basis else None, am))
    st.addpay = {"계정 전체": tot, "관리 몫(옵션 → 관리 VID)": m, "줄": len(st.add_rows)}
    if st.add_rows:
        st.j.append(f"10 추가지급 = 이 달 지급 {len(st.add_rows)}줄 계정 전체 {tot:,.0f}원 중 관리 옵션 {m:,.0f}원(쿠팡 추가지급 메뉴 finalRewardAmount · "
                    "옵션 → 관리 VID · D-236 · D-308 ①)")
    return m


def _unk_part(st: MonthState, unk: float) -> int:
    """계약 장(계약 2건 이상 계정) — 상품 모르는 주문 우대수수료 환급(계정 전체 금액) 중 이 장 몫 = 그 달 윙 상품 정산금 비율(D-475 · 끝전 = 가장 큰 장) ·
    그 달 비율로 못 나눔 = 0 + 확인 필요(st.sep_hold · 폴백 없음)."""
    total = round(unk)
    if not total:
        return 0
    share, key = st.d.get("share") or (None, "")
    part = share.split(total, st.m) if share is not None else None
    if part is None:
        why = share.why_not(st.m) if share is not None else "나누기 자료 없음"
        st.sep_hold = [f"확인 필요 — 우대수수료 환급 중 상품 모르는 주문 {total:,}원 = 계약이 여럿인 계정 · {why} → 어느 계약 정산서에도 안 넣음"
                       "(D-241 ② · D-475)"]
        return 0
    put = part.get(key, 0)
    st.j.append(f"우대수수료 환급 중 상품 모르는 주문 {total:,}원(계정 전체) = 계약이 여럿인 계정 → {CSH.RULE} · 이 장 몫 {put:,}원")
    return put


def _sep_notes(st: MonthState) -> None:
    ex = [x for x in st.d["extras"] if str(x.get("일자"))[:7] == st.m]
    if ex:
        st.j.append(f"확인 필요: 이 달 쿠팡 별도 보상 {ex} — 이번 계산에 안 넣음")


def separate(st: MonthState) -> None:
    """10 별도 입금 = 우대수수료 환급(D-236 · 정산 금액에 넣음) — 주문 → 상품 관리 몫 · 상품 모르는 주문 = 계정 전체 금액(D-241 ②)."""
    fav = (st.d["v"].get("favorable") or {}).get(st.mk) or {}
    rows = fav.get("rows") or []
    hold = st.d.get("pids") is not None             # 계약 장(계약 2건 이상 계정 · D-473) = 상품 모르는 주문 금액을 계약마다 다 넣으면 중복 → 이 장 몫(D-475)
    m, unk, tot, unk_rows = _fav_split(st, rows)
    if (fav.get("totalCount") or 0) != len(rows):
        st.j.append(f"확인 필요: 우대수수료 환급 {st.mk} 목록 {len(rows)}줄 ≠ 쿠팡 전체 건수 {fav.get('totalCount')}")
    st.fav = {"계정 전체": tot, "관리 몫(주문 → 상품)": m, "상품 모르는 주문(계정 전체 금액 그대로)": unk, "건수": len(rows)}
    st.sep_hold = []
    put = _unk_part(st, unk) if hold else unk
    if not hold:
        st.fav_rows += unk_rows
    elif put:
        st.fav_rows += [(dt, ts, a * put / unk) for dt, ts, a in unk_rows]
        st.fav["상품 모르는 주문 중 이 계약 장 몫(D-475)"] = put
    st.sep = [(SEP_NAMES[0], m), (SEP_NAMES[1], put), (SEP_NAMES[2], _additional(st))]     # 늘 3줄 · 값 없으면 0(D-343)
    if round(unk) and not hold:
        st.j.append(f"우대수수료 환급 중 주문이 아직 정산 파일에 없는 {unk:,.0f}원 = 상품을 몰라 계정 전체 금액 그대로 10 에 넣음"
                    "(D-241 ② · 쿠팡 자료로 상품이 확인되면 그때 상품별로 나눔)")
    _sep_notes(st)
