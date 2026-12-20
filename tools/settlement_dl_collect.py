"""정산 받기 — 부가 자료(월자료·판매분석·검증·광고)와 화면 보기(probe·view).

settlement_download.py 에서 분리(800줄 상한 D-068 · 행동 불변). 시험이 바꿔 끼우는 대상은 이 모듈의 이름이다(부르는 쪽은 모두 `별칭.이름`).
"""
from __future__ import annotations

import glob
import json
import random
import sys
import time
from datetime import date, timedelta
from pathlib import Path

from coupang_analytics import daily_snapshot  # noqa: E402
from coupang_analytics import settlement_files as SF  # noqa: E402
from coupang_analytics import settlement_jobs as SJ  # noqa: E402
from coupang_analytics import settlement_retry as TR  # noqa: E402
from coupang_analytics import settlement_runlog as RL  # noqa: E402
from coupang_analytics import settlement_store as STORE  # noqa: E402
from coupang_analytics import settlement_wing_api as API  # noqa: E402

import settlement_dl_core as CORE  # noqa: E402
from settlement_dl_core import (  # noqa: E402
    BlockDetected, GAP_SEC, LOOKUP_GAP_SEC, _try_fail, _try_ok, _try_skip)
import settlement_dl_accounts as ACCTS  # noqa: E402
import settlement_dl_session as SESS  # noqa: E402
import settlement_dl_fetch as FETCH  # noqa: E402
from settlement_dl_fetch import RG_RAW_DIRNAME, _job_fields  # noqa: E402


def cmd_run(a, b, args, jobs: list, every: int = 0) -> None:
    """정기 단계(D-170) — 한 세션에서 요청 → (생성 약 1분) → 받기 → 검증 원자료 → 광고(최근 달부터 2달·D-120).
    그날 정산에 필요한 것만. 판매분석 소급 등 밀린 몫은 전 계정 정기가 끝난 뒤 cmd_backfill. every = 요청 그만큼마다 90초 뒤 받기(증빙 E3)."""
    def wait_and_get() -> None:
        time.sleep(90)
        FETCH.cmd_download(a, b, args, jobs)
    asked = (FETCH.cmd_request(a, b, args, jobs, every=every, between=wait_and_get) if every and not args.dry_run
             else FETCH.cmd_request(a, b, args, jobs))
    if not args.dry_run:
        if asked:                                          # 방금 요청한 파일 생성 대기 — 새 요청 0건이면 안 기다림(D-382 E)
            time.sleep(90)
        FETCH.cmd_download(a, b, args, jobs)
        with CORE.MEMLOG.around(f"검증 수집 {ACCTS.name_of(a)}", CORE.log):        # 검증 json 최대 17MB 통째(D-346 큰 할당 후보 — 줄만)
            collect_verify(a, b, args)
        with CORE.MEMLOG.around(f"광고(보고서 TSV→xlsx) {ACCTS.name_of(a)}", CORE.log):   # 광고 보고서 변환(큰 할당 후보 — 줄만)
            collect_ads(a, b, args)


def cmd_backfill(a, b, args, jobs: list) -> None:
    """소급 단계(D-170) — 판매분석 1/1~(회차 기준 상한 150일→60일·D-167) + 월자료(D-171). 한 일이 있으면 '소급' 줄을 남겨
    다음 바퀴 판단(_sweep_work_count)에 셈 — 다 받았거나 이번 회차 상한을 다 쓰면 줄 없음 → '완료'로 끝남."""
    with CORE.MEMLOG.around(f"판매분석·쿠폰 {ACCTS.name_of(a)}", CORE.log):       # 판매분석 일별 통째 읽기(큰 할당 후보 — 줄만)
        days = collect_sales(a, b, args)
    docs = collect_docs(a, b, args, jobs)
    asked = request_docs(a, b, args, jobs)
    if days or docs:
        CORE.LOG.record(ACCTS.name_of(a), "소급", RL.OK, f"판매분석 {days}일 · 월자료 {docs}개" + (f" · 월자료 요청 {asked}건" if asked else ""))


