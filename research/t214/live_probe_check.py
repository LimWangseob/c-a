"""T-214 A 실측판 라이브 짧은 확인(노트북 · 소유자 12-29 13:52 "추천대로 노트북 라이브 짧게 실행").

실제 순위 코드(_track_ranks_semi)를 지금 설정 그대로(프록시·간격 45~75초·보이는 창·타이핑+Enter) 돌리되
작업표는 임시 최소 워크북(계정 1·상품 1·키워드 3)이라 운영 마스터·구글시트는 건드리지 않는다.
제한 시간(기본 6분)이 지나면 should_stop 으로 멈춘다. 로그 = 인자로 준 파일(+화면).
사용: python -X utf8 research/t214/live_probe_check.py <로그 파일> [분]
"""
from __future__ import annotations

import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from coupang_analytics import config  # noqa: E402
from coupang_analytics import pipeline_ranks as PR  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402

KEYWORDS = ["물티슈", "텀블러", "수면양말"]


def main() -> int:
    log_path = Path(sys.argv[1])
    minutes = float(sys.argv[2]) if len(sys.argv) > 2 else 6.0
    log_path.parent.mkdir(parents=True, exist_ok=True)
    fh = log_path.open("w", encoding="utf-8")

    def log(m: str) -> None:
        line = f"{time.strftime('%H:%M:%S')} {m}"
        print(line, flush=True)
        fh.write(line + "\n")
        fh.flush()

    config.apply_rank_nav_delay_override(log)
    config.apply_proxy_override(log)
    config.apply_rank_images_override(log)
    tmp = Path(tempfile.mkdtemp(prefix="t214_live_"))
    path = tmp / "t214_live.xlsx"
    wb = OutputWorkbook.empty()
    biz = "T214확인"
    wb.ensure_account(biz)
    wb.ensure_product_block(biz, "확인상품", config.KIND_CONTRACT, KEYWORDS, registered="확인상품")
    wb.set_product_vids(biz, "확인상품", ["1"])
    wb.ensure_date(biz, time.strftime("%Y-%m-%d"))
    wb.save(path)
    t0 = time.monotonic()
    log(f"== T-214 라이브 확인 시작 · 제한 {minutes}분 · 임시 작업표 {path} ==")
    PR._track_ranks_semi(wb, path, log, lambda: time.monotonic() - t0 > minutes * 60)
    log("== T-214 라이브 확인 끝 ==")
    fh.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
