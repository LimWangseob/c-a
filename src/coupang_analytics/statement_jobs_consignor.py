"""위탁정산서 배치 실행 경로(레인 B · D-399 계획 설계 3·5·6) — 옛 위탁정산서 xlsx → 새 형식 위탁자정산서 json + 검산 → 검산 통과분만 구글시트.

정산 프로그램 `statements` 명령(레인 A `statement_batch`)이 자식 프로세스에서 `run_job(opts, on_log)` 을 부른다. exe 에는 tools 가 안 들어가므로
도구 본체(옛 `tools/settlement_consignor.py` 의 고르기·검산·저장·시트 쓰기)를 여기로 옮겼다(위치만 · 계산 바꾸지 않음). 도구 2개는 얇은 껍데기.

- 계정별 격리: 계정 하나가 예외를 내면 그 계정만 skipped(사유) · 나머지는 계속(소유자 11-24 '성공 계정만 생성').
- 계약 종료 계정(D-427 · 지금 관리대장에 계정 없음 = 옛 형식 '정산서 없음') = 새 형식도 안 만들고 실패·'확인 필요'로도 안 올림(로그 한 줄).
- 입력 자동 선택(`pick_inputs`): 정산집계 = 정산 폴더의 최신 `정산집계_*.xlsx` · 관리기준 = output 루트 · 기준일 = opts 그대로(없으면 abort ·
  배치 = 회차 날짜) · 발행일 = opts 또는 실행일 · 손 입력 = `output/정산서/입력/`(고정 이름·판정표 2개 없으면 abort) ·
  정산전용상품 = opts 사본 또는 실행 때 한 번 읽어 결과 폴더에 사본(못 읽으면 abort) · 결과 폴더 `_입력.json` = 기준일·발행일·쓴 입력(D-478).
- 시트: 판매 달마다 파일 1개(D-241 ⑥) · 주소 = opts['sheets'] 또는 입력 폴더 `위탁자정산서_시트.json` {"YYYY-MM": 주소} ·
  그 달 시트가 없으면 '확인 필요 — 시트 없음(T-43)'(새 달 파일 만들기 = 소유자 OAuth 1회 뒤 · 발송 없음).

반환 꼴(레인 사이 약속): {"ok": [계정ID], "skipped": [issue], "files": [경로], "abort": str | None, "sheet": 주소 | None, "sheets": {달: 주소}} ·
issue = {"id", "account", "contract", "month", "product", "amount", "reason"}(건마다 1줄 · 한 계정이 여러 줄일 수 있음 · 통제 세션 11-24 요구).
"""
from __future__ import annotations

import contextlib
import io
import json
import sys
from collections.abc import Callable
from dataclasses import replace
from datetime import date
from pathlib import Path

from coupang_analytics import judge_core as JC
from coupang_analytics import judge_digital as JD
from coupang_analytics import judge_names as JNM
from coupang_analytics import judge_newcontract as JN
from coupang_analytics import judge_seldoc_contracts as JSC
from coupang_analytics import judge_seldoc_products as JSP
from coupang_analytics import judge_source as JS
from coupang_analytics import settlement_consignor_gsheet as GS
from coupang_analytics import settlement_consignor_month as CM
from coupang_analytics import settlement_consignor_month_calc as CALC
from coupang_analytics import settlement_statement_context as CTX
from coupang_analytics import settlement_statement_contracts as CT
from coupang_analytics import settlement_statement_source as SRC

OUT_DIR = "위탁자정산서"
SHEETS_FILE = "위탁자정산서_시트.json"
INPUT_RECORD = "_입력.json"         # 결과 폴더의 기준일·발행일·쓴 입력 기록(D-478)
STATS_GLOB = "정산집계_*.xlsx"
NO_SHEET = "확인 필요 — 시트 없음(T-43)"
SKIP_REASON = "정산 받기 실패 계정 — 건너뜀"
ACCOUNTS_DIR = "_내부_계정별"      # 배치 계정별 위탁정산서 엑셀 자리(결과 폴더에 보이는 엑셀 = 전체 1개 · 소유자 12-22 "엑셀은 1개" · D-470)


# ── 옛 tools/settlement_consignor.py 본체(위치만 옮김) ─────────────────
def pick_accounts(accts: list[str], wanted: list[str]) -> list[str]:
    """정산집계 계정 이름 목록에서 계정ID 로 고름(비면 전부) · 못 찾은 ID 가 있으면 중단(조용히 빼지 않음)."""
    if not wanted:
        return list(accts)
    by_id = {SRC.aid_of(a): a for a in accts}
    missing = [w for w in wanted if w not in by_id]
    if missing:
        raise ValueError(f"정산집계에 없는 계정ID: {missing}")
    return [by_id[w] for w in wanted]


def statement_failures(data: dict) -> list[str]:
    """숫자 쪽 검산(1원 이상 차이) + 그리기 쪽 검산(합계) — 빈 목록 = 통과."""
    out = [f"{c['검사']} 차이 {c.get('차이', c.get('검산(실제 = 정산금액 − 공제 − 판매 조정)'))}" for c in CM.failed_checks(data)]
    return out + GS.check(data)


