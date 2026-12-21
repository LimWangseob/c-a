"""정산 받기 — 정산 일정 읽기·파일 요청·받기(request·download·run·backfill).

settlement_download.py 에서 분리(800줄 상한 D-068 · 행동 불변). 시험이 바꿔 끼우는 대상은 이 모듈의 이름이다(부르는 쪽은 모두 `별칭.이름`).
"""
from __future__ import annotations

import html
import json
import os
import random
import re
import shutil
import time
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit

from coupang_analytics import daily_snapshot  # noqa: E402
from coupang_analytics import settlement_files as SF  # noqa: E402
from coupang_analytics import settlement_forecast as FC  # noqa: E402
from coupang_analytics import settlement_jobs as SJ  # noqa: E402
from coupang_analytics import settlement_runlog as RL  # noqa: E402
from coupang_analytics import settlement_store as STORE  # noqa: E402
from coupang_analytics import settlement_wing_api as API  # noqa: E402

import settlement_dl_core as CORE  # noqa: E402
from settlement_dl_core import (  # noqa: E402
    BlockDetected, GAP_SEC, LOOKUP_GAP_SEC, _try_fail, _try_ok, _try_skip)
import settlement_dl_accounts as ACCTS  # noqa: E402
import settlement_dl_session as SESS  # noqa: E402


# ── 정산 일정 조회 ────────────────────────────────────────────────
_SOURCES = (("윙", API.WING_URL, API.WING_EVENTS, API.wing_events_body, API.wing_events),
            ("로켓그로스", API.RG_URL, API.RG_EVENTS, API.rg_events_body, API.rg_events))


def read_events(b, name: str, start: date, end: date, amounts_from: date | None = None) -> list:
    """지급일 기준 달 단위로 윙·로켓그로스 정산 일정 조회. 조회 구간마다 처리기록을 남긴다(날짜별 정상/비정상 분석).
    amounts_from 이 start 보다 이르면 그때부터 지급 내역(금액)만 더 기록 — 돌려주는 정산 일정(받을 파일 계획)은 start 부터."""
    found: list = []
    for ch, url, path, body, parse in _SOURCES:
        if CORE.CHANNELS and ch not in CORE.CHANNELS:
            continue
        SESS.goto(b, url, name)
        raw: list = []
        for k, (ws, we) in enumerate(API.month_windows(min(start, amounts_from or start), end)):
            if k:
                time.sleep(random.uniform(*LOOKUP_GAP_SEC))
            resp = SESS.api(b, name, "POST", path, body(ws, we))
            raw.append((ws, we, resp))
            evs = [e for e in parse(resp, name) if ws <= e.settle_date <= we]   # 로켓그로스 끝 경계 하루 여유분 제외
            _save_amounts(name, ch, resp)
            costs = sum(len(e.reports) for e in evs)
            CORE.LOG.record(name, "조회", RL.OK, f"정산 일정 {len(evs)}건" + (f"·비용 리포트 {costs}건" if costs else ""),
                       channel=ch, period=f"{ws}~{we}")
            for n in API.unmapped_costs(resp):
                CORE.LOG.record(name, "조회", RL.WAIT, f"받을 리포트 미확인 비용 — {n}", channel=ch)
            for n in API.unsupported_cycles(resp):
                CORE.LOG.record(name, "조회", RL.WAIT, f"확인 필요 — 받기 방법 미확인 정산주기 {n} · 그 줄만 건너뜀", channel=ch)
            found += [e for e in evs if e.settle_date >= start]
        ahead = _read_forecast(b, name, ch, path, body, end) or []
        if ch == "로켓그로스":
            found += _rg_extra_events(name, raw, ahead, found, start, end, min(start, amounts_from or start))
    return found


RG_RAW_DIRNAME = STORE.RG_RAW_DIRNAME                   # output/정산/정산현황_원문/{계정}/{날짜}.json.gz (D-164 원인 확인용)
INVENTORY = Path("output") / daily_snapshot.INVENTORY_DIRNAME  # ① 재고현황 원문(계정ID별) — 로켓그로스 업체코드 셋째 근거(D-214 ⓐ)
RG_RAW_DAYS = 70                                        # 원문으로 남길 지난 조회 구간(최근 70일과 겹치는 달) — 예정 줄이 지난 줄이 되는 범위


