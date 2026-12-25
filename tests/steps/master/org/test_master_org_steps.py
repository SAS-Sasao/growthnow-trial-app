"""specs/features/sales/master.feature の @api（ルール「初期データ登録」と、販売許可の期限の知らせの 4 本）。"""
from __future__ import annotations

import datetime as dt

from pytest_bdd import given, parsers, scenario, then, when

import support
from master_org_support import (
    LOCKED_MESSAGE, REJECTED, add_license, add_license_kinds, assert_mailed_to, counts, device_rows,
    expiring, file_results, hold_job_lock, menu_count, notice_mails, office_rows, register, rejected,
    run_notice, tax_row, user, wipe,
)

FEATURE = "sales/master.feature"
INSTITUTIONS = {"病院 A": "H000000101", "病院 D": "H000000104"}
ORDER_NUMBER = "order_header.order_no"


# ---------------------------------------------------------------- 結び付け（販売許可の期限の知らせ）
@scenario(FEATURE, "販売許可の有効期限が 60 日以内に切れるか切れた医療機関を、月曜の朝に営業事務と担当の営業へ知らせる")
def test_期限の近い医療機関を月曜に知らせる():
    pass


@scenario(FEATURE, "更新した販売許可がある医療機関は、期限の知らせに載せない")
def test_更新済は載せない():
    pass


@scenario(FEATURE, "販売許可の期限の一覧は期限の切れた医療機関を先に並べる")
def test_期限切れを先に並べる():
    pass


@scenario(FEATURE, "月曜が祝日でも販売許可の期限を月曜の 7 時に知らせる")
def test_祝日でも知らせる():
    pass


# ---------------------------------------------------------------- 結び付け（初期データ登録）
@scenario(FEATURE, "決まった形のファイルから組織とコードの初めの値を入れる")
def test_決まった形のファイルから入れる():
    pass


@scenario(FEATURE, "1 行でも誤りがあるファイルは、ファイルごと何も入れない")
def test_誤りのあるファイルは入れない():
    pass


@scenario(FEATURE, "同じファイルを流し直しても二重にならない")
def test_流し直しても二重にならない():
    pass


@scenario(FEATURE, "ファイルに無い行は消さない")
def test_無い行は消さない():
    pass


@scenario(FEATURE, "税率が変わると税区分に適用期間の版が増え、商品の税区分は付け替えない")
def test_税率が変わると版が増える():
    pass


@scenario(FEATURE, "同じ税区分の適用期間が重なるファイルは入れない")
def test_期間の重なる税区分は入れない():
    pass


@scenario(FEATURE, "採番の次番号は今の値より小さくできない")
def test_次番号は小さくできない():
    pass


@scenario(FEATURE, "前の回の初期データ登録が動いている間は次の回を動かさない")
def test_動いている間は動かさない():
    pass


# ---------------------------------------------------------------- 販売許可の期限の知らせ
def notice_world(env, db, ctx) -> None:
    """営業事務と「営業 S1」、高度管理の許可種別、病院 A・病院 D（担当は営業 S1）。"""
    add_license_kinds(db)
    ctx.people = {"営業事務": user(env, "jimu01", "SALES_ADMIN"), "営業 S1": user(env, "eigyo01", "SALES")}
    for name, code in INSTITUTIONS.items():
        support.add_institution(db, code, name, sales_rep_no=ctx.people["営業 S1"].employee_no)


def listed(env, day) -> list[str]:
    return [r.institution_code for r in expiring(env, day)]


@given(parsers.parse("医療機関「病院 A」の担当の営業は「営業 S1」で、販売許可の有効期限は{valid_to}である"))
def one_license(env, db, ctx, valid_to):
    notice_world(env, db, ctx)
    add_license(db, INSTITUTIONS["病院 A"], valid_to)


@given("「病院 A」に同じ許可の種類で、有効期限 2028-02-10 の許可と、更新後の有効期限 2034-02-10 の許可がある")
def renewed_license(env, db, ctx):
    notice_world(env, db, ctx)
    add_license(db, INSTITUTIONS["病院 A"], "2028-02-10", valid_from="2022-02-11")
    add_license(db, INSTITUTIONS["病院 A"], "2034-02-10", valid_from="2028-01-05")


@given("医療機関「病院 A」の販売許可の有効期限は 2028-02-10、「病院 D」は 2028-01-05 である")
def two_licenses(env, db, ctx):
    notice_world(env, db, ctx)
    add_license(db, INSTITUTIONS["病院 A"], "2028-02-10")
    add_license(db, INSTITUTIONS["病院 D"], "2028-01-05")


@given("2028-01-10（月）は祝日で、60 日以内に販売許可が切れる医療機関がある")
def holiday(env, db, ctx):
    notice_world(env, db, ctx)
    db.insert("business_calendar", calendar_date=dt.date(2028, 1, 10), is_business_day=False,
              holiday_name="成人の日")
    add_license(db, INSTITUTIONS["病院 A"], "2028-02-10")


