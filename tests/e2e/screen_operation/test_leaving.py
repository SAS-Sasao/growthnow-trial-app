"""戻る動きのうち、ほかの試験で見ていない物（Esc での確認・マスタの登録から一覧へ・ログインに戻る）。

案内の文と電話番号は回答待ちで変わり得るので、期待に入れない。窓が出る・戻る・セッションが無いことだけを見る。
"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import (LOGINS, PC, SCREENS, URLS, base, button, control, entry, field, press, psql, q, route, window,
                                      windows)

FEATURE = "sales/screen_operation.feature"
# 手元の見本の 1 件（保存はしない）: 画面 → 開く条件・表・コードの列・名前の列・名前の欄
MASTERS = {
    "医療機関マスタ登録": ("code=LOCAL001", "medical_institution", "institution_code", "institution_name", "医療機関名"),
    "商品マスタ登録": ("code=LOCALP0001", "product", "product_code", "product_name", "商品名"),
}
OPENED = {"請求先マスタ登録": "code=LOCALB01", "契約単価登録": "institution=LOCAL001&product=LOCALP0002&from=2027-01-01"}
SHOWN = {"請求先マスタ登録": "架空の請求先", "契約単価登録": "2027/1/1"}


@pytest.mark.e2e
@scenario(FEATURE, "入力が残っているときに Esc を押しても、捨ててよいかを聞く")
def test_Escでも捨ててよいかを聞く():
    pass


@pytest.mark.e2e
@scenario(FEATURE, "マスタの登録を捨てて戻ると、マスタ一覧に戻り、中身は変わらない")
def test_捨てて一覧に戻る():
    pass


@pytest.mark.e2e
@scenario(FEATURE, "何も直さずに一覧へ戻るときは、捨ててよいかを聞かない")
def test_直していなければ聞かない():
    pass


@pytest.mark.e2e
@scenario(FEATURE, "仮のパスワードを変えずにログインに戻ると、次のログインもパスワード変更から始まる")
def test_仮のパスワードのままログインに戻る():
    pass


@pytest.mark.e2e
@scenario(FEATURE, "ログインせずに無い画面を開いても、ログインに戻れる")
def test_無い画面からログインに戻る():
    pass


@given("情報システム部が利用者・権限管理の画面で氏名を入れている")
def _typed(users_screen):
    field(entry(users_screen()), "氏名").fill("架空 途中")


# ---------------------------------------------------------------- マスタの登録から一覧へ
def stored(work):
    _, table, key, name, _ = MASTERS[work.screen]
    code = MASTERS[work.screen][0].split("=")[1]
    return psql(f"SELECT {name}, version FROM {table} WHERE {key} = {q(code)}")


def open_one(sign_in, work, who, screen, query):
    page = sign_in(LOGINS[who], SCREENS[screen])
    page.goto(f"{URLS['internal']}{route(SCREENS[screen])}?{query}")
    work.screen = screen
    return page


@given(parsers.re(r"(?P<who>営業事務|本社の商品部)が(?P<screen>\S+)の画面で、登録済みの 1 件の名前を直している"))
def _renaming(sign_in, work, who, screen):
    page = open_one(sign_in, work, who, screen, MASTERS[screen][0])
    work.before = stored(work)
    name = field(page.get_by_role("main"), MASTERS[screen][4])
    expect(name).to_have_value(work.before.rsplit("|", 1)[0])
    name.fill("架空の名前 直しかけ")


@when(parsers.re(r"(?P<who>営業事務|本社の商品部)が Esc を押し、確認の窓で「はい（捨てて戻る）」を選ぶ"))
def _discard(work, who):
    press(work.page, "Esc")
    expect(window(work.page, "確認")).to_be_visible()
    button(window(work.page, "確認"), "はい（捨てて戻る）").click()


@then("マスタ一覧の画面に戻る")
def _list_screen(work):
    expect(work.page).to_have_url(re.compile(re.escape(URLS["internal"] + route("SC-21")) + r"(\?.*)?$"))
    expect(work.page.get_by_role("heading", level=1)).to_have_text("マスタ一覧")


@then("その 1 件の名前と版は変わっていない")
def _same_record(work):
    work.page.wait_for_load_state("networkidle")
    assert work.before and stored(work) == work.before


@given(parsers.re(r"(?P<who>経理|営業事務)が(?P<screen>\S+)の画面で登録済みの 1 件を開き、何も直していない"))
def _untouched(sign_in, work, who, screen):
    page = open_one(sign_in, work, who, screen, OPENED[screen])
    main = page.get_by_role("main")
    if screen == "請求先マスタ登録":
        expect(field(main, "請求先名")).to_have_value(re.compile(SHOWN[screen]))
    else:
        expect(main.get_by_role("region", name="契約単価").first).to_contain_text(SHOWN[screen])
    page.wait_for_load_state("networkidle")


@when(parsers.re(r"(?P<who>経理|営業事務)が一覧へ戻る"))
def _back(work, who):
    button(work.page, "一覧へ戻る").click()


@then("確認の窓は出ない")
def _no_window(work):
    work.page.wait_for_timeout(300)
    expect(windows(work.page)).to_have_count(0)


# ---------------------------------------------------------------- ログインに戻る
@given("医療機関担当者が仮のパスワードでログインし、パスワード変更の画面が出ている")
def _temporary(make_user, new_page, work):
    work.made = make_user(["HOSPITAL_ORDER"], ready=False, name="架空 仮")
    work.page = new_page(**PC)
    _login_again(work)
    assert base.session_count(work.made.user_id) == 1


def _login_again(work):
    """仮のパスワードでログインし、パスワード変更の画面に着いて、仮のパスワードの知らせの窓を閉じる。"""
    base.fill_login(work.page, work.made.login_id, work.made.password, "portal")
    expect(work.page).to_have_url(URLS["portal"] + route("SC-32"))
    expect(field(work.page, "今のパスワード")).to_be_attached()
    base.close_window(work.page)


@when(parsers.re(r"(?P<who>医療機関担当者|社員)がログインに戻る"))
def _to_login(work, who):
    control(work.page, "ログインに戻る").click()


@then("ログインの画面に移る")
def _login_screen(work):
    expect(work.page).to_have_url(re.compile(re.escape(route("SC-11")) + r"(\?.*)?$"))
    expect(field(work.page, "ログイン ID")).to_be_visible()


@then("その医療機関担当者のセッションは残っていない")
def _no_session(work):
    assert base.session_count(work.made.user_id) == 0


@then("同じ仮のパスワードでログインし直すと、パスワード変更の画面が出る")
def _again(work):
    _login_again(work)
    expect(work.page.get_by_role("heading", level=1)).to_have_text("パスワード変更")


@given("社員がログインせずに社内向けの無い画面を開き、エラー案内が出ている")
def _missing(new_page, work):
    work.page = new_page(**PC)
    work.page.goto(URLS["internal"] + "/mada-nai-gamen")
    expect(work.page.get_by_role("heading", level=1)).to_have_text("エラー案内")
