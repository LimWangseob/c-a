"""앱 설정 저장·내보내기·가져오기 — config.json·레지스트리 동기화와 설정 키 이름.

app_qt.py 에서 분리(800줄 상한 D-068 · 행동 불변).
"""
from __future__ import annotations

import json
from pathlib import Path

from PySide6 import QtCore

from coupang_analytics import appconfig
from coupang_analytics.contractor_sheet import KEY_URL as KEY_CONTRACTOR_URL
from coupang_analytics import holiday_source
import registry_ui
from stock_panel_qt import KEY_STOCK_URL


# 설정 탭 '구글 시트 연동' 카드의 링크 5개 — 종류 → (설정 키, 화면 이름). 링크 입력은 **설정 탭에서만**
# (2026-10-03 소유자: 흩어진 설정 일원화 — 9/29 에 정산 탭으로 옮겼던 재고현황·원장 링크칸을 다시 설정으로).
_GS_LINKS = {
    "input": ("gsheet/input_url", "관리대장(입력)"),
    "output": ("gsheet/output_url", "결과(출력)"),
    "stock": (KEY_STOCK_URL, "재고현황(회사 재고)"),
    "registry": (registry_ui.KEY_URL, "셀독계정상품이력관리원장"),
    "contractor": (KEY_CONTRACTOR_URL, "셀독 계약자별 상품 현황"),   # 매일 06:00 통째 덮어씀(D-358 ⑩ 안1 · D-361)
}


# ── 설정 이식(배포 패키지 무설정용) — 이 PC 설정을 내보내고, 새 PC에서 가져와 자동 적용 ──────
# 담는 값: QSettings(구글시트 링크·입력소스) + credstore 키 4개(네이버·OpenAI·구글SA·공휴일).
# ⚠ 내보낸 파일은 **평문**(API/SA 키 포함) → 배포 zip 안에서만·설치 시 즉시 이 PC용 암호화(DPAPI) 후 삭제.
# 계정 비밀번호는 담지 않는다(관리대장 '비밀번호' 컬럼에서 매 실행 자동 로드).
_KEY_RANK_MIN, _KEY_RANK_MAX = "rank/nav_delay_min", "rank/nav_delay_max"   # 순위 검색 간격(초·정수)
_EXPORT_QKEYS = ("gsheet/input_url", "gsheet/output_url", "input/source", "registry/url", "stock/url", KEY_CONTRACTOR_URL,
                 _KEY_RANK_MIN, _KEY_RANK_MAX)
_EXPORT_CREDS = ("__naver__", "__openai__", "__gsheet_sa__", holiday_source.CRED_KEY)
# config.json(보존 폴더)에 두는 **공유 설정** 키 — 무인/양쪽 UI 공통(구글시트 링크·입력소스·마지막 입력파일).
# dir/*(마지막 폴더)는 per-PC UI 편의라 레지스트리에만 둔다.
_CONFIG_SHARED_KEYS = ("gsheet/input_url", "gsheet/output_url", "input/source", "file/input", "registry/url",
                       "stock/url", KEY_CONTRACTOR_URL, _KEY_RANK_MIN, _KEY_RANK_MAX)


def _cfg_save_shared(key: str, value: str) -> None:
    """공유 설정을 **config.json + 레지스트리** 양쪽에 저장(파일이 권위·레지스트리는 호환 병행)."""
    try:
        appconfig.set(key, value)
    except Exception:
        pass
    st = QtCore.QSettings("coupang-analytics", "ui")
    st.setValue(key, value)
    st.sync()   # 즉시 디스크 flush — config.json 이 지워져도(재빌드 등) QSettings 가 최신값 보존(2026-10-05)