@when("販売許可期限通知が 2028-01-17（月）07:00 に動く")
def run_on_monday(env, ctx):
    ctx.day = "2028-01-17"
    run_notice(env, ctx.day)


@when("時刻が 2028-01-10 07:00 になる")
def run_on_holiday(env, ctx):
    ctx.day = "2028-01-10"
    run_notice(env, ctx.day)


@then(parsers.re("営業事務と「営業 S1」へのメールと社内のメニューの一覧に「病院 A」が(?P<shown>載る|載らない)$"))
def shown_or_not(env, db, ctx, shown):
    if shown == "載る":
        assert listed(env, ctx.day) == [INSTITUTIONS["病院 A"]]
        assert_mailed_to(db, "jimu01", "eigyo01")
    else:
        assert listed(env, ctx.day) == []
        assert notice_mails(db) == []
    expected = 1 if shown == "載る" else 0
    for account in ctx.people.values():
        assert menu_count(env, account) == expected


@then("一覧に「病院 A」は載らない")
def not_listed(env, db, ctx):
    assert listed(env, ctx.day) == []
    assert notice_mails(db) == []
    assert menu_count(env, ctx.people["営業事務"]) == 0


@then("一覧には「病院 D」が「病院 A」より先に並ぶ")
def d_first(env, ctx):
    assert listed(env, ctx.day) == [INSTITUTIONS["病院 D"], INSTITUTIONS["病院 A"]]


@then("営業事務と担当の営業へ知らせる")
def notified(db):
    assert_mailed_to(db, "jimu01", "eigyo01")


# ---------------------------------------------------------------- 初期データ登録
def offices(db) -> dict:
    return {r["office_name"]: r for r in db.all("SELECT * FROM sales_office")}


def add_tax(db) -> None:
    db.insert("tax_type", tax_code="10", valid_from=dt.date(2019, 10, 1), valid_to=dt.date(9999, 12, 31),
              tax_name="課税", tax_rate="10.0")


def tax_rows(db) -> list[tuple]:
    rows = db.all("SELECT * FROM tax_type WHERE tax_code = '10' ORDER BY valid_from")
    return [(r["valid_from"].isoformat(), r["valid_to"].isoformat(), float(r["tax_rate"])) for r in rows]


@given("営業所 2 行と医療機器分類 4 行の、決まった形の CSV のファイルがある")
def good_files(db, ctx):
    wipe(db)
    ctx.files = {"sales_office": office_rows(),
                 "device_category": device_rows() + [["0", "医療機器でない", "0", "false"]]}


@given(parsers.parse("営業所のファイルは 3 行のうち 1 行が{mistake}で、医療機器分類のファイルは全部の行が正しい"))
def bad_office_file(db, ctx, mistake):
    wipe(db)
    rows = office_rows() + [["S03", "南営業所", "営業所", ""]]
    if mistake == "営業所コードが空":
        rows[1][0], ctx.expected = "", ({2}, "営業所コード")
    elif mistake == "営業所名が桁を超える":
        rows[1][1], ctx.expected = "営" * 61, ({2}, "営業所名")
    elif mistake == "同じファイルの中で営業所コードが重なる":
        rows[2][0], ctx.expected = "S01", ({1, 3}, "営業所コード")
    else:
        raise AssertionError(mistake)
    ctx.files = {"sales_office": rows, "device_category": device_rows()}


@when("移行の担当が初期データ登録を動かす")
@when("初期データ登録を動かす")
def run_registration(env, ctx):
    ctx.result = register(env, ctx.files)


@then("営業所 2 件と医療機器分類 4 件が登録され、ファイルごとの件数が実行の結果に出る")
def registered(db, ctx):
    assert (db.count("sales_office"), db.count("device_category")) == (2, 4)
    assert counts(ctx.result) == {"device_category": (4, 0), "sales_office": (2, 0)}


@then("営業所は 1 件も登録されず、誤りの行番号と項目と理由が出る")
def office_rejected(db, ctx):
    assert db.count("sales_office") == 0
    errors = rejected(ctx.result, "sales_office")
    lines, item = ctx.expected
    assert errors and all(e.line_no in lines and e.item == item and e.reason for e in errors)
    ctx.error_code = file_results(ctx.result)["sales_office"].error_code


@then("医療機器分類は登録される")
def device_registered(db):
    assert db.count("device_category") == 3


@then(parsers.parse("エラーのコードは「{code}」になる"))
def error_code(ctx, code):
    assert ctx.error_code == code


@given("営業所「東営業所」と「西営業所」の 2 行のファイルを登録した")
@given("営業所「東営業所」と「西営業所」が登録してある")
def two_offices(env, db):
    wipe(db)
    assert register(env, {"sales_office": office_rows()}).status == "正常終了"


