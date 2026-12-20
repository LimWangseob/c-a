"""정산 받기 — 계정 돌기·남은 일 바퀴(한 바퀴 안의 순서).

settlement_download.py 에서 분리(800줄 상한 D-068 · 행동 불변). 시험이 바꿔 끼우는 대상은 이 모듈의 이름이다(부르는 쪽은 모두 `별칭.이름`).
"""
from __future__ import annotations

import json
import os
import time
from datetime import date
from pathlib import Path

from coupang_analytics import login_pacer as LP  # noqa: E402
from coupang_analytics import settlement_jobs as SJ  # noqa: E402
from coupang_analytics import settlement_retry as TR  # noqa: E402
from coupang_analytics import settlement_runlog as RL  # noqa: E402
from coupang_analytics import settlement_wing_api as API  # noqa: E402

import settlement_dl_core as CORE  # noqa: E402
from settlement_dl_core import (  # noqa: E402
    BlockDetected, SessionSkip, _is_browser_closed, _note_memory_floor, _try_fail, _try_ok, _try_skip)
import settlement_dl_accounts as ACCTS  # noqa: E402
import settlement_dl_session as SESS  # noqa: E402
import settlement_dl_fetch as FETCH  # noqa: E402
from settlement_dl_fetch import _job_item  # noqa: E402
import settlement_dl_collect as COLL  # noqa: E402
import settlement_dl_stats as STATS  # noqa: E402


def _run_both(accts, args) -> int:
    """전 계정 정기 → (중단·멈춤 시각·dry-run 아니면) 전 계정 소급. 반환 = 정기 단계 종료코드."""
    rc = _run_accounts(accts, COLL.cmd_run, args)
    if rc == 0 and not args.dry_run and not FETCH.past_until(args):
        _run_accounts(accts, COLL.cmd_backfill, args)
    return rc


_PHASE = {"cmd_run": "정기", "cmd_backfill": "소급", "_evidence_auto": "증빙", "_rest_run": "남은 일"}   # [메모리] 계정마다 줄의 단계 이름
_PHASE_DATA = {"정기": "정기(정산 일정·요청·받기·검증·광고)", "소급": "소급(판매분석·쿠폰·월자료)", "증빙": "증빙 원본",
               "남은 일": "남은 일(오류 난 단계·생성 대기 받기·못 끝낸 정기·소급)"}
PHASE_DONE: dict[str, set] = {"정기": set(), "소급": set()}   # 이번 회차에 끝낸 계정(D-382 — 남은 일 바퀴 대상 고르기 · 회차마다 비움)


def _phase_item(name: str, phase: str) -> tuple[str, str]:
    """회차 시도표 항목(D-373 — 로그인은 '로그인' 따로). 남은 일 바퀴는 그 계정이 다시 하는 단계(정기 > 소급 > 남은 일)로 세어
    정기·소급 3번이 바퀴 종류와 상관없이 같게(D-382)."""
    if phase == "남은 일":
        phase = next((ph for ph in PHASE_DONE if ph in REST_PLAN.get(name, ())), phase)
    return f"계정 처리({phase})", _PHASE_DATA.get(phase, phase)


