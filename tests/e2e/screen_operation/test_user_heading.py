"""利用者・権限管理の登録の欄の見出しは「ログイン ID｜氏名」で、利用者 ID は画面のどこにも出さない（SC-22。DC-257）。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import button, entry, field, fill_new, window, windows
from test_tab_input_kept import enter, page_of
from test_user_windows import ACTIVE, USER_ID, open_user

LOGIN = "e9@example.invalid"
LONG = "kakuu-no-nagai-namae-no-tantousha-2027@tonari-machi.example.invalid"


def heading(page):
    return entry(page).get_by_role("heading", level=2)


def no_user_id(page):
    """文字だけでなく、吹き出し（title）と欄の値にも出ていない。"""
    shown = page.evaluate("""() => [document.body.innerText, ...[...document.querySelectorAll('[title], [aria-label], input')]
        .flatMap(e => [e.title, e.getAttribute('aria-label'), e.value])].join(' ')""")
    assert USER_ID not in shown


@pytest.mark.e2e
def test_選んだ利用者の見出しは_ログインIDと氏名である(sign_in):
    page = open_user(sign_in, ACTIVE)
    assert heading(page).locator("span").all_inner_texts() == [LOGIN, "架空 社員"]
    expect(entry(page)).to_have_accessible_name(f"{LOGIN} 架空 社員 利用者")
    no_user_id(page)


@pytest.mark.e2e
def test_医療機関担当者の見出しも_ログインIDと氏名である(sign_in):
    contact = {**ACTIVE, "user_type": "医療機関担当者", "employee": None, "employee_no": None, "contact_no": "P00000000001",
               "contact": {"contact_name": "架空 社員", "institution_code": "H0001", "institution_name": "架空の病院", "email": LOGIN,
                           "department_name": "", "invoice_recipient": False, "contact_status": "担当中"}}
    page = open_user(sign_in, contact)
    assert heading(page).locator("span").all_inner_texts() == [LOGIN, "架空 社員"]
    no_user_id(page)


@pytest.mark.e2e
def test_直しかけの値では見出しを替えない(sign_in):
    page = open_user(sign_in, ACTIVE)
    field(entry(page), "氏名").fill("架空 直しかけ")
    field(entry(page), "ログイン ID").fill("naoshi@example.invalid")
    assert heading(page).locator("span").all_inner_texts() == [LOGIN, "架空 社員"]


@pytest.mark.e2e
def test_新しく入れる間の見出しは今のまま(sign_in):
    page, _ = enter(sign_in, "情報システム部", "/users", lambda server: server.on("GET", r"/api/internal/users\?", page_of([])))
    assert heading(page).locator("span").all_inner_texts() == ["新規", "利用者"]


@pytest.mark.e2e
def test_登録の完了の窓と開いた欄に_利用者IDが出ない(sign_in):
    def install(server):
        server.on("GET", r"/api/internal/users\?", page_of([]))
        server.on("GET", rf"/api/internal/users/{USER_ID}$", (200, ACTIVE))
        server.on("POST", r"/api/internal/users$", (200, {"user_id": USER_ID, "version": 1}))

    page, _ = enter(sign_in, "情報システム部", "/users", install)
    made = fill_new(page, name="架空 社員")
    button(page, "利用者を登録").click()
    expect(window(page, "完了")).to_contain_text(f"架空 社員（{made.login_id}）")
    no_user_id(page)
    button(windows(page), "閉じる").click()
    assert heading(page).locator("span").all_inner_texts() == [LOGIN, "架空 社員"]


@pytest.mark.e2e
@pytest.mark.parametrize("width", [1366, 1278])
def test_長いログインIDは見出しの中で省き_氏名は残す(sign_in, work, width):
    work.size = {"width": width, "height": 633}
    page = open_user(sign_in, {**ACTIVE, "login_id": LONG})
    number, name = heading(page).locator("span").all()
    expect(number).to_have_attribute("title", LONG)
    assert name.evaluate("e => e.scrollWidth <= e.clientWidth")
    assert number.evaluate("e => e.scrollWidth > e.clientWidth")
    box = heading(page).bounding_box()
    assert box["height"] <= 34, box                       # 1 行に収まる
