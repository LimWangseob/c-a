"""정산 증빙 원본 전체 받기 — 쿠팡 화면 단계(D-067). 2026-10-15 니코에이블에서 실제로 받힌 방식 그대로.

각 함수 = (T, b, …) → 단계 결과 dict {"결과": 정상|실패|없음, "내용": 설명, "파일": 개수}.
T = 정산다운로드 모듈(goto·api·log·_get_bytes — 차단 검사·재시도 포함), b = 로그인된 WingBrowser.
⚠ 쿠팡 화면 인쇄(PDF)는 구매자 정보가 없는 화면만: 윙 '미리보기'(주문·구매자 목록)는 누르지 않고, 인쇄 직전 화면에
구매자 낱말이 있으면 인쇄하지 않는다. 광고센터 마케팅 동의 창은 동의·비동의를 저장하지 않고 닫기만 한다.
"""
from __future__ import annotations

import base64
import json
import random
import shutil
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import openpyxl
from playwright.sync_api import Error as PwError
from playwright.sync_api import TimeoutError as PwTimeout

from . import settlement_evidence as EV
from . import settlement_screen_view as SSV
from . import settlement_wing_api as API

W = "https://wing.coupang.com"
REFUND_URL = f"{W}/tenants/finance/wing/contentsurl/favorablefee/refund/list"
RG_PAGES = {"광고비": f"{W}/tenants/rfm-portal-2/cmg/settlement", "밀크런": f"{W}/tenants/rfm-portal-2/milkrun/settlement"}
REFUND_EXCEL = "FAVORABLE_FEE_DETAIL"               # 정산관리 엑셀 다운로드 목록의 환급 엑셀 종류(실측)
PII_WORDS = ("주문자", "구매자명", "수취인")
CFS_KINDS = API.CFS_KINDS                            # 정산 줄 없는 주 물류비 6종(매일 정산 계획과 같은 목록·D-164·D-413)
SALES_MENUS = (("기간별 판매", "기간별판매"), ("상품별 판매", "상품별판매"))
GAP = (6, 12)
NAV_RETRIES = 4                                     # 광고센터 이동 중 evaluate 다시 시도 상한(처음 포함)
_SET_VALUE = """([sel, v]) => { const e = document.querySelector(sel); if (!e) return false;
  const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set; set.call(e, v);
  e.dispatchEvent(new Event('input', {bubbles: true})); e.dispatchEvent(new Event('change', {bubbles: true})); return e.value; }"""
_SHOW_DATES = """([f, t]) => { const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
  const ins = [...document.querySelectorAll('input')].filter(e => /^\\d{4}-\\d{2}-\\d{2}$/.test(e.value));
  if (ins.length >= 2) { set.call(ins[0], f); set.call(ins[1], t); } return ins.map(e => e.value); }"""
_CLOSE_POPUP = """() => { const vis = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const boxes = [...document.querySelectorAll('[role=dialog],[class*=modal],[class*=Modal]')]
    .filter(e => { const r = e.getBoundingClientRect(); return vis(e) && r.width > 300 && r.height > 150; });
  for (const d of boxes) { const r = d.getBoundingClientRect();
    const btn = [...d.querySelectorAll('button')].filter(x => vis(x) && !(x.innerText || '').trim())
      .map(x => [x, x.getBoundingClientRect()]).filter(([x, br]) => br.top < r.top + 90 && br.left > r.left + r.width * 0.6)
      .sort((u, v) => v[1].right - u[1].right)[0];
    if (btn) { btn[0].click(); return (d.innerText || '').trim().slice(0, 30); } }
  return null; }"""
_CLOSE_TITLED = """(title) => { const t = [...document.querySelectorAll('*')].find(e => e.childElementCount === 0
    && (e.textContent || '').trim() === title && e.getBoundingClientRect().width > 0);
  if (!t) return null; let box = t;
  while (box && !(box.getBoundingClientRect().width > 500 && box.getBoundingClientRect().height > 250)) box = box.parentElement;
  if (!box) return 'no-box'; const r = box.getBoundingClientRect();
  const c = [...box.querySelectorAll('button,[role=button],svg,i,span,img')].map(x => [x, x.getBoundingClientRect()])
    .filter(([x, q]) => q.width > 4 && q.width < 60 && q.top < r.top + 90 && q.left > r.left + r.width * 0.7 && !(x.textContent || '').trim())
    .sort((u, v) => v[1].right - u[1].right)[0];
  if (!c) return 'no-x'; const el = c[0].closest('button,[role=button]') || c[0];
  el.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, view: window})); return 'closed'; }"""
_HIDE_FLOAT = """() => { for (const e of document.querySelectorAll('div,section,aside')) { const t = (e.innerText || '');
  if (t.startsWith('페이지 별점을 주세요')) e.style.display = 'none'; } }"""


def _res(result: str, note: str, n: int = 0) -> dict:
    return {"결과": result, "내용": note, "파일": n}


def _pdf(b, page, dst: Path, wide: bool = True) -> None:
    body = page.locator("body").inner_text()
    if any(w in body for w in PII_WORDS):
        raise RuntimeError(f"화면에 구매자 정보 낱말 — 인쇄 안 함: {dst.name}")
    opts = {"printBackground": True, **({"paperWidth": 17, "paperHeight": 24} if wide else {})}
    res = b.context.new_cdp_session(page).send("Page.printToPDF", opts)
    dst.write_bytes(base64.b64decode(res["data"]))


