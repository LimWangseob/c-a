r"""정산 고정 표본(D-506 ①⑤⑥ · T-235) — 표본 계정의 입력·결과를 고정해 두고, 코드를 고칠 때마다 같은 입력으로 다시 계산해
금액 차이를 '예고 파일'과 원 단위로 대조한다. 예고 없는 차이·예고했는데 없는 차이·입력 바뀜·계산 오류·네트워크 시도 = 실패(끝 코드 1).

    python tools/settlement_fixed_sample.py make --accounts a,b,… --managed-output <output> --settle-dir <output\정산> --stats <정산집계.xlsx>
        --inputs <정산서\입력> --seldoc-inputs <정산서\입력_셀독> --settle-only <json> --basis YYYY-MM-DD --issued YYYY-MM-DD [--src <src>]
    python tools/settlement_fixed_sample.py check [--src <src>]      # 고정 입력으로 계산 → 기대 금액·예고 대조
    python tools/settlement_fixed_sample.py accept [--src <src>]     # 차이 = 예고와 같을 때만 기대 금액 갱신 + 예고 → 예고 기록

- 자료(개인정보 · git 밖) = 본 저장소 `output\_고정표본\`: `입력\`(원본에서 실제로 읽은 파일만 복사 · 폴더 구조 그대로) · `입력_목록.json`
  (파일마다 크기·sha256) · `캐시\`(settlement_sample 저장 자료) · `결과\`(전체 결과 json · 차이 보고). make 는 원본 경로로 한 번,
  복사본으로 한 번 계산해 금액이 같아야 끝남(복사본이 원본과 같은 입력이라는 근거).
- git(`tests\fixed_sample\`) = `표본.json`(계정·기준일·입력 해시) · `기대.json`(계정 → 달 → 칸 → 금액) · `예고.csv`(계정,달,칸,금액,까닭)
  · `예고_기록.csv`(accept 로 반영된 예고 · 날짜·커밋). 달 = 새 위탁자 정산서 판매 달 'YYYY-MM' · 옛 엑셀 위탁정산서 = '옛'.
- 기대 = '수정 전 결과'(정답 아님 · make 때 앱이 계산한 값 · 소유자 12-31 17:27) — 코드 수정으로 금액이 뜻하지 않게 바뀌었나만 봄.
  금액이 맞나 = 입력 검산·쿠팡 실제 지급액 대조 몫(전역 D-083 ⑫).
- 예고 금액 = 차이(새 − 기대) · 숫자가 아닌 칸은 새 값 그대로 · 까닭 = 'D-번호'(규칙 변경) | '오류 수정'. 원 단위(반올림) 대조.
- 계산 = `settlement_sample`(S1 · D-353) 의 읽기·저장·계산을 그대로 씀(계정 수 제한 MAX_ACCOUNTS 는 손 실행 도구 몫 · 이 도구 = 표본 계정 고정).
  네트워크 = 막음 + 시도 횟수를 셈(판정 AI·구글 호출 시도 1번이라도 = 실패 · 표본은 확정 판정·사본만 씀).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import settlement_sample as S  # noqa: E402
import settlement_sample_track as TR  # noqa: E402

GIT_DIR = ROOT / "tests" / "fixed_sample"
SPEC, EXPECT, NOTICE, NOTICE_LOG = GIT_DIR / "표본.json", GIT_DIR / "기대.json", GIT_DIR / "예고.csv", GIT_DIR / "예고_기록.csv"
NOTICE_HEAD = ["계정", "달", "칸", "금액", "까닭"]
WHY_RE = re.compile(r"^(D-\d{3,}|오류 수정)$")
OLD_MONTH = "옛"
STORE_NAME = "표본"
ROOT_TAGS = (("managed_output", "output"), ("inputs", "입력"), ("seldoc_inputs", "입력_셀독"))   # 폴더 인자 → 복사본 하위 폴더
NET: dict = {"n": 0, "first": ""}


def data_dir() -> Path:
    return S.main_checkout() / "output" / "_고정표본"


def _count_net(event: str, args: tuple) -> None:
    """TR 감사 훅(막음)보다 먼저 등록 — 네트워크 시도를 셈(막혀도 계산 코드가 삼키면 조용히 지나가므로 따로 셈)."""
    if event in TR._NET_EVENTS:
        NET["n"] += 1
        NET["first"] = NET["first"] or f"{event} {args[:2]!r}"


def kit(src: Path) -> S.Kit:
    sys.addaudithook(_count_net)
    return S.real_kit(src)


# ── 결과 → 금액 칸 ───────────────────────────────────────────────────────────────────────

def money(res: dict) -> dict:
    """계산 결과 → {계정: {달: {칸: 값}}} (옛 = 계정 한 줄 · 새 = 계정×판매 달)."""
    out: dict = {}
    for aid, d in (res.get("old") or {}).items():
        out.setdefault(aid, {})[OLD_MONTH] = S.money_old(S.plain(d))
    for key, d in (res.get("new") or {}).items():
        aid, month = key.rsplit(" ", 1)
        out.setdefault(aid, {})[month] = S.money_new(S.plain(d))
    return json.loads(json.dumps(out, ensure_ascii=False, sort_keys=True))


def _num(v) -> bool:
    return v is None or (isinstance(v, (int, float)) and not isinstance(v, bool))


def diffs(expect: dict, got: dict) -> list[tuple]:
    """[(계정, 달, 칸, 기대, 실제, 예고에 적을 금액)] — 숫자(빈 칸 = 0) = 차이 원 단위 · 그 밖 = 새 값 글자."""
    rows = []
    for aid in sorted(set(expect) | set(got)):
        a, b = expect.get(aid) or {}, got.get(aid) or {}
        for m in sorted(set(a) | set(b)):
            x, y = a.get(m) or {}, b.get(m) or {}
            for k in sorted(set(x) | set(y)):
                u, v = x.get(k), y.get(k)
                if u == v and (k in x) == (k in y):
                    continue
                amt = round((v or 0) - (u or 0)) if _num(u) and _num(v) else ("" if v is None else str(v))
                if amt == 0 and _num(u) and _num(v) and (k in x) == (k in y):
                    continue                    # 원 미만 차이 = 같음(원 단위 대조)
                rows.append((aid, m, k, u, v, amt))
    return rows


def read_notices(path: Path | None = None) -> tuple[list[dict], list[str]]:
    """예고 줄 + 꼴 문제(까닭 = D-번호|오류 수정 · 같은 칸 두 번 = 문제)."""
    path = path or NOTICE
    if not path.is_file():
        return [], []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if any((v or "").strip() for v in r.values())]
    bad, seen = [], set()
    for i, r in enumerate(rows, 2):
        k = tuple((r.get(c) or "").strip() for c in NOTICE_HEAD[:3])
        if not all(k) or not WHY_RE.match((r.get("까닭") or "").strip()):
            bad.append(f"예고 {i}줄 꼴 틀림(계정·달·칸 필수 · 까닭 = D-번호|오류 수정): {r}")
        if k in seen:
            bad.append(f"예고 {i}줄 같은 칸 두 번: {k}")
        seen.add(k)
    return rows, bad


def _amount_text(v) -> str:
    return str(v) if not isinstance(v, (int, float)) else str(int(v))


def match(found: list[tuple], notices: list[dict]) -> tuple[list[str], list[str]]:
    """(예고 없는 차이, 맞지 않는 예고) — 계정·달·칸이 같고 금액 글자가 같아야(숫자 = 원 단위 정수)."""
    want = {tuple((r.get(c) or "").strip() for c in NOTICE_HEAD[:3]): (r.get("금액") or "").strip().replace(",", "") for r in notices}
    left = dict(want)
    unexpected = []
    for aid, m, k, u, v, amt in found:
        key = (aid, m, k)
        if key in left and left[key] == _amount_text(amt):
            left.pop(key)
            continue
        hint = f" (예고 금액 {left.pop(key)})" if key in left else ""
        unexpected.append(f"{aid} | {m} | {k} | 기대 {u} → 실제 {v} | 차이 {amt}{hint}")
    return unexpected, [f"{a} | {m} | {k} | 예고 {amt} — 실제 차이 없음" for (a, m, k), amt in left.items()]


# ── 입력 복사본 ─────────────────────────────────────────────────────────────────────────

def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def listing(base: Path) -> dict:
    """복사본 폴더 → {상대경로(/): [크기, sha256]}."""
    return {p.relative_to(base).as_posix(): [p.stat().st_size, sha256(p)] for p in sorted(base.rglob("*")) if p.is_file()}


def total_hash(lst: dict) -> str:
    return hashlib.sha256(json.dumps(lst, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def input_problems(spec: dict) -> list[str]:
    """복사본이 git 의 해시와 같은가 — 다르면 파일별로 무엇이 달라졌는지(입력 바뀜 = 금액 차이를 코드 탓으로 볼 수 없음)."""
    base = data_dir() / "입력"
    if not base.is_dir():
        return [f"입력 복사본 없음 — {base} (make 먼저 · 자료는 git 밖)"]
    now = listing(base)
    if total_hash(now) == spec["입력_해시"] and len(now) == spec["입력_파일수"]:
        return []
    saved_p = data_dir() / "입력_목록.json"
    saved = json.loads(saved_p.read_text(encoding="utf-8")) if saved_p.is_file() else {}
    out = [f"입력 복사본 해시 다름(파일 {len(now)}개 · git {spec['입력_파일수']}개)"]
    out += [f"바뀜 {k}" for k in sorted(set(now) & set(saved)) if now[k] != saved[k]][:20]
    out += [f"생김 {k}" for k in sorted(set(now) - set(saved))][:20] + [f"없어짐 {k}" for k in sorted(set(saved) - set(now))][:20]
    return out


def copy_inputs(args: dict, files: list[str]) -> tuple[dict, list[str]]:
    """원본에서 읽은 파일 → `입력/<꼬리표>/상대경로` 복사 → (복사본을 가리키는 인자, 복사 안 한 output 아래 파일)."""
    base = data_dir() / "입력"
    if base.exists():
        shutil.rmtree(base)
    roots = [(Path(args[k]).resolve(), tag) for k, tag in ROOT_TAGS if args.get(k)]
    skipped = []
    for f in files:
        p = Path(f).resolve()
        hit = next(((r, tag) for r, tag in roots if p.is_relative_to(r)), None)
        if hit is None:
            if "output" in p.parts:
                skipped.append(str(p))
            continue
        dest = base / hit[1] / p.relative_to(hit[0])
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest)
    new = dict(args)
    for k, v in args.items():
        if k in S.ARG_PATHS and v:
            p = Path(v).resolve()
            hit = next(((r, tag) for r, tag in roots if p == r or p.is_relative_to(r)), None)
            if hit is None:
                raise SystemExit(f"❌ 인자 {k} 가 복사할 폴더 밖: {p}")
            new[k] = str(base / hit[1] / p.relative_to(hit[0]))
    return new, skipped


# ── 명령 ───────────────────────────────────────────────────────────────────────────────

def compute(src: Path, store: S.Store) -> dict:
    res = S.run(kit(src), store, ["old", "new"])
    if NET["n"]:
        res.setdefault("오류", {})["네트워크"] = f"네트워크 시도 {NET['n']}번(첫 = {NET['first']}) — 표본은 확정 판정·사본만"
    return res


def _head() -> str:
    r = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip()


def _write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def cmd_make(a: argparse.Namespace) -> int:
    accts = [x.strip() for x in a.accounts.split(",") if x.strip()]
    args: dict = {k: (str(Path(getattr(a, k)).resolve()) if getattr(a, k, None) else None) for k in S.ARG_PATHS}
    args.update({"basis": a.basis, "issued": a.issued, "only": accts})
    cache = data_dir() / "캐시"
    orig = S.Store(cache, "원본")
    S.new_meta(orig, args, accts)
    print(f"① 원본 경로로 읽기·계산 — {len(accts)}계정", flush=True)
    with TR.Reads(exclude=(orig.dir, a.src)) as rd:            # 계산 중 읽는 파일(판정표·광고 보고서 등)도 모음
        r0 = compute(a.src, orig)
    if r0["오류"]:
        print("❌ 원본 계산 오류", r0["오류"])
        return 1
    files = sorted(set(orig.meta()["entries"][-1]["fp"]["files"]) | set(rd.files()))
    new_args, skipped = copy_inputs(args, files)
    if skipped:
        print("❌ 복사 폴더 밖 output 파일을 읽음(복사본이 원본과 같은 입력이 아님):", *skipped[:20], sep="\n  ")
        return 1
    lst = listing(data_dir() / "입력")
    print(f"② 복사본 {len(lst)}파일 {sum(v[0] for v in lst.values()) / 1e6:.0f}MB — 복사본으로 다시 읽기·계산", flush=True)
    store = S.Store(cache, STORE_NAME)
    S.new_meta(store, new_args, accts)
    r1 = compute(a.src, store)
    m0, m1 = money(r0), money(r1)
    if r1["오류"] or m0 != m1:
        print("❌ 복사본 결과 ≠ 원본 결과", r1["오류"], *[str(x) for x in diffs(m0, m1)[:20]], sep="\n  ")
        return 1
    shutil.rmtree(orig.dir)                                   # 원본 경로 저장 자료 = make 확인용(복사본 저장 자료만 남김)
    _write(data_dir() / "입력_목록.json", lst)
    S.write_json(r1, data_dir() / "결과" / "기준.json")
    _write(SPEC, {"계정": accts, "기준일": a.basis, "발행일": a.issued, "입력_해시": total_hash(lst), "입력_파일수": len(lst),
                  "인자": {k: (Path(v).relative_to(data_dir()).as_posix() if k in S.ARG_PATHS and v else v)
                         for k, v in new_args.items() if k != "only"},
                  "만든": {"날짜": datetime.now().isoformat(timespec="seconds"), "커밋": _head(), "src": str(Path(a.src).resolve())}})
    _write(EXPECT, m1)
    if not NOTICE.is_file():
        NOTICE.write_text(",".join(NOTICE_HEAD) + "\n", encoding="utf-8")
    n = sum(len(c) for months in m1.values() for c in months.values())
    print(f"✅ 고정 표본 만듦 — 계정 {len(m1)} · 계정×달 {sum(len(v) for v in m1.values())} · 금액 칸 {n} · 입력 {len(lst)}파일")
    return 0


def evaluate(src: Path) -> tuple[list[str], list[tuple], dict]:
    """(실패 사유, 실제 차이, 금액) — 입력 해시 → 계산 → 기대 대조 → 예고 대조."""
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    fails = input_problems(spec)
    if fails:
        return fails, [], {}
    store = S.Store(data_dir() / "캐시", STORE_NAME)
    res = compute(src, store)
    S.write_json(res, data_dir() / "결과" / "최근.json")
    fails += [f"계산 오류 {k}: {v}" for k, v in res["오류"].items()]
    got = money(res)
    if sorted(got) != sorted(spec["계정"]):
        fails.append(f"계정 다름 — 표본 {spec['계정']} · 결과 {sorted(got)}")
    if not any(isinstance(v, (int, float)) and v for months in got.values() for c in months.values() for v in c.values()):
        fails.append("결과 금액 전부 0·없음(D-506 ④ — 비교할 금액이 비면 통과 아님)")
    found = diffs(json.loads(EXPECT.read_text(encoding="utf-8")), got)
    notices, bad = read_notices()
    unexpected, unmet = match(found, notices)
    fails += bad + [f"예고 없는 차이: {x}" for x in unexpected] + [f"맞지 않는 예고: {x}" for x in unmet]
    return fails, found, got


def _report(fails: list[str], found: list[tuple]) -> None:
    lines = [f"고정 표본 대조 {datetime.now():%Y-%m-%d %H:%M:%S} · 차이 {len(found)}칸 · 실패 {len(fails)}"]
    lines += [f"차이 {aid} | {m} | {k} | {u} → {v} | {amt}" for aid, m, k, u, v, amt in found]
    lines += [f"❌ {x}" for x in fails]
    (data_dir() / "결과").mkdir(parents=True, exist_ok=True)
    (data_dir() / "결과" / "차이_최근.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:80]) + (f"\n… 외 {len(lines) - 80}줄(결과/차이_최근.txt)" if len(lines) > 80 else ""))


def cmd_check(a: argparse.Namespace) -> int:
    fails, found, _got = evaluate(a.src)
    _report(fails, found)
    print("✅ 고정 표본 통과" if not fails else f"❌ 고정 표본 실패 {len(fails)}건")
    return 1 if fails else 0


def cmd_accept(a: argparse.Namespace) -> int:
    """차이가 예고와 원 단위로 같을 때만 기대 금액 갱신 + 예고 줄 → 예고 기록(날짜·커밋) · 예고 파일 비움."""
    fails, found, got = evaluate(a.src)
    _report(fails, found)
    if fails or not found:
        print("❌ 반영 안 함 — " + ("실패가 있음(위)" if fails else "차이 없음"))
        return 1
    notices, _bad = read_notices()
    new = not NOTICE_LOG.is_file()
    with NOTICE_LOG.open("a", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(NOTICE_HEAD + ["반영 날짜", "반영 전 커밋"])
        for r in notices:
            w.writerow([(r.get(c) or "").strip() for c in NOTICE_HEAD] + [datetime.now().date().isoformat(), _head()])
    _write(EXPECT, got)
    NOTICE.write_text(",".join(NOTICE_HEAD) + "\n", encoding="utf-8")
    print(f"✅ 기대 금액 갱신 — 예고 {len(notices)}줄 → {NOTICE_LOG.name}")
    return 0


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="정산 고정 표본(D-506 ①)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    mk = sub.add_parser("make", help="원본에서 읽은 입력 복사 + 기대 금액 만들기")
    mk.add_argument("--accounts", required=True)
    for k in S.ARG_PATHS:
        mk.add_argument("--" + k.replace("_", "-"), required=k in ("managed_output", "settle_dir", "stats", "inputs"))
    for k in S.ARG_TEXT:
        mk.add_argument("--" + k, required=True)
    for p in (mk, sub.add_parser("check", help="고정 입력으로 계산 → 기대·예고 대조"),
              sub.add_parser("accept", help="차이 = 예고일 때 기대 갱신")):
        p.add_argument("--src", type=Path, default=ROOT / "src")
    return ap


def main(argv: list[str] | None = None) -> int:
    getattr(sys.stdout, "reconfigure", lambda **k: None)(encoding="utf-8")
    argv = sys.argv[1:] if argv is None else argv
    a = _parser().parse_args(argv or ["check"])           # 인자 없음 = check(게이트 run_checks 가 스크립트만 부름)
    return {"make": cmd_make, "check": cmd_check, "accept": cmd_accept}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
