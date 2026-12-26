"""공통 실행 로그와 실행 요약(전역 D-084) — 모든 앱이 같은 형식. 외부 패키지를 쓰지 않아 이 파일만 복사해 써도 된다.

    with log.start("주문 집계", VERSION, 결과폴더) as run:    # 시작 줄 ~ 종료 줄, 끝나면 늘 요약을 화면과 파일에
        rows = read(path)                                    # @log.traced를 붙인 함수 = 입력값·출력값이 저절로 한 줄
        run.received(len(rows))                              # 전체 입력 건수(입력이 여러 개면 부를 때마다 더함)
        for row in rows:
            run.done(row, 결과)                              # 정상 1건
            run.failed(row, 이유) · run.skipped(row, 이유)    # 처리 못 함 · 규칙에 따라 제외
        run.check("행 합계 = 총계", f"{a} = {b}", a == b)     # 앱의 검산(1개 이상)

한 줄 = 작업 일시 | [정상]·[error]·[warning]·[debug] | 소스코드명 | 함수명:줄 번호 | 입력=… | 출력=…
- 오류·경고 줄만 끝에 ' | 이유=…'가 붙는다.
- 파일명·함수명·줄 번호는 부른 곳에서 저절로 얻는다. 줄마다 바로 파일에 쓰므로 중간에 죽어도 그때까지 남는다.
- 입력값·출력값은 줄이거나 바꾸지 않고 전체를 남긴다. 표기 = 파이썬 값 표기('1'은 글자, 1은 숫자, None은 값 없음).
  줄바꿈은 \\n으로 적고, restore()가 원래 값으로 되돌린다. 값을 넘기지 않은 칸은 '없음'.
- 글자로 적을 수 없는 자료(이미지·PDF)만 원본을 <로그 이름>_files에 그대로 두고 경로와 지문을 적는다.
- 비밀번호·API 키·로그인 토큰만 값 대신 있음/없음.
- 더 남기기 = log.ok(입력, 출력) · log.warning(입력, 출력, 이유) · log.debug. log.error는 '결과 오류'로 만든다.
- start 밖(부품 시험 등)에서는 아무것도 남기지 않는다. 메서드의 self는 넘긴 값이 아니므로 적지 않는다.
- 한계: 창·연결·열린 파일처럼 값이 아닌 것은 이름만 남는다. 필요한 값은 log.ok로 꺼내 적는다.

파일 = <결과 폴더>/logs/<소스코드>_<시작 시각>.log(커지면 .002.log…로 나눔)와 .summary.json(건수·검산·최종 판정).
최종 판정 = 정상 / 실행 오류(중간에 멈춤) / 결과 오류(끝까지 돌았지만 건수나 검산이 안 맞음, 전체 입력 0건).
0건이 맞을 수 있는 앱만 log.start(…, zero_ok="새 주문이 없는 날이 있음")처럼 까닭을 밝힌다. 요약에 그 까닭이 남는다.
정상이 아니면 예외가 올라가 끝 코드가 0이 아니다. 요약은 시작할 때 '실행 오류(아직 끝나지 않음)'로 먼저 써 두므로
강제로 꺼져도 정상으로 보이지 않는다.
계속 켜 두는 앱(화면·서버)은 작업 한 번마다 start를 쓰고 ResultError를 받아 알린다.
"""
import ast
import dataclasses
import functools
import hashlib
import importlib
import inspect
import json
import re
import shutil
import sys
import sysconfig
import threading
import traceback
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from contextvars import ContextVar, Token
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from enum import Enum
from fractions import Fraction
from pathlib import Path, PurePath
from types import FrameType, FunctionType, ModuleType, TracebackType
from typing import Any
from uuid import UUID

OK, ERROR, WARNING, DEBUG = "[정상]", "[error]", "[warning]", "[debug]"
NORMAL, STOPPED, WRONG = "정상", "실행 오류", "결과 오류"
FOLDER, SUMMARY, BAR = "logs", ".summary.json", " | "
ORIGINAL = "원본"
NOTHING = object()  # 넘긴 값이 없음(None이라는 값과 구분)

_SECRET_NAME = re.compile(r"api[_-]?key|secret|token|passw|pwd|cookie|authorization|credential|private[_-]?key"
                          r"|access[_-]?key|비밀번호|인증키|API 키|토큰", re.I)
