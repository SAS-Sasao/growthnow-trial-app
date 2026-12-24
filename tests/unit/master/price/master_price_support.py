"""price の組（商品・標準単価・契約単価）のテストの補助。

DB の行を足す・役割ごとの呼び出し口を作る・API を呼ぶ。src/ の import は関数の中で行う。
医療機器分類と税区分の値は試験のためのもの（分類は 01 医療機器でない・02 一般・03 管理・04 高度管理）。
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal

from support import add_institution

PRODUCTS = "/api/internal/products"
CONTRACTS = "/api/internal/contract-prices"

H1 = "H000000001"  # 担当営業所 S01
H2 = "H000000002"  # 担当営業所 S01
P1 = "P0000000000000000001"
P2 = "P0000000000000000002"
TAX = "T010"
END = dt.date(9999, 12, 31)

CLASSES = (("01", "医療機器でない", 0, False), ("02", "一般医療機器", 1, False),
           ("03", "管理医療機器", 2, False), ("04", "高度管理医療機器", 3, True))

# 呼び名 → (ログイン ID, 役割, 営業所)
PEOPLE = {
    "商品部": ("shohin01", ["PRODUCT"], "S01"),
    "商品部2": ("shohin02", ["PRODUCT"], "S01"),
    "営業事務": ("jimu01", ["SALES_ADMIN"], "S01"),
    "営業事務2": ("jimu02", ["SALES_ADMIN"], "S01"),
    "所長": ("shocho01", ["BRANCH_MANAGER"], "S01"),
    "所長S02": ("shocho02", ["BRANCH_MANAGER"], "S02"),
    "営業と物流": ("eigyo01", ["SALES", "LOGISTICS"], "S01"),
    "消費の報告の担当者": ("hosp01", ["HOSPITAL_CONSUMPTION"], "S01"),
}


def d(value) -> dt.date:
    return value if isinstance(value, dt.date) else dt.date.fromisoformat(value)


def money(value) -> Decimal:
    return Decimal(str(value))


class PriceWorld:
    def __init__(self, env):
        self.env = env
        self.db = env.db
        self._people: dict[str, object] = {}
        self._callers: dict[str, object] = {}
        self._locks: list = []
        for code, name, rank, check in CLASSES:
            self.db.insert("device_category", class_code=code, class_name=name, class_rank=rank,
                           license_check_required=check)
        self.db.insert("tax_type", tax_code=TAX, valid_from=d("2019-10-01"), valid_to=END, tax_name="架空の課税",
                       tax_rate=Decimal("10.0"))

    def close(self):
        for conn in self._locks:
            conn.close()

    # ---- 利用者と呼び出し口
    def person(self, name):
        if name not in self._people:
            login_id, roles, office = PEOPLE[name]
            self._people[name] = self.env.add_user(login_id, roles, user_id=login_id, office=office)
        return self._people[name]

    def api(self, name):
        if name not in self._callers:
            self._callers[name] = self.env.login(self.person(name))
        return self._callers[name]

    # ---- 行を足す
    def institution(self, code, office="S01"):
        add_institution(self.db, code, "架空病院", office)

    def product(self, code=P1, name="架空商品", class_code="02", gtin=None, units=10, lot_managed=True,
                version=1, sales_unit="箱", base_unit="個"):
        self.db.insert("product", product_code=code, product_name=name, class_code=class_code, gtin=gtin,
                       sales_unit=sales_unit, base_unit=base_unit, units_per_sales_unit=units,
                       lot_managed=lot_managed, serial_managed=False, expiry_managed=False, tax_code=TAX,
                       sales_status="販売中", version=version)
        return code

    def standard(self, valid_from, price, valid_to=END, product=P1):
        self.db.insert("standard_price", product_code=product, valid_from=d(valid_from), valid_to=d(valid_to),
                       standard_price=money(price))

    def contract(self, valid_from, price="1100.00", valid_to=END, status="入力", institution=H1, product=P1,
                 version=1, reject_reason=None):
        entered_by = self.person("営業事務").user_id
        approved = status == "承認"
        self.db.insert("contract_price", institution_code=institution, product_code=product,
                       valid_from=d(valid_from), valid_to=d(valid_to), contract_price=money(price),
                       approval_status=status, entered_by=entered_by,
                       approved_by="BATCH" if approved else None,
                       approved_at=self.env.clock() if approved else None,
                       reject_reason=reject_reason, version=version)

    def lock_product(self, code=P1):
        """別のトランザクションで商品の行を持つ（テストの終わりまで離さない）。"""
        import psycopg

        conn = psycopg.connect()
        self._locks.append(conn)
        conn.execute("SELECT * FROM product WHERE product_code = %s FOR UPDATE", [code])

    # ---- 行を読む
    def product_row(self, code=P1):
        return self.db.one("SELECT * FROM product WHERE product_code = %s", [code])

    def standards(self, product=P1):
        """{適用開始日: (適用終了日, 標準単価)}"""
        rows = self.db.all("SELECT * FROM standard_price WHERE product_code = %s ORDER BY valid_from", [product])
        return {r["valid_from"].isoformat(): (r["valid_to"].isoformat(), r["standard_price"]) for r in rows}

    def ends(self, table="contract_price", product=P1, institution=H1):
        """{適用開始日: 適用終了日}"""
        if table == "standard_price":
            return {k: v[0] for k, v in self.standards(product).items()}
        rows = self.db.all("SELECT * FROM contract_price WHERE institution_code = %s AND product_code = %s "
                           "ORDER BY valid_from", [institution, product])
        return {r["valid_from"].isoformat(): r["valid_to"].isoformat() for r in rows}

    def contract_row(self, valid_from, institution=H1, product=P1):
        return self.db.one("SELECT * FROM contract_price WHERE institution_code = %s AND product_code = %s "
                           "AND valid_from = %s", [institution, product, d(valid_from)])

    def writes(self):
        """登録・変更の操作記録。"""
        return [r for r in self.db.logs() if r["operation_type"] in ("登録", "変更")]

    # ---- API
    @staticmethod
    def product_body(**overrides):
        body = {"product_name": "架空商品", "class_code": "02", "sales_unit": "箱", "base_unit": "個",
                "units_per_sales_unit": 10, "lot_managed": True, "serial_managed": False,
                "expiry_managed": False, "tax_code": TAX, "sales_status": "販売中"}
        body.update(overrides)
        return {k: v for k, v in body.items() if v is not None}

    def register_product(self, code, who="商品部", **overrides):
        return self.api(who).post(PRODUCTS, json={"product_code": code, **self.product_body(**overrides)})

    def change_product(self, code, version, who="商品部", **overrides):
        """今の行の値に overrides を重ねて直す。"""
        row = self.product_row(code)
        keys = ("product_name", "class_code", "gtin", "sales_unit", "base_unit", "units_per_sales_unit",
                "lot_managed", "serial_managed", "expiry_managed", "tax_code", "sales_status")
        values = {k: row[k] for k in keys}
        values.update(overrides)
        return self.api(who).put(f"{PRODUCTS}/{code}",
                                 json={"version": version, **self.product_body(**values)})

    def add_standard(self, valid_from, price, code=P1, who="商品部"):
        return self.api(who).post(f"{PRODUCTS}/{code}/standard-prices",
                                  json={"valid_from": valid_from, "standard_price": price})

    def register_contract(self, valid_from, price, institution=H1, product=P1, valid_to=None,
                          who="営業事務"):
        body = {"institution_code": institution, "product_code": product, "valid_from": valid_from,
                "contract_price": price}
        if valid_to is not None:
            body["valid_to"] = valid_to
        return self.api(who).post(CONTRACTS, json=body)

    @staticmethod
    def contract_path(valid_from, institution=H1, product=P1):
        return f"{CONTRACTS}/{institution}/{product}/{valid_from}"

    def change_contract(self, valid_from, version, price, who="営業事務", **key):
        return self.api(who).put(self.contract_path(valid_from, **key),
                                 json={"version": version, "contract_price": price})

    def approve(self, valid_from, version, who="所長", **key):
        return self.api(who).post(self.contract_path(valid_from, **key) + "/approve", json={"version": version})

    def reject(self, valid_from, version, reason="架空の理由", who="所長", **key):
        return self.api(who).post(self.contract_path(valid_from, **key) + "/reject",
                                  json={"version": version, "reject_reason": reason})

    def view_standard(self, valid_from, code=P1, who="商品部"):
        """API-053 の標準単価の履歴の 1 行。"""
        response = self.api(who).get(f"{PRODUCTS}/{code}")
        assert response.status_code == 200, (response.status_code, response.text)
        rows = [r for r in response.json()["standard_prices"] if r["valid_from"] == valid_from]
        assert len(rows) == 1, response.text
        return rows[0]

    def search_contracts(self, who="営業事務", **params):
        return self.api(who).get(CONTRACTS, params=params)

    def unit_price(self, on, institution=H1, product=P1):
        """受注に当たる単価（RL-01）。(単価, 単価種別)。"""
        reader = getattr(self.env.app.state, "master_reader", None)
        assert reader is not None, "app.state.master_reader（MD-19 の MasterReader）が組み立てられていない"
        found = reader.unit_price(institution, product, d(on))
        return found.price, found.price_type
