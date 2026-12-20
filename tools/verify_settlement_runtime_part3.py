"""정산 런타임 검증 — p31_keep_originals ~ p41_ad_reports (11개).

verify_settlement_runtime_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_settlement_runtime_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_runtime_common import AD_SCREEN_QUERY, D, ROOT, expect, ok  # noqa: E402

import sys
import tempfile
from datetime import date
from pathlib import Path


def p31_keep_originals():
    print("[P31] --originals = 받은 쿠팡 원본을 받은 그대로 증빙 폴더에 복사(D-062) · 지정 안 하면 지금 동작 그대로")
    import os
    from types import SimpleNamespace
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_dl_core as CORE
    import settlement_dl_fetch as FETCH
    import settlement_dl_session as SESS
    from coupang_analytics import settlement_jobs as SJ
    from coupang_analytics import settlement_runlog as RLG
    data = b"PK\x03\x04-coupang-original-with-buyer-name"

    def fake_scrub(src, dst, columns=None):
        Path(dst).parent.mkdir(parents=True, exist_ok=True)
        Path(dst).write_bytes(b"PK-scrubbed")
    olds = (FETCH._get_bytes, FETCH.SF.scrub_pii, FETCH.SF.load_settle_file, FETCH.SF.read_sheets, FETCH.SF.assert_no_pii,
            FETCH.SF.rg_cost_totals, CORE.LOG, CORE.ORIGINALS, SESS.api)
    old_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            FETCH._get_bytes = lambda b, url: data
            FETCH.SF.scrub_pii, FETCH.SF.load_settle_file = fake_scrub, lambda p: SimpleNamespace(rows=[], settle_total=0,
                                                                                             warnings=[])
            FETCH.SF.read_sheets, FETCH.SF.assert_no_pii, FETCH.SF.rg_cost_totals = (lambda p: {}), (lambda s: None), \
                (lambda s, d: {})
            CORE.LOG = RLG.RunLog(CORE.BASE, echo=lambda m: None)

            def fetch(report="주문상세"):
                ch = "윙" if report == "주문상세" else "로켓그로스"
                j = SJ.Job("홍길동-가나-acc1", ch, "주정산", report, "2026-01-05", "2026-01-11", "2026-01-30")
                if ch == "로켓그로스":
                    SESS.api = lambda b, who, m, p, body=None: {"url": "u"}
                FETCH._fetch_one(None, j, SimpleNamespace(handle="u"), "홍길동-가나-acc1")
                return j
            CORE.ORIGINALS = None
            j = fetch()
            assert j.status == SJ.ST_DONE and (CORE.FILES / j.file).read_bytes() == b"PK-scrubbed"
            assert not (Path(tmp) / "원본").exists(), "지정 안 한 폴더는 안 만듦"
            from coupang_analytics import settlement_evidence as EV
            ev = EV.account_folder(CORE.BASE / "증빙", "홍길동-가나-acc1") / EV.ORIG / j.file   # D-383 E2: 정기 받기 = 증빙 원본도
            assert ev.read_bytes() == data, "정기 받기 = 그 계정 증빙 원본 폴더에 받은 바이트 그대로(D-383 E2)"
            CORE.ORIGINALS = Path(tmp) / "원본"
            j = fetch()
            assert (CORE.ORIGINALS / j.file).read_bytes() == data, "원본 = 받은 바이트 그대로(구매자명 포함)"
            assert (CORE.FILES / j.file).read_bytes() == b"PK-scrubbed", "집계용 사본은 그대로 구매자명 지운 것"
            assert not (CORE.BASE / "_받는중" / j.file).exists()
            jc = fetch("보관비")
            name = jc.file.split("/", 1)[1]
            assert (CORE.ORIGINALS / name).read_bytes() == data and (CORE.COSTS / name).read_bytes() == data
        finally:
            (FETCH._get_bytes, FETCH.SF.scrub_pii, FETCH.SF.load_settle_file, FETCH.SF.read_sheets, FETCH.SF.assert_no_pii,
             FETCH.SF.rg_cost_totals, CORE.LOG, CORE.ORIGINALS, SESS.api) = olds
            os.chdir(old_cwd)
    ok("윙·판매수수료·비용 리포트 원본 바이트 그대로 복사 · 집계 사본(구매자명 제거)·비용 폴더 불변 · 미지정=폴더 없음")


def p36_same_cycle_done():
    print("[P36] 같은 회차에 이미 '완료'면 ① 단계 기록 시각이 바뀌어도(sales→done) 다시 안 받음 — 실측 10-21 08:00 "
          "옛 예약작업이 35계정 재로그인(D-091) · 옛 예약작업 제거 명령")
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
    assert "Unregister-ScheduledTask" in AP._LEGACY_WATCH_PS and "watch" in AP._LEGACY_WATCH_PS
    logs: list = []
    old_ps = AP._ps
    try:
        AP._ps = lambda script, env: "R\n"
        assert AP.remove_legacy_settlement_task(logs.append) == 1 and "삭제" in logs[-1], logs
        AP._ps = lambda script, env: ""
        assert AP.remove_legacy_settlement_task(logs.append) == 0
        # D-189: 관리자로 만든 작업은 일반 권한으로 못 지움 → 실패 사유를 그대로 남김('권한' 단정 금지) ·
        # 사람이 켠 실행(elevate)만 관리자 확인 창(UAC)으로 지우고 남은 수를 다시 셈 · 무인은 창을 띄우지 않음
        deny = "F:액세스가 거부되었습니다.\n"
        AP._ps = lambda script, env, timeout=30: deny
        logs.clear()
        assert AP.remove_legacy_settlement_task(logs.append) == 0 and "액세스가 거부" in logs[-1] and "관리자" in logs[-1], logs
        calls: list = []

        def fake(outs):
            def _f(script, env, timeout=30):
                calls.append(("RunAs" in script, timeout))
                return outs.pop(0)
            return _f
        AP._ps = fake([deny, "X0\n", "N0\n"])
        logs.clear()
        assert AP.remove_legacy_settlement_task(logs.append, elevate=True) == 1, logs
        assert calls[1][0] and calls[1][1] >= 120 and not calls[2][0], calls    # 둘째 = 관리자 실행(대기 넉넉히) · 셋째 = 남은 수 확인
        assert any("UAC" in m for m in logs) and "1개 삭제" in logs[-1], logs
        AP._ps = fake([deny, "C:작업을 취소했습니다.\n", "N1\n"])
        logs.clear()
        assert AP.remove_legacy_settlement_task(logs.append, elevate=True) == 0 and "1개 남음" in logs[-1] \
            and "취소" in logs[-1], logs
        app_src = (Path(__file__).resolve().parent.parent / "ui" / "app_qt.py").read_text(encoding="utf-8")
        assert "remove_legacy_settlement_task(pre_logs.append, elevate=True)" in app_src, "사람이 켠 실행에서 제거 안 함"
    finally:
        AP._ps = old_ps

    def run(now, marker_at, done_key):
        clock = {"now": now}
        passes: list = []
        stage = Path("output") / "쿠팡데이타분석_실행단계.json"
        stage.write_text(_json.dumps({"date": f"{marker_at:%Y-%m-%d}", "stage": "done", "at": marker_at.isoformat()}),
                         encoding="utf-8")
        W.write_done(ROUND.DONE_FILE, done_key, "done", "다 받음")

        class FakeDT(RealDT):
            @classmethod
            def now(cls, tz=None):
                return clock["now"]

        def fake_sleep(sec):
            clock["now"] += timedelta(seconds=max(sec, 1))
        olds = (CORE.datetime, SESS.time.sleep, ROUND._one_pass, ROUND._pending_jobs, ROUND._retry_count, CORE.LOG)
        args = SimpleNamespace(parent=0, ledger_synced=True, until="", until_at=None, hidden=False, since="")   # 대장 반영(D-366 ②) = P69
        try:
            CORE.datetime, SESS.time.sleep = FakeDT, fake_sleep
            ROUND._one_pass = lambda a: (passes.append(clock["now"]), (False, 0))[1]
            ROUND._pending_jobs, ROUND._retry_count = (lambda: 0), (lambda: 0)
            CORE.LOG = RLG.RunLog(CORE.BASE, now=clock["now"], echo=lambda m: None)
            CORE.LOG.heartbeat = lambda st, msg: None
            WATCH.cmd_watch(args)
        finally:
            CORE.datetime, SESS.time.sleep, ROUND._one_pass, ROUND._pending_jobs, ROUND._retry_count, CORE.LOG = olds
            stage.unlink(missing_ok=True)
        return passes

    old_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            (Path(tmp) / "output").mkdir()
            # 실측(10-21 · 18:00 회차 때): ① 완료 기준 '완료' → ③ 끝에 단계 기록이 done 으로 바뀜 → 옛 예약작업이 다시 띄움.
            # 00:10 회차(D-372)로 옮김: 03:00 ① 완료 '완료' → 10:29 ③ 끝(done) → 14:00 다시 떠도 같은 회차 = 안 받음
            assert run(D(2026, 10, 21, 14, 0, 2), D(2026, 10, 21, 10, 29), "2026-10-21T03:00:17") == [], \
                "같은 회차 '완료'인데 단계 기록 시각이 바뀌었다고 다시 받음"
            # 지난 회차의 '완료'는 이번 회차를 막지 않음(다음 날 00:10 이후 ① 완료 → 받음)
            assert run(D(2026, 10, 22, 4, 0), D(2026, 10, 22, 3, 50), "2026-10-21T03:00:17"), "새 회차인데 안 받음"
        finally:
            os.chdir(old_cwd)
    ok("같은 회차 완료 = 단계 기록 시각과 무관하게 종료 · 새 회차는 받음 · 옛 예약작업 제거")


def p35_amounts_from():
    print("[P35] 지급 내역 = 2025-11 부터 기록(2026 첫 30% 줄의 70% 몫·2025 보류 대조) · 받을 파일 계획은 시작일부터만")
    from datetime import date
    from types import SimpleNamespace
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_dl_core as CORE
    import settlement_dl_fetch as FETCH
    import settlement_dl_session as SESS
    seen, saved = [], []
    olds = (SESS.goto, SESS.api, FETCH._save_amounts, FETCH._read_forecast, CORE.LOG, SESS.time.sleep, CORE.CHANNELS, FETCH._SOURCES)

    def body(ws, we):
        return {"fromDate": ws.isoformat()}

    def parse(resp, name):
        return [SimpleNamespace(settle_date=date.fromisoformat(resp["w"][:8] + "20"), reports=())]

    def api(b, name, m, path, bd):
        seen.append(bd["fromDate"])
        return {"w": bd["fromDate"]}
    try:
        SESS.goto, FETCH._read_forecast, SESS.time.sleep = (lambda *a: None), (lambda *a: None), (lambda s: None)
        CORE.LOG, CORE.CHANNELS = SimpleNamespace(record=lambda *a, **k: None), ()
        FETCH._SOURCES = (("윙", "url", "path", body, parse),)
        FETCH._save_amounts = lambda name, ch, resp: saved.append(resp["w"])
        SESS.api = api
        evs = FETCH.read_events(None, "A", date(2026, 1, 1), date(2026, 2, 28), amounts_from=CORE.AMOUNTS_FROM)
        plain = FETCH.read_events(None, "A", date(2026, 1, 1), date(2026, 2, 28))
    finally:
        (SESS.goto, SESS.api, FETCH._save_amounts, FETCH._read_forecast, CORE.LOG, SESS.time.sleep, CORE.CHANNELS, FETCH._SOURCES) = olds
    assert CORE.AMOUNTS_FROM == date(2025, 11, 1)
    assert saved[:4] == ["2025-11-01", "2025-12-01", "2026-01-01", "2026-02-01"], saved      # 2025-11·12 지급 내역 기록
    assert [str(e.settle_date) for e in evs] == ["2026-01-20", "2026-02-20"], evs              # 계획엔 시작일부터만
    assert [str(e.settle_date) for e in plain] == ["2026-01-20", "2026-02-20"] and saved[4:] == ["2026-01-01", "2026-02-01"]
    ok("지급 내역 2025-11 부터 기록·받을 파일 계획(정산 일정)은 시작일부터만 — 2025 일정이 '요청예정'으로 남지 않음·인자 없으면 그대로")


def p34_forecast_accuracy():
    print("[P34] 정산 예정 기록(D-078) — 오늘 뒤 줄은 예정 기록에만·같은 날 다시 보면 마지막 값·정산일 지나면 실제와 칸별 대조")
    from datetime import date
    from coupang_analytics import settlement_forecast as FC
    from coupang_analytics import settlement_stats as ST
    rows = [{"정산일": "2026-10-15", "기간 시작": "2026-09-07", "기간 끝": "2026-09-13", "지급비율": 70, "최종지급액": 75036},
            {"정산일": "2026-10-22", "기간 시작": "2026-09-14", "기간 끝": "2026-09-20", "지급비율": 70, "최종지급액": 1000,
             "totalPayableAmount": 5000, "totalAdSalesDeductionAmount": 4000}]
    past, fut = FC.split_future(rows, date(2026, 10, 16))
    assert [r["정산일"] for r in past] == ["2026-10-15"] and [r["정산일"] for r in fut] == ["2026-10-22"]
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "예정.jsonl"
        # 시계가 같은 값을 돌려줘도(Windows 시계 정밀도 — 10-21 게이트 간헐 실패 실측) 묶음 번호는 계속 커져야 함
        real_ns, FC.time.time_ns = FC.time.time_ns, (lambda: 1_792_590_650_777_422_500)
        try:
            FC.record(f, "A", "로켓그로스", fut, date(2026, 10, 16))
            FC.record(f, "A", "로켓그로스", [{**fut[0], "최종지급액": 1200}], date(2026, 10, 16))   # 같은 날 다시 → 마지막
            FC.record(f, "A", "로켓그로스", [{**fut[0], "최종지급액": 1300}], date(2026, 10, 20))
        finally:
            FC.time.time_ns = real_ns
        fc = FC.load(f)
        assert sorted((r["수집일"], r["최종지급액"]) for r in fc) == [("2026-10-16", 1200), ("2026-10-20", 1300)], fc
        assert FC.accuracy(fc, [], date(2026, 10, 21)) == []                                    # 정산일 전 = 비교 안 함
        actual = [{"계정": "A", "채널": "로켓그로스", **fut[0], "지급비율": 70.0, "최종지급액": 1300}]
        acc = FC.accuracy(fc, actual, date(2026, 10, 22))
        assert [(r["수집일"], r["미리 본 일수"], r["판정"]) for r in acc] == [("2026-10-16", 6, "다름"), ("2026-10-20", 2, "일치")], acc
        assert "최종지급액 +100" in acc[0]["차이(실제−예정)"] and acc[0]["예정 광고비(RG)"] == 4000
        assert FC.accuracy(fc, [], date(2026, 10, 22))[0]["판정"] == "실제 없음"
        summ = FC.summary(acc)
        assert [(s["미리 본 일수"], s["비교 줄"], s["최종지급액 일치"]) for s in summ] == [("0~3일", 1, 1), ("4~7일", 1, 0)], summ
        import openpyxl
        out = ST.write_stats(Path(tmp) / "s.xlsx", ST.aggregate([]), forecast=acc)
        names = openpyxl.load_workbook(out).sheetnames
        assert "예정 정확도" in names and "예정 정확도 요약" in names, names
        # 로켓그로스 정산대상 100% = 판매액 + 환불 − 수수료(VAT 포함) − 판매자할인(쿠팡 칸 그대로 — 실측 737/737, D-080)
        rg = {"정산일": "2026-10-20", "기간 시작": "2026-08-17", "기간 끝": "2026-08-23", "지급비율": 70, "최종지급액": 15421,
              "totalPayableAmount": 15421, "totalSalesAmount": 25000, "totalRefundedAmount": 0,
              "totalTakeRateAmountWithVat": 2970, "totalSellerDiscount": 0}
        f2 = Path(tmp) / "예정2.jsonl"
        FC.record(f2, "B", "로켓그로스", [rg], date(2026, 10, 18))
        kept = FC.load(f2)[0]
        assert FC.rg_target(kept) == 22030 and FC.rg_sales(kept) == 25000, kept           # 정산 파일 정산대상 22,030
        assert FC.rg_target({k: v for k, v in kept.items() if k != "totalSellerDiscount"}) is None   # 칸 없으면 계산 안 함
        # 같은 정산 줄 키가 여러 개(보류 해제 100%) = 한 번 조회의 줄 묶음 전부 · 같은 날 다시 조회하면 마지막 조회 묶음만
        f3 = Path(tmp) / "예정3.jsonl"
        rel = {"정산일": "2026-11-02", "기간 시작": "2026-09-21", "기간 끝": "2026-09-21", "지급비율": 100}
        FC.record(f3, "C", "윙", [{**rel, "최종지급액": 7}, {**rel, "최종지급액": 9}], date(2026, 10, 18))
        assert sorted(r["최종지급액"] for r in FC.load(f3)) == [7, 9]
        FC.record(f3, "C", "윙", [{**rel, "최종지급액": 11}], date(2026, 10, 18))
        assert [r["최종지급액"] for r in FC.load(f3)] == [11]
        # D-243 ③ 달별 파일 — 수집일 달 파일(정산예정기록/YYYY-MM.jsonl)에만 씀 · 지난 달 파일은 다시 안 씀 ·
        #   옛 한 파일은 첫 기록 때 달 파일로 나눈 뒤 보관/YYYY-MM/ 로 이동(삭제 없음) · 달 폴더가 없으면 옛 파일 그대로 읽음(분석 사본)
        import json as _json
        base = Path(tmp) / "정산"
        f4 = base / "정산예정기록.jsonl"
        legacy = [{"수집일": "2026-09-30", "계정": "D", "채널": "윙", "묶음": "1", **rel, "최종지급액": 1},
                  {"수집일": "2026-10-02", "계정": "D", "채널": "윙", "묶음": "2", **rel, "최종지급액": 2},
                  {"수집일": "2026-10-03", "계정": "D", "채널": "윙", **rel, "최종지급액": 3}]          # 묶음 없는 옛 줄
        base.mkdir()
        f4.write_text("".join(_json.dumps(r, ensure_ascii=False) + "\n" for r in legacy), encoding="utf-8")
        want = sorted((r["수집일"], r["최종지급액"]) for r in legacy)
        assert sorted((r["수집일"], r["최종지급액"]) for r in FC.load(f4)) == want                  # 달 폴더 없음 = 옛 파일
        FC.record(f4, "D", "윙", [{**rel, "최종지급액": 4}], date(2026, 11, 5))
        months = base / "정산예정기록"
        assert sorted(p.name for p in months.iterdir()) == ["2026-09.jsonl", "2026-10.jsonl", "2026-11.jsonl"], list(months.iterdir())
        assert not f4.exists() and (base / "보관" / "2026-11" / "정산예정기록.jsonl").is_file(), "옛 파일 = 보관으로 이동(삭제 없음)"
        assert sorted((r["수집일"], r["최종지급액"]) for r in FC.load(f4)) == sorted(want + [("2026-11-05", 4)])
        oct_bytes = (months / "2026-10.jsonl").read_bytes()
        FC.record(f4, "D", "윙", [{**rel, "최종지급액": 5}], date(2026, 11, 6))
        assert (months / "2026-10.jsonl").read_bytes() == oct_bytes, "지난 달 파일은 다시 안 씀"
        assert len((months / "2026-11.jsonl").read_text(encoding="utf-8").splitlines()) == 2
        f4.write_text(_json.dumps(legacy[0], ensure_ascii=False) + "\n", encoding="utf-8")          # 옛 파일이 다시 생김(합치기 등)
        FC.record(f4, "D", "윙", [{**rel, "최종지급액": 6}], date(2026, 11, 7))
        assert len((months / "2026-09.jsonl").read_text(encoding="utf-8").splitlines()) == 1, "같은 줄은 한 번만(중복 없음)"
        assert not f4.exists() and len(list((base / "보관" / "2026-11").glob("정산예정기록*.jsonl"))) == 2
    ok("오늘 뒤 줄만 예정 기록·같은 날 마지막 값·정산일 지나면 칸별 대조(며칠 전 예정)·실제 없음·요약·집계 시트"
       "·로켓그로스 정산대상 칸 저장(판매액+환불−수수료−할인)·달별 파일(옛 파일 변환·보관 이동 D-243 ③)")


def p33_login_password_source():
    print("[P33] 정산 로그인 비밀번호 = 앱과 같은 관리대장 값 먼저(소유자 2026-10-16) · 대장에 없는 계정만 정산 계정 파일 · 값이 다르면 둘 다(최대 2·D-012)")
    from coupang_analytics import settlement_accounts as SA

    class Store:
        def __init__(self, d):
            self.d = d

        def get_password(self, aid):
            return self.d.get(aid)
    st = Store({"same": "pw-a", "diff": "pw-new", "only": "pw-l"})
    acc = lambda aid, pw: SA.SettleAccount(aid, f"대표-사업자-{aid}", pw)   # noqa: E731
    assert SA.login_passwords(acc("same", "pw-a"), st) == (["pw-a"], "관리대장")
    pws, note = SA.login_passwords(acc("diff", "pw-old"), st)
    assert pws == ["pw-new", "pw-old"] and "다름" in note, (pws, note)                       # 대장 값 먼저
    assert SA.login_passwords(acc("only", ""), st) == (["pw-l"], "관리대장")                    # 계정 파일 비번 빈 칸
    pws, note = SA.login_passwords(acc("nofile", "pw-f"), st)
    assert pws == ["pw-f"] and "관리대장에 없음" in note, note                                   # 대장에 없는 계정(디프 등)
    assert SA.login_passwords(acc("none", ""), st) == ([], "비밀번호 없음")
    assert "pw" not in note                                                                   # 값은 설명에 안 씀
    # D-123: 원장 비밀번호는 대장 원문(앞뒤 공백 포함) — 앱 ①처럼 공백 떼고 비교·입력(실측 dalbong1849 정산만 거부)
    assert SA.login_passwords(acc("diff", " pw-new  "), st) == (["pw-new"], "관리대장"), "공백만 다르면 같은 값 1개"
    assert SA.login_passwords(acc("nofile", " pw-f "), st)[0] == ["pw-f"], "원장 값 앞뒤 공백 뗌"
    assert "원장" in SA.login_passwords(acc("diff", "pw-old"), st)[1], "설명 = 원장(옛 '계정 파일' 문구 아님)"
    # D-190: 대장 줄마다 값이 다른 계정의 값2 도 정산 후보(실측 wavetech — 앱은 값2 로 성공·정산은 값1 만 알아 거부 반복)
    #   순서 = 대장 값1 → 원장 값 → 대장 값2 · 최대 2(D-012) → 원장이 값1 과 같거나 비면 값2 가 둘째(옛 동작은 그대로)
    st2 = Store({"wt": "pw-1", SA.alt_key("wt"): "pw-2", "db": "pw-1", SA.alt_key("db"): "pw-2"})
    pws, note = SA.login_passwords(acc("wt", "pw-1"), st2)
    assert pws == ["pw-1", "pw-2"] and "값2" in note and "pw" not in note, (pws, note)
    assert SA.login_passwords(acc("wt", ""), st2)[0] == ["pw-1", "pw-2"], "원장 빈 칸"
    pws, note = SA.login_passwords(acc("db", "pw-l"), st2)
    assert pws == ["pw-1", "pw-l"] and "원장" in note, (pws, note)            # 원장이 다르면 지금처럼 원장이 둘째(dalbong1849)
    assert SA.login_passwords(acc("db", "pw-2"), st2)[0] == ["pw-1", "pw-2"], "원장 = 값2 → 같은 값 1개"

    class WStore(Store):
        def set_password(self, aid, pw):
            self.d[aid] = pw
    from types import SimpleNamespace as Cand
    ws = WStore({SA.alt_key("one"): "old-2"})
    SA.save_ledger_alternates(ws, {"two": [Cand(password="a"), Cand(password=" b ")], "one": [Cand(password="a")],
                                   "single": [Cand(password="c")]})
    assert ws.d[SA.alt_key("two")] == "b" and ws.d[SA.alt_key("one")] == "" and SA.alt_key("single") not in ws.d, ws.d
    from coupang_analytics.credstore import CredStore                 # 실제 이 PC 암호 저장소(DPAPI)·한글 키 왕복
    with tempfile.TemporaryDirectory() as tmp:
        cs = CredStore(Path(tmp) / "creds.json")
        cs.set_password("wt", "pw-1")
        SA.save_ledger_alternates(cs, {"wt": [Cand(password="pw-1"), Cand(password="pw-2")]})
        assert SA.login_passwords(acc("wt", "pw-1"), CredStore(Path(tmp) / "creds.json"))[0] == ["pw-1", "pw-2"]
    ok("관리대장 값 우선·다르면 대장→원장 순서(최대 2)·대장에 없는 계정은 원장 값·앞뒤 공백 뗌·값 노출 없음"
       " · 대장 값2 = 원장이 값1 과 같거나 빌 때 둘째(D-190)")


def p32_evidence_rules():
    print("[P32] 증빙 원본 전체 받기(D-067) — 사업자 폴더·월 구간·정산 줄 없는 주·판매분석 누락 검사·환급 이름·완료 표시")
    import json
    from coupang_analytics import settlement_evidence as EV
    assert EV.business_of("한상현-니코에이블-nicoable") == "니코에이블"
    assert EV.business_of("김현창-주식회사-로움-kimhc") == "주식회사-로움"          # 사업자 이름 안의 '-' 보존
    assert EV.business_of("aehee5505") == "aehee5505"                               # 이름 없는 계정 = 계정ID
    assert EV.account_folder(Path("X"), "서달원-(DW)커머스-dalbong1849") == Path("X") / "증빙_(DW)커머스_쿠팡원본"
    assert EV.month_windows(date(2026, 4, 15), date(2026, 6, 3)) == [
        ("202604", date(2026, 4, 15), date(2026, 4, 30)), ("202605", date(2026, 5, 1), date(2026, 5, 31)),
        ("202606", date(2026, 6, 1), date(2026, 6, 3))]
    det = lambda s, e: {"cfsDeductionDetails": [{"settlementPeriodStartDate": s, "settlementPeriodEndDate": e,  # noqa: E731
                                                 "lastSettlementUnpaidCfsDeductionAmount": 13200.0}]}
    reports = [{"settlementGroupKey": "A01684473-2026-05-25-2026-05-31",            # 실측 니코에이블: 5/11~17 주 = 정산 줄 없음
                "settlementStatusReportDetail": det("2026-05-10T15:00:00Z", "2026-05-16T15:00:00Z")},
               {"settlementGroupKey": "A01684473-2026-08-03-2026-08-09",            # 미납 CFS 가 정산 줄 있는 주 → 대상 아님
                "settlementStatusReportDetail": det("2026-07-12T15:00:00Z", "2026-07-18T15:00:00Z")},
               {"settlementGroupKey": "A01684473-2026-07-13-2026-07-19", "settlementStatusReportDetail": {}}]
    assert EV.missing_cost_weeks(reports) == ["A01684473-2026-05-11-2026-05-17"], EV.missing_cost_weeks(reports)
    head = ["날짜", "판매량", "매출(원)"]
    daily = [head, ["2026-05-01", 1, 100], ["2026-05-02", 2, 300], ["", 3, 400]]
    assert EV.check_daily(daily, date(2026, 5, 1), date(2026, 5, 2))[:2] == (True, "2일 전부")
    assert not EV.check_daily(daily[:2] + daily[3:], date(2026, 5, 1), date(2026, 5, 2))[0]   # 하루 빠짐
    assert EV.check_items([["상품", "판매량", "매출(원)"], ["a", 3, 400]], 3, 400)[0]
    assert not EV.check_items([["상품", "판매량", "매출(원)"], ["a", 2, 400]], 3, 400)[0]
    items = json.dumps([{"key": "지급일", "value": "2026-09-01 ~ 2026-09-30"}], ensure_ascii=False)
    assert EV.refund_file_name(items, "2026-10-15 12:11:05") == "쿠팡_우대수수료환급_2026-09-01-2026-09-30.xlsx"
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "증빙_x_쿠팡원본"
        (f / EV.MENU).mkdir(parents=True)
        (f / EV.MENU / "쿠팡_a.pdf").write_bytes(b"%PDF")
        (f / EV.MENU / "~$잠금.xlsx").write_bytes(b"x")
        (f / EV.MENU / "_실패화면.png").write_bytes(b"x")
        assert not EV.write_results(f, {"a": {"결과": EV.OK}, "b": {"결과": EV.FAIL}}) and not (f / EV.DONE).exists()
        assert EV.write_results(f, {"a": {"결과": EV.OK}, "b": {"결과": EV.NONE}}) and (f / EV.DONE).exists()
        assert EV.previous_steps(f) == {"a": {"결과": EV.OK}, "b": {"결과": EV.NONE}}          # 이어받기: 정상/없음 단계만
        EV.write_results(f, {"a": {"결과": EV.OK}, "b": {"결과": EV.FAIL}})
        assert list(EV.previous_steps(f)) == ["a"] and EV.previous_steps(Path(tmp) / "없음") == {}
        ask = {"결과": EV.OK, "요청": 11, "t0": "2026-11-24T09:00:00"}                      # D-468: 환급 받기 실패 = 요청부터 다시
        for fetch, keep in (({"결과": EV.FAIL}, False), ({"결과": EV.FAIL, "멈춤": True}, True), ({"결과": EV.OK}, True)):
            EV.write_results(f, {EV.REFUND_ASK: ask, EV.REFUND_GET: fetch})
            assert (EV.REFUND_ASK in EV.previous_steps(f)) is keep, (fetch, EV.previous_steps(f))
        rows = (f / EV.LISTING).read_text(encoding="utf-8-sig").splitlines()
        assert len(rows) == 2 and "쿠팡_a.pdf" in rows[1]                               # 잠금·작업 파일 제외
    ok("사업자 폴더('-' 보존)·월 구간·정산 줄 없는 주(니코에이블 5/11~17)·누락 검사·환급 이름·완료 표시·목록 제외 규칙")


def p37_accounts_from_registry():
    print("[P37] 정산 계정 = 원장(셀독원장 한 번이라도 관리한 계정 − 오입력 + 정산전용계정) · 기간 제한 없음(D-211) · 동기화 오래되면 중단(D-103)")
    from datetime import datetime as D
    from coupang_analytics import registry as R, registry_model as M, registry_settle as RS
    from coupang_analytics import settlement_accounts as SA

    def snap(accts):
        hdr = ["구분", "대표자명", "사업자명", "계정아이디", "비밀번호", "상품명"]
        rows = [["예시"], hdr] + [["", rep, biz, aid, pw, "상품"] for aid, rep, biz, pw in accts]
        return M.parse_ledger(rows, None, "셀독리스트")
    reg = R.Registry()
    R.sync(reg, snap([("keep1", "대표", "가게1", "pw1"), ("old1", "대표", "옛가게", "pw2"), ("rec1", "대표", "최근가게", "pw3")]),
           now=D(2026, 6, 1, 18))
    R.sync(reg, snap([("keep1", "대표", "가게1", "pw1"), ("rec1", "대표", "최근가게", "pw3")]), now=D(2026, 7, 1, 18))   # old1 중단
    R.sync(reg, snap([("keep1", "대표", "가게1", "pw1b")]), now=D(2026, 10, 11, 18))                                   # rec1 중단·비번 변경
    settle, _w = RS.parse_settle([list(RS.SETTLE_HEADER),
                                  ["관리중", "2026-10-21", "", "우리사업자", "임", "디프", "own1", "pwO", ""],
                                  ["관리중단", "2026-01-01", "2026-05-01", "위탁", "김", "끝난곳", "gone1", "pwG", ""],
                                  ["관리중", "", "", "위탁", "박", "중복", "keep1", "pwX", ""]])
    now = D(2026, 10, 21, 19)
    accts, info = SA.accounts_from_registry(reg, settle, "2026-10-21 18:00:30", now)
    got = {a.account_id: (a.label, a.password) for a in accts}
    assert set(got) == {"keep1", "rec1", "old1", "own1", "gone1"}, got    # 중단 112일(old1)·173일(gone1)도 포함(D-211 기간 제한 없음)
    assert got["keep1"] == ("대표-가게1", "pw1b") and got["own1"] == ("임-디프", "pwO"), got   # 원장 최신 비번·정산전용 값
    assert info["중복(셀독원장 우선)"] == ["keep1"] and info["정산전용"] == 2, info
    for last, why in (("2026-10-20 08:00:00", "오래됨"), ("", "기록 없음")):
        try:
            SA.accounts_from_registry(reg, settle, last, now)
        except SA.AccountSourceError:
            pass
        else:
            raise AssertionError(f"동기화 {why}인데 통과")
    ok("관리중·관리중단(기간 무관) 포함·정산전용 관리중·관리중단 포함·중복=원장 우선·최신 비번·동기화 오래됨/없음=중단")


def p38_wing_extra_settlement():
    print("[P38] 윙 정산주기 'B' = 추가정산 — 받기 방법 미확인 → 그 줄만 건너뛰고 '확인 필요' · 다른 주기는 계속 받음")
    from datetime import date as D
    from coupang_analytics import settlement_wing_api as API
    # 실측(운용 PC 10-22~10-25 매 실행): roum0502 일정 '[추가정산] 10/20 ~ 10/20' · 지급일 10-22 · 코드 'B'
    #   → SiteChangedError 로 계정 전체 실패(그 계정 다른 주정산까지 못 받음).
    week = {"payDate": "2026-10-20", "transactionCycleCode": "W", "recognitionFrom": "2026-09-21",
            "recognitionTo": "2026-09-27", "paymentStatus": "DONE", "ratio": 70}
    extra = {"payDate": "2026-10-22", "transactionCycleCode": "B", "recognitionFrom": "2026-10-20",
             "recognitionTo": "2026-10-20", "title": "[추가정산]\n10/20 ~ 10/20"}
    resp = {"paymentReports": [week, extra]}
    ev = API.wing_events(resp, "로움")
    assert [(e.kind, e.settle_date, e.period_start) for e in ev] == [("주정산", D(2026, 10, 20), D(2026, 9, 21))], ev
    notes = API.unsupported_cycles(resp)
    assert len(notes) == 1 and "추가정산" in notes[0] and "'B'" in notes[0] and "2026-10-20" in notes[0], notes
    expect(API.SiteChangedError, lambda: API.wing_events(
        {"paymentReports": [week, {**extra, "transactionCycleCode": "X"}]}, "a"), "다른 모르는 코드는 여전히 중단")
    ok("추가정산(B) 줄만 건너뜀·'확인 필요' 기록 문구·주정산은 그대로·다른 모르는 코드는 중단")


def p39_favorable_refund():
    print("[P39] 우대수수료 환급 주문별(D-116 ③②) — 매일 검증 자료에 결제/취소일 달마다·쪽 끝까지·필요한 칸만")
    from coupang_analytics import settlement_verify_collect as VC
    from coupang_analytics import settlement_wing_api as API
    # 실측(벅스 2026-10-26): 화면 조회 = GET …/favorablefee/refund/list/data?page&pageSize&from&to&dateType · 한 달 넘으면 400 ·
    # pageSize=500 → 9월 67건 한 번 · 줄 칸 = orderId·transactionDate(Str)·expected/realTransferDate(Str)·refundAmount·
    # companyScale·transferStatus·taxBillIssueTarget + 매 줄 localeProperty(큰 번역표 — 저장 안 함).
    row = {"orderId": 7102282429642, "transactionDate": 1788188400000, "transactionDateStr": "2026-09-01",
           "expectedTransferDate": 1789570800000, "expectedTransferDateStr": "2026-09-17", "realTransferDate": None,
           "realTransferDateStr": None, "refundAmount": -226, "refundAmountStr": "-226", "companyScale": "THREE",
           "companyScaleStr": "중소3", "transferStatus": "TRANSFER_WAIT", "transferStatusStr": "지급 대기",
           "taxBillIssueTarget": True, "taxBillIssueTargetStr": "Y", "localeProperty": {"big": "x" * 50}}
    gets: list = []

    def call(method, path, body):
        if path.startswith(VC.FAVORABLE):
            q = dict(x.split("=", 1) for x in path.split("?", 1)[1].split("&"))
            gets.append((method, q))
            if q["from"] == "2026-08-01":
                raise API.ServerBusy("504")
            if q["from"] == "2026-09-01":
                return {"dtos": [{**row, "orderId": int(q["page"])}], "totalCount": 2, "totalPage": 2, "page": int(q["page"])}
            return {"dtos": [], "totalCount": 0, "totalPage": 0, "page": 1}
        return {}
    d = VC.collect(call, lambda url: None, D("2026-08-01"), D("2026-10-08"))
    fav = d["favorable"]
    assert set(fav) == {"202608", "202609", "202610"} and fav["202608"] is None, fav
    assert any("우대수수료 환급 202608" in x for x in d["조회 실패"]), d["조회 실패"]
    assert fav["202610"] == {"totalCount": 0, "rows": []}
    assert fav["202609"]["totalCount"] == 2 and [r["orderId"] for r in fav["202609"]["rows"]] == [1, 2]   # 2쪽 끝까지
    assert fav["202609"]["rows"][0] == {"orderId": 1, "transactionDateStr": "2026-09-01", "expectedTransferDateStr": "2026-09-17",
                                        "realTransferDateStr": None, "refundAmount": -226, "companyScale": "THREE",
                                        "transferStatus": "TRANSFER_WAIT", "taxBillIssueTarget": True}
    q10 = [q for m, q in gets if q["from"] == "2026-10-01"][0]
    assert q10["to"] == "2026-10-07" and q10["dateType"] == "TRANSACTION" and q10["pageSize"] == "500"   # 한 달·어제까지
    assert all(m == "GET" for m, _ in gets) and len(gets) == 4, gets              # 8월 실패 1·9월 2쪽·10월 1
    ok("결제/취소일 달마다 GET·pageSize 500·어제까지·2쪽 끝까지·localeProperty/Str 칸 버림·504 달=조회 실패 기록 후 계속")


def p40_orphan_ship_returns():
    print("[P40] 상품 없는 윙 배송비 줄(D-116 ③③) → 그 주문의 반품 정보(주문조회 반품)만 조회·개인정보 없는 칸만 누적 저장")
    from coupang_analytics import settlement_files as SF
    from coupang_analytics import settlement_verify_collect as VC
    from coupang_analytics import settlement_wing_api as API

    def r(order, pid, opt, sales):
        return SF.SettleRow("윙", "벅스-bux1004", D("2026-08-01"), D("2026-08-31"), order, pid, opt, "", "", 0, sales, 0, 0,
                            sales, D("2026-08-06"), "")
    f1 = SF.SettleFile("윙", "벅스-bux1004", D("2026-08-01"), D("2026-08-31"),
                       rows=[r("16102026647963", "", "<기본배송료>", 6000),      # 실측: 상품 줄 없음 = 반품 왕복배송비
                             r("200", "", "<기본배송료>", 3000), r("300", "", "<기본배송료>", 0), r("400", "", "<기본배송료>", 3000)])
    f2 = SF.SettleFile("윙", "벅스-bux1004", D("2026-07-01"), D("2026-07-31"),
                       rows=[r("200", "8976534411", "95425233537", 37900)])           # 다른 파일에 상품 줄 = 정상 배송비
    assert VC.orphan_ship_orders([f1, f2]) == ["16102026647963", "400"]            # 금액 0 줄 제외
    old = {"16102026647963": [{"cancelId": 1}], "400": None}
    assert VC.returns_to_ask(["16102026647963", "400", "500"], old) == ["400", "500"]   # 조회 실패(None)·새 주문만
    # 실측 응답(벅스 2026-10-26, 개인정보 칸은 가짜 값): GET /tenants/sfl-portal/return/delivery/{주문번호} — 다른 화면에서도 됨 ·
    # 없는 주문 = 200 빈 본문
    rec = {"cancelId": 1832692324, "orderId": 16102026647963, "amount": 37900, "memberName": "홍길동", "receiverName": "홍길동",
           "receiverPhoneNumber": "010", "returnAddress": "주소", "receiptDate": "2026-08-04T07:22:12.000+00:00",
           "returnDate": "2026-08-06T04:15:40.000+00:00", "returnStatus": "REFUND_COMPLETED", "requestSolution": "RETURN_REFUND",
           "reasonCode": "REORDER", "reasonCodeName": "상품을 추가하여 재주문", "reasonUserText": "고객이 쓴 글", "faultType": "CUSTOMER",
           "returnDeliveryPriceBurden": "고객", "deliveryChargeType": "FREE", "returnDeliveryPrice": 3000,
           "estimatedRefundPrice": 31900, "cancelCountSum": 1, "productShipmentType": "THIRD_PARTY",
           "omsSimpleOrderItemDtos": [{"vendorItemName": "무선 진공 압축 포장기, J0058", "vendorItemId": 95425233537,
                                       "vendorId": "A01263988", "unitPrice": 37900, "price": 37900, "quantity": 1,
                                       "paymentId": 16100315998115, "csCancelQuantity": 0, "cancelQuantity": 1}]}
    gets: list = []

    def call(method, path, body):
        gets.append((method, path))
        oid = path.rsplit("/", 1)[-1]
        if path.startswith(VC.RETURN_DELIVERY) and oid == "16102026647963":
            return [rec]
        if oid == "400":
            raise API.SiteChangedError(f"{path} 응답이 JSON 아님: ''")
        if oid == "500":
            raise API.ServerBusy("504")
        return {}
    d = VC.collect(call, lambda url: None, D("2026-08-01"), D("2026-08-03"), orders=["16102026647963", "400", "500"])
    got = d["returns"]
    assert [p for m, p in gets if VC.RETURN_DELIVERY in p] == [f"{VC.RETURN_DELIVERY}/{o}" for o in ("16102026647963", "400", "500")]
    assert got["400"] == [] and got["500"] is None and any("반품 조회 500" in x for x in d["조회 실패"]), got
    x = got["16102026647963"][0]
    assert x["items"] == [{"vendorItemId": 95425233537, "vendorItemName": "무선 진공 압축 포장기, J0058", "unitPrice": 37900,
                           "price": 37900, "quantity": 1, "cancelQuantity": 1}], x
    assert x["returnDate"].startswith("2026-08-06") and x["returnDeliveryPriceBurden"] == "고객" and x["returnDeliveryPrice"] == 3000
    assert "홍길동" not in str(got) and "010" not in str(got) and "주소" not in str(got) and "고객이 쓴 글" not in str(got)
    assert "returns" not in VC.collect(lambda *a: {}, lambda url: None, D("2026-08-01"), D("2026-08-03"))   # 주문 없으면 안 부름
    ok("상품 없는 배송비 주문만(금액 0·다른 파일 상품 줄 제외)·새/실패 주문만 조회·개인정보·고객 글 안 남김·빈 본문=반품 없음·504=조회 실패")


def p41_ad_reports():
    print("[P41] 광고비 원천 월별(D-116 ③④) — 끝난 달(+3일)만 · 윙 로켓그로스 광고비 내역 엑셀 + 매출 성장 광고 보고서(요청→다음에 받기)")
    import json
    import re
    import tempfile
    from pathlib import Path
    from coupang_analytics import settlement_ads as AD
    assert [m[0] for m in AD.due_months(D("2026-06-15"), D("2026-08-03"))] == ["202606"]       # 7월은 8/4 부터
    assert [m[0] for m in AD.due_months(D("2026-06-15"), D("2026-08-04"))] == ["202606", "202607"]
    assert AD.due_months(D("2026-06-15"), D("2026-08-04"))[0][1:] == (D("2026-06-01"), D("2026-06-30"))   # 달 전체
    # 실측(벅스 2026-10-26): reportList 줄 = id·startDate·endDate(YYYYMMDD 정수)·dateGroup 'daily'·granularity 'keyword'·
    # campaignCount·status(inprogress|completed|error)
    rep = {"id": "14900611", "startDate": 20260701, "endDate": 20260731, "dateGroup": "daily", "granularity": "keyword",
           "campaignCount": 2, "status": "completed"}
    assert AD.pick_report([rep, {**rep, "id": "9", "campaignCount": 1}], "202607", 2)["id"] == "14900611"
    assert AD.pick_report([{**rep, "id": "15000000", "status": "error"}, rep], "202607", 2)["id"] == "14900611"  # 실패 건 무시
    assert AD.pick_report([{**rep, "granularity": "campaign"}], "202607", 2) is None
    calls: list = []
    daily: list = []                                  # getDailySettlement (startDate, endDate)
    store: dict = {"reports": [], "campaigns": {"202606": [], "202607": [{"id": "105108858", "name": "07-12 보냉백 3종"},
                                                                         {"id": "1", "name": "b"}]}}

    def call(method, path, body):
        calls.append(body["query"].split("(")[0].split()[-1] if "query" in body else "?")
        q = body["query"]
        if "getDailySettlement" in q:                 # 실측(벅스 7월): 날짜×캠페인 청구가능 — 7/12 소진 30,150 → 일예산 초과 차감 30,000
            v = body["variables"]
            daily.append((v["startDate"], v["endDate"]))
            assert v["settlementDomain"] == "SELLER", v
            items = [{"date": 20260712, "campaignId": "105108858", "campaignName": "07-12 보냉백 3종", "deliveredAdcost": 30150,
                      "deliveredAdcostAfterCap": 30000, "billableAmount": 30000}] if v["startDate"] == 20260701 else []
            d = {"summary": {"total": {"billableAmount": 30000 if items else 0}}, "items": items}
            if "subtotals" in q:                      # 실측(광고센터 화면 2026-11-17): 날짜×배송유형 부가세·청구금액 — 고른 칸만 옴
                d["subtotals"] = {"rocketGrowth": [{"date": 20260712, "domain": "ROCKETGROWTH", "billableAmount": 30000, "vat": 3000,
                                                    "totalFinalAmount": 33000, "taxCode": "B0"}] if items else None,
                                  "nonRod": None, "rod": None}
            return {"data": {"getDailySettlement": d}}
        if "getCampaignList" in q:
            return {"data": {"getCampaignList": store["campaigns"][str(body["variables"]["startDate"])[:6]]}}
        if "reportList" in q:
            return {"data": {"reportList": {"reports": store["reports"]}}}
        if "requestReport" in q:
            store["asked"] = body["variables"]
            return {"data": {"requestReport": {"id": "1"}}}
        raise AssertionError(q)
    got: list = []

    def get_bytes(url):
        got.append(url)
        return b"PK-" + url.encode()
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        s1 = AD.collect(call, get_bytes, folder, "벅스-bux1004", D("2026-06-10"), D("2026-08-04"))
        v = store["asked"]
        assert v == {"startDate": 20260701, "endDate": 20260731, "campaignIds": ["105108858", "1"], "reportType": "pa",
                     "dateGroup": "daily", "granularity": "keyword", "excludeIfNoClickCount": False}, v
        assert got == [AD.MILK_EXCEL.format(y=2026, m=m) for m in (7, 6)], got                       # 밀크런 내역은 바로(최근 달부터)
        settle = json.loads((folder / "벅스-bux1004_광고정산_202607.json").read_text(encoding="utf-8"))
        assert settle["items"][0]["billableAmount"] == 30000 and settle["items"][0]["date"] == 20260712, settle
        assert json.loads((folder / "벅스-bux1004_광고정산_202606.json").read_text(encoding="utf-8"))["items"] == []
        # T-82: 일별 배송유형·부가세·청구금액(+VAT) = 같은 요청 subtotals 를 그대로 저장 · 칸 이름은 화면 질의에 있는 것만(짐작 금지)
        assert settle["subtotals"]["rocketGrowth"] == [{"date": 20260712, "domain": "ROCKETGROWTH", "billableAmount": 30000,
                                                        "vat": 3000, "totalFinalAmount": 33000, "taxCode": "B0"}], settle
        assert settle["summary"]["total"]["billableAmount"] == 30000, settle                     # 기존 월 합 그대로
        screen = set(re.findall(r"[A-Za-z_]+", AD_SCREEN_QUERY))
        assert set(re.findall(r"[A-Za-z_]+", AD._DAILY)) <= screen, set(re.findall(r"[A-Za-z_]+", AD._DAILY)) - screen
        for dom in ("rocketGrowth", "nonRod", "rod"):
            assert re.search(dom + r" \{ date domain [^}]*billableAmount [^}]*vat totalFinalAmount taxCode", AD._DAILY), dom
        assert (folder / "벅스-bux1004_밀크런_202606.xlsx").exists()
        assert s1["요청"] == ["202607"] and s1["캠페인 없음"] == ["202606"], s1
        st = json.loads((folder / "벅스-bux1004_광고.json").read_text(encoding="utf-8"))
        assert st["캠페인 없음"] == ["202606"]
        store["reports"] = [{**rep, "status": "inprogress"}]
        got.clear()
        calls.clear()
        daily.clear()
        s2 = AD.collect(call, get_bytes, folder, "벅스-bux1004", D("2026-06-10"), D("2026-08-05"))
        assert s2["기다림"] == ["202607"] and got == [] and "requestReport" not in str(calls), (s2, calls)   # 6월 다시 안 물음
        assert daily == [(20260801, 20260804)], daily          # 받은 정산내역 다시 안 받음 · 끝나지 않은 8월만 1일~어제(T-78 S2)
        store["reports"] = [rep]
        s3 = AD.collect(call, get_bytes, folder, "벅스-bux1004", D("2026-06-10"), D("2026-08-06"))
        assert s3["받음"] == ["202607"] and got == [AD.PA_EXCEL.format(id="14900611")], (s3, got)
        assert (folder / "벅스-bux1004_매출성장광고_202607.xlsx").exists()
        got.clear()
        calls.clear()
        daily.clear()
        s4 = AD.collect(call, get_bytes, folder, "벅스-bux1004", D("2026-06-10"), D("2026-08-07"))
        assert calls == ["DailySettlement"] and got == [] and not s4["받을 것"], (calls, got, s4)    # 끝난 달은 다 받음 →
        assert daily == [(20260801, 20260806)] and s4["진행 달"] == ["202608"], (daily, s4)        # 진행 달 일별만(T-78 S2 · D-291 ⑥)
        assert not (folder / "벅스-bux1004_광고정산_202608.json").exists()                          # 끝난 달 이름과 섞지 않음
    ok("끝난 달+3일·광고비·밀크런 내역 엑셀 바로·캠페인 전부로 보고서 요청·진행 중=기다림·완료=받기·캠페인 없는 달 기록·다 받으면 진행 달 일별만")