_SECRET_TEXT = [  # 글 속의 비밀 값. 다른 글을 바꾸지 않도록 모양이 분명한 것만
    (re.compile(r"((?:api[_-]?key|secret[_-]?key|client[_-]?secret|(?:access|refresh|auth|session)[_-]?token|password"
                r"|passwd|pwd|비밀번호|인증키|API 키)[\"']?\s*[=:]\s*[\"']?)(?!(?:있음|없음|None|null)\b)[^\s\"'&,;}]+",
                re.I), r"\1있음"),
    (re.compile(r"\b((?:Bearer|Basic)\s+)[\w.~+/=-]{8,}"), r"\1있음"),
    (re.compile(r"(://[^/\s:@]+:)[^@\s/]+@"), r"\1있음@"),
    (re.compile(r"\b(?:sk-[\w*-]{16,}|eyJ[\w-]{10,}\.[\w.-]+)"), "있음"),
]
_FILE = re.compile(r"^(.+_(\d{8}_\d{6}_\d{6}))\.log$")
_LIBRARY = tuple(str(Path(sysconfig.get_path(k))).lower() for k in ("stdlib", "platstdlib", "purelib", "platlib"))
_ME = (lambda: 0).__code__.co_filename
_REBUILD = ("datetime", "decimal", "fractions", "uuid", "pathlib")  # restore()가 다시 만드는 값의 모듈
_now: ContextVar["Run | None"] = ContextVar("run", default=None)
_open: list["Run"] = []

Place = tuple[str, str, int]
Keep = Callable[[bytes], str]


class ResultError(Exception):
    """예외 없이 끝까지 돌았지만 결과가 정상이 아님."""


# ---------- 값을 그대로 글로 ----------
def _mask(text: str) -> str:
    for pattern, shown in _SECRET_TEXT:
        text = pattern.sub(shown, text)
    return text


def _type(value: Any) -> str:
    return f"{type(value).__module__}.{type(value).__qualname__}".replace("<locals>.", "")


def _is_app(value: Any) -> bool:
    """앱이 만든 클래스의 값인지(파이썬 기본·설치 패키지가 아님)."""
    file = getattr(sys.modules.get(type(value).__module__), "__file__", None)
    return bool(file) and not str(file).lower().startswith(_LIBRARY)


def _fields(value: Any) -> dict[str, Any] | None:
    """이름 붙은 칸이 있는 값이면 {이름: 값}."""
    if dataclasses.is_dataclass(value):
        return {f.name: getattr(value, f.name) for f in dataclasses.fields(value) if hasattr(value, f.name)}
    if isinstance(value, tuple) and hasattr(value, "_fields"):
        return dict(zip(value._fields, value, strict=True))
    if hasattr(value, "columns") and hasattr(value, "itertuples"):  # pandas 표
        return {"columns": list(value.columns), "index": list(value.index), "dtypes": [str(t) for t in value.dtypes],
                "data": list(value.itertuples(index=False, name=None))}
    if hasattr(value, "dtype") and hasattr(value, "tolist"):  # numpy·pandas 열
        extra = {"index": list(value.index)} if hasattr(value, "index") and not callable(value.index) else {}
        return {"dtype": str(value.dtype), **extra, "data": value.tolist()}
    if _is_app(value) and not isinstance(value, (type, ModuleType, BaseException)):
        found = [c.__dict__.get("__slots__", ()) for c in type(value).__mro__]
        slots = [s for names in found for s in ([names] if isinstance(names, str) else names) if s[:2] != "__"]
        return {**{s: getattr(value, s) for s in slots if hasattr(value, s)}, **getattr(value, "__dict__", {})}
    return None


