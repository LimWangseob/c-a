"""샵마인 비번 ↔ 관리대장 동기화 오프라인 검증 — 실 서버·실 자격 없이 결정적(D-195).

덮는 범위: ①DPAPI 왕복(store_login/load_login·평문 비노출) ②응답 필드 탐색(인증키·레코드 리스트·필드명·비번 추출)
③관리대장 비번 열 탐지·열 문자 ④대조 분류(같음/다름/샵마인에만/대장에만/빈 비번) ⑤갱신 계획(빈 값 제외·여러 줄 통일)
⑥되쓰기(구글시트 셀·credstore 갱신·값2 비움) ⑦end-to-end(리포트에 비번 값 없음·요약 숫자). 비번 평문은 어디에도 안 남는다.
T-160 안전장치(D-455 로 바뀜 — 자격 없음 = 매 실행 ❌) · 샵마인 값 = 24시간 안 쿠팡 거부값이면 대장 안 덮음 · 리포트 '샵마인=대장' 값1/값2 ·
되쓴 뒤 비밀번호 후보 다시 반영(on_applied) · 앱 훅 연결.
D-389(소유자 2026-11-23 '내가 별도 작업 없이 진행되도록 수정해줘'): 설정 탭 입력 = make_login(CLI 와 같은 함수·D-196 기본값) ·
discover 자동(필드 대소문자·0건·없음) · 샵마인 로그인 거부 = 표시 후 다시 입력 전까지 재시도 안 함 ·
D-455: 첫 동기화 날부터 반영 · 실행 시작마다 1번(앱 대장 읽기·정산 회차) · 못 함 = ❌(앱 종합·빨간 안내·정산 회차 종합) ·
⑤ 대장 값 = 지난 로그인 성공값이고 샵마인 값은 아니면 대장 안 덮음 · 설정 탭 화면(비번 칸 가림·값 미노출).
D-456: '샵마인에만(대장 없음)' 정산 계정 = 원장(셀독원장 모든 줄+계정이력 · 정산전용계정 칸)·정산 로그인 후보 갱신 ·
안전장치 3종 · 원장 파일 안 백업 탭 먼저 · 줄 추가 없음 · 원장 실패 = 관리대장 반영 유지+❌ · 앱·정산 같은 함수.

    python tools/verify_shopmine_sync_offline.py
"""
from __future__ import annotations

import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

from coupang_analytics import login_today as LT  # noqa: E402
from coupang_analytics import settlement_accounts as SA  # noqa: E402
from coupang_analytics import shopmine_sync as sm  # noqa: E402
from coupang_analytics.credstore import CredStore  # noqa: E402

# 결과·리포트·디스크 어디에도 나오면 안 되는 비번 값들
SECRET = "S3cret!login"
SM_VALUES = ["newA", "newD", "oldA", "oldB", "cpw", "dpw1", "dpw2", "fpw"]

HEADER = ["대표자명", "사업자명", "계정아이디", "비밀번호", "상품명"]
# 비번 열 = index 3 → "D". shopA 2줄 같은값 · shopD 2줄 다른값(통일 대상) · shopF 는 샵마인에 없음.
LEDGER_ROWS = [
    HEADER,                                        # row 1
    ["김", "A사", "shopA", "oldA", "상품1"],        # row 2
    ["", "", "shopA", "oldA", "상품2"],             # row 3
    ["이", "B사", "shopB", "oldB", "상품1"],        # row 4
    ["박", "C사", "shopC", "cpw", "상품1"],         # row 5
    ["최", "D사", "shopD", "dpw1", "상품1"],          # row 6
    ["", "", "shopD", "dpw2", "상품2"],               # row 7
    ["정", "F사", "shopF", "fpw", "상품1"],         # row 8
]
SHOPMINE = {
    "shopA": "newA",   # 다름 → 갱신(행 2,3)
    "shopB": "",       # 샵마인 비번 없음 → 건너뜀
    "shopC": "cpw",    # 같음
    "shopD": "newD",   # 다름(d1·d2 둘 다와) → 갱신·통일(행 6,7)
    "shopE": "eee",    # 샵마인에만 → 리포트만
}


def ok(msg):
    print(f"  ✔ {msg}")


class FakeClient:
    def __init__(self):
        self.writes = []
        self.backups = []                       # (source, new_title, 그 시점까지의 쓰기 수)

    def duplicate_sheet(self, source_title, new_title):
        self.backups.append((source_title, new_title, len(self.writes)))   # 쓰기 전이면 셋째=0
        return 999

    def write_values(self, sheet, rows, start, raw=False):
        self.writes.append((sheet, start, rows[0][0], raw))