def account_months(src: dict, month: str) -> list[str]:
    months = CM.sale_months(src)
    return [month] if month else months


def _why(exc: Exception) -> str:
    return f"{exc.__class__.__name__}: {exc}"


def _sources(ctx, acct: str) -> list[dict]:
    """계정 하나 → 월 형식 자료(계약 1장마다 · D-473 · 계약 없는 계정 = 계정 1장 · 계약 1건 = 계정 1장에 그 계약 표시) ·
    계약 2건 이상 = 계약 장마다 'whole'(계정 1장 계산 · 9 적용 비중 = 계정이 그 달 고른 쪽 D-476 → 장 합 = 계정)."""
    out = []
    pairs = CT.month_accounts(ctx, acct)
    whole = CM.account_source(ctx, acct) if any(a is not None for _doc, a in pairs) else None
    for doc, a in pairs:
        src = CM.account_source(ctx, acct) if a is None else {**CM.account_source(ctx, acct, a), "whole": whole}
        src["contract"] = doc
        out.append(src)
    return out


def build_all(ctx, accts: list[str], month: str, judge: CM.ConsignorJudge, log=print,
              empty: list | None = None, names_ai: Callable | None = None) -> tuple[list[dict], list[tuple]]:
    """계정(계약 1장) × 판매 달 → ([{account, contract, month, data, failures}], [(계정ID, 달 또는 '', 사유)]) — 계약 장마다 기존 계산 1번.
    계정(또는 그 달) 하나의 예외 = 그 계정(달)만 실패 목록에 · 나머지는 계속(계정별 격리) ·
    empty = 판매 달이 없어 월 자료 0개인 장 [(계정ID, 문서ID, 사유)](사유 없이 0개로 끝내지 않음 · T-231) ·
    names_ai = 상품이름 AI 판정(D-501 ⑤ · `names_hook`) — 계정의 월 자료에 '상품명 판정 후보'가 있으면 불러 새 판정이 기록되면
    그 계정 월 자료만 새 판정표로 다시 만듦(기존 계산 결과 src 그대로 · 금액 같음 · 상품 줄 묶음만) · None = 안 물음(손 실행)."""
    out: list = []
    failed: list = []
    for acct in accts:
        try:
            srcs = _sources(ctx, acct)
        except Exception as exc:  # noqa: BLE001 — 계정 하나의 오류 = 그 계정만 실패(사유 보고) · 다른 계정은 계속
            failed.append((SRC.aid_of(acct), "", _why(exc)))
            log(f"❌ {SRC.aid_of(acct)} 위탁자정산서 못 만듦 — {_why(exc)}")
            continue
        mark = (len(out), len(failed), len(empty) if empty is not None else 0)
        for src in srcs:
            _months(src, month, judge, out, failed, log, empty)
        new = names_ai(srcs, out[mark[0]:], judge) if names_ai is not None and srcs else None
        if new is not None:
            judge = new
            del out[mark[0]:], failed[mark[1]:]
            if empty is not None:
                del empty[mark[2]:]
            log(f"  {JNM.TAG} {srcs[0]['aid']} 새 판정 기록 → 이 계정 위탁자정산서 다시 만듦(상품 줄 묶음만 바뀜)")
            for src in srcs:
                _months(src, month, judge, out, failed, log, empty)
    return out, failed


def _months(src: dict, month: str, judge: CM.ConsignorJudge, out: list, failed: list, log, empty: list | None = None) -> None:
    """계약 장(또는 계정 1장) 하나 × 판매 달 · 판매 달 0개(달을 고르지 않은 실행) = empty 에 사유 1줄."""
    doc = src.get("contract") or ""
    tag = f"{src['aid']}{' ' + doc[:8] if doc else ''}"
    months = account_months(src, month)
    if not months and empty is not None:
        since = getattr(src.get("cstart"), "month", "") or ""
        why = (f"위탁자정산서 판매 달 없음 — 월 정산서 0개(정산집계·정산 예정에 2026 판매가 없음"
               f"{' · 계약 시작 ' + since + ' 이후' if since else ''}) · 위탁정산서 엑셀은 발행")
        empty.append((src["aid"], doc, why))
        log(f"⚠ {tag} {why}")
    for m in months:
        try:
            data = CM.build_month(None, src, m, judge)
            data["contract"] = doc                                   # 계약 1장(D-473 · 빈 칸 = 계정 1장) — 시트 탭 이름
            fails = statement_failures(data)
        except Exception as exc:  # noqa: BLE001 — 그 달만 실패(사유 보고)
            failed.append((src["aid"], m, _why(exc)))
            log(f"❌ {tag} {m} 위탁자정산서 못 만듦 — {_why(exc)}")
            continue
        out.append({"account": src["aid"], "contract": doc, "month": m, "data": data, "failures": fails})
        log(f"{'✅' if not fails else '❌'} {tag} {m} 정산 {data['settle_amount']:,} · 확정 전 {data['pending_total']:,}"
            + (f" · 검산 실패 {len(fails)}" if fails else ""))


