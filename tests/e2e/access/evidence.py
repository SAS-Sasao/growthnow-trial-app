"""E2E のエビデンス（out/evidence/access/。Git に入れない）。

- 画像: IT-18_P01_S02.png（操作の後）・IT-18_P01_E1.png（期待 1）
- results.jsonl: 1 行 1 件。操作・期待の文は書かない（番号は結合テスト仕様の steps・expected と 1 対 1）
- run.json: この回の情報
同じ組（種類・IT・パターン・番号）を撮り直したら行を置き換える。
"""
from __future__ import annotations

import contextlib
import datetime as dt
import fcntl
import json
import os
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / "out/evidence/access"
RESULTS = OUT / "results.jsonl"
JST = dt.timezone(dt.timedelta(hours=9))


def now() -> str:
    return dt.datetime.now(JST).isoformat(timespec="seconds")


@contextlib.contextmanager
def _locked():
    """ファイルを分けて同時に回しても行を失わないように、読み書きを排他する。"""
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT.parent / ".access.lock", "a+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def _replace(path, text: str) -> None:
    part = path.with_name(path.name + ".tmp")
    part.write_text(text, encoding="utf-8")
    os.replace(part, path)


def _upsert(row: dict) -> None:
    with _locked():
        _write_row(row)


def _write_row(row: dict) -> None:
    key = ("kind", "it", "pattern", "no")
    rows = []
    if RESULTS.exists():
        rows = [json.loads(line) for line in RESULTS.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = [r for r in rows if [r[k] for k in key] != [row[k] for k in key]] + [row]
    _replace(RESULTS, "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


class Evidence:
    def __init__(self, it: str, pattern: str):
        self.it, self.pattern = it, pattern

    def _shot(self, page, mark: str, title: str | None) -> str:
        OUT.mkdir(parents=True, exist_ok=True)
        name = f"{self.it}_P{int(self.pattern[1:]):02d}_{mark}" + (f"_{title}" if title else "") + ".png"
        page.screenshot(path=str(OUT / name), full_page=False)
        return name

    def step(self, page, no: int, title: str | None = None) -> None:
        """操作 no（1 始まり）の後。"""
        image = self._shot(page, f"S{no:02d}", title)
        _upsert({"kind": "step", "it": self.it, "pattern": self.pattern, "no": no, "image": image, "at": now()})

    def hold(self, page, no: int, title: str | None = None) -> str:
        """期待 no の画面を先に撮る（判定に後の操作が要るとき）。画像の名前を expect の image に渡す。"""
        return self._shot(page, f"E{no}", title)

    def expect(self, page, no: int, ok: bool, actual: str, title: str | None = None, image: str | None = None) -> None:
        """期待 no（1 始まり）。NG でも行を残してから落とす。"""
        image = image or self._shot(page, f"E{no}", title)
        _upsert({"kind": "expect", "it": self.it, "pattern": self.pattern, "no": no, "actual": actual,
                 "result": "OK" if ok else "NG", "image": image, "at": now()})
        assert ok, f"{self.it} {self.pattern} 期待 {no}: {actual}"


def run_info(browser_version: str, started: str, finished: str | None = None) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                            text=True, check=False).stdout.strip()
    with _locked():
        previous = json.loads((OUT / "run.json").read_text(encoding="utf-8")) if (OUT / "run.json").exists() else {}
        if previous.get("commit") == commit:   # ファイルごとに分けて回した分は 1 回の実行として数える
            started = min(started, previous.get("started") or started)
        _write_run(browser_version, commit, started, finished)


def _write_run(browser_version, commit, started, finished) -> None:
    data = {"spec_tag": "spec/v1", "commit": commit, "feature": "access", "executor": "e2e（Playwright）",
            "env": f"Chromium {browser_version}・1280×800・ライト", "started": started, "finished": finished}
    _replace(OUT / "run.json", json.dumps(data, ensure_ascii=False, indent=2) + "\n")
