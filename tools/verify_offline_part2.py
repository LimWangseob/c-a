"""오프라인 실증 — t1_ai_match_d009 ~ t1_data_quality_summary (7개).

verify_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_offline_common import _ok  # noqa: E402

import tempfile
from pathlib import Path
import openpyxl  # noqa: E402

from coupang_analytics import config  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402


def t1_ai_match_d009():
    print("[36] AI 중심 매칭 + VID 고정(D-009) — 의미 매칭·색상 필터·고정·실패 대체·충돌·동명 병합")
    import json as _json
    from coupang_analytics import product_match_ai as PMA
    from coupang_analytics.input_list import Option, Product
    from coupang_analytics.match_anchor import load_anchors, save_anchors
    from coupang_analytics.product_match import build_tracked

    def cand(title, opts, status="판매중"):
        return Product(name=title, title=title, kind=config.KIND_CONTRACT, sale_status=status,
                       options=[Option(lbl, [vid], []) for lbl, vid in opts])

    def vids(tp):
        return sorted(v for o in tp.options for v in o.vendor_item_ids)

    def run(ledger, disc, ask, anchors=None, vendor_ok=True):
        out = PMA.match_ledger(ledger, disc, anchors=anchors or {}, vendor_ok=vendor_ok, ask=ask, today="2026-10-09")
        tracked, n = build_tracked(ledger, PMA.resolved(out))
        return out, tracked, n

    calls = []

    def fake(answer):
        def ask(system, user):
            calls.append(user)
            return {"matches": answer}
        return ask

    def boom(system, user):
        calls.append(user)
        raise RuntimeError("가짜 AI 장애")

    # ① 실측(봄날 10/09): 대장 약칭 '크리스마스트리 R060 (골드)' ↔ WING 등록명 '크리스마스 미니트리'(골드/실버 옵션)
    #    글자 규칙은 못 잡음 → AI 가 고르고, 색상 필터로 골드 옵션만(실버 섞임 금지).
    disc = [cand("크리스마스 미니트리", [("골드 Free", "v_g"), ("실버 Free", "v_s")]),
            cand("크리스마스풍선세트 (골드)", [("1세트 골드세트", "v_bal")])]
    led = [Product(name="크리스마스 풍선세트 (골드)"), Product(name="크리스마스트리 R060 (골드)")]
    out, t, n = run(led, disc, fake([{"line": 1, "pick": "C0", "confidence": "medium", "reason": "트리"}]))
    assert vids(t[1]) == ["v_g"], f"트리 줄은 골드 옵션만이어야: {vids(t[1])}"
    assert vids(t[0]) == ["v_bal"] and out.picks[0].how == "exact", "풍선세트 = 정확일치(AI 불필요)"
    assert t[1].ledger_name == "크리스마스트리 R060 (골드)" and n == 2, "대장명 이월·매칭 수"
    assert set(out.anchors) == {"크리스마스 풍선세트 (골드)", "크리스마스트리 R060 (골드)"}, "정확·medium 은 고정"
    assert "C1" not in calls[-1] or "L0." not in calls[-1], "정확일치 줄/후보는 AI 질문에서 빠져야"
    _ok("의미 매칭(약칭↔등록명)·색상 필터(골드만)·정확일치는 AI 없이·대장명 이월·고정 저장")

    # ② 고정: 다음 날 AI 가 죽어도 같은 VID(호출 0) / 상품조회 실패일=스냅샷 유지 / VID 사라짐=재매칭
    anchors = out.anchors
    calls.clear()
    _o2, t2, _ = run(led, disc, boom, anchors=anchors)
    assert vids(t2[1]) == ["v_g"] and vids(t2[0]) == ["v_bal"] and not calls, "고정이면 AI 호출 없이 같은 VID"
    _o3, t3, _ = run(led, [], boom, anchors=anchors, vendor_ok=False)
    assert vids(t3[1]) == ["v_g"], f"상품조회 실패일에도 고정 VID 유지(스냅샷): {vids(t3[1])}"
    disc_new = [cand("크리스마스 미니트리 NEW", [("골드 Free", "v_g2")]), disc[1]]
    o4, t4, _ = run(led, disc_new, fake([{"line": 1, "pick": "C0", "confidence": "high", "reason": "재등록"}]),
                    anchors=anchors)
    assert vids(t4[1]) == ["v_g2"] and any("사라짐" in x for x in o4.notes), "고정 VID 가 사라지면 다시 매칭"
    _ok("고정: AI 장애에도 같은 VID·상품조회 실패일 스냅샷 유지·VID 사라지면 재매칭")

    # ③ AI 실패 → 글자 규칙 결과로 대체(고정 안 함) / null=미매칭 / low=매칭하되 고정 안 함
    led5 = [Product(name="헬스매트 HM001"), Product(name="접이식 정리함 JK0026")]
    disc5 = [cand("헬스매트 HM001 대형", [("", "v_mat")]), cand("수납 바구니", [("", "v_box")])]
    o5, t5, _ = run(led5, disc5, boom)
    assert vids(t5[0]) == ["v_mat"] and o5.picks[0].how == "rule" and not o5.anchors, "AI 실패 = 규칙 대체·고정 안 함"
    assert any("AI 매칭 실패" in x for x in o5.notes), "AI 실패는 로그로 명시"
    o6, t6, _ = run(led5, disc5, fake([{"line": 0, "pick": "C0", "confidence": "low"}, {"line": 1, "pick": None}]))
    assert vids(t6[0]) == ["v_mat"] and not o6.anchors, "low = 매칭하되 고정 안 함(다음 날 재판단)"
    assert vids(t6[1]) == [], "null = 미매칭(VID 없음 → 블록 미생성 D-008)"
    _ok("AI 실패=규칙 대체(고정 안 함)·null=미매칭·낮은 확신=고정 안 함")

    # ④ 충돌: 색상 다른 같은 상품군은 한 상품 공유 허용, 다른 상품 두 줄이 같은 후보 → 하나만
    disc7 = [cand("신형타프", [("블랙 Free", "v_b"), ("베이지 Free", "v_e")]), cand("기타", [("", "v_x")])]
    led7 = [Product(name="신형타프 R008 (블랙)"), Product(name="신형타프 R008 (베이지)"), Product(name="캠핑의자 CH01")]
    ans = [{"line": 0, "pick": "C0", "confidence": "high"}, {"line": 1, "pick": "C0", "confidence": "high"},
           {"line": 2, "pick": "C0", "confidence": "low"}]
    o7, t7, _ = run(led7, disc7, fake(ans))
    assert vids(t7[0]) == ["v_b"] and vids(t7[1]) == ["v_e"], f"색상 줄은 같은 상품 공유·색상별 옵션: {vids(t7[0])} {vids(t7[1])}"
    assert vids(t7[2]) == [] and any("먼저 차지" in x for x in o7.notes), "다른 상품 줄의 중복 선택은 미매칭+경고"
    _ok("색상 줄은 한 상품 공유(색상별 옵션)·다른 상품 중복 선택=미매칭+경고")

    # ⑤ 동명 병합 유지(2026-09-29): 같은 등록명 판매중 리스팅은 함께(별도 블록) · 판매중지 리스팅은 제외
    disc8 = [cand("팔찌경보기 JN104", [("1개", "v_1")]), cand("팔찌경보기 JN104", [("1개", "v_2")]),
             cand("팔찌경보기 JN104", [("1개", "v_dead")], status="판매중지")]
    _o8, t8, _ = run([Product(name="팔찌경보기 JN104")], disc8, boom)
    assert vids(t8[0]) == ["v_1", "v_2"], f"같은 이름 판매중 리스팅 함께·판매중지 제외: {vids(t8[0])}"
    _ok("동명 판매중 리스팅 함께 추적(별도 블록)·판매중지 리스팅 제외")

    # ⑥ 큰 계정(후보 > 30): 줄마다 추린 후보에 진짜 상품이 들어가야 + 응답 방어(범위 밖·형식 오류 무시)
    big = [cand(f"무관 상품 {i:03d}", [("", f"v{i}")]) for i in range(200)] + [cand("디프 고주파마사지기 DYM046", [("", "v_dym")])]
    calls.clear()
    _o9, t9, _ = run([Product(name="EMS고주파마시지기 DYM046")], big,
                     fake([{"line": 0, "pick": "C200", "confidence": "high"}, {"line": 9, "pick": "C1"}, "x"]))
    n_cands = sum(1 for ln in calls[-1].splitlines() if ln.startswith("C"))
    assert vids(t9[0]) == ["v_dym"] and "C200." in calls[-1] and n_cands <= PMA.SHORTLIST_K, \
        f"후보 추리기에 진짜 상품 포함·후보 수 제한({n_cands})"
    assert PMA.parse_response({"matches": [{"line": "L0", "pick": "C999"}, {"line": 0, "pick": "zz"}]}, [0], [1]) == {}
    _ok("큰 계정 후보 추리기(진짜 상품 포함·15개 이내)·잘못된 AI 응답 방어")

    # ⑧ 소유자 2026-10-09 "첫째 상품명 동일, 둘째 글자보다 문구 전체의 의미"
    #  (a) 상품명 동일 = AI 없이 확정 — 대장 본문/괄호가 쿠팡 '노출명'과 같아도(등록명이 달라도) 동일로 본다
    disc10 = [cand("내부등록명 A", [("", "v_a")]), cand("헬스 장갑", [("", "v_g")])]
    calls.clear()
    o10 = PMA.match_ledger([Product(name="HM001 (디프 두꺼운 헬스매트)")], disc10, anchors={}, vendor_ok=True,
                           ask=boom, expo={"v_a": "디프 두꺼운 헬스매트"}, today="2026-10-09")
    assert o10.picks[0].how == "exact" and o10.picks[0].di == 0 and not calls, "괄호 속 이름=노출명 → 상품명 동일(AI 없음)"
    #      색상만 다른 줄(본문=등록명)은 둘 다 상품명 동일로 같은 상품 공유(실측 휴라엘 신형타프 블랙/베이지) → 색상별 옵션
    taf = [cand("신형타프 R008", [("블랙 Free", "v_bk"), ("베이지 Free", "v_be")])]
    o10b, t10b, _ = run([Product(name="신형타프 R008 (블랙 Free)"), Product(name="신형타프 R008 (베이지 Free)")], taf, boom)
    assert [o10b.picks[i].how for i in (0, 1)] == ["exact", "exact"] and vids(t10b[1]) == ["v_be"] and len(o10b.anchors) == 2, \
        "색상 줄 둘 다 상품명 동일·고정·색상 옵션"
    #  (b) 의미 매칭 프롬프트: 글자 규칙 결과는 AI 에 보여 주지 않음 + '의미' 판단 규칙이 들어 있음
    calls.clear()
    run([Product(name="목견인기")], [cand("의료용 경추 거북목 교정기 견인기", [("", "v_n")]), cand("목베개", [("", "v_p")])],
        fake([{"line": 0, "pick": "C0", "confidence": "medium"}]))
    assert "규칙 후보" not in calls[-1] and "문구 전체의 의미" in PMA.MATCH_SYSTEM and "상품명이 같은지 먼저" in PMA.MATCH_SYSTEM
    #  (c) 후보가 많은 계정은 '의미'(임베딩)로 추림 — 글자가 하나도 안 겹치는 같은 상품도 후보에 들어가야
    many = [cand(f"무관 상품 {i:03d}", [("", f"w{i}")]) for i in range(200)] + [cand("의료용 경추 넥 스트레쳐", [("", "w_neck")])]

    def fake_embed(texts):
        return [[1.0, 0.0] if ("목견인기" in t or "넥 스트레쳐" in t) else [0.0, 1.0] for t in texts]
    calls.clear()
    o11 = PMA.match_ledger([Product(name="목견인기")], many, anchors={}, vendor_ok=True, today="2026-10-09",
                           ask=fake([{"line": 0, "pick": "C200", "confidence": "medium"}]), embed=fake_embed)
    assert "C200." in calls[-1] and o11.picks[0].di == 200, "의미 추리기가 글자 안 겹치는 같은 상품을 후보에 넣어야"
    calls.clear()
    o12 = PMA.match_ledger([Product(name="목견인기")], many, anchors={}, vendor_ok=True, today="2026-10-09",
                           ask=fake([]), embed=lambda t: (_ for _ in ()).throw(RuntimeError("임베딩 장애")))
    assert any("의미 추리기(임베딩) 실패" in x for x in o12.notes) and calls, "임베딩 장애 = 글자 추리기로 계속(로그)"
    _ok("상품명 동일(등록명·노출명·괄호·본문)=AI 없이·프롬프트=의미 우선·규칙 결과 비표시·큰 계정 의미 추리기·임베딩 장애 대체")

    # ⑦ 고정 파일: 계정별 저장·다른 계정 보존·손상 파일 감지
    d = Path(tempfile.mkdtemp())
    f = d / "_매칭고정.json"
    save_anchors("acc1", {"a": {"vids": ["v1"]}}, f)
    save_anchors("acc2", {"b": {"vids": ["v2"]}}, f)
    assert load_anchors("acc1", f) == {"a": {"vids": ["v1"]}} and load_anchors("acc2", f)["b"]["vids"] == ["v2"]
    f.write_text("{깨짐", encoding="utf-8")
    try:
        load_anchors("acc1", f)
        raise AssertionError("손상 파일을 조용히 넘김")
    except Exception as exc:
        assert exc.__class__.__name__ == "AnchorFileError", exc
    save_anchors("acc1", {"a": {"vids": ["v1"]}}, f)
    assert _json.loads(f.read_text(encoding="utf-8")) == {"acc1": {"a": {"vids": ["v1"]}}}
    _ok("고정 파일: 계정별 저장·다른 계정 보존·손상 감지 후 재생성")


def t1_login_pw_candidates():
    print("[37] 대장 비번 후보 로그인(D-012) — 거부되면 다른 줄 값으로 1회 더·후보 1개면 재시도 없음·최대 2개")
    from coupang_analytics import pipeline_sales as PS
    from coupang_analytics import pipeline_login as PL
    from coupang_analytics.input_list import Account
    acc = Account("dalbong", "대표", "DW커머스", [])
    assert PS._pw_list("x") == ["x"] and PS._pw_list(None) == [None] and PS._pw_list(["a", "b", "c"]) == ["a", "b"]
    tried, logs = [], []

    class _Page:
        def wait_for_timeout(self, ms): pass

    class _B:
        page = _Page()
        def goto(self, url): pass

    def fake_ensure(b, a, pw, log, login=True, semi=False, wait_otp=False):
        tried.append(pw)
        if pw != "NEW":
            raise PS.LoginCredentialError()
        return True

    def fake_fresh(b, a, pw, log, unattended, wait_otp=False):
        return fake_ensure(b, a, pw, log)
    old = PL._ensure_login, PL._fresh_login
    try:
        PL._ensure_login, PL._fresh_login = fake_ensure, fake_fresh
        assert PL._login_with_candidates(_B(), acc, ["OLD", "NEW"], logs.append, login=True, semi=False) is True
        assert tried == ["OLD", "NEW"] and any("2번째 비밀번호 값으로 로그인 성공" in x for x in logs), (tried, logs)
        tried.clear()
        try:
            PL._login_with_candidates(_B(), acc, ["OLD"], logs.append, login=True, semi=False)
            raise AssertionError("후보 1개 거부는 그대로 실패해야")
        except PS.LoginCredentialError:
            pass
        assert tried == ["OLD"], "후보 1개면 재시도 없음(잠금 방지)"
        tried.clear()
        try:
            PL._login_with_candidates(_B(), acc, ["X1", "X2"], logs.append, login=True, semi=False)
            raise AssertionError("모두 거부면 실패")
        except PS.LoginCredentialError:
            pass
        assert tried == ["X1", "X2"], "후보 2개 모두 거부 = 2회만 제출"
        tried.clear()   # D-123: 정산·전환자 확인도 앱 ①처럼 앞뒤 공백 떼고 입력(원장 원문 공백 → 정산만 거부된 실측 dalbong1849)
        assert PL._login_with_candidates(_B(), acc, [" OLD ", "NEW  "], logs.append, login=True, semi=False) is True
        assert tried == ["OLD", "NEW"], f"앞뒤 공백 떼고 입력: {tried}"
        tried.clear()
        assert PL._login_with_candidates(_B(), acc, ["NEW", " NEW "], logs.append, login=True, semi=False) is True
        assert tried == ["NEW"], f"공백만 다른 같은 값 = 한 번만: {tried}"
    finally:
        PL._ensure_login, PL._fresh_login = old
    _ok("거부 시 다른 줄 값으로 1회 더·성공 로그·후보 1개=재시도 없음·모두 거부=최대 2회 후 실패")


def t1_exposed_name_current():
    print("[38] 상품명 현행화(D-013·D-015) — 결과 블록=노출상품명·같은 VID 개명 이력 승계·③검색 노출명 현행화 + 시트 1행 순위 안내 + 날짜 지정")
    from coupang_analytics.input_list import Option, Product
    from coupang_analytics.pipeline_process import _block_names
    BIZ = "현행화"
    wb = OutputWorkbook.empty()
    wb.ensure_product_block(BIZ, "기저귀가방 CHMM01", config.KIND_CONTRACT, ["kw"], registered="기저귀가방 CHMM01")
    wb.set_product_vids(BIZ, "기저귀가방 CHMM01", ["v1"])
    wb.ensure_date(BIZ, "2026-10-08")
    wb.set_product_metric(BIZ, "기저귀가방 CHMM01", config.M_SALES, "2026-10-08", 7)
    p = Product(name="기저귀가방 CHMM01", options=[Option("", ["v1"])], exposed_name="기저귀가방 출산선물 캔버스 백")
    logs: list = []
    assert _block_names(wb, BIZ, p, "기저귀가방 CHMM01", p.options, False, logs.append) == ["기저귀가방 출산선물 캔버스 백"]
    assert wb.products_of(BIZ) == ["기저귀가방 출산선물 캔버스 백"] and any("현행화" in x for x in logs), "같은 VID 블록 이름 교체"
    assert wb.product_vids(BIZ, "기저귀가방 출산선물 캔버스 백") == ["v1"], "VID 유지"
    # 검색용으로 노출명을 또 바꿈(같은 VID) → 다시 현행화
    p.exposed_name = "아기 기저귀가방 백팩 대용량"
    assert _block_names(wb, BIZ, p, "기저귀가방 CHMM01", p.options, False, logs.append) == ["아기 기저귀가방 백팩 대용량"]
    # 오늘 노출명을 모름 → 기존 이름 유지(등록명으로 되돌리지 않음)
    p.exposed_name = ""
    assert _block_names(wb, BIZ, p, "기저귀가방 CHMM01", p.options, False, logs.append) == ["아기 기저귀가방 백팩 대용량"]
    # 등록상품명 자체가 바뀌고 노출명 모름 → 새 등록상품명(기존 핀 동작)
    assert _block_names(wb, BIZ, p, "기저귀가방 CHMM02", p.options, False, logs.append) == ["기저귀가방 CHMM02"]
    # 다른 상품 블록이 이미 그 이름 → 바꾸지 않고 경고(병합 방지)
    wb.ensure_product_block(BIZ, "다른상품", config.KIND_CONTRACT, [], registered="다른상품")
    wb.set_product_vids(BIZ, "다른상품", ["v9"])
    p.exposed_name = "다른상품"
    assert _block_names(wb, BIZ, p, "기저귀가방 CHMM02", p.options, False, logs.append) == ["기저귀가방 CHMM02"]
    assert any("이미 다른 상품" in x for x in logs)
    # 다중옵션: 옵션별로 노출명 + 라벨
    q = Product(name="신형타프 R008", options=[Option("블랙 Free", ["b1"]), Option("베이지 Free", ["b2"])],
                exposed_name="캠핑 타프 그늘막")
    assert _block_names(wb, BIZ, q, "신형타프 R008", q.options, True, logs.append) ==         ["캠핑 타프 그늘막 (블랙 Free)", "캠핑 타프 그늘막 (베이지 Free)"]
    # 이력 보존: 이름이 여러 번 바뀌어도 10/08 판매 값 그대로(apply_style 렌더 후 재로드까지)
    d = Path(tempfile.mkdtemp())
    wb.apply_style()
    wb.save(d / "m.xlsx")
    wb2 = OutputWorkbook.load(d / "m.xlsx")
    assert "기저귀가방 CHMM02" in wb2.products_of(BIZ) and wb2.product_vids(BIZ, "기저귀가방 CHMM02") == ["v1"]
    ws = wb2.wb[BIZ]
    srow = wb2._metric_row[(BIZ, "기저귀가방 CHMM02", config.M_SALES)]
    assert 7 in [ws.cell(srow, c).value for c in range(8, ws.max_column + 1)], "개명 여러 번 뒤에도 10/08 판매 이력 유지"
    assert ws.cell(1, 8).value == config.RANK_NOTE_TEXT, f"1행 H열 순위 안내: {ws.cell(1, 8).value!r}"
    assert ws.cell(1, 8).font.b and str(ws.cell(1, 8).font.color.rgb).endswith(config.RANK_NOTE_COLOR), "파랑 굵게"
    assert "옵션 상품과 판매중지건은 노출순위를 조사 안함" in config.RANK_NOTE_TEXT
    # ③순위 검색결과 노출명으로 그날 현행화(①판매분석에 없던 상품) — 제목=첫 콤마 앞·옵션 블록 라벨 유지·충돌 경고
    from coupang_analytics.product_naming import rename_to_exposed, serp_title
    assert serp_title("디프 캠핑 타프  대형, 블랙, Free") == "디프 캠핑 타프 대형"
    wb3 = OutputWorkbook.empty()
    for nm, vid in (("신형타프 R008 (블랙 Free)", "b1"), ("신형타프 R008 (베이지 Free)", "b2")):
        wb3.ensure_product_block(BIZ, nm, config.KIND_CONTRACT, ["kw"] if vid == "b1" else [], registered="신형타프 R008")
        wb3.set_product_vids(BIZ, nm, [vid])
    lg3: list = []
    new = rename_to_exposed(wb3, BIZ, "신형타프 R008 (블랙 Free)", "캠핑 타프 그늘막, 블랙, Free", lg3.append)
    assert new == "캠핑 타프 그늘막 (블랙 Free)" and sorted(wb3.products_of(BIZ)) ==         ["캠핑 타프 그늘막 (베이지 Free)", "캠핑 타프 그늘막 (블랙 Free)"], wb3.products_of(BIZ)
    assert wb3.product_keywords(BIZ, new) == ["kw"] and wb3.product_vids(BIZ, "캠핑 타프 그늘막 (베이지 Free)") == ["b2"]
    wb3.ensure_product_block(BIZ, "단일상품", config.KIND_CONTRACT, ["k"], registered="단일상품")
    wb3.set_product_vids(BIZ, "단일상품", ["s1"])
    assert rename_to_exposed(wb3, BIZ, "단일상품", "단일상품 검색용 새이름, 1개", lg3.append) == "단일상품 검색용 새이름"
    wb3.ensure_product_block(BIZ, "다른것", config.KIND_CONTRACT, ["k"], registered="다른것")
    wb3.set_product_vids(BIZ, "다른것", ["o1"])
    assert rename_to_exposed(wb3, BIZ, "다른것", "단일상품 검색용 새이름", lg3.append) == "다른것" and         any("현행화 못 함" in x for x in lg3), "다른 상품 이름과 충돌 = 바꾸지 않고 경고"
    _ok("노출명 블록·같은 VID 개명 이력 승계·등록명 바뀌면 갱신·이름 충돌 경고·다중옵션 라벨·③검색 노출명 현행화·1행 순위 안내(파랑 굵게)")
    # 날짜 지정(2026-10-10): ③순위는 지정 칸에 기록(최신 칸 아님)·칸이 없으면 추가
    from coupang_analytics.pipeline_ranks import _rank_date
    wb4 = OutputWorkbook.empty()
    wb4.ensure_product_block(BIZ, "상품", config.KIND_CONTRACT, ["k"], registered="상품")
    wb4.ensure_date(BIZ, "10.09")                               # ①이 만드는 칸 이름 = '월.일'
    wb4.ensure_date(BIZ, "10.10")
    assert _rank_date(wb4, BIZ, None) == wb4.latest_date(BIZ) == "10.10", "지정 없으면 최신 칸(기존)"
    assert _rank_date(wb4, BIZ, "2026-10-09") == "10.09", "지정하면 그 칸(ISO 로 넘어와도 ①과 같은 '월.일' 칸)"
    assert list(wb4._date_col[BIZ]) == ["10.09", "10.10"], "ISO 이름의 별도 칸을 만들지 않음"
    wb4.set_keyword_rank(BIZ, "상품", "k", "10.09", 5)
    assert wb4.is_rank_filled(BIZ, "상품", "k", "10.09") and not wb4.is_rank_filled(BIZ, "상품", "k", "10.10")
    # 판매수집 완료 표시 = 칸별 이력: 10.09 수집 → 10.10 수집 → 10.09 지정 실행 시 '이미 수집'으로 건너뜀
    wb4.mark_sales_collected("acc", "2026-10-09")
    wb4.mark_sales_collected("acc", "2026-10-10")
    assert wb4.has_sales("acc", "2026-10-09") and wb4.has_sales("acc", "2026-10-10") and not wb4.has_sales("acc", "2026-10-08")
    wb4.mark_sales_collected("acc", "2026-10-08")              # 옛 칸을 나중에 채워도 '판매수집일'은 최신 유지
    assert wb4.sales_collected_on("acc") == "2026-10-10" and wb4.has_sales("acc", "2026-10-08")
    assert wb4.clear_sales_stamps() == 1 and not wb4.has_sales("acc", "2026-10-09"), "다시 수집=이력까지 해제"
    _ok("날짜 지정: ③순위=지정 칸(최신 칸 아님)·채워진 칸 판정·판매수집 완료=칸별 이력(빈 칸만 채움)")


def t1_vid_source_option_split():
    print("[12] VID 출처=이름칸 + 옵션 분리 블록 + 마이그레이션 (workbook, 실제 xlsx I/O)")
    d = Path(tempfile.mkdtemp())
    biz = "옵션가게"
    base = "캠핑 타프 그늘막"
    rep, sec = base, f"{base} (그레이)"
    wb = OutputWorkbook.empty()
    # 대표(첫 옵션)=키워드+순위행 / 2차 옵션=판매정보만(rank_rows=False)·등록상품명 기준명 공유
    wb.ensure_product_block(biz, rep, config.KIND_CONTRACT, ["타프"], rank_rows=True, registered=base)
    wb.set_product_vids(biz, rep, ["v_beige"])
    wb.ensure_product_block(biz, sec, config.KIND_CONTRACT, [], rank_rows=False, registered=base)
    wb.set_product_vids(biz, sec, ["v_gray"])
    assert wb.has_keyword_section(biz, rep), "대표 블록에 키워드 구역 없음"
    assert not wb.has_keyword_section(biz, sec), "2차 옵션 블록에 키워드 구역이 생김(순위행 없어야)"
    # ③ 리스팅 순위 매칭 = 같은 등록상품명 두 블록의 vid 합집합
    assert sorted(wb.sibling_vids(biz, rep)) == ["v_beige", "v_gray"], f"sibling_vids 합집합 오류: {wb.sibling_vids(biz, rep)}"
    assert sorted(wb.sibling_vids(biz, sec)) == ["v_beige", "v_gray"], "2차 블록 sibling_vids 오류"
    # vid 출처(A안·레이아웃 v4)=숨김 메타시트 3열 → 저장·재로드 왕복 복원
    path = d / "옵션.xlsx"
    wb.apply_style(); wb.save(path)
    meta = openpyxl.load_workbook(path)["_상품ID"]
    col3 = {meta.cell(r, 3).value for r in range(2, meta.max_row + 1) if meta.cell(r, 3).value}
    assert col3 == {"v_beige", "v_gray"}, f"숨김시트 3열 vid 저장 실패(vid 출처): {col3}"
    wb2 = OutputWorkbook.load(path)
    assert wb2.product_vids(biz, rep) == ["v_beige"], f"대표 vid 메타 복원 실패: {wb2.product_vids(biz, rep)}"
    assert wb2.product_vids(biz, sec) == ["v_gray"], "2차 vid 메타 복원 실패"
    assert sorted(wb2.sibling_vids(biz, rep)) == ["v_beige", "v_gray"], "재로드 후 sibling_vids 오류"
    _ok("옵션 분리(대표=키워드+순위·2차=판매정보만)·sibling_vids 합집합·vid 출처=메타 col3 저장·재로드 왕복")
    # 마이그레이션: 옛 블록(옛 이름·전 옵션 vid·키워드·과거 순위) → 대표 등록상품명으로 정규화(이력 승계)
    wb3 = OutputWorkbook.empty()
    old = "옛노출명 캠핑타프"
    wb3.ensure_product_block(biz, old, config.KIND_CONTRACT, ["타프", "그늘막"], registered=base)
    wb3.set_product_vids(biz, old, ["v_beige", "v_gray"])
    wb3.set_keyword_rank(biz, old, "타프", "09.01", 5)          # 과거 이력
    assert wb3.set_display_name(biz, old, base), "마이그레이션 리네임 실패"
    assert wb3.product_vids(biz, base) == ["v_beige", "v_gray"], f"리네임 후 vid 이동 실패: {wb3.product_vids(biz, base)}"
    assert wb3.product_keywords(biz, base) == ["타프", "그늘막"], "리네임에 키워드(이력) 보존 실패"
    assert old not in wb3.products_of(biz), "옛 블록명 잔존(중복)"
    p2 = d / "마이그.xlsx"; wb3.apply_style(); wb3.save(p2)
    wb4 = OutputWorkbook.load(p2)
    assert wb4.product_vids(biz, base) == ["v_beige", "v_gray"], "재로드 후 이관 vid 유실"
    _ok("마이그레이션: 옛 블록 → 등록상품명 정규화(vid·키워드·과거 순위 승계)·재로드 보존")
    # 단일 블록 삭제(vid 변경 시 이전 데이터 리셋용) — 대상만 삭제·나머지 블록 온전·재로드 보존
    wb5 = OutputWorkbook.empty()
    bz2 = "리셋가게"
    for nm, vid in [("유지품", "K1"), ("삭제품", "K2")]:
        wb5.ensure_product_block(bz2, nm, config.KIND_CONTRACT, ["kw"], registered=nm)
        wb5.set_product_vids(bz2, nm, [vid])
        wb5.set_keyword_rank(bz2, nm, "kw", "09.01", 4)
    assert wb5.blocks_with_registered_name(bz2, "삭제품") == ["삭제품"], "등록명 매칭 조회 오류"
    assert wb5.delete_product_block(bz2, "삭제품"), "블록 삭제 실패"
    assert "삭제품" not in wb5.products_of(bz2), "삭제 블록 잔존"
    assert wb5.product_vids(bz2, "삭제품") == [], "삭제 블록 vid 잔존(메타)"
    assert "유지품" in wb5.products_of(bz2) and wb5.product_vids(bz2, "유지품") == ["K1"], "다른 블록 손상"
    p3 = d / "리셋.xlsx"; wb5.apply_style(); wb5.save(p3)
    wb6 = OutputWorkbook.load(p3)
    assert wb6.products_of(bz2) == ["유지품"] and wb6.product_vids(bz2, "유지품") == ["K1"], "재로드 후 삭제/유지 불일치"
    _ok("단일 블록 삭제(delete_product_block): 대상만 제거·나머지 온전·메타 정리·재로드 보존")
    # ── 같은 등록상품명(기본+옵션) 블록 인접 정렬(분산 치유·소유자 2026-09-25) ──
    # 옵션이 나중에 발견돼 시트 끝에 붙어 형제와 분산된 마스터를 apply_style 이 형제끼리 인접하게 재배치(값 무손실).
    from coupang_analytics.workbook import _norm, _key, _unmerge_all
    bz3 = "정렬가게"
    wbR = OutputWorkbook.empty()
    wbR.ensure_product_block(bz3, "도마 (대)", config.KIND_CONTRACT, ["도마kw"], registered="도마"); wbR.set_product_vids(bz3, "도마 (대)", ["D1"])
    wbR.ensure_product_block(bz3, "비누", config.KIND_PERSONAL, ["비누kw"], registered="비누"); wbR.set_product_vids(bz3, "비누", ["S1"])
    wbR.ensure_product_block(bz3, "도마 (소)", config.KIND_CONTRACT, ["소kw"], registered="도마"); wbR.set_product_vids(bz3, "도마 (소)", ["D2"])   # 뒤늦게 발견=끝에 붙음(분산)
    wbR.set_keyword_rank(bz3, "도마 (대)", "도마kw", "09.25", 7)
    wbR.set_keyword_rank(bz3, "도마 (소)", "소kw", "09.25", 9)
    wbR.set_product_metric(bz3, "비누", config.M_SALES, "09.25", 222)
    pR = d / "정렬.xlsx"; wbR.apply_style(); wbR.save(pR)
    wbR2 = OutputWorkbook.load(pR)
    wsR = wbR2.wb[bz3]
    order = [_key(wsR.cell(r, 3).value) for r in range(1, wsR.max_row + 1) if _norm(wsR.cell(r, 7).value) == "날짜"]
    assert order == ["도마 (대)", "도마 (소)", "비누"], f"형제 블록 인접 정렬 실패(분산): {order}"
    assert wbR2.product_keywords(bz3, "도마 (소)") == ["소kw"], "재배치 후 키워드 유실"
    assert sorted(wbR2.sibling_vids(bz3, "도마 (대)")) == ["D1", "D2"], "재배치 후 sibling_vids 오류"
    _rr = wbR2._kw_row[(bz3, "도마 (소)", "소kw")]; _cc = wbR2._date_col[bz3]["09.25"]
    assert wsR.cell(_rr, _cc).value == "9위", "재배치 후 순위값 유실"
    _mr = wbR2._metric_row[(bz3, "비누", config.M_SALES)]
    assert wsR.cell(_mr, _cc).value == 222, "재배치 후 지표값 유실"
    _ok("형제(같은 등록상품명) 블록 인접 정렬: 분산→인접 재배치·키워드/vid/순위/지표 값 무손실·재로드 보존")
    # ── 옛 마스터(v3) → v4 마이그레이션 무손실(치명적 회귀 방지·소유자 정밀분석 2026-09-25) ──
    # v3 포맷(vid=헤더 C셀 'VID :' 꼬리·판매방식=A열·키워드/소헤더=C열)을 openpyxl 로 직접 합성 → v4 로드+저장 후
    # 키워드·순위·vid·판매방식이 전부 보존돼야(실측: 수정 전엔 키워드·순위 전멸). 값 이동만·손실 0.
    import openpyxl as _op
    SEP = config.NAME_ID_SEP
    bz4 = "옛포맷가게"
    wbO = _op.Workbook(); wsO = wbO.active; wsO.title = bz4
    wsO.cell(1, 1, config.SELDOC_SHEET_TITLE)
    wsO.cell(3, 1, config.KIND_CONTRACT); wsO.cell(3, 3, f"상품X{SEP}\nVID : vidX"); wsO.cell(3, 7, "날짜"); wsO.cell(3, 8, "09.24")
    for j, m in enumerate(config.CONTRACT_METRICS):   # 지표행(값은 H열)
        wsO.cell(4 + j, 7, m)
    wsO.cell(4, 8, 100)                               # 판매량=100
    kh = 4 + len(config.CONTRACT_METRICS)
    wsO.cell(kh, 1, bz4); wsO.cell(kh, 3, "키워드"); wsO.cell(kh, 6, "검색량"); wsO.cell(kh, 7, "비고")   # 옛 소헤더(A=사업자·C='키워드')
    wsO.cell(kh + 1, 3, "베개커버"); wsO.cell(kh + 1, 7, config.M_RANK); wsO.cell(kh + 1, 8, "7위")       # 옛 키워드행(C=키워드명)
    wsO.cell(kh + 2, 3, "무형광 베개"); wsO.cell(kh + 2, 7, config.M_RANK); wsO.cell(kh + 2, 8, "12위")
    mO = wbO.create_sheet("_상품ID"); mO.cell(1, 1, "사업자"); mO.cell(1, 2, "상품명"); mO.cell(1, 6, "등록상품명")
    mO.cell(2, 1, bz4); mO.cell(2, 2, "상품X"); mO.cell(2, 6, "상품X")   # col3(vid)·col11(판매방식)=공란(옛)
    _pv3 = d / "옛포맷.xlsx"; wbO.save(_pv3)
    wv4 = OutputWorkbook.load(_pv3)                   # v4 코드로 로드
    assert wv4.product_keywords(bz4, "상품X") == ["베개커버", "무형광 베개"], f"로드 시 키워드 유실(동결 깨짐): {wv4.product_keywords(bz4, '상품X')}"
    wv4.apply_style(); _pv4 = d / "옛→v4.xlsx"; wv4.save(_pv4)
    wv5 = OutputWorkbook.load(_pv4)                   # 저장·재로드 후에도 무손실
    assert wv5.product_keywords(bz4, "상품X") == ["베개커버", "무형광 베개"], "v4 저장 후 키워드 유실"
    assert wv5.product_vids(bz4, "상품X") == ["vidX"], "옛 헤더꼬리 vid → 메타 col3 이관 실패"
    assert wv5.product_kind(bz4, "상품X") == config.KIND_CONTRACT, "옛 A열 판매방식 → 메타 col11 이관 실패"
    _wr = wv5._kw_row[(bz4, "상품X", "베개커버")]; _wc = wv5._date_col[bz4]["09.24"]
    assert wv5.wb[bz4].cell(_wr, _wc).value == "7위", "옛 순위값 유실"
    _mr2 = wv5._metric_row[(bz4, "상품X", config.M_SALES)]
    assert wv5.wb[bz4].cell(_mr2, _wc).value == 100, "옛 판매량 유실"
    # 키워드명이 실제로 A열(v4)로 이동했는지
    assert _norm(wv5.wb[bz4].cell(_wr, 1).value) == "베개커버" and not _norm(wv5.wb[bz4].cell(_wr, 3).value), "키워드 C→A 물리이전 실패"
    _ok("옛 마스터(v3)→v4 마이그레이션: 키워드·순위·vid·판매방식·판매량 전부 무손실(C→A 이전·헤더꼬리→메타)·재로드 보존")
    # ── 손상된 키워드 소헤더('키워드'@A 소실) 자가복원(2026-09-25 유실 사고 재발 방지) ──
    # 마이그레이션 누락 빌드가 저장한 손상 마스터 = 키워드행(M_RANK)은 있는데 소헤더 A='키워드'가 사라진 상태.
    # 그대로 apply_style 하면 키워드 구역을 못 찾아 키워드가 뭉개진다 → apply_style 이 소헤더를 자가복원해야.
    wbC = OutputWorkbook.empty(); bzC = "손상가게"
    wbC.ensure_product_block(bzC, "베개", config.KIND_CONTRACT, ["베개커버", "무형광베개"], registered="베개")
    wbC.set_product_vids(bzC, "베개", ["vidP"])
    wbC.set_keyword_rank(bzC, "베개", "베개커버", "09.24", 3)
    wbC.apply_style()
    wsC = wbC.wb[bzC]
    kh = next(r for r in range(1, wsC.max_row + 1) if _norm(wsC.cell(r, 1).value) == "키워드")  # 소헤더행
    _unmerge_all(wsC); wsC.cell(kh, 1).value = None                 # 소헤더 마커 A='키워드' 제거(손상 재현)
    wbC._reindex()
    assert not wbC.has_keyword_section(bzC, "베개"), "손상 재현 실패(소헤더 여전히 인식)"
    pC = d / "손상.xlsx"; wbC.apply_style(); wbC.save(pC)           # apply_style 자가복원 기대
    wbC2 = OutputWorkbook.load(pC)
    assert wbC2.has_keyword_section(bzC, "베개"), "소헤더 자가복원 실패"
    assert wbC2.product_keywords(bzC, "베개") == ["베개커버", "무형광베개"], f"자가복원 후 키워드 유실: {wbC2.product_keywords(bzC, '베개')}"
    _rr2 = wbC2._kw_row[(bzC, "베개", "베개커버")]; _cc2 = wbC2._date_col[bzC]["09.24"]
    assert wbC2.wb[bzC].cell(_rr2, _cc2).value == "3위", "자가복원 후 순위 유실"
    _ok("손상 소헤더 자가복원: A='키워드' 소실 블록 → apply_style 이 복원 → 키워드·순위 무손실(유실 사고 재발 방지)")


def t1_ledger_dedup():
    print("[13] 대장 중복 상품 제거 (같은 상품명 2줄 이상 = 담당자 오입력 → 첫 줄만 추적)")
    from coupang_analytics.input_list import parse_input_rows
    rows = [
        ["대표자명", "사업자명", "계정아이디", "상품명"],
        ["홍길동", "테스트샵", "acctA", "웰빙 알부민 120정"],
        ["", "", "", "웰빙 알부민 120정"],       # 중복(오입력) 2줄째
        ["", "", "", "웰빙  알부민  120정"],     # 공백만 다른 중복(3줄째) — 공백정리 후 동일
        ["", "", "", "웰빙 베타글루칸"],
    ]
    il = parse_input_rows(rows)
    a = next(x for x in il.accounts if x.account_id == "acctA")
    names = [p.name for p in a.products]
    assert names == ["웰빙 알부민 120정", "웰빙 베타글루칸"], f"중복 제거 실패: {names}"
    assert any("중복" in s for s in il.struck), "중복 경고 로그 없음"
    _ok(f"같은 상품명 3줄(공백차이 포함) → 1개만 추적 {names}·중복 경고 남김")


def t1_product_id_source():
    print("[26] 노출상품ID(productId) 소스 — 전 상품 vendor-inventory-items GET 파싱 + pid_by_vid 병합 우선순위(2026-09-28)")
    import json as _json
    from coupang_analytics import collector
    from coupang_analytics.pipeline_sales import _pid_by_vid

    # (a) collector.fetch_product_ids: 라이브 실측 응답(기저귀가방 CHMM01) 형태로 vid→productId 파싱
    resp = {"success": True, "message": None, "data": [
        {"vendorInventoryId": 16213436874, "vendorItemId": 95462666213, "productId": 9555958648,
         "registrationType": "NORMAL"},
        {"vendorInventoryId": 16213436874, "vendorItemId": 95468098380, "productId": 9555958648,
         "registrationType": "RFM"}]}

    class _FakePage:
        def __init__(self): self.calls = []
        def evaluate(self, js, arg):
            self.calls.append(arg)               # arg = 조회 URL(vendorInventoryId 포함)
            return {"status": 200, "body": _json.dumps(resp), "hasToken": True}
    fp = _FakePage()
    pids = collector.fetch_product_ids(fp, ["16213436874"], log=lambda m: None)
    assert pids == {"95462666213": "9555958648", "95468098380": "9555958648"}, f"파싱 오류: {pids}"
    assert fp.calls and "16213436874" in fp.calls[0] and "vendor-inventory-items-with-vendorItems" in fp.calls[0], \
        f"조회 URL(등록상품ID 경로) 오류: {fp.calls}"

    # (b) 비200이어도 비치명(그 상품만 건너뜀·전체 진행)
    class _FailPage:
        def evaluate(self, js, arg): return {"status": 404, "body": "not found", "hasToken": True}
    assert collector.fetch_product_ids(_FailPage(), ["999"], log=lambda m: None) == {}, "실패 시 빈 map(비치명)"

    # (c) _pid_by_vid 병합 우선순위: item_pids(전 상품) > 재고 > 판매분석, 없는 것만 보강
    class _OM:
        def __init__(self, p): self.product_id = p
    item_pids = {"vNORMAL": "P_ALL"}                       # ① 전 상품(판매자배송도 커버)
    inv_pids = {"vRFM": "P_INV", "vNORMAL": "P_INV_DUP"}   # ② 재고(vNORMAL 은 ①이 우선)
    metrics = {"vSALES": _OM("P_SALES"), "vRFM": _OM("P_SALES_DUP")}  # ③ 판매분석(vRFM 은 ②가 우선)
    merged = _pid_by_vid(inv_pids, metrics, item_pids)
    assert merged == {"vNORMAL": "P_ALL", "vRFM": "P_INV", "vSALES": "P_SALES"}, f"병합 우선순위 오류: {merged}"
    # item_pids 없이도(옛 경로) 재고∪판매분석 동작(하위호환)
    assert _pid_by_vid({"a": "1"}, {"b": _OM("2")}) == {"a": "1", "b": "2"}, "하위호환(item_pids 생략) 실패"
    # (d) 조회 대상 = 추적(대장 매칭) 상품이 든 등록상품만(2026-10-09 실측: 와이에이치 3,146건 중 옵션 있는 건 소수·
    #     추적 1~3개인데 전부 GET 해 하루 ~58분). 옵션 없는 리스팅·추적 vid 없는 리스팅은 조회 안 함.
    from types import SimpleNamespace as _NS
    from coupang_analytics.pipeline_sales import _vinv_ids_for_pid

    def _lst(vinv, vids):
        return _NS(vendor_inventory_id=vinv, options=[_NS(vendor_item_id=v) for v in vids])
    lsts = [_lst("L1", ["t1", "n1"]), _lst("L2", ["x1"]), _lst("L3", [])] + [_lst(f"Z{i}", []) for i in range(3000)]
    assert _vinv_ids_for_pid(lsts, {}, {}, {"t1"}) == ["L1"], "추적 상품 든 등록상품만 조회해야"
    assert _vinv_ids_for_pid(lsts, {}, {}, set()) == [], "추적 vid 없으면 조회 0"
    _ok("productId 소스: 전 상품 GET 파싱·실패 비치명·pid_by_vid 병합 우선순위·조회 대상=추적 상품 든 등록상품만")


def t1_data_quality_summary():
    print("[27] 데이터 품질 자가점검(data_quality_summary) — 판매중 순위공란·pid미확보·미매칭 카운트(2026-09-28)")
    BIZ = "품질비즈"
    wb = OutputWorkbook.empty()
    wb.ensure_account(BIZ)
    # ① 정상 + 순위 채움 → 이상 아님
    wb.ensure_product_block(BIZ, "정상랭크", config.KIND_CONTRACT, ["kwA"], registered="정상랭크")
    wb.set_product_vids(BIZ, "정상랭크", ["v1"]); wb.set_product_pid(BIZ, "정상랭크", "111")
    wb.set_keyword_rank(BIZ, "정상랭크", "kwA", "2026-09-28", 5)
    # ② 정상(판매중)인데 순위 공란 → active_blank_rank(핵심 이상치)
    wb.ensure_product_block(BIZ, "공란랭크", config.KIND_CONTRACT, ["kwB"], registered="공란랭크")
    wb.set_product_vids(BIZ, "공란랭크", ["v2"]); wb.set_product_pid(BIZ, "공란랭크", "222")
    wb.ensure_date(BIZ, "2026-09-28")   # 일자칸만 만들고 값은 공란
    # ③ 판매중지(억제) + 순위 공란 → 이상 아님(억제라 당연히 공란)
    wb.ensure_product_block(BIZ, "중지랭크", config.KIND_CONTRACT, ["kwC"], registered="중지랭크")
    wb.set_product_vids(BIZ, "중지랭크", ["v3"]); wb.set_product_pid(BIZ, "중지랭크", "333")
    wb.set_discontinued(BIZ, "중지랭크", True)
    # ④ pid·vid 없음 → 검색링크(search_link)+미매칭(miss_vid), 순위는 채워 blank 오탐 배제
    wb.ensure_product_block(BIZ, "미매칭품", config.KIND_PERSONAL, ["kwD"], registered="미매칭품")
    wb.set_keyword_rank(BIZ, "미매칭품", "kwD", "2026-09-28", 9)
    wb.apply_style()
    q = wb.data_quality_summary()
    assert q["active_blank_rank"] == 1, f"판매중 순위공란=1(공란랭크만·중지/채움 제외): {q}"
    assert q["search_link"] == 1, f"검색폴백(pid없음)=1(미매칭품만): {q}"
    assert q["miss_vid"] == 1, f"미매칭(vid없음)=1(미매칭품만): {q}"
    _ok("데이터 품질: 판매중 순위공란·pid미확보·미매칭 카운트 정확(억제/채움 상품은 제외)")
