"""정산 런타임 검증 — p57_backlog_all_accounts ~ p67_manual_start (11개).

verify_settlement_runtime_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_settlement_runtime_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_runtime_common import D, ROOT, _patched, expect, ok  # noqa: E402

import sys
import tempfile
from contextlib import contextmanager
from datetime import date
from pathlib import Path


def p57_backlog_all_accounts():
    print("[P57] [실행 결과 종합] 남은 소급 = 바퀴 끝에 전 계정 저장 자료로 다시 셈(T-46 ⑤ · output (37) 보고 B ⑤) —"
          " 로그인 못 한 계정·중단된 바퀴도 판매분석·월자료·광고 남은 양이 잡힘")
    import json
    import os
    from datetime import timedelta
    from types import SimpleNamespace
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_download as TD
    import settlement_dl_accounts as ACCTS
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE
    import settlement_dl_fetch as FETCH
    import settlement_dl_rounds as ROUND
    import settlement_dl_stats as STATS
    from coupang_analytics import settlement_ads as AD
    from coupang_analytics import settlement_docs as DOC
    today = date.today()
    sales_all = (today - timedelta(days=1) - D("2026-01-01")).days + 1                # 1/1~어제 전부 빔
    wing_kinds = [k for k in DOC.KINDS if k not in DOC.RG_KINDS]
    docs_all = sum(len(DOC.due_months(k, today)) for k in wing_kinds)
    ads_all = len(AD.due_months(AD.FROM, today))

    class FakeLog:
        run_id, accounts = "t", []

        def __init__(self, base):
            self.rows, self.files, self.left = [], [], {}

        def heartbeat(self, *a, **k):
            pass

        def summary(self, **k):
            pass

        def line(self, m):
            pass

        def record(self, *a, **k):
            pass

        def saved(self, *a, **k):
            pass

        def remaining(self, account, kind, n, unit):
            self.left[(account, kind)] = (int(n), unit)
    accts = [SimpleNamespace(account_id="a1", nm="A-a1"), SimpleNamespace(account_id="b2", nm="B-b2")]

    def run_accounts(accts_, run, args):           # A 만 소급 단계를 돌고 '판매분석 0' 을 남김 · B = 로그인 실패(남은 값 없음)
        if run is COLL.cmd_backfill:
            CORE.LOG.remaining("A-a1", "판매분석", 0, "일")
        return 0
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "output" / "판매분석_일별").mkdir(parents=True)
        os.chdir(t)
        try:
            # A = 판매분석 1/1~어제 다 받음 · 월자료 주문별매출 1달 받음 · 광고 1달 받음(밀크런+광고정산+매출성장광고)
            days = {(D("2026-01-01") + timedelta(days=i)).isoformat(): {"수집": "x"} for i in range(sales_all)}
            (t / "output" / "판매분석_일별" / "a1.json").write_text(json.dumps(days), encoding="utf-8")
            ym = DOC.due_months("주문별매출", today)[0][0]
            (t / "v" / "월자료" / "A-a1").mkdir(parents=True)
            (t / "v" / "월자료" / "A-a1" / DOC.LEDGER).write_text(json.dumps({"주문별매출": {ym: "x"}}), encoding="utf-8")
            am = AD.due_months(AD.FROM, today)[-1][0]
            (t / "v" / "광고").mkdir(parents=True)
            for f in (f"A-a1_밀크런_{am}.xlsx", f"A-a1_광고정산_{am}.json", f"A-a1_매출성장광고_{am}.xlsx"):
                (t / "v" / "광고" / f).write_bytes(b"x")
            cycle = TD.RL.Totals()
            pat = [(TD.RL, "RunLog", FakeLog), (ACCTS, "load_accounts", lambda only: accts), (STATS, "_stats_in_child", lambda: None),
                   (ACCTS, "name_of", lambda a: a.nm), (ROUND, "_pending_jobs", lambda: 0), (ROUND, "CYCLE", cycle),
                   (CORE, "VERIFY", t / "v"), (CORE, "BASE", t / "b"), (FETCH, "INVENTORY", t / "inv"), (CORE, "JOBS", t / "b" / "_요청기록.json"),
                   (ROUND, "_run_accounts", run_accounts)]
            _patched(pat, lambda: ROUND._one_pass(SimpleNamespace(start=D("2026-01-01"), until="", dry_run=False)))
        finally:
            os.chdir(cwd)
    left = cycle.left
    assert left.get(("B-b2", "판매분석")) == (sales_all, "일"), left                     # 옛 코드 = B 줄 없음(남은 소급 적게 셈)
    assert left.get(("B-b2", "월자료")) == (docs_all, "달"), left
    assert left.get(("B-b2", "광고")) == (ads_all, "달"), left
    assert left.get(("A-a1", "판매분석")) == (0, "일") and left.get(("A-a1", "월자료")) == (docs_all - 1, "달"), left
    assert left.get(("A-a1", "광고")) == (ads_all - 1, "달"), left
    block = "\n".join(TD.RL.result_block(cycle))
    assert f"판매분석 {sales_all}일(1계정)" in block, block
    ok("바퀴 끝 전 계정 다시 셈 — 로그인 못 한 계정 판매분석·월자료·광고 전부 · 받은 계정은 저장 자료 기준")


def p58_stats_keep_latest():
    print("[P58] 정산집계 = 최신 3개만 output/정산 · 나머지는 보관/YYYY-MM/(파일 이름 날짜) 로 이동 · 삭제 없음(D-243 ② · T-46)")
    from coupang_analytics import settlement_store as STORE
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        names = ["정산집계_260930_180001.xlsx", "정산집계_261001_180001.xlsx", "정산집계_261101_180001.xlsx",
                 "정산집계_261114_180001.xlsx", "정산집계_261115_010229.xlsx"]
        for i, n in enumerate(names):
            (base / n).write_bytes(bytes([i]))
        (base / "정산집계_수동.xlsx").write_bytes(b"m")                                     # 이름 규칙 밖 = 손대지 않음
        moved = STORE.rotate_stats(base)
        assert sorted(p.name for p in base.glob("정산집계_*.xlsx")) == ["정산집계_261101_180001.xlsx", "정산집계_261114_180001.xlsx",
                                                                      "정산집계_261115_010229.xlsx", "정산집계_수동.xlsx"]
        assert (base / "보관" / "2026-09" / names[0]).read_bytes() == b"\x00" and (base / "보관" / "2026-10" / names[1]).exists()
        assert moved == 2 and STORE.rotate_stats(base) == 0, moved                          # 멱등
    ok("정산집계 최신 3개 · 옛 것 보관/YYYY-MM 이동 · 이름 규칙 밖 그대로 · 멱등")


def p59_suspended_pending():
    print("[P59] 정지 계정(_계정정지.json · D-199)의 요청됨·요청예정 = 회차 완료 판단 수에서 뺌 · 받기는 계속(D-215) ·"
          " [실행 결과 종합] '정지 계정 대기 N건 — 확인 필요' 따로 표시(T-46 ⑦ · output (37) hide4u 9건 · 소유자 A안)")
    import json
    import os
    from types import SimpleNamespace
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_dl_core as CORE
    import settlement_dl_rounds as ROUND
    from coupang_analytics import settlement_jobs as SJ
    from coupang_analytics import settlement_runlog as RLG
    from coupang_analytics import settlement_watch as W
    hide = "장성원-온라이프-(계정사용불가)-hide4u"
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            Path("output").mkdir()
            Path("output/_계정정지.json").write_text(json.dumps({"hide4u": {"업체코드": "", "struck_at": "2026-11-11T18:23:40"}}),
                                                    encoding="utf-8")
            jobs = Path(tmp) / "_요청기록.json"
            js = [SJ.Job(hide, "윙", "주정산", f"r{i}", "2026-01-05", "2026-01-11", "2026-01-30", status=SJ.ST_REQUESTED)
                  for i in range(9)]
            js += [SJ.Job("가-dehide4u", "윙", "주정산", "x", "2026-01-05", "2026-01-11", "2026-01-30", status=SJ.ST_PLANNED),
                   SJ.Job(hide, "윙", "주정산", "done", "2026-01-05", "2026-01-11", "2026-01-30", status=SJ.ST_DONE)]
            SJ.save_jobs(jobs, js)
            pending, susp = _patched([(CORE, "JOBS", jobs)], lambda: (ROUND._pending_jobs(), ROUND._suspended_pending()))
            assert pending == 1, pending                                   # 옛 코드 = 10 → 'later' 반복(회차 '완료' 못 함)
            assert susp == {hide: 9}, susp                                 # '-dehide4u' 는 다른 계정(끝이 '-hide4u' 아님)
            lg = SimpleNamespace(rows=[], unresolved_failures=lambda: {})
            fails = _patched([(CORE, "JOBS", jobs), (CORE, "LOG", lg)], ROUND._watch_failures)
            assert fails == {hide: "정지 계정 받기 대기"}, fails
            act, why = W.plan_after_pass(False, 0, 0, 0, failed=fails)
            assert act == "done" and "확인 필요" in why and W.done_status(len(fails)) == "완료·실패 확인", (act, why)
        finally:
            os.chdir(cwd)
    with tempfile.TemporaryDirectory() as tmp:
        lg = RLG.RunLog(Path(tmp), echo=lambda m: None)
        lg.remaining(hide, "판매분석", 0, "일")
        b = RLG.result_block(lg, suspended={hide: 9})
        assert b[1] == "판정: 일부 실패 --> 확인 필요", b[1]
        assert f"정지 계정 대기 9건 — 확인 필요(완료 판단에서 뺌 · 받기는 계속 D-215)" in b, b
        assert f"  - {hide}: 9건" in b and "정지 계정 대기 9" in b[-1], b
        assert "정지 계정 대기" not in "\n".join(RLG.result_block(lg)), "정지 계정 없으면 줄 없음(지금 그대로)"
    ok("정지 계정 대기 = 완료 판단에서 뺌 · 따로 '확인 필요' 표시 · 완료·실패 확인 · 다른 계정 이름 끝 혼동 없음")


def _t113_fake_log(rows: list, beats: list):
    class FakeLog:
        run_id, files, left, accounts = "t", [], {}, []
        csv = Path("처리기록_t.csv")

        def __init__(self, *a, **k):
            self.rows = rows

        def record(self, acct, step, result, reason="", **k):
            rows.append({"계정": acct, "단계": step, "결과": result, "사유": reason})

        def error(self, acct, step, exc, *a, **k):
            rows.append({"계정": acct, "단계": step, "결과": "실패", "사유": repr(exc)})

        def heartbeat(self, status, detail="", **k):
            beats.append((status, detail))

        def line(self, m):
            beats.append(("줄", m))

        def summary(self, **k):
            pass
    return FakeLog


def p60_memory_floor_finally():
    print("[P60] T-113 (다) 바퀴 끝 finally 의 MemoryError(11-18 06:53 _backlog_left) — 밖으로 새지 않고(처리 안 된 예외 창 없음)"
          " 처리기록 '실패'·_현재상태 '메모리 부족' 기록 · 처리 안 된 MemoryError = 기록 후 종료코드 3")
    from types import SimpleNamespace
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_download as TD
    import settlement_dl_accounts as ACCTS
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE
    import settlement_dl_rounds as ROUND
    import settlement_dl_stats as STATS
    import settlement_dl_watch as WATCH
    rows, beats = [], []

    def boom(*a):
        raise MemoryError()
    pat = [(TD.RL, "RunLog", _t113_fake_log(rows, beats)), (ACCTS, "load_accounts", lambda only: ["a"]),
           (STATS, "_stats_in_child", lambda: None), (ACCTS, "name_of", lambda a: a), (ROUND, "_pending_jobs", lambda: 0),
           (ROUND, "_suspended_pending", lambda: {}), (ROUND, "CYCLE", TD.RL.Totals()), (ROUND, "_run_both", lambda accts, a: 0),
           (COLL, "_backlog_left", boom), (CORE, "_RESERVE", [bytearray(1)])]
    stopped, _work = _patched(pat, lambda: ROUND._one_pass(SimpleNamespace(start=D("2026-01-01"), until="", dry_run=False)))
    assert stopped is False, stopped                                      # 옛 코드 = MemoryError 가 _one_pass 밖으로 샘(재현 확인)
    fail = [r for r in rows if r["단계"] == "남은 소급 계산"]
    assert fail and fail[0]["결과"] == TD.RL.FAIL and "메모리 부족" in fail[0]["사유"] and "커밋" in fail[0]["사유"], rows
    assert any("메모리 부족" in d for s, d in beats if s == "작동중"), beats
    rows.clear(), beats.clear()
    log = _t113_fake_log(rows, beats)()
    rc = _patched([(CORE, "LOG", log), (CORE, "_RESERVE", [bytearray(1)])], lambda: WATCH._memory_floor_exit(MemoryError()))
    assert rc == 3 and beats[-1][0] == "종료" and "메모리 부족" in beats[-1][1], beats
    assert any(r["단계"] == "정산 종료" and r["결과"] == TD.RL.FAIL for r in rows), rows
    ok("finally MemoryError = 처리기록 '실패'(커밋 MB 포함)·상태 '메모리 부족' · 바퀴는 실패로 끝나고 감시는 계속 · 처리 안 된 것 = 기록 후 3")


def p61_self_exit_when_taskkill_fails():
    print("[P61] T-113 (다) 앱 종료 감시의 자기 종료 — taskkill 이 안 먹어도(11-18 07:00:02 메모리 바닥) 사유 기록 후 프로세스 직접 종료")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_download as TD
    import settlement_dl_core as CORE
    import settlement_dl_watch as WATCH
    from coupang_analytics import app_process as AP

    class Exited(BaseException):
        pass

    def fake_exit(code):
        raise Exited(code)
    for heartbeat_fails in (False, True):
        rows, beats = [], []
        log = _t113_fake_log(rows, beats)()
        if heartbeat_fails:
            def hb(*a, **k):
                raise MemoryError()
            log.heartbeat = hb
        pat = [(CORE, "LOG", log), (AP, "watch_parent", lambda pid, fn: fn()),
               (AP, "kill_self_tree", lambda: "taskkill 종료코드 128"), (TD.os, "_exit", fake_exit)]
        try:
            _patched(pat, lambda: WATCH._watch_app(4321))
            raise AssertionError("자기 종료 안 함")                     # 옛 코드 = kill_self_tree 가 돌아오면 그대로 살아 있음
        except Exited as e:
            assert e.args == (1,), e.args
        if not heartbeat_fails:
            assert "자기 종료 명령 실패(taskkill 종료코드 128)" in beats[-1][1], beats
    real = AP.subprocess.run

    def no_proc(*a, **k):
        raise OSError("가짜 — 새 프로세스 못 만듦")
    AP.subprocess.run = no_proc
    try:
        assert AP.kill_self_tree() == "taskkill 실행 실패 OSError"
    finally:
        AP.subprocess.run = real
    ok("taskkill 실패·기록 실패 둘 다 os._exit(1) · 상태에 '자기 종료 명령 실패(사유)' · kill_self_tree 는 실패 사유 반환")


def p62_stats_separate_process():
    print("[P62] T-113 (나) 바퀴 끝 정산 집계 = 별도 짧은 프로세스(stats --run-id --result) — 같은 실행 로그에 이어 씀·"
          "상태 파일 안 덮음·집계 파일 기록 · 자식 실패 = 종료코드·오류 로그로 바퀴 '실패'")
    import os
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_download as TD
    import settlement_dl_core as CORE
    import settlement_dl_stats as STATS
    cwd, env_old = os.getcwd(), {k: os.environ.get(k) for k in ("COUPANG_DATA_ROOT", "LOCALAPPDATA")}
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        for sub in ("파일/비용", "쿠팡지급내역", "검증자료"):
            (t / "output" / "정산" / sub).mkdir(parents=True)
        os.environ["COUPANG_DATA_ROOT"], os.environ["LOCALAPPDATA"] = str(t), str(t)   # 자식도 같은 데이터 폴더 · 키 없음(API 안 부름)
        os.chdir(t)
        try:
            log = TD.RL.RunLog(CORE.BASE)
            log.heartbeat("작동중", "부모 상태")
            _patched([(CORE, "LOG", log)], STATS._stats_in_child)
            outs = [f for a, f, n in log.files if n == "정산 집계"]
            assert len(outs) == 1 and Path(outs[0]).exists() and Path(outs[0]).parent == (t / "output" / "정산").resolve(), log.files
            text = log.text.read_text(encoding="utf-8")
            assert "명령 stats" in text and "집계 정산 파일 0개" in text and "집계 뒤 · 정산 프로세스 커밋" in text \
                and "정산 집계 = 별도 프로세스(최고 커밋" in text and text.count("[메모리]") >= 3, text   # ⚠ 여부 = 이 PC 상태
            assert "집계 시작 · 집계 프로세스 커밋" in text and "집계 끝 · 집계 프로세스 커밋" in text, \
                "자식도 같은 실행 로그에 [메모리] 줄(D-346 ④)"
            assert "부모 상태" in log.status.read_text(encoding="utf-8"), "자식이 _현재상태.txt 를 덮지 않음"
            assert not list(log.dir.glob("_집계결과_*.json")), "결과 JSON 은 읽고 지움"
            assert not list(log.dir.glob("처리기록_*.csv")) or log.csv.exists(), "새 실행ID 기록 파일 안 만듦"
            (t / "output" / "정산" / "파일" / "깨짐.xlsx").write_bytes(b"not a zip")
            try:
                _patched([(CORE, "LOG", log)], STATS._stats_in_child)
                raise AssertionError("자식 실패를 숨김")
            except RuntimeError as exc:
                assert "종료코드 1" in str(exc) and log.errors.name in str(exc), exc
            assert "정산 집계" in log.errors.read_text(encoding="utf-8"), "자식 추적은 같은 실행ID 오류 로그"
        finally:
            os.chdir(cwd)
            for k, v in env_old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    ok("자식 프로세스 집계 → 같은 실행 로그·집계 파일 기록·상태 파일 그대로 · 깨진 파일 = 자식 종료코드 1 + 같은 오류 로그 → 바퀴 실패")


def p63_own_chrome_sweep():
    print("[P63] T-113 (라) 바퀴 사이 Chrome 정리 = 정산 프로세스 자손만(앱·소유자·부모 없는 앱 몫 안 건드림) · 수·메모리 기록")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_dl_core as CORE
    import settlement_dl_watch as WATCH
    from coupang_analytics import settlement_memory as MEM
    MB = 1 << 20
    text = "\n".join("\t".join(map(str, r)) for r in (
        (200, 100, 300 * MB, 1, 1, 1), (201, 200, 50 * MB, 1, 0, 1), (202, 201, 10 * MB, 1, 0, 1),   # 정산(100)이 띄운 Chrome 트리
        (300, 50, 200 * MB, 1, 1, 1), (301, 300, 40 * MB, 1, 0, 1),                                  # 앱(50) Chrome
        (400, 60, 500 * MB, 0, 1, 1),                                                                 # 소유자 Chrome
        (500, 999, 100 * MB, 1, 1, 0), (501, 500, 20 * MB, 1, 0, 1)))                                 # 부모 없는 우리 Chrome(앱 몫 잔여)
    rows = MEM.parse_census(text + "\n")
    assert MEM.own_tree(rows, 100) == [200, 201, 202], MEM.own_tree(rows, 100)
    assert MEM.summarize(rows, [200, 201, 202]) == {"전체": 8, "전체MB": 1220, "우리": 7, "부모없는우리": 1, "정산자손": 3}
    expect(ValueError, lambda: MEM.parse_census("1\t2\t3\n"), "형식 다른 줄 = 오류(조용히 빼지 않음)")
    killed, calls = [], [0]

    def census(_d):
        calls[0] += 1
        return rows if calls[0] == 1 else [r for r in rows if r["pid"] not in (200, 201, 202)]
    real = MEM.subprocess.run
    MEM.subprocess.run = lambda cmd, **k: killed.append(cmd)
    try:
        n = _patched([(MEM, "_census", census)], lambda: MEM.sweep_own_chrome(root_pid=100))
    finally:
        MEM.subprocess.run = real
    assert killed == [["taskkill", "/F", "/T", "/PID", "200"]], killed           # 맨 위 하나만 트리째 · 300·400·500 안 건드림
    assert n["종료"] == 3 and n["남은자손"] == 0 and n["부모없는우리"] == 1, n
    beats = []
    log = _t113_fake_log([], beats)()
    _patched([(CORE, "LOG", log), (MEM, "sweep_own_chrome", lambda: n)], WATCH._between_passes)
    line = beats[-1][1]
    assert "남은 Chrome 3개 종료(남음 0)" in line and "PC Chrome 8개" in line and "부모 없는 우리 Chrome 1개" in line \
        and "정산 프로세스 커밋" in line, line

    def fail():
        raise OSError("가짜 조회 실패")
    _patched([(CORE, "LOG", log), (MEM, "sweep_own_chrome", fail)], WATCH._between_passes)
    assert "⚠ Chrome 확인 실패(OSError" in beats[-1][1], beats[-1]
    ok("자손 3개만 taskkill /T(맨 위 1번) · 앱·소유자·부모 없는 앱 몫 그대로 · 전체 수·MB·남은 수·커밋 기록 · 조회 실패 사유 기록")


def _fake_mem(samples: list):
    """가짜 측정 Tracker — samples 를 차례로 돌려줌(마지막 값 반복) · 시각 고정 01:02:03."""
    from datetime import datetime
    from coupang_analytics import memory_log as ML
    seq = list(samples)
    return ML.Tracker("정산 프로세스", measure_fn=lambda: seq.pop(0) if len(seq) > 1 else seq[0],
                      clock=lambda: datetime(2026, 11, 19, 1, 2, 3))


def p64_memory_log_line():
    print("[P64] D-346 ④ [메모리] 줄 — 프로세스 커밋·PC 사용 가능/전체·Chrome 수·MB · 기준선(PC < 15% · 프로세스 > 1GB) ⚠메모리 · "
          "측정 못 함도 그 칸에 사유 · 종합 한 줄(최고 시각·단계·⚠ 횟수) · 별도 프로세스 합침")
    from coupang_analytics import memory_log as ML
    S = ML.Sample
    t = _fake_mem([S((500, 600), (8000, 16000), (10, 900, 0))])
    ln = t.line("바퀴 시작")
    assert ln == ("  [메모리] 바퀴 시작 · 정산 프로세스 커밋 500MB(최고 600MB) · PC 사용 가능 8000/16000MB(50%) · "
                  "Chrome 10개 900MB"), ln
    t = _fake_mem([S((300, 300), "", ""), S((1100, 1300), (2000, 16000), (207, 9000, 3)),
                   S("측정 못 함(OSError: 가짜)", (9000, 16000), "측정 못 함(OSError: 스냅샷)")])
    lines: list = []
    with t.around("검증 수집 A", lines.append):
        pass
    ln = lines[0]
    assert ln.startswith("  [메모리] ⚠메모리(PC 사용 가능 12% < 15% · 정산 프로세스 1100MB > 1024MB) 검증 수집 A 뒤 · ") \
        and "커밋 1100MB(최고 1300MB) · 전 300MB → +800MB" in ln and "Chrome 207개 9000MB(메모리 못 읽은 3개)" in ln, ln
    ln = t.line("계정 끝")
    assert "정산 프로세스 커밋 측정 못 함(OSError: 가짜)" in ln and "Chrome 측정 못 함(OSError: 스냅샷)" in ln \
        and "⚠메모리" not in ln, ln
    for x in (lines[0], ln):
        assert "❌" not in x and "실패" not in x, f"오류 판정 단어 없음(앱 종합 오류 수에 안 섞임) {x}"
    assert t.summary() == ("[메모리] 최고 커밋 1300MB(01:02:03 검증 수집 A 뒤) · PC 사용 가능 최저 12%(01:02:03 검증 수집 A 뒤) · "
                           "⚠메모리 1회(기준 PC 사용 가능 < 15% 또는 프로세스 > 1024MB) · 측정 2회(못 잰 칸 2개)"), t.summary()
    child = _fake_mem([S((1229, 1345), (1500, 16000), (5, 100, 0))])
    child.line("집계 끝")
    t.merge(child.state(), "집계 프로세스")
    s = t.summary()
    assert "최고 커밋 1345MB(01:02:03 집계 프로세스 집계 끝)" in s and "최저 9%(01:02:03 집계 프로세스 집계 끝)" in s \
        and "⚠메모리 2회" in s and "측정 3회" in s, s
    assert ML.Tracker("x", measure_fn=lambda: None).summary() == "[메모리] 이번 실행 측정 0회 — 기록 없음(확인 필요)"

    def boom():
        raise OSError("kernel32 없음")
    assert ML._try(boom).startswith("측정 못 함(OSError"), "측정 실패는 사유 문자열(실행 계속 · 폴백 값 없음)"
    real = ML.measure()                                    # 실제 PC(Windows) 한 번 — 새 프로세스 없이 숫자 셋
    assert isinstance(real.proc, tuple) and isinstance(real.pc, tuple) and isinstance(real.chrome, tuple), real
    ok("줄 형식·⚠ 두 기준·증가분·측정 못 함 사유·종합(최고·최저 시각·단계·⚠ 횟수)·자식 합침 · 실제 측정 숫자 셋")


def p65_settlement_memory_lines():
    print("[P65] D-346 ④ 정산 단계 경계 [메모리] — 바퀴 시작·집계 전·집계 뒤(자식 최고 합침)·계정마다·검증·광고·판매분석 전후 · "
          "회차 [실행 결과 종합]에 메모리 한 줄")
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
    import settlement_dl_watch as WATCH
    from coupang_analytics import memory_log as ML
    S = ML.Sample
    rows, beats = [], []
    mem = _fake_mem([S((40, 50), (8000, 16000), (3, 300, 0))])
    pat = [(TD.RL, "RunLog", _t113_fake_log(rows, beats)), (ACCTS, "load_accounts", lambda only: ["a"]), (CORE, "MEMLOG", mem),
           (STATS, "_stats_in_child", lambda: None), (ACCTS, "name_of", lambda a: a), (ROUND, "_pending_jobs", lambda: 0),
           (ROUND, "_suspended_pending", lambda: {}), (ROUND, "CYCLE", TD.RL.Totals()), (ROUND, "_run_both", lambda accts, a: 0),
           (COLL, "_backlog_left", lambda accts, a: None)]
    _patched(pat, lambda: ROUND._one_pass(SimpleNamespace(start=D("2026-01-01"), until="", dry_run=False)))
    text = [m for s, m in beats if s == "줄"]
    assert any("[메모리] 바퀴 시작 · 정산 프로세스 커밋 40MB" in m for m in text) and any("[메모리] 집계 전 ·" in m for m in text), text
    calls, beats[:] = [], []
    log = _t113_fake_log(rows, beats)()
    pats = [(FETCH, "cmd_request", lambda *a: None), (FETCH, "cmd_download", lambda *a: None), (SESS.time, "sleep", lambda s: None),
            (COLL, "collect_verify", lambda *a: calls.append("검증")), (COLL, "collect_ads", lambda *a: calls.append("광고")),
            (COLL, "collect_sales", lambda *a: 0), (COLL, "collect_docs", lambda *a: 0), (COLL, "request_docs", lambda *a: 0),
            (ACCTS, "name_of", lambda a: "A"), (CORE, "LOG", log), (CORE, "MEMLOG", mem)]
    args = SimpleNamespace(dry_run=False, until="", start=D("2026-01-01"), command="watch", hidden=True)
    _patched(pats, lambda: (COLL.cmd_run(None, None, args, []), COLL.cmd_backfill(None, None, args, [])))
    text = [m for s, m in beats if s == "줄"]
    for stage in ("검증 수집 A 뒤", "광고(보고서 TSV→xlsx) A 뒤", "판매분석·쿠폰 A 뒤"):
        assert any(f"[메모리] {stage} · 정산 프로세스 커밋 40MB(최고 50MB) · 전 " in m for m in text), (stage, text)
    beats[:] = []

    @contextmanager
    def fake_session(*a, **k):
        yield None

    def cmd_backfill(a, b, args, jobs):          # 가짜 단계 — 이름 cmd_backfill → 줄 단계 '소급'
        pass
    _patched([(CORE, "LOG", log), (CORE, "MEMLOG", mem), (SESS, "session", fake_session), (ACCTS, "name_of", lambda a: a),
              (FETCH, "past_until", lambda a: False), (FETCH.SJ, "load_jobs", lambda p: [])],
             lambda: ROUND._run_accounts(["가", "나"], cmd_backfill, args))
    text = [m for s, m in beats if s == "줄"]
    assert any("[메모리] 소급 가 끝 ·" in m for m in text) and any("[메모리] 소급 나 끝 ·" in m for m in text), text
    beats[:] = []
    cyc = TD.RL.Totals()
    cyc.passes = 1
    _patched([(CORE, "LOG", log), (CORE, "MEMLOG", mem), (ROUND, "CYCLE", cyc), (ROUND, "_pending_jobs", lambda: 0),
              (ROUND, "_suspended_pending", lambda: {}),
              (TD.RL, "result_block", lambda *a, **k: ["===== [실행 결과 종합] =====", "판정: 완료", "==> 완료"])],
             lambda: WATCH._cycle_close("완료", "끝"))
    text = [m for s, m in beats if s == "줄"]
    assert text[-2].startswith("[메모리] 최고 커밋 50MB(01:02:03 바퀴 시작)") and text[-1] == "==> 완료", text
    ok("바퀴 시작·집계 전 · 검증·광고·판매분석 뒤(전 값·증가분) · 계정마다 · 회차 종합 끝 '==>' 바로 위에 메모리 한 줄")


def p66_openblas_one_thread():
    print("[P66] T-113 D-346 OpenBLAS 1스레드 — 정산 프로그램을 읽은 자식 프로세스가 openpyxl·numpy 를 불러도 커밋 < 100MB "
          "(옛 = 22스레드 노트북 9→703MB) · 앱 진입점도 numpy 를 부를 import 보다 먼저")
    import os
    import subprocess
    code = ("import importlib.util, sys\n"
            f"sys.path.insert(0, {str(ROOT / 'tools')!r})\n"                  # 실제 실행(python tools/….py)과 같게 — 형제 모듈 settlement_dl_*
            f"spec = importlib.util.spec_from_file_location('sd', {str(ROOT / 'tools' / 'settlement_download.py')!r})\n"
            "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
            "import openpyxl, numpy, os\n"
            "from coupang_analytics import settlement_memory as M\n"
            "print(os.environ.get('OPENBLAS_NUM_THREADS'), M.commit_mb()[0])\n")
    env = {k: v for k, v in os.environ.items() if k != "OPENBLAS_NUM_THREADS"}
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=120)
    assert r.returncode == 0, r.stderr[-500:]
    val, mb = r.stdout.split()[-2:]
    assert val == "1" and int(mb) < 100, f"OPENBLAS_NUM_THREADS={val} · 커밋 {mb}MB"
    src = (ROOT / "ui" / "app_qt.py").read_text(encoding="utf-8")
    at = src.index('os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")')
    assert at < src.index("from coupang_analytics"), "앱: numpy 를 부를 수 있는 우리 모듈 import 보다 먼저"
    ok(f"정산 프로그램 자식 = OPENBLAS_NUM_THREADS 1 · openpyxl+numpy 뒤 커밋 {mb}MB(< 100MB) · 앱 진입점 순서 맞음")


def p67_manual_start():
    print("[P67] 정산 탭 '정산 시작'(--manual · D-354) — 이번 회차 '완료' 기록·①완료 대기 없이 바로 받음 · ①이 도는 중이면 대기 · "
          "무인(18:00)·전체실행은 그대로")
    import json as _json
    import os
    from datetime import datetime as RealDT, timedelta
    from types import SimpleNamespace
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_dl_core as CORE
    import settlement_dl_rounds as ROUND
    import settlement_dl_session as SESS
    import settlement_dl_watch as WATCH
    from coupang_analytics import app_process as AP
    from coupang_analytics import settlement_runlog as RLG
    from coupang_analytics import settlement_watch as W
    D = RealDT
    assert AP.settlement_watch_cmd(4321, manual=True)[0][-4:] == ["watch", "--parent", "4321", "--manual"]
    assert "--manual" not in AP.settlement_watch_cmd(4321)[0], "무인(18:00)은 그대로"
    assert "--manual" not in AP.settlement_watch_cmd(4321, since=D(2026, 11, 19, 9))[0], "전체실행은 그대로"
    panel = (ROOT / "ui" / "settlement_status_panel_qt.py").read_text(encoding="utf-8")
    assert "start_settlement_watch(self.log, manual=True)" in panel, "정산 탭 버튼 = 수동 모드"

    def run(manual, marker_at, busy=False):
        clock = {"now": D(2026, 11, 19, 11, 22, 29)}
        passes = []
        stage = Path("output") / "쿠팡데이타분석_실행단계.json"
        if marker_at:
            stage.write_text(_json.dumps({"date": f"{marker_at:%Y-%m-%d}", "stage": "sales", "at": marker_at.isoformat()}),
                             encoding="utf-8")
        W.write_done(ROUND.DONE_FILE, marker_at.isoformat(timespec="seconds") if marker_at else "x", "done",
                     "받을 수 있는 정산 파일 다운로드 완료", failed=7)

        class FakeDT(RealDT):
            @classmethod
            def now(cls, tz=None):
                return clock["now"]

        def fake_sleep(sec):
            clock["now"] += timedelta(seconds=max(sec, 1))
        olds = (CORE.datetime, SESS.time.sleep, ROUND._one_pass, ROUND._rest_pass, ROUND._pending_jobs, ROUND._retry_count, CORE.LOG,
                W.sales_in_progress)
        args = SimpleNamespace(parent=0, ledger_synced=True, until="", until_at=None, hidden=False, manual=manual)   # 대장 반영(D-366 ②) = P69
        try:
            CORE.datetime, SESS.time.sleep = FakeDT, fake_sleep
            ROUND._one_pass = lambda a: (passes.append(clock["now"]), (False, 3 if len(passes) == 1 else 0))[1]
            ROUND._rest_pass = ROUND._one_pass                                     # 다음 바퀴 = 남은 일 바퀴(D-382)
            ROUND._pending_jobs, ROUND._retry_count = (lambda: 0), (lambda: 0)
            CORE.LOG = RLG.RunLog(CORE.BASE, now=clock["now"], echo=lambda m: None)
            CORE.LOG.heartbeat = lambda st, msg: None
            W.sales_in_progress = lambda *a, **k: ((True, "①판매수집 진행 중") if busy and not passes and
                                                   clock["now"] < D(2026, 11, 19, 12) else (False, ""))
            rc = WATCH.cmd_watch(args)
        finally:
            (CORE.datetime, SESS.time.sleep, ROUND._one_pass, ROUND._rest_pass, ROUND._pending_jobs, ROUND._retry_count, CORE.LOG,
             W.sales_in_progress) = olds
        if stage.exists():
            stage.unlink()
        return rc, passes

    old_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            (Path(tmp) / "output").mkdir()
            done_at = D(2026, 11, 19, 7, 48, 19)                              # 11-19 운용 PC 실측: 이번 회차 ① 07:48 · 정산 '완료'
            assert run(False, done_at)[1] == [], "옛 동작(무인) = 이미 끝남 → 받지 않고 종료(D-091 그대로)"
            rc, passes = run(True, done_at)
            assert rc == 0 and passes and passes[0] == D(2026, 11, 19, 11, 22, 29), ("수동 = 완료 기록 있어도 바로 받음", passes)
            assert run(True, None)[1], "수동 = 이번 회차 ① 기록이 없어도 받음(①완료 대기 없음)"
            rc, passes = run(True, done_at, busy=True)
            assert passes and passes[0] >= D(2026, 11, 19, 12), ("①이 도는 중 = 끝날 때까지 대기 뒤 받음", passes)
        finally:
            os.chdir(old_cwd)
    ok("버튼 = --manual · 완료 기록·① 미완료여도 바로 받음 · ① 진행 중이면 대기 · 무인·전체실행 = 그대로(D-021·D-091)")
