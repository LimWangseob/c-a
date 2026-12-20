"""정산 받기 — watch(①판매수집 뒤 회차 · 바퀴 사이 쉼 · 완료 기록).

settlement_download.py 에서 분리(800줄 상한 D-068 · 행동 불변). 시험이 바꿔 끼우는 대상은 이 모듈의 이름이다(부르는 쪽은 모두 `별칭.이름`).
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from datetime import date, timedelta
from pathlib import Path

from coupang_analytics import settlement_retry as TR  # noqa: E402
from coupang_analytics import settlement_runlog as RL  # noqa: E402

import settlement_dl_core as CORE  # noqa: E402
from settlement_dl_core import _commit_text, _note_memory_floor  # noqa: E402
import settlement_dl_accounts as ACCTS  # noqa: E402
from settlement_dl_accounts import LedgerSyncError, _shopmine_rows  # noqa: E402
import settlement_dl_collect as COLL  # noqa: E402
from settlement_dl_evidence import _evidence_auto  # noqa: E402
import settlement_dl_rounds as ROUND  # noqa: E402
from settlement_dl_rounds import (  # noqa: E402
    WATCH_PENDING_SEC, WATCH_POLL_SEC, _cycle_begin, _next_rest, _save_rest, _work_left)


def _memory_floor_exit(exc: BaseException) -> int:
    """처리 안 된 MemoryError — 창 없는 exe 의 '처리 안 된 예외' 창이 떠 프로세스가 남지 않게(11-18 07:00 이후 창 남음)
    처리기록·_현재상태.txt 에 남기고 종료코드 3. 기록조차 못 쓰면(바닥) 종료코드 3 과 멈춘 '갱신' 시각이 흔적."""
    if CORE.LOG is None:
        return 3
    try:
        _note_memory_floor("정산 종료", exc)
        CORE.LOG.heartbeat("종료", f"❌ 메모리 부족(MemoryError)으로 정산 종료 — 다음 회차에서 이어 받음 · 처리기록 {CORE.LOG.csv.name}")
    except (MemoryError, OSError):
        pass                                 # 더 쓸 곳이 없음 — 종료코드 3 으로 끝냄(창으로 멈춰 있지 않게)
    return 3


def _evidence_targets_auto(now: CORE.datetime, start: date) -> list:
    """자동 증빙 대상 = 이번 회차 정산 계정 중 증빙이 남았거나 새 달이 된 계정(로그인 전에 고름 — 끝난 계정은 로그인 안 함).
    결과 기록이 깨진 계정은 그 계정만 오류로 남기고 뺌(무음 아님).
    순서 = 증빙을 한 번도 시도 안 한 계정 먼저(회차 순서 그대로) → 마지막 시도(`_수집결과.json` 시각)가 오래된 계정 순 —
    매 회차 같은 실패 계정부터 다시 돌아 뒤 계정이 며칠씩 차례가 안 오던 결함(T-195 · output48 11-25~27)."""
    from coupang_analytics import settlement_evidence as EV
    out = []
    for a in ROUND.PASS_ACCOUNTS:
        try:
            folder = EV.account_folder(CORE.EVIDENCE_DIR, ACCTS.name_of(a))
            if EV.renewal(folder, now, start)[0]:
                out.append((EV.last_tried(folder) or CORE.datetime.min, a))
        except (OSError, ValueError, KeyError) as exc:
            CORE.LOG.error(ACCTS.name_of(a), "증빙 대상 확인", exc)
    return [a for _t, a in sorted(out, key=lambda t: t[0])]            # 같은 시각(처음 계정) = 회차 순서 그대로(안정 정렬)


def _evidence_sweep(args, action: str) -> None:
    """D-363·D-365 ① — 회차 정산이 끝난(완료·미완료) 뒤 남은 시간에만 증빙. 회차 끝 40분 전부터 새 계정·새 단계 안 함(③ ·
    args.until_at 을 그동안만 앞당김) · 남은 것은 다음 회차. 증빙 결과는 정산 완료 판정·_완료.json 을 바꾸지 않음(종합에만 줄)."""
    from coupang_analytics import settlement_evidence as EV
    if action != "done" or not ROUND.PASS_ACCOUNTS:
        return
    stop = EV.stop_at(args.until_at)
    gap = int(EV.STOP_BEFORE.total_seconds() // 60)
    if CORE.datetime.now() >= stop:
        CORE.log(f"[자동] 증빙 — 회차 끝 {gap}분 전({stop:%m-%d %H:%M}) 지남 — 다음 회차에 이어서(D-365)")
        return
    targets = _evidence_targets_auto(CORE.datetime.now(), args.start)
    if not targets:
        CORE.log("[자동] 증빙 — 받을 계정 없음(모두 이번 달 완료)")
        return
    keep = (args.until, args.until_at)
    CORE.LOG = RL.RunLog(CORE.BASE)
    if CORE.TRIES:
        CORE.TRIES.begin_pass(CORE.LOG.run_id)
    CORE.LOG.accounts = [ACCTS.name_of(a) for a in targets]
    args.until, args.until_at = f"{stop:%H:%M}", stop
    CORE.log(f"[자동] 정산 받기 끝 → 증빙 받기 {len(targets)}계정 · {stop:%m-%d %H:%M} 부터 새 계정·새 단계 안 함(회차 끝 {gap}분 전 · D-365)")
    CORE.LOG.heartbeat("작동중", f"정산 끝 · 증빙 받는 중 {len(targets)}계정 · {stop:%H:%M} 멈춤")
    try:
        ROUND._run_accounts(targets, _evidence_auto, args)
    finally:
        args.until, args.until_at = keep
        ROUND.CYCLE.add(CORE.LOG)                        # 증빙 줄도 회차 [실행 결과 종합]에(확인 필요 포함 · D-365 ⑤)
    _between_passes()


def _cycle_sources(args) -> None:
    """회차 정산 받기가 끝난 뒤(생성 대기만 남음·완료) 1번 — 받기 의심·다시받을목록 자동 다시 받기 표시(D-339)·원문 대조(D-383 ·
    지금까지 사람 명령 run·sources 에서만 돎). 표시된 파일 = 남은 생성 대기 바퀴·다음 회차 평소 받기가 다시 받음. 공개 웹은 안 읽음
    (무인 · 사람 명령 sources 그대로). 실패 = 단계마다 기록(source_checks · 정산 완료 판정과 별개)."""
    if getattr(args, "dry_run", False):
        return
    with CORE.MEMLOG.around("받기 의심·자료 출처(D-339)", CORE.log):
        COLL.source_checks(web=False)


def _cycle_close(status: str, reason: str, *, stopped: bool = False) -> None:
    """회차 끝 [실행 결과 종합](D-168) — 이번 회차 모든 바퀴를 합쳐 마지막 실행 로그 끝에 쓰고, 상태 카드에 한 줄 요약."""
    if not ROUND.CYCLE.passes:
        CORE.LOG.heartbeat(status, reason)
        return
    ROUND.CYCLE.rows += _shopmine_rows()            # 샵마인 비밀번호 동기화 못 함 = 회차 오류(D-455 ③ · 정산은 계속함)
    lines = RL.result_block(ROUND.CYCLE, pending=ROUND._pending_jobs(), suspended=ROUND._suspended_pending(), stopped=stopped, note=reason,
                            title=f"실행 결과 종합 — 이번 회차 {ROUND.CYCLE.passes}바퀴")
    lines[-1:-1] = [CORE.MEMLOG.summary(), *(CORE.TRIES.summary_lines() if CORE.TRIES else [])]   # D-346 ④ 최고 메모리 · D-373 더 시도 안 한 항목
    for ln in lines:
        CORE.LOG.line(ln)
    CORE.LOG.heartbeat(status, reason, extra=(f"결과 종합: {lines[-1].removeprefix('==> ')}",))


def _watch_app(parent_pid: int) -> None:
    """D-020: 앱을 사람이 닫거나 강제 종료하면(무인 정상 완료 표시 없음) 정산도 자기 Chrome 과 함께 종료."""
    from coupang_analytics import app_process as AP

    def _gone() -> None:
        reason = "앱이 종료돼(사람이 닫음·강제 종료) 정산도 종료 — 다음 실행에서 이어서 받음"
        try:
            CORE.log(f"[자동] {reason}")
            CORE.LOG.heartbeat("종료", reason)
            why = AP.kill_self_tree()        # 돌아오면 = taskkill 이 못 끝냄(메모리 바닥 등 · T-113 11-18 07:00:02)
            CORE.LOG.heartbeat("종료", f"{reason} · ⚠ 자기 종료 명령 실패({why}) — 프로세스 직접 종료 · 남은 Chrome 은 다음 앱 시작 때 정리")
        finally:
            os._exit(1)                      # 기록을 못 써도 프로세스는 반드시 끝냄(처리 안 된 예외 창으로 남지 않게)
    AP.watch_parent(parent_pid, _gone)
    CORE.log(f"[자동] 앱(PID {parent_pid}) 종료 감시 — 사람이 앱을 끄면 함께 종료·무인 정상 완료 뒤엔 계속")


def _between_passes() -> None:
    """바퀴 사이(T-113 (라)): 정산이 띄운 Chrome(이 프로세스 자손)만 정리 · PC Chrome 수·메모리·정산 커밋 기록.
    앱·소유자 Chrome 은 자손이 아니라 안 건드림(앱 몫 잔여 = 앱 시작 reap_orphan_chrome). 조회 실패는 사유를 기록."""
    from coupang_analytics import settlement_memory as MEM
    try:
        n = MEM.sweep_own_chrome()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        CORE.log(f"  [Chrome·메모리] ⚠ Chrome 확인 실패({exc.__class__.__name__}: {str(exc)[:120]}) · 정산 프로세스 커밋 {_commit_text()}")
        return
    CORE.log(f"  [Chrome·메모리] 정산이 띄운 남은 Chrome {n['종료']}개 종료(남음 {n['남은자손']}) · 정리 전 PC Chrome {n['전체']}개 "
        f"(작업집합 {n['전체MB']}MB · 우리 자동화 {n['우리']}개 · 부모 없는 우리 Chrome {n['부모없는우리']}개 = 앱 몫·안 건드림) · "
        f"정산 프로세스 커밋 {_commit_text()}")


def _watch_wait_reason(W, prog, stage_path, cycle_start, manual: bool = False) -> tuple[str, dict | None]:
    """받기 전에 기다릴 이유('' = 지금 받아도 됨)와 앱 단계 기록. 이번 회차 ① 완료 전·①이 지금 도는 중이면 대기.
    manual(정산 탭 '정산 시작' · D-354) = ① 완료 대기는 건너뜀 · ①이 지금 도는 중이면 그대로 대기."""
    marker, _ = W.read_marker(stage_path)
    if not manual and not W.sales_done_in_cycle(marker, cycle_start):
        return f"①판매수집 완료 대기(이번 회차 {cycle_start:%m-%d %H:%M}~) — 완료되면 받기 시작", marker
    busy, why = W.sales_in_progress(prog)
    return (why if busy else ""), marker


def _sleep_until(sec: float, end: CORE.datetime) -> None:
    """sec 만큼 쉬되 회차 종료 시각(end)을 넘기지 않음."""
    time.sleep(max(0.0, min(sec, (end - CORE.datetime.now()).total_seconds())))


def _rest_open(sec: float, end: CORE.datetime) -> None:
    """생성 대기 바퀴 사이 20분 쉼 — 쉬는 동안만 쉼 표시를 둬 셀독전환이 계정을 시작할 수 있게(D-375 B1 · watch 잠금은 계속 쥠 =
    이중 watch 막기 그대로) · 깨면 지우고 다음 바퀴(그동안 전환은 지금처럼 기다림 · 같은 계정은 계정 잠금·Chrome 확인)."""
    from coupang_analytics import settlement_watch as W
    mark = CORE.BASE / "_잠금" / W.REST_MARK_NAME
    now = CORE.datetime.now()
    W.mark_rest(min(now + timedelta(seconds=sec), end), mark, now=now)
    try:
        _sleep_until(sec, end)
    finally:
        W.clear_rest(mark)


def _ledger_ready(args) -> bool:
    """watch 회차의 관리대장 반영(D-366 ②) — 성공할 때까지 바퀴마다 1번, 성공 뒤엔 그 회차에서 다시 안 함.
    실패 = 이유를 로그·상태 카드에 남기고 False(그 바퀴 안 돎 · 다음 바퀴에서 다시)."""
    if getattr(args, "ledger_synced", False):
        return True
    try:
        ACCTS._ledger_presync()
    except LedgerSyncError as exc:
        reason = f"❌ {exc} — 이번 바퀴 정산 안 함 · {WATCH_POLL_SEC // 60}분 뒤 다음 바퀴에서 다시"
        CORE.log(f"[자동] {reason}")
        CORE.LOG.heartbeat("대기중", reason)
        return False
    args.ledger_synced = True
    return True


def _start_statements(cycle: str, args) -> None:
    """D-399 — 정산 받기 '완료' 뒤 정산서 배치(`statements --cycle <회차>`)를 분리 프로세스로 띄움(watch 는 그대로 끝남 ·
    띄우기 = 바퀴 끝 집계와 같은 정산 프로그램 명령 app_process._settle_program_cmd). 이번 회차 배치 기록이 있으면 안 띄움(하루 1번) ·
    --dry-run = 안 띄움. 띄우기 실패 = 로그에 사유(정산 받기 완료 기록은 그대로)."""
    from coupang_analytics import app_process as AP
    from coupang_analytics import statement_batch as SB
    if getattr(args, "dry_run", False):
        return
    ran, why = SB.ran_for(cycle)
    if ran:
        CORE.log(f"[자동] 정산서 배치 — 이번 회차({cycle}) 이미 돎({SB.RECORD}) — 다시 안 띄움")
        return
    if why:
        CORE.log(f"[자동] ⚠ 정산서 배치 기록 읽기 실패({why}) — 배치를 띄워 그 사유로 중단 보고")
    cmd, cwd = AP._settle_program_cmd(["statements", "--cycle", cycle])
    if getattr(sys, "frozen", False) and not Path(cmd[0]).exists():
        CORE.log(f"[자동] ⚠ {AP.SETTLE_EXE} 를 찾을 수 없어 정산서 배치를 못 띄움: {cmd[0]}")
        return
    proc, err, note = AP._spawn_detached(cmd, cwd)
    if proc is None:
        CORE.log(f"[자동] ⚠ 정산서 배치 시작 실패: {err}")
        return
    CORE.log(f"[자동] 정산서 배치 시작(PID {proc.pid} · 회차 {cycle}) — 상태 {SB.STATUS} · 보고 {SB.REPORTS}" + note)


def cmd_watch(args) -> int:
    """00:10 앱과 함께 뜨는 정산 자동 수집(D-021·D-372). **이번 회차 ①판매수집 완료까지 기다렸다가** 받고, 다 받으면
    기록하고 종료·**그날 24:00** 이 되면 종료(남은 건 다음 회차). 오류는 계정·항목별 3번(처음 + 다시 2번) 뒤 그 회차에
    더 시도 안 함 → 받은 것·3번 소진·예외(비밀번호 거부·2차 인증)만 남으면 24:00 전에도 종료 · 파일 생성 대기는 24:00 까지(D-373). 회차 첫 바퀴 = 전 계정 정기+소급 · 그 뒤 바퀴 = 남은 일이 있는 계정의 그 단계만(D-382). 같은 ①완료 기준으로 이미 '완료'면 바로 끝낸다. 앱을 사람이 끄면 함께 종료(--parent·D-020).
    같은 PC 에 둘 뜨지 않게 잠금."""
    from coupang_analytics import settlement_watch as W
    from coupang_analytics import statement_batch as SB
    from coupang_analytics.pipeline_paths import _progress_path, _run_stage_path
    from coupang_analytics.registry_lock import RegistryLockError, registry_lock
    prog, stage_path = _progress_path("output"), _run_stage_path("output")
    try:
        with registry_lock(CORE.BASE / "_잠금" / "_watch.lock", wait_sec=0, on_log=CORE.log):
            W.clear_rest(CORE.BASE / "_잠금" / W.REST_MARK_NAME)   # 쉬다 죽은 watch 가 남긴 쉼 표시(D-375 B1)
            cycle_start, cycle_end = W.cycle_window(CORE.datetime.now())
            args.cycle_since = cycle_start.isoformat(timespec="seconds")   # 소급 상한 = 회차(00:10~) 단위(D-170) · --since 와 무관
            CORE.TRIES = TR.Tries(CORE.BASE / "로그", args.cycle_since, line=CORE.log)   # 오류 시도 횟수 = 회차마다 0부터(D-373 ④)
            if getattr(args, "since", ""):    # 사람이 누른 전체실행 — 그 실행 뒤에 끝난 ①만 기다림(2026-10-13)
                cycle_start = max(cycle_start, CORE.datetime.fromisoformat(args.since))
            args.until, args.until_at, args.hidden = f"{cycle_end:%H:%M}", cycle_end, True   # 24:00 뒤 새 요청·새 계정 안 함
            if args.parent:
                _watch_app(args.parent)
            manual = bool(getattr(args, "manual", False))
            if manual:
                CORE.log("[수동] 정산 탭 '정산 시작' — 이번 회차 '완료' 기록·①판매수집 완료 대기 없이 바로 받음"
                    "(①이 지금 도는 중이면 끝날 때까지 대기 · D-354)")
            full = _cycle_begin(args.cycle_since, manual)   # full = 다음 바퀴가 전체 바퀴(회차 첫 바퀴 · D-382 · 재시작 D-395 ①)
            last_state, waiting, swept = "", False, False
            while CORE.datetime.now() < cycle_end:
                why, marker = _watch_wait_reason(W, prog, stage_path, cycle_start, manual)
                if why:
                    if why != last_state:
                        CORE.log(f"[자동] {why}")
                        last_state = why
                    CORE.LOG.heartbeat("대기중", why)      # 매 폴링마다 '갱신' 시각 바뀜 = 살아있음 신호
                    _sleep_until(WATCH_POLL_SEC, cycle_end)
                    continue
                last_state = ""
                key = W.sales_key(marker, CORE.datetime.now())
                done = W.read_done(ROUND.DONE_FILE)
                if not manual and W.already_done(done, key, cycle_start):   # 같은 회차 '완료'면 끝(D-091 · 수동 = D-354)
                    CORE.log(f"[자동] 이번 ①판매수집({key}) 기준 정산은 이미 끝남 — {done.get('reason', '')} — 종료")
                    CORE.LOG.heartbeat(W.done_status(int(done.get("failed") or 0)), f"이미 끝남 — {done.get('reason', '')}")
                    _start_statements(str(done.get("key")), args)   # 완료 직후 죽어 정산서를 못 띄웠으면 여기서(D-399)
                    return 0
                if not _ledger_ready(args):   # D-366 ②: 첫 바퀴 계정 읽기 전 대장→원장·비밀번호 · 실패 = 이 바퀴 중단
                    _sleep_until(WATCH_POLL_SEC, cycle_end)
                    continue
                stopped, work = (ROUND._one_pass if full else ROUND._rest_pass)(args)
                _between_passes()
                fails = ROUND._watch_failures()
                pending, retry = ROUND._pending_jobs(), ROUND._retry_count()
                action, reason = W.plan_after_pass(stopped, _work_left(stopped, work, pending, retry), pending, retry, failed=fails)
                CORE.log(f"[자동] {reason}")
                if action in ("again", "later"):
                    full = full and stopped     # 전체 바퀴가 연속 실패로 중단 = 다시 전체(D-031) · 그 밖 = 남은 일 바퀴만(D-382)
                    if not full:
                        _save_rest(args.cycle_since)   # 재시작해도 정기 다시 안 함(D-395 ①)
                    waiting, rest = _next_rest(action, waiting, stopped, work, pending, retry)
                    if waiting and not swept:   # 생성 대기 빈 시간 = 자동 증빙(D-367 '미완료여도 받기' · 회차 1번 · 23:20 멈춤 D-365)
                        swept = True
                        _cycle_sources(args)
                        _evidence_sweep(args, "done")
                    if waiting:
                        reason = f"{reason} · 생성 대기 계정만 {rest // 60}분 뒤 확인(나머지 계정 로그인 안 함)"
                    CORE.LOG.heartbeat("대기중", reason)
                    (_rest_open if waiting and rest == WATCH_PENDING_SEC else _sleep_until)(rest, cycle_end)
                    continue
                SB.write_failures(ROUND.DONE_FAILS_FILE, key, fails)   # 완료 기록보다 먼저(정산서 배치가 '성공 계정만' · D-399)
                W.write_done(ROUND.DONE_FILE, key, action, reason, failed=len(fails))
                _start_statements(key, args)
                if not swept:
                    _cycle_sources(args)
                _evidence_sweep(args, action)
                _cycle_close(W.done_status(len(fails)), reason)       # 남은 행동 = 'done' 뿐(미완료 종료 없음 · D-373 ②)
                return 0
            reason = f"회차 종료 시각({cycle_end:%m-%d %H:%M}) — 정산 종료(남은 건 {W.CYCLE_START:%H:%M} 다음 회차에서 이어서 받음)"
            CORE.log(f"[자동] {reason}")
            _cycle_close("종료", reason)
            return 0
    except RegistryLockError:
        CORE.log("[자동] 정산 자동 실행이 이미 떠 있음 — 이 실행은 종료")
        return 0
    finally:
        CORE.TRIES = None                          # 시도표 = 이 회차 watch 동안만(사람이 부르는 명령은 지금 그대로)