def _run_accounts(accts, run, args) -> int:
    jobs = SJ.load_jobs(CORE.JOBS)
    bad = 0
    phase = _PHASE.get(run.__name__, run.__name__)
    for a in accts:
        name = ACCTS.name_of(a)
        item, data = _phase_item(name, phase)
        if FETCH.past_until(args):
            CORE.LOG.record("(전체)", "중단", RL.WAIT, f"멈춤 시각 {args.until} 지남 — 남은 계정은 다음 실행에서 이어감")
            return 0
        why = _try_skip(name, "로그인") or _try_skip(name, item, data)
        if why:                                            # 3번 소진·2차 인증 = 이번 회차 더 시도 안 함(D-373)
            CORE.LOG.record(name, "계정", RL.SKIP, why)
            continue
        CORE.LOG.heartbeat("작동중", f"실행 중: {name}")   # 상태 화면에 '어느 계정 실행 중' 표시(정산일은 로그 줄에)
        CORE.log(f"== {name} {args.command} ==")
        try:
            with SESS.session(a, args.hidden, getattr(args, "until_at", None)) as b:
                run(a, b, args, jobs)
            bad = 0
            _try_ok(name, item, data)
            PHASE_DONE.get(phase, set()).add(name)
        except LP.PaceStop as exc:                         # 로그인 차례(PC 공용 간격·정산 쉼 끝)가 멈춤 시각 뒤 — 안 기다림(D-465)
            CORE.LOG.record("(전체)", "중단", RL.WAIT, f"{exc} — 남은 계정은 다음 실행에서 이어감")
            return 0
        except SessionSkip as exc:
            CORE.LOG.record(name, "계정", RL.SKIP, str(exc))
            if exc.kind:                                   # 로그인 실패(사용 중·비번 없음·잠금은 kind 없음 = 오류 아님)
                _try_fail(name, "로그인", str(exc), kind=exc.kind)
        except BlockDetected as exc:
            bad += 1
            CORE.LOG.error(name, "계정", exc, RL.BLOCK)
            _try_fail(name, item, f"차단 감지: {exc}", data, TR.BLOCK)
        except API.ServerBusy as exc:                     # 쿠팡 서버 일시 오류 = 차단 아님·연속 실패로 안 셈·다음 바퀴
            CORE.LOG.record(name, "계정", RL.WAIT, f"{exc} — 재시도해도 안 됨, 다음 바퀴에 다시")
            _try_fail(name, item, f"서버 일시 오류: {exc}", data)
        except Exception as exc:
            if _is_browser_closed(exc):   # 브라우저 닫힘(예: 00:10 앱 시작 reap)=일시적 → '차단'·연속실패로 안 셈·다음 바퀴 재시도
                CORE.LOG.record(name, "계정", RL.WAIT,
                           f"브라우저가 닫힘(일시적·차단 아님) — 다음 바퀴에 재시도 ({exc.__class__.__name__})")
            else:                                          # 그 계정만 중단(무음 아님·전체 추적은 오류 로그)
                bad += 1
                CORE.LOG.error(name, "계정", exc)
            _try_fail(name, item, f"{exc.__class__.__name__}: {exc}", data)
        CORE._mem(f"{phase} {name} 끝")
        if bad >= 2:
            CORE.LOG.record("(전체)", "중단", RL.BLOCK, "연속 2계정 실패/차단 — 전체 중단(화면 변경·차단 의심, probe 로 확인)")
            return 1
    return 0


WATCH_POLL_SEC = 300             # ①판매수집 진행 중 정지·파일 생성 대기 확인 간격
WATCH_CATCHUP_REST_SEC = 60      # 소급(받을 게 남음) 중 한 바퀴와 다음 바퀴 사이 짧은 쉼
WATCH_PENDING_SEC = 20 * 60      # 쿠팡 파일 생성 대기만 남으면 그 계정만 20분마다 확인(소유자 11-20 '20분으로 해줘' · D-373)
DONE_FILE = CORE.BASE / "로그" / "_완료.json"   # 같은 ①완료 기준 '완료' 기록(중복 실행 방지·D-010)
DONE_FAILS_FILE = CORE.BASE / "로그" / "_완료_실패계정.json"   # 완료 회차의 실패 계정 이름 — 정산서 배치가 건너뜀(D-399)
CYCLE = RL.Totals()                        # watch 한 회차의 바퀴 합계 — 회차 끝 [실행 결과 종합](D-168)
PASS_ACCOUNTS: list = []                   # 마지막 바퀴의 정산 계정 — 자동 증빙 대상 고르기(원장을 다시 읽지 않음 · D-365)


def _sweep_work_count(lg) -> int:
    """이번 한 바퀴에서 실제로 한 일(새 요청·받은 파일·소급) 수."""
    return sum(1 for r in lg.rows if r["단계"] in ("요청", "받기", "소급") and r["결과"] == RL.OK)


def _retry_count() -> int:
    """이번 바퀴에 실패했고 아직 다시 시도할 수 있는 계정·항목 수(D-373) — 0 보다 크면 회차를 끝내지 않음."""
    return CORE.TRIES.retry_now() if CORE.TRIES else 0


def _open_jobs() -> tuple[list, set]:
    """(요청예정·요청됨 작업, 정지 계정ID — 앱 상태 파일 `output/_계정정지.json` D-199 · 읽기만)."""
    from coupang_analytics import account_suspend
    return [j for j in SJ.load_jobs(CORE.JOBS) if j.status in (SJ.ST_PLANNED, SJ.ST_REQUESTED)], account_suspend.suspended_ids()


