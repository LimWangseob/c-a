"""판매분석 상품별 리포트 자동 다운로드 + 파싱 (Q1).

로그인된 실제 Chrome(browser.WingBrowser 또는 CDP 연결 page)에서 판매분석을 열고
'엑셀 다운로드 > 상품별 판매'를 눌러 리포트를 받는다.
날짜는 URL 파라미터: ?start_date=YYYY-MM-DD&end_date=YYYY-MM-DD.
다운로드는 비동기(서버 생성→폴링) blob 방식이라 Playwright download 이벤트로 안 잡힌다.
→ CDP로 다운로드 폴더를 지정하고 폴더에 새 xlsx 가 생기는지 감시한다.
page 는 **실제 로그인 세션의 페이지**여야 한다(쿠키 주입 세션은 데이터 API 가 막혀 UI 미로드).

**진단 로그**: 모든 단계에 log 를 남겨, 실패 시 어디서 막혔는지(XHR 미수신/버튼 미발견/다운로드 미생성/
다른 폴더로 저장 등) 원인 파악이 되게 한다. log 는 호출부(pipeline)가 UI 로그로 넘긴다.
"""
from __future__ import annotations

import json
import re
import shutil
from datetime import date, datetime

from . import config
from .input_list import Option, Product
from .report import OptionMetric, parse_by_option
from .collector_model import sale_status_by_vid  # noqa: F401
from .collector_model import (
    InventoryFetchError, SalesFetchError, VendorInventoryFetchError, VendorInventoryListing,
    VendorInventoryOption, _display_title, _option_label, _unique_labels, _uniquify_labels, kind_of,
    sale_status_of)
from . import collector_report as CR

# ── 데이터 API 직접 조회(사람 클릭 없이) ──────────────────────────
# 판매분석 화면이 표를 채울 때 쓰는 그 API(vi-detail-search)를 **같은 로그인 세션에서 same-origin
# fetch**로 직접 호출한다(자동완성 kw_suggest 와 동일한 정식 방식 — 위장로그인 아님). 실측 확정(2026-09-07):
#   POST /tenants/rfm-ss/api/business-insight/vi-detail-search
#   body {startDate,endDate,registrationTypes:["NORMAL","RFM"],pageNumber,pageSize,sortBy,sortOrder,includeSoldVICount}
#   응답 {vendorItems:[{vendorItemDetails{vendorItemId,productName,itemName,itemId},
#         businessInsightsMetricsResponse{totalPageViews,totalUnitsSold,totalUniqueVisitor,…}}], paginationDetails}
# 헤더: axios withCredentials 라 XSRF-TOKEN 쿠키를 x-xsrf-token 으로 되보내야 한다(쿠키에서 읽어 넣음).
_SALES_API = "https://wing.coupang.com/tenants/rfm-ss/api/business-insight/vi-detail-search"
# 로켓그로스 재고현황(판매가능 재고수량) — 재고관리 페이지가 부르는 데이터 API(라이브 캡처 확정).
_INVENTORY_API = "https://wing.coupang.com/tenants/rfm-inventory/inventory-health-dashboard/search"
# 상품조회/수정(전 상품·전 옵션 나열) — vid 출처. '상품조회/수정' 화면이 부르는 데이터 API(라이브 캡처 확정 2026-09-20).
#   POST /tenants/seller-web/v2/vendor-inventory/search
#   응답 봉투 {success, data:{productList:[…], pagination:{page,countPerPage,totalCount,totalPages}}, message}
#   리스팅=productName·vendorInventoryId·registrationType·productStatus·status·vendorInventoryItems[]
#   옵션=vendorItemId(=vid)·itemName·registrationType·valid·status·salePrice·vendorInventoryItemId
# vi-detail-search 는 **당일 판매활동 상품만** 잡히지만 이 API 는 판매 유무 무관 전 상품을 준다 → vid 출처.
_VENDOR_INVENTORY_API = "https://wing.coupang.com/tenants/seller-web/v2/vendor-inventory/search"
_PAGE_SIZE = 20            # 실측 정상값(캡처와 동일). 크게(200) 주면 서버가 400 → 검증된 20 유지, 페이지네이션으로 커버
_INV_PAGE_SIZE = 100       # 재고 search 1차 페이지 크기(검증된 안전값). pageNumber 무시(안 넘어감) 시 아래 큰 pageSize 로 전량 재요청
_INV_PAGE_MAX = 2000       # 페이지 미진행 시 전량 1회 재요청할 최대 pageSize(주석: 재고 search 는 큰 pageSize 허용·실제개수로 축소)

# axios withCredentials 라 XSRF-TOKEN 쿠키를 x-xsrf-token 으로 되보내야 한다(쿠키에서 읽어 넣음).
_POST_JSON_JS = """
async (payload) => {
  const m = document.cookie.match(/(?:^|;\\s*)XSRF-TOKEN=([^;]+)/);
  const token = m ? decodeURIComponent(m[1]) : '';
  const r = await fetch('%s', {
    method: 'POST', credentials: 'include',
    headers: {'content-type': 'application/json',
              'accept': 'application/json, text/plain, */*',
              'x-xsrf-token': token},
    body: JSON.stringify(payload),
  });
  return {status: r.status, body: await r.text(), hasToken: !!token};
}
"""
_FETCH_JS = _POST_JSON_JS % _SALES_API
_INV_FETCH_JS = _POST_JSON_JS % _INVENTORY_API
_VI_FETCH_JS = _POST_JSON_JS % _VENDOR_INVENTORY_API

