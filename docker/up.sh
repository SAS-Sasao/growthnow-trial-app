#!/usr/bin/env bash
# ポートの空きを確かめてから、全部のサービスを起動して healthy になるまで待つ
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -f .env ]; then
  echo ".env が無い。cp .env.example .env してパスワードを変える" >&2
  exit 1
fi
bash docker/check-ports.sh
docker compose up -d --build --wait --wait-timeout 300
docker compose ps
