-- データベースの表・索引・制約の定義。テーブル定義から自動で作る
-- 生成物。手で直さない（tools/gen_ddl.py がエンティティ定義の YAML から作る）

-- EN-002 営業所
CREATE TABLE sales_office (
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
  CONSTRAINT sales_office_pk PRIMARY KEY (office_code),
  CONSTRAINT sales_office_office_type_ck CHECK (office_type IN ('本社', '営業所'))
);
COMMENT ON TABLE sales_office IS '営業所';
COMMENT ON COLUMN sales_office.office_code IS '営業所コード';
COMMENT ON COLUMN sales_office.office_name IS '営業所名';
COMMENT ON COLUMN sales_office.office_type IS '拠点区分';
COMMENT ON COLUMN sales_office.phone_no IS '電話番号';
COMMENT ON COLUMN sales_office.created_at IS '作成日時';
COMMENT ON COLUMN sales_office.created_by IS '作成者';
COMMENT ON COLUMN sales_office.created_program IS '作成プログラム';
COMMENT ON COLUMN sales_office.updated_at IS '更新日時';
COMMENT ON COLUMN sales_office.updated_by IS '更新者';
COMMENT ON COLUMN sales_office.updated_program IS '更新プログラム';
COMMENT ON COLUMN sales_office.version IS '版';

-- EN-002 営業所履歴（履歴テーブル）
CREATE TABLE sales_office_history (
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
  CONSTRAINT sales_office_history_pk PRIMARY KEY (history_no),
  CONSTRAINT sales_office_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT sales_office_history_office_type_ck CHECK (office_type IN ('本社', '営業所'))
);
COMMENT ON TABLE sales_office_history IS '営業所履歴';
COMMENT ON COLUMN sales_office_history.history_no IS '履歴番号';
COMMENT ON COLUMN sales_office_history.operation IS '操作';
COMMENT ON COLUMN sales_office_history.office_code IS '営業所コード';
COMMENT ON COLUMN sales_office_history.office_name IS '営業所名';
COMMENT ON COLUMN sales_office_history.office_type IS '拠点区分';
COMMENT ON COLUMN sales_office_history.phone_no IS '電話番号';
COMMENT ON COLUMN sales_office_history.created_at IS '作成日時';
COMMENT ON COLUMN sales_office_history.created_by IS '作成者';
COMMENT ON COLUMN sales_office_history.created_program IS '作成プログラム';
COMMENT ON COLUMN sales_office_history.updated_at IS '更新日時';
COMMENT ON COLUMN sales_office_history.updated_by IS '更新者';
COMMENT ON COLUMN sales_office_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN sales_office_history.version IS '版';
CREATE INDEX sales_office_history_key ON sales_office_history (office_code);

-- EN-001 社員
CREATE TABLE employee (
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
  CONSTRAINT employee_pk PRIMARY KEY (employee_no),
  CONSTRAINT employee_office_code_fk FOREIGN KEY (office_code) REFERENCES sales_office (office_code),
  CONSTRAINT employee_employment_status_ck CHECK (employment_status IN ('在籍', '退職'))
);
COMMENT ON TABLE employee IS '社員';
COMMENT ON COLUMN employee.employee_no IS '社員番号';
COMMENT ON COLUMN employee.employee_name IS '氏名';
COMMENT ON COLUMN employee.office_code IS '所属営業所';
COMMENT ON COLUMN employee.job_title IS '役職';
COMMENT ON COLUMN employee.email IS 'メールアドレス';
COMMENT ON COLUMN employee.employment_status IS '在籍状態';
COMMENT ON COLUMN employee.retired_on IS '退職日';
COMMENT ON COLUMN employee.created_at IS '作成日時';
COMMENT ON COLUMN employee.created_by IS '作成者';
COMMENT ON COLUMN employee.created_program IS '作成プログラム';
COMMENT ON COLUMN employee.updated_at IS '更新日時';
COMMENT ON COLUMN employee.updated_by IS '更新者';
COMMENT ON COLUMN employee.updated_program IS '更新プログラム';
COMMENT ON COLUMN employee.version IS '版';

-- EN-001 社員履歴（履歴テーブル）
CREATE TABLE employee_history (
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
  CONSTRAINT employee_history_pk PRIMARY KEY (history_no),
  CONSTRAINT employee_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT employee_history_employment_status_ck CHECK (employment_status IN ('在籍', '退職'))
);
COMMENT ON TABLE employee_history IS '社員履歴';
COMMENT ON COLUMN employee_history.history_no IS '履歴番号';
COMMENT ON COLUMN employee_history.operation IS '操作';
COMMENT ON COLUMN employee_history.employee_no IS '社員番号';
COMMENT ON COLUMN employee_history.employee_name IS '氏名';
COMMENT ON COLUMN employee_history.office_code IS '所属営業所';
COMMENT ON COLUMN employee_history.job_title IS '役職';
COMMENT ON COLUMN employee_history.email IS 'メールアドレス';
COMMENT ON COLUMN employee_history.employment_status IS '在籍状態';
COMMENT ON COLUMN employee_history.retired_on IS '退職日';
COMMENT ON COLUMN employee_history.created_at IS '作成日時';
COMMENT ON COLUMN employee_history.created_by IS '作成者';
COMMENT ON COLUMN employee_history.created_program IS '作成プログラム';
COMMENT ON COLUMN employee_history.updated_at IS '更新日時';
COMMENT ON COLUMN employee_history.updated_by IS '更新者';
COMMENT ON COLUMN employee_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN employee_history.version IS '版';
CREATE INDEX employee_history_key ON employee_history (employee_no);

-- EN-003 物流センター
CREATE TABLE distribution_center (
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
  CONSTRAINT distribution_center_pk PRIMARY KEY (center_code),
  CONSTRAINT distribution_center_center_status_ck CHECK (center_status IN ('稼働', '停止'))
);
COMMENT ON TABLE distribution_center IS '物流センター';
COMMENT ON COLUMN distribution_center.center_code IS '物流センターコード';
COMMENT ON COLUMN distribution_center.center_name IS '物流センター名';
COMMENT ON COLUMN distribution_center.wms_site_code IS '倉庫拠点コード';
COMMENT ON COLUMN distribution_center.saturday_open IS '土曜稼働';
COMMENT ON COLUMN distribution_center.center_status IS '稼働状態';
COMMENT ON COLUMN distribution_center.created_at IS '作成日時';
COMMENT ON COLUMN distribution_center.created_by IS '作成者';
COMMENT ON COLUMN distribution_center.created_program IS '作成プログラム';
COMMENT ON COLUMN distribution_center.updated_at IS '更新日時';
COMMENT ON COLUMN distribution_center.updated_by IS '更新者';
COMMENT ON COLUMN distribution_center.updated_program IS '更新プログラム';
COMMENT ON COLUMN distribution_center.version IS '版';

-- EN-003 物流センター履歴（履歴テーブル）
CREATE TABLE distribution_center_history (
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
  CONSTRAINT distribution_center_history_pk PRIMARY KEY (history_no),
  CONSTRAINT distribution_center_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT distribution_center_history_center_status_ck CHECK (center_status IN ('稼働', '停止'))
);
COMMENT ON TABLE distribution_center_history IS '物流センター履歴';
COMMENT ON COLUMN distribution_center_history.history_no IS '履歴番号';
COMMENT ON COLUMN distribution_center_history.operation IS '操作';
COMMENT ON COLUMN distribution_center_history.center_code IS '物流センターコード';
COMMENT ON COLUMN distribution_center_history.center_name IS '物流センター名';
COMMENT ON COLUMN distribution_center_history.wms_site_code IS '倉庫拠点コード';
COMMENT ON COLUMN distribution_center_history.saturday_open IS '土曜稼働';
COMMENT ON COLUMN distribution_center_history.center_status IS '稼働状態';
COMMENT ON COLUMN distribution_center_history.created_at IS '作成日時';
COMMENT ON COLUMN distribution_center_history.created_by IS '作成者';
COMMENT ON COLUMN distribution_center_history.created_program IS '作成プログラム';
COMMENT ON COLUMN distribution_center_history.updated_at IS '更新日時';
COMMENT ON COLUMN distribution_center_history.updated_by IS '更新者';
COMMENT ON COLUMN distribution_center_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN distribution_center_history.version IS '版';
CREATE INDEX distribution_center_history_key ON distribution_center_history (center_code);

-- EN-011 請求先
CREATE TABLE billing_party (
  billing_code varchar(10) NOT NULL,
  billing_name varchar(100) NOT NULL,
  billing_type varchar(32) NOT NULL,
  closing_day_type varchar(32),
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
  CONSTRAINT billing_party_pk PRIMARY KEY (billing_code),
  CONSTRAINT billing_party_billing_type_ck CHECK (billing_type IN ('医療機関ごと', '法人一括')),
  CONSTRAINT billing_party_closing_day_type_ck CHECK (closing_day_type IN ('月末', '20日', '25日'))
);
COMMENT ON TABLE billing_party IS '請求先';
COMMENT ON COLUMN billing_party.billing_code IS '請求先コード';
COMMENT ON COLUMN billing_party.billing_name IS '請求先名';
COMMENT ON COLUMN billing_party.billing_type IS '請求区分';
COMMENT ON COLUMN billing_party.closing_day_type IS '締め日区分';
COMMENT ON COLUMN billing_party.attention IS '宛名部署';
COMMENT ON COLUMN billing_party.postal_code IS '郵便番号';
COMMENT ON COLUMN billing_party.address IS '住所';
COMMENT ON COLUMN billing_party.phone_no IS '電話番号';
COMMENT ON COLUMN billing_party.invoice_email IS '請求書通知メールアドレス';
COMMENT ON COLUMN billing_party.payer_name_kana IS '振込名義カナ';
COMMENT ON COLUMN billing_party.created_at IS '作成日時';
COMMENT ON COLUMN billing_party.created_by IS '作成者';
COMMENT ON COLUMN billing_party.created_program IS '作成プログラム';
COMMENT ON COLUMN billing_party.updated_at IS '更新日時';
COMMENT ON COLUMN billing_party.updated_by IS '更新者';
COMMENT ON COLUMN billing_party.updated_program IS '更新プログラム';
COMMENT ON COLUMN billing_party.version IS '版';

-- EN-011 請求先履歴（履歴テーブル）
CREATE TABLE billing_party_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  billing_code varchar(10) NOT NULL,
  billing_name varchar(100) NOT NULL,
  billing_type varchar(32) NOT NULL,
  closing_day_type varchar(32),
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
  CONSTRAINT billing_party_history_pk PRIMARY KEY (history_no),
  CONSTRAINT billing_party_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT billing_party_history_billing_type_ck CHECK (billing_type IN ('医療機関ごと', '法人一括')),
  CONSTRAINT billing_party_history_closing_day_type_ck CHECK (closing_day_type IN ('月末', '20日', '25日'))
);
COMMENT ON TABLE billing_party_history IS '請求先履歴';
COMMENT ON COLUMN billing_party_history.history_no IS '履歴番号';
COMMENT ON COLUMN billing_party_history.operation IS '操作';
COMMENT ON COLUMN billing_party_history.billing_code IS '請求先コード';
COMMENT ON COLUMN billing_party_history.billing_name IS '請求先名';
COMMENT ON COLUMN billing_party_history.billing_type IS '請求区分';
COMMENT ON COLUMN billing_party_history.closing_day_type IS '締め日区分';
COMMENT ON COLUMN billing_party_history.attention IS '宛名部署';
COMMENT ON COLUMN billing_party_history.postal_code IS '郵便番号';
COMMENT ON COLUMN billing_party_history.address IS '住所';
COMMENT ON COLUMN billing_party_history.phone_no IS '電話番号';
COMMENT ON COLUMN billing_party_history.invoice_email IS '請求書通知メールアドレス';
COMMENT ON COLUMN billing_party_history.payer_name_kana IS '振込名義カナ';
COMMENT ON COLUMN billing_party_history.created_at IS '作成日時';
COMMENT ON COLUMN billing_party_history.created_by IS '作成者';
COMMENT ON COLUMN billing_party_history.created_program IS '作成プログラム';
COMMENT ON COLUMN billing_party_history.updated_at IS '更新日時';
COMMENT ON COLUMN billing_party_history.updated_by IS '更新者';
COMMENT ON COLUMN billing_party_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN billing_party_history.version IS '版';
CREATE INDEX billing_party_history_key ON billing_party_history (billing_code);

-- EN-008 医療機関
CREATE TABLE medical_institution (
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
  CONSTRAINT medical_institution_pk PRIMARY KEY (institution_code),
  CONSTRAINT medical_institution_institution_type_ck CHECK (institution_type IN ('病院', '診療所', '調剤薬局')),
  CONSTRAINT medical_institution_billing_code_fk FOREIGN KEY (billing_code) REFERENCES billing_party (billing_code),
  CONSTRAINT medical_institution_office_code_fk FOREIGN KEY (office_code) REFERENCES sales_office (office_code),
  CONSTRAINT medical_institution_sales_rep_no_fk FOREIGN KEY (sales_rep_no) REFERENCES employee (employee_no),
  CONSTRAINT medical_institution_closing_day_type_ck CHECK (closing_day_type IN ('月末', '20日', '25日')),
  CONSTRAINT medical_institution_edi_partner_code_uq UNIQUE (edi_partner_code),
  CONSTRAINT medical_institution_trade_status_ck CHECK (trade_status IN ('取引中', '取引停止'))
);
COMMENT ON TABLE medical_institution IS '医療機関';
COMMENT ON COLUMN medical_institution.institution_code IS '医療機関コード';
COMMENT ON COLUMN medical_institution.institution_name IS '医療機関名';
COMMENT ON COLUMN medical_institution.institution_name_kana IS '医療機関名カナ';
COMMENT ON COLUMN medical_institution.institution_type IS '医療機関種別';
COMMENT ON COLUMN medical_institution.billing_code IS '請求先';
COMMENT ON COLUMN medical_institution.office_code IS '担当営業所';
COMMENT ON COLUMN medical_institution.sales_rep_no IS '担当営業';
COMMENT ON COLUMN medical_institution.closing_day_type IS '締め日区分';
COMMENT ON COLUMN medical_institution.invoice_mail_required IS '請求書郵送要否';
COMMENT ON COLUMN medical_institution.lot_on_invoice IS 'ロット番号記載要否';
COMMENT ON COLUMN medical_institution.consignment_enabled IS '預託在庫有無';
COMMENT ON COLUMN medical_institution.web_order_enabled IS 'Web 注文可否';
COMMENT ON COLUMN medical_institution.edi_enabled IS 'EDI 接続有無';
COMMENT ON COLUMN medical_institution.edi_partner_code IS 'EDI 取引先コード';
COMMENT ON COLUMN medical_institution.postal_code IS '郵便番号';
COMMENT ON COLUMN medical_institution.address IS '住所';
COMMENT ON COLUMN medical_institution.phone_no IS '電話番号';
COMMENT ON COLUMN medical_institution.trade_status IS '取引状態';
COMMENT ON COLUMN medical_institution.trade_stopped_on IS '取引停止日';
COMMENT ON COLUMN medical_institution.created_at IS '作成日時';
COMMENT ON COLUMN medical_institution.created_by IS '作成者';
COMMENT ON COLUMN medical_institution.created_program IS '作成プログラム';
COMMENT ON COLUMN medical_institution.updated_at IS '更新日時';
COMMENT ON COLUMN medical_institution.updated_by IS '更新者';
COMMENT ON COLUMN medical_institution.updated_program IS '更新プログラム';
COMMENT ON COLUMN medical_institution.version IS '版';

-- EN-008 医療機関履歴（履歴テーブル）
CREATE TABLE medical_institution_history (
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
  CONSTRAINT medical_institution_history_pk PRIMARY KEY (history_no),
  CONSTRAINT medical_institution_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT medical_institution_history_institution_type_ck CHECK (institution_type IN ('病院', '診療所', '調剤薬局')),
  CONSTRAINT medical_institution_history_closing_day_type_ck CHECK (closing_day_type IN ('月末', '20日', '25日')),
  CONSTRAINT medical_institution_history_trade_status_ck CHECK (trade_status IN ('取引中', '取引停止'))
);
COMMENT ON TABLE medical_institution_history IS '医療機関履歴';
COMMENT ON COLUMN medical_institution_history.history_no IS '履歴番号';
COMMENT ON COLUMN medical_institution_history.operation IS '操作';
COMMENT ON COLUMN medical_institution_history.institution_code IS '医療機関コード';
COMMENT ON COLUMN medical_institution_history.institution_name IS '医療機関名';
COMMENT ON COLUMN medical_institution_history.institution_name_kana IS '医療機関名カナ';
COMMENT ON COLUMN medical_institution_history.institution_type IS '医療機関種別';
COMMENT ON COLUMN medical_institution_history.billing_code IS '請求先';
COMMENT ON COLUMN medical_institution_history.office_code IS '担当営業所';
COMMENT ON COLUMN medical_institution_history.sales_rep_no IS '担当営業';
COMMENT ON COLUMN medical_institution_history.closing_day_type IS '締め日区分';
COMMENT ON COLUMN medical_institution_history.invoice_mail_required IS '請求書郵送要否';
COMMENT ON COLUMN medical_institution_history.lot_on_invoice IS 'ロット番号記載要否';
COMMENT ON COLUMN medical_institution_history.consignment_enabled IS '預託在庫有無';
COMMENT ON COLUMN medical_institution_history.web_order_enabled IS 'Web 注文可否';
COMMENT ON COLUMN medical_institution_history.edi_enabled IS 'EDI 接続有無';
COMMENT ON COLUMN medical_institution_history.edi_partner_code IS 'EDI 取引先コード';
COMMENT ON COLUMN medical_institution_history.postal_code IS '郵便番号';
COMMENT ON COLUMN medical_institution_history.address IS '住所';
COMMENT ON COLUMN medical_institution_history.phone_no IS '電話番号';
COMMENT ON COLUMN medical_institution_history.trade_status IS '取引状態';
COMMENT ON COLUMN medical_institution_history.trade_stopped_on IS '取引停止日';
COMMENT ON COLUMN medical_institution_history.created_at IS '作成日時';
COMMENT ON COLUMN medical_institution_history.created_by IS '作成者';
COMMENT ON COLUMN medical_institution_history.created_program IS '作成プログラム';
COMMENT ON COLUMN medical_institution_history.updated_at IS '更新日時';
COMMENT ON COLUMN medical_institution_history.updated_by IS '更新者';
COMMENT ON COLUMN medical_institution_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN medical_institution_history.version IS '版';
CREATE INDEX medical_institution_history_key ON medical_institution_history (institution_code);

-- EN-010 医療機関担当者
CREATE SEQUENCE medical_institution_contact_contact_no_seq;
COMMENT ON SEQUENCE medical_institution_contact_contact_no_seq IS '医療機関担当者番号（P + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 P00000000001）。利用者の登録のときに採り、欠番が出てよい）';
CREATE TABLE medical_institution_contact (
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
  CONSTRAINT medical_institution_contact_pk PRIMARY KEY (contact_no),
  CONSTRAINT medical_institution_contact_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institution (institution_code),
  CONSTRAINT medical_institution_contact_contact_status_ck CHECK (contact_status IN ('担当中', '担当外'))
);
COMMENT ON TABLE medical_institution_contact IS '医療機関担当者';
COMMENT ON COLUMN medical_institution_contact.contact_no IS '医療機関担当者番号。シーケンス medical_institution_contact_contact_no_seq から取る（P + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 P00000000001）。利用者の登録のときに採り、欠番が出てよい）';
COMMENT ON COLUMN medical_institution_contact.institution_code IS '医療機関';
COMMENT ON COLUMN medical_institution_contact.contact_name IS '氏名';
COMMENT ON COLUMN medical_institution_contact.department_name IS '部署名';
COMMENT ON COLUMN medical_institution_contact.email IS 'メールアドレス';
COMMENT ON COLUMN medical_institution_contact.invoice_recipient IS '請求書受取';
COMMENT ON COLUMN medical_institution_contact.contact_status IS '担当状態';
COMMENT ON COLUMN medical_institution_contact.created_at IS '作成日時';
COMMENT ON COLUMN medical_institution_contact.created_by IS '作成者';
COMMENT ON COLUMN medical_institution_contact.created_program IS '作成プログラム';
COMMENT ON COLUMN medical_institution_contact.updated_at IS '更新日時';
COMMENT ON COLUMN medical_institution_contact.updated_by IS '更新者';
COMMENT ON COLUMN medical_institution_contact.updated_program IS '更新プログラム';
COMMENT ON COLUMN medical_institution_contact.version IS '版';

