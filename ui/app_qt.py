"""쿠팡 애널리틱스 데스크톱 UI — PySide6(Qt) + Windows 11 Fluent 스타일(QSS).

화면 계층만 Qt로 재작성. 수집/로그인/키워드/순위 등 **백엔드 로직은 기존 모듈 그대로 호출**한다.
(Tkinter 버전 `ui/app.py`는 폴백으로 보존.)
- 실제 Win11 룩: 둥근 모서리·플랫 카드·흰 카드/슬레이트 캔버스·**틸 악센트 통일**·슬레이트 콘솔 로그.
- 브라우저/수집 작업은 백그라운드 스레드에서 실행하고, 로그·완료는 시그널로 GUI 스레드에 전달.
"""
from __future__ import annotations
import os
import sys
import threading
from datetime import datetime
from pathlib import Path

from PySide6 import QtCore, QtWidgets

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")   # T-113 D-346: openpyxl→numpy(OpenBLAS) 스레드 버퍼 약 700MB 커밋 방지 — numpy 를 부를 import 보다 먼저
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))   # ui/ 형제 모듈(registry_ui 등)
from coupang_analytics.apppaths import output_dir as app_output_dir, set_workdir  # noqa: E402
from coupang_analytics.app_process import (  # noqa: E402
    prepare_auto_start, remove_legacy_settlement_task, start_settlement_watch, start_transfer_settle)
from coupang_analytics import transfer_settle  # noqa: E402
from coupang_analytics.browser import find_chrome, reap_orphan_chrome  # noqa: E402
from coupang_analytics.credstore import CredStore  # noqa: E402
from coupang_analytics import run_result  # noqa: E402
from proxy_panel_qt import ProxyPanelMixin  # noqa: E402
from registry_panel_qt import RegistryPanelMixin  # noqa: E402
from settlement_status_panel_qt import SettlementStatusMixin  # noqa: E402
from stock_panel_qt import StockPanelMixin  # noqa: E402
from transfer_panel_qt import TransferPanelMixin  # noqa: E402
from shopmine_login_qt import ShopmineLoginMixin  # noqa: E402
from app_style_qt import _QSS, _check_icon_path  # noqa: E402
from app_config_qt import _export_settings, _import_settings, _sync_config_and_registry  # noqa: E402
from log_panel_qt import _LOG_ALL, LogPanelMixin  # noqa: E402
from settings_tab_qt import SettingsTabMixin  # noqa: E402
from sales_tab_qt import SalesTabMixin  # noqa: E402
from keyword_tab_qt import KeywordTabMixin  # noqa: E402
from images_tab_qt import ImagesTabMixin  # noqa: E402
from input_load_qt import InputLoadMixin  # noqa: E402
from run_tab_qt import RunTabMixin  # noqa: E402
from auto_run_qt import AutoRunMixin  # noqa: E402


