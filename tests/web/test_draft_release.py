"""ほかの人の直しと重なった欄を、ほかの人の値に合わせたら、持ち続けている前の版を手放す（src/web/shared/screen/DraftVersion.ts）。

DraftVersion.release({form, saved, held}) → 手放した後の、欄ごとに持ち続ける版。ブラウザも DB も使わない。
"""
from __future__ import annotations

import json
import pathlib
import subprocess

PLACE = pathlib.Path(__file__).resolve().parents[2] / "src/web/shared/screen/DraftVersion.ts"
SAVED = {"phone": "7", "address": "a", "roles": ["X", "Y"]}


def release(form, held):
    script = (f"const m = await import({json.dumps(PLACE.as_uri())});"
              "const d = JSON.parse(process.argv[1]);"
              "console.log(JSON.stringify(m.release ? m.release(d) : '未実装'));")
    done = subprocess.run(["node", "--input-type=module", "-e", script, json.dumps({"form": {**SAVED, **form}, "saved": SAVED, "held": held})],
                          capture_output=True, text=True, timeout=30, check=False)
    assert done.returncode == 0, done.stderr[:400]
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_ほかの人の値に合わせた欄だけを手放す():
    assert release({"address": "b"}, {"phone": 1, "address": 1}) == {"address": 1}


def test_まだ違う値の欄は持ち続ける():
    assert release({"phone": "9"}, {"phone": 1}) == {"phone": 1}


def test_並びの順だけの違いは同じ値と見る():
    assert release({"roles": ["Y", "X"]}, {"roles": 1}) == {}


def test_持っている版が無ければ何も変えない():
    assert release({"phone": "9"}, {}) == {}