-- EN-010 医療機関担当者履歴（履歴テーブル）
CREATE TABLE medical_institution_contact_history (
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
  CONSTRAINT medical_institution_contact_history_pk PRIMARY KEY (history_no),
  CONSTRAINT medical_institution_contact_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT medical_institution_contact_history_contact_status_ck CHECK (contact_status IN ('担当中', '担当外'))
);
COMMENT ON TABLE medical_institution_contact_history IS '医療機関担当者履歴';
COMMENT ON COLUMN medical_institution_contact_history.history_no IS '履歴番号';
COMMENT ON COLUMN medical_institution_contact_history.operation IS '操作';
COMMENT ON COLUMN medical_institution_contact_history.contact_no IS '医療機関担当者番号';
COMMENT ON COLUMN medical_institution_contact_history.institution_code IS '医療機関';
COMMENT ON COLUMN medical_institution_contact_history.contact_name IS '氏名';
COMMENT ON COLUMN medical_institution_contact_history.department_name IS '部署名';
COMMENT ON COLUMN medical_institution_contact_history.email IS 'メールアドレス';
COMMENT ON COLUMN medical_institution_contact_history.invoice_recipient IS '請求書受取';
COMMENT ON COLUMN medical_institution_contact_history.contact_status IS '担当状態';
COMMENT ON COLUMN medical_institution_contact_history.created_at IS '作成日時';
COMMENT ON COLUMN medical_institution_contact_history.created_by IS '作成者';
COMMENT ON COLUMN medical_institution_contact_history.created_program IS '作成プログラム';
COMMENT ON COLUMN medical_institution_contact_history.updated_at IS '更新日時';
COMMENT ON COLUMN medical_institution_contact_history.updated_by IS '更新者';
COMMENT ON COLUMN medical_institution_contact_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN medical_institution_contact_history.version IS '版';
CREATE INDEX medical_institution_contact_history_key ON medical_institution_contact_history (contact_no);

-- EN-004 利用者
CREATE TABLE app_user (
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
  CONSTRAINT app_user_pk PRIMARY KEY (user_id),
  CONSTRAINT app_user_user_type_ck CHECK (user_type IN ('社員', '医療機関担当者', 'バッチ')),
  CONSTRAINT app_user_employee_no_uq UNIQUE (employee_no),
  CONSTRAINT app_user_employee_no_fk FOREIGN KEY (employee_no) REFERENCES employee (employee_no),
  CONSTRAINT app_user_contact_no_uq UNIQUE (contact_no),
  CONSTRAINT app_user_contact_no_fk FOREIGN KEY (contact_no) REFERENCES medical_institution_contact (contact_no),
  CONSTRAINT app_user_login_id_uq UNIQUE (login_id),
  CONSTRAINT app_user_idp_subject_uq UNIQUE (idp_subject),
  CONSTRAINT app_user_user_status_ck CHECK (user_status IN ('利用中', '停止'))
);
COMMENT ON TABLE app_user IS '利用者';
COMMENT ON COLUMN app_user.user_id IS '利用者 ID';
COMMENT ON COLUMN app_user.user_type IS '利用者区分';
COMMENT ON COLUMN app_user.employee_no IS '社員番号';
COMMENT ON COLUMN app_user.contact_no IS '医療機関担当者番号';
COMMENT ON COLUMN app_user.login_id IS 'ログイン ID';
COMMENT ON COLUMN app_user.idp_subject IS '認証連携 ID';
COMMENT ON COLUMN app_user.mfa_required IS '多要素認証要否';
COMMENT ON COLUMN app_user.user_status IS '利用状態';
COMMENT ON COLUMN app_user.suspended_on IS '停止日';
COMMENT ON COLUMN app_user.last_login_at IS '最終ログイン日時';
COMMENT ON COLUMN app_user.created_at IS '作成日時';
COMMENT ON COLUMN app_user.created_by IS '作成者';
COMMENT ON COLUMN app_user.created_program IS '作成プログラム';
COMMENT ON COLUMN app_user.updated_at IS '更新日時';
COMMENT ON COLUMN app_user.updated_by IS '更新者';
COMMENT ON COLUMN app_user.updated_program IS '更新プログラム';
COMMENT ON COLUMN app_user.version IS '版';

-- EN-004 利用者履歴（履歴テーブル）
CREATE TABLE app_user_history (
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
  CONSTRAINT app_user_history_pk PRIMARY KEY (history_no),
  CONSTRAINT app_user_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT app_user_history_user_type_ck CHECK (user_type IN ('社員', '医療機関担当者', 'バッチ')),
  CONSTRAINT app_user_history_user_status_ck CHECK (user_status IN ('利用中', '停止'))
);
COMMENT ON TABLE app_user_history IS '利用者履歴';
COMMENT ON COLUMN app_user_history.history_no IS '履歴番号';
COMMENT ON COLUMN app_user_history.operation IS '操作';
COMMENT ON COLUMN app_user_history.user_id IS '利用者 ID';
COMMENT ON COLUMN app_user_history.user_type IS '利用者区分';
COMMENT ON COLUMN app_user_history.employee_no IS '社員番号';
COMMENT ON COLUMN app_user_history.contact_no IS '医療機関担当者番号';
COMMENT ON COLUMN app_user_history.login_id IS 'ログイン ID';
COMMENT ON COLUMN app_user_history.idp_subject IS '認証連携 ID';
COMMENT ON COLUMN app_user_history.mfa_required IS '多要素認証要否';
COMMENT ON COLUMN app_user_history.user_status IS '利用状態';
COMMENT ON COLUMN app_user_history.suspended_on IS '停止日';
COMMENT ON COLUMN app_user_history.last_login_at IS '最終ログイン日時';
COMMENT ON COLUMN app_user_history.created_at IS '作成日時';
COMMENT ON COLUMN app_user_history.created_by IS '作成者';
COMMENT ON COLUMN app_user_history.created_program IS '作成プログラム';
COMMENT ON COLUMN app_user_history.updated_at IS '更新日時';
COMMENT ON COLUMN app_user_history.updated_by IS '更新者';
COMMENT ON COLUMN app_user_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN app_user_history.version IS '版';
CREATE INDEX app_user_history_key ON app_user_history (user_id);

-- EN-005 役割
CREATE TABLE role (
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
  CONSTRAINT role_pk PRIMARY KEY (role_code),
  CONSTRAINT role_user_type_ck CHECK (user_type IN ('社員', '医療機関担当者'))
);
COMMENT ON TABLE role IS '役割';
COMMENT ON COLUMN role.role_code IS '役割コード';
COMMENT ON COLUMN role.role_name IS '役割名';
COMMENT ON COLUMN role.user_type IS '利用者区分';
COMMENT ON COLUMN role.role_description IS '説明';
COMMENT ON COLUMN role.created_at IS '作成日時';
COMMENT ON COLUMN role.created_by IS '作成者';
COMMENT ON COLUMN role.created_program IS '作成プログラム';
COMMENT ON COLUMN role.updated_at IS '更新日時';
COMMENT ON COLUMN role.updated_by IS '更新者';
COMMENT ON COLUMN role.updated_program IS '更新プログラム';
COMMENT ON COLUMN role.version IS '版';

-- EN-005 役割履歴（履歴テーブル）
CREATE TABLE role_history (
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
  CONSTRAINT role_history_pk PRIMARY KEY (history_no),
  CONSTRAINT role_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT role_history_user_type_ck CHECK (user_type IN ('社員', '医療機関担当者'))
);
COMMENT ON TABLE role_history IS '役割履歴';
COMMENT ON COLUMN role_history.history_no IS '履歴番号';
COMMENT ON COLUMN role_history.operation IS '操作';
COMMENT ON COLUMN role_history.role_code IS '役割コード';
COMMENT ON COLUMN role_history.role_name IS '役割名';
COMMENT ON COLUMN role_history.user_type IS '利用者区分';
COMMENT ON COLUMN role_history.role_description IS '説明';
COMMENT ON COLUMN role_history.created_at IS '作成日時';
COMMENT ON COLUMN role_history.created_by IS '作成者';
COMMENT ON COLUMN role_history.created_program IS '作成プログラム';
COMMENT ON COLUMN role_history.updated_at IS '更新日時';
COMMENT ON COLUMN role_history.updated_by IS '更新者';
COMMENT ON COLUMN role_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN role_history.version IS '版';
CREATE INDEX role_history_key ON role_history (role_code);

-- EN-006 利用者役割
CREATE TABLE user_role (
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
  CONSTRAINT user_role_pk PRIMARY KEY (user_id, role_code),
  CONSTRAINT user_role_user_id_fk FOREIGN KEY (user_id) REFERENCES app_user (user_id),
  CONSTRAINT user_role_role_code_fk FOREIGN KEY (role_code) REFERENCES role (role_code)
);
COMMENT ON TABLE user_role IS '利用者役割';
COMMENT ON COLUMN user_role.user_id IS '利用者 ID';
COMMENT ON COLUMN user_role.role_code IS '役割コード';
COMMENT ON COLUMN user_role.granted_on IS '付与日';
COMMENT ON COLUMN user_role.created_at IS '作成日時';
COMMENT ON COLUMN user_role.created_by IS '作成者';
COMMENT ON COLUMN user_role.created_program IS '作成プログラム';
COMMENT ON COLUMN user_role.updated_at IS '更新日時';
COMMENT ON COLUMN user_role.updated_by IS '更新者';
COMMENT ON COLUMN user_role.updated_program IS '更新プログラム';
COMMENT ON COLUMN user_role.version IS '版';

-- EN-006 利用者役割履歴（履歴テーブル）
CREATE TABLE user_role_history (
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
  CONSTRAINT user_role_history_pk PRIMARY KEY (history_no),
  CONSTRAINT user_role_history_operation_ck CHECK (operation IN ('登録', '更新', '削除'))
);
COMMENT ON TABLE user_role_history IS '利用者役割履歴';
COMMENT ON COLUMN user_role_history.history_no IS '履歴番号';
COMMENT ON COLUMN user_role_history.operation IS '操作';
COMMENT ON COLUMN user_role_history.user_id IS '利用者 ID';
COMMENT ON COLUMN user_role_history.role_code IS '役割コード';
COMMENT ON COLUMN user_role_history.granted_on IS '付与日';
COMMENT ON COLUMN user_role_history.created_at IS '作成日時';
COMMENT ON COLUMN user_role_history.created_by IS '作成者';
COMMENT ON COLUMN user_role_history.created_program IS '作成プログラム';
COMMENT ON COLUMN user_role_history.updated_at IS '更新日時';
COMMENT ON COLUMN user_role_history.updated_by IS '更新者';
COMMENT ON COLUMN user_role_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN user_role_history.version IS '版';
CREATE INDEX user_role_history_key ON user_role_history (user_id, role_code);

-- EN-007 操作記録
CREATE SEQUENCE operation_log_log_no_seq;
COMMENT ON SEQUENCE operation_log_log_no_seq IS '操作記録番号';
CREATE TABLE operation_log (
  log_no bigint NOT NULL DEFAULT nextval('operation_log_log_no_seq'),
  user_id varchar(36),
  login_id_input varchar(254),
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
  CONSTRAINT operation_log_pk PRIMARY KEY (log_no),
  CONSTRAINT operation_log_user_id_fk FOREIGN KEY (user_id) REFERENCES app_user (user_id),
  CONSTRAINT operation_log_operation_type_ck CHECK (operation_type IN ('登録', '変更', '取り消し', '出力', '参照', 'ログイン', 'ログアウト')),
  CONSTRAINT operation_log_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institution (institution_code),
  CONSTRAINT operation_log_result_ck CHECK (result IN ('成功', '拒否'))
);
COMMENT ON TABLE operation_log IS '操作記録';
COMMENT ON COLUMN operation_log.log_no IS '操作記録番号。シーケンス operation_log_log_no_seq から取る';
COMMENT ON COLUMN operation_log.user_id IS '利用者 ID';
COMMENT ON COLUMN operation_log.login_id_input IS '入力ログイン ID';
COMMENT ON COLUMN operation_log.operated_at IS '操作日時';
COMMENT ON COLUMN operation_log.operation_type IS '操作種別';
COMMENT ON COLUMN operation_log.function_id IS '機能 ID';
COMMENT ON COLUMN operation_log.target_table IS '対象データ';
COMMENT ON COLUMN operation_log.target_key IS '対象キー';
COMMENT ON COLUMN operation_log.institution_code IS '対象医療機関';
COMMENT ON COLUMN operation_log.result IS '結果';
COMMENT ON COLUMN operation_log.operation_detail IS '操作内容';
COMMENT ON COLUMN operation_log.client_address IS '接続元';
COMMENT ON COLUMN operation_log.created_at IS '作成日時';
COMMENT ON COLUMN operation_log.created_by IS '作成者';
COMMENT ON COLUMN operation_log.created_program IS '作成プログラム';
COMMENT ON COLUMN operation_log.updated_at IS '更新日時';
COMMENT ON COLUMN operation_log.updated_by IS '更新者';
COMMENT ON COLUMN operation_log.updated_program IS '更新プログラム';
COMMENT ON COLUMN operation_log.version IS '版';

-- EN-009 納品先
CREATE TABLE delivery_destination (
  destination_code varchar(14) NOT NULL,
  institution_code varchar(10) NOT NULL,
  destination_name varchar(100) NOT NULL,
  postal_code varchar(8),
  address varchar(200) NOT NULL,
  phone_no varchar(20),
  hospital_department_code varchar(20),
  center_code varchar(4) NOT NULL,
  destination_status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT delivery_destination_pk PRIMARY KEY (destination_code),
  CONSTRAINT delivery_destination_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institution (institution_code),
  CONSTRAINT delivery_destination_center_code_fk FOREIGN KEY (center_code) REFERENCES distribution_center (center_code),
  CONSTRAINT delivery_destination_destination_status_ck CHECK (destination_status IN ('利用中', '停止'))
);
COMMENT ON TABLE delivery_destination IS '納品先';
COMMENT ON COLUMN delivery_destination.destination_code IS '納品先コード';
COMMENT ON COLUMN delivery_destination.institution_code IS '医療機関';
COMMENT ON COLUMN delivery_destination.destination_name IS '納品先名';
COMMENT ON COLUMN delivery_destination.postal_code IS '郵便番号';
COMMENT ON COLUMN delivery_destination.address IS '住所';
COMMENT ON COLUMN delivery_destination.phone_no IS '電話番号';
COMMENT ON COLUMN delivery_destination.hospital_department_code IS '病院部署コード';
COMMENT ON COLUMN delivery_destination.center_code IS '出荷物流センター';
COMMENT ON COLUMN delivery_destination.destination_status IS '利用状態';
COMMENT ON COLUMN delivery_destination.created_at IS '作成日時';
COMMENT ON COLUMN delivery_destination.created_by IS '作成者';
COMMENT ON COLUMN delivery_destination.created_program IS '作成プログラム';
COMMENT ON COLUMN delivery_destination.updated_at IS '更新日時';
COMMENT ON COLUMN delivery_destination.updated_by IS '更新者';
COMMENT ON COLUMN delivery_destination.updated_program IS '更新プログラム';
COMMENT ON COLUMN delivery_destination.version IS '版';

-- EN-009 納品先履歴（履歴テーブル）
CREATE TABLE delivery_destination_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  destination_code varchar(14) NOT NULL,
  institution_code varchar(10) NOT NULL,
  destination_name varchar(100) NOT NULL,
  postal_code varchar(8),
  address varchar(200) NOT NULL,
  phone_no varchar(20),
  hospital_department_code varchar(20),
  center_code varchar(4) NOT NULL,
  destination_status varchar(32) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT delivery_destination_history_pk PRIMARY KEY (history_no),
  CONSTRAINT delivery_destination_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT delivery_destination_history_destination_status_ck CHECK (destination_status IN ('利用中', '停止'))
);
COMMENT ON TABLE delivery_destination_history IS '納品先履歴';
COMMENT ON COLUMN delivery_destination_history.history_no IS '履歴番号';
COMMENT ON COLUMN delivery_destination_history.operation IS '操作';
COMMENT ON COLUMN delivery_destination_history.destination_code IS '納品先コード';
COMMENT ON COLUMN delivery_destination_history.institution_code IS '医療機関';
COMMENT ON COLUMN delivery_destination_history.destination_name IS '納品先名';
COMMENT ON COLUMN delivery_destination_history.postal_code IS '郵便番号';
COMMENT ON COLUMN delivery_destination_history.address IS '住所';
COMMENT ON COLUMN delivery_destination_history.phone_no IS '電話番号';
COMMENT ON COLUMN delivery_destination_history.hospital_department_code IS '病院部署コード';
COMMENT ON COLUMN delivery_destination_history.center_code IS '出荷物流センター';
COMMENT ON COLUMN delivery_destination_history.destination_status IS '利用状態';
COMMENT ON COLUMN delivery_destination_history.created_at IS '作成日時';
COMMENT ON COLUMN delivery_destination_history.created_by IS '作成者';
COMMENT ON COLUMN delivery_destination_history.created_program IS '作成プログラム';
COMMENT ON COLUMN delivery_destination_history.updated_at IS '更新日時';
COMMENT ON COLUMN delivery_destination_history.updated_by IS '更新者';
COMMENT ON COLUMN delivery_destination_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN delivery_destination_history.version IS '版';
CREATE INDEX delivery_destination_history_key ON delivery_destination_history (destination_code);

-- EN-015 医療機器分類
CREATE TABLE device_category (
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
  CONSTRAINT device_category_pk PRIMARY KEY (class_code)
);
COMMENT ON TABLE device_category IS '医療機器分類';
COMMENT ON COLUMN device_category.class_code IS '分類コード';
COMMENT ON COLUMN device_category.class_name IS '分類名';
COMMENT ON COLUMN device_category.class_rank IS '管理段階';
COMMENT ON COLUMN device_category.license_check_required IS '販売許可確認要否';
COMMENT ON COLUMN device_category.created_at IS '作成日時';
COMMENT ON COLUMN device_category.created_by IS '作成者';
COMMENT ON COLUMN device_category.created_program IS '作成プログラム';
COMMENT ON COLUMN device_category.updated_at IS '更新日時';
COMMENT ON COLUMN device_category.updated_by IS '更新者';
COMMENT ON COLUMN device_category.updated_program IS '更新プログラム';
COMMENT ON COLUMN device_category.version IS '版';

-- EN-013 販売許可種別
CREATE TABLE license_kind (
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
  CONSTRAINT license_kind_pk PRIMARY KEY (license_type_code),
  CONSTRAINT license_kind_max_class_code_fk FOREIGN KEY (max_class_code) REFERENCES device_category (class_code)
);
COMMENT ON TABLE license_kind IS '販売許可種別';
COMMENT ON COLUMN license_kind.license_type_code IS '許可種別コード';
COMMENT ON COLUMN license_kind.license_type_name IS '許可種別名';
COMMENT ON COLUMN license_kind.max_class_code IS '上限医療機器分類';
COMMENT ON COLUMN license_kind.created_at IS '作成日時';
COMMENT ON COLUMN license_kind.created_by IS '作成者';
COMMENT ON COLUMN license_kind.created_program IS '作成プログラム';
COMMENT ON COLUMN license_kind.updated_at IS '更新日時';
COMMENT ON COLUMN license_kind.updated_by IS '更新者';
COMMENT ON COLUMN license_kind.updated_program IS '更新プログラム';
COMMENT ON COLUMN license_kind.version IS '版';

-- EN-012 販売許可
CREATE TABLE sales_license (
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
  CONSTRAINT sales_license_pk PRIMARY KEY (institution_code, license_type_code, valid_from),
  CONSTRAINT sales_license_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institution (institution_code),
  CONSTRAINT sales_license_license_type_code_fk FOREIGN KEY (license_type_code) REFERENCES license_kind (license_type_code),
  CONSTRAINT sales_license_verified_by_fk FOREIGN KEY (verified_by) REFERENCES app_user (user_id)
);
COMMENT ON TABLE sales_license IS '販売許可';
COMMENT ON COLUMN sales_license.institution_code IS '医療機関';
COMMENT ON COLUMN sales_license.license_type_code IS '許可種別';
COMMENT ON COLUMN sales_license.valid_from IS '有効開始日';
COMMENT ON COLUMN sales_license.valid_to IS '有効期限';
COMMENT ON COLUMN sales_license.license_no IS '許可番号';
COMMENT ON COLUMN sales_license.verified_on IS '確認日';
COMMENT ON COLUMN sales_license.verified_by IS '確認者';
COMMENT ON COLUMN sales_license.created_at IS '作成日時';
COMMENT ON COLUMN sales_license.created_by IS '作成者';
COMMENT ON COLUMN sales_license.created_program IS '作成プログラム';
COMMENT ON COLUMN sales_license.updated_at IS '更新日時';
COMMENT ON COLUMN sales_license.updated_by IS '更新者';
COMMENT ON COLUMN sales_license.updated_program IS '更新プログラム';
COMMENT ON COLUMN sales_license.version IS '版';

-- EN-014 与信限度
CREATE TABLE credit_limit (
  billing_code varchar(10) NOT NULL,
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
  CONSTRAINT credit_limit_pk PRIMARY KEY (billing_code),
  CONSTRAINT credit_limit_billing_code_fk FOREIGN KEY (billing_code) REFERENCES billing_party (billing_code),
  CONSTRAINT credit_limit_set_by_fk FOREIGN KEY (set_by) REFERENCES app_user (user_id)
);
COMMENT ON TABLE credit_limit IS '与信限度';
COMMENT ON COLUMN credit_limit.billing_code IS '請求先';
COMMENT ON COLUMN credit_limit.credit_limit IS '与信限度額';
COMMENT ON COLUMN credit_limit.set_on IS '設定日';
COMMENT ON COLUMN credit_limit.set_by IS '設定者';
COMMENT ON COLUMN credit_limit.created_at IS '作成日時';
COMMENT ON COLUMN credit_limit.created_by IS '作成者';
COMMENT ON COLUMN credit_limit.created_program IS '作成プログラム';
COMMENT ON COLUMN credit_limit.updated_at IS '更新日時';
COMMENT ON COLUMN credit_limit.updated_by IS '更新者';
COMMENT ON COLUMN credit_limit.updated_program IS '更新プログラム';
COMMENT ON COLUMN credit_limit.version IS '版';

