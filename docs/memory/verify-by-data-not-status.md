---
name: verify-by-data-not-status
description: 정상처리 판단=결과 성공표시가 아니라 데이터를 분석해 정당한 값이 산출됐는지로 판단
metadata:
  node_type: memory
  type: feedback
  originSessionId: 3588291b-3435-4968-8471-8410129d1b69
  modified: 2026-09-27T23:49:55.204Z
---

현행 규칙 = 전역 `~/.claude/CLAUDE.md` 2절(완료 로그·시험 통과는 정상 근거가 아니고 결과물로 판정). 여기는 쿠팡 실제 사고와 방법만.

**Why:** 성공 로그/완료 표시와 실제 데이터 정합은 별개. 로그인·수집이 "완료"여도 값이 공란·낡은값·오매칭·0·placeholder일 수 있음(실측 사례 다수: 낡은 판매중지 표기·검색링크 폴백·순위 공란 등). 소유자 강조(2026-09-28).

**How to apply:** output.zip 등 실행 결과 분석 시 — ①마스터/시트의 실제 셀 값(순위·판매·재고·pid·상태·링크)을 표본·전수로 열어 확인 ②원본 응답(_raw)과 대조해 값의 출처·정당성 검증 ③"완료 26개"류 로그만 보고 통과 판정 금지 ④공란·0·placeholder·낡은값·오매칭을 능동적으로 탐색 ⑤정당한 값이 실제로 산출됐을 때만 "정상처리"로 보고. [[fix-from-real-evidence]] [[analysis-request-no-code-change]]