def test_dpapi_roundtrip():
    with tempfile.TemporaryDirectory() as d:
        store = CredStore(Path(d) / "creds.json")
        creds = {"CompanyId": "co1", "UserId": "", "UserPassword": SECRET,
                 "OsVersion": "Windows", "ShopmineVersion": "", "IdKey": "MarketId", "PwKey": "MarketPassword"}
        sm.store_login(creds, store)
        assert sm.load_login(store) == creds, "DPAPI 왕복 불일치"
        disk = (Path(d) / "creds.json").read_text(encoding="utf-8")
        assert SECRET not in disk, "creds.json 에 평문 비번이 남음(DPAPI 암호화 실패)"
        assert sm.load_login(CredStore(Path(d) / "empty.json")) is None, "미설정이면 None"
    ok("DPAPI 왕복 — 저장/복원 일치 · 디스크 평문 없음 · 미설정 None")


def test_field_discovery():
    assert sm.find_value_by_keyname({"x": {"AuthenticationKey": "K"}}, sm.AUTHKEY_NAMES) == "K"
    assert sm.find_value_by_keyname({"authKey": "K2"}, sm.AUTHKEY_NAMES) == "K2"
    assert sm.find_value_by_keyname({"nope": 1}, sm.AUTHKEY_NAMES) is None
    assert sm.first_record_list([{"MarketId": "a"}]) == [{"MarketId": "a"}]
    assert sm.first_record_list({"data": [{"MarketId": "a"}]}) == [{"MarketId": "a"}]
    assert sm.first_record_list({"n": 1}) == []
    assert sm.masked_keys([{"b": 1, "a": 2}]) == ["a", "b"]
    recs = [{"MarketId": "shopA", "MarketPassword": "p1"}, {"MarketId": " ", "MarketPassword": "x"}]
    assert sm.extract_passwords(recs, "MarketId", "MarketPassword") == {"shopA": "p1"}, "빈 계정ID 제외"
    ok("필드 탐색 — 인증키 중첩/별칭 · 레코드 리스트 · 필드명 · 비번 추출(빈 ID 제외)")


def test_col_letter():
    assert sm._col_letter(0) == "A"
    assert sm._col_letter(3) == "D"
    assert sm._col_letter(26) == "AA"
    assert sm._col_letter(27) == "AB"
    ok("열 인덱스 → A1 문자")


def test_ledger_map():
    cands, pw_col = sm.ledger_password_map(LEDGER_ROWS)
    assert pw_col == "D", f"비번 열 문자 D 기대, 받음 {pw_col}"
    assert sorted(cands) == ["shopA", "shopB", "shopC", "shopD", "shopF"]
    assert {c.password for c in cands["shopA"]} == {"oldA"}
    assert sorted(r for c in cands["shopA"] for r in c.rows) == [2, 3], "shopA = 행 2,3"
    assert len(cands["shopD"]) == 2, "shopD 는 값 2개(d1·d2)"
    assert sm.ledger_password_map([["대표자명", "상품명"]])[1] is None, "비번 열 없으면 None"
    ok("관리대장 비번 열·후보·행 번호")


def test_classify():
    cands, _ = sm.ledger_password_map(LEDGER_ROWS)
    st = dict(sm.classify(SHOPMINE, cands))
    assert st["shopA"] == sm.ST_DIFF
    assert st["shopB"] == sm.ST_SM_EMPTY
    assert st["shopC"] == sm.ST_MATCH
    assert st["shopD"] == sm.ST_DIFF
    assert st["shopE"] == sm.ST_SM_ONLY
    assert st["shopF"] == sm.ST_LED_ONLY
    ok("대조 분류 — 같음/다름/샵마인에만/대장에만/빈 비번")


def test_updates_plan():
    cands, _ = sm.ledger_password_map(LEDGER_ROWS)
    plan = dict((aid, (pw, rows)) for aid, pw, rows in sm.updates_to_apply(SHOPMINE, cands))
    assert set(plan) == {"shopA", "shopD"}, "빈 값·같음·대장없음은 갱신 안 함"
    assert plan["shopA"] == ("newA", [2, 3])
    assert plan["shopD"] == ("newD", [6, 7]), "여러 줄 다른 값도 샵마인 현재값으로 통일"
    ok("갱신 계획 — 빈 값/같음/샵마인전용 제외 · 여러 줄 통일")


def test_unify_all_rows_when_partial_match():
    # (DW)커머스처럼 한 계정이 여러 줄: 일부 줄만 샵마인 현재값, 나머지는 옛값 → '다름'으로 보고 모든 줄 통일(모두 변경)
    rows = [
        ["대표자명", "사업자명", "계정아이디", "비밀번호", "상품명"],
        ["", "DW", "dw1849", "cur!", "상품1"],      # row2 이미 현재값
        ["", "DW", "dw1849", "old!", "상품2"],      # row3 옛값
        ["", "DW", "dw1849", "old!", "상품3"],      # row4 옛값
        ["", "온", "same1", "ok!", "상품1"],        # row5·6 모든 줄 현재값 → 같음(안 바꿈)
        ["", "온", "same1", "ok!", "상품2"],
    ]
    cands, pw_col = sm.ledger_password_map(rows)
    shopmine = {"dw1849": "cur!", "same1": "ok!"}
    st = dict(sm.classify(shopmine, cands))
    assert st["dw1849"] == sm.ST_DIFF, "한 줄만 맞고 나머지 다르면 '다름'(통일 필요)"
    assert st["same1"] == sm.ST_MATCH, "모든 줄이 현재값이면 '같음'(안 바꿈)"
    plan = dict((aid, (pw, r)) for aid, pw, r in sm.updates_to_apply(shopmine, cands))
    assert set(plan) == {"dw1849"}, "모든 줄이 현재값인 계정은 갱신 안 함"
    assert plan["dw1849"] == ("cur!", [2, 3, 4]), "여러 줄 전부(이미 맞은 줄 포함) 현재값으로 통일"
    ok("여러 줄 통일 — 일부만 맞아도 모든 줄 현재값으로('모두 변경') · 전부 맞으면 안 바꿈")


