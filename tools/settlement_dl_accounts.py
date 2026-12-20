"""정산 받기 — 받을 계정 고르기(원장·계정 파일·샵마인 비번 동기화).

settlement_download.py 에서 분리(800줄 상한 D-068 · 행동 불변). 시험이 바꿔 끼우는 대상은 이 모듈의 이름이다(부르는 쪽은 모두 `별칭.이름`).
"""
from __future__ import annotations

from pathlib import Path

from coupang_analytics import settlement_accounts as SA  # noqa: E402
from coupang_analytics import settlement_runlog as RL  # noqa: E402
from coupang_analytics import settlement_store as STORE  # noqa: E402

import settlement_dl_core as CORE  # noqa: E402


# ── 계정·세션 ─────────────────────────────────────────────────────
def _accounts_from_file() -> list:
    """옛 방식 — 정산 계정 파일(계정ID·비번·대표자-사업자). 설정 settlement/account_source=file 일 때만."""
    from coupang_analytics import appconfig
    path = appconfig.get(SA.CONFIG_KEY, "") or SA.DEFAULT_PATH
    try:
        accts, warns = SA.read_accounts_file(path)
    except SA.AccountsFileError as exc:
        raise SystemExit(f"정산 계정 파일 오류: {exc}") from exc
    for w in warns:
        CORE.log(f"  [계정 파일] {w}")
    CORE.log(f"  [계정 파일] {path} · 계정 {len(accts)}개")
    return accts


def _accounts_from_registry() -> list:
    """D-103 — 셀독계정상품이력관리원장(링크 = 설정 registry/url)에서 정산 계정을 만든다: 셀독원장(관리중·관리중단 — 기간 제한 없음 D-211
    · 오입력 제외) + 정산전용계정 시트(모든 줄). 원장이 오래됐거나 못 읽으면 중단(옛 계정 파일로 대신하지 않음)."""
    from coupang_analytics import appconfig, gsheet_api, registry_gsheet as RG, registry_settle as RS
    url = appconfig.get("registry/url", "")
    if not url:
        raise SystemExit("정산 계정 출처 = 원장인데 원장 링크(설정 탭 '원장')가 비어 있음 — 링크를 넣고 다시 실행")
    try:
        client = gsheet_api.GSheetClient(url, on_log=CORE.log)
        reg = RG.load_registry(client)
        titles = client.sheet_titles()
        settle, warns = (RS.parse_settle(client.read_values(RS.SHEET_SETTLE)) if RS.SHEET_SETTLE in titles else ({}, []))
        last = SA.last_sync_time(client.read_values("동기화기록"))
        accts, info = SA.accounts_from_registry(reg, settle, last, CORE.datetime.now())
    except (SA.AccountSourceError, RS.SettleSheetError) as exc:
        raise SystemExit(f"정산 계정(원장) 구성 실패: {exc}") from exc
    except Exception as exc:   # 링크·권한·시트 누락 등 — 이유를 그대로 남기고 중단
        raise SystemExit(f"정산 계정(원장) 읽기 실패 — 설정 탭 원장 링크·서비스계정 공유 확인: "
                         f"{exc.__class__.__name__}: {str(exc)[:150]}") from exc
    for w in warns:
        CORE.log(f"  [계정 출처] ⚠ {w}")
    CORE.log(f"  [계정 출처] 원장 · 동기화 {info['원장 동기화']} · 정산 대상 {len(accts)}계정(셀독원장 {info['셀독원장']} · "
        f"정산전용 {info['정산전용']}) · 오입력 제외 {info['오입력 제외']}"
        + (f" · 두 곳에 있어 셀독원장 값 사용 {info['중복(셀독원장 우선)']}" if info['중복(셀독원장 우선)'] else ""))
    return accts


class LedgerSyncError(Exception):
    """정산 회차 첫 바퀴 전 관리대장→원장 반영·비밀번호 저장 실패(D-366 ②) — 그 바퀴 중단·다음 바퀴 재시도."""


