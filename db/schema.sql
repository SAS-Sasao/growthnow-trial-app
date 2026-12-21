-- 生成物。手で直さない（tools/gen_ddl.py がエンティティ定義の YAML から作る）

-- EN-002 営業所
CREATE TABLE sales_offices (
  office_code varchar(4) NOT NULL,
  office_name varchar(60) NOT NULL,
  office_type varchar(32) NOT NULL,
  phone_no varchar(20),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT sales_offices_pk PRIMARY KEY (office_code),
  CONSTRAINT sales_offices_office_type_ck CHECK (office_type IN ('本社', '営業所'))
);
COMMENT ON TABLE sales_offices IS '営業所';
COMMENT ON COLUMN sales_offices.office_code IS '営業所コード';
COMMENT ON COLUMN sales_offices.office_name IS '営業所名';
COMMENT ON COLUMN sales_offices.office_type IS '拠点区分';
COMMENT ON COLUMN sales_offices.phone_no IS '電話番号';
COMMENT ON COLUMN sales_offices.created_at IS '作成日時';
COMMENT ON COLUMN sales_offices.created_by IS '作成者';
COMMENT ON COLUMN sales_offices.created_program IS '作成プログラム';
COMMENT ON COLUMN sales_offices.updated_at IS '更新日時';
COMMENT ON COLUMN sales_offices.updated_by IS '更新者';
COMMENT ON COLUMN sales_offices.updated_program IS '更新プログラム';
COMMENT ON COLUMN sales_offices.version IS '版';

-- EN-002 営業所履歴（履歴テーブル）
CREATE TABLE sales_offices_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  office_code varchar(4) NOT NULL,
  office_name varchar(60) NOT NULL,
  office_type varchar(32) NOT NULL,
  phone_no varchar(20),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT sales_offices_history_pk PRIMARY KEY (history_no),
  CONSTRAINT sales_offices_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT sales_offices_history_office_type_ck CHECK (office_type IN ('本社', '営業所'))
);
COMMENT ON TABLE sales_offices_history IS '営業所履歴';
COMMENT ON COLUMN sales_offices_history.history_no IS '履歴番号';
COMMENT ON COLUMN sales_offices_history.operation IS '操作';
COMMENT ON COLUMN sales_offices_history.office_code IS '営業所コード';
COMMENT ON COLUMN sales_offices_history.office_name IS '営業所名';
COMMENT ON COLUMN sales_offices_history.office_type IS '拠点区分';
COMMENT ON COLUMN sales_offices_history.phone_no IS '電話番号';
COMMENT ON COLUMN sales_offices_history.created_at IS '作成日時';
COMMENT ON COLUMN sales_offices_history.created_by IS '作成者';
COMMENT ON COLUMN sales_offices_history.created_program IS '作成プログラム';
COMMENT ON COLUMN sales_offices_history.updated_at IS '更新日時';
COMMENT ON COLUMN sales_offices_history.updated_by IS '更新者';
COMMENT ON COLUMN sales_offices_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN sales_offices_history.version IS '版';
CREATE INDEX sales_offices_history_key ON sales_offices_history (office_code);

-- EN-001 社員
CREATE TABLE employees (
  employee_no varchar(10) NOT NULL,
  employee_name varchar(60) NOT NULL,
  office_code varchar(4) NOT NULL,
  job_title varchar(40),
  email varchar(254),
  employment_status varchar(32) NOT NULL,
  retired_on date,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT employees_pk PRIMARY KEY (employee_no),
  CONSTRAINT employees_office_code_fk FOREIGN KEY (office_code) REFERENCES sales_offices (office_code),
  CONSTRAINT employees_employment_status_ck CHECK (employment_status IN ('在籍', '退職'))
);
COMMENT ON TABLE employees IS '社員';
COMMENT ON COLUMN employees.employee_no IS '社員番号';
COMMENT ON COLUMN employees.employee_name IS '氏名';
COMMENT ON COLUMN employees.office_code IS '所属営業所';
COMMENT ON COLUMN employees.job_title IS '役職';
COMMENT ON COLUMN employees.email IS 'メールアドレス';
COMMENT ON COLUMN employees.employment_status IS '在籍状態';
COMMENT ON COLUMN employees.retired_on IS '退職日';
COMMENT ON COLUMN employees.created_at IS '作成日時';
COMMENT ON COLUMN employees.created_by IS '作成者';
COMMENT ON COLUMN employees.created_program IS '作成プログラム';
COMMENT ON COLUMN employees.updated_at IS '更新日時';
COMMENT ON COLUMN employees.updated_by IS '更新者';
COMMENT ON COLUMN employees.updated_program IS '更新プログラム';
COMMENT ON COLUMN employees.version IS '版';

-- EN-001 社員履歴（履歴テーブル）
CREATE TABLE employees_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  employee_no varchar(10) NOT NULL,
  employee_name varchar(60) NOT NULL,
  office_code varchar(4) NOT NULL,
  job_title varchar(40),
  email varchar(254),
  employment_status varchar(32) NOT NULL,
  retired_on date,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT employees_history_pk PRIMARY KEY (history_no),
  CONSTRAINT employees_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT employees_history_employment_status_ck CHECK (employment_status IN ('在籍', '退職'))
);
COMMENT ON TABLE employees_history IS '社員履歴';
COMMENT ON COLUMN employees_history.history_no IS '履歴番号';
COMMENT ON COLUMN employees_history.operation IS '操作';
COMMENT ON COLUMN employees_history.employee_no IS '社員番号';
COMMENT ON COLUMN employees_history.employee_name IS '氏名';
COMMENT ON COLUMN employees_history.office_code IS '所属営業所';
COMMENT ON COLUMN employees_history.job_title IS '役職';
COMMENT ON COLUMN employees_history.email IS 'メールアドレス';
COMMENT ON COLUMN employees_history.employment_status IS '在籍状態';
COMMENT ON COLUMN employees_history.retired_on IS '退職日';
COMMENT ON COLUMN employees_history.created_at IS '作成日時';
COMMENT ON COLUMN employees_history.created_by IS '作成者';
COMMENT ON COLUMN employees_history.created_program IS '作成プログラム';
COMMENT ON COLUMN employees_history.updated_at IS '更新日時';
COMMENT ON COLUMN employees_history.updated_by IS '更新者';
COMMENT ON COLUMN employees_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN employees_history.version IS '版';
CREATE INDEX employees_history_key ON employees_history (employee_no);

-- EN-003 物流センター
CREATE TABLE distribution_centers (
  center_code varchar(4) NOT NULL,
  center_name varchar(60) NOT NULL,
  wms_site_code varchar(20),
  saturday_open boolean NOT NULL,
  center_status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT distribution_centers_pk PRIMARY KEY (center_code),
  CONSTRAINT distribution_centers_center_status_ck CHECK (center_status IN ('稼働', '停止'))
);
COMMENT ON TABLE distribution_centers IS '物流センター';
COMMENT ON COLUMN distribution_centers.center_code IS '物流センターコード';
COMMENT ON COLUMN distribution_centers.center_name IS '物流センター名';
COMMENT ON COLUMN distribution_centers.wms_site_code IS '倉庫拠点コード';
COMMENT ON COLUMN distribution_centers.saturday_open IS '土曜稼働';
COMMENT ON COLUMN distribution_centers.center_status IS '稼働状態';
COMMENT ON COLUMN distribution_centers.created_at IS '作成日時';
COMMENT ON COLUMN distribution_centers.created_by IS '作成者';
COMMENT ON COLUMN distribution_centers.created_program IS '作成プログラム';
COMMENT ON COLUMN distribution_centers.updated_at IS '更新日時';
COMMENT ON COLUMN distribution_centers.updated_by IS '更新者';
COMMENT ON COLUMN distribution_centers.updated_program IS '更新プログラム';
COMMENT ON COLUMN distribution_centers.version IS '版';

-- EN-003 物流センター履歴（履歴テーブル）
CREATE TABLE distribution_centers_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  center_code varchar(4) NOT NULL,
  center_name varchar(60) NOT NULL,
  wms_site_code varchar(20),
  saturday_open boolean NOT NULL,
  center_status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT distribution_centers_history_pk PRIMARY KEY (history_no),
  CONSTRAINT distribution_centers_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT distribution_centers_history_center_status_ck CHECK (center_status IN ('稼働', '停止'))
);
COMMENT ON TABLE distribution_centers_history IS '物流センター履歴';
COMMENT ON COLUMN distribution_centers_history.history_no IS '履歴番号';
COMMENT ON COLUMN distribution_centers_history.operation IS '操作';
COMMENT ON COLUMN distribution_centers_history.center_code IS '物流センターコード';
COMMENT ON COLUMN distribution_centers_history.center_name IS '物流センター名';
COMMENT ON COLUMN distribution_centers_history.wms_site_code IS '倉庫拠点コード';
COMMENT ON COLUMN distribution_centers_history.saturday_open IS '土曜稼働';
COMMENT ON COLUMN distribution_centers_history.center_status IS '稼働状態';
COMMENT ON COLUMN distribution_centers_history.created_at IS '作成日時';
COMMENT ON COLUMN distribution_centers_history.created_by IS '作成者';
COMMENT ON COLUMN distribution_centers_history.created_program IS '作成プログラム';
COMMENT ON COLUMN distribution_centers_history.updated_at IS '更新日時';
COMMENT ON COLUMN distribution_centers_history.updated_by IS '更新者';
COMMENT ON COLUMN distribution_centers_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN distribution_centers_history.version IS '版';
CREATE INDEX distribution_centers_history_key ON distribution_centers_history (center_code);

-- EN-011 請求先
CREATE TABLE billing_parties (
  billing_code varchar(10) NOT NULL,
  billing_name varchar(100) NOT NULL,
  billing_type varchar(32) NOT NULL,
  attention varchar(60),
  postal_code varchar(8) NOT NULL,
  address varchar(200) NOT NULL,
  phone_no varchar(20),
  invoice_email varchar(254),
  payer_name_kana varchar(100),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT billing_parties_pk PRIMARY KEY (billing_code),
  CONSTRAINT billing_parties_billing_type_ck CHECK (billing_type IN ('医療機関ごと', '法人一括'))
);
COMMENT ON TABLE billing_parties IS '請求先';
COMMENT ON COLUMN billing_parties.billing_code IS '請求先コード';
COMMENT ON COLUMN billing_parties.billing_name IS '請求先名';
COMMENT ON COLUMN billing_parties.billing_type IS '請求区分';
COMMENT ON COLUMN billing_parties.attention IS '宛名部署';
COMMENT ON COLUMN billing_parties.postal_code IS '郵便番号';
COMMENT ON COLUMN billing_parties.address IS '住所';
COMMENT ON COLUMN billing_parties.phone_no IS '電話番号';
COMMENT ON COLUMN billing_parties.invoice_email IS '請求書通知メールアドレス';
COMMENT ON COLUMN billing_parties.payer_name_kana IS '振込名義カナ';
COMMENT ON COLUMN billing_parties.created_at IS '作成日時';
COMMENT ON COLUMN billing_parties.created_by IS '作成者';
COMMENT ON COLUMN billing_parties.created_program IS '作成プログラム';
COMMENT ON COLUMN billing_parties.updated_at IS '更新日時';
COMMENT ON COLUMN billing_parties.updated_by IS '更新者';
COMMENT ON COLUMN billing_parties.updated_program IS '更新プログラム';
COMMENT ON COLUMN billing_parties.version IS '版';

-- EN-011 請求先履歴（履歴テーブル）
CREATE TABLE billing_parties_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  billing_code varchar(10) NOT NULL,
  billing_name varchar(100) NOT NULL,
  billing_type varchar(32) NOT NULL,
  attention varchar(60),
  postal_code varchar(8) NOT NULL,
  address varchar(200) NOT NULL,
  phone_no varchar(20),
  invoice_email varchar(254),
  payer_name_kana varchar(100),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT billing_parties_history_pk PRIMARY KEY (history_no),
  CONSTRAINT billing_parties_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT billing_parties_history_billing_type_ck CHECK (billing_type IN ('医療機関ごと', '法人一括'))
);
COMMENT ON TABLE billing_parties_history IS '請求先履歴';
COMMENT ON COLUMN billing_parties_history.history_no IS '履歴番号';
COMMENT ON COLUMN billing_parties_history.operation IS '操作';
COMMENT ON COLUMN billing_parties_history.billing_code IS '請求先コード';
COMMENT ON COLUMN billing_parties_history.billing_name IS '請求先名';
COMMENT ON COLUMN billing_parties_history.billing_type IS '請求区分';
COMMENT ON COLUMN billing_parties_history.attention IS '宛名部署';
COMMENT ON COLUMN billing_parties_history.postal_code IS '郵便番号';
COMMENT ON COLUMN billing_parties_history.address IS '住所';
COMMENT ON COLUMN billing_parties_history.phone_no IS '電話番号';
COMMENT ON COLUMN billing_parties_history.invoice_email IS '請求書通知メールアドレス';
COMMENT ON COLUMN billing_parties_history.payer_name_kana IS '振込名義カナ';
COMMENT ON COLUMN billing_parties_history.created_at IS '作成日時';
COMMENT ON COLUMN billing_parties_history.created_by IS '作成者';
COMMENT ON COLUMN billing_parties_history.created_program IS '作成プログラム';
COMMENT ON COLUMN billing_parties_history.updated_at IS '更新日時';
COMMENT ON COLUMN billing_parties_history.updated_by IS '更新者';
COMMENT ON COLUMN billing_parties_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN billing_parties_history.version IS '版';
CREATE INDEX billing_parties_history_key ON billing_parties_history (billing_code);

-- EN-008 医療機関
CREATE TABLE medical_institutions (
  institution_code varchar(10) NOT NULL,
  institution_name varchar(100) NOT NULL,
  institution_name_kana varchar(100),
  institution_type varchar(32) NOT NULL,
  billing_code varchar(10) NOT NULL,
  office_code varchar(4) NOT NULL,
  sales_rep_no varchar(10),
  closing_day_type varchar(32) NOT NULL,
  invoice_mail_required boolean NOT NULL,
  lot_on_invoice boolean NOT NULL,
  consignment_enabled boolean NOT NULL,
  web_order_enabled boolean NOT NULL,
  edi_enabled boolean NOT NULL,
  edi_partner_code varchar(20),
  postal_code varchar(8),
  address varchar(200),
  phone_no varchar(20),
  trade_status varchar(32) NOT NULL,
  trade_stopped_on date,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT medical_institutions_pk PRIMARY KEY (institution_code),
  CONSTRAINT medical_institutions_institution_type_ck CHECK (institution_type IN ('病院', '診療所', '調剤薬局')),
  CONSTRAINT medical_institutions_billing_code_fk FOREIGN KEY (billing_code) REFERENCES billing_parties (billing_code),
  CONSTRAINT medical_institutions_office_code_fk FOREIGN KEY (office_code) REFERENCES sales_offices (office_code),
  CONSTRAINT medical_institutions_sales_rep_no_fk FOREIGN KEY (sales_rep_no) REFERENCES employees (employee_no),
  CONSTRAINT medical_institutions_closing_day_type_ck CHECK (closing_day_type IN ('月末', '20日', '25日')),
  CONSTRAINT medical_institutions_trade_status_ck CHECK (trade_status IN ('取引中', '取引停止'))
);
COMMENT ON TABLE medical_institutions IS '医療機関';
COMMENT ON COLUMN medical_institutions.institution_code IS '医療機関コード';
COMMENT ON COLUMN medical_institutions.institution_name IS '医療機関名';
COMMENT ON COLUMN medical_institutions.institution_name_kana IS '医療機関名カナ';
COMMENT ON COLUMN medical_institutions.institution_type IS '医療機関種別';
COMMENT ON COLUMN medical_institutions.billing_code IS '請求先';
COMMENT ON COLUMN medical_institutions.office_code IS '担当営業所';
COMMENT ON COLUMN medical_institutions.sales_rep_no IS '担当営業';
COMMENT ON COLUMN medical_institutions.closing_day_type IS '締め日区分';
COMMENT ON COLUMN medical_institutions.invoice_mail_required IS '請求書郵送要否';
COMMENT ON COLUMN medical_institutions.lot_on_invoice IS 'ロット番号記載要否';
COMMENT ON COLUMN medical_institutions.consignment_enabled IS '預託在庫有無';
COMMENT ON COLUMN medical_institutions.web_order_enabled IS 'Web 注文可否';
COMMENT ON COLUMN medical_institutions.edi_enabled IS 'EDI 接続有無';
COMMENT ON COLUMN medical_institutions.edi_partner_code IS 'EDI 取引先コード';
COMMENT ON COLUMN medical_institutions.postal_code IS '郵便番号';
COMMENT ON COLUMN medical_institutions.address IS '住所';
COMMENT ON COLUMN medical_institutions.phone_no IS '電話番号';
COMMENT ON COLUMN medical_institutions.trade_status IS '取引状態';
COMMENT ON COLUMN medical_institutions.trade_stopped_on IS '取引停止日';
COMMENT ON COLUMN medical_institutions.created_at IS '作成日時';
COMMENT ON COLUMN medical_institutions.created_by IS '作成者';
COMMENT ON COLUMN medical_institutions.created_program IS '作成プログラム';
COMMENT ON COLUMN medical_institutions.updated_at IS '更新日時';
COMMENT ON COLUMN medical_institutions.updated_by IS '更新者';
COMMENT ON COLUMN medical_institutions.updated_program IS '更新プログラム';
COMMENT ON COLUMN medical_institutions.version IS '版';

-- EN-008 医療機関履歴（履歴テーブル）
CREATE TABLE medical_institutions_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  institution_code varchar(10) NOT NULL,
  institution_name varchar(100) NOT NULL,
  institution_name_kana varchar(100),
  institution_type varchar(32) NOT NULL,
  billing_code varchar(10) NOT NULL,
  office_code varchar(4) NOT NULL,
  sales_rep_no varchar(10),
  closing_day_type varchar(32) NOT NULL,
  invoice_mail_required boolean NOT NULL,
  lot_on_invoice boolean NOT NULL,
  consignment_enabled boolean NOT NULL,
  web_order_enabled boolean NOT NULL,
  edi_enabled boolean NOT NULL,
  edi_partner_code varchar(20),
  postal_code varchar(8),
  address varchar(200),
  phone_no varchar(20),
  trade_status varchar(32) NOT NULL,
  trade_stopped_on date,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT medical_institutions_history_pk PRIMARY KEY (history_no),
  CONSTRAINT medical_institutions_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT medical_institutions_history_institution_type_ck CHECK (institution_type IN ('病院', '診療所', '調剤薬局')),
  CONSTRAINT medical_institutions_history_closing_day_type_ck CHECK (closing_day_type IN ('月末', '20日', '25日')),
  CONSTRAINT medical_institutions_history_trade_status_ck CHECK (trade_status IN ('取引中', '取引停止'))
);
COMMENT ON TABLE medical_institutions_history IS '医療機関履歴';
COMMENT ON COLUMN medical_institutions_history.history_no IS '履歴番号';
COMMENT ON COLUMN medical_institutions_history.operation IS '操作';
COMMENT ON COLUMN medical_institutions_history.institution_code IS '医療機関コード';
COMMENT ON COLUMN medical_institutions_history.institution_name IS '医療機関名';
COMMENT ON COLUMN medical_institutions_history.institution_name_kana IS '医療機関名カナ';
COMMENT ON COLUMN medical_institutions_history.institution_type IS '医療機関種別';
COMMENT ON COLUMN medical_institutions_history.billing_code IS '請求先';
COMMENT ON COLUMN medical_institutions_history.office_code IS '担当営業所';
COMMENT ON COLUMN medical_institutions_history.sales_rep_no IS '担当営業';
COMMENT ON COLUMN medical_institutions_history.closing_day_type IS '締め日区分';
COMMENT ON COLUMN medical_institutions_history.invoice_mail_required IS '請求書郵送要否';
COMMENT ON COLUMN medical_institutions_history.lot_on_invoice IS 'ロット番号記載要否';
COMMENT ON COLUMN medical_institutions_history.consignment_enabled IS '預託在庫有無';
COMMENT ON COLUMN medical_institutions_history.web_order_enabled IS 'Web 注文可否';
COMMENT ON COLUMN medical_institutions_history.edi_enabled IS 'EDI 接続有無';
COMMENT ON COLUMN medical_institutions_history.edi_partner_code IS 'EDI 取引先コード';
COMMENT ON COLUMN medical_institutions_history.postal_code IS '郵便番号';
COMMENT ON COLUMN medical_institutions_history.address IS '住所';
COMMENT ON COLUMN medical_institutions_history.phone_no IS '電話番号';
COMMENT ON COLUMN medical_institutions_history.trade_status IS '取引状態';
COMMENT ON COLUMN medical_institutions_history.trade_stopped_on IS '取引停止日';
COMMENT ON COLUMN medical_institutions_history.created_at IS '作成日時';
COMMENT ON COLUMN medical_institutions_history.created_by IS '作成者';
COMMENT ON COLUMN medical_institutions_history.created_program IS '作成プログラム';
COMMENT ON COLUMN medical_institutions_history.updated_at IS '更新日時';
COMMENT ON COLUMN medical_institutions_history.updated_by IS '更新者';
COMMENT ON COLUMN medical_institutions_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN medical_institutions_history.version IS '版';
CREATE INDEX medical_institutions_history_key ON medical_institutions_history (institution_code);

-- EN-010 医療機関担当者
CREATE TABLE institution_contacts (
  contact_no varchar(12) NOT NULL,
  institution_code varchar(10) NOT NULL,
  contact_name varchar(60) NOT NULL,
  department_name varchar(60),
  email varchar(254) NOT NULL,
  invoice_recipient boolean NOT NULL,
  contact_status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT institution_contacts_pk PRIMARY KEY (contact_no),
  CONSTRAINT institution_contacts_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institutions (institution_code),
  CONSTRAINT institution_contacts_contact_status_ck CHECK (contact_status IN ('担当中', '担当外'))
);
COMMENT ON TABLE institution_contacts IS '医療機関担当者';
COMMENT ON COLUMN institution_contacts.contact_no IS '医療機関担当者番号';
COMMENT ON COLUMN institution_contacts.institution_code IS '医療機関';
COMMENT ON COLUMN institution_contacts.contact_name IS '氏名';
COMMENT ON COLUMN institution_contacts.department_name IS '部署名';
COMMENT ON COLUMN institution_contacts.email IS 'メールアドレス';
COMMENT ON COLUMN institution_contacts.invoice_recipient IS '請求書受取';
COMMENT ON COLUMN institution_contacts.contact_status IS '担当状態';
COMMENT ON COLUMN institution_contacts.created_at IS '作成日時';
COMMENT ON COLUMN institution_contacts.created_by IS '作成者';
COMMENT ON COLUMN institution_contacts.created_program IS '作成プログラム';
COMMENT ON COLUMN institution_contacts.updated_at IS '更新日時';
COMMENT ON COLUMN institution_contacts.updated_by IS '更新者';
COMMENT ON COLUMN institution_contacts.updated_program IS '更新プログラム';
COMMENT ON COLUMN institution_contacts.version IS '版';

