"""specs/features/sales/access.feature の @api のシナリオ（この周の API だけで確かめられる分）。

後の feature の業務の処理が成功しないと成り立たないシナリオは結び付けていない（実装の周で足す）。
権限の確認（401・403・PASSWORD_CHANGE_REQUIRED）は API の入口で返る約束なので、題材が受注でも結び付ける。
"""
from __future__ import annotations

import csv
import datetime as dt
import email
import io
import re

from pytest_bdd import given, parsers, scenario, then, when

from support import assert_error, assert_ok, body_text, register_contact, register_employee, reset_token, user_path

FEATURE = "sales/access.feature"
USERS = "/api/internal/users"
LOGS = "/api/internal/operation-logs"
RESET = "/api/auth/password-reset"
CONFIRM = "/api/auth/password-reset/confirm"
CHANGE = "/api/auth/password"
NEW_PASSWORD = "kumo-yama-24"
OTHER_PASSWORD = "umi-kawa-2028"
WRONG = "000000-wrong"
ROLE_CODES = {"営業事務": "SALES_ADMIN", "経理": "ACCOUNTING"}
NAME = r"「(?P<name>(?:社員|担当者) [A-Z]\d)」"


# ---------------------------------------------------------------- 結び付け
@scenario(FEATURE, "止めた利用者はログインできない")
def test_止めた利用者はログインできない():
    pass


@scenario(FEATURE, "退職の連絡を受けて情報システム部が社員を退職にすると、利用者も止まりその日のうちにログインできなくなる")
def test_退職にすると利用者も止まる():
    pass


@scenario(FEATURE, "退職のままの利用者は再開できない")
def test_退職のままの利用者は再開できない():
    pass


@scenario(FEATURE, "手元のログインは、誤ったコードも登録の無いログイン ID も同じに返す")
def test_手元のログインの失敗は同じに返す():
    pass


@scenario(FEATURE, "登録の無いログイン ID の失敗も、入力されたログイン ID を操作記録に残す")
def test_登録の無いログインIDの失敗を記録する():
    pass


@scenario(FEATURE, "止めた利用者でも、確認コードが誤っていれば停止の案内を出さない")
def test_誤ったコードでは停止の案内を出さない():
    pass


@scenario(FEATURE, "情報システム部が利用者に役割を割り当てる")
def test_役割を割り当てる():
    pass


@scenario(FEATURE, "情報システム部でない利用者は役割を割り当てられない")
def test_情報システム部でないと割り当てられない():
    pass


@scenario(FEATURE, "利用者区分に合わない役割は付けられない")
def test_区分に合わない役割は付けられない():
    pass


@scenario(FEATURE, "同じログイン ID の利用者は 2 度登録できない")
def test_同じログインIDは登録できない():
    pass


@scenario(FEATURE, "ほかの人が先に直した利用者を古い版で止めると衝突になる")
def test_古い版で止めると衝突():
    pass


@scenario(FEATURE, "医療機関の画面のログインで社内の API を呼ぶと、ログインしていない扱いになる")
def test_医療機関のログインで社内のAPIは未ログイン():
    pass


@scenario(FEATURE, "役割に無い操作はできない")
def test_役割に無い操作はできない():
    pass


@scenario(FEATURE, "役割は決まった 15 個から選ぶ")
def test_役割は15個():
    pass


@scenario(FEATURE, "登録した利用者の初めのパスワードは仮のパスワードになる")
def test_初めのパスワードは仮():
    pass


@scenario(FEATURE, "役割を外すと本人のセッションが切れ、外した役割の操作はすぐ使えなくなる")
def test_役割を外すとセッションが切れる():
    pass


@scenario(FEATURE, "認証の仕組みがパスワードを持つ利用者は、メールアドレスが無いと登録できない")
def test_メールが無いと登録できない():
    pass


@scenario(FEATURE, "預託営業は受注を見られない")
def test_預託営業は受注を見られない():
    pass


@scenario(FEATURE, "医療機関担当者のメールアドレスを変えると、古い宛先の再設定のリンクは使えなくなる")
def test_メール変更で再設定のリンクは無効():
    pass


@scenario(FEATURE, "医療機関担当者のメールアドレスを変えると、使っていない仮のパスワードは使えなくなる")
def test_メール変更で仮のパスワードは無効():
    pass


@scenario(FEATURE, "社員の所属営業所を変えると、本人のログインが切れる")
def test_所属営業所を変えるとログインが切れる():
    pass


@scenario(FEATURE, "操作記録は画面では 1,000 件まで、CSV では 100,000 行まで出す")
def test_操作記録の件数の上限():
    pass


@scenario(FEATURE, "操作記録は情報システム部と内部監査の担当だけが見られる")
def test_操作記録を見られる役割():
    pass


@scenario(FEATURE, "権限が無くて止めた操作は、結果「拒否」で操作記録に残る")
def test_拒否は操作記録に残る():
    pass


@scenario(FEATURE, "操作記録を結果「拒否」で探すと、入力されたログイン ID も分かる")
def test_拒否で探す():
    pass


@scenario(FEATURE, "参照の記録を書けないときは、個人情報を返さない")
def test_参照の記録を書けないと返さない():
    pass


@scenario(FEATURE, "操作記録の CSV は、式に読める文字で始まる値を無害にする")
def test_CSVの無害化():
    pass


@scenario(FEATURE, "再設定の申込には、ログイン ID の登録の有無にかかわらず同じ案内を返す")
def test_再設定の申込は同じ案内():
    pass


@scenario(FEATURE, "再設定のリンクは 30 分で切れる")
def test_再設定のリンクは30分():
    pass