def _sync_config_and_registry() -> None:
    """시작 시 1회: **config.json(보존 폴더)** 을 설정 권위로 삼아 레지스트리와 맞춘다.

    - config.json 이 있으면 그 값을 레지스트리에 반영(파일 편집·다른 PC 이식이 그대로 먹히게).
    - 없으면 레지스트리의 공유 키로 config.json 을 만든다(기존 사용자 자동 이관 + 루트 표식 생성).
    UI(설정 카드)·무인 자동로드가 읽는 QSettings 를 config.json 과 일치시켜, 읽기 코드는 그대로 둔다."""
    st = QtCore.QSettings("coupang-analytics", "ui")
    cfg = appconfig.load()
    if cfg:
        for k, v in cfg.items():
            if isinstance(v, str) and v:
                st.setValue(k, v)
        st.sync()
    else:
        seed = {}
        for k in _CONFIG_SHARED_KEYS:
            v = st.value(k, "", type=str)
            if v:
                seed[k] = v
        appconfig.update(seed) if seed else appconfig.ensure_exists()


def _export_settings(path: str) -> None:
    """이 PC의 설정(구글시트 링크·입력소스 + API/SA 키)을 평문 JSON 으로 내보낸다(배포 패키지 동봉용).

    설치 스크립트(install.ps1)가 이 파일의 qsettings 로 새 PC **프로젝트 루트에 config.json** 을 만들고
    (비밀 아님), 키는 credstore 로 암호화 이식한다."""
    from coupang_analytics.credstore import CredStore
    st = QtCore.QSettings("coupang-analytics", "ui")
    cs = CredStore()
    data = {"qsettings": {}, "credstore": {}}
    for k in _EXPORT_QKEYS:
        v = appconfig.get(k, "") or st.value(k, "", type=str)   # config.json 우선(없으면 레지스트리)
        if v:
            data["qsettings"][k] = v
    for k in _EXPORT_CREDS:
        v = cs.get_password(k)
        if v:
            data["credstore"][k] = v
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    # config.json(비밀 아님)은 설치 스크립트(install.ps1)가 이 파일의 qsettings 로 **루트에** 만든다
    # (onedir 안에 config.json 을 두면 가짜 루트 표식이 되므로 여기선 만들지 않는다).
    print(f"[설정 내보내기] {path} - 링크/소스 {len(data['qsettings'])}개, 키 {len(data['credstore'])}개(평문·배포 zip 전용)")


def _import_settings(path: str) -> None:
    """새 PC에서 내보낸 설정을 가져와 **이 PC 전용 암호화(DPAPI)** 로 저장하고 평문 파일을 삭제한다(무설정 설치)."""
    from coupang_analytics.credstore import CredStore
    p = Path(path)
    if not p.exists():
        print(f"[설정 가져오기] 설정 파일 없음(건너뜀): {path}")
        return
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"[설정 가져오기] [주의] 설정 파일을 읽지 못함(건너뜀): {exc}")
        return
    st = QtCore.QSettings("coupang-analytics", "ui")
    qs = data.get("qsettings") or {}
    # 운용 PC 재배포(업데이트) 때 **이미 저장된 값(config.json)은 보존** — 패키지의 옛 링크로 덮어쓰지 않는다.
    # (소유자 2026-10-07: 재배포마다 구글시트 URL 이 과거 값으로 초기화돼 매번 재설정하던 문제 근본 수정.)
    imported = [k for k, v in qs.items() if not appconfig.get(k, "")]
    for k in imported:
        st.setValue(k, qs[k])
    st.sync()
    appconfig.update({k: qs[k] for k in imported if isinstance(qs[k], str)})   # config.json(보존 폴더)에도 이식
    kept = [k for k in qs if k not in imported]
    cs = CredStore()
    n = 0
    for k, v in (data.get("credstore") or {}).items():
        try:
            cs.set_password(k, v); n += 1
        except Exception as exc:
            print(f"[설정 가져오기] [주의] 키 저장 실패({k}): {exc}")
    try:
        p.unlink()               # 평문 설정 파일 즉시 삭제(이 PC엔 암호화본만 남김)
        deleted = "평문 파일 삭제함"
    except OSError:
        deleted = "[주의] 평문 파일 삭제 실패-수동 삭제 필요"
    print(f"[설정 가져오기] 완료 - 링크/소스 이식 {len(imported)}개·기존 보존 {len(kept)}개, "
          f"키 {n}개 이 PC용 암호화 저장, {deleted}")
