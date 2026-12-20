"""무인 자동 실행·재부팅 복구(Qt 믹스인) — --auto · --resume · 아침 보충 · 시간 제한 종료.

app_qt.py 에서 분리(800줄 상한 D-068 · 행동 불변). app_qt.App 이 상속한다(self 의 속성·도우미는 App 과 다른 믹스인이 제공 · 이 모듈은 app_qt 를 import 하지 않음).
"""
from __future__ import annotations

import threading
from datetime import datetime, timedelta

from PySide6 import QtCore, QtWidgets

from coupang_analytics import power
from coupang_analytics import contractor_stage, traffic_morning
from coupang_analytics.app_process import mark_app_finished
from coupang_analytics.pipeline import (
    master_exists, plan_run_mode, read_run_stage, resumable_progress, restore_master_from_gsheet)
from coupang_analytics import pipeline_stages
from coupang_analytics.pipeline_stages import StagePlan, plan_resume_stages
from coupang_analytics.pipeline_ranks import LAST_RANK
from coupang_analytics import run_result
from log_panel_qt import _LOG_ALL


TIMELIMIT_AT = (23, 55)   # 예약 작업 시간 제한(23시간 50분 · 00:10 시작 = 24:00) 5분 전 — 무인 앱 스스로 종료(D-461)


