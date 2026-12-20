"""실행 모드·이어하기 판단·실행 전 동기화 점검(로그인·수집 없음).

pipeline.py 에서 분리(800줄 상한 D-068 · 행동 불변). pipeline 이 다시 import 해 `pipeline.X` 공개 API 를 그대로 유지한다.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from .input_list import InputList
from .pipeline_paths import _partial_path, _progress_path  # noqa: E402


def resumable_progress(out_dir: str | Path = "output") -> dict | None:
    """이어서 할 수 있는 진행 상태가 있으면 그 메타(dict)를, 없으면 None 반환.

    반환 예: {"date_from","date_to","started_at","done":[계정ID...]}. UI 팝업 문구에 사용.
    진행 엑셀과 상태파일이 **둘 다** 있어야 재개 가능으로 본다.
    """
    meta_path, xlsx_path = _progress_path(out_dir), _partial_path(out_dir)
    if not (meta_path.exists() and xlsx_path.exists()):
        return None
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(meta.get("done"), list):
        return None
    # 날짜 변경 시 처음부터 — 진행분이 **오늘 시작한 것**일 때만 재개 대상으로 인정한다.
    # (started_at 의 달력 날짜 != 오늘 → 어제 이전의 미완료 잔재이므로 이어쓰지 않고 새로 시작하게 None 반환.)
    started = str(meta.get("started_at", ""))[:10]   # 'YYYY-MM-DD'
    if started and started != datetime.now().strftime("%Y-%m-%d"):
        return None
    return meta


@dataclass
class RunPlan:
    """전체실행/판매수집 실행모드 결정 결과 — 플래그 + (재개면 덮은) 기간·날짜라벨 + 사용자 확인용 문구."""
    resume: bool
    carry: bool
    redo_today: bool
    date_from: str
    date_to: str
    mode_desc: str
    date_label: str


def plan_run_mode(newall: bool, redo: bool, meta: dict | None, master: bool,
                  date_from: str, date_to: str, date_label: str = "", designated: bool = False) -> RunPlan:
    """실행모드 결정(순수·오프라인 검증 가능) — app_qt/app.do_run_full 의 if/elif 사슬을 백엔드로 공통화.

    입력: newall(통계 전체 새로)·redo(오늘 것만 다시)·meta(resumable_progress 결과|None)·
    master(master_exists())·date_from/to(기본 기간)·date_label(기본 날짜라벨). 반환 RunPlan:
    resume/carry/redo_today 플래그 + (meta 있으면 그 기간으로 덮은) date_from/to + 확인 팝업용 mode_desc +
    (재개면 meta 의 date_label 로 복원한) date_label. ⚠ grow 는 UI마다 달라 여기서 안 다룬다.
    오늘 진행분(meta)의 날짜 칸이 이번 실행 칸(date_label)과 다르면 그 진행분은 이어받지 않는다(D-032 — 날짜 지정·당일·무인
    공통). designated=True(사용자가 날짜 칸을 직접 지정)는 안내 문구만 '지정 날짜 칸 채우기(빈 칸만)'로 다르다.
    **date_label 복원은 양쪽 UI 공통**(예전엔 app.py 만 처리해 app_qt 재개 시 오늘 컬럼으로 어긋나는 버그)."""
    resume = carry = redo_today = False
    if newall:
        mode_desc = "통계 전체 초기화(백업 후) — ⚠ 기존 통계 마스터는 백업 후 빈 통계로 새로(누적 시계열 끊김)"
    elif redo:
        if master:
            carry = redo_today = True
            mode_desc = f"오늘 것만 다시 수집 — 이번 칸({date_to} 판매) 초기화 후 전 계정 재수집(그 전 칸 유지·키워드 동결)"
        else:
            mode_desc = f"새 통계 시작(첫 실행 — 마스터 없음·구글시트 복원 불가), 기간 {date_from}~{date_to}"
    elif meta and meta.get("date_label") not in (None, "") and meta["date_label"] != date_label:
        # 오늘 시작했어도 **다른 날짜 칸**의 진행분은 이어받지 않는다 — 날짜 지정(2026-10-10)뿐 아니라 '당일'·18:00 무인도
        # (D-032 실측: 10-10 01:05 '10.09' 진행분을 같은 날 18:00 무인이 이어받아 10.10 칸이 안 생기고 수집도 안 됨)
        carry = master
        if not master:
            mode_desc = f"새 통계 시작(첫 실행 — 마스터 없음), 기간 {date_from}~{date_to}"
        elif designated:
            mode_desc = (f"지정 날짜({date_label}) 칸 채우기 — 빈 칸만(이미 수집된 계정·순위는 건너뜀), "
                         f"판매 {date_from}~{date_to}")
        else:
            mode_desc = (f"이번 칸({date_label} 판매) 추가 — 다른 날짜 칸({meta['date_label']}) 진행분은 이어받지 않음, "
                         f"판매 {date_from}~{date_to}")
    elif meta:
        resume = True
        carry = bool(meta.get("carry", False))
        date_from, date_to = meta["date_from"], meta["date_to"]
        date_label = meta.get("date_label") or date_label   # 재개 시 시작일 기준 라벨 고정(양쪽 UI 공통)
        mode_desc = f"이어서 하기 — 오늘 미완료분 이어서(완료 {len(meta['done'])}개 건너뜀), 기간 {date_from}~{date_to}"
    elif master:
        carry = True
        mode_desc = f"이어서 하기 — 이번 칸({date_to} 판매) 컬럼 추가(키워드 동결)"
    else:
        mode_desc = f"새 통계 시작(첫 실행 — 마스터 없음·구글시트 복원 불가), 기간 {date_from}~{date_to}"
    return RunPlan(resume, carry, redo_today, date_from, date_to, mode_desc, date_label)


def column_dates(label_iso: str) -> tuple[str, str, str]:
    """날짜 칸 하나의 (판매조회_from, 판매조회_to, 칸 라벨) — **칸 = 판매 기준일 = 그 날짜**(D-368: 11-20 00:10 실행이어도
    11.19 칸 = 11-19 판매 · 순위·재고는 실행 때 측정). '오늘' 실행(칸 = 실행일 전날 `run_day_column`)·'날짜 지정' 공통."""
    label = date.fromisoformat(label_iso).isoformat()
    return label, label, label


def run_title(keywords_off: bool) -> str:
    """확인 팝업/로그 제목(순수) — app_qt/app.do_run_full 공통. ①판매수집 vs 전체실행 × 반자동 여부."""
    return "① 판매수집(반자동)" if keywords_off else "전체 실행(① 반자동 로그인)"


def run_log_labels(keywords_off: bool, resume: bool, redo_today: bool, carry: bool) -> tuple[str, str]:
    """실행 로그용 (모드표기, 단계표기) 문자열(순수) — app_qt/app.do_run_full 공통(중복 제거).

    mode_txt=이어서/오늘다시/이어쓰기/새통계, stage_txt=①판매수집 단독 표기(전체실행은 빈 문자열)."""
    mode_txt = ("오늘다시 " if redo_today else "이어서 ") if (resume or redo_today) else \
               ("통계이어쓰기 " if carry else "새통계 ")
    stage_txt = " · ①판매수집(키워드·순위 없음)" if keywords_off else ""
    return mode_txt, stage_txt


def preflight_sync_check(wb, input_list: InputList, log) -> dict:
    """작업 시작 전 **관리대장↔결과 대조**(비변경 진단, 항목②③ 소유자 2026-09-25).

    실제 정리(일원화 ⑤·삭제 ⑥·판매중지 ⑦)를 하기 **전에**, 관리대장과 결과 워크북의 불일치를 `[SYNC]` 로그로
    미리 보여준다(담당자가 무엇이 바뀔지 예고받음). 아무것도 바꾸지 않는다(읽기 전용). 반환=집계 dict(테스트용).

    검사: ①대장 O/결과 X(신규·미수집) ②결과 O/대장 X(삭제 예정 ⑥) ③사업자명 변경(계정ID 동일·시트명≠대장,
    일원화 예정 ⑤) ④취소선 제외(관리대장에서 뺀 항목). 불일치 판정 기준 = **관리대장**(소유자 결정)."""
    summary = _preflight_summary(wb, input_list)
    _log_preflight(log, summary)
    return summary


def _preflight_summary(wb, input_list: InputList) -> dict:
    """관리대장↔결과 불일치 집계(읽기 전용) — 신규/삭제예정/이름변경/취소선."""
    led_biz = {a.account_id: a.label for a in input_list.accounts if a.account_id}
    led_ids = input_list.ledger_account_ids or set(led_biz)
    res: dict[str, str] = {}                       # 결과 워크북의 계정ID → 사업자 시트명
    for biz in wb.account_sheets():
        for aid in (wb.account_ids_of(biz) or []):
            res.setdefault(aid, biz)
    new_ids = sorted(a for a in led_ids if a and a not in res)                  # 대장 O / 결과 X
    gone_ids = sorted(a for a in res if led_ids and a not in led_ids)           # 결과 O / 대장 X(삭제 예정)
    renamed = sorted((res[a], led_biz[a], a) for a in res                       # 사업자명 변경(일원화 예정)
                     if a in led_biz and res[a].strip() != (led_biz[a] or "").strip())
    return {"new": new_ids, "gone": gone_ids, "renamed": renamed, "struck": list(input_list.struck)}


def _log_preflight(log, summary: dict) -> None:
    """preflight 집계를 [SYNC] 로그로 출력(읽기 전용·아무것도 안 바꿈)."""
    new_ids, gone_ids = summary["new"], summary["gone"]
    renamed, struck = summary["renamed"], summary["struck"]
    if not (new_ids or gone_ids or renamed or struck):
        log("== [SYNC] 관리대장↔결과 일치(신규·삭제·이름변경·취소선 없음) ==")
        return
    log(f"== [SYNC] 관리대장↔결과 대조: 신규 {len(new_ids)}·삭제예정 {len(gone_ids)}·"
        f"이름변경 {len(renamed)}·취소선 {len(struck)} (실제 정리는 수집 후) ==")
    if new_ids:
        log(f"  [SYNC] 대장O·결과X(신규/미수집) {len(new_ids)}: {new_ids[:8]}{'…' if len(new_ids) > 8 else ''}")
    if gone_ids:
        log(f"  [SYNC] 결과O·대장X(삭제 예정, 관리대장 기준) {len(gone_ids)}: "
            f"{gone_ids[:8]}{'…' if len(gone_ids) > 8 else ''}")
    for old_biz, new_biz, aid in renamed[:8]:
        log(f"  [SYNC] 사업자명 변경(일원화 예정): '{old_biz}' → '{new_biz}' (계정ID {aid})")
    if struck:
        log(f"  [SYNC] 관리대장 취소선 제외 {len(struck)}: {struck[:5]}{'…' if len(struck) > 5 else ''}")