# GET(url 인자) — 노출상품ID(productId) 조회용. url 마다 vendorInventoryId 가 달라 URL 을 payload 로 받는다.
_GET_JSON_JS = """
async (url) => {
  const m = document.cookie.match(/(?:^|;\\s*)XSRF-TOKEN=([^;]+)/);
  const token = m ? decodeURIComponent(m[1]) : '';
  const r = await fetch(url, {
    method: 'GET', credentials: 'include',
    headers: {'accept': 'application/json, text/plain, */*', 'x-xsrf-token': token},
  });
  return {status: r.status, body: await r.text(), hasToken: !!token};
}
"""
# 노출상품ID(공개 productId) 소스 — 상품조회/재고/판매분석 어디서도 못 얻는 순수 판매자배송·무판매 상품까지
# 전 옵션 productId 제공(라이브 실측 2026-09-28). 경로 {vinv}=등록상품ID(vendorInventoryId, 상품조회로 확보).
_VI_ITEMS_URL = ("https://wing.coupang.com/tenants/seller-web/v2/vendor-inventory/"
                 "vendor-inventory-items-with-vendorItems/{vinv}"
                 "?hasProgressiveDiscountRule=true&queryNonVariationJustificationProof=true&queryMpnProof=true")

_VI_PAGE_SIZE = 50         # 상품조회 countPerPage(캡처와 동일값). page 1→totalPages 반복.
# 전량 수집 핵심 파라미터(캡처 확정): exposureStatus="ALL"(아이템위너 누락 방지)·salesMethod="ALL"·
# productStatus=["ALL"]·displayDeletedProduct=false. sortMethod 는 결과 순서만 바꾼다.
_VI_SEARCH_BASE = {
    "searchKeywordType": "ALL", "searchKeywords": "", "salesMethod": "ALL",
    "productStatus": ["ALL"], "exposureStatus": "ALL", "exposureStatuses": [],
    "displayDeletedProduct": False, "displayCategoryCodes": [],
    "saleEndDateSearchType": "ALL", "shippingFeeSearchType": "ALL", "shippingMethod": "ALL",
    "stockSearchType": "ALL", "bundledShippingSearchType": "ALL", "upBundleSearchOption": "ALL",
    "qualityEnhanceTypes": [], "coupangAttributeOptimized": False,
    "listingStartTime": None, "listingEndTime": None,
    "sortMethod": "SORT_BY_ITEM_LEVEL_UNIT_SOLD", "locale": "ko_KR",
    "countPerPage": _VI_PAGE_SIZE,
}


# ── 응답 원문 보관(가공 없음·분석용, 소유자 2026-09-24) ───────────────────────────
# 3개 데이터 API(상품조회·재고·판매분석)의 **순수 응답 바디**를 계정 단위로 모아 pipeline 이 gzip 사이드카로
# 저장한다. 재수집·재빌드 없이 다양한 오프라인 분석(중복 판별·필드 탐색 등)을 하기 위함. 파싱값이 아니라 원문 그대로.
_RAW: dict[str, list[str]] = {}


def reset_raw() -> None:
    """계정 수집 시작 시 원본 버퍼 초기화(계정별 파일 분리)."""
    _RAW.clear()


def raw_dumps() -> dict[str, list[str]]:
    """모은 원본 응답 바디 {api: [body,…]} — 가공 없는 그대로(api=vendor_inventory|inventory|sales)."""
    return {k: list(v) for k, v in _RAW.items()}


def _raw_add(api: str, body) -> None:
    """한 API 응답 바디(원문)를 버퍼에 추가(설정 켜졌을 때만). 비200 바디도 그대로 보관(분석용)."""
    if config.SAVE_RAW_RESPONSES and body:
        _RAW.setdefault(api, []).append(body if isinstance(body, str) else str(body))


def _num(value) -> int:
    """지표 정수화(응답은 3.0 같은 실수). None/빈값은 0."""
    if value in (None, ""):
        return 0
    return int(round(float(value)))


def _parse_vendor_items(items: list[dict]) -> dict[str, OptionMetric]:
    """vi-detail-search 의 vendorItems → {옵션ID(vendorItemId): OptionMetric}.

    노출건수=totalPageViews · 판매건수=totalUnitsSold · 방문자건수=totalUniqueVisitor
    (라이브 실측 대조로 확정 — 2026-09-07 gbseller808). 옵션ID 없는 항목은 건너뛴다.
    """
    out: dict[str, OptionMetric] = {}
    for vi in items:
        d = vi.get("vendorItemDetails") or {}
        m = vi.get("businessInsightsMetricsResponse") or {}
        oid = str(d.get("vendorItemId") or "").strip()
        if not oid:
            continue
        out[oid] = OptionMetric(
            option_id=oid,
            product_name=str(d.get("productName") or "").strip(),
            option_name=str(d.get("itemName") or "").strip(),
            item_id=str(d.get("itemId") or "").strip(),
            views=_num(m.get("totalPageViews")),
            sales=_num(m.get("totalUnitsSold")),
            visitors=_num(m.get("totalUniqueVisitor")),
            registration_type=str(d.get("registrationType") or "").strip(),
            product_id=str(d.get("productId") or "").strip(),   # 노출상품ID(항목2 하이퍼링크)
            gmv=_num(m.get("totalGmv")),                        # 판매금액(날짜별 누적·sales_history)
            orders=_num(m.get("totalOrders")),
            inventory_id=str(d.get("inventoryId") or "").strip(),   # 등록상품ID(D-129)
        )
    return out


