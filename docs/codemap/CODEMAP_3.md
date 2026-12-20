# CODEMAP_3.md — 자동 생성(codemap.py), 직접 수정 금지. 목차 = docs/CODEMAP.md

| 모듈 | 줄 | 들어옴 | 나감 | 첫 docstring 줄 | 공개 함수·클래스 |
|---|---|---|---|---|---|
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
| output/_점검_261218_T187/scripts/c2.py | 17 | 0 | 0 |  |  |
| output/_점검_261218_T187/scripts/cfslib.py | 16 | 1 | 2 |  | det(r); accts() |
| output/_점검_261218_T187/scripts/daycost.py | 34 | 1 | 1 |  | day_lines(q); build() |
| output/_점검_261218_T187/scripts/eqscan.py | 25 | 0 | 0 |  | flat(o, pre) |
| output/_점검_261218_T187/scripts/patchday.py | 13 | 0 | 1 |  |  |
| output/_점검_261218_T187/scripts/row.py | 12 | 0 | 0 |  |  |
| output/_점검_261218_T187/scripts/row2.py | 11 | 0 | 0 |  |  |
| output/_점검_261218_T187/scripts/t187.py | 66 | 0 | 0 |  | det(r); load(B); coll(rows, e); rowkey(r) |
| output/_점검_261218_T187/scripts/t187b.py | 69 | 0 | 0 |  | det(r) |
| output/_점검_261218_T187/scripts/t187c.py | 79 | 0 | 0 |  | fn(p) |
| output/_점검_261218_T187/scripts/vship.py | 18 | 0 | 2 |  |  |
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
| src/coupang_analytics/__init__.py | 1 | 588 | 0 | coupang-analytics: 쿠팡 윙 판매통계 수집 + 검색 순위 추적. |  |
| src/coupang_analytics/account_suspend.py | 129 | 10 | 1 | 계정 정지(승인 반려) 감지 → 관리대장 계정아이디 칸 취소선 표기(가역) — 소유자 2026-11-11. | mark_suspended(account_id, vendor_code, out_dir, now); clear_suspended(account_id, out_dir); suspended_ids(out_dir); struck_accounts(rows, strike_grid); apply_strikes(client, sheet, rows, struck_now, unstrike, out_dir, log, dry_run) |
| src/coupang_analytics/app_process.py | 315 | 33 | 3 | 앱·정산 프로그램 프로세스 제어 — D-010(소유자 2026-10-09). | settlement_watch_cmd(parent_pid, since, manual); start_settlement_watch(log, since, manual); transfer_login_cmd(retry, file); settle_login_cmd(account_id); start_settle_login(log, account_id); transfer_settle_cmd(parent_pid); start_transfer_settle(log, parent_pid); start_transfer_login(log, retry, file) 외 9 |
| src/coupang_analytics/appconfig.py | 67 | 73 | 1 | 설정을 **프로젝트 루트의 config.json(보존 폴더)** 에 저장·관리 — 레지스트리(QSettings) 대체/병행. | load(); save(cfg); get(key, default); set(key, value); update(items); ensure_exists() |
| src/coupang_analytics/apppaths.py | 81 | 16 | 0 | 실행 기준 폴더 · 작업 디렉터리 · 설정 파일 경로 (.exe 배포 대응). | base_dir(); data_root(); config_path(); output_dir(); data_dir(); set_workdir() |
| src/coupang_analytics/browser.py | 715 | 59 | 4 | 실제 Chrome + CDP 제어 (쿠팡 Akamai 봇탐지 통과용). | find_chrome(); judge_suspended(has_unapproved_link, body_text); reap_orphan_chrome(data_dir); is_logged_in(url); class WingBrowser[show, to_front, hide, goto, authenticated …] |
| src/coupang_analytics/collector.py | 668 | 48 | 5 | 판매분석 상품별 리포트 자동 다운로드 + 파싱 (Q1). | reset_raw(); raw_dumps(); fetch_sales_details(page, date_from, date_to, log); fetch_inventory(page, log); vid_meta_of(listings); fetch_vendor_inventory(page, log); parse_display_name(html); fetch_display_names(page, vendor_inventory_ids, log) 외 4 |
| src/coupang_analytics/collector_model.py | 166 | 4 | 2 | 상품 목록·판매상태·라벨 — 쿠팡 응답을 담는 자료형과 순수 계산(통신 없음). | class SalesFetchError; class InventoryFetchError; class VendorInventoryFetchError; class VendorInventoryOption; class VendorInventoryListing; kind_of(registration_types); sale_status_of(product_status); sale_status_by_vid(listings, log) |
| src/coupang_analytics/collector_report.py | 146 | 5 | 0 | 판매분석 '상품별 판매' 엑셀 리포트 내려받기(폴더 감시 · 진단 로그). | download_report(page, date_from, date_to, out_dir, log, menu) |
| src/coupang_analytics/company_stock.py | 290 | 15 | 4 | 회사보유재고 — 재고현황 구글시트(창고별) → 관리대장 '회사보유재고' 열 역기록. SSOT=designs/LEDGER_REGISTRY.md. | class StockResult; name_key(name); parse_qty(v); resolve_tab(client); stock_text(by_wh); read_stock(rows); apply_to_workbook(wb, stock, cache, title_of); write_company_stock(client, stock, dry_run, sheet, title_of, ask, cache, log) 외 1 |
| src/coupang_analytics/company_stock_match.py | 215 | 5 | 1 | 회사보유재고 매칭 — 관리대장 상품명 ↔ 재고현황 상품명(D-072·소유자 2026-10-16 "재고현황 수정"). | codes(text); build_index(stock); match_rules(stock, idx, ledger_name, coupang_title); text_of(stock, keys, stock_text); load_cache(out_dir); save_cache(cache, out_dir); from_cache(cache, stock, ledger_name, title, rule); judged_none(cache, ledger_name, title) 외 1 |
| src/coupang_analytics/config.py | 355 | 131 | 2 | 전역 상수·정책값 (SSOT: designs/DESIGN.md). | type_dwell(text); log_ts(); format_log(msg); apply_rank_nav_delay_override(log); apply_rank_images_override(log); apply_proxy_override(log) |
| src/coupang_analytics/contractor_sheet.py | 290 | 12 | 2 | 셀독 계약자별 상품 현황 — 자료 모으기·상품 묶기·셀독/개인 판정·10개 규칙(D-357·D-358 · T-132). | class Item; class Prod; class Biz[title]; class Report; norm(text); week_days(date_to); load_product_rows(out_dir, acc, since); load_inventory(out_dir, acc, since) 외 8 |
| src/coupang_analytics/contractor_sheet_judge.py | 185 | 4 | 1 | 셀독 계약자별 상품 현황 — 판정 3단 중 ③ AI 판정 + 판정표 파일(설계안 3절 · 전역 AI 매칭 규칙 · D-358). | tokens(text); is_candidate(name, ledger_tokens); load(path); save(path, data); append(data, acc, vid, entry); build_user(ledger, cands); parse(obj, n, ledger); judge_account(acc, prods, ledger, data, ask, log, now) |
| src/coupang_analytics/contractor_sheet_xlsx.py | 220 | 7 | 1 | 셀독 계약자별 상품 현황 — 엑셀 서식(시안 `output/_설계_261119_셀독고객별시트/셀독_계약자별상품현황_시안.xlsx` 15:10 이후본 = 기준). | sheet_names(bizs); product_url(pid, vid); biz_sheet(ws, b, days); summary_sheet(ws, bizs, linked); build_workbook(rep) |
| src/coupang_analytics/contractor_stage.py | 244 | 14 | 11 | 셀독 계약자별 상품 현황 — 매일 06:00 앱이 한 번(D-361 ① · ① 판매수집 직후 실행 대체) · 로그인·브라우저 없음(설계안 4절 · T-132). | build_report(accounts, out_dir, run_day, date_to, ask, log, now, data_day); report_path(out_dir, run_day); push_gsheet(wb, url, log, client_factory); run_stage(input_list, date_to, run_day, ai_key, designated, out_dir, on_log, gsheet_url, client_factory, ask, data_day); daily_due(now, out_dir); wait_reason(now, out_dir); run_daily(input_list, now, ai_key, out_dir, on_log, gsheet_url, client_factory, ask) |
| src/coupang_analytics/credstore.py | 77 | 50 | 0 | PC별 비밀번호 저장소 (Windows DPAPI, 사용자 스코프 암호화). | class CredStore[set_password, get_password] |
| src/coupang_analytics/daily_snapshot.py | 109 | 33 | 0 | 수집 원본 날짜별 보관 — output/{종류}/{계정ID}/{YYYY-MM-DD}.json.gz (소유자 승인 2026-11-06). | has_day(out_dir, dirname, account_id); complete_files(out_dir, dirname, account_id); keep_before_overwrite(path, today, new); save(out_dir, dirname, account_id, payload, partial) |
| src/coupang_analytics/date_basis.py | 252 | 14 | 6 | 결과 통계 시트 날짜 칸 기준 = 판매일(D-368·D-369) — 옛 기준(칸 = 판매일+1) 마스터를 새 판 첫 실행 때 한 번 하루 당김. | class DateBasisError; has_mark(wb); mark(wb, note); votes(wb, out_dir); judge(wb, out_dir); shift_back(wb, out_dir); ensure_sales_date_basis(out_dir, log) |
| src/coupang_analytics/detail_images.py | 293 | 6 | 0 | 상품 상세페이지 이미지 추출 — 사용자의 **실제 Chrome 세션에 CDP로 붙어**, 현재 열려 있는 | class ExtractResult; collect_image_urls(page); extract_from_page(page, out_root, gallery, detail, log); extract_via_cdp(cdp_url, out_root, gallery, detail, log, connect_tries) |
| src/coupang_analytics/gsheet.py | 48 | 7 | 0 | 구글 시트 URL/ID 파싱 — `sheet_id_from_url` 만 남음. | sheet_id_from_url(url); sheet_link(doc_id, gid, row) |
| src/coupang_analytics/gsheet_api.py | 417 | 141 | 2 | 구글 스프레드시트 읽기/쓰기 — **서비스계정 인증**(Sheets API v4). | class GSheetError; load_sa_info(store, path); store_sa_json(raw_json, store); service_account_email(store); hidden_rows_from_response(resp); class GSheetClient[meta, title, sheet_titles, sheet_id, grid_row_count …]; check_access(url_or_id, store, sa_path) |
| src/coupang_analytics/gsheet_contractor.py | 116 | 4 | 2 | 셀독 계약자별 상품 현황 → 구글시트(설계안 11절 안1 · D-358 ⑩) — 매일 같은 시트를 통째 덮어쓰기. | cond_format_requests(ws, gid); plan_gids(old_ids, titles); push_report(client, wb, log, now) |
| src/coupang_analytics/gsheet_fill.py | 147 | 9 | 2 | 결과 구글시트 → 마스터 **빈 칸 채우기**(실행 시작 때 · T-159 · 소유자 11-23 '운용 마스터는 매일 처음 시작시 현행화'). | read_stat_grids(client, wb); fill_blank_cells(wb, grids, skip_labels, on_log) |
| src/coupang_analytics/gsheet_index.py | 500 | 16 | 2 | 출력 결과 구글시트의 `계정목록` 시트 생성·동기화 (Sheets API). | marketing_key(account_id, product); read_marketing(client, sheet); apply_marketing(accounts, marketing_map); roster_from_workbook(wb, stats_gids); delete_accounts(client, removed, sheet, on_log); delete_renamed_accounts(client, renamed, sheet, on_log); find_renamed_orphans(client, master_sheets, master_account_ids, skip, sheet, on_log); sync_index(client, desired, sheet, on_log, growth_asof) |
| src/coupang_analytics/gsheet_index_requests.py | 392 | 1 | 1 | 결과 구글시트 '계정목록' — 열 배치·행 계획·서식 요청 만들기(시트 읽기·쓰기 없음). | class IndexRow; class ExistingRow; class SyncPlan; plan_sync(existing, desired) |
| src/coupang_analytics/gsheet_stats.py | 332 | 24 | 4 | 출력 결과 구글시트의 **사업자별 통계 시트** 쓰기 — openpyxl 마스터 워크북을 그대로 미러링. | worksheet_to_requests(ws, sheet_id, index_gid, doc_id); push_statistics(client, wb, on_log); read_staff_keywords(client, wb); merge_staff_keywords(client, wb, on_log) |
| src/coupang_analytics/holiday_kr.py | 132 | 12 | 0 | 한국 공휴일·영업일 (POLICY `HOLIDAY_KR`). SSOT=designs/SETTLEMENT_MODULE.md §2. | class HolidaySourceError; is_business_day(d, holidays); next_business_day(d, holidays); add_business_days(start, n, holidays); substitute_holidays(entries); holidays(year, fetch, cache_dir, extra) |
| src/coupang_analytics/holiday_source.py | 100 | 12 | 1 | 공휴일 실 소스 — 한국천문연구원 특일정보 API(data.go.kr `getRestDeInfo`). SSOT=designs/SETTLEMENT_MODULE.md §2. | class HolidayApiError; parse_rest_days(payload, year); make_fetch(service_key, http_get, timeout); fetch_from_store(store, **kw) |
| src/coupang_analytics/human_mouse.py | 158 | 3 | 1 | 사람처럼 마우스 이동·스크롤·호버를 **실제 브라우저 입력**으로 재현(위조 아님, 실제 Input 이벤트). | human_move(page, x, y); human_scroll(page, bursts); approach_search(page); browse_serp(page) |
| src/coupang_analytics/human_typing.py | 194 | 2 | 1 | 사람처럼 한 글자씩 실제 키보드로 입력 — 붙여넣기(비신뢰 input) 대신 **신뢰 키이벤트**. | human_key_delay(); type_focused(page, text, jamo, delay) |
| src/coupang_analytics/input_list.py | 764 | 103 | 4 | 입력 분석용 엑셀 파싱 (계정·상품·옵션 계층). | class Option; class Product[display_title]; class Account[label]; class InputList; account_labels(rows); read_xlsx_rows(path); class PwCandidate; parse_password_candidates(rows) 외 11 |
| src/coupang_analytics/kw_ai.py | 344 | 11 | 1 | AI 기반 키워드 앵커 추출 + 관련성·쇼핑성 판정 (OpenAI ChatGPT). | class KeywordAIError; analyze_product(title, api_key, model, n); generate_keywords(title, use, identities, attributes, api_key, model, n); judge_keywords(title, candidates, api_key, model, use, core, identities); select_keywords(title, candidates_info, use, core, identities, n, api_key, model); recommend_title(current_title, keywords, brand, api_key, model) |
| src/coupang_analytics/kw_metrics.py | 43 | 11 | 2 | 키워드의 쿠팡 1페이지 경쟁 지표. | class KeywordCompetition[rocket_ratio]; page1_competition(browser, keyword) |
| src/coupang_analytics/kw_recommend.py | 441 | 12 | 7 | 키워드 추천/선정 — AI 용도·핵심(core) + AI 조합생성 + 핵심/연관 판정 + 핵심 밀착 선정. | class KeywordRec; class TrackKeyword; comp_from_idx(comp_idx); select_keywords_light(title, naver, ai_key, n, browser, log, exclude); recommend(seed_keyword, naver, browser, top_n); recommend_from_title(title, naver, browser, ai_key, top_n); rank_label(rank); keyword_in_title(keyword, title) 외 2 |
| src/coupang_analytics/kw_suggest.py | 78 | 5 | 1 | 쿠팡 자동완성(검색어 추천) 수집 — 키워드 선정 후보 소스. | class SuggestError; fetch_suggestions(browser, prefix); collect_suggestions(browser, seeds, log) |
| src/coupang_analytics/kw_volume.py | 152 | 19 | 0 | 네이버 검색광고 키워드도구 API — 월 검색량 + 연관 키워드. | class KeywordVolume[total, total_clicks]; class NaverCredentials; parse_credentials_file(path); class NaverAdApi[related_keywords, related_keywords_multi] |
| src/coupang_analytics/login_pacer.py | 194 | 15 | 2 | PC 공용 로그인 간격 + 정산 로그인 차단 뒤 쉼 — D-465(소유자 2026-12-14 18:19). | class PaceStop; default_path(); class Pacer[start_rest, before_submit]; pacer(); use(p); settle_scope(until); before_submit(log); start_settle_rest(log) |
| src/coupang_analytics/login_today.py | 233 | 31 | 1 | 그날 로그인 실패 기록 — D-068(소유자 2026-10-16). | fingerprint(account_id, pw); record_failure(account_id, reason, pw, out_dir, today, now); record_success(account_id, pw, out_dir, now); success_first(account_id, pws, out_dir, now); proven_ok(account_id, pw, out_dir, now); refused_today(account_id, pw, out_dir, now); held_value(account_id, pw, out_dir); held_accounts(out_dir) 외 2 |
| src/coupang_analytics/manual_keywords.py | 65 | 6 | 4 | 키워드 추천 탭 [선택 키워드 저장] → **결과파일의 그 상품 블록에 키워드 추가** + 결과 구글시트 반영(F2·D-033). | class ManualKeywordError; apply_manual_keywords(account_id, business, ledger_name, keywords, out_dir, gsheet_output_url, on_log) |
| src/coupang_analytics/match_anchor.py | 99 | 23 | 1 | 대장 줄 ↔ 쿠팡 VID **매칭 고정(앵커)** 저장소 — D-009(소유자 2026-10-09). | anchor_path(out_dir); key_of(name); class AnchorFileError; load_anchors(account_id, path); save_anchors(account_id, anchors, path); match_result_path(out_dir); save_match_result(account_id, mapping, path); save_ledger_amounts(account_id, amounts, path) 외 1 |
| src/coupang_analytics/memory_log.py | 209 | 11 | 1 | 실행 로그 `[메모리]` 줄(D-346 ④ · T-113) — 야간 무인 실행의 메모리를 로그만 보고 알 수 있게. | pc_memory_mb(); chrome_usage(); class Sample; measure(); class Tracker[reset, line, mark, around, state …] |
| src/coupang_analytics/payout.py | 149 | 15 | 1 | 정산 지급 정책 6종 (POLICY `PAYOUT_*` — 윙 최종액은 금액만·지급일은 쿠팡 정산캘린더). SSOT=designs/SETTLEMENT_MODULE.md §3. | class PayoutEstimate; week_sunday(d); payout_date(policy, week_end, revenue_month, holidays); rg_payout_date(ratio, period_start, period_end, holidays); first_payout_70(policy, rows); payout_amount(policy, row_amounts); estimate(policy, holidays, week_end, revenue_month, row_amounts) |
| src/coupang_analytics/pipeline.py | 754 | 45 | 24 | 전체 실행 오케스트레이션(`run_full`) — **계정별로 처음부터 끝까지 완결 + 이어서 하기 지원**. | compute_coupang_checks(report_acc, inv_status, date_iso); run_full(input_list, out_dir, ai_key, date_from, date_to, get_password, resume, carry_forward, redo_today, date_label, on_log, gsheet_output_url, registry_url, stock_url, designated); select_keywords_stage(naver, ai_key, out_dir, grow, on_log, gsheet_output_url, stock_url) |
| src/coupang_analytics/pipeline_gsheet.py | 411 | 20 | 14 | 파이프라인 ↔ 구글시트 연동(입력 관리대장·결과 시트)·백업·마스터 복원. | restore_master_from_gsheet(out_dir, url, on_log); backup_sources(out_dir, input_url, output_url, on_log); pull_gsheet_keywords(wb, output_url, log); pull_gsheet_blank_cells(wb, output_url, skip_labels, log); push_ledger_inventory(input_url, log, out_dir); push_company_stock(stock_url, input_url, log); inject_company_stock(wb, stock_url, log); push_coupang_checks(registry_url, checks, log) 외 1 |
| src/coupang_analytics/pipeline_login.py | 277 | 13 | 7 | ① 판매수집 — 계정 로그인(비번 후보·반자동·2차 인증·거부 값 안 넣기)과 로그인 오류 종류. | account_profile(account_id); class NeedLogin; class LoginBlocked; class LoginCredentialError; class LoginPwRecentlyRefused; class AccountSuspended |
| src/coupang_analytics/pipeline_paths.py | 153 | 50 | 2 | 파이프라인 공용 경로/단계 헬퍼 (leaf 모듈 — pipeline·pipeline_ranks·pipeline_gsheet 공유). | run_day_column(day); column_label(date_label); master_exists(out_dir); run_days(marker); write_run_stage(stage, out_dir, day, record_day); mark_run_day(day, stage, out_dir); read_run_stage(out_dir); read_last_run_stage(out_dir) |
| src/coupang_analytics/pipeline_plan.py | 164 | 1 | 2 | 실행 모드·이어하기 판단·실행 전 동기화 점검(로그인·수집 없음). | resumable_progress(out_dir); class RunPlan; plan_run_mode(newall, redo, meta, master, date_from, date_to, date_label, designated); column_dates(label_iso); run_title(keywords_off); run_log_labels(keywords_off, resume, redo_today, carry); preflight_sync_check(wb, input_list, log) |
| src/coupang_analytics/pipeline_process.py | 504 | 8 | 6 | ① 판매수집 — 상품/옵션 처리(_process_account·_process_option·블록 정리) + ② 키워드 검색량 매 실행 갱신(D-096). | purge_uncollected_vidless(wb, acc, log) |
| src/coupang_analytics/pipeline_ranks.py | 679 | 30 | 15 | ③ 순위(노출조회) — 반자동 검색(자동 타이핑+Enter·화면만 읽음)·egress 회전·track_ranks_stage. | rotation_can_rotate(); drive_rank(offscreen, run_once, log, should_stop, halt_reason, progress); track_ranks_stage(out_dir, on_log, should_stop, gsheet_output_url, stock_url, date_label, run_date) |
| src/coupang_analytics/pipeline_ranks_page.py | 271 | 6 | 3 | ③ 순위 — 쿠팡 검색 화면 읽기·검색 제출·차단 판정(화면 1개를 다루는 함수). |  |
| src/coupang_analytics/pipeline_sales.py | 579 | 55 | 18 | ① 판매수집 엔진 — 로그인·발견(상품조회/판매분석/재고)·계정별 처리(_process_account). | try_login_once(account_id, password, on_log, wait_otp) |
| src/coupang_analytics/pipeline_stages.py | 182 | 27 | 6 | 단계 조립(①판매수집 → ②키워드 선정 → ③반자동 순위 → 재고 역기록) — 단일 구현(정리 B6, 2026-10-10). | class StagePlan; plan_resume_stages(marker, prog); run_stages(input_list, plan, ai_key, naver, date_from, date_to, date_label, get_password, carry, redo_today, designated, grow, rank_date_label, should_stop, gsheet_input_url, gsheet_output_url, registry_url, stock_url, on_log) |
| src/coupang_analytics/power.py | 54 | 7 | 1 | 무인 실행 중 Windows 디스플레이/시스템 절전 억제(keep-awake). | keep_awake(active) |
| src/coupang_analytics/product_info.py | 109 | 10 | 1 | 상품 정보 날짜별 보관 — 상품조회/수정(vendor-inventory/search) 응답에서 정산이 쓸 칸만 옵션(vid)별로 뽑아 쌓는다(T-100·D-296 ③·D-316·D-318 ④). | extract(bodies); archive(out_dir, account_id, bodies, log, base_day); lookup(out_dir, account_id, on) |
| src/coupang_analytics/product_match.py | 377 | 7 | 2 | 입력 대장 상품 ↔ 쿠팡 발견(등록) 상품 매칭 → **추적 범위를 대장 상품으로 한정**. | build_tracked(ledger, res) |
| src/coupang_analytics/product_match_ai.py | 421 | 15 | 5 | 관리대장 상품명 ↔ 쿠팡 등록상품 **AI 중심 매칭**(D-009·소유자 2026-10-09). | class Pick; class MatchOutcome; similarity(lp, d, expo); shortlist(lp, cands, discovered, expo, k); build_request(ledger, lines, cand_ids, discovered, expo); parse_response(obj, lines, cand_ids); match_ledger(ledger, discovered, anchors, vendor_ok, ask, expo, today, embed); resolved(out) 외 2 |
| src/coupang_analytics/product_naming.py | 56 | 6 | 0 | 결과 블록 이름 현행화 — ③순위 검색결과의 **실제 노출상품명**으로(D-013 보완·소유자 2026-10-09). | serp_title(name); rename_to_exposed(wb, biz, pname, serp_name, log) |
| src/coupang_analytics/promo_sheet.py | 136 | 10 | 2 | 관리대장 '체험단' 시트 → 체험단 시작일 자동 연결(D-086·소유자 2026-10-19). | class PromoRow; parse_promo_rows(rows); read_promo_sheet(url_or_id, store, log); apply_promo_starts(wb, promo, log) |
| src/coupang_analytics/proxy_blocklist.py | 171 | 8 | 2 | 노출순위(③) egress IP 차단목록 — 차단 이력이 있는 egress IP를 기억해 재사용을 피한다. | parse_ip(text); load(); save(data); is_blocked(ip, data); entry(ip, data); record(ip, reason); count(data); resolve_egress_ip(browser, log) |
| src/coupang_analytics/proxy_manager.py | 234 | 8 | 0 | proxy_manager.py | class ProxyConfigurationError; class ProxyNode[endpoint, redacted_url]; class ProxyManager[load_proxies, load_from_file] |
| src/coupang_analytics/proxy_pool.py | 215 | 23 | 3 | 노출순위(rank) 검색 전용 프록시 — 비로그인 공개검색을 고정 IP 뒤에서 수행(2026-10-01 소유자 결정). | proxy_file_path(); load_manager(); rank_proxy(mgr); rank_proxy_url(reload); rank_proxy_or_skip(log); public_search_proxy(log); rank_proxy_pool_urls(); pick_rank_proxy(tried, log) 외 2 |
| src/coupang_analytics/rank.py | 274 | 22 | 4 | 검색 노출순위(Q2) — 비로그인 검색에서 광고 제외 오가닉 순위. | human_type_query(page, text); class RankBlocked; class SearchItem; extract_items(page); make_matcher(product_ids, vendor_item_ids, name_substr); warmup(browser); parse_serp_rank(page, matchers, max_rank); organic_rank(browser, keyword, matches, max_rank) |
| src/coupang_analytics/rank_schedule.py | 236 | 16 | 1 | ③ 노출순위 '재는 날' — 체험단 10일 매일 · 나머지는 계정 2묶음이 하루씩 번갈아(격일) (D-362 · 처음 D-257 3일 간격). | class RankPlan[turn, group_of]; account_key(wb, biz); load_plan(wb); assign(weights, groups, n); refresh_groups(wb, today, log); promo_start(wb, biz, product); ever_measured(wb, biz, product, keyword); is_due(plan, key, day, promo, measured) 외 3 |
| src/coupang_analytics/registry.py | 106 | 17 | 8 | 셀독계정상품이력관리원장 — 동기화 진입점(대장 → 원장 + 이력)과 공개 API. SSOT=designs/LEDGER_REGISTRY.md. | class SyncResult; sync(reg, snap, now, judge) |
| src/coupang_analytics/registry_apply.py | 165 | 1 | 6 | 셀독계정상품이력관리원장 — 대장 스냅샷을 원장 줄·이력으로 반영(계정·상품 추가/수정/관리중단/재개). SSOT=designs/LEDGER_REGISTRY.md §4. |  |
| src/coupang_analytics/registry_core.py | 143 | 7 | 1 | 셀독계정상품이력관리원장 — 핵심 자료구조(원장·이력 상태 계산·실행 컨텍스트). SSOT=designs/LEDGER_REGISTRY.md. | class RegistryGuardError; class RegistryIntegrityError; class Registry[account_ids, account_rows, row_status, mistaken_ids, next_no] |
| src/coupang_analytics/registry_gsheet.py | 445 | 30 | 6 | 셀독계정상품이력관리원장 — 구글시트 입출력(시트 5개 생성·서식·읽기·쓰기)·로컬 백업·실행. SSOT=designs/LEDGER_REGISTRY.md. | registry_from_values(raws); load_registry(client); save_registry(client, reg, res, now); write_coupang_check(client, checks, dry_run, on_log, lock_path); init_sheets(client, log); backup_local(raws, backup_dir, now, log); run_backfill(client, snapshots, log, dry_run, backup_dir, lock_path); run_sync(client, read_ledger, now, log, dry_run, backup_dir, lock_path, judge) |
| src/coupang_analytics/registry_history.py | 133 | 7 | 2 | 셀독계정상품이력관리원장 — 과거 시점 복원(as_of)·관리기간(managed_between)·무결성 점검. SSOT=designs/LEDGER_REGISTRY.md §7·§8. | as_of(reg, at); managed_between(reg, start, end); check_integrity(reg) |
| src/coupang_analytics/registry_input.py | 92 | 1 | 4 | 셀독계정상품이력관리원장 — 원장 → 앱 입력 변환(2단계 앱 연계). SSOT=designs/LEDGER_REGISTRY.md §10-1. | to_input_list(reg, as_of, on_log); password_map(reg); previous_password(reg, account_id) |
| src/coupang_analytics/registry_judge.py | 108 | 11 | 0 | 셀독계정상품이력관리원장 — 상품명 변경 의심 쌍 자동 판단(D-070·소유자 2026-10-16 "AI 가 판단해서 보정하고 자동 진행"). | loose_key(name); load_anchor_file(path); make_judge(ask, anchors, log); judge_account(reg, snap, old, new) |
| src/coupang_analytics/registry_lock.py | 83 | 56 | 0 | 셀독계정상품이력관리원장 — 원장 쓰기 동시 실행 잠금. SSOT=designs/LEDGER_REGISTRY.md §10-1. | class RegistryLockError; registry_lock(path, wait_sec, on_log) |
| src/coupang_analytics/registry_model.py | 324 | 32 | 2 | 셀독계정상품이력관리원장 — 열 정의·값 정규화·관리대장 파서(원장용 스냅샷). SSOT=designs/LEDGER_REGISTRY.md. | valid_account_id(aid); canon(v); canon_pw(v); class HistRow; class RegRow[key]; class SnapProduct; class SnapAccount[stopped]; class LedgerSnapshot[ref] 외 1 |
| src/coupang_analytics/registry_rename.py | 174 | 3 | 4 | 셀독계정상품이력관리원장 — 이름 변경(상품명·계정아이디) 보류·승인·반려. SSOT=designs/LEDGER_REGISTRY.md §6. |  |
| src/coupang_analytics/registry_settle.py | 186 | 18 | 1 | 셀독계정상품이력관리원장 — 정산 전용 계정(관리대장에 없는 위탁·우리 사업자 계정) 시트와 그 변경이력(D-103). | class SettleSheetError; class SettleRow[active, label]; parse_settle(values); replay(history_values); diff(prev, cur); ensure_sheets(client, log); sync_settle(client, now, log, dry_run); import_rows(client, accounts, skip_ids, own_ids, today) |
| src/coupang_analytics/report.py | 85 | 28 | 1 | 판매분석 '상품별 판매 리포트'(VENDOR_ITEM) 파싱. | class OptionMetric; parse_by_option(path) |
| src/coupang_analytics/run_result.py | 236 | 27 | 2 | 앱 [실행 결과 종합](D-168 앱 쪽 · D-172 판정 '원인 --> 결과') — ①②③·재고 역기록 실행 끝 블록. | is_error(stage, msg); verdict(crashed, stopped, failed, unfilled, unmatched); class RunSummary[enter, saved, close_now, block] |
| src/coupang_analytics/sales_dashboard.py | 267 | 6 | 1 | 통합 판매현황 상단 대시보드 집계(순수 로직·오프라인) — SSOT=designs/SALES_SUMMARY.md §5-1(소유자 2026-10-21). | class Point; class Kpi; class AccountRank; class Dashboard; last_full_week(yesterday); prev_month_same(yesterday); recent_month(yesterday); short_name(label) 외 6 |
| src/coupang_analytics/sales_history.py | 136 | 76 | 1 | 판매분석 판매금액 날짜별 누적 — output/판매분석_일별/{계정ID}/{YYYY-MM}.json (소유자 2026-10-13 · 달 파일 D-243 ③). | record(out_dir, account_id, date_from, date_to, metrics); record_period(out_dir, account_id, key, date_from, date_to, metrics); load_daily(out_dir); load_account(out_dir, account_id); load_periods(out_dir) |
| src/coupang_analytics/sales_summary.py | 242 | 59 | 0 | 통합 판매현황 집계(순수 로직·오프라인) — SSOT=designs/SALES_SUMMARY.md(소유자 2026-10-15·2026-10-21). | class Col; class Row; class AccountBlock; class Section; class Summary; month_key(d); week_monday(d); periods(yesterday, weeks, first) 외 8 |
| src/coupang_analytics/session_state.py | 263 | 5 | 1 | 세션 관측(observability) — 추측 대신 실측을 위한 상태 테이블 + 이벤트 로그(평문 SQLite). | failure_type_of(code, detail); is_global_signal(failure_type); observe_session_ok(account_id, final_url, auth_redirect, elapsed_ms, db_path); observe_reauth_required(account_id, final_url, db_path); observe_auth_success(account_id, final_url, elapsed_ms, db_path); observe_auth_failure(account_id, failure_type, final_url, db_path); observe_collection_done(account_id, db_path); observe_collection_empty(account_id, db_path) 외 3 |
| src/coupang_analytics/settlement_accounts.py | 169 | 36 | 3 | 정산 다운로드 입력 = 소유자가 주는 계정 파일(텍스트: 계정ID · 비번 · 대표자-사업자) — 관리대장 대신(2026-10-06). | class AccountsFileError; class SettleAccount; parse_accounts_text(text); read_accounts_file(path); login_passwords(a, store); alt_key(account_id); save_ledger_alternates(store, cands); display_name(a) 외 4 |
| src/coupang_analytics/settlement_additional_pay.py | 61 | 19 | 0 | 윙 추가지급(정산 > 추가지급) — 정산서 반영(D-116 ③①). | months_of(base, acct, snap); summarize(months); paid_by_day(months) |
| src/coupang_analytics/settlement_ads.py | 318 | 22 | 3 | 광고비·밀크런 원천 월별 수집 — 1원 정산(D-116 ③④⑤). 조회·보고서 요청·받기만(광고 설정은 건드리지 않음). | class NoAdCenter; html_login(exc); due_months(start, today); progress_months(start, today); refetch_months(folder, acct); left_months(folder, acct, start, today); pick_report(reports, ym, n_campaigns); report_xlsx(body) 외 1 |
| src/coupang_analytics/settlement_amount.py | 60 | 3 | 0 | 정산 금액 식 3종. SSOT=designs/SETTLEMENT_MODULE.md §4 (근거 COUPANG_SETTLEMENT_DOMAIN.md §3). | class MpRevenue; mp_revenue(sales, seller_coupon, fee, myshop_fee, deduction); rg_payout(settlement_target, milkrun, ads, cfs); class RgProfit; rg_home_profit(sales, seller_coupon, fee, fulfillment, ads, review_event, inventory_compensation) |
| src/coupang_analytics/settlement_confirmed.py | 465 | 5 | 10 | 쿠팡 확정 장부 만들기 — 계정ID × 판매 달(D-419 ② · T-188). 읽는 쪽 = `settlement_confirmed_read` · 월별 엑셀 = `settlement_confirmed_month`. | class Month[all_rows, settle_files]; collected_days(base); gather(base, today, days); reasons(m, day); build_body(m, day); rows_digest(rows); order_digest(rows); covers(old, new) 외 9 |
| src/coupang_analytics/settlement_confirmed_month.py | 131 | 3 | 5 | 쿠팡 확정 장부 월별 엑셀(`월별/{YYYY-MM}.xlsx`) — 계정·채널별 판매·수수료·정산대상·공제 항목별·최종지급·확정 여부·확정일·못 닫는 사유(D-419 ②). | rows(pairs); write(root, idx, ym, pairs, on_log) |
| src/coupang_analytics/settlement_confirmed_read.py | 140 | 21 | 0 | 쿠팡 확정 장부(`output/정산확정`) 읽기 — 닫힌 달 = 장부 값, 안 닫힌 달 = 원본(D-419 ② · T-188). 장부 만들기 = `settlement_confirmed`. | class ConfirmedBroken; file_key(path); encode(body); decode(data); digest(data); case_path(root, aid, ym); use(root); sheets(path) 외 3 |
| src/coupang_analytics/settlement_consignor_gsheet.py | 240 | 15 | 3 | 위탁자 정산서(3차 형식) → 구글시트 그리기 · 검산 · 탭 PDF 내보내기 (T-38 S3). | class StatementCheckError; class TabPlan; class StatementPlan[months, pdf_gids]; check(d); check_all(ds); month_label(d); tab_title(d); plan_tabs(ds) 외 5 |
| src/coupang_analytics/settlement_consignor_gsheet_fixed.py | 291 | 5 | 2 | 위탁자 정산서(3차 형식 · 구글시트) 위탁자 탭 — 고정 형식(D-343): 항목 줄은 계정·달과 상관없이 늘 같은 자리 · 값 없으면 공란. | amt(v, **kw); fixed_shape(d); page1_groups(d, issued); page2_head(d, title); detail_pages(d, issued); consignor_sheet(d, issued) |
| src/coupang_analytics/settlement_consignor_gsheet_layout.py | 339 | 21 | 0 | 위탁자 정산서(3차 형식 · 구글시트) 그리기 바탕 — 색·칸 서식·행 쌓기(Page)·쪽 나누기·Sheets API 요청 만들기. | class StatementLayoutError; col(x); tf(size, bold, color); cell(value, size, bold, color, bg, align, fmt, runs, wrap, valign, pad); amt(v, signed, size, bold, bg, color); won(v); class Page[row, spacer, height]; head(pg, title, sub, who) 외 11 |
| src/coupang_analytics/settlement_consignor_gsheet_pages.py | 221 | 13 | 1 | 위탁자 정산서(3차 형식 · 구글시트) 공용 이름·금액 도우미 + 달 요약 탭(행 묶음 Page). | pending(d); shown_status(d); line_amounts(d); separate_total(d); coupang_took(d); who_line(d, issued); flow_sum(d, word); summary_values(d) 외 3 |
| src/coupang_analytics/settlement_consignor_month.py | 171 | 28 | 10 | 위탁자 정산서 3차 형식(구글시트) — 숫자 만들기: 계정 1개 × 판매 달 1개 → 정산서 자료 dict + 자동 검산. T-38 계획 S2 | class ConsignorJudge; load_judge(inputs, added, names); lines_2025(led, aid); account_source(ctx, acct); sale_months(src); build_month(ctx, account, month, judge); failed_checks(data) |
| src/coupang_analytics/settlement_consignor_month_calc.py | 517 | 33 | 5 | 위탁자 정산서 3차 형식 — 한 달 계산 상태(MonthState) + 1~4 판매(확정·정산 예정) + 5 광고비. T-38 S2(샘플 `s03_compute.py` Month 의 | jl(v); kst_day(iso); kst_month(iso); cum_round(xs, target); pct(x); month_end(m); class MonthState[managed, is_m, vid_pid, vid_managed, managed_vid …]; sales(st) 외 6 |
| src/coupang_analytics/settlement_consignor_month_cost.py | 458 | 24 | 9 | 위탁자 정산서 3차 형식 — 6 창고·배송비 · 7 밀크런 · 8 재고 보상 · 6·7·8 상품 자료 전 금액 나누기 · 9 계정 공통 · 비중(10 별도 입금 = `_sep`). | logistics(st); milkrun(st); compensation(st); alloc_pending_costs(st); other_common(st); expect_values(st); reg_rows(inventory, mpids, is_mv); reg_month(rows, month) 외 2 |
| src/coupang_analytics/settlement_consignor_month_dep.py | 228 | 14 | 4 | 위탁자 정산서 3차 형식 — 11 날짜별 입금 · '어디로 갔나요'. T-38 S2(샘플 `s03_compute.py` deposits·_dep_rows 를 나눔 · 계산식·순서 그대로). | hold_release_notes(line_info, month); deposits(st, lines8, applied); dep_rows(st, net_coupang, sep_int); flow(st, rows) |
| src/coupang_analytics/settlement_consignor_month_milk.py | 79 | 7 | 0 | 위탁자 정산서 3차 형식 — 7 밀크런을 쿠팡이 뺀 지급 줄 찾기(T-179 ⑩). `settlement_consignor_month_cost.milkrun` 이 부름 · 순수 함수. | milk_months(files, lines) |
| src/coupang_analytics/settlement_consignor_month_names.py | 78 | 3 | 1 | 위탁자 정산서 3차 형식 — 2쪽 상품 줄 묶기(AI 판정표 `상품이름_판정.json` · D-241 ③). T-38 S2(샘플 `s03_compute.py` | name_groups(st, active); candidate(st, pid) |
| src/coupang_analytics/settlement_consignor_month_out.py | 315 | 16 | 6 | 위탁자 정산서 3차 형식 — 원 단위 상품표 · 9 계정 공통 반영 · 자동 검산 · 판단 문장 · 결과 dict 조립. | product_table(st, merged); rg_kinds(st, line6); common_row(cat); common_out(st); coupang_by_cat(st); cash_gap(cc); checks(st, out, lines8); month_status(pending, late) 외 5 |
| src/coupang_analytics/settlement_consignor_month_sep.py | 76 | 6 | 5 | 위탁자 정산서 3차 형식 — 10 별도 입금(D-236 · 정산 금액에 넣음): 우대수수료 환급 2줄 + 추가지급 1줄(D-343 고정 3줄). | separate(st) |
| src/coupang_analytics/settlement_consignor_month_unpaid.py | 147 | 9 | 2 | 위탁자 정산서 3차 형식 — 쿠팡이 청구했지만 아직 안 뺀 비용(광고·밀크런·물류비)의 갈래(T-201 · D-309 ① · D-443) · st = MonthState. | pct(v); final_done(st, ch); later_paid(st, ch); no_money(st, ch); cost_state(st, rest); scale(st, col, cat, k); cfs_rest(st, chk, tot_all); milk_settle(st, total, by_date, path) |
| src/coupang_analytics/settlement_consignor_month_wingad.py | 208 | 9 | 2 | 위탁자 정산서 3차 형식 — 5 광고비 중 쿠팡이 지급 줄에서 이미 뺀 금액의 달·위치와 아직 안 뺀 몫(T-186). `settlement_consignor_month_calc.ads` 가 부름 · st = MonthState. | ad_months(bills, lines, rg); ad_deducted(st, rg_lines, as_is) |
| src/coupang_analytics/settlement_consignor_pdf.py | 253 | 7 | 5 | 위탁자별 정산서 PDF 묶기(D-260 · 소유자 11-16 "PDF로 위탁자별 파일 다시 내보내줘"). | class ConsignorPdfError; summary_title(d); ordered(ds); month_summary_sheet(ds, issued); pdf_name(ds); consignor_pdf(session, clients, ds, issued, out_dir); load_data(folder, accounts, months); run(folder, sheets, issued, out_dir, session, client_for, accounts, months, log) |
| src/coupang_analytics/settlement_docs.py | 479 | 23 | 2 | 정산 월자료(D-161 2단계 · D-170 소급 단계 · D-171) — 조회만으로 받는 달 단위 근거 자료와 RG 반품내역. | due_months(kind, today); months_after(lag_days, today); call_html(page, method, path, body); parse_invoice_table(html, head); fetch_purchase_tax(html_call, f, t, gap); fetch_consign_tax(html_call, f, t, gap, max_pages); fetch_live(call, ym, gap); fetch_order_detail(call, f, t, gap) 외 6 |
