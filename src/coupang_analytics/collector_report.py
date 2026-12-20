"""판매분석 '상품별 판매' 엑셀 리포트 내려받기(폴더 감시 · 진단 로그).

collector.py 에서 분리(800줄 상한 D-068 · 행동 불변). 시험이 바꿔 끼우는 대상(download_report·_wait_new_xlsx)은 이 모듈이다.
"""
from __future__ import annotations

import shutil
import time
from pathlib import Path
from playwright.sync_api import TimeoutError as PWTimeout


_SALES_URL = ("https://wing.coupang.com/tenants/business-insight/sales-analysis"
              "?start_date={f}&end_date={t}")
_LOAD_WAIT_MS = 6000       # 데이터 안정화 대기
_DOWNLOAD_WAIT_S = 150     # 비동기 리포트 생성·다운로드 폴링(최대 초)


def _folder_snapshot(d: Path) -> list[str]:
    """폴더 내 파일명+크기 목록(진단용)."""
    try:
        return [f"{p.name}({p.stat().st_size}B)" for p in sorted(d.iterdir()) if p.is_file()][-8:]
    except Exception as exc:
        return [f"<목록실패:{exc.__class__.__name__}>"]


def _fresh_download_dir(out: Path, log) -> Path:
    """이번 다운로드 전용 빈 하위폴더를 만든다.

    쿠팡은 매 계정 **같은 파일명**으로 리포트를 내려주는데, 직전 계정 파일이 폴더에 남아 있으면
    이름 충돌로 새 파일이 안 생기거나(감지 실패), 그 파일을 우리가 파싱하며 잠가 삭제도 막힌다
    (PermissionError, 라이브 실측). → 매 다운로드를 **격리된 빈 폴더**로 받아 충돌·잠금을 원천 차단.
    파싱 직후 discover 가 그 폴더를 바로 지우므로 평소엔 쌓이지 않는다. 남은 옛 폴더가 있으면 조용히
    정리(실행 중 OS 가 잠깐 파일을 잡아 실패해도 무해 — 다음 기회에 지워짐, 로그로 시끄럽게 하지 않음).
    """
    for old in out.glob("dl_*"):
        shutil.rmtree(old, ignore_errors=True)
    dl_dir = out / f"dl_{time.strftime('%Y%m%d_%H%M%S')}"
    dl_dir.mkdir(parents=True, exist_ok=True)
    return dl_dir


def _wait_new_xlsx(dl_dir: Path, timeout: float, log, events, page) -> Path:
    """빈 전용 폴더(dl_dir)에 완료된 .xlsx 가 나타날 때까지 대기.

    폴더가 비어 있어 새 파일=이번 다운로드로 확정. 대기 중 폴더/이벤트를 6초마다 로그,
    타임아웃 시 이벤트·기본 다운로드폴더·페이지 본문까지 남겨 원인을 좁힌다.
    """
    start = time.time()
    deadline = start + timeout
    log(f"  [수집] 다운로드 대기 시작(최대 {int(timeout)}s) — 감시 폴더: {dl_dir.name}")
    last_report = 0.0
    while time.time() < deadline:
        done = list(dl_dir.glob("*.xlsx"))
        part = list(dl_dir.glob("*.crdownload"))
        if done:
            newest = max(done, key=lambda p: p.stat().st_mtime)
            size = newest.stat().st_size
            time.sleep(1.0)
            if size > 0 and newest.stat().st_size == size:      # 크기 안정 = 완료
                log(f"  [수집] ✅ 다운로드 감지: {newest.name} ({size}B, {int(time.time()-start)}s 만에)")
                return newest
        if time.time() - last_report > 6:                       # 6초마다 진행 로그
            state = "다운로드중(.crdownload)" if part else ("완료대기" if events else "미시작")
            log(f"  [수집] …대기 {int(time.time()-start)}s · 상태={state} · 폴더={_folder_snapshot(dl_dir)} · 이벤트={events or '없음'}")
            last_report = time.time()
        time.sleep(1.0)
    # 타임아웃 — 원인 단서 최대한 남김
    log(f"  [수집] ⏱ 다운로드 타임아웃({int(timeout)}s). 폴더 최종={_folder_snapshot(dl_dir)}")
    log(f"  [수집] 다운로드 이벤트 전체: {events or '없음 → 클릭이 다운로드를 트리거하지 못함(버튼/메뉴 오클릭 의심)'}")
    home_dl = Path.home() / "Downloads"
    other = [p.name for p in home_dl.glob("*.xlsx") if p.stat().st_mtime >= start - 5] if home_dl.exists() else []
    if other:
        log(f"  [수집] ⚠ 리포트가 기본 다운로드 폴더로 샜을 수 있음: {home_dl} → {other[-5:]} (CDP 경로 미적용 의심)")
    log(f"  [수집] 페이지 본문(앞 180자): {_body_head(page)}")
    raise TimeoutError("리포트 다운로드 대기 시간 초과")


