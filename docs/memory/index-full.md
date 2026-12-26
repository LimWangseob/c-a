---
name: index-full
description: "쿠팡 분석 메모리 전체 목록 — 12-13 줄이기 전 MEMORY.md 색인 원문 그대로(+색인에 없던 2개)"
metadata:
  type: reference
---

12-13 D-458 규칙 층 변환 때 `MEMORY.md`(6,765자)를 1,500자 이하로 줄이며 원문을 그대로 옮긴 목록. 규칙 본문은 `D:\coupang-analytics\docs\START.md`·`docs\CURRENT_RULES.md`·원장이 우선(메모리는 사실·경위·위치 안내).

## 진입점 (최신 먼저)
- ⭐⭐[2026-10-11 HQ(D:\commerce-hq)가 R0 기능 전부+정산 이관·새로 구축 — R0=운영 유지·전환 후 은퇴(D-035·D-036) · 현행 D-144: '치명 수정만'·HQ 알림 의무 적용 안 함](project-hq-split-261011.md)
- ⭐⭐**현재 핸드오프 SSOT = repo `STATE.md`**(2026-10-08 session-kit 전역 전환부터). 아래 handoff-* 메모리는 **아카이브**(recall만·새로 만들지 않음). 세션 종료=`/session-close`.
- [기록용: 구현 Wave1 통합 2026-10-06](handoff-session-261006.md) — 도메인 전용 세션 정책·master 통합·게이트15 · [⭐화면 시안 2026-10-06: 메뉴 v3.3 대13·중84·정의서137칸](handoff-design-mockup-261006.md) · [시안 승격1(공용위젯+홈추이)](impl-home-trend-widgets-261006.md)
- 구현 Wave1 1단계(전부 master 병합·남은=UI·config키·2·3단계): [D8흡수원장3종](impl-d8-absorb-ledger-261005.md) · [D10 CS트래커](impl-d10-cs-tracker-261005.md) · [D2 소싱](impl-d2-sourcing-261006.md) · [통합앱 셸](impl-integrated-app-shell-261005.md)
- [도메인 설계10+멀티플랫폼 2026-10-05](domain-design-elaboration-261005.md) — SSOT=designs/PLATFORM_INTEGRATION·SETTLEMENT_MODEL·DOMAIN_D2~D10·UI_SCREENS
- 이전 진입점(기록): [10-05](handoff-session-261005.md)·[10-04 설정URL분열](handoff-session-261004.md)·[09-30 H_ui](handoff-hui-ui-fixes-260930.md)·[운영대장4파일](handoff-operation-data-model-261001.md)·[아키텍처4계층](handoff-architecture-parallel-260928.md)·[도메인분리](handoff-domain-design-260928.md)

## 사업·범위·결정
- [⛔별건: 신규 셀독 관리 현황 표 9·10월 역산→11월 추정 = DECISIONS·STATE와 섞지 않음(12-01)](project-seldoc-monthly-sales-reverse-separate.md) — 담당=별도 세션 셀독 매출 현황(내부 보고용)·일괄 정리 제외(핀은 소유자가 직접)
- [정산 공지방 377명↔계약자 대조 — 11-04 재확인: 옛 '아님 21'은 틀림→아님 7·나머지 재대조 안 함](project-openchat-member-contract-match.md)
- [⭐⭐사업 맥락: 커머스 판로·위탁관리·사업4종·채권자 370명/300억](business-context-consignment-creditors.md) · [앱 범위: 주문배송=샵마인·우리=등록+관리+통계+CS(D10)](app-scope-no-orders-shopmine.md)
- [디자인 컨셉(보라)·통합앱 적용](decision-design-concept-261003.md) · [저장소=구글시트+규칙4](decision-storage-gsheet-4rules.md) · [입출력 정의서137칸](io-definition-spec.md)
- [정산 D8 확정 사실(운용·API·규칙 — 상태는 STATE.md)](settlement-batch-download-decisions.md) · [정산 도메인 지식 D8](settlement-domain-knowledge.md) · [셀독계정상품이력관리원장(옛 셀독등록원장)=별도 파일만·대장 주소 금지(D-095·D-100)·정산 계정 출처=원장+정산전용계정 시트(D-103)](feature-ledger-registry.md)
- [판매상태 불일치 경고](feature-sale-status-mismatch-flag.md) · [VID 출처=상품조회·옵션분리](feature-vid-source-from-product-list.md)
- [셀독전환자 ①②103계정 정산 — 1단계 로그인 확인(D-111) · 2단계 매일 00:10 무인 실행과 함께 정산 자료 받기(D-187 · 시각 D-372)](feature-transfer-settlement.md)
- [⭐셀독 정산서 규칙: 저장=D:\토탈셀러\쿠팡 정산 자료·원천=앱 수집분만·쿠팡 실지급→계약 7:3(계정 합산)](settlement-statement-rules.md)
- [계약자 정산(연다인·장대익·서달원) = 쿠팡 실지급 × 계약 조건·원가 계산 없음 D-152](contractor-settlement-payout-ratio.md)

