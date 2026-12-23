"""手元の開発環境の確かめ: WeasyPrint（TS-08・DC-094）で日本語の PDF が作れる。

OS の部品（Pango）と日本語のフォント（fonts-noto-cjk）はコンテナのイメージにだけ入れるので、
無い所（PC の上・CI）では飛ばす。回し方は docker/README.md。
"""
from __future__ import annotations

import shutil
import subprocess

import pytest

FONT = "Noto Sans CJK JP"
TEXT = "請求書 医療法人 御中 ご請求金額 １２３，４５６円（税込）ロット番号"


def has_font() -> bool:
    if not shutil.which("fc-list"):
        return False
    out = subprocess.run(["fc-list", f":family={FONT}", "family"], capture_output=True, text=True).stdout
    return FONT in out


def test_japanese_pdf_uses_noto_sans_cjk_jp() -> None:
    if not has_font():
        pytest.skip(f"{FONT} が無い（コンテナの中で回す）")
    try:
        from weasyprint import HTML
    except (ImportError, OSError) as e:  # OSError は Pango などの OS の部品が無いとき
        pytest.skip(f"WeasyPrint を読めない: {e}")
    pymupdf = pytest.importorskip("pymupdf")

    html = f'<html lang="ja"><body style="font-family: \'{FONT}\'"><p>{TEXT}</p></body></html>'
    pdf = HTML(string=html).write_pdf()

    with pymupdf.open(stream=pdf, filetype="pdf") as doc:
        assert doc.page_count == 1
        # 文字が取り出せる（空白の入り方は問わない）
        assert "".join(TEXT.split()) == "".join(doc[0].get_text().split())
        # 別の書体への置き換え（豆腐の元）が無い
        names = [f[3] for f in doc[0].get_fonts()]
        assert names and all("Noto-Sans-CJK-JP" in n for n in names), names
