#!/usr/bin/env bash
# 手元の開発用の架空の利用者を DB に入れ、利用者の一覧が無ければ見本を置く。APP_ENV=local のときだけ動く。何度流してもよい
set -euo pipefail
cd "$(dirname "$0")/.."

# 起動中の api の値で判定する（本番の設定で立てた所には入れない）
if ! app_env=$(docker compose exec -T api sh -c 'printf %s "$APP_ENV"' </dev/null); then
  echo "api が起動していない。先に bash docker/up.sh" >&2
  exit 1
fi
if [ "$app_env" != "local" ]; then
  echo "APP_ENV=local ではないので入れない（今の値: ${app_env:-未指定}）" >&2
  exit 1
fi
docker compose exec -T db sh -c 'psql -q -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < docker/seed-local-users.sql

list=local-data/users/local-users.csv
[ -f "$list" ] || cp docker/local-users.csv.example "$list"
echo "入れた。利用者の一覧（ログイン ID と 6 桁のコード）: $list"