class App(SettingsTabMixin, SalesTabMixin, KeywordTabMixin, ImagesTabMixin, LogPanelMixin, InputLoadMixin,
          RunTabMixin, AutoRunMixin, RegistryPanelMixin, StockPanelMixin, ProxyPanelMixin, SettlementStatusMixin,
          TransferPanelMixin, ShopmineLoginMixin, QtWidgets.QMainWindow):
    log_signal = QtCore.Signal(str, int)   # (줄, 주인 탭 번호 · _LOG_ALL = 모든 탭)
    finish_signal = QtCore.Signal(object, object, object, object, object)   # (btn, on_done, result, err, 작업 표식)
    gs_status_signal = QtCore.Signal(str, object, str)   # (_GS_LINKS 종류, 연결됨 True/False/None=미확인, 설명)

    def __init__(self, auto: bool = False):
        super().__init__()
        self.auto = auto            # 무인 자동 실행(--auto) 모드 — 팝업 없이 로그로, **완주 후에만 종료**(강제종료 없음)
        self.setWindowTitle("쿠팡 애널리틱스")
        self.input_list = None
        self.naver_creds = None
        self.ai_key = ""
        self.creds_store = CredStore()
        self.product_business: dict[str, str] = {}

        # 실시간 모니터링용 로그 파일 미러(GUI 콘솔과 동일 내용을 파일로도 기록).
        # **보존 폴더(프로젝트 루트)/output** 에 남긴다 — 실행 폴더가 바뀌어도 마스터·로그가 한 곳에 모이게.
        self._log_path = app_output_dir() / f"run_log_{datetime.now():%y%m%d_%H%M%S}.log"

        self.log_signal.connect(self._append_log)
        self.finish_signal.connect(self._on_finish)
        self.gs_status_signal.connect(self._set_gs_status)

        # 진행 로그 = 탭별(T-19): 줄마다 주인 탭을 정한다 — 버튼 작업은 시작한 탭(작업 스레드 표식·하위 스레드는
        # 도는 작업의 탭), 그 밖의 화면 줄은 지금 탭, 앱 시작 때 줄은 모든 탭.
        self._log_local = threading.local()
        self._bg_owners: dict[object, int] = {}   # 도는 작업 표식 → 주인 탭(시작 순서)
        self._build_ui()
        self._load_saved_secrets()
        with self._log_owner(_LOG_ALL):   # 시작 때 줄(입력 읽기) = 모든 탭 공통(소유자 2026-11-12)
            self._auto_load_input()     # 마지막 사용 입력 엑셀 자동 로드(무인 실행·재시작 후 즉시 실행 가능)
        if not auto:
            self._probe_gsheet_links()  # 구글시트 링크 4개 연결 상태를 뒤에서 확인해 라벨로(무인 실행은 생략)
        # 셀독 계약자별 상품 현황 = 매일 06:00 한 번(D-361) — 켜진 동안 1분마다 확인 · 06:00 뒤 켰으면 곧바로 그날 몫
        self._contractor_busy, self._contractor_warned, self._contractor_waited = False, "", ""
        self._contractor_retry_at = None   # 대장을 못 읽은 뒤 다시 읽을 시각(D-366 · 10분 간격)
        self._contractor_timer = QtCore.QTimer(self)
        self._contractor_timer.setInterval(60_000)
        self._contractor_timer.timeout.connect(self._contractor_tick)
        # 노출·방문자 아침 보충 = 매일 08:00 한 번(D-374 · traffic_morning) — 같은 1분 타이머 · 무인 앱은 끝낸 뒤 종료
        self._morning_busy, self._morning_hold, self._morning_said = False, False, ""
        self._morning_retry_at = None   # 대장을 못 읽은 뒤 다시 읽을 시각(10분 간격 · 계약자 현황과 같음)
        self._contractor_timer.timeout.connect(self._morning_tick)
        self._contractor_timer.timeout.connect(self._timelimit_tick)   # D-461 예약 작업 시간 제한 전 스스로 종료
        self._contractor_timer.start()
        QtCore.QTimer.singleShot(5000, self._contractor_tick)
        scr = self.screen().availableGeometry()
        # 최대 크기 = 화면(작업영역)으로 제한 — 창이 화면보다 커지지 않게.
        self.setMaximumSize(scr.width(), scr.height())
        # 자유롭게 좌우·상하로 줄일 수 있게 최소 크기는 작게(내용은 스크롤/줄바꿈으로 수용).
        self.setMinimumSize(min(720, scr.width()), min(480, scr.height()))
        # 시작 크기 = 화면 안에서 적당히(화면이 작으면 화면에 맞춤).
        self.resize(min(1100, scr.width()), min(900, scr.height()))

    # ── 레이아웃 ──────────────────────────────────────────────
    def _build_ui(self):
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        root = QtWidgets.QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._header())
        self.shopmine_alert = QtWidgets.QLabel()   # 샵마인 비밀번호 동기화 못 함 = 화면 위 빨간 안내(D-455 ③ · 되면 숨김)
        self.shopmine_alert.setWordWrap(True)
        self.shopmine_alert.setStyleSheet("color:#b91c1c; background:#FEE2E2; border:1px solid #FCA5A5;"
                                          "font-weight:700; padding:8px 14px;")
        self.shopmine_alert.setVisible(False)
        root.addWidget(self.shopmine_alert)
        self.tabs = QtWidgets.QTabWidget()
        # 탭 ↔ 진행 로그를 위아래 나눔막대(splitter)로 — 고정 높이(예전 360px)는 설정·정산 탭 하단을 잘랐다.
        # 로그가 숨으면 탭이 전체 높이를 쓰고, 로그가 보이면 처음 한 번 탭 ~400px·로그 나머지(사용자가 끌어 조절).
        self._splitter = QtWidgets.QSplitter(QtCore.Qt.Vertical)
        self._splitter.setChildrenCollapsible(False)
        self._splitter.addWidget(self.tabs)
        root.addWidget(self._splitter, 1)
        self.tabs.addTab(self._settings_tab(), "설정")
        self.tabs.addTab(self._sales_tab(), "판매 분석")   # 결과 엑셀에서 판매지표 조회(수집 아님)
        self.tabs.addTab(self._kw_tab(), "키워드 추천")
        self.tabs.addTab(self._rank_tab(), "순위 조회")
        self.tabs.addTab(self._images_tab(), "상세 이미지")
        self._collect_page = self._collect_tab()   # 무인 실행·재부팅 복구 화면(그 탭 로그에 남김 T-19)
        self.tabs.addTab(self._collect_page, "전체 실행")
        self.tabs.addTab(self._settlement_tab(), "정산")   # 회사재고 + 셀독계정상품이력관리원장 실행(링크는 설정 탭)
        self.tabs.addTab(self._transfer_tab(), "셀독전환 정산")   # 미정산 셀독전환자 로그인 확인(1단계·D-111)
        self.log_panel = self._log_panel()
        self._splitter.addWidget(self.log_panel)
        self._splitter.setStretchFactor(0, 0)
        self._splitter.setStretchFactor(1, 1)   # 창을 키우면 로그가 늘어남
        self._log_sized = False                 # 로그 첫 표시 때 한 번만 나눔 크기 지정
        # 진행 로그창 = **실행 버튼을 누른 뒤부터** 표시(소유자 2026-09-29). 처음(설정 화면)엔 숨김.
        # 설정 탭에서 유휴면 숨기되, 설정 탭의 실행(원장 반영·연결확인 등)이 도는 동안은 예외로 보인다.
        self._log_activated = False        # 첫 실행이 일어났는가(그 전엔 항상 숨김)
        self._bg_active = 0                # 현재 도는 백그라운드 작업 수(설정 탭 유휴 판정용)
        self._settings_hold = False        # 설정 탭에서 시작한 작업의 결과 로그를 탭을 떠날 때까지 유지
        self.log_panel.setVisible(False)
        self.tabs.currentChanged.connect(self._on_tab_changed)

    def _header(self):
        head = QtWidgets.QFrame()
        head.setObjectName("header")
        lay = QtWidgets.QVBoxLayout(head)
        lay.setContentsMargins(18, 14, 18, 14)
        lay.setSpacing(2)
        t = QtWidgets.QLabel("🛒  쿠팡 애널리틱스")
        t.setObjectName("headerTitle")
        s = QtWidgets.QLabel("계정별 상품 노출순위(PC·모바일)·판매지표 자동 수집 · AI 키워드 분석")
        s.setObjectName("headerSub")
        lay.addWidget(t)
        lay.addWidget(s)
        return head

    def _card(self, title):
        gb = QtWidgets.QGroupBox(title)
        return gb

    def _settlement_tab(self):
        """정산 탭 — 회사보유재고(재고현황→관리대장) + 셀독계정상품이력관리원장(원장 미리보기/반영·비밀번호 불일치).

        설정 탭에 있던 두 카드를 정산 성격으로 묶어 별도 탭으로(2026-09-29 소유자). 카드 자체는 mixin 이 만든다."""
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        inner = QtWidgets.QWidget()
        scroll.setWidget(inner)
        v = QtWidgets.QVBoxLayout(inner)
        v.setContentsMargins(14, 12, 14, 12)
        sub = QtWidgets.QLabel("회사 재고(판매자배송) 반영과 셀독계정상품이력관리원장 관리를 여기서 합니다. "
                               "링크 등록·변경은 '설정' 탭에서 합니다. 정산 금액·지급일 계산 기능은 준비 중입니다.")
        sub.setObjectName("muted")
        sub.setWordWrap(True)
        v.addWidget(sub)
        v.addWidget(self._settlement_status_card())  # 창 없는 정산 자동 다운로드의 '지금 상태'를 색으로 한눈에
        v.addWidget(self._stock_card())     # 회사 재고(판매자배송) — 재고현황 → 관리대장 '회사보유재고'
        v.addWidget(self._registry_card())  # 셀독계정상품이력관리원장(원장 링크·미리보기/반영·비밀번호 불일치)
        v.addStretch(1)
        return scroll

    # ── 백그라운드 실행(스레드 → 시그널로 완료 전달) ───────────
    def _guard_busy(self) -> bool:
        """브라우저를 여는 실행이 이미 도는 중이면 True(호출부가 즉시 return) — 동시 실행 방지.

        같은 프로필로 WingBrowser 두 개가 열리면 프로필 잠금 충돌(ECONNRESET/포트 미개방)·중지 버튼
        오작동이 난다(CLAUDE.md: rank_browser와 로그인 브라우저 동시 개방 금지). Qt 클릭은 GUI 스레드
        단일 처리라 이 검사↔run_bg(_run_active 설정) 사이에 다른 클릭이 끼어들지 않는다(경쟁 없음)."""
        if getattr(self, "_run_active", False):
            self.log("[안내] 이미 실행 중입니다 — 지금 작업이 끝난 뒤 다시 눌러 주세요.")
            return True
        return False

    def _on_tab_changed(self, *_):
        self._settings_hold = False             # 설정 탭을 떠나면 '결과 보이기' 유지 해제
        i = self.tabs.currentIndex()            # 로그창 = 이 탭의 것(T-19)
        if 0 <= i < len(self._log_consoles):
            self.log_console = self._log_consoles[i]
            self._log_stack.setCurrentIndex(i)
        self._update_log_visibility()

    @staticmethod
    def _pipe_lock_path() -> str:
        """교차 프로세스 파이프라인 실행 잠금 — 열어둔 GUI 와 00:10 무인(--auto)이 **동시에** 파이프라인을
        돌려 마스터·계정이 충돌하는 것을 막는다. 유휴 GUI 는 잠금을 쥐지 않으므로 무인은 항상 실행된다."""
        d = app_output_dir() / "_잠금"
        d.mkdir(parents=True, exist_ok=True)
        return str(d / "파이프라인.lock")

    def run_bg(self, task, on_done=None, btn=None, exclusive=False, pipelinelock=False):
        lock_cm = None
        if pipelinelock:   # 계정 로그인·마스터 쓰기 실행 = 이 PC 전체에서 한 번에 하나(다른 창/무인과도 배타)
            from coupang_analytics.registry_lock import RegistryLockError, registry_lock
            lock_cm = registry_lock(self._pipe_lock_path(), wait_sec=0, on_log=self.log)
            try:
                lock_cm.__enter__()
            except RegistryLockError:
                self.log("[안내] 다른 창이나 무인 실행에서 파이프라인이 진행 중입니다 — 동시 실행을 막습니다. "
                         "끝난 뒤 다시 실행하세요.")
                if btn:
                    btn.setEnabled(True)
                if on_done is not None:        # 흐름 마무리 — 무인(--auto)은 이 경로로 정상 종료된다
                    self.finish_signal.emit(btn, on_done, None, None, None)
                return
        if exclusive:   # 브라우저/파이프라인 실행 = 한 번에 하나(배타). btn 은 그 실행의 소유 표식.
            self._run_active = True
            self._active_btn = btn
        token, owner = object(), self._log_owner_now()   # 이 작업의 줄 = 시작한 탭(도중에 탭을 옮겨도 · T-19)
        self._bg_owners[token] = owner
        self._bg_active += 1              # 진행 로그창 표시(실행 버튼 클릭 후부터)
        self._log_activated = True
        if self.tabs.currentIndex() == 0:  # 설정 탭 작업은 끝난 뒤에도 결과 로그를 보이게(탭 이동 시 해제)
            self._settings_hold = True
        self._update_log_visibility()
        if btn:
            btn.setEnabled(False)

        def worker():
            self._log_local.owner = owner
            result, err = None, None
            try:
                result = task()
            except Exception as exc:
                err = exc
            finally:
                if lock_cm is not None:      # 실행 끝(성공·실패 무관)에 잠금 해제 — 프로세스 죽어도 OS 가 해제
                    try:
                        lock_cm.__exit__(None, None, None)
                    except Exception:
                        pass
            self.finish_signal.emit(btn, on_done, result, err, token)
        threading.Thread(target=worker, daemon=True).start()

    def _on_finish(self, btn, on_done, result, err, token=None):
        with self._log_owner(self._bg_owners.pop(token, None)):   # 끝 처리 줄 = 그 작업의 탭
            self._finish_run(btn, on_done, result, err)

    def _finish_run(self, btn, on_done, result, err):
        if btn:
            btn.setEnabled(True)
        self._bg_active = max(0, self._bg_active - 1)   # 진행 로그창 표시 갱신(설정 탭 유휴면 숨김)
        # 배타 실행(그 btn 이 소유)만 종료 처리 — 다른 빠른 작업이 파이프라인 도중 끝나도 중지 버튼을
        # 끄지 않는다(예전엔 무조건 껐음 → 파이프라인을 멈출 수 없던 버그).
        if btn is not None and btn is getattr(self, "_active_btn", None):
            self._run_active = False
            self._active_btn = None
            if getattr(self, "track_stop_btn", None) is not None:   # 이 배타 실행이 소유한 중지 버튼만 끔
                self.track_stop_btn.setEnabled(False)
        if err is not None:
            self.log(f"[오류] {err.__class__.__name__}: {err}")
        elif on_done is not None:
            on_done(result)
        self._update_log_visibility()   # 실행 종료 후 표시 갱신(설정 탭 유휴면 숨김)

    def closeEvent(self, event):   # noqa: N802 (Qt 이름)
        """창 닫힘 기록(T-47) — 사람이 닫으면 어느 단계에서 닫았는지 + 도는 실행의 [실행 결과 종합] '사람 중지 --> 중단'
        (D-173 · output (37) 11-13·14 로그가 순위 한 줄 중간에서 그냥 끊김). 닫기는 막지 않음(정산 함께 종료 D-020 그대로)."""
        if not getattr(self, "_quitting", False):
            stop = getattr(self, "_semi_stop", None)
            if stop is not None:
                stop.set()
            runs = list(run_result.ACTIVE)
            for rs in runs:
                rs.close_now("사람이 앱 창을 닫음")
            if not runs:
                busy = "종합 없는 단독 작업 도중(순위 탭 등)" if getattr(self, "_run_active", False) else "도는 실행 없음"
                self.log_all(f"[앱 종료] 사람이 앱 창을 닫음 — {busy}")
        super().closeEvent(event)