def fetch_sales_details(page, date_from: str, date_to: str, log=None) -> dict[str, OptionMetric]:
    """판매분석 데이터 API(vi-detail-search)를 **직접 fetch**해 {옵션ID: OptionMetric} 반환(클릭·다운로드 없음).

    page 는 **로그인된 wing.coupang.com 세션 페이지**여야 한다(same-origin + 세션쿠키 + XSRF 토큰).
    페이지네이션(paginationDetails.totalPages)을 따라 전 페이지를 모은다. 비200/파싱실패는 SalesFetchError.
    """
    log = log or (lambda m: None)
    all_items: list[dict] = []
    page_num = 0
    while True:
        payload = {"startDate": date_from, "endDate": date_to,
                   "registrationTypes": ["NORMAL", "RFM"],
                   "pageNumber": page_num, "pageSize": _PAGE_SIZE,
                   "sortBy": "GMV", "sortOrder": "DESC", "includeSoldVICount": True}
        res = page.evaluate(_FETCH_JS, payload)
        status, body = res.get("status"), res.get("body", "")
        _raw_add("sales", body)   # 순수 응답 원문 보관(분석용·비200도)
        if status != 200:
            raise SalesFetchError(
                f"vi-detail-search 응답 status={status}"
                f"{' (XSRF 토큰 없음)' if not res.get('hasToken') else ''} — page {page_num}"
                f" · 응답본문: {str(body)[:300]}")
        try:
            data = json.loads(body)
        except json.JSONDecodeError as exc:
            raise SalesFetchError(f"vi-detail-search 응답 JSON 파싱 실패: {exc}") from exc
        items = data.get("vendorItems") or []
        all_items.extend(items)
        pg = data.get("paginationDetails") or {}
        total_pages = int(pg.get("totalPages") or 1)
        log(f"  [수집] vi-detail-search p{page_num + 1}/{total_pages} — 옵션 {len(items)}개 "
            f"(누적 {len(all_items)}, 총 {pg.get('totalResults', '?')})")
        if not items or page_num + 1 >= total_pages:
            break
        page_num += 1
    return _parse_vendor_items(all_items)


def _parse_inventory(vi_props: list[dict]) -> dict[str, int]:
    """재고 search 의 viProperties → {옵션ID(vendorItemId): 판매가능 재고수량(orderableQuantity)}.

    orderableQuantity = 주문가능(판매가능) 재고수량 = 서식의 '재고현황'(라이브 캡처 확정, bf0621).
    한 상품(productId)에 vendorItem 여러 개일 수 있어 호출부가 상품 단위로 합산한다.
    """
    out: dict[str, int] = {}
    for vp in vi_props:
        oid = str(vp.get("vendorItemId") or "").strip()
        if not oid:
            continue
        inv = vp.get("inventoryDetails") or {}
        out[oid] = _num(inv.get("orderableQuantity"))
    return out


def _parse_inventory_roster(vi_props: list[dict]) -> dict[str, str]:
    """재고 search 의 viProperties → {옵션ID(vendorItemId): 등록상품명}. **판매 무관 전 로켓그로스 상품**.

    상품명 = creturnConfigViewDto.productName(우선) 또는 listingDetails.vendorInventoryName(폴백).
    그로스 상품은 판매 0이어도 재고 목록에 있어 vid·상품명을 준다(라이브 캡처 확인, bf0621) → vid 보강 소스."""
    out: dict[str, str] = {}
    for vp in vi_props:
        oid = str(vp.get("vendorItemId") or "").strip()
        if not oid:
            continue
        cr = vp.get("creturnConfigViewDto") or {}
        ld = vp.get("listingDetails") or {}
        name = str(cr.get("productName") or ld.get("vendorInventoryName") or "").strip()
        if name:
            out[oid] = name
    return out


def _parse_inventory_status(vi_props: list[dict]) -> dict[str, bool]:
    """재고 search 의 viProperties → {옵션ID(vendorItemId): 판매중지여부(isSaleSuspended)}.

    listingDetails.isSaleSuspended = True → 그 옵션 판매중지, False → 판매중(라이브 캡처 확정).
    한 상품(productId)에 옵션(vid) 여러 개면 호출부가 상품단위로 합쳐 판매중/부분판매중/판매중지를 판정한다.
    필드가 없는 옵션(옛 응답/개인상품)은 넣지 않는다(미상 → 경고 안 뜸)."""
    out: dict[str, bool] = {}
    for vp in vi_props:
        oid = str(vp.get("vendorItemId") or "").strip()
        if not oid:
            continue
        ld = vp.get("listingDetails") or {}
        susp = ld.get("isSaleSuspended")
        if isinstance(susp, bool):
            out[oid] = susp
    return out


def _parse_inventory_pids(vi_props: list[dict]) -> dict[str, str]:
    """재고 search 의 viProperties → {옵션ID(vendorItemId): 노출상품ID(productId)}.

    productId = listingDetails.productId(우선) 또는 creturnConfigViewDto.productId(폴백) — 라이브 캡처 확정.
    판매분석(vi-detail)에 없는 판매 0 로켓그로스 상품도 재고 목록엔 있어 productId 를 줘(vid 306/519 실측),
    상품명 하이퍼링크(쿠팡 노출페이지)를 걸 수 있게 하는 보강 소스(항목2·2026-09-26). productId 없는 옵션은 제외."""
    out: dict[str, str] = {}
    for vp in vi_props:
        oid = str(vp.get("vendorItemId") or "").strip()
        if not oid:
            continue
        ld = vp.get("listingDetails") or {}
        cr = vp.get("creturnConfigViewDto") or {}
        pid = str(ld.get("productId") or cr.get("productId") or "").strip()
        if pid:
            out[oid] = pid
    return out