def _rows(p: Path) -> list[list]:
    ws = openpyxl.load_workbook(p, read_only=True, data_only=True).worksheets[0]
    return [list(r) for r in ws.iter_rows(values_only=True) if r and any(c not in (None, "") for c in r)]


# ── 판매분석 월별 원본 ───────────────────────────────────────────
BI_POPUP = SSV.SPECS["SV-BI-SUB"]["팝업"]           # 판매분석 화면을 덮는 BI 공지(표지 '베타 버전 출시'·'다시 보지 않기' · 닫기 '확인' · Esc 안 됨)
_OVERLAY_TEXT = """() => [...document.querySelectorAll('[class*=_overlay_],[class*=overlay]')]
  .filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; })
  .map(e => (e.className || '') + ' | ' + ((e.parentElement && e.parentElement.innerText) || '').trim().split(/\\s+/).join(' ').slice(0, 200))"""


BI_MAX = 6                                          # 한 번에 겹쳐 뜨는 BI 공지 닫기 상한(output50 실측 3종)


def _bi_boxes(page):
    box = page.locator("div")
    for t in BI_POPUP["표지"]:
        box = box.filter(has_text=t)
    return box.filter(has=page.get_by_role("button", name=BI_POPUP["닫기"], exact=True)).filter(visible=True)


def _close_bi_notice(T, page, label: str = "", noted: set | None = None) -> None:
    """BI 공지 팝업 = 표지 글자 둘 다 든 가장 안쪽 상자의 '확인'만 누름('다시 보지 않기' 안 누름 · T-198 ② · output49 22계정
    '엑셀 다운로드' 클릭을 `_overlay_1lrpb_1` 이 막음) · 보이는 공지를 모두 닫을 때까지 하나씩(T-200 ① · output50 공지 3종이 겹쳐 떠
    1개만 닫혀 4계정 계속 막힘). 처음부터 상자 없음·버튼이 1개가 아님·BI_MAX 번 뒤에도 남음 = 누르지 않고 로그 + 원인 기록(계정당 1번)만 —
    처리기 안에서 오류를 올리면 Playwright 가 클릭을 실패시키지 않고 처리기만 되풀이해 다음 호출로 오류가 번지므로(로컬 Chrome 실측
    12-04 · D-450 과 같은 방식) 올리지 않는다. 클릭은 공지에 막혀 기존 '받기 실패 3번' 으로 끝난다."""
    for k in range(BI_MAX):
        box = _bi_boxes(page)
        if not box.count():
            if k:
                return
            why = f"{list(BI_POPUP['표지'])} 에 '{BI_POPUP['닫기']}' 버튼 상자 없음"
            break
        inner = box.last                              # 문서 순서상 마지막 = 가장 안쪽 상자
        btn = inner.get_by_role("button", name=BI_POPUP["닫기"], exact=True)
        if btn.count() != 1:
            why = f"'{BI_POPUP['닫기']}' 버튼 {btn.count()}개"
            break
        head = " ".join(inner.inner_text().split())[:80]
        btn.click()
        time.sleep(1)                                 # 닫히는 동안 같은 상자를 다시 세지 않게
        T.log(f"  판매분석 공지 창 닫음({k + 1}번째 · '{BI_POPUP['닫기']}' · '다시 보지 않기' 안 누름): {head}")
    else:
        if not _bi_boxes(page).count():
            return
        why = f"{BI_MAX}번 닫아도 남음"
    noted = set() if noted is None else noted
    if ("BI", label) in noted:
        return
    noted.add(("BI", label))
    T.log(f"  ⚠ 판매분석 공지 창 {why} — 누르지 않음(화면 구조 확인 필요) · 원인 기록 {screen_note(T, page, label, '판매분석_공지')}")


def _overlay_note(page) -> str:
    """클릭을 막은 덮개 글자(원인 기록 · T-198 ②) — 못 읽으면 그 사유."""
    try:
        return "; ".join(page.evaluate(_OVERLAY_TEXT)) or "덮개 없음"
    except PwError as exc:
        return f"덮개 읽기 실패({exc.__class__.__name__})"


