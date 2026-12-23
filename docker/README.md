# 手元の開発環境（localhost 限定）

アプリを手元の Docker でだけ動かす。クラウドへのデプロイ・IaC の apply・公開の URL は作らない。
どのポートも `127.0.0.1` にだけ出す。

**今あるのは起動の確認用の仮のもの**。API は `GET /health`（DB に `select 1`）だけ、画面は空の 2 枚。実装チームが置き換える。

## 要るもの

**PC に事前に入れるものは Docker Desktop だけ**（WSL では WSL 統合を有効にする。Linux では Docker と Compose v2）。
Python のライブラリ（FastAPI・SQLAlchemy・WeasyPrint ほか）、OS の部品（Pango）、日本語のフォント、Node.js のパッケージは、
イメージの build で入る。PC の全体には何も入れない（`pip install --user` や `apt` もしない）。

## 起動

```bash
cp .env.example .env        # 初回だけ。パスワードを手元の値に変える
bash docker/up.sh           # ポートの空きを確かめて起動し、healthy まで待つ
curl -s http://127.0.0.1:18000/health   # {"status": "ok", "db": "ok"}
```

| サービス | 手元の URL | 中身 |
|---|---|---|
| `db` | `127.0.0.1:15432` | PostgreSQL 17。空の DB を作るときに `db/schema.sql` を流す |
| `api` | http://127.0.0.1:18000/health | Python 3.13・FastAPI（ubuntu:24.04） |
| `web-internal` | http://127.0.0.1:15173/ | 社内向けの画面（Vite の開発サーバ） |
| `web-portal` | http://127.0.0.1:15174/ | 医療機関向けの画面（Vite の開発サーバ） |

| 上限（`.env` の変数） | 既定 |
|---|---|
| `DB_MEM_LIMIT`・`API_MEM_LIMIT`・`WEB_MEM_LIMIT`（画面 2 つは同じ値） | 512m |
| `DB_CPUS`・`API_CPUS`・`WEB_CPUS` | 1 |
| `DEV_MEM_LIMIT`・`DEV_CPUS`（devcontainer の `dev`） | 2g・2 |

ポートは `.env` で変える。使われているときは `bash docker/check-ports.sh` が何が使っているかを出して止まる。
`docker compose up` を直接打つとこの確認はしない。

コンテナ・DB のボリューム・イメージは compose のプロジェクト名ごとに分かれる。プロジェクト名は指定が無ければフォルダ名なので、
別の clone や worktree はそれぞれの DB を持つ。フォルダ名が同じ clone が 2 つあるときは、片方の `.env` に `COMPOSE_PROJECT_NAME` を書く。
2 つを同時に起動するときはポートも変える。

## 止める

```bash
docker compose down         # DB のデータは残る
```

## DB を作り直す

`db/schema.sql` は空の DB を作るときにだけ流れる。変わったら DB のデータ（名前つきのボリューム `<プロジェクト名>_db-data`）を消して作り直す。**手元のデータは消える**。

```bash
docker compose down -v      # このプロジェクトの DB のボリュームだけを消す
bash docker/up.sh
```

DB に入る:

```bash
docker compose exec db psql -U app -d growthnow
```

## ソースを直したとき

| 直したもの | すること |
|---|---|
| `src/web/internal/`・`src/web/portal/` | 何もしない（開発サーバが読み直す。読み直さないときは `docker compose restart web-internal web-portal`） |
| `src/growthnow_trial/` | `docker compose restart api` |
| `pyproject.toml`・`uv.lock`（依存） | `bash docker/up.sh`（作り直す） |
| `src/web/package.json`・`vite.config.ts`・`tsconfig.json` | `bash docker/up.sh`（作り直す） |

`package-lock.json` を作り直すとき（手元に Node.js が無くてよい）:

```bash
docker run --rm -u "$(id -u):$(id -g)" --tmpfs /npm-cache:mode=1777 -e npm_config_cache=/npm-cache -v "$PWD/src/web":/app -w /app node:24-bookworm-slim npm install --package-lock-only
```

型の検査と 2 つのビルド:

```bash
docker compose run --rm --no-deps web-internal sh -c 'npm run typecheck && npx vite build --mode internal --outDir dist/internal'
```

## devcontainer

VS Code の「Reopen in Container」で、上のサービスと開発の道具入りの `dev` コンテナが起動する。
`dev` には uv・Python 3.13・Node.js 24・git と、見かけの検査の道具（LibreOffice・日本語のフォント・Playwright の Chromium）がある。
仮想環境は `/opt/venv`（手元の `.venv` とは別）。`dev` の中から API は `http://api:8000`。

## 帳票（日本語の PDF）の確かめ

WeasyPrint で日本語の PDF が作れることのテスト。OS の部品とフォントが要るので `dev` コンテナの中で回す（PC の上と CI では飛ばされる）。

```bash
docker compose -f compose.yaml -f .devcontainer/compose.yaml run --rm --no-deps dev /opt/venv/bin/python -m pytest -q -p no:cacheprovider tests/env
```

## 認証・ファイル・メール・受け渡し（手元の代わりの部品）

起動の前に `.env` の `APP_ENV=local` と 4 つの `*_MODE=stub` を確かめる（`.env.example` のままでよい）。代わりは `APP_ENV=local` のときだけ選べ、アプリは指定が無いと本番の実装を選ぶ（DC-095・ADR-008・MD-30）。

| 変数 | 手元の値 | 手元の代わり |
|---|---|---|
| `AUTH_MODE` | `stub` | 固定の利用者と固定の確認コード（Cognito の代わり）。一覧のファイルは `LOCAL_USERS_FILE`（手元の `local-data/users/local-users`。まだ無く、形式は未定） |
| `FILE_STORE_MODE` | `stub` | `LOCAL_FILE_DIR`（手元の `local-data/files/`） |
| `MAIL_MODE` | `stub` | 送らずに 1 通 1 ファイルで `LOCAL_MAIL_DIR`（手元の `local-data/mail/`）へ書き出す |
| `EXTERNAL_IF_MODE` | `stub` | `LOCAL_EXCHANGE_DIR`（手元の `local-data/exchange/`） |

これらを読むコードはまだ無いので、実装チームが作る。Cognito・S3・SES・外部の相手先へはつながない。鍵やトークンは置かない。
コンテナの利用者は UID 1000。手元の UID が違う Linux では `local-data/` に書けないことがある。

## この環境に入れていないもの

`docs/02-design/00-architecture/tech-stack.yaml` で `status: 案` の行は持ち込んでいない。

| ID | 中身 | 実装の前に要ること |
|---|---|---|
| TS-13・TS-15・TS-16・TS-18 | IaC・社内の認証のつなぎ方・バーコードの読み取り・ファイルの受け渡し | 問合せ・社内の決定を待つ |
