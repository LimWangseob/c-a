"""샵마인 동기화 — 관리대장에 없는 정산 계정의 비밀번호를 원장(셀독원장·정산전용계정 시트)에 반영(D-456).

정산 계정 = 셀독원장(한 번이라도 관리한 계정 · 오입력 제외) + 정산전용계정 시트(D-103·D-211). 관리대장에 없는 계정은
정산이 원장 값으로 로그인하므로(D-190 — 대장 값1 → 원장 값 → 대장 값2), 샵마인 현재값을 원장 비밀번호 칸과 이 PC 로그인
후보(credstore)에 넣어야 정산이 맞는 값을 넣는다.
쓰기 규칙 = 관리대장과 같음(D-195·D-197·D-385·D-389): 빈 값으로 안 덮음 · 24시간 안 쿠팡 거부값·지난 로그인 성공값 보호 ·
되쓰기 전 **같은 원장 파일 안** 백업 탭(로컬 백업 금지) · 줄 자동 추가 없음(있는 줄의 비밀번호 칸만) · 비밀번호 값은 로그·리포트에 안 씀.
- 셀독원장: 원장 값은 이력과 맞아야 한다(무결성 점검). 그래서 원장 반영과 같은 길(registry_gsheet `_main_grid`·`_insert_top`)로
  그 계정 **모든 줄** 비밀번호를 바꾸고 '계정이력'에 '수정·비밀번호' 1줄(출처 = 샵마인 현재값)을 맨 위에 넣는다.
- 정산전용계정: 사람이 편집하는 시트 — 그 줄 비밀번호 칸만 쓴다(다음 원장 반영 때 '정산전용이력'에 수정으로 남음·값 생략).
읽기→쓰기는 원장 잠금(registry_lock) 안에서 — 앱·정산의 원장 반영과 차례(미리보기는 잠그지 않음).
"""
from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass, field
from datetime import datetime

from .registry_model import ALL_SHEETS, K_EDIT, SHEET_ACCT, SHEET_MAIN, HistRow, canon, canon_pw

PW = "비밀번호"
SOURCE = "샵마인 현재값(D-456)"


@dataclass
class RegTarget:
    """정산 계정 1개의 원장 비밀번호 위치·현재값(값은 로그에 안 씀)."""
    in_main: bool = False                          # 셀독원장에 줄이 있음(오입력 아님)
    main_pw: set = field(default_factory=set)      # 셀독원장 그 계정 줄들의 값
    settle_row: int | None = None                  # 정산전용계정 행 번호(1부터)
    settle_pw: str = ""
    stored: str = ""                               # 이 PC 로그인 후보 값1(credstore — 관리대장에 있던 때의 옛 값일 수 있음)

    def reg_values(self) -> set:
        """원장에 적힌 값들(앞뒤 공백 뗌 — 로그인 후보 비교와 같게 D-123)."""
        vals = {p.strip() for p in self.main_pw} if self.in_main else set()
        if self.settle_row:
            vals.add(self.settle_pw.strip())
        return vals

    def values(self) -> set:
        """정산 로그인이 넣을 수 있는 값 전부 = 원장 값 + credstore 값1(있으면)."""
        return self.reg_values() | ({self.stored} if self.stored else set())


def _col(head: list, name: str, sheet: str) -> int:
    h = [canon(x) for x in head]
    if name not in h:
        raise ValueError(f"원장 '{sheet}' 머리줄에 '{name}' 칸이 없음")
    return h.index(name)


def _cell(row: list, i: int) -> str:
    return row[i] if i < len(row) else ""


def read_targets(client, aids: list, store) -> tuple:
    """원장에서 aids(샵마인에만 있는 계정) 중 정산 계정의 비밀번호 → (Registry, {계정ID: RegTarget}).
    원장·이력이 어긋나 있으면(무결성 오류) 예외 — 어긋난 원장에 쓰지 않음. 같은 계정ID 두 줄 시트 = SettleSheetError."""
    from .registry_gsheet import registry_from_values
    from .registry_history import check_integrity
    from .registry_settle import SHEET_SETTLE, parse_settle
    reg = registry_from_values({s: client.read_values(s) for s in ALL_SHEETS})
    check_integrity(reg)
    want, out = set(aids), {}
    mistaken = reg.mistaken_ids()
    for aid in want - mistaken:
        rows = reg.account_rows(aid)
        if rows:
            out[aid] = RegTarget(in_main=True, main_pw={canon_pw(r.acct.get(PW, "")) for r in rows})
    if SHEET_SETTLE in client.sheet_titles():
        vals = client.read_values(SHEET_SETTLE)
        valid, _warns = parse_settle(vals)
        i_id, i_pw = _col(vals[0], "계정아이디", SHEET_SETTLE), _col(vals[0], PW, SHEET_SETTLE)
        for n, row in enumerate(vals[1:], start=2):
            aid = canon(_cell(row, i_id))
            if aid in want and aid in valid:
                t = out.setdefault(aid, RegTarget())
                t.settle_row, t.settle_pw = n, canon_pw(_cell(row, i_pw))
    for aid, t in out.items():
        t.stored = (store.get_password(aid) or "").strip()
    return reg, out


