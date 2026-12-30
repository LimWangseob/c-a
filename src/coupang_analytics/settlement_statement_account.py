"""위탁정산서 계정 하나 — 관리 상품 몫 계산 1부(지급 줄·관리 범위·상품별 자료·정산 중 판매). T-25 이관(옛 `statement_managed.py`
`account()` 270~418줄을 메서드로 나눔 · 계산식·순서 그대로 · 2부 = `settlement_statement_deduct.py`).

- 정산서를 만드는 계정 = 지금 관리대장(결과 엑셀)에 있는 계정 · 없으면 계약 종료(정산서 없음) · 계약서·계약일은 보지 않음(D-427).
- 관리 상품 = 대장 VID(결과 엑셀 + 날짜별 사본 — 지운 상품 포함) + 판매분석 노출 상품명이 같은 VID(D-107) + 출처판정('옛 대장'·
  원장 '정산전용상품'·'이력원장') '관리' 등록상품(`settlement_statement_scope`). 정산 원본 옵션ID(=VID)로 등록상품ID 를 찾아
  관리 VID 가 하나라도 있는 등록상품은 상품 전체를 관리로 본다.
- 상품별 쿠팡 자료(정확): 끝난 판매의 판매금액·쿠폰·수수료·정산금액 · 관리 시작 달 = 관리 상품 첫 판매·첫 물류비 달 · 계약 체결일이 있으면
  상품마다 배정 계약 체결일 전에 결제한 주문·그 계약 달 앞 달은 관리 밖 · 가장 이른 체결일 전에 끝난 지급 줄도 관리 밖(D-471 · D-472 계약서별 ·
  `settlement_contract_start` · 계약일 없음 = 첫 판매부터 D-427).
- 정산 중 판매 = 쿠팡 상품별 자료 전까지 같은 달 관리 판매 비율(D-148 예외).
"""
from __future__ import annotations

import glob
import json
from collections import Counter, defaultdict
from pathlib import Path

from coupang_analytics import settlement_confirmed_read as CONFIRMED
from coupang_analytics import settlement_contract_start as CS
from coupang_analytics import settlement_files as SF
from coupang_analytics import settlement_ledger as SL
from coupang_analytics import settlement_forecast as FC
from coupang_analytics import settlement_managed_alloc as MA
from coupang_analytics import settlement_read_files as RF
from coupang_analytics import settlement_statement_pending as PEND
from coupang_analytics import settlement_statement_scope as SCOPE
from coupang_analytics import settlement_stats as SS
from coupang_analytics import settlement_statement_source as SRC

AD, LOGI, MILK, SVC, ETC, COMP, REL, FAST = ("광고비", "로켓그로스 물류비(입출고·배송·보관·반품)", "밀크런(창고 입고 운송비)",
                                             "판매자서비스이용료", "기타 공제", "재고 분실·파손 보상(쿠팡이 줌)", "보류됐다 풀린 돈",
                                             "빠른정산 계좌인출액")
BI = "비즈니스 인사이트 이용료"     # 로켓그로스 추가공제 안 계정 정액(산식 74) — 관리 몫 = 그 달 등록 상품 비율(D-271)
SAVER = "로켓그로스 세이버 구독료"  # 추가공제 안 계정 정액(D-271 3종 · T-175 · 옛 D-162 '기타 공제') — 새 정산서 9 줄 이름과 같음
STS = ("지급 완료", "예정", "보류")
# 위탁자 본인 차감(D-312 ② · D-305 따로 줄) = 쿠팡이 계정 정산에서 뺀 위탁자 개인 대출 상환·체크카드 대금 — 계정 합계엔 차감 · 관리 몫 0
PM3 = "3PM_매출채권"              # 윙 차감 사유 원문 이름(D-304 음수 최종 회차 되돌림도 같은 항목)
OWN = "위탁자 본인 차감"
OWN_LOAN, OWN_MCA, OWN_CARD = f"{OWN} — 성장 대출", f"{OWN} — MCA 상환", f"{OWN} — 체크카드 대금"
# 윙 차감 사유 → 공제 항목(D-312 ① 빠른정산 사용액 = 이미 당겨 받은 돈 ±0 = 계좌인출액과 같은 항목 · ② 26 성장 대출)
WING_KEY = {"빠른정산 사용액": FAST, "쿠팡 판매자 성장 대출": OWN_LOAN}
# D-305 감지 목록 — 처리 판정표(입력 `본인차감_처리판정.json`)에 없는 계정×항목이 나오면 '확인 필요' 사유
WATCH_WING = ("빠른정산 사용액", "채권추심", "쿠팡 판매자 성장 대출")      # 윙 차감 사유 원문
WATCH_RG = {"totalMerchantCashAdvanceDeductionAmount": "MCA 상환", "totalDebitCardDeductionAmount": "체크카드 대금"}


def num(v) -> float:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0


def verify_json(base: Path, acct: str) -> dict:
    p = base / "검증자료" / f"{acct}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def ad_json(p: Path) -> dict:
    """광고정산 json 내용 — 닫힌 판매 달 = 확정 장부(D-419 ②) · 그 밖 = 원본."""
    got = CONFIRMED.ad_json(p)
    return json.loads(p.read_text(encoding="utf-8")) if got is None else got


