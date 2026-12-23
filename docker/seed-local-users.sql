-- 手元の開発用の架空の利用者を入れる。docker/seed-users.sh から流す（APP_ENV=local のときだけ）。何度流してもよい。
-- login_id は docker/local-users.csv.example と同じ値。役割（利用者役割）は入れない（docker/README.md）。
\set ON_ERROR_STOP on
-- 表の物理名は改名の前後のどちらでも流せるようにする（DC-097）
SELECT CASE WHEN to_regclass('public.sales_office') IS NULL THEN 'sales_offices' ELSE 'sales_office' END AS t_office,
       CASE WHEN to_regclass('public.employee') IS NULL THEN 'employees' ELSE 'employee' END AS t_employee,
       CASE WHEN to_regclass('public.billing_party') IS NULL THEN 'billing_parties' ELSE 'billing_party' END AS t_billing,
       CASE WHEN to_regclass('public.medical_institution') IS NULL THEN 'medical_institutions' ELSE 'medical_institution' END AS t_institution,
       CASE WHEN to_regclass('public.medical_institution_contact') IS NULL THEN 'institution_contacts' ELSE 'medical_institution_contact' END AS t_contact,
       CASE WHEN to_regclass('public.app_user') IS NULL THEN 'users' ELSE 'app_user' END AS t_user
\gset

BEGIN;
INSERT INTO :"t_office" (office_code, office_name, office_type, created_by, created_program, updated_by, updated_program)
VALUES ('L001', '手元の開発用の営業所', '営業所', 'seed', 'seed-local-users', 'seed', 'seed-local-users')
ON CONFLICT DO NOTHING;

INSERT INTO :"t_employee" (employee_no, employee_name, office_code, employment_status, created_by, created_program, updated_by, updated_program)
VALUES ('LOCAL-E01', '架空 社員一', 'L001', '在籍', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('LOCAL-E02', '架空 社員二', 'L001', '在籍', 'seed', 'seed-local-users', 'seed', 'seed-local-users')
ON CONFLICT DO NOTHING;

INSERT INTO :"t_billing" (billing_code, billing_name, billing_type, postal_code, address, created_by, created_program, updated_by, updated_program)
VALUES ('LOCALB01', '架空の請求先（手元の開発用）', '医療機関ごと', '000-0000', '架空の住所', 'seed', 'seed-local-users', 'seed', 'seed-local-users')
ON CONFLICT DO NOTHING;

INSERT INTO :"t_institution" (institution_code, institution_name, institution_type, billing_code, office_code, closing_day_type,
  invoice_mail_required, lot_on_invoice, consignment_enabled, web_order_enabled, edi_enabled, trade_status,
  created_by, created_program, updated_by, updated_program)
VALUES ('LOCAL001', '架空の病院（手元の開発用）', '病院', 'LOCALB01', 'L001', '月末', false, false, false, true, false, '取引中',
  'seed', 'seed-local-users', 'seed', 'seed-local-users')
ON CONFLICT DO NOTHING;

INSERT INTO :"t_contact" (contact_no, institution_code, contact_name, email, invoice_recipient, contact_status, created_by, created_program, updated_by, updated_program)
VALUES ('LOCAL-C01', 'LOCAL001', '架空 担当一', 'local-contact01@example.com', false, '担当中', 'seed', 'seed-local-users', 'seed', 'seed-local-users')
ON CONFLICT DO NOTHING;

INSERT INTO :"t_user" (user_id, user_type, employee_no, contact_no, login_id, mfa_required, user_status, created_by, created_program, updated_by, updated_program)
VALUES ('local-user-01', '社員', 'LOCAL-E01', NULL, 'local-staff01@example.com', false, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-02', '社員', 'LOCAL-E02', NULL, 'local-staff02@example.com', false, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-03', '医療機関担当者', NULL, 'LOCAL-C01', 'local-contact01@example.com', true, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users')
ON CONFLICT DO NOTHING;
COMMIT;

SELECT login_id, user_type, user_status FROM :"t_user" WHERE created_program = 'seed-local-users' ORDER BY user_id;
