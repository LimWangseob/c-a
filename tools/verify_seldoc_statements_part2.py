"""셀독 정산서 검증 — test_batch_inputs_install ~ test_t201_block_contract (11개).

verify_seldoc_statements_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_seldoc_statements_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_seldoc_statements_common import (  # noqa: E402
    CONTRACTS, DOC_A, DOC_B1, DOC_B2, DOC_B3, DOC_ZS, INTERNAL, JUDGE, _assert_page, _batch_dir, _cells,
    _contract, _find, _raises, _reasons, _right_of, _run, make_db, make_inputs)

import inspect
import json
import tempfile
from pathlib import Path
import openpyxl


def test_batch_inputs_install() -> None:
    """셀독 입력 1회 준비 = 복사만(원본 그대로) · 같은 내용 = 그대로 · 다른 내용·다른 DB 사본 = 거부(덮지 않음) · 명령줄 inputs."""
    from coupang_analytics import settlement_seldoc_source as SS
    from coupang_analytics import statement_jobs_seldoc as JOB
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        src = make_inputs(base, JUDGE)
        db = make_db(base / "계약서_정밀분석_DB_전수_v6.xlsx")
        dest = JOB.default_inputs(base / "운용")
        code, log = _run(["inputs", "--from", str(src), "--db", str(db), "--to", str(dest)])
        assert code == 0 and log.count("복사") == 3, log
        assert sorted(p.name for p in dest.iterdir()) == sorted([SS.JUDGE, "사업자_대응표.csv", db.name])
        assert (src / SS.JUDGE).is_file() and db.is_file()                    # 원본 그대로
        assert all(x.startswith("같음") for x in JOB.install_inputs(dest, src, db))
        (src / SS.JUDGE).write_text("{}", encoding="utf-8")
        _raises(JOB.install_inputs, dest, src, db, word="내용이 다름")
        assert json.loads((dest / SS.JUDGE).read_text(encoding="utf-8")) == JUDGE    # 덮지 않음
        v7 = make_db(base / "계약서_정밀분석_DB_전수_v7.xlsx")
        _raises(JOB.install_inputs, dest, src, v7, word="다른 계약 DB 사본")
        _raises(JOB.install_inputs, dest, src, make_db(base / "db.xlsx"), word="이름")
    with tempfile.TemporaryDirectory() as d:                                   # 유형 판정표(소유자 11-24 '제안대로 확정')가 있으면 함께 복사
        base = Path(d)                                                         # (빠지면 규칙 밖 유형의 대상 계약이 안 만들어짐 · T-179 재현)
        src = make_inputs(base, JUDGE)
        (src / SS.TYPES).write_text('{"유형": {"운영대행": {"판정": "대상", "근거": "x"}}}', encoding="utf-8")
        db = make_db(base / "계약서_정밀분석_DB_전수_v6.xlsx")
        dest = JOB.default_inputs(base / "운용")
        JOB.install_inputs(dest, src, db)
        assert SS.load_types(dest) == SS.load_types(src) != {}
        assert all(x.startswith("같음") for x in JOB.install_inputs(dest, src, db))
        (src / SS.TYPES).write_text('{"유형": {}}', encoding="utf-8")
        _raises(JOB.install_inputs, dest, src, db, word="내용이 다름")
    print("test_batch_inputs_install OK")


# ── 9. 소유자 11-24 결정 4건(통제 세션 전달 · 질문 카드 원문) ──
# ① 투자형 = '카드에 약정·지급완료 표시'(도달률 대신 약정·지급 완료·남은 지급) ② 규칙 밖 36유형 = '제안대로 확정'(유형 판정표 · 확인 필요 = 건너뜀)
# ③ "관리대장에도 없는 상품은 오류임. 확인필요 탬에 넣어줘." + "확인필요는 로그를 분석해야 만 인식됨" → skipped 에 상품명·금액·사유
# ④ rladygks0221 = '두 장 다' · 상계 관계는 비고
def test_decision_types() -> None:
    from coupang_analytics import settlement_seldoc_source as SS
    from coupang_analytics import statement_jobs_seldoc as JOB
    e1, e2, e3 = ("eeeeeeee-0000-0000-0000-00000000000" + x for x in "123")
    rows = CONTRACTS + [_contract(e1, "물품 공급(납품) 계약", "2026-01-01", None, "가나상사", "", 1),
                        _contract(e2, "유튜브 광고 영상 제작", "2026-01-02", None, "가나상사", "", 1),
                        _contract(e3, "운영대행", "2026-01-03", None, "가나상사", "", 1)]
    types = {"유형": {"물품 공급(납품) 계약": {"판정": "대상", "근거": "x"}, "유튜브 광고 영상 제작": {"판정": "제외", "근거": "x"},
                      "운영대행": {"판정": "확인 필요", "근거": "x"}}}
    judge = json.loads(json.dumps(JUDGE))
    judge["계약"][e1] = {"계정ID": "ga1", "판정": "대상", "근거": "x"}
    with tempfile.TemporaryDirectory() as d:
        opts = _batch_dir(Path(d), judge, rows)
        inp = JOB.default_inputs(Path(d))
        no = _reasons(JOB.run_job(opts, lambda _m: None))                      # 유형 판정표 없음 = 규칙 밖 3건 그대로 건너뜀(결정 대기)
        assert all(f"ga1:{x}" in no and "규칙 밖 유형 확정" in no[f"ga1:{x}"] for x in (e1, e2, e3)), no
        (inp / SS.TYPES).write_text(json.dumps(types, ensure_ascii=False), encoding="utf-8")
        assert SS.target_kind(SS.load_contracts(JOB.find_db(inp))[e1], SS.load_types(inp)) == "대상"
        res = JOB.run_job({**opts, "out": Path(d) / "o2"}, lambda _m: None)
        why = _reasons(res)
        assert f"ga1:{e2}" not in why, why                                                  # 제외 확정 = 뺌(대상 확정 e1 = 아래 상품군 단계까지 감)
        assert why[f"ga1:{e3}"].startswith("확인 필요 — ") and "유형 판정표 '확인 필요'" in why[f"ga1:{e3}"], why                          # 확인 필요 유형 = 그 계약만 건너뜀
        assert "위탁정산서 계약 1장 없음" in why[f"ga1:{e1}"] and "위탁정산서 계약 1장 없음" in why[f"ga1:{DOC_A}"], why   # ga1 계약 여럿 = 상품군만
        (inp / SS.TYPES).write_text(json.dumps({"유형": {"운영대행": {"판정": "몰라"}}}, ensure_ascii=False), encoding="utf-8")
        bad = JOB.run_job({**opts, "out": Path(d) / "o3"}, lambda _m: None)
        assert bad["abort"] and "유형 판정표" in bad["abort"], bad                           # 모양 틀림 = 중단
    print("test_decision_types OK")


def test_decision_invest_note() -> None:
    from coupang_analytics import statement_jobs_seldoc as JOB
    judge = json.loads(json.dumps(JUDGE))
    judge["계약"][DOC_A].update({"양식": "투자형", "지급완료": 8_000_000, "지급근거": "송금대조 확실 2건"})
    judge["계약"][DOC_B1]["비고"] = "2026-06-19 조기 종료된 계약의 정산종료금액 26,000,000원을 이 계약 계약금에서 상계함"
    with tempfile.TemporaryDirectory() as d:
        res = JOB.run_job(_batch_dir(Path(d), judge), lambda _m: None)
        assert res["abort"] is None and len(res["files"]) == 5, res
        sheets = {openpyxl.load_workbook(f).active["F13"].value: openpyxl.load_workbook(f).active for f in res["files"]}
        ws = sheets["2026-05-14"]                                                         # 투자형 = 카드 약정·지급 완료·지급율·남은 지급
        c = _cells(ws)
        assert (ws["A4"].value, ws["F4"].value, ws["K4"].value, ws["P4"].value) == ("약정 지급 총액", "지급 완료", "지급율", "남은 지급")
        assert (ws["A5"].value, ws["F5"].value, ws["P5"].value) == (10_000_000, 8_000_000, 2_000_000) and abs(ws["K5"].value - .8) < 1e-12
        assert ws["A8"].value == "지급율  80.0%" and "약정 지급 총액" in c.values() and "목표 정산 총액" not in c.values()
        assert _right_of(ws, _find(c, "정산 기준 실적", 12), "Q") == 4_000_000                 # 쿠팡 정산 요약은 그대로(따로 나란히)
        _assert_page(openpyxl.load_workbook(res["files"][0]))
        b1 = sheets["2026-03-27"]
        cb = _cells(b1)
        assert _right_of(b1, _find(cb, "비고"), "F") == judge["계약"][DOC_B1]["비고"] and b1["A4"].value == "목표 정산 총액"
        assert "비고" not in _cells(sheets["2026-06-09"]).values()                          # 비고 없는 계약 = 줄 없음
    judge["계약"][DOC_A].pop("지급완료")
    with tempfile.TemporaryDirectory() as d:
        why = _reasons(JOB.run_job(_batch_dir(Path(d), judge), lambda _m: None))
        assert "투자형인데 판정표 '지급완료' 금액 없음" in why[f"ga1:{DOC_A}"], why            # 지급 완료 모름 = 0 으로 그리지 않음
    print("test_decision_invest_note OK")


def test_decision_products_structured() -> None:
    from coupang_analytics import settlement_seldoc_groups as G
    from coupang_analytics import settlement_seldoc_source as SS
    from coupang_analytics import statement_jobs_seldoc as JOB
    judged = {"P1": {"문서ID": DOC_B1}, "P7": {"상품명": "기저귀가방 CL02", "문서ID": None, "판정": "확인 필요", "사유": "관리대장에 없음(오류)",
                                               "판매금액": 123_000}}
    try:
        G.assign({"P1", "P7", "P8"}, judged, [DOC_B1])
        raise AssertionError("ProductError 안 남")
    except SS.ProductError as exc:
        assert exc.items == [("P7", "확인 필요 — 관리대장에 없음(오류)", "기저귀가방 CL02", 123_000), ("P8", "판정 없음", None, None)], exc.items
    r = JOB._Result()
    r.skip("da1", "", "da1 관리 상품 P7 — 확인 필요 — 관리대장에 없음(오류)", product=("P7", "기저귀가방 CL02", 123_000))
    r.skip("da1", DOC_B1, "da1 계약 … 판정 없음")
    got = r.out()["skipped"]
    assert got[0]["id"] == "da1:상품:P7" and got[0]["kind"] == "확인 필요" and (got[0]["상품명"], got[0]["금액"]) == ("기저귀가방 CL02", 123_000)
    assert "관리대장에 없음(오류)" in got[0]["사유"] and got[0]["doc_id"] is None
    assert got[1]["id"] == f"da1:{DOC_B1}" and got[1]["doc_id"] == DOC_B1 and got[1]["product_id"] is None
    keys = {"id", "reason", "kind", "aid", "doc_id", "product_id", "상품명", "금액", "사유", "account", "contract", "product", "amount"}
    assert all(set(x) == keys for x in got), got
    # 레인 A 약속(D399_레인A 문서 '추가') — 확인 필요 탭 칸 account·contract·product·amount 가 빈 칸이 아님
    assert (got[0]["account"], got[0]["product"], got[0]["amount"]) == ("da1", "기저귀가방 CL02", 123_000), got[0]
    assert (got[1]["account"], got[1]["contract"]) == ("da1", DOC_B1), got[1]
    print("test_decision_products_structured OK")


def test_decision_invest_left_check() -> None:
    """통제 판단 11-24(D-221 ② 소유자 "계약자에게 송부해야 하는데 … 시각적으로 직관적이어야 함" · 시트에 내부용 글자 없음 + D-399
    "성공 계정만 생성"): 투자형 약정−지급 차이의 근거가 없음(판정표 '남은지급확인' = 사유) = 고객용 셀독 정산서를 만들지 않는다 ·
    그 계약만 skipped(kind 확인 필요 · 사유 한 줄) → 확인 필요 탭 · 다른 계약은 그대로 만듦 · 손 실행(strict) = 중단."""
    from coupang_analytics import settlement_seldoc_sheet as SH
    from coupang_analytics import statement_jobs_seldoc as JOB
    judge = json.loads(json.dumps(JUDGE))
    why = "회차 지급액이 약정보다 적은 사유 원문 없음"
    judge["계약"][DOC_A].update({"양식": "투자형", "지급완료": 9_802_000, "남은지급확인": why})
    with tempfile.TemporaryDirectory() as d:
        opts = _batch_dir(Path(d), judge)
        res = JOB.run_job(opts, lambda _m: None)
        assert res["abort"] is None and len(res["files"]) == 4 and f"ga1:{DOC_A}" not in res["ok"], res
        assert all(openpyxl.load_workbook(f).active["F13"].value != "2026-05-14" for f in res["files"]), res["files"]
        for f in res["files"]:                                                    # 만든 정산서 어디에도 내부용 글자 없음
            vals = [str(v) for v in _cells(openpyxl.load_workbook(f).active).values()]
            assert not any(w in v for v in vals for w in INTERNAL), (f, [v for v in vals if any(w in v for w in INTERNAL)])
        row = next(x for x in res["skipped"] if x["id"] == f"ga1:{DOC_A}")
        assert row["kind"] == "확인 필요" and why in row["사유"] and row["doc_id"] == DOC_A and len(res["skipped"]) == 1, res["skipped"]
        strict = JOB.run_job({**opts, "strict": True, "out": Path(d) / "o2"}, lambda _m: None)
        assert strict["abort"] and why in strict["abort"] and strict["files"] == [], strict
    assert "left_check" not in inspect.signature(SH.write).parameters                # 시트에 사유 글자를 쓰는 길 자체가 없음
    judge["계약"][DOC_A].pop("남은지급확인")
    with tempfile.TemporaryDirectory() as d:                                       # 사유 없음 = 남은 지급 금액 그대로(예전과 같음)
        res = JOB.run_job(_batch_dir(Path(d), judge), lambda _m: None)
        ws = next(openpyxl.load_workbook(f).active for f in res["files"] if openpyxl.load_workbook(f).active["F13"].value == "2026-05-14")
        assert ws["P5"].value == 198_000 and res["skipped"] == [], res
    print("test_decision_invest_left_check OK")


def _batch_opts(base: Path, opts: dict) -> dict:
    """배치 실행기(레인 A `statement_batch._job_opts`)가 셀독 단계에 넘기는 칸 그대로 — JSON 으로 건너가 경로 = 글자 · 위탁 단계 결과 = consignor."""
    from types import SimpleNamespace
    from coupang_analytics import statement_batch as SB
    import shutil
    blog = SimpleNamespace(run_id="251125_000000", path=base / "배치.log")
    o = SB._job_opts("2026-11-25", base / "배치_251125_000000", blog, base / "정산" / "정산집계_x.xlsx", {"이다라-다라커머스-da1": "받기 실패"})
    sel = opts["root"] / "output" / "정산서" / "입력_셀독"
    pmap = Path(opts["statements"]) / "사업자_대응표.csv"                       # 위탁 단계가 이번에 쓴 대응표(T-231)
    if not pmap.is_file():
        shutil.copy2(sel / "사업자_대응표.csv", pmap)
    o.update({"managed_output": str(base / "output"), "settle_dir": str(base / "정산"), "inputs": str(base / "입력"),
              "seldoc_inputs": str(sel), "basis": opts["basis"], "issued": opts["issued"], "judge_ai": False,   # 실 키·API 안 건드림
              "out": str(base / "배치_251125_000000" / "seldoc"),
              "consignor": {"ok": ["ga1", "da1"], "skipped": [], "files": [], "abort": None, "state": "정상", "out": str(base / "위탁"),
                            "accounts_dir": str(opts["statements"]), "people_map": str(pmap), "made_accounts": ["ga1", "da1"]}})   # D-470
    return json.loads(json.dumps(o, ensure_ascii=False))


def test_batch_contract() -> None:
    """레인 A 약속(D399_레인A_run_job_입력약속) 그대로 넘겨도 셀독 정산서가 나온다(T-177) — statements = consignor.out · 상품군 = 배치 칸에서 만듦
    (경로 글자 → Path) · 정산 받기 실패 계정 = skipped · 위탁 단계 중단 = abort(옛 동작 = 배치 꼴이면 KeyError 'statements' 로 0장)."""
    from coupang_analytics import settlement_seldoc_groups as G
    from coupang_analytics import statement_jobs_seldoc as JOB
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        opts = _batch_dir(base)
        seen: dict = {}

        def fake_run(args, jobs, judge, out_dir, held, on_log):
            seen["args"] = args
            return [("da1", doc, G.group_path(Path(opts["group_statements"]), "da1", doc), 0) for doc in (DOC_B1, DOC_B2, DOC_ZS, DOC_B3)], {}, {}
        real, G.run = G.run, fake_run
        try:
            bo = _batch_opts(base, opts)
            res = JOB.run_job(bo, lambda _m: None)
            solo = JOB.run_job({k: v for k, v in bo.items() if k not in ("skip_accounts",)} | {"skip_accounts": {}, "out": str(base / "o2")}, lambda _m: None)
        finally:
            G.run = real
        assert res["abort"] is None, res
        a = seen["args"]
        assert all(isinstance(getattr(a, k), Path) for k in ("managed_output", "settle_dir", "stats", "inputs")), a
        assert str(a.stats).endswith("정산집계_x.xlsx") and a.settle_only is None, a   # 사본 안 줌 = 상품군 계산(CTX.load)이 한 번 읽어 출력 폴더에 사본(D-478)
        why = _reasons(res)
        assert "받기 실패" in why["da1"] and not any(x.startswith("da1") for x in res["ok"]), why
        assert len(res["files"]) == 1 and Path(res["files"][0]).parent == Path(bo["out"]), res      # ga1 한 장(위탁 결과 폴더에서)
        assert len(solo["files"]) == 5 and solo["abort"] is None, solo                                # 실패 계정 없으면 5장(상품군도 배치 칸에서)
        for bad in ({"abort": "정산집계 없음"}, {"state": "중단", "out": str(opts["statements"])}, {},
                    {"state": "정상", "out": str(opts["statements"])}):        # 마지막 = 계정별 폴더 칸 없는 꼴 → 옛 자리 안 찾고 중단(D-470)
            got = JOB.run_job({**bo, "consignor": bad, "out": str(base / "o3")}, lambda _m: None)
            assert got["abort"] and "위탁정산서 단계 중단" in got["abort"] and got["files"] == [], got
        assert "계정별 엑셀 폴더 없음" in got["abort"], got
    print("test_batch_contract OK")


def test_t231_batch_people_map() -> None:
    """T-231 재현(12-29 배치 8계정 = 셀독 입력 폴더 옛 대응표에 없어 ok·skipped 어디에도 없음): 배치 셀독 = 같은 배치 위탁 단계가 쓴
    대응표(consignor.people_map)를 읽음 → 옛 사본에 없는 계정도 대상(ok 또는 사유 줄) · 위탁정산서를 만든 계정(made_accounts)이 대응표에 없음 =
    '확인 필요' 줄 · people_map 칸 없음 = abort(옛 사본으로 대신하지 않음)."""
    import csv
    from coupang_analytics import settlement_seldoc_source as SS
    from coupang_analytics import statement_jobs_seldoc as JOB
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        opts = _batch_dir(base)
        bo = _batch_opts(base, opts)
        old = Path(bo["seldoc_inputs"]) / "사업자_대응표.csv"                  # 옛 사본 = da1 만(ga1 빠짐 · 12-29 8계정과 같은 꼴)
        rows = list(csv.reader(old.open(encoding="utf-8-sig", newline="")))
        with old.open("w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows([r for r in rows if "ga1" not in r])
        bo["consignor"]["made_accounts"] = ["ga1", "da1", "zz9"]                 # zz9 = 위탁정산서는 만들었는데 대응표에 없음
        res = JOB.run_job(bo, lambda _m: None)
        no_map = JOB.run_job({**bo, "consignor": {k: v for k, v in bo["consignor"].items() if k != "people_map"},
                              "out": str(base / "o4")}, lambda _m: None)
        jf = Path(bo["seldoc_inputs"]) / SS.JUDGE                               # 12-29 꼴 = 판정표에도 계약 줄 없음(옛 코드 = ga1 줄 0개)
        jf.write_text(json.dumps({**JUDGE, "계약": {k: v for k, v in JUDGE["계약"].items() if k != DOC_A}}, ensure_ascii=False), encoding="utf-8")
        nojudge = JOB.run_job({**bo, "out": str(base / "o5")}, lambda _m: None)
    got = {x["id"]: x for x in nojudge["skipped"]}
    assert nojudge["ok"] == [] and f"ga1 대상 계약 {DOC_A}(2026-05-14 보냉백 OEM 생산공급) 판정 없음" in got[f"ga1:{DOC_A}"]["reason"], got
    assert res["abort"] is None and res["ok"] == [f"ga1:{DOC_A}"] and len(res["files"]) == 1, res     # 옛 사본만 읽으면 ga1 줄 0개
    why = {x["id"]: x for x in res["skipped"]}
    assert "받기 실패" in why["da1"]["reason"], why                                                     # 실패 계정 = 사유 줄 그대로
    assert why["zz9"]["kind"] == "확인 필요" and "zz9 가 사업자 대응표에 없음" in why["zz9"]["reason"], why
    assert set(why) == {"da1", "zz9"}, why
    assert no_map["abort"] and "people_map" in no_map["abort"] and no_map["files"] == [], no_map
    print("test_t231_batch_people_map OK")


def test_groups_judge_marks() -> None:
    """통제 판단 11-24(D-400 ②·③): 판정 '제외' 상품 = 어느 계약에도 안 넣고 계정을 안 막음 · '판정표 갱신 필요' = 대장에 없는데 배정됨/
    '관리대장에 없음'인데 지금 대장에 있음(배정은 그대로)."""
    from coupang_analytics import settlement_seldoc_groups as G
    judged = {"P1": {"문서ID": DOC_B1}, "P2": {"문서ID": None, "판정": "제외", "사유": "맞는 계약 = 제외 유형"},
              "P3": {"문서ID": None, "판정": "확인 필요", "사유": "관리대장에 없음(오류)"}}
    assert G.assign({"P1", "P2"}, judged, [DOC_B1]) == {DOC_B1: {"P1"}}
    assert [x[0] for x in G.unassigned({"P1", "P2", "P3"}, judged, [DOC_B1])] == ["P3"]
    got = G.stale({"P1", "P2", "P3"}, judged, {"P3"})
    assert [(p, why.startswith("판정표 갱신 필요")) for p, why, *_ in got] == [("P1", True), ("P3", True)], got
    assert G.stale({"P1", "P3"}, judged, {"P1"}) == [], "어긋남 없음 = 줄 없음"
    # ③ '근거 없음'(확인 필요 + 사유) = 계정을 막지 않고 '계약 미배정' 묶음(판매·금액 있어도 · D-445 · 소유자 11-30 (나)) ·
    # 대장에 없음(오류 D-400 ③)·판정 없음·소유자 결정 대기 = 예전처럼 막음(assign 에서 중단)
    judged.update({"P4": {"문서ID": None, "판정": "확인 필요", "사유": "관리대장에 있음 · 어느 계약 상품인지 근거 없음"},
                   "P5": {"문서ID": None, "판정": "확인 필요", "사유": "x", "결정대기": "y"}})

    def unb(*pids):
        return G.no_basis_pids(G.unassigned(set(pids), judged, [DOC_B1]), judged)
    assert unb("P1", "P2", "P4") == {"P4"}
    assert unb("P3") == unb("P5") == unb("P9") == unb("P1") == set()
    assert unb("P3", "P4") == {"P4"}                                           # 다른 사유 상품(P3)은 assign 에서 그 계정을 막음
    assert G.assign({"P1", "P2", "P4"} - unb("P1", "P2", "P4"), judged, [DOC_B1]) == {DOC_B1: {"P1"}}
    try:
        G.assign({"P1", "P3"}, judged, [DOC_B1])
        raise AssertionError("대장에 없음(오류) 상품은 막아야 함")
    except G.ProductError:
        pass
    print("test_groups_judge_marks OK")


def test_t189_contract_ended_seldoc() -> None:
    """(바) D-427(소유자 2026-11-26 "관리대장에 계정이 없으면 계약 종료인것임") — 계약 종료 계정(지금 관리대장 결과 엑셀에 계정 없음) = 셀독 정산서도
    상품군 정산서도 안 만들고 '확인 필요'·건너뜀 줄도 없음(안내 로그 한 줄) · 지금 대장 계정의 실적 0 계약 = 그대로 만듦(D-406 '실적 0으로 냄')."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_seldoc_groups as G
    from coupang_analytics import settlement_statement_scope as SCOPE
    from coupang_analytics import statement_jobs_seldoc as JOB
    # ① 배치 — 관리기준 폴더의 지금 결과 엑셀에 ga1 만 있음 → da1(계약 4개 · 상품군) = 계약 종료
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        opts = _batch_dir(base)
        mo = base / "관리기준"
        mo.mkdir()
        (mo / SCOPE.MASTER).write_bytes(b"x")
        logs: list = []
        real = SCOPE._ledger_blocks
        SCOPE._ledger_blocks = lambda p: {"ga1": {"1"}}
        try:
            res = JOB.run_job({**opts, "groups": {"managed_output": mo, "settle_dir": mo, "stats": mo / "s.xlsx", "inputs": mo}}, logs.append)
        finally:
            SCOPE._ledger_blocks = real
    assert res["abort"] is None and res["ok"] == [f"ga1:{DOC_A}"] and len(res["files"]) == 1, res
    assert res["skipped"] == [] and res["group_files"] == [], res["skipped"]                   # 계약 종료 = 확인 필요·건너뜀 아님
    assert any("da1" in x and "계약 종료(관리대장에 계정 없음)" in x for x in logs), logs
    # ② 상품군 정산서 입구(G.run)를 바로 불러도 계약 종료 계정은 계산하지 않고 실패 목록에도 안 올림
    jobs = [SimpleNamespace(split=True, aid="da1", contract=SimpleNamespace(doc_id=x, amount=0)) for x in (DOC_B1, DOC_B2)]

    def run_groups(current: set, sc: str = "관리대장 상품") -> tuple:
        ctx = SimpleNamespace(current=current, accts=["이다라-다라커머스-da1"], periods={})
        real = G._base, G.GroupAccount, G.ContractAccount, G.book, G.CTX.load, G.SCOPE.inventory, G.ledger_pids
        G._base = lambda _c, _a: SimpleNamespace(aid="da1", sc=sc, plan_in=None, opt2pid={}, vids=set(), vid_name={}, mnames=set(), marks={},
                                                 result={"mpids": set(), "pay_m": 0})
        G.GroupAccount = G.ContractAccount = lambda _c, _a, _p, _b, _i, _pl=None, _doc="": SimpleNamespace(aid="da1", unmapped=set(), run=lambda: {"pay_m": 0})
        G.book = lambda _c, _a, dest: None
        G.CTX.load, G.SCOPE.inventory, G.ledger_pids = (lambda _a: ctx), (lambda _o: {}), (lambda *_a: set())
        glog: list = []
        try:
            with tempfile.TemporaryDirectory() as d:
                return G.run(SimpleNamespace(managed_output=None), jobs, {}, Path(d), on_log=glog.append), glog
        finally:
            G._base, G.GroupAccount, G.ContractAccount, G.book, G.CTX.load, G.SCOPE.inventory, G.ledger_pids = real
    (made, failed, notes), glog = run_groups({"ga1"})
    assert (made, failed) == ([], {}) and not notes.get("da1"), (made, failed, notes)
    assert any("da1" in x and "계약 종료" in x for x in glog), glog
    (made, failed, _n), _g = run_groups({"da1"})
    assert [x[1] for x in made] == [DOC_B1, DOC_B2] and failed == {}, (made, failed)           # 지금 대장 계정 = 실적 0 이어도 만듦
    print("test_t189_contract_ended_seldoc OK")


