"""정산 받기 — 받은 파일 집계(stats · 바퀴 끝 별도 프로세스).

settlement_download.py 에서 분리(800줄 상한 D-068 · 행동 불변). 시험이 바꿔 끼우는 대상은 이 모듈의 이름이다(부르는 쪽은 모두 `별칭.이름`).
"""
from __future__ import annotations

import json
import subprocess
from datetime import date
from pathlib import Path

from coupang_analytics import settlement_files as SF  # noqa: E402
from coupang_analytics import settlement_forecast as FC  # noqa: E402
from coupang_analytics import settlement_runlog as RL  # noqa: E402
from coupang_analytics import settlement_store as STORE  # noqa: E402

import settlement_dl_core as CORE  # noqa: E402
from settlement_dl_core import _release_reserve  # noqa: E402


def load_holidays(amounts: list):
    return STORE.load_holidays(amounts, CORE.log)


def cmd_stats() -> Path:
    from coupang_analytics import settlement_stats as ST
    files = [SF.load_settle_file(p) for p in sorted(CORE.FILES.glob("*.xlsx"))]
    amounts = []
    for p in sorted(CORE.AMOUNTS.glob("*.json")):
        acct, ch = p.stem.rsplit("_", 1)
        amounts += [{"계정": acct, "채널": ch, **r} for r in json.loads(p.read_text(encoding="utf-8"))]
    costs, lines = [], []
    for p in sorted(CORE.COSTS.glob("*.xlsx")):
        m = SF.parse_file_name(p.name)
        sheets = SF.read_sheets(p)
        for sheet, v in SF.rg_cost_totals(sheets, m["period_end"]).items():
            costs.append((m["account"], m["settle_date"], m["period_start"], m["period_end"], m["report"], sheet, v))
        lines += SF.rg_cost_lines(sheets, m["account"], m["period_end"])
    from coupang_analytics import settlement_verify as SV
    vdatas = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in STORE.verify_account_files(CORE.VERIFY)}
    res = ST.aggregate(files, lines)
    verify = SV.build_all(files, amounts, vdatas, ST._order_rows, holidays=load_holidays(amounts))
    acc = FC.accuracy(FC.load(STORE.FORECAST), amounts, date.today())
    out = ST.write_stats(CORE.BASE / f"정산집계_{CORE.datetime.now():%y%m%d_%H%M%S}.xlsx", res, files=files, amounts=amounts,
                         costs=costs, verify=verify, inflows=SV.inflows_all(amounts, vdatas, today=date.today()),
                         forecast=acc)
    CORE.LOG.saved(RL.ALL, out, "정산 집계")
    moved = STORE.rotate_stats(CORE.BASE)                      # 최신 3개만 남기고 보관/YYYY-MM 으로 이동(D-243 ② · 삭제 없음)
    if moved:
        CORE.log(f"  [정산집계 정리] 옛 정산집계 {moved}개 → {CORE.BASE / '보관'}/YYYY-MM (최신 {STORE.STATS_KEEP}개만 남김)")
    CORE.log(f"집계 정산 파일 {len(files)}개·비용 리포트 {len(costs)}시트·쿠팡 지급 내역 {len(amounts)}줄 → {out} "
        f"(경고 {len(res.warnings)}건)")
    return out


STATS_CHILD_TIMEOUT_SEC = 3 * 3600    # 이 노트북 약 16분(보고 C 3-2) — 넘으면 자식을 끝내고 그 바퀴 '실패' 기록


def _stats_in_child() -> None:
    """바퀴 끝 정산 집계를 **별도 짧은 프로세스**(같은 프로그램 `stats --run-id … --result …`)로 돌린다(T-113 (나)).
    한 번에 약 1.37GB 를 쓰고 끝나도 약 0.9GB 를 python 이 OS 에 돌려주지 않아, 13시간 도는 watch 프로세스가 그 몫을
    들고 다음 바퀴를 돌았다(보고 C 3-2·3-3) — 자식이 끝나면 OS 가 전부 회수. 같은 실행ID 로그·오류 로그에 이어 쓰고,
    결과(집계 파일 경로·자식 최고 커밋)는 result JSON. 실패 = 예외(호출부가 그 바퀴 '실패'로 기록 · 숨기지 않음)."""
    from coupang_analytics import app_process as AP
    result = CORE.LOG.dir / f"_집계결과_{CORE.LOG.run_id}.json"
    result.unlink(missing_ok=True)
    cmd, cwd = AP.settle_stats_cmd(CORE.LOG.run_id, result)
    rc = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                        timeout=STATS_CHILD_TIMEOUT_SEC, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode
    data = json.loads(result.read_text(encoding="utf-8")) if result.exists() else {}
    result.unlink(missing_ok=True)
    CORE.MEMLOG.merge(data.get("메모리") or {}, "집계 프로세스")     # 자식의 [메모리] 최고·⚠ 를 회차 종합에(실패여도)
    if rc != 0 or not data.get("out"):
        raise RuntimeError(f"정산 집계(별도 프로세스) 실패 — 종료코드 {rc} · {data.get('오류') or '결과 파일 없음'} "
                           f"(추적 = {CORE.LOG.errors.name})")
    CORE.LOG.saved(RL.ALL, data["out"], "정산 집계")
    CORE._mem("집계 뒤", note=f"정산 집계 = 별도 프로세스(최고 커밋 {data.get('최고커밋MB')}MB · 끝나면 OS 가 회수)")


def _cmd_stats_main(args) -> int:
    """`stats` 명령 — 사람이 부르면 그대로. `--result`(watch 바퀴 끝 자식 · T-113)면 부모 실행 기록에 이어 쓰고 상태 파일은
    건드리지 않으며(부모 몫), 실패(MemoryError 포함)는 오류 로그에 남기고 종료코드 1 — 창 없는 exe 에서 처리 안 된 예외 창이
    떠 부모가 시간 초과까지 기다리지 않게."""
    if not args.result:
        cmd_stats()
        CORE.LOG.heartbeat("완료", "명령 stats")
        return 0
    from coupang_analytics import settlement_memory as MEM
    res = Path(args.result)
    CORE.MEMLOG.role = "집계 프로세스"
    CORE._mem("집계 시작")
    try:
        out = cmd_stats()
    except Exception as exc:                          # MemoryError 도 여기(Exception 하위) — 기록하고 부모가 '실패'로 받음
        _release_reserve()
        CORE.LOG.error(RL.ALL, "정산 집계", exc)
        CORE._mem("집계 중단")
        res.write_text(json.dumps({"오류": f"{exc.__class__.__name__}: {exc}", "메모리": CORE.MEMLOG.state()}, ensure_ascii=False),
                       encoding="utf-8")
        return 1
    CORE._mem("집계 끝")
    res.write_text(json.dumps({"out": str(Path(out).resolve()), "최고커밋MB": MEM.commit_mb()[1], "메모리": CORE.MEMLOG.state()},
                              ensure_ascii=False), encoding="utf-8")
    return 0
