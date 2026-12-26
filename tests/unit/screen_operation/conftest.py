"""screen_operation の単体テストの補助。画面に描かない .ts の関数を、Node の型を外して読む働きで直に呼ぶ（ブラウザも DB も使わない）。

Node の側の失敗（ファイルが無い・関数が無い・例外）は値で受けて assert で落とす。例外のまま落とすと、赤の確認で
「未実装」でなく「試験の誤り」に分けられる。
"""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[3]
PLACE = ROOT / "src/web/shared/screen"      # MD-31 のクラスの名前と同じ名前の .ts（KeyBar.ts など）を置く所

# 引数の組を順に渡し、1 組ごとに {value} か {error} を返す。関数が無ければ {missing}
RUNNER = """
const [url, name, calls] = process.argv.slice(1);
const plain = v => (v === undefined ? null : v);
let out;
try {
  const fn = (await import(url))[name];
  out = typeof fn !== "function" ? { missing: `${name} が関数でない` } : {
    results: JSON.parse(calls).map(args => {
      try { return { value: plain(fn(...args)) }; } catch (e) { return { error: String(e) }; }
    }),
  };
} catch (e) {
  out = { missing: `${e?.code ?? ""} ${e?.message ?? e}`.trim() };
}
console.log(JSON.stringify(out));
"""


@pytest.fixture(scope="session")
def node():
    path = shutil.which("node")
    assert path, "Node が無い（24 以上が要る）"
    version = subprocess.run([path, "--version"], capture_output=True, text=True, check=True).stdout.strip()
    assert int(version.lstrip("v").split(".")[0]) >= 24, f"Node が古い: {version}（24 以上が要る）"
    return path


@pytest.fixture
def call(node):
    """call("KeyBar.resolve", [引数, …], [引数, …]) は、呼んだ順の値の並びを返す。"""

    def run(target, *calls):
        module, name = target.split(".")
        done = subprocess.run(
            [node, "--input-type=module", "-e", RUNNER, (PLACE / f"{module}.ts").as_uri(), name,
             json.dumps(calls, ensure_ascii=False)],
            capture_output=True, text=True, timeout=30, check=False)
        lines = done.stdout.strip().splitlines()
        assert lines, f"{target} を呼べない: {done.stderr.strip()[:400]}"
        out = json.loads(lines[-1])
        assert "missing" not in out, f"{target} が未実装: {out['missing']}"
        failed = [r["error"] for r in out["results"] if "error" in r]
        assert not failed, f"{target} が例外を出した: {failed}"
        return [r["value"] for r in out["results"]]

    return run