AD_PROGRESS = "광고정산진행"          # 끝나지 않은 달 일별 청구(settlement_ads PROGRESS · 이번 달 1일~어제 · 매일 덮어씀)


def _ad_bill_files(d: Path, tok: str) -> dict:
    """{달 'YYYYMM': 광고정산 json 경로} — 끝난 달 `_광고정산_` + 끝난 달 파일이 없는 달의 진행 중 `_광고정산진행_`(같은 getDailySettlement 모양 ·
    어제까지 일별 청구 · 끝난 달 파일이 오면 그것으로 대체 · T-198 ②-a — 진행 달 청구를 안 읽으면 쿠팡이 이미 뺀 그 달 광고비의 청구가 0 으로 보임)."""
    got = {p.stem.rsplit("_", 1)[-1]: p for p in d.glob(f"{tok}_{AD_PROGRESS}_*.json")}
    got.update({p.stem.rsplit("_", 1)[-1]: p for p in d.glob(f"{tok}_광고정산_*.json")})
    return dict(sorted(got.items()))


def ad_progress(base: Path, acct: str) -> dict:
    """진행 중 달 청구를 쓰는 달 → {'YYYY-MM': 청구 기간 [시작, 끝]}(파일 '기간' 칸 · 끝난 달 파일이 있는 달은 안 넣음)."""
    d, tok = base / "검증자료" / "광고", glob.escape(SF._token(acct, "계정명"))   # 계정명 [ ] = 문자 묶음 아님
    return {f"{ym[:4]}-{ym[4:]}": list(json.loads(p.read_text(encoding="utf-8"))["기간"])
            for ym, p in _ad_bill_files(d, tok).items() if p.stem.rsplit("_", 1)[0].endswith(AD_PROGRESS)}


def ad_files(base: Path, acct: str) -> tuple[list, dict, set]:
    """검증자료/광고 — (보고서 줄[(날짜, 캠페인 ID, 광고집행 옵션ID, 광고비)], {(날짜, 캠페인 ID): 청구가능 광고비}, 보고서 받은 달). 없으면 ([], {}, set()).
    청구 = 끝난 달 광고정산 + 끝난 달 파일 없는 진행 중 달(`_ad_bill_files`)."""
    d, tok = base / "검증자료" / "광고", glob.escape(SF._token(acct, "계정명"))   # 계정명 [ ] = 문자 묶음 아님
    pa = [(day, cid, opt, num(cost)) for p in sorted(d.glob(f"{tok}_매출성장광고_*.xlsx")) for day, cid, opt, cost in RF.ad_rows(p)]
    bill: Counter = Counter()
    for p in _ad_bill_files(d, tok).values():
        for it in ad_json(p).get("items") or []:
            cid = it.get("campaignId")                    # 없음 = 캠페인 없는 조정(광고 프로모션 할인 등)
            bill[(int(it["date"]), str(int(float(cid))) if cid not in (None, "") else "")] += num(it.get("billableAmount"))
    have = {p.stem.rsplit("_", 1)[-1] for p in d.glob(f"{tok}_매출성장광고_*.xlsx")}
    return pa, dict(bill), have


AD_BILL_KEYS = {"윙": "nonRod", "로켓그로스": "rocketGrowth"}       # 광고정산 json summary 칸(판매 방식)


def ad_bills(base: Path, acct: str) -> dict:
    """검증자료/광고 광고정산 json — {판매 방식: {달 'YYYY-MM': 광고 청구금액(summary 칸 totalFinalAmount · 부가세 포함 · null = 그 방식 광고 없음 0)}}.
    칸이 없는 파일 = 청구를 모름 → 그 달 안 넣음 · 2025 판매 달 = 안 씀(지급 줄도 2025 판매 줄 없음 D-328 — 남기면 안 빠진 청구로 보임) ·
    끝난 달 파일 없는 달 = 진행 중 달 파일(어제까지 청구 · `_ad_bill_files`)."""
    d, tok = base / "검증자료" / "광고", glob.escape(SF._token(acct, "계정명"))   # 계정명 [ ] = 문자 묶음 아님
    out: dict = {ch: {} for ch in AD_BILL_KEYS}
    for ym, p in _ad_bill_files(d, tok).items():
        s = ad_json(p).get("summary") or {}
        for ch, k in AD_BILL_KEYS.items():
            if k in s and not SL.sold_2025(ym):
                out[ch][f"{ym[:4]}-{ym[4:]}"] = num((s[k] or {}).get("totalFinalAmount"))
    return out


def _txt_num(v) -> float:
    """밀크런 엑셀 금액 = 글자('14960', '-2,400')로 들어옴(2026-11-02 output(29) 실측)."""
    try:
        return float(str(v).replace(",", "")) if v not in (None, "") else 0.0
    except ValueError:
        return 0.0


def milk_file(p: Path) -> list:
    """밀크런 엑셀 1개 → [(밀크런번호, 총 합계금액 + 취소수수료)]."""
    return [(seq, _txt_num(total) + _txt_num(cancel)) for seq, total, cancel in RF.milk_rows(p)]


