"""실행 때 관리대장(구글) 한 번 읽기 → 사본 json(D-495 · D-498 · D-497 ①).

정산서 배치는 시작 때 이 사본을 만들고 그 실행 동안 사본만 읽는다(같은 입력 = 같은 결과 · D-478). 못 읽으면 RegistryReadError
→ 배치 멈춤(옛 사본·마지막 값으로 대신하지 않음 · D-498 · 전역 D-049).
사본 꼴 = 옛 입력 `ledger.json`(accounts·struck·errors·ledger_ids · 비밀번호 칸은 읽지 않음) + `contracts`(셀독 계약 블록 · D-497):
  contracts = {계정ID: [{"행", "계약일", "계약일_값", "계약종료일", "계약종료일_값", "계약금", "계약금_값", "비고",
                         "품목": [{"상품명", "공급단가", "단가", "수량_글", "수량"}]}]}
  · 칸 원문(글자 그대로)과 읽은 값(_값 · 단가 · 수량)을 함께 둠 — 숫자·날짜 꼴이 아니면(여러 계약이 한 칸에 글로 적힘·'-') 값 = None
    (빈 칸 = 결과 엑셀 입력 칸 D-497 ⑤ · 블록 짝짓기는 settlement_seldoc_registry 가 함).
  · 블록 = 계약일 또는 계약금 칸이 찬 줄에서 시작 · 아래 줄의 공급단가·수량(계약일·계약금 빈 칸 = 병합 칸) = 같은 블록 품목.
"""
from __future__ import annotations

import json
import re
import time
from datetime import date, datetime
from pathlib import Path

from coupang_analytics import config
from coupang_analytics import input_list as IL
from coupang_analytics import registry_model as RM

SNAPSHOT = "관리대장_사본.json"
C_SIGN, C_END, C_PRICE, C_QTY, C_AMOUNT, C_NOTE = "계약일", "계약종료일", "공급단가", "수량", "계약금", "비고(계약관련)"
CONTRACT_SPAN = 6                     # 계약일 칸부터 이 칸 수 안에서 나머지 계약 칸을 찾음(같은 이름 '공급단가'가 상품 칸에도 있음)


class RegistryReadError(RuntimeError):
    """관리대장을 못 읽음 — 정산서 배치 멈춤(D-498)."""


def read_live() -> tuple[str, list, list]:
    """설정 '관리대장(입력)' 링크(gsheet/input_url)를 서비스계정으로 읽음 → (시트명, 값 격자, 취소선 격자). 실 구글 읽기(시험은 바꿈)."""
    from coupang_analytics import appconfig, credstore
    url = appconfig.get("gsheet/input_url", "").strip()
    if not url:
        raise RegistryReadError("관리대장 링크(설정 탭 '관리대장(입력)')가 비어 있음")
    return IL.read_ledger_rows(url, store=credstore.CredStore())


# ── 칸 값 ──
def _text(v) -> str:
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def day_value(v) -> str | None:
    """계약일 칸 → YYYY-MM-DD · 꼴 = 날짜 값·'26.10.12'·'2026-10-12'·'2026.10.12' 하나뿐 · 그 밖(글·여러 날짜) = None."""
    if isinstance(v, datetime):
        return v.date().isoformat()
    if isinstance(v, date):
        return v.isoformat()
    got = RM._canon_date_text(_text(v))                 # 원장 날짜 칸과 같은 규칙('26.8.18'·'2026/8/18' → ISO · 아니면 원문)
    return got if re.fullmatch(r"\d{4}-\d{2}-\d{2}", got) else None