def fetch_inventory(page, log=None) -> tuple[dict[str, int], dict[str, str], dict[str, bool], dict[str, str]]:
    """로켓그로스 재고현황 API(inventory-health-dashboard/search)를 **직접 fetch**.

    반환: ({옵션ID: 판매가능 재고수량}, {옵션ID: 등록상품명}, {옵션ID: 판매중지여부}, {옵션ID: 노출상품ID}).
    productId 맵(4번째)=판매분석에 없는 판매 0 로켓그로스 상품까지 상품명 하이퍼링크(항목2) 소스. 상품명 맵은
    **판매 무관 vid 보강 소스**(그로스 상품은 판매 0이어도 재고 목록에 있어 vid·상품명을 준다 → 미매칭
    대장 상품 vid 보강에 사용). 판매중지여부 맵은 대장↔쿠팡 판매상태 불일치 경고에 쓴다(isSaleSuspended).
    page 는 **로그인된 wing.coupang.com 세션 페이지**(same-origin + 세션쿠키 + XSRF). 계약(RFM) 계정 전용
    — 개인(NORMAL) 계정은 로켓그로스 재고가 없어 빈 dict(정상). 비200/파싱실패는 InventoryFetchError.
    페이지네이션: pageNumber 로 넘기다가 **안 넘어가면(재고 API가 pageNumber 무시)** 큰 pageSize 로 전량 1회 재요청.
    ⚠ 상품별 재고를 빠짐없이 잡기 위함 — 재고 적은 옵션이 정렬 하위로 밀려 상위 100 밖에 있으면 그 상품 재고현황이 공란이 되던 문제 해결.
    ⚠ hiddenStatus 는 VISIBLE 만 조회한다 — **HIDDEN 은 라이브(2026-09-22 nicoable)서 0개 반환**이라 무의미
    (재고 공란의 원인은 숨김/판매중지가 아니라 **상품조회 중복 옵션**[같은 라벨의 여러 vid 중 일부만 RFM
    재고에 존재]임이 확인됨 → 원인은 products_from_vendor_inventory 쪽에서 처리).
    """
    log = log or (lambda m: None)
    return _fetch_inventory_status(page, "VISIBLE", log)


def _fetch_inventory_status(page, hidden_status: str, log) -> tuple[dict, dict, dict, dict]:
    """한 hiddenStatus(VISIBLE|HIDDEN) 로 로켓그로스 재고 전량 조회 → (재고맵, 이름맵, 판매중지여부맵, productId맵).

    fetch_inventory 의 실조회 본체(페이지네이션 + pageNumber 미진행 시 큰 pageSize 전량 재요청). 상태별로 호출."""
    names: dict[str, str] = {}   # {vid: 등록상품명} — 판매 무관 그로스 상품 roster(vid 보강용)
    status: dict[str, bool] = {}  # {vid: isSaleSuspended} — 대장↔쿠팡 판매상태 불일치 경고용
    pids: dict[str, str] = {}    # {vid: productId} — 상품명 하이퍼링크(항목2) 소스(판매 0 상품 커버)

    def _fetch(page_size: int, page_num: int) -> tuple[list, int]:
        payload = {"paginationRequest": {"pageSize": page_size, "pageNumber": page_num,
                                         "searchAfterSortValues": None},
                   "hiddenStatus": hidden_status,
                   "sort": [{"sortParameter": "ORDERABLE_QUANTITY", "sortDirection": "DESCENDING"}],
                   "rrqContext": {"source": "IHD", "eventType": "RRQ_SEEN", "metadata": "{}"}}
        res = page.evaluate(_INV_FETCH_JS, payload)
        st, body = res.get("status"), res.get("body", "")
        _raw_add("inventory", body)   # 순수 응답 원문 보관(분석용·비200도)
        if st != 200:
            raise InventoryFetchError(
                f"inventory search 응답 status={st}"
                f"{' (XSRF 토큰 없음)' if not res.get('hasToken') else ''} — page {page_num}"
                f" · hiddenStatus={hidden_status} · 응답본문: {str(body)[:300]}")
        try:
            data = json.loads(body)
        except json.JSONDecodeError as exc:
            raise InventoryFetchError(f"inventory search 응답 JSON 파싱 실패: {exc}") from exc
        pg = data.get("paginationResponse") or {}
        return data.get("viProperties") or [], int(pg.get("totalNumberOfElements") or 0)

    out: dict[str, int] = {}
    page_num = 0
    total = 0
    while True:
        props, total = _fetch(_INV_PAGE_SIZE, page_num)
        before = len(out)
        out.update(_parse_inventory(props))
        names.update(_parse_inventory_roster(props))
        status.update(_parse_inventory_status(props))
        pids.update(_parse_inventory_pids(props))
        total = total or len(out)
        log(f"  [재고:{hidden_status}] search p{page_num + 1} — {len(props)}개 (누적 {len(out)}/{total})")
        if not props or len(out) >= total or len(out) == before:
            break            # 빈 페이지 / 목표 도달 / 페이지 미진행(새 항목 0개)
        page_num += 1

    # pageNumber 가 안 먹혀 상위 일부만 모였고 아직 남았으면 → 큰 pageSize 로 전량 1회 재요청(커서 대신).
    if len(out) < total:
        big = min(total, _INV_PAGE_MAX)
        try:
            props, _ = _fetch(big, 0)
        except InventoryFetchError as exc:   # 큰 pageSize 거부 → 상위분 유지(회귀 없음)
            log(f"  [재고] ⚠ 전량 재요청 실패(pageSize {big}) — 상위 {len(out)}/{total}개만 유지 · {str(exc)[:80]}")
            return out, names, status, pids
        full = _parse_inventory(props)
        if len(full) > len(out):
            log(f"  [재고] 전량 재요청(pageSize {big}) → {len(full)}개 확보(이전 상위 {len(out)}개)")
            return (full, _parse_inventory_roster(props), _parse_inventory_status(props),
                    _parse_inventory_pids(props))
        log(f"  [재고] ⚠ 전량 재요청도 {len(full)}개 — 상위 {len(out)}/{total}개만 유지(무한루프 방지)")
    return out, names, status, pids


