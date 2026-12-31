"""위탁자 정산서 검증 — test_d260_month_summary_page ~ test_new23_cross_week_flag (14개).

verify_consignor_statement_offline.py 에서 분리(800줄 상한 D-068 · 행동 불변). 실행은 verify_consignor_statement_offline.py 하나로 한다(게이트 목록도 그 파일).
"""
from __future__ import annotations

from verify_consignor_statement_common import (  # noqa: E402
    FakeClient, ISSUED, ROOT, SheetClient, _bold_at, _tool, decision_text_errors, page_errors,
    structure_errors, synthetic, texts)

import contextlib
import importlib.util
import io
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace

from coupang_analytics import settlement_consignor_gsheet as GS  # noqa: E402
from coupang_analytics import settlement_consignor_gsheet_pages as GS_PAGES  # noqa: E402
from coupang_analytics import settlement_consignor_month as CM  # noqa: E402
from coupang_analytics import settlement_statement_context as CTX  # noqa: E402


# ── D-260 위탁자별 PDF ─────────────────────────────────────────
def _pdf_bytes(text: str, pages: int = 1) -> bytes:
    """글자 있는 합성 PDF(한글 = 유니코드 대응표 있는 Type0 글꼴) — pypdf extract_text 로 되읽힘."""
    from pypdf import PdfWriter
    from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, NameObject
    w = PdfWriter()
    codes = {ch: i + 1 for i, ch in enumerate(sorted(set(text)))}
    cmap = DecodedStreamObject()
    rows = "\n".join(f"<{i:04X}> <{ord(ch):04X}>" for ch, i in codes.items())
    cmap.set_data(("/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CMapName /X def /CMapType 2 def\n"
                   "1 begincodespacerange <0000> <FFFF> endcodespacerange\n"
                   f"{len(codes)} beginbfchar\n{rows}\nendbfchar\nendcmap end end").encode())
    desc = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/CIDFontType2"),
                             NameObject("/BaseFont"): NameObject("/X")})
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type0"),
                             NameObject("/BaseFont"): NameObject("/X"), NameObject("/Encoding"): NameObject("/Identity-H"),
                             NameObject("/DescendantFonts"): ArrayObject([desc]), NameObject("/ToUnicode"): w._add_object(cmap)})
    for _ in range(pages):
        pg = w.add_blank_page(width=595, height=842)
        st = DecodedStreamObject()
        hexs = "".join(f"{codes[ch]:04X}" for ch in text)
        st.set_data(f"BT /F1 9 Tf 10 800 Td <{hexs}> Tj ET".encode())
        pg[NameObject("/Contents")] = w._add_object(st)
        pg[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
    buf = io.BytesIO()
    w.write(buf)
    return buf.getvalue()


class PdfSession:
    """구글 내보내기 흉내 — 주소의 (파일, gid) → 그 탭 PDF. 내보낸 순서를 남김."""

    def __init__(self, pdfs: dict):
        self.pdfs, self.asked = pdfs, []

    def get(self, url: str, timeout: int = 0):
        sid = url.split("/d/")[1].split("/")[0]
        gid = int(url.split("gid=")[1].split("&")[0])
        self.asked.append((sid, gid))
        body = self.pdfs.get((sid, gid))
        return SimpleNamespace(status_code=200 if body else 404, headers={"content-type": "application/pdf"}, content=body or b"none")


def _month_pdf(d: dict, extra: str = "") -> bytes:
    return _pdf_bytes(f"쿠팡 판매 정산서 {d['account']} 판매 기간 {d['period_start']} ~ {d['period_end']} "
                      f"이번 정산 금액 {d['settle_amount']:,}원 {extra}", 2)


def _pdf_case():
    """9월·10월 = 달마다 파일 1개(D-241 ⑥) · 파일마다 요약·위탁자·근거 탭 + 다른 위탁자 탭."""
    a, b = synthetic(False, "2026-09"), synthetic(True, "2026-10")
    c9 = SheetClient([(1000, "9월 요약"), (1001, "9월 남의 정산서 (other1)"), (1002, "9월 합성 위탁자 (synth01)"), (1003, "9월 근거")], "S09")
    c10 = SheetClient([(1000, "10월 요약"), (1001, "10월 합성 위탁자 (synth01)"), (1002, "10월 근거"), (77, "변경 기록")], "S10")
    return a, b, c9, c10


def test_d260_month_summary_page() -> None:
    """D-260 ② 여러 달 위탁자 PDF 첫 장 = 그 위탁자 한 명의 월별 요약: 달마다 판매 금액·쿠팡이 뺀 돈·계정 공통·별도 입금·이번 정산 금액·
    쿠팡 미확정 금액·입금 완료·입금 예정 + 합계 · '판매 기간 … · 발행 …' 굵게 · 다른 위탁자·'검토용'·내부 글자 없음."""
    from coupang_analytics import settlement_consignor_pdf as PDF
    from coupang_analytics.settlement_consignor_gsheet_layout import requests_for
    a, b, _c9, _c10 = _pdf_case()
    page = PDF.month_summary_sheet([b, a], ISSUED)                        # 넘긴 순서와 상관없이 판매 달 순서
    tx = texts(requests_for(page, 1))
    flat = [s for s, _ in tx]
    joined = chr(10).join(flat)
    for head in ("판매 금액", "쿠팡이", "계정 공통", "별도 입금", "이번 정산", "쿠팡 미확정", "입금 완료", "입금 예정"):
        assert any(s.startswith(head) for s in flat), head
    assert joined.index("9월" + chr(10)) < joined.index("10월" + chr(10)) < joined.rindex(chr(10) + "합계" + chr(10)), joined
    nums = [s for s in _numbers(requests_for(page, 1))]
    # 손 계산(synthetic 문서): 달마다 판매 1,000,000 · 뺀 돈 748,000−33,000−1,000,000 = −285,000 · 9 −33,000 · 10 +1,500 · 정산 716,500
    sep, okt = [1_000_000, -285_000, -33_000, 1_500, 716_500, 0, 716_500, 0], [1_000_000, -285_000, -33_000, 1_500, 716_500, 168_400, 548_100, 168_400]
    tot = [2_000_000, -570_000, -66_000, 3_000, 1_433_000, 168_400, 1_264_600, 168_400]
    assert nums == sep + okt + tot, nums
    who = [(s, r) for s, r in tx if "판매 기간 2026-09-01 ~ 2026-10-30" in s]
    assert who and _bold_at(*who[0], "판매 기간"), who
    assert "1,433,000원" in joined and "168,400원" in joined and "2개월" in joined, joined
    for bad in ("검토용", "아직 반영 안 된", "확인 필요", "내부용", "보기 →", "위탁자별"):
        assert bad not in joined, bad
    chk = {**a, "status": "확인 필요"}                                      # D-402 요약 머리 = '확정 전'
    j2 = chr(10).join(s for s, _ in texts(requests_for(PDF.month_summary_sheet([chk, {**chk, "period_start": "2026-10-01"}], ISSUED), 1)))
    assert "확정 전" in j2 and "확인 필요" not in j2, j2
    for bad_ds in ([a], [a, a], [a, {**b, "account": "other1"}]):          # 한 달 · 같은 달 둘 · 다른 위탁자 = 중단
        try:
            PDF.month_summary_sheet(bad_ds, ISSUED)
            raise AssertionError("월별 요약 대상 아닌데 그려짐")
        except PDF.ConsignorPdfError:
            pass
    print("test_d260_month_summary_page OK")


def _numbers(reqs: list[dict]) -> list:
    return [c["userEnteredValue"]["numberValue"] for r in reqs for row in r.get("updateCells", {}).get("rows", [])
            for c in row.get("values", []) if "numberValue" in (c.get("userEnteredValue") or {})]


def test_d260_consignor_pdf() -> None:
    """D-260 ① 위탁자 1명 = PDF 1개(판매 달 순서로 이어 붙임) · 여러 달 = 첫 장 월별 요약 · 모음 '{n}월 요약'·'{n}월 근거'(D-401 ②) 안 넣음 ·
    달 파일 둘(D-241 ⑥)에서 모음 · 월별 요약 탭은 잠깐 그렸다 지움(시트 탭 그대로) · 실패 = 파일 안 만듦."""
    from pypdf import PdfReader

    from coupang_analytics import settlement_consignor_pdf as PDF
    a, b, c9, c10 = _pdf_case()
    G = PDF.SUMMARY_GID
    good = {("S09", 1002): _month_pdf(a), ("S10", 1001): _month_pdf(b), ("S10", G): _pdf_bytes("쿠팡 판매 정산서 — 월별 요약 1,433,000원")}
    clients = {"2026-09": c9, "2026-10": c10}
    with tempfile.TemporaryDirectory() as td:
        before = [list(c9.tabs), list(c10.tabs)]
        ses = PdfSession(good)
        out = PDF.consignor_pdf(ses, clients, [b, a], ISSUED, Path(td))
        assert out.name == "위탁자정산서_합성 위탁자_synth01_9~10월.pdf" and out.parent == Path(td), out
        assert sorted(ses.asked) == [("S09", 1002), ("S10", 1001), ("S10", G)], ses.asked   # 요약·근거·남의 탭은 내보내지 않음
        pages = [p.extract_text() for p in PdfReader(str(out)).pages]
        assert len(pages) == 5 and "월별 요약" in pages[0] and "2026-09-01" in pages[1] and "2026-10-01" in pages[3], pages
        assert [c9.tabs, c10.tabs] == before, (c9.tabs, c10.tabs)                      # 월별 요약 탭 지워짐 · 다른 탭 그대로
        one = PDF.consignor_pdf(PdfSession(good), {"2026-09": c9}, [a], ISSUED, Path(td))     # 한 달 = 요약 첫 장 없음
        assert one.name == "위탁자정산서_합성 위탁자_synth01_9월.pdf" and len(PdfReader(str(one)).pages) == 2, one
        assert c9.tabs == before[0]
    e1 = {**b, "products": [{**b["products"][0], "pending": {**b["products"][0]["pending"], "c1": -1}}, b["products"][1]]}
    cases = {
        "탭 없음": (good, {"2026-09": c9, "2026-10": SheetClient([(1000, "10월 요약")], "S10")}, [a, b]),
        "그 달 시트 없음": (good, {"2026-09": c9}, [a, b]),
        "내보내기 실패": ({k: v for k, v in good.items() if k != ("S10", 1001)}, clients, [a, b]),
        "시트 금액 ≠ 자료": ({**good, ("S09", 1002): _month_pdf({**a, "settle_amount": 1})}, clients, [a, b]),
        "다른 달 탭": ({**good, ("S09", 1002): _month_pdf(b)}, clients, [a, b]),
        "요약 탭 금액 다름": ({**good, ("S10", G): _pdf_bytes("월별 요약 1원")}, clients, [a, b]),
        "검토용 글자": ({**good, ("S09", 1002): _month_pdf(a, "검토용")}, clients, [a, b]),
        "내부 글자": ({**good, ("S09", 1002): _month_pdf(a, "확인 필요")}, clients, [a, b]),
        "검산 실패": (good, clients, [a, e1]),
    }
    for name, (pdfs, cl, ds) in cases.items():
        with tempfile.TemporaryDirectory() as td:
            try:
                PDF.consignor_pdf(PdfSession(pdfs), cl, ds, ISSUED, Path(td))
                raise AssertionError(f"{name}: 중단 안 됨")
            except PDF.ConsignorPdfError as exc:
                assert "synth01" in str(exc), (name, exc)
            assert list(Path(td).iterdir()) == [], name
            assert [c9.tabs, c10.tabs] == before, (name, c10.tabs)                     # 실패해도 월별 요약 탭 안 남음
    stale = SheetClient([*before[1], (G, PDF.summary_title(a))], "S10")                # 앞 실행이 끊겨 남은 월별 요약 탭 = 다시 그림
    with tempfile.TemporaryDirectory() as td:
        PDF.consignor_pdf(PdfSession(good), {"2026-09": c9, "2026-10": stale}, [a, b], ISSUED, Path(td))
        assert stale.tabs == before[1], stale.tabs
    print("test_d260_consignor_pdf OK")


def test_d260_pdf_run() -> None:
    """위탁자별 PDF 묶기 입구: 자료 json 폴더 + 달별 시트 주소 → 위탁자마다 PDF 1개 · 위탁자 하나가 막히면 그 위탁자만 사유(나머지 계속)."""
    from coupang_analytics import settlement_consignor_pdf as PDF
    a, b, c9, c10 = _pdf_case()
    x = {**synthetic(False, "2026-09"), "account": "other2", "ceo": "합성 위탁자 둘"}
    with tempfile.TemporaryDirectory() as td:
        data, out = Path(td) / "위탁자정산서", Path(td) / "PDF"
        data.mkdir()
        for d in (a, b, x):
            (data / f"{d['account']}_{d['period_start'][:7].replace('-', '')}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        (data / "_요약.json").write_text("[]", encoding="utf-8")
        good = {("S09", 1002): _month_pdf(a), ("S10", 1001): _month_pdf(b), ("S10", PDF.SUMMARY_GID): _pdf_bytes("월별 요약 1,433,000원")}
        made, failed = PDF.run(data, {"2026-09": "u9", "2026-10": "u10"}, ISSUED, out, session=PdfSession(good),
                               client_for=lambda u: {"u9": c9, "u10": c10}[u], log=lambda m: None)
        assert [p.name for p in made] == ["위탁자정산서_합성 위탁자_synth01_9~10월.pdf"], made
        assert len(failed) == 1 and failed[0][0] == "other2" and "탭 없음" in failed[0][1], failed
        try:
            PDF.run(data, {}, ISSUED, out, accounts=["none9"], session=PdfSession(good), client_for=lambda u: c9, log=lambda m: None)
            raise AssertionError("없는 계정ID 인데 중단 안 됨")
        except PDF.ConsignorPdfError:
            pass
    print("test_d260_pdf_run OK")


# ── ③ 입구 ────────────────────────────────────────────────────
def test_tool() -> None:
    T = _tool()
    accts = ["홍길동-합성상회-aaa1", "김합성-다른상회-bbb2"]
    assert T.pick_accounts(accts, []) == accts and T.pick_accounts(accts, ["bbb2"]) == ["김합성-다른상회-bbb2"]
    try:
        T.pick_accounts(accts, ["ccc3"])
        raise AssertionError("없는 계정ID 인데 중단 안 됨")
    except ValueError:
        pass
    d = synthetic(True)
    assert T.statement_failures(d) == []
    d["checks"] = [{"검사": "합성 검사", "차이": 2}]
    d["settle_amount"] += 1
    got = T.statement_failures(d)
    assert got[0] == "합성 검사 차이 2" and len(got) >= 4, got
    base = ["--out", "o", "--managed-output", "m", "--settle-dir", "s", "--stats", "x.xlsx", "--basis", "2026-11-15"]
    assert T._args(base + ["--month", "2026-09", "--sheet", "id"]).month == "2026-09"
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            T._args(base + ["--sheet", "id"])
        raise AssertionError("--sheet 가 --month 없이 통과")
    except SystemExit:
        pass
    err = io.StringIO()
    try:                                                    # 2025 판매 달 = 정산 밖(D-328) — 손으로 줘도 만들지 않음
        with contextlib.redirect_stderr(err):
            T._args(base + ["--month", "2025-12"])
        raise AssertionError("--month 2025-12 가 통과(D-328)")
    except SystemExit:
        assert "D-328" in err.getvalue(), err.getvalue()
    assert T._args(base + ["--month", "2026-01"]).month == "2026-01"


# ── ④ 배치 실행 경로 run_job(D-399 계획 설계 3·5·6 · 레인 B) — 계산 경계만 가짜 · 반복·격리·시트 고르기·보고 꼴을 봄 ──
def _vs():
    spec = importlib.util.spec_from_file_location("verify_statements_tool", ROOT / "tools" / "verify_settlement_statements_part3.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class BrokenClient(FakeClient):
    def batch_update(self, requests: list[dict]) -> dict:
        raise RuntimeError("합성 시트 오류")


SO_HEAD = [["계정ID", "", "등록상품ID", "", "구분"]]


def _job_output(base: Path, V) -> None:
    V.touch_inputs(base / "정산서" / "입력")
    for n in (CM.ADDED_FILE, CM.NAMES_FILE):                       # 판정표 2개 = 필수(판정 0건 = 빈 표 · D-478)
        (base / "정산서" / "입력" / n).write_text("{}", encoding="utf-8")
    (base / "정산").mkdir()
    for n in ("정산집계_261123_010101.xlsx", "정산집계_261124_010101.xlsx"):
        (base / "정산" / n).write_text("", encoding="utf-8")


def _job_fakes(V, out: Path, accts: list[str]):
    """b2 = 옛 위탁정산서 예외 · c3 = 새 형식 계정 예외 · e5 = 2026-10 검산 실패 · 나머지 = 2026-09·10 둘 다 통과."""
    def source(ctx, acct):
        if acct.endswith("-c3"):
            raise ValueError("합성 계정 오류 c3")
        return {"aid": acct.rsplit("-", 1)[-1]}

    def build(ctx, src, m, judge):
        d = synthetic(True, m)
        d["account"] = src["aid"]
        if src["aid"] == "e5" and m == "2026-10":
            d["settle_amount"] += 1
        return d

    layer = V.fake_statement_layer(out, accts, bad={"b2"})
    return layer, V._Patch((CTX, "read_settle_only_live", lambda: SO_HEAD), (CM, "account_source", source), (CM, "sale_months", lambda src: ["2026-09", "2026-10"]),
                           (CM, "build_month", build))


def test_run_job_abort() -> None:
    from coupang_analytics import settlement_statement_context as CTX
    from coupang_analytics import statement_jobs_consignor as J
    with tempfile.TemporaryDirectory() as d:
        logs: list[str] = []
        got = J.run_job({"output": d}, logs.append)
        assert set(got) == {"ok", "skipped", "files", "abort", "sheet", "sheets", "accounts_dir", "contract_blocks", "people_map",
                            "made_accounts"} and got["sheet"] is None, got
        assert got["people_map"] is None and got["made_accounts"] == [], got                 # 엑셀 전 중단 = 대응표 안 씀(셀독도 중단)
        assert got["accounts_dir"] is None, got
        assert (got["ok"], got["skipped"], got["files"]) == ([], [], []), got
        assert all(n in got["abort"] for n in CTX.REQUIRED + (CM.ADDED_FILE, CM.NAMES_FILE)) and "정산집계" in got["abort"] and "정산 폴더" in got["abort"], got
        assert "기준일" in got["abort"], got                                         # D-478 기준일 = 입력 그대로(실행일로 대신하지 않음)
        assert logs and "시작 전 중단" in logs[0], logs
        assert not (Path(d) / "정산서" / "위탁정산서_" ).exists() and not any(Path(d).rglob("*.xlsx")), "중단인데 파일 생김"


def test_d478_inputs_fixed() -> None:
    """D-478 재현 — ① 정산전용상품 시트 못 읽음 = 시작 전 중단(사유 · 사본 없음 · 빈 값으로 계속 안 함) · 읽음 = 결과 폴더 사본 1개로 계산(시트 1번만 읽음) ·
    사본을 주면 시트 안 읽음 ② 판정표 하나라도 없음 = 중단(이름) ③ 기준일 없음 = 중단 · 준 기준일 그대로."""
    from coupang_analytics import statement_jobs_consignor as J
    V = _vs()
    with tempfile.TemporaryDirectory() as d:
        base, out = Path(d), Path(d) / "결과"
        _job_output(base, V)
        opts = {"output": str(base), "out": str(out), "basis": "2026-11-24", "issued": "2026-11-25"}

        def boom():
            raise ConnectionError("합성 네트워크 끊김")
        args, _n, abort = J.pick_inputs(opts, boom)
        assert args is None and "정산전용상품 시트 못 읽음" in abort and "합성 네트워크 끊김" in abort, abort
        assert not (out / CTX.SETTLE_ONLY_COPY).exists(), "못 읽었는데 사본 생김"
        reads: list = []
        args, notes, abort = J.pick_inputs(opts, lambda: reads.append(1) or SO_HEAD + [["a1", "", "111", "", "관리"]])
        assert abort is None and reads == [1] and args.settle_only == out / CTX.SETTLE_ONLY_COPY, (abort, reads, args)
        assert (args.basis, args.issued) == ("2026-11-24", "2026-11-25") and "이번 실행 때 읽은 시트 사본" in notes[1], notes
        assert dict(CTX.settle_only_sheet(args.settle_only)) == {"a1": {"111": "관리"}}
        again = CTX.with_settle_only(args, lambda: (_ for _ in ()).throw(AssertionError("사본 있는데 시트 또 읽음")))
        assert again.settle_only == args.settle_only
        given, _n, abort = J.pick_inputs({**opts, "settle_only": str(args.settle_only)}, boom)
        assert abort is None and given.settle_only == args.settle_only, abort                  # 사본 줌 = 시트 안 읽음
        _a, _n, abort = J.pick_inputs({k: v for k, v in opts.items() if k != "basis"}, boom)
        assert abort and "기준일" in abort, abort
        (base / "정산서" / "입력" / CM.NAMES_FILE).unlink()
        _a, _n, abort = J.pick_inputs(opts, lambda: SO_HEAD)
        assert abort and CM.NAMES_FILE in abort and CM.ADDED_FILE not in abort, abort
    print("test_d478_inputs_fixed OK")


def test_run_job_isolation_and_sheets() -> None:
    from coupang_analytics import statement_jobs_consignor as J
    V = _vs()
    accts = ["가-상회-a1", "나-상회-b2", "다-상회-c3", "라-상회-d4", "마-상회-e5"]
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        _job_output(base, V)
        out = base / "결과"
        (base / "정산서" / "입력" / J.SHEETS_FILE).write_text(json.dumps({"_설명": "합성", "2026-09": "S09"}), encoding="utf-8")
        fakes: dict = {}

        def client_for(s):
            fakes[s] = FakeClient()
            return fakes[s]

        layer, cm = _job_fakes(V, out, accts)
        buf = io.StringIO()
        with layer, cm, contextlib.redirect_stdout(buf):
            got = J.run_job({"output": str(base), "out": str(out), "basis": "2026-11-24", "issued": "2026-11-24", "sheet": True,
                             "skip_accounts": {"라-상회-d4": "로그인 막힘"}, "cycle": "x", "run_id": "y",
                             "judge_ai": False}, print, client_for=client_for)    # 판정 AI 끔(실 키·API 안 건드림 · AI 길 = verify_judge_part3~6)
        log = buf.getvalue()
        assert got["abort"] is None and got["ok"] == ["a1"], got                      # 성공 계정만
        assert all(set(x) == {"id", "account", "contract", "month", "product", "amount", "reason"} for x in got["skipped"]), got["skipped"]
        assert got["sheet"] == "S09" and got["sheets"] == {"2026-09": "S09"}, got                 # 레인 A 가 '확인 필요' 탭을 쓸 시트
        why = {x["id"]: x for x in got["skipped"]}
        assert len(got["skipped"]) == 5 and set(why) == {"d4", "b2", "c3", "e5", "시트 2026-10"}, got["skipped"]
        assert why["d4"]["reason"] == f"{J.SKIP_REASON} — 로그인 막힘" and why["d4"]["account"] == "라-상회-d4", why["d4"]
        assert "위탁정산서 못 만듦" in why["b2"]["reason"] and "합성 계정 오류 c3" in why["c3"]["reason"], why
        assert why["e5"]["reason"].startswith("검산 실패") and why["e5"]["month"] == "2026-10", why["e5"]
        assert why["e5"]["amount"] == 716_501 and why["e5"]["account"] == "마-상회-e5", why["e5"]   # 그 달 시트에 못 넣은 정산 금액
        assert J.NO_SHEET in why["시트 2026-10"]["reason"] and why["시트 2026-10"]["amount"] == 716_500, why["시트 2026-10"]
        assert "정산집계_261124_010101.xlsx" in log, "최신 정산집계 자동 선택 안 됨"
        assert log.count("❌ 정산서 못 만듦 b2") == 1, log                          # print 를 on_log 로 줘도 되돌아 들어오지 않음
        names = {Path(f).name for f in got["files"]}
        assert {"a1_202609.json", "e5_202610.json", "b2_202609.json", "_요약.json", J.INPUT_RECORD, "전체_합성.xlsx"} <= names, names
        rec = json.loads((out / J.OUT_DIR / J.INPUT_RECORD).read_text(encoding="utf-8"))           # D-478 기준일·발행일·쓴 사본 기록
        assert (rec["기준일"], rec["발행일"]) == ("2026-11-24", "2026-11-24") and Path(rec["정산전용상품 사본"]) == out / CTX.SETTLE_ONLY_COPY, rec
        assert json.loads((out / CTX.SETTLE_ONLY_COPY).read_text(encoding="utf-8")) == SO_HEAD
        assert json.loads((out / J.OUT_DIR / "a1_202609.json").read_text(encoding="utf-8"))["issued_date"] == "2026-11-24"
        assert not any(n.startswith(("c3", "d4")) for n in names) and all(Path(f).is_file() for f in got["files"]), names
        # T-218 ③ · D-470 재현: 결과 폴더에 보이는 엑셀 = 전체 1개 · 계정별 엑셀 = 내부 폴더 · PDF 없음
        assert [p.name for p in out.glob("*.xlsx")] == ["전체_합성.xlsx"], list(out.iterdir())
        assert got["accounts_dir"] == str(out / J.ACCOUNTS_DIR), got["accounts_dir"]
        assert (out / J.ACCOUNTS_DIR / "정산서_상회a1_합성_a1_관리상품.xlsx").is_file(), list((out / J.ACCOUNTS_DIR).iterdir())
        assert not list(out.rglob("*.pdf")), list(out.rglob("*.pdf"))
        assert set(fakes) == {"S09"}                                                 # 시트 있는 달만 · 없는 달 = 확인 필요
        titles = [r["addSheet"]["properties"]["title"] for r in fakes["S09"].calls[0] if "addSheet" in r]
        assert [t for t in titles if "(" in t] == ["9월 합성 위탁자 (a1)", "9월 합성 위탁자 (e5)"], titles   # b2·c3·d4 = 안 씀
        layer, cm = _job_fakes(V, out, accts)
        with layer, cm, contextlib.redirect_stdout(io.StringIO()):
            off = J.run_job({"output": str(base), "out": str(out), "basis": "2026-11-24", "issued": "2026-11-24", "skip": ["d4"], "judge_ai": False}, print,
                            client_for=client_for)
            bad = J.run_job({"output": str(base), "out": str(out), "basis": "2026-11-24", "issued": "2026-11-24", "write_sheet": True,
                             "sheets": {"2026-09": "X", "2026-10": "Y"}, "judge_ai": False}, print, client_for=lambda s: BrokenClient())
        assert off["ok"] == ["a1"] and not any(x["id"].startswith("시트") for x in off["skipped"]) and off["sheet"] is None, off  # 시트 쓰기 끔
        assert {x["id"]: x["reason"][:10] for x in bad["skipped"] if x["id"].startswith("시트")} == \
            {"시트 2026-09": "시트 쓰기 실패 —", "시트 2026-10": "시트 쓰기 실패 —"}, bad["skipped"]


def test_t189_contract_ended_consignor() -> None:
    """(사) D-427 — 새 형식 위탁자정산서도 지금 관리대장 계정(옛 형식 정산서를 만드는 계정과 같은 판정)만 만든다. 계약 종료 계정(c3 · 관리대장에
    계정 없음) = 달별 자료·시트 줄 없음 · 실패·'확인 필요' 줄도 없음(안내 로그 한 줄만)."""
    from coupang_analytics import statement_jobs_consignor as J
    V = _vs()
    accts = ["가-상회-a1", "다-상회-c3"]
    built: list = []
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        _job_output(base, V)
        out = base / "결과"
        layer = V.fake_statement_layer(out, accts, bad=set(), none={"c3"})

        def build(ctx, src, m, judge):
            built.append(src["aid"])
            return {**synthetic(True, m), "account": src["aid"]}
        cm = V._Patch((CTX, "read_settle_only_live", lambda: SO_HEAD), (CM, "account_source", lambda ctx, acct: {"aid": acct.rsplit("-", 1)[-1]}),
                      (CM, "sale_months", lambda src: ["2026-09"]), (CM, "build_month", build))
        buf = io.StringIO()
        with layer, cm, contextlib.redirect_stdout(buf):
            got = J.run_job({"output": str(base), "out": str(out), "basis": "2026-11-26", "issued": "2026-11-26", "judge_ai": False}, print)
        names = {Path(f).name for f in got["files"]}
    assert got["abort"] is None and got["ok"] == ["a1"] and built == ["a1"], (got, built)
    assert not [x for x in got["skipped"] if x["id"] == "c3"], got["skipped"]                 # 계약 종료 = 확인 필요 아님
    assert "a1_202609.json" in names and not any(n.startswith("c3") for n in names), names
    assert "정산서 없음 상회c3 (c3)" in buf.getvalue() and "계약 종료(관리대장에 계정 없음)" in buf.getvalue(), buf.getvalue()
    print("test_t189_contract_ended_consignor OK")


def test_t231_no_sale_month() -> None:
    """T-231 재현(12-29 배치 dntjr2kr·gandsbwell = 위탁정산서 엑셀은 있는데 월 json 0개 · 사유 줄 없음): 판매 달 없는 장 = '확인 필요' 줄 1건
    (실패 아님 = ok·json 그대로) · 결과 칸 people_map = 이번에 쓴 사업자 대응표 · made_accounts = 엑셀 만든 계정(셀독 단계가 읽음)."""
    from coupang_analytics import statement_jobs_consignor as J
    V = _vs()
    accts = ["가-상회-a1", "나-상회-b2"]
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        _job_output(base, V)
        out = base / "결과"
        layer = V.fake_statement_layer(out, accts, bad=set())
        cm = V._Patch((CTX, "read_settle_only_live", lambda: SO_HEAD), (CM, "account_source", lambda ctx, acct: {"aid": acct.rsplit("-", 1)[-1]}),
                      (CM, "sale_months", lambda src: [] if src["aid"] == "b2" else ["2026-09"]),
                      (CM, "build_month", lambda ctx, src, m, judge: {**synthetic(True, m), "account": src["aid"]}))
        buf = io.StringIO()
        with layer, cm, contextlib.redirect_stdout(buf):
            got = J.run_job({"output": str(base), "out": str(out), "basis": "2026-12-29", "issued": "2026-12-29", "judge_ai": False}, print)
        names = {Path(f).name for f in got["files"]}
    assert got["abort"] is None and got["ok"] == ["a1", "b2"], got
    rows = [x for x in got["skipped"] if x["id"] == "b2"]
    assert len(rows) == 1 and rows[0]["reason"].startswith("위탁자정산서 판매 달 없음") and rows[0]["account"] == "나-상회-b2", rows
    assert rows[0]["contract"] == "" and rows[0]["month"] == "" and not [x for x in got["skipped"] if x["id"] == "a1"], got["skipped"]
    assert "a1_202609.json" in names and not any(n.startswith("b2_") for n in names), names
    assert got["people_map"] == str(out / CTX.MAP_CSV) and got["made_accounts"] == ["a1", "b2"], got
    assert "⚠ b2 위탁자정산서 판매 달 없음" in buf.getvalue(), buf.getvalue()
    print("test_t231_no_sale_month OK")


def test_batch_common_load_twice() -> None:
    """T-234 ⑥ 보완 재현 — 배치 꼴(cycle 칸 · 판정 AI 켬 = 가짜 ask) run_job 의 공통 자료 읽기(`CTX.load`) = 2번(옛 형식 ST.run 1 + ⑥ 출처 판정 1 ·
    새 형식은 ⑥ 이 판정 뒤 돌려준 ctx 를 씀 · 옛 = 3번) · AI 끔(judge_ai False) = ⑥ 안 함 → 새 형식이 읽음(2번) · 결과 같음."""
    from coupang_analytics import statement_jobs_consignor as J
    V = _vs()
    accts = ["가-상회-a1"]
    seen: dict = {}
    for name, extra in (("켬", {"cycle": "2026-12-31", "judge_ask": lambda s, u: {"items": []}, "judge_history_read": lambda: [["번호"]]}),
                        ("끔", {"cycle": "2026-12-31", "judge_ai": False})):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            _job_output(base, V)
            (base / "정산서" / "입력" / "관리상품_출처판정.json").write_text('{"계정": {}}', encoding="utf-8")
            out = base / "결과"
            layer = V.fake_statement_layer(out, accts, bad=set())
            cm = V._Patch((CTX, "read_settle_only_live", lambda: SO_HEAD), (CM, "account_source", lambda ctx, acct: {"aid": acct.rsplit("-", 1)[-1]}),
                          (CM, "sale_months", lambda src: ["2026-09"]),
                          (CM, "build_month", lambda ctx, src, m, judge: {**synthetic(True, m), "account": src["aid"]}),
                          (CTX, "judge_digital_ai", lambda *a, **k: {}), (CTX, "judge_newcontract_ai", lambda *a, **k: {}))
            n: list = []
            buf = io.StringIO()
            with layer, cm, contextlib.redirect_stdout(buf):
                fake = CTX.load

                def counted(a, *rest):
                    n.append(1)
                    c = fake(a, *rest)
                    c.current, c.settle_only, c.inv, c.periods = set(), {}, {}, {}
                    return c
                CTX.load = counted
                try:
                    got = J.run_job({"output": str(base), "out": str(out), "basis": "2026-12-29", "issued": "2026-12-29", **extra}, print)
                finally:
                    CTX.load = fake
            assert got["abort"] is None and got["ok"] == ["a1"], (name, got, buf.getvalue())
            assert "출처 판정 못 함" not in buf.getvalue(), buf.getvalue()
            seen[name] = (len(n), sorted(Path(f).name for f in got["files"]))
    assert seen["켬"][0] == 2 and seen["끔"][0] == 2, seen
    assert seen["켬"][1] == seen["끔"][1], seen
    print("test_batch_common_load_twice OK")


def test_d262_excluded_pending_listed() -> None:
    """D-262 ③ · D-399 ④ — 못 나눠 뺀 정산 예정분 = 정산서는 발행(계정 성공 · 검산 실패 아님) + '확인 필요' 목록에 금액·사유 한 줄."""
    from coupang_analytics import statement_jobs_consignor as J
    d = synthetic(True, "2026-10")
    d["pending_excluded"] = [{"판매 방식": "윙", "판매": 1300, "정산": 1077, "사유": "나눌 판매 없음"}]
    r = {"account": "a1", "month": "2026-10", "data": d, "failures": J.statement_failures(d)}
    assert r["failures"] == [], r["failures"]
    ok, out, sheet_ok = J._merge({"made_ids": ["a1"], "none": [], "failed": []}, [r], [], {}, {"a1": "가-상회-a1"})
    assert ok == ["a1"] and sheet_ok == {"a1"}, (ok, sheet_ok)
    assert [(x["id"], x["account"], x["month"], x["amount"]) for x in out] == [("a1", "가-상회-a1", "2026-10", 1077)], out
    assert "그 금액만 빼고" in out[0]["reason"] and "1,300" in out[0]["reason"] and "나눌 판매 없음" in out[0]["reason"], out
    print("test_d262_excluded_pending_listed OK")


def test_t198_check_notes_listed() -> None:
    """T-198 ④: 그 달 상태 '확인 필요' 사유(보류 해제 규칙 미확정 · 최종액 회차 없음) = 배치 '확인 필요' 목록에 한 줄씩 · 정산서는 발행(성공 계정·시트 대상 그대로) ·
    상태 칸·위탁자 머리(D-402)는 안 바꿈. 기대값 = output48 fe3276 2026-10 · seankim137 2026-05(보류 해제 줄 → 옛 = 내부 근거 탭에만)."""
    from coupang_analytics import statement_jobs_consignor as J
    d = synthetic(False, "2026-10")
    d["status"] = "확인 필요"
    hold = "확인 필요 — 보류 해제 규칙 미확정(해제 1건 · 합 50,000원 · 지급 완료 1건 50,000원) — 이 달 금액은 해제액을 더하지 않은 지금 값 그대로(규칙 확정 전 · D-288)"
    d["check_notes"] = [hold]
    r = {"account": "a1", "month": "2026-10", "data": d, "failures": J.statement_failures(d)}
    assert r["failures"] == [], r["failures"]
    ok, out, sheet_ok = J._merge({"made_ids": ["a1"], "none": [], "failed": []}, [r], [], {}, {"a1": "가-상회-a1"})
    assert ok == ["a1"] and sheet_ok == {"a1"} and d["status"] == "확인 필요", (ok, sheet_ok)
    assert [(x["id"], x["account"], x["month"]) for x in out] == [("a1", "가-상회-a1", "2026-10")] and hold in out[0]["reason"], out
    print("test_t198_check_notes_listed OK")


def test_inputs_pack() -> None:
    spec = importlib.util.spec_from_file_location("statement_inputs_pack", ROOT / "tools" / "statement_inputs_pack.py")
    assert spec and spec.loader
    P = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(P)
    import zipfile
    from datetime import datetime
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        inp, sel, dest = base / "입력", base / "입력_셀독", base / "보내기"
        (inp / "_대안").mkdir(parents=True)
        (inp / "보관").mkdir()
        (sel / "판정").mkdir(parents=True)
        for p, t in ((inp / "ledger.json", '{"accounts": []}'), (inp / "사업자_대응표.csv", "계정ID,사업자\n"),
                     (inp / "_준비_보고.md", "x"), (inp / "_대안" / "a.json", "{}"), (inp / "보관" / "old.json", "{}"),
                     (sel / "판정" / "상품군.json", "{}")):
            p.write_text(t, encoding="utf-8")
        before = sorted((p, p.read_bytes()) for p in base.rglob("*") if p.is_file())
        now = datetime(2026, 11, 24, 21, 0, 0)
        z1 = P.pack(inp, sel, dest, now=now, log=lambda s: None)
        z2 = P.pack(inp, sel, dest, now=now, log=lambda s: None)
        assert z1.name == "정산서입력_261124.zip" and z2.name == "정산서입력_261124_210000.zip" and z1.is_file(), (z1, z2)
        with zipfile.ZipFile(z1) as z:
            got = sorted(i.filename for i in z.infolist())
            assert all(i.flag_bits & 0x800 for i in z.infolist()), "이름 UTF-8 표시 없음"
        assert got == ["입력/ledger.json", "입력/사업자_대응표.csv", "입력_셀독/판정/상품군.json"], got
        after = sorted((p, p.read_bytes()) for p in base.rglob("*") if p.is_file() and p.parent != dest)
        assert after == before, "묶음 도구가 원본을 바꾸거나 지움"
        (inp / "ledger.json").write_text('{"accounts": [{"id": "a", "비밀번호": "x"}]}', encoding="utf-8")
        try:
            P.pack(inp, sel, dest, now=now, log=lambda s: None)
            raise AssertionError("비밀번호 칸이 있는데 묶음")
        except ValueError as exc:
            assert "비밀번호" in str(exc)
        assert len(list(dest.iterdir())) == 2, "중단인데 zip 생김"
        (inp / "ledger.json").write_text('{"accounts": []}', encoding="utf-8")
        assert P.seldoc_missing(sel) == ["사업자_대응표.csv", "셀독_계약상품군_판정.json", "셀독_계약유형_판정.json", P.SELDOC_DB]
        try:
            P.pack(inp, sel, dest, now=now, log=lambda s: None, strict=True)             # 배포 빌드 = 셀독 입력 빠지면 묶지 않음
            raise AssertionError("셀독 입력이 빠졌는데 묶음(strict)")
        except ValueError as exc:
            assert "셀독 입력 빠짐" in str(exc)
        assert len(list(dest.iterdir())) == 2
        for n in ("사업자_대응표.csv", "셀독_계약상품군_판정.json", "셀독_계약유형_판정.json", "계약서_정밀분석_DB_v6.xlsx", "계약서_정밀분석_DB_v5.xlsx"):
            (sel / n).write_text("{}" if n.endswith(".json") else "계정ID\n", encoding="utf-8")
        try:
            P.pack(inp, sel, dest, now=now, log=lambda s: None)
            raise AssertionError("계약 DB 가 둘인데 묶음")
        except ValueError as exc:
            assert "1개만" in str(exc)
        (sel / "계약서_정밀분석_DB_v5.xlsx").unlink()
        assert P.seldoc_missing(sel) == []


def test_d401_remarks_and_evidence() -> None:
    """D-401(소유자 11-24 "(가)+(나) 둘 다"): ① 위탁자 탭 1쪽 고정 '비고' 상자 = 위탁자용 문장(remarks)만 · 문장 없어도 상자 있음(D-343 공란) ·
    내부 판단(judgments)·'확인 필요'·근거는 위탁자 탭에 없음 ② 달마다 '{n}월 근거' 탭 = judgments·_근거·pending_detail·9 원문 항목·비고 전부 ·
    PDF 대상(pdf_gids) = 위탁자 탭만. ③ remarks 문장 종류: 정산 예정 금액(쿠팡 미확정) · 74 남은 청구 예상값(숫자 있을 때만) — 그 밖 = 내부."""
    from coupang_analytics import settlement_consignor_month_out as OUT
    NL = chr(10)
    inner = ["확인 필요 — 보류 해제 규칙 미확정(해제 2건 · 합 1,950,408원 · 지급 완료 2건 1,950,408원)", "합성 Claude 판단 문장 가나다"]
    a = {**synthetic(True), "judgments": inner, "remarks": ["합성 위탁자용 비고 문장"], "_근거": {"합성근거키": {"값": 1}}}
    a["common"]["items"][2].update(note="합성 BI 비고 내부")
    b = {**synthetic(False), "account": "synth02", "ceo": "합성 위탁자 둘", "judgments": ["합성 둘 판단"]}
    plan = GS.build_statement([a, b], ISSUED)
    ev = [t for t in plan.tabs if t.kind == "evidence"]
    assert [t.title for t in ev] == ["9월 근거"] and plan.pdf_gids() == [1001, 1002], ([t.title for t in plan.tabs], plan.pdf_gids())
    assert not (structure_errors(plan) + page_errors(plan) + decision_text_errors(plan))
    ta, tb = plan.tabs[1], plan.tabs[2]
    ja, jb = (NL.join(s for s, _ in texts(t.requests)) for t in (ta, tb))
    assert "비고" in [s for s, _ in texts(ta.requests)] and "비고" in [s for s, _ in texts(tb.requests)]       # 문장 없어도 상자(공란)
    assert "· 합성 위탁자용 비고 문장" in ja and ta.pages == tb.pages == 2, (ta.pages, tb.pages)
    for bad in inner + ["합성 둘 판단", "확인 필요", "합성근거키", "합성 BI 비고 내부"]:
        assert bad not in ja and bad not in jb, bad
    je = NL.join(s for s, _ in texts(ev[0].requests))
    for want in inner + ["합성 둘 판단", "합성근거키", "합성 BI 비고 내부", "합성 위탁자용 비고 문장", '"방법": "합성"', "내부용"]:
        assert want in je, want
    # 문장 종류(숫자 모듈): 정산 예정 · 74 예상값 숫자 = 위탁자용 / 예상값 없음(입력 없음) = 넣지 않음
    st = SimpleNamespace(m="2026-09", expect={OUT.BI_EXPECT: {"예상값": 33_000}})
    r = OUT.remarks(st, {"pending_total": 168_400})
    assert len(r) == 2 and "168,400원" in r[0] and "33,000원" in r[1] and not any("확인 필요" in x for x in r), r
    assert OUT.remarks(SimpleNamespace(m="2026-09", expect={OUT.BI_EXPECT: {"예상값": None}}), {"pending_total": 0}) == []
    print("test_d401_remarks_and_evidence OK")


def test_d402_check_status_header() -> None:
    """D-402(소유자 11-24 "'확정 전'으로 통일"): 상태 '확인 필요' 달 = 위탁자 탭 1쪽·2쪽 머리 둘 다 '확정 전'(내부 '확인 필요' 글자 없음) ·
    내부 '{n}월 근거' 탭은 '상태 확인 필요' 그대로 · 정산 예정 포함·확정 달은 지금 글자 그대로."""
    NL = chr(10)
    a = {**synthetic(False), "status": "확인 필요", "judgments": ["확인 필요 — 보류 해제 규칙 미확정(해제 1건)"]}
    plan = GS.build_statement([a], ISSUED)
    assert not (structure_errors(plan) + page_errors(plan) + decision_text_errors(plan))
    ta = plan.tabs[1]
    ja = NL.join(s for s, _ in texts(ta.requests))
    assert "확인 필요" not in ja, ja
    assert ja.count("확정 전") >= 2, ja                                      # 1쪽 머리 + 2쪽 머리
    je = NL.join(s for s, _ in texts([t for t in plan.tabs if t.kind == "evidence"][0].requests))
    assert "상태 확인 필요" in je, je
    for st, want in (("정산 예정 포함", "정산 예정 포함"), ("확정", "확정")):
        assert GS_PAGES.shown_status({"status": st}) == want
    assert GS_PAGES.shown_status({"status": "확인 필요"}) == "확정 전"
    print("test_d402_check_status_header OK")


def test_t175_old_forecast_record() -> None:
    """T-175 ③: 달 표시 칸 저장 전 예정 기록 줄(output44 예정 RG 29,709줄 전부) = 추가 공제 나머지를 9 에 못 넣음 → 0 으로 숨기지 않고
    '확인 필요' 문장(금액 포함) · 새 기록·쿠팡 원문 줄 = 문장 없음. 금액 = output44 gyi0101 2026-03-05 줄(추가공제 2,587,570 − 광고 271,619 − 빠른정산 2,207,051)."""
    from types import SimpleNamespace

    from coupang_analytics import settlement_consignor_month_cost as C
    old = {"채널": "로켓그로스", "수집일": "2026-11-23", "totalPayableAmount": 3_110_470, "totalAdditionalDeductionAmount": 2_587_570.0,
           "totalAdSalesDeductionAmount": 271_619.0, "totalArFactoringDeductionAmount": 2_207_051.0, "totalSalesAdjustment": 0}
    st = SimpleNamespace(j=[])
    C._old_record(st, ("2026-12-01", "2026-11-10", "2026-11-16", "로켓그로스", 70), old)
    assert len(st.j) == 1 and "108,900원" in st.j[0] and "확인 필요" in st.j[0], st.j
    new = {**old, "totalPostPurchaseDeductionAmount": 0, "totalSubscriptionFeeDeductionAmount": 108_900.0}
    st2 = SimpleNamespace(j=[])
    C._old_record(st2, ("k",), new)
    C._old_record(st2, ("k",), {k: v for k, v in old.items() if k != "수집일"})
    assert st2.j == [], st2.j
    print("test_t175_old_forecast_record OK")


def test_new23_cross_week_flag() -> None:
    """신규-23: 쿠팡 주 판매 기간은 달 끝에서 잘림(output44 지급 줄 3,469·예정 줄 522 중 달 걸친 70% 주 0) → 새 정산서는 주 시작 달 그대로 ·
    걸친 주가 나오면 '확인 필요' 문장(금액 그대로) · 한 달 주 = 문장 없음."""
    from coupang_analytics.settlement_consignor_month_calc import cross_weeks
    us = [("로켓그로스", "2026-09", 100, 70, "쿠팡 계산", "n", [("2026-09-28", "2026-10-04", 100, 70), ("2026-09-21", "2026-09-27", 1, 1)]),
          ("윙", "2026-09", 5, 4, "k", "n")]
    got = cross_weeks(us, "2026-09")
    assert len(got) == 1 and "2026-09-28~2026-10-04" in got[0] and "확인 필요" in got[0], got
    assert cross_weeks([("로켓그로스", "2026-09", 1, 1, "k", "n", [("2026-09-01", "2026-09-06", 1, 1)])], "2026-09") == []
    print("test_new23_cross_week_flag OK")
