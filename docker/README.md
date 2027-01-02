# 手元の開発環境（localhost 限定）

アプリを手元の Docker でだけ動かす。クラウドへのデプロイ・IaC の apply・公開の URL は作らない。
どのポートも `127.0.0.1` にだけ出す。

**今動くのは、ログイン・メニュー・利用者と権限の管理・操作記録の照会・マスタの保守（医療機関・請求先・商品・契約単価・営業日カレンダー・請求書の発行元）**。
受注・出荷・在庫・請求などの業務の画面は、まだ作っていない。メニューにあっても、押すと「見つかりません」の案内が出る（社内の送信エラー一覧、医療機関の Web 注文・注文履歴も同じ）。
どの利用者でどの頁を開くかは、下の「手元の利用者と見本データ」に表がある。

## 要るもの

**PC に事前に入れるものは Docker Desktop だけ**（WSL では WSL 統合を有効にする。Linux では Docker と Compose v2）。
Python のライブラリ（FastAPI・SQLAlchemy・WeasyPrint ほか）、OS の部品（Pango）、日本語のフォント、Node.js のパッケージは、
イメージの build で入る。PC の全体には何も入れない（`pip install --user` や `apt` もしない）。

## 起動

```bash
cp .env.example .env        # 初回だけ。パスワードを手元の値に変える
bash docker/up.sh           # ポートの空きを確かめて起動し、healthy まで待つ
docker compose exec -T api python -m growthnow_trial.seed_local   # 見本データを入れる（下の「手元の利用者と見本データ」）
curl -s http://127.0.0.1:18000/health   # {"status": "ok", "db": "ok"}
```

画面を通す試験（`tests/e2e/`）の前に使う `docker/e2e-up.sh` は、上の 3 つ（`.env` が無ければ作る・起動・見本データ）を 1 回で行う。試験は 1 フォルダずつ回す（`uv run pytest tests/e2e/access` のように。まとめて回すと、2 つ目のフォルダから先がブラウザの取り合いで落ちる）。

試験は、日本の言語・時刻の地域と画面の書体（BIZ UDPゴシック・BIZ UDゴシック）を前提にする（確かめは `tests/e2e/shared/test_browser_environment.py`）。言語が英語の PC では `LANGUAGE=ja_JP TZ=Asia/Tokyo` を付けて回す。毎晩の CI は `docker/e2e-ci-env.sh` がそろえ、試験のファイルごとに古い操作記録も消す。手元では消さないので、同じ日に重ねて回すと操作記録照会が 1,000 件の上限に当たる（`docker compose down -v` で DB を作り直す）。

起動したら、ブラウザで次を開いてログインする（ログイン ID は `@example.com` まで入れる。コードは画面の「パスワード」の欄に入れる）。

- 社内: http://127.0.0.1:15173/login に `local-staff01@example.com`・`111111`（情報システム部。利用者と権限・操作記録・営業日カレンダー）。メニューから画面を開く
- 医療機関: http://127.0.0.1:15174/login に `local-contact01@example.com`・`333333`（注文の担当者）
- 請求先・商品・契約単価・請求書の発行元の画面は、その役割の利用者で入る（`local-staff01` では「権限がありません」になる）。役割ごとの利用者と、開ける頁の一覧は「手元の利用者と見本データ」

| サービス | 手元の URL | 中身 |
|---|---|---|
| `db` | `127.0.0.1:15432` | PostgreSQL 17。空の DB を作るときに `docker/db/10-init.sh` が利用者・表・権限を作る |
| `api` | http://127.0.0.1:18000/health | Python 3.13・FastAPI（ubuntu:24.04）。画面が呼ぶ API と、生死の確認（`/health`） |
| `web-internal` | http://127.0.0.1:15173/login | 社内向けの画面（Vite の開発サーバ）。ログイン・メニュー・管理・マスタの保守 |
| `web-portal` | http://127.0.0.1:15174/login | 医療機関向けの画面（Vite の開発サーバ）。ログイン・メニュー・パスワードの変更（Web 注文・注文履歴はまだ作っていないので「見つかりません」になる） |

| 上限（`.env` の変数） | 既定 |
|---|---|
| `DB_MEM_LIMIT`・`API_MEM_LIMIT`・`WEB_MEM_LIMIT`（画面 2 つは同じ値） | 512m |
| `DB_CPUS`・`API_CPUS`・`WEB_CPUS` | 1 |
| `DEV_MEM_LIMIT`・`DEV_CPUS`（devcontainer の `dev`） | 2g・2 |