## 작업 원칙(피드백·정책)
- [⛔불변·전역: 메모리30~50줄·CLAUDE.md<200·핸드오프=STATE.md·DECISIONS D-번호 append-only·종료=/session-close·커밋[R{n}]](policy-memory-to-claudemd-200line.md) — session-kit 전역 일원화. SSOT=전역 CLAUDE.md
- [⭐정확도 우선·레인 간 요청 규칙](feedback-accuracy-over-speed-and-lane-handoff.md) · [⭐도메인별=전용 세션(worktree)](policy-per-domain-sessions.md) · [통합 전 기존 앱 무중단](keep-existing-app-running-until-integrated.md)
- [⛔정산 차이 100원 이상 = 큰 차이(작다고 넘기지 말 것·11-15 소유자)](feedback-settlement-1000won-material.md) · [⛔정산 소유자 결정 = 통제 세션이 차이 0 기준 판단(D-288)](feedback-settlement-decision-delegation.md) · [정산 상품 포함 여부 건별 질문 금지·일반 규칙(D-410)](feedback-settlement-no-per-item-questions.md)
- [⭐사람 승인 대기열 금지 — 근거 남기는 자동 판단(규칙→데이터→AI)·D-070](feedback-no-human-approval-queues.md)
- [무거운 실행 동시 허용 = D-310(11-18 · 옛 하나씩 폐기)](feedback-heavy-tasks-sequential.md) · [기능 목록 SSOT=designs/FEATURE_INVENTORY.md(D-022)]
- [시안 적용=더하기(재작성 금지)](feedback-design-extend-not-redo.md) · [분석 요청=수정 금지](analysis-request-no-code-change.md) · [실측 근거 수정](fix-from-real-evidence.md) · [데이터로 검증](verify-by-data-not-status.md)
- [폴백 최소화](no-silent-fallback-principle.md) · [코드 건강 게이트](code-health-regression-gate.md) · [괴물함수 전멸](monster-functions-extinct-260929.md) · [판단 흐려지면 새 세션](recommend-new-session-when-degraded.md)
- [커밋=코드+설계+메모리](commit-with-design-and-memory.md) · [커밋 4묶음 자동화](commit-4bundle-automation.md) · [쉬운 말](plain-language-no-jargon.md) · [한글](respond-in-korean.md) · [진단명령 최소화](diagnostic-commands-pop-consoles.md)

## 실행·로그인
- [실행 UI=app_qt·상시가동·설정일원화](runtime-ui-and-always-on.md) · [재부팅 복구 --resume](reboot-recovery.md) · [파이프라인 동시실행 방지(교차프로세스잠금)](feature-pipeline-single-run-lock.md)
- [로그인=실제 Chrome+CDP만](login-policy-real-browser-only.md) · [2차인증=위치기반](login-2fa-location-based.md) · [차단=세션우선+서킷브레이커](login-block-session-first-circuit-breaker.md) · [세션 하루내 만료](coupang-session-short-lived.md)
- [OpenAPI 불가→WING 세션](coupang-openapi-not-available-consignment.md) · [샵마인=WebView2](shopmine-architecture.md) · [⛔샵마인 비번 동기화 항상(D-454)·하루1회 대조·대장 자동갱신=D-195](feature-shopmine-pw-sync.md)

