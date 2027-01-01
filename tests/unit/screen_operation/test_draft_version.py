"""DraftVersion（MD-31。PA-27）の単体テスト。仕様は specs/unit/sales/screen_operation.yaml。

DraftVersion.hold({form, saved, loaded, held, version}) → 欄ごとに持ち続ける版。form は読み直した値に直しかけを載せた後、
saved と version は読み直す前、loaded は読み直した値
DraftVersion.versionOf({form, saved, held, version, keys}) → keys を保存するときに送る版
"""
from __future__ import annotations

OLD = {"phone": "1", "address": "a", "roles": ["X", "Y"]}


def test_UT_1717_ほかの人の直しと重なった欄だけ前の版を持ち続ける(call):
    def case(edit, newer, saved=None, held=None, version=1):
        loaded = {**OLD, **newer}
        return [{"form": {**loaded, **edit}, "saved": saved or OLD, "loaded": loaded, "held": held or {}, "version": version}]

    mine = {"phone": "9"}
    got = call("DraftVersion.hold", case(mine, {"phone": "7"}), case(mine, {}), case(mine, {"address": "b"}), case(mine, {"phone": "9"}),
               case({"roles": ["X"]}, {"roles": ["Y", "X"]}), case(mine, {"phone": "7"}, {**OLD, "phone": "7"}, {"phone": 1}, 2))
    assert got == [{"phone": 1}, {}, {}, {}, {}, {"phone": 1}]


def test_UT_1718_重なった欄を保存するときだけ前の版を送る(call):
    def case(phone, held, keys):
        return [{"form": {**OLD, "phone": phone}, "saved": OLD, "held": held, "version": 2, "keys": keys}]

    got = call("DraftVersion.versionOf", case("9", {"phone": 1}, ["address", "phone"]), case("9", {"phone": 1}, ["address"]),
               case("1", {"phone": 1}, ["phone"]), case("9", {}, ["phone"]), case("9", {"phone": None}, ["phone"]))
    assert got == [1, 2, 2, 2, None]