-- EN-014 与信限度履歴（履歴テーブル）
CREATE TABLE credit_limit_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  billing_code varchar(10) NOT NULL,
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
  CONSTRAINT credit_limit_history_pk PRIMARY KEY (history_no),
  CONSTRAINT credit_limit_history_operation_ck CHECK (operation IN ('登録', '更新', '削除'))
);
COMMENT ON TABLE credit_limit_history IS '与信限度履歴';
COMMENT ON COLUMN credit_limit_history.history_no IS '履歴番号';
COMMENT ON COLUMN credit_limit_history.operation IS '操作';
COMMENT ON COLUMN credit_limit_history.billing_code IS '請求先';
COMMENT ON COLUMN credit_limit_history.credit_limit IS '与信限度額';
COMMENT ON COLUMN credit_limit_history.set_on IS '設定日';
COMMENT ON COLUMN credit_limit_history.set_by IS '設定者';
COMMENT ON COLUMN credit_limit_history.created_at IS '作成日時';
COMMENT ON COLUMN credit_limit_history.created_by IS '作成者';
COMMENT ON COLUMN credit_limit_history.created_program IS '作成プログラム';
COMMENT ON COLUMN credit_limit_history.updated_at IS '更新日時';
COMMENT ON COLUMN credit_limit_history.updated_by IS '更新者';
COMMENT ON COLUMN credit_limit_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN credit_limit_history.version IS '版';
CREATE INDEX credit_limit_history_key ON credit_limit_history (billing_code);

-- EN-016 短期限品了承
CREATE TABLE short_expiry_consent (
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
  CONSTRAINT short_expiry_consent_pk PRIMARY KEY (institution_code),
  CONSTRAINT short_expiry_consent_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institution (institution_code),
  CONSTRAINT short_expiry_consent_consent_status_ck CHECK (consent_status IN ('了承', '取り下げ')),
  CONSTRAINT short_expiry_consent_registered_by_fk FOREIGN KEY (registered_by) REFERENCES app_user (user_id)
);
COMMENT ON TABLE short_expiry_consent IS '短期限品了承';
COMMENT ON COLUMN short_expiry_consent.institution_code IS '医療機関';
COMMENT ON COLUMN short_expiry_consent.consent_status IS '了承状態';
COMMENT ON COLUMN short_expiry_consent.consented_on IS '了承日';
COMMENT ON COLUMN short_expiry_consent.consenter_title IS '了承者役職';
COMMENT ON COLUMN short_expiry_consent.registered_by IS '登録者';
COMMENT ON COLUMN short_expiry_consent.created_at IS '作成日時';
COMMENT ON COLUMN short_expiry_consent.created_by IS '作成者';
COMMENT ON COLUMN short_expiry_consent.created_program IS '作成プログラム';
COMMENT ON COLUMN short_expiry_consent.updated_at IS '更新日時';
COMMENT ON COLUMN short_expiry_consent.updated_by IS '更新者';
COMMENT ON COLUMN short_expiry_consent.updated_program IS '更新プログラム';
COMMENT ON COLUMN short_expiry_consent.version IS '版';

-- EN-016 短期限品了承履歴（履歴テーブル）
CREATE TABLE short_expiry_consent_history (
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
  CONSTRAINT short_expiry_consent_history_pk PRIMARY KEY (history_no),
  CONSTRAINT short_expiry_consent_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT short_expiry_consent_history_consent_status_ck CHECK (consent_status IN ('了承', '取り下げ'))
);
COMMENT ON TABLE short_expiry_consent_history IS '短期限品了承履歴';
COMMENT ON COLUMN short_expiry_consent_history.history_no IS '履歴番号';
COMMENT ON COLUMN short_expiry_consent_history.operation IS '操作';
COMMENT ON COLUMN short_expiry_consent_history.institution_code IS '医療機関';
COMMENT ON COLUMN short_expiry_consent_history.consent_status IS '了承状態';
COMMENT ON COLUMN short_expiry_consent_history.consented_on IS '了承日';
COMMENT ON COLUMN short_expiry_consent_history.consenter_title IS '了承者役職';
COMMENT ON COLUMN short_expiry_consent_history.registered_by IS '登録者';
COMMENT ON COLUMN short_expiry_consent_history.created_at IS '作成日時';
COMMENT ON COLUMN short_expiry_consent_history.created_by IS '作成者';
COMMENT ON COLUMN short_expiry_consent_history.created_program IS '作成プログラム';
COMMENT ON COLUMN short_expiry_consent_history.updated_at IS '更新日時';
COMMENT ON COLUMN short_expiry_consent_history.updated_by IS '更新者';
COMMENT ON COLUMN short_expiry_consent_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN short_expiry_consent_history.version IS '版';
CREATE INDEX short_expiry_consent_history_key ON short_expiry_consent_history (institution_code);

-- EN-017 税区分
CREATE TABLE tax_type (
  tax_code varchar(4) NOT NULL,
  valid_from date NOT NULL,
  valid_to date NOT NULL,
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
  CONSTRAINT tax_type_pk PRIMARY KEY (tax_code, valid_from)
);
COMMENT ON TABLE tax_type IS '税区分';
COMMENT ON COLUMN tax_type.tax_code IS '税区分コード';
COMMENT ON COLUMN tax_type.valid_from IS '適用開始日';
COMMENT ON COLUMN tax_type.valid_to IS '適用終了日';
COMMENT ON COLUMN tax_type.tax_name IS '税区分名';
COMMENT ON COLUMN tax_type.tax_rate IS '税率';
COMMENT ON COLUMN tax_type.accounting_tax_code IS '会計税区分コード';
COMMENT ON COLUMN tax_type.created_at IS '作成日時';
COMMENT ON COLUMN tax_type.created_by IS '作成者';
COMMENT ON COLUMN tax_type.created_program IS '作成プログラム';
COMMENT ON COLUMN tax_type.updated_at IS '更新日時';
COMMENT ON COLUMN tax_type.updated_by IS '更新者';
COMMENT ON COLUMN tax_type.updated_program IS '更新プログラム';
COMMENT ON COLUMN tax_type.version IS '版';

-- EN-018 商品
CREATE TABLE product (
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
  CONSTRAINT product_pk PRIMARY KEY (product_code),
  CONSTRAINT product_class_code_fk FOREIGN KEY (class_code) REFERENCES device_category (class_code),
  CONSTRAINT product_gtin_uq UNIQUE (gtin),
  CONSTRAINT product_sales_status_ck CHECK (sales_status IN ('販売中', '販売終了'))
);
COMMENT ON TABLE product IS '商品';
COMMENT ON COLUMN product.product_code IS '商品コード';
COMMENT ON COLUMN product.product_name IS '商品名';
COMMENT ON COLUMN product.product_name_kana IS '商品名カナ';
COMMENT ON COLUMN product.specification IS '規格';
COMMENT ON COLUMN product.maker_name IS 'メーカー名';
COMMENT ON COLUMN product.class_code IS '医療機器分類';
COMMENT ON COLUMN product.gtin IS 'GS1 バーコード番号';
COMMENT ON COLUMN product.sales_unit IS '販売単位';
COMMENT ON COLUMN product.base_unit IS '最小単位';
COMMENT ON COLUMN product.units_per_sales_unit IS '入数';
COMMENT ON COLUMN product.lot_managed IS 'ロット番号管理要否';
COMMENT ON COLUMN product.serial_managed IS 'シリアル番号管理要否';
COMMENT ON COLUMN product.expiry_managed IS '使用期限管理要否';
COMMENT ON COLUMN product.tax_code IS '税区分';
COMMENT ON COLUMN product.sales_status IS '販売状態';
COMMENT ON COLUMN product.discontinued_on IS '販売終了日';
COMMENT ON COLUMN product.created_at IS '作成日時';
COMMENT ON COLUMN product.created_by IS '作成者';
COMMENT ON COLUMN product.created_program IS '作成プログラム';
COMMENT ON COLUMN product.updated_at IS '更新日時';
COMMENT ON COLUMN product.updated_by IS '更新者';
COMMENT ON COLUMN product.updated_program IS '更新プログラム';
COMMENT ON COLUMN product.version IS '版';

-- EN-018 商品履歴（履歴テーブル）
CREATE TABLE product_history (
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
  CONSTRAINT product_history_pk PRIMARY KEY (history_no),
  CONSTRAINT product_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT product_history_sales_status_ck CHECK (sales_status IN ('販売中', '販売終了'))
);
COMMENT ON TABLE product_history IS '商品履歴';
COMMENT ON COLUMN product_history.history_no IS '履歴番号';
COMMENT ON COLUMN product_history.operation IS '操作';
COMMENT ON COLUMN product_history.product_code IS '商品コード';
COMMENT ON COLUMN product_history.product_name IS '商品名';
COMMENT ON COLUMN product_history.product_name_kana IS '商品名カナ';
COMMENT ON COLUMN product_history.specification IS '規格';
COMMENT ON COLUMN product_history.maker_name IS 'メーカー名';
COMMENT ON COLUMN product_history.class_code IS '医療機器分類';
COMMENT ON COLUMN product_history.gtin IS 'GS1 バーコード番号';
COMMENT ON COLUMN product_history.sales_unit IS '販売単位';
COMMENT ON COLUMN product_history.base_unit IS '最小単位';
COMMENT ON COLUMN product_history.units_per_sales_unit IS '入数';
COMMENT ON COLUMN product_history.lot_managed IS 'ロット番号管理要否';
COMMENT ON COLUMN product_history.serial_managed IS 'シリアル番号管理要否';
COMMENT ON COLUMN product_history.expiry_managed IS '使用期限管理要否';
COMMENT ON COLUMN product_history.tax_code IS '税区分';
COMMENT ON COLUMN product_history.sales_status IS '販売状態';
COMMENT ON COLUMN product_history.discontinued_on IS '販売終了日';
COMMENT ON COLUMN product_history.created_at IS '作成日時';
COMMENT ON COLUMN product_history.created_by IS '作成者';
COMMENT ON COLUMN product_history.created_program IS '作成プログラム';
COMMENT ON COLUMN product_history.updated_at IS '更新日時';
COMMENT ON COLUMN product_history.updated_by IS '更新者';
COMMENT ON COLUMN product_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN product_history.version IS '版';
CREATE INDEX product_history_key ON product_history (product_code);

-- EN-019 標準単価
CREATE TABLE standard_price (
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
  CONSTRAINT standard_price_pk PRIMARY KEY (product_code, valid_from),
  CONSTRAINT standard_price_product_code_fk FOREIGN KEY (product_code) REFERENCES product (product_code)
);
COMMENT ON TABLE standard_price IS '標準単価';
COMMENT ON COLUMN standard_price.product_code IS '商品';
COMMENT ON COLUMN standard_price.valid_from IS '適用開始日';
COMMENT ON COLUMN standard_price.valid_to IS '適用終了日';
COMMENT ON COLUMN standard_price.standard_price IS '標準単価';
COMMENT ON COLUMN standard_price.created_at IS '作成日時';
COMMENT ON COLUMN standard_price.created_by IS '作成者';
COMMENT ON COLUMN standard_price.created_program IS '作成プログラム';
COMMENT ON COLUMN standard_price.updated_at IS '更新日時';
COMMENT ON COLUMN standard_price.updated_by IS '更新者';
COMMENT ON COLUMN standard_price.updated_program IS '更新プログラム';
COMMENT ON COLUMN standard_price.version IS '版';

-- EN-020 契約単価
CREATE TABLE contract_price (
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
  CONSTRAINT contract_price_pk PRIMARY KEY (institution_code, product_code, valid_from),
  CONSTRAINT contract_price_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institution (institution_code),
  CONSTRAINT contract_price_product_code_fk FOREIGN KEY (product_code) REFERENCES product (product_code),
  CONSTRAINT contract_price_approval_status_ck CHECK (approval_status IN ('入力', '承認', '差し戻し')),
  CONSTRAINT contract_price_entered_by_fk FOREIGN KEY (entered_by) REFERENCES app_user (user_id),
  CONSTRAINT contract_price_approved_by_fk FOREIGN KEY (approved_by) REFERENCES app_user (user_id)
);
COMMENT ON TABLE contract_price IS '契約単価';
COMMENT ON COLUMN contract_price.institution_code IS '医療機関';
COMMENT ON COLUMN contract_price.product_code IS '商品';
COMMENT ON COLUMN contract_price.valid_from IS '適用開始日';
COMMENT ON COLUMN contract_price.valid_to IS '適用終了日';
COMMENT ON COLUMN contract_price.contract_price IS '契約単価';
COMMENT ON COLUMN contract_price.approval_status IS '承認状態';
COMMENT ON COLUMN contract_price.entered_by IS '入力者';
COMMENT ON COLUMN contract_price.approved_by IS '承認者';
COMMENT ON COLUMN contract_price.approved_at IS '承認日時';
COMMENT ON COLUMN contract_price.reject_reason IS '差し戻し理由';
COMMENT ON COLUMN contract_price.created_at IS '作成日時';
COMMENT ON COLUMN contract_price.created_by IS '作成者';
COMMENT ON COLUMN contract_price.created_program IS '作成プログラム';
COMMENT ON COLUMN contract_price.updated_at IS '更新日時';
COMMENT ON COLUMN contract_price.updated_by IS '更新者';
COMMENT ON COLUMN contract_price.updated_program IS '更新プログラム';
COMMENT ON COLUMN contract_price.version IS '版';

-- EN-021 ロット
CREATE SEQUENCE lot_lot_id_seq;
COMMENT ON SEQUENCE lot_lot_id_seq IS 'ロット ID';
CREATE TABLE lot (
  lot_id bigint NOT NULL DEFAULT nextval('lot_lot_id_seq'),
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
  CONSTRAINT lot_pk PRIMARY KEY (lot_id),
  CONSTRAINT lot_product_code_fk FOREIGN KEY (product_code) REFERENCES product (product_code),
  CONSTRAINT lot_lot_type_ck CHECK (lot_type IN ('ロット', 'ロットなし')),
  CONSTRAINT lot_stopped_by_fk FOREIGN KEY (stopped_by) REFERENCES app_user (user_id)
);
COMMENT ON TABLE lot IS 'ロット';
COMMENT ON COLUMN lot.lot_id IS 'ロット ID。シーケンス lot_lot_id_seq から取る';
COMMENT ON COLUMN lot.product_code IS '商品';
COMMENT ON COLUMN lot.lot_type IS 'ロット区分';
COMMENT ON COLUMN lot.lot_no IS 'ロット番号';
COMMENT ON COLUMN lot.expiry_date IS '使用期限';
COMMENT ON COLUMN lot.shipping_stopped IS '出荷停止';
COMMENT ON COLUMN lot.stopped_at IS '出荷停止日時';
COMMENT ON COLUMN lot.stop_reason IS '出荷停止理由';
COMMENT ON COLUMN lot.stopped_by IS '出荷停止者';
COMMENT ON COLUMN lot.wms_notified_at IS '倉庫通知日時';
COMMENT ON COLUMN lot.created_at IS '作成日時';
COMMENT ON COLUMN lot.created_by IS '作成者';
COMMENT ON COLUMN lot.created_program IS '作成プログラム';
COMMENT ON COLUMN lot.updated_at IS '更新日時';
COMMENT ON COLUMN lot.updated_by IS '更新者';
COMMENT ON COLUMN lot.updated_program IS '更新プログラム';
COMMENT ON COLUMN lot.version IS '版';

-- EN-021 ロット履歴（履歴テーブル）
CREATE TABLE lot_history (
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
  CONSTRAINT lot_history_pk PRIMARY KEY (history_no),
  CONSTRAINT lot_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT lot_history_lot_type_ck CHECK (lot_type IN ('ロット', 'ロットなし'))
);
COMMENT ON TABLE lot_history IS 'ロット履歴';
COMMENT ON COLUMN lot_history.history_no IS '履歴番号';
COMMENT ON COLUMN lot_history.operation IS '操作';
COMMENT ON COLUMN lot_history.lot_id IS 'ロット ID';
COMMENT ON COLUMN lot_history.product_code IS '商品';
COMMENT ON COLUMN lot_history.lot_type IS 'ロット区分';
COMMENT ON COLUMN lot_history.lot_no IS 'ロット番号';
COMMENT ON COLUMN lot_history.expiry_date IS '使用期限';
COMMENT ON COLUMN lot_history.shipping_stopped IS '出荷停止';
COMMENT ON COLUMN lot_history.stopped_at IS '出荷停止日時';
COMMENT ON COLUMN lot_history.stop_reason IS '出荷停止理由';
COMMENT ON COLUMN lot_history.stopped_by IS '出荷停止者';
COMMENT ON COLUMN lot_history.wms_notified_at IS '倉庫通知日時';
COMMENT ON COLUMN lot_history.created_at IS '作成日時';
COMMENT ON COLUMN lot_history.created_by IS '作成者';
COMMENT ON COLUMN lot_history.created_program IS '作成プログラム';
COMMENT ON COLUMN lot_history.updated_at IS '更新日時';
COMMENT ON COLUMN lot_history.updated_by IS '更新者';
COMMENT ON COLUMN lot_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN lot_history.version IS '版';
CREATE INDEX lot_history_key ON lot_history (lot_id);

-- EN-047 連携記録
CREATE SEQUENCE interface_log_interface_log_id_seq;
COMMENT ON SEQUENCE interface_log_interface_log_id_seq IS '連携記録番号';
CREATE TABLE interface_log (
  interface_log_id bigint NOT NULL DEFAULT nextval('interface_log_interface_log_id_seq'),
  channel varchar(32) NOT NULL,
  direction varchar(32) NOT NULL,
  file_name varchar(200) NOT NULL,
  content_hash varchar(64) NOT NULL,
  record_count integer,
  process_status varchar(32) NOT NULL,
  result_detail text,
  processed_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT interface_log_pk PRIMARY KEY (interface_log_id),
  CONSTRAINT interface_log_channel_ck CHECK (channel IN ('EDI注文', '出荷指示', '出荷実績', '在庫', '入金明細', '売上仕訳', 'EDI結果', '出荷停止', '請求書発行')),
  CONSTRAINT interface_log_direction_ck CHECK (direction IN ('送り', '受け取り')),
  CONSTRAINT interface_log_content_hash_uq UNIQUE (content_hash),
  CONSTRAINT interface_log_process_status_ck CHECK (process_status IN ('受信確定', '処理中', '済', 'エラー'))
);
COMMENT ON TABLE interface_log IS '連携記録';
COMMENT ON COLUMN interface_log.interface_log_id IS '連携記録番号。シーケンス interface_log_interface_log_id_seq から取る';
COMMENT ON COLUMN interface_log.channel IS '連携';
COMMENT ON COLUMN interface_log.direction IS '向き';
COMMENT ON COLUMN interface_log.file_name IS 'ファイル名';
COMMENT ON COLUMN interface_log.content_hash IS '内容ハッシュ';
COMMENT ON COLUMN interface_log.record_count IS '件数';
COMMENT ON COLUMN interface_log.process_status IS '処理状態';
COMMENT ON COLUMN interface_log.result_detail IS '結果';
COMMENT ON COLUMN interface_log.processed_at IS '処理した時刻';
COMMENT ON COLUMN interface_log.created_at IS '作成日時';
COMMENT ON COLUMN interface_log.created_by IS '作成者';
COMMENT ON COLUMN interface_log.created_program IS '作成プログラム';
COMMENT ON COLUMN interface_log.updated_at IS '更新日時';
COMMENT ON COLUMN interface_log.updated_by IS '更新者';
COMMENT ON COLUMN interface_log.updated_program IS '更新プログラム';
COMMENT ON COLUMN interface_log.version IS '版';

