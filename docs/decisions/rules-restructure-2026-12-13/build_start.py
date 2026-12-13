"""쿠팡 분석 START 만들기 — 현행판 줄은 글자 그대로 가져온다(이동만, 전역 설계서 5-1·5-2 ⑥ · D-458).

사용: py -3.12 build_start.py [출력 START.md(기본 D:/coupang-analytics/docs/START.md)]
2절 = 옛 CLAUDE.md '불변 정책' ①~⑥(소유자 2026-10-07·08)을 옮긴 줄 — 대조표 A절 3~8행.
3절 = 현행판 '21. 개발·검증·세션 운영' 절 전체(주입에서 잘리던 절).
"""
import re
import sys
from pathlib import Path

R = Path('D:/coupang-analytics')
CR = (R / 'docs/CURRENT_RULES.md').read_text(encoding='utf-8').splitlines()
DEC = (R / 'docs/DECISIONS.md').read_text(encoding='utf-8')


def heads():
    return [(i + 1, s[3:]) for i, s in enumerate(CR) if s.startswith('## ')]


GIST = {
    '1.': '비번 24시간·정산 후보·샵마인 동기화·계정 정지',
    '2.': '반자동·45~75초·프록시·VID·재는 날·순서',
    '3.': 'AI 매칭·VID 고정·노출명 출처',
    '4.': '대장 못 읽으면 중단·날짜 칸·키워드 역머지',
    '5.': '그로스 재고·회사보유재고·재고현황',
    '6.': '시작일·일자 칸 색',
    '7.': '첫 시트·판매분석만·관리 상품',
    '8.': '00:10·08:00 아침 보충·run_stages',
    '9.': '회차·①대기·오류 3번',
    '10.': '100% 받기·기간·광고·윙 화면 조회만',
    '11.': '증빙 원본·덮개 닫기',
    '12.': '끝전만·지급일·70/30·공제',
    '13.': '대상·관리 몫·정액 3종',
    '14.': '1쪽 식·위탁자용·배치·검산',
    '15.': '추정 금지·예정분 나누기',
    '16.': '계약 1건 1장·상품군 배정',
    '17.': '판정 문구',
    '18.': '로그인 확인·정산 받기',
    '19.': '06:00·최근 7일',
    '20.': 'zip·업데이트·output 전달',
    '21.': '핸드오프·게이트·검증·통제 세션',
}


def gist(name: str) -> str:
    key = name.split(' ')[0]
    return GIST[key] if key in GIST else sys.exit(f'요지 없음: {name}')


def title(d: int) -> str:
    m = re.search(rf'^### D-{d} (?:\[[A-Z0-9_]+\])+ (.+?) \(20', DEC, re.M)
    return m.group(1) if m else sys.exit(f'D-{d} 없음')


out: list[str] = []
a = out.append
a('# START — coupang-analytics (주입 요약, 5천 자 이하)')
a('')
a('세부 = 현행판 `docs/CURRENT_RULES.md`(4 색인의 그 절만)·원장 `docs/DECISIONS.md`(관련 D번호만)·상시 규칙 = `CLAUDE.md`. 이 파일은 `docs/decisions/rules-restructure-2026-12-13/build_start.py` 로 다시 만든다(직접 고치지 않음).')
a('')
a('## 1 목표·위치')
a('- 관리 쿠팡 계정 상품별×일자별 지표 수집 → 결과 엑셀·구글시트 + 정산 받기·위탁정산서(R0 · Windows exe). 실행 `python ui/app_qt.py` · 운용 = 운용 PC 무인 00:10')
a('- 규칙 층 = 전역 `~/.claude/CLAUDE.md` → 이 START → 현행판 그 절 → 원장 · 핸드오프 = `STATE.md` · 결정 = `docs/DECISIONS.md` · 금지 = 전역 FORBIDDEN `[프로젝트:coupang-analytics]`(주입)')
a('')
a('## 2 세션 시작·기록·종료 (옛 불변 정책 ①~⑥ · 소유자 2026-10-07·08 · 되돌림·완화 금지)')
a('- 세션 시작 = 주입된 START·STATE는 다시 읽지 않음(잘린 부분만 파일) → `git log/status` 대조 3줄 요약 → 착수(전역 D-034) · 주제 작업 = 현행판 그 절(정책 바뀌는 커밋에서 그 주제 줄 함께 고침 D-175) · 색인 `docs/DECISIONS_INDEX.md`(자동 생성·직접 수정 금지)는 검색용 · DECISIONS.md 전체는 읽지 않고 작업 관련 D번호·태그 원문만 · 현재 코드와 어긋나면 작업 전에 보고 [옛 ⑤]')
a('- 원장 = `docs/DECISIONS.md` D-번호 블록·추가 전용(기존 수정·삭제 금지·뒤집으면 새 항목+`SUPERSEDED by D-xxx`·대체 없는 폐기는 `RETIRED by D-xxx`·전환 전 한 줄은 `docs/decisions/` 동결 아카이브) [옛 ④]')
a('- 핸드오프 = `STATE.md` 한 곳(repo 루트·100줄·9천 자 이하·세션마다 전체 덮어쓰기·새 handoff 문서 난립 금지 · 옮긴 경과 원문 = `output/_backup/` 새 폴더) [옛 ③ · 9천 자 = 전역 D-035]')
a('- 메모리 색인 `MEMORY.md` = 1,500자 이하(초과분 = 메모리 `index-full.md`) [옛 ① 30~50줄·초과분 CLAUDE.md → 전역 R8] · `CLAUDE.md` 200줄·20KB 미만(초과 시 색인만+상세 별도 파일·이동만) [옛 ②]')
a('- 세션 종료 = `/session-close` · 커밋 = `[R{n}] 요약` [옛 ⑥] · 전역 SSOT = `~/.claude/CLAUDE.md` 5절')
a('')
a('## 3 개발·검증·세션 운영 (현행판 21절 그대로)')
i = next(n for n, h in heads() if h.startswith('21.'))
for n in range(i + 1, len(CR) + 1):
    if CR[n - 1].startswith('## '):
        break
    if CR[n - 1].strip():
        a(CR[n - 1])
a('')
a('## 4 현행판 절 색인(줄)')
for n, h in heads():  # 한 항목 한 줄 `- :줄 …` = decisions-index.py --check ⑤가 읽는 모양
    a(f'- :{n} {h} — {gist(h)}')
a('')
a('## 5 최근 확정 5개')
last = max(int(n) for n in re.findall(r'^### D-(\d+) ', DEC, re.M))
for d in range(last - 4, last + 1):
    a(f'- D-{d} {title(d)}')

text = '\n'.join(out) + '\n'
dst = Path(sys.argv[1]) if len(sys.argv) > 1 else R / 'docs/START.md'
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(text, encoding='utf-8', newline='\n')
print('글자 수', len(text), '줄', len(out))
