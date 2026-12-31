"""커밋 게이트 검사 고르기(D-493 ①④) — 커밋될 변경(스테이징)을 보고 run_checks 가 돌릴 검사를 스스로 고른다.

    python tools/run_checks.py --impact --skip-if-passed      # pre-commit 이 부름(`--no-verify` 아님 · 검사를 고를 뿐)

종류(시간 기록 '종류' 칸):
  문서 = 바뀐 파일이 전부 .md(STATE·원장·질문 장부·색인·메모리 사본) → 문서 검사만(아래 doc_checks) · 코드 검사 0종
  영향 = 바뀐 .py 마다 영향 분석(`~/.claude/hooks/impact.py` analyze)에 걸린 검사만 — CHECKS 중 quick=True(D-352).
         영향 결과의 시험 부품(part 파일 등)은 그것을 import 하는 CHECKS 스크립트로 바꿔 센다(import 그래프).
  빠른 = 분석할 수 없는 변경 → 예전 커밋 게이트(빠른 검사 전부) + 사유 출력: .py·.md 아닌 파일 · 지운(옮긴) .py ·
         impact.py 없음·분석 오류(조용히 넘기지 않음 — 사유를 늘 보임 · 전역 D-049).
전체 검사(CHECKS 전부)는 푸시 때 1번(pre-push `--skip-if-passed=push`) — 영향 밖 회귀는 거기서 잡힌다(D-493 ④).

영향 분석은 git 추적 .py 만 본다(`py_files` 를 이 모듈이 읽은 impact 사본에서만 바꿔 끼움 · 전역 도구 파일은 그대로):
impact.py 기본은 output/ 사본 .py 2천여 개까지 훑어 파일마다 6~9초 → 추적 파일만 0.3~0.7초(12-30 실측).
import 그래프 캐시는 `.git/gate-impact/` 에 따로 둔다(편집 훅이 쓰는 `.ledgers/importgraph.json` 을 덮지 않음).
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_stamp as CS  # noqa: E402

HOOKS = Path(os.environ.get("GATE_HOOKS_DIR") or Path.home() / ".claude" / "hooks")   # 전역 도구 폴더(시험은 바꿔 씀)
DOC_SUFFIXES = (".md",)
TEST_PREFIXES = ("verify_", "pin_", "simulate_", "test_")
# 원장 형식 검사(decisions-index --check)를 부르는 문서 — 결정·현행판·START·금지·STATE·색인
LEDGER_DOCS = ("STATE.md", "docs/DECISIONS.md", "docs/DECISIONS_INDEX.md", "docs/CURRENT_RULES.md", "docs/START.md",
               "docs/FORBIDDEN.md")
LEDGER_DIRS = ("docs/decisions/",)
# 이식 시험(전역 portcheck — 커밋 때 따로 막음)이 맡는 파일 = 영향 고르기에서 뺌(이것 때문에 빠른 전부로 넓히지 않음)
PORT_DEFINE, PORT_DIR = "docs/port.toml", "tests/port/"
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class Pick(NamedTuple):
    kind: str            # 문서 · 영향 · 빠른
    checks: list         # CHECKS 항목(표시명, 스크립트, quick)
    notes: list[str]     # 고른 까닭(출력용)


def hook_env(root: Path) -> dict:
    """커밋 훅 안이면 git 이 넘긴 인덱스(`git commit <파일>` 의 임시 인덱스 포함)를 쓰는 환경.
    GIT_INDEX_FILE 이 root 의 git 폴더 밖(다른 저장소 훅 · 시험의 미끼)이면 버린다 — D-180 ⑤와 같은 이유."""
    env = CS.clean_env()
    idx = os.environ.get("GIT_INDEX_FILE")
    if not idx:
        return env
    try:
        gd = Path(CS._git(root, ["rev-parse", "--absolute-git-dir"])).resolve()
    except (subprocess.CalledProcessError, OSError):
        return env
    p = Path(idx)
    p = (p if p.is_absolute() else Path.cwd() / p).resolve()
    if gd == p.parent or gd in p.parents:
        env["GIT_INDEX_FILE"] = str(p)
    return env


def _git(root: Path, args: list[str], env: dict) -> str:
    out = subprocess.run(["git", *args], cwd=str(root), env=env, capture_output=True, text=True, encoding="utf-8",
                         errors="replace", check=True, creationflags=_NO_WINDOW)
    return out.stdout


def changes(root: Path) -> list[tuple[str, str]]:
    """커밋될 변경 [(상태 A·M·D·T, 경로)] — HEAD 와 커밋 인덱스의 차이(옮김은 지움+새로 · 메모리 사본 포함)."""
    out = _git(root, ["diff", "--cached", "--name-status", "-z", "--no-renames"], hook_env(root))
    parts = [x for x in out.split("\0") if x]
    return [(parts[i], parts[i + 1]) for i in range(0, len(parts) - 1, 2)]


def is_doc(path: str) -> bool:
    return path.lower().endswith(DOC_SUFFIXES)


def is_port(path: str) -> bool:
    """이식 시험 정의·입력(.py 는 빼지 않음)."""
    return path == PORT_DEFINE or (path.startswith(PORT_DIR) and not path.endswith(".py"))


def is_test_part(path: str) -> bool:
    """시험 부품(verify_*_part·_common 등) — 영향 결과에 있으면 그것을 import 하는 CHECKS 스크립트를 고른다.
    시험 아닌 파일(src 등)이 문자열·이름만 겹쳐 걸린 경우는 그 파일의 시험까지 넓히지 않는다(12-30 실측: 넓히면 44종 중
    35~41종이라 줄지 않음 · 바뀐 파일을 import 하는 검사는 import 그래프로 이미 들어감)."""
    return Path(path).name.startswith(TEST_PREFIXES)


def load_impact(path: Path | None = None):
    """impact.py 를 이 게이트 전용 사본으로 읽음(sys.modules 에 안 넣음 · 같은 폴더 ledger.py 를 씀)."""
    path = path or HOOKS / "impact.py"
    if not path.is_file():
        raise FileNotFoundError(f"{path} 없음")
    if str(path.parent) not in sys.path:
        sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("_gate_impact", str(path))
    if spec is None or spec.loader is None:
        raise ImportError(f"{path} 읽기 못 함")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _rel(root: Path, script: str) -> str:
    p = Path(script)
    p = p if p.is_absolute() else root / p
    try:
        return p.resolve().relative_to(root).as_posix()
    except ValueError:
        return p.as_posix()


def _cannot(changed: list[tuple[str, str]]) -> str | None:
    """영향 분석으로 못 고르는 변경이 있으면 그 까닭."""
    other = [p for s, p in changed if not is_doc(p) and not is_port(p) and not p.endswith(".py")]
    if other:
        return f".py·.md 아닌 파일 {len(other)}개({', '.join(other[:3])}{' 외' if len(other) > 3 else ''})"
    gone = [p for s, p in changed if p.endswith(".py") and s not in ("A", "M")]
    if gone:
        return f"지우거나 옮긴(종류 바뀐) .py {len(gone)}개({', '.join(gone[:3])})"
    return None


def pick(root: Path, changed: list[tuple[str, str]], checks: list, impact=None) -> Pick:
    root = root.resolve()
    quick = [c for c in checks if c[2]]
    if all(is_doc(p) for _, p in changed):
        return Pick("문서", [], [f"문서만 바뀜({len(changed)}개) → 코드 검사 0종 · 문서 검사만(D-493 ①)"])
    why = _cannot(changed)
    if why:
        return Pick("빠른", quick, [f"⚠ {why} → 영향 분석 못 함 · 빠른 검사 전부({len(quick)}종)"])
    pys = [p for s, p in changed if p.endswith(".py")]
    try:
        hits, notes = _impacted(root, impact or load_impact(), pys, quick)
    except Exception as e:                     # 분석 실패 = 넓게(빠른 전부) · 사유 출력
        return Pick("빠른", quick, [f"⚠ 영향 분석 못 함({type(e).__name__}: {e}) → 빠른 검사 전부({len(quick)}종)"])
    chosen = [c for c in quick if _rel(root, c[1]) in hits]
    notes.append(f"영향 검사 {len(chosen)}종 / 빠른 {len(quick)}종 — 나머지·전체는 푸시 때 1번(D-493 ④)")
    return Pick("영향", chosen, notes)


def _impacted(root: Path, mod, pys: list[str], quick: list) -> tuple[set[str], list[str]]:
    tracked = sorted((root / n).resolve() for n in _git(root, ["ls-files", "-z", "--", "*.py"], hook_env(root)).split("\0") if n)
    for p in pys:                              # 커밋될 파일은 꼭 넣음(스테이징 안 된 새 파일 방지)
        if (root / p).resolve() not in tracked:
            tracked.append((root / p).resolve())
    mod.py_files = lambda _root: tracked       # 이 사본에서만 — 추적 .py 만 훑음(위 머리말)
    cache = CS._git_path(root, "gate-impact")
    graph = mod.build_graph(root, tracked, cache)
    scripts = {_rel(root, c[1]) for c in quick}
    users: dict[str, set[str]] = {}            # 파일 → 그 파일을 (간접) import 하는 CHECKS 스크립트

    def checks_using(f: str) -> set[str]:
        if f not in users:
            users[f] = {d for d, _ in mod.dependents(graph, f) if d in scripts}
        return users[f]

    hits, notes = set(), []
    for p in pys:
        res = mod.analyze(root, str((root / p).resolve()), cache)
        got = set()
        for f in set(res["reasons"]) | {p}:
            if f in scripts:
                got.add(f)
            elif f == p or is_test_part(f):    # 바뀐 파일 자신 · 시험 부품 → 그것을 import 하는 CHECKS 스크립트
                got |= checks_using(f)
        if res.get("partial"):
            notes.append(f"⚠ {p} 영향 분석 부분 결과: {res['partial'][0]}")
        notes.append(f"{p} → {len(got)}종")
        hits |= got
    return hits, notes


# ---------- 문서 검사(D-493 ①) ----------

def _run_tool(root: Path, script: Path, args: list[str]) -> tuple[int, str]:
    env = {**hook_env(root), "PYTHONUTF8": "1"}
    p = subprocess.run([sys.executable, str(script), *args], cwd=str(root), env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", creationflags=_NO_WINDOW)
    return p.returncode, ((p.stdout or "") + (p.stderr or "")).strip()


def _linecap_hooked(root: Path) -> bool:
    try:
        return bool(CS._git(root, ["config", "--get", "hook.linecap.command"]))
    except (subprocess.CalledProcessError, OSError):
        return False


def doc_checks(root: Path, changed: list[tuple[str, str]]) -> tuple[bool, list[str]]:
    """① 줄 수 상한(전역 D-068 · 막음) ② 원장 형식(decisions-index --check · 감지만 = 경고, 전역 D-002).
    줄 수는 git 설정 훅 linecap 이 같은 커밋에서 이미 돌면 다시 안 돌림(같은 검사 두 번 금지) — 없으면 여기서 돌림."""
    ok = True
    lines: list[str] = []
    if not changed:
        return ok, lines
    if _linecap_hooked(root):
        lines.append("줄 수 상한 = git 설정 훅 linecap 이 이 커밋에서 검사(전역 D-068)")
    elif (HOOKS / "linecap.py").is_file():
        rc, out = _run_tool(root, HOOKS / "linecap.py", ["check", "--repo", str(root)])
        if rc == 2 and "커밋을 막음" in out:
            ok = False
        lines.append(f"줄 수 상한(linecap check) {'❌ 막힘' if not ok else '통과'}" + (f"\n{out}" if out else ""))
    else:
        lines.append(f"⚠ 줄 수 상한 검사 못 함 — linecap 설정 훅도 {HOOKS / 'linecap.py'} 도 없음")
    if any(p in LEDGER_DOCS or p.startswith(LEDGER_DIRS) for _, p in changed):
        tool = HOOKS / "decisions-index.py"
        if not tool.is_file():
            lines.append(f"⚠ 원장 형식 검사 못 함 — {tool} 없음")
        else:
            rc, out = _run_tool(root, tool, [str(root), "--check"])
            if rc == 0:
                lines.append("원장 형식(decisions-index --check) 이상 없음")
            else:
                lines.append(f"⚠ 원장 형식 알림(감지만 · 커밋은 막지 않음 · 전역 D-002) 끝 코드 {rc}:\n{out}")
    return ok, lines
