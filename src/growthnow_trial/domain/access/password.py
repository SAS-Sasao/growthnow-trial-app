"""新しいパスワードの決まり(NF-45・DC-107)。"""

from __future__ import annotations

import functools
import pathlib

MIN_LENGTH = 12
MAX_LENGTH = 64
_LIST = pathlib.Path(__file__).with_name("common_passwords.txt")


@functools.lru_cache(maxsize=1)
def _common() -> frozenset[str]:
    lines = _LIST.read_text(encoding="utf-8").splitlines()
    return frozenset(line.strip().casefold() for line in lines if line.strip())


class PasswordPolicy:
    @staticmethod
    def violations(new_password: str, login_id: str) -> list[str]:
        """合わない理由の並び(空なら合う)。今の値と同じかは、値を持つ認証の仕組みの側で見る。"""
        reasons = []
        if not MIN_LENGTH <= len(new_password) <= MAX_LENGTH:
            reasons.append(f"{MIN_LENGTH} 文字以上 {MAX_LENGTH} 文字以下で入れてください")
        folded = new_password.casefold()
        if folded in _common():
            reasons.append("よく使われるパスワードは使えません")
        if login_id and login_id.casefold() in folded:
            reasons.append("ログイン ID を含むパスワードは使えません")
        return reasons