def _rg_vendor(a, jobs: list) -> str:
    """로켓그로스 업체코드(없으면 '' = 윙 전용) — 정산현황 원문 → 정산 요청 기록 ref → ① 재고현황 원문 순(D-214 ⓐ ·
    settlement_docs.rg_vendor). 요청 기록은 계정 이름을 폴더와 같은 규칙(_token)으로 맞춰 고름(옛 표기 공백·'_'·'/')."""
    from coupang_analytics import settlement_docs as DOC
    tok = SF._token(ACCTS.name_of(a), "계정명")
    refs = [j.ref for j in jobs if j.channel == "로켓그로스" and j.ref and SF._token(j.account, "계정명") == tok]
    return DOC.rg_vendor(CORE.BASE / RG_RAW_DIRNAME / tok, refs, FETCH.INVENTORY / a.account_id)


def request_docs(a, b, args, jobs: list) -> int:
    """요청형 월자료(부가세 상세 윙·RG — D-171 N8) · 회차 계정당 4건(D-170) · 요청 사이 = 정산 요청 간격.
    받기는 다음 바퀴 정기 단계의 cmd_download(같은 기록·같은 목록). 반환 = 요청 수('요청' 정상 줄 = 다음 바퀴 판단에 셈)."""
    from coupang_analytics import settlement_docs_request as DR
    name = ACCTS.name_of(a)
    since = getattr(args, "cycle_since", "") or f"{date.today()}T00:00:00"
    rg = bool(_rg_vendor(a, jobs))
    picked = DR.plan(jobs, name, date.today(), CORE.datetime.now(), since, rg)
    SJ.save_jobs(CORE.JOBS, jobs)
    if not picked or FETCH.past_until(args):
        return 0
    SESS.goto(b, API.WING_URL, name)
    return DR.request(picked, lambda m, p, body: SESS.api(b, name, m, p, body), save=lambda: SJ.save_jobs(CORE.JOBS, jobs),
                      record=lambda j, res, msg: CORE.LOG.record(name, "요청", res, msg, **_job_fields(j)),
                      gap=lambda: time.sleep(random.uniform(*GAP_SEC)))


DOC_FAILED: dict = {}      # (회차 시작, 계정 폴더) → 이번 회차에 실패한 '종류 달' — 같은 회차 다음 바퀴엔 다시 안 부름(D-245)


def collect_docs(a, b, args, jobs: list) -> int:
    """월자료(D-171 — 세금계산서 2종·라이브·주문별 매출·RG 재고변동 + RG 반품내역 하루 1번) · 회차 계정당 종류별 3달(D-170).
    조회만. 종류 하나 실패 = 그 종류만 기록하고 계속(차단만 중단). 반환 = 받은 파일 수. 저장 = 검증자료/월자료/{계정}/."""
    from coupang_analytics import settlement_docs as DOC
    name = ACCTS.name_of(a)
    tok = SF._token(name, "계정명")

    def html(method: str, path: str, body):
        try:
            return DOC.call_html(b.page, method, path, body)
        except API.ApiBlocked as exc:
            CORE.LOG.record(name, "차단감지", RL.BLOCK, str(exc))
            raise BlockDetected(str(exc)) from exc
    SESS.goto(b, API.WING_URL, name)
    since = getattr(args, "cycle_since", "") or f"{date.today()}T00:00:00"
    skip = DOC_FAILED.setdefault((since, tok), set())
    before = set(skip)
    s = DOC.collect(lambda m, p, body: SESS.api(b, name, m, p, body), html, lambda url: FETCH._get_bytes(b, url), CORE.VERIFY / "월자료" / tok,
                    date.today(), vendor=_rg_vendor(a, jobs), since=since, skip=skip,
                    gap=lambda: time.sleep(random.uniform(*LOOKUP_GAP_SEC)), page_gap=lambda: time.sleep(random.uniform(1, 2.5)),
                    note=lambda m: CORE.LOG.record(name, "월자료", RL.WAIT, m), fatal=(BlockDetected,))
    _docs_retry(name, skip - before, s["실패"], skip)
    for f in s["파일"]:
        CORE.LOG.saved(name, f, "월자료")
    CORE.LOG.remaining(name, "월자료", s["남은 달"], "달")
    if s["받음"] or s["남은 달"]:
        CORE.LOG.record(name, "월자료", RL.OK, f"받음 {len(s['받음'])}개 {' · '.join(s['받음'])}" + f" · 남은 달 {s['남은 달']}")
    return len(s["받음"])


