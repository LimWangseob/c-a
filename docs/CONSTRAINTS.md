# 제약 — 보안·정책 (CONSTRAINTS)

> 📦 2026-11-05 `CLAUDE.md` 에서 **원문 그대로** 옮김(D-151·대조표=`docs/decisions/claudemd-move-2026-11-05.md`). ⛔세션에 자동으로 안 읽힘 — 해당 작업 전에 직접 읽는다. 상시 규칙 한 줄 요약은 `docs/START.md` 3절(옛 '상시 규칙' 줄이 지금 있는 곳 = 이 파일 끝 절 · D-459·D-479). 결정이 어긋나면 `docs/DECISIONS.md` 가 기준(뒤 항목 우선)이고, 어긋남은 작업 전에 보고한다.

## 제약 (보안·정책)
- **🔒 로그인 정책 고정(DESIGN §4 — 변경 금지)**: **실제 Chrome + CDP 자동입력만.** ⛔ HTTP 폼-POST 위장 로그인(`requests`+UA/sec-ch-ua/Sec-Fetch 위장 + Akamai `_abck` 재생, 옛 `http_login.py` 방식) **도입 금지**(정책 위반 + 라이브에서 Akamai 차단으로 실제 불가). 브라우저는 **기본 숨김**(offscreen), 2차인증 등 사람 필요 시에만 **로그로 예고 후** 표시. **판매·순위를 도는 앱 하나 안에서 rank_browser와 로그인 브라우저를 함께 열지 말 것**(정산 프로그램은 따로 도는 것이 정상 = 현행판 9절 · 개발·시험 세션이 라이브를 또 띄우는 것은 금지 · sync playwright 는 한 스레드에 1개 — 중첩 시 "asyncio loop" 에러). `WingBrowser.__enter__`는 실행 전 그 프로필의 **잔여 Chrome 자동 정리**(프로필 잠금→포트 미개방 방지). 판매데이터 없음은 **정상 처리**(오류 아님).
- **지문/TLS 위조(stealth/fingerprint spoofing) = 하드 금지 아님·소유자 판단(2026-09-14 정정)**. 자기 상품 순위 확인은 위법 아님. 단 **정직한 실무 조언(소유자 보호)**: Akamai가 지문 불일치를 가장 잘 잡아 **위탁계정 밴 위험이 최대**(샵마인도 미사용=실제 Chromium) → 안전·유효한 것부터(실제 타이핑·마우스 입력 재현=허용·구현됨), 지문 쪽은 비핵심 컨텍스트 테스트+협의로 신중히. Claude가 일방적으로 금지하지 말 것.
  - **진행 승인(2026-09-14 소유자)**: 낮은위험 1·2단계 착수 = **①UA·클라이언트힌트 정합**(하드코딩 UA↔userAgentData 불일치 제거·실제 크롬 버전 일치) + **②자동화 흔적 정리**(webdriver 등 점검). 고위험 3단계(TLS/JA3·`_abck` 재생)는 별도 협의. 원칙=**정합(진짜에 맞추기)** 위주, 실효성은 핫스팟 A/B로 검증.
- **🔒 순위 조회 정책(2026-09-15 고정, DESIGN §5.2·§4.6)**: 쿠팡 순위는 **반자동(보이는 창에서 앱이 자동 타이핑+Enter, 화면만 읽음)만.** ⛔ **offscreen 자동 순위검색(공개 SERP 직접 fetch/네비)은 폐기**(라이브 실증 warm IP서 0/237 전멸 vs 반자동 237/237 완주). `_backfill_ranks`/`_measure_unfilled_once`/`_count_unfilled_ranks`(offscreen 순위백필)는 폐기·**물리 삭제**(2026-09-26). **전체실행 = ①반자동 → ②키워드선정(offscreen 노출측정 없음·단 쿠팡 자동완성=연관검색어는 사용) → ③반자동, offscreen 전무.** 노출측정·병렬 순위 코드(`organic_ranks`·`_batch`·`measure_ranks`)는 물리 삭제(D-026).
- **🔌 노출순위 프록시(2026-10-01, config.json 키 없으면 ON — 설정 탭에서 끔)**: **비로그인 공개검색만** 프록시 뒤로 보냄 — ③순위 + ②쿠팡 자동완성·키워드 추천 탭·순위 조회 탭(D-031, `proxy_pool.public_search_proxy`). ⛔ **로그인·판매수집엔 절대 미적용**(위탁계정 밴 위험). **fail-closed**(ON인데 유효 프록시 없음=순위만 스킵·직접연결 우회 금지). URL=`proxies.txt`(gitignore, 평문 금지)·토글=`config.json proxy/enabled`·인증=`proxy/allow_auth`(HTTP user:pass만, SOCKS5 user:pass 거부). **라이브 실측(2026-10-02)**: DataImpulse 한국 주거용(회전 sticky)=통과(발견율 100%·하드차단 0)·Decodo 고정ISP=번아웃(≈7검색 뒤 영구차단)·**코드(CDP Fetch 인증)는 무결**. 원인=순수 IP 평판. SSOT=[[proxy-integration-off-261001]]·[[proxy-live-test-261002]].
  - **egress 재회전 + 차단 egress IP 목록(2026-10-02 구현·[[proxy-rotation-design-261002]])**: 차단 시 **새 egress 로 회전 — 횟수 제한 없이 풀을 돌려 씀**(72시간 안 차단 이력 IP = 첫 바퀴만 건너뛰고 둘째 바퀴부터 다시 씀 · 이번 실행에 막힌 (주소, IP) = 계속 건너뜀, 쓸 IP 없으면 5분 대기 D-057 · 30분 쿨다운·당일중단 폐지 D-030). 차단당한 **실제 egress IP**(브라우저 IP에코)를 `rank_blocked_ips.json`(gitignore·72h TTL)에 기록→(재)기동 시 이력 IP **선제 skip**. 3경로(자동·반자동·전체실행) 전부. `drive_rank`·`proxy_blocklist`·`pick_rank_proxy`·신호 `_RANK_HALT["rotate"]`. proxies.txt=**sessid 여러 줄**(DataImpulse `;sessid.sNN`=서로 다른 고정 sticky IP 풀, 5~10줄 권장). 플래그/프록시 OFF면 기존 동작 동일.
  - **이미지 OFF 실험**: `config.json rank/block_images`=순위 이미지 로드 끔(`--blink-settings`·기본 OFF=이미지 켬). **라이브 판정 불가**(egress 평판 수분 변동으로 변수 분리 불가·깨끗IP가 이미지ON인데도 차단). 이미지≈SERP 60%(절감 잠재력)·**기본 OFF 유지**('이미지끄기=봇신호' 추정 반증 못함)·밤샘 규모로만 재검증.
  - **🔒 IP 정책=맥락별 반대([[proxy-ip-policy-by-context]])**: 로그인/수집=고정 IP(신뢰·2차인증)·순위(비로그인)=sticky 회전 여러 개(볼륨 번아웃 회피). "고정=신뢰"는 로그인에만 유효 — 순위에 옮기지 말 것(10-01 "회전 금지" 추론을 10-02 실측이 반증).
  - **🔒 흔적은 IP 따라(D-058·설계 원칙)**: 프록시로 IP 를 바꾸는 비로그인 브라우저 = 같은 IP 동안 흔적 누적·**IP 바뀌면 쿠팡 접속 전 쿠키·저장소 비움**. 단 **노출순위(③·[순위 조회] 탭) = 시크릿 창**(D-467 · 닫으면 흔적 사라짐)·주소마다 프로필 따로(D-057). 매번 비우기·계속 누적 둘 다 아님. 로그인·수집·정산=고정 IP+흔적 유지.
