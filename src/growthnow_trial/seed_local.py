"""手元の架空の見本データを入れる道具(MD-30 の LocalSeedData)。python -m growthnow_trial.seed_local

APP_ENV=local のときだけ動く。seeds/local/{テーブルの物理名}.csv を、主キーで足すか更新する
(何度流しても同じ結果)。ある分の CSV だけを順に入れて件数を出す。
"""

from __future__ import annotations

import csv
import os
import pathlib
import sys

from sqlalchemy.orm import Session

from .adapter.bootstrap import AdapterSettings
from .adapter.errors import StartupError
from .adapter.persistence import SqlSeedWriter, make_engine
from .application.access_app.ports import Actor
from .domain.access import BATCH_USER_ID

SEED_DIR = pathlib.Path(__file__).resolve().parents[2] / "seeds" / "local"

# 入れる順(MD-30): 初期データ(FN-048 の順)→ 社員 → 請求先 → … → 請求書発行元設定
ORDER = (
    "device_category",
    "license_kind",
    "sales_office",
    "distribution_center",
    "tax_type",
    "number_sequence",
    "role",
    "employee",
    "billing_party",
    "medical_institution",
    "delivery_destination",
    "medical_institution_contact",
    "app_user",
    "user_role",
    "credit_limit",
    "sales_license",
    "product",
    "standard_price",
    "contract_price",
    "lot",
    "center_stock",
    "business_calendar",
    "center_operating_day",
    "invoice_issuer",
)


def _rows(path: pathlib.Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return [{name: value if value != "" else None for name, value in row.items()} for row in csv.DictReader(stream)]


def _ensure_batch_user(writer: SqlSeedWriter) -> str:
    """バッチ用の利用者(DC-189)。もうあれば何もしない。"""
    return writer.upsert(
        "app_user",
        {
            "user_id": BATCH_USER_ID,
            "user_type": "バッチ",
            "login_id": BATCH_USER_ID,
            "mfa_required": "false",
            "user_status": "利用中",
        },
    )


def load(engine, seed_dir: pathlib.Path = SEED_DIR) -> list[str]:
    """1 つの取引で入れ、表ごとの件数の行を返す。"""
    present = {path.stem: path for path in seed_dir.glob("*.csv")}
    unknown = sorted(set(present) - set(ORDER))
    if unknown:
        raise StartupError(f"入れる順が決まっていない CSV がある: {', '.join(unknown)}")
    if not present:
        raise StartupError("見本データの CSV が無い（seeds/local）")
    lines = []
    with Session(engine) as session, session.begin():
        writer = SqlSeedWriter(session, Actor(BATCH_USER_ID, "seed-local"))
        _ensure_batch_user(writer)
        for table in (name for name in ORDER if name in present):
            counts = {"added": 0, "updated": 0, "same": 0}
            columns = set(writer.columns(table))
            for number, row in enumerate(_rows(present[table]), start=2):
                if not set(row) <= columns:
                    raise StartupError(f"{table}.csv に表に無い列がある")
                try:
                    counts[writer.upsert(table, row)] += 1
                except Exception as exc:
                    # 例外の文は値を含みうるので、表と行だけを出す
                    raise StartupError(f"{table}.csv の {number} 行目を入れられない（{type(exc).__name__}）") from None
            lines.append(f"{table}: 追加 {counts['added']}・更新 {counts['updated']}・変更なし {counts['same']}")
    return lines


def main() -> int:
    if os.environ.get("APP_ENV") != "local":
        print("APP_ENV=local のときだけ動く", file=sys.stderr)
        return 1
    try:
        db = AdapterSettings.from_env(os.environ).db
        engine = make_engine(host=db.host, port=db.port, database=db.database, user=db.user, password=db.password)
        lines = load(engine)
    except StartupError as error:
        print(f"入れられない: {error}", file=sys.stderr)
        return 1
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
