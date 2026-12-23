"""テストの補助：自動検証の通し（`verify` を打つ → 検証レポートを手で書く → `record` を打つ）

自動検証のテストは，全てこの形で書く．人工知能は呼ばない．検証する人工知能の代わりに，テストが，
`verify` の出力が言う経路に，検証レポートを書く．`support.py` の `Repo` と，`sample.py` の `module` の上に書く

    import unittest
    from sample import module
    from support import Repo
    from verifying import prepare, record, write_report

    class 合格の記録(unittest.TestCase):
        def test_合格すると_著者検証に行が_1_つ増える(self):
            repo = Repo(self)
            module(repo, "甲", derivation="- 段 1")
            pair = prepare(self, repo, "甲")       # python3 sfk verify 甲 --json．用意された組（辞書）
            write_report(repo, pair)              # 合格の検証レポートを，組が言う経路に書く
            run = record(repo, "甲")               # python3 sfk record 甲 --method derivation --json
            self.assertEqual(run.code, 0, run)

場面を足す時は，`write_report` の引数で，検証レポートの節を差し替える

    write_report(repo, pair, undefined="- 記号 $x$ の定義が無い")   # 未定義語が在る（不合格の場面）
    write_report(repo, pair, hidden=None)                          # 節を書かない（書式の誤りの場面）
    write_report(repo, pair, who="乙川", date="2026-12-24")         # 「対象」の検証者と日付
    write_report(repo, pair, fingerprint="0" * 16)                 # 「対象」を，資料と食い違わせる
    write_report(repo, pair, extra="## 途中の計算\\n…\\n")           # 決まった節の他の節を足す

持つ物

- `prepare(case, repo, 引数…)`：`verify <引数…> --json` を打ち，終了コード 0 を確かめて，最初の組を返す．
  組は，`verify` の JSON の `pairs` の 1 つ（`module` `method` `fingerprint` `material` `report` `workspace`）．
  複数の組や，終了コードが 0 でない場面は，`repo.run("verify", …, "--json")` を直に打ち，`pair_of` で組を取る
- `pair_of(run, モジュール名, 符号)`：`verify --json` の結果から，その組を取る
- `report_text(組, …)`：検証レポートの文字列を作る．道具の雛形からではなく，ここで一から組み立てる
  （雛形が変わっても，書式の約束が変わらない限り，テストが変わらない様に）．引数は下の `SECTIONS` と「対象」の欄
- `write_report(repo, 組, …)`：`report_text` の文字列を，組の `report` の経路に書く
- `record(repo, モジュール名, 符号)`：`record <モジュール名> --method <符号> --json` を打って，`Run` を返す
- `passed(case, repo, モジュール名, …)`：上の 3 つを通しで行い（`verify` → 合格の検証レポート → `record`），
  `record` の終了コード 0 を確かめて，その `Run` を返す．記録の後の場面（打ち直し，検査，依存図）の支度に使う
- `under_modules(repo)`：モジュールの根の下の全てのファイルの，経路 → ハッシュ．打つ前後で比べる
- `changed(前, 後)`：2 つのハッシュの辞書の間で，増えた・消えた・中身が変わった経路の一覧（名前の順）
- `section(repo, モジュール名, 節の名前)`：正本の，その節の中身（前後の空行を除いた文字列）
- `stamp(case, repo, モジュール名)`：今の検証の印（`stamp --json` の表示）
- `WHO` `DATE`：検証レポートに書く，既定の検証者と日付
"""
# 検証レポートに書く，既定の検証者と日付．日付は，`verify` を打った日でなくてよい（行には「対象」の日付が出る）
WHO = "甲野"
DATE = "2026-12-23"

# 検証レポートの節（「対象」の他）と，それを書く引数の名前．この順に書く
SECTIONS = (
    ("読んだファイル", "read"),
    ("確かめた事", "checked"),
    ("未定義語", "undefined"),
    ("隠れた仮定", "hidden"),
    ("再現できなかった段", "failed"),
    ("確かめられなかった事", "unverified"),
    ("留保", "reservations"),
)

# 省いた時の中身．合格の検証レポートになる．`read` は，省くと検証の資料の経路だけ
DEFAULTS = {
    "checked": "- 前提から主張までを，導出の通りに追った",
    "undefined": "なし",
    "hidden": "なし",
    "failed": "なし",
    "unverified": "なし",
    "reservations": "なし",
}


