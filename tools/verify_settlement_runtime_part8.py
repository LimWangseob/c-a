"""정산 런타임 검증 — p71_wait_rest_open_to_transfer ~ p75_stale_fail_evidence_cleared (5개).

verify_settlement_runtime_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_settlement_runtime_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_runtime_common import D, _patched, ok  # noqa: E402

import sys
import tempfile
from datetime import date
from pathlib import Path


def p71_wait_rest_open_to_transfer():
    print("[P71] 대기 바퀴 사이 20분 쉼 = 셀독전환이 계정 시작 가능(쉼 표시) · 바퀴 도는 중·5분 다시 시도 쉼 = 지금처럼 기다림 · "
          "남은 표시 = 새 watch 가 시작 때 지움 · 끝나면 없음 · 이중 watch 막기(잠금) 그대로(D-375 B1)")
    import os
    from datetime import datetime as RealDT, timedelta
    from types import SimpleNamespace
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_dl_core as CORE
    import settlement_dl_rounds as ROUND
    import settlement_dl_session as SESS
    import settlement_dl_watch as WATCH
    from coupang_analytics import settlement_retry as TR
    from coupang_analytics import settlement_runlog as RLG
    from coupang_analytics import settlement_watch as W
    from coupang_analytics import transfer_login as TL
    from coupang_analytics.registry_lock import RegistryLockError, registry_lock
    clock = {"now": RealDT(2026, 11, 21, 3, 0)}
    seen: list = []                               # (언제, 표시 있음, 전환 busy_reason)

    class FakeDT(RealDT):
        @classmethod
        def now(cls, tz=None):
            return clock["now"]

    def look(kind):
        seen.append((kind, TL.WATCH_REST.exists(), TL.busy_reason(now=lambda: clock["now"] + timedelta(seconds=1))))

    def fake_sleep(sec):
        look(f"쉼 {int(sec)}")
        clock["now"] += timedelta(seconds=max(sec, 1))

    def op(kind, fn):
        def run(args):
            look(kind)
            CORE.LOG = RLG.RunLog(CORE.BASE, now=clock["now"], echo=lambda m: None)
            CORE.LOG.heartbeat = lambda st, msg="", **k: None
            CORE.TRIES.begin_pass(f"p{len(seen)}")
            return fn()
        return run
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            Path("output").mkdir()
            W.mark_rest(RealDT(2026, 11, 21, 3, 15), TL.WATCH_REST, now=RealDT(2026, 11, 21, 2, 55))   # 죽은 watch 가 남긴 표시
            fails = {"n": 0}

            def wait_pass():                     # 대기 바퀴 3번째 = 서버 오류 1번(다시 시도 5분 쉼)
                fails["n"] += 1
                if fails["n"] == 3:
                    CORE.TRIES.fail("A", "받기", "504")
                return False, 0
            log0 = RLG.RunLog(CORE.BASE, now=clock["now"], echo=lambda m: None)
            log0.heartbeat = lambda st, msg="", **k: None
            args = SimpleNamespace(parent=0, ledger_synced=True, until="", until_at=None, hidden=False, manual=True)
            rc = _patched([(CORE, "datetime", FakeDT), (SESS.time, "sleep", fake_sleep),
                           (ROUND, "_one_pass", op("전체", lambda: (False, 0))), (ROUND, "_rest_pass", op("대기", wait_pass)),
                           (ROUND, "_pending_jobs", lambda: 1), (WATCH, "_between_passes", lambda: None),
                           (WATCH, "_evidence_sweep", lambda a, act: None), (CORE, "LOG", log0), (CORE, "TRIES", None)],
                          lambda: WATCH.cmd_watch(args))
            assert rc == 0 and clock["now"] >= RealDT(2026, 11, 22, 0, 0), (rc, clock)
            busy = "정산 자동 다운로드"
            first = seen[0]
            assert first[0] == "전체" and not first[1] and busy in first[2], f"시작 = 남은 표시 지움 · 바퀴 중 = 기다림: {first}"
            passes = [s for s in seen if s[0] in ("전체", "대기")]
            assert all(not m and busy in why for _, m, why in passes), f"바퀴 도는 중 = 표시 없음·기다림: {passes}"
            rests20 = [s for s in seen if s[0] == f"쉼 {ROUND.WATCH_PENDING_SEC}"]
            assert len(rests20) > 10 and all(m and why == "" for _, m, why in rests20), f"20분 쉼 = 계정 시작 가능: {rests20[:3]}"
            rests5 = [s for s in seen if s[0] == f"쉼 {ROUND.WATCH_POLL_SEC}"]
            assert rests5 and all(not m and busy in why for _, m, why in rests5), f"5분 다시 시도 쉼 = 기다림: {rests5}"
            assert not TL.WATCH_REST.exists() and TL.busy_reason() == "", "끝나면 표시 없음·잠금 풀림"
            with registry_lock(TL.BUSY_LOCKS[1], wait_sec=0):     # 이중 실행 막기 = 그대로(쉬는 중에도 잠금은 쥠)
                try:
                    with registry_lock(TL.BUSY_LOCKS[1], wait_sec=0):
                        raise AssertionError("잠금이 두 번 잡힘")
                except RegistryLockError:
                    pass
            assert Path(CORE.BASE / "_잠금" / "_watch.lock") == TL.BUSY_LOCKS[1] and TL.WATCH_REST.parent == CORE.BASE / "_잠금"
            (Path(CORE.BASE) / "로그" / TR.STATE_NAME).unlink(missing_ok=True)
        finally:
            os.chdir(cwd)
    ok("시작 = 남은 표시 지움 · 전체·대기 바퀴 도는 중 = 표시 없음(전환 기다림) · 20분 쉼 = 표시(전환 계정 시작) · 5분 다시 시도 쉼 = "
       "기다림 · 끝나면 표시 없음 · 같은 잠금 경로")


def p72_rest_pass_left_work_only():
    print("[P72] 남은 일 바퀴(D-382 · 소유자 11-23 '1~6 전부 수용') — 회차 첫 바퀴 뒤 = 오류 남은 계정의 오류 단계만 · 못 끝낸 정기·소급"
          " = 전부 · 생성 대기 = 받기 · 정기 = 회차 첫 바퀴 1번 · 새 요청 0 = 90초 안 기다림 · 3번 규칙·끝 문구 그대로")
    import contextlib
    from datetime import datetime as RealDT, timedelta
    from types import SimpleNamespace
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_download as TD
    import settlement_dl_accounts as ACCTS
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE
    import settlement_dl_fetch as FETCH
    import settlement_dl_rounds as ROUND
    import settlement_dl_session as SESS
    import settlement_dl_stats as STATS
    from coupang_analytics import settlement_jobs as SJ
    from coupang_analytics import settlement_retry as TR
    from coupang_analytics import settlement_runlog as RLG
    from coupang_analytics import settlement_wing_api as API
    CYC = "2026-11-22T00:10:00"
    RealLog = RLG.RunLog

    class Acc:
        def __init__(self, i):
            self.account_id, self.label = i, i

    def world(tmp, ids, **beh):
        """가짜 쿠팡(계정·단계별 동작) + 실제 _one_pass/_rest_pass/_run_accounts/cmd_run/cmd_backfill/_plan_rest."""
        B = {k: set() for k in ("busy", "pw", "otp", "block", "srv", "boom", "ads_fail", "docs_fail", "dl_fail")}
        B.update({"asked": {}, "days": {}, "left": {}}, **beh)
        calls: list = []
        sleeps: list = []
        clock = {"t": RealDT(2026, 11, 22, 1, 0)}
        tries = TR.Tries(Path(tmp) / "로그", CYC, line=lambda m: None)

        def runlog(base, **k):                     # 바퀴마다 다른 실행ID(같은 초 = 같은 바퀴로 세지 않게)
            clock["t"] += timedelta(minutes=7)
            return RealLog(base, now=clock["t"], echo=lambda m: None)

        @contextlib.contextmanager
        def session(a, hidden, until=None):
            n = a.account_id
            calls.append((n, "로그인"))
            if n in B["busy"]:
                raise CORE.SessionSkip("이 계정 Chrome 이 계속 실행 중")
            for key, kind in (("pw", TR.PASSWORD), ("otp", TR.HUMAN), ("block", TR.BLOCK)):
                if n in B[key]:
                    raise CORE.SessionSkip(f"로그인 실패({key})", kind)
            CORE._try_ok(n, "로그인")
            yield None

        def step(name, fn=None):
            def run(a, *rest):
                calls.append((a.account_id, name))
                return fn(a.account_id) if fn else None
            return run

        def request(n):
            if n in B["srv"]:
                raise API.ServerBusy("/tenants/x → 504 서버 일시 오류")
            if n in B["boom"]:
                raise RuntimeError("표 머리글 없음")
            return B["asked"].get(n, 0)

        def download(n):
            if n in B["dl_fail"]:
                CORE._try_fail(n, "받기 윙 주정산·정산", "SiteChangedError: 파싱", "정산일 2026-11-21")

        def ads(n):
            if n in B["ads_fail"]:
                CORE._try_fail(n, "광고비", "ServerBusy 500", "광고비·밀크런 원천")
            else:
                CORE._try_ok(n, "광고비", "광고비·밀크런 원천")

        def sales(n):
            CORE.LOG.remaining(n, "판매분석", B["left"].get(n, 0), "일")
            return B["days"].get(n, 0)

        def docs(n):
            if n in B["docs_fail"]:
                CORE.TRIES.fail(n, "월자료 주문별매출", "SiteChangedError: 맞지 않음", "202609")
            CORE.LOG.remaining(n, "월자료", 0, "달")
            return 0
        args = SimpleNamespace(start=D("2026-01-01"), end=D("2026-11-22"), until="", until_at=None, hidden=True, dry_run=False,
                               cap=99, command="watch", cycle_since=CYC)
        accts = [Acc(i) for i in ids]
        pat = [(SESS, "session", session), (ACCTS, "name_of", lambda a: a.account_id), (CORE, "TRIES", tries), (CORE, "LOG", None),
               (CORE, "BASE", Path(tmp)), (CORE, "JOBS", Path(tmp) / "_요청기록.json"), (ROUND, "PASS_ACCOUNTS", []),
               (ROUND, "PHASE_DONE", {"정기": set(), "소급": set()}), (ROUND, "REST_PLAN", {}), (ROUND, "CYCLE", RLG.Totals()),
               (TD.RL, "RunLog", runlog), (ACCTS, "load_accounts", lambda only: list(accts)), (CORE, "_mem", lambda *a, **k: None),
               (CORE, "MEMLOG", SimpleNamespace(around=lambda *a, **k: contextlib.nullcontext())),
               (STATS, "_stats_in_child", lambda: calls.append(("(전체)", "집계"))), (COLL, "_backlog_left", lambda accts, args: None),
               (SESS.time, "sleep", sleeps.append),
               (FETCH, "cmd_request", step("조회", request)), (FETCH, "cmd_download", step("받기", download)),
               (COLL, "collect_verify", step("검증")), (COLL, "collect_ads", step("광고", ads)),
               (COLL, "collect_sales", step("판매분석", sales)), (COLL, "collect_docs", step("월자료", docs)),
               (COLL, "request_docs", step("월자료요청", lambda n: 0))]
        return B, calls, sleeps, args, pat

    last: dict = {}

    def run(pat, kinds):
        """kinds 순서대로 바퀴 → [(그 바퀴 부른 것, 그 뒤 다시 시도 수, 그 뒤 계획)] · 마지막 바퀴 기록 = last['log']."""
        def go():
            out = []
            for k in kinds:
                n0 = len(calls)
                (ROUND._one_pass if k == "전체" else ROUND._rest_pass)(args)
                out.append((calls[n0:], ROUND._retry_count(), {n: set(s) for n, s in ROUND.REST_PLAN.items()}))
            last["log"] = CORE.LOG
            return out
        return _patched(pat, go)

    def after(pat, fn):                              # 마지막 바퀴 기록으로 fn(끝 문구·다시 계획)
        return _patched(pat + [(CORE, "LOG", last["log"])], fn)
    FULL_A = [("A", "로그인"), ("A", "조회"), ("A", "받기"), ("A", "검증"), ("A", "광고")]
    BACK_A = [("A", "로그인"), ("A", "판매분석"), ("A", "월자료"), ("A", "월자료요청")]

    # 1·9 월자료 실패 → 다음 바퀴 = A 의 월자료만(조회·90초·광고·판매분석 0번 · B·C 로그인 0) · 성공하면 남은 일 없음
    with tempfile.TemporaryDirectory() as tmp:
        B, calls, sleeps, args, pat = world(tmp, ["A", "B", "C"], docs_fail={"A"})
        (full, r1, p1), = run(pat, ["전체"])
        assert ("B", "조회") in full and ("C", "판매분석") in full and 90 not in sleeps, (full, sleeps)   # E: 새 요청 0 = 안 기다림
        assert r1 == 1 and p1 == {"A": {"월자료"}}, (r1, p1)
        B["docs_fail"].clear()
        (rest, r2, p2), = run(pat, ["남은 일"])
        assert rest == [("A", "로그인"), ("A", "월자료")] and r2 == 0 and p2 == {}, (rest, r2, p2)
    ok("월자료 실패 → 다음 바퀴 = 그 계정 월자료만(다른 계정 로그인 0 · 정산 일정 조회·90초·광고·판매분석 0) · 성공 = 남은 일 없음")

    # 2 광고비 실패 → 광고만 · 3 받기 파싱 오류 → 받기만 · 3번째 실패 뒤 그 회차 안 들어감
    with tempfile.TemporaryDirectory() as tmp:
        B, calls, sleeps, args, pat = world(tmp, ["A", "B"], ads_fail={"A"}, dl_fail={"B"})
        got = run(pat, ["전체", "남은 일", "남은 일", "남은 일"])
        assert got[1][0] == [("A", "로그인"), ("A", "광고"), ("B", "로그인"), ("B", "받기")], got[1][0]
        assert got[2][0] == got[1][0] and got[3][0] == [] and [g[1] for g in got] == [2, 2, 0, 0], got   # 처음 + 다시 2번
        assert {e["시도"] for e in CORE.TR.Tries(Path(tmp) / "로그", CYC).items.values()} == {3}
    ok("광고비 실패 = 광고만 · 받기 실패 = 받기만 · 처음 + 다시 2번 뒤 그 회차 로그인 0(D-373 그대로)")

    # 4 정기 서버 오류 → 정기만(그 바퀴 소급은 끝남) · 정기 3번 = 바퀴 종류 상관없이 · 5 로그인 차단 → 정기+소급 전부
    with tempfile.TemporaryDirectory() as tmp:
        B, calls, sleeps, args, pat = world(tmp, ["A", "K", "C"], srv={"A"}, block={"K"})
        got = run(pat, ["전체", "남은 일"])
        assert got[0][2] == {"A": {"정기"}, "K": {"정기", "소급"}}, got[0][2]
        rest = got[1][0]
        assert rest[:2] == [("A", "로그인"), ("A", "조회")] and ("A", "판매분석") not in rest, rest
        assert rest[2:] == [("K", "로그인")] and ("C", "로그인") not in rest, rest
        B["srv"].clear()
        B["block"].clear()
        got = run(pat, ["남은 일"])
        assert got[0][0] == FULL_A + [("K", "로그인"), ("K", "조회"), ("K", "받기"), ("K", "검증"), ("K", "광고"),
                                      ("K", "판매분석"), ("K", "월자료"), ("K", "월자료요청")] and got[0][2] == {}, got
    with tempfile.TemporaryDirectory() as tmp:
        B, calls, sleeps, args, pat = world(tmp, ["A"], srv={"A"})
        got = run(pat, ["전체", "남은 일", "남은 일", "남은 일"])
        assert [len([c for c in g[0] if c[1] == "조회"]) for g in got] == [1, 1, 1, 0] and got[3][2] == {}, got
        e = CORE.TR.Tries(Path(tmp) / "로그", CYC).items
        assert [(v["항목"], v["시도"], v["결과"]) for v in e.values()] == [("계정 처리(정기)", 3, TR.GIVE_UP)], e
    ok("정기 서버 오류 = 정기만(소급 끝남) · 정기 3번 = 전체·남은 일 바퀴 합쳐 3번 · 로그인 차단 = 정기+소급 전부")

    # 6 '사용 중'으로 정기 못 끝낸 계정(시도표 밖) + 다른 계정 오류 → 그 계정 = 정기+소급 전부 · 오류 계정 = 오류 단계만
    # 7 비밀번호 거부·2차 인증·3번 소진 = 남은 일 바퀴 로그인 0 · 끝 문구 '실패'에 그대로
    with tempfile.TemporaryDirectory() as tmp:
        B, calls, sleeps, args, pat = world(tmp, ["A", "U", "P", "H"], docs_fail={"A"}, busy={"U"}, pw={"P"}, otp={"H"})
        got = run(pat, ["전체"])
        assert got[0][2] == {"A": {"월자료"}, "U": {"정기", "소급"}}, got[0][2]
        B["busy"].clear()
        got = run(pat, ["남은 일"])
        assert got[0][0] == [("A", "로그인"), ("A", "월자료"), ("U", "로그인"), ("U", "조회"), ("U", "받기"), ("U", "검증"),
                             ("U", "광고"), ("U", "판매분석"), ("U", "월자료"), ("U", "월자료요청")], got[0][0]
        fails = after(pat, ROUND._watch_failures)
        assert {"P", "H"} <= set(fails), fails
    ok("사용 중으로 못 끝낸 계정 = 정기+소급 전부 · 오류 계정 = 그 단계만 · 비밀번호 거부·2차 인증 = 로그인 0·끝 문구에 남음")

    # 8 생성 대기 + 오류 = 한 바퀴에 같이(대기 계정 = 받기만 · 요청예정 = 요청 뒤 90초는 새 요청 있을 때만) · 12 'again' 뒤 = 정기 없음
    with tempfile.TemporaryDirectory() as tmp:
        B, calls, sleeps, args, pat = world(tmp, ["A", "W", "Q", "S"], docs_fail={"A"}, asked={"Q": 1},
                                            days={"S": 60}, left={"S": 30})
        got = run(pat, ["전체"])
        SJ.save_jobs(Path(tmp) / "_요청기록.json", [
            SJ.Job("W", "윙", "주정산", "정산", "2026-11-10", "2026-11-16", "2026-11-21", status=SJ.ST_REQUESTED, ref="r1"),
            SJ.Job("Q", "윙", "주정산", "정산", "2026-11-10", "2026-11-16", "2026-11-21", status=SJ.ST_PLANNED)])
        assert sleeps.count(90) == 1, sleeps                                  # 전체 바퀴 = 새 요청 있던 Q 만 90초(E)
        after(pat, lambda: ROUND._plan_rest({}, False, CORE.LOG))                   # 받을 파일이 생긴 뒤 다시 계획(같은 규칙)
        plan = after(pat, lambda: dict(ROUND.REST_PLAN))
        assert plan == {"A": {"월자료"}, "W": {"받기"}, "Q": {"받기"}, "S": {"소급"}}, plan   # S = 소급이 일했고 밀린 소급 남음(D)
        B["days"], sleeps[:] = {}, []
        got = run(pat, ["남은 일"])
        assert got[0][0] == [("A", "로그인"), ("A", "월자료"), ("W", "로그인"), ("W", "받기"), ("Q", "로그인"), ("Q", "조회"),
                             ("Q", "받기"), ("S", "로그인"), ("S", "판매분석"), ("S", "월자료"), ("S", "월자료요청")], got[0][0]
        assert sleeps.count(90) == 1 and not [c for c in got[0][0] if c[1] in ("검증", "광고")], (sleeps, got)   # 정기 = 첫 바퀴 1번
        B["asked"] = {}
        after(pat, lambda: ROUND._plan_rest({}, False, CORE.LOG))
        sleeps[:] = []
        got = run(pat, ["남은 일"])
        assert ("Q", "조회") in got[0][0] and 90 not in sleeps, (got, sleeps)   # 새 요청 0 = 안 기다림
    ok("생성 대기·요청예정·오류·밀린 소급 = 한 바퀴에 그 단계만 · 정기 다시 안 함 · 90초 = 새 요청 있을 때만")

    # 10 남은 일 바퀴가 연속 실패로 중단 = 못 간 계정 계획 그대로 다음 바퀴에
    with tempfile.TemporaryDirectory() as tmp:
        B, calls, sleeps, args, pat = world(tmp, ["X", "G", "Y", "Z"], docs_fail={"Z"}, boom={"X", "Y"})   # 전체 = G 가 사이(중단 아님)
        got = run(pat, ["전체", "남은 일"])
        assert got[0][2] == {"X": {"정기"}, "Y": {"정기"}, "Z": {"월자료"}}, got[0][2]
        assert [c for c in got[1][0] if c[1] == "로그인"] == [("X", "로그인"), ("Y", "로그인")], got[1][0]   # 연속 2계정 = 중단
        assert got[1][2] == {"X": {"정기"}, "Y": {"정기"}, "Z": {"월자료"}}, got[1][2]                     # Z = 그대로
    ok("남은 일 바퀴 중단 = 못 간 계정 계획 유지(다음 바퀴에)")


def p73_evidence_reuse_batch_abort():
    print("[P73] 증빙(D-383 · 소유자 11-23 E1 '수용임 … 매일 받는 자료에는 당연히 추가해서 받아야 함') — 원본 있으면 요청 안 함(정기 비용"
          " 리포트 복사·정기 받기 때 저장한 원본) · 20건마다 받기 · 응답 없음 = 그 계정 중단 · 회차 끝 받기 의심(D-339) 무인 1번")
    import contextlib
    import inspect
    from datetime import datetime as RealDT, timedelta
    from types import SimpleNamespace
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_dl_accounts as ACCTS
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE
    import settlement_dl_evidence as EVID
    import settlement_dl_fetch as FETCH
    import settlement_dl_rounds as ROUND
    import settlement_dl_session as SESS
    import settlement_dl_watch as WATCH
    from coupang_analytics import settlement_evidence as EV
    from coupang_analytics import settlement_files as SF
    from coupang_analytics import settlement_jobs as SJ
    from coupang_analytics import settlement_runlog as RLG
    NAME = "홍길동-가나-acc1"

    def job(ch, report, settle):
        return SJ.Job(NAME, ch, "주정산", report, "2026-03-02", "2026-03-08", settle)

    def fname(j):
        return SF.settle_file_name(NAME, D(j.settle_date), j.channel, j.kind, j.report, D(j.period_start), D(j.period_end))
    args = SimpleNamespace(start=D("2026-01-01"), end=D("2026-11-22"), until="", until_at=None, dry_run=False, cap=500)

    # E1·E2 — 증빙 정산 원본: 비용 리포트(정기 = 쿠팡 원본 그대로) 복사 · 정기 받기 때 저장한 원본 = 받음 · 그 밖만 요청
    with tempfile.TemporaryDirectory() as tmp:
        base, orig = Path(tmp) / "정산", Path(tmp) / "증빙" / EV.ORIG
        cost, wing_saved, wing_new = job("로켓그로스", "보관비", "2026-03-20"), job("윙", "주문상세", "2026-03-13"), \
            job("윙", "주문상세", "2026-03-20")
        jobs = [cost, wing_saved, wing_new]
        (base / "파일" / "비용").mkdir(parents=True)
        (base / "파일" / "비용" / fname(cost)).write_bytes(b"PK-cost-original")
        orig.mkdir(parents=True)
        (orig / fname(wing_saved)).write_bytes(b"PK-wing-original")
        asked: list = []
        pat = [(CORE, "JOBS", CORE.EVIDENCE_JOBS), (CORE, "ORIGINALS", orig), (CORE, "COSTS", base / "파일" / "비용"),
               (CORE, "LOG", RLG.RunLog(base, echo=lambda m: None)), (FETCH, "read_events", lambda *a, **k: []),
               (SJ, "plan_requests", lambda ev, js, **k: [j for j in js if j.status == SJ.ST_PLANNED]),
               (SJ, "save_jobs", lambda p, js: None), (FETCH, "_request_one", lambda b, j, n: asked.append(j) or "rid"),
               (SESS.time, "sleep", lambda s: None), (ACCTS, "name_of", lambda a: NAME)]
        n = _patched(pat, lambda: FETCH.cmd_request(SimpleNamespace(), None, args, jobs))
        assert asked == [wing_new] and n == 1, asked                                    # 요청 3 → 1
        assert (orig / fname(cost)).read_bytes() == b"PK-cost-original", "비용 리포트 = 원본 바이트 그대로 복사"
        assert cost.status == wing_saved.status == SJ.ST_DONE and wing_new.status == SJ.ST_REQUESTED
        asked.clear()
        for j in jobs:
            j.status = SJ.ST_PLANNED
        _patched(pat[:1] + [(CORE, "JOBS", Path(tmp) / "_요청기록.json")] + pat[2:],
                 lambda: FETCH.cmd_request(SimpleNamespace(), None, args, jobs))         # 정기(증빙 아님) = 지금 그대로 전부 요청
        assert asked == jobs, asked
    ok("증빙 정산 원본 = 정기 비용 리포트 복사·정기 받기 때 저장한 원본 = 요청 안 함 · 그 밖만 요청 · 정기 받기 요청은 그대로")

    # E3 — 증빙 = 요청 20건마다 90초 뒤 받기(요청 사이 간격 GAP_SEC 그대로) · 정기 = 지금처럼 전부 요청 뒤 한 번
    with tempfile.TemporaryDirectory() as tmp:
        seq: list = []
        js = [job("윙", "주문상세", f"2026-0{m}-1{d}") for m in (3, 4, 5) for d in range(7)]   # 21건
        pat = [(CORE, "JOBS", Path(tmp) / "_요청기록.json"), (CORE, "ORIGINALS", None), (CORE, "LOG", RLG.RunLog(tmp, echo=lambda m: None)),
               (FETCH, "read_events", lambda *a, **k: []), (SJ, "save_jobs", lambda p, x: None),
               (SJ, "plan_requests", lambda ev, x, **k: [j for j in x if j.status == SJ.ST_PLANNED]),
               (FETCH, "_request_one", lambda b, j, n: seq.append("요청") or "rid"),
               (SESS.time, "sleep", lambda s: seq.append(s) if s == 90 else seq.append("간격") if s >= 45 else None),
               (FETCH, "cmd_download", lambda *a: seq.append("받기")), (COLL, "collect_verify", lambda *a: None),
               (COLL, "collect_ads", lambda *a: None), (ACCTS, "name_of", lambda a: NAME)]
        _patched(pat, lambda: COLL.cmd_run(SimpleNamespace(), None, args, js, every=EVID.EVIDENCE_BATCH))
        cut = seq.index(90)
        assert EVID.EVIDENCE_BATCH == 20 and seq[:cut].count("요청") == 20 and seq[cut + 1] == "받기", seq[:cut + 2]
        assert seq[cut + 2:] == ["간격", "요청", 90, "받기"] and seq.count("받기") == 2, seq[cut:]
        assert all(seq[i] == "간격" for i in range(1, cut, 2)), "요청 사이 = GAP_SEC 그대로"
        for j in js:
            j.status = SJ.ST_PLANNED
        seq.clear()
        _patched(pat, lambda: COLL.cmd_run(SimpleNamespace(), None, args, js))          # 정기 = 지금 그대로
        assert seq.count("요청") == 21 and seq.count("받기") == 1 and seq[-2:] == [90, "받기"], seq[-4:]
    ok("증빙 = 20건마다 90초 뒤 받기(멈춤 시각에 걸려도 받은 파일 남음) · 요청 간격 그대로 · 정기 = 지금 그대로")

    # E4 — 증빙 단계 응답 없음(Failed to fetch) = 그 계정 증빙 중단(다음 단계 안 부름) · 그 밖 실패 = 기록하고 다음 단계(지금 그대로)
    with tempfile.TemporaryDirectory() as tmp:
        lg = RLG.RunLog(tmp, echo=lambda m: None)

        def boom(msg):
            def fn():
                raise RuntimeError(msg)
            return fn
        res = _patched([(CORE, "LOG", lg)], lambda: EVID._evidence_step(NAME, "판매분석 월별", boom("표 머리글 없음")))
        assert res["결과"] == EV.FAIL, res
        try:
            _patched([(CORE, "LOG", lg)], lambda: EVID._evidence_step(NAME, "정산 원본", boom("Page.evaluate: TypeError: Failed to fetch")))
            raise AssertionError("응답 없음인데 다음 단계로 감")
        except RuntimeError as exc:
            assert "Failed to fetch" in str(exc)
        assert any("이 계정 증빙 중단" in r["사유"] for r in lg.rows), lg.rows
    ok("증빙 응답 없음(Failed to fetch) = 그 계정 증빙 중단 · 그 밖 실패 = 기록 후 다음 단계")

    # D-339 무인 — 회차 정산 받기가 끝난 때 받기 의심·자동 다시 받기 1번(생성 대기로 바뀔 때 또는 완료 때 · 둘 다면 1번) · 공개 웹 안 읽음
    src = inspect.getsource(WATCH.cmd_watch)
    assert src.count("_cycle_sources(args)") == 2 and "source_checks(web=False)" in inspect.getsource(WATCH._cycle_sources)
    import os
    calls: list = []
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            Path("output").mkdir()
            for pend in (0, 1):
                clock = {"now": RealDT(2026, 11, 22, 3, 0)}

                class FakeDT(RealDT):
                    @classmethod
                    def now(cls, tz=None):
                        return clock["now"]

                def adv(sec):
                    clock["now"] += timedelta(seconds=max(sec, 1))
                left = {"n": pend * 2}

                def one(a):
                    left["n"] = max(0, left["n"] - 1)
                    return False, 0
                lg0 = RLG.RunLog(CORE.BASE, now=clock["now"], echo=lambda m: None)
                lg0.heartbeat = lambda *a, **k: None
                calls.clear()
                _patched([(CORE, "datetime", FakeDT), (SESS.time, "sleep", adv), (ROUND, "_one_pass", one), (ROUND, "_rest_pass", one),
                          (ROUND, "_pending_jobs", lambda: left["n"]), (WATCH, "_between_passes", lambda: None),
                          (WATCH, "_evidence_sweep", lambda a, act: calls.append("증빙")), (CORE, "LOG", lg0), (CORE, "TRIES", None),
                          (COLL, "source_checks", lambda web=True: calls.append(("받기 의심", web)))],
                         lambda: WATCH.cmd_watch(SimpleNamespace(parent=0, ledger_synced=True, until="", until_at=None, hidden=False,
                                                              manual=True)))
                want = [("받기 의심", False), "증빙"] + (["증빙"] if pend else [])
                assert calls == want, (pend, calls)
        finally:
            os.chdir(cwd)
    ok("받기 의심·다시받을목록 자동 다시 받기(D-339) = 무인 회차에서도 받기 끝난 때 1번(공개 웹 안 읽음 · 증빙 앞)")


def p74_restart_rest_and_finish_now():
    print("[P74] D-395(소유자 11-23 '1번은 정기 1번 유지, 2번은 즉시 종료로 반영해줘.') — ① 같은 회차에 정산을 다시 켜도 첫 바퀴 = "
          "남은 일 바퀴(계획·끝낸 단계 이어감 · 정기 다시 안 함) · 다른 회차·수동 '정산 시작' = 전체 바퀴 ② 남은 일·생성 대기·다시 시도 0 = "
          "쉼·빈 바퀴 없이 바로 완료")
    import os
    from datetime import datetime as RealDT, timedelta
    from types import SimpleNamespace
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_dl_core as CORE
    import settlement_dl_rounds as ROUND
    import settlement_dl_session as SESS
    import settlement_dl_watch as WATCH
    from coupang_analytics import settlement_retry as TR
    from coupang_analytics import settlement_runlog as RLG

    class Crash(BaseException):
        """가상 강제 종료(작업관리자·재부팅) — except Exception 에 안 잡힘."""

    def watch(start, one_pass, rest_pass, pending, *, manual=False):
        """가짜 시계로 cmd_watch 한 번 → (바퀴 [(종류, 시각, 그때 계획, 그때 끝낸 정기)], 마지막 상태, 끝 시각, 예외)."""
        clock = {"now": start}
        passes: list = []
        beats: list = []

        class FakeDT(RealDT):
            @classmethod
            def now(cls, tz=None):
                return clock["now"]

        def fake_sleep(sec):
            clock["now"] += timedelta(seconds=max(sec, 1))

        def op(kind, fn):
            def run(args):
                passes.append((kind, clock["now"], {n: set(v) for n, v in ROUND.REST_PLAN.items()}, set(ROUND.PHASE_DONE["정기"])))
                CORE.LOG = RLG.RunLog(CORE.BASE, now=clock["now"], echo=lambda m: None)
                CORE.LOG.heartbeat = lambda st, msg="", **k: beats.append((st, msg))
                CORE.TRIES.begin_pass(f"p{len(passes)}")
                clock["now"] += timedelta(minutes=3)
                return fn(len(passes))
            return run
        args = SimpleNamespace(parent=0, ledger_synced=True, until="", until_at=None, hidden=False, manual=manual)
        log0 = RLG.RunLog(CORE.BASE, now=clock["now"], echo=lambda m: None)
        log0.heartbeat = lambda st, msg="", **k: beats.append((st, msg))
        err = None
        try:
            _patched([(CORE, "datetime", FakeDT), (SESS.time, "sleep", fake_sleep), (ROUND, "_one_pass", op("전체", one_pass)),
                      (ROUND, "_rest_pass", op("남은 일", rest_pass)), (ROUND, "_pending_jobs", lambda: pending(len(passes))),
                      (WATCH, "_watch_wait_reason", lambda *a, **k: ("", None)), (WATCH, "_between_passes", lambda: None),
                      (WATCH, "_cycle_sources", lambda a: None), (WATCH, "_evidence_sweep", lambda a, act: None),
                      (CORE, "LOG", log0), (CORE, "TRIES", None)], lambda: WATCH.cmd_watch(args))
        except Crash as exc:
            err = exc
        return passes, (beats[-1] if beats else None), clock["now"], err

    def first_full(n):                                  # 회차 첫 바퀴: A·B 정기 끝 · A 파일 생성 대기(받기 남음)
        ROUND.PHASE_DONE["정기"].update({"A", "B"})
        ROUND.REST_PLAN.clear()
        ROUND.REST_PLAN["A"] = {"받기"}
        return False, 1

    def crash(n):
        raise Crash("가상 강제 종료")
    def kinds(ps):                                      # 실패 메시지 = 앞 6바퀴 종류·시각만
        return [(k, f"{t:%H:%M}") for k, t, *_ in ps[:6]] + ([f"… 총 {len(ps)}바퀴"] if len(ps) > 6 else [])
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            Path("output").mkdir()
            day1 = RealDT(2026, 11, 21, 2, 0)
            passes, last, end, err = watch(day1, first_full, crash, lambda n: 1)
            assert err is not None and [p[0] for p in passes] == ["전체", "남은 일"], kinds(passes)   # 남은 일 바퀴 도중 강제 종료
            # ① 같은 회차 다시 켬 = 첫 바퀴가 남은 일 바퀴 · 계획(A 받기)·끝낸 정기(A·B) 이어감
            got = {}

            def resumed(n):
                got["plan"], got["done"] = {k: set(v) for k, v in ROUND.REST_PLAN.items()}, set(ROUND.PHASE_DONE["정기"])
                ROUND.REST_PLAN.clear()
                return False, 1
            passes, last, end, err = watch(day1 + timedelta(minutes=10), first_full, resumed, lambda n: 0)
            assert [p[0] for p in passes] == ["남은 일"], kinds(passes)                        # 전체 바퀴(정기 다시) 없음
            assert got == {"plan": {"A": {"받기"}}, "done": {"A", "B"}}, got
            # 다른 회차(다음 날 00:10~) = 처음부터 전체 바퀴(시도 수와 같게 회차마다 0부터)
            (Path(CORE.BASE) / "로그" / TR.STATE_NAME).unlink(missing_ok=True)
            Path(ROUND.DONE_FILE).unlink(missing_ok=True)
            passes, last, end, err = watch(RealDT(2026, 11, 22, 2, 0), first_full, crash, lambda n: 1)
            assert [p[0] for p in passes][:1] == ["전체"] and passes[0][2] == {} and passes[0][3] == set(), kinds(passes)
            # 수동 '정산 시작'(D-354) = 같은 회차 기록이 있어도 전체 바퀴
            passes, last, end, err = watch(RealDT(2026, 11, 22, 3, 0), lambda n: (False, 0), crash, lambda n: 0, manual=True)
            assert [p[0] for p in passes] == ["전체"], kinds(passes)
        finally:
            os.chdir(cwd)
    ok("같은 회차 재시작 = 첫 바퀴 남은 일 바퀴(계획·끝낸 정기 이어감 · 정기 다시 안 함) · 다음 회차·수동 = 전체 바퀴")

    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            Path("output").mkdir()
            t0 = RealDT(2026, 11, 21, 2, 0)

            def all_got(n):                              # 이 바퀴에 마지막 파일을 받음(새로 한 일 1) · 남은 일 0
                ROUND.REST_PLAN.clear()
                return False, 1
            # ② 첫 바퀴에 다 받음 = 그 바퀴로 끝(빈 바퀴·1분 쉼 없음)
            passes, last, end, err = watch(t0, all_got, crash, lambda n: 0)
            assert err is None and [p[0] for p in passes] == ["전체"] and last[0] == "완료", (kinds(passes), last)
            assert end == t0 + timedelta(minutes=3), end
            # 생성 대기 20분 바퀴 뒤 마지막 파일을 받음 = 바로 완료(20분 쉼·0계정 바퀴 없음)
            (Path(CORE.BASE) / "로그" / TR.STATE_NAME).unlink(missing_ok=True)
            Path(ROUND.DONE_FILE).unlink(missing_ok=True)

            def waiting(n):
                ROUND.REST_PLAN.clear()
                ROUND.REST_PLAN["C"] = {"받기"}
                return False, 0
            seq = {1: first_full, 2: waiting, 3: all_got}
            passes, last, end, err = watch(t0, first_full, lambda n: seq[n](n), lambda n: 0 if n >= 3 else 1)
            assert [p[0] for p in passes] == ["전체", "남은 일", "남은 일"] and last[0] == "완료", (kinds(passes), last)
            assert end == passes[-1][1] + timedelta(minutes=3), (end, passes[-1][1])
            gaps = [b[1] - a[1] for a, b in zip(passes, passes[1:])]
            assert gaps[-1] == timedelta(minutes=23), gaps                     # 생성 대기 중 = 20분 간격 그대로
        finally:
            os.chdir(cwd)
    ok("남은 일·생성 대기·다시 시도 0 = 그 바퀴로 바로 완료(빈 바퀴·쉼 없음) · 생성 대기 중 20분 간격 그대로")


def p75_stale_fail_evidence_cleared():
    print("[P75] T-169 — 받은 달의 옛 실패 근거(_실패_주문별매출_YYYYMM.json)는 남기지 않음(output44 실측: 11-24 정상 받은 35달에 "
          "D-381 전 '1쪽 커서 빈칸' 실패 파일이 그대로) · 지우기 전 수집일별보관에 보관 · 아직 못 받은 달의 실패 파일은 그대로")
    import json
    import os
    from datetime import datetime

    from coupang_analytics import daily_snapshot as DS
    from coupang_analytics import settlement_docs as DOC
    from coupang_analytics import settlement_wing_api as API

    def no(*_a):
        return None
    with tempfile.TemporaryDirectory() as tmp:
        fo = Path(tmp)
        old = datetime(2026, 11, 20, 3, 0).timestamp()

        def fail_file(ym, *, mtime=old):
            p = fo / f"_실패_주문별매출_{ym}.json"
            p.write_text(json.dumps({"달": ym, "쪽 수(서버)": 3, "쪽별": [{"쪽": 1, "커서 빈칸": True}]}), encoding="utf-8")
            os.utime(p, (mtime, mtime))
            return p
        # 이미 받은 달(받은기록에 있음) + 옛 실패 파일 = output44 의 35달 모양
        (fo / DOC.LEDGER).write_text(json.dumps({"주문별매출": {"202610": "2026-11-16T02:55:52"}}), encoding="utf-8")
        stale = fail_file("202610")
        retry_ok = fail_file("202609")                                   # 옛날 실패 → 이번에 받음
        still = fail_file("202608")                                      # 옛날 실패 → 이번에도 실패
        untouched = fail_file("202601")                                  # 예산 밖(이번 회차에 안 부름)

        def fetch(kind, ym, f, t):
            if ym == "202608":
                raise API.SiteChangedError(f"{ym} 맞지 않음")
            return b"{}", "json", "0줄"
        r = DOC._Run(fo, no, (API.ApiBlocked,), lambda: datetime(2026, 11, 24, 9, 0))
        r.kind("주문별매출", date(2026, 11, 24), "2026-11-24T00:00:00", fetch, no)
        assert (fo / "주문별매출_202609.json").exists(), r.out
        assert not stale.exists() and not retry_ok.exists(), sorted(p.name for p in fo.iterdir())   # 옛 코드 = 둘 다 남음
        assert still.exists() and untouched.exists(), sorted(p.name for p in fo.iterdir())
        for p in (stale, retry_ok):
            kept = list((fo / DS.KEEP_DIRNAME / p.name).glob("2026-11-20*.json.gz"))
            assert len(kept) == 1, (p.name, kept)

        # 같은 날 실패 → 같은 날 다음 바퀴에 받음 = 같은 날 파일이어도 지우기 전에 보관(근거 안 잃음)
        today_ts = datetime(2026, 11, 24, 8, 0).timestamp()
        same_day = fail_file("202605", mtime=today_ts)                  # 첫 바퀴 예산(3달 = 09·07·06) 밖 달
        r = DOC._Run(fo, no, (API.ApiBlocked,), lambda: datetime(2026, 11, 24, 10, 0))
        r.kind("주문별매출", date(2026, 11, 24), "", fetch, no)
        assert (fo / "주문별매출_202605.json").exists() and not same_day.exists(), r.out
        assert len(list((fo / DS.KEEP_DIRNAME / same_day.name).glob("2026-11-24*.json.gz"))) == 1
        assert still.exists(), "이번에도 실패한 달은 남음"
    ok("받은 달 옛 실패 파일 = 보관 후 치움(받은기록에 있던 달·이번에 받은 달·같은 날) · 못 받은 달 실패 파일은 그대로")