def milk_rows(base: Path, acct: str, since: str = "") -> list:
    """since = 'YYYYMM' — 그 달 뒤 밀크런 파일만."""
    d, tok = base / "검증자료" / "광고", glob.escape(SF._token(acct, "계정명"))   # 계정명 [ ] = 문자 묶음 아님
    return [x for p in sorted(d.glob(f"{tok}_밀크런_*.xlsx")) if p.stem[-6:] >= since for x in milk_file(p)]


def milk_months(base: Path, acct: str) -> dict:
    """밀크런 파일 → {밀크런번호: 파일 달 'YYYY-MM'}(계약서별 밀크런 입고 상품 자르기 D-472)."""
    d, tok = base / "검증자료" / "광고", glob.escape(SF._token(acct, "계정명"))   # 계정명 [ ] = 문자 묶음 아님
    return {str(seq): f"{p.stem[-6:-2]}-{p.stem[-2:]}" for p in sorted(d.glob(f"{tok}_밀크런_*.xlsx")) for seq, _x in milk_file(p)}


def milk_totals(base: Path, acct: str) -> dict:
    """밀크런 파일 → {픽업 달 'YYYY-MM': 총 합계금액 + 취소수수료 합} · 2025 달 = 정산 밖(D-328)."""
    d, tok = base / "검증자료" / "광고", glob.escape(SF._token(acct, "계정명"))   # 계정명 [ ] = 문자 묶음 아님
    return {f"{p.stem[-6:-2]}-{p.stem[-2:]}": sum(x for _seq, x in milk_file(p)) for p in sorted(d.glob(f"{tok}_밀크런_*.xlsx"))
            if not SL.sold_2025(p.stem[-6:])}


def late_final_notes(gen: dict, v: dict, basis: str, month: str = "") -> list[str]:
    """장부 '줄 생성 전'(gen) 윙 달 중 쿠팡 정산 달력(검증자료 calendar · 'R' = 최종액 정산)의 정산일이 기준일 이하인 달 = 최종액(30%)
    회차 지급 줄을 못 받음 → '확인 필요 — 사유'(금액은 예정 그대로 · 지급·공제 추정 없음 · 산식 23 · 실측 seankim137 2026-09 230,722).
    달력에 그 달이 없으면 날짜를 지어내지 않음(사유 없음) · month = 'YYYY-MM' 이면 그 달만."""
    due = {str(c.get("recognitionFrom"))[:7]: str(c.get("start"))[:10] for c in (v.get("calendar") or [])
           if c.get("transactionCycleCode") == "R" and c.get("recognitionFrom")}
    return [f"확인 필요 — 윙 {ym} 최종액(30%) 회차 지급 줄 없음: 쿠팡 정산 달력 정산일 {due[ym]} 지남(검증자료 조회 {v.get('수집일') or '-'})"
            f" · 정산대상 {amt:,.0f}원은 '줄 생성 전' 예정으로만 둠(실제 지급·공제 모름 · 다시 받은 뒤 계산)"
            for (ch, ym), amt in sorted(gen.items())
            if ch == "윙" and round(amt) and (not month or ym == month) and ym in due and due[ym] <= basis]


def payout_lines(led, aid: str, L: dict) -> tuple[list, list]:
    """쿠팡 지급 줄(장부 줄 순서) → [(장부 줄, 원본 줄)] · 모든 칸이 같은 원본 줄이 또 나오면 한 번만."""
    pool: dict = defaultdict(list)
    for r in [{**r, "채널": "윙"} for r in led.wing_rows(aid)] + [{**r, "채널": "로켓그로스"} for r in led.rg_rows(aid)]:
        pool[(r["채널"], *SL._key(r), round(num(r["최종지급액"])))].append(r)
    keep, dup, seen = [], [], set()
    for row in L["rows"]:
        r = pool[(row[1], *row[2:6], round(row[9]))].pop(0)
        sig = json.dumps(r, sort_keys=True, ensure_ascii=False, default=str)
        (dup if sig in seen else keep).append((row, r))
        seen.add(sig)
    return keep, dup


