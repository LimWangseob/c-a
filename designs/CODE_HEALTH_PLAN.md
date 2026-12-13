# 코드 건강 정비 런북 (회귀 차단 + 썩음 정리)

> 목적: 잦은 수정으로 4개 파일이 비대·괴물함수화되고 회귀("과거 정상→오류")가 반복됨. 이 문서는 **측정된 데이터**와
> **실행 계획**을 담아, 새 세션이 그대로 이어받아 진행하게 한다. 소유자 지시 순서(4단계)를 따른다.
> 작성 2026-09-22. 기준 커밋 `dbcb11f`(폴더/경로 재설계 + 복원 버그2 + config.json). 작업트리 깨끗.

## 0. 핵심 결론 (먼저 읽기)
- **누더기는 전 코드가 아니라 4개 파일에 집중**: `pipeline.py`·`workbook.py`·`app_qt.py`·`app.py`. 나머지 25+ 모듈은 **건강(radon MI = A)** → **건드리지 말 것**.
- 문제는 **죽은 코드가 아니라**(vulture 신뢰도 80%서 1건) **거대 함수 + 회귀 방어장치 0**(pytest·tests/·git 훅 전무).
- 처방 = **전면 재작성 아님**(로직은 맞고 검증 통과). **"회귀 게이트 세팅 → 제자리 분해"**.
- **측정도구 설치됨**: `vulture`, `radon`(pip). pytest는 미설치(현재 테스트=수동 스크립트 3개).

## 1. 측정 리포트 (2026-09-22, 재현 명령은 §6)

### 1-1. 크기 (총 12,382줄)
| 파일 | 줄 수 |
|---|---|
| src/coupang_analytics/pipeline.py | 1933 |
| ui/app_qt.py | 1617 |
| src/coupang_analytics/workbook.py | 1576 |
| ui/app.py | 911 |
| collector.py | 740 · input_list.py 556 · browser.py 520 · rank.py 514 · gsheet_index.py 491 (그 외 전부 <420) |

### 1-2. 유지보수지수 radon MI (낮을수록 썩음: A>B>C)
- **C (0.00)**: `pipeline.py`, `workbook.py`, `app_qt.py`  ← 최악
- **C (8.51)**: `app.py`
- **나머지 전부 A (21~100)** — 정상. (collector 21.7, input_list 25.8, browser 28.8, rank 31.2 … appconfig 84, apppaths 78)

### 1-3. 복잡도 radon CC (전체 평균 B/5.5=정상. 괴물 함수만 문제)
| 함수 | 등급(CC) | 파일 |
|---|---|---|
| `run_full` | **F (75)** | pipeline.py:1111 |
| `_process_account` | **F (72)** | pipeline.py:753 |
| `_login_and_discover` | **F (54)** | pipeline.py:447 |
| `_track_ranks_semi` | F (45) | pipeline.py:1787 |
| `apply_style` | **F (52)** | workbook.py:993 |
| `_assemble_candidates` | F (45) | kw_recommend.py:161 |
| `_parse_grid` | F (41) | input_list.py:213 |
| `_assign` | E (40) | product_match.py:75 |
| `do_run_full` | E (33/34) | app_qt.py:1032 · app.py:438 |
| `_build_index` D29 · `normalize_date_columns` D26 · `set_display_name` D21 | D | workbook.py |
| `track_ranks_stage` D27 · `select_keywords_stage` D25 | D | pipeline.py |
| `wait_for_login` D27 (browser) · `organic_ranks_batch` D25 (rank) · `write_ledger_inventory` D22 (input_list) | D | ✅ 전부 분해 완료(2026-09-29·행동 불변·D+ 전멸) |

### 1-4. 죽은 코드 vulture
- 신뢰도 80%: **1건**(`detail_images.py:149` ternary). 60%: 59건(대부분 오탐=동적호출·미사용인자).
- ✅ **제거됨**: `pipeline._backfill_ranks`/`_measure_unfilled_once`/`_count_unfilled_ranks`(offscreen 순위백필·폐기·2026-09-26 물리 삭제)·`kw_shopping.py`(네이버쇼핑 API 종료·2026-09-25 삭제).

### 1-5. 테스트/훅 인프라 = 없음
- pytest·`tests/`·`pytest.ini`·git 훅 **전무**. 테스트=수동 스크립트 3개:
  - `tools/verify_offline.py` — **16.4s** (⚠[6] Phase B가 실 OpenAI/네이버 API 호출 의심 → 느리고 불안정)
  - `tools/verify_gsheet_offline.py` — 1.0s
  - `tools/simulate_pipeline.py` — 8.4s (모킹 14시나리오)
  - 합 ~26s. 전부 `python tools/X.py`로 실행, `[통과]/[실패]` 출력.

### 1-6. 회귀 출처 (git log 최근 20)
- **되돌림 반복**: 판매상태 RFM↔productStatus 3회(`51c042b` 되돌림 → `871706a` 재적용), 키워드 로직(`69e7561`→`53174ef` 되돌림). 막을 게이트가 없어 회귀가 반복 유입.

