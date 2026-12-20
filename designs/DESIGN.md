# coupang-analytics 설계서 (SSOT)

> 구조 설명 문서. 규칙·정책은 현행판 `docs/CURRENT_RULES.md`와 원장 `docs/DECISIONS.md`가 우선한다(이 문서에는 폐기된 규칙이 남아 있음).
> §8 미확정 항목은 실제 페이지 1회 분석 후 확정한다.

## 0-0000000000. 최신 반영 요약 (2026-10-02 — 노출순위 프록시 라이브 해결)

- **노출순위(③) 프록시 라이브 실측·채택**: 사무실 IP는 ③순위가 Akamai 차단되므로 **순위 검색만** 프록시 뒤로(⛔로그인·수집은 사무실 IP 유지=2차인증 통과·위탁계정 안전). 실측 결론:
  - **DataImpulse 한국 주거용(회전 sticky) = 채택.** 게이트웨이 `74.81.81.81:10000`·아이디 `..._cr.kr`(한국). 실제 한국 ISP IP(LG DACOM·교육망)로 egress, **하드차단 0·3회 연속 발견율 100%**(12/12). 스티키 IP가 몇 분마다 회전 → 한 IP 번아웃 전에 바뀜.
  - **Decodo 전용 ISP(고정 IP) = 탈락(번아웃).** 서울 KR IP가 처음엔 통과(5/5)해도 **≈7검색 뒤 영구 차단**(1시간 뒤에도 Access Denied). 고정 IP는 자동검색 누적 시 플래그됨.
  - **차단 원인 = 순수 IP 평판**(코드 아님). browser.py CDP Fetch 인증 경로를 의심했으나 같은 코드로 DataImpulse 100% 통과 → **코드 무결·수정 불필요**.
- **운용 세팅**: URL=`proxies.txt`(gitignore·평문 자격증명 금지)·토글=`config.json proxy/enabled=true`·인증=`proxy/allow_auth=true`. fail-closed(ON+유효프록시없음=순위만 스킵·직접연결 우회 금지). **아키텍처=사무실 PC 1대로 ①②(무프록시)+③(프록시)**·집 IP/홈 프록시 불필요.
- **egress 재회전 + 차단 egress IP 목록(2026-10-02 구현)**: 순위 검색 중 차단 감지 시 30분 쿨다운 전에 **새 egress 로 먼저 회전**(`RANK_PROXY_ROTATE_MAX`회), 회전 소진 시에만 기존 쿨다운→당일중단. **차단당한 실제 egress IP**(브라우저 IP에코로 판정)를 `rank_blocked_ips.json`(gitignore·72h TTL)에 기록 → (재)기동마다 egress 가 차단이력이면 **선제 skip 하고 다른 IP 요청**. 3경로(자동·반자동 stage·전체실행 site3) 전부 적용. `drive_rank`(수명·회전)·`proxy_blocklist`(차단목록·에코)·`pick_rank_proxy`(회전선택). proxies.txt 는 **sessid 여러 줄 = 서로 다른 고정 sticky IP 풀**(DataImpulse `;sessid.sNN`). 플래그/프록시 OFF면 기존 단일 open 과 동일. SSOT=메모 [[proxy-rotation-design-261002]].
- **이미지 OFF 실험(트래픽 절감)**: `config.json rank/block_images`=순위 브라우저 이미지 로드 끔(`--blink-settings=imagesEnabled=false`·기본 OFF=이미지 켬). **라이브 판정 불가**(egress 평판이 수분 단위 변동으로 이미지 변수 분리 불가·깨끗IP가 이미지ON인데도 차단). 이미지≈SERP **60%**=절감 잠재력. **기본 OFF 유지**('이미지끄기=봇신호' 추정 반증 못함)·밤샘 규모 N일 ON vs OFF로만 재검증.
- **IP 정책은 맥락별 반대**(혼동 금지): 로그인/수집=고정 IP(신뢰·2차인증), 순위(비로그인)=sticky 회전 여러 개(볼륨 번아웃 회피). SSOT=메모 [[proxy-ip-policy-by-context]].
- **남은 일**: 첫 밤샘 271개 규모 1회 검증(회전 실효+이미지 ON/OFF)·DataImpulse GB 요금 확인·운용 PC 재배포(proxies.txt sessid 여러 줄+config.json). SSOT=메모 [[proxy-live-test-261002]]·[[proxy-integration-off-261001]]·[[proxy-rotation-design-261002]]·CLAUDE.md §제약 🔌.

## 0-000000000. 최신 반영 요약 (2026-09-29 — 매칭 5원인 해소·AI 의미 매칭·회사보유재고·정산 2단계)
> 소유자 output(10) 미매칭(상품 일부만 처리=vid없음→판매정보·재고·판매상태·로켓그로스·상품링크 공란) 분석·수정 요청. 게이트 9종+복잡도 초록·⚠라이브·운용PC 재배포 남음. 메모 `analysis-unmatched-blank-products-260929`·`handoff-session-260929`.
- **대장↔쿠팡 매칭 해소 사다리(`product_match._assign`·소유자 지침)**: ① 괄호 노출제목 정확일치 → ② **본문명 우선**(대장 본문에 정체성 토큰 있으면 본문으로·괄호=색상/옵션/메모는 무시·본문이 코드뿐이면 괄호 폴백) → 핵심어 재현율·마진 → **동점 타이브레이커**(`_tiebreak`): ⓐ판매중지(SUSPENDED) 제외 후 live 유일→확정(재등록 죽은 리스팅 배제) ⓑ규격토큰(`_SPEC`=숫자시작)·**모델코드**(`_CODE_TAIL`=ST6645·BG001 등 문자시작)로 유일→확정 ⓒ **같은 이름 별도 상품**(같은 등록명·다른 vid/가격, 둘 다 판매중)=옵션 여러 개인 한 Product로 **병합**(`_merge_same_name`)→호출부 옵션 분리가 별도 블록 '등록명 (itemName)' 생성 → **③ AI 의미(문맥) 매칭 폴백**(남은 미매칭에만·아래). 실데이터: 차량용청소기 ST6645·전동물총 TTGW03·보냉백 BG001/002·무드등 CT0229·구강세정기 b31·신형타프(블랙/베이지)·문어발선풍기·트렁크정리함 YG0204·기저귀가방 CL01(2블록) 매칭. `_assign` CC 62→46(`_tiebreak`19·`_merge_same_name`7 추출·행동 불변).
- **AI 의미 매칭 폴백(원인③·소유자 "문맥으로 매칭")**: 토큰 안 겹쳐도 같은 상품('목견인기'↔'의료용 경추 거북목 교정기 견인기')을 정밀+roster 매칭 후 **남은 미매칭에만** AI(OpenAI)로 매칭. `product_match.augment_ai`(주입식 matcher)+`kw_ai.match_products`(보수적 프롬프트·같은 상품 확신만·**확신 없으면 공란**=오매칭 방지[소유자 확정]·실패=빈 dict+로그 비치명)+`pipeline_sales._augment_ai_match`(`_login_and_discover(ai_key=ctx.ai_key)`·ai_key 있을 때만·계정당 미매칭 0~3개). 게이트=페이크 AI로 결정적(**실 API 미호출**·verify_offline[11]). ⚠상품조회에 아예 없는 것(발견0)은 AI로도 불가→대장명 정정.
- **발견 Product.sale_status 신설**(쿠팡 productStatus, `products_from_vendor_inventory`가 `sale_status_of`로 채움) — 중복 리스팅 중 판매중지 제외용. `products_from_vendor_inventory`가 단일옵션도 **itemName 라벨 보존**(다중옵션일 때만 블록명에 쓰여 기존 단일 블록명 불변·병합 시 별도 블록 구분에 사용).
- **회사보유재고(판매자배송 자체 재고, 소유자 신규 기능)**: 재고현황 구글시트(늘 첫 탭·링크 gid 안 씀 D-183)→관리대장 AB '회사보유재고' 열(그로스 재고 왼쪽) 역기록. 표기 '창고 , 수량개'(다창고 ' / ' 연결·같은 창고 합산·'-'=0·음수 경고)·동일상품명(공백/대소문자 무시)·미매칭 보존·값 변화 없으면 미쓰기·실패=예외(폴백 없음). `company_stock.run_company_stock`(UI 버튼·야간 공용)·`pipeline_gsheet.push_company_stock`(무인·전체실행 끝 그로스 역기록 **바로 다음**·비치명 no-op 래퍼)·설정키 `stock/url`. 담당 D8(백엔드)+통합(배선)+H_ui(UI 카드·app_qt 호출부). 핀 R21·L1 계약(§6-b). 원장 열 추가는 보류(소유자 미요청). **매칭 개정(D-072·2026-10-16)**: 상품명 일치 → 괄호 앞/안 이름·재고현황 색상별 줄(대장 괄호 색상과 같은 줄, 없으면 전부 '(색상) 창고 , 수량개'로) → 모델번호(숫자 앞 0 무시·대장 이름, 없으면 ① 매칭 쿠팡 상품명·재고현황에 그 번호 상품이 하나일 때만) → AI(같은 모델·용량만, 번호 한 글자 달라도 다름). AI 결과 `output/_회사재고매칭.json`(계정목록 표기는 저장 결과만 사용). `company_stock_match`·핀 R21b. 실측 미매칭 40→17(남은 17 = 재고현황에 없음).
- **정산 2단계(셀독등록원장 앱 연계) 완료**: 백엔드(D8·registry 4함수+동시쓰기잠금+`try_login_once`)+UI(H_ui·2-1 원장카드/트리거·2-3 이전비번 1회·2-4 입력소스 '원장'+실패 시 대장 폴백) 전부 master 병합. SSOT=`designs/LEDGER_REGISTRY.md §10-1`.
- **검증**: 게이트 9종+`check_complexity`(exit 0)·verify_offline[11] 매칭 5케이스+AI 폴백·시뮬 14·정밀렌더. ⚠**라이브(사무실)·운용PC 재배포 남음**(로그인·수집·실제 시트 쓰기·AI 매칭 실측).

## 0-00000000. 최신 반영 요약 (2026-09-26 — 결과파일 이미지 9이슈 정밀분석+조치)
> 소유자 결과 구글시트 5이미지+9이슈 전수조사 요청. 게이트 7종+복잡도 초록·⚠라이브·재배포 남음. 메모 `handoff-9issues-images-260926`.
- **상품군 그룹키 = 블록명 base**(`workbook._group_key`, 옵션 접미 `" (라벨)"` 제거+공백정규화): 등록상품명 드리프트(레몬버베나 "…정"↔"…정 60정"·식기건조대 twin ''↔세트)로 같은 상품군이 다른색·분산되던 것 해소 → `_regroup_sheet_blocks`·`_style_sheet` 그룹핑을 등록상품명 대신 블록명 base 로(기본+옵션 자동 인접·동색). [항목7/8/9]
- **판매가·판매상태 지표행 자가치유**(`_backfill_metric_rows`·apply_style): 2026-09-24 신설 이전 옛 블록(대장서 빠진 판매중지·미로그인=파이프라인 미방문)에 두 행이 없던(실측 13블록) 것을 저장마다 없는 행만 삽입 보정(재고<판매가<판매상태·재고는 KINDS_WITH_INVENTORY만). [항목4/6]
- **빈 키워드행 낡은순위 삭제**(`_clear_blank_keyword_ranks`): 이름 공란 M_RANK 행에 남은 옛 '50위'(실측 43행)="키워드 없는데 순위 표기"를 저장마다 일자칸 삭제(이름 있는 행 불변). [항목5]
- **비고 소헤더 = 관리대장 판매상태**(⛔판매중지>🔴체험단중>판매중, 옛 '비고' 라벨 폐지). ⚠`has_keyword_section` 소헤더 판정을 G('비고')+A('키워드')→**A('키워드')만**(항목3 G 용도전환 대응·`_find_kw_head`와 일관). [항목3]
- **체험단 시작일 7일 배경(D-121·2026-10-27)**: 상품 블록의 일자 칸을 **체험단 시작일 = 가장 진하게(FFC000) → 날마다 흰색 쪽으로 옅게 → 8일째부터 배경 없음**(날짜 머리줄·지표·키워드 줄 같은 칸). 시작일 = 직원 입력(_마케팅 3열) 우선·없으면 관리대장 '체험단' 시트 '체험단시작일' 칸(_마케팅 6열·D-086·D-122 — 요청일 아님·빈 칸 제외). `workbook_render._promo_fills`. 옛 '마케팅 기간(시작~종료) 연주황 FCE4D6'·'시작일~+1개월 노출순위 배경'은 폐지.
- **상품명 하이퍼링크 = productId(노출상품ID) 기반 정규 URL**(`/vp/products/{productId}?vendorItemId={vid}`). ⛔vid-only URL(`/0?vid`) 폐기(실측 서버오류·2026-09-27). productId 는 상품조회엔 없고(0/20) **`vendor-inventory-items-with-vendorItems` GET(전 상품)∪재고∪판매분석**으로 확보(2026-09-28 라이브 실증·아래 링크 항목 참조) → 순수 판매자배송·무판매까지 정상 링크. pid 없으면 노출명 검색 폴백.
- **상품명 아닌 대장 행 파싱 제외**(`input_list._is_real_product_name`·`_parse_grid`): 자리표시('--'·기호/공백만)는 추적 상품으로 만들지 않음(블록·시트·계정목록 생성 제외·ledger_products 미포함→기존 잔재 reconcile 삭제). [항목5 후속·소유자 2026-09-26]
- **검증**: 게이트 7종+`check_complexity`(exit 0). 핀 pin_apply_style[S1·S9]·verify_offline[14·15]·verify_render_precision[항목2 링크·상품군색]·페이크(pin_login_ranks·simulate·verify_render) 4튜플화.

## 0-0000000. 최신 반영 요약 (2026-09-20 후속2 — 키워드 = 구글시트 셀 값 기준·상한 10)

