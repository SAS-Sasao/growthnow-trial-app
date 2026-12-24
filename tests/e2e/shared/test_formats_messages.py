"""書式（PA-09）・共通メッセージ（PA-07）・状態の印（PA-10）の見本。"""
import re

import pytest
from playwright.sync_api import expect

# 約束の「書式」の表の値
FORMATS = {
    "money": "1,234,567円",
    "money-decimal": "1,234.50円",
    "money-negative": "-1,200円",
    "money-zero": "0円",
    "money-empty": "－",
    "quantity": "1,200箱",
    "quantity-zero": "0箱",
    "date": "2026/1/5",
    "datetime": "2026/12/25 00:05",
    "code": "000120",
    "flag-on": "緊急",
    "flag-off": "",
}
INSERTS = {"対象": "受注", "番号": "000000000120", "上限": "1,000", "明細番号": "3"}
# 印の data-testid の役割 → 記号と文字（処理の途中の文字は画面が決める）
STATUSES = {"完了": ("●", "確定"), "注意": ("▲", "保留"), "エラー": ("✕", "拒否"), "取り消し": ("－", "取り消し"), "操作": ("○", None)}


@pytest.mark.parametrize("name", list(FORMATS))
def test_書式の見本の値(new_page, open_screen, name):
    page = new_page(timezone_id="UTC")  # 端末の時刻の設定に依らず日本時間で出す
    open_screen("formats", target=page)
    row = page.get_by_test_id(f"format-{name}")
    expect(row).to_have_count(1)
    expect(row.get_by_test_id("value")).to_have_text(FORMATS[name])


def test_メッセージは原本の件数と順で出る(open_screen, ui):
    page = open_screen("messages")
    ids = [m["id"] for m in ui["messages"] if m.get("status") != "廃止"]
    rows = page.locator('[data-testid^="msg-MSG-"]')
    expect(rows).to_have_count(len(ids))
    assert rows.evaluate_all("rs => rs.map(r => r.dataset.testid)") == [f"msg-{i}" for i in ids]


def test_メッセージは種類の文字と記号と差し込んだ文を出す(open_screen, ui, msg):
    page = open_screen("messages")
    for m in ui["messages"]:
        if m.get("status") == "廃止":
            continue
        row = page.get_by_test_id(f"msg-{m['id']}")
        text = msg(m["id"], **INSERTS)
        expect(row).to_contain_text(text)
        expect(row).to_contain_text(m["kind"])
        rest = row.inner_text().replace(text, "").replace(m["id"], "").replace(m.get("code", m["id"]), "").replace(m["kind"], "")
        assert rest.strip() or row.locator("svg").count(), f"{m['id']}: 記号が無い"


@pytest.mark.parametrize("role", list(STATUSES))
def test_状態の印は記号と文字と役割の色と枠(open_screen, rgb, role):
    page = open_screen("statuses")
    mark = page.get_by_test_id(f"status-{role}")
    symbol, word = STATUSES[role]
    expect(mark).to_contain_text(symbol)
    if word:
        expect(mark).to_contain_text(word)
    else:
        expect(mark).to_have_text(re.compile(r"○\s*\S"))
    colors = mark.evaluate("e => [e, ...e.querySelectorAll('*')].map(x => getComputedStyle(x).color)")
    assert rgb(role) in colors
    widths = mark.evaluate("e => [e, ...e.querySelectorAll('*')].map(x => parseFloat(getComputedStyle(x).borderTopWidth))")
    assert max(widths) == 1


def test_状態の印は同じ幅(open_screen):
    page = open_screen("statuses")
    widths = []
    for role in STATUSES:
        mark = page.get_by_test_id(f"status-{role}")
        expect(mark).to_be_visible()
        widths.append(round(mark.bounding_box()["width"]))
    assert len(set(widths)) == 1, widths
