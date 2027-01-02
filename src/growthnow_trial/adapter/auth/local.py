"""認証の仕組みの手元の代わり(LocalIdentityProvider。AUTH_MODE=stub のときだけ)。

利用者の一覧(LOCAL_USERS_FILE。見出し login_id,code)と、画面で作ったアカウント・変えたパスワードなどを持つ
LOCAL_FILE_DIR/auth/state.json を合わせて読む。state.json は一時のファイルに書いてから置き換える。
パスワード・受付の値は、ハッシュだけを持つ。
"""

from __future__ import annotations

import contextlib
import csv
import datetime as dt
import fcntl
import hashlib
import hmac
import json
import os
import pathlib
import re
import secrets
import tempfile
import threading

from ...application.access_app.ports import AuthResult
from ...application.common import BusinessError
from ...domain.access import LoginLockPolicy, generate_temporary_password
from ...domain.access.limits import RESET_LIFETIME, may_send_reset, recent_reset_requests, temporary_expired
from ..errors import StartupError
from ..mail import LocalFileMailSender

RESET_PATH = "/password-reset"
_CODE = re.compile(r"[0-9]{6}")  # 利用者の一覧の code
_UNUSABLE = "!"  # どの値も合わない
_SCRYPT = (2**14, 8, 5)  # 新しく作る値の n・r・p
_SCRYPT_OLD = (2**14, 8, 1)  # 値に n・r・p を書いていない(前に作った)値
_PROCESS_LOCK = threading.RLock()
_HELD = threading.local()  # このスレッドが状態のロックを持っているか


def _scrypt(password: str, salt: bytes, params: tuple[int, int, int] = _SCRYPT) -> bytes:
    n, r, p = params
    return hashlib.scrypt(password.encode(), salt=salt, dklen=32, n=n, r=r, p=p)


def _hash(password: str) -> str:
    """scrypt$n$r$p$salt$値。照合は、値と一緒に残した n・r・p で行う。"""
    salt = secrets.token_bytes(16)
    n, r, p = _SCRYPT
    return f"scrypt${n}${r}${p}${salt.hex()}${_scrypt(password, salt).hex()}"


def _verify(password: str, stored: str) -> bool:
    parts = stored.split("$")[1:]
    params = tuple(int(v) for v in parts[:-2]) or _SCRYPT_OLD
    salt, digest = parts[-2:]
    return hmac.compare_digest(_scrypt(password, bytes.fromhex(salt), params), bytes.fromhex(digest))


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _time(value: str | None) -> dt.datetime | None:
    return dt.datetime.fromisoformat(value) if value else None


