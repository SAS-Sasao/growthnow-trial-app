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
bash docker/seed-users.sh   # 手元の架空の利用者を入れる（下の「手元の利用者」）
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
| `src/web/shared/`（画面の共有の部品） | 何もしない（`web-internal`・`web-portal` の両方につないである。読み直さないときは上の行と同じ） |
| `src/growthnow_trial/` | `docker compose restart api` |
| `pyproject.toml`・`uv.lock`（依存） | `bash docker/up.sh`（作り直す） |
| `src/web/package.json`・`vite.config.ts`・`tsconfig.json` | `bash docker/up.sh`（作り直す） |

`package-lock.json` を作り直すとき（手元に Node.js が無くてよい）:

```bash
docker run --rm -u "$(id -u):$(id -g)" --tmpfs /npm-cache:mode=1777 -e npm_config_cache=/npm-cache -v "$PWD/src/web":/app -w /app node:24-bookworm-slim npm install --package-lock-only
```

型の検査と 2 つのビルド:

```bash
docker compose run --rm --no-deps web-internal npm run build    # 出力はコンテナの中だけ（終わると消える）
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
| `AUTH_MODE` | `stub` | 固定の利用者と固定の確認コード（Cognito の代わり）。一覧のファイルは `LOCAL_USERS_FILE`（手元の `local-data/users/local-users.csv`） |
| `FILE_STORE_MODE` | `stub` | `LOCAL_FILE_DIR`（手元の `local-data/files/`） |
| `MAIL_MODE` | `stub` | 送らずに 1 通 1 ファイルで `LOCAL_MAIL_DIR`（手元の `local-data/mail/`）へ書き出す |
| `EXTERNAL_IF_MODE` | `stub` | `LOCAL_EXCHANGE_DIR`（手元の `local-data/exchange/`） |

### 手元の利用者

起動した後に 1 回流す。架空の利用者 3 人（社内 2 人・医療機関の担当者 1 人）を手元の DB に入れ、利用者の一覧が無ければ見本を置く。

```bash
bash docker/seed-users.sh
```

| ログイン ID | コード | 利用者区分 |
|---|---|---|
| `local-staff01@example.com` | `111111` | 社員 |
| `local-staff02@example.com` | `222222` | 社員 |
| `local-contact01@example.com` | `333333` | 医療機関担当者 |

- 一覧の形（DC-101）: UTF-8 の CSV、見出し `login_id,code`、1 行 1 人、`code` は 6 桁の数字。名前と役割は持たず、DB の値を使う。
  ログイン ID が DB の利用者に無い人は入れない。見本は `docker/local-users.csv.example`。本番の利用者の情報を混ぜない
- **役割は入れていない**。役割の一覧（INQ-025 の回答で開発側が案を出す）がまだ無く、API の定義（`specs/design/sales/openapi.yaml`）は `TBD_BRANCH_MANAGER` などの仮の役割コードのまま。
  課題管理簿の **IS-07**（`docs/01-requirements/04-plan/risks.yaml`）で追う。一覧ができたら、利用者と権限の管理（FN-042）の実装で役割と利用者役割の投入を足す
- ログインの画面と、一覧が無い・形が違う・ログイン ID が重なるときに起動を止める検査はまだ無い。認証（FN-042）の実装で作る
- `APP_ENV=local` でないときは入れない

これらを読むコードはまだ無いので、実装チームが作る。Cognito・S3・SES・外部の相手先へはつながない。鍵やトークンは置かない。
コンテナの利用者は UID 1000。手元の UID が違う Linux では `local-data/` に書けないことがある。

## この環境に入れていないもの

`docs/02-design/00-architecture/tech-stack.yaml` で `status: 案` の行は持ち込んでいない。

| ID | 中身 | 実装の前に要ること |
|---|---|---|
| TS-13・TS-15・TS-16・TS-18 | IaC・社内の認証のつなぎ方・バーコードの読み取り・ファイルの受け渡し | 問合せ・社内の決定を待つ |
