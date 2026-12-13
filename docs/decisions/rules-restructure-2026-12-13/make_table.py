"""대조표 만들기·검사 ①② — 원본 줄 하나당 한 행(설계서 5-2 ①·⑦). 판정은 AI(아래 표), 프로그램은 행 수·문장 존재만 검사.

사용: py -3.12 make_table.py  → 같은 폴더 coupang-analytics.md 를 다시 쓰고 검사 결과를 출력
"""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
R = Path('D:/coupang-analytics')
BK = R / 'output/_backup/규칙재정의_20261213'
MEM = Path.home() / '.claude/projects/D--coupang-analytics/memory'
OUT = Path(__file__).with_name('coupang-analytics.md')
START = (R / 'docs/START.md').read_text(encoding='utf-8')
CLA = (R / 'CLAUDE.md').read_text(encoding='utf-8')
STATE = (R / 'STATE.md').read_text(encoding='utf-8')
old_cla = (BK / 'CLAUDE.md').read_text(encoding='utf-8').splitlines()
old_cr = (BK / 'docs/CURRENT_RULES.md').read_text(encoding='utf-8').splitlines()
old_st = (BK / 'STATE.md').read_text(encoding='utf-8').splitlines()
old_mem = sorted(p.name for p in (BK / 'memory').glob('*.md'))

# A. CLAUDE.md — (판정, 이동처·대응, 이동처에 있어야 할 문장들)
A = {
    3: ('이동 + 낡은 문구', "START 2절 제목 '옛 불변 정책 ①~⑥ · 소유자 2026-10-07·08 · 되돌림·완화 금지' · CLAUDE.md 새 3·4줄 = 위치 안내", ['옛 불변 정책 ①~⑥', '소유자 2026-10-07·08']),
    4: ('이동 + 전역 R8 환산(①) · 이동(②)', "START 2절 '메모리 색인'·'CLAUDE.md 200줄' 줄 · ②는 CLAUDE.md:32(현 :28)와 같은 뜻", ['1,500자 이하', '200줄·20KB 미만', '색인만+상세 별도 파일']),
    5: ('이동 + 전역 D-035(③ 9천 자 더함) · ④ 시작', "START 2절 '핸드오프'·'원장' 줄", ['STATE.md` 한 곳(repo 루트·100줄·9천 자 이하·세션마다 전체 덮어쓰기·새 handoff 문서 난립 금지']),
    6: ('이동(④)', "START 2절 '원장' 줄", ['D-번호 블록·추가 전용(기존 수정·삭제 금지', 'SUPERSEDED by D-xxx', 'RETIRED by D-xxx', '동결 아카이브']),
    7: ('낡은 문구(⑤ D-034 이전 세션 시작) → 새 문구', "START 2절 '세션 시작' 줄 · 옛 문장 = 이 표 원문", ['D-175', '자동 생성·직접 수정 금지', 'DECISIONS.md 전체는 읽지 않고 작업 관련 D번호·태그 원문만', '어긋나면 작업 전에 보고', 'git log/status']),
    8: ('이동(⑥)', "START 2절 '세션 종료' 줄 · 되돌림·완화 금지 = START 2절 제목", ['`/session-close`', '`[R{n}] 요약`', '되돌림·완화 금지', '전역 SSOT = `~/.claude/CLAUDE.md`']),
    38: ('유지 · 전역 승격 후보(비밀값 평문 금지)', 'CLAUDE.md 같은 줄', []),
    49: ('유지 + R4 예외 표시', 'CLAUDE.md 같은 줄 끝 `[예외: 전역 D-033 …]`', []),
    50: ('유지 + R4 예외 표시', 'CLAUDE.md 같은 줄 끝 · 현행판 21절 같은 뜻 줄에도 표시', []),
    54: ('유지 · fallback·응답 한국어 = 전역 CLAUDE.md 1·4절과 같은 뜻(삭제-중복 후보, 판매데이터 없음 = 고유라 줄째 유지)', 'CLAUDE.md 같은 줄', []),
    59: ('유지 · 경위(designs/CODE_HEALTH_PLAN.md:137 같은 뜻)', 'CLAUDE.md 같은 줄', []),
    60: ('유지 · 경위', 'CLAUDE.md 같은 줄', []),
    78: ('유지 · 경위(D-035·D-036·D-144 · 현행판 21절)', 'CLAUDE.md 같은 줄', []),
    86: ('유지 · 전역 승격 후보(하위 세션 = 보고하고 멈춤, 전역 START ⑤와 비슷)', 'CLAUDE.md 같은 줄', []),
}
EXTRA_C = {49: '[예외: 전역 D-033 — 정산 판정은 규칙으로 정해진 판정]', 50: '[예외: 전역 D-033 — 정산 판정은 규칙으로 정해진 판정]'}