def deductions(r: dict, done: bool = True) -> tuple[float, float, Counter]:
    """지급 줄 1개 → (정산금액, 보류 해제액, 공제 항목별 Counter(+ = 빠지는 돈)) · done = 상태 '지급 완료'(D-319)."""
    parts: Counter = Counter()
    if r["채널"] == "윙":
        for x in r.get("차감 사유") or []:
            why = x.get("사유") or ETC
            parts[AD if "광고" in why else WING_KEY.get(why, why)] += num(x.get("금액"))
        rest = num(r.get("totalDeductionAmount")) - sum(parts.values())
        if round(rest):
            parts[ETC] += rest
        pay, rel = (0.0 if SL.release(r) else num(r.get("paidAmount"))), num(r.get("pendingAmount"))
        neg = pay + rel - sum(parts.values())
        # 지급 끝난 음수 최종 회차 = 쿠팡이 다음 회차 '3PM_매출채권'으로 회수 → 같은 항목으로 되돌림(D-304 · 이중 차감 없음) ·
        # 예정 회차는 음수 그대로(뒤 회차 회수 공제가 아직 자료에 없음 · D-319)
        if done and round(neg) < 0:
            parts[PM3] += neg
        return pay, rel, parts
    ad, mr = num(r.get("totalAdSalesDeductionAmount")), num(r.get("totalMilkRunDeductionAmount"))
    ar = num(r.get("totalArFactoringDeductionAmount"))        # 빠른정산(셀러월렛) 상환 — 추가공제 안(KB §1-14)
    mca, card = num(r.get("totalMerchantCashAdvanceDeductionAmount")), num(r.get("totalDebitCardDeductionAmount"))  # 80·81 추가공제 안(D-312 ②)
    bi = num(r.get("totalBusinessInsightsDeductionAmount"))   # 74 추가공제 안 · 관리 몫 D-271(기타 공제에서 뗌)
    sv = num(r.get("totalSubscriptionFeeDeductionAmount"))    # 세이버 구독료 추가공제 안(output44 64줄 실측) · 관리 몫 D-271
    # 판매 조정(totalSalesAdjustment)은 추가공제에도 같은 금액으로 들어 있어 서로 지워짐(줄 공식 E2 와 같은 결과)
    parts.update({AD: ad, MILK: mr, FAST: ar, OWN_MCA: mca, OWN_CARD: card, **({BI: bi} if bi else {}), **({SAVER: sv} if sv else {}),
                  ETC: num(r.get("totalAdditionalDeductionAmount")) - ad - mr - ar - mca - card - bi - sv - num(r.get("totalSalesAdjustment")),
                  LOGI: num(r.get("totalFinalCfsFeeDeductionAmount")), COMP: -num(r.get("totalCfsInventoryCompensationAmount"))})
    return num(r.get("totalPayableAmount")), 0.0, parts


def watched(r: dict) -> Counter:
    """지급 줄 1개 → D-305 감지 항목 금액(윙 = 차감 사유 원문 · 로켓그로스 = 칸 이름)."""
    out: Counter = Counter()
    if r["채널"] == "윙":
        for x in r.get("차감 사유") or []:
            if x.get("사유") in WATCH_WING:
                out[x["사유"]] += num(x.get("금액"))
        return out
    for col, name in WATCH_RG.items():
        out[name] += num(r.get(col))
    return out


LEDGER, ENDED = "관리대장 상품", "계약 종료(관리대장에 계정 없음)"


def issued(sc: str) -> bool:
    """위탁정산서를 만드는 계정 = 지금 관리대장 계정(D-427 · 계약 종료 = 정산서 없음)."""
    return sc != ENDED


def ended(ctx, aid: str) -> bool:
    """계약 종료 = 지금 관리대장(결과 엑셀 · ctx.current)에 계정 없음(D-427 · 계약서상 만료여도 대장에 있으면 연장)."""
    return aid not in ctx.current


def scope(ctx, aid: str) -> tuple[str, set, set, dict]:
    """(범위, 관리 VID, 관리 노출 상품명, 등록상품ID 판정) — D-427: 지금 관리대장(ctx.current)에 없는 계정 = 계약 종료(관리 상품 없음).
    대장 계정 = 관리대장 VID(지금 + 날짜별 사본)·같은 이름이 먼저(아래 출처가 못 뺌) · 옛 대장 > 원장 정산전용상품 > 이력원장(판정표 · 등록상품 단위)."""
    if ended(ctx, aid):
        return ENDED, set(), set(), {}
    rk = ctx.ranked.get(aid) or {}
    marks = {pid: verdict for pid, (_src, verdict, *_x) in rk.items()}
    vids = set(ctx.ledger.get(aid) or ()) | set(ctx.src_vids.get(aid) or ())
    return _ledger_scope(ctx, rk), vids, ctx.listings.get(aid) or set(), marks


def _ledger_scope(ctx, rk: dict) -> str:
    """대장 계정의 범위 글 — 관리대장 상품 + 출처별 개수(확인 필요 n개) · 정산전용상품 시트 못 읽음 = 시작 전 중단(D-478 · 범위 칸에 안 씀)."""
    n_check = len(SCOPE.source_checks(rk))
    return LEDGER + "".join(f" + {p}" for p in SCOPE.source_counts(rk)) + (f"(확인 필요 {n_check}개)" if n_check else "")


def ratio(mset: dict, ch: str, ym: str, S: float) -> float:
    """그 줄 판매 기간의 관리 정산금 비율 — 그 달 자료가 없으면 계정 관리 정산금 비율 · 계약일 전에 끝난 줄(PRE_YM) = 0(D-471)."""
    if ym == CS.PRE_YM:
        return 0.0
    m, a = mset.get((ch, ym), (0.0, 0.0))
    return m / a if a else S


def pre_pays(line_info: list) -> Counter:
    """(판매 방식, 판매 시작 달) → 체결일 전에 끝난 지급 줄(PRE_YM · 관리 몫 0 · D-471) 정산금액 합(D-486)."""
    out: Counter = Counter()
    for _st, ch, ym, pay, _rel, _parts, row in line_info:
        if ym == CS.PRE_YM and row is not None:
            out[(ch, str(row[3])[:7])] += pay
    return out