def _rg_extra_events(name: str, raw: list, ahead: list, events: list, start: date, end: date, since: date) -> list:
    """로켓그로스 빠진 비용 리포트 일정(D-164): 정산 줄 없는 주 물류비 + 지급 내역엔 있는데 조회 일정엔 없는 줄(0원 줄·조사 *2).
    받을 파일 계획(jobs)에 들어가 같은 주·리포트는 한 번만 요청된다. 원인 확인용 응답 원문은 하루 1번 남김."""
    from coupang_analytics import daily_snapshot
    tok = SF._token(name, "계정명")
    reports = [r for _ws, _we, resp in raw for r in resp.get("settlementStatusReports") or []]
    if not daily_snapshot.has_day(CORE.BASE, RG_RAW_DIRNAME, tok):
        try:
            cut = end - timedelta(days=RG_RAW_DAYS)
            daily_snapshot.save(CORE.BASE, RG_RAW_DIRNAME, tok, {
                "조회": [{"기간": [ws.isoformat(), we.isoformat()], "응답": resp} for ws, we, resp in raw if we >= cut],
                "예정": [{"기간": [ws.isoformat(), we.isoformat()], "응답": resp} for ws, we, resp in ahead]})
        except OSError as exc:                            # 원인 확인용 — 저장 실패해도 정산은 계속(로그로 명시)
            CORE.LOG.record(name, "조회", RL.WAIT, f"정산현황 원문 저장 실패(진행) — {exc}", channel="로켓그로스")
    p = CORE.AMOUNTS / f"{tok}_로켓그로스.json"
    rows = [r for r in (json.loads(p.read_text(encoding="utf-8")) if p.exists() else []) if r["정산일"] <= end.isoformat()]
    miss = API.missing_week_events(reports, name, since)
    extra = [e for e in miss + API.unlisted_row_events(rows, events, reports, name) if e.settle_date >= start]
    if extra:
        n_miss = sum(e.kind == SJ.MISSING_KIND for e in extra)
        CORE.LOG.record(name, "조회", RL.OK, f"빠진 비용 리포트 일정 {len(extra)}건(정산 줄 없는 주 {n_miss}·조회에 없는 지급 줄 "
                   f"{len(extra) - n_miss}) — 받을 파일 계획에 넣음(이미 받은 주는 다시 요청 안 함)", channel="로켓그로스")
    return extra


def _read_forecast(b, name: str, ch: str, path: str, body, end: date) -> list:
    """오늘 뒤 AHEAD_DAYS 까지 정산현황 조회 → 쿠팡이 미리 만든 정산 줄을 예정 기록에만(D-078). 받을 파일 계획엔 안 씀.
    쿠팡이 미래 날짜를 거부하는 등 실패해도 그 계정 정산은 계속(차단 신호만 그대로 올림). 반환 = 받은 [(시작, 끝, 응답)]."""
    got: list = []
    for ws, we in API.month_windows(end + timedelta(days=1), end + timedelta(days=FC.AHEAD_DAYS)):
        time.sleep(random.uniform(*LOOKUP_GAP_SEC))
        try:
            resp = SESS.api(b, name, "POST", path, body(ws, we))
        except (API.SiteChangedError, API.ServerBusy) as exc:
            CORE.LOG.record(name, "조회", RL.WAIT, f"정산 예정 조회 실패(진행) — {str(exc)[:120]}", channel=ch, period=f"{ws}~{we}")
            continue
        _save_amounts(name, ch, resp)
        got.append((ws, we, resp))
        CORE.LOG.record(name, "조회", RL.OK, "정산 예정(쿠팡 미리 계산) 조회", channel=ch, period=f"{ws}~{we}")
    return got


def _save_amounts(name: str, ch: str, resp: dict) -> None:
    """정산일 지난 줄 = 지급 내역 · 오늘 뒤 줄 = 예정 기록(수집일별·D-078)."""
    past, future = FC.split_future(API.amount_rows(resp, ch), date.today())
    STORE.save_amounts(name, ch, past)
    FC.record(STORE.FORECAST, SF._token(name, "계정명"), ch, future, date.today())


