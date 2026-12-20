"""키워드 추천·순위 조회 탭(Qt 믹스인).

app_qt.py 에서 분리(800줄 상한 D-068 · 행동 불변). app_qt.App 이 상속한다(self 의 속성·도우미는 App 과 다른 믹스인이 제공 · 이 모듈은 app_qt 를 import 하지 않음).
"""
from __future__ import annotations

from PySide6 import QtCore, QtWidgets

from coupang_analytics import config, proxy_pool
from coupang_analytics.manual_keywords import ManualKeywordError, apply_manual_keywords
from coupang_analytics.browser import WingBrowser
from coupang_analytics.kw_ai import recommend_title
from coupang_analytics.kw_recommend import recommend, recommend_from_title
from coupang_analytics.kw_volume import NaverAdApi
from coupang_analytics.rank import make_matcher, organic_rank, warmup


_PROFILE = "data/chrome-ui"


class KeywordTabMixin:
    def _kw_tab(self):
        w = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(w)
        v.setContentsMargins(12, 10, 12, 10)
        bar = QtWidgets.QHBoxLayout()
        bar.addWidget(QtWidgets.QLabel("상품:"))
        self.kw_product = QtWidgets.QComboBox()
        self.kw_product.setMinimumWidth(360)
        bar.addWidget(self.kw_product)
        bar.addWidget(QtWidgets.QLabel("시드(선택·비우면 제목기반):"))
        self.seed_edit = QtWidgets.QLineEdit()
        self.seed_edit.setMaximumWidth(180)
        bar.addWidget(self.seed_edit)
        self.kw_run_btn = QtWidgets.QPushButton("추천 실행")
        self.kw_run_btn.setObjectName("accent")
        self.kw_run_btn.clicked.connect(self.do_recommend)
        bar.addWidget(self.kw_run_btn)
        bar.addStretch(1)
        v.addLayout(bar)

        cols = ["키워드", "검색량", "클릭수", "경쟁", "광고깊이", "로켓비율", "광고", "점수", "비고"]
        self.kw_table = QtWidgets.QTableWidget(0, len(cols))
        self.kw_table.setHorizontalHeaderLabels(cols)
        self.kw_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.kw_table.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.kw_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        self.kw_table.verticalHeader().setVisible(False)
        self.kw_table.horizontalHeader().setStretchLastSection(True)
        self.kw_table.setColumnWidth(0, 220)
        v.addWidget(self.kw_table, 1)

        v.addWidget(QtWidgets.QLabel("상품 제목에서 다양한 키워드를 조사해 추천합니다. 3~5개 선택(Ctrl/Shift) 후 저장하세요."))
        btns = QtWidgets.QHBoxLayout()
        btns.addStretch(1)
        self.title_btn = QtWidgets.QPushButton("상품명 추천(선택 키워드 기반)")
        self.title_btn.clicked.connect(self.do_recommend_title)
        btns.addWidget(self.title_btn)
        self.kw_save_btn = QtWidgets.QPushButton("선택 키워드 저장(3~5개) → 결과파일·구글시트")
        self.kw_save_btn.clicked.connect(self.save_keywords)
        btns.addWidget(self.kw_save_btn)
        v.addLayout(btns)
        return w

    def _rank_tab(self):
        w = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(w)
        v.setContentsMargins(12, 12, 12, 12)
        bar = QtWidgets.QHBoxLayout()
        bar.addWidget(QtWidgets.QLabel("키워드:"))
        self.rank_kw = QtWidgets.QLineEdit()
        self.rank_kw.setMaximumWidth(240)
        bar.addWidget(self.rank_kw)
        bar.addWidget(QtWidgets.QLabel("내 상품명 일부:"))
        self.rank_name = QtWidgets.QLineEdit()
        self.rank_name.setMaximumWidth(240)
        bar.addWidget(self.rank_name)
        self.rank_btn = QtWidgets.QPushButton("순위 조회")
        self.rank_btn.setObjectName("accent")
        self.rank_btn.clicked.connect(self.do_rank)
        bar.addWidget(self.rank_btn)
        bar.addStretch(1)
        v.addLayout(bar)
        v.addWidget(QtWidgets.QLabel(
            f"광고 제외 오가닉 순위를 조회합니다(상한 {config.RANK_SCAN_MAX}위, 밖이면 {config.RANK_SCAN_MAX}위). 로그인 불필요."))
        v.addStretch(1)
        return w

    # ── 키워드 추천 ───────────────────────────────────────────
    def do_recommend(self):
        if self._guard_busy():
            return
        if self.naver_creds is None:
            QtWidgets.QMessageBox.warning(self, "키 필요", "네이버 API 키를 먼저 불러오세요.")
            return
        seed = self.seed_edit.text().strip()
        product = self.kw_product.currentText().strip()
        if not seed and not product:
            QtWidgets.QMessageBox.warning(self, "입력 필요", "상품을 선택하거나 시드 키워드를 입력하세요.")
            return
        if not seed and not self.ai_key:
            QtWidgets.QMessageBox.warning(self, "키 필요", "상품제목 기반 추천은 OpenAI(ChatGPT) API 키가 필요합니다.")
            return
        self.kw_table.setRowCount(0)
        self.log(f"[키워드] {'시드' if seed else '상품제목'} '{(seed or product)[:30]}' 기반 추천"
                 f"{'' if seed else ' (AI 앵커+판정)'} — 조사 → 쿠팡 경쟁(수십초)")
        key = self.ai_key

        def task():
            api = NaverAdApi(self.naver_creds)
            px, ok = proxy_pool.public_search_proxy(self.log)   # 쿠팡 경쟁 조회 = 공개 검색 → 노출순위 프록시(D-031)
            if not ok:
                raise RuntimeError("노출순위 프록시 오류 — 직접연결로 검색하지 않음(설정 탭 프록시·proxies.txt 확인)")
            with WingBrowser(profile_dir=_PROFILE, offscreen=True, proxy=px) as wb:
                if seed:
                    return recommend(seed, api, wb)
                return recommend_from_title(product, api, wb, ai_key=key)
        self.run_bg(task, on_done=self._fill_kw, btn=self.kw_run_btn, exclusive=True)

    def _fill_kw(self, recs):
        self.kw_table.setRowCount(len(recs))
        for row, r in enumerate(recs):
            vals = [r.keyword, r.volume, f"{r.clicks:.0f}", r.comp_idx, r.ad_depth,
                    f"{r.rocket_ratio:.2f}", r.ad_count, f"{r.score:.2f}", r.note]
            for col, val in enumerate(vals):
                item = QtWidgets.QTableWidgetItem(str(val))
                if col != 0:
                    item.setTextAlignment(QtCore.Qt.AlignCenter)
                self.kw_table.setItem(row, col, item)
        self.log(f"[키워드] 추천 {len(recs)}개 표시. 3~5개 선택 후 저장하세요.")

    def _selected_keywords(self):
        rows = sorted({idx.row() for idx in self.kw_table.selectedIndexes()})
        return [self.kw_table.item(r, 0).text() for r in rows if self.kw_table.item(r, 0)]

    def do_recommend_title(self):
        if not self.ai_key:
            QtWidgets.QMessageBox.warning(self, "키 필요", "상품명 추천은 OpenAI(ChatGPT) API 키가 필요합니다.")
            return
        product = self.kw_product.currentText().strip()
        if not product:
            QtWidgets.QMessageBox.warning(self, "입력 필요", "상품을 먼저 선택하세요.")
            return
        kws = self._selected_keywords()
        if not kws:   # 선택 없으면 상위 전체
            kws = [self.kw_table.item(r, 0).text() for r in range(self.kw_table.rowCount())]
        kws = kws[:8]
        if not kws:
            QtWidgets.QMessageBox.warning(self, "키워드 필요", "먼저 '추천 실행'으로 키워드를 조사하세요.")
            return
        brand = self.product_business.get(product, "")
        key = self.ai_key
        self.log(f"[상품명] '{product[:24]}' + 키워드 {kws} → 추천 생성 중…")
        self.run_bg(lambda: recommend_title(product, kws, brand=brand, api_key=key),
                    on_done=self._show_title, btn=self.title_btn)

    def _show_title(self, title):
        self.log(f"[상품명] 추천 → {title}")
        QtWidgets.QApplication.clipboard().setText(title)
        QtWidgets.QMessageBox.information(self, "상품명 추천", f"제안 상품명(클립보드 복사됨):\n\n{title}")

    def save_keywords(self):
        kws = self._selected_keywords()
        if not (3 <= len(kws) <= 5):
            QtWidgets.QMessageBox.warning(self, "선택 개수", "3~5개를 선택하세요.")
            return
        product = self.kw_product.currentText().strip()
        if not product:
            QtWidgets.QMessageBox.warning(self, "상품 필요", "상품을 먼저 선택하세요.")
            return
        business = self.product_business.get(product, "")
        aid = next((a.account_id for a in (self.input_list.accounts if self.input_list else [])
                    if a.business_name == business and any(p.name == product for p in a.products)), "")
        gs_out = QtCore.QSettings("coupang-analytics", "ui").value("gsheet/output_url", "", type=str).strip()
        self.log(f"[키워드 저장] [{business}] {product} ← {kws} — 결과파일·결과 구글시트에 반영 중…")

        def task():   # 결과파일 그 상품 블록에 추가 + 결과 구글시트 반영(F2 — 예전엔 data/keywords.json 에 쓰기만 했음)
            try:
                return apply_manual_keywords(aid, business, product, kws, gsheet_output_url=gs_out, on_log=self.log)
            except ManualKeywordError as exc:   # 매칭 기록·결과파일·블록 없음 → 이유를 팝업으로
                return exc

        def done(res):
            if res is None:                     # 다른 실행이 진행 중(잠금) — run_bg 가 이미 로그로 안내
                return
            if isinstance(res, ManualKeywordError):
                self.log(f"[키워드 저장] ❌ {res}")
                QtWidgets.QMessageBox.warning(self, "저장 안 됨", str(res))
                return
            QtWidgets.QMessageBox.information(
                self, "저장 완료", f"{len(res)}개 키워드를 결과파일·결과 구글시트에 추가했습니다: {res}" if res
                else "선택한 키워드가 이미 모두 등록돼 있습니다(변경 없음).")
        self.run_bg(task, on_done=done, btn=self.kw_save_btn, exclusive=True, pipelinelock=True)

    # ── 순위 조회 ─────────────────────────────────────────────
    def do_rank(self):
        if self._guard_busy():
            return
        kw = self.rank_kw.text().strip()
        name = self.rank_name.text().strip()
        if not kw or not name:
            QtWidgets.QMessageBox.warning(self, "입력 필요", "키워드와 상품명 일부를 입력하세요.")
            return
        self.log(f"[순위] '{kw}' 에서 '{name}' 오가닉 순위 조회 중…")

        def task():
            px, ok = proxy_pool.public_search_proxy(self.log)   # 공개 검색 → 노출순위 프록시(D-031)
            if not ok:
                raise RuntimeError("노출순위 프록시 오류 — 직접연결로 검색하지 않음(설정 탭 프록시·proxies.txt 확인)")
            with WingBrowser(profile_dir=_PROFILE, offscreen=True, proxy=px, incognito=True) as wb:
                warmup(wb)
                return organic_rank(wb, kw, make_matcher(name_substr=name))
        self.run_bg(task, on_done=lambda r: self.log(
            f"[순위] 결과: {('오가닉 ' + str(r) + '위') if r else (str(config.RANK_SCAN_MAX) + '위 밖 → ' + str(config.RANK_SCAN_MAX) + '위')}"),
            btn=self.rank_btn, exclusive=True)
