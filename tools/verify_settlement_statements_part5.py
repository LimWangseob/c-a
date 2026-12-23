"""위탁정산서·셀독 정산서 계산 규칙 검증 — D-472 계약서별 누적 시작(소유자 2026-12-23 21:41 "셀독 계약 정산서는 계약 건별로 해줘." ·
21:46 "위탁정산서도 계약서 기준으로 해줘.").

기대값 = 소유자 답·통제 해석에서 뽑음(코드에서 뽑지 않음): ① 계약서 = 판정표 '대상' 계약 전부(DB 관리대상 여부 무관) · 상품 = 배정 계약 체결일부터 ·
계약 미배정·제외 상품 = 가장 이른 체결일부터 ② 대상 계약 체결일이 DB 에 없으면 자르지 않고 표시 ③ 날짜가 하나뿐이면 D-471 그대로
④ 월 단위 자료(광고·밀크런·등록 비율·비용 리포트·월 정산서) = 그 상품 계약 달 통째로 · 계약 달 앞 = 관리 밖 ·
D-473 계약 1장(소유자 21:51·22:29·22:41) = 계약마다 장 · 그 계약 체결일 기준 · 상품 0건 계약 = 실적 0 장 · 미배정 = 내부용 1장 · 계약 없는 계정 = 계정 1장.
실행은 verify_settlement_statements_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_statements_common import _Led  # noqa: F401,E402  (경로·환경 준비)

import json
import tempfile
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from verify_settlement_statements_part4 import _db


def test_d472_sources() -> None:
    """① 계약서별 — 상품 = 판정표 배정 계약 체결일 · 미배정·제외 = 가장 이른 날 · ② DB 에 없는 대상 계약 = 자르지 않고 표시 · ③ 날짜 하나 = 계약 체결일 글."""
    from coupang_analytics import settlement_contract_start as CS
    with tempfile.TemporaryDirectory() as d:
        sel, inp = Path(d) / "입력_셀독", Path(d) / "입력"
        sel.mkdir()
        inp.mkdir()
        _db(sel / "계약서_정밀분석_DB_전수_v6.xlsx", [
            ["docA0", "제로셀", "2025-12-22", "2026-06-19", 1, "", "가"], ["docA1", "물품 공급", "2026-05-26", "", 1, "관리대상", "가"],
            ["docB1", "물품 공급", "2026-04-13", "", 1, "관리대상", "나"]])
        (sel / CS.JUDGE).write_text(json.dumps({
            "계약": {"docA0": {"계정ID": "a1", "판정": "대상"}, "docA1": {"계정ID": "a1", "판정": "대상"},
                     "docB1": {"계정ID": "b1", "판정": "대상"}, "docC9": {"계정ID": "c1", "판정": "대상"}},
            "상품": {"a1": {"P0": {"문서ID": "docA0"}, "P1": {"문서ID": "docA1"}, "P2": {"문서ID": "docA1", "판정": "제외"},
                            "P3": {"판정": "확인 필요", "사유": "근거 없음"}},
                     "b1": {"Q1": {"문서ID": "docB1"}}}}), encoding="utf-8")
        (inp / CS.INPUT).write_text(json.dumps({"계정": {"a1": {"계약일": "2026-01-01"}}}), encoding="utf-8")    # ① 이 있으면 ② 안 씀
        got, notes = CS.load(sel, inp)
        a, b, c = got["a1"], got["b1"], got["c1"]
        assert a.day == "2025-12-22" and a.pdays == {"P1": "2026-05-26"}, a
        assert [a.pday(p) for p in ("P0", "P1", "P2", "P3", "P9")] == ["2025-12-22", "2026-05-26", "2025-12-22", "2025-12-22", "2025-12-22"]
        assert "계약서별" in a.how and "docA1 2026-05-26(상품 1개)" in a.how, a.how
        assert (b.day, b.pdays, b.how.startswith("계약 체결일 2026-04-13")) == ("2026-04-13", {}, True), b
        assert c.day == "" and "docC9" in c.how and "DB 에 없음" in c.how, c                  # 자르지 않음 · 계약을 적음
        assert notes == [] and b == CS.Start("2026-04-13", b.how), notes
    print("test_d472_sources OK")


def _cut():
    from coupang_analytics import settlement_contract_start as CS
    st = CS.Start("2026-03-02", "시험", {"P2": "2026-05-14"}, {"dA": "2026-03-02", "dB": "2026-05-14"})
    return CS, CS.Cut(st, {"C": "2026-05-10", "D": "2026-05-16", "X": "2026-03-05"}, {"P1", "P2"}.__contains__,
                      {"o1", "o2"}.__contains__, {"o1": "P1", "o2": "P2"})


def test_d472_cut_by_product() -> None:
    """① 상품마다 자기 계약 체결일 — P1(계약 03-02)·P2(계약 05-14): P2 의 3월 판매·05-10 결제 = 관리 밖 · 05-16 결제·P1 3월(03-05 결제) = 관리 ·
    ④ 판매분석·주문별매출·광고·밀크런 = 그 옵션 상품 계약 달 앞 = 관리 밖 · 계약 달 통째로."""
    from coupang_analytics import settlement_files as SF
    CS, cut = _cut()

    def row(order, pid, rec):
        return SF.SettleRow("윙", "가", rec, rec, order, pid, "o1" if pid == "P1" else "o2", "상품", "", 1, 100, 0, 10, 90, rec, "판매")
    f = SF.SettleFile("윙", "가", date(2026, 3, 1), date(2026, 5, 31), kind="주정산",
                      rows=[row("X", "P1", date(2026, 3, 10)), row("Y", "P2", date(2026, 3, 10)), row("C", "P2", date(2026, 5, 20)),
                            row("D", "P2", date(2026, 5, 20))])
    got = [r.product_id for r in cut.files([f])[0].rows]
    assert got == ["P1", CS.PRE + "P2", CS.PRE + "P2", "P2"], got
    day = cut.daily({"2026-04-01": {"옵션": {"o1": {}, "o2": {}}}, "2026-05-14": {"옵션": {"o2": {}}}})
    assert list(day["2026-04-01"]["옵션"]) == ["o1", CS.PRE + "o2"] and list(day["2026-05-14"]["옵션"]) == ["o2"], day
    per = cut.periods({"M:2026-04": {"옵션": {"o1": {}, "o2": {}}}, "M:2026-05": {"옵션": {"o2": {}}}})
    assert list(per["M:2026-04"]["옵션"]) == ["o1", CS.PRE + "o2"] and list(per["M:2026-05"]["옵션"]) == ["o2"], per
    od = cut.orders({"202604": [{"vendorItemId": "o1", "paidDate": "2026-04-02"}, {"vendorItemId": "o2", "paidDate": "2026-04-02"}]})
    assert [r["vendorItemId"] for r in od["202604"]] == ["o1", CS.PRE + "o2"], od
    ads = cut.ads([(20260420, "c", "o2", 100), (20260420, "c", "o1", 50), (20260501, "c", "o2", 10)])
    assert [x[2] for x in ads] == [CS.PRE + "o2", "o1", "o2"], ads
    from coupang_analytics import settlement_managed_alloc as MA
    assert MA._ad_cost([(20260420, "1", CS.PRE + "7", 100.0), (20260420, "1", 8.0, 50.0)], {"7", "8"}.__contains__) == {MA._key(20260420, "1"): [50.0, 150.0]}
    inb = cut.inbound([{"milkrunSeq": "m1", "skus": [{"vendorItemId": "o1"}, {"vendorItemId": "o2"}]},
                       {"milkrunSeq": "m2", "skus": [{"vendorItemId": "o2"}]}], {"m1": "2026-04", "m2": "2026-05"})
    assert [k["vendorItemId"] for s in inb for k in s["skus"]] == ["o1", CS.PRE + "o2", "o2"], inb
    assert cut.late() == {"P2": "2026-05"} and cut.tag("상품", "2026-05-14") == "[계약 2026-05-14 전 결제] 상품"
    one = CS.Cut(CS.Start("2026-03-02", "시험"), {}, {"P1", "P2"}.__contains__, {"o1", "o2"}.__contains__, {"o1": "P1", "o2": "P2"})
    assert one.late() == {} and [x[2] for x in one.ads(ads)] == [x[2] for x in ads], "날짜 하나 = D-471 그대로"
    print("test_d472_cut_by_product OK")


def test_d472_month_rules() -> None:
    """④ 비용 리포트 관리 판정·등록 상품 비율(D-271)·월 정산서 = 그 상품 계약 달 앞 달엔 관리 아님 · 계정 기준 달 앞(창 밖)은 예전 그대로."""
    from coupang_analytics import settlement_consignor_month as CM
    from coupang_analytics import settlement_statement_deduct as DED
    _cs, cut = _cut()
    a = SimpleNamespace(mpids={"P1", "P2"}, cut=cut)
    assert [DED.Account._is_mpid(a, p, ym) for p, ym in (("P2", "2026-04"), ("P2", "2026-05"), ("P1", "2026-03"), ("P1", "2026-02"))] \
        == [False, True, True, False]
    rows = [{"등록상품ID": p, "이름": p, "등록일": "2026-01-01", "관리": m} for p, m in (("P1", True), ("P2", True), ("P3", False))]
    r = SimpleNamespace(ctx=SimpleNamespace(inv={"x": {"P1": {}}}), aid="x", cut=cut, _reg_rows=rows)
    assert [DED.Account.reg_count(r, ym) for ym in ("2026-04", "2026-05", "2026-02")] == [(1, 3), (2, 3), (2, 3)]
    st = SimpleNamespace(d={"late": cut.late()}, m="2026-04", mpids={"P1", "P2"}, vid2pid={"o1": "P1", "o2": "P2"}, is_mv={"o1": True, "o2": True})
    CM.drop_late(st)
    assert (st.mpids, st.is_mv) == ({"P1"}, {"o1": True, "o2": False}), st
    st5 = SimpleNamespace(d={"late": cut.late()}, m="2026-05", mpids={"P1", "P2"}, vid2pid={"o2": "P2"}, is_mv={"o2": True})
    CM.drop_late(st5)
    assert st5.mpids == {"P1", "P2"} and st5.is_mv == {"o2": True}
    print("test_d472_month_rules OK")


def test_d473_contract_account() -> None:
    """D-473 ① 계약 장 = 그 계약 체결일 기준(누적 시작·지급 줄·밀크런 창·월 정산서 첫 달) · 이 계약 상품만 · 별도 보상(상품 구분 없음) 없음 ·
    관리 시작 달 = 그 계약 상품 첫 판매 달(계정 값 고정 안 함 · 소유자 22:29 '공제는 계약일 기준') · DB 날짜 없는 계약 = 자르지 않고 표시."""
    from coupang_analytics import settlement_contract_start as CS
    from coupang_analytics import settlement_seldoc_groups as G
    acs = CS.Start("2026-03-02", "시험", {"P2": "2026-05-14"}, {"dA": "2026-03-02", "dB": "2026-05-14", "dC": ""}, {"P2": {"문서ID": "dB"}})
    ctx = SimpleNamespace(cstart={"x1": acs}, cstart_notes=[], extras={"x1": [{"금액": 5}]})
    base = SimpleNamespace(cs=acs)
    b = G.ContractAccount(ctx, "가-상회-x1", {"P2"}, base, {}, None, "dB")
    assert (b.cs.day, b.cs.docs, b.cs.pdays, b.cs.month) == ("2026-05-14", {"dB": "2026-05-14"}, {}, "2026-05"), b.cs
    assert b.cs.pday("P9") == "2026-05-14" and b.cs.prods == acs.prods and "계약 dB 체결일 2026-05-14" in b.cs.how, b.cs.how
    assert b.extra_rows() == [] and G.Account(ctx, "가-상회-x1").extra_rows() == [{"금액": 5}]
    c = G.ContractAccount(ctx, "가-상회-x1", set(), base, {}, None, "dC")
    assert c.cs.day == "" and "계약일 없음" in c.cs.how, c.cs
    b.mmon, b.by_m, b.raw_s, b.raw_l, b.upend, b.line_info = {"202605": [100.0, 90.0]}, {}, {"2026-05": 100.0}, {}, {}, []
    b.g_base = SimpleNamespace(start="2026-01", fs="2026-01", active=["2026-01"])
    b._start()
    assert (b.start, b.fs) == ("2026-05", "2026-05"), (b.start, b.fs)
    print("test_d473_contract_account OK")


def _plan(blocked):
    """계약 3건(dA·dB·상품 0건 dC) 계정 — P1→dA · P2→dB · P3 근거 없음 · P4 판정 없음."""
    from coupang_analytics import settlement_contract_start as CS
    from coupang_analytics import settlement_seldoc_groups as G
    acs = CS.Start("2026-03-02", "시험", {"P2": "2026-05-14"}, {"dA": "2026-03-02", "dB": "2026-05-14", "dC": "2025-07-24"})
    ctx = SimpleNamespace(cstart={"x1": acs}, cstart_notes=[], periods={}, extras={})
    opt = {"o1": "P1", "o2": "P2", "o3": "P3", "o4": "P4"}
    base = SimpleNamespace(aid="x1", sc="관리대장 상품", plan_in=None, opt2pid=opt, vids=set(opt), vid_name={}, mnames=set(), marks={},
                           result={"mpids": set(opt.values()), "pay_m": 0}, cs=acs)
    judged = {"P1": {"문서ID": "dA"}, "P2": {"문서ID": "dB"}, "P3": {"판정": "확인 필요", "사유": "품목 근거 없음"}}
    real = G._base, G.ledger_pids
    G._base, G.ledger_pids = (lambda _c, _a: base), (lambda *_a: {"P1", "P2", "P3", "P4"})
    notes, logs = [], []
    try:
        return G.contract_plan(ctx, "가-상회-x1", ["dC", "dA", "dB"], judged, {}, (), notes, logs.append, None, (None, {}), blocked), notes
    finally:
        G._base, G.ledger_pids = real


def test_d473_contract_plan() -> None:
    """D-473 ② 계약 장 = 판정표 대상 계약마다(상품 0건 옛 계약 = 실적 0 장 · 소유자 22:29 '옛 계약 실적 0 그대로') · 계약 미배정(근거 없음·판정 없음) =
    내부용 1장 · 위탁정산서는 판정 없음으로 막지 않음(셀독은 blocks 로 막음) · 셀독 손 도구(blocked=None) = 예전처럼 중단."""
    from coupang_analytics import settlement_seldoc_groups as G
    from coupang_analytics.settlement_seldoc_source import ProductError
    blocked: list = []
    (base, accs, loose, ex), notes = _plan(blocked)
    assert [(d, type(g).__name__, sorted(g.g_pids)) for d, g in accs] == [
        ("dC", "ContractAccount", []), ("dA", "ContractAccount", ["P1"]), ("dB", "ContractAccount", ["P2"])], accs
    assert [g.cs.day for _d, g in accs] == ["2025-07-24", "2026-03-02", "2026-05-14"]
    assert type(loose).__name__ == "GroupAccount" and loose.g_pids == {"P3", "P4"} and ex is None, loose
    assert [x[0] for x in blocked] == ["P4"] and "판정 없음" in blocked[0][1], blocked
    assert {x[0] for x in notes} >= {"P3", "P4"} and all("미배정" in x[1] for x in notes if x[0] in ("P3", "P4")), notes
    try:
        _plan(None)
        raise AssertionError("셀독 손 도구 = 판정 없음 중단")
    except ProductError as exc:
        assert "P4" in str(exc)
    assert G.unassigned_path(Path("o"), "x1").name == "정산서_x1_계약미배정.xlsx"
    print("test_d473_contract_plan OK")


def test_d473_statements_run() -> None:
    """D-473 ③ 위탁정산서 입구 — 계약 2건 계정 = 계약 파일 2개 + 미배정 내부용 1개 · 전체 엑셀 줄 = 계약 장(미배정 = 내부용 시트) ·
    계약 없는 계정 = 계정 1장 그대로 · 막는 상품·확인 필요 줄 = 결과에 · 만든 계정ID 는 한 번."""
    import contextlib
    import io

    from verify_settlement_statements_part3 import fake_statement_layer, touch_inputs

    from coupang_analytics import settlement_statement_context as CTX
    from coupang_analytics import settlement_statement_contracts as CT
    from coupang_analytics import settlement_statements as ST

    def a(aid, doc=""):
        return {"aid": aid, "info": {"사업자": f"상회{aid}", "대표자": "합성"}, "contract": doc, "ship_stats": 0, "scope": "관리대장 상품",
                "ship": {"관리": (0, 0), "제외": (0, 0), "확인 필요": (0, 0)}}

    def sheets(ctx, acct, on_log=print):
        if not acct.endswith("a1"):
            return CT.Sheets()
        return CT.Sheets([("dA", a("a1", "dA")), ("dB", a("a1", "dB"))], a("a1"), [("a1", "", "P4", "판정 없음 · 미배정", "x", 5)],
                         [("P4", "판정 없음", "x", 5)])
    seen: dict = {}

    def summary_book(ctx, res, skipped, inner=None):
        seen.update(res=res, inner=inner)
        p = ctx.out / "전체_합성.xlsx"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x", encoding="utf-8")
        return p
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        touch_inputs(base / "입력")
        args = CTX.StatementArgs(out=base / "출력", managed_output=base, settle_dir=base, stats=base / "x.xlsx", basis="2026-12-23",
                                 inputs=base / "입력", issued="2026-12-23")
        real = CT.sheets, ST.summary_book
        with fake_statement_layer(args.out, ["가-상회-a1", "나-상회-b2"], bad=set()), contextlib.redirect_stdout(io.StringIO()):
            CT.sheets, ST.summary_book = sheets, summary_book
            try:
                got = ST.run(args, accounts_dir=base / "acc")
            finally:
                CT.sheets, ST.summary_book = real
        names = sorted(p.name for p in (base / "acc").iterdir())
        assert names == ["정산서_a1_계약_dA.xlsx", "정산서_a1_계약_dB.xlsx", "정산서_a1_계약미배정.xlsx", "정산서_상회b2_합성_b2_관리상품.xlsx"], names
        assert got["made_ids"] == ["a1", "b2"] and got["made"] == 3 and len(seen["inner"]) == 1, got
        assert got["contract_blocks"] == {"a1": [("P4", "판정 없음", "x", 5)]} and got["contract_issues"][0][2] == "P4", got
    print("test_d473_statements_run OK")


def test_d473_batch_keys() -> None:
    """D-473 ④ 배치 — 월 형식 json·시트 탭 = 계약 키 · 셀독 단계 = 위탁 계약 장만 읽음(옛 계정 1장 파일로 대신 안 함 · 폴백 없음) ·
    판정표가 막은 계정·미확정 같은 계정 계약 = 그 계정 셀독 정산서 건너뜀 · 전체 엑셀 끝 칸 = 계약."""
    from coupang_analytics import settlement_consignor_gsheet as GS
    from coupang_analytics import settlement_seldoc_groups as G
    from coupang_analytics import settlement_statement_book as BK
    from coupang_analytics import statement_jobs_consignor as J
    from coupang_analytics import statement_jobs_seldoc as JOB
    assert BK.SUM_HDR[-1] == "계약" and len(BK.SUM_HDR) == 17
    assert J.json_path(Path("o"), {"account": "a1", "contract": "dA123456789", "month": "2026-11"}).name == "a1_dA123456_202611.json"
    assert J.json_path(Path("o"), {"account": "a1", "month": "2026-11"}).name == "a1_202611.json"
    d = {"period_start": "2026-11-01", "ceo": "합성", "account": "a1"}
    assert GS.tab_title({**d, "contract": "dA123456789"}) != GS.tab_title({**d, "contract": "dB123456789"}) and "계약 dA123456" in GS.tab_title({**d, "contract": "dA123456789"})
    assert J.issue("a1", "x", contract="dA")["contract"] == "dA"
    from coupang_analytics import settlement_consignor_month as CM
    jd = CM.ConsignorJudge(added={"a1": [{"등록상품ID": "P1"}, {"등록상품ID": "P2"}]})
    assert CM.contract_judge(jd, {"aid": "a1", "pids": {"P2"}}).added["a1"] == [{"등록상품ID": "P2"}], "관리 상품 추가 판정 = 그 계약 상품만"
    assert CM.contract_judge(jd, {"aid": "a1", "pids": None}) is jd and jd.added["a1"][0]["등록상품ID"] == "P1"
    opts = JOB._batch({"consignor": {"accounts_dir": "acc", "contract_blocks": {"a1": [("P4", "판정 없음", "x", 5)]}}, "managed_output": "m"})
    assert opts["steps"] == ("make",) and opts["statements"] == "acc" and opts["contract_blocks"]["a1"], opts
    with tempfile.TemporaryDirectory() as t:
        st = Path(t)
        job = SimpleNamespace(aid="a1", split=True, contract=SimpleNamespace(doc_id="dA"))
        try:
            JOB._statement({"statements": st}, job, None)
            raise AssertionError("계약 장 없음 = 그 계약만 건너뜀")
        except JOB.SS.SeldocInputError as exc:
            assert "계약 1장 없음" in str(exc)
        G.group_path(st, "a1", "dA").write_text("x", encoding="utf-8")
        assert JOB._statement({"statements": st}, job, None) == G.group_path(st, "a1", "dA")
        res = JOB._Result()
        jobs = [job, SimpleNamespace(aid="b2", split=True, contract=SimpleNamespace(doc_id="dX"))]
        JOB._blocks({"statements": st, "contract_blocks": {"a1": [("P4", "판정 없음", "x", 5)]}}, jobs, {"b2": ["dH"]}, res)
        assert sorted(x["id"] for x in res.skipped) == ["a1:dA", "b2:dX"], res.skipped
        assert "판정 막힘" in res.skipped[1]["reason"] or "판정 막힘" in res.skipped[0]["reason"]
        res2 = JOB._Result()
        JOB._blocks({"statements": st}, jobs, {"b2": ["dH"]}, res2)
        assert res2.skipped == [], "손 도구(위탁 결과 없음) = 예전 그대로"
    print("test_d473_batch_keys OK")


def test_d473_fav_unknown_hold() -> None:
    """D-473 월 형식 10 — 상품 모르는 주문 우대수수료 환급(계정 전체 금액 · D-241 ②) = 계약 장(계약 2건 이상)마다 넣으면 중복 →
    나누기 자료 없음(D-475 '그 달 비율로 못 나눔'과 같음) = 계약 장에는 안 넣고 확인 필요 줄 · 계정 1장(pids None) = 예전 그대로 계정 전체 금액."""
    from coupang_analytics import settlement_consignor_month_sep as SEP

    def st(pids):
        fav = {"rows": [{"orderId": "o1", "refundAmount": 100}, {"orderId": "o9", "refundAmount": 40}], "totalCount": 2}
        d = {"v": {"favorable": {"k": fav}}, "add": {"줄": []}, "extras": [], "pids": pids}
        return SimpleNamespace(d=d, mk="k", m="2026-11", basis="2026-11-30", order_pids={"o1": {"P1"}}, is_m=lambda p: p == "P1",
                               is_mv={}, j=[])
    one = st(None)
    SEP.separate(one)
    assert [round(v) for _, v in one.sep] == [100, 40, 0] and one.sep_hold == [] and len(one.fav_rows) == 2, one.sep
    two = st({"P1"})
    SEP.separate(two)
    assert [round(v) for _, v in two.sep] == [100, 0, 0], two.sep
    assert len(two.fav_rows) == 1 and "40원" in two.sep_hold[0] and "확인 필요" in two.sep_hold[0], two.sep_hold
    print("test_d473_fav_unknown_hold OK")


def _share():
    """D-475 시험 계정 — 2026-08 윙 상품 정산금 dA(P1) 600 · dB(P2) 300 · 미배정(P3) 100 · 계약 전 결제(PRE P1) 500·배송비·묶음 줄 = 안 셈 ·
    2026-09 = 묶음 합 0 · 2026-10 = dB 음수."""
    from coupang_analytics import settlement_contract_share as CSH

    def r(pid, ym, w):
        return {"등록상품ID": pid, "월(매출인식)": ym, "윙 정산금액": w}
    rows = [r("P1", "2026-08", 600), r("옵션 o2", "2026-08", 300), r("P3", "2026-08", 100), r("PRE:P1", "2026-08", 500),
            r("배송비", "2026-08", 70), r("(여러 상품)", "2026-08", 9), r("P9", "2026-09", 50), r("P1", "2026-10", 80), r("P2", "2026-10", -5)]
    return CSH.Share(lambda: rows, {"o2": "P2"}, {"dA": {"P1"}, "dB": {"P2"}, "dZ": set(), "미배정": {"P3"}})


def test_d475_share() -> None:
    """D-475(소유자 12-24 07:31 '추천대로') — 상품 모르는 계정 전체 금액 = 그 달 계약·미배정 상품 윙 상품 정산금 비율 · 끝전 = 가장 큰 장 ·
    합 = 원금 · 상품 0건 계약 = 0 · 그 달 비율 없음(합 0·음수 묶음) = None(확인 필요 · 폴백 없음)."""
    from coupang_analytics import settlement_seldoc_groups as G
    sh = _share()
    part = sh.split(3_414_944, "2026-08")
    assert part == {"dA": 2_048_967, "dB": 1_024_483, "dZ": 0, "미배정": 341_494} and sum(part.values()) == 3_414_944, part
    assert sh.split(100, "2026-09") is None and sh.split(100, "2026-10") is None and sh.split(100, "2026-11") is None
    assert "비율로 못 나눔" in sh.why_not("2026-10") and sh.why_not("2026-08") == ""
    ex = [{"일자": "2026-08-20", "내용": "화재 보상금", "금액": 3_414_944}, {"일자": "2026-09-03", "내용": "y", "금액": 7}]
    got = sh.extras(ex, "dB")
    assert [(x["내용"], x["금액"]) for x in got] == [("화재 보상금", 1_024_483)] and "D-475" in got[0]["근거"], got
    assert sh.extras(ex, "dZ") == []
    from coupang_analytics import settlement_contract_start as CS
    acs = CS.Start("2026-03-02", "시험", {}, {"dA": "2026-03-02", "dB": "2026-05-14"})
    ctx = SimpleNamespace(cstart={"x1": acs}, cstart_notes=[], extras={"x1": ex})
    b = G.ContractAccount(ctx, "가-상회-x1", {"P2"}, SimpleNamespace(cs=acs), {}, None, "dB")
    assert b.extra_rows() == []                                    # 나누기 안 붙은 묶음(판정 '제외') = 없음
    b.g_share, b.g_key = sh, "dB"
    assert [x["금액"] for x in b.extra_rows()] == [1_024_483]
    print("test_d475_share OK")


def test_d475_fav_unknown_share() -> None:
    """D-475 월 형식 10 — 상품 모르는 주문 우대수수료 환급(계정 전체 40원) = 계약 장마다 그 달 비율 몫 · 날짜별 줄도 몫만큼 · 비율 없는 달 = 0 + 확인 필요."""
    from coupang_analytics import settlement_consignor_month_sep as SEP

    def st(month, key):
        fav = {"rows": [{"orderId": "o1", "refundAmount": 100}, {"orderId": "o9", "refundAmount": 40}], "totalCount": 2}
        d = {"v": {"favorable": {"k": fav}}, "add": {"줄": []}, "extras": [], "pids": {"P1"}, "share": (_share(), key)}
        return SimpleNamespace(d=d, mk="k", m=month, basis="2026-11-30", order_pids={"o1": {"P1"}}, is_m=lambda p: p == "P1",
                               is_mv={}, j=[])
    got = {}
    for key in ("dA", "dB", "미배정"):
        s = st("2026-08", key)
        SEP.separate(s)
        got[key] = round(s.sep[1][1])
        assert s.sep_hold == [] and abs(sum(a for *_x, a in s.fav_rows) - 100 - got[key]) < 1e-9, s.fav_rows
    assert got == {"dA": 24, "dB": 12, "미배정": 4} and sum(got.values()) == 40, got
    bad = st("2026-10", "dA")
    SEP.separate(bad)
    assert round(bad.sep[1][1]) == 0 and "40원" in bad.sep_hold[0] and "확인 필요" in bad.sep_hold[0], bad.sep_hold
    print("test_d475_fav_unknown_share OK")
