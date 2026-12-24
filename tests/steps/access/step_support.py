"""sales/access のステップ定義の補助（登場人物と呼び出し口）。単体テストの support.py とは別の物。"""
from __future__ import annotations

import types

NOW = "2028-01-12T09:00:00+09:00"

# 呼び名 → (ログイン ID, 役割)
CAST = {
    "情報システム部": ("it01", ["IT_ADMIN"]),
    "営業事務": ("jimu01", ["SALES_ADMIN"]),
    "営業": ("eigyo01", ["SALES"]),
    "物流の担当": ("butsuryu01", ["LOGISTICS"]),
    "経理": ("keiri01", ["ACCOUNTING"]),
    "内部監査の担当": ("kansa01", ["INTERNAL_AUDIT"]),
    "社員 C1": ("user-c1", ["CONSIGNMENT_SALES"]),
    "社員 E1": ("user-e1", ["SALES_ADMIN"]),
    "社員 E2": ("user-e2", ["SALES_ADMIN"]),
    "社員 E3": ("user-e3", ["ACCOUNTING"]),
    "社員 E4": ("user-e4", ["SALES_ADMIN"]),
    "社員 E5": ("user-e5", ["SALES_ADMIN"]),
    "社員 E6": ("user-e6", ["SALES_ADMIN"]),
    "社員 E7": ("user-e7", ["SALES_ADMIN", "ACCOUNTING"]),
    "社員 M1": ("user-m1", ["BRANCH_MANAGER"]),
    "担当者 H1": ("user-h1", ["HOSPITAL_ORDER"]),
}


class World:
    """1 件のシナリオで持ち回る物。"""

    def __init__(self, environment):
        self.env = environment
        self.db = environment.db
        self.people = {name: environment.add_user(login_id, roles, user_id=login_id)
                       for name, (login_id, roles) in CAST.items()}
        self.callers: dict[str, object] = {}
        self.response = None
        self.data = types.SimpleNamespace()

    def who(self, name):
        return self.people[name]

    def login(self, name, password=None):
        """ログインした呼び出し口を作り直す。"""
        self.callers[name] = self.env.login(self.who(name), password)
        return self.callers[name]

    def api(self, name):
        """ログインしていなければログインする。"""
        return self.callers.get(name) or self.login(name)

    def try_login(self, name, password=None):
        """API-113 を呼んだ応答（成否は問わない）。(呼び出し口, 応答)。"""
        user = self.who(name)
        caller = self.env.client(user.user_type)
        return caller, self.env.local_login(caller, user.login_id, password or user.code)

    def version(self, name) -> int:
        return self.db.user(self.who(name).user_id)["version"]
