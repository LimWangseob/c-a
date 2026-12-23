"""위탁정산서 계산 규칙 검증 — test_t189_no_contract_cut ~ test_t130_cfs_periods (13개).

verify_settlement_statements_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_settlement_statements_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_settlement_statements_common import _Led, _cfs_row, _inv, _rg_line, row  # noqa: E402

import json
import tempfile
from datetime import date
from pathlib import Path

from coupang_analytics import settlement_ledger as SL  # noqa: E402


def test_t189_no_contract_cut() -> None:
    """(라) 계약일로 자르지 않음(소유자 "계약서상 만료가 되어 있어도 관리대장에 계정이 있으면 계약 연장으로 봄") — 계약일 앞 달 관리 상품 판매·배송비도
    관리 몫 · 관리 시작 달 = 관리 상품 첫 판매 달 · '확인 필요' 문구 없음. a.cdate·a.known = 옛 계약일 칸(지금 코드는 읽지 않음 · 줘도 결과 같아야 함)."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_files as SF
    from coupang_analytics import settlement_statement_account as SA
    h = ["계정", "월(매출인식)", "등록상품ID", "상품명", "윙 판매액", "로켓그로스 매출금액", "판매수수료(VAT포함)", "판매자할인쿠폰",
         "쿠팡 정산금액 합계(부가비용 차감 전)", "로켓그로스 물류비(VAT포함)", "재고 손실 보상", "물류비·보상 반영 후(광고비 등 계정 차감 전)",
         "윙 정산금액", "로켓그로스 정산대상액", "윙 수량", "로켓그로스 수량"]
    acct = "가-사업자-x9"
    rows = [[acct, "2026-03", "P1", "상품", 100_000, 0, 10_000, 0, 90_000, 0, 0, 90_000, 90_000, 0, 1, 0],
            [acct, "2026-06", "P1", "상품", 50_000, 0, 5_000, 0, 45_000, 0, 0, 45_000, 45_000, 0, 1, 0]]
    ctx = SimpleNamespace(st={"data": {"상품별 월별": (h, rows)}}, unjudged={"x9": set()}, svc_judge={}, base=Path(tempfile.mkdtemp()))
    a = SA.AccountBase(ctx, acct)
    a.prows = rows                                                # 계약일 없음 = 상품별 월별 그대로(D-471 _contract_cut)
    a.mpids, a.opt2pid, a.vids, a.vid_name, a.mnames, a.marks = {"P1"}, {}, set(), {}, set(), {}
    a.cdate, a.known = "2026-05-14", True                         # 옛 계약일(2026-05) — 3월 판매가 계약 전이어도 관리 몫이어야 함

    def srow(order, pid, day, sales, settle):
        return SF.SettleRow("윙", acct, day, day, order, pid, "o1" if pid else "", "상품", "", 1 if pid else 0, sales, 0, 0, settle, day, "판매")
    a.files = [SF.SettleFile("윙", acct, date(2026, 3, 1), date(2026, 6, 30), kind="주정산",
                             rows=[srow("A", "P1", date(2026, 3, 5), 100_000, 90_000), srow("A", "", date(2026, 3, 5), 3_000, 2_910),
                                   srow("B", "P1", date(2026, 6, 5), 50_000, 45_000)])]
    a._ships()
    a._products()
    a._gross_and_ship()
    a.upend, a.line_info = {}, []
    a._start()
    assert [round(x) for x in a.ship["관리"]] == [3_000, 2_910] and not a.ship["근거"].get("계약 전"), a.ship
    assert (a.tm["sales"], a.tm["settle"]) == (153_000, 137_910) and not a.tx["sales"], (a.tm, a.tx)
    assert a.gross == 150_000 and a.prod[("P1", True)][2] == 150_000 and ("P1", False) not in a.prod, a.prod
    assert (a.start, a.fs) == ("2026-03", "2026-03"), (a.start, a.fs)                              # 관리 시작 = 첫 판매 달
    assert "확인 필요" not in str(getattr(a, "start_note", "")), a.start_note
    print("test_t189_no_contract_cut OK")