def past_until(args) -> bool:
    """멈춤 시각이 지났으면 True. watch=주기 끝 시각(until_at), 직접 실행=--until HH:MM(오늘 그 시각).
    앱 00:10 무인 실행과 같은 계정 프로필이 겹치지 않게."""
    if getattr(args, "until_at", None):
        return CORE.datetime.now() >= args.until_at
    if not getattr(args, "until", ""):
        return False
    hh, mm = (int(x) for x in args.until.split(":"))
    return CORE.datetime.now() >= CORE.datetime.now().replace(hour=hh, minute=mm, second=0, microsecond=0)


def _job_fields(j) -> dict:
    return {"channel": j.channel, "kind": f"{j.kind}·{j.report}", "settle_date": j.settle_date,
            "period": f"{j.period_start}~{j.period_end}"}


def _job_item(j) -> tuple[str, str]:
    """정산 파일 하나의 (시도 항목, 데이터) — 회차 시도표·오류 로그(D-373)."""
    return f"받기 {j.channel} {j.kind}·{j.report}", f"정산일 {j.settle_date} · 기간 {j.period_start}~{j.period_end}"


# ── 명령 ──────────────────────────────────────────────────────────
def _request_one(b, j, name: str) -> str:
    if j.channel == "윙":
        return API.wing_request_id(SESS.api(b, name, "POST", API.WING_REQUEST, API.wing_request_body(j)))
    return API.rg_request_id(SESS.api(b, name, "POST", API.RG_REQUEST, API.rg_request_body(j, int(time.time() * 1000))))


def cmd_request(a, b, args, jobs: list, every: int = 0, between=None) -> int:
    """정산 일정 조회 → 이번 기간 파일 요청(요청 사이 GAP_SEC). 반환 = 이번에 새로 요청한 수(0 = 생성 대기 90초 안 기다림 · D-382 E).
    every·between = 요청 every 건마다 between()(증빙 = 20건마다 받기 D-383 E3 — 멈춤 시각에 걸려도 받은 파일이 남게)."""
    name = ACCTS.name_of(a)
    events = read_events(b, name, args.start, args.end, amounts_from=CORE.AMOUNTS_FROM)
    if CORE.REUSE_FROM is not None:                            # 셀독전환자(D-187) — 원장 정산 기록에 있는 파일은 요청 상한 전에 복사
        _reuse_main(a, name, events, jobs)
    if CORE.JOBS == CORE.EVIDENCE_JOBS and CORE.ORIGINALS is not None:   # 증빙(D-383 E1·E2) — 원본이 이미 있으면 요청 안 함
        _reuse_originals(name, events, jobs)
    picked = [j for j in SJ.plan_requests(events, jobs, today=date.today(), now=CORE.datetime.now(),
                                          per_account_cap=args.cap)
              if j.account == name and args.start.isoformat() <= j.settle_date <= args.end.isoformat()]   # 이번 기간만
    for j in jobs:
        if j.account == name and j.status == SJ.ST_SKIPPED:
            CORE.LOG.record(name, "요청", RL.SKIP, j.note, **_job_fields(j))
    SJ.save_jobs(CORE.JOBS, jobs)
    CORE.log(f"  요청 대상 {len(picked)}건(상한 {args.cap})" + (" — 미리보기, 요청 안 함" if args.dry_run else ""))
    asked = 0
    for k, j in enumerate(picked):
        if args.dry_run:
            CORE.LOG.record(name, "요청", RL.SKIP, "미리보기(--dry-run)", **_job_fields(j))
            continue
        if k:
            time.sleep(random.uniform(*GAP_SEC))
        if past_until(args):
            CORE.LOG.record(name, "요청", RL.WAIT, f"멈춤 시각 {args.until} 지남 — 남은 요청은 다음 실행에서 이어감",
                       **_job_fields(j))
            break
        try:
            rid = _request_one(b, j, name)
        except API.RequestThrottled as exc:
            CORE.LOG.record(name, "요청", RL.WAIT, f"{exc} — 이 계정 요청은 다음 실행에서 이어감", **_job_fields(j))
            break
        except API.SiteChangedError as exc:
            CORE.LOG.error(name, "요청", exc, **_job_fields(j))
            raise
        SJ.mark_requested(j, CORE.datetime.now(), rid)
        SJ.save_jobs(CORE.JOBS, jobs)
        CORE.LOG.record(name, "요청", RL.OK, f"다운로드 요청함(요청번호 {rid})", **_job_fields(j))
        asked += 1
        if every and between and asked % every == 0 and k < len(picked) - 1:
            between()
    return asked


