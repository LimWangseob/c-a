"""위탁자 정산서 3차 형식 — 쿠팡이 청구했지만 아직 안 뺀 비용(광고·밀크런·물류비)의 갈래(T-201 · D-309 ① · D-443) · st = MonthState.

안 빠진 몫 = '예정'(쿠팡이 앞으로 뺄 수 있음 → 날짜별 표 '지급일 미정' · 검산 통과) · '미납'(그 달 최종액 회차가 끝났고 뒤 달 지급 줄이
모두 지급가능 0(최종지급액 − 재고 보상) = 뺄 돈이 없었음 → 공제하지 않고 참고 줄 · 기준일 현재 판정 D-314 ③) · '확인 필요'(뒤 줄에 지급한 돈이 있는데 안 뺌 → 검산 실패 그대로).
"""
from __future__ import annotations

from coupang_analytics.settlement_consignor_month_milk import milk_months
from coupang_analytics.settlement_statement_account import num

TOL = 2                     # 청구 ↔ 공제 끝전 ±2원 = 다 빠진 것(D-281)
RG = "로켓그로스"


def pct(v) -> float:
    """지급비율 칸(70 · 70.0 · '30' · '30%') → 숫자 · 빈 칸 = 0 · 그 밖의 글 = 오류(조용히 넘기지 않음)."""
    return 0.0 if v in (None, "") else float(str(v).rstrip("%"))


def final_done(st, ch: str) -> bool:
    """그 달 최종액 회차(30%·100% 줄)가 지급 끝남 — 그 달 판매 기간 70% 줄의 기간 끝 중 가장 늦은 날까지 30%·100% 지급 완료 줄이 덮음
    (아직이면 쿠팡이 그 회차에서 뺄 수 있음 · D-314 ① 부족분 = 같은 달 30% 줄) · 그 달 줄이 없음 = 기다릴 회차 없음."""
    ends70, ends_fin = [], []
    for _key, row, r in st.lines():
        if r["채널"] != ch or str(row[3])[:7] != st.m or "추가지급" in row[6]:
            continue
        if pct(row[5]) in (30, 100):
            if row[6].split(" ·")[0] == "지급 완료":
                ends_fin.append(str(row[4]))
        else:
            ends70.append(str(row[4]))
    return max(ends_fin, default="") >= max(ends70, default="")


def later_paid(st, ch: str) -> list:
    """뒤 달 판매 기간 지급 완료 줄(추가지급 제외) [(key, 지급가능)] — 지급가능 = 최종지급액 − 재고 보상(totalCfsInventoryCompensationAmount ·
    로켓그로스 최종지급액 = 정산대상 − 공제 + 재고 보상 · output50 2,187줄 전부 원 단위 · 보상 지급분은 쿠팡이 비용을 빼지 않음 kc11345·wellbing1107 11-03·11-27 100% 줄)."""
    return [(key, num(r.get("최종지급액")) - num(r.get("totalCfsInventoryCompensationAmount"))) for key, row, r in st.lines()
            if r["채널"] == ch and str(row[3])[:7] > st.m and row[6].split(" ·")[0] == "지급 완료" and "추가지급" not in row[6]]


def no_money(st, ch: str) -> bool:
    """뒤 달 지급 완료 줄이 모두 지급가능 ≤ 0(쿠팡이 뺄 돈이 없었음 · D-309 ① '뒤 줄 지급가능 ≤ 0') — 줄이 하나라도 판매 정산금을 지급했으면 False."""
    return all(fin <= 0 for _key, fin in later_paid(st, ch))


def cost_state(st, rest: float) -> str:
    """로켓그로스 비용(밀크런·물류비) 안 빠진 몫 갈래 — 광고(`settlement_consignor_month_wingad._state`)와 같은 기준 · 뒤 달 지급 완료 줄이 아직 없으면 예정."""
    if rest <= TOL:
        return "다 빠짐"
    if not final_done(st, RG) or not later_paid(st, RG):
        return "예정"
    return "미납" if no_money(st, RG) else "확인 필요"


def scale(st, col: int, cat: str, k: float) -> None:
    """미납 몫만큼 그 분류 공제(상품 열 col · 9 공통 분류 cat)를 같은 비율 k 로 줄임(공제 = 쿠팡이 뺀 값 그대로 · D-309 ① · D-443)."""
    for c in st.cols.values():
        c[col] *= k
    st.common[:] = [(n, a * k, c) if c == cat else (n, a, c) for n, a, c in st.common]


