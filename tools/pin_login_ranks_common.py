"""핀(로그인·발견·반자동 순위) — 공통 준비(경로·가짜 객체·도우미).

pin_login_ranks.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 pin_login_ranks.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

from coupang_analytics import config  # noqa: E402
from coupang_analytics import pipeline_ranks as PR  # noqa: E402  (③순위 분리 — rank 내부 patch 대상)
from coupang_analytics import pipeline_ranks_page as RP  # noqa: E402
from coupang_analytics import rank as R  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402

# 프록시(노출순위 egress)는 외부 의존 — 핀 대상 아님. apply_proxy_override 는 미설정 시 '기본 ON'이라,
# 프록시 인프라가 없는 핀에서 track_ranks 가 순위를 스킵해 버린다 → 무력화해 '프록시 OFF' 기준선으로
# 돈다(프록시 자체 검증은 test_proxy_patch·verify_offline[P]가 전담).
config.apply_proxy_override = lambda log=None: None


def _check(cond: bool, msg: str) -> None:
    print(f"    {'[통과]' if cond else '[실패]'} {msg}")
    if not cond:
        raise AssertionError(msg)


# ── 가짜 브라우저(WingBrowser 경계) ─────────────────────────────
# 로그인 국면이 부르는 것만 구현: goto/show/hide/to_front/authenticated/autofill_login/
# wait_for_login/classify_login + page(wait_for_timeout/url/add_init_script/evaluate/keyboard).
# 동작은 모듈 전역 _SPEC(딕셔너리)로 시험마다 지정한다. 시퀀스 값은 호출 순서대로 소비(마지막 값 유지).
_SPEC: dict = {}
_COUNT: dict = {}
_FILLED: list = []   # 자동입력에 넣은 값 순서(가짜 값만 — 성공 값 먼저 T-160 핀)


def _seq(name: str, calls: int, default):
    seq = _SPEC.get(name, [default])
    return seq[min(calls - 1, len(seq) - 1)]


class _FakeKeyboard:
    def press(self, *a, **k):
        pass


class _FakePage:
    def __init__(self, url: str):
        self.url = url
        self.keyboard = _FakeKeyboard()

    def wait_for_timeout(self, ms):
        pass

    def add_init_script(self, script):
        pass

    def evaluate(self, script):
        return None


class _FakeWing:
    def __init__(self, *a, **k):
        self.page = _FakePage(_SPEC.get("url", "https://wing.coupang.com/"))
        self.context = SimpleNamespace(browser=None, pages=[self.page])
        self._auth = 0
        self._wait = 0

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def show(self):
        _COUNT["show"] = _COUNT.get("show", 0) + 1

    def hide(self):
        pass

    def to_front(self):
        pass

    def goto(self, url):
        pass

    def authenticated(self) -> bool:
        self._auth += 1
        return bool(_seq("authenticated", self._auth, False))

    def is_suspended(self) -> bool:
        return bool(_SPEC.get("suspended", False))   # 기본 정상(정지 아님) — 정지 게이트 통과

    def autofill_login(self, account_id, pw, on_log=None) -> bool:
        _COUNT["autofill"] = _COUNT.get("autofill", 0) + 1
        _FILLED.append(pw)
        return bool(_SPEC.get("autofill", True))

    def wait_for_login(self, **kwargs) -> bool:
        self._wait += 1
        _COUNT["wait_for_login"] = _COUNT.get("wait_for_login", 0) + 1
        _COUNT.setdefault("wait_kwargs", []).append(kwargs)   # skip_on_otp·timeout 확인용(R274 2차 인증 로그인 핀)
        return bool(_seq("wait_for_login", self._wait, False))

    def classify_login(self):
        return tuple(_SPEC.get("classify", ("timeout", "")))


# ── 반자동 순위 상태기계 핀 ────────────────────────────────────
def _rank_wb(path: Path, *, keywords=("kw1", "kw2"), second_optionless=False, vids=("vidR",)) -> OutputWorkbook:
    """반자동 순위 구동용 최소 워크북 — 계정1·상품1(vid·키워드·최신 일자)."""
    wb = OutputWorkbook.empty()
    biz = "비즈R"
    wb.ensure_account(biz)
    wb.ensure_product_block(biz, "상품R", config.KIND_CONTRACT, list(keywords), registered="상품R")
    wb.set_product_vids(biz, "상품R", list(vids))
    if second_optionless:   # 다중옵션 2차 블록(키워드 없음) → 순위 대상 아님(건너뜀 검증)
        wb.ensure_product_block(biz, "상품R (그레이)", config.KIND_CONTRACT, [],
                                rank_rows=False, registered="상품R")
        wb.set_product_vids(biz, "상품R (그레이)", ["vidGray"])
    wb.ensure_date(biz, "2026-09-20")
    wb.save(path)
    return wb


def _install_rank_fakes(wait_results, serp=None):
    """반자동 순위 헬퍼 경계 페이크. wait_results=키워드마다 (page, blocked) 반환할 리스트(순서 소비).
    serp=(parse_serp_rank 반환 result, scanned) — 기본은 3위 발견. 미발견은 ({'제품':(None,None)}, 개수)."""
    state = {"i": 0, "kws": []}

    def fake_wait(browser, kw, should_stop, timeout):
        i = state["i"]
        state["i"] += 1
        state["kws"].append(kw)
        return wait_results[min(i, len(wait_results) - 1)]

    serp = serp if serp is not None else ({"제품": (3, None)}, 3)
    # ③순위는 pipeline_ranks 로 분리 — rank 내부 호출은 PR 네임스페이스로 resolve 되므로 PR 을 패치한다.
    RP._prefill_search = lambda browser, kw: True
    RP._search_box_present = lambda browser: True   # 정상 쿠팡 화면(검색창 있음) — IP 불량 판정은 test_proxy_patch(D-090)
    RP._submit_search = lambda browser, kw: None
    RP._wait_results_loaded = fake_wait
    PR.human_mouse = SimpleNamespace(browse_serp=lambda pg: None)
    PR.random = SimpleNamespace(uniform=lambda a, b: 0.0)   # 타이핑 후 '짧게 멈춤' pause 를 0으로(시험 단축)
    R.parse_serp_rank = lambda pg, matcher, max_rank=None: serp   # (result, scanned) 튜플
    return state