-- EN-010 医療機関担当者履歴（履歴テーブル）
CREATE TABLE institution_contacts_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  contact_no varchar(12) NOT NULL,
  institution_code varchar(10) NOT NULL,
  contact_name varchar(60) NOT NULL,
  department_name varchar(60),
  email varchar(254) NOT NULL,
  invoice_recipient boolean NOT NULL,
  contact_status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT institution_contacts_history_pk PRIMARY KEY (history_no),
  CONSTRAINT institution_contacts_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT institution_contacts_history_contact_status_ck CHECK (contact_status IN ('担当中', '担当外'))
);
COMMENT ON TABLE institution_contacts_history IS '医療機関担当者履歴';
COMMENT ON COLUMN institution_contacts_history.history_no IS '履歴番号';
COMMENT ON COLUMN institution_contacts_history.operation IS '操作';
COMMENT ON COLUMN institution_contacts_history.contact_no IS '医療機関担当者番号';
COMMENT ON COLUMN institution_contacts_history.institution_code IS '医療機関';
COMMENT ON COLUMN institution_contacts_history.contact_name IS '氏名';
COMMENT ON COLUMN institution_contacts_history.department_name IS '部署名';
COMMENT ON COLUMN institution_contacts_history.email IS 'メールアドレス';
COMMENT ON COLUMN institution_contacts_history.invoice_recipient IS '請求書受取';
COMMENT ON COLUMN institution_contacts_history.contact_status IS '担当状態';
COMMENT ON COLUMN institution_contacts_history.created_at IS '作成日時';
COMMENT ON COLUMN institution_contacts_history.created_by IS '作成者';
COMMENT ON COLUMN institution_contacts_history.created_program IS '作成プログラム';
COMMENT ON COLUMN institution_contacts_history.updated_at IS '更新日時';
COMMENT ON COLUMN institution_contacts_history.updated_by IS '更新者';
COMMENT ON COLUMN institution_contacts_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN institution_contacts_history.version IS '版';
CREATE INDEX institution_contacts_history_key ON institution_contacts_history (contact_no);

-- EN-004 利用者
CREATE TABLE users (
  user_id varchar(36) NOT NULL,
  user_type varchar(32) NOT NULL,
  employee_no varchar(10),
  contact_no varchar(12),
  login_id varchar(254) NOT NULL,
  idp_subject varchar(255),
  mfa_required boolean NOT NULL,
  user_status varchar(32) NOT NULL,
  suspended_on date,
  last_login_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT users_pk PRIMARY KEY (user_id),
  CONSTRAINT users_user_type_ck CHECK (user_type IN ('社員', '医療機関担当者')),
  CONSTRAINT users_employee_no_fk FOREIGN KEY (employee_no) REFERENCES employees (employee_no),
  CONSTRAINT users_contact_no_fk FOREIGN KEY (contact_no) REFERENCES institution_contacts (contact_no),
  CONSTRAINT users_login_id_uq UNIQUE (login_id),
  CONSTRAINT users_user_status_ck CHECK (user_status IN ('利用中', '停止'))
);
COMMENT ON TABLE users IS '利用者';
COMMENT ON COLUMN users.user_id IS '利用者 ID';
COMMENT ON COLUMN users.user_type IS '利用者区分';
COMMENT ON COLUMN users.employee_no IS '社員番号';
COMMENT ON COLUMN users.contact_no IS '医療機関担当者番号';
COMMENT ON COLUMN users.login_id IS 'ログイン ID';
COMMENT ON COLUMN users.idp_subject IS '認証連携 ID';
COMMENT ON COLUMN users.mfa_required IS '多要素認証要否';
COMMENT ON COLUMN users.user_status IS '利用状態';
COMMENT ON COLUMN users.suspended_on IS '停止日';
COMMENT ON COLUMN users.last_login_at IS '最終ログイン日時';
COMMENT ON COLUMN users.created_at IS '作成日時';
COMMENT ON COLUMN users.created_by IS '作成者';
COMMENT ON COLUMN users.created_program IS '作成プログラム';
COMMENT ON COLUMN users.updated_at IS '更新日時';
COMMENT ON COLUMN users.updated_by IS '更新者';
COMMENT ON COLUMN users.updated_program IS '更新プログラム';
COMMENT ON COLUMN users.version IS '版';

-- EN-004 利用者履歴（履歴テーブル）
CREATE TABLE users_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  user_id varchar(36) NOT NULL,
  user_type varchar(32) NOT NULL,
  employee_no varchar(10),
  contact_no varchar(12),
  login_id varchar(254) NOT NULL,
  idp_subject varchar(255),
  mfa_required boolean NOT NULL,
  user_status varchar(32) NOT NULL,
  suspended_on date,
  last_login_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT users_history_pk PRIMARY KEY (history_no),
  CONSTRAINT users_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT users_history_user_type_ck CHECK (user_type IN ('社員', '医療機関担当者')),
  CONSTRAINT users_history_user_status_ck CHECK (user_status IN ('利用中', '停止'))
);
COMMENT ON TABLE users_history IS '利用者履歴';
COMMENT ON COLUMN users_history.history_no IS '履歴番号';
COMMENT ON COLUMN users_history.operation IS '操作';
COMMENT ON COLUMN users_history.user_id IS '利用者 ID';
COMMENT ON COLUMN users_history.user_type IS '利用者区分';
COMMENT ON COLUMN users_history.employee_no IS '社員番号';
COMMENT ON COLUMN users_history.contact_no IS '医療機関担当者番号';
COMMENT ON COLUMN users_history.login_id IS 'ログイン ID';
COMMENT ON COLUMN users_history.idp_subject IS '認証連携 ID';
COMMENT ON COLUMN users_history.mfa_required IS '多要素認証要否';
COMMENT ON COLUMN users_history.user_status IS '利用状態';
COMMENT ON COLUMN users_history.suspended_on IS '停止日';
COMMENT ON COLUMN users_history.last_login_at IS '最終ログイン日時';
COMMENT ON COLUMN users_history.created_at IS '作成日時';
COMMENT ON COLUMN users_history.created_by IS '作成者';
COMMENT ON COLUMN users_history.created_program IS '作成プログラム';
COMMENT ON COLUMN users_history.updated_at IS '更新日時';
COMMENT ON COLUMN users_history.updated_by IS '更新者';
COMMENT ON COLUMN users_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN users_history.version IS '版';
CREATE INDEX users_history_key ON users_history (user_id);

-- EN-005 役割
CREATE TABLE roles (
  role_code varchar(20) NOT NULL,
  role_name varchar(60) NOT NULL,
  user_type varchar(32) NOT NULL,
  role_description varchar(400),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT roles_pk PRIMARY KEY (role_code),
  CONSTRAINT roles_user_type_ck CHECK (user_type IN ('社員', '医療機関担当者'))
);
COMMENT ON TABLE roles IS '役割';
COMMENT ON COLUMN roles.role_code IS '役割コード';
COMMENT ON COLUMN roles.role_name IS '役割名';
COMMENT ON COLUMN roles.user_type IS '利用者区分';
COMMENT ON COLUMN roles.role_description IS '説明';
COMMENT ON COLUMN roles.created_at IS '作成日時';
COMMENT ON COLUMN roles.created_by IS '作成者';
COMMENT ON COLUMN roles.created_program IS '作成プログラム';
COMMENT ON COLUMN roles.updated_at IS '更新日時';
COMMENT ON COLUMN roles.updated_by IS '更新者';
COMMENT ON COLUMN roles.updated_program IS '更新プログラム';
COMMENT ON COLUMN roles.version IS '版';

-- EN-005 役割履歴（履歴テーブル）
CREATE TABLE roles_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  role_code varchar(20) NOT NULL,
  role_name varchar(60) NOT NULL,
  user_type varchar(32) NOT NULL,
  role_description varchar(400),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT roles_history_pk PRIMARY KEY (history_no),
  CONSTRAINT roles_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT roles_history_user_type_ck CHECK (user_type IN ('社員', '医療機関担当者'))
);
COMMENT ON TABLE roles_history IS '役割履歴';
COMMENT ON COLUMN roles_history.history_no IS '履歴番号';
COMMENT ON COLUMN roles_history.operation IS '操作';
COMMENT ON COLUMN roles_history.role_code IS '役割コード';
COMMENT ON COLUMN roles_history.role_name IS '役割名';
COMMENT ON COLUMN roles_history.user_type IS '利用者区分';
COMMENT ON COLUMN roles_history.role_description IS '説明';
COMMENT ON COLUMN roles_history.created_at IS '作成日時';
COMMENT ON COLUMN roles_history.created_by IS '作成者';
COMMENT ON COLUMN roles_history.created_program IS '作成プログラム';
COMMENT ON COLUMN roles_history.updated_at IS '更新日時';
COMMENT ON COLUMN roles_history.updated_by IS '更新者';
COMMENT ON COLUMN roles_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN roles_history.version IS '版';
CREATE INDEX roles_history_key ON roles_history (role_code);

-- EN-006 利用者役割
CREATE TABLE user_roles (
  user_id varchar(36) NOT NULL,
  role_code varchar(20) NOT NULL,
  granted_on date NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT user_roles_pk PRIMARY KEY (user_id, role_code),
  CONSTRAINT user_roles_user_id_fk FOREIGN KEY (user_id) REFERENCES users (user_id),
  CONSTRAINT user_roles_role_code_fk FOREIGN KEY (role_code) REFERENCES roles (role_code)
);
COMMENT ON TABLE user_roles IS '利用者役割';
COMMENT ON COLUMN user_roles.user_id IS '利用者 ID';
COMMENT ON COLUMN user_roles.role_code IS '役割コード';
COMMENT ON COLUMN user_roles.granted_on IS '付与日';
COMMENT ON COLUMN user_roles.created_at IS '作成日時';
COMMENT ON COLUMN user_roles.created_by IS '作成者';
COMMENT ON COLUMN user_roles.created_program IS '作成プログラム';
COMMENT ON COLUMN user_roles.updated_at IS '更新日時';
COMMENT ON COLUMN user_roles.updated_by IS '更新者';
COMMENT ON COLUMN user_roles.updated_program IS '更新プログラム';
COMMENT ON COLUMN user_roles.version IS '版';

-- EN-006 利用者役割履歴（履歴テーブル）
CREATE TABLE user_roles_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  user_id varchar(36) NOT NULL,
  role_code varchar(20) NOT NULL,
  granted_on date NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT user_roles_history_pk PRIMARY KEY (history_no),
  CONSTRAINT user_roles_history_operation_ck CHECK (operation IN ('登録', '更新', '削除'))
);
COMMENT ON TABLE user_roles_history IS '利用者役割履歴';
COMMENT ON COLUMN user_roles_history.history_no IS '履歴番号';
COMMENT ON COLUMN user_roles_history.operation IS '操作';
COMMENT ON COLUMN user_roles_history.user_id IS '利用者 ID';
COMMENT ON COLUMN user_roles_history.role_code IS '役割コード';
COMMENT ON COLUMN user_roles_history.granted_on IS '付与日';
COMMENT ON COLUMN user_roles_history.created_at IS '作成日時';
COMMENT ON COLUMN user_roles_history.created_by IS '作成者';
COMMENT ON COLUMN user_roles_history.created_program IS '作成プログラム';
COMMENT ON COLUMN user_roles_history.updated_at IS '更新日時';
COMMENT ON COLUMN user_roles_history.updated_by IS '更新者';
COMMENT ON COLUMN user_roles_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN user_roles_history.version IS '版';
CREATE INDEX user_roles_history_key ON user_roles_history (user_id, role_code);

-- EN-007 操作記録
CREATE SEQUENCE operation_logs_log_no_seq;
COMMENT ON SEQUENCE operation_logs_log_no_seq IS '操作記録番号';
CREATE TABLE operation_logs (
  log_no bigint NOT NULL DEFAULT nextval('operation_logs_log_no_seq'),
  user_id varchar(36) NOT NULL,
  operated_at timestamptz NOT NULL,
  operation_type varchar(32) NOT NULL,
  function_id varchar(16) NOT NULL,
  target_table varchar(64),
  target_key varchar(100),
  institution_code varchar(10),
  result varchar(32) NOT NULL,
  operation_detail text,
  client_address varchar(45),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT operation_logs_pk PRIMARY KEY (log_no),
  CONSTRAINT operation_logs_user_id_fk FOREIGN KEY (user_id) REFERENCES users (user_id),
  CONSTRAINT operation_logs_operation_type_ck CHECK (operation_type IN ('登録', '変更', '取り消し', '出力', '参照', 'ログイン', 'ログアウト')),
  CONSTRAINT operation_logs_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institutions (institution_code),
  CONSTRAINT operation_logs_result_ck CHECK (result IN ('成功', '拒否'))
);
COMMENT ON TABLE operation_logs IS '操作記録';
COMMENT ON COLUMN operation_logs.log_no IS '操作記録番号。シーケンス operation_logs_log_no_seq から取る';
COMMENT ON COLUMN operation_logs.user_id IS '利用者 ID';
COMMENT ON COLUMN operation_logs.operated_at IS '操作日時';
COMMENT ON COLUMN operation_logs.operation_type IS '操作種別';
COMMENT ON COLUMN operation_logs.function_id IS '機能 ID';
COMMENT ON COLUMN operation_logs.target_table IS '対象データ';
COMMENT ON COLUMN operation_logs.target_key IS '対象キー';
COMMENT ON COLUMN operation_logs.institution_code IS '対象医療機関';
COMMENT ON COLUMN operation_logs.result IS '結果';
COMMENT ON COLUMN operation_logs.operation_detail IS '操作内容';
COMMENT ON COLUMN operation_logs.client_address IS '接続元';
COMMENT ON COLUMN operation_logs.created_at IS '作成日時';
COMMENT ON COLUMN operation_logs.created_by IS '作成者';
COMMENT ON COLUMN operation_logs.created_program IS '作成プログラム';
COMMENT ON COLUMN operation_logs.updated_at IS '更新日時';
COMMENT ON COLUMN operation_logs.updated_by IS '更新者';
COMMENT ON COLUMN operation_logs.updated_program IS '更新プログラム';
COMMENT ON COLUMN operation_logs.version IS '版';

-- EN-009 納品先
CREATE TABLE delivery_destinations (
  destination_code varchar(14) NOT NULL,
  institution_code varchar(10) NOT NULL,
  destination_name varchar(100) NOT NULL,
  postal_code varchar(8),
  address varchar(200) NOT NULL,
  phone_no varchar(20),
  center_code varchar(4) NOT NULL,
  destination_status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT delivery_destinations_pk PRIMARY KEY (destination_code),
  CONSTRAINT delivery_destinations_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institutions (institution_code),
  CONSTRAINT delivery_destinations_center_code_fk FOREIGN KEY (center_code) REFERENCES distribution_centers (center_code),
  CONSTRAINT delivery_destinations_destination_status_ck CHECK (destination_status IN ('利用中', '停止'))
);
COMMENT ON TABLE delivery_destinations IS '納品先';
COMMENT ON COLUMN delivery_destinations.destination_code IS '納品先コード';
COMMENT ON COLUMN delivery_destinations.institution_code IS '医療機関';
COMMENT ON COLUMN delivery_destinations.destination_name IS '納品先名';
COMMENT ON COLUMN delivery_destinations.postal_code IS '郵便番号';
COMMENT ON COLUMN delivery_destinations.address IS '住所';
COMMENT ON COLUMN delivery_destinations.phone_no IS '電話番号';
COMMENT ON COLUMN delivery_destinations.center_code IS '出荷物流センター';
COMMENT ON COLUMN delivery_destinations.destination_status IS '利用状態';
COMMENT ON COLUMN delivery_destinations.created_at IS '作成日時';
COMMENT ON COLUMN delivery_destinations.created_by IS '作成者';
COMMENT ON COLUMN delivery_destinations.created_program IS '作成プログラム';
COMMENT ON COLUMN delivery_destinations.updated_at IS '更新日時';
COMMENT ON COLUMN delivery_destinations.updated_by IS '更新者';
COMMENT ON COLUMN delivery_destinations.updated_program IS '更新プログラム';
COMMENT ON COLUMN delivery_destinations.version IS '版';

-- EN-009 納品先履歴（履歴テーブル）
CREATE TABLE delivery_destinations_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  destination_code varchar(14) NOT NULL,
  institution_code varchar(10) NOT NULL,
  destination_name varchar(100) NOT NULL,
  postal_code varchar(8),
  address varchar(200) NOT NULL,
  phone_no varchar(20),
  center_code varchar(4) NOT NULL,
  destination_status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT delivery_destinations_history_pk PRIMARY KEY (history_no),
  CONSTRAINT delivery_destinations_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT delivery_destinations_history_destination_status_ck CHECK (destination_status IN ('利用中', '停止'))
);
COMMENT ON TABLE delivery_destinations_history IS '納品先履歴';
COMMENT ON COLUMN delivery_destinations_history.history_no IS '履歴番号';
COMMENT ON COLUMN delivery_destinations_history.operation IS '操作';
COMMENT ON COLUMN delivery_destinations_history.destination_code IS '納品先コード';
COMMENT ON COLUMN delivery_destinations_history.institution_code IS '医療機関';
COMMENT ON COLUMN delivery_destinations_history.destination_name IS '納品先名';
COMMENT ON COLUMN delivery_destinations_history.postal_code IS '郵便番号';
COMMENT ON COLUMN delivery_destinations_history.address IS '住所';
COMMENT ON COLUMN delivery_destinations_history.phone_no IS '電話番号';
COMMENT ON COLUMN delivery_destinations_history.center_code IS '出荷物流センター';
COMMENT ON COLUMN delivery_destinations_history.destination_status IS '利用状態';
COMMENT ON COLUMN delivery_destinations_history.created_at IS '作成日時';
COMMENT ON COLUMN delivery_destinations_history.created_by IS '作成者';
COMMENT ON COLUMN delivery_destinations_history.created_program IS '作成プログラム';
COMMENT ON COLUMN delivery_destinations_history.updated_at IS '更新日時';
COMMENT ON COLUMN delivery_destinations_history.updated_by IS '更新者';
COMMENT ON COLUMN delivery_destinations_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN delivery_destinations_history.version IS '版';
CREATE INDEX delivery_destinations_history_key ON delivery_destinations_history (destination_code);

-- EN-015 医療機器分類
CREATE TABLE device_classes (
  class_code varchar(2) NOT NULL,
  class_name varchar(40) NOT NULL,
  class_rank integer NOT NULL,
  license_check_required boolean NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT device_classes_pk PRIMARY KEY (class_code)
);
COMMENT ON TABLE device_classes IS '医療機器分類';
COMMENT ON COLUMN device_classes.class_code IS '分類コード';
COMMENT ON COLUMN device_classes.class_name IS '分類名';
COMMENT ON COLUMN device_classes.class_rank IS '管理段階';
COMMENT ON COLUMN device_classes.license_check_required IS '販売許可確認要否';
COMMENT ON COLUMN device_classes.created_at IS '作成日時';
COMMENT ON COLUMN device_classes.created_by IS '作成者';
COMMENT ON COLUMN device_classes.created_program IS '作成プログラム';
COMMENT ON COLUMN device_classes.updated_at IS '更新日時';
COMMENT ON COLUMN device_classes.updated_by IS '更新者';
COMMENT ON COLUMN device_classes.updated_program IS '更新プログラム';
COMMENT ON COLUMN device_classes.version IS '版';

-- EN-013 販売許可種別
CREATE TABLE license_types (
  license_type_code varchar(4) NOT NULL,
  license_type_name varchar(60) NOT NULL,
  max_class_code varchar(2) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT license_types_pk PRIMARY KEY (license_type_code),
  CONSTRAINT license_types_max_class_code_fk FOREIGN KEY (max_class_code) REFERENCES device_classes (class_code)
);
COMMENT ON TABLE license_types IS '販売許可種別';
COMMENT ON COLUMN license_types.license_type_code IS '許可種別コード';
COMMENT ON COLUMN license_types.license_type_name IS '許可種別名';
COMMENT ON COLUMN license_types.max_class_code IS '上限医療機器分類';
COMMENT ON COLUMN license_types.created_at IS '作成日時';
COMMENT ON COLUMN license_types.created_by IS '作成者';
COMMENT ON COLUMN license_types.created_program IS '作成プログラム';
COMMENT ON COLUMN license_types.updated_at IS '更新日時';
COMMENT ON COLUMN license_types.updated_by IS '更新者';
COMMENT ON COLUMN license_types.updated_program IS '更新プログラム';
COMMENT ON COLUMN license_types.version IS '版';

-- EN-012 販売許可
CREATE TABLE sales_licenses (
  institution_code varchar(10) NOT NULL,
  license_type_code varchar(4) NOT NULL,
  valid_from date NOT NULL,
  valid_to date NOT NULL,
  license_no varchar(40) NOT NULL,
  verified_on date NOT NULL,
  verified_by varchar(36) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT sales_licenses_pk PRIMARY KEY (institution_code, license_type_code, valid_from),
  CONSTRAINT sales_licenses_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institutions (institution_code),
  CONSTRAINT sales_licenses_license_type_code_fk FOREIGN KEY (license_type_code) REFERENCES license_types (license_type_code),
  CONSTRAINT sales_licenses_verified_by_fk FOREIGN KEY (verified_by) REFERENCES users (user_id)
);
COMMENT ON TABLE sales_licenses IS '販売許可';
COMMENT ON COLUMN sales_licenses.institution_code IS '医療機関';
COMMENT ON COLUMN sales_licenses.license_type_code IS '許可種別';
COMMENT ON COLUMN sales_licenses.valid_from IS '有効開始日';
COMMENT ON COLUMN sales_licenses.valid_to IS '有効期限';
COMMENT ON COLUMN sales_licenses.license_no IS '許可番号';
COMMENT ON COLUMN sales_licenses.verified_on IS '確認日';
COMMENT ON COLUMN sales_licenses.verified_by IS '確認者';
COMMENT ON COLUMN sales_licenses.created_at IS '作成日時';
COMMENT ON COLUMN sales_licenses.created_by IS '作成者';
COMMENT ON COLUMN sales_licenses.created_program IS '作成プログラム';
COMMENT ON COLUMN sales_licenses.updated_at IS '更新日時';
COMMENT ON COLUMN sales_licenses.updated_by IS '更新者';
COMMENT ON COLUMN sales_licenses.updated_program IS '更新プログラム';
COMMENT ON COLUMN sales_licenses.version IS '版';