def _parse_vendor_inventory(product_list: list[dict]) -> list[VendorInventoryListing]:
    """vendor-inventory/search 의 productList → [VendorInventoryListing].

    옵션은 **필터 없이 그대로** 담는다(valid=INVALID 포함) — valid 의미가 미확정이라 필터/합산 판단은
    다운스텝으로 미룬다(수집 단계는 데이터를 있는 그대로 반영·조용한 폴백 금지). vendor_item_id 없는 옵션만 건너뛴다."""
    out: list[VendorInventoryListing] = []
    for p in product_list:
        options: list[VendorInventoryOption] = []
        for it in (p.get("vendorInventoryItems") or []):
            vid = str(it.get("vendorItemId") or "").strip()
            if not vid:
                continue
            options.append(VendorInventoryOption(
                vendor_item_id=vid,
                item_name=str(it.get("itemName") or "").strip(),
                registration_type=str(it.get("registrationType") or "").strip(),
                valid=str(it.get("valid") or "").strip(),
                status=str(it.get("status") or "").strip(),
                sale_price=_num(it.get("salePrice")),
                vendor_inventory_item_id=str(it.get("vendorInventoryItemId") or "").strip(),
                is_upbundle=bool((it.get("upbundlingInfo") or {}).get("upBundling")),
            ))
        out.append(VendorInventoryListing(
            product_name=str(p.get("productName") or "").strip(),
            vendor_inventory_id=str(p.get("vendorInventoryId") or "").strip(),
            registration_type=str(p.get("registrationType") or "").strip(),
            product_status=str(p.get("productStatus") or "").strip(),
            status=str(p.get("status") or "").strip(),
            sale_started_at=str(p.get("saleStartedAt") or "").strip(),   # 판매시작일(입고일 근사)
            options=options,
        ))
    return out


def vid_meta_of(listings: list["VendorInventoryListing"]) -> dict[str, tuple[int, str]]:
    """{옵션ID(vid): (판매가 salePrice, 판매시작일 saleStartedAt)} — 헤더 표시용(상품판매가·로켓그로스 입고일 근사).

    판매가는 옵션(vid) 단위, 판매시작일은 리스팅 단위(같은 리스팅 옵션 공통). 진짜 로켓그로스 입고일 필드는
    응답에 없어 판매시작일로 근사 표기(소유자 2026-09-24). vid 없는 옵션은 제외."""
    out: dict[str, tuple[int, str]] = {}
    for lst in listings:
        for o in lst.options:
            if o.vendor_item_id:
                out[o.vendor_item_id] = (o.sale_price, lst.sale_started_at)
    return out


def fetch_vendor_inventory(page, log=None) -> list[VendorInventoryListing]:
    """상품조회/수정 데이터 API(vendor-inventory/search)를 **직접 fetch**해 전 상품·전 옵션 목록 반환.

    vi-detail-search 가 당일 판매활동 상품만 잡는 것과 달리 이 API 는 **판매 유무 무관 계정의 전 등록상품**을
    나열한다 → 당일 판매 0 상품도 등록상품명 매칭으로 정확한 vid 확보 가능(vid 출처). NORMAL(판매자배송)
    상품도 포함해 판매상태(productStatus)를 준다.

    page 는 **로그인된 wing.coupang.com 세션 페이지**여야 한다(same-origin + 세션쿠키 + XSRF 토큰).
    페이지네이션(data.pagination.totalPages)을 따라 page 1→N 을 모은다. 비200/success=false/파싱실패는
    VendorInventoryFetchError. ⚠재고(stockQuantity)는 이 소스에서 쓰지 않는다(등록시 임의값·부정확) —
    재고는 fetch_inventory(RFM API)만 사용."""
    log = log or (lambda m: None)
    all_listings: list[VendorInventoryListing] = []
    page_num = 1
    while True:
        payload = dict(_VI_SEARCH_BASE, page=page_num)
        res = page.evaluate(_VI_FETCH_JS, payload)
        status, body = res.get("status"), res.get("body", "")
        _raw_add("vendor_inventory", body)   # 순수 응답 원문 보관(분석용·비200도)
        if status != 200:
            raise VendorInventoryFetchError(
                f"vendor-inventory/search 응답 status={status}"
                f"{' (XSRF 토큰 없음)' if not res.get('hasToken') else ''} — page {page_num}"
                f" · 응답본문: {str(body)[:300]}")
        try:
            data = json.loads(body)
        except json.JSONDecodeError as exc:
            raise VendorInventoryFetchError(f"vendor-inventory/search 응답 JSON 파싱 실패: {exc}") from exc
        if data.get("success") is False:
            raise VendorInventoryFetchError(
                f"vendor-inventory/search success=false — page {page_num} · message={data.get('message')!r}")
        d = data.get("data") or {}
        product_list = d.get("productList") or []
        listings = _parse_vendor_inventory(product_list)
        all_listings.extend(listings)
        pg = d.get("pagination") or {}
        total_pages = int(pg.get("totalPages") or 1)
        opt_count = sum(len(l.options) for l in listings)
        log(f"  [상품조회] vendor-inventory/search p{page_num}/{total_pages} — 상품 {len(listings)}개"
            f"(옵션 {opt_count}, 누적 상품 {len(all_listings)}, 총 {pg.get('totalCount', '?')})")
        if not product_list or page_num >= total_pages:
            break
        page_num += 1
    return all_listings


