"""PC 공용 로그인 간격 + 정산 로그인 차단 뒤 쉼 — D-465(소유자 2026-12-14 18:19).

- 판매 수집(①)·노출·방문자 아침 보충·정산 받기·셀독전환자 로그인이 **PC 전체에서 '마지막 비번 제출 시각' 하나를 함께 보고**
  실제 ID/비번 제출 사이 config.LOGIN_PACE_MIN_SEC~MAX_SEC(무작위) 간격을 지킨다. 대기는 **실제 비번 제출 직전**에만
  (`pipeline_sales._fresh_login`·`_semi_retry_login` — 세션이 살아 있는 계정은 제출이 없어 대기도 없음).
- 정산 받기에서 로그인 차단(Akamai Access Denied)이 나면 '쉼 끝 = 지금 + config.LOGIN_SETTLE_REST_SEC(600초)'을 기록하고,
  **정산 받기만** 다음 비번 제출 전 그때까지 쉰다(`settle_scope` 안). ①·아침 보충은 쉼을 기록하지도 따르지도 않는다(D-029 그대로).
  정산 회차 끝(until) 전에 차례가 오지 않으면 기다리지 않고 PaceStop → 정산이 기존 '멈춤 시각 지남' 흐름으로 멈춘다.

상태 파일 = `%LOCALAPPDATA%\\coupang-analytics\\login_pace.json`(credstore·run_checks PC 전체 잠금 D-377 과 같은 곳 — 앱 폴더·
작업 폴더와 상관없이 PC 하나에 하나) {last_submit: 마지막(예약한) 제출 시각 epoch, rest_until: 정산 쉼 끝 epoch}.
여러 프로세스가 같이 쓰므로 OS 파일 잠금(registry_lock) 안에서 읽고 → 내 차례를 예약해 쓰고 → 잠금을 놓은 뒤 기다린다
(두 프로세스가 같은 시각을 보고 동시에 제출하지 않게). 파일을 못 읽거나 못 쓰면 ⚠ 로그 뒤 이 프로세스 안 기록으로만 간격을 지킨다.
"""
from __future__ import annotations

import json
import os
import random
import time
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path

from . import config
from .registry_lock import RegistryLockError, registry_lock

FILE_NAME = "login_pace.json"
LOCK_WAIT_SEC = 10.0          # 다른 프로세스가 상태 파일을 읽고 쓰는 동안(밀리초) 기다리는 최대 시간
TAG = "[로그인 간격]"
REST_TAG = "[로그인 쉼]"


class PaceStop(Exception):
    """정산 회차 끝(until) 전에 로그인 차례(간격·쉼 끝)가 오지 않음 — 기다리지 않고 멈춤(제출 안 함·차례 예약 안 함)."""


def default_path() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or str(Path.home())) / "coupang-analytics" / FILE_NAME


