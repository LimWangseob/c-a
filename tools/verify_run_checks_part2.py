"""회귀 게이트 자체 검증 2부 — 커밋 = 영향 시험만·전체 = 푸시 1번(D-493). 임시 git 저장소에서만 돈다.

기대값 출처 = 소유자 승인(2026-12-30 20:37 "구조 개선 추천 수용" · D-493):
  ① 문서만 바뀐 커밋 = 문서 검사만(줄 수 상한·원장 형식) · 게이트가 바뀐 파일을 보고 스스로 고름(`--no-verify` 아님)
  ② 푸시 때 커밋 통과 기록을 다시 씀 — research/ 아래 미추적 파일은 기록 무효 사유에서 뺌(그 밖 미추적은 D-379 그대로)
  ④ 커밋 = 바뀐 파일에 걸리는 시험만(impact.py) · 전체는 푸시 때 1번 — 영향 밖 회귀는 푸시 때 잡힘
임시 잠금 안에서 돈다(실제 PC 잠금·시간 기록을 안 건드림 · 1부 verify_run_checks_offline.py 와 같은 방식).

    python tools/verify_run_checks_part2.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import check_stamp as CS  # noqa: E402
import gate_select as GS  # noqa: E402
import install_hooks as IH  # noqa: E402
import run_checks as RC  # noqa: E402
from verify_run_checks_offline import _git, _main, _repo, _times_rows, ok  # noqa: E402

_PATH = "import sys, pathlib\nsys.path.insert(0, str(pathlib.Path(__file__).parent))\n"
_FILES = {   # 모듈 3개 · 검사 3개(c 는 시험 부품을 거쳐 씀) — 서로 문자열·이름이 겹치지 않게
    "moda.py": "def alpha_value():\n    return 1\n",
    "modb.py": "def beta_value():\n    return 2\n",
    "modc.py": "def gamma_value():\n    return 3\n",
    "verify_a.py": _PATH + "import moda\nassert moda.alpha_value() == 1\n",
    "verify_c_part.py": "import modc\n\n\ndef run():\n    assert modc.gamma_value() == 3\n",
    "verify_c.py": _PATH + "import verify_c_part\nverify_c_part.run()\n",
}


def _impact_repo(tmp: str, flag: Path) -> tuple[Path, list]:
    root = _repo(tmp)
    for name, text in _FILES.items():
        (root / name).write_text(text, encoding="utf-8")
    (root / "verify_b.py").write_text(_PATH + f"import modb\nassert not pathlib.Path(r'{flag}').exists(), '회귀'\n"
                                      "assert modb.beta_value() == 2\n", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "검사들")
    checks = [(n, str(root / f"{n}.py"), True) for n in ("verify_a", "verify_b", "verify_c")]
    return root, checks + [("전체만", str(root / "verify_a.py"), False)]


def _impact_ready() -> bool:
    if (GS.HOOKS / "impact.py").is_file():
        return True
    print(f"  ⚠ {GS.HOOKS / 'impact.py'} 없음 — 실제 영향 분석 시험 못 함(게이트는 빠른 검사 전부로 넓힘 · 그쪽만 확인)")
    return False


def p1_changes():
    print("[P1] 커밋될 변경 = HEAD 와 커밋 인덱스 차이 · 스테이징 안 한 수정 제외 · 다른 저장소 인덱스(미끼) 무시 · `git commit <파일>` 임시 인덱스 따름")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = _repo(tmp + "/r")
        (root / "a.py").write_text("x = 2\n", encoding="utf-8")
        (root / "새.md").write_text("문서\n", encoding="utf-8")
        (root / "b.py").write_text("y = 1\n", encoding="utf-8")
        _git(root, "add", "a.py", "새.md")
        assert GS.changes(root) == [("M", "a.py"), ("A", "새.md")], GS.changes(root)
        decoy = _repo(tmp + "/d")
        _git(decoy, "rm", "-q", "--cached", "a.py")
        saved = os.environ.get("GIT_INDEX_FILE")
        os.environ["GIT_INDEX_FILE"] = str(decoy / ".git" / "index")
        try:
            assert GS.changes(root) == [("M", "a.py"), ("A", "새.md")], "다른 저장소 인덱스를 읽음"
        finally:
            if saved is None:
                os.environ.pop("GIT_INDEX_FILE", None)
            else:
                os.environ["GIT_INDEX_FILE"] = saved
        out = Path(tmp) / "hook_out.txt"
        hook = root / ".git" / "hooks" / "pre-commit"
        hook.write_text(f'#!/bin/sh\n"{Path(sys.executable).as_posix()}" -c "import sys; sys.path.insert(0, r\'{HERE.as_posix()}\'); '
                        f'import gate_select as G, pathlib; pathlib.Path(r\'{out.as_posix()}\').write_text(repr(G.changes(pathlib.Path(\'.\').resolve())), encoding=\'utf-8\')"\n',
                        encoding="utf-8", newline="\n")
        hook.chmod(0o755)
        _git(root, "commit", "-qm", "b 만", "--", "a.py")                  # a.py 만 커밋(새.md 는 스테이징에 남음)
        assert out.read_text(encoding="utf-8") == "[('M', 'a.py')]", out.read_text(encoding="utf-8")
    ok("스테이징만 · 미끼 인덱스 무시 · 부분 커밋 임시 인덱스")


def p2_pick_rules():
    print("[P2] 고르기 — 문서만 = 코드 검사 0종 · .py·.md 아닌 파일·지운 .py·impact 못 읽음 = 빠른 전부(사유 출력)")
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        checks = [("가", "a.py", True), ("나", "b.py", True), ("전체만", "c.py", False)]
        pk = GS.pick(root, [("M", "STATE.md"), ("A", "docs/memory/m.md"), ("M", "docs/ledgers/questions.md")], checks)
        assert pk.kind == "문서" and pk.checks == [] and "문서 검사만" in pk.notes[0], pk
        cases = [([("M", "a.py"), ("M", "config.json")], ".py·.md 아닌 파일 1개(config.json)"),
                 ([("D", "a.py")], "지우거나 옮긴"), ([("M", "x.MD"), ("A", "run.bat")], "run.bat")]
        for changed, why in cases:
            pk = GS.pick(root, changed, checks)
            assert pk.kind == "빠른" and [c[0] for c in pk.checks] == ["가", "나"] and why in pk.notes[0], (changed, pk)
        port = [("M", "docs/port.toml"), ("A", "tests/port/x/입력.json")]
        assert GS._cannot([("M", "a.py"), *port]) is None and GS.pick(root, port, checks).kind == "영향"   # 이식 시험 몫 = 안 넓힘
        assert GS._cannot([("M", "a.py"), *port, ("M", "config.json")]) and not GS.is_port("tests/port/x/a.py")
        saved = GS.HOOKS
        GS.HOOKS = Path(tmp) / "없는폴더"
        try:
            pk = GS.pick(root, [("M", "a.py")], checks)
        finally:
            GS.HOOKS = saved
        assert pk.kind == "빠른" and len(pk.checks) == 2 and "영향 분석 못 함" in pk.notes[0], pk
        assert GS.is_test_part("tools/verify_x_part2.py") and not GS.is_test_part("src/pkg/verify.py")
    ok("문서·넓힘 사유 4가지·시험 부품 판정")


def p3_impact_select():
    print("[P3] 영향 고르기(실제 impact.py) — 바꾼 모듈을 쓰는 검사만 · 시험 부품을 거쳐 쓰는 검사도 · quick=False 는 커밋에서 뺌")
    if not _impact_ready():
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root, checks = _impact_repo(tmp, Path(tmp) / "flag")
        for changed, want in (("moda.py", ["verify_a"]), ("modc.py", ["verify_c"]), ("verify_c_part.py", ["verify_c"]),
                              ("verify_b.py", ["verify_b"])):
            pk = GS.pick(root, [("M", changed)], checks)
            assert pk.kind == "영향" and [c[0] for c in pk.checks] == want, (changed, pk)
        assert "전체만" not in [c[0] for c in GS.pick(root, [("M", "moda.py")], checks).checks]
        assert (root / ".git" / "gate-impact" / "importgraph.json").is_file(), "그래프 캐시가 .git/gate-impact 에 없음"
        assert not (root / ".ledgers").exists(), "편집 훅 캐시(.ledgers)를 건드림"
    ok("모듈 → 그 검사 · 부품 → 진입 검사 · 캐시 위치")


def p4_outside_regression_at_push():
    print("[P4] 영향 밖 회귀 = 커밋은 통과(그 검사 안 돎) → 푸시 전체에서 잡힘 · 고친 뒤 푸시 통과 · 같은 내용 다시 푸시 = 건너뜀(46종 다시 안 돎)")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        flag = Path(tmp) / "flag"
        root, checks = _impact_repo(tmp, flag)
        saved = RC.ROOT, RC.CHECKS
        RC.ROOT, RC.CHECKS = root, checks
        try:
            flag.touch()                                                   # verify_b 가 깨짐(moda 와 무관한 회귀)
            (root / "moda.py").write_text("def alpha_value():\n    return 1  # 고침\n", encoding="utf-8")
            _git(root, "add", "moda.py")
            rc, out = _main(["--impact", "--skip-if-passed"])
            if _impact_ready():
                assert rc == 0 and "영향" in out and "verify_a" in out and "verify_b" not in out, out
            else:                                                          # 넓힘(빠른 전부) = 커밋에서 이미 잡음
                assert rc == 1 and "verify_b" in out, out
                return
            _git(root, "commit", "-qm", "moda")
            ref = f"refs/heads/master {_git(root, 'rev-parse', 'HEAD')} refs/heads/master {'0' * 40}\n"
            rc, out = _main(["--skip-if-passed=push"], ref)
            assert rc == 1 and "실패 1종: verify_b" in out, "푸시 전체가 영향 밖 회귀를 못 잡음: " + out
            flag.unlink()
            rc, out = _main(["--skip-if-passed=push"], ref)
            assert rc == 0 and "4종" in out and "건너뜀" not in out, out
            rc, out = _main(["--skip-if-passed=push"], ref)
            assert rc == 0 and "건너뜀" in out, "같은 내용인데 푸시가 전체를 다시 돎: " + out
        finally:
            RC.ROOT, RC.CHECKS = saved
    ok("커밋 통과(영향만) → 푸시 실패(영향 밖) → 고친 뒤 통과 → 다시 푸시 건너뜀")


def p5_records():
    print("[P5] 통과 기록 — 영향·문서 통과는 기록 안 함(일부만 돎) · 넓힘(빠른 전부)은 빠른 기록 · 전체 통과 내용이면 커밋 게이트 건너뜀")
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        p = Path(tmp) / "gate.py"
        p.write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
        saved = RC.ROOT, RC.CHECKS
        RC.ROOT, RC.CHECKS = root, [("게이트", str(p), True)]
        try:
            (root / "노트.md").write_text("n\n", encoding="utf-8")
            _git(root, "add", "노트.md")
            rc, out = _main(["--impact", "--skip-if-passed"])
            assert rc == 0 and "문서" in out and "0종" in out, out
            assert not CS.passed(root, CS.worktree_key(root), True), "문서 검사만 했는데 빠른 통과로 기록됨"
            (root / "d.json").write_text("{}", encoding="utf-8")
            _git(root, "add", "d.json")
            rc, out = _main(["--impact", "--skip-if-passed"])
            assert rc == 0 and "빠른" in out and "d.json" in out, out
            assert CS.passed(root, CS.worktree_key(root), True), "빠른 전부 통과인데 기록 안 됨"
            rc, out = _main(["--impact", "--skip-if-passed"])
            assert rc == 0 and "건너뜀" in out, out
        finally:
            RC.ROOT, RC.CHECKS = saved
    ok("문서 = 기록 없음 · 넓힘 = 빠른 기록 · 같은 내용 = 건너뜀")


def p6_research_untracked():
    print("[P6] 키에서 research/·.md 뺌(D-493 ② + 보완 12-30 22:21) — 추적·미추적 모두 · 경고에서도 빠짐 · 그 밖 미추적은 D-379 그대로 · research 폴더 없어도 키 있음 · 전체 통과 → 커밋 → 푸시 건너뜀")
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        k0 = CS.worktree_key(root)
        assert k0, "research 폴더 없는 저장소에서 키 못 만듦"
        (root / "research" / "t1").mkdir(parents=True)
        (root / "research" / "t1" / "전.json").write_text("{}", encoding="utf-8")
        (root / "새문서.MD").write_text("1\n", encoding="utf-8")
        assert CS.worktree_key(root) == k0 and CS.untracked(root) == [], "research·.md 미추적이 키·경고에 들어감"
        (root / "research" / "keep.py").write_text("1\n", encoding="utf-8")
        (root / "docs" / "d.md").write_text("1\n", encoding="utf-8")
        _git(root, "add", "-A")
        _git(root, "commit", "-qm", "research·문서 추적")
        assert CS.commit_key(root, "HEAD") == k0 == CS.worktree_key(root), "추적 research·.md 가 커밋 키·작업 폴더 키에 들어감"
        (root / "research" / "keep.py").write_text("2\n", encoding="utf-8")
        (root / "docs" / "d.md").unlink()
        assert CS.worktree_key(root) == k0, "추적 research 수정·.md 삭제에 키가 바뀜"
        (root / "plans").mkdir()
        (root / "plans" / "p.txt").write_text("p\n", encoding="utf-8")
        assert CS.untracked(root) == ["plans/p.txt"] and CS.worktree_key(root) != k0, "research·.md 밖 미추적 = D-379 그대로여야 함"
        (root / "plans" / "p.txt").unlink()
        p = Path(tmp) / "gate.py"
        p.write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
        saved = RC.ROOT, RC.CHECKS
        RC.ROOT, RC.CHECKS = root, [("게이트", str(p), True)]
        try:
            (root / "a.py").write_text("x = 5\n", encoding="utf-8")
            rc, out = _main([])                                            # 전체 통과(research·.md 바뀐 채)
            assert rc == 0 and "git 에 안 올린 파일" not in out, out
            _git(root, "add", "-A")
            _git(root, "commit", "-qm", "a")
            ref = f"refs/heads/master {_git(root, 'rev-parse', 'HEAD')} refs/heads/master {'0' * 40}\n"
            rc, out = _main(["--skip-if-passed=push"], ref)
            assert rc == 0 and "건너뜀" in out, "research·.md 때문에 푸시가 전체를 다시 돎: " + out
        finally:
            RC.ROOT, RC.CHECKS = saved
    ok("research·.md 추적·미추적 모두 키 밖 · 밖 미추적 그대로 · 푸시 건너뜀")


def p10_zero_code_checks():
    print("[P10] 고정(D-493 보완 3) — 문서만 바꾼 커밋·푸시 = 코드 검사 0회 · research/만 = 0회 · 코드 한 줄 = 커밋 영향만 + 푸시 전체 1번 · 같은 내용 다시 푸시 = 0회")
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        runs = Path(tmp) / "runs"                                      # 검사 1번 = 파일 1개(동시 덧붙이기 경합 없음)
        runs.mkdir()
        p = Path(tmp) / "gate.py"
        p.write_text(f"import tempfile\ntempfile.mkstemp(dir=r'{runs}')\n", encoding="utf-8")
        saved = RC.ROOT, RC.CHECKS
        RC.ROOT, RC.CHECKS = root, [("빠른것", str(p), True), ("전체만", str(p), False)]
        count = lambda: len(list(runs.iterdir()))   # noqa: E731
        try:
            assert _main([])[0] == 0 and count() == 2                      # 시작 = 전체 통과(2종)

            def commit_push(msg):
                _git(root, "add", "-A")
                rc, out = _main(["--impact", "--skip-if-passed"])
                assert rc == 0, out
                _git(root, "commit", "-qm", msg)
                ref = f"refs/heads/master {_git(root, 'rev-parse', 'HEAD')} refs/heads/master {'0' * 40}\n"
                rc, out2 = _main(["--skip-if-passed=push"], ref)
                assert rc == 0, out2
                return out + out2

            (root / "STATE.md").write_text("한 줄\n", encoding="utf-8")
            commit_push("문서")
            assert count() == 2, f"문서만 바꿨는데 코드 검사가 돎({count() - 2}번)"
            (root / "research").mkdir()
            (root / "research" / "x.json").write_text("{}", encoding="utf-8")
            commit_push("조사")
            assert count() == 2, f"research 만 바꿨는데 코드 검사가 돎({count() - 2}번)"
            (root / "a.py").write_text("x = 7\n", encoding="utf-8")       # 코드 한 줄(가짜 영향 = 검사 아무것도 안 걸림)
            out = commit_push("코드")
            assert count() == 4 and "2종" in out, f"코드 한 줄 → 푸시 전체 1번(2종)이어야 함: {count() - 2} · {out}"
            ref = f"refs/heads/master {_git(root, 'rev-parse', 'HEAD')} refs/heads/dup {'0' * 40}\n"
            assert _main(["--skip-if-passed=push"], ref)[0] == 0 and count() == 4, "같은 내용 다시 푸시인데 검사가 돎"
        finally:
            RC.ROOT, RC.CHECKS = saved
    ok("문서 0회 · research 0회 · 코드 = 푸시 전체 1번 · 다시 푸시 0회")


def p7_doc_checks():
    print("[P7] 문서 검사 — 줄 수 상한 막힘 = 커밋 실패 · linecap 설정 훅이 있으면 다시 안 돌림 · 원장 형식 알림 = 경고만(감지만 전역 D-002) · 원장 아닌 문서면 원장 검사 안 부름")
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        hooks = Path(tmp) / "hooks"
        hooks.mkdir()
        called = Path(tmp) / "decisions_called"
        (hooks / "linecap.py").write_text("print('linecap: 너무 김 — 커밋을 막음')\nraise SystemExit(2)\n", encoding="utf-8")
        (hooks / "decisions-index.py").write_text(f"import pathlib\npathlib.Path(r'{called}').write_text('1')\n"
                                                  "print('현행판 30KB 초과')\nraise SystemExit(1)\n", encoding="utf-8")
        saved = RC.ROOT, RC.CHECKS, GS.HOOKS
        RC.ROOT, RC.CHECKS, GS.HOOKS = root, [], hooks
        try:
            (root / "노트.md").write_text("n\n", encoding="utf-8")
            _git(root, "add", "노트.md")
            rc, out = _main(["--impact"])
            assert rc == 1 and "줄 수 상한" in out and "커밋을 막음" in out and not called.exists(), out
            _git(root, "config", "hook.linecap.command", "true")
            (root / "STATE.md").write_text("s\n", encoding="utf-8")
            _git(root, "add", "STATE.md")
            rc, out = _main(["--impact"])
            assert rc == 0 and "linecap 이 이 커밋에서 검사" in out and called.exists(), out
            assert "원장 형식 알림" in out and "현행판 30KB 초과" in out, out
            rows = _times_rows()
            assert [r["종류"] for r in rows[-2:]] == ["문서", "문서"] and rows[-1]["검사수"] == "0", rows[-2:]
        finally:
            RC.ROOT, RC.CHECKS, GS.HOOKS = saved
    ok("줄 수 막힘 · 설정 훅 중복 안 함 · 원장 경고만 · 시간 기록 종류 = 문서")


def p8_hook_body():
    print("[P8] 훅 본문 — pre-commit = --impact(검사를 고름 · --no-verify 아님) · pre-push = 전체(--skip-if-passed=push)")
    assert "python tools/run_checks.py --impact --skip-if-passed" in IH.PRE_COMMIT, IH.PRE_COMMIT
    assert "--quick" not in IH.PRE_COMMIT.split("run_checks.py", 1)[1]
    line = [x for x in IH.PRE_PUSH.splitlines() if "run_checks.py" in x][0]
    assert "--skip-if-passed=push" in line and "--impact" not in line and "--quick" not in line, line
    ok("커밋 = 영향 · 푸시 = 전체")


def p9_longest_first():
    print("[P9] 시작 순서 = 최근 기록상 오래 걸린 것부터 · 기록 없는 검사 맨 앞 · 결과 표시는 목록 순서(D-180 판정 그대로)")
    import csv
    with tempfile.TemporaryDirectory() as tmp:
        seen = Path(tmp) / "seen.txt"
        checks = []
        for name in ("짧음", "김", "새것", "중간"):
            p = Path(tmp) / f"{name}.py"
            p.write_text(f"open(r'{seen}', 'a', encoding='utf-8').write('{name}\\n')\n", encoding="utf-8")
            checks.append((name, str(p), True))
        saved = RC.LOCK_PATH
        RC.LOCK_PATH = Path(tmp) / "gate.lock"
        try:
            with RC.times_path().open("w", encoding="utf-8-sig", newline="") as f:
                w = csv.writer(f)
                w.writerow(RC._TIMES_HEAD)
                w.writerow(["2026-12-30 19:00:00", "x", "전체", "통과", "0", "9", "9", "3", "짧음=50.0;김=1.0;중간=5.0"])
                w.writerow(["2026-12-30 20:00:00", "x", "영향", "통과", "0", "9", "9", "3", "짧음=2.0;김=90.0"])
            res = RC.run_all(checks, 1)
        finally:
            RC.LOCK_PATH = saved
        assert seen.read_text(encoding="utf-8").split() == ["새것", "김", "중간", "짧음"], seen.read_text(encoding="utf-8")
        assert [r[0] for r in res] == ["짧음", "김", "새것", "중간"] and all(r[1] for r in res), res
    ok("새것 → 김(최근 90초) → 중간(5초) → 짧음(최근 2초) · 결과 목록 순서")


def scenarios():
    p1_changes()
    p2_pick_rules()
    p3_impact_select()
    p4_outside_regression_at_push()
    p5_records()
    p6_research_untracked()
    p7_doc_checks()
    p8_hook_body()
    p9_longest_first()
    p10_zero_code_checks()


def main():
    with tempfile.TemporaryDirectory() as lock_dir:
        RC.LOCK_PATH = Path(lock_dir) / "gate.lock"
        scenarios()
    print("회귀 게이트 자체 2부(커밋 = 영향 시험만·문서만 = 문서 검사·research 미추적·푸시 전체 D-493) 오프라인 검증 통과")


if __name__ == "__main__":
    main()