_VI_MODIFY_URL = "https://wing.coupang.com/tenants/seller-web/vendor-inventory/modify?vendorInventoryId={vinv}"
_DISPLAY_NAME_RE = re.compile(r'"displayProductName"\s*:\s*"((?:[^"\\]|\\.)*)"')


def parse_display_name(html: str) -> str:
    """윙 상품수정 화면 HTML 의 appData 에서 노출상품명(`displayProductName`) — 없으면 ''."""
    m = _DISPLAY_NAME_RE.search(html or "")
    if not m:
        return ""
    try:
        return " ".join(json.loads(f'"{m.group(1)}"').split())
    except json.JSONDecodeError:
        return ""


def fetch_display_names(page, vendor_inventory_ids, log=None) -> dict[str, str]:
    """등록상품ID(vendorInventoryId)마다 윙 **상품수정 화면**(GET·읽기만) → {vendorInventoryId: 노출상품명}.

    상품조회(search)·상세(items-with-vendorItems)엔 노출상품명이 없고, 판매분석은 판매·조회 있는 상품만 나온다.
    상품수정 화면 appData 의 `displayProductName` 은 **판매 여부와 무관**하게 등록된 노출상품명(라이브 진단
    2026-10-12 반달컴퍼니 '허리보호대 LN112' → '디프 허리 교정 보호대 헬스 벨트'). 상품마다 GET 1회(약 170KB·3초).
    한 상품 실패는 로그로 명시하고 다음 상품 진행(그 상품만 노출명 미확보 → 호출부가 ❌ 기록)."""
    log = log or (lambda m: None)
    out: dict[str, str] = {}
    for vinv in [str(i).strip() for i in dict.fromkeys(vendor_inventory_ids) if str(i).strip()]:
        res = page.evaluate(_GET_JSON_JS, _VI_MODIFY_URL.format(vinv=vinv))
        name = parse_display_name(res.get("body", "")) if res.get("status") == 200 else ""
        if name:
            out[vinv] = name
            continue
        log(f"  [노출명] ⚠ 상품수정 화면 노출상품명 조회 실패(status={res.get('status')}) vendorInventoryId={vinv}")
        if res.get("status") == 200:
            _keep_noname_body(vinv, res.get("body", ""), log)
    return out


NONAME_API = "modify_page_noname"     # 노출명 못 읽은 상품수정 화면 응답 원본(D-449 1단계) — 응답 원문 보관 이름(_dump_raw 파일 이름)
_SECRET_RE = re.compile(r'("[^"]*(?:password|passwd|pwd|token|secret|csrf|xsrf)[^"]*"\s*:\s*)"(?:[^"\\]|\\.)*"', re.I)
_SECRET_META_RE = re.compile(r'(<meta[^>]*name="[^"]*(?:csrf|xsrf|token)[^"]*"[^>]*content=)"[^"]*"', re.I)


def _keep_noname_body(vinv: str, body: str, log) -> None:
    """status 200 인데 노출상품명을 못 읽은 응답 원본을 원인 기록으로 남김(D-449 1단계 · 읽는 법은 다음 output 을 보고 고침).
    계정·회차당 1개(계정 수집 시작 `reset_raw` 뒤 첫 실패만) · 저장 = 응답 원문 보관과 같은 곳(`_dump_raw` →
    output/_raw/{계정}_modify_page_noname_p1.json.gz) · 비밀번호·토큰 이름 칸 값은 가림."""
    if NONAME_API in _RAW:
        return
    body = _SECRET_META_RE.sub(r'\1"***"', _SECRET_RE.sub(r'\1"***"', body or ""))
    _raw_add(NONAME_API, json.dumps({"기록": "노출명 못 읽음(status 200) 응답 원본 D-449", "시각": datetime.now().isoformat(timespec="seconds"),
                                     "vendorInventoryId": vinv, "주소": _VI_MODIFY_URL.format(vinv=vinv), "응답": body},
                                    ensure_ascii=False))
    if NONAME_API in _RAW:
        log(f"  [노출명] 원인 기록: 응답 원본 1개 보관(vendorInventoryId={vinv}) → output/_raw/{{계정}}_{NONAME_API}_p1.json.gz")