def _backup(client, sheets: list, now: datetime, log) -> None:
    """원장 비밀번호 칸을 쓰기 **직전에** 쓸 시트를 같은 원장 파일 안에 복제(로컬 백업 금지 — 평문 비밀번호 D-197)."""
    for s in sheets:
        name = f"백업_비번동기화_{s}_{now:%Y%m%d_%H%M%S}"
        client.duplicate_sheet(s, name)
        log(f"[샵마인] 변경 전 원장 '{s}' 백업 탭 생성: '{name}'(구글시트 안·로컬 저장 없음)")


def _main_events(reg, targets: dict, plan: list, now: datetime) -> list:
    """셀독원장 줄 값 바꾸기 + 계정이력 '수정·비밀번호' 줄(원장 반영 _update_account_fields 와 같은 모양)."""
    events = []
    run_id, ts, eff = now.strftime("R%y%m%d-%H%M%S"), now.strftime("%Y-%m-%d %H:%M:%S"), now.strftime("%Y-%m-%d")
    for aid, pw in plan:
        if not targets[aid].in_main or {p.strip() for p in targets[aid].main_pw} == {pw}:
            continue
        rows = reg.account_rows(aid)
        h = HistRow(sheet=SHEET_ACCT, run_id=run_id, ts=ts, eff=eff, account_id=aid,
                    biz=rows[0].acct.get("사업자명", ""), kind=K_EDIT, item=PW, old=rows[0].acct.get(PW, ""),
                    new=pw, source=SOURCE, no=reg.next_no(SHEET_ACCT))
        reg.history.append(h)
        events.append(h)
        for r in rows:
            r.acct[PW] = pw
            r.changed = eff
    return events


def apply_plan(client, reg, targets: dict, plan: list, store, now: datetime, log) -> int:
    """plan = [(계정ID, 샵마인 현재값)] → 백업 탭(쓸 시트만) → 셀독원장(+계정이력) → 정산전용계정 칸 → credstore. 반환 = 바꾼 원장 칸 수."""
    from . import settlement_accounts
    from .registry_gsheet import _hist_line, _insert_top, _main_grid
    from .registry_settle import SHEET_SETTLE
    events = _main_events(reg, targets, plan, now)
    settle = [(aid, pw) for aid, pw in plan if targets[aid].settle_row and targets[aid].settle_pw.strip() != pw]
    _backup(client, ([SHEET_MAIN] if events else []) + ([SHEET_SETTLE] if settle else []), now, log)
    if events:
        client.write_values(SHEET_MAIN, _main_grid(reg), raw=True)
        _insert_top(client, {SHEET_ACCT: [_hist_line(h) for h in sorted(events, key=lambda e: e.no, reverse=True)]})
    if settle:
        pw_col = _col(client.read_values(SHEET_SETTLE)[0], PW, SHEET_SETTLE)
        for aid, pw in settle:
            client.write_values(SHEET_SETTLE, [[pw]], start=f"{_letter(pw_col)}{targets[aid].settle_row}", raw=True)
    n_main = {h.account_id: len(reg.account_rows(h.account_id)) for h in events}
    settled = {aid for aid, _ in settle}
    for aid, pw in plan:
        store.set_password(aid, pw)                       # 정산 로그인 후보 값1(옛 관리대장 값이 남아 먼저 들어가지 않게)
        if store.get_password(settlement_accounts.alt_key(aid)):
            store.set_password(settlement_accounts.alt_key(aid), "")
        log(_applied_line(aid, n_main.get(aid, 0), aid in settled))
    return sum(n_main.values()) + len(settle)


def _applied_line(aid: str, n_main: int, settled: bool) -> str:
    """계정 1개 반영 로그(값 없음)."""
    where = " · ".join(w for w in (f"셀독원장 {n_main}줄" if n_main else "", "정산전용계정 1줄" if settled else "") if w)
    return (f"[샵마인] {aid}: " + (f"원장 비밀번호 {where} 갱신(샵마인 현재값)" if where else "원장 비밀번호는 이미 현재값")
            + " · 정산 로그인 후보도 갱신")


def _letter(idx0: int) -> str:
    from .shopmine_sync import _col_letter
    return _col_letter(idx0)


def sync_registry(client, shopmine: dict, aids: list, *, store, now: datetime, log, apply: bool,
                  refused=None, proven=None, lock_path=None) -> tuple[dict, int]:
    """'샵마인에만(대장 없음)' 계정 중 정산 계정 대조·반영 → ({계정ID: 상태}, 바꾼 원장 칸 수). 정산 계정이 아니면 상태 없음
    (= 그대로 '샵마인에만'). apply=False = 대조만(쓰기·잠금 없음). 실패는 예외로 올림(호출부가 ❌ 문구)."""
    from .registry_lock import DEFAULT_LOCK_PATH, registry_lock
    from .shopmine_sync import ST_REG_DIFF, classify_registry
    lock = registry_lock(lock_path or DEFAULT_LOCK_PATH, on_log=log) if apply else nullcontext()
    with lock:
        reg, targets = read_targets(client, aids, store)
        status = classify_registry(shopmine, {aid: t.values() for aid, t in targets.items()}, refused, proven)
        plan = [(aid, shopmine[aid].strip()) for aid, st in sorted(status.items()) if st == ST_REG_DIFF]
        n = apply_plan(client, reg, targets, plan, store, now, log) if (plan and apply) else 0
    return status, n
