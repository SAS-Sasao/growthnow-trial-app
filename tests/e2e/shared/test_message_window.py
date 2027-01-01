"""PA-23 メッセージの窓の振る舞い（部品の見本の画面）。計算は tests/unit/screen_operation、業務の流れは screen_operation.feature が見る。"""
import re

import pytest
from e2e_shared_kit import button
from playwright.sync_api import expect

CLOSE = {"完了": "dialog", "エラー": "alertdialog", "注意": "alertdialog"}


@pytest.fixture
def sample(open_screen):
    page = open_screen("pa-23")
    expect(button(page, "完了を出す")).to_be_visible()
    return page


def window(page, kind):
    return page.get_by_role(CLOSE.get(kind, "alertdialog"), name=re.compile(kind))


def opened(page):
    return page.locator("dialog[open]")


@pytest.mark.parametrize("key", ["Enter", "Escape"])
@pytest.mark.parametrize("kind", CLOSE)
def test_pa23_閉じるが選ばれ_EnterとEscで閉じて元のボタンへ戻る(sample, kind, key):
    opener = button(sample, f"{kind}を出す")
    opener.click()
    expect(window(sample, kind)).to_be_visible()
    expect(button(opened(sample), "閉じる")).to_be_focused()
    sample.keyboard.press(key)
    expect(opened(sample)).to_have_count(0)
    expect(opener).to_be_focused()


def test_pa23_文と対象が説明として読まれ_幅は460pxで中央(sample):
    button(sample, "完了を出す").click()
    shown = window(sample, "完了")
    said = shown.evaluate("e => e.getAttribute('aria-describedby').split(/\\s+/).map(i => document.getElementById(i).innerText).join(' ')")
    assert "受注を登録しました" in said and "000000000120" in said, said
    box, size = shown.bounding_box(), sample.viewport_size
    assert abs(box["width"] - 460) <= 1, box
    assert abs(box["x"] + box["width"] / 2 - size["width"] / 2) <= 10, box


def test_pa23_時間がたっても消えない(sample):
    button(sample, "完了を出す").click()
    sample.wait_for_timeout(6000)
    expect(window(sample, "完了")).to_be_visible()


def test_pa23_確認はいいえが初めで_矢印とTabで選び_Enterで決める(sample):
    opener, answer = button(sample, "確認を出す"), sample.get_by_test_id("answer")
    no, yes = (button(opened(sample), name) for name in ("いいえ（取り消さない）", "はい（取り消す）"))
    opener.click()
    expect(no).to_be_focused()
    for key, chosen in (("ArrowRight", yes), ("ArrowLeft", no), ("Tab", yes), ("Tab", no), ("Shift+Tab", yes)):
        sample.keyboard.press(key)
        expect(chosen).to_be_focused()
    sample.keyboard.press("Enter")
    expect(answer).to_have_text("はい")
    opener.click()
    sample.keyboard.press("ArrowRight")
    sample.keyboard.press("Escape")
    expect(answer).to_have_text("いいえ")
    expect(opener).to_be_focused()


def test_pa23_窓の外と文の所を押しても閉じず_その後のキーも効く(sample):
    button(sample, "確認を出す").click()
    sample.mouse.click(5, 5)
    opened(sample).get_by_text("取り消すと戻せません").click()
    expect(window(sample, "確認")).to_be_visible()
    sample.keyboard.press("ArrowRight")
    expect(button(opened(sample), "はい（取り消す）")).to_be_focused()


def test_pa23_押したままのEnterでは_窓を閉じず元のボタンも押さない(sample):
    count = sample.get_by_test_id("opened-count")
    button(sample, "完了を出す").focus()
    sample.keyboard.down("Enter")
    expect(window(sample, "完了")).to_be_visible()
    for _ in range(3):
        sample.keyboard.down("Enter")          # 2 回目からは repeat の付いたキーになる
    expect(window(sample, "完了")).to_be_visible()
    sample.keyboard.up("Enter")
    sample.keyboard.down("Enter")
    expect(opened(sample)).to_have_count(0)
    for _ in range(3):
        sample.keyboard.down("Enter")
    sample.wait_for_timeout(300)
    expect(opened(sample)).to_have_count(0)
    expect(count).to_have_text("1")
    sample.keyboard.up("Enter")
    sample.keyboard.press("Enter")
    expect(window(sample, "完了")).to_be_visible()


def test_pa23_重なるとエラーから1つずつ出し_同じ知らせは1回(sample):
    button(sample, "4 つを重ねて出す").click()      # 完了・注意・エラー・同じエラーの順に届く
    for kind in ("エラー", "注意", "完了"):
        expect(opened(sample)).to_have_count(1)
        expect(window(sample, kind)).to_be_visible()
        button(opened(sample), "閉じる").click()
    expect(opened(sample)).to_have_count(0)


def test_pa23_誤りの窓は直す所を5件まで並べ_閉じると最初の誤りの欄へ(sample):
    button(sample, "誤りを出す").click()
    items = window(sample, "エラー").get_by_role("listitem")
    expect(items).to_have_count(6)
    expect(items.nth(0)).to_contain_text("欄 1")
    expect(items.nth(5)).to_have_text("ほか 2 件")
    sample.keyboard.press("Enter")
    expect(sample.get_by_role("textbox", name="欄 1")).to_be_focused()
