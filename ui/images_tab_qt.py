"""상세 이미지 탭(Qt 믹스인) — 사람이 창에서 상품을 열고 이미지 추출(반자동).

app_qt.py 에서 분리(800줄 상한 D-068 · 행동 불변). app_qt.App 이 상속한다(self 의 속성·도우미는 App 과 다른 믹스인이 제공 · 이 모듈은 app_qt 를 import 하지 않음).
"""
from __future__ import annotations

import os
from pathlib import Path

from PySide6 import QtCore, QtWidgets

from coupang_analytics.apppaths import output_dir as app_output_dir
from coupang_analytics.browser import find_chrome
from coupang_analytics import detail_images

_IMG_PROFILE = "data/chrome-images"   # 상세이미지 전용 Chrome 프로필(사용자가 여기 코팡 로그인 → warm 영속)
_IMG_CDP_PORT = 9222                  # 그 Chrome 을 디버그포트로 띄워 앱이 CDP 로 붙는다(A안)


class ImagesTabMixin:
    # ── 상세 이미지 탭(반자동: 사람이 창에서 상품을 열고 '이미지 추출') ──
    def _images_tab(self):
        w = QtWidgets.QWidget()
        v = QtWidgets.QVBoxLayout(w)
        v.setContentsMargins(12, 10, 12, 10)

        card = self._card("상품 상세페이지 이미지 추출 (내 Chrome 세션에 붙어 추출 · 필요할 때 1건씩)")
        cv = QtWidgets.QVBoxLayout(card)

        img_desc = QtWidgets.QLabel(
            "① '쿠팡용 크롬 실행' → 뜬 <b>내 Chrome</b>에서 (처음이면 쿠팡 로그인 후) <b>상품 상세페이지를 여세요</b>.<br>"
            "② 상품이 화면에 뜬 상태에서 '이미지 추출' → 그 탭에서 대표+상세설명 이미지를 저장합니다.<br>"
            "③ 다음 상품을 그 크롬에서 열고 또 '이미지 추출' — 필요할 때마다 반복.<br>"
            "앱은 브라우저를 새로 띄우지 않고 내 로그인·warm 세션에 붙어 읽기만 하므로 차단(Access Denied)이 없습니다.")
        img_desc.setWordWrap(True)   # 줄바꿈 자동 — 안 하면 한 줄로 붙어 창 최소폭이 과도하게 커짐
        cv.addWidget(img_desc)

        btns = QtWidgets.QHBoxLayout()
        self.img_launch_btn = QtWidgets.QPushButton("쿠팡용 크롬 실행")
        self.img_launch_btn.setToolTip(
            f"디버그 포트({_IMG_CDP_PORT})로 전용 Chrome 을 띄웁니다(프로필 영속 — 한 번 로그인하면 유지).\n"
            "그 창에서 상품을 여신 뒤 '이미지 추출'을 누르세요.")
        self.img_launch_btn.clicked.connect(self.do_img_launch_chrome)
        btns.addWidget(self.img_launch_btn)

        self.img_extract_btn = QtWidgets.QPushButton("이미지 추출")
        self.img_extract_btn.setObjectName("accent")
        self.img_extract_btn.setToolTip("그 Chrome 에 지금 열려 있는 상품 상세페이지에서 대표+상세 이미지를 저장합니다.")
        self.img_extract_btn.clicked.connect(self.do_img_extract)
        btns.addWidget(self.img_extract_btn)
        btns.addStretch(1)
        cv.addLayout(btns)

        fold = QtWidgets.QHBoxLayout()
        fold.addWidget(QtWidgets.QLabel("저장 폴더:"))
        self.img_dir_lbl = QtWidgets.QLabel(self._img_out_root())
        self.img_dir_lbl.setStyleSheet("color:#556; ")
        self.img_dir_lbl.setWordWrap(True)          # 긴 경로가 창 폭을 강제하지 않게
        self.img_dir_lbl.setMinimumWidth(0)
        fold.addWidget(self.img_dir_lbl, 1)
        opn = QtWidgets.QPushButton("폴더 열기")
        opn.clicked.connect(lambda: self._open_folder(self._img_out_root()))
        fold.addWidget(opn)
        cv.addLayout(fold)
        where = QtWidgets.QLabel("저장 폴더 변경은 '설정' 탭에서 합니다.")
        where.setObjectName("muted")
        cv.addWidget(where)

        v.addWidget(card)
        v.addStretch(1)
        return w

    # ── 상세 이미지(반자동) ────────────────────────────────────
    def _img_out_root(self) -> str:
        """상세이미지 저장 루트(QSettings 영속). 기본 = <기준폴더>/output/상세이미지."""
        st = QtCore.QSettings("coupang-analytics", "ui")
        default = str(app_output_dir() / "상세이미지")
        return st.value("dir/detail_images", default, type=str) or default

    def _img_change_dir(self):
        start = self._img_out_root()
        d = QtWidgets.QFileDialog.getExistingDirectory(self, "상세이미지 저장 폴더 선택", start)
        if d:
            QtCore.QSettings("coupang-analytics", "ui").setValue("dir/detail_images", d)
            for lbl in (self.img_dir_lbl, self.img_dir_set_lbl):   # 상세 이미지 탭 표시 + 설정 탭
                lbl.setText(d)

    def _open_folder(self, path: str):
        """폴더를 탐색기로 연다(없으면 생성). 파일 다운로드가 아니라 로컬 폴더 열기라 안전."""
        try:
            Path(path).mkdir(parents=True, exist_ok=True)
            os.startfile(path)   # Windows 전용(앱이 Windows 데스크톱 GUI)
        except Exception as exc:
            self.log(f"[상세이미지] 폴더 열기 실패({exc.__class__.__name__}: {exc})")

    @staticmethod
    def _port_open(port: int) -> bool:
        """localhost 포트가 열려 있는지(=디버그 Chrome 이 이미 떠 있는지) 빠르게 확인."""
        import socket
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            return s.connect_ex(("127.0.0.1", port)) == 0

    def do_img_launch_chrome(self):
        """상세이미지용 Chrome 을 디버그포트로 실행(전용 프로필·영속). 이미 떠 있으면 안내만."""
        if self._port_open(_IMG_CDP_PORT):
            self.log(f"[상세이미지] 쿠팡용 크롬이 이미 실행 중입니다(포트 {_IMG_CDP_PORT}). "
                     "그 창에서 상품을 열고 '이미지 추출'을 누르세요.")
            return
        from coupang_analytics.browser import _kill_profile_chrome
        import subprocess
        profile = str(Path(_IMG_PROFILE).resolve())   # 보존 폴더(프로젝트 루트)/data/chrome-images (CWD=루트)
        try:
            Path(profile).mkdir(parents=True, exist_ok=True)
            killed = _kill_profile_chrome(profile)   # 그 프로필 잔여 Chrome 정리(포트 미개방 방지)
            if killed:
                self.log(f"[상세이미지] 이 프로필의 잔여 Chrome {killed}개 정리")
            args = [
                find_chrome(),
                f"--remote-debugging-port={_IMG_CDP_PORT}",
                f"--user-data-dir={profile}",
                "--no-first-run", "--no-default-browser-check",
                "--disable-session-crashed-bubble", "--hide-crash-restore-bubble",
                "--disable-features=InfiniteSessionRestore",
                "about:blank",
            ]
            subprocess.Popen(args)
            self.log(f"[상세이미지] 쿠팡용 크롬을 띄웠습니다(포트 {_IMG_CDP_PORT}). "
                     "처음이면 쿠팡 로그인 후, 상품 상세페이지를 열고 '이미지 추출'을 누르세요.")
        except Exception as exc:
            self.log(f"[상세이미지][오류] 크롬 실행 실패: {exc.__class__.__name__}: {exc}")

    def do_img_extract(self):
        """디버그포트로 떠 있는 내 Chrome 에 붙어(CDP) 현재 상품 탭에서 이미지 추출(1회, 백그라운드)."""
        if not self._port_open(_IMG_CDP_PORT):
            QtWidgets.QMessageBox.information(
                self, "먼저 쿠팡용 크롬 실행",
                "'쿠팡용 크롬 실행'으로 크롬을 띄우고, 그 창에서 상품 상세페이지를 연 뒤 추출하세요.")
            return
        out_root = self._img_out_root()
        cdp_url = f"http://127.0.0.1:{_IMG_CDP_PORT}"
        self.log("[상세이미지] 내 Chrome 세션에 붙어 현재 상품 탭에서 추출 중...")

        def task():
            return detail_images.extract_via_cdp(cdp_url, out_root, log=self.log)
        self.run_bg(task, on_done=self._img_extract_done, btn=self.img_extract_btn)

    def _img_extract_done(self, res):
        """[GUI 스레드] 추출 결과 로그 + 저장폴더 열기."""
        if res is None:
            return
        if res.gallery or res.detail:
            self.log(f"[상세이미지] ✅ '{res.title[:40]}' — 대표 {len(res.gallery)} · "
                     f"상세 {len(res.detail)}장 저장(실패 {res.skipped}) → {res.out_dir}")
            self._open_folder(res.out_dir)
        else:
            self.log("[상세이미지] 추출된 이미지가 없습니다 — 상품 상세페이지가 열려 있는지 확인하세요.")