def test_apply_updates():
    store = CredStore(Path(tempfile.mkdtemp()) / "creds.json")
    store.set_password(SA.alt_key("shopD"), "dpw2")        # 값2(D-190) 존재 → 통일 후 비워져야
    cands, pw_col = sm.ledger_password_map(LEDGER_ROWS)
    plan = sm.updates_to_apply(SHOPMINE, cands)
    cl = FakeClient()
    n = sm.apply_updates(cl, "Sheet1", pw_col, plan, store, lambda m: None)
    assert n == 4, f"쓴 셀 4개 기대, 받음 {n}"
    cells = {(c[1], c[2], c[3]) for c in cl.writes}
    assert ("D2", "newA", True) in cells and ("D3", "newA", True) in cells
    assert ("D6", "newD", True) in cells and ("D7", "newD", True) in cells
    assert all(c[3] is True for c in cl.writes), "비번은 RAW 로 써야 함('0012'·'=' 해석 방지)"
    assert store.get_password("shopA") == "newA" and store.get_password("shopD") == "newD", "credstore 갱신"
    assert store.get_password(SA.alt_key("shopD")) == "", "값2 비움(한 값 통일)"
    ok("되쓰기 — 구글시트 셀(RAW)·credstore 갱신·값2 비움")


def test_run_daily_sync_end_to_end():
    with tempfile.TemporaryDirectory() as d:
        store = CredStore(Path(d) / "creds.json")
        cl = FakeClient()
        out = sm.run_daily_sync(
            "URL", "Sheet1", LEDGER_ROWS, store=store, client=cl,
            fetch=lambda s, log: dict(SHOPMINE), log=lambda m: None,
            now=datetime(2026, 11, 10, 18, 0, 0), out_dir=str(Path(d) / "rep"))
        assert out == {"accounts": 6, "updated": 2, "cells": 4, "report": out["report"],
                       "reg_updated": 0, "reg_cells": 0}, out
        assert len(cl.writes) == 4
        assert len(cl.backups) == 1, "변경 전 관리대장 백업(탭 복제) 1회"
        src, name, writes_at_backup = cl.backups[0]
        assert src == "Sheet1" and name.startswith("백업_비번동기화_"), cl.backups
        assert writes_at_backup == 0, "백업은 어떤 되쓰기보다 먼저여야 함(복구 안전)"
        report = Path(out["report"])
        assert report.exists()
        text = report.read_text(encoding="utf-8-sig")
        for v in SM_VALUES:
            assert v not in text, f"리포트에 비번 값 '{v}' 가 노출됨"
        assert "shopA" in text and sm.ST_DIFF in text and sm.ST_SM_ONLY in text
    ok("end-to-end — 요약 숫자 · 갱신 4셀 · 리포트에 비번 값 0 · 상태 기록")


def test_login_rejected_message():
    # 서버가 응답은 주되 로그인 거부(IsSuccess=False·AuthenticationKey 빈 값) → 필드 문제 아닌 '거부'로 또렷이 알림
    real = sm.post_failover
    try:
        sm.post_failover = lambda path, body, log=None: (
            "srv", {"AuthenticationKey": "", "AuthorizationCode": "", "IsSuccess": False})
        try:
            sm.do_login({"CompanyId": "c", "UserId": "c", "UserPassword": "x"}, lambda m: None)
            assert False, "거부 시 ShopmineError 를 올려야 함"
        except sm.ShopmineError as exc:
            assert "거부" in str(exc) and "UserId" in str(exc), str(exc)
        # 성공(IsSuccess=True·인증키 있음) → 인증키 반환
        sm.post_failover = lambda path, body, log=None: (
            "srv", {"AuthenticationKey": "KEY123", "IsSuccess": True})
        srv, key, _ = sm.do_login({"CompanyId": "c"}, lambda m: None)
        assert key == "KEY123"
    finally:
        sm.post_failover = real
    ok("로그인 거부(IsSuccess=False) → 또렷한 안내 · 성공 → 인증키 반환")