# ── 정산 대상 상품 출처 순위(D-230 · D-427) ──
# ① 관리대장(지금 + 사본 + 옛 PC 대장) ② 이력원장('정산전용상품' 시트 > '상품이력') — 상품 단위로 위 순위에 없을 때만 아래 순위 · 아래가 위를 빼지 않음.
# 계약서 품목·쿠팡 등록 로켓그로스 되찾기 = 출처 아님(D-427). 옛 대장·이력원장 → 등록상품 = AI 판정표(관리상품_출처판정.json · D-229).
def test_scope_priority() -> None:
    from types import SimpleNamespace

    from coupang_analytics import sales_summary
    from coupang_analytics import settlement_statement_account as AC
    from coupang_analytics import settlement_statement_context as CTX
    from coupang_analytics import settlement_statement_scope as SCOPE
    assert SCOPE.SOURCE in CTX.REQUIRED                                       # 출처판정 파일 없으면 시작 전 중단
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / SCOPE.SOURCE
        for bad in ({"출처": "카톡", "판정": "관리"}, {"출처": "이력원장", "판정": "아마도"}):
            p.write_text(json.dumps({"계정": {"a1": {"1": bad}}}, ensure_ascii=False), encoding="utf-8")
            try:
                SCOPE.load_sources(p)
                raise AssertionError(f"모르는 출처·판정을 받아들임 {bad}")
            except ValueError:
                pass
    ledger = {"a1": {"11"}}
    stores: tuple = ({"a1": {"2026-06-01": {"옵션": {"11": {"상품": "대장상품", "구분": "로켓그로스"}}}}}, {"a1": {}})
    inv = {"a1": {"16000000001": _inv("2026-06-01", v11="RFM"),                 # 대장 상품 — 정산전용상품 '본인상품'이어도 관리(①>②)
                  "16210000000": _inv("2026-03-01", v21="RFM"),                 # 옛 대장 = 관리
                  "16230000000": _inv("2026-07-01", v41="RFM"),                 # 이력원장 '관리'여도 정산전용상품 '본인상품'이 먼저
                  "16250000000": _inv("2026-07-01", v61="RFM"),                 # 출처판정 '확인 필요' = 금액 밖 · 표시
                  "16260000000": _inv("2026-07-01", v71="RFM"),                 # 정산전용상품 구분 빈 칸 = 확인 필요
                  "16270000000": _inv("2026-07-01", v81="RFM")}}                # 출처 없음 = 관리 아님(되찾기 없음 D-427)
    settle_only = {"a1": {"16000000001": "본인상품", "16260000000": "", "16230000000": "본인상품"}, "x1": {"18000000001": "관리"}}
    sources = {"a1": {"16210000000": {"출처": "옛 대장", "판정": "관리", "상품명": "물총", "근거": "옛 대장 10행"},
                      "16230000000": {"출처": "이력원장", "판정": "관리", "상품명": "샌들", "근거": "상품이력 관리중단 줄"},
                      "16250000000": {"출처": "이력원장", "판정": "확인 필요", "상품명": "모름", "근거": "이름만으로 못 정함"}},
               "y1": {"19000000001": {"출처": "이력원장", "판정": "관리", "상품명": "칫솔", "근거": "상품이력"}}}
    ranked = {a: SCOPE.ranked(settle_only.get(a) or {}, sources.get(a) or {}) for a in set(settle_only) | set(sources)}
    assert ranked["a1"]["16230000000"][:2] == ("원장 정산전용상품", "본인상품"), ranked["a1"]   # 같은 2순위면 시트가 먼저
    assert ranked["a1"]["16210000000"][:2] == ("옛 대장", "관리") and ranked["a1"]["16260000000"][1] == "확인 필요", ranked["a1"]
    src_vids = {a: SCOPE.source_vids(rk, inv.get(a) or {}, SCOPE.sales_groups(stores[1].get(a) or {})) for a, rk in ranked.items()}
    assert src_vids["a1"] == {"21"}, src_vids                                         # '관리' 등록상품 → 그 상품의 VID 전부
    listings = sales_summary.managed_listings(stores, ledger)
    ctx = SimpleNamespace(current={"a1"}, ledger=ledger, listings=listings, settle_only=settle_only, settle_only_err="", ranked=ranked,
                          src_vids=src_vids, files={}, daily=stores[0], periods=stores[1], cost_opts={}, inv=inv)
    sc, vids, _names, marks = AC.scope(ctx, "a1")
    assert sc == "관리대장 상품 + 옛 대장 1개(확인 필요 2개)" and vids == {"11", "21"}, (sc, vids)   # 0개 출처는 안 적음
    assert {p for p, k in marks.items() if k == "관리"} == {"16210000000"}, marks
    acc = AC.AccountBase(ctx, "벅스-a1")
    acc._scope()
    acc.opt2pid = {"11": "16000000001", "21": "90000000021", "41": "16230000000", "61": "16250000000", "71": "16260000000", "81": "16270000000"}
    assert [acc.is_mv(v) for v in ("11", "21", "41", "61", "71", "81")] == [True, True, False, False, False, False]   # ①은 ②가 못 뺌
    assert [p for p, *_ in acc.scope_check] == ["16250000000", "16260000000"], acc.scope_check
    for aid in ("x1", "y1"):                                                          # 대장 밖 계정 = 정산전용상품·이력원장이 있어도 계약 종료
        assert AC.scope(ctx, aid)[0] == "계약 종료(관리대장에 계정 없음)", AC.scope(ctx, aid)
    print("test_scope_priority OK")


# 출처 AI 판정(소유자 2026-11-13 "상품 판정은 AI가 최종 확정하고 그 이후부터는 프로그램이 처리") — 프로그램 = 후보·자료 모으기 + 답 검사만.
def test_scope_judge() -> None:
    import openpyxl

    from coupang_analytics import settlement_scope_judge as J
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "옛대장.xlsx"
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "(신)계정정보"
        ws.append(["7:3 셀독정보"])
        ws.append(["대표자명", "연락처", "사업자명", "계정명", "비밀번호", "상품명", "계약여부"])
        ws.append(["홍길동", "010-0000-0000", "가나상회", "ga1", "pw-secret!", "물총 TTGW02", "정상계약"])
        ws.append(["", "", "", "", "", "이어진 줄", ""])
        ws2 = wb.create_sheet("셀독관리")
        ws2.append(["대표자명", "계정명", "아이디", "상품", "계약일"])          # '계정명' = 상호 · '아이디' = 계정ID → 값으로 고름
        ws2.append(["홍길동", "가나상회", "ga1", "보냉백 YG0209", "2026-05-14"])
        wb.save(p)
        rows = J.old_ledger_rows([p], {"ga1"})
    got = rows["ga1"]
    assert [(r["시트"], r["행"], r["상품"]) for r in got] == [("(신)계정정보", 3, "물총 TTGW02"), ("셀독관리", 2, "보냉백 YG0209")], got
    blob = json.dumps(rows, ensure_ascii=False)
    assert "pw-secret" not in blob and "010-0000" not in blob, blob                      # 비밀번호·연락처 칸은 안 읽음
    hist = J.history_rows([["번호", "효력일", "계정아이디", "사업자명", "상품명", "변동유형", "비고"],
                           ["7", "2026-10-01", "ga1", "가나상회", "칫솔살균기 DP77", "관리중단", "x"], ["8", "", "", "", "", "", ""]])
    assert hist == {"ga1": [{"번호": "7", "효력일": "2026-10-01", "상품명": "칫솔살균기 DP77", "변동유형": "관리중단"}]}, hist
    pk = J.packet("ga1", ("가나상회", "홍길동"), [{"등록상품ID": "161", "상품명": "UZI 충전식 물총", "등록일": "", "판매방식": ["RFM"]},
                                                  {"등록상품ID": "162", "상품명": "칫솔 살균기", "등록일": "", "판매방식": ["NORMAL"]}],
                  got, hist["ga1"])
    good = {"계정ID": "ga1", "판정": [
        {"등록상품ID": "161", "상품명": "UZI 충전식 물총", "출처": "옛 대장", "판정": "관리", "근거": "옛대장 3행 모델 TTGW02", "원문": "물총 TTGW02"},
        {"등록상품ID": "162", "상품명": "칫솔 살균기", "출처": "이력원장", "판정": "확인 필요", "근거": "모델 없음", "원문": "칫솔살균기 DP77"}]}
    ok, errs = J.check_answer(pk, good)
    assert not errs and set(ok) == {"161", "162"} and ok["161"]["출처"] == "옛 대장", (ok, errs)
    bad = {"계정ID": "ga1", "판정": [
        {"등록상품ID": "999", "출처": "옛 대장", "판정": "관리", "근거": "x", "원문": "물총 TTGW02"},          # 판정대상 밖
        {"등록상품ID": "161", "출처": "카톡", "판정": "관리", "근거": "x", "원문": "물총 TTGW02"},             # 출처 모름
        {"등록상품ID": "162", "출처": "이력원장", "판정": "관리", "근거": "x", "원문": "칫솔살균기 DP99"}]}      # 원문 지어냄
    ok, errs = J.check_answer(pk, bad)
    assert not ok and len(errs) == 3 and "원문이 근거자료에 없음" in errs[2], errs
    assert J._norm("(주)가나 상회") == J._norm("㈜가나상회") == "가나상회"
    print("test_scope_judge OK")


