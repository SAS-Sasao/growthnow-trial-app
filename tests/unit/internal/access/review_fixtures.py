"""番号の無い細部の試験の fixture。tests/unit/access の fixture（env・db）と補助（support）をそのまま使う。

使う試験のモジュールが `from review_fixtures import access_db_name, db, env` で読み込む。ほかの試験には効かない。
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

_ACCESS = pathlib.Path(__file__).resolve().parents[2] / "access"
if str(_ACCESS) not in sys.path:
    sys.path.insert(0, str(_ACCESS))

_spec = importlib.util.spec_from_file_location("access_unit_fixtures", _ACCESS / "conftest.py")
_fixtures = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_fixtures)

access_db_name = _fixtures.access_db_name
db = _fixtures.db
env = _fixtures.env
