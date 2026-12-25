-- 権限の文（DC-190・DC-191）。表を作る文（db/schema.sql）の後に app_owner で流す。何度流してもよい。
-- db/ は生成物なので、権限はここにだけ書く。
\set ON_ERROR_STOP on
BEGIN;
-- アプリ用: 読み書き。表の作り替えと TRUNCATE はできない
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app;

-- 操作記録（EN-007）: アプリは足すと読むだけ
REVOKE UPDATE, DELETE ON TABLE operation_log FROM app;

-- 操作記録の削除だけの利用者（BT-14）: 操作記録を読むと消すだけ
GRANT SELECT, DELETE ON TABLE operation_log TO app_purge;
COMMIT;
