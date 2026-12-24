"""specs/features/sales/master.feature の @api のシナリオのうち、医療機関・請求先・Web 注文と EDI の項目の分。

販売許可の期限の知らせ（BT-10）の 4 本は組 org が書く。
"""
from __future__ import annotations

from pytest_bdd import given, parsers, scenario, then, when

import master_party_support as s
from support import assert_error, body_text

FEATURE = "sales/master.feature"
GROUP = "B000000010"
INSTITUTION_CODES = {"病院 G2": "H000000012", "病院 G3": "H000000013"}
ROLE = r"(?P<role>営業事務|経理|品質保証・薬事の部署の担当|情報システム部)"
HOSPITAL = r"「(?P<name>病院 [A-Z]\d?)」"
QA = "品質保証・薬事の部署の担当"


# ---------------------------------------------------------------- 結び付け
@scenario(FEATURE, "品質保証・薬事の部署が医療機関に販売許可の種類と有効期限を登録する")
def test_販売許可を登録する():
    pass


@scenario(FEATURE, "役割で直せない項目は直せない")
def test_役割で直せない項目は直せない():
    pass


@scenario(FEATURE, "経理が与信限度額・締め日区分・郵送の要否・ロット番号の記載の要否を設定する")
def test_経理が設定する():
    pass


@scenario(FEATURE, "有効開始日が有効期限より後の販売許可は登録しない")
def test_開始日が期限より後は登録しない():
    pass


@scenario(FEATURE, "1 つの医療機関の納品先は 40 まで")
def test_納品先は40まで():
    pass


@scenario(FEATURE, "同じ医療機関コードは 2 度登録できない")
def test_同じ医療機関コードは登録できない():
    pass


@scenario(FEATURE, "他の人が先に直した医療機関を古い版で直すと衝突になり、先の変更が残る")
def test_古い版の医療機関は衝突():
    pass


@scenario(FEATURE, "法人で一括の請求先に属する医療機関は、締め日区分を請求先にそろえる")
def test_締め日区分を請求先にそろえる():
    pass


@scenario(FEATURE, "営業事務は 1 人で医療機関を登録でき、選ばない項目は既定の値になる")
def test_営業事務は1人で登録できる():
    pass


@scenario(FEATURE, "法人で一括の請求先に属する医療機関の締め日区分だけを、ほかの値に直せない")
def test_締め日区分だけは直せない():
    pass


@scenario(FEATURE, "医療機関を直した後でも、読んだ版の与信限度額は直せる")
def test_読んだ版の与信限度額は直せる():
    pass


@scenario(FEATURE, "医療機関ごとの請求先には医療機関を 1 つだけ結び付けられる")
def test_医療機関ごとの請求先は1つだけ():
    pass


@scenario(FEATURE, "許可番号の無い販売許可は登録しない")
def test_許可番号の無い販売許可は登録しない():
    pass


@scenario(FEATURE, "期間の重なる販売許可も登録できる")
def test_期間の重なる販売許可():
    pass


@scenario(FEATURE, "法人で一括の請求先の与信限度額は、属する全部の医療機関で 1 つになる")
def test_法人一括の与信限度額は1つ():
    pass


@scenario(FEATURE, "営業事務が 90 日未満の了承を了承日と了承者役職つきで登録する")
def test_了承を登録する():
    pass


@scenario(FEATURE, "了承日か了承者役職の欠けた了承は登録しない")
def test_欠けた了承は登録しない():
    pass


@scenario(FEATURE, "経理が請求先を登録し、医療機関を結び付ける")
def test_経理が請求先を登録する():
    pass


@scenario(FEATURE, "請求先の結び付けは医療機関の側で行う")
def test_結び付けは医療機関の側():
    pass


@scenario(FEATURE, "請求先の入力の誤りと重なりは登録しない")
def test_請求先の誤りは登録しない():
    pass


@scenario(FEATURE, "請求先の締め日区分は経理だけが入れて変えられる")
def test_締め日区分は経理だけ():
    pass


@scenario(FEATURE, "ほかの経理が先に直した請求先を古い版で直すと衝突になり、先の変更が残る")
def test_古い版の請求先は衝突():
    pass


@scenario(FEATURE, "法人で一括の請求先の締め日区分を変えると、属する全部の医療機関の締め日区分もそろう")
def test_請求先の締め日区分を変えるとそろう():
    pass


@scenario(FEATURE, "情報システム部が直せるのは Web 注文可否と EDI の 2 項目だけ")
def test_情報システム部が直せる項目():
    pass


