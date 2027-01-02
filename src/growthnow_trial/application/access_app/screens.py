"""役割で使える画面(メニューの出し分けとヘルプ。API-080・084・112)。

画面の番号・名前・使う役割の原本は docs/02-design/02-screens/screens.yaml(tests/unit/internal/access が一致を確かめる)。
使い方の文は設計に無いので、画面の目的(specs/design/sales/screens の purpose)を短く言い直した。
"""

from __future__ import annotations

from dataclasses import dataclass

from ...domain.access import role as r


@dataclass(frozen=True)
class Screen:
    screen_id: str
    screen_name: str
    roles: frozenset[str]
    usage: str


_EMPLOYEES = (
    r.SALES,
    r.SALES_ADMIN,
    r.LOGISTICS,
    r.ACCOUNTING,
    r.QA_REGULATORY,
    r.IT_ADMIN,
    r.ACCOUNTING_MANAGER,
    r.PRODUCT,
    r.CONSIGNMENT_SALES,
    r.INVOICE_MAILING,
    r.BRANCH_MANAGER,
    r.INTERNAL_AUDIT,
)
_HOSPITAL = (r.HOSPITAL_ORDER, r.HOSPITAL_CONSUMPTION, r.HOSPITAL_INVOICE)
_ALL = _EMPLOYEES + _HOSPITAL


def _s(screen_id, screen_name, roles, usage) -> Screen:
    return Screen(screen_id, screen_name, frozenset(roles), usage)


