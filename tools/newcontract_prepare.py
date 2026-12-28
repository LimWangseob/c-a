"""신규계약자 셀독 정산(T-224) 준비 단계 — 앱 정산 자료 + 배정표로 계약별 정산서·계약별결과를 만들어 정산 입력 폴더를 채운다(별건 `계약별계산.py` 이식).

입력 폴더: 계약표.xlsx · 단가표.xlsx · 배정표.json(앱 판정표 형식 · 상품 → 계약 + 근거) · 준비설정.json
  준비설정 = {"앱 output": 경로, "정산집계": 파일 이름, "기준일", "발행일", "배치 폴더": [앱 정산서 배치 결과 폴더…], "새 계정": {계정ID: 정산집계 계정 이름}}
계약표 '정산서 파일' 이름이 규칙: `계정_<계정>.xlsx` = 계정 전체가 계약 1건 · `계약_<계정>_<문서>.xlsx` = 배정표로 계약마다 나눔 ·
그 밖 이름 = '배치 폴더'의 앱 정산서 결과를 그대로 옮김(그 계정의 계약별결과는 만듦 — 정산 단계가 모든 줄을 읽음). 계정·상품 조건은 코드에 없음(D-229).
계약일 = 계약표(소유자 12-27 23:40) — 앱 출처(셀독 계약 DB·신규계약자현황 E열)와 다르면 계약표 값으로 정산서를 자르고 로그에 남김.
계약 장 = 앱 배치 계약 1장과 같은 계산(ContractAccount · 그 계약 체결일 전에 끝난 지급 줄 = 관리 0 · 소유자 12-28 11:52 D-485).
앱 정산 문맥이 필요해 빈 폴더 이식 시험은 못 함 → `docs/port.toml` [[manual]] 실행 확인 기록.

    python tools/newcontract_prepare.py --input <준비 입력 폴더> --output <정산 입력 폴더> [--accounts 계정,…]
"""
from __future__ import annotations

import argparse
import collections
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from coupang_analytics import settlement_confirmed_read as CONF  # noqa: E402
from coupang_analytics import settlement_contract_start as CS  # noqa: E402
from coupang_analytics import settlement_read_store as STORE  # noqa: E402
from coupang_analytics import settlement_seldoc_groups as G  # noqa: E402
from coupang_analytics import settlement_statement_account as AC  # noqa: E402
from coupang_analytics import settlement_statement_context as CTX  # noqa: E402
from coupang_analytics import settlement_statement_pending as PEND  # noqa: E402
from coupang_analytics import settlement_statement_source as SRC  # noqa: E402
from coupang_analytics.core import log  # noqa: E402
from coupang_analytics.newcontract_count import need, start_cut  # noqa: E402
from coupang_analytics.newcontract_input import BOOK, COLS, PRICE, RESULT, STATEMENTS, _contract_row, _table  # noqa: E402
from coupang_analytics.settlement_statement_book import book  # noqa: E402
from coupang_analytics.settlement_statement_deduct import Account  # noqa: E402

VERSION = "T-224"
REST = "미배정"


def daily(ctx, aid, inside, since):
    """일별 판매(판매분석) — 계약일 앞·뒤 [금액, 수량]과 상품별."""
    out = {"앞": [0, 0], "뒤": [0, 0], "첫판매": None, "앞월별": collections.Counter(), "상품": {}, "앞상품": collections.Counter()}
    for d, rec in sorted((ctx.daily.get(aid) or {}).items()):
        for v, o in rec["옵션"].items():
            if not inside(v) or not (o["판매금액"] or o["판매수량"]):
                continue
            k = "앞" if d < since else "뒤"
            out[k][0] += o["판매금액"]
            out[k][1] += o["판매수량"]
            out["첫판매"] = out["첫판매"] or d
            if k == "앞":
                out["앞월별"][d[:7]] += o["판매금액"]
                out["앞상품"][o["상품"][:40]] += o["판매금액"]
            else:
                e = out["상품"].setdefault(o["상품"][:60], [0, 0])
                e[0] += o["판매수량"]
                e[1] += o["판매금액"]
    return out