# ── 덮개 위 광고 권유 상자 X 닫기(D-450 · 소유자 12-04 "(나)로 진행해줘") ──────────────────────────
# output54 덮개 캡처 67개: 클릭을 막는 덮개(`_overlay_1lrpb_1`) 위에 밝게 뜬 것 = 왼쪽 위 보라색 광고 권유 상자("…를 키워보세요!")뿐 ·
# 유료 안내 말풍선(7/67)은 덮개 아래(어둡게 덮임) → 누를 대상 아님. JS 는 '덮개 위 상자'와 그 안 누를 수 있는 것을 모으기만 하고
# (click 칸을 주면 그 1개만 누름), 무엇을 누를지는 파이썬 `_promo_x` 가 정한다(가짜 화면 시험으로 판정 고정).
OVERLAY_SEL = "[class*=_overlay_]"
PROMO_NG = ("광고로 노출 늘리기", "30일 동안 무료로 확인하기", "무료", "체험", "구독", "결제", "신청", "가입")   # 이 글자가 든 것은 절대 안 누름
PROMO_X_MARK = ("×", "✕", "✖", "X", "x")
PROMO_SKIP = tuple(BI_POPUP["표지"]) + tuple(m for m, _ in SALES_MENUS)   # BI 공지(→ '확인' 닫기)·우리가 연 다운로드 메뉴 = 대상 아님
_PROMO_SCAN = """(arg) => { const W = innerWidth, H = innerHeight;
  const clean = s => (s || '').replace(/\\s+/g, ' ').trim();
  const cls = e => String((e.className && e.className.baseVal !== undefined) ? e.className.baseVal : (e.className || ''));
  const rect = e => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)]; };
  const ov = [...document.querySelectorAll('[class*=_overlay_]')].find(e => { const r = e.getBoundingClientRect();
    return r.width >= W * 0.5 && r.height >= H * 0.5; });
  if (!ov) return [];
  const onTop = e => { const r = e.getBoundingClientRect();
    const x0 = Math.max(r.left, 0), x1 = Math.min(r.right, W), y0 = Math.max(r.top, 0), y1 = Math.min(r.bottom, H);
    if (x1 - x0 < 4 || y1 - y0 < 4) return false;
    const hit = document.elementFromPoint((x0 + x1) / 2, (y0 + y1) / 2);
    return !!hit && e.contains(hit); };
  const set = [...document.querySelectorAll('div,section,aside,dialog,[role=dialog]')].filter(e => { const r = e.getBoundingClientRect();
    return e !== ov && !e.contains(ov) && r.width > 60 && r.width < 800 && r.height > 30 && r.height < 600 && onTop(e); });
  const boxes = set.filter(e => !set.includes(e.parentElement) && !set.some(o => o !== e && o.contains(e)));
  return boxes.map((box, bi) => { const seen = [];
    for (const e of box.querySelectorAll('button,a,[role=button],[aria-label],[title],[class*=close],[class*=Close]')) {
      const c = e.closest('button,a,[role=button]') || e; const r = c.getBoundingClientRect();
      if (box.contains(c) && r.width > 0 && r.height > 0 && !seen.includes(c)) seen.push(c); }
    const items = seen.map(c => ({글: clean(c.innerText), aria: c.getAttribute('aria-label') || '', title: c.getAttribute('title') || '',
      class: [c, ...c.querySelectorAll('*')].map(cls).join(' ').slice(0, 200), 버튼: c.matches('button,[role=button]'), 위치: rect(c)}));
    if (arg && arg.click && arg.click[0] === bi && seen[arg.click[1]]) {
      seen[arg.click[1]].dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, view: window})); items[arg.click[1]].눌림 = true; }
    return {글: clean(box.innerText).slice(0, 300), 위치: rect(box), 누를것: items}; }); }"""


def _promo_x(box: dict) -> list[int]:
    """상자 안 X(닫기) 후보 번호 — 금지 글자(PROMO_NG)가 든 것은 빼고, 접근성 이름·title·class 에 '닫기'/'close' · 글자가 × 표시 ·
    글자 없는 버튼(아이콘) 중 하나라도 맞으면 후보. 누르는 것은 후보가 정확히 1개일 때만(호출부)."""
    out = []
    for i, c in enumerate(box.get("누를것") or []):
        words = " ".join((c.get("글", ""), c.get("aria", ""), c.get("title", "")))
        if any(w in words for w in PROMO_NG):
            continue
        named = any(w in f"{words} {c.get('class', '')}".lower() for w in ("닫기", "close"))
        if named or c.get("글") in PROMO_X_MARK or (not c.get("글") and c.get("버튼")):
            out.append(i)
    return out


def _promo_note(T, page, label: str, boxes: list) -> str:
    """X 0개·2개 이상 = 원인 기록 보강 — 화면 맨 위로 올린 캡처 + json 에 덮개 위 상자들(전체 글자·버튼 글자·aria-label·위치)."""
    try:
        page.evaluate("() => window.scrollTo(0, 0)")
    except PwError:
        pass                                          # 못 올려도 그 화면 그대로 기록(캡처 자체는 screen_note 가 판정)
    path = screen_note(T, page, label, "판매분석_덮개위상자")
    p = Path(path)
    if p.suffix == ".json" and p.exists():
        rec = json.loads(p.read_text(encoding="utf-8"))
        rec["덮개 위 상자"] = boxes
        p.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def _close_promo(T, page, label: str, noted: set) -> None:
    """덮개가 보이면 클릭 직전에(D-450): 덮개 위 상자(BI 공지·다운로드 메뉴 빼고)가 정확히 1개 · 그 안 X 후보가 정확히 1개일 때만
    그 X 를 누름. 덮개 위 상자 없음 = 막는 상자 아님(그대로 진행). 그 밖 = 누르지 않고 로그 + 원인 기록(계정당 1번)만 —
    처리기 안에서 오류를 올리면 Playwright 가 클릭을 실패시키지 않고 처리기만 되풀이해 다음 호출로 오류가 번지므로(로컬 실측
    12-04) 올리지 않는다. 클릭은 덮개에 막혀 기존 '받기 실패 3번' 으로 끝난다."""
    scan = page.evaluate(_PROMO_SCAN, {}) or []
    idx = [i for i, x in enumerate(scan) if not any(s in x.get("글", "") for s in PROMO_SKIP)]   # JS 번호(거르기 전) 유지
    boxes = [scan[i] for i in idx]
    if not boxes:
        return
    xs = [_promo_x(x) for x in boxes]
    if len(boxes) == 1 and len(xs[0]) == 1:
        want = boxes[0]["누를것"][xs[0][0]]
        got = page.evaluate(_PROMO_SCAN, {"click": [idx[0], xs[0][0]]}) or []
        hit = [c for x in got for c in x.get("누를것", []) if c.get("눌림")]
        if len(hit) == 1 and all(hit[0].get(k) == want.get(k) for k in ("글", "aria", "title", "class")):
            T.log(f"  판매분석 덮개 위 상자 X 누름(D-450 · {want} · '광고로 노출 늘리기'·무료체험 안 누름): {boxes[0]['글'][:60]}")
            time.sleep(1)
            return
        why = f"X 누르는 사이 화면 바뀜(눌림 {hit})"
    else:
        why = f"덮개 위 상자 {len(boxes)}개 · X 후보 {[len(x) for x in xs]}개"
    if label in noted:
        return
    noted.add(label)
    T.log(f"  ⚠ 판매분석 {why} — 누르지 않음(D-450) · 원인 기록 {_promo_note(T, page, label, boxes)}")


