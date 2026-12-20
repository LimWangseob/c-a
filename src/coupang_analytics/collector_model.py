"""상품 목록·판매상태·라벨 — 쿠팡 응답을 담는 자료형과 순수 계산(통신 없음).

collector.py 에서 분리(800줄 상한 D-068 · 행동 불변). collector 가 다시 import 해 `collector.X` 공개 API 를 그대로 유지한다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import config
from .report import OptionMetric


class SalesFetchError(Exception):
    """판매분석 데이터 API 직접조회 실패(비200·파싱실패 등). 호출부가 로그 후 엑셀 다운로드로 폴백."""


class InventoryFetchError(Exception):
    """로켓그로스 재고현황 API 직접조회 실패(비200·파싱실패 등). 계약 계정에만 존재."""


class VendorInventoryFetchError(Exception):
    """상품조회/수정(vendor-inventory/search) 직접조회 실패(비200·success=false·파싱실패 등). vid 출처."""


@dataclass
class VendorInventoryOption:
    """상품조회/수정 응답의 옵션(vendorInventoryItems[]) 레벨 필드.

    vendor_item_id 가 vid(정체성) — 이후 시계열 추적의 앵커. registration_type 으로 둘다 판별
    (한 리스팅에 RFM·NORMAL 옵션 혼재 → RFM 만 채택). ⚠ valid(VALID/INVALID)의 **의미는 미확정**
    (캡처엔 값만·정의 없음). 삭제 상품은 요청 displayDeletedProduct=false 로 이미 제외되므로 INVALID≠폐기일
    가능성이 큼 — 실데이터로 의미 파악 전엔 필터하지 않는다(라이브 로그로 관측)."""
    vendor_item_id: str          # 옵션ID = vid(정체성 앵커)
    item_name: str               # 옵션명(색상/사이즈/등급 라벨)
    registration_type: str       # NORMAL(판매자배송)/RFM(로켓그로스) — 옵션 단위 둘다 판별
    valid: str = ""              # VALID / INVALID (의미 미확정 — 라이브 관측 대상, 필터 안 함)
    status: str = ""            # 옵션 승인/상태
    sale_price: int = 0          # 판매가
    vendor_inventory_item_id: str = ""   # 등록옵션ID(내부)
    is_upbundle: bool = False    # 업번들(자동번들)=원상품 N개 묶음(upbundlingInfo.upBundling). 실입고 아님→추적 제외


@dataclass
class VendorInventoryListing:
    """상품조회/수정 응답의 리스팅(productList[]) 레벨 필드 + 옵션 목록.

    product_name=등록상품명(대장 매칭키) · vendor_inventory_id=등록상품ID(내부, 옵션 그룹핑키).
    ⚠노출상품ID(productId)는 이 응답에 없음 → 그룹핑은 vendor_inventory_id 로(리스팅 단위).
    product_status=ON_SALE/PARTIAL_ON_SALE/판매중지 — NORMAL 포함 전상품 판매상태(경고 개선 소스)."""
    product_name: str            # 등록상품명(대장 매칭키)
    vendor_inventory_id: str     # 등록상품ID(내부) = 옵션 그룹핑키
    registration_type: str       # 리스팅 레벨 등록타입
    product_status: str          # ON_SALE / PARTIAL_ON_SALE(부분판매중) / 판매중지
    status: str = ""            # APPROVED 등
    sale_started_at: str = ""    # 판매시작일(saleStartedAt) — 로켓그로스 입고일 근사 표기용(진짜 입고일 필드는 없음)
    options: list[VendorInventoryOption] = field(default_factory=list)


def kind_of(registration_types) -> str:
    """옵션들의 registration_type 목록 → 상품 구분(순수·테스트 가능).

    RFM=로켓그로스, NORMAL=판매자배송. 전부 RFM=로켓그로스 · RFM 없음=판매자배송 · **RFM과 NORMAL 섞임=둘 다**
    (한 상품을 로켓그로스와 판매자배송으로 동시 운영). NORMAL 명시가 있어야 '둘 다'로 본다(빈 값은 판매자배송으로).
    """
    types = list(registration_types)
    has_rfm = any(t == "RFM" for t in types)
    has_seller = any(t == "NORMAL" for t in types)
    if has_rfm and has_seller:
        return config.KIND_BOTH
    return config.KIND_CONTRACT if has_rfm else config.KIND_PERSONAL


def sale_status_of(product_status: str) -> str:
    """상품조회/수정 `productStatus` 원문 → 판매상태 문자열. 빈값이면 '' (미상).

    **화면(상품조회/수정)의 판매/승인 상태와 일치하는 신뢰 소스**(라이브 실측 2026-09-20 nicoable/sg0141n).
    실제 원문 enum → 해석: **ON_SALE=판매중 · PARTIAL_ON_SALE=부분판매중 · SUSPENDED=판매중지 ·
    DRAFT=임시저장 · REJECTED=승인반려 · UNDER_REVIEW=검토중** (소유자 요구 2026-09-22: 임시저장·승인반려·
    검토중을 판매중지로 묶지 말고 **정확히 표기**·라이브 nicoable 에서 UNDER_REVIEW 확인). 그 외 미인식 원문은
    안전하게 판매중지로 본다. NORMAL(판매자배송) 상품도 이 필드로 커버.
    ⚠ 계정 전체가 SUSPENDED 로 나올 수 있음(wellbing1107 처럼 '신규 등록 불가' 제한 계정) — 필드 정상."""
    s = (product_status or "").strip()
    if not s:
        return ""
    u = s.upper()
    if "PARTIAL" in u or s.startswith("부분"):
        return "부분판매중"
    if u in ("ON_SALE", "ONSALE", "SALE", "SELLING", "ON") or s == "판매중":
        return "판매중"
    if "DRAFT" in u or s.startswith("임시"):
        return "임시저장"
    if "REJECT" in u or s.startswith("승인"):
        return "승인반려"
    if "REVIEW" in u or s.startswith("검토"):
        return "검토중"
    return "판매중지"   # SUSPENDED 등 그 외 미판매 상태


def sale_status_by_vid(listings: list["VendorInventoryListing"], log=None) -> dict[str, str]:
    """{옵션ID(vid): 판매상태문자열} — 상품조회 productStatus(**전 상품·판매자배송 포함**)를 옵션 vid 로 편다.

    한 리스팅의 모든 옵션 vid 는 그 리스팅 productStatus 를 공유(리스팅 단위 상태). 값이 빈 리스팅은 제외.
    관측한 **원문 productStatus → 해석** 대응표를 로그로 남긴다(계정별 실제 enum 확인용). 화면과 일치하는
    판매상태 소스([[sale_status_of]])."""
    out: dict[str, str] = {}
    seen: dict[str, str] = {}
    for listing in listings:
        st = sale_status_of(listing.product_status)
        seen[listing.product_status or "(빈값)"] = st or "(미상)"
        if not st:
            continue
        for o in listing.options:
            if o.vendor_item_id:
                out[o.vendor_item_id] = st
    if log and seen:
        log("  [상품조회] 판매상태(productStatus→해석): "
            + ", ".join(f"{k}={v}" for k, v in seen.items()))
    return out


def _uniquify_labels(raw: list[str]) -> list[str]:
    """라벨 문자열들을 유일하게(중복이면 '_' 덧붙임). 단일 옵션 처리는 호출부 몫."""
    labels, seen = [], set()
    for r in raw:
        lbl = r
        while lbl in seen:
            lbl += "_"
        seen.add(lbl)
        labels.append(lbl)
    return labels


def _option_label(name: str, vid: str) -> str:
    """쿠팡 노출명 "{제품명}, {옵션1}, {옵션2}" 에서 **옵션 부분만**(첫 콤마 뒤) 추출(항목#2 2026-09-27).

    블록명=등록상품명+옵션라벨인데, 옵션라벨을 노출명 전체로 쓰면 "등록명 (등록명, 블랙, …)" 처럼 제품명이 반복된다.
    쿠팡 관례상 노출명 첫 콤마 앞=제목, 뒤=옵션·규격이므로 **콤마 뒤**를 라벨로. 콤마 없으면 원문(옵션정보 없음),
    빈값이면 vid 꼬리 4자리."""
    name = (name or "").strip()
    if not name:
        return vid[-4:]
    head, _, tail = name.partition(",")
    tail = tail.strip()
    return tail if tail else name


def _unique_labels(opts: list[OptionMetric]) -> list[str]:
    """옵션 라벨을 유일하게. 단일 옵션은 "" (상품 전체), 복수는 옵션명(빈/중복은 ID 보정)."""
    if len(opts) == 1:
        return [""]
    return _uniquify_labels([_option_label(o.option_name, o.option_id) for o in opts])


def _display_title(product_name: str, opts: list[OptionMetric]) -> str:
    """고객이 보는 전체 노출제목을 복원한다.

    리포트 '상품명'(product_name)은 짧게 잘려오는 경우가 있어(예: '…화로'로 '테이블' 누락),
    옵션명(option_name)의 **첫 콤마 앞 세그먼트**(= 제목, 그 뒤는 옵션·규격)를 후보로 삼아
    가장 긴 제목을 쓴다. 예: '…화로 테이블, 우드, 48cm' → '…화로 테이블'.
    """
    cands = [product_name]
    for o in opts:
        seg = (o.option_name or "").split(",")[0].strip()
        if seg:
            cands.append(seg)
    return max(cands, key=len)
