"""業務をまたいで使う固定のコード(役割・利用者区分・在籍区分・バッチ用の利用者)。置き場所はここ 1 つ。

利用者と権限(domain.access)のほか、マスタの役割ごとの項目や初期データの確認も読む。
業務の間の依存を作らないように、どの業務のフォルダにも入れない。
"""

from __future__ import annotations

SALES = "SALES"
SALES_ADMIN = "SALES_ADMIN"
LOGISTICS = "LOGISTICS"
ACCOUNTING = "ACCOUNTING"
QA_REGULATORY = "QA_REGULATORY"
IT_ADMIN = "IT_ADMIN"
ACCOUNTING_MANAGER = "ACCOUNTING_MANAGER"
PRODUCT = "PRODUCT"
CONSIGNMENT_SALES = "CONSIGNMENT_SALES"
INVOICE_MAILING = "INVOICE_MAILING"
BRANCH_MANAGER = "BRANCH_MANAGER"
INTERNAL_AUDIT = "INTERNAL_AUDIT"
HOSPITAL_ORDER = "HOSPITAL_ORDER"
HOSPITAL_CONSUMPTION = "HOSPITAL_CONSUMPTION"
HOSPITAL_INVOICE = "HOSPITAL_INVOICE"

EMPLOYEE = "社員"
CONTACT = "医療機関担当者"

# 役割は固定の 15 個で、役割ごとの利用者区分も固定(EN-005・DC-177)
USER_TYPE_BY_ROLE = {
    **{
        code: EMPLOYEE
        for code in (
            SALES,
            SALES_ADMIN,
            LOGISTICS,
            ACCOUNTING,
            QA_REGULATORY,
            IT_ADMIN,
            ACCOUNTING_MANAGER,
            PRODUCT,
            CONSIGNMENT_SALES,
            INVOICE_MAILING,
            BRANCH_MANAGER,
            INTERNAL_AUDIT,
        )
    },
    **{code: CONTACT for code in (HOSPITAL_ORDER, HOSPITAL_CONSUMPTION, HOSPITAL_INVOICE)},
}

# 社員の在籍区分(EN-001)
EMPLOYED, RETIRED = "在籍", "退職"

# 定時のジョブと初期データ登録が行を書くときの利用者(DC-189)
BATCH_USER_ID = "BATCH"
