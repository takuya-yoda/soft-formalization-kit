"""流れの文章：`sfk/FLOW.md` が言う事と，道具の配置と振る舞いが，食い違わない事

守る範囲：6（文書が，道具と食い違わない事．`sfk/FLOW.md`）

流れの文章は，依存図の流れと検証の流れを，段ごとに，行う者と，担うファイルと共に書いた 1 枚である．
部品を動かした時，足した時に，文書が古くなった事に，ここで気付く．
見るのは，配る文書の文字と，CLI の外側（導入した一時のリポジトリに置かれた物，終了コード，標準出力の JSON，
書かれたファイル）だけである
"""
import json
import re
import unittest

from sample import module
from support import Repo, distribution
from test_cli import summaries
from test_layout import FILES
from test_manual import sections
from verifying import prepare

FLOW = "sfk/FLOW.md"

# 流れの文章の中の経路は，道具のフォルダ（`sfk/`）からの相対で書かれる．経路に使う文字
_PATH = r"[A-Za-z0-9_./-]"
# 道具の物の経路：`internal/…` `tests/…`．`<名前>` の様な，読み替える所の手前までを取る
TOOL_PATHS = r"(?<!{0})((?:internal|tests)/{0}*)".format(_PATH)
# 出力の経路：既定の出力先（`out/`）の時の物
OUT_PATHS = r"(?<!{0})(out/{0}*)".format(_PATH)
# リポジトリの根から書いた経路（書き方の決まりの例）
ROOT_PATHS = r"(?<!{0})(sfk/{0}*)".format(_PATH)
# 部品と頁の雛形の名前（フォルダを付けずに書いた物も拾う）
PART_NAMES = r"({0}*\.(?:py|js|html))(?!{0})".format(_PATH)


# 流れの文章の節（見出し 2）のうち，段の表を持つ物 → その節の段が担う部品のフォルダ．フォルダは，サブコマンドと
# 同じ名前である（`python3 sfk graph` → 口 `internal/commands/graph.py` → `internal/graph/`）
FLOWS = {"検査": "check", "依存図の流れ": "graph", "検証の流れ": "verify"}
# 2 つの流れ → その流れで打つサブコマンド
COMMANDS = {"依存図の流れ": ("graph", "check"), "検証の流れ": ("verify", "record")}
# 段を行う者
ACTORS = {"Python", "ブラウザ", "人工知能"}


def tool_paths(text):
    """文の中の，道具の物の経路（`sfk/` からの相対）の集まり．`sfk/` の 1 段目のファイルは，名前で拾う"""
    found = set(re.findall(TOOL_PATHS, text))
    return found | {name for name in FILES if re.search(r"(?<!{0}){1}(?!{0})".format(_PATH, re.escape(name)), text)}