@scenario(FEATURE, "再設定のリンクは 1 回しか使えない")
def test_再設定のリンクは1回():
    pass


@scenario(FEATURE, "再設定の案内は 1 時間に 5 通まで送り、超えても同じ案内を返す")
def test_再設定の案内は1時間に5通():
    pass


@scenario(FEATURE, "決まりに合うパスワードだけを登録する")
def test_決まりに合うパスワードだけ():
    pass


@scenario(FEATURE, "パスワードを変えると本人のほかのセッションが切れる")
def test_変更でほかのセッションが切れる():
    pass


@scenario(FEATURE, "今のパスワードが違うと変えない")
def test_今のパスワードが違う():
    pass


@scenario(FEATURE, "仮のパスワードのままでは、ほかの画面と操作を使えない")
def test_仮のままでは使えない():
    pass


@scenario(FEATURE, "仮のパスワードを変えると役割の画面を使える")
def test_仮を変えると使える():
    pass


@scenario(FEATURE, "仮のパスワードは情報システム部だけが、利用中の利用者に発行する")
def test_仮の発行の権限():
    pass


@scenario(FEATURE, "登録の無いログイン ID の再設定の申込も操作記録に残す")
def test_登録の無いIDの申込を記録():
    pass


@scenario(FEATURE, "メールアドレスの無い利用者の再設定の申込は、同じ案内を返して送らない")
def test_メールの無い利用者の申込():
    pass


@scenario(FEATURE, "メールアドレスの無い利用者には仮のパスワードを発行できない")
def test_メールの無い利用者には発行できない():
    pass


@scenario(FEATURE, "仮のパスワードのままで使えるのは、変更、自分の情報、ログアウト、ヘルプだけ")
def test_仮のままで使える口():
    pass


@scenario(FEATURE, "認証の仕組みに頼んで失敗したら、仮のパスワードの発行を全部戻す")
def test_認証の失敗は発行を戻す():
    pass


@scenario(FEATURE, "仮のパスワードは発行から 7 日で使えなくなる")
def test_仮は7日():
    pass


@scenario(FEATURE, "今のパスワードを続けて 5 回誤るとロックする")
def test_今のパスワードの誤りでロック():
    pass


@scenario(FEATURE, "続けて 5 回失敗した利用者は、正しいパスワードでもログインできない")
def test_5回失敗でロック():
    pass


@scenario(FEATURE, "ログインに成功すると失敗の回数は数え直す")
def test_成功で数え直す():
    pass


@scenario(FEATURE, "止めた利用者は 15 分たつと戻る")
def test_15分で戻る():
    pass


@scenario(FEATURE, "情報システム部がロックを解除すると、すぐログインできる")
def test_解除ですぐログイン():
    pass


@scenario(FEATURE, "情報システム部でない利用者はロックを解除できない")
def test_情報システム部でないと解除できない():
    pass


@scenario(FEATURE, "止まっている利用者がパスワードを再設定すると、失敗の回数とロックが戻る")
def test_再設定でロックが戻る():
    pass


# ---------------------------------------------------------------- 補助
def pass_time(world, text):
    """「29 分 59 秒」「6 日 23 時間 59 分」「ちょうど 7 日」の分だけ時計を進める。"""
    units = {"日": "days", "時間": "hours", "分": "minutes", "秒": "seconds"}
    found = {units[u]: int(n) for n, u in re.findall(r"(\d+) *(日|時間|分|秒)", text)}
    assert found, text
    world.env.clock.advance(**found)


def mail_bodies(world) -> list[str]:
    """手元のメールの本文だけ（符号化を解く）。古い順。"""
    files = sorted((p for p in world.env.mail_dir.rglob("*") if p.is_file()),
                   key=lambda p: (p.stat().st_mtime_ns, p.name))
    bodies = []
    for path in files:
        raw = path.read_bytes()
        message = email.message_from_bytes(raw)
        if not message.keys():
            bodies.append(raw.decode("utf-8", errors="replace"))
            continue
        parts = [p.get_payload(decode=True).decode(p.get_content_charset() or "utf-8", errors="replace")
                 for p in message.walk() if not p.is_multipart() and p.get_payload(decode=True)]
        bodies.append("\n".join(parts))
    return bodies


def mailed_password(world) -> str:
    """最後の案内の本文から仮のパスワードを読む。

    本文の「パスワード」の語の後で最初に現れる、12〜64 字の英数記号（URL とメールアドレスを除く）を仮のパスワードとする。
    """
    body = mail_bodies(world)[-1]
    start = body.find("パスワード")
    assert start >= 0, "案内の本文に「パスワード」の語が無い: " + body
    for token in re.findall(r"[\x21-\x7e]+", body[start:]):
        if 12 <= len(token) <= 64 and "://" not in token and "@" not in token:
            return token
    raise AssertionError("案内の本文に仮のパスワードが読めない: " + body)


def issue_temporary(world, name):
    """情報システム部が API-105 で仮のパスワードを発行し、案内のメールから読む。"""
    user = world.who(name)
    before = len(world.env.mails())
    assert_ok(world.api("情報システム部").post(user_path(user.user_id, "temporary-password"),
                                        json={"version": world.version(name)}))
    assert len(world.env.mails()) == before + 1
    world.data.temporary = mailed_password(world)


def login_temporary(world, name):
    caller, response = world.try_login(name, world.data.temporary)
    world.data.login_response = response
    assert_ok(response)
    world.callers[name] = caller


def request_reset(world, login_id):
    return world.env.client().post(RESET, json={"login_id": login_id})


def requested_token(world, name):
    assert_ok(request_reset(world, world.who(name).login_id), 202)
    world.data.token = reset_token(world.env.mails()[-1])


