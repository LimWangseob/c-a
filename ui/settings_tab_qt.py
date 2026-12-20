"""설정 탭(Qt 믹스인) — 저장 폴더·순위 간격·구글 시트 링크 카드와 연결 상태.

app_qt.py 에서 분리(800줄 상한 D-068 · 행동 불변). app_qt.App 이 상속한다(self 의 속성·도우미는 App 과 다른 믹스인이 제공 · 이 모듈은 app_qt 를 import 하지 않음).
"""
from __future__ import annotations

import threading

from PySide6 import QtCore, QtWidgets

from coupang_analytics import config
from coupang_analytics.contractor_sheet import KEY_URL as KEY_CONTRACTOR_URL
from coupang_analytics import gsheet_api
import registry_ui
from stock_panel_qt import KEY_STOCK_URL
from shopmine_login_qt import LBL_NONE as SHOPMINE_LBL_NONE
from app_config_qt import _GS_LINKS, _KEY_RANK_MAX, _KEY_RANK_MIN, _cfg_save_shared


class SettingsTabMixin:
    def _settings_tab(self):
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        inner = QtWidgets.QWidget()
        scroll.setWidget(inner)
        v = QtWidgets.QVBoxLayout(inner)
        v.setContentsMargins(14, 12, 14, 12)

        note = QtWidgets.QLabel(
            "ℹ️ 설정은 입력·선택·연결확인 즉시 <b>자동 저장</b>됩니다. 맨 아래 <b>‘설정값 저장’</b> 버튼으로 "
            "한 번에 확정 저장할 수도 있습니다. 창 모서리를 끌어 크기를 바꿀 수 있고, 내용이 길면 자동 스크롤됩니다.")
        note.setWordWrap(True)
        note.setStyleSheet("color:#1B5E20; background:#E8F5E9; border:1px solid #A5D6A7;"
                           "border-radius:6px; padding:8px 10px;")
        v.addWidget(note)

        fk = self._card("파일 · API 키")
        grid = QtWidgets.QGridLayout(fk)
        self.input_lbl = QtWidgets.QLabel("(입력 분석용 엑셀 미선택)")
        self.naver_lbl = QtWidgets.QLabel("(네이버 API 키 미선택)")
        self.openai_lbl = QtWidgets.QLabel("(OpenAI 키 미설정 — 키워드 추출 불가)")
        self.holiday_lbl = QtWidgets.QLabel("(공휴일 API 키 미설정 — 정산 지급일 계산용)")
        self.shopmine_lbl = QtWidgets.QLabel(SHOPMINE_LBL_NONE)
        rows = [
            ("입력 엑셀 열기", self.load_input, self.input_lbl),
            ("네이버 API 키 열기", self.load_naver, self.naver_lbl),
            ("OpenAI(ChatGPT) API 키 입력", self.load_openai, self.openai_lbl),
            ("공휴일 API 키 입력", self.load_holiday_key, self.holiday_lbl),
            ("샵마인 로그인 입력", self.load_shopmine_login, self.shopmine_lbl),   # 비번 동기화 자격(D-389)
        ]
        for i, (text, cmd, lbl) in enumerate(rows):
            b = QtWidgets.QPushButton(text)
            b.clicked.connect(cmd)
            b.setMinimumWidth(210)
            grid.addWidget(b, i, 0)
            grid.addWidget(lbl, i, 1)
        self.holiday_chk_btn = QtWidgets.QPushButton("연결 확인")
        self.holiday_chk_btn.setToolTip("data.go.kr 특일정보로 올해 공휴일을 조회해 키가 동작하는지 확인")
        self.holiday_chk_btn.clicked.connect(self.check_holiday_key)
        grid.addWidget(self.holiday_chk_btn, len(rows) - 1, 2)
        grid.setColumnStretch(1, 1)
        v.addWidget(fk)
        v.addWidget(self._gsheet_card())   # 구글 시트 연동(서비스계정 · 관리대장 · 결과 · 재고현황 · 원장 링크)
        v.addWidget(self._rank_delay_card())   # 순위 검색 간격(운영값) — 저장만, 파이프라인 배선은 통합(config)
        v.addWidget(self._proxy_card())        # 노출순위 프록시·이미지 끄기(config.json 토글)
        v.addWidget(self._img_dir_card())      # 상세 이미지 저장 폴더
        save_row = QtWidgets.QHBoxLayout()
        save_row.addStretch(1)
        self.save_settings_btn = QtWidgets.QPushButton("💾 설정값 저장")
        self.save_settings_btn.setMinimumWidth(180)
        self.save_settings_btn.setToolTip("구글시트 링크 5개·입력소스·순위 간격·프록시를 config.json(+레지스트리)에 한 번에 확정 저장")
        self.save_settings_btn.clicked.connect(self._save_all_settings)
        save_row.addWidget(self.save_settings_btn)
        v.addLayout(save_row)
        v.addStretch(1)
        self._settings_page = scroll         # 정산 탭 [설정에서 변경] 이동 대상
        return scroll

    def _save_all_settings(self):
        """설정 탭의 값(구글시트 링크 4개·입력소스·순위 간격·프록시)을 config.json(+레지스트리)에 일괄 확정 저장.

        각 항목은 평소 입력·선택 즉시 자동 저장되지만, 이 버튼은 현재 화면값을 **한 번에** 확정 저장한다
        (링크를 입력하고 Enter/포커스이동을 안 했어도 확실히 저장). 자동저장과 동일한 `_cfg_save_shared` 경로."""
        for kind, (key, _who) in _GS_LINKS.items():
            _cfg_save_shared(key, self._gs_edits[kind].text().strip())
            self._refresh_link_state(kind)
        src = ("gsheet" if self.src_gsheet_radio.isChecked()
               else "file" if self.src_file_radio.isChecked()
               else registry_ui.SOURCE_REGISTRY)
        _cfg_save_shared("input/source", src)
        _cfg_save_shared(_KEY_RANK_MIN, str(self.rank_delay_min.value()))
        _cfg_save_shared(_KEY_RANK_MAX, str(self.rank_delay_max.value()))
        for key, val in self._proxy_values().items():
            _cfg_save_shared(key, val)
        QtWidgets.QMessageBox.information(
            self, "저장 완료",
            "✅ 설정값을 저장했습니다.\n(참고: 각 항목은 입력·선택 즉시 자동 저장되며, 이 버튼은 전체를 한 번에 확정 저장합니다.)")

    def _rank_delay_card(self):
        """③ 순위 검색 간격(초) — 운영자가 화면에서 조정. QSettings/config.json `rank/nav_delay_min|max`
        에 저장하고, 실제 적용(파이프라인이 이 값을 읽기)은 config.py 배선(통합 소관). 비어 있으면 config 기본값."""
        st = QtCore.QSettings("coupang-analytics", "ui")
        card = self._card("순위 검색 간격 (③ 순위 조회)")
        row = QtWidgets.QHBoxLayout(card)
        self.rank_delay_min = QtWidgets.QSpinBox()
        self.rank_delay_max = QtWidgets.QSpinBox()
        defaults = (config.RANK_NAV_DELAY_MIN_SEC, config.RANK_NAV_DELAY_MAX_SEC)
        for sb, key, dv in ((self.rank_delay_min, _KEY_RANK_MIN, defaults[0]),
                            (self.rank_delay_max, _KEY_RANK_MAX, defaults[1])):
            sb.setRange(10, 600)
            sb.setSuffix(" 초")
            sb.setValue(st.value(key, dv, type=int))
        self.rank_delay_min.valueChanged.connect(lambda _v: self._on_rank_delay_changed("min"))
        self.rank_delay_max.valueChanged.connect(lambda _v: self._on_rank_delay_changed("max"))
        row.addWidget(QtWidgets.QLabel("검색 사이 대기"))
        row.addWidget(self.rank_delay_min)
        row.addWidget(QtWidgets.QLabel("~"))
        row.addWidget(self.rank_delay_max)
        hint = QtWidgets.QLabel(f"기본 {defaults[0]}~{defaults[1]}초. 너무 낮추면 쿠팡 차단 — "
                                "차단 없이 며칠 지난 뒤 조금씩만 낮추세요.")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        row.addWidget(hint, 1)
        return card

    def _on_rank_delay_changed(self, which: str):
        """최소 ≤ 최대 유지(방금 바꾼 쪽을 기준으로 다른 쪽을 맞춤) 후 둘 다 저장."""
        lo, hi = self.rank_delay_min.value(), self.rank_delay_max.value()
        if lo > hi:
            (self.rank_delay_max if which == "min" else self.rank_delay_min).setValue(lo if which == "min" else hi)
            return                              # 맞춘 쪽의 valueChanged 가 다시 들어와 저장
        _cfg_save_shared(_KEY_RANK_MIN, str(lo))
        _cfg_save_shared(_KEY_RANK_MAX, str(hi))

    def _img_dir_card(self):
        """상세 이미지 저장 폴더(QSettings `dir/detail_images`) — 변경은 여기서만, 상세 이미지 탭은 표시·열기만."""
        card = self._card("상세 이미지 저장 폴더")
        row = QtWidgets.QHBoxLayout(card)
        self.img_dir_set_lbl = QtWidgets.QLabel(self._img_out_root())
        self.img_dir_set_lbl.setWordWrap(True)
        self.img_dir_set_lbl.setMinimumWidth(0)
        row.addWidget(self.img_dir_set_lbl, 1)
        chg = QtWidgets.QPushButton("폴더 변경")
        chg.clicked.connect(self._img_change_dir)
        row.addWidget(chg)
        return card

    def _goto_link_setting(self, kind: str):
        """다른 탭의 [설정에서 변경] → 설정 탭으로 이동해 그 링크칸에 커서."""
        self.tabs.setCurrentWidget(self._settings_page)
        edit = self._gs_edits[kind]
        self._settings_page.ensureWidgetVisible(edit)
        edit.setFocus()

    def _gsheet_card(self):
        """구글 시트 연동 카드 — 서비스계정 키 + 구글시트 링크 4개(관리대장·결과·재고현황·원장) 등록.

        입력은 PC 엑셀('입력 엑셀 열기')과 **병존**한다. 여기서 링크를 등록하면 서비스계정으로 직접 읽는다.
        결과 시트는 프로그램이 계정목록/통계를 쓴다(서비스계정을 '편집자'로 공유 필요). 설정 상세=docs/GSHEET_SETUP.md.
        """
        st = QtCore.QSettings("coupang-analytics", "ui")
        card = self._card("구글 시트 연동 (관리대장 · 결과 · 재고현황 · 원장 — 링크는 모두 여기서 등록)")
        g = QtWidgets.QGridLayout(card)
        g.setColumnStretch(1, 1)

        # 1) 서비스계정 키
        self.sa_lbl = QtWidgets.QLabel("(서비스계정 키 미등록 — 구글 시트 사용 불가)")
        sa_btn = QtWidgets.QPushButton("서비스계정 키(JSON) 등록")
        sa_btn.setMinimumWidth(210)
        sa_btn.clicked.connect(self.load_service_account)
        g.addWidget(sa_btn, 0, 0)
        g.addWidget(self.sa_lbl, 0, 1, 1, 2)

        # 2) 관리대장(입력) 링크
        self.gs_input_edit = QtWidgets.QLineEdit(st.value("gsheet/input_url", "", type=str))
        self.gs_input_edit.setPlaceholderText("「토탈셀러_셀독 관리 대장」 구글시트 링크 또는 ID — 못 읽으면(비어 있음 포함) 실행 중단·PC 엑셀로 대신 돌리지 않음")
        self.gs_input_edit.editingFinished.connect(lambda: self._on_gs_link_edited("input"))
        in_btns = QtWidgets.QHBoxLayout()
        in_chk = QtWidgets.QPushButton("연결 확인")
        in_chk.clicked.connect(lambda: self._check_gsheet("input"))
        in_load = QtWidgets.QPushButton("관리대장에서 불러오기")
        in_load.clicked.connect(self.load_input_from_gsheet)
        in_btns.addWidget(in_chk)
        in_btns.addWidget(in_load)
        g.addWidget(QtWidgets.QLabel("관리대장(입력) 링크"), 1, 0)
        g.addLayout(self._gs_link_box("input", self.gs_input_edit), 1, 1)
        g.addLayout(in_btns, 1, 2)

        # 2.5) 기본 입력 소스 — 시작(무인 자동로드)이 어느 쪽을 쓸지. 구글시트=기본, PC 엑셀=선택.
        cur_src = st.value("input/source", "", type=str)
        if cur_src not in ("gsheet", "file", registry_ui.SOURCE_REGISTRY):
            cur_src = "gsheet"                        # 미설정 = 구글시트 기본(사용자 지정)
            _cfg_save_shared("input/source", cur_src)
        self.src_gsheet_radio = QtWidgets.QRadioButton("구글시트 관리대장(기본)")
        self.src_file_radio = QtWidgets.QRadioButton("PC 엑셀(선택)")
        self.src_registry_radio = QtWidgets.QRadioButton("원장(관리중만)")
        self.src_gsheet_radio.setChecked(cur_src == "gsheet")
        self.src_file_radio.setChecked(cur_src == "file")
        self.src_registry_radio.setChecked(cur_src == registry_ui.SOURCE_REGISTRY)
        src_box = QtWidgets.QHBoxLayout()
        for rb in (self.src_gsheet_radio, self.src_file_radio, self.src_registry_radio):
            rb.toggled.connect(self._on_input_source_changed)
            src_box.addWidget(rb)
        src_box.addStretch(1)
        g.addWidget(QtWidgets.QLabel("기본 입력 소스"), 2, 0)
        g.addLayout(src_box, 2, 1, 1, 2)

        # 3) 결과(출력) 링크
        self.gs_output_edit = QtWidgets.QLineEdit(st.value("gsheet/output_url", "", type=str))
        self.gs_output_edit.setPlaceholderText("결과 구글시트 링크 또는 ID (계정목록·통계를 여기에 씀 — 서비스계정 '편집자' 공유)")
        self.gs_output_edit.editingFinished.connect(lambda: self._on_gs_link_edited("output"))
        out_chk = QtWidgets.QPushButton("연결 확인")
        out_chk.clicked.connect(lambda: self._check_gsheet("output"))
        g.addWidget(QtWidgets.QLabel("결과(출력) 링크"), 3, 0)
        g.addLayout(self._gs_link_box("output", self.gs_output_edit), 3, 1)
        g.addWidget(out_chk, 3, 2)

        # 4) 재고현황(회사 재고)·셀독계정상품이력관리원장 링크 — 실행 버튼은 '정산' 탭(여기선 등록·연결확인만)
        self.stock_url_edit = QtWidgets.QLineEdit(st.value(KEY_STOCK_URL, "", type=str))
        self.stock_url_edit.setPlaceholderText("재고현황 구글시트 링크 또는 ID — 비우면 회사 재고 반영 안 함(서비스계정 공유)")
        self.reg_url_edit = QtWidgets.QLineEdit(st.value(registry_ui.KEY_URL, "", type=str))
        self.reg_url_edit.setPlaceholderText("원장 구글시트 링크 또는 ID — 비우면 원장 미사용(서비스계정 '편집자' 공유)")
        self.contractor_url_edit = QtWidgets.QLineEdit(st.value(KEY_CONTRACTOR_URL, "", type=str))
        self.contractor_url_edit.setPlaceholderText("셀독 계약자별 상품 현황 구글시트 링크 또는 ID — 매일 통째 덮어씀 · 비우면 PC 파일만"
                                                    "(서비스계정 '편집자' 공유)")
        self._gs_edits = {"input": self.gs_input_edit, "output": self.gs_output_edit,
                          "stock": self.stock_url_edit, "registry": self.reg_url_edit,
                          "contractor": self.contractor_url_edit}
        for row, kind in ((4, "stock"), (5, "registry"), (6, "contractor")):
            edit = self._gs_edits[kind]
            edit.editingFinished.connect(lambda k=kind: self._on_gs_link_edited(k))
            chk = QtWidgets.QPushButton("연결 확인")
            chk.clicked.connect(lambda _c=False, k=kind: self._check_gsheet(k))
            g.addWidget(QtWidgets.QLabel(f"{_GS_LINKS[kind][1]} 링크"), row, 0)
            g.addLayout(self._gs_link_box(kind, edit), row, 1)
            g.addWidget(chk, row, 2)
        return card

    # ── 구글시트 링크 연결 상태 라벨(_GS_LINKS 4종) ─────────────────────
    def _gs_link_box(self, kind: str, edit):
        """링크 입력칸 + 그 아래 연결 상태 줄(서비스계정 라벨처럼 한눈에)."""
        box = QtWidgets.QVBoxLayout()
        box.setSpacing(2)
        lbl = QtWidgets.QLabel()
        lbl.setWordWrap(True)
        self.gs_status_lbl = getattr(self, "gs_status_lbl", {})
        self.gs_status_lbl[kind] = lbl
        box.addWidget(edit)
        box.addWidget(lbl)
        self._set_gs_status(kind, None, "링크 없음" if not edit.text().strip() else "확인 전")
        return box

    def _set_gs_status(self, kind: str, ok, detail: str):
        lbl = self.gs_status_lbl.get(kind)
        if lbl is None:
            return
        if ok is True:
            lbl.setText(f"✅ 연결됨 — {detail}")
            lbl.setStyleSheet("color: #047857;")
        elif ok is False:
            lbl.setText(f"⚠ 연결 안 됨 — {detail}")
            lbl.setStyleSheet("color: #b91c1c; font-weight: 700;")
        else:
            lbl.setText(f"({detail})")
            lbl.setStyleSheet("color: #64748b;")

    def _on_gs_link_edited(self, kind: str):
        _cfg_save_shared(_GS_LINKS[kind][0], self._gs_edits[kind].text().strip())
        self._refresh_link_state(kind)
        self._probe_gsheet_links((kind,))

    def _refresh_link_state(self, kind: str):
        """링크가 바뀌면 그 링크를 쓰는 정산 탭 상태줄도 맞춘다(회사재고·원장)."""
        if kind == "stock":
            self._refresh_stock_state()
        elif kind == "registry":
            self._refresh_registry_state()

    def _probe_gsheet_links(self, kinds=tuple(_GS_LINKS)):
        """등록된 링크를 뒤에서 열어 보고 상태 줄 갱신(진행 로그창은 건드리지 않음 — 첫 실행 전 숨김 유지)."""
        urls = {k: self._gs_edits[k].text().strip() for k in kinds}
        todo = [(k, urls[k]) for k in kinds if urls[k]]
        for k in kinds:
            self._set_gs_status(k, None, "확인 중…" if urls[k] else "링크 없음")

        def work():
            for k, url in todo:
                try:
                    title, sheets = gsheet_api.check_access(url, store=self.creds_store)
                    self.gs_status_signal.emit(k, True, f"'{title}' (시트 {len(sheets)}개)")
                except Exception as exc:          # 원인을 그대로 보여 준다(권한·링크·키 미등록 등)
                    self.gs_status_signal.emit(k, False, f"{exc.__class__.__name__}: {exc}")
        if todo:
            threading.Thread(target=work, daemon=True).start()
