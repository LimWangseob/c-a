"""판정표 1부 — 공통 부품(판정 보관소·AI 판정기·AI 답 검사기·재현율) + ① 본인차감 규칙(D-501 · T-234 단계 2).

기대(원장 D-501 ①②④⑤ · 전역 D-088 · 통제 시작문 T-234):
  보관소 = 확정 키는 확정 값 그대로·덧붙이지 않음 · 확정 json 파일 안 고침 · 규칙·AI 만 입력 폴더 밖 `판정_자동` 에 단계·근거 지문과 함께(입력 폴더 그대로 D-098 · R321)
  AI = 2번 같을 때만 기록 · 다르면 확인 필요(기록 안 함) · 호출 실패·답 꼴 틀림·키 없음 = 그날 판정 없음
  재현율 = 다름 0 이어야 '규칙 씀'
  본인차감 = 확정 판정표 항목은 경고·근거 줄 둘 다 없음 · 표에 없는 감지 항목 = 규칙 근거 줄([규칙]) · 경고 없음
실 API 호출 없음(가짜 ask).

    python tools/verify_judge_part1.py
"""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # 게이트(파이프 cp949)에서 ✓ 출력 오류 방지
except AttributeError:
    pass

from coupang_analytics import judge_core as JC  # noqa: E402
from coupang_analytics import judge_rules as JR  # noqa: E402


def ok(msg: str) -> None:
    print("  ✓", msg)


def test_store_lock() -> None:
    with tempfile.TemporaryDirectory() as td:
        d = Path(td) / "입력"
        d.mkdir()
        fixed_p = d / "확정.json"
        fixed_p.write_text(json.dumps({"A": "대상"}, ensure_ascii=False), encoding="utf-8")
        before = hashlib.sha256(fixed_p.read_bytes()).hexdigest()
        s = JC.JudgeStore(d, "시험표", json.loads(fixed_p.read_text(encoding="utf-8")), today="2026-12-31")
        assert s.get("A").stage == JC.FIXED and s.get("A").value == "대상"
        assert not s.put("A", JC.Verdict(JC.RULE, "제외", "규칙"), "A"), "확정 키 덧붙임"
        assert not s.put("B", JC.Verdict(JC.FIXED, "대상"), "B"), "확정 단계는 앱이 못 씀"
        assert not s.put("C", JC.Verdict(JC.AI, JC.CHECK), "C"), "확인 필요는 기록 안 함"
        assert s.put("B", JC.Verdict(JC.RULE, "제외", "낱말 규칙"), "B 근거")
        s.save()
        assert hashlib.sha256(fixed_p.read_bytes()).hexdigest() == before, "확정 json 바뀜"
        s2 = JC.JudgeStore(d, "시험표", {"A": "대상"})
        v = s2.get("B")
        assert (v.stage, v.value) == (JC.RULE, "제외") and s2.get("A").stage == JC.FIXED and s2.get("C") is None
        # 나중에 확정 판정표에 생긴 키 = 덧붙인 판정은 무시(확정 우선)
        s3 = JC.JudgeStore(d, "시험표", {"A": "대상", "B": "대상"})
        assert s3.get("B").stage == JC.FIXED and s3.get("B").value == "대상"
        assert s.path == Path(td) / JC.AUTO_DIR / "시험표.json" and sorted(p.name for p in d.iterdir()) == ["확정.json"], \
            "보관소 = 입력 폴더 옆 · 입력 폴더엔 아무것도 안 생김(전역 D-098 ①)"
    ok("보관소 = 확정 잠금 · 확정 json 해시 그대로 · 규칙 판정만 단계와 함께 덧붙음 · 확정이 늘 우선 · 입력 폴더 그대로")


def test_store_place_and_basis() -> None:
    """R321 · 전역 D-098 ① — 보관소 = 입력 폴더 밖(입력 폴더 옆 · use_dir 로 정한 곳) · 기록마다 근거 지문 · 근거 바뀜 = stale · 못 하면 지움."""
    with tempfile.TemporaryDirectory() as td:
        d = Path(td) / "입력"
        d.mkdir()
        (d / "확정.json").write_text("{}", encoding="utf-8")
        before = {q.name: hashlib.sha256(q.read_bytes()).hexdigest() for q in d.rglob("*")}
        s = JC.JudgeStore(d, "시험표", {})
        assert s.put("K", JC.Verdict(JC.AI, "대상", "근거"), "상품명 '가' · 요율 7.8%")
        s.save()
        after = {q.name: hashlib.sha256(q.read_bytes()).hexdigest() for q in d.rglob("*")}
        assert after == before and not (d / JC.AUTO_DIR).exists(), "입력 폴더에 파일 생김(재현 = 고치기 전 `입력\\판정_자동\\시험표.json`)"
        assert s.path == Path(td) / JC.AUTO_DIR / "시험표.json" and s.path.is_file()
        rec = json.loads(s.path.read_text(encoding="utf-8"))["판정"]["K"]
        assert rec["지문"] == JC.fingerprint("상품명 '가' · 요율 7.8%"), rec
        s2 = JC.JudgeStore(d, "시험표", {})
        assert not s2.stale("K", "상품명 '가' · 요율 7.8%") and s2.stale("K", "상품명 '나' · 요율 7.8%")
        assert not s2.stale("없는 키", "x"), "보관소에 없는 키 = stale 아님(판정 없음)"
        logs: list[str] = []
        assert JC.drop_stale(s2, {"K": "상품명 '가' · 요율 7.8%"}, logs.append, "[시험]") == [] and not logs, "근거 같음 = 그대로"
        assert JC.drop_stale(s2, {"K": "상품명 '나' · 요율 7.8%"}, logs.append, "[시험]") == ["K"] and "근거 바뀜" in logs[0]
        s2.save()
        assert JC.JudgeStore(d, "시험표", {}).get("K") is None, "지운 줄 = 다음 실행에서 안 씀"
        with tempfile.TemporaryDirectory() as od:
            JC.use_dir(Path(od) / JC.AUTO_DIR)
            try:
                s3 = JC.JudgeStore(d, "시험표", {})
                s3.put("Z", JC.Verdict(JC.AI, "대상", "근거"), "z")
                s3.save()
                assert s3.path == Path(od) / JC.AUTO_DIR / "시험표.json" and s3.path.is_file()
            finally:
                JC.use_dir(None)
        assert JC.auto_dir(d) == Path(td) / JC.AUTO_DIR
        assert {q.name: hashlib.sha256(q.read_bytes()).hexdigest() for q in d.rglob("*")} == before
    ok("보관소 = 입력 폴더 밖(옆 · use_dir = 결과 쪽) · 입력 폴더 해시 그대로 · 기록마다 근거 지문 · 근거 바뀜 = 다시 판정 · 못 하면 지움")


