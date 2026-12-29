"""T-214 조사용 — 새 세션 '첫 검색' 차단률을 IP 이력·실행 안 시각·같은 날 반복 사용으로 나눠 본다(읽기만).

사용: python -X utf8 research/t214/first_search_split.py <로그파일...>  (날짜 순으로 넘김)
첫 검색 = 세션(egress)의 첫 'ok'/'block' 사건. 검색 전 첫 화면 차단(home_block)·IP 불량(dead)은 뺀다.
"""
from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from parse_rank_sessions import parse  # noqa: E402


def main(argv):
    prev_blocked: set = set()     # 그 날 이전 로그에서 '차단'된 IP
    prev_seen: set = set()        # 그 날 이전 로그에서 세션을 연 IP(결과 무관)
    tot = defaultdict(lambda: [0, 0])   # 구분 → [첫 검색 수, 그중 차단]
    for p in sorted(Path(a) for a in argv):
        sessions, *_ = parse(p)
        today_seen: set = set()
        day = defaultdict(lambda: [0, 0])
        t0 = min((s["t0"] for s in sessions if s["t0"]), default=None)
        for s in sessions:
            ev = [e for e in s["events"] if e in ("ok", "block")]
            if not ev or (s["events"] and s["events"][0] in ("home_block", "dead")):
                today_seen.add(s["ip"])
                continue
            b = ev[0] == "block"
            keys = ["전체"]
            keys.append("IP=전날까지 차단됨" if s["ip"] in prev_blocked
                        else ("IP=전날까지 봤음(차단 없음)" if s["ip"] in prev_seen else "IP=처음"))
            keys.append("오늘 같은 IP 두 번째 이후" if s["ip"] in today_seen else "오늘 이 IP 처음")
            if t0 and s["t0"]:
                h = (s["t0"] - t0).total_seconds() / 3600
                keys.append("실행 시작 0~2시간" if h < 2 else ("2~5시간" if h < 5 else "5시간 뒤"))
            for k in keys:
                day[k][0] += 1
                day[k][1] += b
                tot[k][0] += 1
                tot[k][1] += b
            today_seen.add(s["ip"])
        print(p.name, " · ".join(f"{k} {v[1]}/{v[0]}" for k, v in day.items()))
        for s in sessions:
            prev_seen.add(s["ip"])
            if "block" in s["events"] or "home_block" in s["events"]:
                prev_blocked.add(s["ip"])
    print("== 합계")
    for k, v in tot.items():
        print(f"  {k}: 첫 검색 {v[0]} · 차단 {v[1]} ({100 * v[1] / v[0]:.1f}%)" if v[0] else f"  {k}: 0")


if __name__ == "__main__":
    main(sys.argv[1:])