def main():
    argv = sys.argv
    if "--export-settings" in argv:      # 배포 패키지 만들 때(이 PC): 설정 평문 내보내기
        _export_settings(argv[argv.index("--export-settings") + 1]); return
    if "--import-settings" in argv:      # 새 PC 설치 시: 설정 가져와 암호화 저장 + 평문 삭제
        _import_settings(argv[argv.index("--import-settings") + 1]); return
    _root = set_workdir()           # 상태(output·data)를 **보존 폴더(프로젝트 루트)** 에 고정 — 실행 폴더 무관
    _sync_config_and_registry()     # config.json(보존 폴더) ↔ 레지스트리 동기화(설정 파일을 권위로·창 생성 전)
    print(f"[경로] 데이터 폴더(마스터·크롬 프로필·설정·로그) = {_root}")
    auto = "--auto" in sys.argv     # 무인 자동 실행(작업 스케줄러가 00:10에 이 인자로 실행 · D-372)
    resume = "--resume" in sys.argv  # 재부팅 복구(작업 스케줄러 '로그온 시' 트리거) — 중단분만 이어서, 없으면 종료
    app = QtWidgets.QApplication(sys.argv)
    app.setStyleSheet(_QSS.replace("__CHECK_ICON__", _check_icon_path()))
    try:                            # Chrome 필수(실제 Chrome+CDP 정책) — 없으면 크래시 대신 안내 후 종료
        find_chrome()
    except FileNotFoundError:
        if auto or resume:
            print("[무인] Google Chrome 미설치 — 실행 불가")   # 무인: 대화상자 대신 로그
        else:
            QtWidgets.QMessageBox.critical(
                None, "Google Chrome 필요",
                "이 프로그램은 실제 Google Chrome 으로 동작합니다.\n\n"
                "이 PC 에 Chrome 이 설치돼 있지 않습니다. https://www.google.com/chrome 에서 "
                "Chrome 을 설치한 뒤 다시 실행하세요.")
        sys.exit(1)
    pre_logs: list[str] = []
    if auto:                        # 00:10 무인 = 이전 앱·정산 프로그램 종료(트리째·D-024) — 남은 Chrome 은 아래 reap
        prepare_auto_start(pre_logs.append)
    elif not resume:                # 사람이 켠 실행 = 옛 정산 예약작업 제거(못 지우면 관리자 확인 창 · 무인은 창 없음 D-189)
        remove_legacy_settlement_task(pre_logs.append, elevate=True)
    reaped = reap_orphan_chrome()   # 이전 실행이 강제종료·크래시로 남긴 좀비 Chrome 정리(누적 원천 차단)
    if reaped:
        pre_logs.append(f"[시작] 잔여(좀비) Chrome {reaped}개 정리함")
    if auto or resume:              # D-021: 00:10(·재부팅 복구) 앱과 함께 정산 기동 — 정산은 ① 완료까지 대기
        start_settlement_watch(pre_logs.append)
        if transfer_settle.daily_on():   # D-187: 셀독전환자 정산 자료 — 매일 00:10 무인 뒤(앱·정산 자동 수집이 끝난 뒤 받음)
            start_transfer_settle(pre_logs.append, os.getpid())
    win = App(auto=(auto or resume))
    win.show()
    for m in pre_logs:
        win.log_all(m)   # 시작 때 줄 = 모든 탭 공통(T-19)
    if resume:                      # 재부팅 복구 — 오늘 중단분만 이어서(없으면 스스로 종료)
        QtCore.QTimer.singleShot(1500, win.start_resume)
    elif auto:                      # 이벤트 루프 뜬 직후 무인 실행 자동 시작
        QtCore.QTimer.singleShot(1500, win.start_auto)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