> 소유자 확정(2026-09-20): **결과 구글시트에 채워진 키워드 셀 값이 곧 추적 대상.** 변경여부 판단·이력 보존 없이
> 시트 값 그대로 사용. (앞서 검토한 '중단+이력보존' 방식은 **폐기** — 소유자가 이력 보존 불필요로 확정.)
> - **동기화(추가+하드삭제)**: 실행 시작 시 `gsheet_stats.merge_staff_keywords`가 구글시트 키워드 영역을 읽어
>   워크북을 맞춘다. ①시트에 있고 워크북에 없음 → **추가**(상품당 상한 `KW_MAX_TRACK=10`·가변) ②워크북엔 있는데
>   시트에서 사라짐 → **행을 비운다**(`workbook.clear_keyword_row`: 이름·검색량·**과거 순위값까지 삭제**·이력 보존 안 함).
> - **키워드 있으면 시트 값 그대로 동결(AI 톱업 없음)**: 4개 중 2개만 있으면 **2개만** 작업, 빈 칸은 공란 유지.
>   `select_keywords_stage`가 `existing and not grow`면 그대로 사용(스킵), **키워드 0개(새 상품)만 AI 첫 선정**(KW_TRACK_N=4),
>   `grow`(발굴 추가 옵션)일 때만 상한 내 신규 발굴. 검색량은 공란만 네이버로 채움(`_fill_frozen_search_volumes`).
> - **안전장치**: 그 상품 시트에서 키워드가 **하나도 안 읽히면**(파싱 실패·빈 영역) 그 상품은 건드리지 않음(오판 전체삭제 방지).
>   정상 미러(시트=마스터)면 동기화 no-op. ⭐실측: 실제 시트에 담당자 편집 2건 대기(휴라엘 거북목교정기·캠핑타프) → 다음 실행이 반영(옛 키워드·이력 삭제, 새 키워드로 시작).
> - **로컬 마스터는 계속 SSOT**(이력·숨김메타 보존). 구글시트 통째 마스터 교체는 안 함 — 그러면 숨김 메타(마케팅·등록명·판매상태)가 매 실행 유실됨.
>   관리대장(계정·상품·마케팅)은 매 실행 로드, 결과시트 키워드는 위 동기화로 반영, VID는 상품조회. 마스터 없으면 fix ③이 구글시트에서 복원.
> 검증: verify_offline·simulate·verify_gsheet + 키워드 표적(삭제=하드삭제·재로드영구삭제·추가·상한10·no-op·안전장치·교체).
> - **작업 전 자동 백업(2026-09-20 소유자 요구)**: 모든 작업 시작 시 `pipeline.backup_sources`가 **로컬 통계 마스터 +
>   결과 구글시트 + 관리대장 구글시트**를 타임스탬프 로컬 xlsx 로 `output/백업/` 에 저장(실패는 로그·비치명). UI 진입점
>   전부에서 호출(app_qt do_run_full·start_auto·start_resume·do_keywords·do_track_ranks / app.py do_run_full).
> - **정밀 시뮬 stale 수정**: `tools/simulate_stages.py._rows`가 4행 유지용 **빈 순위행 패딩(2026-09-15)**을 키워드로
>   오인하던 것 수정(이름 공란 제외) → 통과 18/0. (production 코드 아님, 검증 도구 정확화.)
> - **무설정 배포(2026-09-20 소유자 요구)**: build.bat 이 이 PC 설정을 exe `--export-settings`로 `_설정값.json`(평문)에 담고
>   폴더를 `쿠팡애널리틱스_배포.zip`으로 압축 → 새 PC=zip 풀고 `설치.bat` 하나. install.ps1 이 exe `--import-settings`로
>   구글시트 링크·입력소스 + 네이버/OpenAI/구글SA 키를 그 PC용 DPAPI 재암호화 저장 + 평문 파일 자동 삭제(설정 탭 재입력 불필요).
>   구현=`app_qt._export_settings`/`_import_settings`. ⚠_설정값.json·zip 은 키 평문 → 외부 공유 금지·설치 후 삭제(.gitignore 차단). 상세 [[exe-packaging-deploy]].
> - **폴더/경로 = 개발·운용 동일·평평한 한 폴더, output·data·config=삭제 금지(2026-09-21 소유자 확정)**: 예전엔 배포 폴더 위치/이름이 노트북과 달라 재배포 시 상태를 못 찾아 ①구글시트 복원(오염·중복)·②cold 프로필(차단) 유발(2026-09-20 18:00 `C:\쿠팡애널리틱스` 실측). 해결=**노트북 repo 와 동일한 평평한 한 폴더**(코드+`output/`+`data/`+`config.json`)·**폴더명도 동일(`coupang-analytics`)**·상대경로. `apppaths.data_root()`=base_dir(앱 폴더·env `COUPANG_DATA_ROOT` override)·`output_dir/data_dir/config_path`·`set_workdir` chdir. 설정은 `appconfig`(config.json, 비밀 아님만·키는 credstore)·시작 시 `_sync_config_and_registry`(config.json↔레지스트리, 파일 권위)·`app.py._shared_setting`도 config.json 우선. **업데이트=새 zip 의 `coupang-analytics\` 를 같은 자리에 덮어쓰기**(output·data·config.json 은 zip 에 없어 보존=삭제 금지). build.bat `_씨앗\`에 노트북 통계 마스터 동봉 → install.ps1 **첫 설치 때만** output 으로 복사(업데이트는 기존 보존). spec COLLECT 폴더명=`coupang-analytics`(exe=쿠팡애널리틱스.exe). ⚠순위 프로필(data\chrome-pipeline)은 캐시 포함 수백MB·신뢰쿠키(_abck) 교차이전이 device/IP 바운드라 제한적 → zip 미동봉(운용 PC는 자기 data[휴지통 복원] 사용·야간 실행으로 자동 warm). 이로써 §0-000000 ③(마스터 없으면 구글시트 복원)은 **정상 폴더에선 안 도는 안전망**으로 격하(복원 시엔 인덱스 탭 `계정목록` 제거·잔재 정리 방어 추가). 상세 [[exe-packaging-deploy]].

## 0-000000. 최신 반영 요약 (2026-09-20 후속 — 옵션 분리 위 5건: 계정목록 상품별·검색량 채움·마스터 복원·서식 그룹화·용어)

> VID 출처 변경(옵션 분리) 위에 얹는 후속 5건. 오프라인 검증(verify_offline·simulate·verify_gsheet + 표적 테스트) 통과.
> - **① 계정목록 = 상품별 1줄(대표 옵션만):** 옵션 분리로 블록이 늘어도 계정목록(구글시트 `계정목록`·엑셀 `계정 목록`)은 **상품별 1줄**만 싣는다(소유자 확정 2026-09-20). `workbook._is_secondary_option`(키워드 소헤더 없음=`has_keyword_section` False **AND** 이름이 '등록명 (옵션라벨)')이 다중옵션 2차 블록을 판정 → `_product_rows`가 제외(대표=첫 옵션·단일옵션만 남김). 통계 시트 자체는 옵션별 유지(목록만 상품별). `roster_from_workbook`도 이 필터된 로스터를 쓰므로 구글시트도 상품별.
> - **② 동결 키워드 검색량 채움(네이버만·AI 불필요):** 키워드가 있으면 생성은 동결하되 **검색량 칸이 공란**인 것(직원이 결과 시트에 직접 넣은 키워드 등)만 네이버 검색광고 API로 채운다. `workbook.keyword_search`(F열 읽기 getter)·`pipeline._fill_frozen_search_volumes`(공란만 `related_keywords_multi`로 조회·공백/대소문자 무시 매칭·못 찾으면 공란 유지). `run_full` 동결 분기 + `select_keywords_stage`(②) 둘 다 배선.
> - **③ 마스터 없으면 구글시트에서 복원:** 다른 PC·재설치로 마스터(`_통계.xlsx`)가 없으면 '첫 실행' 오판→과거 날짜 컬럼 유실 → 결과 구글시트가 있으면 **서비스계정(Sheets API)으로 저장 타입 그대로(UNFORMATTED) 읽어** 통째로 복원해 이어쓴다(E2 2026-10-10: 옛 공개 export `download_xlsx`는 SA 공유 시트라 401 → 삭제·게이트 verify_gsheet[17]). `pipeline.restore_master_from_gsheet`(성공=이어쓰기·실패=사유 로그 후 첫 실행, fallback 금지). UI(app_qt `do_run_full`·`start_auto`, app.py `do_run_full`)가 `master_exists()` 판정 **전에** 호출(그래야 carry=True). ⚠구글시트는 가시 시트만 미러라 숨김 메타(_상품ID/_마케팅 등)는 없다 → 값(시계열) 복원·메타는 다음 ①판매수집이 재구성.
> - **④ 변형(옵션) 상품 서식 그룹화:** 옵션 분리로 한 상품이 블록 여러 개 → `apply_style`의 블록 경계선을 **같은 등록상품명(변형) 그룹은 그룹 바깥만 굵은 선·그룹 내 변형 사이는 얇은 선**으로. `edge()`에 선 스타일 인자 추가, 헤더 루프 앞에 `regs`(블록별 등록상품명) 선계산 → `group_start`/`group_end`로 thick/thin 선택(옵션 블록은 생성 순서상 인접=연속 같은 등록명이 한 그룹). 멱등·구글시트 미러링 자동 반영.
> - **⑤ 실행모드 용어 개선:** "오늘 처음(다시) 하기"→**"오늘 것만 다시 수집"**, "전체 새로 시작"→**"통계 전체 초기화(백업 후)"**(app_qt·app.py 라디오/체크박스·확인문구). 첫 실행 로그에 마스터 없음·구글시트 복원 불가 명시(③ 연계).
>
> SSOT 메모=[[pending-code-fixes-next-session]]→구현 완료. ⚠라이브(실제 마스터·구글시트 복원) 1회 확인 남음.

## 0-00000. 최신 반영 요약 (2026-09-20 — VID 출처 변경 3~7단계 구현 완료·오프라인 검증 통과·라이브 확인 남음)

> ✅ **1~7단계 코드 구현 완료·오프라인 검증 3종 통과(simulate·verify_offline[12]·verify_gsheet). ⚠라이브(로그인·실제 마스터) 확인은 사무실 세션 필요.** 진행 상황:
> - ✅ **1단계(collector)**: `fetch_vendor_inventory`(same-origin fetch + x-xsrf-token, page 1→N) + `VendorInventoryListing`/`VendorInventoryOption` + `_parse_vendor_inventory`(valid=INVALID 포함).
> - ✅ **2단계(매칭)**: `products_from_vendor_inventory`(**업번들(자동번들) 옵션 제외**[소유자 2026-09-24·`upbundlingInfo.upBundling`=별도 입고 없이 원상품 재고 공유하는 가상옵션이라 실입고 아님]·둘다=RFM만·kind '둘다' 보존·그룹키 `vendorInventoryId`) → 정밀매칭 `scope_to_ledger`/`augment_unmatched` 재사용.
> - ✅ **3단계(vid 출처 반전)**: vid 출처=헤더 이름칸 'VID :' 꼬리. 인메모리 `_block_vids`(`_reindex`가 이름칸 파싱으로 채움)·`product_vids`=이름칸 읽기·`set_product_vids`=이름칸 즉시 렌더·숨김 `_상품ID` vid 3열 폐지(무손실 이관: 기존 마스터 이름칸에 이미 'VID :' 있음).
> - ✅ **4단계(옵션 분리 블록)**: `ensure_product_block(..., rank_rows=, registered=)` — 다중옵션 2차 블록은 순위행 없음(판매정보만). `has_keyword_section`(2차 판정)·`pad_keyword_rows`/②가 2차 건너뜀.
> - ✅ **5단계(소스 조인·set_display_name 중단)**: `_fill_product_metrics`=옵션(블록) vid별 지표(노출/판매/방문=vi-detail·재고=RFM). ③ 매칭=`sibling_vids`(같은 등록상품명 옵션 vid 합집합, 아이템위너 놓침 방지). set_display_name(노출명 교체) **중단**(블록명=등록상품명+옵션라벨 고정).
> - ✅ **6단계(pipeline 배선·옵션 루프·마이그레이션)**: `_login_and_discover`가 `fetch_vendor_inventory`를 vid 출처로(폴백=판매분석 발견). `_process_account`가 상품→옵션 블록 분해(대표=첫 옵션·키워드+순위 / 2차=지표만). **마이그레이션(소유자 2026-09-20: vid=상품당 1개)**: ①**같은 vid**=같은 상품 → 기존 블록 승계+이름을 등록상품명으로 정규화(`resolve_block_name`+`set_display_name`) ②**등록상품명은 같은데 vid가 다른**(교집합 없는) 옛 블록 = 정체성 변경 → **이전 데이터 삭제하고 새로 시작**(`blocks_with_registered_name`+`delete_product_block`, 잘못된 이력 승계 방지). 첫 적용 때 vid 출처 변경으로 값이 달라진 경우가 여기 해당.
> - ✅ **7단계(판매상태 productStatus화)·라이브 다계정 검증 완료(2026-09-20)**: 상품조회 `productStatus` 가 **화면의 판매/승인상태와 일치하는 신뢰 소스**(전 상품·판매자배송 포함). 실제 enum: **ON_SALE=판매중·PARTIAL_ON_SALE=부분판매중·SUSPENDED=판매중지·DRAFT=임시저장·REJECTED=승인반려**(nicoable ON_SALE4/PARTIAL1/SUSPENDED2·sg0141n ON_SALE6/PARTIAL3/SUSPENDED4로 정상 변동 확인). `sale_status_of`(ON_SALE→판매중·PARTIAL→부분판매중·그외→판매중지)·`sale_status_by_vid`→`_login_and_discover` 판매상태 소스(상품조회 실패 시 RFM 폴백)·`apply_sale_status`(문자열/bool). ⚠계정 전체 SUSPENDED 가능(wellbing1107='신규 등록 불가' 제한계정 — 필드 정상). **판매자배송 판매상태 커버**(§2.3 옛 한계 해소). ※처음 wellbing1107 만 보고 되돌렸다가(51c042b) 다계정 검증으로 재적용(871706a).
> - ✅ **8단계(검증)**: `verify_offline[12]`(옵션 분리·vid 이름칸 왕복·숨김3열 폐지·마이그레이션)·`simulate[11]`(다중옵션 end-to-end)·`simulate[9]`(노출명 교체 중단) 통과.
> - **블록 이름 = 쿠팡 등록상품명 + 옵션라벨**(다중옵션만·단일옵션=등록상품명). **기존 다중옵션 전환 = 대표(첫) 옵션이 과거 합산 이력 승계**(소유자 2026-09-20 확정). vid 출처=(A) 이름칸.
>
> SSOT 메모=[[feature-vid-source-from-product-list]]. ⚠라이브 검증(사무실)에서 실제 API 응답 필드·마이그레이션 실동작 최종 확인 필요.

- **VID 최초 출처 변경(핵심 요구, 소유자 2026-09-19):** vid를 판매분석(`vi-detail-search`, **당일 판매활동 상품만** 잡힘 → 판매 0 상품 vid 누락→재고 공란·오매칭의 근본원인)이 아니라 **상품조회/수정(`vendor-inventory/search`, 전 상품·전 옵션 나열)** 에서 **등록상품명 매칭으로 확보**한다. 이후 vid를 정체성 앵커로 고정.
- **⭐API 스펙(2026-09-20 소유자 실캡처, 사무실PC DevTools):** 구현 자료 전부 확보·추가 캡처 불필요.
  - 엔드포인트 `POST https://wing.coupang.com/tenants/seller-web/v2/vendor-inventory/search`, `Content-Type: application/json`, 세션 쿠키 + x-xsrf-token(=`vi-detail-search`와 동일 패턴).
  - 요청 본문(JSON): `{searchKeywordType:"ALL", searchKeywords:"", salesMethod:"ALL", productStatus:["ALL"], exposureStatus:"ALL", exposureStatuses:[], displayDeletedProduct:false, displayCategoryCodes:[], saleEndDateSearchType:"ALL", shippingFeeSearchType:"ALL", shippingMethod:"ALL", stockSearchType:"ALL", bundledShippingSearchType:"ALL", upBundleSearchOption:"ALL", qualityEnhanceTypes:[], coupangAttributeOptimized:false, listingStartTime:null, listingEndTime:null, sortMethod:"SORT_BY_ITEM_LEVEL_UNIT_SOLD", locale:"ko_KR", countPerPage:50, page:1}`. ⚠전량 수집 핵심=`exposureStatus:"ALL"`(NON_ITEM_WINNER면 아이템위너 누락)·`salesMethod:"ALL"`·`productStatus:["ALL"]`·`displayDeletedProduct:false`.
  - 페이지네이션: `page` 1→N, 응답 `pagination.totalPages`까지 반복(countPerPage=50).
  - 응답 봉투 `{success:true, data:{productList:[…], pagination:{page,countPerPage,totalCount,totalPages}}, message}`.
  - 리스팅(`productList[]`): `productName`=등록상품명(대장 매칭키)·`vendorInventoryId`=등록상품ID(내부)=옵션 그룹핑키·`registrationType`(NORMAL=판매자배송/RFM=로켓그로스)·`productStatus`(ON_SALE/PARTIAL_ON_SALE/판매중지)=판매상태(전상품·NORMAL포함)·`status`·`representativeImage`·`itemUnitSoldAgg`.
  - 옵션(`vendorInventoryItems[]`): `vendorItemId`=vid(정체성)·`itemName`=옵션명(라벨)·`registrationType`=둘다판별(RFM만)·`valid`(VALID/INVALID)·`status`·`salePrice`·`stockQuantity`(**안 씀**).
  - ⚠ **노출상품ID(productId)는 응답에 없음** → 그룹핑은 `vendorInventoryId`로. 순위는 검색결과서 vid 매칭이라 productId 불요.
- **재고는 이 소스에서 제외(소유자 2026-09-20):** 상품조회/수정 화면 재고(`stockQuantity`)는 **등록시 임의 입력값이라 부정확** → 재고=RFM 재고 API(`inventory-health-dashboard/search`)만 사용. 이 소스는 **vid·옵션·판매방식·상태·업번들여부·매칭 전용**.
- **재고 표기 규칙(소유자 2026-09-24 **개정**, `_fill_product_metrics`):** 로켓그로스/둘다 블록의 재고칸 = ① 재고현황 API에 vid 있으면 `orderableQuantity`(**0=입고됐지만 품절**) · ② 없으면 **판매중지 여부와 무관하게** `config.INV_NOT_INBOUND`("미입고"=등록됐으나 물류센터 실입고 안 됨). **옛 "없고 판매중지→공란" 분기 폐기**(`_block_sellable` 제거) — 웰빙곳간처럼 제한계정 all-SUSPENDED여도 재고칸이 텅 비지 않음. 미입고 vs 품절 신호=**재고현황 API 존재 여부**(품절도 0으로 남고 미입고는 빠짐, 6계정 실측). '미입고' 문자열은 대장 그로스재고 역기록 대상 아님(`product_inventory` 숫자 가드).
- **판매상태 지표행(소유자 2026-09-24, `M_SALE_STATUS="판매상태"`):** 쿠팡 `productStatus`(판매중/판매중지/부분판매중/임시저장/승인반려/검토중)를 **실행일마다** 상품 블록의 별도 지표행에 기록(재고칸이 아니라 별도 행 — 쿠팡 상태 그대로 존중, all-SUSPENDED "안 믿기" 보정 안 함). `_block_sale_status(sale_status, vids)`가 블록 판정(모두 같으면 그 상태·섞이면 부분판매중·없으면 미상 생략). 모든 구분(개인 포함) 공통·옛 마스터 블록은 `ensure_product_block`이 자동 추가(멱등). 기존 `apply_sale_status`(대장=판매중지↔쿠팡=판매중 불일치 경고, 최신칸 적색)와 별개(그건 최신 상태 저장·경고, 이건 실행일 이력).
- **응답 원문 보관(소유자 2026-09-24, `config.SAVE_RAW_RESPONSES`·기본 True):** 3개 데이터 API(상품조회·재고·판매분석)의 **가공 없는 순수 응답 바디**(F12 네트워크와 동일)를 매 실행 계정별 gzip 사이드카로 저장 → 재수집·재빌드 없이 다양한 오프라인 분석(중복 판별·필드 탐색 등). collector `reset_raw`/`raw_dumps`/`_raw_add`(3 fetch 지점서 body 원문 append·비200도), pipeline `_dump_raw`가 `output/_raw/{계정}_{api}_p{n}.json.gz` 저장·run_log엔 위치만(원문이 커서 run_log 오염 방지). 저장 실패 비치명. ⚠개인정보/키 없음(공개 판매데이터). 실측 판별 근거를 상시 남기는 감사추적.
- **헤더 상품판매가·로켓그로스 입고일 표시(소유자 2026-09-24):** 상품 헤더 C셀의 제목·`VID :` 아래에 `상품판매가 : {salePrice}원`·`로켓그로스 입고일 : {saleStartedAt}`(진짜 입고일 필드 없어 판매시작일 근사)를 붙인다. 판매자배송(개인)은 로켓그로스 입고 개념 없어 입고일 줄 생략. 데이터=상품조회 `salePrice`(옵션별)+`saleStartedAt`(리스팅), `collector.vid_meta_of`→`_apply_vid_meta`→`workbook.set_product_extra`(숨김 `_상품ID` 8·9열)→`_display_name` 렌더. **⚠vid 안전**: `_vids_from_cell`을 'VID :' 줄만 파싱하도록 안전화(헤더에 줄 추가해도 vid 출처 안 깨짐). 검증 verify_offline[8](헤더 표시·vid 파싱 안전·재로드 유지·판매자배송 생략).
- **죽은 중복 블록 정리(소유자 2026-09-24, `_sweep_dead_duplicates`·안전 규칙):** 재등록으로 죽은 옛 vid 유령(R601_/__/… )을 매 수집 시 정리하되 **두 조건 모두** 만족 시에만 삭제 — (a) **같은 상품군(마스터 블록명 접두=옵션라벨 앞)에 live 형제 존재**(vid 가 이번 상품조회에 있는 블록) AND (b) 그 블록 vid 가 **전부 이번 상품조회(live_vids)에 없음**(코팡서 소멸). ⚠**blanket("vid 없으면 삭제")은 판매중지 상품 데이터 유실이라 금지** — 신규 계정/상품·취소선 미운영 계정/상품·담당자 대장 삭제분(=판매중지 단독·live 형제 없음)·색상/사이즈 변형·판매자배송 twin(vid 코팡 잔존)은 **전부 보존**(reconcile 판매중지 표기). 상품조회 실패로 live_vids 비면 no-op. **그룹 키=마스터 블록명 접두**(등록상품명/발견명 드리프트에 무관·live 판정은 vid 앵커). 실측(니코에이블 13→6): 죽은 유령 7 삭제·real+NORMAL twin 6 보존. `live_vids` 배선=`_discover_products`→`_login_and_discover`→`_finish`→`_process_account`.
- **업번들 잔재 자동삭제(소유자 2026-09-24, `_purge_upbundle_blocks`):** 리스팅 전체가 업번들이라 추적에서 통째 빠진 상품의 마스터 블록이 고아로 남는 것을 매 수집 시 정리. 이번 상품조회의 업번들(`upbundlingInfo.upBundling`) vid 집합을 `_discover_products`→`_login_and_discover`→`_finish`→`_process_account`로 배선, 블록의 vid가 **전부** 업번들이면 삭제(vid 기준·이름패턴 아님 → 색상/사이즈 변형 오삭제 방지). 상품조회 실패로 집합 비면 no-op.
- **소스 역할 분담(확정):** vid·옵션명·판매방식·상태·등록상품명=vendor-inventory/search / 재고=RFM 재고 API(로켓그로스만) / 일자별 노출·판매·**방문자**=vi-detail-search(방문자는 이 소스에만 있음).
- **옵션 분리(소유자 확정):** ①**다중옵션 상품에만** 적용(단일옵션은 기존 유지) ②옵션(vid)별 통계표 1 set·`vendorInventoryId`로 그룹 ③**대표 옵션=첫 옵션만 키워드+노출순위 유지**, 나머지 옵션 블록은 **판매정보만·순위 제외**(순위는 리스팅 단위라 옵션 공통) ④옵션 라벨(색상/사이즈/등급=`itemName`)을 상품명 옆 표기 ⑤행 3~4배 일부 증가 허용.
- **둘다(로켓그로스+판매자배송) 처리:** 같은 상품에 RFM·NORMAL 옵션 공존 시 **`registrationType=="RFM"` 옵션만 채택**(vid·판매통계 모두), NORMAL 중복 옵션 제외. → ⚠ **2026-11-12 D-216 으로 바뀜**: 두 방식 합계(판매·노출·방문)·③ 순위 = 두 VID 중 하나(구현 전 — 현재 코드는 이 줄대로).
- **vid 저장 위치:** **구글시트 결과 파일에만 저장·읽기.** 숨김 `_상품ID` 시트/마스터 저장 금지(소유자 2026-09-19). ⚠②③ 오프라인 단계가 gsheet 의존 생김(설계 시 유의).
- **대장 역기록 범위(소유자 확정):** vid·제목의 **대장 역기록은 금지**(관리대장은 읽기 전용 입력). 단 **그로스 재고 역기록(AD열)은 현행 유지**(대장에 재고 항목 존재·수정 대상).
- **판매상태 경고 개선여지:** `productStatus`가 NORMAL 포함 전상품 커버 → §2.3의 판매자배송 미상 한계 해소 가능(현재는 RFM `isSaleSuspended`만).