def summary_row(r: dict) -> dict:
    d = r["data"]
    return {"계정": r["account"], "계약": r.get("contract") or "", "달": r["month"], "상태": d["status"], "판매 금액": d["lines"][0]["amount"],
            "상품 정산액": d["product_subtotal"], "9 반영": d["common"]["total_applied"],
            "10 별도": sum(x["amount"] for x in d["separate"]), "이번 정산 금액": d["settle_amount"],
            "확정 전": d["pending_total"], "검산 실패": r["failures"]}


def json_path(out: Path, r: dict) -> Path:
    """{계정ID}[_{문서ID 앞 8}]_{YYYYMM}.json — 계약 1장(D-473)이면 문서ID 를 넣음."""
    doc = (r.get("contract") or "")[:8]
    return out / OUT_DIR / f"{r['account']}{'_' + doc if doc else ''}_{r['month'].replace('-', '')}.json"


def save(results: list[dict], out: Path, record: dict | None = None) -> Path:
    """계정·달 json(기준일 basis_date · 발행일 issued_date) + `_요약.json` + record 있으면 `_입력.json`(D-478)."""
    folder = out / OUT_DIR
    folder.mkdir(parents=True, exist_ok=True)
    if record is not None:
        (folder / INPUT_RECORD).write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in results:
        data = {**r["data"], "issued_date": record["발행일"]} if record else r["data"]
        json_path(out, r).write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    (folder / "_요약.json").write_text(json.dumps([summary_row(r) for r in results], ensure_ascii=False, indent=1, default=str),
                                     encoding="utf-8")
    return folder


def write_sheet(sheet: str, results: list[dict], issued: str, log=print, client=None) -> None:
    if client is None:
        from coupang_analytics.gsheet_api import GSheetClient   # 시트를 쓸 때만(오프라인 실행은 구글 모듈 안 읽음)
        client = GSheetClient(sheet, on_log=log)
    plan = GS.write_statement(client, [r["data"] for r in results], issued, log=log)
    log(f"✅ 시트 반영 — 탭 {len(plan.tabs)}개")


# ── 입력 자동 선택 ───────────────────────────────────────────
def latest_file(folder: Path, pattern: str) -> Path | None:
    """이름 순 마지막(파일 이름의 yymmdd_hhmmss 순서 = 만든 순서)."""
    got = sorted(p for p in folder.glob(pattern) if p.is_file()) if folder.is_dir() else []
    return got[-1] if got else None


def _opt_path(opts: dict, key: str) -> Path | None:
    v = opts.get(key)
    return Path(v) if v else None


def _path(opts: dict, key: str, default: Path) -> Path:
    return _opt_path(opts, key) or default


def pick_inputs(opts: dict, read=None) -> tuple[CTX.StatementArgs | None, list[str], str | None]:
    """opts → (StatementArgs, 안내 줄, abort 사유). 빠진 입력(기준일·손 입력·판정표·정산집계·정산 폴더) = abort 에 이름 ·
    정산전용상품 사본 없음 = 시트를 한 번 읽어 결과 폴더에 저장(read = 시험용) · 못 읽음 = abort(D-478)."""
    output = Path(opts.get("output") or opts["managed_output"])
    basis, issued = opts.get("basis") or "", opts.get("issued") or f"{date.today():%Y-%m-%d}"
    settle_dir = _path(opts, "settle_dir", output / "정산")
    inputs = _path(opts, "inputs", output / "정산서" / "입력")
    stats = _opt_path(opts, "stats") or latest_file(settle_dir, STATS_GLOB)
    out = _path(opts, "out", output / "정산서" / f"위탁정산서_{date.fromisoformat(issued):%y%m%d}")
    miss = [] if basis else ["기준일(basis · 실행일로 대신하지 않음 · D-478)"]
    miss += [f"정산 폴더 {settle_dir}"] if not settle_dir.is_dir() else []
    ledger = _opt_path(opts, "ledger")                    # 배치 = 실행 때 읽은 관리대장 사본(D-495) · 없음 = 입력 폴더 ledger.json
    miss += [f"관리대장 사본 {ledger}"] if ledger is not None and not ledger.is_file() else []
    miss += [f"입력 {n}" for n in CTX.missing_inputs(inputs, has_ledger=ledger is not None) + CM.missing_judges(inputs)]
    if stats is None or not stats.is_file():
        miss.append(f"정산집계 파일({settle_dir / STATS_GLOB})")
    if miss:
        return None, [], f"입력 없음 — {', '.join(miss)}"
    date.fromisoformat(basis)
    args = CTX.StatementArgs(out=out, managed_output=_path(opts, "managed_output", output), settle_dir=settle_dir, stats=stats,
                             basis=basis, inputs=inputs, issued=issued, settle_only=_opt_path(opts, "settle_only"),
                             only=tuple(opts.get("only") or ()), seldoc_inputs=_opt_path(opts, "seldoc_inputs"), ledger=ledger)
    copied = args.settle_only is None
    try:
        args = CTX.with_settle_only(args, read)          # 한 실행 = 사본 1개(옛 형식·새 형식이 같은 사본 · D-478)
    except CTX.SettleOnlyError as exc:
        return None, [], f"{exc} — 빈 값으로 계속하지 않음(D-478)"
    notes = [f"정산집계 = {stats.name} · 기준일 {basis} · 발행 {issued} · 입력 = {inputs}",
             f"정산전용상품 = {'이번 실행 때 읽은 시트 사본 ' if copied else '사본 '}{args.settle_only}"]
    return args, notes, None