def test_login_strips_fields():
    # 샵마인 앱이 입력칸을 .Trim() 하므로(REA IL 확정) 보내는 본문도 공백을 떼야 동일(평문 그대로·해시 없음)
    sent = {}
    real = sm.post_failover
    try:
        sm.post_failover = lambda path, body, log=None: (sent.update(body), ("srv", {"AuthenticationKey": "K", "IsSuccess": True}))[1]
        sm.do_login({"CompanyId": " co ", "UserId": " u\t", "UserPassword": "  pw!! "}, lambda m: None)
    finally:
        sm.post_failover = real
    assert sent["CompanyId"] == "co" and sent["UserId"] == "u" and sent["UserPassword"] == "pw!!", sent
    ok("로그인 본문 — 업체ID·사용자ID·비번 앞뒤 공백 제거(앱 Trim 과 동일·평문)")


def test_dry_run_no_write():
    # apply=False(미리보기) → 대조·리포트는 하되 관리대장·credstore 에 아무것도 안 쓴다(갱신 예정 건수는 그대로 보고)
    with tempfile.TemporaryDirectory() as d:
        store = CredStore(Path(d) / "creds.json")
        cl = FakeClient()
        out = sm.run_daily_sync(
            "URL", "Sheet1", LEDGER_ROWS, store=store, client=cl,
            fetch=lambda s, log: dict(SHOPMINE), log=lambda m: None,
            now=datetime(2026, 11, 10), out_dir=str(Path(d) / "rep"), apply=False)
        assert out == {"accounts": 6, "updated": 2, "cells": 0, "report": out["report"],
                       "reg_updated": 0, "reg_cells": 0}, out
        assert cl.writes == [], "dry-run 은 관리대장에 쓰지 않아야 함"
        assert cl.backups == [], "dry-run 은 백업 탭도 안 만든다(변경 안 하니까)"
        assert not store.get_password("shopA"), "dry-run 은 credstore 도 안 건드림"
        assert Path(out["report"]).exists(), "리포트는 생성(대조 결과 미리보기)"
    ok("dry-run — 대조·리포트만 · 관리대장/credstore 쓰기 0 · 백업 0 · 갱신 예정 건수 보고")


def test_no_pw_col_skips():
    out = sm.run_daily_sync("URL", "S", [["대표자명", "상품명"]], store=None,
                            client=FakeClient(), fetch=lambda s, log: {"x": "y"}, log=lambda m: None,
                            now=datetime(2026, 11, 10), out_dir=tempfile.mkdtemp())
    assert out == {"skipped": "no_pw_col"}, out
    ok("비번 열 없으면 대조 건너뜀(쓰기 없음)")


def test_run_gate_nocred_every_run():
    # D-455 ③ 자격 없음 = 조용히 넘기지 않고 매 실행 ❌(11-23~12-07 로그 한 줄이라 2주간 안 보였음 — 그날 두 번째 조용히 폐지)
    with tempfile.TemporaryDirectory() as d:
        store = CredStore(Path(d) / "creds.json")
        assert sm.run_gate(store) == sm.GATE_NOCRED and sm.run_gate(store) == sm.GATE_NOCRED, "자격 없음 = 매 실행"
        sm.store_login({"CompanyId": "co1", "UserPassword": SECRET}, store)
        assert sm.run_gate(store) == sm.GATE_RUN, "자격 있으면 실행(오늘 이미 함 게이트 없음 — 실행마다 1번)"
    for m in (sm.NOCRED_MSG, sm.REJECTED_MSG, sm.FAIL_MSG):
        assert "❌" in m and "설정 탭 → '샵마인 로그인 입력'" in m and "setup" not in m, m
        assert "판매수집·순위·정산은 계속" in m, m
    ok("자격 없음 — 매 실행 ❌(조용한 날 없음) · 자격 있으면 실행 · 안내 = ❌·설정 탭 → '샵마인 로그인 입력'·수집 계속")


def test_refused_value_not_written():
    # ⑥ 샵마인 값 = 24시간 안 쿠팡 거부값 → 대장(맞는 값 9줄)을 덮지 않고 ⚠ 로그(실측 위험: 샵마인에 옛 값이면 맞는 값 지움)
    rows = [HEADER, ["", "DW", "dw1", "oldA", "p1"], ["", "DW", "dw1", "newA", "p2"], ["", "DW", "dw1", "newA", "p3"],
            ["", "B", "b1", "oldB", "p1"]]
    shopmine = {"dw1": "oldA", "b1": "newB"}
    LT.record_failure("dw1", LT.PW_WRONG, "oldA")                       # 쿠팡이 방금 oldA 를 거부
    with tempfile.TemporaryDirectory() as d:
        store, cl, logs = CredStore(Path(d) / "creds.json"), FakeClient(), []
        out = sm.run_daily_sync("URL", "Sheet1", rows, store=store, client=cl, fetch=lambda s_, log: dict(shopmine),
                                log=logs.append, now=datetime(2026, 11, 23, 0, 10), out_dir=str(Path(d) / "rep"))
        assert out["updated"] == 1 and {c[1] for c in cl.writes} == {"D5"}, (out, cl.writes)
        assert not store.get_password("dw1"), "거부값으로 credstore 도 안 바꿈"
        assert any("dw1" in m and "덮지 않음" in m and "⚠" in m for m in logs), logs
        text = Path(out["report"]).read_text(encoding="utf-8-sig")
        assert f"dw1,{sm.ST_SM_REFUSED}" in text, text
        for v in ("oldA", "newA", "oldB", "newB"):
            assert v not in text and not any(v in m for m in logs), f"값 '{v}' 노출"
    LT._path(None).unlink(missing_ok=True)
    ok("샵마인 값 = 24시간 안 거부값 → 대장·credstore 안 덮음 · ⚠ 로그 · 리포트 상태 · 다른 계정은 그대로 갱신")


