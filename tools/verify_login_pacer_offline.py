"""PC 공용 로그인 간격 + 정산 로그인 차단 뒤 10분 쉼 오프라인 검증 — D-465(소유자 2026-12-14 18:19). 쿠팡·로그인 접속 없음.

가짜 시계·가짜 sleep·임시 상태 파일로:
  ① 두 '프로세스'(별도 Pacer 인스턴스)가 같은 파일로 제출 간격을 지킴 · 동시에 기다려도 차례가 겹치지 않음(예약)
  ② 세션 살아 있는 계정 = 제출 없음 → 대기 없음 · 새 로그인 = 실제 제출(autofill) 직전에 대기 · 반자동 재시도 제출도 간격
  ③ 정산 로그인 차단 → 10분 쉼 기록 → 정산의 다음 제출은 쉼 끝까지 기다림 · ①(정산 밖)은 쉼 무시·간격만
  ④ 회차 끝(until) 전에 차례가 안 오면 기다리지 않음(PaceStop · 차례 예약 안 함) → 정산 계정 순회 = '멈춤 시각' 흐름으로 중단
  ⑤ 상태 파일을 못 읽거나 못 쓰면 ⚠ 로그 + 이 프로세스 안에서만 간격·쉼
  ⑥ ① 로그인 패스 자체 sleep 없음(공용 대기와 두 번 기다리지 않음)

    python tools/verify_login_pacer_offline.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

from coupang_analytics import config  # noqa: E402
from coupang_analytics import login_pacer as LP  # noqa: E402
from coupang_analytics import login_today as LT  # noqa: E402
from coupang_analytics import pipeline_sales as PS  # noqa: E402
from coupang_analytics import pipeline_login as PL  # noqa: E402
from coupang_analytics.input_list import Account  # noqa: E402

T0 = datetime(2026, 12, 14, 10, 0, 0).timestamp()
GAP = 60.0


def ok(msg):
    print(f"  ✔ {msg}")


class Clock:
    """공유 가짜 시계 — sleep 하면 시각이 그만큼 감(advance=False 면 기록만)."""

    def __init__(self, t=T0, advance=True):
        self.t, self.advance, self.slept = t, advance, []

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.slept.append(round(s, 3))
        if self.advance:
            self.t += s


def pacer(path, clk):
    return LP.Pacer(path, clock=clk, sleep=clk.sleep, rand=lambda a, b: GAP)


def state(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def p1_two_processes(tmp: Path):
    print("[P1] 두 프로세스(별도 인스턴스)가 같은 파일로 제출 간격을 지킴")
    path = tmp / "p1" / "login_pace.json"
    clk = Clock()
    a, b = pacer(path, clk), pacer(path, clk)
    assert a.before_submit(lambda m: None) == 0 and clk.slept == [], clk.slept          # 기록 없음 = 첫 제출 대기 없음
    clk.t += 10
    lines = []
    assert b.before_submit(lines.append) == GAP - 10 and clk.slept == [GAP - 10], clk.slept   # 다른 프로세스의 제출 기준
    assert any("[로그인 간격] 다음 로그인까지 50초 대기(PC 공용" in x for x in lines), lines
    assert state(path)["last_submit"] == T0 + GAP
    ok("A 제출 10초 뒤 B = 50초 기다림(A 의 제출 시각 기준) · 로그 '[로그인 간격] … 대기(PC 공용)'")
    # 둘이 같은 순간 기다리기 시작해도 차례 예약으로 겹치지 않음(시계를 멈춘 채 두 번 예약)
    still = Clock(T0 + GAP, advance=False)
    a2, b2 = pacer(path, still), pacer(path, still)
    a2.before_submit(lambda m: None)
    b2.before_submit(lambda m: None)
    assert still.slept == [GAP, 2 * GAP], still.slept
    assert state(path)["last_submit"] == T0 + 3 * GAP
    ok("같은 순간 두 프로세스 = 60초·120초 차례(예약) — 같은 시각에 함께 제출 안 함")


class FakeB:
    """로그인 경로용 가짜 브라우저 — 제출(autofill) 시각을 기록."""

    def __init__(self, clk, auth=False, done=True, code="success"):
        self.clk, self.auth, self.done, self.code = clk, auth, done, code
        self.submits, self.gotos = [], []
        self.page = SimpleNamespace(wait_for_timeout=lambda ms: None, url="https://wing.coupang.com/")

    def show(self):
        pass

    def hide(self):
        pass

    def goto(self, url):
        self.gotos.append(self.clk())

    def authenticated(self):
        return self.auth

    def autofill_login(self, aid, pw, on_log=None):
        self.submits.append(self.clk())
        return True

    def wait_for_login(self, **_k):
        return self.done

    def classify_login(self):
        return self.code, f"{self.code} 화면"


def p2_submit_only(tmp: Path):
    print("[P2] 세션 살아 있으면 대기 없음 · 새 로그인 = 실제 제출 직전 대기 · 반자동 재시도 제출도 간격")
    clk = Clock()
    path = tmp / "p2" / "login_pace.json"
    old = LP.use(pacer(path, clk))
    try:
        acc = Account("acc1", "대표", "가게A")
        alive = FakeB(clk, auth=True)
        assert PL._ensure_login(alive, acc, "pw1", lambda m: None, login=True) is True
        assert alive.submits == [] and clk.slept == [] and not path.exists(), (alive.submits, clk.slept)
        ok("세션 재사용 계정 = 제출 0 · 대기 0 · 공용 기록 안 건드림")
        lines = []
        b1, b2 = FakeB(clk), FakeB(clk)
        assert PL._login_with_candidates(b1, acc, ["pw1"], lines.append, login=True, semi=False) is True
        assert PL._login_with_candidates(b2, Account("acc2", "대표", "가게B"), ["pw2"], lines.append,
                                         login=True, semi=False) is True
        assert b1.submits == [T0] and b2.submits == [T0 + GAP], (b1.submits, b2.submits)
        assert clk.slept == [GAP], clk.slept
        assert b2.gotos[-1] == T0 + GAP, "기다린 뒤 로그인 화면 다시 열고 제출"
        ok("새 로그인 2계정 = 첫 제출 바로 · 둘째 제출은 60초 뒤(제출 직전 대기 · 기다린 뒤 로그인 화면 다시 엶)")
        b3 = FakeB(clk)
        got = PS._semi_retry_login(b3, acc, "pw1", lambda m: None, 60.0)
        assert b3.submits == [T0 + 2 * GAP] and clk.slept == [GAP, GAP], (b3.submits, clk.slept)
        assert got == (True, False), got
        ok("반자동 1회 재시도의 제출도 공용 간격(60초) 뒤")
    finally:
        LP.use(old)


def p3_settle_rest(tmp: Path):
    print("[P3] 정산 로그인 차단 → 10분 쉼 · 정산만 따름 · ①(정산 밖)은 간격만")
    import settlement_dl_accounts as ACCTS
    import settlement_dl_core as CORE
    import settlement_dl_session as SESS
    from coupang_analytics import settlement_retry as TR
    clk = Clock(T0 + 1000)
    path = tmp / "p3" / "login_pace.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"last_submit": T0 + 1000 - 200}), encoding="utf-8")   # 200초 전 마지막 제출
    old = LP.use(pacer(path, clk))
    saved = (PL._login_with_candidates, CORE.LOG, CORE.TRIES, ACCTS.name_of, CORE.log)
    lines, waits = [], []

    def blocked(*_a, **_k):
        raise PS.LoginBlocked()

    def submit_probe(b, a, pws, log, **_k):     # 실제 제출 직전 훅만 부름(대기 기록)
        waits.append(PL.login_pacer.before_submit(log))
        return True
    try:
        CORE.LOG = SimpleNamespace(record=lambda *a, **k: None)
        CORE.TRIES, ACCTS.name_of, CORE.log = None, (lambda a: a.account_id), lines.append
        PL._login_with_candidates = blocked
        try:
            SESS._login(FakeB(clk), Account("s1", "대표", "정산A"), ["p"], True)
            raise AssertionError("SessionSkip 안 남")
        except CORE.SessionSkip as exc:
            assert exc.kind == TR.BLOCK, exc.kind
        assert state(path)["rest_until"] == T0 + 1000 + config.LOGIN_SETTLE_REST_SEC == T0 + 1600
        assert any("[로그인 쉼] 정산 로그인 차단 → 10분 쉼(끝 10:26:40)" in x for x in lines), lines
        ok("정산 로그인 차단(LoginBlocked) = 기존대로 SessionSkip(차단) + 쉼 끝 = 지금 + 600초 기록 · 로그 '10분 쉼(끝 …)'")
        # ① = 정산 범위 밖 → 쉼 무시, 간격만(마지막 제출 200초 전 → 대기 0)
        assert LP.before_submit(lambda m: None) == 0 and clk.slept == [], clk.slept
        ok("①·아침 보충(정산 밖) = 쉼 무시 · 공용 간격만(200초 지났으니 바로)")
        # 정산 다음 계정 = 쉼 끝까지 기다림(①이 방금 제출했으니 쉼 끝 뒤 간격은 이미 지남)
        PL._login_with_candidates = submit_probe
        SESS._login(FakeB(clk), Account("s2", "대표", "정산B"), ["p"], True)
        assert waits == [600.0] and clk.slept == [600.0] and clk.t == T0 + 1600, (waits, clk.slept)
        assert any("[로그인 쉼] 정산 로그인 차단 쉼 중 — 쉼 끝(10:26:40)까지 600초 대기" in x for x in lines), lines
        assert any("[로그인 쉼] 쉼 끝 — 로그인 계속" in x for x in lines), lines
        ok("정산 다음 제출 = 쉼 끝(600초)까지 기다린 뒤 · 로그 '쉼 중 … 대기'·'쉼 끝'")
        # 정산 _login 의 '로그인 미완료 + 차단 화면(akamai)' 도 차단(RL.BLOCK·TR.BLOCK) → 쉼
        PL._login_with_candidates = lambda *a, **k: False
        try:
            SESS._login(FakeB(clk, code="akamai"), Account("s3", "대표", "정산C"), ["p"], True)
        except CORE.SessionSkip as exc:
            assert exc.kind == TR.BLOCK
        assert state(path)["rest_until"] == clk.t + 600
        ok("정산 로그인 미완료 + 차단 화면(akamai/blocked) 도 쉼 기록")
    finally:
        PL._login_with_candidates, CORE.LOG, CORE.TRIES, ACCTS.name_of, CORE.log = saved
        LP.use(old)


def p4_until(tmp: Path):
    print("[P4] 회차 끝(until) 전에 차례가 안 오면 기다리지 않음 → 정산 순회 '멈춤 시각' 중단")
    import settlement_dl_accounts as ACCTS
    import settlement_dl_core as CORE
    import settlement_dl_rounds as ROUND
    import settlement_dl_session as SESS
    from coupang_analytics import settlement_runlog as RLG
    clk = Clock(T0)
    path = tmp / "p4" / "login_pace.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"last_submit": T0 - 10, "rest_until": T0 + 300}), encoding="utf-8")
    p = pacer(path, clk)
    until = datetime.fromtimestamp(T0 + 100)
    try:
        p.before_submit(lambda m: None, rest=True, until=until)
        raise AssertionError("PaceStop 안 남(쉼)")
    except LP.PaceStop as exc:
        assert "멈춤 시각" in str(exc), exc
    assert clk.slept == [] and state(path)["last_submit"] == T0 - 10
    ok("정산 쉼 끝(5분 뒤)이 회차 끝(100초 뒤) 뒤 = 기다리지 않음 · 차례 예약 안 함")
    path.write_text(json.dumps({"last_submit": T0 - 10}), encoding="utf-8")
    try:
        p.before_submit(lambda m: None, rest=True, until=datetime.fromtimestamp(T0 + 30))
        raise AssertionError("PaceStop 안 남(간격)")
    except LP.PaceStop:
        pass
    assert clk.slept == [] and state(path)["last_submit"] == T0 - 10
    assert p.before_submit(lambda m: None, rest=True, until=datetime.fromtimestamp(T0 + 100)) == 50
    ok("간격 차례(50초 뒤)가 회차 끝(30초 뒤) 뒤 = 안 기다림 · 회차 끝 전이면 기다림(50초)")
    # 정산 계정 순회 — session 이 PaceStop → '중단(멈춤 시각)' 기록, 남은 계정 안 감, 반환 0
    visits = []

    from contextlib import contextmanager

    @contextmanager
    def fake_session(a, hidden, until=None):
        visits.append(a)
        raise LP.PaceStop("[로그인 쉼] 정산 쉼 끝(10:05:00)이 멈춤 시각(10:01:40) 뒤 — 기다리지 않음")
        yield None

    saved = (SESS.session, ACCTS.name_of, CORE.TRIES, CORE.LOG, CORE.JOBS)
    with tempfile.TemporaryDirectory() as t:
        try:
            SESS.session, ACCTS.name_of, CORE.TRIES = fake_session, (lambda a: a), None
            CORE.LOG, CORE.JOBS = RLG.RunLog(t, echo=lambda m: None), Path(t) / "_요청기록.json"
            rc = ROUND._run_accounts(["a1", "a2"], lambda *a: None, SimpleNamespace(until="", until_at=None,
                                                                              hidden=True, command="run"))
            rows = [(r["계정"], r["단계"], r["결과"], r["사유"]) for r in CORE.LOG.rows]
        finally:
            SESS.session, ACCTS.name_of, CORE.TRIES, CORE.LOG, CORE.JOBS = saved
    assert rc == 0 and visits == ["a1"], (rc, visits)
    assert any(r[0] == "(전체)" and r[1] == "중단" and r[2] == RLG.WAIT and "남은 계정은 다음 실행에서 이어감" in r[3]
               for r in rows), rows
    ok("정산 순회 = PaceStop 에서 '(전체) 중단 · 남은 계정은 다음 실행' 기록 · 다음 계정 안 감 · 반환 0(연속 실패로 안 셈)")


def p5_file_error(tmp: Path):
    print("[P5] 상태 파일 못 읽음/못 씀 = ⚠ 로그 + 이 프로세스 안에서만 간격·쉼")
    clk = Clock()
    bad = tmp / "p5" / "login_pace.json"
    bad.mkdir(parents=True)                    # 파일 자리에 폴더 = 읽기·쓰기 실패
    p = pacer(bad, clk)
    lines = []
    assert p.before_submit(lines.append) == 0
    assert any("[로그인 간격] ⚠ PC 공용 기록" in x and "이 프로세스 안에서만" in x for x in lines), lines
    assert p.before_submit(lambda m: None) == GAP, clk.slept
    ok("폴더 자리(쓰기 실패) = ⚠ 로그 · 둘째 제출은 이 프로세스 기록으로 60초 기다림")
    lines.clear()
    p.start_rest(lines.append)
    assert any("⚠" in x for x in lines) and any("10분 쉼" in x for x in lines), lines
    w = p.before_submit(lambda m: None, rest=True)
    assert w == 600, w
    ok("쉼 기록 실패 = ⚠ 로그 · 이 프로세스 안 쉼(600초)은 지킴")
    broken = tmp / "p5b" / "login_pace.json"
    broken.parent.mkdir(parents=True)
    broken.write_text("{깨짐", encoding="utf-8")
    lines.clear()
    assert pacer(broken, Clock()).before_submit(lines.append) == 0
    assert any("⚠" in x and "JSONDecodeError" in x for x in lines), lines
    ok("깨진 JSON = ⚠ 로그(조용히 넘기지 않음)")


def p6_pipeline_no_own_sleep(tmp: Path):
    print("[P6] ① 로그인 패스 자체 sleep 없음(공용 대기와 두 번 기다리지 않음)")
    import time
    from coupang_analytics import pipeline as P
    slept: list = []
    saved = (P._login_and_discover, time.sleep)
    calls = []

    def fake_login(a, *_a, **_k):
        calls.append(a.account_id)
        raise PS.LoginBlocked()
    try:
        P._login_and_discover = fake_login
        time.sleep = slept.append
        ctx = P._RunCtx(wb=None, out=tmp, partial=tmp / "x", date_from="2026-12-13", date_to="2026-12-13",
                        date_label=None, started_at="", done=set(), carry=False, col_label="12.13", total=2,
                        ai_key=None, log=lambda m: None, coupang_checks={})
        P._collect_with_login(ctx, [(1, Account("a1", "대표", "가")), (2, Account("a2", "대표", "나"))], None)
    finally:
        P._login_and_discover, time.sleep = saved
    assert calls == ["a1", "a2"] and slept == [], (calls, slept)
    ok("① 로그인 필요 2계정(차단돼도 전 계정 시도 D-029) · 패스 자체 sleep 0(간격 = 제출 직전 공용 대기)")


def p7_transfer_rest(tmp: Path):
    print("[P7] 셀독전환자 로그인 차단 → 정산 쉼 기록 · 다음 셀독전환자 제출은 쉼 끝까지(소유자 12-14 18:35)")
    from coupang_analytics import transfer_login as TL
    clk = Clock(T0 + 1000)
    path = tmp / "p7" / "login_pace.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"last_submit": T0 + 1000 - 200}), encoding="utf-8")
    old = LP.use(pacer(path, clk))
    saved = PL._login_with_candidates
    lines, waits = [], []

    def blocked(*_a, **_k):
        raise PS.LoginBlocked()

    def submit_probe(b, a, pws, log, **_k):
        waits.append(PL.login_pacer.before_submit(log))
        return True
    try:
        PL._login_with_candidates = blocked
        status, _why = TL._judge(FakeB(clk), Account("t1", "대표", "전환A"), ["p"], True, lines.append)
        assert status == TL.BLOCK and state(path)["rest_until"] == T0 + 1600, (status, state(path))
        ok("셀독전환자 LoginBlocked = 결과 '차단' 그대로 + 쉼 끝 = 지금 + 600초 기록")
        PL._login_with_candidates = submit_probe
        TL._judge(FakeB(clk, auth=True), Account("t2", "대표", "전환B"), ["p"], True, lines.append)
        assert waits == [600.0] and clk.t == T0 + 1600, (waits, clk.t)
        ok("셀독전환자 다음 제출 = 쉼 끝(600초)까지 기다림")
        PL._login_with_candidates = lambda *a, **k: False
        TL._judge(FakeB(clk, code="akamai"), Account("t3", "대표", "전환C"), ["p"], True, lines.append)
        assert state(path)["rest_until"] == clk.t + 600
        ok("셀독전환자 로그인 미완료 + 차단 화면(akamai) 도 쉼 기록")
    finally:
        PL._login_with_candidates = saved
        LP.use(old)


def main() -> int:
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        config.SESSION_STATE_DB = str(tmp / "session_state.db")     # 관측 DB = 임시(운용 data 미접촉)
        LT.DEFAULT_DIR = str(tmp / "login_today")                   # 그날 로그인 기록 = 임시
        LT._key = lambda: b"pacer-test-key"                          # 실 credstore(DPAPI) 미접촉
        config.LOGIN_PACE_MIN_SEC, config.LOGIN_PACE_MAX_SEC = 45, 120
        LP.use(LP.Pacer(tmp / "default" / "login_pace.json", sleep=lambda s: None))   # 실 LOCALAPPDATA 미접촉
        p1_two_processes(tmp)
        p2_submit_only(tmp)
        p3_settle_rest(tmp)
        p4_until(tmp)
        p5_file_error(tmp)
        p6_pipeline_no_own_sleep(tmp)
        p7_transfer_rest(tmp)
    print("OK — PC 공용 로그인 간격·정산 차단 뒤 10분 쉼(D-465)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
