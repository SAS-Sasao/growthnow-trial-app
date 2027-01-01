"""specs/features/sales/screen_operation.feature のシナリオの共有の補助と、共有のステップ。

利用者の登録・ログイン・DB の確認は tests/e2e/access/ のものを読み込んで使う（写さない）。
「社員 E3」のように名前の決まった利用者は、前の回の分の名前を替えてから作るので、同じ DB で何度回しても 1 件になる。
"""
from __future__ import annotations

import importlib.util
import pathlib
import re
import sys
import types
import uuid

import pytest
import yaml
from playwright.sync_api import expect, sync_playwright
from pytest_bdd import given, parsers, then, when

ROOT = pathlib.Path(__file__).resolve().parents[3]
ACCESS = ROOT / "tests/e2e/access"


def _load(name, path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


if str(ACCESS) not in sys.path:
    sys.path.append(str(ACCESS))     # access の補助が読み込む evidence を引けるようにする
base = sys.modules.get("e2e_access_kit") or _load("e2e_access_base", ACCESS / "conftest.py")
new_api, new_page, make_user = base.new_api, base.new_page, base.make_user
field, button, control, psql, q, scalar = base.field, base.button, base.control, base.psql, base.q, base.scalar
URLS, route = base.URLS, base.route

PC = {"viewport": {"width": 1366, "height": 633}}
IT = "local-staff01@example.com"         # 情報システム部の見本の利用者
CLERK = "local-staff02@example.com"      # 営業事務
CONTACT = "local-contact01@example.com"  # 医療機関の注文の担当者
STAFF_ROLE = "営業事務"
LOGINS = {role: f"local-staff{no:02d}@example.com" for no, role in enumerate(
    ("情報システム部", "営業事務", "営業", "物流", "経理", "品質保証・薬事", "経理の課長", "本社の商品部", "預託営業", "経理（郵送）", "営業所長",
     "内部監査"), 1)}
LOGINS["医療機関担当者"] = LOGINS["医療機関の注文の担当"] = CONTACT
SCREENS = {s["name"]: s["id"] for s in
           yaml.safe_load((ROOT / "docs/02-design/02-screens/screens.yaml").read_text(encoding="utf-8"))["items"]}

# 見えている欄とボタンのうち、画面の外に出ているか、ほかの物に隠れている物の名前を返す。表の中・閉じている所は数えない
COVERED = """() => {
  const [w, h] = [innerWidth, innerHeight];
  const found = document.querySelectorAll(
    'header button, header a[href], main input, main select, main textarea, main button, main a[href], [role=group][aria-label="操作"] button');
  return [...found].filter(e => e.type !== 'hidden' && e.checkVisibility({ visibilityProperty: true }) && !e.closest('table')).flatMap(e => {
    const r = e.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return [];
    const at = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
    const inside = r.left >= -1 && r.top >= -1 && r.right <= w + 1 && r.bottom <= h + 1;
    const seen = at && (e.contains(at) || at.contains(e) && at.closest('label') || [...(e.labels ?? [])].some(l => l.contains(at)));
    const name = e.getAttribute('aria-label') || e.labels?.[0]?.textContent || e.textContent || e.name || e.tagName;
    return inside && seen ? [] : [`${name.trim()}（${Math.round(r.left)},${Math.round(r.top)}〜${Math.round(r.right)},${Math.round(r.bottom)}）`];
  });
}"""


@pytest.fixture(scope="session")
def playwright():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(playwright):
    chromium = playwright.chromium.launch()
    yield chromium
    chromium.close()


# ---------------------------------------------------------------- 画面の場所
def search_area(page):
    return page.get_by_role("search").first


def entry(page):
    """登録の欄。見出しは、選んだ 1 件の番号か「新規」と、区画の名前。"""
    return page.get_by_role("region", name=re.compile(r"^\S.*\s*利用者$")).first


def table(page):
    return page.get_by_role("table", name="利用者の一覧", exact=True)


def rows(page):
    return table(page).locator("tbody tr")


def bottom_bar(page):
    return page.get_by_role("group", name="操作", exact=True)


def key_button(page, key):
    """帯のキーのボタン。キーは名前と別に aria-keyshortcuts で読み上げに伝える（PA-01）。"""
    return bottom_bar(page).locator(f'[aria-keyshortcuts~="{key}"]')


def windows(page):
    return page.get_by_role("dialog").or_(page.get_by_role("alertdialog"))


def window(page, kind):
    """メッセージの窓。完了はふつうの窓、ほかは急ぎの知らせの窓で、見出しが名前になる（PA-23）。"""
    return page.get_by_role("dialog" if kind == "完了" else "alertdialog", name=re.compile(kind))


def select_row(page, name):
    rows(page).filter(has_text=name).click()
    expect(field(entry(page), "氏名")).to_have_value(name)


def find(page, name, status=""):
    area = search_area(page)
    field(area, "氏名").fill(name)
    field(area, "利用状態").select_option(status)
    button(area, "探す").click()


def fill_new(page, *, name, office="L001", role=STAFF_ROLE):
    """新しい社員の欄を入れる。name・office を None にすると、その欄を空のまま残す。"""
    mark = uuid.uuid4().hex[:8]
    made = types.SimpleNamespace(login_id=f"e2e-{mark}@example.invalid", employee_no="Z" + mark.upper(), name=name)
    area = entry(page)
    field(area, "ログイン ID").fill(made.login_id)
    field(area, "社員番号").fill(made.employee_no)
    if name is not None:
        field(area, "氏名").fill(name)
    if office is not None:
        field(area, "所属営業所").select_option(office)
    area.get_by_role("checkbox", name=role, exact=True).check()
    field(area, "メールアドレス").fill(made.login_id)
    return made


def chosen_values(page):
    return entry(page).locator("input, select, textarea").evaluate_all("all => all.map(e => e.type === 'checkbox' ? e.checked : e.value)")


def press(page, key):
    page.keyboard.press({"Esc": "Escape", "Ctrl+Enter": "Control+Enter"}.get(key, key))


def user_status(user_id):
    return psql(f"SELECT user_status FROM app_user WHERE user_id = {q(user_id)}")


def not_scrollable(page):
    """画面の全体が縦にも横にも送れない。"""
    page.wait_for_load_state("networkidle")
    sizes = page.evaluate("""() => { const e = document.scrollingElement; scrollTo(9999, 9999);
        const moved = [scrollX, scrollY]; scrollTo(0, 0);
        return { moved, content: [e.scrollWidth, e.scrollHeight], window: [e.clientWidth, e.clientHeight] } }""")
    assert sizes["moved"] == [0, 0], sizes


def nothing_covered(page):
    covered = page.evaluate(COVERED)
    assert covered == [], covered


def in_window(page, target):
    """target の全体が、画面の中で隠れずに見えている。"""
    expect(target).to_be_in_viewport(ratio=0.99)
    assert target.evaluate("""e => { const r = e.getBoundingClientRect();
        const at = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2); return !!at && (e.contains(at) || at.contains(e)) }""")


def kit():
    return sys.modules[__name__]


sys.modules["e2e_screen_operation_kit"] = sys.modules[__name__]


# ---------------------------------------------------------------- 前提を作る補助
@pytest.fixture
def work():
    """シナリオの中で覚える物（画面・利用者・入れた値）。"""
    return types.SimpleNamespace(page=None, people={}, made=None, size=None, not_ready=[])


@pytest.fixture
def person(make_user, work):
    """名前の決まった社員を 1 人だけにして作る。"""

    def make(name, roles=("SALES_ADMIN",)):
        if name not in work.people:
            psql(f"UPDATE employee SET employee_name = '前の回の分' WHERE employee_name = {q(name)}")
            work.people[name] = make_user(list(roles), ready=False, name=name)
        return work.people[name]

    return make


def _without(route_, screens):
    """画面の側の登録の一覧（main.tsx の screens）から画面を外して起動する。開発のサーバの上だけで効き、アプリは変えない。"""
    answer = route_.fetch()
    text = answer.text()
    for screen in screens:
        text = text.replace(f'screenId: "{screen}"', f'screenId: "{screen}-まだ無い"')
    route_.fulfill(response=answer, body=text)


@pytest.fixture
def sign_in(new_page, work):
    """見本の利用者でログインし、画面を開く。"""

    def go(login_id, screen, side="internal", user=None, **options):
        page = new_page(**{**PC, **({"viewport": work.size} if work.size else {}), **options})
        if work.not_ready:
            page.route("**/src/main.tsx*", lambda r: _without(r, work.not_ready))
        base.ui_login(page, user or base.sample_user(login_id), side)
        if screen not in ("SC-14", "SC-15"):
            page.goto(URLS[side] + route(screen))
        work.page = page
        return page

    return go


@pytest.fixture
def users_screen(sign_in):
    """情報システム部が開いた利用者・権限管理の画面。"""

    def go(**options):
        page = sign_in(IT, "SC-22", **options)
        expect(rows(page).first).to_be_visible()
        return page

    return go


@pytest.fixture
def chosen(users_screen, person):
    """情報システム部が、利用中の社員を探して選んだところ。"""

    def go(name="社員 E3"):
        user, page = person(name), users_screen()
        find(page, name)
        expect(rows(page)).to_have_count(1)
        select_row(page, name)
        return page, user

    return go


# ---------------------------------------------------------------- 背景
@given("社内の役割ごとに 1 人ずつ社員がいる")
def _staff():
    held = psql("SELECT DISTINCT role_code FROM user_role JOIN app_user USING (user_id) "
                "WHERE user_type = '社員' AND user_status = '利用中'").split()
    every = psql("SELECT role_code FROM role WHERE user_type = '社員'").split()
    assert every and set(every) <= set(held), sorted(set(every) - set(held))


@given("「病院 A」に、注文の担当の医療機関担当者がいる")
def _contact():
    assert scalar("SELECT count(*) FROM user_role JOIN app_user USING (user_id) "
                  "WHERE role_code = 'HOSPITAL_ORDER' AND user_status = '利用中'") >= 1


# ---------------------------------------------------------------- 2 つ以上の決まりで使うステップ
@given(parsers.parse("ブラウザの中の大きさが幅 {width:d}・高さ {height:d} である"))
@given(parsers.parse("ブラウザの中の大きさが幅 {width:d}・高さ{height:d}である"))
@given(parsers.parse("ブラウザの中の大きさが幅{width:d}・高さ{height:d}である"))
def _size(work, width, height):
    work.size = {"width": width, "height": height}


@when(parsers.re(r"社員が社内向けの(?P<screen>ログイン|パスワード再設定)を開く"))
def _before_login(new_page, work, screen):
    work.page = new_page(viewport=work.size or PC["viewport"])
    work.page.goto(URLS["internal"] + route(SCREENS[screen]))
    expect(field(work.page, "ログイン ID")).to_be_visible()


@then("画面の全体は縦にも横にも送れない")
def _not_scrollable(work):
    not_scrollable(work.page)


@then("「いいえ（入力を続ける）」が選ばれている")
def _no_focused(work):
    expect(button(windows(work.page), "いいえ（入力を続ける）")).to_be_focused()


@when("情報システム部が窓を閉じる")
def _close(work):
    button(windows(work.page), "閉じる").click()


@given("情報システム部が利用者・権限管理の画面で、新しい利用者の必要な欄を全部入れている")
def _filled(users_screen, work):
    work.made = fill_new(users_screen(), name="架空 登録")


@when(parsers.re(r"情報システム部が(?: )?(?P<key>Enter|Esc|F\d|Ctrl\+Enter)(?: )?を押す"))
def _press(work, key):
    press(work.page, key)


@when("情報システム部が利用者を登録する")
def _register(work):
    button(work.page, "利用者を登録").click()


@when("情報システム部が探す")
def _search(work):
    button(search_area(work.page), "探す").click()


@when(parsers.re(r"情報システム部が「(?P<name>(?:はい|いいえ)[^」]*)」を選ぶ"))      # 確認の窓のボタン
def _choose(work, name):
    button(windows(work.page), name).click()


@given("情報システム部が「社員 E3」の氏名を直している間に、ほかの情報システム部の担当が「社員 E3」を変更した")
def _changed_by_other(chosen, work, new_api):
    page, user = chosen()
    field(entry(page), "氏名").fill("社員 E3 直し")
    api = new_api("internal", base.sample_user(IT))
    path = f"/api/internal/users/{user.user_id}"
    now = api.call("GET", path).json()
    done = api.call("PUT", path, {
        "version": now["version"], "login_id": now["login_id"],
        "employee": {**{k: now["employee"][k] for k in ("employee_name", "office_code", "employment_status")},
                     "email": f"other-{user.email}"}})
    assert done.ok, (done.status, done.text())


@when("情報システム部が利用者を変更する")
def _change(work):
    button(work.page, "利用者を変更").click()


@then("直した氏名が欄に残っている")
def _edit_left(work):
    expect(field(entry(work.page), "氏名")).to_have_value("社員 E3 直し")


@then(parsers.parse("完了の窓に「{text}」が出る"))
def _done(work, text):
    expect(window(work.page, "完了")).to_contain_text(text)


@then(parsers.parse("エラーの窓に「{text}」が出る"))
def _error(work, text):
    expect(window(work.page, "エラー")).to_contain_text(text)


@then(parsers.parse("確認の窓に「{text}」が出る"))
def _confirm(work, text):
    expect(window(work.page, "確認")).to_contain_text(text)


@then("メニューの画面に移る")
def _menu(work):
    expect(work.page).to_have_url(URLS["internal"] + route("SC-14"))


@then("確認の窓が出たままである")
def _still_asking(work):
    work.page.wait_for_timeout(300)
    expect(window(work.page, "確認")).to_be_visible()
