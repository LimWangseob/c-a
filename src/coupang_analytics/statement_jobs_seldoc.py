"""셀독 정산서 배치 작업(D-399 레인 D · T-25 4단계) — 상품군 위탁정산서(groups) → 셀독 정산서(make) 를 한 번에.

`run_job(opts, on_log) -> {"ok": [id], "skipped": [건너뜀], "files": [경로], "sheets": [시트], "group_files": [경로], "abort": str|None}`
- 파일 = 계약자(계정)마다 1개(D-492 · `settlement_seldoc_book`): 첫 시트 '전체 요약' + 계약마다 1장 양식 시트(진행 중 먼저·종료 뒤) ·
  ok = 만든 계약(계정ID:문서ID) · files = 파일 · sheets = {"id", "file", "sheet", "state"}(계약마다 어느 파일 어느 시트인지).
- 건너뜀 = {"id", "reason", "kind"(건너뜀|확인 필요), "aid", "doc_id", "product_id", "상품명", "금액", "사유"} — 로그를 읽지 않아도
  운용자가 알 수 있게(소유자 11-24 '확인필요는 로그를 분석해야 만 인식됨') · 관리대장에 없는 상품 등 = 상품 단위 줄(id = 계정ID:상품:등록상품ID).
- 계약 종료 계정(D-427 · 관리기준 폴더 groups.managed_output 의 지금 결과 엑셀에 계정 없음) = 셀독 정산서 안 만들고 건너뜀·확인 필요 줄도
  없음(안내 로그 한 줄 · 위탁정산서도 없음). 관리기준 폴더를 안 주면 가리지 못함(그 계정은 '위탁정산서 0개'로 그 계약만 건너뜀).
- 계약별 격리: 판정 없음·규칙 밖 유형·DB 에 없음·위탁정산서 1개 아님·같은 이름 파일·투자형 남은 지급 근거 없음(판정표 '남은지급확인')
  = 그 계약만 skipped · 나머지 계약은 만든다(고객용 정산서에 '확인 필요' 같은 내부 글자를 쓰지 않음 · D-221 ②).
  미확정 계약이 있는 계정의 나머지 계약 = 상품군 정산서로만(계정 전체 숫자를 한 계약에 몰지 않음 · `SS.Skip.held`).
- abort = 입력 자체가 없을 때만(셀독 입력 폴더의 판정표·사업자 대응표·계약 DB 사본 없음 · DB '관리대상' 칸 없음 · 날짜 틀림).
- strict(손 실행 기본) = 예전처럼 막는 사유가 하나라도 있으면 아무 파일도 만들지 않고 abort.
- 입력 위치 기본 = `<root>\\output\\정산서\\입력_셀독\\`(판정표·대응표·계약 DB 사본 `계약서_정밀분석_DB*.xlsx` 1개) · `seldoc_inputs`·`db` = 덮어쓰기용.
숫자 계산 없음 — 쿠팡 숫자 = 위탁정산서 계약 1장 파일(`정산서_{계정ID}_계약_{문서ID}.xlsx` · D-225 ① · D-473 — 계약 1건 계정도) · 개별 판정 = 판정표 파일(D-229).
배치 = 위탁 단계가 계약 장을 이미 만듦 → 상품군 계산(groups) 안 돎 · 위탁 단계가 판정표로 막은 상품(contract_blocks)이 있는 계정 = 그 계정 계약 전부 건너뜀.

opts: root · seldoc_inputs · db · accounts(없으면 `SS.auto_accounts`) · statements(위탁정산서 결과 폴더) · out · basis · issued ·
      group_statements(상품군 정산서 폴더 · 기본 out\\상품군) · groups(dict = 위탁정산서 인자 managed_output·settle_dir·stats·inputs·
      settle_only·supp·snap·only → 주면 상품군 정산서를 이번에 만듦) · steps(("groups", "make") 기본) · strict(False) ·
      skip_accounts({계정명 '대표자-사업자-계정ID': 사유} = 정산 받기 실패 → 그 계정은 안 만들고 skipped)
배치 꼴(레인 A `statement_batch._job_opts` · 칸 consignor = 위탁 단계 결과): statements = consignor.out · groups = 배치 칸 managed_output·
settle_dir·stats·inputs(원장 정산전용상품 = 사본 안 주면 상품군 계산 때 한 번 읽어 그 출력 폴더에 사본 · 못 읽음 = 멈춤 D-478) · 위탁이 중단이면 abort ·
사업자 대응표 = consignor.people_map(같은 배치 위탁 단계가 쓴 것 · 칸 없음 = abort · T-231) · consignor.made_accounts 중 대응표에 없는 계정 = '확인 필요' 줄.
관리대장 사본(opts ledger · 배치가 실행 때 읽음 D-495) = 계약 블록이 있는 계정도 대상 목록에 넣음 → 계약 DB·판정표에 계약이 없으면
'확인 필요' 줄(관리대장 행·계약일·계약금 · T-233 · 사유 없는 누락 금지 D-494 ④).
"""
from __future__ import annotations

