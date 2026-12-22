"""정산 런타임 검증 — p42_inbound ~ p50_verify_new_items (10개).

verify_settlement_runtime_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_settlement_runtime_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_runtime_common import D, ROOT, _fake_log, _patched, expect, ok  # noqa: E402

import sys
import tempfile
from datetime import date
from pathlib import Path


def p42_inbound():
    print("[P42] 로켓그로스 입고 내역(D-116 ③⑤) — 밀크런번호·상품별 요청/적치 수량 · 쪽 끝까지 · 필요한 칸만")
    from coupang_analytics import settlement_verify_collect as VC
    # 실측(벅스 2026-10-26): GET /tenants/rfm-inbound/data/inbound/search?pagingSize&pageIndex(0부터) → content[34]·pagination
    # {currentPage,totalPages,totalElements} · milkrunSeq = 밀크런 엑셀 '밀크런번호'(11322007 = 10/14) · 실제 입고 = stowedQty
    # (receivedQty 0) · shipmentId 는 19자리(JS 숫자 범위 밖 → 파이썬 json 그대로 정수).
    ship = {"shipmentId": 1113306920199917568, "milkrunSeq": "11322007", "shipmentType": "MILKRUN_PALLET",
            "createdAt": 1791000000000, "fcCode": "INC4", "updatedBy": "bux1004", "truckShipmentInfo": {"driver": "x"},
            "milkrunShipmentInfo": {"pickupDateYYYYMMDD": "20261014", "milkrunSeq": "11322007", "weight": 150},
            "latestShipmentStatus": {"statusId": "STOWED", "shipmentCancelled": False, "internalLifecycleStatus": "DONE",
                                     "updatedBy": "System"},
            "skuDetails": [{"receivedQty": 0, "stowedQty": 124, "plannedSku": {"vendorItemId": 95501572184, "requestedQty": 124,
                                                                             "cachedSkuName": "보냉백", "barcode": "88"}}]}
    seen: list = []

    def call(method, path, body):
        if path.startswith(VC.INBOUND):
            q = dict(x.split("=", 1) for x in path.split("?", 1)[1].split("&"))
            seen.append(q["pageIndex"])
            return {"content": [{**ship, "shipmentId": int(q["pageIndex"])}], "pagination": {"currentPage": int(q["pageIndex"]),
                                                                                            "totalPages": 2, "totalElements": 2}}
        return {}
    d = VC.collect(call, lambda url: None, D("2026-08-01"), D("2026-08-03"))
    ib = d["inbound"]
    assert seen == ["0", "1"] and [x["shipmentId"] for x in ib] == [0, 1], (seen, ib)
    assert ib[0] == {"shipmentId": 0, "milkrunSeq": "11322007", "shipmentType": "MILKRUN_PALLET", "createdAt": 1791000000000,
                     "fcCode": "INC4", "pickupDate": "20261014", "statusId": "STOWED", "cancelled": False,
                     "skus": [{"vendorItemId": 95501572184, "skuName": "보냉백", "requestedQty": 124, "receivedQty": 0,
                               "stowedQty": 124}]}, ib[0]
    ok("밀크런번호·픽업일·상태·상품(옵션ID·요청/입고/적치 수량)만 · 0쪽부터 끝까지")


def p43_collect_throttle_isolation():
    print("[P43] 운용 PC 설치 전 보완(D-120) — 광고비 하루 받는 달 수 상한·요청 사이 쉼 / 검증 새 항목 예상 못 한 오류 = 그 항목만 조회 실패")
    import tempfile
    from pathlib import Path
    from coupang_analytics import settlement_ads as AD
    from coupang_analytics import settlement_verify_collect as VC
    # ① 9개월 밀린 계정: 첫날 최근 2개월만·원격 요청마다 gap(쉼) 먼저
    log: list = []

    def call(method, path, body):
        log.append("call")
        q = body["query"]
        if "getDailySettlement" in q:
            return {"data": {"getDailySettlement": {"summary": {}, "items": []}}}
        if "getCampaignList" in q:
            return {"data": {"getCampaignList": []}}
        raise AssertionError(q)

    def get_bytes(url):
        log.append("get")
        return b"PK"
    with tempfile.TemporaryDirectory() as d:
        s = AD.collect(call, get_bytes, Path(d), "a-x", D("2026-01-01"), D("2026-10-26"), gap=lambda: log.append("gap"))
        assert s["캠페인 없음"] == ["202609", "202608"] and s["남은 달"] == 7, s                        # 9개월 중 최근 2개월
        assert log and all(log[i] == "gap" for i in range(0, len(log), 2)) and log.count("gap") == len(log) // 2, log
        log.clear()
        s = AD.collect(call, get_bytes, Path(d), "a-x", D("2026-01-01"), D("2026-10-27"), gap=lambda: log.append("gap"))
        assert s["캠페인 없음"] == ["202607", "202606"] and s["남은 달"] == 5, s                        # 다음 날 그다음 2개월
    # ② 새 항목(환급·입고·반품)에서 예상 못 한 오류(시간 초과·응답 모양) = 그 항목만 '조회 실패' · 차단(fatal)은 그대로 올라감
    from coupang_analytics import settlement_wing_api as API

    class Blocked(Exception):
        pass

    def call2(method, path, body):
        if path.startswith(VC.FAVORABLE):
            raise TimeoutError("시간 초과")
        if path.startswith(VC.INBOUND):
            return {"content": None, "pagination": "모양 다름"}      # AttributeError 유발
        if path.startswith(VC.RETURN_DELIVERY):
            raise KeyError("x")
        return {}
    dd = VC.collect(call2, lambda url: None, D("2026-09-01"), D("2026-10-03"), orders=["1"], fatal=(Blocked,))
    assert dd["favorable"] == {"202609": None, "202610": None} and dd["inbound"] is None and dd["returns"] == {"1": None}, dd
    assert sum(("우대수수료 환급" in x) + ("입고 내역" in x) + ("반품 조회" in x) for x in dd["조회 실패"]) == 4, dd["조회 실패"]
    assert dd["additional"] == {"202609": {}, "202610": {}}                                           # 다른 항목은 계속 조회

    def call3(method, path, body):
        if path.startswith(VC.FAVORABLE):
            raise Blocked("차단")
        return {}
    expect(Blocked, lambda: VC.collect(call3, lambda url: None, D("2026-09-01"), D("2026-10-03"), fatal=(Blocked,)),
           "차단은 삼키지 않음")
    expect(API.ApiBlocked, lambda: VC.collect(lambda m, p, b: (_ for _ in ()).throw(API.ApiBlocked("x"))
                                              if p.startswith(VC.FAVORABLE) else {}, lambda url: None,
                                              D("2026-09-01"), D("2026-10-03")), "기본 fatal = ApiBlocked")
    ok("광고 9개월 → 하루 최근 2개월·요청마다 쉼 / 환급·입고·반품 예상 밖 오류 = 그 항목만 조회 실패·차단은 중단")


def p44_adcenter_navigation():
    print("[P44] 광고센터 새 창 이동 중 evaluate(운용 PC 10-27 43계정 실패) — 최종 주소까지 기다리고 '실행 맥락 사라짐'은 쉬고 다시(상한)")
    from playwright.sync_api import Error as PwError
    from coupang_analytics import settlement_evidence_web as EW
    gone = "Page.evaluate: Execution context was destroyed, most likely because of a navigation"

    class Loc:
        def __init__(self, n=0):
            self.n, self.first = n, self

        def click(self):
            pass

        def count(self):
            return self.n

    class Page:                                      # 윙 '광고센터' → relay/wing/home → marketing/dashboard 로 한 번 더 이동
        def __init__(self, fails):
            self.fails, self.url, self.evals = fails, "https://advertising.coupang.com/relay/wing/home", []

        def wait_for_load_state(self, state="load", timeout=None):
            pass

        def wait_for_url(self, pred, timeout=None):
            assert not pred("https://advertising.coupang.com/relay/wing/home")
            self.url = "https://advertising.coupang.com/marketing/dashboard/sales"
            assert pred(self.url)

        def evaluate(self, js, arg=None):
            self.evals.append(js)
            if self.fails:
                self.fails -= 1
                raise PwError(gone)
            return None                              # 닫을 안내 창 없음

        def get_by_text(self, text, exact=False):
            return Loc(0)

    class Pop:
        def __init__(self, q):
            self.value = q

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    class B:
        def __init__(self, q):
            self.page = type("P", (), {"locator": lambda s, *a, **k: Loc()})()
            self.context = type("C", (), {"expect_page": lambda s, timeout=None: Pop(q)})()

    T = type("T", (), {"goto": staticmethod(lambda b, url, label: None), "log": staticmethod(lambda m: None)})
    sleep = EW.time.sleep
    EW.time.sleep = lambda s: None
    try:
        q = Page(fails=2)
        assert EW.open_adcenter(T, B(q), "벅스") is q
        assert q.evals == [EW._CLOSE_POPUP] * 3 and "marketing/dashboard" in q.url, (q.evals, q.url)  # 2번 사라짐 → 3번째 정상
        q = Page(fails=99)
        expect(PwError, lambda: EW.open_adcenter(T, B(q), "벅스"), "계속 사라지면 상한 뒤 오류")
        assert len(q.evals) == EW.NAV_RETRIES, len(q.evals)
        q = Page(fails=0)

        def other(js, arg=None):
            q.evals.append(js)
            raise PwError("Page.evaluate: TypeError: x is not a function")
        q.evaluate = other
        expect(PwError, lambda: EW.open_adcenter(T, B(q), "벅스"), "다른 오류는 다시 안 함")
        assert len(q.evals) == 1, q.evals
    finally:
        EW.time.sleep = sleep
    ok("relay → 최종 주소 기다림 · 이동 중 사라짐 = 쉬고 다시(상한 NAV_RETRIES) · 다른 오류는 바로 올림 · 동의·이동 버튼 안 누름(닫기 JS만)")


def p45_ad_report_csv():
    print("[P45] 큰 매출 성장 광고 보고서 = 쿠팡이 엑셀 대신 탭 구분 글자(text/csv)로 줌(운용 PC 11-03 꿈꾸는아재·디프픽 202604) — 엑셀로 바꿔 저장")
    import io
    import openpyxl
    import settlement_dl_fetch as FETCH
    from coupang_analytics import settlement_ads as AD
    from coupang_analytics import settlement_wing_api as API
    head = ["날짜", "캠페인 ID", "캠페인명", "광고집행 옵션ID", "키워드", "노출수", "광고비"]
    tsv = "\n".join("\t".join(f'"{x}"' for x in r) for r in [
        head, ["20260401", "105108858", "04-01 보냉백", "95501572184", "보냉백, 3중", "1,204", "12345"],
        ["20260402", "105108858", "2026", "95501572184", "", "7", "-20.5"]]).encode("utf-8")
    rows = list(openpyxl.load_workbook(io.BytesIO(AD.report_xlsx(tsv))).active.iter_rows(values_only=True))
    assert list(rows[0]) == head and len(rows) == 3, rows
    assert rows[1] == (20260401, 105108858, "04-01 보냉백", 95501572184, "보냉백, 3중", 1204, 12345), rows[1]
    assert rows[2][-1] == -20.5 and rows[2][4] is None, rows[2]                    # 금액 = 숫자(정산서가 숫자 칸만 읽음)
    assert AD.report_xlsx(b"PK-xlsx") == b"PK-xlsx"
    for bad in (b'"a"\t"b"\n"1"\t"2"', "오류 안내".encode("utf-8"), b"\xff\xfe\x00"):      # 다른 모양 = 조용히 저장 안 함
        try:
            AD.report_xlsx(bad)
            raise AssertionError(bad)
        except API.SiteChangedError:
            pass

    class R:
        status = 200
        headers = {"content-type": "text/csv; charset=utf-8"}

        def body(self):
            return tsv

    class B:
        class context:
            class request:
                @staticmethod
                def get(url, timeout):
                    return R()
    assert FETCH._get_bytes(B, "u", text_ok=True) == tsv
    try:
        FETCH._get_bytes(B, "u")                                                      # 밀크런·정산 원본은 그대로 엑셀만
        raise AssertionError("글자 응답을 받음")
    except API.SiteChangedError:
        pass
    # D-191: 받기 실패(실측 '500 text/html' = hide4u 윙 부가세 상세 8달 · 3회차 연속 · D-193) = 원인 판정 근거를 남김 —
    #   오류 화면 제목·본문 글자 · 받은 주소(호스트·경로만, 물음표 뒤 값 없음) · 목록 줄 상태·생성 시각
    page = ("<!DOCTYPE html>\n<html lang=\"ko\"><head><meta charset=\"utf-8\"><title>WING - 오류</title>"
            "<style>.x{color:red}</style><script>var t='secret';</script></head><body><div class=\"err\">"
            "요청하신 파일을 찾을 수 없습니다.&nbsp;잠시 후 다시 시도해 주세요.</div></body></html>").encode("utf-8")

    class R500:
        status = 500
        headers = {"content-type": "text/html;charset=UTF-8"}

        def body(self):
            return page

    class B500:
        class context:
            class request:
                @staticmethod
                def get(url, timeout):
                    return R500()
    try:
        FETCH._get_bytes(B500, "https://wing.coupang.com/tenants/x/download/123?token=SECRET&e=1")
        raise AssertionError("500 을 받음")
    except API.SiteChangedError as exc:
        m = str(exc)
        assert "500" in m and "WING - 오류" in m and "요청하신 파일을 찾을 수 없습니다. 잠시 후" in m, m
        assert "wing.coupang.com/tenants/x/download/123" in m and "SECRET" not in m and "secret" not in m, m
    from datetime import datetime
    from coupang_analytics import settlement_jobs as SJ
    row5 = SJ.DownloadRow("윙", datetime(2026, 11, 9, 8, 6), "FINISHED", "윙부가세상세", handle="https://h/p?token=SECRET")
    j5 = SJ.Job("A", "윙", SJ.DOC_KIND, "윙부가세상세", "2026-07-01", "2026-07-31", "2026-07-31")
    old_get = FETCH._get_bytes
    try:
        FETCH._get_bytes = lambda b, url, text_ok=False: (_ for _ in ()).throw(API.SiteChangedError("파일 받기 실패: 500"))
        FETCH._fetch_one(None, j5, row5, "A")
        raise AssertionError("실패를 넘김")
    except API.SiteChangedError as exc:
        assert "목록 줄 상태 FINISHED" in str(exc) and "11-09 08:06" in str(exc) and "SECRET" not in str(exc), exc
    finally:
        FETCH._get_bytes = old_get
    rep = {"id": "7", "startDate": 20260401, "endDate": 20260430, "dateGroup": "daily", "granularity": "keyword",
           "campaignCount": 1, "status": "completed"}

    def call(method, path, body):
        q = body["query"]
        if "getDailySettlement" in q:
            return {"data": {"getDailySettlement": {"summary": {}, "items": []}}}
        if "getCampaignList" in q:
            return {"data": {"getCampaignList": [{"id": "105108858", "name": "c"}]}}
        return {"data": {"reportList": {"reports": [rep]}}}
    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        s = AD.collect(call, lambda url: b"PK-milk", folder, "꿈꾸는아재-t", date(2026, 4, 1), date(2026, 5, 4),
                       get_report=lambda url: tsv)
        assert s["받음"] == ["202604"], s
        saved = folder / "꿈꾸는아재-t_매출성장광고_202604.xlsx"
        assert saved.read_bytes()[:2] == b"PK" and (folder / "꿈꾸는아재-t_밀크런_202604.xlsx").read_bytes() == b"PK-milk"
        assert sorted(f.name for f in s["파일"]) == sorted(["꿈꾸는아재-t_밀크런_202604.xlsx", "꿈꾸는아재-t_광고정산_202604.json",
                                                         saved.name, "꿈꾸는아재-t_광고정산진행_202605.json"]), s["파일"]
        # D-168 받은 파일 = 이번에 쓴 3개 + 끝나지 않은 5월 일별(T-78 S2)
    ok("글자 보고서 → 엑셀(금액 숫자·따옴표·콤마) · 다른 모양 = 저장 안 하고 오류 · 밀크런·정산 원본은 엑셀만 · 받은 달 다시 안 받음")


def p54_result_summary():
    print("[P54] [실행 결과 종합](D-168) — 판정·전체 계정·비밀번호 오류·사람 조치·오류 현황·받은 파일 전부·남은 소급")
    from datetime import datetime
    from coupang_analytics import settlement_runlog as RLG
    with tempfile.TemporaryDirectory() as tmp:
        lg = RLG.RunLog(tmp, now=datetime(2026, 11, 8, 18, 0, 0), echo=lambda m: None)
        lg.accounts = ["A-1", "B-2", "C-3", "D-4", "E-5"]
        f1 = Path(tmp) / "파일" / "A-1_윙_주정산.xlsx"
        lg.record("A-1", "로그인", RLG.OK, "success: 로그인 완료")
        lg.saved("A-1", f1, "정산 파일")
        lg.record("A-1", "받기", RLG.OK, "A-1_윙_주정산.xlsx", channel="윙", settle_date="2026-11-10")
        lg.remaining("A-1", "판매분석", 120, "일")
        lg.remaining("A-1", "월자료", 6, "달")
        lg.record("B-2", "로그인", RLG.FAIL, "비밀번호 오류·잠금 의심 — 재시도 안 함 (b2)")
        lg.record("B-2", "계정", RLG.SKIP, "비밀번호 오류(재시도 안 함)")
        lg.record("C-3", "로그인", RLG.FAIL, "otp: 2차 인증(인증번호) 입력칸 — 열린 창에 휴대폰 인증번호를 직접 입력하세요")
        lg.record("D-4", "받기", RLG.FAIL, "파일 받기 실패", channel="윙", settle_date="2026-11-10")
        lg.record("D-4", "받기", RLG.OK, "다시 받음", channel="윙", settle_date="2026-11-10")      # 같은 일 = 풀림
        lg.record("E-5", "조회", RLG.WAIT, "확인 필요 — 받기 방법 미확인 정산주기 1", channel="윙")
        lg.remaining("E-5", "판매분석", 30, "일")
        lg.remaining("B-2", "판매분석", 355, "일")                                  # D-469 비밀번호 오류 계정 몫 = 따로 줄
        lg.remaining("B-2", "광고", 13, "달")
        b = RLG.result_block(lg, pending=3)
        assert "비밀번호 오류로 못 받는 소급(비밀번호 고치면 받음): 판매분석 355일(1계정) · 광고 13달(1계정)" in b, b
        assert b[-1].endswith("남은 소급 판매분석 150일(2계정) · 월자료 6달(1계정) · 쿠팡 파일 생성·요청 대기 3건"
                              " · 비밀번호 오류 몫 판매분석 355일(1계정) · 광고 13달(1계정)"), b[-1]
        j = " | ".join(b)
        assert b[0] == "===== [실행 결과 종합] =====" and b[1] == "판정: 일부 실패 --> 확인 필요", b[:2]
        assert "전체 작업 계정: 5개 — A-1, B-2, C-3, D-4, E-5" in b
        assert any(x.startswith("비밀번호 오류로 수집 안 된 계정: 1개 — B-2 (") and "24시간" in x for x in b), j
        assert "사람 조치 필요: 1개" in b and any(x.startswith("  - C-3: otp: 2차 인증") for x in b), j
        assert "오류 현황(실패·차단, 뒤에 풀린 것 제외): 2건" in b and "  - 로그인 실패 2건: B-2, C-3" in b, j   # D-4 = 뒤에 풀림
        assert "D-4" not in j.split("오류 현황")[1].split("대기·확인 필요")[0]
        assert "남은 소급: 판매분석 150일(2계정) · 월자료 6달(1계정) · 쿠팡 파일 생성·요청 대기 3건" in b, j
        assert "이번 실행에서 받은 파일: 1개" in b and f"  - A-1: {f1.resolve()} (정산 파일)" in b, j   # 드라이브부터 전체 경로
        assert b[-1].startswith("==> 일부 실패 --> 확인 필요 · 계정 5 · 비밀번호 오류 1 · 사람 조치 1 · 오류 2 · 받은 파일 1"), b[-1]
        lg.summary(pending=3)                                                        # 실행 로그 끝에 그대로 남음
        txt = lg.text.read_text(encoding="utf-8")
        assert "[실행 결과 종합]" in txt and "==> 일부 실패 --> 확인 필요" in txt.splitlines()[-1]
        # 정상 완료 · 남은 소급 0 = '없음' · 소급 기록 자체가 없으면 '확인 못 함'
        ok_lg = RLG.RunLog(tmp, now=datetime(2026, 11, 8, 19), echo=lambda m: None)
        ok_lg.record("A-1", "로그인", RLG.OK, "success")
        assert RLG.result_block(ok_lg)[1] == "판정: 정상 완료" and "남은 소급: 확인 못 함(소급 단계를 돌지 않음)" in RLG.result_block(ok_lg)
        ok_lg.remaining("A-1", "판매분석", 0, "일")
        assert "남은 소급: 없음" in RLG.result_block(ok_lg) and "전체 작업 계정: 1개 — A-1" in RLG.result_block(ok_lg)
        # 연속 실패 중단 = '중단' → 다음 바퀴가 다시 돌면 (전체) 중단은 풀리지만 계정 단위 차단은 남음(소급 정상 줄이 가리지 않음)
        p1 = RLG.RunLog(tmp, now=datetime(2026, 11, 8, 20), echo=lambda m: None)
        p1.accounts = ["A-1", "C-3"]
        p1.record("C-3", "로그인", RLG.FAIL, "otp: 2단계 인증")
        p1.record("A-1", "계정", RLG.BLOCK, "BlockDetected: 차단 화면")
        p1.record("(전체)", "중단", RLG.BLOCK, "연속 2계정 실패/차단 — 전체 중단")
        p1.remaining("A-1", "판매분석", 40, "일")
        assert RLG.result_block(p1)[1] == "판정: 연속 실패 --> 중단"                          # 원인 --> 결과(소유자 11-08)
        p2 = RLG.RunLog(tmp, now=datetime(2026, 11, 8, 21), echo=lambda m: None)
        p2.accounts = ["A-1", "C-3"]
        p2.record("C-3", "로그인", RLG.OK, "success")                                # 사람이 인증 → 뒤 바퀴 성공 = 사람 조치에서 빠짐
        p2.record("A-1", "로그인", RLG.OK, "success")
        p2.record("A-1", "소급", RLG.OK, "판매분석 40일")
        p2.saved("A-1", Path(tmp) / "판매분석_일별" / "a1.json", "판매분석 일별 40일 추가")
        p2.remaining("A-1", "판매분석", 0, "일")
        cyc = RLG.Totals()
        cyc.add(p1)
        cyc.add(p2)
        c = RLG.result_block(cyc, note="회차 종료 시각", title="실행 결과 종합 — 이번 회차 2바퀴")
        assert c[0] == "===== [실행 결과 종합 — 이번 회차 2바퀴] =====" and c[1] == "판정: 일부 실패 --> 확인 필요 — 회차 종료 시각", c[:2]
        assert "사람 조치 필요: 0개" in c and "  - 계정 차단 1건: A-1" in c and "전체 작업 계정: 2개 — A-1, C-3" in c, c
        assert "남은 소급: 없음" in c and "이번 실행에서 받은 파일: 1개" in c                    # 남은 수 = 마지막 바퀴 값
        assert RLG.result_block(cyc, stopped=True)[1] == "판정: 진전 없음 --> 중단"               # watch 진전 없음 종료(giveup)
        # 회차 끝(watch) — 마지막 실행 로그 끝에 회차 합계 블록 · 상태 카드에 한 줄 요약
        import settlement_dl_core as CORE
        import settlement_dl_rounds as ROUND
        import settlement_dl_watch as WATCH
        last = RLG.RunLog(tmp, now=datetime(2026, 11, 9, 17, 55), echo=lambda m: None)
        _patched([(ROUND, "CYCLE", cyc), (CORE, "LOG", last), (ROUND, "_pending_jobs", lambda: 2)],
                 lambda: WATCH._cycle_close("종료", "회차 종료 시각"))
        tail = last.text.read_text(encoding="utf-8")
        assert "[실행 결과 종합 — 이번 회차 2바퀴]" in tail and "쿠팡 파일 생성·요청 대기 2건" in tail, tail
        card = last.status.read_text(encoding="utf-8")
        assert "상태: 종료" in card and "결과 종합: 일부 실패 --> 확인 필요 · 계정 2" in card, card
    ok("판정(정상 완료·일부 실패 --> 확인 필요·연속 실패/진전 없음 --> 중단) · 계정 이름 전부 · 비밀번호 오류/사람 조치 분리(마지막 로그인 기준) · "
       "같은 일 재성공은 풀림·계정 단위 실패는 남음 · 받은 파일 전체 경로 · 남은 소급 합계·계정 수·대기 건 · 회차 합계")


def p46_verify_keep_previous():
    print("[P46] 검증 자료 조회 실패한 항목·달 = 지난 값 유지·받은 날 기록(D-161 — 매일 통째로 다시 써서 hide4u 1~4월 소실)")
    import json
    from types import SimpleNamespace
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_dl_accounts as ACCTS
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE
    from coupang_analytics import settlement_verify_collect as VC
    old = {"수집일": "2026-11-04", "기간": ["2026-01-01", "2026-11-03"], "조회 실패": [],
           "purchase": {"202601": {"purchaseReports": [{"revenueAmount": 100}]}, "202602": {"v": 2}},
           "wallet": [{"amount": 1}], "wallet_balance": 5, "rg_vat": {"a": 1, "b": 2},
           "pending": {"전체": {"totalRecordCount": 3}}, "returns": {"9": []}}
    new = {"수집일": "2026-11-05", "기간": ["2026-01-01", "2026-11-04"], "조회 실패": ["매출내역 202601: ServerBusy: x"],
           "purchase": {"202601": None, "202602": {"v": 3}, "202603": None},
           "wallet": None, "wallet_balance": 6, "rg_vat": {"a": 9}, "pending": {"전체": None}}
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "A.json"
        p.write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
        _patched([(CORE, "VERIFY", Path(tmp)), (CORE, "LOG", _fake_log(record=lambda *a, **k: None)),
                  (ACCTS, "name_of", lambda a: "A"), (COLL, "_wing_files", lambda n: []),
                  (VC, "collect", lambda *a, **k: json.loads(json.dumps(new)))],
                 lambda: COLL.collect_verify(None, None, SimpleNamespace(start=D("2026-01-01"))))
        got = json.loads(p.read_text(encoding="utf-8"))
    assert got["purchase"]["202601"] == old["purchase"]["202601"], "조회 실패한 달은 지난 값 그대로(재현: None 으로 덮어씀)"
    assert got["purchase"]["202602"] == {"v": 3} and got["purchase"]["202603"] is None, "새로 받은 달 = 새 값 · 지난 값 없는 달 = 그대로 실패"
    assert got["wallet"] == [{"amount": 1}] and got["wallet_balance"] == 6 and got["pending"]["전체"] == {"totalRecordCount": 3}
    assert got["rg_vat"] == {"a": 9}, "받은 응답은 지난 응답과 섞지 않음"
    assert got["지난 값"] == {"purchase/202601": "2026-11-04", "wallet": "2026-11-04", "pending/전체": "2026-11-04"}, got["지난 값"]
    assert got["조회 실패"] == new["조회 실패"] and got["수집일"] == "2026-11-05" and got["returns"] == {"9": []}
    again = VC.keep_previous({**new, "수집일": "2026-11-06", "purchase": {"202601": None, "202602": None}}, got)
    assert again["지난 값"]["purchase/202601"] == "2026-11-04" and again["지난 값"]["purchase/202602"] == "2026-11-05", again["지난 값"]
    fixed = VC.keep_previous({**new, "purchase": {"202601": {"v": 1}}, "wallet": [], "pending": {"전체": {}}}, got)
    assert fixed["지난 값"] == {} and fixed["purchase"]["202601"] == {"v": 1} and fixed["wallet"] == [], "다시 받으면 지난 값 표시 없음"
    assert VC.keep_previous(new, {})["지난 값"] == {}
    ok("실패한 달·항목 = 지난 값 유지(받은 날 이어서 기록) · 받은 값은 새 값 · 응답 안 섞음 · 다시 받으면 표시 지움")


def p47_settle_sales_coupons():
    print("[P47] 정산 실행에 판매분석 소급(2026-01-01부터·정산 계정 전부)·윙 쿠폰 수집 — 표시·① 판매수집은 4/1 그대로(D-161 ①②)")
    import json
    import os
    from datetime import timedelta
    from types import SimpleNamespace
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_dl_accounts as ACCTS
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE
    import settlement_dl_session as SESS
    from coupang_analytics import collector, wing_coupons
    from coupang_analytics import pipeline_sales as PS
    from coupang_analytics import sales_history as SH
    from coupang_analytics import sales_summary as SS
    assert SS.FIRST_DAY == D("2026-04-01") and SS.COLLECT_FROM == D("2026-01-01"), "표시 시작 4/1 · 수집 시작 1/1"
    assert SS.plan_backfill({}, D("2026-01-02"), first=SS.COLLECT_FROM) == ["2026-01-02", "2026-01-01"]
    assert SS.plan_backfill({}, D("2026-01-02")) == [], "기본(① 판매수집) = 4/1 전은 안 함"
    y = date.today() - timedelta(days=1)
    have = {(SS.FIRST_DAY + timedelta(days=i)).isoformat(): {"수집": "2000-01-01T00:00:00", "합계": {}, "옵션": {}}
            for i in range((y - SS.FIRST_DAY).days + 1)}                    # ① 이 4/1~어제 다 받은 관리대장 계정
    fetched, coupons, recs = [], [], []

    def fetch(page, f, t, log=None):
        fetched.append((f, t))
        return {}
    old_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            d = Path("output") / "판매분석_일별"
            d.mkdir(parents=True)
            (d / "acc1.json").write_text(json.dumps(have), encoding="utf-8")
            patches = [(collector, "fetch_sales_details", fetch), (PS.time, "sleep", lambda s: None),
                       (wing_coupons, "record_day", lambda page, aid, out, log, gap=(0, 0): coupons.append((aid, out))),
                       (SESS, "goto", lambda b, url, who: None), (ACCTS, "name_of", lambda a: "홍길동-가나-acc1"),
                       (CORE, "LOG", _fake_log(record=lambda *a, **k: recs.append(a)))]
            _patched(patches, lambda: PS._record_sales_backfill(object(), "acc1", "output", lambda m: None))
            assert fetched == [], "① 판매수집 소급은 4/1 기준 그대로(1~3월 안 부름)"
            _patched(patches, lambda: COLL.collect_sales(SimpleNamespace(account_id="acc1"), SimpleNamespace(page=object()),
                                                       SimpleNamespace(start=D("2026-01-01"))))
            first = SS.FIRST_DAY.isoformat()                 # 하루짜리 기간(어제가 월요일 = 이번 주 · 1일 = 이번 달)과 구분 — 소급 = 4/1 전 날
            days = [f for f, t in fetched if f == t and f < first]
            periods = [(f, t) for f, t in fetched if not (f == t and f < first)]
            # D-167: 1/1 이 아직 없는 계정 = 한시 150일 → 1~3월 90일 한 번에(최근부터)
            assert days[0] == "2026-03-31" and len(days) == 90 and days[-1] == "2026-01-01", (len(days), days[:3])
            assert ("2026-01-01", "2026-01-31") in periods and ("2026-03-01", "2026-03-31") in periods, periods
            assert coupons == [("acc1", "output")], coupons
            assert any(r[1] == "판매분석·쿠폰" for r in recs), recs
            assert "2026-01-31" in SH.load_account("output", "acc1"), "1~3월 일별 저장(계정 × 달 파일 D-243 ③ 경로 변경만)"
        finally:
            os.chdir(old_cwd)
    ok("정산 실행 = 1/1부터 빠진 날(1/1 받기 전 150일 D-167·최근부터)·1~3월 월 합계·쿠폰(계정ID) · ① 판매수집은 4/1 그대로")


def p48_ads_from_december():
    print("[P48] 광고·밀크런 = 2025-11분부터(D-166 — D-161 ④ 2025-12 에서 앞당김) · 하루 계정당 2개월 상한 그대로(D-120)")
    from types import SimpleNamespace
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_dl_accounts as ACCTS
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE
    from coupang_analytics import settlement_ads as AD
    seen = []

    def fake(call, get_bytes, folder, acct, start, today, **k):
        seen.append(start)
        return {"받을 것": [], "요청": [], "기다림": [], "받음": [], "캠페인 없음": [], "남은 달": 0}
    _patched([(AD, "collect", fake), (ACCTS, "name_of", lambda a: "A"), (CORE, "LOG", _fake_log(record=lambda *a, **k: None))],
             lambda: COLL.collect_ads(None, None, SimpleNamespace(start=D("2026-01-01"))))
    assert AD.FROM == D("2025-11-01") and seen == [D("2025-11-01")], seen
    assert AD.due_months(AD.FROM, D("2026-01-05"))[0][0] == "202511" and AD.MAX_MONTHS == 2
    ok("광고센터·밀크런 받는 시작 = 2025-11(D-166) · 상한 2개월 유지")


def p49_rg_missing_costs():
    print("[P49] 로켓그로스 빠진 비용 리포트를 매일 정산 계획에 — 정산 줄 없는 주 물류비·조회에 없는 지급 줄(0원 줄) · 원인 확인용 응답 원문 하루 1번(D-164)")
    import gzip
    import json
    import os
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_dl_core as CORE
    import settlement_dl_fetch as FETCH
    import settlement_dl_session as SESS
    from coupang_analytics import settlement_jobs as SJ
    from coupang_analytics import settlement_store as STORE
    from coupang_analytics import settlement_wing_api as API
    cfs = [{"settlementPeriodStartDate": "2026-01-25T15:00:00Z", "settlementPeriodEndDate": "2026-01-31T15:00:00Z",
            "lastSettlementUnpaidCfsDeductionAmount": 13200.0}]
    w1 = {"settlementDate": "2026-03-04T15:00:00.000Z", "settlementPeriodStartDate": "2026-02-01T15:00:00.000Z",
          "settlementPeriodEndDate": "2026-02-07T15:00:00.000Z", "settlementRatio": 70, "settlementCycle": "WEEKLY",
          "settlementGroupKey": "A0001-2026-02-02-2026-02-08", "finalSettlementAmount": 1000,
          "settlementStatusReportDetail": {"totalStorageFeeDeductionAmount": 100, "cfsDeductionDetails": cfs}}
    zero = {"정산일": "2026-03-12", "기간 시작": "2026-02-09", "기간 끝": "2026-02-15", "지급비율": 70, "최종지급액": 0,
            "totalVreturnShippingFeeDeductionAmount": 5500}                # 지급 내역엔 있는데 정산현황 조회 일정에 없는 줄(*2)
    plain0 = {**zero, "정산일": "2026-03-19", "기간 시작": "2026-02-16", "기간 끝": "2026-02-22",
              "totalVreturnShippingFeeDeductionAmount": 0}                 # 비용도 없는 0원 줄 = 받을 것 없음
    # 순수 규칙
    miss = API.missing_week_events([w1], "A", D("2025-11-01"))
    assert [(e.kind, e.ref, str(e.settle_date), e.reports) for e in miss] == [
        (SJ.MISSING_KIND, "A0001-2026-01-26-2026-02-01", "2026-03-05", API.CFS_KINDS)], miss
    assert API.missing_week_events([w1], "A", D("2026-02-01")) == [], "조회 시작 전 주는 정산 줄을 못 봤을 수 있어 만들지 않음"
    have = API.rg_events({"settlementStatusReports": [w1]}, "A")
    extra = API.unlisted_row_events([zero, plain0, API.amount_rows({"settlementStatusReports": [w1]}, "로켓그로스")[0]],
                                    have, [w1], "A")
    assert [(e.kind, e.ref, str(e.settle_date), e.reports) for e in extra] == [
        ("주정산", "A0001-2026-02-09-2026-02-15", "2026-03-12", ("반출 배송 서비스비",))], extra
    assert API.unlisted_row_events([zero], [], [w1, {**w1, "settlementGroupKey": "B9-2026-02-02-2026-02-08"}], "A") == [], \
        "업체코드가 하나로 정해지지 않으면 요청 키를 만들지 않음(추측 금지)"
    jobs: list = []
    SJ.plan_requests(have + miss + extra, jobs, today=D("2026-04-01"), now=CORE.datetime(2026, 4, 1, 9), per_account_cap=50)
    by = {(j.kind, j.report) for j in jobs}
    assert {r for k, r in by if k == SJ.MISSING_KIND} == {"부가서비스비", "입출고/배송비", "보관비", "반품 회수/재입고 비용", "반출비",
                                                          "반출 배송 서비스비"}, by   # D-413 — 물류비 6종(판매수수료는 안 받음)
    assert ("주정산", "반출 배송 서비스비") in by and ("주정산", "판매수수료") in by and ("주정산", "보관비") in by, by
    j = next(j for j in jobs if j.kind == SJ.MISSING_KIND)
    assert API.rg_request_body(j, 1)["settlementGroupKeys"] == ["A0001-2026-01-26-2026-02-01"]
    # 정산 일정 조회에 붙임 + 응답 원문 하루 1번
    old_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            STORE.AMOUNTS.mkdir(parents=True)
            (STORE.AMOUNTS / "A_로켓그로스.json").write_text(json.dumps([zero], ensure_ascii=False), encoding="utf-8")

            def api(b, name, m, path, body):
                return {"settlementStatusReports": [w1] if body["endDate"].startswith("2026-03-31") else []}
            ahead = [(D("2026-04-01"), D("2026-04-30"), {"settlementStatusReports": []})]
            run = lambda: FETCH.read_events(None, "A", D("2026-01-01"), D("2026-03-31"), amounts_from=D("2026-01-01"))  # noqa: E731
            patches = [(SESS, "goto", lambda *a: None), (SESS, "api", api), (FETCH, "_read_forecast", lambda *a: ahead),
                       (SESS.time, "sleep", lambda s: None), (CORE, "LOG", _fake_log(record=lambda *a, **k: None)),
                       (CORE, "CHANNELS", ()), (FETCH, "_SOURCES", FETCH._SOURCES[1:])]
            evs = _patched(patches, run)
            assert sorted((e.kind, e.ref) for e in evs) == sorted([
                ("주정산", "A0001-2026-02-02-2026-02-08"), (SJ.MISSING_KIND, "A0001-2026-01-26-2026-02-01"),
                ("주정산", "A0001-2026-02-09-2026-02-15")]), evs
            raw_dir = STORE.BASE / FETCH.RG_RAW_DIRNAME / "A"
            files = sorted(raw_dir.glob("*.json.gz"))
            assert len(files) == 1, files
            rec = json.loads(gzip.open(files[0], "rt", encoding="utf-8").read())
            assert [x["기간"] for x in rec["조회"]] == [["2026-01-01", "2026-01-31"], ["2026-02-01", "2026-02-28"],
                                                     ["2026-03-01", "2026-03-31"]] and len(rec["예정"]) == 1, rec.keys()
            _patched(patches, run)
            assert len(sorted(raw_dir.glob("*.json.gz"))) == 1, "같은 날 다시 조회해도 원문은 하루 1번"
        finally:
            os.chdir(old_cwd)
    ok("정산 줄 없는 주 = 물류비 5종만(판매수수료 없음)·조회에 없는 지급 줄 = 그 주 일정·업체코드 모르면 안 만듦 · 원문 하루 1번")


def p50_verify_new_items():
    print("[P50] 검증 원자료 새 항목(D-169 N9·D-171 N12·N13) — 빠른정산 이용 여부·프로모션 추가 수수료·리뷰 이벤트 캠페인 · 실패 = 그 항목만")
    from coupang_analytics import settlement_verify_collect as VC
    # 실측(gyi0101 2026-11-08 라이브·조회만): available-services → {result, displayMessage, content:{availableServices:[…]}} ·
    # promotion-fee → {participated:false, eventStartedAt, eventEndedAt, exitedAt, extraFeeRatio:7} · campaigns?startDate&endDate
    # (한국 0시 = 전날 15시 UTC ISO)&pageSize(100 허용) → {vendorId, count, hasMore, campaigns[], statusCounts{…}} · 다른 화면에서 불러도 200.
    seen: list = []
    promo = {"participated": False, "eventStartedAt": None, "eventEndedAt": None, "exitedAt": None, "extraFeeRatio": 7}
    sc = {"ACTIVE": 0, "COMPLETED": 1}

    def call(method, path, body, more=False):
        if path == VC.FAST_SETTLEMENT:
            return {"result": "SUCCESS", "displayMessage": "", "content": {"availableServices": ["FAST_SETTLEMENT", "FACTORING"]}}
        if path == VC.PROMOTION_FEE:
            return dict(promo)
        if path.startswith(VC.REVIEW_CAMPAIGNS):
            seen.append(path)
            return {"vendorId": "A00434040", "count": 1, "hasMore": more, "campaigns": [{"campaignId": 7}], "statusCounts": sc}
        return {}
    d = VC.collect(call, lambda url: None, D("2026-01-01"), D("2026-11-08"))
    assert d["fast_settlement"] == ["FAST_SETTLEMENT", "FACTORING"], d["fast_settlement"]
    assert d["promotion_fee"] == promo, d["promotion_fee"]
    assert d["review_campaigns"] == {"count": 1, "hasMore": False, "campaigns": [{"campaignId": 7}], "statusCounts": sc},         "업체코드 칸은 저장 안 함(파일 이름이 계정)"
    assert seen == [f"{VC.REVIEW_CAMPAIGNS}?startDate=2025-12-31T15:00:00.000Z&endDate=2026-11-07T14:59:59.999Z&pageSize=100"], seen
    assert not d["조회 실패"], d["조회 실패"]
    # 더 있음(hasMore) = 다 못 받음 → 받은 것은 저장하되 '조회 실패'에 남김(오류 정의 — 에러 없음 ≠ 다 받음)
    d2 = VC.collect(lambda m, p, b: call(m, p, b, more=True), lambda url: None, D("2026-01-01"), D("2026-11-08"))
    assert d2["review_campaigns"]["hasMore"] is True and any("리뷰 이벤트 캠페인" in x and "더 있음" in x for x in d2["조회 실패"]), d2
    # 예상 못 한 오류(응답 모양) = 그 항목만 실패 · 다음 날 지난 값 유지(D-161)
    d3 = VC.collect(lambda m, p, b: {"content": None} if p == VC.FAST_SETTLEMENT else call(m, p, b), lambda url: None,
                    D("2026-01-01"), D("2026-11-08"))
    assert d3["fast_settlement"] is None and any("빠른정산" in x for x in d3["조회 실패"]), d3["조회 실패"]
    assert VC.keep_previous(d3, d)["fast_settlement"] == ["FAST_SETTLEMENT", "FACTORING"]
    ok("빠른정산 이용 서비스 목록·프로모션 수수료 응답 그대로·리뷰 캠페인(1/1~어제·100개)·더 있음/모양 오류 = 그 항목만 실패")