- **🔒 비밀번호 거부·재입력 = `docs/CURRENT_RULES.md` 1절**(까닭 = 위탁계정 5회 오류 = 잠금 · D-012·D-068·D-123·D-460). 여기는 구현 세부만: `classify_login()='error'`(#input-error=비번오류·계정잠금·휴면) → 반자동 재시도 건너뜀·`LoginCredentialError`로 그 계정 `done` 처리(야간·같은 날 자동 재개가 비번을 다시 제출하지 않음) · 소프트 차단(폼 정체·Akamai)만 반자동 1회 재시도 · 거부 기록 = `output/_로그인실패.json`(HMAC 지문) · 사유는 통합판매현황 소계에 표시.
- 폼에 `incogniaRequestToken`(Incognia 기기지문) + Akamai → **자동입력 100% 통과 보장 없음**. 2차인증/CAPTCHA는 열린 창에서 사람이 처리(수동 폴백).
- 비밀번호 = **DPAPI로 이 PC 전용 암호화**(`%LOCALAPPDATA%\coupang-analytics\creds.json`). 공유 파일·git·출력물에 평문 금지.
- 쿠키 주입한 새 브라우저는 판매분석 데이터API가 Akamai에 막힘 → **수집은 사람이 로그인한 그 세션/프로필 재사용에서만**.
- fallback 금지(try/except pass, silent None). 응답 한국어.

## 옛 CLAUDE.md '상시 규칙'(30~50줄)이 지금 있는 곳 (2026-12-27 D-479 — START 3절과 겹쳐 줄임)
> 옛 원문 = `git show fb81778:docs/CONSTRAINTS.md` 21~43줄 · 대조표 = `docs/decisions/rules-restructure-2026-12-13/claudemd-slim.md`. 현행 문장은 `docs/START.md` 3절 하나만 고친다(글 = `docs/start_text.toml` → `build_start.py`).
- 로그인 방식·완료 판정 · 프록시 · 순위 반자동 · 동시 개방 · 2차인증 · 지문/TLS · 사무실만·전체실행 순서·무인 강제종료 금지 · `output/` 등 삭제 금지 · 계정 삭제 · 자동 판단 · 조건 코딩 금지(D-229·D-410) · 정산 '소유자 결정' 건 = START 3절(통제 세션 확정 범위 = 현행판 21절 D-288)
- 비번 재입력·평문 로컬 금지 = 현행판 1절 · IP 정책 맥락별 반대·수집 세션 재사용·DPAPI = 이 파일 위 절
- 개발·운용 폴더 구조 동일(상대경로) = `docs/PITFALLS.md` 9번 · 구글 관리대장 실패 = 중단(D-134·D-366) = 현행판 4절
- 매칭·노출상품명·VID 없으면 오류 = 현행판 2·3절 · 키워드 동결·직원이 지운 키워드(D-387) = 현행판 4절과 `docs/FORBIDDEN.md` F-10 · 체험단 `set_marketing` = F-6 · 원장 링크(D-095) = F-5
- 폴백 금지 = 위 절 마지막 줄과 전역 `CLAUDE.md` 4절 · 판매 0건 = START 3절