-- EN-022 注文ヘッダ
CREATE SEQUENCE order_request_header_request_no_seq;
COMMENT ON SEQUENCE order_request_header_request_no_seq IS '注文番号（E + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 E00000000001。列は 20 桁で、12 桁を使う）。年を含まず、年で 1 に戻さない。欠番が出てよい（病院の相手伝票番号とは別の、こちらが振る番号））';
CREATE TABLE order_request_header (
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
  CONSTRAINT order_request_header_pk PRIMARY KEY (request_no),
  CONSTRAINT order_request_header_interface_log_id_fk FOREIGN KEY (interface_log_id) REFERENCES interface_log (interface_log_id),
  CONSTRAINT order_request_header_reply_status_ck CHECK (reply_status IN ('未返信', '確認中返信済', '返信済')),
  CONSTRAINT order_request_header_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institution (institution_code),
  CONSTRAINT order_request_header_import_status_ck CHECK (import_status IN ('受付', '取込済', '取込エラー', '修正済', '取り消し'))
);
COMMENT ON TABLE order_request_header IS '注文ヘッダ';
COMMENT ON COLUMN order_request_header.request_no IS '注文番号。シーケンス order_request_header_request_no_seq から取る（E + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 E00000000001。列は 20 桁で、12 桁を使う）。年を含まず、年で 1 に戻さない。欠番が出てよい（病院の相手伝票番号とは別の、こちらが振る番号））';
COMMENT ON COLUMN order_request_header.received_at IS '受信日時';
COMMENT ON COLUMN order_request_header.file_name IS '受信ファイル名';
COMMENT ON COLUMN order_request_header.interface_log_id IS '受信連携記録';
COMMENT ON COLUMN order_request_header.reply_status IS '結果返信状態';
COMMENT ON COLUMN order_request_header.replied_at IS '結果返信日時';
COMMENT ON COLUMN order_request_header.partner_slip_no IS '相手伝票番号';
COMMENT ON COLUMN order_request_header.received_institution_code IS '受信医療機関コード';
COMMENT ON COLUMN order_request_header.institution_code IS '医療機関';
COMMENT ON COLUMN order_request_header.import_status IS '取込状態';
COMMENT ON COLUMN order_request_header.error_reason IS '取込エラー理由';
COMMENT ON COLUMN order_request_header.created_at IS '作成日時';
COMMENT ON COLUMN order_request_header.created_by IS '作成者';
COMMENT ON COLUMN order_request_header.created_program IS '作成プログラム';
COMMENT ON COLUMN order_request_header.updated_at IS '更新日時';
COMMENT ON COLUMN order_request_header.updated_by IS '更新者';
COMMENT ON COLUMN order_request_header.updated_program IS '更新プログラム';
COMMENT ON COLUMN order_request_header.version IS '版';

-- EN-022 注文ヘッダ履歴（履歴テーブル）
CREATE TABLE order_request_header_history (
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
  CONSTRAINT order_request_header_history_pk PRIMARY KEY (history_no),
  CONSTRAINT order_request_header_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT order_request_header_history_reply_status_ck CHECK (reply_status IN ('未返信', '確認中返信済', '返信済')),
  CONSTRAINT order_request_header_history_import_status_ck CHECK (import_status IN ('受付', '取込済', '取込エラー', '修正済', '取り消し'))
);
COMMENT ON TABLE order_request_header_history IS '注文ヘッダ履歴';
COMMENT ON COLUMN order_request_header_history.history_no IS '履歴番号';
COMMENT ON COLUMN order_request_header_history.operation IS '操作';
COMMENT ON COLUMN order_request_header_history.request_no IS '注文番号';
COMMENT ON COLUMN order_request_header_history.received_at IS '受信日時';
COMMENT ON COLUMN order_request_header_history.file_name IS '受信ファイル名';
COMMENT ON COLUMN order_request_header_history.interface_log_id IS '受信連携記録';
COMMENT ON COLUMN order_request_header_history.reply_status IS '結果返信状態';
COMMENT ON COLUMN order_request_header_history.replied_at IS '結果返信日時';
COMMENT ON COLUMN order_request_header_history.partner_slip_no IS '相手伝票番号';
COMMENT ON COLUMN order_request_header_history.received_institution_code IS '受信医療機関コード';
COMMENT ON COLUMN order_request_header_history.institution_code IS '医療機関';
COMMENT ON COLUMN order_request_header_history.import_status IS '取込状態';
COMMENT ON COLUMN order_request_header_history.error_reason IS '取込エラー理由';
COMMENT ON COLUMN order_request_header_history.created_at IS '作成日時';
COMMENT ON COLUMN order_request_header_history.created_by IS '作成者';
COMMENT ON COLUMN order_request_header_history.created_program IS '作成プログラム';
COMMENT ON COLUMN order_request_header_history.updated_at IS '更新日時';
COMMENT ON COLUMN order_request_header_history.updated_by IS '更新者';
COMMENT ON COLUMN order_request_header_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN order_request_header_history.version IS '版';
CREATE INDEX order_request_header_history_key ON order_request_header_history (request_no);

-- EN-023 注文明細
CREATE SEQUENCE order_request_detail_request_line_id_seq;
COMMENT ON SEQUENCE order_request_detail_request_line_id_seq IS '注文明細 ID';
CREATE TABLE order_request_detail (
  request_no varchar(20) NOT NULL,
  line_no integer NOT NULL,
  request_line_id bigint NOT NULL DEFAULT nextval('order_request_detail_request_line_id_seq'),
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
  CONSTRAINT order_request_detail_pk PRIMARY KEY (request_no, line_no),
  CONSTRAINT order_request_detail_request_no_fk FOREIGN KEY (request_no) REFERENCES order_request_header (request_no),
  CONSTRAINT order_request_detail_request_line_id_uq UNIQUE (request_line_id),
  CONSTRAINT order_request_detail_product_code_fk FOREIGN KEY (product_code) REFERENCES product (product_code),
  CONSTRAINT order_request_detail_destination_code_fk FOREIGN KEY (destination_code) REFERENCES delivery_destination (destination_code)
);
COMMENT ON TABLE order_request_detail IS '注文明細';
COMMENT ON COLUMN order_request_detail.request_no IS '注文番号';
COMMENT ON COLUMN order_request_detail.line_no IS '明細番号';
COMMENT ON COLUMN order_request_detail.request_line_id IS '注文明細 ID。シーケンス order_request_detail_request_line_id_seq から取る';
COMMENT ON COLUMN order_request_detail.received_product_code IS '受信商品コード';
COMMENT ON COLUMN order_request_detail.product_code IS '商品';
COMMENT ON COLUMN order_request_detail.received_destination_code IS '受信納品先コード';
COMMENT ON COLUMN order_request_detail.destination_code IS '納品先';
COMMENT ON COLUMN order_request_detail.quantity IS '数量';
COMMENT ON COLUMN order_request_detail.requested_date IS '希望納品日';
COMMENT ON COLUMN order_request_detail.error_reason IS '取込エラー理由';
COMMENT ON COLUMN order_request_detail.created_at IS '作成日時';
COMMENT ON COLUMN order_request_detail.created_by IS '作成者';
COMMENT ON COLUMN order_request_detail.created_program IS '作成プログラム';
COMMENT ON COLUMN order_request_detail.updated_at IS '更新日時';
COMMENT ON COLUMN order_request_detail.updated_by IS '更新者';
COMMENT ON COLUMN order_request_detail.updated_program IS '更新プログラム';
COMMENT ON COLUMN order_request_detail.version IS '版';

-- EN-023 注文明細履歴（履歴テーブル）
CREATE TABLE order_request_detail_history (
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
  CONSTRAINT order_request_detail_history_pk PRIMARY KEY (history_no),
  CONSTRAINT order_request_detail_history_operation_ck CHECK (operation IN ('登録', '更新', '削除'))
);
COMMENT ON TABLE order_request_detail_history IS '注文明細履歴';
COMMENT ON COLUMN order_request_detail_history.history_no IS '履歴番号';
COMMENT ON COLUMN order_request_detail_history.operation IS '操作';
COMMENT ON COLUMN order_request_detail_history.request_no IS '注文番号';
COMMENT ON COLUMN order_request_detail_history.line_no IS '明細番号';
COMMENT ON COLUMN order_request_detail_history.request_line_id IS '注文明細 ID';
COMMENT ON COLUMN order_request_detail_history.received_product_code IS '受信商品コード';
COMMENT ON COLUMN order_request_detail_history.product_code IS '商品';
COMMENT ON COLUMN order_request_detail_history.received_destination_code IS '受信納品先コード';
COMMENT ON COLUMN order_request_detail_history.destination_code IS '納品先';
COMMENT ON COLUMN order_request_detail_history.quantity IS '数量';
COMMENT ON COLUMN order_request_detail_history.requested_date IS '希望納品日';
COMMENT ON COLUMN order_request_detail_history.error_reason IS '取込エラー理由';
COMMENT ON COLUMN order_request_detail_history.created_at IS '作成日時';
COMMENT ON COLUMN order_request_detail_history.created_by IS '作成者';
COMMENT ON COLUMN order_request_detail_history.created_program IS '作成プログラム';
COMMENT ON COLUMN order_request_detail_history.updated_at IS '更新日時';
COMMENT ON COLUMN order_request_detail_history.updated_by IS '更新者';
COMMENT ON COLUMN order_request_detail_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN order_request_detail_history.version IS '版';
CREATE INDEX order_request_detail_history_key ON order_request_detail_history (request_no, line_no);

-- EN-024 受注ヘッダ
CREATE SEQUENCE order_header_order_no_seq;
COMMENT ON SEQUENCE order_header_order_no_seq IS '受注番号（J + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 J00000000001）。年を含まず、年で 1 に戻さない。取り消し・戻しで欠番が出てよい。移した過去の受注番号の形（MR-07 の移行の印）は INQ-123 の回答で見直す）';
CREATE TABLE order_header (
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
  CONSTRAINT order_header_pk PRIMARY KEY (order_no),
  CONSTRAINT order_header_channel_ck CHECK (channel IN ('電話', 'FAX', 'メール', 'Web', 'EDI')),
  CONSTRAINT order_header_order_type_ck CHECK (order_type IN ('通常', '預託補充')),
  CONSTRAINT order_header_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institution (institution_code),
  CONSTRAINT order_header_destination_code_fk FOREIGN KEY (destination_code) REFERENCES delivery_destination (destination_code),
  CONSTRAINT order_header_request_no_fk FOREIGN KEY (request_no) REFERENCES order_request_header (request_no),
  CONSTRAINT order_header_received_by_fk FOREIGN KEY (received_by) REFERENCES app_user (user_id),
  CONSTRAINT order_header_credit_result_ck CHECK (credit_result IN ('未判定', '限度内', '超過')),
  CONSTRAINT order_header_credit_approved_by_fk FOREIGN KEY (credit_approved_by) REFERENCES app_user (user_id)
);
COMMENT ON TABLE order_header IS '受注ヘッダ';
COMMENT ON COLUMN order_header.order_no IS '受注番号。シーケンス order_header_order_no_seq から取る（J + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 J00000000001）。年を含まず、年で 1 に戻さない。取り消し・戻しで欠番が出てよい。移した過去の受注番号の形（MR-07 の移行の印）は INQ-123 の回答で見直す）';
COMMENT ON COLUMN order_header.order_date IS '受注日';
COMMENT ON COLUMN order_header.received_at IS '受付日時';
COMMENT ON COLUMN order_header.channel IS '受け方';
COMMENT ON COLUMN order_header.order_type IS '受注区分';
COMMENT ON COLUMN order_header.institution_code IS '医療機関';
COMMENT ON COLUMN order_header.destination_code IS '納品先';
COMMENT ON COLUMN order_header.requested_date IS '希望納品日';
COMMENT ON COLUMN order_header.is_urgent IS '緊急受注';
COMMENT ON COLUMN order_header.same_day_shipping IS '当日出荷対象';
COMMENT ON COLUMN order_header.request_no IS '注文';
COMMENT ON COLUMN order_header.received_by IS '受付者';
COMMENT ON COLUMN order_header.total_amount IS '税抜合計金額';
COMMENT ON COLUMN order_header.credit_result IS '与信判定';
COMMENT ON COLUMN order_header.credit_approved_by IS '与信承認者';
COMMENT ON COLUMN order_header.credit_approved_at IS '与信承認日時';
COMMENT ON COLUMN order_header.remarks IS '備考';
COMMENT ON COLUMN order_header.created_at IS '作成日時';
COMMENT ON COLUMN order_header.created_by IS '作成者';
COMMENT ON COLUMN order_header.created_program IS '作成プログラム';
COMMENT ON COLUMN order_header.updated_at IS '更新日時';
COMMENT ON COLUMN order_header.updated_by IS '更新者';
COMMENT ON COLUMN order_header.updated_program IS '更新プログラム';
COMMENT ON COLUMN order_header.version IS '版';

-- EN-024 受注ヘッダ履歴（履歴テーブル）
CREATE TABLE order_header_history (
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
  CONSTRAINT order_header_history_pk PRIMARY KEY (history_no),
  CONSTRAINT order_header_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT order_header_history_channel_ck CHECK (channel IN ('電話', 'FAX', 'メール', 'Web', 'EDI')),
  CONSTRAINT order_header_history_order_type_ck CHECK (order_type IN ('通常', '預託補充')),
  CONSTRAINT order_header_history_credit_result_ck CHECK (credit_result IN ('未判定', '限度内', '超過'))
);
COMMENT ON TABLE order_header_history IS '受注ヘッダ履歴';
COMMENT ON COLUMN order_header_history.history_no IS '履歴番号';
COMMENT ON COLUMN order_header_history.operation IS '操作';
COMMENT ON COLUMN order_header_history.order_no IS '受注番号';
COMMENT ON COLUMN order_header_history.order_date IS '受注日';
COMMENT ON COLUMN order_header_history.received_at IS '受付日時';
COMMENT ON COLUMN order_header_history.channel IS '受け方';
COMMENT ON COLUMN order_header_history.order_type IS '受注区分';
COMMENT ON COLUMN order_header_history.institution_code IS '医療機関';
COMMENT ON COLUMN order_header_history.destination_code IS '納品先';
COMMENT ON COLUMN order_header_history.requested_date IS '希望納品日';
COMMENT ON COLUMN order_header_history.is_urgent IS '緊急受注';
COMMENT ON COLUMN order_header_history.same_day_shipping IS '当日出荷対象';
COMMENT ON COLUMN order_header_history.request_no IS '注文';
COMMENT ON COLUMN order_header_history.received_by IS '受付者';
COMMENT ON COLUMN order_header_history.total_amount IS '税抜合計金額';
COMMENT ON COLUMN order_header_history.credit_result IS '与信判定';
COMMENT ON COLUMN order_header_history.credit_approved_by IS '与信承認者';
COMMENT ON COLUMN order_header_history.credit_approved_at IS '与信承認日時';
COMMENT ON COLUMN order_header_history.remarks IS '備考';
COMMENT ON COLUMN order_header_history.created_at IS '作成日時';
COMMENT ON COLUMN order_header_history.created_by IS '作成者';
COMMENT ON COLUMN order_header_history.created_program IS '作成プログラム';
COMMENT ON COLUMN order_header_history.updated_at IS '更新日時';
COMMENT ON COLUMN order_header_history.updated_by IS '更新者';
COMMENT ON COLUMN order_header_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN order_header_history.version IS '版';
CREATE INDEX order_header_history_key ON order_header_history (order_no);

-- EN-025 受注明細
CREATE SEQUENCE order_detail_order_line_id_seq;
COMMENT ON SEQUENCE order_detail_order_line_id_seq IS '受注明細 ID';
CREATE TABLE order_detail (
  order_no varchar(12) NOT NULL,
  line_no integer NOT NULL,
  order_line_id bigint NOT NULL DEFAULT nextval('order_detail_order_line_id_seq'),
  product_code varchar(20) NOT NULL,
  quantity integer NOT NULL,
  unit_price numeric(12,2),
  price_type varchar(32),
  amount numeric(12,0),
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
  CONSTRAINT order_detail_pk PRIMARY KEY (order_no, line_no),
  CONSTRAINT order_detail_order_no_fk FOREIGN KEY (order_no) REFERENCES order_header (order_no),
  CONSTRAINT order_detail_order_line_id_uq UNIQUE (order_line_id),
  CONSTRAINT order_detail_product_code_fk FOREIGN KEY (product_code) REFERENCES product (product_code),
  CONSTRAINT order_detail_price_type_ck CHECK (price_type IN ('契約単価', '標準単価')),
  CONSTRAINT order_detail_request_line_id_uq UNIQUE (request_line_id),
  CONSTRAINT order_detail_request_line_id_fk FOREIGN KEY (request_line_id) REFERENCES order_request_detail (request_line_id),
  CONSTRAINT order_detail_status_ck CHECK (status IN ('登録', '保留', '確定', '出荷指示済', '一部出荷', '出荷確定', '請求確定', '返品確定', '取り消し', '打ち切り')),
  CONSTRAINT order_detail_hold_reason_ck CHECK (hold_reason IN ('与信超過', 'マスタ未登録', '単価なし', '販売許可再確認')),
  CONSTRAINT order_detail_cutoff_by_fk FOREIGN KEY (cutoff_by) REFERENCES app_user (user_id)
);
COMMENT ON TABLE order_detail IS '受注明細';
COMMENT ON COLUMN order_detail.order_no IS '受注番号';
COMMENT ON COLUMN order_detail.line_no IS '明細番号';
COMMENT ON COLUMN order_detail.order_line_id IS '受注明細 ID。シーケンス order_detail_order_line_id_seq から取る';
COMMENT ON COLUMN order_detail.product_code IS '商品';
COMMENT ON COLUMN order_detail.quantity IS '数量';
COMMENT ON COLUMN order_detail.unit_price IS '単価';
COMMENT ON COLUMN order_detail.price_type IS '単価種別';
COMMENT ON COLUMN order_detail.amount IS '金額';
COMMENT ON COLUMN order_detail.shipped_quantity IS '出荷済数量';
COMMENT ON COLUMN order_detail.returned_quantity IS '返品数量';
COMMENT ON COLUMN order_detail.request_line_id IS '注文明細';
COMMENT ON COLUMN order_detail.confirmed_at IS '確定日時';
COMMENT ON COLUMN order_detail.status IS '状態';
COMMENT ON COLUMN order_detail.hold_reason IS '保留理由';
COMMENT ON COLUMN order_detail.cancel_reason IS '取消理由';
COMMENT ON COLUMN order_detail.cutoff_quantity IS '打ち切り数量';
COMMENT ON COLUMN order_detail.cutoff_reason IS '打ち切り理由';
COMMENT ON COLUMN order_detail.cutoff_at IS '打ち切り日時';
COMMENT ON COLUMN order_detail.cutoff_by IS '打ち切り者';
COMMENT ON COLUMN order_detail.created_at IS '作成日時';
COMMENT ON COLUMN order_detail.created_by IS '作成者';
COMMENT ON COLUMN order_detail.created_program IS '作成プログラム';
COMMENT ON COLUMN order_detail.updated_at IS '更新日時';
COMMENT ON COLUMN order_detail.updated_by IS '更新者';
COMMENT ON COLUMN order_detail.updated_program IS '更新プログラム';
COMMENT ON COLUMN order_detail.version IS '版';

-- EN-025 受注明細履歴（履歴テーブル）
CREATE TABLE order_detail_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  order_no varchar(12) NOT NULL,
  line_no integer NOT NULL,
  order_line_id bigint NOT NULL,
  product_code varchar(20) NOT NULL,
  quantity integer NOT NULL,
  unit_price numeric(12,2),
  price_type varchar(32),
  amount numeric(12,0),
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
  CONSTRAINT order_detail_history_pk PRIMARY KEY (history_no),
  CONSTRAINT order_detail_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT order_detail_history_price_type_ck CHECK (price_type IN ('契約単価', '標準単価')),
  CONSTRAINT order_detail_history_status_ck CHECK (status IN ('登録', '保留', '確定', '出荷指示済', '一部出荷', '出荷確定', '請求確定', '返品確定', '取り消し', '打ち切り')),
  CONSTRAINT order_detail_history_hold_reason_ck CHECK (hold_reason IN ('与信超過', 'マスタ未登録', '単価なし', '販売許可再確認'))
);
COMMENT ON TABLE order_detail_history IS '受注明細履歴';
COMMENT ON COLUMN order_detail_history.history_no IS '履歴番号';
COMMENT ON COLUMN order_detail_history.operation IS '操作';
COMMENT ON COLUMN order_detail_history.order_no IS '受注番号';
COMMENT ON COLUMN order_detail_history.line_no IS '明細番号';
COMMENT ON COLUMN order_detail_history.order_line_id IS '受注明細 ID';
COMMENT ON COLUMN order_detail_history.product_code IS '商品';
COMMENT ON COLUMN order_detail_history.quantity IS '数量';
COMMENT ON COLUMN order_detail_history.unit_price IS '単価';
COMMENT ON COLUMN order_detail_history.price_type IS '単価種別';
COMMENT ON COLUMN order_detail_history.amount IS '金額';
COMMENT ON COLUMN order_detail_history.shipped_quantity IS '出荷済数量';
COMMENT ON COLUMN order_detail_history.returned_quantity IS '返品数量';
COMMENT ON COLUMN order_detail_history.request_line_id IS '注文明細';
COMMENT ON COLUMN order_detail_history.confirmed_at IS '確定日時';
COMMENT ON COLUMN order_detail_history.status IS '状態';
COMMENT ON COLUMN order_detail_history.hold_reason IS '保留理由';
COMMENT ON COLUMN order_detail_history.cancel_reason IS '取消理由';
COMMENT ON COLUMN order_detail_history.cutoff_quantity IS '打ち切り数量';
COMMENT ON COLUMN order_detail_history.cutoff_reason IS '打ち切り理由';
COMMENT ON COLUMN order_detail_history.cutoff_at IS '打ち切り日時';
COMMENT ON COLUMN order_detail_history.cutoff_by IS '打ち切り者';
COMMENT ON COLUMN order_detail_history.created_at IS '作成日時';
COMMENT ON COLUMN order_detail_history.created_by IS '作成者';
COMMENT ON COLUMN order_detail_history.created_program IS '作成プログラム';
COMMENT ON COLUMN order_detail_history.updated_at IS '更新日時';
COMMENT ON COLUMN order_detail_history.updated_by IS '更新者';
COMMENT ON COLUMN order_detail_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN order_detail_history.version IS '版';
CREATE INDEX order_detail_history_key ON order_detail_history (order_no, line_no);

