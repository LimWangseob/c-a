"""정산 런타임 검증 — p68_evidence_auto ~ p70_error_retry_three (3개).

verify_settlement_runtime_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_settlement_runtime_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_runtime_common import D, _patched, expect, ok  # noqa: E402

import sys
import tempfile
from pathlib import Path


def p68_evidence_auto():
    print("[P68] 자동 증빙(D-363·D-365) — 정산 '완료' 뒤 남은 시간만 · 회차 끝 40분 전부터 새 계정·새 단계 안 함 · 완료 계정도 "
          "매달 새 달분 · 같은 단계 2회차 연속 실패 = 확인 필요 · 정산 기록·원본 폴더 되돌림 · 검증·광고 포함(cmd_run)")
    import contextlib
    import inspect
    import json as _json
    import os
    from datetime import datetime as RealDT, timedelta
    from types import SimpleNamespace
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_download as TD
    import settlement_dl_accounts as ACCTS
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE
    import settlement_dl_evidence as EVID
    import settlement_dl_rounds as ROUND
    import settlement_dl_session as SESS
    import settlement_dl_transfer as TRANS
    import settlement_dl_watch as WATCH
    from coupang_analytics import settlement_evidence as EV
    from coupang_analytics import settlement_runlog as RLG
    from coupang_analytics import settlement_watch as W
    DT = RealDT
    start = D("2026-01-01")
    # ③ 멈춤 = 회차 끝 − 40분(회차 상수가 아니라 끝 시각에서 계산 — D-372 24:00 → 23:20)
    assert EV.STOP_BEFORE == timedelta(minutes=40) and EV.CHECK_AFTER == 2
    assert EV.stop_at(W.cycle_window(DT(2026, 11, 21, 0, 10))[1]) == DT(2026, 11, 21, 23, 20)
    # ② 자동 증빙 '정산 원본' = cmd_run 그대로(검증 수집·광고 포함 · 빼지 않음) · 배치·run·소급·셀독전환에는 증빙 없음
    assert "cmd_run(a, b, args, jobs, every=EVIDENCE_BATCH)" in inspect.getsource(EVID.cmd_evidence)   # 20건마다 받기(D-383 E3)
    for fn in (ROUND._run_both, COLL.cmd_backfill, COLL.cmd_run, TRANS._transfer_settle, TD.main):
        assert "_evidence_sweep" not in inspect.getsource(fn), fn.__name__

    def mark(folder, name, at):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(_json.dumps({"시각": f"{at:%Y-%m-%d %H:%M}"}), encoding="utf-8")

    def step(res, stop=False):
        return {"결과": res, "내용": "", "파일": 0, **({"멈춤": True} if stop else {})}
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "증빙_x_쿠팡원본"
        now = DT(2026, 12, 2, 3, 0)
        # ④ 완료 표시 없음 = 대상(이어받기) · 이번 달 완료 = 대상 아님 · 지난달 이전 완료 = 매달 1일 지나면 다시(완료한 달 1일부터)
        assert EV.renewal(f, now, start) == (True, start, False)
        mark(f, EV.DONE, DT(2026, 12, 1, 5)), mark(f, EV.RESULT, DT(2026, 12, 1, 5))
        assert EV.renewal(f, now, start)[0] is False, "이번 달 완료인데 다시 받음"
        mark(f, EV.DONE, DT(2026, 11, 19, 20)), mark(f, EV.RESULT, DT(2026, 11, 19, 20))
        assert EV.renewal(f, now, start) == (True, D("2026-11-01"), True), "새 달 첫 시도 = 지난 단계 결과 무시·완료한 달 1일부터"
        mark(f, EV.RESULT, DT(2026, 12, 1, 23))
        assert EV.renewal(f, now, start) == (True, D("2026-11-01"), False), "이번 달 시도가 있으면 이어받기"
        # ⑤ 회차마다 1번만 셈 · 멈춤(시도 안 함)은 안 셈 · 2회차 = 확인 필요 · 정상이면 0
        F, G = EV.FAIL, EV.OK
        assert EV.fail_streak(f, {"광고": step(F), "월렛": step(G)}, "c1") == []
        assert EV.fail_streak(f, {"광고": step(F)}, "c1") == [], "같은 회차 두 번 = 1회차"
        assert EV.fail_streak(f, {"광고": step(F, stop=True)}, "c2") == [], "멈춤(시도 안 함)을 실패로 셈"
        assert EV.fail_streak(f, {"광고": step(F)}, "c3") == ["광고"], "2회차 연속 실패인데 확인 필요 아님"
        assert EV.fail_streak(f, {"광고": step(G)}, "c4") == [], "정상인데 확인 필요 남음"
        assert not any(r["파일"].startswith("_") for r in EV.listing_rows(f)), "기록 파일이 증빙 목록에 섞임"

        class Acc:
            def __init__(self, i):
                self.account_id = i
        olds = (CORE.LOG, ACCTS.name_of, CORE.JOBS, CORE.ORIGINALS, CORE.EVIDENCE_DIR, CORE.EVIDENCE_JOBS, CORE.datetime, CORE.log,
                EVID.cmd_evidence, SESS.session, ROUND._one_pass, ROUND._rest_pass, WATCH._between_passes, ROUND._pending_jobs, ROUND._retry_count,
                ROUND._watch_failures, WATCH._cycle_close, SESS.time.sleep)
        old_cwd = os.getcwd()
        os.chdir(tmp)
        try:
            ACCTS.name_of = lambda a: f"대표-사업{a.account_id}-{a.account_id}"
            CORE.LOG = RLG.RunLog(tmp, now=DT(2026, 11, 20, 1), echo=lambda m: None)
            # cmd_evidence: 멈춤 시각 뒤 = 단계 0개 시작 · 단계마다 '멈춤' 표시 · 단계 결과 반환
            args = SimpleNamespace(out=tmp, redo=False, start=start, end=D("2026-11-20"), until="00:40", until_at=DT(2000, 1, 1))
            steps = EVID.cmd_evidence(Acc("e0"), None, args, [])
            CORE.ORIGINALS = olds[3]
            assert steps and all(v.get("멈춤") and v["결과"] == EV.FAIL for v in steps.values()), steps
            # _evidence_auto: 증빙 기록·원본 폴더·기간은 그 계정 동안만 · 예외여도 되돌림 · [메모리] 줄 · 2회차 실패 = 확인 필요 줄
            clock = {"now": DT(2026, 11, 20, 10)}

            class FakeDT(RealDT):
                @classmethod
                def now(cls, tz=None):
                    return clock["now"]
            lines: list = []
            seen: list = []
            boom = {"on": False}
            ev_dir = Path(tmp) / "output" / "정산" / "증빙"
            CORE.EVIDENCE_DIR, CORE.EVIDENCE_JOBS = ev_dir, ev_dir / "_요청기록.json"
            CORE.datetime, CORE.log = FakeDT, lines.append

            def fake_ev(a, b, args, jobs):
                seen.append({"acc": a.account_id, "jobs": CORE.JOBS, "out": args.out, "start": args.start, "redo": args.redo,
                             "until_at": args.until_at, "now": clock["now"], "done": ROUND.DONE_FILE.exists()})
                CORE.ORIGINALS = Path("다른곳")                       # cmd_evidence 처럼 바꿈
                clock["now"] += fake_ev.took
                if boom["on"]:
                    raise RuntimeError("화면 바뀜")
                return {"광고센터 월별 광고비": step(EV.FAIL)}
            fake_ev.took = timedelta(minutes=5)
            EVID.cmd_evidence = fake_ev
            jobs0, orig0 = CORE.JOBS, CORE.ORIGINALS
            a_args = SimpleNamespace(out="", start=start, redo=False, cycle_since="c1", until_at=None)
            EVID._evidence_auto(Acc("a1"), None, a_args, ["정산기록"])
            assert seen[-1]["jobs"] == CORE.EVIDENCE_JOBS and seen[-1]["out"] == str(ev_dir), seen
            assert (CORE.JOBS, CORE.ORIGINALS, a_args.out, a_args.redo) == (jobs0, orig0, "", False), "전역·인자 안 되돌림"
            assert any("증빙 대표-사업a1-a1" in m and "[메모리]" in m for m in lines), lines
            a_args.cycle_since = "c2"
            EVID._evidence_auto(Acc("a1"), None, a_args, [])
            chk = [r for r in CORE.LOG.rows if r["계정"].endswith("a1") and "확인 필요" in r["사유"]]
            assert chk and chk[-1]["단계"] == "증빙 광고센터 월별 광고비" and chk[-1]["결과"] == RLG.FAIL, CORE.LOG.rows[-3:]
            boom["on"] = True
            expect(RuntimeError, lambda: EVID._evidence_auto(Acc("a1"), None, a_args, []), "증빙 예외")
            assert (CORE.JOBS, CORE.ORIGINALS, a_args.out) == (jobs0, orig0, ""), "예외 때 전역 안 되돌림"
            boom["on"] = False
            mark(EV.account_folder(ev_dir, "대표-사업a2-a2"), EV.DONE, DT(2026, 11, 3, 4))
            n = len(seen)
            EVID._evidence_auto(Acc("a2"), None, a_args, [])
            assert len(seen) == n, "이번 달 완료 계정인데 증빙 받음"

            # ① B2: cmd_watch — 정산 '완료' 기록 뒤에만 증빙 · 회차 끝 40분 전부터 새 계정 안 함 · 증빙 실패가 정산 완료를 안 바꿈
            @contextlib.contextmanager
            def fake_session(a, hidden, until=None):
                yield None
            SESS.session = fake_session
            WATCH._between_passes = lambda: None
            ROUND._pending_jobs, ROUND._retry_count, ROUND._watch_failures = (lambda: 0), (lambda: 0), (lambda: {})
            SESS.time.sleep = lambda sec: None

            def watch(now0, took, work=(0,)):
                cs, ce = W.cycle_window(now0)
                clock["now"] = now0
                order: list = []
                stage = Path("output") / "쿠팡데이타분석_실행단계.json"
                stage.write_text(_json.dumps({"date": f"{cs:%Y-%m-%d}", "stage": "done", "at": (cs + timedelta(minutes=1)).isoformat()}),
                                 encoding="utf-8")
                ROUND.DONE_FILE.unlink(missing_ok=True)
                works = list(work)

                def one_pass(a):
                    order.append("정산")
                    ROUND.PASS_ACCOUNTS[:] = [Acc("w1"), Acc("w2"), Acc("w3")]
                    return False, works.pop(0) if works else 0
                ROUND._one_pass = ROUND._rest_pass = one_pass                       # 다음 바퀴 = 남은 일 바퀴(D-382)
                WATCH._cycle_close = lambda st, reason, stopped=False: order.append(("종합", st))
                fake_ev.took = took
                n0 = len(seen)
                wargs = SimpleNamespace(parent=0, ledger_synced=True, until="", until_at=None, hidden=False, since="", manual=False, start=start,   # 대장 반영(D-366 ②) = P69
                                        redo=False, out="", command="watch")
                rc = WATCH.cmd_watch(wargs)
                return rc, order, seen[n0:], ce
            mark(EV.account_folder(ev_dir, "대표-사업w3-w3"), EV.DONE, DT(2026, 11, 20, 9))   # 이번 달 완료 = 로그인도 안 함
            _, ce0 = W.cycle_window(DT(2026, 11, 20, 12))
            rc, order, got, ce = watch(ce0 - timedelta(hours=3), timedelta(minutes=5), work=(4, 0))
            assert rc == 0 and order.count("정산") == 1 and order[0] == "정산" and order[-1][0] == "종합", order   # D-395 ② 바로 끝
            assert [g["acc"] for g in got] == ["w1", "w2"], ("완료 계정 빼고 남은 계정만", got)
            assert all(g["done"] and g["until_at"] == ce - timedelta(minutes=40) for g in got), ("정산 완료 기록 뒤·40분 전 멈춤", got)
            assert ROUND.PASS_ACCOUNTS and order.index(("종합", "완료")) == len(order) - 1, "증빙 실패가 정산 완료 판정을 바꿈"
            rc, order, got, ce = watch(ce0 - timedelta(hours=3), timedelta(hours=2, minutes=50))
            assert [g["acc"] for g in got] == ["w1"], ("40분 전 지나면 새 계정 시작 안 함", got)
            rc, order, got, ce = watch(ce0 - timedelta(minutes=30), timedelta(minutes=5))
            assert got == [] and order[-1][0] == "종합", ("40분 안쪽에서 정산이 끝나면 증빙 0", got)
        finally:
            (CORE.LOG, ACCTS.name_of, CORE.JOBS, CORE.ORIGINALS, CORE.EVIDENCE_DIR, CORE.EVIDENCE_JOBS, CORE.datetime, CORE.log,
             EVID.cmd_evidence, SESS.session, ROUND._one_pass, ROUND._rest_pass, WATCH._between_passes, ROUND._pending_jobs, ROUND._retry_count,
             ROUND._watch_failures, WATCH._cycle_close, SESS.time.sleep) = olds
            ROUND.PASS_ACCOUNTS.clear()
            os.chdir(old_cwd)
    ok("40분 전 멈춤(끝 시각 기준) · 새 달 다시(완료한 달 1일부터) · 2회차 연속 실패 = 확인 필요 · 전역 되돌림(예외 포함) · "
       "정산 '완료' 기록 뒤에만 증빙 · 완료 계정 로그인 안 함 · 검증·광고 포함")


def p69_ledger_presync():
    print("[P69] 정산 회차 첫 바퀴 전 관리대장→원장 반영 1회 + 대장 비밀번호 저장(D-366 ②) — 같은 rows 로 둘 다 · 원장 잠금 = "
          "앱과 같은 run_sync · 못 읽으면 그 바퀴 중단·다음 바퀴 재시도 · 둘째 바퀴부터 안 함 · 사람이 누르는 명령은 그대로")
    import inspect
    import os
    from datetime import datetime as RealDT, timedelta
    from types import SimpleNamespace
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_download as TD
    import settlement_dl_accounts as ACCTS
    import settlement_dl_core as CORE
    import settlement_dl_rounds as ROUND
    import settlement_dl_session as SESS
    import settlement_dl_watch as WATCH
    from coupang_analytics import appconfig, credstore, gsheet_api
    from coupang_analytics import input_list as IL
    from coupang_analytics import registry_gsheet as RG
    from coupang_analytics import settlement_accounts as SA
    from coupang_analytics import settlement_runlog as RLG
    assert issubclass(ACCTS.LedgerSyncError, Exception)

    class Store:
        def __init__(self):
            self.d = {}

        def get_password(self, k):
            return self.d.get(k)

        def set_password(self, k, v):
            self.d[k] = v
    rows = [["사업자명", "계정아이디", "상품명", "비밀번호"],
            ["가", "acc1", "상품1", "pw-one "], ["나", "acc2", "상품2", "pw-a"], ["나", "acc2", "상품3", "pw-a"],
            ["나", "acc2", "상품4", "pw-b"]]
    ledger = ("셀독리스트", rows, [[False] * 4 for _ in rows])
    cfg = {"gsheet/input_url": "IN-URL", "registry/url": "REG-URL", "settlement/account_source": ""}
    st = {"store": Store(), "reads": 0, "syncs": [], "read_exc": None, "sync_exc": None}
    lines: list = []

    def fake_read(url, *, store=None, sa_path=None):
        assert url == "IN-URL" and store is st["store"], (url, store)
        st["reads"] += 1
        if st["read_exc"]:
            raise st["read_exc"]
        return ledger

    class Client:
        def __init__(self, url, store=None, on_log=None, **k):
            self.url, self.store = url, store

    def fake_sync(client, read_ledger, **kw):
        if st["sync_exc"]:
            raise st["sync_exc"]
        st["syncs"].append((client.url, client.store, read_ledger(), kw))
    olds = (appconfig.get, IL.read_ledger_rows, gsheet_api.GSheetClient, RG.run_sync, credstore.CredStore, CORE.log)
    old_cwd = os.getcwd()
    tmpdir = tempfile.TemporaryDirectory()
    try:
        appconfig.get = lambda k, d="": cfg.get(k, d)
        IL.read_ledger_rows, gsheet_api.GSheetClient, RG.run_sync = fake_read, Client, fake_sync
        credstore.CredStore = lambda *a, **k: st["store"]
        CORE.log = lines.append
        os.chdir(tmpdir.name)
        ACCTS.SHOPMINE_RESULT.clear()             # D-455 샵마인 동기화 = 회차 1번(가짜 저장소에 자격 없음 = ❌ · 정산은 계속)
        ACCTS._ledger_presync()
        assert st["reads"] == 1, ("관리대장 읽기 = 1번(원장 반영·비밀번호 같은 rows)", st["reads"])
        (url, store, got, kw), = st["syncs"]
        assert url == "REG-URL" and store is st["store"] and got is ledger, "원장 반영 = 방금 읽은 같은 대장 값"
        assert "lock_path" not in kw and "dry_run" not in kw, ("앱과 같은 원장 잠금(기본 경로)·실제 반영", kw)
        assert kw.get("judge") is not None, "상품명 변경 자동 판단 = 앱 원장 반영과 같게(D-070)"
        s = st["store"].d
        assert s["acc1"] == "pw-one" and s["acc2"] == "pw-b", ("값1 = 앱 _apply_pw_candidates 와 같은 값(적은 줄 먼저 D-012)", s)
        assert s[SA.alt_key("acc2")] == "pw-a", "줄마다 다른 값2 도 저장(D-190 save_ledger_alternates)"
        text = "\n".join(map(str, lines))
        assert "pw-" not in text, ("평문 비밀번호 로그 금지", text)
        # 못 읽음 = LedgerSyncError(이유) · 원장 안 건드림 · 비밀번호 안 바뀜
        st.update(store=Store(), syncs=[], read_exc=OSError("네트워크 끊김"))
        try:
            ACCTS._ledger_presync()
            raise AssertionError("대장 못 읽으면 실패로 올려야 함(조용히 넘어가기 금지)")
        except ACCTS.LedgerSyncError as exc:
            assert "관리대장" in str(exc) and "네트워크 끊김" in str(exc), str(exc)
        assert st["syncs"] == [] and st["store"].d == {}, "못 읽으면 원장·비밀번호 손대지 않음"
        st["read_exc"], st["sync_exc"] = None, RuntimeError("원장 잠금 120초 초과")
        expect(ACCTS.LedgerSyncError, ACCTS._ledger_presync, "원장 반영 실패 = 그 바퀴 중단")
        st["sync_exc"] = None
        cfg["gsheet/input_url"] = ""
        expect(ACCTS.LedgerSyncError, ACCTS._ledger_presync, "관리대장 링크 없음")
        cfg["gsheet/input_url"], cfg["registry/url"] = "IN-URL", ""
        expect(ACCTS.LedgerSyncError, ACCTS._ledger_presync, "원장 링크 없음(정산 계정 출처 = 원장)")
        cfg["settlement/account_source"], st["syncs"], st["store"] = "file", [], Store()
        ACCTS._ledger_presync()
        assert st["syncs"] == [] and st["store"].d.get("acc1") == "pw-one", "옛 계정 파일 출처 = 비밀번호만 저장(원장 반영 없음)"
        assert sum("[샵마인] ❌ 자격 없음" in str(m) for m in lines) == 1, ("샵마인 동기화 = 회차 1번(바퀴 재시도 때 다시 안 함)", lines)
    finally:
        appconfig.get, IL.read_ledger_rows, gsheet_api.GSheetClient, RG.run_sync, credstore.CredStore, CORE.log = olds
        ACCTS.SHOPMINE_RESULT.clear()
        os.chdir(old_cwd)
        tmpdir.cleanup()
    # watch 회차: 첫 바퀴 계정 읽기 전 1회 · 실패 = 그 바퀴 안 돌고 5분 뒤 다시 · 성공 뒤 바퀴들은 다시 안 함
    calls, passes, beats = [], [], []
    clock = {"now": RealDT(2026, 11, 20, 2, 0)}

    class FakeDT(RealDT):
        @classmethod
        def now(cls, tz=None):
            return clock["now"]

    def presync():
        calls.append(clock["now"])
        if len(calls) == 1:
            raise ACCTS.LedgerSyncError("관리대장 읽기 실패 — OSError: 네트워크 끊김")

    def one_pass(a):
        assert calls and len(calls) == 2, "바퀴(계정 읽기)는 반영 성공 뒤에만"
        passes.append(clock["now"])
        return False, (3 if len(passes) == 1 else 0)
    olds = (CORE.datetime, SESS.time.sleep, ROUND._one_pass, ROUND._rest_pass, ROUND._pending_jobs, ROUND._retry_count, CORE.LOG, ACCTS._ledger_presync,
            WATCH._evidence_sweep, WATCH._between_passes, ROUND._watch_failures)
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            (Path(tmp) / "output").mkdir()
            CORE.datetime = FakeDT
            SESS.time.sleep = lambda sec: clock.__setitem__("now", clock["now"] + timedelta(seconds=max(sec, 1)))
            ROUND._one_pass, ROUND._rest_pass, ACCTS._ledger_presync = one_pass, one_pass, presync
            ROUND._pending_jobs = lambda: 1 if len(passes) == 1 else 0     # 첫 바퀴 뒤 생성 대기 1건 = 둘째 바퀴(D-395 ② 남은 일 0 = 바로 끝)
            ROUND._retry_count, ROUND._watch_failures = (lambda: 0), (lambda: {})
            WATCH._evidence_sweep, WATCH._between_passes = (lambda a, act: None), (lambda: None)
            CORE.LOG = RLG.RunLog(CORE.BASE, now=clock["now"], echo=lambda m: None)
            CORE.LOG.heartbeat = lambda status, msg="", **k: beats.append((status, msg))
            rc = WATCH.cmd_watch(SimpleNamespace(parent=0, until="", until_at=None, hidden=False, manual=True))
        finally:
            (CORE.datetime, SESS.time.sleep, ROUND._one_pass, ROUND._rest_pass, ROUND._pending_jobs, ROUND._retry_count, CORE.LOG, ACCTS._ledger_presync,
             WATCH._evidence_sweep, WATCH._between_passes, ROUND._watch_failures) = olds
            os.chdir(old_cwd)
    assert rc == 0 and len(calls) == 2 and len(passes) == 2, ("반영 = 실패 1 + 성공 1 · 그 뒤 바퀴 2번", calls, passes)
    assert calls[1] - calls[0] >= timedelta(seconds=ROUND.WATCH_POLL_SEC), ("다음 바퀴 = 5분 뒤 재시도", calls)
    bad = [m for s, m in beats if "❌" in m and "관리대장" in m]
    assert bad and "다음 바퀴" in bad[0], ("상태 카드에 실패 이유·재시도 안내", beats)
    # 사람이 누르는 명령(run·evidence·request·download·probe 등)은 그대로 — 반영은 watch 회차에서만
    assert "_ledger_presync" not in inspect.getsource(TD.main) and "_ledger_presync" not in inspect.getsource(ROUND._one_pass)
    ok("같은 rows 로 원장 반영(앱 run_sync·기본 잠금·자동 판단)+비밀번호 값1·값2 저장 · 평문 로그 0 · 못 읽음/반영 실패 = "
       "그 바퀴 중단·상태 카드 이유·5분 뒤 재시도 · 둘째 바퀴부터 안 함 · 사람 명령 그대로")


def p70_error_retry_three():
    print("[P70] 정산 오류 = 계정·항목별 최대 3번(처음 + 다시 2번) · 그 뒤 더 시도 안 함 · 오류 로그(사유·시각·계정·데이터·항목·n번째) ·"
          " 비밀번호 거부 = 지금 그대로 · 2차 인증 = 다시 시도 안 함 · 파일 생성 대기 = 안 셈 · 다 끝나면 조기 종료 · 회차마다 0부터(D-373)")
    import contextlib
    import csv
    import json as _json
    import os
    from datetime import datetime as RealDT, timedelta
    from types import SimpleNamespace
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_dl_accounts as ACCTS
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE
    import settlement_dl_fetch as FETCH
    import settlement_dl_rounds as ROUND
    import settlement_dl_session as SESS
    import settlement_dl_watch as WATCH
    from coupang_analytics import pipeline_sales as PS
    from coupang_analytics import pipeline_login as PL
    from coupang_analytics import settlement_jobs as SJ
    from coupang_analytics import settlement_retry as TR
    from coupang_analytics import settlement_runlog as RLG
    from coupang_analytics import settlement_watch as W
    from coupang_analytics import settlement_wing_api as API
    CYC, CYC2 = "2026-11-21T00:10:00", "2026-11-22T00:10:00"

    def rows(folder):
        with (Path(folder) / TR.LOG_NAME).open(encoding="utf-8-sig") as f:
            return list(csv.DictReader(f))

    class Acc:
        def __init__(self, i):
            self.account_id, self.label = i, i

    class Args:
        until, until_at, hidden, command = "", None, True, "run"

    # ① 시도표 단위 — 일시 오류 2번 뒤 성공 · 3번 실패 = 더 시도 안 함 · 같은 바퀴 두 번째 실패 안 셈 · 재시작 이어 셈 · 다음 회차 0부터
    with tempfile.TemporaryDirectory() as tmp:
        lines: list = []
        t = TR.Tries(tmp, CYC, line=lines.append)
        for p in ("p1", "p2"):
            t.begin_pass(p)
            assert t.why_not("A", "받기", "정산일 2026-11-20") == ""
            assert t.fail("A", "받기", "ServerBusy: 504", "정산일 2026-11-20")["결과"] == TR.RETRY
            assert t.fail("A", "받기", "ServerBusy: 504", "정산일 2026-11-20") is None, "같은 바퀴 두 번째 실패 = 안 셈(①)"
            assert t.retry_now() == 1 and "이번 바퀴에 이미 실패" in t.why_not("A", "받기", "정산일 2026-11-20")
        t.begin_pass("p3")
        assert t.why_not("A", "받기", "정산일 2026-11-20") == "" and t.retry_now() == 0, "새 바퀴 = 다시 시도 가능 · 이번 바퀴 실패 0"
        t.ok("A", "받기", "정산일 2026-11-20")                                      # 3번째에 성공
        assert t.items == {} and t.given_up() == {}
        for p in ("q1", "q2", "q3"):
            t.begin_pass(p)
            e = t.fail("B", "계정 처리(정기)", "SiteChangedError: 표 머리글 없음", "정기")
        assert e["시도"] == 3 and e["결과"] == TR.GIVE_UP and t.retry_now() == 0, e
        t.begin_pass("q4")
        assert "3번 실패" in t.why_not("B", "계정 처리(정기)", "정기") and t.fail("B", "계정 처리(정기)", "x", "정기") is None
        assert t.given_up() == {"B": "계정 처리(정기)"}
        got = rows(tmp)
        assert [(r["계정"], r["시도"], r["결과"]) for r in got] == [
            ("A", "1/3", TR.RETRY), ("A", "2/3", TR.RETRY),
            ("B", "1/3", TR.RETRY), ("B", "2/3", TR.RETRY), ("B", "3/3", TR.GIVE_UP)], got
        last = got[-1]                                                                  # 로그 한 건 = 사유·시각·계정·데이터·항목·n번째
        assert (last["시도 항목"], last["데이터"], last["회차"], last["실행ID"]) == ("계정 처리(정기)", "정기", CYC, "q3"), last
        assert last["오류사유"] == "SiteChangedError: 표 머리글 없음" and RealDT.strptime(last["시각"], "%Y-%m-%d %H:%M:%S"), last
        assert any("[오류 3/3] B · 계정 처리(정기) · 정기 → 더 시도 안 함" in m for m in lines), lines   # 실행 로그 한 줄
        assert any("[오류 1/3] A · 받기" in m and "다음 바퀴에 다시 시도" in m for m in lines), lines
        assert "오류로 더 시도 안 한 항목" in t.summary_lines()[0] and "B · 계정 처리(정기)" in t.summary_lines()[1]
        t2 = TR.Tries(tmp, CYC, line=lines.append)                                      # 같은 회차 재시작(재부팅 복구) = 이어 셈
        assert "3번 실패" in t2.why_not("B", "계정 처리(정기)", "정기")
        t3 = TR.Tries(tmp, CYC2, line=lines.append)                                     # ④ 다음 회차 = 0부터
        assert t3.items == {} and t3.why_not("B", "계정 처리(정기)", "정기") == ""
        t3.begin_pass("r1")
        assert t3.fail("B", "계정 처리(정기)", "x", "정기")["시도"] == 1
        assert _json.loads((Path(tmp) / TR.STATE_NAME).read_text(encoding="utf-8"))["회차"] == CYC2
        # 예외 2종 — 비밀번호 거부 = 막지 않음(지금 방식)·로그 한 번 · 2차 인증 = 처음부터 다시 시도 안 함
        assert t3.fail("P", "로그인", "비밀번호 오류", kind=TR.PASSWORD)["결과"] == TR.NO_RETRY
        assert t3.why_not("P", "로그인") == "" and t3.retry_now() == 1, "비밀번호 거부 = 다시 시도 수에 안 셈·막지도 않음"
        t3.begin_pass("r2")
        assert t3.fail("P", "로그인", "비밀번호 오류", kind=TR.PASSWORD) is None, "같은 회차 비밀번호 거부 로그 = 한 번"
        assert t3.fail("H", "로그인", "otp: 2차 인증", kind=TR.HUMAN)["결과"] == TR.NO_RETRY
        assert "사람 조치" in t3.why_not("H", "로그인") and t3.retry_now() == 0 and t3.given_up() == {"P": "로그인", "H": "로그인"}
    ok("2번 실패 뒤 성공 = 기록 지움 · 3번째 실패 = 더 시도 안 함 · 바퀴당 1번 · 로그 9칸 · 재시작 이어 셈 · 다음 회차 0부터 · 비번·2차 인증 예외")

    # ② 로그인 실패 종류 — 비밀번호 거부 / 2차 인증 / Akamai·차단 / 그 밖
    class FB:
        def __init__(self, code):
            self.code = code

        def classify_login(self):
            return self.code, f"{self.code} 화면"

    def kind_of(ret=None, exc=None, code="form"):
        def cand(*_a, **_k):
            if exc is not None:
                raise exc
            return ret
        try:
            _patched([(PL, "_login_with_candidates", cand), (ACCTS, "name_of", lambda a: a.account_id)],
                     lambda: SESS._login(FB(code), Acc("x"), ["p"], True))
        except CORE.SessionSkip as e:
            return e.kind
        return "로그인됨"
    with tempfile.TemporaryDirectory() as tmp:
        lg = RLG.RunLog(tmp, now=RealDT(2026, 11, 21, 1), echo=lambda m: None)
        got = _patched([(CORE, "LOG", lg), (CORE, "TRIES", None)], lambda: [
            kind_of(exc=PS.LoginCredentialError("x")), kind_of(exc=PS.LoginBlocked()), kind_of(False, code="otp"),
            kind_of(False, code="akamai"), kind_of(False, code="blocked"), kind_of(False, code="form"), kind_of(True, code="success")])
    assert got == [TR.PASSWORD, TR.BLOCK, TR.HUMAN, TR.BLOCK, TR.BLOCK, TR.ERROR, "로그인됨"], got
    ok("로그인 실패 종류 = 비밀번호 거부·접속 차단(LoginBlocked·akamai·blocked)·2차 인증(사람 조치)·그 밖 오류")

    # ③ 계정 단위 — 서버 오류 3바퀴 뒤 건너뜀 · 2번 뒤 성공 · 2차 인증 1번만 · 비밀번호 거부 = 매 바퀴 지금 그대로
    with tempfile.TemporaryDirectory() as tmp:
        visits: dict = {}
        ran: dict = {}

        @contextlib.contextmanager
        def fake_session(a, hidden, until=None):
            visits[a.account_id] = visits.get(a.account_id, 0) + 1
            if a.account_id == "otp":
                raise CORE.SessionSkip("로그인 미완료(otp: 2차 인증 화면)", TR.HUMAN)
            if a.account_id == "pw":
                raise CORE.SessionSkip("비밀번호 오류(재시도 안 함)", TR.PASSWORD)
            yield None

        def cmd_run(a, b, args, jobs):                                   # 이름 = 정기 단계(항목 '계정 처리(정기)')
            ran[a.account_id] = ran.get(a.account_id, 0) + 1
            if a.account_id == "srv" or (a.account_id == "flaky" and ran["flaky"] <= 2):
                raise API.ServerBusy("/tenants/x → 504 서버 일시 오류")
        tries = TR.Tries(Path(tmp) / "로그", CYC, line=lambda m: None)
        after: list = []

        def passes():
            for p in range(4):
                CORE.LOG = RLG.RunLog(tmp, now=RealDT(2026, 11, 21, 1, p), echo=lambda m: None)
                tries.begin_pass(f"p{p}")
                assert ROUND._run_accounts([Acc(i) for i in ("srv", "flaky", "otp", "pw", "good")], cmd_run, Args) == 0
                after.append((ROUND._retry_count(), [r for r in CORE.LOG.rows if r["결과"] == RLG.SKIP]))
        _patched([(SESS, "session", fake_session), (ACCTS, "name_of", lambda a: a.account_id), (CORE, "TRIES", tries),
                  (CORE, "LOG", None), (CORE, "JOBS", Path(tmp) / "_요청기록.json")], passes)
        assert ran == {"srv": 3, "flaky": 4, "good": 4}, ran                         # srv 4번째 바퀴 안 감 · flaky 3번째 성공
        assert visits == {"srv": 3, "flaky": 4, "otp": 1, "pw": 4, "good": 4}, visits  # 2차 인증 1번만 · 비번 = 지금 그대로
        assert [n for n, _ in after] == [2, 2, 0, 0], after                           # 이번 바퀴 실패·다시 시도 남은 항목 수
        skips = [(r["계정"], r["사유"]) for r in after[3][1]]
        assert any(a == "srv" and "3번 실패" in s for a, s in skips), skips
        assert any(a == "otp" and "사람 조치" in s for a, s in skips), skips
        log_rows = [(r["계정"], r["시도 항목"], r["시도"], r["결과"]) for r in rows(Path(tmp) / "로그")]
        assert log_rows == [
            ("srv", "계정 처리(정기)", "1/3", TR.RETRY), ("flaky", "계정 처리(정기)", "1/3", TR.RETRY),
            ("otp", "로그인", "1/3", TR.NO_RETRY), ("pw", "로그인", "1/3", TR.NO_RETRY),
            ("srv", "계정 처리(정기)", "2/3", TR.RETRY), ("flaky", "계정 처리(정기)", "2/3", TR.RETRY),
            ("srv", "계정 처리(정기)", "3/3", TR.GIVE_UP)], log_rows
        fails = _patched([(CORE, "TRIES", tries), (CORE, "LOG", SimpleNamespace(unresolved_failures=lambda: {})),
                          (CORE, "JOBS", Path(tmp) / "_요청기록.json")], ROUND._watch_failures)
        assert set(fails) == {"srv", "otp", "pw"}, fails                                    # 회차 누적 '확인 필요'(마지막 바퀴는 건너뜀 줄만)
    ok("계정 서버 오류 = 3바퀴 뒤 건너뜀 · 2번 실패 뒤 성공 · 2차 인증 1번만 · 비밀번호 거부 매 바퀴 그대로 · 확인 필요 = 회차 누적")

    # ④ 정산 파일(받기) — 파싱 오류 3번 뒤 안 받음·생성 대기 수에서 뺌 · 쿠팡 파일 생성 대기 = 안 셈
    with tempfile.TemporaryDirectory() as tmp:
        jobs_p = Path(tmp) / "_요청기록.json"
        bad = SJ.Job("A-1", "윙", "주정산", "정산", "2026-11-10", "2026-11-16", "2026-11-20", status=SJ.ST_REQUESTED, ref="r1")
        wait = SJ.Job("A-1", "윙", "주정산", "정산", "2026-11-03", "2026-11-09", "2026-11-13", status=SJ.ST_REQUESTED, ref="r2")
        js = [bad, wait]
        SJ.save_jobs(jobs_p, js)
        fetched: list = []

        def fetch(b, j, row, name):
            fetched.append(j.ref)
            raise API.SiteChangedError("표 머리글 없음(파싱 오류)")

        def match(rows_, want):                                                         # r2 = 쿠팡이 아직 파일을 안 만듦
            return [(j, None) for j in want if j.ref == "r1"], [f"{j.ref} 아직 생성 중" for j in want if j.ref == "r2"]
        tries = TR.Tries(Path(tmp) / "로그", CYC, line=lambda m: None)

        def passes():
            out = []
            for p in range(4):
                CORE.LOG = RLG.RunLog(tmp, now=RealDT(2026, 11, 21, 2, p), echo=lambda m: None)
                tries.begin_pass(f"p{p}")
                FETCH.cmd_download(Acc("A-1"), None, Args, js)
                out.append((ROUND._retry_count(), ROUND._pending_jobs()))
            return out
        out = _patched([(CORE, "TRIES", tries), (ACCTS, "name_of", lambda a: a.account_id), (CORE, "JOBS", jobs_p),
                        (FETCH, "_list_rows", lambda b, ch, want, name: []), (FETCH, "_fetch_one", fetch),
                        (SJ, "match_downloads", match), (CORE, "LOG", None)], passes)
        assert fetched == ["r1", "r1", "r1"], fetched                                   # 4번째 바퀴 = 안 받음
        assert out == [(1, 2), (1, 2), (0, 1), (0, 1)], out                            # 소진된 r1 = 생성 대기 수에서 뺌 · r2 = 그대로
        items = {(e["항목"], e["데이터"]): e["시도"] for e in tries.items.values()}
        assert items == {("받기 윙 주정산·정산", "정산일 2026-11-20 · 기간 2026-11-10~2026-11-16"): 3}, items   # r2(생성 대기) = 안 셈
    ok("받기 파싱 오류 3번 뒤 안 받음·대기 수에서 뺌 · 파일 생성 대기 = 횟수 안 셈")

    # ⑤ 회차(cmd_watch) — 3번 소진되면 24:00 전 조기 종료 · 생성 대기만 남으면 그 계정만 20분마다 24:00 까지(소유자 '20분으로 해줘')
    def watch(one_pass, pending, wait_pass=lambda n: (False, 0)):
        """pending = 바퀴 뒤 생성 대기 수(숫자 또는 지금까지 바퀴 수 → 수). 장면마다 시도표 새로(같은 회차 파일 이어 셈 방지)."""
        (Path(CORE.BASE) / "로그" / TR.STATE_NAME).unlink(missing_ok=True)
        clock = {"now": RealDT(2026, 11, 21, 3, 0)}
        passes: list = []
        beats: list = []
        sweeps: list = []

        class FakeDT(RealDT):
            @classmethod
            def now(cls, tz=None):
                return clock["now"]

        def fake_sleep(sec):
            clock["now"] += timedelta(seconds=max(sec, 1))

        def op(kind, fn):
            def run(args):
                passes.append((kind, clock["now"]))
                CORE.LOG = RLG.RunLog(CORE.BASE, now=clock["now"], echo=lambda m: None)
                CORE.LOG.heartbeat = lambda st, msg="", **k: beats.append((st, msg))
                CORE.TRIES.begin_pass(f"p{len(passes)}")
                return fn(len(passes))
            return run
        args = SimpleNamespace(parent=0, ledger_synced=True, until="", until_at=None, hidden=False, manual=True)
        log0 = RLG.RunLog(CORE.BASE, now=clock["now"], echo=lambda m: None)
        log0.heartbeat = lambda st, msg="", **k: beats.append((st, msg))
        rc = _patched([(CORE, "datetime", FakeDT), (SESS.time, "sleep", fake_sleep), (ROUND, "_one_pass", op("전체", one_pass)),
                       (ROUND, "_rest_pass", op("남은 일", wait_pass)),
                       (ROUND, "_pending_jobs", lambda: pending(len(passes)) if callable(pending) else pending),
                       (WATCH, "_between_passes", lambda: None), (WATCH, "_evidence_sweep", lambda a, act: sweeps.append(act)),
                       (CORE, "LOG", log0), (CORE, "TRIES", None)],
                      lambda: WATCH.cmd_watch(args))
        return rc, passes, beats[-1], clock["now"], sweeps
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            Path("output").mkdir()

            def server_down(n=0):                                       # 매 바퀴 같은 계정 서버 오류
                why = CORE.TRIES.why_not("srv", "계정 처리(정기)", "정기")
                if not why:
                    CORE.TRIES.fail("srv", "계정 처리(정기)", "ServerBusy: 504", "정기")
                return False, 0
            rc, passes, last, end, sweeps = watch(server_down, 0, wait_pass=server_down)
            assert rc == 0 and [k for k, _ in passes] == ["전체", "남은 일", "남은 일"] and last[0] == "완료·실패 확인",                 (rc, passes, last)                                          # 오류 다시 시도 = 남은 일 바퀴(D-382 — 옛 = 전체 3번)
            assert end < RealDT(2026, 11, 21, 4, 0) and "확인 필요" in last[1], (end, last)   # 24:00 전 조기 종료
            assert [b - a for (_, a), (_, b) in zip(passes, passes[1:])] == [timedelta(seconds=ROUND.WATCH_POLL_SEC)] * 2, passes
            rc, passes, last, end, sweeps = watch(lambda n: (False, 0), 1)   # 쿠팡 파일 생성 대기만 계속
            kinds = [k for k, _ in passes]
            assert kinds[0] == "전체" and set(kinds[1:]) == {"남은 일"} and len(kinds) > 4, kinds   # 그 뒤 = 남은 일(대기 계정만)
            gaps = {b - a for (_, a), (_, b) in zip(passes, passes[1:])}
            assert gaps == {timedelta(minutes=20)} and ROUND.WATCH_PENDING_SEC == 1200, gaps                  # 20분마다
            assert last[0] == "종료" and "회차 종료" in last[1] and RealDT(2026, 11, 22, 0, 0) <= end, (last, end)   # 24:00 끝
            assert passes[-1][1] < RealDT(2026, 11, 22, 0, 0) and sweeps == ["done"], (passes[-1], sweeps)     # 빈 시간 증빙 1번
            rc, passes, last, end, sweeps = watch(lambda n: (False, 0), lambda n: 1 if n < 3 else 0)   # 대기 바퀴 2번째에 다 받음
            assert [k for k, _ in passes] == ["전체", "남은 일", "남은 일"] and last[0] == "완료", (passes, last)
            assert end < RealDT(2026, 11, 21, 4, 0) and sweeps == ["done", "done"], (end, sweeps)      # 일찍 끝남 · 끝 증빙 = 남은 것만
            rc, passes, last, end, sweeps = watch(lambda n: (False, 0), 1,
                                                  wait_pass=lambda n: (CORE.TRIES.fail("A", "받기", "504") and (False, 0)) or (False, 0))
            assert {b - a for (_, a), (_, b) in zip(passes[1:], passes[2:4])} == {timedelta(seconds=ROUND.WATCH_POLL_SEC)}, passes[:4]
            assert (Path(CORE.BASE) / "로그" / TR.STATE_NAME).exists()
        finally:
            os.chdir(cwd)
    ok("3번 소진 = 24:00 전 '완료·실패 확인' 종료 · 생성 대기만 = 대기 계정만 20분마다 24:00 까지(빈 시간 증빙 1번) · "
       "대기 끝나면 일찍 종료 · 대기 중 오류 다시 시도 = 5분 그대로")

    # ⑦ 대기 바퀴 대상 = 받으러 갈 파일이 있는 계정만(다 받은 계정·비밀번호 거부·3번 소진 = 로그인 0) · 그 계정은 받기만
    with tempfile.TemporaryDirectory() as tmp:
        jobs_p = Path(tmp) / "_요청기록.json"
        SJ.save_jobs(jobs_p, [
            SJ.Job("A", "윙", "주정산", "정산", "2026-11-10", "2026-11-16", "2026-11-20", status=SJ.ST_REQUESTED),
            SJ.Job("B", "윙", "주정산", "정산", "2026-11-10", "2026-11-16", "2026-11-20", status=SJ.ST_DONE),
            SJ.Job("P", "윙", "주정산", "정산", "2026-11-10", "2026-11-16", "2026-11-20", status=SJ.ST_REQUESTED),
            SJ.Job("G", "윙", "주정산", "정산", "2026-11-10", "2026-11-16", "2026-11-20", status=SJ.ST_REQUESTED)])
        tries = TR.Tries(Path(tmp) / "로그", CYC, line=lambda m: None)
        tries.begin_pass("p0")
        tries.fail("P", "로그인", "비밀번호 오류", kind=TR.PASSWORD)
        for p in ("p1", "p2", "p3"):
            tries.begin_pass(p)
            tries.fail("G", "받기 윙 주정산·정산", "표 머리글 없음", "정산일 2026-11-20 · 기간 2026-11-10~2026-11-16")
        visits: list = []
        did: list = []

        @contextlib.contextmanager
        def fake_session(a, hidden, until=None):
            visits.append(a.account_id)
            yield None
        everyone = [Acc(i) for i in ("A", "B", "P", "G")]
        done = {"정기": {"A", "B", "P", "G"}, "소급": {"A", "B", "P", "G"}}          # 회차 첫 전체 바퀴에서 정기·소급 끝남

        def wait_once():
            ROUND._plan_rest({}, False, RLG.RunLog(tmp, now=RealDT(2026, 11, 21, 4), echo=lambda m: None))
            return ROUND._rest_pass(Args), ROUND._pending_jobs()
        res = _patched([(CORE, "TRIES", tries), (CORE, "JOBS", jobs_p), (CORE, "BASE", Path(tmp)), (ACCTS, "name_of", lambda a: a.account_id),
                        (SESS, "session", fake_session), (ROUND, "PASS_ACCOUNTS", everyone), (ROUND, "PHASE_DONE", done),
                        (ROUND, "REST_PLAN", {}), (ROUND, "CYCLE", RLG.Totals()),
                        (FETCH, "cmd_download", lambda a, b, args, jobs: did.append(("받기", a.account_id))),
                        (FETCH, "cmd_request", lambda a, b, args, jobs: did.append(("요청", a.account_id)))], wait_once)
        assert visits == ["A"] and did == [("받기", "A")], (visits, did)       # B 다 받음·P 비밀번호 거부·G 3번 소진 = 로그인 0
        assert res == ((False, 0), 1), res                                     # 받으러 갈 것 = A 1건
    ok("대기 바퀴 = 받으러 갈 파일 계정만 로그인(다 받음·비밀번호 거부·3번 소진 = 0) · 받기만(검증·광고·소급 안 함)")

    # ⑧ 끝 상태 = 끝나는 방식과 상관없이 같음(배포 검증 sim S2·S2b·S2c 11-20) — 마지막이 대기 바퀴여도 비밀번호 거부 계정이 '실패'에 남음
    with tempfile.TemporaryDirectory() as tmp:
        tries = TR.Tries(Path(tmp) / "로그", CYC, line=lambda m: None)
        tries.begin_pass("p1")
        tries.fail("B", "로그인", "비밀번호 오류(재시도 안 함)", kind=TR.PASSWORD)
        full = RLG.RunLog(tmp, now=RealDT(2026, 11, 21, 1), echo=lambda m: None)    # 마지막 = 전체 바퀴(B 로그인 실패 줄 있음)
        full.record("B", "로그인", RLG.FAIL, "비밀번호 오류·잠금 의심 — 재시도 안 함")
        wait = RLG.RunLog(tmp, now=RealDT(2026, 11, 21, 5), echo=lambda m: None)    # 마지막 = 대기 바퀴(B 안 들어감)
        wait.record("C", "받기", RLG.OK, "정산 파일")

        def fails(lg):
            return _patched([(CORE, "TRIES", tries), (CORE, "LOG", lg), (CORE, "JOBS", Path(tmp) / "_요청기록.json")], ROUND._watch_failures)
        f_full, f_wait = fails(full), fails(wait)
        assert f_full == f_wait == {"B": "로그인"}, (f_full, f_wait)
        a_full, a_wait = W.plan_after_pass(False, 0, 0, 0, failed=f_full), W.plan_after_pass(False, 0, 0, 0, failed=f_wait)
        assert a_full == a_wait and "실패 1계정(로그인 1)" in a_wait[1] and W.done_status(len(f_wait)) == "완료·실패 확인", a_wait
        tries.begin_pass("p2")
        tries.ok("B", "로그인")                                                      # 대장 비밀번호 고쳐 로그인 성공 = 빠짐
        assert fails(wait) == {}, "로그인 성공한 계정은 실패에서 빠짐"
    ok("끝 상태·문구 = 마지막이 대기 바퀴여도 비밀번호 거부 계정 '실패(로그인)' 그대로 · 로그인 성공하면 빠짐")

    # ⑥ 월자료 실패 달 — 다시 시도 남으면 다음 바퀴에 다시(D-245 '그 회차 다시 안 부름' 부분 대체) · 3번째 실패 뒤 건너뜀
    with tempfile.TemporaryDirectory() as tmp:
        tries = TR.Tries(Path(tmp), CYC, line=lambda m: None)
        skip: set = set()
        for p in range(3):
            tries.begin_pass(f"p{p}")
            skip.add("주문별매출 202609")
            _patched([(CORE, "TRIES", tries)], lambda: COLL._docs_retry(
                "A", {"주문별매출 202609"}, ["주문별매출 202609: SiteChangedError: 쪽 수 다름"], skip))
            assert ("주문별매출 202609" in skip) == (p == 2), (p, skip)
        e = next(iter(tries.items.values()))
        assert (e["항목"], e["데이터"], e["시도"], e["사유"]) == ("월자료 주문별매출", "202609", 3, "SiteChangedError: 쪽 수 다름"), e
        skip2: set = {"라이브정산 202610"}
        _patched([(CORE, "TRIES", None)], lambda: COLL._docs_retry("A", {"라이브정산 202610"}, [], skip2))
        assert skip2 == {"라이브정산 202610"}, "watch 밖(사람 명령) = 지금 그대로(그 실행에서 다시 안 부름)"
    ok("월자료 실패 달 = 3번까지 다음 바퀴에 다시 · 그 뒤 건너뜀 · 사람 명령은 그대로")