def table_start(ctx, rows) -> list:
    """계약일 출처 = 계약표 — 앱 누적 시작(ctx.cstart)과 다른 계정만 계약표 값으로 바꿈 · [(계정, 앱 값, 계약표 값)]."""
    changed = []
    for aid in sorted({x["계정"] for x in rows}):
        xs = [x for x in rows if x["계정"] == aid and x["계약일"]]
        if not xs:
            continue
        cs = CS.of(ctx, aid)
        mine = {x["문서"]: x["계약일"] for x in xs}
        where = "·".join(str(x["행"]) for x in xs)
        if len(xs) == 1 and xs[0]["정산서 파일"] == f"계정_{aid}.xlsx":       # 계정 전체 = 계약 1건 → 모든 상품 그 날부터
            d = xs[0]["계약일"]
            new = CS.Start(d, f"계약일 {d}(신규계약자 계약표 {where}행 · 앱 출처 값 {cs.day or '없음'} 대신)", {},
                           {k: d for k in cs.docs}, cs.prods, cs.amounts)
        else:                                      # 계약마다 = 판정표 대상 계약 체결일을 계약표 값으로(계약표에 없는 계약은 그대로)
            docs = {k: mine.get(str(k)[:8], v) for k, v in cs.docs.items()}
            if docs == cs.docs:
                continue
            base = CS._start(docs, cs.prods)
            new = CS.Start(base.day, f"계약서별 체결일 = 신규계약자 계약표 {where}행 · " + base.how, base.pdays, docs, cs.prods, cs.amounts)
        if (new.day, new.pdays) != (cs.day, cs.pdays):
            ctx.cstart[aid] = new
            changed.append((aid, cs.day, new.day))
            log.ok({"계정": aid, "앱 누적 시작": cs.day, "앱 출처": cs.how}, {"계약표 누적 시작": new.day, "출처": new.how})
    return changed


def contract_account(ctx, acct, pids, base, inv, plan, key, x):
    """계약 장 계산 = 앱 배치와 같은 계약 1장(ContractAccount · 그 계약 체결일 기준 D-473 ②) · 미배정 묶음 = 계약 없음 → 계정 기준일(GroupAccount).
    체결일 = 계약표 계약일(D-484 · 앱 판정표에 없는 계약도) · x = 그 계약표 줄(없음 = 앱 계약 목록 값)."""
    if key == REST:
        return G.GroupAccount(ctx, acct, pids, base, inv, plan)
    full = [d for d in (base.cs.docs or {}) if str(d).startswith(key)]
    need(len(full) <= 1, f"{SRC.aid_of(acct)}: 계약 {key} 가 앱 정산 문맥 계약 목록에 여럿 {full}")
    doc = full[0] if full else key
    g = G.ContractAccount(ctx, acct, pids, base, inv, plan, doc)
    if x and x["계약일"]:
        day = x["계약일"]
        g.cs = CS.Start(day, f"계약 {key} 체결일 {day}(신규계약자 계약표 {x['행']}행 · 계약 1장 D-473) · 이 계약 상품만",
                        docs={doc: day}, prods=base.cs.prods)
    return g


def one(ctx, acct, aid, rows, judge, store, out, make=True):
    """계정 1개 → 계약별결과 값 + 정산서 파일들 · make=False = 계약별결과(관리 상품·배정·일별)만 — 정산서는 앱 배치 결과를 옮기는 계정(정산 단계가 모든 줄의 결과를 읽음)."""
    base = G._base(ctx, acct)
    inv = ctx.inv.get(aid) or {}
    vp = G.vid_pids(base.opt2pid, inv, ctx.periods.get(aid) or {})

    def mv(v):
        return Account.is_mv(base, v)
    managed = G.managed_pids(base.result["mpids"], vp, mv, base.vids)
    r = {"계정G": round(base.result["pay_m"]), "관리상품": sorted(managed), "묶음": {}}
    whole = [x for x in rows if x["정산서 파일"] == f"계정_{aid}.xlsx"]
    if whole:
        need(len(whole) == 1 and len(rows) == len(whole), f"{aid}: 계정 전체 정산서(계정_{aid}.xlsx)와 다른 계약 줄이 함께 있음 {[x['행'] for x in rows]}")
        r["묶음"]["전체"] = {"일별": daily(ctx, aid, mv, whole[0]["계약일"])}
        if make:
            book(ctx, base.result, out / STATEMENTS / f"계정_{aid}.xlsx")
        return r
    dates = {x["문서"]: x["계약일"] for x in rows}
    mine = judge.get(aid, {})
    where = {}
    for p in managed:
        j = mine.get(p) or {}
        where[p] = str(j["문서ID"])[:8] if j.get("문서ID") and j.get("판정") != G.EXCLUDE else REST
    judged, note = G.inherit({p for p in managed if where[p] == REST and p not in mine}, {p: {"문서ID": w} for p, w in where.items() if w != REST},
                             vp, store.get(aid) or {})
    for p in managed:
        if where[p] == REST and p in judged:
            where[p] = judged[p]["문서ID"]
    r["이어받음"] = note
    keys = sorted(set(where.values()))
    parts = {k: {p for p in managed if where[p] == k} for k in keys}
    r["배정"] = {k: sorted(v) for k, v in parts.items()}
    plans = G.plan_parts(base, [parts[k] for k in keys], vp) if make else []
    for k, plan in zip(keys if make else [], plans, strict=True):
        g = contract_account(ctx, acct, parts[k], base, inv, plan, k, next((x for x in rows if x["문서"] == k), None))
        a = g.run()
        cutd, items = dates.get(k, ""), collections.Counter()
        for x in g.line_info:                      # 계약일 전에 끝난 판매 주의 관리 몫을 항목별로(정산금 − 공제 · 정산서와 같은 비율 규칙)
            if str(x[6][4])[:10] < cutd:
                items["정산금 " + x[0]] += x[3] * AC.ratio(g.mset, x[1], x[2], g.S)
                for q, y in x[5].items():
                    sc, rt = g.rates.get(q, ("", 0.0))
                    items[q + " " + x[0]] -= g.exact.get((id(x[6]), q), y * (rt if x[2] >= sc and x[2] != CS.PRE_YM else 0.0))
        items["전체 빠른정산 몫"] = a["Dm"].get(AC.FAST, 0.0)
        r.setdefault("앞 항목", {})[k] = {q: round(y) for q, y in items.items() if round(y)}
        r["묶음"][k] = {"G": round(a["pay_m"]), "못찾은VID": sorted(g.unmapped)}
        book(ctx, a, out / STATEMENTS / f"계약_{aid}_{k}.xlsx")
    for k in keys:
        r["묶음"].setdefault(k, {})["일별"] = daily(ctx, aid, lambda v, k=k: mv(v) and vp.get(str(v)) in parts[k], dates.get(k, ""))
    return r


