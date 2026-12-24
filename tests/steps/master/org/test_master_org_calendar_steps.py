"""specs/features/sales/master.feature の @api（ルール「営業日カレンダー」「請求書発行元設定」）。"""
from __future__ import annotations

import datetime as dt

import pytest
from pytest_bdd import given, parsers, scenario, then, when

from master_org_support import (
    CALENDAR, CENTER_DAYS, ISSUER, add_calendar, add_center, add_issuer, by_date, calendar_day,
    calendar_row, center_day, get_year, issuer_body, issuer_row, user,
)
from support import assert_error, assert_ok

FEATURE = "sales/master.feature"
ROLES = {"情報システム部": ("it01", "IT_ADMIN"), "物流部の担当": ("butsuryu01", "LOGISTICS"),
         "営業事務": ("jimu01", "SALES_ADMIN"), "経理": ("keiri01", "ACCOUNTING")}


# ---------------------------------------------------------------- 結び付け
@scenario(FEATURE, "営業日カレンダーとセンター稼働日は直せる役割が分かれる")
def test_直せる役割が分かれる():
    pass


@scenario(FEATURE, "祝日名は 40 字まで")
def test_祝日名は40字まで():
    pass


@scenario(FEATURE, "暦の保存は 1 日でも版が違えば全部の日を戻す")
def test_版が違えば全部戻す():
    pass


@scenario(FEATURE, "暦に行の無い日は、月曜から金曜を営業日、土曜と日曜を休みにする")
def test_暦の既定():
    pass


@scenario(FEATURE, "センター稼働日に行の無い日は、暦と物流センターの土曜稼働で決める")
def test_センター稼働日の既定():
    pass


@scenario(FEATURE, "登録した日を既定に戻すと行が消え、既定の判定になる")
def test_既定に戻す():
    pass


@scenario(FEATURE, "無い物流センターの稼働日は扱わない")
def test_無い物流センター():
    pass


@scenario(FEATURE, "発行元設定の入力の誤りは保存しない")
def test_発行元の入力の誤り():
    pass


@scenario(FEATURE, "経理でない利用者は発行元設定を保存できない")
def test_経理でないと保存できない():
    pass


@scenario(FEATURE, "ほかの経理が先に保存した発行元設定を古い版で保存すると衝突になる")
def test_発行元の版の衝突():
    pass


# ---------------------------------------------------------------- 共通
@pytest.fixture
def account(env, ctx):
    """役割の呼び名の利用者を作ってログインする。"""
    env.clock.set("2028-12-01T09:00:00+09:00")

    def login(role, suffix=""):
        login_id, code = ROLES[role]
        return env.login(user(env, login_id + suffix, code))

    return login


@given(parsers.re("(?P<role>情報システム部|物流部の担当|営業事務|経理)がログインしている$"))
def logged_in(db, ctx, account, role):
    add_center(db)
    ctx.api = account(role)


@then(parsers.parse("エラーのコードは「{code}」になる"))
def error_code(ctx, code):
    assert ctx.response.json().get("code") == code, ctx.response.text
    expected = {"FORBIDDEN": 403, "VALIDATION_ERROR": 400, "VERSION_CONFLICT": 409, "MASTER_NOT_FOUND": 422}
    assert ctx.response.status_code == expected[code]


@then(parsers.parse("メッセージは「{head}」で始まる"))
def message_starts(ctx, head):
    assert ctx.response.json()["message"].startswith(head), ctx.response.text


# ---------------------------------------------------------------- 営業日カレンダー
@when(parsers.re("(?P<role>情報システム部|物流部の担当|営業事務)が(?P<target>営業日カレンダー|センター稼働日)を保存する$"))
def save_calendar_or_center(ctx, role, target):
    ctx.target = target
    if target == "営業日カレンダー":
        ctx.response = ctx.api.put(CALENDAR, json={"days": [calendar_day("2029-01-08", False, "成人の日")]})
    else:
        ctx.response = ctx.api.put(CENTER_DAYS, json={"center_code": "0001",
                                                      "days": [center_day("2029-01-13", True)]})


@then("保存できる")
def saved(db, ctx):
    assert_ok(ctx.response)
    table = "center_operating_day" if getattr(ctx, "target", None) == "センター稼働日" else "business_calendar"
    assert db.count(table) == 1


@when(parsers.parse("情報システム部が祝日名{length:d}字の日を保存する"))
def save_holiday_name(ctx, length):
    ctx.response = ctx.api.put(CALENDAR, json={"days": [calendar_day("2029-01-08", False, "祝" * length)]})


@given("情報システム部の担当 2 人が 2029 年の暦を開き、先の担当が 2029-01-08 を直して保存した")
def two_editors(db, ctx, account):
    add_center(db)
    first, ctx.api = account("情報システム部"), account("情報システム部", "-2")
    get_year(first, 2029)
    get_year(ctx.api, 2029)
    assert_ok(first.put(CALENDAR, json={"days": [calendar_day("2029-01-08", False, "成人の日")]}))


@when("後の担当が 2029-01-08 と 2029-02-12 を直して保存する")
def second_saves(ctx):
    ctx.response = ctx.api.put(CALENDAR, json={"days": [calendar_day("2029-01-08", True),
                                                        calendar_day("2029-02-12", False, "振替休日")]})