def cfs_rest(st, chk: dict, tot_all: float) -> None:
    """물류비 리포트 중 쿠팡이 아직 안 뺀 몫(D-443) — 예정 = 지급일 미정(검산 통과) · 미납 = 6 창고·배송비에서 빼고 참고 줄 · 확인 필요 = 검산 실패 그대로."""
    rest = chk["차이"]
    state = cost_state(st, rest) if tot_all > 0 else "확인 필요"
    if state not in ("예정", "미납"):
        return
    chk["차이"] = 0
    if state == "예정":
        chk["지급일 미정"] = rest
        st.cfs["wait"] = rest                                    # 날짜별 표 분모(아직 안 뺀 몫 = 지급일 미정)
        st.j.append(f"6 창고·배송비 — {st.m} 물류비 리포트 {tot_all:,.0f} 중 {rest:,.0f}원은 쿠팡이 아직 안 뺌(그 달 최종액 회차 전이거나 뒤 달 지급 줄 없음) "
                    "→ 날짜별 표 '지급일 미정'(예정 · D-443)")
        return
    chk["미납"] = rest
    st.unpaid["cfs"] = rest
    scale(st, 6, "cfs", 1 - rest / tot_all)
    st.j.append(f"6 창고·배송비 — {st.m} 물류비 리포트 {tot_all:,.0f} 중 {rest:,.0f}원은 쿠팡이 지급 줄에서 못 뺌(그 달 최종액 회차 뒤 · 뒤 달 지급 줄 지급가능이 "
                "모두 0 = 뺄 돈이 없었음) = 물류비 미납 → 6 창고·배송비에 넣지 않음(공제 = 쿠팡이 뺀 값 그대로 · 참고 줄 · D-443 · 기준일 현재 D-314 ③)")


def _milk_lines(st) -> list:
    """밀크런 대조용 지급 줄 [(key, 공제)] — 정산 줄 + 정산일 2026 이후인 2025 판매 기간 줄(정산 밖 D-328 이지만 2026 밀크런을 뺀 줄 · 대조만 · T-201 ③
    wellbing1107 2026-02-06 줄(판매 2025-12-29~31)이 1월 밀크런 196,900 을 뺌)."""
    own = [(key, num(r.get("totalMilkRunDeductionAmount"))) for key, _row, r in st.lines()]
    keys = {key for key, _a in own}
    return own + [(key, num(r.get("totalMilkRunDeductionAmount"))) for key, r in st.d.get("lines_2025") or () if key not in keys]


def _upto(ls: list, amt: float) -> list:
    """지급 순서 줄 [(key, 공제)] 에서 amt 만큼 앞부터 — 위치(날짜별 표)용."""
    out = []
    for key, a in ls:
        part = min(a, amt)
        if part > 0:
            out.append((key, part))
            amt -= part
    return out


def milk_settle(st, total: float, by_date: dict, path: str) -> None:
    """밀크런 공제 위치: 쿠팡 달 표시는 '공제한 지급 줄의 판매 기간 달'이라 밀크런 달과 다름 → 이 달 파일 합과 원 단위로 같은 지급 줄(한 지급일 ·
    나눠 뺀 여러 지급일) · 못 찾음 = 아직 안 뺀 몫 갈래(예정 = 지급일 미정 · 미납 = 공제 안 함 + 참고 줄 · 확인 필요 = 검산 실패 · D-443)."""
    found = milk_months(st.d["milk_files"], _milk_lines(st))
    got = found.get(st.m, [])
    ded = total if got else 0.0
    st.loc["milk"] += got
    chk = {"검사": "밀크런 파일(이 달 픽업) 합 = 쿠팡이 뺀 밀크런 합(원 단위로 같은 한 지급일 또는 나눠 뺀 여러 지급일) + 지급일 미정(아직 안 뺀 몫) + 미납(D-443)",
           "값": [total, ded], "차이": total - ded, "공제 지급일": " · ".join(sorted({str(key[0]) for key, _a in got})) or "못 찾음", "파일": path}
    st.chk.append(chk)
    st.milk = {"file_total": total, "deducted": ded, "pending": 0.0}
    if not round(total) or got:
        return
    mine = {key for xs in found.values() for key, _a in xs}
    rest = [(key, a) for xs in by_date.values() for key, a in xs if key not in mine]
    state = cost_state(st, total)
    if state == "확인 필요":
        closed = _fifo_closed(st, found, total, rest)
        if closed:
            _milk_fifo(st, chk, total, *closed)
            return
        st.j.append(f"확인 필요: 이 달 밀크런 {total:,.0f}원을 뺀 쿠팡 지급일을 원 단위로 못 찾음 — 날짜별 표에서 '아직 안 뺀 금액'으로 둠 · 달 끝 뒤 지급 줄 중 "
                    f"다른 달 밀크런으로 안 맞은 공제 {len(rest)}줄 {sum(a for _key, a in rest):,.0f}원(앞 해 몫이 섞였거나 아직 다 안 뺀 것일 수 있음)")
        return
    took = min(total, max(0.0, sum(a for _key, a in rest)))      # 다른 달에 안 맞은 달 끝 뒤 공제 = 이 달 몫으로 뺀 것(오래된 청구부터 D-316)
    chk["차이"] = 0
    if state == "예정":
        chk["지급일 미정"] = total
        st.j.append(f"7 밀크런 — {st.m} 밀크런 {total:,.0f}원은 쿠팡이 아직 다 안 뺌(그 달 최종액 회차 전이거나 뒤 달 지급 줄 없음) → 날짜별 표 '지급일 미정'(예정 · D-443)")
        return
    _milk_unpaid(st, chk, total, rest, took)


