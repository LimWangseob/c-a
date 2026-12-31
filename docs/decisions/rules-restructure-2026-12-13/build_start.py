"""쿠팡 분석 START 만들기 — 현행판 줄은 글자 그대로 가져온다(이동만, 전역 설계서 5-1·5-2 ⑥ · D-458·D-479).

사용(저장소 맨 위에서): py -3.12 docs/decisions/rules-restructure-2026-12-13/build_start.py --input . --output docs
입력 = <input>/docs/의 start_text.toml(1~3절 글·절 요지)·CURRENT_RULES.md(4·5절)·DECISIONS.md와 decisions/DECISIONS_*.md(6절).
결과 = <output>/START.md, 실행 기록 = <output>/logs/(공통 로그 전역 D-084 — runlog.py 는 ~/.claude/hooks/runlog.py 사본).
"""
import argparse
import re
import tomllib
from pathlib import Path

import runlog


def read(path: Path) -> str:
    return path.read_text(encoding='utf-8')


def title(ledger: str, number: int) -> str:
    """결정 제목의 첫 마디(긴 제목이 글자 상한을 넘김 D-479)."""
    m = re.search(rf'^### D-{number:03d} (?:\[[A-Z0-9_]+\])+ (.+?) \(20', ledger, re.M)
    if not m:
        raise ValueError(f'D-{number:03d} 제목을 원장에서 못 찾음')
    return m.group(1).split(' · ')[0]


def section(rules: list[str], start: int) -> list[str]:
    """현행판 start 줄(1부터) 제목 아래 그 절의 글."""
    found: list[str] = []
    for line in rules[start:]:
        if line.startswith('## '):
            break
        if line.strip():
            found.append(line)
    return found


def build(run: runlog.Run, docs: Path) -> tuple[str, bool]:
    text = tomllib.loads(read(docs / 'start_text.toml'))
    rules = read(docs / 'CURRENT_RULES.md').splitlines()
    ledger = '\n'.join(read(p) for p in [*sorted((docs / 'decisions').glob('DECISIONS_*.md')), docs / 'DECISIONS.md'])  # 옛 부분 + 최근(D-069)
    heads = [(i, s[3:]) for i, s in enumerate(rules, 1) if s.startswith('## ')]
    numbers = sorted({int(n) for n in re.findall(r'^### D-(\d+) ', ledger, re.M)})
    recent = numbers[-text['recent']:]  # 원장에 있는 번호만(비워 둔 후보 번호 건너뜀 · 12-31 D-505)
    run.received(len(heads) + len(recent))

    index = []
    for line, name in heads:  # 한 항목 한 줄 `- :줄 …` = decisions-index.py --check ⑤가 읽는 모양
        gist = text['gist'].get(name.split(' ')[0])
        if gist is None:
            raise ValueError(f'요지 없음: {name} — start_text.toml [gist]에 추가')
        index.append(f'- :{line} {name} — {gist}')
        run.done((line, name), index[-1])
    decided = []
    for number in recent:
        decided.append(f'- D-{number:03d} {title(ledger, number)}')
        run.done(number, decided[-1])

    where = [line for line, name in heads if name.startswith(text['rules_section'])]
    if len(where) != 1:
        raise ValueError(f'현행판에 {text["rules_section"]} 절이 {len(where)}개')
    out = [*text['head'].rstrip('\n').split('\n'), '',
           '## 4 개발·검증·세션 운영 (현행판 21절 그대로)', *section(rules, where[0]), '',
           '## 5 현행판 절 색인(줄)', *index, '', f'## 6 최근 확정 {len(decided)}개', *decided]
    result = '\n'.join(out) + '\n'
    unused = sorted(set(text['gist']) - {name.split(' ')[0] for _, name in heads})
    checks = [('글자 수가 상한 안', f'{len(result)} / {text["max_chars"]}', len(result) <= text['max_chars']),
              ('안 쓰인 요지 없음', unused, not unused)]
    for check in checks:
        run.check(*check)
    return result, all(ok for *_, ok in checks)


def main() -> None:
    ap = argparse.ArgumentParser(description='START.md 만들기')
    ap.add_argument('--input', type=Path, required=True, help='저장소 맨 위 폴더')
    ap.add_argument('--output', type=Path, required=True, help='START.md 를 둘 폴더')
    args = ap.parse_args()
    with runlog.start('START 만들기', 'D-479', args.output) as run:
        result, good = build(run, args.input / 'docs')
        if good:  # 검산이 틀리면 옛 START 를 그대로 둔다
            (args.output / 'START.md').write_text(result, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
