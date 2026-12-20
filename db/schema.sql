-- 生成物。手で直さない（tools/gen_ddl.py がエンティティ定義の YAML から作る）

-- EN-003 医療機関
CREATE TABLE customers (
  customer_code varchar(10) NOT NULL,
  name varchar(60) NOT NULL,
  credit_limit numeric(12,0) NOT NULL,
  CONSTRAINT customers_pk PRIMARY KEY (customer_code)
);
COMMENT ON TABLE customers IS '医療機関';
COMMENT ON COLUMN customers.customer_code IS '医療機関コード';
COMMENT ON COLUMN customers.name IS '名前';
COMMENT ON COLUMN customers.credit_limit IS '与信の限度';

-- EN-001 受注
CREATE TABLE orders (
  order_no varchar(20) NOT NULL,
  customer_code varchar(10) NOT NULL,
  amount numeric(12,0) NOT NULL,
  status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL,
  CONSTRAINT orders_pk PRIMARY KEY (order_no),
  CONSTRAINT orders_customer_code_fk FOREIGN KEY (customer_code) REFERENCES customers (customer_code),
  CONSTRAINT orders_status_ck CHECK (status IN ('登録', '確定', '保留'))
);
COMMENT ON TABLE orders IS '受注';
COMMENT ON COLUMN orders.order_no IS '受注番号';
COMMENT ON COLUMN orders.customer_code IS '医療機関';
COMMENT ON COLUMN orders.amount IS '金額';
COMMENT ON COLUMN orders.status IS '状態';
COMMENT ON COLUMN orders.created_at IS '登録日時';

-- EN-004 商品
CREATE TABLE items (
  item_code varchar(13) NOT NULL,
  name varchar(60) NOT NULL,
  list_price numeric(10,0) NOT NULL,
  CONSTRAINT items_pk PRIMARY KEY (item_code)
);
COMMENT ON TABLE items IS '商品';
COMMENT ON COLUMN items.item_code IS '商品コード';
COMMENT ON COLUMN items.name IS '名前';
COMMENT ON COLUMN items.list_price IS '標準の単価';

-- EN-002 受注の明細
CREATE TABLE order_lines (
  order_no varchar(20) NOT NULL,
  line_no integer NOT NULL,
  item_code varchar(13) NOT NULL,
  qty integer NOT NULL,
  unit_price numeric(10,0) NOT NULL,
  CONSTRAINT order_lines_pk PRIMARY KEY (order_no, line_no),
  CONSTRAINT order_lines_order_no_fk FOREIGN KEY (order_no) REFERENCES orders (order_no),
  CONSTRAINT order_lines_item_code_fk FOREIGN KEY (item_code) REFERENCES items (item_code)
);
COMMENT ON TABLE order_lines IS '受注の明細';
COMMENT ON COLUMN order_lines.order_no IS '受注番号';
COMMENT ON COLUMN order_lines.line_no IS '行番号';
COMMENT ON COLUMN order_lines.item_code IS '商品';
COMMENT ON COLUMN order_lines.qty IS '数量';
COMMENT ON COLUMN order_lines.unit_price IS '単価';

-- EN-005 契約の単価
CREATE TABLE contract_prices (
  customer_code varchar(10) NOT NULL,
  item_code varchar(13) NOT NULL,
  unit_price numeric(10,0) NOT NULL,
  CONSTRAINT contract_prices_pk PRIMARY KEY (customer_code, item_code),
  CONSTRAINT contract_prices_customer_code_fk FOREIGN KEY (customer_code) REFERENCES customers (customer_code),
  CONSTRAINT contract_prices_item_code_fk FOREIGN KEY (item_code) REFERENCES items (item_code)
);
COMMENT ON TABLE contract_prices IS '契約の単価';
COMMENT ON COLUMN contract_prices.customer_code IS '医療機関';
COMMENT ON COLUMN contract_prices.item_code IS '商品';
COMMENT ON COLUMN contract_prices.unit_price IS '単価';

-- EN-006 出荷の指示
CREATE TABLE ship_orders (
  order_no varchar(20) NOT NULL,
  item_code varchar(13) NOT NULL,
  qty integer NOT NULL,
  sent_at timestamptz,
  CONSTRAINT ship_orders_pk PRIMARY KEY (order_no),
  CONSTRAINT ship_orders_order_no_fk FOREIGN KEY (order_no) REFERENCES orders (order_no),
  CONSTRAINT ship_orders_item_code_fk FOREIGN KEY (item_code) REFERENCES items (item_code)
);
COMMENT ON TABLE ship_orders IS '出荷の指示';
COMMENT ON COLUMN ship_orders.order_no IS '受注番号';
COMMENT ON COLUMN ship_orders.item_code IS '商品';
COMMENT ON COLUMN ship_orders.qty IS '数量';
COMMENT ON COLUMN ship_orders.sent_at IS '送った日時';

-- EN-007 出荷の実績
CREATE TABLE shipments (
  order_no varchar(20) NOT NULL,
  ship_date date NOT NULL,
  lot_no varchar(20),
  CONSTRAINT shipments_pk PRIMARY KEY (order_no),
  CONSTRAINT shipments_order_no_fk FOREIGN KEY (order_no) REFERENCES ship_orders (order_no)
);
COMMENT ON TABLE shipments IS '出荷の実績';
COMMENT ON COLUMN shipments.order_no IS '受注番号';
COMMENT ON COLUMN shipments.ship_date IS '出荷日';
COMMENT ON COLUMN shipments.lot_no IS 'ロット番号';
