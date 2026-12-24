"""古いパスワードのログインと再設定が重なる順（DC-188「成功したら本人のセッションを全部消す」）。

認証の部品を包んで片方を途中で止め、もう片方を進めてから放す。待ちには全部、上限を付ける。
直し方が行のロックで順に並べる形なら、後の側は止めた側を待つので、上限まで待ってから放す。
"""
from __future__ import annotations

import threading

from review_fixtures import access_db_name, db, env  # noqa: F401  fixture

from password_support import confirm, hospital, issue_link, try_login

NEW = "Kakuu-pass-2027"
HOLD = 20       # 止めた側が放されるのを待つ上限（秒）
BLOCKED = 2.5   # 後の側が終わるのを待つ上限。DB の行を待つ上限（5 秒）より短くする


class Pause:
    """包んだ呼び出しの 1 回目だけを、when（"前"・"後"）で止める。"""

    def __init__(self, monkeypatch, target, name, when):
        self.reached, self.release = threading.Event(), threading.Event()
        original = getattr(target, name)

        def wrapper(*args, **kwargs):
            first = not self.reached.is_set()
            if first and when == "前":
                self._hold()
            result = original(*args, **kwargs)
            if first and when == "後":
                self._hold()
            return result

        monkeypatch.setattr(target, name, wrapper)

    def _hold(self):
        self.reached.set()
        assert self.release.wait(HOLD), "止めた側が放されない"


class Request(threading.Thread):
    def __init__(self, call):
        super().__init__(daemon=True)
        self.call, self.response, self.error = call, None, None

    def run(self):
        try:
            self.response = self.call()
        except BaseException as error:  # 別のスレッドの失敗を本体へ渡す
            self.error = error

    def done(self):
        self.join(HOLD)
        assert not self.is_alive(), "要求が終わらない"
        assert self.error is None, repr(self.error)
        return self.response


def overlap(pause, held_call, other_call):
    held = Request(held_call)
    held.start()
    try:
        assert pause.reached.wait(HOLD), "止める所まで進まない"
        other = Request(other_call)
        other.start()
        other.join(BLOCKED)
    finally:
        pause.release.set()
    return held.done(), other.done()


def test_古いパスワードの本人確認の直後に再設定が済んでも古いパスワードのセッションは残らない(env, db, monkeypatch):
    user = hospital(env)
    token = issue_link(env, user)
    pause = Pause(monkeypatch, env.spy._inner, "authenticate", "後")

    login, reset = overlap(pause, lambda: try_login(env, user, user.code), lambda: confirm(env, user, token, NEW))

    assert reset.status_code == 204, reset.text
    assert login.status_code in (200, 401), login.text
    assert db.sessions(user.user_id) == []


def test_再設定の途中で古いパスワードのログインが来ても古いパスワードのセッションは残らない(env, db, monkeypatch):
    user = hospital(env)
    token = issue_link(env, user)
    pause = Pause(monkeypatch, env.spy._inner, "set_new_password", "前")

    reset, login = overlap(pause, lambda: confirm(env, user, token, NEW), lambda: try_login(env, user, user.code))

    assert reset.status_code == 204, reset.text
    assert login.status_code in (200, 401), login.text
    assert db.sessions(user.user_id) == []