def _docs_retry(name: str, failed: set, why: list, skip: set) -> None:
    """이번 바퀴에 실패한 월자료 '종류 달' → 회차 시도표(D-373) · 아직 다시 시도할 수 있으면 skip 에서 빼 다음 바퀴에 다시 부름
    (D-245 '그 회차 다시 안 부름'을 3번까지로) · 3번째 실패 뒤엔 skip 에 남아 그 회차 건너뜀. watch 밖(TRIES 없음) = 지금 그대로."""
    if not CORE.TRIES:
        return
    reasons = dict(w.split(": ", 1) for w in why if ": " in w)    # '종류 달: 오류종류: 메시지'(settlement_docs._Run.attempt)
    for label in sorted(failed):
        kind, ym = label.rsplit(" ", 1)
        e = CORE.TRIES.fail(name, f"월자료 {kind}", reasons.get(label, "실패(사유 = 처리기록 월자료 줄)"), ym)
        if e is not None and e["결과"] == TR.RETRY:
            skip.discard(label)


def collect_sales(a, b, args) -> int:
    """판매분석 월·주 합계·일별 소급(2026-01-01부터 — D-161 ③) + 윙 할인쿠폰(D-160) — 정산 계정 전부(정산전용 포함)·조회만.
    ① 판매수집과 같은 저장(output/판매분석_일별·_기간·쿠폰목록_일별)·같은 상한(계정당 하루 60일 — 오늘 ① 이 받은 날 포함)이라
    이미 받은 날·오늘 완료본은 다시 부르지 않는다. 표시(결과 시트)는 4/1부터 그대로(FIRST_DAY). 실패는 그 단계만 기록(비치명).
    일별 소급 상한 = 회차(args.cycle_since — 수동 실행은 오늘 0시) 기준 150일 → 1/1 까지 받으면 60일(D-167·D-170). 반환 = 받은 날 수."""
    from coupang_analytics import collector, wing_coupons
    from coupang_analytics import pipeline_sales as PS
    from coupang_analytics import sales_summary as SS
    name = ACCTS.name_of(a)

    def note(m: str) -> None:                             # 처리기록 + 실행 로그(record 가 로그 줄도 씀)
        CORE.LOG.record(name, "판매분석·쿠폰", RL.WAIT if "⚠" in m else RL.OK, m.strip())
    SESS.goto(b, API.WING_URL, name)                           # 윙 화면(같은 출처·XSRF) — 앞 단계가 다른 화면에서 끝났어도
    try:
        PS._record_sales_periods(b.page, a.account_id, "output", note, first=SS.COLLECT_FROM)
        since = getattr(args, "cycle_since", "") or f"{date.today()}T00:00:00"
        days = PS._record_sales_backfill(b.page, a.account_id, "output", note, first=SS.COLLECT_FROM, settle_since=since)
        _sales_left(name, a.account_id, days)
        wing_coupons.record_day(b.page, a.account_id, "output", note, gap=PS._PERIOD_GAP_SEC)
        return days
    finally:
        collector.reset_raw()                             # 응답 원문 버퍼(① 분석용)는 정산에선 안 씀 — 계정마다 비움


def _sales_left(name: str, account_id: str, days: int) -> None:
    """판매분석 받은 파일·남은 소급 일수(1/1~어제 중 빠진 날) → [실행 결과 종합](D-168). 그 계정 파일만 읽음."""
    from coupang_analytics import sales_history as SH
    from coupang_analytics import sales_summary as SS
    path = Path("output") / SH.DIRNAME / account_id      # 계정 × 달 파일 폴더(D-243 ③ 경로 변경만)
    try:
        have = SH.load_account("output", account_id)
    except (OSError, ValueError) as exc:                 # 남은 수 계산만 못 함 — 그 계정 나머지 소급은 계속(기록으로 명시)
        CORE.LOG.record(name, "판매분석·쿠폰", RL.WAIT, f"남은 소급 계산 실패 — 확인 필요 ({exc.__class__.__name__})")
        return
    if days:
        CORE.LOG.saved(name, path, f"판매분석 일별 {days}일 추가")
    CORE.LOG.remaining(name, "판매분석", len(SS.plan_backfill(have, date.today() - timedelta(days=1), first=SS.COLLECT_FROM,
                                                       limit=10 ** 6)), "일")