def judge_ask_maker(opts: dict, on_log) -> Callable | None:
    """판정 AI(D-501 ③~⑥) = 배치·앱·손·개발 실행 모두 켬(D-504 실행 방법 같음) → 앱 OpenAI 키 ask 를 만드는 함수(물을 것이 있을 때만 부름) ·
    opts judge_ai False = 끔(소유자 검증 지시 때만 · 오프라인 시험) · opts judge_ask = 시험용 가짜 ask."""
    if opts.get("judge_ask") is not None:
        return lambda: opts["judge_ask"]
    if opts.get("judge_ai", True):
        return lambda: JC.openai_ask_from_store(on_log, JD.TAG)
    return None


def judge_digital(args: CTX.StatementArgs, opts: dict, on_log) -> None:
    """정산서 읽기 전 가전 판정 빈 곳 AI 1번(보관소에 기록 → 옛·새 형식 정산서가 같은 판정으로 읽음) · 실패 = 그날 판정 없음(그 상품 = 구분 모름)."""
    make = judge_ask_maker(opts, on_log)
    if make is None:
        return
    try:
        CTX.judge_digital_ai(args, make, on_log)
    except Exception as exc:  # noqa: BLE001 — 판정 단계 장애 = 정산서는 지금처럼(판정 빈 상품 = 구분 모름) · 사유 로그(조용히 넘기지 않음)
        on_log(f"  {JD.TAG} ⚠ 가전 AI 판정 못 함 — {_why(exc)} · 판정 빈 상품 = 구분 모름(다음 실행에서 다시)")


def judge_newcontract(args: CTX.StatementArgs, opts: dict, on_log) -> None:
    """정산서 읽기 전 신규계약자현황 행 짝 빈 곳 AI 1번(D-501 ④ · 켜는 조건 = 가전과 같음) · 엑셀 없음 = 아무것도 안 함 ·
    실패 = 그날 판정 없음(그 행 계약일 안 씀 · 다음 실행에서 다시)."""
    make = judge_ask_maker(opts, on_log)
    if make is None:
        return
    try:
        CTX.judge_newcontract_ai(args, make, on_log)
    except Exception as exc:  # noqa: BLE001 — 판정 단계 장애 = 정산서는 확정·규칙 짝만으로 · 사유 로그(조용히 넘기지 않음)
        on_log(f"  {JN.TAG} ⚠ 신규계약자 짝 AI 판정 못 함 — {_why(exc)} · 짝 못 정한 행 = 계약일 안 씀(다음 실행에서 다시)")


def judge_source(args: CTX.StatementArgs, opts: dict, on_log):
    """정산서 읽기 전 관리상품 출처 판정 빈 곳(돈이 걸린 대장 밖 상품) 규칙·AI 1번(D-501 ⑥ · 켜는 조건 = 가전과 같음) →
    판정 뒤 공통 자료 ctx(새 형식 단계가 다시 읽지 않고 씀) · AI 끔·실패 = None(그날 판정 없음 · 그 상품 = 금액 밖 · 다음 실행에서 다시) ·
    opts judge_history_read = 시험용 원장 상품이력 읽기 가짜."""
    make = judge_ask_maker(opts, on_log)
    if make is None:
        return None
    try:
        return CTX.judge_source_ai(args, make, on_log, opts.get("judge_history_read"))
    except Exception as exc:  # noqa: BLE001 — 판정 단계 장애 = 정산서는 확정·보관소 판정만으로 · 사유 로그(조용히 넘기지 않음)
        on_log(f"  {JS.TAG} ⚠ 관리상품 출처 판정 못 함 — {_why(exc)} · 판정 빈 대장 밖 상품 = 금액 밖(다음 실행에서 다시)")
        return None


def judge_products(args: CTX.StatementArgs, opts: dict, on_log, ctx):
    """정산서 읽기 전 셀독 상품 → 계약 판정 빈 곳(대상 계약 2건 이상 계정의 판정 없는 관리 상품) 규칙·AI 1번(D-501 ⑦ · 켜는 조건 = 가전과 같음) →
    계약일을 다시 읽은 ctx(⑥ ctx 없음 = 여기서 `CTX.load` · 새 형식 단계가 그대로 씀) · AI 끔 = ctx 그대로 ·
    실패 = ctx 그대로(그날 판정 없음 · 그 상품 = 지금처럼 미배정 장 + 그 계정 셀독 정산서 막음 · 다음 실행에서 다시)."""
    make = judge_ask_maker(opts, on_log)
    if make is None:
        return ctx
    try:
        return JSP.judge_products_ai(ctx if ctx is not None else CTX.load(args), make, on_log)
    except Exception as exc:  # noqa: BLE001 — 판정 단계 장애 = 정산서는 확정·보관소 판정만으로 · 사유 로그(조용히 넘기지 않음)
        on_log(f"  {JSP.TAG} ⚠ 셀독 상품군 판정 못 함 — {_why(exc)} · 판정 없는 관리 상품 = 미배정 장(셀독 정산서 막음 · 다음 실행에서 다시)")
        return ctx


