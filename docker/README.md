# 手元の開発環境（localhost 限定）

アプリを手元の Docker でだけ動かす。クラウドへのデプロイ・IaC の apply・公開の URL は作らない。
どのポートも `127.0.0.1` にだけ出す。

**今あるのは起動の確認用の仮のもの**。API は `GET /health`（DB に `select 1`）だけ、画面は空の 2 枚。実装チームが置き換える。

## 要るもの

Docker（Docker Compose v2）。WSL では Docker Desktop の WSL 統合。画面や Python の道具はコンテナの中にある。

## 起動

```bash
cp .env.example .env        # 初回だけ。パスワードを手元の値に変える
bash docker/up.sh           # ポートの空きを確かめて起動し、healthy まで待つ
curl -s http://127.0.0.1:18000/health   # {"status": "ok", "db": "ok"}
```

| サービス | 手元の URL | 中身 |
|---|---|---|
| `db` | `127.0.0.1:15432` | PostgreSQL 17。空の DB を作るときに `db/schema.sql` を流す |
| `api` | http://127.0.0.1:18000/health | Python 3.13（ubuntu:24.04） |
| `web-internal` | http://127.0.0.1:15173/ | 社内向けの画面（Vite の開発サーバ） |
| `web-portal` | http://127.0.0.1:15174/ | 医療機関向けの画面（Vite の開発サーバ） |

ポートは `.env` で変える。使われているときは `bash docker/check-ports.sh` が何が使っているかを出して止まる。
`docker compose up` を直接打つとこの確認はしない。

## 止める

```bash
docker compose down         # DB のデータは残る
```

## DB を作り直す

`db/schema.sql` は空の DB を作るときにだけ流れる。変わったら DB のデータ（名前つきのボリューム `growthnow-trial_db-data`）を消して作り直す。**手元のデータは消える**。

```bash
docker compose down
docker volume rm growthnow-trial_db-data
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
| `src/web/package.json`・`vite.config.ts`・`tsconfig.json` | `bash docker/up.sh`（作り直す） |

`package-lock.json` を作り直すとき（手元に Node.js が無くてよい）:

```bash
docker run --rm -u "$(id -u):$(id -g)" -e npm_config_cache=/tmp/npm -v "$PWD/src/web":/app -w /app node:24-bookworm-slim npm install --package-lock-only
```

型の検査と 2 つのビルド:

```bash
docker compose run --rm --no-deps web-internal sh -c 'npm run typecheck && npx vite build --mode internal --outDir /tmp/internal'
```

## devcontainer

VS Code の「Reopen in Container」で、上のサービスと開発の道具入りの `dev` コンテナが起動する。
`dev` には uv・Python 3.13・Node.js 24・git と、見かけの検査の道具（LibreOffice・日本語のフォント・Playwright の Chromium）がある。
仮想環境は `/opt/venv`（手元の `.venv` とは別）。`dev` の中から API は `http://api:8000`。

## 認証と外部 IF

手元では代役（`AUTH_MODE=stub`・`EXTERNAL_IF_MODE=stub`）だけ。読むコードはまだ無いので、実装チームが作る。
Cognito・S3・SES・外部の相手先へはつながない。鍵やトークンは置かない。

## この環境に入れていないもの

`docs/02-design/00-architecture/tech-stack.yaml` で `status: 案` の行は持ち込んでいない。

| ID | 中身 | 実装の前に要ること |
|---|---|---|
| TS-14 | FastAPI・Uvicorn・Pydantic・SQLAlchemy・psycopg | 版を固めて確定にする（API の実装に要る） |
| TS-08 | 請求書の PDF（WeasyPrint・日本語のフォント） | 版を固めて確定にする |
| TS-13・TS-15・TS-16・TS-18 | IaC・社内の認証のつなぎ方・バーコードの読み取り・ファイルの受け渡し | 問合せ・社内の決定を待つ |