def test_t201_inherit_same_listing() -> None:
    """T-201 ④(D-444 · D-107 원리): 판정표에 없는 관리 상품이 이미 판정된 상품과 같은 노출상품ID 면 그 판정(대상·확인 필요·제외)을 이어받음 ·
    같은 노출의 판정이 서로 다르면 안 이어받음(판정 없음 그대로) · 이미 있는 판정은 안 바꿈 · 판정표 키가 노출상품ID 인 것도 같은 노출로 셈."""
    from coupang_analytics import settlement_seldoc_groups as G
    judged = {"P1": {"상품명": "스탠드", "문서ID": DOC_B1, "근거": "품목 원문"},
              "P3": {"문서ID": None, "판정": "확인 필요", "사유": "계약 둘 · 품목 근거 없음"},
              "P5": {"문서ID": DOC_B1}, "P6": {"문서ID": "DOC-OTHER"},
              "P7": {"문서ID": None, "판정": "제외", "사유": "제외 유형"},
              "E5": {"문서ID": DOC_B1, "근거": "노출상품ID 키"}}
    vp = {"v1": "P1", "v2": "N1", "v3": "N2", "v4": "P3", "v5": "N3", "v6": "P5", "v7": "P6", "v8": "N4", "v9": "N5",
          "v10": "N7", "v11": "P7"}
    expose = {"v1": "E1", "v2": "E1", "v3": "E2", "v4": "E2", "v5": "E3", "v6": "E3", "v7": "E3", "v8": "E4", "v9": "E5",
              "v10": "E7", "v11": "E7"}
    managed = {"P1", "N1", "N2", "N3", "N4", "N5", "N7", "E1"}
    got, log = G.inherit(managed, judged, vp, expose)
    assert got["N1"]["문서ID"] == DOC_B1 and "E1" in got["N1"]["근거"] and "P1" in got["N1"]["근거"], got["N1"]
    assert got["E1"]["문서ID"] == DOC_B1, "노출상품ID 가 관리 상품 번호로 나와도 같은 노출"
    assert got["N2"]["판정"] == "확인 필요" and got["N2"]["사유"] == "계약 둘 · 품목 근거 없음" and got["N2"]["문서ID"] is None
    assert got["N5"]["문서ID"] == DOC_B1, "판정표 키 = 노출상품ID"
    assert got["N7"]["판정"] == "제외"
    assert "N3" not in got and "N4" not in got, "판정이 갈리거나 같은 노출 판정이 없으면 안 이어받음"
    assert got["P1"] is judged["P1"] and "N1" not in judged, "원래 판정표는 그대로(복사본에만 더함)"
    assert len(log) == 5 and all("이어받음" in x for x in log), log
    assert [x[0] for x in G.unassigned(managed, got, [DOC_B1])] == ["N2", "N3", "N4"], "이어받은 '확인 필요'는 사유와 함께 남음"
    assert G.inherit(managed, judged, vp, {}) == (judged, []), "노출상품ID 자료 없음 = 이어받기 없음"
    print("test_t201_inherit_same_listing OK")


