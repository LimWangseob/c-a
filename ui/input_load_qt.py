"""입력 불러오기(Qt 믹스인) — 관리대장·비밀번호 후보·API 키·구글 서비스 계정.

app_qt.py 에서 분리(800줄 상한 D-068 · 행동 불변). app_qt.App 이 상속한다(self 의 속성·도우미는 App 과 다른 믹스인이 제공 · 이 모듈은 app_qt 를 import 하지 않음).
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from PySide6 import QtCore, QtWidgets

from coupang_analytics import account_suspend, login_today, settlement_accounts, shopmine_sync
from coupang_analytics import holiday_source
from coupang_analytics import gsheet_api, gsheet_index
from coupang_analytics.input_list import (parse_input_list, parse_input_rows,
                                           parse_password_candidates,
                                           read_ledger_rows, read_xlsx_rows)
from coupang_analytics.promo_sheet import read_promo_sheet
from coupang_analytics.kw_volume import NaverCredentials, parse_credentials_file
from coupang_analytics import run_result
import registry_ui
from app_config_qt import _GS_LINKS, _cfg_save_shared


class InputLoadMixin:
    # ── 파일·키 로드 ──────────────────────────────────────────
    def _last_dir(self, key: str) -> str:
        """파일 대화상자 초기 폴더 = 직전에 그 용도로 연 폴더(QSettings 영속). 없으면 빈 문자열(기본 위치)."""
        return QtCore.QSettings("coupang-analytics", "ui").value(f"dir/{key}", "", type=str)

    def _remember_dir(self, key: str, path: str) -> None:
        """선택한 파일의 폴더를 그 용도의 '직전 폴더'로 저장 → 다음엔 그 폴더에서 열림."""
        QtCore.QSettings("coupang-analytics", "ui").setValue(f"dir/{key}", str(Path(path).parent))

    def load_input(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "입력 분석용 엑셀", self._last_dir("input"), "Excel (*.xlsx)")
        if not path:
            return
        self._remember_dir("input", path)
        self._apply_input(path, label=Path(path).name)
        _cfg_save_shared("file/input", str(path))   # 무인 자동로드용(config.json + 레지스트리)

    def _set_input_list(self, il, label: str) -> None:
        """파싱된 InputList 를 UI 상태(상품목록·라벨·로그)에 반영. 파일/구글시트 공용."""
        self.input_list = il
        self._pw_cands = {}                 # 대장 비번 후보(로더가 채움·D-012) — 입력 바뀌면 초기화
        self.product_business.clear()
        products = []
        for a in il.accounts:
            for p in a.products:
                products.append(p.name)
                self.product_business[p.name] = a.business_name
        self.kw_product.clear()
        self.kw_product.addItems(products)
        self.input_lbl.setText(f"{label}  (계정 {len(il.accounts)}, 상품 {len(products)})")
        self.log(f"[입력] {len(il.accounts)}계정 · 상품 {len(products)}개 로드 · 오류 {len(il.errors)}건")
        for e in il.errors[:5]:
            self.log(f"   - 입력오류: {e}")
        for s in il.struck[:8]:                     # 제외(상태=판매중지/삭제·취소선) 알림
            self.log(f"   · 제외: {s}")
        self._merge_output_marketing(il)            # 출력 계정목록의 직원 입력 마케팅 반영(권위 출처)

    def _merge_output_marketing(self, il) -> None:
        """출력 결과 구글시트 `계정목록`의 직원 입력 마케팅(D~F)을 입력 상품 모델에 병합.

        마케팅 권위 출처 = **출력 계정목록**(관리대장 아님). 출력 링크/서비스계정 미설정이면 조용히 건너뛴다
        (첫 실행엔 계정목록이 없을 수 있음 — 정상). 실패해도 입력 로드를 막지 않는다(로그만).
        """
        url = QtCore.QSettings("coupang-analytics", "ui").value("gsheet/output_url", "", type=str).strip()
        if not url:
            return
        try:
            if not gsheet_api.service_account_email(self.creds_store):
                return                              # 서비스계정 미등록 → 구글 기능 비활성(조용히)
            client = gsheet_api.GSheetClient(url, store=self.creds_store)
            merged = gsheet_index.apply_marketing(il.accounts, gsheet_index.read_marketing(client))
            if merged:
                self.log(f"[마케팅] 출력 계정목록에서 {merged}개 상품 마케팅 기간 반영(직원 입력 우선)")
        except gsheet_api.GSheetError as exc:
            self.log(f"[마케팅] 출력 계정목록 마케팅 읽기 건너뜀: {exc}")

    def _apply_input(self, path, label: str | None = None) -> bool:
        """PC 입력 엑셀 파싱·상품목록·비번 저장(수동/무인 공용). 영속은 호출부가 담당."""
        il = parse_input_list(path)
        self._set_input_list(il, label or Path(path).name)
        try:
            self._apply_pw_candidates(parse_password_candidates(read_xlsx_rows(path)))
        except Exception as exc:              # 비번 읽기 실패는 비치명(저장된 값으로 로그인·사유 명시)
            self.log(f"[비번] PC 엑셀 비밀번호 읽기 실패({exc.__class__.__name__}) — 저장된 비밀번호 사용")
        return True

    def _apply_pw_candidates(self, cands: dict) -> None:
        """관리대장 비번 후보 반영(매 로드 = 매 실행 대장과 비교·D-012). 첫 후보는 DPAPI 저장(빈 칸 계정은 기존 저장값 유지),
        한 계정 여러 줄의 값이 다르면 경고(행 번호·값 순서)하고 로그인 때 차례로 시도."""
        self._pw_cands = cands
        self._store_passwords_map({aid: c[0].password for aid, c in cands.items()}, quiet=True)
        try:                                  # D-190: 줄마다 다른 계정의 값2 도 저장(정산이 같은 값 차례로)
            settlement_accounts.save_ledger_alternates(self.creds_store, cands)
        except Exception as exc:              # 저장 실패 = 정산이 값1·원장만 씀(사유 남김·앱 로그인은 대장 후보 그대로)
            self.log(f"[비번] ⚠ 대장 둘째 비밀번호 값 저장 실패({exc.__class__.__name__}) — 정산은 값1·원장 값만 씀")
        for aid, cs in cands.items():
            if len(cs) > 1:
                order = " · ".join(f"값{k + 1}=행 {','.join(map(str, c.rows))}" for k, c in enumerate(cs))
                self.log(f"[비번] ⚠ {aid}: 관리대장 줄마다 비밀번호가 다름({order}) — 로그인 시 값1부터 차례로 시도"
                         "(최대 2개). 대장에서 이 계정 비밀번호를 한 값으로 맞춰 주세요")
            trimmed = sorted(r for c in cs for r in c.trimmed)
            if trimmed:   # D-018: 앞뒤 공백은 떼고 제출(대장 원문은 그대로라 정리 요청)
                self.log(f"[비번] ⚠ {aid}: 관리대장 행 {','.join(map(str, trimmed))} 비밀번호 앞뒤에 공백이 있어 "
                         "떼고 입력합니다. 대장에서 공백을 지워 주세요")

    def _on_input_source_changed(self, checked=True) -> None:
        """기본 입력 소스 라디오 변경 → input/source 영속(다음 시작 자동로드가 이 값을 따른다)."""
        if not checked:                 # 라디오 전환 시 꺼지는 쪽 신호는 무시(켜진 쪽만 1회 처리)
            return
        if self.src_registry_radio.isChecked():
            src, name = registry_ui.SOURCE_REGISTRY, "원장(관리중만)"
        elif self.src_gsheet_radio.isChecked():
            src, name = "gsheet", "구글시트 관리대장"
        else:
            src, name = "file", "PC 엑셀"
        _cfg_save_shared("input/source", src)
        self.log(f"[입력] 기본 입력 소스 = {name}"
                 + ("" if src == "gsheet" else " — 구글시트는 여전히 '관리대장에서 불러오기'로 수동 사용 가능"))

    def load_input_from_gsheet(self):
        """설정 탭에 등록한 관리대장(구글시트) 링크를 서비스계정으로 읽어 입력으로 적용(수동 버튼).

        rows 를 한 번 읽어 상품 파싱 + 비번 추출 둘 다 처리(API 호출 최소화). 비번은 즉시 DPAPI 저장.
        """
        url = self.gs_input_edit.text().strip()
        if not url:
            QtWidgets.QMessageBox.information(self, "링크 필요", "관리대장(입력) 구글시트 링크를 먼저 등록하세요.")
            return
        self.log("[입력] 관리대장(구글시트) 읽는 중…")
        try:
            self._apply_input_gsheet(url)
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "관리대장 읽기 실패", str(exc))
            self.log(f"[입력] 구글시트 읽기 실패({exc.__class__.__name__}): {exc}")

    def _apply_input_gsheet(self, url: str, persist: bool = True) -> bool:
        """관리대장 구글시트 → InputList 적용 + 비번 DPAPI 저장(수동/무인 공용). 실패는 예외로 올림.

        persist=False = 원장 로드 실패로 대신 읽는 경우 — 사용자가 고른 입력소스(원장)를 바꾸지 않는다."""
        title, rows, strike_grid = read_ledger_rows(url, store=self.creds_store)
        il = parse_input_rows(rows, strike_grid)
        try:                                       # D-086 관리대장 '체험단' 시트 → 체험단 시작일(실패해도 입력은 계속)
            il.promo = read_promo_sheet(url, store=self.creds_store, log=self.log)
            if il.promo is not None:
                self.log(f"[입력] 관리대장 체험단 시트 {len(il.promo)}줄 읽음")
        except Exception as exc:
            self.log(f"[입력] ⚠ 체험단 시트 읽기 실패 — 체험단 시작일은 지난 값 유지({exc.__class__.__name__}): {exc}")
        self._set_input_list(il, f"[구글시트] {title}")
        self._apply_pw_candidates(parse_password_candidates(rows))
        self._maybe_shopmine_sync(url, title, rows)   # 대장 읽을 때마다 샵마인 현재 비번 대조·반영(D-195·D-455 · 못 하면 ❌·실행 계속)
        self._maybe_account_suspend(url, title, rows, strike_grid)   # 정지 계정 대장 취소선 표기(D-199·비치명)
        if not persist:
            return True
        _cfg_save_shared("gsheet/input_url", url)
        _cfg_save_shared("input/source", "gsheet")   # 무인 자동로드가 구글시트를 우선하도록 표시
        if getattr(self, "src_gsheet_radio", None) is not None:
            self.src_gsheet_radio.setChecked(True)   # 기본 입력 소스 라디오도 구글시트로 동기화
        return True

    def _maybe_shopmine_sync(self, url: str, sheet: str, rows: list) -> None:
        """관리대장을 읽을 때마다(= 실행 시작마다 1번 · 무인 00:10·사람 실행·06:00·08:00) 샵마인 서버에서 쿠팡 위탁 계정
        '현재 비밀번호'를 받아 관리대장과 대조·반영(D-195·D-455 — 첫 동기화 날부터 반영 · 안전장치 ②⑤ 그대로).

        담당자가 샵마인만 고쳐 어긋난 대장 비번을 샵마인 현재값(진실 소스)으로 맞춘다. 대장을 고쳤으면 비밀번호 후보를
        그 자리에서 다시 반영(T-160 ④). 못 함(자격 없음·거부·서버 실패·예외) = ❌ 로그 + 이 실행 [실행 결과 종합] 오류 +
        화면 위 빨간 안내 — ①②③·정산은 계속(D-455 ③). 자격 저장 = 설정 탭 '샵마인 로그인 입력'."""
        reg_url = QtCore.QSettings("coupang-analytics", "ui").value(registry_ui.KEY_URL, "", type=str).strip()
        msg = shopmine_sync.run_start_hook(
            url, sheet, rows, store=self.creds_store, log=self.log,
            on_applied=lambda new_rows: self._apply_pw_candidates(parse_password_candidates(new_rows)),
            registry_url=reg_url)   # D-456 관리대장에 없는 정산 계정 = 원장 비밀번호 칸·정산 로그인 후보
        run_result.PREP_ERRORS[:] = [msg] if msg else []
        try:
            held = login_today.held_notice()   # D-460 같은 값 2일 거부로 멈춘 계정 = 같은 빨간 안내에 한 줄
        except (OSError, ValueError) as exc:
            held = f"⚠ 멈춘 비밀번호 기록 읽기 실패({exc.__class__.__name__}) — 로그인은 평소대로"
        if held:
            self.log(f"[비번] {held}")
        text = "\n".join(x for x in ("❌ 샵마인 " + msg.removeprefix("[샵마인] ❌ ") if msg else "", held) if x)
        self.shopmine_alert.setText(text)
        self.shopmine_alert.setVisible(bool(text))

    def _maybe_account_suspend(self, url: str, sheet: str, rows: list, strike_grid: list) -> None:
        """로그인 때 감지해 둔 정지(승인 반려) 계정을 관리대장 계정아이디 취소선으로 표기(D-199·비치명).

        앱이 ① 로그인 직후 b.is_suspended()로 감지한 정지 계정을 `_계정정지.json`에 쌓아 둔다. 여기서는 관리대장
        현재 취소선 상태(struck)를 보고 **아직 안 친 계정만** 친다(멱등·사람이 떼면 자동 재표기). 되쓰기 전 구글시트
        탭 백업 먼저. 정상 전환 해제는 런타임 게이트가 상태 파일에서 빼고, 사람이 취소선을 떼면 다음 회차 수집 재개.
        정지 계정이 없으면(흔한 경우) 아무것도 안 한다. 실패는 **비치명**(로그만·본 실행 계속)."""
        try:
            if not account_suspend.suspended_ids():
                return
            struck = account_suspend.struck_accounts(rows, strike_grid)
            client = gsheet_api.GSheetClient(url, store=self.creds_store)
            res = account_suspend.apply_strikes(client, sheet, rows, struck_now=struck, log=self.log)
            if res.get("strike"):
                self.log(f"[계정정지] 관리대장 취소선 표기 {len(res['strike'])}계정 — 다음 회차부터 수집 제외")
        except Exception as exc:                         # noqa: BLE001  보조 기능 — 사유만 남기고 본 실행 계속
            self.log(f"[계정정지] 취소선 표기 건너뜀(비치명·{exc.__class__.__name__}): {exc}")

    def _auto_load_input(self) -> bool:
        """입력 자동 로드(무인 실행·재시작 후) — 구글 소스 실패 = 오류·실행 안 함(registry_ui.auto_load_input·D-134)."""
        st = QtCore.QSettings("coupang-analytics", "ui")
        return registry_ui.auto_load_input(
            st.value("input/source", "", type=str), st.value("gsheet/input_url", "", type=str),
            st.value(registry_ui.KEY_URL, "", type=str).strip(), st.value("file/input", "", type=str),
            from_registry=self._apply_input_registry,
            from_ledger=lambda url, persist: self._apply_input_gsheet(url, persist=persist),
            from_file=self._apply_input, log=self.log)

    def _store_passwords_map(self, pw_map: dict, quiet=False) -> int:
        """{계정아이디: 비밀번호} 를 DPAPI(이 PC 전용)로 저장. 관리대장(파일/구글시트) 공용.

        비번은 관리대장(입력)에서만 오며 결과 구글시트엔 저장하지 않는다(출력물 평문 금지).
        """
        saved = 0
        for aid, pw in pw_map.items():
            try:
                self.creds_store.set_password(aid, pw)
                saved += 1
            except Exception as exc:
                self.log(f"[비번] {aid} 저장 실패: {exc.__class__.__name__}")
        if saved:
            self.log(f"[비번] {saved}개 계정 비밀번호 저장됨 (이 PC 전용 암호화, 공유·git 안 됨). 순차 로그인 시 자동입력.")
        elif not quiet:
            self.log("[비번] 비밀번호를 찾지 못했습니다 (계정아이디/비밀번호 컬럼 확인).")
        return saved

    def _account_pw(self, account_id):
        cs = getattr(self, "_pw_cands", {}).get(account_id) or []
        if len(cs) > 1:                       # 대장 줄마다 다른 값 → 후보 목록(파이프라인이 차례로 시도·D-012)
            return [c.password for c in cs]
        try:
            return self.creds_store.get_password(account_id) or None
        except Exception:
            return None

    def load_naver(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "네이버 검색광고 API 키 파일", self._last_dir("naver"), "Text (*.txt);;All (*.*)")
        if not path:
            return
        self._remember_dir("naver", path)
        c = self.naver_creds = parse_credentials_file(path)
        self.naver_lbl.setText(f"{Path(path).name}  (고객 {c.customer_id})")
        try:
            self.creds_store.set_password("__naver__", json.dumps(
                {"customer_id": c.customer_id, "api_key": c.api_key, "secret_key": c.secret_key}))
            self.log("[네이버] API 키 로드·저장됨 (다음 실행부터 자동)")
        except Exception as exc:
            self.log(f"[네이버] 로드됨(저장 실패: {exc.__class__.__name__})")

    def load_openai(self):
        key, ok = QtWidgets.QInputDialog.getText(
            self, "OpenAI API 키", "sk-... 키를 입력하세요", QtWidgets.QLineEdit.Password)
        if not (ok and key):
            return
        self.ai_key = key.strip()
        self.openai_lbl.setText("(OpenAI 키: 입력됨 — 저장됨)")
        try:
            self.creds_store.set_password("__openai__", self.ai_key)
            self.log("[OpenAI] API 키 입력·저장됨 (다음 실행부터 자동)")
        except Exception as exc:
            self.log(f"[OpenAI] 입력됨(저장 실패: {exc.__class__.__name__})")

    def load_holiday_key(self):
        """공휴일 API 키(data.go.kr 특일정보 서비스키) 입력 → DPAPI 저장(정산 지급일 계산용)."""
        key, ok = QtWidgets.QInputDialog.getText(
            self, "공휴일 API 키", "data.go.kr '한국천문연구원 특일정보' 서비스키(일반 인증키)를 입력하세요",
            QtWidgets.QLineEdit.Password)
        if not (ok and key.strip()):
            return
        try:
            self.creds_store.set_password(holiday_source.CRED_KEY, key.strip())
        except Exception as exc:
            self.log(f"[공휴일] 키 저장 실패({exc.__class__.__name__}): {exc}")
            return
        self.holiday_lbl.setText("(공휴일 API 키: 입력됨 — 저장됨)")
        self.log("[공휴일] API 키 입력·저장됨 — [연결 확인]으로 동작을 확인하세요")

    def check_holiday_key(self):
        """저장된 공휴일 키로 올해 공휴일 조회(네트워크) — 실패는 로그·라벨에 이유를 남긴다."""
        year = date.today().year
        self.log(f"[공휴일] {year}년 공휴일 조회로 키 확인 중…")

        def done(n):
            self.holiday_lbl.setText(f"(공휴일 API 키: 연결됨 — {year}년 공휴일 {n}일)")
            self.log(f"[공휴일] 연결 확인 OK — {year}년 공휴일 {n}일")
        self.run_bg(lambda: len(holiday_source.fetch_from_store(self.creds_store)(year)),
                    on_done=done, btn=self.holiday_chk_btn)

    def load_service_account(self):
        """서비스계정 JSON 키 파일을 선택 → 검증 후 DPAPI 저장(이 PC 전용). 이메일 표시.

        원본 JSON 은 앱이 별도로 남기지 않는다(credstore 암호화만). 대상 시트를 이 이메일에 공유해야 접근 가능.
        """
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "서비스계정 키 (JSON)", self._last_dir("sa"), "JSON (*.json);;All (*.*)")
        if not path:
            return
        self._remember_dir("sa", path)
        try:
            raw = Path(path).read_text(encoding="utf-8")
            email = gsheet_api.store_sa_json(raw, self.creds_store)
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, "서비스계정 키 오류", str(exc))
            self.log(f"[구글] 서비스계정 키 등록 실패: {exc}")
            return
        self.sa_lbl.setText(f"서비스계정: {email}  (이 주소에 시트를 공유하세요)")
        self.log(f"[구글] 서비스계정 키 등록·저장됨 — {email}")

    def _check_gsheet(self, kind: str):
        """등록한 구글시트 링크로 실제 접속해 제목·시트목록을 확인(권한/공유 상태 즉시 진단)."""
        key, who = _GS_LINKS[kind]
        url = self._gs_edits[kind].text().strip()
        if not url:
            QtWidgets.QMessageBox.information(self, "링크 필요", f"{who} 구글시트 링크를 먼저 입력하세요.")
            return
        # 편집 중 값도 즉시 저장(editingFinished 미발생 상태 대비)
        _cfg_save_shared(key, url)
        self._refresh_link_state(kind)
        try:
            title, sheets = gsheet_api.check_access(url, store=self.creds_store)
        except gsheet_api.GSheetError as exc:
            self._set_gs_status(kind, False, str(exc))
            QtWidgets.QMessageBox.warning(self, "연결 실패", str(exc))
            self.log(f"[구글] {who} 연결 실패: {exc}")
            return
        self._set_gs_status(kind, True, f"'{title}' (시트 {len(sheets)}개)")
        preview = ", ".join(sheets[:8]) + (" …" if len(sheets) > 8 else "")
        QtWidgets.QMessageBox.information(
            self, "연결 성공", f"'{title}'\n시트 {len(sheets)}개: {preview}")
        self.log(f"[구글] {who} 연결 확인 OK — '{title}' (시트 {len(sheets)}개)")

    def _load_saved_secrets(self):
        try:
            email = gsheet_api.service_account_email(self.creds_store)
        except Exception as exc:
            email = None
            self.log(f"[구글] 저장된 서비스계정 키 확인 실패: {exc}")
        if email:
            self.sa_lbl.setText(f"서비스계정: {email}  (저장됨 — 자동 로드)")
            self.log(f"[구글] 저장된 서비스계정 키 자동 로드됨 — {email}")
        try:
            nj = self.creds_store.get_password("__naver__")
        except Exception:
            nj = None
        if nj:
            d = json.loads(nj)
            self.naver_creds = NaverCredentials(d["customer_id"], d["api_key"], d["secret_key"])
            self.naver_lbl.setText(f"저장된 네이버 키 (고객 {d['customer_id']})")
            self.log("[네이버] 저장된 키 자동 로드됨")
        try:
            ak = self.creds_store.get_password("__openai__")
        except Exception:
            ak = None
        if ak:
            self.ai_key = ak
            self.openai_lbl.setText("(OpenAI 키: 저장됨 — 자동 로드)")
            self.log("[OpenAI] 저장된 키 자동 로드됨")
        try:
            hk = self.creds_store.get_password(holiday_source.CRED_KEY)
        except Exception:
            hk = None
        if hk:
            self.holiday_lbl.setText("(공휴일 API 키: 저장됨 — 자동 로드)")
        self._show_saved_shopmine()   # 샵마인 로그인 저장 상태(미입력/저장됨/거부 · 값 없음 D-389)
