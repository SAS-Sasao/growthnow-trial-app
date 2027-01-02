"""サーバーの返事が来ないままのとき、30 秒で待つのをやめ、欄と「一覧へ戻る」を使えるように戻す。

登録・変更は、サーバーで済んだか分からない。同じ物をもう一度登録させないよう、押す前に確かめる文で知らせ、画面からは送り直さない。
ブラウザの時計を進めて見る（30 秒を本当には待たない）。
"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import bottom_bar, button, entry, field, press, rows, search_area, window, windows
from test_created_unread import CASES as NEW
from test_tab_input_kept import Server, enter, page_of
from test_working_fields import SCREENS, locked

UNSURE = "済んだか分かりません"
CHECK_FIRST = "もう一度押す前に"
USUAL = "システムの中で誤りが起きました"


def opened(sign_in, who, screen):
    make, name = SCREENS[screen]
    case = make()

    def install(server):
        server.page.clock.install()
        case.install(server)

    page, server = enter(sign_in, who, case.path, install)
    if hasattr(case, "ready"):
        case.ready(page)
    return page, server, case.box(page, name), case.values[name][1]


def waiting(page):
    return bottom_bar(page).get_by_text("処理しています")


@pytest.mark.e2e
@pytest.mark.parametrize("who,screen,back", [("経理", "請求先マスタ登録", "一覧へ戻る"), ("営業事務", "契約単価登録", "一覧へ戻る"),
                                             ("情報システム部", "利用者・権限管理", "メニューに戻る")])
def test_変更の返事が来なければ_30_秒で窓を出し_欄と戻るを使えるようにする(sign_in, who, screen, back):
    page, server, box, value = opened(sign_in, who, screen)
    box.fill(value)
    typed = box.input_value()
    server.hold = {"PUT"}
    press(page, "F9")
    expect(waiting(page)).to_be_visible()
    page.clock.run_for(28_000)
    expect(waiting(page)).to_be_visible()
    expect(windows(page)).to_have_count(0)
    page.clock.run_for(3_000)
    expect(window(page, "エラー")).to_contain_text(UNSURE)
    expect(window(page, "エラー")).to_contain_text(CHECK_FIRST)
    expect(windows(page)).to_have_count(1)
    button(windows(page), "閉じる").click()
    expect(waiting(page)).to_have_count(0)
    assert not locked(box)
    assert box.input_value() == typed
    assert len(server.sent("PUT")) == 1                       # 画面が勝手に送り直さない
    button(page, back).click()
    expect(window(page, "確認")).to_contain_text("捨てて戻りますか")


@pytest.mark.e2e
def test_登録の返事が来なくても_同じ物を二重に登録しない(sign_in):
    """1 回目はサーバーで済んでいて、返事だけが来ない。もう一度押すと、サーバーが重なりとして断る。"""
    who, path, api, fill, _, _ = NEW["請求先"]
    stored = []

    def register(request):
        code = request.post_data_json["billing_code"]
        if code in stored:
            return 409, {"code": "DUPLICATE_KEY", "errors": [{"field": "billing_code", "message": "x"}]}
        stored.append(code)
        return 201, {}

    def install(server):
        server.page.clock.install()
        server.on("POST", rf"/api/internal/{api}$", register)

    page, server = enter(sign_in, who, path, install)
    fill(page)
    server.hold = {"POST"}
    press(page, "F9")
    expect(waiting(page)).to_be_visible()
    press(page, "F9")
    page.clock.run_for(31_000)
    expect(window(page, "エラー")).to_contain_text(UNSURE)
    press(page, "F9")
    assert len(server.sent("POST")) == 1
    button(windows(page), "閉じる").click()
    server.hold = set()
    press(page, "F9")
    expect(window(page, "エラー")).to_contain_text("同じ請求先コードがもう登録されています")
    assert stored == ["K003"]


@pytest.mark.e2e
def test_保存はできて_読み直しの返事だけが来なければ_保存できたことを知らせる(sign_in):
    page, server, box, value = opened(sign_in, "経理", "請求先マスタ登録")
    box.fill(value)
    server.hold = {"GET"}
    press(page, "F9")
    expect(waiting(page)).to_be_visible()
    page.wait_for_timeout(300)
    page.clock.run_for(31_000)
    expect(window(page, "エラー")).to_contain_text("請求先を変更しました。最新の内容を読み直せませんでした")
    expect(window(page, "エラー")).not_to_contain_text(UNSURE)


@pytest.mark.e2e
def test_画面を開く読み込みの返事が来なければ_エラー案内に替わる(sign_in):
    case = SCREENS["請求先マスタ登録"][0]()
    page = sign_in("local-staff05@example.com", "SC-14")
    server = Server(page)
    page.clock.install()
    case.install(server)
    server.hold = {"GET"}
    page.goto(page.url.split("/menu")[0] + case.path)
    expect(page.get_by_role("status").filter(has_text="読み込み中").first).to_be_attached()
    page.wait_for_timeout(300)
    page.clock.run_for(31_000)
    expect(page.get_by_role("main")).to_contain_text(USUAL)


@pytest.mark.e2e
def test_選んだ_1_件の返事が来なければ_窓で知らせ_欄を使えるように戻す(sign_in):
    case = SCREENS["利用者・権限管理"][0]()

    def install(server):
        server.page.clock.install()
        case.install(server)

    page, server = enter(sign_in, "情報システム部", case.path, install)
    server.hold = {"GET"}
    rows(page).first.click()
    name = field(entry(page), "氏名")
    expect(name).to_have_js_property("readOnly", True)
    page.clock.run_for(31_000)
    expect(window(page, "エラー")).to_contain_text(USUAL)
    button(windows(page), "閉じる").click()
    assert not locked(name)


# ---------------------------------------------------------------- 1 件を読む間の、探す条件
@pytest.mark.e2e
def test_利用者の_1_件を読む間も_探す条件は打てる(sign_in):
    case = SCREENS["利用者・権限管理"][0]()
    page, server = enter(sign_in, "情報システム部", case.path, case.install)
    server.hold = {"GET"}
    rows(page).first.click()
    expect(field(entry(page), "氏名")).to_have_js_property("readOnly", True)
    word = field(search_area(page), "氏名")
    word.click()
    page.keyboard.type("kakuu")
    expect(word).to_have_value("kakuu")
    field(search_area(page), "利用状態").select_option("停止")
    assert not locked(field(search_area(page), "利用状態"))
    assert locked(field(entry(page), "氏名"))                 # 読み終わると中身が替わる欄は、今までどおり直せない


@pytest.mark.e2e
def test_契約単価の_1_件を読む間も_探す条件は打てる(sign_in):
    from test_working_fields import CONTRACT

    second = {**CONTRACT, "valid_from": "2027-10-01", "contract_price": 800}
    page, server = enter(sign_in, "営業事務", "/sc-08?institution=H0001&product=P0000001&from=2027-04-01",
                         lambda server: server.on("GET", r"/api/internal/contract-prices\?", lambda _: page_of([CONTRACT, second])))
    server.hold = {"GET"}
    page.get_by_role("region", name="一覧", exact=True).locator("tbody tr").nth(1).click()
    inputs = search_area(page).locator("input:visible, select:visible")
    assert inputs.count() > 0
    assert [n for n in range(inputs.count()) if locked(inputs.nth(n))] == []


@pytest.mark.e2e
def test_保存の返事を待つ間は_探す条件も今までどおり直せない(sign_in):
    page, server, box, value = opened(sign_in, "情報システム部", "利用者・権限管理")
    box.fill(value)
    server.hold = {"PUT"}
    press(page, "F9")
    expect(waiting(page)).to_be_visible()
    assert locked(field(search_area(page), "氏名"))
