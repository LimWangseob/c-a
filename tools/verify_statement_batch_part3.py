"""정산서 배치 3부 — 빈·0 비교 = 검증 실패(D-506 ④ · T-235). 12-22 재현: 12-21 배치가 전 계정 받기 실패로 전체 엑셀 요약 0줄 →
12-22 차이 비교가 '계정 수 0 41'·합계 (0, …)로 '정상'이 됨(실패로 안 잡힘).

기대(소유자 12-31 15:54 "모두 추천대로" · 원장 D-506 ④):
  비교 도구 = 지난·새 결과 계정 0 · 금액 전부 0 · 겹치는 계정 0 → '비교 실패 — 사유' 줄 + 끝 코드 1(정상 비교 = 0 그대로)
  배치 = 그 줄을 차이 비교 단계 '확인 필요' 줄(사유)로 받음 · 판정 '확인 필요' · 새 계정별 파일 0(위탁 중단 아님) = 확인 필요
  지난 배치 위탁 결과 0계정 = 그 앞 배치 중 결과 있는 가장 최근 배치와 비교(고른 까닭을 note) · 없으면 실패 줄
쿠팡·구글·실 일 함수 호출 없음(가짜 위탁 모듈 · 가짜 자식 = verify_statement_batch_offline 의 틀) · 비교 도구 = 실제 tools/ 파일.

    python tools/verify_statement_batch_part3.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import openpyxl  # noqa: E402

import verify_statement_batch_offline as B  # noqa: E402  — 같은 가짜 틀(관리대장·정산전용상품 가짜 읽기 포함)
from coupang_analytics import statement_batch as SB  # noqa: E402

TOOL = ROOT / "tools" / SB.DIFF_TOOL
HEAD = ["번호", "사업자", "계정", "관리 판매금액", "관리 쿠팡 정산금액", "관리 지급액", "입금 완료", "입금 예정", "보류", "정산 100% 일치(계정)"]
GOOD = [[1, "가", "acc1", 100, 90, 80, 80, 0, 0, "일치"], [2, "나", "acc2", 50, 40, 30, 30, 0, 0, "일치"]]


def book(d: Path, rows: list) -> Path:
    """전체 위탁정산서 엑셀(머리 3줄 + 칸 이름 + 요약 줄) — rows 비면 12-21 꼴(요약 0줄)."""
    d.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    for _ in range(3):
        wb.active.append(["머리"])
    wb.active.append(HEAD)
    for r in rows:
        wb.active.append(r)
    p = d / "전체_위탁정산서_시험.xlsx"
    wb.save(p)
    return p


def statement(d: Path, name: str = "정산서_acc1.xlsx") -> Path:
    """독립 검산을 통과하는 최소 계정별 정산서(A·E·F·G 표 · 카드 · 금액 0)."""
    d.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    rows: list = [["머리"]] * 7 + [[None, 0, 0, 0, 0, "비고"]]
    for head, cols, total in (("A 판매금액 내역(시험)", "정산 확정", "A 판매금액"), ("E 정산대상액 = 시험", "정산 확정", "E 정산대상액"),
                              ("F 쿠팡 공제 내역", "공제 완료분", "F 쿠팡 공제")):
        rows += [[None, head], [None, "항목", cols, "예정", "합계"], [None, total, 0, 0, 0]]
    rows += [[None, "G 최종 지급액 = E+F"], [None, "항목", "입금 완료", "입금 예정", "합계"],
             [None, "E 정산대상액", 0, 0, 0], [None, "F 쿠팡 공제", 0, 0, 0], [None, "G 최종 지급액", 0, 0, 0]]
    for r in rows:
        ws.append(r)
    p = d / name
    wb.save(p)
    return p


def run_tool(new: Path, old: Path, acc: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOL), str(new), str(old), *([str(acc)] if acc else [])],
                          capture_output=True, text=True, encoding="utf-8", errors="replace",
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"})


def d1_tool_empty_zero_disjoint():
    print("[D1] 비교 도구 — 12-22 꼴(지난 요약 0줄)·금액 전부 0·겹치는 계정 0 = '비교 실패' 줄 + 끝 코드 1 · 정상 비교 = 0")
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        book(t / "old_empty", [])
        book(t / "old_zero", [[1, "가", "acc1", 0, 0, 0, 0, 0, 0, "일치"]])
        book(t / "old_other", [[1, "다", "zzz9", 10, 9, 8, 8, 0, 0, "일치"]])
        book(t / "old_good", GOOD)
        book(t / "new", [[1, "가", "acc1", 110, 90, 85, 85, 0, 0, "일치"], GOOD[1]])
        r = run_tool(t / "new", t / "old_empty")
        assert r.returncode == 1, (r.returncode, r.stdout[-600:], r.stderr[-600:])
        assert "계정 수 0 2" in r.stdout and "비교 실패 — 지난 결과 계정 0" in r.stdout, r.stdout
        r = run_tool(t / "new", t / "old_zero")
        assert r.returncode == 1 and "비교 실패 — 지난 결과 금액 전부 0(1계정" in r.stdout, r.stdout
        r = run_tool(t / "new", t / "old_other")
        assert r.returncode == 1 and "비교 실패 — 겹치는 계정 0(지난 1 · 새 2)" in r.stdout, r.stdout
        r = run_tool(t / "old_empty", t / "new")                                       # 새 쪽이 빈 경우도 같은 실패
        assert r.returncode == 1 and "비교 실패 — 새 결과 계정 0" in r.stdout, r.stdout
        r = run_tool(t / "new", t / "old_good")
        assert r.returncode == 0 and "비교 실패" not in r.stdout and "가 acc1 80→85(+5)" in r.stdout, (r.stdout, r.stderr[-600:])
    B.ok("빈·0·안 겹침 = 실패 줄·끝 코드 1(지난·새 양쪽) · 정상 비교 = 끝 코드 0·차이 줄 그대로")


def _cons_job(state: dict):
    """가짜 위탁 일 함수 — state['rows'] 가 비면 12-21 꼴(전 계정 받기 실패 · ok 0 · 요약 0줄 · 계정별 파일 0)."""
    def run_job(opts, on_log):
        out = Path(opts["out"])
        acc = out / "_내부_계정별"
        acc.mkdir(parents=True, exist_ok=True)
        rows = state["rows"]
        book(out, rows)
        if rows:
            statement(acc)
        ok = [r[2] for r in rows]
        skipped = [] if rows else [{"id": "acc1", "reason": "정산 받기 실패 계정 — 건너뜀 — 광고비"}]
        return {"ok": ok, "skipped": skipped, "files": [], "abort": None, "accounts_dir": str(acc)}
    mod = types.ModuleType("cons")
    mod.run_job = run_job
    return mod


def _run(cycle: str, jobs: dict) -> int:
    """배치 한 번 — 실행ID(배치 폴더 이름) = 초 단위라 1초 넘게 띄워 폴더가 겹치지 않게."""
    time.sleep(1.05)
    B._done(cycle)
    return B._batch(cycle, jobs)


def _diff_of_last() -> dict:
    return json.loads(SB.RECORD.read_text(encoding="utf-8"))["stages"][SB.DIFF]


def d2_batch_1222_repro_and_pick():
    print("[D2] 배치 — 12-21 꼴 배치(0계정) 다음 회차 = 차이 비교 '확인 필요'(사유 줄) · 결과 있는 앞 배치가 있으면 그것과 비교")
    state: dict = {"rows": []}
    jobs = {B.CONS: _cons_job(state), B.SELDOC: B._fake_job("seldoc")}
    with B._workdir():
        B._inputs()
        B._stats_file("정산집계_261220_010000.xlsx")
        # ① 12-21 꼴 — 전 계정 실패(ok 0) → 새 계정별 파일 0 = '차이 없음'이 아니라 확인 필요
        k1 = "2026-12-21T01:30:00"
        assert _run(k1, jobs) == 0
        d = _diff_of_last()
        assert d["state"] == SB.SKIP and "첫 배치" in d["note"], d                       # 비교 기준 없음 = 건너뜀(예전 그대로)
        # ② 12-22 꼴 — 지난 배치(0계정)뿐 → 빈 결과와 비교 = 검증 실패 줄 · 판정 확인 필요 · 확인 필요 목록·보고에 사유
        state["rows"] = GOOD
        k2 = "2026-12-22T01:30:00"
        assert _run(k2, jobs) == 0
        rec = json.loads(SB.RECORD.read_text(encoding="utf-8"))
        d = rec["stages"][SB.DIFF]
        assert d["state"] == SB.CHECK and not d["abort"], d
        why = [s["reason"] for s in d["skipped"]]
        assert any("검증 실패 — 지난 결과 계정 0" in w for w in why), why
        assert "그 앞에 결과 있는 배치 없음" in d["note"] and "계정 수 0 2" in d["note"], d["note"]
        assert rec["result"] == SB.VERDICT[SB.CHECK][0], rec["result"]
        assert any(r[1] == "지난 배치와 차이 비교" and "지난 결과 계정 0" in r[7] for r in rec["확인필요"]), rec["확인필요"]
        assert "지난 결과 계정 0" in Path(rec["report"]).read_text(encoding="utf-8")
        # ③ 정상 다음 회차 = 지난 배치(결과 있음)와 비교 · 실패 줄 없음 · 정상
        k3 = "2026-12-23T01:30:00"
        assert _run(k3, jobs) == 0
        d = _diff_of_last()
        good_out = json.loads(SB.RECORD.read_text(encoding="utf-8"))["stages"]["consignor"]["out"]
        assert d["state"] == SB.OK and not d["skipped"] and "계정 수 2 2" in d["note"], d
        # ④ 다시 0계정 배치 → 그다음 회차 = 0계정 배치를 건너 ③(결과 있음)과 비교 · 고른 까닭 note
        state["rows"] = []
        k4 = "2026-12-24T01:30:00"
        assert _run(k4, jobs) == 0
        d = _diff_of_last()
        assert d["state"] == SB.CHECK and "새 위탁정산서 계정별 파일 0(만든 계정 0)" in d["skipped"][0]["reason"], d
        state["rows"] = GOOD
        k5 = "2026-12-25T01:30:00"
        assert _run(k5, jobs) == 0
        d = _diff_of_last()
        txt = Path(d["files"][0]).read_text(encoding="utf-8")
        assert d["state"] == SB.OK and not d["skipped"] and "계정 수 2 2" in d["note"], d
        assert "위탁 결과 0계정 → 결과 있는 " + Path(good_out).parent.name in d["note"], d["note"]
        assert "'관리 판매금액': (150, 150)" in txt, txt                              # 0 이 아닌 지난 결과와 비교됨
    B.ok("12-22 꼴 = 확인 필요(사유 '지난 결과 계정 0')·판정 확인 필요 · 0계정 배치 다음 = 결과 있는 앞 배치와 비교(까닭 note)")


def d3_prev_pick_unit():
    print("[D3] 지난 결과 고르기 — 지난 배치 ok 있음 = 그대로 · 0계정·중단 = 앞 배치 · 기록 없음 = None")
    with B._workdir():
        a = SB.ROOT_DIR / "배치_261220_100000"
        b = SB.ROOT_DIR / "배치_261221_100000"
        now = SB.ROOT_DIR / "배치_261222_100000"
        for d in (a / "consignor", b / "consignor", now):
            d.mkdir(parents=True)
        SB._write_json(a / "_consignor_결과.json", {"ok": ["acc1"], "skipped": [], "files": [], "abort": None})
        SB._write_json(b / "_consignor_결과.json", {"ok": [], "skipped": [], "files": [], "abort": "입력 없음"})
        prev_ok = {"stages": {"consignor": {"out": str((b / "consignor").resolve()), "ok": ["acc1"]}}}
        assert SB.prev_consignor_out(prev_ok, now) == ((b / "consignor").resolve(), "")
        prev_empty = {"stages": {"consignor": {"out": str((b / "consignor").resolve()), "ok": []}}}
        got, why = SB.prev_consignor_out(prev_empty, now)
        assert got == (a / "consignor").resolve() and "배치_261220_100000(1계정)" in why, (got, why)
        assert SB.prev_consignor_out(None, now) == (None, "")
    B.ok("ok 있음 = 그대로 · 0계정·중단 = 결과 있는 앞 배치(까닭) · 기록 없음 = None")


def main() -> int:
    d1_tool_empty_zero_disjoint()
    d2_batch_1222_repro_and_pick()
    d3_prev_pick_unit()
    print("정산서 배치 3부(빈·0 비교 = 검증 실패 D-506 ④) 오프라인 검증 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
