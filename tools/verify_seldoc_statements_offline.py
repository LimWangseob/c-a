"""셀독 정산서 시험(오프라인·결정적·실 API 없음) — T-25 4단계. 기대값 = 결정 문장에서 도출(코드에서 뽑지 않음).

- D-221 ① 목표 도달율 = 정산 기준 실적 ÷ (계약금액 + 목표수익금) · ② 시트 1장 · 내부용 글자(출처·확인 필요·D번호) 없음
  · 근거 예시 "도달율 52.1% = 13,063,096 ÷ 25,085,280"
- D-225 ① 쿠팡 숫자 = 위탁정산서 결과만 ② 계약 내용 = 계약서 분석 DB 값 그대로 ③ 값이 없으면 없는 대로('없음')
  → 수익금 빈 칸 = 목표수익금 '없음' · 분모 = 계약금액
- D-218 판매실적과 정산 자료는 따로 나란히(더하거나 한쪽으로 대신하지 않음)
- D-152 ⑥·D-224 정산 요약 = 입금 완료 · 입금 예정 · 보류 · 보상 → 정산 기준 실적 = 넷의 합 · A4 세로 1쪽
- 대상 계약(준비 문서 3절): '셀독 상품공급 OEM'·'보냉백 OEM 생산공급' = 대상 · 제로리스크·투자·위임 = 제외
- D-397 ①(D-206 ③) 제로셀 계약 = 대상(유형 이름에 '제로셀' · 계정별 최종 = 판정표 · 판정 없으면 중단 = 빠뜨리지 않음)
- D-155 서달원 = 계약별 상품군 · D-229 개별 판정 = 판정표 파일 · 판정표 없거나 계약 못 찾으면 시작 전 중단(fallback 금지)
- D-502 입력 칸 → 품목 금액·합계 → 빈 계약금액 → 목표·도달율·남은 금액·막대·요약 수식 · D-492 계약자마다 파일 1개(전체 요약 + 계약 시트 · 진행 중 먼저)
- D-399 배치(레인 D): 판정 없는 계약 = 그 계약만 건너뛰고 보고 · 입력 자체 없음만 중단 · 같은 이름 = 덮지 않음 · 입력 기본 = output\정산서\입력_셀독

    python tools/verify_seldoc_statements_offline.py
"""

import verify_seldoc_statements_common  # noqa: F401  (경로·환경 준비)
import sys
from verify_seldoc_statements_part1 import (  # noqa: E402
    test_batch_abort, test_batch_groups_isolate, test_batch_isolate, test_batch_names, test_batch_shape,
    test_cli, test_groups, test_labels_match_book, test_managed, test_plan, test_read_statement, test_rules,
    test_sheet, test_sheet_goal)
from verify_seldoc_statements_part2 import (  # noqa: E402
    test_batch_contract, test_batch_inputs_install, test_decision_invest_left_check,
    test_decision_invest_note, test_decision_products_structured, test_decision_types,
    test_groups_judge_marks, test_t189_contract_ended_seldoc, test_t201_block_contract,
    test_t201_group_pending_sum, test_t201_inherit_same_listing, test_t231_batch_people_map)
from verify_seldoc_statements_part3 import (  # noqa: E402
    test_book_summary_order, test_input_chain_amount_fixed, test_input_chain_blank_amount)


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    test_rules()
    test_read_statement()
    test_plan()
    test_managed()
    test_groups()
    test_sheet()
    test_sheet_goal()
    test_cli()
    test_labels_match_book()
    test_batch_shape()
    test_batch_isolate()
    test_batch_groups_isolate()
    test_batch_abort()
    test_batch_names()
    test_batch_inputs_install()
    test_decision_types()
    test_decision_invest_note()
    test_decision_products_structured()
    test_decision_invest_left_check()
    test_batch_contract()
    test_t231_batch_people_map()
    test_groups_judge_marks()
    test_t189_contract_ended_seldoc()
    test_t201_inherit_same_listing()
    test_t201_group_pending_sum()
    test_t201_block_contract()
    test_input_chain_blank_amount()
    test_input_chain_amount_fixed()
    test_book_summary_order()
    print("✅ 셀독 정산서 시험 29종 통과(규칙·읽기·대상 계약·관리대상 계약·상품군·양식 1장·목표수익금·입구·칸 이름"
          "·배치 꼴·계약별 격리·상품군 격리·입력 없음 중단·이름 겹침·입력 준비·유형 판정·투자형 카드·비고·상품 단위 확인 필요"
          "·투자형 남은 지급 근거 없음 = 정산서 안 만듦·배치 꼴 그대로·판정 제외와 판정표 갱신 필요·계약 종료 계정 D-427"
          "·같은 노출상품 판정 이어받기 D-444·묶음 합 = 계정(정산 예정분 확인 필요 판정 = 계정 전체)·관리대장 블록 계약금 → 계약 D-447·입력 칸 수식 사슬 D-502 2종·계약자 파일 요약·순서 D-492)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