@scenario(FEATURE, "ほかの医療機関と同じ EDI 取引先コードは登録できない")
def test_同じEDI取引先コードは登録できない():
    pass


# ---------------------------------------------------------------- 共通
def ok(world, status=200):
    assert world.response.status_code == status, (world.response.status_code, body_text(world.response))


def change(world, who, code, **over):
    """今の行の値に over を重ねて API-041 を呼ぶ。"""
    body = s.inst_change(world.db, code, **over)
    return world.act(lambda: world.api(who).put(f"{s.INST}/{code}", json=body))


def change_bill(world, who, code, **over):
    body = s.bill_change(world.db, code, **over)
    return world.act(lambda: world.api(who).put(f"{s.BILL}/{code}", json=body))


def put_credit(world, who, code, amount, version=None):
    body = {"credit_limit": amount}
    if version is not None:
        body["version"] = version
    return world.act(lambda: world.api(who).put(f"{s.INST}/{code}/credit-limit", json=body))


def post_license(world, code, **kwargs):
    body = s.license_body(**kwargs)
    return world.act(lambda: world.api(QA).post(f"{s.INST}/{code}/licenses", json=body))


@then(parsers.parse("エラーのコードは「{code}」になる"))
def error_code(world, code):
    status = {"FORBIDDEN": 403, "VALIDATION_ERROR": 400, "DUPLICATE_KEY": 409, "VERSION_CONFLICT": 409,
              "CLOSING_GROUP_MISMATCH": 422, "BILLING_TYPE_MISMATCH": 422}[code]
    assert_error(world.response, status, code)
    assert world.snapshot() == world.before


@then(parsers.parse("メッセージは「{message}」で始まる"))
def message_starts(world, message):
    assert world.response.json()["detail"].startswith(message), body_text(world.response)


@then(parsers.parse("メッセージは「{message}」になる"))
def message_is(world, message):
    assert world.response.json()["detail"] == message, body_text(world.response)


@given(parsers.re(ROLE + "がログインしている"))
def logged_in(world, role):
    world.api(role)


# ---------------------------------------------------------------- 医療機関・販売許可
@given(parsers.re("医療機関" + HOSPITAL + "がある"))
def institution_given(world, name):
    code = world.code(name)
    s.add_license(world.db, code, "2025-04-01", "2028-03-31")


@when(parsers.parse("担当が「{name}」に高度管理医療機器を扱える販売許可を許可番号「{number}」・有効開始日 {start}・有効期限 {end} で登録する"))
def register_license(world, name, number, start, end):
    post_license(world, world.code(name), valid_from=start, valid_to=end, license_no=number)


@then(parsers.parse("「{name}」の販売許可に有効開始日 {start}・有効期限 {end} の行ができる"))
def license_row(world, name, start, end):
    ok(world, 201)
    rows = [r for r in s.licenses(world.db, world.code(name)) if r["valid_from"] == s.day(start)]
    assert [(r["valid_to"], r["license_type_code"], r["verified_by"], r["version"]) for r in rows] == [
        (s.day(end), s.LICENSE_KIND, world.user_id(QA), 1)]


@when(parsers.re("(?P<role>営業事務|経理)が" + HOSPITAL + "の(?P<item>.+)を直す"))
def change_forbidden_item(world, role, name, item):
    code = world.code(name)
    if item == "販売許可":
        body = s.license_change_body(1, "2030-03-31")
        world.act(lambda: world.api(role).put(s.license_path(code), json=body))
    elif item == "与信限度額":
        put_credit(world, role, code, 3000000)
    else:
        s.add_billing(world.db, "B000000002")
        over = {"請求先": {"billing_code": "B000000002"}, "締め日区分": {"closing_day_type": "20日"},
                "請求書の郵送の要否": {"invoice_mail_required": True},
                "請求の明細のロット番号の記載の要否": {"lot_on_invoice": True}}[item]
        change(world, role, code, **over)


@then(parsers.re(HOSPITAL + "は変わらない"))
def institution_unchanged(world, name):
    assert world.snapshot() == world.before


FLAG_ITEMS = {"請求書の郵送の要否": "invoice_mail_required", "請求の明細のロット番号の記載の要否": "lot_on_invoice"}
ITEMS = "(?P<item>与信限度額|締め日区分|請求書の郵送の要否|請求の明細のロット番号の記載の要否)"