def confirm(world, password):
    return world.env.client("医療機関担当者").post(CONFIRM, json={"token": world.data.token, "new_password": password})


def change(caller, current, new):
    return caller.post(CHANGE, json={"current_password": current, "new_password": new})


def assert_done(response):
    assert response.status_code in (200, 204), (response.status_code, body_text(response))


def fail_logins(world, times, name):
    for _ in range(times):
        _, response = world.try_login(name, WRONG)
        assert response.status_code in (401, 423), (response.status_code, body_text(response))


def assert_can_login(world, name, password=None):
    _, response = world.try_login(name, password)
    assert_ok(response)


def assert_code(response, code):
    assert response.status_code >= 400, (response.status_code, body_text(response))
    assert response.json().get("code") == code, body_text(response)


def me_path(world, name):
    return "/api/portal/me" if world.who(name).user_type == "医療機関担当者" else "/api/internal/me"


def post_order(caller):
    return caller.post("/api/internal/orders", json={"institution_code": "H000000001", "lines": []})


def approve_contract(caller):
    return caller.post("/api/internal/contract-prices/H000000001/P0000001/2028-04-01/approve", json={"version": 1})


def suspend_in_db(world, name):
    world.db.execute("UPDATE app_user SET user_status = '停止', suspended_on = %s WHERE user_id = %s",
                     [dt.date(2028, 1, 11), world.who(name).user_id])


def search_logs(world, role, **params):
    params.setdefault("operated_at_from", "2028-01-12T00:00:00+09:00")
    params.setdefault("operated_at_to", "2028-01-12T23:59:59+09:00")
    return world.api(role).get(LOGS, params=params)


def csv_rows(response) -> list[list[str]]:
    assert response.status_code == 200, (response.status_code, body_text(response))
    assert "text/csv" in response.headers["content-type"]
    return [row for row in csv.reader(io.StringIO(response.content.decode("utf-8-sig"))) if row]


# ---------------------------------------------------------------- 前提
@given("手元の代わりの認証の部品を使っていて、ログイン ID「user-h1」は利用中で、「user-none」の利用者はいない")
@given("ログイン ID「user-h1」は利用中の利用者で、ログイン ID「user-none」の利用者はいない")
def _h1_and_none(world):
    assert world.db.user_by_login("user-h1")["user_status"] == "利用中"
    assert world.db.user_by_login("user-none") is None


@given("ログイン ID「user-none」の利用者はいない")
def _no_user_none(world):
    assert world.db.user_by_login("user-none") is None


@given(parsers.re(r"(手元の代わりの認証の部品を使っていて、)?営業事務" + NAME + r"の利用状態は「停止」である"))
def _suspended(world, name):
    suspend_in_db(world, name)


@given(parsers.re(NAME + r"の在籍状態は「退職」で利用状態は「停止」であり、情報システム部がログインしている"))
def _retired(world, name):
    world.db.execute("UPDATE employee SET employment_status = '退職', retired_on = %s WHERE employee_no = %s",
                     [dt.date(2028, 1, 11), world.who(name).employee_no])
    suspend_in_db(world, name)
    world.login("情報システム部")


@given(parsers.re(r"営業事務" + NAME + r"がログインしている"))
def _named_clerk_logged_in(world, name):
    world.login(name)


@given(parsers.re(r"(?P<role>情報システム部|営業事務|営業|物流の担当|経理|内部監査の担当)がログインしている"))
def _role_logged_in(world, role):
    world.login(role)


@given("手元の代わりの認証の部品を使っていて、情報システム部がログインしている")
def _it_logged_in_stub(world):
    world.login("情報システム部")


@given(parsers.re(r"社内の利用者" + NAME + r"がいる"))
def _employee_exists(world, name):
    assert world.db.user(world.who(name).user_id)["user_type"] == "社員"


@given(parsers.re(r"「病院 A」の医療機関担当者" + NAME + r"がいる"))
def _contact_exists(world, name):
    assert world.db.user(world.who(name).user_id)["user_type"] == "医療機関担当者"


@given("ログイン ID「user-e1」の利用者がいる")
def _e1_exists(world):
    assert world.db.user_by_login("user-e1") is not None


@given(parsers.re(r"利用者" + NAME + r"の版は 1 で、ほかの情報システム部の担当が役割を直して版が 2 になった"))
def _updated_by_other(world, name):
    assert world.version(name) == 1
    other = world.env.login(world.who("情報システム部"))
    assert_ok(other.put(user_path(world.who(name).user_id, "roles"),
                        json={"version": 1, "role_codes": ["ACCOUNTING"]}))
    assert world.version(name) == 2


@given("「病院 A」の医療機関担当者がログインしている")
def _portal_logged_in(world):
    world.login("担当者 H1")


@given("情報システム部が医療機関担当者「担当者 H2」をメールアドレスつきで登録した")
def _registered_h2(world):
    body = register_contact("h2@example.test", name="架空 二郎")
    assert_ok(world.api("情報システム部").post(USERS, json=body), 201)
    args, _ = world.env.spy.called("create_account")[-1]
    row = world.db.user_by_login("h2@example.test")
    world.people["担当者 H2"] = type(world.who("担当者 H1"))(
        user_id=row["user_id"], login_id="h2@example.test", user_type="医療機関担当者", code=args[2])


@given(parsers.re(NAME + r"は役割「営業事務」と「経理」でログインしていて、情報システム部もログインしている"))
def _e7_logged_in(world, name):
    world.login(name)
    world.login("情報システム部")


@given(parsers.re(r"預託営業の役割だけの" + NAME + r"がログインしている"))
def _consignment_sales(world, name):
    assert world.db.roles_of(world.who(name).user_id) == ["CONSIGNMENT_SALES"]
    world.login(name)