def _is_suspended(account: str, ids: set) -> bool:
    return any(account.endswith("-" + i) for i in ids)          # 계정명 = '대표자-사업자-계정ID'(display_name)


def _waitable(j, ids: set) -> bool:
    """이번 회차에 아직 받으러 갈 작업인가 — 정지 계정(D-247) · 3번 소진된 파일 · 로그인 안 하는 계정(비밀번호 거부·2차 인증·
    로그인 3번 소진) · 남은 일 바퀴 3번 소진 계정은 뺌(D-373·D-382 — 다시 로그인하지 않으니 기다릴 것도 아님) ·
    요청 안 한 부가세 상세(월자료 '요청예정')도 뺌 — 받기 단계는 요청하지 않고 소급 단계가 회차 계정당 4건(D-170)까지만 요청하므로
    이번 회차에 더 할 수 없음 = 다음 회차(남은 소급 표시 · 실측 output46 11-24 6건·11-25 2건이 회차를 24:00 까지 열어 '완료' 못 함) ·
    요청 뒤 3시간 넘게 쿠팡이 안 만든 부가세 상세('요청됨')도 뺌 = 다음 회차 받기(D-433 · 실측 output49 11-28 8건 17시간 WAIT)."""
    from coupang_analytics import settlement_docs_request as DR
    if (_is_suspended(j.account, ids) or (j.kind == SJ.DOC_KIND and j.status == SJ.ST_PLANNED)
            or DR.is_stalled(j, CORE.datetime.now())):
        return False
    return not (CORE.TRIES and (CORE.TRIES.ended(j.account, *_job_item(j)) or CORE.TRIES.cannot_login(j.account)
                           or CORE.TRIES.ended(j.account, REST_ITEM, _PHASE_DATA["남은 일"])))


def _pending_jobs() -> int:
    """요청예정·요청됨(쿠팡 파일 생성 대기) 작업 수 — 받으러 갈 것만 셈(_waitable · 다음 회차 부가세 상세 요청 뺌 · 받기는 D-215 대로 계속 · D-247 ·
    실측 output (37) hide4u 요청됨 9건이 받기 500 반복으로 회차 '완료'를 막음)."""
    jobs, ids = _open_jobs()
    return sum(1 for j in jobs if _waitable(j, ids))


def _wait_run(a, b, args, jobs: list) -> None:
    """받을 정산 파일이 있는 계정 — 요청예정이 남았으면 요청(새로 요청했을 때만 +90초 · D-382 E) 뒤, 요청됨 파일만 받음."""
    if any(j.account == ACCTS.name_of(a) and j.status == SJ.ST_PLANNED for j in jobs):
        if FETCH.cmd_request(a, b, args, jobs):
            time.sleep(90)
    FETCH.cmd_download(a, b, args, jobs)


REST_ITEM = "계정 처리(남은 일)"            # 남은 일 바퀴 계정 단위 시도 항목(D-373 3번 규칙 그대로)
REST_PLAN: dict[str, set] = {}             # 다음 남은 일 바퀴의 {계정: 단계}(D-382 — 바퀴 끝에 정함 · 회차마다 비움)
REST_STEPS = ("정기", "받기", "광고", "소급", "월자료")   # 한 계정에서 하는 순서(정기 = 받기·광고 포함 · 소급 = 월자료 포함)


REST_STATE_NAME = "_남은일_상태.json"      # 같은 회차 재시작 = 남은 일 계획·끝낸 단계 이어감(D-395 ① · 시도 수 _재시도_상태.json 과 같은 방식)


def _rest_state_path() -> Path:
    return CORE.BASE / "로그" / REST_STATE_NAME


