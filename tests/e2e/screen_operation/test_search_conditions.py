"""検索条件と一覧の、画面ごとの決まり（SC-08・SC-21・SC-22・SC-23。PA-03）。"""
from __future__ import annotations

import datetime as dt
import re

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import IT, LOGINS, URLS, psql, q, rows, search_area

pytestmark = pytest.mark.e2e
JST = dt.timezone(dt.timedelta(hours=9))
AUDIT = ("created_by, created_program, updated_by, updated_program", "'BATCH', 'E2E', 'BATCH', 'E2E'")
# 一覧の 1 行目に来る古い日。受注に当たらないように、その年で終わらせる
OLD = {"institution_code": "LOCAL001", "product_code": "LOCALP0002", "valid_from": "1990-04-01"}
WHERE = " AND ".join(f"{key} = {q(value)}" for key, value in OLD.items())


# ---------------------------------------------------------------- SC-08
@pytest.fixture
def old_price():
    """承認待ちの契約単価 1 件。一覧の並び（適用開始日の昇順）で先頭に来る。"""
    psql(f"DELETE FROM contract_price WHERE {WHERE}")
    psql(f"INSERT INTO contract_price ({', '.join(OLD)}, valid_to, contract_price, approval_status, entered_by, {AUDIT[0]}) "
         f"VALUES ({', '.join(q(v) for v in OLD.values())}, '1991-03-31', 1000, '入力', 'local-user-02', {AUDIT[1]})")
    yield "&".join([f"institution={OLD['institution_code']}", f"product={OLD['product_code']}", f"from={OLD['valid_from']}"])
    psql(f"DELETE FROM contract_price WHERE {WHERE}")


@pytest.mark.parametrize("role", ["営業事務", "営業所長"])
def test_1件を指して開くと_はじめの条件で探した一覧が出て_その行が選ばれている(sign_in, old_price, role):
    page = sign_in(LOGINS[role], "SC-08")
    page.goto(f"{URLS['internal']}/sc-08?{old_price}")
    expect(search_area(page).get_by_role("checkbox", name="入力")).to_be_checked()
    chosen = page.get_by_role("region", name="一覧", exact=True).locator("tbody tr[aria-selected=true]")
    expect(chosen).to_have_count(1)
    expect(chosen).to_contain_text("1990/4/1")


def test_新しく入れるために開いたときは_探すまで一覧を出さない(sign_in):
    page = sign_in(LOGINS["営業事務"], "SC-08")
    expect(search_area(page)).to_be_visible()
    page.wait_for_load_state("networkidle")
    expect(rows(page)).to_have_count(0)


# ---------------------------------------------------------------- SC-23
def test_操作日時の条件は日付と時刻で_はじめは今日の0時から今まで(sign_in):
    page = sign_in(IT, "SC-23")
    start = search_area(page).get_by_label("操作日時 から")
    end = search_area(page).get_by_label("操作日時 まで")
    now = dt.datetime.now(JST).replace(tzinfo=None)
    expect(start).to_have_value(f"{now.date()}T00:00")
    value = end.input_value()
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", value), value     # 秒は出さない
    assert abs(dt.datetime.fromisoformat(value) - now) < dt.timedelta(minutes=2), value


# ---------------------------------------------------------------- PA-03 入れ方の例
@pytest.mark.parametrize("width", [1366, 1278])
@pytest.mark.parametrize("role,screen,tab", [
    ("情報システム部", "SC-22", None), ("情報システム部", "SC-23", None),
    ("営業事務", "SC-21", "医療機関"), ("営業事務", "SC-21", "契約単価"), ("経理", "SC-21", "請求先"), ("営業事務", "SC-21", "商品")])
def test_検索条件の補足は途中で切れない(sign_in, role, screen, tab, width):
    page = sign_in(LOGINS[role], screen, viewport={"width": width, "height": 633})
    if tab:
        page.get_by_role("tab", name=tab, exact=True).click()
    area = search_area(page)
    more = area.get_by_role("button", name=re.compile("^ほかの条件"))
    if more.count():
        more.click()
    cut = area.evaluate("""e => [...e.querySelectorAll('[id$="-hint"]')]
        .filter(x => x.offsetParent && x.scrollWidth > x.clientWidth + 1).map(x => x.textContent)""")
    assert cut == [], cut


# ---------------------------------------------------------------- PA-01・PA-03 の高さと色と置き場所
@pytest.mark.parametrize("width", [1366, 1278])
@pytest.mark.parametrize("role,screen", [("情報システム部", "SC-22"), ("情報システム部", "SC-23"), ("営業事務", "SC-21"), ("営業事務", "SC-08")])
def test_ほかの条件を開いても_検索条件は2行に収まる(sign_in, role, screen, width):
    page = sign_in(LOGINS[role], screen, viewport={"width": width, "height": 633})
    area = search_area(page)
    area.get_by_role("button", name=re.compile("^ほかの条件")).click()
    assert area.bounding_box()["height"] <= 144, area.bounding_box()      # 仕様は 143px（1 段ずつ）


@pytest.mark.parametrize("role,screen", [("情報システム部", "SC-22"), ("情報システム部", "SC-23"), ("営業事務", "SC-21"), ("営業事務", "SC-08")])
def test_塗るボタンは下の帯のF9だけ(sign_in, role, screen):
    page = sign_in(LOGINS[role], screen)
    expect(search_area(page).get_by_role("button", name="探す", exact=True).last).to_be_visible()
    filled = page.locator("button[data-variant=primary]:visible")
    assert all(name.strip().startswith("F9") for name in filled.all_inner_texts()), filled.all_inner_texts()


@pytest.mark.parametrize("width", [1366, 1278])
def test_操作記録のCSVのボタンは帯の右の端(sign_in, width):
    page = sign_in(IT, "SC-23", viewport={"width": width, "height": 633})
    bar = page.get_by_role("group", name="操作", exact=True)
    output = bar.get_by_role("button", name="操作記録の CSV を出す", exact=True)
    expect(output).to_be_visible()
    right = bar.evaluate("e => e.getBoundingClientRect().right - parseFloat(getComputedStyle(e).paddingRight)")
    box = output.bounding_box()
    assert abs(box["x"] + box["width"] - right) <= 1, (box, right)
    expect(bar.get_by_text(re.compile("Enter で開く"))).to_have_count(0)
