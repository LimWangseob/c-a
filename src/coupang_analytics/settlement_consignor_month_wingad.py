"""위탁자 정산서 3차 형식 — 5 광고비 중 쿠팡이 지급 줄에서 이미 뺀 금액의 달·위치와 아직 안 뺀 몫(T-186). `settlement_consignor_month_calc.ads` 가 부름 · st = MonthState.

윙 지급 줄 차감 사유 '…광고비' 에는 달 표시가 없고, 로켓그로스 달 표시(adSalesOffsetYearMonthBreakdown)는 광고 달이 아니라 그 줄의 판매 달(원문 862/862) →
둘 다 광고센터 청구금액(광고정산 json summary)과 맞춤: 줄의 판매 달 = 광고 달(그 달 청구까지) + 남고 모자란 금액만 누적으로 옮김(D-285 ② · D-289 ② · D-301 · D-308 ②).
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from coupang_analytics.settlement_statement_account import num

TOL = 2                     # 청구 ↔ 공제 끝전 ±2원 = 다 빠진 것(D-281)


def _take(ls: list, amt: float) -> list:
    """줄 [[지급 줄 key, 금액]] 에서 amt 만큼 앞부터 떼어 냄 — 같은 부호 줄에서만."""
    out = []
    for x in ls:
        part = min(x[1], amt) if amt > 0 else max(x[1], amt)
        if part * amt > 0:
            out.append((x[0], part))
            x[1] -= part
            amt -= part
    return out


def _border(own: dict, m: str, bills: dict) -> list:
    """달 경계 주 — 이 달 줄(판매 기간 끝 = 달 끝)과 같은 지급일인 바로 다음 날 시작 줄(다음 달 · 청구 자료 있을 때만)."""
    ends = {(str(k[0]), str(date.fromisoformat(str(k[2])[:10]) + timedelta(days=1))) for k, _a in own[m]}
    return [x for n, ls in own.items() if n > m and n in bills for x in ls if (str(x[0][0]), str(x[0][1])[:10]) in ends]


def _settle(owed: list, ls: list, extra: float, got: dict) -> float:
    """그 달 청구를 넘는 금액 → 앞 달 모자란 몫(같은 금액인 달 먼저 → 오래된 달) · 남은 넘침을 돌려줌."""
    for x in sorted(owed, key=lambda o: o[1] != extra):
        part = min(max(extra, 0), x[1])
        got[x[0]] += _take(ls, part)
        x[1] -= part
        extra -= part
    return extra


def _move(over: list, border: list, short: float) -> list:
    """rg: 모자란 몫 ← 앞 달에서 더 빠진 줄 ← 같은 지급일 다음 달 첫 줄."""
    moved = _take(over, short)
    return moved + _take(border, short - sum(a for _key, a in moved))


def ad_months(bills: dict, lines: list, rg: bool = False) -> tuple[dict, list]:
    """지급 줄 광고 공제 → ({광고 달: [(지급 줄 key, 금액)]}, 못 가른 것 [(key, 판매 달, 금액)]) · T-186.
    bills = {달: 광고 청구금액} · lines = [(판매 달, key, 공제액)] · 광고 달 = 줄의 판매 달(달 단위 D-285 ②) · 그 달 청구를 넘는 금액 = 앞 달 모자란 몫
    (지급 순서 누적 D-289 ②). 앞 달 몫도 아닌 금액·청구 자료 없는 달 줄 = 윙: 못 가름 · 로켓그로스(rg): 쿠팡 달 표시대로 그 달.
    rg = 달 경계 이동(D-301 · D-308 ②): 모자란 달 ← 앞 달에서 더 빠진 몫(마지막 주 줄부터) ← 같은 지급일 다음 달 첫 줄."""
    own, home = defaultdict(list), {}
    for m, key, a in lines:
        own[m].append([key, a])
        home[key] = m
    got: dict = defaultdict(list)
    owed: list = []                                       # [달, 아직 안 빠진 청구] 오래된 달부터
    over: list = []                                       # rg: 앞 달들에서 청구보다 더 빠진 줄
    unknown: list = []
    for m in sorted({*bills, *own}):
        ls = sorted(own[m], key=lambda x: str(x[0][0]))
        if m not in bills:
            unknown += [(key, m, a) for key, a in ls]
            continue
        due = sum(x[1] for x in owed)
        hit = next((x for x in ls if due > TOL and abs(x[1] - due) < 1), None)
        if hit:                                           # 줄 금액 = 앞 달 남은 청구 합(원 단위) = 앞 달 몫 먼저(T-201 ③ · 밀크런 _runs 와 같은 원 단위 맞춤)
            _settle(owed, [hit], hit[1], got)
            owed = [x for x in owed if x[1] > 0]
        bill, total = bills[m], sum(a for _key, a in ls)
        mine = min(max(total, min(bill, 0)), max(bill, 0))  # 이 달 몫 = 청구액까지(청구 부호 안에서)
        extra, short = _settle(owed, ls, total - mine, got), bill - mine
        back = sorted(ls, key=lambda x: str(x[0][1]), reverse=True) if rg else ls
        rest = _take(back, extra)
        got[m] += [(key, a) for key, a in ls if a]
        if rg:
            moved = _move(over, _border(own, m, bills), short)
            got[m] += moved
            short -= sum(a for _k, a in moved)
            over += [list(x) for x in rest]
        else:
            unknown += [(key, m, a) for key, a in rest]
        owed = [x for x in [*owed, [m, short]] if x[1] > 0]
    if not rg:
        return got, unknown
    for key, a in [*over, *((key, a) for key, _m, a in unknown)]:
        got[home[key]] += [(key, a)] if a else []
    return got, []


def _note(st, ch: str, mine: list, unknown: list) -> None:
    late = [(key, a) for key, a in mine if str(key[1])[:7] != st.m]
    if late:
        what = "그 달 지급 줄에서 모자란" if ch == "윙" else "그 달 지급 줄 밖에서 빠진"
        st.j.append(f"5 광고비 — {st.m} {ch} 광고 청구 중 {what} {sum(a for _key, a in late):,.0f}원은 다른 달 지급 줄에서 빠진 이월로 봄("
                    + " · ".join(f"{key[0]} {a:,.0f}" for key, a in late) + " · 쿠팡 광고 달 표시 없음 · 지급 순서 누적 D-289 ②)")
    for key, m, a in unknown:
        if m == st.m:
            st.j.append(f"확인 필요: {ch} 지급 줄 {key} 광고 차감 {a:,.0f} — 달 표시 없음 · 광고 청구 자료로 어느 달 광고인지 못 가름(위치에 안 넣음 · 금액은 광고 청구 자료 기준)")


def _pct(v) -> float:
    """지급비율 칸(70 · 70.0 · '30' · '30%') → 숫자 · 빈 칸 = 0 · 그 밖의 글 = 오류(조용히 넘기지 않음)."""
    return 0.0 if v in (None, "") else float(str(v).rstrip("%"))


def _final_done(st, ch: str) -> bool:
    """그 달 최종액 회차(30%·100% 줄)가 지급 끝남 — 그 달 판매 기간 70% 줄의 기간 끝 중 가장 늦은 날까지 30%·100% 지급 완료 줄이 덮음
    (아직이면 쿠팡이 그 회차에서 뺄 수 있음 · D-314 ① 부족분 = 같은 달 30% 줄)."""
    ends70, ends_fin = [], []
    for _key, row, r in st.lines():
        if r["채널"] != ch or str(row[3])[:7] != st.m or "추가지급" in row[6]:
            continue
        if _pct(row[5]) in (30, 100):
            if row[6].split(" ·")[0] == "지급 완료":
                ends_fin.append(str(row[4]))
        else:
            ends70.append(str(row[4]))
    return max(ends_fin, default="") >= max(ends70, default="")      # 그 달 줄이 없음 = 기다릴 회차 없음


def _later_paid(st, ch: str) -> list:
    """뒤 달 판매 기간 지급 완료 줄(추가지급 제외) [(key, 최종지급액)]."""
    return [(key, num(r.get("최종지급액"))) for key, row, r in st.lines() if r["채널"] == ch and str(row[3])[:7] > st.m
            and row[6].split(" ·")[0] == "지급 완료" and "추가지급" not in row[6]]


def _waiting(st, ch: str, lines: list) -> bool:
    """안 빠진 청구를 쿠팡이 앞으로 뺄 수 있음 — 그 달 최종액(30%) 회차가 아직이거나, 뒤 달 판매 줄 중 지급 끝난 줄도 청구를 아는 뒤 달의
    광고 공제 줄(지급 끝난 줄만 · 정산 예정 줄의 예상 공제는 아직 안 뺀 것 · T-201 ③)도 없음."""
    if not _final_done(st, ch):
        return True
    done = {key for key, row, _r in st.lines() if row[6].split(" ·")[0] == "지급 완료"}
    return not _later_paid(st, ch) and not any(m > st.m and a and m in st.d["ad_bills"][ch] and key in done for m, key, a in lines)


def _state(st, ch: str, lines: list, rest: float) -> str:
    """안 빠진 몫 → '다 빠짐' · '예정'(쿠팡이 앞으로 뺄 수 있음) · '미납'(D-309 ① 최종액 회차 뒤 · 뒤 달 지급 완료 줄이 모두 최종지급액 ≤ 0 =
    뺄 돈이 없었음) · '확인 필요'(뒤 줄에 지급할 돈이 있었는데 안 뺌)."""
    if rest <= TOL:
        return "다 빠짐"
    if _waiting(st, ch, lines):
        return "예정"
    return "미납" if all(fin <= 0 for _key, fin in _later_paid(st, ch)) else "확인 필요"


def _rest_note(st, ch: str, bill: float, done: float, state: str) -> None:
    rest = bill - done
    if state == "확인 필요":
        st.j.append(f"확인 필요: {st.m} {ch} 광고 청구 {bill:,.0f} 중 {rest:,.0f}원을 뺀 지급 줄을 못 찾음 — 뒤 달 지급 줄에 지급한 돈이 있는데 "
                    "광고 공제가 없거나 이 달 몫인지 쿠팡 표시가 없음 · 날짜별 표 '지급일 미정'으로 둠")
    elif state == "미납":
        st.j.append(f"5 광고비 — {st.m} {ch} 광고 청구 {bill:,.0f} 중 {rest:,.0f}원은 쿠팡이 지급 줄에서 못 뺌(그 달 최종액 회차 뒤 · 뒤 달 지급 줄 "
                    "최종지급액이 모두 0 = 뺄 돈이 없었음) = 광고비 미납 → 5 광고비에 넣지 않음(공제 = 쿠팡 줄 값 그대로 · 참고 줄 · D-309 ① · 기준일 현재 D-314 ③)")
    elif state == "예정":
        st.j.append(f"5 광고비 — {st.m} {ch} 광고 청구 {bill:,.0f} 중 {rest:,.0f}원은 쿠팡이 아직 안 뺌 → 날짜별 표 '지급일 미정'(예정)")


def ad_deducted(st, rg_lines: list, as_is: bool = False) -> tuple[float, float, float, float]:
    """쿠팡이 지급 줄에서 뺀 이 달 광고비 → 위치(loc) · (뺀 합, 날짜별 표 나누는 분모 = 다 빠졌거나 청구를 모르면 뺀 합 · 안 빠진 몫이 있으면 청구액,
    지급일 미정 = 안 빠진 몫 중 쿠팡이 앞으로 뺄 수 있는 것, 미납 = 그 달 최종액 회차 뒤 뒤 달 지급 줄에 돈이 없어 못 뺀 몫(D-309 ①) ·
    뒤 줄에 돈이 있었는데 안 뺌 = 둘 다 0(확인 필요)).
    rg_lines = 로켓그로스 줄 [(달 표시, key, 금액)] — 공제 0 인 줄도(달 경계 주 찾기) · as_is = 그 달 광고센터 파일이 아예 없음 → 윙 줄도 판매 달
    그대로(쿠팡 지급 내역 공제 그대로 · D-440)."""
    wing = [(str(row[3])[:7], key, num(x.get("금액"))) for key, row, r in st.lines() if r["채널"] == "윙"
            for x in r.get("차감 사유") or [] if "광고" in (x.get("사유") or "") and num(x.get("금액"))]
    res = []                                             # [(판매 방식, 줄, 청구, 이 달 몫 [(key, 금액)], 못 가른 것)]
    for ch, lines in (("윙", wing), ("로켓그로스", rg_lines)):
        bills = st.d["ad_bills"][ch]
        got, unknown = ad_months(bills, lines, rg=ch != "윙")
        if as_is and st.m not in bills:                  # 광고센터 파일 없는 달 = 쿠팡 지급 내역 공제 그대로(줄의 판매 달 · D-440)
            got[st.m] += [(key, a) for key, m, a in unknown if m == st.m]
            unknown = [x for x in unknown if x[1] != st.m]
        res.append((ch, lines, bills, got[st.m], unknown))
    _trim_late(st, res)
    deducted, billed, wait, unpaid = 0.0, 0.0, 0.0, 0.0
    known = [0.0, 0.0]                                   # 청구를 아는 판매 방식의 [청구 합, 뺀 합]
    for ch, lines, bills, mine, unknown in res:
        done = sum(a for _key, a in mine)
        st.loc["ad"] += mine
        deducted += done
        billed += bills.get(st.m, float("nan"))          # 청구 모름 = nan → 분모는 뺀 합
        _note(st, ch, mine, unknown)
        if st.m in bills:
            state = _state(st, ch, lines, bills[st.m] - done)
            _rest_note(st, ch, bills[st.m], done, state)
            wait += bills[st.m] - done if state == "예정" else 0.0
            unpaid += bills[st.m] - done if state == "미납" else 0.0
            known = [known[0] + bills[st.m], known[1] + done]
    wait = _wait_cap(st, wait, known)
    unpaid = min(unpaid, max(0.0, known[0] - known[1] - wait))     # 두 방식 합 기준(D-437 과 같음)
    return deducted, billed if abs(billed - deducted) > TOL else deducted, wait, unpaid


def _trim_late(st, res: list) -> None:
    """두 판매 방식 합으로 이 달 청구가 이미 다 빠졌는데 뒤 판매 달 줄의 넘침을 이 달 모자란 몫으로 옮겼으면 그만큼 되돌림(T-201 ③ · D-437 과 같은 합 기준 ·
    tellace83 2026-10 = 쿠팡이 윙 모자람을 로켓그로스 줄에서 더 뺐는데 11월 윙 넘침 11,462 를 또 10월로 옮겨 이중 배정) — 금액 영향 없음(검산·위치만)."""
    over = sum(sum(a for _k, a in mine) - bills[st.m] for _ch, _l, bills, mine, _u in res if st.m in bills)
    if over <= TOL:
        return
    cut = []
    for _ch, _l, _b, mine, _u in res:
        for i in range(len(mine) - 1, -1, -1):
            key, a = mine[i]
            if over > TOL and a > 0 and str(key[1])[:7] > st.m:
                part = min(a, over)
                mine[i] = (key, a - part)
                over -= part
                cut.append(f"{key[0]} {part:,.0f}")
        mine[:] = [x for x in mine if x[1]]
    if cut:
        st.j.append(f"5 광고비 — {st.m} 두 판매 방식 합으로 청구가 이미 다 빠져 뒤 판매 달 줄의 넘침({' · '.join(cut)})은 이 달 몫으로 안 봄(T-201 · D-437 합 기준)")


def _wait_cap(st, wait: float, known: list) -> float:
    """지급일 미정 = max(0, 두 판매 방식 청구 합 − 뺀 합)까지(T-198 ②-b) — 한 방식에서 덜 빠진 몫을 쿠팡이 다른 방식 줄에서 더 뺐으면 또 더하지 않음
    (tellace83 2026-10 청구 4,296,030.2 = 뺀 합 4,296,030 인데 윙 미정 11,462 를 더해 이중 공제)."""
    cap = max(0.0, known[0] - known[1])
    if wait - cap > TOL:
        st.j.append(f"5 광고비 — {st.m} 판매 방식별 안 빠진 몫 {wait:,.0f}원 중 {wait - cap:,.0f}원은 다른 판매 방식 지급 줄에서 더 빠짐 → "
                    f"두 방식 합 기준 지급일 미정 = 청구 합 {known[0]:,.0f} − 뺀 합 {known[1]:,.0f} = {cap:,.0f}원(쿠팡 판매 방식 표시 없음 · T-198)")
        return cap
    return wait
