"""specs/features/sales/master.feature の「契約単価の承認も、状態より先に版の違いを返す」（@api @FN-036）。

シナリオは spec/v2 の改訂（2026-12-24）で足した。test_master_price_steps.py はその前に確定していて変えられないので、
このファイルで結び付ける。loop_check が読めるよう、@scenario をじかに書く。
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from pytest_bdd import given, scenario, then, when

from support import assert_error, assert_ok

FEATURE = "sales/master.feature"
Y = "P0000000000000000001"  # 管理品 Y
DAY = "2028-01-01"


@pytest.fixture
def ctx():
    return SimpleNamespace(response=None)


@scenario(FEATURE, "契約単価の承認も、状態より先に版の違いを返す")
def test_契約単価の承認も版の違いが先():
    pass


@given("営業所長が版 1 の承認待ちの契約単価を開いた後に、ほかの営業所長が承認して版 2 になった")
def approved_by_other_manager(price):
    if price.product_row(Y) is None:
        price.product(Y, name="管理品 Y")
    price.contract(DAY, "1200.00", "9999-12-31", status="入力", product=Y)
    opened = price.contract_row(DAY, product=Y)
    assert (opened["approval_status"], opened["version"]) == ("入力", 1)
    other = price.env.add_user("shocho03", ["BRANCH_MANAGER"], user_id="shocho03", office="S01")
    assert_ok(price.env.login(other).post(price.contract_path(DAY, product=Y) + "/approve", json={"version": 1}))
    row = price.contract_row(DAY, product=Y)
    assert (row["approval_status"], row["version"]) == ("承認", 2)


@when("営業所長が版 1 のままその契約単価を承認する")
def approve_with_old_version(price, ctx):
    ctx.response = price.approve(DAY, 1, product=Y)


@then("エラーのコードは「VERSION_CONFLICT」になる")
def version_conflict(price, ctx):
    assert_error(ctx.response, 409, "VERSION_CONFLICT")
    assert price.contract_row(DAY, product=Y)["version"] == 2
