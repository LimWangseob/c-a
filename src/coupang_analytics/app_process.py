"""앱·정산 프로그램 프로세스 제어 — D-010(소유자 2026-10-09).

- 00:10 무인(--auto · D-372) 앱이 시작되면 **기존 앱 창과 정산 프로그램을 끝낸다**(한 PC 에 앱 하나·정산 하나).
- **D-021**: 00:10(·재부팅 복구) 앱이 시작하면서 **정산도 함께 띄운다** → 정산은 ①판매수집 완료까지 대기 후 받고,
  다 받으면·그날 24:00 이면 스스로 끝난다(settlement_watch.cycle_window). 예약작업은 없음(D-010 에서 폐지).
- **D-020(소유자 2026-10-10)**: 무인 ①②③ 완주 뒤 앱이 끝나도 정산은 계속(그날 24:00 까지). 그러나 **사람이 앱을
  닫거나 강제 종료(재배포 등)하면 정산도 종료** — 정산이 앱 PID 를 감시(`watch_parent`)하고, 무인 정상 완료는
  앱이 남긴 표시(`mark_app_finished`)로 구분한다(작업 관리자 강제 종료도 같은 경로로 잡힘).

프로세스 찾기 = PowerShell CIM(Win32_Process) — 배포(exe 이름)·개발(python 명령줄) 둘 다. 자기 자신 PID 는 제외.
모든 보조 명령은 콘솔창 없이(CREATE_NO_WINDOW — 함정 #8 깜빡임 방지).
"""
from __future__ import annotations

import base64
import ctypes
import json
import os
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path

from .settlement_watch import cycle_hhmm

_NO_CONSOLE = 0x08000000      # CREATE_NO_WINDOW
_BREAKAWAY = 0x01000000       # CREATE_BREAKAWAY_FROM_JOB
_NEW_GROUP = 0x00000200       # CREATE_NEW_PROCESS_GROUP(앱 쪽 Ctrl 신호와 분리)
SETTLE_EXE = "정산다운로드.exe"
APP_EXE = "쿠팡애널리틱스.exe"


def settlement_watch_cmd(parent_pid: int, since: datetime | None = None,
                         manual: bool = False) -> tuple[list[str], str]:
    """정산 자동 수집(watch)을 띄울 명령 + 작업 폴더. 배포=정산다운로드.exe(형제)·개발=python tools/...
    `--parent`=앱 PID(D-020: 사람이 앱을 끄면 정산도 끝나게 감시). `--since`=사람이 누른 전체실행 시각 —
    그 뒤에 끝난 ①판매수집만 기다린다(같은 회차의 앞선 ① 기록으로 바로 받거나 '이미 끝남' 종료 방지·2026-10-13).
    `--manual`=정산 탭 '정산 시작' — 이번 회차 '완료' 기록·①완료 대기 없이 바로 받음(①이 도는 중이면 대기 · D-354)."""
    tail = ["watch", "--parent", str(parent_pid)]
    if since is not None:
        tail += ["--since", since.isoformat(timespec="seconds")]
    if manual:
        tail.append("--manual")
    if getattr(sys, "frozen", False):
        folder = Path(sys.executable).parent
        return [str(folder / SETTLE_EXE), *tail], str(folder)
    root = Path(__file__).resolve().parents[2]
    return [sys.executable, str(root / "tools" / "settlement_download.py"), *tail], str(root)


def _spawn_detached(cmd: list[str], cwd: str) -> tuple[subprocess.Popen | None, OSError | None, str]:
    """창 없이 띄움. 앱(작업 스케줄러 작업)이 ③ 뒤 끝나도 정산은 계속 돌아야 한다 → 작업 묶음(job)에서 분리해 띄운다
    (CREATE_BREAKAWAY_FROM_JOB). 그 묶음이 분리를 막으면 분리 없이 띄우고 알린다(note). 반환 = (프로세스, 오류, 알림)."""
    err = None
    for flags, note in ((_NO_CONSOLE | _BREAKAWAY | _NEW_GROUP, ""),
                        (_NO_CONSOLE | _NEW_GROUP, " — ⚠ 작업 묶음 분리 불가: 앱이 끝날 때 정산도 끝날 수 있음")):
        try:
            return subprocess.Popen(cmd, cwd=cwd, creationflags=flags, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL), None, note
        except OSError as exc:
            err = exc
    return None, err, ""