import filecmp
import shutil
import traceback
from collections import Counter
from dataclasses import replace
from datetime import date, datetime
from pathlib import Path

from coupang_analytics import judge_core as JC
from coupang_analytics import judge_seldoc as JS
from coupang_analytics import judge_seldoc_contracts as JSC
from coupang_analytics import registry_snapshot as RS
from coupang_analytics import settlement_seldoc_book as BK
from coupang_analytics import settlement_seldoc_groups as G
from coupang_analytics import settlement_seldoc_source as SS
from coupang_analytics import settlement_statement_account as AC
from coupang_analytics import settlement_statement_context as CTX
from coupang_analytics import settlement_statement_scope as SCOPE
from coupang_analytics.settlement_statement_book import safe_name
from coupang_analytics.statement_jobs_consignor import skip_ids

INPUT_DIR = ("output", "정산서", "입력_셀독")
DB_GLOB = SS.DB_GLOB
GROUP_DIR = "상품군"
PREFIX = "시작 전 중단 — "
GROUP_KEYS = ("managed_output", "settle_dir", "stats", "inputs", "settle_only", "supp", "snap", "only", "seldoc_inputs")
BATCH_GROUP_KEYS = ("managed_output", "settle_dir", "stats", "inputs", "seldoc_inputs")   # 배치(_job_opts)가 넘기는 상품군 인자(계약일 ① D-471)


def default_inputs(root: Path) -> Path:
    return Path(root).joinpath(*INPUT_DIR)


def find_db(inputs: Path) -> Path:
    """셀독 입력 폴더의 계약 DB 사본 — 정확히 1개(없거나 여럿 = 시작 전 중단)."""
    found = sorted(p for p in inputs.glob(DB_GLOB) if p.is_file())
    if len(found) != 1:
        raise SS.SeldocInputError(f"{PREFIX}{inputs} 계약 DB 사본({DB_GLOB}) {len(found)}개(1개여야 함)")
    return found[0]


def resolve_inputs(opts: dict) -> tuple[Path, Path]:
    """(셀독 입력 폴더, 계약 DB) — 덮어쓰기 인자 > 기본 위치(root)."""
    inp = opts.get("seldoc_inputs")
    if inp is None:
        if opts.get("root") is None:
            raise SS.SeldocInputError(f"{PREFIX}셀독 입력 폴더를 모름(root 또는 seldoc_inputs 필요)")
        inp = default_inputs(opts["root"])
    inp = Path(inp)
    db = Path(opts["db"]) if opts.get("db") is not None else find_db(inp)
    if not db.is_file():
        raise SS.SeldocInputError(f"{PREFIX}계약 DB {db} 없음")
    return inp, db


def _why(exc: Exception) -> str:
    msg = str(exc)
    return msg.removeprefix(PREFIX) if isinstance(exc, SS.SeldocInputError) else f"{type(exc).__name__}: {msg}"


def _sid(aid: str, doc: str) -> str:
    return f"{aid}:{doc}" if doc else aid