@given(parsers.re(NAME + r"に再設定のリンクを送り、まだ使われていない"))
def _reset_link_sent(world, name):
    world.data.old_email = world.who(name).email
    requested_token(world, name)


@given(parsers.re(NAME + r"に仮のパスワードを発行し、まだ使われていない"))
def _temporary_issued(world, name):
    issue_temporary(world, name)


@given(parsers.re(r"営業所長" + NAME + r"が「東営業所」の所属でログインしていて、情報システム部もログインしている"))
def _manager_logged_in(world, name):
    assert world.db.scalar("SELECT office_code FROM employee WHERE employee_no = %s",
                           [world.who(name).employee_no]) == "S01"
    world.login(name)
    world.login("情報システム部")


@given(parsers.re(r"条件に合う操作記録が(?P<count>[\d,]+)行ある"))
def _log_rows(world, count):
    world.db.execute(
        "INSERT INTO operation_log (user_id, operated_at, operation_type, function_id, target_table, target_key, "
        "result, created_by, created_program, updated_by, updated_program) "
        "SELECT %s, timestamptz '2028-01-12 08:00:00+09', '登録', 'FN-042', 'app_user', 'T-LIMIT', '成功', "
        "'BATCH', 'TEST', 'BATCH', 'TEST' FROM generate_series(1, %s)",
        [world.who("社員 E5").user_id, int(count.replace(",", ""))])


@given("ログインに成功した記録と、登録の無いログイン ID「user-none」で失敗した記録があり、情報システム部がログインしている")
def _success_and_failure(world):
    world.login("情報システム部")
    response = world.env.local_login(world.env.client(), "user-none", WRONG)
    assert_error(response, 401, "LOGIN_FAILED")


@given("情報システム部がログインしていて、操作記録を書けない状態である")
def _log_broken(world):
    world.login("情報システム部")
    world.db.break_operation_log()


@given("入力されたログイン ID「=1+1」の失敗の記録があり、情報システム部がログインしている")
def _formula_login(world):
    assert_error(world.env.local_login(world.env.client(), "=1+1", WRONG), 401, "LOGIN_FAILED")
    world.login("情報システム部")


@given(parsers.re(NAME + r"が再設定を申し込み、リンクの案内が送られてから(?P<passed>.+)経った"))
def _reset_requested_and_passed(world, name, passed):
    requested_token(world, name)
    pass_time(world, passed)


@given(parsers.re(NAME + r"がリンクから新しいパスワードを設定した"))
def _reset_used(world, name):
    requested_token(world, name)
    assert_done(confirm(world, NEW_PASSWORD))


@given(parsers.re(r"ログイン ID「user-h1」は利用中の利用者で、この 1 時間に再設定の案内を(?P<sent>\d+)通送った"))
def _sent_times(world, sent):
    before = len(world.env.mails())
    for _ in range(int(sent)):
        assert_ok(request_reset(world, "user-h1"), 202)
        world.env.clock.advance(minutes=1)
    assert len(world.env.mails()) == before + int(sent)


@given(parsers.re(r"ログイン ID「user-h1」の利用者がログインしていて、今のパスワードは「(?P<password>[^」]+)」である"))
def _current_password(world, password):
    caller = world.login("担当者 H1")
    assert_done(change(caller, world.who("担当者 H1").code, password))
    world.data.current = password


@given(parsers.re(NAME + r"が端末 1 と端末 2 でログインしている"))
def _two_devices(world, name):
    world.data.name = name
    world.data.first = world.env.login(world.who(name))
    world.data.second = world.env.login(world.who(name))


@given(parsers.re(NAME + r"がログインしている"))
def _named_logged_in(world, name):
    world.data.name = name
    world.login(name)


@given(parsers.re(r"情報システム部が" + NAME + r"に仮のパスワードを発行し、本人へメールで案内した"))
def _issued_and_mailed(world, name):
    issue_temporary(world, name)


@given(parsers.re(NAME + r"が仮のパスワードでログインした"))
def _logged_in_with_temporary(world, name):
    login_temporary(world, name)


@given(parsers.re(NAME + r"が仮のパスワードでログインしている"))
def _logged_in_with_issued_temporary(world, name):
    issue_temporary(world, name)
    login_temporary(world, name)


@given(parsers.re(r"利用中の利用者" + NAME + r"にはメールアドレスが無(い|く、情報システム部がログインしている)"))
def _no_email(world, name):
    world.db.execute("UPDATE employee SET email = NULL WHERE employee_no = %s", [world.who(name).employee_no])
    world.login("情報システム部")


@given(parsers.re(r"利用中の利用者" + NAME + r"がログインしていて、認証の仕組みは失敗する状態である"))
def _provider_fails(world, name):
    world.login(name)
    world.data.version = world.version(name)
    world.env.spy.fail("issue_temporary_password")


@given(parsers.re(r"情報システム部が" + NAME + r"に仮のパスワードを発行してから(?P<passed>.+)たった"))
def _issued_and_passed(world, name, passed):
    issue_temporary(world, name)
    pass_time(world, passed)


@given(parsers.re(r"ログインしている" + NAME + r"が、パスワードの変更で今のパスワードを続けて(?P<times>\d+)回誤った"))
def _wrong_current_times(world, name, times):
    world.data.other_device = world.env.login(world.who(name))
    caller = world.login(name)
    for _ in range(int(times)):
        assert_code(change(caller, WRONG, NEW_PASSWORD), "CURRENT_PASSWORD_MISMATCH")


