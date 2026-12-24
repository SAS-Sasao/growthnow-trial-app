"""price: 契約単価の承認の期間と排他・担当営業所（FN-036）。"""
from __future__ import annotations

import pytest

from master_price_support import P1
from support import assert_error, assert_ok

OVERLAP = "同じ期間に始まる単価がもうあります"
DENIED = "この操作をする権限がありません"
FROM = "2027-10-01"


@pytest.fixture
def base(price):
    price.product()
    price.person("営業事務")
    return price


def approved(price, valid_from, valid_to="9999-12-31"):
    price.contract(valid_from, "1200.00", valid_to, status="承認")


def test_UT_1428_後に始まる承認した版があると承認できない(base):
    base.contract("2027-04-01", "1100.00")
    approved(base, FROM)
    before = base.contract_row(FROM)
    assert_error(base.approve("2027-04-01", 1), 422, "PRICE_PERIOD_OVERLAP", OVERLAP)
    assert base.contract_row("2027-04-01")["approval_status"] == "入力"
    assert base.contract_row(FROM) == before


def test_UT_1429_版の違いは状態より先に返す(base):
    base.contract(FROM, "1100.00", status="差し戻し", version=2, reject_reason="架空の理由")
    assert_error(base.approve(FROM, 1), 409, "VERSION_CONFLICT")


def test_UT_1454_終わった版は変えず続く版だけ閉じる(base):
    approved(base, "2026-04-01", "2026-09-30")
    approved(base, "2027-04-01")
    base.contract(FROM, "1100.00")
    assert_ok(base.approve(FROM, 1))
    assert base.contract_row(FROM)["approval_status"] == "承認"
    assert base.ends() == {"2026-04-01": "2026-09-30", "2027-04-01": "2027-09-30", FROM: "9999-12-31"}


def test_UT_1455_終わる版の続きが無ければ間は標準単価になる(base):
    base.standard("2027-04-01", "1500.00")
    approved(base, "2027-04-01", "2027-09-30")
    base.contract("2028-04-01", "1100.00")
    assert_ok(base.approve("2028-04-01", 1))
    assert base.ends() == {"2027-04-01": "2027-09-30", "2028-04-01": "9999-12-31"}
    for day in ("2027-10-01", "2028-03-31"):
        assert base.unit_price(day)[1] == "標準単価", day


def test_UT_1456_版が3つあっても開始日にかかる版だけ閉じる(base):
    approved(base, "2025-04-01", "2026-03-31")
    approved(base, "2026-04-01", "2027-03-31")
    approved(base, "2027-04-01")
    base.contract(FROM, "1100.00")
    assert_ok(base.approve(FROM, 1))
    assert base.ends() == {"2025-04-01": "2026-03-31", "2026-04-01": "2027-03-31",
                           "2027-04-01": "2027-09-30", FROM: "9999-12-31"}


def test_UT_1457_商品の行を5秒待って取れなければ承認しない(base):
    approved(base, "2027-04-01")
    base.contract(FROM, "1100.00")
    base.api("所長")
    base.lock_product(P1)
    assert_error(base.approve(FROM, 1), 503, "LOCK_TIMEOUT", "混み合っています。もう一度操作してください")
    row = base.contract_row(FROM)
    assert (row["approval_status"], row["version"]) == ("入力", 1)
    assert base.contract_row("2027-04-01")["valid_to"].isoformat() == "9999-12-31"


def test_UT_1458_別の営業所の所長は承認できない(base):
    base.contract(FROM, "1100.00")
    assert_error(base.approve(FROM, 1, who="所長S02"), 403, "FORBIDDEN", DENIED)
    row = base.contract_row(FROM)
    assert (row["approval_status"], row["version"]) == ("入力", 1)


def test_UT_1459_別の営業所の所長は差し戻せない(base):
    base.contract(FROM, "1100.00")
    assert_error(base.reject(FROM, 1, who="所長S02"), 403, "FORBIDDEN")
    row = base.contract_row(FROM)
    assert (row["approval_status"], row["reject_reason"], row["version"]) == ("入力", None, 1)