class _Result:
    def __init__(self) -> None:
        self.ok: list[str] = []
        self.skipped: list[dict] = []
        self.files: list[str] = []
        self.sheets: list[dict] = []          # 계약마다 {"id", "file", "sheet", "state"}(D-492 파일 1개 안 시트)
        self.group_files: list[str] = []
        self.blocked: list[str] = []          # 막는 사유(strict = 이게 있으면 아무것도 안 씀) — 원래 문장

    def skip(self, aid: str, doc: str, reason: str, *, blocking: bool = True, wait: str = "", product: tuple = (),
             unsure: bool = False) -> None:
        if wait:
            shown, kind = f"확인 필요 — 소유자 결정 대기({wait}) · {reason}", "확인 필요"
        elif blocking and not unsure:
            shown, kind = reason, "건너뜀"
        else:
            shown, kind = f"확인 필요 — {reason}", "확인 필요"
        pid, name, amount = (product + (None, None, None))[:3]
        if pid:
            kind = "확인 필요"
        row = {"id": f"{aid}:상품:{pid}" if pid else _sid(aid, doc), "reason": shown, "kind": kind, "aid": aid,
               "doc_id": doc or None, "product_id": pid, "상품명": name, "금액": amount, "사유": shown}
        row.update(account=aid, contract=doc or "", product=name or "", amount="" if amount is None else amount)   # 확인 필요 탭 칸(레인 A)
        self.skipped.append(row)
        if blocking:
            self.blocked.append(reason)

    def out(self, abort: str | None = None) -> dict:
        return {"ok": self.ok, "skipped": self.skipped, "files": self.files, "sheets": self.sheets, "group_files": self.group_files,
                "abort": abort}


def _batch(opts: dict) -> dict:
    """배치 꼴(레인 A 약속 · 칸 consignor 있음) → 이 모듈 칸. 손 실행(consignor 없음) = 그대로. 위탁 중단·결과 없음 = SeldocInputError."""
    if "consignor" not in opts:
        return opts
    cons = opts["consignor"] or {}
    if cons.get("abort") or cons.get("state") == "중단" or not cons.get("accounts_dir"):
        raise SS.SeldocInputError(f"{PREFIX}위탁정산서 단계 중단 — {cons.get('abort') or '위탁 결과에 계정별 엑셀 폴더 없음'}")
    groups = {k: opts[k] for k in BATCH_GROUP_KEYS if opts.get(k)}             # 계약 종료 계정 가리기(_ended)에만 씀
    return {**opts, "statements": cons["accounts_dir"], "groups": groups, "steps": opts.get("steps") or ("make",),   # 계약 장 = 위탁 결과 안 내부 폴더(D-470 · D-473)
            "contract_blocks": cons.get("contract_blocks") or {},
            "people_map": cons.get("people_map"),                              # 대응표 = 같은 배치 위탁 단계가 쓴 것(입력_셀독 옛 사본 안 읽음 · T-231)
            "consignor_accounts": list(cons.get("made_accounts") or ())}       # 위탁정산서를 만든 계정(대응표에 없으면 '확인 필요' 줄)


def judge_types_for(inp: Path, judge: dict, people: dict, contracts: dict, ask=None, on_log=print, ai: bool = True) -> dict:
    """계약유형 판정 합침(D-501 ② · `judge_seldoc.judge_types`) — ai = 앱 OpenAI 키로 AI(물을 유형이 있을 때만 키 읽음 · 배치·손 실행 같음 D-504) ·
    ai False = 끔(opts judge_ai False · 소유자 검증 지시 때만) · ask = 시험용 가짜."""
    make = (lambda: JC.openai_ask_from_store(on_log, JS.TYPE_TAG)) if ai else None
    off = "" if ai else "판정 AI 끔(opts judge_ai False · 소유자 검증 지시 때만)"
    return JS.judge_types(inp, judge["유형"], contracts, people, judge["계약"], ask, on_log, off, make)