def _scalar(value: Any, keep: Keep | None) -> str | None:
    """더 나눌 것이 없는 값의 표기. 아니면 None."""
    kind = type(value)
    if value is NOTHING:
        return "없음"
    if value is None or kind in (bool, int, float, complex):
        return repr(value)
    if kind is str:
        return repr(_mask(value))
    if isinstance(value, Enum):
        return f"{_type(value)}({value.name!r})"
    if isinstance(value, (bytes, bytearray)):
        raw = bytes(value)
        try:
            shown = repr(raw) if keep is None or "\0" not in raw.decode("utf-8") else keep(raw)
        except UnicodeDecodeError:
            shown = keep(raw) if keep else repr(raw)
        return shown if kind is bytes else f"{_type(value)}({shown})"
    if isinstance(value, (date, time)):
        zone = getattr(value, "tzinfo", None)
        named = "" if zone is None or isinstance(zone, timezone) else f", 시간대={str(zone)!r}"
        return f"{_type(value)}({value.isoformat()!r}{named})"
    if isinstance(value, timedelta):
        return f"{_type(value)}(days={value.days}, seconds={value.seconds}, microseconds={value.microseconds})"
    if isinstance(value, (Decimal, Fraction, UUID, PurePath)):
        return f"{_type(value)}({_mask(str(value))!r})"
    if isinstance(value, (int, float, str)) and not hasattr(value, "dtype"):  # 기본 값을 물려받은 종류
        if isinstance(value, str):
            return f"{_type(value)}({_mask(str.__str__(value))!r})"
        return f"{_type(value)}({int(value) if isinstance(value, int) else float(value)!r})"
    return None


def _write(value: Any, name: str, keep: Keep | None, inside: tuple[int, ...]) -> str:
    if name and _SECRET_NAME.search(name) and not ("token" in name.lower() and isinstance(value, (int, float))):
        return "없음" if value is None or (isinstance(value, str) and not value) else "있음"  # 숫자인 token 칸 = 개수
    if (text := _scalar(value, keep)) is not None:
        return text
    if id(value) in inside:
        return f"되돌이({_type(value)!r})"  # 자기 자신을 담은 값
    inside = (*inside, id(value))

    def each(items: Iterable[Any]) -> str:
        return ", ".join(_write(v, "", keep, inside) for v in items)

    def pairs(items: Mapping[Any, Any]) -> str:
        cells = [(_write(k, "", keep, inside), _write(v, k if isinstance(k, str) else "", keep, inside))
                 for k, v in items.items()]
        return "{" + ", ".join(f"{k}: {v}" for k, v in cells) + "}"

    fields = _fields(value)
    if fields is not None and not isinstance(value, Mapping):
        return f"{_type(value)}({pairs(fields)})"
    if isinstance(value, BaseException):
        return f"{_type(value)}({each(value.args)})"
    if isinstance(value, (list, tuple, set, frozenset)):
        inner = each(value)
        if type(value) is list:
            return f"[{inner}]"
        if type(value) is tuple:
            return f"({inner}{',' if len(value) == 1 else ''})"
        if type(value) is set and value:
            return f"{{{inner}}}"
        return f"{_type(value)}([{inner}])"
    if isinstance(value, Mapping):
        return pairs(value) if type(value) is dict else f"{_type(value)}({pairs(value)})"
    if hasattr(value, "keys") and hasattr(value, "__getitem__"):  # sqlite3.Row 등
        return f"{_type(value)}({pairs({k: value[k] for k in value.keys()})})"  # noqa: SIM118 — 행은 in이 값을 봄
    return f"{_type(value)}({_mask(repr(value))!r})"


def text(value: Any, keep: Keep | None = None, name: str = "") -> str:
    """값 전체를 한 줄 글로. 자료 안의 ' | '는 칸 구분과 섞이지 않게 ' \\x7c '로 적는다(restore가 되돌림)."""
    return _write(value, name, keep, ()).replace(BAR, " \\x7c ")


@dataclasses.dataclass(frozen=True)
class Kept:
    """restore()가 원래 종류로 다시 만들지 않는 값(표·앱의 클래스 등) — 종류 이름과 그 안의 값."""

    type: str
    args: tuple[Any, ...]
    named: dict[str, Any]


