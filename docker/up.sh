#!/usr/bin/env bash
# ポートの空きを確かめてから、全部のサービスを起動して healthy になるまで待つ
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -f .env ]; then
  echo ".env が無い。cp .env.example .env してパスワードを変える" >&2
  exit 1
fi
bash docker/check-ports.sh
# api に読み取りで載せるフォルダ。無いと Docker が root の持ち物で作る
mkdir -p seeds/local local-data/users
# 手元の認証は利用者の一覧（DC-101）が無いと起動を止める。前に置いた一覧は上書きしない
list=local-data/users/local-users.csv
[ -f "$list" ] || cp docker/local-users.csv.example "$list"
docker compose up -d --build --wait --wait-timeout 300
docker compose ps
