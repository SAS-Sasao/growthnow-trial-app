-- 手元の開発用の架空の利用者を入れる。docker/seed-users.sh から流す（APP_ENV=local のときだけ）。何度流してもよい。
-- login_id は docker/local-users.csv.example と同じ値。役割（利用者役割）は入れない（docker/README.md）。
\set ON_ERROR_STOP on
BEGIN;
INSERT INTO sales_office (office_code, office_name, office_type, created_by, created_program, updated_by, updated_program)
VALUES ('L001', '手元の開発用の営業所', '営業所', 'seed', 'seed-local-users', 'seed', 'seed-local-users')
ON CONFLICT DO NOTHING;

INSERT INTO employee (employee_no, employee_name, office_code, employment_status, created_by, created_program, updated_by, updated_program)
VALUES ('LOCAL-E01', '架空 社員一', 'L001', '在籍', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('LOCAL-E02', '架空 社員二', 'L001', '在籍', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('LOCAL-E03', '架空 社員三', 'L001', '在籍', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('LOCAL-E04', '架空 社員四', 'L001', '在籍', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('LOCAL-E05', '架空 社員五', 'L001', '在籍', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('LOCAL-E06', '架空 社員六', 'L001', '在籍', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('LOCAL-E07', '架空 社員七', 'L001', '在籍', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('LOCAL-E08', '架空 社員八', 'L001', '在籍', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('LOCAL-E09', '架空 社員九', 'L001', '在籍', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('LOCAL-E10', '架空 社員十', 'L001', '在籍', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('LOCAL-E11', '架空 社員十一', 'L001', '在籍', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('LOCAL-E12', '架空 社員十二', 'L001', '在籍', 'seed', 'seed-local-users', 'seed', 'seed-local-users')
ON CONFLICT DO NOTHING;

INSERT INTO billing_party (billing_code, billing_name, billing_type, postal_code, address, created_by, created_program, updated_by, updated_program)
VALUES ('LOCALB01', '架空の請求先（手元の開発用）', '医療機関ごと', '000-0000', '架空の住所', 'seed', 'seed-local-users', 'seed', 'seed-local-users')
ON CONFLICT DO NOTHING;

INSERT INTO medical_institution (institution_code, institution_name, institution_type, billing_code, office_code, closing_day_type,
  invoice_mail_required, lot_on_invoice, consignment_enabled, web_order_enabled, edi_enabled, trade_status,
  created_by, created_program, updated_by, updated_program)
VALUES ('LOCAL001', '架空の病院（手元の開発用）', '病院', 'LOCALB01', 'L001', '月末', false, false, false, true, false, '取引中',
  'seed', 'seed-local-users', 'seed', 'seed-local-users')
ON CONFLICT DO NOTHING;

INSERT INTO medical_institution_contact (contact_no, institution_code, contact_name, email, invoice_recipient, contact_status, created_by, created_program, updated_by, updated_program)
VALUES ('LOCAL-C01', 'LOCAL001', '架空 担当一', 'local-contact01@example.com', false, '担当中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('LOCAL-C02', 'LOCAL001', '架空 担当二', 'local-contact02@example.com', false, '担当中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('LOCAL-C03', 'LOCAL001', '架空 担当三', 'local-contact03@example.com', true, '担当中', 'seed', 'seed-local-users', 'seed', 'seed-local-users')
ON CONFLICT DO NOTHING;

INSERT INTO app_user (user_id, user_type, employee_no, contact_no, login_id, mfa_required, user_status, created_by, created_program, updated_by, updated_program)
VALUES ('local-user-01', '社員', 'LOCAL-E01', NULL, 'local-staff01@example.com', false, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-02', '社員', 'LOCAL-E02', NULL, 'local-staff02@example.com', false, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-03', '医療機関担当者', NULL, 'LOCAL-C01', 'local-contact01@example.com', true, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-04', '社員', 'LOCAL-E03', NULL, 'local-staff03@example.com', false, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-05', '社員', 'LOCAL-E04', NULL, 'local-staff04@example.com', false, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-06', '社員', 'LOCAL-E05', NULL, 'local-staff05@example.com', false, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-07', '社員', 'LOCAL-E06', NULL, 'local-staff06@example.com', false, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-08', '社員', 'LOCAL-E07', NULL, 'local-staff07@example.com', false, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-09', '社員', 'LOCAL-E08', NULL, 'local-staff08@example.com', false, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-10', '社員', 'LOCAL-E09', NULL, 'local-staff09@example.com', false, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-11', '社員', 'LOCAL-E10', NULL, 'local-staff10@example.com', false, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-12', '社員', 'LOCAL-E11', NULL, 'local-staff11@example.com', false, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-13', '社員', 'LOCAL-E12', NULL, 'local-staff12@example.com', false, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-14', '医療機関担当者', NULL, 'LOCAL-C02', 'local-contact02@example.com', true, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users'),
       ('local-user-15', '医療機関担当者', NULL, 'LOCAL-C03', 'local-contact03@example.com', true, '利用中', 'seed', 'seed-local-users', 'seed', 'seed-local-users')
ON CONFLICT DO NOTHING;
COMMIT;

SELECT login_id, user_type, user_status FROM app_user WHERE created_program = 'seed-local-users' ORDER BY user_id;