@given(parsers.re(r"利用中の" + NAME + r"が、続けて(?P<times>\d+)回ログインに失敗した"))
def _failed_times(world, name, times):
    fail_logins(world, int(times), name)


@given(parsers.re(NAME + r"が続けて 4 回失敗した後に正しいパスワードでログインし、ログアウトしてから 1 回失敗した"))
def _fail_success_fail(world, name):
    fail_logins(world, 4, name)
    caller = world.login(name)
    assert_done(caller.post("/api/portal/auth/logout", json={"reason": "操作"}))
    fail_logins(world, 1, name)


@given(parsers.re(NAME + r"が続けて 5 回失敗して止まってから(?P<passed>.+)経った"))
def _locked_and_passed(world, name, passed):
    fail_logins(world, 5, name)
    pass_time(world, passed)


@given(parsers.re(NAME + r"が止まっていて、(?P<role>情報システム部|営業事務)がログインしている"))
def _locked(world, name, role):
    fail_logins(world, 5, name)
    _, response = world.try_login(name)
    assert_error(response, 423, "ACCOUNT_LOCKED")
    world.login(role)


@given(parsers.re(NAME + r"が続けて 5 回失敗して止まり、再設定のリンクから新しいパスワードを設定した"))
def _locked_then_reset(world, name):
    fail_logins(world, 5, name)
    requested_token(world, name)
    assert_done(confirm(world, NEW_PASSWORD))


# ---------------------------------------------------------------- もし
@when(parsers.re(NAME + r"が正しい確認コードでログインする"))
def _login_right(world, name):
    _, world.response = world.try_login(name)


@when(parsers.re(NAME + r"が誤った確認コードでログインする"))
def _login_wrong(world, name):
    _, world.response = world.try_login(name, WRONG)


@when(parsers.re(r"ログイン ID「(?P<login_id>[^」]+)」と誤った確認コードでログインする"))
def _login_id_wrong(world, login_id):
    world.response = world.env.local_login(world.env.client(), login_id, WRONG)


@when(parsers.re(r"ログイン ID「(?P<login_id>[^」]+)」でログインに失敗する"))
def _login_id_fails(world, login_id):
    world.response = world.env.local_login(world.env.client(), login_id, WRONG)
    assert_error(world.response, 401, "LOGIN_FAILED")


@when(parsers.re(r"情報システム部が (?P<day>\S+) に" + NAME + r"の在籍状態を「退職」・退職日 (?P<retired>\S+) にする"))
def _retire(world, day, name, retired):
    assert world.env.clock.now.date().isoformat() == day
    assert_ok(world.api("情報システム部").put(
        user_path(world.who(name).user_id),
        json={"version": world.version(name), "employee": {"employment_status": "退職", "retired_on": retired}}))


@when(parsers.re(r"情報システム部が" + NAME + r"を再開する"))
def _resume(world, name):
    world.response = world.api("情報システム部").post(user_path(world.who(name).user_id, "resume"),
                                              json={"version": world.version(name)})


@when(parsers.re(r"(?P<role>情報システム部|営業事務)が" + NAME + r"に役割「(?P<role_name>[^」]+)」を割り当てる"))
def _assign(world, role, name, role_name):
    world.response = world.api(role).put(user_path(world.who(name).user_id, "roles"),
                                         json={"version": world.version(name), "role_codes": [ROLE_CODES[role_name]]})


@when("情報システム部がログイン ID「user-e1」で利用者を登録する")
def _register_duplicate(world):
    body = register_employee("E000000090", "user-e1", email="e90@example.invalid")
    world.response = world.api("情報システム部").post(USERS, json=body)


@when(parsers.re(r"情報システム部が版 1 のまま" + NAME + r"を止める"))
def _suspend_old_version(world, name):
    world.response = world.api("情報システム部").post(user_path(world.who(name).user_id, "suspend"),
                                              json={"version": 1, "suspended_on": "2028-01-12"})


@when("医療機関担当者が社内の受注登録の API を呼ぶ")
def _portal_calls_internal(world):
    world.response = post_order(world.api("担当者 H1"))


@when("物流の担当が受注を登録する")
def _logistics_orders(world):
    world.response = post_order(world.api("物流の担当"))


@when("営業が保留の受注を承認する")
def _sales_approves(world):
    world.response = world.api("営業").post("/api/internal/orders/J00000000001/approve", json={"version": 1})


@when("営業事務が契約単価を承認する")
def _clerk_approves_price(world):
    world.response = approve_contract(world.api("営業事務"))


@when("情報システム部が役割の一覧を取得する")
def _roles(world):
    world.data.roles = assert_ok(world.api("情報システム部").get("/api/internal/roles"))["items"]


@when(parsers.re(NAME + r"が初めのパスワードでログインして、注文の画面を開く"))
def _first_password_order(world, name):
    caller, response = world.try_login(name)
    assert_ok(response)
    world.response = caller.get("/api/portal/orders")


@when(parsers.re(r"情報システム部が" + NAME + r"の役割を「経理」だけにする"))
def _only_accounting(world, name):
    assert_ok(world.api("情報システム部").put(user_path(world.who(name).user_id, "roles"),
                                       json={"version": world.version(name), "role_codes": ["ACCOUNTING"]}))


@when(parsers.re(r"情報システム部が(?P<kind>医療機関担当者|社内の利用者)をメールアドレスなしで登録する"))
def _register_without_email(world, kind):
    world.data.users_before = world.db.count("app_user")
    if kind == "医療機関担当者":
        body = register_contact("h3", email=None)
    else:
        body = register_employee("E000000091", "e91", email=None)
    world.response = world.api("情報システム部").post(USERS, json=body)