def start_settlement_watch(log, since: datetime | None = None, manual: bool = False) -> subprocess.Popen | None:
    """정산 프로그램을 창 없이 띄운다(이미 돌면 정산 쪽 잠금이 둘째를 바로 끝냄). 실패는 로그 후 None.
    since = 사람이 누른 전체실행 시각(그 실행의 ① 완료를 기다림) — 00:10 무인은 None · manual = 정산 탭 버튼(D-354)."""
    cmd, cwd = settlement_watch_cmd(os.getpid(), since, manual)
    if getattr(sys, "frozen", False) and not Path(cmd[0]).exists():
        log(f"[정산] ⚠ {SETTLE_EXE} 를 찾을 수 없어 정산 자동 수집을 못 띄움: {cmd[0]}")
        return None
    proc, err, note = _spawn_detached(cmd, cwd)
    if proc is None:
        log(f"[정산] ⚠ 정산 자동 수집 시작 실패: {err}")
        return None
    log(f"[정산] 정산 자동 수집 시작 — ①판매수집 완료를 기다렸다가 받음·다 받거나 {cycle_hhmm()[1]} 이면 종료·"
        "앱을 사람이 끄면 함께 종료(상태=정산 탭)" + note)
    return proc


def _settle_program_cmd(tail: list[str]) -> tuple[list[str], str]:
    """정산 프로그램 명령 + 작업 폴더 — 배포=정산다운로드.exe(형제)·개발=python tools/settlement_download.py."""
    if getattr(sys, "frozen", False):
        folder = Path(sys.executable).parent
        return [str(folder / SETTLE_EXE), *tail], str(folder)
    root = Path(__file__).resolve().parents[2]
    return [sys.executable, str(root / "tools" / "settlement_download.py"), *tail], str(root)


def transfer_login_cmd(retry: bool = False, file: str = "") -> tuple[list[str], str]:
    """셀독전환자 로그인 확인(D-111)을 띄울 명령 + 작업 폴더 — 정산 프로그램의 transfer-login 명령(배포=정산다운로드.exe)."""
    return _settle_program_cmd(["transfer-login", *(["--retry"] if retry else []), *(["--file", file] if file else [])])


def settle_login_cmd(account_id: str) -> tuple[list[str], str]:
    """2차 인증 로그인(R274) — 정산 프로그램 login 명령(계정 1개·보이는 창·2단계 인증이면 사람이 끝낼 때까지 기다림)."""
    return _settle_program_cmd(["login", "--accounts", account_id])