-- EN-014 与信限度
CREATE TABLE credit_limits (
  institution_code varchar(10) NOT NULL,
  credit_limit numeric(12,0) NOT NULL,
  set_on date NOT NULL,
  set_by varchar(36) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT credit_limits_pk PRIMARY KEY (institution_code),
  CONSTRAINT credit_limits_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institutions (institution_code),
  CONSTRAINT credit_limits_set_by_fk FOREIGN KEY (set_by) REFERENCES users (user_id)
);
COMMENT ON TABLE credit_limits IS '与信限度';
COMMENT ON COLUMN credit_limits.institution_code IS '医療機関';
COMMENT ON COLUMN credit_limits.credit_limit IS '与信限度額';
COMMENT ON COLUMN credit_limits.set_on IS '設定日';
COMMENT ON COLUMN credit_limits.set_by IS '設定者';
COMMENT ON COLUMN credit_limits.created_at IS '作成日時';
COMMENT ON COLUMN credit_limits.created_by IS '作成者';
COMMENT ON COLUMN credit_limits.created_program IS '作成プログラム';
COMMENT ON COLUMN credit_limits.updated_at IS '更新日時';
COMMENT ON COLUMN credit_limits.updated_by IS '更新者';
COMMENT ON COLUMN credit_limits.updated_program IS '更新プログラム';
COMMENT ON COLUMN credit_limits.version IS '版';

-- EN-014 与信限度履歴（履歴テーブル）
CREATE TABLE credit_limits_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  institution_code varchar(10) NOT NULL,
  credit_limit numeric(12,0) NOT NULL,
  set_on date NOT NULL,
  set_by varchar(36) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT credit_limits_history_pk PRIMARY KEY (history_no),
  CONSTRAINT credit_limits_history_operation_ck CHECK (operation IN ('登録', '更新', '削除'))
);
COMMENT ON TABLE credit_limits_history IS '与信限度履歴';
COMMENT ON COLUMN credit_limits_history.history_no IS '履歴番号';
COMMENT ON COLUMN credit_limits_history.operation IS '操作';
COMMENT ON COLUMN credit_limits_history.institution_code IS '医療機関';
COMMENT ON COLUMN credit_limits_history.credit_limit IS '与信限度額';
COMMENT ON COLUMN credit_limits_history.set_on IS '設定日';
COMMENT ON COLUMN credit_limits_history.set_by IS '設定者';
COMMENT ON COLUMN credit_limits_history.created_at IS '作成日時';
COMMENT ON COLUMN credit_limits_history.created_by IS '作成者';
COMMENT ON COLUMN credit_limits_history.created_program IS '作成プログラム';
COMMENT ON COLUMN credit_limits_history.updated_at IS '更新日時';
COMMENT ON COLUMN credit_limits_history.updated_by IS '更新者';
COMMENT ON COLUMN credit_limits_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN credit_limits_history.version IS '版';
CREATE INDEX credit_limits_history_key ON credit_limits_history (institution_code);

-- EN-016 短期限品了承
CREATE TABLE short_expiry_consents (
  institution_code varchar(10) NOT NULL,
  consent_status varchar(32) NOT NULL,
  consented_on date NOT NULL,
  consenter_title varchar(60) NOT NULL,
  registered_by varchar(36) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT short_expiry_consents_pk PRIMARY KEY (institution_code),
  CONSTRAINT short_expiry_consents_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institutions (institution_code),
  CONSTRAINT short_expiry_consents_consent_status_ck CHECK (consent_status IN ('了承', '取り下げ')),
  CONSTRAINT short_expiry_consents_registered_by_fk FOREIGN KEY (registered_by) REFERENCES users (user_id)
);
COMMENT ON TABLE short_expiry_consents IS '短期限品了承';
COMMENT ON COLUMN short_expiry_consents.institution_code IS '医療機関';
COMMENT ON COLUMN short_expiry_consents.consent_status IS '了承状態';
COMMENT ON COLUMN short_expiry_consents.consented_on IS '了承日';
COMMENT ON COLUMN short_expiry_consents.consenter_title IS '了承者役職';
COMMENT ON COLUMN short_expiry_consents.registered_by IS '登録者';
COMMENT ON COLUMN short_expiry_consents.created_at IS '作成日時';
COMMENT ON COLUMN short_expiry_consents.created_by IS '作成者';
COMMENT ON COLUMN short_expiry_consents.created_program IS '作成プログラム';
COMMENT ON COLUMN short_expiry_consents.updated_at IS '更新日時';
COMMENT ON COLUMN short_expiry_consents.updated_by IS '更新者';
COMMENT ON COLUMN short_expiry_consents.updated_program IS '更新プログラム';
COMMENT ON COLUMN short_expiry_consents.version IS '版';

-- EN-016 短期限品了承履歴（履歴テーブル）
CREATE TABLE short_expiry_consents_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  institution_code varchar(10) NOT NULL,
  consent_status varchar(32) NOT NULL,
  consented_on date NOT NULL,
  consenter_title varchar(60) NOT NULL,
  registered_by varchar(36) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT short_expiry_consents_history_pk PRIMARY KEY (history_no),
  CONSTRAINT short_expiry_consents_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT short_expiry_consents_history_consent_status_ck CHECK (consent_status IN ('了承', '取り下げ'))
);
COMMENT ON TABLE short_expiry_consents_history IS '短期限品了承履歴';
COMMENT ON COLUMN short_expiry_consents_history.history_no IS '履歴番号';
COMMENT ON COLUMN short_expiry_consents_history.operation IS '操作';
COMMENT ON COLUMN short_expiry_consents_history.institution_code IS '医療機関';
COMMENT ON COLUMN short_expiry_consents_history.consent_status IS '了承状態';
COMMENT ON COLUMN short_expiry_consents_history.consented_on IS '了承日';
COMMENT ON COLUMN short_expiry_consents_history.consenter_title IS '了承者役職';
COMMENT ON COLUMN short_expiry_consents_history.registered_by IS '登録者';
COMMENT ON COLUMN short_expiry_consents_history.created_at IS '作成日時';
COMMENT ON COLUMN short_expiry_consents_history.created_by IS '作成者';
COMMENT ON COLUMN short_expiry_consents_history.created_program IS '作成プログラム';
COMMENT ON COLUMN short_expiry_consents_history.updated_at IS '更新日時';
COMMENT ON COLUMN short_expiry_consents_history.updated_by IS '更新者';
COMMENT ON COLUMN short_expiry_consents_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN short_expiry_consents_history.version IS '版';
CREATE INDEX short_expiry_consents_history_key ON short_expiry_consents_history (institution_code);

-- EN-017 税区分
CREATE TABLE tax_categories (
  tax_code varchar(4) NOT NULL,
  tax_name varchar(40) NOT NULL,
  tax_rate numeric(4,1) NOT NULL,
  accounting_tax_code varchar(10),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT tax_categories_pk PRIMARY KEY (tax_code)
);
COMMENT ON TABLE tax_categories IS '税区分';
COMMENT ON COLUMN tax_categories.tax_code IS '税区分コード';
COMMENT ON COLUMN tax_categories.tax_name IS '税区分名';
COMMENT ON COLUMN tax_categories.tax_rate IS '税率';
COMMENT ON COLUMN tax_categories.accounting_tax_code IS '会計税区分コード';
COMMENT ON COLUMN tax_categories.created_at IS '作成日時';
COMMENT ON COLUMN tax_categories.created_by IS '作成者';
COMMENT ON COLUMN tax_categories.created_program IS '作成プログラム';
COMMENT ON COLUMN tax_categories.updated_at IS '更新日時';
COMMENT ON COLUMN tax_categories.updated_by IS '更新者';
COMMENT ON COLUMN tax_categories.updated_program IS '更新プログラム';
COMMENT ON COLUMN tax_categories.version IS '版';

-- EN-018 商品
CREATE TABLE products (
  product_code varchar(20) NOT NULL,
  product_name varchar(200) NOT NULL,
  product_name_kana varchar(200),
  specification varchar(200),
  maker_name varchar(100),
  class_code varchar(2) NOT NULL,
  gtin varchar(14),
  sales_unit varchar(10) NOT NULL,
  base_unit varchar(10) NOT NULL,
  units_per_sales_unit integer NOT NULL,
  lot_managed boolean NOT NULL,
  serial_managed boolean NOT NULL,
  expiry_managed boolean NOT NULL,
  tax_code varchar(4) NOT NULL,
  sales_status varchar(32) NOT NULL,
  discontinued_on date,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT products_pk PRIMARY KEY (product_code),
  CONSTRAINT products_class_code_fk FOREIGN KEY (class_code) REFERENCES device_classes (class_code),
  CONSTRAINT products_gtin_uq UNIQUE (gtin),
  CONSTRAINT products_tax_code_fk FOREIGN KEY (tax_code) REFERENCES tax_categories (tax_code),
  CONSTRAINT products_sales_status_ck CHECK (sales_status IN ('販売中', '販売終了'))
);
COMMENT ON TABLE products IS '商品';
COMMENT ON COLUMN products.product_code IS '商品コード';
COMMENT ON COLUMN products.product_name IS '商品名';
COMMENT ON COLUMN products.product_name_kana IS '商品名カナ';
COMMENT ON COLUMN products.specification IS '規格';
COMMENT ON COLUMN products.maker_name IS 'メーカー名';
COMMENT ON COLUMN products.class_code IS '医療機器分類';
COMMENT ON COLUMN products.gtin IS 'GS1 バーコード番号';
COMMENT ON COLUMN products.sales_unit IS '販売単位';
COMMENT ON COLUMN products.base_unit IS '最小単位';
COMMENT ON COLUMN products.units_per_sales_unit IS '入数';
COMMENT ON COLUMN products.lot_managed IS 'ロット番号管理要否';
COMMENT ON COLUMN products.serial_managed IS 'シリアル番号管理要否';
COMMENT ON COLUMN products.expiry_managed IS '使用期限管理要否';
COMMENT ON COLUMN products.tax_code IS '税区分';
COMMENT ON COLUMN products.sales_status IS '販売状態';
COMMENT ON COLUMN products.discontinued_on IS '販売終了日';
COMMENT ON COLUMN products.created_at IS '作成日時';
COMMENT ON COLUMN products.created_by IS '作成者';
COMMENT ON COLUMN products.created_program IS '作成プログラム';
COMMENT ON COLUMN products.updated_at IS '更新日時';
COMMENT ON COLUMN products.updated_by IS '更新者';
COMMENT ON COLUMN products.updated_program IS '更新プログラム';
COMMENT ON COLUMN products.version IS '版';

-- EN-018 商品履歴（履歴テーブル）
CREATE TABLE products_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  product_code varchar(20) NOT NULL,
  product_name varchar(200) NOT NULL,
  product_name_kana varchar(200),
  specification varchar(200),
  maker_name varchar(100),
  class_code varchar(2) NOT NULL,
  gtin varchar(14),
  sales_unit varchar(10) NOT NULL,
  base_unit varchar(10) NOT NULL,
  units_per_sales_unit integer NOT NULL,
  lot_managed boolean NOT NULL,
  serial_managed boolean NOT NULL,
  expiry_managed boolean NOT NULL,
  tax_code varchar(4) NOT NULL,
  sales_status varchar(32) NOT NULL,
  discontinued_on date,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT products_history_pk PRIMARY KEY (history_no),
  CONSTRAINT products_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT products_history_sales_status_ck CHECK (sales_status IN ('販売中', '販売終了'))
);
COMMENT ON TABLE products_history IS '商品履歴';
COMMENT ON COLUMN products_history.history_no IS '履歴番号';
COMMENT ON COLUMN products_history.operation IS '操作';
COMMENT ON COLUMN products_history.product_code IS '商品コード';
COMMENT ON COLUMN products_history.product_name IS '商品名';
COMMENT ON COLUMN products_history.product_name_kana IS '商品名カナ';
COMMENT ON COLUMN products_history.specification IS '規格';
COMMENT ON COLUMN products_history.maker_name IS 'メーカー名';
COMMENT ON COLUMN products_history.class_code IS '医療機器分類';
COMMENT ON COLUMN products_history.gtin IS 'GS1 バーコード番号';
COMMENT ON COLUMN products_history.sales_unit IS '販売単位';
COMMENT ON COLUMN products_history.base_unit IS '最小単位';
COMMENT ON COLUMN products_history.units_per_sales_unit IS '入数';
COMMENT ON COLUMN products_history.lot_managed IS 'ロット番号管理要否';
COMMENT ON COLUMN products_history.serial_managed IS 'シリアル番号管理要否';
COMMENT ON COLUMN products_history.expiry_managed IS '使用期限管理要否';
COMMENT ON COLUMN products_history.tax_code IS '税区分';
COMMENT ON COLUMN products_history.sales_status IS '販売状態';
COMMENT ON COLUMN products_history.discontinued_on IS '販売終了日';
COMMENT ON COLUMN products_history.created_at IS '作成日時';
COMMENT ON COLUMN products_history.created_by IS '作成者';
COMMENT ON COLUMN products_history.created_program IS '作成プログラム';
COMMENT ON COLUMN products_history.updated_at IS '更新日時';
COMMENT ON COLUMN products_history.updated_by IS '更新者';
COMMENT ON COLUMN products_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN products_history.version IS '版';
CREATE INDEX products_history_key ON products_history (product_code);

-- EN-019 標準単価
CREATE TABLE standard_prices (
  product_code varchar(20) NOT NULL,
  valid_from date NOT NULL,
  valid_to date NOT NULL,
  standard_price numeric(12,2) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT standard_prices_pk PRIMARY KEY (product_code, valid_from),
  CONSTRAINT standard_prices_product_code_fk FOREIGN KEY (product_code) REFERENCES products (product_code)
);
COMMENT ON TABLE standard_prices IS '標準単価';
COMMENT ON COLUMN standard_prices.product_code IS '商品';
COMMENT ON COLUMN standard_prices.valid_from IS '適用開始日';
COMMENT ON COLUMN standard_prices.valid_to IS '適用終了日';
COMMENT ON COLUMN standard_prices.standard_price IS '標準単価';
COMMENT ON COLUMN standard_prices.created_at IS '作成日時';
COMMENT ON COLUMN standard_prices.created_by IS '作成者';
COMMENT ON COLUMN standard_prices.created_program IS '作成プログラム';
COMMENT ON COLUMN standard_prices.updated_at IS '更新日時';
COMMENT ON COLUMN standard_prices.updated_by IS '更新者';
COMMENT ON COLUMN standard_prices.updated_program IS '更新プログラム';
COMMENT ON COLUMN standard_prices.version IS '版';

-- EN-020 契約単価
CREATE TABLE contract_prices (
  institution_code varchar(10) NOT NULL,
  product_code varchar(20) NOT NULL,
  valid_from date NOT NULL,
  valid_to date NOT NULL,
  contract_price numeric(12,2) NOT NULL,
  approval_status varchar(32) NOT NULL,
  entered_by varchar(36) NOT NULL,
  approved_by varchar(36),
  approved_at timestamptz,
  reject_reason varchar(200),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT contract_prices_pk PRIMARY KEY (institution_code, product_code, valid_from),
  CONSTRAINT contract_prices_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institutions (institution_code),
  CONSTRAINT contract_prices_product_code_fk FOREIGN KEY (product_code) REFERENCES products (product_code),
  CONSTRAINT contract_prices_approval_status_ck CHECK (approval_status IN ('入力', '承認', '差し戻し')),
  CONSTRAINT contract_prices_entered_by_fk FOREIGN KEY (entered_by) REFERENCES users (user_id),
  CONSTRAINT contract_prices_approved_by_fk FOREIGN KEY (approved_by) REFERENCES users (user_id)
);
COMMENT ON TABLE contract_prices IS '契約単価';
COMMENT ON COLUMN contract_prices.institution_code IS '医療機関';
COMMENT ON COLUMN contract_prices.product_code IS '商品';
COMMENT ON COLUMN contract_prices.valid_from IS '適用開始日';
COMMENT ON COLUMN contract_prices.valid_to IS '適用終了日';
COMMENT ON COLUMN contract_prices.contract_price IS '契約単価';
COMMENT ON COLUMN contract_prices.approval_status IS '承認状態';
COMMENT ON COLUMN contract_prices.entered_by IS '入力者';
COMMENT ON COLUMN contract_prices.approved_by IS '承認者';
COMMENT ON COLUMN contract_prices.approved_at IS '承認日時';
COMMENT ON COLUMN contract_prices.reject_reason IS '差し戻し理由';
COMMENT ON COLUMN contract_prices.created_at IS '作成日時';
COMMENT ON COLUMN contract_prices.created_by IS '作成者';
COMMENT ON COLUMN contract_prices.created_program IS '作成プログラム';
COMMENT ON COLUMN contract_prices.updated_at IS '更新日時';
COMMENT ON COLUMN contract_prices.updated_by IS '更新者';
COMMENT ON COLUMN contract_prices.updated_program IS '更新プログラム';
COMMENT ON COLUMN contract_prices.version IS '版';

-- EN-021 ロット
CREATE SEQUENCE lots_lot_id_seq;
COMMENT ON SEQUENCE lots_lot_id_seq IS 'ロット ID';
CREATE TABLE lots (
  lot_id bigint NOT NULL DEFAULT nextval('lots_lot_id_seq'),
  product_code varchar(20) NOT NULL,
  lot_type varchar(32) NOT NULL,
  lot_no varchar(40),
  expiry_date date,
  shipping_stopped boolean NOT NULL,
  stopped_at timestamptz,
  stop_reason varchar(200),
  stopped_by varchar(36),
  wms_notified_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT lots_pk PRIMARY KEY (lot_id),
  CONSTRAINT lots_product_code_fk FOREIGN KEY (product_code) REFERENCES products (product_code),
  CONSTRAINT lots_lot_type_ck CHECK (lot_type IN ('ロット', 'ロットなし')),
  CONSTRAINT lots_stopped_by_fk FOREIGN KEY (stopped_by) REFERENCES users (user_id)
);
COMMENT ON TABLE lots IS 'ロット';
COMMENT ON COLUMN lots.lot_id IS 'ロット ID。シーケンス lots_lot_id_seq から取る';
COMMENT ON COLUMN lots.product_code IS '商品';
COMMENT ON COLUMN lots.lot_type IS 'ロット区分';
COMMENT ON COLUMN lots.lot_no IS 'ロット番号';
COMMENT ON COLUMN lots.expiry_date IS '使用期限';
COMMENT ON COLUMN lots.shipping_stopped IS '出荷停止';
COMMENT ON COLUMN lots.stopped_at IS '出荷停止日時';
COMMENT ON COLUMN lots.stop_reason IS '出荷停止理由';
COMMENT ON COLUMN lots.stopped_by IS '出荷停止者';
COMMENT ON COLUMN lots.wms_notified_at IS '倉庫通知日時';
COMMENT ON COLUMN lots.created_at IS '作成日時';
COMMENT ON COLUMN lots.created_by IS '作成者';
COMMENT ON COLUMN lots.created_program IS '作成プログラム';
COMMENT ON COLUMN lots.updated_at IS '更新日時';
COMMENT ON COLUMN lots.updated_by IS '更新者';
COMMENT ON COLUMN lots.updated_program IS '更新プログラム';
COMMENT ON COLUMN lots.version IS '版';

-- EN-021 ロット履歴（履歴テーブル）
CREATE TABLE lots_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  lot_id bigint NOT NULL,
  product_code varchar(20) NOT NULL,
  lot_type varchar(32) NOT NULL,
  lot_no varchar(40),
  expiry_date date,
  shipping_stopped boolean NOT NULL,
  stopped_at timestamptz,
  stop_reason varchar(200),
  stopped_by varchar(36),
  wms_notified_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT lots_history_pk PRIMARY KEY (history_no),
  CONSTRAINT lots_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT lots_history_lot_type_ck CHECK (lot_type IN ('ロット', 'ロットなし'))
);
COMMENT ON TABLE lots_history IS 'ロット履歴';
COMMENT ON COLUMN lots_history.history_no IS '履歴番号';
COMMENT ON COLUMN lots_history.operation IS '操作';
COMMENT ON COLUMN lots_history.lot_id IS 'ロット ID';
COMMENT ON COLUMN lots_history.product_code IS '商品';
COMMENT ON COLUMN lots_history.lot_type IS 'ロット区分';
COMMENT ON COLUMN lots_history.lot_no IS 'ロット番号';
COMMENT ON COLUMN lots_history.expiry_date IS '使用期限';
COMMENT ON COLUMN lots_history.shipping_stopped IS '出荷停止';
COMMENT ON COLUMN lots_history.stopped_at IS '出荷停止日時';
COMMENT ON COLUMN lots_history.stop_reason IS '出荷停止理由';
COMMENT ON COLUMN lots_history.stopped_by IS '出荷停止者';
COMMENT ON COLUMN lots_history.wms_notified_at IS '倉庫通知日時';
COMMENT ON COLUMN lots_history.created_at IS '作成日時';
COMMENT ON COLUMN lots_history.created_by IS '作成者';
COMMENT ON COLUMN lots_history.created_program IS '作成プログラム';
COMMENT ON COLUMN lots_history.updated_at IS '更新日時';
COMMENT ON COLUMN lots_history.updated_by IS '更新者';
COMMENT ON COLUMN lots_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN lots_history.version IS '版';
CREATE INDEX lots_history_key ON lots_history (lot_id);

-- EN-047 連携記録
CREATE SEQUENCE interface_logs_interface_log_id_seq;
COMMENT ON SEQUENCE interface_logs_interface_log_id_seq IS '連携記録番号';
CREATE TABLE interface_logs (
  interface_log_id bigint NOT NULL DEFAULT nextval('interface_logs_interface_log_id_seq'),
  channel varchar(32) NOT NULL,
  direction varchar(32) NOT NULL,
  file_name varchar(200) NOT NULL,
  content_hash varchar(64) NOT NULL,
  record_count integer,
  process_status varchar(32) NOT NULL,
  result_detail varchar(400),
  processed_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT interface_logs_pk PRIMARY KEY (interface_log_id),
  CONSTRAINT interface_logs_channel_ck CHECK (channel IN ('EDI注文', '出荷指示', '出荷実績', '在庫', '入金明細', '売上仕訳', 'EDI結果', '出荷停止', '請求書発行')),
  CONSTRAINT interface_logs_direction_ck CHECK (direction IN ('送り', '受け取り')),
  CONSTRAINT interface_logs_content_hash_uq UNIQUE (content_hash),
  CONSTRAINT interface_logs_process_status_ck CHECK (process_status IN ('受け取った', '処理中', '済み', 'エラー'))
);
COMMENT ON TABLE interface_logs IS '連携記録';
COMMENT ON COLUMN interface_logs.interface_log_id IS '連携記録番号。シーケンス interface_logs_interface_log_id_seq から取る';
COMMENT ON COLUMN interface_logs.channel IS '連携';
COMMENT ON COLUMN interface_logs.direction IS '向き';
COMMENT ON COLUMN interface_logs.file_name IS 'ファイル名';
COMMENT ON COLUMN interface_logs.content_hash IS '内容ハッシュ';
COMMENT ON COLUMN interface_logs.record_count IS '件数';
COMMENT ON COLUMN interface_logs.process_status IS '処理状態';
COMMENT ON COLUMN interface_logs.result_detail IS '結果';
COMMENT ON COLUMN interface_logs.processed_at IS '処理した時刻';
COMMENT ON COLUMN interface_logs.created_at IS '作成日時';
COMMENT ON COLUMN interface_logs.created_by IS '作成者';
COMMENT ON COLUMN interface_logs.created_program IS '作成プログラム';
COMMENT ON COLUMN interface_logs.updated_at IS '更新日時';
COMMENT ON COLUMN interface_logs.updated_by IS '更新者';
COMMENT ON COLUMN interface_logs.updated_program IS '更新プログラム';
COMMENT ON COLUMN interface_logs.version IS '版';