@when(parsers.re(NAME + r"が受注の一覧を出す"))
def _order_list(world, name):
    world.response = world.api(name).get("/api/internal/orders")


@when(parsers.re(r"情報システム部が" + NAME + r"のメールアドレスを変える"))
def _change_email(world, name):
    world.data.mails_before = len(world.env.mails())
    assert_ok(world.api("情報システム部").put(
        user_path(world.who(name).user_id),
        json={"version": world.version(name), "contact": {"email": "changed@example.test"}}))


@when(parsers.re(r"情報システム部が" + NAME + r"の所属営業所を「西営業所」に変える"))
def _change_office(world, name):
    assert_ok(world.api("情報システム部").put(
        user_path(world.who(name).user_id),
        json={"version": world.version(name), "employee": {"office_code": "S02"}}))


@when(parsers.re(r"情報システム部がその条件の操作記録を(?P<how>画面に出す|CSV で出す)"))
def _search_limit(world, how):
    params = {"target_key": "T-LIMIT"}
    if how == "CSV で出す":
        params["format"] = "csv"
    world.response = search_logs(world, "情報システム部", **params)


@when(parsers.re(r"(?P<role>情報システム部|内部監査の担当|経理)が利用者" + NAME + r"の 2028-01-12 の操作記録を探す"))
def _search_e5(world, role, name):
    world.login(name)
    world.response = search_logs(world, role, user_id=world.who(name).user_id)


@when(parsers.re(NAME + r"が契約単価を承認して、エラーのコードが「FORBIDDEN」になる"))
def _named_approves(world, name):
    assert_error(approve_contract(world.api(name)), 403, "FORBIDDEN")


@when("情報システム部が操作記録を結果「拒否」で探す")
def _search_denied(world):
    world.response = search_logs(world, "情報システム部", result="拒否")


@when(parsers.re(r"情報システム部が利用者" + NAME + r"を照会する"))
def _view_user(world, name):
    world.response = world.api("情報システム部").get(user_path(world.who(name).user_id))


@when("情報システム部が操作記録を CSV で出す")
def _export_logs(world):
    world.response = search_logs(world, "情報システム部", format="csv")


@when(parsers.re(r"ログインしていない人がログイン ID「(?P<login_id>[^」]+)」で再設定を申し込む"))
def _request_by_id(world, login_id):
    world.data.mails_before = len(world.env.mails())
    world.response = request_reset(world, login_id)


@when(parsers.re(r"ログインしていない人が" + NAME + r"のログイン ID で再設定を申し込む"))
def _request_by_name(world, name):
    world.data.mails_before = len(world.env.mails())
    world.data.logs_before = world.db.count("operation_log")
    world.data.name = name
    world.response = request_reset(world, world.who(name).login_id)


@when("そのリンクから決まりに合う新しいパスワードを設定する")
def _confirm_link(world):
    world.response = confirm(world, NEW_PASSWORD)


@when("同じリンクからもう一度別のパスワードを設定する")
def _confirm_again(world):
    world.response = confirm(world, OTHER_PASSWORD)


@when(parsers.re(r"今のパスワードを入れて、(?P<kind>.+)に変える"))
def _change_to(world, kind):
    letters = "qzxwvjkmpltr" * 6
    lengths = re.fullmatch(r"英小文字だけの (\d+) 文字", kind)
    if lengths:
        new = letters[:int(lengths.group(1))]
        assert len(new) == int(lengths.group(1))
    else:
        new = {"よく使われるパスワードの一覧にあるもの": "password1234",
               "ログイン ID「user-h1」を含むもの": "kumo-user-h1-yama",
               "今と同じ「kaede-hibari-31」": "kaede-hibari-31"}[kind]
    world.data.new = new
    world.response = change(world.api("担当者 H1"), world.data.current, new)


@when("端末 1 で今のパスワードと新しいパスワードを入れて変える")
def _change_on_first(world):
    assert_done(change(world.data.first, world.who(world.data.name).code, NEW_PASSWORD))


@when("今のパスワードを誤って入れて新しいパスワードに変える")
def _change_wrong_current(world):
    world.response = change(world.api(world.data.name), WRONG, NEW_PASSWORD)


@when(parsers.re(NAME + r"が注文の画面を開く"))
def _open_order(world, name):
    world.response = world.api(name).get("/api/portal/orders")


@when(parsers.re(NAME + r"が決まりに合う新しいパスワードに変える"))
def _change_from_temporary(world, name):
    assert_done(change(world.api(name), world.data.temporary, NEW_PASSWORD))


@when(parsers.re(r"(?P<role>情報システム部|営業事務)が(?P<target>利用中の利用者|停止した利用者)" + NAME
                 + r"に仮のパスワードを発行する"))
def _issue_by_role(world, role, target, name):
    if target == "停止した利用者":
        suspend_in_db(world, name)
    world.data.name = name
    world.data.mails_before = len(world.env.mails())
    world.response = world.api(role).post(user_path(world.who(name).user_id, "temporary-password"),
                                          json={"version": world.version(name)})


@when(parsers.re(r"情報システム部が" + NAME + r"に仮のパスワードを発行する"))
def _issue(world, name):
    world.response = world.api("情報システム部").post(user_path(world.who(name).user_id, "temporary-password"),
                                              json={"version": world.version(name)})


@when(parsers.re(NAME + r"が(?P<operation>自分の情報を取得する|ログアウトする|ヘルプを開く|注文の一覧を取得する)"))
def _operation_with_temporary(world, name, operation):
    caller = world.api(name)
    if operation == "自分の情報を取得する":
        world.response = caller.get("/api/portal/me")
    elif operation == "ログアウトする":
        world.response = caller.post("/api/portal/auth/logout", json={"reason": "操作"})
    elif operation == "ヘルプを開く":
        world.response = caller.get("/api/help")
    else:
        world.response = caller.get("/api/portal/orders")