def fetch_product_ids(page, vendor_inventory_ids, log=None) -> dict[str, str]:
    """등록상품ID(vendorInventoryId)마다 vendor-inventory-items-with-vendorItems GET → **{vendorItemId: 노출상품ID(productId)}**.

    상품조회(search)엔 공개 productId 가 없고, 재고/판매분석은 로켓그로스 재고·판매 있는 상품만 커버한다.
    이 엔드포인트는 **판매방식·판매여부 무관 전 옵션 productId** 를 줘(라이브 실측 2026-09-28), 순수 판매자배송·
    무판매 상품까지 상품명 하이퍼링크(`/vp/products/{productId}?vendorItemId={vid}`)가 정상 생성되게 한다.

    상품마다 GET 1회(계정당 N회). page 는 로그인된 wing 세션 페이지. 한 상품이 실패(비200/파싱실패)해도
    **로그로 명시하고 다음 상품으로 진행**(그 상품 productId 만 미확보 → 재고/판매분석 병합·없으면 검색폴백,
    불가피 조건부). 전체 중단 금지(부분 실패가 링크 보강 기능만 떨어뜨림·수집 본류엔 영향 없음)."""
    log = log or (lambda m: None)
    ids = [str(i).strip() for i in dict.fromkeys(vendor_inventory_ids) if str(i).strip()]
    pids: dict[str, str] = {}
    fail = 0
    for vinv in ids:
        res = page.evaluate(_GET_JSON_JS, _VI_ITEMS_URL.format(vinv=vinv))
        status, body = res.get("status"), res.get("body", "")
        if status != 200:
            fail += 1
            log(f"  [노출상품ID] ⚠ 조회 실패(status={status}) vendorInventoryId={vinv} — 이 상품 productId 미확보(진행)")
            continue
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            fail += 1
            log(f"  [노출상품ID] ⚠ JSON 파싱 실패 vendorInventoryId={vinv} — 이 상품 productId 미확보(진행)")
            continue
        for row in (data.get("data") or []):
            vid = str(row.get("vendorItemId") or "").strip()
            pid = str(row.get("productId") or "").strip()
            if vid and pid:
                pids[vid] = pid
    log(f"  [노출상품ID] {len(ids)}상품 중 {len(ids) - fail}상품 조회 → vid {len(pids)}개 productId 확보"
        + (f" (실패 {fail}상품)" if fail else ""))
    return pids


def discover(page, date_from: str, date_to: str, log=None) -> tuple[list[Product], dict[str, OptionMetric]]:
    """상품·옵션·vendorItemId 발견 + 옵션별 판매지표 반환.

    기본은 **데이터 API 직접조회**(fetch_sales_details — 사람 클릭·다운로드 없음). API가 실패하면
    사유를 로그로 남기고 **엑셀 다운로드로 폴백**(조용한 폴백 아님 — 명시 로그). 각 단계 로그.
    """
    log = log or (lambda m: None)
    log(f"  [수집] 판매분석 발견 시작 (기간 {date_from}~{date_to}) — 데이터 API 직접조회")
    try:
        metrics = fetch_sales_details(page, date_from, date_to, log)
    except SalesFetchError as exc:
        log(f"  [수집] ⚠ 데이터 API 직접조회 실패 — {exc} → 엑셀 다운로드로 폴백")
        path = CR.download_report(page, date_from, date_to, log=log)
        size = path.stat().st_size
        metrics = parse_by_option(path)
        shutil.rmtree(path.parent, ignore_errors=True)   # 파싱 끝난 다운로드 폴더 즉시 정리
        log(f"  [수집] (폴백) 리포트 파싱: 옵션(행) {len(metrics)}개 (파일 {size}B)")
    else:
        log(f"  [수집] 데이터 API 직접조회 완료: 옵션 {len(metrics)}개")
    if not metrics:
        # 헤더는 정상인데 데이터 행이 0 → 파서 문제 아님. 원인을 명확히 진단.
        today = date.today().isoformat()
        if date_to >= today:
            log(f"  [수집] ⚠ 데이터 행 0개 — 조회 종료일({date_to})이 오늘({today}) 이상입니다. "
                "쿠팡 판매분석은 **당일 데이터를 익일 이후** 생성하므로 오늘/미래 구간은 빈 리포트가 정상. "
                "→ 어제 이전 날짜로 다시 실행하세요.")
        else:
            log(f"  [수집] ⚠ 데이터 행 0개 — 해당 기간({date_from}~{date_to}) 판매분석 데이터가 없습니다"
                "(그 기간 노출·판매 기록이 없거나 계정에 활성 상품 없음).")
    products = _products_from_metrics(metrics)
    for p in products:
        # 입력 파일의 상품명이 아니라 **쿠팡에서 실제 판매 중인 상품 제목**(API productName)을 분석 대상으로 쓴다.
        oms = [metrics[vid] for opt in p.options for vid in opt.vendor_item_ids if vid in metrics]
        v = sum(o.views for o in oms); s = sum(o.sales for o in oms); vi = sum(o.visitors for o in oms)
        log(f"  [상품] 쿠팡 판매상품 제목(키워드 분석 대상): {p.title}  [{p.kind}]")
        log(f"         (옵션 {len(p.options)}개 · 해당일 노출 {v} · 판매 {s} · 방문 {vi})")
    log(f"  [수집] 발견 상품 {len(products)}개 (옵션 {len(metrics)})")
    return products, metrics


def _products_from_metrics(metrics: dict) -> list[Product]:
    """{옵션ID(vid): OptionMetric} → 상품 목록(등록상품ID/상품명으로 그룹, 옵션=vid). 지표 로깅 없음.

    discover(지표+로그)와 fetch_sales_roster(vid 보강 전용, 지표 미사용)가 공유하는 순수 그룹핑."""
    groups: dict[str, list[OptionMetric]] = {}
    for m in metrics.values():
        groups.setdefault(m.item_id or m.product_name, []).append(m)
    out: list[Product] = []
    for opts in groups.values():
        labels = _unique_labels(opts)
        options = [Option(label=lbl, vendor_item_ids=[o.option_id]) for lbl, o in zip(labels, opts)]
        title = _display_title(opts[0].product_name, opts)
        kind = kind_of(o.registration_type for o in opts)   # 로켓그로스/판매자배송/둘 다(API 자동 판별)
        out.append(Product(name=opts[0].product_name, options=options, title=title, kind=kind))
    return out


