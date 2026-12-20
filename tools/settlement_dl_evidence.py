"""정산 받기 — 증빙 원본 받기(evidence · 자동 증빙).

settlement_download.py 에서 분리(800줄 상한 D-068 · 행동 불변). 시험이 바꿔 끼우는 대상은 이 모듈의 이름이다(부르는 쪽은 모두 `별칭.이름`).
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

from coupang_analytics import settlement_jobs as SJ  # noqa: E402
from coupang_analytics import settlement_runlog as RL  # noqa: E402

import settlement_dl_core as CORE  # noqa: E402
from settlement_dl_core import BlockDetected  # noqa: E402
import settlement_dl_accounts as ACCTS  # noqa: E402
import settlement_dl_fetch as FETCH  # noqa: E402
import settlement_dl_collect as COLL  # noqa: E402


EVIDENCE_BATCH = 20                                    # 증빙 정산 원본 = 요청 20건마다 받기(D-383 E3 · 요청 간격 GAP_SEC 그대로)
NO_RESPONSE = "Failed to fetch"                       # 브라우저 응답 없음(세션 끊김·페이지 이동) — 증빙이면 그 계정 중단(D-383 E4)


def _evidence_step(name: str, label: str, fn) -> dict:
    """증빙 한 단계 — 차단·응답 없음(Failed to fetch · D-383 E4)은 그 계정 중단(올림), 그 밖의 실패는 기록하고 다음 단계(무음 아님)."""
    from coupang_analytics import settlement_evidence as EV
    try:
        res = fn()
    except BlockDetected:
        raise
    except Exception as exc:
        CORE.LOG.error(name, f"증빙 {label}", exc)
        if NO_RESPONSE in str(exc):                         # 끊긴 세션에 다음 단계를 부르지 않음 → 그 계정 증빙 중단(다음 회차에 이어서)
            CORE.LOG.record(name, f"증빙 {label}", RL.FAIL, f"응답 없음({NO_RESPONSE}) — 이 계정 증빙 중단 · 다음 회차에 이어서(D-383 E4)")
            raise
        res = {"결과": EV.FAIL, "내용": f"{exc.__class__.__name__}: {str(exc)[:200]}", "파일": 0}
    CORE.LOG.record(name, f"증빙 {label}", RL.OK if res["결과"] != EV.FAIL else RL.FAIL, f"{res['결과']} — {res['내용']}")
    return res


def cmd_evidence(a, b, args, jobs: list) -> dict:
    """계정 하나의 증빙 원본 전체(D-067): 정산 원본 → 정산 줄 없는 주 비용 → 판매분석 월별 → 지급 증빙 메뉴 → 목록·결과.
    반환 = 단계 결과(멈춤 시각으로 시작 안 한 단계 = '멈춤' 표시 — 자동 증빙 연속 실패 셈에서 뺌 D-365 ⑤)."""
    from coupang_analytics import settlement_evidence as EV
    from coupang_analytics import settlement_evidence_web as EW
    name, mod = ACCTS.name_of(a), sys.modules[__name__]
    folder = EV.account_folder(Path(args.out), name)
    CORE.ORIGINALS = folder / EV.ORIG
    steps: dict = {}
    prev = {} if args.redo else EV.previous_steps(folder)   # 지난 실행에서 정상/없음인 단계는 건너뜀(이어받기)

    def settle() -> dict:
        COLL.cmd_run(a, b, args, jobs, every=EVIDENCE_BATCH)
        if any(j.account == name and j.status == SJ.ST_REQUESTED for j in jobs):   # 생성이 늦은 파일 — 2분 뒤 한 번 더
            time.sleep(120)
            FETCH.cmd_download(a, b, args, jobs)
        left = sum(1 for j in jobs if j.account == name and j.status == SJ.ST_REQUESTED)
        n = len(list(CORE.ORIGINALS.glob("*.xlsx"))) if CORE.ORIGINALS.exists() else 0
        return {"결과": EV.FAIL if left else EV.OK, "내용": f"원본 {n}개" + (f" · 아직 생성 안 됨 {left}건(다시 실행)" if left else ""), "파일": n}
    menu, end = folder / EV.MENU, args.end
    plan = [("정산 원본", settle),
            ("정산 줄 없는 주 비용", lambda: EW.missing_week_costs(mod, b, name, args.start, end, folder / EV.ORIG)),
            (EV.REFUND_ASK, lambda: EW.refund_request(mod, b, name, args.start, end)),
            ("판매분석 월별", lambda: EW.sales_originals(mod, b, args.start, end, folder / EV.SALES)),
            ("윙 지급 명세", lambda: EW.wing_statements(mod, b, name, args.start, end, menu)),
            ("로켓그로스 월렛", lambda: EW.wallet(mod, b, name, menu)),
            ("로켓그로스 광고비·밀크런", lambda: EW.rg_ad_milkrun(mod, b, name, args.start, end, menu)),
            ("광고센터 월별 광고비", lambda: EW.adcenter_monthly(mod, b, name, args.start, end, menu)),
            (EV.REFUND_GET, lambda: EW.refund_fetch(mod, b, name, steps.get(EV.REFUND_ASK, {}), menu))]
    for label, fn in plan:
        if FETCH.past_until(args):
            steps[label] = {"결과": EV.FAIL, "내용": f"멈춤 시각 {args.until} — 다음 실행에서", "파일": 0, "멈춤": True}
            continue
        if label in prev:
            steps[label] = {**prev[label], "내용": "지난 실행 결과 그대로 — " + str(prev[label].get("내용", ""))}
            continue
        steps[label] = _evidence_step(name, label, fn)
    if steps["정산 원본"]["결과"] == EV.FAIL and not FETCH.past_until(args):   # 윙 파일은 생성이 늦음(실측 5분+) — 메뉴 뒤 마저 받기
        def rest() -> dict:
            FETCH.cmd_download(a, b, args, jobs)
            left = sum(1 for j in jobs if j.account == name and j.status == SJ.ST_REQUESTED)
            n = len(list(CORE.ORIGINALS.glob("*.xlsx"))) if CORE.ORIGINALS.exists() else 0
            return {"결과": EV.FAIL if left else EV.OK, "내용": f"원본 {n}개" + (f" · 아직 생성 안 됨 {left}건(다시 실행)" if left else ""), "파일": n}
        steps["정산 원본"] = _evidence_step(name, "정산 원본(마저 받기)", rest)
    done = EV.write_results(folder, steps)
    CORE.LOG.record(name, "증빙", RL.OK if done else RL.FAIL, f"{'완료' if done else '미완(다시 실행하면 이어서)'} · {folder}")
    return steps


def _evidence_auto(a, b, args, jobs: list) -> None:
    """자동 증빙 한 계정(D-363·D-365) — 정산 받기와 같은 방식의 로그인으로 cmd_evidence(배치와 같은 단계·같은 폴더·검증·광고 포함).
    증빙 요청 기록·원본 폴더·기간은 이 계정 동안만 바꾸고 되돌림(예외여도 — 다음 계정 정산 받기에 섞이지 않게) · jobs(정산 기록)는 안 씀."""
    from coupang_analytics import settlement_evidence as EV
    name = ACCTS.name_of(a)
    folder = EV.account_folder(CORE.EVIDENCE_DIR, name)
    due, start, redo = EV.renewal(folder, CORE.datetime.now(), args.start)
    if not due:
        return
    keep = (CORE.JOBS, CORE.ORIGINALS, args.out, args.start, args.redo)
    CORE.EVIDENCE_JOBS.parent.mkdir(parents=True, exist_ok=True)
    CORE.JOBS, args.out, args.start, args.redo = CORE.EVIDENCE_JOBS, str(CORE.EVIDENCE_DIR), start, redo
    try:
        with CORE.MEMLOG.around(f"증빙 {name}", CORE.log):          # 검증·광고 포함이라 큰 할당 후보(D-346 · D-365 ②)
            steps = cmd_evidence(a, b, args, SJ.load_jobs(CORE.EVIDENCE_JOBS))
    finally:
        CORE.JOBS, CORE.ORIGINALS, args.out, args.start, args.redo = keep
    for label in EV.fail_streak(folder, steps, args.cycle_since):
        CORE.LOG.record(name, f"증빙 {label}", RL.FAIL,
                   f"확인 필요 — 같은 단계 {EV.CHECK_AFTER}회차 연속 실패(D-365) · 처리기록·오류 로그 확인 · 다음 회차에도 다시 시도")


def _evidence_targets(accts, args) -> list:
    """증빙 대상 = 아직 _수집완료.json 이 없는 계정(--redo 면 전부)."""
    from coupang_analytics import settlement_evidence as EV
    if args.redo:
        return accts
    left = [a for a in accts if not (EV.account_folder(Path(args.out), ACCTS.name_of(a)) / EV.DONE).exists()]
    CORE.log(f"증빙 대상 {len(left)}계정(완료 {len(accts) - len(left)}계정 건너뜀) → {args.out}")
    return left