def _load(opts: dict, on_log=print):
    inp, db = resolve_inputs(opts)
    if "people_map" in opts and not opts["people_map"]:                       # 배치 = 위탁 결과 대응표만(없으면 옛 사본으로 대신하지 않음)
        raise SS.SeldocInputError(f"{PREFIX}위탁 결과에 사업자 대응표 칸(people_map) 없음 — 셀독 대상 계정을 못 정함(T-231)")
    judge, people, contracts = SS.load_judge(inp), SS.load_people(inp, opts.get("people_map")), SS.load_contracts(db)
    judge["유형"] = SS.load_types(inp)
    judge["유형"] = judge_types_for(inp, judge, people, contracts, opts.get("judge_ask"), on_log, bool(opts.get("judge_ai", True)))
    contracts, judge[LOOSE] = registry_items(inp, registry_contracts(opts), contracts, on_log)
    basis = opts["basis"]
    date.fromisoformat(basis)
    issued = opts.get("issued") or f"{date.today():%Y-%m-%d}"
    date.fromisoformat(issued)
    return judge, people, contracts, basis, issued


def _group_args(opts: dict, out: Path, basis: str, issued: str) -> CTX.StatementArgs:
    g = dict(opts["groups"])
    unknown = set(g) - set(GROUP_KEYS)
    if unknown:
        raise SS.SeldocInputError(f"{PREFIX}상품군 인자 모름 {sorted(unknown)}")
    g["only"] = tuple(g.get("only") or ())
    g.update({k: Path(v) for k, v in g.items() if k != "only" and v is not None})      # 배치 = 글자 경로
    return CTX.StatementArgs(out=out, basis=basis, issued=issued, **g)


def _groups(opts: dict, jobs: list, judge: dict, held: dict, res: _Result, on_log, basis: str, issued: str) -> dict | None:
    """상품군 정산서를 이번에 만듦 → {(계정ID, 문서ID): 경로} · 못 만든 계정 = 그 계정 split 계약 전부 skipped. groups 인자 없음 = None."""
    if not opts.get("groups") or not any(j.split for j in jobs):
        return None
    gdir = Path(opts.get("group_statements") or Path(opts["out"]) / GROUP_DIR)
    made, failed, notes = G.run(_group_args(opts, gdir, basis, issued), jobs, judge, gdir, held, on_log)
    for aid, items in notes.items():                                  # 판정표 확인 필요(판매 0 · 판정표 갱신 필요) = 한 줄 · 계정 안 막음
        for pid, why, name, amount in items:
            res.skip(aid, "", f"{aid} 관리 상품 {pid} {name or ''} — {why}", blocking=False, product=(pid, name, amount))
    for aid, doc, p, g in made:
        res.group_files.append(str(p))
        on_log(f"  {aid} {doc[:8]} G {g:,} → {p}")
    for aid, f in failed.items():
        for pid, why, name, amount in f["products"]:
            res.skip(aid, "", f"{aid} 관리 상품 {pid} {name or ''} — {why}", product=(pid, name, amount))
    for j in jobs:
        if j.split and j.aid in failed:
            res.skip(j.aid, j.contract.doc_id, f"{j.aid} 계약 {j.contract.doc_id} 상품군 정산서 못 만듦 — {failed[j.aid]['reason']}")
    return {(aid, doc): p for aid, doc, p, _ in made}


def _statement(opts: dict, job, made: dict | None) -> Path:
    """그 계약 위탁정산서 계약 1장(D-473) — 이번에 만든 상품군(손 도구 groups) > 계약이 여럿이고 --group-statements 를 줌 = 그 폴더 >
    위탁정산서 결과 폴더(statements) · 파일 없음 = 그 계약만 건너뜀(옛 계정 1장 파일로 대신하지 않음)."""
    key = (job.aid, job.contract.doc_id)
    if job.split and made is not None:
        if made.get(key) is None:
            raise SS.SeldocInputError(f"{PREFIX}{job.aid} 계약 {job.contract.doc_id} 상품군 정산서 이번에 못 만듦")
        return made[key]
    folder = opts.get("group_statements") if job.split and opts.get("group_statements") is not None else opts.get("statements")
    if folder is None:
        raise SS.SeldocInputError(f"{PREFIX}{job.aid} 계약 {job.contract.doc_id} 위탁정산서 폴더를 모름(statements 필요)")
    p = G.group_path(Path(folder), job.aid, job.contract.doc_id)
    if not p.is_file():
        raise SS.SeldocInputError(f"{PREFIX}{job.aid} 계약 {job.contract.doc_id} 위탁정산서 계약 1장 없음 {p}(D-473)")
    return p