-- EN-022 注文
CREATE SEQUENCE order_requests_request_no_seq;
COMMENT ON SEQUENCE order_requests_request_no_seq IS '注文番号（E + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 E00000000001。列は 20 桁で、12 桁を使う）。年を含まず、年で 1 に戻さない。欠番が出てよい（病院の相手伝票番号とは別の、こちらが振る番号））';
CREATE TABLE order_requests (
  request_no varchar(20) NOT NULL,
  received_at timestamptz NOT NULL,
  file_name varchar(200) NOT NULL,
  interface_log_id bigint NOT NULL,
  reply_status varchar(32) NOT NULL,
  replied_at timestamptz,
  partner_slip_no varchar(30) NOT NULL,
  received_institution_code varchar(20) NOT NULL,
  institution_code varchar(10),
  import_status varchar(32) NOT NULL,
  error_reason varchar(400),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT order_requests_pk PRIMARY KEY (request_no),
  CONSTRAINT order_requests_interface_log_id_fk FOREIGN KEY (interface_log_id) REFERENCES interface_logs (interface_log_id),
  CONSTRAINT order_requests_reply_status_ck CHECK (reply_status IN ('未返信', '確認中返信済み', '返信済み')),
  CONSTRAINT order_requests_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institutions (institution_code),
  CONSTRAINT order_requests_import_status_ck CHECK (import_status IN ('受付', '取込済み', '取込エラー', '修正済み', '取り消し'))
);
COMMENT ON TABLE order_requests IS '注文';
COMMENT ON COLUMN order_requests.request_no IS '注文番号。シーケンス order_requests_request_no_seq から取る（E + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 E00000000001。列は 20 桁で、12 桁を使う）。年を含まず、年で 1 に戻さない。欠番が出てよい（病院の相手伝票番号とは別の、こちらが振る番号））';
COMMENT ON COLUMN order_requests.received_at IS '受信日時';
COMMENT ON COLUMN order_requests.file_name IS '受信ファイル名';
COMMENT ON COLUMN order_requests.interface_log_id IS '受信連携記録';
COMMENT ON COLUMN order_requests.reply_status IS '結果返信状態';
COMMENT ON COLUMN order_requests.replied_at IS '結果返信日時';
COMMENT ON COLUMN order_requests.partner_slip_no IS '相手伝票番号';
COMMENT ON COLUMN order_requests.received_institution_code IS '受信医療機関コード';
COMMENT ON COLUMN order_requests.institution_code IS '医療機関';
COMMENT ON COLUMN order_requests.import_status IS '取込状態';
COMMENT ON COLUMN order_requests.error_reason IS '取込エラー理由';
COMMENT ON COLUMN order_requests.created_at IS '作成日時';
COMMENT ON COLUMN order_requests.created_by IS '作成者';
COMMENT ON COLUMN order_requests.created_program IS '作成プログラム';
COMMENT ON COLUMN order_requests.updated_at IS '更新日時';
COMMENT ON COLUMN order_requests.updated_by IS '更新者';
COMMENT ON COLUMN order_requests.updated_program IS '更新プログラム';
COMMENT ON COLUMN order_requests.version IS '版';

-- EN-022 注文履歴（履歴テーブル）
CREATE TABLE order_requests_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  request_no varchar(20) NOT NULL,
  received_at timestamptz NOT NULL,
  file_name varchar(200) NOT NULL,
  interface_log_id bigint NOT NULL,
  reply_status varchar(32) NOT NULL,
  replied_at timestamptz,
  partner_slip_no varchar(30) NOT NULL,
  received_institution_code varchar(20) NOT NULL,
  institution_code varchar(10),
  import_status varchar(32) NOT NULL,
  error_reason varchar(400),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT order_requests_history_pk PRIMARY KEY (history_no),
  CONSTRAINT order_requests_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT order_requests_history_reply_status_ck CHECK (reply_status IN ('未返信', '確認中返信済み', '返信済み')),
  CONSTRAINT order_requests_history_import_status_ck CHECK (import_status IN ('受付', '取込済み', '取込エラー', '修正済み', '取り消し'))
);
COMMENT ON TABLE order_requests_history IS '注文履歴';
COMMENT ON COLUMN order_requests_history.history_no IS '履歴番号';
COMMENT ON COLUMN order_requests_history.operation IS '操作';
COMMENT ON COLUMN order_requests_history.request_no IS '注文番号';
COMMENT ON COLUMN order_requests_history.received_at IS '受信日時';
COMMENT ON COLUMN order_requests_history.file_name IS '受信ファイル名';
COMMENT ON COLUMN order_requests_history.interface_log_id IS '受信連携記録';
COMMENT ON COLUMN order_requests_history.reply_status IS '結果返信状態';
COMMENT ON COLUMN order_requests_history.replied_at IS '結果返信日時';
COMMENT ON COLUMN order_requests_history.partner_slip_no IS '相手伝票番号';
COMMENT ON COLUMN order_requests_history.received_institution_code IS '受信医療機関コード';
COMMENT ON COLUMN order_requests_history.institution_code IS '医療機関';
COMMENT ON COLUMN order_requests_history.import_status IS '取込状態';
COMMENT ON COLUMN order_requests_history.error_reason IS '取込エラー理由';
COMMENT ON COLUMN order_requests_history.created_at IS '作成日時';
COMMENT ON COLUMN order_requests_history.created_by IS '作成者';
COMMENT ON COLUMN order_requests_history.created_program IS '作成プログラム';
COMMENT ON COLUMN order_requests_history.updated_at IS '更新日時';
COMMENT ON COLUMN order_requests_history.updated_by IS '更新者';
COMMENT ON COLUMN order_requests_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN order_requests_history.version IS '版';
CREATE INDEX order_requests_history_key ON order_requests_history (request_no);

-- EN-023 注文明細
CREATE SEQUENCE order_request_lines_request_line_id_seq;
COMMENT ON SEQUENCE order_request_lines_request_line_id_seq IS '注文明細 ID';
CREATE TABLE order_request_lines (
  request_no varchar(20) NOT NULL,
  line_no integer NOT NULL,
  request_line_id bigint NOT NULL DEFAULT nextval('order_request_lines_request_line_id_seq'),
  received_product_code varchar(20) NOT NULL,
  product_code varchar(20),
  received_destination_code varchar(20),
  destination_code varchar(14),
  quantity integer NOT NULL,
  requested_date date,
  error_reason varchar(400),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT order_request_lines_pk PRIMARY KEY (request_no, line_no),
  CONSTRAINT order_request_lines_request_no_fk FOREIGN KEY (request_no) REFERENCES order_requests (request_no),
  CONSTRAINT order_request_lines_request_line_id_uq UNIQUE (request_line_id),
  CONSTRAINT order_request_lines_product_code_fk FOREIGN KEY (product_code) REFERENCES products (product_code),
  CONSTRAINT order_request_lines_destination_code_fk FOREIGN KEY (destination_code) REFERENCES delivery_destinations (destination_code)
);
COMMENT ON TABLE order_request_lines IS '注文明細';
COMMENT ON COLUMN order_request_lines.request_no IS '注文番号';
COMMENT ON COLUMN order_request_lines.line_no IS '明細番号';
COMMENT ON COLUMN order_request_lines.request_line_id IS '注文明細 ID。シーケンス order_request_lines_request_line_id_seq から取る';
COMMENT ON COLUMN order_request_lines.received_product_code IS '受信商品コード';
COMMENT ON COLUMN order_request_lines.product_code IS '商品';
COMMENT ON COLUMN order_request_lines.received_destination_code IS '受信納品先コード';
COMMENT ON COLUMN order_request_lines.destination_code IS '納品先';
COMMENT ON COLUMN order_request_lines.quantity IS '数量';
COMMENT ON COLUMN order_request_lines.requested_date IS '希望納品日';
COMMENT ON COLUMN order_request_lines.error_reason IS '取込エラー理由';
COMMENT ON COLUMN order_request_lines.created_at IS '作成日時';
COMMENT ON COLUMN order_request_lines.created_by IS '作成者';
COMMENT ON COLUMN order_request_lines.created_program IS '作成プログラム';
COMMENT ON COLUMN order_request_lines.updated_at IS '更新日時';
COMMENT ON COLUMN order_request_lines.updated_by IS '更新者';
COMMENT ON COLUMN order_request_lines.updated_program IS '更新プログラム';
COMMENT ON COLUMN order_request_lines.version IS '版';

-- EN-023 注文明細履歴（履歴テーブル）
CREATE TABLE order_request_lines_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  request_no varchar(20) NOT NULL,
  line_no integer NOT NULL,
  request_line_id bigint NOT NULL,
  received_product_code varchar(20) NOT NULL,
  product_code varchar(20),
  received_destination_code varchar(20),
  destination_code varchar(14),
  quantity integer NOT NULL,
  requested_date date,
  error_reason varchar(400),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT order_request_lines_history_pk PRIMARY KEY (history_no),
  CONSTRAINT order_request_lines_history_operation_ck CHECK (operation IN ('登録', '更新', '削除'))
);
COMMENT ON TABLE order_request_lines_history IS '注文明細履歴';
COMMENT ON COLUMN order_request_lines_history.history_no IS '履歴番号';
COMMENT ON COLUMN order_request_lines_history.operation IS '操作';
COMMENT ON COLUMN order_request_lines_history.request_no IS '注文番号';
COMMENT ON COLUMN order_request_lines_history.line_no IS '明細番号';
COMMENT ON COLUMN order_request_lines_history.request_line_id IS '注文明細 ID';
COMMENT ON COLUMN order_request_lines_history.received_product_code IS '受信商品コード';
COMMENT ON COLUMN order_request_lines_history.product_code IS '商品';
COMMENT ON COLUMN order_request_lines_history.received_destination_code IS '受信納品先コード';
COMMENT ON COLUMN order_request_lines_history.destination_code IS '納品先';
COMMENT ON COLUMN order_request_lines_history.quantity IS '数量';
COMMENT ON COLUMN order_request_lines_history.requested_date IS '希望納品日';
COMMENT ON COLUMN order_request_lines_history.error_reason IS '取込エラー理由';
COMMENT ON COLUMN order_request_lines_history.created_at IS '作成日時';
COMMENT ON COLUMN order_request_lines_history.created_by IS '作成者';
COMMENT ON COLUMN order_request_lines_history.created_program IS '作成プログラム';
COMMENT ON COLUMN order_request_lines_history.updated_at IS '更新日時';
COMMENT ON COLUMN order_request_lines_history.updated_by IS '更新者';
COMMENT ON COLUMN order_request_lines_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN order_request_lines_history.version IS '版';
CREATE INDEX order_request_lines_history_key ON order_request_lines_history (request_no, line_no);

-- EN-024 受注
CREATE SEQUENCE orders_order_no_seq;
COMMENT ON SEQUENCE orders_order_no_seq IS '受注番号（J + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 J00000000001）。年を含まず、年で 1 に戻さない。取り消し・戻しで欠番が出てよい。移した過去の受注番号の形（MR-07 の移行の印）は INQ-123 の回答で見直す）';
CREATE TABLE orders (
  order_no varchar(12) NOT NULL,
  order_date date NOT NULL,
  received_at timestamptz NOT NULL,
  channel varchar(32) NOT NULL,
  order_type varchar(32) NOT NULL,
  institution_code varchar(10) NOT NULL,
  destination_code varchar(14) NOT NULL,
  requested_date date,
  is_urgent boolean NOT NULL,
  same_day_shipping boolean NOT NULL,
  request_no varchar(20),
  received_by varchar(36) NOT NULL,
  total_amount numeric(12,0) NOT NULL,
  credit_result varchar(32) NOT NULL,
  credit_approved_by varchar(36),
  credit_approved_at timestamptz,
  remarks varchar(400),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT orders_pk PRIMARY KEY (order_no),
  CONSTRAINT orders_channel_ck CHECK (channel IN ('電話', 'FAX', 'メール', 'Web', 'EDI')),
  CONSTRAINT orders_order_type_ck CHECK (order_type IN ('通常', '預託補充')),
  CONSTRAINT orders_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institutions (institution_code),
  CONSTRAINT orders_destination_code_fk FOREIGN KEY (destination_code) REFERENCES delivery_destinations (destination_code),
  CONSTRAINT orders_request_no_fk FOREIGN KEY (request_no) REFERENCES order_requests (request_no),
  CONSTRAINT orders_received_by_fk FOREIGN KEY (received_by) REFERENCES users (user_id),
  CONSTRAINT orders_credit_result_ck CHECK (credit_result IN ('未判定', '限度内', '超過')),
  CONSTRAINT orders_credit_approved_by_fk FOREIGN KEY (credit_approved_by) REFERENCES users (user_id)
);
COMMENT ON TABLE orders IS '受注';
COMMENT ON COLUMN orders.order_no IS '受注番号。シーケンス orders_order_no_seq から取る（J + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 J00000000001）。年を含まず、年で 1 に戻さない。取り消し・戻しで欠番が出てよい。移した過去の受注番号の形（MR-07 の移行の印）は INQ-123 の回答で見直す）';
COMMENT ON COLUMN orders.order_date IS '受注日';
COMMENT ON COLUMN orders.received_at IS '受付日時';
COMMENT ON COLUMN orders.channel IS '受け方';
COMMENT ON COLUMN orders.order_type IS '受注区分';
COMMENT ON COLUMN orders.institution_code IS '医療機関';
COMMENT ON COLUMN orders.destination_code IS '納品先';
COMMENT ON COLUMN orders.requested_date IS '希望納品日';
COMMENT ON COLUMN orders.is_urgent IS '緊急受注';
COMMENT ON COLUMN orders.same_day_shipping IS '当日出荷対象';
COMMENT ON COLUMN orders.request_no IS '注文';
COMMENT ON COLUMN orders.received_by IS '受付者';
COMMENT ON COLUMN orders.total_amount IS '税抜合計金額';
COMMENT ON COLUMN orders.credit_result IS '与信判定';
COMMENT ON COLUMN orders.credit_approved_by IS '与信承認者';
COMMENT ON COLUMN orders.credit_approved_at IS '与信承認日時';
COMMENT ON COLUMN orders.remarks IS '備考';
COMMENT ON COLUMN orders.created_at IS '作成日時';
COMMENT ON COLUMN orders.created_by IS '作成者';
COMMENT ON COLUMN orders.created_program IS '作成プログラム';
COMMENT ON COLUMN orders.updated_at IS '更新日時';
COMMENT ON COLUMN orders.updated_by IS '更新者';
COMMENT ON COLUMN orders.updated_program IS '更新プログラム';
COMMENT ON COLUMN orders.version IS '版';

-- EN-024 受注履歴（履歴テーブル）
CREATE TABLE orders_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  order_no varchar(12) NOT NULL,
  order_date date NOT NULL,
  received_at timestamptz NOT NULL,
  channel varchar(32) NOT NULL,
  order_type varchar(32) NOT NULL,
  institution_code varchar(10) NOT NULL,
  destination_code varchar(14) NOT NULL,
  requested_date date,
  is_urgent boolean NOT NULL,
  same_day_shipping boolean NOT NULL,
  request_no varchar(20),
  received_by varchar(36) NOT NULL,
  total_amount numeric(12,0) NOT NULL,
  credit_result varchar(32) NOT NULL,
  credit_approved_by varchar(36),
  credit_approved_at timestamptz,
  remarks varchar(400),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT orders_history_pk PRIMARY KEY (history_no),
  CONSTRAINT orders_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT orders_history_channel_ck CHECK (channel IN ('電話', 'FAX', 'メール', 'Web', 'EDI')),
  CONSTRAINT orders_history_order_type_ck CHECK (order_type IN ('通常', '預託補充')),
  CONSTRAINT orders_history_credit_result_ck CHECK (credit_result IN ('未判定', '限度内', '超過'))
);
COMMENT ON TABLE orders_history IS '受注履歴';
COMMENT ON COLUMN orders_history.history_no IS '履歴番号';
COMMENT ON COLUMN orders_history.operation IS '操作';
COMMENT ON COLUMN orders_history.order_no IS '受注番号';
COMMENT ON COLUMN orders_history.order_date IS '受注日';
COMMENT ON COLUMN orders_history.received_at IS '受付日時';
COMMENT ON COLUMN orders_history.channel IS '受け方';
COMMENT ON COLUMN orders_history.order_type IS '受注区分';
COMMENT ON COLUMN orders_history.institution_code IS '医療機関';
COMMENT ON COLUMN orders_history.destination_code IS '納品先';
COMMENT ON COLUMN orders_history.requested_date IS '希望納品日';
COMMENT ON COLUMN orders_history.is_urgent IS '緊急受注';
COMMENT ON COLUMN orders_history.same_day_shipping IS '当日出荷対象';
COMMENT ON COLUMN orders_history.request_no IS '注文';
COMMENT ON COLUMN orders_history.received_by IS '受付者';
COMMENT ON COLUMN orders_history.total_amount IS '税抜合計金額';
COMMENT ON COLUMN orders_history.credit_result IS '与信判定';
COMMENT ON COLUMN orders_history.credit_approved_by IS '与信承認者';
COMMENT ON COLUMN orders_history.credit_approved_at IS '与信承認日時';
COMMENT ON COLUMN orders_history.remarks IS '備考';
COMMENT ON COLUMN orders_history.created_at IS '作成日時';
COMMENT ON COLUMN orders_history.created_by IS '作成者';
COMMENT ON COLUMN orders_history.created_program IS '作成プログラム';
COMMENT ON COLUMN orders_history.updated_at IS '更新日時';
COMMENT ON COLUMN orders_history.updated_by IS '更新者';
COMMENT ON COLUMN orders_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN orders_history.version IS '版';
CREATE INDEX orders_history_key ON orders_history (order_no);

-- EN-025 受注明細
CREATE SEQUENCE order_lines_order_line_id_seq;
COMMENT ON SEQUENCE order_lines_order_line_id_seq IS '受注明細 ID';
CREATE TABLE order_lines (
  order_no varchar(12) NOT NULL,
  line_no integer NOT NULL,
  order_line_id bigint NOT NULL DEFAULT nextval('order_lines_order_line_id_seq'),
  product_code varchar(20) NOT NULL,
  quantity integer NOT NULL,
  unit_price numeric(12,2) NOT NULL,
  price_type varchar(32) NOT NULL,
  amount numeric(12,0) NOT NULL,
  shipped_quantity integer NOT NULL,
  returned_quantity integer NOT NULL,
  request_line_id bigint,
  confirmed_at timestamptz,
  status varchar(32) NOT NULL,
  hold_reason varchar(32),
  cancel_reason varchar(200),
  cutoff_quantity integer,
  cutoff_reason varchar(200),
  cutoff_at timestamptz,
  cutoff_by varchar(36),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT order_lines_pk PRIMARY KEY (order_no, line_no),
  CONSTRAINT order_lines_order_no_fk FOREIGN KEY (order_no) REFERENCES orders (order_no),
  CONSTRAINT order_lines_order_line_id_uq UNIQUE (order_line_id),
  CONSTRAINT order_lines_product_code_fk FOREIGN KEY (product_code) REFERENCES products (product_code),
  CONSTRAINT order_lines_price_type_ck CHECK (price_type IN ('契約単価', '標準単価')),
  CONSTRAINT order_lines_request_line_id_uq UNIQUE (request_line_id),
  CONSTRAINT order_lines_request_line_id_fk FOREIGN KEY (request_line_id) REFERENCES order_request_lines (request_line_id),
  CONSTRAINT order_lines_status_ck CHECK (status IN ('登録', '保留', '確定', '出荷の指示を送った', '一部出荷', '出荷した', '請求した', '返品した', '取り消し', '打ち切り')),
  CONSTRAINT order_lines_hold_reason_ck CHECK (hold_reason IN ('与信超過', 'マスタ未登録', '単価なし', '販売許可再確認')),
  CONSTRAINT order_lines_cutoff_by_fk FOREIGN KEY (cutoff_by) REFERENCES users (user_id)
);
COMMENT ON TABLE order_lines IS '受注明細';
COMMENT ON COLUMN order_lines.order_no IS '受注番号';
COMMENT ON COLUMN order_lines.line_no IS '明細番号';
COMMENT ON COLUMN order_lines.order_line_id IS '受注明細 ID。シーケンス order_lines_order_line_id_seq から取る';
COMMENT ON COLUMN order_lines.product_code IS '商品';
COMMENT ON COLUMN order_lines.quantity IS '数量';
COMMENT ON COLUMN order_lines.unit_price IS '単価';
COMMENT ON COLUMN order_lines.price_type IS '単価種別';
COMMENT ON COLUMN order_lines.amount IS '金額';
COMMENT ON COLUMN order_lines.shipped_quantity IS '出荷済数量';
COMMENT ON COLUMN order_lines.returned_quantity IS '返品数量';
COMMENT ON COLUMN order_lines.request_line_id IS '注文明細';
COMMENT ON COLUMN order_lines.confirmed_at IS '確定日時';
COMMENT ON COLUMN order_lines.status IS '状態';
COMMENT ON COLUMN order_lines.hold_reason IS '保留理由';
COMMENT ON COLUMN order_lines.cancel_reason IS '取消理由';
COMMENT ON COLUMN order_lines.cutoff_quantity IS '打ち切り数量';
COMMENT ON COLUMN order_lines.cutoff_reason IS '打ち切り理由';
COMMENT ON COLUMN order_lines.cutoff_at IS '打ち切り日時';
COMMENT ON COLUMN order_lines.cutoff_by IS '打ち切り者';
COMMENT ON COLUMN order_lines.created_at IS '作成日時';
COMMENT ON COLUMN order_lines.created_by IS '作成者';
COMMENT ON COLUMN order_lines.created_program IS '作成プログラム';
COMMENT ON COLUMN order_lines.updated_at IS '更新日時';
COMMENT ON COLUMN order_lines.updated_by IS '更新者';
COMMENT ON COLUMN order_lines.updated_program IS '更新プログラム';
COMMENT ON COLUMN order_lines.version IS '版';

