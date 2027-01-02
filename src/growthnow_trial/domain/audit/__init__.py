"""操作記録(MD-10)。"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

CREATE = "登録"
UPDATE = "変更"
CANCEL = "取り消し"
OUTPUT = "出力"
VIEW = "参照"
LOGIN = "ログイン"
LOGOUT = "ログアウト"
OPERATION_KINDS = (CREATE, UPDATE, CANCEL, OUTPUT, VIEW, LOGIN, LOGOUT)

SUCCESS = "成功"
DENIED = "拒否"
RESULTS = (SUCCESS, DENIED)

RETENTION_YEARS = 5


@dataclass(frozen=True)
class OperationLog:
    user_id: str | None
    operated_at: dt.datetime
    operation_type: str
    function_id: str
    result: str = SUCCESS
    login_id_input: str | None = None
    target_table: str | None = None
    target_key: str | None = None
    institution_code: str | None = None
    operation_detail: str | None = None
    client_address: str | None = None


def retention_limit(now: dt.datetime) -> dt.datetime:
    """この時刻より前の操作記録は保存期間を過ぎている(5 年)。"""
    try:
        return now.replace(year=now.year - RETENTION_YEARS)
    except ValueError:  # 2 月 29 日
        return now.replace(year=now.year - RETENTION_YEARS, day=28)