def split_ratio(mset: dict, ch: str, ym: str, S: float, pre: Counter) -> float:
    """입금 나눔 비율(D-486 (가)) — 그 (방식, 달) 관리 정산금 ÷ (전체 정산금 − 체결일 전에 끝난 줄 지급대상) · 그 줄은 관리 몫 0 이라
    분모에 남기면 체결일 뒤 줄에 덜 나뉘어 잔액이 '지급일 미정'으로 감. 분모 0 이하 = 빼지 않은 비율(ratio) + 확인 필요(pre_short).
    공제 비율(ratio · line_ratio)은 그대로(G 영향 없음)."""
    m, a = mset.get((ch, ym), (0.0, 0.0))
    den = a - pre.get((ch, ym), 0.0)
    return ratio(mset, ch, ym, S) if ym == CS.PRE_YM or not a or round(den) <= 0 else m / den


def pre_short(mset: dict, pre: Counter) -> list[str]:
    """체결일 전에 끝난 줄 지급대상이 그 (방식, 달) 전체 정산금 이상인데 관리 정산금이 있는 달 = 확인 필요 사유(D-486 · 분모를 안 줄임)."""
    return [f"확인 필요 — {ch} {ym} 체결일 전에 끝난 지급 줄 {p:,.0f}원 ≥ 그 달 전체 정산금 {mset[(ch, ym)][1]:,.0f}원 · 입금 나눔 비율 분모를 안 줄임(D-486)"
            for (ch, ym), p in sorted(pre.items())
            if (ch, ym) in mset and round(mset[(ch, ym)][1]) and round(mset[(ch, ym)][0]) and round(mset[(ch, ym)][1] - p) <= 0]


def month_add(ym: str, n: int) -> str:
    """'YYYY-MM' + n 달 — 관리 상품이 없으면 그대로('9999-99')."""
    if ym.startswith("9999"):
        return ym
    i = int(ym[:4]) * 12 + int(ym[5:]) - 1 + n
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