out, bad = [], []
a = out.append
a('# 쿠팡 분석(D:\\coupang-analytics) 규칙 층 변환 대조표 — D-458 (2026-12-13, R270)')
a('')
a('- 근거: 전역 D-039 설계서 `D:\\claude-global\\docs\\plans\\work_system_20261211\\규칙체계_재정의_설계서.md` 5-2(174~213줄)·5-3 쿠팡 행(219줄)·9절 8단계(447줄) · 견본 `D:\\reviews\\docs\\plans\\rules_restructure_20261212\\`.')
a('- 원본(바꾸기 전) = `output\\_backup\\규칙재정의_20261213\\`(CLAUDE.md·STATE.md·docs\\CURRENT_RULES.md·memory\\ 98개·sha_before.txt). 이 표는 `make_table.py` 가 다시 만든다(판정 = AI, 검사 = 프로그램).')
a('- 설계서는 대조표를 `docs\\plans\\` 에 두라 했으나 이 저장소는 `docs/plans/` 가 git 밖(.gitignore:48)이라 `docs\\decisions\\` 관례(claudemd-move-2026-11-05.md 등)에 둠.')
a('')
a(f'## A. CLAUDE.md {len(old_cla)}줄 → 지금 {len(CLA.splitlines())}줄')
a('| 줄 | 내용(앞부분) | 판정 | 이동처·대응 |')
a('|---|---|---|---|')
for i, s in enumerate(old_cla, 1):
    j, dst, need = A.get(i, ('유지', 'CLAUDE.md 같은 줄', []))
    head = s[:40].replace('|', '/')
    a(f'| {i} | {head} | {j} | {dst} |')
    for n in need:
        if n not in START:
            bad.append(f'A{i}: START 에 없음 — {n}')
    if j.startswith('유지'):
        body = s.strip()
        if body and body not in CLA:
            bad.append(f'A{i}: 유지 줄이 CLAUDE.md 에 그대로 없음')
    if i in EXTRA_C and (s.strip() + ' ' + EXTRA_C[i]) not in CLA:
        bad.append(f'A{i}: R4 표시 없음')
a('')
a('## B. 현행판 → START (현행판 줄은 그대로 남김 · START = 사본)')
a('| 현행판 | 판정 | START |')
a('|---|---|---|')
heads = [(i, s) for i, s in enumerate(old_cr, 1) if s.startswith('## ')]
for i, s in heads:
    a(f'| :{i} {s[3:]} | 유지 + 색인 줄 | START 4절 `- :{i} …` |')
i21 = next(i for i, s in heads if s.startswith('## 21.'))
new_cr = (R / 'docs/CURRENT_RULES.md').read_text(encoding='utf-8').splitlines()
for k in range(i21 + 1, len(new_cr) + 1):
    line = new_cr[k - 1]
    if line.strip():
        a(f'| :{k} {line[:40]} | 사본(21절 전체 · 주입에서 잘리던 절) | START 3절 같은 줄 |')
        if line not in START:
            bad.append(f'B:{k} START 3절에 없음')
a("| :182 옛 '세션 시작 = STATE + 이 파일' | 낡은 문구 → '주입된 START·STATE(다시 안 읽음)·주제 작업 때 이 파일 그 절(전역 D-034)' + D-458 | 현행판:182·START 3절 |")
a("| :188 정산 '소유자 결정' 건(D-288) | R4 예외 표시 | 현행판:188·START 3절 |")
a('')
a(f'## C. STATE.md {len(old_st)}줄·{sum(len(x) + 1 for x in old_st):,}자 → {len(STATE.splitlines())}줄·{len(STATE):,}자')
a('| 줄 | 내용(앞부분) | 판정 | 이동처 |')
a('|---|---|---|---|')
for i, s in enumerate(old_st, 1):
    m = re.match(r'- (T-\d+) ', s)
    if m:
        j, dst = '압축(상태·제목만)', '원문 = 백업 STATE.md 같은 줄'
        if not re.search(rf'(^|[ ·-]){m.group(1)} \[', STATE, re.M):
            bad.append(f'C{i}: {m.group(1)} 없음')
    elif i == 1:
        j, dst = '유지(9천 자 더함)', 'STATE:1'
    elif i == 2:
        j, dst = '낡은 문구 고침(세션 시작 D-034)·R270', 'STATE:2'
    elif i == 3:
        j, dst = '압축(R269 요지)', 'STATE:4 · 원문 = 백업'
    elif i == 4:
        j, dst = '이동(완료 경과)', '백업 STATE.md:4'
    elif i in (5, 103, 105):
        j, dst = '유지(머리)', 'STATE 같은 머리'
    elif i == 104:
        j, dst = '압축(요지 3줄)', "STATE '미해결 이슈' · 원문 = 백업"
    elif i == 106:
        j, dst = '압축(4줄)', "STATE '주의' · 원문 = 백업"
    else:
        j, dst = '?', '?'
        bad.append(f'C{i}: 판정 없음')
    a(f'| {i} | {s[:40].replace("|", "/")} | {j} | {dst} |')
