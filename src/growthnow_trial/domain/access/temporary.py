"""仮のパスワードを作る(16 文字。NF-45 の決まりに合うもの。DC-191)。"""

from __future__ import annotations

import secrets

from .password import PasswordPolicy

# 読み違えやすい字(0 O 1 l I)は使わない
_ALPHABET = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
LENGTH = 16


def generate_temporary_password(login_id: str) -> str:
    while True:
        value = "".join(secrets.choice(_ALPHABET) for _ in range(LENGTH))
        if not PasswordPolicy.violations(value, login_id):
            return value
