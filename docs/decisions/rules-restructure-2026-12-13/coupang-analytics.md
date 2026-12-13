# 쿠팡 분석(D:\coupang-analytics) 규칙 층 변환 대조표 — D-458 (2026-12-13, R270)

- 근거: 전역 D-039 설계서 `D:\claude-global\docs\plans\work_system_20261211\규칙체계_재정의_설계서.md` 5-2(174~213줄)·5-3 쿠팡 행(219줄)·9절 8단계(447줄) · 견본 `D:\reviews\docs\plans\rules_restructure_20261212\`.
- 원본(바꾸기 전) = `output\_backup\규칙재정의_20261213\`(CLAUDE.md·STATE.md·docs\CURRENT_RULES.md·memory\ 98개·sha_before.txt). 이 표는 `make_table.py` 가 다시 만든다(판정 = AI, 검사 = 프로그램).
- 설계서는 대조표를 `docs\plans\` 에 두라 했으나 이 저장소는 `docs/plans/` 가 git 밖(.gitignore:48)이라 `docs\decisions\` 관례(claudemd-move-2026-11-05.md 등)에 둠.

## A. CLAUDE.md 91줄 → 지금 87줄
| 줄 | 내용(앞부분) | 판정 | 이동처·대응 |
|---|---|---|---|
| 1 | # coupang-analytics | 유지 | CLAUDE.md 같은 줄 |
| 2 |  | 유지 | CLAUDE.md 같은 줄 |
| 3 | > ⛔**불변 정책 — 모든 도메인·세션·worktree·향후 세션에 영 | 이동 + 낡은 문구 | START 2절 제목 '옛 불변 정책 ①~⑥ · 소유자 2026-10-07·08 · 되돌림·완화 금지' · CLAUDE.md 새 3·4줄 = 위치 안내 |
| 4 | > ①**메모리(MEMORY.md 색인) 30~50줄**·초과분 CLAU | 이동 + 전역 R8 환산(①) · 이동(②) | START 2절 '메모리 색인'·'CLAUDE.md 200줄' 줄 · ②는 CLAUDE.md:32(현 :28)와 같은 뜻 |
| 5 | > ③**핸드오프 = `STATE.md` 한 곳**(repo 루트·100 | 이동 + 전역 D-035(③ 9천 자 더함) · ④ 시작 | START 2절 '핸드오프'·'원장' 줄 |
| 6 | > `docs/DECISIONS.md` D-번호 블록·추가 전용**(기존 | 이동(④) | START 2절 '원장' 줄 |
| 7 | > ⑤**세션 시작** = STATE.md+`docs/CURRENT_RU | 낡은 문구(⑤ D-034 이전 세션 시작) → 새 문구 | START 2절 '세션 시작' 줄 · 옛 문장 = 이 표 원문 |
| 8 | > `[R{n}] 요약`. 되돌림·완화 금지. 전역 SSOT = `~/. | 이동(⑥) | START 2절 '세션 종료' 줄 · 되돌림·완화 금지 = START 2절 제목 |
| 9 |  | 유지 | CLAUDE.md 같은 줄 |
| 10 | 관리 쿠팡 판매자 계정들의 **상품별×일자별** 지표(노출순위·노출건수· | 유지 | CLAUDE.md 같은 줄 |
| 11 | 통합 엑셀(`쿠팡데이타분석_yymmdd_시분초.xlsx`)을 생성하는 * | 유지 | CLAUDE.md 같은 줄 |
| 12 |  | 유지 | CLAUDE.md 같은 줄 |
| 13 | ## 실행 | 유지 | CLAUDE.md 같은 줄 |
| 14 | ``` | 유지 | CLAUDE.md 같은 줄 |
| 15 | cd D:\coupang-analytics | 유지 | CLAUDE.md 같은 줄 |
| 16 | python ui/app_qt.py     # 기본 UI = PySide | 유지 | CLAUDE.md 같은 줄 |
| 17 | ``` | 유지 | CLAUDE.md 같은 줄 |
| 18 | 설계 SSOT: `designs/DESIGN.md`, `designs/K | 유지 | CLAUDE.md 같은 줄 |
| 19 |  | 유지 | CLAUDE.md 같은 줄 |
| 20 | ## 문서 지도 (⛔자동으로 안 읽힘 — 해당 작업 전에 먼저 읽는다) | 유지 | CLAUDE.md 같은 줄 |
| 21 | > 20KB 상한(소유자 2026-11-05)에 맞춰 상세를 원문 그대로 | 유지 | CLAUDE.md 같은 줄 |
| 22 |  | 유지 | CLAUDE.md 같은 줄 |
| 23 | / 작업 / 먼저 읽을 문서 / | 유지 | CLAUDE.md 같은 줄 |
| 24 | /---/---/ | 유지 | CLAUDE.md 같은 줄 |
| 25 | / 로그인·브라우저·비밀번호·지문·프록시·순위 정책 / `docs/CON | 유지 | CLAUDE.md 같은 줄 |
| 26 | / 경로·폴더·배포·zip·Defender·콘솔창 / `docs/PITF | 유지 | CLAUDE.md 같은 줄 |
| 27 | / 모듈 구조·파이프라인·구글 시트 구현·날짜 컬럼 / `docs/ARC | 유지 | CLAUDE.md 같은 줄 |
| 28 | / 대장 읽기·매칭·재고·키워드·순위 운영·체험단·통합판매현황·정산 기동 | 유지 | CLAUDE.md 같은 줄 |
| 29 | / 언제·왜 바뀌었나(~2026-10-27 경위·동결) / `docs/S | 유지 | CLAUDE.md 같은 줄 |
| 30 |  | 유지 | CLAUDE.md 같은 줄 |
| 31 | - **기록 위치**: 진행 상황 = `STATE.md`·결정 = `do | 유지 | CLAUDE.md 같은 줄 |
| 32 | - **크기**: 이 파일 200줄 미만·20KB 미만. 넘으면 이동만  | 유지 | CLAUDE.md 같은 줄 |
| 33 |  | 유지 | CLAUDE.md 같은 줄 |
| 34 | ## 상시 규칙 (한 줄 요약 — 원문·예외는 위 문서) | 유지 | CLAUDE.md 같은 줄 |
| 35 | **계정·보안** | 유지 | CLAUDE.md 같은 줄 |
| 36 | - ⛔로그인 = **실제 Chrome + CDP 자동입력만**. HTTP | 유지 | CLAUDE.md 같은 줄 |
| 37 | - ⛔비밀번호: 거부된 값은 **24시간 다시 넣지 않음**(위탁계정 5 | 유지 | CLAUDE.md 같은 줄 |
| 38 | - ⛔비밀번호 평문 = 공유 파일·git·출력물 금지(DPAPI `cre | 유지 · 전역 승격 후보(비밀값 평문 금지) | CLAUDE.md 같은 줄 |
| 39 | - ⛔프록시 = **비로그인 공개검색만**. 로그인·판매수집·정산 절대  | 유지 | CLAUDE.md 같은 줄 |
| 40 | - ⛔쿠팡 순위 = **반자동만**(보이는 창·앱이 타이핑+Enter·화 | 유지 | CLAUDE.md 같은 줄 |
| 41 | - ⛔`rank_browser` 와 로그인 브라우저 동시 개방 금지 ·  | 유지 | CLAUDE.md 같은 줄 |
| 42 | - 지문/TLS 위조 = 하드 금지 아님·**소유자 판단**(Claude | 유지 | CLAUDE.md 같은 줄 |
| 43 |  | 유지 | CLAUDE.md 같은 줄 |
| 44 | **실행·데이터** | 유지 | CLAUDE.md 같은 줄 |
| 45 | - 로그인/판매수집 라이브 = 사무실만 · 전체실행·무인 `--auto` | 유지 | CLAUDE.md 같은 줄 |
| 46 | - ⛔`output/`·`data/`·`config.json` 삭제 금지 | 유지 | CLAUDE.md 같은 줄 |
| 47 | - ⛔구글 관리대장 실패 = ❌ 실행 중단(PC 엑셀 폴백 없음·D-13 | 유지 | CLAUDE.md 같은 줄 |
| 48 | - ⚠계정 삭제는 **되돌릴 수 없음**: 대장에서 줄이 사라지면 결과  | 유지 | CLAUDE.md 같은 줄 |
| 49 | - ⛔사람 승인 대기열 금지 — 근거 남기는 자동 판단(글자 규칙→쿠팡  | 유지 + R4 예외 표시 | CLAUDE.md 같은 줄 끝 `[예외: 전역 D-033 …]` |
| 50 | - ⛔정산 '소유자 결정' 건(산식·나누기·공제 배정·대조 방법) = 통 | 유지 + R4 예외 표시 | CLAUDE.md 같은 줄 끝 · 현행판 21절 같은 뜻 줄에도 표시 |
| 51 | - 매칭 = AI 중심+VID 고정 · 결과 상품명 = 현행 노출상품명( | 유지 | CLAUDE.md 같은 줄 |
| 52 | - ⛔체험단 자동값을 마케팅 칸(`set_marketing`)에 넣지 말 | 유지 | CLAUDE.md 같은 줄 |
| 53 | - ⛔결과를 맞추려고 특정 계정·상품·금액 조건을 소스코드에 넣지 말 것 | 유지 | CLAUDE.md 같은 줄 |
| 54 | - fallback 금지(try/except pass, silent No | 유지 · fallback·응답 한국어 = 전역 CLAUDE.md 1·4절과 같은 뜻(삭제-중복 후보, 판매데이터 없음 = 고유라 줄째 유지) | CLAUDE.md 같은 줄 |
| 55 |  | 유지 | CLAUDE.md 같은 줄 |
| 56 | ## 코드 건강 규칙 (회귀 방지 — 2026-09-22, SSOT=`d | 유지 | CLAUDE.md 같은 줄 |
| 57 | > 배경: 잦은 수정으로 4파일(`pipeline.py`·`workboo | 유지 | CLAUDE.md 같은 줄 |
| 58 | > "과거 정상→오류" 회귀가 반복됨. 이를 막는 게이트를 뒀다. **아 | 유지 | CLAUDE.md 같은 줄 |
| 59 | > ✅ **정비 완료(2026-09-22)**: 4파일의 **D/E/F  | 유지 · 경위(designs/CODE_HEALTH_PLAN.md:137 같은 뜻) | CLAUDE.md 같은 줄 |
| 60 | > 신설(pin_login_ranks·pin_apply_style·pin | 유지 · 경위 | CLAUDE.md 같은 줄 |
| 61 | - **커밋/푸시 전 게이트 통과 필수**: `python tools/r | 유지 | CLAUDE.md 같은 줄 |
| 62 |   git 훅이 자동 검사(pre-commit=`--quick`[`CHE | 유지 | CLAUDE.md 같은 줄 |
| 63 |   **같은 내용이 이미 통과했으면 훅은 다시 안 돌림**(통과 기록 ` | 유지 | CLAUDE.md 같은 줄 |
| 64 |   구성 = 시뮬레이션·핀4(로그인발견/apply_style/실행모드+단 | 유지 | CLAUDE.md 같은 줄 |
| 65 |   **새 PC/클론 후 `python tools/install_hook | 유지 | CLAUDE.md 같은 줄 |
| 66 | - **테스트에서 실 API 금지**: 검증 3종은 로그인·OpenAI· | 유지 | CLAUDE.md 같은 줄 |
| 67 |   키워드 선정도 **기본은 결정적 모킹**(경계만 페이크). 실 API | 유지 | CLAUDE.md 같은 줄 |
| 68 | - **새 함수 CC ≤ 15 지향 · 파일 ≤ ~600줄 지향**: ` | 유지 | CLAUDE.md 같은 줄 |
| 69 |   괴물함수를 경고하고, 건강하던 파일이 MI **C로 떨어지면 차단** | 유지 | CLAUDE.md 같은 줄 |
| 70 | - **A등급(건강) 파일은 건드리지 말 것**: 불필요 변경=새 회귀. | 유지 | CLAUDE.md 같은 줄 |
| 71 |   (그 행동을 `simulate_pipeline`/`verify_off | 유지 | CLAUDE.md 같은 줄 |
| 72 | - **되돌림/정책 변경은 실측 근거 메모 필수**(플립플롭 방지, [[ | 유지 | CLAUDE.md 같은 줄 |
| 73 |   로직처럼 왕복(A→B→A)한 이력이 있음 — 근거 없는 되돌림 금지. | 유지 | CLAUDE.md 같은 줄 |
| 74 | - **분해는 행동 불변**(로직 바꾸지 말고 위치만): 정책·엣지케이스 | 유지 | CLAUDE.md 같은 줄 |
| 75 |   게이트) 보존. 매 추출 후 게이트 초록 유지, 커밋은 작게·자주. | 유지 | CLAUDE.md 같은 줄 |
| 76 |  | 유지 | CLAUDE.md 같은 줄 |
| 77 | ## 병렬 개발 (응답 대기 단축 — SSOT=`docs/PARALLEL | 유지 | CLAUDE.md 같은 줄 |
| 78 | > 🧭 **2026-10-11 분리(D-035·D-036)**: 이 저장 | 유지 · 경위(D-035·D-036·D-144 · 현행판 21절) | CLAUDE.md 같은 줄 |
| 79 | > 여러 세션이 **코드 편집만** 병렬. ⚠**런타임은 병렬화 금지** | 유지 | CLAUDE.md 같은 줄 |
| 80 | > 야간 단일 순차·라이브 테스트도 한 번에 한 세션). 상세·레인표·병 | 유지 | CLAUDE.md 같은 줄 |
| 81 | - **격리**: 세션마다 **자기 worktree+브랜치**에서 편집( | 유지 | CLAUDE.md 같은 줄 |
| 82 | - **레인(편집 소유)**: A 수집/판매(`collector`·`pi | 유지 | CLAUDE.md 같은 줄 |
| 83 | - **공유=직렬화**(한 번에 한 세션 or 통합 세션): `confi | 유지 | CLAUDE.md 같은 줄 |
| 84 | - **충돌 핫스팟**: 게이트/핀 파일(`tools/verify_off | 유지 | CLAUDE.md 같은 줄 |
| 85 | - **병합**: 각 레인 `run_checks` 초록 후 push →  | 유지 | CLAUDE.md 같은 줄 |
| 86 | - **⛔새 세션·이어가기 카드 만들기 = 통제 세션만**(소유자 202 | 유지 · 전역 승격 후보(하위 세션 = 보고하고 멈춤, 전역 START ⑤와 비슷) | CLAUDE.md 같은 줄 |
| 87 | - **⛔배포 zip 생성·결과 구글시트 반영 = 통제 세션('Coupa | 유지 | CLAUDE.md 같은 줄 |
| 88 |  | 유지 | CLAUDE.md 같은 줄 |
| 89 | ## 환경 | 유지 | CLAUDE.md 같은 줄 |
| 90 | - Windows, Python, Playwright(sync) + 실제 | 유지 | CLAUDE.md 같은 줄 |
| 91 | - ⛔ **네이버쇼핑 검색 API(shop.json)는 2026-07-3 | 유지 | CLAUDE.md 같은 줄 |

## B. 현행판 → START (현행판 줄은 그대로 남김 · START = 사본)
| 현행판 | 판정 | START |
|---|---|---|
| :6 1. 비밀번호·로그인·계정 정지 | 유지 + 색인 줄 | START 4절 `- :6 …` |
| :14 2. ③ 노출순위·프록시 | 유지 + 색인 줄 | START 4절 `- :14 …` |
| :23 3. 대장↔쿠팡 매칭·노출상품명 | 유지 + 색인 줄 | START 4절 `- :23 …` |
| :30 4. 관리대장·결과 시트·마스터 | 유지 + 색인 줄 | START 4절 `- :30 …` |
| :42 5. 재고 역기록 | 유지 + 색인 줄 | START 4절 `- :42 …` |
| :47 6. 체험단 | 유지 + 색인 줄 | START 4절 `- :47 …` |
| :52 7. 통합판매현황 | 유지 + 색인 줄 | START 4절 `- :52 …` |
| :59 8. 앱 실행·야간 일정 | 유지 + 색인 줄 | START 4절 `- :59 …` |
| :67 9. 정산 기동·회차·재시도 | 유지 + 색인 줄 | START 4절 `- :67 …` |
| :77 10. 정산 수집 범위 | 유지 + 색인 줄 | START 4절 `- :77 …` |
| :93 11. 정산 증빙 원본 | 유지 + 색인 줄 | START 4절 `- :93 …` |
| :100 12. 정산 산식 | 유지 + 색인 줄 | START 4절 `- :100 …` |
| :122 13. 정산 대상 상품·관리 몫 | 유지 + 색인 줄 | START 4절 `- :122 …` |
| :133 14. 위탁정산서 형식·발행·검산 | 유지 + 색인 줄 | START 4절 `- :133 …` |
| :147 15. 추정 금지·예정분 | 유지 + 색인 줄 | START 4절 `- :147 …` |
| :156 16. 셀독 정산서·계약 | 유지 + 색인 줄 | START 4절 `- :156 …` |
| :164 17. 실행 결과 종합 | 유지 + 색인 줄 | START 4절 `- :164 …` |
| :169 18. 셀독전환자 | 유지 + 색인 줄 | START 4절 `- :169 …` |
| :173 19. 계약자별 상품 현황 | 유지 + 색인 줄 | START 4절 `- :173 …` |
| :176 20. 배포·업데이트·output | 유지 + 색인 줄 | START 4절 `- :176 …` |
| :181 21. 개발·검증·세션 운영 | 유지 + 색인 줄 | START 4절 `- :181 …` |
| :182 - 핸드오프 = STATE.md · 결정 = DECISIONS D번호 · | 사본(21절 전체 · 주입에서 잘리던 절) | START 3절 같은 줄 |
| :183 - 기능 SSOT = `designs/FEATURE_INVENTORY.m | 사본(21절 전체 · 주입에서 잘리던 절) | START 3절 같은 줄 |
| :184 - 개선안 = 검증 약화·정책 결정 누락 안 됨(바꿀 D항목 함께) ·  | 사본(21절 전체 · 주입에서 잘리던 절) | START 3절 같은 줄 |
| :185 - 게이트 = 통과 내용 키 기록·run_checks는 PC 전체 한 번 | 사본(21절 전체 · 주입에서 잘리던 절) | START 3절 같은 줄 |
| :186 - 정산 표본 전후 = 묶어서(발행 전 1회·금액 바뀌는 수정 3건마다) | 사본(21절 전체 · 주입에서 잘리던 절) | START 3절 같은 줄 |
| :187 - 코드 수정 검증 = 재현 시험+관련 오프라인 시험+바퀴 끝 게이트 1 | 사본(21절 전체 · 주입에서 잘리던 절) | START 3절 같은 줄 |
| :188 - 새 세션·카드 = 통제 세션만 · 하위 세션 = 인계 파일 갱신 후  | 사본(21절 전체 · 주입에서 잘리던 절) | START 3절 같은 줄 |
| :189 - 감사 E절 답(판매 현황 탭 안 만듦·관리 시작 달 보류 등) (D- | 사본(21절 전체 · 주입에서 잘리던 절) | START 3절 같은 줄 |
| :182 옛 '세션 시작 = STATE + 이 파일' | 낡은 문구 → '주입된 START·STATE(다시 안 읽음)·주제 작업 때 이 파일 그 절(전역 D-034)' + D-458 | 현행판:182·START 3절 |
| :188 정산 '소유자 결정' 건(D-288) | R4 예외 표시 | 현행판:188·START 3절 |

## C. STATE.md 106줄·54,799자 → 90줄·7,178자
| 줄 | 내용(앞부분) | 판정 | 이동처 |
|---|---|---|---|
| 1 | # STATE <!-- 누적 금지. 매 세션 종료 시 /session-c | 유지(9천 자 더함) | STATE:1 |
| 2 | - BUILD_TAG: R268 · 세션 시작 = STATE.md + ` | 낡은 문구 고침(세션 시작 D-034)·R270 | STATE:2 |
| 3 | - **현재 Step(12-09 R269)**: **output56 분석 | 압축(R269 요지) | STATE:4 · 원문 = 백업 |
| 4 | ## 이번 세션 완료 (R264~R266 · 11-29~12-04) —  | 이동(완료 경과) | 백업 STATE.md:4 |
| 5 | ## 다음 작업 (우선순위 순 · 번호 고정 · 지우지 않음 D-011  | 유지(머리) | STATE 같은 머리 |
| 6 | - T-205 [완료 R268 — output56 12-08: 정산집계  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 7 | - T-207 [진행 · output56 12-08 = R268 설치·샵 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 8 | - T-208 [Claude · 하위 세션 · output57 12-10 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 9 | - T-209 [Claude · 하위 세션 · output57 = 작동  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 10 | - T-206 [Claude · 통제 세션 · claude-global  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 11 | - T-202 [Claude · 하위 세션 t-202-203 local_ | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 12 | - T-203 [Claude · 소유자 12-04 "2번 (가)로 진행해 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 13 | - T-204 [🔒소유자 · 하위 세션 정리 대조 12-07 `outpu | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 14 | - T-196 [완료 R264 `be8f06f` — 남은 통제 판단 4건 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 15 | - T-130 [구현·병합 R257 `cceda1d` · D-414·D- | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 16 | - T-185 [Claude 대조 끝 → 소유자 확인 · 출처 = '쿠팡 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 17 | - T-187 [Claude · T-183 남음] **RG 이월 물류비  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 18 | - T-181 [Claude·통제 판단 · 산식 잔여 · R253 완료  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 19 | - T-180 [설치 후·운용 로그 · R253 완료 항목에서 옮김] * | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 20 | - T-179 [Claude · T-177 후속 · 보고 = side-s | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 21 | - T-59 [zip R265c 생성 11-30 22:04 — maste | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 22 | - T-166 [병합 R251 `98e2512` — 제로셀 D-397 ① | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 23 | - T-167 [소유자 · T-166 ①] **정산전용상품 '구분' 빈  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 24 | - T-168 [결과 시트 쓰기 끝 11-24 — 소유자 'A로 진행해줘 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 25 | - T-170 [Claude · 정산 받기 코드 · 첫 view 실행 때 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 26 | - T-150 [구현·병합 R245 — 시뮬레이션 결함 ①②③④ 수정 ` | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 27 | - T-149 [구현 R243 `9f890a3` · D-371 · 구글시 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 28 | - T-151 [소유자 결정 · 근거 = T-154] **속도 단축 다음 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 29 | - T-137 [병합 R243 `002d843` — 구현 `ae26016 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 30 | - T-131 [Claude · 다음 회차 · 낮음] **A1 '관리 몫 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 31 | - T-132 [구현·병합·zip R242c — D-357~D-361 · | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 32 | - T-134 [병합 R243 `4304e27` · D-365·D-367 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 33 | - T-139 [① 복구 R247 — `1963e1c` 전 T-59 원문 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 34 | - T-140 [설치 후 · 대조 C3 · D-348] **exe Ope | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 35 | - T-141 [Claude·소유자 로그인 · 대조 C4] **새 정산서 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 36 | - T-143 [통제 판단 · 금액 0 · 대조 C6] **D-333 근 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 37 | - T-144 [Claude · T-100 배포 뒤 · 대조 C7 · D | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 38 | - T-146 [결과본만 11-25 — 묶음 H · 원본 `output\ | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 39 | - T-148 [통제 판단·소유자 로그인 · 대조 C11] **categ | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 40 | - T-126 [Claude · 소유자 결정 = A3·A4 시작 · 예상 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 41 | - T-129 [Claude · 소유자 결정 = 시작 시점] **감지 1 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 42 | - T-57 [추정 해소 R242 — output40: 11-18 회차  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 43 | - T-120 [Claude · 원인 = 사실+추정 정리됨 · 고칠지 소 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 44 | - T-122 [부분 완료 R238 — D-339 자동 재받기·D-341 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 45 | - T-124 [부분 완료 R238 — admiring-benz 병합 · | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 46 | - T-118 [Claude · 앱 레인 A · D-333] **반품 접 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 47 | - T-51 [구현 R248 `41f08f2`(브랜치 `claude/st | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 48 | - T-116 [부분 R237 — 규칙값 함수 `settlement_fe | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 49 | - T-114 [Claude · 12월 정산 뒤] **새 4계정 정산서  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 50 | - T-82 [11-25 묶음 H 확인 — D-389 제외 = 이미 구현 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 51 | - T-78 [Claude · 사무실·소유자] **S4 fee-detai | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 52 | - T-156 [통제 판단 · output42 후속] **분석 `outp | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 53 | - T-77 [소유자 로그인 · 11-18 대부분 끝] **계정 윙 화면 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 54 | - T-90 [Claude · 자료 대기] **윙 광고 공제 차이 0** | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 55 | - T-92 [Claude · 자료 = T-77] **광고 일별 보고서  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 56 | - T-93 [Claude·소유자 로그인] **지급 흐름 재수집(지급일  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 57 | - T-94 [Claude·소유자 로그인] **밀크런 원문** — 구간  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 58 | - T-80 [Claude · 11-18 대부분 끝] **윙 화면 남은  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 59 | - T-86 [Claude · T-5 뒤] **레인 B 반품 재대조**  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 60 | - T-76 [Claude · 진행 끝 · 남은 일은 T-77·T-80] | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 61 | - T-74 [소유자 로그인 · Claude 조회만] **지난달 주문별매 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 62 | - T-72 [D-288 미확정 · 재발행 = 🔒소유자] **11-03  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 63 | - T-64 [D-288 판단 나눔] **미정산 장부·② 세부 규칙**  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 64 | - T-61 [소유자 확인] **안재영 정산서 확인** ①~⑤(`T60_ | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 65 | - T-107 [🔒소유자 — 계약 사실] **T-33 판정 '확인 필요' | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 66 | - T-108 [🔒소유자 조치] **보안 정리** — 모두싸인 비밀번호  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 67 | - T-109 [소유자 확인 · 설치 때] **output 내보내기 도구 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 68 | - T-110 [Claude · 낮음] **세션 대조 잔여** — BI_ | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 69 | - T-62 [소유자·운용 PC] **잔여 Chrome** — 11-16 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 70 | - T-58 [소유자 결정] **T-56 재발 방지 제안**(`outpu | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 71 | - T-5 [소유자·급함] **로그인 막힌 계정** — aehee5505 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 72 | - T-44 [소유자 확인] **T-41 샘플 확인 8건** ③~⑧. | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 73 | - T-50 [소유자] **운용 PC 확인** — '날짜 지정' ③ ·  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 74 | - T-43 [소유자 · T-38 때] **구글 계정 OAuth 1회 허 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 75 | - T-39 [23 원인 풀림 11-24 레인 C `f4f212f` —  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 76 | - T-36 [🔒소유자 — 계약 조건] **셀독 정산서 목표수익금 입력  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 77 | - T-35 [소유자 확인] **셀독 정산서 6장 검토(R179)**. | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 78 | - T-37 [소유자] **쿠팡 고객센터 문의 3건**(+ 76-2 신상 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 79 | - T-20 [소유자·운용 PC] **순위 빈 칸 채우기** — 지난 빈 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 80 | - T-27 [소유자 확인] **받는 목록 대조 '확인 필요' 14종** | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 81 | - T-25 [4레인·산식 병합 끝 R253 · 남은 = T-179 끝까 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 82 | - T-31 [소유자 확인] **에벤에셀 옛 대장 상품 관리 편입**(G | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 83 | - T-32 [🔒소유자] **경계 점검 B1~B6**. | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 84 | - T-33 [소유자 실행] **전 계정 출처 판정 → 전체 실행**. | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 85 | - T-2 [Claude·소유자 로그인] **주문별 매출 1~4월** — | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 86 | - T-3 [설치 후] **라이브 음성 확인**: `is_suspende | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 87 | - T-4 [설치 후] **설치 후 확인**: 부가세 상세 '요청됨'(h | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 88 | - T-7 [소유자] **hellojin 광고 500**. | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 89 | - T-8 [소유자] **위탁정산서 '확인 필요' 14계정**. | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 90 | - T-9 [운용 PC·N11은 소유자] **셀독전환자 2단계 운용 준비 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 91 | - T-10 [미정] 정산 대기 처리. | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 92 | - T-11 [미정] 계약자 정산표 발송 판단. | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 93 | - T-12 [미정] 9계정 이력 복구. | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 94 | - T-13 [미정] 관리 범위 보강(D-159). | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 95 | - T-14 [미정] 재고 물류·직원 매뉴얼. | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 96 | - T-16 [소유자 결정] **session-close 속도 개선안** | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 97 | - T-17 [소유자 승인 필요] **build.bat 압축 = D-20 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 98 | - T-158 [병합 R248 `5e61062` · D-383(재시도 남 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 99 | - T-159 [병합 R248 `48e0469` · D-384 · 남은  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 100 | - T-160 [샵마인 '내가 별도 작업 없이 진행되도록 수정해줘'(11 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 101 | - T-161 [병합 R248 `1f9f3f5` · D-382 · 남은  | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 102 | - T-162 [병합 R248 `e09e23a` · D-390(옵션 분리 | 압축(상태·제목만) | 원문 = 백업 STATE.md 같은 줄 |
| 103 | ## 미해결 이슈 | 유지(머리) | STATE 같은 머리 |
| 104 | - (1207-C1 · t-197 보고 · 통제 판단 대기) 2회째 판독 | 압축(요지 3줄) | STATE '미해결 이슈' · 원문 = 백업 |
| 105 | ## 주의 | 유지(머리) | STATE 같은 머리 |
| 106 | - 통제 세션 = '◆ Coupang Analytics'(local_8d | 압축(4줄) | STATE '주의' · 원문 = 백업 |

## D. 메모리 98파일(색인 포함)
| 파일 | 판정 | 이동처 | 메모리에 남는 것 |
|---|---|---|---|
| MEMORY.md | 이동(6,765자 → 1,500자 이하) | 원문 그대로 `index-full.md` | 주요 22개 링크 + 전체 목록 링크 |
| analysis-request-no-code-change.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| api-productid-source-vendor-items-with-vendoritems.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| app-scope-no-orders-shopmine.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| business-context-consignment-creditors.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| code-health-regression-gate.md | 위치 안내(전역·CLAUDE.md 같은 뜻) | CLAUDE.md '코드 건강 규칙' | '현행 = …' 한 줄 + 원문 백업 경로 |
| commit-4bundle-automation.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| commit-with-design-and-memory.md | 유지(사실·경위·위치 안내) · R9 '(사용자/소유자 지시)' 원문 없음 → 확인 목록 | — | 그대로 |
| contractor-settlement-payout-ratio.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| coupang-blocks-paste-requires-typing.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| coupang-official-reference.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| coupang-openapi-not-available-consignment.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| coupang-sales-data-lag.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| coupang-search-prime-then-fetch.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| coupang-session-short-lived.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| daily-stats-keyword-freeze.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| date-column-run-date-rule.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| decision-design-concept-261003.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| decision-storage-gsheet-4rules.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| detail-image-extraction.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| diagnostic-commands-pop-consoles.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| domain-design-elaboration-261005.md | 유지(아카이브·경위) | — | 그대로 |
| exe-packaging-deploy.md | 유지(사실·경위·위치 안내) · R9 '(사용자/소유자 지시)' 원문 없음 → 확인 목록 | — | 그대로 |
| feature-ledger-registry.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| feature-pipeline-single-run-lock.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| feature-sale-status-mismatch-flag.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| feature-sales-summary-first-sheet.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| feature-settlement-status-monitoring.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| feature-shopmine-pw-sync.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| feature-transfer-settlement.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| feature-vid-source-from-product-list.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| feedback-accuracy-over-speed-and-lane-handoff.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| feedback-control-session-only.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| feedback-design-extend-not-redo.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| feedback-heavy-tasks-sequential.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| feedback-no-human-approval-queues.md | 위치 안내(전역·CLAUDE.md 같은 뜻) | D-070·D-157 · CLAUDE.md:45 | '현행 = …' 한 줄 + 원문 백업 경로 |
| feedback-settlement-1000won-material.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| feedback-settlement-decision-delegation.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| feedback-settlement-no-per-item-questions.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| fingerprint-consistency.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| fix-from-real-evidence.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| gsheet-unified-spec.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| handoff-architecture-parallel-260928.md | 유지(아카이브·경위) | — | 그대로 |
| handoff-design-mockup-261006.md | 유지(아카이브·경위) | — | 그대로 |
| handoff-domain-design-260928.md | 유지(아카이브·경위) | — | 그대로 |
| handoff-hui-ui-fixes-260930.md | 유지(아카이브·경위) | — | 그대로 |
| handoff-operation-data-model-261001.md | 유지(아카이브·경위) | — | 그대로 |
| handoff-session-260929-continued.md | 유지(아카이브·경위) | — | 그대로 |
| handoff-session-261002.md | 유지(아카이브·경위) | — | 그대로 |
| handoff-session-261004.md | 유지(아카이브·경위) | — | 그대로 |
| handoff-session-261005.md | 유지(아카이브·경위) | — | 그대로 |
| handoff-session-261006.md | 유지(아카이브·경위) | — | 그대로 |
| impl-d10-cs-tracker-261005.md | 유지(아카이브·경위) | — | 그대로 |
| impl-d2-sourcing-261006.md | 유지(아카이브·경위) | — | 그대로 |
| impl-d8-absorb-ledger-261005.md | 유지(아카이브·경위) | — | 그대로 |
| impl-home-trend-widgets-261006.md | 유지(아카이브·경위) | — | 그대로 |
| impl-integrated-app-shell-261005.md | 유지(아카이브·경위) | — | 그대로 |
| input-ledger-format.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| inventory-api-rfm-search.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| io-definition-spec.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| keep-existing-app-running-until-integrated.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| keyword-methodology-ai-anchor.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| ledger-scoped-tracking.md | 유지(사실·경위·위치 안내) · R9 '(사용자/소유자 지시)' 원문 없음 → 확인 목록 | — | 그대로 |
| login-2fa-location-based.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| login-block-session-first-circuit-breaker.md | 유지(사실·경위·위치 안내) · R9 '(사용자/소유자 지시)' 원문 없음 → 확인 목록 | — | 그대로 |
| login-policy-real-browser-only.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| monster-functions-extinct-260929.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| naver-shopping-api-terminated.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| no-silent-fallback-principle.md | 위치 안내(전역·CLAUDE.md 같은 뜻) | 전역 4절 · CLAUDE.md:50 | '현행 = …' 한 줄 + 원문 백업 경로 |
| pipeline-3stage-separation.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| plain-language-no-jargon.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| policy-memory-to-claudemd-200line.md | 위치 안내(전역·CLAUDE.md 같은 뜻) | START 2절 · 전역 5절 | '현행 = …' 한 줄 + 원문 백업 경로 |
| policy-per-domain-sessions.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| product-name-convention-ledger-vs-result.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| project-hq-split-261011.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| project-openchat-member-contract-match.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| project-seldoc-monthly-sales-reverse-separate.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| proxy-integration-off-261001.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| proxy-ip-policy-by-context.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| proxy-live-test-261002.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| proxy-rotation-design-261002.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| rank-antiblock-circuit-breaker.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| rank-blocked-placeholder-50.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| reboot-recovery.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| recommend-new-session-when-degraded.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| respond-in-korean.md | 위치 안내(전역·CLAUDE.md 같은 뜻) | 전역 1절 | '현행 = …' 한 줄 + 원문 백업 경로 |
| runtime-ui-and-always-on.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| sales-data-api-vi-detail-search.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| seldoc-output-format.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| semi-auto-rank-and-exposed-name.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| session-handoff-exact-rank-required.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| settlement-batch-download-decisions.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| settlement-domain-knowledge.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| settlement-statement-rules.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| shopmine-architecture.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| staff-manual-pdf.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| verify-by-data-not-status.md | 유지(사실·경위·위치 안내) | — | 그대로 |
| wing-keyword-data-subscription-gated.md | 유지(사실·경위·위치 안내) | — | 그대로 |

## E. 적용 전 규칙과 다른 점(뜻이 바뀌는 곳 — 모두 전역 승인 수치)
1. 메모리 색인 30~50줄·초과분 CLAUDE.md 이관 → 1,500자 이하·초과분 `index-full.md`(전역 R8 · D-039).
2. STATE 100줄 → 100줄 + 9천 자(전역 D-035).
3. 세션 시작 'STATE+CURRENT_RULES 읽고' → 주입된 START·STATE 다시 안 읽음·주제 작업 때 현행판 그 절(전역 D-034). 첫 주입 = 현행판 두 조각(16,679자) → START(약 3,800자).
4. R4: CLAUDE.md:49·50(현 :45·:46)·현행판 21절 D-288 줄에 `[예외: 전역 D-033 — 정산 판정은 규칙으로 정해진 판정]` 표시(뜻은 그대로).
- 그 밖에 바뀐 규칙 없음.