def _blocks(opts: dict, jobs: list, held: dict, res: _Result) -> None:
    """배치(위탁 단계 결과를 읽음)만 — ① 위탁 단계가 판정표로 막은 상품(판정 없음·관리대장에 없음·결정 대기 · D-473) → 그 계정 계약 전부 건너뜀
    (상품 줄은 위탁 단계가 이미 올림) ② 미확정 같은 계정 계약(held)에 위탁 계약 장이 없음 = 위탁 단계가 그 계약을 몰라 상품을 안 나눔 →
    계정 전체 숫자를 한 계약에 몰지 않음(SS.Skip.held 규칙 그대로) = 그 계정 계약 건너뜀."""
    if "contract_blocks" not in opts:
        return
    st = Path(opts["statements"])
    for j in jobs:
        miss = [d for d in held.get(j.aid, ()) if not G.group_path(st, j.aid, d).is_file()]
        if j.split and miss:
            res.skip(j.aid, j.contract.doc_id, f"{j.aid} 계약 {j.contract.doc_id} 셀독 정산서 못 만듦 — 같은 계정 미확정 계약 "
                     f"{', '.join(d[:8] for d in miss)} 이 위탁정산서 계약 장에 없음(상품을 그 계약과 못 나눔 · 판정 뒤)")
    for aid, items in (opts.get("contract_blocks") or {}).items():
        why = " · ".join(f"{pid} {w}" for pid, w, *_ in items[:3]) + (f" 외 {len(items) - 3}개" if len(items) > 3 else "")
        for j in jobs:
            if j.aid == aid:
                res.skip(aid, j.contract.doc_id, f"{aid} 계약 {j.contract.doc_id} 셀독 정산서 못 만듦 — 계약 상품 판정 막힘 {len(items)}개({why})")


def _perf(opts: dict, job, made: dict | None):
    if job.form == SS.INVEST and job.paid is None:
        raise SS.SeldocInputError(f"{PREFIX}{job.aid} 계약 {job.contract.doc_id} 투자형인데 판정표 '지급완료' 금액 없음")
    if job.form not in ("", SS.INVEST):
        raise SS.SeldocInputError(f"{PREFIX}{job.aid} 계약 {job.contract.doc_id} 판정표 '양식' {job.form!r} 모름")
    pf = SS.read_statement(_statement(opts, job, made))
    if pf.aid != job.aid:
        raise SS.SeldocInputError(f"{PREFIX}{job.aid} 위탁정산서의 쿠팡 계정이 {pf.aid}")
    return pf                   # 계약이 여럿인 계정의 쿠팡 별도 보상 = 위탁정산서 계약 장이 나눈 그 계약 몫 그대로(D-475)


def book_name(who: str, basis: str, stamp: str) -> str:
    """셀독정산서_{계약자}_{기준일}기준_{stamp}.xlsx — 계약자(계정)마다 1개(D-492 ①)."""
    return f"셀독정산서_{safe_name(who)}_{basis.replace('-', '')}기준_{stamp}.xlsx"


def _who(job) -> str:
    return job.people[1] or job.people[0]


def _books(ready: list, out: Path, basis: str, stamp: str, res: _Result) -> list:
    """계정마다 파일 1개 → [(이름, 계정ID, [(Job, Perf)])] · 계약자 이름이 같은 계정이 둘 이상 = 이름에 _계정ID 붙임(겹침 없음) ·
    이미 있는 파일 = 그 계정 계약 모두 skipped(덮지 않음)."""
    by: dict = {}
    for j, pf in ready:
        by.setdefault(j.aid, []).append((j, pf))
    whos = Counter(_who(g[0][0]) for g in by.values())
    keep = []
    for aid, group in by.items():
        who = _who(group[0][0])
        name = book_name(who if whos[who] == 1 else f"{who}_{aid}", basis, stamp)
        if (out / name).exists():
            for j, _ in group:
                res.skip(aid, j.contract.doc_id, f"{aid} 계약 {j.contract.doc_id} 같은 이름 파일 있음(덮지 않음) — {out / name}")
            continue
        keep.append((name, aid, group))
    return keep


