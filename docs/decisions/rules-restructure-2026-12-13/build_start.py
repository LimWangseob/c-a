"""쿠팡 분석 START 만들기 — 현행판 줄은 글자 그대로 가져온다(이동만, 전역 설계서 5-1·5-2 ⑥ · D-458).

사용: py -3.12 build_start.py [출력 START.md(기본 D:/coupang-analytics/docs/START.md)]
2절 = 옛 CLAUDE.md '불변 정책' ①~⑥(소유자 2026-10-07·08)을 옮긴 줄 — 대조표 A절 3~8행.
3절 = 옛 CLAUDE.md '상시 규칙'·'병렬 개발' 줄을 같은 뜻으로 줄여 옮긴 줄(D-459 · 원문 = 대조표 `claudemd-slim.md`·CONSTRAINTS·PARALLEL_DEV 끝 절).
4절 = 현행판 '21. 개발·검증·세션 운영' 절 전체(주입에서 잘리던 절).
"""
import re
import sys
from pathlib import Path

R = Path('D:/coupang-analytics')
CR = (R / 'docs/CURRENT_RULES.md').read_text(encoding='utf-8').splitlines()
DEC = '\n'.join(p.read_text(encoding='utf-8') for p in [*sorted((R / 'docs/decisions').glob('DECISIONS_*.md')), R / 'docs/DECISIONS.md'])  # 옛 부분 + 최근(D-069)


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


STANDING = [  # 옛 CLAUDE.md 줄 → 같은 뜻 줄임(D-459 · 줄 번호·원문 = 대조표 claudemd-slim.md)
    '- ⛔로그인 = 실제 Chrome + CDP 자동입력만(HTTP 폼-POST 위장 도입 금지) · 완료 = 윙 대시보드 URL AND `KEYCLOAK_IDENTITY` 쿠키(`seller-uid`·URL 단독 판정 금지)',
    '- ⛔비번: 거부된 값 24시간 안 넣음 · 같은 값 2일 거부 = 값 바뀔 때까지 안 넣음(D-460 · 위탁계정 5회 오류=잠금·앱 재실행·정산 포함) · 매 실행 현재 대장 값·앞뒤 공백 뗌 · 줄마다 다를 때만 최대 2회 · 평문 = 공유 파일·git·출력물 금지(DPAPI `credstore`) · 관리대장 로컬 백업 안 함(평문 비번)',
    '- ⛔프록시 = 비로그인 공개검색만(로그인·판매수집·정산 절대 미적용) · fail-closed(직접연결 우회 금지)',
    '- ⛔순위 = 반자동만(보이는 창·앱이 타이핑+Enter·화면만 읽음·offscreen 폐기) · 간격 45~75초(35~55 IP 태움·한 번에 낮추지 말 것) · `rank_browser`·로그인 브라우저 동시 개방 금지',
    '- 2차인증/CAPTCHA = 사람 · 지문/TLS 위조 = 하드 금지 아님·소유자 판단(Claude 일방 금지 말 것 · 고위험 TLS/JA3·`_abck` 재생 = 별도 협의)',
    '- 라이브 로그인/판매수집 = 사무실만 · 전체실행·무인 `--auto` = ①반자동 → ②키워드선정 → ③반자동 · ⛔무인 강제종료 금지(①②③+재고 역기록 완주 후 종료)',
    '- ⛔`output/`·`data/`·`config.json` 삭제 금지 · ⚠계정 삭제 = 되돌릴 수 없음(대장 줄 사라짐·계정 줄 전부 숨김 = 결과 이력 완전 삭제 · 정지 = 계정아이디 취소선 · 판매중지면 유지) · 판매데이터 없음 = 정상',
    '- ⛔사람 승인 대기열 금지 — 근거 남기는 자동 판단(글자 규칙→쿠팡 데이터→AI) [예외: 전역 D-033 — 정산 판정은 규칙으로 정해진 판정] · ⛔결과 맞추려고 계정·상품·금액 조건 코딩 금지(판정표 파일 D-229 · 소유자에게 묻지 않고 일반 규칙 D-410)',
    "- ⛔정산 '소유자 결정' 건(산식·나누기·공제 배정·대조 방법) = 하위 세션은 후보만 보고 [예외: 전역 D-033 — 정산 판정은 규칙으로 정해진 판정]",
    "- ⛔배포 zip·결과 구글시트 반영 = 통제 세션만(소유자 2026-10-21 '일원화') · 다른 세션은 코드→게이트→master 푸시→통제 세션 알림까지·제안도 금지",
]

out: list[str] = []
a = out.append
a('# START — coupang-analytics (주입 요약, 5천 자 이하)')
a('')
a('세부 = 현행판 `docs/CURRENT_RULES.md`(5 색인의 그 절만)·원장 `docs/DECISIONS.md`(관련 D번호만)·`CLAUDE.md` = 위치·게이트. 이 파일은 `docs/decisions/rules-restructure-2026-12-13/build_start.py` 로 다시 만든다(직접 고치지 않음).')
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
a('## 3 상시 규칙 (옛 CLAUDE.md 줄임 · D-459)')
for s in STANDING:
    a(s)
a('')
a('## 4 개발·검증·세션 운영 (현행판 21절 그대로)')
i = next(n for n, h in heads() if h.startswith('21.'))
for n in range(i + 1, len(CR) + 1):
    if CR[n - 1].startswith('## '):
        break
    if CR[n - 1].strip():
        a(CR[n - 1])
a('')
a('## 5 현행판 절 색인(줄)')
for n, h in heads():  # 한 항목 한 줄 `- :줄 …` = decisions-index.py --check ⑤가 읽는 모양
    a(f'- :{n} {h} — {gist(h)}')
a('')
a('## 6 최근 확정 5개')
last = max(int(n) for n in re.findall(r'^### D-(\d+) ', DEC, re.M))
for d in range(last - 4, last + 1):
    a(f'- D-{d} {title(d)}')

text = '\n'.join(out) + '\n'
dst = Path(sys.argv[1]) if len(sys.argv) > 1 else R / 'docs/START.md'
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(text, encoding='utf-8', newline='\n')
print('글자 수', len(text), '줄', len(out))