def num_value(v) -> int | None:
    """금액·단가·수량 칸 → 정수 · 꼴 = 숫자 값·'14,859,600'·'840개'·'17,690원' 하나뿐 · '-'·글·여러 값 = None(D-497 ⑤)."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return round(v)
    t = _text(v).replace(",", "").replace(" ", "")
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(원|개)?", t)
    return round(float(m.group(1))) if m else None


# ── 계약 블록 ──
def _contract_cols(header: list[str]) -> dict | None:
    """머리 줄 → {칸 이름: 칸 번호} — 계약일 칸이 없으면 None(계약 블록 없는 대장)."""
    if C_SIGN not in header:
        return None
    i0 = header.index(C_SIGN)
    span = header[i0:i0 + CONTRACT_SPAN]
    return {n: i0 + span.index(n) for n in (C_SIGN, C_END, C_PRICE, C_QTY, C_AMOUNT, C_NOTE) if n in span}


def _cell(row: list, i: int | None):
    return row[i] if i is not None and i < len(row) else None


def _item(row: list, cols: dict, prod: str) -> dict | None:
    price, qty = _cell(row, cols.get(C_PRICE)), _cell(row, cols.get(C_QTY))
    if _text(price) == "" and _text(qty) == "":
        return None
    return {"상품명": prod, "공급단가": _text(price), "단가": num_value(price), "수량_글": _text(qty), "수량": num_value(qty)}


def _block(row: list, cols: dict, row_no: int) -> dict:
    out: dict = {"행": row_no}
    for name, key in ((C_SIGN, "계약일"), (C_END, "계약종료일")):
        v = _cell(row, cols.get(name))
        out[key], out[f"{key}_값"] = _text(v), day_value(v)
    amt = _cell(row, cols.get(C_AMOUNT))
    out.update({"계약금": _text(amt), "계약금_값": num_value(amt), "비고": _text(_cell(row, cols.get(C_NOTE))), "품목": []})
    return out


def contract_blocks(rows: list, active: set) -> dict:
    """값 격자 → {계정ID: [계약 블록]} — 지금 대장 계정(active · 취소선·숨김 계정 뺌)만 · 계약일·계약금 둘 다 빈 계정 = 없음."""
    header, hrow = IL._find_header_row(rows, lambda h: all(n in h for n in IL._REQUIRED))
    cols = _contract_cols(header) if hrow >= 0 else None
    if cols is None:
        return {}
    i_acct, i_prod = header.index(config.IN_COL_ACCOUNT_ID), header.index(config.IN_COL_PRODUCT)
    out: dict = {}
    acct, cur = "", None
    for row_no, row in enumerate(rows[hrow + 1:], start=hrow + 2):
        row = list(row)
        a = _text(_cell(row, i_acct))
        if a and a != acct:
            acct, cur = a, None
        if acct not in active:
            continue
        prod = _text(_cell(row, i_prod)).split("\n")[0].strip()
        if _text(_cell(row, cols.get(C_SIGN))) or _text(_cell(row, cols.get(C_AMOUNT))):
            cur = _block(row, cols, row_no)
            out.setdefault(acct, []).append(cur)
        if cur is not None and (it := _item(row, cols, prod)) is not None:
            cur["품목"].append(it)
    return out


# ── 사본 ──
def snapshot(rows: list, strike: list | None) -> dict:
    """값 격자 → 사본 dict(옛 ledger.json 꼴 + contracts)."""
    il = IL.parse_input_rows(rows, strike)
    accounts = [{"id": a.account_id, "label": a.label, "rep": a.representative,
                 "products": [{"name": p.name, "disc": p.discontinued} for p in a.products]} for a in il.accounts]
    return {"accounts": accounts, "struck": il.struck, "errors": il.errors, "ledger_ids": sorted(il.ledger_account_ids),
            "contracts": contract_blocks(rows, {a.account_id for a in il.accounts})}


def save(dest: Path, read=None, *, tries: int = 3, wait_sec: float = 60.0, log=print) -> Path:
    """관리대장을 읽어(실패 = tries 번까지 wait_sec 쉬고 다시) 사본 저장 → 경로. 끝내 못 읽음·계정 0 = RegistryReadError."""
    last = ""
    for k in range(1, tries + 1):
        try:
            title, rows, strike = (read or read_live)()
            snap = snapshot(rows, strike)
            if not snap["accounts"]:
                raise RegistryReadError(f"관리대장 '{title}' 계정 0개")
            snap["읽은 시각"], snap["시트"] = datetime.now().isoformat(timespec="seconds"), title
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(json.dumps(snap, ensure_ascii=False, indent=1), encoding="utf-8")
            return dest
        except Exception as exc:  # noqa: BLE001 — 링크·권한·인터넷·형식 = 사유를 남기고 다시 · 끝내 못 하면 멈춤
            last = f"{type(exc).__name__}: {str(exc)[:200]}"
            log(f"[관리대장] 읽기 실패 {k}/{tries} — {last}")
            if k < tries:
                time.sleep(wait_sec)
    raise RegistryReadError(f"관리대장 못 읽음({tries}번) — {last}")


def load(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