@when(parsers.re("経理が" + HOSPITAL + "の" + ITEMS + "を ?(?P<value>.+?) ?にする"))
def accountant_sets(world, name, item, value):
    code = world.code(name)
    if item == "与信限度額":
        put_credit(world, "経理", code, int(value.replace(",", "").replace("円", "").strip()))
    elif item == "締め日区分":
        change(world, "経理", code, closing_day_type=value.replace(" ", ""))
    else:
        assert value == "要る"
        change(world, "経理", code, **{FLAG_ITEMS[item]: True})


def credit_of(world, name):
    row = s.inst(world.db, world.code(name))
    credit = s.credit(world.db, row["billing_code"])
    return None if credit is None else int(credit["credit_limit"])


@then(parsers.re(HOSPITAL + "の" + ITEMS + "は ?(?P<value>.+?) ?になる"))
def item_becomes(world, name, item, value):
    ok(world)
    row = s.inst(world.db, world.code(name))
    if item == "与信限度額":
        assert credit_of(world, name) == int(value.replace(",", "").replace("円", "").strip())
    elif item == "締め日区分":
        assert row["closing_day_type"] == value.replace(" ", "")
    else:
        assert value == "要る"
        assert row[FLAG_ITEMS[item]] is True


@when(parsers.parse("担当が「{name}」に販売許可を有効開始日 {start}・有効期限 {end} で登録する"))
def register_license_period(world, name, start, end):
    post_license(world, world.code(name), valid_from=start, valid_to=end)


@when(parsers.parse("担当が「{name}」に販売許可を許可番号なしで登録する"))
def register_license_without_number(world, name):
    code = world.code(name)
    body = s.license_body()
    del body["license_no"]
    world.act(lambda: world.api(QA).post(f"{s.INST}/{code}/licenses", json=body))


@given(parsers.parse("「{name}」に有効開始日 {start}・有効期限 {end} の販売許可があり、品質保証・薬事の部署の担当がログインしている"))
def license_exists(world, name, start, end):
    s.add_license(world.db, world.code(name), start, end)
    world.api(QA)


@when(parsers.parse("担当が「{name}」に有効開始日 {start}・有効期限 {end} の販売許可を許可番号つきで足す"))
def add_overlapping_license(world, name, start, end):
    post_license(world, world.code(name), valid_from=start, valid_to=end, license_no="架空許可-0002")


@then(parsers.parse("「{name}」の販売許可は {count:d} 件になる"))
def license_count(world, name, count):
    ok(world, 201)
    assert len(s.licenses(world.db, world.code(name))) == count


# ---------------------------------------------------------------- 納品先
@given(parsers.parse("医療機関「{name}」の納品先は{count:d}ある"))
def destinations_given(world, name, count):
    s.add_dests(world.db, count, world.code(name))


@when(parsers.parse("営業事務が「{name}」に納品先を 1 つ足す"))
def add_one_destination(world, name):
    code = world.code(name)
    body = s.dest_body("D000000099")
    world.act(lambda: world.api("営業事務").post(f"{s.INST}/{code}/destinations", json=body))


def destination_count(world):
    return world.db.count("delivery_destination", "institution_code = 'H000000001'")


@then(parsers.re(r"納品先は ?(?P<count>\d+) になる"))
def destinations_become(world, count):
    ok(world, 201)
    assert destination_count(world) == int(count)


@then(parsers.parse("納品先は足せず、エラーのコードは「{code}」になる"))
def destination_refused(world, code):
    assert_error(world.response, 422, code)
    assert destination_count(world) == 40
    assert world.snapshot() == world.before


# ---------------------------------------------------------------- 登録・変更・版
@given(parsers.parse("医療機関コード「{code}」の医療機関がある"))
def institution_with_code(world, code):
    s.add_inst(world.db, code, "架空総合病院")


@when(parsers.parse("営業事務が医療機関コード「{code}」で医療機関を登録する"))
def register_with_code(world, code):
    s.add_billing(world.db, "B000000002")
    body = s.inst_body(code, "B000000002")
    world.act(lambda: world.api("営業事務").post(s.INST, json=body))


@given(parsers.parse("医療機関「{name}」の版は {old:d} で、ほかの経理が締め日区分を直して版が {new:d} になった"))
def institution_moved_on(world, name, old, new):
    code = world.code(name)
    s.set_inst(world.db, code, closing_day_type="20日", version=new, phone_no="00-0000-0001")
    world.read_version = old


