"""「メッセージの窓」（順 2。読み直すの 2 本は順 4）。"""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect
from pytest_bdd import given, parsers, scenario, then, when

from e2e_screen_operation_kit import (bottom_bar, button, entry, field, fill_new, press, psql, q, route, search_area,
                                      user_status, window, windows)

FEATURE = "sales/screen_operation.feature"
INVALID = {"氏名": "氏名", "所属営業所": "所属営業所"}


def bind(name):
    return lambda fn: pytest.mark.e2e(scenario(FEATURE, name)(fn))


@bind("登録できたら、完了の窓が出て、閉じるまで消えない")
def test_完了の窓は閉じるまで消えない():
    pass


@bind("窓は Enter でも Esc でも閉じ、元の欄へ戻る")
def test_窓を閉じると元の欄へ戻る():
    pass


@bind("入力の誤りは、エラーの窓に直す所を並べる")
def test_エラーの窓に直す所を並べる():
    pass


@bind("エラーの窓を閉じると、最初の誤りの欄へ戻り、欄の下の誤りは残る")
def test_最初の誤りの欄へ戻る():
    pass


@bind("直した欄の誤りだけが消える")
def test_直した欄の誤りだけが消える():
    pass


@bind("確認の窓は「いいえ」が初めに選ばれ、そのまま決めても実行しない")
def test_確認の窓はいいえが初め():
    pass


@bind("確認の窓で「はい」を選ぶと実行し、結果の窓が 1 つだけ出る")
def test_はいで実行し結果の窓は1つ():
    pass


@bind("確認の窓は、窓の外を押しても閉じない")
def test_窓の外を押しても閉じない():
    pass


@bind("処理の途中は、処理していることが分かる")
def test_処理の途中が分かる():
    pass


@bind("ほかの人が先に更新したときは、エラーの窓を出し、入力を残す")
def test_先に更新されたら入力を残す():
    pass


@bind("サーバーから返事が無いときも、エラーの窓を出して入力を残す")
def test_返事が無くても入力を残す():
    pass


@bind("探した結果が 0 件のときは、窓を出さずに一覧の場所に出す")
def test_0件は一覧の場所に出す():
    pass


@bind("ログインの期限が切れたら、ログインの画面で知らせる")
def test_期限切れはログインの画面で知らせる():
    pass


# ---------------------------------------------------------------- 完了
@then(parsers.parse("完了の窓に「{text}」と、登録した利用者の氏名と利用者 ID が出る"))
def _done_with_target(work, text):
    shown = window(work.page, "完了")
    expect(shown).to_contain_text(text)
    user_id = psql(f"SELECT user_id FROM app_user WHERE login_id = {q(work.made.login_id)}")
    expect(shown).to_contain_text(work.made.name)
    expect(shown).to_contain_text(user_id)


@then("「閉じる」が選ばれている")
def _close_focused(work):
    expect(button(windows(work.page), "閉じる")).to_be_focused()


@then("10 秒たっても窓が出ている")
def _stays(work):
    work.page.wait_for_timeout(10_000)
    expect(window(work.page, "完了")).to_be_visible()


@given("情報システム部がメールアドレスの欄から登録し、完了の窓が出ている")
def _registered_from_mail(users_screen, work):
    page = users_screen()
    work.made = fill_new(page, name="架空 登録")
    field(entry(page), "メールアドレス").press("Control+Enter")
    expect(window(page, "完了")).to_be_visible()


@then("窓が閉じる")
def _closed(work):
    expect(windows(work.page)).to_have_count(0)


@then("メールアドレスの欄が選ばれている")
def _mail_focused(work):
    expect(field(entry(work.page), "メールアドレス")).to_be_focused()


# ---------------------------------------------------------------- 入力の誤り
def _under(page, name):
    """欄が指す誤りの文（欄の下に出る）。"""
    return field(entry(page), name).evaluate(
        "e => (e.getAttribute('aria-describedby') || '').split(/\\s+/)"
        ".map(i => document.getElementById(i)?.innerText || '').join(' ').trim()")


def _expect_error(page, name, wrong=True):
    target = field(entry(page), name)
    if not wrong:
        expect(target).not_to_have_attribute("aria-invalid", "true")
        return
    expect(target).to_have_attribute("aria-invalid", "true")
    assert "✕" in _under(page, name), (name, _under(page, name))


@given("情報システム部が、氏名と所属営業所を空にした新しい利用者を入れている")
def _lacking(users_screen, work):
    work.made = fill_new(users_screen(), name=None, office=None)


@then("直す所に、氏名、所属営業所の順で 2 件が並ぶ")
def _listed(work):
    items = window(work.page, "エラー").get_by_role("listitem")
    expect(items).to_have_count(2)
    expect(items.nth(0)).to_contain_text("氏名")
    expect(items.nth(1)).to_contain_text("所属営業所")


@given("情報システム部の画面に、氏名と所属営業所の誤りのエラーの窓が出ている")
def _error_window(users_screen, work):
    page = users_screen()
    work.made = fill_new(page, name=None, office=None)
    button(page, "利用者を登録").click()
    expect(window(page, "エラー")).to_be_visible()


