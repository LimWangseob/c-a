"""정산 고정 표본 도구 오프라인 검증(D-506 ①④⑤⑥ · T-235) — 합성 결과로 대조 규칙만 시험(실 자료·실 계산·네트워크 없음).

기대(소유자 12-31 15:54 "모두 추천대로" · 원장 D-506):
  같은 결과 = 통과 · 금액 하나 바뀜 + 예고 없음 = 실패 · 예고 = 계정·달·칸·차이 원 단위로 같으면 통과(1원 다름·없는 차이 예고 = 실패)
  · 까닭 = D-번호|오류 수정만 · 원 미만 차이 = 같음 · 입력 복사본 파일 하나 바뀜 = 실패(무엇이 바뀌었는지) · 계산 오류·네트워크 시도
  · 금액 전부 0 = 실패 · accept = 예고와 같을 때만 기대 갱신·예고 → 기록·예고 비움.

    python tools/verify_settlement_fixed_sample.py
"""
from __future__ import annotations

import csv
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import settlement_fixed_sample as FS  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass


def ok(msg: str) -> None:
    print(f"  ✔ {msg}")


def res(settle: float = 1000.0, ad: float = -100.0, err: dict | None = None) -> dict:
    """settlement_sample 계산 결과 꼴(옛 = 요약·1쪽 · 새 = 계정×판매 달) 합성."""
    return {"old": {"acc1": {"요약": {"관리 지급액": 80, "정산 100% 일치(계정)": "일치", "사업자": "가"}, "1쪽": {"G": 80}}},
            "new": {"acc1 2026-11": {"settle_amount": settle, "pending_total": 0, "common": {"total_applied": 0},
                                     "lines": [{"name": "광고비", "amount": ad}]}},
            "오류": err or {}}


class Env:
    """임시 git 폴더·자료 폴더로 바꿔 끼움 + compute = 합성 결과."""

    def __init__(self, tmp: Path):
        self.tmp = tmp
        self.keep: dict = {}
        self.next = res()

    def __enter__(self):
        names = {"SPEC": "표본.json", "EXPECT": "기대.json", "NOTICE": "예고.csv", "NOTICE_LOG": "예고_기록.csv"}
        for n, f in names.items():
            self.keep[n] = getattr(FS, n)
            setattr(FS, n, self.tmp / "git" / f)
        self.keep["data_dir"], self.keep["compute"], self.keep["_head"] = FS.data_dir, FS.compute, FS._head
        FS.data_dir = lambda: self.tmp / "data"
        FS.compute = lambda src, store: json.loads(json.dumps(self.next))
        FS._head = lambda: "abc1234"
        inp = self.tmp / "data" / "입력" / "output"
        inp.mkdir(parents=True)
        (inp / "a.json").write_text("{}", encoding="utf-8")
        lst = FS.listing(self.tmp / "data" / "입력")
        FS._write(self.tmp / "data" / "입력_목록.json", lst)
        FS._write(FS.SPEC, {"계정": ["acc1"], "입력_해시": FS.total_hash(lst), "입력_파일수": len(lst)})
        FS._write(FS.EXPECT, FS.money(res()))
        self.notice([])
        return self

    def __exit__(self, *exc):
        for n, v in self.keep.items():
            setattr(FS, n, v)

    def notice(self, rows: list[list]) -> None:
        with FS.NOTICE.open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(FS.NOTICE_HEAD)
            w.writerows(rows)

    def check(self) -> list[str]:
        return FS.evaluate(Path("."))[0]


def f1_same_and_changed():
    print("[F1] 같은 결과 = 통과 · 금액 하나 바뀜 + 예고 없음 = 실패 · 원 미만 = 같음")
    with tempfile.TemporaryDirectory() as td, Env(Path(td)) as e:
        assert e.check() == [], e.check()
        e.next = res(settle=1000.4)
        assert e.check() == [], "원 미만 차이를 실패로 봄"
        e.next = res(settle=1250)
        f = e.check()
        assert len(f) == 1 and f[0].startswith("예고 없는 차이: acc1 | 2026-11 | 정산 금액 | 기대 1000.0 → 실제 1250 | 차이 250"), f
    ok("같음 = 통과 · 0.4원 = 같음 · 250원 바뀜(예고 없음) = 실패 줄에 계정·달·칸·차이")


