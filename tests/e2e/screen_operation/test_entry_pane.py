"""登録の欄と見るだけの欄（順 4。営業日カレンダー登録の行と「見るだけの欄が開いているとき…」は順 6）。"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import (IT, URLS, button, chosen_values, entry, field, find, press, psql, q, route, rows, select_row,
                                      window, windows)

FEATURE = "sales/screen_operation.feature"


def bind(name):
    return lambda fn: pytest.mark.e2e(scenario(FEATURE, name)(fn))


@bind("入力が残っているときに、ほかの物を出そうとすると、捨ててよいかを聞く")
def test_ほかの物を出すとき():
    pass


@bind("捨てると答えると、選んだ物を出す")
def test_捨てて選んだ物を出す():
    pass


@bind("F2 で登録の欄を空にする")
def test_F2で空にする():
    pass


@bind("窓が開いている間は、下の帯のキーを受けない")
def test_窓の間はキーを受けない():
    pass


@bind("先に更新されたときの窓を閉じると、読み直すボタンへ移る")
def test_読み直すボタンへ():
    pass


@bind("読み直すと、最新の中身に替わる")
def test_読み直す():
    pass


@bind("見るだけの欄が開いているときの Esc は、欄だけを閉じる")
def test_見るだけの欄のEsc():
    pass


# ---------------------------------------------------------------- ほかの物を出す
def _two(users_screen, person):
    """社員 E3 と社員 E4 が一覧に並び、E3 を選んで氏名を直したところ。"""
    person("社員 E3")
    person("社員 E4")
    page = users_screen()
    find(page, "社員 E")
    select_row(page, "社員 E3")
    field(entry(page), "氏名").fill("社員 E3 直し")
    return page


@given("情報システム部が利用者・権限管理の画面で「社員 E3」の氏名を直している")
def _editing(users_screen, person):
    _two(users_screen, person)


@given("情報システム部が営業日カレンダー登録の画面で1 日分を直し、まだ保存していない")
def _calendar(sign_in):
    page = sign_in(IT, "SC-35")
    page.get_by_role("table").first.get_by_role("checkbox").nth(3).click()


@when("情報システム部が一覧のほかの利用者を選ぶ")
def _other(work):
    rows(work.page).filter(has_text="社員 E4").first.click()


@then(parsers.parse("登録の欄に「{name}」が出る"))
def _shown(work, name):
    expect(windows(work.page)).to_have_count(0)
    expect(field(entry(work.page), "氏名")).to_have_value(name)


@given("情報システム部が「社員 E3」の氏名を直したまま「社員 E4」を選ぼうとして、確認の窓が出ている")
def _asked(users_screen, person, work):
    _two(users_screen, person)
    _other(work)
    expect(window(work.page, "確認")).to_be_visible()


@then("「社員 E3」の氏名は変わっていない")
def _not_changed(work):
    user = work.people["社員 E3"].user_id
    assert psql(f"SELECT employee_name FROM employee JOIN app_user USING (employee_no) WHERE user_id = {q(user)}") == "社員 E3"


@given("情報システム部が利用者・権限管理の画面で「社員 E3」を選び、何も直していない")
def _selected(chosen):
    chosen()


@then("登録の欄の氏名が空になる")
def _emptied(work):
    expect(windows(work.page)).to_have_count(0)
    expect(field(entry(work.page), "氏名")).to_have_value("")


@then("登録の欄の最初の欄が選ばれている")
def _first_field(work):
    expect(entry(work.page).locator("input:visible, select:visible").first).to_be_focused()


@given("情報システム部の画面に、利用者を止める確認の窓が出ている")
def _asking(chosen, work):
    page, _ = chosen()
    button(page, "利用者を止める").click()
    expect(window(page, "確認")).to_be_visible()
    work.before = chosen_values(page)


@then("登録の欄の中身は変わらない")
def _values_kept(work):
    assert chosen_values(work.page) == work.before


# ---------------------------------------------------------------- 読み直す
def reload_button(page):
    return button(entry(page), "読み直す")


@given("情報システム部の画面に、ほかの人が先に更新したエラーの窓が出ている")
def _conflict(chosen, work, new_api):
    from e2e_screen_operation_kit import _changed_by_other

    _changed_by_other(chosen, work, new_api)
    button(work.page, "利用者を変更").click()
    expect(window(work.page, "エラー")).to_be_visible()


@then("登録の欄の見出しの右の「読み直す」のボタンが選ばれている")
def _reload_focused(work):
    target = reload_button(work.page)
    expect(target).to_be_focused()
    head, box = entry(work.page).get_by_role("heading").first.bounding_box(), target.bounding_box()
    assert box["x"] >= head["x"] and abs((box["y"] + box["height"] / 2) - (head["y"] + head["height"] / 2)) < 14, (head, box)


@then("読み直すと入れた値が消えることが、ボタンのそばに出ている")
def _reload_note(work):
    expect(entry(work.page).get_by_text("読み直すと、入れた値は消えます")).to_be_visible()


@given("情報システム部の登録の欄に「読み直す」のボタンが出ている")
def _reload_shown(chosen, work, new_api):
    _conflict(chosen, work, new_api)
    press(work.page, "Esc")
    expect(reload_button(work.page)).to_be_visible()


@when("情報システム部が「読み直す」を選ぶ")
def _reload(work):
    reload_button(work.page).click()


@then("登録の欄は、ほかの人が更新した後の中身になる")
def _latest(work):
    area, user = entry(work.page), work.people["社員 E3"]
    expect(field(area, "氏名")).to_have_value("社員 E3")
    expect(field(area, "メールアドレス")).to_have_value(f"other-{user.email}")


@then("「読み直す」のボタンは出ていない")
def _no_reload(work):
    expect(button(work.page, "読み直す")).to_have_count(0)


# ---------------------------------------------------------------- 見るだけの欄
def view_pane(page):
    return page.get_by_role("region", name=re.compile(r"操作記録$"))


@given("情報システム部が操作記録照会の画面で操作の記録を選び、見るだけの欄が出ている")
def _viewing(sign_in, work):
    page = sign_in(IT, "SC-23")
    row = page.get_by_role("table").locator("tbody tr").nth(1)
    row.click()
    expect(view_pane(page)).to_be_visible()
    work.before = row.inner_text()


@then("見るだけの欄が閉じる")
def _view_closed(work):
    expect(view_pane(work.page)).to_have_count(0)


@then("操作記録照会の画面のままで、選んでいた行が選ばれている")
def _row_again(work):
    expect(work.page).to_have_url(URLS["internal"] + route("SC-23"))
    row = work.page.locator("tbody tr:focus")
    expect(row).to_have_count(1)
    assert row.inner_text() == work.before