def judge_contracts(args: CTX.StatementArgs, opts: dict, on_log) -> None:
    """정산서 읽기 전 셀독 계약 ↔ 관리대장 계약 블록 짝 1번(D-497 · 규칙 → 남는 것 AI · 켜는 조건 = 가전과 같음 · 보관소) —
    계약일 ①(D-472)·계약 1장(D-473)·셀독 정산서가 같은 '계약'을 읽음. 관리대장 사본 없음(옛 ledger.json 손 실행) = 안 함(로그) ·
    실패 = 사유 로그(보관소 그대로 · 다음 실행에서 다시)."""
    if args.ledger is None:
        on_log(f"  {JSC.TAG} 관리대장 사본 없음(실행 때 읽은 사본만 계약 블록이 있음 · D-495) — 셀독 계약 짝 안 함(보관소 그대로)")
        return
    try:
        JSC.pair_inputs(args.seldoc_inputs or args.inputs.parent / CTX.SELDOC_DIR, args.ledger, CTX.people(args),
                        judge_ask_maker(opts, on_log), on_log)
    except Exception as exc:  # noqa: BLE001 — 판정 단계 장애 = 사유 로그(조용히 넘기지 않음) · 정산서는 확정·보관소 판정으로
        on_log(f"  {JSC.TAG} ⚠ 셀독 계약 짝 못 함 — {_why(exc)} · 보관소 그대로(다음 실행에서 다시)")


def judge_before(args: CTX.StatementArgs, opts: dict, on_log):
    """정산서 읽기 전 판정 단계 셀독 계약 짝(D-497) → ③ 가전 → ④ 신규계약자 짝 → ⑥ 출처 → ⑦ 셀독 상품군(배치·손 실행 같은 순서 · D-504) → 공통 자료 ctx 또는 None.
    ③④ 보관소는 ⑥ 의 `load` 가 읽고 ⑦ 은 그 ctx 의 계약일을 다시 읽으므로 ctx 에 넷 다 들어 있음(새 형식 단계가 이 ctx 를 씀 = 다시 안 읽음) ·
    옛 형식(`_xlsx`)은 스스로 읽으므로 ⑦ 보관소도 읽음."""
    if judge_ask_maker(opts, on_log) is None:
        on_log("  [판정 AI] 끔(opts judge_ai False · 소유자 검증 지시 때만) — 판정 빈 곳 = 확정·규칙 판정만 · 출처·상품군 판정 단계 안 함")
    judge_contracts(args, opts, on_log)
    judge_digital(args, opts, on_log)
    judge_newcontract(args, opts, on_log)
    return judge_products(args, opts, on_log, judge_source(args, opts, on_log))


def names_hook(args: CTX.StatementArgs, opts: dict, on_log) -> Callable | None:
    """상품이름 판정 AI(D-501 ⑤ · 켜는 조건 = 가전과 같음 · 끔(opts judge_ai False) = None · D-504) → build_all 의 names_ai.
    계정마다 월 자료 '상품명 판정 후보'(판정 없는 등록상품) + '상품명 AI 판정 근거' 중 근거 지문 다른 것만 물음 · 키 = 물을 상품이 처음 나올 때 1번 읽음 ·
    새 판정 기록 = 새 판정표(확정 + 보관소) 돌려줌 · 없음·실패 = None(그 상품 = 지금처럼 혼자 한 줄 · 다음 실행에서 다시)."""
    make = judge_ask_maker(opts, on_log)
    if make is None:
        return None
    held: dict = {}

    def hook(srcs: list, results: list, judge: CM.ConsignorJudge) -> CM.ConsignorJudge | None:
        cands: dict = {}
        kept: dict = {}                     # 보관소 AI 상품의 근거 원문(근거 지문 대조 · D-098 ①)
        for r in results:
            ev = r["data"].get("_근거") or {}
            cands.update(ev.get("상품명 판정 후보") or {})
            kept.update(ev.get("상품명 AI 판정 근거") or {})
        if not cands and not kept:
            return None
        aid = srcs[0]["aid"]
        fixed = judge.names if judge.names_fixed is None else judge.names_fixed
        try:
            if "store" not in held:
                held["store"] = JNM.store_for(args.inputs, fixed)
            names: dict = {}
            for s in srcs:
                for k, v in CALC.product_names(s).items():
                    names.setdefault(k, v)
            if not JNM.todo(held["store"], aid, cands, names, kept)[0]:
                return None
            if "ask" not in held:
                held["ask"] = make()
            put = JNM.judge_account(held["store"], aid, judge.names.get(aid, []), cands, names, held["ask"], on_log, kept)
        except Exception as exc:  # noqa: BLE001 — 판정 단계 장애 = 그 계정 지금처럼(판정 없는 상품 = 혼자 한 줄) · 사유 로그
            on_log(f"  {JNM.TAG} ⚠ {aid} 상품이름 AI 판정 못 함 — {_why(exc)} · 판정 없는 상품 = 혼자 한 줄(다음 실행에서 다시)")
            return None
        return replace(judge, names=JNM.merged(fixed, held["store"]), names_fixed=fixed) if put else None
    return hook