def tables(text):
    """文書の中の表の一覧．1 つの表が，行（列の見出し → 欄の文字列）の一覧"""
    found, rows, header = [], None, None
    for line in text.splitlines() + [""]:
        if line.startswith("|"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if header is None:
                header, rows = cells, []
            elif not set("".join(cells)) <= set("-: "):
                rows.append(dict(zip(header, cells)))
        elif header is not None:
            found.append(rows)
            header = None
    return found


def stages(body):
    """節の中の，段の表の行の一覧．段の表は，「段」「行う者」「担うファイル」の列を持つ表"""
    return [row for table in tables(body) for row in table if {"段", "行う者", "担うファイル"} <= set(row)]


def actor(row):
    """段を行う者．「人工知能（別の文脈の物）」の様な但し書きは除く"""
    return row["行う者"].split("（")[0]


def parts_of(repo):
    """道具の内部に在る，部品・サブコマンドの口・頁の雛形：`sfk/` からの相対の経路の一覧

    流れのフォルダを，フォルダの名前を付けて読む為だけに在るファイル（`__init__.py`）と，同梱の第三者の物は，除く
    """
    found = []
    for path in repo.files("sfk/internal"):
        inner = path[len("sfk/"):]
        if inner.startswith("internal/vendor/") or not inner.endswith((".py", ".js", ".html")):
            continue
        if inner.endswith("/__init__.py") and inner != "internal/commands/__init__.py":
            continue
        found.append(inner)
    return found


def installed(case):
    """配布元から `install` で導入した，一時のリポジトリ"""
    target = Repo(case, tool=False)
    run = distribution(case).run("install", target.root)
    case.assertEqual(run.code, 0, run)
    return target


class 置き場(unittest.TestCase):
    def test_導入で置かれ_目録に載る(self):
        target = installed(self)
        self.assertIn(FLOW, target.files("sfk"))
        self.assertIn(FLOW, json.loads(target.read("sfk/manifest.json"))["files"])


class 名指すファイル(unittest.TestCase):
    def setUp(self):
        self.repo = installed(self)
        self.text = self.repo.read(FLOW)

    def test_名指す道具の物は_全て在る(self):
        named = set(re.findall(TOOL_PATHS, self.text))
        named |= {name for name in FILES if re.search(r"(?<!{0}){1}(?!{0})".format(_PATH, re.escape(name)), self.text)}
        self.assertIn("__main__.py", named)
        for path in sorted(named):
            with self.subTest(path=path):
                self.assertTrue(self.repo.path("sfk/" + path).exists())

    def test_リポジトリの根から書いた経路も_在る(self):
        for path in sorted(set(re.findall(ROOT_PATHS, self.text))):
            with self.subTest(path=path):
                self.assertTrue(self.repo.path(path).exists())

    def test_名指す出力は_道具が書く(self):
        named = set(re.findall(OUT_PATHS, self.text))
        self.assertTrue({"out/graph.html", "out/check.md"} <= named, named)
        # 添付の `.md` を持つモジュールの依存図を作り，自動検証を用意した後に，名指された物が在る
        folder = module(self.repo, "甲", derivation="- 段 1", attachments="- `note.md`")
        self.repo.write(folder + "/note.md", "# ノート\n")
        prepare(self, self.repo, "甲")
        self.assertEqual(self.repo.run("graph", "--json").code, 0)
        for path in sorted(named):
            with self.subTest(path=path):
                self.assertTrue(self.repo.path("sfk/" + path).exists())

    def test_内部の部品と口と頁の雛形を_全て名指す(self):
        parts = parts_of(self.repo)
        self.assertEqual(len(parts), 34, parts)
        for path in parts:
            with self.subTest(path=path):
                self.assertIn("`{}`".format(path), self.text)

    def test_部品と頁の雛形は_フォルダと名前で書く(self):
        # 名前だけ（`checker.py`）では書かない．入口だけは，`sfk/` の 1 段目に在る．`out/` の下は，出力の頁
        names = set(re.findall(PART_NAMES, self.text))
        self.assertTrue(names)
        for name in sorted(names):
            with self.subTest(name=name):
                self.assertTrue(name == "__main__.py" or name.startswith(("internal/", "tests/", "sfk/", "out/")), name)


class 段(unittest.TestCase):
    def setUp(self):
        self.repo = installed(self)
        self.body = sections(self.repo.read(FLOW))

    def inside(self, folder):
        """内部のフォルダ `folder` の下の，部品と頁の雛形"""
        return [path for path in parts_of(self.repo) if path.startswith("internal/{}/".format(folder))]

    def test_各段に_行う者と_担うファイルが書かれ_担うファイルは在る(self):
        for section in FLOWS:
            rows = stages(self.body[section])
            self.assertTrue(rows, section)
            for row in rows:
                with self.subTest(section=section, stage=row["段"]):
                    self.assertIn(actor(row), ACTORS)
                    self.assertTrue(row["する事"])
                    self.assertIn("→", row["受け取る物 → 渡す物"])
                    files = tool_paths(row["担うファイル"])
                    self.assertTrue(files)
                    for path in files:
                        self.assertTrue(self.repo.path("sfk/" + path).exists(), path)

    def test_依存図の流れは_ブラウザが行う段を_検証の流れは_人工知能が行う段を持つ(self):
        actors = {section: {actor(row) for row in stages(self.body[section])} for section in FLOWS}
        self.assertEqual(actors, {"検査": {"Python"}, "依存図の流れ": {"Python", "ブラウザ"}, "検証の流れ": {"Python", "人工知能"}})
        # ブラウザが動かすのは，頁の雛形と，同梱の第三者の物
        for row in stages(self.body["依存図の流れ"]):
            if actor(row) == "ブラウザ":
                for path in tool_paths(row["担うファイル"]):
                    with self.subTest(path=path):
                        self.assertTrue(path.startswith(("internal/graph/page/", "internal/vendor/")))
        # 人工知能が従うのは，文書．検証する人工知能が従う文書は，`verify` が言う手順の文書
        followed = set()
        for row in stages(self.body["検証の流れ"]):
            if actor(row) == "人工知能":
                followed |= tool_paths(row["担うファイル"])
        self.assertTrue(followed <= FILES, followed)
        module(self.repo, "甲", derivation="- 段 1")
        self.assertIn(prepare(self, self.repo, "甲")["procedure"], {"sfk/" + path for path in followed})

    def test_流れの段は_サブコマンドと同じ名前のフォルダの部品を_全て担う(self):
        for section, folder in FLOWS.items():
            body = self.body[section]
            # 節は，フォルダと同じ名前のサブコマンドを言う
            self.assertRegex(body, r"(?:python3 sfk |`){}\b".format(folder))
            carried = set()
            for row in stages(body):
                carried |= tool_paths(row["担うファイル"])
            parts = self.inside(folder)
            self.assertTrue(parts, section)
            for path in parts:
                with self.subTest(section=section, path=path):
                    self.assertIn(path, carried)

    def test_2_つの流れは_打つサブコマンドと_その口を言う(self):
        for section, names in COMMANDS.items():
            for name in names:
                with self.subTest(section=section, command=name):
                    self.assertIn("`python3 sfk {}`".format(name), self.body[section])
                    self.assertIn("`internal/commands/{}.py`".format(name), self.body[section])

    def test_check_が書き直すと言う物は_check_が書く物と_help_が言う物と同じ(self):
        (line,) = [line for line in self.body["依存図の流れ"].splitlines() if line.startswith("- `python3 sfk check` は")]
        named = set(re.findall(OUT_PATHS, line))
        # 出力の無いリポジトリで `check` を打った時に，増えるファイル
        module(self.repo, "甲")
        before = set(self.repo.files())
        run = self.repo.run("check", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual({"sfk/" + path for path in named}, set(self.repo.files()) - before)
        # `check --help` が「書く物」に並べる名前
        usage = self.repo.run("check", "--help").stdout
        listed = usage.split("書く物は", 1)[1].split("出力先では", 1)[0]
        self.assertEqual({path[len("out/"):] for path in named}, set(re.findall(r"(?m)^  (\S+)  ", listed)))

    def test_サブコマンドの表は_道具の口と_部品のフォルダに対応する(self):
        (table,) = [table for table in tables(self.body["入口から部品まで"]) if table and "口" in table[0]]
        rows = {row["サブコマンド"].strip("`"): row for row in table}
        # 表のサブコマンドは，入口の `--help` に並ぶ物と同じで，口は，同じ名前のファイル
        self.assertEqual(set(rows), set(summaries(self.repo.run("--help").stdout)))
        self.assertEqual(sorted("internal/commands/{}.py".format(name) for name in rows), self.inside("commands")[1:])
        folders = sorted(entry.name for entry in (self.repo.tool / "internal").iterdir())
        for name, row in rows.items():
            with self.subTest(command=name):
                self.assertEqual(row["口"], "`internal/commands/{}.py`".format(name))
                # 部品のフォルダは，内部の直下のフォルダ．サブコマンドと同じ名前のフォルダが在れば，それ
                first = re.findall(TOOL_PATHS, row["部品のフォルダ"])[0]
                self.assertIn(first, ["internal/{}/".format(folder) for folder in folders])
                if name in folders:
                    self.assertEqual(first, "internal/{}/".format(name))
        # 内部の直下のフォルダは，全て，流れの文章が名指す
        text = self.repo.read(FLOW)
        for folder in folders:
            with self.subTest(folder=folder):
                self.assertIn("`internal/{}/`".format(folder), text)


class 規則(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(self)
        self.text = self.repo.read(FLOW)

    def test_合否の規則を書かない(self):
        # 合否は道具が導く．流れの文章は，検証レポートの節（どれが「なし」なら合格か）に触れない
        module(self.repo, "甲", derivation="- 段 1")
        names = re.findall(r"(?m)^## (.+?)\s*$", self.repo.read(prepare(self, self.repo, "甲")["report"]))
        self.assertEqual(len(names), 8, names)
        for name in names:
            with self.subTest(section=name):
                self.assertNotIn(name, self.text)

    def test_合否の規則の在り処は_record_の_help_が言う物と同じ(self):
        (table,) = [table for table in tables(sections(self.text)["規則の在り処"]) if table]
        (row,) = [row for row in table if row["規則"] == "合否の規則"]
        (path,) = re.findall(TOOL_PATHS, row["在り処"])
        usage = self.repo.run("record", "--help")
        self.assertEqual(usage.code, 0, usage)
        self.assertIn("合否の規則は sfk/{} に在る".format(path), usage.stdout)
        self.assertTrue(self.repo.path("sfk/" + path).is_file())


if __name__ == "__main__":
    unittest.main()
