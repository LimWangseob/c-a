"""정산 런타임 검증 — p21_bank_inflows ~ p30_manual_full_run (11개).

verify_settlement_runtime_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_settlement_runtime_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_runtime_common import D, ROOT, expect, ok  # noqa: E402

import sys
import tempfile
from pathlib import Path


def p21_bank_inflows():
    print("[P21] 계좌 입금 — 윙 지급·월렛 입금/인출·재고 손실 보상(대표계좌)·물류비 환급(익월 21일)·지급월별 합계")
    from coupang_analytics import settlement_verify as SV
    wing = [{"정산일": "2026-07-01", "최종지급액": 2235280, "지급상태": "DONE"},
            {"정산일": "2026-10-20", "최종지급액": 999, "지급상태": "SCHEDULED"}]                      # 미래 = 제외
    rg = [{"정산일": "2026-08-03", "기간 시작": "2026-06-29", "최종지급액": 412909, "totalCfsInventoryCompensationAmount": 53057},
          {"정산일": "2026-07-27", "기간 시작": "2026-06-22", "최종지급액": 0, "totalCfsFeeAdjustment": 10125}]
    v = {"수집일": "2026-10-08", "wallet": [
        {"walletEventType": "DEPOSIT", "paymentDate": "20260803000729", "amount": 359852},
        {"walletEventType": "WITHDRAWAL", "paymentDate": "20260805121648", "amount": 359852}]}
    rows = {r["지급월"]: r for r in SV.inflows("A", wing, rg, v, today=D("2026-10-08"))}
    assert rows["2026-07"]["윙 지급"] == 2235280 and rows["2026-07"]["물류비 환급"] == 10125         # 6월분 환급 = 7월 21일
    assert "07-21" in rows["2026-07"]["비고"]
    a = rows["2026-08"]
    assert (a["RG 월렛 입금"], a["RG 월렛 인출"], a["재고 손실 보상"]) == (359852, 359852, 53057)
    assert a["쿠팡 지급 합계"] == 359852 + 53057 and a["대표계좌 입금 합계"] == 359852 + 53057
    assert "2026-10" not in rows                                                         # 지급 전 회차 제외
    # 자동 인출(AUTO_WITHDRAWAL)도 대표계좌로 나간 돈 — 실측 output(23) 2026-10-16: 효성 자동 인출 113건 101,654,006원이
    # 인출 0 으로 집계돼 대표계좌 입금·월렛장부가 틀림(자동 인출 포함 시 22계정 입금−인출=잔액 원 단위 일치).
    va = {"수집일": "2026-10-08", "wallet": [
        {"walletEventType": "DEPOSIT", "paymentDate": "20260803000729", "amount": 359852},
        {"walletEventType": "AUTO_WITHDRAWAL", "paymentDate": "20260804103634", "amount": 359852}], "wallet_balance": 0.0}
    auto = {r["지급월"]: r for r in SV.inflows("A", wing, rg, va, today=D("2026-10-08"))}["2026-08"]
    assert auto["RG 월렛 인출"] == 359852 and auto["대표계좌 입금 합계"] == 359852 + 53057, auto
    led = [r for r in SV.rg_wallet("A", rg, va) if r["대조"] == "월렛장부"][0]
    assert (led["우리(계산)"], led["판정"]) == (0, "일치"), led
    none = SV.inflows("A", wing, rg, None, today=D("2026-10-08"))
    assert all(r["RG 월렛 입금"] is None for r in none) and "월렛 자료 없음" in none[0]["비고"]
    import openpyxl
    from coupang_analytics import settlement_stats as ST
    with tempfile.TemporaryDirectory() as tmp:
        wb = openpyxl.load_workbook(ST.write_stats(Path(tmp) / "i.xlsx", ST.aggregate([]),
                                                   inflows=SV.inflows("A", wing, rg, v, today=D("2026-10-08"))))
        assert [c.value for c in wb["계좌 입금"][1]] == SV.INFLOW_HEAD and wb["계좌 입금"].max_row == 3
    ok("윙=지급일 지난 회차·월렛 입금/인출·보상=정산일 대표계좌·환급=매출인식 익월 21일·합계 2종·지급 전 제외·월렛 없음 표시")


def p22_paydates_verify():
    print("[P22] 지급일 대조 — RG 전부·윙 70%·윙 30%/100%는 대상 아님·공휴일 없으면 자료 없음")
    from coupang_analytics import settlement_verify as SV
    hol = {D(x) for x in ("2026-08-17", "2026-09-24", "2026-09-25", "2026-10-05")}
    rg = [{"정산일": "2026-08-31", "기간 시작": "2026-07-27", "기간 끝": "2026-07-31", "지급비율": 70, "최종지급액": 1},
          {"정산일": "2026-09-07", "기간 시작": "2026-07-27", "기간 끝": "2026-07-31", "지급비율": 30, "최종지급액": 1},
          {"정산일": "2026-09-08", "기간 시작": "2026-08-01", "기간 끝": "2026-08-02", "지급비율": 30, "최종지급액": 1}]   # 하루 틀림
    wing = [{"정산일": "2026-09-18", "기간 시작": "2026-08-24", "기간 끝": "2026-08-30", "지급비율": 70, "최종지급액": 1},
            {"정산일": "2026-10-01", "기간 시작": "2026-08-01", "기간 끝": "2026-08-31", "지급비율": 30, "최종지급액": 1},
            {"정산일": "2026-07-20", "기간 시작": "2026-05-17", "기간 끝": "2026-05-17", "지급비율": 100, "최종지급액": 1}]
    rows = SV.paydates("A", wing, rg, hol)
    summ = {r["항목"]: r for r in rows if r["기준"] == "요약"}
    assert summ["로켓그로스"]["우리(계산)"] == 2 and summ["로켓그로스"]["쿠팡"] == 3 and summ["로켓그로스"]["판정"] == SV.DIFF
    assert summ["윙 70%"]["판정"] == SV.OK and summ["윙 70%"]["쿠팡"] == 1
    bad = [r for r in rows if r["판정"] == SV.DIFF and r["기준"] != "요약"]
    assert len(bad) == 1 and "2026-08-01" in bad[0]["항목"] and bad[0]["비고"] == "계산 2026-09-07"
    assert not any("30%" in r["항목"] and r["대조"] == "지급일" and "윙" in r["항목"] for r in rows)     # 윙 30%·100% 대상 아님
    none = SV.paydates("A", wing, rg, None)
    assert len(none) == 1 and none[0]["판정"] == SV.NODATA and "공휴일" in none[0]["비고"]
    import os
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_dl_core as CORE
    import settlement_dl_stats as STATS
    from datetime import datetime
    from coupang_analytics import settlement_runlog as RLG
    old_cwd, old_log = os.getcwd(), CORE.LOG
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            CORE.LOG = RLG.RunLog(tmp, now=datetime(2026, 10, 8), echo=lambda m: None)
            (Path(tmp) / "output").mkdir()
            (Path(tmp) / "output" / "_holidays_2026.json").write_text('["2026-08-17", "2026-10-05"]', encoding="utf-8")
            got = STATS.load_holidays([{"정산일": "2026-08-31"}])
            assert got == {D("2026-08-17"), D("2026-10-05"), D("2026-05-01"), D("2026-07-17")}                                 # 캐시 우선(키 없어도)  # 쿠팡 비영업일 05-01·07-17 항상(D-179)
            assert STATS.load_holidays([{"정산일": "2025-12-01"}]) is None                       # 캐시·키 없는 해 = None
            assert any("지급일 대조 건너뜀" in r for r in CORE.LOG.text.read_text(encoding="utf-8").splitlines())
        finally:
            os.chdir(old_cwd)
            CORE.LOG = old_log
    ok("RG 3줄 중 2 일치·틀린 줄 하나만 상세·윙 70% 일치·윙 30%/100% 제외·공휴일 없음=자료 없음 1줄")


def p23_calendar():
    print("[P23] 정산캘린더 — 윙 지급일은 캘린더로 대조(30% 포함·공휴일 불필요)·수집은 폼 본문·캘린더 없으면 규칙")
    from coupang_analytics import settlement_verify as SV
    from coupang_analytics import settlement_verify_collect as VC
    cal = [{"title": "9월 최종액 정산", "start": "2026-11-02 00:00:00", "transactionCycleCode": "R",
            "recognitionFrom": "2026-09-01", "recognitionTo": "2026-09-30"},
           {"title": "[주정산]\n08/31 ~ 09/06", "start": "2026-09-29 00:00:00", "transactionCycleCode": "W",
            "recognitionFrom": "2026-08-31", "recognitionTo": "2026-09-06"},
           {"title": "신정", "start": "2025-01-01 00:00:00", "transactionCycleCode": "UK", "recognitionFrom": None,
            "recognitionTo": None}]
    wing = [{"정산일": "2026-09-29", "기간 시작": "2026-08-31", "기간 끝": "2026-08-31", "지급비율": 70, "최종지급액": 1},
            {"정산일": "2026-09-29", "기간 시작": "2026-09-01", "기간 끝": "2026-09-06", "지급비율": 70, "최종지급액": 1},
            {"정산일": "2026-11-01", "기간 시작": "2026-09-01", "기간 끝": "2026-09-30", "지급비율": 30, "최종지급액": 1},   # 하루 틀림
            {"정산일": "2026-07-20", "기간 시작": "2026-05-17", "기간 끝": "2026-05-17", "지급비율": 100, "최종지급액": 1}]
    rows = SV.paydates("A", wing, [], None, calendar=cal)
    summ = {r["항목"]: r for r in rows if r["기준"] == "요약"}
    assert summ["윙(캘린더)"]["우리(계산)"] == 2 and summ["윙(캘린더)"]["쿠팡"] == 3 and summ["윙(캘린더)"]["판정"] == SV.DIFF
    bad = [r for r in rows if r["기준"] != "요약" and r["판정"] == SV.DIFF]
    assert len(bad) == 1 and bad[0]["비고"] == "캘린더 2026-11-02"                          # 휴일 보정된 최종액 날짜
    assert not any("RG" in r["항목"] or r["항목"] == "공휴일" for r in rows)                  # RG 줄 없으면 공휴일 불요
    miss = SV.paydates("A", [{**wing[0], "기간 시작": "2026-01-05", "기간 끝": "2026-01-11"}], [], None, calendar=cal)
    assert any(r["판정"] == SV.NODATA and "캘린더에 없음" in r["비고"] for r in miss)
    log: list = []

    def call(method, path, body):
        log.append((method, path, body))
        return cal if path == VC.CALENDAR else {}
    d = VC.collect(call, lambda url: log.append(("화면", url)), D("2026-01-01"), D("2026-10-08"))
    assert d["calendar"] == cal
    i = log.index(("화면", VC.CALENDAR_URL))
    assert log[i + 1] == ("POST", VC.CALENDAR, "startDate=2025-12-25&endDate=2026-12-17")    # 폼 본문·시작 7일 전~오늘+70일
    ok("윙 캘린더 대조(분할 주·최종액·틀린 날 1)·100% 제외·RG 없으면 공휴일 불요·캘린더에 없는 회차=자료 없음·수집 폼 본문")


def p24_local_store():
    print("[P24] 정산 로컬 기록 — 다른 PC 폴더 합치기·예전 계정명 맞춤·금액 기록 키 병합(이 PC 값 우선)")
    import json
    import os
    from datetime import datetime
    from types import SimpleNamespace
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_dl_accounts as ACCTS
    import settlement_dl_core as CORE
    import settlement_dl_fetch as FETCH
    from coupang_analytics import settlement_accounts as SA
    from coupang_analytics import settlement_files as SF
    from coupang_analytics import settlement_jobs as SJ
    from coupang_analytics import settlement_runlog as RLG
    accts, _ = SA.parse_accounts_text("acc1\tpw1\t홍길동-주식회사 가나\n")
    new, old = "홍길동-주식회사 가나-acc1", "(주)가나-acc1"
    tnew, told = SF._token(new, "계정명"), SF._token(old, "계정명")

    def fname(acct, settle, kind="주정산", report="주문상세", ch="윙", ps="2026-01-05", pe="2026-01-11"):
        return SF.settle_file_name(acct, D(settle), ch, kind, report, D(ps), D(pe))

    def amt(settle, paid):
        return {"정산일": settle, "기간 시작": "2026-01-05", "기간 끝": "2026-01-11", "지급비율": 70, "최종지급액": paid}

    def wjson(path, rows):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")

    def rjson(path):
        return json.loads(path.read_text(encoding="utf-8"))

    old_cwd, old_log, old_load = os.getcwd(), CORE.LOG, ACCTS.load_accounts
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            CORE.LOG = RLG.RunLog(Path(tmp) / "기록", now=datetime(2026, 10, 8), echo=lambda m: None)
            ACCTS.load_accounts = lambda only: accts
            # (a) _migrate_names: 이 PC 에 남은 예전 이름 파일·요청 기록·금액 기록 → 지금 이름(금액은 키 병합·지금 이름 값 우선)
            f_old, f_new = fname(old, "2026-01-30"), fname(new, "2026-01-30")
            CORE.FILES.mkdir(parents=True)
            (CORE.FILES / f_old).write_bytes(b"old")
            SJ.save_jobs(CORE.JOBS, [SJ.Job(old, "윙", "주정산", "주문상세", "2026-01-05", "2026-01-11", "2026-01-30",
                                          status=SJ.ST_DONE, file=f_old)])
            wjson(CORE.AMOUNTS / f"{told}_윙.json", [amt("2026-01-30", 999), amt("2026-02-06", 7)])
            wjson(CORE.AMOUNTS / f"{tnew}_윙.json", [amt("2026-01-30", 100)])
            ACCTS._migrate_names(accts)
            assert sorted(p.name for p in CORE.FILES.glob("*.xlsx")) == [f_new]
            j = SJ.load_jobs(CORE.JOBS)
            assert [(x.account, x.file) for x in j] == [(new, f_new)]
            assert sorted(p.name for p in CORE.AMOUNTS.glob("*.json")) == [f"{tnew}_윙.json"]
            assert [(r["정산일"], r["최종지급액"]) for r in rjson(CORE.AMOUNTS / f"{tnew}_윙.json")] == [
                ("2026-01-30", 100), ("2026-02-06", 7)]                                   # 키 병합·지금 이름 값 우선·정렬
            ACCTS._migrate_names(accts)                                                       # 멱등
            assert sorted(p.name for p in CORE.FILES.glob("*.xlsx")) == [f_new] and len(SJ.load_jobs(CORE.JOBS)) == 1
            # (a2) 월자료·광고·정산현황 원문도 계정ID 기준 지금 이름으로 이어 씀(T-46 ⑥ · output (37) hide4u 폴더 둘) —
            #      없는 쪽은 옮김 · 같은 이름은 지금 이름 쪽 유지 + 받은 기록·캠페인 없음은 합침 · 옛 쪽 겹친 파일 = 보관(삭제 없음)
            mo, mn = CORE.VERIFY / "월자료" / told, CORE.VERIFY / "월자료" / tnew
            mo.mkdir(parents=True)
            mn.mkdir(parents=True)
            (mo / "주문별매출_202605.json").write_bytes(b"o5")
            (mo / "라이브정산_202609.json").write_bytes(b"old")
            (mn / "라이브정산_202609.json").write_bytes(b"new")
            wjson(mo / "_받은기록.json", {"주문별매출": {"202605": "a"}, "라이브정산": {"202609": "a"}, "RG반품내역": "2026-11-01"})
            wjson(mn / "_받은기록.json", {"라이브정산": {"202609": "b"}, "주문별매출": {"202606": "b"}})
            ad = CORE.VERIFY / "광고"
            ad.mkdir(parents=True)
            (ad / f"{told}_밀크런_202609.xlsx").write_bytes(b"m9")
            (ad / f"{told}_광고정산_202610.json").write_bytes(b"old")
            (ad / f"{tnew}_광고정산_202610.json").write_bytes(b"new")
            wjson(ad / f"{told}_광고.json", {"캠페인 없음": ["202601"]})
            wjson(ad / f"{tnew}_광고.json", {"캠페인 없음": ["202602"]})
            rg = CORE.BASE / "정산현황_원문" / told
            rg.mkdir(parents=True)
            (rg / "2026-11-10.json.gz").write_bytes(b"gz")
            js = SJ.load_jobs(CORE.JOBS)
            js.append(SJ.Job(old, "윙", SJ.DOC_KIND, "부가세상세", "2026-05-01", "2026-05-31", "2026-06-15", status=SJ.ST_DONE,
                             file=f"월자료/{told}/부가세상세_202605.xlsx"))
            SJ.save_jobs(CORE.JOBS, js)
            ACCTS._migrate_names(accts)
            keep = CORE.BASE / "보관" / "계정명바뀜" / told
            assert not mo.exists() and sorted(p.name for p in mn.iterdir()) == [
                "_받은기록.json", "라이브정산_202609.json", "주문별매출_202605.json"], list(mn.iterdir())  # 옛 코드 = 폴더 둘
            assert (mn / "라이브정산_202609.json").read_bytes() == b"new" and (keep / "월자료" / "라이브정산_202609.json").read_bytes() == b"old"
            assert rjson(mn / "_받은기록.json") == {"주문별매출": {"202605": "a", "202606": "b"}, "라이브정산": {"202609": "b"},
                                                  "RG반품내역": "2026-11-01"}, rjson(mn / "_받은기록.json")
            assert (keep / "월자료" / "_받은기록.json").exists(), "합친 옛 받은 기록도 보관(삭제 없음)"
            assert sorted(p.name for p in ad.iterdir()) == [f"{tnew}_광고.json", f"{tnew}_광고정산_202610.json",
                                                            f"{tnew}_밀크런_202609.xlsx"], list(ad.iterdir())
            assert (ad / f"{tnew}_광고정산_202610.json").read_bytes() == b"new"
            assert (keep / "광고" / f"{told}_광고정산_202610.json").read_bytes() == b"old"
            assert rjson(ad / f"{tnew}_광고.json") == {"캠페인 없음": ["202601", "202602"]}
            assert not rg.exists() and (CORE.BASE / "정산현황_원문" / tnew / "2026-11-10.json.gz").read_bytes() == b"gz"
            assert [j_.file for j_ in SJ.load_jobs(CORE.JOBS) if j_.kind == SJ.DOC_KIND] == [f"월자료/{tnew}/부가세상세_202605.xlsx"]
            ACCTS._migrate_names(accts)                                                       # 멱등
            assert sorted(p.name for p in ad.iterdir()) == [f"{tnew}_광고.json", f"{tnew}_광고정산_202610.json",
                                                            f"{tnew}_밀크런_202609.xlsx"] and not mo.exists()
            js = [j_ for j_ in SJ.load_jobs(CORE.JOBS) if j_.kind != SJ.DOC_KIND]
            SJ.save_jobs(CORE.JOBS, js)                                                      # 아래 (b) 시험 기대값 그대로
            # (b) cmd_merge: 옮겨 온 폴더(예전 이름) 합치기 — 같은 작업 1회·같은 이름 파일은 원본에 남김·비용 폴더·금액 병합
            src = Path(tmp) / "옮겨온"
            f2_old, c_old = fname(old, "2026-02-06", ps="2026-01-12", pe="2026-01-18"), fname(old, "2026-01-30", "주정산", "보관비", "로켓그로스")
            SJ.save_jobs(src / "_요청기록.json", [
                SJ.Job(old, "윙", "주정산", "주문상세", "2026-01-05", "2026-01-11", "2026-01-30", file=f_old),
                SJ.Job(old, "윙", "주정산", "주문상세", "2026-01-12", "2026-01-18", "2026-02-06", status=SJ.ST_DONE,
                       file=f2_old)])
            (src / "파일" / "비용").mkdir(parents=True)
            (src / "파일" / f_old).write_bytes(b"other")
            (src / "파일" / f2_old).write_bytes(b"f2")
            (src / "파일" / "비용" / c_old).write_bytes(b"c")
            wjson(src / "쿠팡지급내역" / f"{told}_윙.json", [amt("2026-01-30", 555), amt("2026-02-13", 3)])
            assert ACCTS.cmd_merge(SimpleNamespace(src=str(src))) == 0
            j = SJ.load_jobs(CORE.JOBS)
            assert [(x.account, x.settle_date, x.status, x.file) for x in j] == [
                (new, "2026-01-30", SJ.ST_DONE, f_new), (new, "2026-02-06", SJ.ST_DONE, fname(new, "2026-02-06", ps="2026-01-12", pe="2026-01-18"))], j
            assert (CORE.FILES / f_new).read_bytes() == b"old" and (src / "파일" / f_old).exists()   # 같은 이름 = 그대로 둠
            assert (CORE.FILES / fname(new, "2026-02-06", ps="2026-01-12", pe="2026-01-18")).read_bytes() == b"f2" and not (src / "파일" / f2_old).exists()
            assert [p.name for p in CORE.COSTS.glob("*.xlsx")] == [fname(new, "2026-01-30", "주정산", "보관비", "로켓그로스")]
            # 옮겨 온 금액 기록(예전 이름)도 지금 이름 하나로 합침·같은 키는 이 PC 값 우선(2026-10-08 결함 수정 —
            # 예전엔 파일·요청 기록만 새 이름이 되고 금액 기록은 예전 이름으로 남아 집계에서 계정이 둘로 갈렸음)
            assert sorted(p.name for p in CORE.AMOUNTS.glob("*.json")) == [f"{tnew}_윙.json"]
            assert [(r["정산일"], r["최종지급액"]) for r in rjson(CORE.AMOUNTS / f"{tnew}_윙.json")] == [
                ("2026-01-30", 100), ("2026-02-06", 7), ("2026-02-13", 3)]
            rec = [r for r in CORE.LOG.rows if r["단계"] == "합치기"]
            assert len(rec) == 1 and rec[0]["결과"] == RLG.OK and "1건 추가·1건 이미 있음" in rec[0]["사유"] \
                and "파일 2개 옮김·1개 같은 이름" in rec[0]["사유"], rec
            # (c) _save_amounts: 정산현황 응답 → 계정·채널 JSON 에 키로 덮어 모음
            resp = {"paymentReports": [{"payDate": "2026-02-13", "recognitionFrom": "2026-01-05",
                                        "recognitionTo": "2026-01-11", "ratio": 70, "finalPaidAmount": 4, "detail": {}}]}
            FETCH._save_amounts(new, "윙", resp)
            got = rjson(CORE.AMOUNTS / f"{tnew}_윙.json")
            assert [(r["정산일"], r["최종지급액"]) for r in got] == [("2026-01-30", 100), ("2026-02-06", 7), ("2026-02-13", 4)]
            # (c2) 같은 지급일·기간·비율 줄이 여러 개(보류 해제 100% — 실측 2026-10-19 디프 5/12 23줄·5/4 42줄, 줄 번호 없음)
            #      = 전부 보관 · 같은 지급일을 다시 조회하면 그날 줄 묶음을 통째로 바꿈(늘어나지 않음)
            rel = lambda amt: {"payDate": "2026-05-12", "recognitionFrom": "2026-04-29", "recognitionTo": "2026-04-29",  # noqa: E731
                               "ratio": 100, "finalPaidAmount": amt, "detail": {}}
            FETCH._save_amounts(new, "윙", {"paymentReports": [rel(219232), rel(63428)]})
            FETCH._save_amounts(new, "윙", {"paymentReports": [rel(219232), rel(63428)]})
            got = [r["최종지급액"] for r in rjson(CORE.AMOUNTS / f"{tnew}_윙.json") if r["정산일"] == "2026-05-12"]
            assert sorted(got) == [63428, 219232], got
            FETCH._save_amounts(new, "윙", {"paymentReports": [rel(5)]})
            assert [r["최종지급액"] for r in rjson(CORE.AMOUNTS / f"{tnew}_윙.json") if r["정산일"] == "2026-05-12"] == [5]
            assert len(rjson(CORE.AMOUNTS / f"{tnew}_윙.json")) == 4                            # 다른 지급일 줄은 그대로
            # (c3) 다른 PC 기록 합치기 — 같은 지급일은 이 PC 줄 묶음 우선·없는 지급일은 옮겨 온 줄 묶음 전부
            o = Path(tmp) / "옮김.json"
            wjson(o, [{**amt("2026-05-12", 1)}, {**amt("2026-05-12", 2)}, {**amt("2026-06-16", 3)}, {**amt("2026-06-16", 4)}])
            ACCTS.STORE.merge_amount_file(o, CORE.AMOUNTS / f"{tnew}_윙.json")
            m = rjson(CORE.AMOUNTS / f"{tnew}_윙.json")
            assert [r["최종지급액"] for r in m if r["정산일"] == "2026-05-12"] == [5]
            assert sorted(r["최종지급액"] for r in m if r["정산일"] == "2026-06-16") == [3, 4]
            # (d) 이 PC 에 예전 이름 금액 기록만 남은 경우(받은 파일·요청 기록엔 예전 이름 없음)도 다음 실행 때 맞춰짐
            wjson(CORE.AMOUNTS / f"{told}_로켓그로스.json", [amt("2026-03-03", 11)])
            ACCTS._migrate_names(accts)
            assert sorted(p.name for p in CORE.AMOUNTS.glob("*.json")) == [f"{tnew}_로켓그로스.json", f"{tnew}_윙.json"]
            assert [r["최종지급액"] for r in rjson(CORE.AMOUNTS / f"{tnew}_로켓그로스.json")] == [11]
            wjson(CORE.AMOUNTS / "남의이름-zzz_윙.json", [amt("2026-03-03", 1)])               # 계정 파일에 없는 계정 = 그대로
            ACCTS._migrate_names(accts)
            assert (CORE.AMOUNTS / "남의이름-zzz_윙.json").exists()
            assert not list(CORE.AMOUNTS.glob("*.tmp"))
            # (e) 검증 자료(스냅샷) — 예전 이름 파일도 지금 이름으로. 둘 다 있으면 수집일 최근 것 하나(같으면 지금 이름)
            #     2026-10-13 실측: 계정 파일 이름 칸이 바뀐 뒤 예전 이름 검증 자료가 남아 '계좌 입금'에 계정이 두 번 들어감
            wjson(CORE.VERIFY / f"{told}.json", {"수집일": "2026-10-12", "wallet": ["옛"]})
            wjson(CORE.VERIFY / f"{tnew}.json", {"수집일": "2026-10-12", "wallet": ["새"]})
            ACCTS._migrate_names(accts)
            assert sorted(p.name for p in CORE.VERIFY.glob("*.json")) == [f"{tnew}.json"]
            assert rjson(CORE.VERIFY / f"{tnew}.json")["wallet"] == ["새"]                        # 수집일 같음 = 지금 이름
            wjson(CORE.VERIFY / f"{told}.json", {"수집일": "2026-10-13", "wallet": ["더 최근"]})
            ACCTS._migrate_names(accts)
            assert sorted(p.name for p in CORE.VERIFY.glob("*.json")) == [f"{tnew}.json"]
            assert rjson(CORE.VERIFY / f"{tnew}.json")["wallet"] == ["더 최근"]                    # 수집일 최근 = 그것
            (CORE.VERIFY / f"{tnew}.json").unlink()
            wjson(CORE.VERIFY / f"{told}.json", {"수집일": "2026-10-11", "wallet": ["옛만"]})
            wjson(CORE.VERIFY / "남의이름-zzz.json", {"수집일": "2026-10-11"})                    # 계정 파일에 없는 계정 = 그대로
            ACCTS._migrate_names(accts)
            assert sorted(p.name for p in CORE.VERIFY.glob("*.json")) == sorted([f"{tnew}.json", "남의이름-zzz.json"])
            assert rjson(CORE.VERIFY / f"{tnew}.json")["wallet"] == ["옛만"]
        finally:
            os.chdir(old_cwd)
            CORE.LOG, ACCTS.load_accounts = old_log, old_load
    ok("예전 이름 파일·요청·금액 → 지금 이름(멱등)·합치기(같은 작업 1회·같은 이름 파일 원본 보존·비용 폴더·금액 키 병합)"
       "·정산현황 금액 덮어 모음")

def p25_app_launch():
    print("[P25] 앱이 정산 띄우기(D-010) — 명령·창 없음·작업 묶음 분리(불가 시 분리 없이+경고)·실패 로그")
    import subprocess as _sp
    from coupang_analytics import app_process as AP
    cmd, cwd = AP.settlement_watch_cmd(1)
    assert cmd[-3] == "watch" and cmd[-4].endswith("settlement_download.py") and Path(cwd).is_dir(), (cmd, cwd)
    calls, logs = [], []
    real = _sp.Popen

    class _P:
        pid = 1

    def fake(cmd, cwd=None, creationflags=0, **k):
        calls.append(creationflags)
        if creationflags & AP._BREAKAWAY and len(calls) == 1 and fake.deny:
            raise PermissionError("job breakaway denied")
        return _P()
    try:
        _sp.Popen = fake
        fake.deny = False
        assert AP.start_settlement_watch(logs.append) is not None
        assert calls[-1] & AP._BREAKAWAY and calls[-1] & AP._NO_CONSOLE and "⚠" not in logs[-1]
        calls.clear()
        fake.deny = True
        assert AP.start_settlement_watch(logs.append) is not None
        assert len(calls) == 2 and not calls[-1] & AP._BREAKAWAY and "분리 불가" in logs[-1]
        _sp.Popen = lambda *a, **k: (_ for _ in ()).throw(OSError("없음"))
        assert AP.start_settlement_watch(logs.append) is None and "시작 실패" in logs[-1]
    finally:
        _sp.Popen = real
    ok("watch 명령·창 없이·작업 묶음 분리 우선·분리 불가 시 경고 후 그대로·시작 실패 로그")


def p26_parent_watch():
    print("[P26] 앱 종료 감시(D-020) — 사람이 앱을 닫거나 강제 종료하면 정산도 종료·무인 정상 완료면 계속")
    import subprocess as _sp
    import tempfile
    import threading
    from coupang_analytics import app_process as AP
    cmd, _ = AP.settlement_watch_cmd(4321)
    assert cmd[-3:] == ["watch", "--parent", "4321"], cmd          # 앱이 자기 PID 를 넘김
    done_file = Path(tempfile.mkdtemp()) / "_앱정상종료.json"

    def _run(finished_normally: bool) -> bool:
        app = _sp.Popen([sys.executable, "-c", "import time; time.sleep(60)"])   # '앱' 역할 실제 프로세스
        gone = threading.Event()
        AP.watch_parent(app.pid, gone.set, done_file=done_file, poll_sec=0.2)
        assert not gone.wait(0.6), "앱이 살아 있는 동안은 정산 계속"
        if finished_normally:
            AP.mark_app_finished(done_file=done_file, pid=app.pid)   # 18:00 무인 ①②③ 완주 → _auto_done
        app.kill()                                                     # 창 닫기·작업 관리자 강제 종료
        app.wait()
        return gone.wait(3)
    assert _run(finished_normally=False), "사람이 앱을 닫음/강제 종료 → 정산 종료 신호"
    assert not _run(finished_normally=True), "무인 정상 완료 뒤 앱 종료 → 정산 계속(다음 18:00 까지)"
    AP.mark_app_finished(done_file=done_file, pid=999999)              # 다른(이전) 앱의 완료 표시는 무효
    assert not AP.app_finished_normally(4321, done_file=done_file)
    gone = threading.Event()
    AP.watch_parent(999999, gone.set, done_file=Path(tempfile.mkdtemp()) / "x.json", poll_sec=0.2)
    assert gone.wait(3), "시작 때 이미 앱이 없으면(완료 표시 없음) 바로 종료 신호"
    ok("앱 PID 전달·앱 살아있으면 계속·사람 종료=정산 종료·무인 정상 완료=계속·다른 앱 완료 표시 무효·앱 이미 없음=종료")


def p27b_schedule_one_place():
    print("[P27b] 시각 한 곳(D-362·D-372) — 예약 작업 시각 = 회차 시작 · 실행 제한 = 회차 길이 · 셀독전환 멈춤 = 회차 20분 전")
    import re
    from datetime import datetime as RealDT, timedelta
    from coupang_analytics import settlement_watch as W
    from coupang_analytics import transfer_login as TL
    start = f"{W.CYCLE_START:%H:%M}"
    assert start == "00:10" and W.CYCLE_END_GAP == timedelta(minutes=10), (start, W.CYCLE_END_GAP)   # D-372 00:10 시작
    assert W.cycle_hhmm() == ("00:10", "24:00"), W.cycle_hhmm()                                      # 정산 끝 = 24시
    for name, pat in (("install.ps1", r"-Daily -At \(\[datetime\]'(\d\d:\d\d)'\)"),
                      ("install_schedule_py.ps1", r"-Daily -At (\d\d:\d\d)")):
        text = (ROOT / "deploy" / name).read_text(encoding="utf-8-sig")
        got = re.findall(pat, text)
        assert got == [start], f"{name} 예약 시각 {got} ≠ 회차 시작 {start}"
        lim = re.findall(r"-ExecutionTimeLimit \(New-TimeSpan -Hours (\d+) -Minutes (\d+)\)", text)
        assert lim and all(timedelta(hours=int(h), minutes=int(m)) == timedelta(days=1) - W.CYCLE_END_GAP
                           for h, m in lim), f"{name} 실행 제한 {lim} ≠ 회차 길이"
        assert "18:00" not in text, f"{name} 에 옛 18:00 글이 남음"
    end = RealDT.combine(RealDT(2026, 1, 1), W.CYCLE_START) - timedelta(minutes=20)
    assert TL.UNTIL_DEFAULT == f"{end:%H:%M}" == "23:50", TL.UNTIL_DEFAULT
    ok(f"예약 {start} · 실행 제한 23시간50분 = 회차 끝 24:00 · 셀독전환 멈춤 {TL.UNTIL_DEFAULT}(설치 스크립트 2개 대조)")


def p27_cycle():
    print("[P27] 정산 회차(D-021·D-372) — 00:10 앱과 함께 기동·①완료까지 대기·다 받으면 종료·그날 24:00 종료")
    import json as _json
    import os
    from datetime import datetime as RealDT, timedelta
    from types import SimpleNamespace
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import settlement_dl_core as CORE
    import settlement_dl_rounds as ROUND
    import settlement_dl_session as SESS
    import settlement_dl_watch as WATCH
    from coupang_analytics import settlement_runlog as RLG
    from coupang_analytics import settlement_watch as W
    D = RealDT
    assert W.cycle_window(D(2026, 10, 10, 0, 10, 5)) == (D(2026, 10, 10, 0, 10), D(2026, 10, 11, 0, 0))
    assert W.cycle_window(D(2026, 10, 10, 18, 0)) == (D(2026, 10, 10, 0, 10), D(2026, 10, 11, 0, 0)), "저녁=그날 00:10 회차"
    assert W.cycle_window(D(2026, 10, 10, 23, 59)) == (D(2026, 10, 10, 0, 10), D(2026, 10, 11, 0, 0)), "23:59=그날 회차"
    s25, e25 = W.cycle_window(D(2026, 10, 11, 0, 5))
    assert s25 == D(2026, 10, 10, 0, 10) and D(2026, 10, 11, 0, 5) >= e25, "24:00~00:10 = 지난 회차 끝남(다음 회차와 안 겹침)"
    assert W.cycle_window(D(2026, 10, 11, 0, 10))[0] == D(2026, 10, 11, 0, 10), "00:10 = 새 회차"
    start = D(2026, 10, 10, 0, 10)
    assert W.sales_done_in_cycle({"stage": "sales", "at": D(2026, 10, 10, 3)}, start)
    assert W.sales_done_in_cycle({"stage": "done", "at": D(2026, 10, 10, 11)}, start)
    assert not W.sales_done_in_cycle({"stage": "sales", "at": D(2026, 10, 9, 3)}, start), "지난 회차 ① = 대기"
    assert not W.sales_done_in_cycle(None, start)

    def run(marker_at, sales_after=None):
        """가짜 시계로 cmd_watch 한 회차 실행 → (반환값, 한 바퀴 호출 수, 마지막 상태, until_at, 종료 시각)."""
        clock = {"now": D(2026, 10, 10, 0, 10, 5)}
        passes, hb = [], []
        stage = Path("output") / "쿠팡데이타분석_실행단계.json"

        def write_marker(at):
            stage.write_text(_json.dumps({"date": f"{at:%Y-%m-%d}", "stage": "sales", "at": at.isoformat()}),
                             encoding="utf-8")
        if marker_at:
            write_marker(marker_at)

        class FakeDT(RealDT):
            @classmethod
            def now(cls, tz=None):
                return clock["now"]

        def fake_sleep(sec):
            clock["now"] += timedelta(seconds=max(sec, 1))
            if sales_after and clock["now"] >= sales_after and not stage.exists():
                write_marker(clock["now"])                          # 앱의 ①판매수집이 끝남
        olds = (CORE.datetime, SESS.time.sleep, ROUND._one_pass, ROUND._rest_pass, ROUND._pending_jobs, ROUND._retry_count, CORE.LOG)
        args = SimpleNamespace(parent=0, ledger_synced=True, until="", until_at=None, hidden=False)   # 대장 반영(D-366 ②) = P69
        try:
            CORE.datetime, SESS.time.sleep = FakeDT, fake_sleep
            ROUND._one_pass = lambda a: (passes.append(clock["now"]), (False, 3 if len(passes) == 1 else 0))[1]   # 첫 바퀴 3건·다음 0건
            ROUND._rest_pass = ROUND._one_pass                                     # 다음 바퀴 = 남은 일 바퀴(D-382)
            ROUND._pending_jobs, ROUND._retry_count = (lambda: 0), (lambda: 0)
            CORE.LOG = RLG.RunLog(CORE.BASE, now=clock["now"], echo=lambda m: None)
            CORE.LOG.heartbeat = lambda st, msg: hb.append((st, msg))
            rc = WATCH.cmd_watch(args)
        finally:
            CORE.datetime, SESS.time.sleep, ROUND._one_pass, ROUND._rest_pass, ROUND._pending_jobs, ROUND._retry_count, CORE.LOG = olds
        if stage.exists():
            stage.unlink()
        return rc, passes, hb[-1], args.until_at, clock["now"]

    old_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            (Path(tmp) / "output").mkdir()
            rc, passes, last, until_at, end = run(None)                     # ① 이 끝나지 않는 회차
            assert passes == [] and last[0] == "종료" and "회차 종료" in last[1], (passes, last)
            assert end <= D(2026, 10, 11, 0, 0) + timedelta(seconds=1) and until_at == D(2026, 10, 11, 0, 0)
            rc, passes, last, _, _ = run(D(2026, 10, 9, 3))                 # 지난 회차 ① 기록만 = 받지 않음
            assert passes == [] and last[0] == "종료", (passes, last)
            rc, passes, last, _, _ = run(None, sales_after=D(2026, 10, 10, 3, 0))     # 03:00 ① 완료 → 받기
            assert passes and passes[0] >= D(2026, 10, 10, 3, 0), passes
            assert rc == 0 and len(passes) == 1 and last == ("완료", W.plan_after_pass(False, 0, 0, 0)[1]), \
                (rc, passes, last)            # 3건 받음 · 남은 일·생성 대기·다시 시도 0 = 빈 바퀴 없이 바로 종료(D-395 ② · 옛 = 0건 바퀴 1번 더)
        finally:
            os.chdir(old_cwd)
    ok("회차=00:10~그날 24:00·①완료 전/지난 회차 기록=대기만 하다 24:00 종료·① 완료 후 받기·다 받으면 바로 종료")


def p28_wait_app_profile():
    print("[P28] 앱이 그 계정 Chrome 을 쓰는 중이면 건너뛰지 않고 끝날 때까지 대기 → 이어서 진행(D-031)")
    import settlement_dl_session as SESS
    from datetime import datetime, timedelta
    seq = iter([True, True, True, False])
    orig = (SESS._profile_in_use, SESS.time.sleep)
    try:
        SESS._profile_in_use = lambda prof: next(seq)
        SESS.time.sleep = lambda s: None
        assert SESS._profile_busy("p", until=datetime.now() + timedelta(hours=1)) is False, "앱이 끝나면 진행"
        SESS._profile_in_use = lambda prof: True
        assert SESS._profile_busy("p", until=datetime.now() - timedelta(seconds=1)) is True, "회차 끝까지 사용 중이면 그때 건너뜀"
    finally:
        SESS._profile_in_use, SESS.time.sleep = orig
    print("  ✓ 사용 중이면 대기·앱이 끝나면 진행·회차 끝이면 건너뜀")


def p29_monthly_failed_comment():
    print("[P29] 로켓그로스 월정산 줄 건너뜀·완료 표시에 실패 계정 수·계정 파일 # 주석 줄 (2026-10-12)")
    from datetime import datetime
    from coupang_analytics import settlement_accounts as SA
    from coupang_analytics import settlement_runlog as RLG
    from coupang_analytics import settlement_wing_api as API
    from coupang_analytics import settlement_watch as W
    # ① 실측(10-12 01:38 정산 오류 로그): 노바네스트 로켓그로스 'MONTHLY'(A01371646-2026-07-01-2026-07-31) →
    #    SiteChangedError 로 계정 전체 실패(정상 18·대기 4·실패 1). 윙 'M' 처럼 그 줄만 건너뛰고 '확인 필요'.
    week = {"settlementDate": "2026-09-06T15:00:00.000Z", "settlementPeriodStartDate": "2026-07-26T15:00:00.000Z",
            "settlementPeriodEndDate": "2026-07-30T15:00:00.000Z", "settlementRatio": 70, "settlementCycle": "WEEKLY",
            "settlementGroupKey": "V1-2026-07-27-2026-07-31"}
    month = {**week, "settlementCycle": "MONTHLY", "settlementGroupKey": "A01371646-2026-07-01-2026-07-31"}
    resp = {"settlementStatusReports": [week, month]}
    ev = API.rg_events(resp, "노바네스트")    # D-075: MONTHLY = 월정산(같은 request-download·리포트 9종 — 실측 10-16)
    assert [(e.kind, e.ref) for e in ev] == [("주정산", "V1-2026-07-27-2026-07-31"),
                                            ("월정산", "A01371646-2026-07-01-2026-07-31")], ev
    assert API.unsupported_cycles(resp) == [], "월정산은 더 이상 '확인 필요' 아님"
    expect(API.SiteChangedError, lambda: API.rg_events({"settlementStatusReports": [
        {**week, "settlementCycle": "DAILY"}]}, "a"), "모르는 RG 주기는 여전히 중단")
    ok("로켓그로스 MONTHLY = 월정산 일정(D-075)·모르는 다른 주기는 중단")
    # ② 실측(10-12 05:56): 로그인 실패 10·계정 실패 1 인데 '✅ 모든 정산 파일 다운로드 완료'·상태 '완료 · 이미 모두 받음'.
    with tempfile.TemporaryDirectory() as tmp:
        lg = RLG.RunLog(tmp, now=datetime(2026, 10, 12, 1, 38, 0), echo=lambda m: None)
        lg.record("A-1", "로그인", RLG.FAIL, "비밀번호 오류")
        lg.record("A-1", "계정", RLG.SKIP, "로그인 실패 — 건너뜀")
        lg.record("B-2", "계정", RLG.OK, "정상")
        lg.record("B-2", "계정", RLG.FAIL, "SiteChangedError")
        lg.record("C-3", "차단감지", RLG.BLOCK, "차단")
        lg.record("C-3", "요청", RLG.OK, "다음 바퀴 정상")       # 실패 뒤 정상 = 해소(세지 않음)
        fails = lg.unresolved_failures()
        assert fails == {"A-1": "로그인", "B-2": "계정"}, f"해소 안 된 실패 계정: {fails}"
    a, r = W.plan_after_pass(False, 0, 0, 0, failed=fails)
    assert a == "done" and "실패 2계정" in r and "로그인 1" in r and "계정 1" in r and "확인 필요" in r, r
    a0, r0 = W.plan_after_pass(False, 0, 0, 0)
    assert a0 == "done" and "실패" not in r0, r0
    ok("완료 문구 = '실패 N계정(로그인·계정) 확인 필요'·실패 뒤 정상 해소는 제외·실패 없으면 그대로")
    # ③ 계정 파일 '#' 주석 줄(사용 안 함 계정을 막아 두기) = 건너뜀 — 예전엔 '#id' 로 로그인 시도
    accts, _w = SA.parse_accounts_text("acc1 pw1 홍길동-가나\n# bandu11 pw2 연다인-반두\n  #plan_it pw3\nacc2 pw4\n")
    assert [a.account_id for a in accts] == ["acc1", "acc2"], f"# 주석 줄을 계정으로 읽음: {[a.account_id for a in accts]}"
    ok("계정 파일 # 주석 줄 건너뜀")


def p30_manual_full_run():
    print("[P30] 사람이 누른 전체실행도 정산 함께 기동 — 그 실행의 ①완료(--since 이후)까지 대기 후 받기(2026-10-13)")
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
    cmd, _ = AP.settlement_watch_cmd(4321, since=D(2026, 10, 13, 14, 0))
    assert cmd[-5:] == ["watch", "--parent", "4321", "--since", "2026-10-13T14:00:00"], cmd
    assert AP.settlement_watch_cmd(4321)[0][-3:] == ["watch", "--parent", "4321"], "무인(18:00)은 그대로"

    def run(since):
        """14:00 수동 전체실행 — 같은 회차 새벽 02:00 ① 기록 + 그 기준 '완료' 기록이 이미 있음. 15:00 에 새 ① 완료."""
        clock = {"now": D(2026, 10, 13, 14, 0, 5)}
        passes = []
        stage = Path("output") / "쿠팡데이타분석_실행단계.json"

        def write_marker(at):
            stage.write_text(_json.dumps({"date": f"{at:%Y-%m-%d}", "stage": "sales", "at": at.isoformat()}),
                             encoding="utf-8")
        write_marker(D(2026, 10, 13, 2, 0))
        W.write_done(ROUND.DONE_FILE, D(2026, 10, 13, 2, 0).isoformat(timespec="seconds"), "done", "다 받음")

        class FakeDT(RealDT):
            @classmethod
            def now(cls, tz=None):
                return clock["now"]

        def fake_sleep(sec):
            clock["now"] += timedelta(seconds=max(sec, 1))
            if clock["now"] >= D(2026, 10, 13, 15, 0) and not passes and "새①" not in clock:
                clock["새①"] = True
                write_marker(clock["now"])                          # 이번 전체실행의 ①판매수집이 끝남
        olds = (CORE.datetime, SESS.time.sleep, ROUND._one_pass, ROUND._pending_jobs, ROUND._retry_count, CORE.LOG)
        args = SimpleNamespace(parent=0, ledger_synced=True, until="", until_at=None, hidden=False, since=since)   # 대장 반영(D-366 ②) = P69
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
            assert run("") == [], "--since 없음 = 새벽 ① 기준 '이미 끝남'으로 바로 종료(지금 무인 동작)"
            passes = run("2026-10-13T14:00:00")
            assert passes and passes[0] >= D(2026, 10, 13, 15, 0), f"이번 실행 ① 완료(15:00) 뒤에 받기: {passes}"
        finally:
            os.chdir(old_cwd)
    ok("수동 전체실행 = 실행 시각 이후 ① 완료까지 대기 후 받기·무인 명령 불변")
