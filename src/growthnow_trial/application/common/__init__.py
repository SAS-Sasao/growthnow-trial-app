"""処理の流れの共通(MD-12)。時計・取引の単位・業務のエラー。"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass
from typing import ContextManager, Protocol

JST = dt.timezone(dt.timedelta(hours=9))
Clock = Callable[[], dt.datetime]


def system_clock() -> dt.datetime:
    return dt.datetime.now(JST)


def business_date(now: dt.datetime) -> dt.date:
    return now.astimezone(JST).date()


# openapi の x-error-catalog の文言(いまある API が返すもの)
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
    "DESTINATION_LIMIT_OVER": "納品先は 40 までです",
    "GTIN_REQUIRED": "高度管理医療機器は GS1 バーコード番号が要ります",
    "PRICE_NOT_EDITABLE": "承認した契約単価は直せません。新しい適用開始日で登録してください",
    "NOT_PENDING_APPROVAL": "承認待ちではありません",
    "BILLING_TYPE_MISMATCH": "医療機関ごとの請求先には、医療機関を 1 つだけ結び付けられます",
    "CLOSING_GROUP_MISMATCH": "同じ請求先の医療機関と締め日区分が違います",
    "PRICE_PERIOD_OVERLAP": "同じ期間に始まる単価がもうあります",
    "OPERATION_LOG_FAILED": "操作の記録を残せなかったため、処理を取り消しました。もう一度操作してください",
    "INTERNAL_ERROR": "システムの中で誤りが起きました。時間をおいてもう一度操作してください",
}


class BusinessError(Exception):
    """業務のエラー。logged が真なら、呼び出し側でもうログに出した。"""

    def __init__(
        self,
        code: str,
        message: str | None = None,
        field_errors: list[dict[str, str]] | None = None,
        *,
        logged: bool = False,
        login_id: str | None = None,
    ):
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


# 画面の一覧の上限(DC-156)
SCREEN_LIMIT = 1000


def check_result_limit(total: int, message: str | None = None, *, limit: int = SCREEN_LIMIT) -> None:
    """検索の件数が上限を超えたら RESULT_LIMIT_OVER。文言は機能ごとに違うので渡せる。"""
    if total > limit:
        raise BusinessError("RESULT_LIMIT_OVER", message)


def require_in_scope(institution_codes: Collection[str] | None, institution_code: str) -> None:
    """見られる範囲の外は、無いときと同じ NOT_FOUND。None は全部の医療機関を見られる。"""
    if institution_codes is not None and institution_code not in institution_codes:
        raise BusinessError("NOT_FOUND")


def _shown(value) -> str:
    if value is None or value == "":
        return "（空）"
    if isinstance(value, bool):
        return "はい" if value else "いいえ"
    return value.isoformat() if isinstance(value, dt.date) else str(value)


def changes_detail(labels: Mapping[str, str], before: Mapping, after: Mapping) -> str:
    """操作記録の操作内容。変えた項目の日本語名と前後の値(例: 単価 1100.00 → 1050.00)。

    labels の順に、after にあって before と違う項目を並べる。
    """
    return "、".join(
        f"{label} {_shown(before.get(name))} → {_shown(after[name])}"
        for name, label in labels.items()
        if name in after and after[name] != before.get(name)
    )


def changed_names(labels: Mapping[str, str], before: Mapping | None, after: Mapping) -> str:
    """操作記録の操作内容。変えた項目の名前だけ(値は入れない。DC-194)。before が None は新しい行。"""
    before = before or {}
    return "、".join(label for name, label in labels.items() if name in after and after[name] != before.get(name))


@dataclass(frozen=True)
class Actor:
    """行を書く利用者とプログラム(共通カラム)。"""

    user_id: str
    program: str


class OutboxPort(Protocol):
    """送信待ちの行を、業務の更新と同じ取引で足す(DP-06)。"""

    def add(self, channel: str, source_key: str, *, at: dt.datetime, actor: Actor) -> bool:
        """同じ送るキーの行がもうあれば足さずに False。"""


class JobLockPort(Protocol):
    """定時のジョブの二重の起動を止める(DP-05)。"""

    def hold(self, job_id: str) -> ContextManager[bool]:
        """取れたら True を渡し、抜けるときに放す。"""


class UnitOfWork(Protocol):
    """1 つのユースケースで 1 つ開き、成功でコミット・例外でロールバックする(DP-01)。

    持つリポジトリは、使う側のモジュールの型で足す(AuditUnitOfWork・AccessUnitOfWork)。
    """

    def __enter__(self) -> "UnitOfWork": ...

    def __exit__(self, exc_type, exc, tb) -> None: ...