-- EN-025 受注明細履歴（履歴テーブル）
CREATE TABLE order_lines_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  order_no varchar(12) NOT NULL,
  line_no integer NOT NULL,
  order_line_id bigint NOT NULL,
  product_code varchar(20) NOT NULL,
  quantity integer NOT NULL,
  unit_price numeric(12,2) NOT NULL,
  price_type varchar(32) NOT NULL,
  amount numeric(12,0) NOT NULL,
  shipped_quantity integer NOT NULL,
  returned_quantity integer NOT NULL,
  request_line_id bigint,
  confirmed_at timestamptz,
  status varchar(32) NOT NULL,
  hold_reason varchar(32),
  cancel_reason varchar(200),
  cutoff_quantity integer,
  cutoff_reason varchar(200),
  cutoff_at timestamptz,
  cutoff_by varchar(36),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT order_lines_history_pk PRIMARY KEY (history_no),
  CONSTRAINT order_lines_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT order_lines_history_price_type_ck CHECK (price_type IN ('契約単価', '標準単価')),
  CONSTRAINT order_lines_history_status_ck CHECK (status IN ('登録', '保留', '確定', '出荷の指示を送った', '一部出荷', '出荷した', '請求した', '返品した', '取り消し', '打ち切り')),
  CONSTRAINT order_lines_history_hold_reason_ck CHECK (hold_reason IN ('与信超過', 'マスタ未登録', '単価なし', '販売許可再確認'))
);
COMMENT ON TABLE order_lines_history IS '受注明細履歴';
COMMENT ON COLUMN order_lines_history.history_no IS '履歴番号';
COMMENT ON COLUMN order_lines_history.operation IS '操作';
COMMENT ON COLUMN order_lines_history.order_no IS '受注番号';
COMMENT ON COLUMN order_lines_history.line_no IS '明細番号';
COMMENT ON COLUMN order_lines_history.order_line_id IS '受注明細 ID';
COMMENT ON COLUMN order_lines_history.product_code IS '商品';
COMMENT ON COLUMN order_lines_history.quantity IS '数量';
COMMENT ON COLUMN order_lines_history.unit_price IS '単価';
COMMENT ON COLUMN order_lines_history.price_type IS '単価種別';
COMMENT ON COLUMN order_lines_history.amount IS '金額';
COMMENT ON COLUMN order_lines_history.shipped_quantity IS '出荷済数量';
COMMENT ON COLUMN order_lines_history.returned_quantity IS '返品数量';
COMMENT ON COLUMN order_lines_history.request_line_id IS '注文明細';
COMMENT ON COLUMN order_lines_history.confirmed_at IS '確定日時';
COMMENT ON COLUMN order_lines_history.status IS '状態';
COMMENT ON COLUMN order_lines_history.hold_reason IS '保留理由';
COMMENT ON COLUMN order_lines_history.cancel_reason IS '取消理由';
COMMENT ON COLUMN order_lines_history.cutoff_quantity IS '打ち切り数量';
COMMENT ON COLUMN order_lines_history.cutoff_reason IS '打ち切り理由';
COMMENT ON COLUMN order_lines_history.cutoff_at IS '打ち切り日時';
COMMENT ON COLUMN order_lines_history.cutoff_by IS '打ち切り者';
COMMENT ON COLUMN order_lines_history.created_at IS '作成日時';
COMMENT ON COLUMN order_lines_history.created_by IS '作成者';
COMMENT ON COLUMN order_lines_history.created_program IS '作成プログラム';
COMMENT ON COLUMN order_lines_history.updated_at IS '更新日時';
COMMENT ON COLUMN order_lines_history.updated_by IS '更新者';
COMMENT ON COLUMN order_lines_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN order_lines_history.version IS '版';
CREATE INDEX order_lines_history_key ON order_lines_history (order_no, line_no);

-- EN-026 出荷指示
CREATE SEQUENCE shipping_instructions_instruction_no_seq;
COMMENT ON SEQUENCE shipping_instructions_instruction_no_seq IS '出荷指示番号（S + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 S00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
CREATE TABLE shipping_instructions (
  instruction_no varchar(12) NOT NULL,
  order_no varchar(12) NOT NULL,
  center_code varchar(4) NOT NULL,
  short_expiry_allowed boolean NOT NULL,
  send_status varchar(32) NOT NULL,
  send_attempts integer NOT NULL,
  sent_at timestamptz,
  sent_file_name varchar(200),
  send_stop_reason varchar(200),
  send_stopped_at timestamptz,
  send_stopped_by varchar(36),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT shipping_instructions_pk PRIMARY KEY (instruction_no),
  CONSTRAINT shipping_instructions_order_no_fk FOREIGN KEY (order_no) REFERENCES orders (order_no),
  CONSTRAINT shipping_instructions_center_code_fk FOREIGN KEY (center_code) REFERENCES distribution_centers (center_code),
  CONSTRAINT shipping_instructions_send_status_ck CHECK (send_status IN ('未送信', '送信済み', '送信エラー', '送信中止')),
  CONSTRAINT shipping_instructions_send_stopped_by_fk FOREIGN KEY (send_stopped_by) REFERENCES users (user_id)
);
COMMENT ON TABLE shipping_instructions IS '出荷指示';
COMMENT ON COLUMN shipping_instructions.instruction_no IS '出荷指示番号。シーケンス shipping_instructions_instruction_no_seq から取る（S + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 S00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
COMMENT ON COLUMN shipping_instructions.order_no IS '受注';
COMMENT ON COLUMN shipping_instructions.center_code IS '物流センター';
COMMENT ON COLUMN shipping_instructions.short_expiry_allowed IS '短期限品出荷可否';
COMMENT ON COLUMN shipping_instructions.send_status IS '送信状態';
COMMENT ON COLUMN shipping_instructions.send_attempts IS '送信回数';
COMMENT ON COLUMN shipping_instructions.sent_at IS '送信日時';
COMMENT ON COLUMN shipping_instructions.sent_file_name IS '送信ファイル名';
COMMENT ON COLUMN shipping_instructions.send_stop_reason IS '送信中止理由';
COMMENT ON COLUMN shipping_instructions.send_stopped_at IS '送信中止日時';
COMMENT ON COLUMN shipping_instructions.send_stopped_by IS '送信中止者';
COMMENT ON COLUMN shipping_instructions.created_at IS '作成日時';
COMMENT ON COLUMN shipping_instructions.created_by IS '作成者';
COMMENT ON COLUMN shipping_instructions.created_program IS '作成プログラム';
COMMENT ON COLUMN shipping_instructions.updated_at IS '更新日時';
COMMENT ON COLUMN shipping_instructions.updated_by IS '更新者';
COMMENT ON COLUMN shipping_instructions.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipping_instructions.version IS '版';

-- EN-026 出荷指示履歴（履歴テーブル）
CREATE TABLE shipping_instructions_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  instruction_no varchar(12) NOT NULL,
  order_no varchar(12) NOT NULL,
  center_code varchar(4) NOT NULL,
  short_expiry_allowed boolean NOT NULL,
  send_status varchar(32) NOT NULL,
  send_attempts integer NOT NULL,
  sent_at timestamptz,
  sent_file_name varchar(200),
  send_stop_reason varchar(200),
  send_stopped_at timestamptz,
  send_stopped_by varchar(36),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT shipping_instructions_history_pk PRIMARY KEY (history_no),
  CONSTRAINT shipping_instructions_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT shipping_instructions_history_send_status_ck CHECK (send_status IN ('未送信', '送信済み', '送信エラー', '送信中止'))
);
COMMENT ON TABLE shipping_instructions_history IS '出荷指示履歴';
COMMENT ON COLUMN shipping_instructions_history.history_no IS '履歴番号';
COMMENT ON COLUMN shipping_instructions_history.operation IS '操作';
COMMENT ON COLUMN shipping_instructions_history.instruction_no IS '出荷指示番号';
COMMENT ON COLUMN shipping_instructions_history.order_no IS '受注';
COMMENT ON COLUMN shipping_instructions_history.center_code IS '物流センター';
COMMENT ON COLUMN shipping_instructions_history.short_expiry_allowed IS '短期限品出荷可否';
COMMENT ON COLUMN shipping_instructions_history.send_status IS '送信状態';
COMMENT ON COLUMN shipping_instructions_history.send_attempts IS '送信回数';
COMMENT ON COLUMN shipping_instructions_history.sent_at IS '送信日時';
COMMENT ON COLUMN shipping_instructions_history.sent_file_name IS '送信ファイル名';
COMMENT ON COLUMN shipping_instructions_history.send_stop_reason IS '送信中止理由';
COMMENT ON COLUMN shipping_instructions_history.send_stopped_at IS '送信中止日時';
COMMENT ON COLUMN shipping_instructions_history.send_stopped_by IS '送信中止者';
COMMENT ON COLUMN shipping_instructions_history.created_at IS '作成日時';
COMMENT ON COLUMN shipping_instructions_history.created_by IS '作成者';
COMMENT ON COLUMN shipping_instructions_history.created_program IS '作成プログラム';
COMMENT ON COLUMN shipping_instructions_history.updated_at IS '更新日時';
COMMENT ON COLUMN shipping_instructions_history.updated_by IS '更新者';
COMMENT ON COLUMN shipping_instructions_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipping_instructions_history.version IS '版';
CREATE INDEX shipping_instructions_history_key ON shipping_instructions_history (instruction_no);

-- EN-027 出荷指示明細
CREATE TABLE shipping_instruction_lines (
  instruction_no varchar(12) NOT NULL,
  line_no integer NOT NULL,
  order_line_id bigint NOT NULL,
  quantity integer NOT NULL,
  allocation_result varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT shipping_instruction_lines_pk PRIMARY KEY (instruction_no, line_no),
  CONSTRAINT shipping_instruction_lines_instruction_no_fk FOREIGN KEY (instruction_no) REFERENCES shipping_instructions (instruction_no),
  CONSTRAINT shipping_instruction_lines_order_line_id_fk FOREIGN KEY (order_line_id) REFERENCES order_lines (order_line_id),
  CONSTRAINT shipping_instruction_lines_allocation_result_ck CHECK (allocation_result IN ('未連絡', '引当済み', '欠品'))
);
COMMENT ON TABLE shipping_instruction_lines IS '出荷指示明細';
COMMENT ON COLUMN shipping_instruction_lines.instruction_no IS '出荷指示番号';
COMMENT ON COLUMN shipping_instruction_lines.line_no IS '明細番号';
COMMENT ON COLUMN shipping_instruction_lines.order_line_id IS '受注明細';
COMMENT ON COLUMN shipping_instruction_lines.quantity IS '指示数量';
COMMENT ON COLUMN shipping_instruction_lines.allocation_result IS '引当結果';
COMMENT ON COLUMN shipping_instruction_lines.created_at IS '作成日時';
COMMENT ON COLUMN shipping_instruction_lines.created_by IS '作成者';
COMMENT ON COLUMN shipping_instruction_lines.created_program IS '作成プログラム';
COMMENT ON COLUMN shipping_instruction_lines.updated_at IS '更新日時';
COMMENT ON COLUMN shipping_instruction_lines.updated_by IS '更新者';
COMMENT ON COLUMN shipping_instruction_lines.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipping_instruction_lines.version IS '版';

-- EN-027 出荷指示明細履歴（履歴テーブル）
CREATE TABLE shipping_instruction_lines_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  instruction_no varchar(12) NOT NULL,
  line_no integer NOT NULL,
  order_line_id bigint NOT NULL,
  quantity integer NOT NULL,
  allocation_result varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT shipping_instruction_lines_history_pk PRIMARY KEY (history_no),
  CONSTRAINT shipping_instruction_lines_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT shipping_instruction_lines_history_allocation_result_ck CHECK (allocation_result IN ('未連絡', '引当済み', '欠品'))
);
COMMENT ON TABLE shipping_instruction_lines_history IS '出荷指示明細履歴';
COMMENT ON COLUMN shipping_instruction_lines_history.history_no IS '履歴番号';
COMMENT ON COLUMN shipping_instruction_lines_history.operation IS '操作';
COMMENT ON COLUMN shipping_instruction_lines_history.instruction_no IS '出荷指示番号';
COMMENT ON COLUMN shipping_instruction_lines_history.line_no IS '明細番号';
COMMENT ON COLUMN shipping_instruction_lines_history.order_line_id IS '受注明細';
COMMENT ON COLUMN shipping_instruction_lines_history.quantity IS '指示数量';
COMMENT ON COLUMN shipping_instruction_lines_history.allocation_result IS '引当結果';
COMMENT ON COLUMN shipping_instruction_lines_history.created_at IS '作成日時';
COMMENT ON COLUMN shipping_instruction_lines_history.created_by IS '作成者';
COMMENT ON COLUMN shipping_instruction_lines_history.created_program IS '作成プログラム';
COMMENT ON COLUMN shipping_instruction_lines_history.updated_at IS '更新日時';
COMMENT ON COLUMN shipping_instruction_lines_history.updated_by IS '更新者';
COMMENT ON COLUMN shipping_instruction_lines_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipping_instruction_lines_history.version IS '版';
CREATE INDEX shipping_instruction_lines_history_key ON shipping_instruction_lines_history (instruction_no, line_no);

-- EN-028 出荷実績
CREATE TABLE shipments (
  shipment_no varchar(14) NOT NULL,
  instruction_no varchar(12),
  center_code varchar(4) NOT NULL,
  ship_date date NOT NULL,
  import_type varchar(32) NOT NULL,
  received_at timestamptz,
  file_name varchar(200),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT shipments_pk PRIMARY KEY (shipment_no),
  CONSTRAINT shipments_instruction_no_fk FOREIGN KEY (instruction_no) REFERENCES shipping_instructions (instruction_no),
  CONSTRAINT shipments_center_code_fk FOREIGN KEY (center_code) REFERENCES distribution_centers (center_code),
  CONSTRAINT shipments_import_type_ck CHECK (import_type IN ('倉庫連携', '移行'))
);
COMMENT ON TABLE shipments IS '出荷実績';
COMMENT ON COLUMN shipments.shipment_no IS '出荷実績番号';
COMMENT ON COLUMN shipments.instruction_no IS '出荷指示';
COMMENT ON COLUMN shipments.center_code IS '物流センター';
COMMENT ON COLUMN shipments.ship_date IS '出荷日';
COMMENT ON COLUMN shipments.import_type IS '取込区分';
COMMENT ON COLUMN shipments.received_at IS '受信日時';
COMMENT ON COLUMN shipments.file_name IS '受信ファイル名';
COMMENT ON COLUMN shipments.created_at IS '作成日時';
COMMENT ON COLUMN shipments.created_by IS '作成者';
COMMENT ON COLUMN shipments.created_program IS '作成プログラム';
COMMENT ON COLUMN shipments.updated_at IS '更新日時';
COMMENT ON COLUMN shipments.updated_by IS '更新者';
COMMENT ON COLUMN shipments.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipments.version IS '版';

-- EN-028 出荷実績履歴（履歴テーブル）
CREATE TABLE shipments_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  shipment_no varchar(14) NOT NULL,
  instruction_no varchar(12),
  center_code varchar(4) NOT NULL,
  ship_date date NOT NULL,
  import_type varchar(32) NOT NULL,
  received_at timestamptz,
  file_name varchar(200),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT shipments_history_pk PRIMARY KEY (history_no),
  CONSTRAINT shipments_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT shipments_history_import_type_ck CHECK (import_type IN ('倉庫連携', '移行'))
);
COMMENT ON TABLE shipments_history IS '出荷実績履歴';
COMMENT ON COLUMN shipments_history.history_no IS '履歴番号';
COMMENT ON COLUMN shipments_history.operation IS '操作';
COMMENT ON COLUMN shipments_history.shipment_no IS '出荷実績番号';
COMMENT ON COLUMN shipments_history.instruction_no IS '出荷指示';
COMMENT ON COLUMN shipments_history.center_code IS '物流センター';
COMMENT ON COLUMN shipments_history.ship_date IS '出荷日';
COMMENT ON COLUMN shipments_history.import_type IS '取込区分';
COMMENT ON COLUMN shipments_history.received_at IS '受信日時';
COMMENT ON COLUMN shipments_history.file_name IS '受信ファイル名';
COMMENT ON COLUMN shipments_history.created_at IS '作成日時';
COMMENT ON COLUMN shipments_history.created_by IS '作成者';
COMMENT ON COLUMN shipments_history.created_program IS '作成プログラム';
COMMENT ON COLUMN shipments_history.updated_at IS '更新日時';
COMMENT ON COLUMN shipments_history.updated_by IS '更新者';
COMMENT ON COLUMN shipments_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipments_history.version IS '版';
CREATE INDEX shipments_history_key ON shipments_history (shipment_no);

-- EN-029 出荷実績明細
CREATE SEQUENCE shipment_lines_shipment_line_id_seq;
COMMENT ON SEQUENCE shipment_lines_shipment_line_id_seq IS '出荷実績明細 ID';
CREATE TABLE shipment_lines (
  shipment_no varchar(14) NOT NULL,
  line_no integer NOT NULL,
  shipment_line_id bigint NOT NULL DEFAULT nextval('shipment_lines_shipment_line_id_seq'),
  order_line_id bigint NOT NULL,
  lot_id bigint NOT NULL,
  serial_no varchar(40),
  quantity integer NOT NULL,
  billing_status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT shipment_lines_pk PRIMARY KEY (shipment_no, line_no),
  CONSTRAINT shipment_lines_shipment_no_fk FOREIGN KEY (shipment_no) REFERENCES shipments (shipment_no),
  CONSTRAINT shipment_lines_shipment_line_id_uq UNIQUE (shipment_line_id),
  CONSTRAINT shipment_lines_order_line_id_fk FOREIGN KEY (order_line_id) REFERENCES order_lines (order_line_id),
  CONSTRAINT shipment_lines_lot_id_fk FOREIGN KEY (lot_id) REFERENCES lots (lot_id),
  CONSTRAINT shipment_lines_billing_status_ck CHECK (billing_status IN ('未請求', '請求済み', '請求対象外'))
);
COMMENT ON TABLE shipment_lines IS '出荷実績明細';
COMMENT ON COLUMN shipment_lines.shipment_no IS '出荷実績番号';
COMMENT ON COLUMN shipment_lines.line_no IS '明細番号';
COMMENT ON COLUMN shipment_lines.shipment_line_id IS '出荷実績明細 ID。シーケンス shipment_lines_shipment_line_id_seq から取る';
COMMENT ON COLUMN shipment_lines.order_line_id IS '受注明細';
COMMENT ON COLUMN shipment_lines.lot_id IS 'ロット';
COMMENT ON COLUMN shipment_lines.serial_no IS 'シリアル番号';
COMMENT ON COLUMN shipment_lines.quantity IS '出荷数量';
COMMENT ON COLUMN shipment_lines.billing_status IS '請求状態';
COMMENT ON COLUMN shipment_lines.created_at IS '作成日時';
COMMENT ON COLUMN shipment_lines.created_by IS '作成者';
COMMENT ON COLUMN shipment_lines.created_program IS '作成プログラム';
COMMENT ON COLUMN shipment_lines.updated_at IS '更新日時';
COMMENT ON COLUMN shipment_lines.updated_by IS '更新者';
COMMENT ON COLUMN shipment_lines.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipment_lines.version IS '版';

-- EN-029 出荷実績明細履歴（履歴テーブル）
CREATE TABLE shipment_lines_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  shipment_no varchar(14) NOT NULL,
  line_no integer NOT NULL,
  shipment_line_id bigint NOT NULL,
  order_line_id bigint NOT NULL,
  lot_id bigint NOT NULL,
  serial_no varchar(40),
  quantity integer NOT NULL,
  billing_status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT shipment_lines_history_pk PRIMARY KEY (history_no),
  CONSTRAINT shipment_lines_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT shipment_lines_history_billing_status_ck CHECK (billing_status IN ('未請求', '請求済み', '請求対象外'))
);
COMMENT ON TABLE shipment_lines_history IS '出荷実績明細履歴';
COMMENT ON COLUMN shipment_lines_history.history_no IS '履歴番号';
COMMENT ON COLUMN shipment_lines_history.operation IS '操作';
COMMENT ON COLUMN shipment_lines_history.shipment_no IS '出荷実績番号';
COMMENT ON COLUMN shipment_lines_history.line_no IS '明細番号';
COMMENT ON COLUMN shipment_lines_history.shipment_line_id IS '出荷実績明細 ID';
COMMENT ON COLUMN shipment_lines_history.order_line_id IS '受注明細';
COMMENT ON COLUMN shipment_lines_history.lot_id IS 'ロット';
COMMENT ON COLUMN shipment_lines_history.serial_no IS 'シリアル番号';
COMMENT ON COLUMN shipment_lines_history.quantity IS '出荷数量';
COMMENT ON COLUMN shipment_lines_history.billing_status IS '請求状態';
COMMENT ON COLUMN shipment_lines_history.created_at IS '作成日時';
COMMENT ON COLUMN shipment_lines_history.created_by IS '作成者';
COMMENT ON COLUMN shipment_lines_history.created_program IS '作成プログラム';
COMMENT ON COLUMN shipment_lines_history.updated_at IS '更新日時';
COMMENT ON COLUMN shipment_lines_history.updated_by IS '更新者';
COMMENT ON COLUMN shipment_lines_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipment_lines_history.version IS '版';
CREATE INDEX shipment_lines_history_key ON shipment_lines_history (shipment_no, line_no);

-- EN-030 保管出荷実績
CREATE SEQUENCE archived_shipments_archive_no_seq;
COMMENT ON SEQUENCE archived_shipments_archive_no_seq IS '保管出荷実績番号';
CREATE TABLE archived_shipments (
  archive_no bigint NOT NULL DEFAULT nextval('archived_shipments_archive_no_seq'),
  ship_date date NOT NULL,
  institution_code varchar(10) NOT NULL,
  institution_name varchar(100) NOT NULL,
  destination_name varchar(100),
  product_code varchar(20) NOT NULL,
  product_name varchar(200) NOT NULL,
  lot_no varchar(40),
  serial_no varchar(40),
  expiry_date date,
  quantity integer NOT NULL,
  source_order_no varchar(20),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT archived_shipments_pk PRIMARY KEY (archive_no)
);
COMMENT ON TABLE archived_shipments IS '保管出荷実績';
COMMENT ON COLUMN archived_shipments.archive_no IS '保管出荷実績番号。シーケンス archived_shipments_archive_no_seq から取る';
COMMENT ON COLUMN archived_shipments.ship_date IS '出荷日';
COMMENT ON COLUMN archived_shipments.institution_code IS '医療機関コード';
COMMENT ON COLUMN archived_shipments.institution_name IS '医療機関名';
COMMENT ON COLUMN archived_shipments.destination_name IS '納品先名';
COMMENT ON COLUMN archived_shipments.product_code IS '商品コード';
COMMENT ON COLUMN archived_shipments.product_name IS '商品名';
COMMENT ON COLUMN archived_shipments.lot_no IS 'ロット番号';
COMMENT ON COLUMN archived_shipments.serial_no IS 'シリアル番号';
COMMENT ON COLUMN archived_shipments.expiry_date IS '使用期限';
COMMENT ON COLUMN archived_shipments.quantity IS '出荷数量';
COMMENT ON COLUMN archived_shipments.source_order_no IS '元受注番号';
COMMENT ON COLUMN archived_shipments.created_at IS '作成日時';
COMMENT ON COLUMN archived_shipments.created_by IS '作成者';
COMMENT ON COLUMN archived_shipments.created_program IS '作成プログラム';
COMMENT ON COLUMN archived_shipments.updated_at IS '更新日時';
COMMENT ON COLUMN archived_shipments.updated_by IS '更新者';
COMMENT ON COLUMN archived_shipments.updated_program IS '更新プログラム';
COMMENT ON COLUMN archived_shipments.version IS '版';