def _skip(ls: list, amt: float) -> list:
    """줄 [(key, 공제)] 앞에서 amt 만큼 떼고 남은 줄."""
    out = []
    for key, a in ls:
        cut = min(a, amt)
        amt -= cut
        if a - cut > 0:
            out.append((key, a - cut))
    return out


def _fifo_closed(st, found: dict, total: float, rest: list) -> tuple | None:
    """FIFO 닫힘(D-474) — 원 단위로 못 찾은 달이라도 뒤 달 밀크런이 원 단위로 맞으면 그 지급일 전 청구는 다 갚은 것(쿠팡은 오래된 청구부터 갚음
    D-316 ⑤ · 범위 전 몫과 한 줄에 섞여 원 단위로 안 맞음). 그 지급일 전 '다른 달에 안 맞은 달 끝 뒤 공제' ≥ 이 달 + 사이 달(못 찾은 달) 파일 합일 때만
    → (위치 [(key, 몫)] = 늦은 줄부터 사이 달 몫을 뗀 뒤 이 달 몫, 닫은 달) · 안 맞음 = None(지금처럼 확인 필요)."""
    later = sorted(m for m in found if m > st.m)
    if not later:
        return None
    close = min(str(key[0]) for key, _a in found[later[0]])
    files = st.d["milk_files"]
    between = sum(files[m] for m in files if st.m < m < later[0] and m not in found)
    pool = sorted((x for x in rest if str(x[0][0]) < close), key=lambda x: [str(k) for k in x[0]], reverse=True)
    if sum(a for _key, a in pool) + TOL < total + between:
        return None
    return _upto(_skip(pool, between), total), later[0]


def _milk_fifo(st, chk: dict, total: float, locs: list, closed: str) -> None:
    """FIFO 닫힘(D-474) — 공제 = 파일 합 그대로(상품 열 안 바꿈 · 정산금액 같음) · 위치 = locs · 검산 통과."""
    st.loc["milk"] += locs
    st.milk.update(deducted=total)
    chk["값"][1] = total
    chk["차이"] = 0
    chk["공제 지급일"] = " · ".join(sorted({str(key[0]) for key, _a in locs}))
    chk["FIFO 닫힘"] = closed
    st.j.append(f"7 밀크런 — {st.m} 밀크런 {total:,.0f}원 = 원 단위로 맞는 지급일은 없지만 뒤 달({closed}) 밀크런이 원 단위로 빠져 그 전 청구는 다 갚음"
                f"(오래된 청구부터 D-316 ⑤ · 앞 청구와 한 줄에 섞임) → 다 빠짐 · 위치 = {chk['공제 지급일']} 줄(D-474)")


def _milk_unpaid(st, chk: dict, total: float, rest: list, took: float) -> None:
    """밀크런 미납(D-443) — 공제 = 쿠팡이 뺀 값(took) 그대로 · 위치 = 다른 달에 안 맞은 달 끝 뒤 공제 앞부터 · 참고 줄."""
    unpaid = total - took
    locs = _upto(sorted(rest, key=lambda x: [str(k) for k in x[0]]), took)
    st.loc["milk"] += locs
    st.milk.update(deducted=took)
    chk["값"][1] = took
    chk["공제 지급일"] = " · ".join(sorted({str(key[0]) for key, _a in locs})) or "없음"
    if unpaid <= TOL:
        st.j.append(f"7 밀크런 — {st.m} 밀크런 {total:,.0f}원 = 원 단위로 맞는 지급일은 없지만 다른 달에 안 맞은 달 끝 뒤 공제로 다 빠짐(오래된 청구부터 D-316 · "
                    "그 달 최종액 회차 뒤 · 뒤 달 지급 줄 지급가능 0 · D-443)")
        return
    chk["미납"] = unpaid
    st.unpaid["milk"] = unpaid
    scale(st, 7, "milk", took / total)
    st.j.append(f"7 밀크런 — {st.m} 밀크런 {total:,.0f}원 중 {unpaid:,.0f}원은 쿠팡이 지급 줄에서 못 뺌(그 달 최종액 회차 뒤 · 뒤 달 지급 줄 지급가능이 모두 0 "
                f"= 뺄 돈이 없었음 · 뺀 {took:,.0f}원) = 밀크런 미납 → 7 밀크런에 넣지 않음(공제 = 쿠팡이 뺀 값 그대로 · 참고 줄 · D-443 · 기준일 현재 D-314 ③)")
