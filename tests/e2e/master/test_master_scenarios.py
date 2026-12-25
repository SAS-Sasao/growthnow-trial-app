"""sales/master.feature の @e2e のシナリオを画面で通す。

土曜の稼働日のシナリオは「ならば」に受注が要るので結び付けない（受注は後の feature）。
"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, scenario, then, when

from master_e2e import (browser, choose, common_data, exclusive, field, fill, login, make_user, message, new_api,
                        new_page, open_path, playwright, press, psql, q, row, setup)

ISSUER_INPUT = {"発行元名": "架空卸", "郵便番号": "000-0000", "住所": "架空県架空市 1-1", "電話番号": "000-000-0000",
                "適格請求書登録番号": "T1234567890123", "振込先銀行名": "架空銀行", "振込先支店名": "架空支店",
                "口座番号": "1234567", "口座名義": "カクウオロシ"}


@pytest.fixture
def holiday_data():
    with exclusive("calendar"):
        common_data()
        psql("DELETE FROM business_calendar WHERE calendar_date BETWEEN '2029-01-01' AND '2029-12-31'")
        yield


@pytest.fixture
def issuer_data():
    with exclusive("issuer"):
        saved = psql("SELECT row_to_json(t) FROM invoice_issuer t")
        psql("DELETE FROM invoice_issuer")
        try:
            yield
        finally:
            psql("DELETE FROM invoice_issuer")
            if saved:
                psql(f"INSERT INTO invoice_issuer SELECT * FROM json_populate_record(NULL::invoice_issuer, {q(saved)})")


@scenario("sales/master.feature", "情報システム部が翌年の祝日を営業日カレンダーに登録する")
def test_holiday(holiday_data):
    pass


@scenario("sales/master.feature", "経理が請求書の発行元と振込先の口座を登録する")
def test_issuer(issuer_data):
    pass


@given("情報システム部がログインしている", target_fixture="screen")
def admin_login(setup, new_page):
    return login(new_page, setup.who("情シス1", "IT_ADMIN", "情シス 1"))


@when("情報システム部が 2028-12-15 に営業日カレンダー登録の画面で、2029-01-08 を祝日名「成人の日」の営業日でない日にして保存する")
def save_holiday(screen):
    open_path(screen, "/sc-35")
    expect(field(screen, "物流センター")).not_to_have_value("")
    fill(screen, "年", "2029")
    choose(screen, "物流センター", value="C01")
    press(screen, "暦を出す")
    screen.get_by_role("checkbox", name="2029/1/8 営業日", exact=True).uncheck()
    screen.get_by_label("2029/1/8 の祝日名", exact=True).fill("成人の日")
    press(screen, "営業日カレンダーを保存")
    shown, actual = message(screen, "暦を変更しました")
    assert shown, actual


@then("2029-01-08 は祝日名「成人の日」の営業日でない日になる")
def holiday_saved(screen):
    found = row("SELECT is_business_day, holiday_name FROM business_calendar WHERE calendar_date = '2029-01-08'")
    assert found == ["f", "成人の日"], found
    expect(screen.get_by_label("2029/1/8 の祝日名", exact=True)).to_have_value("成人の日")
    expect(screen.get_by_role("checkbox", name="2029/1/8 営業日", exact=True)).not_to_be_checked()


@given("経理がログインしている", target_fixture="screen")
def accountant_login(setup, new_page):
    return login(new_page, setup.who("経理1", "ACCOUNTING", "経理 1"))


@when("経理が請求書発行元設定の画面で発行元名・郵便番号・住所・電話番号・適格請求書登録番号と振込先の口座を入れ、支払期限月数 1 で保存する")
def save_issuer(screen):
    open_path(screen, "/sc-36")
    expect(field(screen, "発行元名")).to_be_visible()
    for label, value in ISSUER_INPUT.items():
        fill(screen, label, value)
    choose(screen, "預金種別", value="普通")
    fill(screen, "支払期限月数", "1")
    press(screen, "発行元設定を保存")
    shown, actual = message(screen, "発行元設定を変更しました")
    assert shown, actual


@then("保存した値が発行元設定に出る")
def issuer_shown(screen):
    screen.reload()
    for label, value in ISSUER_INPUT.items():
        expect(field(screen, label)).to_have_value(value)
    expect(field(screen, "支払期限月数")).to_have_value("1")
    expect(field(screen, "預金種別")).to_have_value("普通")