def input_record(args: CTX.StatementArgs) -> dict:
    """결과 폴더 `_입력.json` — 같은 입력으로 다시 돌릴 때 쓸 기준일·발행일·입력 경로(D-478)."""
    return {"기준일": args.basis, "발행일": args.issued, "정산집계": str(args.stats), "입력 폴더": str(args.inputs),
            "정산전용상품 사본": str(args.settle_only), "판정표": [str(args.inputs / n) for n in (CM.ADDED_FILE, CM.NAMES_FILE)],
            "관리 기준 output": str(args.managed_output), "정산 폴더": str(args.settle_dir),
            "관리대장 사본": str(args.ledger or args.inputs / CTX.LEDGER_JSON)}


def sheet_map(opts: dict, inputs: Path) -> dict:
    """{판매 달 YYYY-MM: 시트 주소·ID} — opts['sheets'] 우선 · 없으면 입력 폴더의 선택 파일 · 둘 다 없으면 빈 표."""
    if opts.get("sheets") is not None:
        return dict(opts["sheets"])
    p = inputs / SHEETS_FILE
    if not p.is_file():
        return {}
    return {k: v for k, v in json.loads(p.read_text(encoding="utf-8")).items() if not k.startswith("_") and v}


# ── 실행 ────────────────────────────────────────────────────
class _Lines(io.TextIOBase):
    """print 출력을 줄마다 on_log 로(옛 도구의 print 를 그대로 보고에 남김). on_log 를 부를 땐 원래 stdout 으로 되돌림
    (on_log 가 print 여도 되돌아 들어오지 않음)."""

    def __init__(self, on_log: Callable[[str], None]):
        self.on_log, self.buf, self.orig = on_log, "", sys.stdout

    def _emit(self, line: str) -> None:
        with contextlib.redirect_stdout(self.orig):
            self.on_log(line)

    def write(self, s: str) -> int:
        self.buf += s
        while "\n" in self.buf:
            line, self.buf = self.buf.split("\n", 1)
            self._emit(line)
        return len(s)

    def flush(self) -> None:
        if self.buf:
            self._emit(self.buf)
            self.buf = ""


def _xlsx(args: CTX.StatementArgs, skip: tuple, on_log) -> tuple[dict | None, str | None]:
    """계정별 엑셀 = 결과 폴더 안 내부 폴더(ACCOUNTS_DIR · 셀독 단계·차이 비교만 읽음) · 결과 폴더에 보이는 엑셀 = 전체 1개(D-470 · PDF 안 만듦)."""
    from coupang_analytics import settlement_statements as ST
    w = _Lines(on_log)
    try:
        with contextlib.redirect_stdout(w):
            return ST.run(args, skip=skip, accounts_dir=args.out / ACCOUNTS_DIR), None
    except Exception as exc:  # noqa: BLE001 — 공통 자료를 못 읽음(정산집계 옛 형식 등) = 이 작업 전체 중단(사유 보고)
        return None, f"위탁정산서 공통 자료 못 읽음 — {_why(exc)}"
    finally:
        w.flush()


def _consignor(args: CTX.StatementArgs, skip: tuple, on_log, empty: list,
               names_ai: Callable | None = None, ctx=None) -> tuple[list, list, dict, str | None]:
    """(결과, 실패, {계정ID: 정산집계 계정 이름}, abort) — skip = 정산 받기 실패 계정 + 계약 종료 계정(옛 형식 '정산서 없음' · D-427) ·
    empty = 판매 달 없는 장(build_all) · names_ai = 상품이름 AI 판정(`names_hook` · D-501 ⑤) ·
    ctx = 판정 단계(`judge_before`)가 판정 뒤 돌려준 공통 자료(있으면 다시 안 읽음 · 없음 = 여기서 `CTX.load`)."""
    try:
        ctx = ctx if ctx is not None else CTX.load(args)
        judge = CM.load_judge(inputs=args.inputs)
    except Exception as exc:  # noqa: BLE001 — 공통 자료·판정표를 못 읽음 = 새 형식 전체 중단(사유 보고)
        return [], [], {}, f"위탁자정산서 공통 자료 못 읽음 — {_why(exc)}"
    on_log(CTX.cstart_line(ctx))
    accts = [a for a in ctx.accts if (not args.only or SRC.aid_of(a) in args.only) and SRC.aid_of(a) not in skip]
    results, failed = build_all(ctx, accts, "", judge, log=on_log, empty=empty, names_ai=names_ai)
    return results, failed, {SRC.aid_of(a): a for a in ctx.accts}, None