ポートは `.env` で変える。使われているときは `bash docker/check-ports.sh` が何が使っているかを出して止まる。
WSL から Windows の側を確かめられなかったときは、そう出して続ける（使われていれば、コンテナの起動がエラーで止まる）。起動できても画面がいつもと違うときは、Windows の側で別の物が同じポートを使っていないかを見る。
`docker compose up` を直接打つとこの確認はしない。

コンテナ・DB のボリューム・イメージは compose のプロジェクト名ごとに分かれる。プロジェクト名は指定が無ければフォルダ名なので、
別の clone や worktree はそれぞれの DB を持つ。フォルダ名が同じ clone が 2 つあるときは、片方の `.env` に `COMPOSE_PROJECT_NAME` を書く。
2 つを同時に起動するときはポートも変える。

## 止める

```bash
docker compose down         # DB のデータは残る
```

## DB の利用者（3 つ。DC-197。手元だけ 4 つめの a5_reader）

空の DB を作るときに `docker/db/10-init.sh` が、利用者を作る（`05-roles.sql`）、`app_owner` で `db/schema.sql` を流す、権限を付ける（`20-grants.sql`）の順に流す。

| 利用者 | 使う所 | できること | 接続の設定の名前 | パスワード（`.env`） |
|---|---|---|---|---|
| `app` | ふだんの読み書き | 全部の表の SELECT・INSERT・UPDATE・DELETE。ただし `operation_log` は SELECT と INSERT だけ。TRUNCATE と表の作成・変更はできない | `PGUSER`・`PGPASSWORD` | `POSTGRES_PASSWORD` |
| `app_owner` | 表の作成と権限の文 | 表の持ち主 | `PGUSER_OWNER`・`PGPASSWORD_OWNER` | `DB_OWNER_PASSWORD`（無ければ `POSTGRES_PASSWORD`） |
| `app_purge` | 5 年を過ぎた操作記録の削除（BT-14） | `operation_log` の SELECT と DELETE だけ | `PGUSER_PURGE`・`PGPASSWORD_PURGE` | `DB_PURGE_PASSWORD`（無ければ `POSTGRES_PASSWORD`） |
| `a5_reader` | A5:SQL などの道具で DB を見る（手元だけ。下の「A5:SQL で見る」） | `session` 以外の全部の表の SELECT だけ。書けない（既定で読むだけの取引） | （アプリは使わない） | `DB_A5_READER_PASSWORD` |

接続先とデータベースの名前（`PGHOST`・`PGPORT`・`PGDATABASE`）は 3 つで共通。管理者 `postgres` は初期化の最後にパスワードを消すので、コンテナの中からだけ使える。
`.env` に `POSTGRES_USER` があっても使わない（利用者の名前は固定）。

DB に入る:

```bash
docker compose exec db psql -U app -d growthnow          # app_owner・postgres も同じ形
```

## DB を作り直す

`db/schema.sql` と `docker/db/` は空の DB を作るときにだけ流れる。変わったら DB のデータ（名前つきのボリューム `<プロジェクト名>_db-data`）を消して作り直す。**手元のデータは消える**。
利用者を 3 つに分ける前に作った DB も、作り直さないと `api` が healthy にならない。

```bash
docker compose down -v      # このプロジェクトの DB のボリュームだけを消す
bash docker/up.sh
```

権限だけを流し直す（何度流してもよい）:

```bash
docker compose exec db psql -U app_owner -d growthnow -f /db/init/20-grants.sql
```

## A5:SQL で見る（手元だけ）

A5:SQL Mk-2 で手元の DB を見るための、見るだけの利用者 `a5_reader` を用意してある（`docker/db/30-a5-reader.sql`）。
空の DB を作るとき（`APP_ENV=local`）に `10-init.sh` が作る。前から使っている DB には、db を起こした状態で次の 1 回を流す（何度流してもよい）:

```bash
bash docker/a5-reader.sh
```

接続の設定（A5:SQL の [データベース]-[データベース別名の追加と削除] →「追加」→「PostgreSQL（直接接続）」）:

| 項目 | 値 |
|---|---|
| サーバー名 | `127.0.0.1` |
| ポート番号 | `15432`（`.env` の `DB_PORT`） |
| データベース名 | `growthnow`（`.env` の `POSTGRES_DB`） |
| ユーザー ID | `a5_reader` |
| パスワード | `.env` の `DB_A5_READER_PASSWORD`（`.env.example` の例は `change-me-a5-local-only`。手元だけで使う値に変える） |

表と列の日本語名（論理名）を出す:

- 全部の表と列に、エンティティ定義の論理名をコメントとして付けてある（`db/schema.sql`。試験 `tests/env/a5/test_db_comments.py` が論理名と合うことを確かめる）
- A5:SQL は、ER 図を割り当てていないときはコメントを論理名として使う。テーブルエディタのツールバーの「論理名で表示」にチェックを付けると、列の見出しが日本語名になる
- 表の一覧と ER 図で日本語名を見たいときは、[データベース]-[ER図のリバース生成] で ER 図を作る（コメントが論理名に入る）
- 番号を採る列（22 列）は、コメントに番号の採り方の注記が続く（例「ロット ID。シーケンス lot_lot_id_seq から取る」）ので、見出しが長く出る見込み（未確認）

`a5_reader` について:

- 書けない（INSERT・UPDATE・DELETE・TRUNCATE・表の作成は権限が無く、取引も既定で読むだけ）。試験 `tests/env/a5/test_a5_reader.py`
- 見えない表: `session`（セッション ID ハッシュ。認証の情報なので外した）。パスワードのハッシュは DB に無い（手元の代わりの認証が `local-data/files/auth/state.json` に持つ）
- `app_user.idp_subject`（認証連携 ID）は見える。認証の仕組みの側の利用者の番号で、それだけではログインできないため外していない
- アプリの利用者（画面でログインする人）ではない。`APP_ENV` が `local` でないときは作らない

出典（A5:SQL Mk-2 の公式の頁）: 「データベース別名の追加と削除」（help/DBTree/add_db）・「A5:SQL Mk-2 から PostgreSQL への接続手順」（tips/pgdb_connect。2.7.0 以降は直接接続を推奨）・「論理名で列名表示」（help/TableEditor/logicalName）・「コメントの編集」（help/TableEditor/editComment）・「データベースにコメントをつけよう」（tips/other_comment_on）。

未確認: 実物の A5:SQL での接続と日本語名の表示は確かめていない（上の手順は公式の頁から書いた）。

## pytest を回すとき

`dev` コンテナの中なら、接続と設定の値が入っている。

```bash
docker compose -f compose.yaml -f .devcontainer/compose.yaml run --rm dev /opt/venv/bin/python -m pytest -q -p no:cacheprovider <テストのファイル>
```

PC の上の `uv run pytest` には、同じシェルで次を渡す（`（…）` は手元の値に置き換える。値はファイルに書かない）。

```bash
export PGHOST=127.0.0.1 PGPORT=15432 PGDATABASE=growthnow
export PGUSER=app PGPASSWORD='（POSTGRES_PASSWORD の値）'
export PGUSER_OWNER=app_owner PGPASSWORD_OWNER='（DB_OWNER_PASSWORD の値。無ければ POSTGRES_PASSWORD の値）'
export PGUSER_PURGE=app_purge PGPASSWORD_PURGE='（DB_PURGE_PASSWORD の値。無ければ POSTGRES_PASSWORD の値）'
uv run pytest -q <テストのファイル>
```

アプリの設定を読むテストには、下の表の値（`APP_ENV=local`・`*_MODE=stub`・`PUBLIC_URL_*`・`HELP_DESK_*`・`LOCAL_*`）もテストの側で渡す。
CI（`ci` の workflow）の DB は利用者 `app` 1 つで、3 つの利用者と権限は作っていない。

## ソースを直したとき

| 直したもの | すること |
|---|---|
| `src/web/internal/`・`src/web/portal/` | 何もしない（開発サーバが読み直す。読み直さないときは `docker compose restart web-internal web-portal`） |
| `src/web/shared/`（画面の共有の部品） | 何もしない（`web-internal`・`web-portal` の両方につないである。読み直さないときは上の行と同じ） |
| `src/growthnow_trial/` | `docker compose restart api` |
| `seeds/`（手元の見本データ） | 何もしない（`api` に読み取り専用で載る） |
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

### アプリに渡すほかの設定（`api`。指定が無ければ右の値）

| 変数 | 手元の値 | 中身 |
|---|---|---|
| `PUBLIC_URL_INTERNAL` | `http://127.0.0.1:15173` | 社内向けの公開の URL（DC-190）。`WEB_INTERNAL_PORT` を変えれば既定も変わる |
| `PUBLIC_URL_PORTAL` | `http://127.0.0.1:15174` | 医療機関向けの公開の URL。`WEB_PORTAL_PORT` を変えれば既定も変わる |
| `HELP_DESK_PHONE` | `000-000-0000` | 問合せの窓口の電話（架空。DC-110） |
| `HELP_DESK_EMAIL` | `helpdesk@example.invalid` | 問合せの窓口のメール（架空） |