def _ended(opts: dict, aids: list, on_log) -> set:
    """계약 종료 계정(D-427) = 관리기준 폴더(groups.managed_output) 지금 결과 엑셀에 없는 계정 — 안내 한 줄씩(건너뜀·확인 필요 아님).
    관리기준 폴더를 안 줌 = 가리지 않음 · 결과 엑셀 없음 = 가리지 않고 안내 한 줄(위탁정산서가 없는 계약은 그 계약만 건너뜀)."""
    mo = (opts.get("groups") or {}).get("managed_output")
    if not mo:
        return set()
    try:
        now = SCOPE.current_accounts(Path(mo))
    except FileNotFoundError as exc:
        on_log(f"⚠ 계약 종료 계정을 못 가림 — {exc}")
        return set()
    out = {a for a in aids if a not in now}
    for aid in sorted(out):
        on_log(f"{aid} {AC.ENDED} — 셀독 정산서 안 만듦(D-427)")
    return out


def registry_contracts(opts: dict) -> dict:
    """관리대장 사본의 셀독 계약 블록 {계정ID: [블록]}(registry_snapshot) · 사본 안 줌(손 실행) = {}."""
    return RS.load(Path(opts["ledger"])).get("contracts") or {} if opts.get("ledger") else {}


LOOSE = "_관리대장 짝 없음"                 # judge 칸 — 계약 DB 계약과 짝 없는 관리대장 계약 블록 [(계정ID, 블록)](_plan 이 '확인 필요' 줄)


def registry_items(inp: Path, reg: dict, contracts: dict, on_log) -> tuple[dict, list]:
    """관리대장에 있는 계약 = 관리대장 기준(D-497 ②) — 위탁 단계가 정한 짝(보관소 · `judge_seldoc_contracts.stored_pairs`)의 계약 품목 =
    관리대장 품목 단가·수량(값 하나도 없음 = 계약서 품목 그대로 · D-502) · 계약금액 = 계약서 그대로(③) · 관리대장 밖 계약 = 계약 DB(④)."""
    if not reg:
        return contracts, []
    paired, loose = JSC.stored_pairs(inp, reg)
    out = dict(contracts)
    used = 0
    for doc, (_aid, b) in paired.items():
        items = JSC.registry_items(b)
        if doc in out and items is not None:
            out[doc] = replace(out[doc], items=items)
            used += 1
    on_log(f"  {JSC.TAG} 관리대장 계약 블록 짝 {len(paired)}건(품목 단가·수량 = 관리대장 {used}건 · 나머지 = 계약서 품목) · 짝 없음 {len(loose)}건")
    return out, loose


def _block_text(blocks: list) -> str:
    return " · ".join(f"행 {b['행']} 계약일 {b['계약일_값'] or b['계약일'] or '빈 칸'} 계약금 "
                      + (f"{b['계약금_값']:,}" if b['계약금_값'] is not None else (b['계약금'] or '빈 칸')) for b in blocks)


def _registry_reason(skips: list, reg: dict) -> None:
    """'대상 계약 없음'(계정 단위) 중 관리대장에 계약 블록이 있는 계정 = 위치·이유를 붙인 '확인 필요'(계약 DB 갱신·판정 필요)."""
    for s in skips:
        if not s.doc and s.reason == f"{s.aid} 대상 계약 없음" and reg.get(s.aid):
            s.reason = (f"{s.aid} 관리대장 셀독 계약({_block_text(reg[s.aid])})이 계약 DB·판정표의 대상 계약에 없음 — "
                        "계약 DB 갱신·계약 판정 필요(D-497)")
            s.unsure = True