# ── 판매 없이 비용만 있는 관리 상품(D-244 · 소유자 2026-11-15) — 근거 T-42 보고: dalbong1849 16258713629 보관비(옵션 = 대장 VID)가
# 관리 상품ID 를 주문 줄 짝에서만 만들어 '관리 밖'으로 빠짐. (ljung0622 TTGW02 반출비 = 옛 되찾은 VID → D-427 뒤 대장·출처에 없으면 '비용만' 확인 필요)
def test_cost_only_scope() -> None:
    from types import SimpleNamespace

    import openpyxl

    from coupang_analytics import settlement_files as SF
    from coupang_analytics import settlement_scope_judge as J
    from coupang_analytics import settlement_statement_account as AC
    from coupang_analytics import settlement_statement_source as SRC
    from coupang_analytics import settlement_stats as SS
    acct = "서달원-(DW)커머스-d1"
    lines = [SF.CostLine(acct, "2026-09", "16258713629", "95609464754", "아기수영장 HW016", "보관비", 5408, 540),
             SF.CostLine(acct, "2026-10", "", "95609464754", "", SF.COMPENSATION, 100),           # 보상 = 옵션만 → 같은 짝으로 상품
             SF.CostLine(acct, "2026-05", "16157622592", "95273555059", "전동물총 TTGW02", "반출비", 166800, 16680),
             SF.CostLine(acct, "2026-09", "16377117417", "95700000001", "빔프로젝터거치대 LN167", "보관비", 2200, 220),
             SF.CostLine(acct, "2026-09", "16400000000", "95700000002", "판정표 관리 상품", "보관비", 100, 10),
             SF.CostLine(acct, "2026-09", "16500000000", "95700000003", "상품조회에 있는 상품", "보관비", 100, 10),
             SF.CostLine(acct, "2026-09", SF.MULTI_PRODUCT, "", "", "반출 배송 서비스비", 1000, 100),
             # 옵션ID 없이 등록상품ID 만 있는 비용 줄(R191 시뮬레이션 B8 — seankim137 16377117417 반출 배송 서비스비 2,420원이 짝 없이 빠짐)
             SF.CostLine(acct, "2026-09", "16600000000", "", "반출비만 상품", "반출 배송 서비스비", 2200, 220),
             SF.CostLine(acct, "2026-10", "", "95700000009", "", SF.COMPENSATION, 300),            # 상품 못 찾은 보상(tellace83 13,474원 꼴)
             # 비용 줄도 있고 정산 파일 주문 줄(판매)도 있는 상품 — 상품조회·판매분석에는 없음(T-53 · R192 시뮬레이션 B8 ④-2 ski1121·Difpick 꼴)
             SF.CostLine(acct, "2026-09", "16700000000", "95700000010", "판매도 있는 상품", "보관비", 100, 10)]
    res = SS.aggregate([], lines)
    with tempfile.TemporaryDirectory() as d:
        p = SS.write_stats(Path(d) / "정산집계_new.xlsx", res)
        wb = openpyxl.load_workbook(p, read_only=True)
        assert SRC.COST_OPTIONS in wb.sheetnames, wb.sheetnames                        # ① 새 시트
        opts = SRC.cost_options(wb)
        wb.close()
        assert opts == {"d1": {"95609464754": ("16258713629", "아기수영장 HW016"), "95273555059": ("16157622592", "전동물총 TTGW02"),
                               "95700000001": ("16377117417", "빔프로젝터거치대 LN167"), "95700000002": ("16400000000", "판정표 관리 상품"),
                               "95700000003": ("16500000000", "상품조회에 있는 상품"),
                               SRC.no_option_key("16600000000"): ("16600000000", "반출비만 상품"),
                               "95700000009": ("옵션 95700000009", ""),
                               "95700000010": ("16700000000", "판매도 있는 상품")}}, opts   # 묶음 줄(여러 상품) 짝 없음
        empty = SS.write_stats(Path(d) / "정산집계_0.xlsx", SS.aggregate([], []))     # 비용 없어도 머리 줄만 있는 시트
        wb = openpyxl.load_workbook(empty, read_only=True)
        assert SRC.COST_OPTIONS in wb.sheetnames and SRC.cost_options(wb) == {}, wb.sheetnames
        wb.close()
        old = Path(d) / "정산집계_old.xlsx"                                             # ② 옛 집계(시트 없음) = 시작 전 중단
        wb = openpyxl.Workbook()
        wb.active.title = "상품별 월별"
        wb.save(old)
        try:
            SRC.read_stats(old)
            raise AssertionError("옛 정산집계를 받아들임")
        except FileNotFoundError as exc:                                               # 두 도구가 '❌ 시작 전 중단'으로 받는 종류
            assert isinstance(exc, SRC.StatsTooOld) and "정산집계를 다시 만드세요" in str(exc), exc
    # ③ 관리 VID 옵션의 등록상품 = 관리(판매 줄 짝 opt2pid 는 그대로)
    ledger = {"d1": {"95609464754", "95322412626"}}
    files = {"d1": [SimpleNamespace(channel="로켓그로스", rows=[SimpleNamespace(option_id="95322412626", product_id="16142251017", product_name="관리 상품"),
                                          SimpleNamespace(option_id="95111", product_id="8758835645", product_name="판매만 상품"),
                                          # 판매 + 같은 달 취소(합 0 · 정산집계 '상품별 월별' 주문 칸은 0) — 그래도 주문 줄이 있는 상품(T-53)
                                          SimpleNamespace(option_id="95700000010", product_id="16700000000", product_name="비용+판매 상품"),
                                          SimpleNamespace(option_id="95700000010", product_id="16700000000", product_name="")])]}
    rk = {"16400000000": ("옛 대장", "관리", "옛 대장 3행", "판정표 관리 상품")}
    inv = {"d1": {"16142251017": _inv("2026-04-08", v95322412626="RFM"), "16500000000": _inv("2026-08-01", v95700000003="RFM")}}
    ctx = SimpleNamespace(current={"d1"}, ledger=ledger, listings={}, settle_only={}, settle_only_err="", files=files,
                          daily={}, periods={}, ranked={"d1": rk}, src_vids={}, cost_opts=opts, inv=inv)
    acc = AC.AccountBase(ctx, acct)
    acc._scope()
    assert acc.opt2pid == {"95322412626": "16142251017", "95111": "8758835645", "95700000010": "16700000000"}, acc.opt2pid
    assert acc.mpids == {"16142251017", "16258713629", "16400000000"}, acc.mpids
    # ⑤ 판정 전(출처판정에 없음 · 상품조회·판매분석에 없음) = '관리 상품 확인 필요'(금액 밖) — 16500000000 은 상품조회 경로
    chk = {p: (n, w) for p, n, w in acc.scope_check}
    assert set(chk) == {"16377117417", "16600000000", "옵션 95700000009", "16157622592"} and chk["16377117417"][0] == "빔프로젝터거치대 LN167", acc.scope_check
    assert chk["16600000000"][0] == "반출비만 상품", chk                          # 옵션ID 없는 비용 줄도 조용히 빠지지 않음
    assert "비용만" in chk["16377117417"][1] and "금액 밖" in chk["16377117417"][1], chk
    # ④ 출처 AI 판정 대상 = 상품조회 + 판매분석 + 비용만 있는 등록상품(관리 VID 옵션 상품은 뺌 · 정산 파일 주문 줄에 나온 상품은 뺌 =
    #    정산서 seen 의 opt2pid 값과 같은 기준 · T-53) — 16700000000 = 비용 줄 + 주문 줄 → '비용만' 아님
    assert "16700000000" not in chk, chk
    vids = ledger["d1"]
    from coupang_analytics import settlement_statement_scope as SCOPE
    sold = SCOPE.sold_products(files["d1"])                                     # prepare 가 쓰는 판매 줄 상품 = 정산서 seen 의 판매 줄 몫
    assert set(sold) == set(acc.opt2pid.values()) == {"16142251017", "8758835645", "16700000000"}, sold
    tg = J.targets("d1", inv, {}, lambda v: v in vids, {}, opts["d1"], sold)
    got = {t["등록상품ID"]: t for t in tg}
    # 판매 줄은 있는데 상품조회·판매분석에 없는 상품도 판정 대상(관리 VID 옵션 상품 16142251017 은 뺌 · 소유자 2026-11-16 D-256)
    assert set(got) == {"16377117417", "16400000000", "16500000000", "16600000000", "옵션 95700000009", "8758835645", "16700000000",
                        "16157622592"}, got
    assert got["16700000000"] == {"등록상품ID": "16700000000", "상품명": "비용+판매 상품", "노출명": [], "등록일": "",
                                  "판매방식": ["RFM"]}, got["16700000000"]
    assert got["16600000000"]["노출명"] == [] and got["16600000000"]["상품명"] == "반출비만 상품", got["16600000000"]
    assert got["16377117417"] == {"등록상품ID": "16377117417", "상품명": "빔프로젝터거치대 LN167", "노출명": [], "등록일": "",
                                  "판매방식": ["RFM"]}, got["16377117417"]
    print("test_cost_only_scope OK")