def _reuse_originals(name: str, events: list, jobs: list) -> None:
    """D-383 E1·E2 증빙: 받을 정산 파일의 쿠팡 원본이 PC 에 이미 있으면 요청하지 않음 — 증빙 원본 폴더에 있음(정기 받기가 같이
    저장 E2) = 받음 표시만 · 로켓그로스 비용 리포트 = 정기 받기가 원본 바이트 그대로 보관(_keep_cost) → 증빙 원본 폴더로 복사."""
    for j in SJ.plan_requests(events, jobs, today=date.today(), now=CORE.datetime.now(), per_account_cap=10 ** 9):
        if j.account != name or j.kind == SJ.DOC_KIND:
            continue
        fname = SF.settle_file_name(name, date.fromisoformat(j.settle_date), j.channel, j.kind, j.report,
                                    date.fromisoformat(j.period_start), date.fromisoformat(j.period_end))
        cost = j.channel == "로켓그로스" and j.report != "판매수수료"
        dst = CORE.ORIGINALS / fname
        if dst.exists():
            how = "증빙 원본 이미 있음(정기 받기 때 저장) — 요청 안 함"
        elif cost and (CORE.COSTS / fname).exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(CORE.COSTS / fname, dst)
            how = "정기 받기의 비용 리포트(쿠팡 원본 그대로) 복사 — 요청 안 함"
            CORE.LOG.saved(name, dst, "증빙용 원본(정기 비용 리포트 복사)")
        else:
            continue
        j.status, j.file = SJ.ST_DONE, f"비용/{fname}" if cost else fname
        CORE.LOG.record(name, "받기", RL.OK, how, **_job_fields(j))


def _reuse_main(a, name: str, events: list, jobs: list) -> None:
    """D-187 셀독전환자: 받을 파일이 원장 정산 기록(REUSE_FROM)에 이미 있으면 요청하지 않고 복사(같은 계정 두 번 요청 방지).
    같은 계정 판단 = transfer_settle.find_reusable(이름 끝 계정ID + 대표자명·사업자명)."""
    from coupang_analytics import transfer_settle as TS
    for j in SJ.plan_requests(events, jobs, today=date.today(), now=CORE.datetime.now(), per_account_cap=10 ** 9):
        if j.account != name or j.kind == SJ.DOC_KIND:
            continue
        fname = SF.settle_file_name(name, date.fromisoformat(j.settle_date), j.channel, j.kind, j.report,
                                    date.fromisoformat(j.period_start), date.fromisoformat(j.period_end))
        cost = j.channel == "로켓그로스" and j.report != "판매수수료"
        src = TS.find_reusable(CORE.REUSE_FROM / "비용" if cost else CORE.REUSE_FROM, a.account_id, a.names, fname)
        if src is None:
            continue
        dst = (CORE.COSTS if cost else CORE.FILES) / fname
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        j.status, j.file = SJ.ST_DONE, f"비용/{fname}" if cost else fname
        CORE.LOG.saved(name, dst, "원장 정산 기록에서 복사")
        CORE.LOG.record(name, "받기", RL.OK, f"원장 정산 기록에 같은 파일 — 요청 안 하고 복사({src.name})", **_job_fields(j))


def _get_bytes(b, url: str, text_ok: bool = False) -> bytes:
    r = b.context.request.get(url, timeout=120000)
    body = r.body()
    is_text = text_ok and "text/csv" in (r.headers.get("content-type") or "")   # 큰 광고 보고서(AD.report_xlsx 가 엑셀로 바꿈)
    if r.status != 200 or (body[:2] != b"PK" and not is_text):                # xlsx = zip
        u = urlsplit(url)
        raise API.SiteChangedError(f"파일 받기 실패: {r.status} {r.headers.get('content-type')} · 주소 {u.netloc}{u.path[:100]}"
                                   f" · {_fail_text(body)}")
    return body


