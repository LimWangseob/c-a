"""git 훅 설치/제거 — 회귀 게이트를 커밋/푸시에 자동 연결한다(버전관리 재설치용).

3계층(designs/CODE_HEALTH_PLAN.md §단계1):
  1) pre-commit  : **메모리 백업**(`sync_memory.py --stage`=외부 .claude 메모리를 docs/memory/ 로 미러링·스테이징,
                   세션·PC 바뀌어도 손실 방지) + **4묶음 알림**(코드 변경인데 DECISIONS.md 없으면 경고·비차단)
                   + 스테이징된 .py 문법 컴파일 + `run_checks.py --impact --skip-if-passed`(커밋될 변경에 걸린 검사만 · 문서만 =
                   문서 검사만 · 분석 못 하면 빠른 것 전부 · 같은 내용 통과 기록 있으면 건너뜀 · D-493 · tools/gate_select.py).
  2) pre-push    : **메모리 백업**(`sync_memory.py --stage` + 미커밋 메모리 변경이면 자동 커밋=push 때에도 손실 방지)
                   + `run_checks.py --skip-if-passed=push`(오프라인 게이트 전부 = 전체는 여기서 1번 · 올라갈 커밋 내용 전체 통과 기록
                   있으면 건너뜀 · research/ 미추적은 기록 무효 사유 아님 D-493 ②) + `check_complexity.py`(MI 회귀 차단·괴물함수 경고).

훅 본문은 이 파일이 유일 출처(SSOT)다. 새 PC/재설치:
    python tools/install_hooks.py            # 설치(.git/hooks/ 에 기록)
    python tools/install_hooks.py --uninstall
    python tools/install_hooks.py --status

훅을 건너뛰고 커밋해야 하면(응급) `git commit --no-verify`. 상시 우회는 금지(회귀 유입).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

_MARK = "# coupang-analytics-hook"   # 우리가 설치한 훅 식별(덮어쓰기/제거 판단)

PRE_COMMIT = f"""#!/bin/sh
{_MARK} pre-commit — 4묶음(메모리 백업+게이트+결정기록 알림). 재설치: python tools/install_hooks.py
set -e
# ① 메모리 백업 = 세션·PC 바뀌어도 손실 방지: 외부 .claude 메모리를 docs/memory/ 로 미러링해 이 커밋에 포함.
python tools/sync_memory.py --stage
# ② 4묶음 알림: 코드가 바뀌었는데 결정기록이 없으면 경고(확정사항 누락 방지·비차단).
code=$(git diff --cached --name-only --diff-filter=ACM -- 'src/*.py' 'ui/*.py' 'tools/*.py')
dec=$(git diff --cached --name-only -- docs/DECISIONS.md)
if [ -n "$code" ] && [ -z "$dec" ]; then
  echo "⚠ [4묶음] 코드 변경인데 docs/DECISIONS.md 갱신이 없습니다 — 확정사항이면 DECISIONS.md·designs/DESIGN.md·메모리도 이 커밋에 담으세요(commit-with-design-and-memory)."
fi
# ③ 회귀 게이트(커밋): 스테이징 .py 문법 + run_checks --impact(바뀐 파일에 걸린 검사만 · 문서만 = 문서 검사만 · D-493).
files=$(git diff --cached --name-only --diff-filter=ACM -- '*.py')
if [ -n "$files" ]; then
  python -m py_compile $files
fi
# 몇 초짜리 전역 커밋 검사(줄 수·코드와 입력 분리·이식 시험 기록)를 먼저 — 막힐 커밋이면 아래 2분 검사를 돌리지 않음.
quick="$HOME/.claude/hooks/linecap-commit.sh"
if [ -f "$quick" ]; then
  out=$(bash "$quick" 2>&1) || {{ printf "%s\\n" "$out"; echo "커밋 막힘 — 위 전역 검사(줄 수·입력 분리·이식 시험)를 먼저 고치세요. 회귀 게이트는 돌리지 않음"; exit 1; }}
