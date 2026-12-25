"""party の組の細部: コード一覧(API-062)と、医療機関検索の範囲・有効期限・並び。

確定した単体テストが触れない所だけを確かめる。前提の行は tests/unit/master/party の補助を使う。
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

ACCESS = pathlib.Path(__file__).resolve().parents[2] / "access"
PARTY = pathlib.Path(__file__).resolve().parents[2] / "master" / "party"
sys.path.insert(0, str(ACCESS))
sys.path.insert(0, str(PARTY))

import master_party_support as s  # noqa: E402

_spec = importlib.util.spec_from_file_location("access_unit_fixtures_for_party_internal", ACCESS / "conftest.py")
_unit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unit)
access_db_name = _unit.access_db_name
db = _unit.db
env = _unit.env


@pytest.fixture
def party(env):
    return s.Party(env)


def _codes(api, kind):
    return s.assert_status(api.get(f"/api/internal/codes/{kind}"))["items"]


def test_コード一覧は種類ごとに返し知らない種類は404(party):
    api = party.api("SALES_ADMIN")
    for kind in ("sales-offices", "distribution-centers", "device-classes", "license-types", "tax-categories",
                 "employees"):
        for item in _codes(api, kind):
            assert item["code"] and item["name"], kind
    assert [c["code"] for c in _codes(api, "distribution-centers")] == ["C01", "C02"]
    assert api.get("/api/internal/codes/unknown").status_code == 404


def test_税区分は今日有効な版を1件だけ返す(party):
    party.db.execute("DELETE FROM tax_type")
    for valid_from, valid_to, rate in (("2019-10-01", "2027-03-31", 10), ("2027-04-01", "9999-12-31", 12)):
        party.db.insert("tax_type", tax_code="T1", valid_from=s.day(valid_from), valid_to=s.day(valid_to),
                        tax_name="架空税", tax_rate=rate)
    items = _codes(party.api("SALES_ADMIN"), "tax-categories")
    assert [(c["code"], c["tax_rate"], c["valid_from"]) for c in items] == [("T1", 12.0, "2027-04-01")]


def test_有効期限の範囲は許可種別ごとの一番遅い期限で比べる(party):
    s.add_license(party.db, valid_from="2021-04-01", valid_to="2027-04-30")
    s.add_license(party.db, valid_from="2027-04-01", valid_to="2033-03-31")
    api = party.api("SALES_ADMIN")
    old = s.assert_status(api.get(s.INST, params={"license_valid_to_to": "2027-06-04"}))
    assert old["items"] == []
    new = s.assert_status(api.get(s.INST, params={"license_valid_to_from": "2033-01-01"}))
    assert [(i["institution_code"], i["nearest_license_valid_to"]) for i in new["items"]] == [
        ("H000000001", "2033-03-31")]


def test_営業は担当の外の照会が404で種別はカンマ区切り(party):
    api = party.api("SALES")
    assert api.get(f"{s.INST}/H000000002").status_code == 404
    admin = party.api("SALES_ADMIN")
    body = s.assert_status(admin.get(s.INST, params={"institution_type": "病院,診療所", "sort": "-institution_code"}))
    codes = [i["institution_code"] for i in body["items"]]
    assert codes == sorted(codes, reverse=True) and len(codes) == body["total"] > 1