def web_tools() -> SimpleNamespace:
    """광고센터·증빙 화면 단계(settlement_evidence_web 의 T)에 넘기는 도구 묶음 — 받기 모듈을 나눈 뒤 이름이 여러 모듈에 있어
    한 모듈을 통째로 넘기면 빠짐(R280 · 광고비 51계정 AttributeError 12-21). BASE = 부를 때 값(셀독전환은 저장 폴더가 다름)."""
    return SimpleNamespace(goto=SESS.goto, api=SESS.api, log=CORE.log, _get_bytes=_get_bytes, BASE=CORE.BASE, GAP_SEC=GAP_SEC)


def _fail_text(body: bytes) -> str:
    """받기 실패 응답 → 오류 화면 제목·본문 글자 앞 300자(스크립트·스타일 뺌) — 원인 판정 근거(D-191 · 옛 기록 = 앞 60바이트)."""
    t = body[:200000].decode("utf-8", "replace")
    title = re.search(r"<title[^>]*>(.*?)</title>", t, re.S | re.I)
    text = re.sub(r"<(script|style|title)[^>]*>.*?</\1>", " ", t, flags=re.S | re.I)
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text)).replace("\xa0", " ")).strip()
    return f"제목 '{(title.group(1).strip() if title else '')[:80]}' · 본문 '{text[:300]}'"


def _fetch_one(b, j, row, name: str) -> None:
    try:
        if j.channel == "윙":
            data = _get_bytes(b, row.handle)
        else:
            url = SESS.api(b, name, "POST", API.RG_GET, {"requestTime": row.handle, "locale": "ko"}).get("url")
            if not url:
                raise API.SiteChangedError("로켓그로스 받기 응답에 url 없음")
            data = _get_bytes(b, url)
    except API.SiteChangedError as exc:                    # D-191: 목록 줄(상태·생성 시각)도 함께 — 같은 줄 반복 실패 판정용
        raise API.SiteChangedError(f"목록 줄 상태 {row.status} · 생성 {row.requested_at:%m-%d %H:%M} · {exc}") from exc  # 처리기록 200자 안
    if j.kind == SJ.DOC_KIND:                              # 요청형 월자료(부가세 상세 — D-171 N8): 판정·저장·화면 월 합계 대조
        from coupang_analytics import settlement_docs_request as DR
        tok = SF._token(name, "계정명")
        ok, msg = DR.keep(data, j, CORE.VERIFY / "월자료" / tok, CORE.VERIFY / f"{tok}.json")
        CORE.LOG.saved(name, CORE.VERIFY / j.file, j.report)
        CORE.LOG.record(name, "받기", RL.OK if ok else RL.FAIL, msg, **_job_fields(j))
        return
    fname = SF.settle_file_name(name, date.fromisoformat(j.settle_date), j.channel, j.kind, j.report,
                                date.fromisoformat(j.period_start), date.fromisoformat(j.period_end))
    raw = CORE.BASE / "_받는중" / fname
    raw.parent.mkdir(parents=True, exist_ok=True)
    raw.write_bytes(data)
    orig = _originals_dir(name)
    if orig is not None:                                   # 증빙용 원본(구매자명 포함·받은 그대로) — 아래 처리와 별개
        orig.mkdir(parents=True, exist_ok=True)
        (orig / fname).write_bytes(data)
        CORE.LOG.saved(name, orig / fname, "증빙용 원본")
    if j.channel == "로켓그로스" and j.report != "판매수수료":
        _keep_cost(raw, j, name, fname)
        return
    SF.scrub_pii(raw, CORE.FILES / fname)                       # 구매자명 지운 사본만 보관
    raw.unlink()
    f = SF.load_settle_file(CORE.FILES / fname)                 # 내용 확인(로켓그로스 기간 대조 포함)
    j.status, j.file = SJ.ST_DONE, fname
    CORE.LOG.saved(name, CORE.FILES / fname, "정산 파일")
    CORE.LOG.record(name, "받기", RL.OK, f"{fname} · 줄 {len(f.rows)} · 정산합 {f.settle_total:,} · 검산경고 "
               f"{len(f.warnings)}", **_job_fields(j))