@when("「東営業所」の電話番号を直した同じ 2 行のファイルで、もう一度初期データ登録を動かす")
def rerun_with_new_phone(env, ctx):
    rows = office_rows()
    rows[0][3] = "00-0000-9999"
    ctx.result = register(env, {"sales_office": rows})


@then("営業所は 2 件のままで、「東営業所」の電話番号は直した値になる")
def phone_updated(db, ctx):
    assert counts(ctx.result) == {"sales_office": (0, 2)}
    assert db.count("sales_office") == 2
    assert offices(db)["東営業所"]["phone_no"] == "00-0000-9999"


@when("「東営業所」の 1 行だけのファイルで初期データ登録を動かす")
def rerun_with_one_row(env, ctx):
    ctx.result = register(env, {"sales_office": office_rows()[:1]})
    assert ctx.result.status == "正常終了"


@then("「西営業所」は残っている")
def west_remains(db):
    assert offices(db)["西営業所"]["office_code"] == "S02"


@given("税区分「10」は適用開始日 2019-10-01・税率 10% で登録してあり、商品「管理品 Y」の税区分は「10」である")
def tax_and_product(db):
    wipe(db)
    add_tax(db)
    db.insert("device_category", class_code="2", class_name="管理医療機器", class_rank=2,
              license_check_required=False)
    db.insert("product", product_code="Y000000001", product_name="管理品 Y", class_code="2", sales_unit="箱",
              base_unit="個", units_per_sales_unit=10, lot_managed=False, serial_managed=False,
              expiry_managed=False, tax_code="10", sales_status="販売中")


@given("税区分「10」は適用開始日 2019-10-01・適用終了日 9999-12-31 で登録してある")
def tax_only(db):
    wipe(db)
    add_tax(db)


@when("税区分「10」の適用終了日 2029-03-31 の行と、適用開始日 2029-04-01・税率 12% の行を持つファイルを登録する")
def new_rate_file(env, ctx):
    ctx.result = register(env, {"tax_type": [tax_row("10", "2019-10-01", "2029-03-31"),
                                             tax_row("10", "2029-04-01", rate="12.0")]})


@when("税区分「10」の適用開始日 2029-04-01 の行だけを持つファイルを登録する")
def overlapping_file(env, ctx):
    ctx.result = register(env, {"tax_type": [tax_row("10", "2029-04-01")]})
    ctx.error_code = file_results(ctx.result)["tax_type"].error_code


@then("税区分「10」に期間の重ならない 2 つの版ができる")
def two_versions(db):
    assert tax_rows(db) == [("2019-10-01", "2029-03-31", 10.0), ("2029-04-01", "9999-12-31", 12.0)]


@then("「管理品 Y」の税区分は「10」のままである")
def product_tax_unchanged(db):
    assert db.scalar("SELECT tax_code FROM product WHERE product_name = '管理品 Y'") == "10"


@then("税区分は変わらない")
def tax_unchanged(db, ctx):
    assert tax_rows(db) == [("2019-10-01", "9999-12-31", 10.0)]
    rejected(ctx.result, "tax_type")


@given("受注番号の次番号は 100 である")
def next_is_100(db):
    wipe(db)
    db.insert("number_sequence", number_type=ORDER_NUMBER, next_value=100)


@when(parsers.parse("受注番号の次番号{value:d}の行を持つ採番のファイルを登録する"))
def sequence_file(env, ctx, value):
    ctx.result = register(env, {"number_sequence": [[ORDER_NUMBER, str(value)]]})


def next_value(db) -> int:
    return db.scalar("SELECT next_value FROM number_sequence WHERE number_type = %s", [ORDER_NUMBER])


@then(parsers.parse("次番号は 100 のままで、エラーのコードは「INITIAL_DATA_ROW_REJECTED」になる"))
def sequence_rejected(db, ctx):
    assert next_value(db) == 100
    rejected(ctx.result, "number_sequence")
    assert file_results(ctx.result)["number_sequence"].error_code == REJECTED


@then("誤りにならず、次番号は 100 のままである")
def sequence_accepted(db, ctx):
    assert ctx.result.status == "正常終了"
    assert counts(ctx.result) == {"number_sequence": (0, 1)}
    assert next_value(db) == 100


@given("初期データ登録が動いている")
def running(env, db, ctx):
    wipe(db)
    env.app
    ctx.release = hold_job_lock(db)


@when("もう一度初期データ登録を動かす")
def run_again(env, ctx):
    try:
        ctx.result = register(env, {"sales_office": office_rows()})
    finally:
        ctx.release()
    ctx.error_code = ctx.result.error_code


@then("2 回目は何もせずに終わる")
def nothing_done(db, ctx):
    assert (ctx.result.status, ctx.result.message) == ("見送り", LOCKED_MESSAGE)
    assert db.count("sales_office") == 0