# ── 지급 줄 공제 분류 — 기대값 = 결정 원문 실측 값(D-312 · D-304 · D-305 · 코드에서 뽑지 않음) ──
def _wing(paid, why, pending=0, ratio=70, day="2026-08-24"):
    return {"채널": "윙", "정산일": day, "기간 시작": "2026-08-01", "기간 끝": "2026-08-07", "지급비율": ratio, "targetAmount": paid,
            "paidAmount": paid, "pendingAmount": pending, "차감 사유": [{"사유": k, "금액": v} for k, v in why],
            "totalDeductionAmount": sum(v for _, v in why), "최종지급액": paid + pending - sum(v for _, v in why)}


def test_d312_fast_used() -> None:
    """D-312 ①: 윙 '빠른정산 사용액' = 이미 당겨 받은 돈(±0) = 빠른정산 계좌인출액과 같은 항목(FAST) — 공제 항목으로 따로 두지 않음.
    실측 seankim137 2026-08-24 줄: 사용액 491,416 + 인출 254,512 + 광고 424,164 = 지급가능 1,170,092 · 최종 0."""
    from coupang_analytics import settlement_statement_account as SA
    r = _wing(1170092, [("빠른정산 사용액", 491416), ("빠른정산 계좌인출액", 254512), ("상품광고비", 424164)])
    pay, rel, parts = SA.deductions(r)
    assert "빠른정산 사용액" not in parts, parts
    assert parts == {"빠른정산 계좌인출액": 491416 + 254512, "광고비": 424164}, parts
    assert round(pay + rel - sum(parts.values())) == 0
    print("test_d312_fast_used OK")