def _copy_data(src: Path, out: Path, aid: str) -> None:
    """판매분석·체결일 전 주문 자료 사본(정산 단계 입력)."""
    sub = "판매분석_일별"
    if (src / sub / aid).is_dir():
        shutil.copytree(src / sub / aid, out / sub / aid, dirs_exist_ok=True)
    if (src / sub / f"{aid}.json").is_file():
        shutil.copy2(src / sub / f"{aid}.json", out / sub / f"{aid}.json")
    (out / "판매분석_기간").mkdir(parents=True, exist_ok=True)
    shutil.copy2(src / "판매분석_기간" / f"{aid}.json", out / "판매분석_기간" / f"{aid}.json")
    for f in (src / "정산/검증자료/월자료").glob(f"*-{aid}/주문별매출_*.json"):
        (out / "정산/검증자료/월자료" / f.parent.name).mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, out / "정산/검증자료/월자료" / f.parent.name / f.name)
    for kind in ("판매수수료", "입출고-배송비"):
        for f in [*(src / "정산/파일").glob(f"*{aid}_*로켓그로스_주정산_{kind}_*.xlsx"), *(src / "정산/증빙").glob(f"**/*{aid}_*로켓그로스_주정산_{kind}_*.xlsx")]:
            d = out / "정산" / f.parent.relative_to(src / "정산")
            d.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, d / f.name)


def _context(cfg: dict, src: Path, want: set, out: Path):
    """앱 정산 문맥 — 원 자료에 아무것도 쓰지 않고(임시 저장 = 결과 폴더) 필요한 계정 정산 파일만 읽음."""
    PEND.save_pmf = lambda *a, **k: None
    STORE.use(out / "_임시_읽은자료")
    CONF.use(src / "정산확정")
    CTX.settle_files = lambda base: [(p, f) for p, f in _all_files(base) if p.name.partition("_")[0].rsplit("-", 1)[-1] in want]
    new = {a: n for a, n in (cfg.get("새 계정") or {}).items() if a in want}
    if new:                                    # 첫 정산 파일이 아직 없어 정산집계에 빠진 새 계정 = 준비설정 '새 계정' 이름으로 더함
        first = CTX._accounts

        def accounts(a, c):
            first(a, c)
            c.accts = sorted(set(c.accts) | set(new.values()))
            c.names = SRC.build_map(c.accts, json.loads((a.inputs / "ledger.json").read_text(encoding="utf-8"))["accounts"], c.st["stale"],
                                    a.inputs / CTX.MAP_CSV, a.out / CTX.MAP_CSV)
            c.un, c.aps = SRC.unsettled(a.settle_dir, a.supp, c.accts, c.per, c.led, c.snaps)
        CTX._accounts = accounts
    return CTX.load(CTX.StatementArgs(out=out / "_임시_정산문맥", managed_output=src, settle_dir=src / "정산", stats=src / "정산" / cfg["정산집계"],
                                      basis=cfg["기준일"], inputs=src / "정산서/입력", issued=cfg["발행일"]))


