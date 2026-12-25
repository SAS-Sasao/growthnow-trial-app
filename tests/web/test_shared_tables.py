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


def split_dark(css):
    """(端末が暗い配色のときの @media の中, それ以外)"""
    dark, rest, pos = [], [], 0
    for head in re.finditer(r"@media[^{]*prefers-color-scheme\s*:\s*dark[^{]*\{", css):
        if head.start() < pos:
            continue
        depth, end = 1, head.end()
        while end < len(css) and depth:
            depth += {"{": 1, "}": -1}.get(css[end], 0)
            end += 1
        rest.append(css[pos:head.start()])
        dark.append(css[head.end():end - 1])
        pos = end
    rest.append(css[pos:])
    return "\n".join(dark), "\n".join(rest)


def declarations(dark=False):
    inside, outside = split_dark(strip_comments(read(TOKENS_CSS)))
    found = {}
    for name, value in re.findall(r"(--[^\s:;{}()]+)\s*:\s*([^;{}]+)", inside if dark else outside):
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
    expected = expected_tokens(group)
    prefix = {"color-base": "--base-", "color-role": "--color-"}.get(group, f"--{group}-")
    assert sorted(n for n in found if n.startswith(prefix)) == sorted(expected)  # 原本から消えた名前を残さない
    wrong = {}
    for name, value in expected.items():
        actual = found.get(name, [])
        if not actual or any(normalize(a) != normalize(value) for a in actual):
            wrong[name] = {"原本": value, "tokens.css": actual}
    assert wrong == {}


def test_tokens_cssの暗い配色の値は原本と同じで役割に漏れが無い():
    color = ui_parts()["tokens"]["color"]
    night = color["暗い配色"]
    assert len(color["role"]) == 15 and sorted(night["role"]) == sorted(color["role"])
    expected = {f"--base-{n}": t["$value"] for n, t in night["base"].items()}
    expected.update({f"--color-{n}": "var(--base-%s)" % t["$value"].strip("{}").split(".")[-1]
                     for n, t in night["role"].items()})
    found = declarations(dark=True)
    assert found, "tokens.css に prefers-color-scheme: dark の指定がまだ無い"
    assert sorted(found) == sorted(expected)  # 漏れも、色のほかの値の差し替えも無い
    wrong = {name: {"原本": value, "tokens.css": found[name]} for name, value in expected.items()
             if any(normalize(a) != normalize(value) for a in found[name])}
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


def enum_values(entity, attribute):
    doc = yaml.safe_load((ROOT / f"specs/design/sales/entities/{entity}.yaml").read_text(encoding="utf-8"))
    kind = next(a["type"] for a in doc["attributes"] if a["name"] == attribute)
    return re.fullmatch(r"enum\((.+)\)", kind).group(1).split(",")


@pytest.mark.parametrize("constant,entity,attribute", [
    ("ORDER_LINE_STATUSES", "EN-025", "状態"),
    ("CAPTURE_METHODS", "EN-036", "読取方法"),
])
def test_区分の値と順はエンティティのenumと同じ(constant, entity, attribute):
    source = re.sub(r"/\*.*?\*/|//[^\n]*", "", read(SHARED / "statuses.ts"), flags=re.S)
    block = re.search(rf"\bconst {constant}\b[^=]*=\s*\[(.*?)\]", source, flags=re.S)
    assert block, f"statuses.ts に {constant} の並びが無い"
    body = block.group(1)
    pattern = r"""\bvalue\s*:\s*["']([^"']+)["']""" if "{" in body else r"""["']([^"']+)["']"""
    assert re.findall(pattern, body) == enum_values(entity, attribute)


def pa02_default(key):
    return next(p for p in ui_parts()["parts"] if p["id"] == "PA-02")["defaults"][key]


def code(file):
    """注釈を除いた中身。"""
    return re.sub(r"/\*.*?\*/|//[^\n]*", "", read(SHARED / file), flags=re.S)


@pytest.mark.parametrize("key,file,prop", [
    ("size", "parts/DataTable.tsx", "pageSize"),
    ("csv_max", "parts/ExportButtons.tsx", "csvMax"),
])
def test_PA02の既定値は原本のdefaultsと同じ(key, file, prop):
    # 引数の分割代入の「名前 = 数」
    found = re.findall(rf"(?<![\w.]){prop}\s*=\s*(\d[\d_]*)\b", code(file))
    assert found and {int(v.replace("_", "")) for v in found} == {pa02_default(key)}


def test_PA02の上限は原本と同じ定数1つを表と小窓が使う():
    table, picker = code("parts/DataTable.tsx"), code("parts/PickerDialog.tsx")
    defined = re.findall(r"\bexport\s+const\s+LIST_LIMIT\s*=\s*(\d[\d_]*)\s*;", table)
    assert [int(v.replace("_", "")) for v in defined] == [pa02_default("max")]
    # 表の既定値は定数。数を直に書いた既定値を残さない
    assert re.findall(r"(?<![\w.])max\s*=\s*([\w]+)", table) == ["LIST_LIMIT"]
    # 小窓は同じ定数を読み込んで、上限の知らせに使う。自分の数や別の定数を持たない
    assert re.search(r"""import\s*\{[^}]*\bLIST_LIMIT\b[^}]*\}\s*from\s*["']\./DataTable["']""", picker)
    assert re.findall(r"上限\s*:\s*([\w]+)", picker) == ["LIST_LIMIT"]
    assert re.findall(r"(?<![\w.])max\s*=\s*\{?\s*(?!LIST_LIMIT\b)\w+", picker) == []
    assert not re.search(r"\b(const|let|var)\s+LIST_LIMIT\b|(?<![\w.])1[_,]?000(?![\w.])", picker)