OWN_LOAN, OWN_MCA, OWN_CARD = "위탁자 본인 차감 — 성장 대출", "위탁자 본인 차감 — MCA 상환", "위탁자 본인 차감 — 체크카드 대금"


def test_d312_own_deduction() -> None:
    """D-312 ②: 26 성장 대출(윙 사유) · 80 MCA 상환 · 81 체크카드(RG 칸) = 정산금액에서 차감(쿠팡 실지급과 같음) · '위탁자 본인 차감'
    줄(D-305 따로 줄 · 기타 공제에 섞지 않음) · 관리 몫 0. 실측 tellace83 26 798,784 · 80 8,121,756 · seankim137 81 82,870."""
    from collections import Counter
    from types import SimpleNamespace
    from coupang_analytics import settlement_statement_account as SA
    from coupang_analytics.settlement_statement_deduct import Account
    pay, rel, parts = SA.deductions(_wing(798784, [("쿠팡 판매자 성장 대출", 798784)]))
    assert parts == {OWN_LOAN: 798784}, parts
    add = 8121756 + 82870 + 5000                                     # 추가공제 = MCA + 체크카드 + 그 밖 5,000
    pay, rel, parts = SA.deductions(_rg_line(totalPayableAmount=10_000_000, totalMerchantCashAdvanceDeductionAmount=8121756,
                                             totalDebitCardDeductionAmount=82870, totalAdditionalDeductionAmount=add))
    assert (parts[OWN_MCA], parts[OWN_CARD], parts["기타 공제"]) == (8121756, 82870, 5000), parts
    assert round(pay - sum(parts.values())) == 10_000_000 - add      # 계정 지급액 = 쿠팡 실지급 그대로
    # 관리 몫: 위탁자 본인 차감 = 0 · 다른 공제는 그대로(기타 공제 관리 비율 0.5 → 2,500)
    a = Account.__new__(Account)
    a.D = Counter({OWN_LOAN: 798784, OWN_MCA: 8121756, OWN_CARD: 82870, "기타 공제": 5000})
    a.share, a.rates = {"기타 공제": (0.5, "시험", "쿠팡 자료")}, {"기타 공제": ("", 0.5)}
    a.sv, a.start, a.active, a.line_info = {"잔액 관리": 0}, "2025-01", False, []
    a.L, a.mset, a.S, a.settle_m = {"gen": {}}, {}, 0.0, 100_000.0
    a.ctx = SimpleNamespace()
    a._rest_and_status()
    assert all(a.share[k][0] == 0 and a.share[k][2] == "위탁자 본인 차감" for k in (OWN_LOAN, OWN_MCA, OWN_CARD)), a.share
    assert {k: round(x) for k, x in a.Dm.items() if round(x)} == {"기타 공제": 2500}, a.Dm
    assert round(a.pay_m) == 97_500, a.pay_m
    print("test_d312_own_deduction OK")


def test_t125_forecast_keeps_own_cols() -> None:
    """T-125 A2(80·81 · D-305 · D-312 ②): 정산 예정 기록에 MCA·체크카드 칸이 남아야 예정 줄도 '위탁자 본인 차감'(관리 몫 0)·D-305 감지.
    칸 이름 = 쿠팡 원문(output38 `정산현황_원문\\…tellace83\\2026-11-16.json.gz` 51줄 · 예정 MCA 263,040 · 추가공제 1,006,565 ·
    seankim137 2026-09-14 70% 줄 체크카드 6,500 · `debitCardOffsetYearMonthBreakdown` {'2026-08': 6500}). 옛 기록(칸 없음) = 지금 처리 그대로."""
    from datetime import date
    from coupang_analytics import settlement_forecast as FC
    from coupang_analytics import settlement_statement_account as SA
    own = ("totalMerchantCashAdvanceDeductionAmount", "totalDebitCardDeductionAmount", "debitCardOffsetYearMonthBreakdown")
    add = 1_006_565 + 6_500
    raw = {**_rg_line(totalPayableAmount=3_000_000, totalAdditionalDeductionAmount=add, totalMerchantCashAdvanceDeductionAmount=263_040,
                      totalDebitCardDeductionAmount=6_500),
           "debitCardOffsetYearMonthBreakdown": {"2026-11": 6_500},
           "정산일": "2026-11-24", "기간 시작": "2026-11-10", "기간 끝": "2026-11-16", "지급비율": 70, "최종지급액": 3_000_000 - add, "지급상태": "예정"}
    raw.pop("채널")
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / FC.FORECAST_FILE
        FC.record(f, "x-y-tellace83", "로켓그로스", [raw], date(2026, 11, 16))
        got = FC.load(f)
    assert len(got) == 1 and all(k in got[0] for k in own), sorted(got[0])
    r = {**got[0], "채널": "로켓그로스"}
    _pay, _rel, parts = SA.deductions(r, False)
    assert (parts[OWN_MCA], parts[OWN_CARD], parts["기타 공제"]) == (263_040, 6_500, add - 263_040 - 6_500), parts
    assert dict(SA.watched(r)) == {"MCA 상환": 263_040, "체크카드 대금": 6_500}, SA.watched(r)
    assert r["debitCardOffsetYearMonthBreakdown"] == {"2026-11": 6_500}             # 새 정산서 체크카드 = 달 칸(cost.py OWN_BR)
    old = {k: v for k, v in r.items() if k not in own}                              # 옛 기록 = 칸 없음 → 기타 공제(지금 처리 그대로)
    _pay, _rel, parts = SA.deductions(old, False)
    assert (parts[OWN_MCA], parts[OWN_CARD], parts["기타 공제"]) == (0, 0, add), parts
    print("test_t125_forecast_keeps_own_cols OK")


