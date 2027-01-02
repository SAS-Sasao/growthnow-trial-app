#!/usr/bin/env bash
# 画面を通す試験（tests/e2e/）のために、アプリを立ち上げて見本データを入れる。毎晩の CI（nightly）と、手元の両方で使う。何度流してもよい
set -euo pipefail
cd "$(dirname "$0")/.."
# 設定が無ければ例から作る（架空の値だけ。既にある設定は上書きしない）
[ -f .env ] || cp .env.example .env
# api が書くファイル（メールは持ち主だけが読める 0600）を試験の側からも読めるように、UID が 1000 でない機械（GitHub の実行環境など）では、
# api を今の利用者で動かす。フォルダは先に作る（無いと Docker が root の持ち物で作る）
mkdir -p local-data/files local-data/exchange local-data/mail local-data/users
if [ "$(id -u)" != 1000 ] && ! grep -q '^API_UID=' .env; then
  printf 'API_UID=%s\nAPI_GID=%s\n' "$(id -u)" "$(id -g)" >> .env
fi
# 起動して、全部のサービスが応えるまで待つ（応えなければ 0 でない値で終わる）
bash docker/up.sh
docker compose exec -T api python -m growthnow_trial.seed_local
# CI では、この後の試験の言語・時刻の地域・書体・操作記録の片付けをそろえる
if [ "${GITHUB_ACTIONS:-}" = true ]; then bash docker/e2e-ci-env.sh; fi