-- EN-031 返品
CREATE SEQUENCE returns_return_no_seq;
COMMENT ON SEQUENCE returns_return_no_seq IS '返品番号（R + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 R00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
CREATE TABLE returns (
  return_no varchar(12) NOT NULL,
  order_line_id bigint NOT NULL,
  lot_id bigint NOT NULL,
  return_date date NOT NULL,
  quantity integer NOT NULL,
  center_code varchar(4) NOT NULL,
  reason varchar(200),
  status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT returns_pk PRIMARY KEY (return_no),
  CONSTRAINT returns_order_line_id_fk FOREIGN KEY (order_line_id) REFERENCES order_lines (order_line_id),
  CONSTRAINT returns_lot_id_fk FOREIGN KEY (lot_id) REFERENCES lots (lot_id),
  CONSTRAINT returns_center_code_fk FOREIGN KEY (center_code) REFERENCES distribution_centers (center_code),
  CONSTRAINT returns_status_ck CHECK (status IN ('登録', '請求した', '取り消し'))
);
COMMENT ON TABLE returns IS '返品';
COMMENT ON COLUMN returns.return_no IS '返品番号。シーケンス returns_return_no_seq から取る（R + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 R00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
COMMENT ON COLUMN returns.order_line_id IS '受注明細';
COMMENT ON COLUMN returns.lot_id IS 'ロット';
COMMENT ON COLUMN returns.return_date IS '返品日';
COMMENT ON COLUMN returns.quantity IS '返品数量';
COMMENT ON COLUMN returns.center_code IS '戻し先物流センター';
COMMENT ON COLUMN returns.reason IS '返品理由';
COMMENT ON COLUMN returns.status IS '状態';
COMMENT ON COLUMN returns.created_at IS '作成日時';
COMMENT ON COLUMN returns.created_by IS '作成者';
COMMENT ON COLUMN returns.created_program IS '作成プログラム';
COMMENT ON COLUMN returns.updated_at IS '更新日時';
COMMENT ON COLUMN returns.updated_by IS '更新者';
COMMENT ON COLUMN returns.updated_program IS '更新プログラム';
COMMENT ON COLUMN returns.version IS '版';

-- EN-031 返品履歴（履歴テーブル）
CREATE TABLE returns_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  return_no varchar(12) NOT NULL,
  order_line_id bigint NOT NULL,
  lot_id bigint NOT NULL,
  return_date date NOT NULL,
  quantity integer NOT NULL,
  center_code varchar(4) NOT NULL,
  reason varchar(200),
  status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT returns_history_pk PRIMARY KEY (history_no),
  CONSTRAINT returns_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT returns_history_status_ck CHECK (status IN ('登録', '請求した', '取り消し'))
);
COMMENT ON TABLE returns_history IS '返品履歴';
COMMENT ON COLUMN returns_history.history_no IS '履歴番号';
COMMENT ON COLUMN returns_history.operation IS '操作';
COMMENT ON COLUMN returns_history.return_no IS '返品番号';
COMMENT ON COLUMN returns_history.order_line_id IS '受注明細';
COMMENT ON COLUMN returns_history.lot_id IS 'ロット';
COMMENT ON COLUMN returns_history.return_date IS '返品日';
COMMENT ON COLUMN returns_history.quantity IS '返品数量';
COMMENT ON COLUMN returns_history.center_code IS '戻し先物流センター';
COMMENT ON COLUMN returns_history.reason IS '返品理由';
COMMENT ON COLUMN returns_history.status IS '状態';
COMMENT ON COLUMN returns_history.created_at IS '作成日時';
COMMENT ON COLUMN returns_history.created_by IS '作成者';
COMMENT ON COLUMN returns_history.created_program IS '作成プログラム';
COMMENT ON COLUMN returns_history.updated_at IS '更新日時';
COMMENT ON COLUMN returns_history.updated_by IS '更新者';
COMMENT ON COLUMN returns_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN returns_history.version IS '版';
CREATE INDEX returns_history_key ON returns_history (return_no);

-- EN-032 センター在庫
CREATE TABLE center_stocks (
  center_code varchar(4) NOT NULL,
  lot_id bigint NOT NULL,
  quantity integer NOT NULL,
  as_of timestamptz NOT NULL,
  received_at timestamptz NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT center_stocks_pk PRIMARY KEY (center_code, lot_id),
  CONSTRAINT center_stocks_center_code_fk FOREIGN KEY (center_code) REFERENCES distribution_centers (center_code),
  CONSTRAINT center_stocks_lot_id_fk FOREIGN KEY (lot_id) REFERENCES lots (lot_id)
);
COMMENT ON TABLE center_stocks IS 'センター在庫';
COMMENT ON COLUMN center_stocks.center_code IS '物流センター';
COMMENT ON COLUMN center_stocks.lot_id IS 'ロット';
COMMENT ON COLUMN center_stocks.quantity IS '在庫数量';
COMMENT ON COLUMN center_stocks.as_of IS '在庫基準日時';
COMMENT ON COLUMN center_stocks.received_at IS '受信日時';
COMMENT ON COLUMN center_stocks.created_at IS '作成日時';
COMMENT ON COLUMN center_stocks.created_by IS '作成者';
COMMENT ON COLUMN center_stocks.created_program IS '作成プログラム';
COMMENT ON COLUMN center_stocks.updated_at IS '更新日時';
COMMENT ON COLUMN center_stocks.updated_by IS '更新者';
COMMENT ON COLUMN center_stocks.updated_program IS '更新プログラム';
COMMENT ON COLUMN center_stocks.version IS '版';

-- EN-033 預託在庫
CREATE TABLE consignment_stocks (
  institution_code varchar(10) NOT NULL,
  lot_id bigint NOT NULL,
  quantity integer NOT NULL,
  last_replenished_on date,
  last_counted_on date,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT consignment_stocks_pk PRIMARY KEY (institution_code, lot_id),
  CONSTRAINT consignment_stocks_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institutions (institution_code),
  CONSTRAINT consignment_stocks_lot_id_fk FOREIGN KEY (lot_id) REFERENCES lots (lot_id)
);
COMMENT ON TABLE consignment_stocks IS '預託在庫';
COMMENT ON COLUMN consignment_stocks.institution_code IS '医療機関';
COMMENT ON COLUMN consignment_stocks.lot_id IS 'ロット';
COMMENT ON COLUMN consignment_stocks.quantity IS '預託数量';
COMMENT ON COLUMN consignment_stocks.last_replenished_on IS '最終補充日';
COMMENT ON COLUMN consignment_stocks.last_counted_on IS '最終棚卸日';
COMMENT ON COLUMN consignment_stocks.created_at IS '作成日時';
COMMENT ON COLUMN consignment_stocks.created_by IS '作成者';
COMMENT ON COLUMN consignment_stocks.created_program IS '作成プログラム';
COMMENT ON COLUMN consignment_stocks.updated_at IS '更新日時';
COMMENT ON COLUMN consignment_stocks.updated_by IS '更新者';
COMMENT ON COLUMN consignment_stocks.updated_program IS '更新プログラム';
COMMENT ON COLUMN consignment_stocks.version IS '版';

-- EN-033 預託在庫履歴（履歴テーブル）
CREATE TABLE consignment_stocks_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  institution_code varchar(10) NOT NULL,
  lot_id bigint NOT NULL,
  quantity integer NOT NULL,
  last_replenished_on date,
  last_counted_on date,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT consignment_stocks_history_pk PRIMARY KEY (history_no),
  CONSTRAINT consignment_stocks_history_operation_ck CHECK (operation IN ('登録', '更新', '削除'))
);
COMMENT ON TABLE consignment_stocks_history IS '預託在庫履歴';
COMMENT ON COLUMN consignment_stocks_history.history_no IS '履歴番号';
COMMENT ON COLUMN consignment_stocks_history.operation IS '操作';
COMMENT ON COLUMN consignment_stocks_history.institution_code IS '医療機関';
COMMENT ON COLUMN consignment_stocks_history.lot_id IS 'ロット';
COMMENT ON COLUMN consignment_stocks_history.quantity IS '預託数量';
COMMENT ON COLUMN consignment_stocks_history.last_replenished_on IS '最終補充日';
COMMENT ON COLUMN consignment_stocks_history.last_counted_on IS '最終棚卸日';
COMMENT ON COLUMN consignment_stocks_history.created_at IS '作成日時';
COMMENT ON COLUMN consignment_stocks_history.created_by IS '作成者';
COMMENT ON COLUMN consignment_stocks_history.created_program IS '作成プログラム';
COMMENT ON COLUMN consignment_stocks_history.updated_at IS '更新日時';
COMMENT ON COLUMN consignment_stocks_history.updated_by IS '更新者';
COMMENT ON COLUMN consignment_stocks_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN consignment_stocks_history.version IS '版';
CREATE INDEX consignment_stocks_history_key ON consignment_stocks_history (institution_code, lot_id);

-- EN-034 引き上げ
CREATE SEQUENCE consignment_withdrawals_withdrawal_no_seq;
COMMENT ON SEQUENCE consignment_withdrawals_withdrawal_no_seq IS '引き上げ番号（W + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 W00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
CREATE TABLE consignment_withdrawals (
  withdrawal_no varchar(12) NOT NULL,
  institution_code varchar(10) NOT NULL,
  lot_id bigint NOT NULL,
  withdrawal_date date NOT NULL,
  quantity integer NOT NULL,
  center_code varchar(4) NOT NULL,
  reason varchar(200),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT consignment_withdrawals_pk PRIMARY KEY (withdrawal_no),
  CONSTRAINT consignment_withdrawals_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institutions (institution_code),
  CONSTRAINT consignment_withdrawals_lot_id_fk FOREIGN KEY (lot_id) REFERENCES lots (lot_id),
  CONSTRAINT consignment_withdrawals_center_code_fk FOREIGN KEY (center_code) REFERENCES distribution_centers (center_code)
);
COMMENT ON TABLE consignment_withdrawals IS '引き上げ';
COMMENT ON COLUMN consignment_withdrawals.withdrawal_no IS '引き上げ番号。シーケンス consignment_withdrawals_withdrawal_no_seq から取る（W + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 W00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
COMMENT ON COLUMN consignment_withdrawals.institution_code IS '医療機関';
COMMENT ON COLUMN consignment_withdrawals.lot_id IS 'ロット';
COMMENT ON COLUMN consignment_withdrawals.withdrawal_date IS '引き上げ日';
COMMENT ON COLUMN consignment_withdrawals.quantity IS '引き上げ数量';
COMMENT ON COLUMN consignment_withdrawals.center_code IS '戻し先物流センター';
COMMENT ON COLUMN consignment_withdrawals.reason IS '引き上げ理由';
COMMENT ON COLUMN consignment_withdrawals.created_at IS '作成日時';
COMMENT ON COLUMN consignment_withdrawals.created_by IS '作成者';
COMMENT ON COLUMN consignment_withdrawals.created_program IS '作成プログラム';
COMMENT ON COLUMN consignment_withdrawals.updated_at IS '更新日時';
COMMENT ON COLUMN consignment_withdrawals.updated_by IS '更新者';
COMMENT ON COLUMN consignment_withdrawals.updated_program IS '更新プログラム';
COMMENT ON COLUMN consignment_withdrawals.version IS '版';

-- EN-034 引き上げ履歴（履歴テーブル）
CREATE TABLE consignment_withdrawals_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  withdrawal_no varchar(12) NOT NULL,
  institution_code varchar(10) NOT NULL,
  lot_id bigint NOT NULL,
  withdrawal_date date NOT NULL,
  quantity integer NOT NULL,
  center_code varchar(4) NOT NULL,
  reason varchar(200),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT consignment_withdrawals_history_pk PRIMARY KEY (history_no),
  CONSTRAINT consignment_withdrawals_history_operation_ck CHECK (operation IN ('登録', '更新', '削除'))
);
COMMENT ON TABLE consignment_withdrawals_history IS '引き上げ履歴';
COMMENT ON COLUMN consignment_withdrawals_history.history_no IS '履歴番号';
COMMENT ON COLUMN consignment_withdrawals_history.operation IS '操作';
COMMENT ON COLUMN consignment_withdrawals_history.withdrawal_no IS '引き上げ番号';
COMMENT ON COLUMN consignment_withdrawals_history.institution_code IS '医療機関';
COMMENT ON COLUMN consignment_withdrawals_history.lot_id IS 'ロット';
COMMENT ON COLUMN consignment_withdrawals_history.withdrawal_date IS '引き上げ日';
COMMENT ON COLUMN consignment_withdrawals_history.quantity IS '引き上げ数量';
COMMENT ON COLUMN consignment_withdrawals_history.center_code IS '戻し先物流センター';
COMMENT ON COLUMN consignment_withdrawals_history.reason IS '引き上げ理由';
COMMENT ON COLUMN consignment_withdrawals_history.created_at IS '作成日時';
COMMENT ON COLUMN consignment_withdrawals_history.created_by IS '作成者';
COMMENT ON COLUMN consignment_withdrawals_history.created_program IS '作成プログラム';
COMMENT ON COLUMN consignment_withdrawals_history.updated_at IS '更新日時';
COMMENT ON COLUMN consignment_withdrawals_history.updated_by IS '更新者';
COMMENT ON COLUMN consignment_withdrawals_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN consignment_withdrawals_history.version IS '版';
CREATE INDEX consignment_withdrawals_history_key ON consignment_withdrawals_history (withdrawal_no);

-- EN-035 消費報告
CREATE SEQUENCE consumption_reports_report_no_seq;
COMMENT ON SEQUENCE consumption_reports_report_no_seq IS '消費報告番号（C + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 C00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
CREATE TABLE consumption_reports (
  report_no varchar(12) NOT NULL,
  institution_code varchar(10) NOT NULL,
  report_type varchar(32) NOT NULL,
  reported_at timestamptz NOT NULL,
  reported_by varchar(36) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT consumption_reports_pk PRIMARY KEY (report_no),
  CONSTRAINT consumption_reports_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institutions (institution_code),
  CONSTRAINT consumption_reports_report_type_ck CHECK (report_type IN ('タブレット', '棚卸差')),
  CONSTRAINT consumption_reports_reported_by_fk FOREIGN KEY (reported_by) REFERENCES users (user_id)
);
COMMENT ON TABLE consumption_reports IS '消費報告';
COMMENT ON COLUMN consumption_reports.report_no IS '消費報告番号。シーケンス consumption_reports_report_no_seq から取る（C + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 C00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
COMMENT ON COLUMN consumption_reports.institution_code IS '医療機関';
COMMENT ON COLUMN consumption_reports.report_type IS '報告区分';
COMMENT ON COLUMN consumption_reports.reported_at IS '報告日時';
COMMENT ON COLUMN consumption_reports.reported_by IS '報告者';
COMMENT ON COLUMN consumption_reports.created_at IS '作成日時';
COMMENT ON COLUMN consumption_reports.created_by IS '作成者';
COMMENT ON COLUMN consumption_reports.created_program IS '作成プログラム';
COMMENT ON COLUMN consumption_reports.updated_at IS '更新日時';
COMMENT ON COLUMN consumption_reports.updated_by IS '更新者';
COMMENT ON COLUMN consumption_reports.updated_program IS '更新プログラム';
COMMENT ON COLUMN consumption_reports.version IS '版';

-- EN-035 消費報告履歴（履歴テーブル）
CREATE TABLE consumption_reports_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  report_no varchar(12) NOT NULL,
  institution_code varchar(10) NOT NULL,
  report_type varchar(32) NOT NULL,
  reported_at timestamptz NOT NULL,
  reported_by varchar(36) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT consumption_reports_history_pk PRIMARY KEY (history_no),
  CONSTRAINT consumption_reports_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT consumption_reports_history_report_type_ck CHECK (report_type IN ('タブレット', '棚卸差'))
);
COMMENT ON TABLE consumption_reports_history IS '消費報告履歴';
COMMENT ON COLUMN consumption_reports_history.history_no IS '履歴番号';
COMMENT ON COLUMN consumption_reports_history.operation IS '操作';
COMMENT ON COLUMN consumption_reports_history.report_no IS '消費報告番号';
COMMENT ON COLUMN consumption_reports_history.institution_code IS '医療機関';
COMMENT ON COLUMN consumption_reports_history.report_type IS '報告区分';
COMMENT ON COLUMN consumption_reports_history.reported_at IS '報告日時';
COMMENT ON COLUMN consumption_reports_history.reported_by IS '報告者';
COMMENT ON COLUMN consumption_reports_history.created_at IS '作成日時';
COMMENT ON COLUMN consumption_reports_history.created_by IS '作成者';
COMMENT ON COLUMN consumption_reports_history.created_program IS '作成プログラム';
COMMENT ON COLUMN consumption_reports_history.updated_at IS '更新日時';
COMMENT ON COLUMN consumption_reports_history.updated_by IS '更新者';
COMMENT ON COLUMN consumption_reports_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN consumption_reports_history.version IS '版';
CREATE INDEX consumption_reports_history_key ON consumption_reports_history (report_no);

-- EN-036 消費報告明細
CREATE SEQUENCE consumption_report_lines_report_line_id_seq;
COMMENT ON SEQUENCE consumption_report_lines_report_line_id_seq IS '消費報告明細 ID';
CREATE TABLE consumption_report_lines (
  report_no varchar(12) NOT NULL,
  line_no integer NOT NULL,
  report_line_id bigint NOT NULL DEFAULT nextval('consumption_report_lines_report_line_id_seq'),
  lot_id bigint NOT NULL,
  serial_no varchar(40),
  used_on date NOT NULL,
  quantity integer NOT NULL,
  capture_method varchar(32) NOT NULL,
  unit_price numeric(12,2) NOT NULL,
  price_type varchar(32) NOT NULL,
  amount numeric(12,0) NOT NULL,
  status varchar(32) NOT NULL,
  confirmed_by varchar(36),
  confirmed_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT consumption_report_lines_pk PRIMARY KEY (report_no, line_no),
  CONSTRAINT consumption_report_lines_report_no_fk FOREIGN KEY (report_no) REFERENCES consumption_reports (report_no),
  CONSTRAINT consumption_report_lines_report_line_id_uq UNIQUE (report_line_id),
  CONSTRAINT consumption_report_lines_lot_id_fk FOREIGN KEY (lot_id) REFERENCES lots (lot_id),
  CONSTRAINT consumption_report_lines_capture_method_ck CHECK (capture_method IN ('バーコード', '手入力')),
  CONSTRAINT consumption_report_lines_price_type_ck CHECK (price_type IN ('契約単価', '標準単価')),
  CONSTRAINT consumption_report_lines_status_ck CHECK (status IN ('入力', '確認', '請求の対象', '請求した', '取り消し')),
  CONSTRAINT consumption_report_lines_confirmed_by_fk FOREIGN KEY (confirmed_by) REFERENCES users (user_id)
);
COMMENT ON TABLE consumption_report_lines IS '消費報告明細';
COMMENT ON COLUMN consumption_report_lines.report_no IS '消費報告番号';
COMMENT ON COLUMN consumption_report_lines.line_no IS '明細番号';
COMMENT ON COLUMN consumption_report_lines.report_line_id IS '消費報告明細 ID。シーケンス consumption_report_lines_report_line_id_seq から取る';
COMMENT ON COLUMN consumption_report_lines.lot_id IS 'ロット';
COMMENT ON COLUMN consumption_report_lines.serial_no IS 'シリアル番号';
COMMENT ON COLUMN consumption_report_lines.used_on IS '使用日';
COMMENT ON COLUMN consumption_report_lines.quantity IS '消費数量';
COMMENT ON COLUMN consumption_report_lines.capture_method IS '読取方法';
COMMENT ON COLUMN consumption_report_lines.unit_price IS '単価';
COMMENT ON COLUMN consumption_report_lines.price_type IS '単価種別';
COMMENT ON COLUMN consumption_report_lines.amount IS '金額';
COMMENT ON COLUMN consumption_report_lines.status IS '状態';
COMMENT ON COLUMN consumption_report_lines.confirmed_by IS '確認者';
COMMENT ON COLUMN consumption_report_lines.confirmed_at IS '確認日時';
COMMENT ON COLUMN consumption_report_lines.created_at IS '作成日時';
COMMENT ON COLUMN consumption_report_lines.created_by IS '作成者';
COMMENT ON COLUMN consumption_report_lines.created_program IS '作成プログラム';
COMMENT ON COLUMN consumption_report_lines.updated_at IS '更新日時';
COMMENT ON COLUMN consumption_report_lines.updated_by IS '更新者';
COMMENT ON COLUMN consumption_report_lines.updated_program IS '更新プログラム';
COMMENT ON COLUMN consumption_report_lines.version IS '版';

-- EN-036 消費報告明細履歴（履歴テーブル）
CREATE TABLE consumption_report_lines_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  report_no varchar(12) NOT NULL,
  line_no integer NOT NULL,
  report_line_id bigint NOT NULL,
  lot_id bigint NOT NULL,
  serial_no varchar(40),
  used_on date NOT NULL,
  quantity integer NOT NULL,
  capture_method varchar(32) NOT NULL,
  unit_price numeric(12,2) NOT NULL,
  price_type varchar(32) NOT NULL,
  amount numeric(12,0) NOT NULL,
  status varchar(32) NOT NULL,
  confirmed_by varchar(36),
  confirmed_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT consumption_report_lines_history_pk PRIMARY KEY (history_no),
  CONSTRAINT consumption_report_lines_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT consumption_report_lines_history_capture_method_ck CHECK (capture_method IN ('バーコード', '手入力')),
  CONSTRAINT consumption_report_lines_history_price_type_ck CHECK (price_type IN ('契約単価', '標準単価')),
  CONSTRAINT consumption_report_lines_history_status_ck CHECK (status IN ('入力', '確認', '請求の対象', '請求した', '取り消し'))
);
COMMENT ON TABLE consumption_report_lines_history IS '消費報告明細履歴';
COMMENT ON COLUMN consumption_report_lines_history.history_no IS '履歴番号';
COMMENT ON COLUMN consumption_report_lines_history.operation IS '操作';
COMMENT ON COLUMN consumption_report_lines_history.report_no IS '消費報告番号';
COMMENT ON COLUMN consumption_report_lines_history.line_no IS '明細番号';
COMMENT ON COLUMN consumption_report_lines_history.report_line_id IS '消費報告明細 ID';
COMMENT ON COLUMN consumption_report_lines_history.lot_id IS 'ロット';
COMMENT ON COLUMN consumption_report_lines_history.serial_no IS 'シリアル番号';
COMMENT ON COLUMN consumption_report_lines_history.used_on IS '使用日';
COMMENT ON COLUMN consumption_report_lines_history.quantity IS '消費数量';
COMMENT ON COLUMN consumption_report_lines_history.capture_method IS '読取方法';
COMMENT ON COLUMN consumption_report_lines_history.unit_price IS '単価';
COMMENT ON COLUMN consumption_report_lines_history.price_type IS '単価種別';
COMMENT ON COLUMN consumption_report_lines_history.amount IS '金額';
COMMENT ON COLUMN consumption_report_lines_history.status IS '状態';
COMMENT ON COLUMN consumption_report_lines_history.confirmed_by IS '確認者';
COMMENT ON COLUMN consumption_report_lines_history.confirmed_at IS '確認日時';
COMMENT ON COLUMN consumption_report_lines_history.created_at IS '作成日時';
COMMENT ON COLUMN consumption_report_lines_history.created_by IS '作成者';
COMMENT ON COLUMN consumption_report_lines_history.created_program IS '作成プログラム';
COMMENT ON COLUMN consumption_report_lines_history.updated_at IS '更新日時';
COMMENT ON COLUMN consumption_report_lines_history.updated_by IS '更新者';
COMMENT ON COLUMN consumption_report_lines_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN consumption_report_lines_history.version IS '版';
CREATE INDEX consumption_report_lines_history_key ON consumption_report_lines_history (report_no, line_no);