def _backlog_left(accts, args) -> None:
    """바퀴 끝 남은 소급을 **전 계정**의 저장 자료로 다시 셈 — 그 바퀴 소급 단계를 못 돈 계정(로그인 실패·중단된 바퀴·새 프로세스)도
    판매분석·월자료·광고 남은 양이 [실행 결과 종합]에 잡힘(T-46 ⑤ · output (37) 보고 B ⑤ — 적게 세어 '다 받았다' 오판 방지).
    받기 없음(파일만 읽음) · 판정 = 각 단계와 같은 함수(_sales_left · DOC/AD.left_months · 다음 회차 부가세 상세 요청 = DR.unrequested)."""
    from coupang_analytics import settlement_ads as AD
    from coupang_analytics import settlement_docs as DOC
    from coupang_analytics import settlement_docs_request as DR
    jobs = SJ.load_jobs(CORE.JOBS)
    today = date.today()
    for a in accts:
        name = ACCTS.name_of(a)
        tok = SF._token(name, "계정명")
        _sales_left(name, a.account_id, 0)
        CORE.LOG.remaining(name, "부가세 상세 요청", DR.unrequested(jobs, name), "건")
        CORE.LOG.remaining(name, "부가세 상세 생성 지연(다음 회차)", DR.stalled(jobs, name, CORE.datetime.now()), "건")   # D-433
        try:
            CORE.LOG.remaining(name, "월자료", DOC.left_months(CORE.VERIFY / "월자료" / tok, today, bool(_rg_vendor(a, jobs))), "달")
            CORE.LOG.remaining(name, "광고", AD.left_months(CORE.VERIFY / "광고", tok, min(args.start, AD.FROM), today), "달")
        except (OSError, ValueError) as exc:   # 받은 기록 파일 깨짐 등 — 남은 수만 못 셈(기록으로 명시 · _sales_left 와 같음)
            CORE.LOG.record(name, "남은 소급", RL.WAIT, f"남은 소급 계산 실패 — 확인 필요 ({exc.__class__.__name__})")


def collect_verify(a, b, args) -> None:
    """검증 원자료(조회만)를 계정별로 하루 한 번 저장 — settlement_verify_collect. 오늘 이미 모았으면 건너뜀."""
    from coupang_analytics import settlement_verify_collect as VC
    name = ACCTS.name_of(a)
    path = CORE.VERIFY / f"{SF._token(name, '계정명')}.json"
    today = date.today()
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if old.get("수집일") == today.isoformat():
        return
    kept = old.get("returns") or {}                        # 반품 조회 결과는 누적(이미 찾은 주문은 다시 안 부름 — D-116)
    orders = VC.returns_to_ask(VC.orphan_ship_orders(_wing_files(name)), kept)
    data = VC.collect(lambda m, p, body: SESS.api(b, name, m, p, body), lambda url: SESS.goto(b, url, name), args.start, today,
                      note=lambda m: CORE.LOG.record(name, "검증", RL.WAIT, m),
                      gap=lambda: time.sleep(random.uniform(*LOOKUP_GAP_SEC)), orders=orders, fatal=(BlockDetected,))
    data = VC.keep_previous(data, old)                     # 조회 실패한 항목·달 = 지난 값 유지(D-161)
    data["returns"] = {**kept, **(data.get("returns") or {})}
    path.parent.mkdir(parents=True, exist_ok=True)
    daily_snapshot.keep_before_overwrite(path, today)      # 전날 값 수집일별 보관(D-335 · 우대수수료 '이체 대기' 등)
    STORE.write_json_atomic(path, data)
    CORE.LOG.saved(name, path, "검증 원자료")
    CORE.LOG.record(name, "검증", RL.OK, f"검증 자료 저장 — 월렛 {len(data.get('wallet') or [])}건·반품 조회 {len(orders)}주문·"
               f"조회 실패 {len(data['조회 실패'])}건" + (f"(지난 값 유지 {len(data['지난 값'])}건)" if data["지난 값"] else ""))


def ad_call(q, method: str, path: str, body):
    """윙 메뉴로 연 광고센터 창 안 질의 — 로그인 실패 화면 · 200 HTML(로그인 화면) = AD.NoAdCenter('광고 안 함' D-442 ·
    실패 아님 · '다시 로그인 하기' 안 누름 · 소유자 11-30 D-440) · 차단(403·429 ApiBlocked · BlockDetected)은 그대로."""
    from coupang_analytics import settlement_ads as AD
    from coupang_analytics import settlement_evidence_web as EW
    if EW.ad_none_reason(q.url) == EW.AD_NONE["/user/login-failure"]:
        raise AD.NoAdCenter(f"메뉴로 연 광고센터 = 로그인 실패 화면({q.url})")
    try:
        return API.call(q, method, path, body)
    except API.ApiBlocked as exc:
        if AD.html_login(exc):
            raise AD.NoAdCenter(f"광고센터 질의가 로그인 화면(HTML)으로 옴 — {str(exc)[:80]}") from exc
        raise