def _ledger_presync() -> None:
    """D-366 ② — 정산 회차 첫 바퀴가 계정을 읽기 직전, 정산이 스스로 관리대장을 1번 읽어 같은 값으로 ① 대장 비밀번호를
    이 PC 암호 저장소에 저장(앱 _apply_pw_candidates 와 같은 값1·값2 — D-012·D-190) ② 원장 반영(앱 원장 반영과 같은
    registry_gsheet.run_sync · 원장 잠금으로 앱과 차례 · 두 번 반영 = 같은 결과). 링크 = 앱과 같은 설정(gsheet/input_url·
    registry/url). 실패 = LedgerSyncError(이유) — 평문 비밀번호는 로그·파일에 안 씀."""
    from coupang_analytics import appconfig, credstore, gsheet_api, input_list as IL, registry_gsheet as RG
    input_url = appconfig.get("gsheet/input_url", "").strip()
    if not input_url:
        raise LedgerSyncError("관리대장 링크(설정 탭 '관리대장(입력)')가 비어 있음 — 대장 변경분을 반영할 수 없음")
    store = credstore.CredStore()
    try:
        ledger = IL.read_ledger_rows(input_url, store=store)
    except Exception as exc:   # 링크·권한·인터넷 — 이유를 그대로 남기고 그 바퀴 중단
        raise LedgerSyncError(f"관리대장 읽기 실패 — {exc.__class__.__name__}: {str(exc)[:150]}") from exc
    ledger = _shopmine_sync(store, input_url, ledger)   # D-455 ② 비밀번호 저장·원장 반영보다 먼저(바뀐 대장 값으로 둘 다)
    _save_ledger_passwords(store, IL.parse_password_candidates(ledger[1]))
    if (appconfig.get("settlement/account_source", "") or "registry").strip() == "file":
        CORE.log("  [원장] 정산 계정 출처 = 계정 파일 — 원장 반영 안 함(비밀번호만 저장)")
        return
    registry_url = appconfig.get("registry/url", "").strip()
    if not registry_url:
        raise LedgerSyncError("원장 링크(설정 탭 '원장')가 비어 있음 — 관리대장 → 원장 반영 불가")
    CORE.log("  [원장] 정산 회차 시작 전 원장 반영(관리대장 → 원장 · D-366)…")
    try:
        RG.run_sync(gsheet_api.GSheetClient(registry_url, store=store, on_log=CORE.log), lambda: ledger, log=CORE.log,
                    judge=_rename_judge(store))
    except Exception as exc:   # 잠금 대기 초과·계정 급감 보호·시트 오류 등 — 반영 안 된 원장으로 정산하지 않음
        raise LedgerSyncError(f"관리대장 → 원장 반영 실패 — {exc.__class__.__name__}: {str(exc)[:150]}") from exc


SHOPMINE_RESULT: list[str] = []   # D-455 회차 샵마인 동기화 결과 — [] 아직 안 함 · [''] 함 · ['❌ …'] 못 함(watch 1프로세스 = 1회차)


def _shopmine_sync(store, url: str, ledger: tuple) -> tuple:
    """D-455 ② — 정산 회차 시작 때 샵마인 비밀번호 동기화 1번(앱과 같은 shopmine_sync.run_start_hook · 첫날부터 대장 반영 ·
    안전장치 ②⑤ 그대로). 대장을 고쳤으면 고친 값 격자로 돌려줘 뒤의 비밀번호 저장·원장 반영이 새 값을 쓴다.
    회차당 1번(대장 반영 실패로 바퀴를 다시 해도 다시 안 함) · 못 함 = ❌ 로그 + 회차 [실행 결과 종합] 오류 · 정산은 계속(D-455 ③)."""
    if SHOPMINE_RESULT:
        return ledger
    from coupang_analytics import appconfig, shopmine_sync as SM
    box = [ledger]
    SHOPMINE_RESULT.append(SM.run_start_hook(
        url, ledger[0], ledger[1], store=store, log=CORE.log,
        on_applied=lambda rows: box.__setitem__(0, (ledger[0], rows, *ledger[2:])),
        registry_url=appconfig.get("registry/url", "").strip()))   # D-456 관리대장에 없는 정산 계정 = 원장 비밀번호 칸
    return box[0]


def _shopmine_rows() -> list[dict]:
    """회차 종합 재료 — 샵마인 동기화 못 함 = 실패 1줄(계정 칸 '샵마인' · 판정 = 일부 실패 --> 확인 필요 · D-455 ③)."""
    err = SHOPMINE_RESULT[0] if SHOPMINE_RESULT else ""
    if not err:
        return []
    return [dict(dict.fromkeys(RL.FIELDS, ""), 시각=f"{CORE.datetime.now():%Y-%m-%d %H:%M:%S}", 계정="샵마인",
                 단계="비밀번호 동기화(D-455)", 결과=RL.FAIL, 사유=err[:200])]


