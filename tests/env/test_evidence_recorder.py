"""証跡の記録係への差し替え（docker/evidence_recorder.py）と、成績書の備考（docker/evidence_books.py）の確かめ。Docker と画面は使わない。

汎用版の証跡の道具（evidence_capture・evidence_book）が要る確かめは、道具の無い版では理由を出して飛ばす。
"""
from __future__ import annotations

import importlib.util
import json
import os
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
TOOLS = pathlib.Path(os.environ.get("EVIDENCE_TOOLS", ROOT / "tools"))
needs_tools = pytest.mark.skipif(not (TOOLS / "evidence_capture.py").exists(),
                                 reason="証跡の道具がまだ案件に無い（EVIDENCE_TOOLS で場所を渡すと回る）")


def load(name):
    spec = importlib.util.spec_from_file_location(name + "_under_test", ROOT / f"docker/{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------- 前を取り直すか
@pytest.mark.parametrize("first, prep, login, changed, expected", [
    (True, False, False, False, True),      # 準備の後で初めて画面を開いた
    (True, True, False, False, True),
    (True, False, True, False, False),      # ログインの失敗を重ねている（数を消さない）
    (True, True, True, False, True),        # ログインの後に準備のデータを足した
    (True, True, False, True, False),       # 画面で変えた後は、変えた分を消さない
    (True, False, False, True, False),
    (False, False, False, False, False),    # 2 番目からの手順は、前の手順の後が前
    (False, True, False, False, True),
    (False, True, True, True, False),
])
def test_画面を開く時に前を取り直すのは業務の変更が無い間だけ(first, prep, login, changed, expected):
    assert load("evidence_recorder").retakes(first, prep, login, changed) is expected


# ---------------------------------------------------------------- 実際の欄の文
@pytest.mark.parametrize("raw, shown", [
    ('API 403 {"type":"about:blank","title":"この操作をする権限がありません","status":403,"code":"FORBIDDEN",'
     '"errors":[],"correlation_id":"1b2c"}・利用者役割 [\'SALES_ADMIN\']',
     "API 403 FORBIDDEN「この操作をする権限がありません」・利用者役割 営業事務"),
    ("利用状態 利用中・http://127.0.0.1:25173/menu", "利用状態 利用中・/menu の画面"),
    ("2 回ともメニューが開いた: ['メニュー', 'メニュー']", "2 回ともメニューが開いた: メニュー・メニュー"),
    ("受注明細 []", "受注明細 無し"),
    ("画面の文「保存しました」", "画面の文「保存しました」"),
])
def test_実際の欄は応答の生の形を1行の文にする(raw, shown):
    assert load("evidence_recorder").plain(raw, {"SALES_ADMIN": "営業事務"}) == shown


def test_役割の名前は長い記号の中を置き換えない():
    plain = load("evidence_recorder").plain
    assert plain("SALES_ADMIN と SALES", {"SALES": "営業", "SALES_ADMIN": "営業事務"}) == "営業事務 と 営業"
    assert plain("SALES_X", {"SALES": "営業"}) == "SALES_X"


# ---------------------------------------------------------------- DB の前後
def test_1回の問合せで全部の表を読み表の名前を引用符で囲む():
    sql = load("evidence_recorder").snapshot_sql([("return", ["return_no"]), ("job_log", [])], 200)
    assert 'from "return"' in sql and 'order by "return_no" desc' in sql and "limit 200" in sql
    assert sql.count(";") == 0


LOG = [{"log_no": n, "operation_type": t} for n, t in ((5, "参照"), (4, "変更"), (3, "参照"), (2, "登録"), (1, "登録"))]


def test_操作記録は手順の間に増えた行だけを載せ条件を書き添える():
    chosen = load("evidence_recorder").chosen
    before, after = {"operation_log": (LOG[3:], 2)}, {"operation_log": (LOG, 5)}
    [(entry, old, new)] = chosen(before, after, "利用者を直す", {}, 200)
    assert entry == {"table": "operation_log", "where": "log_no > 2 and operation_type <> '参照'"}
    assert old == ([], 0) and new == ([LOG[1]], 1)
    [(entry, _, new)] = chosen(before, after, "種別 参照の操作記録が 2 件増える", {}, 200)
    assert entry["where"] == "log_no > 2" and new[1] == 3


def test_変わった表と期待値が名指しする表を載せほかの変わらない表は省く():
    chosen = load("evidence_recorder").chosen
    same, moved = ([{"id": 1}], 1), ([{"id": 2}, {"id": 1}], 2)
    names = {"app_user": "利用者", "session": "セッション", "employee": "社員", "job_log": "ジョブ記録"}
    before = {"app_user": same, "session": same, "employee": same, "job_log": ([], 0)}
    after = {**before, "app_user": moved}
    assert [e["table"] for e, _, _ in chosen(before, after, "セッションは残る", names, 200)] == ["app_user", "session"]
    # 何も変わらず名指しも無ければ、行のある表の全部で、変わらないことを示す
    assert [e["table"] for e, _, _ in chosen(before, before, "断る", names, 200)] == ["app_user", "session", "employee"]


def test_行が上限を超える表は新しい行だけと書き添える():
    before = {"product": ([{"id": 1}], 201)}
    [(entry, _, _)] = load("evidence_recorder").chosen(before, {"product": ([{"id": 2}], 202)}, "", {}, 200)
    assert entry == {"table": "product", "newest": 200}


def test_時刻は画面と同じ日本時間で欄に収まる形にする():
    module = load("evidence_recorder")
    assert module.local_log('api-1  | 2027-01-02T14:31:08.638060366Z INFO: "GET /x HTTP/1.1" 200') == \
        'api-1  | 2027-01-02T23:31:08.638+09:00 INFO: "GET /x HTTP/1.1" 200'
    assert module.local_row({"at": "2027-01-02T23:31:09.52159+09:00", "on": "2027-01-02", "n": 3, "memo": "x"}) == \
        {"at": "2027-01-02 23:31:09.52159", "on": "2027-01-02", "n": 3, "memo": "x"}


def test_登録と更新の共通の列は省き省いた事を実施の環境に書く():
    module = load("evidence_recorder")
    assert module.local_row({"id": 1, "created_by": "a", "updated_at": "b", "updated_program": "c", "version": 2}) == {"id": 1, "version": 2}
    assert "created_" in module.SHOWN and "updated_" in module.SHOWN and "セッション" in module.SHOWN


def test_ログインを確かめないパターンは使った時刻だけが動いたセッションを載せない():
    chosen = load("evidence_recorder").chosen
    names = {"session": "セッション", "app_user": "利用者"}
    before = {"session": ([{"id": 1, "last_accessed_at": "a", "expires_at": "b", "version": 1}], 1), "app_user": ([{"id": 1}], 1)}
    after = {"session": ([{"id": 1, "last_accessed_at": "c", "expires_at": "d", "version": 1}], 1), "app_user": ([{"id": 2}], 1)}
    assert [e["table"] for e, _, _ in chosen(before, after, "登録できる", names, 200)] == ["app_user"]
    assert [e["table"] for e, _, _ in chosen(before, after, "ログインできる", names, 200)] == ["session", "app_user"]
    gone = {**after, "session": ([], 0)}
    assert [e["table"] for e, _, _ in chosen(before, gone, "登録できる", names, 200)] == ["session", "app_user"]


@pytest.mark.parametrize("opened, prepared, method, path, expected", [
    (False, False, "POST", "/api/internal/users", (True, False)),          # 画面を開く前の登録は、前提のデータ
    (True, False, "POST", "/api/internal/users", (False, True)),           # 開いた後の登録は、手順の操作
    (True, True, "POST", "/api/internal/users", (True, False)),            # 準備の補助の中
    (True, False, "GET", "/api/internal/users", (False, False)),
    (True, False, "POST", "/api/auth/local/login", (False, False)),
])
def test_APIの呼び出しが前提か手順の操作か(opened, prepared, method, path, expected):
    assert load("evidence_recorder").call_kind(opened, prepared, method, path) == expected


@pytest.mark.parametrize("text, expected", [("利用者 1 件ができる", False), ("止めた利用者はログインできない", True),
                                            ("セッションは 0 行", True), ("ロックが解ける", True), ("仮のパスワード", True),
                                            ("同じログイン ID は登録できない", False)])
def test_ログインを確かめるパターンだけログインの行を載せる(text, expected):
    assert load("evidence_recorder").about_login(text) is expected


# ---------------------------------------------------------------- 記録係
class Page:
    def screenshot(self, path, **options):
        pathlib.Path(path).write_bytes(b"png")


@pytest.fixture
def recorder(monkeypatch):
    module = load("evidence_recorder")
    monkeypatch.setattr(module, "roles", lambda: {})
    return module


@needs_tools
def test_手順と期待が道具の記録の形で残りNGでも行を残して落ちる(recorder, tmp_path):
    counts = iter(range(1, 50))

    def run(args):
        if "logs" in args:
            return 'api-1  | 2027 INFO "GET /health HTTP/1.1" 200\napi-1  | 2027 INFO "POST /api/x HTTP/1.1" 201\n'
        if "information_schema" in args[-1]:
            return "operation_log\n"
        # PostgreSQL の json_agg は、行の間に改行を入れて返す
        return f'{{"operation_log" : {{"rows" : [{{"log_no": {next(counts)}, "operation_type": "登録"}}, \n {{"log_no": 0, "operation_type": "登録"}}], "total" : 2}}}}\n'

    take = recorder.Take(tmp_path, {"spec_tag": "spec/v7", "commit": "8b193a8d", "executor": "自動実行",
                                    "started": "2027-01-03T00:00:00+09:00"}, runner=run)
    case = take.case("IT-18", "P1")
    case.step(Page(), 1)
    with pytest.raises(AssertionError, match="IT-18 P1 期待 1"):
        case.expect(Page(), 1, False, "セッション +0 行")
    rows = [json.loads(line) for line in (tmp_path / "results.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [(r["kind"], r["no"], r.get("result")) for r in rows] == [("begin", 1, None), ("step", 1, None), ("expect", 1, "NG")]
    assert {"image", "log", "db"} <= set(rows[1]) and all(r["run_sha"] and r["spec_sha"] for r in rows)
    log = (tmp_path / rows[1]["log"]).read_text(encoding="utf-8")
    assert "POST /api/x" in log and "/health" not in log
    table = json.loads((tmp_path / rows[1]["db"]).read_text(encoding="utf-8"))["tables"][0]
    assert table["before"] != table["after"] and not table["truncated"]


@needs_tools
def test_手順の途中で止まったら次の手順に止まった印を残す(recorder, tmp_path):
    take = recorder.Take(tmp_path, {"spec_tag": "spec/v7", "commit": "8b193a8d", "executor": "自動実行",
                                    "started": "2027-01-03T00:00:00+09:00"}, runner=lambda args: "{}")
    case = take.case("IT-18", "P8")
    case.step(Page(), 1)
    case.stopped(TimeoutError("ボタンが出ない"))
    last = json.loads((tmp_path / "results.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert (last["kind"], last["no"]) == ("step", 2) and "ボタンが出ない" in last["error"]


# ---------------------------------------------------------------- 備考の理由
def test_保留の備考に問合せの要点を足す():
    """未実施の理由は証跡の道具が備考に足すので、ここでは足さない（同じ文が 2 回出た）。"""
    note = load("evidence_books").with_reason
    questions = {"INQ-121": "2 人が同時に直したときの扱い"}
    done = "実施の記録が無い。理由: この周では署名の確かめを実装していない"
    assert note("IT-18", "P3", "未実施", done, [], questions) == done
    assert note("IT-18", "P7", "保留", "期待値は INQ-121 の回答待ち（合否から外す）", ["INQ-121"], questions) == \
        "期待値は INQ-121 の回答待ち（合否から外す）。INQ-121: 2 人が同時に直したときの扱い"
    assert note("IT-18", "P1", "OK", "", [], questions) == ""


def test_理由の一覧は結合テストの原本にあるパターンだけを指す():
    import yaml

    items = yaml.safe_load((ROOT / "docs/02-design/06-tests/integration-tests.yaml").read_text(encoding="utf-8"))["items"]
    known = {f"{i['id']} {p['id']}" for i in items for p in i["patterns"]}
    rows = yaml.safe_load((ROOT / "docs/00-project/test-results.yaml").read_text(encoding="utf-8"))["not_run"]
    reasons = load("evidence_books").reasons()
    assert reasons == {r["id"]: r["reason"] for r in rows} and len(reasons) == len(rows)
    assert reasons and set(reasons) <= known
    assert all(isinstance(v, str) and len(v) >= 10 for v in reasons.values())


def test_未実施の理由が_記録と合っていなければ知らせる():
    """理由の表は人が書くので、実施できた物に古い理由が残り、途中までの物の理由が抜けた。"""
    def r(verdict, note="", runs=1):
        return {"verdict": verdict, "note": note, "runs": runs}
    results = {("IT-17", "P1"): r("OK"), ("IT-17", "P2"): r("OK"), ("IT-17", "P8"): r("未実施", "確かめの記録が無い期待値 2"),
               ("IT-17", "P17"): r("未実施", "実施の記録が無い", 0), ("IT-17", "P19"): r("保留", "INQ-130 の回答待ち。確かめの記録が無い期待値 2"),
               ("IT-17", "P20"): r("保留", "INQ-130 の回答待ち"), ("IT-01", "P1"): r("未実施", "実施の記録が無い", 0)}
    why = {"IT-17 P2": "試験をまだ作っていない", "IT-17 P17": "画面がまだ無い", "IT-17 P20": "途中まで"}
    lacking, stale = load("evidence_books").unmatched(results, why)
    assert lacking == ["IT-17 P8", "IT-17 P19"]  # 1 件も実施していないシナリオ（IT-01）は数えない
    assert stale == ["IT-17 P2", "IT-17 P20"]


def test_番地そのものを確かめる実際の文は_番地を残す():
    """画面の番地は「/login の画面」に言い換えるが、番地の始まりだけの値は確かめた値そのもの（IT-21 P23 で消えた）。"""
    plain = load("evidence_recorder").plain
    assert plain("リンクの始まり ['http://127.0.0.1:15173', 'http://127.0.0.1:15174']", {}) == \
        "リンクの始まり http://127.0.0.1:15173・http://127.0.0.1:15174"
    assert plain("http://127.0.0.1:15173/login?next=1", {}) == "/login の画面"


def test_期待値の字と実際が違う所の説明は_判定を変えずに備考へ出す():
    books = load("evidence_books")
    notes = {"IT-17 P5": "画面の文は画面の設計のとおりで、期待値の文と違う"}
    assert books.with_reason("IT-17", "P5", "OK", "", [], {}, notes) == "期待値との違い: 画面の文は画面の設計のとおりで、期待値の文と違う"
    assert books.with_reason("IT-17", "P5", "未実施", "実施の記録が無い", [], {}, notes) == "実施の記録が無い"
    assert books.with_reason("IT-17", "P1", "OK", "", [], {}, notes) == ""


def test_期待値との違いの一覧は結合テストの原本にあるパターンだけを指す():
    import yaml

    items = yaml.safe_load((ROOT / "docs/02-design/06-tests/integration-tests.yaml").read_text(encoding="utf-8"))["items"]
    known = {f"{i['id']} {p['id']}" for i in items for p in i["patterns"]}
    notes = load("evidence_books").differences()
    assert notes and set(notes) <= known and all(len(v) >= 10 for v in notes.values())
