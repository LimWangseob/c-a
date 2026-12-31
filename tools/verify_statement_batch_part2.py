"""정산서 배치 2부 — 실행 때 관리대장 읽기(D-495 · D-498) · 셀독 입력 시작 검사 · 관리대장 계약 계정 사유 줄(T-234 ①③ · T-233).

기대(소유자 12-31 · 원장 D-495·D-498·D-497 ①⑤ · 통제 시작문 T-234):
  관리대장 못 읽음 = 위탁·셀독 정산서 안 만듦 · 상태 '정산서 중단' · 회차 기록 안 씀(같은 회차 다시 돎) · 옛 사본으로 대신 안 함
  읽음 = 배치 폴더 사본 → 위탁·셀독 일 함수에 같은 사본 경로 · 위탁 대응표 = 사본 계정(입력 폴더 ledger.json 없어도 됨)
  셀독 입력 = 계약상품군 판정표 + 계약 DB 사본 정확히 1개 · 관리대장 계약 블록 계정 = 정산서·확인 필요 줄 중 하나(사유 없는 누락 0)
구글·쿠팡·실 일 함수 호출 없음(가짜 읽기 · 가짜 B·D 모듈 = verify_statement_batch_offline 의 틀을 다시 씀).

    python tools/verify_statement_batch_part2.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import verify_statement_batch_offline as B  # noqa: E402  — 같은 가짜 틀(SETTLE_ONLY_READ·REGISTRY_READ 가짜 포함)
from coupang_analytics import registry_snapshot as RS  # noqa: E402
from coupang_analytics import settlement_seldoc_source as SSRC  # noqa: E402
from coupang_analytics import settlement_statement_context as SC  # noqa: E402
from coupang_analytics import settlement_statement_source as SRC  # noqa: E402
from coupang_analytics import statement_batch as SB  # noqa: E402
from coupang_analytics import statement_jobs_seldoc as JS  # noqa: E402

HEAD = ["사업자명", "계정아이디", "상품명", "계약일", "계약종료일", "공급단가", "수량", "계약금", "비고(계약관련)"]
ROWS = [["셀독 관리대장"], HEAD,
        ["가상사", "acc1", "보냉백", "26.12.10", "27.06.08", 6000, 3000, 30000000.0, "7:3구조"],
        ["", "", "물총", None, None, "4,000", "3000개", None, None],                 # 병합 칸(계약일·계약금 빈 칸) = 같은 블록 품목
        ["", "acc1", "선풍기", "26.07.07\n\n26.11.20", "-", "원형테이블\n17,690원", "840개\n추가", "14,859,600\n+18,000,000", ""],
        ["나상사", "acc2", "가방", None, None, "1500", "1500", None, None],             # 계약일·계약금 없음 = 블록 아님
        ["다상사", "acc3", "장갑", "2026-10-23", "2027-04-21", 7000, 700, "4,900,000", "-"]]


def r1_registry_fail_stops_batch():
    print("[R1] 관리대장 못 읽음(3번) = 정산서 안 만듦 · 상태 중단 · 회차 기록 없음 → 읽히면 같은 회차 다시 돎(D-498)")
    B.CALLS.clear()
    tries: list = []

    def boom():
        tries.append(1)
        raise ConnectionError("합성 구글 끊김")
    with B._workdir():
        B._inputs()
        key = "2026-12-31T01:30:00"
        B._done(key)
        got = B._patched([(SB, "REGISTRY_READ", boom), (SB, "REGISTRY_WAIT_SEC", 0)], lambda: B._batch(key))
        assert got == 1 and len(tries) == SB.REGISTRY_TRIES, (got, tries)
        assert not B.CALLS.get("consignor") and not B.CALLS.get("seldoc") and SB.STATS not in B.CALLS.get("stage", []), B.CALLS
        assert not SB.RECORD.exists(), "멈춘 회차를 기록함(다시 못 돎)"
        assert B._status() == SB.ST_STOP, B._status()
        stat = SB.STATUS.read_text(encoding="utf-8")
        assert "관리대장 못 읽음" in stat and "합성 구글 끊김" in stat, stat
        rep = next(SB.REPORTS.glob("배치보고_*.md")).read_text(encoding="utf-8")
        assert "관리대장 읽기" in rep and "합성 구글 끊김" in rep and "오류 발생" in rep, rep
        assert not list(SB.ROOT_DIR.glob(f"배치_*/{RS.SNAPSHOT}")), "못 읽었는데 사본 생김"
        B.CALLS.clear()
        assert B._batch(key) == 0 and B.CALLS.get("consignor"), B.CALLS               # 같은 회차 = 다시 돎(기록 없었음)
        assert json.loads(SB.RECORD.read_text(encoding="utf-8"))["cycle"] == key
    B.ok("못 읽음 = 3번 시도 뒤 멈춤 · 일 함수·집계 안 돎 · 기록 없음 → 다음 실행이 같은 회차를 돎")


def r2_snapshot_to_jobs():
    print("[R2] 읽은 사본 = 배치 폴더 · 위탁·셀독에 같은 경로 · 입력 폴더 ledger.json 없어도 위탁 입력 통과")
    B.CALLS.clear()
    with B._workdir():
        B._inputs()
        (SB.INPUTS / SC.LEDGER_JSON).unlink()
        key = "2026-12-31T01:30:00"
        B._done(key)
        assert B._batch(key) == 0, B.CALLS
        c, s = B.CALLS["consignor"][0], B.CALLS["seldoc"][0]
        assert c["ledger"] and c["ledger"] == s["ledger"] and Path(c["ledger"]).name == RS.SNAPSHOT, (c["ledger"], s["ledger"])
        snap = json.loads(Path(c["ledger"]).read_text(encoding="utf-8"))
        assert [a["id"] for a in snap["accounts"]] == ["acc1"] and snap["시트"] == "셀독리스트", snap
        rec = json.loads(SB.RECORD.read_text(encoding="utf-8"))
        assert rec["stages"]["registry"]["state"] == SB.OK and "계정 1" in rec["stages"]["registry"]["note"], rec["stages"]["registry"]
        assert rec["stages"]["consignor"]["state"] != SB.STOP, rec["stages"]["consignor"]
    with tempfile.TemporaryDirectory() as d:
        inp = Path(d)
        assert SC.LEDGER_JSON in SC.missing_inputs(inp) and SC.LEDGER_JSON not in SC.missing_inputs(inp, has_ledger=True)
        led = [{"id": "acc7", "label": "새상사", "rep": "김새"}]
        got = SRC.build_map(["김새-새상사-acc7"], led, {}, inp / "없음.csv", inp / "대응표.csv", led_label="관리대장(실행 때 읽음)")
        assert got["김새-새상사-acc7"] == {"대표자": "김새", "사업자": "새상사", "계정ID": "acc7", "출처": "관리대장(실행 때 읽음)"}, got
    B.ok("사본 1개를 위탁·셀독이 같이 씀 · ledger.json 필요 없음 · 새 계정 = 사본으로 대응표(출처 글 '실행 때 읽음')")


def r3_seldoc_input_check():
    print("[R3] 셀독 입력 시작 검사 = 판정표 + 계약 DB 1개(T-234 ③) · DB 2개 = 사유(교체 규칙)")
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "입력_셀독"
        assert "폴더 없음" in SB.seldoc_input_problem(f)
        f.mkdir()
        (f / "사업자_대응표.csv").write_text("x", encoding="utf-8")                  # 옛 검사 = 파일 하나만 있어도 통과했음
        why = SB.seldoc_input_problem(f)
        assert SSRC.JUDGE in why and SSRC.DB_GLOB in why, why
        (f / SSRC.JUDGE).write_text("{}", encoding="utf-8")
        for n in ("계약서_정밀분석_DB_전수_v6.xlsx", "계약서_정밀분석_DB_전수_v11.xlsx"):
            (f / n).write_bytes(b"x")
        why = SB.seldoc_input_problem(f)
        assert "2개" in why and "v6" in why and "v11" in why, why
        (f / "계약서_정밀분석_DB_전수_v6.xlsx").unlink()
        assert SB.seldoc_input_problem(f) == ""
    B.ok("파일 있음만이 아니라 판정표·DB 1개를 이름으로 봄 · 2개 = 어느 것인지 모름 사유")


def r4_contract_blocks():
    print("[R4] 관리대장 계약 블록(D-497 ①⑤) — 병합 칸 품목 이어받기 · '-'·글·여러 값 = 값 없음 · 블록 없는 계정 = 없음")
    assert RS.day_value("26.12.9") == "2026-12-09" and RS.day_value("26.07.07\n\n26.11.20") is None and RS.day_value("-") is None
    assert RS.num_value("14,859,600") == 14859600 and RS.num_value("840개") == 840 and RS.num_value("17,690원") == 17690
    assert RS.num_value("-") is None and RS.num_value("원형테이블\n17,690원") is None and RS.num_value(True) is None
    snap = RS.snapshot(ROWS, None)
    c = snap["contracts"]
    assert sorted(c) == ["acc1", "acc3"], c
    b1, b2 = c["acc1"]
    assert (b1["행"], b1["계약일_값"], b1["계약종료일_값"], b1["계약금_값"], b1["비고"]) == (3, "2026-12-10", "2027-06-08", 30000000, "7:3구조"), b1
    assert [(i["상품명"], i["단가"], i["수량"]) for i in b1["품목"]] == [("보냉백", 6000, 3000), ("물총", 4000, 3000)], b1["품목"]
    assert b2["행"] == 5 and b2["계약일_값"] is None and b2["계약금_값"] is None and b2["계약일"].startswith("26.07.07"), b2
    assert b2["품목"] == [{"상품명": "선풍기", "공급단가": "원형테이블\n17,690원", "단가": None, "수량_글": "840개\n추가", "수량": None}]
    assert c["acc3"][0]["계약금_값"] == 4900000 and c["acc3"][0]["품목"][0]["단가"] == 7000, c["acc3"]
    assert [a["id"] for a in snap["accounts"]] == ["acc1", "acc2", "acc3"]
    strike = [[]] * 6 + [[False, True]]                                               # acc3 계정아이디 취소선 = 해지 → 계약 블록도 뺌
    assert sorted(RS.snapshot(ROWS, strike)["contracts"]) == ["acc1"]
    with tempfile.TemporaryDirectory() as d:
        dest = Path(d) / RS.SNAPSHOT
        try:
            RS.save(dest, lambda: ("셀독리스트", [HEAD], None), tries=2, wait_sec=0, log=lambda m: None)
            raise AssertionError("계정 0 인데 사본을 씀")
        except RS.RegistryReadError as exc:
            assert "계정 0" in str(exc) and not dest.exists(), exc
    B.ok("블록·품목·원문/값 둘 다 · 취소선 계정 뺌 · 계정 0 = 못 읽음(멈춤)")


def r5_seldoc_registry_accounts():
    print("[R5] 관리대장 계약 계정 = 셀독 대상 목록에 빠짐없이 → 계약 DB 에 없으면 위치·이유 '확인 필요'(T-233 · D-494 ④)")
    with tempfile.TemporaryDirectory() as d:
        led = Path(d) / RS.SNAPSHOT
        led.write_text(json.dumps(RS.snapshot(ROWS, None), ensure_ascii=False), encoding="utf-8")
        people = {"acc1": ("가상사", "김가상")}                                         # acc3 = 대응표에 없음
        judge = {"계약": {}, "유형": {}}
        res = JS._Result()
        jobs, _held = JS._plan({"ledger": str(led)}, people, {}, judge, res, lambda m: None)
        assert not jobs
        rows = {r["id"]: r for r in res.skipped}
        assert set(rows) == {"acc1", "acc3"}, rows
        assert rows["acc1"]["kind"] == "확인 필요" and "행 3 계약일 2026-12-10 계약금 30,000,000" in rows["acc1"]["reason"], rows["acc1"]
        assert "행 5 계약일 26.07.07" in rows["acc1"]["reason"] and "계약 DB 갱신" in rows["acc1"]["reason"], rows["acc1"]
        assert "대응표에 없음" in rows["acc3"]["reason"], rows["acc3"]
        res2 = JS._Result()
        JS._plan({}, people, {}, judge, res2, lambda m: None)                             # 사본 없음(손 실행) = 예전 그대로
        assert res2.skipped == [], res2.skipped
    B.ok("관리대장 계약 2계정 = 2줄(사유에 행·계약일·계약금) · 사본 없는 손 실행 = 예전과 같음")


def main() -> int:
    r1_registry_fail_stops_batch()
    r2_snapshot_to_jobs()
    r3_seldoc_input_check()
    r4_contract_blocks()
    r5_seldoc_registry_accounts()
    print("정산서 배치 2부(관리대장 읽기·셀독 입력 검사) 오프라인 검증 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