## 2. 진단
①4개 파일이 비대·괴물함수라 한 가지 고치면 다른 분기가 깨짐 ②커밋 전 회귀를 잡을 게이트 0 ③근거 없는 되돌림.
→ 처방 = **정리(제자리 분해) + 회귀 게이트**. 전면 재작성은 위험(하드코딩된 엣지케이스·정책 다수).

## 3. 4단계 실행 계획

### 단계 1 — 테스트 게이트 + 3계층 훅  ✅ 완료 (2026-09-22)
- [x] `tools/run_checks.py` 신설 = 3 스크립트 **서브프로세스** 순차 실행(하나 죽어도 나머지 계속)·하나라도 실패 시 exit 1·요약. `--quick`=빠른 2종(시뮬+구글시트, pre-commit용). 전체 **16.9s**(<30s).
- [x] **verify_offline 실 API 제거**: [6]을 **결정적 모킹**으로 교체 — `kw_ai._ask`/`_client`(OpenAI)와 `_FakeNaver`(네이버) **경계만** 페이크, 실제 `select_keywords_light` 로직(후보조립→판정→압축→AI선정) 그대로 실행. 판정/선정 페이크는 프롬프트 안 후보를 되받아(echo) 일관 유지. **16.4→3.3s·결정적.** 실 API 실증은 `VERIFY_REAL_API=1` 옵트인(기존 경로 보존).
- [x] **3계층 훅**(`tools/install_hooks.py`가 SSOT·`.git/hooks/`에 기록·`--status`/`--uninstall`):
  1. **pre-commit**: 스테이징 .py `py_compile` + `run_checks.py --quick`(시뮬+구글시트, ~12s).
  2. **pre-push**: `run_checks.py`(전체) + `check_complexity.py`(품질).
  3. **품질 게이트** `tools/check_complexity.py`: 4파일(KNOWN_BAD) **밖** 파일이 MI **C로 추락 시 차단**(exit 1) + 4파일 밖 새 **D+(CC≥21) 괴물함수 경고**(현재 7개=기존 단발성). radon 미설치면 조언만(통과).
- 수용기준 ✅: `run_checks.py` 초록 + 훅이 문법오류 스테이징 커밋을 실제 차단(실증 완료·로그 head 불변).

### 단계 2 — CLAUDE.md 규칙 + 메모리  ✅ 완료 (2026-09-22)
- [x] CLAUDE.md에 "코드 건강 규칙 (회귀 방지)" 섹션 추가(커밋 전 게이트·실 API 금지·CC≤15·파일≤600·되돌림 근거 메모·건강 파일 미접촉·행동 불변 분해).
- [x] 메모리(feedback) [[code-health-regression-gate]] 저장([[fix-from-real-evidence]]·[[commit-with-design-and-memory]] 연결) + [[handoff-code-health]]·MEMORY.md 갱신.

### 단계 3 — 썩음 측정  ✅ 완료 (이 문서 §1). 판정 = **정리(분해)**.

### 단계 4 — 나쁜 파일부터: 행동 고정 → 제자리 분해
순서(썩음순): **① pipeline.py → ② workbook.py → ③ app_qt.py → ④ app.py.**
각 파일 공통 절차:
1. **핀 테스트 보강**: 그 파일의 핵심 행동을 `simulate_pipeline`/`verify_offline`이 이미 덮는지 확인, 얇으면 시나리오 추가(먼저!).
2. **분해**(제자리·행동 불변):
   - `pipeline.py`(1933) → **모듈 분리** 제안: `pipeline_sales.py`(①로그인·발견·판매수집·`_login_and_discover`/`_process_account`), `pipeline_ranks.py`(③ `track_ranks_stage`/`_track_ranks_semi`/자동순위), `pipeline_gsheet.py`(`_push_gsheet`/`push_ledger_inventory`/`restore_master_from_gsheet`), `pipeline.py`=오케스트레이터(`run_full`을 단계 호출자로 축소). **`run_full` F75·`_process_account` F72를 작은 함수로 추출**(계정 루프·옵션 루프·지표기록·마이그레이션 분리).
   - `workbook.py`(1576) → `apply_style` F52를 렌더 헬퍼로 쪼개기, 인덱스/날짜정규화 분리 검토(단 openpyxl 상태 결합 주의).
   - `app_qt.py`/`app.py` → `do_run_full` E33 공통 로직을 백엔드/헬퍼로 빼 UI 중복 축소.
3. **매 추출 후 `run_checks.py` 통과**(초록 유지가 절대 규칙). 커밋은 작게·자주.
- 수용기준: 파일 MI가 C→B이상, 괴물 함수 CC가 F→C이하, 검증 3종 계속 초록.

#### pipeline.py 진행 (2026-09-22, 커밋 05ac18b~66bb61f)
- ✅ **`run_full` F(75)→C(15)**: `_column_label`·`_reconcile_ledger_accounts`·`_finish`(+`_RunCtx`)·
  `_collect_session_first`/`_collect_with_login`·`_init_run_state`(+`_RunInit`)·`_validate_or_raise`·
  `_finalize_run` 추출. run_full=오케스트레이터(검증→초기화→컬럼→2패스 수집→대조→마무리).
- ✅ **`_process_account` F(72)→C(18)**: `_ProcCtx`+`_process_option`(C14)·`_resolve_keywords`(C11)·
  `_frozen_keywords`(C18)·`_migrate_product_blocks`(C16) 추출.