class AccountBase:
    """계정 하나의 계산 상태(옛 account() 지역 변수 = 속성). 메서드 호출 순서 = 옛 코드 줄 순서."""

    judge_mv = None             # 정산 예정분 '확인 필요' 판정에 쓸 관리 판정(None = 자기 is_mv · 셀독 계약 묶음 = 계정 전체 판정 · T-201)
    cs = CS.Start()             # 누적 시작(D-471) — __init__ 이 계정 값으로 바꿈(아래 둘과 함께 = 시험이 일부 단계만 부를 때의 빈 값)
    cut = None                  # CS.Cut | None — 계약일 있는 계정만(_contract_cut)
    line_ym: dict = {}          # id(장부 줄) → 판매 시작 달(_payouts 가 계정마다 새로 만듦)

    def __init__(self, ctx, acct: str):
        self.ctx, self.acct = ctx, acct
        self.aid = SRC.aid_of(acct)
        self.cs = CS.of(ctx, self.aid)     # 누적 시작 = 관리대상 계약 체결일(D-471) · day 빈 값 = 계약일 없음(첫 판매부터)

    # ── 지급 줄(옛 270~291) ──
    def _payouts(self) -> None:
        c, acct, aid = self.ctx, self.acct, self.aid
        self.L = c.led.account(acct, SRC.per_dict(c.per), c.un[acct], c.rgf.get(aid, {}), c.aps[acct])
        self.t, self.u = c.tot[acct], c.un[acct]
        self.lines, self.dup = payout_lines(c.led, aid, self.L)
        self.D: Counter = Counter()
        self.rows_out, self.bad = [], 0
        self.line_ym: dict = {}            # id(장부 줄) → line_info 판매 시작 달(PRE_YM 포함)
        self.line_info: list = []          # (상태, 판매 방식, 판매 시작 달, 정산금액, 보류 해제액, 공제 항목, 장부 줄) — 관리 상품 입금 나누기용
        #                                    판매 시작 달 = 체결일 전에 끝난 줄이면 PRE_YM(관리 몫 0 · D-471)
        self.watch: Counter = Counter()    # D-305 감지 항목 계정 합
        self.old_fc: list = []             # T-175 전 예정 기록 줄의 기타 공제(BI·세이버·라이브·리뷰를 못 나눔)
        for row, r in self.lines:
            st = row[6].split(" ·")[0]
            pay, rel, parts = deductions(r, st == STS[0])
            self.watch.update(watched(r))
            if FC.old_record(r) and round(parts.get(ETC, 0.0)):
                self.old_fc.append(parts[ETC])
            ym = CS.PRE_YM if self.cs.day and str(row[4])[:10] < self.cs.day else str(row[3])[:7]
            self.line_info.append((st, r["채널"], ym, pay, rel, parts, row))
            self.line_ym[id(row)] = ym
            final = num(r["최종지급액"])
            if r["채널"] == "윙" and st == STS[0]:
                final = max(final, 0.0)     # 지급 끝난 윙 음수 회차 = 0 지급 · 그 음수는 3PM 되돌림(D-304 · 예정은 그대로 D-319)
            if not (r["채널"] == "윙" and SL.additional(r)):      # 윙 추가지급 줄 검산 = 장부 E2(추가지급 메뉴 짝 · D-308 ①)
                self.bad += round(pay + rel - sum(parts.values())) != round(final)
            self.D.update(parts)
            self.D[REL] -= rel
            self.rows_out.append((row[2], row[3], row[4], row[1], row[5], row[6].split(" ·")[0], pay + rel, sum(parts.values()), final))
        self.fin: Counter = Counter()
        for x in self.rows_out:
            self.fin[x[5]] += x[8]
        self.fin["예정"] += self.L["buckets"]["줄 생성 전"]
        self.paid_total = sum(self.fin.values())
        self.u_sales, self.u_settle = sum(x[2] for x in self.u), sum(x[3] for x in self.u)
        self.settle_all = self.t["settle"] + self.u_settle

    # ── 관리 범위(옛 293~302) ──
    def _scope(self) -> None:
        c, aid = self.ctx, self.aid
        self.sc, self.vids, self.mnames, self.marks = scope(c, aid)
        self.scope_check = SCOPE.source_checks(c.ranked.get(aid) or {}) if issued(self.sc) else []   # 못 정한 상품(금액 밖·표시)
        self.vid_name = SCOPE.vid_all_names((c.daily, c.periods), aid)   # {VID: 판매 기록 이름 전부}(D-490)
        self.files = c.files.get(aid, [])
        self.opt2pid = SCOPE.option_products(self.files)   # 판매 줄 짝 — 출처 판정 준비(prepare)와 같은 함수(T-53)
        self.mpids = {pid for o, pid in self.opt2pid.items() if self.is_mv(o)} | {p for p, k in self.marks.items() if k == "관리"}
        costs = c.cost_opts.get(aid) or {}                 # 비용 리포트 짝 — 판매 없이 비용만 있는 상품도 옵션으로(D-244 ③)
        self.mpids |= {pid for o, (pid, _n) in costs.items() if self.is_mv(o)}
        seen = self.mpids | set(self.opt2pid.values()) | set(c.ranked.get(aid) or {})
        if issued(self.sc):
            self.scope_check += SCOPE.cost_only_checks(costs, c.inv.get(aid) or {}, SCOPE.sales_groups(c.periods.get(aid) or {}), seen)

    def _contract_cut(self) -> None:
        """D-471·D-472 — 그 상품 계약 체결일 전 결제 관리 주문을 관리 밖('계약 전 결제' PRE)으로 바꾼 자료 보기(정산 파일·상품별 월별·
        판매분석 일별·기간·주문별매출) · 계약일 없음 = 원본 그대로. 관리 판정(mpids·is_mv)은 바꾸기 전 자료로 정한 그대로."""
        c, aid = self.ctx, self.aid
        h, rows = c.st["data"]["상품별 월별"]
        self.prows = [r for r in rows if r[0] == self.acct]
        self.daily, self.periods = (c.daily or {}).get(aid) or {}, (c.periods or {}).get(aid) or {}
        self.orders = PEND.order_months(c.base, self.acct)
        if not self.cs.day:
            return
        from coupang_analytics.settlement_seldoc_groups import managed_pids, vid_pids     # 순환 import 피함(셀독 상품군 모듈이 이 모듈을 import)
        vp = vid_pids(self.opt2pid, (getattr(c, "inv", None) or {}).get(aid) or {}, self.periods)
        self.cs = CS.inherited(self.cs, managed_pids(self.mpids, vp, lambda v: AccountBase.is_mv(self, v), self.vids), vp,     # 같은 노출상품 이어받기(D-444) 상품 = 그 계약 날
                               ((getattr(c, "pid_store", None) or {}).get(aid)))
        cut = self.cut = CS.Cut(self.cs, CS.wing_paid(self.orders), self.mpids.__contains__, self.is_mv, vp)
        self.files = cut.files(self.files)
        self.prows = cut.prows(h, self.prows, CS.pre_amounts(SS._order_rows(self.files, []), cut), self.opt2pid)
        self.daily, self.periods, self.orders = cut.daily(self.daily), cut.periods(self.periods), cut.orders(self.orders)

    def extra_rows(self) -> list:
        """쿠팡 별도 보상 줄(상품 구분 없음 · 입력 `쿠팡_별도보상.json`) — 계정 1장 = 그 계정 것 전부(계약 여럿인 계정의 계약 장 = 없음 D-473)."""
        return self.ctx.extras.get(self.aid, [])

    def is_mv(self, v: str) -> bool:
        return (v in self.vids or bool(self.vid_name.get(v, set()) & self.mnames)
                or self.marks.get(self.opt2pid.get(v, "")) == "관리")

    # ── 배송비 줄(옛 303~319) ──
    def _ships(self) -> None:
        self.order_pids: dict = defaultdict(set)
        ships: dict = {}                   # 같은 배송비 줄이 주정산·최종액 등 여러 파일에 나옴 → 줄 내용으로 한 번만(실측 웰빙곳간 6,769)
        for f in self.files:
            for r in f.rows:
                if r.product_id:
                    self.order_pids[str(r.order_id)].add(str(r.product_id))
                elif f.channel == "윙" and (r.sales or r.settle) and not SL.sold_2025(f"{(r.recognized or f.period_end):%Y-%m}"):
                    ships[(str(r.order_id), r.option_id, r.recognized, r.sales, r.settle)] = (       # 2025 판매 배송비 = 정산 밖(D-328)
                        str(r.order_id), r.sales, r.settle, f"{(r.recognized or f.period_end):%Y-%m}")
        self.v = verify_json(self.ctx.base, self.acct)
        self.ship = MA.ship_split(list(ships.values()), self.order_pids, self.mpids, self.v.get("returns") or {}, self.is_mv)

    # ── 상품별 월별(옛 321~370) ──
    def _products(self) -> None:
        h = self.ctx.st["data"]["상품별 월별"][0]
        ix = {c: h.index(c) for c in h}
        self.tm: Counter = Counter()
        self.tx: Counter = Counter()
        self.ship_stats = 0.0
        self.by_m: dict = defaultdict(Counter)        # 판매 달 → 물류비·재고 보상(상품 있는 줄 전체 'logi'·'comp' / 관리 'm_logi'·'m_comp')
        self.mmon: dict = defaultdict(lambda: [0.0, 0.0])
        self.msales: dict = defaultdict(lambda: [0.0, 0.0])
        self.wconf: dict = defaultdict(lambda: [0.0, 0.0, 0.0])   # 윙 구매확정 달 → [일반, 가전, 구분 모름] 판매(D-161)
        self.mset: dict = defaultdict(lambda: [0.0, 0.0])      # (판매 방식, 판매 달) → [관리 상품 정산금액, 전체 정산금액]
        self.prod: dict = {}
        self.raw_s: Counter = Counter()                        # 관리 시작 달 후보(2025 판매 달 포함) — 달별 관리 상품 판매·물류비 합
        self.raw_l: Counter = Counter()
        for row in self.prows:                                   # 그 계정 줄(계약 전 결제 = PRE 상품 · D-471)
            pid = str(row[ix["등록상품ID"]])
            if pid.startswith("옵션 "):
                pid = self.opt2pid.get(pid[3:], pid)
            if pid.startswith("("):                                  # (여러 상품)·(상품 미표기) 물류비 묶음
                continue
            self._product_row(row, ix, pid)

    def _product_row(self, row, ix: dict, pid: str) -> None:
        def g(c: str):
            return row[ix[c]] or 0
        ws, rs = g("윙 판매액"), g("로켓그로스 매출금액")
        settle = g("쿠팡 정산금액 합계(부가비용 차감 전)")
        ym = str(row[ix["월(매출인식)"]])[:7]
        if pid == "배송비":                                       # 주문·반품 상품을 따라 아래에서 나눔
            self.ship_stats += settle
            return
        lg, cp = g("로켓그로스 물류비(VAT포함)"), g("재고 손실 보상")
        if pid in self.mpids:
            self.raw_s[ym] += ws + rs
            self.raw_l[ym] += lg
        if SL.sold_2025(ym):                                     # 2025 판매 달 = 금액 밖(D-328) · 위 관리 시작 달 판정엔 그대로
            return
        m = pid in self.mpids
        (self.tm if m else self.tx).update({"sales": ws + rs, "coupon": g("판매자할인쿠폰"), "fee": g("판매수수료(VAT포함)"),
                                            "settle": settle, "logi": g("로켓그로스 물류비(VAT포함)"),
                                            "comp": g("재고 손실 보상")})
        self._month_sums(pid, ym, m, (ws, rs), (g("윙 정산금액"), g("로켓그로스 정산대상액")), (lg, cp))
        if m:
            self.mmon[ym.replace("-", "")][0] += ws + rs
            self.mmon[ym.replace("-", "")][1] += settle
        e = self.prod.setdefault((pid, m), [row[ix["상품명"]] or pid, 0, 0, 0, m])   # 관리 밖 상품 = '제외한 상품' 시트
        e[1] += g("윙 수량") + g("로켓그로스 수량")
        e[2] += ws + rs
        e[3] += settle

    def _month_sums(self, pid: str, ym: str, m: bool, sales: tuple, settles: tuple, lc: tuple) -> None:
        """달별 판매(윙·로켓그로스)·구매확정 구분(D-161)·정산금액·물류비/보상 — 전체와 관리(m) 몫."""
        ws, rs = sales
        lg, cp = lc
        for ch, s_ in (("윙", ws), ("로켓그로스", rs)):
            self.msales[(ch, ym)][1] += s_
            self.msales[(ch, ym)][0] += s_ if m else 0
        self.wconf[ym][2 if pid in self.ctx.unjudged[self.aid] else 1 if (self.ctx.svc_judge.get(pid) or {}).get("가전") else 0] += ws
        for ch, c_ in (("윙", settles[0]), ("로켓그로스", settles[1])):
            self.mset[(ch, ym)][1] += c_
            self.mset[(ch, ym)][0] += c_ if m else 0
        self.by_m[ym].update({"logi": lg, "comp": cp, "m_logi": lg if m else 0, "m_comp": cp if m else 0})

    # ── 관리 상품 판매액·취소 + 배송비 나누기(옛 371~384) ──
    def _gross_and_ship(self) -> None:
        self.gross = self.refund = 0.0      # 관리 상품 판매액(+)·취소·반품(−) — 정산 집계와 같은 줄(중복 제거)로
        for _f, r in SS._order_rows(self.files, []):
            ym = f"{(r.recognized or _f.period_end):%Y-%m}"
            if r.product_id and str(r.product_id) in self.mpids and not SL.sold_2025(ym):
                if r.sales >= 0:
                    self.gross += r.sales
                else:
                    self.refund += r.sales
        tm, tx, ship = self.tm, self.tx, self.ship
        for k in ("관리", "제외"):
            (tm if k == "관리" else tx).update({"sales": ship[k][0], "settle": ship[k][1]})
        u = [0.0, 0.0]          # 상품을 모르는 배송비 = 그 줄 달의 같은 달 윙 상품 정산금 관리 비율(D-391 ④ · 다른 계정 반품 조회 줄 백테스트 오차 최소 D-269)
        for ym, (s_, e_) in ship["확인 필요 달"].items():
            m_, all_ = self.mset.get(("윙", ym), (0.0, 0.0))
            r = m_ / all_ if all_ else 0.0                  # 그 달 윙 상품 정산 없음 = 관리 몫 0
            u[0] += s_ * r
            u[1] += e_ * r
        tm.update({"sales": u[0], "settle": u[1]})
        tx.update({"sales": ship["확인 필요"][0] - u[0], "settle": ship["확인 필요"][1] - u[1]})
        self.ship_u = (u[0], u[1])   # 위 관리 몫 — 검산·배송비 줄에도 같은 값
        tm["other"] = tm["sales"] - tm["coupon"] - tm["fee"] - tm["settle"]

    # ── 정산 중 판매(D-262 · D-264 · D-266 · D-269 — 나누기 = settlement_statement_pending) ──
    def _unsettled_share(self) -> None:
        """ushare = (판매 방식, 달, 판매, 정산대상, 관리 비율, 관리 판매, 관리 정산, 근거) · ucheck = 관리 몫에 안 넣은 '확인 필요'(D-262 ③) ·
        upend[(판매 방식, 달)] = [나눈 판매, 관리 판매](관리 판매 = 관리 시작 달 후보)."""
        tm = self.tm
        self.ushare, self.ucheck = [], []
        self.upend: dict = defaultdict(lambda: [0.0, 0.0])
        for ch, ym, s, e_, ms, me, how, why in PEND.split(self):
            if why:
                self.ucheck.append((ch, ym, s, e_, why))
                how = f"확인 필요 — {why} · 이 금액은 관리 몫에 넣지 않음(쿠팡 상품별 자료가 오면 다음 정산서에 반영 · D-262 ③)"
            else:
                self.mset[(ch, ym)][1] += e_
                self.mset[(ch, ym)][0] += me
                p = self.upend[(ch, ym)]
                p[0], p[1] = p[0] + s, p[1] + ms
            self.ushare.append((ch, ym, s, e_, me / e_ if e_ else (ms / s if s else 0.0), ms, me, how))
            self.mmon[ym.replace("-", "")][0] += ms
            self.mmon[ym.replace("-", "")][1] += me
        self.um_sales, self.um_settle = sum(x[5] for x in self.ushare), sum(x[6] for x in self.ushare)
        self.settle_m = tm["settle"] + self.um_settle
        self.S = self.settle_m / self.settle_all if self.settle_all else 0.0

    # ── 관리 시작 달(옛 411~418·429) ──
    def _start(self) -> None:
        # 공제 관리 몫(D-140·D-162): 관리 상품 첫 달 전 공제 = 0 · 상품별 자료 금액 그대로 · 자료 없는 공제 = 공제를 받은 줄 판매 기간의 관리 정산금 비율
        self.active = ([f"{k[:4]}-{k[4:]}" for k, (s_, _e) in self.mmon.items() if round(s_)]
                       + [ym for ym, c in self.by_m.items() if round(c["m_logi"])])
        self.start = min(self.active) if self.active else "9999-99"
        raw = {ym for ym, x in self.raw_s.items() if round(x)} | {ym for ym, x in self.raw_l.items() if round(x)}
        raw |= {ym for (_ch, ym), p in self.upend.items() if round(p[1])}   # 정산 중 판매(상품별 자료 전)
        if raw:                                     # 관리 시작 달 = 관리 상품 첫 판매·첫 물류비 달(2025 판매 달 포함 · 계약일로 안 자름 D-427)
            self.start = min(raw)
        self.share: dict = {}
        self.rates: dict = {}
        self.deduct_lines = [(x[1], x[2], x[5]) for x in self.line_info]
        self.fs = min(self.active) if self.active else self.start     # 관리 첫 판매 달(2025 판매 달 뺀 뒤) — 그 앞 = 판매 0인 달(D-186)

    def gather(self) -> None:
        """1부 — 지급 줄 → 관리 범위 → 계약 전 결제 자료 보기(D-471) → 배송비 → 상품별 → 판매액·배송비 나누기 → 정산 중 판매 → 관리 시작 달."""
        self._payouts()
        self._scope()
        self._contract_cut()
        self._ships()
        self._products()
        self._gross_and_ship()
        self._unsettled_share()
        self._start()