def _save_rest(cycle: str) -> None:
    """회차 첫 바퀴를 마친 뒤 바퀴마다 — 다음 남은 일 계획·끝낸 정기·소급 계정을 회차와 함께 남김(D-395 ① 소유자 11-23 '1번은 정기 1번 유지')."""
    p = _rest_state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps({"회차": cycle, "계획": {n: sorted(s) for n, s in REST_PLAN.items()},
                               "끝낸 단계": {ph: sorted(ns) for ph, ns in PHASE_DONE.items()}}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    os.replace(tmp, p)


def _load_rest(cycle: str) -> bool:
    """같은 회차 기록이 있으면 REST_PLAN·PHASE_DONE 을 채우고 True(첫 바퀴 = 남은 일 바퀴) · 다른 회차·없음 = False(전체 바퀴)."""
    p = _rest_state_path()
    if not p.exists():
        return False
    old = json.loads(p.read_text(encoding="utf-8"))
    if old.get("회차") != cycle:
        return False
    REST_PLAN.update({n: set(s) for n, s in (old.get("계획") or {}).items()})
    for ph, names in (old.get("끝낸 단계") or {}).items():
        PHASE_DONE.setdefault(ph, set()).update(names)
    return True


def _cycle_begin(cycle: str, manual: bool) -> bool:
    """회차 시작 — 바퀴 계정(자동 증빙 대상 D-365)·남은 일 계획·끝낸 단계(D-382)를 비우고, 같은 회차 재시작이면 기록에서 이어 받음
    (D-395 ①). 반환 = 첫 바퀴가 전체 바퀴인가(다른 회차·기록 없음·수동 '정산 시작' D-354 = 전체 바퀴)."""
    PASS_ACCOUNTS.clear()
    REST_PLAN.clear()
    for done in PHASE_DONE.values():
        done.clear()
    if manual or not _load_rest(cycle):
        return True
    CORE.log(f"[자동] 같은 회차({cycle}) 재시작 — 남은 일 바퀴로 이어감(정기 = 회차 첫 바퀴 1번 · 남은 일 {len(REST_PLAN)}계정 · D-395)")
    return False


def _work_left(stopped: bool, work: int, pending: int, retry: int) -> int:
    """다음 행동 판단에 쓸 '새로 한 일' — 중단·남은 일 계획·생성 대기·다시 시도가 모두 없으면 0 = 그 바퀴로 바로 완료
    (D-395 ② 소유자 11-23 '2번은 즉시 종료' — 옛 = 곧/20분 뒤 0계정 바퀴 1번 더)."""
    return work if (stopped or REST_PLAN or pending or retry) else 0


def _retry_step(item: str) -> str:
    """오류 시도 항목 → 다시 할 단계('' = 로그인·계정 처리 — 그 계정의 못 끝낸 단계·전 계획으로)."""
    if item.startswith("받기 "):
        return "받기"
    if item.startswith("월자료 "):
        return "월자료"
    return "광고" if item == "광고비" else ""


def _rest_run(a, b, args, jobs: list) -> None:
    """남은 일 바퀴의 한 계정(D-382) — 계획된 단계만: 정기 = cmd_run 전부 · 받기 = 요청예정 요청 뒤 받기만 · 광고 = 광고비만 ·
    소급 = cmd_backfill 전부 · 월자료 = 월자료만. 정기·소급을 끝내면 그 단계 끝남 표시(옛 '계정 처리' 시도 기록도 지움)."""
    name = ACCTS.name_of(a)
    steps = REST_PLAN.get(name, set())
    if "정기" in steps:
        COLL.cmd_run(a, b, args, jobs)
        _phase_done(name, "정기")
    else:
        if "받기" in steps:
            _wait_run(a, b, args, jobs)
        if "광고" in steps:
            COLL.collect_ads(a, b, args)
    if "소급" in steps:
        COLL.cmd_backfill(a, b, args, jobs)
        _phase_done(name, "소급")
    elif "월자료" in steps:
        COLL.collect_docs(a, b, args, jobs)


def _phase_done(name: str, phase: str) -> None:
    PHASE_DONE[phase].add(name)
    _try_ok(name, f"계정 처리({phase})", _PHASE_DATA[phase])


def _plan_rest(prev: dict, stopped: bool, lg) -> None:
    """바퀴 끝 — 다음 남은 일 바퀴의 {계정: 단계}(D-382 · 소유자 11-23 '1~6 전부 수용'). ① 이번 바퀴에 실패하고 다시 시도 남은
    항목 = 그 단계만(받기·월자료·광고) · 로그인·계정 처리 실패 = 그 계정의 전 계획 ② 정기·소급을 못 끝낸 계정(사용 중·잠금·로그인·
    계정 오류) = 그 단계 전부 ③ 받으러 갈 정산 파일(생성 대기·요청예정) = 받기 ④ 이번 바퀴 소급이 일을 했고 밀린 소급이 남음 = 소급
    (정기는 회차 첫 바퀴 1번만 · D) ⑤ 중단된 바퀴 = 못 간 계정 계획 그대로. 로그인 안 하는 계정(비밀번호 거부·2차 인증·3번 소진)은 뺌."""
    plan: dict[str, set] = {}

    def add(n: str, *steps: str) -> None:
        if steps:
            plan.setdefault(n, set()).update(steps)
    pid = CORE.TRIES.pass_id if CORE.TRIES else ""
    for e in (CORE.TRIES.items.values() if CORE.TRIES else ()):
        if e["결과"] == TR.RETRY and e["바퀴"] == pid:
            n, step = e["계정"], _retry_step(e["항목"])
            add(n, *([step] if step else (s for s in prev.get(n, ()) if n not in PHASE_DONE.get(s, ()))))
    jobs, ids = _open_jobs()
    for j in jobs:
        if _waitable(j, ids):
            add(j.account, "받기")
    for a in PASS_ACCOUNTS:
        n = ACCTS.name_of(a)
        if CORE.TRIES and (CORE.TRIES.cannot_login(n) or CORE.TRIES.ended(n, REST_ITEM, _PHASE_DATA["남은 일"])):
            continue
        add(n, *(ph for ph in PHASE_DONE if n not in PHASE_DONE[ph]
                 and not (CORE.TRIES and CORE.TRIES.ended(n, f"계정 처리({ph})", _PHASE_DATA[ph]))))
    for r in lg.rows:
        n = r["계정"]
        if r["단계"] == "소급" and r["결과"] == RL.OK and any(lg.left.get((n, k), (0, ""))[0] > 0 for k in ("판매분석", "월자료")):
            add(n, "소급")
    if stopped:
        for n, steps in prev.items():
            add(n, *steps)
    names = {ACCTS.name_of(a) for a in PASS_ACCOUNTS}
    REST_PLAN.clear()
    REST_PLAN.update({n: st for n, st in plan.items() if n in names})


def _rest_pass(args) -> tuple[bool, int]:
    """남은 일 바퀴(D-382 — 회차 첫 전체 바퀴 뒤) = 남은 일이 있는 계정만 로그인해 그 단계만(_plan_rest) — 오류 다시 시도·생성 대기
    받기(D-373 대기 바퀴 포함)·못 끝낸 정기·소급·밀린 소급. 남은 일 없는 계정 = 로그인 0 · 새 파일이 있으면 바퀴 끝 집계.
    반환 = _one_pass 와 같은 (중단됐나, 새로 한 일 수)."""
    CORE.LOG = RL.RunLog(CORE.BASE)
    if CORE.TRIES:
        CORE.TRIES.begin_pass(CORE.LOG.run_id)
    args.end = date.today()
    if not PASS_ACCOUNTS:                    # 같은 회차 재시작 첫 바퀴(D-395 ①) — 계정 목록만 다시 읽음(정기는 다시 안 함)
        PASS_ACCOUNTS[:] = ACCTS.load_accounts(set())
    prev = {n: set(st) for n, st in REST_PLAN.items()}
    accts = [a for a in PASS_ACCOUNTS if prev.get(ACCTS.name_of(a))]
    CORE.LOG.accounts = [ACCTS.name_of(a) for a in accts]
    todo = " · ".join(f"{ACCTS.name_of(a)}({'·'.join(s for s in REST_STEPS if s in prev[ACCTS.name_of(a)])})" for a in accts)
    CORE.log(f"실행 {CORE.LOG.run_id} · 자동 · 남은 일만 · {len(accts)}계정(나머지 계정 로그인 안 함)" + (f" · {todo}" if todo else ""))
    rc, work = 0, 0
    try:
        rc = _run_accounts(accts, _rest_run, args)
        work = _sweep_work_count(CORE.LOG)
        if CORE.LOG.files:
            STATS._stats_in_child()                # 새 파일이 있으면 바퀴 끝 집계(전체 바퀴와 같은 별도 프로세스)
    except Exception as exc:                 # 그 바퀴만 실패 기록(다음 판단은 진전 없음으로)
        CORE.LOG.error("(전체)", "자동실행", exc)
        return False, 0
    finally:
        CYCLE.add(CORE.LOG)
        _plan_rest(prev, rc == 1, CORE.LOG)
    CORE.LOG.summary(pending=_pending_jobs(), suspended=_suspended_pending())
    return rc == 1, work


def _next_rest(action: str, waiting: bool, stopped: bool, work: int, pending: int, retry: int) -> tuple[bool, int]:
    """(생성 대기만 남았나, 다음 바퀴까지 쉼 초) — 생성 대기만 남으면(새로 한 일·다시 시도할 오류·중단 없음) 그 회차는 20분마다 ·
    그 뒤 오류 다시 시도·연속 실패 중단 = 5분(지금 간격 그대로) · 그 밖 = 지금 그대로(곧 1분 · 잠시 뒤 5분). 바퀴 종류는 cmd_watch
    (회차 첫 바퀴·전체 바퀴 중단 = 전체 · 그 밖 = 남은 일 바퀴 D-382)."""
    waiting = waiting or (action == "later" and not (stopped or work or retry) and pending > 0)
    if waiting:
        return True, WATCH_POLL_SEC if (retry or stopped) else WATCH_PENDING_SEC
    return False, WATCH_CATCHUP_REST_SEC if action == "again" else WATCH_POLL_SEC


def _suspended_pending() -> dict[str, int]:
    """정지 계정의 요청예정·요청됨 작업 수 {계정: 건수} — [실행 결과 종합] '정지 계정 대기 — 확인 필요'(D-247)."""
    jobs, ids = _open_jobs()
    out: dict[str, int] = {}
    for j in jobs:
        if _is_suspended(j.account, ids):
            out[j.account] = out.get(j.account, 0) + 1
    return out


def _watch_failures() -> dict[str, str]:
    """완료 문구·상태의 '확인 필요' 계정 = 이번 바퀴 실패로 끝난 계정 + 회차에 더 시도 안 하는 계정(3번 소진·2차 인증 D-373)
    + 정지 계정 받기 대기(D-247 — 완료·실패 확인)."""
    return {**CORE.LOG.unresolved_failures(), **(CORE.TRIES.given_up() if CORE.TRIES else {}),
            **{a: "정지 계정 받기 대기" for a in _suspended_pending()}}


def _one_pass(args) -> tuple[bool, int]:
    """한 바퀴(전 계정) → (중단됐나, 새로 한 일 수). 예기치 못한 예외는 기록하고 '한 일 0'으로."""
    CORE.LOG = RL.RunLog(CORE.BASE)
    if CORE.TRIES:
        CORE.TRIES.begin_pass(CORE.LOG.run_id)          # 한 번의 시도 = 바퀴 1번(D-373 ①)
    args.end = date.today()
    CORE.log(f"실행 {CORE.LOG.run_id} · 자동 · 정산 수집 · 기간 {args.start}~{args.end}")
    CORE.LOG.heartbeat("작동중", f"정산 수집 · 기간 {args.start}~{args.end}")
    CORE._mem("바퀴 시작")
    try:
        accts = ACCTS.load_accounts(set())
    except SystemExit as exc:                # 계정 구성 실패(원장 오래됨·링크 오류 등) = 이 회차 정산 중단 — 상태 카드에 이유
        reason = f"❌ {exc}"
        CORE.log(f"[자동] {reason}")
        CORE.LOG.heartbeat("종료", reason)
        raise
    CORE.LOG.accounts = [ACCTS.name_of(a) for a in accts]
    PASS_ACCOUNTS[:] = accts
    try:
        rc = _run_both(accts, args)
        work = _sweep_work_count(CORE.LOG)
        CORE._mem("집계 전")
        STATS._stats_in_child()                    # 바퀴 끝 집계 = 별도 짧은 프로세스(T-113 (나) — 1.37GB·남는 0.9GB 를 이 프로세스에 안 남김)
    except Exception as exc:                 # 그 바퀴만 실패 기록(다음 판단은 진전 없음으로)
        CORE.LOG.error("(전체)", "자동실행", exc)
        return False, 0
    finally:
        try:
            COLL._backlog_left(accts, args)       # 남은 소급 = 전 계정 저장 자료로 다시 셈(T-46 ⑤)
        except MemoryError as exc:           # T-113 (다) 11-18 06:53 — finally 에서 새면 처리 안 된 예외 창·자기 종료 실패
            _note_memory_floor("남은 소급 계산", exc)
        CYCLE.add(CORE.LOG)                       # 회차 [실행 결과 종합] 재료(D-168)
        _plan_rest({}, False, CORE.LOG)           # 다음 남은 일 바퀴 계획(D-382 · 전체 바퀴 중단이면 cmd_watch 가 다시 전체)
    CORE.LOG.summary(pending=_pending_jobs(), suspended=_suspended_pending())
    return rc == 1, work
