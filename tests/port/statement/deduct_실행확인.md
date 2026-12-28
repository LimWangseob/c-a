# 실행 확인 — `src/coupang_analytics/settlement_statement_deduct.py` (D-486 · R296 · 2026-12-28)

빈 폴더에서 못 하는 까닭: 위탁정산서 계정 계산(`Account`)은 앱 정산 문맥(계정별 쿠팡 정산 파일·상품별 월별·판매분석·셀독 계약 DB·판정표, 수백 MB)을 읽어야 돈다.
오프라인 규칙 시험 = `tools/verify_settlement_statements_offline.py`(part4 `test_d486_pre_line_out_of_ratio` 포함 · 고치기 전 코드 = 64,650 + 지급일 미정 16,162 로 실패 재현).

## 실제로 실행한 것 (개발 PC · 운영 자료 사본 · 원본 안 고침)
1. 고치기 전 코드: `python tools/newcontract_prepare.py --input output/_검증_261227_T224/준비입력 --output output/_검증_261228_D486/전 --accounts rladygks0221,gyi0101,oopean` → 판정 정상
2. 고친 코드: 같은 명령 `--output output/_검증_261228_D486/후` → 판정 정상 · 검산 2/2 맞음
3. 정산 단계: `output/_검증_261228_D485/입력_전체` 사본 2개에 1·2의 정산서 4장만 바꿔 `python tools/newcontract_settle.py` → 둘 다 판정 정상 · 검산 5/5 맞음

## 확인한 것
- 정산서 4장(계정_rladygks0221 · 계약_gyi0101_035f2cb0 · 계약_oopean_8cb5e920 · 계약_oopean_fdc58ad0) G·E 같음 · 입금 완료/예정만 바뀜
  - rladygks0221 완료 +16,162(지급일 미정 16,162 → 없음) · gyi0101 +57,505 · oopean 8cb5e920 +74,564 · fdc58ad0 +18,924(보류 +1,893)
- 계약별결과.json 전후 같음(계정 G·계약 장 G·앞 항목)
- 정산 단계 결과 엑셀 다른 칸 6개 = 24·36·42행 Q칸(입금 완료·예정)뿐 · 회사 몫 변화 0
- 체결일 낀 (방식·달) 남은 잔액 = 로켓그로스 0 · 윙 −723·−2,268(지급 줄 지급대상 > 상품별 정산금 차이 몫 · 체결일 전 줄 없는 달에도 있는 같은 종류) — `research/t224/d486_residual.py` 기록
- 분모를 못 줄이는 달(확인 필요 줄) = 3계정 0건

## 함수 이동 (같은 R296 · 푸시 전 복잡도 검사 MI C 7.30 → 이동 뒤 deduct B 9.38 · account B 14.11)
- `pre_pays`·`split_ratio`·`pre_short` 를 `settlement_statement_account.py`(`ratio` 옆)로 옮김 · 계산 그대로
- 이동 뒤 `--accounts rladygks0221,gyi0101` 준비 단계 다시 실행 → 정산서 2장 = 이동 전 '후'와 다른 칸 0 · 입금 내역 줄 차이 0 · 시험 offline 3종 통과