def _acct(wing, rg=(), judge=None):
    from types import SimpleNamespace
    from coupang_analytics.settlement_statement_deduct import Account
    ctx = SimpleNamespace(led=_Led(wing, rg), per={}, un={"가-x1": []}, rgf={}, aps={"가-x1": {}}, tot={"가-x1": {"settle": 0}},
                          own_judge=judge or {})
    a = Account(ctx, "가-x1")
    a._payouts()
    return a


def test_d304_wing_negative_round() -> None:
    """D-304: 윙 회차 최종액(paid − 공제)이 음수면 그 음수만큼 '3PM_매출채권'에 되돌려 넣고(공제 −), 뒤 회차 3PM 회수 줄 = 같은 항목
    공제 → 짝이면 합 0 · 정산금액 = Σmax(회차 최종액, 0) = 쿠팡 실지급(이중 차감 없음). 실측 guarisen2024 이중 차감 52,343."""
    from coupang_analytics import settlement_statement_account as SA
    neg = _wing(1_001_000, [("상품광고비", 1_053_343)], day="2026-08-24")
    back = {**_wing(500_000, [("3PM_매출채권", 52_343)], day="2026-08-31"), "기간 시작": "2026-08-08", "기간 끝": "2026-08-14"}
    pay, rel, parts = SA.deductions(neg)
    assert (round(parts["3PM_매출채권"]), round(parts["광고비"])) == (-52_343, 1_053_343), parts
    assert round(pay + rel - sum(parts.values())) == 0
    assert round(SA.deductions(back)[2]["3PM_매출채권"]) == 52_343
    a = _acct([neg, back])
    assert a.bad == 0, a.bad
    assert round(a.D["3PM_매출채권"]) == 0 and round(a.D["광고비"]) == 1_053_343, a.D
    assert sorted(round(x[8]) for x in a.rows_out) == [0, 447_657], a.rows_out          # 음수 회차 = 0 지급
    assert round(a.fin["지급 완료"]) == 447_657 == round(a.paid_total), a.fin              # = 쿠팡 실지급(0 + 447,657)
    print("test_d304_wing_negative_round OK")


def test_d319_scheduled_negative_kept() -> None:
    """D-319: D-304 되돌림은 '지급 완료' 회차만 — 예정(지급 전) 윙 음수 회차는 음수 그대로(뒤 회차 3PM 회수 공제가 아직 자료에 없어
    0 으로 두면 예정 합이 부풂 · 실측 oopean 예정 +1,813,986)."""
    from coupang_analytics import settlement_statement_account as SA
    neg = {**_wing(1_001_000, [("상품광고비", 1_053_343)]), "상태": "예정"}
    pay, rel, parts = SA.deductions(neg, done=False)
    assert round(parts["3PM_매출채권"]) == 0 and round(pay + rel - sum(parts.values())) == -52_343, parts
    a = _acct([neg])
    assert a.bad == 0, a.bad
    assert round(a.D["3PM_매출채권"]) == 0 and [round(x[8]) for x in a.rows_out] == [-52_343], a.rows_out
    assert round(a.fin["예정"]) == -52_343, a.fin
    print("test_d319_scheduled_negative_kept OK")


def _wing_one_day(pay_day, day, fin, pending=0):
    return {"정산일": pay_day, "기간 시작": day, "기간 끝": day, "지급비율": 100, "최종지급액": fin, "지급상태": "DONE", "차감 사유": [],
            "targetAmount": 0, "paidAmount": 0, "pendingAmount": pending, "totalDeductionAmount": 0}


def test_d308_additional_round() -> None:
    """D-308 ①(T-105): 윙 추가지급 줄(정산대상·paid·pending 0 · 기간 = 정산일 하루) = 보류 해제(pending > 0)와 따로 분류 · 검산 =
    같은 날 추가지급 메뉴 PAID finalRewardAmount(짝 없으면 E2 다름). 실측 roum0502 2026-10-22 16,897 · freewin7777 11-13 117,960."""
    add = _wing_one_day("2026-10-22", "2026-10-22", 16_897)
    rel = _wing_one_day("2026-10-20", "2026-08-16", 277_218, pending=277_218)
    assert SL.additional(add) and not SL.release(add), "추가지급 줄 = 보류 해제 아님"
    assert SL.release(rel) and not SL.additional(rel), "보류 해제 줄 = 추가지급 아님"
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        (base / "쿠팡지급내역").mkdir()
        snaps = {"x1": {"윙": [add, rel], "로켓그로스": []}}
        led = SL.Ledger(base, None, snaps, date(2026, 11, 15))
        L = led.account("가-x1", {}, [], {}, {})
        assert [x[1:3] for x in L["e2_bad"]] == [("2026-10-22", "2026-10-22")], L["e2_bad"]        # 추가지급 메뉴 짝 없음
        (base / "검증자료").mkdir()
        rep = {"reports": [{**row("PAID", 16_897), "payDate": "2026-10-22"}, {**row("REJECTED", 500), "payDate": "2026-10-22"}],
               "totalPages": 1}
        (base / "검증자료" / "가-x1.json").write_text(json.dumps({"additional": {"202610": rep}}), encoding="utf-8")
        L = led.account("가-x1", {}, [], {}, {})
        assert not L["e2_bad"], L["e2_bad"]
        lab = {x[2]: x[6] for x in L["rows"]}
        assert lab == {"2026-10-22": "지급 완료 · 추가지급", "2026-10-20": "지급 완료 · 보류 해제 지급"}, lab
        assert round(L["buckets"]["최종 지급 완료"]) == 16_897 + 277_218 and not round(L["buckets"]["지급대상 지급 완료"]), L["buckets"]
    a = _acct([add, rel])
    assert a.bad == 0, a.bad                                    # 추가지급 줄 검산은 장부 E2(메뉴 짝)에서
    assert round(a.paid_total) == 16_897 + 277_218 and round(a.D["보류됐다 풀린 돈"]) == -277_218, (a.paid_total, a.D)
    print("test_d308_additional_round OK")