@given("氏名の欄と所属営業所の欄の下に誤りの文が出ている")
def _errors_left(users_screen, work):
    _error_window(users_screen, work)
    press(work.page, "Esc")
    _both(work)


@then("氏名の欄が選ばれている")
def _name_focused(work):
    expect(field(entry(work.page), "氏名")).to_be_focused()


@then("氏名の欄と所属営業所の欄の下に誤りの文が出ている")
def _both(work):
    for name in INVALID:
        _expect_error(work.page, name)


@when("情報システム部が氏名を入れて次の欄へ移る")
def _fix_name(work):
    target = field(entry(work.page), "氏名")
    target.fill("架空 直し")
    target.press("Tab")


@then("氏名の欄の下の誤りの文は消える")
def _name_ok(work):
    _expect_error(work.page, "氏名", wrong=False)


@then("所属営業所の欄の下の誤りの文は残る")
def _office_left(work):
    _expect_error(work.page, "所属営業所")


# ---------------------------------------------------------------- 確認
@given("情報システム部が利用中の「社員 E3」を選び、止める確認の窓が出ている")
def _asking_stop(chosen, work):
    page, _ = chosen()
    button(page, "利用者を止める").click()
    expect(button(windows(page), "いいえ（止めない）")).to_be_focused()


@then("「社員 E3」は利用中のままである")
def _still_active(work):
    work.page.wait_for_load_state("networkidle")
    assert user_status(work.people["社員 E3"].user_id) == "利用中"


@then("「利用者を止める」が選ばれている")
def _stop_focused(work):
    expect(windows(work.page)).to_have_count(0)
    expect(button(work.page, "利用者を止める")).to_be_focused()


@then("「社員 E3」は停止になる")
def _stopped(work):
    expect(windows(work.page).filter(has_text="利用者を止めました")).to_be_visible()
    assert user_status(work.people["社員 E3"].user_id) == "停止"


@then(parsers.parse("完了の窓が 1 つだけ出て、「{text}」と出る"))
def _one_result(work, text):
    work.page.wait_for_load_state("networkidle")
    expect(windows(work.page)).to_have_count(1)
    expect(window(work.page, "完了")).to_contain_text(text)
    button(windows(work.page), "閉じる").click()
    expect(windows(work.page)).to_have_count(0)


@when("情報システム部が窓の外を押す")
def _outside(work):
    work.page.mouse.click(5, 5)


# ---------------------------------------------------------------- 処理の途中・同時の操作・返事なし
@given("情報システム部が新しい利用者の必要な欄を全部入れ、サーバーの返事に時間がかかっている")
def _slow(users_screen, work, request):
    page = users_screen()
    work.made = fill_new(page, name="架空 登録")
    held = []
    page.route(re.compile(r"/api/internal/users$"),
               lambda r: held.append(r) if r.request.method == "POST" else r.continue_())
    request.addfinalizer(lambda: [r.abort() for r in held])


@then("下の帯に「処理しています」が出ている")
def _working(work):
    expect(bottom_bar(work.page).get_by_text("処理しています")).to_be_visible()


@then("「利用者を登録」のボタンは押せない")
def _not_pressable(work):
    expect(button(work.page, "利用者を登録")).to_be_disabled()


@given("情報システム部が、必要な欄を全部入れた後に、サーバーとの通信が切れた")
def _cut(users_screen, work):
    page = users_screen()
    work.made = fill_new(page, name="架空 登録")
    page.route("**/api/**", lambda r: r.abort())


@then("入れた値が欄に残っている")
def _values_left(work):
    area = entry(work.page)
    for name, value in (("ログイン ID", work.made.login_id), ("氏名", work.made.name), ("社員番号", work.made.employee_no),
                        ("メールアドレス", work.made.login_id), ("所属営業所", "L001")):
        expect(field(area, name)).to_have_value(value)


# ---------------------------------------------------------------- 0 件・期限切れ
@given("情報システム部が利用者・権限管理の画面で、どの利用者にも合わない氏名を条件に入れている")
def _nobody(users_screen):
    field(search_area(users_screen()), "氏名").fill("どこにもいない 氏名")


@then(parsers.parse("一覧の場所に「{text}」が出る"))
def _in_list(work, text):
    expect(work.page.get_by_role("region", name="一覧", exact=True)).to_contain_text(text)


@then("メッセージの窓は出ない")
def _no_window(work):
    work.page.wait_for_load_state("networkidle")
    expect(windows(work.page)).to_have_count(0)


@given("情報システム部が利用者・権限管理の画面を開いたまま、30 分操作していない")
def _idle(sign_in, make_user):
    user = make_user(["IT_ADMIN"], name="架空 期限")
    page = sign_in(None, "SC-22", user=user)
    expect(search_area(page)).to_be_visible()
    page.wait_for_load_state("networkidle")
    psql("UPDATE session SET last_accessed_at = last_accessed_at - interval '31 minutes', "
         f"expires_at = now() - interval '1 minute' WHERE user_id = {q(user.user_id)}")


@then("ログインの画面に移る")
def _login_page(work):
    expect(work.page).to_have_url(re.compile(re.escape(route("SC-11"))))


@then(parsers.parse("注意の窓に「{text}」が出る"))
def _caution(work, text):
    expect(window(work.page, "注意")).to_contain_text(text)