def test_report_which_ledger_value():
    # ③ 리포트(값 없이)에 샵마인 값 = 대장 값1/값2/다름
    rows = [HEADER, ["", "DW", "dw1", "oldA", "p1"], ["", "DW", "dw1", "newA", "p2"], ["", "DW", "dw1", "newA", "p3"],
            ["", "W", "w1", "x1", "p1"], ["", "Z", "z1", "zz", "p1"]]
    cands, _ = sm.ledger_password_map(rows)
    lab = sm.ledger_value_label({"dw1": "newA", "w1": "x1", "z1": "other", "e1": "e"}, cands)
    assert lab == {"dw1": "값2", "w1": "값1", "z1": "대장 값과 다름", "e1": "-"}, lab
    with tempfile.TemporaryDirectory() as d:
        out = sm.run_daily_sync("URL", "Sheet1", rows, store=CredStore(Path(d) / "c.json"), client=FakeClient(),
                                fetch=lambda s_, log: {"dw1": "newA", "w1": "x1"}, log=lambda m: None,
                                now=datetime(2026, 11, 23), out_dir=str(Path(d) / "rep"), apply=False, refused=lambda a, p: False)
        text = Path(out["report"]).read_text(encoding="utf-8-sig").splitlines()
        assert text[0] == "계정ID,상태,샵마인=대장" and f"dw1,{sm.ST_DIFF},값2" in text and f"w1,{sm.ST_MATCH},값1" in text, text
        assert not any(v in "\n".join(text) for v in ("oldA", "newA", "x1", "zz")), "리포트에 값 없음"
    ok("리포트 '샵마인=대장' — 값1/값2(시작 로그 번호)·대장 값과 다름·- · 값 없음")


def test_on_applied_reapplies_candidates():
    # ⑦ 동기화로 대장이 바뀌면 비밀번호 후보를 그 자리에서 다시 반영(전엔 다음 대장 읽기까지 옛 순서 — 1번째 옛 값)
    from coupang_analytics.input_list import parse_password_candidates
    rows = [HEADER, ["", "DW", "dw1", "oldA", "p1"], ["", "DW", "dw1", "newA", "p2"], ["", "DW", "dw1", "newA", "p3"]]
    assert [c.password for c in parse_password_candidates(rows)["dw1"]][0] == "oldA", "전: 1줄 옛 값이 1번째"
    got = []
    with tempfile.TemporaryDirectory() as d:
        sm.run_daily_sync("URL", "Sheet1", rows, store=CredStore(Path(d) / "c.json"), client=FakeClient(),
                          fetch=lambda s_, log: {"dw1": "newA"}, log=lambda m: None, now=datetime(2026, 11, 23),
                          out_dir=str(Path(d) / "rep"), refused=lambda a, p: False,
                          on_applied=lambda new_rows: got.append(parse_password_candidates(new_rows)))
        assert len(got) == 1 and [c.password for c in got[0]["dw1"]] == ["newA"], got
        assert [r[3] for r in rows[1:]] == ["oldA", "newA", "newA"], "원래 격자는 그대로(사본만 고침)"
        got.clear()
        sm.run_daily_sync("URL", "Sheet1", rows, store=CredStore(Path(d) / "c.json"), client=FakeClient(),
                          fetch=lambda s_, log: {"dw1": "newA"}, log=lambda m: None, now=datetime(2026, 11, 23),
                          out_dir=str(Path(d) / "rep"), apply=False, refused=lambda a, p: False,
                          on_applied=lambda new_rows: got.append(1))
        assert got == [], "미리보기(쓰기 없음)는 다시 반영 안 부름"
    src = (ROOT / "ui" / "app_qt.py").read_text(encoding="utf-8")
    body = src[src.index("def _maybe_shopmine_sync"):src.index("def _maybe_account_suspend")]
    assert "shopmine_sync.run_start_hook(" in body, "앱 훅 = run_start_hook(실행 시작마다 1번 · 첫날부터 반영 D-455)"
    assert "on_applied=" in body and "_apply_pw_candidates(" in body, "앱 훅 = 되쓴 뒤 후보 다시 반영"
    assert "run_result.PREP_ERRORS[:] = [msg] if msg else []" in body, "못 함 = 실행 결과 종합 오류(D-455 ③)"
    assert ('"❌ 샵마인 " + msg.removeprefix("[샵마인] ❌ ") if msg else ""' in body
            and "self.shopmine_alert.setVisible(bool(text))" in body), "못 함 = 화면 위 빨간 안내 · 되면 숨김"
    assert "login_today.held_notice()" in body, "D-460 멈춘 계정 = 같은 빨간 안내"
    assert "load_login(self.creds_store) is None" not in body and "except Exception" not in body, "조용히 건너뜀 분기 없음"
    load = src[src.index("def _apply_input_gsheet"):src.index("def _maybe_shopmine_sync")]
    assert "self._maybe_shopmine_sync(url, title, rows)" in load, "관리대장 읽을 때마다(= 실행 시작마다) 부름"
    assert "self.shopmine_alert = QtWidgets.QLabel()" in src and "#b91c1c" in src, "빨간 안내 띠"
    ok("되쓴 뒤 후보 다시 반영 — 한 값으로 통일된 후보 · 원 격자 불변 · 미리보기는 안 부름 · 앱 훅 연결")


