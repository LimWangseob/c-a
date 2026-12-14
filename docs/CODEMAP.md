# CODEMAP — 자동 생성(codemap.py), 직접 수정 금지

모듈 1714개. 들어옴 = 이 파일을 import하는 저장소 안 파일 수, 나감 = 이 파일이 import하는 수.

| 모듈 | 줄 | 들어옴 | 나감 | 첫 docstring 줄 | 공개 함수·클래스 |
|---|---|---|---|---|---|
| docs/decisions/rules-restructure-2026-12-13/build_start.py | 111 | 0 | 0 | 쿠팡 분석 START 만들기 — 현행판 줄은 글자 그대로 가져온다(이동만, 전역 설계서 5-1·5-2 ⑥ · D-458). | heads(); gist(name); title(d) |
| docs/decisions/rules-restructure-2026-12-13/make_slim_table.py | 131 | 0 | 0 | CLAUDE.md 줄이기(D-459) 대조표 만들기·검사 ①② — 원본 줄 하나당 한 행. 판정은 AI(아래 표), 프로그램은 행 수·문장 존재만 검사. | rd(p); verbatim_doc(i) |
| docs/decisions/rules-restructure-2026-12-13/make_table.py | 148 | 0 | 0 | 대조표 만들기·검사 ①② — 원본 줄 하나당 한 행(설계서 5-2 ①·⑦). 판정은 AI(아래 표), 프로그램은 행 수·문장 존재만 검사. |  |
| login_source_260904/src/coupang_analytics/browser.py | 352 | 1 | 0 | 실제 Chrome + CDP 제어 (쿠팡 Akamai 봇탐지 통과용). | find_chrome(); is_logged_in(url); class WingBrowser[goto, authenticated, classify_login, login_state, snapshot_login …] |
| login_source_260904/src/coupang_analytics/credstore.py | 77 | 1 | 0 | PC별 비밀번호 저장소 (Windows DPAPI, 사용자 스코프 암호화). | class CredStore[set_password, get_password] |
| login_source_260904/src/coupang_analytics/input_list.py | 163 | 1 | 0 | 입력 분석용 엑셀 파싱 (계정·상품·옵션 계층). | class Option; class Product; class Account[label]; class InputList; parse_password_file(path); parse_input_list(path) |
| login_source_260904/src/coupang_analytics/pipeline.py | 285 | 0 | 4 | 전체 실행 오케스트레이션(`run_full`) — **계정별로 처음부터 끝까지 완결 + 이어서 하기 지원**. | resumable_progress(out_dir); account_profile(account_id); run_full(input_list, naver, out_dir, ai_key, shop, date_from, date_to, get_password, resume, on_log) |
| login_source_260904/src/coupang_analytics/session_store.py | 59 | 1 | 1 | 계정별 세션 영속 저장소 — 세션 3요소(WebSessionId·PCID·OAuthTokenRequestState) + 쿠키. | class SessionStore[save, load, delete] |
| login_source_260904/src/coupang_analytics/wing_session.py | 45 | 1 | 0 | WING 세션 검증·회수 (합법 경로 — 실제 로그인 브라우저 컨텍스트만 사용). | is_alive(page); extract_vendor_id(page); capture(context, vendor_id) |
| login_source_260904/tools/capture_sales_xhr.py | 119 | 0 | 3 | 판매분석 화면의 내부 XHR(웹 API) 캡처 — 로그인 세션에서 '직접 호출' 경로 확정용. | main() |
| login_source_260904/ui/app.py | 560 | 0 | 10 | 쿠팡 애널리틱스 데스크톱 UI (Tkinter). | class App[apply_settings, do_recommend_title, do_run_full, copy_log, clear_log …]; main() |
| output/_검증_261117_묶음D_반품끝전/s10_쿠팡귀책반품_4-2.py | 44 | 0 | 0 | T-95 s10 — 4-2 윙 쿠팡 귀책 반품 반품배송비(읽기만). | hu(num, den) |
| output/_검증_261117_묶음D_반품끝전/s1_반품오차_줄분해.py | 59 | 0 | 0 | T-95 s1: 반품 회수비·재입고비 오차(s11 후: 회수 -178,000 · 재입고 -54,400)를 계정·달·줄 단위로 나누고 분류한다(읽기만). |  |
| output/_검증_261117_묶음D_반품끝전/s2_같은날_무료순서.py | 69 | 0 | 0 | T-95 s2: 같은 날 안에서 어느 줄이 무료(앞 20)인지 순서 규칙 후보를 전체 회수·재입고 줄로 시험(읽기만). |  |
| output/_검증_261117_묶음D_반품끝전/s3_RG물류비환불_끝전.py | 133 | 0 | 0 | T-95 s3: 43-2 입출고비 환불 · 44-2 배송비 환불 — 레인E s6 식(−사사오입(원 비용 × 취소수량 ÷ 원 수량))이 어긋난 줄을 나누고 끝전 규칙 후보를 시험(읽기만). | i64(s); hu(num, den) |
| output/_검증_261117_묶음D_반품끝전/s4_원줄없는취소.py | 25 | 0 | 0 | T-95 s4: 43-2·44-2 원 줄(같은 계정·주문ID·옵션ID 정산 줄) 없는 취소 줄 — 자료 범위 밖인지 확인(읽기만). 출력: s4.log · s4_원줄없는취소.csv |  |
| output/_검증_261117_묶음D_반품끝전/s5_RG부분취소_VAT끝전.py | 90 | 0 | 0 | T-95 s5: 신규-06 로켓그로스 부분 취소 판매수수료 VAT 끝전 — 누적 규칙 후보 시험(읽기만). | i64(s); hu(num, den) |
| output/_검증_261117_묶음D_반품끝전/s6_반품오차_분해표.py | 23 | 0 | 0 | T-95 s6: 반품 회수·재입고 오차 칸(s1)에 분류를 붙여 분해표를 만들고 합을 검산(읽기만). 출력: 반품오차_분해표.csv | cls(r) |
| output/_검증_261117_묶음D_반품끝전/s7_윙환불_11-3_3-2.py | 133 | 0 | 0 | T-95 s7 — 11-3 윙 환불 수수료 · 3-2 원 판매 줄 없는 환불(읽기만). | hu(num, den); i64(s) |
| output/_검증_261117_묶음D_반품끝전/s8_반품배송비수수료_12-2.py | 72 | 0 | 0 | T-95 s8 — 12-2 상품 줄 없는 반품배송비 줄 3% 수수료(읽기만 · 레인E_s3 ③ 정의 그대로). | hu(num, den); i64(s) |
| output/_검증_261117_묶음D_반품끝전/s9_반출비_48.py | 149 | 0 | 0 | T-95 s9 — 48 반출비 남은 칸 줄 단위(읽기만). | num(s); load(df); predict(df, skip_full_discount, floor0, order) |
| output/_검증_261117_샘플산식/2차/scripts/t1_run_statements.py | 33 | 0 | 3 | 2차 1단계(1차 s3_run_statements.py 복사 · 출력 폴더·--only 만 바꿈) — master 정산서 코드(tools/settlement_statements.py → ST.run · 예정분 나누기 D-269·D-282 포함)로 샘플 5계정 정산서 만들기. |  |
| output/_검증_261117_샘플산식/2차/scripts/t2_payflow_months.py | 119 | 0 | 3 | 2차 — 여러 달(2026-07·08·09) 지급 흐름: 항목 16(윙 주정산 70% · 최종액 30% 금액 몫) · 신규-16(월경계 주 반쪽 줄 지급일 · RG 30% = 70% + 5영업일). | hu(x); month_end(ym); first_m2(ym); half(ps, pe); day_sums(c, acc, ps, pe); day_sums_period(c, acc, ps, pe); main(accs) |
| output/_검증_261117_샘플산식/2차/scripts/t3_items.py | 57 | 0 | 0 | 2차 — 항목 16 · 신규-16 을 샘플 × 달(2026-07·08·09) 칸으로 → ..\샘플검증2_항목별.csv (1차 샘플검증_항목별.csv 와 같은 칸). |  |
| output/_검증_261117_샘플산식/2차/scripts/t4_robincohs_milk.py | 53 | 0 | 0 | 2차 3단계 — robincohs 2026-09 회차 공제 −31,350(관리 몫) 원문 줄 판정 자료 뽑기(읽기만). | find(o) |
| output/_검증_261117_샘플산식/2차/scripts/t5_compare.py | 57 | 0 | 0 | 2차 1단계 대조(1차 s6_compare.py 를 계정·폴더·달만 넓힘) — master 코드 정산서(기준일 2026-11-15)의 07·08·09월 숫자 ↔ 쿠팡 실제 지급(장부 DB pay_round · 판매 기간 끝이 그 달인 회차). |  |
| output/_검증_261117_샘플산식/2차/scripts/t6_rows.py | 52 | 0 | 0 | 2차 1단계 줄 대조 — 정산서 '관리 상품 입금 내역' ↔ '계정 전체 입금 내역' 을 회차(지급일·기간·방식·비율)마다 나란히 놓고, |  |
| output/_검증_261117_샘플산식/2차/scripts/t7_csv.py | 31 | 0 | 0 | 2차 1단계 결과 csv — t5_out.json → ..\샘플검증2_1번_정산서대조.csv (판정 D-281: 차이 0 일치 · /차이/ ≤ 줄 수×1원 끝전 · 그 밖 불일치). |  |
| output/_검증_261117_샘플산식/scripts/s1_items.py | 85 | 0 | 0 | 샘플 5계정 × 2026-09 — '정산항목_산식' 확정·부분 항목별 우리 값(산식) ↔ 쿠팡 값(정산 원문) 대조. | rows(f); fnum(x); judge(diff, n) |
| output/_검증_261117_샘플산식/scripts/s2_payflow.py | 42 | 0 | 3 | 샘플 5계정 · 2026-09 정산 회차 — 지급일(신규-11~14·15·16) · 윙 70/30 금액(16) 대조. 장부 DB 읽기만(mode=ro). |  |
| output/_검증_261117_샘플산식/scripts/s3_run_statements.py | 33 | 0 | 3 | 3단계 — master 정산서 코드(tools/settlement_statements.py → ST.run · 예정분 나누기 D-269·D-282 포함)로 샘플 5계정 정산서 만들기. |  |
| output/_검증_261117_샘플산식/scripts/s4_merge.py | 66 | 0 | 0 | s1(항목 CSV 대조) + s2(지급일·70/30) + 광고 보고서(sg0141n) → 샘플검증_항목별.csv. 실행: py -3.12 -X utf8 -I s4_merge.py | acc_of(s); set_(r, **k) |
| output/_검증_261117_샘플산식/scripts/s5_order.py | 73 | 0 | 0 | '부분' 39항목 확정 순서표 — 엑셀 '남은 일' 칸 + 샘플 대조 결과(s4_out.json) + Claude 가 붙인 순서·필요 자료·T 묶음. |  |
| output/_검증_261117_샘플산식/scripts/s6_compare.py | 43 | 0 | 0 | 3단계 대조 — master 코드 정산서(기준일 2026-11-15)의 2026-09 숫자 ↔ 쿠팡 실제 지급(장부 DB pay_round · 판매 기간 끝이 9월인 회차). |  |
| output/_검증_261117_정산끝난달/scripts/b1_ship.py | 109 | 0 | 6 | R-C3 백테스트 1/2 — 현행 정산서 코드(import 만 · 수정 없음)로 계정마다 '상품 줄 없는 윙 배송비 줄'과 나누기 근거를 뽑는다. | one(ctx, acct); main() |
| output/_검증_261117_정산끝난달/scripts/b1_sum.py | 270 | 0 | 0 | R-C3 백테스트 2/2 — b1_ship_raw.json(현행 코드 줄별 분기) → ①②③ 분류 · ⓐ 관리 비율 오차 · 반품 자료 가치 · 6계정 이유. | share(flags); r_of(a); agg(rows, key); err_table(rows, rkey); plan_cells(rows, rkey); plan_stat(cells) |
| output/_검증_261117_정산끝난달/scripts/b2_sum.py | 80 | 0 | 0 |  | q(L, p); stat(rs, v) |
| output/_검증_261117_정산끝난달/scripts/b2_wing.py | 179 | 0 | 0 |  | dr(a, b); mlast(ymk); prev_ym(ymk); avail(kind, D); pmf_of(months); rates(pairs); conv(pos, rate, acc, ism) |
| output/_검증_261117_정산끝난달/scripts/b3_rg.py | 133 | 0 | 0 |  | dr(a, b); rates(pairs); conv(pos, rate, acc, ism) |
| output/_검증_261117_정산끝난달/scripts/b3_sum.py | 69 | 0 | 0 |  | q(L, p); st(e) |
| output/_검증_261117_정산끝난달/scripts/b3_xlsx.py | 20 | 0 | 0 |  |  |
| output/_검증_261117_정산끝난달/scripts/b4_rescore.py | 64 | 0 | 0 | 새 판정 기준(2026-11-17 소유자): 정산 전 예상 관리 몫 ↔ 끝난 달 실제 관리 몫. '확인 필요'(est None) = 예상 0 → 오차 = 실제 관리 몫 전체. | d(s); month_end(ym); score(rows, key_est, true, cell); bucket(r) |
| output/_검증_261117_정산끝난달/scripts/b5_fill.py | 128 | 0 | 0 | 6절(D-268 범위): ① 윙 D-266 ② '확인 필요'(ⓐ 현행 A_ops path flag)를 채웠을 때 오차 합 · ② 로켓그로스 전체 예정 안 비교. | score(rows, est_fn, true); fnum(x); base(r); fill_ratio(col); fill_c2(r); chain(*fs); rg_new(r); rg_old(r) 외 3 |
| output/_검증_261117_정산끝난달/scripts/b5_fill_6_1b.py | 96 | 0 | 0 | 6-1b(운용 가능한 대안): 윙 D-266 ② '확인 필요' 줄 = ⓒ2 → 없으면 X 의 오차(b5_fill.py 6-1 과 같은 틀 · 복사본). | score(rows, est_fn, true); fnum(x); base(r); fill_ratio(col); fill_c2(r); chain(*fs) |
| output/_검증_261117_정산끝난달/scripts/s00_schema.py | 6 | 0 | 0 |  |  |
| output/_검증_261117_정산끝난달/scripts/s01_rounds.py | 6 | 0 | 0 |  |  |
| output/_검증_261117_정산끝난달/scripts/s02_month_done.py | 7 | 0 | 0 |  |  |
| output/_검증_261117_정산끝난달/scripts/s03_rg_pairs.py | 11 | 0 | 0 |  |  |
| output/_검증_261118_T99/scripts/cmp.py | 57 | 0 | 0 | 2차 1단계 대조(1차 s6_compare.py 를 계정·폴더·달만 넓힘) — master 코드 정산서(기준일 2026-11-15)의 07·08·09월 숫자 ↔ 쿠팡 실제 지급(장부 DB pay_round · 판매 기간 끝이 그 달인 회차). |  |
| output/_검증_261118_T99/scripts/rows.py | 10 | 0 | 0 |  |  |
| output/_검증_261118_T99/scripts/run_st.py | 33 | 0 | 3 | 2차 1단계(1차 s3_run_statements.py 복사 · 출력 폴더·--only 만 바꿈) — master 정산서 코드(tools/settlement_statements.py → ST.run · 예정분 나누기 D-269·D-282 포함)로 샘플 5계정 정산서 만들기. |  |
| output/_검증_261118_T99/scripts/show.py | 7 | 0 | 0 |  |  |
| output/_결과_261119_계약자시트_output40/scripts/fix_login_1118.py | 22 | 0 | 0 | 꾸민 자료의 _로그인실패.json 을 11-18 회차 시점으로 맞춤(결과 폴더\data 사본만). |  |
| output/_결과_261119_계약자시트_output40/scripts/prep_data.py | 70 | 0 | 3 | output40(운용 PC 11-18 18:00 회차 · 옛 빌드 = 상품정보_일별 없음)을 앱 저장 모양으로 꾸밈 — 이번 한 번만. | pages(acc, kind) |
| output/_결과_261119_계약자시트_output40/scripts/push_no_s7_shade.py | 38 | 0 | 6 | 소유자 11-19 지시 "우측 7일합계항목 … 바탕색 음영 농도가 다른 항목과 다른데, 동일하게 해줘." — |  |
| output/_결과_261119_계약자시트_output40/scripts/run_report.py | 40 | 0 | 6 | 꾸민 자료(결과 폴더\data)로 앱 단계 contractor_stage.run_stage 를 그대로 부름. | log(msg) |
| output/_결과_261119_계약자시트_output40/scripts/verify_gsheet.py | 59 | 0 | 4 | 등록 구글시트를 다시 읽어 엑셀 값과 대조(읽기만) — 탭 수·요약 첫 5줄·사업자 시트 하나 머리글+첫 3줄·색 규칙·링크·칸 폭. | norm(v); cmp(sheet, rows) |
| output/_결과_261120_계약자시트_output41/scripts/fix_login.py | 25 | 0 | 0 | 꾸민 자료의 _로그인실패.json 을 11-18 회차 시점으로 맞춤(결과 폴더\data 사본만). |  |
| output/_결과_261120_계약자시트_output41/scripts/prep_data.py | 73 | 0 | 3 | 운용 PC output 사본(옛 빌드 · 상품정보_일별 없음 또는 판매상태 칸 없음)을 앱 저장 모양으로 꾸밈 — 어제(output40 · 11-19) 것과 같은 동작 · 경로·날짜만 인자(--src --zip --res --day). | pages(acc, kind) |
| output/_결과_261120_계약자시트_output41/scripts/relabel_push.py | 57 | 0 | 6 | 소유자 11-20 지시 "[셀독] 계약자별 상품 현황 파일을 11.19일자로 날짜를 [쿠팡] 데이터 분석 통계 (결과)와 동일하게 해줘. |  |
| output/_결과_261120_계약자시트_output41/scripts/restore_push.py | 58 | 0 | 6 | 소유자 11-20 "둘 다 진행해줘" — 운용 PC 새 판(R243b)이 앱을 켜자마자 계약자 현황을 자료 없이 만들어 등록 구글시트를 |  |
| output/_결과_261120_계약자시트_output41/scripts/restore_push_file.py | 20 | 0 | 3 | 소유자 11-20 "둘 다 진행해줘" — 계약자 현황 구글시트를 아침에 올린 엑셀(셀독_계약자별상품현황_261119.xlsx · 11.19일 표기) |  |
| output/_결과_261120_계약자시트_output41/scripts/run_report.py | 43 | 0 | 6 | 꾸민 자료(결과 폴더\data)로 앱 단계 contractor_stage.run_stage 를 그대로 부름. | log(msg) |
| output/_결과_261120_계약자시트_output41/scripts/verify_gsheet.py | 62 | 0 | 4 | 등록 구글시트를 다시 읽어 엑셀 값과 대조(읽기만) — 탭 수·요약 첫 5줄·사업자 시트 하나 머리글+첫 3줄·색 규칙·링크·칸 폭. | norm(v); cmp(sheet, rows) |
| output/_배포검증/R191_261115/cmp_pyz.py | 38 | 0 | 0 | exe 안 PYZ 모듈 코드 ↔ 저장소 소스 컴파일 결과 대조(빌드와 같은 Python). 사용: python cmp_pyz.py <repo> <exe> <out.json> | source_for(mod) |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/a1_midnight_sales.py | 78 | 0 | 6 | A1 — 자정 뒤 ③(D-220 보충) 통합판매현황 '전일'(D-250 ①) 재현: 11-12 18:00 시작 실행이 11-13 06:22 보충 ③ 에서 다시 그림. | prep(); main() |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/a2_company_stock.py | 89 | 0 | 8 | A2 — 회사 재고현황 못 읽음(D-250 ②): 머리(창고·상품명·현재고)를 못 찾는 재고현황 → ❌ 줄 · [실행 결과 종합] 오류 수·판정. | class FakeClient[sheet_titles, read_values]; run_ranks(PS, PR, stock_url, unfilled); summary_of(lines); main() |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/a3_close_window.py | 164 | 0 | 6 | A3 — 앱 창 닫기(D-250 ③): 실제 App(Qt offscreen)으로 run_bg(파이프라인 잠금) 안에서 run_stages(③) 를 돌리는 중 창을 닫음. | fake_semi(wb, path, log, should_stop, date_label, on_pass); pump(cond, timeout); make_app(); start_run(w, on_done); text_of(w, start); spy_close(ev) |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/a4_dead_ip_denied.py | 97 | 0 | 6 | A4 — '검색창 없음' + 접근차단(D-249): 기준본 `_순위차단\` 11-15 증거(판정 '검색창 없음' 14건)의 실제 화면 글을 | page_from(txt); browser_of(pg); class FakeCM; one(pg, kw) |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/a5_catchup_days.py | 78 | 0 | 3 | A5 — 지난 칸 ③ 보충(D-248): run_stages(실제) + 가짜 ③(track_ranks_stage — 날짜 칸별 남은 빈 칸을 정해 둠)로 | fake_track(**kw); run(today, marker, plan, designated, stop, left) |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/a6_sales_month_files.py | 137 | 0 | 5 | A6 — 판매분석_일별 계정×달 파일(D-243 ③): 기준본 사본을 새 코드 record() 한 번으로 변환(실제 ① 경로와 같은 함수)하고 | sha(p); totals(daily); raw_legacy(folder); render(ver); main() |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/a7a_baseline_record.py | 37 | 0 | 2 | A7-a — 기준본 기록(`output\_내보내기_기준기록.json`)이 기준본 폴더와 정확히 맞는지(파일 목록·크기·SHA-256 전부). |  |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/a7b_export_merge.py | 214 | 0 | 3 | A7-b — output 내보내기 → 합치기 왕복(D-243 ①): 기준본 일부 사본 두 벌(O = 운용 PC 흉내 · D = 개발 PC 기준본 흉내). | load(name, path); say(m); subset_rels(); copy_subset(dst, rels); zip_mtimes(); cli(*args, cwd); tree(root); write(p, data) 외 1 |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/a7c_bat_archive_preview.py | 101 | 0 | 2 | A7-c — 배포 폴더 배치에서 `output_내보내기.bat` 입력 4(보관 이동 미리보기) + 보관 이동 대상 목록 점검. | load(name, path); snap(); main() |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/a7e_password_scan.py | 67 | 0 | 2 | A7-e — 평문 비밀번호 판정이 빠뜨리는 파일이 있는지: 기준본 전체에서 '비밀번호·비번·패스워드·password·pw' 가 **들어간** | xlsx_cells(p) |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/b1_fail_isolation.py | 190 | 0 | 7 | B1 실패 격리(D-245) — 옛 코드·새 코드에 같은 입력(기준본 계정 폴더 사본)·같은 가짜 받기. | new_log(); ledger(rel); patch_common(); fake_fetch_factory(fail); run_docs(since); scenario_1(fail, tag); scenario_2(); order_api(case) 외 2 |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/b2_backlog_left.py | 95 | 0 | 5 | B2 남은 소급(D-246 ①) — 새 코드 `_backlog_left`(바퀴 끝 전 계정 다시 셈)를 기준본 사본에 그대로 돌림. | build_copy(root); last_pass_old(); run(today); main() |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/b3_sales_cross.py | 68 | 0 | 5 | B3 앱 수정(㉡ 판매분석_일별 달 파일)과 정산(㉠ _sales_left)의 교차 — 같은 사본에서 변환 전/후 정산 쪽 읽기 값 대조. | values(); main() |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/b4_rename_merge.py | 87 | 0 | 4 | B4 계정 이름 바뀜 합침(D-246 ②) — 기준본 정산 폴더 사본(로그·집계·예정기록·zip 빼고 전부)에 실제 `settlement_store.migrate_names`. | snapshot(root); hide(snap); main() |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/b5_forecast_monthly.py | 129 | 0 | 5 | B5 정산예정기록 달별(D-246 ③) — 기준본 `정산\정산예정기록.jsonl`(19MB) 사본 → 새 코드 변환 · 줄 보존 · 읽기 결과 대조. | h(obj); amounts(base); reads(base); lines_of(p); main() |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/b6_stats_rotate.py | 64 | 0 | 3 | B6 정산집계 최신 3개(D-246 ④) — 기준본 `정산\정산집계_*.xlsx` 74개 사본에 새 코드 `settlement_store.rotate_stats`(cmd_stats 끝에서 부르는 것). | snap(base); main() |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/b7_suspended_pending.py | 75 | 0 | 5 | B7 정지 계정 대기(D-247 · 소유자 A안) — 기준본 `_계정정지.json`·`정산\_요청기록.json` 사본으로 옛/새 코드 회차 판단. | rows_of(csv_path); judge(lg, has_new); main() |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/b8_compare.py | 107 | 0 | 1 | B8 대조 — ① 정산집계 시트별 칸 값(11-03 원래 · 옛 코드 다시 만든 것 · 새 코드 다시 만든 것) ② 위탁정산서 '전체 요약' 계정별 금액 + | sheets(p); cell_diff(a, b); summary(folder); money_diff(x, y); files_diff(fa, fb); main() |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/b8_cost_only.py | 113 | 0 | 3 | B8 비용만 있는 관리 상품(D-244 · T-45) — 11-03 자료(output (30) 정산 사본)로 정산집계를 옛/새 코드가 각각 다시 만들고, | class Fixed[now]; setup(); stats(); stats_path(which); stmt(which); judge(which) |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/b8_explain.py | 63 | 0 | 5 | B8 근거 — 새 코드가 비용 리포트 짝(D-244 ③)으로 **새로 관리 상품ID 에 넣은 것**을 계정마다 상품·옵션·규칙과 함께 꺼냄 + | main() |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/b8_stats37.py | 56 | 0 | 4 | B8 보충 — 기준본(output (37)) 정산 폴더 사본에서 새 코드 실제 cmd_stats 한 번(설치 뒤 '정산집계 한 번 새로 만들기' 흉내). | main() |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/b_common.py | 98 | 11 | 0 | 보고 B(정산) 시뮬레이션 공용 — 옛 코드(873e938 worktree)·새 코드(master 4321362)를 같은 입력으로. | use(ver); sandbox(name, ver, fresh); copy_in(rel, dst_root); account_names(); accounts(SA); class FakeDate[today]; patch_today(*modules); dump(name, data) 외 1 |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/b_show.py | 25 | 0 | 0 | 결과 json 요약 출력(UTF-8) — python -B b_show.py b1 |  |
| output/_배포검증/R191_261115/시뮬레이션/스크립트/harness.py | 55 | 10 | 0 | 배포 전 시뮬레이션 공용 — 옛 코드(873e938 worktree)·새 코드(master 4321362)를 같은 입력으로 돌리기. | use(ver); class Clock; class FakeDate[today]; patch_today(*modules); dump(name, data) |
| output/_배포검증/R192_261116/cmp_pyz.py | 38 | 0 | 0 | exe 안 PYZ 모듈 코드 ↔ 저장소 소스 컴파일 결과 대조(빌드와 같은 Python). 사용: python cmp_pyz.py <repo> <exe> <out.json> | source_for(mod) |
| output/_배포검증/R193_261116/cmp_pyz.py | 38 | 0 | 0 | exe 안 PYZ 모듈 코드 ↔ 저장소 소스 컴파일 결과 대조(빌드와 같은 Python). 사용: python cmp_pyz.py <repo> <exe> <out.json> | source_for(mod) |
| output/_배포검증/R240_261119/cmp_pyz.py | 38 | 0 | 0 | exe 안 PYZ 모듈 코드 ↔ 저장소 소스 컴파일 결과 대조(빌드와 같은 Python). 사용: python cmp_pyz.py <repo> <exe> <out.json> | source_for(mod) |
| output/_배포검증/R243_261119/cmp_entry.py | 50 | 0 | 0 | exe 시작 스크립트(PYZ 밖 · CArchive 's' 항목) ↔ 저장소 소스 컴파일 결과 대조(빌드와 같은 Python). | walk(a, b, path, diffs, count); collect(c) |
| output/_배포검증/R243_261119/probe_assign.py | 13 | 0 | 0 | exe PYZ 모듈의 최상위 대입문 바이트코드를 풀어 보여줌(실행 없음). 사용: python probe_assign.py <exe> <module> <이름>... |  |
| output/_배포검증/R243_261119/probe_pyz.py | 16 | 0 | 0 | exe PYZ 안 모듈의 상수값 확인(코드 실행 없이 바이트코드 상수만 읽음). 사용: python probe_pyz.py <exe> <module> <상수 문자열>... | walk(c) |
| output/_배포검증/R245_261120/시뮬레이션/run_all.py | 51 | 0 | 2 | 시나리오 전부를 각각 새 프로세스로 하나씩 돌리고 결과/종합.json · 결과/요약_{태그}.txt 에 모음. | one(name, script, args, stdout_name) |
| output/_배포검증/R245_261120/시뮬레이션/sim_actors.py | 500 | 1 | 2 | 행위자 — 앱(실제 ui/app_qt.App · Qt offscreen)과 정산 프로그램(실제 tools/settlement_download.cmd_watch). | class SimQTimer[setInterval, setSingleShot, isActive, start, stop …]; class FakeSettings[value, setValue]; make_app(tag, auto, kind); kill_app(w, hard); seed_master(label_prev, stage_day); class SAcc; start_settlement(tag) |
| output/_배포검증/R245_261120/시뮬레이션/sim_core.py | 442 | 2 | 21 | R245 하루 통합 시뮬레이션 — 공통 틀(가상 시계 · 가짜 Chrome/로그인/쿠팡 응답 · 앱/정산 띄우기). | class Killed; class VClock[mono, ts, who, note, sleep …]; class FDT[now, today]; class FDate[today]; sweep_modules(); vnow(); class FakeChrome[key, opened, closed, in_use]; class World[acc, call] 외 5 |
| output/_배포검증/R245_261120/시뮬레이션/sim_run.py | 671 | 1 | 3 | R245 하루 통합 시뮬레이션 — 시나리오 하나를 새 프로세스·새 작업 폴더에서 돌린다. | chk(name, ok, evidence); base_world(n); lines(src_prefix, text); first(src_prefix, text); calls(key); settle_status(); retry_rows(); cell(label, biz, prod, metric) 외 29 |
| output/_배포검증/R245_261120/시뮬레이션/sim_s6_real_master.py | 136 | 0 | 6 | S6 실제 데이터 리허설 — 운용 PC 마스터 사본(output40 · 11-19 16:27 복사본)에만 아침 보충 쓰기를 적용하고 셀 단위 대조. | chk(name, ok, ev); sha(p); cells(path); main() |
| output/_배포검증/R245_261120/시뮬레이션/sim_s6_real_master_clock.py | 177 | 1 | 6 | S6 실제 데이터 리허설 — 운용 PC 마스터 사본(output40 · 11-19 16:27 복사본)에만 아침 보충 쓰기를 적용하고 셀 단위 대조. | chk(name, ok, ev); sha(p); cells(path); main() |
| output/_배포검증/R245_261120/시뮬레이션/도구_R245판_보관/run_all.py | 25 | 0 | 1 | 시나리오 전부를 각각 새 프로세스로 돌리고 결과/종합.json 에 모음. 실행: python run_all.py |  |
| output/_배포검증/R245_261120/시뮬레이션/도구_R245판_보관/sim_actors.py | 468 | 1 | 1 | 행위자 — 앱(실제 ui/app_qt.App · Qt offscreen)과 정산 프로그램(실제 tools/settlement_download.cmd_watch). | class SimQTimer[setInterval, setSingleShot, isActive, start, stop …]; class FakeSettings[value, setValue]; make_app(tag, auto, kind); kill_app(w, hard); seed_master(label_prev, stage_day); class SAcc; start_settlement(tag) |
| output/_배포검증/R245_261120/시뮬레이션/도구_R245판_보관/sim_run.py | 529 | 1 | 2 | R245 하루 통합 시뮬레이션 — 시나리오 하나를 새 프로세스·새 작업 폴더에서 돌린다. | chk(name, ok, evidence); base_world(n); lines(src_prefix, text); first(src_prefix, text); calls(key); settle_status(); retry_rows(); cell(label, biz, prod, metric) 외 23 |
| output/_배포검증/R245_261120/시뮬레이션/도구_R262전_보관/sim_actors.py | 499 | 0 | 1 | 행위자 — 앱(실제 ui/app_qt.App · Qt offscreen)과 정산 프로그램(실제 tools/settlement_download.cmd_watch). | class SimQTimer[setInterval, setSingleShot, isActive, start, stop …]; class FakeSettings[value, setValue]; make_app(tag, auto, kind); kill_app(w, hard); seed_master(label_prev, stage_day); class SAcc; start_settlement(tag) |
| output/_배포검증/R245_261120/시뮬레이션/도구_R262전_보관/sim_s6_real_master_clock.py | 137 | 0 | 6 | S6 실제 데이터 리허설 — 운용 PC 마스터 사본(output40 · 11-19 16:27 복사본)에만 아침 보충 쓰기를 적용하고 셀 단위 대조. | chk(name, ok, ev); sha(p); cells(path); main() |
| output/_배포검증/R245b_261120/추가검증/A_자동종료/fake/app_qt.py | 141 | 0 | 7 | 가짜 앱 — 이름이 app_qt.py 라 stop_other_apps 가 '앱(개발 python)'으로 알아봄. 실제 앱·로그인·구글 접속 없음. | old(args, log); new(args, log); main() |
| output/_배포검증/R245b_261120/추가검증/A_자동종료/fake/common.py | 89 | 2 | 0 | 가짜 프로세스 공용 — 시험 폴더 경로·로그·안전장치(시험 폴더 밖 프로세스는 절대 끄지 않음). | logger(name); spawn_fake_chrome(profile, port, extra, debug); install_guard(AP, log); guard_reap(data_dir, log) |
| output/_배포검증/R245b_261120/추가검증/A_자동종료/fake/settlement_download.py | 48 | 1 | 4 | 가짜 정산 프로그램 — 이름이 settlement_download.py 라 stop_settlement 가 '정산(개발 python)'으로 알아봄. | main() |
| output/_배포검증/R245b_261120/추가검증/A_자동종료/run_tests.py | 294 | 0 | 3 | 00:10 무인 시작 정리(prepare_auto_start → stop_other_apps·stop_settlement → reap_orphan_chrome) 실제 프로세스 시험. | alive(pid); spawn(args, env); logfile(role, pid); wait_line(path, pat, timeout, after); start_old(*extra); run_new(watch, timeout); settle_child(pid); fresh_work() 외 9 |
| output/_배포검증/R245b_261120/추가검증/B_셀독전환/run_all_tr.py | 23 | 0 | 1 | 시나리오 전부를 각각 새 프로세스로 돌리고 결과/종합.json 에 모음. 실행: python run_all_tr.py |  |
| output/_배포검증/R245b_261120/추가검증/B_셀독전환/run_tr.py | 586 | 1 | 7 | 셀독전환자 정산 시뮬레이션 — 시나리오 하나를 새 프로세스·새 작업 폴더에서. | chk(name, verdict, evidence); base_world(n); tr_world(order, jobs); boot(day, app_kind, settle, transfer, tag); next_day_auto(day, tag); lines(src_prefix, text); calls(key); opens_by(who_prefix) 외 19 |
| output/_배포검증/R245b_261120/추가검증/B_셀독전환/sim_actors.py | 468 | 2 | 2 | 행위자 — 앱(실제 ui/app_qt.App · Qt offscreen)과 정산 프로그램(실제 tools/settlement_download.cmd_watch). | class SimQTimer[setInterval, setSingleShot, isActive, start, stop …]; class FakeSettings[value, setValue]; make_app(tag, auto, kind); kill_app(w, hard); seed_master(label_prev, stage_day); class SAcc; start_settlement(tag) |
| output/_배포검증/R245b_261120/추가검증/B_셀독전환/sim_core.py | 442 | 3 | 21 | R245 하루 통합 시뮬레이션 — 공통 틀(가상 시계 · 가짜 Chrome/로그인/쿠팡 응답 · 앱/정산 띄우기). | class Killed; class VClock[mono, ts, who, note, sleep …]; class FDT[now, today]; class FDate[today]; sweep_modules(); vnow(); class FakeChrome[key, opened, closed, in_use]; class World[acc, call] 외 5 |
| output/_배포검증/R245b_261120/추가검증/B_셀독전환/sim_transfer.py | 211 | 1 | 6 | 셀독전환자 정산(2단계 transfer-settle · 1단계 transfer-login) 행위자 — R245 하루 시뮬레이션(sim_core·sim_actors 사본)에 더함. | add_tr(aid, biz, pws, jobs, kind, ready_at, accepted); prepare(); start_transfer(tag); start_transfer_login(tag, retry, until); kill_transfer(prefix) |
| output/_배포검증/R262_261126/cmp_changed_mods.py | 24 | 0 | 0 | R262 에서 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R262_261126/cmp_need_mods.py | 64 | 0 | 0 | 정산서 일 모듈(statement_jobs_consignor·statement_jobs_seldoc)이 정적으로 끌어오는 coupang_analytics 모듈 전부 + 첫 빌드에서 빠진 28개가 | deps(name) |
| output/_배포검증/R262_261126/첫빌드_a734cf0/cmp_changed_mods.py | 24 | 0 | 0 | R262 에서 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R263_261127/cmp_changed_mods.py | 23 | 0 | 0 | R263 에서 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R263b_261127/cmp_changed_mods.py | 23 | 0 | 0 | R263b 에서 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R264_261129/cmp_changed_mods.py | 23 | 0 | 0 | R264 에서 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R265_261130/cmp_changed_mods.py | 23 | 0 | 0 | R265 에서 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R265b_261130/cmp_changed_mods.py | 23 | 0 | 0 | R265b 에서 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R265c_261130/cmp_changed_mods.py | 23 | 0 | 0 | R265c 에서 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R266_261204/cmp_changed_mods.py | 23 | 0 | 0 | R265c 에서 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R267_261207/cmp_changed_mods.py | 23 | 0 | 0 | R266 에서 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R268_261207/cmp_changed_mods.py | 23 | 0 | 0 | R268 에서 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R269_261209/cmp_changed_mods.py | 23 | 0 | 0 | R269 에서 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R275_261214/cmp_changed_mods.py | 31 | 0 | 0 | R269 설치본 뒤(R270~R275) 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R275_261214/cmp_entry.py | 44 | 0 | 0 | exe 진입 스크립트(CArchive 's' 항목) 함수 바이트코드 ↔ 저장소 소스 컴파일 결과 대조 + R273·R274 기호 확인. | funcs(code, prefix); names(code) |
| output/_배포검증/R275_261214/cmp_symbols.py | 28 | 0 | 0 | exe PYZ 모듈 안에 R273·R274 기호가 있는지(코드 객체의 이름·문자열 상수). 사용: python cmp_symbols.py <exe> <모듈>=<기호>[,<기호>]... | names(code) |
| output/_배포검증/R277_261214/cmp_changed_mods.py | 23 | 0 | 0 | R275 뒤(R276·R277) 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R277_261214/cmp_forbidden.py | 55 | 0 | 0 | exe 의 PYZ 모듈 전부 + 진입 스크립트(CArchive 's') 코드 객체에서 지운 백업 문자열·이름이 0개인지. | walk(code, hits, where) |
| output/_배포검증/rezip_utf8.py | 68 | 0 | 0 | R132 배포 zip(tar · 한글 이름 cp949 · UTF-8 표시 없음)을 내용 그대로 UTF-8 표시 zip 으로 다시 쓰고 대조. | old_name(info); sha(z, info); rewrite(src, dst); verify(src, dst) |
| output/_분석_261012/결과시트/gs_audit.py | 201 | 0 | 0 | 결과 구글시트 전체 점검(읽기 전용 덤프 기준). 오류 = 목표 결과가 안 나온 모든 경우(전역 규칙). | add(level, kind, sheet, target, msg); cell(r, i); blocks_of(vals) |
| output/_분석_261012/결과시트/gs_dump.py | 34 | 0 | 5 | 결과 구글시트 전체 값 + 관리대장(계정·상품·판매중지만, 비밀번호 미보관) 읽기 전용 덤프. |  |
| output/_분석_261012/정산스크립트/build.py | 209 | 0 | 2 |  | classify(k, a, fs, am, ms); sheet(ws, hdr, data, widths) |
| output/_분석_261012/정산스크립트/cmp_fix.py | 23 | 0 | 3 | 실데이터로 수정 전(master)·후(worktree) 집계 비교. 사용: python cmp_fix.py <src 경로> <정산 폴더> <출력 json> |  |
| output/_분석_261012/정산스크립트/contract_all.py | 236 | 0 | 2 | 계약서 인덱스 전체 × 쿠팡 정산 자료 → 소유자 서식(제목 6열) 표. | model_of(name); acct(r); total(rs); periods(rs); has_all(name, words) |
| output/_분석_261012/정산스크립트/dup.py | 123 | 0 | 2 | 정산 다운로드 데이터 중복 분석(읽기 전용). 사용: python dup.py <정산 폴더> | aid(n); rk(r) |
| output/_분석_261012/정산스크립트/dup2.py | 72 | 0 | 0 | [3] 한 파일 안 똑같은 줄이 진짜 거래인지: 파일 합계(전부/중복 제거) ↔ 쿠팡 정산현황 같은 기간 금액 대조. | aid(n); rk(r) |
| output/_분석_261012/정산스크립트/regen.py | 33 | 0 | 4 | 고친 코드(R0 master 74ac237)로 운용 PC 정산 자료 재집계 — tools/settlement_download.cmd_stats 와 같은 순서·공휴일 없음(운용 PC 와 동일). |  |
| output/_분석_261012/정산스크립트/split_by_contractor.py | 118 | 0 | 0 | 소유자 업로드(계약별_매출정산(일부).xlsx) → 요약 + 계약자별 시트(판매 없는 줄 제외). | num(v); table(ws, data, title) |
| output/_분석_261012/정산스크립트/verify_final.py | 139 | 0 | 0 | 최종 엑셀 금액 독립 검증 — 앱 코드(settlement_files/stats) 미사용, 원본 정산 xlsx 직접 읽기. | num(v); day(v); read(p) |
| output/_분석_261013/정산스크립트/_백업/D161전/additional_pay.py | 51 | 2 | 0 | 윙 추가지급(정산 > 추가지급) — 정산서 반영(D-116 ③①). | months_of(base, acct, snap); summarize(months) |
| output/_분석_261013/정산스크립트/_백업/D161전/check_statements.py | 109 | 0 | 0 | 정산서 결과 검증: 독립 검산 · 추정 문구 전수 · 계정별 금액 차이. 사용: check_statements.py <새 폴더> <이전 폴더> | n(x); grid(f); find(g, label, start); summ(d) |
| output/_분석_261013/정산스크립트/_백업/D161전/managed_alloc.py | 192 | 2 | 0 | 관리 상품 몫 배분 — 쿠팡이 계정 단위로만 주는 항목을 상품 자료로 나눔(D-116 ②·D-117). 순수 함수(입력 = 쿠팡 원자료에서 뽑은 값). | ship_split(ship_rows, order_pids, mpids, returns, is_managed_vid); svc_charges(sales, last_closed); svc_settle(charges, paid, sales); ad_share(pa_rows, billable, is_managed_vid, have); scoped(actual, due, covered); due_since(lines, k, since); milk_share(milk, inbound, is_managed_vid); order_share(rows, order_pids, mpids) 외 1 |
| output/_분석_261013/정산스크립트/_백업/D161전/statement_managed.py | 820 | 0 | 11 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, rates, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/D161전/test_additional_pay.py | 41 | 0 | 1 | additional_pay 시험 — D-116 ③①: 없으면 '없음', 있으면 지급금액 + '확인 필요(첫 실제 자료로 칸 확정)'. | row(status, amount, kind, order); main() |
| output/_분석_261013/정산스크립트/_백업/D161전/test_managed_alloc.py | 84 | 0 | 1 | managed_alloc 시험 — D-116 ② 배분 기준에서 도출(실측 값은 벅스 2026-10-26). | ismv(v); main() |
| output/_분석_261013/정산스크립트/_백업/D200전/statement_managed.py | 916 | 0 | 9 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, rates, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/D200전/statement_managed_sample.py | 412 | 0 | 6 | 새 양식 정산서 견본(1곳) — **관리 상품만**. 기존 정산서 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(); deductions(r); is_managed_vid(v); month_share(ch, ym); cell(ws, r, c, v, bold, size, fill, fmt, color, align, wrap, box); merge(ws, r, c1, c2, v, **kw); section(ws, r, text, fill) 외 2 |
| output/_분석_261013/정산스크립트/_백업/managed_alloc_D146전.py | 163 | 0 | 0 | 관리 상품 몫 배분 — 쿠팡이 계정 단위로만 주는 항목을 상품 자료로 나눔(D-116 ②·D-117). 순수 함수(입력 = 쿠팡 원자료에서 뽑은 값). | ship_split(ship_rows, order_pids, mpids, returns, is_managed_vid); svc_share(svc, sales); ad_share(pa_rows, billable, is_managed_vid, have); scoped(actual, ratio, due, covered); milk_share(milk, inbound, is_managed_vid); order_share(rows, order_pids, mpids); vid_share(rows, is_managed_vid) |
| output/_분석_261013/정산스크립트/_백업/managed_alloc_D154전.py | 162 | 0 | 0 | 관리 상품 몫 배분 — 쿠팡이 계정 단위로만 주는 항목을 상품 자료로 나눔(D-116 ②·D-117). 순수 함수(입력 = 쿠팡 원자료에서 뽑은 값). | ship_split(ship_rows, order_pids, mpids, returns, is_managed_vid); svc_share(svc, sales); ad_share(pa_rows, billable, is_managed_vid, have); scoped(actual, due, covered); milk_share(milk, inbound, is_managed_vid); order_share(rows, order_pids, mpids); vid_share(rows, is_managed_vid) |
| output/_분석_261013/정산스크립트/_백업/managed_alloc_D185전.py | 187 | 0 | 0 | 관리 상품 몫 배분 — 쿠팡이 계정 단위로만 주는 항목을 상품 자료로 나눔(D-116 ②·D-117). 순수 함수(입력 = 쿠팡 원자료에서 뽑은 값). | ship_split(ship_rows, order_pids, mpids, returns, is_managed_vid); svc_charges(sales, last_closed); svc_settle(charges, paid, sales); line_share(lines, k, since, ratio); ad_share(pa_rows, billable, is_managed_vid, have); scoped(actual, due, covered); due_since(lines, k, since); milk_share(milk, inbound, is_managed_vid) 외 2 |
| output/_분석_261013/정산스크립트/_백업/managed_alloc_D186전.py | 211 | 0 | 0 | 관리 상품 몫 배분 — 쿠팡이 계정 단위로만 주는 항목을 상품 자료로 나눔(D-116 ②·D-117). 순수 함수(입력 = 쿠팡 원자료에서 뽑은 값). | ship_split(ship_rows, order_pids, mpids, returns, is_managed_vid); svc_charges(sales, last_closed); svc_settle(charges, paid, sales); line_share(lines, k, since, ratio); ad_share(pa_rows, billable, is_managed_vid, have); scoped(actual, due, covered); due_since(lines, k, since); milk_share(milk, inbound, is_managed_vid) 외 4 |
| output/_분석_261013/정산스크립트/_백업/managed_alloc_관리시작전공제전.py | 152 | 0 | 0 | 관리 상품 몫 배분 — 쿠팡이 계정 단위로만 주는 항목을 상품 자료로 나눔(D-116 ②·D-117). 순수 함수(입력 = 쿠팡 원자료에서 뽑은 값). | ship_split(ship_rows, order_pids, mpids, returns, is_managed_vid); svc_share(svc, sales); ad_share(pa_rows, billable, is_managed_vid, have); milk_share(milk, inbound, is_managed_vid); order_share(rows, order_pids, mpids); vid_share(rows, is_managed_vid) |
| output/_분석_261013/정산스크립트/_백업/managed_alloc_캠페인없는조정전.py | 127 | 0 | 0 | 관리 상품 몫 배분 — 쿠팡이 계정 단위로만 주는 항목을 상품 자료로 나눔(D-116 ②·D-117). 순수 함수(입력 = 쿠팡 원자료에서 뽑은 값). | ship_split(ship_rows, order_pids, mpids, returns, is_managed_vid); svc_share(svc, sales); ad_share(pa_rows, billable, is_managed_vid); milk_share(milk, inbound, is_managed_vid); order_share(rows, order_pids, mpids); vid_share(rows, is_managed_vid) |
| output/_분석_261013/정산스크립트/_백업/statement_managed_A-G전.py | 745 | 0 | 8 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, share, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/statement_managed_D124전.py | 652 | 0 | 8 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw); section(ws, r, text, fill) 외 6 |
| output/_분석_261013/정산스크립트/_백업/statement_managed_D146전.py | 824 | 0 | 9 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, rates, plain, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/statement_managed_D154전.py | 820 | 0 | 9 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, rates, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/statement_managed_D185전.py | 860 | 0 | 9 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, rates, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/statement_managed_D186전.py | 901 | 0 | 9 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, rates, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/statement_managed_v6.py | 757 | 0 | 9 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, share, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/statement_managed_v7.py | 733 | 0 | 9 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, share, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/statement_managed_공제표제목전.py | 773 | 0 | 9 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, share, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/statement_managed_관리시작전공제전.py | 773 | 0 | 9 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, share, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/statement_managed_마이너스설명전.py | 758 | 0 | 9 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, share, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/statement_managed_배송비확인필요검산전.py | 898 | 0 | 9 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, rates, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/statement_managed_빠른정산전.py | 738 | 0 | 9 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, share, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/T25이관전/additional_pay.py | 50 | 3 | 0 | 윙 추가지급(정산 > 추가지급) — 정산서 반영(D-116 ③①). | months_of(base, acct, snap); summarize(months) |
| output/_분석_261013/정산스크립트/_백업/T25이관전/business_statements.py | 913 | 1 | 6 | 사업자별 정산내역(사업자마다 파일 1개 + 전체 요약) — ① 판매금액 → ② 비용(차감) → ③ 최종 정산금액(확정) | build_map(accts, led, stale); read_stats(); confirmed(data); purchase_ap(pur); unsettled(accts, per, led, snaps); detail_sheet(wb, title, hdr, rows, names); unsettled_sheet(wb, rows); consignor_sheet(ws, b) 외 6 |
| output/_분석_261013/정산스크립트/_백업/T25이관전/check_statements.py | 109 | 0 | 0 | 정산서 결과 검증: 독립 검산 · 추정 문구 전수 · 계정별 금액 차이. 사용: check_statements.py <새 폴더> <이전 폴더> | n(x); grid(f); find(g, label, start); summ(d) |
| output/_분석_261013/정산스크립트/_백업/T25이관전/experience.py | 110 | 2 | 1 | 체험단 비용(관리대장 두 번째 시트 '체험단') — 사업자별 고객(계약자) 부담·디프픽(우리) 부담 구분 · 정산금액에서 차감하지 않고 표시만. | norm(s); load(out, input_url); assign(rows, businesses); lines(rows); totals(ls) |
| output/_분석_261013/정산스크립트/_백업/T25이관전/managed_alloc.py | 219 | 2 | 0 | 관리 상품 몫 배분 — 쿠팡이 계정 단위로만 주는 항목을 상품 자료로 나눔(D-116 ②·D-117). 순수 함수(입력 = 쿠팡 원자료에서 뽑은 값). | ship_split(ship_rows, order_pids, mpids, returns, is_managed_vid); svc_charges(sales, last_closed); svc_settle(charges, paid, sales); line_share(lines, k, since, ratio); ad_share(pa_rows, billable, is_managed_vid, have); scoped(actual, due, covered); due_since(lines, k, since); milk_share(milk, inbound, is_managed_vid) 외 5 |
| output/_분석_261013/정산스크립트/_백업/T25이관전/run_contract_window.py | 27 | 0 | 1 | 위탁정산서 재생성 — 관리대장 우선 + 대장에서 이력 없이 바뀐 상품만 계약 기간으로 보강(소유자 2026-11-05). | scope(aid) |
| output/_분석_261013/정산스크립트/_백업/T25이관전/settlement_ledger.py | 242 | 3 | 2 | 쿠팡 정산 장부 — 정산금액 = 지급 완료 + 보류 + 지급 예정 + 쿠팡 줄 생성 전 (+ 공제). 쿠팡 숫자만(D-083·D-085). | release(r); rg_window_overlap(rows); load_snapshots(snap); wing_month_targets(rows); class Ledger[wing_rows, rg_rows, holds, account] |
| output/_분석_261013/정산스크립트/_백업/T25이관전/statement_managed.py | 916 | 1 | 14 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, rates, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/_백업/T25이관전/test_additional_pay.py | 41 | 0 | 1 | additional_pay 시험 — D-116 ③①: 없으면 '없음', 있으면 지급금액 + '확인 필요(첫 실제 자료로 칸 확정)'. | row(status, amount, kind, order); main() |
| output/_분석_261013/정산스크립트/_백업/T25이관전/test_managed_alloc.py | 105 | 0 | 1 | managed_alloc 시험 — D-116 ② 배분 기준에서 도출(실측 값은 벅스 2026-10-26). | ismv(v); main() |
| output/_분석_261013/정산스크립트/_백업/T25이관전/test_settlement_ledger.py | 50 | 0 | 1 | settlement_ledger 시험 — 기준일 스냅샷 로켓그로스 달 경계 겹침(12-01 줄 2벌·2026-10-26 실측) · 70:30 검산 · D-085 유지. | rg(pay, s, e, ratio, payable, fin); main() |
| output/_분석_261013/정산스크립트/_백업/test_managed_alloc_D146전.py | 70 | 0 | 0 | managed_alloc 시험 — D-116 ② 배분 기준에서 도출(실측 값은 벅스 2026-10-26). | ismv(v); main() |
| output/_분석_261013/정산스크립트/_백업/test_managed_alloc_D185전.py | 87 | 0 | 0 | managed_alloc 시험 — D-116 ② 배분 기준에서 도출(실측 값은 벅스 2026-10-26). | ismv(v); main() |
| output/_분석_261013/정산스크립트/_백업/test_managed_alloc_D186전.py | 100 | 0 | 0 | managed_alloc 시험 — D-116 ② 배분 기준에서 도출(실측 값은 벅스 2026-10-26). | ismv(v); main() |
| output/_분석_261013/정산스크립트/_백업/test_managed_alloc_관리시작전공제전.py | 64 | 0 | 0 | managed_alloc 시험 — D-116 ② 배분 기준에서 도출(실측 값은 벅스 2026-10-26). | ismv(v); main() |
| output/_분석_261013/정산스크립트/_백업/달별대조_mon2.py | 60 | 0 | 0 |  | add(ym, n); f(x) |
| output/_분석_261013/정산스크립트/_백업/달별대조_monthly.py | 61 | 0 | 0 | D-153 남은 사실: 공제(지급 줄)와 상품 자료의 달별 대조. 읽기 전용 · 출력은 scratchpad 만. |  |
| output/_분석_261013/정산스크립트/_백업/백업_managed_alloc_테스트_캠페인없는조정전.py | 53 | 0 | 0 | managed_alloc 시험 — D-116 ② 배분 기준에서 도출(실측 값은 벅스 2026-10-26). | ismv(v); main() |
| output/_분석_261013/정산스크립트/additional_pay.py | 50 | 3 | 0 | 윙 추가지급(정산 > 추가지급) — 정산서 반영(D-116 ③①). | months_of(base, acct, snap); summarize(months) |
| output/_분석_261013/정산스크립트/backcalc_pending_sep.py | 465 | 5 | 1 | 쿠팡 줄·주문 자료를 판매일로 되돌려 7~9월 판매분을 역산(읽기 전용·오프라인). 소유자 지시 2026-11-06. | month_end(ym); read_all(z, tag); latest_fc(fc); line_pool(L, future); payouts(pool, rec); one(z, aid, tag, ctx); SIM_rg_target(r); clean(x) 외 1 |
| output/_분석_261013/정산스크립트/business_statements.py | 913 | 2 | 6 | 사업자별 정산내역(사업자마다 파일 1개 + 전체 요약) — ① 판매금액 → ② 비용(차감) → ③ 최종 정산금액(확정) | build_map(accts, led, stale); read_stats(); confirmed(data); purchase_ap(pur); unsettled(accts, per, led, snaps); detail_sheet(wb, title, hdr, rows, names); unsettled_sheet(wb, rows); consignor_sheet(ws, b) 외 6 |
| output/_분석_261013/정산스크립트/check_statements.py | 109 | 0 | 0 | 정산서 결과 검증: 독립 검산 · 추정 문구 전수 · 계정별 금액 차이. 사용: check_statements.py <새 폴더> <이전 폴더> | n(x); grid(f); find(g, label, start); summ(d) |
| output/_분석_261013/정산스크립트/cohort_formula.py | 50 | 0 | 0 | 판매달 M 말 시점 입력으로 정산금 산식 시험(읽기 전용). 사용: python cohort_formula.py <캐시> <YYYY-MM> | stat(idx, ch) |
| output/_분석_261013/정산스크립트/cohort_june.py | 69 | 0 | 0 | 6월 판매분 역산(읽기 전용) — 취소·반품 반영. 사용: python cohort_june.py <캐시> [YYYY-MM] |  |
| output/_분석_261013/정산스크립트/cohort_pending.py | 32 | 0 | 2 | 월 판매분 추적(읽기 전용·오프라인) — 소유자 2026-11-06: 7월 판매가 8·9·10월에 어떻게 정산되는지 보고 정산 예정금 산식을 정한다. |  |
| output/_분석_261013/정산스크립트/cohort_sim.py | 79 | 0 | 0 | 7월 판매분 흐름 시뮬레이션(읽기 전용). 사용: python cohort_sim.py <캐시> [판매달 YYYY-MM] | d(s); spans(L, ch); pays(sp, rec) |
| output/_분석_261013/정산스크립트/collect_all_evidence.py | 136 | 0 | 1 | 전 사업자 정산 증빙 원본 수집(D-061·D-062·D-063) — 계정마다 ① 정산 원본(settlement_download run --originals) | main() |
| output/_분석_261013/정산스크립트/contract_window_candidates.py | 75 | 0 | 4 |  | load(d); regdate(pid) |
| output/_분석_261013/정산스크립트/contract_window_classify.py | 35 | 0 | 0 |  |  |
| output/_분석_261013/정산스크립트/contract_window_scope.py | 14 | 0 | 0 |  |  |
| output/_분석_261013/정산스크립트/coupon_verify_3acct.py | 286 | 0 | 3 | 서달원·니코에이블·휴라엘 쿠폰 화면 값 ↔ 정산 주문 줄 대조(읽기 전용·오프라인). 소유자 지시 2026-11-06. 쿠팡 접속 없음. | load(fn); alive(cs, vid, day, typ); is_start(cs, vid, day); one(z, aid, tag, fn); main() |
| output/_분석_261013/정산스크립트/coupon_verify_sg0141n.py | 356 | 1 | 2 | 휴라엘 할인쿠폰 화면 값 ↔ 정산 주문 줄 대조(읽기 전용·오프라인). 소유자 지시 2026-11-06. 쿠팡 접속 없음. | read_rows(z); active(cs, vid, day, typ); start_day(cs, vid, day); main() |
| output/_분석_261013/정산스크립트/experience.py | 110 | 3 | 1 | 체험단 비용(관리대장 두 번째 시트 '체험단') — 사업자별 고객(계약자) 부담·디프픽(우리) 부담 구분 · 정산금액에서 차감하지 않고 표시만. | norm(s); load(out, input_url); assign(rows, businesses); lines(rows); totals(ls) |
| output/_분석_261013/정산스크립트/format_samples.py | 349 | 0 | 0 | 정산서 양식 5종 샘플(웨이브텍㈜ 이용진 실제 금액) — 양식 비교용 1파일. | fill(c); cell(ws, r, c, v, bold, bg, num, color, size, align, border); widths(ws, ws_w); load(); totals(m); header_block(ws, r, title); s1(wb, m, t); s2(wb, m, t, paid) 외 5 |
| output/_분석_261013/정산스크립트/formula_pending.py | 390 | 0 | 2 | 정산 예정금 항목별 산식 재현(읽기 전용·오프라인). 소유자 지시 2026-11-06: 비율 없이 산식으로. | cached(data); hu(x); fee_test(rows, stats, prior, cat_prior, seen_cat); cost_rows(z, tag); load_snaps(dl, names); month_of_snap(snaps); stats_of(rows, key); main() |
| output/_분석_261013/정산스크립트/guide_june.py | 206 | 0 | 0 | 쿠팡 도움말 산식으로 6월 판매분 역산(읽기 전용). 사용: python guide_june.py <캐시> [YYYY-MM] | num(x); hu(v); d(s); bd(day, n); first_bd(y, m); sunday(day); pay70(ch, rec); pay30(rec, ch) |
| output/_분석_261013/정산스크립트/managed_alloc.py | 219 | 3 | 0 | 관리 상품 몫 배분 — 쿠팡이 계정 단위로만 주는 항목을 상품 자료로 나눔(D-116 ②·D-117). 순수 함수(입력 = 쿠팡 원자료에서 뽑은 값). | ship_split(ship_rows, order_pids, mpids, returns, is_managed_vid); svc_charges(sales, last_closed); svc_settle(charges, paid, sales); line_share(lines, k, since, ratio); ad_share(pa_rows, billable, is_managed_vid, have); scoped(actual, due, covered); due_since(lines, k, since); milk_share(milk, inbound, is_managed_vid) 외 5 |
| output/_분석_261013/정산스크립트/orphan_shipping_check.py | 44 | 0 | 2 | 윙 배송비 줄 중 같은 주문의 상품 줄이 없는 것 — 가진 정산 원본 파일 전체(중복 파일명 1번)에서 다시 찾기. 읽기 전용. | covered(a, d); month_has(a, d) |
| output/_분석_261013/정산스크립트/reconcile_evidence.py | 155 | 0 | 2 | 사업자 증빙 원본 ↔ 위탁정산서 대사(D-061) — 정산 원본(정산원본_앱수집)·판매분석 월별 원본(판매분석원본_월별). | originals(folder); sales_analysis(folder); statement(sdir, acct); main() |
| output/_분석_261013/정산스크립트/registry_settle_products_sheet.py | 66 | 0 | 4 | 원장 '정산전용상품' 시트 만들기 — 정산전용계정(구분=위탁)의 정산 판매 상품(등록상품ID)을 채움. 구분 칸은 소유자가 표시. |  |
| output/_분석_261013/정산스크립트/reverse_00_ads.py | 34 | 0 | 0 | 공제 상품 귀속 역분석 — 매출성장광고 보고서를 (날짜, 캠페인, 광고집행 옵션, 판매방식)별 광고비로 줄여 캐시(읽기 전용·오프라인). |  |
| output/_분석_261013/정산스크립트/reverse_00_base.py | 138 | 0 | 0 | 공제 상품 귀속 역분석 1단계 — output(31).zip 에서 비용 리포트·재고 보상·밀크런·지급 줄·검증자료를 계정별로 모아 캐시(읽기 전용·오프라인). | norm(c); num(x); sheets(data); parse_cost(m, data, B); main(out) |
| output/_분석_261013/정산스크립트/reverse_00_detail.py | 78 | 0 | 0 | 역분석 2단계 캐시 — ①재고 보상 전 행 ②입출고·배송 행(0원 포함, 판매가·수량별 묶음) ③주문 리포트 파일별 옵션 합 ④윙 배송비 줄·주문번호(읽기 전용). | norm(c); num(x) |
| output/_분석_261013/정산스크립트/reverse_02_scope.py | 40 | 0 | 4 | 관리 상품 판정 캐시 — statement_managed.scope 와 같은 뜻(결과 시트 VID + 같은 노출 상품명 + 계약 기간 JSON). 원장 정산전용상품 시트는 웹이라 읽지 않음. | store(pre) |
| output/_분석_261013/정산스크립트/reverse_10_logi_a.py | 49 | 0 | 1 | 1-A 물류비: 지급 줄 공제 vs 비용 리포트 합을 달·종류별로 분해. |  |
| output/_분석_261013/정산스크립트/reverse_11_logi_gap.py | 35 | 0 | 1 | 1-B 물류비: 계정별 공백 재현 — 지급 줄(관리 시작 뒤) vs 리포트 vs 정산집계 상품별 월별. |  |
| output/_분석_261013/정산스크립트/reverse_12_logi_id.py | 42 | 0 | 1 | 1-C 줄 물류비 항등식: 실공제 = 칸합 + 전 줄 미납 + 과거(음수) …, 리포트 ↔ 칸 종류별 일치. |  |
| output/_분석_261013/정산스크립트/reverse_13_logi_hide.py | 86 | 0 | 1 | 1-D 물류비 숨김 시험: 달 M 리포트를 가리고 옵션별로 재현. |  |
| output/_분석_261013/정산스크립트/reverse_14_logi_hide2.py | 72 | 0 | 1 | 1-E 물류비 숨김 시험 2: 입출고·배송을 주문 줄 단위로 재현. |  |
| output/_분석_261013/정산스크립트/reverse_15_logi_hide3.py | 73 | 0 | 1 | 1-F 물류비 숨김 시험 3(보고서 채택): 달 M 입출고·배송 = 직전 달 옵션 개당 평균 최종비용(0원 행 포함) × M 순수량(주문 − 취소). |  |
| output/_분석_261013/정산스크립트/reverse_16_logi_unit.py | 27 | 0 | 1 | 1-G 개당 비용이 달마다 왜 바뀌나: 옵션별 A(정가)·B(할인)·최종 개당, 판매가별. |  |
| output/_분석_261013/정산스크립트/reverse_17_logi_hide4.py | 57 | 0 | 1 | 1-H 물류비 숨김 시험 4: 개당 = 그 옵션이 M 전에 마지막으로 낸 유상 단가(최빈) × M 순수량. 어긋남을 0원 행·단가 변경으로 분해. |  |
| output/_분석_261013/정산스크립트/reverse_20_ads_a.py | 59 | 0 | 1 | 2-A 광고비: 달별 지급 줄 vs 청구(광고정산) vs 보고서(매출성장광고). |  |
| output/_분석_261013/정산스크립트/reverse_21_ads_hide.py | 67 | 0 | 1 | 2-B 광고 숨김 시험: 보고서 있는 달 M 을 가리고 청구(날짜×캠페인) + 이웃 달 캠페인→옵션 구성으로 옵션별 재현. |  |
| output/_분석_261013/정산스크립트/reverse_22_ads_scope.py | 72 | 0 | 1 | 2-C 광고: 등록상품·관리 구분 단위 숨김 시험 + 공백 계정의 이웃 달 관리 비중. |  |
| output/_분석_261013/정산스크립트/reverse_30_milk.py | 41 | 0 | 1 | 3 밀크런: 밀크런번호별 입고 내역(inbound skus) 공백 원인. |  |
| output/_분석_261013/정산스크립트/reverse_31_milk_b.py | 29 | 0 | 1 | 3-B 밀크런: 줄 공제(판매 기간 달) vs 파일(픽업 달) 달별·계정별, 파일 없는 달. |  |
| output/_분석_261013/정산스크립트/reverse_32_milk_c.py | 51 | 0 | 1 | 3-C 밀크런: 정산번호·금액으로 지급 줄과 건별 대응, 예정 줄 포함 누적 일치, 입고 내역의 옛 달 범위. |  |
| output/_분석_261013/정산스크립트/reverse_33_milk_d.py | 20 | 0 | 1 | 3-D 밀크런: 관리 상품 있는 계정만, 한 건 안에 관리·비관리가 섞이는지. |  |
| output/_분석_261013/정산스크립트/reverse_41_comp2.py | 41 | 0 | 1 | 4-B 재고 보상: 줄 ↔ 리포트(전 행), 리포트 없는 줄, 상품 귀속. |  |
| output/_분석_261013/정산스크립트/reverse_50_fast_a.py | 36 | 0 | 1 | 5 빠른정산: 줄별 회수액 ÷ 지급액 실측. 로켓그로스·윙. |  |
| output/_분석_261013/정산스크립트/reverse_51_fast_b.py | 35 | 0 | 1 | 5-B 빠른정산: ①주문 줄 합×지급비율 = 줄 지급대상 증명 ②회수액 = 줄 남은 돈의 몇 % ③상품별 계산. |  |
| output/_분석_261013/정산스크립트/reverse_52_fast_c.py | 36 | 0 | 1 | 5-C 빠른정산 달 단위: 달 M 회수 합 ÷ (M 줄 지급대상 − 다른 공제). |  |
| output/_분석_261013/정산스크립트/reverse_53_fast_d.py | 51 | 0 | 1 | 5-D 빠른정산: 로켓그로스 줄 = 같은 기간 판매수수료 파일 옵션 합 × 지급비율 증명 + 공백 3계정(시작 뒤) 회수 형태별 금액 + 보류 해제 증명. |  |
| output/_분석_261013/정산스크립트/reverse_60_etc.py | 44 | 0 | 1 | 6 기타 공제·보류 해제: 사유별 분해. |  |
| output/_분석_261013/정산스크립트/reverse_61_etc_id.py | 34 | 0 | 1 | 6-B 추가공제 항등식: 어떤 칸들의 합이 totalAdditionalDeductionAmount 인가. |  |
| output/_분석_261013/정산스크립트/reverse_62_hold.py | 27 | 0 | 1 | 6-C 보류: rladygks0221 등 보류 해제 줄과 보류 목록. |  |
| output/_분석_261013/정산스크립트/reverse_70_ship.py | 30 | 0 | 1 | 7 상품 모르는 배송비: 주문번호 → 같은 주문 상품 줄 → 반품 조회 → 그 밖 자료. |  |
| output/_분석_261013/정산스크립트/reverse_80_sales.py | 41 | 0 | 1 | 8 정산 중 판매: 판매분석 없는 달 금액 — 일별 판매분석·지급 예정 줄로 옵션 귀속되는지. |  |
| output/_분석_261013/정산스크립트/reverse_90_recon.py | 46 | 0 | 1 | 참고 금액 재현: 정산서 26계정 — 지급 줄 + 예정 줄(기준일 2026-11-03 뒤) − 상품 자료, 시작 전/뒤·기간별 분해. |  |
| output/_분석_261013/정산스크립트/reverse_91_ledger.py | 101 | 0 | 1 | 최종 원장: 정산서 저장본(D161·output 30·기준일 11-03) 26계정의 '상품 자료 없음' 금액을 output 31 자료로 원인별 분해. | prevm(s) |
| output/_분석_261013/정산스크립트/reverse_92_misc.py | 85 | 0 | 1 | 남은 확인: 물류 뒤로 숨김(2025-12)·윙 예정 빠른정산·보고서 없는 광고 달·밀크런 단일 구성·배송비 못 찾음 원인. |  |
| output/_분석_261013/정산스크립트/reverse_lib.py | 52 | 28 | 0 | 공제 상품 귀속 역분석 공용(읽기 전용). 캐시 = reverse_00_base.py·reverse_00_ads.py·cohort_cache.pkl. | num(x); load(p); d(s); won(x); sig(r); uniq(lines) |
| output/_분석_261013/정산스크립트/run_contract_window.py | 27 | 0 | 1 | 위탁정산서 재생성 — 관리대장 우선 + 대장에서 이력 없이 바뀐 상품만 계약 기간으로 보강(소유자 2026-11-05). | scope(aid) |
| output/_분석_261013/정산스크립트/run_statements_at.py | 22 | 0 | 1 | 정산서 스크립트를 장부 기준 날짜를 고정해 실행 — business_statements 는 Ledger(today=datetime.now()) 라 | class Ledger |
| output/_분석_261013/정산스크립트/sales_analysis_evidence.py | 172 | 1 | 4 | 판매분석 원본(쿠팡 '엑셀 다운로드' > 기간별 판매·상품별 판매) 월별 수집 + 누락 검사 — 정산 증빙(D-061·D-063). | windows(start, end); check_daily(p, ws, we); check_items(p, q, m); fetch(page, ws, we, menu, tag, out, tmp); main() |
| output/_분석_261013/정산스크립트/settlement_ledger.py | 242 | 5 | 2 | 쿠팡 정산 장부 — 정산금액 = 지급 완료 + 보류 + 지급 예정 + 쿠팡 줄 생성 전 (+ 공제). 쿠팡 숫자만(D-083·D-085). | release(r); rg_window_overlap(rows); load_snapshots(snap); wing_month_targets(rows); class Ledger[wing_rows, rg_rows, holds, account] |
| output/_분석_261013/정산스크립트/sim_pending_sep.py | 532 | 6 | 6 | 9월을 정산 예정으로 가정한 3계정 시뮬레이션(읽기 전용·오프라인). 소유자 지시 2026-11-06. | d(s); ymd(s); num(x); sheets(data); order_rows(fn, m, data); dedupe(rows); lines_of(z, tag); first_pay(lines) 외 8 |
| output/_분석_261013/정산스크립트/statement_managed.py | 916 | 1 | 14 | 위탁정산서 새 양식 — 전 위탁 계정 · **관리 상품만**(D-116). 기존 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(aid, L); deductions(r); scope(aid); status_split(line_info, gen, mset, settle_m, rates, S); account(acct); cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw) 외 8 |
| output/_분석_261013/정산스크립트/statement_managed_sample.py | 412 | 0 | 9 | 새 양식 정산서 견본(1곳) — **관리 상품만**. 기존 정산서 계산(business_statements·settlement_ledger)을 불러 쓰고 | num(v); payout_lines(); deductions(r); is_managed_vid(v); month_share(ch, ym); cell(ws, r, c, v, bold, size, fill, fmt, color, align, wrap, box); merge(ws, r, c1, c2, v, **kw); section(ws, r, text, fill) 외 2 |
| output/_분석_261013/정산스크립트/test_additional_pay.py | 41 | 0 | 1 | additional_pay 시험 — D-116 ③①: 없으면 '없음', 있으면 지급금액 + '확인 필요(첫 실제 자료로 칸 확정)'. | row(status, amount, kind, order); main() |
| output/_분석_261013/정산스크립트/test_managed_alloc.py | 105 | 0 | 1 | managed_alloc 시험 — D-116 ② 배분 기준에서 도출(실측 값은 벅스 2026-10-26). | ismv(v); main() |
| output/_분석_261013/정산스크립트/test_settlement_ledger.py | 50 | 0 | 1 | settlement_ledger 시험 — 기준일 스냅샷 로켓그로스 달 경계 겹침(12-01 줄 2벌·2026-10-26 실측) · 70:30 검산 · D-085 유지. | rg(pay, s, e, ratio, payable, fin); main() |
| output/_분석_261013/정산스크립트/verify_pending_all.py | 225 | 0 | 2 | LW 산식 전 계정 검증(읽기 전용·오프라인). 소유자 지시 2026-11-06. backcalc_pending_sep.py 재사용. | cached_sheets(data); tget(t, ch, k); prior_ratio(tab, target); complete(r, ym); evaluate(aid, r); stats(rows, key); alloc(aid, r); alloc_stats(rows) 외 1 |
| output/_분석_261013/정산스크립트/wavetech_daily_evidence.py | 203 | 0 | 0 | 웨이브텍㈜(이용진·wavetech) 미정산 일자별 증빙 엑셀 — 쿠팡 제공 다운로드 파일 기준(2026-10-13). | read_sheet(path); table(ws, hdr, rows, widths); sumrow(ws, vals); title(ws, t, note); copy_raw(wb, name, rows, note); main() |
| output/_분석_261013/정산스크립트/wing_june.py | 180 | 0 | 0 | 윙 6월분 전 항목 역산(읽기 전용). 사용: python wing_june.py <캐시> [YYYY-MM] | num(x) |
| output/_분석_261112_T30_최종검증/근거/compare_exe.py | 117 | 0 | 0 | 배포본 exe 안 PYZ 모듈 ↔ 기준 커밋 소스 컴파일 결과 대조(T-30 ③). | same_code(a, b, path); pyz_modules(exe); main() |
| output/_분석_261112_T30_최종검증/근거/dump_old_day.py | 25 | 0 | 5 |  |  |
| output/_분석_261112_T30_최종검증/근거/run_22c.py | 36 | 0 | 4 | 22c 단독 실행 + 음성 대조. 사용: python run_22c.py <repo> [normal/no_t21/no_d220] |  |
| output/_분석_261113_T34_비율역추적/_scripts/t00_peek.py | 15 | 0 | 2 |  |  |
| output/_분석_261113_T34_비율역추적/_scripts/t01_ctx.py | 114 | 0 | 6 | T-34 1단계 — 정산서 코드(읽기·import 만)로 공통 자료(ctx)를 만들고 계정마다 1부·2부를 돌려 분석에 필요한 값만 pkl 로 저장. | order_stats(files); extract(ctx, acct); main() |
| output/_분석_261113_T34_비율역추적/_scripts/t02_costs.py | 109 | 0 | 3 | T-34 2단계 — 로켓그로스 비용 리포트(output36 파일/비용) 상세 줄 → pkl. | num(v); first(cells, names); summary_rows(name, rows, meta); comp_rows(name, rows); main() |
| output/_분석_261113_T34_비율역추적/_scripts/t03_backtest.py | 417 | 5 | 4 | T-34 3단계 — 숨김 시험: 상품별 자료가 있는 (계정·항목·달)을 '자료 없음'으로 가리고 후보 비율로 관리 몫을 예측해 실제와 비교. | item_of(kind); madd(ym, n); class Acc[mpid, is_mv, ratio, sums, span …]; cost_units(costs, accs); milk_detail(acct); milk_units(ac, mrows); ad_units(ac); ad_r7(ac, ym) 외 4 |
| output/_분석_261113_T34_비율역추적/_scripts/t04_nature.py | 126 | 0 | 1 | T-34 4단계 — 항목 성격 판정(비례 / 단위 정액 / 계정 정액)의 근거 값. 전 계정·전 달 리포트(정답 시험과 별개로 계정 제한 없음). | modal_share(vals); unit_stats(rows, key); main() |
| output/_분석_261113_T34_비율역추적/_scripts/t05_report.py | 256 | 1 | 3 | T-34 5단계 — 숨김 시험 지표·구간별 비교·계정 정액 처리안(G1~G4) → 엑셀 표 + 요약 json(보고서 작성용). | bucket_share(s); bucket_amt(t); bucket_cnt(n); preds(u); metrics(rows); load_units(variant, accs_ok); mixed_accounts(acc); group_metrics(rows, acc, orders) 외 3 |
| output/_분석_261113_T34_비율역추적/_scripts/t06_ai_prep.py | 83 | 0 | 0 | T-34 6단계 — AI 판정 준비(후보 추출만 · 판정은 Claude 가 원문을 읽고 함). | main() |
| output/_분석_261113_T34_비율역추적/_scripts/t07_stability.py | 199 | 0 | 0 | T-34 7단계(추가 지시 3) — 모수(바탕) 크기별 오차(%·원) · 달별 비율 흔들림 · 안정화 후보 S1~S5. | pct(xs, q); raw(u, f); n_of(u); long_r(u, f); fill(r, u); s1(u, f, months, n0); s2(u, f, k); s3(u, f, n0) 외 3 |
| output/_분석_261113_T34_비율역추적/_scripts/t08_ai_campaign_write.py | 140 | 0 | 0 | T-34 AI 판정 ① — 광고 캠페인 판정표 기록. 판정자 = Claude(원문 = _cache/ai_campaign_view.txt 의 캠페인 이름 ↔ 그 계정 관리·관리 밖·확인 필요 상품명). | main() |
| output/_분석_261113_T34_비율역추적/_scripts/t09_ai_campaign_eval.py | 125 | 0 | 2 | T-34 AI 판정 ① 정확도 — 보고서가 있는 달에서 보고서를 가리고 캠페인 판정만으로 관리 몫(R8)을 계산해 실제와 비교. | main() |
| output/_분석_261113_T34_비율역추적/_scripts/t10_err_prep.py | 71 | 0 | 1 | T-34 AI 판정 ④ 준비 — 항목별 R1a(지금 코드 비율) 오차 상위 10건의 원자료 요약(판정은 Claude). | main() |
| output/_분석_261113_T34_비율역추적/_scripts/t11_ai_write_and_combo.py | 213 | 1 | 1 | T-34 AI 판정 ②③④ 기록(판정자 = Claude · 원문 = _cache/ai_reason_input.json · t04 분포 통계 · KB · _cache/err_top.json) | combo_choice(item); combo_metrics(units, r8); r8_map(variant); main() |
| output/_분석_261113_T34_비율역추적/_scripts/t12_improve.py | 376 | 0 | 2 | T-34 추가 지시 4 — 오차 축소 방안 시험. 기준선 = 추천 조합(t11). 규칙·가중치·보정값은 앞 기간(<2026-06)으로 정하고 | base_ratio(u, r8); score(units, pred_fn, part); r7_variants(ac, units_c, item, ym, f); r5v(ac, ym, lag); ad_r8c(ac, judge, ym, base); main(); write_xlsx(res) |
| output/_분석_261115_T45_비용만상품/대조.py | 43 | 0 | 0 | T-45 실자료 대조 — 전체 요약(계정별 관리 금액) A(옛 코드)·B(새 코드)·C(C_D222 11-12) 비교. 사용: python -X utf8 대조.py | summary(folder); main() |
| output/_분석_261116_output38/스크립트/an.py | 50 | 0 | 0 |  | ts(l) |
| output/_분석_261116_output38/스크립트/backlog38.py | 105 | 0 | 3 | 남은 소급을 새 코드(master d4d3a72) `_backlog_left` 로 다시 셈 — output (37)·(38) 사본, 같은 '오늘'로. | class FakeDate[today]; build(label); accounts(); run(root, today, accts); main() |
| output/_분석_261116_output38/스크립트/cmp_jobs.py | 53 | 0 | 0 | output (37)·(38) 정산 자료 수 비교(읽기만) — 요청기록 상태·종류 · 월자료/광고/정산현황 원문/파일 수 · 판매분석 날짜. | jobs(base); key(j); count(base, rel, pat); mfiles(base) |
| output/_분석_261116_output38/스크립트/hourly.py | 17 | 0 | 0 | ③ 시간대별 측정·검색창 없음·차단·5분 대기·IP 전환 집계. 사용: py -3.12 -I -X utf8 hourly.py <run_log> |  |
| output/_분석_261116_output38/스크립트/r3.py | 25 | 0 | 0 |  |  |
| output/_분석_261116_output38/스크립트/T56_gap.py | 96 | 0 | 0 | T-56 ① — 계정별 '마지막 세션 사용' → 다음 앱 ① 세션 확인 결과(재사용/만료) 간격. 읽기 전용. |  |
| output/_분석_261116_output38/스크립트/T56_rank_ip.py | 145 | 0 | 0 | T-56 ③ — 순위 구간의 IP별·시간대별 성공/차단/검색창없음 집계(읽기 전용). |  |
| output/_분석_261116_output38/스크립트/unzip38.py | 35 | 0 | 0 | output (38).zip 풀기 — 이름 UTF-8 표시 없으면 cp437→cp949 복원. 경로 탈출 막음. 사용: py -3.12 -I -X utf8 unzip38.py <zip> <dst> | name(i) |
| output/_분석_261116_output38/스크립트/x2.py | 42 | 0 | 0 |  |  |
| output/_분석_261116_output38/스크립트/x4.py | 26 | 0 | 0 |  |  |
| output/_분석_261116_output38/스크립트/x6.py | 8 | 0 | 0 |  |  |
| output/_분석_261116_output38/스크립트/x7.py | 8 | 0 | 0 |  |  |
| output/_분석_261116_예정분나누기/_scripts/k1_core.py | 221 | 0 | 0 |  | P(*a); pct(a, b) |
| output/_분석_261116_예정분나누기/_scripts/k2_followup.py | 98 | 0 | 0 |  | P(*a) |
| output/_분석_261116_예정분나누기/_scripts/k3_account_key.py | 65 | 0 | 0 |  | P(*a); aid(name) |
| output/_분석_261116_예정분나누기/_scripts/k4_cost_ids.py | 164 | 0 | 2 |  | P(*a); aid(n); nid(v); pct(a, b) |
| output/_분석_261116_예정분나누기/_scripts/k5_size.py | 33 | 0 | 0 |  | P(*a); aid(n) |
| output/_분석_261116_예정분나누기/_scripts/k6_links.py | 72 | 0 | 0 |  | P(*a); aid(n); nid(v); pct(a, b) |
| output/_분석_261116_예정분나누기/_scripts/k7_unique.py | 40 | 0 | 0 |  | P(*a); aid(n) |
| output/_분석_261116_예정분나누기/_scripts/k8_idx.py | 65 | 0 | 3 |  | P(*a); aid(n) |
| output/_분석_261116_예정분나누기/_scripts/k8a_sales.py | 223 | 0 | 0 |  | P(*a); sd(s, n); report(title, cnt, ex, total_label); add(cnt, ex, k, e); pmonth(a, vid, d); ymo(d); nxt(m) |
| output/_분석_261116_예정분나누기/_scripts/k8d_cost.py | 221 | 0 | 2 |  | P(*a); aid(n); nid(v); dstr(v); num(v); sd(s, n); add(cnt, ex, k, e); report(title, cnt, ex, unit) |
| output/_분석_261116_예정분나누기/_scripts/k8g_vat.py | 116 | 0 | 0 |  | P(*a); nid(v); dstr(v); num(v); add(cnt, ex, k, e); report(title, cnt, ex) |
| output/_분석_261116_예정분나누기/_scripts/s0_sample_load.py | 312 | 0 | 2 |  | aid(name); nm(h); nid(v); d10(v); num(v); rel(ps, pe, sd); ymd(s); load_cost(p, meta, dst, sdst) |
| output/_분석_261116_예정분나누기/_scripts/s1_account.py | 34 | 0 | 0 |  | P(*a) |
| output/_분석_261116_예정분나누기/_scripts/s2_product.py | 80 | 0 | 0 |  | P(*a); add(a, vid, src, inv, pid, item, ch) |
| output/_분석_261116_예정분나누기/_scripts/s3_unique.py | 90 | 0 | 0 |  | P(*a); o4(x); wing_tt(r); judge(name, rows, keyf, amtf, extra); cv(r, *names); cid(v) |
| output/_분석_261116_예정분나누기/_scripts/s4_links.py | 183 | 0 | 0 |  | P(*a); o4(x); pct(a, b); cid(v); wing_cover(a, d); dchk(name, rows, a_, v_, d_, ch, amt) |
| output/_분석_261116_예정분나누기/_scripts/s4b_diag.py | 65 | 0 | 0 |  | P(*a); cid(v) |
| output/_분석_261116_예정분나누기/_scripts/s5_cycle.py | 133 | 0 | 0 |  | P(*a); kst(s); n(v) |
| output/_분석_261116_예정분나누기/_scripts/s6_rings.py | 99 | 0 | 0 |  | P(*a); cid(v); money(r, *keys) |
| output/_분석_261116_예정분나누기/_scripts/s7_nullkey.py | 101 | 0 | 0 |  | P(*a); cid(v); f(v) |
| output/_분석_261116_예정분나누기/_scripts/s8_trace.py | 118 | 0 | 0 |  | P(*a); cid(v); fl(v); o4(x); kst(s); wing_pay(a, f); rg_pay(a, ps, pe) |
| output/_분석_261116_예정분나누기/_scripts/s8b_nocost.py | 17 | 0 | 0 |  | cid(v) |
| output/_분석_261116_예정분나누기/_scripts/s9_period_sum.py | 94 | 0 | 0 |  | P(*a); fl(v); judge(d); rg_case(a, ps, pe, tag) |
| output/_분석_261116_예정분나누기/_scripts/t65.py | 121 | 0 | 3 |  | rows_of(p); pct(m, t); month_end(ym); days(a, b); f(x) |
| output/_분석_261116_예정분나누기/_scripts/t66_chk.py | 13 | 0 | 0 |  |  |
| output/_분석_261116_예정분나누기/_scripts/t66_rg.py | 72 | 0 | 0 |  | dr(a, b) |
| output/_분석_261116_예정분나누기/_scripts/t66_rules.py | 171 | 0 | 0 |  | dr(a, b) |
| output/_분석_261116_예정분나누기/_scripts/t66_sum.py | 95 | 0 | 0 |  | q(L, p); table(rows, meths, ap, tm, title, chk); err(r, shk, rk); errg(r, shk, rk) |
| output/_분석_261116_예정분나누기/_scripts/t66_wing.py | 100 | 0 | 0 |  | lagdist(Mk); dr(a, b) |
| output/_분석_261116_예정분나누기/_scripts/t66_wing_6_1b.py | 125 | 0 | 0 |  | lagdist(Mk); lagq(pmf, q); mlast(m); lagdist_set(ms); dr(a, b) |
| output/_분석_261116_예정분나누기/_scripts/u1.py | 17 | 0 | 3 |  |  |
| output/_분석_261116_예정분나누기/_scripts/u10.py | 85 | 0 | 4 |  | pct(m, t); fmt(x) |
| output/_분석_261116_예정분나누기/_scripts/u11.py | 85 | 0 | 4 |  | pct(m, t); fmt(x) |
| output/_분석_261116_예정분나누기/_scripts/u2.py | 33 | 0 | 4 |  |  |
| output/_분석_261116_예정분나누기/_scripts/u3.py | 55 | 0 | 3 |  | file_orders(a) |
| output/_분석_261116_예정분나누기/_scripts/u4.py | 51 | 0 | 3 |  |  |
| output/_분석_261116_예정분나누기/_scripts/u4b.py | 26 | 0 | 3 |  |  |
| output/_분석_261116_예정분나누기/_scripts/u5.py | 24 | 0 | 4 |  |  |
| output/_분석_261116_예정분나누기/_scripts/u5b.py | 38 | 0 | 2 |  | daily(aid) |
| output/_분석_261116_예정분나누기/_scripts/u6.py | 24 | 0 | 4 |  |  |
| output/_분석_261116_예정분나누기/_scripts/u7.py | 29 | 0 | 4 |  |  |
| output/_분석_261116_예정분나누기/_scripts/u8.py | 93 | 0 | 4 |  | tv(a, b) |
| output/_분석_261116_예정분나누기/_scripts/u9.py | 27 | 0 | 4 |  |  |
| output/_분석_261116_예정분나누기/_scripts/v0_mv.py | 33 | 0 | 4 |  |  |
| output/_분석_261116_예정분나누기/_scripts/v1_load.py | 41 | 0 | 4 |  |  |
| output/_분석_261116_예정분나누기/_scripts/v2_sim_wing.py | 71 | 0 | 0 |  |  |
| output/_분석_261116_예정분나누기/_scripts/v2_sum.py | 23 | 0 | 0 |  | q(L, p) |
| output/_분석_261116_예정분나누기/_scripts/v3_sim_wing.py | 95 | 0 | 0 |  | lagdist(Mk); dr(a, b) |
| output/_분석_261116_예정분나누기/_scripts/v3_sum.py | 32 | 0 | 0 |  | q(L, p); summ(rows, lab) |
| output/_분석_261116_예정분나누기/_scripts/v4_sim_rg.py | 63 | 0 | 0 |  | dr(a, b) |
| output/_분석_261116_예정분나누기/_scripts/v4_sum.py | 28 | 0 | 0 |  | q(L, p); summ(rows, lab) |
| output/_분석_261116_예정분나누기/_scripts/v5_ledger.py | 135 | 0 | 0 |  | dr(a, b); alloc(total, weights); sheet(name, head, rows) |
| output/_분석_261116_예정분나누기/_scripts/v5a_un.py | 24 | 0 | 3 |  |  |
| output/_분석_261116_예정분나누기/_scripts/v6_impact.py | 115 | 0 | 3 |  | dr(a, b); wing_est(a, M, Econf, known_months_lt); wing_true(a, M); rg_weeks(a) |
| output/_분석_261116_예정분나누기/_scripts/v7_unconf.py | 53 | 0 | 0 |  | dr(a, b) |
| output/_분석_261116_예정분나누기/T63/t63_cause.py | 84 | 0 | 0 | 옛↔새 관리 정산 차이 100원 이상 계정의 원인 표(D-235) → 원인표_<when>.md · 사용: py -3.12 -X utf8 t63_cause.py <1103/1115> | kind(how, chk); lines(r, is_new); klass(kd) |
| output/_분석_261116_예정분나누기/T63/t63_diff.py | 35 | 0 | 0 | old/new 대조 json → 차이 표(md). 사용: py -3.12 -X utf8 t63_diff.py <1103/1115> |  |
| output/_분석_261116_예정분나누기/T63/t63_judge.py | 156 | 0 | 4 | T-63 Claude 판단 4건 금액 영향 계측 — 새 코드(worktree src)의 예정분 나누기 함수를 감싸 기록만 함(계산 결과 바꾸지 않음 · 읽기만 · 네트워크 막음). | wing_b8(daily, orders, file_rows, pmf, ym, last, s, e, is_mv); wing_actual(rows, periods, s, e, is_mv); rg_week(daily, week, last, rates, is_mv); main() |
| output/_분석_261116_예정분나누기/T63/t63_run.py | 61 | 3 | 5 | T-63 대조 실행 — 위탁정산서 계산(Account.run)을 정해진 저장소 src 로 돌려 계정별 정산 예정분·관리 몫을 json 으로 남김(읽기만 · 네트워크 막음). | main() |
| output/_분석_261116_예정분나누기/T63/t63_stmt1103.py | 60 | 0 | 0 | 11-03 발행 정산서 '계산 근거' 정산 중 줄 ↔ old_1103.json(옛 코드 재계산) · new_1103.json(새 코드) 대조 → 대조_정산서1103.md (읽기만). | lines(p) |
| output/_분석_261118_output39/스크립트/an.py | 50 | 0 | 0 |  | ts(l) |
| output/_분석_261118_output39/스크립트/b_fetch_check.py | 26 | 0 | 2 | master settlement_fetch_check(D-324 반영본)를 운용 PC 사본에 읽기 전용으로 — 메모·결과는 분석 폴더에만 씀. |  |
| output/_분석_261118_output39/스크립트/b_passes.py | 21 | 0 | 0 | 정산 바퀴별 처리기록 집계·종합 블록 받은 파일 분류(읽기만). 사용: py -3.12 -I -X utf8 b_passes.py <로그 폴더> <출력 txt> |  |
| output/_분석_261118_output39/스크립트/c_loadjobs_mem.py | 40 | 0 | 0 | T-113 재현: R193 settlement_jobs.load_jobs 를 운용 PC 사본 _요청기록.json 으로 돌려 메모리 측정(읽기만). | class PMC; mem() |
| output/_분석_261118_output39/스크립트/c_stats_mem.py | 50 | 0 | 6 | T-113: R193 cmd_stats(바퀴 끝 정산 집계) 와 같은 순서를 운용 PC 사본으로 돌려 메모리 측정(읽기만 · 결과 xlsx 는 분석 폴더). | class PMC; mem(tag, t0) |
| output/_분석_261118_output39/스크립트/c_stats_mem2.py | 58 | 0 | 7 | T-113: R193 cmd_stats(바퀴 끝 정산 집계) 와 같은 순서를 운용 PC 사본으로 돌려 메모리 측정(읽기만 · 결과 xlsx 는 분석 폴더). | class PMC; mem(tag, t0) |
| output/_분석_261118_output39/스크립트/cmp_jobs39.py | 53 | 0 | 0 | output (38)·(39) [표시 37=38사본·38=39사본] 정산 자료 수 비교(읽기만) — 요청기록 상태·종류 · 월자료/광고/정산현황 원문/파일 수 · 판매분석 날짜. | jobs(base); key(j); count(base, rel, pat); mfiles(base) |
| output/_분석_261118_output39/스크립트/d_rows.py | 65 | 0 | 0 | D: output38 사본 → output39 사본 사이 새 정산 줄(실지급·정산예정기록) · D-324(리뷰 공제)·D-328(2025 판매분) 해당 · T-114 4계정 (읽기만). | paid(base); review(r, ch); fc(base) |
| output/_분석_261118_output39/스크립트/hourly.py | 17 | 0 | 0 | ③ 시간대별 측정·검색창 없음·차단·5분 대기·IP 전환 집계. 사용: py -3.12 -I -X utf8 hourly.py <run_log> |  |
| output/_분석_261118_output39/스크립트/r193/settlement_jobs.py | 222 | 0 | 0 | 정산 파일 '요청 → 다음날 받기' 작업 기록·계획·목록 대조(순수 로직·오프라인). SSOT=designs/SETTLEMENT_MODULE.md. | class SettleEvent; class Job[key]; class DownloadRow; reports_for(ev); plan_requests(events, jobs, today, now, per_account_cap); mark_requested(j, now, req_id); parse_condition(text); match_downloads(rows, jobs) 외 3 |
| output/_분석_261118_output39/스크립트/r3.py | 25 | 0 | 0 |  |  |
| output/_분석_261118_output39/스크립트/T56_gap.py | 96 | 0 | 0 | T-56 ① — 계정별 '마지막 세션 사용' → 다음 앱 ① 세션 확인 결과(재사용/만료) 간격. 읽기 전용. |  |
| output/_분석_261118_output39/스크립트/T56_rank_ip.py | 145 | 0 | 0 | T-56 ③ — 순위 구간의 IP별·시간대별 성공/차단/검색창없음 집계(읽기 전용). |  |
| output/_분석_261118_output39/스크립트/unzip39.py | 35 | 0 | 0 | output (39).zip 풀기 — 이름 UTF-8 표시 없으면 cp437→cp949 복원. 경로 탈출 막음. 사용: py -3.12 -I -X utf8 unzip39.py <zip> <dst> | name(i) |
| output/_분석_261118_output39/스크립트/x2.py | 42 | 0 | 0 |  |  |
| output/_분석_261118_output39/스크립트/x4.py | 26 | 0 | 0 |  |  |
| output/_분석_261118_output39/스크립트/x6.py | 8 | 0 | 0 |  |  |
| output/_분석_261118_output39/스크립트/x7.py | 8 | 0 | 0 |  |  |
| output/_분석_261118_output39/스크립트/zip_times.py | 15 | 0 | 0 | zip 항목 원래 수정 시각 목록(읽기만). 사용: py -3.12 -I -X utf8 zip_times.py <zip> <시작 YYYYmmddHHMM> <끝> [출력] |  |
| output/_분석_261119_output40/scripts/an.py | 50 | 0 | 0 |  | ts(l) |
| output/_분석_261119_output40/scripts/b_fetch_check.py | 26 | 0 | 2 | master settlement_fetch_check(D-324 반영본)를 운용 PC 사본에 읽기 전용으로 — 메모·결과는 분석 폴더에만 씀. |  |
| output/_분석_261119_output40/scripts/b_passes.py | 21 | 0 | 0 | 정산 바퀴별 처리기록 집계·종합 블록 받은 파일 분류(읽기만). 사용: py -3.12 -I -X utf8 b_passes.py <로그 폴더> <출력 txt> |  |
| output/_분석_261119_output40/scripts/hourly.py | 17 | 0 | 0 | ③ 시간대별 측정·검색창 없음·차단·5분 대기·IP 전환 집계. 사용: py -3.12 -I -X utf8 hourly.py <run_log> |  |
| output/_분석_261119_output40/scripts/links40.py | 18 | 0 | 0 | 엑셀 전체 하이퍼링크 전수: 상품 링크 vendorItemId 빈 값·productId 0·검색 폴백. 사용: links40.py <xlsx> <out.txt> |  |
| output/_분석_261119_output40/scripts/r3.py | 25 | 0 | 0 |  |  |
| output/_분석_261119_output40/scripts/T56_gap.py | 96 | 0 | 0 | T-56 ① — 계정별 '마지막 세션 사용' → 다음 앱 ① 세션 확인 결과(재사용/만료) 간격. 읽기 전용. |  |
| output/_분석_261119_output40/scripts/unzip40.py | 35 | 0 | 0 | output (39).zip 풀기 — 이름 UTF-8 표시 없으면 cp437→cp949 복원. 경로 탈출 막음. 사용: py -3.12 -I -X utf8 unzip39.py <zip> <dst> | name(i) |
| output/_분석_261119_output40/scripts/x2.py | 42 | 0 | 0 |  |  |
| output/_분석_261119_output40/scripts/x4.py | 26 | 0 | 0 |  |  |
| output/_분석_261119_output40/scripts/x6.py | 8 | 0 | 0 |  |  |
| output/_분석_261119_output40/scripts/x7.py | 8 | 0 | 0 |  |  |
| output/_분석_261119_output40/scripts/xl40.py | 55 | 0 | 0 | output40 엑셀 점검: 판매중 키워드 순위 빈 칸(날짜별) · 판매량 빈 칸 · 상품명 링크 vendorItemId · 음수·0 급변. |  |
| output/_분석_261119_output40/scripts/zip_times.py | 20 | 0 | 0 | zip 항목 원래 수정 시각 — 기준 시각 이후 항목 목록. 사용: py -3.12 -I -X utf8 zip_times.py <zip> <YYYYmmddHHMM> <out> | name(i) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/__init__.py | 1 | 0 | 0 | coupang-analytics: 쿠팡 윙 판매통계 수집 + 검색 순위 추적. |  |
| output/_분석_261121_T139/r193src/src/coupang_analytics/account_suspend.py | 133 | 1 | 1 | 계정 정지(승인 반려) 감지 → 관리대장 계정아이디 칸 취소선 표기(가역) — 소유자 2026-11-11. | mark_suspended(account_id, vendor_code, out_dir, now); clear_suspended(account_id, out_dir); suspended_ids(out_dir); struck_accounts(rows, strike_grid); apply_strikes(client, sheet, rows, struck_now, unstrike, out_dir, log, dry_run) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/app_process.py | 269 | 0 | 0 | 앱·정산 프로그램 프로세스 제어 — D-010(소유자 2026-10-09). | settlement_watch_cmd(parent_pid, since); start_settlement_watch(log, since); transfer_login_cmd(retry, file); transfer_settle_cmd(parent_pid); start_transfer_settle(log, parent_pid); start_transfer_login(log, retry, file); mark_app_finished(done_file, pid); app_finished_normally(pid, done_file) 외 6 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/appconfig.py | 67 | 3 | 1 | 설정을 **프로젝트 루트의 config.json(보존 폴더)** 에 저장·관리 — 레지스트리(QSettings) 대체/병행. | load(); save(cfg); get(key, default); set(key, value); update(items); ensure_exists() |
| output/_분석_261121_T139/r193src/src/coupang_analytics/apppaths.py | 81 | 4 | 0 | 실행 기준 폴더 · 작업 디렉터리 · 설정 파일 경로 (.exe 배포 대응). | base_dir(); data_root(); config_path(); output_dir(); data_dir(); set_workdir() |
| output/_분석_261121_T139/r193src/src/coupang_analytics/browser.py | 712 | 7 | 4 | 실제 Chrome + CDP 제어 (쿠팡 Akamai 봇탐지 통과용). | find_chrome(); judge_suspended(has_unapproved_link, body_text); reap_orphan_chrome(data_dir); is_logged_in(url); class WingBrowser[show, to_front, hide, goto, authenticated …] |
| output/_분석_261121_T139/r193src/src/coupang_analytics/collector.py | 937 | 3 | 3 | 판매분석 상품별 리포트 자동 다운로드 + 파싱 (Q1). | class SalesFetchError; class InventoryFetchError; class VendorInventoryFetchError; class VendorInventoryOption; class VendorInventoryListing; kind_of(registration_types); sale_status_of(product_status); sale_status_by_vid(listings, log) 외 13 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/company_stock.py | 260 | 3 | 4 | 회사보유재고 — 재고현황 구글시트(창고별) → 관리대장 '회사보유재고' 열 역기록. SSOT=designs/LEDGER_REGISTRY.md. | class StockResult; name_key(name); parse_qty(v); resolve_tab(client); stock_text(by_wh); read_stock(rows); apply_to_workbook(wb, stock, cache, title_of); write_company_stock(client, stock, dry_run, sheet, title_of, ask, cache, log) 외 1 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/company_stock_match.py | 215 | 2 | 1 | 회사보유재고 매칭 — 관리대장 상품명 ↔ 재고현황 상품명(D-072·소유자 2026-10-16 "재고현황 수정"). | codes(text); build_index(stock); match_rules(stock, idx, ledger_name, coupang_title); text_of(stock, keys, stock_text); load_cache(out_dir); save_cache(cache, out_dir); from_cache(cache, stock, ledger_name, title, rule); judged_none(cache, ledger_name, title) 외 1 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/config.py | 346 | 28 | 2 | 전역 상수·정책값 (SSOT: designs/DESIGN.md). | type_dwell(text); log_ts(); format_log(msg); apply_rank_nav_delay_override(log); apply_rank_images_override(log); apply_proxy_override(log) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/credstore.py | 77 | 7 | 0 | PC별 비밀번호 저장소 (Windows DPAPI, 사용자 스코프 암호화). | class CredStore[set_password, get_password] |
| output/_분석_261121_T139/r193src/src/coupang_analytics/daily_snapshot.py | 62 | 2 | 0 | 수집 원본 날짜별 보관 — output/{종류}/{계정ID}/{YYYY-MM-DD}.json.gz (소유자 승인 2026-11-06). | has_day(out_dir, dirname, account_id); save(out_dir, dirname, account_id, payload, partial) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/detail_images.py | 293 | 0 | 0 | 상품 상세페이지 이미지 추출 — 사용자의 **실제 Chrome 세션에 CDP로 붙어**, 현재 열려 있는 | class ExtractResult; collect_image_urls(page); extract_from_page(page, out_root, gallery, detail, log); extract_via_cdp(cdp_url, out_root, gallery, detail, log, connect_tries) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/gsheet.py | 48 | 3 | 0 | 구글 시트 URL/ID 파싱 — `sheet_id_from_url` 만 남음. | sheet_id_from_url(url); sheet_link(doc_id, gid, row) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/gsheet_api.py | 430 | 6 | 2 | 구글 스프레드시트 읽기/쓰기 — **서비스계정 인증**(Sheets API v4). | class GSheetError; load_sa_info(store, path); store_sa_json(raw_json, store); service_account_email(store); hidden_rows_from_response(resp); class GSheetClient[meta, title, sheet_titles, sheet_id, grid_row_count …]; check_access(url_or_id, store, sa_path) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/gsheet_index.py | 878 | 2 | 2 | 출력 결과 구글시트의 `계정목록` 시트 생성·동기화 (Sheets API). | class IndexRow; class ExistingRow; class SyncPlan; plan_sync(existing, desired); marketing_key(account_id, product); read_marketing(client, sheet); apply_marketing(accounts, marketing_map); roster_from_workbook(wb, stats_gids) 외 4 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/gsheet_stats.py | 332 | 3 | 4 | 출력 결과 구글시트의 **사업자별 통계 시트** 쓰기 — openpyxl 마스터 워크북을 그대로 미러링. | worksheet_to_requests(ws, sheet_id, index_gid, doc_id); push_statistics(client, wb, on_log); read_staff_keywords(client, wb); merge_staff_keywords(client, wb, on_log) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/holiday_kr.py | 132 | 1 | 0 | 한국 공휴일·영업일 (POLICY `HOLIDAY_KR`). SSOT=designs/SETTLEMENT_MODULE.md §2. | class HolidaySourceError; is_business_day(d, holidays); next_business_day(d, holidays); add_business_days(start, n, holidays); substitute_holidays(entries); holidays(year, fetch, cache_dir, extra) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/holiday_source.py | 100 | 0 | 1 | 공휴일 실 소스 — 한국천문연구원 특일정보 API(data.go.kr `getRestDeInfo`). SSOT=designs/SETTLEMENT_MODULE.md §2. | class HolidayApiError; parse_rest_days(payload, year); make_fetch(service_key, http_get, timeout); fetch_from_store(store, **kw) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/human_mouse.py | 158 | 2 | 1 | 사람처럼 마우스 이동·스크롤·호버를 **실제 브라우저 입력**으로 재현(위조 아님, 실제 Input 이벤트). | human_move(page, x, y); human_scroll(page, bursts); approach_search(page); browse_serp(page) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/human_typing.py | 194 | 2 | 1 | 사람처럼 한 글자씩 실제 키보드로 입력 — 붙여넣기(비신뢰 input) 대신 **신뢰 키이벤트**. | human_key_delay(); type_focused(page, text, jamo, delay) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/input_list.py | 745 | 12 | 4 | 입력 분석용 엑셀 파싱 (계정·상품·옵션 계층). | class Option; class Product[display_title]; class Account[label]; class InputList; account_labels(rows); read_xlsx_rows(path); class PwCandidate; parse_password_candidates(rows) 외 11 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/kw_ai.py | 344 | 4 | 1 | AI 기반 키워드 앵커 추출 + 관련성·쇼핑성 판정 (OpenAI ChatGPT). | class KeywordAIError; analyze_product(title, api_key, model, n); generate_keywords(title, use, identities, attributes, api_key, model, n); judge_keywords(title, candidates, api_key, model, use, core, identities); select_keywords(title, candidates_info, use, core, identities, n, api_key, model); recommend_title(current_title, keywords, brand, api_key, model) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/kw_metrics.py | 43 | 2 | 2 | 키워드의 쿠팡 1페이지 경쟁 지표. | class KeywordCompetition[rocket_ratio]; page1_competition(browser, keyword) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/kw_recommend.py | 441 | 2 | 7 | 키워드 추천/선정 — AI 용도·핵심(core) + AI 조합생성 + 핵심/연관 판정 + 핵심 밀착 선정. | class KeywordRec; class TrackKeyword; comp_from_idx(comp_idx); select_keywords_light(title, naver, ai_key, n, browser, log, exclude); recommend(seed_keyword, naver, browser, top_n); recommend_from_title(title, naver, browser, ai_key, top_n); rank_label(rank); keyword_in_title(keyword, title) 외 2 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/kw_suggest.py | 78 | 2 | 1 | 쿠팡 자동완성(검색어 추천) 수집 — 키워드 선정 후보 소스. | class SuggestError; fetch_suggestions(browser, prefix); collect_suggestions(browser, seeds, log) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/kw_volume.py | 152 | 4 | 0 | 네이버 검색광고 키워드도구 API — 월 검색량 + 연관 키워드. | class KeywordVolume[total, total_clicks]; class NaverCredentials; parse_credentials_file(path); class NaverAdApi[related_keywords, related_keywords_multi] |
| output/_분석_261121_T139/r193src/src/coupang_analytics/login_today.py | 120 | 6 | 1 | 그날 로그인 실패 기록 — D-068(소유자 2026-10-16). | fingerprint(account_id, pw); record_failure(account_id, reason, pw, out_dir, today, now); record_success(account_id, out_dir, now); refused_today(account_id, pw, out_dir, now); reasons_today(out_dir, today) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/manual_keywords.py | 65 | 0 | 4 | 키워드 추천 탭 [선택 키워드 저장] → **결과파일의 그 상품 블록에 키워드 추가** + 결과 구글시트 반영(F2·D-033). | class ManualKeywordError; apply_manual_keywords(account_id, business, ledger_name, keywords, out_dir, gsheet_output_url, on_log) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/match_anchor.py | 93 | 6 | 1 | 대장 줄 ↔ 쿠팡 VID **매칭 고정(앵커)** 저장소 — D-009(소유자 2026-10-09). | anchor_path(out_dir); key_of(name); class AnchorFileError; load_anchors(account_id, path); save_anchors(account_id, anchors, path); match_result_path(out_dir); save_match_result(account_id, mapping, path); load_match_results(path) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/payout.py | 143 | 2 | 1 | 정산 지급 정책 6종 (POLICY `PAYOUT_*` — 윙 최종액은 금액만·지급일은 쿠팡 정산캘린더). SSOT=designs/SETTLEMENT_MODULE.md §3. | class PayoutEstimate; week_sunday(d); payout_date(policy, week_end, revenue_month, holidays); rg_payout_date(ratio, period_start, period_end, holidays); first_payout_70(policy, rows); payout_amount(policy, row_amounts); estimate(policy, holidays, week_end, revenue_month, row_amounts) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/pipeline.py | 909 | 1 | 20 | 전체 실행 오케스트레이션(`run_full`) — **계정별로 처음부터 끝까지 완결 + 이어서 하기 지원**. | resumable_progress(out_dir); class RunPlan; plan_run_mode(newall, redo, meta, master, date_from, date_to, date_label, designated); column_dates(label_iso); run_title(keywords_off); run_log_labels(keywords_off, resume, redo_today, carry); preflight_sync_check(wb, input_list, log); compute_coupang_checks(report_acc, inv_status, date_iso) 외 2 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/pipeline_gsheet.py | 380 | 4 | 13 | 파이프라인 ↔ 구글시트 연동(입력 관리대장·결과 시트)·백업·마스터 복원. | restore_master_from_gsheet(out_dir, url, on_log); backup_sources(out_dir, input_url, output_url, on_log); pull_gsheet_keywords(wb, output_url, log); push_ledger_inventory(input_url, log, out_dir); push_company_stock(stock_url, input_url, log); inject_company_stock(wb, stock_url, log); push_coupang_checks(registry_url, checks, log); push_gsheet(wb, output_url, log, removed_accounts, renamed_accounts) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/pipeline_paths.py | 147 | 6 | 2 | 파이프라인 공용 경로/단계 헬퍼 (leaf 모듈 — pipeline·pipeline_ranks·pipeline_gsheet 공유). | column_label(date_label); master_exists(out_dir); run_days(marker); write_run_stage(stage, out_dir, day, record_day); mark_run_day(day, stage, out_dir); read_run_stage(out_dir); read_last_run_stage(out_dir) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/pipeline_process.py | 484 | 1 | 5 | ① 판매수집 — 상품/옵션 처리(_process_account·_process_option·블록 정리) + ② 키워드 검색량 매 실행 갱신(D-096). | purge_uncollected_vidless(wb, acc, log) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/pipeline_ranks.py | 893 | 2 | 11 | ③ 순위(노출조회) — 반자동 검색(자동 타이핑+Enter·화면만 읽음)·egress 회전·track_ranks_stage. | rotation_can_rotate(); drive_rank(offscreen, run_once, log, should_stop, halt_reason); track_ranks_stage(out_dir, on_log, should_stop, gsheet_output_url, stock_url, date_label, run_date) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/pipeline_sales.py | 720 | 3 | 16 | ① 판매수집 엔진 — 로그인·발견(상품조회/판매분석/재고)·계정별 처리(_process_account). | account_profile(account_id); class NeedLogin; class LoginBlocked; class LoginCredentialError; class AccountSuspended; try_login_once(account_id, password, on_log) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/pipeline_stages.py | 151 | 0 | 5 | 단계 조립(①판매수집 → ②키워드 선정 → ③반자동 순위 → 재고 역기록) — 단일 구현(정리 B6, 2026-10-10). | class StagePlan; plan_resume_stages(marker, prog); run_stages(input_list, plan, ai_key, naver, date_from, date_to, date_label, get_password, carry, redo_today, designated, grow, rank_date_label, should_stop, gsheet_input_url, gsheet_output_url, registry_url, stock_url, on_log) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/power.py | 54 | 1 | 1 | 무인 실행 중 Windows 디스플레이/시스템 절전 억제(keep-awake). | keep_awake(active) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/product_match.py | 375 | 3 | 2 | 입력 대장 상품 ↔ 쿠팡 발견(등록) 상품 매칭 → **추적 범위를 대장 상품으로 한정**. | build_tracked(ledger, res) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/product_match_ai.py | 421 | 2 | 5 | 관리대장 상품명 ↔ 쿠팡 등록상품 **AI 중심 매칭**(D-009·소유자 2026-10-09). | class Pick; class MatchOutcome; similarity(lp, d, expo); shortlist(lp, cands, discovered, expo, k); build_request(ledger, lines, cand_ids, discovered, expo); parse_response(obj, lines, cand_ids); match_ledger(ledger, discovered, anchors, vendor_ok, ask, expo, today, embed); resolved(out) 외 2 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/product_naming.py | 56 | 2 | 0 | 결과 블록 이름 현행화 — ③순위 검색결과의 **실제 노출상품명**으로(D-013 보완·소유자 2026-10-09). | serp_title(name); rename_to_exposed(wb, biz, pname, serp_name, log) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/promo_sheet.py | 136 | 1 | 2 | 관리대장 '체험단' 시트 → 체험단 시작일 자동 연결(D-086·소유자 2026-10-19). | class PromoRow; parse_promo_rows(rows); read_promo_sheet(url_or_id, store, log); apply_promo_starts(wb, promo, log) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/proxy_blocklist.py | 171 | 1 | 2 | 노출순위(③) egress IP 차단목록 — 차단 이력이 있는 egress IP를 기억해 재사용을 피한다. | parse_ip(text); load(); save(data); is_blocked(ip, data); entry(ip, data); record(ip, reason); count(data); resolve_egress_ip(browser, log) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/proxy_manager.py | 234 | 2 | 0 | proxy_manager.py | class ProxyConfigurationError; class ProxyNode[endpoint, redacted_url]; class ProxyManager[load_proxies, load_from_file] |
| output/_분석_261121_T139/r193src/src/coupang_analytics/proxy_pool.py | 215 | 3 | 3 | 노출순위(rank) 검색 전용 프록시 — 비로그인 공개검색을 고정 IP 뒤에서 수행(2026-10-01 소유자 결정). | proxy_file_path(); load_manager(); rank_proxy(mgr); rank_proxy_url(reload); rank_proxy_or_skip(log); public_search_proxy(log); rank_proxy_pool_urls(); pick_rank_proxy(tried, log) 외 2 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/rank.py | 274 | 4 | 4 | 검색 노출순위(Q2) — 비로그인 검색에서 광고 제외 오가닉 순위. | human_type_query(page, text); class RankBlocked; class SearchItem; extract_items(page); make_matcher(product_ids, vendor_item_ids, name_substr); warmup(browser); parse_serp_rank(page, matchers, max_rank); organic_rank(browser, keyword, matches, max_rank) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/registry.py | 106 | 1 | 8 | 셀독계정상품이력관리원장 — 동기화 진입점(대장 → 원장 + 이력)과 공개 API. SSOT=designs/LEDGER_REGISTRY.md. | class SyncResult; sync(reg, snap, now, judge) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/registry_apply.py | 165 | 1 | 6 | 셀독계정상품이력관리원장 — 대장 스냅샷을 원장 줄·이력으로 반영(계정·상품 추가/수정/관리중단/재개). SSOT=designs/LEDGER_REGISTRY.md §4. |  |
| output/_분석_261121_T139/r193src/src/coupang_analytics/registry_core.py | 143 | 6 | 1 | 셀독계정상품이력관리원장 — 핵심 자료구조(원장·이력 상태 계산·실행 컨텍스트). SSOT=designs/LEDGER_REGISTRY.md. | class RegistryGuardError; class RegistryIntegrityError; class Registry[account_ids, account_rows, row_status, mistaken_ids, next_no] |
| output/_분석_261121_T139/r193src/src/coupang_analytics/registry_gsheet.py | 445 | 1 | 6 | 셀독계정상품이력관리원장 — 구글시트 입출력(시트 5개 생성·서식·읽기·쓰기)·로컬 백업·실행. SSOT=designs/LEDGER_REGISTRY.md. | registry_from_values(raws); load_registry(client); save_registry(client, reg, res, now); write_coupang_check(client, checks, dry_run, on_log, lock_path); init_sheets(client, log); backup_local(raws, backup_dir, now, log); run_backfill(client, snapshots, log, dry_run, backup_dir, lock_path); run_sync(client, read_ledger, now, log, dry_run, backup_dir, lock_path, judge) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/registry_history.py | 133 | 3 | 2 | 셀독계정상품이력관리원장 — 과거 시점 복원(as_of)·관리기간(managed_between)·무결성 점검. SSOT=designs/LEDGER_REGISTRY.md §7·§8. | as_of(reg, at); managed_between(reg, start, end); check_integrity(reg) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/registry_input.py | 92 | 1 | 4 | 셀독계정상품이력관리원장 — 원장 → 앱 입력 변환(2단계 앱 연계). SSOT=designs/LEDGER_REGISTRY.md §10-1. | to_input_list(reg, as_of, on_log); password_map(reg); previous_password(reg, account_id) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/registry_judge.py | 108 | 2 | 0 | 셀독계정상품이력관리원장 — 상품명 변경 의심 쌍 자동 판단(D-070·소유자 2026-10-16 "AI 가 판단해서 보정하고 자동 진행"). | loose_key(name); load_anchor_file(path); make_judge(ask, anchors, log); judge_account(reg, snap, old, new) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/registry_lock.py | 83 | 4 | 0 | 셀독계정상품이력관리원장 — 원장 쓰기 동시 실행 잠금. SSOT=designs/LEDGER_REGISTRY.md §10-1. | class RegistryLockError; registry_lock(path, wait_sec, on_log) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/registry_model.py | 324 | 11 | 2 | 셀독계정상품이력관리원장 — 열 정의·값 정규화·관리대장 파서(원장용 스냅샷). SSOT=designs/LEDGER_REGISTRY.md. | valid_account_id(aid); canon(v); canon_pw(v); class HistRow; class RegRow[key]; class SnapProduct; class SnapAccount[stopped]; class LedgerSnapshot[ref] 외 1 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/registry_rename.py | 174 | 3 | 4 | 셀독계정상품이력관리원장 — 이름 변경(상품명·계정아이디) 보류·승인·반려. SSOT=designs/LEDGER_REGISTRY.md §6. |  |
| output/_분석_261121_T139/r193src/src/coupang_analytics/registry_settle.py | 186 | 1 | 1 | 셀독계정상품이력관리원장 — 정산 전용 계정(관리대장에 없는 위탁·우리 사업자 계정) 시트와 그 변경이력(D-103). | class SettleSheetError; class SettleRow[active, label]; parse_settle(values); replay(history_values); diff(prev, cur); ensure_sheets(client, log); sync_settle(client, now, log, dry_run); import_rows(client, accounts, skip_ids, own_ids, today) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/report.py | 85 | 1 | 1 | 판매분석 '상품별 판매 리포트'(VENDOR_ITEM) 파싱. | class OptionMetric; parse_by_option(path) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/run_result.py | 201 | 2 | 1 | 앱 [실행 결과 종합](D-168 앱 쪽 · D-172 판정 '원인 --> 결과') — ①②③·재고 역기록 실행 끝 블록. | is_error(stage, msg); verdict(crashed, stopped, failed, unfilled); class RunSummary[enter, saved, close_now, block] |
| output/_분석_261121_T139/r193src/src/coupang_analytics/sales_dashboard.py | 267 | 2 | 1 | 통합 판매현황 상단 대시보드 집계(순수 로직·오프라인) — SSOT=designs/SALES_SUMMARY.md §5-1(소유자 2026-10-21). | class Point; class Kpi; class AccountRank; class Dashboard; last_full_week(yesterday); prev_month_same(yesterday); recent_month(yesterday); short_name(label) 외 6 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/sales_history.py | 133 | 2 | 0 | 판매분석 판매금액 날짜별 누적 — output/판매분석_일별/{계정ID}/{YYYY-MM}.json (소유자 2026-10-13 · 달 파일 D-243 ③). | record(out_dir, account_id, date_from, date_to, metrics); record_period(out_dir, account_id, key, date_from, date_to, metrics); load_daily(out_dir); load_account(out_dir, account_id); load_periods(out_dir) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/sales_summary.py | 215 | 4 | 0 | 통합 판매현황 집계(순수 로직·오프라인) — SSOT=designs/SALES_SUMMARY.md(소유자 2026-10-15·2026-10-21). | class Col; class Row; class AccountBlock; class Section; class Summary; month_key(d); week_monday(d); periods(yesterday, weeks, first) 외 6 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/session_state.py | 263 | 1 | 1 | 세션 관측(observability) — 추측 대신 실측을 위한 상태 테이블 + 이벤트 로그(평문 SQLite). | failure_type_of(code, detail); is_global_signal(failure_type); observe_session_ok(account_id, final_url, auth_redirect, elapsed_ms, db_path); observe_reauth_required(account_id, final_url, db_path); observe_auth_success(account_id, final_url, elapsed_ms, db_path); observe_auth_failure(account_id, failure_type, final_url, db_path); observe_collection_done(account_id, db_path); observe_collection_empty(account_id, db_path) 외 3 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_accounts.py | 169 | 2 | 3 | 정산 다운로드 입력 = 소유자가 주는 계정 파일(텍스트: 계정ID · 비번 · 대표자-사업자) — 관리대장 대신(2026-10-06). | class AccountsFileError; class SettleAccount; parse_accounts_text(text); read_accounts_file(path); login_passwords(a, store); alt_key(account_id); save_ledger_alternates(store, cands); display_name(a) 외 4 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_additional_pay.py | 50 | 0 | 0 | 윙 추가지급(정산 > 추가지급) — 정산서 반영(D-116 ③①). | months_of(base, acct, snap); summarize(months) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_ads.py | 210 | 0 | 2 | 광고비·밀크런 원천 월별 수집 — 1원 정산(D-116 ③④⑤). 조회·보고서 요청·받기만(광고 설정은 건드리지 않음). | due_months(start, today); left_months(folder, acct, start, today); pick_report(reports, ym, n_campaigns); report_xlsx(body); collect(call, get_bytes, folder, acct, start, today, gap, max_months, get_report, fatal) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_amount.py | 60 | 0 | 0 | 정산 금액 식 3종. SSOT=designs/SETTLEMENT_MODULE.md §4 (근거 COUPANG_SETTLEMENT_DOMAIN.md §3). | class MpRevenue; mp_revenue(sales, seller_coupon, fee, myshop_fee, deduction); rg_payout(settlement_target, milkrun, ads, cfs); class RgProfit; rg_home_profit(sales, seller_coupon, fee, fulfillment, ads, review_event, inventory_compensation) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_docs.py | 445 | 1 | 1 | 정산 월자료(D-161 2단계 · D-170 소급 단계 · D-171) — 조회만으로 받는 달 단위 근거 자료와 RG 반품내역. | due_months(kind, today); months_after(lag_days, today); call_html(page, method, path, body); parse_invoice_table(html, head); fetch_purchase_tax(html_call, f, t, gap); fetch_consign_tax(html_call, f, t, gap, max_pages); fetch_live(call, ym, gap); fetch_order_detail(call, f, t, gap) 외 6 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_docs_request.py | 181 | 0 | 3 | 정산 요청형 월자료(D-171 N8 · D-170 회차 예산) — 부가세 신고 상세(윙·로켓그로스)를 '요청 → 생성 대기 → 받기'로. | plan(jobs, account, today, now, since, rg); wing_body(j); rg_body(j, now_ms); request(picked, post, save, record, gap, now); check(report, body, f, t); reference(report, verify, ym); keep(body, j, folder, verify_path) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_evidence.py | 135 | 3 | 0 | 정산 증빙 원본 전체 받기 — 순수 계산 부분(D-067). 브라우저 단계는 settlement_evidence_web. | business_of(label); account_folder(base, label); month_windows(start, end); missing_cost_weeks(reports); check_daily(rows, ws, we); check_items(rows, q, m); refund_file_name(json_items, started); listing_rows(folder) 외 2 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_evidence_web.py | 389 | 0 | 3 | 정산 증빙 원본 전체 받기 — 쿠팡 화면 단계(D-067). 2026-10-15 니코에이블에서 실제로 받힌 방식 그대로. | sales_originals(T, b, start, end, out); refund_request(T, b, label, start, end); refund_fetch(T, b, label, req, out, wait_min); wing_statements(T, b, label, start, end, out); wallet(T, b, label, out); rg_ad_milkrun(T, b, label, start, end, out); open_adcenter(T, b, label); adcenter_monthly(T, b, label, start, end, out) 외 1 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_experience.py | 110 | 0 | 1 | 체험단 비용(관리대장 두 번째 시트 '체험단') — 사업자별 고객(계약자) 부담·디프픽(우리) 부담 구분 · 정산금액에서 차감하지 않고 표시만. | norm(s); load(out, input_url, supplement); assign(rows, businesses); lines(rows); totals(ls) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_files.py | 449 | 3 | 1 | 쿠팡 정산 파일 읽기·검산·개인정보 제거·파일 이름 규칙. SSOT=designs/SETTLEMENT_MODULE.md(정산 파일 배치). | class SettleRow; class SettleFile[settle_total]; parse_wing_detail(rows, account, period_start, period_end); parse_rg_fee(rows, account, period_start, period_end); read_grid(path); scrub_pii(src, dst, columns); read_sheets(path); assert_no_pii(sheets, columns) 외 7 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_forecast.py | 207 | 1 | 0 | 정산 예정 기록·정확도 — D-078(소유자 2026-10-16 "로켓그로스 예정액 개선 — 정확한 금액인지 분석 후 적용·광고비·물류비 등 | rg_target(r); rg_sales(r); split_future(rows, today); month_dir(path); record(path, acct, ch, rows, today); load(path); accuracy(forecasts, amounts, today); summary(rows) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_jobs.py | 222 | 3 | 0 | 정산 파일 '요청 → 다음날 받기' 작업 기록·계획·목록 대조(순수 로직·오프라인). SSOT=designs/SETTLEMENT_MODULE.md. | class SettleEvent; class Job[key]; class DownloadRow; reports_for(ev); plan_requests(events, jobs, today, now, per_account_cap); mark_requested(j, now, req_id); parse_condition(text); match_downloads(rows, jobs) 외 3 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_ledger.py | 269 | 0 | 2 | 쿠팡 정산 장부 — 정산금액 = 지급 완료 + 보류 + 지급 예정 + 쿠팡 줄 생성 전 (+ 공제). 쿠팡 숫자만(D-083·D-085). | release(r); rg_window_overlap(rows); load_snapshots(snap); wing_month_targets(rows); class Ledger[wing_rows, rg_rows, holds, account] |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_managed_alloc.py | 229 | 0 | 0 | 관리 상품 몫 배분 — 쿠팡이 계정 단위로만 주는 항목을 상품 자료로 나눔(D-116 ②·D-117). 순수 함수(입력 = 쿠팡 원자료에서 뽑은 값). | ship_split(ship_rows, order_pids, mpids, returns, is_managed_vid); svc_charges(sales, last_closed); svc_settle(charges, paid, sales); line_share(lines, k, since, ratio); ad_share(pa_rows, billable, is_managed_vid, have); scoped(actual, due, covered); due_since(lines, k, since); milk_share(milk, inbound, is_managed_vid) 외 5 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_parse.py | 213 | 1 | 0 | 판매분석 파일 파싱·불변식 검증 (POLICY `PARSE_COUPANG_XLSX`). SSOT=designs/SETTLEMENT_MODULE.md §5. | class SettlementParseError; class InsightsMeta; class InsightRow; class InsightsFile; parse_int(v, where); parse_pct(v, where); parse_id(v, where); parse_date(v, where) 외 4 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_runlog.py | 251 | 0 | 0 | 정산 다운로드 실행 기록 — 정상/비정상 분석용(소유자 요구 2026-10-06). | class RunLog[saved, remaining, line, heartbeat, record …]; class Totals[add]; open_failures(rows); login_problems(rows); verdict(rows, stopped); result_block(src, pending, stopped, note, title, suspended) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_scope_judge.py | 212 | 0 | 2 | 정산 대상 상품 출처 AI 판정 — 후보 추출(프로그램) → AI 판정(프롬프트 PROMPT) → 결과 검사·판정표(프로그램) (D-230 · D-231). | old_ledger_rows(paths, known); history_rows(rows); contract_rows(db, people); targets(aid, inv_all, groups, is_mv, vname, costs, sold); packet(aid, person, tg, old, hist, cons); check_answer(pk, ans) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_seldoc_groups.py | 132 | 0 | 7 | 셀독 정산서 — 계약이 여럿인 계정의 계약별 상품군 위탁정산서(D-152 ⑤ · D-155 ①). T-25 4단계. | group_path(folder, aid, doc_id); assign(managed, judged, docs); group_filter(base, vid2pid, pids, unmapped); vid_pids(opt2pid, inv, periods); managed_pids(mpids, vp, is_mv, extra_vids); class GroupAccount[is_mv]; run(args, jobs, judge, out_dir) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_seldoc_sheet.py | 211 | 0 | 1 | 셀독 정산서 1장 그리기 — 견본 4차(D-224 · `셀독정산서_연다인_20261103기준_v4_261112_153302.xlsx`) 구성 그대로. | put(ws, r, c1, c2, v, size, bold, color, fill, fmt, align, border, rows); write(path, c, pf, basis, issued) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_seldoc_source.py | 265 | 0 | 3 | 셀독 정산서 입력 읽기 — 위탁정산서 결과 파일 · 계약서 분석 DB · 셀독 입력 폴더(사업자 대응표 + 계약·상품군 판정표). T-25 4단계. | class SeldocInputError; contract_kind(kind); goal_total(amount, profit); reach(result, amount, profit); class Contract; load_contracts(db); load_people(inputs); load_judge(inputs) 외 5 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_statement_account.py | 361 | 0 | 7 | 위탁정산서 계정 하나 — 관리 상품 몫 계산 1부(지급 줄·관리 범위·상품별 자료·정산 중 판매). T-25 이관(옛 `statement_managed.py` | num(v); verify_json(base, acct); xlsx_rows(p); ad_files(base, acct); milk_rows(base, acct, since); payout_lines(led, aid, L); deductions(r); scope(ctx, aid) 외 3 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_statement_book.py | 277 | 0 | 6 | 위탁정산서 엑셀 — 계정 정산서 1개(1쪽 A~G·참고·부속 시트) + 전체 요약. T-25 이관(옛 `statement_managed.py` 683~912줄 · | block(ws, r, title, heads, rows); book(ctx, a, dest); safe_name(s); summary_row(a, v); summary_book(ctx, res, skipped) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_statement_context.py | 165 | 0 | 10 | 위탁정산서 실행 준비 — 입력 폴더·인자 → 한 번 읽는 공통 자료(ctx). T-25 이관(옛 `statement_managed.py` 59~136줄의 모듈 전역 계산 | class StatementArgs; missing_inputs(inputs); settle_only_sheet(snapshot); contracts(table); unjudged(p, svc_judge); settle_files(base); load(a) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_statement_deduct.py | 201 | 0 | 4 | 위탁정산서 계정 하나 — 관리 상품 몫 계산 2부(공제 몫·입금 완료/예정/보류 나누기·검산 사유). T-25 이관(옛 `statement_managed.py` | status_split(line_info, gen, mset, settle_m, rates, S); class Account[due, line_ratio, put, svc_month, run]; account(ctx, acct) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_statement_scope.py | 324 | 0 | 7 | 위탁정산서 관리 상품 범위 — 소유자 2026-11-12 승인 규칙 ①~⑤(원문 "규칙안 5가지 승인, 기준일·달 단위도 제안대로 진행해"). | ledger_files(output); merge_ledgers(blocks); ledger_vids(output); inventory(output); sales_groups(recs); vid_names(stores, aid); first_starts(rows); account_history(snapshot) 외 18 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_statement_sheets.py | 172 | 0 | 1 | 위탁정산서 엑셀 공통 — 칸 쓰기·표 시트·1쪽 원 단위 숫자(검산)·관리 상품 입금 내역 줄. T-25 이관(옛 `statement_managed.py` 530~680줄 · 행동 불변). | cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw); section(ws, r, text, fill); flow(ws, r, label, amount, note, kind, fill); table(wb, title, hdr, rows, widths, money_from, total, note, fmts); class SumMismatch; shown(a); managed_lines(a, v) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_statement_source.py | 391 | 0 | 5 | 위탁정산서 입력 읽기 — 정산집계(확정분) · 계정→사업자 · 미정산(정산 예정). T-25 이관(옛 `business_statements.py` 54~394줄 · 행동 불변). | extras(path); aid_of(name); build_map(accts, led, stale, map_in, map_out); class StatsTooOld; no_option_key(pid); cost_options(wb); read_stats(stats); confirmed(data) 외 4 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_statements.py | 62 | 0 | 7 | 위탁정산서(관리 상품만 · D-116) 만들기 — 전 위탁 계정 정산서 1개씩 + 전체 요약. T-25 이관 입구(옛 `run_contract_window.py` → | run(args) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_stats.py | 399 | 0 | 4 | 정산 파일 병합 → 계정·상품·월별 정산 집계 + 계약자 정산금액. SSOT=designs/SETTLEMENT_MODULE.md. | class ProductMonth[settle_total, settle_after_costs]; class StatsResult[account_months, account_totals]; aggregate(files, cost_lines); payout_lines(files, warns); contractor_amount(contract_amount, coupang_settled); write_stats(path, res, contracts, files, amounts, costs, verify, inflows, forecast) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_store.py | 272 | 0 | 6 | 정산 로컬 기록 — output/정산/ 아래 요청 기록·받은 파일·쿠팡 지급 내역(금액 JSON)·검증 자료의 위치와 관리. | use_base(base); write_json_atomic(path, data, indent); merge_amount_file(src, dst); save_amounts(name, ch, new_rows); rename_jobs(jobs, accts, file_accounts); migrate_names(accts, log); rotate_stats(base, keep); merge_folder(src, accts) 외 1 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_verify.py | 352 | 1 | 1 | 정산 검증 — 우리 정산 파일·쿠팡 지급 내역을 쿠팡의 다른 장부(검증 자료)와 계정마다 자동 대조(순수 로직). | rg_formula(acct, amounts); rg_wallet(acct, amounts, vdata); wing_sales(acct, ours, vdata); wing_pay(acct, amounts, vdata); vat(acct, wing_ours, rg_ours, vdata); holds(acct, vdata); paydates(acct, amounts_wing, amounts_rg, holidays, calendar); failures(acct, vdata) 외 5 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_verify_collect.py | 279 | 0 | 2 | 정산 검증 자료 수집(조회만) — 쿠팡의 다른 장부로 우리 정산 파일·지급액을 대조하기 위한 원자료. | months(start, today); scrub(obj); orphan_ship_orders(files); returns_to_ask(orders, old); collect(call, open_page, start, today, note, gap, orders, fatal); keep_previous(new, old) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_watch.py | 145 | 0 | 0 | 정산 다운로드 실행 판단(순수 로직·오프라인 검증) — 18:00 앱과 함께 떠서 ①판매수집 완료를 기다렸다가 받고, | cycle_window(now); sales_done_in_cycle(marker, cycle_start); read_marker(path); sales_key(marker, now); already_done(done, key, cycle_start); read_done(path); write_done(path, key, action, reason, now, failed); plan_after_pass(stopped, work, pending, waits, idle_passes, failed) 외 2 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/settlement_wing_api.py | 337 | 5 | 2 | WING 정산 데이터 주소(화면 뒤에서 쓰는 API) — 정산 일정 조회·'엑셀 다운로드 요청'·다운로드 목록·받기. | class SiteChangedError; class ApiBlocked; class ServerBusy; wing_events(resp, account); rg_events(resp, account); cost_reports(detail); missing_week_events(reports, account, since); unlisted_row_events(rows, events, reports, account) 외 15 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/shopmine_sync.py | 372 | 0 | 4 | 샵마인 서버에서 쿠팡 위탁 계정 '현재 비밀번호'를 하루 1회 받아 관리대장(구글시트)과 대조·갱신(D-195). | class ShopmineError; store_login(creds, store); load_login(store); post_json(server, path, body, timeout); post_failover(path, body, log); find_value_by_keyname(obj, names_lower); first_record_list(obj); masked_keys(records) 외 11 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/sourcing.py | 149 | 0 | 4 | D2 소싱(Sourcing) — 신규 판매 상품 후보 발굴·분석(1단계·읽기 전용·일회성 조회). | class SourcingCandidate; analyze_keyword(keyword, naver, browser); discover_candidates(seed, naver, browser, ai_key, top_n, log) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/sourcing_score.py | 40 | 1 | 0 | 소싱 후보 점수 공식 — 순수 함수(의존 0·결정적). | sourcing_score(volume, rocket_ratio, ad_count, est_margin) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/transfer_accounts.py | 145 | 2 | 2 | 셀독전환자 계정 파일 — 미정산 계약자 중 셀독으로 전환한 계정(①셀독진행·②계정수령_상품미등록)의 정산 로그인 입력 | class TransferFileError; class TransferAccount; parse_sheet(kind, rows); read_transfer_file(path); login_passwords(a, store) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/transfer_login.py | 305 | 1 | 6 | 셀독전환자 정산 1단계 — 로그인 확인(다운로드 없음·소유자 2026-10-22·D-111). | load_state(out_dir); save_result(out_dir, aid, status, reason, src, at, fps); needs_contact(rec); write_report(accts, state, out_dir, now); counts(accts, state); busy_reason(locks); in_quiet(until, at); deadline_of(until, start) 외 6 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/transfer_settle.py | 298 | 0 | 8 | 셀독전환자 정산 2단계 — 정산 자료 받기(매일 18시 뒤 · 소유자 2026-11-08 D-179② · D-187 · 설계 §15 '2단계'). | class CumulativeLocked; class SettleTarget; daily_on(get, out_dir); settle_account(a); display_name(a); apply_args(args); pick_targets(accts, state); ready_reason(until, at, busy) 외 5 |
| output/_분석_261121_T139/r193src/src/coupang_analytics/wing_coupons.py | 132 | 1 | 2 | 윙 할인쿠폰 목록 수집(읽기만) — 쿠폰과 쿠폰별 옵션을 그대로 날짜별로 쌓음 (소유자 승인 2026-11-06). | class CouponFetchError; collect(page, start, end, rest); record_day(page, account_id, out_dir, log, gap, start, end) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/workbook.py | 621 | 5 | 7 | 출력 워크북 '셀독 상품 데이터' — **시트=사업자, 상품 블록(계약/개인) + 키워드 노출순위, 일자 가로 누적**. | class OutputWorkbook[empty, load, save, has_product, product_keywords …] |
| output/_분석_261121_T139/r193src/src/coupang_analytics/workbook_common.py | 254 | 8 | 1 | 워크북 공용 상수·헬퍼·서식 dataclass (leaf — workbook·workbook_render 공유). |  |
| output/_분석_261121_T139/r193src/src/coupang_analytics/workbook_dates.py | 309 | 1 | 1 | 워크북 날짜 칸·수집 이력·측정 주기 mixin — workbook.py 에서 분리(대형 파일 정비, 행동 불변). |  |
| output/_분석_261121_T139/r193src/src/coupang_analytics/workbook_index.py | 281 | 1 | 1 | 워크북 목차(_build_index)·체험단효과(promo_effect) mixin — 렌더링에서 다시 분리. |  |
| output/_분석_261121_T139/r193src/src/coupang_analytics/workbook_lifecycle.py | 337 | 1 | 1 | 워크북 계정·블록 정리 mixin — workbook.py 에서 분리(대형 파일 정비, 행동 불변). |  |
| output/_분석_261121_T139/r193src/src/coupang_analytics/workbook_meta.py | 542 | 1 | 1 | 워크북 숨김 메타시트(상품 속성) mixin — workbook.py 에서 분리(대형 파일 정비, 행동 불변). |  |
| output/_분석_261121_T139/r193src/src/coupang_analytics/workbook_render.py | 554 | 1 | 1 | 워크북 렌더링 mixin — apply_style·서식·목차(_build_index)·체험단효과·마이그레이션. |  |
| output/_분석_261121_T139/r193src/src/coupang_analytics/workbook_sales.py | 233 | 4 | 7 | 결과 파일 첫 시트 '통합판매현황' 그리기·구글시트 반영 — SSOT=designs/SALES_SUMMARY.md(소유자 2026-10-15). | account_labels(owb); managed_vids(owb); managed_counts(owb); refresh_sales_sheet(owb, out_dir, log, today); write_sales_sheet(xwb, summary, reasons, board); push_sales_sheet(client, owb, log) |
| output/_분석_261121_T139/r193src/src/coupang_analytics/workbook_sales_dash.py | 391 | 2 | 4 | 통합판매현황 상단 대시보드 그리기·차트(엑셀·구글) — SSOT=designs/SALES_SUMMARY.md §5-1(소유자 2026-10-21·D-094·D-098). | col_width(c); write_dashboard(ws, d, r, data_col, reasons); paren(names); pct_text(v); read_specs(ws); place(units, x0, x1); xl_geometry(sp); g_geometry(sp) 외 3 |
| output/_분석_261121_T139/scripts/cancel_orders.py | 21 | 0 | 0 | T139: 정산 판매수수료 파일들에서 옵션ID 의 '주문 정산취소' 줄 주문ID 가 다른 파일/날짜의 '주문 정산' 줄에 있는지(읽기만). |  |
| output/_분석_261121_T139/scripts/daily_neg.py | 17 | 0 | 0 | T139: 판매분석_일별/<계정>/<YYYY-MM>.json 에서 판매수량 음수(옵션)·합계 음수 목록(읽기만). |  |
| output/_분석_261121_T139/scripts/dump_blocks.py | 17 | 0 | 0 | T139: 빈 칸 키워드가 붙은 상품 블록 덤프(읽기만). 사용: py -3.12 -I -X utf8 dump_blocks.py <xlsx> <out.txt> |  |
| output/_분석_261121_T139/scripts/ledger_rows.py | 18 | 0 | 0 | T139: 관리대장 사본에서 대상 상품 줄의 계정ID·상품명·상태 칸·취소선·숨김만 보기(비밀번호 칸은 읽지 않음·읽기만). |  |
| output/_분석_261121_T139/scripts/neg_count.py | 24 | 0 | 0 | T139: 통계 엑셀 '판매량' 줄 음수 칸을 시트(사업자)·날짜별로 셈(읽기만). 사용: py -3.12 -I -X utf8 neg_count.py <xlsx> <out.tsv> |  |
| output/_분석_261121_T139/scripts/peek_raw.py | 23 | 0 | 0 | T139: _raw 판매/재고 json.gz 구조와 특정 VID 줄 보기(읽기만). 사용: py -3.12 -I -X utf8 peek_raw.py <gz> [vid] | keys(o, depth, pre) |
| output/_분석_261121_T139/scripts/rank_targets.py | 39 | 0 | 1 | T139: R193 코드(0ded9cd 사본)로 마스터를 읽어 '판매중' 빈 순위 칸마다 ③ 제외 사유를 판정(읽기만·저장 안 함). |  |
| output/_분석_261121_T139/scripts/raw_status.py | 11 | 0 | 0 | T139: _raw <계정>_vendor_inventory_p*.json.gz 에서 VID 가 든 상품(productList) 의 productStatus(읽기만). |  |
| output/_분석_261121_T139/scripts/raw_vid.py | 11 | 0 | 0 | T139: _raw <계정>_sales_p*.json.gz 에서 VID 별 판매 지표(읽기만). 사용: py -3.12 -I -X utf8 raw_vid.py <raw폴더> <계정> [vid...] |  |
| output/_분석_261121_T139/scripts/settle_rows.py | 11 | 0 | 0 | T139: 정산 판매수수료 엑셀에서 옵션ID 행 보기(읽기만). 사용: py -3.12 -I -X utf8 settle_rows.py <xlsx> <vid,...> |  |
| output/_분석_261121_T139/scripts/settle_vs_daily.py | 25 | 0 | 0 | T139: 정산 판매수수료(주정산) 옵션ID·날짜·거래유형별 수량 합 vs 판매분석_일별 판매수량(읽기만). |  |
| output/_분석_261122_output42/scripts/an.py | 50 | 0 | 0 |  | ts(l) |
| output/_분석_261122_output42/scripts/b42.py | 10 | 0 | 0 | 정산 처리기록 한 실행 집계(단계·결과 · 정상 밖 계정별). 사용: py -3.12 -I -X utf8 b42.py <처리기록 csv> |  |
| output/_분석_261122_output42/scripts/contr.py | 17 | 0 | 0 | 계약자 현황 엑셀: 시트 수 · 요약 앞 줄 · 사업자 시트 하나 머리글·'자료 없음' 표시 찾기. 사용: py -3.12 -I -X utf8 contr.py <xlsx> |  |
| output/_분석_261122_output42/scripts/fillp.py | 10 | 0 | 0 | 한 시트 11.20·11.19 칸 값·채우기 색 보기. 사용: py -3.12 -I -X utf8 fillp.py <xlsx> <시트> <줄수> |  |
| output/_분석_261122_output42/scripts/hidden.py | 9 | 0 | 0 | 숨긴 시트 내용 보기(_순위묶음·_날짜기준·_수집스탬프 앞부분). 사용: py -3.12 -I -X utf8 hidden.py <xlsx> |  |
| output/_분석_261122_output42/scripts/probe.py | 10 | 0 | 0 | 마스터 구조 보기: 시트 목록 · 한 시트 앞 줄(A~H) · 날짜 머리글. 사용: python -I -X utf8 probe.py <xlsx> <시트> <줄수> |  |
| output/_분석_261122_output42/scripts/tsum.py | 10 | 0 | 0 | 통합판매현황 날짜 머리글·합계 줄 찾기. 사용: py -3.12 -I -X utf8 tsum.py <xlsx> |  |
| output/_분석_261122_output42/scripts/wdiff.py | 23 | 0 | 0 | ⚠·❌ 줄 종류(숫자·따옴표 안 이름 지움) 비교: 새 로그에만 있는 종류 · 옛 로그에만 있는 종류. 사용: py -3.12 -I -X utf8 wdiff.py <새 로그> <옛 로그>... | kinds(f) |
| output/_분석_261122_output42/scripts/xl42.py | 129 | 2 | 0 | output42 엑셀 점검(읽기만). | parse(path); minus1(label) |
| output/_분석_261122_output42/scripts/xl42b.py | 32 | 0 | 1 | 보조: ① 가 묶음 순위 빈 칸 목록 ② 날짜별 노출·방문자 0 비율 ③ 판매량 음수 11.20 ④ 특정 상품 블록 값. 사용: py -3.12 -I -X utf8 xl42b.py <output 폴더> |  |
| output/_분석_261122_output42/scripts/xl42c.py | 22 | 0 | 1 | 11.20 노출 순위 빈 칸 분류(우선순위: 쿠팡 판매중지 → 대장 취소선(⛔) → 격일 '나' 쉬는 날 → 그 밖) + 벅스·55마켓 블록. 사용: py -3.12 -I -X utf8 xl42c.py <output 폴더> |  |
| output/_분석_261122_시트대조/scripts/a1_master_tabs.py | 5 | 0 | 0 |  |  |
| output/_분석_261122_시트대조/scripts/a2_peek.py | 11 | 0 | 0 |  |  |
| output/_분석_261122_시트대조/scripts/a3_peek_sales.py | 9 | 0 | 0 |  |  |
| output/_분석_261122_시트대조/scripts/s1_read_gsheets.py | 62 | 0 | 3 | READ-ONLY: 결과 구글시트 전 탭 값 + 관리대장(앱 리더) 필요한 칸만 저장. 쓰기 API 호출 없음. | result_sheet(); ledger() |
| output/_분석_261122_시트대조/scripts/s2_extract_master.py | 77 | 0 | 2 | READ-ONLY: 운용 마스터(어제 09:10 저장본)의 블록 목록 + 쿠팡 상품조회 원문(_raw) 목록 + 날짜별 사본의 VID 첫 등장일. | blocks(); catalog(); first_seen() |
| output/_분석_261122_시트대조/scripts/s3_compare_sheets.py | 102 | 0 | 0 | Q-A: 마스터(11-21 09:10 저장본) ↔ 결과 구글시트(지금 값) 사업자 시트 대조 — 블록(이름+VID)·행 라벨 키로 맞춰 날짜별 값 비교. | norm(v); keyed(grid) |
| output/_분석_261122_시트대조/scripts/s4_compare_sales_index.py | 62 | 0 | 0 | Q-A 보충: 통합판매현황 상세표(계정·상품·구분 × 날짜) 마스터↔구글 대조 · 날짜 칸별 채움 수 · 계정목록 로스터 대조. | s(v); n(v); detail(grid) |
| output/_분석_261122_시트대조/scripts/s5_link_blocks.py | 75 | 0 | 0 | Q-B 1단계(프로그램 = 후보 추출만): 결과 블록 VID ↔ 관리대장 줄(① 매칭 결과 _매칭결과.json) ↔ 쿠팡 등록상품(_raw 상품조회) 연결. |  |
| output/_분석_261122_시트대조/scripts/s6_sales_scope.py | 49 | 0 | 5 | Q-B 통합판매현황: 관리 상품 범위(D-094 블록 VID + D-107 같은 상품명 다른 VID)를 앱 함수 그대로 재계산(읽기만) → |  |
| output/_분석_261122_시트대조/scripts/s7_samename_pid.py | 31 | 0 | 0 | D-107 같은 상품명 VID 중 지금 상품조회에 없는 VID → 노출상품ID(_상품ID_전체.json)로 블록 VID 와 같은 노출상품인지 대조. |  |
| output/_분석_261122_시트대조/scripts/s8_block_sales.py | 33 | 0 | 2 | 확인 필요 블록들의 판매(일별 판매분석 저장 · 4/1~11/20) 합계 — 영향 크기. | tot(aid, vids) |
| output/_분석_261122_시트대조/scripts/s9_write_csv.py | 45 | 0 | 0 | Q-B 분류 CSV — 판정은 AI(Claude) 검토 결과를 그대로 옮긴 것(아래 JUDGE·LINE_JUDGE). 프로그램은 옮기기만. |  |
| output/_분석_261122_정산속도/scripts/compare_accounts.py | 60 | 0 | 0 | 같은 계정의 정기 블록(회차 첫 블록)을 회차끼리 비교 — parse_rounds.py 출력 CSV 사용 (읽기 전용 분석). | main(out_dir, *rounds) |
| output/_분석_261122_정산속도/scripts/decompose.py | 36 | 0 | 0 | 11-21 vs 기준 회차 — 같은 계정 정기 블록 늘어난 시간을 원인별로 나눔(읽기 전용 · parse_rounds.py CSV). | first(rd); parts(r) |
| output/_분석_261122_정산속도/scripts/parse_rounds.py | 185 | 0 | 0 | 정산 실행 로그(실행_*.log) → 계정 블록 × 단계별 소요 시간 (읽기 전용 분석 · 2026-11-22). | parse(path); classify(cur, msg); main(out_dir, *logs) |
| output/_분석_261122_정산속도/scripts/timeline.py | 21 | 0 | 0 | 조회([조회]) 한 건 간격 · 검증 수집 시간을 시간대별로 — 앱 ③·아침 보충 동시 실행 영향 확인 (읽기 전용). | gaps(path) |
| output/_분석_261123_output43/scripts/an.py | 50 | 0 | 0 |  | ts(l) |
| output/_분석_261123_output43/scripts/b42.py | 10 | 0 | 0 | 정산 처리기록 한 실행 집계(단계·결과 · 정상 밖 계정별). 사용: py -3.12 -I -X utf8 b42.py <처리기록 csv> |  |
| output/_분석_261123_output43/scripts/contr.py | 17 | 0 | 0 | 계약자 현황 엑셀: 시트 수 · 요약 앞 줄 · 사업자 시트 하나 머리글·'자료 없음' 표시 찾기. 사용: py -3.12 -I -X utf8 contr.py <xlsx> |  |
| output/_분석_261123_output43/scripts/daily43.py | 21 | 0 | 0 | 판매분석_일별\{계정}\2026-11.json 에서 11-06~11-21 날짜별 기록 유무 표 + 날짜마다 빠진 계정. 사용: py -3.12 -I -X utf8 daily43.py <판매분석_일별 폴더> |  |
| output/_분석_261123_output43/scripts/hist43.py | 18 | 0 | 0 | 처리기록_누적.csv 에서 지속 문제 첫 등장·날짜별 건수(읽기만). 사용: py -3.12 -I -X utf8 hist43.py <처리기록_누적.csv> |  |
| output/_분석_261123_output43/scripts/parse_rounds.py | 185 | 0 | 0 | 정산 실행 로그(실행_*.log) → 계정 블록 × 단계별 소요 시간 (읽기 전용 분석 · 2026-11-22). | parse(path); classify(cur, msg); main(out_dir, *logs) |
| output/_분석_261123_output43/scripts/prog43.py | 20 | 0 | 0 | 11-22 회차 진행율(막힌 계정 제외). 3바퀴(최종) 처리기록 기준 계정별 결과. 사용: py -3.12 -I -X utf8 prog43.py <정산\로그 폴더> |  |
| output/_분석_261123_output43/scripts/settle43.py | 52 | 0 | 0 | 정산 11-22 회차 진행 판정(읽기만). 처리기록_{실행ID}.csv 들 + 재시도_오류기록.csv + _재시도_상태.json. | short(a) |
| output/_분석_261123_output43/scripts/wdiff.py | 23 | 0 | 0 | ⚠·❌ 줄 종류(숫자·따옴표 안 이름 지움) 비교: 새 로그에만 있는 종류 · 옛 로그에만 있는 종류. 사용: py -3.12 -I -X utf8 wdiff.py <새 로그> <옛 로그>... | kinds(f) |
| output/_분석_261123_output43/scripts/xl42.py | 129 | 2 | 0 | output42 엑셀 점검(읽기만). | parse(path); minus1(label) |
| output/_분석_261123_output43/scripts/xl42b.py | 32 | 0 | 1 | 보조: ① 가 묶음 순위 빈 칸 목록 ② 날짜별 노출·방문자 0 비율 ③ 판매량 음수 11.20 ④ 특정 상품 블록 값. 사용: py -3.12 -I -X utf8 xl42b.py <output 폴더> |  |
| output/_분석_261123_output43/scripts/xl42c.py | 22 | 0 | 1 | 11.20 노출 순위 빈 칸 분류(우선순위: 쿠팡 판매중지 → 대장 취소선(⛔) → 격일 '나' 쉬는 날 → 그 밖) + 벅스·55마켓 블록. 사용: py -3.12 -I -X utf8 xl42c.py <output 폴더> |  |
| output/_분석_261123_output43/scripts/xl43.py | 136 | 0 | 0 | output43 엑셀 점검(읽기만 · xl42.py 를 복사해 고침). | parse(path); same_label(X, name) |
| output/_분석_261123_T162/scripts/compare_before_after.py | 42 | 0 | 0 | 바로잡기 전후 마스터 전체 비교(값) — 모든 시트·모든 칸. 바뀐 칸을 (시트, 블록 이름, 지표, 날짜)로 묶어 출력. | grid(path); block_of(cells, r) |
| output/_분석_261123_T162/scripts/scan_normalize_logs.py | 36 | 0 | 0 | 운용 로그 전체에서 '[정체성] 기존 블록 … (이름 정규화)' 줄 → 옵션 분리 잘못 옮김과 같은 모양 후보. | prefix(n) |
| output/_분석_261123_T163_빠른정산/되돌림_시험.py | 102 | 0 | 0 | T-163 ⑦ 빠른정산 '지급가능×90%' 규칙 후보 과거 달 되돌림 시험 — 파일만 읽음(로그인·네트워크 없음). | rh(x); rf(x); rc(x); load(); preds(r); band(d); main() |
| output/_분석_261123_마스터반영/scripts/check_master.py | 113 | 0 | 4 | 마스터 반영 확인(읽기 전용) — 운용 사본 output43 의 마스터·백업으로 ①계정 ②상품 ⑤빈칸채움 정렬 ④직원 키워드를 대조. | class FakeClient[sheet_titles, read_values_batch]; sim(master_path, sheet_path, skip) |
| output/_분석_261123_마스터반영/scripts/disc_check.py | 17 | 0 | 1 |  |  |
| output/_분석_261123_마스터반영/scripts/first_seen.py | 16 | 0 | 0 |  |  |
| output/_분석_261123_마스터반영/scripts/led_check.py | 25 | 0 | 2 |  |  |
| output/_분석_261123_정산재시도구현/repro_1122.py | 48 | 0 | 3 | 11-22 회차 실측 재현(사본 · 로그인 0 · 읽기만) — 1바퀴(261122_015019) 끝 시도표·처리기록을 넣으면 새 코드의 남은 일 바퀴 계획이 | class Acc |
| output/_분석_261124_정산서2종_시험/시험스크립트/run_seldoc.py | 35 | 0 | 0 | 셀독 정산서 오프라인 드라이런 — 네트워크 차단 후 tools/settlement_seldoc.py main. 인자: make/groups. |  |
| output/_분석_261124_정산서2종_시험/시험스크립트/run_stmt.py | 38 | 0 | 0 | 위탁정산서 오프라인 드라이런 — 네트워크 전부 차단 후 tools/settlement_statements.py main 호출. 출력 = scratchpad 만. |  |
| output/_분석_261125_T130예정줄/ab.py | 35 | 0 | 7 | ab.py <src> <out.json> <aid,../PEND> — S1 저장 ctx 하나로 여러 계정 새 형식(예정분 있는 달만) + 옛 엑셀 예정분(ushare)·E1 |  |
| output/_분석_261125_T130예정줄/cmp2.py | 11 | 0 | 0 |  |  |
| output/_분석_261125_T130예정줄/t130bt.py | 53 | 0 | 6 |  |  |
| output/_분석_261125_T130예정줄/t130bt2.py | 55 | 0 | 6 |  |  |
| output/_분석_261125_T130예정줄/구현/1_계산.py | 63 | 0 | 7 | 1_계산.py <코드 폴더> <나갈 json> <계정ID …> — 계정 하나씩 저장 표본(ctx_2.pkl · output44 · 기준일 2026-11-23)으로 옛 엑셀 위탁정산서 계산만 돌려 | cells(A, aid) |
| output/_분석_261125_T130예정줄/구현/2_대조.py | 68 | 0 | 0 | 2_대조.py — 1_계산.py 결과(전_병합판.json · 후_구현.json)와 통제 독립 재계산(ind4.py 칸 정의) 대조. | mine(pre); score(cs, i, drop, keep) |
| output/_분석_261125_T130예정줄/구현/3_J대조표.py | 108 | 0 | 7 | 3_J대조표.py <코드 폴더> <표 계정(쉼표)> <나다라 계정(쉼표)> — 지급 끝난 줄 J 방식: 쿠팡 원문(지급내역 JSON · 비용 리포트 xlsx 를 여기서 직접 읽음 = 엔진 함수 안 씀) | n(v); kst(s); norm(x); raw_reports(acct); run(aid) |
| output/_분석_261125_T130예정줄/재비교_예측시점/0_판매분석_점검.py | 27 | 0 | 2 |  |  |
| output/_분석_261125_T130예정줄/재비교_예측시점/1_자료뽑기.py | 54 | 0 | 8 | 1_자료뽑기.py <코드 폴더(a4f1812)> <나갈 json> <계정ID …> — 계정 하나씩. 비용 리포트 주기 · 지난 달 확정 비율 · 판매분석 일별 RG 관리/전체 · |  |
| output/_분석_261125_T130예정줄/재비교_예측시점/2_채점.py | 207 | 0 | 0 | 2_채점.py <자료.json> [기준일 간격=29] [나갈 이름] — 예측 시점에 가진 자료만으로 A·B·C·D 채점(D-268). 리포트 끝 R = e − 7h일 · 기준일 = R + 29일 · 판매분석 = 기준일 전날까지. | mend(m); prevm(m); days(a, b); class Acc[sales, judge, month, week, fillm …]; load(); ratios_D(a, past, kind, b, fill, last); forecast(a, q, past, b); run() 외 3 |
| output/_분석_261125_T130예정줄/재비교_예측시점/3_추가표.py | 30 | 0 | 0 |  | sc(cs, kf, m) |
| output/_분석_261125_T130예정줄/재비교_예측시점/옛숫자재현/t130bt2_재현.py | 55 | 0 | 6 |  |  |
| output/_분석_261125_T130예정줄/재비교_예측시점/옛숫자재현/합계.py | 15 | 0 | 0 |  | rd(fs) |
| output/_분석_261125_T130예정줄/재비교_예측시점/통제_독립재계산/ind.py | 60 | 0 | 0 |  | rng(a, b); ratio(D, a, b); eom(y, m); rr(D, q, b); cells(basis); sc(cs, m, drop) |
| output/_분석_261125_T130예정줄/재비교_예측시점/통제_독립재계산/ind2.py | 63 | 0 | 0 |  | rng(a, b); ratio(D, a, b); eom(y, m); rr(D, q, b); cells(basis); sc(cs, m, drop) |
| output/_분석_261125_T130예정줄/재비교_예측시점/통제_독립재계산/ind3.py | 60 | 0 | 0 |  | rng(a, b); ratio(D, a, b); eom(y, m); rr(D, q, b); cells(basis); sc(cs, m, drop) |
| output/_분석_261125_T130예정줄/재비교_예측시점/통제_독립재계산/ind4.py | 58 | 0 | 0 |  | rng(a, b); ratio(D, a, b); eom(y, m); rr(D, q, b); cells(basis); sc(cs, m, drop) |
| output/_분석_261125_확정자료저장/t188/sample.py | 44 | 0 | 8 |  | norm(o); h(o) |
| output/_분석_261125_확정자료저장/스크립트/close.py | 43 | 0 | 2 |  |  |
| output/_분석_261125_확정자료저장/스크립트/prof.py | 43 | 0 | 13 |  | wrap(mod, name) |
| output/_분석_261125_확정자료저장/스크립트/proto.py | 57 | 0 | 11 |  | per_file(fn, kind); norm(o) |
| output/_분석_261125_확정자료저장/스크립트/stab2.py | 51 | 0 | 0 |  | load(d); done(r) |
| output/_분석_261125_확정자료저장/스크립트/wbpk.py | 18 | 0 | 2 |  |  |
| output/_분석_261126_output46/scripts/an.py | 50 | 0 | 0 |  | ts(l) |
| output/_분석_261126_output46/scripts/b42.py | 10 | 0 | 0 | 정산 처리기록 한 실행 집계(단계·결과 · 정상 밖 계정별). 사용: py -3.12 -I -X utf8 b42.py <처리기록 csv> |  |
| output/_분석_261126_output46/scripts/prog46.py | 69 | 0 | 0 | 정산 회차 진행율(읽기만). 오늘 실행 로그·처리기록을 어제 같은 바퀴(첫 바퀴)와 비교. | rows(run); heads(run) |
| output/_분석_261126_output46/scripts/raw46.py | 44 | 0 | 0 | 11.25 노출·방문자 0 원인 확인(읽기만). ① 원문(_raw/*_sales_p*.json.gz)과 판매분석_일별/<계정>/2026-11.json 의 날짜별 노출·방문자 합. | walk(o, acc) |
| output/_분석_261126_output46/scripts/warn46.py | 41 | 0 | 0 | ⚠·❌ 줄 종류를 오늘(11-26)과 어제(11-25) 앱 로그에서 비교(읽기만). | kinds(path) |
| output/_분석_261126_output46/scripts/xl46.py | 73 | 0 | 0 | output46 엑셀 점검(읽기만 · xl43.py 의 parse 를 가져와 고침). | parse(path); num(x); report(label, path) |
| output/_분석_261126_T179남은일/스크립트/common.py | 43 | 4 | 3 |  | args_rows(tag); ctx(src_dir, tag) |
| output/_분석_261126_T179남은일/스크립트/s01_lines.py | 14 | 0 | 3 |  |  |
| output/_분석_261126_T179남은일/스크립트/s10_ad.py | 39 | 0 | 3 |  |  |
| output/_분석_261126_T179남은일/스크립트/s10_cfs.py | 39 | 0 | 6 |  |  |
| output/_분석_261126_T179남은일/스크립트/s10_fail.py | 20 | 0 | 0 |  |  |
| output/_분석_261126_T179남은일/스크립트/s10_milk.py | 24 | 0 | 3 |  |  |
| output/_분석_261126_T179남은일/스크립트/s10_milk2.py | 98 | 0 | 3 |  | runs(files, lines) |
| output/_분석_261126_T179남은일/스크립트/s10_rest.py | 38 | 0 | 2 |  |  |
| output/_분석_261126_T179남은일/스크립트/s10_rg.py | 22 | 0 | 2 |  |  |
| output/_분석_261126_T179남은일/스크립트/s11_groups.py | 41 | 0 | 7 |  |  |
| output/_분석_261126_T179남은일/스크립트/s12_after.py | 96 | 0 | 8 |  |  |
| output/_분석_261126_T179남은일/스크립트/s13.py | 20 | 0 | 2 |  |  |
| output/_분석_261126_T179남은일/스크립트/s14.py | 9 | 0 | 2 |  |  |
| output/_분석_261126_T179남은일/스크립트/s15_sample.py | 25 | 0 | 8 |  |  |
| output/_분석_261126_T179남은일/스크립트/s16_bank.py | 19 | 0 | 0 |  |  |
| output/_분석_261126_T179남은일/스크립트/s17_merge.py | 44 | 0 | 0 |  |  |
| output/_분석_261126_T179남은일/스크립트/s18_cmp.py | 22 | 0 | 0 |  |  |
| output/_분석_261126_T179남은일/스크립트/s19.py | 13 | 0 | 0 |  |  |
| output/_분석_261126_T179남은일/스크립트/s20_wait.py | 13 | 0 | 4 |  |  |
| output/_분석_261126_T179셀독판정/스크립트/build_candidate.py | 129 | 0 | 0 | T-179 셀독 상품군 판정 후보 — AI 판정(J 표 · Claude 2026-11-26)을 판정표 모양으로 옮김(판정은 이 파일의 J · 프로그램은 옮기기·근거 붙이기만). |  |
| output/_분석_261126_T179셀독판정/스크립트/probe.py | 146 | 0 | 9 | T-179 셀독 상품군 판정 후보 — 근거 추출(읽기만 · 판정은 AI). 실행2(D427_261126_090845) 자료 그대로. |  |
| output/_분석_261126_T179셀독판정/스크립트/verify.py | 61 | 0 | 5 | 후보 판정표 검증(오프라인 · 실행2 자료 · 읽기만 · 결과 파일은 ../검증_상품군/ 에만 씀). |  |
| output/_분석_261126_계약일재판정/s1_추출.py | 67 | 0 | 0 |  | rows(n); names(*xs) |
| output/_분석_261126_계약일재판정/s2_대조.py | 26 | 0 | 0 |  | load(k) |
| output/_분석_261126_대장기준/s1_대장계정.py | 12 | 0 | 2 | 실행1 자료: 지금 결과 엑셀(=현재 관리대장) 계정 vs 날짜별 사본에만 있는 계정. |  |
| output/_분석_261126_대장기준/s2_출처판정_정리.py | 26 | 0 | 0 | D-427: 출처판정에서 '계약서' 출처 줄 제거 + ⑨ 재판독의 상품 단위 판정 2가지 반영(계약 근거가 아닌 것만). 원본은 안 고침. |  |
| output/_분석_261126_대장기준/s3_끝까지.py | 34 | 0 | 2 | D-427 끝까지 1번 — 실행2 사본 · 새 코드(worktree) · 위탁 → 셀독 순서(배치와 같은 자식 단계 함수 _job) · 시트 안 씀(sheets={}) · 확정 장부 안 씀(실행1 과 같은 조건). | log(s) |
| output/_분석_261126_대장기준/s3b_셀독만.py | 19 | 0 | 2 | s3 의 셀독 단계만 다시 — 배치처럼 위탁 결과에 'out'(위탁 결과 폴더)을 붙여 넘김(statement_batch._stages 와 같음). | log(s) |
| output/_분석_261126_대장기준/s4_비교.py | 45 | 0 | 0 | 실행2 옛 결과(배치_261125_215759) ↔ D-427 새 결과 — 계정별 요약 숫자 · 확인 필요 사유 · 새 형식 달 수 · 셀독 장 수. | summ(d); reasons(d, st) |
| output/_분석_261126_확정장부/스크립트/child.py | 45 | 0 | 3 |  |  |
| output/_분석_261126_확정장부/스크립트/look.py | 44 | 1 | 0 |  |  |
| output/_분석_261126_확정장부/스크립트/reopen.py | 95 | 1 | 5 |  | say(*a) |
| output/_분석_261126_확정장부/스크립트/replay.py | 57 | 0 | 3 |  | say(*a) |
| output/_분석_261126_확정장부/스크립트/sample2.py | 91 | 0 | 8 |  | norm(o); h(o) |
| output/_분석_261126_확정장부/스크립트/versus.py | 50 | 1 | 0 |  |  |
| output/_분석_261126_확정장부/통제검증/indep.py | 53 | 0 | 0 |  | pay(b); nz(r) |
| output/_분석_261126_확정장부/통제검증/sample2.py | 47 | 0 | 9 |  | norm(o); h(o) |
| output/_분석_261127_output48/scripts/an.py | 50 | 0 | 0 |  | ts(l) |
| output/_분석_261127_output48/scripts/diff48.py | 78 | 1 | 0 | ① 끝(진행중.xlsx 02:23) 대비 최종 마스터(13:12) 칸 차이 + 아침 보충 기록(json '바뀐 칸')과 대조. 읽기만. | parse(path); num(x) |
| output/_분석_261127_output48/scripts/mid48.py | 16 | 0 | 1 | ① 끝(진행중.xlsx 02:23) 11.25·11.26 판매·노출·방문 칸 수·합(읽기만 · parse = diff48.py 앞부분 그대로 씀). |  |
| output/_분석_261127_output48/scripts/settle_batch.py | 83 | 0 | 0 | 정산서 배치 보고 '확인 필요' 표 분류(읽기만). 사용: py -3.12 -I -X utf8 settle_batch.py <정산서 폴더> <출력> | table(md); kind(c) |
| output/_분석_261127_output48/scripts/settle_batch2.py | 70 | 0 | 0 | 정산서 배치 '확인 필요' 표 분류 v2(읽기만 · 사유 글자 규칙 = 전체 248줄 판독 뒤 고정). | rows_of(md); cat(c); acct(c) |
| output/_분석_261127_output48/scripts/settle_heads.py | 15 | 0 | 0 | 정산 실행 로그 머리·꼬리(읽기만). 사용: py -3.12 -I -X utf8 settle_heads.py <정산\로그> <출력파일> |  |
| output/_분석_261127_output48/scripts/settle_login48.py | 31 | 0 | 0 | 회차 첫 바퀴 로그인 막힘 비교(11-26 vs 11-27 · 읽기만). 사용: py -3.12 -I -X utf8 settle_login48.py <정산\로그> <출력> | kind(s) |
| output/_분석_261127_output48/scripts/settle_now48.py | 43 | 0 | 0 | 지금 실행(261127_140623) 처리기록·오류 로그 집계(읽기만). 사용: py -3.12 -I -X utf8 settle_now48.py <정산\로그> <출력> | last_exc(b) |
| output/_분석_261127_output48/scripts/settle_prog48.py | 66 | 0 | 0 | 증빙 받기 진행율(읽기만 · prog46.py 방식). 사용: py -3.12 -I -X utf8 settle_prog48.py <정산\로그> <zip_목록.csv> <출력> | heads(run); results(run); biz(a) |
| output/_분석_261127_output48/scripts/settle_repro_keyerror.py | 19 | 0 | 2 | 재현(읽기만): 정산 집계가 검증자료/*.json 을 전부 계정 검증 자료로 읽을 때 '결제확정_지연분포.json' 이 KeyError '수집일' 을 내는가. |  |
| output/_분석_261127_output48/scripts/warn48.py | 41 | 0 | 0 | ⚠·❌ 줄 종류를 오늘(11-27)과 어제(11-26) 앱 로그에서 비교(읽기만). | kinds(path) |
| output/_분석_261127_output48/scripts/xl48.py | 111 | 0 | 0 | output48 엑셀 점검(읽기만 · output46 xl46.py 의 parse 를 가져와 날짜·파일만 바꿈). | parse(path); num(x); report(label, path) |
| output/_분석_261129_output49/scripts/app_an.py | 50 | 0 | 0 |  | ts(l) |
| output/_분석_261129_output49/scripts/app_login.py | 60 | 0 | 0 | 앱 로그의 로그인 시도별 결과(읽기만 · 비밀번호 값은 로그에 없음 · 값 출력 없음). | classify(block) |
| output/_분석_261129_output49/scripts/app_warn.py | 41 | 0 | 0 | ⚠·❌ 줄 종류를 오늘(11-27)과 어제(11-26) 앱 로그에서 비교(읽기만). | kinds(path) |
| output/_분석_261129_output49/scripts/app_xl.py | 194 | 1 | 0 | output49 엑셀 점검(읽기만 · output48 xl48.py·diff48.py 의 parse 를 그대로 쓰고 날짜·파일만 바꿈). | parse(path); empty(x); num(x); zero_blocks(R, d); report(label, path, detail); check(rec_path, R, label) |
| output/_분석_261129_output49/scripts/app_xl_diffdetail.py | 24 | 0 | 1 | 11-29 실행 전 백업 → 최종 마스터: 11.26·11.27 칸 바뀐 내용 상세 + 11-28 아침 기록 중 최종에서 못 찾은 블록(읽기만). |  |
| output/_분석_261129_output49/scripts/fix_account_durations.py | 18 | 0 | 0 | 실행 로그의 '== 계정 watch ==' 머리 줄 → 계정별 걸린 시간·로그인 결과. |  |
| output/_분석_261129_output49/scripts/fix_ad_resolved.py | 12 | 0 | 0 |  |  |
| output/_분석_261129_output49/scripts/fix_blank_block.py | 25 | 0 | 0 | 마스터 휴라엘·명진상사 시트: 블록(머리 줄)별 상품명·옵션칸·행번호 + 11.24~11.28 판매량/노출량 값. 같은 상품명 블록 여럿인지. |  |
| output/_분석_261129_output49/scripts/fix_evidence_errors.py | 16 | 0 | 0 | 증빙 오류 로그 → 블록별 계정·단계·코드 줄·locator·가림 요소 표. |  |
| output/_분석_261129_output49/scripts/fix_evidence_steps.py | 25 | 0 | 0 | 처리기록 전부 → 증빙 단계별 결과(계정×단계×날짜) · 성공 계정 · 늘 실패 계정. |  |
| output/_분석_261129_output49/scripts/fix_evidence_sum.py | 10 | 0 | 0 |  |  |
| output/_분석_261129_output49/scripts/fix_review_dump.py | 45 | 0 | 0 | 휴라엘 리뷰 이벤트 리포트 전체 덤프 + 다른 리뷰 이벤트 리포트 자료 줄 수 + 지급 내역 리뷰 차감 칸. | dump(p) |
| output/_분석_261129_output49/scripts/fix_review_repro.py | 24 | 0 | 2 | 재현: 저장소 settlement_files 로 휴라엘 리뷰 이벤트 리포트 읽기(사본·저장소 수정 없음). |  |
| output/_분석_261129_output49/scripts/fix_sales_jan.py | 21 | 0 | 0 | 증빙 판매분석 월별 폴더: 계정별 받은 달 수·1월 파일 줄 수 + 정산 파일의 가장 이른 정산일(1월 활동 여부 추정). |  |
| output/_분석_261129_output49/scripts/fix_warn_classify.py | 23 | 0 | 0 | 로그의 ⚠·❌·✖·'확인 필요'·Traceback 줄 전수 → 모양(계정·숫자·날짜 지움)별 건수·첫 예시(파일:줄). | norm(s) |
| output/_분석_261129_output49/scripts/settle_eta49.py | 29 | 0 | 0 | 진행율·예상 시각 계산(읽기만 · 숫자는 settle_prog49_result 의 머리 줄 시각). 사용: py -3.12 -I -X utf8 settle_eta49.py <zip_목록.csv> <출력> | P(*a) |
| output/_분석_261129_output49/scripts/settle_ev49.py | 50 | 0 | 0 | 증빙 받기 순서·결과(읽기만 · settle_prog48 방식). 사용: py -3.12 -I -X utf8 settle_ev49.py <정산\로그> <zip_목록.csv> <출력> | heads(run); last_time(run); results(run) |
| output/_분석_261129_output49/scripts/settle_heads49.py | 14 | 0 | 0 | 정산 실행 로그 머리·꼬리(읽기만). 사용: py -3.12 -I -X utf8 settle_heads49.py <정산\로그> <출력파일> |  |
| output/_분석_261129_output49/scripts/settle_login49.py | 33 | 0 | 0 | 회차 첫 바퀴 로그인 막힘 비교(여러 회차 · 읽기만). 사용: py -3.12 -I -X utf8 settle_login49.py <정산\로그> <출력> <실행ID...> | kind(s) |
| output/_분석_261129_output49/scripts/settle_now49.py | 43 | 0 | 0 | 지금 실행(261127_140623) 처리기록·오류 로그 집계(읽기만). 사용: py -3.12 -I -X utf8 settle_now48.py <정산\로그> <출력> | last_exc(b) |
| output/_분석_261129_output49/scripts/settle_prog49.py | 33 | 0 | 0 | 회차 첫 바퀴 진행율(읽기만). 사용: py -3.12 -I -X utf8 settle_prog49.py <정산\로그> <출력> | heads(run); last_time(run) |
| output/_분석_261129_output49/scripts/settle_vat49.py | 21 | 0 | 0 | 윙부가세상세 요청·받기 이력(처리기록_누적 · 읽기만). 사용: py -3.12 -I -X utf8 settle_vat49.py <누적.csv> <출력> |  |
| output/_분석_261130_output50/scripts/amt_ads.py | 100 | 0 | 0 | 검산 실패 광고 6건 — 계정별 광고 청구(광고정산 json summary) ↔ 쿠팡 지급 줄 광고 공제(로켓그로스 달 표시 · 윙 차감 사유) 달별·누적 대조(읽기만). | num(v); name_of(aid); bills(name); main() |
| output/_분석_261130_output50/scripts/amt_ads_days.py | 71 | 0 | 0 | 윙 광고 차감 줄 ↔ 광고 청구 일별(items) 합 대조 — 윙 줄 1개가 어느 날짜 광고를 뺐는지(원 단위) 찾기(읽기만). | num(v); name_of(aid); daily(name); rng(a, b); main() |
| output/_분석_261130_output50/scripts/amt_ads_wingvid.py | 48 | 0 | 2 | gyi0101 2026-10 윙 광고 청구 111원(nonRod)이 관리 상품 광고인지 — 광고 보고서(매출성장광고) 옵션별 광고비 중 윙 옵션(구분 NORMAL)의 관리 여부. | opts_of(aid, ym); main() |
| output/_분석_261130_output50/scripts/amt_extract.py | 47 | 0 | 0 | 검산 실패 16건 — 11-30 배치 결과 json(위탁자정산서)에서 실패 검사·관련 줄·판단 문장을 그대로 꺼냄(읽기만). | main() |
| output/_분석_261130_output50/scripts/amt_milk_all.py | 32 | 0 | 2 | 밀크런 파일(2025 포함 모든 달) 합·줄 수 ↔ 지급 줄 밀크런 공제 전부(정산일 순) — tellace83 · gyi0101 · gorocket23 · woolins · wellbing1107(읽기만). | main() |
| output/_분석_261130_output50/scripts/amt_milk_cfs.py | 54 | 0 | 2 | 검산 실패 밀크런 8 · 물류비 2 — 로켓그로스 지급 줄 원문(밀크런 공제·달 표시·물류비 칸·미납 상세·이월) + 밀크런 파일 달별 합(저장소 milk_totals 읽기만). | num(v); main() |
| output/_분석_261130_output50/scripts/amt_recalc.py | 82 | 0 | 7 | 검산 실패 계정 — 사본 자료로 저장소 코드(master be8f06f)를 오프라인 import 해 위탁자정산서를 다시 계산(재현) + 광고 '지급일 미정' 판단(_waiting) 근거 기록. | main() |
| output/_분석_261130_output50/scripts/amt_ship_part.py | 33 | 1 | 3 | 배송비 경고 7계정 — 옛 위탁정산서 '배송비 정산금액 집계 ≠ 정산 원본 배송비 줄 합'의 두 값과 차이를 달별로(읽기만 · 저장소 코드 오프라인 import). | run(ctx, out_path) |
| output/_분석_261130_output50/scripts/app_an50.py | 50 | 0 | 0 |  | ts(l) |
| output/_분석_261130_output50/scripts/app_login50.py | 60 | 0 | 0 | 앱 로그의 로그인 시도별 결과(읽기만 · 비밀번호 값은 로그에 없음 · 값 출력 없음). | classify(block) |
| output/_분석_261130_output50/scripts/app_login_timeline50.py | 31 | 0 | 0 | 비밀번호 거부·24시간 규칙·Akamai·2차 인증 줄의 시각표(앱+정산 로그, 읽기만 · 값 출력 없음). |  |
| output/_분석_261130_output50/scripts/app_reject_count50.py | 26 | 0 | 0 | 앱 5계정(bws247·aehee5505·bux1004·oopean·메고지고)의 쿠팡 거부(실제 입력 후 거부) 날짜별 수 — 전체 앱·정산 로그(읽기만). | acc_of(s) |
| output/_분석_261130_output50/scripts/app_run50.py | 29 | 0 | 0 | output50 앱 로그 회차 점검(읽기만): 구글시트 시작/완료, 15분 넘는 끊김, 재부팅 복구, 순위요약, 계약자 현황, 재고 역기록, 아침 보충 요약. |  |
| output/_분석_261130_output50/scripts/app_warn50.py | 41 | 0 | 0 | ⚠·❌ 줄 종류를 오늘(11-27)과 어제(11-26) 앱 로그에서 비교(읽기만). | kinds(path) |
| output/_분석_261130_output50/scripts/app_xl50.py | 201 | 0 | 0 | output50 엑셀 점검(output49 app_xl.py 복사 · 날짜·파일만 바꿈)(읽기만 · output48 xl48.py·diff48.py 의 parse 를 그대로 쓰고 날짜·파일만 바꿈). | parse(path); empty(x); num(x); zero_blocks(R, d); report(label, path, detail); check(rec_path, R, label); changes(A, B, la, lb) |
| output/_분석_261130_output50/scripts/app_xl50_jeju.py | 19 | 0 | 1 | 제주영숙이네 감귤 11.29 판매>0·노출 0 블록 확인(읽기만): 마스터 블록 값 11.21~11.29 + 아침 보충 기록의 그 계정 줄 + 그 상품 순위 칸. |  |
| output/_분석_261130_output50/scripts/app_xl50_neg.py | 21 | 0 | 1 | 마스터 판매량·노출·방문 음수 칸 · 노출<방문 칸 수(11.21~11.29, 읽기만). 사용: python -X utf8 -I app_xl50_neg.py <output 폴더> |  |
| output/_분석_261130_output50/scripts/app_xl50_parse.py | 58 | 2 | 0 | app_xl50.py 의 parse() 를 그대로 떼어 둔 모듈(읽기만). | parse(path); empty(x); num(x) |
| output/_분석_261130_output50/scripts/seldoc_amounts.py | 60 | 0 | 0 | 못 만든 셀독 정산서 25건의 금액 규모 (읽기만) — 위탁정산서(계정) 결과 · 막은 상품별 금액 · 계약 목표. |  |
| output/_분석_261130_output50/scripts/seldoc_build.py | 114 | 0 | 0 | (가) AI 판정 후보(아래 J = Claude 판정 · 근거 원문은 추출 결과에서 옮김) → 보완_셀독_판정후보.csv · 집계 seldoc_build_result.json. | months(start, end) |
| output/_분석_261130_output50/scripts/seldoc_dbsearch.py | 18 | 0 | 0 | 계약 DB v6 전 시트에서 계약자(니코에이블·한상현·명진상사·장대익)와 품목어(구강·유산균·보온·냉팩·찜질) 검색 (읽기만). |  |
| output/_분석_261130_output50/scripts/seldoc_dbsearch2.py | 18 | 0 | 0 | 계약 DB v6 '계약 통합'·'품목' 시트에서 (나) 상품 품목어 검색 — 다른 계약자 계약에 있는지 (읽기만). |  |
| output/_분석_261130_output50/scripts/seldoc_expose.py | 53 | 0 | 0 | 판정 없음 13개 — 같은 노출ID(쿠팡 상품 페이지)·같은 판매분석명을 가진 다른 등록상품과 그 판정표 값 (읽기만). |  |
| output/_분석_261130_output50/scripts/seldoc_extract.py | 147 | 0 | 1 | 셀독 정산서 '못 만듦' 25건 — 근거 추출(읽기만 · 판정은 AI). | raw(p) |
| output/_분석_261130_output50/scripts/seldoc_lookup.py | 52 | 0 | 0 | 대상 상품의 VID → 상품정보_일별(11-30)·_상품ID_전체(VID→노출ID)·판매분석 등록상품ID 대조 (읽기만). |  |
| output/_분석_261130_output50/scripts/settle_bi50.py | 28 | 0 | 0 | 증빙 판매분석 월별: 계정별 공지 닫음 수·덮개 실패 수·결과(읽기만). 사용: python -I -X utf8 settle_bi50.py <정산\로그> <출력> <실행ID...> |  |
| output/_분석_261130_output50/scripts/settle_eta50.py | 27 | 0 | 0 | 회차 구간 길이·진행율(읽기만 · 시각은 각 실행 로그 머리/끝 줄 원문). 사용: python -I -X utf8 settle_eta50.py <출력> |  |
| output/_분석_261130_output50/scripts/settle_ev50.py | 73 | 0 | 0 | 증빙 받기 순서·결과·단계별 실패 종류(읽기만 · settle_ev49 방식). 사용: python -I -X utf8 settle_ev50.py <정산\로그> <zip_목록.csv> <출력> | lines(run); heads(L); last_time(L); kind(msg) |
| output/_분석_261130_output50/scripts/settle_heads50.py | 14 | 0 | 0 | 정산 실행 로그 머리·꼬리(읽기만). 사용: python -X utf8 settle_heads50.py <정산\로그> <출력파일> |  |
| output/_분석_261130_output50/scripts/settle_login50.py | 33 | 0 | 0 | 회차 첫 바퀴 로그인 막힘 비교(여러 회차 · 읽기만). 사용: python -I -X utf8 settle_login50.py <정산\로그> <출력> <실행ID...> | kind(s) |
| output/_분석_261130_output50/scripts/settle_now50.py | 44 | 0 | 0 | 지금 실행(261127_140623) 처리기록·오류 로그 집계(읽기만). 사용: python -I -X utf8 settle_now50.py <정산\로그> <출력> | last_exc(b) |
| output/_분석_261130_output50/scripts/settle_prog50.py | 33 | 0 | 0 | 회차 첫 바퀴 진행율(읽기만). 사용: python -I -X utf8 settle_prog50.py <정산\로그> <출력> | heads(run); last_time(run) |
| output/_분석_261130_output50/scripts/settle_vat50.py | 21 | 0 | 0 | 윙부가세상세 요청·받기 이력(처리기록_누적 · 읽기만). 사용: python -I -X utf8 settle_vat50.py <누적.csv> <출력> |  |
| output/_분석_261130_output50/scripts/T201/t201_base.py | 86 | 0 | 6 | T-201 재현 기반 — 사본(output50) 자료로 저장소(worktree) 코드를 오프라인 import → 계정 전부 account_source 를 pickle 로 저장 + 모든 계정×달 정산 결과 기록. | load_sources(); run(srcs) |
| output/_분석_261130_output50/scripts/T201/t201_diff.py | 37 | 0 | 0 | res_base.json ↔ res_new.json 비교 — 정산금액·5~8 줄 변화, 검산 실패 전후. 인자: 폴더 · 새 태그(기본 new). |  |
| output/_분석_261130_output50/scripts/T201/t201_peek.py | 25 | 0 | 4 | pickle 원천으로 몇 계정×달만 새 코드로 계산해 검산 줄·판단(밀크런·광고·물류비) 출력. 인자: 폴더 · 계정:달 … |  |
| output/_분석_261130_output50/scripts/T201/t201_seldoc_g.py | 17 | 0 | 0 | 상품군 정산서 파일들 → 계약별 G 최종 지급액('정산서' 시트 'G 최종 지급액' 줄의 세 번째 숫자 = 합). 인자: 폴더들. | g_of(p) |
| output/_분석_261130_output50/T201_셀독_2회판독/s1_수집.py | 79 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_2회판독/s2_계약DB.py | 24 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_2회판독/s3_판정.py | 81 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/대장/t201_ledger_extract.py | 40 | 0 | 0 | 관리대장(사본 현재 + 백업 마지막) → 두 계정 줄의 필요한 칸만 CSV. 1행·비밀번호 칸은 읽지도 쓰지도 않음(머리글 2행의 칸 이름으로 고른 칸만 값 읽음). |  |
| output/_분석_261130_output50/T201_셀독_이력추적/대장/t201_nico_diag.py | 42 | 0 | 6 | nicoable 상품군 합 ≠ 계정 G 원인 — 계정 계산과 묶음(계약 2 + 미배정 + 제외) 계산의 settle_m·공제 항목(Dm)별 합 비교. 사본 읽기만. | show(name, a) |
| output/_분석_261130_output50/T201_셀독_이력추적/판독A/a01_판정표_두계정.py | 14 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독A/a02_판정표_요약.py | 15 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독A/a03_계약DB_구조.py | 12 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독A/a04_계약_두계정.py | 22 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독A/a05_계약DB_모델검색.py | 11 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독A/a06_사본구조.py | 11 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독A/a07_사본_상품블록_타임라인.py | 37 | 0 | 0 |  | scan(f) |
| output/_분석_261130_output50/T201_셀독_이력추적/판독A/a08_타임라인요약.py | 15 | 0 | 0 |  | dt(f) |
| output/_분석_261130_output50/T201_셀독_이력추적/판독A/a09_상품정보_대상.py | 18 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독A/a10_판매분석_대상.py | 21 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독A/a11_판독A_작성.py | 62 | 0 | 0 |  | q(rn); d(s); pair(rn) |
| output/_분석_261130_output50/T201_셀독_이력추적/판독B/s10_created.py | 20 | 0 | 0 |  | walk(o, hits) |
| output/_분석_261130_output50/T201_셀독_이력추적/판독B/s12_vids.py | 16 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독B/s13_itemsearch.py | 19 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독B/s14_final.py | 98 | 0 | 0 |  | hrow(r); q(r) |
| output/_분석_261130_output50/T201_셀독_이력추적/판독B/s1_db_scan.py | 14 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독B/s2_json.py | 30 | 0 | 0 |  | walk(o, path) |
| output/_분석_261130_output50/T201_셀독_이력추적/판독B/s3_prod.py | 8 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독B/s4_contracts.py | 22 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독B/s5_peek.py | 12 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독B/s6_timeline.py | 35 | 0 | 0 |  | one(f) |
| output/_분석_261130_output50/T201_셀독_이력추적/판독B/s7_summary.py | 22 | 0 | 0 |  | key(f) |
| output/_분석_261130_output50/T201_셀독_이력추적/판독B/s8_info.py | 13 | 0 | 0 |  |  |
| output/_분석_261130_output50/T201_셀독_이력추적/판독B/s9_targets.py | 31 | 0 | 0 |  | walk(o, hits, ctx) |
| output/_분석_261201_output51/scripts/app_an51.py | 50 | 0 | 0 |  | ts(l) |
| output/_분석_261201_output51/scripts/app_login51.py | 60 | 0 | 0 | 앱 로그의 로그인 시도별 결과(읽기만 · 비밀번호 값은 로그에 없음 · 값 출력 없음). | classify(block) |
| output/_분석_261201_output51/scripts/app_login_timeline51.py | 30 | 0 | 0 | 비밀번호 거부·24시간 규칙·Akamai·2차 인증 줄의 시각표(앱+정산 로그, 읽기만 · 값 출력 없음). |  |
| output/_분석_261201_output51/scripts/app_reject_count51.py | 26 | 0 | 0 | 앱 5계정(bws247·aehee5505·bux1004·oopean·메고지고)의 쿠팡 거부(실제 입력 후 거부) 날짜별 수 — 전체 앱·정산 로그(읽기만). | acc_of(s) |
| output/_분석_261201_output51/scripts/app_run51.py | 29 | 0 | 0 | output50 앱 로그 회차 점검(읽기만): 구글시트 시작/완료, 15분 넘는 끊김, 재부팅 복구, 순위요약, 계약자 현황, 재고 역기록, 아침 보충 요약. |  |
| output/_분석_261201_output51/scripts/app_sales51.py | 99 | 0 | 0 | output51: 판매분석_일별(계정 폴더 × 달 파일)·판매분석_기간 의 11월(11-01~11-30) 계정별 완결성 점검(읽기만). | load(aid); src(ts, day); rng(days) |
| output/_분석_261201_output51/scripts/app_sales51_week.py | 37 | 0 | 0 | output51: 판매분석_기간 주(W:)·달(M:2026-11) 합계 vs 판매분석_일별 날짜 합 — 어긋난 기간 찾기(읽기만). | load(aid) |
| output/_분석_261201_output51/scripts/app_warn51.py | 41 | 0 | 0 | ⚠·❌ 줄 종류를 오늘(11-27)과 어제(11-26) 앱 로그에서 비교(읽기만). | kinds(path) |
| output/_분석_261201_output51/scripts/app_xl51.py | 201 | 0 | 0 | output51 엑셀 점검(output50 app_xl50.py 복사 · 날짜·파일만 바꿈)(읽기만 · output48 xl48.py·diff48.py 의 parse 를 그대로 쓰고 날짜·파일만 바꿈). | parse(path); empty(x); num(x); zero_blocks(R, d); report(label, path, detail); check(rec_path, R, label); changes(A, B, la, lb) |
| output/_분석_261201_output51/scripts/app_xl51_jeju.py | 19 | 0 | 0 | 제주영숙이네 감귤 11.29 판매>0·노출 0 블록 확인(읽기만): 마스터 블록 값 11.21~11.29 + 아침 보충 기록의 그 계정 줄 + 그 상품 순위 칸. |  |
| output/_분석_261201_output51/scripts/app_xl51_neg.py | 21 | 0 | 1 | 마스터 판매량·노출·방문 음수 칸 · 노출<방문 칸 수(11.22~11.30, 읽기만). 사용: python -X utf8 -I app_xl51_neg.py <output 폴더> |  |
| output/_분석_261201_output51/scripts/app_xl51_nov.py | 26 | 0 | 1 | output51: 최종 마스터 11월(11.01~11.30) 판매량 칸 — 날별 블록 수·빈 칸 시트별(읽기만). |  |
| output/_분석_261201_output51/scripts/app_xl51_parse.py | 58 | 3 | 0 | app_xl51.py(=app_xl50.py) 의 parse() 를 그대로 떼어 둔 모듈(읽기만). | parse(path); empty(x); num(x) |
| output/_분석_261201_output51/scripts/app_xl51_rank.py | 21 | 0 | 1 | output51: 최종 마스터 노출 순위 칸 값 분포(11.29·11.30) — 숫자 등수 / 'N위밖' / 기타(읽기만). |  |
| output/_분석_261201_output51/scripts/settle_eta51.py | 35 | 0 | 0 | 12-01 회차 진행율·남은 단계 예상(읽기만 · 시각은 로그 원문 · 예상은 11-30 길이 기준 [추정]). 사용: python -I -X utf8 settle_eta51.py <출력> |  |
| output/_분석_261201_output51/scripts/settle_fc51.py | 26 | 0 | 0 | 11-30 수집 정산 예정(정산일 12-01) ↔ 12-01 쿠팡지급내역(실지급) 금액 대조(읽기만). 사용: python -I -X utf8 settle_fc51.py <정산 폴더> <출력> |  |
| output/_분석_261201_output51/scripts/settle_login51.py | 33 | 0 | 0 | 회차 첫 바퀴 로그인 막힘 비교(여러 회차 · 읽기만). 사용: python -I -X utf8 settle_login50.py <정산\로그> <출력> <실행ID...> | kind(s) |
| output/_분석_261201_output51/scripts/settle_now51.py | 44 | 0 | 0 | 지금 실행(261127_140623) 처리기록·오류 로그 집계(읽기만). 사용: python -I -X utf8 settle_now50.py <정산\로그> <출력> | last_exc(b) |
| output/_분석_261201_output51/scripts/settle_prog51.py | 89 | 0 | 0 | 12-01 vs 11-30 정기 바퀴 계정별 소요 비교(읽기만). 사용: python -I -X utf8 settle_prog51.py <정산\로그> <출력> | parse(run); segs(L, H, last); short(a); first_round(S) |
| output/_분석_261201_output51/scripts/settle_pwtry51.py | 16 | 0 | 0 | 비밀번호 실제 입력 뒤 '로그인 거부' 시각을 계정별로(11-26~12-01 실행 로그 · 읽기만 · 비밀번호 값은 로그에 없음). 사용: python -I -X utf8 settle_pwtry51.py <정산\로그> <출력> |  |
| output/_분석_261201_output51/scripts/settle_q51.py | 52 | 0 | 0 | 조회 줄(계정×채널×기간)의 정산 일정·비용 리포트 건수 11-30 vs 12-01 비교(읽기만 · 정기 바퀴 첫 등장만). 사용: python -I -X utf8 settle_q51.py <정산\로그> <출력> <A> <B> | load(run) |
| output/_분석_261201_output51/scripts/settle_req51.py | 18 | 0 | 0 | _요청기록.json 에서 정산일 2026-12-01 줄(계정·채널·종류·상태) — 읽기만. 사용: python -I -X utf8 settle_req51.py <정산 폴더> <출력> |  |
| output/_분석_261201_output51/scripts/settle_rows51.py | 9 | 0 | 0 | 처리기록에서 조회 정상 이외의 줄 전부(읽기만). 사용: python -I -X utf8 settle_rows51.py <csv> <출력> |  |
| output/_분석_261201_T197_2회판독/스크립트/check_live_table.py | 12 | 0 | 0 | 읽기만: 지금 판정표(output\정산서\입력_셀독\셀독_계약상품군_판정.json)의 54개 판정·문서ID 가 2회 판독과 같은지 → 출력만 |  |
| output/_분석_261201_T197_2회판독/스크립트/compare.py | 19 | 0 | 0 | 1회(판정_근거표.csv) ↔ 2회(판정_2회.csv) 대조 — 키 = (계정, 등록상품ID) · 비교 = 판정·문서ID · 확신도는 참고 → ../대조_결과.csv |  |
| output/_분석_261201_T197_2회판독/스크립트/extract.py | 187 | 0 | 9 | T-179 셀독 상품군 판정 후보 — 근거 추출(읽기만 · 판정은 AI). 실행2(D427_261126_090845) 자료 그대로. |  |
| output/_분석_261201_T197_2회판독/스크립트/old_ledger.py | 25 | 0 | 0 | 옛 PC 대장(26.05.29 셀독관리대장 (1).xlsx) — 7계정 줄의 지정 칸만(비밀번호·연락처 칸 읽지 않음) → ../옛대장_7계정.txt |  |
| output/_분석_261201_T197_2회판독/스크립트/vid_names.py | 19 | 0 | 0 | 이름 없는 막힌 상품(노출상품ID) VID → 판매분석 일별 저장의 상품명·옵션·등록상품ID (읽기만) |  |
| output/_분석_261201_T197_2회판독/스크립트/write_judgment.py | 76 | 0 | 0 | 2회 판독 결과(AI 판정 · Claude 2026-12-01 · 1회 결과 보기 전) → ../판정_2회.csv  — 양식 v1 고정. | put(aid, pids, verdict, doc, conf, kind, why, where) |
| output/_분석_261202_output52/scripts/settle_ev52.py | 25 | 0 | 0 | 12-02 증빙 실행 계정별 상태(읽기만). 사용: python -I -X utf8 settle_ev52.py <정산\로그> <RUN> <출력> |  |
| output/_분석_261202_output52/scripts/settle_now52.py | 44 | 0 | 0 | 지금 실행(261127_140623) 처리기록·오류 로그 집계(읽기만). 사용: python -I -X utf8 settle_now50.py <정산\로그> <출력> | last_exc(b) |
| output/_분석_261204_output54/scripts/settle_ev54.py | 25 | 0 | 0 | 12-02 증빙 실행 계정별 상태(읽기만). 사용: python -I -X utf8 settle_ev52.py <정산\로그> <RUN> <출력> |  |
| output/_분석_261204_output54/scripts/settle_now54.py | 44 | 0 | 0 | 지금 실행(261127_140623) 처리기록·오류 로그 집계(읽기만). 사용: python -I -X utf8 settle_now50.py <정산\로그> <출력> | last_exc(b) |
| output/_분석_261207_output55/scripts/ev_cum55.py | 27 | 0 | 0 | 12월 증빙 누계(읽기만). 증빙/정상 = 계정 증빙 완료. 사용: python -I -X utf8 ev_cum55.py <정산\로그> <출력> |  |
| output/_분석_261207_output55/scripts/peek_wing.py | 7 | 0 | 0 |  |  |
| output/_분석_261207_output55/scripts/settle_ev54.py | 25 | 0 | 0 | 12-02 증빙 실행 계정별 상태(읽기만). 사용: python -I -X utf8 settle_ev52.py <정산\로그> <RUN> <출력> |  |
| output/_분석_261207_output55/scripts/settle_now54.py | 44 | 0 | 0 | 지금 실행(261127_140623) 처리기록·오류 로그 집계(읽기만). 사용: python -I -X utf8 settle_now50.py <정산\로그> <출력> | last_exc(b) |
| output/_분석_261208_output56/scripts/ev_cum55.py | 27 | 0 | 0 | 12월 증빙 누계(읽기만). 증빙/정상 = 계정 증빙 완료. 사용: python -I -X utf8 ev_cum55.py <정산\로그> <출력> |  |
| output/_분석_261208_output56/scripts/settle_now54.py | 44 | 0 | 0 | 지금 실행(261127_140623) 처리기록·오류 로그 집계(읽기만). 사용: python -I -X utf8 settle_now50.py <정산\로그> <출력> | last_exc(b) |
| output/_분석_261210_output57/scripts/ev_cum55.py | 27 | 0 | 0 | 12월 증빙 누계(읽기만). 증빙/정상 = 계정 증빙 완료. 사용: python -I -X utf8 ev_cum55.py <정산\로그> <출력> |  |
| output/_분석_261210_output57/scripts/settle_now54.py | 44 | 0 | 0 | 지금 실행(261127_140623) 처리기록·오류 로그 집계(읽기만). 사용: python -I -X utf8 settle_now50.py <정산\로그> <출력> | last_exc(b) |
| output/_분석_261214_output58/scripts/ev_cum55.py | 27 | 0 | 0 | 12월 증빙 누계(읽기만). 증빙/정상 = 계정 증빙 완료. 사용: python -I -X utf8 ev_cum55.py <정산\로그> <출력> |  |
| output/_분석_261214_output58/scripts/ev_cum58.py | 16 | 0 | 0 | 12월 증빙 누계(처리기록_누적.csv · 읽기만). 사용: python -I -X utf8 ev_cum58.py <누적csv> <출력> |  |
| output/_분석_261214_output58/scripts/extract58.py | 10 | 0 | 0 |  |  |
| output/_분석_261214_output58/scripts/list58.py | 14 | 0 | 0 |  |  |
| output/_분석_261214_output58/scripts/login58.py | 25 | 0 | 0 | 정산 로그인 결과(읽기만). 사용: python -I -X utf8 login58.py <정산\로그> <출력> |  |
| output/_분석_T26_RG판정/전수_판정_스크립트.py | 57 | 0 | 3 | T-26 전수(수정 후): 계정별 현행 판정(원문만) vs 새 판정(원문→요청기록→재고현황) · 월자료 RG 받은 달 · 근거. |  |
| output/_샘플_261115_위탁자정산서/_scripts/s01_extract.py | 128 | 0 | 8 | 1단계 — 기존 위탁정산서 계산 코드(import 만 · 수정 없음)로 3계정을 같은 입력·인자로 다시 계산하고, 한 달 정산서에 필요한 중간값을 pkl 로 저장. | file_rows(files); extract(ctx, acct); plain(x); main() |
| output/_샘플_261115_위탁자정산서/_scripts/s02_explore.py | 51 | 0 | 0 | 탐색용 — 9월 자료 개요(파일로 출력). |  |
| output/_샘플_261115_위탁자정산서/_scripts/s03_compute.py | 1061 | 0 | 4 | 2단계 — 한 달(판매 달 = 쿠팡 정산 주기 달) 위탁자 정산서 숫자 계산 → data_<계정>_<YYYYMM>.json. | jl(v); kst_month(iso); cum_round(xs, target); pct(x); month_end(m); class Month[managed, is_m, vid_pid, managed_vid, lines …]; old_compare(aid, out); main() |
| output/_샘플_261115_위탁자정산서/_sheet/export_pdf.py | 17 | 0 | 1 | 구글시트 탭 → A4 PDF (서비스계정 토큰 · 확인용). 사용: export_pdf.py <시트ID> <gid> <출력.pdf> |  |
| output/_샘플_261115_위탁자정산서/_sheet/render_gsheet.py | 692 | 0 | 1 | 위탁자 정산서 3차 형식(정산서_시각샘플_261115.html) → 구글시트 그리기 (샘플용 · 저장소 밖). | col(x); tf(size, bold, color); cell(value, size, bold, color, bg, align, fmt, runs, wrap, valign, pad); amt(v, signed, size, bold, bg, color); class Page[row, spacer, height]; pending(d); head(pg, title, sub, who); h2(pg, title, small, x1) 외 18 |
| output/_샘플_261115_위탁자정산서/_백업/T41_재계산전_261115/_scripts/s01_extract.py | 128 | 0 | 8 | 1단계 — 기존 위탁정산서 계산 코드(import 만 · 수정 없음)로 3계정을 같은 입력·인자로 다시 계산하고, 한 달 정산서에 필요한 중간값을 pkl 로 저장. | file_rows(files); extract(ctx, acct); plain(x); main() |
| output/_샘플_261115_위탁자정산서/_백업/T41_재계산전_261115/_scripts/s02_explore.py | 51 | 0 | 0 | 탐색용 — 9월 자료 개요(파일로 출력). |  |
| output/_샘플_261115_위탁자정산서/_백업/T41_재계산전_261115/_scripts/s03_compute.py | 769 | 0 | 4 | 2단계 — 한 달(판매 달 = 쿠팡 정산 주기 달) 위탁자 정산서 숫자 계산 → data_<계정>.json. | jl(v); kst_month(iso); cum_round(xs, target); class Month[managed, vid_pid, managed_vid, lines, sales …]; old_compare(aid, out); main() |
| output/_샘플_261115_위탁자정산서/_백업/T41_재계산전_261115/_scripts/s03_compute_통제세션혼합본_1720.py | 884 | 0 | 4 | 2단계 — 한 달(판매 달 = 쿠팡 정산 주기 달) 위탁자 정산서 숫자 계산 → data_<계정>.json. | jl(v); kst_month(iso); cum_round(xs, target); class Month[managed, vid_pid, managed_vid, lines, sales …]; old_compare(aid, out); main() |
| output/_샘플_261115_위탁자정산서/_백업/T41_재계산전_261115/_sheet/export_pdf.py | 17 | 0 | 1 | 구글시트 탭 → A4 PDF (서비스계정 토큰 · 확인용). 사용: export_pdf.py <시트ID> <gid> <출력.pdf> |  |
| output/_샘플_261115_위탁자정산서/_백업/T41_재계산전_261115/_sheet/render_gsheet.py | 551 | 0 | 1 | 위탁자 정산서 3차 형식(정산서_시각샘플_261115.html) → 구글시트 그리기 (샘플용 · 저장소 밖). | col(x); tf(size, bold, color); cell(value, size, bold, color, bg, align, fmt, runs, wrap, valign, pad); amt(v, signed, size, bold, bg, color); class Page[row, spacer]; head(pg, title, sub, who); h2(pg, title, small, x1); th_row(pg, cols, h) 외 13 |
| output/_샘플_261115_위탁자정산서/_백업/명칭변경전_261115/render_gsheet.py | 689 | 0 | 1 | 위탁자 정산서 3차 형식(정산서_시각샘플_261115.html) → 구글시트 그리기 (샘플용 · 저장소 밖). | col(x); tf(size, bold, color); cell(value, size, bold, color, bg, align, fmt, runs, wrap, valign, pad); amt(v, signed, size, bold, bg, color); class Page[row, spacer, height]; pending(d); head(pg, title, sub, who); h2(pg, title, small, x1) 외 18 |
| output/_샘플_261115_위탁자정산서/_백업/명칭변경전_261115/s03_compute.py | 1061 | 0 | 4 | 2단계 — 한 달(판매 달 = 쿠팡 정산 주기 달) 위탁자 정산서 숫자 계산 → data_<계정>_<YYYYMM>.json. | jl(v); kst_month(iso); cum_round(xs, target); pct(x); month_end(m); class Month[managed, is_m, vid_pid, managed_vid, lines …]; old_compare(aid, out); main() |
| output/_샘플_261115_위탁자정산서/_백업/문구변경2전_261116/render_gsheet.py | 689 | 0 | 1 | 위탁자 정산서 3차 형식(정산서_시각샘플_261115.html) → 구글시트 그리기 (샘플용 · 저장소 밖). | col(x); tf(size, bold, color); cell(value, size, bold, color, bg, align, fmt, runs, wrap, valign, pad); amt(v, signed, size, bold, bg, color); class Page[row, spacer, height]; pending(d); head(pg, title, sub, who); h2(pg, title, small, x1) 외 18 |
| output/_샘플_261115_위탁자정산서/_백업/문구변경전_261116/render_gsheet.py | 689 | 0 | 1 | 위탁자 정산서 3차 형식(정산서_시각샘플_261115.html) → 구글시트 그리기 (샘플용 · 저장소 밖). | col(x); tf(size, bold, color); cell(value, size, bold, color, bg, align, fmt, runs, wrap, valign, pad); amt(v, signed, size, bold, bg, color); class Page[row, spacer, height]; pending(d); head(pg, title, sub, who); h2(pg, title, small, x1) 외 18 |
| output/_샘플_261115_위탁자정산서/_백업/표시변경전_261116/render_gsheet.py | 689 | 0 | 1 | 위탁자 정산서 3차 형식(정산서_시각샘플_261115.html) → 구글시트 그리기 (샘플용 · 저장소 밖). | col(x); tf(size, bold, color); cell(value, size, bold, color, bg, align, fmt, runs, wrap, valign, pad); amt(v, signed, size, bold, bg, color); class Page[row, spacer, height]; pending(d); head(pg, title, sub, who); h2(pg, title, small, x1) 외 18 |
| output/_샘플_261118_고정형식정산서/_render_fixed_sample.py | 450 | 0 | 5 | D-343 고정 형식 샘플(코드 수정 전 · 승인용) — 기존 자료 json(읽기만) → 고정 형식 Page → HTML → Chrome PDF. | amt(v, **kw); common_key(name); fixed_common(d); fixed_sep(d); fixed_flow(d); p1_cards(d, L); p1_table(d, L); p1_common_box(d) 외 13 |
| output/_설계_261119_셀독고객별시트/시안_생성.py | 370 | 0 | 0 | 셀독 계약자별 상품 현황 — 양식 시안 생성기(1단계 설계용 · 앱 코드 아님 · 읽기만). | jgz(p); pages(acc, kind); read_result(); read_account(acc); read_daily(acc, days); norm(t); cname(rep); build() 외 6 |
| output/_셀독매출현황/scripts/monthly_sales.py | 278 | 2 | 6 | 셀독 매출 현황(내부 보고용) — 월별 산출. 별건(DECISIONS·STATE·T번호와 무관 · 소유자 2026-12-01). | basis_day(stats_path); pick_src(); months_upto(y, m); ledger_accounts(owb); compute(src, basis, target); span_text(m); month_label(m); gap_text(m) 외 3 |
| output/_셀독매출현황/scripts/photo_method.py | 149 | 0 | 1 | 셀독 매출 현황 — 옛 사진 표와 같은 방식(별건 · 소유자 2026-12-01 "11월도 사진과 같은 방식으로 산출해줘"). | account_month(src, aid, ym); run(src, ym); write(res, out_dir, tag); main() |
| output/_셀독매출현황/scripts/report_month.py | 230 | 0 | 1 | 셀독 매출 현황 — 한 달 보고용 파일(별건 · 소유자 2026-12-01 "11월분은 파일로 생성해줘. 세부 내역도 추가시트에 | vid_to_pid(periods); products(store, ym, v2p, accounts); daily_totals(store, ym, accounts); ledger_products_per_account(owb); build(src, ym); write(d, path); main() |
| output/_시험_261116_장부DB/_2단계_분석/j2.py | 15 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_2단계_분석/j2b.py | 11 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_2단계_분석/j3_diffcols.py | 46 | 0 | 0 | J3: 비용 KEY 겹침 묶음마다 원천 행 전체를 다시 읽어, 같은 KEY 줄끼리 어느 칸이 다른지 센다. |  |
| output/_시험_261116_장부DB/_2단계_분석/j3_sample.py | 38 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_2단계_분석/j3_sum.py | 26 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_2단계_분석/j4_live.py | 25 | 0 | 0 | J4 #45 라이브정산 요약: 파일마다 Σ상세 amount(=수수료 VAT 별도) vs 요약 platformFee+creatorCommission · 요약 totalAmount = 수수료+VAT · 장부(product_cost) 합. |  |
| output/_시험_261116_장부DB/_2단계_분석/j4_period.py | 29 | 0 | 0 | J4 #55 판매분석 기간(M·W): 기간×옵션 판매금액·수량 = 같은 기간 일별 합인지(일별 없는 날 포함 여부 따로). |  |
| output/_시험_261116_장부DB/_2단계_분석/j4_tax.py | 16 | 0 | 0 | J4 #42 매입세금계산서: 발행내용을 서비스 종류로 묶어(숫자·상호 지움) 건수·공급가액 합 · 공급자별. |  |
| output/_시험_261116_장부DB/_2단계_분석/j4_tax2.py | 19 | 0 | 0 | J4 #42: 작은 서비스(세이버·BI·리뷰캠페인·Retail ADB)의 계산서 합계(공급가액+세액) vs 장부 계정 내역 칸 합(계정 전체 기간). |  |
| output/_시험_261116_장부DB/_2단계_분석/j4_wallet.py | 29 | 0 | 0 | J4 #25 월렛: DEPOSIT 금액 = 그 settlementGroupKeys 회차(같은 계정 RG · 정산일 = 입금일) 최종지급액 합인지. |  |
| output/_시험_261116_장부DB/_2단계_분석/j4_wallet2.py | 34 | 0 | 0 | J4 #25 월렛(원문 json 직접): DEPOSIT amount = settlementGroupKeys 회차(같은 계정 RG · 같은 지급비율) 최종지급액 합 · paymentAmount = 지급 가능액 합. |  |
| output/_시험_261116_장부DB/_2단계_분석/j4_wallet3.py | 30 | 0 | 0 | J4 #25 월렛: DEPOSIT 1건 = 같은 날(정산일) 그 settlementGroupKeys 기간 RG 회차들(비율 무관) 묶음 → amount vs Σ최종 · paymentAmount vs Σ지급가능. |  |
| output/_시험_261116_장부DB/_2단계_분석/j4_wallet4.py | 24 | 0 | 0 | J4 #25 월렛: 계정 합계 — 지급내역 받은 날짜 범위 안 DEPOSIT amount 합 vs RG 최종지급액 합(같은 날짜 범위). |  |
| output/_시험_261116_장부DB/_2단계_분석/j7_rg.py | 40 | 0 | 0 |  | ent(acc, rk) |
| output/_시험_261116_장부DB/_2단계_분석/peek.py | 7 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_2단계_분석/q.py | 10 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_2단계_분석/recheck.py | 187 | 0 | 0 | 표본 재확인(D-265 ②) — 규칙 조건 함수와 다른 방법(원천 행·독립 SQL)으로 표본 줄마다 판정이 맞는지 다시 본다. | sample(rule); rnd(acc, subj); j2(s); raw_rows(fid, sheet, want); j3(s, cycle_check); j3_03(s); j6(s); j7_01(s) 외 2 |
| output/_시험_261116_장부DB/_2단계_분석/rg80.py | 18 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_2단계_분석/rg_pay.py | 29 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_2단계_분석/rg_pay2.py | 34 | 0 | 0 |  | hu(x) |
| output/_시험_261116_장부DB/_2단계_분석/rg_pay_all.py | 21 | 0 | 0 |  | hu(x); line_pay(v, ratio) |
| output/_시험_261116_장부DB/_2단계_분석/rg_round.py | 15 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_2단계_분석/v7.py | 18 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_2단계_분석/wing_pay.py | 28 | 0 | 0 |  | hu(x) |
| output/_시험_261116_장부DB/_2단계_분석/wing_pay3.py | 28 | 0 | 0 |  | hu(x) |
| output/_시험_261116_장부DB/_4단계/cause_probe.py | 30 | 0 | 0 | 원인 표 준비 — 장부 − 현행 코드 차이(100원 이상) 계정의 달별 나눔(장부 확정 판매·정산 vs 현행 코드 달별 합계 mmon). 계정ID만. |  |
| output/_시험_261116_장부DB/_4단계/cause_table.py | 62 | 0 | 0 | 4단계 원인 표(D-235 100원 이상 · D-265 규칙 → 파이썬 적용 → 규칙 밖 = 확인 필요). 계정ID만 · 읽기만. | ship_fee_moved(k, b, c) |
| output/_시험_261116_장부DB/_4단계/compare.py | 122 | 0 | 0 | 4단계 대조 1 — 11-03 위탁정산서(읽기만) · 현행 코드 11-15(ledger_scope_export.py 결과) · 장부 DB 11-15(ledger_db.py statement 결과). | num(x); parse_1103(f); aid_of(f); g(d, k, i); db_vals(r); cur_vals(r); main() |
| output/_시험_261116_장부DB/_4단계/dump1103.py | 10 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_4단계/overlap.py | 151 | 0 | 0 | 4단계 통제 지시 2 — '자료 받기 전 기간'(R-J7-01·02) ↔ 정산서 관리 달(D-185) 겹침 표 + 다시 받을 자료 목록. | months(a, b); start_1103(txt); stats_1103(); main() |
| output/_시험_261116_장부DB/_4단계/peek1103.py | 32 | 0 | 0 | 11-03 정산서 26계정에서 2025-09~12 관련 줄만 뽑기(읽기만) → peek1103.json. 계정ID만. |  |
| output/_시험_261116_장부DB/_4단계/peek_stats1103.py | 25 | 0 | 0 | 11-03 정산집계 '상품별 월별'에서 2025-09~12 달의 계정별 합(읽기만). |  |
| output/_시험_261116_장부DB/_4단계2/probe_logi.py | 41 | 0 | 1 | 물류비 차(장부 − 현행) 줄 대조: 정산집계 R193 '로켓그로스 비용 상품별'(현행 코드 출처) ↔ 장부 product_cost 관리 몫(달×종류). 읽기만. |  |
| output/_시험_261116_장부DB/_4단계2/probe_pid.py | 28 | 0 | 0 | 등록상품 단위 관리(D-116 ①: 관리 VID 있는 등록상품 = 상품 전체 관리) 가설 확인 — 장부 옵션 단위 관리와의 판매·정산 차. 읽기만. |  |
| output/_시험_261116_장부DB/_4단계2/probe_ship.py | 32 | 0 | 0 | R-C3 조사: 상품 줄 없는 배송비 주문 → 반품 조회(account_entry '반품 조회 옵션') 연결 여부 · 관리 여부. 읽기만. |  |
| output/_시험_261116_장부DB/_4단계2/probe_wb.py | 17 | 0 | 0 | wellbing1107 2025-11~2026-01 장부 관리 밖 옵션 판매(달별) — 현행 코드 차(−420,000·−631,000·−255,000)와 같은 묶음 찾기. 읽기만. |  |
| output/_시험_261116_장부DB/_4단계3/7계정/added.py | 35 | 0 | 0 |  | n(v) |
| output/_시험_261116_장부DB/_4단계3/7계정/build.py | 84 | 0 | 0 | 7계정_범위대조.xlsx 생성 — main_out(상품×달) + added/common(11-03 시트 줄 대조) + src38(현행 대장 출처) + 판정_AI.json(AI 판정). | cur_name(a, opts); sheet(title, hdr, data, widths, note) |
| output/_시험_261116_장부DB/_4단계3/7계정/common.py | 28 | 0 | 0 |  | n(v) |
| output/_시험_261116_장부DB/_4단계3/7계정/dump1103.py | 15 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_4단계3/7계정/judge.py | 76 | 0 | 0 | 판정_AI.json — Claude(AI) 판정 옮겨 적기(2026-11-18). 후보 = 금액 3칸(수량·판매·정산) 일치 줄(프로그램) · 같은 상품 여부·출처 판정 = AI(아래 글). |  |
| output/_시험_261116_장부DB/_4단계3/7계정/main.py | 67 | 0 | 1 | 7계정 범위 대조 — 현행 코드(11-15) 관리 판매 vs 11-03 위탁정산서, 등록상품×달(2026-09 까지 · 판매 기준 · 배송비 제외). | n(v) |
| output/_시험_261116_장부DB/_4단계3/7계정/names.py | 23 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_4단계3/7계정/res1103.py | 19 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_4단계3/7계정/scope1103.py | 27 | 0 | 5 | 11-03 위탁정산서 관리 범위 재현(읽기 전용) — 옛 statement_managed.scope + run_contract_window 보강 규칙 그대로: |  |
| output/_시험_261116_장부DB/_4단계3/7계정/src38.py | 28 | 0 | 5 | 현행(output38) 관리대장 VID 출처 — 결과 엑셀(지금) · 날짜별 사본(파일별) · 같은 상품명 VID(D-107). 읽기 전용. |  |
| output/_시험_261116_장부DB/_4단계3/7계정/stats1103.py | 13 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_4단계3/7계정/step1.py | 16 | 0 | 1 |  |  |
| output/_시험_261116_장부DB/_4단계3/7계정/step2.py | 23 | 0 | 1 |  |  |
| output/_시험_261116_장부DB/_4단계3/7계정/step3.py | 28 | 0 | 1 |  |  |
| output/_시험_261116_장부DB/_4단계3/7계정/wt_sep.py | 13 | 0 | 0 |  |  |
| output/_시험_261116_장부DB/_4단계3/compare_account.py | 98 | 0 | 0 | 4단계 2차 대조 — 계정 단위 값(광고·밀크런·서비스이용료·기타) 장부 ↔ 현행 코드(master). | cur_line_share(c, k, since, rat_get) |
| output/_시험_261116_장부DB/_4단계3/export_master.py | 58 | 0 | 8 | 현행 코드(master `D:\coupang-analytics\src` · import 만 · 수정 없음 D-233)로 계정마다 계정 단위 공제(D·Dm·share)와 | plain(x); one(ctx, acct) |
| output/_시험_261116_장부DB/_4단계3/pending_compare.py | 88 | 0 | 1 | 4단계 2차 — 정산 예정분 관리 몫(D-266·D-267·D-269) 대조: 현행 코드(master · ushare) ↔ 장부 자료로 다시 계산. | wing_actual(aid, sc); rg_month(aid, sc) |
| output/_시험_261116_장부DB/_4단계3/q.py | 4 | 0 | 0 | 장부_4차 읽기 전용 SQL — python -X utf8 q.py "SQL" |  |
| output/_시험_261116_장부DB/_4단계3/reg_independent.py | 51 | 0 | 0 | 4단계 2차 — D-271 등록 비율 독립 검산: 쿠팡 상품조회 원본(_raw\{계정}_vendor_inventory_p*.json.gz)을 장부를 거치지 않고 직접 읽어 | raw_prods(aid) |
| output/_시험_261116_장부DB/_4단계3/t60_compare.py | 76 | 0 | 2 | 4단계 2차 대조 2 — T-60 안재영(sg0141n) 정산서 시험본 data_sg0141n_2026{08..11}.json ↔ 장부(장부_6차 · 11-15 자료). | ad_month(ym) |
| output/_작업_261122_1119시트/push_1119.py | 62 | 0 | 4 | T-155: 결과 구글시트 11.19 판매량 칸만 쓰기(소유자 11-22 '너가 지금 구글시트를 업데이트 해줘'). | col_letter(n) |
| output/_작업_261124_T166_상품군판정/상품배정_1124/스크립트/build_assign.py | 197 | 0 | 0 | T-166 ④ 3) 계약이 여럿인 계정의 관리 상품 → 계약 배정 — 판정 = Claude(AI · 2026-11-24 · 아래 J 표) · 프로그램 = 근거 원문 붙이기·옮기기만. | sales(aid); c_ev(d8); p_name(aid, pid); p_ev(aid, pid) |
| output/_작업_261124_T166_상품군판정/상품배정_1124/스크립트/build_contract_wait.py | 37 | 0 | 0 | 계약_결정대기.csv — 소유자 11-24 답 반영 뒤 계약 줄 상태(옮기기만 · 판정 근거 = 판정표·유형 판정표 원문). |  |
| output/_작업_261124_T166_상품군판정/상품배정_1124/스크립트/db_items.py | 20 | 0 | 0 | 후보 추출: 계정별 대상·규칙 밖 후보 계약의 DB v6 '계약 통합' 원문 칸(파일명·품목·관련 계약·계약일·종료일) → db_items.json |  |
| output/_작업_261124_T166_상품군판정/상품배정_1124/스크립트/db_probe.py | 26 | 0 | 0 | 후보 추출: DB v6 '계약 통합' 칸 이름 + 지정 문서ID 원문 칸 + '품목' 시트에서 모델 낱말 검색 → db_probe.txt |  |
| output/_작업_261124_T166_상품군판정/상품배정_1124/스크립트/dump_work.py | 20 | 0 | 2 | 작업용 덤프(후보 추출 · 판정 아님): 계정별 대상/규칙밖 계약 품목 원문 + 관리 상품 이름·등록일·VID 수 → 작업_덤프.txt |  |
| output/_작업_261124_T166_상품군판정/상품배정_1124/스크립트/ledger_dump.py | 22 | 0 | 0 | 후보 추출: output44 원본 '[셀독] 관리 대장.xlsx' 셀독리스트 → 대상 계정 상품 줄(비밀번호 칸은 읽지 않음) → 대장_줄.json |  |
| output/_작업_261124_T166_상품군판정/상품배정_1124/스크립트/plan_accounts.py | 27 | 0 | 2 | T-166 ④ 3) 계정별 대상 계약 계산(오프라인 · worktree 코드 plan 그대로 · 파일 = plan_결과.json). |  |
| output/_작업_261124_T166_상품군판정/상품배정_1124/스크립트/resolve_names.py | 37 | 0 | 0 | 후보 추출(판정 아님): 관리 상품(등록상품ID·노출상품ID)의 관리 VID → output44 _raw(상품조회·로켓그로스 재고·판매분석)의 이름·옵션·등록일 → 이름_찾기.json |  |
| output/_작업_261124_T166_상품군판정/상품배정_1124/스크립트/verify_plan.py | 42 | 0 | 3 | 오프라인 확인: 새 판정표로 계정마다 plan + assign(관리 상품 = 추출 파일(관리상품_후보*.json) 등록상품ID) — A = 지금 코드 그대로 · B = 셀독_계약유형_판정.json 을 contract_kind 에 모의 적용(대상→대상·제외→제외·확인 필요→규칙 밖). 파일 생성 = 검증_결과.txt 만. | kind_b(k) |
| output/_작업_261124_T166_상품군판정/스크립트/apply_owner_include3.py | 22 | 0 | 0 | T-166 ③ — 투자형 제로셀 3건 '제외' → '대상'(통제 세션 전달: 소유자 11-24 답 '넣기'). swmall255 계정 매칭 확인 필요는 근거에 따로 남김. |  |
| output/_작업_261124_T166_상품군판정/스크립트/build_candidate.py | 64 | 0 | 0 | T-166 ③ 후보 판정표 만들기 — 옛 판정표(v4 기준) + Claude AI 판정(아래 NEW_*) → 같은 형식 json + 바뀐 줄 대조표 csv. |  |
| output/_작업_261124_T166_상품군판정/스크립트/build_existing24.py | 90 | 0 | 0 | T-166 ③ 2) — 판정표에 없던 기존 유형 대상 계약 24건 '계약' 판정(Claude 2026-11-24 · 통제 세션 요청 2). |  |
| output/_작업_261124_T166_상품군판정/스크립트/build_ruleout_conditional.py | 29 | 0 | 0 | T-166 ③ 4) 덧붙임 — '대상' 제안 유형(5종 11건)이 통제 세션에서 '대상'으로 확정되면 쓸 '계약' 판정(조건부 · Claude 2026-11-24). |  |
| output/_작업_261124_T166_상품군판정/스크립트/build_ruleout_proposal.py | 66 | 0 | 0 | T-166 ③ 4) — '규칙 밖' 유형 목록 + 유형마다 대상/제외/확인 필요 '제안'(Claude 판단 · 확정은 통제 세션). |  |
| output/_작업_261124_T166_상품군판정/스크립트/build_zerosell22.py | 49 | 0 | 0 | T-166 ③ 추가 — 제로셀 대상 후보 22건 '계약' 판정(Claude 2026-11-24 · 통제 세션 요청). 후보 판정표에 더하고 대조표에 줄 추가. |  |
| output/_작업_261124_T166_상품군판정/스크립트/count_impact.py | 36 | 0 | 3 | 영향 숫자(오프라인) — 앱 코드 plan()·assign() 그대로 · 옛/후보 판정표 × 현재 규칙/제로셀 포함 규칙(모의). 파일 안 만듦. | zs(kind) |
| output/_작업_261124_T166_상품군판정/스크립트/count_impact2.py | 36 | 0 | 3 | 영향 숫자 2 — ① 실제 규칙(eccd9c6: 계약유형에 '제로셀' = 대상, 제외 낱말보다 먼저) 그대로 · 옛/후보 판정표 · plan()·assign(). | kind(k) |
| output/_작업_261124_T166_상품군판정/스크립트/count_impact3.py | 49 | 0 | 3 | T-166 ③ 6) 영향 숫자 3 — 대응표 45계정 전부 · 앱 plan()·assign() 그대로(파일 생성 없음 · 오프라인). | kind_a(k); kind_b(k) |
| output/_작업_261124_T166_상품군판정/스크립트/inv_probe.py | 15 | 0 | 2 | T-166 ③ 2) 후보 추출 — 계정별 상품조회 원문(등록상품ID·이름·등록일) 목록. 읽기만 · 결과 = 상품조회_원문.txt. |  |
| output/_작업_261124_T166_상품군판정/스크립트/invest_probe.py | 25 | 0 | 2 | T-166 ③ 5) 후보 추출 — 투자형 제로셀 3건의 DB v5 원문(계약 통합·금액·일정·송금대조·품목) + 앱 Contract 값. 읽기만 · 결과 = 투자형_원문값.json. |  |
| output/_작업_261124_T166_상품군판정/스크립트/invest_render.py | 26 | 0 | 3 | T-166 ③ 5) 오프라인 점검 — 투자형 제로셀 3건을 지금 셀독 정산서 양식(settlement_seldoc_sheet.write)으로 그려 칸 값을 읽어 봄. |  |
| output/_작업_261124_T166_상품군판정/스크립트/managed_probe.py | 34 | 0 | 6 | T-166 ③ 후보 추출(프로그램 = 후보만) — 계약 여럿 계정의 관리 등록상품 전부 + 상품명·VID·판매 합계. 네트워크 차단·쓰기 = 이 폴더 json 만. |  |
| output/_작업_261124_T166_상품군판정/스크립트/rule_out_dump.py | 29 | 0 | 2 | T-166 ③ 4) 후보 추출 — 대응표 계정 후보 중 ① 규칙(eccd9c6 모의)으로 '규칙 밖'인 계약 전부 + 원문 값. 읽기만 · 결과 = 규칙밖_원문값.json. | kind(k) |
| output/_작업_261124_T166_상품군판정/스크립트/zerosell22_dump.py | 33 | 0 | 2 | 22건 근거 원문 값 뽑기(후보만) — 계약 통합 칸 + 같은 계정의 다른 대상 계약 관계그룹. | kind(k) |
| output/_작업_261124_T166_상품군판정/스크립트/zerosell_other_accounts.py | 18 | 0 | 2 | 참고(범위 밖) — 사업자_대응표 계정 중 이름이 같은 제로셀 계약(제로리스크·투자·위임 낱말 없는 유형) 목록. 판정 아님 = 후보만. |  |
| output/_작업_261124_감귤이력/g_diff.py | 21 | 0 | 1 |  |  |
| output/_작업_261124_감귤이력/g_look.py | 9 | 0 | 1 |  |  |
| output/_작업_261124_감귤이력/g_names.py | 9 | 0 | 0 |  |  |
| output/_작업_261124_감귤이력/g_push.py | 132 | 0 | 4 | T-168 A(소유자 11-24 'A로 진행해줘.'): 제주영숙이네 감귤 재등록 4상품 — 옛 VID 블록 이력을 결과 구글시트의 새 VID 블록 빈 칸에 씀. | norm(v); col_letter(n); blocks(get, nrow); find_block(get, nrow, name, vid); rows_of(get, h, last) |
| output/_작업_261124_감귤이력/g_rows.py | 14 | 0 | 1 |  |  |
| output/_작업_261124_감귤이력/g_sim.py | 19 | 0 | 5 |  | rc(a1) |
| output/_작업_261124_계약DBv6/cmp_v6.py | 43 | 0 | 2 | v6 정리본(신규셀독 관리대상 53) ↔ 후보 판정표(T-166③) ↔ 전수 DB v5 대조 — 읽기만. | rows(ws) |
| output/_점검_261118_정산항목체크/T121_표본/diff.py | 28 | 0 | 0 | 표본 전후 비교 — 달마다 바뀐 경로 목록 + 금액 칸(정산·확정 전·1~8·9·10·상품 소계·날짜별) 변화. | walk(a, b, path, out); money(d) |
| output/_점검_261118_정산항목체크/T121_표본/make_src.py | 36 | 0 | 5 | T-121 BI 표본 — output38(기준일 11-15) 계정 자료 pkl 만들기(account_source 는 이번 변경과 무관 · 네트워크 막음 · 읽기만). | plain(x) |
| output/_점검_261118_정산항목체크/T121_표본/run_cached.py | 24 | 0 | 3 | T-121 표본 전후 — 저장한 계정 자료(pkl)로 build_month 만 다시(옛 src = master · 새 src = worktree). 네트워크 막음 · 읽기만. |  |
| output/_점검_261118_정산항목체크/진행률_스크립트/count_progress.py | 266 | 0 | 0 | 정산 자료 수집 진행률 세기 — 읽기 전용(사본 output39 · 비교 37·38). 결과 = scratchpad/out_*.json·csv. | aid(tok) |
| output/_점검_261118_정산항목체크/진행률_스크립트/overwrite_check.py | 226 | 0 | 0 | 덮어쓰기 실측 — 운용 PC 사본 37(11-15)·38(11-16)·39(11-18)에서 같은 파일의 옛 값이 새 사본에서 사라졌는지 셈. 읽기 전용. | jl(p); dumps(x); aid(stem); ver_cmp(a, b); pay_cmp(a, b); rows_xlsx(p); ret_cmp(a, b); sales_cmp(a, b) 외 3 |
| output/_점검_261118_정산항목체크/진행률_스크립트/overwrite_check2.py | 160 | 0 | 0 | 덮어쓰기 실측 2차 — 순서 무시 비교·반품번호 기준·끝난 기간만. 읽기 전용. | jl(p); norm(x); d(x); rows(p) |
| output/_정산서_261116_안재영/_scripts/s00_ledger.py | 42 | 0 | 1 | 0단계 — output38 관리대장 사본(11-15)의 sg0141n 부분이 입력 ledger.json(11-13 복사본)과 같은지 대조. | entry(a); main() |
| output/_정산서_261116_안재영/_scripts/s00_stats.py | 48 | 0 | 5 | 0단계 — 정산집계를 지금 저장소 코드(master · R193 코드)로 output38 정산 폴더에서 다시 만든다(오프라인). | main() |
| output/_정산서_261116_안재영/_scripts/s00_stats_1103.py | 48 | 0 | 5 | 대조용(11-03 기준 재현) — s00_stats.py 와 같고 읽는 폴더만 output30(11-03 · 샘플 원천) · 출력 _cache/대조_1103/. | main() |
| output/_정산서_261116_안재영/_scripts/s01_extract.py | 131 | 0 | 8 | 1단계 — 기존 위탁정산서 계산 코드(import 만 · 수정 없음)로 sg0141n(휴라엘 안재영)을 다시 계산하고, 한 달 정산서에 필요한 중간값을 pkl 로 저장. | file_rows(files); extract(ctx, acct); plain(x); main() |
| output/_정산서_261116_안재영/_scripts/s01_extract_1103.py | 132 | 0 | 8 | 대조용(11-03 자료 output30 · 같은 R193 코드로 재현) 사본 — 바꾼 곳 = 자료 경로·기준일·발행일·pkl 이름만. | file_rows(files); extract(ctx, acct); plain(x); main() |
| output/_정산서_261116_안재영/_scripts/s02_explore.py | 51 | 0 | 0 | 탐색용 — 9월 자료 개요(파일로 출력). |  |
| output/_정산서_261116_안재영/_scripts/s03_compute.py | 1291 | 0 | 4 | 2단계 — 한 달(판매 달 = 쿠팡 정산 주기 달) 위탁자 정산서 숫자 계산 → data_<계정>_<YYYYMM>.json. | jl(v); kst_month(iso); cum_round(xs, target); pct(x); month_end(m); class Month[managed, is_m, vid_pid, managed_vid, lines …]; old_file(aid); old_compare(aid, out) 외 1 |
| output/_정산서_261116_안재영/_scripts/s04_pending.py | 227 | 0 | 0 | 4단계 — '정산서에 아직 반영 안 된 부분' 자료 → 미반영_내역.json + 미반영_내역.md (작업 폴더 루트). | data(m); item(cat, name, amount, easy, why, when, src, tab); outside_sales(m); pre_contract(); month_items(m); common_items(); main() |
| output/_정산서_261116_안재영/_scripts/t60_bridge.py | 36 | 0 | 0 | T-60 브리지 — 쿠팡 최종지급액(윙+로켓그로스 · 원천 지급 줄) → 이번 정산 금액 (대조 보고 4절 표를 E1~E3 수정 뒤 값으로 다시 맞춤) |  |
| output/_정산서_261116_안재영/_scripts/t60_check.py | 67 | 0 | 0 | T-60 검사 — 안재영(sg0141n) 정산서 오류 E1~E3 재현·회귀 확인 (기대값 = `쿠팡화면_대조_보고.md` 4·5절 · 코드에서 뽑지 않음) | load(p, m); ok(cond, msg) |
| output/_정산서_261116_안재영/_scripts/t63_repro.py | 76 | 0 | 6 | T-63 재현 시험 — 저장소 위탁정산서 코드(옛 형식 · src/coupang_analytics/settlement_statement*.py)가 sg0141n 11-15 사본에서 | check(name, got, want); main() |
| output/_정산서_261116_안재영/_sheet/export_consignor_pdf.py | 40 | 0 | 1 | 안재영 위탁자 정산서 PDF 1개(D-260) = 월별 요약(gid 2110) 첫 장 + 8~11월 탭(2100~2103) 이어 붙임 · '반영 전 내역'(2104)·모음 요약 안 넣음. |  |
| output/_정산서_261116_안재영/_sheet/export_pdf.py | 17 | 0 | 1 | 구글시트 탭 → A4 PDF (서비스계정 토큰 · 확인용). 사용: export_pdf.py <시트ID> <gid> <출력.pdf> |  |
| output/_정산서_261116_안재영/_sheet/render_gsheet.py | 918 | 1 | 1 | 위탁자 정산서 3차 형식 → 구글시트 그리기 — 안재영(sg0141n) '추가 모드' (샘플 `_샘플_261115_위탁자정산서\_sheet\render_gsheet.py` 사본 · 저장소 밖). | col(x); tf(size, bold, color); cell(value, size, bold, color, bg, align, fmt, runs, wrap, valign, pad); amt(v, signed, size, bold, bg, color); class Page[row, spacer, height]; pending(d); head(pg, title, sub, who); h2(pg, title, small, x1) 외 26 |
| output/_정산서_261116_안재영/_sheet/render_summary_add.py | 66 | 0 | 1 | 기존 '9월 요약'·'10월 요약' 탭에 안재영(sg0141n)을 더해 다시 그림(소유자 11-16 "요약시트에도 안재영건 추가 해줘"). | load(p); month_data(ym); main(argv) |
| output/_정산서_261116_안재영/_sheet/verify_sheet.py | 55 | 0 | 1 | T-60 — 그린 뒤 샘플 시트 값 읽기(쓰기 없음): 탭 목록 · 안재영 탭 숫자·문구 · '검토용' 없음 확인. | vals(title) |
| output/_정산서_261116_안재영/_백업/T60_수정전_261116/_scripts/s00_ledger.py | 42 | 0 | 1 | 0단계 — output38 관리대장 사본(11-15)의 sg0141n 부분이 입력 ledger.json(11-13 복사본)과 같은지 대조. | entry(a); main() |
| output/_정산서_261116_안재영/_백업/T60_수정전_261116/_scripts/s00_stats.py | 48 | 0 | 5 | 0단계 — 정산집계를 지금 저장소 코드(master · R193 코드)로 output38 정산 폴더에서 다시 만든다(오프라인). | main() |
| output/_정산서_261116_안재영/_백업/T60_수정전_261116/_scripts/s00_stats_1103.py | 48 | 0 | 5 | 대조용(11-03 기준 재현) — s00_stats.py 와 같고 읽는 폴더만 output30(11-03 · 샘플 원천) · 출력 _cache/대조_1103/. | main() |
| output/_정산서_261116_안재영/_백업/T60_수정전_261116/_scripts/s01_extract.py | 131 | 0 | 8 | 1단계 — 기존 위탁정산서 계산 코드(import 만 · 수정 없음)로 sg0141n(휴라엘 안재영)을 다시 계산하고, 한 달 정산서에 필요한 중간값을 pkl 로 저장. | file_rows(files); extract(ctx, acct); plain(x); main() |
| output/_정산서_261116_안재영/_백업/T60_수정전_261116/_scripts/s01_extract_1103.py | 132 | 0 | 8 | 대조용(11-03 자료 output30 · 같은 R193 코드로 재현) 사본 — 바꾼 곳 = 자료 경로·기준일·발행일·pkl 이름만. | file_rows(files); extract(ctx, acct); plain(x); main() |
| output/_정산서_261116_안재영/_백업/T60_수정전_261116/_scripts/s02_explore.py | 51 | 0 | 0 | 탐색용 — 9월 자료 개요(파일로 출력). |  |
| output/_정산서_261116_안재영/_백업/T60_수정전_261116/_scripts/s03_compute.py | 1148 | 0 | 4 | 2단계 — 한 달(판매 달 = 쿠팡 정산 주기 달) 위탁자 정산서 숫자 계산 → data_<계정>_<YYYYMM>.json. | jl(v); kst_month(iso); cum_round(xs, target); pct(x); month_end(m); class Month[managed, is_m, vid_pid, managed_vid, lines …]; old_file(aid); old_compare(aid, out) 외 1 |
| output/_정산서_261116_안재영/_백업/T60_수정전_261116/_scripts/s04_pending.py | 225 | 0 | 0 | 4단계 — '정산서에 아직 반영 안 된 부분' 자료 → 미반영_내역.json + 미반영_내역.md (작업 폴더 루트). | data(m); item(cat, name, amount, easy, why, when, src, tab); outside_sales(m); pre_contract(); month_items(m); common_items(); main() |
| output/_정산서_261116_안재영/_백업/T60_수정전_261116/_sheet/export_pdf.py | 17 | 0 | 1 | 구글시트 탭 → A4 PDF (서비스계정 토큰 · 확인용). 사용: export_pdf.py <시트ID> <gid> <출력.pdf> |  |
| output/_정산서_261116_안재영/_백업/T60_수정전_261116/_sheet/render_gsheet.py | 918 | 1 | 1 | 위탁자 정산서 3차 형식 → 구글시트 그리기 — 안재영(sg0141n) '추가 모드' (샘플 `_샘플_261115_위탁자정산서\_sheet\render_gsheet.py` 사본 · 저장소 밖). | col(x); tf(size, bold, color); cell(value, size, bold, color, bg, align, fmt, runs, wrap, valign, pad); amt(v, signed, size, bold, bg, color); class Page[row, spacer, height]; pending(d); head(pg, title, sub, who); h2(pg, title, small, x1) 외 26 |
| output/_정산서_261116_안재영/_백업/T60_수정전_261116/_sheet/render_summary_add.py | 66 | 0 | 1 | 기존 '9월 요약'·'10월 요약' 탭에 안재영(sg0141n)을 더해 다시 그림(소유자 11-16 "요약시트에도 안재영건 추가 해줘"). | load(p); month_data(ym); main(argv) |
| output/_정산서_261116_안재영/_백업/문구변경2전_261116/render_gsheet.py | 828 | 0 | 1 | 위탁자 정산서 3차 형식 → 구글시트 그리기 — 안재영(sg0141n) '추가 모드' (샘플 `_샘플_261115_위탁자정산서\_sheet\render_gsheet.py` 사본 · 저장소 밖). | col(x); tf(size, bold, color); cell(value, size, bold, color, bg, align, fmt, runs, wrap, valign, pad); amt(v, signed, size, bold, bg, color); class Page[row, spacer, height]; pending(d); head(pg, title, sub, who); h2(pg, title, small, x1) 외 25 |
| output/_정산서_261116_안재영/_백업/문구변경전_261116/render_gsheet.py | 828 | 0 | 1 | 위탁자 정산서 3차 형식 → 구글시트 그리기 — 안재영(sg0141n) '추가 모드' (샘플 `_샘플_261115_위탁자정산서\_sheet\render_gsheet.py` 사본 · 저장소 밖). | col(x); tf(size, bold, color); cell(value, size, bold, color, bg, align, fmt, runs, wrap, valign, pad); amt(v, signed, size, bold, bg, color); class Page[row, spacer, height]; pending(d); head(pg, title, sub, who); h2(pg, title, small, x1) 외 25 |
| output/_정산서_261116_안재영/_백업/표시변경전_261116/render_gsheet.py | 828 | 0 | 1 | 위탁자 정산서 3차 형식 → 구글시트 그리기 — 안재영(sg0141n) '추가 모드' (샘플 `_샘플_261115_위탁자정산서\_sheet\render_gsheet.py` 사본 · 저장소 밖). | col(x); tf(size, bold, color); cell(value, size, bold, color, bg, align, fmt, runs, wrap, valign, pad); amt(v, signed, size, bold, bg, color); class Page[row, spacer, height]; pending(d); head(pg, title, sub, who); h2(pg, title, small, x1) 외 25 |
| output/_정산서_261204_11월_엑셀/_scripts/make_xlsx.py | 176 | 1 | 4 | 위탁자 정산서 11월분 엑셀(.xlsx) 만들기 — 소유자 12-04 "엑셀로 작성해줘"(일회성 · git 밖). | hexc(c); ifont(f); put_cell(ws, r, c, d, texts); side_of(b); apply_border(ws, rng, edges); draw(ws, reqs); make(data, issued, out); main() |
| output/_정산서_261204_11월_엑셀/_scripts/make_xlsx_all.py | 91 | 0 | 6 | 위탁자 1명 = 엑셀 1개 · 첫 시트 = 11-30 까지 통합(월별 요약) · 다음 시트부터 판매 달마다 정산서 — 소유자 12-04 요청(일회성 · git 밖). | summary_page(ds, issued); sheet(wb, title, page, pages); make(ds, issued, out); main() |
| output/_조사_261117_쿠팡수수료산출/_이전_1117/s20_항목산식_엑셀_1차.py | 2786 | 0 | 0 | 쿠팡 정산 항목·확정 산출식·모은 자료를 엑셀 한 파일로 정리 (2026-11-17). | num_key(v); merge_rows(items87); load_items87(); merge_files(rows); style_sheet(ws, widths, head_row); write_readme(ws, counts, n_rows, n_files, n_src, updated, d_title); read_sources(path); read_dicts(path) 외 5 |
| output/_조사_261117_쿠팡수수료산출/_이전_1117/s20_항목산식_엑셀_261117.py | 2688 | 0 | 0 | 쿠팡 정산 항목·확정 산출식·모은 자료를 엑셀 한 파일로 정리 (2026-11-17). | num_key(v); merge_rows(items87); load_items87(); merge_files(rows); style_sheet(ws, widths, head_row); write_readme(ws, counts, n_rows, n_files, n_src); read_sources(path); build(out, sources) 외 2 |
| output/_조사_261117_쿠팡수수료산출/_이전_1118/s20_항목산식_엑셀_1118_2차.py | 2786 | 0 | 0 | 쿠팡 정산 항목·확정 산출식·모은 자료를 엑셀 한 파일로 정리 (2026-11-17). | num_key(v); merge_rows(items87); load_items87(); merge_files(rows); style_sheet(ws, widths, head_row); write_readme(ws, counts, n_rows, n_files, n_src, updated, d_title); read_sources(path); read_dicts(path) 외 5 |
| output/_조사_261117_쿠팡수수료산출/_이전_1118/s20_항목산식_엑셀_1118_3차b.py | 2789 | 0 | 0 | 쿠팡 정산 항목·확정 산출식·모은 자료를 엑셀 한 파일로 정리 (2026-11-17). | num_key(v); merge_rows(items87); load_items87(); merge_files(rows); style_sheet(ws, widths, head_row); write_readme(ws, counts, n_rows, n_files, n_src, updated, d_title); read_sources(path); read_dicts(path) 외 5 |
| output/_조사_261117_쿠팡수수료산출/_이전_1118/s20_항목산식_엑셀_1118_4차.py | 2792 | 0 | 0 | 쿠팡 정산 항목·확정 산출식·모은 자료를 엑셀 한 파일로 정리 (2026-11-17). | num_key(v); merge_rows(items87); load_items87(); merge_files(rows); style_sheet(ws, widths, head_row); write_readme(ws, counts, n_rows, n_files, n_src, updated, d_title); read_sources(path); read_dicts(path) 외 5 |
| output/_조사_261117_쿠팡수수료산출/_이전_1118/s20_항목산식_엑셀_1118_5차.py | 2795 | 0 | 0 | 쿠팡 정산 항목·확정 산출식·모은 자료를 엑셀 한 파일로 정리 (2026-11-17). | num_key(v); merge_rows(items87); load_items87(); merge_files(rows); style_sheet(ws, widths, head_row); write_readme(ws, counts, n_rows, n_files, n_src, updated, d_title); read_sources(path); read_dicts(path) 외 5 |
| output/_조사_261117_쿠팡수수료산출/_이전_1118/s20_항목산식_엑셀_1118_6차.py | 2798 | 0 | 0 | 쿠팡 정산 항목·확정 산출식·모은 자료를 엑셀 한 파일로 정리 (2026-11-17). | num_key(v); merge_rows(items87); load_items87(); merge_files(rows); style_sheet(ws, widths, head_row); write_readme(ws, counts, n_rows, n_files, n_src, updated, d_title); read_sources(path); read_dicts(path) 외 5 |
| output/_조사_261117_쿠팡수수료산출/s10_대조_보관비.py | 94 | 0 | 0 | 10단계: RG 보관비를 줄 공식으로 다시 계산해 실제(원문 최종비용)와 계정×달(발생일 달 2025-11~2026-09)로 대조. | load(); learned45(d); model(d, is45); main() |
| output/_조사_261117_쿠팡수수료산출/s10a_보관비_CBM끝전.py | 44 | 0 | 0 | 보관비 A 줄 공식 후보: 개당 CBM 끝전(그대로·소수 3자리 사사오입·올림·내림) × 수량 × 구간 단가 → 끝전. 일치율·불일치 특징. | rate(age) |
| output/_조사_261117_쿠팡수수료산출/s10b_보관비_불일치.py | 29 | 0 | 0 | 보관비 A 줄 불일치(원문 CBM × 수량 × 구간 단가 사사오입) 특징: 보관기간 경계·달·계정·줄 안 실효 단가. |  |
| output/_조사_261117_쿠팡수수료산출/s10c_보관비_1개당.py | 26 | 0 | 0 | 보관비 A: '줄 합계 사사오입' vs '1개당 사사오입 × 수량' — 줄 일치율, 파일(주)·계정·달별 어느 쪽인지. |  |
| output/_조사_261117_쿠팡수수료산출/s10d_보관비_무료규칙.py | 29 | 0 | 0 | 보관비 B(무료)·C(세이버) 규칙: 보관기간·카테고리(입출고비 1차)·세이버 표시별 B=A / C=A 비율. |  |
| output/_조사_261117_쿠팡수수료산출/s11_대조_물류비_M3.py | 98 | 0 | 0 | 11단계: 입출고비·배송비 M3 — s4 의 M2(옵션 앞 달 1개당 금액) 에 '무료 창 = 옵션 첫 진열일 + 44일 이내'(추정 · 표_무료창_옵션.csv)를 넣어 다시 대조. | load(kind); run(kind, first); main() |
| output/_조사_261117_쿠팡수수료산출/s12_카테고리목록.py | 164 | 0 | 0 | 남은 일 ①: 우리 상품이 쓰는 (1차, 2차) 카테고리 목록. | col(df, *keys); band(price); load(name, price_key); main() |
| output/_조사_261117_쿠팡수수료산출/s13_배송비_칸정정.py | 54 | 0 | 0 | 13단계(0번 정정 · 2026-11-17): _추출/배송비.csv 의 칸 밀림 바로잡기 → _추출/배송비_정정.csv | num(s); main() |
| output/_조사_261117_쿠팡수수료산출/s14_할인표_대조.py | 110 | 0 | 0 | 14단계(T-76 ④): 윙 화면에서 받은 할인표(윙확인_261117_할인표_*.md)로 입출고비·배송비를 1개당 다시 계산해 대조. | tables(); band_idx(p, bands); load(); apply_table(d, tabs); line_check(d) |
| output/_조사_261117_쿠팡수수료산출/s15_건강식품_배송불일치.py | 32 | 0 | 0 | 15단계(T-76): 건강/식품>건강식품 배송 유료 줄 중 표와 안 맞는 10% — 옵션 단위 성질인지(옵션마다 늘 같은 '실제 구간'인지) 확인. | implied(r) |
| output/_조사_261117_쿠팡수수료산출/s16_대조_물류비_M4.py | 100 | 0 | 0 | 16단계(T-76 ④): 입출고비·배송비 M4 = 할인표(윙 화면 · 받은 카테고리) + M2(옵션 앞 달 1개당 · 표 없는 카테고리·무료 0원 판단) 결합 대조. | main() |
| output/_조사_261117_쿠팡수수료산출/s17_표_달별일치.py | 12 | 0 | 0 | 17단계(T-76): 받은 할인표 × 발생월 유료 줄 일치율 — 표가 시기에 따라 바뀌었는지(지금 화면 표 = 최근 표) 확인. |  |
| output/_조사_261117_쿠팡수수료산출/s18_관리몫_지금규칙_대조.py | 90 | 0 | 0 | 18단계(T-76 ⑤ · D-268 판정): 입출고비·배송비 '관리 상품 몫'을 계정×달 같은 칸에서 세 방식으로 예상해 실제와 비교. | main() |
| output/_조사_261117_쿠팡수수료산출/s1_추출.py | 86 | 0 | 0 | 1단계: 장부 DB 에 '반영'된 로켓그로스 비용 리포트(xlsx) 원문 줄을 시트별 CSV 로 뽑는다(읽기 전용). | header_names(h1, h2) |
| output/_조사_261117_쿠팡수수료산출/s20_항목산식_엑셀.py | 2801 | 0 | 0 | 쿠팡 정산 항목·확정 산출식·모은 자료를 엑셀 한 파일로 정리 (2026-11-17). | num_key(v); merge_rows(items87); load_items87(); merge_files(rows); style_sheet(ws, widths, head_row); write_readme(ws, counts, n_rows, n_files, n_src, updated, d_title); read_sources(path); read_dicts(path) 외 5 |
| output/_조사_261117_쿠팡수수료산출/s2_입출고배송_단가.py | 45 | 1 | 0 | 2단계: 입출고비·배송비 원문 줄에서 '1개당 단가'(사이즈별 발생비용 A)와 할인(B) 규칙을 뽑는다. | load(kind); unit_table(d, kind, size_col) |
| output/_조사_261117_쿠팡수수료산출/s3_탐색_입출고구간.py | 20 | 0 | 1 | 탐색: 사이즈 × 단품 판매가 → 할인 뒤 1개당 입출고비(A-B) 구간 찾기. |  |
| output/_조사_261117_쿠팡수수료산출/s4_대조_물류비.py | 138 | 1 | 0 | 4단계: 로켓그로스 물류비(입출고비·배송비·반품회수비·반품재입고비·반출비·바코드)를 | num(s); prep(kind); predict(d, ship_key); cells(d); summary(t) |
| output/_조사_261117_쿠팡수수료산출/s5_오차분해.py | 25 | 0 | 1 | M2 오차가 어디서 나는지: 실제 0원(무료) 줄 · 예측 근거가 0원이었던 줄 · 단가 바뀜 · 근거 없음. |  |
| output/_조사_261117_쿠팡수수료산출/s6_무료기간.py | 48 | 0 | 0 | 무료(0원) 입출고비 줄의 시점 규칙 찾기: 옵션 첫 진열일(보관비 원문) 뒤 며칠째인지 · 계정 단위인지. |  |
| output/_조사_261117_쿠팡수수료산출/s7_보관비.py | 28 | 0 | 0 | 보관비: 1일·1CBM 단가를 보관기간 구간별로 뽑는다(원문 = 하루 × 재고 lot 한 줄). |  |
| output/_조사_261117_쿠팡수수료산출/s7b_보관비_단가맞추기.py | 33 | 0 | 0 | 보관비 줄 공식 맞추기: A = 끝전처리(수량 × CBM × 단가(보관기간)) — 구간별 단가·끝전 방식 후보 중 일치율 최고. |  |
| output/_조사_261117_쿠팡수수료산출/s8_수수료원문.py | 61 | 0 | 0 | 8단계: 장부 DB 에 '반영'된 판매수수료 원문(RG 판매수수료 · 윙 주문상세)에서 수수료율 칸을 뽑는다(읽기 전용). | dump(kind, cols, out_name, head_first) |
| output/_조사_261117_쿠팡수수료산출/s9_대조_판매수수료.py | 196 | 4 | 0 | 9단계: 판매수수료(윙·RG)·윙 배송비 수수료를 공식으로 다시 계산해 장부 DB order_line.fee(VAT 포함)와 | half_up(num, den); i64(s); r10(s); load_ol(); wing(ol); rg(ol); calc(d, rate); predict(d) 외 1 |
| output/_조사_261117_쿠팡수수료산출/s9a_RG끝전탐색.py | 34 | 0 | 0 | RG 판매수수료 줄 공식 탐색: 기준(판매가·쿠폰) × 비율(기본/할인적용) × 끝전(반올림·올림·내림) × 단위(1개당×수량 / 줄 합계) 후보별 일치율. |  |
| output/_조사_261117_쿠팡수수료산출/s9b_RG불일치표본.py | 26 | 0 | 0 | RG 판매수수료 공식 불일치 줄 표본·특징. |  |
| output/_조사_261117_쿠팡수수료산출/s9c_윙불일치.py | 41 | 0 | 0 | 윙 판매수수료 공식 불일치 줄 특징 · 새 옵션 비율 채우기 후보(상품ID·계정 최빈) 오차. |  |
| output/_조사_261117_쿠팡수수료산출/s9d_윙공식후보.py | 29 | 0 | 0 | 윙 판매수수료 줄 공식 후보: 판매액·쿠폰 따로 사사오입 / 1개당×수량. |  |
| output/_조사_261117_쿠팡수수료산출/T77_③_오차옵션_뽑기.py | 23 | 0 | 1 |  |  |
| output/_조사_261117_쿠팡수수료산출/T79_자료출처_목록_합치기.py | 455 | 0 | 0 | T-79 (D-280) 자료 출처 하나의 목록 만들기 — 2026-11-17 | row(항목, 값, 출처, 받는방식, 변경단서, 확인주기, lane, app, cyc, note); load_rank(); load_s14(); table_rows(); main(); write_summary(out, lanes) |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/agg.py | 19 | 0 | 0 |  | stat(df, F, P) |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/bi.py | 5 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/bi2.py | 10 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/bij.py | 18 | 0 | 0 |  | walk(o, acc, path) |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/lb.py | 18 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/lb2.py | 8 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/lowp.py | 14 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/mk.py | 100 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/raw1.py | 24 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/rd.py | 7 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/rd2.py | 8 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/rs.py | 12 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/ship.py | 18 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/stor.py | 42 | 0 | 0 |  | model(is45) |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/sv.py | 12 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partA/sv2.py | 8 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/mk.py | 66 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/q0.py | 5 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/q10.py | 18 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/q10b.py | 23 | 0 | 0 |  | ym2(ym) |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/q11.py | 24 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/q12.py | 29 | 0 | 0 |  | hu(n, d); fee_hu(S); fee_bank(S); calc(x) |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/q12b.py | 10 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/q13.py | 23 | 0 | 0 |  | i(s); run(dd, lab) |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/q14.py | 18 | 0 | 0 |  | col(k) |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/q14b.py | 18 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/q14c.py | 17 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/q14d.py | 22 | 0 | 0 |  | col(k); cause(r) |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/q15.py | 8 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/q9.py | 23 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partB/x1.py | 6 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/gen.py | 153 | 0 | 1 | T87 레인D 판정 결과 → T87_partD.csv(utf-8-sig) · T87_partD.md. 숫자는 t17/t20/t21/t23/t25/t26/t27/t28 실행 결과에서 옮김. |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/q.py | 6 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/q2.py | 7 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/t17.py | 53 | 0 | 0 | T87-17: RG 광고 공제 식 A(기간 청구가능 합×1.1 사사오입) vs B(기간 일별 청구금액(+VAT) 합) — 줄별 비교(읽기 전용). | P(*a) |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/t17b.py | 11 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/t17c.py | 34 | 0 | 0 | 다른 계정: json 일별 billableAmount 로 A(기간 합×1.1) vs 쿠팡 RG 공제 — B 는 일별 VAT 없음(확인 불가). 월 VAT 합 vs 일별 round 합도 봄. |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/t20.py | 13 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/t21.py | 34 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/t23.py | 19 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/t25.py | 7 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/t26.py | 13 | 0 | 0 |  | walk(o, path) |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/t27.py | 51 | 0 | 0 | T87-27: 예정 스냅샷 있는데 pay_round 에 없는 448 회차 = 미지급(지급일 > 마지막 지급일) vs 낡은 키(지급일 지남) 나누기. |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/t28.py | 57 | 0 | 0 | T87-28: tellace83 윙 '차감 상품/브랜드광고비' 줄 vs 보고서 SELLER 일별 청구금액 합(같은 기간). |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/t28b.py | 9 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/t28c.py | 24 | 0 | 0 | 윙 70% 줄 공제 = 어느 날짜 구간 SELLER 청구금액인가: 줄마다 [시작..끝] 연속 구간 중 합이 공제와 같은 것 찾기(2026-01~10). |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/x.py | 6 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T87_근거/partD/x2.py | 8 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/T90_근거/carry.py | 24 | 0 | 0 | 윙만 계정: 이월(부족분) 추적 — 줄마다 자기 몫(E) 외에 가져간 몫과 그때 남은 부족분. |  |
| output/_조사_261117_쿠팡수수료산출/T90_근거/cls.py | 57 | 0 | 0 | T-90: 레인D 월대조 123달 → 불일치 56달 원인 분류(금액). |  |
| output/_조사_261117_쿠팡수수료산출/T90_근거/cross.py | 22 | 0 | 0 | D 남은 계정: 달별 RG·윙 광고(json) vs RG 줄·윙 줄 광고 공제(매출달 기준) — 서로 다른 배송유형 줄에서 빠졌는지. |  |
| output/_조사_261117_쿠팡수수료산출/T90_근거/dump.py | 62 | 1 | 1 | 계정 하나의 윙 줄 순서(지급일순) + 일별 출처로 자기몫(70% 줄 매출기간 합) + 지급가능·다른공제·광고공제. | lines(c, acc); own_sum(daily, a, b); main() |
| output/_조사_261117_쿠팡수수료산출/T90_근거/lines.py | 30 | 0 | 0 | T-90 줄 단위 표: 윙 정산 줄마다 매출기간 광고(청구가능 합x1.1) vs 공제. |  |
| output/_조사_261117_쿠팡수수료산출/T90_근거/own.py | 65 | 1 | 0 | 계정별 윙(SELLER) 일별 광고 청구금액(VAT 포함) 출처 모음. | r_half(x); load() |
| output/_조사_261117_쿠팡수수료산출/T90_근거/sim.py | 113 | 0 | 1 | T-90 규칙 후보 시뮬레이션 — 줄마다 예상 광고 공제 vs 실제(원 단위 ±2). | own_days(daily, L); simulate(Ls, daily, carry, room); main() |
| output/_조사_261117_쿠팡수수료산출/레인B_s10_bux1004_재대조.py | 255 | 0 | 1 | 레인 B s10: bux1004 빠진 반품 주간 파일 5개(_받은자료_반품주간 폴더 · 2026-11-17 받음)를 넣어 회수비·재입고비 계정×달 대조를 다시 한다(읽기만). | num(s); col(df, key); free_first20(df, unit, order); header_names(h1, h2); read_file(p, acc); load_new(acc, base); unit(t, price, size); recover(df) 외 1 |
| output/_조사_261117_쿠팡수수료산출/레인B_s10b_앞선무료_가정시험.py | 39 | 0 | 0 | 레인 B s10b: s10 뒤 bux1004 남은 칸이 '우리 자료에 없는 앞선 줄이 무료를 먼저 썼다'로 설명되는지 시험(읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/레인B_s10c_받을주_정정.py | 102 | 0 | 0 | 레인 B s10c: 반품 받을 주 목록 정정(읽기만) — '보상 리포트 검수 줄 있는 주'가 아니라 '그 칸의 무료 20건이 먼저 쓰였을 주'로 다시 뽑는다. | num(s); covered(acc) |
| output/_조사_261117_쿠팡수수료산출/레인B_s11_bux1004_2주반영.py | 276 | 0 | 1 | 레인 B s11: bux1004 추가 2주(월 경계로 나뉜 파일 4개: 20251027-20251031 · 20251101-20251102 · 20260727-20260731 · 20260801-20260802)를 넣어 회수비·재입고비 계정×달 대조를 다시 한다(읽기만). | num(s); col(df, key); free_first20(df, unit, order); header_names(h1, h2); read_file(p, acc); load_new(acc, base); unit(t, price, size); recover(df) 외 2 |
| output/_조사_261117_쿠팡수수료산출/레인B_s12_bux1004_4주반영.py | 277 | 0 | 1 | 레인 B s12: bux1004 반품 4주(2025-09-29~10-26 · 윙에 09-29~10-05 줄 없음 → 파일 3개: 20251006-20251012 · 20251013-20251019 · 20251020-20251026)를 넣어 회수비·재입고비 계정×달 대조를 다시 한다(읽기만). | num(s); col(df, key); free_first20(df, unit, order); header_names(h1, h2); read_file(p, acc); load_new(acc, base); unit(t, price, size); recover(df) 외 2 |
| output/_조사_261117_쿠팡수수료산출/레인B_s1_칸보기.py | 25 | 0 | 0 | 레인 B s1: 작은 비용 리포트 추출본(_추출\*.csv)의 칸 이름·값 분포를 본다(읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/레인B_s2_줄검산.py | 97 | 0 | 0 | 레인 B s2: 윙 화면 산식(2026-11-17 열람)으로 비용 리포트 원문 줄(A·B·C·최종)을 검산한다(읽기만). | num(s); col(df, key); report(name, ok, df, extra) |
| output/_조사_261117_쿠팡수수료산출/레인B_s3_월무료20_대조.py | 133 | 1 | 0 | 레인 B s3: '매월 20개까지 무료 · 판매자당'(윙 화면 2026-11-17) 규칙을 원문 줄로 검산하고 계정×달 대조한다(읽기만). | num(s); col(df, key); free_first20(df, unit, order) |
| output/_조사_261117_쿠팡수수료산출/레인B_s4_무료20_기준탐색.py | 46 | 0 | 0 | 레인 B s4: 회수·재입고 '매월 20개 무료'가 어느 달 기준·어느 묶음으로 세어지는지 탐색(읽기만). | num(s); load(name, qcol) |
| output/_조사_261117_쿠팡수수료산출/레인B_s5_반품누락주확인.py | 58 | 0 | 0 | 레인 B s5: 회수·재입고 무료 개수가 20보다 적은 달에, 우리 자료에 없는 반품(빠진 주간 파일)이 있었는지 | num(s) |
| output/_조사_261117_쿠팡수수료산출/레인B_s6_회수표_보상_검산.py | 78 | 0 | 0 | 레인 B s6: (1) 반품 회수비 화면 표(가전>계절가전 · 2026-11-17 윙)로 원문 회수 줄 검산 — 판매가 칸 후보 2개 | num(s); col(df, key); lookup(price, size) |
| output/_조사_261117_쿠팡수수료산출/레인B_s7_회수표_카테고리_검산.py | 55 | 0 | 1 | 레인 B s7: 윙 화면 반품 회수비 카테고리 표(레인B_회수표_카테고리.py)로 원문 회수 줄(_추출\반품회수비.csv) 검산. | num(s); col(df, key); lookup(t, price, size) |
| output/_조사_261117_쿠팡수수료산출/레인B_s8_회수비_표단가_계정달.py | 51 | 0 | 2 | 레인 B s8: 반품 회수비 계정×달 대조를 '화면 카테고리 표 단가'로 다시 계산(읽기만). | unit(t, price, size) |
| output/_조사_261117_쿠팡수수료산출/레인B_s9_반품주간반영_대조.py | 236 | 0 | 1 | 레인 B s9: sg0141n 빠진 반품 주간 파일 32개(_받은자료_반품주간 폴더)를 넣어 회수비·재입고비 계정×달 대조를 다시 한다(읽기만). | num(s); col(df, key); free_first20(df, unit, order); header_names(h1, h2); read_file(p); unit(t, price, size); recover(df); restock(df) |
| output/_조사_261117_쿠팡수수료산출/레인B_s9b_남은차이_원인.py | 59 | 0 | 0 | 레인 B s9b: s9 반영 뒤 남은 회수비·재입고비 100원+ 칸마다 원인을 줄 단위로 본다(읽기만). | num(s); weeks_in(acc, ym) |
| output/_조사_261117_쿠팡수수료산출/레인B_s9c_재입고_늦은인식.py | 57 | 0 | 0 | 레인 B s9c: 재입고비 남은 작은 칸(bux1004·gbseller808·freewin7777) 원인 가설 시험(읽기만). | num(s); run(month_col, late_free) |
| output/_조사_261117_쿠팡수수료산출/레인B_회수표_카테고리.py | 65 | 6 | 0 | 레인 B: 윙 '로켓그로스 비용/수수료 > 반품 회수/재입고 비용 > 반품 회수비 확인하기' 화면에서 옮긴 카테고리 표. |  |
| output/_조사_261117_쿠팡수수료산출/레인C_s1_윙새옵션_카테고리출처.py | 79 | 0 | 0 | 레인C s1: 윙 판매수수료 M3 오차(카테고리 모르는 새 옵션)를 우리 자료만으로 줄일 수 있는지 본다. | r10(s) |
| output/_조사_261117_쿠팡수수료산출/레인C_s2_상품조회_카테고리.py | 41 | 0 | 0 | 레인C s2: 앱이 이미 저장한 '상품조회/수정'(vendor-inventory/search) 응답 원문에서 옵션 → 카테고리 표를 만든다. |  |
| output/_조사_261117_쿠팡수수료산출/레인C_s3_M3카테고리.py | 85 | 0 | 1 | 레인C s3: 판매수수료 미리 계산(M3)에 '상품조회 카테고리ID → 비율' 단계를 넣어 계정×달 오차가 줄어드는지 본다. | predict(d) |
| output/_조사_261117_쿠팡수수료산출/레인C_s4_남은오차.py | 75 | 0 | 1 | 레인C s4: M3C(s3) 뒤 남은 오차의 원인 나누기 + '카테고리ID → 비율 표가 완전하면' 상한(M3T). | predict(d) |
| output/_조사_261117_쿠팡수수료산출/레인C_s5_판매자서비스이용료.py | 38 | 0 | 0 | 레인C s5: 판매자서비스이용료(윙) 청구 조건 대조 — 'KB §1-2: 배송비 뺀 월 매출 100만 원 이상 → 월 55,000(VAT 포함) 1회 |  |
| output/_조사_261117_쿠팡수수료산출/레인C_s5b_서비스이용료_기준탐색.py | 62 | 0 | 0 | 레인C s5b: 판매자서비스이용료 '월 매출' 기준 칸 찾기. 달 배정: 30%·100% 회차 = 기간 시작 달 · 70% 회차 조각 = 그 앞 달(앞 달 청구가 |  |
| output/_조사_261117_쿠팡수수료산출/레인C_s6_카테고리표_기초.py | 99 | 0 | 1 | 레인C s6: '카테고리ID → 비율' 표의 기초 칸 모으기 (새 조회 없음 · 파일 읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/레인C_s7_비율표_합치기.py | 46 | 0 | 0 | 레인C s7: AI 판정(Fee-Table 행 고르기 · 원문 비율 안 보고 정함)과 원문 비율을 합쳐 '카테고리ID → 비율' 표를 만든다. |  |
| output/_조사_261117_쿠팡수수료산출/레인C_s8_M3F_대조.py | 65 | 1 | 1 | 레인C s8: '카테고리ID → 비율 표'(레인C_카테고리ID_비율표.csv)로 판매수수료 미리 계산을 다시 돌려 계정×달 대조(D-235). | predict(d) |
| output/_조사_261117_쿠팡수수료산출/레인D_RG광고공제.py | 51 | 0 | 0 | 레인 D — 로켓그로스 광고비가 어느 정산 줄에서 얼마씩 빠지는지(장부 DB 읽기 전용). | main(acc, start, end) |
| output/_조사_261117_쿠팡수수료산출/레인D_광고공제_전계정.py | 87 | 0 | 0 | 레인 D — 광고비 공제 규칙 전 계정 검사(장부 DB 읽기 전용). | week_of(d); main(); cumulative(daily, ded, wing_ad) |
| output/_조사_261117_쿠팡수수료산출/레인D_광고비보고서_대조.py | 133 | 0 | 0 | 레인 D — 일별 광고비 정산내역 보고서(광고센터 내려받기) × 장부 DB 로켓그로스 광고 공제 대조(읽기 전용). | read_reports(paths); week_mon(d); main(); rep_days(rep) |
| output/_조사_261117_쿠팡수수료산출/레인D_예정안정성.py | 83 | 0 | 0 | 레인 D — 쿠팡 '정산 예정' 값이 언제 굳고, 마지막 예정 값이 실제 지급액과 얼마나 맞는지(장부 DB 읽기 전용). | d(s); main() |
| output/_조사_261117_쿠팡수수료산출/레인D_윙광고공제_월대조.py | 119 | 0 | 0 | 레인 D — 윙(판매자배송) 광고비 공제 월 대조 (재현용 · 읽기만). | load_nonrod(ad_dir); load_deductions(db_path); compare(nr, ded); main() |
| output/_조사_261117_쿠팡수수료산출/레인E_s1_탐색.py | 47 | 0 | 0 |  | q(c, sql, *a); main() |
| output/_조사_261117_쿠팡수수료산출/레인E_s2_RG취소줄.py | 118 | 0 | 0 | 레인 E s2 — 로켓그로스 판매수수료 리포트의 '주문 정산취소' 줄 정규화 산식 검산. | half_up(num, den); i64(s); main() |
| output/_조사_261117_쿠팡수수료산출/레인E_s2b_RG부분취소_끝전.py | 125 | 0 | 0 | 레인 E s2b — 로켓그로스 '부분 취소' 줄 끝전 규칙 찾기 + 정산대상액 칸 관계. | half_up(num, den); i64(s); fee0(P, q, cp, r); main(); vat_rules() |
| output/_조사_261117_쿠팡수수료산출/레인E_s3_윙환불.py | 117 | 0 | 0 | 레인 E s3 — 윙(판매자배송) 반품·취소·환불이 정산에 찍히는 방식 검산. | half_up(num, den); i64(s); main() |
| output/_조사_261117_쿠팡수수료산출/레인E_s3b_윙환불회차.py | 46 | 0 | 0 | 레인 E s3b — 윙 주문상세 '환불' 줄(구매확정 뒤 환불)의 회차: 원 판매 줄의 지급 단계·날짜 vs 환불 줄 지급 단계·날짜 · 부분/전량(수량 절댓값) | main() |
| output/_조사_261117_쿠팡수수료산출/레인E_s4_RG물류비환불.py | 97 | 0 | 0 | 레인 E s4 — 로켓그로스 반품 시 입출고비·배송비 '정산취소'(환불) 줄 정규화 산식 검산. | i64(s); load_cost(fn, amt_col, extra); check(p, name, d); main() |
| output/_조사_261117_쿠팡수수료산출/레인E_s5_반품조회_귀책배송비.py | 83 | 0 | 0 | 레인 E s5 — 윙 반품 조회 원자료(검증 원자료 json 'returns')로 귀책·반품배송비 산식 확인. | main() |
| output/_조사_261117_쿠팡수수료산출/레인E_s5b_반품배송비_규칙대조.py | 35 | 0 | 0 | 레인 E s5b — 윙 구매확정 전 반품의 '반품배송비 수입'(상품 줄 없는 배송비 줄) 예측 규칙 대조. | main() |
| output/_조사_261117_쿠팡수수료산출/레인E_s6_계정달_검산.py | 85 | 0 | 0 | 레인 E s6 — 반품·취소 산식의 계정×달(2026-09까지) 100원 이상 칸(D-235) 검산. | half_up(num, den); i64(s); cost(fn, col, name); main() |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/A/a0_엑셀읽기.py | 25 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/A/a3_3PM_채권대조.py | 26 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/A/a4_매출내역F_대조.py | 51 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/A/a5_세이버구독료.py | 29 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/A/a6_무료줄_세이버.py | 60 | 0 | 0 |  | scan(fn, cols, cost) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/A/a7_무료줄_옵션세이버.py | 46 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/A/a8_무료줄_옵션순서.py | 52 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/A/a9_신상품무료_규칙시험.py | 40 | 0 | 0 |  | load(fn, fcol, extra) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/B/b0_엑셀항목.py | 15 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/B/b3_회차검산.py | 219 | 0 | 0 | 묶음 B 회차 검산(읽기 전용) — 장부 시험 DB(장부_2차.sqlite) pay_round·account_entry·order_line·order_pay. | w(name, head, rows); r7(x); main() |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/C/c0_엑셀항목.py | 14 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/C/c1_difpick_윙줄.py | 10 | 0 | 0 | Difpick 윙 지급 줄 덤프(쿠팡지급내역 json · 읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/C/c2_difpick_대조.py | 61 | 0 | 0 | Difpick 윙 광고 공제 재대조(읽기만) — T-90 6절 인계. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/C/c3_광고json_스캔.py | 75 | 0 | 0 | 광고 정산 json 전수 스캔(읽기만) — 항목 63·64·65·66·67·68·69·71·72 발생·산식 판정 근거. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/C/c4_조정줄_부가세.py | 37 | 0 | 0 | 광고 json 조정 줄(68 promotionAdjustment · 69 billableAdjustment · adType None) 목록 + 부가세 일별 반올림 검사(읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/C/c5_세금계산서_대조.py | 45 | 0 | 0 | 73 광고 세금계산서·71 리테일 광고(ADB) — 매입세금계산서 json vs 광고 정산 json(읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/C/c6_신규02_추가공제.py | 44 | 0 | 0 | 신규-02 로켓그로스 totalAdditionalDeductionAmount(추가 공제 합) 구성 검사(읽기만 · 원천 쿠팡지급내역 *_로켓그로스.json 전 계정). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/C/c6b_추가공제_부분합탐색.py | 23 | 0 | 0 | 신규-02: totalAdditionalDeductionAmount = 어떤 내역 칸들의 합인지 부분집합 전수 탐색(읽기만 · 전 계정 RG 줄). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/C/c7_광고공제_원천달대조.py | 66 | 0 | 0 | 61·62·70 — 광고 공제(원천 쿠팡지급내역) vs 광고 json 달 합 · 전 계정 · 지급 순서 누적(D-289 ②) (읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/C/c8_RG_월경계.py | 29 | 0 | 0 | 70 (나) 월경계 이동 검사 — RG 달 끝 누적 잔차(공제 − json)가 그 달 마지막 며칠 광고(일별 청구가능×1.1 일별 반올림)와 같은지(읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/C/c9_difpick_보고서_판매방식.py | 46 | 0 | 0 | Difpick 매출 성장 광고 보고서(상품 단위 xlsx)로 날짜별 판매방식(3P=윙 / RG) 광고비를 나눠 윙 70% 줄 공제와 비교(참고 · 읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/D/s1_RG지급칸_발생스캔.py | 16 | 0 | 0 | 묶음 D s1 — 로켓그로스 지급내역 json 전 계정 칸별 발생(0 아닌 줄 수·합) 스캔. 읽기만. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/D/s2_CFS조정_53.py | 37 | 0 | 0 | 묶음 D s2 — 53 CFS 비용 조정(totalCfsFeeAdjustment) 줄 전부: 상세 합 대조 · 지급식 안 위치(항등식) 확인. 읽기만. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/D/s3_CFS조정_비용리포트대조.py | 29 | 0 | 0 | 묶음 D s3 — 53 CFS 비용 조정 상세(인식일 × 비용 종류 reconciled…WithTax)를 장부 DB 비용 리포트 줄(같은 계정·같은 발생일 순액 × 1.1)과 대조. 읽기만. | net(acct, kind, day) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/D/s4_서비스이용료_회차.py | 43 | 0 | 0 | 묶음 D s4 — 17·신규-19 판매자서비스이용료: 윙 지급 json 전 계정 30%(월) 줄별 이용료 vs 그 달 판매액 기준(100만) — 회차 규칙 후보 시험. 읽기만. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/D/s5_이용료_지급일별.py | 31 | 0 | 0 | 묶음 D s5 — 이용료가 30% 줄 지급일(그 달 줄 M)에 붙었는지 지급일별 집계 + 미청구 사유(그 줄 남는 돈 < 55,000) 분리. 읽기만. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/D/s6_이용료_이월모형.py | 47 | 0 | 0 | 묶음 D s6 — 판매자서비스이용료 회차 모형 시험(신규-19). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/D/s7_밀크런_공제대조.py | 47 | 0 | 0 | 묶음 D s7 — 59·60 밀크런: 밀크런 내역 엑셀(검증자료/광고/{계정}_밀크런_YYYYMM.xlsx) 달 합(총 합계금액 + 취소수수료) | num(v) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/E/e_s1_칸목록.py | 14 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/E/e_s2_발생스캔.py | 201 | 0 | 0 |  | acc_of(name); add(item, src, acc, period, amt, n); P(*x) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/E/e_s3_윙판매식.py | 157 | 0 | 0 |  | P(*x); num(v) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/E/e_s3b_칸나누기.py | 99 | 0 | 0 |  | num(v) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/E/e_s4_사건형.py | 223 | 0 | 0 |  | P(*x); acc_of(name); r_half(x); wcsv(name, head, rows) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/E/e_s5_라이브회차_반품_리뷰.py | 90 | 0 | 0 |  | P(*x) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f00_엑셀읽기.py | 16 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f01_구조보기.py | 19 | 0 | 0 |  | shape(o, d, maxd, key) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f02_칸목록.py | 20 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f03_db.py | 7 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f03b_db.py | 5 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f04_RG파일칸.py | 20 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f05_발생스캔_지급.py | 61 | 0 | 0 | F 묶음 발생 스캔 ① — 쿠팡지급내역(윙·로켓그로스) + 정산현황 원문(조회·예정). 읽기만. | rg(a, src, d, sd, ps, pe, ratio); kst(s) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f06_RG등식.py | 27 | 0 | 0 | RG 지급 줄 등식: totalAdditionalDeductionAmount = Σ 칸 × 부호 · final = payable − additional ? 원 단위 검산. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f07_RG최종등식.py | 17 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f08_RG물류비등식.py | 22 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f09_이월규칙_윙등식.py | 50 | 0 | 0 | 82 이월 공제 규칙 시험 + 이월↔다음 회차 Last 짝 · 윙 지급 줄 등식(18·19·25·26). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f10_윙예외줄.py | 12 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f11_월렛.py | 14 | 0 | 0 |  | sh(o, d) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f12_검증자료.py | 18 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f13_빠른정산정보.py | 9 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f14_대출비율.py | 20 | 0 | 0 | 26 성장 대출(윙)·80 MCA(RG) — tellace83 줄별 상환액 vs 지급가능·대상액 비율(규칙 탐색). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f15_세금계산서구조.py | 8 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f16_세금계산서스캔.py | 39 | 0 | 0 | 84·85·86 세금계산서 발생 스캔 — 월자료 json 전체. 읽기만. | cat(t) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f17_영중소_대조.py | 26 | 0 | 0 | 85 쿠팡페이 3P_영중소(세금계산서) ↔ 장부 '우대수수료 환급'(윙 별도 입금) 계정·월 대조. | m(a) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f17b_영중소_달밀기.py | 21 | 0 | 0 |  | sh(ym, k) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f18_RG판매수수료_줄검산.py | 51 | 0 | 0 | 35~38 로켓그로스 판매수수료 파일 줄 검산 + 파일별 합. 읽기만 · openpyxl read_only · 한 프로세스. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f19_이월짝.py | 29 | 0 | 0 | 82 이월(CarryOver) 금액이 같은 계정 뒤 회차 LastSettlementUnpaid 로 같은 금액 다시 나오는지(짝) + 달 경계 판정. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f20_이월추적.py | 12 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f21_이월_기간짝.py | 30 | 0 | 0 | 82 이월: 회차 이월액(CO, 그 줄 기간) ↔ 뒤 회차 cfsDeductionDetails(원래 기간별 회수액) 기간 단위 짝. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f22_부가세구조.py | 11 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f23_부가세요약.py | 20 | 0 | 0 | 87 부가세 신고내역 — 검증자료 rg_vat·wing_vat 월 합(결제수단별) 발생 스캔. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f24_빠른정산_남은몫.py | 32 | 0 | 0 | 18·19·83 빠른정산: 그 줄 최종액이 0(남은 몫 전부 가져감)인지 · 0 아니면 빠른정산 잔액 한도(원문 필요). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/F/f25_RG합_지급대조.py | 39 | 0 | 0 | 35~38 회차 대조: 판매수수료 파일 합(F_35_38_RG파일별합.csv) ↔ 쿠팡지급내역 RG 줄 total*(원 단위). | tsum(s, typ) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/G/g1_3PM_회차.py | 16 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/G/g2_남은76598.py | 16 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/G/g3_금액찾기.py | 11 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/G/g4_배송비_확인필요.py | 17 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/G/g5_고아배송비_반품조회.py | 26 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h1_윙줄공식.py | 36 | 0 | 0 | T-104 ② 윙 줄 공식 최종 = paid (+보류해제 pending) − totalDeduction · 어긋남 줄 찾기 (장부_4차 · 읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h2_윙원천_추가지급.py | 49 | 0 | 0 | T-104 ② 원천 윙 json 전체(Difpick 포함)에서 줄 공식 검산 + 추가지급 줄(기간=정산일 하루·정산대상 0) ↔ 검증자료 additional 대조 |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h3_RG광고_월이동.py | 57 | 0 | 0 | T-104 ④ 9/30 광고 → 10/1~4 지급 줄 이동 줄 단위 확인 (원천 파일만 · 읽기만) | vat(acc, d1, d2) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h3b_끝전방식.py | 39 | 0 | 0 | T-104 ④ 보충: RG 광고 공제 끝전 방식 비교 — (a) 일별 ×1.1 반올림 합 (b) 줄 기간 billable 합 ×1.1 반올림 (c) 캠페인·일 줄마다 ×1.1 반올림 합 | calc(acc, a, b) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h4_R7_RG70끝전.py | 45 | 0 | 0 | T-101 R7 · 신규-09: RG 주정산 줄(order_pay stage=주정산) 합 → pay_round 70%·30% payable 대조, 70% 끝전 방식 비교 (장부_4차 · 읽기만) | meth(L) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h4b_R7_추가방식.py | 33 | 0 | 0 | T-101 R7 보충: 묶음 키(줄·주문·주문+옵션·주문+옵션+거래·옵션·일자+옵션) × 끝전(70% 반올림/내림/올림 · 30% 반올림/내림/올림 후 70%=나머지) 전수 비교 |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h4c_R7_구성별.py | 37 | 0 | 0 | T-101 R7 보충2: 구성 칸별 70% 끝전(판매가·할인·수수료 따로 반올림/내림) × 묶음 키 |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h4d_R7_단가.py | 30 | 0 | 0 | T-101 R7 보충3: 수량 단가 기준(단가×0.7 끝전 × 수량) · 줄/주문+옵션 | unit(v, q, f) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h5_R8_윙환불회차.py | 35 | 0 | 0 | T-101 R8 · 신규-08·10: 윙 주문상세(판매·환불) × order_pay → (계정·기간) Σsettle vs pay_round 윙 70%(또는 100%) target (장부_4차 · 읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h6_CFS누적.py | 33 | 0 | 0 | T-101 51·52: RG 원천 줄에서 미납 CFS(totalLastSettlementUnpaidCfsDeductionAmount)·과거 CFS(totalPastCfsDeductionAmount) 흐름 — 계정별 지급일 순 (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h6b_CFS이월짝.py | 27 | 0 | 0 | T-101 51·52 보충: CFS최종 = CFS 9칸 + 미납U + 과거PC + 조정 − 이월CO 검산 · 계정별 지급일 순 누적(ΣCO 생긴 것 − ΣU 거둔 것) (원천 RG json · 읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h6c_미납과거_잔액.py | 25 | 0 | 0 | T-101 51·52 보충2: 잔액 B = Σ(−과거PC) − Σ미납U (계정별 정산일 순). 과거 CFS 로 뺀 금액이 뒤 줄 미납 CFS 로 다시 붙는지·0 으로 돌아오는지 |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h7_신규20_보상달.py | 31 | 0 | 0 | T-104 ⑩ 신규-20: 재고-손실-보상 파일(보상 리포트) 줄의 발생일 달 ↔ 그 파일이 붙는 RG 지급 줄 기간 달 · 금액 대조 (장부_4차 · 읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h8_22_보류해제짝.py | 32 | 0 | 0 | T-101 22 (짝 = 해제 줄 기간 끝 = 원 줄 기간 끝 · 해제 pending = 원 줄 최종액 · 원 줄 상태 표시): 윙 보류 해제 100% 줄(정산대상 0 · pending>0) ↔ 앞 줄 pendingAmount(보류된 금액) 짝 — 단독·같은 기간 합·여러 줄 합 (원천 윙 json · 읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/H/h8b_22_계정합.py | 15 | 0 | 0 | T-101 22 보충: 계정별 Σ해제액(보류 해제 줄 pending) vs Σ보류 줄 최종액(지급상태 PENDING · 정산대상 ≠0) · 해제 지급일 묶음별 합 대조 (원천 윙 json) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/I/i1_미납광고_줄.py | 45 | 0 | 0 | ③ 미납 광고 — 4계정(ski1121·theirumlab·k2min1201·91white) 지급 줄 원문(읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/I/i2_예정분_차이분포.py | 41 | 0 | 0 | ⑤ 48 반출비 · 신규-06 RG 부분 취소 VAT — 예정(규칙) 값 vs 쿠팡 확정(원문) 값 차이 분포 (읽기만 · T-95 결과 파일 재집계). | diff(r) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/I/i3_이용료_기준칸.py | 79 | 0 | 0 | ⑥ 판매자서비스이용료 기준 칸 — 판매액 vs 쿠폰 뺀 매출 · 윙만 vs 윙+로켓그로스 · 가전 500만(7.8% 줄 = 가전 추정) (읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/I/i4_이용료_갈린달.py | 38 | 0 | 0 | ⑥ 보강 — 판매액/쿠폰 뺀 매출 후보가 갈린 계정: ① 결제완료 달 vs 구매확정 달 기준 합 ② 그 달 30% 줄 뒤 모든 윙 줄(남는 돈·이용료) (읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/I/i5_이용료_세금계산서대조.py | 72 | 0 | 0 | ⑥ 판매자서비스이용료 기준 칸 — 정답 = 매입 세금계산서 '판매수수료 판매자서비스이용료' 발행 달(회차 지연·이월과 무관) (읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/I/i6_이용료_가전분리.py | 46 | 0 | 0 | ⑥ 보강 — 가전/컴퓨터/디지털 500만 분리 후보: 윙 매출내역 수수료율로 가전 추정(카테고리 ID 없음) · 정답 = 매입 세금계산서 이용료 발행 달 (읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/I/i7_CFS조정_다름4칸.py | 38 | 0 | 0 | ⑦ 53 CFS 비용 조정 '다름' 4칸 — 비용 리포트 원문 줄을 날짜 칸(발생일·매출인식일)·거래유형·파일별로 합해 조정 상세 칸과 맞는 묶음 찾기 (읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/I/i8_CFS조정_매출인식일_전체.py | 42 | 0 | 0 | ⑦ 보강 — 53 조정 상세 147칸 전부를 '비용 리포트 매출인식일 순액 × 1.1(부호 그대로)'로 다시 대조 (읽기만 · s3 = 발생일 기준이었음). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/I/i9_freewin7777_재입고.py | 51 | 0 | 0 | ⑩ 47 freewin7777 반품재입고비 +800 원문 확인 — 2025-11~2026-01 줄 전부(파일·행·발생일·매출인식일·판매가·무료·비용) + 무료 20개 순서 후보 2개 시험 (읽기만). | run(name, dkey) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_00_키목록.py | 13 | 0 | 0 | RG·윙 지급내역 키 목록·리스트형 칸 표본 (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_01_판매조정_덤프.py | 16 | 0 | 0 | 41: 판매조정·마이너스 공제 줄 덤프 (계정별 정산일 순) — 읽기만 |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_02_판매조정_식.py | 33 | 0 | 0 | 41: ① SA = −Σ det.paymentAmount (줄 단위) ② 마이너스일 X(100%) 계정 합 vs Σneg ③ 줄 payable − Σ음수일 몫 (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_03_타임라인.py | 20 | 0 | 0 | 41: 계정별 정산일 순 타임라인(모든 줄) + 음수일 이벤트 — 읽기만. 인자 = 계정 아이디들 |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_04_마이너스공제_시점.py | 50 | 0 | 0 | 41: 마이너스 공제(neg) 시점·한도 규칙 시험 (읽기만) | sim(rule, L, acs) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_05_마이너스공제_누적.py | 43 | 0 | 0 | 41: 마이너스 공제 누적 대조 — ① 누적 neg ≤ 누적 X(정산일 전 음수일) 위반 줄 ② 한도 안 걸린 줄(fin>0)에서 |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_06_마이너스공제_계정차.py | 37 | 0 | 0 | 41: 계정별 ΣX(음수일 100%) − Σneg 남은 차이의 원인 분류 (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_07_이월_달끝줄.py | 36 | 0 | 0 | 82: R-CO 불일치 줄(F_82 25줄) 구성 칸 덤프 + 같은 계정 같은 정산일 다른 줄 (읽기만) | show(r, mark) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_08_이월규칙_변형.py | 40 | 0 | 0 | 82: 이월 규칙 변형 시험 — 물류비 합 fees = FinalCfs + CO |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_09_구독조각_반례.py | 24 | 0 | 0 | 82: 달 끝 70% 줄에서 세이버 구독료(sub)가 일부만 빠진 줄(0<sub<월액) — 이월(CO)이 '넘어간 조각'만큼 생긴 줄 vs 안 생긴 줄 (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_10_구독조각_구성.py | 15 | 0 | 0 | 82: j1_09 의 11줄(fees=pay−add · 구독 조각이 뒤 30% 줄로 감) 물류비 구성(9칸·미납·과거·조정)과 과거 상세 (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_11_CFS원기간짝.py | 48 | 0 | 0 | 51·52: 원 기간(origin) 단위 짝 — 밀어낸 돈 = 그 줄의 과거 CFS(−Past, 상세에 '받을 줄' 기간) + 그 줄 이월(CO) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_12_음수잔액_분해.py | 42 | 0 | 0 | 51·52: H 잔액 B(t)=Σ(−Past+CO−Last)(정산일 ≤ t) 를 원 기간 단위로 분해 (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_13_줄없는주_판매확인.py | 18 | 0 | 0 | 51·52: j1_12 의 '그 주 지급 줄 없음' 원 기간에 로켓그로스 판매(order_line 인식일)·물류비 비용(product_cost 발생일)이 있었는지 — 장부_4차 (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_14_음수일_장부대조.py | 30 | 0 | 0 | 41: 음수일 X(salesAdjustmentDetails.payableAmount) ↔ 장부 order_line(로켓그로스 판매수수료) 그날 Σ정산금액(settle, 인식일 기준) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j1_15_음수일_몫끝전.py | 18 | 0 | 0 | 41: 음수일 몫 끝전 — 70% 줄 paymentAmount = X×0.7 사사오입? 30% 줄 = X − 70% 몫? 100% 줄 = X? (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j2_0_캐시.py | 42 | 0 | 0 | j2 0단계: RG 판매수수료 엑셀(주정산·최종액·월정산) 원 줄 → j2_rg.sqlite 캐시 (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j2_1_대조.py | 75 | 0 | 0 | j2 1단계: 엑셀 원 줄(주정산 파일) ↔ 쿠팡지급내역 70% totalPayableAmount 대조 · 묶음×반올림 방식 시험 (읽기만·정수 연산) | r_hu(v, k); r_ha(v, k); r_he(v, k); r_fl(v, k); r_ce(v, k); r_tr(v, k); r_hd(v, k) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j2_2_코드검산.py | 50 | 0 | 2 | j2 2단계: 엑셀 원 줄 정산대상액 → 지금 코드 payout.payout_amount(RG) 그대로 계산 ↔ 쿠팡지급내역 70%·30%·100% (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j2_3_최종액_월정산.py | 30 | 0 | 2 | j2 3단계: 최종액(48)·월정산(12) 판매수수료 엑셀 ↔ 쿠팡지급내역 30%·100% (읽기만 · 지금 코드 payout 규칙) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j3_01_보류목록_덤프.py | 22 | 0 | 0 | j3 22 보충: 검증자료 pending.pendingReports 칸 목록·덤프 + 윙 지급내역 줄 키 목록 (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j3_02_윙해제줄_덤프.py | 15 | 0 | 0 | j3 22: 보류목록 있는 계정의 윙 줄 중 해제 줄(정산대상 0·pending>0) · '보류해제지급' 차감 줄 · PENDING 줄 덤프 (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j3_03_22_해제짝.py | 65 | 0 | 0 | j3 22 보충: 윙 보류 해제 줄(정산대상 0 · pending>0) ↔ 보류 원천 짝 (원천 윙 json + 검증자료 pending 보류목록 · 읽기만) | acc_of(p, suf) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j3_04_22_보류목록식.py | 27 | 0 | 0 | j3 22: 보류목록(검증자료 pending.pendingReports)만으로 해제액 예측 — 예측액 = P 줄 finalPaymentAmount(>0) + 모든 줄 '보류해제지급' 공제액 · 해제 줄(정산대상 0) 자체 항목은 뺌 |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j3_04b_22_ski보류목록.py | 24 | 0 | 0 | j3 22: ski1121 — 윙 해제 줄 ↔ 보류목록 항목 (항목 자체 = 해제 줄인지 · 06-16 해제 = P 항목 최종액인지) (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j3_05_17_예정확정시점.py | 76 | 0 | 0 | j3 신규-17: 정산예정기록.jsonl 수집일별 예정 줄 ↔ 쿠팡지급내역 json 확정 줄 — 값이 언제 바뀌고 언제 확정값과 같아져 굳는지 (읽기만) | key(acc, ch, r) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j3_06_17_어긋남칸.py | 44 | 0 | 0 | j3 신규-17: ① 마지막 예정 수집 → 정산일 간격별 어긋남 비율 ② 어긋남 줄 · 정산일 1~4일 전에 바뀐 줄의 칸별 차(마지막 예정 줄 vs 지급내역 확정 줄 · 같은 지급일 묶음 합 포함) (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j3_06c_17_바뀐칸.py | 34 | 0 | 0 | j3 신규-17: 예정 줄 값이 바뀐 순간(앞 수집 → 뒤 수집)의 칸별 차 · 바뀐 달력 날짜 (같은 키·수집일 = 마지막 실행) (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j3_07_29_추가지급.py | 41 | 0 | 0 | j3 29: 추가지급(검증자료 additional.reports) ↔ 윙 지급 줄('기간 = 정산일 하루' · 정산대상·paid·pending 0) ↔ 정산예정기록 첫 등장 · 같은 날 다른 지급 줄 (읽기만) |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j3_07b_29_달력B.py | 25 | 0 | 0 | j3 29: 검증자료 calendar 의 '[추가정산]' (transactionCycleCode B) 항목 전부 ↔ additional 추가지급 ↔ 윙 하루 줄 (읽기만) | bdays(a, b) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j4_m0_밀크런_흐름.py | 36 | 0 | 0 | j4 항목1: 계정별 밀크런 엑셀 줄(픽업일·정산번호·총합계) vs RG 지급 줄(정산일·기간·비율·지급가능·밀크런 공제·breakdown) 시간순 덤프. | acc_of(p, suf) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j4_m1_밀크런_달묶음.py | 21 | 0 | 0 | j4 항목1-1: 계정×픽업달 밀크런 합(엑셀 총 합계) vs RG 밀크런 공제 줄 순서 — 공제 줄을 순서대로 누적해 달 묶음과 원 단위로 맞는지(FIFO). | key(r) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j4_m2_밀크런_FIFO.py | 57 | 0 | 0 | j4 항목1-2: 밀크런 '픽업달 묶음' FIFO 대조 + 계정×묶음 공제 시작 창(L, U]. | okey(r); mend(ym) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j4_m3_밀크런_규칙시험.py | 119 | 0 | 0 | j4 항목1-3: 밀크런 공제 회차 규칙 시험(원 단위). | okey(r) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j4_s1_이용료_회차시험.py | 71 | 0 | 0 | j4 항목2: 판매자서비스이용료 공제 회차 규칙 시험(원 단위 · 읽기만). | ded(r, name); okey(r) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j4_s2_이용료_누적.py | 40 | 0 | 0 | j4 항목2-2: 계정별 이용료 누적 — Σ실제 공제(윙 차감 사유) vs 55,000 × 청구 달 수(세금계산서 정답) · 30% 줄 정산일마다 누적 차(밀림) 경로. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j4_s3_이용료_달배정.py | 48 | 0 | 0 | j4 항목2-3: 청구 달(세금계산서 정답)마다 55,000 을 실제 공제 줄에 FIFO 배정 → 그 달 30% 줄 정산일(m30) 대비 완료 날짜(제때·늦음·이르게) · 늦은 달이 몰린 날짜. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j4_w1_월렛_칸대조.py | 44 | 0 | 0 | j4 항목3-1: 월렛 DEPOSIT(검증자료 json wallet) ↔ 그날 RG 지급 줄(쿠팡지급내역 json · 정산일 = 입금일 · 기간 ∈ settlementGroupKeys) 칸별 원 단위 대조. | acc_of(p, suf) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/J/j4_w2_월렛_차이분류.py | 33 | 0 | 0 | j4 항목3-2: 월렛 DEPOSIT 차이(Σ그날 RG 최종 − amount) 원인 분류 — 같은 (계정·입금일·그룹키) DEPOSIT 여러 건은 합산. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k1_윙부족분.py | 119 | 0 | 1 | 항목 1 — 61 윙 광고 부족분 행선지. 원천 윙 json + 일별 SELLER 몫(xlsx > json RG 없는 달). | own_of(L, dd, km); known_months(acc, AJ, cover); simulate(Ls, dd, km, room_mode); L_none(Ls); main() |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k1b_합풀.py | 24 | 0 | 1 | 가설: 광고 미공제 잔액 = 계정 하나(윙+RG 합) · 지급일 순 누적 공제 = 누적 청구(어느 날까지) 인가. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k1c_분리풀.py | 25 | 0 | 1 | 윙 줄 누적 공제 vs SELLER 누적 청구 · RG 줄 누적 공제 vs ROCKETGROWTH 누적 청구(따로) — 줄마다 '누적 = D일까지 + 나머지'. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k1d_미공제분해.py | 33 | 0 | 1 | 윙 70% 줄 '기간끝 누적 청구 − 누적 공제'(미공제)가 그 기간 어느 날(들) SELLER 청구와 같은지 · 캠페인 줄 단위 부분합도 시험. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k1e_누적보기.py | 22 | 0 | 1 | 윙 줄 누적 보기(일별 SELLER = daily_split) — 줄마다 '기간끝까지 누적 청구 − 누적 공제'(미공제)·여유남음. | cumto(pe) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k1f_30줄규칙.py | 41 | 0 | 1 | 규칙 R2 시험 — 윙 'M월 30% 줄 광고 공제 = M월 SELLER 청구 합 − M월 매출기간 70%(100%) 줄 광고 공제 합 + 앞 달에서 남은 몫'(여유 안에서). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k3a2_RG기간합.py | 34 | 0 | 1 | 항목 3-a(68) RG 지원금 계정 — RG 줄을 매출기간별(70%+30%+100%)로 묶어 그 기간 일별 청구(json ×1.1 · 섞인 달은 전부 RG 로 가정 = '섞임' 표시)와 대조. | rnd(x); rgday(d) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k3a3_달합.py | 21 | 0 | 1 | 항목 3-a(68) — 지원금 계정마다 매출달(줄 시작일 달)별 광고 공제 합 vs 광고 json 채널 청구(totalFinalAmount) · 앞뒤 달 포함 · 누적차. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k3a_지원금목록.py | 14 | 0 | 1 | 항목 3-a(68) — 광고 json items 에서 지원금(promotionAdjustment ≠ 0) 줄 목록 + 그 달 summary(nonRod/RG) + 일별 보고서 덮는지. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k3a_지원금줄.py | 62 | 0 | 1 | 항목 3-a(68) — 지원금 있는 (계정,달)마다 그 달·다음 달 윙/RG 지급 줄과 일별 청구(×1.1 일별 반올림) 대조 덤프. | rnd(x); day_val(acc, d); span(acc, a, b, ch) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k3b_상품배분.py | 68 | 0 | 1 | 항목 3-b(신규-01) — 매출 성장 광고 보고서(옵션 단위) vs 광고 json(날짜×캠페인) · 일별 광고비 정산 보고서(배송유형). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k3c2_67_신규02.py | 46 | 0 | 1 | 항목 3-c 보조 — ⑴ 67 청구식: 일별 광고비 정산 보고서(쿠팡 원문 xlsx) 날짜×배송유형 '청구 가능 광고비' 합 vs 광고 json 그 날 billable 합, |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k3c3_부가세끝전.py | 29 | 0 | 1 | 항목 3-c 보조 — 일별 보고서 날 줄 부가세 끝전 규칙 찾기: 후보 A 날 청구가능×10% 사사오입 · B 캠페인별 ×10% 사사오입 합 · C 캠페인별 버림 합 · D 캠페인별 올림 합 · E 캠페인별 사사오입(음수 대칭). | rh(x); flush(day, camps) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k3c4_집계.py | 35 | 0 | 0 | 항목 3-c 집계 — k3c_RG기간합_xlsx.txt · k3a2_RG기간합.txt(지원금 RG 계정)에서 매출기간(70%+30%+100% 묶음) 일치 수 세기. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k3c6_RG줄_전계정.py | 55 | 0 | 1 | 항목 3-c — 전 계정 RG 매출기간(70%+30%+100% 묶음)별 광고 공제 vs 그 기간 RG 일별 청구(xlsx > json 채널 1개 달 ×1.1 일별 사사오입 대칭). | rnd(x); rgday(acc, d) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k3c7_창밀림.py | 39 | 0 | 1 | 항목 3-c — '다름'·'70% 줄 공제 0' RG 기간이 매출기간을 며칠 밀린 창 [시작+a, 끝+b](a,b ∈ −14..14)의 RG 일별 합과 원 단위(±2) 맞는지 탐색. | rnd(x); rgday(acc, d) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k3c8_RG달합_전계정.py | 38 | 0 | 1 | 항목 3-c — 전 계정 RG 매출달(줄 시작일 달)별 광고 공제 합 vs 광고 json rocketGrowth totalFinalAmount (2025-11~2026-09 · 끝난 달). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k4_월경계.py | 62 | 0 | 1 | 항목 4 — RG 월 경계 이동: 월말 E(6/30·7/31·8/31·9/30·10/31)마다 전 계정 '…~E' 줄과 'E+1~…' 줄 광고 공제를 | rgs(acc, a, b) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k5_미납판정.py | 59 | 0 | 1 | 항목 5 — D-309 ① 광고 미납 판정 '누적 청구 > 누적 공제 + 그 뒤 줄 지급가능 ≤ 0' 를 전 계정·전 달에 적용. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/K/k_common.py | 140 | 18 | 0 | K 묶음 공통 읽기(원천 파일만 · 읽기만). | acc_of(path, suffix); r_half(x); wing_lines(); rg_lines(); ad_json(); daily_xlsx(); daily_split(AJ, XL, cover); days(a, b) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l10_보관비_신상품.py | 32 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l11_보관비_S3.py | 34 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l12_부분취소_VAT.py | 103 | 0 | 0 |  | i64(s); hu(num, den) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l13_freewin_월정산무료.py | 20 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l1_무료줄_탐색.py | 22 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l20_s1_자료모으기.py | 123 | 0 | 0 | l20 s1 — T-77 ⑤ 윙 반품배송비 가설 H 시험용 자료 모으기(읽기만). | load_returns(p); load_settings(p); main() |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l20_s2_가설H_대조.py | 126 | 0 | 0 | l20 s2 — T-77 ⑤ 윙 반품배송비 가설 H 대조(건별 · 원 단위 차이 0 판정). | is_cond(t); predict(r); main() |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l2_계정일_무료비율.py | 14 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l3_단기창_상세.py | 21 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l4_계정시작.py | 34 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l5_신상품_경계.py | 24 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l6_신상품_대상.py | 48 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l7_규칙시험.py | 85 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l8_경계44.py | 16 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/L/l9_관리몫_새무료규칙.py | 84 | 0 | 0 |  | classify(d) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m1a_8계정_윙비율.py | 75 | 0 | 0 | 11-2·39-2: 상품조회(categoryId) 없는 8계정 윙 판매수수료 — 원문 주문상세(상품ID·상품명·옵션ID·서비스이용율)를 직접 읽어 | wfee(S, C, q, r) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m1c_AI판정_대조.py | 38 | 0 | 0 | 11-2·39-2: 8계정 처음 나온 상품의 AI 판정 비율(상품명만 보고 정함 · m1b) ↔ 원문 비율 · 미리 계산 오차(계정 최빈 → AI 판정). 읽기만. | wfee(S, C, q, r) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m2a_묶음옵션명.py | 16 | 0 | 0 | 건강식품 배송 불일치 옵션의 옵션명·단품가·실제 금액 보기(읽기만). |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m2b_묶음개당_규칙시험.py | 69 | 1 | 0 | 신규-03·04: 저가 전용할인 '개당 판매가' = 단품 판매가 ÷ 묶음 개수(옵션명 'N개') 규칙 시험. | bundle_n(name); apply_new(d, mode) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m2c_옵션별N_역산.py | 59 | 0 | 1 | 신규-03·04: 저가 1차 카테고리 배송 유료 줄에서 옵션마다 '개당 = 단품가 ÷ N' 의 N(1~200)을 거꾸로 찾음. | tval(row_c1, row_c2, size, price); nname(o) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m2d_표역산_변경시점.py | 86 | 0 | 0 | 신규-03·04: ① 옵션 N(묶음 개수)을 앞 달 원문에서 배워 다음 달 배송비 맞히기 ② 원문 유료 줄로 (2차×비용×사이즈×구간) 표를 거꾸로 만들기 | tv(row) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m2e_악세서리_대형2.py | 48 | 0 | 0 | 신규-03·04: ⓐ 기타 악세서리 같은 칸 두 값 — 옵션별로 갈리는지(옵션·등록상품·계정·3차 단서) ⓑ 배송 개별 사이즈 대형2·특대형 = 수량 × 표(개별 사이즈) 규칙 시험. 읽기만. | tv(c1, c2, size, price) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m2f_악세서리_양말표.py | 30 | 0 | 0 | 신규-03·04: 기타 악세서리 = 말단(양말류 vs 그 밖) 따라 표가 다름 시험 · 양말 표를 원문에서 거꾸로 만들기. 읽기만. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m2h_최종규칙_앞달표.py | 73 | 0 | 0 | 신규-03·04 최종 시험: 칸 = 2차 × 말단 categoryId(아는 것만) × 비용 × 사이즈 × 구간. | scr(r) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m3_s1_덤프.py | 46 | 0 | 0 | M3 s1 — 밀크런 엑셀 546개 전 줄 · RG 지급 json 밀크런 공제 줄을 csv 로 덤프(읽기만). | acct_of(stem) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m3_s2_범위대조.py | 84 | 0 | 0 | M3 s2 — 밀크런 범위 맞춘 대조(읽기만 · Difpick 제외). | num(v) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m3_s3_청구달배정.py | 151 | 0 | 0 | M3 s3 — 밀크런 '청구 달(=픽업달 = 매입 세금계산서 조회월)' ↔ 지급 줄 공제 배정(읽기만 · Difpick 은 참고로만 따로 셈). | mend(m); d(s); find_subset(cands, target, cap); dump(name, rows) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m3_s4_FIFO.py | 100 | 0 | 0 | M3 s4 — 밀크런 공제 = '청구 달(픽업달) 차례대로(FIFO) 갚기' 모형 검사(읽기만). | run(a, key) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m3_s6_항등식.py | 69 | 0 | 0 | M3 s6 — 밀크런 엑셀 줄 항등식(663줄 · Difpick 포함 전부 · 계정별 따로 셈) · 추가금/조정액 목록. 읽기만. | half_up(x) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m3_s7_단가.py | 166 | 0 | 0 | M3 s7 — 밀크런 발생금액 → 구간 A~T · 팔레트 수별 할인 · 취소 50% · 박스 단가 판정, 출고지×센터 → 구간 대응표 후보(읽기만). | disc(tb, p); tables_for(day); pallet_hits(amount, p, tbls, mult, use_disc) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m3_s7b_할인탐색.py | 29 | 0 | 0 | M3 s7b — LIGHT 줄 팔레트 할인율 탐색: (표 시기, 그 줄 팔레트 수, 같은 계정·출고지·픽업일 묶음 팔레트 합) 별로 맞는 할인율. 읽기만. | tb_of(day) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m3_s7c_구간일관성.py | 36 | 0 | 0 | M3 s7c — 출고지×센터 → 구간이 표 시기(2025-08 / 2026-08)·계정에 따라 바뀌는지(읽기만). 입력 m3_s7_줄판정.csv. |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/M/m3_s8_요약.py | 44 | 0 | 0 | M3 s8 — s4(FIFO) 결과를 계정 묶음으로 요약(Difpick 제외 · 읽기만). 사용: py -3.12 -X utf8 m3_s8_요약.py <OUT> |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/N/n0_항목.py | 15 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/N/n10_46항목표.py | 64 | 0 | 0 |  | row(*a) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/N/n2_지급칸_스캔.py | 78 | 0 | 0 |  | acct(fn); add(item, a, v) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/N/n3_주문상세_칸스캔.py | 27 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/N/n4_32_우대환급_영중소.py | 44 | 0 | 0 |  |  |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/N/n5_G끝전_ljung0622.py | 54 | 0 | 0 |  | half_up(num, den) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/N/n6_끝전규칙_전계정.py | 50 | 0 | 0 |  | hu_sym(num, den); hu_pos(num, den); P(*a) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/N/n7_RG취소VAT_차감식.py | 33 | 0 | 0 |  | hs(num, den) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/N/n8_RG취소VAT_누적차감.py | 32 | 0 | 0 |  | hs(v) |
| output/_조사_261117_쿠팡수수료산출/미확정_병렬/N/n9_검증자료_스캔.py | 25 | 0 | 0 |  |  |
| output/_통제_261118_밤작업/T106_본인차감판정/t106_check.py | 103 | 0 | 0 | T-106 검산 — 앱 코드 없이 원본 파일로 계정별 쿠팡 실지급 합을 다시 세고, 실행 결과(new_1115.json)·이전 결과(고친뒤_D319)와 대조. | raw_total(acct); latest_bundles(lines) |
| output/_통제_261118_밤작업/T106_본인차감판정/t106_check_이전_1118.py | 84 | 0 | 0 | T-106 검산 — 앱 코드 없이 원본 파일로 계정별 쿠팡 실지급 합을 다시 세고, 실행 결과(new_1115.json)·이전 결과(고친뒤_D319)와 대조. | raw_total(acct) |
| output/_통제_261118_밤작업/T106_본인차감판정/t106_run.py | 50 | 0 | 1 | T-106 실행 — T63 설정(11-15·output38)을 그대로 빌리고 입력 폴더만 바꿔 Account.run → 계정별 결과 json. | main() |
| output/_통제_261118_밤작업/T111/T111_tellace83/t111_b8.py | 41 | 0 | 5 |  | is_mv(v) |
| output/_통제_261118_밤작업/T111/T111_tellace83/t111_scope.py | 37 | 0 | 5 |  | is_mv(v) |
| output/_통제_261118_밤작업/엑셀갱신/s21_엑셀갱신_비교.py | 83 | 0 | 0 | 11-17 엑셀 vs 11-18 엑셀 '정산항목_산식' 비교 → 변경_보고.md 의 표 부분(_변경표.md). | load(path); ds(text); esc(s); main() |
| output/_통제_261118_밤작업/엑셀갱신/s22_갱신2차_적용.py | 353 | 0 | 0 | 산식 엑셀 2차 갱신 입력 만들기(D-313~D-318 · 묶음 J~N) — 2026-11-18 엑셀갱신 하위 세션. | P(no, col, mode, text); read(path); write(path, rows); main() |
| output/_통제_261118_밤작업/코드반영/d287_check.py | 69 | 0 | 3 | D-287 ② 실측 — 월 걸친 주의 로켓그로스 30% 줄 실제 지급일 vs (a) 코드 rg_payout_date(주 마감일 + 25영업일) | d(s); main() |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/__init__.py | 1 | 0 | 0 | coupang-analytics: 쿠팡 윙 판매통계 수집 + 검색 순위 추적. |  |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/account_suspend.py | 133 | 1 | 1 | 계정 정지(승인 반려) 감지 → 관리대장 계정아이디 칸 취소선 표기(가역) — 소유자 2026-11-11. | mark_suspended(account_id, vendor_code, out_dir, now); clear_suspended(account_id, out_dir); suspended_ids(out_dir); struck_accounts(rows, strike_grid); apply_strikes(client, sheet, rows, struck_now, unstrike, out_dir, log, dry_run) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/app_process.py | 269 | 0 | 0 | 앱·정산 프로그램 프로세스 제어 — D-010(소유자 2026-10-09). | settlement_watch_cmd(parent_pid, since); start_settlement_watch(log, since); transfer_login_cmd(retry, file); transfer_settle_cmd(parent_pid); start_transfer_settle(log, parent_pid); start_transfer_login(log, retry, file); mark_app_finished(done_file, pid); app_finished_normally(pid, done_file) 외 6 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/appconfig.py | 67 | 3 | 1 | 설정을 **프로젝트 루트의 config.json(보존 폴더)** 에 저장·관리 — 레지스트리(QSettings) 대체/병행. | load(); save(cfg); get(key, default); set(key, value); update(items); ensure_exists() |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/apppaths.py | 81 | 4 | 0 | 실행 기준 폴더 · 작업 디렉터리 · 설정 파일 경로 (.exe 배포 대응). | base_dir(); data_root(); config_path(); output_dir(); data_dir(); set_workdir() |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/browser.py | 712 | 7 | 4 | 실제 Chrome + CDP 제어 (쿠팡 Akamai 봇탐지 통과용). | find_chrome(); judge_suspended(has_unapproved_link, body_text); reap_orphan_chrome(data_dir); is_logged_in(url); class WingBrowser[show, to_front, hide, goto, authenticated …] |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/collector.py | 937 | 3 | 3 | 판매분석 상품별 리포트 자동 다운로드 + 파싱 (Q1). | class SalesFetchError; class InventoryFetchError; class VendorInventoryFetchError; class VendorInventoryOption; class VendorInventoryListing; kind_of(registration_types); sale_status_of(product_status); sale_status_by_vid(listings, log) 외 13 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/company_stock.py | 260 | 3 | 4 | 회사보유재고 — 재고현황 구글시트(창고별) → 관리대장 '회사보유재고' 열 역기록. SSOT=designs/LEDGER_REGISTRY.md. | class StockResult; name_key(name); parse_qty(v); resolve_tab(client); stock_text(by_wh); read_stock(rows); apply_to_workbook(wb, stock, cache, title_of); write_company_stock(client, stock, dry_run, sheet, title_of, ask, cache, log) 외 1 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/company_stock_match.py | 215 | 2 | 1 | 회사보유재고 매칭 — 관리대장 상품명 ↔ 재고현황 상품명(D-072·소유자 2026-10-16 "재고현황 수정"). | codes(text); build_index(stock); match_rules(stock, idx, ledger_name, coupang_title); text_of(stock, keys, stock_text); load_cache(out_dir); save_cache(cache, out_dir); from_cache(cache, stock, ledger_name, title, rule); judged_none(cache, ledger_name, title) 외 1 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/config.py | 346 | 28 | 2 | 전역 상수·정책값 (SSOT: designs/DESIGN.md). | type_dwell(text); log_ts(); format_log(msg); apply_rank_nav_delay_override(log); apply_rank_images_override(log); apply_proxy_override(log) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/credstore.py | 77 | 7 | 0 | PC별 비밀번호 저장소 (Windows DPAPI, 사용자 스코프 암호화). | class CredStore[set_password, get_password] |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/daily_snapshot.py | 62 | 2 | 0 | 수집 원본 날짜별 보관 — output/{종류}/{계정ID}/{YYYY-MM-DD}.json.gz (소유자 승인 2026-11-06). | has_day(out_dir, dirname, account_id); save(out_dir, dirname, account_id, payload, partial) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/detail_images.py | 293 | 0 | 0 | 상품 상세페이지 이미지 추출 — 사용자의 **실제 Chrome 세션에 CDP로 붙어**, 현재 열려 있는 | class ExtractResult; collect_image_urls(page); extract_from_page(page, out_root, gallery, detail, log); extract_via_cdp(cdp_url, out_root, gallery, detail, log, connect_tries) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/gsheet.py | 48 | 3 | 0 | 구글 시트 URL/ID 파싱 — `sheet_id_from_url` 만 남음. | sheet_id_from_url(url); sheet_link(doc_id, gid, row) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/gsheet_api.py | 430 | 6 | 2 | 구글 스프레드시트 읽기/쓰기 — **서비스계정 인증**(Sheets API v4). | class GSheetError; load_sa_info(store, path); store_sa_json(raw_json, store); service_account_email(store); hidden_rows_from_response(resp); class GSheetClient[meta, title, sheet_titles, sheet_id, grid_row_count …]; check_access(url_or_id, store, sa_path) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/gsheet_index.py | 878 | 2 | 2 | 출력 결과 구글시트의 `계정목록` 시트 생성·동기화 (Sheets API). | class IndexRow; class ExistingRow; class SyncPlan; plan_sync(existing, desired); marketing_key(account_id, product); read_marketing(client, sheet); apply_marketing(accounts, marketing_map); roster_from_workbook(wb, stats_gids) 외 4 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/gsheet_stats.py | 332 | 3 | 4 | 출력 결과 구글시트의 **사업자별 통계 시트** 쓰기 — openpyxl 마스터 워크북을 그대로 미러링. | worksheet_to_requests(ws, sheet_id, index_gid, doc_id); push_statistics(client, wb, on_log); read_staff_keywords(client, wb); merge_staff_keywords(client, wb, on_log) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/holiday_kr.py | 132 | 1 | 0 | 한국 공휴일·영업일 (POLICY `HOLIDAY_KR`). SSOT=designs/SETTLEMENT_MODULE.md §2. | class HolidaySourceError; is_business_day(d, holidays); next_business_day(d, holidays); add_business_days(start, n, holidays); substitute_holidays(entries); holidays(year, fetch, cache_dir, extra) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/holiday_source.py | 100 | 0 | 1 | 공휴일 실 소스 — 한국천문연구원 특일정보 API(data.go.kr `getRestDeInfo`). SSOT=designs/SETTLEMENT_MODULE.md §2. | class HolidayApiError; parse_rest_days(payload, year); make_fetch(service_key, http_get, timeout); fetch_from_store(store, **kw) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/human_mouse.py | 158 | 2 | 1 | 사람처럼 마우스 이동·스크롤·호버를 **실제 브라우저 입력**으로 재현(위조 아님, 실제 Input 이벤트). | human_move(page, x, y); human_scroll(page, bursts); approach_search(page); browse_serp(page) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/human_typing.py | 194 | 2 | 1 | 사람처럼 한 글자씩 실제 키보드로 입력 — 붙여넣기(비신뢰 input) 대신 **신뢰 키이벤트**. | human_key_delay(); type_focused(page, text, jamo, delay) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/input_list.py | 745 | 12 | 4 | 입력 분석용 엑셀 파싱 (계정·상품·옵션 계층). | class Option; class Product[display_title]; class Account[label]; class InputList; account_labels(rows); read_xlsx_rows(path); class PwCandidate; parse_password_candidates(rows) 외 11 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/kw_ai.py | 344 | 4 | 1 | AI 기반 키워드 앵커 추출 + 관련성·쇼핑성 판정 (OpenAI ChatGPT). | class KeywordAIError; analyze_product(title, api_key, model, n); generate_keywords(title, use, identities, attributes, api_key, model, n); judge_keywords(title, candidates, api_key, model, use, core, identities); select_keywords(title, candidates_info, use, core, identities, n, api_key, model); recommend_title(current_title, keywords, brand, api_key, model) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/kw_metrics.py | 43 | 2 | 2 | 키워드의 쿠팡 1페이지 경쟁 지표. | class KeywordCompetition[rocket_ratio]; page1_competition(browser, keyword) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/kw_recommend.py | 441 | 2 | 7 | 키워드 추천/선정 — AI 용도·핵심(core) + AI 조합생성 + 핵심/연관 판정 + 핵심 밀착 선정. | class KeywordRec; class TrackKeyword; comp_from_idx(comp_idx); select_keywords_light(title, naver, ai_key, n, browser, log, exclude); recommend(seed_keyword, naver, browser, top_n); recommend_from_title(title, naver, browser, ai_key, top_n); rank_label(rank); keyword_in_title(keyword, title) 외 2 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/kw_suggest.py | 78 | 2 | 1 | 쿠팡 자동완성(검색어 추천) 수집 — 키워드 선정 후보 소스. | class SuggestError; fetch_suggestions(browser, prefix); collect_suggestions(browser, seeds, log) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/kw_volume.py | 152 | 4 | 0 | 네이버 검색광고 키워드도구 API — 월 검색량 + 연관 키워드. | class KeywordVolume[total, total_clicks]; class NaverCredentials; parse_credentials_file(path); class NaverAdApi[related_keywords, related_keywords_multi] |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/login_today.py | 120 | 6 | 1 | 그날 로그인 실패 기록 — D-068(소유자 2026-10-16). | fingerprint(account_id, pw); record_failure(account_id, reason, pw, out_dir, today, now); record_success(account_id, out_dir, now); refused_today(account_id, pw, out_dir, now); reasons_today(out_dir, today) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/manual_keywords.py | 65 | 0 | 4 | 키워드 추천 탭 [선택 키워드 저장] → **결과파일의 그 상품 블록에 키워드 추가** + 결과 구글시트 반영(F2·D-033). | class ManualKeywordError; apply_manual_keywords(account_id, business, ledger_name, keywords, out_dir, gsheet_output_url, on_log) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/match_anchor.py | 93 | 6 | 1 | 대장 줄 ↔ 쿠팡 VID **매칭 고정(앵커)** 저장소 — D-009(소유자 2026-10-09). | anchor_path(out_dir); key_of(name); class AnchorFileError; load_anchors(account_id, path); save_anchors(account_id, anchors, path); match_result_path(out_dir); save_match_result(account_id, mapping, path); load_match_results(path) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/payout.py | 149 | 2 | 1 | 정산 지급 정책 6종 (POLICY `PAYOUT_*` — 윙 최종액은 금액만·지급일은 쿠팡 정산캘린더). SSOT=designs/SETTLEMENT_MODULE.md §3. | class PayoutEstimate; week_sunday(d); payout_date(policy, week_end, revenue_month, holidays); rg_payout_date(ratio, period_start, period_end, holidays); first_payout_70(policy, rows); payout_amount(policy, row_amounts); estimate(policy, holidays, week_end, revenue_month, row_amounts) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/pipeline.py | 909 | 1 | 20 | 전체 실행 오케스트레이션(`run_full`) — **계정별로 처음부터 끝까지 완결 + 이어서 하기 지원**. | resumable_progress(out_dir); class RunPlan; plan_run_mode(newall, redo, meta, master, date_from, date_to, date_label, designated); column_dates(label_iso); run_title(keywords_off); run_log_labels(keywords_off, resume, redo_today, carry); preflight_sync_check(wb, input_list, log); compute_coupang_checks(report_acc, inv_status, date_iso) 외 2 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/pipeline_gsheet.py | 380 | 4 | 13 | 파이프라인 ↔ 구글시트 연동(입력 관리대장·결과 시트)·백업·마스터 복원. | restore_master_from_gsheet(out_dir, url, on_log); backup_sources(out_dir, input_url, output_url, on_log); pull_gsheet_keywords(wb, output_url, log); push_ledger_inventory(input_url, log, out_dir); push_company_stock(stock_url, input_url, log); inject_company_stock(wb, stock_url, log); push_coupang_checks(registry_url, checks, log); push_gsheet(wb, output_url, log, removed_accounts, renamed_accounts) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/pipeline_paths.py | 147 | 6 | 2 | 파이프라인 공용 경로/단계 헬퍼 (leaf 모듈 — pipeline·pipeline_ranks·pipeline_gsheet 공유). | column_label(date_label); master_exists(out_dir); run_days(marker); write_run_stage(stage, out_dir, day, record_day); mark_run_day(day, stage, out_dir); read_run_stage(out_dir); read_last_run_stage(out_dir) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/pipeline_process.py | 484 | 1 | 5 | ① 판매수집 — 상품/옵션 처리(_process_account·_process_option·블록 정리) + ② 키워드 검색량 매 실행 갱신(D-096). | purge_uncollected_vidless(wb, acc, log) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/pipeline_ranks.py | 895 | 2 | 12 | ③ 순위(노출조회) — 반자동 검색(자동 타이핑+Enter·화면만 읽음)·egress 회전·track_ranks_stage. | rotation_can_rotate(); drive_rank(offscreen, run_once, log, should_stop, halt_reason); track_ranks_stage(out_dir, on_log, should_stop, gsheet_output_url, stock_url, date_label, run_date) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/pipeline_sales.py | 720 | 3 | 16 | ① 판매수집 엔진 — 로그인·발견(상품조회/판매분석/재고)·계정별 처리(_process_account). | account_profile(account_id); class NeedLogin; class LoginBlocked; class LoginCredentialError; class AccountSuspended; try_login_once(account_id, password, on_log) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/pipeline_stages.py | 154 | 0 | 5 | 단계 조립(①판매수집 → ②키워드 선정 → ③반자동 순위 → 재고 역기록) — 단일 구현(정리 B6, 2026-10-10). | class StagePlan; plan_resume_stages(marker, prog); run_stages(input_list, plan, ai_key, naver, date_from, date_to, date_label, get_password, carry, redo_today, designated, grow, rank_date_label, should_stop, gsheet_input_url, gsheet_output_url, registry_url, stock_url, on_log) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/power.py | 54 | 1 | 1 | 무인 실행 중 Windows 디스플레이/시스템 절전 억제(keep-awake). | keep_awake(active) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/product_match.py | 375 | 3 | 2 | 입력 대장 상품 ↔ 쿠팡 발견(등록) 상품 매칭 → **추적 범위를 대장 상품으로 한정**. | build_tracked(ledger, res) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/product_match_ai.py | 421 | 2 | 5 | 관리대장 상품명 ↔ 쿠팡 등록상품 **AI 중심 매칭**(D-009·소유자 2026-10-09). | class Pick; class MatchOutcome; similarity(lp, d, expo); shortlist(lp, cands, discovered, expo, k); build_request(ledger, lines, cand_ids, discovered, expo); parse_response(obj, lines, cand_ids); match_ledger(ledger, discovered, anchors, vendor_ok, ask, expo, today, embed); resolved(out) 외 2 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/product_naming.py | 56 | 2 | 0 | 결과 블록 이름 현행화 — ③순위 검색결과의 **실제 노출상품명**으로(D-013 보완·소유자 2026-10-09). | serp_title(name); rename_to_exposed(wb, biz, pname, serp_name, log) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/promo_sheet.py | 136 | 1 | 2 | 관리대장 '체험단' 시트 → 체험단 시작일 자동 연결(D-086·소유자 2026-10-19). | class PromoRow; parse_promo_rows(rows); read_promo_sheet(url_or_id, store, log); apply_promo_starts(wb, promo, log) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/proxy_blocklist.py | 171 | 1 | 2 | 노출순위(③) egress IP 차단목록 — 차단 이력이 있는 egress IP를 기억해 재사용을 피한다. | parse_ip(text); load(); save(data); is_blocked(ip, data); entry(ip, data); record(ip, reason); count(data); resolve_egress_ip(browser, log) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/proxy_manager.py | 234 | 2 | 0 | proxy_manager.py | class ProxyConfigurationError; class ProxyNode[endpoint, redacted_url]; class ProxyManager[load_proxies, load_from_file] |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/proxy_pool.py | 215 | 3 | 3 | 노출순위(rank) 검색 전용 프록시 — 비로그인 공개검색을 고정 IP 뒤에서 수행(2026-10-01 소유자 결정). | proxy_file_path(); load_manager(); rank_proxy(mgr); rank_proxy_url(reload); rank_proxy_or_skip(log); public_search_proxy(log); rank_proxy_pool_urls(); pick_rank_proxy(tried, log) 외 2 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/rank.py | 274 | 4 | 4 | 검색 노출순위(Q2) — 비로그인 검색에서 광고 제외 오가닉 순위. | human_type_query(page, text); class RankBlocked; class SearchItem; extract_items(page); make_matcher(product_ids, vendor_item_ids, name_substr); warmup(browser); parse_serp_rank(page, matchers, max_rank); organic_rank(browser, keyword, matches, max_rank) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/rank_schedule.py | 193 | 3 | 1 | ③ 노출순위 '재는 날' — 체험단 10일 매일 · 나머지는 계정 3묶음이 하루씩 돌아가며(3일 간격) (D-257). | class RankPlan[group_on]; account_key(wb, biz); load_plan(wb); assign(weights, groups); refresh_groups(wb, today, log); promo_start(wb, biz, product); ever_measured(wb, biz, product, keyword); is_due(plan, group, day, promo, measured) 외 3 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/registry.py | 106 | 1 | 8 | 셀독계정상품이력관리원장 — 동기화 진입점(대장 → 원장 + 이력)과 공개 API. SSOT=designs/LEDGER_REGISTRY.md. | class SyncResult; sync(reg, snap, now, judge) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/registry_apply.py | 165 | 1 | 6 | 셀독계정상품이력관리원장 — 대장 스냅샷을 원장 줄·이력으로 반영(계정·상품 추가/수정/관리중단/재개). SSOT=designs/LEDGER_REGISTRY.md §4. |  |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/registry_core.py | 143 | 6 | 1 | 셀독계정상품이력관리원장 — 핵심 자료구조(원장·이력 상태 계산·실행 컨텍스트). SSOT=designs/LEDGER_REGISTRY.md. | class RegistryGuardError; class RegistryIntegrityError; class Registry[account_ids, account_rows, row_status, mistaken_ids, next_no] |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/registry_gsheet.py | 445 | 1 | 6 | 셀독계정상품이력관리원장 — 구글시트 입출력(시트 5개 생성·서식·읽기·쓰기)·로컬 백업·실행. SSOT=designs/LEDGER_REGISTRY.md. | registry_from_values(raws); load_registry(client); save_registry(client, reg, res, now); write_coupang_check(client, checks, dry_run, on_log, lock_path); init_sheets(client, log); backup_local(raws, backup_dir, now, log); run_backfill(client, snapshots, log, dry_run, backup_dir, lock_path); run_sync(client, read_ledger, now, log, dry_run, backup_dir, lock_path, judge) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/registry_history.py | 133 | 3 | 2 | 셀독계정상품이력관리원장 — 과거 시점 복원(as_of)·관리기간(managed_between)·무결성 점검. SSOT=designs/LEDGER_REGISTRY.md §7·§8. | as_of(reg, at); managed_between(reg, start, end); check_integrity(reg) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/registry_input.py | 92 | 1 | 4 | 셀독계정상품이력관리원장 — 원장 → 앱 입력 변환(2단계 앱 연계). SSOT=designs/LEDGER_REGISTRY.md §10-1. | to_input_list(reg, as_of, on_log); password_map(reg); previous_password(reg, account_id) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/registry_judge.py | 108 | 2 | 0 | 셀독계정상품이력관리원장 — 상품명 변경 의심 쌍 자동 판단(D-070·소유자 2026-10-16 "AI 가 판단해서 보정하고 자동 진행"). | loose_key(name); load_anchor_file(path); make_judge(ask, anchors, log); judge_account(reg, snap, old, new) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/registry_lock.py | 83 | 4 | 0 | 셀독계정상품이력관리원장 — 원장 쓰기 동시 실행 잠금. SSOT=designs/LEDGER_REGISTRY.md §10-1. | class RegistryLockError; registry_lock(path, wait_sec, on_log) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/registry_model.py | 324 | 11 | 2 | 셀독계정상품이력관리원장 — 열 정의·값 정규화·관리대장 파서(원장용 스냅샷). SSOT=designs/LEDGER_REGISTRY.md. | valid_account_id(aid); canon(v); canon_pw(v); class HistRow; class RegRow[key]; class SnapProduct; class SnapAccount[stopped]; class LedgerSnapshot[ref] 외 1 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/registry_rename.py | 174 | 3 | 4 | 셀독계정상품이력관리원장 — 이름 변경(상품명·계정아이디) 보류·승인·반려. SSOT=designs/LEDGER_REGISTRY.md §6. |  |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/registry_settle.py | 186 | 1 | 1 | 셀독계정상품이력관리원장 — 정산 전용 계정(관리대장에 없는 위탁·우리 사업자 계정) 시트와 그 변경이력(D-103). | class SettleSheetError; class SettleRow[active, label]; parse_settle(values); replay(history_values); diff(prev, cur); ensure_sheets(client, log); sync_settle(client, now, log, dry_run); import_rows(client, accounts, skip_ids, own_ids, today) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/report.py | 85 | 1 | 1 | 판매분석 '상품별 판매 리포트'(VENDOR_ITEM) 파싱. | class OptionMetric; parse_by_option(path) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/run_result.py | 201 | 2 | 1 | 앱 [실행 결과 종합](D-168 앱 쪽 · D-172 판정 '원인 --> 결과') — ①②③·재고 역기록 실행 끝 블록. | is_error(stage, msg); verdict(crashed, stopped, failed, unfilled); class RunSummary[enter, saved, close_now, block] |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/sales_dashboard.py | 267 | 2 | 1 | 통합 판매현황 상단 대시보드 집계(순수 로직·오프라인) — SSOT=designs/SALES_SUMMARY.md §5-1(소유자 2026-10-21). | class Point; class Kpi; class AccountRank; class Dashboard; last_full_week(yesterday); prev_month_same(yesterday); recent_month(yesterday); short_name(label) 외 6 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/sales_history.py | 133 | 2 | 0 | 판매분석 판매금액 날짜별 누적 — output/판매분석_일별/{계정ID}/{YYYY-MM}.json (소유자 2026-10-13 · 달 파일 D-243 ③). | record(out_dir, account_id, date_from, date_to, metrics); record_period(out_dir, account_id, key, date_from, date_to, metrics); load_daily(out_dir); load_account(out_dir, account_id); load_periods(out_dir) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/sales_summary.py | 215 | 4 | 0 | 통합 판매현황 집계(순수 로직·오프라인) — SSOT=designs/SALES_SUMMARY.md(소유자 2026-10-15·2026-10-21). | class Col; class Row; class AccountBlock; class Section; class Summary; month_key(d); week_monday(d); periods(yesterday, weeks, first) 외 6 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/session_state.py | 263 | 1 | 1 | 세션 관측(observability) — 추측 대신 실측을 위한 상태 테이블 + 이벤트 로그(평문 SQLite). | failure_type_of(code, detail); is_global_signal(failure_type); observe_session_ok(account_id, final_url, auth_redirect, elapsed_ms, db_path); observe_reauth_required(account_id, final_url, db_path); observe_auth_success(account_id, final_url, elapsed_ms, db_path); observe_auth_failure(account_id, failure_type, final_url, db_path); observe_collection_done(account_id, db_path); observe_collection_empty(account_id, db_path) 외 3 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_accounts.py | 169 | 2 | 3 | 정산 다운로드 입력 = 소유자가 주는 계정 파일(텍스트: 계정ID · 비번 · 대표자-사업자) — 관리대장 대신(2026-10-06). | class AccountsFileError; class SettleAccount; parse_accounts_text(text); read_accounts_file(path); login_passwords(a, store); alt_key(account_id); save_ledger_alternates(store, cands); display_name(a) 외 4 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_additional_pay.py | 50 | 0 | 0 | 윙 추가지급(정산 > 추가지급) — 정산서 반영(D-116 ③①). | months_of(base, acct, snap); summarize(months) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_ads.py | 215 | 0 | 2 | 광고비·밀크런 원천 월별 수집 — 1원 정산(D-116 ③④⑤). 조회·보고서 요청·받기만(광고 설정은 건드리지 않음). | due_months(start, today); left_months(folder, acct, start, today); pick_report(reports, ym, n_campaigns); report_xlsx(body); collect(call, get_bytes, folder, acct, start, today, gap, max_months, get_report, fatal) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_amount.py | 60 | 0 | 0 | 정산 금액 식 3종. SSOT=designs/SETTLEMENT_MODULE.md §4 (근거 COUPANG_SETTLEMENT_DOMAIN.md §3). | class MpRevenue; mp_revenue(sales, seller_coupon, fee, myshop_fee, deduction); rg_payout(settlement_target, milkrun, ads, cfs); class RgProfit; rg_home_profit(sales, seller_coupon, fee, fulfillment, ads, review_event, inventory_compensation) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_docs.py | 445 | 1 | 1 | 정산 월자료(D-161 2단계 · D-170 소급 단계 · D-171) — 조회만으로 받는 달 단위 근거 자료와 RG 반품내역. | due_months(kind, today); months_after(lag_days, today); call_html(page, method, path, body); parse_invoice_table(html, head); fetch_purchase_tax(html_call, f, t, gap); fetch_consign_tax(html_call, f, t, gap, max_pages); fetch_live(call, ym, gap); fetch_order_detail(call, f, t, gap) 외 6 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_docs_request.py | 181 | 0 | 3 | 정산 요청형 월자료(D-171 N8 · D-170 회차 예산) — 부가세 신고 상세(윙·로켓그로스)를 '요청 → 생성 대기 → 받기'로. | plan(jobs, account, today, now, since, rg); wing_body(j); rg_body(j, now_ms); request(picked, post, save, record, gap, now); check(report, body, f, t); reference(report, verify, ym); keep(body, j, folder, verify_path) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_evidence.py | 135 | 3 | 0 | 정산 증빙 원본 전체 받기 — 순수 계산 부분(D-067). 브라우저 단계는 settlement_evidence_web. | business_of(label); account_folder(base, label); month_windows(start, end); missing_cost_weeks(reports); check_daily(rows, ws, we); check_items(rows, q, m); refund_file_name(json_items, started); listing_rows(folder) 외 2 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_evidence_web.py | 389 | 0 | 3 | 정산 증빙 원본 전체 받기 — 쿠팡 화면 단계(D-067). 2026-10-15 니코에이블에서 실제로 받힌 방식 그대로. | sales_originals(T, b, start, end, out); refund_request(T, b, label, start, end); refund_fetch(T, b, label, req, out, wait_min); wing_statements(T, b, label, start, end, out); wallet(T, b, label, out); rg_ad_milkrun(T, b, label, start, end, out); open_adcenter(T, b, label); adcenter_monthly(T, b, label, start, end, out) 외 1 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_experience.py | 110 | 0 | 1 | 체험단 비용(관리대장 두 번째 시트 '체험단') — 사업자별 고객(계약자) 부담·디프픽(우리) 부담 구분 · 정산금액에서 차감하지 않고 표시만. | norm(s); load(out, input_url, supplement); assign(rows, businesses); lines(rows); totals(ls) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_files.py | 449 | 3 | 1 | 쿠팡 정산 파일 읽기·검산·개인정보 제거·파일 이름 규칙. SSOT=designs/SETTLEMENT_MODULE.md(정산 파일 배치). | class SettleRow; class SettleFile[settle_total]; parse_wing_detail(rows, account, period_start, period_end); parse_rg_fee(rows, account, period_start, period_end); read_grid(path); scrub_pii(src, dst, columns); read_sheets(path); assert_no_pii(sheets, columns) 외 7 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_forecast.py | 207 | 1 | 0 | 정산 예정 기록·정확도 — D-078(소유자 2026-10-16 "로켓그로스 예정액 개선 — 정확한 금액인지 분석 후 적용·광고비·물류비 등 | rg_target(r); rg_sales(r); split_future(rows, today); month_dir(path); record(path, acct, ch, rows, today); load(path); accuracy(forecasts, amounts, today); summary(rows) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_jobs.py | 222 | 3 | 0 | 정산 파일 '요청 → 다음날 받기' 작업 기록·계획·목록 대조(순수 로직·오프라인). SSOT=designs/SETTLEMENT_MODULE.md. | class SettleEvent; class Job[key]; class DownloadRow; reports_for(ev); plan_requests(events, jobs, today, now, per_account_cap); mark_requested(j, now, req_id); parse_condition(text); match_downloads(rows, jobs) 외 3 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_ledger.py | 269 | 0 | 2 | 쿠팡 정산 장부 — 정산금액 = 지급 완료 + 보류 + 지급 예정 + 쿠팡 줄 생성 전 (+ 공제). 쿠팡 숫자만(D-083·D-085). | release(r); rg_window_overlap(rows); load_snapshots(snap); wing_month_targets(rows); class Ledger[wing_rows, rg_rows, holds, account] |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_managed_alloc.py | 229 | 0 | 0 | 관리 상품 몫 배분 — 쿠팡이 계정 단위로만 주는 항목을 상품 자료로 나눔(D-116 ②·D-117). 순수 함수(입력 = 쿠팡 원자료에서 뽑은 값). | ship_split(ship_rows, order_pids, mpids, returns, is_managed_vid); svc_charges(sales, last_closed); svc_settle(charges, paid, sales); line_share(lines, k, since, ratio); ad_share(pa_rows, billable, is_managed_vid, have); scoped(actual, due, covered); due_since(lines, k, since); milk_share(milk, inbound, is_managed_vid) 외 5 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_parse.py | 213 | 1 | 0 | 판매분석 파일 파싱·불변식 검증 (POLICY `PARSE_COUPANG_XLSX`). SSOT=designs/SETTLEMENT_MODULE.md §5. | class SettlementParseError; class InsightsMeta; class InsightRow; class InsightsFile; parse_int(v, where); parse_pct(v, where); parse_id(v, where); parse_date(v, where) 외 4 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_runlog.py | 251 | 0 | 0 | 정산 다운로드 실행 기록 — 정상/비정상 분석용(소유자 요구 2026-10-06). | class RunLog[saved, remaining, line, heartbeat, record …]; class Totals[add]; open_failures(rows); login_problems(rows); verdict(rows, stopped); result_block(src, pending, stopped, note, title, suspended) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_scope_judge.py | 212 | 0 | 2 | 정산 대상 상품 출처 AI 판정 — 후보 추출(프로그램) → AI 판정(프롬프트 PROMPT) → 결과 검사·판정표(프로그램) (D-230 · D-231). | old_ledger_rows(paths, known); history_rows(rows); contract_rows(db, people); targets(aid, inv_all, groups, is_mv, vname, costs, sold); packet(aid, person, tg, old, hist, cons); check_answer(pk, ans) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_seldoc_groups.py | 132 | 0 | 7 | 셀독 정산서 — 계약이 여럿인 계정의 계약별 상품군 위탁정산서(D-152 ⑤ · D-155 ①). T-25 4단계. | group_path(folder, aid, doc_id); assign(managed, judged, docs); group_filter(base, vid2pid, pids, unmapped); vid_pids(opt2pid, inv, periods); managed_pids(mpids, vp, is_mv, extra_vids); class GroupAccount[is_mv]; run(args, jobs, judge, out_dir) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_seldoc_sheet.py | 211 | 0 | 1 | 셀독 정산서 1장 그리기 — 견본 4차(D-224 · `셀독정산서_연다인_20261103기준_v4_261112_153302.xlsx`) 구성 그대로. | put(ws, r, c1, c2, v, size, bold, color, fill, fmt, align, border, rows); write(path, c, pf, basis, issued) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_seldoc_source.py | 265 | 0 | 3 | 셀독 정산서 입력 읽기 — 위탁정산서 결과 파일 · 계약서 분석 DB · 셀독 입력 폴더(사업자 대응표 + 계약·상품군 판정표). T-25 4단계. | class SeldocInputError; contract_kind(kind); goal_total(amount, profit); reach(result, amount, profit); class Contract; load_contracts(db); load_people(inputs); load_judge(inputs) 외 5 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_statement_account.py | 358 | 0 | 8 | 위탁정산서 계정 하나 — 관리 상품 몫 계산 1부(지급 줄·관리 범위·상품별 자료·정산 중 판매). T-25 이관(옛 `statement_managed.py` | num(v); verify_json(base, acct); xlsx_rows(p); ad_files(base, acct); milk_rows(base, acct, since); payout_lines(led, aid, L); deductions(r); scope(ctx, aid) 외 3 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_statement_book.py | 275 | 0 | 6 | 위탁정산서 엑셀 — 계정 정산서 1개(1쪽 A~G·참고·부속 시트) + 전체 요약. T-25 이관(옛 `statement_managed.py` 683~912줄 · | block(ws, r, title, heads, rows); book(ctx, a, dest); safe_name(s); summary_row(a, v); summary_book(ctx, res, skipped) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_statement_context.py | 165 | 0 | 10 | 위탁정산서 실행 준비 — 입력 폴더·인자 → 한 번 읽는 공통 자료(ctx). T-25 이관(옛 `statement_managed.py` 59~136줄의 모듈 전역 계산 | class StatementArgs; missing_inputs(inputs); settle_only_sheet(snapshot); contracts(table); unjudged(p, svc_judge); settle_files(base); load(a) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_statement_deduct.py | 205 | 0 | 4 | 위탁정산서 계정 하나 — 관리 상품 몫 계산 2부(공제 몫·입금 완료/예정/보류 나누기·검산 사유). T-25 이관(옛 `statement_managed.py` | status_split(line_info, gen, mset, settle_m, rates, S); class Account[due, line_ratio, put, svc_month, run]; account(ctx, acct) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_statement_pending.py | 373 | 0 | 3 | 위탁정산서 정산 예정분 관리 몫 나누기 — 쿠팡이 계정 합계로만 준 정산 중 판매를 관리 상품 몫으로 나눔(T-63 · T-73 · D-262 · D-264 · D-266 · D-267 · D-269 · D-282). | gmv(r); order_months(base, acct); lag_pmf(base, ym); save_pmf(base, ym, pmf); stored_pmf(base, cut); wing_actual(rows, periods, s, e, is_mv); wing_b8(daily, known, file_rows, pmf, win, s, e, is_mv, how); basis_data(orders, files, base, ym, basis) 외 4 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_statement_scope.py | 324 | 0 | 7 | 위탁정산서 관리 상품 범위 — 소유자 2026-11-12 승인 규칙 ①~⑤(원문 "규칙안 5가지 승인, 기준일·달 단위도 제안대로 진행해"). | ledger_files(output); merge_ledgers(blocks); ledger_vids(output); inventory(output); sales_groups(recs); vid_names(stores, aid); first_starts(rows); account_history(snapshot) 외 18 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_statement_sheets.py | 172 | 0 | 1 | 위탁정산서 엑셀 공통 — 칸 쓰기·표 시트·1쪽 원 단위 숫자(검산)·관리 상품 입금 내역 줄. T-25 이관(옛 `statement_managed.py` 530~680줄 · 행동 불변). | cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw); section(ws, r, text, fill); flow(ws, r, label, amount, note, kind, fill); table(wb, title, hdr, rows, widths, money_from, total, note, fmts); class SumMismatch; shown(a); managed_lines(a, v) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_statement_source.py | 395 | 0 | 5 | 위탁정산서 입력 읽기 — 정산집계(확정분) · 계정→사업자 · 미정산(정산 예정). T-25 이관(옛 `business_statements.py` 54~394줄 · 행동 불변). | extras(path); aid_of(name); build_map(accts, led, stale, map_in, map_out); class StatsTooOld; no_option_key(pid); cost_options(wb); read_stats(stats); confirmed(data) 외 4 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_statements.py | 62 | 0 | 7 | 위탁정산서(관리 상품만 · D-116) 만들기 — 전 위탁 계정 정산서 1개씩 + 전체 요약. T-25 이관 입구(옛 `run_contract_window.py` → | run(args) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_stats.py | 399 | 0 | 4 | 정산 파일 병합 → 계정·상품·월별 정산 집계 + 계약자 정산금액. SSOT=designs/SETTLEMENT_MODULE.md. | class ProductMonth[settle_total, settle_after_costs]; class StatsResult[account_months, account_totals]; aggregate(files, cost_lines); payout_lines(files, warns); contractor_amount(contract_amount, coupang_settled); write_stats(path, res, contracts, files, amounts, costs, verify, inflows, forecast) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_store.py | 272 | 0 | 6 | 정산 로컬 기록 — output/정산/ 아래 요청 기록·받은 파일·쿠팡 지급 내역(금액 JSON)·검증 자료의 위치와 관리. | use_base(base); write_json_atomic(path, data, indent); merge_amount_file(src, dst); save_amounts(name, ch, new_rows); rename_jobs(jobs, accts, file_accounts); migrate_names(accts, log); rotate_stats(base, keep); merge_folder(src, accts) 외 1 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_verify.py | 352 | 1 | 1 | 정산 검증 — 우리 정산 파일·쿠팡 지급 내역을 쿠팡의 다른 장부(검증 자료)와 계정마다 자동 대조(순수 로직). | rg_formula(acct, amounts); rg_wallet(acct, amounts, vdata); wing_sales(acct, ours, vdata); wing_pay(acct, amounts, vdata); vat(acct, wing_ours, rg_ours, vdata); holds(acct, vdata); paydates(acct, amounts_wing, amounts_rg, holidays, calendar); failures(acct, vdata) 외 5 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_verify_collect.py | 279 | 0 | 2 | 정산 검증 자료 수집(조회만) — 쿠팡의 다른 장부로 우리 정산 파일·지급액을 대조하기 위한 원자료. | months(start, today); scrub(obj); orphan_ship_orders(files); returns_to_ask(orders, old); collect(call, open_page, start, today, note, gap, orders, fatal); keep_previous(new, old) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_watch.py | 145 | 0 | 0 | 정산 다운로드 실행 판단(순수 로직·오프라인 검증) — 18:00 앱과 함께 떠서 ①판매수집 완료를 기다렸다가 받고, | cycle_window(now); sales_done_in_cycle(marker, cycle_start); read_marker(path); sales_key(marker, now); already_done(done, key, cycle_start); read_done(path); write_done(path, key, action, reason, now, failed); plan_after_pass(stopped, work, pending, waits, idle_passes, failed) 외 2 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/settlement_wing_api.py | 337 | 5 | 2 | WING 정산 데이터 주소(화면 뒤에서 쓰는 API) — 정산 일정 조회·'엑셀 다운로드 요청'·다운로드 목록·받기. | class SiteChangedError; class ApiBlocked; class ServerBusy; wing_events(resp, account); rg_events(resp, account); cost_reports(detail); missing_week_events(reports, account, since); unlisted_row_events(rows, events, reports, account) 외 15 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/shopmine_sync.py | 372 | 0 | 4 | 샵마인 서버에서 쿠팡 위탁 계정 '현재 비밀번호'를 하루 1회 받아 관리대장(구글시트)과 대조·갱신(D-195). | class ShopmineError; store_login(creds, store); load_login(store); post_json(server, path, body, timeout); post_failover(path, body, log); find_value_by_keyname(obj, names_lower); first_record_list(obj); masked_keys(records) 외 11 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/sourcing.py | 149 | 0 | 4 | D2 소싱(Sourcing) — 신규 판매 상품 후보 발굴·분석(1단계·읽기 전용·일회성 조회). | class SourcingCandidate; analyze_keyword(keyword, naver, browser); discover_candidates(seed, naver, browser, ai_key, top_n, log) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/sourcing_score.py | 40 | 1 | 0 | 소싱 후보 점수 공식 — 순수 함수(의존 0·결정적). | sourcing_score(volume, rocket_ratio, ad_count, est_margin) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/transfer_accounts.py | 145 | 2 | 2 | 셀독전환자 계정 파일 — 미정산 계약자 중 셀독으로 전환한 계정(①셀독진행·②계정수령_상품미등록)의 정산 로그인 입력 | class TransferFileError; class TransferAccount; parse_sheet(kind, rows); read_transfer_file(path); login_passwords(a, store) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/transfer_login.py | 305 | 1 | 6 | 셀독전환자 정산 1단계 — 로그인 확인(다운로드 없음·소유자 2026-10-22·D-111). | load_state(out_dir); save_result(out_dir, aid, status, reason, src, at, fps); needs_contact(rec); write_report(accts, state, out_dir, now); counts(accts, state); busy_reason(locks); in_quiet(until, at); deadline_of(until, start) 외 6 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/transfer_settle.py | 298 | 0 | 8 | 셀독전환자 정산 2단계 — 정산 자료 받기(매일 18시 뒤 · 소유자 2026-11-08 D-179② · D-187 · 설계 §15 '2단계'). | class CumulativeLocked; class SettleTarget; daily_on(get, out_dir); settle_account(a); display_name(a); apply_args(args); pick_targets(accts, state); ready_reason(until, at, busy) 외 5 |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/wing_coupons.py | 132 | 1 | 2 | 윙 할인쿠폰 목록 수집(읽기만) — 쿠폰과 쿠폰별 옵션을 그대로 날짜별로 쌓음 (소유자 승인 2026-11-06). | class CouponFetchError; collect(page, start, end, rest); record_day(page, account_id, out_dir, log, gap, start, end) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/workbook.py | 624 | 5 | 8 | 출력 워크북 '셀독 상품 데이터' — **시트=사업자, 상품 블록(계약/개인) + 키워드 노출순위, 일자 가로 누적**. | class OutputWorkbook[empty, load, save, has_product, product_keywords …] |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/workbook_common.py | 257 | 9 | 1 | 워크북 공용 상수·헬퍼·서식 dataclass (leaf — workbook·workbook_render 공유). |  |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/workbook_dates.py | 309 | 1 | 1 | 워크북 날짜 칸·수집 이력·측정 주기 mixin — workbook.py 에서 분리(대형 파일 정비, 행동 불변). |  |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/workbook_index.py | 281 | 1 | 1 | 워크북 목차(_build_index)·체험단효과(promo_effect) mixin — 렌더링에서 다시 분리. |  |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/workbook_lifecycle.py | 337 | 1 | 1 | 워크북 계정·블록 정리 mixin — workbook.py 에서 분리(대형 파일 정비, 행동 불변). |  |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/workbook_meta.py | 542 | 1 | 1 | 워크북 숨김 메타시트(상품 속성) mixin — workbook.py 에서 분리(대형 파일 정비, 행동 불변). |  |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/workbook_render.py | 557 | 1 | 2 | 워크북 렌더링 mixin — apply_style·서식·목차(_build_index)·체험단효과·마이그레이션. |  |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/workbook_sales.py | 233 | 4 | 7 | 결과 파일 첫 시트 '통합판매현황' 그리기·구글시트 반영 — SSOT=designs/SALES_SUMMARY.md(소유자 2026-10-15). | account_labels(owb); managed_vids(owb); managed_counts(owb); refresh_sales_sheet(owb, out_dir, log, today); write_sales_sheet(xwb, summary, reasons, board); push_sales_sheet(client, owb, log) |
| output/_통제_261118_밤작업/코드반영/master_src/src/coupang_analytics/workbook_sales_dash.py | 391 | 2 | 4 | 통합판매현황 상단 대시보드 그리기·차트(엑셀·구글) — SSOT=designs/SALES_SUMMARY.md §5-1(소유자 2026-10-21·D-094·D-098). | col_width(c); write_dashboard(ws, d, r, data_col, reasons); paren(names); pct_text(v); read_specs(ws); place(units, x0, x1); xl_geometry(sp); g_geometry(sp) 외 3 |
| output/_통제_261118_밤작업/코드반영/t63_run_ext.py | 39 | 0 | 1 | t63_run.py 확장(코드반영 검증용) — 같은 설정으로 Account.run 을 돌리고 계정 공제(D)·관리 공제(Dm)·지급 줄 합·1쪽 숫자를 함께 남김. | main() |
| output/_통제_261118_밤작업/코드반영/고친뒤/cmp_runs.py | 45 | 0 | 0 | 기준(master) vs 고친 src 결과 json 비교 — 계정마다 바뀐 칸(D·Dm·fin·shown·pay_m·why) 목록과 계정 실지급 대조. | diff(acct, part, a, b) |
| output/_통제_261118_병렬2/T38/그리기/verify_consignor_gsheet_render.py | 399 | 0 | 2 | T-38 S3 그리기 모듈 검증 — 네트워크·구글 API·로그인 없음. | class FakeClient[meta, batch_update]; run_sample_reference(sample_py, files, issued); compare_calls(ref, new); equivalence(sample_py, files, issued, multi); tab_structure_errors(title, gid, reqs); structure_errors(plan); page_errors(plan); texts(reqs) 외 7 |
| output/_통제_261118_병렬2/T38/대조/c1115.py | 145 | 0 | 6 | T-38 S4 대조(11-15 실자료) — 새 위탁자 정산서(숫자 모듈) 계정 × 판매 달 vs 기존 위탁정산서 '월별 판매'(mmon) · 계정 합 vs 기존 1쪽(shown). | plain(x); sources(); month_rows(acct, rec, judge); main() |
| output/_통제_261118_병렬2/T38/숫자모듈/v1_run.py | 110 | 0 | 5 | T-38 S2 검증 — 새 모듈(worktree src)로 정산서 자료 만들기(네트워크 막음 · 읽기만). | plain(x); sources(); main() |
| output/_통제_261118_병렬2/T38/숫자모듈/v2_compare.py | 80 | 0 | 0 | T-38 S2 검증 — 샘플 data_*.json ↔ 새 모듈 out_1103/data_*.json 모든 숫자 칸 대조(목록은 이름·번호·검사·날짜 등으로 짝). | ident(x); walk(x, path, out); main() |
| output/_통제_261118_병렬2/T38/숫자모듈/v3_diag_pkl.py | 69 | 0 | 0 | T-38 S2 진단 — 샘플 s01 중간값(ctx3.pkl · 11-15 15:47 저장소 코드) ↔ 새 모듈 계정 자료(_cache/src_1103.pkl · 지금 worktree 코드). | norm(x); main() |
| output/_통제_261118_병렬2/T78_T82/s0_등록표_만들기.py | 27 | 0 | 2 | T-78 S0 — 자료출처_목록.csv '안 받음' 58행 → 기계가 읽는 등록표 제안(출처ID·방법·주기·단계·저장 위치·파서). 통제 세션이 목록에 합침. |  |
| output/_통제_261118_병렬2/T78_T82/재현_output38.py | 36 | 0 | 3 | T-82·T-78 오프라인 재현 — output38 받아 둔 자료(읽기만)로 받기 의심·원문 대조 실행. 쓰기는 이 폴더에만. |  |
| output/_통제_261118_병렬2/검산1/v1_09_취소줄배정.py | 23 | 0 | 0 | 검산1 · 신규-09 RG 정산취소 줄 회차 배정 대조 (읽기만 · j2_rg.sqlite = 판매수수료 엑셀 원 줄 캐시) | d8(s) |
| output/_통제_261118_병렬2/검산1/v1_09b_장부대조.py | 15 | 0 | 0 | 검산1 · 신규-09 · 장부 DB(order_line×order_pay) 취소 줄 회차(기간) 배정 ↔ 엑셀 원 줄 · 중복·누락 · 원 판매 주와 비교 (읽기만) |  |
| output/_통제_261118_병렬2/검산1/v1_09c_취소줄_회차.py | 58 | 0 | 0 | 검산1 · 신규-09 · 엑셀 원 줄 ↔ 장부 DB 취소 줄 줄 단위 대조 · 중복/누락 · 원 판매 주 비교 · 음수 주 (읽기만) |  |
| output/_통제_261118_병렬2/검산1/v1_09d_음수주_대안.py | 30 | 0 | 2 | 검산1 · 신규-09 · ① 대안 배정(취소 제외·원 판매 주로 이동)이 몇 기간을 깨는가 ② 음수 주 25개 지급 줄 상태 (읽기만) |  |
| output/_통제_261118_병렬2/검산1/v1_09e_월정산_최종액.py | 23 | 0 | 0 | 검산1 · 신규-09 · 월정산 파일 취소 줄 인식일 ∈ 기간 · 최종액(30%) 파일 줄 = 같은 기간 주정산 줄 (읽기만) |  |
| output/_통제_261118_병렬2/검산1/v1_09f_기간겹침.py | 17 | 0 | 0 | 검산1 · 신규-09 · 주정산·최종액 파일 기간이 계정 안에서 서로 겹치는가 (겹치면 같은 줄이 두 회차에 들어갈 수 있음) (읽기만) |  |
| output/_통제_261118_병렬2/검산1/v1_21_밀크런_발생일.py | 39 | 0 | 0 | 검산1 · 신규-21 · 밀크런 픽업일(발생일) ↔ RG 지급 줄 기간·정산일 대조 (읽기만) |  |
| output/_통제_261118_병렬2/검산1/v1_22_해제보존.py | 24 | 0 | 0 | 검산1 · 22 보류 해제 보충 · 윙 전 계정 원천 json 으로 독립 재계산 (읽기만) |  |
| output/_통제_261118_병렬2/검산1/v1_22b_보류목록.py | 34 | 0 | 0 | 검산1 · 22 · 보류목록(검증자료 pending.pendingReports) ↔ 윙 해제 줄 (읽기만 · ski1121 은 보류목록 90줄 부분이라 별도 표시) |  |
| output/_통제_261118_병렬2/검산1/v1_41_지연분포.py | 38 | 0 | 0 | 검산1 · 41 · 마이너스 공제 시점 새 각도: 음수일 FIFO 배분 → 첫 공제 정산일 − (음수일 · 그 음수일이 든 70% 줄 정산일) 분포 (읽기만) | summ(v) |
| output/_통제_261118_병렬2/검산1/v1_41_타임라인.py | 12 | 0 | 0 |  |  |
| output/_통제_261118_병렬2/검산1/v1_41b_완납시점.py | 31 | 0 | 0 | 검산1 · 41 · 음수일 X 가 '그 음수일 70% 줄 정산일'까지 전액 공제됐는가 (FIFO 배분 · 8계정 · 읽기만) |  |
| output/_통제_261118_병렬2/검산1/v1_41c_own상한규칙.py | 42 | 0 | 0 | 검산1 · 41 · J(j1_04)의 시뮬레이션에 '늦어도 그 음수일 70% 줄 정산일에는 공제 자격' 상한을 더한 규칙 시험 (읽기만) | sim(mode, L, acs) |
| output/_통제_261118_병렬2/검산1/v1_5152_음수잔액.py | 36 | 0 | 0 | 검산1 · 51·52 음수 누적 잔액 9계정 · 원천 RG json 독립 재계산 (읽기만) |  |
| output/_통제_261118_병렬2/검산1/v1_5152b_줄없는주_판매.py | 33 | 0 | 0 | 검산1 · 51·52 · '지급 줄 없는 원 기간' 에 엑셀 판매 줄(자기 인식일)이 실제로 0 인지 (읽기만) |  |
| output/_통제_261118_병렬2/검산2/scripts/k1_rerun_dump_u.py | 47 | 0 | 4 | 검산2 k1 — master 현재 코드로 bws247·k2min1201·WBpeak 정산서를 다시 만들고(기준일 2026-11-15 · 입력 = 샘플검증2 와 같음) |  |
| output/_통제_261118_병렬2/검산2/scripts/n1_8칸_줄분해.py | 75 | 0 | 0 | 검산2 n1 — 레인 C M3F(레인C_s8_M3F_대조.py 와 같은 예측 순서)를 줄 단위로 다시 돌려 8계정 밖 윙 판매수수료 칸의 오차 줄을 뽑음. | predict(d) |
| output/_통제_261118_병렬2/검산2/scripts/n2_상품명_뽑기.py | 27 | 0 | 0 | 검산2 n2 — n1 후보 상품(8계정 밖 · 첫 달 출처 줄 + 등록상품 틀린 줄)의 상품명·옵션명을 원문 윙 주문상세 xlsx 에서 뽑음. |  |
| output/_통제_261118_병렬2/검산2/scripts/n3_AI판정_대조.py | 31 | 0 | 0 | 검산2 n3 — 판정표_8칸_AI상품명.csv 비율을 '계정 최빈·전 계정 최빈' 출처 줄(카테고리 모름)에 넣고 8계정 밖 166칸 다시 대조. |  |
| output/_통제_261118_병렬2/검산2/scripts/n4_규칙변형_215칸.py | 91 | 0 | 0 | 검산2 n4 — 윙 판매수수료 예정 비율 출처 순서 변형을 전 계정 215칸(2025-12~2026-09)에서 시험(회귀 포함). | predict(d, v) |
| output/_통제_261118_병렬2/검산2/scripts/w5_WBpeak_FIFO.py | 55 | 0 | 0 | 검산2 w5 — WBpeak RG 물류비: 원문 상품별 비용 줄(정산주기별 관리/관리 밖 · VAT 포함 사사오입 전 합) 을 오래된 주기부터 쌓고, |  |
| output/_통제_261118_재개준비/1단계/s1_정가A0_연도분리.py | 82 | 0 | 0 | 1단계-1: 43·44 '정가 A=0 옛 줄 6,042줄' · M5 남은 오차를 2025 / 2026 으로 나눔 (D-327 · 읽기만). | m5_a0_zero() |
| output/_통제_261118_재개준비/1단계/s2_91white_WBpeak_광고공제.py | 82 | 0 | 0 | 1단계-2: 91white·WBpeak 광고 공제를 원천 파일로 대조(D-301 ⑧ — 장부 시험 DB 안 씀 · 읽기만). | wing_ad(line) |
| output/_통제_261118_재개준비/1단계/s3_갱신CSV_3차.py | 126 | 0 | 0 | 1단계-3(T-115): 산식 엑셀 3차 갱신 CSV 만들기 — 2차 CSV(항목산식_갱신_1118.csv) + 11-18 결정(D-320·D-324~D-327) + 1단계 1·2번 결과. |  |
| output/_통제_261118_재개준비/1단계/s4_2025판매_측정.py | 372 | 0 | 4 | 2025 판매분 측정(D-328 준비 · 읽기만 · 판단 안 함) — 정산일 2026 줄 중 판매 시점 2025 줄(①) + 2025 달과 묶인 비용(②). | fin(r); cls(r); kst(s); wing_ad(r); load_ledger(); tagged(led, aid); part1(accts, led, un, rgf, pd); outside(accts, led) 외 7 |
| output/_통제_261118_재개준비/1단계/s4_표.py | 98 | 0 | 0 | s4_2025판매_측정.py 결과 csv → md 표(① 계정×채널 · ② 계정별) + 이월 공제(carryOver) 정산일 분포. 읽기만. | rd(n); f(v); main() |
| output/_통제_261118_재개준비/1단계/s5_정가A0_조건.py | 265 | 0 | 0 | 1단계-5: 정가 A=0 줄(입출고비·배송비)의 공통 조건과 '예상 시점에 미리 가를 수 있는가' (읽기만). | num(s); load(kind); share(x, by, top); section(kind, rows); main() |
| output/_통제_261118_재개준비/1단계/s5b_정가A0_로트.py | 131 | 0 | 0 | 1단계-5b: 정가 A=0 은 상품(옵션)이 아니라 '재고 묶음(로트)' 단위인가 — 물류센터·주문·입고·보관비로 확인 (읽기만). | num(s); load(kind); main() |
| output/_통제_261118_재개준비/1단계/s5c_정가A0_정정쌍.py | 134 | 0 | 0 | 1단계-5c: 정가 A=0 줄은 '늦게 다시 정산한 줄(정정 묶음)'의 한쪽인가 — 수량 부호·매출인식 지연·같은 주문 짝 (읽기만). | num(s); load(kind); main(); rebill() |
| output/_통제_261118_재개준비/1단계/s5d_예상시점_규칙.py | 136 | 0 | 0 | 1단계-5d: 예상 시점에 앱이 가진 자료로 정가 A=0 줄을 미리 가를 수 있는가 — 규칙별 적중 줄 수 · M5 칸 오차 (읽기만). | num(s); load(kind); file_lag(d); prev_state(d, L, src); storage_src(); score_lines(T, share, name, rows, kind, L); cells(m, col); main() |
| output/_통제_261118_재개준비/1단계/s5e_재고현황_요금칸.py | 71 | 0 | 0 | 1단계-5e: 리포트 전에 앱이 가진 요금 단서 — RG 재고현황 스냅샷 settlementStatistics(warehousingFee·fulfillmentFee) 가 | num(s); snap(); last_line(kind); main() |
| output/_통제_261118_재개준비/_newfree/n1_시작점_대조.py | 116 | 0 | 0 |  | load_lines(fn, ex, fcol); acc_window(L) |
| output/_통제_261118_재개준비/_newfree/n2_대상선정.py | 71 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/_newfree/n3_상품단위_보관비.py | 75 | 0 | 0 |  | other_before(a, p, o, fd) |
| output/_통제_261118_재개준비/_newfree/n4_옵션별_공지판정.py | 33 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/_s22/s1_scan.py | 19 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/_s22/s2_snap.py | 35 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/_s22/s3_addcomp.py | 27 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/_s22/s4_timeline.py | 27 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/_s22/s5_appear.py | 31 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/_s22/s6_raw_pp.py | 22 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/_s22/s7_bracket.py | 45 | 0 | 0 |  | review_part(r) |
| output/_통제_261118_재개준비/_s22/s8_moved.py | 43 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/_s22/s9_table.py | 41 | 0 | 2 |  | raw_last(acct_dir, key) |
| output/_통제_261118_재개준비/_scope/diag_one.py | 31 | 0 | 2 | 진단: 한 계정 RG 2026 줄 — 원본 파일 직접 vs Ledger 줄 키 대조. 사용: py -3.12 -I -X utf8 diag_one.py <계정ID> |  |
| output/_통제_261118_재개준비/_scope/make_table.py | 25 | 0 | 0 | 보고서 계정별 표(마크다운) — check_2026.csv(41계정만) + excluded_summary.csv(2025 빠진 줄). 사용: py -3.12 -I -X utf8 make_table.py > table.md |  |
| output/_통제_261118_재개준비/_scope/scope_2026_check.py | 88 | 0 | 2 | 2026 정산 줄 독립 대조 — 원본 파일 직접(쿠팡지급내역 정산일 2026-01-01~기준일 · 같은 줄 중복 1번 + 정산예정기록 마지막 수집일 · 정산일 > 기준일 · 같은 날 여러 조회 = 가장 늦은 묶음만) | v(ch, r, past); main() |
| output/_통제_261118_재개준비/_scope/scope_excluded.py | 85 | 0 | 3 | keep()(settlement_ledger.py 159~166)로 빠진 지급 줄 전부 목록 — 41계정 · 11-15 output38 · 읽기만(네트워크·쓰기 = 이 폴더만). | fin(r); main() |
| output/_통제_261118_재개준비/_scope/stats_2026.py | 28 | 0 | 2 | 2026 정산 줄 채널별·보류 해제 줄 수·금액(Ledger 줄 = keep 통과 줄) + wing_months 에 없는 2026 판매 달 줄 수. 사용: py -3.12 -I -X utf8 stats_2026.py |  |
| output/_통제_261118_재개준비/부분8/보관_반품/b10_갱신CSV_7차.py | 52 | 0 | 0 | 부분8-보관_반품: 산식 엑셀 7차 갱신 CSV = 6차 CSV(이 폴더 항목산식_갱신_1118_6차.csv · 읽기만) + D-333(4 윙 반품배송비 수입 → 원문 값 사용). |  |
| output/_통제_261118_재개준비/부분8/보관_반품/b11_확정구분_md_7차.py | 56 | 0 | 0 | 정산항목_확정구분_1118.md 7차 반영(D-333 · 4 부분 → 원문 값 사용). 덮기 전 백업 = _이전_1118\정산항목_확정구분_1118_6차.md(이미 만듦). | rep(old, new) |
| output/_통제_261118_재개준비/부분8/보관_반품/b1_보관_S3재현_18칸.py | 59 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/부분8/보관_반품/b2_18칸_맥락.py | 48 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/부분8/보관_반품/b3_보관_계정시작창.py | 51 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/부분8/보관_반품/b4_원문A0_1개당학습.py | 53 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/부분8/보관_반품/b5_반올림_A0기간.py | 53 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/부분8/보관_반품/b6_세이버_체험_C.py | 85 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/부분8/보관_반품/b8_갱신CSV_6차.py | 61 | 0 | 0 | 부분8-보관_반품: 산식 엑셀 6차 갱신 CSV = 5차 CSV(부분8\할인표\항목산식_갱신_1118_5차.csv · 읽기만) + D-332(45 보관비 · 76 보관비 무료 혜택 → 확정). |  |
| output/_통제_261118_재개준비/부분8/보관_반품/b9_확정구분_md_6차.py | 56 | 0 | 0 | 정산항목_확정구분_1118.md 6차 반영(D-332 · 45·76 부분 → 확정). 덮기 전 백업 = _이전_1118\정산항목_확정구분_1118_5차.md(이미 만듦). | rep(old, new) |
| output/_통제_261118_재개준비/부분8/보관_반품/r1_반품배송비_재대조.py | 78 | 0 | 0 |  |  |
| output/_통제_261118_재개준비/부분8/할인표/h1_할인표_대조.py | 242 | 2 | 0 | 부분8 할인표 대조(2026-11-18 · 읽기만): 11-17 화면 표 21개 + 11-18 sg0141n 화면 표 36개로 | first_table(s); tables(); load_lines(); rules(d, nn); apply_tabs(d, tabs); table_diffs(tabs); learn_n(d, tabs); run(d, tabs, tag, log) 외 1 |
| output/_통제_261118_재개준비/부분8/할인표/h2_어긋남_원인.py | 99 | 0 | 1 | 부분8 할인표 h2(읽기만): h4 D(기본) 어긋남 줄 원인 후보 가르기. | main() |
| output/_통제_261118_재개준비/부분8/할인표/h4_판정표_정정_D.py | 61 | 0 | 1 | 부분8 할인표 h4(읽기만): h1 의 C(말단 AI 판정표) 결과에서 AI 판정 정확도를 옵션별로 보고, | main() |
| output/_통제_261118_재개준비/부분8/할인표/h5_앞달역산_모름칸.py | 52 | 0 | 0 | 부분8 할인표 h5(읽기만): M 보고 2-5 (나) '앞 달 원문 역산 칸 → 없으면 화면 표' 를 표 57개(h4 D)로 다시 돌려 | predict(d); main() |
| output/_통제_261118_재개준비/부분8/할인표/h6_갱신CSV_4차.py | 47 | 0 | 0 | 부분8-할인표: 산식 엑셀 4차 갱신 CSV = 3차 CSV(1단계\항목산식_갱신_1118_3차.csv · 읽기만) + D-330(61 · 76-2 → 원문 값 사용). |  |
| output/_통제_261118_재개준비/부분8/할인표/h7_갱신CSV_5차.py | 70 | 0 | 0 | 부분8-할인표: 산식 엑셀 5차 갱신 CSV = 4차 CSV(이 폴더 항목산식_갱신_1118_4차.csv · 읽기만) + D-331(신규-03 확정 · 43·44 원문 값 사용 · 기록 정정 2건). |  |
| output/_통제_261118_재개준비/윙화면_sg0141n/_s/top_products.py | 36 | 0 | 0 |  |  |
| output/_통제_261119_T96/v5_같은달RG원문.py | 114 | 0 | 0 | T-96 ② — 검산2 n4 V4 위에 '같은 categoryId 의 같은 달 로켓그로스 원문 비율(다른 계정 포함 · 이미 끝난 정산주기만)' 출처를 더해 215칸 회귀 포함 시험. | same_month_rg(x, m, strict); predict(d, v) |
| output/_통제_261119_T96/w7_줄나누기_후보.py | 37 | 0 | 0 | WBpeak RG 물류비 줄 나누기 후보 시험: A 현행(전 기간 비율 하나) · B 줄 판매 달의 by_m 비율 · 기준 = FIFO(원문 정산주기 비용 · w5). |  |
| src/coupang_analytics/__init__.py | 1 | 348 | 0 | coupang-analytics: 쿠팡 윙 판매통계 수집 + 검색 순위 추적. |  |
| src/coupang_analytics/account_suspend.py | 129 | 4 | 1 | 계정 정지(승인 반려) 감지 → 관리대장 계정아이디 칸 취소선 표기(가역) — 소유자 2026-11-11. | mark_suspended(account_id, vendor_code, out_dir, now); clear_suspended(account_id, out_dir); suspended_ids(out_dir); struck_accounts(rows, strike_grid); apply_strikes(client, sheet, rows, struck_now, unstrike, out_dir, log, dry_run) |
| src/coupang_analytics/app_process.py | 315 | 11 | 3 | 앱·정산 프로그램 프로세스 제어 — D-010(소유자 2026-10-09). | settlement_watch_cmd(parent_pid, since, manual); start_settlement_watch(log, since, manual); transfer_login_cmd(retry, file); settle_login_cmd(account_id); start_settle_login(log, account_id); transfer_settle_cmd(parent_pid); start_transfer_settle(log, parent_pid); start_transfer_login(log, retry, file) 외 9 |
| src/coupang_analytics/appconfig.py | 67 | 49 | 1 | 설정을 **프로젝트 루트의 config.json(보존 폴더)** 에 저장·관리 — 레지스트리(QSettings) 대체/병행. | load(); save(cfg); get(key, default); set(key, value); update(items); ensure_exists() |
| src/coupang_analytics/apppaths.py | 81 | 8 | 0 | 실행 기준 폴더 · 작업 디렉터리 · 설정 파일 경로 (.exe 배포 대응). | base_dir(); data_root(); config_path(); output_dir(); data_dir(); set_workdir() |
| src/coupang_analytics/browser.py | 712 | 27 | 4 | 실제 Chrome + CDP 제어 (쿠팡 Akamai 봇탐지 통과용). | find_chrome(); judge_suspended(has_unapproved_link, body_text); reap_orphan_chrome(data_dir); is_logged_in(url); class WingBrowser[show, to_front, hide, goto, authenticated …] |
| src/coupang_analytics/collector.py | 958 | 21 | 3 | 판매분석 상품별 리포트 자동 다운로드 + 파싱 (Q1). | class SalesFetchError; class InventoryFetchError; class VendorInventoryFetchError; class VendorInventoryOption; class VendorInventoryListing; kind_of(registration_types); sale_status_of(product_status); sale_status_by_vid(listings, log) 외 13 |
| src/coupang_analytics/company_stock.py | 290 | 7 | 4 | 회사보유재고 — 재고현황 구글시트(창고별) → 관리대장 '회사보유재고' 열 역기록. SSOT=designs/LEDGER_REGISTRY.md. | class StockResult; name_key(name); parse_qty(v); resolve_tab(client); stock_text(by_wh); read_stock(rows); apply_to_workbook(wb, stock, cache, title_of); write_company_stock(client, stock, dry_run, sheet, title_of, ask, cache, log) 외 1 |
| src/coupang_analytics/company_stock_match.py | 215 | 3 | 1 | 회사보유재고 매칭 — 관리대장 상품명 ↔ 재고현황 상품명(D-072·소유자 2026-10-16 "재고현황 수정"). | codes(text); build_index(stock); match_rules(stock, idx, ledger_name, coupang_title); text_of(stock, keys, stock_text); load_cache(out_dir); save_cache(cache, out_dir); from_cache(cache, stock, ledger_name, title, rule); judged_none(cache, ledger_name, title) 외 1 |
| src/coupang_analytics/config.py | 355 | 68 | 2 | 전역 상수·정책값 (SSOT: designs/DESIGN.md). | type_dwell(text); log_ts(); format_log(msg); apply_rank_nav_delay_override(log); apply_rank_images_override(log); apply_proxy_override(log) |
| src/coupang_analytics/contractor_sheet.py | 290 | 7 | 2 | 셀독 계약자별 상품 현황 — 자료 모으기·상품 묶기·셀독/개인 판정·10개 규칙(D-357·D-358 · T-132). | class Item; class Prod; class Biz[title]; class Report; norm(text); week_days(date_to); load_product_rows(out_dir, acc, since); load_inventory(out_dir, acc, since) 외 8 |
| src/coupang_analytics/contractor_sheet_judge.py | 185 | 2 | 1 | 셀독 계약자별 상품 현황 — 판정 3단 중 ③ AI 판정 + 판정표 파일(설계안 3절 · 전역 AI 매칭 규칙 · D-358). | tokens(text); is_candidate(name, ledger_tokens); load(path); save(path, data); append(data, acc, vid, entry); build_user(ledger, cands); parse(obj, n, ledger); judge_account(acc, prods, ledger, data, ask, log, now) |
| src/coupang_analytics/contractor_sheet_xlsx.py | 220 | 5 | 1 | 셀독 계약자별 상품 현황 — 엑셀 서식(시안 `output/_설계_261119_셀독고객별시트/셀독_계약자별상품현황_시안.xlsx` 15:10 이후본 = 기준). | sheet_names(bizs); product_url(pid, vid); biz_sheet(ws, b, days); summary_sheet(ws, bizs, linked); build_workbook(rep) |
| src/coupang_analytics/contractor_stage.py | 244 | 10 | 11 | 셀독 계약자별 상품 현황 — 매일 06:00 앱이 한 번(D-361 ① · ① 판매수집 직후 실행 대체) · 로그인·브라우저 없음(설계안 4절 · T-132). | build_report(accounts, out_dir, run_day, date_to, ask, log, now, data_day); report_path(out_dir, run_day); push_gsheet(wb, url, log, client_factory); run_stage(input_list, date_to, run_day, ai_key, designated, out_dir, on_log, gsheet_url, client_factory, ask, data_day); daily_due(now, out_dir); wait_reason(now, out_dir); run_daily(input_list, now, ai_key, out_dir, on_log, gsheet_url, client_factory, ask) |
| src/coupang_analytics/credstore.py | 77 | 27 | 0 | PC별 비밀번호 저장소 (Windows DPAPI, 사용자 스코프 암호화). | class CredStore[set_password, get_password] |
| src/coupang_analytics/daily_snapshot.py | 109 | 20 | 0 | 수집 원본 날짜별 보관 — output/{종류}/{계정ID}/{YYYY-MM-DD}.json.gz (소유자 승인 2026-11-06). | has_day(out_dir, dirname, account_id); complete_files(out_dir, dirname, account_id); keep_before_overwrite(path, today, new); save(out_dir, dirname, account_id, payload, partial) |
| src/coupang_analytics/date_basis.py | 252 | 6 | 6 | 결과 통계 시트 날짜 칸 기준 = 판매일(D-368·D-369) — 옛 기준(칸 = 판매일+1) 마스터를 새 판 첫 실행 때 한 번 하루 당김. | class DateBasisError; has_mark(wb); mark(wb, note); votes(wb, out_dir); judge(wb, out_dir); shift_back(wb, out_dir); ensure_sales_date_basis(out_dir, log) |
| src/coupang_analytics/detail_images.py | 293 | 2 | 0 | 상품 상세페이지 이미지 추출 — 사용자의 **실제 Chrome 세션에 CDP로 붙어**, 현재 열려 있는 | class ExtractResult; collect_image_urls(page); extract_from_page(page, out_root, gallery, detail, log); extract_via_cdp(cdp_url, out_root, gallery, detail, log, connect_tries) |
| src/coupang_analytics/gsheet.py | 48 | 5 | 0 | 구글 시트 URL/ID 파싱 — `sheet_id_from_url` 만 남음. | sheet_id_from_url(url); sheet_link(doc_id, gid, row) |
| src/coupang_analytics/gsheet_api.py | 417 | 102 | 2 | 구글 스프레드시트 읽기/쓰기 — **서비스계정 인증**(Sheets API v4). | class GSheetError; load_sa_info(store, path); store_sa_json(raw_json, store); service_account_email(store); hidden_rows_from_response(resp); class GSheetClient[meta, title, sheet_titles, sheet_id, grid_row_count …]; check_access(url_or_id, store, sa_path) |
| src/coupang_analytics/gsheet_contractor.py | 116 | 2 | 2 | 셀독 계약자별 상품 현황 → 구글시트(설계안 11절 안1 · D-358 ⑩) — 매일 같은 시트를 통째 덮어쓰기. | cond_format_requests(ws, gid); plan_gids(old_ids, titles); push_report(client, wb, log, now) |
| src/coupang_analytics/gsheet_fill.py | 147 | 5 | 2 | 결과 구글시트 → 마스터 **빈 칸 채우기**(실행 시작 때 · T-159 · 소유자 11-23 '운용 마스터는 매일 처음 시작시 현행화'). | read_stat_grids(client, wb); fill_blank_cells(wb, grids, skip_labels, on_log) |
| src/coupang_analytics/gsheet_index.py | 878 | 6 | 2 | 출력 결과 구글시트의 `계정목록` 시트 생성·동기화 (Sheets API). | class IndexRow; class ExistingRow; class SyncPlan; plan_sync(existing, desired); marketing_key(account_id, product); read_marketing(client, sheet); apply_marketing(accounts, marketing_map); roster_from_workbook(wb, stats_gids) 외 4 |
| src/coupang_analytics/gsheet_stats.py | 332 | 11 | 4 | 출력 결과 구글시트의 **사업자별 통계 시트** 쓰기 — openpyxl 마스터 워크북을 그대로 미러링. | worksheet_to_requests(ws, sheet_id, index_gid, doc_id); push_statistics(client, wb, on_log); read_staff_keywords(client, wb); merge_staff_keywords(client, wb, on_log) |
| src/coupang_analytics/holiday_kr.py | 132 | 8 | 0 | 한국 공휴일·영업일 (POLICY `HOLIDAY_KR`). SSOT=designs/SETTLEMENT_MODULE.md §2. | class HolidaySourceError; is_business_day(d, holidays); next_business_day(d, holidays); add_business_days(start, n, holidays); substitute_holidays(entries); holidays(year, fetch, cache_dir, extra) |
| src/coupang_analytics/holiday_source.py | 100 | 5 | 1 | 공휴일 실 소스 — 한국천문연구원 특일정보 API(data.go.kr `getRestDeInfo`). SSOT=designs/SETTLEMENT_MODULE.md §2. | class HolidayApiError; parse_rest_days(payload, year); make_fetch(service_key, http_get, timeout); fetch_from_store(store, **kw) |
| src/coupang_analytics/human_mouse.py | 158 | 2 | 1 | 사람처럼 마우스 이동·스크롤·호버를 **실제 브라우저 입력**으로 재현(위조 아님, 실제 Input 이벤트). | human_move(page, x, y); human_scroll(page, bursts); approach_search(page); browse_serp(page) |
| src/coupang_analytics/human_typing.py | 194 | 2 | 1 | 사람처럼 한 글자씩 실제 키보드로 입력 — 붙여넣기(비신뢰 input) 대신 **신뢰 키이벤트**. | human_key_delay(); type_focused(page, text, jamo, delay) |
| src/coupang_analytics/input_list.py | 764 | 49 | 4 | 입력 분석용 엑셀 파싱 (계정·상품·옵션 계층). | class Option; class Product[display_title]; class Account[label]; class InputList; account_labels(rows); read_xlsx_rows(path); class PwCandidate; parse_password_candidates(rows) 외 11 |
| src/coupang_analytics/kw_ai.py | 344 | 7 | 1 | AI 기반 키워드 앵커 추출 + 관련성·쇼핑성 판정 (OpenAI ChatGPT). | class KeywordAIError; analyze_product(title, api_key, model, n); generate_keywords(title, use, identities, attributes, api_key, model, n); judge_keywords(title, candidates, api_key, model, use, core, identities); select_keywords(title, candidates_info, use, core, identities, n, api_key, model); recommend_title(current_title, keywords, brand, api_key, model) |
| src/coupang_analytics/kw_metrics.py | 43 | 5 | 2 | 키워드의 쿠팡 1페이지 경쟁 지표. | class KeywordCompetition[rocket_ratio]; page1_competition(browser, keyword) |
| src/coupang_analytics/kw_recommend.py | 441 | 6 | 7 | 키워드 추천/선정 — AI 용도·핵심(core) + AI 조합생성 + 핵심/연관 판정 + 핵심 밀착 선정. | class KeywordRec; class TrackKeyword; comp_from_idx(comp_idx); select_keywords_light(title, naver, ai_key, n, browser, log, exclude); recommend(seed_keyword, naver, browser, top_n); recommend_from_title(title, naver, browser, ai_key, top_n); rank_label(rank); keyword_in_title(keyword, title) 외 2 |
| src/coupang_analytics/kw_suggest.py | 78 | 3 | 1 | 쿠팡 자동완성(검색어 추천) 수집 — 키워드 선정 후보 소스. | class SuggestError; fetch_suggestions(browser, prefix); collect_suggestions(browser, seeds, log) |
| src/coupang_analytics/kw_volume.py | 152 | 9 | 0 | 네이버 검색광고 키워드도구 API — 월 검색량 + 연관 키워드. | class KeywordVolume[total, total_clicks]; class NaverCredentials; parse_credentials_file(path); class NaverAdApi[related_keywords, related_keywords_multi] |
| src/coupang_analytics/login_pacer.py | 194 | 6 | 2 | PC 공용 로그인 간격 + 정산 로그인 차단 뒤 쉼 — D-465(소유자 2026-12-14 18:19). | class PaceStop; default_path(); class Pacer[start_rest, before_submit]; pacer(); use(p); settle_scope(until); before_submit(log); start_settle_rest(log) |
| src/coupang_analytics/login_today.py | 233 | 16 | 1 | 그날 로그인 실패 기록 — D-068(소유자 2026-10-16). | fingerprint(account_id, pw); record_failure(account_id, reason, pw, out_dir, today, now); record_success(account_id, pw, out_dir, now); success_first(account_id, pws, out_dir, now); proven_ok(account_id, pw, out_dir, now); refused_today(account_id, pw, out_dir, now); held_value(account_id, pw, out_dir); held_accounts(out_dir) 외 2 |
| src/coupang_analytics/manual_keywords.py | 65 | 2 | 4 | 키워드 추천 탭 [선택 키워드 저장] → **결과파일의 그 상품 블록에 키워드 추가** + 결과 구글시트 반영(F2·D-033). | class ManualKeywordError; apply_manual_keywords(account_id, business, ledger_name, keywords, out_dir, gsheet_output_url, on_log) |
| src/coupang_analytics/match_anchor.py | 99 | 12 | 1 | 대장 줄 ↔ 쿠팡 VID **매칭 고정(앵커)** 저장소 — D-009(소유자 2026-10-09). | anchor_path(out_dir); key_of(name); class AnchorFileError; load_anchors(account_id, path); save_anchors(account_id, anchors, path); match_result_path(out_dir); save_match_result(account_id, mapping, path); save_ledger_amounts(account_id, amounts, path) 외 1 |
| src/coupang_analytics/memory_log.py | 209 | 5 | 1 | 실행 로그 `[메모리]` 줄(D-346 ④ · T-113) — 야간 무인 실행의 메모리를 로그만 보고 알 수 있게. | pc_memory_mb(); chrome_usage(); class Sample; measure(); class Tracker[reset, line, mark, around, state …] |
| src/coupang_analytics/payout.py | 149 | 11 | 1 | 정산 지급 정책 6종 (POLICY `PAYOUT_*` — 윙 최종액은 금액만·지급일은 쿠팡 정산캘린더). SSOT=designs/SETTLEMENT_MODULE.md §3. | class PayoutEstimate; week_sunday(d); payout_date(policy, week_end, revenue_month, holidays); rg_payout_date(ratio, period_start, period_end, holidays); first_payout_70(policy, rows); payout_amount(policy, row_amounts); estimate(policy, holidays, week_end, revenue_month, row_amounts) |
| src/coupang_analytics/pipeline.py | 905 | 16 | 21 | 전체 실행 오케스트레이션(`run_full`) — **계정별로 처음부터 끝까지 완결 + 이어서 하기 지원**. | resumable_progress(out_dir); class RunPlan; plan_run_mode(newall, redo, meta, master, date_from, date_to, date_label, designated); column_dates(label_iso); run_title(keywords_off); run_log_labels(keywords_off, resume, redo_today, carry); preflight_sync_check(wb, input_list, log); compute_coupang_checks(report_acc, inv_status, date_iso) 외 2 |
| src/coupang_analytics/pipeline_gsheet.py | 411 | 12 | 14 | 파이프라인 ↔ 구글시트 연동(입력 관리대장·결과 시트)·백업·마스터 복원. | restore_master_from_gsheet(out_dir, url, on_log); backup_sources(out_dir, input_url, output_url, on_log); pull_gsheet_keywords(wb, output_url, log); pull_gsheet_blank_cells(wb, output_url, skip_labels, log); push_ledger_inventory(input_url, log, out_dir); push_company_stock(stock_url, input_url, log); inject_company_stock(wb, stock_url, log); push_coupang_checks(registry_url, checks, log) 외 1 |
| src/coupang_analytics/pipeline_paths.py | 153 | 24 | 2 | 파이프라인 공용 경로/단계 헬퍼 (leaf 모듈 — pipeline·pipeline_ranks·pipeline_gsheet 공유). | run_day_column(day); column_label(date_label); master_exists(out_dir); run_days(marker); write_run_stage(stage, out_dir, day, record_day); mark_run_day(day, stage, out_dir); read_run_stage(out_dir); read_last_run_stage(out_dir) |
| src/coupang_analytics/pipeline_process.py | 504 | 3 | 6 | ① 판매수집 — 상품/옵션 처리(_process_account·_process_option·블록 정리) + ② 키워드 검색량 매 실행 갱신(D-096). | purge_uncollected_vidless(wb, acc, log) |
| src/coupang_analytics/pipeline_ranks.py | 921 | 12 | 14 | ③ 순위(노출조회) — 반자동 검색(자동 타이핑+Enter·화면만 읽음)·egress 회전·track_ranks_stage. | rotation_can_rotate(); drive_rank(offscreen, run_once, log, should_stop, halt_reason, progress); track_ranks_stage(out_dir, on_log, should_stop, gsheet_output_url, stock_url, date_label, run_date) |
| src/coupang_analytics/pipeline_sales.py | 842 | 21 | 19 | ① 판매수집 엔진 — 로그인·발견(상품조회/판매분석/재고)·계정별 처리(_process_account). | account_profile(account_id); class NeedLogin; class LoginBlocked; class LoginCredentialError; class LoginPwRecentlyRefused; class AccountSuspended; try_login_once(account_id, password, on_log, wait_otp) |
| src/coupang_analytics/pipeline_stages.py | 182 | 14 | 6 | 단계 조립(①판매수집 → ②키워드 선정 → ③반자동 순위 → 재고 역기록) — 단일 구현(정리 B6, 2026-10-10). | class StagePlan; plan_resume_stages(marker, prog); run_stages(input_list, plan, ai_key, naver, date_from, date_to, date_label, get_password, carry, redo_today, designated, grow, rank_date_label, should_stop, gsheet_input_url, gsheet_output_url, registry_url, stock_url, on_log) |
| src/coupang_analytics/power.py | 54 | 3 | 1 | 무인 실행 중 Windows 디스플레이/시스템 절전 억제(keep-awake). | keep_awake(active) |
| src/coupang_analytics/product_info.py | 109 | 6 | 1 | 상품 정보 날짜별 보관 — 상품조회/수정(vendor-inventory/search) 응답에서 정산이 쓸 칸만 옵션(vid)별로 뽑아 쌓는다(T-100·D-296 ③·D-316·D-318 ④). | extract(bodies); archive(out_dir, account_id, bodies, log, base_day); lookup(out_dir, account_id, on) |
| src/coupang_analytics/product_match.py | 377 | 4 | 2 | 입력 대장 상품 ↔ 쿠팡 발견(등록) 상품 매칭 → **추적 범위를 대장 상품으로 한정**. | build_tracked(ledger, res) |
| src/coupang_analytics/product_match_ai.py | 421 | 8 | 5 | 관리대장 상품명 ↔ 쿠팡 등록상품 **AI 중심 매칭**(D-009·소유자 2026-10-09). | class Pick; class MatchOutcome; similarity(lp, d, expo); shortlist(lp, cands, discovered, expo, k); build_request(ledger, lines, cand_ids, discovered, expo); parse_response(obj, lines, cand_ids); match_ledger(ledger, discovered, anchors, vendor_ok, ask, expo, today, embed); resolved(out) 외 2 |
| src/coupang_analytics/product_naming.py | 56 | 3 | 0 | 결과 블록 이름 현행화 — ③순위 검색결과의 **실제 노출상품명**으로(D-013 보완·소유자 2026-10-09). | serp_title(name); rename_to_exposed(wb, biz, pname, serp_name, log) |
| src/coupang_analytics/promo_sheet.py | 136 | 4 | 2 | 관리대장 '체험단' 시트 → 체험단 시작일 자동 연결(D-086·소유자 2026-10-19). | class PromoRow; parse_promo_rows(rows); read_promo_sheet(url_or_id, store, log); apply_promo_starts(wb, promo, log) |
| src/coupang_analytics/proxy_blocklist.py | 171 | 4 | 2 | 노출순위(③) egress IP 차단목록 — 차단 이력이 있는 egress IP를 기억해 재사용을 피한다. | parse_ip(text); load(); save(data); is_blocked(ip, data); entry(ip, data); record(ip, reason); count(data); resolve_egress_ip(browser, log) |
| src/coupang_analytics/proxy_manager.py | 234 | 4 | 0 | proxy_manager.py | class ProxyConfigurationError; class ProxyNode[endpoint, redacted_url]; class ProxyManager[load_proxies, load_from_file] |
| src/coupang_analytics/proxy_pool.py | 215 | 11 | 3 | 노출순위(rank) 검색 전용 프록시 — 비로그인 공개검색을 고정 IP 뒤에서 수행(2026-10-01 소유자 결정). | proxy_file_path(); load_manager(); rank_proxy(mgr); rank_proxy_url(reload); rank_proxy_or_skip(log); public_search_proxy(log); rank_proxy_pool_urls(); pick_rank_proxy(tried, log) 외 2 |
| src/coupang_analytics/rank.py | 274 | 10 | 4 | 검색 노출순위(Q2) — 비로그인 검색에서 광고 제외 오가닉 순위. | human_type_query(page, text); class RankBlocked; class SearchItem; extract_items(page); make_matcher(product_ids, vendor_item_ids, name_substr); warmup(browser); parse_serp_rank(page, matchers, max_rank); organic_rank(browser, keyword, matches, max_rank) |
| src/coupang_analytics/rank_schedule.py | 236 | 8 | 1 | ③ 노출순위 '재는 날' — 체험단 10일 매일 · 나머지는 계정 2묶음이 하루씩 번갈아(격일) (D-362 · 처음 D-257 3일 간격). | class RankPlan[turn, group_of]; account_key(wb, biz); load_plan(wb); assign(weights, groups, n); refresh_groups(wb, today, log); promo_start(wb, biz, product); ever_measured(wb, biz, product, keyword); is_due(plan, key, day, promo, measured) 외 3 |
| src/coupang_analytics/registry.py | 106 | 6 | 8 | 셀독계정상품이력관리원장 — 동기화 진입점(대장 → 원장 + 이력)과 공개 API. SSOT=designs/LEDGER_REGISTRY.md. | class SyncResult; sync(reg, snap, now, judge) |
| src/coupang_analytics/registry_apply.py | 165 | 1 | 6 | 셀독계정상품이력관리원장 — 대장 스냅샷을 원장 줄·이력으로 반영(계정·상품 추가/수정/관리중단/재개). SSOT=designs/LEDGER_REGISTRY.md §4. |  |
| src/coupang_analytics/registry_core.py | 143 | 7 | 1 | 셀독계정상품이력관리원장 — 핵심 자료구조(원장·이력 상태 계산·실행 컨텍스트). SSOT=designs/LEDGER_REGISTRY.md. | class RegistryGuardError; class RegistryIntegrityError; class Registry[account_ids, account_rows, row_status, mistaken_ids, next_no] |
| src/coupang_analytics/registry_gsheet.py | 445 | 11 | 6 | 셀독계정상품이력관리원장 — 구글시트 입출력(시트 5개 생성·서식·읽기·쓰기)·로컬 백업·실행. SSOT=designs/LEDGER_REGISTRY.md. | registry_from_values(raws); load_registry(client); save_registry(client, reg, res, now); write_coupang_check(client, checks, dry_run, on_log, lock_path); init_sheets(client, log); backup_local(raws, backup_dir, now, log); run_backfill(client, snapshots, log, dry_run, backup_dir, lock_path); run_sync(client, read_ledger, now, log, dry_run, backup_dir, lock_path, judge) |
| src/coupang_analytics/registry_history.py | 133 | 5 | 2 | 셀독계정상품이력관리원장 — 과거 시점 복원(as_of)·관리기간(managed_between)·무결성 점검. SSOT=designs/LEDGER_REGISTRY.md §7·§8. | as_of(reg, at); managed_between(reg, start, end); check_integrity(reg) |
| src/coupang_analytics/registry_input.py | 92 | 1 | 4 | 셀독계정상품이력관리원장 — 원장 → 앱 입력 변환(2단계 앱 연계). SSOT=designs/LEDGER_REGISTRY.md §10-1. | to_input_list(reg, as_of, on_log); password_map(reg); previous_password(reg, account_id) |
| src/coupang_analytics/registry_judge.py | 108 | 5 | 0 | 셀독계정상품이력관리원장 — 상품명 변경 의심 쌍 자동 판단(D-070·소유자 2026-10-16 "AI 가 판단해서 보정하고 자동 진행"). | loose_key(name); load_anchor_file(path); make_judge(ask, anchors, log); judge_account(reg, snap, old, new) |
| src/coupang_analytics/registry_lock.py | 83 | 26 | 0 | 셀독계정상품이력관리원장 — 원장 쓰기 동시 실행 잠금. SSOT=designs/LEDGER_REGISTRY.md §10-1. | class RegistryLockError; registry_lock(path, wait_sec, on_log) |
| src/coupang_analytics/registry_model.py | 324 | 19 | 2 | 셀독계정상품이력관리원장 — 열 정의·값 정규화·관리대장 파서(원장용 스냅샷). SSOT=designs/LEDGER_REGISTRY.md. | valid_account_id(aid); canon(v); canon_pw(v); class HistRow; class RegRow[key]; class SnapProduct; class SnapAccount[stopped]; class LedgerSnapshot[ref] 외 1 |
| src/coupang_analytics/registry_rename.py | 174 | 3 | 4 | 셀독계정상품이력관리원장 — 이름 변경(상품명·계정아이디) 보류·승인·반려. SSOT=designs/LEDGER_REGISTRY.md §6. |  |
| src/coupang_analytics/registry_settle.py | 186 | 8 | 1 | 셀독계정상품이력관리원장 — 정산 전용 계정(관리대장에 없는 위탁·우리 사업자 계정) 시트와 그 변경이력(D-103). | class SettleSheetError; class SettleRow[active, label]; parse_settle(values); replay(history_values); diff(prev, cur); ensure_sheets(client, log); sync_settle(client, now, log, dry_run); import_rows(client, accounts, skip_ids, own_ids, today) |
| src/coupang_analytics/report.py | 85 | 13 | 1 | 판매분석 '상품별 판매 리포트'(VENDOR_ITEM) 파싱. | class OptionMetric; parse_by_option(path) |
| src/coupang_analytics/run_result.py | 236 | 11 | 2 | 앱 [실행 결과 종합](D-168 앱 쪽 · D-172 판정 '원인 --> 결과') — ①②③·재고 역기록 실행 끝 블록. | is_error(stage, msg); verdict(crashed, stopped, failed, unfilled, unmatched); class RunSummary[enter, saved, close_now, block] |
| src/coupang_analytics/sales_dashboard.py | 267 | 4 | 1 | 통합 판매현황 상단 대시보드 집계(순수 로직·오프라인) — SSOT=designs/SALES_SUMMARY.md §5-1(소유자 2026-10-21). | class Point; class Kpi; class AccountRank; class Dashboard; last_full_week(yesterday); prev_month_same(yesterday); recent_month(yesterday); short_name(label) 외 6 |
| src/coupang_analytics/sales_history.py | 136 | 57 | 1 | 판매분석 판매금액 날짜별 누적 — output/판매분석_일별/{계정ID}/{YYYY-MM}.json (소유자 2026-10-13 · 달 파일 D-243 ③). | record(out_dir, account_id, date_from, date_to, metrics); record_period(out_dir, account_id, key, date_from, date_to, metrics); load_daily(out_dir); load_account(out_dir, account_id); load_periods(out_dir) |
| src/coupang_analytics/sales_summary.py | 242 | 42 | 0 | 통합 판매현황 집계(순수 로직·오프라인) — SSOT=designs/SALES_SUMMARY.md(소유자 2026-10-15·2026-10-21). | class Col; class Row; class AccountBlock; class Section; class Summary; month_key(d); week_monday(d); periods(yesterday, weeks, first) 외 8 |
| src/coupang_analytics/session_state.py | 263 | 2 | 1 | 세션 관측(observability) — 추측 대신 실측을 위한 상태 테이블 + 이벤트 로그(평문 SQLite). | failure_type_of(code, detail); is_global_signal(failure_type); observe_session_ok(account_id, final_url, auth_redirect, elapsed_ms, db_path); observe_reauth_required(account_id, final_url, db_path); observe_auth_success(account_id, final_url, elapsed_ms, db_path); observe_auth_failure(account_id, failure_type, final_url, db_path); observe_collection_done(account_id, db_path); observe_collection_empty(account_id, db_path) 외 3 |
| src/coupang_analytics/settlement_accounts.py | 169 | 17 | 3 | 정산 다운로드 입력 = 소유자가 주는 계정 파일(텍스트: 계정ID · 비번 · 대표자-사업자) — 관리대장 대신(2026-10-06). | class AccountsFileError; class SettleAccount; parse_accounts_text(text); read_accounts_file(path); login_passwords(a, store); alt_key(account_id); save_ledger_alternates(store, cands); display_name(a) 외 4 |
| src/coupang_analytics/settlement_additional_pay.py | 61 | 9 | 0 | 윙 추가지급(정산 > 추가지급) — 정산서 반영(D-116 ③①). | months_of(base, acct, snap); summarize(months); paid_by_day(months) |
| src/coupang_analytics/settlement_ads.py | 318 | 6 | 3 | 광고비·밀크런 원천 월별 수집 — 1원 정산(D-116 ③④⑤). 조회·보고서 요청·받기만(광고 설정은 건드리지 않음). | class NoAdCenter; html_login(exc); due_months(start, today); progress_months(start, today); refetch_months(folder, acct); left_months(folder, acct, start, today); pick_report(reports, ym, n_campaigns); report_xlsx(body) 외 1 |
| src/coupang_analytics/settlement_amount.py | 60 | 1 | 0 | 정산 금액 식 3종. SSOT=designs/SETTLEMENT_MODULE.md §4 (근거 COUPANG_SETTLEMENT_DOMAIN.md §3). | class MpRevenue; mp_revenue(sales, seller_coupon, fee, myshop_fee, deduction); rg_payout(settlement_target, milkrun, ads, cfs); class RgProfit; rg_home_profit(sales, seller_coupon, fee, fulfillment, ads, review_event, inventory_compensation) |
| src/coupang_analytics/settlement_confirmed.py | 465 | 3 | 10 | 쿠팡 확정 장부 만들기 — 계정ID × 판매 달(D-419 ② · T-188). 읽는 쪽 = `settlement_confirmed_read` · 월별 엑셀 = `settlement_confirmed_month`. | class Month[all_rows, settle_files]; collected_days(base); gather(base, today, days); reasons(m, day); build_body(m, day); rows_digest(rows); order_digest(rows); covers(old, new) 외 9 |
| src/coupang_analytics/settlement_confirmed_month.py | 131 | 1 | 5 | 쿠팡 확정 장부 월별 엑셀(`월별/{YYYY-MM}.xlsx`) — 계정·채널별 판매·수수료·정산대상·공제 항목별·최종지급·확정 여부·확정일·못 닫는 사유(D-419 ②). | rows(pairs); write(root, idx, ym, pairs, on_log) |
| src/coupang_analytics/settlement_confirmed_read.py | 140 | 11 | 0 | 쿠팡 확정 장부(`output/정산확정`) 읽기 — 닫힌 달 = 장부 값, 안 닫힌 달 = 원본(D-419 ② · T-188). 장부 만들기 = `settlement_confirmed`. | class ConfirmedBroken; file_key(path); encode(body); decode(data); digest(data); case_path(root, aid, ym); use(root); sheets(path) 외 3 |
| src/coupang_analytics/settlement_consignor_gsheet.py | 240 | 8 | 3 | 위탁자 정산서(3차 형식) → 구글시트 그리기 · 검산 · 탭 PDF 내보내기 (T-38 S3). | class StatementCheckError; class TabPlan; class StatementPlan[months, pdf_gids]; check(d); check_all(ds); month_label(d); tab_title(d); plan_tabs(ds) 외 5 |
| src/coupang_analytics/settlement_consignor_gsheet_fixed.py | 291 | 3 | 2 | 위탁자 정산서(3차 형식 · 구글시트) 위탁자 탭 — 고정 형식(D-343): 항목 줄은 계정·달과 상관없이 늘 같은 자리 · 값 없으면 공란. | amt(v, **kw); fixed_shape(d); page1_groups(d, issued); page2_head(d, title); detail_pages(d, issued); consignor_sheet(d, issued) |
| src/coupang_analytics/settlement_consignor_gsheet_layout.py | 339 | 9 | 0 | 위탁자 정산서(3차 형식 · 구글시트) 그리기 바탕 — 색·칸 서식·행 쌓기(Page)·쪽 나누기·Sheets API 요청 만들기. | class StatementLayoutError; col(x); tf(size, bold, color); cell(value, size, bold, color, bg, align, fmt, runs, wrap, valign, pad); amt(v, signed, size, bold, bg, color); won(v); class Page[row, spacer, height]; head(pg, title, sub, who) 외 11 |
| src/coupang_analytics/settlement_consignor_gsheet_pages.py | 221 | 5 | 1 | 위탁자 정산서(3차 형식 · 구글시트) 공용 이름·금액 도우미 + 달 요약 탭(행 묶음 Page). | pending(d); shown_status(d); line_amounts(d); separate_total(d); coupang_took(d); who_line(d, issued); flow_sum(d, word); summary_values(d) 외 3 |
| src/coupang_analytics/settlement_consignor_month.py | 171 | 17 | 10 | 위탁자 정산서 3차 형식(구글시트) — 숫자 만들기: 계정 1개 × 판매 달 1개 → 정산서 자료 dict + 자동 검산. T-38 계획 S2 | class ConsignorJudge; load_judge(inputs, added, names); lines_2025(led, aid); account_source(ctx, acct); sale_months(src); build_month(ctx, account, month, judge); failed_checks(data) |
| src/coupang_analytics/settlement_consignor_month_calc.py | 517 | 13 | 5 | 위탁자 정산서 3차 형식 — 한 달 계산 상태(MonthState) + 1~4 판매(확정·정산 예정) + 5 광고비. T-38 S2(샘플 `s03_compute.py` Month 의 | jl(v); kst_day(iso); kst_month(iso); cum_round(xs, target); pct(x); month_end(m); class MonthState[managed, is_m, vid_pid, vid_managed, managed_vid …]; sales(st) 외 6 |
| src/coupang_analytics/settlement_consignor_month_cost.py | 458 | 10 | 9 | 위탁자 정산서 3차 형식 — 6 창고·배송비 · 7 밀크런 · 8 재고 보상 · 6·7·8 상품 자료 전 금액 나누기 · 9 계정 공통 · 비중(10 별도 입금 = `_sep`). | logistics(st); milkrun(st); compensation(st); alloc_pending_costs(st); other_common(st); expect_values(st); reg_rows(inventory, mpids, is_mv); reg_month(rows, month) 외 2 |
| src/coupang_analytics/settlement_consignor_month_dep.py | 228 | 5 | 4 | 위탁자 정산서 3차 형식 — 11 날짜별 입금 · '어디로 갔나요'. T-38 S2(샘플 `s03_compute.py` deposits·_dep_rows 를 나눔 · 계산식·순서 그대로). | hold_release_notes(line_info, month); deposits(st, lines8, applied); dep_rows(st, net_coupang, sep_int); flow(st, rows) |
| src/coupang_analytics/settlement_consignor_month_milk.py | 79 | 3 | 0 | 위탁자 정산서 3차 형식 — 7 밀크런을 쿠팡이 뺀 지급 줄 찾기(T-179 ⑩). `settlement_consignor_month_cost.milkrun` 이 부름 · 순수 함수. | milk_months(files, lines) |
| src/coupang_analytics/settlement_consignor_month_names.py | 78 | 1 | 1 | 위탁자 정산서 3차 형식 — 2쪽 상품 줄 묶기(AI 판정표 `상품이름_판정.json` · D-241 ③). T-38 S2(샘플 `s03_compute.py` | name_groups(st, active); candidate(st, pid) |
| src/coupang_analytics/settlement_consignor_month_out.py | 315 | 5 | 6 | 위탁자 정산서 3차 형식 — 원 단위 상품표 · 9 계정 공통 반영 · 자동 검산 · 판단 문장 · 결과 dict 조립. | product_table(st, merged); rg_kinds(st, line6); common_row(cat); common_out(st); coupang_by_cat(st); cash_gap(cc); checks(st, out, lines8); month_status(pending, late) 외 5 |
| src/coupang_analytics/settlement_consignor_month_sep.py | 76 | 2 | 5 | 위탁자 정산서 3차 형식 — 10 별도 입금(D-236 · 정산 금액에 넣음): 우대수수료 환급 2줄 + 추가지급 1줄(D-343 고정 3줄). | separate(st) |
| src/coupang_analytics/settlement_consignor_month_unpaid.py | 147 | 3 | 2 | 위탁자 정산서 3차 형식 — 쿠팡이 청구했지만 아직 안 뺀 비용(광고·밀크런·물류비)의 갈래(T-201 · D-309 ① · D-443) · st = MonthState. | pct(v); final_done(st, ch); later_paid(st, ch); no_money(st, ch); cost_state(st, rest); scale(st, col, cat, k); cfs_rest(st, chk, tot_all); milk_settle(st, total, by_date, path) |
| src/coupang_analytics/settlement_consignor_month_wingad.py | 208 | 5 | 2 | 위탁자 정산서 3차 형식 — 5 광고비 중 쿠팡이 지급 줄에서 이미 뺀 금액의 달·위치와 아직 안 뺀 몫(T-186). `settlement_consignor_month_calc.ads` 가 부름 · st = MonthState. | ad_months(bills, lines, rg); ad_deducted(st, rg_lines, as_is) |
| src/coupang_analytics/settlement_consignor_pdf.py | 253 | 3 | 5 | 위탁자별 정산서 PDF 묶기(D-260 · 소유자 11-16 "PDF로 위탁자별 파일 다시 내보내줘"). | class ConsignorPdfError; summary_title(d); ordered(ds); month_summary_sheet(ds, issued); pdf_name(ds); consignor_pdf(session, clients, ds, issued, out_dir); load_data(folder, accounts, months); run(folder, sheets, issued, out_dir, session, client_for, accounts, months, log) |
| src/coupang_analytics/settlement_docs.py | 479 | 10 | 2 | 정산 월자료(D-161 2단계 · D-170 소급 단계 · D-171) — 조회만으로 받는 달 단위 근거 자료와 RG 반품내역. | due_months(kind, today); months_after(lag_days, today); call_html(page, method, path, body); parse_invoice_table(html, head); fetch_purchase_tax(html_call, f, t, gap); fetch_consign_tax(html_call, f, t, gap, max_pages); fetch_live(call, ym, gap); fetch_order_detail(call, f, t, gap) 외 6 |
| src/coupang_analytics/settlement_docs_request.py | 200 | 2 | 3 | 정산 요청형 월자료(D-171 N8 · D-170 회차 예산) — 부가세 신고 상세(윙·로켓그로스)를 '요청 → 생성 대기 → 받기'로. | plan(jobs, account, today, now, since, rg); unrequested(jobs, account); is_stalled(j, now); stalled(jobs, account, now); wing_body(j); rg_body(j, now_ms); request(picked, post, save, record, gap, now); check(report, body, f, t) 외 2 |
| src/coupang_analytics/settlement_evidence.py | 192 | 5 | 0 | 정산 증빙 원본 전체 받기 — 순수 계산 부분(D-067). 브라우저 단계는 settlement_evidence_web. | business_of(label); account_folder(base, label); month_windows(start, end); missing_cost_weeks(reports); check_daily(rows, ws, we); check_items(rows, q, m); refund_file_name(json_items, started); listing_rows(folder) 외 6 |
| src/coupang_analytics/settlement_evidence_web.py | 640 | 3 | 4 | 정산 증빙 원본 전체 받기 — 쿠팡 화면 단계(D-067). 2026-10-15 니코에이블에서 실제로 받힌 방식 그대로. | sales_originals(T, b, start, end, out); refund_last_day(end); refund_request(T, b, label, start, end); refund_fetch(T, b, label, req, out, wait_min); refund_unfinished(mine, asked); wing_statements(T, b, label, start, end, out); wallet(T, b, label, out); rg_ad_milkrun(T, b, label, start, end, out) 외 5 |
| src/coupang_analytics/settlement_experience.py | 110 | 7 | 1 | 체험단 비용(관리대장 두 번째 시트 '체험단') — 사업자별 고객(계약자) 부담·디프픽(우리) 부담 구분 · 정산금액에서 차감하지 않고 표시만. | norm(s); load(out, input_url, supplement); assign(rows, businesses); lines(rows); totals(ls) |
| src/coupang_analytics/settlement_fee_rules.py | 190 | 3 | 0 | 정산 지급 전 예상 규칙값 — 쿠팡 줄이 아직 없을 때만 쓰는 계정 정액·신상품 무료 규칙(T-116 · D-325 · D-326). 순수 함수. | no_input(kind); bi_monthly(plan, day); bi_paid_days(start); bi_supply(monthly, start); bi_charge(monthly, start); bi_left(charge, taken); bi_expect(month, taken, plan, paid_start); saver_trial(window_end) 외 6 |
| src/coupang_analytics/settlement_fetch_check.py | 347 | 8 | 3 | 받기 의심 감지(T-82 · D-302) — 이미 받아 둔 정산 자료끼리 대조해 '받았는데 내용이 빠진' 파일을 찾고 다시 받을 대상을 남긴다. | report_fields(); new_budget(max_new); cost_checks(costs, amounts, memo_path, budget); live_checks(months_root, amounts); ad_checks(ad_dir); milk_checks(ad_dir, memo_path, budget); review_per(c); review_checks(ver, amounts) 외 3 |
| src/coupang_analytics/settlement_files.py | 503 | 96 | 2 | 쿠팡 정산 파일 읽기·검산·개인정보 제거·파일 이름 규칙. SSOT=designs/SETTLEMENT_MODULE.md(정산 파일 배치). | class SettleRow; class SettleFile[settle_total]; parse_wing_detail(rows, account, period_start, period_end); parse_rg_fee(rows, account, period_start, period_end); read_grid(path); scrub_pii(src, dst, columns); read_sheets(path); assert_no_pii(sheets, columns) 외 8 |
| src/coupang_analytics/settlement_forecast.py | 220 | 28 | 0 | 정산 예정 기록·정확도 — D-078(소유자 2026-10-16 "로켓그로스 예정액 개선 — 정확한 금액인지 분석 후 적용·광고비·물류비 등 | old_record(r); rg_target(r); rg_sales(r); split_future(rows, today); month_dir(path); record(path, acct, ch, rows, today); load(path); accuracy(forecasts, amounts, today) 외 1 |
| src/coupang_analytics/settlement_jobs.py | 225 | 17 | 1 | 정산 파일 '요청 → 다음날 받기' 작업 기록·계획·목록 대조(순수 로직·오프라인). SSOT=designs/SETTLEMENT_MODULE.md. | class SettleEvent; class Job[key]; class DownloadRow; reports_for(ev); plan_requests(events, jobs, today, now, per_account_cap); mark_requested(j, now, req_id); parse_condition(text); match_downloads(rows, jobs) 외 3 |
| src/coupang_analytics/settlement_ledger.py | 308 | 30 | 4 | 쿠팡 정산 장부 — 정산금액 = 지급 완료 + 보류 + 지급 예정 + 쿠팡 줄 생성 전 (+ 공제). 쿠팡 숫자만(D-083·D-085). | sold_2025(ym); additional(r); release(r); extra_round(r); rg_window_overlap(rows); load_snapshots(snap); wing_month_targets(rows); class Ledger[wing_rows, rg_rows, holds, account] |
| src/coupang_analytics/settlement_managed_alloc.py | 223 | 25 | 0 | 관리 상품 몫 배분 — 쿠팡이 계정 단위로만 주는 항목을 상품 자료로 나눔(D-116 ②·D-117). 순수 함수(입력 = 쿠팡 원자료에서 뽑은 값). | ship_split(ship_rows, order_pids, mpids, returns, is_managed_vid); wing_month_weights(prows, month, opt2pid); svc_charges(sales, last_closed); svc_settle(charges, paid, sales); line_share(lines, k, since, ratio); ad_share(pa_rows, billable, is_managed_vid, have); scoped(actual, due, covered); due_since(lines, k, since) 외 4 |
| src/coupang_analytics/settlement_memory.py | 106 | 3 | 0 | 정산 프로세스 메모리·Chrome 기록과 바퀴 사이 자기 Chrome 정리(T-113 · 운용 PC 정산 MemoryError 11-16·11-18). | commit_mb(); parse_census(text); own_tree(rows, root_pid); summarize(rows, own); sweep_own_chrome(data_dir, root_pid) |
| src/coupang_analytics/settlement_parse.py | 225 | 3 | 0 | 판매분석 파일 파싱·불변식 검증 (POLICY `PARSE_COUPANG_XLSX`). SSOT=designs/SETTLEMENT_MODULE.md §5. | class SettlementParseError; class InsightsMeta; class InsightRow; class InsightsFile; parse_int(v, where); parse_dec(v, where); parse_pct(v, where); parse_id(v, where) 외 5 |
| src/coupang_analytics/settlement_read_files.py | 86 | 8 | 3 | 정산서가 읽는 원본 파일의 '읽은 값' — 한 파일에서만 나오는 값(판정표·계약·산식 없음). | settle_file(p); rates_of(grid); wing_rates(p); xlsx_rows(p); ad_rows(p); milk_rows(p); comp_lines(p) |
| src/coupang_analytics/settlement_read_store.py | 136 | 15 | 1 | 정산서 '파일별 읽은 결과' 저장(D-419 ① · T-188) — 원본 파일 내용과 읽기 코드가 그대로면 지난번 읽은 결과를 다시 씀. | use(folder); note(); module_closure(roots, folder); code_version(roots); read(kind, path, fn, roots) |
| src/coupang_analytics/settlement_refetch.py | 166 | 2 | 6 | 다시받을목록 자동 재받기(D-339 · T-82 · T-90) — 접속 없음. 받기 의심 줄 중 '다시 받기' 줄을 **다음 실행의 평소 받기 흐름**이 | plan(base, rows, today); summary(counts) |
| src/coupang_analytics/settlement_retry.py | 132 | 6 | 0 | 정산 받기 오류 = 회차마다 계정·항목별 최대 3번 시도(처음 + 다시 2번) · 그 뒤 더 시도 안 함 · 오류 로그(D-373 · 소유자 2026-11-20). | class Tries[begin_pass, why_not, ended, cannot_login, fail …] |
| src/coupang_analytics/settlement_runlog.py | 251 | 18 | 0 | 정산 다운로드 실행 기록 — 정상/비정상 분석용(소유자 요구 2026-10-06). | class RunLog[saved, remaining, line, heartbeat, record …]; class Totals[add]; open_failures(rows); login_problems(rows); verdict(rows, stopped); result_block(src, pending, stopped, note, title, suspended) |
| src/coupang_analytics/settlement_scope_judge.py | 173 | 5 | 2 | 정산 대상 상품 출처 AI 판정 — 후보 추출(프로그램) → AI 판정(프롬프트 PROMPT) → 결과 검사·판정표(프로그램) (D-230 · D-427). | old_ledger_rows(paths, known); history_rows(rows); targets(aid, inv_all, groups, is_mv, vname, costs, sold); packet(aid, person, tg, old, hist); check_answer(pk, ans) |
| src/coupang_analytics/settlement_screen_view.py | 187 | 4 | 1 | 윙 화면 보기 + 화면이 스스로 받은 응답 기록(T-122 · D-334 · D-340 · D-296 방식) — 정산 미확정 항목 자료 받기 틀. | class NeedLive; class NotViewOnly; check_button(text); check_popup(pop); ready(spec); close_popup(page, pop, wait_ms); schema(obj, path); capture(page, spec, wait_ms) 외 1 |
| src/coupang_analytics/settlement_seldoc_groups.py | 391 | 14 | 9 | 셀독 정산서 — 계약이 여럿인 계정의 계약별 상품군 위탁정산서(D-152 ⑤ · D-155 ①). T-25 4단계. | group_path(folder, aid, doc_id); unassigned(managed, judged, docs); inherit(managed, judged, vp, expose); assign(managed, judged, docs); stale(managed, judged, ledger); group_filter(base, vid2pid, pids, unmapped); vid_pids(opt2pid, inv, periods); managed_pids(mpids, vp, is_mv, extra_vids) 외 7 |
| src/coupang_analytics/settlement_seldoc_sheet.py | 221 | 3 | 1 | 셀독 정산서 1장 그리기 — 견본 4차(D-224 · `셀독정산서_연다인_20261103기준_v4_261112_153302.xlsx`) 구성 그대로. | put(ws, r, c1, c2, v, size, bold, color, fill, fmt, align, border, rows); write(path, c, pf, basis, issued, note, paid) |
| src/coupang_analytics/settlement_seldoc_source.py | 370 | 25 | 3 | 셀독 정산서 입력 읽기 — 위탁정산서 결과 파일 · 계약서 분석 DB · 셀독 입력 폴더(사업자 대응표 + 계약·상품군 판정표). T-25 4단계. | class SeldocInputError; class ProductError; contract_kind(kind); target_kind(c, types); goal_total(amount, profit); reach(result, amount, profit); class Contract; load_contracts(db) 외 11 |
| src/coupang_analytics/settlement_sources.py | 289 | 6 | 4 | 자료 출처 목록대로 매일 확인(T-78 · D-280 · D-291 · D-296) — 등록표 · 변경 이력 · S1 원문 대조(M-E) · S3 공개 웹(M-D). | implemented(step); folder(base); append_history(base, rows, today); last_snapshot(base, sid, before); save_snapshot(base, sid, today, data); observe_file(path); merge_observed(state, obs, name, track); compare_originals(base, files_dir, today, max_files) 외 5 |
| src/coupang_analytics/settlement_statement_account.py | 460 | 68 | 11 | 위탁정산서 계정 하나 — 관리 상품 몫 계산 1부(지급 줄·관리 범위·상품별 자료·정산 중 판매). T-25 이관(옛 `statement_managed.py` | num(v); verify_json(base, acct); ad_json(p); ad_progress(base, acct); ad_files(base, acct); ad_bills(base, acct); milk_file(p); milk_rows(base, acct, since) 외 11 |
| src/coupang_analytics/settlement_statement_book.py | 280 | 15 | 6 | 위탁정산서 엑셀 — 계정 정산서 1개(1쪽 A~G·참고·부속 시트) + 전체 요약. T-25 이관(옛 `statement_managed.py` 683~912줄 · | block(ws, r, title, heads, rows); book(ctx, a, dest); safe_name(s); summary_row(a, v); summary_book(ctx, res, skipped) |
| src/coupang_analytics/settlement_statement_cfs.py | 184 | 14 | 9 | 로켓그로스 지급 줄의 물류비·재고 보상 → 줄마다 관리 상품 몫(T-130 · D-294 ① · 계정 조건 없음 D-229). 순수 함수 + 비용 리포트 읽기. | paid_periods(r); class Period[base, why, shares, refund]; day_lines(sheets); read_costs(base, acct); periods(rows, logi); sale_ratio(daily, managed, start, end, cut); plan_rate(r, past) |
| src/coupang_analytics/settlement_statement_context.py | 138 | 54 | 11 | 위탁정산서 실행 준비 — 입력 폴더·인자 → 한 번 읽는 공통 자료(ctx). T-25 이관(옛 `statement_managed.py` 59~136줄의 모듈 전역 계산 | class StatementArgs; missing_inputs(inputs); settle_only_sheet(snapshot); unjudged(p, svc_judge); settle_files(base); load(a) |
| src/coupang_analytics/settlement_statement_deduct.py | 403 | 42 | 7 | 위탁정산서 계정 하나 — 관리 상품 몫 계산 2부(공제 몫·입금 완료/예정/보류 나누기·검산 사유). T-25 이관(옛 `statement_managed.py` | status_split(line_info, gen, mset, settle_m, rates, S, exact); class Account[due, line_ratio, win, reg_count, reg …]; account(ctx, acct) |
| src/coupang_analytics/settlement_statement_pending.py | 414 | 19 | 3 | 위탁정산서 정산 예정분 관리 몫 나누기 — 쿠팡이 계정 합계로만 준 정산 중 판매를 관리 상품 몫으로 나눔(T-63 · T-73 · D-262 · D-264 · D-266 · D-267 · D-269 · D-282). | class Split; managed(sp, is_mv); gmv(r); order_months(base, acct); lag_pmf(base, ym); save_pmf(base, ym, pmf); stored_pmf(base, cut); wing_actual(rows, periods, s, e) 외 8 |
| src/coupang_analytics/settlement_statement_scope.py | 210 | 33 | 5 | 위탁정산서 관리 상품 범위 — D-427(소유자 2026-11-26 원문 "우선 위탁 계정 쿠팡 정산은 셀독관리대장에 계정이 있고 관리대장에 있는 상품이 | ledger_files(output); merge_ledgers(blocks); current_accounts(output); ledger_scope(output); ledger_vids(output); inventory(output); sales_groups(recs); vid_names(stores, aid) 외 9 |
| src/coupang_analytics/settlement_statement_sheets.py | 180 | 27 | 1 | 위탁정산서 엑셀 공통 — 칸 쓰기·표 시트·1쪽 원 단위 숫자(검산)·관리 상품 입금 내역 줄. T-25 이관(옛 `statement_managed.py` 530~680줄 · 행동 불변). | cell(ws, r, c, v, bold, size, fill, fmt, align, wrap, box); merge(ws, r, c1, c2, v, **kw); section(ws, r, text, fill); flow(ws, r, label, amount, note, kind, fill); table(wb, title, hdr, rows, widths, money_from, total, note, fmts); class SumMismatch; shown(a); managed_lines(a, v) |
| src/coupang_analytics/settlement_statement_source.py | 427 | 68 | 6 | 위탁정산서 입력 읽기 — 정산집계(확정분) · 계정→사업자 · 미정산(정산 예정). T-25 이관(옛 `business_statements.py` 54~394줄 · 행동 불변). | extras(path); aid_of(name); build_map(accts, led, stale, map_in, map_out); class StatsTooOld; no_option_key(pid); cost_options(wb); read_stats(stats); confirmed(data) 외 4 |
| src/coupang_analytics/settlement_statements.py | 90 | 7 | 7 | 위탁정산서(관리 상품만 · D-116) 만들기 — 전 위탁 계정 정산서 1개씩 + 전체 요약. T-25 이관 입구(옛 `run_contract_window.py` → | run(args, skip) |
| src/coupang_analytics/settlement_stats.py | 399 | 48 | 4 | 정산 파일 병합 → 계정·상품·월별 정산 집계 + 계약자 정산금액. SSOT=designs/SETTLEMENT_MODULE.md. | class ProductMonth[settle_total, settle_after_costs]; class StatsResult[account_months, account_totals]; aggregate(files, cost_lines); payout_lines(files, warns); contractor_amount(contract_amount, coupang_settled); write_stats(path, res, contracts, files, amounts, costs, verify, inflows, forecast) |
| src/coupang_analytics/settlement_store.py | 282 | 12 | 7 | 정산 로컬 기록 — output/정산/ 아래 요청 기록·받은 파일·쿠팡 지급 내역(금액 JSON)·검증 자료의 위치와 관리. | use_base(base); write_json_atomic(path, data, indent); merge_amount_file(src, dst); save_amounts(name, ch, new_rows); rename_jobs(jobs, accts, file_accounts); migrate_names(accts, log); verify_account_files(d); rotate_stats(base, keep) 외 2 |
| src/coupang_analytics/settlement_verify.py | 356 | 12 | 2 | 정산 검증 — 우리 정산 파일·쿠팡 지급 내역을 쿠팡의 다른 장부(검증 자료)와 계정마다 자동 대조(순수 로직). | rg_formula(acct, amounts); rg_wallet(acct, amounts, vdata); wing_sales(acct, ours, vdata); wing_pay(acct, amounts, vdata); vat(acct, wing_ours, rg_ours, vdata); holds(acct, vdata); paydates(acct, amounts_wing, amounts_rg, holidays, calendar); failures(acct, vdata) 외 5 |
| src/coupang_analytics/settlement_verify_collect.py | 279 | 3 | 2 | 정산 검증 자료 수집(조회만) — 쿠팡의 다른 장부로 우리 정산 파일·지급액을 대조하기 위한 원자료. | months(start, today); scrub(obj); orphan_ship_orders(files); returns_to_ask(orders, old); collect(call, open_page, start, today, note, gap, orders, fatal); keep_previous(new, old) |
| src/coupang_analytics/settlement_watch.py | 184 | 16 | 0 | 정산 다운로드 실행 판단(순수 로직·오프라인 검증) — 00:10 앱과 함께 떠서 ①판매수집 완료를 기다렸다가 받고, | cycle_window(now); cycle_hhmm(); sales_done_in_cycle(marker, cycle_start); read_marker(path); sales_key(marker, now); already_done(done, key, cycle_start); read_done(path); write_done(path, key, action, reason, now, failed) 외 6 |
| src/coupang_analytics/settlement_wing_api.py | 337 | 13 | 2 | WING 정산 데이터 주소(화면 뒤에서 쓰는 API) — 정산 일정 조회·'엑셀 다운로드 요청'·다운로드 목록·받기. | class SiteChangedError; class ApiBlocked; class ServerBusy; wing_events(resp, account); rg_events(resp, account); cost_reports(detail); missing_week_events(reports, account, since); unlisted_row_events(rows, events, reports, account) 외 15 |
| src/coupang_analytics/shopmine_registry.py | 152 | 1 | 7 | 샵마인 동기화 — 관리대장에 없는 정산 계정의 비밀번호를 원장(셀독원장·정산전용계정 시트)에 반영(D-456). | class RegTarget[reg_values, values]; read_targets(client, aids, store); apply_plan(client, reg, targets, plan, store, now, log); sync_registry(client, shopmine, aids, store, now, log, apply, refused, proven, lock_path) |
| src/coupang_analytics/shopmine_sync.py | 589 | 6 | 7 | 샵마인 서버에서 쿠팡 위탁 계정 '현재 비밀번호'를 실행 시작마다 1번 받아 관리대장(구글시트)과 대조·갱신(D-195·D-455). | class ShopmineError; class ShopmineLoginRejected; make_login(company_id, user_id, password, **over); store_login(creds, store); load_login(store); mark_rejected(store); run_gate(store); post_json(server, path, body, timeout) 외 20 |
| src/coupang_analytics/sourcing.py | 149 | 1 | 4 | D2 소싱(Sourcing) — 신규 판매 상품 후보 발굴·분석(1단계·읽기 전용·일회성 조회). | class SourcingCandidate; analyze_keyword(keyword, naver, browser); discover_candidates(seed, naver, browser, ai_key, top_n, log) |
| src/coupang_analytics/sourcing_score.py | 40 | 2 | 0 | 소싱 후보 점수 공식 — 순수 함수(의존 0·결정적). | sourcing_score(volume, rocket_ratio, ad_count, est_margin) |
| src/coupang_analytics/statement_batch.py | 545 | 9 | 9 | 정산서 배치 실행기(D-399 · D-204 1·3·4·5단계 · 모두싸인 2단계 보류) — 정산 받기 '완료' 뒤 사람 손 없이 정산서를 만든다. | read_record(path); ran_for(cycle, path); write_failures(path, key, fails); failed_accounts(done, fails_file, cycle); class BatchLog[line, status]; append_log(path, msg); run_child(stage, opts_p, res_p, run_id); stage_main(stage, opts_path, result_path) 외 10 |
| src/coupang_analytics/statement_jobs_consignor.py | 317 | 7 | 7 | 위탁정산서 배치 실행 경로(레인 B · D-399 계획 설계 3·5·6) — 옛 위탁정산서 xlsx → 새 형식 위탁자정산서 json + 검산 → 검산 통과분만 구글시트. | pick_accounts(accts, wanted); statement_failures(data); account_months(src, month); build_all(ctx, accts, month, judge, log); summary_row(r); json_path(out, r); save(results, out); write_sheet(sheet, results, issued, log, client) 외 6 |
| src/coupang_analytics/statement_jobs_seldoc.py | 353 | 2 | 9 | 셀독 정산서 배치 작업(D-399 레인 D · T-25 4단계) — 상품군 위탁정산서(groups) → 셀독 정산서(make) 를 한 번에. | default_inputs(root); find_db(inputs); resolve_inputs(opts); file_name(job, basis, stamp); run_job(opts, on_log); install_inputs(dest, judge_dir, db) |
| src/coupang_analytics/traffic_morning.py | 618 | 8 | 10 | 노출·방문자 아침 보충(D-374 · 소유자 2026-11-20 'B. 아침에 한 번 더') — 매일 08:00 계정마다 다시 로그인해 **어제(D-1) 하루(+ 7일 안 아직 0 인 칸)의 | class LoginFailed; class AccountBusy; target_day(now); last_day(out_dir); again_at(now, out_dir); owed_today(now, out_dir); daily_due(now, out_dir); wait_reason(now, out_dir) 외 14 |
| src/coupang_analytics/transfer_accounts.py | 145 | 6 | 2 | 셀독전환자 계정 파일 — 미정산 계약자 중 셀독으로 전환한 계정(①셀독진행·②계정수령_상품미등록)의 정산 로그인 입력 | class TransferFileError; class TransferAccount; parse_sheet(kind, rows); read_transfer_file(path); login_passwords(a, store) |
| src/coupang_analytics/transfer_login.py | 321 | 10 | 8 | 셀독전환자 정산 1단계 — 로그인 확인(다운로드 없음·소유자 2026-10-22·D-111). | load_state(out_dir); save_result(out_dir, aid, status, reason, src, at, fps); needs_contact(rec); write_report(accts, state, out_dir, now); counts(accts, state); busy_reason(locks, now); in_quiet(until, at); quiet_window(until) 외 7 |
| src/coupang_analytics/transfer_settle.py | 345 | 6 | 9 | 셀독전환자 정산 2단계 — 정산 자료 받기(매일 00:10 무인 뒤 · D-372 · 소유자 2026-11-08 D-179② · D-187 · 설계 §15 '2단계'). | class CumulativeLocked; class SettleTarget; daily_on(get, out_dir); settle_account(a); display_name(a); apply_args(args); cycle_key(at); load_done(out_dir) 외 9 |
| src/coupang_analytics/wing_coupons.py | 132 | 4 | 2 | 윙 할인쿠폰 목록 수집(읽기만) — 쿠폰과 쿠폰별 옵션을 그대로 날짜별로 쌓음 (소유자 승인 2026-11-06). | class CouponFetchError; collect(page, start, end, rest); record_day(page, account_id, out_dir, log, gap, start, end) |
| src/coupang_analytics/workbook.py | 668 | 81 | 8 | 출력 워크북 '셀독 상품 데이터' — **시트=사업자, 상품 블록(계약/개인) + 키워드 노출순위, 일자 가로 누적**. | save_tmp_path(path); class OutputWorkbook[empty, load, save, has_product, product_keywords …] |
| src/coupang_analytics/workbook_common.py | 259 | 17 | 1 | 워크북 공용 상수·헬퍼·서식 dataclass (leaf — workbook·workbook_render 공유). |  |
| src/coupang_analytics/workbook_dates.py | 309 | 1 | 1 | 워크북 날짜 칸·수집 이력·측정 주기 mixin — workbook.py 에서 분리(대형 파일 정비, 행동 불변). |  |
| src/coupang_analytics/workbook_index.py | 282 | 1 | 1 | 워크북 목차(_build_index)·체험단효과(promo_effect) mixin — 렌더링에서 다시 분리. |  |
| src/coupang_analytics/workbook_lifecycle.py | 337 | 1 | 1 | 워크북 계정·블록 정리 mixin — workbook.py 에서 분리(대형 파일 정비, 행동 불변). |  |
| src/coupang_analytics/workbook_meta.py | 545 | 1 | 1 | 워크북 숨김 메타시트(상품 속성) mixin — workbook.py 에서 분리(대형 파일 정비, 행동 불변). |  |
| src/coupang_analytics/workbook_render.py | 557 | 1 | 2 | 워크북 렌더링 mixin — apply_style·서식·목차(_build_index)·체험단효과·마이그레이션. |  |
| src/coupang_analytics/workbook_sales.py | 252 | 38 | 9 | 결과 파일 첫 시트 '통합판매현황' 그리기·구글시트 반영 — SSOT=designs/SALES_SUMMARY.md(소유자 2026-10-15). | account_labels(owb); managed_vids(owb); managed_counts(owb); refresh_sales_sheet(owb, out_dir, log, today); write_sales_sheet(xwb, summary, reasons, board); push_sales_sheet(client, owb, log) |
| src/coupang_analytics/workbook_sales_dash.py | 391 | 3 | 4 | 통합판매현황 상단 대시보드 그리기·차트(엑셀·구글) — SSOT=designs/SALES_SUMMARY.md §5-1(소유자 2026-10-21·D-094·D-098). | col_width(c); write_dashboard(ws, d, r, data_col, reasons); paren(names); pct_text(v); read_specs(ws); place(units, x0, x1); xl_geometry(sp); g_geometry(sp) 외 3 |
| src - 복사본/coupang_analytics/__init__.py | 1 | 0 | 0 | coupang-analytics: 쿠팡 윙 판매통계 수집 + 검색 순위 추적. |  |
| src - 복사본/coupang_analytics/browser.py | 352 | 4 | 0 | 실제 Chrome + CDP 제어 (쿠팡 Akamai 봇탐지 통과용). | find_chrome(); is_logged_in(url); class WingBrowser[goto, authenticated, classify_login, login_state, snapshot_login …] |
| src - 복사본/coupang_analytics/collector.py | 117 | 1 | 2 | 판매분석 상품별 리포트 자동 다운로드 + 파싱 (Q1). | download_report(page, date_from, date_to, out_dir); discover(page, date_from, date_to); save_discovered(account_id, products) |
| src - 복사본/coupang_analytics/config.py | 65 | 7 | 0 | 전역 상수·정책값 (SSOT: designs/DESIGN.md). |  |
| src - 복사본/coupang_analytics/credstore.py | 77 | 1 | 0 | PC별 비밀번호 저장소 (Windows DPAPI, 사용자 스코프 암호화). | class CredStore[set_password, get_password] |
| src - 복사본/coupang_analytics/input_list.py | 163 | 2 | 1 | 입력 분석용 엑셀 파싱 (계정·상품·옵션 계층). | class Option; class Product; class Account[label]; class InputList; parse_password_file(path); parse_input_list(path) |
| src - 복사본/coupang_analytics/keyword_store.py | 34 | 0 | 0 | 확정 키워드 저장소 — (사업자, 상품) → 키워드 목록. | load_all(path); get(business, product, path); save(business, product, keywords, path) |
| src - 복사본/coupang_analytics/kw_ai.py | 158 | 2 | 1 | AI 기반 키워드 앵커 추출 + 관련성·쇼핑성 판정 (OpenAI ChatGPT). | class KeywordAIError; extract_anchors(title, api_key, model, n); recommend_title(current_title, keywords, brand, api_key, model); judge_keywords(title, candidates, api_key, model) |
| src - 복사본/coupang_analytics/kw_metrics.py | 42 | 1 | 2 | 키워드의 쿠팡 1페이지 경쟁 지표. | class KeywordCompetition[rocket_ratio]; page1_competition(browser, keyword) |
| src - 복사본/coupang_analytics/kw_recommend.py | 171 | 1 | 6 | 키워드 추천/선정 — AI 앵커 + AI 관련성·쇼핑성 판정 + 세부키워드 우선. | class KeywordRec; class TrackKeyword; select_track_keywords(anchors, relevant, comp, n); select_keywords_light(title, naver, ai_key, shop, n); recommend(seed_keyword, naver, browser, top_n); recommend_from_title(title, naver, browser, ai_key, top_n) |
| src - 복사본/coupang_analytics/kw_shopping.py | 35 | 0 | 0 | 네이버 쇼핑 검색 OpenAPI — 키워드별 총 등록 상품수(공급) 조회. | class NaverShopCredentials; class NaverShoppingApi[product_count] |
| src - 복사본/coupang_analytics/kw_volume.py | 136 | 2 | 0 | 네이버 검색광고 키워드도구 API — 월 검색량 + 연관 키워드. | class KeywordVolume[total, total_clicks]; class NaverCredentials; parse_credentials_file(path); class NaverAdApi[related_keywords, related_keywords_multi] |
| src - 복사본/coupang_analytics/pipeline.py | 285 | 0 | 11 | 전체 실행 오케스트레이션(`run_full`) — **계정별로 처음부터 끝까지 완결 + 이어서 하기 지원**. | resumable_progress(out_dir); account_profile(account_id); run_full(input_list, naver, out_dir, ai_key, shop, date_from, date_to, get_password, resume, on_log) |
| src - 복사본/coupang_analytics/rank.py | 156 | 3 | 2 | 검색 노출순위(Q2) — 비로그인 검색에서 광고 제외 오가닉 순위. | class RankBlocked; class SearchItem; extract_items(page); make_matcher(product_ids, vendor_item_ids, name_substr); warmup(browser); organic_ranks(browser, keyword, matchers, max_rank); organic_rank(browser, keyword, matches, max_rank) |
| src - 복사본/coupang_analytics/report.py | 73 | 1 | 1 | 판매분석 '상품별 판매 리포트'(VENDOR_ITEM) 파싱. | class OptionMetric; parse_by_option(path) |
| src - 복사본/coupang_analytics/session_store.py | 59 | 1 | 1 | 계정별 세션 영속 저장소 — 세션 3요소(WebSessionId·PCID·OAuthTokenRequestState) + 쿠키. | class SessionStore[save, load, delete] |
| src - 복사본/coupang_analytics/wing_session.py | 45 | 1 | 0 | WING 세션 검증·회수 (합법 경로 — 실제 로그인 브라우저 컨텍스트만 사용). | is_alive(page); extract_vendor_id(page); capture(context, vendor_id) |
| src - 복사본/coupang_analytics/workbook.py | 166 | 1 | 1 | 출력 워크북 '상품별 노출 및 판매 현황' 생성·읽기·쓰기. | class OutputWorkbook[empty, ensure_product_block, has_product, product_keywords, is_rank_filled …] |
| tests/test_regression_gate.py | 23 | 0 | 0 | pytest 진입점 — 이 프로젝트의 회귀 게이트는 `tools/run_checks.py`(오프라인·결정적·로그인/실API 없음)다. | test_regression_gate_quick() |
| tools/build_inventory_template.py | 88 | 0 | 0 | 재고현황 파일(파일②) 템플릿 생성 — 물류팀이 관리하는 '제고(재고)' 입력 파일의 포맷. | build(path); main() |
| tools/build_operation_template.py | 420 | 1 | 0 | 셀독 운영대장 빈 틀(템플릿) 생성 — designs/OPERATION_DATA_MODEL.md. | build(path); main() |
| tools/build_product_card_demo.py | 208 | 0 | 0 | 상품 통합카드(마스터-디테일) 구현가능성 데모 — 소유자 구상 검토용. | build(path); main() |
| tools/build_result_sample.py | 204 | 0 | 0 | 결과/정산 파일(파일④) 샘플 생성 — 앱이 매일 산출하는 통계+정산 파일의 구조 예시. | build(path); main() |
| tools/build_staff_manual.py | 302 | 0 | 0 | 결과 구글시트 활용 매뉴얼(PDF) 생성 — HTML(캡처+빨간 번호 상자) → Chrome headless 로 PDF. | shot(fname, boxes, y0, y1, width); notes(items, one_col, cols) |
| tools/check_complexity.py | 100 | 0 | 0 | 품질 게이트 — 썩음이 **건강한 파일로 번지는 것**을 막는다(회귀 차단, 제자리 분해 유도). | main() |
| tools/check_settlement_statements.py | 115 | 1 | 0 | 위탁정산서 결과 검증(실제 출력 폴더용 · 게이트 밖): 독립 검산 · 추정 문구 전수 · 계정별 금액 차이. T-25 이관(옛 check_statements.py 그대로). | n(x); grid(f); find(g, label, start); summ(d) |
| tools/check_stamp.py | 119 | 2 | 0 | 회귀 게이트 통과 기록 — 같은 내용을 두 번 검사하지 않게 한다(D-180). | clean_env(); worktree_key(root); commit_key(root, rev); untracked(root); pushed_revs(lines); passed(root, key, quick); record(root, key, quick) |
| tools/diag_inv_hidden.py | 128 | 0 | 6 | 재고 조회 hiddenStatus 값 실험 + **'둘다' 리스팅 NORMAL 고유옵션 진단(D/A-2)**. | main() |
| tools/diag_settlement_endpoints.py | 169 | 1 | 6 | 정산 화면 데이터 주소(API) 실측 기록 — 정산 2단계 ②용 **읽기 전용 관찰 도구**. SSOT=designs/SETTLEMENT_MODULE.md §9. | shape(obj, depth); body_keys(post_data); entry(method, url, status, rtype, ctype, post_data, payload, err); likely_settlement(e); summarize(entries); main(argv) |
| tools/fill_sales_day_from_output.py | 128 | 1 | 6 | 지난 날짜 칸 판매량을 output 의 저장 자료(판매분석 일별 기록)로 채운다 — 로그인·쿠팡 조회 없음(T-155 · 소유자 2026-11-22 | blocks(wb); expected(rec, vids); cell(wb, biz, prod, label); plan(out, wb, day); do_check(out, wb, day); do_fill(out, master, wb, day, apply); main(argv) |
| tools/fix_option_split_history.py | 349 | 1 | 8 | 옵션이 나뉠 때 다른 옵션 블록으로 잘못 옮겨진 지난 이력을 제 VID 블록으로 되돌린다 — 로그인·쿠팡 조회 없음(T-162 · | label_day(label, ref, marked); blocks(wb, biz); judge_day(rec, v, vb, vc); pair_plan(wb, biz, b, c, days, recs); backup_evidence(out, pair, mine, cache); plan_all(out, wb, ref, only_biz); report(plans); select(plans, plan_file, only_biz) 외 3 |
| tools/install_hooks.py | 137 | 0 | 0 | git 훅 설치/제거 — 회귀 게이트를 커밋/푸시에 자동 연결한다(버전관리 재설치용). | install(); uninstall(); status(); main() |
| tools/measure_first_tokens.py | 18 | 0 | 0 | 이 저장소에서 연 세션들의 첫 응답 입력 토큰을 최근 10개 출력(앱 코드와 무관한 측정 도구). |  |
| tools/migrate_to_operation_ledger.py | 421 | 0 | 1 | 2단계 데이터 전환(초안) — 관리대장(109열)+재고현황 → 운영대장(designs/OPERATION_DATA_MODEL.md). | read_stock(path); read_stock_rows(path); read_ledger(path); read_promo(path); assign_code(classc, ym, seq); migrate(ledger, stock, out); main() |
| tools/output_archive.py | 139 | 2 | 1 | output 보관 이동 — 지난 달까지의 백업·로그를 `output\보관\YYYY-MM\<원래 자리>` 로 **옮기기만** 한다(D-243 ②). | this_month(); plan_moves(out, before); run(out, before, dry_run, log); main(argv) |
| tools/output_export.py | 527 | 8 | 1 | output 내보내기 — 운용 PC output 을 개발 PC 로 옮길 때 '바뀐 파일만' 작게 묶는다(D-243 ① · STATE T-48). | lock_held(path); busy_reasons(out, now); has_plain_password(path); sha256_of(path); skip_file(rel); walk_files(out, skip_dirs); load_record(path); save_json_atomic(path, data) 외 13 |
| tools/output_merge.py | 231 | 2 | 1 | output 합치기(개발 PC) — 기준본 폴더 위에 운용 PC 변경분 zip 을 겹쳐 풀고, 받은 파일을 해시로 대조한다(D-243 ①). | class MergeError; decode_name(info); safe_rel(name); read_zip(path); check_order(base, man, force); merge_zip(zpath, base, dry, force, log); check_zip(zpath, log); main(argv) |
| tools/pin_apply_style.py | 446 | 0 | 6 | 핀 테스트 — OutputWorkbook.apply_style 의 **서식 출력**을 고정(분해 전 회귀 방어). | pin_title_and_frame(); pin_block_fills(); pin_sale_status_mismatch(); pin_marketing_fill(); pin_promo_no_leftover(); pin_group_edges(); pin_trailing_trim(); pin_sale_status_accurate() 외 5 |
| tools/pin_l1_contract.py | 289 | 0 | 16 | 핀 테스트 — L1 데이터 백본 '공개 API 계약' 고정. | pin_func_contracts(); pin_workbook_contracts(); pin_workbook_present(); pin_types(); pin_class_contracts(); main() |
| tools/pin_login_ranks.py | 1211 | 0 | 16 | 핀 테스트 — `_login_and_discover` / `_track_ranks_semi` 를 **실제 코드로** 오프라인 구동. | pin_session_reuse(); pin_need_login(); pin_login_blocked(); pin_credential_error(); pin_otp_skip(); pin_otp_wait_human(); pin_pw_refused_same_day(); pin_pw_success_first() 외 26 |
| tools/pin_run_plan.py | 664 | 0 | 7 | 핀 테스트 — pipeline.plan_run_mode 실행모드 결정(순수 로직) 고정. | pin_newall(); pin_redo_with_master(); pin_redo_no_master(); pin_resume(); pin_carry_master_only(); pin_first_run(); pin_labels(); pin_designated_date() 외 12 |
| tools/probe_proxy_pool.py | 68 | 0 | 7 | 진단 — 노출순위 프록시 풀의 각 egress 가 지금 차단되는지 실측. | main() |
| tools/registry_settle_import.py | 51 | 0 | 6 | 정산 계정 파일 → 셀독계정상품이력관리원장 '정산전용계정' 시트 1회 옮기기(D-103). | main() |
| tools/registry_sync.py | 84 | 0 | 7 | 셀독계정상품이력관리원장 동기화 도구 — 관리대장(구글시트) → 셀독계정상품이력관리원장(구글시트) 1회 반영. SSOT=designs/LEDGER_REGISTRY.md. | main() |
| tools/rehearse_date_basis.py | 128 | 0 | 6 | 날짜 칸 하루 당기기 리허설(D-369 ⑥) — 운용 PC output 사본으로 개발 PC 에서 미리 돌려 봄. 로그인·쿠팡·구글 호출 없음. | check(cond, msg); copy_source(src, dst); rest_set(wb); stamps(wb); plan_dates(wb); main(src) |
| tools/restore_renamed_history.py | 72 | 0 | 1 | 사업자명 변경으로 지워진 계정 이력 복구(D-080) — 옛 결과 파일의 옛 시트 이력을 지금 결과 파일의 새 시트로 합친다. | restore(master, out, pairs, log); main() |
| tools/run_checks.py | 309 | 1 | 1 | 회귀 게이트 — 오프라인 검증(아래 CHECKS 목록 전부)을 동시에(기본 3개) 실행하고 하나라도 실패하면 exit 1. | times_path(); run_all(checks, jobs, root); main(argv) |
| tools/session_state_report.py | 60 | 0 | 2 | 세션 관측 리포트 — `session_state` SQLite 를 사람이 읽기 좋게 출력(로그인 0회·안전). |  |
| tools/settlement_consignor.py | 89 | 1 | 5 | 위탁자 정산서(3차 형식 · 구글시트) 만들기 — 명령줄 입구(T-38). 숫자 = `settlement_consignor_month` · 그리기 = `settlement_consignor_gsheet` · | statement_args(a); main(argv) |
| tools/settlement_consignor_pdf.py | 66 | 0 | 3 | 위탁자별 정산서 PDF 묶기(D-260) — 명령줄 입구. 본체 = `src/coupang_analytics/settlement_consignor_pdf.py`(이 파일은 인자만). | main(argv) |
| tools/settlement_download.py | 2109 | 8 | 50 | 쿠팡 정산 파일 배치 다운로드(별도 프로그램) — 위탁계정마다 'N일 요청 → N+1일 받기' + 집계. | log(m); class SessionSkip; class BlockDetected; class LedgerSyncError; load_accounts(only); cmd_merge(args); name_of(a); session(a, hidden, until, wait_otp) 외 23 |
| tools/settlement_sample.py | 479 | 1 | 1 | 정산 표본 전후 계산 시험 도구(S1 · D-353) — 계정 자료를 한 번 읽어 이 PC 에 계산용 복사본(pickle)으로 저장하고, | main_checkout(root); default_cache_root(); class Kit; real_kit(src); class Store[meta_path, meta, write_meta, save_entry, load_ctx]; read_fresh(kit, store, meta); pick(kit, store, meta); ensure_entry(kit, store, log) 외 15 |
| tools/settlement_sample_track.py | 190 | 2 | 0 | 정산 표본 시험 도구(S1 · D-353) 보조 — 읽은 파일 지문 · 읽기 코드 지문 · 네트워크 막기. 정산 코드 본체는 고치지 않음. | class NetworkBlocked; install(block_network); class Reads[on_open, on_list, files, dirs]; fingerprint(files, dirs); changed(fp); class CodeRun; class Pickler[reducer_override]; dump(obj, f) 외 1 |
| tools/settlement_scope_judge.py | 133 | 0 | 7 | 정산 대상 상품 출처 AI 판정 — 준비(prepare) · 반영(apply) (D-230 · D-427 · 모듈 = `coupang_analytics.settlement_scope_judge`). | prepare(a); apply(a); main(argv) |
| tools/settlement_seldoc.py | 112 | 1 | 3 | 셀독 정산서 만들기 — 명령줄 껍데기(T-25 4단계 · 본체 = `src/coupang_analytics/statement_jobs_seldoc.py` · 배치 D-399 와 같은 코드). | make(argv); groups(argv); inputs(argv); main(argv) |
| tools/settlement_statements.py | 60 | 0 | 2 | 위탁정산서(관리 상품만) 만들기 — 명령줄 입구. 계산 = `src/coupang_analytics/settlement_statements.py`(T-25 이관 · 행동 불변). | main(argv) |
| tools/shopmine_sync.py | 122 | 1 | 6 | 샵마인 계정 비번 ↔ 관리대장(구글시트) 동기화 CLI (D-195). | cmd_setup(a); cmd_discover(a); cmd_sync(a); cmd_selftest(a); build_parser(); main() |
| tools/simulate_pipeline.py | 1090 | 1 | 14 | run_full 파이프라인 시뮬레이션 검증 (브라우저·로그인·네트워크 없이) — 셀독 새 서식. | scenario_normal(); scenario_crash_resume(); scenario_login_fail(); scenario_carry_forward(); scenario_account_error_isolated(); scenario_empty_business_name(); scenario_session_first(); scenario_circuit_breaker() 외 26 |
| tools/statement_inputs_pack.py | 131 | 1 | 0 | 정산서 입력 묶기(개발 PC → 운용 PC · D-399 계획 설계 6) — `output\정산서\입력\` 손 입력 10종 + `output\정산서\입력_셀독\` → | files_of(folder); has_password(p); seldoc_missing(seldoc); zip_name(dest, now); pack(inputs, seldoc, dest, now, log, strict); main(argv) |
| tools/sync_memory.py | 114 | 0 | 0 | 세션 메모리를 repo 안으로 미러링 — 커밋마다 자동 백업(세션·PC 바뀌어도 손실 방지). | mirror(); main() |
| tools/test_proxy_patch.py | 762 | 0 | 8 | 프록시 통합 수정본의 오프라인 스모크 테스트. | expect_error(fn, message); test_fail_closed(); test_rank_allocation(); test_socks_rules(); test_http_auth_and_challenge_source(); test_rank_proxy_or_skip(); test_apply_proxy_override_default_on(); test_pick_rank_proxy_rotation() 외 11 |
| tools/verify_account_suspend_offline.py | 182 | 0 | 4 | 계정 정지(승인 반려) 감지 → 관리대장 취소선 표기(가역) 오프라인 검증 — 실 로그인·네트워크 없음(소유자 2026-11-11). | ok(msg); class FakePage[query_selector, inner_text]; class FakeClient[duplicate_sheet, set_strike]; test_judge_suspended(); test_is_suspended_fakepage(); test_id_column_rows(); test_state_file_roundtrip(); test_struck_accounts() 외 6 |
| tools/verify_consignor_statement_offline.py | 1741 | 0 | 21 | 위탁자 정산서 3차 형식(구글시트) 시험 — 오프라인 · 결정적 · 구글 API·네트워크·로그인 없음(T-38 · 계획 S1). | class FakeClient[meta, batch_update]; synthetic(pending, month); test_cum_round(); test_product_table(); test_rg_kinds(); test_common_fixed(); test_t198_fixed_fee_month_reg(); test_post_purchase() 외 56 |
| tools/verify_contractor_sheet_offline.py | 606 | 0 | 15 | 셀독 계약자별 상품 현황 오프라인 검증(T-132 · D-357·D-358 · 설계안 8절) — 로그인·OpenAI·구글 호출 없음. | check(cond, msg); put_products(out, acc, rows, day); put_inventory(out, acc, props, day); put_sales(out, acc, by_vid); put_match(out, mapping); acct(acc, biz, rep, ledger); no_ai(system, user); t1_ten_rule() 외 11 |
| tools/verify_coupon_snapshot_offline.py | 403 | 0 | 7 | 윙 할인쿠폰 목록 수집·재고현황 날짜별 보관 오프라인 검증 — 로그인·쿠팡 호출 없음(가짜 page·결정적). | ok(msg); class FakePage[evaluate]; s1_pages(); s2_end_detection(); s3_gap_and_period(); s4_save_and_accumulate(); s5_failures(); s6_inventory() 외 2 |
| tools/verify_date_basis_offline.py | 289 | 0 | 9 | 결과 통계 시트 날짜 칸 = 판매일(D-368·D-369) 오프라인 검증 — 로그인·쿠팡·구글 호출 없음(결정적). | ok(msg); b1_entry(); b2_shift(tmp); b3_rank_same(out, rest0); b4_idempotent(out, tmp); b5_unknown(tmp); b6_progress(tmp); b7_next_run(out) 외 2 |
| tools/verify_deploy_update_offline.py | 310 | 0 | 0 | 배포 업데이트(deploy/update.ps1 · 업데이트.bat) 오프라인 검증 — 가짜 프로세스·임시 설치 폴더에서만 돈다. | ok(cond, msg); make_fixture(base); spawn_fake(exe, tail); children(pid); alive(pid); kill_tree(pid); run_update(src, dst, *extra); read(p) 외 12 |
| tools/verify_detail_images_live.py | 71 | 0 | 4 | 상세페이지 이미지 추출 라이브 검증 — detail_images.extract_from_page 실측(단독=WingBrowser 워밍업). | main() |
| tools/verify_gsheet_offline.py | 1365 | 0 | 10 | 구글 시트 통합(Phase 1·2·3a·3c) 오프라인 회귀 검증 — 네트워크·구글 인증 없이 실제 로직 실행. | t1_ledger_rows(); t1b_ledger_strike(); t1d_ledger_hidden_rows(); t1c_real_ledger_shape(); t2_file_regression(); t3_index_sync(); t3b_full_and_incremental(); t3d_grid_autogrow() 외 25 |
| tools/verify_login_discover_live.py | 181 | 0 | 5 | 단일 계정 로그인 + 판매분석 수집(discover) 라이브 실 테스트. | main() |
| tools/verify_login_pacer_offline.py | 360 | 0 | 11 | PC 공용 로그인 간격 + 정산 로그인 차단 뒤 10분 쉼 오프라인 검증 — D-465(소유자 2026-12-14 18:19). 쿠팡·로그인 접속 없음. | ok(msg); class Clock[sleep]; pacer(path, clk); state(path); p1_two_processes(tmp); class FakeB[show, hide, goto, authenticated, autofill_login …]; p2_submit_only(tmp); p3_settle_rest(tmp) 외 5 |
| tools/verify_offline.py | 2742 | 0 | 31 | 로그인이 필요 없는 부분만 '실제로' 실행해 실증한다(가짜 아님). | t1_parse_input(); t1_workbook(); t1_credstore(); t1_report_parse(); t1_kind(); t1_sale_status_flag(); t1_representative_column(); t1_product_match_precision() 외 45 |
| tools/verify_option_split_offline.py | 364 | 0 | 14 | 옵션 1개 → 여러 개로 나뉠 때 이력 승계·T-162 보완 오프라인 검증(실계정·실 구글시트 없음 · 임시 폴더만 씀). | check(ok, msg); t1_split_new_vid_first(); t2_split_old_vid_first(); t3_legacy_multi_vid_block(); t4_vid_replaced_starts_new(); t5_unmatched_needs_check(); t6_fill_checks_vid(); t7_staff_keywords_zero_logged() 외 4 |
| tools/verify_output_export_offline.py | 385 | 0 | 8 | output 내보내기·합치기·보관 이동 오프라인 검증(D-243 ①② · STATE T-48) — 임시 폴더만 씀 · 실 output 안 건드림. | ok(msg); make_output(root); test_password_detection(); test_busy_locks_and_status(); test_busy_does_not_create_locks(); test_busy_status_file_matches_panel(); test_changes_export(); test_first_run_needs_baseline() 외 6 |
| tools/verify_product_info_offline.py | 290 | 0 | 5 | 상품 정보 날짜별 보관(product_info · T-100) 오프라인 검증 — 로그인·쿠팡 호출 없음(결정적). | ok(msg); s1_extract(); s2_field_appears(); s3_broken(); s4_wiring_and_files(); s5_lookup(); s6_save_failure(); s7_raw_keep() 외 3 |
| tools/verify_registry_offline.py | 1375 | 1 | 13 | 셀독계정상품이력관리원장 오프라인 검증 — 설계서(designs/LEDGER_REGISTRY.md) 기대 동작을 가짜 대장·가짜 구글시트로 확인. | P(name, growth, stock, struck); A(aid, rep, biz, pw, dep, exp, products, struck); ledger(accounts); snap_of(accounts); day(d, h); base(); kinds(events, sheet); status(reg, aid, prod) 외 37 |
| tools/verify_render_precision.py | 250 | 0 | 9 | 정밀 렌더 검증 — run_full 을 목킹으로 end-to-end 실행 후, **각 시트·항목·값**이 새 서식 | main() |
| tools/verify_run_checks_offline.py | 547 | 0 | 2 | 회귀 게이트 자체 검증 — 동시 실행·통과 기록 건너뛰기(D-180). 임시 git 저장소에서만 돈다. | ok(msg); s1_key(); s2_commit_same_key(); s3_record(); s4_push_refs(); s5_parallel(); s6_skip(); s7_hook_env() 외 8 |
| tools/verify_sales_history_offline.py | 155 | 0 | 4 | 판매분석 금액 날짜별 누적(sales_history) 오프라인 검증 — 로그인·쿠팡 호출 없음(결정적). | ok(msg); s1_parse_gmv(); s2_record_daily(); s3_skip(); s4_inventory_id(); s5_month_files(); main() |
| tools/verify_sales_summary_offline.py | 696 | 0 | 13 | 통합 판매현황(첫 시트 '통합판매현황') 오프라인 검증 — 로그인·쿠팡 호출 없음(결정적). SSOT=designs/SALES_SUMMARY.md. | ok(msg); t1_plan(); t2_record_period(); t3_build(); t4_sheet(); t5_gsheet(); t6_collect(); t7_backfill_plan() 외 7 |
| tools/verify_seldoc_statements_offline.py | 1048 | 0 | 15 | 셀독 정산서 시험(오프라인·결정적·실 API 없음) — T-25 4단계. 기대값 = 결정 문장에서 도출(코드에서 뽑지 않음). | make_db(p, contracts, items, head); make_statement(p, biz, aid, done, due_hold, hold, extras, months, prods); make_inputs(d, judge); test_rules(); test_read_statement(); test_plan(); test_managed(); test_groups() 외 21 |
| tools/verify_settlement_confirmed_offline.py | 497 | 0 | 11 | 쿠팡 확정 장부(D-419 ② · T-188) 오프라인 검증 — 합성 자료만(네트워크·실자료·실제 output 폴더 없음). | wjson(p, data); xlsx(p, rows, title); rg_pay(ratio, payable, final, pay_day, week, **kw); wing_pay(ratio, paid, pay_day, start, end, **kw); rg_line(settle, gross, fee); wing_line(pid, rate); rg_xlsx(p, extra_col, **kw); cost_xlsx(p, amounts, extra) 외 16 |
| tools/verify_settlement_fee_rules_offline.py | 186 | 0 | 2 | 정산 지급 전 예상 규칙값(T-116) 오프라인 검증 — 비즈니스 인사이트 일할 청구(D-325) · 로켓그로스 신상품 무료 창(D-326). | ok(msg); t1_bi_supply(); t2_bi_charge(); t3_bi_left(); t4_bi_table(); t5_newfree_window(); t6_newfree_expect(); t7_bi_expect() 외 4 |
| tools/verify_settlement_keep_offline.py | 263 | 0 | 11 | 정산 자료 전날 값 보관(D-335 · T-123) 오프라인 검증 — 로그인·쿠팡 호출 없음(결정적). | ok(msg); age(p, day); kept(p); k1_helper(); k2_verify_json(); k3_docs_returns_and_state(); k4_amounts(); k5_ads_progress() 외 3 |
| tools/verify_settlement_offline.py | 719 | 0 | 11 | 정산 계산 모듈 오프라인 검증 — designs/coupang_golden_cases.json 100% + 규칙 핀. SSOT=designs/SETTLEMENT_MODULE.md §6. | ok(msg); expect(exc, fn, what); g1_payout_dates(); g2_amounts(); g3_invariants(); p1_holidays(); p2_payout_rules(); p3_amount_rules() 외 10 |
| tools/verify_settlement_pending_offline.py | 406 | 0 | 9 | 위탁정산서 정산 예정분 관리 몫 나누기 시험(오프라인 · 결정적 · 실 API·네트워크 없음) — T-63 · T-73 · D-262 · D-266 · D-267 · D-269 · D-279 · D-281 · D-282. | test_wing_unsettled(); test_pending_split(); test_wing_ops(base); test_cut_basis(); test_actual_cut(); test_new_form_wing(); test_new_form_rg_and_excluded(); main() |
| tools/verify_settlement_read_store_offline.py | 300 | 0 | 11 | 정산서 '파일별 읽은 결과' 저장(D-419 ①·③ · T-188) 오프라인 검증 — 합성 파일만(네트워크·실자료 없음). | xlsx(p, rows, title); stored(root); t1_key_rules(); t2_errors_and_moving_file(); t3_code_version(); wing_row(pid, rate, sales, fee); rg_row(settle); settle_dir(d) 외 6 |
| tools/verify_settlement_refetch_offline.py | 281 | 0 | 8 | 다시받을목록 자동 재받기(D-339 · T-82 · T-90) 오프라인 검증 — 로그인·쿠팡 호출 없음(결정적). | ok(msg); wjson(p, data); rjson(p); age(p, day); live_base(td); live_rows(base); r1_live_empty(); r1b_live_new_content() 외 9 |
| tools/verify_settlement_runtime_offline.py | 5864 | 0 | 43 | 정산 다운로드·검증 런타임 오프라인 검증 — 주소 응답 해석·실행 기록·감시 판단·계정 파일·상태 화면·차단/일시 오류 | ok(msg); expect(exc, fn, what); p10_wing_api_parse(); p11_runlog(); p12_watch_decide(); p13_accounts_file(); p14_status_reader(); p15_browser_closed_transient() 외 78 |
| tools/verify_settlement_sample_offline.py | 273 | 0 | 10 | 정산 표본 전후 계산 시험 도구(S1 · D-353 · `tools/settlement_sample.py`) 시험 — 오프라인 · 결정적 · 네트워크·로그인 없음. | test_cached_equals_direct(); test_source_change_rereads(); test_code_change_rereads(); test_diff_catches_money(); test_guards(); test_real_kit_wiring(); main() |
| tools/verify_settlement_screen_view_offline.py | 374 | 0 | 4 | 윙 화면 보기 + 화면 응답 기록 틀(T-122 · D-340 · D-296) 오프라인 검증 — 가짜 화면(로그인·쿠팡 호출 없음). | ok(msg); class Resp[json]; class Btn[count, click]; class Blocked; class Dialog; class DialogLoc[filter, count, get_by_role]; class DialogBtn[count, click]; class TextLoc[count] 외 11 |
| tools/verify_settlement_sources_offline.py | 360 | 0 | 6 | 받기 의심 감지(T-82)·자료 출처 대조(T-78 S1~S3) 오프라인 검증 — 기대값 = 설계서·D-302 실측 사례(코드에서 뽑지 않음). | ok(msg); xlsx(path, sheets); wjson(p, data); summary_sheet(end, total, tax); cost_file(base, settle, report, start, end, sheets); t1_cost_reports(); t2_live(); t3_ads_milk() 외 10 |
| tools/verify_settlement_statements_offline.py | 1648 | 1 | 21 | 위탁정산서 계산 규칙 시험(오프라인) — T-25 이관 전 git 밖 시험 3종(test_managed_alloc·test_settlement_ledger·test_additional_pay)을 | ismv(v); test_managed_alloc(); rg(pay, s, e, ratio, payable, fin); test_settlement_ledger(); wg(pay, s, e, ratio, paid, ded, pending, target); test_d329_sale_2025_excluded(); test_t196_subject_line_not_hold(); test_t196_month_start_gap_day_sales() 외 36 |
| tools/verify_shopmine_sync_offline.py | 823 | 1 | 16 | 샵마인 비번 ↔ 관리대장 동기화 오프라인 검증 — 실 서버·실 자격 없이 결정적(D-195). | ok(msg); class FakeClient[duplicate_sheet, write_values]; test_dpapi_roundtrip(); test_field_discovery(); test_col_letter(); test_ledger_map(); test_classify(); test_updates_plan() 외 24 |
| tools/verify_sourcing_offline.py | 175 | 0 | 5 | D2 소싱 오프라인 검증 — 설계(DOMAIN_D2_SOURCING §5·§6·§7) 기대 동작을 가짜 응답으로 확인. | ok(msg); class FakeNaver[related_keywords_multi]; t1_discover_ranking(); t2_blank_seed(); t3_notes_boundary(); t4_top_n(); t5_analyze_single(); t6_score_pure() 외 1 |
| tools/verify_statement_batch_offline.py | 574 | 0 | 11 | 정산서 배치 실행기 오프라인 검증(D-399 · 레인 A) — watch 완료 뒤 띄우기·재시작 보완·하루 1번·실패 계정 건너뜀·모듈 없음·잠금. | class FakeSheet[ensure_sheet, batch_update, write_values]; class DeniedSheet[ensure_sheet]; ok(msg); b1_full_run_and_failed_accounts(); b2_same_cycle_once_and_diff(); b8_stale_stats(); b3_missing_module_and_bad_jobs(); b4_not_done_failed_names_inputs() 외 8 |
| tools/verify_traffic_morning_offline.py | 558 | 0 | 12 | 노출·방문자 아침 보충 오프라인 검증(D-374) — 로그인·쿠팡·구글 호출 없음(계정 조회·구글 반영은 가짜). | check(ok, msg); om(vid, views, visitors, sales); master(out, stamped); accounts(); val(out, biz, prod, metric, lbl); rank(out, biz, prod, lbl); class Fake; run(out, fake, log, in_use, sleep, pushed, now, accs) 외 16 |
| tools/verify_transfer_offline.py | 378 | 0 | 8 | 셀독전환자 정산 1단계(로그인 확인) 오프라인 검증 — 로그인·쿠팡 호출 없음(결정적). D-111. | ok(msg); t1_parse(); t2_file_errors(); t3_passwords(); t4_run_and_report(); t5_stops(); t6_busy_lock(); t7_check_one_mapping() 외 3 |
| tools/verify_transfer_settle_offline.py | 530 | 0 | 11 | 셀독전환자 정산 2단계(정산 자료 받기 — 매일 18시 뒤) 오프라인 검증 — 로그인·쿠팡 호출 없음(결정적). D-187. | ok(msg); s1_targets(); s2_wait(); s3_run(); s4_reuse(); s5_store_and_request(); s6_cumulative(); s6b_bracket_name() 외 4 |
| tools/verify_ui_ledger_reread_offline.py | 224 | 0 | 0 | 켜 둔 앱의 관리대장 다시 읽기(D-366 ①) 오프라인 검증 — 화면 없이(Qt offscreen) 실제 App 을 띄워 본다. | ok(msg); class Ledger[load]; class Clock[now]; class Boxes[question, warning]; s1_button_run_rereads_before_confirm(w); s2_button_run_read_fail_stops(w); s3_contractor_rereads_and_retries(w); s4_contractor_fresh_each_day(w) 외 2 |
| tools/verify_ui_log_tabs_offline.py | 335 | 0 | 4 | 앱 진행 로그창 = 탭별 표시(T-19) 오프라인 검증 — 화면 없이(Qt offscreen) 실제 App 을 띄워 본다. | ok(msg); s1_current_tab(w); s2_bg_task_stays_on_start_tab(w); s3_startup_lines_all_tabs(w); s4_auto_run_on_full_tab(w); s5_transfer_poll_lines(w); s6_copy_clear_current_tab(w); s7_file_mirror_all(w) 외 4 |
| tools/verify_ui_morning_offline.py | 180 | 0 | 1 | 노출·방문자 아침 보충 — 앱 연결 오프라인 검증(D-374 · 화면 없이 Qt offscreen 으로 실제 App 을 띄움 · 로그인·구글 호출 없음). | check(ok, msg); m7_app_tick(); m8_no_reread_while_locked(); m9_missed_line_before_quit(); main() |
| tools/verify_workbook_save_offline.py | 206 | 0 | 7 | 마스터 엑셀 저장 = 끊겨도 옛 마스터가 남음(D-376) 오프라인 검증 — 로그인·구글 호출 없음. | check(ok, msg); wb_with(value); sales(path); leftovers(d); w1_atomic_ok(); w2_crash_mid_save(); w3_stale_tmp(); w4_locked_master() 외 2 |
| ui/__init__.py | 1 | 0 | 0 | coupang-analytics 데스크톱 UI (Tkinter). |  |
| ui/app_qt.py | 2380 | 0 | 42 | 쿠팡 애널리틱스 데스크톱 UI — PySide6(Qt) + Windows 11 Fluent 스타일(QSS). | class App[log, log_all, copy_log, run_bg, load_input …]; main() |
| ui/proxy_panel_qt.py | 82 | 1 | 3 | 노출순위 프록시 — 설정 탭 '노출순위 프록시' 카드(Qt 믹스인). app_qt.App 이 상속한다. | class ProxyPanelMixin |
| ui/registry_panel_qt.py | 177 | 1 | 1 | 셀독계정상품이력관리원장 2단계 — 정산 탭 '원장' 카드와 실행 시작 원장 반영(Qt 믹스인). | class RegistryPanelMixin[do_registry_sync, do_registry_pw_mismatch, do_registry_pw_retry] |
| ui/registry_ui.py | 128 | 2 | 9 | 셀독계정상품이력관리원장 2단계 — UI 공용 도우미(Qt 없음 · app_qt/app 양쪽이 호출). | auto_load_input(src, ledger_url, registry_url, file_path, from_registry, from_ledger, from_file, log); load(registry_url, store, log); sync(registry_url, input_url, store, log, dry_run); rename_judge(store, log); presync(registry_url, input_url, store, log); load_input(registry_url, store, log); previous_password(registry_url, store, account_id, log); try_previous_password(registry_url, store, account_id, password, log) 외 1 |
| ui/settlement_status_panel_qt.py | 382 | 2 | 2 | 정산 자동 다운로드 상태 — 정산 탭 '상태' 카드(Qt 믹스인). app_qt.App 이 상속한다. | read_statement_status(path); read_settlement_status(log_dir, now); class SettlementStatusMixin |
| ui/shopmine_login_qt.py | 82 | 1 | 2 | 설정 탭 '샵마인 로그인 입력'(D-389) — 샵마인 로그인 자격을 한 번 입력하면 매일 비번 동기화가 저절로 돈다. | ask_login(parent); saved_label(store); class ShopmineLoginMixin[load_shopmine_login] |
| ui/stock_panel_qt.py | 90 | 1 | 2 | 회사보유재고(판매자배송) — 정산 탭 '회사 재고' 카드(Qt 믹스인). app_qt.App 이 상속한다. | class StockPanelMixin[do_company_stock] |
| ui/transfer_panel_qt.py | 267 | 1 | 6 | 셀독전환 정산 탭(Qt 믹스인) — 미정산 셀독전환자 ①②계정 정산 1단계 = 로그인 확인(소유자 2026-10-22·D-111). | class TransferPanelMixin |