def _pend_rg(tmp: Path, opts: dict, mine: set, judge: set | None) -> tuple:
    """로켓그로스 정산 예정 한 주(2026-11-02~08 · 판매 70,000 · 정산대상 49,000)를 PEND.split 으로 나눈 (관리 판매, 관리 정산, 확인 필요 사유)."""
    from types import SimpleNamespace as NS
    from coupang_analytics import settlement_statement_pending as PEND
    ctx = NS(basis="2026-11-30", daily={}, periods={"x1": {"M:2026-11": {"옵션": {v: {"구분": PEND.RG, "판매금액": a} for v, a in opts.items()}}}},
             base=tmp)
    acct = NS(ctx=ctx, aid="x1", acct="x1", files=[], is_mv=lambda v: v in mine, judge_mv=None if judge is None else (lambda v: v in judge),
              daily={}, periods=ctx.periods["x1"], orders={},          # 계정 자료 보기(D-471 · 계약일 없음 = 원본)
              u=[(PEND.RG, "2026-11", 70_000.0, 49_000.0, "정상", "", [("2026-11-02", "2026-11-08", 70_000.0, 49_000.0)])])
    (x,) = PEND.split(acct)
    return round(x[4]), round(x[5]), x[7]


def test_t201_group_pending_sum() -> None:
    """T-201 ④(나) nicoable 실측(묶음 합 −33,672): 로켓그로스 정산 예정분 관리 몫 '0~100% 밖 = 확인 필요'(D-269 ②)를 묶음마다 따로 판정하면
    계정은 넣는 금액을 음수 묶음은 0 으로 둠 → 계약 묶음 + 미배정 + 제외 ≠ 계정(D-155 ① 상품군 = 같은 규칙으로 범위만 바꿔 직접 합산 · D-445 묶음 합 = 계정 G).
    기대: 확인 필요 판정 = 계정 전체 관리로 한 번(묶음은 그 판정을 따름) · 나누는 몫 = 묶음 옵션 그대로 → 묶음 합 = 계정."""
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        # ① 계정 관리 a+b = 300−50 = 250 / 350(범위 안) · 묶음 {b} 혼자 = −50(범위 밖) → 묶음도 계정 판정을 따라 음수 몫 그대로
        opts, acc = {"a": 300.0, "b": -50.0, "c": 100.0}, {"a", "b"}
        whole = _pend_rg(tmp, opts, acc, None)
        parts = [_pend_rg(tmp, opts, {v}, acc) for v in ("a", "b")]
        assert whole[2] == "" and all(p[2] == "" for p in parts), (whole, parts)
        assert (sum(p[0] for p in parts), sum(p[1] for p in parts)) == whole[:2] == (50_000, 35_000), (whole, parts)
        assert parts[1][:2] == (-10_000, -7_000), parts                  # 음수 묶음 = 음수 몫(0 으로 두지 않음)
        # ② 계정 관리 a+b = 130 / 50(260% · 범위 밖 = 확인 필요) · 묶음 {a} 혼자 = 30/50(범위 안) → 묶음도 확인 필요(계정과 같이 0)
        opts = {"a": 30.0, "b": 100.0, "c": -80.0}
        whole = _pend_rg(tmp, opts, acc, None)
        parts = [_pend_rg(tmp, opts, {v}, acc) for v in ("a", "b")]
        assert whole[2] and all(p[2] for p in parts) and all(p[:2] == (0, 0) for p in parts), (whole, parts)
        # 묶음 계산(GroupAccount)은 계정 전체 관리 판정을 넘김 · 위탁정산서(Account)는 자기 판정(None)
        from types import SimpleNamespace as NS
        from coupang_analytics import settlement_seldoc_groups as G
        from coupang_analytics.settlement_statement_deduct import Account
        base = NS(vids={"a"}, vid_name={}, mnames=set(), marks={}, opt2pid={})            # 계정 전체 관리 = a
        g = G.GroupAccount(NS(), "x1", {"P1"}, base, {})
        assert Account.judge_mv is None and g.judge_mv("a") and not g.judge_mv("z"), "묶음 = 계정(base) 관리 판정 · 위탁정산서 = 자기 판정"
    print("test_t201_group_pending_sum OK")