def _sales_one(T, b, ws: date, we: date, menu: str, tag: str, out: Path, noted: set | None = None) -> Path:
    from . import collector_report as CR
    last = None
    page = b.page
    noted = set() if noted is None else noted
    notice = page.get_by_text(BI_POPUP["표지"][0])
    page.add_locator_handler(notice, lambda *_: _close_bi_notice(T, page, out.parent.name, noted))   # 공지가 보이면 클릭 직전에 닫음(collector 는 안 고침 D-233)
    cover = page.locator(OVERLAY_SEL)                 # 덮개가 보이면 클릭 직전에 그 위 광고 권유 상자 X(D-450) · 막지 않는 덮개는 그대로 진행
    page.add_locator_handler(cover, lambda *_: _close_promo(T, page, out.parent.name, noted), no_wait_after=True)
    try:
        for attempt in range(1, 4):                   # 메뉴 미노출·다운로드 지연 = 화면 다시 열어 최대 3번(실측)
            try:
                got = CR.download_report(page, ws.isoformat(), we.isoformat(), out_dir=out / "_받는중", log=T.log, menu=menu)
                dst = out / f"쿠팡_판매분석_{tag}_{ws:%Y%m%d}-{we:%Y%m%d}.xlsx"
                shutil.copyfile(got, dst)
                shutil.rmtree(got.parent, ignore_errors=True)
                return dst
            except Exception as exc:                  # 그 창만 다시(3번 다 실패하면 올림 — 호출부가 실패 기록)
                last = exc
                why = f" · 덮개: {_overlay_note(page)}" if "intercepts pointer events" in str(exc) else ""
                if attempt == 3:                      # 세 번 다 실패 = 화면 캡처(덮개 T-200 ① · 메뉴를 눌러도 내려받기 시작 안 함 D-468)
                    why += f" · 원인 기록 {screen_note(T, page, out.parent.name, '판매분석_덮개' if why else '판매분석_받기실패')}"
                T.log(f"  ⚠ 판매분석 {ws}~{we} {menu} 받기 실패({attempt}/3) — {exc.__class__.__name__}{why}")
                time.sleep(random.uniform(*GAP))
    finally:
        page.remove_locator_handler(notice)
        page.remove_locator_handler(cover)
    raise RuntimeError(f"판매분석 {ws}~{we} {menu} 3번 실패: {last}")