def pair_of(run, name, method="derivation"):
    """`verify --json` の結果から，モジュール `name` と符号 `method` の組を取る"""
    found = [pair for pair in run.json["pairs"] if (pair["module"], pair["method"]) == (name, method)]
    if len(found) != 1:
        raise AssertionError("組 {}（{}）が丁度 1 つでない\n{}".format(name, method, run))
    return found[0]


def prepare(case, repo, *args):
    """`verify <引数…> --json` を打ち，終了コード 0 を確かめて，最初の組を返す"""
    run = repo.run("verify", *(args + ("--json",)))
    case.assertEqual(run.code, 0, run)
    return run.json["pairs"][0]


def report_text(pair, who=WHO, date=DATE, module=None, method=None, fingerprint=None, subject=True, extra="", **parts):
    """検証レポートの文字列を作る

    - `who` `date`：「対象」の検証者と日付
    - `module` `method` `fingerprint`：「対象」の欄．省くと，組 `pair` の物（道具が今作る検証の資料と合う）
    - `subject`：偽にすると，「対象」の節を書かない
    - 節の中身：`read` `checked` `undefined` `hidden` `failed` `unverified` `reservations`．
      省くと，合格の検証レポートの中身（`DEFAULTS`）．`None` を渡した節は書かない
    - `extra`：末尾に足す文字列（決まった節の他の節など）
    """
    unknown = set(parts) - {key for _section, key in SECTIONS}
    if unknown:
        raise TypeError("知らない節の引数：{}".format(" ".join(sorted(unknown))))
    lines = ["# 検証レポート", ""]
    if subject:
        lines += [
            "## 対象",
            "",
            "- モジュール：{}".format(pair["module"] if module is None else module),
            "- 方法：{}".format(pair["method"] if method is None else method),
            "- 検証者：{}".format(who),
            "- 日付：{}".format(date),
            "- 検証の資料の指紋：{}".format(pair["fingerprint"] if fingerprint is None else fingerprint),
            "",
        ]
    defaults = dict(DEFAULTS, read="- {}".format(pair["material"]))
    for name, key in SECTIONS:
        body = parts.get(key, defaults[key])
        if body is not None:
            lines += ["## " + name, "", body, ""]
    return "\n".join(lines) + extra


def write_report(repo, pair, **parts):
    """検証レポートを，組 `pair` が言う経路に書いて，その経路（根からの相対）を返す．引数は `report_text` と同じ"""
    repo.write(pair["report"], report_text(pair, **parts))
    return pair["report"]


def record(repo, name, method="derivation"):
    """`record <モジュール名> --method <符号> --json` を打って，`Run` を返す"""
    return repo.run("record", name, "--method", method, "--json")


def passed(case, repo, name, **parts):
    """`verify` → 合格の検証レポート → `record` を通しで行い，`record` の `Run` を返す

    `parts` は `report_text` の引数（`who` `date` など）．`record` の終了コード 0 を確かめる
    """
    pair = prepare(case, repo, name)
    write_report(repo, pair, **parts)
    run = record(repo, name, pair["method"])
    case.assertEqual(run.code, 0, run)
    return run


def under_modules(repo, root="modules"):
    """モジュールの根の下の全てのファイルの，経路（根からの相対）→ ハッシュ．打つ前後で比べる"""
    return repo.hashes(root)


def changed(before, after):
    """2 つのハッシュの辞書の間で，増えた・消えた・中身が変わった経路の一覧（名前の順）"""
    return sorted(path for path in set(before) | set(after) if before.get(path) != after.get(path))


def section(repo, name, title, root="modules", folder=None):
    """正本の，節 `title` の中身（前後の空行を除いた文字列）．節が無ければ `None`"""
    text = repo.read("{}/{}/{}.md".format(root, folder or name, name))
    body = None
    for line in text.splitlines():
        if line.startswith("## "):
            if body is not None:
                break
            if line[3:].strip() == title:
                body = []
        elif body is not None:
            body.append(line)
    return None if body is None else "\n".join(body).strip()


def stamp(case, repo, name):
    """今の検証の印（`python3 sfk stamp <モジュール名> --json` の表示）"""
    run = repo.run("stamp", name, "--json")
    case.assertEqual(run.code, 0, run)
    return run.json["stamps"][0]["stamp"]
