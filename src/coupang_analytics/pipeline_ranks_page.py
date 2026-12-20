"""③ 순위 — 쿠팡 검색 화면 읽기·검색 제출·차단 판정(화면 1개를 다루는 함수).

pipeline_ranks.py 에서 분리(800줄 상한 D-068 · 행동 불변). 시험 monkeypatch 는 이 모듈의 심볼을 바꿔야 한다(pipeline_ranks 아님).
"""
from __future__ import annotations

import re
import time
from datetime import datetime
from pathlib import Path

from . import config
from . import human_mouse
from .rank import human_type_query


def _search_q(url: str) -> str | None:
    """검색결과 URL 이면 q(디코드·공백제거) 반환, 아니면 None."""
    from urllib.parse import unquote
    if "/np/search" not in url or "q=" not in url:
        return None
    for part in url.split("?", 1)[-1].split("&"):
        if part.startswith("q="):
            return unquote(part[2:]).replace("+", " ").replace(" ", "")
    return None


# 쿠팡 차단/권한없음 페이지 마커(실측: "요청하신 페이지의 사용권한이 없습니다 … 제한된 페이지").
_BLOCK_PAGE_MARKERS = ("사용권한", "제한된", "Access Denied", "Denied", "죄송")


def _block_marker(pg) -> str:
    """현재 페이지가 쿠팡 차단/권한없음 안내 페이지면 **맞은 판정 단어**, 아니면 ''(사람이 그 창에서 봤을 화면)."""
    try:
        txt = pg.inner_text("body")[:400]
    except Exception:
        try:
            txt = pg.title() or ""
        except Exception:
            return ""
    return next((m for m in _BLOCK_PAGE_MARKERS if m in txt), "")


def _looks_blocked(pg) -> bool:
    return bool(_block_marker(pg))


# 차단 판정 증거(2026-10-13): 판정 단어만으론 원인 확정이 안 됐다(10-12 밤 '밀키트' 569회 — 통제 실험이 따로 필요했음).
_EVIDENCE_DIR = Path("output") / "_순위차단"
_EVIDENCE_KEEP = 20


def _save_block_evidence(pg, kw: str, marker: str) -> dict:
    """차단 판정 순간의 화면 증거(판정 단어·주소·제목·본문 앞부분 txt + 캡처 png)를 최근 _EVIDENCE_KEEP 건만 남긴다.
    반환 {marker, file} — 저장 실패는 {marker, error}(호출부가 로그에 그대로 남김·검색 흐름은 계속)."""
    info = {"marker": marker}
    try:
        _EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
        stem = f"{datetime.now():%m%d_%H%M%S_%f}_{re.sub(r'[^0-9A-Za-z가-힣]', '_', kw)[:20]}"
        body = pg.inner_text("body")[:1500]
        (_EVIDENCE_DIR / f"{stem}.txt").write_text(
            f"키워드: {kw}\n판정 단어: {marker}\n주소: {_live_url(pg)}\n제목: {pg.title()}\n\n{body}", encoding="utf-8")
        pg.screenshot(path=str(_EVIDENCE_DIR / f"{stem}.png"))
        info["file"] = stem
        for old in sorted(_EVIDENCE_DIR.glob("*.txt"))[:-_EVIDENCE_KEEP]:
            old.unlink()
            old.with_suffix(".png").unlink(missing_ok=True)
    except Exception as exc:
        info["error"] = f"{exc.__class__.__name__}: {str(exc)[:80]}"
    return info


# IP 불량(D-090) — 쿠팡 화면에 검색창이 없음 = 이 IP 로는 쿠팡이 안 열림(키워드 탓 아님).
_DEAD = "dead"
_DEAD_BLOCK = "dead_block"     # 검색창 없는 화면이 실제 쿠팡 접근차단 화면(Access Denied 등) — 흐름은 IP 불량, 기록은 차단(T-47)
_SEARCH_BOX_JS = "() => !!document.querySelector(\"input[name='q'], input.headerSearchKeyword, #headerSearchKeyword\")"
_SEARCH_BOX_WAIT_SEC = 15      # 느리게 뜨는 화면 여유(실측 10-20: 검색창 있는 IP 의 미로딩은 4건뿐)
_DEAD_STREAK_STOP = 15         # 성공 없이 IP 불량이 이만큼 이어지면 쿠팡 화면 구조 변경 의심 → ③ 마침(실측 최대 연속 5)


