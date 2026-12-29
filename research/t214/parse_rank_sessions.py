"""T-214 조사용 — run_log ③ 구간을 egress 세션 단위로 나눠 차단 모양을 센다(읽기만·앱 코드 아님).

사용: python -X utf8 research/t214/parse_rank_sessions.py <로그파일...>
세션 = '[프록시] ✅ egress X — 순위 진행' 줄부터 다음 그런 줄 전까지.
센 것: 세션 수 · 첫 검색 차단 세션 · 세션당 성공 수 분포 · 첫 검색 뒤(2번째 이후) 검색당 차단 확률 ·
       세션 시작 → 첫 검색 시간 · 차단 IP 가 그 날 이전 로그에서 본 IP 인지 · 차단 이력 skip 수 · 시크릿 표시 여부.
12-29 더함: `[T214]` 줄(A 실측판 rank_probe)이 있으면 파일 줄 아래에 세션별 '엔터전 _abck × 첫 검색 결과' 교차표 ·
       홈·결과 _abck 분포 · 나중 차단 뒤 IP 같음/바뀜/확인실패 · Chrome 판. 시험용 가짜 로그 = research/t214/fake_t214_run_log.log.
"""
from __future__ import annotations

import re
import statistics
import sys
from datetime import datetime
from pathlib import Path

TS = re.compile(r"^\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\.\d+\]")
START = re.compile(r"\[프록시\] ✅ egress (\S+) — 순위 진행")
ECHO = re.compile(r"\[프록시\] egress 확인 — (\S+)")
SKIP_HIST = re.compile(r"차단이력\(")
SEARCH = re.compile(r"🔎 \[")
OK = re.compile(r"✅ 「.*」 순위 = .*기록 완료\((?!같은 화면)")
BLOCK = re.compile(r"쿠팡 접근차단 감지|쿠팡 접근차단 화면")
MISS = re.compile(r"결과 미로딩")
DEAD = re.compile(r"검색창 없음 = IP 불량")
HOME_DENIED = re.compile(r"\[반자동\] 쿠팡 접근차단 화면")   # 키워드 없이(검색 전) 첫 화면이 Access Denied
WAIT5 = re.compile(r"업체가 새 IP 를 줄 때까지")
# T-214 A 실측판(rank_probe · 12-29) 줄 — 세션 안에서만 읽음
T214_CHROME = re.compile(r"\[T214\] 세션시작 chrome=(\S+)")
T214_ABCK = re.compile(r"\[T214\] 시점=(홈|엔터전|결과) abck=(인정됨|미검증|없음|알수없음)")
T214_IP = re.compile(r"\[T214\] 차단뒤IP (같음|바뀜|확인실패) 순번=(\d+)")
ABCK_ROWS = ("인정됨", "미검증", "없음", "알수없음", "기록없음")
FIRST_COLS = ("차단", "통과", "미로딩", "검색창없음", "첫화면차단", "검색없음")
_FIRST = {"block": "차단", "ok": "통과", "miss": "미로딩", "dead": "검색창없음", "home_block": "첫화면차단"}


def _ts(line: str):
    m = TS.match(line)
    return datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S") if m else None


def parse(path: Path):
    sessions, cur = [], None
    skips = waits = 0
    echoed = []
    incog = False
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if "시크릿 창" in line:
            incog = True
        m = ECHO.search(line)
        if m:
            echoed.append(m.group(1))
        if SKIP_HIST.search(line):
            skips += 1
        if WAIT5.search(line):
            waits += 1
        m = START.search(line)
        if m:
            cur = {"ip": m.group(1), "t0": _ts(line), "events": [], "first_search_t": None,
                   "chrome": None, "abck": {}, "ip_after_block": []}
            sessions.append(cur)
            continue
        if cur is None:
            continue
        if _t214(cur, line):
            continue
        if SEARCH.search(line) and cur["first_search_t"] is None:
            cur["first_search_t"] = _ts(line)
        if HOME_DENIED.search(line):
            cur["events"].append("home_block")
        elif OK.search(line):
            cur["events"].append("ok")
        elif BLOCK.search(line):
            cur["events"].append("block")
        elif MISS.search(line):
            cur["events"].append("miss")
        elif DEAD.search(line):
            cur["events"].append("dead")
    return sessions, skips, waits, echoed, incog


def _t214(cur: dict, line: str) -> bool:
    """[T214] 줄이면 세션에 담고 True(차단·통과 판정 줄과 섞이지 않게)."""
    if "[T214]" not in line:
        return False
    m = T214_CHROME.search(line)
    if m:
        cur["chrome"] = m.group(1)
    m = T214_ABCK.search(line)
    if m:
        cur["abck"].setdefault(m.group(1), m.group(2))   # 시점마다 세션 첫 값
    m = T214_IP.search(line)
    if m:
        cur["ip_after_block"].append((m.group(1), int(m.group(2))))
    return True


