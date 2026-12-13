# CLAUDE.md 줄이기 대조표 — D-459 (2026-12-13, R271)

- 근거: 통제 세션(D:\rea local_6d36d797) 지시 · 소유자 2026-12-13 14:00 "모두 추천대로 해줘," · 측정 `D:\claude-global\docs\plans\work_system_20261211\효과측정_20261213.md` 2절.
- 원본 = `output\_backup\규칙재정의2_CLAUDEmd_20261213\CLAUDE.md`(87줄) · 이 표는 `make_slim_table.py` 가 다시 만든다(판정 = AI, 검사 = 프로그램: 행 수 · 원문 그대로 옮긴 줄은 이동처에 같은 줄 · 요약 줄은 이동처 문장).
- 현행판 해당 절에 원문을 넣지 않은 까닭: `docs/CURRENT_RULES.md` 가 30,683B(한도 30KB)라 넘침 → 원문 = 그 절의 SSOT 문서 끝 절(CONSTRAINTS·CODE_HEALTH_PLAN·PARALLEL_DEV·ARCHITECTURE), 세션마다 지킬 줄 = START 3절.

## CLAUDE.md 87줄 → 지금 7줄
| 줄 | 내용(앞부분) | 판정 | 이동처·대응 |
|---|---|---|---|
| 1 | # coupang-analytics | 유지 | CLAUDE.md:1 |
| 2 |  | 빈 줄 | — |
| 3 | > 규칙 층(전역 D-039 · 이 저장소 D-458): 전역 `~/.c | 유지(한 줄로 · D-459·상시 규칙 더함) | CLAUDE.md:3 |
| 4 | > 옛 ⛔'불변 정책' ①~⑥(소유자 2026-10-07·08 · 되돌림 | 삭제-중복(위치 안내) | START 2절 제목 · 원문·대응 = D-458 대조표 A절 |
| 5 |  | 빈 줄 | — |
| 6 | 관리 쿠팡 판매자 계정들의 **상품별×일자별** 지표(노출순위·노출건수· | 이동 | ARCHITECTURE 끝 절(원문) · START 1절 요약 |
| 7 | 통합 엑셀(`쿠팡데이타분석_yymmdd_시분초.xlsx`)을 생성하는 * | 이동 | ARCHITECTURE 끝 절(원문) |
| 8 |  | 빈 줄 | — |
| 9 | ## 실행 | 이동 | ARCHITECTURE 끝 절(### 실행) · CLAUDE.md:4 |
| 10 | ``` | 이동 | ARCHITECTURE 끝 절(원문) |
| 11 | cd D:\coupang-analytics | 이동 | ARCHITECTURE 끝 절 · CLAUDE.md:4 |
| 12 | python ui/app_qt.py     # 기본 UI = PySide | 이동 | ARCHITECTURE 끝 절 · CLAUDE.md:4 |
| 13 | ``` | 이동 | ARCHITECTURE 끝 절(원문) |
| 14 | 설계 SSOT: `designs/DESIGN.md`, `designs/K | 이동 | ARCHITECTURE 끝 절 · CLAUDE.md:4 위치 안내 |
| 15 |  | 빈 줄 | — |
| 16 | ## 문서 지도 (⛔자동으로 안 읽힘 — 해당 작업 전에 먼저 읽는다) | 유지(한 줄로) | CLAUDE.md:5 |
| 17 | > 20KB 상한(소유자 2026-11-05)에 맞춰 상세를 원문 그대로 | 이동 | 20KB 상한 = START 2절 [옛 ②] · 11-05 대조표 = CONSTRAINTS·OPERATIONS_POLICY·PITFALLS·ARCHITECTURE 머리줄 · '다른 문서 참조' = CLAUDE.md:5 |
| 18 |  | 빈 줄 | — |
| 19 | / 작업 / 먼저 읽을 문서 / | 유지(표 → 한 줄) | CLAUDE.md:5 |
| 20 | /---/---/ | 유지(표 → 한 줄) | CLAUDE.md:5 |
| 21 | / 로그인·브라우저·비밀번호·지문·프록시·순위 정책 / `docs/CON | 유지(한 줄로) | CLAUDE.md:5 |
| 22 | / 경로·폴더·배포·zip·Defender·콘솔창 / `docs/PITF | 유지(한 줄로) | CLAUDE.md:5 |
| 23 | / 모듈 구조·파이프라인·구글 시트 구현·날짜 컬럼 / `docs/ARC | 유지(한 줄로) | CLAUDE.md:5 |
| 24 | / 대장 읽기·매칭·재고·키워드·순위 운영·체험단·통합판매현황·정산 기동 | 유지(한 줄로) | CLAUDE.md:5 |
| 25 | / 언제·왜 바뀌었나(~2026-10-27 경위·동결) / `docs/S | 유지(한 줄로) | CLAUDE.md:5 |
| 26 |  | 빈 줄 | — |
| 27 | - **기록 위치**: 진행 상황 = `STATE.md`·결정 = `do | 유지 + 낡은 문구('아래에 한 줄' → 'START 3절에 한 줄') | CLAUDE.md:6 |
| 28 | - **크기**: 이 파일 200줄 미만·20KB 미만. 넘으면 이동만  | 삭제-중복 | START 2절 [옛 ②] |
| 29 |  | 빈 줄 | — |
| 30 | ## 상시 규칙 (한 줄 요약 — 원문·예외는 위 문서) | 이동 | CONSTRAINTS 끝 절 · START 3절 제목 |
| 31 | **계정·보안** | 이동 | CONSTRAINTS 끝 절(원문) |
| 32 | - ⛔로그인 = **실제 Chrome + CDP 자동입력만**. HTTP | 이동 | CONSTRAINTS 끝 절 · START 3절 |
| 33 | - ⛔비밀번호: 거부된 값은 **24시간 다시 넣지 않음**(위탁계정 5 | 이동 | CONSTRAINTS 끝 절 · START 3절 |
| 34 | - ⛔비밀번호 평문 = 공유 파일·git·출력물 금지(DPAPI `cre | 이동 | CONSTRAINTS 끝 절 · START 3절 |
| 35 | - ⛔프록시 = **비로그인 공개검색만**. 로그인·판매수집·정산 절대  | 이동 | CONSTRAINTS 끝 절 · START 3절(IP 맥락별 = CURRENT_RULES:17·CONSTRAINTS:13) |
| 36 | - ⛔쿠팡 순위 = **반자동만**(보이는 창·앱이 타이핑+Enter·화 | 이동 | CONSTRAINTS 끝 절 · START 3절 |
| 37 | - ⛔`rank_browser` 와 로그인 브라우저 동시 개방 금지 ·  | 이동 | CONSTRAINTS 끝 절 · START 3절(동시 개방·CAPTCHA) · 세션 재사용 = CONSTRAINTS:18 |
| 38 | - 지문/TLS 위조 = 하드 금지 아님·**소유자 판단**(Claude | 이동 | CONSTRAINTS 끝 절 · START 3절 |
| 39 |  | 빈 줄 | — |
| 40 | **실행·데이터** | 이동 | CONSTRAINTS 끝 절 |
| 41 | - 로그인/판매수집 라이브 = 사무실만 · 전체실행·무인 `--auto` | 이동 | CONSTRAINTS 끝 절 · START 3절 |
| 42 | - ⛔`output/`·`data/`·`config.json` 삭제 금지 | 이동 | CONSTRAINTS 끝 절 · START 3절(삭제 금지) · 상대경로 = PITFALLS |
| 43 | - ⛔구글 관리대장 실패 = ❌ 실행 중단(PC 엑셀 폴백 없음·D-13 | 이동 · 삭제-중복(주입 안 함) | CONSTRAINTS 끝 절 · CURRENT_RULES:31 |
| 44 | - ⚠계정 삭제는 **되돌릴 수 없음**: 대장에서 줄이 사라지면 결과  | 이동 | CONSTRAINTS 끝 절 · START 3절 |
| 45 | - ⛔사람 승인 대기열 금지 — 근거 남기는 자동 판단(글자 규칙→쿠팡  | 이동 + R4 예외 표시 유지 | CONSTRAINTS 끝 절 · START 3절 |
| 46 | - ⛔정산 '소유자 결정' 건(산식·나누기·공제 배정·대조 방법) = 통 | 이동 + R4 예외 표시 유지 | CONSTRAINTS 끝 절 · START 3절(건 범위·후보만 보고) · 확정·소유자 몫 = START 4절(현행판 21절 D-288 줄) |
| 47 | - 매칭 = AI 중심+VID 고정 · 결과 상품명 = 현행 노출상품명( | 이동 · 삭제-중복(주입 안 함) | CONSTRAINTS 끝 절 · CURRENT_RULES:18·:24·:26 |
| 48 | - ⛔체험단 자동값을 마케팅 칸(`set_marketing`)에 넣지 말 | 이동 · 삭제-중복(FORBIDDEN 주입) | CONSTRAINTS 끝 절 · FORBIDDEN F-5·F-6·F-10 · CURRENT_RULES:35·:37 |
| 49 | - ⛔결과를 맞추려고 특정 계정·상품·금액 조건을 소스코드에 넣지 말 것 | 이동 | CONSTRAINTS 끝 절 · START 3절 |
| 50 | - fallback 금지(try/except pass, silent No | 이동 · fallback·응답 한국어 = 전역 CLAUDE.md 1·4절(삭제-중복) | CONSTRAINTS 끝 절·:19 · START 3절(판매데이터 없음) |
| 51 |  | 빈 줄 | — |
| 52 | ## 코드 건강 규칙 (회귀 방지 — 2026-09-22, SSOT=`d | 이동 | CODE_HEALTH_PLAN 끝 절 · CLAUDE.md:5 위치 |
| 53 | > 배경: 잦은 수정으로 4파일(`pipeline.py`·`workboo | 이동 | CODE_HEALTH_PLAN 끝 절(원문) |
| 54 | > "과거 정상→오류" 회귀가 반복됨. 이를 막는 게이트를 뒀다. **아 | 이동 | CODE_HEALTH_PLAN 끝 절(원문) |
| 55 | > ✅ **정비 완료(2026-09-22)**: 4파일의 **D/E/F  | 이동 | CODE_HEALTH_PLAN 끝 절(원문) |
| 56 | > 신설(pin_login_ranks·pin_apply_style·pin | 이동 | CODE_HEALTH_PLAN 끝 절(원문) |
| 57 | - **커밋/푸시 전 게이트 통과 필수**: `python tools/r | 이동 | CODE_HEALTH_PLAN 끝 절 · CLAUDE.md:7 게이트 |
| 58 |   git 훅이 자동 검사(pre-commit=`--quick`[`CHE | 이동 | CODE_HEALTH_PLAN 끝 절 · CLAUDE.md:7(훅) · START 4절(PC 전체 1개) |
| 59 |   **같은 내용이 이미 통과했으면 훅은 다시 안 돌림**(통과 기록 ` | 이동 | CODE_HEALTH_PLAN 끝 절 · START 4절(통과 내용 키 기록 D-180) |
| 60 |   구성 = 시뮬레이션·핀4(로그인발견/apply_style/실행모드+단 | 이동 | CODE_HEALTH_PLAN 끝 절(원문) |
| 61 |   **새 PC/클론 후 `python tools/install_hook | 이동 | CODE_HEALTH_PLAN 끝 절 · CLAUDE.md:7 |
| 62 | - **테스트에서 실 API 금지**: 검증 3종은 로그인·OpenAI· | 이동 | CODE_HEALTH_PLAN 끝 절 · CLAUDE.md:7 |
| 63 |   키워드 선정도 **기본은 결정적 모킹**(경계만 페이크). 실 API | 이동 | CODE_HEALTH_PLAN 끝 절 · CLAUDE.md:7 |
| 64 | - **새 함수 CC ≤ 15 지향 · 파일 ≤ ~600줄 지향**: ` | 이동 | CODE_HEALTH_PLAN 끝 절(원문) |
| 65 |   괴물함수를 경고하고, 건강하던 파일이 MI **C로 떨어지면 차단** | 이동 | CODE_HEALTH_PLAN 끝 절(원문) |
| 66 | - **A등급(건강) 파일은 건드리지 말 것**: 불필요 변경=새 회귀. | 이동 | CODE_HEALTH_PLAN 끝 절(원문) |
| 67 |   (그 행동을 `simulate_pipeline`/`verify_off | 이동 | CODE_HEALTH_PLAN 끝 절(원문) |
| 68 | - **되돌림/정책 변경은 실측 근거 메모 필수**(플립플롭 방지, [[ | 이동 | CODE_HEALTH_PLAN 끝 절(원문) |
| 69 |   로직처럼 왕복(A→B→A)한 이력이 있음 — 근거 없는 되돌림 금지. | 이동 | CODE_HEALTH_PLAN 끝 절(원문) |
| 70 | - **분해는 행동 불변**(로직 바꾸지 말고 위치만): 정책·엣지케이스 | 이동 | CODE_HEALTH_PLAN 끝 절(원문) |
| 71 |   게이트) 보존. 매 추출 후 게이트 초록 유지, 커밋은 작게·자주. | 이동 | CODE_HEALTH_PLAN 끝 절(원문) |
| 72 |  | 빈 줄 | — |
| 73 | ## 병렬 개발 (응답 대기 단축 — SSOT=`docs/PARALLEL | 이동 | PARALLEL_DEV 끝 절 · CLAUDE.md:5 위치 |
| 74 | > 🧭 **2026-10-11 분리(D-035·D-036)**: 이 저장 | 이동 · 경위(START 4절 HQ 분리 D-035·D-036·D-144) | PARALLEL_DEV 끝 절 · START 4절 |
| 75 | > 여러 세션이 **코드 편집만** 병렬. ⚠**런타임은 병렬화 금지** | 이동 | PARALLEL_DEV 끝 절·:3~6 · START 4절(런타임 병렬 금지) |
| 76 | > 야간 단일 순차·라이브 테스트도 한 번에 한 세션). 상세·레인표·병 | 이동 | PARALLEL_DEV 끝 절·:5~6 |
| 77 | - **격리**: 세션마다 **자기 worktree+브랜치**에서 편집( | 이동 | PARALLEL_DEV 끝 절(원문) |
| 78 | - **레인(편집 소유)**: A 수집/판매(`collector`·`pi | 이동 | PARALLEL_DEV 끝 절(원문) |
| 79 | - **공유=직렬화**(한 번에 한 세션 or 통합 세션): `confi | 이동 | PARALLEL_DEV 끝 절(원문) |
| 80 | - **충돌 핫스팟**: 게이트/핀 파일(`tools/verify_off | 이동 | PARALLEL_DEV 끝 절(원문) |
| 81 | - **병합**: 각 레인 `run_checks` 초록 후 push →  | 이동 | PARALLEL_DEV 끝 절(원문) |
| 82 | - **⛔새 세션·이어가기 카드 만들기 = 통제 세션만**(소유자 202 | 이동 | PARALLEL_DEV 끝 절 · START 4절(D-275) |
| 83 | - **⛔배포 zip 생성·결과 구글시트 반영 = 통제 세션('Coupa | 이동 | PARALLEL_DEV 끝 절 · START 3절 |
| 84 |  | 빈 줄 | — |
| 85 | ## 환경 | 이동 | ARCHITECTURE 끝 절 · CLAUDE.md:4 위치 |
| 86 | - Windows, Python, Playwright(sync) + 실제 | 이동 | ARCHITECTURE 끝 절(원문) |
| 87 | - ⛔ **네이버쇼핑 검색 API(shop.json)는 2026-07-3 | 이동 | ARCHITECTURE 끝 절(원문) |

## 검사
- ① 행 수 87 = 원본 줄 수 87 → 통과
- ② 이동처 문장 → 통과(문제 0)