@when(parsers.parse("営業事務が版 {version:d} のまま「{name}」の電話番号を直す"))
def change_phone_with_old_version(world, version, name):
    assert version == world.read_version
    # 版 3 の画面は締め日区分が直る前の値（月末）を持つ
    change(world, "営業事務", world.code(name), phone_no="00-0000-0009", closing_day_type="月末", version=version)


@then(parsers.parse("「{name}」の締め日区分は先に直した値のままで、電話番号は変わらない"))
def closing_and_phone_kept(world, name):
    row = s.inst(world.db, world.code(name))
    assert (row["closing_day_type"], row["phone_no"]) == ("20日", "00-0000-0001")


@given(parsers.parse("請求先「{group}」の締め日区分は月末で、医療機関「{name}」が属している"))
def group_with_one(world, group, name):
    s.group_billing(world.db, members=(world.code(name),))


@when(parsers.parse("営業事務が医療機関「{name}」を請求先「{group}」・締め日区分 20 日で登録する"))
def register_into_group(world, name, group):
    body = s.inst_body(INSTITUTION_CODES[name], GROUP, institution_name=name, closing_day_type="20日")
    world.act(lambda: world.api("営業事務").post(s.INST, json=body))


@then(parsers.parse("「{name}」は登録されない"))
def not_registered(world, name):
    assert s.inst(world.db, INSTITUTION_CODES[name]) is None


@given(parsers.parse("請求区分「法人一括」で締め日区分が月末の請求先「{group}」があり、営業事務がログインしている"))
def group_without_members(world, group):
    s.add_billing(world.db, GROUP, "架空医療法人", "法人一括", "月末")
    world.api("営業事務")


@when(parsers.parse("営業事務が請求先「{group}」の医療機関「{name}」を、真偽の項目を選ばずに登録する"))
def register_without_flags(world, group, name):
    body = s.inst_body(INSTITUTION_CODES[name], GROUP, institution_name=name)
    world.act(lambda: world.api("営業事務").post(s.INST, json=body))


@then(parsers.parse("「{name}」が登録され、締め日区分は月末になる"))
def registered_month_end(world, name):
    ok(world, 201)
    row = s.inst(world.db, INSTITUTION_CODES[name])
    assert (row["institution_name"], row["billing_code"], row["closing_day_type"]) == (name, GROUP, "月末")


@then("請求書の郵送の要否、ロット番号の記載の要否、預託在庫、Web 注文、EDI 接続はどれも「いいえ」になる")
def flags_are_false(world):
    row = s.inst(world.db, INSTITUTION_CODES["病院 G3"])
    assert [row[k] for k in ("invoice_mail_required", "lot_on_invoice", "consignment_enabled",
                             "web_order_enabled", "edi_enabled")] == [False] * 5


@given(parsers.parse("締め日区分が月末の請求先「{group}」に医療機関「{name}」が属していて、経理がログインしている"))
def group_one_member_accountant(world, group, name):
    s.group_billing(world.db, members=(world.code(name),))
    world.api("経理")


@then(parsers.parse("「{name}」の締め日区分は月末のままである"))
def closing_stays(world, name):
    if name.startswith("法人"):
        row = s.bill(world.db, GROUP)
    else:
        row = s.inst(world.db, world.code(name))
    assert row["closing_day_type"] == "月末"


@given(parsers.parse("経理が「{name}」の画面を開いた後に、営業事務が「{other}」の電話番号を直した"))
def screen_opened_then_phone_changed(world, name, other):
    code = world.code(name)
    billing = s.inst(world.db, code)["billing_code"]
    s.add_credit(world.db, billing, limit=1000000, version=1)
    world.api("経理")
    world.read_version = 1
    version = s.inst(world.db, code)["version"]
    s.set_inst(world.db, code, phone_no="00-0000-0002", version=version + 1)


@when(parsers.parse("経理が読んだ版の与信限度の行で「{name}」の与信限度額を 3,000,000 円にする"))
def set_credit_with_read_version(world, name):
    put_credit(world, "経理", world.code(name), 3000000, version=world.read_version)


# ---------------------------------------------------------------- 請求区分と結び付き
@given(parsers.parse("請求区分「医療機関ごと」の請求先に「{name}」が属している"))
def single_billing(world, name):
    assert s.inst(world.db, world.code(name))["billing_code"] == "B000000001"


@given("請求区分「法人一括」の請求先に医療機関が 2 つ属している")
def group_two_members(world):
    s.group_billing(world.db, members=(world.code("病院 G1"), world.code("病院 G2")))


