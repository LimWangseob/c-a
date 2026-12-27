# CODEMAP_1.md — 자동 생성(codemap.py), 직접 수정 금지. 목차 = docs/CODEMAP.md

| 모듈 | 줄 | 들어옴 | 나감 | 첫 docstring 줄 | 공개 함수·클래스 |
|---|---|---|---|---|---|
| docs/decisions/rules-restructure-2026-12-13/build_start.py | 86 | 0 | 1 | 쿠팡 분석 START 만들기 — 현행판 줄은 글자 그대로 가져온다(이동만, 전역 설계서 5-1·5-2 ⑥ · D-458·D-479). | read(path); title(ledger, number); section(rules, start); build(run, docs); main() |
| docs/decisions/rules-restructure-2026-12-13/make_slim_table.py | 131 | 0 | 0 | CLAUDE.md 줄이기(D-459) 대조표 만들기·검사 ①② — 원본 줄 하나당 한 행. 판정은 AI(아래 표), 프로그램은 행 수·문장 존재만 검사. | rd(p); verbatim_doc(i) |
| docs/decisions/rules-restructure-2026-12-13/make_table.py | 148 | 0 | 0 | 대조표 만들기·검사 ①② — 원본 줄 하나당 한 행(설계서 5-2 ①·⑦). 판정은 AI(아래 표), 프로그램은 행 수·문장 존재만 검사. |  |
| docs/decisions/rules-restructure-2026-12-13/runlog.py | 539 | 1 | 0 | 공통 실행 로그와 실행 요약(전역 D-084) — 모든 앱이 같은 형식. 외부 패키지를 쓰지 않아 이 파일만 복사해 써도 된다. | class ResultError; text(value, keep, name); class Kept; restore(written, folder); class Run[write, received, done, failed, skipped …]; ok(given, result); debug(given, result); warning(given, result, reason) 외 2 |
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
| output/_배포검증/R278_261214/cmp_changed_mods.py | 23 | 0 | 0 | R277 뒤(R278) 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R278_261214/cmp_entry.py | 44 | 0 | 0 | exe 진입 스크립트(CArchive 's' 항목) 함수 바이트코드 ↔ 저장소 소스 컴파일 결과 대조 + R273·R274 기호 확인. | funcs(code, prefix); names(code) |
| output/_배포검증/R278_261214/contents_check.py | 17 | 0 | 0 | 배포 zip 운용 자료·평문 비번/키 검사. 사용: py -3.12 -X utf8 contents_check.py <zip> |  |
| output/_배포검증/R279_261215/cmp_changed_mods.py | 23 | 0 | 0 | R277 뒤(R278·R279) 바뀐 모듈이 exe PYZ 안에 새 내용으로 들었나(빌드와 같은 Python). 사용: python cmp_changed_mods.py <repo> <exe>... |  |
| output/_배포검증/R279_261215/cmp_entry.py | 44 | 0 | 0 | exe 진입 스크립트(CArchive 's' 항목) 함수 바이트코드 ↔ 저장소 소스 컴파일 결과 대조 + R273·R274 기호 확인. | funcs(code, prefix); names(code) |
| output/_배포검증/R279_261215/cmp_incognito.py | 15 | 0 | 0 | exe 의 app_qt 상수까지 소스와 같은지 + [순위 조회] 창이 incognito 인자를 넘기는지(인자 이름 = 상수 묶음 안). | walk(k) |
| output/_배포검증/R279_261215/contents_check.py | 17 | 0 | 0 | 배포 zip 운용 자료·평문 비번/키 검사. 사용: py -3.12 -X utf8 contents_check.py <zip> |  |
| output/_배포검증/R280_261220/cmp_entry.py | 44 | 0 | 0 | exe 진입 스크립트(CArchive 's' 항목) 함수 바이트코드 ↔ 저장소 소스 컴파일 결과 대조 + R273·R274 기호 확인. | funcs(code, prefix); names(code) |
| output/_배포검증/R280_261220/cmp_toc.py | 16 | 0 | 0 | 새 exe 3개의 모듈 목록·_internal 파일 목록 ↔ 지난 배포(R279) 대조 — 빠진 것이 없는지. 사용: python cmp_toc.py <옛 zip> <새 dist 폴더> | toc(p) |
| output/_배포검증/R280_261220/contents_check.py | 17 | 0 | 0 | 배포 zip 운용 자료·평문 비번/키 검사. 사용: py -3.12 -X utf8 contents_check.py <zip> |  |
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