SCREENS: tuple[Screen, ...] = (
    _s(
        "SC-01",
        "受注登録（営業事務）",
        [r.SALES_ADMIN],
        "電話・FAX・メールで受けた注文を受注として登録します。出荷の指示を作る前の受注は、受注照会から開いて変更・取り消しができます。",
    ),
    _s(
        "SC-02",
        "Web 注文（医療機関向け）",
        [r.HOSPITAL_ORDER],
        "商品を探して数量を入れ、注文します。確定の前の注文は、注文履歴から開いて直せます。",
    ),
    _s(
        "SC-03",
        "在庫照会",
        [r.SALES, r.SALES_ADMIN, r.LOGISTICS, r.BRANCH_MANAGER],
        "物流センターの在庫と病院の預託在庫を、商品・ロット番号・使用期限・場所で絞って確認します。",
    ),
    _s(
        "SC-04",
        "消費報告（タブレット）",
        [r.HOSPITAL_CONSUMPTION],
        "預託在庫を使った分を入れます。バーコードを読むか番号を手で入れ、残りを確認してから報告します。",
    ),
    _s(
        "SC-05",
        "回収対象検索",
        [r.QA_REGULATORY, r.SALES],
        "商品とロット番号を指定して、出荷した医療機関と預託在庫の残りの一覧を出します。",
    ),
    _s(
        "SC-06",
        "医療機関マスタ登録",
        [r.SALES, r.SALES_ADMIN, r.ACCOUNTING, r.QA_REGULATORY, r.IT_ADMIN, r.BRANCH_MANAGER],
        "医療機関の情報を登録・変更します。直せる区画は役割で決まります。",
    ),
    _s("SC-07", "商品マスタ登録", [r.PRODUCT], "商品の情報と標準単価を登録・変更します。"),
    _s(
        "SC-08",
        "契約単価登録",
        [r.SALES_ADMIN, r.SALES, r.BRANCH_MANAGER],
        "医療機関と商品ごとの契約単価を入力します。営業所長は承認・差し戻しをします。",
    ),
    _s("SC-09", "保留受注承認", [r.ACCOUNTING_MANAGER], "与信の限度を超えて保留になった受注を承認するか止めます。"),
    _s(
        "SC-10",
        "帳票出力",
        [r.SALES, r.SALES_ADMIN, r.LOGISTICS, r.ACCOUNTING, r.BRANCH_MANAGER],
        "条件で絞って一覧を画面に出し、CSV などで取り出します。",
    ),
    _s("SC-11", "ログイン", _ALL, "ログイン ID とパスワードを入れてログインします。"),
    _s("SC-12", "入金消込", [r.ACCOUNTING], "銀行の入金の明細を取り込み、請求書に割り当てて消し込みます。"),
    _s("SC-13", "請求書ダウンロード", [r.HOSPITAL_INVOICE], "自分の医療機関の請求書の PDF を取り出します。"),
    _s("SC-14", "メニュー（社内）", _EMPLOYEES, "使える画面を選んで進みます。"),
    _s("SC-15", "メニュー（医療機関向け）", _HOSPITAL, "注文・消費の報告・請求書へ進みます。"),
    _s(
        "SC-16",
        "受注検索・一覧",
        [r.SALES, r.SALES_ADMIN, r.LOGISTICS, r.BRANCH_MANAGER],
        "受注を条件で探し、選んで中身を確認します。",
    ),
    _s(
        "SC-17",
        "受注照会",
        [r.SALES, r.SALES_ADMIN, r.LOGISTICS, r.ACCOUNTING_MANAGER, r.BRANCH_MANAGER],
        "受注の明細と状態、出荷の実績を確認します。",
    ),
    _s(
        "SC-18",
        "注文履歴（医療機関）",
        [r.HOSPITAL_ORDER],
        "自分の医療機関の注文と状態を確認し、確定の前なら直しや取り消しをします。",
    ),
    _s(
        "SC-19",
        "預託在庫消費一覧",
        [r.SALES, r.CONSIGNMENT_SALES, r.BRANCH_MANAGER],
        "病院ごとの預託在庫の消費の報告を確認し、補充の数を決めます。",
    ),
    _s(
        "SC-20",
        "請求書検索・一覧",
        [r.ACCOUNTING, r.INVOICE_MAILING],
        "請求書を条件で探し、中身の確認や印刷用のファイルの出力をします。",
    ),
    _s(
        "SC-21",
        "マスタ一覧",
        [r.SALES, r.SALES_ADMIN, r.ACCOUNTING, r.QA_REGULATORY, r.IT_ADMIN, r.PRODUCT, r.BRANCH_MANAGER],
        "マスタを探して選び、登録・変更へ進みます。",
    ),
    _s("SC-22", "利用者・権限管理", [r.IT_ADMIN], "利用者の登録・停止・再開と、役割の割り当てをします。"),
    _s(
        "SC-23",
        "操作記録照会",
        [r.IT_ADMIN, r.INTERNAL_AUDIT],
        "誰がいつ何をしたかの記録を条件で探し、CSV で出します。",
    ),
    _s(
        "SC-24",
        "取込エラー注文一覧",
        [r.SALES_ADMIN],
        "取り込めなかった注文と理由を確認し、直して登録するか取り消します。",
    ),
    _s("SC-25", "返品登録", [r.SALES_ADMIN], "戻った商品を元の受注の明細に結び付けて記録します。"),
    _s(
        "SC-26",
        "引き上げ登録",
        [r.SALES_ADMIN, r.CONSIGNMENT_SALES, r.BRANCH_MANAGER],
        "病院から持ち帰った預託在庫を記録します。",
    ),
    _s("SC-27", "棚卸差登録", [r.SALES_ADMIN], "棚卸で数えた預託在庫の数を入れ、差を確認して登録します。"),
    _s("SC-28", "消費報告確認", [r.SALES_ADMIN], "病院が入れた消費報告を確認して請求の対象にします。"),
    _s("SC-29", "請求先マスタ登録", [r.ACCOUNTING], "請求先を登録・変更します。"),
    _s("SC-30", "送信エラー一覧", [r.IT_ADMIN], "送れなかった連携を探し、送り直すか送信中止にします。"),
    _s(
        "SC-31",
        "パスワード再設定",
        _HOSPITAL,
        "ログイン ID を入れて再設定を申し込み、メールのリンクから新しいパスワードを決めます。",
    ),
    _s("SC-32", "パスワード変更", _ALL, "今のパスワードと新しいパスワードを入れて変えます。"),
    _s("SC-33", "エラー案内", _ALL, "何が起きたかと次にすることを確認します。"),
    _s("SC-34", "ヘルプ・問合せ窓口", _ALL, "画面ごとの使い方と、問合せの窓口を確認します。"),
    _s(
        "SC-35",
        "営業日カレンダー登録",
        [r.IT_ADMIN, r.LOGISTICS],
        "祝日・休みと物流センターの稼働日を登録・変更します。",
    ),
    _s("SC-36", "請求書発行元設定", [r.ACCOUNTING], "請求書に載せる発行元と振込先の口座を登録・変更します。"),
)


def screens_for(role_codes) -> list[Screen]:
    codes = set(role_codes)
    return [s for s in SCREENS if s.roles & codes]