def _search_box_present(browser) -> bool:
    """창(모든 탭)에 쿠팡 검색창이 있나 — _SEARCH_BOX_WAIT_SEC 까지 기다림. 크롬 연결 오류 화면이면 바로 False."""
    deadline = time.time() + _SEARCH_BOX_WAIT_SEC
    while True:
        for pg in _all_pages(browser):
            try:
                if pg.evaluate(_SEARCH_BOX_JS):
                    return True
            except Exception:
                continue
        if time.time() >= deadline or _connection_down(browser):
            return False
        time.sleep(1.0)


def _connection_down(browser) -> bool:
    """창이 크롬 연결 오류 페이지(chrome-error://)면 True — 프록시 경로 장애(쿠팡 차단 아님·2026-10-13 구분)."""
    try:
        return any(_live_url(pg).startswith("chrome-error://") for pg in _all_pages(browser))
    except Exception:
        return False   # 창 상태를 못 읽음 = 판정 불가 → 일반 미로딩으로 처리(연결 장애로 단정 안 함)


def _live_url(pg) -> str:
    """페이지의 **현재 렌더러 실제 URL**(location.href 직접 읽기).

    실측(2026-09-11): connect_over_cdp 장기 연결에서 사용자가 창에서 직접 검색하면 Playwright 가 그
    네비게이션 이벤트를 놓쳐 캐시된 `pg.url` 이 이전(홈) URL 로 **고착**되는 일이 있다(별도 연결로는 최신
    q 가 보이는데 앱은 "입력 대기 중"만 반복). 캐시 대신 렌더러에서 location.href 를 직접 읽어 이를 회피.
    """
    try:
        u = pg.evaluate("() => location.href")
        if u:
            return u
    except Exception:
        pass
    try:
        return pg.url or ""
    except Exception:
        return ""


# 반자동 자동입력 — 뜬 창의 검색창에 키워드를 **사람처럼 한 글자씩 실제 키보드로** 친다(붙여넣기 아님).
# ⚠️ 쿠팡은 붙여넣기/즉시 채움(비신뢰 input)을 감지해 차단하므로 반드시 타이핑(rank.human_type_query 재사용).
def _prefill_search(browser, kw: str) -> bool:
    """뜬 창의 보이는 검색창에 kw 를 **사람처럼 한 글자씩 실제 키보드로 타이핑**(붙여넣기 아님, 제출은 안 함).

    ⚠️ 쿠팡은 붙여넣기/즉시 채움(비신뢰 input)을 감지해 차단하고 실제 키입력만 통과시킨다(실측) → 반드시 타이핑.
    browser.page(앞 창) 우선, 실패 시 다른 탭. 성공 True(실패 시 호출부가 복사 폴백 안내)."""
    pages = _all_pages(browser)
    try:
        if browser.page in pages:
            pages = [browser.page] + [p for p in pages if p is not browser.page]
    except Exception:
        pass
    for pg in pages:
        try:
            human_mouse.approach_search(pg)   # 타이핑 직전 커서를 검색창으로(사람처럼)
            if human_type_query(pg, kw):
                return True
        except Exception:
            continue
    return False


# 자동제출 폴백 — Enter 가 폼을 안 넘길 때 검색버튼 클릭 또는 폼 submit.
_SUBMIT_JS = r"""() => {
  const input = document.querySelector("input[name='q'], input.headerSearchKeyword");
  if (!input) return false;
  const btn = document.querySelector(
      "form [type='submit'], button[type='submit'], [class*='searchButton'], [class*='search-btn']");
  if (btn) { btn.click(); return true; }
  if (input.form) { input.form.submit(); return true; }
  return false;
}"""


# 검색이 이미 출발했는지 — Enter 앞에 '이 페이지를 떠남' 표시를 걸어 두고 읽는다(주소는 응답이 와야 바뀌어 늦음).
_WATCH_LEAVE_JS = """() => { window.__leaving = false;
  window.addEventListener('beforeunload', () => { window.__leaving = true; }); }"""
_STARTED_JS = "() => [location.href, window.__leaving === true]"


def _search_started(page, want: str) -> bool:
    """Enter 로 검색이 출발했나 — 이미 검색 주소로 바뀌었거나(q 일치), 응답을 기다리며 이 페이지를 떠나는 중.
    읽기 오류도 출발로 본다: 출발하면 이 읽기가 응답까지 멈췄다가 'context was destroyed' 로 끝난다(실제 Chrome·프록시 실측
    12-15 · 2.5·4초). 여기서 '아님'으로 보면 2초가 이미 지나 새로 뜬 결과 화면에서 버튼을 눌러 또 검색한다."""
    try:
        href, leaving = page.evaluate(_STARTED_JS)
    except Exception:
        return True
    return leaving is True or _search_q(href) == want