fi
# 같은 내용이 이미 통과했으면(/session-close 게이트 등) 다시 돌리지 않음 — 내용이 다르면 그대로 검사(D-180).
# 전체(모든 검사)는 pre-push 에서 1번 — 영향 밖 회귀는 거기서 잡힘(D-493 ④).
python tools/run_checks.py --impact --skip-if-passed
"""

PRE_PUSH = f"""#!/bin/sh
{_MARK} pre-push — 4묶음(메모리 백업)+회귀 게이트(전체)+품질. 재설치: python tools/install_hooks.py
set -e
refs=$(cat)   # 올라갈 ref 목록(표준입력) — 아래 게이트 건너뛰기 판정에 씀
# ① 메모리 백업 = push 때에도 손실 방지: 외부 .claude 메모리를 docs/memory/ 로 미러링·스테이징.
python tools/sync_memory.py --stage
# 메모리가 바뀌었는데 커밋 안 된 채 push 하려는 경우 → 자동 커밋(무손실). --no-verify 로 재귀 방지(게이트는 아래서 실행).
if ! git diff --cached --quiet -- docs/memory 2>/dev/null; then
  git commit -m "메모리 스냅샷 자동 동기화(pre-push)" --no-verify
  echo "⚠ [4묶음] 미커밋 메모리 변경을 자동 커밋했습니다 — 방금 push 에는 포함 안 됨. 완료 후 'git push' 를 한 번 더 실행하세요."
fi
# ② 회귀 게이트(전체)+품질. 올라갈 커밋 내용이 이미 전체 통과했으면 건너뜀(D-180).
printf '%s\\n' "$refs" | python tools/run_checks.py --skip-if-passed=push
python tools/check_complexity.py
"""

HOOKS = {"pre-commit": PRE_COMMIT, "pre-push": PRE_PUSH}


def _hooks_dir() -> Path:
    try:
        out = subprocess.run(["git", "rev-parse", "--git-path", "hooks"],
                             cwd=str(ROOT), capture_output=True, text=True, check=True)
        p = Path(out.stdout.strip())
    except Exception:
        p = ROOT / ".git" / "hooks"
    if not p.is_absolute():
        p = ROOT / p
    return p


def _is_ours(path: Path) -> bool:
    return path.exists() and _MARK in path.read_text(encoding="utf-8", errors="replace")


def install() -> int:
    hooks = _hooks_dir()
    hooks.mkdir(parents=True, exist_ok=True)
    for name, body in HOOKS.items():
        path = hooks / name
        if path.exists() and not _is_ours(path):
            print(f"  ⚠ {name}: 기존(우리 것 아님) 훅 존재 → 건드리지 않음. 수동 병합 필요: {path}")
            continue
        path.write_text(body, encoding="utf-8", newline="\n")
        path.chmod(0o755)
        print(f"  ✅ 설치: {path}")
    print("완료 — 이제 커밋 시 바뀐 파일에 걸린 검증(문서만 = 문서 검사), 푸시 시 전체+품질 게이트가 자동으로 돕니다.")
    print("(응급 우회: git commit --no-verify — 상시 사용 금지)")
    return 0


def uninstall() -> int:
    hooks = _hooks_dir()
    for name in HOOKS:
        path = hooks / name
        if _is_ours(path):
            path.unlink()
            print(f"  🗑 제거: {path}")
        elif path.exists():
            print(f"  · {name}: 우리 훅 아님 → 유지")
        else:
            print(f"  · {name}: 없음")
    return 0


def status() -> int:
    hooks = _hooks_dir()
    print(f"훅 폴더: {hooks}")
    for name in HOOKS:
        path = hooks / name
        state = "설치됨(우리 것)" if _is_ours(path) else ("있음(다른 훅)" if path.exists() else "없음")
        print(f"  {name}: {state}")
    return 0


def main() -> int:
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--uninstall":
        return uninstall()
    if arg == "--status":
        return status()
    return install()


if __name__ == "__main__":
    raise SystemExit(main())