def _save_ledger_passwords(store, cands: dict) -> None:
    """앱 _apply_pw_candidates 와 같은 저장 — 계정마다 값1(credstore set_password) + 줄마다 다른 값2(save_ledger_alternates)."""
    try:
        for aid, cs in cands.items():
            store.set_password(aid, cs[0].password)
        SA.save_ledger_alternates(store, cands)
    except Exception as exc:   # 저장 실패 = 어제 비밀번호로 로그인할 수 있음(틀린 1회) → 그 바퀴 중단
        raise LedgerSyncError(f"관리대장 비밀번호 저장 실패 — {exc.__class__.__name__}") from exc
    CORE.log(f"  [비번] 관리대장 비밀번호 {len(cands)}계정 저장(이 PC 암호 저장소 · 회차 시작 전 · D-366)")


def _rename_judge(store):
    """원장 반영의 상품명 변경 자동 판단(D-070) — 앱 원장 반영(ui/registry_ui.rename_judge)과 같은 src 함수·같은 재료
    (글자 규칙 → 매칭 고정 기록 → AI). 정산 exe 엔 ui 모듈이 없어 여기서 같은 함수로 묶음."""
    from coupang_analytics import match_anchor, product_match_ai, registry_judge
    key = store.get_password("__openai__")
    if not key:
        CORE.log("  [원장] OpenAI 키 없음 — 상품명 변경은 글자 규칙·상품번호로만 자동 판단(나머지는 다음 실행에서 다시)")
    try:
        anchors = registry_judge.load_anchor_file(match_anchor.anchor_path())
    except (OSError, ValueError) as exc:
        CORE.log(f"  [원장] ⚠ 매칭 고정 기록 읽기 실패 — 상품번호 판단 생략 · {exc.__class__.__name__}")
        anchors = {}
    return registry_judge.make_judge(product_match_ai.openai_ask(key) if key else None, anchors, CORE.log)


def load_accounts(only: set) -> list:
    """정산 계정 목록 — 출처 = 설정 settlement/account_source: 'registry'(기본·D-103 원장) | 'file'(옛 정산 계정 파일).
    읽을 때마다 예전 이름으로 된 요청 기록·파일·금액 기록을 지금 이름으로 맞춘다(계정ID 기준)."""
    from coupang_analytics import appconfig
    source = (appconfig.get("settlement/account_source", "") or "registry").strip()
    if source not in ("registry", "file"):
        raise SystemExit(f"설정 settlement/account_source='{source}' — registry 또는 file 만")
    accts = _accounts_from_file() if source == "file" else _accounts_from_registry()
    _migrate_names(accts)
    picked = [a for a in accts if not only or a.account_id in only]
    if only and len(picked) != len(only):
        raise SystemExit(f"정산 계정에 없는 계정: {sorted(only - {a.account_id for a in picked})}")
    return picked


def cmd_merge(args) -> int:
    """다른 PC(노트북)에서 옮겨 온 정산 폴더(--src)를 이 PC 기록에 합침. 자동 실행(watch)이 돌면 거부(진행분 덮어쓰기 방지).
    요청 기록=같은 작업은 이 PC 우선·나머지 추가 / 받은 파일=같은 이름 있으면 그대로 둠 / 금액 기록=키로 합침.
    끝나면 계정 파일 기준 계정명 맞춤까지(load_accounts)."""
    from coupang_analytics.registry_lock import RegistryLockError, registry_lock
    src = Path(args.src)
    if not (src / "_요청기록.json").exists():
        raise SystemExit(f"합칠 폴더에 _요청기록.json 이 없음: {src}")
    try:
        with registry_lock(CORE.BASE / "_잠금" / "_watch.lock", wait_sec=0, on_log=CORE.log):
            accts = load_accounts(set())                    # 이 PC 기록부터 지금 계정명으로
            added, dup, moved, kept = STORE.merge_folder(src, accts)
            CORE.LOG.record("(전체)", "합치기", RL.OK, f"{src} → 요청 기록 {added}건 추가·{dup}건 이미 있음 · 파일 {moved}개 옮김·"
                       f"{kept}개 같은 이름 있어 그대로 둠(원본 폴더에 남음)")
            _migrate_names(accts)                           # 옮긴 파일·금액 기록의 예전 계정명 → 지금 계정명
    except RegistryLockError:
        raise SystemExit("정산 자동 실행이 도는 중 — 앱 정산 탭 [정산 중지] 후 다시 실행하세요(진행분 덮어쓰기 방지)") from None
    return 0


def name_of(a) -> str:
    return SA.display_name(a)


_rename_jobs = STORE.rename_jobs


def _migrate_names(accts) -> None:
    STORE.migrate_names(accts, CORE.log)