def _sheets(opts: dict, args: CTX.StatementArgs, good: list[dict], skipped: list, on_log, client_for) -> dict:
    """검산 통과 + 성공 계정 자료만 판매 달마다 그 달 시트에(시트 없으면 '확인 필요 — 시트 없음') → {달: 그린 시트 주소}."""
    sheets, drawn = sheet_map(opts, args.inputs), {}
    for m in sorted({r["month"] for r in good}):
        rs = [r for r in good if r["month"] == m]
        if not sheets.get(m):
            skipped.append(issue(f"시트 {m}", f"{NO_SHEET} · 반영 못 한 계정 {len(rs)}곳", month=m,
                                 amount=sum(r["data"]["settle_amount"] for r in rs)))
            continue
        try:
            write_sheet(sheets[m], rs, args.issued, log=on_log, client=client_for(sheets[m]) if client_for else None)
        except Exception as exc:  # noqa: BLE001 — 그 달 시트만 실패(사유 보고) · 다른 달은 계속
            skipped.append(issue(f"시트 {m}", f"시트 쓰기 실패 — {_why(exc)}", month=m))
            continue
        drawn[m] = sheets[m]
    return drawn


def issue(id_: str, reason: str, *, account: str = "", month: str = "", product: str = "", amount=None, contract: str = "") -> dict:
    """확인 필요 1건(운용자가 로그 없이 보게 · 레인 A 가 '확인 필요' 탭·상태 카드에 씀) — id = 계정ID · '계정ID:상품:등록상품ID' 또는 '시트 YYYY-MM' ·
    account = 정산집계 계정 이름 · contract = 계약(계약 1장 문서ID · D-473 · 없으면 빈 칸) · product = 상품명(있으면) · amount = 금액(있으면 · 원) ·
    month = 판매 달(있으면) · reason = 사유."""
    return {"id": id_, "account": account, "contract": contract, "month": month, "product": product, "amount": amount, "reason": reason}


def _contract_issues(st: dict, names: dict) -> list:
    """계약 1장 확인 필요(D-473) — 판정표 미배정 상품(내부용 장으로) · 판정표 갱신 필요 · 쿠팡 별도 보상을 그 달 비율로 못 나눔(D-475)."""
    return [issue(f"{aid}:상품:{pid}" if pid else aid, why, account=names.get(aid, aid), product=f"{pid} {name or ''}".strip(),
                  amount=amt, contract=doc) for aid, doc, pid, why, name, amt in st.get("contract_issues") or []]


def _excluded(results: list, names: dict) -> list:
    """못 나눠 금액에서 뺀 정산 예정분(D-262 ③ · 정산서는 발행 = 계정 성공 그대로) → 확인 필요 줄."""
    return [issue(r["account"], f"정산 예정분을 상품으로 못 나눔(그 금액만 빼고 정산서는 발행 · D-262 ③) — {x['판매 방식']} 판매 {x['판매']:,} — {x['사유']}",
                  account=names.get(r["account"], r["account"]), month=r["month"], amount=x["정산"])
            for r in results for x in r["data"].get("pending_excluded") or []]


def _checked(results: list, names: dict) -> list:
    """그 달 상태 '확인 필요' 사유(보류 해제 규칙 미확정 · 정산일 지난 최종액 회차 없음 — 금액 그대로 발행 · 상태 칸·위탁자 머리 D-402 는 그대로)
    → 확인 필요 줄 1건씩(T-198 ④ · 옛 = 내부 근거 탭에만 있어 운용자가 못 봄)."""
    return [issue(r["account"], f"정산서 상태 사유(그 달 정산서는 발행) — {n}", account=names.get(r["account"], r["account"]), month=r["month"])
            for r in results for n in r["data"].get("check_notes") or []]


def _merge(st: dict, results: list, failed: list, skip: dict, names: dict, empty: list | None = None) -> tuple[list, list, set]:
    """계정별 결과 합치기 → (ok 계정ID, skipped = 건마다 issue 1줄, 시트에 넣을 수 있는 계정ID).
    시트 대상 = 옛 정산서를 만든 위탁 계정(우리 사업자 = 통보 제외) 중 새 형식 계정 단위 실패가 없는 곳 — 그 안에서도 검산 통과한 달만 씀 ·
    empty(판매 달 없는 장) = 확인 필요 줄만(실패 아님 · ok 그대로 · T-231)."""
    out = [issue(aid, f"{SKIP_REASON}{' — ' + why if why else ''}") for aid, why in skip.items()]
    out += [issue(aid, f"위탁정산서 못 만듦 — {reason}") for aid, reason in st["failed"]]
    out += [issue(aid, f"위탁자정산서 못 만듦 — {reason}", month=m) for aid, m, reason in failed]
    out += [issue(r["account"], f"검산 실패(그 달 시트 반영 안 함) — {' / '.join(r['failures'])}", month=r["month"],
                  amount=r["data"]["settle_amount"]) for r in results if r["failures"]]
    for x in out:
        x["account"] = names.get(x["id"], x["id"])
    bad = {x["id"] for x in out}
    ok = [aid for aid in st["made_ids"] if aid not in bad]
    out += _excluded(results, names) + _checked(results, names) + _contract_issues(st, names)
    out += [issue(aid, why, account=names.get(aid, aid), contract=doc) for aid, doc, why in empty or ()]
    sheet_ok = set(st["made_ids"]) - set(st.get("own_ids") or ()) - {aid for aid, m, _ in failed if not m}
    return ok, out, sheet_ok