def test_make_login_defaults():
    # D-196 실서버 성공 로그인 본문 = OsVersion "" · ShopmineVersion 26.8.24.866 · 필드 MarketId/MarketPassword
    c = sm.make_login(" co1 ", " user1 ", SECRET)
    assert c == {"CompanyId": "co1", "UserId": "user1", "UserPassword": SECRET, "OsVersion": "",
                 "ShopmineVersion": "26.8.24.866", "IdKey": "MarketId", "PwKey": "MarketPassword",
                 "StartPage": 1, "PageSize": 100}, c
    c2 = sm.make_login("co1", "", SECRET, ShopmineVersion="9.9", OsVersion=None)
    assert c2["ShopmineVersion"] == "9.9" and c2["OsVersion"] == "", "CLI 가 준 값만 바꿈(None=기본값)"
    cli = (ROOT / "tools" / "shopmine_sync.py").read_text(encoding="utf-8")
    assert "sm.make_login(" in cli and '"OsVersion": a.os_version' not in cli, "CLI setup = 앱과 같은 make_login"
    ok("로그인 블록 — 설정 탭·CLI 같은 make_login · D-196 성공값 기본 · CLI 지정값만 덮음")


def test_resolve_fields():
    assert sm.resolve_fields([{"marketid": "a", "MARKETPASSWORD": "p"}], "MarketId", "MarketPassword") == \
        ("marketid", "MARKETPASSWORD"), "대소문자만 다르면 실제 이름"
    for recs, want in (([], "0건"), ([{"Id": "a", "Pw": "zz-secret"}], "필드")):
        try:
            sm.resolve_fields(recs, "MarketId", "MarketPassword")
            assert False, "ShopmineError 기대"
        except sm.ShopmineError as exc:
            assert want in str(exc) and "zz-secret" not in str(exc), str(exc)
    ok("discover 자동 — 필드 대소문자 맞춤 · 0건/필드 없음 = 오류(필드명만·값 없음)")


def _fake_server(login_ok=True, recs=None):
    """post_failover 대역 — 로그인 응답 / 계정 목록 응답. 호출 기록 반환."""
    calls = []

    def fake(path, body, log=None):
        calls.append(path)
        if path == "api/login":
            return "srv", ({"AuthenticationKey": "K", "IsSuccess": True} if login_ok
                           else {"AuthenticationKey": "", "IsSuccess": False})
        return "srv", {"DataTable": list(recs or [])}
    return fake, calls


def test_login_rejected_marks_and_stops():
    real = sm.post_failover
    with tempfile.TemporaryDirectory() as d:
        store, logs = CredStore(Path(d) / "c.json"), []
        sm.store_login(sm.make_login("co1", "u1", SECRET), store)
        try:
            sm.post_failover, calls = _fake_server(login_ok=False)
            okk, msg = sm.check_login(store, logs.append)
            assert not okk and "거부" in msg and SECRET not in msg, msg
            assert sm.load_login(store)[sm.REJECTED_FLAG] is True, "거부 표시"
            assert sm.run_gate(store) == sm.GATE_REJECTED, "거부 = 매 실행 ❌"
            assert "설정 탭" in sm.REJECTED_MSG and sm.NOTICE_MSG[sm.GATE_REJECTED] == sm.REJECTED_MSG
            n_before = len(calls)
            for _ in range(2):                                                    # 실행 두 번 = 둘 다 ❌ · 로그인 0
                msg = sm.run_start_hook("URL", "S", LEDGER_ROWS, store=store, log=logs.append)
                assert msg == sm.REJECTED_MSG and logs[-1] == sm.REJECTED_MSG, (msg, logs)
            assert len(calls) == n_before, "거부된 자격으로 다시 로그인하지 않음(잠금 방지)"
            sm.store_login(sm.make_login("co1", "u1", "other"), store)          # 다시 입력 = 표시 풀림
            assert sm.run_gate(store) == sm.GATE_RUN
            sm.post_failover, calls = _fake_server(recs=[{"marketid": "shopA", "marketpassword": "newA"},
                                                         {"marketid": "shopC", "marketpassword": "cpw"}])
            okk, msg = sm.check_login(store, logs.append)
            assert okk and "2건" in msg, msg
            assert sm.load_login(store)["IdKey"] == "marketid", "실제 필드명 저장(discover 자동)"
        finally:
            sm.post_failover = real
        for v in (SECRET, "other", "newA", "cpw"):
            assert not any(v in m for m in logs), f"로그에 값 '{v}' 노출"
    ok("샵마인 로그인 거부 — 표시·매 실행 ❌·재로그인 0 · 다시 입력하면 풀림 · 연결 확인 = 건수·필드명 저장 · 값 미노출")