def _plan(opts: dict, people: dict, contracts: dict, judge: dict, res: _Result, on_log) -> tuple[list, dict]:
    bad = skip_ids(opts)
    reg = registry_contracts(opts)
    aids = list(opts.get("accounts") or SS.auto_accounts(people, contracts, judge))
    aids += [a for a in dict.fromkeys(opts.get("consignor_accounts") or ()) if a not in people and a not in aids]   # → '대응표에 없음' 확인 필요(T-231)
    aids += [a for a in reg if a not in aids and not opts.get("accounts")]   # 관리대장 셀독 계약 계정 = 빠짐없이(사유 줄 · T-233)
    for aid in [a for a in aids if a in bad]:
        res.skip(aid, "", f"{aid} 정산 받기 실패로 끝난 계정 — 정산서 안 만듦{' — ' + bad[aid] if bad[aid] else ''}")
    ended = _ended(opts, aids, on_log)
    aids = [a for a in aids if a not in bad and a not in ended]
    jobs, skips = SS.plan_isolated(people, contracts, judge, aids)
    _registry_reason(skips, reg)
    whole = {s.aid for s in skips if not s.doc and s.unsure}
    for aid, b in judge.get(LOOSE) or []:
        if aid in aids and aid not in whole:            # 계정 전체 줄('대상 계약 없음'·대응표 없음)이 이미 그 블록을 말함
            res.skip(aid, f"관리대장{b['행']}행", f"{aid} 관리대장 셀독 계약({_block_text([b])})이 계약 DB 계약과 짝 안 됨 — "
                     "계약 DB 갱신·계약 판정 필요(D-497 ⑥ · 까닭 = 위탁 단계 로그 '[판정 계약]')", blocking=False, unsure=True)
    held: dict = {}
    for s in skips:
        res.skip(s.aid, s.doc, s.reason, blocking=s.blocking, wait=s.wait, unsure=s.unsure)
        if s.held and s.doc:
            held.setdefault(s.aid, []).append(s.doc)
    return jobs, held


def _write(books: list, out: Path, basis: str, issued: str, res: _Result, on_log) -> None:
    """계정마다 파일 1개(전체 요약 + 계약 시트 · 진행 중 먼저) · 로그 = 계약마다 한 줄(상태·목표·실적·도달율·남은 금액 → 파일 [시트])."""
    for name, aid, group in books:
        parts = BK.order([BK.Part(j.contract, pf, SS.state(j.contract, basis), j.note, j.paid if j.form == SS.INVEST else None)
                          for j, pf in group])
        p = out / name
        try:
            sheets = BK.write(p, group[0][1].label, parts, basis, issued)
        except FileExistsError as exc:
            for j, _ in group:
                res.skip(aid, j.contract.doc_id, f"{aid} 계약 {j.contract.doc_id} 같은 이름 파일 있음(덮지 않음) — {exc}")
            continue
        for part, sheet in zip(parts, sheets):
            c, pf = part.contract, part.perf
            target = SS.goal_total(c.amount, c.profit)
            on_log(f"{aid} {c.doc_id[:8]} {c.signed} {part.state} 목표 {target:,} · 실적 {pf.result:,} · 도달율 {SS.reach(pf.result, c.amount, c.profit):.1%}"
                   f" · 남은 {max(target - pf.result, 0):,} → {p} [{sheet}]")
            res.ok.append(_sid(aid, c.doc_id))
            res.sheets.append({"id": _sid(aid, c.doc_id), "file": str(p), "sheet": sheet, "state": part.state})
        res.files.append(str(p))


def _read_all(opts: dict, jobs: list, made: dict | None, res: _Result, on_log) -> list:
    """skipped 아닌 계약마다 위탁정산서(또는 상품군 정산서) 읽기 → [(Job, Perf)] · 읽기 오류 = 그 계약만 skipped(사유 보고)."""
    done = {s["id"] for s in res.skipped}
    ready = []
    for j in jobs:
        if _sid(j.aid, j.contract.doc_id) in done:
            continue
        if j.form == SS.INVEST and j.left_check:                     # 고객용 정산서에 내부 글자를 쓰지 않음(D-221 ②) = 만들지 않고 확인 필요 탭
            res.skip(j.aid, j.contract.doc_id, f"{j.aid} 투자형 계약 {j.contract.doc_id} 남은 지급 근거 없음 — {j.left_check}"
                     " (판정표 '남은지급확인' · 정산서 안 만듦)", unsure=True)
            continue
        try:
            ready.append((j, _perf(opts, j, made)))
        except Exception as exc:                                     # 계약 하나의 읽기 오류 = 그 계약만 skipped(삼키지 않음)
            if not isinstance(exc, SS.SeldocInputError):
                on_log(traceback.format_exc().rstrip())
            res.skip(j.aid, j.contract.doc_id, _why(exc))
    return ready