`.env.example` に足す項目（人が足す。担当は書けない場所）:

```bash
# DB の利用者 app_owner・app_purge のパスワード。空なら POSTGRES_PASSWORD と同じ
DB_OWNER_PASSWORD=
DB_PURGE_PASSWORD=
PUBLIC_URL_INTERNAL=http://127.0.0.1:15173
PUBLIC_URL_PORTAL=http://127.0.0.1:15174
HELP_DESK_PHONE=000-000-0000
HELP_DESK_EMAIL=helpdesk@example.invalid
```

`.env.example` に `POSTGRES_USER` の行があれば消してよい。

### 手元の利用者と見本データ

見本データは道具 `seed-local`（MD-30）が入れる。`APP_ENV=local` のときだけ動き、何度流してもよい。
CSV は `seeds/local/{テーブルの物理名}.csv`（架空の値だけ。Git に入れる）で、`api` には `/app/seeds` に読み取り専用で載る。
架空の利用者 15 人（社内 12 人・医療機関の担当者 3 人）と役割が入る。
マスタの架空の行も入る: 医療機関 `LOCAL001`（納品先 2・販売許可 2。1 件は期限が近い）、請求先 `LOCALB01`（与信限度つき）、商品 `LOCALP0001`〜`0003` と標準単価、契約単価 2 件（承認 1・入力 1）、
物流センター 2・医療機器分類 4・販売許可種別 2・税区分 2・採番、2027 年の祝日とセンター稼働日の一部、請求書の発行元。法令の区分・税率も架空の見本で、本番の値ではない。

```bash
docker compose exec -T api python -m growthnow_trial.seed_local
```

手で起動するジョブ（どれも終了コード 0 が正常、1 が異常終了か見送り。`BT-14` の見送りだけは 0）:

```bash
docker compose exec -T api python -m growthnow_trial.jobs BT-10             # 販売許可期限通知。送信待ちの行を作る所まで（メールはまだ送らない）
docker compose exec -T api python -m growthnow_trial.jobs BT-16 <フォルダ>  # 初期データ登録。フォルダはコンテナの中の道筋
```

使える画面。ログイン ID と 6 桁のコードを入れると入れる（コードは初めのパスワードの代わり。画面の「パスワード」の欄に入れる）。

| 画面 | 社内 http://127.0.0.1:15173 | 医療機関 http://127.0.0.1:15174 |
|---|---|---|
| ログイン | `/login` | `/login` |
| メニュー | `/menu` | `/menu` |
| 利用者・権限管理 | `/users`（IT_ADMIN） | — |
| 操作記録照会 | `/operation-logs`（IT_ADMIN・INTERNAL_AUDIT） | — |
| マスタ一覧（医療機関・請求先・商品・契約単価のタブ） | `/sc-21`（タブは役割で決まる） | — |
| 医療機関マスタ登録 | `/sc-06?code=LOCAL001`（`code` が無ければ新規） | — |
| 請求先マスタ登録 | `/sc-29?code=LOCALB01`（ACCOUNTING） | — |
| 商品マスタ登録 | `/sc-07?code=LOCALP0001`（登録と変更は PRODUCT） | — |
| 契約単価登録 | `/sc-08`（入力は SALES_ADMIN、承認と差し戻しは BRANCH_MANAGER） | — |
| 営業日カレンダー登録 | `/sc-35`（営業日は IT_ADMIN、センター稼働日は LOGISTICS） | — |
| 請求書発行元設定 | `/sc-36`（ACCOUNTING） | — |
| パスワードの再設定・変更 | `/password-reset`・`/password` | 同じ |
| ヘルプ | `/help` | `/help` |

メニューにあるほかの業務の画面は、まだ作っていないので「見つかりません」の案内になる。

| ログイン ID（`@example.com`） | コード | 見本データで付ける役割 |
|---|---|---|
| `local-staff01` | `111111` | IT_ADMIN |
| `local-staff02` | `222222` | SALES_ADMIN |
| `local-staff03`〜`12` | `100003`〜`100012`（番号の順） | 番号の順に SALES・LOGISTICS・ACCOUNTING・QA_REGULATORY・ACCOUNTING_MANAGER・PRODUCT・CONSIGNMENT_SALES・INVOICE_MAILING・BRANCH_MANAGER・INTERNAL_AUDIT |
| `local-contact01` | `333333` | HOSPITAL_ORDER |
| `local-contact02`・`03` | `200002`・`200003` | HOSPITAL_CONSUMPTION・HOSPITAL_INVOICE |