def collect_ads(a, b, args) -> None:
    """광고비 원천 월별(D-116 ③④) + 끝나지 않은 달 일별(매일 · T-78 S2) — 처음 부를 때 광고센터를 연다. 실패는 기록하고 정산은 계속(차단만 중단)."""
    from coupang_analytics import settlement_ads as AD
    from coupang_analytics import settlement_evidence_web as EW
    name, q = ACCTS.name_of(a), None
    why = _try_skip(name, "광고비", "광고비·밀크런 원천")
    if why:                                               # 3번 소진 = 이번 회차 더 안 부름(D-373)
        CORE.LOG.record(name, "광고비", RL.SKIP, why)
        return

    def call(method: str, path: str, body):
        nonlocal q
        if q is None:
            q = EW.open_adcenter(sys.modules[__name__], b, name)
        return ad_call(q, method, path, body)
    try:
        s = AD.collect(call, lambda url: FETCH._get_bytes(b, url), CORE.VERIFY / "광고", SF._token(name, "계정명"), min(args.start, AD.FROM),
                       date.today(),
                       gap=lambda: time.sleep(random.uniform(*LOOKUP_GAP_SEC)), get_report=lambda url: FETCH._get_bytes(b, url, text_ok=True),
                       fatal=(BlockDetected,))
        for f in s.get("파일", ()):
            CORE.LOG.saved(name, f, "광고")
        CORE.LOG.remaining(name, "광고", s["남은 달"], "달")
        if s.get(AD.NO_CENTER):
            CORE.LOG.record(name, "광고비", RL.OK, f"광고 안 함(실패 아님 D-440·D-442) — {s[AD.NO_CENTER]} · "
                                             "광고비 = 쿠팡 지급 내역 공제로 확정(공제 0 = 광고 안 함 그대로)")
        for why in s.get("실패", ()):                              # 밀크런·광고센터 따로 실패(한쪽이 다른 쪽을 막지 않음 · D-245)
            CORE.LOG.record(name, "광고비", RL.FAIL, why)
        if s.get("실패"):
            _try_fail(name, "광고비", " / ".join(s["실패"]), "광고비·밀크런 원천")
        else:
            _try_ok(name, "광고비", "광고비·밀크런 원천")
        msg = [f"{k} {','.join(v)}" for k, v in s.items() if isinstance(v, list) and v and k not in ("받을 것", "파일", "실패")]
        if msg or s["남은 달"]:
            CORE.LOG.record(name, "광고비", RL.OK, " · ".join(msg + ([f"남은 달 {s['남은 달']}(다음 실행에)"] if s["남은 달"] else [])))
    except BlockDetected:
        raise
    except Exception as exc:                              # 광고비 원천은 정산 금액과 별개 — 그 단계만 실패 기록
        CORE.LOG.error(name, "광고비", exc)
        _try_fail(name, "광고비", f"{exc.__class__.__name__}: {exc}", "광고비·밀크런 원천")
    finally:
        if q is not None:
            q.close()