def test_d305_watch_warning() -> None:
    """D-305: 감지 목록(윙 사유 채권추심·빠른정산 사용액·쿠팡 판매자 성장 대출 + 로켓그로스 MCA·체크카드 칸) 중 처리 판정표(파일)에 없는
    계정×항목 = '확인 필요' 불일치 사유 · 판정표에 있는 항목은 경고 없음."""
    wing = _wing(1_000_000, [("채권추심", 10_000), ("쿠팡 판매자 성장 대출", 798_784), ("상품광고비", 1_000)])
    rg = {**_rg_line(totalPayableAmount=10_000_000, totalMerchantCashAdvanceDeductionAmount=8_121_756,
                     totalAdditionalDeductionAmount=8_121_756),
          "정산일": "2026-08-26", "기간 시작": "2026-08-01", "기간 끝": "2026-08-07", "지급비율": 70, "최종지급액": 1_878_244}
    a = _acct([wing], [rg], judge={"x1": {"채권추심": "시험 근거"}})
    a.ucheck = []
    assert a.bad == 0, a.bad
    assert a._why() == ["확인 필요 — 처리 판정표에 없는 MCA 상환 8,121,756원(D-305)",
                        "확인 필요 — 처리 판정표에 없는 쿠팡 판매자 성장 대출 798,784원(D-305)"], a._why()
    print("test_d305_watch_warning OK")


# ── 관리 몫 입금 나누기(D-294 · 2026-11-17) — 근거 = 샘플검증2 1절 aehee5505(관리 100%): ② 1,270,470 · 있는 줄 1,153,573 · gen 6,609 →
# 지금 방식은 배율 1.09506 으로 끝난 줄에 퍼뜨려 10-07 지급 RG 70% 107,947 → 118,209(+10,262). D-294 = 끝난 줄 = 그 줄 실제 관리 몫 ·
# 지급 줄·gen 이 없는 잔액 110,288 = '입금 예정(지급일 미정)' 한 줄.
def test_status_split_pending_rest() -> None:
    from collections import Counter

    from coupang_analytics.settlement_statement_deduct import status_split
    r1 = ("x", "로켓그로스", "2026-10-07", "2026-09-01", "2026-09-06", 70, "지급 완료")
    r2 = ("x", "로켓그로스", "2026-11-10", "2026-09-07", "2026-10-31", 70, "지급 완료")
    r3 = ("x", "윙", "2026-10-20", "2026-09-21", "2026-09-27", 70, "보류")          # 관리 일부 달(관리 6,890 / 계정 10,274)
    line_info = [("지급 완료", "로켓그로스", "2026-09", 107_947.0, 0.0, Counter({"광고비": 9_570.0}), r1),
                 ("지급 완료", "로켓그로스", "2026-09", 1_045_626.0, 0.0, Counter(), r2),
                 ("보류", "윙", "2026-09", 10_274.0, 0.0, Counter(), r3)]
    gen = {("로켓그로스", "2026-11"): 6_609.0}
    mset = {("로켓그로스", "2026-09"): (1_153_573.0, 1_153_573.0), ("로켓그로스", "2026-11"): (6_609.0, 6_609.0),
            ("윙", "2026-09"): (6_890.0, 10_274.0)}
    settle_m = 1_270_470.0 + 6_890.0
    st, ded, lines = status_split(line_info, gen, mset, settle_m, {"광고비": ("2026-09", 1.0)}, 1.0)
    got = {(row[2], s): round(sm) for row, s, sm, _dm in lines if row}
    assert got == {("2026-10-07", "지급 완료"): 107_947, ("2026-11-10", "지급 완료"): 1_045_626, ("2026-10-20", "보류"): 6_890}, got
    assert sorted((s, round(sm)) for row, s, sm, _dm in lines if row is None) == [("예정", 6_609), ("예정", 110_288)], lines
    assert round(st["지급 완료"]) == 1_153_573 and round(st["보류"]) == 6_890 and round(st["예정"]) == 116_897, st
    assert round(sum(st.values())) == round(settle_m), st                                  # 합 = ② 그대로
    assert ded["지급 완료"] == Counter({"광고비": 9_570.0}) and not ded["예정"], ded      # 공제 몫은 그대로
    # 잔액 0 이면 지급일 미정 잔액 줄 없음
    _st, _d, lines0 = status_split(line_info[:2], {}, mset, 1_153_573.0, {}, 1.0)
    assert all(row is not None for row, *_ in lines0) and round(_st["지급 완료"]) == 1_153_573, lines0
    print("test_status_split_pending_rest OK")