def restore(written: str, folder: str | Path | None = None) -> Any:
    """로그의 입력=·출력= 뒤 글 → 원래 값. folder = 로그 폴더(원본 파일이 있는 값에만 필요)."""
    def back(n: ast.AST) -> Any:
        if isinstance(n, ast.Dict):
            return {back(k): back(v) for k, v in zip(n.keys, n.values, strict=True) if k is not None}
        if isinstance(n, (ast.List, ast.Tuple, ast.Set)):
            items = [back(e) for e in n.elts]
            return items if isinstance(n, ast.List) else tuple(items) if isinstance(n, ast.Tuple) else set(items)
        if isinstance(n, ast.Name):
            return float(n.id) if n.id in ("nan", "inf") else Kept(n.id, (), {})  # 있음·없음
        if isinstance(n, ast.UnaryOp) and isinstance(n.operand, ast.Name):
            return -back(n.operand)
        if isinstance(n, ast.Call):
            named = {k.arg or "": back(k.value) for k in n.keywords}
            return build(ast.unparse(n.func), [back(a) for a in n.args], named)
        return ast.literal_eval(n)

    def build(kind: str, args: list[Any], named: dict[str, Any]) -> Any:
        module, _, cls = kind.rpartition(".")
        if kind == ORIGINAL:
            raw = (Path(folder or ".") / named["파일"]).read_bytes()
            if hashlib.sha256(raw).hexdigest() != named["지문"]:
                raise ValueError(f"원본 파일이 로그를 남긴 때와 다름: {named['파일']}")
            return raw
        if module == "builtins" and cls in ("set", "frozenset", "bytearray"):
            return {"set": set, "frozenset": frozenset, "bytearray": bytearray}[cls](*args)
        if module.split(".")[0] in _REBUILD and "시간대" not in named:
            made = getattr(importlib.import_module(module), cls)
            return made.fromisoformat(*args) if cls in ("datetime", "date", "time") else made(*args, **named)
        return Kept(kind, tuple(args), named)

    return back(ast.parse(written, mode="eval").body)


# ---------- 부른 곳 ----------
def _place(frame: FrameType, line: int | None = None) -> Place:
    return Path(frame.f_code.co_filename).name, frame.f_code.co_name, line or frame.f_lineno


def _caller() -> FrameType:
    """이 파일 밖에서 부른 곳."""
    frame: FrameType | None = sys._getframe(1)
    while frame and frame.f_code.co_filename == _ME:
        frame = frame.f_back
    if frame is None:
        raise RuntimeError("부른 곳을 찾을 수 없음")
    return frame


def _broken_at(tb: TracebackType | None) -> tuple[FrameType, int] | None:
    """예외가 난 앱 코드의 자리(파이썬 기본·설치 패키지 안이면 그것을 부른 앱 코드)."""
    steps = [(f, n) for f, n in traceback.walk_tb(tb) if f.f_code.co_filename != _ME]
    mine = [s for s in steps if not s[0].f_code.co_filename.lower().startswith((*_LIBRARY, "<frozen"))]
    found = mine or steps
    return found[-1] if found else None


def _variables(frame: FrameType) -> dict[str, Any]:
    """예외가 난 순간 그 함수의 변수 값."""
    skip = (ModuleType, FunctionType, type, Run)
    found = {k: v for k, v in frame.f_locals.items() if k != "self" and not k.startswith("__")}
    return {k: v for k, v in found.items() if not isinstance(v, skip)}


def _argv(args: list[str]) -> list[Any]:
    """실행 명령. --password 다음 칸처럼 이름이 앞 칸에 있는 비밀 값은 적지 않는다."""
    names = ["", *(a if a.startswith("-") and "=" not in a else "" for a in args)]
    return ["있음" if _SECRET_NAME.search(name) else a for name, a in zip(names, args, strict=False)]