def t214_report(sessions: list) -> list[str]:
    """세션별 '엔터전 _abck × 첫 검색 결과' 교차표 + 홈·결과 _abck 분포 + 나중 차단 뒤 IP + Chrome 판. [T214] 줄 없으면 []."""
    probed = [s for s in sessions if s.get("chrome") or s.get("abck")]
    if not probed:
        return []
    out = [f"[T214] 측정 세션 {len(probed)}개 · 엔터전 abck × 첫 검색 결과(세션 수)",
           "  " + "엔터전 abck".ljust(8) + "".join(c.rjust(8) for c in FIRST_COLS) + "합계".rjust(6) + "차단률(검색한 세션)".rjust(14)]
    for row in ABCK_ROWS:
        cells = {c: 0 for c in FIRST_COLS}
        for s in probed:
            if s["abck"].get("엔터전", "기록없음") == row:
                cells[_FIRST.get(s["events"][0], "검색없음") if s["events"] else "검색없음"] += 1
        searched = cells["차단"] + cells["통과"] + cells["미로딩"]
        pct = f"{100 * cells['차단'] / searched:.1f}%" if searched else "-"
        out.append("  " + row.ljust(8) + "".join(str(cells[c]).rjust(8) for c in FIRST_COLS)
                   + str(sum(cells.values())).rjust(6) + pct.rjust(14))
    for when in ("홈", "결과"):
        dist = {r: sum(s["abck"].get(when, "기록없음") == r for s in probed) for r in ABCK_ROWS}
        out.append(f"  {when} abck: " + " · ".join(f"{r} {n}" for r, n in dist.items()))
    ips = [v for s in probed for v, _ in s["ip_after_block"]]
    out.append("  나중 차단 뒤 IP: " + " · ".join(f"{v} {ips.count(v)}" for v in ("같음", "바뀜", "확인실패")))
    vers = sorted({s["chrome"] for s in probed if s["chrome"]})
    out.append("  Chrome 판: " + (" · ".join(f"{v} {sum(s['chrome'] == v for s in probed)}" for v in vers) or "기록없음"))
    return out


def summarize(path: Path, seen_before: set):
    sessions, skips, waits, echoed, incog = parse(path)
    used = [s for s in sessions if s["events"]]
    home_block = [s for s in used if s["events"][0] == "home_block"]
    dead_first = [s for s in used if s["events"][0] == "dead"]
    first_block = [s for s in used if s["events"][0] == "block"]
    blocks = sum(e in ("block", "home_block") for s in used for e in s["events"])
    oks = sum(e == "ok" for s in used for e in s["events"])
    # 2번째 이후 검색(첫 검색을 통과한 세션의 뒤 검색)에서 차단 비율
    later = [e for s in used if s["events"][0] == "ok" for e in s["events"][1:] if e in ("ok", "block")]
    later_block = sum(e == "block" for e in later)
    oks_per = [sum(e == "ok" for e in s["events"]) for s in used]
    dwell = [(s["first_search_t"] - s["t0"]).total_seconds() for s in used if s["first_search_t"] and s["t0"]]
    blocked_ips = {s["ip"] for s in used if "block" in s["events"]}
    known = len(blocked_ips & seen_before)
    t = [s["t0"] for s in sessions if s["t0"]]
    span_h = (max(t) - min(t)).total_seconds() / 3600 if t else 0
    row = {
        "file": path.name, "incog": incog, "span_h": round(span_h, 1), "sessions": len(used),
        "home_block(검색전)": len(home_block), "dead_first": len(dead_first),
        "first_search_block": len(first_block),
        "first_block_pct(검색한세션중)": round(100 * len(first_block) / max(1, len(used) - len(home_block) - len(dead_first)), 1),
        "ok": oks, "block": blocks,
        "block_pct_of_search": round(100 * blocks / (oks + blocks), 1) if oks + blocks else 0,
        "later_searches": len(later), "later_block": later_block,
        "later_block_pct": round(100 * later_block / len(later), 1) if later else 0,
        "ok_per_session_median": statistics.median(oks_per) if oks_per else 0,
        "sessions_0ok": sum(1 for x in oks_per if x == 0),
        "sessions_ge5ok": sum(1 for x in oks_per if x >= 5),
        "dwell_median_s": round(statistics.median(dwell)) if dwell else None,
        "hist_skips": skips, "wait5": waits,
        "blocked_ips": len(blocked_ips), "blocked_ips_seen_before": known,
        "distinct_echo_ips": len(set(echoed)),
    }
    # 첫 검색 차단 여부 vs 세션 시작→첫 검색 시간(짧음 <30s / 김)
    short = [s for s in used if s["first_search_t"] and (s["first_search_t"] - s["t0"]).total_seconds() < 30]
    long_ = [s for s in used if s["first_search_t"] and (s["first_search_t"] - s["t0"]).total_seconds() >= 30]
    row["first_block_dwell<30s"] = f"{sum(s['events'][0] == 'block' for s in short)}/{len(short)}"
    row["first_block_dwell>=30s"] = f"{sum(s['events'][0] == 'block' for s in long_)}/{len(long_)}"
    return row, set(echoed), t214_report(sessions)


def main(argv):
    seen: set = set()
    for p in sorted(Path(a) for a in argv):
        row, ips, t214 = summarize(p, seen)
        print(" | ".join(f"{k}={v}" for k, v in row.items()))
        for line in t214:
            print(line)
        seen |= ips


if __name__ == "__main__":
    main(sys.argv[1:])
