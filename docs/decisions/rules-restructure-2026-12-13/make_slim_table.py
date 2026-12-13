"""CLAUDE.md 줄이기(D-459) 대조표 만들기·검사 ①② — 원본 줄 하나당 한 행. 판정은 AI(아래 표), 프로그램은 행 수·문장 존재만 검사.

사용: py -3.12 make_slim_table.py → 같은 폴더 claudemd-slim.md 를 다시 쓰고 검사 결과를 출력(실패 있으면 exit 1)
원본 = output/_backup/규칙재정의2_CLAUDEmd_20261213/CLAUDE.md (바꾸기 전 87줄)
"""
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
R = Path('D:/coupang-analytics')
BK = R / 'output/_backup/규칙재정의2_CLAUDEmd_20261213'
OUT = Path(__file__).with_name('claudemd-slim.md')
FORB = Path('D:/claude-global/docs/FORBIDDEN.md')  # 읽기만


def rd(p):
    return Path(p).read_text(encoding='utf-8')


DOC = {
    'CLAUDE.md': rd(R / 'CLAUDE.md'),
    'START': rd(R / 'docs/START.md'),
    'CURRENT_RULES': rd(R / 'docs/CURRENT_RULES.md'),
    'CONSTRAINTS': rd(R / 'docs/CONSTRAINTS.md'),
    'CODE_HEALTH_PLAN': rd(R / 'designs/CODE_HEALTH_PLAN.md'),
    'PARALLEL_DEV': rd(R / 'docs/PARALLEL_DEV.md'),
    'ARCHITECTURE': rd(R / 'docs/ARCHITECTURE.md'),
    'FORBIDDEN': rd(FORB),
}
old = rd(BK / 'CLAUDE.md').splitlines()

# 원문 그대로 옮긴 범위 → 문서(끝 절 '옛 CLAUDE.md … 원문')
VERBATIM = [((6, 14), 'ARCHITECTURE'), ((30, 50), 'CONSTRAINTS'), ((52, 71), 'CODE_HEALTH_PLAN'),
            ((73, 83), 'PARALLEL_DEV'), ((85, 87), 'ARCHITECTURE')]

