"""판정표 6부 — ⑥ 관리상품 출처(D-501 · D-230 · D-427 · T-234 단계 2).

기대(원장 D-501 ①②④ · D-230 출처 순위 · D-478 같은 입력 = 같은 결과):
  층 = 확정 `관리상품_출처판정.json`(읽기만 · 확정 키 묻지 않음) → 규칙(근거 줄 = 원장 상품이력만 · 이름 = 상품 이름 ·
  띄어쓰기·대소문자·하이픈만 다름 · 옛 대장 = 확정만 D-505 후보 소유자 12-31 14:53) → AI(남는 것만 · 2번 같음만 · '관리' 답은 근거 줄 표시가 그 출처에 있어야 기록 · '없음' = 근거 지문과 함께 기록 ·
  근거 줄이 바뀌면 다시 물음 · '확인 필요'·다름 = 기록 안 함)
  묻는 상품 = 정산 파일 주문 줄·비용만 상품 중 대장 관리(VID·같은 이름)·출처 순위에 없는 것만
  보관소 '관리' = 정산서 출처 순위에 합쳐짐(확정은 그대로) · 원장 상품이력 = 실행 때 1번 읽어 사본(있으면 다시 안 읽음)
실 API 호출 없음(가짜 ask · 가짜 시트 읽기).

    python tools/verify_judge_part6.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # 게이트(파이프 cp949)에서 ✓ 출력 오류 방지
except AttributeError:
    pass

from coupang_analytics import judge_core as JC  # noqa: E402
from coupang_analytics import judge_source as JS  # noqa: E402
from coupang_analytics import settlement_statement_context as CTX  # noqa: E402
from coupang_analytics import settlement_statement_scope as SCOPE  # noqa: E402

AID = "ga1"
CONFIRMED = {AID: {"900": {"출처": "옛 대장", "판정": "관리", "상품명": "확정 상품", "근거": "확정 근거"}}}
HIST_GRID = [["번호", "효력일", "계정아이디", "상품명", "변동유형"],
             ["7", "2026-05-01", AID, "보냉-백 BG001", "신규상품"], ["8", "2026-06-01", AID, "요가매트", "신규상품"],
             ["9", "2026-06-01", "other", "남의 상품", "신규상품"]]


def ok(msg: str) -> None:
    print("  ✓", msg)


def fake_ask(answers: list):
    """answers = 호출마다 {P번호: (verdict, reason)} — 질문 줄의 쿠팡 이름으로 P번호를 찾지 않고 순서대로 돌려줌."""
    calls: list = []

    def ask(system: str, user: str) -> dict:
        calls.append((system, user))
        got = answers[min(len(calls) - 1, len(answers) - 1)]
        return {"items": [{"id": k, "verdict": v, "reason": r} for k, (v, r) in got.items()]}
    return ask, calls


def _store(tmp: Path) -> JC.JudgeStore:
    return JS.store_for(tmp, CONFIRMED)


def test_rule_and_lock() -> None:
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t) / "입력"
        tmp.mkdir()
        store = _store(tmp)
        ev = JS.evidence(JS.SJ.history_rows(HIST_GRID).get(AID, []))
        assert [e[0] for e in ev] == ["H7", "H8"], ev
        targets = {"900": {"확정 상품"}, "101": {"보냉백 bg001"}, "102": {"요가 매트"}}
        ask, calls = fake_ask([{}])
        got = JS.judge_account(store, AID, targets, ev, lambda: ask, print)
        assert got == {"101": SCOPE.HIST, "102": SCOPE.HIST}, got
        assert not calls, "규칙으로 다 정하면 AI 안 부름"
        assert JS.key(AID, "900") not in store.auto, "확정 키는 보관소에 안 씀"
        rec = json.loads((JC.auto_dir(tmp) / f"{JS.TABLE}.json").read_text(encoding="utf-8"))["판정"]
        assert rec[JS.key(AID, "101")]["단계"] == JC.RULE and rec[JS.key(AID, "101")]["값"] == SCOPE.HIST
        merged = JS.merged(CONFIRMED, JS.store_for(tmp, CONFIRMED))
        assert merged[AID]["900"] == CONFIRMED[AID]["900"], "확정 줄 그대로"
        assert merged[AID]["101"]["판정"] == "관리" and merged[AID]["102"]["출처"] == SCOPE.HIST
        rk = SCOPE.ranked({}, merged[AID])
        assert rk["101"][:2] == (SCOPE.HIST, "관리") and "규칙" in rk["101"][2]
    ok("규칙 = 상품이력 이름 같음(띄어쓰기·대소문자·하이픈) · 확정 잠금 · 보관소 '관리' = 출처 순위에 합쳐짐")


def test_ai_layers() -> None:
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t) / "입력"
        tmp.mkdir()
        store = _store(tmp)
        ev = JS.evidence(JS.SJ.history_rows(HIST_GRID).get(AID, []))
        targets = {"201": {"보냉 가방 BG001 대용량"}, "202": {"우산"}, "203": {"요가 매트 두꺼운"}, "204": {"전자기기"},
                   "205": {"텀블러"}}
        ans = {"P1": ("이력원장", "H7 보냉-백 BG001 = 같은 모델"), "P2": ("없음", "다른 상품"), "P3": ("이력원장", "H99 없는 줄"),
               "P4": ("확인 필요", "종류 모름"), "P5": ("이력원장", "H8 요가매트")}
        second = dict(ans)
        second["P5"] = ("없음", "다름")
        ask, calls = fake_ask([ans, second])
        got = JS.judge_account(store, AID, targets, ev, lambda: ask, print)
        assert len(calls) == 2 and "[근거 줄]" in calls[0][0] and "H7: 보냉-백 BG001" in calls[0][0]
        assert got == {"201": SCOPE.HIST}, got
        auto = store.auto
        assert auto[JS.key(AID, "201")]["단계"] == JC.AI
        assert auto[JS.key(AID, "202")]["값"] == JS.NONE and auto[JS.key(AID, "202")]["지문"] == JC.fingerprint(
            JS.basis(targets["202"], JS.fingerprint(ev)))                       # 근거 지문 = 묻는 줄 + 근거 줄 지문(R321)
        for pid in ("203", "204", "205"):
            assert JS.key(AID, pid) not in auto, pid     # 없는 근거 줄 · 확인 필요 · 2번 다름 = 기록 안 함
        fp = JS.fingerprint(ev)
        assert set(JS.pending(store, AID, targets, fp)) == {"203", "204", "205"}
        ev2 = ev + [("H10", SCOPE.HIST, "새 상품")]
        assert "202" in JS.pending(store, AID, targets, JS.fingerprint(ev2)), "근거 줄 바뀜 = '없음'도 다시 물음"
        moved = {**targets, "201": {"보냉 가방 BG001 신형"}}            # 쿠팡 이름 바뀜(R321) = '관리'도 다시 판정
        assert "201" in JS.pending(store, AID, moved, fp)
        logs: list = []
        JS.judge_account(store, AID, {"201": moved["201"]}, ev, lambda: None, logs.append)      # 다시 못 물음(키 없음)
        assert JS.key(AID, "201") not in store.auto and any("근거 바뀜" in x for x in logs), logs
        assert "201" not in JS.merged({}, store).get(AID, {}), "지운 줄 = '관리'로 안 읽음"
        assert not (tmp / JC.AUTO_DIR).exists(), "입력 폴더 그대로"
    ok("AI = 남는 것만 · 2번 같음 · '관리'는 근거 줄 표시 확인 · '없음' 지문 기록 · 확인 필요·다름·없는 줄 = 기록 안 함")


def test_ai_failure_no_record() -> None:
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t) / "입력"
        tmp.mkdir()
        store = _store(tmp)
        ev = JS.evidence(JS.SJ.history_rows(HIST_GRID).get(AID, []))
        logs: list = []
        got = JS.judge_account(store, AID, {"301": {"모자"}}, ev, lambda: None, logs.append)
        assert got == {} and not store.auto and any("키 없음" in x for x in logs), logs
        assert not (JC.auto_dir(tmp) / f"{JS.TABLE}.json").exists()
    ok("키 없음·실패 = 기록 없음 · 사유 로그(그 상품 = 금액 밖 · 다음 실행에서 다시)")


def test_targets_money_only() -> None:
    rows = [SimpleNamespace(option_id="v1", product_id="p1", product_name="대장 상품"),
            SimpleNamespace(option_id="v2", product_id="p2", product_name="대장 밖 판매"),
            SimpleNamespace(option_id="v3", product_id="p3", product_name="같은 이름 상품"),
            SimpleNamespace(option_id="v4", product_id="p4", product_name="확정 상품")]
    c = SimpleNamespace(ledger={AID: {"v1"}}, listings={AID: {"관리 노출명"}}, daily={}, inv={AID: {"p9": {"name": "재고만", "types": {"v9": "RFM"}}}},
                        periods={AID: {"r": {"옵션": {"v3": {"상품명": "관리 노출명"}}}}},
                        ranked={AID: {"p4": ("옛 대장", "관리", "", "")}},
                        files={AID: [SimpleNamespace(rows=rows, channel="윙")]},
                        cost_opts={AID: {"v5": ("p5", "비용만 상품"), "v1": ("p1", "대장 상품")}})
    orig = SCOPE.vid_all_names
    SCOPE.vid_all_names = lambda stores, aid: {"v3": {"관리 노출명"}}          # type: ignore[assignment]
    try:
        tg = CTX.source_targets(c, AID)
    finally:
        SCOPE.vid_all_names = orig                                               # type: ignore[assignment]
    assert set(tg) == {"p2", "p5"}, tg              # p1 대장 VID · p3 같은 이름 · p4 확정 · p9 판매·비용 없음 = 안 물음
    assert tg["p2"] == {"대장 밖 판매"} and tg["p5"] == {"비용만 상품"}
    ok("묻는 상품 = 정산 파일 주문 줄·비용만 상품 중 대장 VID·같은 이름·출처 순위 밖만(판매·비용 없는 상품 = 안 물음)")


def test_history_copy_once() -> None:
    with tempfile.TemporaryDirectory() as t:
        out = Path(t)
        n: list = []

        def read() -> list:
            n.append(1)
            return HIST_GRID
        a = JS.history_rows(out, read)
        b = JS.history_rows(out, read)
        assert n == [1] and a == b and [r["상품명"] for r in a[AID]] == ["보냉-백 BG001", "요가매트"]
        assert (out / JS.HIST_COPY).is_file()
    ok("원장 상품이력 = 실행 때 1번 읽어 출력 폴더 사본(같은 실행 다시 안 읽음)")


def main() -> int:
    test_rule_and_lock()
    test_ai_layers()
    test_ai_failure_no_record()
    test_targets_money_only()
    test_history_copy_once()
    print("판정표 6부(관리상품 출처) 오프라인 검증 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