_all_files = CTX.settle_files


def main() -> None:
    ap = argparse.ArgumentParser(description="신규계약자 셀독 정산 준비(계약별 정산서·계약별결과)")
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--accounts", default="", help="이 계정만(쉼표 · 표본 확인용)")
    args = ap.parse_args()
    with log.start("신규계약자 정산 준비", VERSION, args.output) as run:
        cfg = json.loads((args.input / "준비설정.json").read_text(encoding="utf-8"))
        import openpyxl
        wb = openpyxl.load_workbook(args.input / BOOK, read_only=True, data_only=True)
        try:
            rows = [_contract_row(r, f"{BOOK} '계약' {r['_줄']}줄") for r in _table(wb, "계약", COLS, BOOK)]
        finally:
            wb.close()
        only = set(filter(None, args.accounts.split(",")))
        rows = [x for x in rows if x["정산서 파일"] and (not only or x["계정"] in only)]
        mine = [x for x in rows if x["정산서 파일"].startswith(("계정_", "계약_"))]
        want = {x["계정"] for x in mine}
        moved = {x["계정"] for x in rows if x not in mine} - want    # 앱 배치 정산서를 옮기는 계정 = 계약별결과만 만듦
        run.received(len(rows))
        src = Path(cfg["앱 output"])
        args.output.mkdir(parents=True, exist_ok=True)
        (args.output / STATEMENTS).mkdir(exist_ok=True)
        ctx = _context(cfg, src, want | moved, args.output)
        changed = table_start(ctx, mine)
        accts = {SRC.aid_of(a): a for a in ctx.accts}
        judge = json.loads((args.input / "배정표.json").read_text(encoding="utf-8"))["상품"]
        store = json.loads((src / G.PID_STORE).read_text(encoding="utf-8"))
        res = {}
        for aid in sorted(want | moved):
            need(aid in accts, f"{aid}: 정산집계에 정산 줄 없음 — 준비설정 '새 계정'에 정산집계 계정 이름을 넣음")
            res[aid] = one(ctx, accts[aid], aid, [x for x in (mine if aid in want else rows) if x["계정"] == aid], judge, store, args.output,
                           aid in want)
            log.ok(aid, {"계정G": res[aid]["계정G"], "묶음G": {k: v.get("G") for k, v in res[aid]["묶음"].items()}})
        for x in rows:
            if x not in mine:                      # 앱 정산서 배치 결과 그대로
                hit = [p for d in cfg["배치 폴더"] for p in Path(d).glob(x["정산서 파일"])]
                need(len(hit) == 1, f"{x['행']}행: 배치 폴더에서 '{x['정산서 파일']}' 을 하나로 못 찾음 {hit}")
                shutil.copy2(hit[0], args.output / STATEMENTS / x["정산서 파일"])
        for aid in sorted({x["계정"] for x in rows}):
            _copy_data(src, args.output, aid)
        old = json.loads((args.output / RESULT).read_text(encoding="utf-8")) if (args.output / RESULT).is_file() else {}
        (args.output / RESULT).write_text(json.dumps(old | res, ensure_ascii=False, indent=1), encoding="utf-8")
        for f in (BOOK, PRICE, "배정표.json"):
            shutil.copy2(args.input / f, args.output / f)
        split = [(a, r["계정G"], sum(v.get("G", 0) for v in r["묶음"].values())) for a, r in res.items() if a in want and "전체" not in r["묶음"]]
        for a, acct_g, sum_g in split:             # 계약 장 = 그 계약 체결일 기준이라 합 ≠ 계정 G 가 정상(D-473 ⑧ · 차이 = 계약 전 줄·미배정)
            log.ok({"계정": a, "계정 G": acct_g}, {"계약 장 G 합": sum_g, "차이(계약 체결일 기준)": sum_g - acct_g})
        whole = [(x["행"], x["계약일"], start_cut(args.output / STATEMENTS / x["정산서 파일"])) for x in mine
                 if x["정산서 파일"] == f"계정_{x['계정']}.xlsx" and x["계약일"]]
        off = [w for w in whole if not (w[2] or "").startswith(w[1])]
        run.check("계정 전체 정산서 판매 기간 시작 = 계약표 계약일", f"{len(whole)}장 · 다름 {off} · 앱 출처에서 바꾼 계정 {changed}", not off)
        miss = [x["행"] for x in rows if not (args.output / STATEMENTS / x["정산서 파일"]).is_file()]
        run.check("계약표 정산서 파일 = 모두 만듦·옮김", f"{len(rows)}줄 · 없음 {miss}", not miss)
        for x in rows:
            run.done(f"{x['행']}행", x["정산서 파일"])


if __name__ == "__main__":
    main()