# 줄 → (판정, 이동처·대응, [(문서, 있어야 할 문장)…]) — 판정 = AI
S = 'START'
C = 'CLAUDE.md'
J = {
    1: ('유지', 'CLAUDE.md:1', [(C, '# coupang-analytics')]),
    3: ('유지(한 줄로 · D-459·상시 규칙 더함)', 'CLAUDE.md:3', [(C, '규칙 층(전역 D-039'), (C, '세션 첫 주입 `docs/START.md`'), (C, '`docs/CURRENT_RULES.md` 그 절'), (C, '핸드오프 = `STATE.md`')]),
    4: ('삭제-중복(위치 안내)', 'START 2절 제목 · 원문·대응 = D-458 대조표 A절', [(S, '옛 불변 정책 ①~⑥ · 소유자 2026-10-07·08 · 되돌림·완화 금지')]),
    6: ('이동', 'ARCHITECTURE 끝 절(원문) · START 1절 요약', [(S, '상품별×일자별 지표 수집')]),
    7: ('이동', 'ARCHITECTURE 끝 절(원문)', []),
    9: ('이동', 'ARCHITECTURE 끝 절(### 실행) · CLAUDE.md:4', [(C, '- 실행 `cd D:\\coupang-analytics`')]),
    11: ('이동', 'ARCHITECTURE 끝 절 · CLAUDE.md:4', [(C, 'cd D:\\coupang-analytics')]),
    12: ('이동', 'ARCHITECTURE 끝 절 · CLAUDE.md:4', [(C, '`python ui/app_qt.py`')]),
    14: ('이동', 'ARCHITECTURE 끝 절 · CLAUDE.md:4 위치 안내', [(C, '설계 SSOT(`designs/DESIGN.md`')]),
    16: ('유지(한 줄로)', 'CLAUDE.md:5', [(C, '문서 지도(⛔자동으로 안 읽힘 — 해당 작업 전에 먼저 읽음)')]),
    17: ('이동', "20KB 상한 = START 2절 [옛 ②] · 11-05 대조표 = CONSTRAINTS·OPERATIONS_POLICY·PITFALLS·ARCHITECTURE 머리줄 · '다른 문서 참조' = CLAUDE.md:5",
         [(S, '200줄·20KB 미만'), ('CONSTRAINTS', 'claudemd-move-2026-11-05.md'), (C, '다른 문서의 "CLAUDE.md 제약·함정·운영 정책·현재 상태" 참조 = 이 문서들')]),
    19: ('유지(표 → 한 줄)', 'CLAUDE.md:5', []),
    20: ('유지(표 → 한 줄)', 'CLAUDE.md:5', []),
    21: ('유지(한 줄로)', 'CLAUDE.md:5', [(C, '로그인·브라우저·비밀번호·지문·프록시·순위 정책 = `docs/CONSTRAINTS.md`+`docs/PITFALLS.md`')]),
    22: ('유지(한 줄로)', 'CLAUDE.md:5', [(C, '경로·폴더·배포·zip·Defender·콘솔창 = PITFALLS 8~10번')]),
    23: ('유지(한 줄로)', 'CLAUDE.md:5', [(C, "모듈 구조·파이프라인·구글 시트 구현·날짜 컬럼 = `docs/ARCHITECTURE.md` '아키텍처 (핵심 모듈)'")]),
    24: ('유지(한 줄로)', 'CLAUDE.md:5', [(C, '대장 읽기·매칭·재고·키워드·순위 운영·체험단·통합판매현황·정산 기동·날짜 지정·재부팅 복구·검증도구 = `docs/OPERATIONS_POLICY.md`')]),
    25: ('유지(한 줄로)', 'CLAUDE.md:5', [(C, '경위(~2026-10-27·동결) = `docs/STATUS_HISTORY.md`')]),
    27: ("유지 + 낡은 문구('아래에 한 줄' → 'START 3절에 한 줄')", 'CLAUDE.md:6', [(C, "⛔이 파일에 '현재 상태' 줄을 쌓지 않음"), (C, '모든 작업에 적용되는 것만 START 3절에 한 줄')]),
    28: ('삭제-중복', 'START 2절 [옛 ②]', [(S, '`CLAUDE.md` 200줄·20KB 미만(초과 시 색인만+상세 별도 파일·이동만)')]),
    30: ('이동', 'CONSTRAINTS 끝 절 · START 3절 제목', [(S, '## 3 상시 규칙')]),
    32: ('이동', 'CONSTRAINTS 끝 절 · START 3절', [(S, 'CDP 자동입력만(HTTP 폼-POST 위장 도입 금지)'), (S, '`KEYCLOAK_IDENTITY` 쿠키(`seller-uid`·URL 단독 판정 금지)')]),
    33: ('이동', 'CONSTRAINTS 끝 절 · START 3절', [(S, '거부된 값 24시간 안 넣음(위탁계정 5회 오류=잠금·앱 재실행·정산 포함)'), (S, '줄마다 다를 때만 최대 2회')]),
    34: ('이동', 'CONSTRAINTS 끝 절 · START 3절', [(S, '평문 = 공유 파일·git·출력물 금지(DPAPI `credstore`)'), (S, '관리대장 로컬 백업 안 함(평문 비번)')]),
    35: ('이동', 'CONSTRAINTS 끝 절 · START 3절(IP 맥락별 = CURRENT_RULES:17·CONSTRAINTS:13)', [(S, '⛔프록시 = 비로그인 공개검색만(로그인·판매수집·정산 절대 미적용)'), (S, 'fail-closed(직접연결 우회 금지)'), ('CURRENT_RULES', '로그인·판매·정산 = 고정 IP')]),
    36: ('이동', 'CONSTRAINTS 끝 절 · START 3절', [(S, '⛔순위 = 반자동만(보이는 창·앱이 타이핑+Enter·화면만 읽음·offscreen 폐기)'), (S, '간격 45~75초(35~55 IP 태움·한 번에 낮추지 말 것)')]),
    37: ('이동', 'CONSTRAINTS 끝 절 · START 3절(동시 개방·CAPTCHA) · 세션 재사용 = CONSTRAINTS:18', [(S, '`rank_browser`·로그인 브라우저 동시 개방 금지'), (S, '2차인증/CAPTCHA = 사람'), ('CONSTRAINTS', '수집은 사람이 로그인한 그 세션/프로필 재사용에서만')]),
    38: ('이동', 'CONSTRAINTS 끝 절 · START 3절', [(S, '지문/TLS 위조 = 하드 금지 아님·소유자 판단(Claude 일방 금지 말 것'), (S, '고위험 TLS/JA3·`_abck` 재생 = 별도 협의')]),
    40: ('이동', 'CONSTRAINTS 끝 절', []),
    41: ('이동', 'CONSTRAINTS 끝 절 · START 3절', [(S, '라이브 로그인/판매수집 = 사무실만'), (S, '⛔무인 강제종료 금지(①②③+재고 역기록 완주 후 종료)')]),
    42: ('이동', 'CONSTRAINTS 끝 절 · START 3절(삭제 금지) · 상대경로 = PITFALLS', [(S, '⛔`output/`·`data/`·`config.json` 삭제 금지')]),
    43: ('이동 · 삭제-중복(주입 안 함)', 'CONSTRAINTS 끝 절 · CURRENT_RULES:31', [('CURRENT_RULES', '구글 대장·원장 못 읽으면 ❌ 중단(PC 엑셀 폴백 없음)')]),
    44: ('이동', 'CONSTRAINTS 끝 절 · START 3절', [(S, '⚠계정 삭제 = 되돌릴 수 없음'), (S, '정지 = 계정아이디 취소선')]),
    45: ('이동 + R4 예외 표시 유지', 'CONSTRAINTS 끝 절 · START 3절', [(S, '⛔사람 승인 대기열 금지 — 근거 남기는 자동 판단(글자 규칙→쿠팡 데이터→AI) [예외: 전역 D-033 — 정산 판정은 규칙으로 정해진 판정]')]),
    46: ('이동 + R4 예외 표시 유지', 'CONSTRAINTS 끝 절 · START 3절(건 범위·후보만 보고) · 확정·소유자 몫 = START 4절(현행판 21절 D-288 줄)', [(S, "⛔정산 '소유자 결정' 건(산식·나누기·공제 배정·대조 방법) = 하위 세션은 후보만 보고 [예외: 전역 D-033"), (S, '통제 세션이 차이 0 기준 확정(로그인·돈·발송·삭제·배포·안전·계약 조건은 소유자)')]),
    47: ('이동 · 삭제-중복(주입 안 함)', 'CONSTRAINTS 끝 절 · CURRENT_RULES:18·:24·:26', [('CURRENT_RULES', 'VID 정확 매칭만(없으면 ❌·상품명 폴백 없음)'), ('CURRENT_RULES', '매칭 = AI: ①VID 고정'), ('CURRENT_RULES', '블록 이름 = 현행 노출명')]),
    48: ('이동 · 삭제-중복(FORBIDDEN 주입)', 'CONSTRAINTS 끝 절 · FORBIDDEN F-5·F-6·F-10 · CURRENT_RULES:35·:37', [('FORBIDDEN', 'set_marketing'), ('FORBIDDEN', '관리대장 주소를 넣지 않음'), ('FORBIDDEN', 'D-387')]),
    49: ('이동', 'CONSTRAINTS 끝 절 · START 3절', [(S, '⛔결과 맞추려고 계정·상품·금액 조건 코딩 금지(판정표 파일 D-229 · 소유자에게 묻지 않고 일반 규칙 D-410)')]),
    50: ('이동 · fallback·응답 한국어 = 전역 CLAUDE.md 1·4절(삭제-중복)', 'CONSTRAINTS 끝 절·:19 · START 3절(판매데이터 없음)', [(S, '판매데이터 없음 = 정상'), ('CONSTRAINTS', 'fallback 금지(try/except pass, silent None). 응답 한국어.')]),
    52: ('이동', 'CODE_HEALTH_PLAN 끝 절 · CLAUDE.md:5 위치', [(C, '코드 건강 = `designs/CODE_HEALTH_PLAN.md`')]),
    57: ('이동', 'CODE_HEALTH_PLAN 끝 절 · CLAUDE.md:7 게이트', [(C, '커밋/푸시 전 `python tools/run_checks.py` 초록(목록 = `run_checks.CHECKS`')]),
    58: ('이동', 'CODE_HEALTH_PLAN 끝 절 · CLAUDE.md:7(훅) · START 4절(PC 전체 1개)', [(C, 'pre-commit = `--quick`·pre-push = 전체+`check_complexity.py`'), (S, 'run_checks는 PC 전체 한 번에 1개')]),
    59: ('이동', 'CODE_HEALTH_PLAN 끝 절 · START 4절(통과 내용 키 기록 D-180)', [(S, '게이트 = 통과 내용 키 기록')]),
    61: ('이동', 'CODE_HEALTH_PLAN 끝 절 · CLAUDE.md:7', [(C, '새 PC/클론 후 `python tools/install_hooks.py` 1회'), (C, '⛔응급 우회 `--no-verify` 상시 금지')]),
    62: ('이동', 'CODE_HEALTH_PLAN 끝 절 · CLAUDE.md:7', [(C, '테스트에서 실 API(로그인·OpenAI·네이버) 금지')]),
    63: ('이동', 'CODE_HEALTH_PLAN 끝 절 · CLAUDE.md:7', [(C, '`VERIFY_REAL_API=1` 옵트인')]),
    73: ('이동', 'PARALLEL_DEV 끝 절 · CLAUDE.md:5 위치', [(C, '병렬 개발·레인 = `docs/PARALLEL_DEV.md`')]),
    74: ('이동 · 경위(START 4절 HQ 분리 D-035·D-036·D-144)', 'PARALLEL_DEV 끝 절 · START 4절', [(S, "HQ 분리(`D:\\commerce-hq`)·R0 '새 기능 금지·HQ 알림'은 미적용")]),
    75: ('이동', 'PARALLEL_DEV 끝 절·:3~6 · START 4절(런타임 병렬 금지)', [(S, '런타임(브라우저·로그인) 병렬 금지')]),
    76: ('이동', 'PARALLEL_DEV 끝 절·:5~6', []),
    82: ('이동', 'PARALLEL_DEV 끝 절 · START 4절(D-275)', [(S, '새 세션·카드 = 통제 세션만 · 하위 세션 = 인계 파일 갱신 후 보고하고 멈춤')]),
    83: ('이동', 'PARALLEL_DEV 끝 절 · START 3절', [(S, "⛔배포 zip·결과 구글시트 반영 = 통제 세션만(소유자 2026-10-21 '일원화')"), (S, '다른 세션은 코드→게이트→master 푸시→통제 세션 알림까지·제안도 금지')]),
    85: ('이동', 'ARCHITECTURE 끝 절 · CLAUDE.md:4 위치', [(C, '환경 = `docs/ARCHITECTURE.md` 끝 절')]),
}


