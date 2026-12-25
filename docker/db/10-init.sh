#!/usr/bin/env bash
# 空の DB を作るときに 1 回だけ流れる（postgres のイメージの /docker-entrypoint-initdb.d/）。
# 順は 利用者を作る → 表を作る（app_owner）→ 権限を付ける（app_owner）→ 見るだけの利用者（手元だけ）→ 管理者のパスワードを消す。
set -euo pipefail

psql -X -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /db/init/05-roles.sql
psql -X -q -v ON_ERROR_STOP=1 -U app_owner -d "$POSTGRES_DB" -f /db/schema.sql
psql -X -q -v ON_ERROR_STOP=1 -U app_owner -d "$POSTGRES_DB" -f /db/init/20-grants.sql
# 手元（APP_ENV=local）だけ: DB を見るだけの利用者 a5_reader（A5:SQL などで見る。docker/README.md）
psql -X -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /db/init/30-a5-reader.sql
# 管理者はコンテナの中の接続（docker compose exec db psql）だけで使う。ネットワーク越しには入れないようにする
psql -X -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "ALTER ROLE \"$POSTGRES_USER\" PASSWORD NULL"
