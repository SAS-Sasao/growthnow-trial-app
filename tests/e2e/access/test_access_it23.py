"""結合テスト IT-23（エラー案内とヘルプ・問合せ窓口）のうち、この周の API と画面で確かめられる分。"""
from __future__ import annotations

import json
import re

from playwright.sync_api import expect

from e2e_access_kit import (MESSAGES, URLS, compose, control, field, menu_link, open_screen, route, sample_user,
                            sees, ui_login)
from evidence import Evidence

HOURS = "平日 7〜22 時・土曜 8〜17 時"
# 画面一覧（screens.yaml）で、医療機関担当者の「医療機関注文」の役割が使える画面
HOSPITAL_SCREENS = {"Web 注文（医療機関向け）", "注文履歴（医療機関）", "ログイン", "メニュー（医療機関向け）",
                    "パスワード再設定", "パスワード変更", "エラー案内", "ヘルプ・問合せ窓口"}


def test_IT_23_P01(page, make_user):
    ev = Evidence("IT-23", "P1")
    user = make_user(["SALES"], name="架空 営業1")
    ui_login(page, user)
    open_screen(page, "SC-22")
    ok, actual = sees(page, MESSAGES["FORBIDDEN"])
    ev.step(page, 1)
    main = page.locator("main").inner_text()
    ev.expect(page, 1, ok and "問合せ" in main and "IT_ADMIN" not in main and "情報システム" not in main, main[:300])
    control(page.get_by_role("banner"), "メニューに戻る").click()     # 戻るは上の帯の左（PA-14・DC-200）
    ev.step(page, 2)
    expect(page).to_have_url(URLS["internal"] + route("SC-14"))
    ev.expect(page, 2, True, "メニュー: " + page.locator("h1").inner_text())


def test_IT_23_P03(page):
    ev = Evidence("IT-23", "P3")
    ui_login(page, sample_user("local-staff02@example.com"), "internal")
    # API を止める代わりに、このブラウザの /api の要求を失敗させる（コンテナは止めない）
    page.route("**/api/**", lambda r: r.abort())
    open_screen(page, "SC-16")
    ok, actual = sees(page, MESSAGES["INTERNAL_ERROR"])
    ev.step(page, 1)
    ev.expect(page, 1, ok, actual)
    ev.expect(page, 2, ok, "API を呼べない状態で出た文: " + actual)


def help_contact():
    """手元の API の窓口の設定（架空の値）。"""
    env = json.loads(compose("exec", "-T", "api", "python3", "-c",
                             "import json,os;print(json.dumps([os.environ['HELP_DESK_PHONE'],"
                             "os.environ['HELP_DESK_EMAIL']]))"))
    return env[0], env[1]


def test_IT_23_P04(page, make_user):
    ev = Evidence("IT-23", "P4")
    user = make_user(["HOSPITAL_ORDER"], name="架空 担当A1")
    ui_login(page, user)
    menu_link(page, "ヘルプ・問合せ窓口").click()
    ev.step(page, 1)
    listed = field(page, "画面の一覧")
    expect(listed).to_be_visible()
    options = [t.strip() for t in listed.locator("option").all_inner_texts()]
    listed.select_option(label="Web 注文（医療機関向け）")
    expect(page.get_by_role("heading", name=re.compile("^Web 注文.*の使い方$"))).to_be_visible()
    # 期待 1 は、Web 注文（SC-02）が後の feature で「そこから開ける」を確かめられないので行を書かない
    assert "Web 注文（医療機関向け）" in options and set(options) <= HOSPITAL_SCREENS, options
    expect(page.get_by_role("link", name=re.compile("^Web 注文.*の画面を開く$"))).to_have_count(1)
    phone, _ = help_contact()
    main = page.locator("main").inner_text()
    shown = re.findall(r"\d{2,4}-\d{3,4}-\d{4}", main)
    ev.expect(page, 2, "000-000-0000" in main and HOURS in main,
              f"電話番号の表示 {shown}（手元の API の設定 {phone}）・受付の時間の表示 {HOURS in main}")


def test_IT_23_P05(page, new_api):
    ev = Evidence("IT-23", "P5")
    open_screen(page, "SC-11")
    response = new_api("internal").call("GET", "/api/help")
    ev.step(page, 1)
    phone, address = help_contact()
    text = response.text()
    ok = response.status == 401 and "UNAUTHENTICATED" in text and phone not in text and address not in text
    ev.expect(page, 1, ok, f"API {response.status} {text[:200]}")

