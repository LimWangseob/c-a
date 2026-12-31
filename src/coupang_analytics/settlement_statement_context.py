"""위탁정산서 실행 준비 — 입력 폴더·인자 → 한 번 읽는 공통 자료(ctx). T-25 이관(옛 `statement_managed.py` 59~136줄의 모듈 전역 계산
+ `run_contract_window.py` 계약 기간 보강 · 행동 불변). 고정 경로 없음 — 모든 경로는 `StatementArgs` 로 받는다.

입력 폴더(`inputs`) 고정 이름(손 입력·AI 판정표 · 없으면 ❌ 시작 전 중단):
  사업자_대응표.csv · 체험단_보충.json · 쿠팡_별도보상.json · svc_digital_judge.json(가전 AI 판정 D-161) ·
  ledger.json(관리대장 스냅샷·비밀번호 없음) · 관리상품_출처판정.json(옛 PC 대장·이력원장 상품이력 → 등록상품 AI 판정 · 출처 순위 D-230)
정산 범위 = 관리대장 기준(D-427): 지금 결과 엑셀에 계정이 없으면 계약 종료 · 누적 시작 = 계약서별 체결일(D-471 · D-472 · ① 셀독 입력 폴더 판정표 대상 계약 + 계약 DB 체결일 →
② 입력 `신규계약자_계약일.json`(+ 있으면 `신규계약자현황*.xlsx` 행 짝 규칙·AI 판정 D-501 ④ `judge_newcontract`) → ③ 없음 = 첫 판매부터 ·
`settlement_contract_start`).
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Callable

from coupang_analytics import judge_digital as JD
from coupang_analytics import judge_newcontract as JN
from coupang_analytics import judge_source as JS
from coupang_analytics import sales_history, sales_summary
from coupang_analytics import settlement_contract_start as CS
from coupang_analytics import settlement_experience as XP
from coupang_analytics import settlement_files as SF
from coupang_analytics import settlement_ledger as SL
from coupang_analytics import settlement_read_files as RF
from coupang_analytics import settlement_statement_scope as SCOPE
from coupang_analytics import settlement_statement_source as SRC

MAP_CSV = "사업자_대응표.csv"
SELDOC_DIR = "입력_셀독"               # 정산서 입력 폴더 옆 셀독 입력 폴더(배치 `statement_batch.SELDOC_INPUTS` 와 같은 자리)
SETTLE_ONLY_COPY = "정산전용상품_사본.json"   # 실행 때 읽은 원장 '정산전용상품' 시트 사본(출력 폴더 · D-478)
OWN_JUDGE = "본인차감_처리판정.json"    # 선택 · {"계정": {계정ID: {감지 항목: 근거}}} — D-305 처리 판정표(근거 남긴 파일 · D-229)
LEDGER_JSON = "ledger.json"            # 옛 관리대장 스냅샷(손 실행) · 배치 = 실행 때 읽은 사본(StatementArgs.ledger · D-495)
REQUIRED = (MAP_CSV, "체험단_보충.json", "쿠팡_별도보상.json", "svc_digital_judge.json", LEDGER_JSON, SCOPE.SOURCE)
DIGITAL_RATES = {5.8, 6.4, 7.8}


@dataclass(frozen=True)
class StatementArgs:
    out: Path               # 출력 폴더
    managed_output: Path    # 관리 상품 기준 output 폴더(쿠팡데이타분석_통계*.xlsx·판매분석_*·_raw 상품조회)
    settle_dir: Path        # output/정산 폴더
    stats: Path             # 정산집계_*.xlsx
    basis: str              # 장부 기준일 YYYY-MM-DD(D-137 ⑤)
    inputs: Path            # 입력 폴더(위 고정 이름)
    issued: str             # 발행일 YYYY-MM-DD(정산서 '발행'·요약 파일 이름)
    settle_only: Path | None = None   # 원장 '정산전용상품' 시트 사본 json(없으면 실행 때 한 번 읽어 출력 폴더에 사본 저장 · D-478)
    supp: Path | None = None          # 보충 조회 폴더(옛 기준일 조회 방식 · 보통 없음)
    snap: Path | None = None          # 같은 시각대 조회 스냅샷 폴더(보통 없음)
    only: tuple = ()                      # 이 계정ID 만 정산서 만들기(시험용 · 비면 전 계정)
    seldoc_inputs: Path | None = None     # 셀독 입력 폴더(계약 DB·판정표 = 계약일 ① D-471) · 없음 = inputs 옆 '입력_셀독'
    ledger: Path | None = None            # 실행 때 읽은 관리대장 사본(registry_snapshot · 배치 D-495) · 없음 = 입력 폴더 ledger.json(손 실행)


def missing_inputs(inputs: Path, has_ledger: bool = False) -> list[str]:
    """입력 폴더에 없는 고정 이름 — has_ledger = 관리대장 사본을 따로 받음(배치) → ledger.json 은 안 봄."""
    return [n for n in REQUIRED if not (has_ledger and n == LEDGER_JSON) and not (inputs / n).is_file()]


def _settle_only_rows(rows: list) -> dict:
    out: dict = defaultdict(dict)
    for r in rows[1:]:
        r = list(r) + [""] * 5
        if r[0] and r[2]:
            out[str(r[0]).strip()][str(r[2]).strip()] = str(r[4]).strip()
    return out


class SettleOnlyError(FileNotFoundError):
    """원장 '정산전용상품' 시트를 못 읽음 = 정산서 시작 전 중단(빈 값으로 계속하지 않음 · D-478 · 전역 D-049)."""


def read_settle_only_live() -> list:
    """원장 '정산전용상품' 시트 값(머리 줄 포함 격자) — 실 시트 읽기(시험은 이 함수를 가짜로 바꿈)."""
    from coupang_analytics import appconfig, gsheet_api
    return gsheet_api.GSheetClient(appconfig.get("registry/url", "")).read_values("정산전용상품")


def save_settle_only(dest: Path, read=None) -> Path:
    """실행 때 시트를 한 번 읽어 사본 json(머리 줄 포함 격자 · `정산전용상품_스냅샷.json` 과 같은 꼴)으로 저장 → 사본 경로.
    계산은 이 사본으로만(같은 입력 = 같은 결과 · D-478) · 못 읽으면 SettleOnlyError(사유) — 빈 값으로 계속하지 않음."""
    try:
        rows = (read or read_settle_only_live)()
    except Exception as exc:  # noqa: BLE001 — 시트 없음·권한·네트워크 = 사유를 붙여 멈춤(조용히 넘기지 않음)
        raise SettleOnlyError(f"정산전용상품 시트 못 읽음: {exc.__class__.__name__}: {exc}") from exc
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return dest


def settle_only_sheet(snapshot: Path) -> dict:
    """원장 '정산전용상품' 시트 사본 json → {계정ID: {등록상품ID: 구분}}(사본 = 입력 또는 이번 실행이 저장한 것 · D-478)."""
    return _settle_only_rows(json.loads(snapshot.read_text(encoding="utf-8")))


def with_settle_only(a: "StatementArgs", read=None) -> "StatementArgs":
    """사본이 없으면 시트를 한 번 읽어 출력 폴더 `정산전용상품_사본.json` 으로 저장한 인자(한 실행 안 여러 번 읽지 않음) · 못 읽음 = SettleOnlyError."""
    return a if a.settle_only is not None else replace(a, settle_only=save_settle_only(a.out / SETTLE_ONLY_COPY, read))


def unjudged(p: Path, svc_judge: dict) -> set:
    """윙 주문상세의 서비스이용율 칸 → 가전 요율인데 판정표에 없는 등록상품ID."""
    return {pid for pid, rate in RF.wing_rates(p) if rate in DIGITAL_RATES and pid not in svc_judge}


def settle_files(base: Path) -> list:
    """[(경로, 정산 파일)] — output/정산/파일 의 정산 파일(경로 순). 정산서와 출처 판정 준비(prepare)가 같은 목록(T-53)."""
    out = []
    for p in sorted((base / "파일").glob("*.xlsx")):
        try:
            out.append((p, RF.settle_file(p)))
        except Exception:  # noqa: BLE001 — 읽는 방법 없는 리포트는 옵션↔상품 대응에 필요 없음
            continue
    return out


def _settle_files(base: Path, svc_judge: dict) -> tuple[dict, dict]:
    """(계정ID → 정산 파일 목록, 계정ID → 판정표에 없는 가전 요율 등록상품)."""
    files: dict = defaultdict(list)
    unj: dict = defaultdict(set)
    for p, f in settle_files(base):
        files[SRC.aid_of(f.account)].append(f)
        if f.channel == SF.CH_WING:
            unj[SRC.aid_of(f.account)] |= unjudged(p, svc_judge)
    return files, unj


def digital_judged(inputs: Path) -> tuple:
    """(보관소, 가전 판정 = 확정 `svc_digital_judge.json` + 보관소 AI 판정 · D-501 ③)."""
    return JD.merged(inputs, json.loads((inputs / "svc_digital_judge.json").read_text(encoding="utf-8")))


def judge_digital_ai(a: StatementArgs, make_ask: Callable, log: Callable[[str], None] = print) -> dict:
    """배치 = 정산서 읽기 전에 1번 — 가전 요율인데 판정 빈 윙 등록상품(only = 그 계정만)을 AI 에(`judge_digital.judge`) →
    2번 같은 것만 보관소에(뒤 `load` 가 합쳐 읽어 '구분 모름'에서 빠짐) → {등록상품ID: 가전 bool}. 물을 것 없음 = 키·정산집계 안 읽음."""
    store, judged = digital_judged(a.inputs)
    cand: dict = {}                                      # 판정 없음 + 보관소 줄(근거 지문 대조 · D-098 ①)
    for p, f in settle_files(a.settle_dir):
        if f.channel == SF.CH_WING and (not a.only or SRC.aid_of(f.account) in a.only):
            cand.update({pid: r for pid, r in RF.wing_rates(p) if r in DIGITAL_RATES and (pid not in judged or pid in store.auto)})
    names = JD.product_names(SRC.read_stats(a.stats)["data"]) if cand else {}
    pending = {pid: r for pid, r in cand.items() if pid not in judged or store.stale(pid, JD.question(pid, r, names))}
    return JD.judge(store, judged, pending, names, make_ask, log)


def people(a: StatementArgs) -> list[dict]:
    """신규계약자 짝 규칙·AI 의 계정 목록 [{대표자, 사업자, 계정ID}] = 입력 `사업자_대응표.csv` + 관리대장 계정(배치 = 실행 때 읽은 사본)."""
    out: dict = {}
    mp = a.inputs / MAP_CSV
    if mp.is_file():
        with mp.open(encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                out[(r["계정ID"], r["대표자"], r["사업자"])] = 1
    for r in json.loads((a.ledger or a.inputs / LEDGER_JSON).read_text(encoding="utf-8"))["accounts"]:
        out[(str(r.get("id") or ""), str(r.get("rep") or ""), str(r.get("label") or ""))] = 1
    return [{"계정ID": k[0], "대표자": k[1], "사업자": k[2]} for k in out if k[0]]


def judge_newcontract_ai(a: StatementArgs, make_ask: Callable, log: Callable[[str], None] = print) -> dict:
    """배치 = 정산서 읽기 전에 1번 — 신규계약자현황 엑셀(있으면) 확정·규칙으로 짝 못 정한 행을 AI 에(`judge_newcontract.judge`) →
    2번 같은 것만 보관소에(뒤 `load` 가 계약일 ② 로 읽음). 엑셀 없음 = 아무것도 안 함(지금과 같음)."""
    notes: list = []
    ppl = people(a)
    ld = JN.load(a.inputs, CS.confirmed_sheet(a.inputs, notes), ppl, notes)
    for n in notes:
        log(f"  {JN.TAG} {n}")
    return {} if ld is None else JN.judge(ld.store, ld.pending, ppl, make_ask, log)


def source_targets(c: SimpleNamespace, aid: str) -> dict:
    """돈이 걸린 대장 밖 등록상품 {등록상품ID: 이름 집합} — 정산 파일 주문 줄·비용만 있는 상품(정산서 금액은 이 둘로만 정해짐) 중
    대장 관리(VID·같은 상품명 D-107·D-490)도 출처 순위(확정·원장 정산전용상품·보관소)도 아닌 것(D-501 ⑥ 출처 판정이 물을 상품)."""
    vids, names = c.ledger.get(aid) or set(), c.listings.get(aid) or set()
    seen = SCOPE.vid_all_names((c.daily, c.periods), aid)
    inv, have = c.inv.get(aid) or {}, c.ranked.get(aid) or {}
    sold = SCOPE.sold_products(c.files.get(aid, []))
    cost = SCOPE.cost_only(c.cost_opts.get(aid) or {}, inv, SCOPE.sales_groups(c.periods.get(aid) or {}), sold)
    out: dict = {}
    for pid, name, opts in [(p, n, o) for p, (n, o, _rg) in sold.items()] + [(p, n, o) for p, (n, o) in cost.items()]:
        if pid in have or any(v in vids or seen.get(v, set()) & names for v in opts):
            continue
        out.setdefault(pid, set()).update({name, (inv.get(pid) or {}).get("name", "")} | {n for v in opts for n in seen.get(v, ())})
    return {pid: {n for n in ns if n} for pid, ns in out.items()}


def judge_source_ai(a: StatementArgs, make_ask: Callable, log: Callable[[str], None] = print, read_history=None) -> SimpleNamespace:
    """정산서 읽기 전에 1번 — 대장 계정마다 돈이 걸린 대장 밖 상품을 근거 줄(원장 상품이력 사본)과 이름 같음 규칙 →
    남는 것만 AI(`judge_source.judge_account`) → 보관소(뒤 `load` 가 '관리'로 합쳐 읽음) → 공통 자료 ctx(보관소 저장 뒤 출처 순위만
    `apply_sources` 로 다시 계산 = 그 뒤 `load` 와 같은 값 · 새 형식 단계가 다시 읽지 않고 씀 = 배치 공통 자료 읽기 3→2번)."""
    c = load(a)
    hist = JS.history_rows(a.out, read_history)
    held: list = []

    def ask_once():
        if not held:
            held.append(make_ask())
        return held[0]
    got: dict = {}
    for aid in sorted(c.current):
        if a.only and aid not in a.only:
            continue
        ev, tg = JS.evidence(hist.get(aid, [])), source_targets(c, aid)
        if ev and tg:
            got.update({JS.key(aid, p): s for p, s in JS.judge_account(c.source_store, aid, tg, ev, ask_once, log).items()})
    log(f"  {JS.TAG} 대장 밖 상품 출처 새 '관리' {len(got)}건(규칙·AI · 보관소 {JS.TABLE})")
    confirmed = SCOPE.load_sources(a.inputs / SCOPE.SOURCE)
    apply_sources(c, confirmed, JS.store_for(a.inputs, confirmed))     # 저장된 보관소를 다시 읽음 = 새 `load` 의 출처 순위와 같은 값
    return c


def _accounts(a: StatementArgs, c: SimpleNamespace) -> None:
    """정산집계·장부·미정산 — 계정 전체 숫자."""
    c.st = SRC.read_stats(a.stats)
    c.cost_opts = c.st["cost_opts"]                    # 계정ID → {옵션ID: (등록상품ID, 상품명)} 비용 리포트 짝(D-244)
    c.tot, c.per = SRC.confirmed(c.st["data"])
    c.accts = sorted({r[0] for _, src in SRC.DETAIL for r in c.st["data"][src][1]})
    led_accounts = json.loads((a.ledger or a.inputs / LEDGER_JSON).read_text(encoding="utf-8"))["accounts"]
    c.names = SRC.build_map(c.accts, led_accounts, c.st["stale"], a.inputs / MAP_CSV, a.out / MAP_CSV,
                            led_label="관리대장(실행 때 읽음)" if a.ledger else SRC.OLD_LEDGER_LABEL)
    c.snaps = SL.load_snapshots(a.snap)
    c.led = SL.Ledger(a.settle_dir, a.supp, c.snaps, date.fromisoformat(a.basis))
    c.un, c.aps = SRC.unsettled(a.settle_dir, a.supp, c.accts, c.per, c.led, c.snaps)
    c.rgf = SRC.rg_file_targets(a.settle_dir)


def _managed(a: StatementArgs, c: SimpleNamespace) -> None:
    """관리 상품 기준(D-427) — 지금 대장 계정(c.current · 그 밖 = 계약 종료) · 출처 순위(D-230): ① 대장(결과 엑셀 + 날짜별 사본) VID·
    같은 상품명(D-107)·옛 대장 ② 원장 정산전용상품·이력원장 · 체험단."""
    c.current, c.ledger = SCOPE.ledger_scope(a.managed_output)
    c.daily, c.periods = sales_history.load_daily(a.managed_output), sales_history.load_periods(a.managed_output)
    c.listings = sales_summary.managed_listings((c.daily, c.periods), c.ledger)
    c.settle_only = settle_only_sheet(a.settle_only)
    c.inv = SCOPE.inventory(a.managed_output)
    confirmed = SCOPE.load_sources(a.inputs / SCOPE.SOURCE)
    apply_sources(c, confirmed, JS.store_for(a.inputs, confirmed))
    c.xrows = XP.load(a.out, None, a.inputs / "체험단_보충.json")


def apply_sources(c: SimpleNamespace, confirmed: dict, store) -> None:
    """출처 순위(D-230) = 확정 + 보관소 규칙·AI '관리'(D-501 ⑥ · AI 호출 = `judge_source_ai`) → c.source_store·sources·ranked·src_vids
    (c.settle_only·inv·periods 를 씀 · `_managed`·⑥ 판정 뒤·research 전후 대조가 같은 식)."""
    c.source_store = store
    c.sources = JS.merged(confirmed, store)
    c.ranked = {aid: SCOPE.ranked(c.settle_only.get(aid) or {}, c.sources.get(aid) or {}) for aid in set(c.settle_only) | set(c.sources)}
    c.src_vids = {aid: SCOPE.source_vids(rk, c.inv.get(aid) or {}, SCOPE.sales_groups(c.periods.get(aid) or {}))
                  for aid, rk in c.ranked.items()}


def load(a: StatementArgs) -> SimpleNamespace:
    """공통 자료를 한 번 읽음(옛 모듈 전역과 같은 순서·같은 값)."""
    a.out.mkdir(parents=True, exist_ok=True)
    a = with_settle_only(a)                     # 사본 없음 = 시트 한 번 읽어 저장 · 못 읽음 = SettleOnlyError(멈춤 · D-478)
    c = SimpleNamespace(args=a, base=a.settle_dir, basis=a.basis, issued=a.issued, out=a.out)
    c.extras = SRC.extras(a.inputs / "쿠팡_별도보상.json")
    _accounts(a, c)
    _managed(a, c)
    _store, c.svc_judge = digital_judged(a.inputs)     # 확정 + 보관소 AI 판정(D-501 ③ · AI 호출은 배치 `judge_digital_ai` 만)
    oj = a.inputs / OWN_JUDGE          # 선택 파일 · 없으면 빈 판정표 = 감지 항목 전부 '확인 필요' 사유(D-305 · 조용한 대체 아님)
    c.own_judge = json.loads(oj.read_text(encoding="utf-8"))["계정"] if oj.is_file() else {}
    c.files, c.unjudged = _settle_files(a.settle_dir, c.svc_judge)
    c.cstart, c.cstart_notes = CS.load(a.seldoc_inputs or a.inputs.parent / SELDOC_DIR, a.inputs, people(a))
    ps = Path(a.managed_output) / PID_STORE                 # {계정: {VID: 노출상품ID}}(앱 ① 누적) — 계약서별 날짜의 같은 노출상품 이어받기(D-444 · D-472)
    c.pid_store = json.loads(ps.read_text(encoding="utf-8")) if ps.is_file() else None
    return c


PID_STORE = "_상품ID_전체.json"            # settlement_seldoc_groups.PID_STORE 와 같은 파일


def cstart_line(c: SimpleNamespace) -> str:
    """계약일(누적 시작 D-471 · D-472 계약서별) 한 줄 — 출처별 계정 수 + 못 읽은 출처."""
    n = sum(1 for x in c.cstart.values() if x.day and "셀독 계약 DB" in x.how)
    many = sum(1 for x in c.cstart.values() if x.pdays)
    none = sorted(aid for aid, x in c.cstart.items() if not x.day)
    return (f"계약일(누적 시작 D-472 계약서별) = ① 셀독 계약 DB {n}계정(그중 계약마다 날짜 다른 계정 {many}) · ② 신규계약자현황 "
            f"{len(c.cstart) - n - len(none)}계정 · 그 밖 = 계약일 없음(첫 판매부터)"
            + (f" · ⚠ 판정표 대상 계약 체결일이 DB 에 없어 자르지 않은 계정 {', '.join(none)}" if none else "")
            + "".join(f" · ⚠{x}" for x in c.cstart_notes))