def _submit_search(browser, kw: str) -> bool:
    """자동제출 — 프리필된 검색창에서 Enter(사이트 자체 JS로 검색=사람 조작에 가장 가까움). 실패 시 버튼/폼 폴백.

    ⚠ 이중 검색요청 방지(2026-10-02·D-467): Enter 뒤 RANK_SUBMIT_CONFIRM_SEC 동안 **검색이 출발했는지**(_search_started)
    확인해, 출발했으면 버튼/폼 제출을 하지 않는다. 예전엔 주소가 바뀐 것만 봐서 응답이 2초보다 늦으면 이미 보낸 검색을
    한 번 더 보냈다(12-15 재현: 응답 2.5·4·8초 = 요청 2번). Enter 가 폼을 못 넘긴 화면일 때만 버튼/폼으로 제출한다.
    반환 = 버튼/폼으로 제출했나(종료 요약 집계). 성공 여부(결과 로드)는 이후 _wait_results_loaded 로 판정한다.
    """
    try:
        browser.page.evaluate(_WATCH_LEAVE_JS)
    except Exception as exc:
        print(config.format_log(f"[순위] 검색 출발 표시 못 검({exc.__class__.__name__}) — 주소로만 확인"))
    try:
        browser.page.keyboard.press("Enter")
    except Exception:
        pass
    want = kw.replace(" ", "")
    deadline = time.time() + max(0.0, getattr(config, "RANK_SUBMIT_CONFIRM_SEC", 2.0))
    while True:
        if _search_started(browser.page, want):
            return False
        if time.time() >= deadline:
            break
        time.sleep(0.1)
    try:   # Enter 로 안 넘어가는 화면 — 그때만 검색버튼/폼 제출(진짜 폴백)
        browser.page.evaluate(_SUBMIT_JS)
    except Exception:
        pass
    return True


def _wait_results_loaded(browser, kw: str, should_stop, timeout: float):
    """자동제출 후 kw 검색결과가 **완전히 로드**될 때까지 대기(사람 안내 없음). (pg, blocked) 반환.

    URL q==kw + document.readyState=='complete' + 상품 존재를 모두 만족해야 결과로 인정(로딩 중/전환 중 오독 방지
    = '결과를 기다림'). 상품 0인데 차단 페이지 마커면 blocked=True. 타임아웃/중지면 (None, blocked).
    """
    from .rank import extract_items
    want = kw.replace(" ", "")
    deadline = time.time() + timeout
    blocked = False
    while time.time() < deadline:
        if should_stop():
            return None, blocked
        for pg in _all_pages(browser):
            if _search_q(_live_url(pg)) != want:
                continue
            try:
                if pg.evaluate("() => document.readyState") != "complete":
                    continue     # 아직 로딩 중 → 기다림
            except Exception:
                continue
            try:
                items = extract_items(pg)
            except Exception:
                items = []
            if items:
                return pg, False
            marker = _block_marker(pg)
            if marker:                # 확정 차단 페이지 → 증거 남기고 데드라인(40s) 안 기다리고 즉시 반환(빠른 반응)
                return None, _save_block_evidence(pg, kw, marker)
        time.sleep(1.0)
    return None, blocked


def _interruptible_sleep(total_sec: float, should_stop, log=None, resume_label: str = "") -> None:
    """긴 쿨다운 대기 — should_stop 을 주기적으로 확인해 **즉시 중지 가능**, 5분마다 남은시간 하트비트 로그.

    자리 비운 사용자가 '멈춘 줄 알고 4시간 방치'하지 않도록, 대기 중임을 로그로 계속 알린다.
    """
    end = time.time() + total_sec
    next_beat = 0.0
    while time.time() < end:
        if should_stop():
            return
        if log and time.time() >= next_beat:
            mins = max(0, int((end - time.time()) // 60) + 1)
            log(f"    ⏳ 쿨다운 대기 중… 약 {mins}분 후 자동 재개{resume_label}")
            next_beat = time.time() + 300     # 5분마다 하트비트
        time.sleep(min(5.0, max(0.5, end - time.time())))


def _all_pages(browser):
    """연결된 브라우저의 **모든 컨텍스트×모든 탭**(방어적). 단일 컨텍스트라도 전부 순회. 실패 시 browser.page."""
    ctxs = []
    try:
        b = browser.context.browser
        ctxs = list(b.contexts) if b else [browser.context]
    except Exception:
        ctxs = [browser.context] if browser.context else []
    pages = []
    for ctx in ctxs:
        try:
            pages.extend(ctx.pages)
        except Exception:
            continue
    return pages or [browser.page]
