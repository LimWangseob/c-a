"""샵마인 비번 동기화 검증 — test_run_start_hook_each_run ~ test_d460_hold_after_two_days (8개).

verify_shopmine_sync_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_shopmine_sync_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_shopmine_sync_common import (  # noqa: E402
    FakeClient, HEADER, LEDGER_ROWS, ROOT, SECRET, SHOPMINE, SM_VALUES, ok)

import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from coupang_analytics import login_today as LT  # noqa: E402
from coupang_analytics import settlement_accounts as SA  # noqa: E402
from coupang_analytics import shopmine_sync as sm  # noqa: E402
from coupang_analytics.credstore import CredStore  # noqa: E402


def test_run_start_hook_each_run():
    # D-455 ①② 첫 동기화 날부터 대장 반영 · 실행 시작마다 1번(하루 1회 게이트 없음) ③ 못 함 = ❌ 문구 반환(예외로 안 멈춤)
    with tempfile.TemporaryDirectory() as d:
        store, logs, fetched = CredStore(Path(d) / "c.json"), [], []
        for _ in range(2):                                                   # 자격 없음 = 실행마다 ❌(조용한 날 없음)
            assert sm.run_start_hook("URL", "Sheet1", LEDGER_ROWS, store=store, log=logs.append) == sm.NOCRED_MSG
        assert logs == [sm.NOCRED_MSG, sm.NOCRED_MSG], logs
        sm.store_login(sm.make_login("co1", "u1", SECRET), store)

        def fetch(s_, log):
            fetched.append(1)
            return dict(SHOPMINE)
        sync = dict(fetch=fetch, out_dir=str(Path(d) / "rep"), refused=lambda a, p: False, proven=lambda a, p: False)
        cl1, got = FakeClient(), []
        msg = sm.run_start_hook("URL", "Sheet1", LEDGER_ROWS, store=store, log=logs.append, client=cl1,
                                now=datetime(2026, 12, 7, 0, 10), on_applied=got.append, **sync)
        assert msg == "" and len(cl1.writes) == 4 and cl1.backups == [] and len(got) == 1, \
            ("첫 동기화 날 = 바로 대장 반영(백업 탭 없음 D-463 · 리포트만 아님)", msg, cl1.writes)
        assert store.get_password("shopA") == "newA", "되쓰기 · credstore 도 갱신"
        assert any("실행 시작마다 1번" in m for m in logs) and not any("리포트만" in m for m in logs), logs
        assert list((Path(d) / "rep").glob("대조_*.csv")), "대조 리포트 생성"
        cl2 = FakeClient()                                                   # 같은 날 다음 실행 = 다시 1번
        assert sm.run_start_hook("URL", "Sheet1", LEDGER_ROWS, store=store, log=logs.append, client=cl2,
                                 now=datetime(2026, 12, 7, 18, 0), **sync) == ""
        assert len(fetched) == 2 and len(cl2.writes) == 4, ("같은 날이어도 실행 시작마다 1번", fetched, cl2.writes)

        def boom(exc):
            def f(s_, log):
                raise exc
            return f
        cases = ((sm.ShopmineError("샵마인 서버 전부 실패 — 마지막 오류 x"), "서버 전부 실패"),
                 (sm.ShopmineLoginRejected("거부"), sm.REJECTED_MSG), (RuntimeError("뜻밖"), "RuntimeError: 뜻밖"))
        for exc, want in cases:                                              # 못 함 = ❌ 문구(실행은 안 멈춤)
            cl = FakeClient()
            msg = sm.run_start_hook("URL", "Sheet1", LEDGER_ROWS, store=store, log=logs.append, client=cl,
                                    **dict(sync, fetch=boom(exc)))
            assert "❌" in msg and want in msg and logs[-1] == msg and cl.writes == [], (exc, msg)
        msg = sm.run_start_hook("URL", "Sheet1", [["계정아이디", "상품명"], ["shopA", "p"]], store=store,
                                log=logs.append, client=FakeClient(), **sync)
        assert "❌" in msg and "비밀번호 열" in msg, msg
        assert not any(v in m for m in logs for v in SM_VALUES + [SECRET]), "로그에 값 없음"
    assert sm.REPORT_DIR == "output/샵마인동기화"
    ok("실행 시작 훅 — 자격 없음 매 실행 ❌ · 첫날부터 반영(백업 탭 없음) · 같은 날도 실행마다 1번 · "
       "서버 실패·거부·예외·비번 열 없음 = ❌ 문구(멈추지 않음) · 값 미노출")


def test_run_summary_counts_shopmine_error():
    # D-455 ③ 앱: 대장 읽을 때 난 샵마인 ❌ = 이 실행 [실행 결과 종합] 오류 집계(판정 = 확인 필요 · 수집은 계속)
    from coupang_analytics import run_result as RR
    for prep, judge, nerr in (([sm.NOCRED_MSG], "일부 실패 --> 확인 필요", 1), ([], "정상 완료", 0)):
        lines: list = []
        RR.PREP_ERRORS[:] = prep
        try:
            with RR.RunSummary(lines.append, ["acc1"], should_stop=lambda: False, rank={}) as log:
                log("① 판매수집 진행")
        finally:
            RR.PREP_ERRORS.clear()
        assert f"판정: {judge}" in lines and lines[-1].startswith(f"==> {judge}") and f"오류 {nerr} ·" in lines[-1], lines
        assert (sm.NOCRED_MSG in "\n".join(lines)) == bool(prep), lines
    ok("실행 결과 종합 — 샵마인 ❌ = '준비' 오류 1건·판정 확인 필요 · 동기화 됨 = 정상 완료")


def test_settlement_cycle_once():
    # D-455 ② 정산 회차 시작 = 비밀번호 저장·원장 반영 전에 1번 · 바뀐 대장 값을 넘김 · 회차 안 2번 안 돎 · 못 함 = 회차 종합 오류
    import inspect
    import os
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_dl_accounts as ACCTS
    import settlement_dl_core as CORE
    import settlement_dl_watch as WATCH
    from coupang_analytics import settlement_runlog as RL
    pre = inspect.getsource(ACCTS._ledger_presync)
    assert pre.index("_shopmine_sync(store, input_url, ledger)") < pre.index("_save_ledger_passwords(") \
        < pre.index("RG.run_sync("), "샵마인 → 대장 비밀번호 저장 → 원장 반영 순서"
    assert "CYCLE.rows += _shopmine_rows()" in inspect.getsource(WATCH._cycle_close)
    from coupang_analytics import appconfig
    real = (sm.fetch_shopmine_passwords, sm._gsheet_client, CORE.log, appconfig.get)
    calls, logs, cl, old_cwd = [], [], FakeClient(), os.getcwd()
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)                                                          # 리포트 = 임시 폴더 output/(운용 폴더 미접촉)
        store = CredStore(Path(d) / "c.json")
        sm.store_login(sm.make_login("co1", "u1", SECRET), store)
        ledger = ("Sheet1", [list(r) for r in LEDGER_ROWS], [[False] * 5 for _ in LEDGER_ROWS])
        try:
            sm.fetch_shopmine_passwords = lambda s_, log: (calls.append(1), dict(SHOPMINE))[1]
            sm._gsheet_client = lambda url, s_: cl
            appconfig.get = lambda k, d="": ""                               # 원장 링크 없음(이 PC 설정 미접촉 · 원장 단계 = 별도 시험)
            CORE.log = logs.append
            ACCTS.SHOPMINE_RESULT.clear()
            out = ACCTS._shopmine_sync(store, "URL", ledger)
            assert out[0] == "Sheet1" and out[2] is ledger[2] and [r[3] for r in out[1][1:3]] == ["newA", "newA"], out[1]
            assert len(cl.writes) == 4 and ACCTS.SHOPMINE_RESULT == [""] and ACCTS._shopmine_rows() == []
            assert ACCTS._shopmine_sync(store, "URL", ledger) is ledger and len(calls) == 1, "회차 안 2번 안 돎"
            ACCTS.SHOPMINE_RESULT.clear()                                       # 새 회차 · 서버 실패
            sm.fetch_shopmine_passwords = lambda s_, log: (_ for _ in ()).throw(sm.ShopmineError("서버 전부 실패"))
            assert ACCTS._shopmine_sync(store, "URL", ledger) is ledger, "못 해도 정산은 그 대장으로 계속"
            rows = ACCTS._shopmine_rows()
            assert len(rows) == 1 and rows[0]["결과"] == RL.FAIL and rows[0]["계정"] == "샵마인", rows
            assert RL.verdict(rows) == "일부 실패 --> 확인 필요", "회차 종합 = 오류 집계(연속 실패 중단 아님)"
            assert any("❌" in m and "서버 전부 실패" in m for m in logs), logs
        finally:
            sm.fetch_shopmine_passwords, sm._gsheet_client, CORE.log, appconfig.get = real
            ACCTS.SHOPMINE_RESULT.clear()
            os.chdir(old_cwd)
        assert not any(v in str(m) for m in logs for v in SM_VALUES + [SECRET]), "로그에 값 없음"
    ok("정산 회차 — 비밀번호 저장·원장 반영 전 1번 · 바뀐 대장 값 넘김 · 회차 안 1번 · 못 함 = ❌·회차 종합 오류(정산 계속)")


def test_settings_tab_ui():
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    sys.path.insert(0, str(ROOT / "ui"))
    from PySide6 import QtCore, QtWidgets
    import shopmine_login_qt as UI
    _qa = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    seen = {}

    def fill():
        dlg = next(w for w in QtWidgets.QApplication.topLevelWidgets()
                   if isinstance(w, QtWidgets.QDialog) and w.isVisible())
        company, user, pw = dlg.fields
        seen["echo"] = pw.echoMode()
        company.setText(" co1 ")
        user.setText("u1")
        pw.setText(SECRET)
        dlg.accept()
    QtCore.QTimer.singleShot(0, fill)
    assert UI.ask_login(None) == ("co1", "u1", SECRET)
    assert seen["echo"] == QtWidgets.QLineEdit.Password, "비밀번호 칸 = 화면에 안 보임"
    with tempfile.TemporaryDirectory() as d:
        store = CredStore(Path(d) / "c.json")
        assert UI.saved_label(store) == UI.LBL_NONE
        logs, lbl = [], QtWidgets.QLabel()
        fake = type("F", (UI.ShopmineLoginMixin,), {})()
        fake.creds_store, fake.log, fake.shopmine_lbl = store, logs.append, lbl
        fake.run_bg = lambda task, on_done=None, **k: on_done(task())
        real_ask, real_chk = UI.ask_login, sm.check_login
        try:
            UI.ask_login = lambda parent: ("co1", "u1", SECRET)
            sm.check_login = lambda s_, log: (True, "연결됨 — 샵마인 계정 59건(비밀번호 값은 안 보임)")
            fake.load_shopmine_login()
        finally:
            UI.ask_login, sm.check_login = real_ask, real_chk
        assert sm.load_login(store) == sm.make_login("co1", "u1", SECRET), "입력 즉시 DPAPI 저장(make_login)"
        assert SECRET not in (Path(d) / "c.json").read_text(encoding="utf-8"), "디스크 평문 없음"
        assert "59건" in lbl.text() and SECRET not in lbl.text(), lbl.text()
        assert not any(SECRET in m for m in logs), logs
        fake._show_saved_shopmine()
        assert lbl.text() == UI.LBL_SAVED
        sm.mark_rejected(store)
        assert UI.saved_label(store) == UI.LBL_REJECTED
    src = (ROOT / "ui" / "app_qt.py").read_text(encoding="utf-8")
    ui = {n: (ROOT / "ui" / n).read_text(encoding="utf-8") for n in ("settings_tab_qt.py", "app_config_qt.py", "input_load_qt.py")}
    assert '("샵마인 로그인 입력", self.load_shopmine_login, self.shopmine_lbl)' in ui["settings_tab_qt.py"], "설정 탭 '파일 · API 키' 줄"
    assert "ShopmineLoginMixin, QtWidgets.QMainWindow" in src and "self._show_saved_shopmine()" in ui["input_load_qt.py"]
    export = ui["app_config_qt.py"].split("_EXPORT_CREDS = (", 1)[1].split("\n", 1)[0]
    assert "shopmine" not in export.lower(), "샵마인 자격은 배포 설정 내보내기(평문)에 안 담음"
    ok("설정 탭 — '샵마인 로그인 입력' 줄 · 비번 칸 가림 · 입력 즉시 DPAPI · 연결 확인 라벨 · 저장/거부 표시 · 배포 내보내기 제외")


# ── D-456 관리대장에 없는 정산 계정 = 원장(셀독원장·정산전용계정 시트) 비밀번호 칸 ─────────────────────────────
REG_SECRETS = ["liveOK", "stopNEW", "stale_old", "setNEW", "s_old", "e_old", "rNEW", "r_old", "pOK", "pOLD", "g1",
               "stop_old", "led_new", "led_old"]
REG_SHOPMINE = {
    "liveA": "liveOK",     # 관리대장 계정 — 같음(원장 단계 대상 아님)
    "stopA": "stopNEW",    # 셀독원장 관리중단(대장에 없음) 2줄 · 원장 stop_old · 이 PC 후보 stale_old → 원장갱신
    "settle1": "setNEW",   # 정산전용계정 s_old → 원장갱신
    "emptyX": "",          # 정산전용계정 e_old · 샵마인 빈 값 → 안 덮음
    "refused1": "rNEW",    # 정산전용계정 r_old · 샵마인 값 = 24시간 안 쿠팡 거부값 → 안 덮음
    "proven1": "pOLD",     # 정산전용계정 pOK = 지난 로그인 성공값 · 샵마인은 다른 값 → 안 덮음
    "ghost": "g1",         # 원장 어디에도 없음 → '샵마인에만' 그대로(줄 추가 없음)
}
REG_LEDGER_ROWS = [HEADER, ["김", "L사", "liveA", "liveOK", "상품1"]]


def _registry_fake():
    """실제 원장 반영(registry_gsheet.run_sync)으로 만든 원장 — stopA = 관리중단(대장에서 빠짐) · 정산전용계정 4줄."""
    sys.path.insert(0, str(ROOT / "tools"))
    import verify_registry_common as VR
    from coupang_analytics import registry_gsheet as RG, registry_settle as RS

    class RegClient(VR.FakeClient):
        def __init__(self):
            super().__init__()
            self.backups = []                    # (원본 탭, 백업 탭, 그 시점까지의 쓰기 수)

        def duplicate_sheet(self, source_title, new_title):
            self.backups.append((source_title, new_title, len(self.writes)))
            self.grids[new_title] = [list(r) for r in self.grids[source_title]]
            return 999

    cl = RegClient()
    live = VR.A("liveA", "김", "L사", "liveOK", products=[VR.P("상품1")])
    stop = VR.A("stopA", "최", "S사", "stop_old", products=[VR.P("상품1"), VR.P("상품2")])
    RG.run_sync(cl, VR.reader([live, stop]), now=VR.day(1), backup_dir=None, lock_path=VR.LOCK)
    RG.run_sync(cl, VR.reader([live]), now=VR.day(2), backup_dir=None, lock_path=VR.LOCK)   # stopA 관리중단
    RS.ensure_sheets(cl)
    cl.write_values(RS.SHEET_SETTLE, [["관리중", "", "", "위탁", "정", aid, aid, pw, ""] for aid, pw in
                                      (("settle1", "s_old"), ("emptyX", "e_old"), ("refused1", "r_old"),
                                       ("proven1", "pOK"))], start="A2", raw=True)
    cl.writes.clear()
    return cl, VR, RG, RS


def _main_pws(cl, aid):
    from coupang_analytics import registry_model as M
    main = cl.grids[M.SHEET_MAIN]
    i, j = main[0].index("계정아이디"), main[0].index("비밀번호")
    return [r[j] for r in main[1:] if r[i] == aid]


def test_registry_settle_accounts():
    # D-456 정산 전용 계정 갱신 · 안전장치 3종(빈 값·성공값·24시간 거부값) · 백업 탭 안 만듦(D-463) · 비번 비노출 · 줄 추가 없음
    import os
    from coupang_analytics import registry_history as RH
    cl, VR, RG, RS = _registry_fake()
    settle_rows = len(cl.grids[RS.SHEET_SETTLE])
    old_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)                                                         # 원장 잠금 = 임시 폴더 output/
        try:
            store, logs = CredStore(Path(d) / "c.json"), []
            store.set_password("stopA", "stale_old")                         # 관리대장에 있던 때의 옛 후보 값1
            store.set_password(SA.alt_key("stopA"), "stale_old")
            kw = dict(store=store, client=FakeClient(), fetch=lambda s_, log: dict(REG_SHOPMINE), log=logs.append,
                      now=datetime(2026, 12, 9, 0, 10), out_dir=str(Path(d) / "rep"), registry_url="REG",
                      registry_client=cl, refused=lambda a, p: (a, p) == ("refused1", "rNEW"),
                      proven=lambda a, p: (a, p) == ("proven1", "pOK"))
            dry = sm.run_daily_sync("URL", "Sheet1", REG_LEDGER_ROWS, apply=False, **kw)   # 미리보기 = 안 씀
            assert cl.writes == [] and cl.backups == [] and store.get_password("stopA") == "stale_old", cl.writes
            assert dry["reg_updated"] == 2 and dry["reg_cells"] == 0, dry
            out = sm.run_daily_sync("URL", "Sheet1", REG_LEDGER_ROWS, **kw)
        finally:
            os.chdir(old_cwd)
        st = dict(row.split(",")[:2] for row in Path(out["report"]).read_text(encoding="utf-8-sig").splitlines()[1:])
        assert st == {"liveA": sm.ST_MATCH, "stopA": sm.ST_REG_DIFF, "settle1": sm.ST_REG_DIFF,
                      "emptyX": sm.ST_SM_EMPTY, "refused1": sm.ST_REG_REFUSED, "proven1": sm.ST_REG_PROVEN,
                      "ghost": sm.ST_SM_ONLY}, st
        assert out["reg_updated"] == 2 and out["reg_cells"] == 3 and out["updated"] == 0, out
        # D-463: 원장에도 백업 탭(백업_비번동기화_*) 안 만듦 · 로컬 파일 없음
        assert cl.backups == [], cl.backups
        assert sorted(p.name for p in Path(d).rglob("*") if p.is_file() and p.suffix not in (".lock", ".json")
                      and p.parent.name != "rep") == [], "로컬 백업 없음"
        # 셀독원장: 관리중단 계정 모든 줄 = 샵마인 값 · 계정이력 '수정·비밀번호' 1줄 · 무결성 유지
        assert _main_pws(cl, "stopA") == ["stopNEW", "stopNEW"] and _main_pws(cl, "liveA") == ["liveOK"]
        ah = cl.grids["계정이력"]
        top = dict(zip(ah[0], ah[1]))
        assert (top["계정아이디"], top["변동유형"], top["항목"], top["변경값"]) == ("stopA", "수정", "비밀번호", "stopNEW")
        assert "D-456" in top["출처"], top
        RH.check_integrity(RG.load_registry(cl))
        RG.run_sync(cl, VR.reader([VR.A("liveA", "김", "L사", "liveOK", products=[VR.P("상품1")])]),
                    now=datetime(2026, 12, 9, 18, 0), backup_dir=None, lock_path=VR.LOCK)   # 다음 원장 반영 = 그대로
        assert _main_pws(cl, "stopA") == ["stopNEW", "stopNEW"], "원장 반영이 관리중단 계정 값을 되돌리지 않음"
        # 정산전용계정: 갱신 1줄 · 안전장치 3종 = 그대로 · 줄 추가 없음
        rows = {r[6]: r[7] for r in cl.grids[RS.SHEET_SETTLE][1:]}
        assert rows == {"settle1": "setNEW", "emptyX": "e_old", "refused1": "r_old", "proven1": "pOK"}, rows
        assert len(cl.grids[RS.SHEET_SETTLE]) == settle_rows and "ghost" not in rows
        assert all(raw for _, _, raw in cl.writes), "원장 비밀번호 = RAW"
        # 정산 로그인 후보: 옛 값1·값2 없이 샵마인 현재값 하나(D-190 순서 그대로)
        assert store.get_password("stopA") == "stopNEW" and store.get_password(SA.alt_key("stopA")) == ""
        assert store.get_password("settle1") == "setNEW" and not store.get_password("refused1")
        assert SA.login_passwords(SA.SettleAccount("stopA", "S사", "stopNEW"), store)[0] == ["stopNEW"]
        assert any("stopA" in m and "셀독원장 2줄" in m for m in logs), logs
        assert any("refused1" in m and "원장을 덮지 않음" in m for m in logs), logs
        text = Path(out["report"]).read_text(encoding="utf-8-sig") + "\n".join(logs)
        for v in REG_SECRETS:
            assert v not in text, f"리포트·로그에 비번 값 '{v}' 노출"
    ok("D-456 정산 전용 계정 — 셀독원장(관리중단 모든 줄+계정이력·무결성)·정산전용계정 칸 갱신 · 로그인 후보 갱신 · "
       "빈 값·성공값·24시간 거부값 안 덮음 · 백업 탭 안 만듦 · 줄 추가 없음 · 미리보기 안 씀 · 값 미노출")


def test_registry_failure_keeps_ledger():
    # 원장 단계 실패(무결성 어긋남·읽기 오류) = 원장에 안 씀 · 관리대장 반영은 끝남 · 실행 시작 훅 = ❌ 문구(멈추지 않음)
    import os
    cl, _VR, _RG, _RS = _registry_fake()
    del cl.grids["계정이력"][2]                                             # 이력 줄 사라짐(번호 누락) = 무결성 오류
    old_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)
        try:
            store, logs, led = CredStore(Path(d) / "c.json"), [], FakeClient()
            sm.store_login(sm.make_login("co1", "u1", SECRET), store)
            rows = [HEADER, ["김", "L사", "liveA", "led_old", "상품1"]]
            msg = sm.run_start_hook("URL", "Sheet1", rows, store=store, log=logs.append, client=led,
                                    fetch=lambda s_, log: dict(REG_SHOPMINE, liveA="led_new"),
                                    out_dir=str(Path(d) / "rep"), registry_url="REG", registry_client=cl,
                                    refused=lambda a, p: False, proven=lambda a, p: False)
        finally:
            os.chdir(old_cwd)
        assert "❌" in msg and "원장" in msg and "무결성" in msg, msg
        assert len(led.writes) == 1 and led.backups == [], "관리대장 반영은 끝남(백업 탭 없음 D-463)"
        assert cl.writes == [] and cl.backups == [] and not store.get_password("stopA"), "어긋난 원장에 안 씀"
        assert list((Path(d) / "rep").glob("대조_*.csv")), "리포트는 남김"
        assert not any(v in m for m in logs for v in REG_SECRETS + [SECRET, "손수정"]), "로그에 값 없음(무결성 문구 포함)"
    ok("D-456 원장 단계 실패 — 원장 안 씀·관리대장 반영·리포트 유지 · ❌ 문구(실행 계속)")


def test_registry_wiring():
    # 앱 실행·정산 회차 둘 다 같은 함수(run_start_hook)에 원장 링크를 넘김
    import inspect
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_dl_accounts as ACCTS
    assert 'registry_url=appconfig.get("registry/url"' in inspect.getsource(ACCTS._shopmine_sync)
    app = (ROOT / "ui" / "input_load_qt.py").read_text(encoding="utf-8")
    body = app[app.index("def _maybe_shopmine_sync"):app.index("def _maybe_account_suspend")]
    assert "registry_ui.KEY_URL" in body and "registry_url=reg_url" in body, "앱 훅 = 원장 링크 전달"
    ok("D-456 연결 — 앱 대장 읽기·정산 회차 시작 둘 다 원장 링크를 같은 함수에 전달")


def test_d460_hold_after_two_days():
    """D-460 — 같은 값이 서로 다른 2일(24시간 넘게 떨어진 2번) 거부되면 값이 바뀔 때까지 안 넣음 · 다른 값은 바로 · 성공하면 풀림."""
    t0 = datetime(2026, 12, 10, 9, 0, 0)

    def h(n):
        return t0 + timedelta(hours=n)
    LT.record_failure("hd1", LT.PW_WRONG, "bad", now=t0)
    assert LT.refused_today("hd1", "bad", now=h(1)) and not LT.held_value("hd1", "bad"), "1번째 거부 = 24시간만"
    assert not LT.refused_today("hd1", "bad", now=h(25)), "24시간 뒤 = 다시 넣음(D-123 그대로)"
    LT.record_failure("hd1", LT.PW_WRONG, "bad", now=h(25))
    assert LT.held_value("hd1", "bad") and LT.refused_today("hd1", "bad", now=h(200)), "2일째 거부 = 값이 바뀔 때까지 안 넣음"
    assert not LT.refused_today("hd1", "new", now=h(26)), "다른 값 = 바로 넣음"
    assert "hd1" in LT.held_accounts() and "hd1" in LT.held_notice(), "앱 빨간 안내에 계정ID"
    LT.record_failure("hd1", LT.PW_WRONG, "new", now=h(26))
    assert not LT.held_value("hd1", "new") and LT.held_value("hd1", "bad"), "새 값 1번 거부 = 24시간만 · 옛 값 멈춤 유지"
    LT.record_success("hd1", "new2", now=h(30))
    assert not LT.held_accounts().get("hd1") and not LT.refused_today("hd1", "bad", now=h(60)), "로그인 성공 = 이력·멈춤 지움"
    # 같은 24시간 안 2번(두 프로그램이 겹침) = 다른 날 아님 → 멈추지 않음
    LT.record_failure("hd2", LT.PW_WRONG, "bad", now=t0)
    LT.record_failure("hd2", LT.PW_WRONG, "bad", now=h(3))
    assert not LT.held_value("hd2", "bad"), "24시간 안 2번 = 1일로 셈"
    # 배포 전 기록(fp_rej 없음 · fp_at 지난 거부 시각만) → 다음 거부에서 바로 멈춤
    data = LT._load(None)
    data["hd3"] = {"date": "2026-12-14", "reason": LT.PW_WRONG, "fp_at": {LT.fingerprint("hd3", "bad"): t0.isoformat()},
                   "at": t0.isoformat()}
    LT._save(None, data)
    LT.record_failure("hd3", LT.PW_WRONG, "bad", now=h(24))
    assert LT.held_value("hd3", "bad"), "배포 전 거부도 1번째로 셈"
    # 멈춘 뒤 같은 값으로 성공(쿠팡 쪽 일시 거부였음) → 풀림
    LT.record_success("hd3", "bad", now=h(48))
    assert not LT.held_value("hd3", "bad") and not LT.refused_today("hd3", "bad", now=h(49))
    ok("D-460 — 같은 값 2일 거부 = 값이 바뀔 때까지 안 넣음 · 다른 값 바로 · 성공하면 풀림 · 배포 전 거부 셈")
