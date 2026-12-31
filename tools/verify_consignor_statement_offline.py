"""위탁자 정산서 3차 형식(구글시트) 시험 — 오프라인 · 결정적 · 구글 API·네트워크·로그인 없음(T-38 · 계획 S1).

기대값 = 계획서 3절 S1 검산 규칙·결정 문장에서 손으로 정함(코드에서 뽑지 않음):
  ① 숫자 쪽: 누적 반올림 칸 합 = 목표 · 상품표 열 합 = 1쪽 1~8(확정 전 포함) · 금액 전혀 없는 상품 뺌 · 판매 금액 큰 순 ·
     6 종류별 합 = 1쪽 6(누적 반올림 · 끝전 줄 없음) · 검산 1원 이상 차이만 실패 · 판정표 파일 없음 = judgments 사유(조용히 넘기지 않음).
  ①-2 고정 형식(D-343 · 승인 샘플 `output\\_샘플_261118_고정형식정산서\\` 11-19 "샘플 승인."): 6 종류별 9줄 · 9 계정 공통 9줄 · 10 별도 입금 3줄(우대수수료 2 + 추가지급 1 · 소유자 11-19 "줄 추가 (추천)") ·
     어디로 갔나요 4줄 = 계정·달과 상관없이 같은 이름·순서 · 값 0 = 공란 · '이번 기간 없음'·'끝전' 없음 · 상품 줄 = 2쪽에 다 들어가면 2쪽, 아니면
     전부 3쪽부터(2쪽엔 '상품 n개 — 상품별 줄은 3쪽부터' + 합계) · 한 쪽 최대 이름 한 줄 상품 35개 / 회색 줄 함께 19개 ·
     로켓그로스 리뷰 이벤트(PostPurchase) = 9 '리뷰 이벤트' 줄에 원문 값(D-324 ①④).
  ①-3 예상값(T-121 · 인계 44줄): 입력(BI 플랜·유료 시작일 · 세이버 끝날 · 할인표 · 접수채널)이 없으면 숫자 0개 · 금액 있는 9 '비즈니스 인사이트'
     줄에만 비고 '입력 없음 → 예상값 미확정' · 쿠팡 줄 없는 기간(그 채널 전체 마지막 지급 줄 끝 다음 날 ~ min(달 끝, 기준일 전날) ∩ 그 달) = 근거에만 ·
     금액·다른 줄 변화 0.
  ② 그리기 쪽(합성 자료 2개 · 정산 예정 포함/확정): 검산 통과 · 칸 범위·병합 겹침 없음 · 쪽 높이 = 쪽 수 × A4 · 쪽 경계 = 행 경계 ·
     결정 문구(D-241 ⑦ 문의 없음 · D-242 머리 · D-251 회색 줄 · D-259 1쪽 · D-260 '판매 기간 … · 발행' 굵게 · '검토용' 없음) ·
     넘치면 다음 쪽(D-241 ④ · '(계속)' 머리 · 줄 빠짐·중복 없음) · 나눌 수 없는 큰 묶음 = 중단 · 검산 실패 = 쓰기 0회 ·
     여러 판매 달 = 쓰기 거부(D-241 ⑥).
  ③ 입구(tools/settlement_consignor.py): 계정ID 고르기(없는 ID = 중단) · 검산 합치기 · --sheet 는 --month 와 함께만.

    python tools/verify_consignor_statement_offline.py
"""

import verify_consignor_statement_common  # noqa: F401  (경로·환경 준비)
import sys
from verify_consignor_statement_part1 import (  # noqa: E402
    test_ad_nocamp_d317, test_common_fixed, test_cum_round, test_post_purchase, test_product_table,
    test_rg_kinds, test_t179_ad_wait, test_t179_milk_months, test_t186_2025_bill_not_owed,
    test_t186_ad_bills_file, test_t186_partly_deducted, test_t186_rg_month_border, test_t186_wing_ad_carry,
    test_t186_wing_ad_deducted, test_t198_ad_progress_month, test_t198_ad_wait_two_channels,
    test_t198_fixed_fee_month_reg, test_t221_contract_share_pick, test_t200_ad_no_file_as_deducted, test_t201_ad_check_order,
    test_t201_ad_unpaid)
from verify_consignor_statement_part2 import (  # noqa: E402
    test_check_reject, test_d242_change_log_tab_kept, test_d261_e1_pending_not_negative,
    test_d391_unknown_ship_same_month_wing_ratio, test_expect_values, test_failed_checks, test_fixed_render,
    test_flow_fixed, test_load_judge, test_multi_month, test_overflow, test_product_pages, test_render,
    test_sale_months_2025_excluded, test_t125_additional_pay, test_t179_cash_reference,
    test_t179_cfs_no_line_period, test_t179_pending_rg_missing_70, test_t201_cost_unpaid, test_d474_milk_fifo_closed, test_unsplittable)
from verify_consignor_statement_part3 import (  # noqa: E402
    test_d260_consignor_pdf, test_d260_month_summary_page, test_d260_pdf_run,
    test_d262_excluded_pending_listed, test_d401_remarks_and_evidence, test_d402_check_status_header,
    test_inputs_pack, test_new23_cross_week_flag, test_run_job_abort, test_run_job_isolation_and_sheets, test_d478_inputs_fixed,
    test_t175_old_forecast_record, test_t189_contract_ended_consignor, test_t198_check_notes_listed,
    test_t231_no_sale_month, test_batch_common_load_twice, test_tool)


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    for f in (test_run_job_abort, test_d478_inputs_fixed, test_run_job_isolation_and_sheets, test_t189_contract_ended_consignor, test_t231_no_sale_month, test_batch_common_load_twice, test_d262_excluded_pending_listed, test_t198_check_notes_listed, test_inputs_pack):
        f()
    for f in (test_cum_round, test_product_table, test_rg_kinds, test_common_fixed, test_t198_fixed_fee_month_reg, test_t221_contract_share_pick, test_post_purchase, test_ad_nocamp_d317, test_t186_wing_ad_deducted, test_t186_wing_ad_carry, test_t186_ad_bills_file, test_t198_ad_progress_month, test_t200_ad_no_file_as_deducted, test_t186_2025_bill_not_owed, test_t186_partly_deducted, test_t186_rg_month_border, test_t179_milk_months, test_t179_ad_wait, test_t201_ad_unpaid, test_t201_ad_check_order, test_t201_cost_unpaid, test_d474_milk_fifo_closed, test_t198_ad_wait_two_channels, test_t179_cfs_no_line_period, test_t179_cash_reference, test_t179_pending_rg_missing_70,
              test_t175_old_forecast_record, test_new23_cross_week_flag, test_d401_remarks_and_evidence, test_d402_check_status_header, test_expect_values, test_flow_fixed, test_t125_additional_pay, test_d391_unknown_ship_same_month_wing_ratio, test_failed_checks, test_load_judge,
              test_sale_months_2025_excluded, test_render, test_fixed_render, test_product_pages, test_overflow, test_unsplittable, test_check_reject,
              test_multi_month, test_d242_change_log_tab_kept, test_d261_e1_pending_not_negative, test_d260_month_summary_page, test_d260_consignor_pdf,
              test_d260_pdf_run, test_tool):
        f()
    print("✅ 위탁자 정산서 3차 형식 시험(숫자 반올림·상품표 열 합·종류별 9줄·검산 기준 · 그리기 구조·쪽 높이·결정 문구·넘침·검산/여러 달 거부 · 입구 · D-343 고정 형식(고정 줄·공란·쪽 규칙)·D-324 리뷰 이벤트) 통과")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
