#!/usr/bin/env bash
# 画面を通す試験（tests/e2e/）のために、アプリを立ち上げて見本データを入れる。毎晩の CI（nightly）と、手元の両方で使う。何度流してもよい
set -euo pipefail
cd "$(dirname "$0")/.."
# 設定が無ければ例から作る（架空の値だけ。既にある設定は上書きしない）
[ -f .env ] || cp .env.example .env
# api の利用者は UID 1000。フォルダを先に作り（無いと Docker が root の持ち物で作る）、UID の違う機械（GitHub の実行環境など）では
# だれでも書けるようにする。入るのは架空の見本データだけ
mkdir -p local-data/files local-data/exchange local-data/mail local-data/users
[ "$(id -u)" = 1000 ] || chmod -R a+rwX local-data
# 起動して、全部のサービスが応えるまで待つ（応えなければ 0 でない値で終わる）
bash docker/up.sh
docker compose exec -T api python -m growthnow_trial.seed_local