def start_settle_login(log, account_id: str) -> subprocess.Popen | None:
    """정산 탭 [2차 인증 로그인] — 사람이 고른 계정 1개를 띄움(콘솔 창 없음 · Chrome 창은 보임). 진행·결과 = 정산 탭 상태·로그.
    정산 자동 수집이 돌면 정산 프로그램이 스스로 거부한다(_watch.lock · 브라우저 한 번에 한 세션). 실패는 로그 후 None."""
    account_id = account_id.strip()
    if not account_id or "," in account_id:
        log("[정산] 2차 인증 로그인 — 계정ID 1개를 넣어 주세요")
        return None
    cmd, cwd = settle_login_cmd(account_id)
    if getattr(sys, "frozen", False) and not Path(cmd[0]).exists():
        log(f"[정산] ⚠ {SETTLE_EXE} 를 찾을 수 없어 2차 인증 로그인을 못 띄움: {cmd[0]}")
        return None
    try:
        proc = subprocess.Popen(cmd, cwd=cwd, creationflags=_NO_CONSOLE | _NEW_GROUP, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as exc:
        log(f"[정산] ⚠ 2차 인증 로그인 시작 실패: {exc}")
        return None
    from .config import LOGIN_OTP_WAIT_SEC
    log(f"[정산] 2차 인증 로그인 시작: {account_id} — 곧 Chrome 창이 뜹니다. 2단계 인증 화면이면 위탁자에게 받은 "
        f"인증번호를 그 창에 직접 넣어 주세요(최대 {LOGIN_OTP_WAIT_SEC // 60}분 기다림 · 결과 = 정산 탭 상태·로그)")
    return proc


def transfer_settle_cmd(parent_pid: int) -> tuple[list[str], str]:
    """셀독전환자 정산 자료 받기(D-187 · 매일 00:10 무인 뒤 · D-372) — `--parent` = 앱 PID(사람이 앱을 끄면 함께 종료 D-020)."""
    return _settle_program_cmd(["transfer-settle", "--parent", str(parent_pid)])


def start_transfer_settle(log, parent_pid: int) -> subprocess.Popen | None:
    """창 없이·작업 묶음에서 분리해 띄움(00:10 앱이 ③ 뒤 끝나도 계속) — 앱 실행·정산 자동 수집이 끝날 때까지 스스로 기다림.
    [정산 중지]·00:10 시작 정리가 정산 프로그램을 끝낼 때 함께 끝난다(같은 exe). 실패는 로그 후 None."""
    cmd, cwd = transfer_settle_cmd(parent_pid)
    if getattr(sys, "frozen", False) and not Path(cmd[0]).exists():
        log(f"[셀독전환] ⚠ {SETTLE_EXE} 를 찾을 수 없어 정산 자료 받기를 못 띄움: {cmd[0]}")
        return None
    proc, err, note = _spawn_detached(cmd, cwd)
    if proc is None:
        log(f"[셀독전환] ⚠ 정산 자료 받기 시작 실패: {err}")
        return None
    from .transfer_login import UNTIL_DEFAULT, quiet_window
    log(f"[셀독전환] 셀독전환자 정산 자료 받기 시작 — 앱 실행·정산 자동 수집이 끝난 뒤(조용한 시간 {quiet_window()} 밖) 받고 "
        f"{UNTIL_DEFAULT} 에 멈춤" + note)
    return proc


def start_transfer_login(log, retry: bool = False, file: str = "") -> subprocess.Popen | None:
    """창 없이 띄움(로그 = output/정산_셀독전환/로그 — 화면이 읽어 보여 줌). 00:10 무인 시작·[정산 중지]가
    정산 프로그램을 끝낼 때 함께 끝난다(같은 exe — 런타임 병렬 금지). 실패는 로그 후 None."""
    cmd, cwd = transfer_login_cmd(retry, file)
    if getattr(sys, "frozen", False) and not Path(cmd[0]).exists():
        log(f"[셀독전환] ⚠ {SETTLE_EXE} 를 찾을 수 없어 로그인 확인을 못 띄움: {cmd[0]}")
        return None
    try:
        return subprocess.Popen(cmd, cwd=cwd, creationflags=_NO_CONSOLE | _NEW_GROUP, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as exc:
        log(f"[셀독전환] ⚠ 로그인 확인 시작 실패: {exc}")
        return None


# ── D-020: 앱 종료 감시 ─────────────────────────────────────────────
APP_DONE_FILE = Path("output") / "정산" / "로그" / "_앱정상종료.json"   # 무인 ①②③ 완주 표시(앱 PID)
_SYNCHRONIZE = 0x00100000
_WAIT_OBJECT_0 = 0


def mark_app_finished(done_file: Path = APP_DONE_FILE, pid: int | None = None) -> None:
    """무인 실행이 ①②③을 다 끝내고 **정상 종료**한다는 표시 — 정산은 이 앱이 끝나도 계속 돈다."""
    done_file.parent.mkdir(parents=True, exist_ok=True)
    done_file.write_text(json.dumps({"pid": pid or os.getpid(), "at": datetime.now().isoformat(timespec="seconds")},
                                    ensure_ascii=False), encoding="utf-8")


def app_finished_normally(pid: int, done_file: Path = APP_DONE_FILE) -> bool:
    """그 앱(PID)이 정상 완료 표시를 남겼나(다른·이전 앱의 표시는 무효)."""
    try:
        return int(json.loads(done_file.read_text(encoding="utf-8")).get("pid", 0)) == pid
    except (OSError, ValueError, TypeError, AttributeError):
        return False


def watch_parent(parent_pid: int, on_gone, done_file: Path = APP_DONE_FILE, poll_sec: float = 3.0) -> threading.Thread:
    """앱(parent_pid)이 끝나면 — 정상 완료 표시가 없을 때만 — on_gone() 호출(사람이 닫음·강제 종료).
    시작 시 프로세스 핸들을 열어 두고 그 핸들로 기다린다(PID 재사용에 안전). 이미 없으면 바로 판정."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = k32.OpenProcess(_SYNCHRONIZE, False, int(parent_pid))

    def _loop() -> None:
        if handle:
            while k32.WaitForSingleObject(handle, int(poll_sec * 1000)) != _WAIT_OBJECT_0:
                pass
            k32.CloseHandle(handle)
        if not app_finished_normally(parent_pid, done_file):
            on_gone()
    t = threading.Thread(target=_loop, name="app-parent-watch", daemon=True)
    t.start()
    return t


def kill_self_tree() -> str:
    """정산 프로그램 자신과 그 자식(Chrome)을 함께 종료. **돌아오면 = 못 끝냄** → 사유 반환(호출부가 기록 후 직접 종료 —
    T-113: 11-18 07:00:02 메모리 바닥에서 taskkill 이 안 먹어 처리 안 된 예외 창과 프로세스가 남음)."""
    try:
        r = subprocess.run(["taskkill", "/F", "/T", "/PID", str(os.getpid())], capture_output=True,
                           creationflags=_NO_CONSOLE)
    except (OSError, subprocess.SubprocessError, MemoryError) as exc:
        return f"taskkill 실행 실패 {exc.__class__.__name__}"
    return f"taskkill 종료코드 {r.returncode}"


def settle_stats_cmd(run_id: str, result: Path) -> tuple[list[str], str]:
    """바퀴 끝 정산 집계를 별도 짧은 프로세스로(T-113) — 같은 실행 기록(run_id)에 쓰고 결과(집계 파일 경로)는 result JSON."""
    return _settle_program_cmd(["stats", "--run-id", run_id, "--result", str(Path(result).resolve())])


def _ps(script: str, env_extra: dict[str, str], timeout: int = 30) -> str:
    env = dict(os.environ)
    env.update(env_extra)
    r = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True,
                       timeout=timeout, env=env, creationflags=_NO_CONSOLE)
    return r.stdout or ""


# 배포 exe 이름이 같거나, **python 프로세스**인데 명령줄에 스크립트 표식이 있는 것(개발)만 — 편집기 등 같은 파일을
# 연 다른 프로그램은 제외. 자기 PID 제외. 자식(그 프로그램이 띄운 Chrome)까지 트리째 종료. taskkill 이 성공한 것마다 'K' 한 줄(D-376).
_KILL_PS = ("Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne [int]$env:SM_SELF -and "
            "($_.Name -eq $env:SM_NAME -or ($_.Name -like 'python*' -and $_.CommandLine -and "
            "$_.CommandLine.Contains($env:SM_MARK))) } | "
            "ForEach-Object { taskkill /F /T /PID $_.ProcessId 2>&1 | Out-Null; if ($LASTEXITCODE -eq 0) { 'K' } }")


def _kill(name: str, mark: str, log, what: str, tag: str) -> int:
    try:
        n = _ps(_KILL_PS, {"SM_SELF": str(os.getpid()), "SM_NAME": name, "SM_MARK": mark}).count("K")
    except (OSError, subprocess.SubprocessError) as exc:
        log(f"{tag} ⚠ {what} 종료 확인 실패({exc.__class__.__name__}) — 계속")
        return 0
    if n:
        log(f"{tag} 실행 중이던 {what} {n}개 종료")
    return n


def stop_settlement(log, tag: str = "[시작]") -> int:
    """정산 프로그램(배포 exe·개발 python)과 그 Chrome 종료 — 00:10 시작 정리·정산 탭 [정산 중지] 공용. 종료 수 반환."""
    return _kill(SETTLE_EXE, "settlement_download.py", log, "정산 프로그램", tag)


def stop_other_apps(log) -> int:
    """다른 앱 창(배포 exe·개발 app_qt.py) 종료 — 00:10 무인 실행만 남긴다(자기 자신 제외)."""
    return _kill(APP_EXE, "app_qt.py", log, "이전 앱", "[시작]")


# 옛 정산 예약작업(로그온+매일 08:00, 인자 'watch') 제거 — install.ps1 은 '자동실행 등록=Y' 때만 지워서, 폴더 덮어쓰기
# 업데이트로는 남는다(실측 10-19·20·21 매일 08:00:02 앱 없이 정산 재실행 → 35계정 재로그인·압축 시 잠금 파일 사용 중).
_LEGACY_MATCH = ("Get-ScheduledTask -ErrorAction SilentlyContinue | Where-Object { "
                 "((($_.Actions | ForEach-Object { [string]$_.Arguments }) -join ' ') -match '(^|\\s)watch(\\s|$)') }")
_LEGACY_WATCH_PS = (_LEGACY_MATCH + " | ForEach-Object { try { Unregister-ScheduledTask -TaskName $_.TaskName "
                    "-TaskPath $_.TaskPath -Confirm:$false -ErrorAction Stop; 'R' } catch { 'F:' + $_.Exception.Message } }")
_LEGACY_COUNT_PS = _LEGACY_MATCH + " | Measure-Object | ForEach-Object { 'N' + $_.Count }"


def _elevated_ps(script: str) -> str:
    """script 를 관리자 PowerShell 로 실행(UAC 확인 창 · 끝날 때까지 대기). 'X종료코드' 또는 'C:취소·오류 문구'."""
    enc = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    outer = ("try { $p = Start-Process -FilePath powershell -Verb RunAs -WindowStyle Hidden -Wait -PassThru "
             f"-ArgumentList '-NoProfile','-EncodedCommand','{enc}'; 'X' + $p.ExitCode }} "
             "catch { 'C:' + $_.Exception.Message }")
    return _ps(outer, {}, timeout=300)


def _remove_legacy_elevated(log, failed: int) -> int:
    """일반 권한으로 못 지운 옛 정산 예약작업(관리자 PowerShell 로 등록된 것 — 옛 settlement_watch_register.ps1)을
    관리자 확인 창으로 지우고 남은 수를 다시 센다(D-189). 지운 수 반환."""
    log("[시작] 옛 정산 예약작업이 관리자 권한으로 등록돼 있어 관리자 확인 창(UAC)으로 지웁니다 — 창이 뜨면 '예'를 눌러 주세요")
    try:
        res = _elevated_ps(_LEGACY_WATCH_PS).strip()
        left = _ps(_LEGACY_COUNT_PS, {}).strip()
    except (OSError, subprocess.SubprocessError) as exc:
        log(f"[시작] ⚠ 옛 정산 예약작업 관리자 삭제 확인 실패({exc.__class__.__name__}) — 계속")
        return 0
    remain = int(left[1:]) if left[:1] == "N" and left[1:].isdigit() else failed
    done = max(failed - remain, 0)
    if done:
        log(f"[시작] 옛 정산 예약작업(매일 08:00) {done}개 삭제(관리자 확인) — 정산은 {cycle_hhmm()[0]} 앱과 함께만 돎(D-021)")
    if remain:
        log(f"[시작] ⚠ 옛 정산 예약작업 {remain}개 남음({res[:120]}) — 작업 스케줄러에서 인자 'watch' 작업을 지워 주세요")
    return done


def remove_legacy_settlement_task(log, elevate: bool = False) -> int:
    """옛 정산 예약작업이 남아 있으면 지운다(D-091). 지운 수 반환 · 실패는 사유 그대로 로그(00:10 실행은 계속).
    elevate = 사람이 직접 켠 실행 — 일반 권한으로 못 지우면 관리자 확인 창으로 지움(D-189). 무인(00:10·재부팅 복구)은
    확인 창을 누를 사람이 없어 띄우지 않는다."""
    try:
        out = _ps(_LEGACY_WATCH_PS, {})
    except (OSError, subprocess.SubprocessError) as exc:
        log(f"[시작] ⚠ 옛 정산 예약작업 확인 실패({exc.__class__.__name__}) — 계속")
        return 0
    lines = [s.strip() for s in out.splitlines() if s.strip()]
    n, fails = lines.count("R"), [s[2:].strip() for s in lines if s.startswith("F:")]
    if n:
        log(f"[시작] 옛 정산 예약작업(매일 08:00) {n}개 삭제 — 정산은 {cycle_hhmm()[0]} 앱과 함께만 돎(D-021)")
    if fails and elevate:
        return n + _remove_legacy_elevated(log, len(fails))
    if fails:
        log(f"[시작] ⚠ 옛 정산 예약작업 {len(fails)}개 삭제 실패({fails[0][:120]}) — 앱을 직접 실행하면 관리자 확인 창으로 "
            "지웁니다(무인 실행은 확인 창을 띄우지 않음)")
    return n


def prepare_auto_start(log) -> None:
    """00:10 무인 시작 정리 — 이전 앱·정산 프로그램 종료 + 옛 정산 예약작업 제거(업데이트로는 안 지워져 여기서도·D-091)."""
    stop_other_apps(log)
    stop_settlement(log)
    remove_legacy_settlement_task(log)
