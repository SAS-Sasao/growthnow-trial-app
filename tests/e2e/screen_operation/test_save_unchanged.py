"""何も直していない保存は送らない。窓は出さず、画面の下の帯に「変わった所がありません」と出す。

送ると、中身が同じでもサーバーの版が進み、操作記録に変わった項目の無い「変更」が残る。ほかの人の直しかけは版の食い違いになる。
送らないのは、保存の結果が値の書き換えだけの操作に限る。保存するとサーバーがほかの物も変える操作（SENT）は、値が同じでも送る。
応答は test_tab_input_kept.py の Server で決め、送った回数を見る。
"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from e2e_screen_operation_kit import bottom_bar, button, entry, field, press, window, windows
from test_tab_input_kept import INSTITUTION, Record, enter, open_tab, panel
from test_working_fields import SCREENS

TOLD = "変わった所がありません"
LICENSED = {**INSTITUTION, "licenses": [{"license_type_code": "K1", "valid_from": "2026-01-01", "valid_to": "2028-12-31", "license_no": "N1",
                                         "verified_on": "2026-01-05", "verified_by": "U2", "version": 1}]}
AGREED = {**INSTITUTION, "credit_limit": {"credit_limit": 1000, "set_on": "2026-01-01", "set_by": "U2", "version": 1},
          "short_expiry_consent": {"consent_status": "了承", "consented_on": "2026-01-05", "consenter_title": "薬剤部長", "version": 1}}


class Part(Record):
    """医療機関マスタ登録の 1 つのタブ。row があれば、一覧のその行を選んでから使う。"""

    def __init__(self, tab, data, label, value, row=None):
        super().__init__("/sc-06?code=H0001", r"/api/internal/institutions/H0001", data, {tab: (label, value)}, {})
        self.tab, self.row = tab, row

    def install(self, server):
        super().install(server)
        server.on("PUT", r"/api/internal/(institutions/H0001/.+|destinations/D0001)$", (200, {}))

    def ready(self, page):
        open_tab(page, self.tab)
        if self.row:
            panel(page, self.tab).get_by_role("row").filter(has_text=self.row).click()


CASES = {
    "商品マスタ登録": ("本社の商品部", SCREENS["商品マスタ登録"][0], "商品"),
    "請求先マスタ登録": ("経理", SCREENS["請求先マスタ登録"][0], ""),
    "請求書発行元設定": ("経理", SCREENS["請求書発行元設定"][0], ""),
    "契約単価登録": ("営業事務", SCREENS["契約単価登録"][0], ""),
    "利用者・権限管理": ("情報システム部", SCREENS["利用者・権限管理"][0], ""),
    "医療機関の基本": ("営業事務", lambda: Part("基本", INSTITUTION, "電話番号", "00-0000-9999"), "基本"),
    "医療機関の請求の設定": ("経理", lambda: Part("請求の設定", INSTITUTION, "締め日区分", "20日"), "請求の設定"),
    "医療機関の納品先": ("営業事務", lambda: Part("納品先", INSTITUTION, "納品先名", "架空の別館", row="D0001"), "納品先"),
}


def contract_of(**data):
    """契約単価登録で、この行を開く。"""
    case = SCREENS["契約単価登録"][0]()
    case.data = {**case.data, **data}
    return case


def retired():
    """退職なのに、利用がまだ止まっていない利用者。"""
    case = SCREENS["利用者・権限管理"][0]()
    case.data = {**case.data, "employee": {**case.data["employee"], "employment_status": "退職", "retired_on": "2026-12-31"}}
    return case


# 値が同じでも送る操作と、サーバーが値のほかに変える物
SENT = {
    # 承認状態を「入力」に戻し、差し戻し理由を消す
    "差し戻された契約単価": ("営業事務", lambda: contract_of(approval_status="差し戻し", reject_reason="根拠の資料を付けてください", version=2), ""),
    # 利用を止める
    "退職なのに利用中の利用者": ("情報システム部", retired, ""),
    # 設定日と設定者を書く
    "医療機関の与信限度": ("経理", lambda: Part("与信限度", AGREED, "与信限度額", "2000"), "与信限度"),
    # 確認者を書く
    "医療機関の販売許可": ("品質保証・薬事", lambda: Part("販売許可", LICENSED, "許可番号", "N2", row="N1"), "販売許可"),
    # 登録者を書く
    "医療機関の了承": ("営業事務", lambda: Part("90 日未満の了承", AGREED, "了承者役職", "架空の役職"), "90 日未満の了承"),
}


def opened(sign_in, name):
    who, make, tab = {**CASES, **SENT}[name]
    case = make()
    page, server = enter(sign_in, who, case.path, case.install)
    if hasattr(case, "ready"):
        case.ready(page)
    return page, server, case.box(page, tab), case.values[tab][1]


def put_in(box, value):
    if box.evaluate("e => e.tagName") == "SELECT":
        box.select_option(value)
    else:
        box.fill(value)


@pytest.mark.e2e
@pytest.mark.parametrize("name", CASES)
def test_何も直していない保存は送らずに_下の帯で知らせる(sign_in, name):
    page, server, box, value = opened(sign_in, name)
    press(page, "F9")
    expect(bottom_bar(page).get_by_role("status")).to_have_text(TOLD)
    expect(windows(page)).to_have_count(0)
    assert server.sent("PUT") == []
    # 直すと知らせは消え、今までどおり 1 回だけ送る
    put_in(box, value)
    expect(bottom_bar(page).get_by_text(TOLD)).to_have_count(0)
    press(page, "F9")
    expect(window(page, "完了")).to_be_visible()
    assert len(server.sent("PUT")) == 1


@pytest.mark.e2e
@pytest.mark.parametrize("name", SENT)
def test_値のほかにも変わる保存は_値が同じでも_1_回送る(sign_in, name):
    page, server, _, _ = opened(sign_in, name)
    press(page, "F9")
    expect(window(page, "完了")).to_be_visible()
    expect(bottom_bar(page).get_by_text(TOLD)).to_have_count(0)
    assert len(server.sent("PUT")) == 1


@pytest.mark.e2e
@pytest.mark.parametrize("typed", ["1200.50", "1,200.5"])
def test_単価を同じ額で打ち直しても_変わった所に数えない(sign_in, typed):
    case = contract_of(contract_price="1200.50")
    page, server = enter(sign_in, "営業事務", case.path, case.install)
    box = case.box(page, "")
    box.fill(typed)
    press(page, "Tab")
    press(page, "F9")
    expect(bottom_bar(page).get_by_role("status")).to_have_text(TOLD)
    assert server.sent("PUT") == []


@pytest.mark.e2e
def test_直して元に戻した欄も_変わった所に数えない(sign_in):
    page, server, box, value = opened(sign_in, "請求先マスタ登録")
    before = box.input_value()
    put_in(box, value)
    put_in(box, before)
    press(page, "F9")
    expect(bottom_bar(page).get_by_role("status")).to_have_text(TOLD)
    assert server.sent("PUT") == []


@pytest.mark.e2e
def test_ほかのタブだけを直していても_開いているタブは送らない(sign_in):
    page, server, _, _ = opened(sign_in, "医療機関の基本")
    open_tab(page, "納品先")
    field(panel(page, "納品先"), "納品先名").fill("架空の直しかけ")
    open_tab(page, "基本")
    press(page, "F9")
    expect(bottom_bar(page).get_by_role("status")).to_have_text(TOLD)
    assert server.sent("PUT") == []
    # 別のタブへ移ると、そのタブの知らせではないので消える
    open_tab(page, "納品先")
    expect(bottom_bar(page).get_by_text(TOLD)).to_have_count(0)


@pytest.mark.e2e
def test_役割だけを替えた利用者の変更は送らない(sign_in):
    """役割は「役割を割り当てる」で送る。「利用者を変更」は役割を送らないので、変わった所が無い。"""
    page, server, _, _ = opened(sign_in, "利用者・権限管理")
    entry(page).get_by_role("checkbox").first.click()
    button(page, "利用者を変更").first.click()
    expect(bottom_bar(page).get_by_role("status")).to_have_text(TOLD)
    assert server.sent("PUT") == []


@pytest.mark.e2e
def test_まだ登録の無い発行元は_欄の誤りを先に知らせる(sign_in):
    """初めての保存は変更ではない。"""
    case = SCREENS["請求書発行元設定"][0]()
    case.data = {"registered": False, "version": None}
    page, server = enter(sign_in, "経理", case.path, case.install)
    press(page, "F9")
    expect(window(page, "エラー")).to_contain_text("入力に誤りがあります")
    assert server.sent("PUT") == []
