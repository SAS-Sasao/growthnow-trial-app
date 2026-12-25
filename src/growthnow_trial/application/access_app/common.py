"""認証の仕組みに頼む処理の段の順と失敗の扱い(DC-178・DC-189)。

段の順は 検査 → 版の比較と更新 → 操作記録 → セッションの削除 → 認証の仕組みに頼む → コミット。
"""
from __future__ import annotations

import hashlib
import logging
from collections.abc import Callable

from ..common import BusinessError
from .ports import AccessUnitOfWorkFactory

log = logging.getLogger("growthnow_trial.access")


def session_hash(session_id: str) -> str:
    return hashlib.sha256(session_id.encode()).hexdigest()


class ProviderCalls:
    """認証の仕組みへの依頼。失敗は 500 INTERNAL_ERROR にして取引ごと戻す。

    undo は、後の依頼が失敗したときに、済んだ依頼を戻す呼び出し(戻せない依頼は渡さない)。
    コミットの失敗でも戻すのは undo_on_commit を付けた依頼(作成)だけで、ほかは認証の側の変更を残す(DC-178)。
    """

    def __init__(self):
        self.asked = False
        self.undos: list[tuple[Callable[[], None], bool]] = []  # (戻す呼び出し, コミットの失敗でも戻すか)
        self.kept_on_commit = 0  # コミットが失敗しても戻さない依頼の数

    def __call__(self, method: Callable, *args, undo: Callable[[], None] | None = None,
                 undo_on_commit: bool = False, **kwargs):
        try:
            result = method(*args, **kwargs)
        except BusinessError:
            raise
        except Exception as exc:
            log.error("認証の仕組みへの依頼が失敗した（%s）", type(exc).__name__)
            raise BusinessError("INTERNAL_ERROR", logged=True) from exc
        self.asked = True
        if undo is not None:
            self.undos.append((undo, undo_on_commit))
        if undo is None or not undo_on_commit:
            self.kept_on_commit += 1
        return result

    def undo_all(self, *, commit_failed: bool = False) -> bool:
        """済んだ依頼を逆の順に戻す。1 つが失敗しても残りは戻す。戻そうとした分を全部戻せたら True。"""
        done = True
        for undo, on_commit in reversed(self.undos):
            if commit_failed and not on_commit:
                continue
            try:
                undo()
            except Exception as exc:  # noqa: BLE001
                log.error("認証の仕組みの戻しが失敗した（%s）", type(exc).__name__)
                done = False
        return done


def run_with_provider(uow_factory: AccessUnitOfWorkFactory, work: Callable):
    """work(uow, ask) を 1 つの取引で行う。

    途中の依頼が失敗したら済んだ依頼を戻す。コミットが失敗したら作成だけを戻す。
    """
    ask = ProviderCalls()
    try:
        with uow_factory() as uow:
            return work(uow, ask)
    except BusinessError:
        ask.undo_all()
        raise
    except Exception as exc:
        if not ask.asked:
            raise
        undone = ask.undo_all(commit_failed=True)
        if not undone:
            outcome = "失敗"
        elif not ask.kept_on_commit:
            outcome = "済"
        else:
            outcome = "無し（認証の側の変更は残る）"
        log.error("認証の仕組みへ頼んだ後のコミットが失敗した（%s）。認証の側の戻し: %s", type(exc).__name__, outcome)
        raise BusinessError("INTERNAL_ERROR", logged=True) from exc
