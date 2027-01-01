"""営業日カレンダー登録の祝日名（順 6。SC-35「祝日のときだけ入れる」）。保存はしない。"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import IT, bottom_bar

pytestmark = pytest.mark.e2e


def color(row):
    return row.evaluate("e => getComputedStyle(e).backgroundColor")


def test_営業日に祝日名を入れると休みになり_営業日に戻すと祝日名が空になる(sign_in):
    page = sign_in(IT, "SC-35")
    main = page.get_by_role("main")
    expect(main).to_contain_text("年 1 月")
    # 1 月の中の、営業日になっている最初の日。押しても同じ日を指すように、日付で引き直す
    day = main.get_by_role("checkbox", name=re.compile("営業日$"), checked=True).first.get_attribute("aria-label").split()[0]
    business = main.get_by_role("checkbox", name=f"{day} 営業日", exact=True)
    name = main.get_by_label(f"{day} の祝日名", exact=True)
    row = main.get_by_role("row").filter(has=page.get_by_role("checkbox", name=f"{day} 営業日", exact=True))
    changed = bottom_bar(page).get_by_text("変えた日 1 日（1 月）", exact=True)
    before = color(row)
    expect(changed).to_have_count(0)

    name.fill("架空の休み")
    expect(business).not_to_be_checked()
    expect(changed).to_be_visible()
    assert color(row) != before

    business.check()
    expect(name).to_have_value("")
    expect(changed).to_have_count(0)
    assert color(row) == before