@when(parsers.parse("経理が「{name}」の請求先をその請求先にする"))
def link_to_single_billing(world, name):
    change(world, "経理", world.code(name), billing_code="B000000001")


@when("経理がその請求先を「医療機関ごと」に戻す")
def back_to_single(world):
    body = s.bill_change(world.db, GROUP, billing_type="医療機関ごと")
    del body["closing_day_type"]
    world.act(lambda: world.api("経理").put(f"{s.BILL}/{GROUP}", json=body))


@then("請求先の結び付きと請求区分は変わらない")
def links_unchanged(world):
    after = world.snapshot()
    for table, keys in (("medical_institution", ("institution_code", "billing_code")),
                        ("billing_party", ("billing_code", "billing_type"))):
        assert [[r[k] for k in keys] for r in after[table]] == [[r[k] for k in keys] for r in world.before[table]]


@given(parsers.parse("請求先「{group}」に医療機関「{first}」と「{second}」が属していて、経理がログインしている"))
def group_two_accountant(world, group, first, second):
    s.group_billing(world.db, members=(world.code(first), world.code(second)))
    world.api("経理")


@then(parsers.parse("「{name}」の与信限度額も 3,000,000 円になる"))
def credit_shared(world, name):
    ok(world)
    assert credit_of(world, name) == 3000000
    response = world.api("経理").get(f"{s.INST}/{world.code(name)}")
    assert response.status_code == 200, body_text(response)
    limit = response.json()["credit_limit"]
    assert (limit["credit_limit"], limit["billing_code"], limit["shared"]) == (3000000, GROUP, True)


# ---------------------------------------------------------------- 90 日未満の了承
@when(parsers.parse("営業事務が「{name}」の 90 日未満の了承を了承日 {date}・了承者役職「{title}」で登録する"))
def register_consent(world, name, date, title):
    code = world.code(name)
    body = s.consent_body("了承", date, title)
    world.act(lambda: world.api("営業事務").put(f"{s.INST}/{code}/short-expiry-consent", json=body))


@then(parsers.parse("「{name}」の 90 日未満の了承は了承状態「{status}」・了承日 {date}・了承者役職「{title}」になる"))
def consent_is(world, name, status, date, title):
    ok(world)
    rows = s.consents(world.db, world.code(name))
    assert [(r["consent_status"], r["consented_on"], r["consenter_title"]) for r in rows] == [
        (status, s.day(date), title)]


@then("登録者にその営業事務が入る")
def registrant(world):
    rows = s.consents(world.db, "H000000001")
    assert [r["registered_by"] for r in rows] == [world.user_id("営業事務")]


@when(parsers.parse("営業事務が「{name}」の 90 日未満の了承を{lack}で登録する"))
def register_consent_lacking(world, name, lack):
    code = world.code(name)
    body = s.consent_body("了承", "2028-01-10", "薬剤部長")
    del body[{"了承日なし": "consented_on", "了承者役職なし": "consenter_title"}[lack]]
    world.act(lambda: world.api("営業事務").put(f"{s.INST}/{code}/short-expiry-consent", json=body))


# ---------------------------------------------------------------- 請求先
@when("経理が請求区分「法人一括」・締め日区分「月末」の請求先「法人 G」を郵便番号と請求書通知メールアドレスつきで登録する")
def register_group_billing(world):
    body = s.bill_body(GROUP, billing_name="法人 G", invoice_email="seikyu@example.invalid")
    world.act(lambda: world.api("経理").post(s.BILL, json=body))


@then(parsers.parse("請求先「{group}」が登録される"))
def billing_registered(world, group):
    ok(world, 201)
    row = s.bill(world.db, GROUP)
    assert (row["billing_name"], row["billing_type"], row["closing_day_type"], row["postal_code"],
            row["invoice_email"]) == (group, "法人一括", "月末", "000-0000", "seikyu@example.invalid")


@given(parsers.parse("請求区分「法人一括」の請求先「{group}」があり、経理がログインしている"))
def group_billing_only(world, group):
    s.add_billing(world.db, GROUP, "架空医療法人", "法人一括", "月末")
    world.api("経理")


@when(parsers.parse("経理が医療機関「{name}」の請求先を「{group}」にする"))
def link_to_group(world, name, group):
    change(world, "経理", world.code(name), billing_code=GROUP)


@then(parsers.parse("「{name}」の請求先は「{group}」になる"))
def linked_to_group(world, name, group):
    ok(world)
    assert s.inst(world.db, world.code(name))["billing_code"] == GROUP


