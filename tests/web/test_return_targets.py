"""画面一覧の「サーバーのエラーと出し方」「業務のエラーの戻り先」の表と、実装の表（src/web/shared/screen）の照合。

ブラウザも DB も使わない。行の抜けと余りの両方を不合格にする。文の読み取りに迷う行は、読めない行として落とす。
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
STYLE = yaml.safe_load((ROOT / "docs/02-design/02-screens/screens.yaml").read_text(encoding="utf-8"))["style"]
PLACE = ROOT / "src/web/shared/screen"
CODE = re.compile(r"[A-Z]+(?:_[A-Z]+)+")            # 画面ごとの業務のエラー（どれも下線でつながる）
SERVER_CODE = re.compile(r"[A-Z][A-Z_]+[A-Z]")      # FORBIDDEN のような 1 語も含む
SHOWS = {"エラーの窓": "エラーの窓", "注意の窓": "注意の窓", "エラー案内の画面": "エラー案内の画面",
         "一覧の場所": "一覧の場所", "欄の下": "欄の下", "ログインの画面": "ログインの画面",
         "パスワード変更の画面": "パスワード変更の画面"}


def split_top(text, mark):
    """括弧の外の mark で分ける。"""
    out, depth = [""], 0
    for ch in text:
        depth += (ch == "（") - (ch == "）")
        if ch == mark and depth == 0:
            out.append("")
        else:
            out[-1] += ch
    return [x.strip() for x in out if x.strip()]


def screen_rows():
    """{(画面, コード): 戻り先の文}。括弧の中の条件も文のまま残す。"""
    out = {}
    for line in STYLE["業務のエラーの戻り先"]:
        screens, body = line.split(": ", 1)
        for sentence in split_top(body, "。"):
            only = re.match(r"(SC-\d+) の", sentence)
            for part in split_top(sentence, "、"):
                subject, to = part.split(" は", 1) if " は" in part else part.split("は", 1)
                codes = CODE.findall(subject) or re.findall(r"MSG-\d+", subject)
                assert codes, f"読めない行: {part}"
                for screen in [only[1]] if only else screens.split("・"):
                    for code in codes:
                        assert (screen, code) not in out, (screen, code)
                        out[screen, code] = to.strip()
    return out


def server_rows():
    """{コード: {messages, shows}}。画面ごとの業務のエラーの行は、上の表を指すだけなので除く。"""
    out = {}
    for line in STYLE["サーバーのエラーと出し方"]:
        head, body = line.split(": ", 1)
        codes = SERVER_CODE.findall(head)
        if not codes:
            assert head == "画面ごとの業務のエラー", f"読めない行: {line}"
            continue
        for code in codes:
            out[code] = {"messages": sorted(set(re.findall(r"MSG-C\d+", body))),
                         "shows": sorted(v for k, v in SHOWS.items() if k in body)}
    return out


def table(module, name):
    """実装の表を JSON で読む。無ければ None（assert で落とす）。"""
    code = ("const [url, name] = process.argv.slice(1); let v = null;"
            "try { v = (await import(url))[name] ?? null; } catch {} console.log(JSON.stringify(v));")
    done = subprocess.run(["node", "--input-type=module", "-e", code, (PLACE / f"{module}.ts").as_uri(), name],
                          capture_output=True, text=True, timeout=30, check=False)
    return json.loads(done.stdout or "null")


def test_サーバーのエラーと出し方は表の全部の行と同じ():
    built = table("ErrorView", "SERVER_ERRORS")
    assert built is not None, "ErrorView の SERVER_ERRORS が未実装"
    assert {c: {k: sorted(v[k]) for k in ("messages", "shows")} for c, v in built.items()} == server_rows()


def test_業務のエラーの戻り先は表の全部の行と同じ():
    built = table("ReturnTarget", "SCREEN_RETURNS")
    assert built is not None, "ReturnTarget の SCREEN_RETURNS が未実装"
    assert {(s, c): to for s, codes in built.items() for c, to in codes.items()} == screen_rows()


def test_業務のエラーの戻り先は画面のメッセージに出る組だけ():
    """画面詳細の messages に出るコード（共通のエラーを除く）と、戻り先の表の組が、抜けも余りも無く合う。"""
    shown = {}
    for path in sorted((ROOT / "specs/design/sales/screens").glob("SC-*.yaml")):
        spec = yaml.safe_load(path.read_text(encoding="utf-8"))
        for m in spec.get("messages") or []:
            for code in [*CODE.findall(str(m.get("when", ""))), m.get("id")]:
                shown.setdefault(spec["id"], set()).add(code)
    rows, common = set(screen_rows()), set(server_rows())
    extra = sorted((s, c) for s, c in rows if c not in shown.get(s, ()))
    lacking = sorted((s, c) for s, codes in shown.items() for c in codes
                     if c and CODE.fullmatch(c) and c not in common and (s, c) not in rows)
    assert (extra, lacking) == ([], [])