- ✅ **핀 테스트 보강 완료(2026-09-22)**: `tools/pin_login_ranks.py` 신설 — `_login_and_discover`·
  `_track_ranks_semi` 를 **실제 코드로** 오프라인 구동(경계만 페이크: `WingBrowser`=`_FakeWing`,
  collector 함수, rank 헬퍼). 13시나리오로 제어흐름 고정: **A**세션재사용·**B**NeedLogin(1차 미제출)·
  **C**LoginBlocked·**D**LoginCredentialError(재시도 없음)·**E**otp 건너뜀·**F**반자동 1회 재시도 회복·
  **G**discover PWTimeout→상품조회 vid 계속·**H**Failed to fetch 1회 재시도·**I**상품조회 실패→판매분석 폴백·
  **J**반자동 순위 정상·**K**차단→쿨다운 재개·**L**쿨다운 초과→당일 중단(halt)·**M**키워드 없는 2차 블록 건너뜀.
  `run_checks.py`(quick 포함)에 4번째로 배선, 전체 게이트 27.9s(<30s)·결정적. **이제 두 함수 분해 시 회귀 감지됨.**
- ✅ **`_login_and_discover` F(54) 분해 완료(2026-09-22, 커밋 96d7205)**: 오케스트레이터로 축소(with 안에서
  `_ensure_login`→`_discover_products` 만 호출). 로그인 국면=`_ensure_login`(세션판정·NeedLogin)→`_fresh_login`
  (C16)→`_semi_retry_login`(반자동 1회 재시도)·`_resolve_login_failure`(blocked/cred/otp 분기). 발견 국면=
  `_discover_products`(C16)→`_run_discover`(PWTimeout·Failed-to-fetch 재시도)·`_augment_vids`(미매칭 vid 보강).
  4-튜플 이른 return·예외(NeedLogin/LoginBlocked/LoginCredentialError) 제어흐름 보존. 핀 A~I 가 고정.
- ✅ **`_track_ranks_semi` F(45) 분해 완료(2026-09-22, 커밋 5e6185e)**: 가변 카운터를 `_SemiState` dataclass 로
  묶고 오케스트레이터는 2중 루프만. `_semi_start_log`·`_semi_browser_prep`·`_semi_track_product`(C20)→
  `_semi_search_one`(자동제출/사람Enter)·`_semi_on_miss`(서킷브레이커=쿨다운 재개/당일 중단)·`_semi_record`
  (파싱·기록·저장). 핀 J~N 이 정상/차단→쿨다운/중단/2차블록/사람Enter 를 고정.
- ⬜ **남은 D(다음 세션)**: `track_ranks_stage` D(27)·`select_keywords_stage` D(25). **파일 MI 는 여전히 C(0.00)** —
  radon MI 는 ~2100줄 대형 파일에서 포화(0.00)라 함수 CC 를 낮춰도 B 로 안 오른다. **B 이상은 모듈 분리**
  (pipeline_sales/ranks/gsheet, §단계4)가 필요 → 다음 별도 단계. 이번 세션 목표(두 F 괴물함수 제거)는 달성.
- ⬜ **라이브 검증 남김(사무실)**: 로그인/순위는 오프라인 핀으로 100% 못 잡으니, 분해 후 사무실에서 ①판매수집·
  ③순위 1회 라이브 확인 권장(정책 엣지케이스 실측). 근거 없는 되돌림 금지([[fix-from-real-evidence]]).

#### workbook.py 진행 (2026-09-22, 커밋 22b41d3·3388f35)
- ✅ **서식 핀 먼저(커밋 22b41d3)**: verify_offline/simulate 는 `apply_style` 호출은 하나 **값만 assert**하고 서식은
  미검증 → `tools/pin_apply_style.py` 신설(제목/틀고정/열너비·상품/키워드/지표 색·판매중지↔판매중 불일치 적색
  C00000·마케팅 배경·그룹 굵은선/얇은선·꼬리행 정리). run_checks 5번째로 배선.
- ✅ **`apply_style` F(52)→A(3) 분해(커밋 3388f35)**: 팔레트=`_StyleCtx` dataclass, `cell/merge/edge` 클로저→모듈
  헬퍼(`_sty_cell/_sty_merge/_sty_edge`). `_style_sheet`(B10)→`_style_block`(A5)→`_mkt_cols`·`_find_kw_head`·
  `_style_metric_rows`·`_style_keyword_rows`(C11)·`_flag_sale_mismatch`·`_style_block_edges`(C11). **workbook 에 F/E 괴물 0.**
- ⬜ **남은 D(다음)**: `_build_index` D·`normalize_date_columns` D·`set_display_name` D. **파일 MI 는 여전히 C(0.00)**
  (1576줄 포화) — pipeline 과 동일하게 B 이상은 모듈 분리가 필요(별도 단계).