def f2_notice_rules():
    print("[F2] 예고 = 원 단위로 같으면 통과 · 1원 다름·없는 차이 예고·까닭 꼴 틀림 = 실패")
    with tempfile.TemporaryDirectory() as td, Env(Path(td)) as e:
        e.next = res(settle=1250, ad=-130)
        e.notice([["acc1", "2026-11", "정산 금액", "250", "D-506"], ["acc1", "2026-11", "1~8 1. 광고비", "-30", "오류 수정"]])
        assert e.check() == [], e.check()
        e.notice([["acc1", "2026-11", "정산 금액", "251", "D-506"], ["acc1", "2026-11", "1~8 1. 광고비", "-30", "오류 수정"]])
        f = e.check()
        assert len(f) == 1 and "예고 없는 차이: acc1 | 2026-11 | 정산 금액" in f[0] and "(예고 금액 251)" in f[0], f
        e.notice([["acc1", "2026-11", "정산 금액", "250", "D-506"], ["acc1", "2026-11", "1~8 1. 광고비", "-30", "오류 수정"],
                  ["acc1", "옛", "요약 관리 지급액", "5", "D-506"]])
        f = e.check()
        assert f == ["맞지 않는 예고: acc1 | 옛 | 요약 관리 지급액 | 예고 5 — 실제 차이 없음"], f
        e.notice([["acc1", "2026-11", "정산 금액", "250", "규칙 바꿈"], ["acc1", "2026-11", "1~8 1. 광고비", "-30", "오류 수정"]])
        f = e.check()
        assert any("꼴 틀림" in x for x in f), f
    ok("예고 2줄 = 차이 2칸과 같음 → 통과 · 251(1원 다름) = 실패 · 차이 없는 칸 예고 = 실패 · 까닭 '규칙 바꿈' = 실패")


def f3_inputs_errors_zero():
    print("[F3] 입력 복사본 바뀜·계산 오류·네트워크 시도·금액 전부 0 = 실패")
    with tempfile.TemporaryDirectory() as td, Env(Path(td)) as e:
        (e.tmp / "data" / "입력" / "output" / "a.json").write_text('{"x": 1}', encoding="utf-8")
        f = e.check()
        assert f[0].startswith("입력 복사본 해시 다름") and "바뀜 output/a.json" in f, f
        (e.tmp / "data" / "입력" / "output" / "a.json").write_text("{}", encoding="utf-8")
        e.next = res(err={"네트워크": "네트워크 시도 2번"})
        assert any(x.startswith("계산 오류 네트워크") for x in e.check()), e.check()
        e.next = {"old": {"acc1": {"요약": {"관리 지급액": 0}, "1쪽": {}}}, "new": {}, "오류": {}}
        f = e.check()
        assert any("금액 전부 0" in x for x in f), f
    ok("입력 파일 하나 바뀜 = 실패(바뀐 파일 이름) · 네트워크 시도 = 실패 · 금액 전부 0 = 실패(D-506 ④)")


def f4_accept():
    print("[F4] accept — 예고와 같을 때만 기대 갱신 · 예고 → 기록(날짜·커밋) · 예고 비움 · 예고 없는 차이 = 반영 안 함")
    with tempfile.TemporaryDirectory() as td, Env(Path(td)) as e:
        e.next = res(settle=1250)
        before = FS.EXPECT.read_text(encoding="utf-8")
        assert FS.cmd_accept(type("A", (), {"src": Path(".")})()) == 1 and FS.EXPECT.read_text(encoding="utf-8") == before
        e.notice([["acc1", "2026-11", "정산 금액", "250", "D-506"]])
        assert FS.cmd_accept(type("A", (), {"src": Path(".")})()) == 0
        assert json.loads(FS.EXPECT.read_text(encoding="utf-8"))["acc1"]["2026-11"]["정산 금액"] == 1250
        log = FS.NOTICE_LOG.read_text(encoding="utf-8").splitlines()
        assert log[0].startswith("계정,달,칸,금액,까닭,반영 날짜") and log[1].startswith("acc1,2026-11,정산 금액,250,D-506,") \
            and log[1].endswith(",abc1234"), log
        assert FS.read_notices()[0] == [] and e.check() == [], e.check()
    ok("예고 없음 = 기대 그대로 · 예고 같음 = 기대 1250·기록 1줄·예고 비움 → 다음 대조 통과")


def main() -> int:
    f1_same_and_changed()
    f2_notice_rules()
    f3_inputs_errors_zero()
    f4_accept()
    print("정산 고정 표본 도구 오프라인 검증 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