- 一覧の形（DC-101）: UTF-8 の CSV、見出し `login_id,code`、1 行 1 人、`code` は 6 桁の数字。名前と役割は持たず、DB の値を使う。
  ログイン ID が DB の利用者に無い人は入れない。見本は `docker/local-users.csv.example`。本番の利用者の情報を混ぜない
- 前に置いた `local-data/users/local-users.csv` は上書きしない。3 人の古い一覧が残っていたら、見本を写し直す
- `docker/up.sh` は、一覧が無いときだけ見本を `local-data/users/local-users.csv` に置く。一覧が無いか `code` が 6 桁の数字でないと、`api` は起動を止める

### 変えたパスワードを初めのコードに戻す・ログインできないとき

- **5 回続けて間違えると、その人は 15 分ログインできない**（正しいパスワードを入れても入れない）。15 分待つか、`local-staff01` の利用者・権限管理の画面で「ロックを解除」を押す
- パスワードを画面で変えた人は、上の表の 6 桁のコードでは入れない。変えた値は `local-data/files/auth/state.json` がハッシュで持つ。`docker compose down -v` で DB を作り直しても、このファイルは残る
- 1 人だけを初めのコードに戻す（ロックも解ける）。1 行目のログイン ID を、戻す人の物に変えて流す。同じ時にほかの人がログインすると、その記録と重なって片方が消えることがあるので、だれも使っていない時に流す:

```bash
docker compose exec -T api python - local-staff01@example.com <<'PY'
import json, os, pathlib, sys
who, path = sys.argv[1], pathlib.Path(os.environ["LOCAL_FILE_DIR"], "auth", "state.json")
state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
if who not in state:
    sys.exit(f"{who} の記録が無い（変えていないか、ログイン ID が違う）。何も変えていない")
for name in ("password", "temporary", "temporary_issued_at", "failures", "locked_until"):
    state[who].pop(name, None)
path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
print(f"{who} を初めのコードに戻した")
PY
```

画面で新しく作った利用者には、初めのコードが無い。その人には、利用者・権限管理の画面で「仮のパスワードを発行」を押す（`local-data/mail/` に書き出される）。

`docker/seed-users.sh`・`docker/seed-local-users.sql` は前の入れ方で、役割は入らない。`tests/env/test_local_users.py` を `seeds/local/app_user.csv` と比べる形に直したら外す。

Cognito・S3・SES・外部の相手先へはつながない。鍵やトークンは置かない。
コンテナの利用者は UID 1000。手元の UID が違う Linux では `local-data/` に書けないことがある。

## よく使われるパスワードの一覧（MD-09・DC-197）

置き場は `src/growthnow_trial/domain/access/common_passwords.txt`（1 行 1 語・UTF-8）。

| 項目 | 内容 |
|---|---|
| 出どころ | SecLists の `Passwords/Common-Credentials/xato-net-10-million-passwords-1000000.txt`（https://github.com/danielmiessler/SecLists の commit `66bc23da38eb2bac96c8e0d8b4c661069cfc2355`） |
| 元のデータ | Mark Burnett が 2015 年に公開した 1000 万件の一覧（https://web.archive.org/web/20150211131735/https://xato.net/passwords/ten-million-passwords/） |
| 利用の条件 | 元の記事は public domain として公開すると書いている。SecLists は MIT License（写しは `docker/common-passwords-LICENSE.txt`。2026-12-25 に原文を確かめた） |
| 抜き方 | 元は多い順。12〜64 文字の表示できる ASCII だけを取り、前後の空白・重なり・メールアドレスの形を除くと 46,296 語。その先頭 10,000 語 |
| 中身の確かめ | 10,000 語。`password1234` を含む。SHA-256 `b56461ffa1d3741af58f6221587a4fdc022d7504442ee07294c9023053af42ce` |

大文字と小文字を分けて比べるかは設計に無い（実装で決める）。一覧には下品な語も含まれ得る。

## この環境に入れていないもの

`docs/02-design/00-architecture/tech-stack.yaml` で `status: 案` の行は持ち込んでいない。

| ID | 中身 | 実装の前に要ること |
|---|---|---|
| TS-13 | IaC | 社内の決定を待つ（インフラのリポジトリの仕事） |

手元で使わないもの: TS-15（社内の認証のつなぎ方）と TS-18（ファイルの受け渡しの口）は手元の代わりの部品を使う。
TS-16（zxing-wasm）は `src/web/package.json` に入れた。`.wasm` は自分のサーバから配る（DC-197。配り方は実装で作る）。
