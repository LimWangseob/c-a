"""전체 실행 탭(Qt 믹스인) — 실행 화면·전체 실행·키워드 선정·반자동 순위.

app_qt.py 에서 분리(800줄 상한 D-068 · 행동 불변). app_qt.App 이 상속한다(self 의 속성·도우미는 App 과 다른 믹스인이 제공 · 이 모듈은 app_qt 를 import 하지 않음).
"""
from __future__ import annotations

import threading
from datetime import date, datetime, timedelta

from PySide6 import QtCore, QtWidgets

from coupang_analytics import config
from coupang_analytics.app_process import start_settlement_watch
from coupang_analytics.kw_volume import NaverAdApi
from coupang_analytics.pipeline_paths import run_day_column
from coupang_analytics.pipeline import (
    column_dates, backup_sources, master_exists, plan_run_mode, resumable_progress,
    restore_master_from_gsheet, run_log_labels, run_title, select_keywords_stage, track_ranks_stage)
from coupang_analytics.pipeline_stages import StagePlan, run_stages
from coupang_analytics.pipeline_ranks import LAST_RANK


class RunTabMixin:
    def _collect_tab(self):
        w = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(w)
        v.setContentsMargins(12, 10, 12, 10)
        run = self._card("실행 — ①판매수집(로그인) → ②키워드 선정 → ③노출순위 조회 (②③은 로그인 불필요·순서무관)")
        rv = QtWidgets.QVBoxLayout(run)
        top = QtWidgets.QHBoxLayout()
        # 단계별 실행 — ① 로그인 판매수집(상품ID·지표·재고), ② 키워드 선정(순위 없음), ③ 노출순위 조회
        # ① 판매수집 = 반자동만(보이는 신뢰 창 로그인). 무인 offscreen 방식은 차단에 취약해 폐지(사용자 요청).
        self.sales_semi_btn = QtWidgets.QPushButton("① 판매수집")
        self.sales_semi_btn.setToolTip(
            "보이는 Chrome 창을 띄우고 로그인(ID/비번 자동입력, 2차인증은 사람)한 뒤\n"
            "그 신뢰 창에서 판매수집합니다(반자동). 무인 오프스크린 자동로그인 차단을 피합니다.")
        self.sales_semi_btn.clicked.connect(lambda: self.do_run_full(keywords_off=True))
        top.addWidget(self.sales_semi_btn)
        self.kw_btn = QtWidgets.QPushButton("② 키워드 선정")
        self.kw_btn.clicked.connect(self.do_select_keywords)
        top.addWidget(self.kw_btn)
        # ③ 순위(자동, 비로그인 검색)은 차단 위험이 커 현실성이 없어 제거(사용자 요청). 반자동만 유지.
        self.track_semi_btn = QtWidgets.QPushButton("③ 순위(반자동)")
        self.track_semi_btn.setToolTip(
            "보이는 창에서 앱이 키워드를 한 글자씩 타이핑하고 Enter 까지 자동으로 검색합니다(손 안 대도 됨).\n"
            "결과 화면을 읽어 순위를 기록하고, 차단되면 프록시 새 IP 로 그 키워드부터 다시 합니다(중지: '반자동 중지').")
        self.track_semi_btn.clicked.connect(self.do_track_ranks)
        top.addWidget(self.track_semi_btn)
        self.track_stop_btn = QtWidgets.QPushButton("반자동 중지")
        self.track_stop_btn.setEnabled(False)
        self.track_stop_btn.clicked.connect(self._stop_semi)
        top.addWidget(self.track_stop_btn)
        self.pipeline_btn = QtWidgets.QPushButton("전체 실행(①반자동→②→③반자동)")
        self.pipeline_btn.setObjectName("accent")
        self.pipeline_btn.setToolTip("①판매수집(반자동 로그인) → ②키워드 선정(노출측정 없음) → ③순위(반자동 자동타이핑).\n"
                                     "오프스크린 공개검색을 안 써 차단을 피합니다. ③ 중 '반자동 중지'로 멈출 수 있습니다.")
        self.pipeline_btn.clicked.connect(lambda: self.do_run_full(keywords_off=False))
        top.addWidget(self.pipeline_btn)
        top.addStretch(1)
        rv.addLayout(top)
        desc = QtWidgets.QLabel(
            "계정마다 [로그인→판매분석→키워드→PC·모바일 순위]를 완결하고 통합 엑셀에 누적 저장합니다. "
            "로그인은 창 없이 자동, 2차인증 필요할 때만 창이 뜹니다(로그로 예고). 진행상황은 아래 로그에서 확인.")
        desc.setObjectName("muted")
        desc.setWordWrap(True)
        rv.addWidget(desc)
        # 실행 모드 — 화면에서 3택(하나만 선택). 실행 시 예/아니오만 확인.
        moderow = QtWidgets.QHBoxLayout()
        moderow.addWidget(QtWidgets.QLabel("실행 모드:"))
        # 라디오버튼 = 하나만 선택(배타 그룹).
        self.cb_resume = QtWidgets.QRadioButton("이어서 하기")
        self.cb_resume.setChecked(True)
        self.cb_resume.setToolTip("오전에 하다 만 작업을 이어서 완료합니다(이미 끝낸 계정·상품은 건너뜀).\n"
                                  "어제까지 통계는 그대로 유지, 오늘 컬럼만 마저 채웁니다. [기본]")
        self.cb_redo = QtWidgets.QRadioButton("오늘 것만 다시 수집")
        self.cb_redo.setToolTip("오늘 수집한 것을 지우고 오늘 것만 처음부터 다시 수집합니다(완료분 포함 전부).\n"
                                "어제까지 통계·키워드는 그대로 유지됩니다.")
        self.cb_newall = QtWidgets.QRadioButton("통계 전체 초기화(백업 후)")
        self.cb_newall.setToolTip("⚠ 지금까지 전체 통계를 백업파일로 보관하고 완전히 빈 통계로 새로 시작합니다.\n"
                                  "누적 시계열이 끊깁니다 — 첫 수집이나 키워드 전면 재선정 때만 사용하세요.")
        self._mode_group = QtWidgets.QButtonGroup(self)   # 하나만 선택(상호배타)
        self._mode_group.setExclusive(True)
        for cb in (self.cb_resume, self.cb_redo, self.cb_newall):
            self._mode_group.addButton(cb)
            moderow.addWidget(cb)
        moderow.addStretch(1)
        rv.addLayout(moderow)
        optrow = QtWidgets.QHBoxLayout()
        self.cb_grow = QtWidgets.QCheckBox(   # 상한·하루 개수는 config 실제 값(F3 — 예전 '7개' 고정 문구가 실제 10과 달랐음)
            f"새 키워드 발굴 추가 (통계 이어쓰기 시, 상한 {config.KW_MAX_TRACK}개·하루 {config.KW_ADD_PER_DAY}개)")
        self.cb_grow.setToolTip(
            "매일 실행은 첫날 정한 키워드를 그대로 유지합니다(통계 안정 — 시계열 비교가 가능).\n"
            f"이 옵션을 켜면 기존 키워드는 그대로 두고, 상한({config.KW_MAX_TRACK}개) 안에서 하루 최대 "
            f"{config.KW_ADD_PER_DAY}개까지\n"
            "새 키워드를 발굴해 추가합니다(기존 키워드는 어떤 경우도 제거되지 않습니다).")
        optrow.addWidget(self.cb_grow)
        optrow.addStretch(1)
        rv.addLayout(optrow)
        v.addWidget(run)

        pbar = QtWidgets.QHBoxLayout()
        pbar.addWidget(QtWidgets.QLabel("수집 기간:"))
        self.cb_today = QtWidgets.QRadioButton("당일(=어제 칸, 최신 확정일)")
        self.cb_today.setToolTip("쿠팡 판매분석은 당일 데이터를 익일 이후 생성합니다.\n"
                                 "따라서 '당일'은 데이터가 확정된 어제(D-1) 칸을 채웁니다(칸 날짜 = 판매일).\n"
                                 "노출순위·재고는 지금 잰 값을 그 칸에 넣습니다.")
        self.cb_today.setChecked(True)
        self.cb_range = QtWidgets.QRadioButton("날짜 지정")
        self.cb_range.setToolTip("지정한 날짜 칸을 채웁니다(빈 칸만 — 이미 수집된 계정·순위는 건너뜀).\n"
                                 "판매 = 그 날짜 하루 데이터 · 노출순위 = 지금 측정한 값.\n"
                                 "예: 11.21 에 11.19 지정 → 11.19 칸에 11/19 판매 + 지금 순위.")
        self._period_group = QtWidgets.QButtonGroup(self)   # 하나만 선택(상호배타)
        self._period_group.setExclusive(True)
        self._period_group.addButton(self.cb_today)
        self._period_group.addButton(self.cb_range)
        self.cb_today.toggled.connect(self._toggle_range)
        pbar.addWidget(self.cb_today)
        pbar.addWidget(self.cb_range)
        yday = (date.today() - timedelta(days=2)).isoformat()   # 기본값=어제 실행의 칸(그저께 판매 · 중단된 어제 작업 채우기 D-368)
        self.to_edit = QtWidgets.QLineEdit(yday)          # 채울 날짜 칸(YYYY-MM-DD)
        self.to_edit.setMaximumWidth(120)
        pbar.addWidget(self.to_edit)
        hint = QtWidgets.QLabel("(그 날짜 칸에: 판매=그날 · 노출순위=지금 측정 · 빈 칸만)")
        hint.setObjectName("muted")
        pbar.addWidget(hint)
        pbar.addStretch(1)
        v.addLayout(pbar)
        v.addStretch(1)
        self._toggle_range()
        return w

    # ── 전체 실행 ─────────────────────────────────────────────
    def _toggle_range(self):
        self.to_edit.setEnabled(self.cb_range.isChecked())

    def _run_dates(self):
        """(판매조회_from, 판매조회_to, 칸 라벨) 반환 — **칸 = 판매 기준일**(D-368).

        쿠팡 판매분석은 당일 데이터를 익일 이후 생성 → 오늘 실행 = **어제(D-1) 칸**(00:10 실행이어도 전날 ·
        `run_day_column`) · 순위·재고는 지금 잰 값을 그 칸에. 새벽까지 이어져 날짜가 바뀌어도 이 값은 시작 시점에
        한 번 정해져 고정된다. **날짜 지정**(소유자 2026-10-10): 칸 = 지정일 = 판매일 · 순위 = 지금 측정 · 빈 칸만."""
        label = (run_day_column(date.today()).isoformat() if self.cb_today.isChecked()
                 else self.to_edit.text().strip())
        return column_dates(label)   # (판매=칸, 판매=칸, 칸=label) — 형식 오류는 ValueError

    def _require_run_inputs(self) -> bool:
        """전체실행/판매수집 전 필수 키 확인 + 관리대장 다시 읽기(D-366: 켜 둔 앱도 실행마다 변경분 반영 · 앱 시작 때와 같은
        함수·입력 소스 설정 그대로 · 확인 팝업 전) — 못 읽으면 경고 후 False(지난 대장·PC 엑셀로 대신 돌리지 않음 D-134)."""
        if self.naver_creds is None:
            QtWidgets.QMessageBox.warning(self, "키 필요", "설정 탭에서 네이버 API 키를 먼저 여세요.")
            return False
        if not self.ai_key:
            QtWidgets.QMessageBox.warning(self, "키 필요", "키워드 추출에 OpenAI(ChatGPT) API 키가 필요합니다.")
            return False
        self.log("[입력] 실행 전 관리대장 다시 읽는 중…(켜 둔 동안 바뀐 내용 반영 · D-366)")
        if not self._auto_load_input():
            QtWidgets.QMessageBox.warning(self, "입력 필요", "관리대장을 읽지 못해 실행하지 않습니다. 로그의 '[입력]' 사유"
                                                         "(인터넷·구글시트 링크·서비스계정 공유)를 확인한 뒤 다시 실행하세요.")
            return False
        return True

    def do_run_full(self, keywords_off: bool = False):
        if self._guard_busy():
            return
        if not self._require_run_inputs():
            return
        try:
            df, dt, dlabel = self._run_dates()
        except ValueError:
            QtWidgets.QMessageBox.warning(self, "날짜 형식", "날짜는 YYYY-MM-DD 로 입력하세요(예: 2026-10-09).")
            return
        n = sum(len(a.products) for a in self.input_list.accounts)
        title = run_title(keywords_off)
        # 실행 모드 3택 → 여기선 예/아니오만 확인.
        #  · ① 이어서 하기: 오늘 진행분 있으면 이어서(완료 계정 건너뜀), 아니면 마스터에 오늘 컬럼 추가.
        #  · ② 오늘 처음(다시): carry_forward + redo_today → 오늘 컬럼·완료스탬프 초기화 후 전 계정 재수집(어제까지 유지).
        #  · ③ 전체 새로 시작: carry_forward=False → 기존 마스터 백업 후 빈 통계로 새로.
        newall = self.cb_newall.isChecked()
        redo = self.cb_redo.isChecked()
        # fix ③: 마스터가 없지만 결과 구글시트가 있으면(다른 PC·재설치) 통째로 복원 → '첫 실행' 오판으로
        # 과거 통계(날짜 컬럼)를 유실하지 않는다. '통계 전체 초기화(newall)'는 의도적 초기화라 복원하지 않는다.
        gs_out = QtCore.QSettings("coupang-analytics", "ui").value("gsheet/output_url", "", type=str).strip()
        if not newall and not master_exists() and gs_out:
            self.log("[통계] 마스터가 없어 결과 구글시트에서 복원을 시도합니다…")
            restore_master_from_gsheet("output", gs_out, self.log)
        meta = resumable_progress() if not (newall or redo) else None   # 이어서만 오늘 진행분 재개
        plan = plan_run_mode(newall, redo, meta, master_exists(), df, dt, dlabel,   # 실행모드 결정(백엔드 공통)
                             designated=not self.cb_today.isChecked())
        resume, carry, redo_today = plan.resume, plan.carry, plan.redo_today
        df, dt, mode_desc = plan.date_from, plan.date_to, plan.mode_desc
        dlabel = plan.date_label   # 재개 시 시작일 기준 날짜라벨 복원(백엔드 공통·app.py와 동일 동작)
        grow = carry and not redo_today and self.cb_grow.isChecked()   # 발굴 추가는 이어쓰기 때만
        # 단일 확인 팝업 — 실행 여부(예/아니오)만.
        confirm = (f"{mode_desc}\n대상: 상품 {n}개"
                   f"{' · 새 키워드 발굴 추가' if grow else ''}\n\n실행할까요?")
        if QtWidgets.QMessageBox.question(self, f"{title} 확인", confirm) != QtWidgets.QMessageBox.Yes:
            self.log(f"[{title}] 취소됨")
            return
        input_list, naver_creds, key = self.input_list, self.naver_creds, self.ai_key
        mode_txt, stage_txt = run_log_labels(keywords_off, resume, redo_today, carry)
        self.log(f"[{'판매수집' if keywords_off else '전체실행'}] {mode_txt}시작 — 상품 {n}개, 기간 {df}~{dt}"
                 f"{' · 새 키워드 발굴 추가' if grow else ''}{stage_txt}")
        btn = self.sales_semi_btn if keywords_off else self.pipeline_btn
        self.log("[① 반자동] 보이는 창에서 로그인(2차인증은 직접) 후 판매수집합니다 — 창이 뜨면 두세요")
        # 전체실행은 오프스크린을 전혀 안 쓴다: ①반자동 판매수집 → ②키워드선정(노출측정 없음) → ③반자동 순위.
        stop = None
        if not keywords_off:
            self._semi_stop = threading.Event()
            self.track_stop_btn.setEnabled(True)
            stop = self._semi_stop

        if not keywords_off:   # 전체실행 = 정산도 함께 기동 → 이번 ①판매수집 완료까지 기다렸다가 받음(2026-10-13)
            start_settlement_watch(self.log, since=datetime.now())
        gs_in = QtCore.QSettings("coupang-analytics", "ui").value("gsheet/input_url", "", type=str).strip()
        designated = not self.cb_today.isChecked()   # 날짜 지정(D-016) — 이력 없는 옛 칸은 판매값으로 수집 판정(D-019)

        self.run_bg(lambda: self._full_pipeline_task(
            input_list, naver_creds, key, df, dt, dlabel, resume, carry, redo_today,
            grow, keywords_off, gs_in, gs_out, stop, designated),
            on_done=self._pipeline_done, btn=btn, exclusive=True, pipelinelock=True)

    def _full_pipeline_task(self, input_list, naver_creds, key, df, dt, dlabel, resume, carry,
                            redo_today, grow, keywords_off, gs_in, gs_out, stop, designated=False):
        """전체실행/판매수집 백그라운드 작업 — ①반자동 판매수집 → ②키워드선정 → ③반자동 순위(offscreen 전무).
        인자는 do_run_full 시점의 스냅샷(실행 중 self.* 변경에 영향받지 않음)."""
        plan = StagePlan(keywords=not keywords_off, ranks=not keywords_off, resume=resume)
        return self._stages_task(input_list, plan, naver_creds, key, gs_in, gs_out,
                                 date_from=df, date_to=dt, date_label=dlabel, carry=carry,
                                 redo_today=redo_today, designated=designated, grow=grow,
                                 rank_date_label=dlabel,   # ③도 ①과 같은 날짜 칸(날짜 지정·재개 라벨 일치)
                                 should_stop=(stop.is_set if stop is not None else (lambda: False)))

    def _stages_task(self, il, plan, naver_creds, key, gs_in, gs_out, **run_kw):
        """전체실행·무인·재부팅 복구 공통 — 작업 전 백업·원장 반영 후 run_stages(단계 조립 단일 구현, 정리 B6)."""
        self._stages_running = True   # D-366 ③: 도는 동안 06:00 계약자 현황이 대장을 다시 읽지 않음(시작 때 읽은 대장으로 끝까지)
        try:
            backup_sources(input_url=gs_in, output_url=gs_out, on_log=self.log)   # 작업 전 원본 백업(항상)
            run_il, reg_url = self._registry_presync(il, gs_in)   # 원장 자동 반영(비치명·2-1)
            return run_stages(run_il, plan, ai_key=key, naver=NaverAdApi(naver_creds), get_password=self._account_pw,
                              gsheet_input_url=gs_in, gsheet_output_url=gs_out, registry_url=reg_url,
                              stock_url=self._stock_url(), on_log=self.log, **run_kw)
        finally:
            self._stages_running = False

    def do_select_keywords(self):
        """② 키워드 선정 — 로그인 불필요. 최신 결과 워크북 상품에 키워드만 채운다(순위 없음)."""
        if self._guard_busy():
            return
        if self.input_list is None or self.naver_creds is None or not self.ai_key:
            QtWidgets.QMessageBox.warning(self, "키/입력 필요",
                                          "설정 탭에서 입력 엑셀·네이버 API·OpenAI 키를 먼저 준비하세요.")
            return
        if not (master_exists() or resumable_progress()):
            QtWidgets.QMessageBox.warning(self, "먼저 ① 판매수집",
                                          "결과 파일이 없습니다. ① 판매수집을 먼저 실행해 상품을 수집하세요.")
            return
        grow = self.cb_grow.isChecked()
        naver_creds, key = self.naver_creds, self.ai_key
        gs_out = QtCore.QSettings("coupang-analytics", "ui").value("gsheet/output_url", "", type=str).strip()
        self.log("[키워드 선정] 시작 — 순위 조회 없이 키워드만 선정(로그인 불필요)")

        stock_url = self._stock_url()
        def task():
            backup_sources(output_url=gs_out, on_log=self.log)   # 작업 전 원본 백업(항상)
            return select_keywords_stage(NaverAdApi(naver_creds), key, grow=grow, on_log=self.log,
                                         gsheet_output_url=gs_out, stock_url=stock_url)
        self.run_bg(task, on_done=self._pipeline_done, btn=self.kw_btn, exclusive=True, pipelinelock=True)

    def do_track_ranks(self):
        """③ 노출순위 조회(반자동) — 로그인 불필요. 보이는 창에서 앱이 키워드를 타이핑+Enter 하고 그 화면을 읽어
        기록한다(offscreen 직접 조회는 폐지). '날짜 지정'이면 그 칸(빈 칸만), '당일'이면 가장 최근 칸."""
        if self._guard_busy():
            return
        if not (master_exists() or resumable_progress()):
            QtWidgets.QMessageBox.warning(self, "먼저 ①②",
                                          "결과 파일이 없습니다. ① 판매수집·② 키워드 선정을 먼저 실행하세요.")
            return
        try:   # '날짜 지정'이면 그 칸에(빈 칸만), '오늘'이면 기존대로 가장 최근 칸
            rank_label = None if self.cb_today.isChecked() else column_dates(self.to_edit.text().strip())[2]
        except ValueError:
            QtWidgets.QMessageBox.warning(self, "날짜 형식", "날짜는 YYYY-MM-DD 로 입력하세요(예: 2026-10-09).")
            return
        self._semi_stop = threading.Event()
        self.track_stop_btn.setEnabled(True)
        self.log("[반자동 순위] 시작 — 보이는 창에서 앱이 키워드를 자동 타이핑·검색합니다(손 안 대도 됨·중지: '반자동 중지')"
                 + (f" · 기록 칸 {rank_label}(지정)" if rank_label else ""))
        should_stop = self._semi_stop.is_set
        gs_out = QtCore.QSettings("coupang-analytics", "ui").value("gsheet/output_url", "", type=str).strip()

        stock_url = self._stock_url()
        def task_semi():
            backup_sources(output_url=gs_out, on_log=self.log)   # 작업 전 원본 백업(항상)
            return track_ranks_stage(should_stop=should_stop, on_log=self.log,
                                     gsheet_output_url=gs_out, stock_url=stock_url, date_label=rank_label)
        self.run_bg(task_semi, on_done=self._pipeline_done, btn=self.track_semi_btn, exclusive=True, pipelinelock=True)

    def _stop_semi(self):
        """반자동 순위 중지 요청 — 현재 키워드까지만 처리하고 멈춤(진행분은 저장됨)."""
        ev = getattr(self, "_semi_stop", None)
        if ev is not None:
            ev.set()
            self.log("[반자동 순위] 중지 요청 — 현재 키워드 처리 후 멈춥니다")
        self.track_stop_btn.setEnabled(False)

    def _pipeline_done(self, path):
        self.log("=" * 50)
        if path and LAST_RANK.get("unfilled"):   # ③ 순위 빈 칸이 남았으면 '완료'라 하지 않음(2026-10-13)
            self.log(f"[전체실행] ⚠ 끝났지만 순위 빈 칸 {LAST_RANK['unfilled']}개 남음"
                     f"{'(중지 요청)' if LAST_RANK.get('stopped') else ''} — 로그의 ❌·[순위요약] 확인")
            self.log(f"[전체실행] 파일: {path}")
        elif path:
            self.log("[전체실행] ✅ 완료 — 통합 엑셀 생성됨")
            self.log(f"[전체실행] 파일: {path}")
        else:
            self.log("[전체실행] ⏹ 종료(중지 요청 또는 결과 없음) — 진행분은 저장됨")
        self.log("=" * 50)