def source_checks(web: bool = True) -> None:
    """정산 자료를 다 받은 뒤 1번 — ① 받기 의심(T-82 · 파일끼리 대조 · 다시받을목록.csv · 다음 실행 자동 다시 받기 표시 D-339) ② 원문 대조(T-78 S1 M-E · 접속 없음)
    ③ 공개 웹(S3 M-D · 쿠키·프록시 없는 일반 연결 · 주기 된 페이지만). 단계마다 따로 실패 기록(정산 금액과 별개)."""
    from coupang_analytics import settlement_fetch_check as FCK
    from coupang_analytics import settlement_refetch as RF
    from coupang_analytics import settlement_sources as SRC
    today, out = date.today(), SRC.folder(CORE.BASE)
    try:
        rows, later = FCK.scan(CORE.BASE)
        n = RF.plan(CORE.BASE, rows, today)                    # 다시받을목록 → 다음 실행 평소 받기가 다시 받게 표시(D-339)
        CORE.LOG.record(RL.ALL, "자동 다시 받기", RL.WAIT if n["같은 결과"] or n["길 없음"] else RL.OK, RF.summary(n))
        _all, again = FCK.write(out, rows, today)
        CORE.LOG.record(RL.ALL, "받기 의심", RL.WAIT if any(r["다시 받기"] != FCK.NO for r in rows) else RL.OK,
                   f"{FCK.summary(rows)}" + (f" · 아직 안 읽은 엑셀 {later}개(다음 실행에)" if later else "") + f" → {again}")
    except Exception as exc:                              # 그 단계만 실패 기록(무음 아님)
        CORE.LOG.error(RL.ALL, "받기 의심", exc)
    try:
        r = SRC.compare_originals(CORE.BASE, CORE.FILES, today)
        CORE.LOG.record(RL.ALL, "자료 출처", RL.OK, f"원문 대조 읽음 {r['읽음']} · 남음 {r['남음']} · 변경 {r['이력']} · "
                   f"기준 {r['기준'] or '만드는 중'} → {out / '변경이력.csv'}")
        for why in r["오류"]:                              # 칸 바뀐 원문 = 그 파일만 실패(다음 실행에 다시)
            CORE.LOG.record(RL.ALL, "자료 출처", RL.FAIL, why[:200])
    except Exception as exc:
        CORE.LOG.error(RL.ALL, "자료 출처", exc)
    for sid in (SRC.due_public(CORE.BASE, today) if web else ()):
        try:
            hist = SRC.check_public(CORE.BASE, sid, today)
            CORE.LOG.record(RL.ALL, "자료 출처", RL.WAIT if hist else RL.OK, f"{sid} " + ("글자 바뀜 — 변경이력.csv" if hist else "같음"))
        except Exception as exc:
            CORE.LOG.error(RL.ALL, "자료 출처", exc)


def _wing_files(name: str) -> list:
    """이 계정의 윙 정산 파일(읽을 수 없는 파일은 건너뜀 — 받기 단계가 이미 오류로 기록)."""
    out = []
    for p in sorted(CORE.FILES.glob(f"{glob.escape(SF._token(name, '계정명'))}_*_윙_*.xlsx")):
        try:
            out.append(SF.load_settle_file(p))
        except Exception:  # noqa: BLE001
            continue
    return out


def cmd_view(a, b, args, jobs: list) -> None:
    """화면 보기 + 화면 응답 기록 첫 시험(T-122 · D-340 · D-296) — `--source SV-…` 하나 · 소유자 로그인 한 계정 1회 · 자동 실행에 안 넣음.
    조회 전용 버튼만 · 페이지 안 스크립트 없음 · 칸 이름만 저장(값 없음) — settlement_screen_view."""
    from coupang_analytics import settlement_screen_view as SV
    name = ACCTS.name_of(a)
    spec = SV.SPECS.get(args.source)
    if spec is None:
        CORE.LOG.record(name, "화면 응답", RL.FAIL, f"모르는 출처 {args.source!r} — {', '.join(SV.SPECS)}")
        return
    try:
        rec = SV.capture(b.page, spec)
    except (SV.NeedLive, SV.NotViewOnly) as exc:
        CORE.LOG.record(name, "화면 응답", RL.WAIT, f"{args.source} 확인 필요 — {exc}")
        return
    p = SV.save(CORE.BASE, args.source, a.account_id, rec)
    CORE.LOG.saved(name, p, "화면 응답 칸 목록")
    CORE.LOG.record(name, "화면 응답", RL.OK, f"{args.source} 응답 {len(rec['응답'])}개 칸 목록 저장")


def cmd_probe(a, b, args, jobs: list) -> None:
    """읽기만 확인 — 최근 30일 정산 일정·다운로드 목록 모양. 요청·받기는 하지 않음."""
    name = ACCTS.name_of(a)
    end = date.today()
    for ch, url, path, body, parse in FETCH._SOURCES:
        try:
            SESS.goto(b, url, name)
            evs = parse(SESS.api(b, name, "POST", path, body(end - timedelta(days=30), end)), name)
            rows = FETCH._list_rows(b, ch, [SJ.Job(name, ch, "", "", "", "", "", requested_at=f"{end}T00:00:00")], name)
            CORE.LOG.record(name, "probe", RL.OK, f"정산 일정 {len(evs)}건 · 다운로드 목록 {len(rows)}줄", channel=ch)
        except API.SiteChangedError as exc:
            CORE.LOG.error(name, "probe", exc)