def _hms(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%H:%M:%S")


class Pacer:
    """한 프로세스의 로그인 간격 관리자. 같은 path 를 쓰는 다른 Pacer(다른 프로세스)와 제출 시각을 함께 본다."""

    def __init__(self, path=None, *, clock=time.time, sleep=time.sleep, rand=random.uniform):
        self.path = Path(path) if path else default_path()
        self.lock_path = self.path.with_suffix(".lock")
        self.clock, self.sleep, self.rand = clock, sleep, rand
        self._last = 0.0      # 이 프로세스 안 마지막(예약) 제출 — 파일을 못 쓸 때 간격 기준
        self._rest = 0.0      # 이 프로세스가 기록한 정산 쉼 끝 — 파일을 못 쓸 때 쉼 기준

    # ── 상태 파일 ──
    def _read(self) -> dict:
        if not self.path.exists():
            return {}
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError(f"상태 파일 형식이 아님({type(data).__name__})")
        return data

    def _write(self, data: dict) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.path)

    def _update(self, fn):
        """잠금 안에서 읽기 → fn(state) 가 state 를 고치고 값 반환 → 쓰기. 실패는 호출부가 ⚠ 로그."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with registry_lock(self.lock_path, wait_sec=LOCK_WAIT_SEC):
            st = self._read()
            out = fn(st)
            self._write(st)
            return out

    def _warn(self, log, what: str, exc: Exception) -> None:
        log(f"  {TAG} ⚠ PC 공용 기록({self.path}) {what} 실패 — 이 프로세스 안에서만 간격·쉼을 지킴 · "
            f"{exc.__class__.__name__}: {str(exc)[:80]}")

    # ── 정산 쉼 ──
    def start_rest(self, log, who: str = "정산") -> float:
        """정산 로그인 차단 → 쉼 끝 = 지금 + LOGIN_SETTLE_REST_SEC 기록(이미 더 늦은 쉼이 있으면 그대로). 쉼 끝 epoch 반환."""
        end = self.clock() + config.LOGIN_SETTLE_REST_SEC

        def put(st):
            st["rest_until"] = max(float(st.get("rest_until") or 0), end)
            return st["rest_until"]
        try:
            end = self._update(put)
        except (OSError, ValueError, RegistryLockError) as exc:
            self._warn(log, "쓰기", exc)
        self._rest = max(self._rest, end)
        log(f"  {REST_TAG} {who} 로그인 차단 → {config.LOGIN_SETTLE_REST_SEC // 60:.0f}분 쉼(끝 {_hms(end)}) — "
            "정산 받기는 그때까지 새 로그인 제출 안 함(세션 살아 있는 계정은 계속)")
        return end

    def _rest_end(self, log) -> float:
        try:
            with registry_lock(self.lock_path, wait_sec=LOCK_WAIT_SEC):
                st = self._read()
            return max(float(st.get("rest_until") or 0), self._rest)
        except (OSError, ValueError, RegistryLockError) as exc:
            self._warn(log, "읽기", exc)
            return self._rest

    # ── 제출 직전 ──
    def before_submit(self, log, *, rest: bool = False, until: datetime | None = None) -> float:
        """실제 비번 제출 직전 — (rest=True 면 정산 쉼 끝까지) + PC 공용 마지막 제출 + 무작위 간격까지 기다리고 그 시각을
        내 차례로 예약. until 이 있고 차례가 그 뒤면 기다리지 않고 PaceStop. 반환 = 기다린 초."""
        stop = until.timestamp() if until is not None else None
        waited = 0.0
        if rest:
            waited += self._wait_rest(log, stop)
        gap = self.rand(config.LOGIN_PACE_MIN_SEC, config.LOGIN_PACE_MAX_SEC)
        now = self.clock()

        def reserve(st):
            at = max(now, float(st.get("last_submit") or 0) + gap, self._last + gap)
            if stop is not None and at > max(now, stop):
                raise PaceStop(f"{TAG} 다음 로그인 차례({_hms(at)})가 멈춤 시각({_hms(stop)}) 뒤 — 기다리지 않음")
            st["last_submit"] = at
            return at
        try:
            at = self._update(reserve)
        except (OSError, ValueError, RegistryLockError) as exc:
            self._warn(log, "읽기/쓰기", exc)
            at = reserve({})                     # 이 프로세스 안 마지막 제출(self._last)만 기준
        self._last = at
        wait = at - now
        if wait > 0:
            log(f"  {TAG} 다음 로그인까지 {wait:.0f}초 대기(PC 공용 · 끝 {_hms(at)})")
            self.sleep(wait)
            waited += wait
        return waited

    def _wait_rest(self, log, stop) -> float:
        """정산 쉼 끝까지 기다림(쉼 중 다른 정산 차단으로 늘어나면 다시 봄). 쉼 끝이 until 뒤면 PaceStop."""
        waited = 0.0
        while True:
            end, now = self._rest_end(log), self.clock()
            if end <= now:
                if waited:
                    log(f"  {REST_TAG} 쉼 끝 — 로그인 계속")
                return waited
            if stop is not None and end > stop:
                raise PaceStop(f"{REST_TAG} 정산 쉼 끝({_hms(end)})이 멈춤 시각({_hms(stop)}) 뒤 — 기다리지 않음")
            log(f"  {REST_TAG} 정산 로그인 차단 쉼 중 — 쉼 끝({_hms(end)})까지 {end - now:.0f}초 대기")
            self.sleep(end - now)
            waited += end - now


# ── 프로세스 기본 Pacer · 정산 범위 ──
_PACER: Pacer | None = None
_SCOPE: ContextVar = ContextVar("login_pace_scope", default=None)   # 정산 받기 안 = (until,) · 밖 = None


def pacer() -> Pacer:
    global _PACER
    if _PACER is None:
        _PACER = Pacer()
    return _PACER


def use(p: Pacer | None) -> Pacer | None:
    """기본 Pacer 바꾸기(시험 = 임시 파일·가짜 시계) → 이전 값 반환."""
    global _PACER
    old, _PACER = _PACER, p
    return old


@contextmanager
def settle_scope(until: datetime | None = None):
    """정산 받기 로그인 — 이 안의 비번 제출은 정산 쉼을 지키고 until(회차 끝) 뒤로는 기다리지 않음."""
    tok = _SCOPE.set((until,))
    try:
        yield
    finally:
        _SCOPE.reset(tok)


def before_submit(log) -> float:
    """제출 직전 훅(pipeline_sales). 정산 범위면 쉼·until 적용, 아니면(①·아침 보충·셀독전환자) 공용 간격만."""
    scope = _SCOPE.get()
    if scope is None:
        return pacer().before_submit(log)
    return pacer().before_submit(log, rest=True, until=scope[0])


def start_settle_rest(log) -> float:
    return pacer().start_rest(log, "정산")