#### app_qt.py·app.py 진행 (2026-09-22, 커밋 5f38502)
- ✅ **`do_run_full` E(33/34)→C(16/18) 분해 + 실행모드 로직 백엔드 공통화**: 두 UI 에 중복돼 회귀가 잦던
  실행모드 결정을 **순수 백엔드**로 추출 — `plan_run_mode`(RunPlan: newall/redo/resume/carry + meta 기간 덮기)·
  `run_title`·`run_log_labels`(확인/로그 문구). 각 UI 는 `_require_run_inputs`(검증)·`_full_pipeline_task`
  (①②③ 백그라운드, do_run_full 시점 스냅샷 인자로 실행시점 값 고정) 추출. **app_qt=단계마커+재고역기록 포함·
  app.py=미포함**(폴백 기존 동작 그대로)·app.py 만의 date_label 복원도 보존. 신규 핀 `tools/pin_run_plan.py`
  (P1~P7)로 실행모드·라벨 골든값 고정(예전 회귀 핫스팟). 두 UI 정상 import 확인.

### ⭐⭐마일스톤(2026-09-22): 4개 나쁜 파일의 **D/E/F 괴물함수 전멸(전부 C 이하)**
- pipeline: run_full F75·_process_account F72·_login_and_discover F54·_track_ranks_semi F45·track_ranks_stage D25·
  select_keywords_stage D25 → 전부 제거(각각 헬퍼로 분해, 최고 C).
- workbook: apply_style F52·_build_index D29·normalize_date_columns D26·set_display_name D21 → 전부 제거.
- app_qt/app: do_run_full E33/E34 → C(실행모드 로직 백엔드 공통화).
- **`python -m radon cc <4파일> -n D` = 빈 결과**(D+ 0개). 검증: 게이트 6종 + 품질 게이트 초록.
- **✅라이브 ①(로그인·발견) 통과(2026-09-22 사무실 nicoable)**: 분해 `_ensure_login`/`_fresh_login`/`_discover_products`/
  `_run_discover`/`_augment_vids` 프로덕션 정상(행동 불변 실증) — 로그인·상품조회 7상품·판매분석 23옵션·재고 21vid·
  판매상태 15vid(판매중9/중지4/부분2)·미매칭 3vid 보강·대장 3전건. 도구=`verify_login_discover_live.py <계정ID> --semi`(읽기전용).
- ✅ **별도 발견 해결(2026-09-22)**: 구글시트 **입력 관리대장 403**(SA `coupang-sheet-bot@…` 미공유)이었으나 소유자가 SA를 **편집자로 공유** → 정상 로드 확인("셀독리스트" 27계정, gsheet 직접·폴백 없음). 무인 gsheet 입력·재고 역기록 복구. (결과 통계 시트엔 원래 SA 편집자 있었음 — 둘은 별개 스프레드시트.)
- **남은 것 = (1) 4파일 MI C→B 는 모듈 분리 필요**(대형파일 radon MI 포화·별도 단계·테스트 가로채기 재배선 위험) **(2) ③순위 라이브 검증**(핫스팟 권장·사무실 IP는 차단 이력).
- 회귀 게이트 = `run_checks.py` **6종**(시뮬·핀3[login_ranks 16시나리오·apply_style·run_plan]·구글시트·오프라인), quick=5종.
- **모듈 분리**(pipeline_sales/ranks/gsheet)는 함수 CC 정리 후 별도 단계로(지금은 제자리 분해로 충분).

#### ⭐다음 세션 착수 레시피 (START HERE — pipeline.py 마저)
0. **환경 확인**: `python tools/install_hooks.py --status`(둘 다 '설치됨'), `python tools/run_checks.py`(초록) 먼저.
   커밋 기준선 = `66bb61f`(분해7/N) 또는 `e19e551`(문서). 미푸시 커밋 9개 있음.
1. **⚠핀 테스트 먼저(필수)**: `_login_and_discover`·`_track_ranks_semi`는 **simulate 가 통째로 페이크**
   (`tools/simulate_pipeline.py`의 `_fake_login_and_discover`·`_fake_track_ranks_semi`로 `_install_fakes`가
   교체) → **실제 코드가 오프라인에서 0% 실행됨.** 지금 추출하면 회귀를 못 잡는다. 먼저 커버를 붙일 것:
   - **방법**: 실제 함수를 돌리되 **경계만** 페이크. `_login_and_discover`는 `WingBrowser`(현재 `_FakeBrowser`는
     빈 스텁 → `goto`/`page.wait_for_timeout`/`authenticated`/`autofill_login`/`wait_for_login`/`classify_login`/
     `show`/`hide`/`page.url` 를 갖도록 확장)와 collector 함수(`fetch_vendor_inventory`/`discover`/`fetch_inventory`/
     `sale_status_by_vid`/`fetch_sales_roster`) 를 페이크로. 검증할 분기: **세션재사용**(authenticated=True)·
     **NeedLogin**(login=False+미인증)·**LoginBlocked**(classify 'blocked')·**LoginCredentialError**(classify
     'error', 재시도 안 함)·**otp 건너뜀**(classify 'otp'→None 반환)·**반자동 1회 재시도**(semi)·**discover 없음**
     (PWTimeout→vendor_products로 계속)·**Failed to fetch 1회 재시도**. `_track_ranks_semi`는
     `_prefill_search`/`_submit_search`/`_wait_results_loaded`/`_all_pages`/`organic_ranks`를 페이크로 실제 함수 구동.
   - 이 핀 테스트를 `verify_offline` 또는 `simulate`에 **추가하고 게이트 초록** 확인 후에만 분해.
