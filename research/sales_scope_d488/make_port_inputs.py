"""이식 시험 입력 만들기(한 번) — tools/sales_sheet.py 용 입력 폴더 4개(기본 · 다른 계정 · 섞인 등록상품ID · 판매기록 손상) · 가명 자료.

사용: python make_port_inputs.py <tests/port/sales_sheet 폴더> <설정 json> [만들 폴더 이름,…]
설정 json = {"폴더 이름": {"오늘", "갱신", "계정": [{"사업자", "ID", "블록": [VID…], "일별": {날짜: {VID: [이름, 금액, 등록상품ID]}}}],
            "깨짐": [판매분석_일별 아래 파일…](선택 · 그 파일을 JSON 이 아닌 글로 덮어씀 = 망가진 입력)}}
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from coupang_analytics import config  # noqa: E402
from coupang_analytics import sales_history as SH  # noqa: E402
from coupang_analytics.report import OptionMetric  # noqa: E402
from coupang_analytics.workbook import OutputWorkbook  # noqa: E402


def make(folder: Path, spec: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    wb = OutputWorkbook.empty()
    for a in spec["계정"]:
        wb.ensure_account(a["사업자"])
        wb.set_account_id(a["사업자"], a["ID"])
        wb.ensure_product_block(a["사업자"], f"{a['사업자']} 상품", config.KIND_CONTRACT, ["kw"], registered=f"{a['사업자']} 상품")
        wb.set_product_vids(a["사업자"], f"{a['사업자']} 상품", a["블록"])
        for day, opts in a["일별"].items():
            SH.record(folder, a["ID"], day, day, {v: OptionMetric(v, n, "기본", "i", 0, 1, 0, registration_type="RFM", gmv=w,
                                                                  orders=1, inventory_id=inv) for v, (n, w, inv) in opts.items()})
    wb.apply_style()
    wb.save(folder / "쿠팡데이타분석_통계.xlsx")
    (folder / "기준.json").write_text(json.dumps({"오늘": spec["오늘"], "갱신": spec["갱신"]}, ensure_ascii=False), encoding="utf-8")
    for rel in spec.get("깨짐") or []:
        (folder / "판매분석_일별" / rel).write_text("{깨짐", encoding="utf-8")


def main() -> None:
    root, spec = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    only = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else set(spec)
    for name, s in spec.items():
        if name not in only:
            continue
        make(root / name / "input", s)
        print(name, "만듦")


if __name__ == "__main__":
    main()
