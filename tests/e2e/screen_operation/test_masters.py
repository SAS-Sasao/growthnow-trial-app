"""順 6 の画面だけが持つ動き: 操作記録照会の長い文の箱（画面に収まること）と、契約単価登録の承認（FN-036）。"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, scenario, then, when

from e2e_screen_operation_kit import (IT, LOGINS, URLS, button, control, field, in_window, psql, press, q, search_area,
                                      windows)

FEATURE = "sales/screen_operation.feature"
AUDIT = ("created_by, created_program, updated_by, updated_program", "'BATCH', 'E2E', 'BATCH', 'E2E'")


def bind(name):
    return lambda fn: pytest.mark.e2e(scenario(FEATURE, name)(fn))


@bind("長い文の箱は、キーボードだけで送って最後まで読める")
def test_長い文の箱():
    pass


@bind("取り消す手段の無い承認は、F9 で押しても先に確認の窓が出る")
def test_承認はF9でも確認():
    pass


@bind("直しかけの契約単価は、保存するまで承認できない")
def test_直しかけは承認できない():
    pass


# ---------------------------------------------------------------- 操作記録照会
LAST_LINE = "最後の行まで読めた"
LONG_KEY = "e2e-long-detail"


def detail_box(page):
    return page.get_by_role("region", name="操作記録").get_by_role("group", name="操作内容")


@given("情報システム部が操作記録照会の画面で、操作内容が箱に入り切らない操作の記録を選んでいる")
def _long_log(sign_in):
    text = "\n".join([*(f"{no} 行目の架空の操作内容" for no in range(1, 61)), LAST_LINE])
    psql(f"INSERT INTO operation_log (operated_at, operation_type, function_id, result, target_key, operation_detail, {AUDIT[0]}) "
         f"VALUES (now(), '参照', 'FN-043', '成功', {q(LONG_KEY)}, {q(text)}, {AUDIT[1]})")
    page = sign_in(IT, "SC-23")
    area = search_area(page)
    if not field(area, "対象キー").is_visible():
        button(area, "ほかの条件").click()
    field(area, "対象キー").fill(LONG_KEY)
    button(area, "探す").click()
    found = page.get_by_role("table").locator("tbody tr").filter(has_text=LONG_KEY).first
    found.click()
    box = detail_box(page)
    expect(box).to_be_visible()
    assert box.evaluate("e => e.scrollHeight > e.clientHeight"), "操作内容が箱に入り切っている"


@when("情報システム部が Tab で操作内容の箱に入り、下の矢印のキーを押し続ける")
def _read_down(work):
    page, box = work.page, detail_box(work.page)
    for _ in range(5):
        if box.evaluate("e => e === document.activeElement"):
            break
        press(page, "Tab")
    expect(box).to_be_focused()
    for _ in range(80):
        press(page, "ArrowDown")
    page.wait_for_timeout(300)


@then("操作内容の最後の行が見えている")
def _last_line(work):
    seen = detail_box(work.page).evaluate("""(e, last) => {
      const text = document.createTreeWalker(e, NodeFilter.SHOW_TEXT);
      let node, found = null;
      while ((node = text.nextNode())) if (node.data.includes(last)) found = node;
      const range = document.createRange();
      const at = found.data.indexOf(last);
      range.setStart(found, at); range.setEnd(found, at + last.length);
      const [line, box] = [range.getBoundingClientRect(), e.getBoundingClientRect()];
      return line.top >= box.top - 1 && line.bottom <= box.bottom + 1;
    }""", LAST_LINE)
    assert seen, "最後の行が箱の外にある"


# ---------------------------------------------------------------- 契約単価登録
PAIR = {"institution_code": "LOCAL001", "product_code": "LOCALP0002", "valid_from": "2090-04-01"}
WHERE = " AND ".join(f"{key} = {q(value)}" for key, value in PAIR.items())


def waiting_price():
    """「病院 A」（見本の医療機関）の、承認待ちの契約単価 1 件。前の回の分は承認待ちに戻す。"""
    psql(f"INSERT INTO contract_price ({', '.join(PAIR)}, valid_to, contract_price, approval_status, entered_by, {AUDIT[0]}) "
         f"VALUES ({', '.join(q(v) for v in PAIR.values())}, '9999-12-31', 1000, '入力', 'local-user-02', {AUDIT[1]}) "
         "ON CONFLICT (institution_code, product_code, valid_from) DO UPDATE SET approval_status = '入力', contract_price = 1000, "
         "approved_by = NULL, approved_at = NULL, reject_reason = NULL")


def status():
    return psql(f"SELECT approval_status FROM contract_price WHERE {WHERE}")


def chosen_price(page):
    page.goto(f"{URLS['internal']}/sc-08?institution={PAIR['institution_code']}&product={PAIR['product_code']}&from={PAIR['valid_from']}")
    expect(page.get_by_role("region", name="契約単価").first).to_contain_text("2090/04/01")
    page.wait_for_load_state("networkidle")


@given("「病院 A」の担当営業所の営業所長が、契約単価登録の画面で承認待ちの契約単価を選んでいる")
def _manager(sign_in):
    waiting_price()
    chosen_price(sign_in(LOGINS["営業所長"], "SC-08"))


@when("営業所長が F9 を押す")
def _approve_key(work):
    press(work.page, "F9")


@then("「いいえ（承認しない）」が選ばれている")
def _not_approve(work):
    expect(button(windows(work.page), "いいえ（承認しない）")).to_be_focused()


@then("その契約単価は承認待ちのままである")
def _still_waiting():
    assert status() == "入力"


@given("営業事務と営業所長を兼ねる人が、契約単価登録の画面で承認待ちの契約単価を選んでいる")
def _both(sign_in, make_user):
    waiting_price()
    chosen_price(sign_in(None, "SC-08", user=make_user(["SALES_ADMIN", "BRANCH_MANAGER"], name="架空 兼務")))


@when("その人が契約単価を直し、まだ保存していない")
def _edit_price(work):
    expect(control(work.page, "承認して当てる")).to_be_enabled()
    field(work.page.get_by_role("main"), "契約単価").fill("1234.00")


@then("「承認して当てる」が押せない")
def _cannot_approve(work):
    approve = control(work.page, "承認して当てる")
    expect(approve).to_be_disabled()
    approve.click(force=True)
    expect(windows(work.page)).to_have_count(0)
    assert status() == "入力"


@then("そばに「変更を保存してから承認してください」と出ている")
def _reason(work):
    reason = work.page.get_by_text("変更を保存してから承認してください")
    expect(reason).to_be_visible()
    in_window(work.page, reason)
    a, b = control(work.page, "承認して当てる").bounding_box(), reason.bounding_box()
    assert abs(a["y"] - b["y"]) < 60, (a, b)