2. **분해(핀 초록 유지)**: `_login_and_discover` F54 = 로그인 국면(세션판정·자동입력·wait·분류·반자동재시도)을
   `_ensure_login(...)`로, 발견 국면(vendor/discover/inventory/scope/augment)을 `_discover_products(...)`로 분리.
   이른 return(4-튜플)·예외(NeedLogin/LoginBlocked/LoginCredentialError) **제어흐름 절대 보존**. `_track_ranks_semi`
   F45 = 키워드 루프·쿨다운재개·차단중단을 헬퍼로. 목표 CC≤C, 게이트 매 추출마다 초록.
3. 파일 MI 가 B 이상 되면 (이 두 F 제거 시) **수용기준 달성** → workbook.py(`apply_style` F52)로 이동.
4. **라이브 검증 남김**: 로그인/순위는 오프라인 핀으로도 100% 못 잡으니, 분해 후 사무실에서 ①판매수집·③순위
   1회 라이브 확인 권장(정책 엣지케이스 실측). 근거 없는 되돌림 금지([[fix-from-real-evidence]]).

## 4. 실행 순서 (권장)
1. **단계 1·2 먼저**(게이트·훅·규칙) — 이후 모든 수정에 회귀 자동 차단. (반나절)
2. 그다음 **단계 4를 파일 하나씩**, 새 세션마다 한 파일(또는 한 함수군)씩·게이트 초록 유지. pipeline.py부터.
3. 각 세션 종료 시 이 문서 체크박스 갱신 + 메모리 반영([[commit-with-design-and-memory]]).

## 5. 안전 규칙 (지킬 것)
- **A등급(건강) 파일은 건드리지 말 것**(불필요 변경=새 회귀).
- **행동 불변 분해**: 로직 바꾸지 말고 위치만 옮기기. 정책·엣지케이스(로그인 판정·Akamai·날짜라벨·옵션분리·매칭 게이트) 보존.
- **매 단계 게이트 통과** 없이는 다음 진행 금지.
- 되돌림은 반드시 **실측 근거 메모**와 함께([[fix-from-real-evidence]]).

## 6. 측정 재현 명령
```
# 크기
wc -l src/coupang_analytics/*.py ui/*.py | sort -rn
# 유지보수지수(MI) — C가 썩음
python -m radon mi src/coupang_analytics ui -s
# 복잡도(CC) — D+ 괴물함수
python -m radon cc src/coupang_analytics ui -s -n D
# 죽은 코드
python -m vulture src/coupang_analytics --min-confidence 80
# 테스트 게이트(현재 수동)
python tools/verify_offline.py && python tools/verify_gsheet_offline.py && python tools/simulate_pipeline.py
```
(vulture·radon는 pip 설치됨. 없으면 `python -m pip install vulture radon`.)

## 8. 2026-09-26 회귀 재발견 + Tier A(제자리 분해·게이트 구멍) — ✅ 완료

### 8-1. 재측정(2026-09-26, 재현 §6) — 회귀 확증
- **크기 폭증(9/22→9/26, 9이슈 대량 수정 부작용)**: pipeline 1933→**2684**(+751)·workbook 1576→**2460**(+884)·collector 740→**840**(MI A→B). app_qt 1630·app 876.
- **MI**: pipeline·workbook·app_qt = **C(0.00)**(대형 파일 포화·모듈 분리 전까진 안 오름)·app = B(11.54).
- **⚠D+ 재유입**: 9/22 "4파일 D/E/F 전멸"이 깨져 **새 D 8개**가 pipeline·workbook 에 기어듦(전부 9이슈 신규/대폭수정 함수):
  pipeline `preflight_sync_check` D28·`_discover_products` D26·`_semi_track_product` D21 /
  workbook `_reindex` D27·`_migrate_keyword_col` D27·`_index_row` D23·`promo_effect` D22·`_regroup_sheet_blocks` D21.
- **원인=게이트 구멍**: `check_complexity.py` 가 4파일 **내부** D+ 를 경고조차 안 함 → 회귀 무저항 유입. (죽은코드는 vulture 80% 0건.)

### 8-2. Tier A(저위험·회귀 즉시 차단) — ✅ 완료
- **8개 D 함수 제자리·행동 불변 분해**(전부 ≤C, 게이트 매 단계 초록):
  - workbook: `_regroup_sheet_blocks`→`_snapshot_blocks`+`_rewrite_blocks` · `promo_effect`→`_promo_series_ba`+`_promo_sales_part`+`_promo_rank_part` ·
    `_reindex`→`_scan_meta_vids`+`_reindex_meta_rows`+`_reindex_sheet` · `_migrate_keyword_col`→`_kw_migrate_targets`+`_apply_kw_migrate` ·
    `_index_row`→`_idx_name_cell`+`_idx_status`+`_idx_promo_cell`.
  - pipeline: `preflight_sync_check`→`_preflight_summary`+`_log_preflight` · `_discover_products`→`_discover_inventory`+`_pid_by_vid`+`_log_discover_summary` ·
    `_semi_track_product`→`_semi_prep_product`(가드/준비) + 루프만 본체.
