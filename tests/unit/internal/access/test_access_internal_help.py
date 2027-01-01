"""ヘルプ（API-112）の使い方の文が、画面一覧の「画面の使い方」と一致すること（SC-34。DB は要らない）。"""
from __future__ import annotations

import pathlib

import yaml

from growthnow_trial.application.access_app.screens import SCREENS

ROOT = pathlib.Path(__file__).resolve().parents[4]
KEY = "画面の使い方（ヘルプ・問合せ窓口に出す文）"


def test_使い方の文は画面一覧の画面の使い方と一致する():
    style = yaml.safe_load((ROOT / "docs/02-design/02-screens/screens.yaml").read_text(encoding="utf-8"))["style"]
    expected = dict(line.split(": ", 1) for line in style[KEY])
    assert {s.screen_id: s.usage for s in SCREENS} == expected
