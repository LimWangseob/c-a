"""상품이력관리원장 검증 — t19_to_input_list ~ t25_settle_only_sheet (12개).

verify_registry_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_registry_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_registry_common import (  # noqa: E402
    A, FakeClient, P, ROOT, _expect, base, day, kinds, ok, reader, snap_of, status)

import copy
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from coupang_analytics import registry as R  # noqa: E402
from coupang_analytics import registry_gsheet as RG  # noqa: E402
from coupang_analytics import registry_model as M  # noqa: E402


def t19_to_input_list():
    print("[R19] 원장 → 입력 — 관리중만·ledger 전체 줄·비번맵·as_of")
    reg = R.Registry()
    acc = base()
    acc[0]["products"].append(P("예시 유산균 30포"))
    R.sync(reg, snap_of(acc), now=day(1))
    acc[0]["products"][1]["struck"] = True                        # 오메가3 관리중단(10/2)
    R.sync(reg, snap_of(acc), now=day(2))
    il = R.to_input_list(reg)
    by = {a.account_id: a for a in il.accounts}
    assert set(by) == {"example01", "sample22", "nopd"}, set(by)  # demo333(계정 취소선) 제외
    ex = by["example01"]
    assert [p.name for p in ex.products] == ["예시 비타민C 120정", "예시 유산균 30포"]
    assert ex.ledger_products == {"예시 비타민C 120정", "예시 오메가3 60캡슐", "예시 유산균 30포"}
    assert (ex.representative, ex.business_name) == ("홍길동", "(주)예시상사")
    assert by["sample22"].products == [] and by["sample22"].ledger_products == {"예시 캠핑테이블"}
    assert by["nopd"].products == []
    assert il.ledger_account_ids == {"example01", "sample22", "demo333", "nopd"}   # 관리중단 계정도 줄 존재
    assert all(p.options and p.options[0].label == "" for p in ex.products)
    assert ex.products[0].inbound_summary == "출고일 : 2026-09-12\n요청수량 : 100 · 작업수량 : 80 · 박스 : 3"
    past = {a.account_id: a for a in R.to_input_list(reg, "2026-10-01").accounts}
    assert "예시 오메가3 60캡슐" in [p.name for p in past["example01"].products]   # 10/1엔 관리중
    pw = R.password_map(reg)
    assert pw == {"example01": "pass!123", "sample22": "0012", "nopd": "np!1"}, pw
    ok("관리중 계정·상품만·ledger_products/ids 전체·요약·as_of 과거·비번맵(중단 계정 제외)")


def t20_write_lock():
    print("[R20] 원장 쓰기 잠금 — 겹치면 대기 후 중단(쓰기 0)·미리보기 통과·예외 시 해제·프로세스 강제종료 시 OS 자동 해제")
    import subprocess
    from coupang_analytics import registry_lock as RL
    lock = str(Path(tempfile.mkdtemp(prefix="reglock20_")) / "_원장.lock")
    cli = FakeClient()
    RG.run_sync(cli, reader(base()), now=day(1), backup_dir=None, lock_path=lock)
    orig_wait = RL.LOCK_WAIT_SEC
    RL.LOCK_WAIT_SEC = 0.3
    try:
        with RL.registry_lock(lock):                               # 다른 원장 쓰기가 진행 중인 상황
            n, nb = len(cli.writes), len(cli.batches)
            logs: list = []
            _expect(R.RegistryLockError, lambda: RG.run_sync(cli, reader(base()), now=day(2), backup_dir=None,
                                                             lock_path=lock, log=logs.append), "run_sync 잠금")
            _expect(R.RegistryLockError, lambda: RG.write_coupang_check(
                cli, {"example01": ("확인됨", "2026-10-02")}, lock_path=lock), "쿠팡확인 잠금")
            _expect(R.RegistryLockError, lambda: RG.run_backfill(FakeClient(), [], lock_path=lock), "소급 잠금")
            assert len(cli.writes) == n and len(cli.batches) == nb, cli.writes[n:]   # 막히면 쓰기 0
            assert any("대기" in m for m in logs), logs
            assert RG.write_coupang_check(cli, {"example01": ("확인됨", "2026-10-02")}, dry_run=True,
                                          lock_path=lock) == 2                    # 미리보기는 잠금 무관
            RG.run_sync(cli, reader(base()), now=day(2), backup_dir=None, dry_run=True, lock_path=lock)
        try:                                                        # 블록 안 예외 → 해제
            with RL.registry_lock(lock):
                raise KeyError("boom")
        except KeyError:
            pass
        assert RG.write_coupang_check(cli, {"example01": ("확인됨", "2026-10-02")}, lock_path=lock) == 2
        # 다른 프로세스가 잠금을 쥔 채 강제 종료 → OS 가 풀어 즉시 획득(오래된 잠금 추측 로직 없음)
        code = ("import sys,time; sys.path.insert(0, sys.argv[1]);"
                "from coupang_analytics.registry_lock import registry_lock\n"
                "with registry_lock(sys.argv[2]):\n print('LOCKED', flush=True); time.sleep(60)")
        child = subprocess.Popen([sys.executable, "-c", code, str(ROOT / "src"), lock],
                                 stdout=subprocess.PIPE, text=True)
        try:
            assert child.stdout.readline().strip() == "LOCKED"
            _expect(R.RegistryLockError, lambda: RL.registry_lock(lock).__enter__(), "자식이 쥔 잠금")
        finally:
            child.kill()
            child.wait(10)
        with RL.registry_lock(lock, wait_sec=5):
            pass
    finally:
        RL.LOCK_WAIT_SEC = orig_wait
    ok("run_sync·쿠팡확인·소급 잠금 중단+쓰기 0·대기 로그·미리보기 통과·예외 해제·강제종료 후 즉시 획득")


def t21_company_stock():
    print("[R21] 회사보유재고 — 늘 첫 탭(D-183)·'창고 , 수량개' 표기·'-'=0·음수 경고·동일상품명(공백/대소문자 무시)·그 열만·미매칭 보존")
    from coupang_analytics import company_stock as CS
    assert [CS.parse_qty(v) for v in ("  5,670 ", "-", "- 1", " ", "abc", 12)] == [5670, 0, -1, None, None, 12]
    stock_cli = FakeClient()
    stock_cli.grids["Sheet1"] = [["재고현황 26.08.20 기준"], ["창고", "구분", "바코드", "상품명", " 현재고", "셀독"],
                                 ["김포1", "공산품", "1", "햄스트링기구 R010", "  2,360 ", "셀독"],
                                 ["검단", "공산품", "2", "햄스트링기구  R010", "  24 "],        # 다른 창고 → 이어 씀
                                 ["김포1", "공산품", "9", "햄스트링기구 R010", "  40 "],        # 같은 창고 → 그 창고 합산
                                 ["검단", "건기식", "3", "파미젠 NMN 정 60정", "  -  "],       # '-' = 0
                                 ["김포2", "공산품", "", "코스프레 w205", "- 3 "],             # 음수 → 경고
                                 ["김포2", "공산품", "", "재고미상", "확인중"],               # 숫자 아님 → 제외
                                 ["", "공산품", "", "창고미상", "5"]]                        # 창고 없음 → 제외
    stock_cli.grids["건기식_260929"] = [[], [], ["", "", "창고", "상품명", "현재고"],
                                        ["", "", "검단", "웰빙곳간 알부민 120정", "1203"]]
    assert CS.resolve_tab(stock_cli) == "Sheet1"                                   # 늘 첫 탭(D-183 · 링크 gid 안 씀)
    led0 = FakeClient()
    led0.grids["셀독리스트"] = [["사업자명", "계정아이디", "상품명", "회사보유재고"]]
    res0 = CS.run_company_stock("https://x/edit?gid=2#gid=2", "L", dry_run=True,          # 둘째 탭 링크도 첫 탭
                                stock_client=stock_cli, ledger_client=led0)
    assert res0.stock_sheet == "Sheet1", res0.stock_sheet                           # 11-06~09 옛 참고용 탭 읽던 오류
    stock, warns = CS.read_stock(stock_cli.grids["Sheet1"])
    assert stock[CS.name_key("햄스트링기구 R010")] == ("햄스트링기구 R010", {"김포1": 2400, "검단": 24}), stock
    assert CS.stock_text(stock[CS.name_key("햄스트링기구 R010")][1]) == "김포1 , 2,400개 / 검단 , 24개"
    assert CS.stock_text(stock[CS.name_key("파미젠 NMN 정 60정")][1]) == "검단 , 0개"
    assert CS.stock_text(stock[CS.name_key("코스프레 w205")][1]) == "김포2 , -3개" and any("음수" in w for w in warns)
    assert CS.name_key("재고미상") not in stock and CS.name_key("창고미상") not in stock
    assert sum("확인 필요 — 제외" in w for w in warns) == 2, warns
    assert CS.stock_text({"김포2": 150}) == "김포2 , 150개"                                  # 소유자 예시 표기
    gun = CS.read_stock(stock_cli.grids["건기식_260929"])[0]
    assert CS.stock_text(gun[CS.name_key("웰빙곳간 알부민 120정")][1]) == "검단 , 1,203개"
    # 새 양식(11.04 '[재고] 현황' Sheet1): 팔래트/박스 줄 · '제품명(판매처 제품명)'·'총입고수량' · 줄마다 창고별 합산(D-141)
    pallet = [["재고현황 26.11.04 기준"],
              ["창고", "팔래트/박스 넘버", "이미지", "제품명(판매처 제품명)", " 옵션(색상or스타일)", "바코드 No.",
               "총박스수", "총입고수량", "박스별 입고수량", "비고"],
              ["3PL인천", "1", "", "가습기 YG0192", " N", "880", "18", "216", "12"],
              ["3PL인천", "2", "", "가습기 YG0192", " N", "880", "18", "216", "12"],             # 같은 창고 = 합산
              ["김포2", "", "", "가습기 YG0192", "", "", "", "10", "", "재확인필요"],              # 다른 창고 = 이어 씀
              ["3PL인천", "3", "", "슬라이딩선반 YG0197 / 발열장갑 W009", " N", "", "45 / 4", "45 / 96", "1 / 24"],  # 한 팔래트 두 상품
              ["3PL인천", "4", "", "아기욕조 A001 / 발열장갑 W009", " N", "", "12 / 4", "192 / 96", "16 / 24"],
              ["3PL김포", "", "", "규조토발매트 2-2 (당근)", "", "", "", "-", "", "3PL김포 검수중"],    # '-' = 0
              ["3PL김포", "", "", "A/B 겸용 / 받침", "", "", "", "7"]]                              # 수량 하나 = 이름 그대로
    got, warns2 = CS.read_stock(pallet)
    assert CS.stock_text(got[CS.name_key("가습기 YG0192")][1]) == "3PL인천 , 432개 / 김포2 , 10개", got
    assert got[CS.name_key("슬라이딩선반 YG0197")][1] == {"3PL인천": 45}, got
    assert got[CS.name_key("아기욕조 A001")][1] == {"3PL인천": 192}, got
    assert got[CS.name_key("발열장갑 W009")][1] == {"3PL인천": 192}, got                    # 두 팔래트 합산
    assert got[CS.name_key("규조토발매트 2-2 (당근)")][1] == {"3PL김포": 0}, got
    assert got[CS.name_key("A/B 겸용 / 받침")][1] == {"3PL김포": 7} and not warns2, (got, warns2)
    # 관리대장: 회사보유재고 열(상품명 오른쪽)·다른 열은 절대 불변
    hdr = ["구분", "대표자명", "사업자명", "계정아이디", "비밀번호", "상품명", "회사보유재고", "그로스 재고 (자동갱신 09.29)"]
    led = FakeClient()
    led.grids["셀독리스트"] = [["예시"], hdr,
                               ["", "홍길동", "(주)예시", "ex01", "pw!1", "햄스트링기구R010", "", "11"],   # 공백 무시
                               ["", "", "", "", "", "파미젠 nmn 정 60정\n(노출명 전체)", "5", "12"],       # 대소문자·첫 줄
                               ["", "", "", "", "", "없는상품", "검단 , 7개 / 김포2 , 1,200개", "13"],    # 앱이 쓴 옛 값 + 없음 판정 → 재고원장 없음
                               ["", "", "", "", "", "메모상품", "0개 (계약자 관리상품)", "13"],            # 사람이 적은 메모 = 유지(D-156)
                               ["", "", "", "", "", "빈칸상품", "", "13"],                                # 빈 칸 → 재고원장 없음
                               ["", "", "", "", "", "--", "9", ""],                                     # 상품명 아님
                               ["", "김예시", "예시마켓", "sm22", "0012", "햄스트링기구 R010", "", "14"]]  # 다른 계정 같은 값
    before = copy.deepcopy(led.grids["셀독리스트"])

    def ai_none(_s, u):                                                                      # AI 가 '해당 없음' 으로 답함
        return {"items": [{"id": int(i), "pick": None, "reason": "없음"} for i in re.findall(r"^L(\d+)\.", u, re.M)]}
    res = CS.run_company_stock("https://x/edit?gid=1", "L", dry_run=True, stock_client=stock_cli, ledger_client=led, ask=ai_none)
    assert (res.matched, res.changed, res.stock_sheet) == (3, 5, "Sheet1") and not led.writes     # 미리보기 = 쓰기 0
    assert res.unmatched == [("(주)예시", "없는상품"), ("(주)예시", "빈칸상품")], res.unmatched
    assert res.memo == [("(주)예시", "메모상품")], res.memo
    res = CS.run_company_stock("https://x/edit?gid=1", "L", stock_client=stock_cli, ledger_client=led, ask=ai_none)
    head = f"회사보유재고 (자동갱신 {datetime.now():%m.%d})"                                  # 그로스 재고처럼(소유자 2026-10-21)
    assert led.writes == [("셀독리스트", "G3", False), ("셀독리스트", "G2", False)], led.writes   # 데이터 구간 + 머리글 1회
    assert led.grids["셀독리스트"][1][6] == head, led.grids["셀독리스트"][1]
    g = led.grids["셀독리스트"]
    ham = "김포1 , 2,400개 / 검단 , 24개"
    assert [r[6] for r in g[2:]] == [ham, "검단 , 0개", "재고원장 없음", "0개 (계약자 관리상품)", "재고원장 없음", "9", ham], [r[6] for r in g[2:]]
    for new, old in zip(g, before):
        assert new[:6] + new[7:] == old[:6] + old[7:], (new, old)                                # 다른 열 불변
    assert CS.run_company_stock("https://x/edit?gid=1", "L", stock_client=stock_cli, ledger_client=led,
                                ask=ai_none).changed == 0 and len(led.writes) == 2                # 같은 날·같은 값 = 쓰기 없음
    # AI 가 판단하지 못한 줄 = '없음'이 아님 → 기존값 유지(장애·AI 없음·답에서 빠진 줄)
    for bad_ask in (None, lambda _s, _u: (_ for _ in ()).throw(RuntimeError("down")), lambda _s, _u: {"items": []}):
        led3 = FakeClient()
        led3.grids["셀독리스트"] = copy.deepcopy(before)
        res3 = CS.run_company_stock("https://x/edit?gid=1", "L", stock_client=stock_cli, ledger_client=led3, ask=bad_ask)
        assert [r[6] for r in led3.grids["셀독리스트"][2:]] == [ham, "검단 , 0개", "검단 , 7개 / 김포2 , 1,200개",
                                                               "0개 (계약자 관리상품)", "", "9", ham], led3.grids["셀독리스트"]
        assert len(res3.undecided) == 3 and not res3.unmatched and not res3.memo, res3
    for auto in ("", "재고원장 없음", "검단 , 1,505개 / 김포2 , 3개", "(그레이) 검단 , 599개 / (핑크) 검단 , -2개"):
        assert CS._auto_written(auto), auto
    for memo in ("0개", "-", "검단, 개", "0개\n(전량입고)", "8849 긴팔 164개\n8258 긴팔 120개"):
        assert not CS._auto_written(memo), memo
    # 직원이 머리글에 날짜를 붙여도 찾음(실측 10-21 '회사보유재고 (10.20기준)' → 열 못 찾아 역기록 실패)
    led2 = FakeClient()
    led2.grids["셀독리스트"] = [["예시"], hdr[:6] + ["회사보유재고 (10.20기준)", hdr[7]]] + copy.deepcopy(before[2:])
    assert CS.run_company_stock("https://x/edit?gid=1", "L", stock_client=stock_cli, ledger_client=led2).matched == 3
    assert led2.grids["셀독리스트"][1][6] == head, led2.grids["셀독리스트"][1]
    bad = FakeClient()
    bad.grids["셀독리스트"] = [hdr[:6]]
    _expect(ValueError, lambda: CS.write_company_stock(bad, stock), "회사보유재고 열 없음")
    ok("탭 선택·창고별 표기(같은 창고 합산)·'-'=0·음수/비숫자 경고·공백/대소문자/첫 줄 매칭·계정 공통값·미매칭 보존·그 열만·미리보기 0")


def t21d_company_stock_ai_decides():
    print("[R21d] 회사재고 판정 = AI — 규칙은 후보만·완전 일치만 그대로·쿠팡 상품명 전달·AI 못 하면 기존값·새 색상 줄 재판정(D-157)")
    from coupang_analytics import company_stock as CS, company_stock_match as M
    rows = [["창고", "상품명", "현재고"]] + [[w, n, q] for w, n, q in (
        ("김포2", "안전화 Y003 (250)", "165"), ("김포2", "안전화 Y003 (260)", "16"), ("3PL김포", "비강확장기 HR-01BK", "2,682"),
        ("검단", "신형타프 R008 (블랙)", "1,476"), ("검단", "신형타프 R008 (베이지)", "208"), ("검단", "속싸개 (그레이)", "599"),
        ("검단", "속싸개 (핑크)", "299"), ("검단", "같은이름상품", "3"))]
    stock, _w = CS.read_stock(rows)
    idx = M.build_index(stock)
    # 진짜 사례: 모델번호만 같은 다른 상품 — 규칙 후보는 AI 앞에 놓일 뿐, 확정이 아니다
    assert M.match_rules(stock, idx, "드라이기거치대 Y003", "드라이기거치대 Y003")[0]                  # 규칙은 후보를 낸다
    seen: list = []

    def ask(_s, user):
        seen.append(user)
        out = []
        for i, line in re.findall(r"^L(\d+)\. (.*)$", user, re.M):
            pick = None
            if "비강확장기" in line.split(" · 후보:")[0]:
                pick = next(int(n) for n, c in re.findall(r"(\d+)\) ([^|]+)", line.split(" · 후보:")[1]) if "비강확장기" in c)
            elif "신형타프" in line.split(" · 후보:")[0]:
                pick = 1
            out.append({"id": int(i), "pick": pick, "reason": "시험"})
        return {"items": out}
    hdr = ["구분", "대표자명", "사업자명", "계정아이디", "비밀번호", "상품명", "회사보유재고"]
    grid = [["예시"], hdr,
            ["", "홍", "갑", "a1", "pw", "드라이기거치대 Y003", "재고원장 없음"],
            ["", "", "", "", "", "코골이 방지 기구", ""],
            ["", "", "", "", "", "신형타프 R008 (블랙 Free)", ""],
            ["", "", "", "", "", "같은이름상품", ""]]
    titles = {"드라이기거치대 Y003": "드라이기거치대 Y003", "코골이 방지 기구": "코골이 방지 비강확장기 숨통박사 자석 패치 80매"}
    title_of = lambda _a, n: titles.get(n, "")                                                     # noqa: E731
    led = FakeClient()
    led.grids["셀독리스트"] = copy.deepcopy(grid)
    cache: dict = {}
    res = CS.write_company_stock(led, stock, title_of=title_of, ask=ask, cache=cache)
    got = [r[6] for r in led.grids["셀독리스트"][2:]]
    assert got == ["재고원장 없음", "3PL김포 , 2,682개", "검단 , 1,476개", "검단 , 3개"], got            # 안전화 재고가 드라이기에 붙으면 오류
    assert res.matched == 3 and res.unmatched == [("갑", "드라이기거치대 Y003")], res
    assert "관리대장: 같은이름상품" not in "".join(seen) and "숨통박사" in "".join(seen)                        # 완전 일치는 안 물음·쿠팡 상품명은 전달
    assert "안전화 Y003 (250) 외 1줄" in "".join(seen)                                               # 색상·사이즈 줄 = 한 후보
    # AI 를 못 쓰면 규칙 값으로 넘어가지 않는다
    led2 = FakeClient()
    led2.grids["셀독리스트"] = copy.deepcopy(grid)
    res2 = CS.write_company_stock(led2, stock, title_of=title_of, ask=None, cache={})
    assert [r[6] for r in led2.grids["셀독리스트"][2:]] == ["재고원장 없음", "", "", "검단 , 3개"], res2
    assert len(res2.undecided) == 3, res2
    # 저장된 판정 재사용 · 규칙 후보에 새 색상 줄이 생기면 다시 판정
    keys = M.match_rules(stock, idx, "신형타프 R008 (블랙 Free)")[0]
    assert M.from_cache(cache, stock, "신형타프 R008 (블랙 Free)", "", keys)[0] == keys
    assert M.from_cache(cache, stock, "신형타프 R008 (블랙 Free)", "", keys + ["신형타프r008(블랙2)"]) is None
    # D-192: 근거가 한국어가 아닌 저장 판정(실측 13건 · 모두 '근거 한국어' 지시 전 10-17~11-04) = 다시 판정(로그·결과 한국어)
    ck = M._cache_key("신형타프 R008 (블랙 Free)", "")
    eng = dict(cache)
    eng[ck] = {**cache[ck], "why": "Candidate 1 '신형타프 R008 (블랙)' matches the product '신형타프 R008'."}
    assert M.from_cache(eng, stock, "신형타프 R008 (블랙 Free)", "", keys) is None, "영어 근거 재사용"
    eng[ck] = {**cache[ck], "why": "후보 1 '신형타프 R008 (블랙)'과 모델번호 일치"}
    assert M.from_cache(eng, stock, "신형타프 R008 (블랙 Free)", "", keys)[0] == keys, "한국어 근거는 그대로"
    # 묶음 답(번호 범위 밖)·많은 줄 = 나눠 물음(응답 잘림 방지)
    calls: list = []
    many = [(i, f"상품{i}", "") for i in range(1, 62)]
    M.ask_ai(lambda _s, u: calls.append(u) or {"items": []}, many, stock, idx, {}, print)
    assert len(calls) == 3, len(calls)

    class Wb:
        got: dict = {}

        def account_sheets(self):
            return ["갑"]

        def account_ids_of(self, _b):
            return ["a1"]

        def products_of(self, _b):
            return ["드라이기거치대 Y003", "신형타프 R008 (블랙 Free)", "같은이름상품"]

        def registered_name(self, _b, _p):
            return ""

        def set_company_stock(self, _b, p, t):
            self.got[p] = t
    wb = Wb()
    CS.apply_to_workbook(wb, stock, cache=cache, title_of=title_of)                                 # 계정목록도 같은 판정
    assert wb.got == {"드라이기거치대 Y003": CS.STOCK_NONE, "신형타프 R008 (블랙 Free)": "검단 , 1,476개",
                      "같은이름상품": "검단 , 3개"}, wb.got
    wb2 = Wb()
    wb2.got = {}
    CS.apply_to_workbook(wb2, stock, cache={}, title_of=title_of)
    assert wb2.got == {"같은이름상품": "검단 , 3개"}, wb2.got                                         # 판정 전 = 공란(규칙으로 채우지 않음)
    ok("드라이기≠안전화·줄임말 대장명=쿠팡 상품명으로 판정·완전 일치만 무문의·AI 없으면 기존값·새 줄 재판정·30줄씩·계정목록 동일")


def t21c_company_stock_index_none():
    print("[R21c] 계정목록 회사보유재고 — AI 없음 판정 = 재고원장 없음 · 판단 기록 없음 = 공란")
    from coupang_analytics import company_stock as CS, company_stock_match as M

    class Wb:
        def __init__(self):
            self.got = {}

        def account_sheets(self):
            return ["갑"]

        def account_ids_of(self, _b):
            return ["a1"]

        def products_of(self, _b):
            return ["있는상품", "없는상품", "처음상품"]

        def registered_name(self, _b, _p):
            return ""

        def set_company_stock(self, _b, p, t):
            self.got[p] = t
    stock = {CS.name_key("있는상품"): ("있는상품", {"김포2": 5})}
    cache = {M._cache_key("없는상품", ""): {"stock": [], "why": "없음", "date": "2026-01-01"}}     # 날짜 지나도 마지막 판정 유지
    wb = Wb()
    assert CS.apply_to_workbook(wb, stock, cache=cache) == 1
    assert wb.got == {"있는상품": "김포2 , 5개", "없는상품": CS.STOCK_NONE}, wb.got
    ok("없음 판정 표기·판단 기록 없는 상품은 공란")


def t21e_company_stock_option_format():
    print("[R21e] 재고 현황 새 양식(11.17 '한다로지넷 실재고현황') — 첫 탭·머리글 이름·가용재고·'옵션명 수량'·K 접두=3PL김포(D-337)")
    from coupang_analytics import company_stock as CS
    new = [["한다로지넷 (3PL인천, 김포 재고현황) - 11/17(화) 마감기준"], [],
           ["상품명 앞에 K가 붙지 않은것 : 3PL 인천\n상품명 앞에 K가 붙은 것 : 3PL김포"],
           ["창고", "상품명", "옵션명", "가용재고", "옵션코드", "바코드번호"],
           ["3PL김포", "KLED 스탠드 T2088", "화이트", "31", "1678619", "S0036433482380"],   # 소유자 예시 '화이트 31'
           ["3PL김포", "KLED 스탠드 T2088", "블랙", "97", "1678618", "S0036433482378"],
           ["3PL김포", "K가습기 HJ093", "-", "96", "1678656", "8801121340112"],          # '-' = 옵션 없음 → 수량만
           ["3PL인천", "가습기 HJ093", "-", "10", "1675000", "8801121340112"],           # K 뗀 이름 = 같은 상품 → 창고 이어 씀
           ["3PL김포", "K기저귀가방 CL02", "화이트", "0", "1678385", "880"],
           ["3PL김포", "K기저귀가방 CL02", "-", "0", "1678384", "880"],                 # 옵션 섞임 = 수량만 조각
           ["3PL인천", "헬스매트 HM001", "퍼플", "-3", "1679282", "200"],                # 음수 = 그대로 + 경고
           ["3PL인천", "헬스매트 HM001", "핑크", "45", "1679279", "200"],
           ["3PL인천", "햄스트링기구 R010", "", "1,500", "1675486", "880"],              # 빈 옵션 = 수량만
           ["3PL인천", "KF94 마스크", "-", "5", "1", "2"]]                               # 인천 줄의 K = 이름 그대로
    stock_cli = FakeClient()
    stock_cli.grids["한다로지넷 실재고현황"] = new
    stock_cli.grids["재고현황"] = [["재고현황 26.11.03 기준"], [], ["창고", "팔래트/박스 넘버", "이미지", "제품명(판매처 제품명)",
                                   " 옵션(색상or스타일)", "바코드 No.", "총박스수", "총입고수량"],
                                  ["3PL인천", "1", "", "가습기 HJ093", " N", "880", "18", "216"]]
    assert CS.resolve_tab(stock_cli) == "한다로지넷 실재고현황"
    stock, warns = CS.read_stock(new)
    txt = {shown: CS.stock_text(wh) for shown, wh in stock.values()}
    assert txt == {"LED 스탠드 T2088": "3PL김포 , 화이트 31 / 블랙 97",
                   "가습기 HJ093": "3PL김포 , 96개 / 3PL인천 , 10개",
                   "기저귀가방 CL02": "3PL김포 , 화이트 0 / 0",
                   "헬스매트 HM001": "3PL인천 , 퍼플 -3 / 핑크 45",
                   "햄스트링기구 R010": "3PL인천 , 1,500개",
                   "KF94 마스크": "3PL인천 , 5개"}, txt
    assert len(warns) == 1 and "음수" in warns[0] and "헬스매트" in warns[0], warns
    # 머리글 = 위치 아닌 이름(열 순서·머리글 행이 바뀌어도) · 안내 줄 없으면 K 를 떼지 않음
    moved = [["옵션명", "바코드번호", "가용재고", "상품명", "창고"], ["블랙", "1", "7", "KLED 스탠드 T2088", "3PL김포"]]
    assert {s: CS.stock_text(w) for s, w in CS.read_stock(moved)[0].values()} == {"KLED 스탠드 T2088": "3PL김포 , 블랙 7"}
    # '현재고'·'가용재고' 둘 다 있으면 소유자 말대로 현재고 · 수량 칸 이름을 모르면 멈춤(폴백 없음)
    both = [["창고", "상품명", "가용재고", "현재고"], ["김포2", "가", "1", "9"]]
    assert CS.read_stock(both)[0][CS.name_key("가")][1] == {"김포2": 9}
    _expect(ValueError, lambda: CS.read_stock([["창고", "상품명", "재고수량"], ["김포2", "가", "1"]]), "수량 칸 이름 모름")
    # 관리대장 역기록 — 옵션 표기도 앱이 쓴 값으로 알아봄(다음 실행에 사람 메모로 남지 않게)
    led = FakeClient()
    led.grids["셀독리스트"] = [["사업자명", "계정아이디", "상품명", "회사보유재고"],
                               ["(주)예시", "ex01", "LED 스탠드 T2088", ""],
                               ["", "", "가습기 HJ093", "김포2 , 3개"],
                               ["", "", "사라진상품", "3PL김포 , 화이트 31 / 블랙 97"],          # 앱이 쓴 옵션 표기 → 재고원장 없음
                               ["", "", "메모상품", "화이트 30개 입고예정"]]                      # 사람 메모 = 유지

    def ai_none(_s, u):
        return {"items": [{"id": int(i), "pick": None, "reason": "없음"} for i in re.findall(r"^L(\d+)\.", u, re.M)]}
    res = CS.run_company_stock("https://x/edit?gid=9", "L", stock_client=stock_cli, ledger_client=led, ask=ai_none)
    assert res.stock_sheet == "한다로지넷 실재고현황" and res.items == 6, res
    assert [r[3] for r in led.grids["셀독리스트"][1:]] == ["3PL김포 , 화이트 31 / 블랙 97", "3PL김포 , 96개 / 3PL인천 , 10개",
                                                          CS.STOCK_NONE, "화이트 30개 입고예정"], led.grids["셀독리스트"]
    for auto in ("3PL김포 , 화이트 31 / 블랙 97", "3PL김포 , 화이트 0 / 0", "3PL인천 , 퍼플 -3 / 핑크 45 / 3PL김포 , 5개",
                 "(화이트) 3PL김포 , 블랙 L 1,200 / 250 3"):
        assert CS._auto_written(auto), auto
    for memo in ("화이트 31", "화이트 30개 입고예정", "31 / 3PL김포 , 5개"):
        assert not CS._auto_written(memo), memo
    ok("첫 탭·머리글 이름·가용재고(현재고 우선)·옵션명 수량·'-'/빈칸=수량만·K 접두 김포 합침·옵션 표기 역기록·메모 유지")


def t21b_company_stock_match():
    print("[R21b] 회사재고 매칭(D-072) — 괄호 앞/안·색상별 줄·모델번호(R20=R020·쿠팡 상품명)·번호 다른 함정·AI·저장 결과")
    from coupang_analytics import company_stock as CS, company_stock_match as M
    rows = [["창고", "상품명", "현재고"]] + [[w, n, q] for w, n, q in (
        ("검단", "보냉백 BG001", "4"), ("검단", "신형타프 R008 (블랙)", "1,476"), ("검단", "신형타프 R008 (베이지)", "208"),
        ("검단", "속싸개 (그레이)", "599"), ("검단", "속싸개 (핑크)", "299"), ("검단", "와이어빨래줄 R020", "1,020"),
        ("검단", "전동눈썹정리기 HS0030", "48"), ("검단", "젤타입손세정기 HB153", "7"), ("검단", "HB153 바닥청소솔", "3"),
        ("검단", "인덕션 A003", "2"), ("김포2", "변신큐브 A003", "162"), ("검단", "미니가습기 JK8601", "5"),
        ("검단", "파미젠 스트레스 엔 테아닌 프리미엄 60정", "1,008"))]
    stock, _w = CS.read_stock(rows)
    idx = M.build_index(stock)
    txt = lambda name, title="": M.text_of(stock, M.match_rules(stock, idx, name, title)[0], CS.stock_text)         if M.match_rules(stock, idx, name, title)[0] else None   # noqa: E731
    assert txt("보냉백 BG001(벅스 3중 다용도 보온 보냉백)") == "검단 , 4개"                   # 괄호 앞(실측)
    assert txt("자동손세정기 HB153(젤타입손세정기 HB153)") == "검단 , 7개"                    # 괄호 안 = 재고 이름(바닥청소솔 아님)
    assert txt("신형타프 R008 (블랙 Free)") == "검단 , 1,476개"                              # 색상 맞춤
    assert txt("속싸개") == "(그레이) 검단 , 599개 / (핑크) 검단 , 299개"                      # 색상별 전부
    assert txt("와이어 빨래줄 R20") == "검단 , 1,020개"                                       # 모델번호 앞 0 무시
    assert txt("전동눈썹정리기 HS0300") is None                                               # 대장 오타만으론 안 맞춤
    assert txt("전동눈썹정리기 HS0300", "전동눈썹정리기 HS0030") == "검단 , 48개"               # 쿠팡 상품명 번호로
    assert txt("변신큐브 A003(이큐나라 6 in 1)") == "김포2 , 162개" and txt("A003 장난감") is None   # 번호 겹침 = 판단 안 함
    assert txt("미니가습기 JK8602") is None                                                   # 번호 한 글자 다름 = 다른 상품
    seen = []

    def ask(system, user):
        seen.append(user)
        assert "L1." in user and "JK8601" in user
        return {"items": [{"id": 1, "pick": None, "reason": "모델번호 다름"},
                          {"id": 2, "pick": 1, "reason": "PHARMIZEN=파미젠"}]}
    cache: dict = {}
    got = M.ask_ai(ask, [(1, "미니가습기 JK8602", ""), (2, "PHARMIZEN 스트레스 엔 테아닌 기능성 영양제", "")],
                   stock, idx, cache, print)
    assert list(got) == [2] and stock[got[2][0][0]][0] == "파미젠 스트레스 엔 테아닌 프리미엄 60정", got
    assert M.from_cache(cache, stock, "PHARMIZEN 스트레스 엔 테아닌 기능성 영양제")[0] == got[2][0]   # 저장 결과 재사용
    assert M.from_cache(cache, stock, "미니가습기 JK8602") == ([], "")                              # '없음'은 그날만
    logs: list = []
    assert M.ask_ai(lambda s, u: (_ for _ in ()).throw(RuntimeError("down")), [(1, "x", "")], stock, idx, {}, logs.append) == {}
    assert any("AI 매칭 실패" in m for m in logs), logs
    with tempfile.TemporaryDirectory() as d:
        M.save_cache(cache, d)
        assert M.load_cache(d) == cache
    ok("괄호 앞/안·색상·모델번호(0 무시·쿠팡 상품명)·번호 겹침/한 글자 다름 = 안 맞춤·AI 고름/없음·장애 로그·저장 재사용")


def t22_name_rules():
    print("[R22] 이름 규칙 — 띄어쓰기·대소문자만 변경=자동 이름변경 · 색상 분리=옛 줄 중단+색상 신규 · 진짜 변경=보류 유지")
    g = ("100", "80", "3", "", "", "")
    reg = R.Registry()
    base_acc = [A("fe1", "대표", "비엔케이", "pw", products=[P("와이어 빨래줄 R20", g), P("신형타프 R008"),
                                                             P("보냉백 BG001")])]
    R.sync(reg, snap_of(base_acc), now=day(1))
    acc = [A("fe1", "대표", "비엔케이", "pw", products=[P("와이어빨래줄 r20", ("100", "90", "3", "", "", "")),
                                                        P("신형타프 R008 (블랙)"), P("신형타프 R008 (베이지)"),
                                                        P("보냉백 BG002")])]
    res = R.sync(reg, snap_of(acc), now=day(2))
    ks = kinds(res.events)
    # 1) 띄어쓰기·대소문자만 → 즉시 이름 변경(확인완료·자동반영), 보류 없음·이력 이어짐·같은 실행 그로스 수정도 새 이름에
    auto = [e for e in res.events if e.kind == M.K_CONFIRMED]
    assert [(e.old, e.new, e.confirm) for e in auto] == [("와이어 빨래줄 R20", "와이어빨래줄 r20", M.C_AUTO)], auto
    assert ("fe1", "와이어빨래줄 r20") in reg.rows and ("fe1", "와이어 빨래줄 R20") not in reg.rows
    assert reg.rows[("fe1", "와이어빨래줄 r20")].registered == "2026-10-01"                       # 이력 이어짐
    assert (M.SHEET_GROWTH, M.K_EDIT, "fe1", "와이어빨래줄 r20", "그로스 작업수량") in ks
    assert status(reg, "fe1", "와이어빨래줄 r20") == (M.ST_ACTIVE, "")
    # 2) 색상 분리 → 옛 줄 관리중단 + 색상 줄 신규(이름변경 보류 아님)
    assert (M.SHEET_PROD, M.K_STOP, "fe1", "신형타프 R008", "관리상태") in ks
    assert (M.SHEET_PROD, M.K_NEW_PROD, "fe1", "신형타프 R008 (블랙)", "") in ks
    assert (M.SHEET_PROD, M.K_NEW_PROD, "fe1", "신형타프 R008 (베이지)", "") in ks
    # 3) 진짜 이름 변경(코드 변경)은 여전히 확인필요 보류
    held = [e for e in res.events if e.kind == M.K_RENAME_PROD]
    assert [(e.old, e.new, e.confirm) for e in held] == [("보냉백 BG001", "보냉백 BG002", M.C_PENDING)], held
    assert not any(e.kind == M.K_RENAME_PROD and "신형타프" in e.new for e in res.events)
    il = R.to_input_list(reg)
    assert sorted(p.name for p in il.accounts[0].products) == [
        "보냉백 BG001", "신형타프 R008 (베이지)", "신형타프 R008 (블랙)", "와이어빨래줄 r20"]      # 대장과 일치(보류 1건 제외)
    R.check_integrity(reg)
    old = R.as_of(reg, "2026-10-01")
    assert ("fe1", "와이어 빨래줄 R20") in old and ("fe1", "와이어빨래줄 r20") not in old          # 과거 복원 = 옛 이름
    assert old[("fe1", "와이어 빨래줄 R20")]["그로스 작업수량"] == "80"
    assert R.sync(reg, snap_of(acc), now=day(3)).events == []                                     # 재실행 잡음 없음
    # 1:1 이 아니면(같은 키 새 이름 2개) 자동 판단 안 함 → 일반 규칙
    reg2 = R.Registry()
    R.sync(reg2, snap_of([A("x1", "대", "상사", "pw", products=[P("캠핑 의자")])]), now=day(1))
    r2 = R.sync(reg2, snap_of([A("x1", "대", "상사", "pw", products=[P("캠핑의자"), P("캠핑의 자")])]), now=day(2))
    assert not any(e.kind == M.K_CONFIRMED for e in r2.events), kinds(r2.events)
    ok("자동 이름변경(자동반영·이력/그로스 이어짐·과거 복원)·색상 분리=중단+신규·진짜 변경 보류·1:1 아닐 때 제외")


def t23_company_stock_skip_logged():
    print("[R23] 회사재고 미설정·SA 미등록 = 조용히 넘기지 않고 '생략' 안내 로그(오류 아님·쓰기 없음)")
    from coupang_analytics import company_stock as CS
    from coupang_analytics import gsheet_api
    from coupang_analytics import pipeline_gsheet as PG
    calls: list = []
    orig_run, orig_sa, orig_apply = CS.run_company_stock, gsheet_api.load_sa_info, CS.apply_to_workbook
    CS.run_company_stock = lambda *a, **k: calls.append("run")
    CS.apply_to_workbook = lambda *a, **k: calls.append("apply") or 0
    try:
        for stock, inp, want in (("", "L", "재고현황 링크(stock/url) 미설정"), ("S", "", "관리대장 링크(gsheet/input_url) 미설정"),
                                 (None, None, "재고현황 링크(stock/url)·관리대장 링크(gsheet/input_url) 미설정")):
            logs: list = []
            PG.push_company_stock(stock, inp, logs.append)
            assert len(logs) == 1 and want in logs[0] and "생략" in logs[0], logs
        logs = []
        PG.inject_company_stock(object(), "", logs.append)
        assert len(logs) == 1 and "stock/url" in logs[0] and "생략" in logs[0], logs
        gsheet_api.load_sa_info = lambda *a, **k: None                      # SA 키 미등록
        logs = []
        PG.push_company_stock("S", "L", logs.append)
        PG.inject_company_stock(object(), "S", logs.append)
        assert len(logs) == 2 and all("서비스계정 키 미등록" in m and "생략" in m for m in logs), logs
        assert calls == [], calls                                               # 생략 경로 = 반영·주입 호출 없음
        assert not any("실패" in m or "⚠" in m for m in logs)                  # 오류가 아니라 안내
    finally:
        CS.run_company_stock, gsheet_api.load_sa_info, CS.apply_to_workbook = orig_run, orig_sa, orig_apply
    ok("링크 미설정 3경우·계정목록 주입 미설정·SA 미등록 각 1줄 안내·반영 호출 없음·오류 표기 아님")


def t23b_company_stock_read_fail_is_error():
    print("[R23b] 회사 재고현황 머리를 못 읽음 = ❌ 오류(종합 오류 수에 잡힘)·읽은 탭 이름 표시 · 워크북 값은 안 건드림 (T-47 · output (37) 11-13~)")
    from coupang_analytics import company_stock as CS
    from coupang_analytics import gsheet_api
    from coupang_analytics import pipeline_gsheet as PG
    from coupang_analytics import run_result as RR

    def bad_read(values):
        raise ValueError("재고현황 상단 15행에서 '창고'·'상품명(제품명)'·'현재고(총입고수량)' 헤더를 찾지 못함")
    applied: list = []
    orig = (gsheet_api.load_sa_info, gsheet_api.GSheetClient, CS.resolve_tab, CS.read_stock, CS.apply_to_workbook)
    try:
        gsheet_api.load_sa_info = lambda *a, **k: {"x": 1}
        gsheet_api.GSheetClient = lambda url, on_log=None: SimpleNamespace(read_values=lambda tab: [])
        CS.resolve_tab = lambda client: "재고현황(11월)"
        CS.read_stock = bad_read
        CS.apply_to_workbook = lambda *a, **k: applied.append(1) or 0
        logs: list = []
        PG.inject_company_stock(object(), "S", logs.append)
        assert len(logs) == 1 and "❌" in logs[0] and "'재고현황(11월)'" in logs[0] and "헤더를 찾지 못함" in logs[0], logs
        assert applied == [], "못 읽으면 주입 안 함(값 규칙 그대로)"
        assert RR.is_error(RR.SALES, logs[0]) and RR.is_error(RR.RANKS, logs[0]), "종합 오류 줄로 셈"
    finally:
        (gsheet_api.load_sa_info, gsheet_api.GSheetClient, CS.resolve_tab, CS.read_stock, CS.apply_to_workbook) = orig
    ok("머리 못 읽음 → ❌ 한 줄(탭 이름·사유) · 주입 없음 · 종합 오류로 셈")


def t24_mistaken_account_id():
    print("[R24] 계정아이디 형식 오류(비밀번호 오입력 등) = 원장에 안 넣음·이미 들어간 것은 '오입력' 표시(정산·로그인 제외)·로그 가림(D-103)")
    BAD = "!!x9secret"
    # (1) 옛 코드가 넣어 버린 상황 재현(형식 검사 끔) → 새 코드로 다시 동기화
    orig = R.valid_account_id
    R.valid_account_id = lambda aid: True
    reg = R.Registry()
    try:
        R.sync(reg, snap_of([A("good1", "대표", "상사", "pw1", products=[P("상품A")]),
                             A(BAD, "대표", "상사", "pw1", products=[P("상품A")])]), now=day(1))
    finally:
        R.valid_account_id = orig
    assert reg.account_rows(BAD), "재현 실패(옛 코드처럼 들어가야)"
    res = R.sync(reg, snap_of([A("good1", "대표", "상사", "pw1", products=[P("상품A")])]), now=day(2))
    mk = [e for e in res.events if e.kind == M.K_MISTAKE]
    assert len(mk) == 1 and mk[0].account_id == BAD and mk[0].new == M.ST_MISTAKE, kinds(res.events)
    assert reg.mistaken_ids() == {BAD} and status(reg, BAD, "상품A")[0] == M.ST_MISTAKE
    assert not any(e.kind == M.K_STOP and e.account_id == BAD for e in res.events), "오입력 뒤 관리중단 중복"
    R.check_integrity(reg)
    res2 = R.sync(reg, snap_of([A("good1", "대표", "상사", "pw1", products=[P("상품A")])]), now=day(3))
    assert not res2.events, f"두 번째 동기화에 또 기록: {kinds(res2.events)}"
    assert BAD not in [a.account_id for a in R.to_input_list(reg).accounts], "오입력 계정이 입력으로"
    assert all(BAD not in RG._describe(h) for h in reg.history), "로그 문구에 오입력 값 노출"
    # (2) 대장에 새로 들어온 형식 오류 계정 = 원장에 안 넣고 경고(값은 경고에 안 씀)
    reg2 = R.Registry()
    res3 = R.sync(reg2, snap_of([A("good1", "대표", "상사", "pw1"), A(BAD, "대표", "상사", "pw1")]), now=day(1))
    assert not reg2.account_rows(BAD) and any("형식 오류" in w for w in res3.warnings), res3.warnings
    assert not any(BAD in w for w in res3.warnings), "경고에 오입력 값 노출"
    ok("옛 오입력 = '오입력' 1회·관리중단 중복 없음·무결성 유지·입력 제외·로그 가림 · 새 오입력 = 원장에 안 넣음+경고")


def t25_settle_only_sheet():
    from coupang_analytics import registry_settle as RS
    from coupang_analytics.settlement_accounts import SettleAccount
    print("[R25] 정산전용계정 시트(사람 편집) → 정산전용이력 자동 기록(신규·수정·관리중단·목록 삭제·비번 로그 생략)·한 번만(D-103)")
    cli = FakeClient()
    logs: list = []
    accts = [SettleAccount("own1", "대표-디프", "pwA"), SettleAccount("cons1", "홍길동-위탁상사", "pwB"),
             SettleAccount("ledger1", "대표-대장계정", "pwC"), SettleAccount("one1", "디프픽", "pwD")]
    added = RS.import_rows(cli, accts, skip_ids={"ledger1"}, own_ids={"own1"}, today="2026-10-21")
    assert added == ["own1", "cons1", "one1"], added
    assert cli.grids[RS.SHEET_SETTLE][3][4:6] == ["", "디프픽"], "한 단어 이름 = 사업자명(표시 이름 그대로)"
    rows = cli.grids[RS.SHEET_SETTLE]
    assert rows[0] == list(RS.SETTLE_HEADER) and rows[1][3] == "우리사업자" and rows[2][3] == "위탁" and rows[2][4:6] == ["홍길동", "위탁상사"]
    assert RS.import_rows(cli, accts, skip_ids={"ledger1"}, own_ids={"own1"}, today="2026-10-21") == [], "두 번 넣음"
    ch = RS.sync_settle(cli, day(21), logs.append)
    assert [c[2] for c in ch].count(RS.K_NEW) == 3, ch
    assert RS.sync_settle(cli, day(22), logs.append) == [], "변경 없는데 또 기록"
    rows[2][7] = "pwNEW"                                  # 비밀번호 변경
    rows[1][0], rows[1][2] = "관리중단", "2026-10-23"       # 관리중단
    ch = RS.sync_settle(cli, day(23), logs.append)
    assert {(c[0], c[3]) for c in ch} == {("cons1", "비밀번호"), ("own1", "관리상태"), ("own1", "중단일")}, ch
    assert not any("pwNEW" in m or "pwB" in m for m in logs), "로그에 비밀번호 값"
    del rows[2]
    ch = RS.sync_settle(cli, day(24), logs.append)
    assert ch == [("cons1", "위탁상사", RS.K_GONE, "", "", "")], ch
    hist = cli.grids[RS.SHEET_SETTLE_HIST]
    nos = [int(r[0]) for r in hist[1:] if r]
    assert nos == sorted(nos, reverse=True) and sorted(nos) == list(range(1, len(nos) + 1)), nos   # 최신 위·번호 연속
    rows.append(rows[1][:])                               # 같은 계정 두 줄 = 오류(쓰기 없음)
    try:
        RS.sync_settle(cli, day(25), logs.append)
    except RS.SettleSheetError:
        pass
    else:
        raise AssertionError("같은 계정ID 두 줄인데 통과")
    ok("가져오기(대장 계정 제외·우리사업자 구분)·신규/수정/중단/삭제 이력·재실행 0건·비번 로그 생략·번호 연속·중복 줄 오류")