@given(parsers.parse("請求先コード「{code}」の請求先がある"))
def billing_exists(world, code):
    assert s.bill(world.db, code) is not None


@when(parsers.re("経理が(?P<case>請求先名なしで請求先を登録する|郵便番号なしで請求先を登録する"
                 "|締め日区分なしで法人一括の請求先を登録する|請求書通知メールアドレス「billing@」で請求先を登録する"
                 "|請求先コード「B000000001」で請求先を登録する)"))
def register_bad_billing(world, case):
    body = s.bill_body("B000000064")
    if case.startswith("請求先名"):
        del body["billing_name"]
    elif case.startswith("郵便番号"):
        del body["postal_code"]
    elif case.startswith("締め日区分"):
        del body["closing_day_type"]
    elif case.startswith("請求書通知"):
        body["invoice_email"] = "billing@"
    else:
        body["billing_code"] = "B000000001"
    world.act(lambda: world.api("経理").post(s.BILL, json=body))


@given(parsers.parse("法人で一括の請求先「{group}」の締め日区分は月末で、営業事務がログインしている"))
def group_sales_admin(world, group):
    s.add_billing(world.db, GROUP, "架空医療法人", "法人一括", "月末")
    world.api("営業事務")


@when(parsers.re("(?P<role>営業事務|経理)が「(?P<group>法人 G)」の締め日区分を 20 日にする"))
def change_group_closing(world, role, group):
    change_bill(world, role, GROUP, closing_day_type="20日")


@given(parsers.parse("請求先「{group}」の版は {old:d} で、ほかの経理が直して版が {new:d} になった"))
def billing_moved_on(world, group, old, new):
    s.add_billing(world.db, GROUP, "架空医療法人", "法人一括", "月末", version=new, attention="財務課")
    world.read_version = old


@when(parsers.parse("経理が版 {version:d} のまま「{group}」を直す"))
def change_billing_with_old_version(world, version, group):
    change_bill(world, "経理", GROUP, attention="経理課", version=version)


@then(parsers.parse("「{group}」は先に直した中身のままである"))
def billing_kept(world, group):
    row = s.bill(world.db, GROUP)
    assert (row["attention"], row["version"]) == ("財務課", 2)


@given(parsers.parse("請求先「{group}」の締め日区分は月末で、医療機関「{first}」と「{second}」が属していて、経理がログインしている"))
def group_two_month_end(world, group, first, second):
    s.group_billing(world.db, members=(world.code(first), world.code(second)))
    world.api("経理")


@then(parsers.parse("「{group}」と「{first}」と「{second}」の締め日区分はどれも 20 日になる"))
def all_closing_20(world, group, first, second):
    ok(world)
    assert s.bill(world.db, GROUP)["closing_day_type"] == "20日"
    assert [s.inst(world.db, world.code(n))["closing_day_type"] for n in (first, second)] == ["20日", "20日"]


# ---------------------------------------------------------------- Web 注文と EDI
@given(parsers.parse("医療機関「{name}」があり、情報システム部がログインしている"))
def institution_and_it(world, name):
    world.code(name)
    world.api("情報システム部")


@when(parsers.re("情報システム部が" + HOSPITAL + "の(?P<item>.+)を直す"))
def it_changes(world, name, item):
    over = {"Web 注文可否": {"web_order_enabled": True}, "EDI 接続有無": {"edi_enabled": True},
            "EDI 取引先コード": {"edi_partner_code": "EDI-002"}, "電話番号": {"phone_no": "00-0000-0009"}}[item]
    world.over = over
    change(world, "情報システム部", world.code(name), **over)


@then("保存される")
def saved(world):
    ok(world)
    row = s.inst(world.db, "H000000001")
    assert {k: row[k] for k in world.over} == world.over
    assert row["version"] == 2


@then(parsers.parse("変わらず、エラーのコードは「{code}」になる"))
def unchanged_with_code(world, code):
    error_code(world, code)


@given(parsers.parse("「{name}」の EDI 取引先コードは「{partner}」で、営業事務がログインしている"))
def partner_code_taken(world, name, partner):
    s.set_inst(world.db, world.code(name), edi_partner_code=partner)
    world.api("営業事務")


@when(parsers.parse("営業事務が「{name}」の EDI 取引先コードを「{partner}」にする"))
def set_partner_code(world, name, partner):
    change(world, "営業事務", world.code(name), edi_partner_code=partner)
