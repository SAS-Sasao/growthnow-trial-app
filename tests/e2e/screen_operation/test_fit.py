"""「画面に収まること」（順 4〜6）。字と押す所の大きさは test_sizes.py。

収まりの 3 つの例は、画面を直す順に行ごとに緑になる（SC-22 は順 4、メニューとパスワード変更は順 5、ほかは順 6）。
"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import (CONTACT, LOGINS, SCREENS, URLS, bottom_bar, button, entry, field, find, in_window,
                                      nothing_covered, psql, q, route, rows, scalar, search_area, window)

FEATURE = "sales/screen_operation.feature"
NAMES = "|".join(re.escape(name) for name in SCREENS)
ROLES = "|".join(re.escape(name) for name in LOGINS)


def bind(name):
    return lambda fn: pytest.mark.e2e(scenario(FEATURE, name)(fn))


@bind("社内の画面は、縦にも横にも送らずに使える")
def test_1366で収まる():
    pass


@bind("幅が 1278px の端末でも、社内の画面を横に送らずに使える")
def test_1278で収まる():
    pass


@bind("タブを開いた後も行を選んだ後も、社内の画面を送らずに使える")
def test_タブと行を選んだ後も収まる():
    pass


@bind("社内向けのログインの前の画面も、縦にも横にも送らずに使える")
def test_ログインの前も収まる():
    pass


@bind("入力の欄が一番多いときも、登録の欄を送らずに使える")
def test_欄が一番多いとき():
    pass


@bind("誤りの文で登録の欄の高さを超えても、最初の誤りの欄が見える")
def test_誤りの文で高さを超えたとき():
    pass


@bind("一覧は、画面に入る件数だけを 1 ページに出す")
def test_一覧の件数():
    pass


@bind("ほかの条件を開いても、画面の全体は送れない")
def test_ほかの条件を開く():
    pass


@bind("閉じているほかの条件に値があることが分かる")
def test_ほかの条件の数():
    pass


# ---------------------------------------------------------------- 画面を開く
@when(parsers.re(rf"(?P<role>{ROLES})が(?P<screen>{NAMES})を開く"))
def _open(sign_in, role, screen):
    page = sign_in(LOGINS[role], SCREENS[screen])
    expect(page.get_by_role("heading", level=1)).to_have_text(screen)
    page.wait_for_load_state("networkidle")


@when(parsers.re(r"社員が社内向けの(?P<screen>ログイン|パスワードの再設定)を開く"))
def _before_login(new_page, work, screen):
    work.page = new_page(viewport=work.size)
    work.page.goto(URLS["internal"] + route(SCREENS[screen]))
    expect(field(work.page, "ログイン ID")).to_be_visible()


TARGETS = {
    "医療機関": "/sc-06?code=LOCAL001",
    "商品": "/sc-07?code=LOCALP0001",
    "契約単価": "/sc-08?institution=LOCAL001&product=LOCALP0001&from=2026-04-01",
    "利用者": "/users",
    "操作の記録": "/operation-logs",
}


@when(parsers.re(rf"(?P<role>{ROLES})が、登録してある(?P<target>[^、]+)を(?P<screen>{NAMES})で開き、(?P<action>.+)"))
def _open_and(sign_in, role, target, screen, action):
    page = sign_in(LOGINS[role], SCREENS[screen])
    page.goto(URLS["internal"] + TARGETS[target])
    page.wait_for_load_state("networkidle")
    if tab := re.fullmatch(r"「(.+)」のタブを開く", action):
        page.get_by_role("tab", name=re.compile("^" + re.escape(tab[1]))).click()
        expect(page.get_by_role("tab", name=re.compile("^" + re.escape(tab[1])))).to_have_attribute("aria-selected", "true")
    else:
        if "医療機関担当者" in action:
            find(page, psql("SELECT contact_name FROM institution_contact JOIN app_user USING (contact_id) "
                            f"WHERE login_id = {q(CONTACT)}"))
        first = page.get_by_role("region", name="一覧", exact=True).locator("tbody tr").first
        first.click()
        expect(first).to_have_attribute("aria-selected", "true")
    page.wait_for_load_state("networkidle")


@then("上の帯と下の帯が見えている")
def _bars(work):
    in_window(work.page, work.page.get_by_role("banner"))
    in_window(work.page, bottom_bar(work.page))


@then("入力の欄と操作のボタンは、表の中・閉じているほかの条件・開いていないタブの中を除き、どれも隠れずに見えている")
@then("入力の欄とボタンは、どれも隠れずに見えている")
def _all_seen(work):
    nothing_covered(work.page)


# ---------------------------------------------------------------- 登録の欄
@given("情報システム部が利用者・権限管理の画面で、社員の利用者を選んでいる")
def _staff_chosen(chosen):
    chosen()


@when("情報システム部が在籍状態を退職にする")
def _retire(work):
    field(entry(work.page), "在籍状態").select_option("退職")


@then("登録の欄に退職日の欄が出る")
def _retired_on(work):
    expect(field(entry(work.page), "退職日")).to_be_visible()


@then("登録の欄の中は送れない")
def _entry_not_scrollable(work):
    over = entry(work.page).evaluate("""e => [e, ...e.querySelectorAll('*')].filter(x => !x.closest('table')
        && /auto|scroll/.test(getComputedStyle(x).overflowY) && x.scrollHeight > x.clientHeight + 1).map(x => [x.scrollHeight, x.clientHeight])""")
    assert over == [], over


@then("登録の欄の最初の欄から最後の欄まで隠れずに見えている")
def _entry_seen(work):
    fields = entry(work.page).locator("input:visible, select:visible, textarea:visible")
    expect(fields.first).to_be_visible()
    nothing_covered(work.page)


@given("情報システム部が利用者・権限管理の画面で、何も入れずに利用者を登録し、エラーの窓が出ている")
def _nothing_filled(users_screen):
    page = users_screen()
    button(page, "利用者を登録").click()
    expect(window(page, "エラー")).to_be_visible()


@then("登録の欄で最初の誤りの欄が選ばれ、隠れずに見えている")
def _first_wrong(work):
    target = field(entry(work.page), "ログイン ID")
    expect(target).to_be_focused()
    in_window(work.page, target)


# ---------------------------------------------------------------- 一覧の件数とほかの条件
@given("利用中の利用者が 40 人いる")
def _forty(make_user):
    for no in range(40 - scalar("SELECT count(*) FROM app_user WHERE user_status = '利用中'")):
        make_user(["SALES"], ready=False, name=f"架空 件数 {no + 1}")


@when("情報システム部が利用者・権限管理の画面を開く")
@given("情報システム部が利用者・権限管理の画面を開いている")
def _users(users_screen):
    users_screen()


@then(parsers.re(r"一覧に ?(?P<count>\d+) ?件が出る"))
def _count(work, count):
    expect(rows(work.page)).to_have_count(int(count))


@then("最後の行まで隠れずに見えている")
def _last_row(work):
    in_window(work.page, rows(work.page).last)


def more(page):
    return search_area(page).get_by_role("button", name=re.compile("^ほかの条件"))


@when("情報システム部がほかの条件を開く")
@when("情報システム部がほかの条件を閉じる")
def _toggle(work):
    more(work.page).click()


@then("所属の医療機関・所属営業所・最終ログイン日時の条件が出る")
def _more_fields(work):
    expect(more(work.page)).to_have_attribute("aria-expanded", "true")
    area = search_area(work.page)
    expect(field(area, "所属の医療機関")).to_be_visible()
    expect(field(area, "所属営業所")).to_be_visible()
    expect(area.get_by_role("group", name="最終ログイン日時")).to_be_visible()


@given("情報システム部が利用者・権限管理の画面で、ほかの条件の所属営業所を選んでいる")
def _hidden_value(users_screen):
    page = users_screen()
    more(page).click()
    field(search_area(page), "所属営業所").select_option("L001")


@then(parsers.parse("ほかの条件に、入っている条件の数「{count}」が出る"))
def _hidden_count(work, count):
    expect(more(work.page)).to_have_attribute("aria-expanded", "false")
    expect(more(work.page)).to_have_text(re.compile(rf"^ほかの条件\s*{count}$"))