def download_report(page, date_from: str, date_to: str,
                    out_dir: str | Path = "data/reports", log=None, menu: str = "상품별 판매") -> Path:
    """판매분석 엑셀 다운로드 → 저장 파일 경로. 각 단계 로그. menu = 드롭다운 항목('상품별 판매'·'기간별 판매' —
    실측 2026-10-14, 예전 이름 '상품별 판매 리포트'는 화면에 없음)."""
    log = log or (lambda m: None)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    dl_dir = _fresh_download_dir(out, log)             # ① 격리 폴더: 잠금·이름충돌 차단
    client = page.context.new_cdp_session(page)
    # ② 다운로드 이벤트 구독 — 클릭이 실제 다운로드를 트리거했는지/완료됐는지 즉시 로그
    events: list[str] = []

    def _on_begin(p):
        msg = f"시작:{p.get('suggestedFilename', '?')}"
        events.append(msg)
        log(f"  [수집] ▷ 다운로드 {msg} (url={str(p.get('url',''))[:60]})")

    def _on_progress(p):
        st = p.get("state", "?")
        if st in ("completed", "canceled"):
            events.append(f"진행:{st}")
            log(f"  [수집] ▷ 다운로드 진행={st}")

    client.send("Page.enable")
    client.send("Browser.setDownloadBehavior", {
        "behavior": "allow", "downloadPath": str(dl_dir.resolve()), "eventsEnabled": True})
    client.on("Page.downloadWillBegin", _on_begin)
    client.on("Browser.downloadProgress", _on_progress)
    client.send("Page.setDownloadBehavior", {"behavior": "allow", "downloadPath": str(dl_dir.resolve())})
    log(f"  [수집] CDP 다운로드 폴더 지정: {dl_dir.resolve()}")

    url = _SALES_URL.format(f=date_from, t=date_to)
    log(f"  [수집] 판매분석 이동: {url}")
    try:  # 데이터 API 응답 대기 → 데이터 로드 보장
        with page.expect_response(lambda r: "vi-detail-search" in r.url, timeout=25000):
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
        log("  [수집] vi-detail-search 응답 수신(데이터 로드됨)")
    except PWTimeout:
        log(f"  [수집] ⚠ vi-detail-search 25s 내 미수신 — 데이터 미로드 가능. 현재 URL: {page.url}")

    try:
        btn = page.get_by_text("엑셀 다운로드").first
        btn.wait_for(state="visible", timeout=30000)
    except PWTimeout:
        log(f"  [수집] ✖ '엑셀 다운로드' 버튼 30s 내 못 찾음 — 페이지 구조 변경/데이터 없음 의심. "
            f"URL: {page.url} · 본문: {_body_head(page)}")
        raise
    log("  [수집] '엑셀 다운로드' 버튼 발견 → 데이터 안정화 대기 후 클릭")
    page.wait_for_timeout(_LOAD_WAIT_MS)
    btn.click(no_wait_after=True)                     # 드롭다운(페이지 이동 아님)
    log("  [수집] '엑셀 다운로드' 클릭 완료 → 드롭다운 메뉴 대기")

    try:
        item = page.get_by_text(menu).first
        item.wait_for(state="visible", timeout=10000)
    except PWTimeout:
        log(f"  [수집] ✖ '{menu}' 메뉴 10s 내 못 찾음(드롭다운 미노출?). 본문: {_body_head(page)}")
        raise
    log(f"  [수집] '{menu}' 메뉴 발견 → 클릭(다운로드 트리거)")
    item.click(no_wait_after=True)                    # 비동기 다운로드 트리거
    return _wait_new_xlsx(dl_dir, _DOWNLOAD_WAIT_S, log, events, page)


def _body_head(page) -> str:
    try:
        return page.inner_text("body")[:180].replace("\n", " ")
    except Exception as exc:
        return f"<본문읽기실패:{exc.__class__.__name__}>"
