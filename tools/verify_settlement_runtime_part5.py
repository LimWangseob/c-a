"""정산 런타임 검증 — p51_regular_then_backfill ~ p53_vat_detail_requests (5개).

verify_settlement_runtime_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_settlement_runtime_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_runtime_common import D, ROOT, _fake_log, _patched, expect, ok  # noqa: E402

import sys
import tempfile
from datetime import date
from pathlib import Path


def p51_regular_then_backfill():
    print("[P51] 정산 실행 = 정기(전 계정) → 소급(전 계정 다시) 두 단계(D-170) · 판매분석 소급 = 회차 기준 150일 → 1/1 받으면 60일(D-167)")
    from types import SimpleNamespace
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_download as TD
    import settlement_dl_accounts as ACCTS
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE
    import settlement_dl_fetch as FETCH
    import settlement_dl_rounds as ROUND
    import settlement_dl_session as SESS
    import settlement_dl_stats as STATS
    from coupang_analytics import sales_summary as SS
    # ① 상한: 1/1 이 없으면 150(한시) · 1/1 까지 받았으면 60(자동 복귀 — 사람이 되돌릴 필요 없음)
    assert SS.SETTLE_BACKFILL_LIMIT == 150 and SS.BACKFILL_PER_DAY == 60
    assert SS.settle_limit({}, SS.COLLECT_FROM) == 150
    assert SS.settle_limit({"2026-01-01": {"수집": "x"}}, SS.COLLECT_FROM) == 60
    # ② 회차 기준(18:00~17:55): 이번 회차 시작 뒤 받은 날만 상한에서 뺀다 — 자정을 넘어도 한 회차는 한 번만 셈
    have = {f"2026-10-{i:02d}": {"수집": "2026-11-08T19:00:00"} for i in range(1, 21)}          # 회차 시작 뒤(전날 밤) 20일
    have.update({f"2026-09-{i:02d}": {"수집": "2026-11-09T01:00:00"} for i in range(1, 11)})    # 자정 넘어 10일
    have.update({f"2026-08-{i:02d}": {"수집": "2026-11-08T10:00:00"} for i in range(1, 6)})     # 회차 전(그날 오전 ①) 5일
    plan = SS.plan_backfill(have, D("2026-11-08"), today=D("2026-11-09"), first=SS.COLLECT_FROM, limit=150,
                            since="2026-11-08T18:00:00")
    assert len(plan) == 150 - 30 and plan[0] == "2026-11-08", (len(plan), plan[:2])
    assert len(SS.plan_backfill(have, D("2026-11-08"), today=D("2026-11-09"), first=SS.COLLECT_FROM, limit=150)) == 140,         "since 없으면 지금처럼 '오늘 날짜' 기준(① 판매수집 그대로)"
    # ③ 정기 단계엔 판매분석 소급이 없고, 소급 단계가 받는다 · 소급에서 한 일은 '소급' 줄로 남아 다음 바퀴 판단에 셈
    calls: list = []
    recs: list = []
    fake_log = SimpleNamespace(record=lambda *a, **k: recs.append(a), rows=[], line=lambda m: None)   # line = [메모리] 줄(D-346)
    patches = [(FETCH, "cmd_request", lambda *a: calls.append("요청")), (FETCH, "cmd_download", lambda *a: calls.append("받기")),
               (COLL, "collect_verify", lambda *a: calls.append("검증")), (COLL, "collect_ads", lambda *a: calls.append("광고")),
               (COLL, "collect_sales", lambda *a: (calls.append("판매"), 37)[1]),
               (COLL, "collect_docs", lambda *a: (calls.append("월자료"), 2)[1]), (SESS.time, "sleep", lambda s: None),
               (COLL, "request_docs", lambda *a: (calls.append("월자료 요청"), 3)[1]),
               (ACCTS, "name_of", lambda a: "A"), (CORE, "LOG", fake_log)]
    args = SimpleNamespace(dry_run=False, until="", start=D("2026-01-01"))
    _patched(patches, lambda: COLL.cmd_run(None, None, args, []))
    assert calls == ["요청", "받기", "검증", "광고"], calls
    calls.clear()
    _patched(patches, lambda: COLL.cmd_backfill(None, None, args, []))
    assert calls == ["판매", "월자료", "월자료 요청"] and recs and recs[-1][1] == "소급"         and "판매분석 37일 · 월자료 2개 · 월자료 요청 3건" in recs[-1][3], (calls, recs)
    fake_log.rows = [{"단계": "소급", "결과": TD.RL.OK}, {"단계": "받기", "결과": TD.RL.OK}, {"단계": "검증", "결과": TD.RL.OK}]
    assert ROUND._sweep_work_count(fake_log) == 2, "요청·받기·소급만 '한 일'"
    recs.clear()
    _patched([(COLL, "collect_sales", lambda *a: 0), (COLL, "collect_docs", lambda *a: 0), (ACCTS, "name_of", lambda a: "A"),
              (COLL, "request_docs", lambda *a: 0),
              (CORE, "LOG", fake_log)],
             lambda: COLL.cmd_backfill(None, None, args, []))
    assert not recs, "받은 게 없으면 '소급' 줄 없음(다 받았거나 이번 회차 상한 다 씀 → 완료로 끝남)"
    # ④ 한 바퀴 = 전 계정 정기 → 전 계정 소급 · 정기가 중단(연속 실패)이면 소급 안 함
    order: list = []

    class FakeLog:
        run_id, rows, files, left, accounts = "t", [], [], {}, []

        def __init__(self, base):
            pass

        def heartbeat(self, *a):
            pass

        def summary(self, **k):
            pass

        def line(self, m):
            pass
    for rc_regular, want in ((0, ["cmd_run", "cmd_backfill"]), (1, ["cmd_run"])):
        order.clear()
        pat = [(TD.RL, "RunLog", FakeLog), (ACCTS, "load_accounts", lambda only: ["a", "b"]), (STATS, "_stats_in_child", lambda: None),
               (ACCTS, "name_of", lambda a: a), (ROUND, "_pending_jobs", lambda: 0), (ROUND, "CYCLE", TD.RL.Totals()),
               (COLL, "_backlog_left", lambda accts, a: None),
               (ROUND, "_run_accounts", lambda accts, run, a: (order.append(run.__name__), rc_regular if run is COLL.cmd_run else 0)[1])]
        stopped, _work = _patched(pat, lambda: ROUND._one_pass(SimpleNamespace(start=D("2026-01-01"), until="", dry_run=False)))
        assert order == want and stopped == bool(rc_regular), (order, stopped)
    ok("정기 = 요청·받기·검증·광고 · 소급 = 판매분석(회차 기준 150일→60) · 전 계정 정기 끝난 뒤 소급 · 소급 한 일도 '다음 바퀴' 판단에 셈")


def p52_settlement_docs():
    print("[P52] 정산 월자료(D-171 N3~N7·N10) — 세금계산서 2종·라이브·주문별 매출(size 10)·RG 재고변동·RG 반품 하루 1번 · 회차당 종류별 3달")
    import calendar
    import gzip
    import io
    import json
    import tempfile
    from datetime import datetime
    from pathlib import Path
    import openpyxl
    from coupang_analytics import settlement_docs as DOC
    from coupang_analytics import settlement_wing_api as API
    # ① 받을 달: 2026-01 부터 · 말일+지연일이 지난 달 · 최근부터
    assert [m[0] for m in DOC.due_months("매입세금계산서", D("2026-11-08"))] == [f"2026{m:02d}" for m in range(9, 0, -1)]
    assert DOC.due_months("라이브정산", D("2026-03-08"))[0][0] == "202601", "라이브 계산일 = 다음 달 25일 → 35일 뒤"
    assert DOC.due_months("라이브정산", D("2026-03-07")) == []

    # ② 매입 세금계산서 HTML(실측 12칸) → 줄·공급가액 합 · 머리글 바뀌면 화면 변경 · '발행 내역이 없습니다' = 0줄
    def table(head, rows):
        def tr(cells, t):
            return "<tr>" + "".join(f"<{t}> {c} </{t}>" for c in cells) + "</tr>"
        return ("<html><table class='x'><tr><td>달력</td></tr></table><table class='table table-bordered'><thead>" + tr(head, "th")
                + "</thead><tbody>" + "".join(tr(r, "td") for r in rows) + "</tbody></table></html>")
    r1 = ["쿠팡 주식회사", "1208800767", "유라이프", "000", "판매수수료 판매자서비스이용료", "1", "473,746", "47,375", "521,121",
          "2026-01-31", "전송완료", "보기"]
    r2 = r1[:5] + ["2", "-182,748", "-18,274", "-201,022"] + r1[9:]
    seen: list = []

    def hc(m, p, b):
        seen.append((m, p, b))
        return table(DOC.TAX_HEAD, [r1, r2])
    d = DOC.fetch_purchase_tax(hc, D("2026-01-01"), D("2026-01-31"))
    assert seen == [("POST", DOC.TAX, "from=2026-01-01&to=2026-01-31&year=2026&month=01")], seen
    assert d["공급가액 합"] == 473746 - 182748 and d["세액 합"] == 47375 - 18274 and d["줄"][0]["발행내용"] == r1[4], d
    expect(API.SiteChangedError, lambda: DOC.parse_invoice_table(table(DOC.TAX_HEAD[:-1], [r1[:-1]]), DOC.TAX_HEAD), "머리글 변경")
    assert DOC.parse_invoice_table(table(DOC.CONSIGN_HEAD, [["발행 내역이 없습니다."]]), DOC.CONSIGN_HEAD) == []
    # 위수탁: 쪽 넘김 — 같은 줄이 다시 오거나 빈 쪽이면 멈춤
    c1 = ["11", "유라이프", "000", "x", "A1", "1,000", "100", "1,100", "2026-01-31", "보기"]
    pages = {1: [c1], 2: [c1[:4] + ["A2"] + c1[5:]], 3: [c1]}
    cs = DOC.fetch_consign_tax(lambda m, p, b: table(DOC.CONSIGN_HEAD, pages[int(p.split("page=")[1].split("&")[0])]),
                               D("2026-01-01"), D("2026-01-31"))
    assert cs["공급가액 합"] == 2000 and len(cs["줄"]) == 2, cs

    # ③ 라이브: 요약·상세(쪽 끝까지)·크리에이터 칸 제외 · 상세 합 ≠ 요약 합 = 다 못 받음
    summ = {"successful": True, "rData": [{"netGmv": 97300, "amount": 4865, "platformFeeVat": 487}]}

    def raw(i):
        return {"successful": True, "rData": {"page": {"pageTotal": 2, "pageIndex": i}, "data": [
            {"orderId": i, "netGmv": 48650, "amount": 2432 + (i == 2), "creatorName": "누구", "creatorNameToken": "t", "creatorId": 9}]}}

    def lc(m, p, b):
        return summ if "/summary/" in p else raw(int(p.rsplit("=", 1)[1]))
    lv = DOC.fetch_live(lc, "202601")
    assert len(lv["상세"]) == 2 and "creatorName" not in str(lv) and lv["요약"] == summ["rData"], lv
    expect(API.SiteChangedError, lambda: DOC.fetch_live(lambda m, p, b: summ if "/summary/" in p else
                                                        {"successful": True, "rData": {"page": {"pageTotal": 1}, "data": []}}, "202601"),
           "라이브 합 불일치")

    # ④ 주문별 매출: 쪽 수 16 → 1~16쪽 151줄 + 17쪽 빈 쪽 · size 10 · cursorToken 이어받기 · 고객 이름 제외
    bodies: list = []

    def oc(m, p, b, total=151, pages_=16):
        if p.endswith("-page-total"):
            assert b["size"] == 10
            return pages_
        bodies.append(b)
        lo = (b["page"] - 1) * 10
        got = [{"orderId": i, "transactionType": "ORDER", "customerName": "고객", "productGmv": 100, "apAmount": 90,
                "deliveryGmv": 0, "trAmountIncVat": 10} for i in range(lo, min(lo + 10, total))]
        return {"orderDetails": got, "rawRecordSize": len(got), "cursorToken": f"c{b['page']}"}
    od = DOC.fetch_order_detail(oc, D("2026-01-01"), D("2026-01-31"))
    assert od["줄 수"] == 151 and od["쪽 수"] == 16 and od["합계"]["apAmount"] == 151 * 90 and "customerName" not in str(od["줄"][0])
    assert [b["page"] for b in bodies] == list(range(1, 18)) and all(b["size"] == 10 for b in bodies)
    assert bodies[0]["cursorToken"] == "" and bodies[1]["cursorToken"] == "c1" and bodies[0]["searchDateType"] == "CONFIRM_DATE"
    expect(API.SiteChangedError, lambda: DOC.fetch_order_detail(lambda m, p, b: oc(m, p, b, total=130), D("2026-01-01"),
                                                                D("2026-01-31")), "줄 수가 쪽 수와 안 맞음")
    # ④-b 마지막 쪽 cursorToken '' = 다음 쪽 없음(실측 11-09 bf0621 2026-09: 쪽 수 1 · 1쪽 3줄 cursor '' · 2쪽을 ''로 부르면
    #      서버가 처음부터 다시 시작해 1쪽 3줄을 또 줌 → 옛 코드 '같은 줄 두 번' SiteChangedError — 11-08 1쪽 달 10/10 실패)
    def real(total, last_cursor_empty=True, merged=frozenset(), raw_size=True):
        """total = 원본 건수(쪽 수·rawRecordSize 기준) · merged = 앞 줄에 합쳐져 줄로 안 오는 원본 번호(추가배송료 — ④-c)."""
        sent: list = []

        def c(m, p, b):
            if p.endswith("-page-total"):
                return -(-total // 10)
            sent.append(b)
            pg = b["page"] if b["cursorToken"] else 1          # 커서 없으면 서버는 처음부터(실측)
            lo = (pg - 1) * 10
            raw = range(lo, min(lo + 10, total))
            r = {"orderDetails": [{"orderId": i, "transactionType": "ORDER", "apAmount": 1} for i in raw if i not in merged],
                 "cursorToken": "" if lo + 10 >= total and last_cursor_empty else f"c{pg}"}
            if raw_size:
                r["rawRecordSize"] = len(raw)
            return r
        return c, sent
    for total, want_calls in ((3, 1), (10, 1), (27, 3)):
        c, sent = real(total)
        od = DOC.fetch_order_detail(c, D("2026-09-01"), D("2026-09-30"))
        assert od["줄 수"] == total and [b["page"] for b in sent] == list(range(1, want_calls + 1)), (total, od["줄 수"], sent)
    c, sent = real(27, last_cursor_empty=False)                 # 마지막 쪽에도 커서가 오면 빈 쪽까지(옛 방식 그대로)
    assert DOC.fetch_order_detail(c, D("2026-09-01"), D("2026-09-30"))["줄 수"] == 27 and len(sent) == 4, sent
    # ④-c 상품+추가배송료 = 서버가 한 줄로 합쳐 줌(금액 합산) · 쪽 수·rawRecordSize 는 합치기 전 건수(실측 11-09 oopean 2026-08: 쪽 수 49 ·
    #      5·29·31쪽 rawRecordSize 10 인데 9줄 · 원본 481·줄 478 · 정산금액 = 엑셀 상품+추가배송료와 같음) → 옛 확인(줄 수 > 480) 실패
    c, sent = real(481, merged={45, 285, 305})
    od = DOC.fetch_order_detail(c, D("2026-08-01"), D("2026-08-31"))
    assert od["쪽 수"] == 49 and od["줄 수"] == 478 and od["원본 건수"] == 481 and len(sent) == 49, (od["줄 수"], len(sent))
    expect(API.SiteChangedError, lambda: DOC.fetch_order_detail(real(27, raw_size=False)[0], D("2026-09-01"), D("2026-09-30")),
           "rawRecordSize 없음")
    # ④-d 오래된 달(1~4월) = 1쪽부터 커서 '' · 쪽 수는 여러 쪽(T-51 · output43 실패 근거 45개 전부 1쪽 '커서 빈칸' · 서버 쪽 수 2~82 ·
    #      1~4월 받은 달 중 여러 쪽 달 0 = 1쪽·0쪽 달만 받음 · 5~10월은 여러 쪽 달 14~21개 받음) → 커서 없으면 쪽 번호로 쪽 수까지
    def by_page(total, restart=False):
        sent: list = []

        def c(m, p, b):
            if p.endswith("-page-total"):
                return -(-total // 10)
            sent.append(b)
            pg = 1 if restart else b["page"]                     # restart = 커서 '' 면 쪽 번호를 무시하고 처음부터(bf0621 모양)
            lo = (pg - 1) * 10
            got = [{"orderId": i, "transactionType": "ORDER", "apAmount": 1} for i in range(lo, min(lo + 10, total))]
            return {"orderDetails": got, "rawRecordSize": len(got), "cursorToken": "", "requestPage": pg, "requestSize": 10}
        return c, sent
    c, sent = by_page(58)
    od = DOC.fetch_order_detail(c, D("2026-01-01"), D("2026-01-31"))
    assert od["줄 수"] == 58 and od["쪽 수"] == 6 and [b["page"] for b in sent] == [1, 2, 3, 4, 5, 6], (od["줄 수"], sent)
    assert all(b["cursorToken"] == "" for b in sent), sent
    c, sent = by_page(580, restart=True)                         # 쪽 번호가 안 먹으면 2쪽에서 바로 멈춤(58쪽 헛호출 안 함)
    expect(API.SiteChangedError, lambda: DOC.fetch_order_detail(c, D("2026-01-01"), D("2026-01-31")), "쪽 번호 무시 = 처음부터")
    assert len(sent) == 2, len(sent)
    # ④-e 같은 주문·유형·옵션·배송비 번호라도 구매확정일이 다르면 다른 줄(T-51 · output43 Difpick 2026-05 4쪽·11쪽 CANCEL
    #      13100182213074 확정 05-04 정산 −19,660 · 05-08 −19,659 — 수수료도 −2,650/−2,651 로 다름 = 서버 반복 아님)
    def two_cancel(m, p, b):
        if p.endswith("-page-total"):
            return 1
        x = {"orderId": 13, "transactionType": "CANCEL", "vendorItemId": 9, "shippingFeeId": 5, "apAmount": -19660, "confirmDate": "2026-05-04"}
        return {"orderDetails": [x, {**x, "apAmount": -19659, "confirmDate": "2026-05-08"}], "rawRecordSize": 2, "cursorToken": ""}
    od = DOC.fetch_order_detail(two_cancel, D("2026-05-01"), D("2026-05-31"))
    assert od["줄 수"] == 2 and od["합계"]["apAmount"] == -39319, od

    # ⑤ RG 재고변동·반품 엑셀 판정
    def wb_bytes(sheets):
        wb = openpyxl.Workbook()
        wb.remove(wb.active)
        for name, rows in sheets:
            ws = wb.create_sheet(name)
            for r in rows:
                ws.append(r)
        b = io.BytesIO()
        wb.save(b)
        return b.getvalue()
    per = ["", "내역 발생 일자 : 2026.01.01 ~ 2026.01.31"]
    recon = wb_bytes([("1. 재고이관 상세", [per, [], ["등록상품 ID", "옵션 ID", "SKU ID", "등록상품명，옵션명"], ["설명"],
                                          ["15991608281", "94595392275", "69078539", "건조대"]]),
                      ("2. 입고관련", [per, ["등록상품 ID", "옵션 ID", "SKU ID", "입고요청 ID"]])])
    assert DOC.check_recon(recon, D("2026-01-01"), D("2026-01-31")) == 1
    expect(API.SiteChangedError, lambda: DOC.check_recon(recon, D("2026-02-01"), D("2026-02-28")), "다른 달")
    expect(API.SiteChangedError, lambda: DOC.check_recon(b"<html>", D("2026-01-01"), D("2026-01-31")), "엑셀 아님")
    rets = wb_bytes([("Excel Data", [["", "안내"], [], ["", *DOC.RETURNS_HEAD], ["", "* 설명"],
                                     ["", "2026-05-17", "배송중단", "0", "41", "95", "식기건조대", "-", "Q1", "판매불가", "검수진행중"]])])
    assert DOC.check_returns(rets) == 1
    assert DOC.returns_url("A00434040", D("2026-11-08")).endswith("/A00434040/1735657200000/1794063599999")

    # ⑥ 업체코드 = RG 원문 settlementGroupKey 앞부분(하나일 때만 · 다른 근거는 P55)
    with tempfile.TemporaryDirectory() as tmp:
        sd = Path(tmp)
        assert DOC.rg_vendor(sd / "없음", [], sd / "재고없음") == ""
        with gzip.open(sd / "2026-11-08.json.gz", "wt", encoding="utf-8") as fh:
            json.dump({"조회": [{"응답": {"settlementStatusReports": [{"settlementGroupKey": "A00434040-2026-10-27-2026-11-02"}]}}],
                       "예정": []}, fh)
        assert DOC.rg_vendor(sd, [], sd / "재고없음") == "A00434040"

    # ⑦ collect: 회차당 종류별 3달 · 받은 달 다시 안 받음 · 한 종류 실패 = 그 종류만 · 업체코드 없으면 RG 안 함 · 반품 하루 1번
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "월자료" / "A"
        clock = {"now": datetime(2026, 11, 8, 20, 0, 0)}
        got_urls: list = []

        def gb(url):
            got_urls.append(url)
            if "reconciliation" in url:
                y, m = url.rsplit("/", 2)[1:]
                last = calendar.monthrange(int(y), int(m))[1]
                p_ = ["", f"내역 발생 일자 : {y}.{int(m):02d}.01 ~ {y}.{int(m):02d}.{last}"]
                return wb_bytes([("1. 재고이관 상세", [p_, ["등록상품 ID", "옵션 ID", "SKU ID"]]),
                                 ("2. 입고관련", [p_, ["등록상품 ID", "옵션 ID", "SKU ID"]])])
            return rets

        def api_(m, p, b):
            if "/live/" in p:
                return lc(m, p, b) if "202609" not in p else {"successful": False}
            return oc(m, p, b)

        def hc2(m, p, b):
            return table(DOC.TAX_HEAD, [r1]) if p == DOC.TAX else table(DOC.CONSIGN_HEAD, [["발행 내역이 없습니다."]])

        skip: set = set()                                         # 회차 동안 같은 집합(호출부 DOC_FAILED · D-245)

        def run(vendor=""):
            return DOC.collect(api_, hc2, gb, folder, D("2026-11-08"), vendor=vendor, since="2026-11-08T18:00:00",
                               now=lambda: clock["now"], skip=skip)
        s1 = run()
        names = sorted(x.split("(")[0] for x in s1["받음"])
        assert names == sorted([f"{k}_{ym}.json" for k in ("매입세금계산서", "위수탁세금계산서", "주문별매출") for ym in
                                ("202609", "202608", "202607")] + [f"라이브정산_{ym}.json" for ym in ("202608", "202607", "202606")]), names
        assert len(s1["실패"]) == 1 and s1["실패"][0].startswith("라이브정산 202609") and skip == {"라이브정산 202609"}, s1["실패"]
        assert s1["남은 달"] == 3 * 6 + 6, s1["남은 달"]          # 세 종류 6달씩 + 라이브 6달(실패 달 넘어 옛 3달 받음 · D-245)
        assert sorted(f.name for f in s1["파일"]) == names and all(f.exists() for f in s1["파일"])   # D-168 받은 파일 경로
        assert not got_urls, "업체코드 없으면 RG 재고변동·반품 안 부름"
        assert json.loads((folder / "매입세금계산서_202609.json").read_text(encoding="utf-8"))["공급가액 합"] == 473746
        s2 = run(vendor="A00434040")                              # 같은 회차 다시 = 예산 다 씀 · RG 만 새로
        assert sorted(x.split("(")[0] for x in s2["받음"]) == sorted(
            [f"RG재고변동_{ym}.xlsx" for ym in ("202609", "202608", "202607")] + ["RG반품내역_최신.xlsx"]), s2["받음"]
        assert run(vendor="A00434040")["받음"] == [], "반품내역은 하루 1번"
        clock["now"] = datetime(2026, 11, 9, 18, 30, 0)          # 다음 회차 = 다음 3달
        s4 = DOC.collect(api_, hc2, gb, folder, D("2026-11-09"), vendor="A00434040", since="2026-11-09T18:00:00",
                         now=lambda: clock["now"])
        assert "매입세금계산서_202606.json" in " ".join(s4["받음"]) and "RG반품내역_최신.xlsx" in " ".join(s4["받음"]), s4

        def blocked(m, p, b):
            raise API.ApiBlocked("x")
        expect(API.ApiBlocked, lambda: DOC.collect(blocked, hc2, gb, Path(tmp) / "B", D("2026-11-08")), "차단은 그대로")
    ok("세금계산서 HTML 12칸·10칸(합계)·라이브 상세=요약·주문별 size 10 쪽 수 대조·RG 엑셀 판정·업체코드 · 회차당 3달·실패 격리·반품 하루 1번")


def p56_one_failure_not_blocking():
    print("[P56] 한 곳 실패가 나머지를 막지 않음(D-245 · output (37) 보고 B ③④) — 월자료 실패 달은 그 회차에 다시 안 부르고 옛 달로 ·"
          " 광고센터 500 이어도 밀크런 받음 · 주문별 매출 실패 근거 파일(T-2 재현용)")
    from coupang_analytics import settlement_ads as AD
    from coupang_analytics import settlement_docs as DOC
    import json
    from datetime import datetime

    from coupang_analytics import settlement_wing_api as API
    D = date.fromisoformat

    def no(*_a):
        return None
    with tempfile.TemporaryDirectory() as tmp:
        calls: list = []

        def fetch(kind, ym, f, t):
            calls.append(ym)
            if ym in ("202609", "202608"):
                raise API.SiteChangedError(f"{ym} 맞지 않음")
            return b"{}", "json", "0줄"

        def run(since: str, skip: set, day: str):
            r = DOC._Run(Path(tmp), no, (API.ApiBlocked,), lambda: datetime.fromisoformat(day), skip)
            r.kind("주문별매출", D(day[:10]), since, fetch, no)
            return r
        skip1: set = set()
        r1 = run("2026-11-15T18:00:00", skip1, "2026-11-15T19:00:00")
        assert calls == ["202609", "202608", "202607", "202606", "202605"], calls        # 옛 코드 = 202609 실패에서 멈춤
        assert skip1 == {"주문별매출 202609", "주문별매출 202608"} and r1.out["남은 달"] == 6, (skip1, r1.out)
        calls.clear()
        run("2026-11-15T18:00:00", skip1, "2026-11-15T21:00:00")                          # 같은 회차 다음 바퀴 = 예산 다 씀
        assert calls == [], calls
        calls.clear()
        run("2026-11-16T18:00:00", set(), "2026-11-16T19:00:00")                          # 다음 회차 = 실패 달 1번 더 · 옛 달 3개
        assert calls[:2] == ["202610", "202609"] or calls[:1] == ["202609"], calls
        assert {"202604", "202603"} <= set(calls), calls

        # 주문별 매출 실패 근거 = 쪽별 커서·중복 줄(고객 이름 칸 없음)
        def one_page(m, path, body):
            if path.endswith("-page-total"):
                return 2
            return {"orderDetails": [{"orderId": i, "transactionType": "ORDER", "vendorItemId": 1, "shippingFeeId": None,
                                      "customerName": "홍길동"} for i in range(10)], "rawRecordSize": 10, "cursorToken": ""}
        r = DOC._Run(Path(tmp) / "o", no, (API.ApiBlocked,), datetime.now)
        assert r.attempt("주문별매출 202604", lambda: DOC.fetch_order_detail(one_page, D("2026-04-01"), D("2026-04-30"))) is None
        ev = json.loads((Path(tmp) / "o" / "_실패_주문별매출_202604.json").read_text(encoding="utf-8"))
        page_ev = {"줄": 10, "원본": 10, "커서 빈칸": True, "요청쪽": None, "칸": ["cursorToken", "orderDetails", "rawRecordSize"]}
        assert ev["쪽 수(서버)"] == 2 and ev["쪽별"] == [{"쪽": 1, **page_ev}, {"쪽": 2, **page_ev}], ev   # 2쪽 = 같은 줄 → 멈춤(T-51)
        assert "홍길동" not in json.dumps(ev, ensure_ascii=False), ev

        def dup(m, path, body):
            if path.endswith("-page-total"):
                return 1
            x = {"orderId": 7, "transactionType": "ORDER", "vendorItemId": 1, "shippingFeeId": None, "productGmv": 100}
            return {"orderDetails": [x, {**x, "productGmv": 200}], "rawRecordSize": 2, "cursorToken": ""}
        assert r.attempt("주문별매출 202605", lambda: DOC.fetch_order_detail(dup, D("2026-05-01"), D("2026-05-31"))) is None
        ev = json.loads((Path(tmp) / "o" / "_실패_주문별매출_202605.json").read_text(encoding="utf-8"))
        assert [[(x["쪽"], x["productGmv"]) for x in g] for g in ev["같은 키 줄"]] == [[(1, 100), (1, 200)]], ev

    # 광고센터 500 → 밀크런은 따로 2달씩 · 남은 달 = 다 못 받은 달 · 실패 사유 남김
    with tempfile.TemporaryDirectory() as tmp:
        def ad500(m, path, body):
            raise API.SiteChangedError("ServerBusy: /marketing-reporting/v2/graphql → 500")
        s1 = AD.collect(ad500, lambda url: b"PK-milk", Path(tmp), "h-hellojin", D("2026-06-01"), D("2026-10-20"))
        milks = sorted(p_.name for p_ in Path(tmp).glob("*_밀크런_*.xlsx"))
        assert milks == ["h-hellojin_밀크런_202608.xlsx", "h-hellojin_밀크런_202609.xlsx"], milks
        assert [x[:11] for x in s1["실패"]] == ["광고센터 202609", "광고센터 202608"] and s1["남은 달"] == 4, s1   # 실패 예산 2달(D-434)
        s2 = AD.collect(ad500, lambda url: b"PK-milk", Path(tmp), "h-hellojin", D("2026-06-01"), D("2026-10-21"))
        assert len(list(Path(tmp).glob("*_밀크런_*.xlsx"))) == 4 and s2["남은 달"] == 4, s2      # 옛 코드 = 밀크런도 202609 에서 멈춤

        def blocked(m, path, body):
            raise API.ApiBlocked("차단")
        expect(API.ApiBlocked, lambda: AD.collect(blocked, lambda url: b"PK", Path(tmp) / "b", "x", D("2026-06-01"), D("2026-10-20"),
                                                  fatal=(API.ApiBlocked,)), "차단은 그대로")
    ok("월자료 실패 달 건너뛰고 옛 달 · 같은 회차 재시도 없음 · 광고센터 500 이어도 밀크런 · 주문별 매출 실패 근거 파일")


def p55_rg_vendor_fallback():
    print("[P55] 로켓그로스 업체코드(D-214 ⓐ) — 정산현황 원문에 줄이 없어도 정산 요청 기록(ref)·재고현황 원문(vendorId)으로 정함"
          " → 월자료 RG 3종(재고변동·반품·부가세 상세) 받음 · 근거 없으면 윙 전용 그대로")
    import gzip
    import json
    import tempfile
    from types import SimpleNamespace
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_dl_accounts as ACCTS
    import settlement_dl_collect as COLL
    import settlement_dl_core as CORE
    import settlement_dl_fetch as FETCH
    import settlement_dl_session as SESS
    from coupang_analytics import settlement_docs as DOC
    from coupang_analytics import settlement_docs_request as DR
    from coupang_analytics import settlement_jobs as SJ
    name = "유병욱-(주)고로켓컴퍼니-gorocket23"
    a = SimpleNamespace(account_id="gorocket23")
    args = SimpleNamespace(until="", dry_run=False, cycle_since="2026-11-12T18:00:00")

    def job(acct, ch, ref):
        return SJ.Job(acct, ch, "최종액", "판매수수료", "2025-11-03", "2025-11-09", "2026-01-02", ref=ref)

    def gz(p: Path, rec) -> None:
        p.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(p, "wt", encoding="utf-8") as fh:
            json.dump(rec, fh)

    def run(tmp: Path, jobs: list) -> tuple:
        """소급 단계(cmd_backfill) 그대로 → 월자료 받기(DOC.collect)에 넘긴 업체코드 · 부가세 상세 요청(DR.plan)의 RG 여부."""
        seen: dict = {}
        log = SimpleNamespace(record=lambda *x, **k: None, saved=lambda *x, **k: None, remaining=lambda *x, **k: None,
                              line=lambda m: None)   # line = [메모리] 줄(D-346)
        pat = [(CORE, "BASE", tmp / "정산"), (CORE, "JOBS", tmp / "정산" / "_요청기록.json"), (FETCH, "INVENTORY", tmp / "재고현황_일별"),
               (CORE, "LOG", log), (ACCTS, "name_of", lambda _a: name), (SESS, "goto", lambda *x: None),
               (COLL, "collect_sales", lambda *x: 0),
               (DOC, "collect", lambda *x, **k: (seen.__setitem__("vendor", k.get("vendor")), {"파일": [], "받음": [], "실패": [], "남은 달": 0})[1]),
               (DR, "plan", lambda _jobs, _acct, _t, _n, _s, rg: (seen.__setitem__("rg", rg), [])[1])]
        _patched(pat, lambda: COLL.cmd_backfill(a, None, args, jobs))
        return seen.get("vendor"), seen.get("rg")
    raw_empty = {"조회": [{"기간": ["2026-11-01", "2026-11-12"], "응답": {"settlementStatusReports": []}}],
                 "예정": [{"기간": ["2026-11-13", "2026-11-30"], "응답": {"settlementStatusReports": []}}]}
    rg_jobs = [job(name, "로켓그로스", "A01152633-2025-11-03-2025-11-09"), job(name, "윙", ""),
               job("다른-계정-x1", "로켓그로스", "A09999999-2025-11-03-2025-11-09")]
    # ① gorocket23 재현(운용 PC output(36)): 2026-07부터 로켓그로스 정산 0건 → 원문 줄 0 · 정산 요청 기록엔 업체코드가 남아 있음
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        gz(tmp / "정산" / FETCH.RG_RAW_DIRNAME / name / "2026-11-12.json.gz", raw_empty)
        assert run(tmp, list(rg_jobs)) == ("A01152633", True), run(tmp, list(rg_jobs))
        # 이름 표기만 다른 옛 기록(공백·'_'·'/' — 운용 PC '권미혜_세제곱-sejegop')도 같은 계정(폴더 이름과 같은 규칙)
        assert run(tmp, [job("유병욱_(주)고로켓컴퍼니-gorocket23", "로켓그로스", "A01152633-2025-11-03-2025-11-09")]) == ("A01152633", True)
        # ② 요청 기록에도 없으면 재고현황 원문(① 저장)의 로켓그로스 줄 vendorId(guarisen2024 형) · 비어 있는 줄은 무시
        inv = {"응답": [json.dumps({"viProperties": [{"creturnConfigViewDto": None},
                                                    {"creturnConfigViewDto": {"vendorId": "A01298295"}}]})]}
        gz(tmp / "재고현황_일별" / "gorocket23" / "2026-11-11.json.gz", inv)
        assert run(tmp, [job(name, "윙", "")]) == ("A01298295", True)
        # ③ 근거가 여럿이면 앞 근거(원문 → 요청 기록 → 재고) · 한 근거 안에 업체코드가 둘이면 '' (추측 금지)
        assert run(tmp, list(rg_jobs))[0] == "A01152633", "요청 기록이 재고보다 앞"
        two = [job(name, "로켓그로스", "A01152633-2025-11-03-2025-11-09"), job(name, "로켓그로스", "A01000001-2025-11-10-2025-11-16")]
        assert run(tmp, two) == ("", False)
        gz(tmp / "정산" / FETCH.RG_RAW_DIRNAME / name / "2026-11-13.json.gz",
           {"조회": [{"응답": {"settlementStatusReports": [{"settlementGroupKey": "A01152633-2026-11-03-2026-11-09"}]}}], "예정": []})
        assert run(tmp, two) == ("A01152633", True), "원문에 줄이 있으면 지금처럼 원문"
    # ④ 근거 0 = 윙 전용(지금과 같음)
    with tempfile.TemporaryDirectory() as tmp:
        assert run(Path(tmp), [job(name, "윙", "")]) == ("", False)
    ok("원문 줄 0 + 요청 기록 업체코드 → RG 받음(gorocket23) · 재고현황 vendorId(guarisen2024) · 둘 이상 = '' · 근거 0 = 윙 전용")


def p53_vat_detail_requests():
    print("[P53] 요청형 월자료 = 부가세 신고 상세 윙·RG(D-171 N8) — 회차 계정당 4건(D-170)·화면 본문 그대로·메뉴로 짝·칸·기간 판정·화면 월 합계 대조")
    import io
    import json
    from datetime import datetime
    from pathlib import Path
    import openpyxl
    from coupang_analytics import settlement_docs_request as DR
    from coupang_analytics import settlement_jobs as SJ
    from coupang_analytics import settlement_wing_api as API
    # ① 계획: 2026-01 부터 말일+15일 지난 달 · 최근 달부터 · 회차 4건 · RG 는 업체코드 있는 계정만 · 정기 요청 상한엔 안 섞임
    jobs: list = []
    now = datetime(2026, 11, 8, 19, 0)
    pk = DR.plan(jobs, "A", D("2026-11-08"), now, "2026-11-08T18:00:00", rg=True)
    assert len(jobs) == 18 and {j.kind for j in jobs} == {SJ.DOC_KIND}, len(jobs)        # 2026-01~09 × 2종(10월 = 11-15 부터)
    assert [(j.report, j.period_start, j.period_end) for j in pk] == [
        ("윙부가세상세", "2026-09-01", "2026-09-30"), ("RG부가세상세", "2026-09-01", "2026-09-30"),
        ("윙부가세상세", "2026-08-01", "2026-08-31"), ("RG부가세상세", "2026-08-01", "2026-08-31")], pk
    assert SJ.plan_requests([], jobs, today=D("2026-11-08"), now=now, per_account_cap=50) == [], "정기 단계는 월자료를 고르지 않음"
    for j in pk:
        SJ.mark_requested(j, now, "r")
    assert DR.plan(jobs, "A", D("2026-11-08"), now, "2026-11-08T18:00:00", rg=True) == [], "같은 회차 예산 다 씀"
    nxt = DR.plan(jobs, "A", D("2026-11-09"), datetime(2026, 11, 9, 19), "2026-11-09T18:00:00", rg=True)
    assert [(j.report, j.period_start[:7]) for j in nxt] == [("윙부가세상세", "2026-07"), ("RG부가세상세", "2026-07"),
                                                             ("윙부가세상세", "2026-06"), ("RG부가세상세", "2026-06")], nxt
    assert {j.report for j in DR.plan([], "W", D("2026-11-08"), now, "", rg=False)} == {"윙부가세상세"}
    # ② 요청 본문 = 화면 JS 그대로(실측 11-08) · RG 기간 = 실제 목록 완료본(2026-01)과 같은 UTC 시각
    j1 = SJ.Job("A", "로켓그로스", SJ.DOC_KIND, "RG부가세상세", "2026-01-01", "2026-01-31", "2026-01-31")
    assert DR.rg_body(j1, 5) == {"sellerReportType": "VAT", "requestTime": "5", "recognitionDateFrom": "2025-12-31T15:00:00.000Z",
                                 "recognitionDateTo": "2026-01-31T14:59:59.999Z", "locale": "ko"}
    jw = SJ.Job("A", "윙", SJ.DOC_KIND, "윙부가세상세", "2026-01-01", "2026-01-31", "2026-01-31")
    assert DR.wing_body(jw) == {"excelType": "MSF_PAYMENT_METHOD_DETAIL", "searchDateType": "CONFIRM_DATE",
                                "recognitionDateRange": {"start": "2026-01-01", "end": "2026-01-31"},
                                "searchDateRange": {"start": "2026-01-01", "end": "2026-01-31"}}
    # ③ 요청: 윙·RG 주소 · 요청번호 기록 · '잠시 후' = 이번 회차 멈춤 · 거절 = 기록하고 멈춤(정산 전체 안 막음)
    sent, recs = [], []

    def post(m, path, body):
        sent.append(path)
        if path == API.WING_REQUEST:
            return {"success": True, "data": 77}
        return {"requestId": "rq", "duplicateRequest": False, "remainingTime": 0}
    a = SJ.Job("A", "윙", SJ.DOC_KIND, "윙부가세상세", "2026-02-01", "2026-02-28", "2026-02-28")
    b = SJ.Job("A", "로켓그로스", SJ.DOC_KIND, "RG부가세상세", "2026-02-01", "2026-02-28", "2026-02-28")
    n = DR.request([a, b], post, save=lambda: None, record=lambda j, r, m: recs.append((j.report, r)), now=lambda: now)
    assert n == 2 and sent == [API.WING_REQUEST, API.RG_REQUEST] and (a.req_id, b.req_id) == ("77", "rq"), (sent, recs)
    assert a.status == b.status == SJ.ST_REQUESTED and recs == [("윙부가세상세", "정상"), ("RG부가세상세", "정상")], recs
    recs.clear()
    c = SJ.Job("A", "로켓그로스", SJ.DOC_KIND, "RG부가세상세", "2026-03-01", "2026-03-31", "2026-03-31")
    n = DR.request([c, a], lambda m, p, bd: {"requestId": "", "duplicateRequest": True, "remainingTime": 3}, save=lambda: None,
                   record=lambda j, r, m: recs.append(r))
    assert n == 0 and recs == ["대기"] and c.status == SJ.ST_PLANNED, recs
    recs.clear()
    n = DR.request([jw], lambda m, p, bd: {"success": False, "data": None, "reason": "x"}, save=lambda: None,
                   record=lambda j, r, m: recs.append(r))
    assert n == 0 and recs == ["실패"], recs
    # ④ 목록: 윙 부가세 상세 줄 = 메뉴 '윙부가세상세' · 같은 달 월정산 주문상세와 섞이지 않게 메뉴로 짝
    cond = '[{"key":"구매확정일", "value":"2026-01-01 - 2026-01-31", "view":true}]'
    wl = API.wing_list_rows([
        {"excelType": "MSF_PAYMENT_METHOD_DETAIL", "status": "FINISHED", "startedAt": "2026-09-17 17:39:05", "downloadUrl": "u1",
         "jsonItems": cond},
        {"excelType": "MSF_PAYMENT_REVENUE_DETAIL", "status": "FINISHED", "startedAt": "2026-09-17 17:40:00", "downloadUrl": "u2",
         "jsonItems": cond}])
    assert [(r.report, r.period_start, r.handle) for r in wl] == [("윙부가세상세", D("2026-01-01"), "u1"),
                                                                 ("주문상세", D("2026-01-01"), "u2")], wl
    jw.status, jw.requested_at = SJ.ST_REQUESTED, "2026-09-17T17:38:00"
    pairs, _ = SJ.match_downloads(wl, [jw])
    assert [r.handle for _j, r in pairs] == ["u1"], pairs

    # ⑤ 받은 파일 판정 — 칸 구성 = 실파일(gyi0101 2026-01) · 합계 = 판매 + 환불(파일 부호) = 화면 월 합계(실측 값)
    def xlsx(sheet, grid):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = sheet
        for r in grid:
            ws.append(list(r))
        bio = io.BytesIO()
        wb.save(bio)
        return bio.getvalue()
    wing = xlsx("Excel Data (1)", [DR.WING_HEAD,
                                   ["8100161496144", "94332319057", "2026-01-01", "상품비", "TAX", 3436936, 372700, 88264, 0, 0, 0],
                                   ["9100160864257", "94332319057", "2026-01-31", "배송비", "TAX", 21000, 0, 0, 21000, 7000, 0]])
    got = DR.check(DR.WING_VAT, wing, D("2026-01-01"), D("2026-01-31"))
    assert got["판매"] == {"카드": 3457936, "현금": 372700, "기타": 88264}, got
    assert got["합계"] == {"카드": 3478936, "현금": 379700, "기타": 88264}, got
    # 2026-05 이후 달 파일 = 둘째 칸 머리글 '옵션 ID'(빈칸 아님 — output (34) 11-09~10 실측 158건) · 칸 순서 같음 → 같이 읽음(D-188)
    head05 = (DR.WING_HEAD[0], "옵션 ID") + DR.WING_HEAD[2:]
    wing05 = xlsx("Excel Data (1)", [head05, ["13103037814653", "95907631792", "2026-05-26", "상품비", "TAX", 12700, 0, 0, 0, 0, 0]])
    got = DR.check(DR.WING_VAT, wing05, D("2026-05-01"), D("2026-05-31"))
    assert got["줄"] == 1 and got["합계"] == {"카드": 12700, "현금": 0, "기타": 0}, got
    got = DR.check(DR.WING_VAT, xlsx("Excel Data (1)", [head05]), D("2026-06-01"), D("2026-06-30"))
    assert got["줄"] == 0 and got["합계"] == {"카드": 0, "현금": 0, "기타": 0}, got     # 판매 없는 달 = 머리글만
    expect(API.SiteChangedError, lambda: DR.check(DR.WING_VAT, xlsx("Excel Data (1)", [(DR.WING_HEAD[0], "상품 ID") + DR.WING_HEAD[2:]]),
                                                  D("2026-05-01"), D("2026-05-31")), "둘째 칸이 다른 이름")
    rg = xlsx("부가세 신고자료", [[None] * 11, DR.RG_HEAD,
                               ["1", "9", "2026-01-01", "2026-01", "TAX", 22255835, 6323656, 833309, "-", "-", "-"],
                               ["2", "9", "2026-01-31", "2026-01", "TAX", "-", "-", "-", -3843221, -773859, -147454],
                               [None] * 11])
    got = DR.check(DR.RG_VAT, rg, D("2026-01-01"), D("2026-01-31"))
    assert got["줄"] == 2 and got["합계"] == {"카드": 18412614, "현금": 5549797, "기타": 685855}, got
    expect(API.SiteChangedError, lambda: DR.check(DR.RG_VAT, rg, D("2026-02-01"), D("2026-02-28")), "다른 달 파일")
    expect(API.SiteChangedError, lambda: DR.check(DR.WING_VAT, rg, D("2026-01-01"), D("2026-01-31")), "머리글 다름(RG 파일을 윙으로)")
    expect(API.SiteChangedError, lambda: DR.check(DR.WING_VAT, b"<html>", D("2026-01-01"), D("2026-01-31")), "엑셀 아님")
    with tempfile.TemporaryDirectory() as tmp:
        folder, vp = Path(tmp) / "월자료" / "A", Path(tmp) / "A.json"
        ref = {"wing_vat": {"paymentMethodReports": [{"yearMonth": "202601", "card": 3478936, "cash": 379700, "etc": 88264,
                                                      "total": 3946900}]},
               "rg_vat": {"vatResponseAggregatedDtos": [{"yearMonth": "2026-01", "creditCardPaymentAmountAgg": 18412614.0,
                                                         "cashPaymentAmountAgg": 5549797.0, "otherPaymentAmountAgg": 1742829.0,
                                                         "sellerFundedCouponAggAmount": 1056974.0}]}}
        vp.write_text(json.dumps(ref), encoding="utf-8")
        jw.status = j1.status = SJ.ST_REQUESTED
        ok1, m1 = DR.keep(wing, jw, folder, vp)
        ok2, m2 = DR.keep(rg, j1, folder, vp)
        assert ok1 and ok2 and "일치" in m1 and "일치" in m2 and jw.status == j1.status == SJ.ST_DONE, (m1, m2)
        assert (folder / "윙부가세상세_202601.xlsx").read_bytes() == wing and j1.file == "월자료/A/RG부가세상세_202601.xlsx"
        vp.write_text(json.dumps({"wing_vat": {"paymentMethodReports": [{"yearMonth": "202601", "card": 1, "cash": 379700,
                                                                          "etc": 88264}]}}), encoding="utf-8")
        ok3, m3 = DR.keep(wing, jw, folder, vp)
        assert not ok3 and "다름" in m3 and "확인 필요" in m3, m3
        ok4, m4 = DR.keep(rg, j1, folder, vp)
        assert ok4 and "대조 못 함" in m4, m4
        # ⑥ 앱 받기 단계: 월자료 작업 = 판정·저장(정산 파일 처리 안 탐) · 합계 다르면 '실패' 줄
        sys.path.insert(0, str(ROOT / "tools"))
        import settlement_download as TD
        import settlement_dl_core as CORE
        import settlement_dl_fetch as FETCH
        logs: list = []
        jw.status = SJ.ST_REQUESTED
        row = SJ.DownloadRow("윙", datetime(2026, 9, 17, 17, 39), "FINISHED", "윙부가세상세", handle="u1")
        _patched([(CORE, "VERIFY", Path(tmp)), (FETCH, "_get_bytes", lambda b_, url, text_ok=False: wing),
                  (CORE, "LOG", _fake_log(record=lambda *a, **k: logs.append(a)))],
                 lambda: FETCH._fetch_one(None, jw, row, "A"))
        assert logs and logs[-1][1] == "받기" and logs[-1][2] == TD.RL.FAIL and jw.status == SJ.ST_DONE, logs
    ok("부가세 상세 = 최근 달부터 회차 4건·정기와 분리 · 화면 본문 그대로 · 메뉴로 짝 · 칸·기간 판정 · 판매+환불 = 화면 월 합계(RG 기타−쿠폰)")
