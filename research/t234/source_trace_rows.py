"""⑥ 전후 차이 원문 행 — 정산집계 xlsx 에서 등록상품 16401394459(또는 그 VID 96132202313)가 있는 행(읽기만).

    python research/t234/source_trace_rows.py <정산집계.xlsx>
"""
import sys

import openpyxl

KEYS = ("16401394459", "96132202313")
wb = openpyxl.load_workbook(sys.argv[1], read_only=True, data_only=True)
for ws in wb.worksheets:
    head = None
    for i, row in enumerate(ws.iter_rows(values_only=True), 1):
        if head is None:
            head = row
        if any(str(v) in KEYS for v in row if v is not None):
            print(ws.title, "행", i, {h: v for h, v in zip(head, row) if v not in (None, "", 0)})
