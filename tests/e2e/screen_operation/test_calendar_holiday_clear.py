"""営業日カレンダー登録で祝日名を消したときの、その日の営業日（SC-35。DC-250）。保存はしない。"""
from __future__ import annotations

import re
import types

from playwright.sync_api import expect
from pytest_bdd import given, then, when

from e2e_screen_operation_kit import bottom_bar
from test_tab_input_kept import Calendar, bind, enter, first_day, panel


@bind("祝日名を消すと、祝日名を入れて休みになった日は営業日に戻る")
def test_祝日名で休みになった日は戻る():
    pass


@bind("自分で休みにした日は、祝日名を消しても休みのまま残る")
def test_自分で休みにした日は残る():
    pass


def first_business(sign_in):
    case = Calendar()
    page, _ = enter(sign_in, "情報システム部", case.path, case.install)
    box = first_day(page, "営業日カレンダー", "営業日")
    day = box.get_attribute("aria-label").split()[0]
    return types.SimpleNamespace(page=page, box=box, name=panel(page, "営業日カレンダー").get_by_label(f"{day} の祝日名", exact=True))


@given("情報システム部が営業日カレンダー登録で、営業日に祝日名を入れて休みにしている", target_fixture="day")
def _named(sign_in):
    day = first_business(sign_in)
    day.name.fill("架空の休み")
    expect(day.box).not_to_be_checked()
    return day


@given("情報システム部が営業日カレンダー登録で、営業日を休みにしてから祝日名を入れている", target_fixture="day")
def _off_then_named(sign_in):
    day = first_business(sign_in)
    day.box.uncheck()
    day.name.fill("架空の休み")
    return day


@when("情報システム部がその日の祝日名を消す")
def _clear(day):
    day.name.fill("架")
    day.name.fill("")


@then("その日は営業日に戻り、変えた日に数えない")
def _back(day):
    expect(day.box).to_be_checked()
    expect(bottom_bar(day.page).get_by_text(re.compile(r"変えた日 \d"))).to_have_count(0)


@then("その日は休みのまま、変えた日に数えている")
def _still_off(day):
    expect(day.box).not_to_be_checked()
    expect(bottom_bar(day.page).get_by_text("変えた日 1 日（1 月）", exact=True)).to_be_visible()
