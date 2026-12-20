"""정산 받기 — 셀독전환자 정산 자료 받기(transfer-settle · 원장 정산 기록과 따로).

settlement_download.py 에서 분리(800줄 상한 D-068 · 행동 불변). 시험이 바꿔 끼우는 대상은 이 모듈의 이름이다(부르는 쪽은 모두 `별칭.이름`).
"""
from __future__ import annotations

import time

from coupang_analytics import settlement_jobs as SJ  # noqa: E402
from coupang_analytics import settlement_runlog as RL  # noqa: E402
from coupang_analytics import settlement_store as STORE  # noqa: E402
from coupang_analytics import settlement_wing_api as API  # noqa: E402

import settlement_dl_core as CORE  # noqa: E402
from settlement_dl_core import BlockDetected  # noqa: E402
import settlement_dl_accounts as ACCTS  # noqa: E402
from settlement_dl_session import _profile_busy  # noqa: E402
import settlement_dl_fetch as FETCH  # noqa: E402
import settlement_dl_rounds as ROUND  # noqa: E402
from settlement_dl_watch import _watch_app  # noqa: E402


def _use_transfer_store() -> None:
    """D-187 — 이 실행의 정산 기록 위치 = 셀독전환자 몫(output/정산_셀독전환/정산 · 원장 정산 기록과 섞지 않음 D-111 ⑥).
    증빙(evidence)의 JOBS 전환과 같은 방식 · 바꾸기 전 파일 폴더 = 재사용할 원장 정산 파일."""
    from coupang_analytics import transfer_settle as TS
    CORE.REUSE_FROM = CORE.FILES
    STORE.use_base(TS.STORE_DIR)
    CORE.BASE, CORE.JOBS, CORE.FILES, CORE.COSTS, CORE.AMOUNTS, CORE.VERIFY = STORE.BASE, STORE.JOBS, STORE.FILES, STORE.COSTS, STORE.AMOUNTS, STORE.VERIFY
    CORE.AMOUNTS_FROM = TS.FROM


def _transfer_work(args):
    """D-187 셀독전환자 한 계정 = 1단계와 같은 로그인·판정 → 원장 정산과 같은 요청(계정당 30건)·90초·받기 → (결과, 사유).
    잠금·사용 중 확인은 원장 정산과 같은 계정 잠금(output/정산/_잠금/{계정ID}.lock)·같은 Chrome 프로필 확인."""
    from coupang_analytics import transfer_login as TL
    from coupang_analytics import transfer_settle as TS
    from coupang_analytics.pipeline_sales import account_profile
    from coupang_analytics.registry_lock import RegistryLockError, registry_lock
    locks = CORE.REUSE_FROM.parent / "_잠금"

    def work(a, pws: list, stop_at) -> tuple[str, str]:
        acct, args.until_at = TS.settle_account(a), stop_at
        name = ACCTS.name_of(acct)
        CORE.LOG.heartbeat("작동중", f"실행 중: {name}")
        if _profile_busy(account_profile(a.account_id), until=stop_at):
            return TL.SKIP, "이 계정 Chrome 이 계속 실행 중(앱·원장 정산) — 다음 실행에서 다시"
        try:
            with registry_lock(locks / f"{a.account_id}.lock", wait_sec=5, on_log=CORE.log),                     TL.logged_in(a, pws, args.hidden, CORE.log) as (status, reason, b):
                CORE.LOG.record(name, "로그인", {TL.OK: RL.OK, TL.BLOCK: RL.BLOCK}.get(status, RL.FAIL), reason)
                if status != TL.OK:
                    return status, reason
                jobs = SJ.load_jobs(CORE.JOBS)
                FETCH.cmd_request(acct, b, args, jobs)
                time.sleep(90)
                FETCH.cmd_download(acct, b, args, jobs)
                return TL.OK, "로그인 됨 · 정산 자료 받기 끝(받은 파일 = 처리기록)"
        except RegistryLockError:
            return TL.SKIP, "원장 정산이 이 계정을 쓰는 중 — 다음 실행에서 다시"
        except BlockDetected as exc:
            CORE.LOG.error(name, "계정", exc, RL.BLOCK)
            return TL.BLOCK, f"정산 화면 차단 — {str(exc)[:80]}"
        except API.ServerBusy as exc:
            CORE.LOG.record(name, "계정", RL.WAIT, str(exc))
            return TL.SKIP, "쿠팡 서버 일시 오류 — 다음 실행에서 다시"
        except Exception as exc:                          # 처리기록·오류 로그(전체 추적) 남기고 '건너뜀'(transfer_settle)
            CORE.LOG.error(name, "계정", exc)
            raise
    return work


def _transfer_settle(args) -> int:
    """D-187 셀독전환자 정산 자료 받기(매일 18시 뒤 · §15 2단계) — 기록 위치 전환 → 기다림·계정 반복 → 누적 파일."""
    from coupang_analytics import transfer_settle as TS
    _use_transfer_store()
    TS.apply_args(args)
    CORE.LOG = RL.RunLog(CORE.BASE)
    CORE.LOG.heartbeat("작동중", "셀독전환자 정산 자료 받기")
    if args.parent:
        _watch_app(args.parent)
    rc = TS.main_cli(args, _transfer_work(args), CORE.log)
    CORE.LOG.summary(pending=ROUND._pending_jobs(), suspended=ROUND._suspended_pending())
    CORE.LOG.heartbeat("완료" if rc == 0 else "종료", f"셀독전환자 정산 자료 받기 · 종료코드 {rc}")
    return rc