-- EN-037 締め
CREATE SEQUENCE closings_closing_no_seq;
COMMENT ON SEQUENCE closings_closing_no_seq IS '締め番号（CL + 10 桁の数字（シーケンスの値を前ゼロで埋める。例 CL0000000001）。年と締め日を含まず、年で 1 に戻さない。欠番が出てよい（同じ締め日の締めは 1 つで、流し直しは同じ行の続きから行う））';
CREATE TABLE closings (
  closing_no varchar(12) NOT NULL,
  closing_date date NOT NULL,
  closing_day_type varchar(32) NOT NULL,
  period_from date NOT NULL,
  period_to date NOT NULL,
  process_status varchar(32) NOT NULL,
  started_at timestamptz NOT NULL,
  finished_at timestamptz,
  invoice_count integer,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT closings_pk PRIMARY KEY (closing_no),
  CONSTRAINT closings_closing_day_type_ck CHECK (closing_day_type IN ('月末', '20日', '25日')),
  CONSTRAINT closings_process_status_ck CHECK (process_status IN ('実行中', '完了', 'エラー'))
);
COMMENT ON TABLE closings IS '締め';
COMMENT ON COLUMN closings.closing_no IS '締め番号。シーケンス closings_closing_no_seq から取る（CL + 10 桁の数字（シーケンスの値を前ゼロで埋める。例 CL0000000001）。年と締め日を含まず、年で 1 に戻さない。欠番が出てよい（同じ締め日の締めは 1 つで、流し直しは同じ行の続きから行う））';
COMMENT ON COLUMN closings.closing_date IS '締め日';
COMMENT ON COLUMN closings.closing_day_type IS '締め日区分';
COMMENT ON COLUMN closings.period_from IS '対象期間開始日';
COMMENT ON COLUMN closings.period_to IS '対象期間終了日';
COMMENT ON COLUMN closings.process_status IS '処理状態';
COMMENT ON COLUMN closings.started_at IS '開始日時';
COMMENT ON COLUMN closings.finished_at IS '終了日時';
COMMENT ON COLUMN closings.invoice_count IS '請求書件数';
COMMENT ON COLUMN closings.created_at IS '作成日時';
COMMENT ON COLUMN closings.created_by IS '作成者';
COMMENT ON COLUMN closings.created_program IS '作成プログラム';
COMMENT ON COLUMN closings.updated_at IS '更新日時';
COMMENT ON COLUMN closings.updated_by IS '更新者';
COMMENT ON COLUMN closings.updated_program IS '更新プログラム';
COMMENT ON COLUMN closings.version IS '版';

-- EN-038 請求
CREATE TABLE invoices (
  invoice_no varchar(12) NOT NULL,
  closing_no varchar(12),
  billing_code varchar(10) NOT NULL,
  invoice_type varchar(32) NOT NULL,
  invoice_date date NOT NULL,
  addressee varchar(100) NOT NULL,
  subtotal numeric(12,0) NOT NULL,
  tax_amount numeric(12,0) NOT NULL,
  total_amount numeric(12,0) NOT NULL,
  paid_amount numeric(12,0) NOT NULL,
  payment_status varchar(32) NOT NULL,
  status varchar(32) NOT NULL,
  issued_at timestamptz,
  pdf_path varchar(400),
  cancelled_on date,
  cancel_reason varchar(200),
  original_invoice_no varchar(12),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT invoices_pk PRIMARY KEY (invoice_no),
  CONSTRAINT invoices_closing_no_fk FOREIGN KEY (closing_no) REFERENCES closings (closing_no),
  CONSTRAINT invoices_billing_code_fk FOREIGN KEY (billing_code) REFERENCES billing_parties (billing_code),
  CONSTRAINT invoices_invoice_type_ck CHECK (invoice_type IN ('通常', '出し直し', '移行残高')),
  CONSTRAINT invoices_payment_status_ck CHECK (payment_status IN ('未入金', '一部入金', '入金済み')),
  CONSTRAINT invoices_status_ck CHECK (status IN ('締めた', '発行した', '取り消し')),
  CONSTRAINT invoices_original_invoice_no_fk FOREIGN KEY (original_invoice_no) REFERENCES invoices (invoice_no)
);
COMMENT ON TABLE invoices IS '請求';
COMMENT ON COLUMN invoices.invoice_no IS '請求書番号。採番の表 number_sequences の番号の種類 invoices.invoice_no の行を取って足す（欠番を出さない）（IV + 10 桁の数字（採番 EN-050 の番号種類 invoices.invoice_no の次の値を前ゼロで埋める。例 IV0000000001）。年を含まず、年で 1 に戻さない。欠番を許さない（請求を作るトランザクションの中で採番の行を FOR UPDATE で取って 1 足す。DP-04）。取り消した請求書の番号は残し、出し直しは新しい番号を採る。移した過去の請求書番号と移行残高の請求の番号の形（MR-07 の移行の印）は INQ-123 の回答で見直す）';
COMMENT ON COLUMN invoices.closing_no IS '締め';
COMMENT ON COLUMN invoices.billing_code IS '請求先';
COMMENT ON COLUMN invoices.invoice_type IS '請求区分';
COMMENT ON COLUMN invoices.invoice_date IS '請求日';
COMMENT ON COLUMN invoices.addressee IS '宛名';
COMMENT ON COLUMN invoices.subtotal IS '税抜金額';
COMMENT ON COLUMN invoices.tax_amount IS '消費税額';
COMMENT ON COLUMN invoices.total_amount IS '請求金額';
COMMENT ON COLUMN invoices.paid_amount IS '入金済金額';
COMMENT ON COLUMN invoices.payment_status IS '入金状態';
COMMENT ON COLUMN invoices.status IS '状態';
COMMENT ON COLUMN invoices.issued_at IS '発行日時';
COMMENT ON COLUMN invoices.pdf_path IS '請求書ファイル';
COMMENT ON COLUMN invoices.cancelled_on IS '取消日';
COMMENT ON COLUMN invoices.cancel_reason IS '取消理由';
COMMENT ON COLUMN invoices.original_invoice_no IS '出し直し元請求';
COMMENT ON COLUMN invoices.created_at IS '作成日時';
COMMENT ON COLUMN invoices.created_by IS '作成者';
COMMENT ON COLUMN invoices.created_program IS '作成プログラム';
COMMENT ON COLUMN invoices.updated_at IS '更新日時';
COMMENT ON COLUMN invoices.updated_by IS '更新者';
COMMENT ON COLUMN invoices.updated_program IS '更新プログラム';
COMMENT ON COLUMN invoices.version IS '版';

-- EN-038 請求履歴（履歴テーブル）
CREATE TABLE invoices_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  invoice_no varchar(12) NOT NULL,
  closing_no varchar(12),
  billing_code varchar(10) NOT NULL,
  invoice_type varchar(32) NOT NULL,
  invoice_date date NOT NULL,
  addressee varchar(100) NOT NULL,
  subtotal numeric(12,0) NOT NULL,
  tax_amount numeric(12,0) NOT NULL,
  total_amount numeric(12,0) NOT NULL,
  paid_amount numeric(12,0) NOT NULL,
  payment_status varchar(32) NOT NULL,
  status varchar(32) NOT NULL,
  issued_at timestamptz,
  pdf_path varchar(400),
  cancelled_on date,
  cancel_reason varchar(200),
  original_invoice_no varchar(12),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT invoices_history_pk PRIMARY KEY (history_no),
  CONSTRAINT invoices_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT invoices_history_invoice_type_ck CHECK (invoice_type IN ('通常', '出し直し', '移行残高')),
  CONSTRAINT invoices_history_payment_status_ck CHECK (payment_status IN ('未入金', '一部入金', '入金済み')),
  CONSTRAINT invoices_history_status_ck CHECK (status IN ('締めた', '発行した', '取り消し'))
);
COMMENT ON TABLE invoices_history IS '請求履歴';
COMMENT ON COLUMN invoices_history.history_no IS '履歴番号';
COMMENT ON COLUMN invoices_history.operation IS '操作';
COMMENT ON COLUMN invoices_history.invoice_no IS '請求書番号';
COMMENT ON COLUMN invoices_history.closing_no IS '締め';
COMMENT ON COLUMN invoices_history.billing_code IS '請求先';
COMMENT ON COLUMN invoices_history.invoice_type IS '請求区分';
COMMENT ON COLUMN invoices_history.invoice_date IS '請求日';
COMMENT ON COLUMN invoices_history.addressee IS '宛名';
COMMENT ON COLUMN invoices_history.subtotal IS '税抜金額';
COMMENT ON COLUMN invoices_history.tax_amount IS '消費税額';
COMMENT ON COLUMN invoices_history.total_amount IS '請求金額';
COMMENT ON COLUMN invoices_history.paid_amount IS '入金済金額';
COMMENT ON COLUMN invoices_history.payment_status IS '入金状態';
COMMENT ON COLUMN invoices_history.status IS '状態';
COMMENT ON COLUMN invoices_history.issued_at IS '発行日時';
COMMENT ON COLUMN invoices_history.pdf_path IS '請求書ファイル';
COMMENT ON COLUMN invoices_history.cancelled_on IS '取消日';
COMMENT ON COLUMN invoices_history.cancel_reason IS '取消理由';
COMMENT ON COLUMN invoices_history.original_invoice_no IS '出し直し元請求';
COMMENT ON COLUMN invoices_history.created_at IS '作成日時';
COMMENT ON COLUMN invoices_history.created_by IS '作成者';
COMMENT ON COLUMN invoices_history.created_program IS '作成プログラム';
COMMENT ON COLUMN invoices_history.updated_at IS '更新日時';
COMMENT ON COLUMN invoices_history.updated_by IS '更新者';
COMMENT ON COLUMN invoices_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN invoices_history.version IS '版';
CREATE INDEX invoices_history_key ON invoices_history (invoice_no);

-- EN-039 請求明細
CREATE TABLE invoice_lines (
  invoice_no varchar(12) NOT NULL,
  line_no integer NOT NULL,
  line_type varchar(32) NOT NULL,
  shipment_line_id bigint,
  report_line_id bigint,
  return_no varchar(12),
  institution_code varchar(10) NOT NULL,
  sales_date date NOT NULL,
  product_code varchar(20) NOT NULL,
  lot_no varchar(40),
  quantity numeric(12,3) NOT NULL,
  unit_price numeric(12,2) NOT NULL,
  amount numeric(12,0) NOT NULL,
  tax_code varchar(4) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT invoice_lines_pk PRIMARY KEY (invoice_no, line_no),
  CONSTRAINT invoice_lines_invoice_no_fk FOREIGN KEY (invoice_no) REFERENCES invoices (invoice_no),
  CONSTRAINT invoice_lines_line_type_ck CHECK (line_type IN ('出荷', '消費', '返品')),
  CONSTRAINT invoice_lines_shipment_line_id_fk FOREIGN KEY (shipment_line_id) REFERENCES shipment_lines (shipment_line_id),
  CONSTRAINT invoice_lines_report_line_id_fk FOREIGN KEY (report_line_id) REFERENCES consumption_report_lines (report_line_id),
  CONSTRAINT invoice_lines_return_no_fk FOREIGN KEY (return_no) REFERENCES returns (return_no),
  CONSTRAINT invoice_lines_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institutions (institution_code),
  CONSTRAINT invoice_lines_product_code_fk FOREIGN KEY (product_code) REFERENCES products (product_code),
  CONSTRAINT invoice_lines_tax_code_fk FOREIGN KEY (tax_code) REFERENCES tax_categories (tax_code)
);
COMMENT ON TABLE invoice_lines IS '請求明細';
COMMENT ON COLUMN invoice_lines.invoice_no IS '請求書番号';
COMMENT ON COLUMN invoice_lines.line_no IS '明細番号';
COMMENT ON COLUMN invoice_lines.line_type IS '明細区分';
COMMENT ON COLUMN invoice_lines.shipment_line_id IS '出荷実績明細';
COMMENT ON COLUMN invoice_lines.report_line_id IS '消費報告明細';
COMMENT ON COLUMN invoice_lines.return_no IS '返品';
COMMENT ON COLUMN invoice_lines.institution_code IS '医療機関';
COMMENT ON COLUMN invoice_lines.sales_date IS '売上日';
COMMENT ON COLUMN invoice_lines.product_code IS '商品';
COMMENT ON COLUMN invoice_lines.lot_no IS 'ロット番号';
COMMENT ON COLUMN invoice_lines.quantity IS '数量';
COMMENT ON COLUMN invoice_lines.unit_price IS '単価';
COMMENT ON COLUMN invoice_lines.amount IS '金額';
COMMENT ON COLUMN invoice_lines.tax_code IS '税区分';
COMMENT ON COLUMN invoice_lines.created_at IS '作成日時';
COMMENT ON COLUMN invoice_lines.created_by IS '作成者';
COMMENT ON COLUMN invoice_lines.created_program IS '作成プログラム';
COMMENT ON COLUMN invoice_lines.updated_at IS '更新日時';
COMMENT ON COLUMN invoice_lines.updated_by IS '更新者';
COMMENT ON COLUMN invoice_lines.updated_program IS '更新プログラム';
COMMENT ON COLUMN invoice_lines.version IS '版';

-- EN-040 請求税額
CREATE TABLE invoice_taxes (
  invoice_no varchar(12) NOT NULL,
  tax_code varchar(4) NOT NULL,
  tax_rate numeric(4,1) NOT NULL,
  subtotal numeric(12,0) NOT NULL,
  tax_amount numeric(12,0) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT invoice_taxes_pk PRIMARY KEY (invoice_no, tax_code),
  CONSTRAINT invoice_taxes_invoice_no_fk FOREIGN KEY (invoice_no) REFERENCES invoices (invoice_no),
  CONSTRAINT invoice_taxes_tax_code_fk FOREIGN KEY (tax_code) REFERENCES tax_categories (tax_code)
);
COMMENT ON TABLE invoice_taxes IS '請求税額';
COMMENT ON COLUMN invoice_taxes.invoice_no IS '請求書番号';
COMMENT ON COLUMN invoice_taxes.tax_code IS '税区分';
COMMENT ON COLUMN invoice_taxes.tax_rate IS '税率';
COMMENT ON COLUMN invoice_taxes.subtotal IS '税抜金額';
COMMENT ON COLUMN invoice_taxes.tax_amount IS '消費税額';
COMMENT ON COLUMN invoice_taxes.created_at IS '作成日時';
COMMENT ON COLUMN invoice_taxes.created_by IS '作成者';
COMMENT ON COLUMN invoice_taxes.created_program IS '作成プログラム';
COMMENT ON COLUMN invoice_taxes.updated_at IS '更新日時';
COMMENT ON COLUMN invoice_taxes.updated_by IS '更新者';
COMMENT ON COLUMN invoice_taxes.updated_program IS '更新プログラム';
COMMENT ON COLUMN invoice_taxes.version IS '版';

-- EN-041 売上仕訳
CREATE SEQUENCE sales_journals_journal_no_seq;
COMMENT ON SEQUENCE sales_journals_journal_no_seq IS '仕訳番号（SJ + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 SJ00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい。会計システムの伝票番号（IF-07）に入るので、会計の側が欠番を許さないなら採番の表に替える（INQ-193））';
CREATE TABLE sales_journals (
  journal_no varchar(14) NOT NULL,
  invoice_no varchar(12) NOT NULL,
  journal_type varchar(32) NOT NULL,
  posting_date date NOT NULL,
  tax_code varchar(4) NOT NULL,
  subtotal numeric(12,0) NOT NULL,
  tax_amount numeric(12,0) NOT NULL,
  send_status varchar(32) NOT NULL,
  sent_at timestamptz,
  sent_file_name varchar(200),
  send_stop_reason varchar(200),
  send_stopped_at timestamptz,
  send_stopped_by varchar(36),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT sales_journals_pk PRIMARY KEY (journal_no),
  CONSTRAINT sales_journals_invoice_no_fk FOREIGN KEY (invoice_no) REFERENCES invoices (invoice_no),
  CONSTRAINT sales_journals_journal_type_ck CHECK (journal_type IN ('売上', '取り消し')),
  CONSTRAINT sales_journals_tax_code_fk FOREIGN KEY (tax_code) REFERENCES tax_categories (tax_code),
  CONSTRAINT sales_journals_send_status_ck CHECK (send_status IN ('未送信', '送信済み', '送信エラー', '送信中止')),
  CONSTRAINT sales_journals_send_stopped_by_fk FOREIGN KEY (send_stopped_by) REFERENCES users (user_id)
);
COMMENT ON TABLE sales_journals IS '売上仕訳';
COMMENT ON COLUMN sales_journals.journal_no IS '仕訳番号。シーケンス sales_journals_journal_no_seq から取る（SJ + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 SJ00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい。会計システムの伝票番号（IF-07）に入るので、会計の側が欠番を許さないなら採番の表に替える（INQ-193））';
COMMENT ON COLUMN sales_journals.invoice_no IS '請求';
COMMENT ON COLUMN sales_journals.journal_type IS '仕訳区分';
COMMENT ON COLUMN sales_journals.posting_date IS '計上日';
COMMENT ON COLUMN sales_journals.tax_code IS '税区分';
COMMENT ON COLUMN sales_journals.subtotal IS '税抜金額';
COMMENT ON COLUMN sales_journals.tax_amount IS '消費税額';
COMMENT ON COLUMN sales_journals.send_status IS '送信状態';
COMMENT ON COLUMN sales_journals.sent_at IS '送信日時';
COMMENT ON COLUMN sales_journals.sent_file_name IS '送信ファイル名';
COMMENT ON COLUMN sales_journals.send_stop_reason IS '送信中止理由';
COMMENT ON COLUMN sales_journals.send_stopped_at IS '送信中止日時';
COMMENT ON COLUMN sales_journals.send_stopped_by IS '送信中止者';
COMMENT ON COLUMN sales_journals.created_at IS '作成日時';
COMMENT ON COLUMN sales_journals.created_by IS '作成者';
COMMENT ON COLUMN sales_journals.created_program IS '作成プログラム';
COMMENT ON COLUMN sales_journals.updated_at IS '更新日時';
COMMENT ON COLUMN sales_journals.updated_by IS '更新者';
COMMENT ON COLUMN sales_journals.updated_program IS '更新プログラム';
COMMENT ON COLUMN sales_journals.version IS '版';

-- EN-041 売上仕訳履歴（履歴テーブル）
CREATE TABLE sales_journals_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  journal_no varchar(14) NOT NULL,
  invoice_no varchar(12) NOT NULL,
  journal_type varchar(32) NOT NULL,
  posting_date date NOT NULL,
  tax_code varchar(4) NOT NULL,
  subtotal numeric(12,0) NOT NULL,
  tax_amount numeric(12,0) NOT NULL,
  send_status varchar(32) NOT NULL,
  sent_at timestamptz,
  sent_file_name varchar(200),
  send_stop_reason varchar(200),
  send_stopped_at timestamptz,
  send_stopped_by varchar(36),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT sales_journals_history_pk PRIMARY KEY (history_no),
  CONSTRAINT sales_journals_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT sales_journals_history_journal_type_ck CHECK (journal_type IN ('売上', '取り消し')),
  CONSTRAINT sales_journals_history_send_status_ck CHECK (send_status IN ('未送信', '送信済み', '送信エラー', '送信中止'))
);
COMMENT ON TABLE sales_journals_history IS '売上仕訳履歴';
COMMENT ON COLUMN sales_journals_history.history_no IS '履歴番号';
COMMENT ON COLUMN sales_journals_history.operation IS '操作';
COMMENT ON COLUMN sales_journals_history.journal_no IS '仕訳番号';
COMMENT ON COLUMN sales_journals_history.invoice_no IS '請求';
COMMENT ON COLUMN sales_journals_history.journal_type IS '仕訳区分';
COMMENT ON COLUMN sales_journals_history.posting_date IS '計上日';
COMMENT ON COLUMN sales_journals_history.tax_code IS '税区分';
COMMENT ON COLUMN sales_journals_history.subtotal IS '税抜金額';
COMMENT ON COLUMN sales_journals_history.tax_amount IS '消費税額';
COMMENT ON COLUMN sales_journals_history.send_status IS '送信状態';
COMMENT ON COLUMN sales_journals_history.sent_at IS '送信日時';
COMMENT ON COLUMN sales_journals_history.sent_file_name IS '送信ファイル名';
COMMENT ON COLUMN sales_journals_history.send_stop_reason IS '送信中止理由';
COMMENT ON COLUMN sales_journals_history.send_stopped_at IS '送信中止日時';
COMMENT ON COLUMN sales_journals_history.send_stopped_by IS '送信中止者';
COMMENT ON COLUMN sales_journals_history.created_at IS '作成日時';
COMMENT ON COLUMN sales_journals_history.created_by IS '作成者';
COMMENT ON COLUMN sales_journals_history.created_program IS '作成プログラム';
COMMENT ON COLUMN sales_journals_history.updated_at IS '更新日時';
COMMENT ON COLUMN sales_journals_history.updated_by IS '更新者';
COMMENT ON COLUMN sales_journals_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN sales_journals_history.version IS '版';
CREATE INDEX sales_journals_history_key ON sales_journals_history (journal_no);

