"""結合テストを画面で通しながら、手順ごとの画面・ログ・DB の前後を証跡の道具の記録係で取る pytest の部品。試験は直さない。

    EVIDENCE_TOOLS=<証跡の道具のフォルダ> EVIDENCE_RUN=<回の名前> pytest -p docker.evidence_recorder tests/e2e/access/test_access_it18.py

試験が使う記録の書き方（tests/e2e/access/evidence.py の Evidence）の 3 つの口 step・hold・expect を、
道具の Recorder（evidence_capture.py）で書く物に差し替える。判定の式と期待値は試験のまま。EVIDENCE_TOOLS の既定は tools/。

- DB の前: 直前の手順の後。1 番目の手順は、準備が済んで画面を開いた時（retakes）。表はシナリオの機能が作る・直す・消す表（capture_plan）
- ログ: 手順の始めから終わりまでの api のログ。api のログに要求の ID が無いので時刻で絞り、見張りの GET /health は除く
- 手順の途中で試験が落ちたら、次の手順に「止まった」を残す（成績書で NG になる）
"""
from __future__ import annotations

import csv
import datetime as dt
import functools
import json
import os
import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
TOOLS = pathlib.Path(os.environ.get("EVIDENCE_TOOLS", ROOT / "tools"))
JST = dt.timezone(dt.timedelta(hours=9))
EXECUTOR = "自動実行（画面の操作を再現する試験）"


def tools():
    """証跡の道具。案件の tools/ と同じ名前の部品があるので、道具のフォルダを先に見て読み込む。"""
    sys.path.insert(0, str(TOOLS))
    try:
        import evidence_book
        import evidence_capture
    finally:
        sys.path.remove(str(TOOLS))
    return evidence_capture, evidence_book


# ---------------------------------------------------------------- 実際の欄
@functools.lru_cache(maxsize=1)
def roles() -> dict[str, str]:
    with (ROOT / "seeds/local/role.csv").open(encoding="utf-8") as f:
        return {r["role_code"]: r["role_name"] for r in csv.DictReader(f)}


PROBLEM = re.compile(r'\{"type":"about:blank".*?(?:"correlation_id":"[^"]*"\}|(?=・(?!")|$))')
LIST = re.compile(r"\[(?:'[^'\[\]]*'(?:, )?)*\]")


def plain(actual: str, names: dict[str, str]) -> str:
    """発注元が読む「実際」の欄の文。応答の生の形・一覧の形・手元の URL・役割の記号だけを言い換え、値は変えない。"""
    def problem(m):
        code, title = (re.search(rf'"{k}":"([^"]*)"', m.group(0)) for k in ("code", "title"))
        return f"{code.group(1)}「{title.group(1)}」" if code and title else m.group(0)

    text = PROBLEM.sub(problem, actual)
    text = LIST.sub(lambda m: "・".join(re.findall(r"'([^']*)'", m.group(0))) or "無し", text)
    text = re.sub(r"https?://(?:127\.0\.0\.1|localhost):\d+(/[\w\-/]*)?(?:\?[\w=&%\-]*)?", lambda m: f"{m.group(1) or '/'} の画面", text)
    for code in sorted(names, key=len, reverse=True):
        text = re.sub(rf"(?<![A-Z0-9_]){re.escape(code)}(?![A-Z0-9_])", names[code], text)
    return text


# ---------------------------------------------------------------- DB の前後
def retakes(first: bool, prep: bool, login: bool, changed: bool) -> bool:
    """画面を開く時に、DB の前を取り直すか。first は 1 番目の手順、prep は前を取った後に準備のデータを足したか、
    login は画面のログインの要求があったか、changed はログインのほかに画面か API で変えたか。迷う形は取り直さない（変わった行を消さない）。"""
    return not changed and (prep or first and not login)


def snapshot_sql(tables: list[tuple[str, list[str]]], limit: int) -> str:
    """表ごとの新しい行と全体の数を、1 回の問合せで同じ時点の物として取る。予約語の表（return）があるので名前を引用符で囲む。"""
    parts = []
    for table, key in tables:
        order = ", ".join(f'"{k}" desc' for k in key) or "1"
        parts.append(f"'{table}', (select json_build_object('rows', coalesce(json_agg(t), '[]'), 'total', (select count(*) from \"{table}\")) "
                     f'from (select * from "{table}" order by {order} limit {limit}) t)')
    return "select json_build_object(" + ", ".join(parts) + ")"


