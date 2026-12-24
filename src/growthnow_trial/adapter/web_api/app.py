"""API の起動の口(uvicorn growthnow_trial.adapter.web_api.app:app)。

設定は環境の変数から読み、組み立ては adapter.bootstrap が行う。DB の接続は PGHOST などで渡す。
"""
from __future__ import annotations

import logging
import os

from ..bootstrap import AdapterAssembler, AdapterSettings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
app = AdapterAssembler(AdapterSettings.from_env(os.environ)).assemble()
