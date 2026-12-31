"""셀독 정산서 검증 — test_rules ~ test_batch_names (14개) · 결과 = 계약자마다 파일 1개(전체 요약 + 계약 시트 · D-492).

verify_seldoc_statements_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_seldoc_statements_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_seldoc_statements_common import (  # noqa: E402
    CONTRACTS, DOC_A, DOC_B1, DOC_B2, DOC_B3, DOC_Z, DOC_ZS, HEAD, JUDGE, _assert_page, _bar, _batch_dir, _cells,
    _contract, _find, _raises, _reasons, _right_of, _run, _sheets, _v, make_db, make_inputs, make_statement)

import inspect
import json
import tempfile
from pathlib import Path
import openpyxl


# ── 1. 규칙(결정 문장) ──
def test_rules() -> None:
    from coupang_analytics import settlement_seldoc_source as SS
    assert SS.contract_kind("셀독 상품공급 OEM") == SS.contract_kind("보냉백 OEM 생산공급") == "대상"
    for t in ("제로셀 상품공급 OEM", "제로셀 상품공급 OEM(3자)", "제로셀(분할지급·원금반환)", "제로셀 상품공급",
              "OEM 제품공급 제로셀", "제로셀(분할지급형 제로리스크)"):                  # D-397 제로셀 계약 = 대상(제외 낱말보다 먼저)
        assert SS.contract_kind(t) == "대상", t
    for t in ("OEM 제품공급 제로리스크", "제로리스크 OEM(재고보증 전량사입)", "투자계약(확정지급)",
              "토탈셀러 미정산 채권 회수 협의체 위임장", "계약자 협의체 위임·동의(토탈셀러 미정산 채권 회수)"):
        assert SS.contract_kind(t) == "제외", t
    assert SS.contract_kind("물품 공급(납품) 계약") == "규칙 밖"                   # 규칙에 없는 유형 = 혼자 넣거나 빼지 않음
    assert abs(SS.reach(13_063_096, 20_904_400, 4_180_880) - 0.5207) < 1e-4       # D-221 근거 예시 52.1%
    assert SS.reach(13_063_096, 20_904_400, None) == 13_063_096 / 20_904_400      # 수익금 빈 칸 = 분모 계약금액만
    assert SS.goal_total(20_904_400, None) == 20_904_400 and SS.goal_total(14_000_000, 4_200_000) == 18_200_000
    print("test_rules OK")


# ── 2. 위탁정산서 결과 읽기(D-225 ① · D-152 ⑥ · D-218) ──
def test_read_statement() -> None:
    from coupang_analytics import settlement_seldoc_source as SS
    with tempfile.TemporaryDirectory() as d:
        p = make_statement(Path(d) / "s.xlsx", "가나상사 (대표 김가나)", "ga1", 3_000_000, 1_500_000, 500_000,
                           extras=[("쿠팡 화재 보상금", 2_000_000)],
                           months=[("2026-06", 4_000_000, "끝남"), ("2026-10", 1_000_000, "정산 중(일부 비율 배분)")],
                           prods=[("보냉백 YG1", 300, 2_000_000), ("보냉백 BG1", 100, 1_000_000), ("보냉백 YG1", 10, 100_000)])
        pf = SS.read_statement(p)
        assert (pf.aid, pf.label, pf.done, pf.due, pf.hold, pf.total) == ("ga1", "가나상사 (대표 김가나)", 3_000_000, 1_000_000, 500_000, 4_500_000)
        assert pf.extras == [("쿠팡 화재 보상금", 2_000_000)]
        assert pf.result == 3_000_000 + 1_000_000 + 500_000 + 2_000_000                 # 입금 완료 + 예정 + 보류 + 보상
        assert pf.sales == 5_000_000 and pf.qty == 410                                 # 판매 = 월별 판매 합계 · 수량 = 상품별(정산 끝난 판매)
        assert pf.products == [("보냉백 YG1", 310, 2_100_000), ("보냉백 BG1", 100, 1_000_000)]   # 같은 상품명 합침 · 배송비 줄 뺌
        assert [m[2] for m in pf.months] == ["끝남", "정산 중"]
        assert pf.period.startswith("2026-06 ~ 2026-11-03") and "확인 필요" not in pf.period
        wb = openpyxl.load_workbook(p)
        wb["정산서"]["E41"] = 4_500_001                                               # 칸 합 ≠ G = 읽지 않음
        wb.save(p)
        _raises(SS.read_statement, p, word="G")
    print("test_read_statement OK")


# ── 3. 대상 계약 고르기(규칙 + 판정표) ──
def test_plan() -> None:
    from coupang_analytics import settlement_seldoc_source as SS
    with tempfile.TemporaryDirectory() as d:
        db = SS.load_contracts(make_db(Path(d) / "db.xlsx"))
        assert db[DOC_A].items == [("보냉백 YG1", 6000, 1000), ("보냉백 BG1", 4000, 1000)]        # '~2' 문서는 다른 계약
        assert (db[DOC_A].profit, db[DOC_A].rate, db[DOC_B2].profit) == (None, None, 2_000_000)
        inp = make_inputs(Path(d), JUDGE)
        people = SS.load_people(inp)
        jobs = SS.plan(people, db, SS.load_judge(inp), ["ga1", "da1"])
        assert [(j.aid, j.contract.doc_id, j.split) for j in jobs] == [
            ("ga1", DOC_A, False), ("da1", DOC_ZS, True), ("da1", DOC_B1, True), ("da1", DOC_B3, True), ("da1", DOC_B2, True)]
        # 계약일 순 · 제로셀 포함(D-397) · 제외 유형 3건(제로리스크·위임·투자) 빠짐
        bad = json.loads(json.dumps(JUDGE))
        del bad["계약"][DOC_ZS]
        _raises(SS.plan, people, db, bad, ["da1"], word=DOC_ZS)                         # 제로셀 계약인데 판정 없음 = 중단(조용히 빼지 않음)
        other = json.loads(json.dumps(JUDGE))
        other["계약"][DOC_ZS] = {"계정ID": "zz1", "판정": "대상", "근거": "같은 이름 다른 사람"}
        assert DOC_ZS not in [j.contract.doc_id for j in SS.plan(people, db, other, ["da1"])]   # 판정표가 다른 계정으로 둠 = 이 계정에서 뺌
        bad = json.loads(json.dumps(JUDGE))
        del bad["계약"][DOC_B3]
        _raises(SS.plan, people, db, bad, ["da1"], word=DOC_B3)                         # 대상 계약인데 판정 없음 = 중단
        bad = json.loads(json.dumps(JUDGE))
        bad["계약"]["dddddddd-0000-0000-0000-000000000009"] = {"계정ID": "da1", "판정": "대상", "근거": "x"}
        _raises(SS.plan, people, db, bad, ["da1"], word="계약 못 찾음")                 # 판정표 계약이 DB 에 없음 = 중단
        bad = json.loads(json.dumps(JUDGE))
        bad["계약"][DOC_Z] = {"계정ID": "ga1", "판정": "대상", "근거": "x"}
        _raises(SS.plan, people, db, bad, ["ga1"], word="대상 유형 아님")
        odd = CONTRACTS + [_contract("eeeeeeee-0000-0000-0000-000000000001", "물품 공급(납품) 계약", "2026-01-01", None, "가나상사", "", 1)]
        db2 = SS.load_contracts(make_db(Path(d) / "db2.xlsx", odd))
        _raises(SS.plan, people, db2, JUDGE, ["ga1"], word="규칙 밖")
        _raises(SS.plan, people, db, JUDGE, ["zz9"], word="대응표")
        _raises(SS.load_judge, Path(d) / "없는폴더", word="시작 전 중단")
    print("test_plan OK")


# ── 3-2. 신규셀독 관리대상 계약 = 유형 글자와 관계없이 대상(D-398 · 소유자 11-24 '53건 전부') ──
def test_managed() -> None:
    from coupang_analytics import settlement_seldoc_source as SS
    m1, m2 = "ffffffff-0000-0000-0000-000000000001", "ffffffff-0000-0000-0000-000000000002"
    rows = CONTRACTS + [_contract(m1, "물품 공급(납품) 계약", "2026-04-10", None, "가나상사", "김가나", 20_000_000, managed="관리대상"),
                        _contract(m2, "OEM 제품공급 제로리스크", "2025-11-27", None, "가나상사", "김가나", 50_000_000, managed="관리대상")]
    judge = json.loads(json.dumps(JUDGE))
    for doc in (m1, m2):
        judge["계약"][doc] = {"계정ID": "ga1", "판정": "대상", "근거": "x"}
    with tempfile.TemporaryDirectory() as d:
        db = SS.load_contracts(make_db(Path(d) / "db.xlsx", rows))
        assert db[m1].managed and db[m2].managed and not db[DOC_Z].managed
        assert SS.target_kind(db[m1]) == SS.target_kind(db[m2]) == "대상"                # 규칙 밖·제외 낱말이어도 관리대상 = 대상
        assert SS.target_kind(db[DOC_Z]) == "제외" and SS.target_kind(db[DOC_A]) == "대상"  # 관리대상 아님 = 글자 규칙 그대로
        inp = make_inputs(Path(d), judge)
        jobs = SS.plan(SS.load_people(inp), db, SS.load_judge(inp), ["ga1"])
        assert [j.contract.doc_id for j in jobs] == [m2, m1, DOC_A]                       # 관리대상 2건 + 보냉백 · 계약일 순 · 제로리스크 DOC_Z 빠짐
        bad = json.loads(json.dumps(judge))
        del bad["계약"][m1]
        _raises(SS.plan, SS.load_people(inp), db, bad, ["ga1"], word=m1)                # 관리대상인데 판정 없음 = 중단
        _raises(SS.load_contracts, make_db(Path(d) / "old.xlsx", head=HEAD[:-1]), word="관리대상")   # '관리대상' 칸 없는 옛 DB = 중단
    print("test_managed OK")


# ── 4. 상품군 나누기(D-155 · 판정표대로) ──
def test_groups() -> None:
    from coupang_analytics import settlement_seldoc_groups as G
    docs = [DOC_B1, DOC_B2, DOC_B3]
    got = G.assign({"P1", "P2", "P3"}, JUDGE["상품"]["da1"], docs)
    assert got == {DOC_B1: {"P1"}, DOC_B2: {"P2", "P3"}, DOC_B3: set()}, got           # 판매 상품 없는 계약 = 빈 범위(실적 0)
    _raises(G.assign, {"P1", "P4"}, JUDGE["상품"]["da1"], docs, word="P4")              # 판정 없는 관리 상품 = 중단
    _raises(G.assign, {"P1"}, {"P1": {"문서ID": DOC_A, "근거": "x"}}, docs, word="P1")   # 이 계정 계약이 아닌 문서ID = 중단
    seen: set = set()
    f = G.group_filter(lambda v: v != "v9", {"v1": "P1", "v2": "P2", "v9": "P1"}, {"P1"}, seen)
    assert (f("v1"), f("v2"), f("v9"), f("v7")) == (True, False, False, False)
    assert seen == {"v7"}
    # 판정할 관리 상품 = 정산 원본 관리 등록상품 + 관리 VID 의 등록상품(정산 중 달에만 팔린 상품도 빠지지 않게)
    assert G.managed_pids({"P1"}, {"v1": "P1", "v5": "P5", "v6": "P6"}, lambda v: v != "v6", ["v8"]) == {"P1", "P5"}                                                              # 관리 VID 인데 등록상품을 모름 = 기록(뒤에서 중단)
    print("test_groups OK")


def _one(path: Path, c, pf, basis: str = "2026-11-03"):
    """계약 1건 파일(전체 요약 + 시트 1장 · D-492) → 계약 시트."""
    from coupang_analytics import settlement_seldoc_book as BK
    from coupang_analytics import settlement_seldoc_source as SS
    BK.write(path, pf.label, [BK.Part(c, pf, SS.state(c, basis))], basis, "2026-11-12")
    return openpyxl.load_workbook(path)


def test_sheet() -> None:
    from coupang_analytics import settlement_seldoc_source as SS
    with tempfile.TemporaryDirectory() as d:
        db = SS.load_contracts(make_db(Path(d) / "db.xlsx"))
        pf = SS.read_statement(make_statement(Path(d) / "s.xlsx", "가나상사 (대표 김가나)", "ga1", 3_000_000, 1_500_000, 500_000,
                                              extras=[("쿠팡 화재 보상금", 2_000_000)],
                                              months=[("2026-06", 4_000_000, "끝남"), ("2026-10", 1_000_000, "정산 중(일부 비율 배분)")],
                                              prods=[("보냉백 YG1", 300, 2_000_000), ("보냉백 BG1", 100, 1_000_000)]))
        ws = _assert_page(_one(Path(d) / "o.xlsx", db[DOC_A], pf))
        c = _cells(ws)
        result = 3_000_000 + 1_000_000 + 500_000 + 2_000_000
        assert (_v(ws, "A5"), _v(ws, "F5"), _v(ws, "P5")) == (10_000_000, result, 10_000_000 - result)
        assert abs(_v(ws, "K5") - result / 10_000_000) < 1e-12                            # 분모 = 계약금액(수익금 빈 칸)
        assert "없음" in str(_right_of(ws, _find(c, "목표수익률 · 목표수익금"), "F"))
        assert _v(ws, "F" + str(ws[_find(c, "목표 정산 총액", 12)].row)) == 10_000_000
        # 판매 요약(왼쪽)과 정산 요약(오른쪽) 따로 — 판매금액은 실적에 더하지 않음
        assert ws["A" + str(ws[_find(c, "쿠팡 판매 요약")].row)].value == "쿠팡 판매 요약"
        assert _find(c, "쿠팡 정산 요약").startswith("L")
        note = ws[next(k for k, v in c.items() if isinstance(v, str) and v.startswith("정산 대상 상품 · 판매 기간"))]                                            # 판매 요약 밑 안내 = 줄바꿈 두 줄이 다 보이는 높이
        assert note.alignment.wrap_text and (ws.row_dimensions[note.row].height or 15) >= 24, ws.row_dimensions[note.row].height
        assert _right_of(ws, _find(c, "판매금액"), "E") == 5_000_000
        assert _right_of(ws, _find(c, "판매수량"), "E") == 400
        settle = {k: _right_of(ws, _find(c, k, 12), "Q") for k in ("입금 완료", "입금 예정", "보류", "정산 기준 실적")}
        assert settle == {"입금 완료": 3_000_000, "입금 예정": 1_000_000, "보류": 500_000, "정산 기준 실적": result}, settle
        assert _right_of(ws, _find(c, "보상 (쿠팡 화재 보상금)"), "Q") == 2_000_000
        assert _bar(ws) == round(result / 10_000_000 * 20) == 13                           # 도달율 막대 = 20칸 중 비율만큼(0.65 × 20)
        assert _v(ws, "A8") == "목표 도달율  65.0%" and _v(ws, "F10") == f"{result:,}원 / 10,000,000원"
    print("test_sheet OK")


def test_sheet_goal() -> None:
    """목표수익금이 있는 계약 = 분모 계약금액 + 수익금 · 실적 0 · 막대 0칸."""
    from coupang_analytics import settlement_seldoc_source as SS
    with tempfile.TemporaryDirectory() as d:
        db = SS.load_contracts(make_db(Path(d) / "db.xlsx"))
        empty = SS.Perf(label="x", aid="da1", period="", done=0, due=0, hold=0, total=0, extras=[], months=[], products=[])
        ws2 = _one(Path(d) / "o2.xlsx", db[DOC_B2], empty).worksheets[1]
        assert (_v(ws2, "A5"), _v(ws2, "F5"), _v(ws2, "K5"), _v(ws2, "P5")) == (18_000_000, 0, 0, 18_000_000)
        c2 = _cells(ws2)
        assert _right_of(ws2, _find(c2, "목표수익률 · 목표수익금"), "F") == "12.5%  ·  2,000,000원"
        assert _bar(ws2) == 0
    print("test_sheet_goal OK")


def test_cli() -> None:
    from coupang_analytics import settlement_seldoc_groups as G
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        db = make_db(base / "db.xlsx")
        st, gs, out = base / "위탁", base / "상품군", base / "out"
        st.mkdir()
        gs.mkdir()
        make_statement(G.group_path(st, "ga1", DOC_A), "가나상사 (대표 김가나)", "ga1", 3_000_000, 1_000_000, 0,
                       months=[("2026-06", 4_000_000, "끝남")], prods=[("보냉백 YG1", 300, 4_000_000)])
        make_statement(st / "정산서_다라커머스_이다라_da1_관리상품.xlsx", "다라커머스 (대표 이다라)", "da1", 9, 9, 0)
        for doc, done in ((DOC_B1, 1_000_000), (DOC_B2, 2_000_000), (DOC_ZS, 700_000)):
            make_statement(G.group_path(gs, "da1", doc), "다라커머스 (대표 이다라)", "da1", done, 0, 0)
        argv = ["make", "--statements", str(st), "--group-statements", str(gs), "--db", str(db), "--out", str(out),
                "--basis", "2026-11-03", "--issued", "2026-11-12", "--accounts", "ga1,da1"]
        code, log = _run(argv + ["--seldoc-inputs", str(make_inputs(base, None))])
        assert code == 1 and "시작 전 중단" in log, log                                   # 판정표 없음
        (base / "입력_셀독" / "사업자_대응표.csv").unlink()
        (base / "입력_셀독").rmdir()
        inp = make_inputs(base, JUDGE)
        code, log = _run(argv + ["--seldoc-inputs", str(inp)])
        assert code == 1 and "시작 전 중단" in log and DOC_B3[:8] in log, log            # 판매 없는 계약도 상품군 정산서가 있어야 함
        make_statement(G.group_path(gs, "da1", DOC_B3), "다라커머스 (대표 이다라)", "da1", 0, 0, 0)
        assert not out.exists()                                                          # 중단 = 파일 안 만듦
        code, log = _run(argv + ["--seldoc-inputs", str(inp)])
        assert code == 0, log
        files = sorted(out.glob("셀독정산서_*_20261103기준_*.xlsx"))
        assert len(files) == 2, files                                                    # 계약자 1명 = 1파일(D-492) · 계약 5건(제로셀 포함 D-397)
        got = _dates(files)
        assert got == {"2026-05-14": 4_000_000, "2026-01-09": 700_000, "2026-03-27": 1_000_000, "2026-06-09": 2_000_000,
                       "2026-05-21": 0}, got
        bad = json.loads(json.dumps(JUDGE))
        bad["계약"]["dddddddd-0000-0000-0000-000000000009"] = {"계정ID": "ga1", "판정": "대상", "근거": "x"}
        (inp / "셀독_계약상품군_판정.json").write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
        code, log = _run(argv + ["--seldoc-inputs", str(inp)])
        assert code == 1 and "계약 못 찾음" in log, log
    print("test_cli OK")


# ── 7. 읽는 칸 이름 = 위탁정산서 코드가 쓰는 이름(이름이 바뀌면 여기서 먼저 깨짐) ──
def test_labels_match_book() -> None:
    from coupang_analytics import settlement_seldoc_source as SS
    from coupang_analytics import settlement_statement_book as BK
    src = inspect.getsource(BK)
    for label in SS.BOOK_LABELS:
        assert f'"{label}' in src, label
    print("test_labels_match_book OK")


def _dates(files) -> dict:
    """계약 시트마다 {계약 체결일(F13): 실적(F5)}."""
    return {ws["F13"].value: ws["F5"].value for ws in _sheets(files)}


def test_batch_shape() -> None:
    """run_job 꼴 = {"ok","skipped","files","abort"} · 기본 입력 위치(--db·--seldoc-inputs 없이) · 손 실행과 같은 5장."""
    from coupang_analytics import statement_jobs_seldoc as JOB
    with tempfile.TemporaryDirectory() as d:
        opts = _batch_dir(Path(d))
        logs: list = []
        res = JOB.run_job(opts, logs.append)
        assert {"ok", "skipped", "files", "abort"} <= set(res) and res["abort"] is None, res
        assert all(isinstance(x, str) for x in res["ok"] + res["files"]) and res["skipped"] == [], res
        assert sorted(res["ok"]) == sorted(f"{a}:{x}" for a, x in (("ga1", DOC_A), ("da1", DOC_ZS), ("da1", DOC_B1), ("da1", DOC_B2), ("da1", DOC_B3)))
        assert len(res["files"]) == 2 and all(Path(f).is_file() and Path(f).parent == opts["out"] for f in res["files"])   # 계정마다 1개(D-492)
        assert [s["id"] for s in res["sheets"]] == res["ok"] and {s["file"] for s in res["sheets"]} == set(res["files"]), res["sheets"]
        assert _dates(res["files"]) == {"2026-05-14": 4_000_000, "2026-01-09": 700_000, "2026-03-27": 1_000_000, "2026-06-09": 2_000_000,
                                        "2026-05-21": 0}
        assert any("셀독 정산서 파일 2개(계약 5장)" in x for x in logs), logs
        auto = JOB.run_job({**opts, "accounts": None, "out": Path(d) / "out2"}, logs.append)    # 계정 안 줌 = 판정표·이름 후보 계정 전부
        assert auto["abort"] is None and len(auto["files"]) == 2 and len(auto["ok"]) == 5, auto
    print("test_batch_shape OK")


def test_batch_isolate() -> None:
    """판정 없는 계약 1건·규칙 밖 후보·결정 대기·위탁정산서 없음 → 그 계약만 skipped · 나머지 생성(strict 손 실행 = 아무것도 안 만듦)."""
    from coupang_analytics import statement_jobs_seldoc as JOB
    from coupang_analytics import settlement_seldoc_groups as G
    judge = json.loads(json.dumps(JUDGE))
    del judge["계약"][DOC_B3]                                                 # da1 계약 하나 판정 없음
    with tempfile.TemporaryDirectory() as d:
        opts = _batch_dir(Path(d), judge)
        strict = JOB.run_job({**opts, "strict": True}, lambda _m: None)
        assert strict["abort"] and "시작 전 중단" in strict["abort"] and DOC_B3 in strict["abort"] and strict["files"] == [], strict
        assert not opts["out"].exists()                                       # 중단 = 파일 안 만듦(손 실행 그대로)
        res = JOB.run_job(opts, lambda _m: None)
        assert res["abort"] is None, res
        why = _reasons(res)
        assert list(why) == [f"da1:{DOC_B3}"] and "판정 없음" in why[f"da1:{DOC_B3}"], why
        assert _dates(res["files"]) == {"2026-05-14": 4_000_000, "2026-01-09": 700_000, "2026-03-27": 1_000_000, "2026-06-09": 2_000_000}
    # 한 계약 계정에 미확정 후보(규칙 밖 유형)가 있음 = 계약 수를 모름 → 계정 전체 숫자를 그 계약에 몰지 않음(상품군 정산서만)
    odd = CONTRACTS + [_contract("eeeeeeee-0000-0000-0000-000000000001", "물품 공급(납품) 계약", "2026-01-01", None, "가나상사", "", 1)]
    with tempfile.TemporaryDirectory() as d:
        opts = _batch_dir(Path(d), JUDGE, odd)
        res = JOB.run_job(opts, lambda _m: None)
        why = _reasons(res)
        assert "소유자 결정 대기(규칙 밖 유형 확정)" in why["ga1:eeeeeeee-0000-0000-0000-000000000001"], why
        assert "위탁정산서 계약 1장 없음" in why[f"ga1:{DOC_A}"], why                     # 위탁정산서(계정 전체)로 만들지 않음
        assert len(res["files"]) == 1 and len(res["ok"]) == 4 and all("가나" not in Path(f).name for f in res["files"]), res
    # 판정표 '확인 필요' + 결정대기 = '확인 필요 — 소유자 결정 대기(항목)' 로 건너뜀 · 결정대기 없는 '확인 필요' = 알림만(예전처럼 뺌)
    judge = json.loads(json.dumps(JUDGE))
    judge["계약"][DOC_ZS] = {"계정ID": "da1", "판정": "확인 필요", "판정_원래": "대상", "결정대기": "투자형 양식", "근거": "x"}
    judge["계약"][DOC_B3] = {"계정ID": "da1", "판정": "확인 필요", "근거": "계정 매칭 불확실"}
    with tempfile.TemporaryDirectory() as d:
        opts = _batch_dir(Path(d), judge)
        os_ = G.group_path(Path(opts["statements"]), "ga1", DOC_A)
        os_.unlink()                                                          # ga1 위탁정산서 없음(정산 받기 실패 계정) = ga1 만 건너뜀
        res = JOB.run_job(opts, lambda _m: None)
        why = _reasons(res)
        assert why[f"da1:{DOC_ZS}"].startswith("확인 필요 — 소유자 결정 대기(투자형 양식)"), why
        assert why[f"da1:{DOC_B3}"].startswith("확인 필요 — ") and "계정 매칭 불확실" in why[f"da1:{DOC_B3}"], why
        assert "위탁정산서 계약 1장 없음" in why[f"ga1:{DOC_A}"], why
        assert _dates(res["files"]) == {"2026-03-27": 1_000_000, "2026-06-09": 2_000_000}, res
        strict = JOB.run_job({**opts, "strict": True, "out": Path(d) / "o2"}, lambda _m: None)
        assert strict["abort"] and strict["files"] == [], strict              # 결정 대기·위탁정산서 없음 = 손 실행은 중단
    print("test_batch_isolate OK")


def test_batch_groups_isolate() -> None:
    """상품군 정산서를 이번에 만들 때 그 입력을 못 읽음 = 계약 여럿 계정만 skipped · 한 계약 계정은 생성 · 옛 상품군 파일을 쓰지 않음."""
    from coupang_analytics import settlement_seldoc_groups as G
    from coupang_analytics import statement_jobs_seldoc as JOB
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        opts = _batch_dir(base)
        miss = base / "없는입력"
        res = JOB.run_job({**opts, "groups": {"managed_output": miss, "settle_dir": miss, "stats": miss / "s.xlsx", "inputs": miss}},
                          lambda _m: None)
        assert res["abort"] is None, res
        why = _reasons(res)
        assert sorted(why) == sorted(f"da1:{x}" for x in (DOC_ZS, DOC_B1, DOC_B2, DOC_B3)), why
        assert all("상품군 정산서 못 만듦" in v for v in why.values()), why
        assert _dates(res["files"]) == {"2026-05-14": 4_000_000}, res        # group_statements 의 옛 파일은 안 씀
        bad = JOB.run_job({**opts, "groups": {"모름": 1}, "out": base / "o2"}, lambda _m: None)
        assert bad["abort"] and "상품군 인자" in bad["abort"], bad
    # 상품 배정 — 미확정(held) 같은 계정 계약에 배정된 상품 = 통과(파일은 안 만듦) · 결정 대기 상품 = 사유 그대로
    judged = {"P1": {"문서ID": DOC_B1}, "P2": {"문서ID": DOC_B2}, "P9": {"문서ID": None, "판정": "확인 필요", "결정대기": "나머지 상품 배정 규칙"}}
    assert G.assign({"P1", "P2"}, judged, [DOC_B1, DOC_B2]) == {DOC_B1: {"P1"}, DOC_B2: {"P2"}}
    msg = _raises(G.assign, {"P1", "P9", "P4"}, judged, [DOC_B1, DOC_B2], word="소유자 결정 대기(나머지 상품 배정 규칙)")
    assert "P4 상품군 판정 없음" in msg and "P9" in msg, msg                  # 문제 상품 전부를 한 번에
    print("test_batch_groups_isolate OK")


def test_batch_abort() -> None:
    """입력 자체가 없을 때만 abort — 판정표·대응표·계약 DB 사본 없음 · DB 사본 2개 · '관리대상' 칸 없음 · root 모름 · 날짜 틀림."""
    from coupang_analytics import statement_jobs_seldoc as JOB
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        opts = _batch_dir(base, None)                                         # 판정표 없음
        inp = JOB.default_inputs(base)
        res = JOB.run_job(opts, lambda _m: None)
        assert res["abort"] and "판정표" in res["abort"] and not res["files"] and not opts["out"].exists(), res
        (inp / "셀독_계약상품군_판정.json").write_text(json.dumps(JUDGE, ensure_ascii=False), encoding="utf-8")
        db = inp / "계약서_정밀분석_DB_전수_v6.xlsx"
        db.rename(base / "옮김.xlsx")
        cases = [("계약 DB 사본", {}), ("root", {"root": None}), ("계약 DB", {"db": base / "없음.xlsx"}), ("ValueError", {"basis": "2026-13-01", "db": base / "옮김.xlsx"})]
        for word, extra in cases:
            res = JOB.run_job({**opts, **extra}, lambda _m: None)
            assert res["abort"] and word in res["abort"] and res["abort"].startswith("시작 전 중단") and not res["files"], (word, res)
        make_db(inp / "계약서_정밀분석_DB_전수_v5.xlsx")
        make_db(inp / "계약서_정밀분석_DB_전수_v6.xlsx")
        res = JOB.run_job(opts, lambda _m: None)
        assert res["abort"] and "2개" in res["abort"], res                   # 사본이 여럿 = 어느 것인지 모름
        (inp / "계약서_정밀분석_DB_전수_v5.xlsx").unlink()
        old = base / "old.xlsx"
        make_db(old, head=HEAD[:-1])
        res = JOB.run_job({**opts, "db": old}, lambda _m: None)               # --db 덮어쓰기 · '관리대상' 칸 없는 옛 DB = abort
        assert res["abort"] and "관리대상" in res["abort"], res
        (inp / "사업자_대응표.csv").unlink()
        res = JOB.run_job(opts, lambda _m: None)
        assert res["abort"] and "사업자_대응표" in res["abort"], res
        assert not opts["out"].exists()
    print("test_batch_abort OK")


def test_batch_names() -> None:
    """계약자마다 파일 1개(D-492) — 같은 날·같은 첫 품목 계약 = 같은 파일 안 시트 이름 뒤 -2(둘 다 만듦) · 이미 있는 파일 = 그 계정 계약 모두
    skipped(덮어쓰기 금지 · 내용 그대로)."""
    from coupang_analytics import statement_jobs_seldoc as JOB
    twin = "bbbbbbbb-0000-0000-0000-00000000000a"
    rows = CONTRACTS + [_contract(twin, "셀독 상품공급 OEM", "2026-03-27", None, "이다라", None, 5_000_000)]   # B1 과 같은 날·같은 첫 품목
    judge = json.loads(json.dumps(JUDGE))
    judge["계약"][twin] = {"계정ID": "da1", "판정": "대상", "근거": "x"}
    with tempfile.TemporaryDirectory() as d:
        opts = _batch_dir(Path(d), judge, rows)
        wb = openpyxl.load_workbook(JOB.find_db(JOB.default_inputs(Path(d))))
        wb["품목"].append([twin, "f", "수영장 HW1", "수영장", "HW1", 1, 1, 1, None, "1쪽"])
        wb.save(JOB.find_db(JOB.default_inputs(Path(d))))
        from coupang_analytics import settlement_seldoc_groups as G
        make_statement(G.group_path(opts["group_statements"], "da1", twin), "다라커머스 (대표 이다라)", "da1", 5, 0, 0)
        res = JOB.run_job(opts, lambda _m: None)
        assert res["skipped"] == [] and len(res["files"]) == 2 and len(res["ok"]) == 6, res
        names = {s["id"]: s["sheet"] for s in res["sheets"]}
        assert {names[f"da1:{DOC_B1}"], names[f"da1:{twin}"]} == {"260327_수영장_HW1", "260327_수영장_HW1-2"}, names
        assert JOB.book_name("이다라", "2026-11-03", "261112_000000") == "셀독정산서_이다라_20261103기준_261112_000000.xlsx"
    with tempfile.TemporaryDirectory() as d:                                  # 이미 있는 파일(같은 초에 다시 실행 등)
        opts = _batch_dir(Path(d))
        stamp = "261112_101010"
        import coupang_analytics.statement_jobs_seldoc as M
        real = M.datetime

        class _Fixed(real):
            @classmethod
            def now(cls, tz=None):
                return real(2026, 11, 12, 10, 10, 10)
        M.datetime = _Fixed
        try:
            first = JOB.run_job(opts, lambda _m: None)
            target = Path(first["files"][0])
            before = target.read_bytes()
            again = JOB.run_job(opts, lambda _m: None)
        finally:
            M.datetime = real
        assert all(stamp in Path(f).name for f in first["files"]) and len(first["files"]) == 2, first
        assert again["files"] == [] and len(again["skipped"]) == 5, again
        assert all("같은 이름 파일 있음(덮지 않음)" in s["reason"] for s in again["skipped"]), again
        assert target.read_bytes() == before                                  # 덮어쓰지 않음
    print("test_batch_names OK")