## 입력·수집
- [입력=셀독 관리대장(헤더2행·첫줄·괄호=AI판단·10-19 개편 헤더·숨긴 행=판매중지·체험단 시트=시작일·회사보유재고 열 접두·오입력 계정ID 제거 D-092·093)](input-ledger-format.md) · [대장 스코핑·AI 매칭+VID 고정(D-009)](ledger-scoped-tracking.md) · [판매 API vi-detail-search](sales-data-api-vi-detail-search.md) · [재고 API orderableQuantity](inventory-api-rfm-search.md)
- [⭐통합 판매현황=결과 첫 시트·위 대시보드(차트·순위)+일별 상세 31일·관리 상품 기준·일별 4/1 소급·관리 상품 전체=같은 상품명 VID 포함·⑤ 순위=최근 1개월 30일(D-064·D-094·D-107·D-110)](feature-sales-summary-first-sheet.md)
- [결과 구글시트 활용 매뉴얼 PDF(직원용)·output/직원매뉴얼·tools/build_staff_manual.py·화면 이름 그대로](staff-manual-pdf.md)
- [⛔배포 zip 생성·결과 구글시트 반영 = 통제 세션만(일원화·10-21) — 사본 마스터 반영 시 오입력 계정ID 노출 사고](feedback-control-session-only.md)
- [판매데이터 익일반영](coupang-sales-data-lag.md) · [productId 소스 API](api-productid-source-vendor-items-with-vendoritems.md) · [상품명 규약(대장=담당자·결과=노출명)](product-name-convention-ledger-vs-result.md)

## 키워드·순위
- [키워드 방법론(AI앵커)·띄어쓰기=별개](keyword-methodology-ai-anchor.md) · [매일 통계·키워드 동결](daily-stats-keyword-freeze.md) · [네이버쇼핑 API 종료](naver-shopping-api-terminated.md) · [Wing 키워드 구독게이팅](wing-keyword-data-subscription-gated.md)
- [파이프라인 3단계](pipeline-3stage-separation.md) · [핵심=정확 등수 매일](session-handoff-exact-rank-required.md) · [반자동 순위+노출명](semi-auto-rank-and-exposed-name.md) · [안티차단·간격45~75s·바퀴반복D-053·프로필IP별D-057·검색창 없는 IP=불량 D-090](rank-antiblock-circuit-breaker.md)
- [붙여넣기 차단·타이핑만](coupang-blocks-paste-requires-typing.md) · [프라임 후 fetch](coupang-search-prime-then-fetch.md) · [50위 placeholder](rank-blocked-placeholder-50.md) · [지문 정합1·2](fingerprint-consistency.md)
- [⚠IP 정책 맥락별 반대·흔적은 IP 따라 D-058](proxy-ip-policy-by-context.md) · [프록시 라이브 실측](proxy-live-test-261002.md) · [egress 회전+차단IP](proxy-rotation-design-261002.md) · [프록시 통합 초기](proxy-integration-off-261001.md)

## 출력·배포·참조
- [출력=셀독 서식](seldoc-output-format.md) · [날짜컬럼=실행날짜](date-column-run-date-rule.md) · [구글시트 통합 스펙·계정목록 9열 D-106·D-109](gsheet-unified-spec.md) · [상세 이미지 추출(CDP)](detail-image-extraction.md)
- [exe 배포·Defender 제외](exe-packaging-deploy.md) · [⭐쿠팡 WING 도움말 133편 학습 KB=docs/COUPANG_WING_HELP_KB.md(재학습 금지)](coupang-official-reference.md) · [정산 실행흐름(시간표 = 현행판 8·9절·전체실행 버튼 D-055 동시 기동·①대기·사람이 끄면 함께 종료 D-020·같은 회차 재실행 금지·옛 08:00 예약 자동삭제 D-091)·상태 카드](feature-settlement-status-monitoring.md)

## 색인에 없던 파일(12-13 추가)
- [세션 인계 2026-09-29 이어감(아카이브)](handoff-session-260929-continued.md) · [새 세션 진입점 2026-10-02(아카이브)](handoff-session-261002.md)