## 0-0000. 최신 반영 요약 (2026-09-17 — 대표자 컬럼·띄어쓰기 유의미·키워드 처리)

- **계정목록 열순서·셀 폭(항목④, 2026-09-25 소유자):** 열 순서=**대표자·사업자·계정ID·상품명**·체험단3(E~G)·상태(H)·체험단효과(I) — 계정ID를 상품명 **왼쪽**으로(gsheet `COL_ACCOUNT=2·COL_PRODUCT=3`·엑셀 3=계정ID·4=상품명). 안정키 메모=B(사업자)·직원 마케팅 E~G 불변. 옛 순서(상품 C·계정ID D) 시트는 `gsheet_index._ensure_column_order`(moveDimension)가 계정ID를 C로 **물리 이전**(판매중지 행 포함·멱등). ⚠**라이브 400 수정(2026-09-26)**: 1행 제목이 A1:I1 병합이라 그 병합을 가로지르는 moveDimension 을 Google 이 400 거부(실측 3회) → `_ensure_column_order`가 **제목 병합 해제→이동→재병합** 한 배치로(옛 8열은 재병합 전 N_COLS 로 appendDimension 확장). 게이트 미포착(FakeClient 병합 제약 미모델)→FakeClient 에 병합 추적+moveDimension 제약 추가·핀 verify_gsheet[11]. **셀 폭=내용 길이 기반 자동맞춤**(엑셀·구글 패리티): 자동열은 헤더+데이터 최장 길이(한글=2폭)로 열별 min~max 클램프, 마케팅 E~G 고정(`_col_width_requests`·엑셀 스캔 기반 `column_dimensions`). 핀=verify_offline[9]·verify_gsheet[3b·6c].
- **계정목록 대표자 컬럼:** 구글시트 `계정목록`·엑셀 `계정 목록` 둘 다 **A=대표자**(2026-09-17 추가). 대표자=관리대장 대표자명(`wb.set_representative`/`representative_of`, `_계정정보` 4열 — 3열 판매수집일과 구분). 구글시트 자동열 A·B·C·D·H, 안정키 메모=B(사업자), 직원 마케팅 E~G 미접촉. 옛 7열 구글시트는 `gsheet_index._ensure_rep_column`이 A에 빈 열 자동 삽입해 마이그레이션(값·메모·서식·마케팅 우측 이동), `read_marketing`은 헤더 라벨로 열 탐지. 엑셀 `_sync_marketing_from_index`도 헤더 기반. SSOT=`designs/GSHEET_UNIFIED.md §5`.
- **계정목록 체험단효과 자동열(2026-09-24):** 구글시트/엑셀 `계정목록`에 **I열='체험단효과'** 신설(직원 마케팅 E~G **뒤(끝)에 추가**해 미접촉·gsheet `N_COLS` 8→9·`COL_PROMO=8`). 값=`wb.promo_effect(biz,product)` — 체험단 시작일(`marketing_of[0]`) **직전 마지막 측정치→가장 최신 측정치** 점 비교(gap-fill 빈 컬럼은 건너뜀). **판매**=`M_SALES` 지표행 %변화·**순위**=모든 키워드 **최고순위(숫자 최소)** before→after(예 "판매 +38% · 순위 32→18 ↑"). 판정 up(개선=판매↑·순위 숫자↓)=연초록·down(악화)=연적색·데이터부족(시작 전/후 값 없음)=공란. 순위 셀 `'N위밖'`(미발견)은 정확순위 아니라 제외(`_rank_num`). `roster_from_workbook`이 `IndexRow.promo_effect/promo_verdict` 채우고 `_auto_cells_request`가 col 8에 값+색 기록. 끝열이라 기존 8열 시트는 다음 동기화에 자동 확장(마이그레이션 불필요). 핀=verify_offline[13]·verify_gsheet t6.
- **키워드 띄어쓰기 = 유의미(2026-09-15 병합 되돌림):** 쿠팡에서 '캠핑타프'≠'캠핑 타프'(노출순위 다름) → 별개 키워드로 선정·적재·검색. `kw_recommend._assemble_candidates` 병합 제거·`exclude` 정확표기 제외, `workbook.add_product_keywords` dedup을 strip 후 정확일치로. 순위 검색은 원래부터 공백 그대로 타이핑. 완전 동일만 중복 제거·앞으로만 적용. SSOT=`designs/KEYWORD_SELECTION.md`.
- **키워드 처리(요구 확인):** 결과파일 키워드 4개 중 **채워진 것만 순위검색·공란은 보존(삭제 안 함)**, 직원이 4개 초과로 추가한 키워드도 **모두 검색**(product_keywords 무캡·add_product_keywords 무캡), 4개 미만은 빈 순위행 유지. 기존 동작이나 위 띄어쓰기 수정으로 직원 추가 변형도 이제 검색된다.
- **대장↔쿠팡 정밀 매칭(오매칭 차단):** 쿠팡 상품조회로는 위탁/직접 판매가 구분 안 되므로 **대장이 유일 기준**인데 대장명≠쿠팡명일 수 있다. 느슨한 매칭이 비관리(직접판매) 상품에 오매칭돼 통계에 섞이던 문제를 `product_match._assign` **정밀 우선**으로 해결: 괄호 노출제목 일치 최우선(정확일치, 또는 포함일치면서 **본문 핵심어도 그 제목에 있음** — 색상 괄호 '(골드)' 오매칭 차단, 2026-10-08) → 아니면 **대장 핵심어(IDF 최고 토큰) 포함 + 재현율 ≥0.55 + 2등 마진 ≥0.15**만 매칭, 미달=미매칭(**블록 미생성·로그 경고·VID 없는 잔재 블록 자동 정리**, D-008 2026-10-08 — 쿠팡 상품이면 VID 는 반드시 있으므로 VID 없는 블록=오류). 규격/수량 토큰(120정·600mg 등)은 핵심어 제외. vid 잡히면 이후 vid 앵커 안정. 소유자 결정=정밀 우선만(대장 역기록 보류). SSOT=`src/coupang_analytics/product_match.py`, [[ledger-scoped-tracking]].
  - **⚠ D-009(2026-10-09) AI 중심 매칭 + VID 고정으로 전환(위 정밀 규칙은 참고 후보·AI 장애 시 대체로 강등)**: 대장 줄마다 ①**VID 고정**(`output/_매칭고정.json`·이전 확정 VID 가 지금도 쿠팡에 있으면 그대로·AI 호출 없음·상품조회 실패일은 스냅샷 유지·VID 사라지면 재매칭·대장명 바꾸면 재매칭) ②괄호/이름 **정확일치**(AI 불필요) ③**AI 선택**(줄마다 후보 추림 ≤12[작은 계정 ≤30개는 전부]·등록명·노출명·옵션·판매상태 제공·글자 규칙 결과는 '규칙 후보' 참고·대장 95%가 등록상품이므로 가장 같은 상품 선택·같은 종류 없을 때만 null) ④AI 실패 시 글자 규칙(로그·고정 안 함). 확신 high/medium 만 고정(low=매칭하되 다음 날 재판단). 마무리=**색상 필터 전 경로 공통**(`build_tracked`)·**동명 판매중 리스팅 함께**(별도 블록·판매중지 제외)·다른 상품 두 줄이 한 후보=우선순위 높은 줄만. 대장명은 `Product.ledger_name` 으로 이월. **D-013 결과 블록 이름=현행 노출상품명(판매분석 productName·같은 VID 개명 시 이력 승계·모르면 기존 유지)**. **D-014 통계 시트 1행 H열 순위 조사 범위 안내**. **D-011 판단 순서: ①상품명 동일(전체·본문·괄호 ↔ 등록명·노출명, AI 없이) ②문구 전체의 의미(AI·규칙 결과 비표시·후보 150 초과 계정은 임베딩 의미 추리기)**. 실데이터(10/09 21계정 69줄): 68줄 매칭(64 기존 동일·5 개선 — 트리 골드만·LED 스탠드 NORMAL 중복 제거·코골이/DYM046/W200). SSOT=`product_match_ai.py`·`match_anchor.py`·`pipeline_sales._match_to_ledger`·verify_offline[36].
  - **규격 타이브레이커(2026-09-20 라이브 확정):** 핵심어 재현율은 충분한데 **변형 상품이 마진 미달로 동점**(예: 대장 '…120정' ↔ 발견 '…120정' vs '…30포')이면, 동률권 후보 중 **대장 규격토큰과 겹치는 후보가 정확히 1개**일 때 그것으로 vid 확정(`_spec_tokens` 보조키·핵심 정밀도 불변·규격 못 가르면 여전히 미매칭). 라이브 wellbing1107: (대장중복제거+규격타이브레이커) 매칭 **14/17→16/16**(퀘르세틴 120정/30포·루바브 120정 각각 정확 확정).
  - **동점 타이브레이커·병합·AI 폴백 확장(2026-09-29, `_tiebreak`/`_merge_same_name`/`augment_ai`):** §0-000000000 참조. 핵심=본문명 우선(괄호=색상/메모 무시)·판매중지 제외·**모델코드**(문자시작 ST6645·BG001)·**같은 이름 별도 상품 병합**(별도 블록)·~~AI 의미 매칭 폴백~~(D-009 로 AI 중심 매칭으로 대체·`augment_ai` 물리 삭제).
- **관리대장 계정 추가/삭제 반영:** 관리대장은 사업자가 추가·삭제됨 → 결과가 따라간다. **줄이 완전히 사라진 계정 = 완전 삭제**(워크북 `delete_account`=시트·시계열 이력·메타 제거, 구글시트 `gsheet_index.delete_accounts`=계정목록 행+통계 시트 제거). 판정 = 계정ID가 `InputList.ledger_account_ids`(대장에 줄 존재·판매중지 포함)에 **없음**. 로그인 실패 계정도 삭제 안 함(다음에 수집). run_full이 판정→삭제, `_push_gsheet(removed_accounts=)`가 구글시트 정리. ⚠되돌릴 수 없음(이력 소멸).
- **관리대장 상품 삭제 = 이력무관 완전삭제(항목⑥, 2026-09-25 소유자 확정·정책 전환):** 예전 "줄이 사라진 **상품**=판매중지 표기(이력 보존)"를 **완전삭제**로 전환(계정 단위 삭제를 상품 단위로 확장, 백업이 과거 안전망). `input_list.Account.ledger_products`=그 계정의 **줄 존재 전체 상품명**(활성+판매중지/취소선)을 파서가 기록·`_login_and_discover`가 report_acc 전파. `reconcile_account(seen, ledger_products, delete_missing=True)`: **활성**(seen)=판매중지 해제 · **줄 존재하나 비활성**(ledger_products에 있음=대장에 판매중지/취소선으로 남음)=판매중지 표기 **유지** · **줄 사라짐**(ledger_products에도 없음)=`delete_product_block` **완전삭제**·`[SYNC]` 로그. ⚠**무결성 안전장치**: ledger_products 비면 완전삭제 스킵(대량 오삭제 방지). `_reconcile_ledger_accounts`의 "대장에 남았으나 비활성" 경로는 delete_missing=False(유지). **`_sweep_dead_duplicates`(상품조회 API vanish)는 미접촉**(⑥=관리대장 기준·sweep=API 기준, 축이 다름). 핀=verify_offline[21].
- **통계 시트 상품명 → 쿠팡 노출상품 하이퍼링크(항목3, 2026-09-26~28):** 통계(사업자) 시트의 상품 블록 헤더 C셀(상품명)을 클릭하면 **쿠팡 노출상품 페이지가 새 창**으로 열린다. URL=`workbook.product_url` = **pid+vid 정규**(`https://www.coupang.com/vp/products/{productId}?vendorItemId={첫vid}`) / pid 없으면 노출명 검색 폴백(`np/search?q=`). ⚠**vid-only URL(`/0?vendorItemId=`) 폐기**(라이브 실측 서버오류·2026-09-27) → **productId 필수**. "노출상품 조회" 버튼 URL도 동일 형식(라이브 로드 확인 2026-09-28).
  - **productId(노출상품ID) 확보 = 3소스 병합·전 상품(2026-09-28 라이브 실증):** ⛔상품조회(vendor-inventory/search)엔 공개 productId **없음**(20계정 _raw 전수 0/20). ① **`GET vendor-inventory/vendor-inventory-items-with-vendorItems/{vendorInventoryId}`** (`collector.fetch_product_ids`·등록상품ID마다 1 GET·**판매방식/판매여부 무관 전 옵션 productId** — 순수 판매자배송·무판매까지 커버)·② 재고 `listingDetails.productId`·③ 판매분석 `vendorItemDetails.productId`. `pipeline_sales._pid_by_vid` 병합 우선순위 **①전상품 > ②재고 > ③판매분석**·`_apply_pid`→`set_product_pid` 메타 col13. 호출 범위=`config.PRODUCT_ID_FETCH_ALL`(기본 True=전상품·False=미확보만 보강 `_vinv_ids_for_pid`). SSOT=[[api-productid-source-vendor-items-with-vendoritems]].
  - `apply_style`이 매번 헤더 C셀에 Hyperlink(target=url) 부여(멱등). **gsheet 미러링**: `gsheet_stats._cell_value`가 외부 http(s) 링크도 `=HYPERLINK("{url}",텍스트)`로 변환 → 통계 시트 자동 미러라 gsheet에도 반영. 핀 pin_apply_style[S9]·verify_gsheet[t5]·verify_offline[26].
