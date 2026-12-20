"""쿠팡 정산 파일 배치 다운로드(별도 프로그램) — 위탁계정마다 'N일 요청 → N+1일 받기' + 집계.

**사무실에서 실행**(로그인=앱과 같은 반자동: 보이는 창·비번 자동입력·2차인증은 사람·비번 오류는 재시도 없이 건너뜀).

  python tools/settlement_download.py probe    [--accounts ID]        # 읽기만 확인(최근 30일 일정·목록, 요청 안 함)
  python tools/settlement_download.py request  [--from 2026-01-01] [--to 2026-01-31] [--cap 5] [--dry-run] [--accounts ID,ID]
  python tools/settlement_download.py download [--accounts ID,ID]       # 다음날: 완료분 받기
  python tools/settlement_download.py run      [--from …] [--to …] [--accounts …]   # 요청+받기 한 세션(전체 확대용)
  python tools/settlement_download.py watch                             # 운용 PC 상시: 00:10 앱 ①판매수집 완료 후 받기·24:00 멈춤
  python tools/settlement_download.py stats                             # 받은 파일 집계 엑셀
  python tools/settlement_download.py statements --cycle <회차 키> [--redo]   # 정산서 배치(D-399 · 보통 watch 완료 뒤 자동)
  python tools/settlement_download.py merge --src output\정산\정산          # 다른 PC 정산 폴더 합치기(자동 실행 중지 후)
  (request·download·run 에 --originals <폴더> = 받은 쿠팡 원본을 그대로 증빙 폴더에 복사 — D-062)
  python tools/settlement_download.py evidence --out <증빙 상위 폴더> [--from 2026-01-01] [--accounts …] [--until 17:30] [--redo]
      # 계정마다 증빙 원본 전체(정산 원본·판매분석 월별·지급 증빙 메뉴 — D-067). 끝난 계정(_수집완료.json)은 건너뜀

규칙(차단 위험 완화·소유자 2026-10-06): 정산현황 '정산확정' 줄만 · 윙은 월별(최종액) 파일이 나온 달이면 주정산 생략 ·
로켓그로스는 같은 매출 주 1회·비용 리포트는 그 주 금액이 있는 종류만 · 계정당 실행 상한(--cap) · 요청 사이 45~75초
(앱 반자동 순위 간격) · 쿠팡이 대기시간 응답(remainingTime)하면 그 계정 요청 중단 · **화면 이동·호출마다 차단 검사 →
감지 시 그 계정 즉시 중단** · 연속 2계정 실패/차단이면 전체 중단. 호출 방식=화면 뒤 주소 직접(settlement_wing_api —
화면 기간 입력이 안 먹어 엉뚱한 줄 요청 위험 제거·요청 수는 화면과 같음). 요청 후 약 1분이면 완료(실측)라 같은 날
download 도 됨. 같은 PC 동시 실행: 그 계정 프로필 Chrome 이 떠 있으면 건너뜀·
reap_orphan_chrome 미호출. 기록: output/정산/로그/(실행·처리기록·오류) — settlement_runlog. 데이터 폴더는 앱과 같게
(로그인된 계정 프로필 재사용) `COUPANG_DATA_ROOT` 로 지정 가능.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

# numpy(OpenBLAS — openpyxl 이 부름)가 CPU 스레드 수만큼 버퍼를 잡아 프로세스마다 커밋 약 700MB(22스레드 실측 9→703MB ·
# 1스레드 9→28MB · T-113 D-346) — numpy 를 부를 수 있는 어떤 import 보다 먼저. 우리 코드는 numpy 계산을 안 씀.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

from coupang_analytics import apppaths  # noqa: E402
from coupang_analytics import settlement_runlog as RL  # noqa: E402
import settlement_dl_core as CORE  # noqa: E402
import settlement_dl_accounts as ACCTS  # noqa: E402
from settlement_dl_accounts import cmd_merge  # noqa: E402
from settlement_dl_session import cmd_login  # noqa: E402
import settlement_dl_fetch as FETCH  # noqa: E402
import settlement_dl_collect as COLL  # noqa: E402
from settlement_dl_collect import cmd_probe, cmd_view  # noqa: E402
import settlement_dl_evidence as EVID  # noqa: E402
from settlement_dl_evidence import _evidence_targets  # noqa: E402
from settlement_dl_stats import _cmd_stats_main  # noqa: E402
import settlement_dl_rounds as ROUND  # noqa: E402
from settlement_dl_watch import _memory_floor_exit, cmd_watch  # noqa: E402
from settlement_dl_transfer import _transfer_settle  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="쿠팡 정산 파일 배치 다운로드")
    ap.add_argument("command", choices=("probe", "request", "download", "run", "watch", "stats", "merge", "evidence",
                                        "transfer-login", "transfer-settle", "sources", "view", "statements", "login"))
    ap.add_argument("--accounts", default="", help="계정ID 쉼표 구분(비우면 관리대장 전체)")
    ap.add_argument("--from", dest="start", type=date.fromisoformat, default=date(2026, 1, 1))
    ap.add_argument("--to", dest="end", type=date.fromisoformat, default=date.today())
    ap.add_argument("--cap", type=int, default=500, help="계정당 한 번 실행 요청 상한")
    ap.add_argument("--dry-run", action="store_true", help="요청 대상만 보여 주고 누르지 않음")
    ap.add_argument("--hidden", action="store_true", help="창 숨김(2차인증 필요하면 실패)")
    ap.add_argument("--channel", choices=("윙", "로켓그로스"), default="", help="한 채널만")
    ap.add_argument("--src", default="", help="merge: 합칠 정산 폴더(예: output\정산\정산 — 노트북에서 옮겨 온 것)")
    ap.add_argument("--until", default="", help="HH:MM 이후엔 새 요청·새 계정 시작 안 함(앱 00:10 무인 실행 전 멈춤)")
    ap.add_argument("--parent", type=int, default=0, help="watch·transfer-settle: 앱 PID — 사람이 앱을 끄면 정산도 종료(D-020)")
    ap.add_argument("--originals", default="", help="받은 쿠팡 원본(구매자명 포함)을 그대로 복사해 둘 폴더(증빙용·D-062)")
    ap.add_argument("--since", default="", help="watch: 이 시각(ISO) 뒤에 끝난 ①판매수집만 기다림(앱 전체실행 버튼)")
    ap.add_argument("--manual", action="store_true", help="watch: 정산 탭 '정산 시작' — 이번 회차 완료 기록·①완료 대기 없이 바로 받음(D-354)")
    ap.add_argument("--out", default="", help="evidence: 증빙 상위 폴더(계정마다 증빙_{사업자}_쿠팡원본 — D-067)")
    ap.add_argument("--source", default="", help="view: 화면 출처 ID(settlement_screen_view.SPECS · 첫 시험 = 한 계정 1회)")
    ap.add_argument("--redo", action="store_true", help="evidence: 끝난 계정도 다시 받기 · statements: 하루 1번 기록 무시")
    ap.add_argument("--file", default="", help="transfer-login: 셀독전환자 파일(비우면 설정 transfer/file)")
    ap.add_argument("--retry", action="store_true", help="transfer-login: 성공·인증번호·같은 틀린 비번 제외하고 다시")
    ap.add_argument("--start", default="", help="transfer-login: HH:MM 까지 기다렸다 시작(밤에 이어 하기)")
    ap.add_argument("--run-id", default="", help="stats: 이어 쓸 실행ID(watch 바퀴 끝 별도 프로세스 · T-113)")
    ap.add_argument("--result", default="", help="stats: 결과 JSON 경로(watch 바퀴 끝 별도 프로세스 · T-113) · statements --stage 결과")
    ap.add_argument("--cycle", default="", help="statements: 정산서 배치 회차 키(_완료.json key · D-399)")
    ap.add_argument("--stage", default="", help="statements: 자식 단계(배치가 띄움 — consignor·seldoc·diff)")
    ap.add_argument("--opts", default="", help="statements --stage: 단계 입력 JSON 경로(배치가 씀)")
    args = ap.parse_args()
    CORE.CHANNELS = (args.channel,) if args.channel else ()
    args.out = str(Path(args.out).resolve()) if args.out else ""     # set_workdir(작업 폴더 이동) 전에 고정
    CORE.ORIGINALS = Path(args.originals).resolve() if args.originals else None   # set_workdir(작업 폴더 이동) 전에 고정
    apppaths.set_workdir()
    if args.command == "transfer-login":   # D-111 셀독전환자 로그인 확인 — 정산 기록·상태 화면과 섞지 않음(output/정산_셀독전환)
        from coupang_analytics import transfer_login
        args.until = args.until or transfer_login.UNTIL_DEFAULT
        return transfer_login.main_cli(args)
    if args.command == "transfer-settle":   # D-187 셀독전환자 정산 자료 받기 — output/정산_셀독전환/정산(원장 정산 기록과 따로)
        return _transfer_settle(args)
    if args.command == "statements":       # D-399 정산서 배치 — 정산 받기 로그·상태(output/정산/로그)와 섞지 않음(output/정산서)
        from coupang_analytics import statement_batch as SB
        return SB.main_cli(args, ROUND.DONE_FILE, ROUND.DONE_FAILS_FILE)
    CORE.LOG = RL.RunLog(CORE.BASE, now=CORE.datetime.strptime(args.run_id, "%y%m%d_%H%M%S") if args.run_id else None)
    CORE.log(f"실행 {CORE.LOG.run_id} · 명령 {args.command} · 기간 {args.start}~{args.end} · 데이터 폴더 {Path.cwd()}")
    if args.command != "watch" and not args.result:   # watch 는 잠금을 얻은 뒤 cmd_watch 가 상태를 쓴다 — 2중 실행(잠금
        CORE.LOG.heartbeat("작동중", f"명령 {args.command} · 기간 {args.start}~{args.end}")   # 실패로 즉시 종료)·바퀴 끝 집계 자식이 덮지 않게
    if args.command == "stats":
        return _cmd_stats_main(args)
    if args.command == "sources":         # 받기 의심·자료 출처 대조만(로그인·윙 접속 없음 · --hidden = 공개 웹도 안 읽음)
        COLL.source_checks(web=not args.hidden)
        CORE.LOG.heartbeat("완료", "명령 sources")
        return 0
    if args.command == "watch":
        return cmd_watch(args)
    if args.command == "login":           # R274 2차 인증 로그인 — 계정 1개·보이는 창·사람이 인증(받기 없음)
        return cmd_login(args)
    if args.command == "merge":
        return cmd_merge(args)
    accts = ACCTS.load_accounts({x.strip() for x in args.accounts.split(",") if x.strip()})
    if args.command in ("probe", "view"):
        accts = accts[:1]
    if args.command == "evidence":
        if not args.out:
            CORE.log("evidence 는 --out <증빙 상위 폴더> 가 필요합니다")
            return 2
        CORE.JOBS = CORE.EVIDENCE_JOBS
        CORE.JOBS.parent.mkdir(parents=True, exist_ok=True)
        accts = _evidence_targets(accts, args)
    run = {"probe": cmd_probe, "view": cmd_view, "request": FETCH.cmd_request, "download": FETCH.cmd_download, "run": COLL.cmd_run,
           "evidence": EVID.cmd_evidence}[args.command]
    CORE.LOG.accounts = [ACCTS.name_of(a) for a in accts]
    rc = ROUND._run_both(accts, args) if run is COLL.cmd_run else ROUND._run_accounts(accts, run, args)
    if run is COLL.cmd_run and not args.dry_run:
        COLL.source_checks()
    CORE.LOG.summary(pending=ROUND._pending_jobs(), suspended=ROUND._suspended_pending())
    CORE.log(f"기록: {CORE.LOG.csv} · 오류 추적: {CORE.LOG.errors if CORE.LOG.errors.exists() else '없음'}")
    CORE.LOG.heartbeat("완료", f"명령 {args.command} · 종료코드 {rc}")
    return rc


if __name__ == "__main__":
    try:
        _rc = main()
    except MemoryError as _exc:              # T-113 (다) — 처리 안 된 예외 창 대신 기록 후 종료코드 3
        _rc = _memory_floor_exit(_exc)
    sys.exit(_rc)