def run_job(opts: dict, on_log=print) -> dict:
    """셀독 정산서 배치 1회(위 docstring). 예외를 밖으로 내지 않고 결과 dict 로 돌려준다(abort = 입력 없음)."""
    res = _Result()
    steps = tuple(opts.get("steps") or ("groups", "make"))
    strict = bool(opts.get("strict"))

    def stop() -> dict | None:                                       # strict = 막는 사유가 하나라도 있으면 아무것도 안 씀
        return res.out(PREFIX + res.blocked[0]) if strict and res.blocked else None

    try:
        opts = _batch(opts)
        judge, people, contracts, basis, issued = _load(opts, on_log)
    except (SS.SeldocInputError, ValueError, KeyError) as exc:
        return res.out(str(exc) if str(exc).startswith(PREFIX) else f"{PREFIX}{_why(exc)}")
    jobs, held = _plan(opts, people, contracts, judge, res, on_log)
    _blocks(opts, jobs, held, res)
    made = None
    if (s := stop()) is None and "groups" in steps:
        try:
            made = _groups(opts, jobs, judge, held, res, on_log, basis, issued)
        except SS.SeldocInputError as exc:
            return res.out(str(exc))
        s = stop()
    if s is not None or "make" not in steps:
        return s or res.out()
    out = Path(opts["out"])
    stamp = opts.get("stamp") or datetime.now().strftime("%y%m%d_%H%M%S")      # 이식 시험 = 입력이 정한 값(같은 입력 = 같은 이름)
    ready = _books(_read_all(opts, jobs, made, res, on_log), out, basis, stamp, res)
    if (s := stop()) is not None:                                     # 모두 읽고 맞는지 본 뒤에만 파일을 씀
        return s
    _write(ready, out, basis, issued, res, on_log)
    on_log(f"셀독 정산서 파일 {len(res.files)}개(계약 {len(res.ok)}장) → {out} · 건너뜀 {len(res.skipped)}건")
    return res.out()


def install_inputs(dest: Path, judge_dir: Path, db: Path) -> list[str]:
    """셀독 입력(판정표·사업자 대응표·계약 DB 사본 · 있으면 유형 판정표)을 dest 에 복사(1회 준비 · 원본 그대로 · 덮어쓰기 없음).
    이미 같은 내용 = 그대로 · 다른 내용·다른 이름의 DB 사본이 이미 있음 = SeldocInputError(손으로 옮긴 뒤 다시)."""
    types = [SS.TYPES] if (Path(judge_dir) / SS.TYPES).is_file() else []      # 선택 파일(없음 = 규칙 밖 유형은 그 계약만 건너뜀 · load_types)
    pairs = [(Path(judge_dir) / n, n) for n in (SS.JUDGE, CTX.MAP_CSV, *types)] + [(Path(db), Path(db).name)]
    for src, _ in pairs:
        if not src.is_file():
            raise SS.SeldocInputError(f"{PREFIX}{src} 없음")
    if not Path(db).match(DB_GLOB):
        raise SS.SeldocInputError(f"{PREFIX}계약 DB 이름이 {DB_GLOB} 꼴이 아님 — {db}")
    dest = Path(dest)
    other = [p for p in dest.glob(DB_GLOB) if p.name != Path(db).name]
    if other:
        raise SS.SeldocInputError(f"{PREFIX}{dest} 에 다른 계약 DB 사본 {[p.name for p in other]} 있음(덮지 않음 · 옮긴 뒤 다시)")
    done = []
    for src, name in pairs:
        to = dest / name
        if to.exists():
            if not filecmp.cmp(src, to, shallow=False):
                raise SS.SeldocInputError(f"{PREFIX}{to} 이미 있고 내용이 다름(덮지 않음)")
            done.append(f"같음 {to}")
            continue
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, to)
        done.append(f"복사 {src} → {to}")
    return done