-- EN-026 出荷指示ヘッダ
CREATE SEQUENCE shipping_instruction_header_instruction_no_seq;
COMMENT ON SEQUENCE shipping_instruction_header_instruction_no_seq IS '出荷指示番号（S + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 S00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
CREATE TABLE shipping_instruction_header (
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
  CONSTRAINT shipping_instruction_header_pk PRIMARY KEY (instruction_no),
  CONSTRAINT shipping_instruction_header_order_no_fk FOREIGN KEY (order_no) REFERENCES order_header (order_no),
  CONSTRAINT shipping_instruction_header_center_code_fk FOREIGN KEY (center_code) REFERENCES distribution_center (center_code),
  CONSTRAINT shipping_instruction_header_send_status_ck CHECK (send_status IN ('未送信', '送信済', '送信エラー', '送信中止')),
  CONSTRAINT shipping_instruction_header_send_stopped_by_fk FOREIGN KEY (send_stopped_by) REFERENCES app_user (user_id)
);
COMMENT ON TABLE shipping_instruction_header IS '出荷指示ヘッダ';
COMMENT ON COLUMN shipping_instruction_header.instruction_no IS '出荷指示番号。シーケンス shipping_instruction_header_instruction_no_seq から取る（S + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 S00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
COMMENT ON COLUMN shipping_instruction_header.order_no IS '受注';
COMMENT ON COLUMN shipping_instruction_header.center_code IS '物流センター';
COMMENT ON COLUMN shipping_instruction_header.short_expiry_allowed IS '短期限品出荷可否';
COMMENT ON COLUMN shipping_instruction_header.send_status IS '送信状態';
COMMENT ON COLUMN shipping_instruction_header.send_attempts IS '送信回数';
COMMENT ON COLUMN shipping_instruction_header.sent_at IS '送信日時';
COMMENT ON COLUMN shipping_instruction_header.sent_file_name IS '送信ファイル名';
COMMENT ON COLUMN shipping_instruction_header.send_stop_reason IS '送信中止理由';
COMMENT ON COLUMN shipping_instruction_header.send_stopped_at IS '送信中止日時';
COMMENT ON COLUMN shipping_instruction_header.send_stopped_by IS '送信中止者';
COMMENT ON COLUMN shipping_instruction_header.created_at IS '作成日時';
COMMENT ON COLUMN shipping_instruction_header.created_by IS '作成者';
COMMENT ON COLUMN shipping_instruction_header.created_program IS '作成プログラム';
COMMENT ON COLUMN shipping_instruction_header.updated_at IS '更新日時';
COMMENT ON COLUMN shipping_instruction_header.updated_by IS '更新者';
COMMENT ON COLUMN shipping_instruction_header.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipping_instruction_header.version IS '版';

-- EN-026 出荷指示ヘッダ履歴（履歴テーブル）
CREATE TABLE shipping_instruction_header_history (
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
  CONSTRAINT shipping_instruction_header_history_pk PRIMARY KEY (history_no),
  CONSTRAINT shipping_instruction_header_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT shipping_instruction_header_history_send_status_ck CHECK (send_status IN ('未送信', '送信済', '送信エラー', '送信中止'))
);
COMMENT ON TABLE shipping_instruction_header_history IS '出荷指示ヘッダ履歴';
COMMENT ON COLUMN shipping_instruction_header_history.history_no IS '履歴番号';
COMMENT ON COLUMN shipping_instruction_header_history.operation IS '操作';
COMMENT ON COLUMN shipping_instruction_header_history.instruction_no IS '出荷指示番号';
COMMENT ON COLUMN shipping_instruction_header_history.order_no IS '受注';
COMMENT ON COLUMN shipping_instruction_header_history.center_code IS '物流センター';
COMMENT ON COLUMN shipping_instruction_header_history.short_expiry_allowed IS '短期限品出荷可否';
COMMENT ON COLUMN shipping_instruction_header_history.send_status IS '送信状態';
COMMENT ON COLUMN shipping_instruction_header_history.send_attempts IS '送信回数';
COMMENT ON COLUMN shipping_instruction_header_history.sent_at IS '送信日時';
COMMENT ON COLUMN shipping_instruction_header_history.sent_file_name IS '送信ファイル名';
COMMENT ON COLUMN shipping_instruction_header_history.send_stop_reason IS '送信中止理由';
COMMENT ON COLUMN shipping_instruction_header_history.send_stopped_at IS '送信中止日時';
COMMENT ON COLUMN shipping_instruction_header_history.send_stopped_by IS '送信中止者';
COMMENT ON COLUMN shipping_instruction_header_history.created_at IS '作成日時';
COMMENT ON COLUMN shipping_instruction_header_history.created_by IS '作成者';
COMMENT ON COLUMN shipping_instruction_header_history.created_program IS '作成プログラム';
COMMENT ON COLUMN shipping_instruction_header_history.updated_at IS '更新日時';
COMMENT ON COLUMN shipping_instruction_header_history.updated_by IS '更新者';
COMMENT ON COLUMN shipping_instruction_header_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipping_instruction_header_history.version IS '版';
CREATE INDEX shipping_instruction_header_history_key ON shipping_instruction_header_history (instruction_no);

-- EN-027 出荷指示明細
CREATE TABLE shipping_instruction_detail (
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
  CONSTRAINT shipping_instruction_detail_pk PRIMARY KEY (instruction_no, line_no),
  CONSTRAINT shipping_instruction_detail_instruction_no_fk FOREIGN KEY (instruction_no) REFERENCES shipping_instruction_header (instruction_no),
  CONSTRAINT shipping_instruction_detail_order_line_id_uq UNIQUE (order_line_id),
  CONSTRAINT shipping_instruction_detail_order_line_id_fk FOREIGN KEY (order_line_id) REFERENCES order_detail (order_line_id),
  CONSTRAINT shipping_instruction_detail_allocation_result_ck CHECK (allocation_result IN ('未連絡', '引当済', '欠品'))
);
COMMENT ON TABLE shipping_instruction_detail IS '出荷指示明細';
COMMENT ON COLUMN shipping_instruction_detail.instruction_no IS '出荷指示番号';
COMMENT ON COLUMN shipping_instruction_detail.line_no IS '明細番号';
COMMENT ON COLUMN shipping_instruction_detail.order_line_id IS '受注明細';
COMMENT ON COLUMN shipping_instruction_detail.quantity IS '指示数量';
COMMENT ON COLUMN shipping_instruction_detail.allocation_result IS '引当結果';
COMMENT ON COLUMN shipping_instruction_detail.created_at IS '作成日時';
COMMENT ON COLUMN shipping_instruction_detail.created_by IS '作成者';
COMMENT ON COLUMN shipping_instruction_detail.created_program IS '作成プログラム';
COMMENT ON COLUMN shipping_instruction_detail.updated_at IS '更新日時';
COMMENT ON COLUMN shipping_instruction_detail.updated_by IS '更新者';
COMMENT ON COLUMN shipping_instruction_detail.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipping_instruction_detail.version IS '版';

-- EN-027 出荷指示明細履歴（履歴テーブル）
CREATE TABLE shipping_instruction_detail_history (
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
  CONSTRAINT shipping_instruction_detail_history_pk PRIMARY KEY (history_no),
  CONSTRAINT shipping_instruction_detail_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT shipping_instruction_detail_history_allocation_result_ck CHECK (allocation_result IN ('未連絡', '引当済', '欠品'))
);
COMMENT ON TABLE shipping_instruction_detail_history IS '出荷指示明細履歴';
COMMENT ON COLUMN shipping_instruction_detail_history.history_no IS '履歴番号';
COMMENT ON COLUMN shipping_instruction_detail_history.operation IS '操作';
COMMENT ON COLUMN shipping_instruction_detail_history.instruction_no IS '出荷指示番号';
COMMENT ON COLUMN shipping_instruction_detail_history.line_no IS '明細番号';
COMMENT ON COLUMN shipping_instruction_detail_history.order_line_id IS '受注明細';
COMMENT ON COLUMN shipping_instruction_detail_history.quantity IS '指示数量';
COMMENT ON COLUMN shipping_instruction_detail_history.allocation_result IS '引当結果';
COMMENT ON COLUMN shipping_instruction_detail_history.created_at IS '作成日時';
COMMENT ON COLUMN shipping_instruction_detail_history.created_by IS '作成者';
COMMENT ON COLUMN shipping_instruction_detail_history.created_program IS '作成プログラム';
COMMENT ON COLUMN shipping_instruction_detail_history.updated_at IS '更新日時';
COMMENT ON COLUMN shipping_instruction_detail_history.updated_by IS '更新者';
COMMENT ON COLUMN shipping_instruction_detail_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipping_instruction_detail_history.version IS '版';
CREATE INDEX shipping_instruction_detail_history_key ON shipping_instruction_detail_history (instruction_no, line_no);

-- EN-028 出荷実績ヘッダ
CREATE TABLE shipment_header (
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
  CONSTRAINT shipment_header_pk PRIMARY KEY (shipment_no),
  CONSTRAINT shipment_header_instruction_no_fk FOREIGN KEY (instruction_no) REFERENCES shipping_instruction_header (instruction_no),
  CONSTRAINT shipment_header_center_code_fk FOREIGN KEY (center_code) REFERENCES distribution_center (center_code),
  CONSTRAINT shipment_header_import_type_ck CHECK (import_type IN ('倉庫連携', '移行'))
);
COMMENT ON TABLE shipment_header IS '出荷実績ヘッダ';
COMMENT ON COLUMN shipment_header.shipment_no IS '出荷実績番号';
COMMENT ON COLUMN shipment_header.instruction_no IS '出荷指示';
COMMENT ON COLUMN shipment_header.center_code IS '物流センター';
COMMENT ON COLUMN shipment_header.ship_date IS '出荷日';
COMMENT ON COLUMN shipment_header.import_type IS '取込区分';
COMMENT ON COLUMN shipment_header.received_at IS '受信日時';
COMMENT ON COLUMN shipment_header.file_name IS '受信ファイル名';
COMMENT ON COLUMN shipment_header.created_at IS '作成日時';
COMMENT ON COLUMN shipment_header.created_by IS '作成者';
COMMENT ON COLUMN shipment_header.created_program IS '作成プログラム';
COMMENT ON COLUMN shipment_header.updated_at IS '更新日時';
COMMENT ON COLUMN shipment_header.updated_by IS '更新者';
COMMENT ON COLUMN shipment_header.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipment_header.version IS '版';

-- EN-028 出荷実績ヘッダ履歴（履歴テーブル）
CREATE TABLE shipment_header_history (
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
  CONSTRAINT shipment_header_history_pk PRIMARY KEY (history_no),
  CONSTRAINT shipment_header_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT shipment_header_history_import_type_ck CHECK (import_type IN ('倉庫連携', '移行'))
);
COMMENT ON TABLE shipment_header_history IS '出荷実績ヘッダ履歴';
COMMENT ON COLUMN shipment_header_history.history_no IS '履歴番号';
COMMENT ON COLUMN shipment_header_history.operation IS '操作';
COMMENT ON COLUMN shipment_header_history.shipment_no IS '出荷実績番号';
COMMENT ON COLUMN shipment_header_history.instruction_no IS '出荷指示';
COMMENT ON COLUMN shipment_header_history.center_code IS '物流センター';
COMMENT ON COLUMN shipment_header_history.ship_date IS '出荷日';
COMMENT ON COLUMN shipment_header_history.import_type IS '取込区分';
COMMENT ON COLUMN shipment_header_history.received_at IS '受信日時';
COMMENT ON COLUMN shipment_header_history.file_name IS '受信ファイル名';
COMMENT ON COLUMN shipment_header_history.created_at IS '作成日時';
COMMENT ON COLUMN shipment_header_history.created_by IS '作成者';
COMMENT ON COLUMN shipment_header_history.created_program IS '作成プログラム';
COMMENT ON COLUMN shipment_header_history.updated_at IS '更新日時';
COMMENT ON COLUMN shipment_header_history.updated_by IS '更新者';
COMMENT ON COLUMN shipment_header_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipment_header_history.version IS '版';
CREATE INDEX shipment_header_history_key ON shipment_header_history (shipment_no);

-- EN-029 出荷実績明細
CREATE SEQUENCE shipment_detail_shipment_line_id_seq;
COMMENT ON SEQUENCE shipment_detail_shipment_line_id_seq IS '出荷実績明細 ID';
CREATE TABLE shipment_detail (
  shipment_no varchar(14) NOT NULL,
  line_no integer NOT NULL,
  shipment_line_id bigint NOT NULL DEFAULT nextval('shipment_detail_shipment_line_id_seq'),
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
  CONSTRAINT shipment_detail_pk PRIMARY KEY (shipment_no, line_no),
  CONSTRAINT shipment_detail_shipment_no_fk FOREIGN KEY (shipment_no) REFERENCES shipment_header (shipment_no),
  CONSTRAINT shipment_detail_shipment_line_id_uq UNIQUE (shipment_line_id),
  CONSTRAINT shipment_detail_order_line_id_fk FOREIGN KEY (order_line_id) REFERENCES order_detail (order_line_id),
  CONSTRAINT shipment_detail_lot_id_fk FOREIGN KEY (lot_id) REFERENCES lot (lot_id),
  CONSTRAINT shipment_detail_billing_status_ck CHECK (billing_status IN ('未請求', '請求済', '請求対象外'))
);
COMMENT ON TABLE shipment_detail IS '出荷実績明細';
COMMENT ON COLUMN shipment_detail.shipment_no IS '出荷実績番号';
COMMENT ON COLUMN shipment_detail.line_no IS '明細番号';
COMMENT ON COLUMN shipment_detail.shipment_line_id IS '出荷実績明細 ID。シーケンス shipment_detail_shipment_line_id_seq から取る';
COMMENT ON COLUMN shipment_detail.order_line_id IS '受注明細';
COMMENT ON COLUMN shipment_detail.lot_id IS 'ロット';
COMMENT ON COLUMN shipment_detail.serial_no IS 'シリアル番号';
COMMENT ON COLUMN shipment_detail.quantity IS '出荷数量';
COMMENT ON COLUMN shipment_detail.billing_status IS '請求状態';
COMMENT ON COLUMN shipment_detail.created_at IS '作成日時';
COMMENT ON COLUMN shipment_detail.created_by IS '作成者';
COMMENT ON COLUMN shipment_detail.created_program IS '作成プログラム';
COMMENT ON COLUMN shipment_detail.updated_at IS '更新日時';
COMMENT ON COLUMN shipment_detail.updated_by IS '更新者';
COMMENT ON COLUMN shipment_detail.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipment_detail.version IS '版';

-- EN-029 出荷実績明細履歴（履歴テーブル）
CREATE TABLE shipment_detail_history (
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
  CONSTRAINT shipment_detail_history_pk PRIMARY KEY (history_no),
  CONSTRAINT shipment_detail_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT shipment_detail_history_billing_status_ck CHECK (billing_status IN ('未請求', '請求済', '請求対象外'))
);
COMMENT ON TABLE shipment_detail_history IS '出荷実績明細履歴';
COMMENT ON COLUMN shipment_detail_history.history_no IS '履歴番号';
COMMENT ON COLUMN shipment_detail_history.operation IS '操作';
COMMENT ON COLUMN shipment_detail_history.shipment_no IS '出荷実績番号';
COMMENT ON COLUMN shipment_detail_history.line_no IS '明細番号';
COMMENT ON COLUMN shipment_detail_history.shipment_line_id IS '出荷実績明細 ID';
COMMENT ON COLUMN shipment_detail_history.order_line_id IS '受注明細';
COMMENT ON COLUMN shipment_detail_history.lot_id IS 'ロット';
COMMENT ON COLUMN shipment_detail_history.serial_no IS 'シリアル番号';
COMMENT ON COLUMN shipment_detail_history.quantity IS '出荷数量';
COMMENT ON COLUMN shipment_detail_history.billing_status IS '請求状態';
COMMENT ON COLUMN shipment_detail_history.created_at IS '作成日時';
COMMENT ON COLUMN shipment_detail_history.created_by IS '作成者';
COMMENT ON COLUMN shipment_detail_history.created_program IS '作成プログラム';
COMMENT ON COLUMN shipment_detail_history.updated_at IS '更新日時';
COMMENT ON COLUMN shipment_detail_history.updated_by IS '更新者';
COMMENT ON COLUMN shipment_detail_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN shipment_detail_history.version IS '版';
CREATE INDEX shipment_detail_history_key ON shipment_detail_history (shipment_no, line_no);

-- EN-030 保管出荷実績
CREATE SEQUENCE archived_shipment_archive_no_seq;
COMMENT ON SEQUENCE archived_shipment_archive_no_seq IS '保管出荷実績番号';
CREATE TABLE archived_shipment (
  archive_no bigint NOT NULL DEFAULT nextval('archived_shipment_archive_no_seq'),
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
  source_shipment_line_id bigint,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT archived_shipment_pk PRIMARY KEY (archive_no),
  CONSTRAINT archived_shipment_source_shipment_line_id_uq UNIQUE (source_shipment_line_id)
);
COMMENT ON TABLE archived_shipment IS '保管出荷実績';
COMMENT ON COLUMN archived_shipment.archive_no IS '保管出荷実績番号。シーケンス archived_shipment_archive_no_seq から取る';
COMMENT ON COLUMN archived_shipment.ship_date IS '出荷日';
COMMENT ON COLUMN archived_shipment.institution_code IS '医療機関コード';
COMMENT ON COLUMN archived_shipment.institution_name IS '医療機関名';
COMMENT ON COLUMN archived_shipment.destination_name IS '納品先名';
COMMENT ON COLUMN archived_shipment.product_code IS '商品コード';
COMMENT ON COLUMN archived_shipment.product_name IS '商品名';
COMMENT ON COLUMN archived_shipment.lot_no IS 'ロット番号';
COMMENT ON COLUMN archived_shipment.serial_no IS 'シリアル番号';
COMMENT ON COLUMN archived_shipment.expiry_date IS '使用期限';
COMMENT ON COLUMN archived_shipment.quantity IS '出荷数量';
COMMENT ON COLUMN archived_shipment.source_order_no IS '元受注番号';
COMMENT ON COLUMN archived_shipment.source_shipment_line_id IS '元出荷実績明細 ID';
COMMENT ON COLUMN archived_shipment.created_at IS '作成日時';
COMMENT ON COLUMN archived_shipment.created_by IS '作成者';
COMMENT ON COLUMN archived_shipment.created_program IS '作成プログラム';
COMMENT ON COLUMN archived_shipment.updated_at IS '更新日時';
COMMENT ON COLUMN archived_shipment.updated_by IS '更新者';
COMMENT ON COLUMN archived_shipment.updated_program IS '更新プログラム';
COMMENT ON COLUMN archived_shipment.version IS '版';

-- EN-031 返品
CREATE SEQUENCE return_return_no_seq;
COMMENT ON SEQUENCE return_return_no_seq IS '返品番号（R + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 R00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
CREATE TABLE return (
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
  CONSTRAINT return_pk PRIMARY KEY (return_no),
  CONSTRAINT return_order_line_id_fk FOREIGN KEY (order_line_id) REFERENCES order_detail (order_line_id),
  CONSTRAINT return_lot_id_fk FOREIGN KEY (lot_id) REFERENCES lot (lot_id),
  CONSTRAINT return_center_code_fk FOREIGN KEY (center_code) REFERENCES distribution_center (center_code),
  CONSTRAINT return_status_ck CHECK (status IN ('登録', '請求確定', '取り消し'))
);
COMMENT ON TABLE return IS '返品';
COMMENT ON COLUMN return.return_no IS '返品番号。シーケンス return_return_no_seq から取る（R + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 R00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
COMMENT ON COLUMN return.order_line_id IS '受注明細';
COMMENT ON COLUMN return.lot_id IS 'ロット';
COMMENT ON COLUMN return.return_date IS '返品日';
COMMENT ON COLUMN return.quantity IS '返品数量';
COMMENT ON COLUMN return.center_code IS '戻し先物流センター';
COMMENT ON COLUMN return.reason IS '返品理由';
COMMENT ON COLUMN return.status IS '状態';
COMMENT ON COLUMN return.created_at IS '作成日時';
COMMENT ON COLUMN return.created_by IS '作成者';
COMMENT ON COLUMN return.created_program IS '作成プログラム';
COMMENT ON COLUMN return.updated_at IS '更新日時';
COMMENT ON COLUMN return.updated_by IS '更新者';
COMMENT ON COLUMN return.updated_program IS '更新プログラム';
COMMENT ON COLUMN return.version IS '版';