# ---------- 실행 한 번 ----------
class Run:
    """실행 한 번의 로그·건수·검산·요약. start()로 만들어 with로 쓴다."""

    def __init__(self, program: str, version: str, folder: str | Path, *, part_mb: float = 50, keep_days: int = 0,
                 max_mb: int = 0, zero_ok: str = "") -> None:
        if not program.strip() or not version.strip():
            raise ValueError("프로그램 이름과 판 번호가 있어야 함")
        self.program, self.version, self.folder = program, version, Path(folder) / FOLDER
        self.part_bytes, self.keep_days, self.max_mb = int(part_mb * 1024 * 1024), keep_days, max_mb
        self.zero_ok = zero_ok.strip()  # 전체 입력 0건도 정상인 까닭. 비었으면 0건 = 결과 오류
        self.place = _place(_caller())
        self.began = datetime.now()
        self.ended: datetime | None = None
        self.name = f"{re.sub(r'\W', '', Path(self.place[0]).stem) or 'app'}_{self.began:%Y%m%d_%H%M%S_%f}"
        self.path = self.folder / f"{self.name}.log"
        self.part = 1
        self.total: int | None = None
        self.good = self.errors = 0
        self.bad: Counter[str] = Counter()
        self.left: Counter[str] = Counter()
        self.checks: list[dict[str, Any]] = []
        self.crashed: list[str] = []
        self.lock = threading.RLock()

    def __enter__(self) -> "Run":
        self.folder.mkdir(parents=True, exist_ok=True)
        self._prune()
        self.file = self.path.open("xb")
        self._save(STOPPED, ["아직 끝나지 않음 — 실행 중이거나 강제로 꺼짐"])
        self.write(OK, {"실행 시작": _argv(sys.argv), "작업 폴더": str(Path.cwd())},
                   {"프로그램": self.program, "판": self.version}, place=self.place)
        self.before: Token[Run | None] = _now.set(self)
        _open.append(self)
        self.thread_hook = threading.excepthook
        threading.excepthook = self._thread_failed
        return self

    def __exit__(self, kind: type[BaseException] | None, error: BaseException | None,
                 tb: TracebackType | None) -> None:
        threading.excepthook = self.thread_hook
        _open.remove(self)
        _now.reset(self.before)
        finished = error is None or (isinstance(error, SystemExit) and not error.code)
        if error is not None and not finished:
            self._failed(error, tb)
        self.ended = datetime.now()
        verdict, why = self.verdict()
        self.write(OK if verdict == NORMAL else ERROR, {"실행 종료": self.program}, {"판정": verdict},
                   " · ".join(why), self.place)
        self.file.close()
        shown = _screen(self._save(verdict, why), self.path)
        if sys.stdout is not None:  # 창 없는 실행(pythonw)에는 화면이 없음
            code = sys.stdout.encoding or "utf-8"
            sys.stdout.write(shown.encode(code, "replace").decode(code))
            sys.stdout.flush()
        if finished and verdict != NORMAL:
            raise ResultError(f"{verdict} — {' · '.join(why)}")

    # ----- 줄 쓰기 -----
    def write(self, level: str, given: Any = NOTHING, result: Any = NOTHING, reason: str = "",
              place: Place | None = None) -> None:
        self._line(level, text(given, self._keep), text(result, self._keep), reason, place or _place(_caller()))

    def _line(self, level: str, given: str, result: str, reason: str, place: Place) -> None:
        file, function, line = place
        cells = [level, file, f"{function}:{line}", f"입력={given}", f"출력={result}"]
        with self.lock:
            self.errors += level == ERROR
            row = [f"{datetime.now():%Y-%m-%d %H:%M:%S}", *cells, *([f"이유={text(reason)}"] if reason else [])]
            data = (BAR.join(row) + "\n").encode("utf-8")
            if self.file.tell() and self.file.tell() + len(data) > self.part_bytes:
                self.file.close()
                self.part += 1
                self.file = (self.folder / f"{self.name}.{self.part:03d}.log").open("xb")
            self.file.write(data)
            self.file.flush()

    def _keep(self, raw: bytes) -> str:
        """글자로 적을 수 없는 자료의 원본을 로그 옆에 두고 경로와 지문을 적는다(같은 자료는 한 번만)."""
        mark = hashlib.sha256(raw).hexdigest()
        path = self.folder / f"{self.name}_files" / f"{mark}.bin"
        with self.lock:
            path.parent.mkdir(exist_ok=True)
            if not path.exists():
                path.write_bytes(raw)
        return f"{ORIGINAL}(파일={path.relative_to(self.folder).as_posix()!r}, 지문={mark!r})"

    # ----- 건수와 검산 -----
    def received(self, count: int) -> None:
        """전체 입력 건수. 입력이 여러 개면 읽을 때마다 부른다(더함). 요약에만 쓴다."""
        with self.lock:
            self.total = (self.total or 0) + count

    def done(self, item: Any, result: Any = NOTHING, count: int = 1) -> None:
        """정상 처리. 표를 한꺼번에 처리하면 item·result에 표 전체, count에 건수."""
        with self.lock:
            self.good += count
        self.write(OK, item, result)

    def failed(self, item: Any, reason: Any, count: int = 1) -> None:
        """처리하지 못한 건."""
        with self.lock:
            self.bad[_mask(str(reason))] += count
        self.write(ERROR, item, reason=str(reason))

    def skipped(self, item: Any, reason: str, count: int = 1) -> None:
        """규칙에 따라 뺀 건. reason은 요약에 이유별 건수로 나온다."""
        with self.lock:
            self.left[_mask(reason)] += count
        self.write(WARNING, item, reason=reason)

    def check(self, what: str, seen: Any, ok: bool) -> None:
        """앱의 검산 — what 무엇을, seen 이번 입력과 결과에서 실제로 본 값, ok 맞았는지."""
        shown = _mask(seen) if isinstance(seen, str) else text(seen)
        with self.lock:
            self.checks.append({"what": what, "seen": shown, "ok": bool(ok)})
        self.write(OK if ok else ERROR, {"검산": what}, seen, "" if ok else "검산이 안 맞음")

    # ----- 끝 -----
    def _failed(self, error: BaseException, tb: TracebackType | None) -> None:
        """멈추게 한 예외의 위치·이유·그때의 변수 값."""
        at = _broken_at(tb)
        place = _place(*at) if at else self.place
        if isinstance(error, KeyboardInterrupt):
            why = "사용자가 중단함"
        elif isinstance(error, SystemExit):
            why = f"앱이 멈춤: {error.code}"
        else:
            why = f"{type(error).__name__}: {error}"
        self.crashed.append(_mask(f"{why} (위치 {place[0]} {place[1]}:{place[2]})"))
        self.write(ERROR, _variables(at[0]) if at else NOTHING, reason=why, place=place)

    def _thread_failed(self, args: Any) -> None:
        if args.exc_value is not None and not issubclass(args.exc_type, SystemExit):
            self._failed(args.exc_value, args.exc_traceback)
        self.thread_hook(args)

    def verdict(self) -> tuple[str, list[str]]:
        """최종 판정과 이유. '예외 없이 끝남'만으로는 정상이 아니다."""
        if self.crashed:
            return STOPPED, self.crashed
        bad, left, why = sum(self.bad.values()), sum(self.left.values()), []
        if self.total is None:
            why.append("전체 입력 건수를 세지 않음")
        elif self.total != self.good + bad + left:
            why.append(f"건수가 안 맞음: 전체 {self.total} ≠ 정상 {self.good} + 오류 {bad} + 제외 {left}")
        if self.total == 0 and not self.zero_ok:
            why.append("전체 입력이 0건 — 0건이 맞을 수 있는 앱이면 zero_ok에 까닭을 적음")
        if self.total and not self.good:
            why.append(f"입력이 {self.total}건인데 정상 처리 0건")
        why += [f"오류 {n}건: {reason}" for reason, n in self.bad.most_common()]
        if not self.checks:
            why.append("검산을 하나도 하지 않음")
        why += [f"검산이 안 맞음: {c['what']} — {c['seen']}" for c in self.checks if not c["ok"]]
        if self.errors and not why:
            why.append(f"[error] 줄이 {self.errors}개 있음")
        return (WRONG, why) if why else (NORMAL, [])

    def _save(self, verdict: str, why: list[str]) -> dict[str, Any]:
        summary = {
            "프로그램": self.program, "소스코드": self.place[0], "판": self.version,
            "시작": f"{self.began:%Y-%m-%d %H:%M:%S}", "종료": f"{self.ended:%Y-%m-%d %H:%M:%S}" if self.ended else "",
            "전체 입력": self.total, "정상 처리": self.good, "오류": sum(self.bad.values()), "제외": dict(self.left),
            "0건 허용": self.zero_ok, "검산": self.checks, "판정": verdict, "이유": why,
        }
        data = json.dumps(summary, ensure_ascii=False, indent=1).encode("utf-8", "backslashreplace")
        (self.folder / f"{self.name}{SUMMARY}").write_bytes(data)
        return summary

    def _prune(self) -> None:
        """설정한 보관 기간(keep_days)·용량(max_mb)을 넘은 옛 실행의 로그를 지운다. 0이면 지우지 않는다(기본)."""
        if not self.keep_days and not self.max_mb:
            return
        old = sorted((m[2], m[1]) for p in self.folder.glob("*.log") if (m := _FILE.match(p.name)))
        size, cut = 0, f"{self.began - timedelta(days=self.keep_days):%Y%m%d_%H%M%S_%f}"
        for when, name in reversed(old):
            files, kept = list(self.folder.glob(f"{name}.*")), self.folder / f"{name}_files"
            size += sum(f.stat().st_size for f in [*files, *kept.glob("*")])
            if (self.keep_days and when < cut) or (self.max_mb and size > self.max_mb * 1024 * 1024):
                for f in files:
                    f.unlink()
                if kept.is_dir():
                    shutil.rmtree(kept)


