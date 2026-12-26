# FORBIDDEN — coupang-analytics 전용 금지 목록

- 이 프로젝트에만 걸리는 금지. 모든 프로젝트에 걸리는 금지 = `D:\claude-global\docs\FORBIDDEN.md`. 번호(F-n·N-n)는 전역과 이어 쓰고 다시 쓰지 않는다.
- 2026-12-27 전역 파일에서 글자 그대로 옮김(D-479) — 소유자 01:43 "특정 프로그램에 관련된 부분은 전역으로 올리지 않습니다" · 01:46 "모두 추천대로". 뜻을 밝히는 말은 원래 줄을 고치지 않고 아래 '덧붙임' 줄로만 적는다.

## 금지 목록

- F-5 [프로젝트:coupang-analytics · 없음] 설정 탭 '원장 링크'(config `registry/url`)에 관리대장 주소를 넣지 않음, 셀독등록원장_자동화용만 — 소유자 2026-10-21 "셀독등록원장_자동화용 주소임 · 삭제해줘" (D:\coupang-analytics\docs\DECISIONS.md D-095, 대조 일치) · 소유자 2026-12-12 10:37 "모두 추천대로 해줘"(R9 확인 목록 X5 추천 승인, D:\rea 세션 — 장부 `C:\Users\user\.claude\ledgers\rea\owner.jsonl`)
- F-6 [프로젝트:coupang-analytics · 없음] 체험단 자동값을 마케팅 칸(`set_marketing`)에 넣지 않음(넣으면 `has_marketing`이 켜져 수집 주기가 바뀜) — 소유자 2026-10-19 "1번 체험단 시작일 자동 연결 진행" (D:\coupang-analytics\docs\DECISIONS.md D-086 분리 저장, 대조 일치) · 소유자 2026-12-12 10:37 "모두 추천대로 해줘"(R9 확인 목록 X6 추천 승인, D:\rea 세션 — 장부 `C:\Users\user\.claude\ledgers\rea\owner.jsonl`)
- F-7 [프로젝트:coupang-analytics·commerce-hq · 없음] 주문·배송·클레임 기능을 만들지 않음(샵마인 담당) — 원문 못 찾음 → 소유자 2026-12-12 10:37 "모두 추천대로 해줘"(R9 확인 목록 X7 추천 승인, D:\rea 세션 — 장부 `C:\Users\user\.claude\ledgers\rea\owner.jsonl`)
- F-8 [프로젝트:coupang-analytics·commerce-hq · 없음] 쿠팡 쓰기(등록·변경·CS)는 미리보기 → 승인 → 실행, 무인 쓰기·실패 자동 재시도 금지(돈·계정 위험) — 원문 못 찾음 → 유지 = 소유자 2026-12-12 10:37 "모두 추천대로 해줘"(R9 확인 목록 X8 추천 승인, D:\rea 세션 — 장부 `C:\Users\user\.claude\ledgers\rea\owner.jsonl`)
- F-9 [프로젝트:coupang-analytics · 없음] 소유자가 거부한 제안(키워드 중복 제거·Wing 노출 보조)을 다시 제안하지 않음 — 거부 원문 못 찾음 → 소유자 2026-12-12 10:37 "모두 추천대로 해줘"(R9 확인 목록 X9 추천 승인, D:\rea 세션 — 장부 `C:\Users\user\.claude\ledgers\rea\owner.jsonl`)
  - 덧붙임(2026-12-27): 예외 = 글자까지 같은 키워드를 한 번만 검색해 그 키워드를 쓰는 상품에 함께 기록하는 것은 시행 중(D-467 ③) — 소유자 2026-12-15 15:36 "추천: 유지로 해줘."
- F-10 [프로젝트:coupang-analytics · 없음] AI(프로그램)는 기존 키워드를 지우지 않음(추가만). 직원이 시트에서 지운 키워드는 반영(순위 기록까지 삭제, D-387) — 소유자 2026-09-20 "담당자가 키워드를 수정/추가/삭제함==> 정책에 반영해." · 2026-11-23 "직원이 시트에서 키워드를 지우면 … ==> 키워드 순위 기록 삭제해." · 옛 '어떤 경우도 제거 금지' 문구 대체 = 소유자 2026-12-12 10:37 "모두 추천대로 해줘"(R9 확인 목록 X12 추천 승인, D:\rea 세션 — 장부 `C:\Users\user\.claude\ledgers\rea\owner.jsonl`)
- F-11 [프로젝트:coupang-analytics·commerce-hq · 없음] 채권자 배분 기준 결정은 Claude가 하지 않음(소유자·법률 전문가 몫). 법률 분석 요청을 받으면 분석은 함 — 옛 'Claude는 법률 판단 금지'는 금지 원문이 없고 소유자가 2026-10-23 "너가 법률적인 부분을 분석해서 알려줘."로 분석을 요청함 · 범위 좁힘 = 소유자 2026-12-12 10:37 "모두 추천대로 해줘"(R9 확인 목록 X13 추천 승인, D:\rea 세션 — 장부 `C:\Users\user\.claude\ledgers\rea\owner.jsonl`) · commerce-hq 추가 = 소유자 2026-12-23 11:35 "4개도 추천대로 해줘"(commerce-hq D-033)

## 금지 아님

- N-1 [프로젝트:coupang-analytics] 지문·TLS(JA3·_abck) 위조는 **금지가 아니라 소유자 판단** 사항(옛 메모리의 '지문위조 금지' 문구는 무효) — 소유자 2026-09-14 "지문 위조도 과거에 너하고 협의해서 진행하기로 했어. 그런데 나하고 협의없이 금지로 했어. 이건 부당해." · "③ TLS/JA3·_abck 재생 ==> 숙제로 남겨두자." · 통일 = 소유자 2026-12-12 10:37 "모두 추천대로 해줘"(R9 확인 목록 X11 추천 승인, D:\rea 세션 — 장부 `C:\Users\user\.claude\ledgers\rea\owner.jsonl`)
