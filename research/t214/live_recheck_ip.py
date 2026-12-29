"""T-214 측정판 '차단 뒤 새 탭 IP 다시 확인'(rank_probe.recheck_ip) 경로만 라이브로 확인(쿠팡 접속 없음).

순위와 같은 방식(_run_on_egress · 시크릿 창 · 프록시 인증)으로 브라우저를 연 뒤, 쿠팡 검색 없이
rank_probe.Session.after_block 을 '차단으로 멈춤'으로 불러 새 탭 → IP 확인 주소 → 닫기 흐름과 로그 줄을 본다.
사용: python -X utf8 research/t214/live_recheck_ip.py <로그 파일>
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from coupang_analytics import config  # noqa: E402
from coupang_analytics import pipeline_ranks as PR  # noqa: E402
from coupang_analytics import proxy_pool  # noqa: E402
from coupang_analytics import rank_probe  # noqa: E402


def main() -> int:
    log_path = Path(sys.argv[1])
    log_path.parent.mkdir(parents=True, exist_ok=True)
    fh = log_path.open("w", encoding="utf-8")

    def log(m: str) -> None:
        line = f"{time.strftime('%H:%M:%S')} {m}"
        print(line, flush=True)
        fh.write(line + "\n")
        fh.flush()

    config.apply_proxy_override(log)
    px, _ok, _why = proxy_pool.pick_rank_proxy(log=log)
    if not px:
        log("== 프록시 없음 — 확인 안 함 ==")
        return 2

    def run_once(browser, egress) -> bool:
        s = rank_probe.Session(browser, log)
        s.passed = 1   # '결과가 한 번 나온 세션'으로 두고 after_block 경로를 부름(쿠팡 검색 없음)
        tabs_before = len(browser.context.pages)
        s.after_block(True, egress)
        log(f"  [확인] 탭 수 전 {tabs_before} · 뒤 {len(browser.context.pages)} · 검색 탭 주소 {browser.page.url[:40]}")
        return False

    egress, outcome, _ = PR._run_on_egress(False, px, run_once, log, skip_blocked=False)
    log(f"== 끝 · egress {egress} · {outcome} ==")
    fh.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