def verbatim_doc(i):
    return next((d for (a, b), d in VERBATIM if a <= i <= b), None)


rows, bad = [], []
for i, s in enumerate(old, 1):
    vd = verbatim_doc(i)
    if not s.strip():
        j, dst, need = ('빈 줄', '—', list[tuple[str, str]]())
    else:
        j, dst, need = J.get(i, ('이동', f'{vd} 끝 절(원문)', []) if vd else ('?', '?', []))
    if j == '?':
        bad.append(f'{i}: 판정 없음')
    if vd and s.strip():
        want = '#' + s if s.startswith('## ') else s
        if want not in DOC[vd]:
            bad.append(f'{i}: {vd} 에 원문 없음')
    for d, n in need:
        if n not in DOC[d]:
            bad.append(f'{i}: {d} 에 없음 — {n}')
    rows.append(f"| {i} | {s[:40].replace('|', '/')} | {j} | {dst} |")

out = ['# CLAUDE.md 줄이기 대조표 — D-459 (2026-12-13, R271)', '',
       '- 근거: 통제 세션(D:\\rea local_6d36d797) 지시 · 소유자 2026-12-13 14:00 "모두 추천대로 해줘," · 측정 `D:\\claude-global\\docs\\plans\\work_system_20261211\\효과측정_20261213.md` 2절.',
       '- 원본 = `output\\_backup\\규칙재정의2_CLAUDEmd_20261213\\CLAUDE.md`(87줄) · 이 표는 `make_slim_table.py` 가 다시 만든다(판정 = AI, 검사 = 프로그램: 행 수 · 원문 그대로 옮긴 줄은 이동처에 같은 줄 · 요약 줄은 이동처 문장).',
       '- 현행판 해당 절에 원문을 넣지 않은 까닭: `docs/CURRENT_RULES.md` 가 30,683B(한도 30KB)라 넘침 → 원문 = 그 절의 SSOT 문서 끝 절(CONSTRAINTS·CODE_HEALTH_PLAN·PARALLEL_DEV·ARCHITECTURE), 세션마다 지킬 줄 = START 3절.',
       '', f'## CLAUDE.md {len(old)}줄 → 지금 {len(DOC[C].splitlines())}줄',
       '| 줄 | 내용(앞부분) | 판정 | 이동처·대응 |', '|---|---|---|---|', *rows, '',
       '## 검사', f'- ① 행 수 {len(rows)} = 원본 줄 수 {len(old)} → {"통과" if len(rows) == len(old) else "실패"}',
       f'- ② 이동처 문장 → {"통과(문제 0)" if not bad else "실패 " + str(len(bad)) + "건"}', *[f'  - {b}' for b in bad]]
OUT.write_text('\n'.join(out) + '\n', encoding='utf-8', newline='\n')
print('행', len(rows), '원본', len(old), '문제', len(bad))
for b in bad:
    print(' ', b)
sys.exit(1 if bad or len(rows) != len(old) else 0)