class AutoRunMixin:
    # ── 무인 자동 실행(--auto, 00:10 시작 · D-372 → **모든 처리 완주 후 종료**·강제종료 없음) ───────
    def start_auto(self):
        """무인 자동 실행 — 팝업 없이 **①반자동 판매수집 → ②키워드선정 → ③반자동 순위**, **모든 처리 완주 후에만 종료**(강제종료 없음).

        무인이어도 **처리 방식은 전부 반자동**(전체실행과 동일 조합·offscreen 전무): ①은 보이는 신뢰 창에서
        자동입력 로그인(Akamai 통과율↑), ②는 로그인 없이 쿠팡 자동완성+네이버+AI 선정, ③은 autosubmit 순위.
        사람 개입 0 전제: 입력·키 자동 로드, 확인 팝업 없음, 로그인 차단·2차인증 계정은 건너뜀(멈추지 않음),
        차단 시 쿨다운/자동재개. 절전은 실행 동안 방지. (2차인증은 사무실=신뢰 IP면 없이 통과.)
        """
        self.tabs.setCurrentWidget(self._collect_page)   # 무인 화면 = 전체 실행 탭(그 탭 로그 · T-19)
        self.log("== [무인 자동 실행] 시작 ==")
        power.keep_awake(True)
        if self.input_list is None:
            # 입력 자동 로드(_auto_load_input) 실패 → 바로 종료(구글 소스는 PC 엑셀로 대신 안 돌림·D-134). 위에 사유 로그가 있다
            self.log("[무인] ❌ 입력을 불러오지 못해 실행을 중단합니다 — 위 로그의 '[입력]' 사유를 확인하세요"
                     "(인터넷·구글시트 링크·서비스계정 편집 공유). 종료")
            return self._auto_quit()
        if self.naver_creds is None or not self.ai_key:
            self.log("[무인] 네이버/OpenAI 키 미설정 — 설정 후 재시도. 종료")
            return self._auto_quit()
        # ⚠ 06:00 강제 종료 폐지(소유자 2026-09-23): **어떤 경우에도 강제 종료 금지 — 모든 처리(①②③+재고
        # 역기록)가 끝난 뒤에만 _auto_done 으로 종료**한다. 순위·로그인 단계는 자체 서킷브레이커(쿨다운 MAX·
        # 연속차단)로 스스로 끝나므로 무한 대기하지 않는다. (예전 _schedule_auto_stop 은 06:00에 순위를 중간에
        # 끊고 60초 뒤 강제 종료했다 — 미처리분 발생·소유자 불가 판정.) 절전만 실행 동안 방지.
        df, dt, dlabel = self._run_dates()         # 판매조회=어제(D-1) · 칸=어제(판매일 D-368)
        meta = resumable_progress()
        gs_out = QtCore.QSettings("coupang-analytics", "ui").value("gsheet/output_url", "", type=str).strip()
        # fix ③: 마스터가 없지만 결과 구글시트가 있으면 복원(무인이라 팝업 없이 자동) → 첫 실행 오판·과거 통계 유실 방지.
        if not meta and not master_exists() and gs_out:
            self.log("[무인] 마스터가 없어 결과 구글시트에서 복원을 시도합니다…")
            restore_master_from_gsheet("output", gs_out, self.log)
        mode = plan_run_mode(False, False, meta, master_exists(), df, dt, dlabel)   # 이어서/이어쓰기/새 통계
        self._semi_stop = threading.Event()
        n = sum(len(a.products) for a in self.input_list.accounts)
        self.log(f"[무인] ①반자동 판매수집 → ②키워드선정 → ③반자동 순위 · 상품 {n}개 · "
                 f"기간 {mode.date_from}~{mode.date_to} · "
                 f"{'이어서' if mode.resume else ('이어쓰기' if mode.carry else '새 통계')}")
        il, naver_creds, key, stop = self.input_list, self.naver_creds, self.ai_key, self._semi_stop
        gs_in = QtCore.QSettings("coupang-analytics", "ui").value("gsheet/input_url", "", type=str).strip()
        # 무인이어도 **처리 방식은 반자동**(보이는 신뢰 창·실제 타이핑). 2차인증이 뜨는 계정만 건너뜀(멈춤 없음).
        # ① 미완료 계정은 run_full 이 끝에 즉시 1회 재시도(D-029). ③은 최신 날짜 칸.
        plan = StagePlan(resume=mode.resume)

        def task():
            try:
                self._stages_task(il, plan, naver_creds, key, gs_in, gs_out, date_from=mode.date_from,
                                  date_to=mode.date_to, date_label=mode.date_label, carry=mode.carry,
                                  should_stop=stop.is_set)
            except Exception as exc:                # 무인: 어떤 오류도 앱을 매달아두지 않게 로그 후 종료로
                self.log(f"[무인] 실행 중 오류: {exc.__class__.__name__}: {exc}")
            return None
        self.run_bg(task, on_done=self._auto_done, btn=None, pipelinelock=True)

    def _contractor_tick(self):
        """06:00 이 지났고 그날 실행 기록이 없으면 셀독 계약자별 상품 현황을 뒤에서 한 번(contractor_stage.run_daily ·
        로그인·브라우저 없음 → ①②③·정산과 같이 돌아도 됨 · 파이프라인 잠금 안 씀)."""
        now = datetime.now()
        if self._contractor_busy or not contractor_stage.daily_due(now):
            return
        why = contractor_stage.wait_reason(now)   # ① 이 아직 돎·이번 회차 ① 안 끝남 → 미룸(그날 자료가 다 모인 뒤 만듦)
        if why:
            if self._contractor_waited != now.date().isoformat():
                self._contractor_waited = now.date().isoformat()
                self.log_all(f"[계약자별 현황] ⏸ {why}")
            return
        il = self._contractor_input(now)
        if il is None:
            return
        self._contractor_busy = True
        key = self.ai_key

        def task():
            try:
                return contractor_stage.run_daily(il, now=now, ai_key=key or None, on_log=self.log)
            finally:
                self._contractor_busy = False
        with self._log_owner(_LOG_ALL):   # 이 작업 줄 = 모든 탭(어느 탭에서 시작한 작업도 아님)
            self.run_bg(task)

    def _contractor_input(self, now):
        """06:00 계약자 현황 만들기 직전 관리대장 다시 읽기(D-366 · 앱 시작 때와 같은 함수 · 화면 스레드) → 입력 · 못 읽으면 None.
        ①~③ 도는 중이면 다시 안 읽고 실행 시작 때 읽은 대장 그대로(③) · 못 읽으면 그날 한 번만 알리고 10분 뒤 다시(1분마다 구글 호출 안 함)."""
        if getattr(self, "_stages_running", False) and self.input_list is not None:
            return self.input_list
        if self._contractor_retry_at is not None and now < self._contractor_retry_at:
            return None
        with self._log_owner(_LOG_ALL):
            loaded = self._auto_load_input()
        if loaded:
            self._contractor_retry_at = None
            return self.input_list
        self._contractor_retry_at = now + timedelta(minutes=10)
        if self._contractor_warned != now.date().isoformat():
            self._contractor_warned = now.date().isoformat()
            self.log_all("[계약자별 현황] ⚠ 관리대장(입력)을 다시 읽지 못해 아직 못 만듦 — 10분마다 다시 읽고 읽히면 만듦"
                         "(지난 대장으로 대신 만들지 않음 · 위 '[입력]' 사유 확인)")
        return None

    def _auto_done(self, _result=None):
        left = LAST_RANK.get("unfilled")
        self.log(f"== [무인 자동 실행] 끝 — ⚠ 순위 빈 칸 {left}개 남음(로그 ❌·[순위요약] 확인) — 종료 =="
                 if left else "== [무인 자동 실행] 완료 — 종료 ==")
        if not self._wait_morning():
            self._auto_quit()

    def _wait_morning(self) -> bool:
        """무인 앱 종료를 08:00 아침 보충 뒤로 미룰지(D-374) — 이번 회차 ① 이 끝났고 그날 보충이 남았으면 켜 둔 채 기다림."""
        now = datetime.now()
        if not (traffic_morning.owed_today(now) and traffic_morning.sales_done(now)):
            return False
        self._morning_hold = True
        self.log_all(f"{traffic_morning.TAG} ⏳ 무인 앱 = {traffic_morning.MORNING_AT:%H:%M} 노출·방문자 아침 보충까지 "
                     "끝낸 뒤 종료(켜 둔 채 기다림)")
        return True

    def _morning_say(self, now, msg: str) -> None:
        """⏸ 줄은 그날 같은 이유로 한 번만(1분마다 되풀이 안 함)."""
        key = f"{now.date()}|{msg}"
        if self._morning_said != key:
            self._morning_said = key
            self.log_all(f"{traffic_morning.TAG} {msg}")

    def _timelimit_tick(self):
        """무인 앱 = 예약 작업 시간 제한(`deploy/install.ps1` 23시간 50분 · 00:10 시작 = 24:00) 5분 전에 지난 칸 보충 중이면
        멈추고(진행분 저장) 스스로 끝냄 — 판정 '시간 제한 종료(①②③ 완료)'(D-461). ①②③·재고 역기록 전이면 안 함
        (⛔무인 강제종료 금지 그대로 · 그때는 예약 작업이 닫음)."""
        now = datetime.now()
        if not self.auto or run_result.TIMELIMIT["on"] or (now.hour, now.minute) < TIMELIMIT_AT:
            return
        stop = getattr(self, "_semi_stop", None)
        if stop is None or not pipeline_stages.CATCHUP["on"]:
            return
        run_result.TIMELIMIT["on"] = True
        self.log_all(f"[앱 종료] ⏱ 예약 작업 시간 제한(24:00) 전 {now:%H:%M} — ①②③·재고 역기록은 끝남 · 지난 칸 보충을 "
                     "멈추고 진행분 저장 뒤 스스로 종료(D-461 · 남은 칸 = 다음 실행 지난 칸 보충)")
        stop.set()

    def _morning_tick(self):
        """08:00 이 지났고 그날 기록이 없으면 노출·방문자 아침 보충(traffic_morning.run_daily · 로그인 브라우저를 엶 →
        파이프라인 잠금·정산 계정 잠금을 그 안에서 쥠 · 이 창의 다른 실행이 돌면 기다림)."""
        now = datetime.now()
        if self._morning_busy:
            return
        busy = getattr(self, "_run_active", False) or getattr(self, "_stages_running", False)
        lock = self._pipe_lock_path()
        if not busy and traffic_morning.missed_today(now):   # 23:00 넘겨 그날 못 함 → ❌ 한 줄(다른 실행이 쥐면 그 실행 종합이 남김)
            traffic_morning.give_up(list(getattr(self.input_list, "accounts", None) or []), now=now, log=self.log_all,
                                    why="23:00 까지 시작 못 함(①②③·다른 실행이 파이프라인을 계속 씀 등 — 위 ⏸ 줄)",
                                    pipe_lock=lock)
        if self._morning_hold and not traffic_morning.owed_today(now):
            self._morning_hold = False
            return self._auto_quit()   # 무인 앱 = 보충 끝(또는 23:00 지남 · 못 함 줄 남긴 뒤) → 종료
        if not traffic_morning.daily_due(now):
            return
        why = traffic_morning.wait_reason(now) or ("이 창에서 다른 실행이 도는 중 — 끝나면 시작" if busy else "")
        if not why and traffic_morning.pipe_busy(lock):   # 관리대장 다시 읽기 전에 확인(D-366 취지 · 1분마다 구글 읽기 방지)
            why = "다른 창·무인 실행이 파이프라인을 쓰는 중 — 끝나면 시작"
        if why:
            return self._morning_say(now, f"⏸ {why}")
        if not self._morning_input(now):
            return
        self._morning_busy = self._run_active = True   # 이 창 버튼 실행 막음(_guard_busy · 로그인 브라우저 한 번에 하나)
        accounts, pw = list(self.input_list.accounts), self._account_pw
        gs_out = QtCore.QSettings("coupang-analytics", "ui").value("gsheet/output_url", "", type=str).strip()

        def task():
            try:
                res = traffic_morning.run_daily(accounts, now=now, get_password=pw, on_log=self.log,
                                                gsheet_url=gs_out, pipe_lock=lock)
                if res is None:
                    self._morning_say(now, "⏸ 다른 창·무인 실행이 파이프라인을 쓰는 중 — 끝나면 시작")
                return res
            except Exception as exc:   # 어떤 오류도 앱을 매달지 않음(그날 기록은 run_daily 가 남김 · 같은 날 되풀이 안 함)
                self.log(f"{traffic_morning.TAG} ❌ 실행 중 오류: {exc.__class__.__name__}: {exc}")
                return None
            finally:
                self._morning_busy = self._run_active = False
        with self._log_owner(_LOG_ALL):   # 이 작업 줄 = 모든 탭
            self.run_bg(task)

    def _morning_input(self, now) -> bool:
        """시작 직전 관리대장 다시 읽기(D-366 · 비밀번호 = 매 실행 현재 대장 값 D-012) · 못 읽으면 10분 뒤 다시(지난 대장으로 안 함)."""
        if self._morning_retry_at is not None and now < self._morning_retry_at:
            return False
        with self._log_owner(_LOG_ALL):
            loaded = self._auto_load_input()
        if loaded and self.input_list is not None:
            self._morning_retry_at = None
            return True
        self._morning_retry_at = now + timedelta(minutes=10)
        self._morning_say(now, "⚠ 관리대장(입력)을 다시 읽지 못해 아직 시작 못 함 — 10분마다 다시 읽음(위 '[입력]' 사유 확인)")
        return False

    def _auto_quit(self):
        self._quitting = True   # 무인이 스스로 끝냄 — 창 닫힘 기록(closeEvent)에 '사람이 닫음'을 안 씀
        mark_app_finished()   # D-020: 무인이 스스로 끝남 → 정산은 계속(그날 24:00 까지). 사람이 끄면 이 표시 없음 → 함께 종료
        power.keep_awake(False)
        QtWidgets.QApplication.quit()

    # ── 재부팅 복구(--resume): 재부팅으로 끊긴 '오늘 작업'만 이어서(없으면 조용히 종료) ──
    def start_resume(self):
        """재부팅 후 자동 실행 — 오늘 중단된 전체실행/무인 작업이 있으면 **판매수집은 건너뛰고 순위부터**
        이어서 완료한다(없으면 아무것도 안 하고 종료). 작업 스케줄러 '로그온 시' 트리거가 부른다.

        판단: `read_run_stage()`(단계 마커)와 `resumable_progress()`(①판매 진행중 파일)로 어디까지 했는지 본다.
          - 진행중 파일 있음 = ① 판매수집 중단 → ①부터 이어서(완료계정 건너뜀) + ②③.
          - 마커 'sales'  = ①만 끝남 → ②③.
          - 마커 'ranks'  = ②까지 끝남 → ③만.
          - 마커 'done'/없음 & 진행중 없음 = 이어서 할 것 없음 → 종료.
        재부팅 후 Windows 자동 로그인이 켜져 있어야 이 창(세션)이 떠서 동작한다(반자동은 잠긴 세션도 가능).
        """
        self.tabs.setCurrentWidget(self._collect_page)   # 복구 화면 = 전체 실행 탭(그 탭 로그 · T-19)
        marker = read_run_stage()
        prog = resumable_progress()
        plan = plan_resume_stages(marker, prog)
        if plan is None:
            self.log("[재부팅 복구] 오늘 이어서 할 중단 작업이 없습니다 — 종료")
            return None if self._wait_morning() else self._auto_quit()   # ①②③ 끝난 뒤 재부팅 = 08:00 보충은 이 앱이(D-374)
        if self.input_list is None:
            self.log("[재부팅 복구] 입력 엑셀/관리대장이 없어 이어서 불가 — 종료")
            return self._auto_quit()
        if self.naver_creds is None or not self.ai_key:
            self.log("[재부팅 복구] 네이버/OpenAI 키 미설정 — 종료")
            return self._auto_quit()

        power.keep_awake(True)   # 06:00 강제 종료 폐지(소유자 2026-09-23) — 이어서 하는 작업도 완주 후에만 종료
        self._semi_stop = threading.Event()
        stop = self._semi_stop
        df, dt, dlabel = self._run_dates()
        if prog:                                   # ①판매 진행중 = 원래 작업 실행날짜 라벨 유지(새벽 재부팅에도 시작일 기준)
            dlabel = prog.get("date_label") or dlabel
        carry = master_exists()
        il, naver_creds, key = self.input_list, self.naver_creds, self.ai_key
        gs_out = QtCore.QSettings("coupang-analytics", "ui").value("gsheet/output_url", "", type=str).strip()
        gs_in = QtCore.QSettings("coupang-analytics", "ui").value("gsheet/input_url", "", type=str).strip()
        stage = marker.get("stage") if marker else None
        self.log(f"== [재부팅 복구] 오늘 중단분 이어서 — 단계마커={stage!r}, 판매진행중={bool(prog)} → "
                 f"{'①판매+' if plan.sales else ''}{'②키워드+' if plan.keywords else ''}③순위 ==")

        def task():
            try:
                self._stages_task(il, plan, naver_creds, key, gs_in, gs_out, date_from=df, date_to=dt,
                                  date_label=dlabel, carry=carry, should_stop=stop.is_set)
            except Exception as exc:               # 복구도 무인이라 어떤 오류도 매달지 않고 로그 후 종료
                self.log(f"[재부팅 복구] 실행 중 오류: {exc.__class__.__name__}: {exc}")
            return None
        self.run_bg(task, on_done=self._auto_done, btn=None, pipelinelock=True)