class Take:
    """1 回の実施。道具の Recorder を 1 つ持つ。"""

    def __init__(self, folder: pathlib.Path, meta: dict, runner=None):
        self.ec, book = tools()
        outer = self

        class Recorder(self.ec.Recorder):
            def select(self, table, where="", newest=None):
                return outer.taken[table]

            def logs(self, since, until, rid):
                return [line for line in super().logs(since, until, rid) if '"GET /health ' not in line]

        self.meta = meta
        self.rec = Recorder(ROOT, folder, meta, runner=runner)
        self.plan = book.capture_plan(ROOT)
        self.taken: dict = {}
        found = self._psql("select table_name from information_schema.tables where table_schema = current_schema()")
        self.exist = set(found.split())

    def _psql(self, sql: str) -> str:
        return self.rec.run(self.rec.compose + [
            "exec", "-T", "db", "sh", "-c", 'psql -X -q -At -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" '
            '-c "set default_transaction_read_only = on" -c "$0"', sql])

    def tables(self, it: str, pattern: str) -> list[str]:
        plan = self.plan.get((it, pattern)) or {}
        names = [d["table"] for one in plan.values() for d in one["db"]]
        return [t for t in dict.fromkeys(names) if t in self.exist]

    def snapshot(self, tables: list[str]) -> dict:
        if not tables:
            return {}
        got = json.loads(self._psql(snapshot_sql([(t, self.rec.ent[t]["key"]) for t in tables], self.ec.ROW_LIMIT)).strip().splitlines()[-1])
        return {t: (got[t]["rows"], int(got[t]["total"])) for t in tables}

    def case(self, it: str, pattern: str) -> Case:
        return Case(self, it, pattern)

    def finish(self) -> None:
        self.ec.put_json(self.rec.dir / "run.json", {**self.meta, "finished": self.ec._now()})


class Case:
    """1 パターン。試験の Evidence と同じ 3 つの口を持つ。"""

    def __init__(self, take: Take, it: str, pattern: str):
        self.take, self.it, self.pattern = take, it, pattern
        self.tables = take.tables(it, pattern)
        self.last, self.page, self.said = 0, None, set()
        self.open()

    def open(self) -> None:
        """ここを、次の手順の前にする。"""
        self.before = self.take.snapshot(self.tables)
        self.start = self.take.ec._now()
        self.prep = self.login = self.changed = False

    def going(self) -> None:
        """画面を開く直前。"""
        if retakes(self.last == 0, self.prep, self.login, self.changed):
            self.open()

    def _close(self, page, no: int, mark: dict) -> None:
        rec = self.take.rec
        rec._append({"kind": "begin", "it": self.it, "pattern": self.pattern, "no": no, "at": self.start})
        self.take.taken = after = self.take.snapshot(self.tables)
        db = [{"table": t, **({"newest": self.take.ec.ROW_LIMIT} if max(self.before[t][1], after[t][1]) > self.take.ec.ROW_LIMIT else {})}
              for t in self.tables]
        name = rec._free(self.take.ec.request_id(self.it, self.pattern, no, "S"))
        rec._after(self.it, self.pattern, no, name, None, self.start, page, db, True, dict(enumerate(self.before.values())), "", mark)
        self.last = max(self.last, no)
        self.open()

    def step(self, page, no: int, title: str | None = None) -> None:
        self._close(page, no, {})

    def stopped(self, error: BaseException) -> None:
        """試験が記録の外で落ちた。次の手順（全部済んでいれば最後の手順）に印を残す。"""
        steps = len((self.take.plan.get((self.it, self.pattern)) or {1: None}))
        self._close(self.page, min(self.last + 1, steps), self.take.ec.stop_mark(error))

    def hold(self, page, no: int, title: str | None = None) -> str:
        rec = self.take.rec
        return rec._shot(page, rec._free(self.take.ec.request_id(self.it, self.pattern, no, "E")) + ".png")

    def expect(self, page, no: int, ok: bool, actual: str, title: str | None = None, image: str | None = None) -> None:
        rec = self.take.rec
        row = {"kind": "expect", "it": self.it, "pattern": self.pattern, "no": no, "actual": plain(str(actual), roles()) or "（画面に文が無い）",
               "result": "OK" if ok else "NG", "at": self.take.ec._now(), "image": image or self.hold(page, no)}
        rec._seal(row)
        rec._append(row)
        if not ok:
            error = AssertionError(f"{self.it} {self.pattern} 期待 {no}: {actual}")
            self.said.add(str(error))
            raise error


