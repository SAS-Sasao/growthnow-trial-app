#!/usr/bin/env bash
# 今ある手元の DB に、見るだけの利用者 a5_reader を足す（または パスワードを .env の値にそろえる）。何度流してもよい。
# 空の DB を作るときは docker/db/10-init.sh が同じ SQL（docker/db/30-a5-reader.sql）を流すので、これは要らない。
# 使い方: リポジトリの直下で `bash docker/a5-reader.sh`（db が動いていること）
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo ".env が無い。cp .env.example .env して値を入れる" >&2; exit 1; }
# .env の値をこのシェルにだけ読む（画面に出さない）
set -a
# shellcheck disable=SC1091
. ./.env
set +a
[ "${APP_ENV:-local}" = "local" ] || { echo "APP_ENV が local でない。a5_reader は手元だけで作る" >&2; exit 1; }
[ -n "${DB_A5_READER_PASSWORD:-}" ] || { echo "DB_A5_READER_PASSWORD が空。.env に手元だけで使う値を入れる" >&2; exit 1; }
docker compose exec -T -e APP_ENV="${APP_ENV:-local}" -e DB_A5_READER_PASSWORD db \
  psql -X -q -v ON_ERROR_STOP=1 -U postgres -d "${POSTGRES_DB:-growthnow}" -f /db/init/30-a5-reader.sql
echo "a5_reader を用意した（DB ${POSTGRES_DB:-growthnow}・ポート ${DB_PORT:-15432}）"
