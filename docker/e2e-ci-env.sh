#!/usr/bin/env bash
# 毎晩の CI（GitHub の実行環境）で、画面の試験を利用者の PC と同じ前提にする。docker/e2e-up.sh が CI のときだけ呼ぶ。手元では使わない。
# 書いた環境の値は、この後の段（画面を通す試験）から効く。前提の確かめは tests/e2e/shared/test_browser_environment.py
set -euo pipefail
: "${GITHUB_ENV:?GitHub の実行環境でだけ使う}"
cd "$(dirname "$0")/.."

# 画面の書体（BIZ UDPゴシック・BIZ UDゴシック。Windows の利用者の PC にある物）。無いと代わりの書体の幅になり、箱の高さが変わる。
# Ubuntu の配る fonts-morisawa-bizud-gothic（配り元 github.com/googlefonts/morisawa-biz-ud-gothic。SIL Open Font License 1.1）
opts=(-o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o DPkg::Lock::Timeout=60)
get() { sudo timeout -k 10 240 apt-get "${opts[@]}" install -y --no-install-recommends --download-only fonts-morisawa-bizud-gothic; }
get || { sudo timeout -k 10 120 apt-get "${opts[@]}" update; get; }
sudo apt-get "${opts[@]}" install -y --no-install-recommends fonts-morisawa-bizud-gothic

{
  # ブラウザの言語（日付の欄の並びは、画面の locale の指定でなく、ブラウザを起こした環境の言語で決まる）
  echo "LANGUAGE=ja_JP:ja"
  # 試験の側の「今日」を日本の日付にする
  echo "TZ=Asia/Tokyo"
  # 試験のファイルごとに操作記録を片付ける（docker/e2e_ci_plugin.py）
  echo "PYTHONPATH=$PWD/docker${PYTHONPATH:+:$PYTHONPATH}"
  echo "PYTEST_PLUGINS=e2e_ci_plugin"
} >> "$GITHUB_ENV"
