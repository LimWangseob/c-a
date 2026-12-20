"""앱 화면 모양 — 스타일시트와 체크 표시 그림.

app_qt.py 에서 분리(800줄 상한 D-068 · 행동 불변).
"""
from __future__ import annotations

from pathlib import Path

from PySide6 import QtCore, QtGui


# ── Windows 11 Fluent 스타일시트 (둥근 모서리·플랫·악센트) ──────────────────
_QSS = """
* { font-family: 'Segoe UI'; font-size: 13px; color: #0f172a; }
QMainWindow, QWidget { background: #e3e9f1; }
QLabel, QRadioButton, QCheckBox { background: transparent; }

/* 헤더 배너 — 틸(teal) 그라데이션 */
#header { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0f766e, stop:1 #14b8a6); }
#headerTitle { color: #ffffff; font-size: 19px; font-weight: 700; }
#headerSub { color: #d1f2ec; font-size: 12px; }

/* 탭 = Win11 탐색기: 둥근 상단, 선택탭 흰색, 비선택 투명, 호버 연회색 */
QTabWidget::pane { border: none; background: #e3e9f1; top: -1px; }
QTabBar { background: #cdd8e6; qproperty-drawBase: 0; }
QTabBar::tab {
    background: transparent; color: #44546a; padding: 11px 24px; margin: 6px 3px 0 3px;
    border-top-left-radius: 10px; border-top-right-radius: 10px; min-width: 60px;
}
QTabBar::tab:hover { background: #bcc9db; }
QTabBar::tab:selected { background: #ffffff; color: #0f172a; font-weight: 600; }

/* 카드(구획) — 얇은 연한 테두리, 플랫 */
QGroupBox {
    background: #ffffff; border: 1px solid #e5e9f0; border-radius: 10px;
    margin-top: 14px; padding: 12px;
}
QGroupBox::title {
    subcontrol-origin: margin; left: 14px; padding: 3px 12px;
    background: #ccfbf1; color: #0f766e; border-radius: 7px; font-weight: 700; font-size: 13px;
}
QLabel#muted { color: #64748b; }

/* 버튼 — 플랫 둥근, 호버 연회색 */
QPushButton {
    background: #f1f5f9; border: 1px solid #e2e8f0; border-radius: 8px;
    padding: 8px 14px; color: #0f172a;
}
QPushButton:hover { background: #e7edf4; }
QPushButton:pressed { background: #dbe3ec; }
QPushButton:disabled { color: #9aa7b6; background: #f3f5f8; }
/* 주요(악센트) 버튼 */
QPushButton#accent {
    background: #0d9488; border: 1px solid #0d9488; color: #ffffff; font-weight: 700; padding: 9px 18px;
}
QPushButton#accent:hover { background: #0f766e; }
QPushButton#accent:pressed { background: #115e59; }
QPushButton#accent:disabled { background: #9fd8d1; border-color: #9fd8d1; }

/* 입력창 — 둥근 테두리, 포커스 파랑 */
QLineEdit, QComboBox {
    background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 6px 10px;
    selection-background-color: #0d9488; selection-color: #ffffff;
}
QLineEdit:focus, QComboBox:focus { border: 1px solid #0d9488; }
QLineEdit:disabled { background: #f3f5f8; color: #9aa7b6; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView {
    background: #ffffff; border: 1px solid #e2e8f0; selection-background-color: #ccfbf1;
    selection-color: #0f172a; outline: none;
}

/* 목록(표) — Win11 리스트 */
QTableWidget {
    background: #ffffff; border: 1px solid #e5e9f0; border-radius: 10px; gridline-color: #eef2f7;
    selection-background-color: #ccfbf1; selection-color: #0f172a; outline: none;
}
QHeaderView::section {
    background: #dbe3ee; color: #3f5069; border: none; border-right: 1px solid #eef2f7;
    padding: 8px 6px; font-weight: 700;
}
QTableWidget::item { padding: 4px 6px; }

/* 라디오 — 선택 시 파란 원 + 굵은 파란 글씨로 뚜렷하게 */
QRadioButton { background: transparent; padding: 4px; spacing: 8px; }
QRadioButton::indicator { width: 16px; height: 16px; border-radius: 9px;
    border: 2px solid #64748b; background: #ffffff; }
QRadioButton::indicator:hover { border: 2px solid #0d9488; }
QRadioButton::indicator:checked { border: 5px solid #0d9488; background: #ffffff; }
QRadioButton:checked { color: #0d9488; font-weight: 700; }

/* 체크박스 — 빈 네모(흰 바탕·회색 테두리), 선택 시 파란 채움 + 흰색 체크마크 */
QCheckBox { background: transparent; padding: 4px; spacing: 8px; }
QCheckBox::indicator { width: 18px; height: 18px; border-radius: 4px;
    border: 2px solid #9aa7b6; background: #ffffff; }
QCheckBox::indicator:hover { border: 2px solid #2563eb; }
QCheckBox::indicator:checked { border: 2px solid #2563eb; background: #2563eb; image: url(__CHECK_ICON__); }
QCheckBox:checked { color: #1f2937; font-weight: 600; }

/* 스크롤바 — Win11 얇은 스타일 */
QScrollBar:vertical { background: transparent; width: 12px; margin: 2px; }
QScrollBar::handle:vertical { background: #cbd5e1; border-radius: 5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #64748b; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QScrollBar:horizontal { background: transparent; height: 12px; margin: 2px; }
QScrollBar::handle:horizontal { background: #cbd5e1; border-radius: 5px; min-width: 30px; }

/* 로그 콘솔 — 밝은 슬레이트 */
#logConsole {
    background: #2b3a4a; color: #f1f5f9; border: none; border-radius: 10px;
    font-family: 'Consolas','D2Coding',monospace; font-size: 13px; padding: 8px;
}
#logTitle { font-weight: 700; color: #1e293b; }
"""


def _check_icon_path() -> str:
    """흰색 체크마크 PNG를 임시폴더에 1회 생성하고 경로(슬래시)를 반환 — 체크박스 선택 시 표시 이미지.

    QSS는 data URI를 못 받으므로 런타임 생성 파일을 참조한다. 생성 실패 시 ""(파란 채움만·체크 없음).
    QApplication 생성 후(QPixmap 사용 가능) 호출할 것.
    """
    try:
        path = Path(QtCore.QDir.tempPath()) / "coupang_check.png"
        s = 18
        pm = QtGui.QPixmap(s, s)
        pm.fill(QtCore.Qt.transparent)
        p = QtGui.QPainter(pm)
        p.setRenderHint(QtGui.QPainter.Antialiasing, True)
        pen = QtGui.QPen(QtGui.QColor("#ffffff"))
        pen.setWidthF(2.2)
        pen.setCapStyle(QtCore.Qt.RoundCap)
        pen.setJoinStyle(QtCore.Qt.RoundJoin)
        p.setPen(pen)
        p.drawPolyline(QtGui.QPolygonF([QtCore.QPointF(4, 9.5), QtCore.QPointF(7.5, 13), QtCore.QPointF(14, 5)]))
        p.end()
        pm.save(str(path), "PNG")
        return str(path).replace("\\", "/")
    except Exception:
        return ""