@when(parsers.re(NAME + r"が仮のパスワードでログインする"))
def _login_with_temporary(world, name):
    _, world.response = world.try_login(name, world.data.temporary)


@when(parsers.re(NAME + r"が今のパスワードをもう一度誤って変更する"))
def _wrong_current_again(world, name):
    world.response = change(world.api(name), WRONG, NEW_PASSWORD)


@when(parsers.re(NAME + r"が正しいパスワードでログインする"))
def _login_with_password(world, name):
    _, world.response = world.try_login(name)


@when(parsers.re(NAME + r"が新しいパスワードでログインする"))
def _login_with_new(world, name):
    _, world.response = world.try_login(name, NEW_PASSWORD)


@when(parsers.re(r"(?P<role>情報システム部|営業事務)が" + NAME + r"のロックを解除する"))
def _unlock(world, role, name):
    world.response = world.api(role).post(user_path(world.who(name).user_id, "unlock"),
                                          json={"version": world.version(name)})


# ---------------------------------------------------------------- ならば
@then(parsers.re(r"エラーのコードは「(?P<code>[A-Z_]+)」になる"))
def _error_code(world, code):
    assert_code(world.response, code)


@then(parsers.re(r"メッセージは「(?P<message>[^」]+)」になる"))
def _error_message(world, message):
    assert message in body_text(world.response), body_text(world.response)


@then(parsers.re(NAME + r"の利用状態は「停止」(になる|のままである)"))
def _status_suspended(world, name):
    assert world.db.user(world.who(name).user_id)["user_status"] == "停止"


@then(parsers.re(NAME + r"の次の操作はエラーのコード「UNAUTHENTICATED」になる"))
def _next_operation_401(world, name):
    assert_error(world.callers[name].get(me_path(world, name)), 401, "UNAUTHENTICATED")


@then("利用者が空で、入力されたログイン ID「user-none」の操作記録が残る")
def _anonymous_log(world):
    rows = [r for r in world.db.logs() if r["login_id_input"] == "user-none"]
    assert len(rows) == 1, rows
    assert rows[0]["user_id"] is None


@then(parsers.re(NAME + r"は営業事務の役割で使える画面を使える"))
def _can_use_clerk_screens(world, name):
    assert_ok(world.response)
    assert world.db.roles_of(world.who(name).user_id) == ["SALES_ADMIN"]
    caller = world.env.login(world.who(name))
    me = assert_ok(caller.get("/api/internal/me"))
    assert me["roles"] == ["SALES_ADMIN"]
    assert {"SC-01", "SC-16"} <= set(me["screens"]), me["screens"]
    assert not {"SC-09", "SC-22"} & set(me["screens"]), me["screens"]
    response = caller.get("/api/internal/order-requests")
    assert response.status_code not in (401, 403), body_text(response)


@then("結果「拒否」の操作記録は残らない")
def _no_denied_log(world):
    assert world.db.logs(result="拒否") == []


def _assert_roles(world, user_type, names, count):
    got = [r["role_name"] for r in world.data.roles if r["user_type"] == user_type]
    assert len(got) == count, got
    # 役割の名前そのものに「・」を含むものがあるので、区切った部分の集まりで比べる
    assert sorted("・".join(got).split("・")) == sorted(names.split("・")), got


@then(parsers.re(r"社員の役割は「(?P<names>[^」]+)」の (?P<count>\d+) 個である"))
def _employee_roles(world, names, count):
    _assert_roles(world, "社員", names, int(count))


@then(parsers.re(r"医療機関担当者の役割は「(?P<names>[^」]+)」の (?P<count>\d+) 個である"))
def _contact_roles(world, names, count):
    _assert_roles(world, "医療機関担当者", names, int(count))


@then(parsers.re(r"ログインし直した" + NAME + r"が受注を登録すると、エラーのコードは「FORBIDDEN」になる"))
def _relogin_forbidden(world, name):
    assert_error(post_order(world.login(name)), 403, "FORBIDDEN")


@then("利用者は登録されない")
def _not_registered(world):
    assert world.db.count("app_user") == world.data.users_before


@then("そのリンクから新しいパスワードを設定すると、エラーのコードは「RESET_TOKEN_INVALID」になる")
def _link_invalid(world):
    assert_code(confirm(world, NEW_PASSWORD), "RESET_TOKEN_INVALID")


@then("前のメールアドレスへ、メールアドレスが変わったことを知らせる")
def _notified_old(world):
    sent = world.env.mails()[world.data.mails_before:]
    assert len(sent) == 1, sent
    assert world.data.old_email in sent[0]


@then("その仮のパスワードでログインすると、エラーのコードは「LOGIN_FAILED」になる")
def _temporary_invalid(world):
    _, response = world.try_login("担当者 H1", world.data.temporary)
    assert_error(response, 401, "LOGIN_FAILED")


@then("1,000 件が 50 件ずつ出る")
def _screen_pages(world):
    body = assert_ok(world.response)
    assert body["total"] == 1000
    assert len(body["items"]) == 50
    last = assert_ok(search_logs(world, "情報システム部", target_key="T-LIMIT", page=20))
    assert len(last["items"]) == 50


@then("100,000 行の CSV で出る")
def _csv_100000(world):
    assert len(csv_rows(world.response)) == 1 + 100_000


@then(parsers.re(NAME + r"の操作記録が出る"))
def _logs_of(world, name):
    items = assert_ok(world.response)["items"]
    assert items
    assert {i["user_id"] for i in items} == {world.who(name).user_id}