def _screen(s: dict[str, Any], path: Path) -> str:
    """요약을 사람이 읽는 글로."""
    left, checks = s["제외"], s["검산"]
    reasons = f"({', '.join(f'{k} {n}' for k, n in left.items())})" if left else ""
    lines = [
        "──── 실행 요약 ────",
        f"프로그램: {s['프로그램']} ({s['소스코드']}) · 판 {s['판']}",
        f"시각: {s['시작']} ~ {s['종료']}",
        f"건수: 전체 입력 {'세지 않음' if s['전체 입력'] is None else s['전체 입력']} · 정상 {s['정상 처리']}"
        f" · 오류 {s['오류']} · 제외 {sum(left.values())}{reasons}",
        *([f"0건 허용: {s['0건 허용']}"] if s["전체 입력"] == 0 and s["0건 허용"] else []),
        f"검산: {len(checks)}가지 중 {sum(c['ok'] for c in checks)}가지 맞음",
        *(f"  - {'맞음' if c['ok'] else '틀림'} · {c['what']}: {c['seen']}" for c in checks),
        f"판정: {s['판정']}",
        *(f"  - {why}" for why in s["이유"]),
        f"로그: {path}",
    ]
    return "\n".join(lines) + "\n"


# ---------- 앱이 부르는 것 ----------
start = Run