def sales_originals(T, b, start: date, end: date, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    bad, n, noted = [], 0, set()                   # noted = 덮개 위 상자 원인 기록 계정당 1번(D-450)
    for _, ws, we in EV.month_windows(start, end):
        daily = _sales_one(T, b, ws, we, *SALES_MENUS[0], out, noted)
        time.sleep(random.uniform(*GAP))
        items = _sales_one(T, b, ws, we, *SALES_MENUS[1], out, noted)
        n += 2
        dr, ir = _rows(daily), _rows(items)
        if len(dr) == 1 and len(ir) == 1:              # 두 파일 모두 머리글뿐 = 그 달 활동 없음
            continue
        ok_d, note_d, q, m = EV.check_daily(dr, ws, we)
        ok_i, note_i = EV.check_items(ir, q, m)
        if not (ok_d and ok_i):
            bad.append(f"{ws:%Y-%m} {note_d} / {note_i}")
        time.sleep(random.uniform(*GAP))
    shutil.rmtree(out / "_받는중", ignore_errors=True)
    return _res(EV.FAIL if bad else EV.OK, "; ".join(bad) or f"{n}개·누락 검사 통과", n)


# ── 우대수수료 환급 엑셀(요청 → 정산관리 엑셀 다운로드 목록) ─────────────────
def _refund_request_month(p, ws: date, we: date) -> bool:
    p.evaluate(_SET_VALUE, ["input[name=from]", ws.isoformat()])
    p.evaluate(_SET_VALUE, ["input[name=to]", we.isoformat()])
    p.get_by_role("button", name="검색").first.click()
    time.sleep(6)
    if p.locator("text=조회된 정보가 없습니다").count():
        return False
    p.get_by_text("엑셀 다운로드", exact=True).first.click()
    time.sleep(2)
    p.locator(".modal.in").last.locator("button", has_text="확인").first.click(timeout=10000)
    time.sleep(3)
    for k in range(p.locator(".modal.in").count()):   # '목록으로 이동?' 창 = 취소(이동 안 함)
        m = p.locator(".modal.in").nth(k)
        if m.is_visible():
            m.locator("button", has_text="취소").first.click(timeout=10000)
    return True


def refund_last_day(end: date) -> date:
    """환급 요청 마지막 날 = end 전날까지 끝난 달의 말일 — 진행 중 달(이번 달)은 요청해도 엑셀 목록에 안 생김(T-200 ⑥ · output50
    7계정 받은 파일 = 1~10월뿐 · 빠진 1건 = 11월 · 매 회차 20분 다 기다림)."""
    last = end - timedelta(days=1)
    return last if (last + timedelta(days=1)).day == 1 else date(last.year, last.month, 1) - timedelta(days=1)


def refund_request(T, b, label: str, start: date, end: date) -> dict:
    """조회 기간 한 달 제한(실측) → 지급일 기준 끝난 달마다 엑셀 요청. 생성이 10분 넘게 걸려(실측) 받기는 다른 단계 뒤(refund_fetch)."""
    p, t0, asked = b.page, datetime.now() - timedelta(minutes=1), 0
    T.goto(b, REFUND_URL, label)
    time.sleep(4)
    p.check("input[name=dateType][value=TRANSFER]")
    for _, ws, we in EV.month_windows(start, refund_last_day(end)):
        asked += _refund_request_month(p, ws, we)
        time.sleep(random.uniform(*GAP))
    res = _res(EV.OK if asked else EV.NONE, f"요청 {asked}개월" if asked else "환급 내역 없음(전 기간 '조회된 정보가 없습니다')")
    return {**res, "요청": asked, "t0": t0.isoformat()}


def refund_fetch(T, b, label: str, req: dict, out: Path, wait_min: int = 20) -> dict:
    """정산관리 엑셀 다운로드 목록에서 이번에 요청한 환급 엑셀이 모두 FINISHED 가 되면 받기(그 전에 받으면 400 — 실측)."""
    if not req.get("요청"):
        return _res(EV.NONE, req.get("내용", "요청 없음"))
    out.mkdir(parents=True, exist_ok=True)
    t0, asked = datetime.fromisoformat(req["t0"]), req["요청"]
    T.goto(b, API.WING_URL, label)
    mine: list = []
    for k in range(wait_min):
        mine = [it for it in T.api(b, label, "GET", API.WING_LIST)
                if it.get("excelType") == REFUND_EXCEL and datetime.fromisoformat(it["startedAt"]) >= t0]
        if len(mine) >= asked and all(it.get("status") == "FINISHED" for it in mine):
            break
        time.sleep(60)
    got = 0
    for it in mine:
        if it.get("status") == "FINISHED":
            (out / EV.refund_file_name(it.get("jsonItems"), it["startedAt"])).write_bytes(T._get_bytes(b, it["downloadUrl"]))
            got += 1
    left = refund_unfinished(mine, asked)
    if left:                                         # 원인 기록(T-198 ⑥ · 7계정 매번 20분 다 기다림 · 왜 안 끝나는지 미확인)
        T.log(f"  ⚠ 우대수수료 환급 안 끝난 줄 {wait_min}분 뒤: {left}")
    return _res(EV.OK if got >= asked else EV.FAIL, f"요청 {asked}개월 · 받음 {got}개" + (f" · 안 끝남: {left}" if left else ""), got)


def refund_unfinished(mine: list, asked: int) -> str:
    """끝나지 않은 환급 엑셀 줄 = '상태·요청 시각·조건' 목록 · 목록에 아직 안 보이는 요청 수 · 다 끝났으면 ''."""
    out = [f"{it.get('status')}·{it.get('startedAt')}·{str(it.get('jsonItems') or '')[:80]}" for it in mine if it.get("status") != "FINISHED"]
    if len(mine) < asked:
        out.append(f"목록에 없음 {asked - len(mine)}건")
    return " / ".join(out)


# ── 윙 정산현황 지급 명세(금액 클릭 → 매출 상세내역) PDF ─────────────────
def wing_statements(T, b, label: str, start: date, end: date, out: Path) -> dict:
    """기간 칸 = 쿠팡 달력 부품(입력 안 됨·실측) → 화면이 보내는 조회 요청의 날짜만 달마다 바꾸고(조회 전용)
    기간 칸 표시도 같은 날짜로 맞춘 뒤 지급 줄을 모두 펼쳐 인쇄."""
    out.mkdir(parents=True, exist_ok=True)
    want: dict = {}

    def route(rt):
        body = json.loads(rt.request.post_data or "{}")
        body.update(want)
        rt.continue_(post_data=json.dumps(body))
    p, n_pay, n_pdf = b.page, 0, 0
    p.route("**/msf/wing/api/payment-report/list", route)
    try:
        T.goto(b, API.WING_URL, label)
        p.locator("button:visible", has_text="검색").first.wait_for(timeout=30000)
        for ym, ws, we in EV.month_windows(start, end):
            want.update({"searchDateType": "PAY_DATE", "fromDate": ws.isoformat(), "toDate": we.isoformat()})
            p.evaluate(_SHOW_DATES, [ws.isoformat(), we.isoformat()])
            p.get_by_role("button", name="검색").first.click()
            time.sleep(6)
            links = p.locator("table tbody tr td a.external-link")
            if not links.count():
                continue
            for k in range(links.count()):
                links.nth(k).click()
                time.sleep(2.5)
            p.evaluate(_HIDE_FLOAT)
            _pdf(b, p, out / f"쿠팡_윙_정산현황_지급명세_지급일_{ws:%Y%m%d}-{we:%Y%m%d}_{links.count()}건.pdf")
            n_pay += links.count()
            n_pdf += 1
            time.sleep(random.uniform(*GAP))
    finally:
        p.unroute("**/msf/wing/api/payment-report/list")
    return _res(EV.OK if n_pdf else EV.NONE, f"지급 {n_pay}건 · PDF {n_pdf}개", n_pdf)


# ── 로켓그로스 월렛·광고비·밀크런 ─────────────────────────────────
def _close_rg_notice(p) -> None:
    p.keyboard.press("Escape")
    time.sleep(1)
    for _ in range(4):                               # 일반 안내 창(오른쪽 위 X)
        if not p.evaluate(_CLOSE_POPUP):
            break
        time.sleep(1)
    modal = p.locator("div.wing-web-component[data-wuic-props*='name:modal']")
    for k in range(modal.count()):
        if modal.nth(k).is_visible():
            btn = modal.nth(k).locator("button", has_text="닫기")
            if btn.count():
                btn.first.click(timeout=5000)
                time.sleep(1)


def _wallet_page_button(box, k: int):
    """내역 창 안의 보이는 쪽 번호 k — 없으면 오류(창 밖·숨은 같은 글자를 누르지 않음)."""
    loc = box.locator(f"xpath=.//*[self::button or self::a or self::li or self::span][normalize-space(text())='{k}']").filter(visible=True)
    if not loc.count():
        raise RuntimeError(f"로켓그로스 월렛 내역 창 안에 보이는 {k}쪽 번호 없음 — 화면 구조 확인 필요")
    return loc.first


def wallet(T, b, label: str, out: Path) -> dict:
    """가상계좌 내역보기(엑셀 없음) → 기간 '전체' → 쪽마다 인쇄."""
    out.mkdir(parents=True, exist_ok=True)
    p = b.page
    T.goto(b, API.RG_URL, label)
    time.sleep(6)
    _close_rg_notice(p)
    if not p.get_by_text("내역보기", exact=True).count():
        return _res(EV.NONE, "로켓그로스 월렛 없음(내역보기 버튼 없음)")
    for attempt in range(3):                         # 안내 창이 버튼을 가리면 닫고 다시(실측 1/3회)
        try:
            p.get_by_text("내역보기", exact=True).first.click(timeout=10000)
            break
        except Exception:
            if attempt == 2:
                raise
            _close_rg_notice(p)
    time.sleep(5)
    sel = p.locator("select").filter(has=p.locator("option", has_text="개월")).first
    opts = sel.locator("option").all_inner_texts()
    sel.select_option(label="전체" if "전체" in opts else opts[-1])
    time.sleep(4)
    box = p.locator("[class*=modal]")                # 쪽 번호 = 내역 창 안만(세기·누르기 같은 범위 · T-198 ③ · output49 10계정
    pages = [t for t in box.locator("button, a, li").all_inner_texts() if t.strip().isdigit()]   # 화면 전체에서 찾아 머리줄 알림 수 '3'·숨은 '2' 를 누름)
    n = max([int(x) for x in pages] or [1])
    for k in range(1, n + 1):
        if k > 1:
            _wallet_page_button(box, k).click()
            time.sleep(3)
        _pdf(b, p, out / f"쿠팡_로켓그로스_가상계좌거래내역_전체_{k}쪽_인쇄{date.today():%Y%m%d}.pdf", wide=False)
    return _res(EV.OK, f"{n}쪽", n)


def rg_ad_milkrun(T, b, label: str, start: date, end: date, out: Path) -> dict:
    """로켓그로스 광고비 내역·밀크런 내역 — 달마다 조회 → 화면 인쇄(엑셀 버튼은 파일이 안 내려옴·실측)."""
    out.mkdir(parents=True, exist_ok=True)
    p, n = b.page, 0
    for kind, url in RG_PAGES.items():
        T.goto(b, url, label)
        time.sleep(4)
        for ym, _, _ in EV.month_windows(start, end):
            p.select_option("select[name=searchYear]", ym[:4])
            p.select_option("select[name=searchMonth]", str(int(ym[4:])))
            p.get_by_role("button", name="검색").first.click()
            time.sleep(5)
            if p.locator("text=/검색\\s?결과가 없습니다/").count() >= 2:   # 요약·상세 둘 다 비면 그 달 없음
                continue
            _pdf(b, p, out / f"쿠팡_로켓그로스_{kind}내역_{ym}_화면인쇄.pdf")
            n += 1
            time.sleep(random.uniform(*GAP))
    return _res(EV.OK if n else EV.NONE, f"PDF {n}개", n)


# ── 광고센터 월별 광고비 정산내역 보고서 ─────────────────────────────
def _eval_settled(T, q, js: str, arg=None):
    """화면 이동 중 evaluate = 'Execution context was destroyed' — 이동이 끝나길 기다렸다 다시(NAV_RETRIES 번까지).
    다른 오류는 바로 올림."""
    for i in range(NAV_RETRIES):
        try:
            return q.evaluate(js, arg)
        except PwError as exc:
            if "Execution context was destroyed" not in str(exc) or i == NAV_RETRIES - 1:
                raise
            T.log(f"  광고센터 화면 이동 중 — 기다렸다 다시({i + 1}/{NAV_RETRIES - 1}) {q.url}")
            q.wait_for_load_state("domcontentloaded")
            time.sleep(3)


UNPAID = ("광고비 미납 안내", "확인")                # 광고센터 미납 안내 창(제목 · 버튼 '확인'만 · output50 ski1121 캡처) — 안내만 닫음


def _close_unpaid(T, q) -> None:
    """'광고비 미납 안내' 창이 보이면 그 창의 '확인'만 누름(입금·이동 버튼 없음 · T-200 ④ · output50 ski1121 '광고보고서' 클릭을 가림).
    못 닫으면 누르지 않고 창 글자 앞부분을 로그에(뒤 단계가 원래대로 실패 · 계좌 줄이 나오기 전까지만)."""
    title = q.get_by_text(UNPAID[0], exact=True)
    if not (title.count() and title.first.is_visible()):
        return
    box = q.locator("div").filter(has_text=UNPAID[0]).filter(has=q.get_by_role("button", name=UNPAID[1], exact=True))
    inner = box.last if box.count() else None
    btn = inner.get_by_role("button", name=UNPAID[1], exact=True) if inner is not None else None
    if btn is None or btn.count() != 1:
        head = " ".join(inner.inner_text().split()).split("입금 계좌")[0][:60] if inner is not None else "창 상자 없음"
        T.log(f"  ⚠ 광고센터 '{UNPAID[0]}' 창을 못 닫음('{UNPAID[1]}' 버튼 {0 if btn is None else btn.count()}개 · 누르지 않음): {head}")
        return
    btn.click()
    time.sleep(1.5)
    T.log(f"  광고센터 '{UNPAID[0]}' 창 닫음('{UNPAID[1]}' · 안내만)")


def open_adcenter(T, b, label: str):
    """윙 메뉴 '광고센터' → 새 창(광고센터 로그인 유지) · 안내·동의 창은 닫기만. 반환 = 광고센터 페이지."""
    T.goto(b, API.WING_URL, label)
    with b.context.expect_page(timeout=20000) as np:
        b.page.locator("a", has_text="광고센터").first.click()
    q = np.value
    q.wait_for_load_state("domcontentloaded")
    try:                                             # 새 창 = relay/wing/home → marketing/dashboard 로 한 번 더 이동(실측)
        q.wait_for_url(lambda u: "/relay/" not in u, timeout=30000)
        q.wait_for_load_state("domcontentloaded")
    except PwTimeout:
        T.log(f"  광고센터 이동 대기 30초 넘음({q.url}) — 그대로 진행")
    time.sleep(8)
    for _ in range(6):                               # 안내·동의 창 = 오른쪽 위 글자 없는 닫기(X)만(동의·이동 버튼 안 누름)
        closed = _eval_settled(T, q, _CLOSE_POPUP)
        if not closed:
            break
        T.log(f"  광고센터 안내 창 닫음: {closed}")
        time.sleep(1.5)
    _close_unpaid(T, q)
    title = q.get_by_text("마케팅 활용 및 광고 수신", exact=True)   # 창 제목(배너 문장 안의 같은 말은 제외 — 실측 오인)
    if title.count() and title.first.is_visible():
        T.log(f"  광고센터 동의 창 닫기: {_eval_settled(T, q, _CLOSE_TITLED, '마케팅 활용 및 광고 수신')}")
        time.sleep(1.5)
    if title.count() and title.first.is_visible():
        raise RuntimeError("광고센터 마케팅 동의 창이 닫히지 않음 — 동의는 누르지 않고 중단")
    return q


_MENU_TEXTS = """() => [...document.querySelectorAll('a,button,[role=menuitem],[role=tab],li,nav span')]
  .filter(e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; })
  .map(e => (e.innerText || '').trim()).filter(t => t && t.length <= 30)"""


def screen_note(T, page, label: str, tag: str) -> str:
    """원인 기록(T-198 ④ · 동작은 안 바꿈) — 주소·보이는 메뉴 글자(30자 이하 · 앞 80개)·화면 캡처를 `정산/로그/증빙_원인기록/` 에.
    반환 = 기록 파일 경로 · 기록 실패 = 그 사유(원래 오류는 호출부가 그대로 올림)."""
    try:
        d = Path(T.BASE) / "로그" / "증빙_원인기록"
        d.mkdir(parents=True, exist_ok=True)
        base = d / f"{tag}_{label.rsplit('-', 1)[-1]}_{datetime.now():%y%m%d_%H%M%S}"
        texts = list(dict.fromkeys(page.evaluate(_MENU_TEXTS)))[:80]
        base.with_suffix(".json").write_text(json.dumps({"주소": page.url, "보이는 글자": texts}, ensure_ascii=False, indent=1),
                                             encoding="utf-8")
        page.screenshot(path=str(base.with_suffix(".png")))
        return str(base.with_suffix(".json"))
    except (PwError, OSError) as exc:
        return f"원인 기록 실패({exc.__class__.__name__}: {str(exc)[:80]})"


AD_NONE = {"/on-boarding/": "신규 광고주 안내 화면",       # 광고를 한 번도 안 한 계정(광고보고서 메뉴 없음 · output50 11계정)
           "/user/login-failure": "메뉴 클릭 뒤 로그인 실패 화면"}   # 메뉴 클릭(자동 로그인)으로 못 들어감 = 광고 안 함(D-442 · 소유자 11-30 · D-440)


def ad_none_reason(url: str) -> str:
    """메뉴로 연 광고센터 주소가 '광고 안 함' 화면이면 그 이름 · 아니면 ''. '다시 로그인 하기'는 누르지 않음(D-440)."""
    return next((v for k, v in AD_NONE.items() if k in url), "")


def _open_adcenter(T, b, label: str):
    """(광고센터 월별 보고서 화면, '') · 광고 안 함 화면 = (그 창, 근거 문구)(T-200 ② · D-440)."""
    q = open_adcenter(T, b, label)
    why = ad_none_reason(q.url)
    if why:
        return q, f"광고 안 함 — {why}({q.url}) · 근거 {screen_note(T, q, label, '광고센터_광고안함')}"
    try:
        q.get_by_text("광고보고서", exact=True).first.click(timeout=30000)
    except PwTimeout as exc:                         # 13계정 늘 '광고보고서' 글자 없음(output49) — 화면 모양 미확인 → 다음 실행에서 원인 기록
        raise RuntimeError(f"광고센터 '광고보고서' 글자 없음({q.url}) — 원인 기록 {screen_note(T, q, label, '광고센터_광고보고서없음')}") from exc
    time.sleep(6)
    q.get_by_text("광고비 정산 보고서", exact=True).first.click()
    time.sleep(2)
    q.get_by_text("월별 광고비 정산내역 보고서").first.click()
    time.sleep(4)
    return q, ""


AD_MONTH = "text=/\\d{4}년 \\d{2}월/ >> visible=true"   # 보이는 월 칸만 — 12-02 부터 첫 글자가 숨은 요소(aria-live)라 30초 헛기다림(D-468)
AD_MONTH_WAIT = 30000                                  # 월 칸이 보일 때까지(밀리초)


def _pick_month(T, q, label: str, ym: str) -> bool:
    """월별 보고서의 월 칸을 열어 그 달을 고름. 선택지 없음 = False · 보이는 월 칸이 없음 = 화면 기록을 남기고 실패."""
    try:
        q.locator(AD_MONTH).first.click(timeout=AD_MONTH_WAIT)
    except PwTimeout as exc:
        raise RuntimeError(f"광고센터 월 칸을 못 누름({q.url}) — 원인 기록 {screen_note(T, q, label, '광고센터_월칸')}") from exc
    time.sleep(1.5)
    opt = q.locator(f"text=/^\\s*{ym[:4]}년 {ym[4:]}월\\s*$/ >> visible=true")
    if not opt.count():
        q.keyboard.press("Escape")
        return False
    opt.last.click()
    time.sleep(1)
    return True


def adcenter_monthly(T, b, label: str, start: date, end: date, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    (q, none), n, skipped = _open_adcenter(T, b, label), 0, []
    if none:                                         # 광고 안 함 = 받을 보고서 없음(완료 · 근거 = 주소·캡처)
        q.close()
        return _res(EV.NONE, none)
    try:
        for ym, _, _ in EV.month_windows(start, end):
            if not _pick_month(T, q, label, ym):      # 이번 달은 아직 선택지 없음(지난달까지)
                skipped.append(ym)
                continue
            q.get_by_role("button", name="보고서 만들기").first.click()
            time.sleep(10)
            _pdf(b, q, out / f"쿠팡광고센터_월별광고비정산내역보고서_{ym}_화면인쇄.pdf")
            n += 1
            time.sleep(random.uniform(*GAP))
    finally:
        q.close()
    return _res(EV.OK if n else EV.NONE, f"PDF {n}개" + (f" · 선택지 없음 {skipped}" if skipped else ""), n)


# ── 정산 줄 없는 주의 비용 리포트(묶음 키로 요청) ─────────────────────────
def _rg_reports(T, b, label: str, start: date, end: date) -> list:
    T.goto(b, API.RG_URL, label)
    out: list = []
    for ws, we in API.month_windows(start, end):
        out += T.api(b, label, "POST", API.RG_EVENTS, API.rg_events_body(ws, we)).get("settlementStatusReports") or []
        time.sleep(random.uniform(3, 8))
    return out


def missing_week_costs(T, b, label: str, start: date, end: date, out: Path) -> dict:
    keys = EV.missing_cost_weeks(_rg_reports(T, b, label, start, end))
    if not keys:
        return _res(EV.NONE, "정산 줄 없는 주의 물류비 없음")
    t0, asked = datetime.now() - timedelta(minutes=1), {}
    for key in keys:
        for kind in CFS_KINDS:
            body = {"sellerReportType": API._RG_REPORT[kind], "requestTime": str(int(time.time() * 1000)),
                    "settlementGroupKeys": [key], "locale": "ko"}
            asked[API.rg_request_id(T.api(b, label, "POST", API.RG_REQUEST, body))] = (key, kind)
            time.sleep(random.uniform(*T.GAP_SEC))
    time.sleep(90)
    got = 0
    for it in T.api(b, label, "POST", API.RG_LIST, API.rg_list_body(t0, datetime.now())):
        if it.get("requestId") not in asked or it.get("downloadStatus") != "COMPLETED":
            continue
        key, kind = asked[it["requestId"]]
        url = T.api(b, label, "POST", API.RG_GET, {"requestTime": it["requestTime"], "locale": "ko"}).get("url")
        s, e = key.split("-", 1)[1][:10].replace("-", ""), key.split("-", 1)[1][11:].replace("-", "")
        dst = out / f"{label}_정산줄없음_로켓그로스_주정산_{kind.replace('/', '-').replace(' ', '-')}_{s}-{e}.xlsx"
        dst.write_bytes(T._get_bytes(b, url))
        got += 1
    return _res(EV.OK if got == len(asked) else EV.FAIL, f"주 {keys} · 요청 {len(asked)} · 받음 {got}", got)