a('')
a(f'## D. 메모리 {len(old_mem)}파일(색인 포함)')
POINT = {'policy-memory-to-claudemd-200line.md': 'START 2절 · 전역 5절', 'respond-in-korean.md': '전역 1절',
         'no-silent-fallback-principle.md': '전역 4절 · CLAUDE.md:50', 'code-health-regression-gate.md': "CLAUDE.md '코드 건강 규칙'",
         'feedback-no-human-approval-queues.md': 'D-070·D-157 · CLAUDE.md:45'}
R9 = {'commit-with-design-and-memory.md', 'exe-packaging-deploy.md', 'ledger-scoped-tracking.md', 'login-block-session-first-circuit-breaker.md'}
a('| 파일 | 판정 | 이동처 | 메모리에 남는 것 |')
a('|---|---|---|---|')
full = (MEM / 'index-full.md').read_text(encoding='utf-8')
for f in old_mem:
    if f == 'MEMORY.md':
        a('| MEMORY.md | 이동(6,765자 → 1,500자 이하) | 원문 그대로 `index-full.md` | 주요 22개 링크 + 전체 목록 링크 |')
        continue
    if f in POINT:
        j, dst, keep = '위치 안내(전역·CLAUDE.md 같은 뜻)', POINT[f], "'현행 = …' 한 줄 + 원문 백업 경로"
    elif f.startswith(('handoff-', 'impl-')) or f.startswith('domain-design'):
        j, dst, keep = '유지(아카이브·경위)', '—', '그대로'
    else:
        j, dst, keep = '유지(사실·경위·위치 안내)', '—', '그대로'
    if f in R9:
        j += " · R9 '(사용자/소유자 지시)' 원문 없음 → 확인 목록"
    if f'({f})' not in full:
        bad.append(f'D: {f} 이 index-full 에 없음')
    if not (MEM / f).exists():
        bad.append(f'D: {f} 없어짐')
    a(f'| {f} | {j} | {dst} | {keep} |')
a('')
a('## E. 적용 전 규칙과 다른 점(뜻이 바뀌는 곳 — 모두 전역 승인 수치)')
a('1. 메모리 색인 30~50줄·초과분 CLAUDE.md 이관 → 1,500자 이하·초과분 `index-full.md`(전역 R8 · D-039).')
a('2. STATE 100줄 → 100줄 + 9천 자(전역 D-035).')
a("3. 세션 시작 'STATE+CURRENT_RULES 읽고' → 주입된 START·STATE 다시 안 읽음·주제 작업 때 현행판 그 절(전역 D-034). 첫 주입 = 현행판 두 조각(16,679자) → START(약 3,800자).")
a('4. R4: CLAUDE.md:49·50(현 :45·:46)·현행판 21절 D-288 줄에 `[예외: 전역 D-033 — 정산 판정은 규칙으로 정해진 판정]` 표시(뜻은 그대로).')
a('- 그 밖에 바뀐 규칙 없음.')
OUT.write_text('\n'.join(out) + '\n', encoding='utf-8', newline='\n')
rows_a = sum(1 for x in out if re.match(r'^\| \d+ \|', x))
print('검사① 행 수: A', len(old_cla), '/ C', len(old_st), '/ D', len(old_mem), '· 표 행(A+C)', rows_a, '= 원본', len(old_cla) + len(old_st))
print('검사② 문장 존재: 문제', len(bad))
for b in bad:
    print('  ', b)
