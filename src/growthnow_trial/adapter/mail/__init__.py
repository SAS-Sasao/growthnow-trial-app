"""メールの送信の手元の代わり(MD-25 の LocalFileMailSender)。送らずに 1 通 1 ファイルで書き出す。"""
from __future__ import annotations

import os
import pathlib
import time
import uuid
from email.message import EmailMessage
from email.utils import formatdate

SENDER = "no-reply@example.invalid"


class LocalFileMailSender:
    def __init__(self, mail_dir):
        self.mail_dir = pathlib.Path(mail_dir)

    def send(self, to: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"] = SENDER
        message["To"] = to
        message["Subject"] = subject
        message["Date"] = formatdate(localtime=True)
        message.set_content(body, cte="8bit")
        self.mail_dir.mkdir(parents=True, exist_ok=True)
        name = f"{time.time_ns():020d}-{uuid.uuid4().hex}.eml"
        temporary = self.mail_dir / f".{name}.tmp"
        temporary.write_bytes(message.as_bytes())
        os.replace(temporary, self.mail_dir / name)