- **게이트 구멍 수정**(`check_complexity.py`): 4파일은 MI C 허용하되 **D+ 괴물함수 0 유지가 규칙**(재유입 시 exit 1 차단). 건강 파일 기존 D+(7개)는 경고 유지.
- **죽은 삼항식 제거**: `detail_images.py:149` `best[key][1] if False else src` → `src`(오너 규칙 if False 우회 금지).
- **검증**: 게이트 7종 + `check_complexity`(exit 0) 초록. `radon cc -n D <4파일>` = **빈 결과**(D+ 재전멸). 행동 불변(핀 3종·시뮬·렌더검증 그대로 통과).

### 8-3. Tier B(모듈 분리·MI C→B) — ✅ pipeline 완료(B1~B5), ✅ workbook 완료(6c, 2026-10-10·D-017)

**✅ pipeline 완전 해소(2026-09-26)**: 원래 pipeline.py 2684줄 MI C(0.00) → **6모듈 전부 A/B**.
| 모듈 | 줄 | MI |
|---|---|---|
| pipeline.py(오케스트레이터·run_full·stage·reconcile) | 754 | **A (20.94)** |
| pipeline_sales.py(로그인·발견) | 430 | A (41.37) |
| pipeline_process.py(상품/옵션 처리·키워드결정) | 502 | A (27.28) |
| pipeline_ranks.py(③순위) | 837 | **B (14.93)** |
| pipeline_gsheet.py(구글시트·백업·복원) | 207 | A (58.89) |
| pipeline_paths.py(경로/단계 leaf) | 86 | A (73.02) |
- 커밋 `f90d913`(Tier A)·`7b08dc2`(B1·B2)·`f28e34f`(B3)·`d7c54f8`(B4·B5). 게이트 7종+복잡도 초록.
- 재배선 규칙(핵심): 이동 함수가 **내부 호출**하는 심볼은 **이동한 모듈**에서 monkeypatch. 이중 소속(warmup·WingBrowser·select_keywords_light·recommend_title)은 관련 모듈 모두 patch. run_full 이 호출하는 함수(_login_and_discover 등)는 P 재수출로 유효. 핀이 oracle.
- ⚠**라이브 검증 남음**: pipeline_sales(로그인·Akamai·수집)는 오프라인 핀 100% 미커버 → 사무실 ①판매수집 1회 라이브 확인 권고([[fix-from-real-evidence]]).