@then(parsers.re(r"利用者" + NAME + r"の結果「拒否」の操作記録が 1 件残る"))
def _one_denied(world, name):
    rows = [r for r in world.db.logs(result="拒否") if r["user_id"] == world.who(name).user_id]
    assert len(rows) == 1, rows


@then("失敗の記録だけが、結果「拒否」と入力ログイン ID「user-none」とともに出る")
def _only_denied(world):
    items = assert_ok(world.response)["items"]
    assert len(items) == 1, items
    assert items[0]["result"] == "拒否"
    assert items[0]["login_id_input"] == "user-none"
    assert not items[0].get("user_id")


@then("利用者の中身は返らない")
def _no_content(world):
    assert world.response.status_code >= 400, body_text(world.response)
    text = body_text(world.response)
    assert "user-e5" not in text and "架空 太郎" not in text, text


@then(parsers.re(r"CSV の入力ログイン ID は「(?P<value>[^」]+)」になる"))
def _csv_value(world, value):
    cells = [cell for row in csv_rows(world.response) for cell in row]
    assert value in cells, cells
    assert value.lstrip("'") not in cells, cells


@then(parsers.re(r"「(?P<message>登録のあるログイン ID には[^」]+)」と出る"))
def _accepted_message(world, message):
    body = assert_ok(world.response, 202)
    assert body["message"].rstrip("。") == message


@then(parsers.re(r"再設定の案内のメールは(?P<mail>1 通送る|送らない)"))
def _reset_mail(world, mail):
    expected = 1 if mail == "1 通送る" else 0
    assert len(world.env.mails()) == world.data.mails_before + expected


@then("パスワードが設定される")
def _password_set(world):
    assert_done(world.response)
    assert_can_login(world, "担当者 H1", NEW_PASSWORD)


@then("パスワードは変わらない")
def _password_unchanged(world):
    # 再設定のリンクを 1 回使った後の場面では、今のパスワードは 1 回目に設定した値
    used_link = getattr(world.data, "token", None)
    assert_can_login(world, "担当者 H1", NEW_PASSWORD if used_link else None)


@then("パスワードが変わる")
def _password_changed(world):
    assert_done(world.response)
    assert_can_login(world, "担当者 H1", world.data.new)


@then("変わらず、エラーのコードは「PASSWORD_POLICY_VIOLATION」になる")
def _policy_violation(world):
    assert_code(world.response, "PASSWORD_POLICY_VIOLATION")
    assert_can_login(world, "担当者 H1", world.data.current)


@then("端末 1 はログインしたまま使える")
def _first_still(world):
    assert_ok(world.data.first.get(me_path(world, world.data.name)))


@then("端末 2 の次の操作はエラーのコード「UNAUTHENTICATED」になる")
def _second_cut(world):
    assert_error(world.data.second.get(me_path(world, world.data.name)), 401, "UNAUTHENTICATED")


@then("パスワード変更の画面へ進む")
def _to_password_change(world):
    response = getattr(world.data, "login_response", None) or world.response
    location = assert_ok(response)["redirect_to"]
    assert "password" in location.lower(), location


@then("医療機関向けのメニューが開き、注文の画面を使える")
def _portal_menu(world):
    caller = world.callers["担当者 H1"]
    me = assert_ok(caller.get("/api/portal/me"))
    assert me["password_change_required"] is False
    assert "SC-02" in me["screens"], me["screens"]
    response = caller.get("/api/portal/orders")
    assert response.status_code not in (401, 403), body_text(response)


@then("仮のパスワードの案内が本人へメールで届く")
def _temporary_mail(world):
    assert_ok(world.response)
    sent = world.env.mails()[world.data.mails_before:]
    assert len(sent) == 1, sent
    assert world.who(world.data.name).email in sent[0]


@then("メールは送らず、申込は操作記録に残る")
def _no_mail_but_logged(world):
    user = world.who(world.data.name)
    assert len(world.env.mails()) == world.data.mails_before
    rows = world.db.logs()[world.data.logs_before:]
    assert len(rows) == 1, rows
    assert rows[0]["user_id"] == user.user_id or rows[0]["login_id_input"] == user.login_id


@then("使える")
def _usable(world):
    assert world.response.status_code in (200, 204), (world.response.status_code, body_text(world.response))


@then(parsers.re(NAME + r"の版は変わらず、ログインしたまま使える"))
def _version_and_session_kept(world, name):
    assert world.version(name) == world.data.version
    assert_ok(world.callers[name].get(me_path(world, name)))


@then("エラーのコードは「CURRENT_PASSWORD_MISMATCH」になり、ログインしたまま使える")
def _mismatch_kept(world):
    assert_code(world.response, "CURRENT_PASSWORD_MISMATCH")
    assert_ok(world.callers["担当者 H1"].get("/api/portal/me"))


@then("エラーのコードは「ACCOUNT_LOCKED」になり、本人の全部のセッションが切れる")
def _locked_all_cut(world):
    assert_code(world.response, "ACCOUNT_LOCKED")
    assert world.db.sessions(world.who("担当者 H1").user_id) == []
    assert_error(world.data.other_device.get("/api/portal/me"), 401, "UNAUTHENTICATED")


@then("ログインできる")
def _logged_in(world):
    assert_ok(world.response)


@then(parsers.re(NAME + r"は正しいパスワードでログインできる"))
def _can_login(world, name):
    assert_ok(world.response)
    assert_can_login(world, name)


@then(parsers.re(NAME + r"は止まったままである"))
def _still_locked(world, name):
    _, response = world.try_login(name)
    assert_error(response, 423, "ACCOUNT_LOCKED")
