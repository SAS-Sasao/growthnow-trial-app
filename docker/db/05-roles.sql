-- 手元の DB の利用者 3 つ（DC-190・DC-197。名前は方式設計とモジュール構成 MD-30）。
-- docker/db/10-init.sh が、空の DB を作るときに管理者で 1 回流す。パスワードは環境の変数から読む（ファイルに書かない）。
\set ON_ERROR_STOP on
\getenv app_pw DB_APP_PASSWORD
\getenv owner_pw DB_OWNER_PASSWORD
\getenv purge_pw DB_PURGE_PASSWORD

CREATE ROLE app LOGIN PASSWORD :'app_pw';
CREATE ROLE app_owner LOGIN PASSWORD :'owner_pw';
CREATE ROLE app_purge LOGIN PASSWORD :'purge_pw';

-- 表は app_owner が持つ。app と app_purge は表を作れない
ALTER SCHEMA public OWNER TO app_owner;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO app, app_purge;
