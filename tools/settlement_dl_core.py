"""정산 받기 — 실행 중 바뀌는 공용 값(로그·폴더·시도표)과 공용 도우미.

settlement_download.py 에서 분리(800줄 상한 D-068 · 행동 불변). 시험이 바꿔 끼우는 대상은 이 모듈의 이름이다(부르는 쪽은 모두 `별칭.이름`).
"""
from __future__ import annotations

from datetime import date, datetime  # noqa: F401  (datetime = 정산 받기 모듈 전체가 읽는 시계 — 시험은 CORE.datetime 한 곳만 바꿈)
from pathlib import Path

from coupang_analytics import memory_log as ML  # noqa: E402
from coupang_analytics import settlement_retry as TR  # noqa: E402
from coupang_analytics import settlement_runlog as RL  # noqa: E402
from coupang_analytics.settlement_store import AMOUNTS, BASE, COSTS, FILES, JOBS, VERIFY  # noqa: E402,F401


GAP_SEC = (45, 75)                                      # 요청 사이 = 앱 반자동 순위 간격과 같게(소유자 2026-10-06)
LOOKUP_GAP_SEC = (3, 8)                                 # 조회·받기 사이(화면에서 넘겨 보는 정도)
AMOUNTS_FROM = date(2025, 11, 1)                        # 지급 내역 기록 시작 — 2026 첫 30% 줄의 70% 몫(2025-11·12 판매)·2025 보류(D-083)
LOG: RL.RunLog = None  # type: ignore[assignment]   # main() 에서 실행 시작 시 생성
CHANNELS: tuple = ()                                    # --channel 로 제한(비우면 윙·로켓그로스 둘 다)
ORIGINALS: Path | None = None                           # --originals: 받은 쿠팡 원본 그대로 복사할 증빙 폴더(D-062)
REUSE_FROM: Path | None = None                          # transfer-settle 만: 원장 정산 파일 폴더 — 같은 파일이면 요청 안 하고 복사(D-187)


def log(m: str) -> None:
    if LOG is None:
        print(m, flush=True)
    else:
        LOG.line(m)


TRIES: TR.Tries | None = None   # watch 회차의 계정·항목별 시도 횟수(D-373) — 사람이 부르는 명령(한 번만 돎)은 None = 지금 그대로


def _try_skip(name: str, item: str, data: str = "") -> str:
    """이번 회차에 그 계정·항목을 다시 시도하면 안 되는 이유('' = 시도) — 3번 소진·2차 인증·이번 바퀴에 이미 실패(D-373)."""
    return TRIES.why_not(name, item, data) if TRIES else ""


def _try_fail(name: str, item: str, reason: str, data: str = "", kind: str = TR.ERROR) -> None:
    """오류 1건을 회차 시도표·오류 로그(재시도_오류기록.csv + 실행 로그 줄)에 — 비밀 값은 넘기지 않음(사유 = 예외 글자)."""
    if TRIES:
        TRIES.fail(name, item, reason, data, kind)


def _try_ok(name: str, item: str, data: str = "") -> None:
    if TRIES:
        TRIES.ok(name, item, data)


MEMLOG = ML.Tracker("정산 프로세스")   # D-346 ④ 단계 경계 [메모리] 줄 · 회차 종합 한 줄(watch 1프로세스 = 1회차)


def _mem(stage: str, note: str = "") -> None:
    log(MEMLOG.line(stage, note=note))


class SessionSkip(Exception):
    """이 계정은 이번 실행에서 건너뜀(사용 중·비번 없음·로그인 미완료). kind = 로그인 실패 종류(settlement_retry — '' = 오류 아님:
    사용 중·비번 없음·잠금 · 접속 차단·그 밖 = 회차 3번까지 · 2차 인증 = 다시 시도 안 함 · 비밀번호 거부 = 지금 방식 · D-373)."""

    def __init__(self, msg: str, kind: str = ""):
        super().__init__(msg)
        self.kind = kind


class BlockDetected(Exception):
    """쿠팡 차단 화면(Access Denied 등) 감지 — 그 계정 즉시 중단."""


def _is_browser_closed(exc: BaseException) -> bool:
    """브라우저/탭이 닫혀 생긴 오류인지(차단이 아님). 00:10 앱 시작 시 reap_orphan_chrome 이 정산 Chrome 을
    같이 종료하면 playwright 가 TargetClosedError 를 던진다 — 이걸 '차단'·'연속 실패'로 세면 안 된다(일시적·재시도)."""
    name = exc.__class__.__name__
    msg = str(exc)
    return ("TargetClosed" in name
            or "Target page, context or browser has been closed" in msg
            or "has been closed" in msg
            or "Browser closed" in msg
            or "Connection closed" in msg)


EVIDENCE_JOBS = BASE / "증빙" / "_요청기록.json"      # 증빙 전용 요청 기록 — 앱 기록에 '받음'인 파일도 원본을 다시 받게
EVIDENCE_DIR = EVIDENCE_JOBS.parent                   # 자동 증빙 상위 폴더 = 배치(정산증빙_전체받기.bat --out output\정산\증빙)와 같은 곳


def _commit_text() -> str:
    from coupang_analytics import settlement_memory as MEM
    try:
        now, peak = MEM.commit_mb()
    except OSError as exc:                   # 숫자만 못 읽음 — 사유를 그 자리에 적음
        return f"확인 실패({exc.__class__.__name__})"
    return f"{now}MB(최고 {peak}MB)"


_RESERVE: list = [bytearray(16 << 20)]   # 메모리 바닥 때 풀어 기록할 여유(16MB · T-113) — 한 번만 씀


def _release_reserve() -> None:
    _RESERVE.clear()


def _note_memory_floor(step: str, exc: BaseException) -> None:
    """메모리 바닥(MemoryError)을 숨기지 않고 처리기록·_현재상태.txt 에 남긴다(T-113 (다) · fallback 아님 — 그 단계는 '실패')."""
    _release_reserve()
    reason = f"❌ 메모리 부족(MemoryError) — {step} 못 함 · 정산 프로세스 커밋 {_commit_text()} · PC 전체 메모리 바닥 의심(T-113)"
    LOG.record(RL.ALL, step, RL.FAIL, f"{exc.__class__.__name__}: {exc} — {reason}")
    LOG.heartbeat("작동중", reason)
