"""판정표 4부 — ④ 신규계약자 짝(D-501 · D-500 · T-234 단계 2).

기대(원장 D-501 ①②④ · D-500 · D-471 ② · 통제 시작문 T-234 ⓐⓑⓒ):
  층 = 확정 `신규계약자_계약일.json`(읽기만 · 해시 그대로 · 계정 단위 확정 우선) → 규칙 = 계약자 = 대표자 AND 사업자 같음(법인 표시·띄어쓰기·
  하이픈 무시)인 계정이 딱 하나 → AI = 남는 행만 · 2번 같음만 보관소(`판정_자동\\신규계약자_짝.json`) · 다름 = 기록 안 함 · 규칙 판정 = 보관소에 안 씀
  엑셀 없음 = 계약일 ② 지금과 같음 · 계정마다 가장 이른 계약일 · '없음' 답 = 짝 없음 · AI = 배치·손 실행 모두 켬(D-504) · judge_ai False = 끔
실 API 호출 없음(가짜 ask).

    python tools/verify_judge_part4.py
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
try:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]  # 게이트(파이프 cp949)에서 ✓ 출력 오류 방지
except AttributeError:
    pass

from coupang_analytics import judge_core as JC  # noqa: E402
from coupang_analytics import judge_newcontract as JN  # noqa: E402
from coupang_analytics import settlement_contract_start as CS  # noqa: E402
from coupang_analytics import settlement_statement_context as CTX  # noqa: E402
from coupang_analytics import statement_jobs_consignor as JOB  # noqa: E402

XLSX = "신규계약자현황_26.12.31.xlsx"
CONFIRMED = {"계정": {"accA": {"계약일": "2026-06-04", "근거": f"{XLSX} '신규계약' 9행 E열 2026-06-04 · 계약자 김가 · 사업자 가상사 · 행→계정 짝 = 사람"}}}
PEOPLE = [("accA", "김가", "가상사"), ("accB", "이나", "나무-마켓"), ("accC", "박다", "다온"), ("accD", "최라", "라온"), ("accE", "최라", "라온")]
ROWS = [  # (계약자, 사업자, 계약일) — 머리 줄 아래 4행부터
    ("김가", "가상사", datetime(2026, 11, 1)),       # 4 확정 계정 accA 의 다른 행(확정 계정 = 확정 날짜 그대로)
    ("이나", "나무 마켓", datetime(2026, 8, 7)),     # 5 규칙 → accB(띄어쓰기·하이픈 무시)
    ("이나", "㈜나무마켓", datetime(2026, 7, 1)),     # 6 규칙 → accB(더 이른 날 = accB 계약일)
    ("박다", "다온상회", datetime(2026, 5, 14)),     # 7 대표자만 같음 → AI → accC
    ("최라", "라온", datetime(2026, 3, 27)),         # 8 같은 이름·사업자 계정 2개 → 규칙 못 정함 → AI 2번 다름 → 기록 안 함
    ("김가", "가상사", datetime(2026, 6, 4)),        # 9 확정 키
    ("홍길", "길상사", datetime(2026, 2, 2)),        # 10 AI '없음'
    ("정마", "마상사", "-"),                         # 11 계약일 날짜 아님 → 뺌
]


def ok(msg: str) -> None:
    print("  ✓", msg)


def _inputs(with_xlsx: bool = True) -> Path:
    d = Path(tempfile.mkdtemp()) / "입력"
    d.mkdir()
    (d / CS.INPUT).write_text(json.dumps(CONFIRMED, ensure_ascii=False), encoding="utf-8")
    with (d / CTX.MAP_CSV).open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["정산 계정명", "대표자", "사업자", "계정ID", "출처"])
        for aid, rep, co in PEOPLE[:3]:
            w.writerow([f"{rep}-{co}-{aid}", rep, co, aid, "관리대장"])
    (d / CTX.LEDGER_JSON).write_text(json.dumps({"accounts": [{"id": a, "rep": r, "label": c} for a, r, c in PEOPLE[2:]]},
                                                ensure_ascii=False), encoding="utf-8")
    if with_xlsx:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = JN.SHEET
        ws.cell(2, 2, "<신규 계약자 현황>")
        for k, h in enumerate(("계약자", "사업자", "공급자", "계약일", "만기일"), 2):
            ws.cell(3, k, h)
        for n, (p, c, day) in enumerate(ROWS, 4):
            ws.cell(n, 2, p)
            ws.cell(n, 3, c)
            ws.cell(n, 5, day)
        wb.save(d / XLSX)
    return d


def _args(d: Path) -> CTX.StatementArgs:
    return CTX.StatementArgs(out=d / "out", managed_output=d, settle_dir=d, stats=d, basis="2026-12-31", inputs=d, issued="2026-12-31")


def _ask(answer, calls: list | None = None):
    """가짜 ask — 질문 줄의 계약자 이름으로 답(실 API 없음) · answer(계약자, 몇 번째 호출)."""
    def ask(system: str, user: str) -> dict:
        if calls is not None:
            calls.append(user)
        items = []
        for line in user.splitlines():
            m = re.match(r"L\d+: id=(\S+) · 계약자 '(.*?)' ·", line)
            if m:
                items.append({"id": m.group(1), "verdict": answer(m.group(2), len(calls or [])), "reason": "가짜"})
        return {"items": items}
    return ask


def _answer(person: str, k: int) -> str:
    return {"박다": "accC", "홍길": JN.NONE}.get(person) or ("accD" if k % 2 else "accE")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_read_and_rule() -> None:
    d = _inputs()
    notes: list = []
    rows = JN.read_rows(d / XLSX, notes)
    assert [r.no for r in rows] == [4, 5, 6, 7, 8, 9, 10] and rows[0].day == "2026-11-01", rows
    assert any("날짜가 아닌 행 1개" in n for n in notes), notes
    ppl = CTX.people(_args(d))
    assert {p["계정ID"] for p in ppl} == {"accA", "accB", "accC", "accD", "accE"}, ppl
    by = {r.no: JN.rule(r, ppl) for r in rows}
    assert by[5].value == "accB" and by[6].value == "accB" and by[5].stage == JC.RULE, by
    assert by[7] is None and by[8] is None and by[10] is None, by     # 대표자만 같음 · 같은 이름 계정 2개 · 없음 = 못 정함
    ok("머리 줄 찾기 · 날짜 아닌 행 = 빼고 사유 · 규칙 = 대표자·사업자 같음 한 계정만(대표자만·둘 이상 = 못 정함)")


def test_layers_ai_and_dates() -> None:
    d = _inputs()
    before = _sha(d / CS.INPUT)
    ppl = CTX.people(_args(d))
    notes: list = []
    ld = JN.load(d, CS.confirmed_sheet(d, notes), ppl, notes)
    assert ld is not None
    assert ld.got["김가|가상사|2026-06-04"].stage == JC.FIXED, ld.got
    assert sorted(r.no for r in ld.pending) == [7, 8, 10], ld.pending
    assert ld.got["김가|가상사|2026-11-01"].value == "accA"                  # 4 = 확정 계정의 다른 행 → 규칙 accA(확정 날짜가 이김)
    calls: list = []
    logs: list = []
    got = JN.judge(ld.store, ld.pending, ppl, lambda: _ask(_answer, calls), logs.append)
    assert len(calls) == 2 and "accA: 대표자 김가" in JN.system_text(ppl)
    assert got == {"박다|다온상회|2026-05-14": "accC", "홍길|길상사|2026-02-02": JN.NONE}, got
    auto = json.loads((JC.auto_dir(d) / f"{JN.TABLE}.json").read_text(encoding="utf-8"))["판정"]
    assert set(auto) == set(got) and all(v["단계"] == JC.AI for v in auto.values()), auto   # 규칙 판정·다름 = 보관소에 없음
    assert any("확인 필요 8행" in x for x in logs), logs
    assert _sha(d / CS.INPUT) == before
    notes2: list = []
    dates = JN.extra_dates(d, CS.confirmed_sheet(d, notes2), ppl, notes2)
    assert set(dates) == {"accB", "accC"}, dates                         # accA = 확정 계정(확정 날짜 그대로) · 홍길 = 없음 · 8행 = 짝 없음
    assert dates["accB"][0] == "2026-07-01" and "6행" in dates["accB"][1] and "[규칙 · D-501]" in dates["accB"][1], dates
    assert dates["accC"][0] == "2026-05-14" and "[AI · D-501]" in dates["accC"][1], dates
    assert any("짝 못 정한 행 1개(8행)" in n for n in notes2), notes2
    ok("확정 = 잠금(해시 그대로 · 확정 계정 날짜 우선) · 규칙 = 보관소 안 씀 · AI 2번 같음만 기록 · 다름 = 기록 안 함 · 계정마다 가장 이른 날")


def test_contract_start_load() -> None:
    d = _inputs()
    ppl = CTX.people(_args(d))
    sel = d / "없는_셀독"
    plain, _ = CS.load(sel, d)
    assert set(plain) == {"accA"}, plain                                  # people 없음 = 지금과 같음(확정 json 만)
    got, notes = CS.load(sel, d, ppl)
    assert set(got) == {"accA", "accB"} and got["accA"].day == "2026-06-04" and got["accB"].day == "2026-07-01", got
    assert "신규계약자현황" in got["accB"].how and "[규칙 · D-501]" in got["accB"].how, got["accB"]
    d2 = _inputs(with_xlsx=False)
    none_x, _ = CS.load(sel, d2, CTX.people(_args(d2)))
    assert set(none_x) == {"accA"} and not JC.auto_dir(d2).exists(), none_x   # 엑셀 없음 = 지금과 같음
    d3 = _inputs()
    (d3 / "신규계약자현황_옛.xlsx").write_bytes((d3 / XLSX).read_bytes())
    two, notes3 = CS.load(sel, d3, CTX.people(_args(d3)))
    assert set(two) == {"accA"} and any("엑셀 2개" in n for n in notes3), notes3
    ok("계약일 ② = 확정 + 엑셀 규칙·AI 짝(확정에 없는 계정만) · people 없음·엑셀 없음 = 지금과 같음 · 엑셀 2개 = 안 읽고 사유")


def test_batch_switch() -> None:
    d = _inputs()
    calls: list = []
    JOB.judge_newcontract(_args(d), {"run_id": "x"}, print)                       # 손 실행 = AI 안 부름
    assert not JC.auto_dir(d).exists()
    JOB.judge_newcontract(_args(d), {"judge_ask": _ask(_answer, calls)}, print)
    assert len(calls) == 2 and (JC.auto_dir(d) / f"{JN.TABLE}.json").is_file()
    d2 = _inputs()
    logs: list = []

    def boom(system: str, user: str) -> dict:
        raise OSError("연결 끊김")
    JOB.judge_newcontract(_args(d2), {"judge_ask": boom}, logs.append)
    assert any("그날 판정 없음" in x for x in logs) and not JC.auto_dir(d2).exists(), logs
    assert JOB.judge_ask_maker({"cycle": "1"}, print) is not None and JOB.judge_ask_maker({}, print) is not None
    assert JOB.judge_ask_maker({"judge_ai": False}, print) is None
    ok("배치·손 실행 꼴 = AI 켬(D-504) · judge_ai False = 끔 · 호출 실패 = 사유 로그 · 기록 없음")


def main() -> int:
    test_read_and_rule()
    test_layers_ai_and_dates()
    test_contract_start_load()
    test_batch_switch()
    print("판정표 4부(신규계약자 짝) 오프라인 검증 통과")
    return 0


if __name__ == "__main__":
    sys.exit(main())