@then("2029-01-08 は先の担当の変更のままで、2029-02-12 は変わらない")
def first_kept(db):
    row = calendar_row(db, "2029-01-08")
    assert (row["is_business_day"], row["holiday_name"], row["version"]) == (False, "成人の日", 1)
    assert calendar_row(db, "2029-02-12") is None


@given(parsers.re(r"(?P<day>\d{4}-\d{2}-\d{2})（.）は営業日カレンダーに行が無い$"))
def no_calendar_row(db, day):
    assert calendar_row(db, day) is None


@when("情報システム部が 2029 年の暦を取得する")
def get_2029(db, ctx, account):
    add_center(db)
    ctx.body = get_year(account("情報システム部"), 2029)


@then(parsers.re(r"(?P<day>\d{4}-\d{2}-\d{2})（.）は「(?P<kind>営業日|休み)」で、既定の印が付き、版は無い$"))
def default_day(ctx, day, kind):
    found = by_date(ctx.body["days"])[day]
    assert found["is_business_day"] is (kind == "営業日")
    assert found["is_default"] is True and found.get("version") is None


@given(parsers.re(r"「第 1 物流センター」の土曜稼働は「(?P<open_>する|しない)」で、(?P<day>\d{4}-\d{2}-\d{2})（.）は"
                  r"センター稼働日にも営業日カレンダーにも行が無い$"))
def center_without_row(db, open_, day):
    add_center(db, saturday_open=open_ == "する")
    assert calendar_row(db, day) is None
    assert db.count("center_operating_day") == 0


@when("物流部の担当が 2029 年の「第 1 物流センター」の稼働日を取得する")
def get_center_2029(ctx, account):
    ctx.body = get_year(account("物流部の担当"), 2029)


@then(parsers.re(r"(?P<day>\d{4}-\d{2}-\d{2})（.）は「(?P<state>稼働する|稼働しない)」で、既定の印が付く$"))
def default_center_day(ctx, day, state):
    found = by_date(ctx.body["center_operating_days"])[day]
    assert found["is_operating"] is (state == "稼働する")
    assert found["is_default"] is True


@given("2029-01-08（月）は営業日でない日として登録してある")
def registered_holiday(db):
    add_calendar(db, "2029-01-08", False, "成人の日")


@when("情報システム部がその日を既定に戻して保存する")
def back_to_default(db, ctx, account):
    add_center(db)
    ctx.api = account("情報システム部")
    assert_ok(ctx.api.put(CALENDAR, json={"days": [], "delete_dates": ["2029-01-08"]}))


@then("2029-01-08 は営業日で、既定の印が付く")
def default_again(db, ctx):
    assert db.count("business_calendar") == 0
    found = by_date(get_year(ctx.api, 2029)["days"])["2029-01-08"]
    assert (found["is_business_day"], found["is_default"]) == (True, True)


@when("担当がマスタに無い物流センターの 2029 年の稼働日を取得する")
def unknown_center(ctx):
    ctx.response = ctx.api.get(CALENDAR, params={"year": 2029, "center_code": "9999"})


# ---------------------------------------------------------------- 請求書発行元設定
def row_values(db) -> tuple:
    row = issuer_row(db)
    return ({name: row[name] for name in issuer_body()}, row["version"]) if row else None


@when(parsers.re("経理が(?P<mistake>.+)で発行元設定を保存する$"))
def save_with_mistake(db, ctx, mistake):
    add_issuer(db)
    ctx.before = row_values(db)
    body = issuer_body(version=1, address="架空県架空市 9 丁目")
    if mistake == "適格請求書登録番号が T と 12 桁の数字":
        body["registration_no"] = "T123456789012"
    elif mistake == "適格請求書登録番号が T の無い 13 桁の数字":
        body["registration_no"] = "1234567890123"
    elif mistake == "口座番号に数字でない文字":
        body["account_no"] = "123-456"
    elif mistake == "支払期限月数が -1":
        body["payment_due_months"] = -1
    elif mistake == "口座名義なし":
        del body["account_holder"]
    else:
        raise AssertionError(mistake)
    ctx.response = ctx.api.put(ISSUER, json=body)


@then("発行元設定は変わらない")
def issuer_unchanged(db, ctx):
    assert row_values(db) == ctx.before


@when("営業事務が発行元設定を保存する")
def clerk_saves(db, ctx):
    ctx.response = ctx.api.put(ISSUER, json=issuer_body())
    assert db.count("invoice_issuer") == 0


@given("発行元設定の版は 1 で、ほかの経理が住所を直して版が 2 になった")
def edited_by_other(db, ctx, account):
    add_issuer(db)
    ctx.api, other = account("経理"), account("経理", "-2")
    assert_ok(other.put(ISSUER, json=issuer_body(version=1, address="架空県架空市 2 丁目")))


@when("経理が版 1 のまま電話番号を直して保存する")
def save_old_version(ctx):
    ctx.response = ctx.api.put(ISSUER, json=issuer_body(version=1, phone_no="00-0000-9999"))


@then("住所は先に直した値のままである")
def address_kept(db):
    row = issuer_row(db)
    assert (row["address"], row["version"]) == ("架空県架空市 2 丁目", 2)