def _ask_seq(*answers):
    it = iter(answers)

    def ask(system: str, user: str) -> dict:
        a = next(it)
        if isinstance(a, Exception):
            raise a
        return a
    return ask


def test_ask_twice() -> None:
    items = {"x": "질문 x", "y": "질문 y", "z": "질문 z"}
    allowed = {"대상", "제외"}
    a1 = {"items": [{"id": "x", "verdict": "대상", "reason": "r1"}, {"id": "y", "verdict": "대상"},
                    {"id": "z", "verdict": "엉뚱"}, {"id": "w", "verdict": "대상"}]}
    a2 = {"items": [{"id": "x", "verdict": "대상", "reason": "r2"}, {"id": "y", "verdict": "제외"}]}
    logs: list[str] = []
    r = JC.ask_twice(_ask_seq(a1, a2), "sys", items, allowed, logs.append)
    assert r.agreed == {"x": ("대상", "r1")} and set(r.differ) == {"y"} and not r.failed, r
    r = JC.ask_twice(_ask_seq(a1, RuntimeError("네트워크")), "sys", items, allowed, logs.append)
    assert not r.agreed and not r.differ and "2번째 호출 실패" in r.failed
    r = JC.ask_twice(_ask_seq({"answer": []}, a2), "sys", items, allowed, logs.append)
    assert not r.agreed and "AnswerError" in r.failed
    r = JC.ask_twice(None, "sys", items, allowed, logs.append)
    assert r.failed == "OpenAI 키 없음" and not r.agreed
    assert any("그날 판정 없음" in m for m in logs)
    try:
        JC.check_answer([1], ["x"], allowed)
        raise AssertionError("꼴 틀림인데 통과")
    except JC.AnswerError:
        pass
    ok("AI 판정기 = 2번 같음만 기록 · 다름 = 확인 필요 · 실패·꼴 틀림·키 없음 = 그날 판정 없음(로그) · 허용 밖·모르는 id 버림")


def test_measure() -> None:
    rc = JC.measure({"a": 1, "b": 2, "c": 3}, {"a": 1, "b": 9}.get)
    assert (rc.same, len(rc.diff), rc.undecided, rc.ok()) == (1, 1, 1, False)
    assert "규칙 안 씀" in rc.line("t") and JC.measure({"a": 1}, {"a": 1}.get).ok()
    ok("재현율 = 같음·다름·못 정함 · 다름 1개라도 '규칙 안 씀'")


def test_own_deduct() -> None:
    judged = {"채권추심": "처리 = 원문 값 공제(D-300 ① 25) · 관리 몫 0. 원문 값 = …"}
    watch = {"채권추심": 1000.0, "MCA 상환": 2500.0, "빠른정산 사용액": 0.2, "모르는 항목": 10.0}
    check, notes = JR.own_lines(judged, watch, "(시험)")
    assert check == ["확인 필요 — 처리 판정표에 없는 모르는 항목 10원(시험)(D-305)"], check
    assert len(notes) == 1 and notes[0].startswith("본인차감 처리 [규칙 · D-501] MCA 상환 2,500원(시험)"), notes
    assert JR.own_kind(judged["채권추심"]) == JR.OWN_KIND_RAW
    assert JR.own_kind("처리 = '위탁자 본인 차감 — MCA 상환' 줄") == JR.OWN_KIND_SELF
    assert JR.own_kind("처리 = 이미 당겨 받은 돈 ±0(공제 아님)") == JR.OWN_KIND_ZERO
    for item, (kind, why) in JR.OWN_RULE.items():
        assert JR.own_kind(why) == kind, item
    ok("본인차감 = 확정 항목 줄 없음 · 표 밖 감지 항목 = [규칙] 근거 줄·경고 없음 · 모르는 항목만 확인 필요")


def main() -> int:
    test_store_lock()
    test_store_place_and_basis()
    test_ask_twice()
    test_measure()
    test_own_deduct()
    print("판정표 1부(공통 부품·본인차감) 오프라인 검증 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