-- EN-031 返品履歴（履歴テーブル）
CREATE TABLE return_history (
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
  CONSTRAINT return_history_pk PRIMARY KEY (history_no),
  CONSTRAINT return_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT return_history_status_ck CHECK (status IN ('登録', '請求確定', '取り消し'))
);
COMMENT ON TABLE return_history IS '返品履歴';
COMMENT ON COLUMN return_history.history_no IS '履歴番号';
COMMENT ON COLUMN return_history.operation IS '操作';
COMMENT ON COLUMN return_history.return_no IS '返品番号';
COMMENT ON COLUMN return_history.order_line_id IS '受注明細';
COMMENT ON COLUMN return_history.lot_id IS 'ロット';
COMMENT ON COLUMN return_history.return_date IS '返品日';
COMMENT ON COLUMN return_history.quantity IS '返品数量';
COMMENT ON COLUMN return_history.center_code IS '戻し先物流センター';
COMMENT ON COLUMN return_history.reason IS '返品理由';
COMMENT ON COLUMN return_history.status IS '状態';
COMMENT ON COLUMN return_history.created_at IS '作成日時';
COMMENT ON COLUMN return_history.created_by IS '作成者';
COMMENT ON COLUMN return_history.created_program IS '作成プログラム';
COMMENT ON COLUMN return_history.updated_at IS '更新日時';
COMMENT ON COLUMN return_history.updated_by IS '更新者';
COMMENT ON COLUMN return_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN return_history.version IS '版';
CREATE INDEX return_history_key ON return_history (return_no);

-- EN-032 センター在庫
CREATE TABLE center_stock (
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
  CONSTRAINT center_stock_pk PRIMARY KEY (center_code, lot_id),
  CONSTRAINT center_stock_center_code_fk FOREIGN KEY (center_code) REFERENCES distribution_center (center_code),
  CONSTRAINT center_stock_lot_id_fk FOREIGN KEY (lot_id) REFERENCES lot (lot_id)
);
COMMENT ON TABLE center_stock IS 'センター在庫';
COMMENT ON COLUMN center_stock.center_code IS '物流センター';
COMMENT ON COLUMN center_stock.lot_id IS 'ロット';
COMMENT ON COLUMN center_stock.quantity IS '在庫数量';
COMMENT ON COLUMN center_stock.as_of IS '在庫基準日時';
COMMENT ON COLUMN center_stock.received_at IS '受信日時';
COMMENT ON COLUMN center_stock.created_at IS '作成日時';
COMMENT ON COLUMN center_stock.created_by IS '作成者';
COMMENT ON COLUMN center_stock.created_program IS '作成プログラム';
COMMENT ON COLUMN center_stock.updated_at IS '更新日時';
COMMENT ON COLUMN center_stock.updated_by IS '更新者';
COMMENT ON COLUMN center_stock.updated_program IS '更新プログラム';
COMMENT ON COLUMN center_stock.version IS '版';

-- EN-033 預託在庫
CREATE TABLE consignment_stock (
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
  CONSTRAINT consignment_stock_pk PRIMARY KEY (institution_code, lot_id),
  CONSTRAINT consignment_stock_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institution (institution_code),
  CONSTRAINT consignment_stock_lot_id_fk FOREIGN KEY (lot_id) REFERENCES lot (lot_id)
);
COMMENT ON TABLE consignment_stock IS '預託在庫';
COMMENT ON COLUMN consignment_stock.institution_code IS '医療機関';
COMMENT ON COLUMN consignment_stock.lot_id IS 'ロット';
COMMENT ON COLUMN consignment_stock.quantity IS '預託数量';
COMMENT ON COLUMN consignment_stock.last_replenished_on IS '最終補充日';
COMMENT ON COLUMN consignment_stock.last_counted_on IS '最終棚卸日';
COMMENT ON COLUMN consignment_stock.created_at IS '作成日時';
COMMENT ON COLUMN consignment_stock.created_by IS '作成者';
COMMENT ON COLUMN consignment_stock.created_program IS '作成プログラム';
COMMENT ON COLUMN consignment_stock.updated_at IS '更新日時';
COMMENT ON COLUMN consignment_stock.updated_by IS '更新者';
COMMENT ON COLUMN consignment_stock.updated_program IS '更新プログラム';
COMMENT ON COLUMN consignment_stock.version IS '版';

-- EN-033 預託在庫履歴（履歴テーブル）
CREATE TABLE consignment_stock_history (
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
  CONSTRAINT consignment_stock_history_pk PRIMARY KEY (history_no),
  CONSTRAINT consignment_stock_history_operation_ck CHECK (operation IN ('登録', '更新', '削除'))
);
COMMENT ON TABLE consignment_stock_history IS '預託在庫履歴';
COMMENT ON COLUMN consignment_stock_history.history_no IS '履歴番号';
COMMENT ON COLUMN consignment_stock_history.operation IS '操作';
COMMENT ON COLUMN consignment_stock_history.institution_code IS '医療機関';
COMMENT ON COLUMN consignment_stock_history.lot_id IS 'ロット';
COMMENT ON COLUMN consignment_stock_history.quantity IS '預託数量';
COMMENT ON COLUMN consignment_stock_history.last_replenished_on IS '最終補充日';
COMMENT ON COLUMN consignment_stock_history.last_counted_on IS '最終棚卸日';
COMMENT ON COLUMN consignment_stock_history.created_at IS '作成日時';
COMMENT ON COLUMN consignment_stock_history.created_by IS '作成者';
COMMENT ON COLUMN consignment_stock_history.created_program IS '作成プログラム';
COMMENT ON COLUMN consignment_stock_history.updated_at IS '更新日時';
COMMENT ON COLUMN consignment_stock_history.updated_by IS '更新者';
COMMENT ON COLUMN consignment_stock_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN consignment_stock_history.version IS '版';
CREATE INDEX consignment_stock_history_key ON consignment_stock_history (institution_code, lot_id);

-- EN-034 引き上げ
CREATE SEQUENCE consignment_withdrawal_withdrawal_no_seq;
COMMENT ON SEQUENCE consignment_withdrawal_withdrawal_no_seq IS '引き上げ番号（W + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 W00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
CREATE TABLE consignment_withdrawal (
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
  CONSTRAINT consignment_withdrawal_pk PRIMARY KEY (withdrawal_no),
  CONSTRAINT consignment_withdrawal_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institution (institution_code),
  CONSTRAINT consignment_withdrawal_lot_id_fk FOREIGN KEY (lot_id) REFERENCES lot (lot_id),
  CONSTRAINT consignment_withdrawal_center_code_fk FOREIGN KEY (center_code) REFERENCES distribution_center (center_code)
);
COMMENT ON TABLE consignment_withdrawal IS '引き上げ';
COMMENT ON COLUMN consignment_withdrawal.withdrawal_no IS '引き上げ番号。シーケンス consignment_withdrawal_withdrawal_no_seq から取る（W + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 W00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
COMMENT ON COLUMN consignment_withdrawal.institution_code IS '医療機関';
COMMENT ON COLUMN consignment_withdrawal.lot_id IS 'ロット';
COMMENT ON COLUMN consignment_withdrawal.withdrawal_date IS '引き上げ日';
COMMENT ON COLUMN consignment_withdrawal.quantity IS '引き上げ数量';
COMMENT ON COLUMN consignment_withdrawal.center_code IS '戻し先物流センター';
COMMENT ON COLUMN consignment_withdrawal.reason IS '引き上げ理由';
COMMENT ON COLUMN consignment_withdrawal.created_at IS '作成日時';
COMMENT ON COLUMN consignment_withdrawal.created_by IS '作成者';
COMMENT ON COLUMN consignment_withdrawal.created_program IS '作成プログラム';
COMMENT ON COLUMN consignment_withdrawal.updated_at IS '更新日時';
COMMENT ON COLUMN consignment_withdrawal.updated_by IS '更新者';
COMMENT ON COLUMN consignment_withdrawal.updated_program IS '更新プログラム';
COMMENT ON COLUMN consignment_withdrawal.version IS '版';

-- EN-034 引き上げ履歴（履歴テーブル）
CREATE TABLE consignment_withdrawal_history (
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
  CONSTRAINT consignment_withdrawal_history_pk PRIMARY KEY (history_no),
  CONSTRAINT consignment_withdrawal_history_operation_ck CHECK (operation IN ('登録', '更新', '削除'))
);
COMMENT ON TABLE consignment_withdrawal_history IS '引き上げ履歴';
COMMENT ON COLUMN consignment_withdrawal_history.history_no IS '履歴番号';
COMMENT ON COLUMN consignment_withdrawal_history.operation IS '操作';
COMMENT ON COLUMN consignment_withdrawal_history.withdrawal_no IS '引き上げ番号';
COMMENT ON COLUMN consignment_withdrawal_history.institution_code IS '医療機関';
COMMENT ON COLUMN consignment_withdrawal_history.lot_id IS 'ロット';
COMMENT ON COLUMN consignment_withdrawal_history.withdrawal_date IS '引き上げ日';
COMMENT ON COLUMN consignment_withdrawal_history.quantity IS '引き上げ数量';
COMMENT ON COLUMN consignment_withdrawal_history.center_code IS '戻し先物流センター';
COMMENT ON COLUMN consignment_withdrawal_history.reason IS '引き上げ理由';
COMMENT ON COLUMN consignment_withdrawal_history.created_at IS '作成日時';
COMMENT ON COLUMN consignment_withdrawal_history.created_by IS '作成者';
COMMENT ON COLUMN consignment_withdrawal_history.created_program IS '作成プログラム';
COMMENT ON COLUMN consignment_withdrawal_history.updated_at IS '更新日時';
COMMENT ON COLUMN consignment_withdrawal_history.updated_by IS '更新者';
COMMENT ON COLUMN consignment_withdrawal_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN consignment_withdrawal_history.version IS '版';
CREATE INDEX consignment_withdrawal_history_key ON consignment_withdrawal_history (withdrawal_no);

-- EN-035 消費報告ヘッダ
CREATE SEQUENCE consumption_report_header_report_no_seq;
COMMENT ON SEQUENCE consumption_report_header_report_no_seq IS '消費報告番号（C + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 C00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
CREATE TABLE consumption_report_header (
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
  CONSTRAINT consumption_report_header_pk PRIMARY KEY (report_no),
  CONSTRAINT consumption_report_header_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institution (institution_code),
  CONSTRAINT consumption_report_header_report_type_ck CHECK (report_type IN ('タブレット', '棚卸差')),
  CONSTRAINT consumption_report_header_reported_by_fk FOREIGN KEY (reported_by) REFERENCES app_user (user_id)
);
COMMENT ON TABLE consumption_report_header IS '消費報告ヘッダ';
COMMENT ON COLUMN consumption_report_header.report_no IS '消費報告番号。シーケンス consumption_report_header_report_no_seq から取る（C + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 C00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい）';
COMMENT ON COLUMN consumption_report_header.institution_code IS '医療機関';
COMMENT ON COLUMN consumption_report_header.report_type IS '報告区分';
COMMENT ON COLUMN consumption_report_header.reported_at IS '報告日時';
COMMENT ON COLUMN consumption_report_header.reported_by IS '報告者';
COMMENT ON COLUMN consumption_report_header.created_at IS '作成日時';
COMMENT ON COLUMN consumption_report_header.created_by IS '作成者';
COMMENT ON COLUMN consumption_report_header.created_program IS '作成プログラム';
COMMENT ON COLUMN consumption_report_header.updated_at IS '更新日時';
COMMENT ON COLUMN consumption_report_header.updated_by IS '更新者';
COMMENT ON COLUMN consumption_report_header.updated_program IS '更新プログラム';
COMMENT ON COLUMN consumption_report_header.version IS '版';

-- EN-035 消費報告ヘッダ履歴（履歴テーブル）
CREATE TABLE consumption_report_header_history (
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
  CONSTRAINT consumption_report_header_history_pk PRIMARY KEY (history_no),
  CONSTRAINT consumption_report_header_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT consumption_report_header_history_report_type_ck CHECK (report_type IN ('タブレット', '棚卸差'))
);
COMMENT ON TABLE consumption_report_header_history IS '消費報告ヘッダ履歴';
COMMENT ON COLUMN consumption_report_header_history.history_no IS '履歴番号';
COMMENT ON COLUMN consumption_report_header_history.operation IS '操作';
COMMENT ON COLUMN consumption_report_header_history.report_no IS '消費報告番号';
COMMENT ON COLUMN consumption_report_header_history.institution_code IS '医療機関';
COMMENT ON COLUMN consumption_report_header_history.report_type IS '報告区分';
COMMENT ON COLUMN consumption_report_header_history.reported_at IS '報告日時';
COMMENT ON COLUMN consumption_report_header_history.reported_by IS '報告者';
COMMENT ON COLUMN consumption_report_header_history.created_at IS '作成日時';
COMMENT ON COLUMN consumption_report_header_history.created_by IS '作成者';
COMMENT ON COLUMN consumption_report_header_history.created_program IS '作成プログラム';
COMMENT ON COLUMN consumption_report_header_history.updated_at IS '更新日時';
COMMENT ON COLUMN consumption_report_header_history.updated_by IS '更新者';
COMMENT ON COLUMN consumption_report_header_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN consumption_report_header_history.version IS '版';
CREATE INDEX consumption_report_header_history_key ON consumption_report_header_history (report_no);

-- EN-036 消費報告明細
CREATE SEQUENCE consumption_report_detail_report_line_id_seq;
COMMENT ON SEQUENCE consumption_report_detail_report_line_id_seq IS '消費報告明細 ID';
CREATE TABLE consumption_report_detail (
  report_no varchar(12) NOT NULL,
  line_no integer NOT NULL,
  report_line_id bigint NOT NULL DEFAULT nextval('consumption_report_detail_report_line_id_seq'),
  lot_id bigint NOT NULL,
  serial_no varchar(40),
  used_on date NOT NULL,
  quantity integer NOT NULL,
  capture_method varchar(32) NOT NULL,
  unit_price numeric(12,2),
  price_type varchar(32),
  amount numeric(12,0),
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
  CONSTRAINT consumption_report_detail_pk PRIMARY KEY (report_no, line_no),
  CONSTRAINT consumption_report_detail_report_no_fk FOREIGN KEY (report_no) REFERENCES consumption_report_header (report_no),
  CONSTRAINT consumption_report_detail_report_line_id_uq UNIQUE (report_line_id),
  CONSTRAINT consumption_report_detail_lot_id_fk FOREIGN KEY (lot_id) REFERENCES lot (lot_id),
  CONSTRAINT consumption_report_detail_capture_method_ck CHECK (capture_method IN ('バーコード', '手入力')),
  CONSTRAINT consumption_report_detail_price_type_ck CHECK (price_type IN ('契約単価', '標準単価')),
  CONSTRAINT consumption_report_detail_status_ck CHECK (status IN ('入力', '確認', '請求対象', '請求確定', '取り消し')),
  CONSTRAINT consumption_report_detail_confirmed_by_fk FOREIGN KEY (confirmed_by) REFERENCES app_user (user_id)
);
COMMENT ON TABLE consumption_report_detail IS '消費報告明細';
COMMENT ON COLUMN consumption_report_detail.report_no IS '消費報告番号';
COMMENT ON COLUMN consumption_report_detail.line_no IS '明細番号';
COMMENT ON COLUMN consumption_report_detail.report_line_id IS '消費報告明細 ID。シーケンス consumption_report_detail_report_line_id_seq から取る';
COMMENT ON COLUMN consumption_report_detail.lot_id IS 'ロット';
COMMENT ON COLUMN consumption_report_detail.serial_no IS 'シリアル番号';
COMMENT ON COLUMN consumption_report_detail.used_on IS '使用日';
COMMENT ON COLUMN consumption_report_detail.quantity IS '消費数量';
COMMENT ON COLUMN consumption_report_detail.capture_method IS '読取方法';
COMMENT ON COLUMN consumption_report_detail.unit_price IS '単価';
COMMENT ON COLUMN consumption_report_detail.price_type IS '単価種別';
COMMENT ON COLUMN consumption_report_detail.amount IS '金額';
COMMENT ON COLUMN consumption_report_detail.status IS '状態';
COMMENT ON COLUMN consumption_report_detail.confirmed_by IS '確認者';
COMMENT ON COLUMN consumption_report_detail.confirmed_at IS '確認日時';
COMMENT ON COLUMN consumption_report_detail.created_at IS '作成日時';
COMMENT ON COLUMN consumption_report_detail.created_by IS '作成者';
COMMENT ON COLUMN consumption_report_detail.created_program IS '作成プログラム';
COMMENT ON COLUMN consumption_report_detail.updated_at IS '更新日時';
COMMENT ON COLUMN consumption_report_detail.updated_by IS '更新者';
COMMENT ON COLUMN consumption_report_detail.updated_program IS '更新プログラム';
COMMENT ON COLUMN consumption_report_detail.version IS '版';

-- EN-036 消費報告明細履歴（履歴テーブル）
CREATE TABLE consumption_report_detail_history (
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
  unit_price numeric(12,2),
  price_type varchar(32),
  amount numeric(12,0),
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
  CONSTRAINT consumption_report_detail_history_pk PRIMARY KEY (history_no),
  CONSTRAINT consumption_report_detail_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT consumption_report_detail_history_capture_method_ck CHECK (capture_method IN ('バーコード', '手入力')),
  CONSTRAINT consumption_report_detail_history_price_type_ck CHECK (price_type IN ('契約単価', '標準単価')),
  CONSTRAINT consumption_report_detail_history_status_ck CHECK (status IN ('入力', '確認', '請求対象', '請求確定', '取り消し'))
);
COMMENT ON TABLE consumption_report_detail_history IS '消費報告明細履歴';
COMMENT ON COLUMN consumption_report_detail_history.history_no IS '履歴番号';
COMMENT ON COLUMN consumption_report_detail_history.operation IS '操作';
COMMENT ON COLUMN consumption_report_detail_history.report_no IS '消費報告番号';
COMMENT ON COLUMN consumption_report_detail_history.line_no IS '明細番号';
COMMENT ON COLUMN consumption_report_detail_history.report_line_id IS '消費報告明細 ID';
COMMENT ON COLUMN consumption_report_detail_history.lot_id IS 'ロット';
COMMENT ON COLUMN consumption_report_detail_history.serial_no IS 'シリアル番号';
COMMENT ON COLUMN consumption_report_detail_history.used_on IS '使用日';
COMMENT ON COLUMN consumption_report_detail_history.quantity IS '消費数量';
COMMENT ON COLUMN consumption_report_detail_history.capture_method IS '読取方法';
COMMENT ON COLUMN consumption_report_detail_history.unit_price IS '単価';
COMMENT ON COLUMN consumption_report_detail_history.price_type IS '単価種別';
COMMENT ON COLUMN consumption_report_detail_history.amount IS '金額';
COMMENT ON COLUMN consumption_report_detail_history.status IS '状態';
COMMENT ON COLUMN consumption_report_detail_history.confirmed_by IS '確認者';
COMMENT ON COLUMN consumption_report_detail_history.confirmed_at IS '確認日時';
COMMENT ON COLUMN consumption_report_detail_history.created_at IS '作成日時';
COMMENT ON COLUMN consumption_report_detail_history.created_by IS '作成者';
COMMENT ON COLUMN consumption_report_detail_history.created_program IS '作成プログラム';
COMMENT ON COLUMN consumption_report_detail_history.updated_at IS '更新日時';
COMMENT ON COLUMN consumption_report_detail_history.updated_by IS '更新者';
COMMENT ON COLUMN consumption_report_detail_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN consumption_report_detail_history.version IS '版';
CREATE INDEX consumption_report_detail_history_key ON consumption_report_detail_history (report_no, line_no);

-- EN-037 締め
CREATE SEQUENCE closing_closing_no_seq;
COMMENT ON SEQUENCE closing_closing_no_seq IS '締め番号（CL + 10 桁の数字（シーケンスの値を前ゼロで埋める。例 CL0000000001）。年と締め日を含まず、年で 1 に戻さない。欠番が出てよい（同じ締め日の締めは 1 つで、流し直しは同じ行の続きから行う））';
CREATE TABLE closing (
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
  CONSTRAINT closing_pk PRIMARY KEY (closing_no),
  CONSTRAINT closing_closing_day_type_ck CHECK (closing_day_type IN ('月末', '20日', '25日')),
  CONSTRAINT closing_process_status_ck CHECK (process_status IN ('実行中', '完了', 'エラー'))
);
COMMENT ON TABLE closing IS '締め';
COMMENT ON COLUMN closing.closing_no IS '締め番号。シーケンス closing_closing_no_seq から取る（CL + 10 桁の数字（シーケンスの値を前ゼロで埋める。例 CL0000000001）。年と締め日を含まず、年で 1 に戻さない。欠番が出てよい（同じ締め日の締めは 1 つで、流し直しは同じ行の続きから行う））';
COMMENT ON COLUMN closing.closing_date IS '締め日';
COMMENT ON COLUMN closing.closing_day_type IS '締め日区分';
COMMENT ON COLUMN closing.period_from IS '対象期間開始日';
COMMENT ON COLUMN closing.period_to IS '対象期間終了日';
COMMENT ON COLUMN closing.process_status IS '処理状態';
COMMENT ON COLUMN closing.started_at IS '開始日時';
COMMENT ON COLUMN closing.finished_at IS '終了日時';
COMMENT ON COLUMN closing.invoice_count IS '請求書件数';
COMMENT ON COLUMN closing.created_at IS '作成日時';
COMMENT ON COLUMN closing.created_by IS '作成者';
COMMENT ON COLUMN closing.created_program IS '作成プログラム';
COMMENT ON COLUMN closing.updated_at IS '更新日時';
COMMENT ON COLUMN closing.updated_by IS '更新者';
COMMENT ON COLUMN closing.updated_program IS '更新プログラム';
COMMENT ON COLUMN closing.version IS '版';