def test_proven_guard():
    # ⑤ DW 모양: 대장 옛값 1줄 + 맞는 값 2줄 · 지난 로그인 성공 = newA. 샵마인이 옛값이면 덮지 않음, 성공값이면 통일.
    rows = [HEADER, ["", "DW", "dw1", "oldA", "p1"], ["", "DW", "dw1", "newA", "p2"], ["", "DW", "dw1", "newA", "p3"],
            ["", "B", "b1", "oldB", "p1"]]
    LT.record_success("dw1", "newA", now=datetime.now() - timedelta(hours=2))
    try:
        cands, _ = sm.ledger_password_map(rows)
        st = dict(sm.classify({"dw1": "oldA", "b1": "newB"}, cands, None, LT.proven_ok))
        assert st == {"dw1": sm.ST_LED_PROVEN, "b1": sm.ST_DIFF}, st
        assert dict(sm.classify({"dw1": "newA"}, cands, None, LT.proven_ok))["dw1"] == sm.ST_DIFF, "샵마인=성공값 → 통일"
        with tempfile.TemporaryDirectory() as d:
            cl, logs = FakeClient(), []
            out = sm.run_daily_sync("URL", "Sheet1", rows, store=CredStore(Path(d) / "c.json"), client=cl,
                                    fetch=lambda s_, log: {"dw1": "oldA", "b1": "newB"}, log=logs.append,
                                    now=datetime(2026, 11, 24), out_dir=str(Path(d) / "rep"))
            assert out["updated"] == 1 and {c[1] for c in cl.writes} == {"D5"}, (out, cl.writes)
            assert any("dw1" in m and "성공한 값" in m and "덮지 않음" in m for m in logs), logs
            assert f"dw1,{sm.ST_LED_PROVEN}" in Path(out["report"]).read_text(encoding="utf-8-sig")
            for v in ("oldA", "newA", "oldB", "newB"):
                assert not any(v in m for m in logs), f"로그에 값 '{v}' 노출"
        LT.record_failure("dw1", LT.PW_WRONG, "newA", now=datetime.now() - timedelta(hours=1))   # 그 뒤 쿠팡이 성공값을 거부 = 비번 바뀜
        assert not LT.proven_ok("dw1", "newA"), "성공 뒤 거부 = 더는 성공값 아님"
        assert dict(sm.classify({"dw1": "oldX"}, cands, None, LT.proven_ok))["dw1"] == sm.ST_DIFF, "→ 샵마인 값 반영"
        assert not LT.proven_ok("dw1", "") and not LT.proven_ok("zz", "newA")
    finally:
        LT._path(None).unlink(missing_ok=True)
    ok("⑤ 대장 성공값 보호 — 샵마인 옛값이면 대장 유지·⚠·리포트 · 샵마인=성공값이면 통일 · 성공값이 거부되면 해제")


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
        assert msg == "" and len(cl1.writes) == 4 and len(cl1.backups) == 1 and len(got) == 1, \
            ("첫 동기화 날 = 바로 대장 반영(백업 먼저 · 리포트만 아님)", msg, cl1.writes)
        assert cl1.backups[0][2] == 0 and store.get_password("shopA") == "newA", "백업 → 되쓰기 · credstore 도 갱신"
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
    ok("실행 시작 훅 — 자격 없음 매 실행 ❌ · 첫날부터 반영(백업 먼저) · 같은 날도 실행마다 1번 · "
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
    import settlement_download as TD
    from coupang_analytics import settlement_runlog as RL
    pre = inspect.getsource(TD._ledger_presync)
    assert pre.index("_shopmine_sync(store, input_url, ledger)") < pre.index("_save_ledger_passwords(") \
        < pre.index("RG.run_sync("), "샵마인 → 대장 비밀번호 저장 → 원장 반영 순서"
    assert "CYCLE.rows += _shopmine_rows()" in inspect.getsource(TD._cycle_close)
    from coupang_analytics import appconfig
    real = (sm.fetch_shopmine_passwords, sm._gsheet_client, TD.log, appconfig.get)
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
            TD.log = logs.append
            TD.SHOPMINE_RESULT.clear()
            out = TD._shopmine_sync(store, "URL", ledger)
            assert out[0] == "Sheet1" and out[2] is ledger[2] and [r[3] for r in out[1][1:3]] == ["newA", "newA"], out[1]
            assert len(cl.writes) == 4 and TD.SHOPMINE_RESULT == [""] and TD._shopmine_rows() == []
            assert TD._shopmine_sync(store, "URL", ledger) is ledger and len(calls) == 1, "회차 안 2번 안 돎"
            TD.SHOPMINE_RESULT.clear()                                       # 새 회차 · 서버 실패
            sm.fetch_shopmine_passwords = lambda s_, log: (_ for _ in ()).throw(sm.ShopmineError("서버 전부 실패"))
            assert TD._shopmine_sync(store, "URL", ledger) is ledger, "못 해도 정산은 그 대장으로 계속"
            rows = TD._shopmine_rows()
            assert len(rows) == 1 and rows[0]["결과"] == RL.FAIL and rows[0]["계정"] == "샵마인", rows
            assert RL.verdict(rows) == "일부 실패 --> 확인 필요", "회차 종합 = 오류 집계(연속 실패 중단 아님)"
            assert any("❌" in m and "서버 전부 실패" in m for m in logs), logs
        finally:
            sm.fetch_shopmine_passwords, sm._gsheet_client, TD.log, appconfig.get = real
            TD.SHOPMINE_RESULT.clear()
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
    assert '("샵마인 로그인 입력", self.load_shopmine_login, self.shopmine_lbl)' in src, "설정 탭 '파일 · API 키' 줄"
    assert "ShopmineLoginMixin, QtWidgets.QMainWindow" in src and "self._show_saved_shopmine()" in src
    export = src[src.index("_EXPORT_CREDS = ("):].split("\n", 1)[0]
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
    import verify_registry_offline as VR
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
    # D-456 정산 전용 계정 갱신 · 안전장치 3종(빈 값·성공값·24시간 거부값) · 백업 탭 먼저 · 비번 비노출 · 줄 추가 없음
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
        # 백업 탭 = 쓰는 두 시트만 · 어떤 원장 쓰기보다 먼저 · 같은 원장 파일 안(로컬 파일 없음)
        assert [(s, n) for s, n, _ in cl.backups] == [("셀독원장", "백업_비번동기화_셀독원장_20261209_001000"),
                                                      ("정산전용계정", "백업_비번동기화_정산전용계정_20261209_001000")]
        assert all(w == 0 for _, _, w in cl.backups), cl.backups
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
       "빈 값·성공값·24시간 거부값 안 덮음 · 백업 탭 먼저(원장 파일 안) · 줄 추가 없음 · 미리보기 안 씀 · 값 미노출")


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
        assert len(led.writes) == 1 and led.backups, "관리대장 반영은 끝남"
        assert cl.writes == [] and cl.backups == [] and not store.get_password("stopA"), "어긋난 원장에 안 씀"
        assert list((Path(d) / "rep").glob("대조_*.csv")), "리포트는 남김"
        assert not any(v in m for m in logs for v in REG_SECRETS + [SECRET, "손수정"]), "로그에 값 없음(무결성 문구 포함)"
    ok("D-456 원장 단계 실패 — 원장 안 씀·관리대장 반영·리포트 유지 · ❌ 문구(실행 계속)")