# ---------------------------------------------------------------- pytest への差し込み
_take: Take | None = None
_cases: list[Case] = []


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def _meta(items) -> dict:
    """回の頭。仕様が凍結した版から変わっているか、直しがコミットされていなければ始めない（どの版か言えない）。"""
    import importlib.metadata

    tag = _git("describe", "--tags", "--abbrev=0", "--match", "spec/v*")
    changed = _git("diff", "--name-only", tag, "--", "specs", "docs/01-requirements", "docs/02-design")
    dirty = _git("status", "--porcelain", "--", "src", "db", "specs", "docs", "tests", "docker", "seeds")
    if changed or dirty:
        raise pytest.UsageError(f"凍結した仕様 {tag} から変わった物: {changed or '無し'}。コミットしていない物: {dirty or '無し'}")
    return {"spec_tag": tag, "commit": _git("rev-parse", "--short", "HEAD"), "feature": os.environ["EVIDENCE_RUN"].rsplit("_", 1)[0],
            "executor": EXECUTOR, "env": f"Chromium（Playwright {importlib.metadata.version('playwright')}）・画面 1280×800・ライトの表示",
            "started": dt.datetime.now(JST).isoformat(timespec="seconds")}


def _prepared() -> bool:
    """いまの API の呼び出しが、準備のデータを作る補助（make_user・Setup）の中からか。"""
    frame = sys._getframe(1)
    while frame:
        code = frame.f_code
        if code.co_qualname.startswith(("make_user.", "Setup.", "user")) and "tests/e2e/" in code.co_filename:
            return True
        frame = frame.f_back
    return False


def _requested(request) -> None:
    if request.method in ("GET", "HEAD", "OPTIONS") or "/api/" not in request.url:
        return
    for case in _cases:
        if "/auth/" in request.url and request.url.endswith("/login"):
            case.login = True
        else:
            case.changed = True


def _patch_playwright() -> None:
    from playwright.sync_api import Browser, Page

    new_context, goto = Browser.new_context, Page.goto

    def context(self, **options):
        made = new_context(self, **options)
        made.on("request", _requested)
        return made

    def going(self, url, **options):
        for case in _cases:
            case.page = self
            case.going()
        return goto(self, url, **options)

    Browser.new_context, Page.goto = context, going


def _patch_tests() -> None:
    """試験の補助（確定した物）を、ファイルはそのままで、動いている間だけ差し替える。"""
    for name in ("evidence", "master_evidence"):
        module = sys.modules.get(name)
        if module is None:
            continue
        module.run_info = lambda *args, **options: None

        def init(self, it, pattern):
            self.it, self.pattern, self.case = it, pattern, _take.case(it, pattern)
            _cases.append(self.case)

        module.Evidence.__init__ = init
        for way in ("step", "hold", "expect"):
            setattr(module.Evidence, way, lambda self, *a, _way=way, **k: getattr(self.case, _way)(*a, **k))
    for name in ("e2e_access_kit", "e2e_access_base"):
        module = sys.modules.get(name)
        if module is None or hasattr(module.Api, "_evidence"):
            continue
        call = module.Api.call

        def watched(self, method, path, *args, _call=call, **options):
            prepared = _prepared()
            for case in _cases:
                if prepared:
                    case.prep = True
                elif method != "GET" and not path.endswith("/login"):
                    case.changed = True
            return _call(self, method, path, *args, **options)

        module.Api.call, module.Api._evidence = watched, True


def pytest_collection_finish(session) -> None:
    global _take
    if not os.environ.get("EVIDENCE_RUN") or session.config.option.collectonly:
        return
    _take = Take(ROOT / "out/evidence" / os.environ["EVIDENCE_RUN"], _meta(session.items))
    _patch_tests()
    _patch_playwright()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    if call.when == "call":
        for case in _cases:
            error = call.excinfo.value if call.excinfo else None
            if error is not None and not any(said in str(error) for said in case.said):
                case.stopped(error)
    yield
    if call.when == "teardown":
        _cases.clear()


def pytest_sessionfinish(session) -> None:
    if _take:
        _take.finish()