-- EN-038 請求ヘッダ
CREATE TABLE invoice_header (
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
  issuer_name varchar(100),
  issuer_postal_code varchar(8),
  issuer_address varchar(200),
  issuer_phone_no varchar(20),
  registration_no varchar(14),
  bank_name varchar(60),
  bank_branch_name varchar(60),
  deposit_type varchar(32),
  account_no varchar(8),
  account_holder varchar(100),
  due_date date,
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
  CONSTRAINT invoice_header_pk PRIMARY KEY (invoice_no),
  CONSTRAINT invoice_header_closing_no_fk FOREIGN KEY (closing_no) REFERENCES closing (closing_no),
  CONSTRAINT invoice_header_billing_code_fk FOREIGN KEY (billing_code) REFERENCES billing_party (billing_code),
  CONSTRAINT invoice_header_invoice_type_ck CHECK (invoice_type IN ('通常', '出し直し', '移行残高')),
  CONSTRAINT invoice_header_payment_status_ck CHECK (payment_status IN ('未入金', '一部入金', '入金済')),
  CONSTRAINT invoice_header_status_ck CHECK (status IN ('締め確定', '発行確定', '取り消し')),
  CONSTRAINT invoice_header_deposit_type_ck CHECK (deposit_type IN ('普通', '当座')),
  CONSTRAINT invoice_header_original_invoice_no_fk FOREIGN KEY (original_invoice_no) REFERENCES invoice_header (invoice_no)
);
COMMENT ON TABLE invoice_header IS '請求ヘッダ';
COMMENT ON COLUMN invoice_header.invoice_no IS '請求書番号。採番の表 number_sequence の番号の種類 invoice_header.invoice_no の行を取って足す（欠番を出さない）（IV + 10 桁の数字（採番 EN-050 の番号種類 invoice_header.invoice_no の次の値を前ゼロで埋める。例 IV0000000001）。年を含まず、年で 1 に戻さない。欠番を許さない（請求を作るトランザクションの中で採番の行を FOR UPDATE で取って 1 足す。DP-04）。取り消した請求書の番号は残し、出し直しは新しい番号を採る。移した過去の請求書番号と移行残高の請求の番号の形（MR-07 の移行の印）は INQ-123 の回答で見直す）';
COMMENT ON COLUMN invoice_header.closing_no IS '締め';
COMMENT ON COLUMN invoice_header.billing_code IS '請求先';
COMMENT ON COLUMN invoice_header.invoice_type IS '請求区分';
COMMENT ON COLUMN invoice_header.invoice_date IS '請求日';
COMMENT ON COLUMN invoice_header.addressee IS '宛名';
COMMENT ON COLUMN invoice_header.subtotal IS '税抜金額';
COMMENT ON COLUMN invoice_header.tax_amount IS '消費税額';
COMMENT ON COLUMN invoice_header.total_amount IS '請求金額';
COMMENT ON COLUMN invoice_header.paid_amount IS '入金済金額';
COMMENT ON COLUMN invoice_header.payment_status IS '入金状態';
COMMENT ON COLUMN invoice_header.status IS '状態';
COMMENT ON COLUMN invoice_header.issued_at IS '発行日時';
COMMENT ON COLUMN invoice_header.issuer_name IS '発行元名';
COMMENT ON COLUMN invoice_header.issuer_postal_code IS '発行元郵便番号';
COMMENT ON COLUMN invoice_header.issuer_address IS '発行元住所';
COMMENT ON COLUMN invoice_header.issuer_phone_no IS '発行元電話番号';
COMMENT ON COLUMN invoice_header.registration_no IS '適格請求書登録番号';
COMMENT ON COLUMN invoice_header.bank_name IS '振込先銀行名';
COMMENT ON COLUMN invoice_header.bank_branch_name IS '振込先支店名';
COMMENT ON COLUMN invoice_header.deposit_type IS '預金種別';
COMMENT ON COLUMN invoice_header.account_no IS '口座番号';
COMMENT ON COLUMN invoice_header.account_holder IS '口座名義';
COMMENT ON COLUMN invoice_header.due_date IS '支払期限';
COMMENT ON COLUMN invoice_header.pdf_path IS '請求書ファイル';
COMMENT ON COLUMN invoice_header.cancelled_on IS '取消日';
COMMENT ON COLUMN invoice_header.cancel_reason IS '取消理由';
COMMENT ON COLUMN invoice_header.original_invoice_no IS '出し直し元請求';
COMMENT ON COLUMN invoice_header.created_at IS '作成日時';
COMMENT ON COLUMN invoice_header.created_by IS '作成者';
COMMENT ON COLUMN invoice_header.created_program IS '作成プログラム';
COMMENT ON COLUMN invoice_header.updated_at IS '更新日時';
COMMENT ON COLUMN invoice_header.updated_by IS '更新者';
COMMENT ON COLUMN invoice_header.updated_program IS '更新プログラム';
COMMENT ON COLUMN invoice_header.version IS '版';

-- EN-038 請求ヘッダ履歴（履歴テーブル）
CREATE TABLE invoice_header_history (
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
  issuer_name varchar(100),
  issuer_postal_code varchar(8),
  issuer_address varchar(200),
  issuer_phone_no varchar(20),
  registration_no varchar(14),
  bank_name varchar(60),
  bank_branch_name varchar(60),
  deposit_type varchar(32),
  account_no varchar(8),
  account_holder varchar(100),
  due_date date,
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
  CONSTRAINT invoice_header_history_pk PRIMARY KEY (history_no),
  CONSTRAINT invoice_header_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT invoice_header_history_invoice_type_ck CHECK (invoice_type IN ('通常', '出し直し', '移行残高')),
  CONSTRAINT invoice_header_history_payment_status_ck CHECK (payment_status IN ('未入金', '一部入金', '入金済')),
  CONSTRAINT invoice_header_history_status_ck CHECK (status IN ('締め確定', '発行確定', '取り消し')),
  CONSTRAINT invoice_header_history_deposit_type_ck CHECK (deposit_type IN ('普通', '当座'))
);
COMMENT ON TABLE invoice_header_history IS '請求ヘッダ履歴';
COMMENT ON COLUMN invoice_header_history.history_no IS '履歴番号';
COMMENT ON COLUMN invoice_header_history.operation IS '操作';
COMMENT ON COLUMN invoice_header_history.invoice_no IS '請求書番号';
COMMENT ON COLUMN invoice_header_history.closing_no IS '締め';
COMMENT ON COLUMN invoice_header_history.billing_code IS '請求先';
COMMENT ON COLUMN invoice_header_history.invoice_type IS '請求区分';
COMMENT ON COLUMN invoice_header_history.invoice_date IS '請求日';
COMMENT ON COLUMN invoice_header_history.addressee IS '宛名';
COMMENT ON COLUMN invoice_header_history.subtotal IS '税抜金額';
COMMENT ON COLUMN invoice_header_history.tax_amount IS '消費税額';
COMMENT ON COLUMN invoice_header_history.total_amount IS '請求金額';
COMMENT ON COLUMN invoice_header_history.paid_amount IS '入金済金額';
COMMENT ON COLUMN invoice_header_history.payment_status IS '入金状態';
COMMENT ON COLUMN invoice_header_history.status IS '状態';
COMMENT ON COLUMN invoice_header_history.issued_at IS '発行日時';
COMMENT ON COLUMN invoice_header_history.issuer_name IS '発行元名';
COMMENT ON COLUMN invoice_header_history.issuer_postal_code IS '発行元郵便番号';
COMMENT ON COLUMN invoice_header_history.issuer_address IS '発行元住所';
COMMENT ON COLUMN invoice_header_history.issuer_phone_no IS '発行元電話番号';
COMMENT ON COLUMN invoice_header_history.registration_no IS '適格請求書登録番号';
COMMENT ON COLUMN invoice_header_history.bank_name IS '振込先銀行名';
COMMENT ON COLUMN invoice_header_history.bank_branch_name IS '振込先支店名';
COMMENT ON COLUMN invoice_header_history.deposit_type IS '預金種別';
COMMENT ON COLUMN invoice_header_history.account_no IS '口座番号';
COMMENT ON COLUMN invoice_header_history.account_holder IS '口座名義';
COMMENT ON COLUMN invoice_header_history.due_date IS '支払期限';
COMMENT ON COLUMN invoice_header_history.pdf_path IS '請求書ファイル';
COMMENT ON COLUMN invoice_header_history.cancelled_on IS '取消日';
COMMENT ON COLUMN invoice_header_history.cancel_reason IS '取消理由';
COMMENT ON COLUMN invoice_header_history.original_invoice_no IS '出し直し元請求';
COMMENT ON COLUMN invoice_header_history.created_at IS '作成日時';
COMMENT ON COLUMN invoice_header_history.created_by IS '作成者';
COMMENT ON COLUMN invoice_header_history.created_program IS '作成プログラム';
COMMENT ON COLUMN invoice_header_history.updated_at IS '更新日時';
COMMENT ON COLUMN invoice_header_history.updated_by IS '更新者';
COMMENT ON COLUMN invoice_header_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN invoice_header_history.version IS '版';
CREATE INDEX invoice_header_history_key ON invoice_header_history (invoice_no);

-- EN-039 請求明細
CREATE TABLE invoice_detail (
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
  tax_rate numeric(4,1) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT invoice_detail_pk PRIMARY KEY (invoice_no, line_no),
  CONSTRAINT invoice_detail_invoice_no_fk FOREIGN KEY (invoice_no) REFERENCES invoice_header (invoice_no),
  CONSTRAINT invoice_detail_line_type_ck CHECK (line_type IN ('出荷', '消費', '返品')),
  CONSTRAINT invoice_detail_shipment_line_id_fk FOREIGN KEY (shipment_line_id) REFERENCES shipment_detail (shipment_line_id),
  CONSTRAINT invoice_detail_report_line_id_fk FOREIGN KEY (report_line_id) REFERENCES consumption_report_detail (report_line_id),
  CONSTRAINT invoice_detail_return_no_fk FOREIGN KEY (return_no) REFERENCES return (return_no),
  CONSTRAINT invoice_detail_institution_code_fk FOREIGN KEY (institution_code) REFERENCES medical_institution (institution_code),
  CONSTRAINT invoice_detail_product_code_fk FOREIGN KEY (product_code) REFERENCES product (product_code)
);
COMMENT ON TABLE invoice_detail IS '請求明細';
COMMENT ON COLUMN invoice_detail.invoice_no IS '請求書番号';
COMMENT ON COLUMN invoice_detail.line_no IS '明細番号';
COMMENT ON COLUMN invoice_detail.line_type IS '明細区分';
COMMENT ON COLUMN invoice_detail.shipment_line_id IS '出荷実績明細';
COMMENT ON COLUMN invoice_detail.report_line_id IS '消費報告明細';
COMMENT ON COLUMN invoice_detail.return_no IS '返品';
COMMENT ON COLUMN invoice_detail.institution_code IS '医療機関';
COMMENT ON COLUMN invoice_detail.sales_date IS '売上日';
COMMENT ON COLUMN invoice_detail.product_code IS '商品';
COMMENT ON COLUMN invoice_detail.lot_no IS 'ロット番号';
COMMENT ON COLUMN invoice_detail.quantity IS '数量';
COMMENT ON COLUMN invoice_detail.unit_price IS '単価';
COMMENT ON COLUMN invoice_detail.amount IS '金額';
COMMENT ON COLUMN invoice_detail.tax_code IS '税区分';
COMMENT ON COLUMN invoice_detail.tax_rate IS '税率';
COMMENT ON COLUMN invoice_detail.created_at IS '作成日時';
COMMENT ON COLUMN invoice_detail.created_by IS '作成者';
COMMENT ON COLUMN invoice_detail.created_program IS '作成プログラム';
COMMENT ON COLUMN invoice_detail.updated_at IS '更新日時';
COMMENT ON COLUMN invoice_detail.updated_by IS '更新者';
COMMENT ON COLUMN invoice_detail.updated_program IS '更新プログラム';
COMMENT ON COLUMN invoice_detail.version IS '版';

-- EN-040 請求税額
CREATE TABLE invoice_tax (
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
  CONSTRAINT invoice_tax_pk PRIMARY KEY (invoice_no, tax_code, tax_rate),
  CONSTRAINT invoice_tax_invoice_no_fk FOREIGN KEY (invoice_no) REFERENCES invoice_header (invoice_no)
);
COMMENT ON TABLE invoice_tax IS '請求税額';
COMMENT ON COLUMN invoice_tax.invoice_no IS '請求書番号';
COMMENT ON COLUMN invoice_tax.tax_code IS '税区分';
COMMENT ON COLUMN invoice_tax.tax_rate IS '税率';
COMMENT ON COLUMN invoice_tax.subtotal IS '税抜金額';
COMMENT ON COLUMN invoice_tax.tax_amount IS '消費税額';
COMMENT ON COLUMN invoice_tax.created_at IS '作成日時';
COMMENT ON COLUMN invoice_tax.created_by IS '作成者';
COMMENT ON COLUMN invoice_tax.created_program IS '作成プログラム';
COMMENT ON COLUMN invoice_tax.updated_at IS '更新日時';
COMMENT ON COLUMN invoice_tax.updated_by IS '更新者';
COMMENT ON COLUMN invoice_tax.updated_program IS '更新プログラム';
COMMENT ON COLUMN invoice_tax.version IS '版';

-- EN-041 売上仕訳
CREATE SEQUENCE sales_journal_journal_no_seq;
COMMENT ON SEQUENCE sales_journal_journal_no_seq IS '仕訳番号（SJ + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 SJ00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい（DC-170。会計システムの伝票番号〈IF-07〉に入る。誤りは取り消しの仕訳を足して直し、番号の並びは保つ））';
CREATE TABLE sales_journal (
  journal_no varchar(14) NOT NULL,
  invoice_no varchar(12) NOT NULL,
  journal_type varchar(32) NOT NULL,
  posting_date date NOT NULL,
  tax_code varchar(4) NOT NULL,
  tax_rate numeric(4,1) NOT NULL,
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
  CONSTRAINT sales_journal_pk PRIMARY KEY (journal_no),
  CONSTRAINT sales_journal_invoice_no_fk FOREIGN KEY (invoice_no) REFERENCES invoice_header (invoice_no),
  CONSTRAINT sales_journal_journal_type_ck CHECK (journal_type IN ('売上', '取り消し')),
  CONSTRAINT sales_journal_send_status_ck CHECK (send_status IN ('未送信', '送信済', '送信エラー', '送信中止')),
  CONSTRAINT sales_journal_send_stopped_by_fk FOREIGN KEY (send_stopped_by) REFERENCES app_user (user_id)
);
COMMENT ON TABLE sales_journal IS '売上仕訳';
COMMENT ON COLUMN sales_journal.journal_no IS '仕訳番号。シーケンス sales_journal_journal_no_seq から取る（SJ + 11 桁の数字（シーケンスの値を前ゼロで埋める。例 SJ00000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい（DC-170。会計システムの伝票番号〈IF-07〉に入る。誤りは取り消しの仕訳を足して直し、番号の並びは保つ））';
COMMENT ON COLUMN sales_journal.invoice_no IS '請求';
COMMENT ON COLUMN sales_journal.journal_type IS '仕訳区分';
COMMENT ON COLUMN sales_journal.posting_date IS '計上日';
COMMENT ON COLUMN sales_journal.tax_code IS '税区分';
COMMENT ON COLUMN sales_journal.tax_rate IS '税率';
COMMENT ON COLUMN sales_journal.subtotal IS '税抜金額';
COMMENT ON COLUMN sales_journal.tax_amount IS '消費税額';
COMMENT ON COLUMN sales_journal.send_status IS '送信状態';
COMMENT ON COLUMN sales_journal.sent_at IS '送信日時';
COMMENT ON COLUMN sales_journal.sent_file_name IS '送信ファイル名';
COMMENT ON COLUMN sales_journal.send_stop_reason IS '送信中止理由';
COMMENT ON COLUMN sales_journal.send_stopped_at IS '送信中止日時';
COMMENT ON COLUMN sales_journal.send_stopped_by IS '送信中止者';
COMMENT ON COLUMN sales_journal.created_at IS '作成日時';
COMMENT ON COLUMN sales_journal.created_by IS '作成者';
COMMENT ON COLUMN sales_journal.created_program IS '作成プログラム';
COMMENT ON COLUMN sales_journal.updated_at IS '更新日時';
COMMENT ON COLUMN sales_journal.updated_by IS '更新者';
COMMENT ON COLUMN sales_journal.updated_program IS '更新プログラム';
COMMENT ON COLUMN sales_journal.version IS '版';

-- EN-041 売上仕訳履歴（履歴テーブル）
CREATE TABLE sales_journal_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  journal_no varchar(14) NOT NULL,
  invoice_no varchar(12) NOT NULL,
  journal_type varchar(32) NOT NULL,
  posting_date date NOT NULL,
  tax_code varchar(4) NOT NULL,
  tax_rate numeric(4,1) NOT NULL,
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
  CONSTRAINT sales_journal_history_pk PRIMARY KEY (history_no),
  CONSTRAINT sales_journal_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT sales_journal_history_journal_type_ck CHECK (journal_type IN ('売上', '取り消し')),
  CONSTRAINT sales_journal_history_send_status_ck CHECK (send_status IN ('未送信', '送信済', '送信エラー', '送信中止'))
);
COMMENT ON TABLE sales_journal_history IS '売上仕訳履歴';
COMMENT ON COLUMN sales_journal_history.history_no IS '履歴番号';
COMMENT ON COLUMN sales_journal_history.operation IS '操作';
COMMENT ON COLUMN sales_journal_history.journal_no IS '仕訳番号';
COMMENT ON COLUMN sales_journal_history.invoice_no IS '請求';
COMMENT ON COLUMN sales_journal_history.journal_type IS '仕訳区分';
COMMENT ON COLUMN sales_journal_history.posting_date IS '計上日';
COMMENT ON COLUMN sales_journal_history.tax_code IS '税区分';
COMMENT ON COLUMN sales_journal_history.tax_rate IS '税率';
COMMENT ON COLUMN sales_journal_history.subtotal IS '税抜金額';
COMMENT ON COLUMN sales_journal_history.tax_amount IS '消費税額';
COMMENT ON COLUMN sales_journal_history.send_status IS '送信状態';
COMMENT ON COLUMN sales_journal_history.sent_at IS '送信日時';
COMMENT ON COLUMN sales_journal_history.sent_file_name IS '送信ファイル名';
COMMENT ON COLUMN sales_journal_history.send_stop_reason IS '送信中止理由';
COMMENT ON COLUMN sales_journal_history.send_stopped_at IS '送信中止日時';
COMMENT ON COLUMN sales_journal_history.send_stopped_by IS '送信中止者';
COMMENT ON COLUMN sales_journal_history.created_at IS '作成日時';
COMMENT ON COLUMN sales_journal_history.created_by IS '作成者';
COMMENT ON COLUMN sales_journal_history.created_program IS '作成プログラム';
COMMENT ON COLUMN sales_journal_history.updated_at IS '更新日時';
COMMENT ON COLUMN sales_journal_history.updated_by IS '更新者';
COMMENT ON COLUMN sales_journal_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN sales_journal_history.version IS '版';
CREATE INDEX sales_journal_history_key ON sales_journal_history (journal_no);

-- EN-042 入金
CREATE SEQUENCE receipt_receipt_no_seq;
COMMENT ON SEQUENCE receipt_receipt_no_seq IS '入金番号（RC + 10 桁の数字（シーケンスの値を前ゼロで埋める。例 RC0000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい（銀行の番号は銀行取引番号に持つ））';
CREATE TABLE receipt (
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
  CONSTRAINT receipt_pk PRIMARY KEY (receipt_no),
  CONSTRAINT receipt_billing_code_fk FOREIGN KEY (billing_code) REFERENCES billing_party (billing_code),
  CONSTRAINT receipt_bank_ref_uq UNIQUE (bank_ref),
  CONSTRAINT receipt_allocation_status_ck CHECK (allocation_status IN ('未消込', '一部消込', '消込済'))
);
COMMENT ON TABLE receipt IS '入金';
COMMENT ON COLUMN receipt.receipt_no IS '入金番号。シーケンス receipt_receipt_no_seq から取る（RC + 10 桁の数字（シーケンスの値を前ゼロで埋める。例 RC0000000001）。年を含まず、年で 1 に戻さない。欠番が出てよい（銀行の番号は銀行取引番号に持つ））';
COMMENT ON COLUMN receipt.receipt_date IS '入金日';
COMMENT ON COLUMN receipt.amount IS '入金額';
COMMENT ON COLUMN receipt.payer_name IS '振込依頼人名';
COMMENT ON COLUMN receipt.memo IS '摘要';
COMMENT ON COLUMN receipt.billing_code IS '請求先';
COMMENT ON COLUMN receipt.bank_ref IS '銀行取引番号';
COMMENT ON COLUMN receipt.file_name IS '取込ファイル名';
COMMENT ON COLUMN receipt.allocated_amount IS '消込済金額';
COMMENT ON COLUMN receipt.allocation_status IS '消込状態';
COMMENT ON COLUMN receipt.created_at IS '作成日時';
COMMENT ON COLUMN receipt.created_by IS '作成者';
COMMENT ON COLUMN receipt.created_program IS '作成プログラム';
COMMENT ON COLUMN receipt.updated_at IS '更新日時';
COMMENT ON COLUMN receipt.updated_by IS '更新者';
COMMENT ON COLUMN receipt.updated_program IS '更新プログラム';
COMMENT ON COLUMN receipt.version IS '版';