- **상태 이중 표기(항목⑦⑧, 2026-09-25 소유자 재검증):** ⑦**계정목록 상태=대장 상태만**(`status_of`=is_discontinued[reconcile·대장 기준]+체험단, 쿠팡 판매상태 미반영). ⑧**날짜별 판매상태=쿠팡 상태**(`M_SALE_STATUS` 지표행, 실행일마다 productStatus). 두 소스 독립(계정목록/비고=대장 vs 판매상태 지표행=쿠팡). 대장↔쿠팡 불일치는 `apply_sale_status` 경고(판매중지인데 쿠팡=판매중이면 최신칸 적색)로 표면화. 현행 코드가 이미 정합 → 핀 verify_offline[22]로 불변식 고정.
- **시트명 변경 계정 자동 일원화(2026-09-25, 소유자: "대장 정보는 담당자가 수시로 변경 → 항상 재작업"):** 담당자가 대장에서 사업자명·대표자를 바꾸면 **계정ID는 그대로**인데 결과 시트만 옛 이름으로 남아 **고아**(활성 목록에 없어 전 상품 판매중지 오분류·키워드 공란)가 된다(예: 이종훈→원더폴리). `_consolidate_renamed_accounts`가 `_reconcile_ledger_accounts` **맨 앞**(삭제/판매중지 판정 **전**)에서 대장 (계정ID→현재 사업자명 label) 기준 전 시트 스캔 → `workbook.merge_account(옛,새)`: **dst 없으면 rename**(시트+메타 이관), **dst 있으면 옛 시트의 새 시트에 없는 상품만** 이력 보존(키워드·일자별 순위/검색량/판매지표·vid·판매방식·판매상태·판매중지·마케팅·입고) 이관 후 `delete_account(옛)`. **매 실행 자동**(일회성 수술 아님)이라 전 계정 전수 대응. **구글시트 계정목록도 연동**: `plan_sync`는 행을 삭제하지 않으므로(desired에 없으면 판매중지 표기·유지) 일원화한 **옛 이름 [(옛사업자명, 계정ID)…]**을 `_push_gsheet(renamed_accounts=)`→`gsheet_index.delete_renamed_accounts`로 넘겨 옛 이름 계정목록 행+옛 통계 시트를 제거한다. ⚠**매칭키=사업자명(B)+계정ID(D) 동시 일치**(병합 후 옛·새가 같은 계정ID를 공유하므로 ID 단독 매칭은 살아남을 새 이름 행·직원 마케팅 E~G까지 삭제 → 이름 매칭 필수). 새 이름 행/시트는 `push_statistics`·`sync_index`가 미러링·갱신. 핀=verify_offline[16]·verify_gsheet[3e]. SSOT=메모 `feature-account-consolidation`.
- **시작 프리플라이트(항목①②③, 2026-09-25 소유자):** 작업 시작 전 원본을 지키고 무엇이 바뀔지 예고한다. (a)**2파일 백업**=`backup_sources`(로컬 통계 마스터+결과 구글시트+관리대장 구글시트 → `output/백업/`)가 이미 모든 실행 모드 시작부(app_qt·app.py)에서 호출됨. (b)**관리대장↔결과 비변경 싱크체크**=`pipeline.preflight_sync_check(wb, input_list, log)`가 run_full 수집 직전 1회, 읽기 전용으로 `[SYNC]` 로그: ①대장O·결과X(신규/미수집) ②결과O·대장X(삭제 예정 ⑥) ③사업자명 변경(계정ID 동일·시트명≠대장, 일원화 예정 ⑤) ④관리대장 취소선 제외. **불일치 판정 기준=관리대장**(소유자). 실제 정리(⑤일원화·⑥삭제·⑦판매중지)는 수집 후 수행 — 프리플라이트는 **예고만**(아무것도 안 바꿈). 핀=verify_offline[20].
- **사업자명 기준 그룹핑(항목5, 2026-09-25 소유자 확정: 그룹키=사업자명만·계정ID=상품 줄 속성·계정마다 따로 로그인·수집):** 예전 "사업자명 1개=계정ID 1개=시트 1개" 가정을 폐지 → **같은 사업자명 다계정ID를 한 시트**로 묶고 계정ID를 **상품(줄) 속성**으로 이전(예: 로움컨설팅 2계정ID). 시트=사업자명(`ensure_account(label)`)은 그대로 유지되므로 상품 적재는 이미 한 시트에 병합됨. 깨지던 지점을 다음으로 수정:
  - **계정ID 저장**: `workbook.set_account_id`가 사업자당 계정ID를 덮어쓰지 않고 **집합 누적**(`_계정정보` col2, ' / ' 조인)·`account_ids_of(biz)` 전체·`account_id_of(biz)`=첫 개(후방호환). 상품별 계정ID는 **메타 `_상품ID` col12**(`set/product_account_id`), pipeline `_process_account`가 옵션 블록마다 `a.account_id` 태깅.
  - **판매수집 스탬프 계정 단위화**: 사업자 단위였던 스탬프(`mark_sales_collected`/`has_sales`)를 **계정ID 키**의 새 숨김 시트 `_수집스탬프`로 이전 → 다계정ID 사업자에서 첫 계정 수집 후 둘째 계정이 '이미 완료'로 스킵되던 버그 해결(소유자 결정=계정마다 따로 로그인·수집). `account_due(biz, iso, account_id)`도 그 계정 상품만으로 판정.
  - **입력 검증 완화**: `validate_input_list`가 "같은 사업자명 다계정ID"를 치명(시트 덮어씀 차단)에서 **`[SYNC]` 병합 경고**로 완화(정상 케이스=한 시트 병합·상품별 계정ID 태깅). "같은 계정ID+다른 사업자명" 같은 진짜 위험은 별개.
  - **계정목록 계정ID·밴드**: `roster_from_workbook`이 계정ID=`product_account_id`(상품별)·밴드를 계정ID→**사업자명 기준**(같은 사업자 다계정ID=한 밴드색). 엑셀 `_index_row` D열도 상품별 계정ID(엑셀·구글 패리티). 안정키=`marketing_key(상품별 계정ID+등록명)`로 계정ID별 구분.
  - **일원화 다계정ID 인지**: `_consolidate_renamed_accounts`가 시트의 대장-존재 계정ID들이 **모두 한 사업자명에 동의할 때만** merge(전 상품 이관), 서로 다른 이름으로 **발산하면 자동 병합 보류+`[SYNC]` 경고**(수동 확인). 발산의 자동 분리는 미지원(경고만).
  - **⭐reconcile 계정ID 스코핑(2026-09-26 버그수정, 정밀 시뮬 포착):** 한 사업자 시트에 여러 계정ID 상품이 섞이므로 `_process_account`의 `reconcile_account(..., account_id=report_acc.account_id)`가 **그 계정ID 소속 상품(`product_account_id`==account_id 또는 미태깅)만 대조**한다. 없으면 **계정 B 처리 시 계정 A 상품을 판매중지/완전삭제**(실운용=데이터 유실)하던 교차오염 버그. `_reconcile_ledger_accounts`의 비활성 경로는 account_id=''(전체·후방호환). 핀=verify_offline[24]. 교훈=다계정ID 시트단위 순회는 계정ID 스코핑 필수.
  - 핀=verify_offline[17·18·19·24]·verify_gsheet[6b]. ⚠라이브 확인·재배포 남음. SSOT=메모 `handoff-9items-spec-260925`·`feature-business-name-grouping`·`fix-multiaccount-reconcile-scope`.
- **키워드 공란시 선정(항목⑨, 2026-09-26 소유자 재검증):** ② `_select_product_keywords`(select_keywords_stage)가 `product_keywords`(이름 있는 순위행)가 **비면 AI 선정 실시**·**1건이라도 있으면 담당자 입력 간주 동결**(채워진 것만 검색량·순위). 4개 슬롯은 표시 하한(`pad_keyword_rows`)이라 공란 순위행은 `product_keywords` 미반환 → 선정 트리거. 가변개수(4 초과/미만·상한 `KW_MAX_TRACK=10`). 현행 정합 확인·핀 verify_offline[23]. SSOT=`designs/KEYWORD_SELECTION.md`.
- **구글 결과파일 포맷 불일치 저항성(2026-09-26 검증):** 기존 구글 결과파일이 새 포맷과 달라도 정상 업데이트 — **계정목록**=옛 7열·옛 열순서를 `sync_index`가 rep 삽입·계정ID 열이동(moveDimension)·헤더 라벨 최신화·그리드 확장으로 **수렴**(안정키 note로 기존 행 매칭·중복 재생성 없음·신규만 삽입). **통계 시트**=`push_statistics`가 unmerge→그리드 resize(데이터 크기)→updateCells→merge **전체 교체**라 기존 치수/병합/포맷 무관 덮어쓰기. **데이터 매핑 원리**=정체성 앵커 보존(vid·등록명·계정ID·안정키·(사업자,상품,지표,일자) 키); 서식은 앵커 위에서 재렌더/재배치. 핀=verify_gsheet[9·10]·verify_render_precision.

## 0-000. 최신 반영 요약 (2026-09-17 — 판매상태 경고·재고행 공란 수정)

- **판매상태 불일치 경고(§2.3):** 대장=판매중지인데 쿠팡 실제=판매중/부분판매중이면 결과파일 최신 날짜칸에 "판매중" 적색·굵게. collector `_parse_inventory_status`(`isSaleSuspended`)→`fetch_inventory` 3튜플→pipeline `_login_and_discover` 4튜플·`_finish`의 `apply_sale_status`→workbook `_상품ID` 7열·`apply_style` 렌더→gsheet 미러링. 상세=§2.3.
- **관리대장 그로스 재고 공란 버그 2건 수정:** 대장 AD열(그로스 재고)이 일부 로켓그로스 상품에서 공란이던 근본원인.
  1. **재고행 마이그레이션 누락:** `ensure_product_block`이 이미 있는 블록의 구분이 **개인→로켓그로스/둘다로 바뀌어도 라벨만 갱신**하고 재고현황 행을 안 만들어, 로켓그로스인데 재고행 없는 블록이 생겼다(재고 저장 자리 없음→`product_inventory`=None→역기록 후보 아님→공란). → `workbook._add_metric_row`로 지표행 맨 아래 재고행 자동 추가(insert 전 unmerge·후 reindex·멱등).
  2. **둘다(KIND_BOTH) 누락:** `_fill_product_metrics`가 재고를 `KIND_CONTRACT`만 기록하고 `KIND_BOTH`를 빠뜨려, 둘다 상품은 재고행이 있어도 값이 안 채워졌다 → `config.KINDS_WITH_INVENTORY`로 확대.
  다음 ①판매수집 실행이 자동 치유(재고행 생성→수집값 기록→역기록). 실측 마스터 방치 블록 13개(웰빙곳간 10). 검증=`tools/verify_offline.py` [7].

## 0-00. 최신 반영 요약 (2026-09-16 — 상세이미지 추출·재부팅 복구·창 크기)

- **재부팅 자동복구(사용자 요구 2026-09-16):** 야간 Windows 업데이트 재부팅으로 전체실행이 끊기는 것(09-16 01:29 실측, ③순위 59%서 중단) 대비. `pipeline.write_run_stage/read_run_stage` → `output/…_실행단계.json`(오늘 날짜+stage: `sales`=①완료·`ranks`=②완료·`done`). `do_run_full`(전체실행)·`start_auto`(무인)·`start_resume` 모두 **`pipeline_stages.run_stages`(단계 조립 단일 구현·정리 B6 2026-10-10)** 로 실행 → 끝난 단계마다 마커 기록(① 끝=sales·② 끝=ranks·③ 중지 없이 끝=done·① 단독은 기록 없음). **`--resume` 모드**(`app_qt.start_resume`, main에서 `--resume` 인자): `pipeline_stages.plan_resume_stages`가 마커+`resumable_progress`(①진행중 파일)로 판단 — 진행중있음→①부터, 마커`sales`→②③, `ranks`→③만, `done`/없음→**즉시 종료**. **핵심=판매수집(재로그인) 스킵**(위탁계정 재로그인 부담↓), ③은 이미 채워진 순위 건너뜀(멱등). 작업 스케줄러 **'로그온 시' 트리거=`--resume`**(`deploy/install_schedule.ps1` exe용·`install_schedule_py.bat/.ps1` python소스용). ⚠ 무인 동작 선결=**Windows "업데이트/재시작 후 자동 로그인 완료"** 켜야 세션 복원(반자동은 잠긴 세션도 CDP로 동작). 예방=업데이트 활성시간 17~9시. 검증=마커 read/write·복구 분기·"이어서 할 것 없음→종료"·simulate 10/10. SSOT=본 절+[[reboot-recovery]].
- **상세페이지 이미지 추출(§5.3, A안 CDP attach):** 새 탭 "상세 이미지" — 사용자의 warm·로그인된 실제 Chrome(디버그포트 9222)에 붙어 대표+상세 이미지만 저장. 상세는 §5.3.
- **창 크기(2026-09-16):** app_qt 창 **최대=화면 크기로 제한**+**좌우/상하 자유 리사이즈**(최소 720×480). '상세 이미지' 탭 안내 QLabel이 `<b>`(HTML 인식)+`\n`(HTML 줄바꿈 안 됨) 조합으로 한 줄이 돼 최소폭 2784px를 만들던 것을 `setWordWrap(True)`+`<br>`로 해결(→638px).
- **스케줄러 스크립트 인코딩(2026-09-16):** .bat=ASCII만(관리자 확인 후 .ps1 호출), 한글은 .ps1(**UTF-8 BOM**)에만 — cmd↔PS 전달·PS5.1 CP949 오독으로 한글 작업이름/메시지 깨지던 것 해결. python소스 실행용 `install_schedule_py.bat`(우클릭 관리자 실행) 추가.

## 0-0. 최신 반영 요약 (2026-09-15 — 전체실행 오프스크린 추방·① 버튼 단일화)

- **관리대장 '그로스 재고' 역기록(사용자 요구 2026-09-15):** 전체실행·무인(`--auto`) 종료 시, 수집한 재고현황을 **입력 관리대장(셀독리스트 시트)의 `AD` "그로스 재고 (…기준)" 컬럼**에 써넣는다. `pipeline.push_ledger_inventory(input_url, log)` → `input_list.write_ledger_inventory(client, wb)`: 최신 마스터 로드 → **매칭키=계정(사업자)+등록상품명 유사도** → 그 상품 행 `AD` 셀만 갱신. **미매칭·개인상품·미수집·비상품 행은 기존값 보존**(직원 입력 다른 컬럼 절대 미접촉), 헤더 라벨을 `그로스 재고 (자동갱신 MM.DD)`로 갱신(‘8.26 기준’ 정적문구 대체·재탐지=‘그로스’+‘재고’+‘기준|갱신’). AD 데이터열+헤더 = 쓰기 2회. **대상은 `AD`(‘기준’ 컬럼)이며 `BW` ‘그로스재고’ 아님(사용자 확정).**
  - **[폐기 — 현행 = `docs/CURRENT_RULES.md` §5 · D-047·D-048] 옛 유사도 매칭(`_best_inventory_match`, 2026-09-15 라이브 확정):** 대장 상품명↔워크북 노출/등록명이 달라(대장 '…30포' vs 노출 '…') 정확일치 대부분 실패 → ①공백제거 완전일치 → ②**IDF 가중 재현율**. IDF corpus=**모든 대장 상품명+모든 워크북 후보명**이라 규격·브랜드어(120정·프리미엄·MAX·웰빙곳간)는 df↑→가중↓, 상품 핵심어(베타글루칸·알부민)는 df↓→가중↑. 대장상품 **최고가중(핵심) 토큰을 덮는 후보만** 후보군으로 좁혀(공통 규격어만 겹치는 오매칭 배제) 재현율 최고를 고르되 임계 0.55·2등마진(핵심군 0.05/기타 0.15) 미달이면 미매칭. ⚠ **실측 교훈:** SequenceMatcher/단순 토큰겹침은 브랜드·규격 공통토큰 때문에 **베타글루칸→알부민(0.79) 오매칭**(false positive) → IDF+핵심토큰 게이팅으로 해결. 라이브 75행·19매칭·오매칭0, 이전 오기록(베타글루칸=2→0) 교정 확인. ⚠ **SA에 관리대장 편집권한 필요**(없으면 403 → 로그로 명시·비치명, 수집·결과시트는 이미 저장). app_qt 전체실행(`do_run_full`)·`start_auto` 배선(입력 URL=QSettings `gsheet/input_url`). 검증=오프라인 모의(갱신·보존·헤더)+simulate 10/10.