class LocalIdentityProvider:
    def __init__(self, *, users_file, file_dir, mail_dir, public_urls: dict[str, str], clock):
        self.users_file = pathlib.Path(users_file)
        self.state_dir = pathlib.Path(file_dir) / "auth"
        self.state_file = self.state_dir / "state.json"
        self.mail = LocalFileMailSender(mail_dir)
        self.public_urls = public_urls
        self.clock = clock
        self._codes: dict[str, str] = {}

    # ---------------------------------------------------------------- 一覧と状態
    def load_users(self) -> None:
        codes: dict[str, str] = {}
        if not self.users_file.is_file():
            raise StartupError("利用者の一覧のファイルが無い（LOCAL_USERS_FILE）")
        with self.users_file.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                login_id, code = row.get("login_id"), row.get("code")
                if not login_id or not code:
                    raise StartupError("利用者の一覧の形が違う（見出し login_id,code で 1 行 1 人）")
                if not _CODE.fullmatch(code):
                    raise StartupError(f"利用者の一覧の code は 6 桁の数字: {login_id}")
                if login_id in codes:
                    raise StartupError(f"利用者の一覧に同じ login_id がある: {login_id}")
                codes[login_id] = code
        with self._locked():
            state = self._read()
        duplicated = sorted(k for k, v in state.items() if v.get("account") and k in codes)
        if duplicated:
            raise StartupError(f"利用者の一覧と画面で作ったアカウントに同じ login_id がある: {', '.join(duplicated)}")
        self._codes = codes

    @contextlib.contextmanager
    def _locked(self):
        """入れ子にしない。flock は開き直すと自分を待って止まり、内側の書き込みは外側に消されるので、失敗させる。"""
        if getattr(_HELD, "value", False):
            raise RuntimeError("認証の状態のロックが入れ子になっている")
        self.state_dir.mkdir(parents=True, exist_ok=True)
        with _PROCESS_LOCK, open(self.state_dir / "state.lock", "a+") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            _HELD.value = True
            try:
                yield
            finally:
                _HELD.value = False
                fcntl.flock(handle, fcntl.LOCK_UN)

    def _read(self) -> dict:
        if not self.state_file.exists():
            return {}
        return json.loads(self.state_file.read_text(encoding="utf-8"))

    def _write(self, state: dict) -> None:
        descriptor, name = tempfile.mkstemp(dir=self.state_dir, prefix="state.", suffix=".tmp")
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                json.dump(state, stream, ensure_ascii=False)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(name, self.state_file)
        finally:
            if os.path.exists(name):
                os.unlink(name)

    @contextlib.contextmanager
    def _state(self):
        """状態を読んで直し、抜けるときに書く。"""
        with self._locked():
            state = self._read()
            yield state
            self._write(state)

    def _write_and_mail(self, state: dict, before: dict, to: str, subject: str, body: str) -> None:
        """状態を書いてから送る。送れなければ状態を戻す。"""
        self._write(state)
        try:
            self.mail.send(to, subject, body)
        except Exception:
            self._write(before)
            raise

    def _exists(self, state: dict, login_id: str) -> bool:
        entry = state.get(login_id, {})
        if entry.get("removed"):
            return False
        return login_id in self._codes or bool(entry.get("account"))

    def _matches(self, login_id: str, entry: dict, password: str) -> bool:
        """どの場合も scrypt の計算を 1 回する(登録の有無で時間を変えない)。"""
        stored = entry.get("password")
        if stored and stored != _UNUSABLE:
            return _verify(password, stored)
        _scrypt(password, b"0" * 16)
        code = None if stored or entry.get("removed") else self._codes.get(login_id)
        return code is not None and hmac.compare_digest(code.encode(), password.encode())

    def _expired_temporary(self, entry: dict, now: dt.datetime) -> bool:
        return bool(entry.get("temporary")) and temporary_expired(_time(entry.get("temporary_issued_at")), now)

    @staticmethod
    def _locked_now(entry: dict, now: dt.datetime) -> bool:
        return LoginLockPolicy.is_locked(_time(entry.get("locked_until")), now)

    @staticmethod
    def _count_failure(entry: dict, now: dt.datetime) -> None:
        failures, until = LoginLockPolicy.register_failure(
            entry.get("failures", 0), _time(entry.get("locked_until")), now
        )
        entry["failures"] = failures
        entry["locked_until"] = until.isoformat() if until else None

    @staticmethod
    def _reset_failures(entry: dict) -> None:
        entry["failures"] = 0
        entry["locked_until"] = None

    def _set_password(self, entry: dict, password: str, *, temporary: bool) -> None:
        entry["password"] = _hash(password)
        entry["temporary"] = temporary
        entry["temporary_issued_at"] = self.clock().isoformat() if temporary else None
        entry.pop("reset", None)

    # ---------------------------------------------------------------- ログイン
    def authenticate(self, login_id: str, password: str) -> AuthResult:
        now = self.clock()
        with self._locked():
            state = self._read()
            known = self._exists(state, login_id)
            entry = state.get(login_id, {})
            if known and self._locked_now(entry, now):
                _scrypt(password, b"0" * 16)
                raise BusinessError("ACCOUNT_LOCKED", login_id=login_id)
            ok = self._matches(login_id, entry, password) and known and not self._expired_temporary(entry, now)
            if known:
                entry = state.setdefault(login_id, entry)
                if ok:
                    self._reset_failures(entry)
                else:
                    self._count_failure(entry, now)
            self._write(state)  # 登録の無い ID でも同じだけ書く
        if not ok:
            raise BusinessError("LOGIN_FAILED", login_id=login_id)
        return AuthResult(login_id, temporary=bool(entry.get("temporary")), disabled=bool(entry.get("disabled")))

    def verify_current_password(self, login_id: str, password: str) -> None:
        """パスワード変更の今のパスワード。誤りはログインの失敗と同じ回数に数える。"""
        now = self.clock()
        with self._state() as state:
            entry = state.setdefault(login_id, {})
            locked = self._locked_now(entry, now)
            ok = not locked and self._matches(login_id, entry, password) and not self._expired_temporary(entry, now)
            if not ok and not locked:
                self._count_failure(entry, now)
                locked = self._locked_now(entry, now)
        if locked:
            raise BusinessError("ACCOUNT_LOCKED")
        if not ok:
            raise BusinessError("CURRENT_PASSWORD_MISMATCH")

    def is_current_password(self, login_id: str, password: str) -> bool:
        with self._locked():
            return self._matches(login_id, self._read().get(login_id, {}), password)

    def change_password(self, login_id: str, current: str, new: str) -> None:
        with self._state() as state:
            entry = state.setdefault(login_id, {})
            if not self._matches(login_id, entry, current):
                raise BusinessError("CURRENT_PASSWORD_MISMATCH")
            self._set_password(entry, new, temporary=False)
            self._reset_failures(entry)

    # ---------------------------------------------------------------- アカウント
    def create_account(self, login_id: str, email: str, password: str, *, user_type: str | None = None) -> None:
        with self._locked():
            state = self._read()
            if self._exists(state, login_id):
                raise ValueError("account already exists")
            before = dict(state)
            entry = {"account": login_id not in self._codes, "email": email}
            self._set_password(entry, password, temporary=True)
            state[login_id] = entry
            self._write_and_mail(
                state, before, email, "仮のパスワードのお知らせ", self._temporary_body(login_id, password, user_type)
            )

    def issue_temporary_password(self, login_id: str, *, email: str, user_type: str) -> None:
        password = generate_temporary_password(login_id)
        with self._locked():
            state = self._read()
            before = json.loads(json.dumps(state))
            entry = state.setdefault(login_id, {})
            entry.pop("removed", None)
            if login_id not in self._codes:
                entry["account"] = True
            entry["email"] = email
            self._set_password(entry, password, temporary=True)
            self._write_and_mail(
                state, before, email, "仮のパスワードのお知らせ", self._temporary_body(login_id, password, user_type)
            )

    def _temporary_body(self, login_id: str, password: str, user_type: str | None) -> str:
        url = self.public_urls.get(user_type or "")
        lines = [
            "仮のパスワードを発行しました。",
            f"仮のパスワード: {password}",
            "",
            "有効な期間は発行から 7 日です。最初のログインで新しいパスワードに変えてください。",
            f"ログイン ID: {login_id}",
        ]
        if url:
            lines.append(f"ログイン: {url}/login")
        return "\n".join(lines) + "\n"

    def change_login_id(self, login_id: str, new_login_id: str) -> None:
        """コミットの失敗の後のやり直し(この ID から変えた先がもう新しい ID)は、何も変えずに成功にする。"""
        with self._state() as state:
            if self._exists(state, new_login_id):
                renamed = state.get(new_login_id, {}).get("renamed_from") == login_id
                if renamed and not self._exists(state, login_id):
                    return
                raise ValueError("account already exists")
            if not self._exists(state, login_id):
                return
            entry = state.pop(login_id, {})
            if not entry.get("password") and login_id in self._codes:
                self._set_password(entry, self._codes[login_id], temporary=False)
            if login_id in self._codes:
                state[login_id] = {"removed": True}
            entry["account"] = new_login_id not in self._codes
            entry.pop("reset", None)
            entry["renamed_from"] = login_id
            state[new_login_id] = entry

    def change_email(self, login_id: str, email: str, *, old_email: str | None = None) -> None:
        """使っていない再設定のリンクと仮のパスワードを無効にし、前のアドレスへ知らせる(DC-191)。"""
        with self._locked():
            state = self._read()
            before = json.loads(json.dumps(state))
            entry = state.setdefault(login_id, {})
            entry["email"] = email
            entry.pop("reset", None)
            if entry.get("temporary"):
                entry["password"] = _UNUSABLE
                entry["temporary"] = False
                entry["temporary_issued_at"] = None
            if old_email:
                self._write_and_mail(
                    state,
                    before,
                    old_email,
                    "メールアドレスが変わりました",
                    "登録のメールアドレスが変わりました。心当たりが無いときは、問合せの窓口へ連絡してください。\n",
                )
            else:
                self._write(state)

    def disable_account(self, login_id: str) -> None:
        with self._state() as state:
            state.setdefault(login_id, {})["disabled"] = True

    def enable_account(self, login_id: str) -> None:
        with self._state() as state:
            state.setdefault(login_id, {})["disabled"] = False

    def delete_account(self, login_id: str) -> None:
        with self._state() as state:
            state.pop(login_id, None)

    # ---------------------------------------------------------------- 再設定
    def request_password_reset(self, login_id: str, *, email: str, user_type: str) -> None:
        """リンクは新しいものだけが使える。案内は同じログイン ID に 1 時間に 5 通まで(DC-188)。"""
        now = self.clock()
        with self._locked():
            state = self._read()
            usable = self._exists(state, login_id) and not state.get(login_id, {}).get("disabled")
            sent = recent_reset_requests(map(_time, state.get(login_id, {}).get("reset_sent", [])), now)
            if not usable or not may_send_reset(sent):
                self._write(state)  # 送らない申込でも同じだけ書く
                return
            before = json.loads(json.dumps(state))
            entry = state.setdefault(login_id, {})
            token = secrets.token_urlsafe(32)
            entry["reset"] = {"token_hash": _digest(token), "expires_at": (now + RESET_LIFETIME).isoformat()}
            entry["reset_sent"] = [*(t.isoformat() for t in sent), now.isoformat()]
            link = f"{self.public_urls[user_type]}{RESET_PATH}?token={token}"
            self._write_and_mail(
                state,
                before,
                email,
                "パスワードの再設定のご案内",
                "パスワードの再設定の申込を受け付けました。次のリンクは 30 分以内に 1 回だけ使えます。\n"
                f"{link}\nログイン ID: {login_id}\n心当たりが無いときは、このメールを破棄してください。\n",
            )

    def note_reset_request(self, login_id: str) -> None:
        """案内を送らない申込。状態は変えずに、送る申込と同じ 1 回だけ書く。"""
        with self._state():
            pass

    def find_reset_token(self, token: str) -> str | None:
        with self._locked():
            return self._reset_owner(self._read(), token)

    def _reset_owner(self, state: dict, token: str) -> str | None:
        """使える受付の値の持ち主。ロックの中からも呼ぶので、状態は引数で受ける。"""
        now = self.clock()
        hashed = _digest(token)
        for login_id, entry in state.items():
            reset = entry.get("reset")
            if (
                reset
                and hmac.compare_digest(reset["token_hash"], hashed)
                and not entry.get("disabled")
                and now < _time(reset["expires_at"])
            ):
                return login_id
        return None

    def set_new_password(self, token: str, new_password: str) -> None:
        with self._locked():
            state = self._read()
            login_id = self._reset_owner(state, token)
            if login_id is None:
                raise BusinessError("RESET_TOKEN_INVALID")
            entry = state[login_id]
            self._set_password(entry, new_password, temporary=False)
            self._reset_failures(entry)
            self._write(state)

    # ---------------------------------------------------------------- ロックと状態
    def unlock(self, login_id: str) -> None:
        """ロック中のときだけ、回数とロックを戻す。"""
        now = self.clock()
        with self._state() as state:
            entry = state.get(login_id)
            if entry and self._locked_now(entry, now):
                self._reset_failures(entry)

    def status(self, login_id: str) -> dict:
        with self._locked():
            entry = self._read().get(login_id, {})
        locked = self._locked_now(entry, self.clock())
        return {
            "password_managed": True,
            "locked": locked,
            "locked_until": _time(entry.get("locked_until")) if locked else None,
            "temporary_password": bool(entry.get("temporary")),
        }
