"""見本の画面に出ない関数の決まり（format.ts・messages.ts）を、社内向けの開発サーバから直に呼んで確かめる。"""
import os
import re

import pytest

# 開発サーバから見た共有のフォルダの場所
SHARED_FS = os.environ.get("WEB_SHARED_FS", "/@fs/app/shared").rstrip("/")

# 読み込めない・例外になる、を値で返す（テストの側で AssertionError にする）
CALL = """async ([base, module, name, calls]) => {
  let fn;
  try { fn = (await import(`${base}/${module}`))[name]; }
  catch (e) { return { missing: String(e) }; }
  if (typeof fn !== 'function') return { missing: `${name} が関数でない` };
  return { results: calls.map(args => {
    try { return { value: fn(...args) }; }
    catch (e) { return { error: String(e) }; }
  }) };
}"""


@pytest.fixture
def call(new_page, urls):
    page = new_page(timezone_id="UTC")  # 端末の時刻の設定に依らないことも見る
    page.goto(urls["internal"] + "/")

    def run(module, name, calls):
        out = page.evaluate(CALL, [SHARED_FS, module, name, calls])
        assert "missing" not in out, f"{module} の {name} を呼べない: {out.get('missing')}"
        return out["results"]

    return run


def test_金額は文字列の小数と大きい整数の桁を落とさない(call):
    results = call("format.ts", "formatMoney", [["12345678901234567.89", {"decimals": 2}], ["9007199254740993"]])
    assert results == [{"value": "12,345,678,901,234,567.89円"}, {"value": "9,007,199,254,740,993円"}]


def test_日時は日本時間で日付と年をまたぐ(call):
    results = call("format.ts", "formatDateTime", [["2026-12-31T15:00:00Z"]])
    assert results == [{"value": "2027/1/1 00:00"}]


def test_メッセージは差し込みが足りないときと無いIDで例外(call, msg):
    full, *bad = call("messages.ts", "message", [
        ["MSG-C08", {"対象": "受注", "上限": "1,000"}],
        ["MSG-C08", {}],
        ["MSG-C08", {"対象": "受注"}],
        ["MSG-C08", {"上限": "1,000"}],
        ["MSG-C99", {}],
    ])
    assert full.get("value", {}).get("text") == msg("MSG-C08", 対象="受注", 上限="1,000"), full
    assert all("error" in r for r in bad), bad


def test_コードから原本の全部の文言を引ける(call, ui, msg):
    values = {"対象": "受注", "番号": "000000000120", "上限": "1,000", "明細番号": "3"}
    coded = [m for m in ui["messages"] if m.get("code") and m.get("status") != "廃止"]
    calls, expected = [], []
    for m in coded:
        inserts = {k: values[k] for k in re.findall(r"\{(.+?)\}", m["text"])}
        calls.append([m["code"], inserts])
        expected.append({"value": {"id": m["id"], "kind": m["kind"], "text": msg(m["id"], **inserts)}})
    assert coded and call("messages.ts", "messageForCode", calls) == expected


def test_コードの文言の差し込みを渡さないと例外にせずC17にする(call, ui, msg):
    need = [m for m in ui["messages"] if m.get("code") and m.get("status") != "廃止" and "{" in m["text"]]
    unexpected = next(m for m in ui["messages"] if m["id"] == "MSG-C17")
    expected = {"value": {"id": "MSG-C17", "kind": unexpected["kind"], "text": msg("MSG-C17")}}
    results = call("messages.ts", "messageForCode", [[m["code"]] for m in need])
    assert need and results == [expected] * len(need)