def test_t130_cfs_periods() -> None:
    from coupang_analytics import settlement_statement_cfs as CFS
    P26 = ("2026-07-20", "2026-07-26")
    # 줄 → 갚은 주기(한국 날짜) · 자기 주기 몫 = 공제 − 미납 칸(WBpeak 10-07 지급 줄 12,522 · 91white 05-01 주기 4,400)
    assert CFS.paid_periods(_cfs_row("2026-10-07", "2026-09-01", "2026-09-06", 70, 12522, 12522, [(*P26, 12522)])) == [("2026-07-26", 12522)]
    assert CFS.paid_periods(_cfs_row("2026-06-02", "2026-05-01", "2026-05-03", 70, 9000, 4400, [("2026-04-13", "2026-04-19", 4400)])) == [
        ("2026-04-19", 4400), ("2026-05-03", 4600)]
    # 상세 합 ≠ 미납 칸 · 예정 기록(미납 칸 없음) · 이월이 물류비 칸에서 빠진 줄(Difpick 11-03 · 공제 61,495 < 상세 64,199) = 정하지 않음
    assert CFS.paid_periods(_cfs_row("2026-10-07", "2026-09-01", "2026-09-06", 70, 12522, 12522, [(*P26, 12000)])) is None
    fc = _cfs_row("2026-11-24", "2026-11-02", "2026-11-08", 70, 35771, 0)
    assert CFS.paid_periods({k: v for k, v in fc.items() if k != "totalLastSettlementUnpaidCfsDeductionAmount"}) is None
    assert CFS.paid_periods(_cfs_row("2026-11-03", "2026-10-01", "2026-10-04", 70, 61495, 64199,
                                     [("2026-09-07", "2026-09-13", 42799), ("2026-09-01", "2026-09-06", 21400)])) is None
    # 마이너스 물류비 날(hk66597582 04-13~19 · 리포트 순액 47,667 · 04-15 −3,390 = 조정 3,390 · 쿠팡이 갚게 한 금액 51,057 = 뺀 날 밖 합)
    days = [("2026-04-13", 22395), ("2026-04-14", 17763), ("2026-04-15", -3390), ("2026-04-16", 9976), ("2026-04-17", 301),
            ("2026-04-18", 307), ("2026-04-19", 315)]
    own = _cfs_row("2026-05-19", "2026-04-13", "2026-04-19", 70, 0, 0, totalStorageFeeDeductionAmount=47667, totalCfsFeeAdjustment=3390,
                   cfsFeeAdjustmentDetails=[{"recognitionDate": "2026-04-15", "totalReconciledCfsAmount": 3390}])
    late = [_cfs_row("2026-06-10", "2026-05-11", "2026-05-17", pct, x, x, [("2026-04-13", "2026-04-19", x)]) for pct, x in ((70, 37968), (30, 13089))]
    logi = {"2026-04-19": [(d, "A" if d == "2026-04-13" else "B", float(x)) for d, x in days]}
    p = CFS.periods([own, *late], logi)["2026-04-19"]
    assert (p.why(), p.paid, sum(x[2] for x in p.base())) == ("", 51057, 51057), p
    assert abs(p.shares(lambda pid, ym: pid == "A")[0] - 22395 / 51057) < 1e-12
    assert p.refund(lambda pid, ym: pid == "B") == (3390, 3390)
    # 리포트가 쿠팡 줄 칸과 다름(hk 09-07~13 = 조정일 줄이 리포트에 없음) · 리포트 없음 · 갚은 금액보다 적음(jazzdream7 = 반출 배송 리포트 안 받음)
    bad = _cfs_row("2026-10-12", "2026-09-07", "2026-09-13", 70, 0, 0, totalStorageFeeDeductionAmount=188375, totalCfsFeeAdjustment=3575,
                   cfsFeeAdjustmentDetails=[{"recognitionDate": "2026-09-09", "totalReconciledCfsAmount": 3575}])
    assert "쿠팡 줄" in CFS.periods([bad], {"2026-09-13": [("2026-09-07", "A", 188375.0)]})["2026-09-13"].why()
    jz = _cfs_row("2026-08-03", "2026-06-01", "2026-06-07", 30, 7260, 7260, [("2026-07-01", "2026-07-05", 7260)])
    assert "리포트 없음" in CFS.periods([jz], {})["2026-07-05"].why()
    assert "적은" in CFS.periods([jz], {"2026-07-05": []})["2026-07-05"].why()
    # 비용 리포트 시트 → 날·상품 줄(세액 = 금액 비율 · 합 = 최종비용)
    sheet = [["보관비"], ["", ""], ["정산주기(종료일)", "합계", "세액", "최종비용"], ["2026-06-28", 148, 16, 164], [],
             ["정산유형", "정산주기(종료일)", "매출인식일", "등록상품 ID", "비용"], ["", "", "", "", "최종비용"],
             ["WEEKLY", "2026-06-28", "2026-06-22", "16131930801", 100], ["WEEKLY", "2026-06-28", "2026-06-23", "16131928633", 48]]
    got = CFS.day_lines({"보관비": sheet})
    assert [x[:2] for x in got] == [("2026-06-22", "16131930801"), ("2026-06-23", "16131928633")] and round(sum(x[2] for x in got), 6) == 164, got
    # 계정명에 '[ ]'(가짜 이름) = 글자 그대로 찾음(못 찾으면 '리포트 없음'으로 잘못 드러남)
    from types import SimpleNamespace
    with tempfile.TemporaryDirectory() as td:
        d = Path(td) / "파일" / "비용"
        d.mkdir(parents=True)
        (d / "가나다[라마바]-시험상사-x1_20260901_로켓그로스_주정산_보관비_20260803-20260809.xlsx").write_bytes(b"")
        saved = CFS.SF
        CFS.SF = SimpleNamespace(**{**vars(saved), "read_sheets": lambda p: {"보관비": sheet}})
        try:
            got = CFS.read_costs(Path(td), "가나다[라마바]-시험상사-x1")
        finally:
            CFS.SF = saved
    assert list(got[0]) == ["2026-08-09"] and len(got[0]["2026-08-09"]) == 2, got
    print("test_t130_cfs_periods OK")