def _tracked_listing_options(listing: VendorInventoryListing):
    """리스팅에서 **추적 대상 옵션**을 선별 — 업번들(자동번들) 제외 후, '둘다'면 RFM(로켓그로스)만.

    반환 (opts, kind, 제외한_업번들수, 제외한_NORMAL수). opts 가 비면 호출부가 그 리스팅을 건너뛴다.
    - 업번들 제외: 별도 입고 없이 원상품 재고 공유하는 가상옵션이라 '실입고'가 아님(소유자 2026-09-24).
    - 둘다=RFM만: 같은 옵션이 NORMAL·RFM 2 vid 로 존재 → 판매자배송분 제외(재고 공란 방지). kind 는 '둘다' 보존."""
    real = [o for o in listing.options if not o.is_upbundle]
    n_up = len(listing.options) - len(real)
    if not real:
        return [], "", n_up, 0
    kind = kind_of(o.registration_type for o in real)   # 원상품(업번들 제외) 판별(둘다 보존)
    if kind == config.KIND_BOTH:
        rfm = [o for o in real if o.registration_type == "RFM"]
        return (rfm or real), kind, n_up, len(real) - len(rfm)   # 안전판: RFM 0개면 원본 유지
    return real, kind, n_up, 0


def products_from_vendor_inventory(listings: list[VendorInventoryListing],
                                   log=None) -> list[Product]:
    """상품조회/수정 리스팅 → **발견 Product 목록**(대장 매칭용). vi-detail-search 대체 vid 출처.

    리스팅 1개 = Product 1개(그룹키=vendor_inventory_id — 이 응답에 productId 없음). 옵션(vid)=Option.
    당일 판매 0 상품도 나오므로(전 상품 나열) 대장 상품 vid 를 누락 없이 확보한다.

    **둘다(RFM+NORMAL 혼재) 리스팅은 로켓그로스(RFM) 옵션만** 채택한다(vid·통계를 로켓그로스로 —
    소유자 §0-00000; 같은 옵션이 NORMAL·RFM 2 vid 로 존재해 판매자배송분을 빼야 중복 제거). 단 구분(kind)은
    **원본 전 옵션으로 판별**해 '둘다'를 보존한다(재고행 대상·표기 유지). vid 없는 옵션·옵션 0개 리스팅은 제외.
    ⚠재고(stockQuantity)는 이 소스에서 안 씀 — 재고는 fetch_inventory(RFM API)만.
    """
    log = log or (lambda m: None)
    out: list[Product] = []
    dropped_norm = 0
    dropped_upbundle = 0
    skipped = 0
    for listing in listings:
        opts, kind, n_up, n_norm = _tracked_listing_options(listing)
        dropped_upbundle += n_up
        dropped_norm += n_norm
        if not opts:
            skipped += 1
            continue
        # 옵션 라벨(itemName)은 항상 보존한다. 단일옵션 블록명은 그대로(_process_option 이 다중옵션일 때만 라벨을
        # 씀) — 다만 **같은 이름 별도 상품(다른 vid/가격)을 병합해 별도 블록으로 낼 때** 라벨이 필요하다(2026-09-29).
        labels = _uniquify_labels([_option_label(o.item_name, o.vendor_item_id) for o in opts])
        options = [Option(label=lbl, vendor_item_ids=[o.vendor_item_id])
                   for lbl, o in zip(labels, opts)]
        name = listing.product_name
        out.append(Product(name=name, options=options, title=name, kind=kind,
                           sale_status=sale_status_of(listing.product_status)))
    if dropped_upbundle:
        log(f"  [상품조회] 업번들(자동번들) 옵션 {dropped_upbundle}개 제외(실입고 원상품만 추적)")
    if dropped_norm:
        log(f"  [상품조회] 둘다 상품 판매자배송(NORMAL) 옵션 {dropped_norm}개 제외(vid=로켓그로스만)")
    if skipped:
        log(f"  [상품조회] 옵션 없는 리스팅 {skipped}개 제외")
    # valid=INVALID 옵션 개수만(의미 미확정 필드·필터 안 함). 예시 덤프는 제거(장황·개발 관측용이었음).
    invalid = sum(1 for l in listings for o in l.options if o.valid == "INVALID")
    if invalid:
        log(f"  [상품조회] valid=INVALID 옵션 {invalid}개(의미 미확정·필터 안 함)")
    log(f"  [상품조회] 발견 상품 {len(out)}개(판매 무관 전 상품·vid 출처)")
    return out


def fetch_sales_roster(page, date_from: str, date_to: str, log=None) -> list[Product]:
    """최근 기간 판매분석에서 **vid·상품명 roster 만** 확보(지표는 호출부가 쓰지 않음 — vid 보강 전용).

    당일(D-1) 판매·방문이 0이라 당일 조회에 안 잡힌 대장 상품의 vid 를, 넓은 기간(config.SALES_VID_WINDOW_DAYS)
    으로 확보하기 위함. vi-detail-search 는 그 기간에 조회/방문/판매가 있은 상품을 반환한다. ⚠ 여기서 얻은 지표는
    넓은기간 합계라 **쓰지 않는다**(당일 지표만 기록). 비200/파싱실패는 SalesFetchError(호출부가 로그 후 계속)."""
    log = log or (lambda m: None)
    products = _products_from_metrics(fetch_sales_details(page, date_from, date_to, log))
    log(f"  [수집·보강] 최근기간({date_from}~{date_to}) roster {len(products)}개 상품(vid 확보용, 지표 미반영)")
    return products