def test_registry_wiring():
    # 앱 실행·정산 회차 둘 다 같은 함수(run_start_hook)에 원장 링크를 넘김
    import inspect
    sys.path.insert(0, str(ROOT / "tools"))
    import settlement_download as TD
    assert 'registry_url=appconfig.get("registry/url"' in inspect.getsource(TD._shopmine_sync)
    app = (ROOT / "ui" / "app_qt.py").read_text(encoding="utf-8")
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


def main():
    print("[verify_shopmine_sync_offline] 샵마인↔관리대장 동기화 오프라인 검증")
    LT.DEFAULT_DIR = tempfile.mkdtemp(prefix="sm_login_today_")   # 쿠팡 로그인 거부 기록 = 임시 폴더(운용 output 미접촉)
    LT._key = lambda: b"sm-test-key"                              # 실 credstore 지문 키 미접촉
    test_dpapi_roundtrip()
    test_field_discovery()
    test_col_letter()
    test_ledger_map()
    test_classify()
    test_updates_plan()
    test_unify_all_rows_when_partial_match()
    test_apply_updates()
    test_run_daily_sync_end_to_end()
    test_login_rejected_message()
    test_login_strips_fields()
    test_dry_run_no_write()
    test_no_pw_col_skips()
    test_run_gate_nocred_every_run()
    test_refused_value_not_written()
    test_report_which_ledger_value()
    test_on_applied_reapplies_candidates()
    test_d460_hold_after_two_days()
    test_make_login_defaults()
    test_resolve_fields()
    test_login_rejected_marks_and_stops()
    test_proven_guard()
    test_run_start_hook_each_run()
    test_run_summary_counts_shopmine_error()
    test_settlement_cycle_once()
    test_settings_tab_ui()
    test_registry_settle_accounts()
    test_registry_failure_keeps_ledger()
    test_registry_wiring()
    print("통과 — 실 API·실 자격 없이 결정적. 비번 평문 비노출 확인.")


if __name__ == "__main__":
    main()