def test_t201_block_contract() -> None:
    """D-447(소유자 11-30 '넣어줘'): 근거 없는('확인 필요') 관리 상품 = 관리대장 블록 '계약금'과 계약금액이 같은 이 계정 계약이 딱 하나면 그 계약 ·
    0개·2개 이상·빈칸 = 계약 미배정 그대로 · 판정표에 사람이 정한 판정이 먼저 · 블록 = 계약금 병합 칸(값은 맨 위 칸만) = 같은 계정 안 위 칸 이어받기."""
    from coupang_analytics import input_list as IL
    from coupang_analytics import match_anchor as MA
    from coupang_analytics import pipeline_sales as PS
    from coupang_analytics import settlement_seldoc_groups as G
    # ① 관리대장 읽기 — 병합 블록(아래 칸 빈값) 이어받기 · 새 블록 값 · 다른 계정은 이어받지 않음 · 글자/숫자 금액 같은 꼴
    grid = [["사업자명", "계정아이디", "상품명", "계약금"],
            ["가나상사", "acc1", "기저귀가방 CL01", "13,195,000"], ["", "", "기저귀가방 CL02", ""],
            ["", "", "전동물총 TTGW03", 13224500.0], ["", "", "전동물총 TTGW04", None],
            ["다라커머스", "acc2", "샌들", ""], ["", "", "밥솥", "협의 중"]]
    il = IL.parse_input_rows(grid)
    got = {(a.account_id, p.name): p.contract_amount for a in il.accounts for p in a.products}
    assert got == {("acc1", "기저귀가방 CL01"): "13195000", ("acc1", "기저귀가방 CL02"): "13195000",
                   ("acc1", "전동물총 TTGW03"): "13224500", ("acc1", "전동물총 TTGW04"): "13224500",
                   ("acc2", "샌들"): "", ("acc2", "밥솥"): "협의 중"}, got
    # ② 앱 ① 매칭 결과 저장 때 {VID: 블록 계약금} 을 계정별로 남김(빈 계약금 VID 뺌 · 다른 계정 보존)
    with tempfile.TemporaryDirectory() as d:
        anchor = Path(d) / MA.ANCHOR_FILE
        MA.save_ledger_amounts("acc0", {"v0": "1"}, anchor.with_name(MA.LEDGER_AMOUNT_FILE))
        a1 = il.accounts[0]
        tracked = [IL.Product("쿠팡명 CL01", [IL.Option("", ["v1", "v2"])], ledger_name="기저귀가방 CL01"),
                   IL.Product("쿠팡명 TTGW03", [IL.Option("", ["v3"])], ledger_name="전동물총 TTGW03"),
                   IL.Product("대장에 없는 이름", [IL.Option("", ["v9"])], ledger_name="없음")]
        PS._save_match_result(a1, tracked, anchor, print)
        saved = json.loads(anchor.with_name(MA.LEDGER_AMOUNT_FILE).read_text(encoding="utf-8"))
        assert saved == {"acc0": {"v0": "1"}, "acc1": {"v1": "13195000", "v2": "13195000", "v3": "13224500"}}, saved
    # ③ 판정 — 일치 1개 = 그 계약 · 0개 · 2개 이상 · 빈칸 · 블록 계약금 여럿 = 못 정함(사유)
    vp = {"v1": "P1", "v2": "P2", "v3": "P3", "v4": "P4", "v5": "P5", "v6": "P5", "v7": "P6"}
    amounts = {"v1": "13195000", "v2": "9", "v4": "13224500", "v5": "1", "v6": "2", "v7": "협의 중"}
    doc_amt = {DOC_B1: 13_195_000, DOC_B2: 13_224_500, DOC_B3: 13_224_500}
    got, miss = G.block_contracts({"P1", "P2", "P3", "P4", "P5", "P6"}, vp, amounts, doc_amt)
    assert got == {"P1": (DOC_B1, "13195000")}, got
    assert miss == {"P2": "관리대장 블록 계약금 9 = 같은 금액 이 계정 계약 0개", "P3": "관리대장 블록 계약금 빈칸",
                    "P4": "관리대장 블록 계약금 13224500 = 같은 금액 이 계정 계약 2개", "P5": "관리대장 블록 계약금 여럿(1, 2)",
                    "P6": "관리대장 블록 계약금 협의 중 = 같은 금액 이 계정 계약 0개"}, miss
    # ④ 배정 = 근거 없는 상품만(사람 판정 P9 는 그대로) · 판정표 원본 안 바꿈 · 자료 없음 = 배정 안 함 + 로그
    judged = {"P1": {"판정": "확인 필요", "사유": "계약 둘"}, "P9": {"문서ID": DOC_B2, "근거": "품목 원문"}}
    log: list = []
    left, out, why = G._by_block("da1", {"P1", "P3"}, judged, vp, amounts, doc_amt, log.append)
    assert left == {"P3"} and out["P1"]["문서ID"] == DOC_B1 and "13,195,000" in out["P1"]["근거"] and out["P9"] is judged["P9"], out
    assert judged["P1"].get("문서ID") is None and why == {"P3": "관리대장 블록 계약금 빈칸"} and len(log) == 1, (judged, why, log)
    assert G.assign({"P1", "P9"}, out, [DOC_B1, DOC_B2]) == {DOC_B1: {"P1"}, DOC_B2: {"P9"}}
    log.clear()
    assert G._by_block("da1", {"P1"}, judged, vp, None, doc_amt, log.append) == ({"P1"}, judged, {}) and "없음" in log[0], log
    print("test_t201_block_contract OK")
