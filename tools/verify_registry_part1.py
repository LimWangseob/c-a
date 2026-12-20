"""상품이력관리원장 검증 — t1_initial ~ t18_previous_password (21개).

verify_registry_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_registry_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_registry_common import (  # noqa: E402
    A, FakeClient, LOCK, P, _expect, base, day, kinds, ok, reader, snap_of, status)

import copy
import tempfile
from pathlib import Path

from coupang_analytics import registry as R  # noqa: E402
from coupang_analytics import registry_gsheet as RG  # noqa: E402
from coupang_analytics import registry_model as M  # noqa: E402


# ── 엔진 시나리오 ─────────────────────────────────────────────────
def t1_initial():
    print("[R1] 최초등록 — 모든 계정·상품 행 생성, 취소선=관리중단")
    reg = R.Registry()
    snap = snap_of(base())
    assert any("상품명 아님" in w for w in snap.warnings), snap.warnings
    res = R.sync(reg, snap, now=day(1))
    keys = set(reg.rows)
    assert keys == {("example01", "예시 비타민C 120정"), ("example01", "예시 오메가3 60캡슐"),
                    ("sample22", "예시 캠핑테이블"), ("demo333", "예시 마스카라"), ("nopd", "")}, keys
    acct = [e for e in res.events if e.sheet == M.SHEET_ACCT]
    assert [e.kind for e in acct].count(M.K_INIT) == 4
    assert (M.SHEET_ACCT, M.K_STOP, "demo333", "", "관리상태") in kinds(res.events)
    assert (M.SHEET_PROD, M.K_STOP, "sample22", "예시 캠핑테이블", "관리상태") in kinds(res.events)
    assert status(reg, "example01", "예시 비타민C 120정") == (M.ST_ACTIVE, "")
    assert status(reg, "sample22", "예시 캠핑테이블") == (M.ST_STOPPED, "2026-10-01")
    assert status(reg, "demo333", "예시 마스카라") == (M.ST_STOPPED, "2026-10-01")
    assert status(reg, "nopd", "") == (M.ST_ACTIVE, "")
    row = reg.rows[("example01", "예시 비타민C 120정")]
    assert row.growth["그로스 완료일자"] == "2026-09-10", row.growth     # 뒤쪽 체험단 완료일자 아님·날짜 표기 통일(R15)
    assert row.acct["비밀번호"] == "pass!123" and row.stock == "418"
    assert reg.rows[("sample22", "예시 캠핑테이블")].acct["비밀번호"] == "0012"   # 앞자리 0 보존
    assert row.registered == "2026-10-01"
    nos = [e.no for e in reg.history if e.sheet == M.SHEET_ACCT]
    assert nos == list(range(1, len(nos) + 1)), nos
    ok("행 5개·최초등록 4계정·취소선 관리중단·그로스 열 앞쪽 매칭·비밀번호 원문")
    return reg


def t2_no_noise(reg):
    print("[R2] 표기 차이(공백·90.0) = 변경 아님")
    acc = base()
    acc[0]["products"][0] = P("  예시  비타민C 120정 ", ("100.0", "80", "3", "", "26.09.10", "26.09.12"), "418")
    res = R.sync(reg, snap_of(acc), now=day(2))
    assert res.events == [], kinds(res.events)
    ok("이력 0건")


def t3_edits(reg):
    print("[R3] 계정 수정(비밀번호 원문)·그로스 수정·재고=이력 없음")
    acc = base()
    acc[0]["pw"] = "new#456"
    acc[0]["dep"] = "500만"
    acc[0]["products"][0] = P("예시 비타민C 120정", ("100", "90", "3", "", "26.09.10", "26.09.12"), "400")
    res = R.sync(reg, snap_of(acc), now=day(3))
    ks = kinds(res.events)
    pw = [e for e in res.events if e.item == "비밀번호"][0]
    assert (pw.old, pw.new, pw.sheet) == ("pass!123", "new#456", M.SHEET_ACCT), pw
    assert (M.SHEET_ACCT, M.K_EDIT, "example01", "", "계약금") in ks
    g = [e for e in res.events if e.sheet == M.SHEET_GROWTH]
    assert [(e.item, e.old, e.new) for e in g] == [("그로스 작업수량", "80", "90")], g
    assert not any("재고" in e.item for e in res.events)
    assert reg.rows[("example01", "예시 비타민C 120정")].stock == "400"
    assert reg.rows[("example01", "예시 오메가3 60캡슐")].acct["비밀번호"] == "new#456"   # 계정 모든 줄 갱신
    assert "셀독리스트 X" not in pw.source and pw.source.startswith("셀독리스트 E"), pw.source
    ok("비번 원문 이력·계약금·작업수량 1건·재고 무기록·계정 전 줄 갱신")
    return acc


def t4_new(reg, acc):
    print("[R4] 신규계정·신규상품")
    acc = copy.deepcopy(acc)
    acc[0]["products"].append(P("예시 유산균 30포", ("87", "87", "1", "", "", "26.08.26")))
    acc.append(A("newacct1", "최신규", "신규상회", "nw!1", "100만", "셀독", [P("신규 텀블러")]))
    res = R.sync(reg, snap_of(acc), now=day(4))
    ks = kinds(res.events)
    assert (M.SHEET_ACCT, M.K_NEW_ACCT, "newacct1", "", "") in ks, ks
    assert (M.SHEET_PROD, M.K_NEW_PROD, "newacct1", "신규 텀블러", "") in ks
    assert (M.SHEET_PROD, M.K_NEW_PROD, "example01", "예시 유산균 30포", "") in ks
    assert reg.rows[("example01", "예시 유산균 30포")].registered == "2026-10-04"
    ok("신규계정 1·신규상품 2")
    return acc


def t5_product_delete(reg, acc):
    print("[R5] 상품 줄 삭제 = 그 줄만 관리중단")
    acc = copy.deepcopy(acc)
    acc[0]["products"] = [p for p in acc[0]["products"] if p["name"] != "예시 유산균 30포"]
    res = R.sync(reg, snap_of(acc), now=day(5))
    assert kinds(res.events) == [(M.SHEET_PROD, M.K_STOP, "example01", "예시 유산균 30포", "관리상태")], \
        kinds(res.events)
    assert status(reg, "example01", "예시 유산균 30포") == (M.ST_STOPPED, "2026-10-05")
    assert status(reg, "example01", "예시 비타민C 120정") == (M.ST_ACTIVE, "")
    assert res.events[0].source == "대장에서 상품 삭제"
    ok("관리중단 1줄·나머지 관리중")
    return acc


def t6_account_stop(reg, acc):
    print("[R6] 계정 취소선=전 줄 관리중단 · 계정 줄 삭제=관리중단(줄 보존)")
    acc = copy.deepcopy(acc)
    acc[0]["struck"] = True
    acc = [a for a in acc if a["aid"] != "sample22"]
    res = R.sync(reg, snap_of(acc), now=day(6))
    ks = kinds(res.events)
    assert (M.SHEET_ACCT, M.K_STOP, "example01", "", "관리상태") in ks
    assert (M.SHEET_ACCT, M.K_STOP, "sample22", "", "관리상태") in ks
    assert len(res.events) == 2, ks
    for p in ("예시 비타민C 120정", "예시 오메가3 60캡슐"):
        assert status(reg, "example01", p) == (M.ST_STOPPED, "2026-10-06")
    assert status(reg, "example01", "예시 유산균 30포") == (M.ST_STOPPED, "2026-10-05")   # 더 이른 중단일 유지
    assert ("sample22", "예시 캠핑테이블") in reg.rows                                    # 줄 보존
    assert [e for e in res.events if e.account_id == "sample22"][0].source == "대장에서 계정 삭제"
    ok("계정 2개 관리중단·줄 보존·상품 개별 중단일 유지")
    return acc


def t7_resume(reg, acc):
    print("[R7] 재개 — 계정 취소선 해제")
    acc = copy.deepcopy(acc)
    acc[0]["struck"] = False
    res = R.sync(reg, snap_of(acc), now=day(7))
    assert kinds(res.events) == [(M.SHEET_ACCT, M.K_RESUME, "example01", "", "관리상태")], kinds(res.events)
    assert status(reg, "example01", "예시 비타민C 120정") == (M.ST_ACTIVE, "")
    assert status(reg, "example01", "예시 유산균 30포") == (M.ST_STOPPED, "2026-10-05")   # 상품 자체 중단은 유지
    ok("계정 재개·삭제됐던 상품은 관리중단 유지")
    return acc


def t8_product_rename(reg, acc):
    print("[R8] 상품명 변경 의심 = 보류 → 승인/반려")
    acc = copy.deepcopy(acc)
    for p in acc[0]["products"]:
        if p["name"] == "예시 오메가3 60캡슐":
            p["name"] = "예시 오메가3 60캡슐 2개"
    res = R.sync(reg, snap_of(acc), now=day(8))
    assert kinds(res.events) == [(M.SHEET_PROD, M.K_RENAME_PROD, "example01", "예시 오메가3 60캡슐 2개", "상품명")], \
        kinds(res.events)
    pend = res.events[0]
    assert pend.confirm == M.C_PENDING and (pend.old, pend.new) == ("예시 오메가3 60캡슐", "예시 오메가3 60캡슐 2개")
    assert ("example01", "예시 오메가3 60캡슐") in reg.rows and status(reg, "example01", "예시 오메가3 60캡슐")[0] == M.ST_ACTIVE
    assert ("example01", "예시 오메가3 60캡슐 2개") not in reg.rows
    again = R.sync(reg, snap_of(acc), now=day(8, 19))
    assert again.events == [], kinds(again.events)                      # 같은 보류 반복 기록 없음
    pend.confirm = M.C_APPROVE                                          # 담당자 승인(확인상태 칸)
    res = R.sync(reg, snap_of(acc), now=day(9))
    assert kinds(res.events) == [(M.SHEET_PROD, M.K_CONFIRMED, "example01", "예시 오메가3 60캡슐 2개", "상품명")], \
        kinds(res.events)
    assert res.events[0].note.startswith(f"#{pend.no}")
    assert ("example01", "예시 오메가3 60캡슐 2개") in reg.rows and ("example01", "예시 오메가3 60캡슐") not in reg.rows
    assert reg.rows[("example01", "예시 오메가3 60캡슐 2개")].registered == "2026-10-01"   # 이력 이어짐
    ok("보류·중복기록 없음·승인=이름 이어붙임")
    # 반려: 다른 상품 이름 변경
    for p in acc[0]["products"]:
        if p["name"] == "예시 비타민C 120정":
            p["name"] = "예시 비타민C 120정 대용량"
    res = R.sync(reg, snap_of(acc), now=day(10))
    pend2 = res.events[0]
    assert pend2.kind == M.K_RENAME_PROD
    pend2.confirm = M.C_REJECT
    res = R.sync(reg, snap_of(acc), now=day(11))
    ks = kinds(res.events)
    assert ks[0] == (M.SHEET_PROD, M.K_REJECTED, "example01", "예시 비타민C 120정 대용량", "상품명"), ks
    assert (M.SHEET_PROD, M.K_NEW_PROD, "example01", "예시 비타민C 120정 대용량", "") in ks
    assert (M.SHEET_PROD, M.K_STOP, "example01", "예시 비타민C 120정", "관리상태") in ks
    again = R.sync(reg, snap_of(acc), now=day(12))
    assert again.events == [], kinds(again.events)                      # 반려된 쌍은 다시 보류 안 함
    ok("반려=옛 상품 관리중단+새 상품 신규·재보류 없음")
    return acc


def t9_account_rename(reg, acc):
    print("[R9] 계정아이디 변경 의심 = 보류 → 승인")
    acc = copy.deepcopy(acc)
    for a in acc:
        if a["aid"] == "newacct1":
            a["aid"] = "newacct2"
    res = R.sync(reg, snap_of(acc), now=day(13))
    assert kinds(res.events) == [(M.SHEET_ACCT, M.K_RENAME_ACCT, "newacct2", "", "계정아이디")], kinds(res.events)
    assert ("newacct1", "신규 텀블러") in reg.rows and status(reg, "newacct1", "신규 텀블러")[0] == M.ST_ACTIVE
    res.events[0].confirm = M.C_APPROVE
    res = R.sync(reg, snap_of(acc), now=day(14))
    assert kinds(res.events) == [(M.SHEET_ACCT, M.K_CONFIRMED, "newacct2", "", "계정아이디")], kinds(res.events)
    assert ("newacct2", "신규 텀블러") in reg.rows and ("newacct1", "신규 텀블러") not in reg.rows
    assert status(reg, "newacct2", "신규 텀블러") == (M.ST_ACTIVE, "")
    ok("보류·승인=계정 줄 이동·상태 유지")
    return acc


def t9b_account_rename_judge():
    print("[R9b] 계정아이디 변경 의심 자동 판단(D-071) — 같은 계정=줄 이동·다른 계정=관리중단+신규·기존 확인필요 자동 처리")
    from coupang_analytics import registry_judge as J
    judge = J.make_judge(None)

    def accs(aid1, aid2, prods2, pw2="pw!1"):
        return [A(aid1, "가대표", "가상사", "pw!1", products=[P("가 텀블러"), P("가 머그컵")]),
                A(aid2, "나대표", "나상사", pw2, products=[P(x) for x in prods2]),
                *[A(f"keep{i}", f"대표{i}", f"상사{i}", "pw", products=[P(f"상품{i}")]) for i in range(4)]]
    pend = lambda reg: [h for h in reg.history if h.confirm == M.C_PENDING]   # noqa: E731
    # (1) 상품이 같음 = 같은 계정 → 줄 이동(이력 이어짐)·보류 없음
    reg = R.Registry()
    R.sync(reg, snap_of(accs("ga1", "na1", ["나 우산"])), now=day(1))
    res = R.sync(reg, snap_of(accs("ga2", "na1", ["나 우산"])), now=day(2), judge=judge)
    assert ("ga2", "가 텀블러") in reg.rows and not reg.account_rows("ga1") and not pend(reg), kinds(res.events)
    assert reg.rows[("ga2", "가 텀블러")].registered == "2026-10-01"
    assert (M.SHEET_ACCT, M.K_CONFIRMED, "ga2", "", "계정아이디") in kinds(res.events)
    # (2) 상품이 다름 = 같은 사업자의 다른 계정 → 옛 계정 관리중단 + 새 계정 신규·보류 없음
    a = accs("ga2", "na1", ["나 우산"])
    a[0]["aid"] = "ga3"
    a[0]["products"] = [P("다른 선풍기")]
    res = R.sync(reg, snap_of(a), now=day(3), judge=judge)
    assert reg.account_rows("ga3") and status(reg, "ga2", "가 텀블러")[0] == M.ST_STOPPED and not pend(reg), kinds(res.events)
    # (3) 판단 없이(수동 도구) 생긴 확인필요 → 다음 앱 실행에서 자동 처리(오타 수정 = 비밀번호 같고 아이디 비슷·상품 없음)
    reg2 = R.Registry()
    R.sync(reg2, snap_of(accs("ga1", "nabong01", [])), now=day(1))
    R.sync(reg2, snap_of(accs("ga1", "nabong1", [])), now=day(2))
    assert len(pend(reg2)) == 1, kinds(reg2.history)
    no = pend(reg2)[0].no
    res = R.sync(reg2, snap_of(accs("ga1", "nabong1", [])), now=day(3), judge=judge)
    assert reg2.account_rows("nabong1") and not reg2.account_rows("nabong01"), kinds(res.events)
    assert any(h.note.startswith(f"#{no} 자동 승인") for h in res.events), [h.note for h in res.events]
    R.check_integrity(reg)
    R.check_integrity(reg2)
    ok("상품 같음=줄 이동·상품 다름=관리중단+신규·오타(비번 같음)=기존 확인필요 자동 승인·보류 0")


def t10_guard():
    print("[R10] 대장 계정 급감 = 반영 중단(원장 불변)")
    accs = [A(f"g{i}", f"대표{i}", f"상사{i}", "pw", products=[P(f"상품{i}")]) for i in range(6)]
    reg = R.Registry()
    R.sync(reg, snap_of(accs), now=day(1))
    before = len(reg.history)
    try:
        R.sync(reg, snap_of(accs[:1]), now=day(2))
    except R.RegistryGuardError as exc:
        assert "급감" in str(exc), exc
    else:
        raise AssertionError("급감인데 중단 안 됨")
    assert len(reg.history) == before
    ok("RegistryGuardError·이력 불변")


def t11_as_of_and_integrity(reg):
    print("[R11] as_of 과거 복원·무결성")
    d2 = R.as_of(reg, "2026-10-02")
    assert d2[("example01", "예시 비타민C 120정")]["비밀번호"] == "pass!123"
    assert d2[("example01", "예시 비타민C 120정")]["계약금"] == "300만"
    assert d2[("example01", "예시 비타민C 120정")]["그로스 작업수량"] == "80"
    assert ("example01", "예시 유산균 30포") not in d2                           # 10/4 신규 이전
    assert ("newacct1", "신규 텀블러") not in d2
    d6 = R.as_of(reg, "2026-10-06")
    assert d6[("example01", "예시 비타민C 120정")]["관리상태"] == M.ST_STOPPED
    assert d6[("example01", "예시 오메가3 60캡슐")]["상품명"] == "예시 오메가3 60캡슐"   # 이름변경(10/9) 이전
    assert R.as_of(reg, "2026-09-30") == {}
    R.check_integrity(reg)
    bad = copy.deepcopy(reg)
    bad.rows[("example01", "예시 오메가3 60캡슐 2개")].acct["계약금"] = "999만"      # 이력과 안 맞는 손수정
    try:
        R.check_integrity(bad)
    except R.RegistryIntegrityError:
        pass
    else:
        raise AssertionError("이력과 안 맞는 원장 값을 못 잡음")
    gap = copy.deepcopy(reg)
    gap.history = [h for h in gap.history if not (h.sheet == M.SHEET_ACCT and h.no == 2)]
    try:
        R.check_integrity(gap)
    except R.RegistryIntegrityError as exc:
        assert "번호" in str(exc)
    else:
        raise AssertionError("이력 번호 누락을 못 잡음")
    ok("10/2·10/6 복원·9/30=빈 원장·손수정/번호누락 검출")


def t12_managed_between(reg):
    print("[R12] managed_between — 기간 중 한 번이라도 관리한 계정(현재 중단 포함)")
    got = R.managed_between(reg, "2026-10-01", "2026-10-03")
    assert "sample22" in got and "demo333" in got and "example01" in got, got
    got = R.managed_between(reg, "2026-10-07", "2026-10-31")
    assert "sample22" not in got and "example01" in got and "newacct2" in got, got
    assert "demo333" in R.managed_between(reg, "2026-10-01", "2026-10-01")          # 중단일 당일은 관리
    assert "demo333" not in R.managed_between(reg, "2026-10-02", "2026-10-31")
    ok("중단 계정 기간 포함·이후 제외·계정아이디 변경 이어짐")


def t13_io_roundtrip():
    print("[R13] 구글시트 입출력 — 시트 5개·RAW 쓰기·최신이 위·번호 연속·재로드 일치")
    cli = FakeClient()
    with tempfile.TemporaryDirectory() as tmp:
        res = RG.run_sync(cli, reader(base()), now=day(1), backup_dir=tmp, lock_path=LOCK)
        assert set(cli.grids) >= {M.SHEET_MAIN, M.SHEET_ACCT, M.SHEET_PROD, M.SHEET_GROWTH, M.SHEET_SYNC}
        assert cli.grids[M.SHEET_MAIN][0] == list(M.MAIN_HEADER)
        assert "쿠팡확인" in M.MAIN_HEADER and "쿠팡확인일" in M.MAIN_HEADER
        assert all(raw for (s, _, raw) in cli.writes), cli.writes                  # 비번 '0012' 보존용 RAW
        main = cli.grids[M.SHEET_MAIN]
        ix = {h: i for i, h in enumerate(main[0])}
        pws = {r[ix["계정아이디"]]: r[ix["비밀번호"]] for r in main[1:]}
        assert pws["sample22"] == "0012"
        assert main[1][ix["관리상태"]] == M.ST_ACTIVE                              # 관리중 먼저 정렬
        acc = copy.deepcopy(base())
        acc[0]["pw"] = "new#456"
        RG.run_sync(cli, reader(acc), now=day(2), backup_dir=tmp, lock_path=LOCK)
        ah = cli.grids[M.SHEET_ACCT]
        hx = {h: i for i, h in enumerate(ah[0])}
        nos = [int(r[hx["번호"]]) for r in ah[1:]]
        assert nos == sorted(nos, reverse=True) and nos[-1] == 1, nos               # 최신이 위·1부터
        assert ah[1][hx["항목"]] == "비밀번호" and ah[1][hx["이전값"]] == "pass!123"
        assert len(cli.grids[M.SHEET_SYNC]) == 3                                   # 헤더+실행 2건
        reg = RG.load_registry(cli)
        assert set(reg.rows) == set(res.registry.rows)
        R.check_integrity(reg)
        assert len(list(Path(tmp).glob("원장_*.xlsx"))) >= 1                       # 실행마다 로컬 백업
        # 승인 흐름: 사람이 시트의 확인상태 칸을 바꾼다
        acc[0]["products"][1]["name"] = "예시 오메가3 60캡슐 2개"
        RG.run_sync(cli, reader(acc), now=day(3), backup_dir=tmp, lock_path=LOCK)
        ph = cli.grids[M.SHEET_PROD]
        px = {h: i for i, h in enumerate(ph[0])}
        assert ph[1][px["확인상태"]] == M.C_PENDING
        ph[1][px["확인상태"]] = M.C_APPROVE
        RG.run_sync(cli, reader(acc), now=day(4), backup_dir=tmp, lock_path=LOCK)
        reg = RG.load_registry(cli)
        assert ("example01", "예시 오메가3 60캡슐 2개") in reg.rows
        # 이력 줄 삭제(누가 지움) → 무결성 중단·쓰기 없음
        del cli.grids[M.SHEET_ACCT][2]
        n_writes = len(cli.writes)
        try:
            RG.run_sync(cli, reader(acc), now=day(5), backup_dir=tmp, lock_path=LOCK)
        except R.RegistryIntegrityError:
            pass
        else:
            raise AssertionError("이력 줄 삭제를 못 잡음")
        assert len(cli.writes) == n_writes
    ok("시트5·RAW·정렬·번호·재로드·백업·시트 승인·무결성 중단")


def t14_ledger_read_fail_and_dry_run():
    print("[R14] 대장 읽기 실패=전체 중단 · 미리보기=쓰기 없음")
    cli = FakeClient()

    def boom():
        raise RuntimeError("403 권한 없음")
    try:
        RG.run_sync(cli, boom, now=day(1), backup_dir=None, lock_path=LOCK)
    except RuntimeError:
        pass
    else:
        raise AssertionError("대장 읽기 실패인데 진행됨")
    assert cli.writes == [] and cli.batches == [] and cli.grids == {}
    res = RG.run_sync(cli, reader(base()), now=day(1), backup_dir=None, dry_run=True, lock_path=LOCK)
    assert res.events and cli.writes == [] and cli.grids == {}
    ok("읽기 실패=아무것도 안 씀·미리보기=변경 목록만")


def t15_format_equivalence():
    print("[R15] 읽는 경로별 표시형식 차이 = 변경 아님(실측 2026-09-28: 엑셀 백업 vs 구글시트 표시값)")
    from datetime import datetime as _dt
    xlsx_like = [A("fmt01", "정형식", "형식상사", "pw", 31508400, "셀독", [
        P("형식 상품", ("500", "840", "10", "", _dt(2026, 8, 4), _dt(2026, 8, 18)))])]
    sheet_like = [A("fmt01", "정형식", "형식상사", "pw", "31,508,400", "셀독", [
        P("형식 상품", ("500", "840", "10", "", "26.8.4", "26.08.18"))])]
    reg = R.Registry()
    R.sync(reg, snap_of(xlsx_like), now=day(1))
    res = R.sync(reg, snap_of(sheet_like), now=day(2))
    assert res.events == [], kinds(res.events)
    row = reg.rows[("fmt01", "형식 상품")]
    assert row.acct["계약금"] == "31508400" and row.growth["그로스 출고일자"] == "2026-08-18", (row.acct, row.growth)
    for raw, want in (("2026-08-18", "2026-08-18"), ("2026/8/18", "2026-08-18"), ("26.08.18.", "2026-08-18"),
                      ("불가", "불가"), ("전량", "전량"), ("1,000개", "1,000개"), ("-", "-"), ("26.13.40", "26.13.40")):
        assert M.canon(raw) == want, (raw, M.canon(raw), want)
    assert M.canon_pw("1,234") == "1,234"                                        # 비밀번호는 원문 유지
    ok("쉼표 숫자·날짜 표기 통일·글자값/잘못된 날짜/비밀번호 원문 유지")


def t16_backfill():
    print("[R16] 소급 구축 — 과거 사본 날짜순 재생·사본별 동기화기록·원장 차 있으면 거부")
    day1 = base()
    day2 = copy.deepcopy(day1)
    day2[0]["pw"] = "new#456"
    day3 = [a for a in copy.deepcopy(day2) if a["aid"] != "nopd"]
    snaps = [(day(3), "관리대장_261003.xlsx", reader(day3)),        # 순서 섞어 넣어도 날짜순 재생
             (day(1), "관리대장_261001.xlsx", reader(day1)),
             (day(2), "관리대장_261002.xlsx", reader(day2))]
    cli = FakeClient()
    res = RG.run_backfill(cli, snaps, dry_run=True, lock_path=LOCK)
    assert cli.grids == {} and len(res) == 3                                         # 미리보기=쓰기 없음
    with tempfile.TemporaryDirectory() as tmp:
        res = RG.run_backfill(cli, snaps, backup_dir=tmp, lock_path=LOCK)
        reg = RG.load_registry(cli)
        R.check_integrity(reg)
        pw = [h for h in reg.history if h.item == "비밀번호"][0]
        assert pw.eff == "2026-10-02" and pw.old == "pass!123", pw
        stop = [h for h in reg.history if h.account_id == "nopd" and h.kind == M.K_STOP][0]
        assert stop.eff == "2026-10-03" and stop.source == "대장에서 계정 삭제"
        sync_rows = cli.grids[M.SHEET_SYNC]
        assert len(sync_rows) == 4, sync_rows                                        # 헤더 + 사본 3개
        assert "관리대장_261003.xlsx" in sync_rows[1][-1] and "관리대장_261001.xlsx" in sync_rows[3][-1]
        assert len(list(Path(tmp).glob("원장_*.xlsx"))) == 1                         # 소급 결과 로컬 백업
        n = len(cli.writes)
        try:
            RG.run_backfill(cli, snaps, backup_dir=tmp, lock_path=LOCK)
        except R.RegistryIntegrityError as exc:
            assert "이미" in str(exc)
        else:
            raise AssertionError("원장이 차 있는데 소급을 또 함")
        assert len(cli.writes) == n
    ok("날짜순·효력일=사본날짜·사본별 기록·백업·재실행 거부")


def t17_write_coupang_check():
    print("[R17] 쿠팡확인 쓰기 — 두 열만·줄키 우선·이력 불변·헤더 이름 탐지·검증")
    cli = FakeClient()
    with tempfile.TemporaryDirectory() as tmp:
        RG.run_sync(cli, reader(base()), now=day(1), backup_dir=tmp, lock_path=LOCK)
    before = copy.deepcopy(cli.grids)
    ix = {h: i for i, h in enumerate(cli.grids[M.SHEET_MAIN][0])}
    other = [c for h, c in ix.items() if h not in ("쿠팡확인", "쿠팡확인일")]
    checks = {"example01": ("확인됨", "2026-10-02"),
              ("example01", " 예시  오메가3 60캡슐 "): ("미등록", "2026-10-02"),     # 줄키(공백 정규화)가 우선
              "demo333": ("비밀번호불일치", "2026-10-02"),
              "ghost": ("로그인실패", "2026-10-02")}                                  # 원장에 없음 → 경고
    logs: list = []
    n_writes = len(cli.writes)
    assert RG.write_coupang_check(cli, checks, dry_run=True, on_log=logs.append, lock_path=LOCK) == 3
    assert cli.grids == before and len(cli.writes) == n_writes                       # 미리보기 = 무변경
    assert any("ghost" in m for m in logs), logs
    assert RG.write_coupang_check(cli, checks, lock_path=LOCK) == 3
    main = cli.grids[M.SHEET_MAIN]
    got = {(r[ix["계정아이디"]], r[ix["상품명"]]): (r[ix["쿠팡확인"]], r[ix["쿠팡확인일"]]) for r in main[1:]}
    assert got[("example01", "예시 비타민C 120정")] == ("확인됨", "2026-10-02")
    assert got[("example01", "예시 오메가3 60캡슐")] == ("미등록", "2026-10-02")
    assert got[("demo333", "예시 마스카라")] == ("비밀번호불일치", "2026-10-02")
    assert got[("sample22", "예시 캠핑테이블")] == ("", "")                         # 대상 아님 = 그대로
    old_main = {(r[ix["계정아이디"]], r[ix["상품명"]]): r for r in before[M.SHEET_MAIN][1:]}
    for r in main[1:]:
        o = old_main[(r[ix["계정아이디"]], r[ix["상품명"]])]
        assert [r[c] for c in other] == [o[c] if c < len(o) else "" for c in other], r   # 다른 열 불변
    assert all(cli.grids[s] == before[s] for s in (*M.HISTORY_SHEETS, M.SHEET_SYNC))   # 이력·동기화기록 불변
    assert cli.writes[-1] == (M.SHEET_MAIN, "S2", True), cli.writes[-1]              # 두 열 범위·RAW
    reg = RG.load_registry(cli)
    R.check_integrity(reg)
    assert reg.rows[("example01", "예시 오메가3 60캡슐")].coupang == "미등록"
    assert RG.write_coupang_check(cli, {"example01": ("확인됨", "2026-10-02")}, lock_path=LOCK) == 1   # 이미 확인됨인 줄은 변경 아님
    # 헤더 이름으로 탐지: 열 순서가 바뀌어도 쿠팡확인 칸을 찾는다
    moved = FakeClient()
    moved.grids[M.SHEET_MAIN] = [["메모", *main[0]], *[["x", *r] for r in main[1:]]]
    assert RG.write_coupang_check(moved, {"sample22": ("판매중지", "2026-10-03")}, lock_path=LOCK) == 1
    mx = {h: i for i, h in enumerate(moved.grids[M.SHEET_MAIN][0])}
    row = next(r for r in moved.grids[M.SHEET_MAIN][1:] if r[mx["계정아이디"]] == "sample22")
    assert (row[mx["쿠팡확인"]], row[mx["쿠팡확인일"]], row[0]) == ("판매중지", "2026-10-03", "x")
    # 검증: 값 6종·날짜 형식·원장 없음
    _expect(ValueError, lambda: RG.write_coupang_check(cli, {"example01": ("정상", "2026-10-02")}, lock_path=LOCK), "미지 값")
    _expect(ValueError, lambda: RG.write_coupang_check(cli, {"example01": ("확인됨", "26.10.02")}, lock_path=LOCK), "날짜 형식")
    _expect(R.RegistryIntegrityError, lambda: RG.write_coupang_check(FakeClient(), {}, lock_path=LOCK), "원장 없음")
    ok("미리보기 무변경·줄키 우선·다른 열/이력 불변·S2 RAW·재로드·열 이동 탐지·검증 예외")


def t17b_check_during_pending_rename():
    print("[R17b] 상품명 변경 확인필요 중 — 대장 새 이름의 쿠팡확인을 원장 옛 이름 줄에 기록(D-069)")
    # 라이브 output(22) 2026-10-16: 상품이력 #92 '코골이 방지 기구'→'코골이 방지 기구(' · #105 '팔찌경보기'→'팔찌경보기 JN104'
    # 가 9-30부터 확인필요 → 새 이름 줄이 원장에 없어 쿠팡확인이 매일 '원장에 없는 대상 2건'으로 빠짐.
    cli = FakeClient()
    acc = base()
    with tempfile.TemporaryDirectory() as tmp:
        RG.run_sync(cli, reader(acc), now=day(1), backup_dir=tmp, lock_path=LOCK)
        acc = copy.deepcopy(acc)
        for pr in acc[0]["products"]:
            if pr["name"] == "예시 오메가3 60캡슐":
                pr["name"] = "예시 오메가3 60캡슐 2개"
        RG.run_sync(cli, reader(acc), now=day(2), backup_dir=tmp, lock_path=LOCK)
    ix = {h: i for i, h in enumerate(cli.grids[M.SHEET_MAIN][0])}
    names = [r[ix["상품명"]] for r in cli.grids[M.SHEET_MAIN][1:] if r[ix["계정아이디"]] == "example01"]
    assert "예시 오메가3 60캡슐" in names and "예시 오메가3 60캡슐 2개" not in names, names   # 전제: 보류 중
    logs: list = []
    n = RG.write_coupang_check(cli, {("example01", "예시 오메가3 60캡슐 2개"): ("확인됨", "2026-10-16")},
                               on_log=logs.append, lock_path=LOCK)
    assert n == 1, n
    row = next(r for r in cli.grids[M.SHEET_MAIN][1:] if r[ix["상품명"]] == "예시 오메가3 60캡슐")
    assert (row[ix["쿠팡확인"]], row[ix["쿠팡확인일"]]) == ("확인됨", "2026-10-16"), row
    assert not any("원장에 없음" in m for m in logs), logs
    assert any("확인필요" in m for m in logs), logs
    R.check_integrity(RG.load_registry(cli))
    ok("확인필요 중 새 이름 쿠팡확인 → 옛 이름 줄에 기록·'원장에 없음' 없음·무결성 유지")


def t17c_auto_rename_judge():
    print("[R17c] 상품명 변경 자동 판단(D-070) — 글자 규칙·AI 같음/다름 자동 처리·AI 장애만 확인필요·기존 확인필요 자동 처리")
    from coupang_analytics import registry_judge as J
    ix = None

    def hist(cli):
        rows = cli.grids[M.SHEET_PROD]
        h = rows[0]
        return [dict(zip(h, r + [""] * (len(h) - len(r)))) for r in rows[1:]]

    def names(cli):
        g = cli.grids[M.SHEET_MAIN]
        i = g[0].index("상품명")
        return {r[i] for r in g[1:]}

    def rename(acc, old, new):
        acc = copy.deepcopy(acc)
        for pr in acc[0]["products"]:
            if pr["name"] == old:
                pr["name"] = new
        return acc
    calls = []

    def ask_same(system, user):
        calls.append(user)
        return {"items": [{"id": 1, "verdict": "same", "reason": "용량 표기 덧붙임"}]}

    def ask_diff(system, user):
        calls.append(user)
        return {"items": [{"id": 1, "verdict": "different", "reason": "다른 용량 상품"}]}

    def ask_fail(system, user):
        raise RuntimeError("openai down")
    cli = FakeClient()
    acc = base()
    with tempfile.TemporaryDirectory() as tmp:
        RG.run_sync(cli, reader(acc), now=day(1), backup_dir=tmp, lock_path=LOCK)
        # (1) 글자 규칙 — 괄호만 다름(실측 '코골이 방지 기구(') → AI 호출 없이 이름 변경·확인필요 없음
        acc = rename(acc, "예시 오메가3 60캡슐", "예시 오메가3 60캡슐(")
        RG.run_sync(cli, reader(acc), now=day(2), backup_dir=tmp, lock_path=LOCK, judge=J.make_judge(ask_same))
        assert "예시 오메가3 60캡슐(" in names(cli) and "예시 오메가3 60캡슐" not in names(cli), names(cli)
        assert not calls and not any(r["확인상태"] == M.C_PENDING for r in hist(cli)), "글자 규칙 = AI 없이·보류 없음"
        # (2) AI 같음 → 자동 이름 변경(이력 이어짐)
        acc = rename(acc, "예시 비타민C 120정", "예시 비타민C 120정 대용량")
        RG.run_sync(cli, reader(acc), now=day(3), backup_dir=tmp, lock_path=LOCK, judge=J.make_judge(ask_same))
        reg = RG.load_registry(cli)
        assert ("example01", "예시 비타민C 120정 대용량") in reg.rows and ("example01", "예시 비타민C 120정") not in reg.rows
        assert reg.rows[("example01", "예시 비타민C 120정 대용량")].registered == "2026-10-01", "이력 이어짐"
        assert calls and not any(r["확인상태"] == M.C_PENDING for r in hist(cli))
        # (3) AI 다름 → 옛 줄 관리중단 + 새 줄 신규(보류 없음)
        acc = rename(acc, "예시 비타민C 120정 대용량", "예시 비타민C 120정 대용량 2개")
        RG.run_sync(cli, reader(acc), now=day(4), backup_dir=tmp, lock_path=LOCK, judge=J.make_judge(ask_diff))
        reg = RG.load_registry(cli)
        assert ("example01", "예시 비타민C 120정 대용량 2개") in reg.rows
        assert status(reg, "example01", "예시 비타민C 120정 대용량")[0] == M.ST_STOPPED
        assert not any(r["확인상태"] == M.C_PENDING for r in hist(cli))
        # (4) AI 장애 → 이번만 확인필요 → 다음 실행(AI 정상) 자동 승인 + 원래 줄 확인상태 '승인'·확인자 'AI 자동'
        acc = rename(acc, "예시 오메가3 60캡슐(", "예시 오메가3 60캡슐 리뉴얼")
        RG.run_sync(cli, reader(acc), now=day(5), backup_dir=tmp, lock_path=LOCK, judge=J.make_judge(ask_fail))
        pend = [r for r in hist(cli) if r["확인상태"] == M.C_PENDING]
        assert len(pend) == 1 and pend[0]["변경값"] == "예시 오메가3 60캡슐 리뉴얼", pend
        RG.run_sync(cli, reader(acc), now=day(6), backup_dir=tmp, lock_path=LOCK, judge=J.make_judge(ask_same))
        reg = RG.load_registry(cli)
        assert ("example01", "예시 오메가3 60캡슐 리뉴얼") in reg.rows and ("example01", "예시 오메가3 60캡슐(") not in reg.rows
        orig = next(r for r in hist(cli) if r["번호"] == pend[0]["번호"])
        assert (orig["확인상태"], orig["확인자"]) == (M.C_APPROVE, "AI 자동"), orig
        assert any(r["비고"].startswith(f"#{pend[0]['번호']} 자동 승인") for r in hist(cli))
        assert not any(r["확인상태"] == M.C_PENDING for r in hist(cli))
        R.check_integrity(reg)
        again = RG.run_sync(cli, reader(acc), now=day(7), backup_dir=tmp, lock_path=LOCK, judge=J.make_judge(ask_same))
        assert again.events == [], kinds(again.events)                       # 다시 처리하지 않음
    ok("글자 규칙 무보류·AI 같음=이름 이어짐·AI 다름=관리중단+신규·AI 장애만 확인필요→다음 실행 자동 승인·원래 줄 표시")


def t18_previous_password():
    print("[R18] 직전 비밀번호 — 변경 없음=None·직전값·계정아이디 변경 추적")
    reg = R.Registry()
    acc = base()
    R.sync(reg, snap_of(acc), now=day(1))
    assert R.previous_password(reg, "example01") is None
    assert R.previous_password(reg, "없는계정") is None
    acc[0]["pw"] = "second#2"
    R.sync(reg, snap_of(acc), now=day(2))
    assert R.previous_password(reg, "example01") == "pass!123"
    acc[0]["pw"] = "third#3"
    R.sync(reg, snap_of(acc), now=day(3))
    assert R.previous_password(reg, "example01") == "second#2"
    acc[0]["pw"] = "second#2"                                     # 이전 값으로 되돌림 → 현재와 같은 값은 건너뜀
    R.sync(reg, snap_of(acc), now=day(4))
    assert R.previous_password(reg, "example01") == "third#3"
    acc[1]["pw"] = ""                                             # 비움 → 같은 값 복원: 이전값 '' 건너뛰고
    R.sync(reg, snap_of(acc), now=day(5))                         # 현재와 같은 '0012' 도 건너뜀 → None
    acc[1]["pw"] = "0012"
    acc[3]["pw"] = "np!2"
    R.sync(reg, snap_of(acc), now=day(5, 19))
    assert R.previous_password(reg, "sample22") is None
    for a in acc:
        if a["aid"] == "nopd":
            a["aid"] = "nopd2"
    res = R.sync(reg, snap_of(acc), now=day(6))
    assert (M.SHEET_ACCT, M.K_RENAME_ACCT, "nopd2", "", "계정아이디") in kinds(res.events), kinds(res.events)
    res.events[[e.kind for e in res.events].index(M.K_RENAME_ACCT)].confirm = M.C_APPROVE
    R.sync(reg, snap_of(acc), now=day(7))
    assert ("nopd2", "") in reg.rows
    assert R.previous_password(reg, "nopd2") == "np!1"                   # 옛 아이디(nopd) 이력까지 이어 봄
    ok("None·직전값·되돌림 건너뜀·계정아이디 변경 추적")
