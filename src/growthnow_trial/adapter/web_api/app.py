"""起動の確認用の仮のサーバ。GET /health だけを返す。

実装チームが FastAPI（TS-14）の入口に置き換える前提。TS-14 は status: 案 なので、
環境には持ち込まず、標準ライブラリと psql（接続先は PG* の環境変数）だけで作っている。
"""
from __future__ import annotations

import json
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def db_ok() -> bool:
    """DB に select 1 を投げて答えが返るか。"""
    try:
        done = subprocess.run(
            ["psql", "-XtAqc", "select 1"],
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return done.returncode == 0 and done.stdout.strip() == "1"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802（基底クラスの名前）
        if self.path == "/health":
            ok = db_ok()
            self._send(200 if ok else 503, {"status": "ok" if ok else "ng", "db": "ok" if ok else "ng"})
        else:
            self._send(404, {"status": "not found"})

    def _send(self, code: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main() -> None:
    # コンテナの中では全ての口で受ける。手元に出すのは compose.yaml の 127.0.0.1 だけ
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()


if __name__ == "__main__":
    main()
