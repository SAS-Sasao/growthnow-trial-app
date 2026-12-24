"""master（組 party）の @api のステップ定義の fixture。

DB と組み立ては tests/unit/access/、前提の行と要求の本文は tests/unit/master/party/ の補助を使い回す。
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

TESTS = pathlib.Path(__file__).resolve().parents[3]
ACCESS = TESTS / "unit" / "access"
PARTY = TESTS / "unit" / "master" / "party"
sys.path.insert(0, str(ACCESS))
sys.path.insert(0, str(PARTY))

import master_party_support as support_party  # noqa: E402

_spec = importlib.util.spec_from_file_location("access_unit_fixtures_for_party_steps", ACCESS / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)

access_db_name = _unit.access_db_name
db = _unit.db
env = _unit.env

NOW = "2028-01-12T09:00:00+09:00"
ROLES = {"営業事務": "SALES_ADMIN", "経理": "ACCOUNTING", "品質保証・薬事の部署の担当": "QA_REGULATORY",
         "情報システム部": "IT_ADMIN"}
INSTITUTIONS = {"病院 A": "H000000001", "病院 D": "H000000004", "病院 G1": "H000000011",
                "病院 G2": "H000000012", "病院 G3": "H000000013"}
GROUP_CODE = "B000000010"  # 「法人 G」
TABLES = {"medical_institution": "institution_code", "billing_party": "billing_code",
          "delivery_destination": "destination_code", "sales_license": "institution_code, valid_from",
          "credit_limit": "billing_code", "short_expiry_consent": "institution_code"}


class PartyWorld:
    """1 件のシナリオで持ち回る物。"""

    def __init__(self, party):
        self.party = party
        self.env = party.env
        self.db = party.db
        self.callers: dict[str, object] = {}
        self.response = None
        self.before = None
        self.read_version = None

    def code(self, name) -> str:
        """医療機関の呼び名のコード。行が無ければ作る（「病院 G2」の登録のように、作らずに使う場面は INSTITUTIONS を引く）。"""
        code = INSTITUTIONS[name]
        if self.db.count("medical_institution", "institution_code = %s", [code]) == 0:
            support_party.add_inst(self.db, code, name)
        return code

    def api(self, who):
        if who not in self.callers:
            self.callers[who] = self.party.api(ROLES[who])
        return self.callers[who]

    def user_id(self, who) -> str:
        return self.party.user(ROLES[who]).user_id

    def snapshot(self):
        return {t: self.db.all(f"SELECT * FROM {t} ORDER BY {order}") for t, order in TABLES.items()}

    def act(self, call):
        """呼ぶ前の行を控えてから、call() の応答を持つ。"""
        self.before = self.snapshot()
        self.response = call()
        return self.response


@pytest.fixture
def world(env):
    party = support_party.Party(env)
    env.clock.set(NOW)
    return PartyWorld(party)