-- EN-042 入金
CREATE SEQUENCE receipts_receipt_no_seq;
COMMENT ON SEQUENCE receipts_receipt_no_seq IS '入金番号（RC + 10 桁の数字（シーケンスの値を前ゼロで埋める。例 RC0000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい（銀行の番号は銀行取引番号に持つ））';
CREATE TABLE receipts (
  receipt_no varchar(12) NOT NULL,
  receipt_date date NOT NULL,
  amount numeric(12,0) NOT NULL,
  payer_name varchar(100) NOT NULL,
  memo varchar(200),
  billing_code varchar(10),
  bank_ref varchar(40) NOT NULL,
  file_name varchar(200) NOT NULL,
  allocated_amount numeric(12,0) NOT NULL,
  allocation_status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT receipts_pk PRIMARY KEY (receipt_no),
  CONSTRAINT receipts_billing_code_fk FOREIGN KEY (billing_code) REFERENCES billing_parties (billing_code),
  CONSTRAINT receipts_bank_ref_uq UNIQUE (bank_ref),
  CONSTRAINT receipts_allocation_status_ck CHECK (allocation_status IN ('未消込', '一部消込', '消込済み'))
);
COMMENT ON TABLE receipts IS '入金';
COMMENT ON COLUMN receipts.receipt_no IS '入金番号。シーケンス receipts_receipt_no_seq から取る（RC + 10 桁の数字（シーケンスの値を前ゼロで埋める。例 RC0000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい（銀行の番号は銀行取引番号に持つ））';
COMMENT ON COLUMN receipts.receipt_date IS '入金日';
COMMENT ON COLUMN receipts.amount IS '入金額';
COMMENT ON COLUMN receipts.payer_name IS '振込依頼人名';
COMMENT ON COLUMN receipts.memo IS '摘要';
COMMENT ON COLUMN receipts.billing_code IS '請求先';
COMMENT ON COLUMN receipts.bank_ref IS '銀行取引番号';
COMMENT ON COLUMN receipts.file_name IS '取込ファイル名';
COMMENT ON COLUMN receipts.allocated_amount IS '消込済金額';
COMMENT ON COLUMN receipts.allocation_status IS '消込状態';
COMMENT ON COLUMN receipts.created_at IS '作成日時';
COMMENT ON COLUMN receipts.created_by IS '作成者';
COMMENT ON COLUMN receipts.created_program IS '作成プログラム';
COMMENT ON COLUMN receipts.updated_at IS '更新日時';
COMMENT ON COLUMN receipts.updated_by IS '更新者';
COMMENT ON COLUMN receipts.updated_program IS '更新プログラム';
COMMENT ON COLUMN receipts.version IS '版';

-- EN-042 入金履歴（履歴テーブル）
CREATE TABLE receipts_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  receipt_no varchar(12) NOT NULL,
  receipt_date date NOT NULL,
  amount numeric(12,0) NOT NULL,
  payer_name varchar(100) NOT NULL,
  memo varchar(200),
  billing_code varchar(10),
  bank_ref varchar(40) NOT NULL,
  file_name varchar(200) NOT NULL,
  allocated_amount numeric(12,0) NOT NULL,
  allocation_status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT receipts_history_pk PRIMARY KEY (history_no),
  CONSTRAINT receipts_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT receipts_history_allocation_status_ck CHECK (allocation_status IN ('未消込', '一部消込', '消込済み'))
);
COMMENT ON TABLE receipts_history IS '入金履歴';
COMMENT ON COLUMN receipts_history.history_no IS '履歴番号';
COMMENT ON COLUMN receipts_history.operation IS '操作';
COMMENT ON COLUMN receipts_history.receipt_no IS '入金番号';
COMMENT ON COLUMN receipts_history.receipt_date IS '入金日';
COMMENT ON COLUMN receipts_history.amount IS '入金額';
COMMENT ON COLUMN receipts_history.payer_name IS '振込依頼人名';
COMMENT ON COLUMN receipts_history.memo IS '摘要';
COMMENT ON COLUMN receipts_history.billing_code IS '請求先';
COMMENT ON COLUMN receipts_history.bank_ref IS '銀行取引番号';
COMMENT ON COLUMN receipts_history.file_name IS '取込ファイル名';
COMMENT ON COLUMN receipts_history.allocated_amount IS '消込済金額';
COMMENT ON COLUMN receipts_history.allocation_status IS '消込状態';
COMMENT ON COLUMN receipts_history.created_at IS '作成日時';
COMMENT ON COLUMN receipts_history.created_by IS '作成者';
COMMENT ON COLUMN receipts_history.created_program IS '作成プログラム';
COMMENT ON COLUMN receipts_history.updated_at IS '更新日時';
COMMENT ON COLUMN receipts_history.updated_by IS '更新者';
COMMENT ON COLUMN receipts_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN receipts_history.version IS '版';
CREATE INDEX receipts_history_key ON receipts_history (receipt_no);

-- EN-043 消込
CREATE SEQUENCE receipt_allocations_allocation_no_seq;
COMMENT ON SEQUENCE receipt_allocations_allocation_no_seq IS '消込番号';
CREATE TABLE receipt_allocations (
  allocation_no bigint NOT NULL DEFAULT nextval('receipt_allocations_allocation_no_seq'),
  receipt_no varchar(12) NOT NULL,
  invoice_no varchar(12) NOT NULL,
  amount numeric(12,0) NOT NULL,
  allocated_on date NOT NULL,
  method varchar(32) NOT NULL,
  status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT receipt_allocations_pk PRIMARY KEY (allocation_no),
  CONSTRAINT receipt_allocations_receipt_no_fk FOREIGN KEY (receipt_no) REFERENCES receipts (receipt_no),
  CONSTRAINT receipt_allocations_invoice_no_fk FOREIGN KEY (invoice_no) REFERENCES invoices (invoice_no),
  CONSTRAINT receipt_allocations_method_ck CHECK (method IN ('自動', '手動')),
  CONSTRAINT receipt_allocations_status_ck CHECK (status IN ('有効', '取り消し'))
);
COMMENT ON TABLE receipt_allocations IS '消込';
COMMENT ON COLUMN receipt_allocations.allocation_no IS '消込番号。シーケンス receipt_allocations_allocation_no_seq から取る';
COMMENT ON COLUMN receipt_allocations.receipt_no IS '入金';
COMMENT ON COLUMN receipt_allocations.invoice_no IS '請求';
COMMENT ON COLUMN receipt_allocations.amount IS '消込額';
COMMENT ON COLUMN receipt_allocations.allocated_on IS '消込日';
COMMENT ON COLUMN receipt_allocations.method IS '消込方法';
COMMENT ON COLUMN receipt_allocations.status IS '状態';
COMMENT ON COLUMN receipt_allocations.created_at IS '作成日時';
COMMENT ON COLUMN receipt_allocations.created_by IS '作成者';
COMMENT ON COLUMN receipt_allocations.created_program IS '作成プログラム';
COMMENT ON COLUMN receipt_allocations.updated_at IS '更新日時';
COMMENT ON COLUMN receipt_allocations.updated_by IS '更新者';
COMMENT ON COLUMN receipt_allocations.updated_program IS '更新プログラム';
COMMENT ON COLUMN receipt_allocations.version IS '版';

-- EN-043 消込履歴（履歴テーブル）
CREATE TABLE receipt_allocations_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  allocation_no bigint NOT NULL,
  receipt_no varchar(12) NOT NULL,
  invoice_no varchar(12) NOT NULL,
  amount numeric(12,0) NOT NULL,
  allocated_on date NOT NULL,
  method varchar(32) NOT NULL,
  status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT receipt_allocations_history_pk PRIMARY KEY (history_no),
  CONSTRAINT receipt_allocations_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT receipt_allocations_history_method_ck CHECK (method IN ('自動', '手動')),
  CONSTRAINT receipt_allocations_history_status_ck CHECK (status IN ('有効', '取り消し'))
);
COMMENT ON TABLE receipt_allocations_history IS '消込履歴';
COMMENT ON COLUMN receipt_allocations_history.history_no IS '履歴番号';
COMMENT ON COLUMN receipt_allocations_history.operation IS '操作';
COMMENT ON COLUMN receipt_allocations_history.allocation_no IS '消込番号';
COMMENT ON COLUMN receipt_allocations_history.receipt_no IS '入金';
COMMENT ON COLUMN receipt_allocations_history.invoice_no IS '請求';
COMMENT ON COLUMN receipt_allocations_history.amount IS '消込額';
COMMENT ON COLUMN receipt_allocations_history.allocated_on IS '消込日';
COMMENT ON COLUMN receipt_allocations_history.method IS '消込方法';
COMMENT ON COLUMN receipt_allocations_history.status IS '状態';
COMMENT ON COLUMN receipt_allocations_history.created_at IS '作成日時';
COMMENT ON COLUMN receipt_allocations_history.created_by IS '作成者';
COMMENT ON COLUMN receipt_allocations_history.created_program IS '作成プログラム';
COMMENT ON COLUMN receipt_allocations_history.updated_at IS '更新日時';
COMMENT ON COLUMN receipt_allocations_history.updated_by IS '更新者';
COMMENT ON COLUMN receipt_allocations_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN receipt_allocations_history.version IS '版';
CREATE INDEX receipt_allocations_history_key ON receipt_allocations_history (allocation_no);

-- EN-044 営業日カレンダー
CREATE TABLE business_calendar (
  calendar_date date NOT NULL,
  is_business_day boolean NOT NULL,
  holiday_name varchar(40),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT business_calendar_pk PRIMARY KEY (calendar_date)
);
COMMENT ON TABLE business_calendar IS '営業日カレンダー';
COMMENT ON COLUMN business_calendar.calendar_date IS '日付';
COMMENT ON COLUMN business_calendar.is_business_day IS '営業日';
COMMENT ON COLUMN business_calendar.holiday_name IS '祝日名';
COMMENT ON COLUMN business_calendar.created_at IS '作成日時';
COMMENT ON COLUMN business_calendar.created_by IS '作成者';
COMMENT ON COLUMN business_calendar.created_program IS '作成プログラム';
COMMENT ON COLUMN business_calendar.updated_at IS '更新日時';
COMMENT ON COLUMN business_calendar.updated_by IS '更新者';
COMMENT ON COLUMN business_calendar.updated_program IS '更新プログラム';
COMMENT ON COLUMN business_calendar.version IS '版';

-- EN-044 営業日カレンダー履歴（履歴テーブル）
CREATE TABLE business_calendar_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  calendar_date date NOT NULL,
  is_business_day boolean NOT NULL,
  holiday_name varchar(40),
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT business_calendar_history_pk PRIMARY KEY (history_no),
  CONSTRAINT business_calendar_history_operation_ck CHECK (operation IN ('登録', '更新', '削除'))
);
COMMENT ON TABLE business_calendar_history IS '営業日カレンダー履歴';
COMMENT ON COLUMN business_calendar_history.history_no IS '履歴番号';
COMMENT ON COLUMN business_calendar_history.operation IS '操作';
COMMENT ON COLUMN business_calendar_history.calendar_date IS '日付';
COMMENT ON COLUMN business_calendar_history.is_business_day IS '営業日';
COMMENT ON COLUMN business_calendar_history.holiday_name IS '祝日名';
COMMENT ON COLUMN business_calendar_history.created_at IS '作成日時';
COMMENT ON COLUMN business_calendar_history.created_by IS '作成者';
COMMENT ON COLUMN business_calendar_history.created_program IS '作成プログラム';
COMMENT ON COLUMN business_calendar_history.updated_at IS '更新日時';
COMMENT ON COLUMN business_calendar_history.updated_by IS '更新者';
COMMENT ON COLUMN business_calendar_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN business_calendar_history.version IS '版';
CREATE INDEX business_calendar_history_key ON business_calendar_history (calendar_date);

-- EN-045 センター稼働日
CREATE TABLE center_operating_days (
  center_code varchar(4) NOT NULL,
  calendar_date date NOT NULL,
  is_operating boolean NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT center_operating_days_pk PRIMARY KEY (center_code, calendar_date),
  CONSTRAINT center_operating_days_center_code_fk FOREIGN KEY (center_code) REFERENCES distribution_centers (center_code),
  CONSTRAINT center_operating_days_calendar_date_fk FOREIGN KEY (calendar_date) REFERENCES business_calendar (calendar_date)
);
COMMENT ON TABLE center_operating_days IS 'センター稼働日';
COMMENT ON COLUMN center_operating_days.center_code IS '物流センター';
COMMENT ON COLUMN center_operating_days.calendar_date IS '日付';
COMMENT ON COLUMN center_operating_days.is_operating IS '稼働';
COMMENT ON COLUMN center_operating_days.created_at IS '作成日時';
COMMENT ON COLUMN center_operating_days.created_by IS '作成者';
COMMENT ON COLUMN center_operating_days.created_program IS '作成プログラム';
COMMENT ON COLUMN center_operating_days.updated_at IS '更新日時';
COMMENT ON COLUMN center_operating_days.updated_by IS '更新者';
COMMENT ON COLUMN center_operating_days.updated_program IS '更新プログラム';
COMMENT ON COLUMN center_operating_days.version IS '版';

-- EN-045 センター稼働日履歴（履歴テーブル）
CREATE TABLE center_operating_days_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  center_code varchar(4) NOT NULL,
  calendar_date date NOT NULL,
  is_operating boolean NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT center_operating_days_history_pk PRIMARY KEY (history_no),
  CONSTRAINT center_operating_days_history_operation_ck CHECK (operation IN ('登録', '更新', '削除'))
);
COMMENT ON TABLE center_operating_days_history IS 'センター稼働日履歴';
COMMENT ON COLUMN center_operating_days_history.history_no IS '履歴番号';
COMMENT ON COLUMN center_operating_days_history.operation IS '操作';
COMMENT ON COLUMN center_operating_days_history.center_code IS '物流センター';
COMMENT ON COLUMN center_operating_days_history.calendar_date IS '日付';
COMMENT ON COLUMN center_operating_days_history.is_operating IS '稼働';
COMMENT ON COLUMN center_operating_days_history.created_at IS '作成日時';
COMMENT ON COLUMN center_operating_days_history.created_by IS '作成者';
COMMENT ON COLUMN center_operating_days_history.created_program IS '作成プログラム';
COMMENT ON COLUMN center_operating_days_history.updated_at IS '更新日時';
COMMENT ON COLUMN center_operating_days_history.updated_by IS '更新者';
COMMENT ON COLUMN center_operating_days_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN center_operating_days_history.version IS '版';
CREATE INDEX center_operating_days_history_key ON center_operating_days_history (center_code, calendar_date);

-- EN-046 送信待ち
CREATE SEQUENCE outbound_queue_queue_id_seq;
COMMENT ON SEQUENCE outbound_queue_queue_id_seq IS '送信待ち番号';
CREATE TABLE outbound_queue (
  queue_id bigint NOT NULL DEFAULT nextval('outbound_queue_queue_id_seq'),
  channel varchar(32) NOT NULL,
  attempt_count integer NOT NULL,
  idempotency_key varchar(100) NOT NULL,
  source_key varchar(100) NOT NULL,
  status varchar(32) NOT NULL,
  next_attempt_at timestamptz NOT NULL,
  last_error varchar(400),
  sent_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT outbound_queue_pk PRIMARY KEY (queue_id),
  CONSTRAINT outbound_queue_channel_ck CHECK (channel IN ('出荷指示', '売上仕訳', 'EDI結果', 'メール', '出荷停止', '請求書発行')),
  CONSTRAINT outbound_queue_idempotency_key_uq UNIQUE (idempotency_key),
  CONSTRAINT outbound_queue_status_ck CHECK (status IN ('待ち', '送り中', '済み', '失敗', '送信中止'))
);
COMMENT ON TABLE outbound_queue IS '送信待ち';
COMMENT ON COLUMN outbound_queue.queue_id IS '送信待ち番号。シーケンス outbound_queue_queue_id_seq から取る';
COMMENT ON COLUMN outbound_queue.channel IS '連携';
COMMENT ON COLUMN outbound_queue.attempt_count IS '送った回数';
COMMENT ON COLUMN outbound_queue.idempotency_key IS '送るキー';
COMMENT ON COLUMN outbound_queue.source_key IS '元データ';
COMMENT ON COLUMN outbound_queue.status IS '状態';
COMMENT ON COLUMN outbound_queue.next_attempt_at IS '次に送る時刻';
COMMENT ON COLUMN outbound_queue.last_error IS '直近エラー内容';
COMMENT ON COLUMN outbound_queue.sent_at IS '送り終えた時刻';
COMMENT ON COLUMN outbound_queue.created_at IS '作成日時';
COMMENT ON COLUMN outbound_queue.created_by IS '作成者';
COMMENT ON COLUMN outbound_queue.created_program IS '作成プログラム';
COMMENT ON COLUMN outbound_queue.updated_at IS '更新日時';
COMMENT ON COLUMN outbound_queue.updated_by IS '更新者';
COMMENT ON COLUMN outbound_queue.updated_program IS '更新プログラム';
COMMENT ON COLUMN outbound_queue.version IS '版';

-- EN-048 セッション
CREATE TABLE sessions (
  session_hash varchar(64) NOT NULL,
  user_id varchar(36) NOT NULL,
  started_at timestamptz NOT NULL,
  last_accessed_at timestamptz NOT NULL,
  expires_at timestamptz NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT sessions_pk PRIMARY KEY (session_hash),
  CONSTRAINT sessions_user_id_fk FOREIGN KEY (user_id) REFERENCES users (user_id)
);
COMMENT ON TABLE sessions IS 'セッション';
COMMENT ON COLUMN sessions.session_hash IS 'セッション ID ハッシュ';
COMMENT ON COLUMN sessions.user_id IS '利用者';
COMMENT ON COLUMN sessions.started_at IS '開始時刻';
COMMENT ON COLUMN sessions.last_accessed_at IS '最終操作時刻';
COMMENT ON COLUMN sessions.expires_at IS '期限';
COMMENT ON COLUMN sessions.created_at IS '作成日時';
COMMENT ON COLUMN sessions.created_by IS '作成者';
COMMENT ON COLUMN sessions.created_program IS '作成プログラム';
COMMENT ON COLUMN sessions.updated_at IS '更新日時';
COMMENT ON COLUMN sessions.updated_by IS '更新者';
COMMENT ON COLUMN sessions.updated_program IS '更新プログラム';
COMMENT ON COLUMN sessions.version IS '版';

-- EN-049 受付記録
CREATE TABLE idempotency_records (
  idempotency_key varchar(36) NOT NULL,
  user_id varchar(36) NOT NULL,
  api_id varchar(16) NOT NULL,
  request_hash varchar(64) NOT NULL,
  record_status varchar(32) NOT NULL,
  response_status integer,
  response_body text,
  received_at timestamptz NOT NULL,
  expires_at timestamptz NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT idempotency_records_pk PRIMARY KEY (idempotency_key, user_id, api_id),
  CONSTRAINT idempotency_records_user_id_fk FOREIGN KEY (user_id) REFERENCES users (user_id),
  CONSTRAINT idempotency_records_record_status_ck CHECK (record_status IN ('処理中', '済み'))
);
COMMENT ON TABLE idempotency_records IS '受付記録';
COMMENT ON COLUMN idempotency_records.idempotency_key IS '受付番号';
COMMENT ON COLUMN idempotency_records.user_id IS '利用者';
COMMENT ON COLUMN idempotency_records.api_id IS 'API ID';
COMMENT ON COLUMN idempotency_records.request_hash IS '要求ハッシュ';
COMMENT ON COLUMN idempotency_records.record_status IS '受付状態';
COMMENT ON COLUMN idempotency_records.response_status IS '応答コード';
COMMENT ON COLUMN idempotency_records.response_body IS '応答本文';
COMMENT ON COLUMN idempotency_records.received_at IS '受付日時';
COMMENT ON COLUMN idempotency_records.expires_at IS '期限';
COMMENT ON COLUMN idempotency_records.created_at IS '作成日時';
COMMENT ON COLUMN idempotency_records.created_by IS '作成者';
COMMENT ON COLUMN idempotency_records.created_program IS '作成プログラム';
COMMENT ON COLUMN idempotency_records.updated_at IS '更新日時';
COMMENT ON COLUMN idempotency_records.updated_by IS '更新者';
COMMENT ON COLUMN idempotency_records.updated_program IS '更新プログラム';
COMMENT ON COLUMN idempotency_records.version IS '版';

-- EN-050 採番
CREATE TABLE number_sequences (
  number_type varchar(64) NOT NULL,
  next_value bigint NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT number_sequences_pk PRIMARY KEY (number_type)
);
COMMENT ON TABLE number_sequences IS '採番';
COMMENT ON COLUMN number_sequences.number_type IS '番号種類';
COMMENT ON COLUMN number_sequences.next_value IS '次番号';
COMMENT ON COLUMN number_sequences.created_at IS '作成日時';
COMMENT ON COLUMN number_sequences.created_by IS '作成者';
COMMENT ON COLUMN number_sequences.created_program IS '作成プログラム';
COMMENT ON COLUMN number_sequences.updated_at IS '更新日時';
COMMENT ON COLUMN number_sequences.updated_by IS '更新者';
COMMENT ON COLUMN number_sequences.updated_program IS '更新プログラム';
COMMENT ON COLUMN number_sequences.version IS '版';

-- EN-051 ジョブ記録
CREATE SEQUENCE job_runs_job_run_id_seq;
COMMENT ON SEQUENCE job_runs_job_run_id_seq IS 'ジョブ記録番号';
CREATE TABLE job_runs (
  job_run_id bigint NOT NULL DEFAULT nextval('job_runs_job_run_id_seq'),
  job_id varchar(16) NOT NULL,
  trigger_type varchar(32) NOT NULL,
  started_by varchar(36),
  started_at timestamptz NOT NULL,
  finished_at timestamptz,
  run_status varchar(32) NOT NULL,
  processed_count integer,
  result_detail text,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT job_runs_pk PRIMARY KEY (job_run_id),
  CONSTRAINT job_runs_trigger_type_ck CHECK (trigger_type IN ('定時', '手動')),
  CONSTRAINT job_runs_started_by_fk FOREIGN KEY (started_by) REFERENCES users (user_id),
  CONSTRAINT job_runs_run_status_ck CHECK (run_status IN ('実行中', '正常終了', '異常終了', '見送り'))
);
COMMENT ON TABLE job_runs IS 'ジョブ記録';
COMMENT ON COLUMN job_runs.job_run_id IS 'ジョブ記録番号。シーケンス job_runs_job_run_id_seq から取る';
COMMENT ON COLUMN job_runs.job_id IS 'ジョブ ID';
COMMENT ON COLUMN job_runs.trigger_type IS '起動区分';
COMMENT ON COLUMN job_runs.started_by IS '起動者';
COMMENT ON COLUMN job_runs.started_at IS '開始日時';
COMMENT ON COLUMN job_runs.finished_at IS '終了日時';
COMMENT ON COLUMN job_runs.run_status IS '実行状態';
COMMENT ON COLUMN job_runs.processed_count IS '処理件数';
COMMENT ON COLUMN job_runs.result_detail IS '結果内容';
COMMENT ON COLUMN job_runs.created_at IS '作成日時';
COMMENT ON COLUMN job_runs.created_by IS '作成者';
COMMENT ON COLUMN job_runs.created_program IS '作成プログラム';
COMMENT ON COLUMN job_runs.updated_at IS '更新日時';
COMMENT ON COLUMN job_runs.updated_by IS '更新者';
COMMENT ON COLUMN job_runs.updated_program IS '更新プログラム';
COMMENT ON COLUMN job_runs.version IS '版';
