"""共通部品の表（src/web/shared）が設計の原本 ui-parts.yaml と同じか。ブラウザは使わない。"""
import json
import pathlib
import re

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
SHARED = ROOT / "src/web/shared"
TOKENS_CSS = SHARED / "styles/tokens.css"


def ui_parts():
    return yaml.safe_load((ROOT / "docs/02-design/02-screens/ui-parts.yaml").read_text(encoding="utf-8"))


def read(path):
    assert path.is_file(), f"{path.relative_to(ROOT)} がまだ無い"
    return path.read_text(encoding="utf-8")


def strip_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def test_messages_jsonは原本の廃止を除く文言と順まで同じ():
    expected = [{k: m[k] for k in ("id", "kind", "code", "text") if k in m}
                for m in ui_parts()["messages"] if m.get("status") != "廃止"]
    actual = json.loads(read(SHARED / "messages.json"))
    assert actual == expected


def declarations():
    found = {}
    for name, value in re.findall(r"(--[^\s:;{}()]+)\s*:\s*([^;{}]+)", strip_comments(read(TOKENS_CSS))):
        found.setdefault(name, []).append(value.strip())
    return found


def normalize(value):
    value = value.strip().replace('"', "'")
    value = re.sub(r"\s*,\s*", ", ", re.sub(r"\s+", " ", value))
    return value.lower() if value.startswith("#") else value


def expected_tokens(group):
    tokens = ui_parts()["tokens"]
    if group == "color-base":
        return {f"--base-{n}": t["$value"] for n, t in tokens["color"]["base"].items()}
    if group == "color-role":
        # "{color.base.墨}" は var(--base-墨)
        return {f"--color-{n}": "var(--base-%s)" % t["$value"].strip("{}").split(".")[-1]
                for n, t in tokens["color"]["role"].items()}
    out = {}
    for name, token in tokens[group]["base"].items():
        value = token["$value"]
        if isinstance(value, dict):
            value = f"{value['value']}{value['unit']}"
        out[f"--{group}-{name}"] = value
    return out


@pytest.mark.parametrize("group", ["color-base", "color-role", "family", "font", "space", "size"])
def test_tokens_cssの値は原本と同じ(group):
    found = declarations()
    wrong = {}
    for name, value in expected_tokens(group).items():
        actual = found.get(name, [])
        if not actual or any(normalize(a) != normalize(value) for a in actual):
            wrong[name] = {"原本": value, "tokens.css": actual}
    assert wrong == {}


def test_tokens_css以外のcssに色の値とpxを直に書かない():
    read(SHARED / "styles/base.css")
    assert list((SHARED / "parts").rglob("*.module.css")), "parts/ の CSS Modules がまだ無い"
    bad = []
    for path in sorted(SHARED.rglob("*.css")):
        if path == TOKENS_CSS:
            continue
        css = re.sub(r"@media[^{]*", "@media ", strip_comments(path.read_text(encoding="utf-8")))
        pieces = re.split(r"([;{}])", css)
        for text, end in zip(pieces[::2], pieces[1::2]):
            if end == "{" or ":" not in text:  # 選ぶ条件（selector）は見ない
                continue
            value = text.split(":", 1)[1]
            if re.search(r"#[0-9a-fA-F]{3,8}\b|\b(rgba?|hsla?)\(|(?<![\w.])\d*\.?\d+px\b", value):
                bad.append(f"{path.relative_to(ROOT)}: {text.strip()}")
    assert bad == []