**🔄 workbook.py(현 2273줄·MI C) — mixin 분리 진행중**: 단일 클래스(OutputWorkbook, 129 메서드).
- **저위험**: tools 가 OutputWorkbook 을 블랙박스로만 사용(내부 monkeypatch 0 확인) → 재배선 불필요. 핀(pin_apply_style·verify_render)이 렌더 oracle.
- ✅ **6a(커밋)**: `workbook_common.py`(leaf·A 51.5) — 상수·헬퍼·dataclass·openpyxl 재노출(`__all__`). workbook.py `import *`.
- ✅ **6b(커밋 4b421a1)**: `workbook_render.py`(`_RenderMixin`·**A 23.2**: 팔레트 상수+마이그·regroup·`_v4_*`·apply_style·`_style_*`) + `workbook_index.py`(`_IndexMixin`·**A 37.3**: `_build_index`/`_index_row`/`_idx_*`/promo_effect/`_sync_marketing`). `class OutputWorkbook(_RenderMixin, _IndexMixin)`. 팔레트 상수(_FILL_*·_FN)는 _RenderMixin 에(self 참조). monkeypatch 재배선 0. 게이트 7종+복잡도 초록·행동 불변.
- **결과**: workbook 2460 → workbook.py 1501(C·KNOWN_BAD) + common(A 253) + render(A 541) + index(A 252). **복잡한 렌더/인덱스 로직 전부 A급 모듈로**·새 모듈 D+ 0.
- ⚠**workbook.py 코어(1501줄) 는 여전히 C** — 데이터모델(init·setter/getter·reconcile·merge·delete·reindex·dates)이라 **응집**. 추가 분해(meta mixin·index/date mixin으로 <900줄 B)는 **인위적·diminishing returns**로 판단해 **보류**(복잡도 게이트는 KNOWN_BAD 로 통과). 실제 rot 위험(복잡 렌더)은 해소됨. 소유자가 굳이 B 원하면 setter/getter 군을 별 mixin 으로(저위험) 추가 분리 가능.
- **B 도달엔 ~900줄 이하 필요**(radon 포화) → **3~4파일** 예상: `workbook_common.py`(leaf: 상수 _COL_*·라벨·시트명 + 헬퍼 _norm/_key/_parse_date/_vids_from_cell/_unmerge_all/_sty_* + dataclass _StyleCtx/_IdxStyle) ← 순환방지 · `workbook_render.py`(`_RenderMixin`: apply_style+_style_*+_idx_*+_build_index+_sync_marketing+_v4_*+_group/_regroup/_snapshot/_rewrite+promo_effect 클러스터+migration _migrate_keyword_col/_kw_migrate/_migrate_vids_to_meta/_clear_blank/_backfill_metric_rows) · `workbook.py`(`class OutputWorkbook(_RenderMixin)`: 데이터/인덱스/조회 메서드). 필요시 인덱스 mixin 추가.
- ⚠apply_style 은 가장 핀-집약 경로 → **핀 초록 유지하며 mixin 하나씩·작은 커밋**. 새 mixin 파일도 C면 게이트가 차단(pipeline_sales 처럼)하니 각 파일 <~900줄·B+ 로.
- ✅ **6c(2026-10-10·소유자 지시로 보류 해제·D-017, 커밋 4ce026f·7cf16cf·fc4d13e)**: 코어 1585줄(C 0.00)을 mixin 3개로 잘라 붙임(로직 무변경).
  | 모듈 | 줄 | MI | 내용 |
  |---|---|---|---|
  | `workbook.py`(`OutputWorkbook`) | 596 | **B (18.83)** | 생성·로드·재색인·계정·상품/키워드 블록·값 기록·목록/품질 요약 |
  | `workbook_meta.py`(`_MetaMixin`) | 511 | A (19.61) | 숨김 메타시트 상품 속성 38메서드(VID·pid·등록명·판매방식·판매상태·재고·노출명/블록명·제목 캐시·마케팅·판매중지) |
  | `workbook_dates.py`(`_DateMixin`) | 289 | A (38.32) | 날짜 칸·수집 이력 스탬프·날짜 지정 리셋·측정 주기 16메서드 |
  | `workbook_lifecycle.py`(`_LifecycleMixin`) | 225 | A (43.55) | 대장 대조(reconcile)·판매중지 동기화·계정 삭제/병합·블록 복사/삭제 7메서드 |
  - `class OutputWorkbook(_RenderMixin, _IndexMixin, _MetaMixin, _DateMixin, _LifecycleMixin)`. 외부 호출처 수정 0(외부는 `OutputWorkbook`·`_norm`·`_key`·`_unmerge_all`·상수만 import·내부 monkeypatch 0).
  - **행동 불변 증거**: 단계마다 ① `OutputWorkbook` 멤버 144개의 **바이트코드 지문**(co_code·상수·이름·인자)을 분리 전(7e119b4)과 대조 → 차이 0(MRO 로 다른 메서드가 잡히는 일 없음) ② 이동 메서드의 전역 참조(LOAD_GLOBAL)가 모듈에 전부 정의 → 미정의 0 ③ 게이트 16종·복잡도 초록.
  - 게이트: `check_complexity.KNOWN_BAD` 에서 **workbook.py 제외**(소유자 선택) → 앞으로 workbook.py 가 MI C 로 떨어지면 커밋 차단(음성 테스트: 옛 C 파일로 exit 1 확인). ⚠제외 후 workbook.py 의 D+ 괴물함수는 다른 건강 파일처럼 **경고**(차단은 MI C).

### (구) 8-3 계획 메모(참고)
- **왜 필요**: 함수 CC 를 낮춰도 pipeline·workbook·app_qt 는 **MI C(0.00) 포화** — 파일을 쪼개야 B↑.
- ✅ **B1 `pipeline_paths.py`**(leaf: 경로/단계 헬퍼·상수·_load_latest_wb) — 순환 import 방지 기반.
- ✅ **B2 `pipeline_gsheet.py`**(구글시트 연동·백업·복원 6함수·지연 import).
- ✅ **B3 `pipeline_ranks.py`**(③순위 ≈810줄: 측정·서킷브레이커·자동/반자동 검색·track_ranks_stage) — MI **B(14.93)**.
  핀/시뮬 monkeypatch 를 pipeline_ranks(PR)로 재배선(warmup·WingBrowser 는 이중 소속=양쪽 patch, _track_ranks_semi 는 PR).
- **결과·⚠MI 실측**: pipeline **2684→1628줄**이나 **여전히 MI C(0.00)** — radon MI 는 1628줄에서도 포화. pipeline_ranks 는 별 파일이라 B.
  → **pipeline.py 를 B 로 올리려면 sales 블록(≈720줄)까지 분리**해 ~900줄로 낮춰야 함. **이게 남은 핵심 판단**:
  sales(로그인·Akamai·발견·수집)는 **라이브 최critical 경로**라 순수 이동이어도 오프라인 핀이 100% 못 덮음(라이브 실측 필요).
  MI B 는 **미용 지표**이고 실제 회귀는 Tier A(게이트)로 이미 차단됨 → **sales 분리는 실익 대비 위험 큼**(별 세션·핀 먼저 신중히 권고).
- **남은 후보**(하려면 파일 하나씩·핀 먼저·매 추출 게이트 초록):
  - `pipeline_sales.py`: `_login_and_discover`/`_ensure_login`/`_fresh_login`/`_discover_products`/`_process_account`/`_process_option` 계열.
    ⚠재배선: `_login_and_discover`(P 재수출·run_full 이 호출)·WingBrowser(로그인=sales 로 이동 시 pin 의 P.WingBrowser→PS 재배선 필요·이중 소속).
  - `workbook.py`(2460·MI C): 렌더(`apply_style`/`_style_*`/`_idx_*`)·인덱스/날짜(`_reindex*`/날짜정규화) 분리. ⚠openpyxl 상태 결합·pin_apply_style/verify_render 재배선.
  - ⚠**테스트 가로채기 재배선 위험**(핀/시뮬이 `모듈.X` 를 monkeypatch) — 이동한 함수가 내부에서 호출하는 심볼은 **이동한 모듈**에서 patch. 이중 소속(warmup·WingBrowser 류)은 양쪽 patch. 핀이 oracle(틀리면 게이트 red).

