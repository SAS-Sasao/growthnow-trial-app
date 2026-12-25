"""specs/features/sales/master.feature の「商品のマスタ」「契約単価のマスタ」の @api のシナリオ。

受注に当たる単価は MasterReader.unit_price で確かめる（受注の登録は後の feature）。
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest
from pytest_bdd import given, parsers, scenario, then, when

from master_price_support import H1, money
from support import assert_error, assert_ok

FEATURE = "sales/master.feature"
Y = "P0000000000000000001"  # 管理品 Y
V = "P0000000000000000002"  # 管理品 V
CLASS = {"医療機器でない": "01", "一般医療機器": "02", "管理医療機器": "03", "高度管理医療機器": "04"}
STATUS = {"DUPLICATE_KEY": 409, "VERSION_CONFLICT": 409, "PRICE_PERIOD_OVERLAP": 422, "GTIN_REQUIRED": 422,
          "PRICE_NOT_EDITABLE": 422, "NOT_PENDING_APPROVAL": 422, "VALIDATION_ERROR": 400, "FORBIDDEN": 403,
          "LOCK_TIMEOUT": 503}
NEW_CODE = "P0000000000000000100"
FROM = "2028-04-01"


@pytest.fixture
def ctx():
    return SimpleNamespace(response=None, before=None, price_on=None, no_contract=False, manager="所長",
                           table="standard_price")


def number(text):
    return float(text.replace(",", ""))


# ---------------------------------------------------------------- 結び付け
def _bind(name):
    @scenario(FEATURE, name)
    def test():
        pass

    return test


test_GS1番号の無い商品 = _bind("GS1 バーコード番号の無い商品は、高度管理医療機器だけ登録を止める")
test_商品の単位と管理の要否 = _bind("商品に販売単位・最小単位・入数と、ロット番号・シリアル番号・使用期限の管理の要否を持つ")
test_標準単価を開始日つきで登録 = _bind("本社の商品部が標準単価を適用の開始日つきで登録する")
test_二重の登録はできない = _bind("同じ商品コードの商品と、同じ適用開始日の標準単価は 2 度登録できない")
test_古い版の商品は衝突 = _bind("他の人が先に直した商品を古い版で直すと衝突になり、先の変更が残る")
test_標準単価は001円以上 = _bind("標準単価は 0.01 円以上で登録する")
test_後に始まる版があると足せない = _bind("足す開始日より後に始まる標準単価の版があると足せない")
test_終了日が空の標準単価 = _bind("適用終了日を空で足した標準単価は、終了日が空で返る")
test_GS1番号を重ねられない = _bind("商品の変更で、ほかの商品と同じ GS1 バーコード番号にはできない")
test_終わった標準単価の版 = _bind("標準単価を足しても、すでに終わった版の適用終了日は変えない")
test_ほかの操作が持つ間は足さない = _bind("同じ商品の単価をほかの操作が直している間は、標準単価を足さない")
test_承認まで当てない = _bind("営業事務が入れた契約単価は営業所長が承認するまで受注に当てない")
test_承認すると当たる = _bind("営業所長が契約単価を承認すると受注に当たる")
test_差し戻しは当てない = _bind("営業所長が差し戻した契約単価は受注に当てない")
test_重なる期間を閉じる = _bind("期間の重なる契約単価を承認すると古い方の期間を閉じる")
test_入力の誤り = _bind("契約単価の入力の誤りは登録しない")
test_契約単価001円 = _bind("契約単価は 0.01 円から登録できる")
test_承認した契約単価は直せない = _bind("承認した契約単価は直せない")
test_承認待ちでない = _bind("承認待ちでない契約単価は承認も差し戻しもできない")
test_同じ開始日は入れられない = _bind("同じ医療機関・商品・適用開始日の契約単価は 2 度入れられない")
test_別の営業所の所長 = _bind("別の営業所の所長は契約単価を承認も差し戻しもできない")
test_終わった契約単価の版 = _bind("契約単価を承認しても、すでに終わった版の適用終了日は変えない")
test_古い版の契約単価は衝突 = _bind("他の人が先に直した契約単価を古い版で直すと衝突になり、先の変更が残る")
test_差し戻しは直して出し直せる = _bind("差し戻した契約単価は営業事務が直して出し直せる")
test_開始日以後の版があると承認できない = _bind("開始日以後に始まる承認した版があると承認できない")


# ---------------------------------------------------------------- 共通の結果
@then(parsers.re(r"エラーのコードは「(?P<code>[A-Z_]+)」になる$"))
def error_code(price, ctx, code):
    assert_error(ctx.response, STATUS[code], code)
    if ctx.no_contract:
        assert price.db.count("contract_price") == 0


@then(parsers.parse("メッセージは「{head}」で始まる"))
def message_starts(ctx, head):
    assert ctx.response.json()["detail"].startswith(head), ctx.response.text


@then(parsers.parse("メッセージは「{message}」になる"))
def message_is(ctx, message):
    assert ctx.response.json()["detail"] == message, ctx.response.text


# ---------------------------------------------------------------- 商品
@given("本社の商品部の担当がログインしている")
def product_login(price):
    price.api("商品部")


@when(parsers.parse("担当が医療機器分類{label}の商品を GS1 バーコード番号なしで登録する"))
def register_without_gtin(price, ctx, label):
    ctx.response = price.register_product(NEW_CODE, class_code=CLASS[label])


@then(parsers.re(r"商品は(?P<result>登録されず、エラーのコードは「GTIN_REQUIRED」になる|登録される)$"))
def gtin_result(price, ctx, result):
    if result == "登録される":
        assert_ok(ctx.response, 201)
        assert price.db.count("product", "product_code = %s", [NEW_CODE]) == 1
    else:
        assert_error(ctx.response, 422, "GTIN_REQUIRED")
        assert price.db.count("product") == 0


@when("担当が商品「管理品 V」を販売単位「箱」・最小単位「個」・入数 10、ロット番号と使用期限を管理し、シリアル番号を管理しないで登録する")
def register_v(price, ctx):
    ctx.response = price.register_product(V, product_name="管理品 V", sales_unit="箱", base_unit="個",
                                          units_per_sales_unit=10, lot_managed=True, expiry_managed=True,
                                          serial_managed=False)


@then("商品「管理品 V」は販売単位「箱」・最小単位「個」・入数 10 で登録される")
def v_units(price, ctx):
    assert_ok(ctx.response, 201)
    row = price.product_row(V)
    assert (row["sales_unit"], row["base_unit"], row["units_per_sales_unit"]) == ("箱", "個", 10)


@then("ロット番号の管理は「要る」、使用期限の管理は「要る」、シリアル番号の管理は「要らない」になる")
def v_flags(price):
    row = price.product_row(V)
    assert (row["lot_managed"], row["expiry_managed"], row["serial_managed"]) == (True, True, False)


@given("商品「管理品 Y」の標準単価は 2027-10-01 から 1,500.00 円である")
def y_standard(price):
    price.product(Y, name="管理品 Y")
    price.standard("2027-10-01", "1500.00")


@when("本社の商品部の担当が「管理品 Y」の標準単価 1,550.00 円を適用開始日 2028-04-01 で登録する")
def add_1550(price, ctx):
    ctx.response = price.add_standard("2028-04-01", 1550.0, code=Y)


@then("2028-04-01 の受注には 1,550.00 円が当たり、2028-03-31 の受注には 1,500.00 円が当たる")
def price_switch(price, ctx):
    assert_ok(ctx.response, 201)
    assert price.unit_price("2028-04-01", H1, Y) == (money("1550.00"), "標準単価")
    assert price.unit_price("2028-03-31", H1, Y) == (money("1500.00"), "標準単価")


@given(parsers.parse("商品コード「{code}」の商品があり、その標準単価に適用開始日 {day} の行がある"))
def existing_code(price, ctx, code, day):
    price.product(code)
    price.standard(day, "1500.00", product=code)
    ctx.code = code


@when(parsers.parse("本社の商品部の担当が商品コード「{code}」で商品を登録する"))
def register_same(price, ctx, code):
    ctx.response = price.register_product(code)


@when(parsers.parse("本社の商品部の担当がその商品の標準単価を適用開始日 {day} で登録する"))
def add_same_day(price, ctx, day):
    ctx.response = price.add_standard(day, 1600.0, code=ctx.code)


@given("商品「管理品 Y」の版は 1 で、本社の商品部のほかの担当が商品名を直して版が 2 になった")
def y_changed_by_other(price):
    price.product(Y, name="管理品 Y", version=1)
    price.person("商品部")
    assert_ok(price.change_product(Y, 1, who="商品部2", product_name="管理品 Y 改"))
    assert price.product_row(Y)["version"] == 2


@when("本社の商品部の担当が版 1 のまま「管理品 Y」の入数を直す")
def change_units_old(price, ctx):
    ctx.response = price.change_product(Y, 1, units_per_sales_unit=20, product_name="管理品 Y")


@then("「管理品 Y」の商品名は先に直した値のままで、入数は変わらない")
def y_kept(price):
    row = price.product_row(Y)
    assert (row["product_name"], row["units_per_sales_unit"], row["version"]) == ("管理品 Y 改", 10, 2)


@when(parsers.re(r"担当が「管理品 Y」の標準単価(?P<value>[\d.]+)円を適用開始日 (?P<day>[\d-]+) で登録する$"))
def add_min(price, ctx, value, day):
    price.product(Y, name="管理品 Y")
    ctx.response = price.add_standard(day, float(value), code=Y)
    ctx.value, ctx.day = value, day


@then("登録される")
def registered(price, ctx):
    assert_ok(ctx.response, 201)
    assert price.standards(Y)[ctx.day][1] == money(ctx.value)


@given("「管理品 Y」の標準単価に適用開始日 2028-10-01 の版がある")
def y_later(price):
    price.product(Y)
    price.standard("2028-10-01", "1500.00", product=Y)


@when("本社の商品部の担当が適用開始日 2028-04-01 の標準単価を足す")
def add_0401(price, ctx):
    ctx.before = price.standards(Y)
    ctx.response = price.add_standard("2028-04-01", 1600.0, code=Y)


@then("版は増えない")
def no_new_version(price, ctx):
    assert price.standards(Y) == ctx.before


@when("担当が適用終了日を入れずに「管理品 Y」の標準単価を適用開始日 2029-04-01 で足す")
def add_open_end(price, ctx):
    price.product(Y)
    ctx.response = price.add_standard("2029-04-01", 1600.0, code=Y)


@then("応答の適用終了日は空である")
def response_open_end(price, ctx):
    assert assert_ok(ctx.response, 201).get("valid_to") in (None, "")
    assert price.view_standard("2029-04-01", code=Y).get("valid_to") in (None, "")


@then("2040-04-01 の受注にもその単価が当たる")
def far_future(price):
    assert price.unit_price("2040-04-01", H1, Y) == (money("1600.00"), "標準単価")


@given("「管理品 Y」と「管理品 V」は別の GS1 バーコード番号で登録してある")
def two_gtins(price, ctx):
    price.product(Y, name="管理品 Y", gtin="04900000000016")
    price.product(V, name="管理品 V", gtin="04900000000023")
    ctx.before = price.product_row(V)


@when("本社の商品部の担当が「管理品 V」の GS1 バーコード番号を「管理品 Y」と同じ番号に直す")
def same_gtin(price, ctx):
    ctx.response = price.change_product(V, 1, gtin="04900000000016")


@then("「管理品 V」は変わらない")
def v_unchanged(price, ctx):
    assert price.product_row(V) == ctx.before


@given("「管理品 Y」の標準単価に、2027-04-01 から 2027-09-30 の版と、2027-10-01 から 9999-12-31 の版がある")
def two_versions(price):
    price.product(Y)
    price.standard("2027-04-01", "1400.00", "2027-09-30", product=Y)
    price.standard("2027-10-01", "1500.00", product=Y)


@then("2027-10-01 の版の適用終了日だけが 2028-03-31 になる")
def only_latest(price, ctx):
    assert_ok(ctx.response, 200 if ctx.table == "contract_price" else 201)
    ends = price.ends(ctx.table, product=Y)
    assert ends["2027-10-01"] == "2028-03-31"
    assert ends["2027-04-01"] == "2027-09-30"


@then("2027-04-01 の版の適用終了日は 2027-09-30 のままである")
def finished_kept(price, ctx):
    assert price.ends(ctx.table, product=Y)["2027-04-01"] == "2027-09-30"


@given("「管理品 Y」の商品の行を、ほかの操作が 5 秒を超えて持っている")
def locked(price):
    price.product(Y)
    price.api("商品部")
    price.lock_product(Y)


@when("本社の商品部の担当が「管理品 Y」の標準単価を足す")
def add_while_locked(price, ctx):
    ctx.before = price.standards(Y)
    ctx.response = price.add_standard("2028-04-01", 1600.0, code=Y)


# ---------------------------------------------------------------- 契約単価（病院 A は H000000001）
def only_product(price):
    if price.product_row(Y) is None:
        price.product(Y, name="管理品 Y")


def contract_y(price, day, value="1200.00", end="9999-12-31", status="入力"):
    only_product(price)
    price.contract(day, value, end, status=status, product=Y)


def y_row(price, day):
    return price.contract_row(day, product=Y)


@given("「病院 A」の「管理品 Y」の標準単価は 1,500.00 円である")
def a_standard(price):
    only_product(price)
    price.standard("2027-04-01", "1500.00", product=Y)


@given("営業事務が「病院 A」の「管理品 Y」の契約単価 1,200.00 円を期間 2028-01-01 から 2028-12-31 で入れ、承認状態は「入力」である")
def entered(price):
    contract_y(price, "2028-01-01", end="2028-12-31")


@when("営業事務が 2028-01-12 に「病院 A」の「管理品 Y」1 の受注を登録する")
def order_price(price, ctx):
    ctx.price_on = price.unit_price("2028-01-12", H1, Y)


@then("受注の明細の単価は 1,500.00 円、単価種別は「標準単価」になる")
def order_price_is_standard(ctx):
    assert ctx.price_on == (money("1500.00"), "標準単価")


@given("「病院 A」の「管理品 Y」の契約単価 1,200.00 円（期間 2028-01-01 から 2028-12-31）は承認状態「入力」である")
def pending_with_period(price, ctx):
    contract_y(price, "2028-01-01", end="2028-12-31")
    ctx.day = "2028-01-01"


@given("営業所長がログインしている")
def manager_login(price):
    price.api("所長")


@when(parsers.re(r"営業所長がその契約単価を(?P<action>承認する|差し戻す)$"))
def act(price, ctx, action):
    call = price.approve if action == "承認する" else price.reject
    ctx.response = call(ctx.day, y_row(price, ctx.day)["version"], who=ctx.manager, product=Y)


@then("契約単価の承認状態は「承認」になる")
def is_approved(price, ctx):
    assert_ok(ctx.response)
    assert y_row(price, ctx.day)["approval_status"] == "承認"


@then("2028-01-12 の「病院 A」の「管理品 Y」の受注には 1,200.00 円が当たる")
def contract_applies(price):
    assert price.unit_price("2028-01-12", H1, Y) == (money("1200.00"), "契約単価")


@given("「病院 A」の「管理品 Y」の契約単価 1,200.00 円は承認状態「入力」である")
def pending(price, ctx):
    contract_y(price, "2028-01-01")
    ctx.day = "2028-01-01"


@then("契約単価の承認状態は「差し戻し」になる")
def is_rejected(price, ctx):
    assert_ok(ctx.response)
    assert y_row(price, ctx.day)["approval_status"] == "差し戻し"


@given("「病院 A」の「管理品 Y」の契約単価 1,200.00 円は期間 2027-04-01 から 9999-12-31 で承認している")
def approved_open(price):
    contract_y(price, "2027-04-01", status="承認")


@given("「病院 A」の「管理品 Y」の契約単価 1,150.00 円を期間 2028-04-01 から 9999-12-31 で入れた")
def entered_1150(price, ctx):
    contract_y(price, FROM, "1150.00")
    ctx.day = FROM


@when("営業所長が 1,150.00 円の契約単価を承認する")
def approve_1150(price, ctx):
    ctx.response = price.approve(FROM, 1, product=Y)


@then("1,200.00 円の契約単価の期間の終わりは 2028-03-31 になる")
def closed(price, ctx):
    assert_ok(ctx.response)
    assert price.ends(product=Y)["2027-04-01"] == "2028-03-31"


@then("2028-04-01 の受注には 1,150.00 円が当たる")
def new_applies(price):
    assert price.unit_price(FROM, H1, Y) == (money("1150.00"), "契約単価")


@given("営業事務がログインしている")
def clerk_login(price):
    only_product(price)
    price.api("営業事務")


@when(parsers.re(r"営業事務が「病院 A」の「管理品 Y」の契約単価を(?P<value>-?[\d.,]+)円・期間(?P<start>[\d-]+) から (?P<end>[\d-]+)で入れる$"))
def enter_bad(price, ctx, value, start, end):
    ctx.response = price.register_contract(start, number(value), product=Y, valid_to=end)
    ctx.no_contract = True


@when("営業事務が「病院 A」の「管理品 Y」の契約単価 0.01 円を期間 2028-01-01 から 2028-12-31 で入れる")
def enter_min(price, ctx):
    ctx.response = price.register_contract("2028-01-01", 0.01, product=Y, valid_to="2028-12-31")


@then("契約単価は承認状態「入力」で登録される")
def registered_pending(price, ctx):
    assert_ok(ctx.response, 201)
    row = y_row(price, "2028-01-01")
    assert (row["contract_price"], row["approval_status"]) == (money("0.01"), "入力")


@given("「病院 A」の「管理品 Y」の契約単価 1,200.00 円は承認している")
def approved_1200(price, ctx):
    contract_y(price, "2028-01-01", status="承認")
    ctx.day = "2028-01-01"


@when(parsers.re(r"営業事務がその契約単価を (?P<value>[\d.,]+) 円に直す$"))
def edit_it(price, ctx, value):
    ctx.response = price.change_contract(ctx.day, y_row(price, ctx.day)["version"], number(value), product=Y)


@given(parsers.parse("「病院 A」の「管理品 Y」の契約単価の承認状態は「{status}」である"))
def with_status(price, ctx, status):
    contract_y(price, "2028-01-01", status=status)
    ctx.day = "2028-01-01"


@given("「病院 A」の「管理品 Y」の契約単価に適用開始日 2028-04-01 の行がある")
def has_row(price):
    contract_y(price, FROM)


@when("営業事務が「病院 A」の「管理品 Y」の契約単価を適用開始日 2028-04-01 で入れる")
def enter_same(price, ctx):
    ctx.response = price.register_contract(FROM, 1100.0, product=Y)


@given("「東営業所」が担当する「病院 A」の契約単価は承認状態「入力」で、「西営業所」の営業所長がログインしている")
def other_office(price, ctx):
    price.db.execute("UPDATE sales_office SET office_name = '東営業所' WHERE office_code = 'S01'")
    price.db.execute("UPDATE sales_office SET office_name = '西営業所' WHERE office_code = 'S02'")
    contract_y(price, "2028-01-01")
    ctx.day = "2028-01-01"
    ctx.manager = "所長S02"
    price.api("所長S02")


@then("承認状態は「入力」のままである")
def still_pending(price, ctx):
    assert y_row(price, ctx.day)["approval_status"] == "入力"


@given("「病院 A」の「管理品 Y」に、2027-04-01 から 2027-09-30 の承認した版、2027-10-01 から 9999-12-31 の承認した版、2028-04-01 からの承認状態「入力」の版がある")
def three_versions(price, ctx):
    contract_y(price, "2027-04-01", end="2027-09-30", status="承認")
    contract_y(price, "2027-10-01", status="承認")
    contract_y(price, FROM)
    ctx.day = FROM
    ctx.table = "contract_price"


@when("営業所長が 2028-04-01 の版を承認する")
def approve_version(price, ctx):
    ctx.response = price.approve(FROM, 1, product=Y)


@given("「病院 A」の「管理品 Y」の契約単価 1,200.00 円は承認状態「入力」で、版は 1 である")
def pending_v1(price, ctx):
    contract_y(price, "2028-01-01")
    ctx.day = "2028-01-01"


@given("ほかの営業事務がその契約単価を 1,180.00 円に直し、版が 2 になった")
def other_clerk(price, ctx):
    assert_ok(price.change_contract(ctx.day, 1, 1180.0, who="営業事務2", product=Y))
    assert y_row(price, ctx.day)["version"] == 2


@when("営業事務が版 1 のままその契約単価を 1,150.00 円に直す")
def edit_old(price, ctx):
    ctx.response = price.change_contract(ctx.day, 1, 1150.0, product=Y)


@then("契約単価は 1,180.00 円のままである")
def kept_1180(price, ctx):
    assert y_row(price, ctx.day)["contract_price"] == money("1180.00")


@given("「病院 A」の「管理品 Y」の契約単価は承認状態「差し戻し」である")
def rejected_row(price, ctx):
    contract_y(price, "2028-01-01", status="差し戻し")
    ctx.day = "2028-01-01"


@then("単価は 1,180.00 円になり、承認状態は「入力」に戻る")
def back_to_entered(price, ctx):
    assert_ok(ctx.response)
    row = y_row(price, ctx.day)
    assert (row["contract_price"], row["approval_status"]) == (money("1180.00"), "入力")


@given("「病院 A」の「管理品 Y」に適用開始日 2028-10-01 の承認した契約単価と、適用開始日 2028-04-01 の承認状態「入力」の契約単価がある")
def later_approved(price, ctx):
    contract_y(price, "2028-10-01", status="承認")
    contract_y(price, FROM)
    ctx.day = FROM


@when("営業所長が 2028-04-01 の契約単価を承認する")
def approve_0401(price, ctx):
    ctx.response = price.approve(FROM, 1, product=Y)