- **전체실행 = ①반자동 → ②키워드선정(노출측정 없음) → ③반자동 순위, offscreen 전무(소유자 지시 2026-09-15).** 근거=09-15 새벽 라이브 실증: warm IP에서 **offscreen 자동(노출측정·순위백필)은 0/237 전멸**, **visible 자동타이핑(반자동)은 237/237 완주**(경로가 결정적). 구현=`pipeline_stages.run_stages`(D-024): `run_full`(①반자동 판매만) → `select_keywords_stage()`(② 노출측정 없음 — `measure_ranks` 인자 자체 삭제 B7) → `track_ranks_stage(should_stop=…)`(③반자동). **run_full 내부 순위/측정 로직은 미변경**(keywords_off=True가 그 코드를 통째 건너뛰어 노출측정·백필 원천 차단). '반자동 중지' 버튼이 전체실행 ③단계도 중지. app_qt·app.py 동일.
- **① 판매수집 버튼 단일화:** 무인 offscreen `① 판매수집` 버튼 **삭제**(차단 취약), `① 판매수집(반자동)`을 `① 판매수집`으로 개칭(`sales_semi_btn` 변수명은 유지, 반자동만).
- **offscreen 순위백필 폐기·물리 삭제(2026-09-26):** offscreen 순위경로(`_backfill_ranks`/`_measure_unfilled_once`/`_count_unfilled_ranks`)를 **코드에서 완전 제거**했다(과거 `not skip_ranks and not keywords_off` 가드로 사문화했던 것). ③순위는 반자동(`track_ranks_stage semi`)만 — 순위 미기입분은 다음 ③ 반자동 실행이 이어서 채운다.
- **비밀번호 1회 오류 = 재시도 금지(사용자 지시 2026-09-15, 계정잠금 방지).** [현행 = `docs/CURRENT_RULES.md` 1절: 거부된 같은 값은 24시간, 2일 거부면 값이 바뀔 때까지 안 넣음(D-123·D-460) · 대장에 다른 값이 있을 때만 실행당 최대 2개(D-012)] `classify_login()`이 `error`(#input-error=비번오류·계정잠금·휴면·OTP5회잠금)이면 **확정 자격 실패**로 보고, ①`_login_and_discover`의 반자동 1회 재시도를 **건너뛰고**(비번 재제출 안 함) ②`LoginCredentialError`를 던져 run_full이 그 계정을 **`done` 처리**(야간 재개 `LOGIN_NIGHT_RESUME`·같은 날 자동 재개가 다시 제출하지 않음). 소프트 차단(폼 정체·Akamai)만 기존대로 반자동 1회 재시도. 근거=위탁계정은 5회 오류 시 계정잠금([[login-2fa-location-based]]). 비번 수정 후 새 실행(다음 날/진행분 초기화)에서 재시도. 검증=단위(비번오류 제출 1회·소프트차단만 재시도)+simulate 10/10.
- **키워드 띄어쓰기 변형 합치기(사용자 정리 2026-09-15):** 쿠팡은 띄어쓰기 유무를 동일 검색어로 취급(공식 가이드=한 형태만 입력) → 두 표기 다 추적하면 KW_TRACK_N 슬롯·쿠팡 태그칸 낭비. `kw_recommend._assemble_candidates`가 judge 직전 **공백제거·casefold 정규형이 같은 후보를 합쳐 한 표기만 유지**(네이버 검색량 큰 표기 대표·정체성 core/identities는 보존 우선). `select_keywords_light`의 `exclude`(top-up)·`workbook.add_product_keywords`도 공백무시 dedup(들어온 표기는 그대로 적재→선정된 띄어쓰기 형태가 구글시트 미러링에 반영). 실측: 마스터·라이브시트 408키워드 전부 무공백·중복0. 상세 KEYWORD_SELECTION.md·[[keyword-methodology-ai-anchor]].
- **무인 `--auto`도 전체실행과 동일 반자동 조합(2026-09-15 개정).** `start_auto`가 `run_full(sales_semi=True)`[①반자동 판매만] → `select_keywords_stage()`[②] → `track_ranks_stage()`[③반자동] 순차 호출(**offscreen 전무·노출측정 없음**). **무인이어도 처리 방식은 반자동**(보이는 신뢰 창 자동입력 로그인=Akamai 통과율↑). 2차인증은 사무실(신뢰 IP)이면 없이 통과, 낯선 환경서 뜨면 사람이 없어 그 계정만 건너뜀(멈춤 없음·차단/2차인증 계정은 ~~`LOGIN_NIGHT_RESUME`로 30분 후 1회 재개~~ → **D-029: `run_full` 이 ① 끝에 미완료 계정을 즉시 1회 재시도**·로그인 서킷브레이커 폐지). **작업 스케줄러가 특정 시각에 `--auto`로 실행**(현행 = 매일 00:10 시작 D-372 · 강제 종료 없음 — ①②③+재고 역기록 뒤 스스로 종료, 그날 08:00 노출·방문자 보충이 남았으면 보충 뒤 종료 D-374 · 옛 설계 18:00 시작·`_schedule_auto_stop` 06:00 자동 종료는 폐지; `auto="--auto" in sys.argv`). 앱은 "사용자 로그온 시에만 실행"으로 등록(반자동 창 표시 위해).
- **키워드 없어도 4 순위행 유지 + 빈 상품 키워드 선정(사용자 요구 2026-09-15):** ①전체실행은 키워드 없는 상품(신규 발견 옵션 등)에 대해 ②가 키워드를 산정하고 ③가 순위를 채운다(새 전체실행 ①→②→③가 이미 커버). 그리고 **`workbook.ensure_product_block`은 키워드가 `KW_TRACK_N`(=4) 미만이면 이름 공란 + `M_RANK` 인 빈 순위행으로 4행을 채워** 블록의 키워드행 구조를 항상 유지한다(키워드 없어도 4행·공란 OK). 빈 행은 `_kw_row`에 안 잡혀 '키워드 없음'으로 판정→②가 선정하며, `add_product_keywords`는 새 행 삽입 전 **빈 행부터 재사용**해 블록이 4행을 넘겨 팽창하는 것을 막는다(`_kw_block_rows` 헬퍼 신설). 검증=집중테스트(빈4·재사용·2+3=5·왕복)+simulate 10/10. 나아가 **빈행 대신 실제 키워드로 채우기(2026-09-15 추가 요구)**: `select_keywords_stage`가 **4개 미만 상품을 `KW_TRACK_N`까지 보충 선정**(기존 동결키워드 제외·부족분 want=KW_TRACK_N-len개만·grow면 상한 KW_MAX_TRACK 유지)한 뒤, 그래도 못 채운 자리만 `pad_keyword_rows`로 빈행 패딩 → **4행을 최대한 실제 키워드로** 채우고 불가한 것만 공란. 4개 이상은 동결(스킵). `pad_keyword_rows(min_rows=KW_TRACK_N)` 신설. **적용완료(2026-09-15, ② 라이브 2회)**: 전 상품 4행(순위행 4=102상품·5=1) · 실제 키워드 4개=100상품, 실키워드 4미만은 **2상품뿐**(와사비잎 3=니치라 관련후보 소진·토탈사이언스 0=브랜드명뿐 AI앵커 추출불가→수동 필요)·마스터 저장·구글시트 28시트 반영.

## 0-0b. 최신 반영 요약 (2026-09-14 — 순위 간격 단축·계정목록 서식·버그수정)

- **순위 검색 간격 = `RANK_NAV_DELAY_MIN/MAX_SEC` (현재 45~75s).** 이력: 90~150(과보수)→45~75→35~55(2026-09-23 소유자 지정)→**45~75 되돌림(2026-09-28)**. 되돌림 근거=output(9) 실측 ③순위 Akamai **차단·당일중단**(측정192·쿨다운5·차단1·04:00 이후 후반 계정 순위 공란)·로그/주석 권고. 35~55는 IP 를 태우는 신호로 판정. **무차단 지속 확인 후에만 단계적 재하향**(한번에 낮추면 즉시차단). ⚠ **이 값은 오직 `config.py`에서 조정** — 설정탭 UI 없음("실행 중 설정탭 조정" 안내 금지).
- **실행 종료 데이터 품질 자가점검(2026-09-28):** ③순위 최종 시점(`track_ranks_stage` 반자동·자동 양경로)에 `workbook.data_quality_summary`→`pipeline_ranks._log_quality_summary`가 run_log 에 **이상치 요약**을 남긴다(판매중인데 순위 공란=차단/미측정·pid 미확보 검색폴백·미매칭 vid없음). 로그의 `✅ 완료`가 가리는 불완전을 매 실행 즉시 가시화(소유자 원칙 [[verify-by-data-not-status]]: 완료 표시 아닌 데이터로 정상 판정). 읽기만·비치명. 핀 verify_offline[27].
- **반자동 대기 로직 개선:** 검색 간 대기를 `time.sleep`(비중단) → **`_interruptible_sleep`(중단 반응) + '검색 앞'으로 이동**(`_track_ranks_semi`의 `measured_any` 게이트) → 대기 중 '반자동 중지' 즉시 반응 + **첫 검색 전·마지막 검색 뒤 자투리 대기 제거**.
- **자동 순위 차단처리 버그 수정:** `rank._load_results`가 Akamai 챌린지 감지 시 던지는 `RankBlocked` 메시지가 **미정의 `url`** 을 참조해 `NameError`로 터지던 것 → `SEARCH_URL.format(q, page)`. 자동 순위경로 서킷브레이커가 차단 시 정상 동작(반자동은 이 함수 안 탐).
- **구글시트 `계정목록` 서식 개편:** 제목줄 **전체 열 동일색**(진한 청회색 B7C9E8·굵게)·사업자별 **밴드 8색**(중간채도·**웜↔쿨 교대**로 대비·행 전체 A~G 동일)·**판매중지(⛔) 행도 사업자 밴드색**(배경만·값/⛔/마케팅 D~F 보존, 사업자별 동일색 유지). `_MKT_FILL` 제거, `SyncPlan.discontinue`=(grid,계정ID). 상세=`designs/GSHEET_UNIFIED.md` Phase3a.
- **🔄 정책 변경 — 실제 상호작용 재현 허용(2026-09-14 소유자 지시, "중요·지금부터 허용"):** 이전 "행동 위장(마우스/스크롤/체류시간) 금지"(2026-09-10)를 **철회**. 근거=타이핑(trusted 키이벤트)이 붙여넣기 대비 실측 통과(§4.8), 상호작용 진짜성이 변수일 수 있음(마우스/스크롤 효과는 미검증). **허용 범위 = 실제 브라우저의 실제 입력**(CDP `Input` 마우스 이동·휠 스크롤·실제 페이지 네비 = 타이핑과 동일 계열, 정상 입력 재현). ⚠ 도입 시 **깨끗한 IP(핫스팟) A/B로 실효성 먼저 검증**·위탁계정 정지 위험 유의(효과 가정 금지). **지문/TLS 위조(UA·sec-ch-ua 위장·JA3·`_abck` 재생, §148)는 하드 금지 아님·소유자 판단(2026-09-14 정정)** — 자기 상품 순위 확인은 위법 아님. 단 정직한 실무 조언(소유자 보호): Akamai가 지문 불일치를 가장 잘 잡아 **위탁계정 밴 위험 최대**(샵마인도 미사용) → 안전·유효한 것부터 하고, 필요 시 비핵심 컨텍스트 테스트+협의로 신중히. 상세=메모리 [[rank-antiblock-circuit-breaker]].
- **실행 모드 3택 재정의(소유자 지시 2026-09-14):** ①**이어서 하기**(기본·resume: 오늘 진행분 이어서·완료계정 건너뜀 / 없으면 오늘 컬럼 추가) ②**오늘 처음(다시) 하기**(신규 `redo_today`: `carry_forward`로 어제까지·키워드 동결은 유지하되 **오늘 컬럼 값·판매수집 완료스탬프를 초기화**하고 전 계정을 오늘분 처음부터 재수집 — `workbook.reset_date_column(col_label)`+`clear_sales_stamps`) ③**전체 새로 시작**(carry_forward=False: 마스터 백업 후 빈 통계). ⚠ 옛 "처음부터=새 통계"가 ②로 오해되던 것을 3택으로 분리. UI(app_qt·app.py)·`run_full(redo_today=)` 배선. ⚠ reset은 **일자 라벨**(`ensure_date`와 동일 문자열)로 매칭(ISO 아님).
- **① 판매수집 반자동(소유자 지시 2026-09-14):** ③ 반자동처럼 **보이는 신뢰 창에서 로그인+수집**. `run_full(sales_semi=True)`→2차 패스 `_login_and_discover(semi=True)`가 `offscreen=False`(창 처음부터 보임)+`unattended=False`(사람이 2차인증/직접로그인). 무인 오프스크린 자동로그인이 Akamai에 막히는 것을 피함(사무실 권장·2차인증은 사람). UI 버튼 "① 판매수집(반자동)"(`sales_semi_btn`, keywords_off=True+sales_semi=True). 판매데이터는 인증 API라 차단무관이므로 반자동의 이점은 **로그인 성공률**에 있음.

## 0-1. 최신 반영 요약 (2026-09-13 — 재실행 멱등·vid 보강·순위 폴백)

- **재실행 멱등(판매수집 스킵):** `run_full` 이 계정 수집 완료 시 워크북 숨김시트 `_계정정보`에 **"오늘(일자라벨) 판매수집 완료" 스탬프**를 남긴다(`workbook.mark_sales_collected`/`has_sales`/`sales_collected_on`). 같은 날 재실행 시 스탬프 있는 계정은 **로그인·수집 생략**(위탁계정 재로그인 최소화·IP 보호). 진행파일이 지워져도 마스터에 영속. 날짜가 바뀌면 스탬프 불일치로 자동 재수집. 판매지표는 0/공란도 정상이라 **값으로 판정 불가 → 명시 스탬프**로 판정. 판매 스킵 계정의 키워드 미보유분은 로그인 없이 보완(`_select_keywords_for_skipped`), 순위 미기입분은 다음 ③ 반자동 순위 실행이 이어서 채운다(offscreen 백필은 폐기·삭제).
- **vid 보강 = 당일 판매0 상품도 vid 확보(기존 판매분석·재고 API만, 카탈로그 API 미도입):** `vi-detail-search`(판매분석)는 조회기간에 **조회/방문/판매가 있은 상품만** 반환한다(캡처 실증: `sold=0`이어도 `views>0`이면 vid 포함). ∴ **당일(D-1) 완전 무활동 상품은 vid 없음.** 정책(사용자 확정 2026-09-13): ①당일 판매정보 있으면 그대로 vid+지표 ②대장에 있는데 당일 미매칭이면 **최근 `SALES_VID_WINDOW_DAYS`(=30)일 판매분석**으로 vid 확보 ③**30일 조회분 지표는 반영 금지**(지표는 당일 것만) ④**그로스는 재고 API(`inventory-health-dashboard`)로 vid+상품명 확보**(판매 무관, `creturnConfigViewDto.productName`). 구현: `collector.fetch_sales_roster`(vid·상품명 roster)·`_parse_inventory_roster`·`fetch_inventory→(수량, vid→상품명)`, ~~`product_match.augment_unmatched`~~(D-009 삭제 — 색상 필터 없이 전 옵션을 붙여 봄날 실버 섞임) → `pipeline_sales._roster_candidates`(**상품조회 실패일에만** 재고/30일 roster 를 AI 매칭 후보로 추가·이미 있는 vid 제외), `_roster_from_names`.
- ~~**③ 노출순위 매칭 폴백:** vid 없으면 상품명(부분일치) 폴백~~ → **D-030(2026-10-10): VID 정확 매칭만·VID 없음 = ❌오류(순위 검색 안 함·종료 요약 'VID 없음 N')**.
- **상태 라벨:** 계정목록 상태 `마케팅중`→`체험단중`(체험단 헤더와 일관).
- **검색어·로그인 입력 = 사람 타이핑(붙여넣기 금지):** Akamai가 붙여넣기(비신뢰 input)를 차단 → **한 글자씩 실제 키보드**(한글=CDP IME 자모 조합·물리키 code·랜덤 간격+망설임/긴멈춤, 영문=키입력). 검색·로그인 공용. **상세=§4.8**(핵심 차단회피 로직).

## 0. 최신 반영 요약 (2026-09-04)

이 문서의 일부 옛 서술(§4의 storage_state·session.py, §5.1 일자루프, §9의 mapping.py 등)은
아래로 대체·갱신되었다. 최신 확정 사항:

- **실행 구조 = 계정단위 end-to-end + 이어서 하기.** `run_full` 이 계정마다 [로그인→판매분석 발견·지표→
  키워드→순위]를 완결하고 다음 계정으로. 통합 엑셀 1개에 누적하며 계정마다 중간 저장. 진행 중엔
  `output/쿠팡데이타분석_진행중.xlsx`(+`.json`)에 저장, 완료 시 타임스탬프 최종본으로 rename.
  재개 시 완료 계정 건너뛰고 미완료는 키워드 재사용 + 이미 조회한 순위 건너뛰기.
- **세션 모델 정정:** `storage_state`/`session.py`/쿠키주입 **폐지**. 계정별 **영속 Chrome 프로필**
  (`data/profiles/{계정ID}`) 재사용 + `authenticated()`(윙 대시보드 URL + `KEYCLOAK_IDENTITY` 쿠키) 판정.
  쿠키주입 새 브라우저는 Akamai 403 → **수집은 사람이 로그인한 그 세션**에서만(불변).
- **키워드 = AI 앵커+판정(OpenAI ChatGPT).** `title_seeds` 토큰 폴백 폐지. AI 키 없으면 `KeywordAIError`
  로 중단. 상세는 KEYWORD_SELECTION.md. AI 제공자는 **Claude→OpenAI 전환**(credstore `__openai__`).
- **경쟁강도 = ⛔소스 소멸**(네이버쇼핑 검색 API가 2026-07-31 종료 → `kw_shopping` 죽은 엔드포인트). 현재 선정은 수요순만(경쟁강도 공란), 대안=쿠팡 총상품수 보류.
- **상품명 추천**(`kw_ai.recommend_title`): 선정 키워드로 검색 최적화 상품명 생성(SEO 규칙).
- **출력 부가 지표:** 노출순위 키워드마다 `월검색량·모바일비중·상품수·경쟁강도` 행 추가(참고용).
- **노출순위 PC·모바일 분리(2026-09-05):** 지표를 `노출순위(PC)` + `노출순위(모바일)` 두 행으로 기록.
  순위 조회는 `warmup`에서 쿠키를 비운 **시크릿(비개인화) 상태**, 모바일은 CDP 기기 에뮬레이션.
  ⚠️ 쿠팡 모바일 검색 DOM(선택자)이 PC와 다르면 모바일이 미노출로 나올 수 있어 **모바일 페이지 1회 라이브 확인** 필요.
- **로그인 UX(2026-09-05):** 브라우저 기본 숨김(로그인/2차인증 필요 시에만 예고 후 표시), 완료 팝업 제거(로그 기록),
  실행 전 **그 프로필의 잔여 Chrome 자동 정리**(포트 미개방 방지), 판매데이터 없음=정상 처리, 세션 킵얼라이브(선택).
  ⚠️ **run_full 중첩 sync_playwright 버그 수정**: rank_browser 를 계정 loop 밖에서 열지 않고 로그인 브라우저가
  닫힌 뒤 계정마다 별도로 연다(Playwright 는 한 스레드에 sync 인스턴스 1개만 허용).
- **수집 고도화(완료):** 판매분석은 **로그인 세션 쿠키로 내부 웹 API(`vi-detail-search`) 직접 호출**이 이미 **주 수집 경로**(`collector.fetch_sales_details`, `x-xsrf-token` 필요), 엑셀 다운로드는 폴백. (ShopMine 실증 분석 결과 = .NET + Edge WebView2 임베디드
  Chromium + 세션영속 + 쿠키 직접 HTTP; 지문위조 아님 → 같은 계열로 우리도 채택 가능. 상세는 메모리
  `shopmine-architecture`.)
- **쿠팡 OpenAPI(참고):** 판매자별 HMAC 키(위탁이라 타계정 키 발급 불가) + **1키/판매자·2연동업체 불가**.
  매출/주문은 제공하나 **노출·방문자(트래픽) 미제공** → 트래픽 지표는 계속 Wing 세션 필요.

## 1. 목표

관리 대상 쿠팡 계정들의 판매·검색 지표를 **상품별 × 일자별**로 수집해,
"상품별 노출 및 판매 현황" 워크북(관리대장 `시트8` 스키마)을 **자동 생성·갱신**한다.
비개발자 담당자가 **각자 PC에서 실행하는 데스크톱 프로그램(.exe)** 으로 배포한다.

상품마다 일자별로 다음 4지표를 누적한다.

| 지표 | 정의 | 출처 | 입도 |
|---|---|---|---|
| 노출순위 | 비로그인 검색 시 광고 제외 오가닉 순위 | 쿠팡 검색 결과 스크래핑 (Q2) | 상품 × 키워드 |
| 노출건수 | 판매분석의 **조회** | 쿠팡 윙 판매분석 (Q1) | 상품 |
| 판매건수 | 판매분석의 **판매량** | 쿠팡 윙 판매분석 (Q1) | 상품 |
| 방문자건수 | 판매분석의 **방문자** | 쿠팡 윙 판매분석 (Q1) | 상품 |

## 2. 파일 구조

### 2.1 입력 — 계정·상품 분석용 엑셀 (공유, 비번 없음)

`쿠팡 계정과 등록 상품리스트(분석용).xlsx` / Sheet1. 헤더 행0, 데이터 행1+.

| 헤더 | 필수 | 용도 |
|---|---|---|
| 대표자명 | 필수 | 검증·그룹 (여러 계정이 한 대표자 소속 가능) |
| 사업자명 | 필수 | 검증·라벨 |
| 계정아이디 | 필수 | 로그인 ID / 계정 블록 시작 마커 |
| 상품명 | 필수 | 추적 대상 상품 |

**⚠️ 정정(현재 구현):** 실제 관리대장엔 옵션/vendorItemId/productId 컬럼이 **없고, 입력 파서도 이를 파싱하지 않는다**(`input_list._parse_grid`; 사문화돼 있던 옵션행 파싱 분기는 2026-09-27 물리 삭제). **가져오는 값=사업자·계정아이디·상품명(필수 3개)**(대표자명 선택). **vid/pid는 입력이 아니라 라이브 판매수집에서 확보**(`collector.fetch_sales_details`/`fetch_sales_roster`). [[input-ledger-format]]
**계층:** 대표자명(1) → 사업자명·계정아이디(N) → 상품명(N). 관리대장은 계정식별열이 상품행에 세로병합 → **빈 계정칸=상속**으로 그룹핑.
**대장 중복 상품 정책(2026-09-20 소유자):** 한 계정에 **같은 상품명이 2줄 이상**이면 담당자 오입력으로 보고 **첫 줄만 추적**(나머지 중복 줄 제거·`struck` 경고 로그). 정체성 키=공백정리 상품명(앞뒤·중간 연속공백 무시·대소문자 유지). `_parse_grid` 말미에서 계정별 dedup(파일·구글시트 공용). 근거=쿠팡엔 1개인데 대장 2줄이면 1줄만 매칭되고 나머지는 공란 미매칭으로 남던 문제(알부민 사례).
**여러 줄 상품명 = 첫 줄만(Cause C·2026-09-27):** 담당자가 **한 셀 안에** `상품명\n\n(노출명 전체)`처럼 여러 줄로 입력하면(실측 비엔케이 손목/근막마사지기·브릿지웍스) 개행 포함 문자열이 정체성 키를 오염시켜 **대장명 블록+노출명 블록 중복**이 생기고 관리대장↔결과 계정목록이 어긋난다. → `_parse_grid`가 `if "\n" in prod: prod = prod.split("\n")[0].strip()`로 **첫 줄(담당자 상품명)만** 채택(products·`ledger_products` 공통). 기존 잔재 중복 블록은 다음 실행 reconcile(줄 사라짐=완전삭제)로 자동 정리. 핀 verify_offline[C].
**순위 매칭:** 라이브 확보한 vendorItemId(앵커)로 정확 매칭만(D-030 — VID 없음=❌오류, 상품명 폴백 폐지).
**비밀번호는 결과물에 없다(입력 관리대장에만·DPAPI로 이관).**

### 2.2 자격증명 파일 + 로컬 저장소 (PC별, 비공유) — 파일 기반 자동로그인

- **자격증명 파일(로컬):** `계정아이디 | 비밀번호` (+선택 `대표자명`/`사업자명`)를 담은 별도 엑셀.
  공유 분석용 파일과 분리, 담당자 PC에만 둔다. 도구가 읽어 **자동 로그인**에 사용.
  → **매 실행 로그인 창을 띄우지 않는다.** (사용자 요구)
- **암호화 저장(권장):** 최초 1회 자격증명 파일을 읽어 비번을 **DPAPI 암호화 저장**(credstore).
  이후 저장소만으로 동작 → 평문 파일을 지워도 됨. (파일 직접 읽기 모드도 지원)
- 로그인 창은 **CAPTCHA/로그인 실패 시에만** 예외적으로 표시(§4).
- 비번은 공유 파일·출력·git 어디에도 쓰지 않는다. 계정 매칭 키 = `계정아이디`(입력 파일과 동일).

### 2.3 출력 — 생성 워크북 "상품별 노출 및 판매 현황"

도구가 입력 파일에서 **상품 행을 자동 시드**해 생성/갱신. 관리대장 `시트8` 스키마를 준용하되,
**계정 식별 컬럼을 추가**한다(같은 상품명이 여러 계정에 있을 수 있어 계정별 분리 필요).

| col | 헤더 | 용도 |
|---|---|---|
| A | 사업자명 | 계정 구분 키 (같은 상품명 계정별 분리) |
| B | 상품명 | 상품 블록 시작(빈 행은 직전 상품 소속) |
| C | 키워드 | 노출순위 검색 키워드 (판매분석 행은 공란) |
| D | 옵션 | 옵션명(색상 등). 단일/통합이면 공란 |
| E | 지표 | `노출순위`/`노출건수`/`판매건수`/`방문자건수` |
| F+ | 일자 컬럼 | 헤더가 날짜. 해당 일자 값 기록 |

행 키 = **(사업자명, 상품명, 키워드, 옵션, 지표)**.

**상품 블록 구성(옵션 단위):**
- **노출순위** = **키워드별 × 옵션별** 1행 (키워드로 묶고 그 아래 옵션별 순위). 키워드 1회 검색으로 옵션들 순위 동시 산출.
- **판매분석** = **옵션별** `노출건수`+`판매건수`+`방문자건수` (판매분석 리포트가 옵션ID 단위).
- 옵션이 검색에서 각각 노출되면 옵션별 순위/판매가 따로, 통합 1카드면 단일 옵션(라벨 "")으로 1행.

**블록 헤더 레이아웃 재구성 v4(소유자 확정 2026-09-24 · ✅구현 완료 2026-09-25 — 오프라인 검증 통과·⚠라이브 확인 남음):** 좌측 `A:B`를 **라벨 칸**(`G`가 지표 라벨인 것과 대칭)으로 바꿔 우측 지표 7줄과 정렬한다. `A:B` 라벨 = 상품명(2줄 세로병합)·VID·판매방식·로켓그로스(3줄 세로병합), `C:F` = 값. 로켓그로스 3줄 = ①`쿠팡 등록 로켓그로스 판매일 : {판매일}` ②`그로스요청일자 : {요청일자} · 출고일 : {출고일}` ③`요청수량 : {n} · 작업수량 : {n} · 박스 : {n} · 파레트 : {n}`. 판매자배송(개인·6줄)은 로켓그로스 3줄 생략. **VID는 상품명과 분리된 줄**(소유자 A안) → vid 저장을 헤더 이름칸 → 숨김 메타시트 `_상품ID` **col3**로 이전(2026-09-20 "vid=헤더셀" 되돌림·옛 마스터는 `_reindex`가 헤더 'VID :' 꼬리서 폴백 마이그레이션·`apply_style`이 `_migrate_vids_to_meta`로 col3 영속). **판매방식=A열→메타 col11**(`product_kind`, 표시 전용). `_display_name`=상품명만. 배경색=**좌측 라벨 칸에 상품군 색(살구↔민트 교대)**·지표 라벨(G)=연파랑. 좌측 라벨 칸 폭(A7+B7=14)=지표 라벨 칸(G14) 통일·C:F 값 칸 재배분. 키워드 소헤더의 사업자명(A) 제거→**키워드명 C→A열(병합 앵커)로 이전·A~E 좌측 확장**(비앵커 저장 유실 방지). 목차 복귀 링크 문구=`👈 계정목록으로 이동`. 구현=`workbook._v4_layout`/`_v4_values`·`_style_metric_rows`·`_style_block_edges`·`input_list._inbound_summary`(2줄). 핀=pin_apply_style S1·S2·verify_offline[7][12]. 커밋 3단계(ed313fc·79d7290·+키워드). SSOT=메모 `handoff-block-layout-redesign`.

**일자 컬럼(확정 2026-09-16 — 연속화 · 칸 날짜 = 판매일로 변경 2026-11-19 D-368·D-369):**
- **정렬 = 내림차순, 최신 날짜 = 맨 왼쪽 H열(소유자 2026-09-23).** 틀고정이 `H2`(A~G·1행 고정)라 **최신 날짜가 스크롤 없이 항상 보이고**, 오래된 날짜만 오른쪽으로 밀려 스크롤로 봄. `normalize_date_columns`가 first~last 연속일을 만든 뒤 **역순(reverse)**으로 H부터 기록. `latest_date`·`product_latest_date`는 물리 컬럼 위치가 아니라 **날짜값 기준**으로 최신을 고른다(정렬 방향 무관). 기존(오름차순) 마스터는 다음 저장 때 normalize가 최신-왼쪽으로 재정렬(값은 날짜 매칭 이식·유실0·앞으로만).
- **라벨 형식 = 년도 없는 '월.일'(예 09.16), 당분간**(사용자 요청 2026-09-16). `col_label`·`ensure_date` 갭필·`normalize_date_columns` 모두 `%m.%d`, `_parse_date`가 `%m.%d`도 해석. 기존 `yy.mm.dd`도 normalize가 날짜로 매칭해 재포맷(값 유실0). **연말/연초 경계 처리(2026-09-23)**: `_parse_date`가 년도 없는 '월.일'을 **오늘과 가장 가까운 해**로 해석(`_nearest_year` — 1월에 만난 '12.30'=작년 12월)해 정규화가 1월~12월 ~363칸으로 폭발하는 것을 막는다. 또 같은 날짜가 옛/신 라벨 **두 컬럼으로 공존**하면 `_rebuild_date_grid`가 **가장 최근(높은 컬럼) 비어있지 않은 값**을 보존(첫 컬럼만 보던 옛 로직은 오늘 값 유실).
- **컬럼 라벨 = 판매 기준일 D**(D-368 · 2026-11-19 — 그 전엔 실행날짜). 00:10 실행이어도 칸 = 전날(`pipeline_paths.run_day_column`) · 판매 = 그 칸 날짜 하루 · **순위·재고·판매가·판매상태 = 실행(D+1 새벽) 때 잰 값을 같은 D 칸에**. UI `_run_dates()`·`column_dates(L)` = (L, L, L). 지난 칸 순위 보충·순위 묶음 갱신도 '실행일 → 전날 칸'. 옛 기준(칸 = 판매일+1) 마스터는 새 판 첫 실행 때 `date_basis.ensure_sales_date_basis`가 1회 하루 당김(백업 먼저 · 숨긴 `_날짜기준` 표시 + 판매분석_일별 대조로 두 번 당김 방지 · D-369).
- **날짜 지정 실행(D-016·2026-10-10)**: UI '날짜 지정'(YYYY-MM-DD 하나) = **그 날짜 칸**을 채운다 — 판매=그 날짜(칸 = 판매일 · `pipeline.column_dates` · D-368), 노출순위=**지금 측정한 값**을 그 칸에(`track_ranks_stage(date_label=)`·`_rank_date`), **빈 칸만**(판매=칸별 수집 이력 `_수집스탬프` 3열·순위=`is_rank_filled`). 오늘 다른 날짜로 진행하던 작업은 이어받지 않음(`plan_run_mode(designated=True)`). '오늘' 실행·무인은 기존대로. 날짜 넘긴 중단 작업은 다음 날 새 작업(진행분은 오늘 시작분만 이어받음).
- **새벽 넘겨도 시작일 기준**: `date_label`은 실행 시작 시점에 한 번 정해지고 진행중 파일(`date_label`)에 저장돼, 자정 지나 이어서/재부팅 재개해도 **시작 때 정한 칸(판매일) 유지**.
- **미실행/중단 날짜 = 날짜만 표기·값 공란**: 컬럼은 시트별 **첫 추적일~마지막일 사이 모든 달력일을 연속**으로 유지(`workbook.normalize_date_columns`, `apply_style` 저장 때마다 멱등 적용). 앞으로 실행 시 직전 최신일보다 하루 넘게 뒤면 그 사이 빠진 날을 **빈 컬럼**으로 자동 생성(`ensure_date` 갭필). 값·순위는 (행,날짜)로 보존돼 이동·유실 없음. ⚠ 신규 계정은 첫 추적일 이전으로 소급 안 함. ⚠ 과거 D-1 라벨 컬럼은 재라벨하지 않음(앞으로만 실행날짜 규칙) → 전환 경계에 빈 하루가 생길 수 있음(정상).

**판매상태 불일치 경고(확정 2026-09-17):** 관리대장과 쿠팡 실제 판매상태가 어긋나면 담당자가 정정하도록 결과파일에 표시한다.
- **판정:** 그 상품이 결과파일에서 **판매중지(대장에서 빠짐 = `is_discontinued`)** 인데, 쿠팡 실제 판매상태가 **판매중/부분판매중**이면 불일치.
- **쿠팡 상태 출처 = 상품조회/수정 `productStatus`(전 상품·판매자배송 포함)** — 화면 판매/승인상태와 일치(라이브 다계정 검증 2026-09-20). collector `sale_status_of`(ON_SALE→판매중·PARTIAL_ON_SALE→부분판매중·SUSPENDED/DRAFT/REJECTED→판매중지)·`sale_status_by_vid`→`{vid: 판매상태}`. 상품조회 실패 시 **폴백=RFM `isSaleSuspended`(bool·로켓그로스만)**. `_login_and_discover`가 이 맵을 4번째로 반환. ①판매수집 로그인 세션에서만 확보(②③엔 없음). ⚠계정 전체 SUSPENDED 가능(제한계정 wellbing1107) — 필드 정상.
- **상품단위 판정:** `workbook.apply_sale_status(biz, status_by_vid)` — 값 문자열(productStatus)·bool(RFM 폴백; True=판매중지·False=판매중) 둘 다 수용 → **마스터 전체 블록에 vid로 대조**: 블록 옵션(vid) 중 상태맵에 있는 것들 전부 판매중지=`판매중지`·전부 판매중=`판매중`·섞임=`부분판매중`·없음=미상(생략). 숨김시트 `_상품ID` 7열 저장. `_finish`가 계정마다 1회 호출.
- **표시:** `apply_style`이 판매중지 소헤더행(G=`⛔ 판매중지`)의 **최신(맨 오른쪽) 날짜칸**에 `판매중`을 **진한 적색(C00000)·굵게** 렌더(멱등). 구글시트 미러링으로 결과시트에도 반영.
- ✅ **판매자배송(개인) 상품 커버:** productStatus 는 NORMAL 포함 전상품 판매상태를 줘 판매자배송 상품도 경고 커버(옛 RFM-only 한계 해소).

**파일명·저장(확정):** 새로 만들 때 `쿠팡데이타분석_yymmdd_시분초.xlsx`.
**이어쓰기/신규(확정):** 실행 시작 시 기존 출력 파일이 있으면 **"이어서 기록할지"를 사용자에게 묻는다**.
- 이어쓰기 → 선택한(또는 최신) 파일을 열어 해당 기간 일자 컬럼을 갱신/추가
- 새로 만들기 → 새 타임스탬프 파일 생성
**실패 표기(확정):** 로그인 실패 / 상품 미발견 / 검색 미노출 셀은 **공란**으로 둔다.
**실행 로그(확정):** 계정별 성공/실패·수집 건수·오류를 **로그 파일**로 남긴다(`data/logs/`).

## 3. 지표 매핑 (상품별 리포트 컬럼 기준, 확정)

상품별 리포트(`SELLER_INSIGHTS_VENDOR_ITEM_METRICS`) 컬럼:
`옵션ID, 옵션명, 상품명, 등록상품ID, 카테고리, 판매방식, 매출, 주문, 판매량, 방문자, 조회, 장바구니, ...`

- `노출건수`=**조회**, `판매건수`=**판매량**, `방문자건수`=**방문자**
- `노출순위` = 검색결과 광고 제외 오가닉 순번 (미노출 표기 §8-E)
- 매칭 키: `상품명`/`등록상품ID`/`옵션ID`

## 4. 로그인·세션 정책 (🔒 고정 — 변경 금지, 2026-09-05 라이브 검증)

> 이 절은 **정책으로 고정**한다. 아래 방식(실제 Chrome 자동입력 + 세션 영속)만 허용하며,
> §4.6의 금지 방식(HTTP 위장 로그인 등)으로 **되돌리지 말 것**. 코드가 이 절과 어긋나면 코드가 틀린 것이다.

### 4.1 원칙 (허용/금지 — 절대)
- ✅ **실제 Google Chrome + CDP(`WingBrowser`) 만으로 로그인**한다. 계정별 **영속 프로필**(`data/profiles/{계정ID}`)을 재사용한다.
- ✅ **자동입력**: 저장된 ID/비번을 로그인 폼에 자동 채우고 제출(`autofill_login`). 로그인 폼은 **xauth.coupang.com Keycloak 표준 폼**.
- ⛔ **지문 위조(UA/sec-ch-ua/Sec-Fetch 위장)·JA3/TLS 조작·Akamai `_abck` 재생 등 봇탐지 우회 금지.**
- ⛔ **`requests` 등 비브라우저 HTTP 로 Keycloak 폼-POST 로그인 금지**(§4.6). 실제로도 Akamai 차단으로 불가.
- ⛔ **2차 인증(휴대폰 인증번호)·CAPTCHA 는 도구가 풀지 않는다.** 사람이 창에서 처리(수동).
- 계정 **순차 처리 + 랜덤 지연.** 자격증명은 credstore(DPAPI) 밖으로 복사·로그·출력 금지.

### 4.2 로그인 완료 판정 (🔒 고정)
`WingBrowser.authenticated()` = **윙 대시보드 URL 도달(xauth/sso 아님) AND `KEYCLOAK_IDENTITY` 쿠키** — **둘 다** 만족.
- `seller-uid` 쿠키는 로그인 폼 단계에도 있어 **단독 판정 금지**(과거 오판 버그). URL 단독 판정도 금지(전환 중 transient).
- 세션이 실제 수집에 유효한지의 **궁극 판정은 `discover()`의 데이터 로드 성공**(만료면 실패→그 계정만 건너뜀).

### 4.3 로그인 상태머신 (계정 1개, `_login_and_discover`)
프로필을 재사용해 **창을 숨긴 채(offscreen)** 연다. 순서:
1. `goto(WING_URL)` → `authenticated()` **참이면 로그인 생략**(창 한 번도 안 뜸, 세션 재사용).
2. 거짓이면 **숨긴 채 자동입력**(`autofill_login`) 후 `wait_for_login`으로 대기.
3. `wait_for_login`이 화면을 **분류(`classify_login`)**: `success`/`error`/`blocked`/`akamai`/`otp`/`form`/`transition`.
   - `success` → 완료(True).
   - `error`(#input-error: 비번오류·계정잠금·90일휴면·OTP5회잠금) → **2회 확인 후 즉시 중단 + 증거 스냅샷**(자동 재시도 금지 = 계정잠금 방지).
   - `blocked`(Akamai Access Denied)·`akamai`·`otp`·`form 지속` → **사람 조작 필요**: 이때만 `on_need_user`로 **창을 예고 후 표시**(`show()`), 사람이 2차인증/직접 로그인.
4. 완료 후 **다시 숨김**(`hide()`) → 같은 세션에서 즉시 `discover()`.
- **창 표시 원칙(🔒):** 기본 숨김. **자동입력만으로 되면 창이 전혀 안 뜬다.** 2차인증 등 사람이 꼭 필요할 때만, **로그로 미리 안내한 뒤** 표시(갑작스러운 창 금지).

### 4.4 세션 영속·재사용 (🔒 고정)
- 세션 재사용 = **계정별 영속 Chrome 프로필**(`data/profiles/{계정}` 재사용·`authenticated()`로 판정). 세션 3요소+쿠키를 따로 저장하던 `SessionStore`·`wing_session`은 저장만 하고 읽는 곳이 없어 **삭제**(D-022 B3, 2026-10-10).
- 세션 킵얼라이브(`session_keepalive`)는 **구현돼 있지 않다**(코드·git 기록 없음 — 낡은 설계 문단 정리, D-022 B7 2026-10-10). 쿠팡 세션은 하루 안에 만료되므로 매 실행이 계정 프로필로 로그인 판정 후 필요하면 로그인한다.

### 4.5 브라우저 안전장치 (🔒 고정 — 과거 버그 재발 금지)
- **잔여 Chrome 자동 정리**: 실행 직전 그 프로필을 쓰는 잔여 Chrome 만 종료(`_kill_profile_chrome`). 안 하면 프로필 잠금→디버깅 포트 미개방으로 실패.
- **포트**: `port=None`→`_free_port()`(로그인마다 빈 포트). `_connect_cdp` 6회 재시도. 포트 미개방 시 명확한 안내.
- **프로세스 정리**: `__exit__`→`_kill_tree()`(좀비 Chrome 방지).
- **복원창 억제** 플래그, 로그인 창은 `_center_pos`(표시할 때만).
- **중첩 금지(🔒)**: Playwright sync 는 한 스레드에 인스턴스 1개만 허용 → **rank_browser(순위용)를 로그인 브라우저와 동시에 열지 않는다.** 로그인 브라우저가 닫힌 뒤 계정마다 순위 브라우저를 별도로 연다.

### 4.6 ⛔ 금지·거부된 대안 (도입 금지)
- **HTTP 폼-POST 로그인(`http_login.py` 방식)**: `requests`로 Keycloak `login-actions/authenticate` 에 위장 헤더로 제출 + `_abck` 재생. **정책 위반(지문위조)이며, 라이브에서 실제 Chrome 제출조차 Akamai Access Denied(2026-09-03)** 였으므로 순수 HTTP 는 더 확실히 차단됨 → **기술적으로도 불가.** 파일이 남아 있어도 파이프라인에 연결하지 말 것.
- **offscreen 자동 순위검색(공개 SERP 직접 fetch/네비게이션)**: 라이브 실증(2026-09-15) 같은 warm IP에서 **0/237 전멸**(응답 23~59s→cooldown 2회 초과 당일중지). 실효성 없음 + IP만 태움 → **폐기.** 쿠팡 순위는 **반자동(visible 자동타이핑)만**(§5.2). `_backfill_ranks`/`_measure_unfilled_once`/`_count_unfilled_ranks`는 **폐기·물리 삭제**(2026-09-26·코드에서 완전 제거). ②키워드 선정의 **노출측정**(offscreen 공개검색으로 실노출 재기)도 전체실행에서 제외(단 쿠팡 자동완성=연관검색어는 유지 — full 검색이 아니라 가벼운 추천어).
- ShopMine 실행·의존, 세션 프로세스메모리 덤프.

### 4.7 검증된 사실 (라이브)
- 2026-09-05: **자동입력 로그인이 창 없이(숨김) + 2차인증 없이 성공** 확인(`✅ 로그인 완료`). 판매상품 없는 계정은 `판매분석 데이터 없음 — 정상`으로 처리(오류 아님).
- 2차인증은 **위치/환경 기반 조건부(step-up)** — 신뢰 환경은 없이 통과, 낯선 환경은 요구(그때만 창 표시). 인증번호 5회 오류 시 계정 잠금 → 자동 재시도 금지(§4.3 error 즉시중단).

### 4.8 검색어·로그인 입력 = 사람 타이핑(붙여넣기 금지, 차단 회피 — 🔒 2026-09-13 실측 고정)

> **원인(실측):** 쿠팡 Akamai는 **붙여넣기/즉시 채움**(value setter·`fill` = `isTrusted=false` input, keydown 없음)을
> 짧은 쿼리로 감지해 **차단**하고, **실제 키보드로 한 글자씩** 친 신뢰 키이벤트 입력만 통과시킨다.
> 그래서 **쿠팡 검색어(③ 자동·반자동)와 로그인 입력을 모두 사람 타이핑으로 통일**한다.
> 구현: `human_typing.type_focused` (← `rank.human_type_query` ← ③ 검색 경로·로그인 자동입력 공용). 지문위조 아님(정상 입력 재현).

- **한글 = CDP IME 자모 단위 조합**: 자모마다 `keyCode 229`(Process) keydown + **2벌식 자모→물리키 `code`** 부여 +
  `Input.imeSetComposition`(조합 텍스트 갱신 = `compositionupdate`, trusted) → 완성 시 `Input.insertText` 커밋(`compositionend`).
  실제 IME 타이핑과 같은 이벤트열(keydown 229 · compositionstart/update/end · input)을 낸다.
- **영문/숫자/기호 = `page.keyboard.type(ch)`**(신뢰 keydown/keypress/keyup).
- **글자(자모)마다 미세 랜덤 간격**(사람 리듬): `TYPE_KEY_DELAY_MIN~MAX`(0.14~0.38s, 평균 ~0.26s = 초중급 3~4타/초)
  \+ 확률적 **망설임**(`TYPE_HESITATE_PROB`=0.22 → +0.25~0.75s) + 드문 **긴 멈춤**(`TYPE_LONGPAUSE_PROB`=0.05 → +0.8~1.6s).
- **조합 커밋 단위 스위치**(`TYPE_JAMO_COMMIT_MODE`): `"eojeol"`(기본 — 어절 전체를 한 조합으로 이어 끝에 1회 커밋 →
  `compositionend`[isTrusted=false, CDP 한계] 빈도↓) vs `"syllable"`(음절마다 커밋 = 실제 IME 구조에 가까우나 compositionend[F] 다수).
  탐지 로직 미지 → **핫스팟 A/B 비교용** 스위치(값 조정은 config 수동).
- **입력 후 실행(Enter) 전 사람 멈춤**(`config.type_dwell` = 글자수×`TYPE_DWELL_PER_CHAR_SEC`(1.0) + `TYPE_DWELL_BASE_SEC`(2.0)
  = '글자수+2초'): 채우자마자 제출=봇 패턴 회피(사용자 관찰).
- **폴백 안전**: `TYPE_JAMO_IME=True`(자모 IME) → 값 검증 실패 시 음절 단위 신뢰 키입력 → 그래도 실패면 URL 폴백([rank.human_type_query]).
  compositionend만 isTrusted=false(CDP 한계), 자모 keydown·compositionupdate는 trusted. 한글 keydown이 막히면 이 CDP IME가 유일 경로.
- 관련 커밋(구현 순): `69ae85b`(붙여넣기 폐지→타이핑) → `ed1665c`(CDP IME 자모조합·로그인 동일) → `7165852`(초중급 속도·조합 keydown 물리키 code) → `aee1b9d`(어절 단위 커밋) → `70426e3`(어절/음절 커밋 스위치).

## 5. 파이프라인

### 5.1 Q1 — 판매분석 수집 (계정별)

**리포트 입도(확인됨):** 상품별=상품별이나 **기간 합계**, 기간별=일자별이나 **전상품 합계**.
∴ "상품별 × 일자별"은 어느 리포트에도 없음 → **상품별 리포트를 "하루 단위 기간"으로 다운로드**하고 일자 반복.

1. 세션 확보 + 대상 검증(§4) → 판매분석 이동
2. 일자 `d`에 기간 `d~d` 설정 → **상품별 판매 다운로드**
3. 상품(옵션)별 `조회/판매량/방문자` 추출, **상품 단위 합산**(§8-C)
4. 입력 파일 `상품명` ↔ 리포트 상품 매칭
5. 출력 워크북의 해당 상품 지표 행 × 일자 `d` 컬럼 기록
6. (백필) 기간 내 모든 일자 반복
- 최적화: 내부 API가 상품+일자 동시 집계 지원 시 단일 호출로 대체(§8-A)

### 5.2 Q2 — 검색 순위 추적 (비로그인) — **🔒 반자동(visible 자동타이핑)만, offscreen 자동 폐기(2026-09-15 정책 고정)**

> **정책:** 쿠팡 순위 측정은 **보이는 신뢰 창에서 앱이 키워드를 한 글자씩 자동 타이핑+Enter**(autosubmit)하고
> 화면(SERP)만 읽어 순위를 산출한다(③ 반자동). **offscreen에서 SERP를 직접 fetch/네비게이션하는 자동 경로는
> 폐기**(§4.6). 근거=라이브 실증(2026-09-15): 같은 warm IP에서 **offscreen 자동 0/237 전멸(응답 23~59s→당일중지)
> vs visible 자동타이핑 237/237 완주**. Akamai는 "어떻게 검색하느냐(신뢰 키입력·실제 창)"에 민감하다.

1. 출력 워크북에서 (상품, 키워드) 로드 — **이미 채워진 순위 셀은 건너뜀**(중단 지점부터 이어서)
2. 보이는 창에서 키워드 **사람 타이핑(§4.8)+Enter** → SERP 읽기(우리가 URL fetch/네비를 하지 않아 차단이 안 생김)
   - **자동제출 이중 검색요청 방지(2026-10-02):** `_submit_search(browser, kw)`는 Enter 직후 **무조건** 버튼/폼 submit 폴백을 실행하지 않는다. Enter 후 URL q가 kw로 바뀌는지 `RANK_SUBMIT_CONFIRM_SEC`(기본 2.0s) 동안 확인해 **네비가 시작됐으면 폴백을 생략**(같은 쿼리 2회 제출 = IP 소모·차단 위험 제거). Enter가 폼을 못 넘긴 레이아웃일 때만(확인 실패) 버튼/폼 제출로 폴백. 자동 경로 `rank._await_query_navigated`와 동일한 '네비 확인' 패턴. 핀 `pin_submit_no_double_on_nav`·`pin_submit_fallback_on_no_nav`.
3. **광고 제외**, 배송타입 구분 없이 **통합 오가닉 순번**, **vendorItemId 앵커로 내 상품 매칭**(vid 없으면 상품명 폴백)
4. (상품, 키워드) `노출순위` 셀 × **최신 일자 컬럼** 기록. 검색한 페이지에서 못 찾으면 **"{센 개수}위밖"**(소유자 2026-09-23: 반자동은 로드된 페이지 1장만 읽으므로, 그 페이지에서 실제로 센 오가닉 개수를 써 '44위밖'·'59위밖'처럼 표기 — 다음 페이지로 넘어가야 한다는 뜻. `parse_serp_rank` 가 scanned 반환·`set_keyword_rank(scanned=)`. scanned 없으면 스캔상한 '50위밖' 폴백). ⚠차단/미측정은 여기 안 옴(공란=재측정, `_semi_on_miss`). 미발견='위밖'으로 채워 같은 날 재검색 안 함. 매칭 시 **계약상품명을 정확 노출명으로 갱신**(vid 앵커라 이름 바뀌어도 시계열 키 안정).

**야간 무인 멈춤 방지(2026-10-03):** ③ 반자동은 **보이는 창**을 쓰므로, 야간에 디스플레이가 꺼지면(전원옵션) 창 컴포지터가 멈춰 `browser.to_front()`(CDP `bring_to_front`)가 **타임아웃 없이 무한 대기**한다(실측: 22:31→08:25 약 10시간 멈춤·PC는 켜져 있었고 절전/부팅 이벤트 없음·같은 프로세스·로그 공백). Playwright sync 특성상 bring_to_front 자체에 타임아웃을 못 거므로, **실행 중 디스플레이/시스템 절전을 억제**(`power.keep_awake`=`SetThreadExecutionState ES_DISPLAY_REQUIRED`, WingBrowser 열림~닫힘에 연결)해 **조건 자체를 제거**한다. 운용 PC 전원옵션(디스플레이·절전 "안 함") 병행 권장.

**차단 회피·서킷브레이커(확정):**
- 검색 **사이** 사람속도 간격 `RANK_NAV_DELAY_MIN/MAX_SEC`(현재 45~75s, config.py만), **병렬 금지**.
- 차단 감지(`RANK_SEMI_AUTO_MAX_MISS=3` 연속 미감지 또는 차단 페이지) 시 **그 키워드는 뒤로 미루고 다음 키워드**(프록시면 새 IP·횟수 제한 없이 풀 회전) → 바퀴마다 남은 빈 칸만 다시(현행 = `docs/CURRENT_RULES.md` §2 · D-053). 30분 쿨다운·당일 중단 폐지(D-030, 2026-10-10).
- (옛 자동 경로 서킷브레이커 `RANK_COOLDOWN 900s·MAX2`는 백필 사문화로 현재 미사용.)

**전체실행 흐름(2026-09-15):** ①반자동 판매수집 → ②키워드 선정(**노출측정=offscreen 공개검색 없음**, 단 **쿠팡 자동완성=연관검색어는 사용**) → ③반자동 순위. **offscreen 전무.** UI `do_run_full` 조합(§0-0).

### 5.3 상세페이지 이미지 추출 (CDP attach, ad-hoc — 2026-09-15)

파이프라인과 **완전히 독립된** 업무용 보조 도구. 상품 상세페이지의 **대표/갤러리 + 상세설명 이미지만** 골라 저장.
필요할 때 **1건씩** 수동 작업(배치 아님). 모듈 `src/coupang_analytics/detail_images.py`.

- **🔒 방식 = A안 CDP attach(사용자 확정 2026-09-15)**: 앱이 **새 프로필로 코팡에 접근하면** 사무실 IP Akamai 가
  콜드 세션을 **Access Denied**(홈조차 차단, 라이브 실증)로 막는다. 유일하게 확실히 안 막히는 경로 =
  **사용자가 평소 쓰는 warm·로그인된 실제 Chrome 세션**. → 앱은 **브라우저를 띄우지 않는다**.
  사용자가 디버그포트(`--remote-debugging-port=9222`)로 띄운 자기 Chrome 에서 상품을 연다. 앱은 그 Chrome 에
  `extract_via_cdp()` 로 **붙어**(connect_over_cdp) 현재 상품 탭의 DOM만 읽고, 그 탭 세션 쿠키로 이미지만
  내려받는다(추가 네비 0·차단 0). 읽고 나면 `pw.stop()` 으로 **연결만 해제**(사용자 Chrome 은 유지).
  ⛔ 폐기: 앱이 새 프로필 WingBrowser 를 띄우고 홈 워밍업하는 방식(사무실 IP서 Access Denied).
- **무엇을 고르나(실측 2026-09-15)**: **DOM 컨테이너 스코핑**이 핵심(순수 로직 `extract_from_page(page,…)` — 어떤
  경로로 얻은 Playwright Page 든 동일 동작) —
  - 상세설명 = `.product-detail-content, .vendor-item` 안 img(각 `.subType-IMAGE`). q89=원본폭(≈780) 그대로.
  - 대표/갤러리 = `div.product-image` 안 img. 48x48썸네일+492x492메인이 같은 원본 → canonical(`vendor_inventory/{hash}`)
    dedup, 크기토큰만 1000x1000ex로 키워 고해상도.
  - ⚠ 추천상품·리뷰 사진도 **같은 vendor_inventory URL** → URL 필터 불가, 컨테이너 스코핑 필수.
  - "상품정보 더보기" 펼침 + 끝까지 스크롤 후 읽어야 지연로딩 이미지가 다 붙는다.
  - 상품 탭 자동탐색 `_pick_product_page`: 열린 탭 중 `/vp/products/` — 보이는(활성) 탭 우선, 없으면 마지막.
- **저장**: `output/상세이미지/{상품ID}/`(설정 가능) — `gallery_NN.jpg`·`detail_NN.jpg`·`meta.json`. 완료 후 폴더 자동 열기.
- **UI**: app_qt "상세 이미지" 탭 — [쿠팡용 크롬 실행](디버그포트·전용 영속 프로필 `data/chrome-images`) → 사용자가
  그 Chrome 에서 (1회 로그인 후) 상품 열기 → [이미지 추출](run_bg 1회: CDP attach→탐색→추출→폴더 열기).
- **라이브 검증(2026-09-15)**: 디버그포트 Chrome→CDP attach→상품 탭 자동탐색→대표 2(1000x1000)+상세 14(원본폭),
  실패 0, 추천/리뷰 누출 0, `pw.stop()` 후 Chrome 실행 유지 확인.

## 6. 실행 (기간 입력, 스냅샷)

- **입력: 검색 기간(from~to).** 그 기간의 각 일자 컬럼을 채운 출력 파일 생성(수동 실행).
  기존 파일 이어쓰기 / 신규 생성은 실행 시 사용자 선택(§2.3).
- **판매분석 지표(노출건수/판매건수/방문자):** 기간 내 **각 일자**를 리포트로 수집(과거 소급 가능).
- **노출순위(검색):** 검색 순위는 **실행 시점(오늘)만 측정 가능** → **오늘 컬럼만** 채우고 과거 일자는 공란.
  일별 추이는 매일 실행한 스냅샷들로 비교한다.

## 7. UI·배포 (확정)

- **데스크톱 GUI → 단일 실행파일(.exe)** 로 배포(PyInstaller). 파이썬 설치 불필요, 더블클릭 실행.
- **화면 흐름(안):**
  1. 입력 분석용 엑셀 선택
  2. **자격증명 파일 지정**(ID·비번) 또는 저장된 암호화 자격 사용 → 계정 목록·세션 상태 표시
     (매 실행 로그인 창 없음. CAPTCHA/실패 시에만 창 표시)
  3. **선택 실행 범위 지정**: 특정 계정 / 특정 상품 / 특정 키워드 (기본=전체)
  4. **검색 기간(from~to) 입력** (수동 실행)
  5. 기존 출력 파일이 있으면 **이어쓰기 / 새로 만들기 선택**(§2.3)
  6. 실행 → **진행 로그·계정별 성공/실패·오류·CAPTCHA 대기 안내** 실시간 표시
  7. 완료 → 출력 워크북 경로 안내
- **실행 범위 = 입력 파일의 계정.** 도구는 입력 파일에 있는 계정만 처리한다. 운영 유연:
  (a) 담당자가 **본인 관리 계정만** 담은 파일로 실행, (b) **1인이 전체 계정** 담은 파일로 실행 — 둘 다 지원.
- **선택 실행:** 입력 파일 범위 안에서 **특정 계정·상품·키워드만** 골라 실행 가능.

## 12. 라이브 분석 결과 — 확정 메커니즘 (2026-09-01)

쿠팡은 **Akamai 봇탐지**를 로그인과 데이터 API에 적용한다(`xauth.coupang.com/lLRNBebz/...`,
`wing.coupang.com/KoOcG/...` 텔레메트리). 이로 인한 확정 사항:

- **로그인은 반드시 사람이, 실제 Chrome에서.** Playwright가 '띄운' 브라우저는 webdriver 흔적으로 로그인 무한루프.
  → **실제 Chrome을 `--remote-debugging-port`로 구동(자동화/위장 플래그 없음) + 사람이 직접 로그인** = 통과 확인.
- **⚠️ 정정(현재 구현, §0 line 44):** 아래 `storage_state`/쿠키주입 서술은 **폐지**. 현재는 **계정별 영속 Chrome 프로필** 재사용(§4.4). 아래 두 줄은 역사적 기록.
- **세션 저장(옛):** 로그인 후 `storage_state`(쿠키 32개)를 `session_{계정}.json`으로 저장.
- **수집은 headless 불가.** headless+쿠키는 페이지는 열리나 **데이터 API가 403**(Akamai). → **실제 Chrome(오프라인 창) + 사람이 로그인한 그 세션/프로필 재사용**으로 수집(쿠키 주입 새 브라우저는 API가 막힘).
- **재로그인:** 세션 만료 시에만 사람이 재로그인(쿠팡 세션은 하루내 만료 경향 [[coupang-session-short-lived]]).
- **2차 인증(폰):** 새 기기/위치 최초 로그인 시 쿠팡이 휴대폰 2차 인증을 요구할 수 있음. 수동 로그인이라
  사람이 인증코드 입력해 통과(자동화 무관). 익숙한 환경(사무실)에서는 안 뜰 수 있음. 세션 저장 후엔 재인증 불필요.
- 판매분석 URL: `wing.coupang.com/tenants/business-insight/sales-analysis`. 내부 API: `/tenants/rfm-ss/api/...`.
- 계정 검증 소스 후보(§8-F): `/tenants/wing-account/vendor/salesinfo`, 대시보드 상단.

**판매분석 다운로드(라이브 확정, wellbing1107):**
- 날짜 = URL 파라미터 `?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD`.
- '엑셀 다운로드'(드롭다운, no_wait_after 클릭) → '상품별 판매' 클릭.
- 다운로드는 **비동기 blob**(`/fcc/download-manager/request-auto-download` → `check-downloadable` 폴링)이라
  Playwright `download` 이벤트로 안 잡힘 → **CDP `Page.setDownloadBehavior`로 폴더 지정 + 폴더 감시**로 수집(18초).
- 데이터 로드 보장: `vi-detail-search` 응답 대기 후 다운로드.
- **리포트 옵션ID = 검색 vendorItemId 확인** → 순위 정확매칭 자동화.
- **제약:** 쿠키 주입한 새 브라우저는 데이터 API가 Akamai에 막혀 UI 미로드 → **수집은 실제 사람이 로그인한 그 세션**에서만.
  ∴ 계정별로 사람이 로그인한 브라우저에서 collector+rank 를 돌린다(세션 재사용은 그 브라우저가 살아있는 동안).

## 8. 미확정 항목 — 실제 페이지 1회 분석 후 확정

- **A. 판매분석 내부 API(상품+일자 동시 집계) 지원 여부** → 지원 시 일자 루프 대체
- **B. (해결) 리포트 입도** → 상품별=기간합계, 기간별=전상품합계 (§5.1)
- **C. (해결) 내부명 ↔ 리포트 상품 매칭** — 입력 내부명(예 `보냉백 BG001`)과 리포트 등록상품명은 문자열이 달라
  자동 매칭 불가. **매핑 보조**: 도구가 계정 리포트의 (등록상품ID, 상품명)을 제시 → 사람이 1회 매핑 →
  `mapping.py`(계정별 `내부명→[등록상품ID]`)에 저장·재사용. 리포트는 등록상품ID로 집계, 다중 대응 시 합산.
- **D. 출력 기본 노출순위 행의 빈 키워드** — (해결) 기본 키워드 = `상품명`(워크북 생성 시 자동 설정)
- **E. (해결) 검색결과 구조** — 상품 `li[class*='ProductUnit_productUnit']`, 이름 `ProductUnit_productNameV2`,
  **광고=항목 내 `<span>광고</span>`**, ID는 href `/vp/products/{productId}?...&vendorItemId=..`, 페이지 `?page=N`.
  headless·직접접근 차단 → **실제 Chrome + 홈페이지 warmup** 후 통과. 차단 시 `RankBlocked`(공란). rank.py 라이브 검증.
- **F. 로그인 대상 검증 소스** — 윙 화면에서 사업자명/대표자명/계정ID 노출 위치 (판매자정보 페이지)
- **G. (구현 중·pipeline 미배선) 상품조회/수정 데이터 API** — `POST /tenants/seller-web/v2/vendor-inventory/search`, 요청 본문·응답 필드 전부 확보(2026-09-20 실캡처). vid 출처 변경의 소스. **1·2단계 착수 완료**(`collector.fetch_vendor_inventory`·`products_from_vendor_inventory` + 기존 정밀매칭 재사용, pipeline 미배선이라 현재 동작 무영향). 스펙·설계=§0-00000, [[feature-vid-source-from-product-list]].

## 9. 아키텍처 (모듈)

```
src/coupang_analytics/
  config.py       # 상수·정책값·컬럼명 (부가지표 SUPP_METRICS 포함)
  input_list.py   # 입력 파싱(엑셀/구글대장 read_ledger_rows·parse_input_rows) + 그로스 재고 역기록(write_ledger_inventory·① AI 매칭 결과 기준 — 현행 = `docs/CURRENT_RULES.md` §5)
  report.py       # 상품별 리포트 파싱(옵션ID 단위·엑셀 폴백)
  collector.py    # 판매분석 API 직접조회 fetch_sales_details(vi-detail-search POST) 주경로 + 엑셀 다운로드 폴백 + vid 로스터·재고 API
  workbook.py     # 출력 워크북 시드·일자 컬럼 + 키워드 부가지표 행 + 등록상품명 보존·재고 매칭 공급(inventory_by_biz)
  credstore.py    # PC별 비번/키 DPAPI 암호화
  browser.py      # 실제 Chrome+CDP(WingBrowser), 프로필 재사용, authenticated()
  rank.py         # 비로그인 오가닉 순위(광고제외·차단감지·옵션별)
  detail_images.py # 상세페이지 이미지 추출(반자동·ad-hoc): 대표+상세 이미지만 DOM 컨테이너 스코핑(§5.3)
  human_typing.py / human_mouse.py  # 한글자 타이핑(CDP IME) · 사람같은 마우스/스크롤(RANK_HUMAN_INTERACT)
  kw_ai.py        # OpenAI: analyze/generate/judge/select_keywords·recommend_title (KEYWORD_SELECTION.md)
  kw_volume.py    # 네이버 검색광고 API: 연관키워드+검색량
  kw_suggest.py   # 쿠팡 자동완성(=연관검색어) collect_suggestions (rank 세션 same-origin fetch)
  kw_shopping.py  # ⛔죽은 엔드포인트(네이버쇼핑 API 2026-07-31 종료·미사용)
  kw_metrics.py   # 쿠팡 1P 경쟁(로켓비율·광고수) — '추천 탭' 전용
  kw_recommend.py # 키워드 선정(4소스 후보→판정→Score→AI선정·띄어쓰기 dedup) + 추천
  pipeline.py     # run_full·select_keywords_stage·track_ranks_stage·push_ledger_inventory·_push_gsheet
  gsheet_api.py   # 서비스계정 Sheets API v4(GSheetClient read/write/read_grid/ensure_sheets/batch_update)
  gsheet.py       # 공개시트 xlsx export 읽기 폴백
  gsheet_index.py # 결과 '계정목록' 증분 동기화(sync_index·plan_sync·read/apply_marketing·roster_from_workbook)
  gsheet_stats.py # 사업자별 통계 시트 = openpyxl 마스터 미러링(push_statistics) + 직원 키워드 역머지(read/merge_staff_keywords)
  session_state.py  # 세션 관측(평문 SQLite·비밀값 없음)
  product_match.py # 대장↔발견 글자 규칙 매칭(_assign·build_tracked=색상필터·대장 이월) — D-009 에선 참고·대체
  product_match_ai.py # AI 중심 매칭(고정→정확일치→AI→규칙대체·동명병합·충돌해소) D-009
  match_anchor.py  # 매칭 고정(output/_매칭고정.json) 저장소 D-009
ui/
  app_qt.py       # [기본 UI] PySide6(Qt)+Windows11 Fluent — 설정/키워드추천/순위조회/전체실행 탭
  app.py          # [폴백] Tkinter(동일 기능·PySide6 부재 시, winreg로 QSettings 공유)
삭제됨: mapping.py, session.py (내부명매핑·storage_state 폐지 → SessionStore로 대체)
tools/
  simulate_pipeline.py(모킹 10시나리오) / verify_offline.py / verify_gsheet_offline.py(7종) / verify_rank_live.py
```

**전체 실행 흐름(확정, 2026-09-15 개정):** 전체실행 = **①반자동 판매 → ②키워드선정 → ③반자동 순위**(단계별 순차, §0-0). run_full(①)은 계정마다 [로그인→판매분석 발견(collector: 옵션·vendorItemId·지표)]을 완결하고 다음 계정으로, 그 뒤 select_keywords_stage(②)가 전 상품 키워드, track_ranks_stage(③)가 전 상품 순위. **통합 워크북 1개**에 누적 + 계정마다 중간 저장 + 이어서 하기. 파일명 `쿠팡데이타분석_yymmdd_HHMMSS.xlsx`. 순위 매칭=vendorItemId(라이브 확보, 있으면 정확) 또는 상품명 폴백.
**수집 경로(완료):** 판매분석 = 내부 API 직접조회(`vi-detail-search`)가 **주경로**, 엑셀 다운로드는 폴백.
**라이브 검증 남음:** 실제 로그인+판매수집은 사무실 세션에서(2차인증 위치기반).

기술: Python 3.10+, Playwright + 실제 Chrome, openpyxl, **OpenAI/네이버 API**, **PySide6(기본)/Tkinter(폴백) GUI** + PyInstaller(.exe).
규칙: 파일 800줄 / 함수 100줄 상한, fallback(무음 None/except pass) 금지.

## 10. 오류·검증·운영 정책 (확정)

- **오류 처리:** 로그인 실패·CAPTCHA·상품 미발견 등은 **로그 파일 + 화면**에 간단한 오류 내용을 표시하고
  **다음 대상으로 계속 진행**(전체 중단 안 함). 해당 셀은 공란.
- **진행 표시:** 계정·상품별 진행상황과 오류를 실시간 화면 표시 → 담당자가 별도 대응.
- **입력 검증:** 입력 파일에서 **필수 항목이 비면 오류**(상속 적용 후 판정).
  필수 = `계정아이디`, `상품명`, 그리고 검증용 `대표자명`/`사업자명` 중 최소 1개. 오류 대상은 보고 후 제외.
- **상품명 매칭 실패:** 자동 추정하지 않고 **미매칭으로 표기**(화면·로그) → 담당자 수동 대응.
- **부하 관리:** 요청 간 지연·순차 처리로 과도한 부하/차단 방지(속도보다 안전 우선).
- **검색 기준:** **PC(데스크톱) 기준** 순위. 모바일은 추후 별도 진행.
- **세션 만료:** 로컬 저장 ID/비번으로 자동 재생성(§4). 재생성도 실패하면 오류 표시 후 다음 대상 진행.

## 11. 남은 설계 질의 (라이브 확인 전 소소한 항목)

- **출력 저장 폴더** 규칙 — 기본안: 프로그램 옆 `output/`.
- **계정 식별 컬럼 배치** — 기본안: `사업자명` 컬럼을 `상품명` 왼쪽에 추가.

### 결정 완료 (참고)
- 실행=기간(from~to) 입력 → **독립 스냅샷**(누적 없음) / 수동 / 로그=파일
- 노출순위는 **오늘만** 측정 가능(과거 소급 불가) → 과거 일자 공란
- 실행 범위=입력 파일 계정 / 선택 실행(계정·상품·키워드)
- 파일명=`쿠팡데이타분석_yymmdd_시분초` / 실패·미노출=공란 / 같은 상품명=계정별 분리
- 노출순위=광고 제외 통합순위. **자동=50위까지(`RANK_SCAN_MAX=50`)·반자동=로드된 페이지 실측 등수(최대 300)**, 50위 밖은 "50위밖"(미노출 아님·사용자 결정 추가검색 안 함) / 광고성과=수집 안 함
- 순위 상품 매칭: 라이브 확보한 vendorItemId(앵커)로 정확 매칭·상품명 부분일치 폴백(구현 완료). vid 앵커라 노출명이 바뀌어도 시계열 키 안정.

## 13. 버전 로드맵

- **v1 (현재) — 기존 등록 상품 "분석":** 이미 등록·판매 중인 상품을 대상으로
  판매분석(조회·판매·방문), 검색 노출순위 추적, 키워드 추천(기존 상품 기준)을 수행.
  범위는 입력 분석용 엑셀에 등록된 상품으로 한정.
- **v2 (다음) — 신규 등록용 "발굴":** 아직 등록하지 않은 **신규 상품 등록을 위한 정보 수집·분석**.
  예: 시장/기회 발굴, 소싱 후보 탐색, 신규 키워드 발굴, **경쟁강도(네이버쇼핑 상품수÷검색량)**,
  카테고리·가격대 분석 등. 별도 코드로 진행. (KEYWORD_SELECTION.md §2.1 v2 항목 포함)
