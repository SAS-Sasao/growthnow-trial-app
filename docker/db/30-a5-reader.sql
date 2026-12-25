-- DB を見るだけの利用者 a5_reader（A5:SQL などの道具から手元の DB を見るため。docker/README.md の「A5:SQL で見る」）。
-- 手元（APP_ENV=local）のときだけ作る。ほかの環境では何もしない。管理者（postgres）で流す。何度流してもよい。
-- 空の DB を作るときは docker/db/10-init.sh が権限の文（20-grants.sql）の後に流す。今ある DB には docker/a5-reader.sh で流す。
-- パスワードは環境の変数 DB_A5_READER_PASSWORD から読む（ファイルに書かない。空なら止める）。
-- アプリの利用者（app_user）には足さない。DB の利用者だけ。
\set ON_ERROR_STOP on
-- 環境の変数が無いときの値（\getenv は変数が無ければ psql の変数を変えない）
\set app_env ''
\set a5_pw ''
\getenv app_env APP_ENV
\getenv a5_pw DB_A5_READER_PASSWORD
SELECT coalesce(:'app_env', '') = 'local' AS is_local \gset
\if :is_local
SELECT coalesce(:'a5_pw', '') <> '' AS has_pw \gset
\if :has_pw
\else
\echo 'DB_A5_READER_PASSWORD が空。.env に手元だけで使う値を入れる'
SELECT 1/0;
\endif

BEGIN;
SELECT NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'a5_reader') AS new_role \gset
\if :new_role
CREATE ROLE a5_reader LOGIN PASSWORD :'a5_pw';
\else
ALTER ROLE a5_reader LOGIN PASSWORD :'a5_pw';
\endif
-- 書けない: 既定で読むだけの取引にする（GRANT が SELECT だけなのに重ねる）
ALTER ROLE a5_reader SET default_transaction_read_only = on;
ALTER ROLE a5_reader NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;

SELECT current_database() AS dbname \gset
GRANT CONNECT ON DATABASE :"dbname" TO a5_reader;
GRANT USAGE ON SCHEMA public TO a5_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO a5_reader;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO a5_reader;
-- 後から作る表も読めるようにする（表は app_owner が作る）
ALTER DEFAULT PRIVILEGES FOR ROLE app_owner IN SCHEMA public GRANT SELECT ON TABLES TO a5_reader;

-- 認証の情報を持つ表は外す（session: セッション ID ハッシュ）。
-- パスワードのハッシュは DB に無い（手元の代わりの認証は LOCAL_FILE_DIR/auth/state.json に持つ）
REVOKE ALL ON TABLE session FROM a5_reader;
COMMIT;
\endif
