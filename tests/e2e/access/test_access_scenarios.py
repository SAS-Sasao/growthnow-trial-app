"""specs/features/sales/access.feature の @e2e のシナリオ。"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_access_kit import (MESSAGES, NEW_PASSWORD, URLS, button, control, field, fill_login, menu_link, open_screen,
                            reset_link, route, sample_user, screen_message, sees, session_count, ui_login, mails_to)

FEATURE = "sales/access.feature"


@scenario(FEATURE, "確認コードを入れないと医療機関向けのメニューは開かない")
def test_確認コードが無いとメニューは開かない():
    pass


@scenario(FEATURE, "社内の利用者は社内の認証の仕組みでログインする")
def test_社内の利用者のログイン():
    pass


@scenario(FEATURE, "医療機関担当者はパスワードを忘れたらメールで再設定する")
def test_パスワードの再設定():
    pass


@scenario(FEATURE, "行き止まりにせず、何が起きたかと次にすることを出す")
def test_エラー案内():
    pass


@scenario(FEATURE, "ヘルプ・問合せ窓口の画面で、使える画面の使い方と窓口の連絡先と受付の時間を見る")
def test_ヘルプ():
    pass


@pytest.fixture
def seen():
    return {}


@given("手元の代わりの認証の部品を使っていて、「病院 A」の医療機関担当者のアカウントがある")
def _contact_account(seen, make_user):
    seen["user"] = make_user(["HOSPITAL_ORDER"])


@when("医療機関担当者がログイン ID だけを入れ、確認コードを入れずにログインする")
def _login_without_code(page, seen):
    fill_login(page, seen["user"].login_id, None, "portal")


@then("医療機関向けのメニューは開かない")
def _menu_closed(page, seen):
    expect(field(page, "パスワード")).to_have_attribute("aria-invalid", "true")
    assert page.url.startswith(URLS["portal"] + route("SC-11"))
    assert session_count(seen["user"].user_id) == 0
    page.goto(URLS["portal"] + route("SC-15"))
    expect(page).to_have_url(re.compile(r"/login"))


@given("営業事務の利用者が社内の認証の仕組みに登録されている")
def _clerk_registered(seen):
    seen["user"] = sample_user("local-staff02@example.com")


@when("営業事務が社内の認証の仕組みでログインする")
def _clerk_login(page, seen):
    ui_login(page, seen["user"], "internal")


@then("社内のメニューが開き、営業事務の役割で使える画面だけが出る")
def _clerk_menu(page):
    expect(page).to_have_url(URLS["internal"] + route("SC-14"))
    expect(menu_link(page, "受注登録")).to_be_visible()
    for name in ("保留受注承認", "利用者・権限管理", "操作記録照会"):
        expect(menu_link(page, name)).to_have_count(0)


@given("「病院 A」の医療機関担当者のアカウントにメールアドレスが登録してある")
def _contact_with_mail(seen, make_user):
    seen["user"] = make_user(["HOSPITAL_ORDER"])
    seen["mails"] = len(mails_to(seen["user"].email))


@when("医療機関担当者がログインの画面の「パスワードを忘れた方」からログイン ID を入れて再設定を申し込む")
def _apply_reset(page, seen):
    open_screen(page, "SC-11", "portal")
    control(page, "パスワードを忘れた方").click()
    # ログインの画面にも同じ名前の欄があるので、再設定の画面に替わってから入れる
    expect(page.get_by_role("heading", level=1)).to_have_text("パスワード再設定")
    field(page, "ログイン ID").fill(seen["user"].login_id)
    button(page, "再設定を申し込む").click()
    expect(page.get_by_text(screen_message("SC-31", "MSG-01"))).to_be_visible()


@then("登録したメールアドレスへ、30 分以内に 1 回だけ使えるリンクの案内が届く")
def _link_works_once(page, seen):
    user = seen["user"]
    sent = mails_to(user.email)
    assert len(sent) == seen["mails"] + 1
    assert re.search(r"30\s*分", sent[-1]), sent[-1]
    link = reset_link(user.email)
    for number, message in enumerate(("MSG-02", "MSG-03")):
        page.goto(link)
        value = (NEW_PASSWORD, "umi-kawa-2028")[number]
        field(page, "新しいパスワード").fill(value)
        field(page, "新しいパスワード（確認用）").fill(value)
        button(page, "パスワードを設定").click()
        expect(page.get_by_text(screen_message("SC-31", message))).to_be_visible()


@given("営業事務がログインしている")
def _clerk_logged_in(page):
    ui_login(page, sample_user("local-staff02@example.com"), "internal")


@when("使う権限の無い画面を開く")
def _open_forbidden(page):
    open_screen(page, "SC-22")


@when("無い受注番号の画面を開く")
def _open_missing_order(page):
    # 受注照会（SC-17）は後の feature。この周は後の feature の画面が「見つかりません」になる
    page.goto(URLS["internal"] + route("SC-17") + "?order_no=J99999999999")


@when("画面を開くときに想定外の失敗が起きる")
def _unexpected_failure(page):
    page.route("**/api/internal/me", lambda r: r.fulfill(
        status=500, content_type="application/problem+json",
        body='{"code": "INTERNAL_ERROR", "message": "' + MESSAGES["INTERNAL_ERROR"] + '"}'))
    open_screen(page, "SC-14")


@then(parsers.re(r"エラー案内の画面に「(?P<text>[^」]+)」と出る"))
def _error_guide(page, text):
    ok, actual = sees(page, text.rstrip("。"))
    assert ok, actual
    expect(page.locator("h1")).to_have_text("エラー案内")


@then("メニューに戻る操作と、問合せの窓口の案内が出る")
def _back_and_contact(page):
    expect(control(page.get_by_role("banner"), "メニューに戻る")).to_be_visible()
    expect(page.locator("main")).to_contain_text("問合せ")


@when("営業事務がメニューからヘルプ・問合せ窓口の画面を開く")
def _open_help(page):
    menu_link(page, "ヘルプ・問合せ窓口").click()
    expect(page).to_have_url(URLS["internal"] + route("SC-34"))


@then("営業事務の役割で使える画面の使い方だけを選べる")
def _only_own_screens(page):
    listed = field(page, "画面の一覧")
    expect(listed).to_be_visible()
    options = [t.strip() for t in listed.locator("option").all_inner_texts()]
    assert any(o.startswith("受注登録") for o in options), options
    assert not {"利用者・権限管理", "操作記録照会", "保留受注承認"} & set(options), options


@then(parsers.re(r"窓口の電話番号・メールアドレスと、受付の時間「(?P<hours>[^」]+)」が出る"))
def _contact_shown(page, hours):
    main = page.locator("main")
    expect(main).to_contain_text(hours)
    text = main.inner_text()
    assert re.search(r"\d{2,4}-\d{3,4}-\d{4}", text), text
    assert re.search(r"[\w.+-]+@[\w.-]+", text), text
