"""진행 로그 칸(Qt 믹스인) — 탭별 로그·파일 기록·복사.

app_qt.py 에서 분리(800줄 상한 D-068 · 행동 불변). app_qt.App 이 상속한다(self 의 속성·도우미는 App 과 다른 믹스인이 제공 · 이 모듈은 app_qt 를 import 하지 않음).
"""
from __future__ import annotations

import contextlib
import html
import threading

from PySide6 import QtWidgets

from coupang_analytics import config
from app_config_qt import _cfg_save_shared


_LOG_COLORS = {"ok": "#4ade80", "err": "#f87171", "warn": "#fbbf24", "head": "#60a5fa", "": "#e2e8f0"}
_LOG_ALL = -1   # 진행 로그 줄의 주인 탭 = 모든 탭(앱 시작 때 줄 · 어느 탭 작업도 아님 — 소유자 2026-11-12 T-19)


class LogPanelMixin:
    def _log_panel(self):
        w = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(w)
        v.setContentsMargins(10, 4, 10, 10)
        v.setSpacing(4)
        bar = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("진행 로그")
        title.setObjectName("logTitle")
        bar.addWidget(title)
        cp = QtWidgets.QPushButton("복사")
        cp.clicked.connect(self.copy_log)
        cl = QtWidgets.QPushButton("지우기")
        cl.clicked.connect(self._clear_log)
        bar.addWidget(cp)
        bar.addWidget(cl)
        bar.addStretch(1)
        v.addLayout(bar)
        # 탭마다 로그창 하나(T-19 · 소유자 2026-11-12 "탭을 바꾸면 그 탭의 로그만") — 지금 탭 것만 보인다.
        self._log_stack = QtWidgets.QStackedWidget()
        self._log_consoles = [self._new_log_console() for _ in range(self.tabs.count())]
        for c in self._log_consoles:
            self._log_stack.addWidget(c)
        self.log_console = self._log_consoles[0]   # 지금 탭의 로그창(탭 바꿀 때 _on_tab_changed 가 바꿈)
        v.addWidget(self._log_stack, 1)
        return w

    @staticmethod
    def _new_log_console():
        c = QtWidgets.QTextEdit()
        c.setObjectName("logConsole")
        c.setReadOnly(True)
        # 24/365 상시가동 메모리 잠식 방지: 콘솔은 최근 N줄만 유지(오래된 줄 자동 폐기).
        # 전체 이력은 파일 미러(run_log_*.log)에 남으므로 화면 상한이 데이터 손실은 아니다.
        c.document().setMaximumBlockCount(config.UI_LOG_MAX_LINES)
        return c

    def _clear_log(self):
        """지우기 = 지금 탭 로그만(다른 탭·로그 파일은 그대로)."""
        self.log_console.clear()

    # ── 로그(스레드 안전) ─────────────────────────────────────
    @staticmethod
    def _log_tag(msg: str) -> str:
        if msg.startswith("==") or "====" in msg:
            return "head"
        if "오류" in msg or "실패" in msg or "차단" in msg or "[오류]" in msg:
            return "err"
        if "✅" in msg or "완료" in msg or "성공" in msg or "통과" in msg or "저장됨" in msg:
            return "ok"
        if "⚠" in msg or "경고" in msg or "미완료" in msg or "건너뜀" in msg or "데이터 없음" in msg:
            return "warn"
        return ""

    def _save_shared(self, key: str, value: str) -> None:
        _cfg_save_shared(key, value)

    def log(self, msg: str, *, page=None):
        """진행 로그 한 줄 — 어느 스레드에서 불려도 GUI 스레드로 전달. page = 주인 탭 화면(GUI 스레드에서만·
        타이머처럼 지금 탭과 무관한 줄용). 없으면 _log_owner_now 규칙으로 주인 탭을 정한다."""
        owner = self.tabs.indexOf(page) if page is not None else self._log_owner_now()
        self.log_signal.emit(msg, owner)

    def log_all(self, msg: str):
        """모든 탭에 보이는 줄(앱 시작 때 줄 — 소유자 2026-11-12)."""
        self.log_signal.emit(msg, _LOG_ALL)

    def _log_owner_now(self) -> int:
        """이 줄의 주인 탭: 표식(작업 스레드·작업 끝 처리·시작 구간) → 화면 스레드면 지금 탭 →
        표식 없는 하위 스레드면 가장 늦게 시작해 도는 작업의 탭 → 없으면 모든 탭."""
        owner = getattr(self._log_local, "owner", None)
        if owner is not None:
            return owner
        if threading.current_thread() is threading.main_thread():
            return self.tabs.currentIndex()
        running = list(self._bg_owners.values())
        return running[-1] if running else _LOG_ALL

    @contextlib.contextmanager
    def _log_owner(self, owner):
        """이 구간(이 스레드)의 줄 주인 탭을 owner 로(None = 그대로)."""
        prev = getattr(self._log_local, "owner", None)
        if owner is not None:
            self._log_local.owner = owner
        try:
            yield
        finally:
            self._log_local.owner = prev

    def _append_log(self, msg: str, owner: int = _LOG_ALL):
        color = _LOG_COLORS.get(self._log_tag(msg), "#e2e8f0")
        ts = config.log_ts()   # 표준 포맷 'YYYY-MM-DD HH:MM:SS.mmm'(config.format_log 과 동일 규칙)
        stamp = html.escape(f"[{ts}] ")
        safe = html.escape(msg).replace(" ", "&nbsp;")
        line = f'<span style="color:#64748b">{stamp}</span><span style="color:{color}">{safe}</span>'
        cons = self._log_consoles
        for c in (cons if not 0 <= owner < len(cons) else [cons[owner]]):
            # 사용자가 위로 스크롤해 과거 로그를 보는 중이면 새 줄이 와도 맨 아래로 끌어내리지 않는다
            # (맨 아래에 있을 때만 따라 내려감 = 자동 팔로우). 이래야 로그 스크롤이 실제로 작동한다.
            sb = c.verticalScrollBar()
            at_bottom = sb.value() >= sb.maximum() - 4
            c.append(line)
            if at_bottom:
                sb.setValue(sb.maximum())
        self._rotate_log_if_big()   # 상시가동 시 로그 파일 무한 증가(디스크) 방지 — 상한 넘으면 .1 로 회전
        with open(self._log_path, "a", encoding="utf-8") as fh:  # 파일 미러(실시간 tail용)
            fh.write(f"[{ts}] {msg}\n")

    def _rotate_log_if_big(self) -> None:
        """로그 파일이 상한(config.UI_LOG_FILE_MAX_BYTES)을 넘으면 `.1` 로 회전(직전 1세대 보관).

        stat() 부담을 줄이려 수십 줄마다 한 번만 확인한다. 회전 실패는 로깅을 막지 않는다(무해).
        """
        self._log_writes = getattr(self, "_log_writes", 0) + 1
        if self._log_writes % 50:
            return
        try:
            if self._log_path.exists() and self._log_path.stat().st_size > config.UI_LOG_FILE_MAX_BYTES:
                self._log_path.replace(self._log_path.with_suffix(".log.1"))
        except OSError:
            pass

    def copy_log(self):
        """복사 = **지금 탭 로그만**(소유자 2026-11-12 T-19) — 탭마다 최근 config.UI_LOG_MAX_LINES 줄까지.
        모든 탭의 전체 기록은 실행 로그 파일(run_log_*.log · 회전 시 .log.1)에 그대로 남는다."""
        text = self.log_console.toPlainText()
        QtWidgets.QApplication.clipboard().setText(text)
        self.log(f"[로그] 이 탭 로그 복사됨 — {len(text.splitlines())}줄 (클립보드 · 모든 탭 전체 기록 = {self._log_path})")

    def _update_log_visibility(self):
        """진행 로그창 표시 규칙 — 첫 실행 전엔 숨김. 이후엔 표시하되, **설정 탭에서 유휴 상태면 숨김**
        (설정 탭의 실행이 도는 동안은 예외로 표시해 원장 반영·연결확인 결과를 볼 수 있게)."""
        panel = getattr(self, "log_panel", None)
        if panel is None:
            return
        on_settings = self.tabs.currentIndex() == 0
        visible = self._log_activated and (self._bg_active > 0 or not on_settings or self._settings_hold)
        panel.setVisible(visible)
        if visible and not self._log_sized:     # 첫 표시: 탭 ~400px, 나머지 로그
            self._log_sized = True
            total = max(self._splitter.height(), 600)
            self._splitter.setSizes([min(400, total // 2), total - min(400, total // 2)])
