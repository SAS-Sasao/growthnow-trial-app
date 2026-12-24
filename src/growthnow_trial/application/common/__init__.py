"""処理の流れの共通(MD-12)。時計・取引の単位・業務のエラー。"""
from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

JST = dt.timezone(dt.timedelta(hours=9))
Clock = Callable[[], dt.datetime]


def system_clock() -> dt.datetime:
    return dt.datetime.now(JST)


def business_date(now: dt.datetime) -> dt.date:
    return now.astimezone(JST).date()


# openapi の x-error-catalog の文言(この周の API が返すもの)
MESSAGES: dict[str, str] = {
    "VALIDATION_ERROR": "入力に誤りがあります。印の付いた欄を直してください",
    "UNAUTHENTICATED": "ログインの期限が切れました。ログインし直してください",
    "FORBIDDEN": "この操作をする権限がありません",
    "NOT_FOUND": "見つかりません",
    "VERSION_CONFLICT": "他の人が先に更新しました。読み直してから、もう一度操作してください",
    "LOCK_TIMEOUT": "混み合っています。もう一度操作してください",
    "MASTER_NOT_FOUND": "マスタに無いコードです",
    "DUPLICATE_KEY": "同じコードがもう登録されています",
    "ROLE_NOT_ALLOWED": "この利用者には付けられない役割です",
    "RESULT_LIMIT_OVER": "条件を絞ってください",
    "LOGIN_FAILED": "ログインできませんでした",
    "ACCOUNT_SUSPENDED": "この利用者は止まっています",
    "ACCOUNT_LOCKED": "ログインに続けて失敗したため、15 分間ログインできません",
    "PASSWORD_CHANGE_REQUIRED": "仮のパスワードを使っています。パスワードを変更してから使ってください",
    "PASSWORD_POLICY_VIOLATION": "このパスワードは使えません",
    "CURRENT_PASSWORD_MISMATCH": "今のパスワードが違います",
    "RESET_TOKEN_INVALID": "このリンクは期限が切れたか、もう使われています。もう一度申し込んでください",
    "MAIL_NOT_REGISTERED": "メールアドレスが登録されていないため、案内を送れません",
    "OPERATION_LOG_FAILED": "操作の記録を残せなかったため、処理を取り消しました。もう一度操作してください",
    "INTERNAL_ERROR": "システムの中で誤りが起きました。時間をおいてもう一度操作してください",
}


class BusinessError(Exception):
    """業務のエラー。logged が真なら、呼び出し側でもうログに出した。"""

    def __init__(self, code: str, message: str | None = None,
                 field_errors: list[dict[str, str]] | None = None, *, logged: bool = False,
                 login_id: str | None = None):
        self.code = code
        self.message = message or MESSAGES.get(code, code)
        self.field_errors = field_errors or []
        self.logged = logged
        self.login_id = login_id  # 認証の失敗の操作記録に使う。ログには出さない
        super().__init__(code)


def invalid(field: str, message: str) -> BusinessError:
    return BusinessError("VALIDATION_ERROR", field_errors=[{"field": field, "message": message}])


class ConcurrencyConflict(Exception):
    """楽観ロックの衝突(409)。"""


class LockTimeout(Exception):
    """行を 5 秒で取れない(503)。"""


class DuplicateKey(Exception):
    """一意の制約に当たった(同時の登録)。"""


@dataclass(frozen=True)
class Actor:
    """行を書く利用者とプログラム(共通カラム)。"""

    user_id: str
    program: str


class UnitOfWork(Protocol):
    """1 つのユースケースで 1 つ開き、成功でコミット・例外でロールバックする(DP-01)。

    持つリポジトリは、使う側のモジュールの型で足す(AuditUnitOfWork・AccessUnitOfWork)。
    """

    def __enter__(self) -> "UnitOfWork": ...

    def __exit__(self, exc_type, exc, tb) -> None: ...