def skip_ids(opts: dict) -> dict:
    """건너뛸 계정 → {계정ID: 사유} — skip_accounts {계정명('대표자-사업자-계정ID'): 사유}(레인 A) · skip [계정ID]."""
    out = {SRC.aid_of(str(name)): str(why or "") for name, why in (opts.get("skip_accounts") or {}).items()}
    out.update({str(aid): out.get(str(aid), "") for aid in opts.get("skip") or ()})
    return out


def run_job(opts: dict, on_log: Callable[[str], None], *, client_for=None, read=None) -> dict:
    """위탁정산서 배치 1회. opts = output(루트 · 없으면 managed_output) · managed_output · settle_dir · inputs · stats · basis · issued ·
    out · skip_accounts({계정명: 사유}) · skip([계정ID]) · only(시험용) · settle_only(정산전용상품 사본) · sheet / write_sheet(bool · 시트 반영) · sheets({달: 주소}) · 그 밖의 칸(cycle·run_id·log 등)은 안 씀.
    결과 = 약속 4칸 + sheet(이번에 그린 가장 최근 판매 달 시트 주소 · 없으면 None) + sheets({달: 그린 주소}).
    client_for = 시험용(주소 → 가짜 시트 클라이언트) · read = 시험용(정산전용상품 시트 읽기 가짜)."""
    args, notes, abort = pick_inputs(opts, read)
    skip = skip_ids(opts)
    if abort:
        on_log(f"❌ 시작 전 중단 — {abort}")
        return _result([], [], [], abort)
    assert args is not None
    for n in notes:
        on_log(n)
    judged = judge_before(args, opts, on_log)        # ⑥ 뒤 ctx = 새 형식 단계가 씀(공통 자료 읽기 = ⑥ · 옛 형식 2번)
    st, abort = _xlsx(args, tuple(skip), on_log)
    if abort:
        return _result([], [], [], abort)
    assert st is not None
    acc = str(args.out / ACCOUNTS_DIR)
    ended = tuple(aid for aid, _why in st["none"])     # 계약 종료(D-427) = 옛 형식과 같은 판정 · 새 형식도 안 만듦(확인 필요 아님)
    pmap, made = str(args.out / CTX.MAP_CSV), list(st["made_ids"])       # 셀독 단계가 읽음(T-231)
    empty: list = []
    results, failed, names, abort = _consignor(args, tuple(skip) + ended, on_log, empty, names_hook(args, opts, on_log), judged)
    if abort:
        return _result([], [], st["files"], abort, accounts_dir=acc, people_map=pmap, made_accounts=made)
    folder = save(results, args.out, input_record(args))
    files = st["files"] + [str(json_path(args.out, r)) for r in results] + [str(folder / "_요약.json"), str(folder / INPUT_RECORD)]
    ok, skipped, sheet_ok = _merge(st, results, failed, skip, names, empty)
    drawn: dict = {}
    if opts.get("sheet") is True or opts.get("write_sheet"):
        good = [r for r in results if r["account"] in sheet_ok and not r["failures"]]
        drawn = _sheets(opts, args, good, skipped, on_log, client_for)
    on_log(f"위탁정산서 배치 — 성공 {len(ok)}곳 · 확인 필요 {len(skipped)}건 · 파일 {len(files)}개 · 그린 시트 {len(drawn)}개")
    return _result(ok, skipped, files, None, drawn, accounts_dir=acc, blocks=st.get("contract_blocks") or {},
                   people_map=pmap, made_accounts=made)


def _result(ok: list, skipped: list, files: list, abort: str | None, drawn: dict | None = None, *, accounts_dir: str | None = None,
            blocks: dict | None = None, people_map: str | None = None, made_accounts: list | None = None) -> dict:
    """accounts_dir = 계정별·계약별 엑셀 폴더(④ 셀독 단계·차이 비교가 읽음 · 엑셀 못 만들고 중단 = None) ·
    contract_blocks = {계정ID: [(등록상품ID, 사유, 상품명, 금액)]} 판정표가 막는 상품(셀독 단계가 그 계정 셀독 정산서를 막음 · D-473) ·
    people_map = 이번에 쓴 사업자 대응표(정산집계 계정 전부 · 셀독 단계가 읽음 · T-231) · made_accounts = 위탁정산서 엑셀을 만든 계정ID."""
    drawn = drawn or {}
    return {"ok": ok, "skipped": skipped, "files": files, "abort": abort,
            "sheet": drawn[max(drawn)] if drawn else None, "sheets": dict(drawn), "accounts_dir": accounts_dir,
            "contract_blocks": dict(blocks or {}), "people_map": people_map, "made_accounts": list(made_accounts or ())}