## 7. 현재 상태 / 맥락
- 직전 세션에서 폴더/경로 재설계·복원 버그2·config.json 완료(커밋 `dbcb11f`). 배포본 빌드됨(`dist/쿠팡애널리틱스_배포.zip`, 폴더 `coupang-analytics`, 씨앗 마스터 포함). ⚠라이브 배포·오염 마스터 정리 미완(별건).
- 관련 메모리: [[handoff-code-health]] [[fix-from-real-evidence]] [[commit-with-design-and-memory]] [[recommend-new-session-when-degraded]] [[exe-packaging-deploy]].

## 옛 CLAUDE.md '코드 건강 규칙'(52~71줄) 원문 (2026-12-13 R271 이동 · D-459 · 원문 그대로 · 대조표 = `docs/decisions/rules-restructure-2026-12-13/claudemd-slim.md`)
> 세션 주입 요약 = `docs/START.md` 3절(`build_start.py`). 아래 줄의 '위 문서'·'이 파일' = 옛 CLAUDE.md 기준.
### 코드 건강 규칙 (회귀 방지 — 2026-09-22, SSOT=`designs/CODE_HEALTH_PLAN.md`)
> 배경: 잦은 수정으로 4파일(`pipeline.py`·`workbook.py`·`app_qt.py`·`app.py`)이 비대·괴물함수화되고
> "과거 정상→오류" 회귀가 반복됨. 이를 막는 게이트를 뒀다. **아래는 매 작업에서 지킨다.**
> ✅ **정비 완료(2026-09-22)**: 4파일의 **D/E/F 괴물함수 전멸(전부 C 이하·헬퍼 분해·행동 불변)**, 핀 3종
> 신설(pin_login_ranks·pin_apply_style·pin_run_plan). 남은=**모듈 분리로 MI C→B**(대형파일 포화·별도 단계)·**라이브 검증**. 상세=`designs/CODE_HEALTH_PLAN.md`.
- **커밋/푸시 전 게이트 통과 필수**: `python tools/run_checks.py`(전체·오프라인·결정적 — 목록=`run_checks.CHECKS`, 개수는 실행 요약에 표시)가 초록이어야 함.
  git 훅이 자동 검사(pre-commit=`--quick`[`CHECKS` 의 quick=True 전부], pre-push=전체+`check_complexity.py`). 검사는 게이트 하나 안에서 동시 3개(`-j 1`=하나씩)·낮은 우선순위이고, **게이트 자체는 PC 전체에서 한 번에 1개**(다른 게이트가 돌면 끝날 때까지 기다림 D-377),
  **같은 내용이 이미 통과했으면 훅은 다시 안 돌림**(통과 기록 `tools/check_stamp.py` — 내용이 다르면 그대로 검사, D-180).
  구성 = 시뮬레이션·핀4(로그인발견/apply_style/실행모드+단계조립/L1계약)·구글시트오프라인·정밀렌더검증·셀독계정상품이력관리원장·소싱 원장(업무일지·계약·채권자·CS 원장 4종은 HQ 로 이전·R0 삭제 D-037)·정산2·오프라인실증.
  **새 PC/클론 후 `python tools/install_hooks.py` 1회**. 응급 우회(`--no-verify`)는 **상시 금지**(회귀 유입).
- **테스트에서 실 API 금지**: 검증 3종은 로그인·OpenAI·네이버 **호출 없이** 돈다. `verify_offline`의 [6]
  키워드 선정도 **기본은 결정적 모킹**(경계만 페이크). 실 API 실증이 필요하면 `VERIFY_REAL_API=1`로 옵트인.
- **새 함수 CC ≤ 15 지향 · 파일 ≤ ~600줄 지향**: `check_complexity.py`가 4파일 밖에서 새 D+(CC≥21)
  괴물함수를 경고하고, 건강하던 파일이 MI **C로 떨어지면 차단**(exit 1). 건강(A/B) 파일은 그대로 유지.
- **A등급(건강) 파일은 건드리지 말 것**: 불필요 변경=새 회귀. 4개 썩은 파일 수정 시 **핀 테스트 먼저**
  (그 행동을 `simulate_pipeline`/`verify_offline`이 덮는지 확인, 얇으면 시나리오 추가 후 분해).
- **되돌림/정책 변경은 실측 근거 메모 필수**(플립플롭 방지, [[fix-from-real-evidence]]). 판매상태 소스·키워드
  로직처럼 왕복(A→B→A)한 이력이 있음 — 근거 없는 되돌림 금지.
- **분해는 행동 불변**(로직 바꾸지 말고 위치만): 정책·엣지케이스(로그인 판정·Akamai·날짜라벨·옵션분리·매칭
  게이트) 보존. 매 추출 후 게이트 초록 유지, 커밋은 작게·자주.