def _originals_dir(name: str) -> Path | None:
    """받은 쿠팡 원본을 그대로 둘 폴더 — 증빙·--originals = 그 폴더 · 정기 받기(원장 계정) = 그 계정 자동 증빙 원본 폴더(D-383 E2 ·
    소유자 11-23 '매일 받는 자료에는 당연히 추가해서 받아야 함' — 그 뒤 증빙이 같은 파일을 다시 요청 안 함) · 셀독전환자 = 없음."""
    if CORE.ORIGINALS is not None:
        return CORE.ORIGINALS
    if CORE.REUSE_FROM is not None:
        return None
    from coupang_analytics import settlement_evidence as EV
    return EV.account_folder(Path(CORE.BASE) / CORE.EVIDENCE_DIR.name, name) / EV.ORIG   # 운용 = EVIDENCE_DIR(자동 증빙과 같은 곳)


def _keep_cost(raw: Path, j, name: str, fname: str) -> None:
    """비용 리포트: 개인정보 칸 없음 확인 → 시트별 최종비용 읽기(기간 대조) → 비용 폴더로 옮김."""
    sheets = SF.read_sheets(raw)
    SF.assert_no_pii(sheets)
    totals = SF.rg_cost_totals(sheets, date.fromisoformat(j.period_end))
    CORE.COSTS.mkdir(parents=True, exist_ok=True)
    daily_snapshot.keep_before_overwrite(CORE.COSTS / fname)   # 자동 다시 받기(D-339)로 같은 이름을 덮어쓸 때 옛 값(D-335)
    os.replace(raw, CORE.COSTS / fname)
    j.status, j.file = SJ.ST_DONE, f"비용/{fname}"
    CORE.LOG.saved(name, CORE.COSTS / fname, "비용 리포트")
    CORE.LOG.record(name, "받기", RL.OK, f"{fname} · " + " · ".join(f"{k} {v:,}" for k, v in totals.items()),
               **_job_fields(j))
    if j.report == "리뷰 이벤트 비용":                     # 리포트 합 ↔ 그 정산 줄 차감액(D-183) — 다르면 확인 필요(파일은 받음)
        p = CORE.AMOUNTS / f"{SF._token(name, '계정명')}_로켓그로스.json"
        gap = SF.review_gap(sum(totals.values()), json.loads(p.read_text(encoding="utf-8")) if p.exists() else [],
                            j.settle_date, j.period_start, j.period_end)
        if gap:
            CORE.LOG.record(name, "받기", RL.WAIT, gap, **_job_fields(j))


def _list_rows(b, ch: str, want: list, name: str) -> list:
    if ch == "윙":
        SESS.goto(b, API.WING_URL, name)
        return API.wing_list_rows(SESS.api(b, name, "GET", API.WING_LIST))
    SESS.goto(b, API.RG_URL, name)
    since = min(CORE.datetime.fromisoformat(j.requested_at) for j in want) - timedelta(minutes=5)
    return API.rg_list_rows(SESS.api(b, name, "POST", API.RG_LIST, API.rg_list_body(since, CORE.datetime.now())))


def cmd_download(a, b, args, jobs: list) -> None:
    name = ACCTS.name_of(a)
    mine = [j for j in jobs if j.account == name]
    for ch in ("윙", "로켓그로스"):
        want = [j for j in mine if j.channel == ch and j.status == SJ.ST_REQUESTED and not _try_skip(name, *_job_item(j))]
        if not want or (CORE.CHANNELS and ch not in CORE.CHANNELS):
            continue
        pairs, notes = SJ.match_downloads(_list_rows(b, ch, want, name), want)
        for n in notes:
            CORE.LOG.record(name, "받기", RL.WAIT, n, channel=ch)
        for k, (j, row) in enumerate(pairs):
            if k:
                time.sleep(random.uniform(*LOOKUP_GAP_SEC))
            item, data = _job_item(j)
            try:
                _fetch_one(b, j, row, name)
                _try_ok(name, item, data)
            except BlockDetected:
                raise
            except API.ServerBusy as exc:                 # 서버 일시 오류 = 그 파일만 다음 바퀴에(차단·실패 아님)
                CORE.LOG.record(name, "받기", RL.WAIT, f"{exc} — 다음 바퀴에 다시", **_job_fields(j))
                _try_fail(name, item, f"서버 일시 오류: {exc}", data)
            except Exception as exc:                       # 그 파일만 실패 기록 후 다음 파일(무음 아님)
                CORE.LOG.error(name, "받기", exc, **_job_fields(j))
                _try_fail(name, item, f"{exc.__class__.__name__}: {exc}", data)
            SJ.save_jobs(CORE.JOBS, jobs)
