"""手元の利用者の見本（DC-101 の形）と、DB に入れる利用者のログイン ID が合っている。"""
from __future__ import annotations

import csv
import pathlib
import re

DOCKER = pathlib.Path(__file__).resolve().parents[2] / "docker"


def rows() -> list[list[str]]:
    with (DOCKER / "local-users.csv.example").open(encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def test_sample_has_dc101_format() -> None:
    head, *body = rows()
    assert head == ["login_id", "code"]
    assert body
    ids = [r[0] for r in body]
    assert len(ids) == len(set(ids))
    assert all(len(r) == 2 and re.fullmatch(r"[0-9]{6}", r[1]) for r in body)
    assert all(i.endswith("@example.com") for i in ids)  # 架空の値だけ


def test_seed_inserts_the_same_login_ids() -> None:
    sql = (DOCKER / "seed-local-users.sql").read_text(encoding="utf-8")
    users = sql[sql.index('INSERT INTO :"t_user"'):sql.index("COMMIT;")]
    assert sorted(re.findall(r"'([^']+@example\.com)'", users)) == sorted(r[0] for r in rows()[1:])
