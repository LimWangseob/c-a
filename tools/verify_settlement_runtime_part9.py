"""정산 런타임 검증 — p76_bracket_account_files ~ p83_evidence_cause_records (8개).

verify_settlement_runtime_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_settlement_runtime_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_runtime_common import D, ROOT, _patched, expect, ok  # noqa: E402

import sys
import tempfile
from pathlib import Path


def p76_bracket_account_files():
    print("[P76] 계정명에 [ ] 가 있어도 그 계정 파일을 읽음(광고·밀크런·재고 보상·윙·이름 맞춤 · T-183) — glob 문자 묶음으로 읽지 않음")
    import gc
    import json
    from types import SimpleNamespace
    import openpyxl
    from coupang_analytics import settlement_consignor_month_cost as MC
    from coupang_analytics import settlement_files as SF
    from coupang_analytics import settlement_jobs as SJ
    from coupang_analytics import settlement_statement_account as AC
    from coupang_analytics import settlement_store as STORE
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE

    def xlsx(path, rows):
        path.parent.mkdir(parents=True, exist_ok=True)
        wb = openpyxl.Workbook()
        for r in rows:
            wb.active.append(r)
        wb.save(path)

    comp_rows = lambda amt: [[None] * 6, ["발생일", "정산주기(종료일)", "주문ID", "옵션ID", "등록상품명", "보상 금액"],  # noqa: E731
                             ["2026-01-09", "2026-01-11", "", "92733163987", "가상품", amt]]

    def lay(base, acct, n):
        """가짜 계정 하나의 파일 한 벌 — 금액 = 광고 10n · 청구 20n · 밀크런 30n+n · 재고 보상 40n."""
        tok = SF._token(acct, "계정명")
        ad = base / "검증자료" / "광고"
        xlsx(ad / f"{tok}_매출성장광고_202601.xlsx", [["날짜", "캠페인 ID", "광고집행 옵션ID", "광고비"], [20260109, 7, 111, 10 * n]])
        (ad / f"{tok}_광고정산_202601.json").write_text(json.dumps(
            {"items": [{"date": 20260109, "campaignId": 7, "billableAmount": 20 * n}]}), encoding="utf-8")
        xlsx(ad / f"{tok}_밀크런_202601.xlsx", [["밀크런번호", "총 합계금액", "취소수수료"], [f"M{n}", str(30 * n), str(n)]])
        xlsx(base / "파일" / "비용" / SF.settle_file_name(acct, D("2026-01-30"), "로켓그로스", "주정산", "재고 손실 보상",
                                                        D("2026-01-05"), D("2026-01-11")), comp_rows(40 * n))
        (base / "파일" / SF.settle_file_name(acct, D("2026-01-30"), "윙", "주정산", "주문상세", D("2026-01-05"),
                                            D("2026-01-11"))).write_bytes(b"x")

    # 괄호 계정 · 괄호 속 글자 하나와 이름이 같은 남의 계정('가짜[나다]' 를 문자 묶음으로 읽으면 '가짜나' 가 잡힘) · 보통 계정
    ours, other, plain = "가짜[나다]-x1", "가짜나-x1", "보통-x2"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:     # 읽기 전용 엑셀 손잡이가 늦게 닫힘(Windows)
        base, moved = Path(tmp) / "정산", Path(tmp) / "이름맞춤"
        for acct, n in ((ours, 1), (other, 5), (plain, 3)):
            lay(base, acct, n)
            lay(moved, acct, n)
        got = {}
        saved = CORE.FILES, SF.load_settle_file
        CORE.FILES, SF.load_settle_file = base / "파일", (lambda p: p.name)
        try:
            for acct in (ours, other, plain):
                pa, bill, have = AC.ad_files(base, acct)
                st = SimpleNamespace(base=base, acct=acct, m="2026-01", managed_vid=lambda o, w: ("P", True),
                                     cols={"P": [0] * 20}, common=[])
                _files, comp = MC._comp_report(st)
                got[acct] = ([x[3] for x in pa], bill, have, AC.milk_rows(base, acct), AC.milk_rows(base, acct, "202602"), comp,
                             [x.partition("_")[0] for x in COLL._wing_files(acct)])
        finally:
            CORE.FILES, SF.load_settle_file = saved
        for acct, n in ((ours, 1), (other, 5), (plain, 3)):
            assert got[acct] == ([10 * n], {(20260109, "7"): 20 * n}, {"202601"}, [(f"M{n}", 31 * n)], [], 40 * n, [acct]), (acct, got[acct])
        # 이름 맞춤: 옛 이름에 [ ] 가 있으면 그 이름 광고 파일만 지금 이름으로 — 남의 계정 파일은 그대로
        saved = STORE.BASE, STORE.VERIFY
        STORE.BASE, STORE.VERIFY = moved, moved / "검증자료"
        try:
            STORE._migrate_side_data({ours: "새이름-x1"}, [])
        finally:
            STORE.BASE, STORE.VERIFY = saved
        names = sorted(p.name for p in (moved / "검증자료" / "광고").iterdir())
        assert names == sorted(f"{a}_{t}" for a in ("새이름-x1", other, plain)
                               for t in ("광고정산_202601.json", "매출성장광고_202601.xlsx", "밀크런_202601.xlsx")), names
        gc.collect()
    ok("괄호 계정 = 자기 파일만(광고 보고서·광고정산·받은 달·밀크런·재고 보상·윙) · 남의 계정 안 잡음 · 이름 맞춤도 자기 파일만")


def p77_vat_budget_not_pending():
    print("[P77] 정산 회차 '완료' 기록(소유자 11-26 '수정해줘') — 회차 요청 수(부가세 상세 계정당 4건 · D-170)를 다 써 이번 회차에 요청할 수 없는 "
          "부가세 상세 '요청예정' = 생성 대기 아님(다음 회차 · 남은 소급에 표시) → 받을 것을 다 받으면 24:00 전 '완료' · 요청한 파일의 생성 대기·"
          "받기 단계가 요청하는 정산 파일 '요청예정' = 그대로 기다림(거짓 완료 없음) · 실측 output46 11-24 6건·11-25 2건이 24:00 까지 회차를 열어 둠")
    import os
    from datetime import datetime as RealDT, timedelta
    from types import SimpleNamespace
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_dl_accounts as ACCTS
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE
    import settlement_dl_rounds as ROUND
    import settlement_dl_session as SESS
    import settlement_dl_watch as WATCH
    from coupang_analytics import settlement_jobs as SJ
    from coupang_analytics import settlement_retry as TR
    from coupang_analytics import settlement_runlog as RLG
    from coupang_analytics import settlement_watch as W
    a, h = "가-유통-a1", "나-온라인-h1"
    vat = lambda acct, m, st=SJ.ST_PLANNED, at="": SJ.Job(acct, "윙", SJ.DOC_KIND, "윙부가세상세", f"2026-{m:02d}-01",  # noqa: E731
                                                            f"2026-{m:02d}-28", f"2026-{m:02d}-28", status=st, requested_at=at,
                                                            attempts=1 if at else 0)
    settle = lambda acct, st: SJ.Job(acct, "윙", "주정산", "주문상세", "2026-11-10", "2026-11-16", "2026-11-20", status=st)  # noqa: E731
    copy_end = ([vat(a, 1), vat(a, 2)] + [vat(h, m, SJ.ST_FAILED) for m in range(1, 11)]   # 사본 11-25 끝 = 받음 외 요청예정 2·실패 10
                + [vat(a, m, SJ.ST_DONE) for m in range(3, 11)] + [settle(a, SJ.ST_DONE), settle(h, SJ.ST_DONE)])
    accts = [SimpleNamespace(nm=a, account_id="a1"), SimpleNamespace(nm=h, account_id="h1")]
    cwd = os.getcwd()

    # ① 사본 11-25 회차 끝 상태(남은 일 바퀴 뒤) — 받을 수 있는 것을 다 받음 = 생성 대기 0 · 남은 일 0 · '완료'
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            Path("output").mkdir()
            jobs_p = Path(tmp) / "_요청기록.json"
            tries = TR.Tries(Path(tmp) / "로그", "2026-11-25T00:10:00", line=lambda m: None)
            tries.begin_pass("p9")
            done = {"정기": {a, h}, "소급": {a, h}}
            plan: dict = {}

            def after_pass(js):
                SJ.save_jobs(jobs_p, js)
                ROUND._plan_rest({}, False, RLG.RunLog(tmp, now=RealDT(2026, 11, 25, 23, 47), echo=lambda m: None))
                pending = ROUND._pending_jobs()
                return pending, dict(ROUND.REST_PLAN), W.plan_after_pass(False, ROUND._work_left(False, 0, pending, 0), pending, 0)
            class At2347(RealDT):                              # 판단 시각 고정(D-433 생성 지연 한도 3시간이 실제 시계를 보지 않게)
                @classmethod
                def now(cls, tz=None):
                    return RealDT(2026, 11, 25, 23, 47)
            pat = [(CORE, "TRIES", tries), (CORE, "JOBS", jobs_p), (ACCTS, "name_of", lambda x: x.nm), (ROUND, "PASS_ACCOUNTS", accts),
                   (ROUND, "PHASE_DONE", done), (ROUND, "REST_PLAN", plan), (CORE, "datetime", At2347)]
            pending, rest, (act, why) = _patched(pat, lambda: after_pass(copy_end))
            assert (pending, rest, act) == (0, {}, "done"), (pending, rest, act, why)   # 옛 코드 = 2 · {a: 받기} · later(24:00 까지)
            # 거짓 완료 없음 — 요청한 부가세 상세(쿠팡 생성 중 · 한도 3시간 안) · 받기 단계가 요청할 정산 파일(요청예정) = 기다림
            for extra in ([vat(a, 11, SJ.ST_REQUESTED, "2026-11-25T23:00:00")], [settle(a, SJ.ST_PLANNED)]):
                pending, rest, (act, why) = _patched(pat, lambda: after_pass(copy_end + extra))
                assert (pending, rest, act) == (1, {a: {"받기"}}, "later"), (extra[0].status, pending, rest, act)
        finally:
            os.chdir(cwd)
    ok("사본 11-25 끝 상태 = 생성 대기 0 · 남은 일 0 · 완료 · 요청한 파일 생성 대기·요청할 정산 파일 = 그대로 기다림")

    # ② 다음 회차로 넘긴 부가세 상세 = [실행 결과 종합] '남은 소급'에 보임(조용히 사라지지 않음 · 회차 완료는 안 막음)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        jobs_p = t / "_요청기록.json"
        SJ.save_jobs(jobs_p, copy_end)
        lg = RLG.RunLog(t, echo=lambda m: None)
        _patched([(CORE, "LOG", lg), (CORE, "JOBS", jobs_p), (ACCTS, "name_of", lambda x: x.nm), (CORE, "VERIFY", t / "v"),
                  (COLL, "_sales_left", lambda *x: None), (COLL, "_rg_vendor", lambda *x: "")],
                 lambda: COLL._backlog_left(accts, SimpleNamespace(start=D("2026-01-01"))))
        assert lg.left.get((a, "부가세 상세 요청")) == (2, "건") and lg.left.get((h, "부가세 상세 요청")) == (0, "건"), lg.left
        assert "부가세 상세 요청 2건(1계정)" in RLG.result_block(lg)[-1], RLG.result_block(lg)[-1]
    ok("다음 회차로 넘긴 부가세 상세 요청 = 남은 소급 'N건(계정 수)'로 표시")

    # ③ 사본 11-25 회차 흐름(가짜 시계 · 진짜 _plan_rest·_pending_jobs·cmd_watch) — 첫 바퀴 소급이 4건 요청·2건 남김 → 남은 일 바퀴가
    #    4건 받음 → 그 바퀴로 '완료' 기록 · 정산서 배치 띄움(옛 코드 = 남은 일 바퀴 20분마다 24:00 까지 · '완료' 없음)
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            Path("output").mkdir()
            clock = {"now": RealDT(2026, 11, 25, 2, 40)}
            kinds: list = []
            started: list = []

            class FakeDT(RealDT):
                @classmethod
                def now(cls, tz=None):
                    return clock["now"]

            def fake_sleep(sec):
                clock["now"] += timedelta(seconds=max(sec, 1))
            requested = [vat(a, m, SJ.ST_REQUESTED, "2026-11-25T09:55:00") for m in range(3, 7)]

            def one_pass(args):                                # 회차 첫 바퀴 — 정기·소급 끝 · 소급이 3~6월 요청(한도 4) · 1·2월 요청예정
                kinds.append(("전체", clock["now"]))
                CORE.LOG = RLG.RunLog(CORE.BASE, now=clock["now"], echo=lambda m: None)
                CORE.TRIES.begin_pass("p1")
                ROUND.PASS_ACCOUNTS[:] = accts
                ROUND.PHASE_DONE["정기"].update({a, h})
                ROUND.PHASE_DONE["소급"].update({a, h})
                SJ.save_jobs(CORE.JOBS, [j for j in copy_end if j.status == SJ.ST_DONE and j.period_start[5:7] not in
                                       ("03", "04", "05", "06")] + requested + copy_end[:12])
                clock["now"] += timedelta(hours=8, minutes=27)
                ROUND._plan_rest({}, False, CORE.LOG)
                return False, 42

            def rest_pass(args):                               # 남은 일 바퀴 — 요청한 4건 받음
                kinds.append(("남은 일", clock["now"]))
                prev = {n: set(s) for n, s in ROUND.REST_PLAN.items()}
                CORE.LOG = RLG.RunLog(CORE.BASE, now=clock["now"], echo=lambda m: None)
                CORE.TRIES.begin_pass(f"p{len(kinds)}")
                js = SJ.load_jobs(CORE.JOBS)
                for j in js:
                    if j.status == SJ.ST_REQUESTED:
                        j.status = SJ.ST_DONE
                SJ.save_jobs(CORE.JOBS, js)
                clock["now"] += timedelta(minutes=7)
                ROUND._plan_rest(prev, False, CORE.LOG)
                return False, 4 if len(kinds) == 2 else 0
            args = SimpleNamespace(parent=0, ledger_synced=True, until="", until_at=None, hidden=False, manual=False)
            log0 = RLG.RunLog(CORE.BASE, now=clock["now"], echo=lambda m: None)
            _patched([(CORE, "datetime", FakeDT), (SESS.time, "sleep", fake_sleep), (ROUND, "_one_pass", one_pass),
                      (ROUND, "_rest_pass", rest_pass), (ACCTS, "name_of", lambda x: x.nm), (ROUND, "PASS_ACCOUNTS", []),
                      (ROUND, "PHASE_DONE", {"정기": set(), "소급": set()}), (ROUND, "REST_PLAN", {}), (ROUND, "CYCLE", RLG.Totals()),
                      (WATCH, "_watch_wait_reason", lambda *x, **k: ("", None)), (WATCH, "_between_passes", lambda: None),
                      (WATCH, "_cycle_sources", lambda x: None), (WATCH, "_evidence_sweep", lambda x, act: None),
                      (WATCH, "_start_statements", lambda key, x: started.append(key)), (CORE, "LOG", log0), (CORE, "TRIES", None)],
                     lambda: WATCH.cmd_watch(args))
            rec = W.read_done(ROUND.DONE_FILE)
            assert [k for k, _ in kinds] == ["전체", "남은 일"], kinds[:6]             # 옛 코드 = 남은 일 바퀴 20분마다 24:00 까지
            assert rec and rec["result"] == "완료" and started == [rec["key"]], (rec, started)
            assert clock["now"] < RealDT(2026, 11, 25, 12, 0), clock["now"]
        finally:
            os.chdir(cwd)
    ok("사본 11-25 흐름 = 요청한 4건 받은 남은 일 바퀴로 '완료' 기록 · 정산서 배치 띄움 · 24:00 까지 안 열어 둠")


def p78_stats_skip_shared_verify_file():
    print("[P78] T-192 정산 집계 = 검증자료의 계정 파일만 읽음 — 옛 판(D-507 전) 정산서 배치가 같은 폴더에 남긴 공용 파일"
          "(결제확정_지연분포.json · 수집일 없음)이 집계를 KeyError '수집일' 로 멈추지 않음(output48 11-27 13:29 실측)")
    import json
    import os
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_download as TD
    import settlement_dl_core as CORE
    import settlement_dl_stats as STATS
    from coupang_analytics import settlement_store as STORE
    OLD_PMF = "결제확정_지연분포.json"                    # D-507 전 판이 정산서 배치 때 쓰던 메모(운용 PC output 에 남음)
    cwd, env_old = os.getcwd(), {k: os.environ.get(k) for k in ("COUPANG_DATA_ROOT", "LOCALAPPDATA")}
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        for sub in ("파일/비용", "쿠팡지급내역", "검증자료"):
            (t / "output" / "정산" / sub).mkdir(parents=True)
        ver = t / "output" / "정산" / "검증자료"
        (ver / OLD_PMF).write_text(json.dumps({"기준 달": "202610", "분포": {"0": 1.0}}), encoding="utf-8")
        os.environ["COUPANG_DATA_ROOT"], os.environ["LOCALAPPDATA"] = str(t), str(t)
        os.chdir(t)
        try:
            log = TD.RL.RunLog(CORE.BASE)
            _patched([(CORE, "LOG", log)], STATS._stats_in_child)
            outs = [f for a, f, n in log.files if n == "정산 집계"]
            assert len(outs) == 1 and Path(outs[0]).exists(), log.files
        finally:
            os.chdir(cwd)
            for k, v in env_old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        assert OLD_PMF in STORE.VERIFY_SHARED, "옛 판(D-507 전)이 남긴 공용 파일 = 계정 파일 목록에서 뺌"
        (ver / "가-나-a.json").write_text("{}", encoding="utf-8")
        assert [p.name for p in STORE.verify_account_files(ver)] == ["가-나-a.json"]
    ok("공용 파일(지연 분포)이 있어도 정산 집계 끝까지 · 계정 파일만 검증 자료로 읽음")


def p79_evidence_order_least_recent_first():
    print("[P79] T-195 자동 증빙 순서 = 증빙을 한 번도 시도 안 한 계정 먼저(회차 순서 그대로) → 마지막 시도가 오래된 계정 순"
          " — 매 회차 같은 실패 계정부터 다시 돌아 뒤 13계정이 사흘째 차례가 안 오던 결함(output48 11-25~27)")
    import json
    from datetime import date as D, datetime as DT
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_dl_accounts as ACCTS
    import settlement_dl_core as CORE
    import settlement_dl_rounds as ROUND
    import settlement_dl_watch as WATCH
    from coupang_analytics import settlement_evidence as EV
    with tempfile.TemporaryDirectory() as tmp:
        ev = Path(tmp)

        def tried(label, at):
            f = EV.account_folder(ev, label)
            f.mkdir(parents=True)
            (f / EV.RESULT).write_text(json.dumps({"시각": at, "단계": {}, "완료": False}), encoding="utf-8")
        tried("갑-오늘실패-a1", "2026-11-27 15:00")
        tried("을-그제실패-a2", "2026-11-25 10:00")
        tried("병-어제실패-a3", "2026-11-26 14:00")
        accts = ["갑-오늘실패-a1", "을-그제실패-a2", "정-처음-a4", "병-어제실패-a3", "무-처음-a5"]
        got = _patched([(CORE, "EVIDENCE_DIR", ev), (ROUND, "PASS_ACCOUNTS", accts), (ACCTS, "name_of", lambda a: a)],
                       lambda: WATCH._evidence_targets_auto(DT(2026, 11, 28, 9, 0), D(2026, 1, 1)))
        assert got == ["정-처음-a4", "무-처음-a5", "을-그제실패-a2", "병-어제실패-a3", "갑-오늘실패-a1"], got
    ok("처음 계정 먼저(회차 순서) → 마지막 시도 오래된 순 · 오늘 실패한 계정은 다음 회차 맨 뒤")


def p80_vat_requested_stall_not_blocking():
    print("[P80] T-198 ① 요청한 부가세 상세가 쿠팡에서 오래 'WAIT' = 기다림 한도(요청 뒤 3시간) 넘으면 회차 완료 판단에서 뺌 →"
          " 회차 '완료'·정산서 배치 진행 · 그 건은 다음 회차에 받기 · 남은 소급에 '부가세 상세 생성 지연 N건' 표시"
          " (output49 11-28 dioreum25·dntjr2kr 8건 17시간 WAIT → 24:00 까지 '완료' 못 함 · 정산서 배치 안 돎)")
    import os
    from datetime import datetime as RealDT
    from types import SimpleNamespace
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_dl_accounts as ACCTS
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE
    import settlement_dl_rounds as ROUND
    from coupang_analytics import settlement_jobs as SJ
    from coupang_analytics import settlement_retry as TR
    from coupang_analytics import settlement_runlog as RLG
    from coupang_analytics import settlement_watch as W
    a, b = "가-유통-a1", "나-온라인-b1"
    vat = lambda acct, m, at: SJ.Job(acct, "윙", SJ.DOC_KIND, "윙부가세상세", f"2026-{m:02d}-01", f"2026-{m:02d}-28",  # noqa: E731
                                     f"2026-{m:02d}-28", status=SJ.ST_REQUESTED, requested_at=at, attempts=1)
    settle_req = SJ.Job(a, "윙", "주정산", "주문상세", "2026-11-10", "2026-11-16", "2026-11-20", status=SJ.ST_REQUESTED,
                        requested_at="2026-11-28T09:58:00", attempts=1)
    accts = [SimpleNamespace(nm=a, account_id="a1"), SimpleNamespace(nm=b, account_id="b1")]

    class FakeDT(RealDT):
        @classmethod
        def now(cls, tz=None):
            return RealDT(2026, 11, 28, 23, 47)
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            Path("output").mkdir()
            jobs_p = Path(tmp) / "_요청기록.json"
            tries = TR.Tries(Path(tmp) / "로그", "2026-11-28T00:10:00", line=lambda m: None)
            tries.begin_pass("p5")

            def after(js):
                SJ.save_jobs(jobs_p, js)
                ROUND._plan_rest({}, False, RLG.RunLog(tmp, now=FakeDT.now(), echo=lambda m: None))
                pending = ROUND._pending_jobs()
                return pending, dict(ROUND.REST_PLAN), W.plan_after_pass(False, ROUND._work_left(False, 0, pending, 0), pending, 0)
            pat = [(CORE, "TRIES", tries), (CORE, "JOBS", jobs_p), (ACCTS, "name_of", lambda x: x.nm), (ROUND, "PASS_ACCOUNTS", accts),
                   (ROUND, "PHASE_DONE", {"정기": {a, b}, "소급": {a, b}}), (ROUND, "REST_PLAN", {}), (CORE, "datetime", FakeDT)]
            stalled = [vat(a, m, f"2026-11-28T09:5{m - 7}:00") for m in range(7, 11)] + [vat(b, 7, "2026-11-28T10:06:55")]
            pending, rest, (act, why) = _patched(pat, lambda: after(stalled))
            assert (pending, rest, act) == (0, {}, "done"), (pending, rest, act, why)   # 옛 코드 = 5 · {a·b: 받기} · later(24:00)
            # 한도 안(요청 1시간 뒤) 부가세 상세 · 정산 파일(정산서가 읽음 — 한도 없음) = 그대로 기다림(거짓 완료 없음)
            for extra in (vat(a, 11, "2026-11-28T22:47:00"), settle_req):
                pending, rest, (act, why) = _patched(pat, lambda: after(stalled + [extra]))
                assert (pending, rest, act) == (1, {a: {"받기"}}, "later"), (extra.kind, pending, rest, act)
            # 남은 소급에 보임(조용히 사라지지 않음)
            lg = RLG.RunLog(Path(tmp), echo=lambda m: None)
            _patched(pat + [(CORE, "LOG", lg), (CORE, "VERIFY", Path(tmp) / "v"), (COLL, "_sales_left", lambda *x: None),
                            (COLL, "_rg_vendor", lambda *x: "")],
                     lambda: COLL._backlog_left(accts, SimpleNamespace(start=D("2026-01-01"))))
            assert lg.left.get((a, "부가세 상세 생성 지연(다음 회차)")) == (4, "건"), lg.left
            assert "부가세 상세 생성 지연(다음 회차) 5건(2계정)" in RLG.result_block(lg)[-1], RLG.result_block(lg)[-1]
        finally:
            os.chdir(cwd)
    ok("요청 3시간 넘은 부가세 상세 WAIT = 완료 판단에서 뺌(회차 완료) · 한도 안·정산 파일 = 기다림 · 남은 소급에 '생성 지연' 표시")


class _EvLoc:
    """증빙 화면 가짜 locator — 이름·개수·누름 기록(page.clicked). filter/last/first = 같은 모양 유지."""
    def __init__(self, page, name, n=1, texts=()):
        self.page, self.name, self.n, self.texts = page, name, n, list(texts)
        self.first = self.last = self

    def count(self):
        return self.n

    def filter(self, **kw):
        return self

    def click(self, **kw):
        self.page.clicked.append(self.name)

    def inner_text(self):
        return " ".join(self.texts)

    def select_option(self, **kw):
        self.page.clicked.append(f"{self.name}={kw}")

    def all_inner_texts(self):
        return self.texts

    def get_by_role(self, role, name="", exact=False):
        return self.page.role(self, role, name)

    def locator(self, sel):
        return self.page.sub(self, sel)


def p81_evidence_popup_and_wallet_pages():
    print("[P81] T-198 ②③ 증빙 화면 — ② 판매분석 '엑셀 다운로드'를 BI 공지 덮개가 막음(output49 22계정) = 공지가 보이면 클릭 직전 '확인'만"
          " 눌러 닫음('다시 보지 않기' 안 누름 · collector 안 고침) · 그래도 막히면 덮개 글자 기록 · ③ 로켓그로스 월렛 쪽 번호 = 내역 창 안"
          " 보이는 것만(output49 10계정 머리줄 알림 수 '3'·숨은 '2' 를 누름)")
    from coupang_analytics import collector_report as CR
    from coupang_analytics import settlement_evidence_web as EW
    beta = "베타 버전 출시"                                   # BI 공지 표지(settlement_screen_view SV-BI-SUB · nicoable 11-23 실측)

    class Page:
        def __init__(self, popup=True):
            self.clicked, self.handlers, self.removed, self.popup, self.logs = [], {}, [], popup, []

        def get_by_text(self, t, exact=False):
            return _EvLoc(self, f"글자:{t}", n=1 if (t != beta or self.popup) else 0)

        def add_locator_handler(self, loc, fn, **kw):
            self.handlers[loc.name] = fn

        def remove_locator_handler(self, loc):
            self.removed.append(loc.name)

        def locator(self, sel, **kw):
            if sel == "div":                              # 누르면 닫힘(T-200 ① 보이는 공지를 다 닫을 때까지 셈)
                return _EvLoc(self, "공지상자", n=0 if "공지상자>button:확인" in self.clicked else 1,
                              texts=["베타 버전 출시", "다시 보지 않기", "확인"])
            if sel == "[class*=modal]":
                return _EvLoc(self, "내역창", texts=["1", "2", "3"])
            if sel.startswith("xpath=//"):
                return _EvLoc(self, "머리줄알림수")          # 화면 전체에서 찾으면 첫 일치 = 머리줄(실측 hk66597582)
            if sel == "select":
                return _EvLoc(self, "기간", texts=["1개월", "전체"])
            return _EvLoc(self, sel, n=0)

        def sub(self, parent, sel):
            if parent.name == "내역창" and sel.startswith("xpath=.//"):
                return _EvLoc(self, f"창안{sel.split(chr(39))[1]}쪽")
            if parent.name == "기간":
                return _EvLoc(self, "기간칸", texts=["1개월", "전체"])
            return _EvLoc(self, f"{parent.name}>{sel}", texts=parent.texts)

        def role(self, parent, role, name):
            return _EvLoc(self, f"{parent.name}>{role}:{name}")

        def get_by_role(self, role, name="", exact=False):
            return _EvLoc(self, f"{role}:{name}")

        url = "https://wing.coupang.com/tenants/business-insight/sales-analysis"

        def evaluate(self, js, arg=None):
            if js == getattr(EW, "_MENU_TEXTS", 0):
                return ["판매분석"]
            return ["_overlay_1lrpb_1 | 베타 버전 출시 다시 보지 않기 확인"] if js == getattr(EW, "_OVERLAY_TEXT", 0) else None

        def screenshot(self, path):
            Path(path).write_bytes(b"png")

    def fake_download(page, f, t, out_dir, log, menu):     # Playwright 처럼: 덮개가 보이면 등록된 처리기를 먼저 부르고, 없으면 클릭 막힘
        if page.popup:
            fn = page.handlers.get(f"글자:{beta}")
            if not fn:
                raise RuntimeError('<div class="_overlay_1lrpb_1"></div> intercepts pointer events')
            fn()
            page.popup = False
        got = Path(out_dir) / "x" / "a.xlsx"
        got.parent.mkdir(parents=True)
        got.write_bytes(b"x")
        return got
    with tempfile.TemporaryDirectory() as tmp:
        pg = Page()
        T = type("T", (), {"log": staticmethod(pg.logs.append)})
        b = type("B", (), {"page": pg})()
        olds = (CR.download_report, EW.time.sleep)
        CR.download_report, EW.time.sleep = fake_download, (lambda s: None)
        try:
            dst = EW._sales_one(T, b, D("2026-01-01"), D("2026-01-31"), "기간별 판매", "기간별판매", Path(tmp))
            assert dst.exists() and pg.clicked == ["공지상자>button:확인"], pg.clicked   # 옛 코드 = 3번 막힘 → RuntimeError
            assert pg.removed == [f"글자:{beta}", EW.OVERLAY_SEL] and any("공지 창 닫음" in m for m in pg.logs), (pg.removed, pg.logs)
            # 처리기가 못 닫는 다른 덮개 = 3번 실패 · 덮개 글자가 기록에 남음(원인 확인용)
            CR.download_report = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("<div class=x> intercepts pointer events"))
            pg2 = Page(popup=False)
            T2 = type("T", (), {"log": staticmethod(pg2.logs.append), "BASE": Path(tmp)})   # 3번째 막힘 = 화면 캡처(T-200 ①)
            expect(RuntimeError, lambda: EW._sales_one(T2, type("B", (), {"page": pg2})(), D("2026-01-01"), D("2026-01-31"),
                                                       "기간별 판매", "기간별판매", Path(tmp)), "막힘 3번 = 실패")
            assert sum("덮개: _overlay_1lrpb_1" in m for m in pg2.logs) == 3 and pg2.removed, pg2.logs
        finally:
            CR.download_report, EW.time.sleep = olds
    ok("판매분석 공지 덮개 = '확인'만 눌러 닫고 받음 · 처리기 해제 · 못 닫는 덮개 = 덮개 글자 기록 후 실패")

    with tempfile.TemporaryDirectory() as tmp:
        pg = Page(popup=False)
        T = type("T", (), {"goto": staticmethod(lambda b, url, label: None), "log": staticmethod(pg.logs.append)})
        b = type("B", (), {"page": pg})()
        pg.keyboard = type("K", (), {"press": staticmethod(lambda k: None)})()
        olds = (EW._pdf, EW.time.sleep)
        pdfs: list = []
        EW._pdf, EW.time.sleep = (lambda b_, p_, dst, wide=True: pdfs.append(dst.name)), (lambda s: None)
        try:
            res = EW.wallet(T, b, "휴라엘", Path(tmp))
        finally:
            EW._pdf, EW.time.sleep = olds
        assert res["결과"] == "정상" and len(pdfs) == 3, (res, pdfs)
        assert [c for c in pg.clicked if "쪽" in c or "머리줄" in c] == ["창안2쪽", "창안3쪽"], pg.clicked   # 옛 코드 = 머리줄알림수
    ok("월렛 쪽 번호 = 내역 창 안에서만 누름(머리줄 알림 수 안 누름) · 3쪽 PDF 3개")


def p82_ads_failed_month_not_blocking_older():
    print("[P82] T-198 ⑤ 정기 광고비 — 한 달만 매일 실패해도 더 옛 달은 받음(실패 달 건너뛰고 옛 달 · 받은 달 예산 그대로 · 실패도 예산만큼에서"
          " 멈춤) · 한 달이라도 받았으면 진행 달도 받음(output49 hellojin 202610 500 매일 → 광고정산 0달 · hk66597582 202606 HTML)")
    from coupang_analytics import settlement_ads as AD
    from coupang_analytics import settlement_wing_api as API
    bad = {20261001}

    def call(method, path, body):
        q, v = body["query"], body.get("variables") or {}
        if v.get("startDate") in bad:
            raise API.SiteChangedError("ServerBusy: /marketing-reporting/v2/graphql → 500")
        if "getDailySettlement" in q:
            return {"data": {"getDailySettlement": {"summary": {}, "items": []}}}
        if "getCampaignList" in q:
            return {"data": {"getCampaignList": []}}
        raise AssertionError(q)
    with tempfile.TemporaryDirectory() as d:
        got = []
        for day in ("2026-11-21", "2026-11-22", "2026-11-23"):
            s = AD.collect(call, lambda url: b"PK", Path(d), "h-hellojin", D("2026-06-01"), D(day))
            got.append((s["캠페인 없음"], [x[:11] for x in s["실패"]], s["진행 달"]))
        months = sorted(p_.name[-11:-5] for p_ in Path(d).glob("*_광고정산_*.json"))
        assert months == ["202606", "202607", "202608", "202609"], (months, got)     # 옛 코드 = 0달(202610 에서 매일 멈춤)
        assert got[0] == (["202609", "202608"], ["광고센터 202610"], ["202611"]), got[0]
        # 광고센터 전체가 안 될 때 = 실패 예산(2달)에서 멈춤 · 진행 달 안 부름(D-245 그대로)
        bad.update({20260901, 20260801, 20260701, 20260601, 20261101})
    with tempfile.TemporaryDirectory() as d:
        s = AD.collect(call, lambda url: b"PK", Path(d), "x-down", D("2026-06-01"), D("2026-11-21"))
        assert [x[:11] for x in s["실패"]] == ["광고센터 202610", "광고센터 202609"] and s["진행 달"] == [], s
    ok("한 달 계속 실패해도 옛 달 받음(3일 4달) · 한 달이라도 받으면 진행 달 · 전체 안 되면 2달 실패에서 멈춤")


def p83_evidence_cause_records():
    print("[P83] T-198 ④⑥ 증빙 원인 기록(동작은 그대로) — ④ 광고센터 '광고보고서' 글자 없음(13계정) = 주소·보이는 메뉴 글자·화면 캡처를"
          " 정산/로그/증빙_원인기록 에 남기고 오류에 경로 · ⑥ 우대수수료 환급 20분 뒤 안 끝난 줄 = 상태·요청 시각·조건을 로그·결과에")
    import json
    from playwright.sync_api import TimeoutError as PwTimeout
    from coupang_analytics import settlement_evidence_web as EW
    with tempfile.TemporaryDirectory() as tmp:
        class Q:
            url = "https://advertising.coupang.com/marketing/dashboard/sales"

            def get_by_text(self, t, exact=False):
                class L:
                    first = None

                    def click(self, timeout=None):
                        raise PwTimeout(f"waiting for get_by_text({t!r})")
                L.first = L()
                return L()

            def evaluate(self, js, arg=None):
                assert js == EW._MENU_TEXTS
                return ["광고 관리", "리포트", "광고 관리"]

            def screenshot(self, path):
                Path(path).write_bytes(b"png")
        logs: list = []
        T = type("T", (), {"BASE": Path(tmp), "log": staticmethod(logs.append)})
        olds = (EW.open_adcenter, EW.time.sleep)
        EW.open_adcenter, EW.time.sleep = (lambda T_, b, label: Q()), (lambda s: None)
        try:
            try:
                EW._open_adcenter(T, None, "가-유통-woolins")
                raise AssertionError("오류가 나야 함")
            except RuntimeError as exc:
                msg = str(exc)
        finally:
            EW.open_adcenter, EW.time.sleep = olds
        rec = sorted((Path(tmp) / "로그" / "증빙_원인기록").glob("광고센터_광고보고서없음_woolins_*.json"))
        assert "'광고보고서' 글자 없음" in msg and len(rec) == 1 and str(rec[0]) in msg, (msg, rec)
        assert json.loads(rec[0].read_text(encoding="utf-8")) == {"주소": Q.url, "보이는 글자": ["광고 관리", "리포트"]}
        assert rec[0].with_suffix(".png").exists()
    ok("광고센터 '광고보고서' 없음 = 주소·메뉴 글자·캡처 기록 · 오류에 경로(옛 = Timeout 만)")

    mine = [{"status": "FINISHED", "excelType": EW.REFUND_EXCEL, "startedAt": "2026-11-28T13:27:00", "jsonItems": "{}",
             "downloadUrl": "u"}] * 2 + [{"status": "WAIT", "excelType": EW.REFUND_EXCEL, "startedAt": "2026-11-28T13:27:30",
                                         "jsonItems": '{"from":"2026-11-01","to":"2026-11-27"}'}]
    assert EW.refund_unfinished(mine[:2], 2) == ""
    assert EW.refund_unfinished(mine, 4) == 'WAIT·2026-11-28T13:27:30·{"from":"2026-11-01","to":"2026-11-27"} / 목록에 없음 1건'
    with tempfile.TemporaryDirectory() as tmp:
        logs = []
        T = type("T", (), {"goto": staticmethod(lambda b, url, label: None), "log": staticmethod(logs.append),
                           "api": staticmethod(lambda b, label, m, path: mine), "_get_bytes": staticmethod(lambda b, url: b"x")})
        sleep, EW.time.sleep = EW.time.sleep, (lambda s: None)
        olds_name, EW.EV.refund_file_name = EW.EV.refund_file_name, (lambda items, at: f"환급_{at[-8:-3].replace(':', '')}.xlsx")
        try:
            res = EW.refund_fetch(T, None, "x", {"요청": 3, "t0": "2026-11-28T13:26:00"}, Path(tmp), wait_min=2)
        finally:
            EW.time.sleep, EW.EV.refund_file_name = sleep, olds_name
        assert res["결과"] == "실패" and "안 끝남: WAIT·2026-11-28T13:27:30" in res["내용"], res
        assert any("환급 안 끝난 줄 2분 뒤: WAIT" in m for m in logs), logs
    ok("우대수수료 환급 안 끝난 줄 = 상태·요청 시각·조건 기록(옛 = '받음 N−1' 만)")
