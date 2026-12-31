"""셀독 정산서 시험 도우미 — 엑셀 없이 결과 파일의 수식 값을 파이썬으로 다시 계산(D-502 '같은 식 파이썬 재계산').

셀독 정산서가 쓰는 함수만: IF(늦게 계산) · AND · ISNUMBER · ROUND · COUNT · SUM · MAX · TEXT("0.0%"·"#,##0") · 칸·범위·다른 시트 칸 ·
+ - * / & = <> < > <= >=. 빈 칸 = None(셈에서는 0 · ISNUMBER 거짓 · COUNT·SUM 은 숫자만). 모르는 함수·글자 = 오류(조용히 넘기지 않음).

    ev = Book(openpyxl.load_workbook(path)); ev.value("시트", "A5")
"""
from __future__ import annotations

import re

TOKEN = re.compile(r"""\s*(?:(?P<str>"(?:[^"]|"")*")|(?P<ref>(?:'(?:[^']|'')+'!|[A-Za-z0-9_]+!)?\$?[A-Z]{1,2}\$?\d+(?::\$?[A-Z]{1,2}\$?\d+)?)
    |(?P<num>\d+(?:\.\d+)?)|(?P<fn>[A-Z]+)\(|(?P<op><>|<=|>=|[-+*/&=<>(),]))""", re.X)


def _col(s: str) -> int:
    n = 0
    for ch in s:
        n = n * 26 + ord(ch) - 64
    return n


def _split(cell: str) -> tuple[int, int]:
    m = re.fullmatch(r"\$?([A-Z]{1,2})\$?(\d+)", cell)
    assert m, cell
    return int(m.group(2)), _col(m.group(1))


def _num(v):
    return 0 if v is None or v == "" else v


def _text(v, fmt: str) -> str:
    if fmt == "0.0%":
        return f"{_round(_num(v) * 100, 1):.1f}%"
    if fmt == "#,##0":
        return f"{_round(_num(v), 0):,.0f}"
    raise ValueError(f"TEXT 서식 모름 {fmt}")


def _round(v, n):
    """엑셀 ROUND = 0 에서 먼 쪽으로 반올림(파이썬 round 의 짝수 반올림 아님)."""
    from decimal import ROUND_HALF_UP, Decimal
    q = Decimal(1).scaleb(-int(n))
    r = Decimal(repr(float(v))).quantize(q, rounding=ROUND_HALF_UP)
    return float(r) if n > 0 else int(r)


FUNCS = {
    "AND": lambda *a: all(a), "ISNUMBER": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "ROUND": _round, "MAX": lambda *a: max(_num(x) for x in a), "TEXT": _text,
    "COUNT": lambda r: sum(1 for v in r if isinstance(v, (int, float)) and not isinstance(v, bool)),
    "SUM": lambda r: sum(v for v in r if isinstance(v, (int, float)) and not isinstance(v, bool)),
    "COLUMN": lambda c: c,
}


class Book:
    def __init__(self, wb) -> None:
        self.wb = wb
        self.memo: dict = {}

    def value(self, sheet: str, cell: str):
        key = (sheet, cell.replace("$", ""))
        if key not in self.memo:
            r, c = _split(cell)
            v = self.wb[sheet].cell(r, c).value
            self.memo[key] = self.formula(sheet, v[1:]) if isinstance(v, str) and v.startswith("=") else v
        return self.memo[key]

    def _range(self, sheet: str, a: str, b: str) -> list:
        (r1, c1), (r2, c2) = _split(a), _split(b)
        cols = [chr(64 + c) if c <= 26 else "A" + chr(64 + c - 26) for c in range(c1, c2 + 1)]
        return [self.value(sheet, f"{col}{r}") for r in range(r1, r2 + 1) for col in cols]

    def formula(self, sheet: str, text: str):
        """수식(앞 '=' 뺀 것) → 값. 글자를 파이썬 식으로 바꿔 계산(IF 는 lambda 로 늦게)."""
        out: list[str] = []
        stack: list[tuple[str, int]] = []
        pos = 0
        env = {"V": self.value, "R": self._range, "IF": lambda c, a, b: a() if c() else b(), "N": _num, **FUNCS}
        while pos < len(text):
            m = TOKEN.match(text, pos)
            if not m or m.end() == pos:
                raise ValueError(f"수식 글자 모름 {text[pos:]!r} ({text})")
            pos = m.end()
            if m["str"]:
                out.append(repr(m["str"][1:-1].replace('""', '"')))
            elif m["ref"]:
                ref = m["ref"]
                sh, cells = (ref.rsplit("!", 1) if "!" in ref else (sheet, ref))
                sh = sh[1:-1].replace("''", "'") if sh.startswith("'") else sh
                if ":" in cells:
                    a, b = cells.split(":")
                    out.append(f"R({sh!r},{a!r},{b!r})")
                elif stack and stack[-1][0] == "COLUMN":
                    out.append(str(_split(cells)[1]))
                else:
                    out.append(f"N(V({sh!r},{cells!r}))" if not (stack and stack[-1][0] in ("ISNUMBER",)) else f"V({sh!r},{cells!r})")
            elif m["num"]:
                out.append(m["num"])
            elif m["fn"]:
                fn = m["fn"]
                if fn not in FUNCS and fn != "IF":
                    raise ValueError(f"함수 모름 {fn}")
                stack.append((fn, 0))
                out.append(f"{fn}(" + ("lambda: " if fn == "IF" else ""))
            else:
                op = m["op"]
                if op == "(":
                    stack.append(("(", 0))
                    out.append("(")
                elif op == ")":
                    stack.pop()
                    out.append(")")
                elif op == "," and stack and stack[-1][0] == "IF":
                    out.append(", lambda: ")
                else:
                    out.append({"=": "==", "<>": "!=", "&": "+"}.get(op, op))
        return eval("".join(out), {"__builtins__": {}, **env})       # noqa: S307 — 이 파일이 만든 식만(셀독 정산서 수식 글자)