-- EN-042 入金履歴（履歴テーブル）
CREATE TABLE receipt_history (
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
  CONSTRAINT receipt_history_pk PRIMARY KEY (history_no),
  CONSTRAINT receipt_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT receipt_history_allocation_status_ck CHECK (allocation_status IN ('未消込', '一部消込', '消込済'))
);
COMMENT ON TABLE receipt_history IS '入金履歴';
COMMENT ON COLUMN receipt_history.history_no IS '履歴番号';
COMMENT ON COLUMN receipt_history.operation IS '操作';
COMMENT ON COLUMN receipt_history.receipt_no IS '入金番号';
COMMENT ON COLUMN receipt_history.receipt_date IS '入金日';
COMMENT ON COLUMN receipt_history.amount IS '入金額';
COMMENT ON COLUMN receipt_history.payer_name IS '振込依頼人名';
COMMENT ON COLUMN receipt_history.memo IS '摘要';
COMMENT ON COLUMN receipt_history.billing_code IS '請求先';
COMMENT ON COLUMN receipt_history.bank_ref IS '銀行取引番号';
COMMENT ON COLUMN receipt_history.file_name IS '取込ファイル名';
COMMENT ON COLUMN receipt_history.allocated_amount IS '消込済金額';
COMMENT ON COLUMN receipt_history.allocation_status IS '消込状態';
COMMENT ON COLUMN receipt_history.created_at IS '作成日時';
COMMENT ON COLUMN receipt_history.created_by IS '作成者';
COMMENT ON COLUMN receipt_history.created_program IS '作成プログラム';
COMMENT ON COLUMN receipt_history.updated_at IS '更新日時';
COMMENT ON COLUMN receipt_history.updated_by IS '更新者';
COMMENT ON COLUMN receipt_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN receipt_history.version IS '版';
CREATE INDEX receipt_history_key ON receipt_history (receipt_no);

-- EN-043 消込
CREATE SEQUENCE receipt_allocation_allocation_no_seq;
COMMENT ON SEQUENCE receipt_allocation_allocation_no_seq IS '消込番号';
CREATE TABLE receipt_allocation (
  allocation_no bigint NOT NULL DEFAULT nextval('receipt_allocation_allocation_no_seq'),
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
  CONSTRAINT receipt_allocation_pk PRIMARY KEY (allocation_no),
  CONSTRAINT receipt_allocation_receipt_no_fk FOREIGN KEY (receipt_no) REFERENCES receipt (receipt_no),
  CONSTRAINT receipt_allocation_invoice_no_fk FOREIGN KEY (invoice_no) REFERENCES invoice_header (invoice_no),
  CONSTRAINT receipt_allocation_method_ck CHECK (method IN ('自動', '手動')),
  CONSTRAINT receipt_allocation_status_ck CHECK (status IN ('有効', '取り消し'))
);
COMMENT ON TABLE receipt_allocation IS '消込';
COMMENT ON COLUMN receipt_allocation.allocation_no IS '消込番号。シーケンス receipt_allocation_allocation_no_seq から取る';
COMMENT ON COLUMN receipt_allocation.receipt_no IS '入金';
COMMENT ON COLUMN receipt_allocation.invoice_no IS '請求';
COMMENT ON COLUMN receipt_allocation.amount IS '消込額';
COMMENT ON COLUMN receipt_allocation.allocated_on IS '消込日';
COMMENT ON COLUMN receipt_allocation.method IS '消込方法';
COMMENT ON COLUMN receipt_allocation.status IS '状態';
COMMENT ON COLUMN receipt_allocation.created_at IS '作成日時';
COMMENT ON COLUMN receipt_allocation.created_by IS '作成者';
COMMENT ON COLUMN receipt_allocation.created_program IS '作成プログラム';
COMMENT ON COLUMN receipt_allocation.updated_at IS '更新日時';
COMMENT ON COLUMN receipt_allocation.updated_by IS '更新者';
COMMENT ON COLUMN receipt_allocation.updated_program IS '更新プログラム';
COMMENT ON COLUMN receipt_allocation.version IS '版';

-- EN-043 消込履歴（履歴テーブル）
CREATE TABLE receipt_allocation_history (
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
  CONSTRAINT receipt_allocation_history_pk PRIMARY KEY (history_no),
  CONSTRAINT receipt_allocation_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT receipt_allocation_history_method_ck CHECK (method IN ('自動', '手動')),
  CONSTRAINT receipt_allocation_history_status_ck CHECK (status IN ('有効', '取り消し'))
);
COMMENT ON TABLE receipt_allocation_history IS '消込履歴';
COMMENT ON COLUMN receipt_allocation_history.history_no IS '履歴番号';
COMMENT ON COLUMN receipt_allocation_history.operation IS '操作';
COMMENT ON COLUMN receipt_allocation_history.allocation_no IS '消込番号';
COMMENT ON COLUMN receipt_allocation_history.receipt_no IS '入金';
COMMENT ON COLUMN receipt_allocation_history.invoice_no IS '請求';
COMMENT ON COLUMN receipt_allocation_history.amount IS '消込額';
COMMENT ON COLUMN receipt_allocation_history.allocated_on IS '消込日';
COMMENT ON COLUMN receipt_allocation_history.method IS '消込方法';
COMMENT ON COLUMN receipt_allocation_history.status IS '状態';
COMMENT ON COLUMN receipt_allocation_history.created_at IS '作成日時';
COMMENT ON COLUMN receipt_allocation_history.created_by IS '作成者';
COMMENT ON COLUMN receipt_allocation_history.created_program IS '作成プログラム';
COMMENT ON COLUMN receipt_allocation_history.updated_at IS '更新日時';
COMMENT ON COLUMN receipt_allocation_history.updated_by IS '更新者';
COMMENT ON COLUMN receipt_allocation_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN receipt_allocation_history.version IS '版';
CREATE INDEX receipt_allocation_history_key ON receipt_allocation_history (allocation_no);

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
CREATE TABLE center_operating_day (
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
  CONSTRAINT center_operating_day_pk PRIMARY KEY (center_code, calendar_date),
  CONSTRAINT center_operating_day_center_code_fk FOREIGN KEY (center_code) REFERENCES distribution_center (center_code)
);
COMMENT ON TABLE center_operating_day IS 'センター稼働日';
COMMENT ON COLUMN center_operating_day.center_code IS '物流センター';
COMMENT ON COLUMN center_operating_day.calendar_date IS '日付';
COMMENT ON COLUMN center_operating_day.is_operating IS '稼働';
COMMENT ON COLUMN center_operating_day.created_at IS '作成日時';
COMMENT ON COLUMN center_operating_day.created_by IS '作成者';
COMMENT ON COLUMN center_operating_day.created_program IS '作成プログラム';
COMMENT ON COLUMN center_operating_day.updated_at IS '更新日時';
COMMENT ON COLUMN center_operating_day.updated_by IS '更新者';
COMMENT ON COLUMN center_operating_day.updated_program IS '更新プログラム';
COMMENT ON COLUMN center_operating_day.version IS '版';

-- EN-045 センター稼働日履歴（履歴テーブル）
CREATE TABLE center_operating_day_history (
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
  CONSTRAINT center_operating_day_history_pk PRIMARY KEY (history_no),
  CONSTRAINT center_operating_day_history_operation_ck CHECK (operation IN ('登録', '更新', '削除'))
);
COMMENT ON TABLE center_operating_day_history IS 'センター稼働日履歴';
COMMENT ON COLUMN center_operating_day_history.history_no IS '履歴番号';
COMMENT ON COLUMN center_operating_day_history.operation IS '操作';
COMMENT ON COLUMN center_operating_day_history.center_code IS '物流センター';
COMMENT ON COLUMN center_operating_day_history.calendar_date IS '日付';
COMMENT ON COLUMN center_operating_day_history.is_operating IS '稼働';
COMMENT ON COLUMN center_operating_day_history.created_at IS '作成日時';
COMMENT ON COLUMN center_operating_day_history.created_by IS '作成者';
COMMENT ON COLUMN center_operating_day_history.created_program IS '作成プログラム';
COMMENT ON COLUMN center_operating_day_history.updated_at IS '更新日時';
COMMENT ON COLUMN center_operating_day_history.updated_by IS '更新者';
COMMENT ON COLUMN center_operating_day_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN center_operating_day_history.version IS '版';
CREATE INDEX center_operating_day_history_key ON center_operating_day_history (center_code, calendar_date);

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
  CONSTRAINT outbound_queue_status_ck CHECK (status IN ('待ち', '送信中', '済', '失敗', '送信中止'))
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
CREATE TABLE session (
  session_hash varchar(64) NOT NULL,
  user_id varchar(36) NOT NULL,
  started_at timestamptz NOT NULL,
  last_accessed_at timestamptz NOT NULL,
  expires_at timestamptz NOT NULL,
  password_change_required boolean NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT session_pk PRIMARY KEY (session_hash),
  CONSTRAINT session_user_id_fk FOREIGN KEY (user_id) REFERENCES app_user (user_id)
);
COMMENT ON TABLE session IS 'セッション';
COMMENT ON COLUMN session.session_hash IS 'セッション ID ハッシュ';
COMMENT ON COLUMN session.user_id IS '利用者';
COMMENT ON COLUMN session.started_at IS '開始時刻';
COMMENT ON COLUMN session.last_accessed_at IS '最終操作時刻';
COMMENT ON COLUMN session.expires_at IS '期限';
COMMENT ON COLUMN session.password_change_required IS '仮パスワード変更要否';
COMMENT ON COLUMN session.created_at IS '作成日時';
COMMENT ON COLUMN session.created_by IS '作成者';
COMMENT ON COLUMN session.created_program IS '作成プログラム';
COMMENT ON COLUMN session.updated_at IS '更新日時';
COMMENT ON COLUMN session.updated_by IS '更新者';
COMMENT ON COLUMN session.updated_program IS '更新プログラム';
COMMENT ON COLUMN session.version IS '版';

-- EN-049 受付記録
CREATE TABLE idempotency_log (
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
  CONSTRAINT idempotency_log_pk PRIMARY KEY (idempotency_key, user_id, api_id),
  CONSTRAINT idempotency_log_user_id_fk FOREIGN KEY (user_id) REFERENCES app_user (user_id),
  CONSTRAINT idempotency_log_record_status_ck CHECK (record_status IN ('処理中', '済'))
);
COMMENT ON TABLE idempotency_log IS '受付記録';
COMMENT ON COLUMN idempotency_log.idempotency_key IS '受付番号';
COMMENT ON COLUMN idempotency_log.user_id IS '利用者';
COMMENT ON COLUMN idempotency_log.api_id IS 'API ID';
COMMENT ON COLUMN idempotency_log.request_hash IS '要求ハッシュ';
COMMENT ON COLUMN idempotency_log.record_status IS '受付状態';
COMMENT ON COLUMN idempotency_log.response_status IS '応答コード';
COMMENT ON COLUMN idempotency_log.response_body IS '応答本文';
COMMENT ON COLUMN idempotency_log.received_at IS '受付日時';
COMMENT ON COLUMN idempotency_log.expires_at IS '期限';
COMMENT ON COLUMN idempotency_log.created_at IS '作成日時';
COMMENT ON COLUMN idempotency_log.created_by IS '作成者';
COMMENT ON COLUMN idempotency_log.created_program IS '作成プログラム';
COMMENT ON COLUMN idempotency_log.updated_at IS '更新日時';
COMMENT ON COLUMN idempotency_log.updated_by IS '更新者';
COMMENT ON COLUMN idempotency_log.updated_program IS '更新プログラム';
COMMENT ON COLUMN idempotency_log.version IS '版';

-- EN-050 採番
CREATE TABLE number_sequence (
  number_type varchar(64) NOT NULL,
  next_value bigint NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT number_sequence_pk PRIMARY KEY (number_type)
);
COMMENT ON TABLE number_sequence IS '採番';
COMMENT ON COLUMN number_sequence.number_type IS '番号種類';
COMMENT ON COLUMN number_sequence.next_value IS '次番号';
COMMENT ON COLUMN number_sequence.created_at IS '作成日時';
COMMENT ON COLUMN number_sequence.created_by IS '作成者';
COMMENT ON COLUMN number_sequence.created_program IS '作成プログラム';
COMMENT ON COLUMN number_sequence.updated_at IS '更新日時';
COMMENT ON COLUMN number_sequence.updated_by IS '更新者';
COMMENT ON COLUMN number_sequence.updated_program IS '更新プログラム';
COMMENT ON COLUMN number_sequence.version IS '版';

-- EN-051 ジョブ記録
CREATE SEQUENCE job_log_job_run_id_seq;
COMMENT ON SEQUENCE job_log_job_run_id_seq IS 'ジョブ記録番号';
CREATE TABLE job_log (
  job_run_id bigint NOT NULL DEFAULT nextval('job_log_job_run_id_seq'),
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
  CONSTRAINT job_log_pk PRIMARY KEY (job_run_id),
  CONSTRAINT job_log_trigger_type_ck CHECK (trigger_type IN ('定時', '手動')),
  CONSTRAINT job_log_started_by_fk FOREIGN KEY (started_by) REFERENCES app_user (user_id),
  CONSTRAINT job_log_run_status_ck CHECK (run_status IN ('実行中', '正常終了', '異常終了', '見送り'))
);
COMMENT ON TABLE job_log IS 'ジョブ記録';
COMMENT ON COLUMN job_log.job_run_id IS 'ジョブ記録番号。シーケンス job_log_job_run_id_seq から取る';
COMMENT ON COLUMN job_log.job_id IS 'ジョブ ID';
COMMENT ON COLUMN job_log.trigger_type IS '起動区分';
COMMENT ON COLUMN job_log.started_by IS '起動者';
COMMENT ON COLUMN job_log.started_at IS '開始日時';
COMMENT ON COLUMN job_log.finished_at IS '終了日時';
COMMENT ON COLUMN job_log.run_status IS '実行状態';
COMMENT ON COLUMN job_log.processed_count IS '処理件数';
COMMENT ON COLUMN job_log.result_detail IS '結果内容';
COMMENT ON COLUMN job_log.created_at IS '作成日時';
COMMENT ON COLUMN job_log.created_by IS '作成者';
COMMENT ON COLUMN job_log.created_program IS '作成プログラム';
COMMENT ON COLUMN job_log.updated_at IS '更新日時';
COMMENT ON COLUMN job_log.updated_by IS '更新者';
COMMENT ON COLUMN job_log.updated_program IS '更新プログラム';
COMMENT ON COLUMN job_log.version IS '版';

-- EN-052 請求書発行元設定
CREATE TABLE invoice_issuer (
  setting_no integer NOT NULL,
  issuer_name varchar(100) NOT NULL,
  postal_code varchar(8) NOT NULL,
  address varchar(200) NOT NULL,
  phone_no varchar(20) NOT NULL,
  registration_no varchar(14) NOT NULL,
  bank_name varchar(60) NOT NULL,
  bank_branch_name varchar(60) NOT NULL,
  deposit_type varchar(32) NOT NULL,
  account_no varchar(8) NOT NULL,
  account_holder varchar(100) NOT NULL,
  payment_due_months integer NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT invoice_issuer_pk PRIMARY KEY (setting_no),
  CONSTRAINT invoice_issuer_deposit_type_ck CHECK (deposit_type IN ('普通', '当座'))
);
COMMENT ON TABLE invoice_issuer IS '請求書発行元設定';
COMMENT ON COLUMN invoice_issuer.setting_no IS '設定番号';
COMMENT ON COLUMN invoice_issuer.issuer_name IS '発行元名';
COMMENT ON COLUMN invoice_issuer.postal_code IS '郵便番号';
COMMENT ON COLUMN invoice_issuer.address IS '住所';
COMMENT ON COLUMN invoice_issuer.phone_no IS '電話番号';
COMMENT ON COLUMN invoice_issuer.registration_no IS '適格請求書登録番号';
COMMENT ON COLUMN invoice_issuer.bank_name IS '振込先銀行名';
COMMENT ON COLUMN invoice_issuer.bank_branch_name IS '振込先支店名';
COMMENT ON COLUMN invoice_issuer.deposit_type IS '預金種別';
COMMENT ON COLUMN invoice_issuer.account_no IS '口座番号';
COMMENT ON COLUMN invoice_issuer.account_holder IS '口座名義';
COMMENT ON COLUMN invoice_issuer.payment_due_months IS '支払期限月数';
COMMENT ON COLUMN invoice_issuer.created_at IS '作成日時';
COMMENT ON COLUMN invoice_issuer.created_by IS '作成者';
COMMENT ON COLUMN invoice_issuer.created_program IS '作成プログラム';
COMMENT ON COLUMN invoice_issuer.updated_at IS '更新日時';
COMMENT ON COLUMN invoice_issuer.updated_by IS '更新者';
COMMENT ON COLUMN invoice_issuer.updated_program IS '更新プログラム';
COMMENT ON COLUMN invoice_issuer.version IS '版';

-- EN-052 請求書発行元設定履歴（履歴テーブル）
CREATE TABLE invoice_issuer_history (
  history_no bigint GENERATED ALWAYS AS IDENTITY,
  operation varchar(32) NOT NULL,
  setting_no integer NOT NULL,
  issuer_name varchar(100) NOT NULL,
  postal_code varchar(8) NOT NULL,
  address varchar(200) NOT NULL,
  phone_no varchar(20) NOT NULL,
  registration_no varchar(14) NOT NULL,
  bank_name varchar(60) NOT NULL,
  bank_branch_name varchar(60) NOT NULL,
  deposit_type varchar(32) NOT NULL,
  account_no varchar(8) NOT NULL,
  account_holder varchar(100) NOT NULL,
  payment_due_months integer NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  created_by varchar(36) NOT NULL,
  created_program varchar(64) NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  updated_by varchar(36) NOT NULL,
  updated_program varchar(64) NOT NULL,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT invoice_issuer_history_pk PRIMARY KEY (history_no),
  CONSTRAINT invoice_issuer_history_operation_ck CHECK (operation IN ('登録', '更新', '削除')),
  CONSTRAINT invoice_issuer_history_deposit_type_ck CHECK (deposit_type IN ('普通', '当座'))
);
COMMENT ON TABLE invoice_issuer_history IS '請求書発行元設定履歴';
COMMENT ON COLUMN invoice_issuer_history.history_no IS '履歴番号';
COMMENT ON COLUMN invoice_issuer_history.operation IS '操作';
COMMENT ON COLUMN invoice_issuer_history.setting_no IS '設定番号';
COMMENT ON COLUMN invoice_issuer_history.issuer_name IS '発行元名';
COMMENT ON COLUMN invoice_issuer_history.postal_code IS '郵便番号';
COMMENT ON COLUMN invoice_issuer_history.address IS '住所';
COMMENT ON COLUMN invoice_issuer_history.phone_no IS '電話番号';
COMMENT ON COLUMN invoice_issuer_history.registration_no IS '適格請求書登録番号';
COMMENT ON COLUMN invoice_issuer_history.bank_name IS '振込先銀行名';
COMMENT ON COLUMN invoice_issuer_history.bank_branch_name IS '振込先支店名';
COMMENT ON COLUMN invoice_issuer_history.deposit_type IS '預金種別';
COMMENT ON COLUMN invoice_issuer_history.account_no IS '口座番号';
COMMENT ON COLUMN invoice_issuer_history.account_holder IS '口座名義';
COMMENT ON COLUMN invoice_issuer_history.payment_due_months IS '支払期限月数';
COMMENT ON COLUMN invoice_issuer_history.created_at IS '作成日時';
COMMENT ON COLUMN invoice_issuer_history.created_by IS '作成者';
COMMENT ON COLUMN invoice_issuer_history.created_program IS '作成プログラム';
COMMENT ON COLUMN invoice_issuer_history.updated_at IS '更新日時';
COMMENT ON COLUMN invoice_issuer_history.updated_by IS '更新者';
COMMENT ON COLUMN invoice_issuer_history.updated_program IS '更新プログラム';
COMMENT ON COLUMN invoice_issuer_history.version IS '版';
CREATE INDEX invoice_issuer_history_key ON invoice_issuer_history (setting_no);