def _active() -> Run | None:
    run = _now.get()
    if run is None and len(_open) > 1:
        raise RuntimeError("실행이 둘 이상 열려 어느 로그인지 알 수 없음 — 작업 스레드에는 run을 넘겨 run.write를 쓴다")
    return run or (_open[0] if _open else None)


def _note(level: str, given: Any, result: Any, reason: str) -> None:
    if run := _active():
        run.write(level, given, result, reason)


def ok(given: Any = NOTHING, result: Any = NOTHING) -> None:
    _note(OK, given, result, "")


def debug(given: Any = NOTHING, result: Any = NOTHING) -> None:
    _note(DEBUG, given, result, "")


def warning(given: Any = NOTHING, result: Any = NOTHING, reason: str = "") -> None:
    _note(WARNING, given, result, reason)


def error(given: Any = NOTHING, result: Any = NOTHING, reason: str = "") -> None:
    _note(ERROR, given, result, reason)


def traced[**P, R](function: Callable[P, R]) -> Callable[P, R]:
    """함수를 부를 때마다 받은 값과 돌려준 값을 [정상] 한 줄로."""
    later = (inspect.iscoroutinefunction, inspect.isgeneratorfunction, inspect.isasyncgenfunction)
    if any(is_later(function) for is_later in later):
        raise TypeError(f"{function.__name__}: async·yield 함수는 안에서 log.ok(입력, 출력)을 부른다")
    signature, code = inspect.signature(function), inspect.unwrap(function).__code__
    place = (Path(code.co_filename).name, code.co_name, code.co_firstlineno)

    @functools.wraps(function)
    def inner(*args: P.args, **kwargs: P.kwargs) -> R:
        run = _active()
        if run is None:
            return function(*args, **kwargs)
        bound = signature.bind(*args, **kwargs)
        bound.apply_defaults()
        # 함수가 받은 값을 안에서 바꿀 수 있어 부르기 전에 적어 둔다
        given = text({k: v for k, v in bound.arguments.items() if k not in ("self", "cls")}, run._keep)
        try:
            result = function(*args, **kwargs)
        except Exception as e:
            # 앱이 받아서 이어 갈 수도 있어 [warning]. 앱을 멈추게 하면 종료 때 [error]로 남는다.
            run._line(WARNING, given, text(NOTHING), f"{type(e).__name__}: {e}", place)
            raise
        run._line(OK, given, text(result, run._keep, code.co_name), "", place)
        return result
    return inner
