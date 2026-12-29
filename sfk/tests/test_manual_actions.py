"""マニュアルの，行動の表と，道具の配置を言う所：節「行動から辿る」，「道具を直す」，「更新」の v1.1.1 と v1.1.2 からの注意書き

守る範囲：6（文書が，道具と食い違わない事．マニュアルが名指す経路と，道具が置く・書く経路）

行動の表は，行動ごとに，見る物と編集する物を並べた表である．表が名指す文書・出力・設定の経路を，配布元から
`install` で導入した一時のリポジトリに置かれた物，道具が書いた物と比べる．
見るのは，配る文書の文字と，CLI の外側（置かれたファイル，終了コード，標準出力の JSON，書かれたファイル）だけである

マニュアルは，導入で置かれる．例題（文献の一覧 `refs.bib`）を要るテストだけ，例題が無い所では飛ばす
"""
import json
import re
import shlex
import shutil
import unittest

from sample import module
from support import Repo, distribution
from test_cli import summaries
from test_documents import MANUAL, fenced
from test_example import HOME, NEEDS_EXAMPLE
from test_flow import installed, parts_of, tables
from test_manual import manual, quoted, sections, subsections
from verifying import passed

# 行動の表の在る節と，表の列
ACTIONS = "行動から辿る"
COLUMNS = ["行動", "見る物", "編集する物"]
# 「更新」の中の，見出しの行（書かれた順）：v1.1.1 からの注意書き，v1.1.2 からの注意書き，その次の説明
FROM_V1_1_1 = "\nv1.1.1 から更新した時\n"
FROM_V1_1_2 = "\nv1.1.2 から更新した時\n"
MODIFIED_FILES = "\n自分で直した道具のファイルが在る時\n"
# 道具を直す行動．道具の中身（`sfk/` の中）を編集する物に挙げるのは，この行だけである
FIXING = "道具を直す"


def headings(text):
    """文書の，見出し 2 と見出し 3 の名前の集まり（囲まれたコードの外に書いた物）"""
    found, fence = set(), False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        elif not fence and line.startswith(("## ", "### ")):
            found.add(line.split(" ", 1)[1].strip())
    return found


def with_example(case):
    """配布元から，例題と共に導入した，一時のリポジトリ．配布元には，窓口の例題（モジュールの根，設定，文献の一覧）を写す"""
    source = distribution(case)
    shutil.copytree(str(HOME / "modules"), str(source.root / "modules"))
    for file in sorted(HOME.iterdir()):
        if file.is_file() and (file.name == "sfk.toml" or file.suffix == ".bib"):
            shutil.copy(str(file), str(source.root / file.name))
    target = Repo(case, tool=False)
    run = source.run("install", "--example", target.root)
    case.assertEqual(run.code, 0, run)
    return target


class 行動の表(unittest.TestCase):
    def setUp(self):
        self.text = manual()
        self.body = sections(self.text)[ACTIONS]
        (self.table,) = [table for table in tables(self.body) if table]

    def column(self, name, but=()):
        """表の列 `name` の欄を，全て繋いだ文字列．`but` の行動の行は除く"""
        return "\n".join(row[name] for row in self.table if row["行動"] not in but)

    def test_表は_行動と_見る物と_編集する物の列を持つ(self):
        for row in self.table:
            with self.subTest(action=row["行動"]):
                self.assertEqual(list(row), COLUMNS)
                self.assertTrue(all(row.values()), row)
        actions = [row["行動"] for row in self.table]
        self.assertEqual(len(actions), len(set(actions)), actions)
        self.assertIn(FIXING, actions)

    def test_普段編集する物は_モジュールと_文献の一覧と_設定の_3_つだと添える(self):
        notes = "\n".join(line for line in self.body.splitlines() if line.startswith("- "))
        self.assertIn("3 つ", notes)
        for word in ("モジュール", "文献の一覧", "`sfk.toml`", "読めて，直せる"):
            with self.subTest(word=word):
                self.assertIn(word, notes)
        # 表でも，道具の中身（`sfk/` の中）を編集する物に挙げるのは，道具を直す行だけ
        self.assertEqual([path for path in quoted(self.column("編集する物", but=(FIXING,))) if path.startswith("sfk/")], [])
        self.assertTrue([path for path in quoted(self.column("編集する物")) if path.startswith("sfk/internal")])

    def test_設定で済む事と_道具を直す事と_自分用の雛形の例を添える(self):
        notes = [line[2:] for line in self.body.splitlines() if line.startswith("- ")]

        def note(words):
            """表に添えた文のうち，`words` を含む，唯 1 つの文"""
            (found,) = [line for line in notes if words in line]
            return found

        target = installed(self)
        # 属性の色は，設定で変える．色は，設定の項目である
        color = note("属性の色")
        self.assertEqual([word for word in quoted(color) if word.startswith("sfk")], ["sfk.toml"])
        config = target.run("config", "--json")
        self.assertEqual(config.code, 0, config)
        self.assertEqual(config.json["file"], "sfk.toml")
        self.assertTrue(all(attribute["color"] for attribute in config.json["config"]["attribute"]), config)
        # 依存図の配置の計算は，設定では変えられない．道具の中身を直す
        layout = note("配置の計算")
        self.assertIn("`sfk/internal/`", layout)
        self.assertIn("「{}」".format(FIXING), layout)
        self.assertTrue(target.path("sfk/internal/").is_dir())
        # 自分用の雛形は，写した先を持つ．道具の雛形は，道具の物（目録に載り，直すと，更新のたびに問われる）
        template = note("自分用の雛形")
        self.assertEqual([word for word in quoted(template) if word.startswith("sfk")], ["sfk/TEMPLATE.md"])
        for word in ("直さず", "写した先"):
            with self.subTest(word=word):
                self.assertIn(word, template)
        self.assertIn("sfk/TEMPLATE.md", json.loads(target.read("sfk/manifest.json"))["files"])

    def test_名指す文書と道具のフォルダは_導入で置かれる(self):
        target = installed(self)
        named = {path for path in quoted(self.column("見る物") + self.column("編集する物")) if path.startswith("sfk/")}
        placed = {path for path in named if not path.startswith("sfk/out/")}
        self.assertTrue({"sfk/FORMAT.md", "sfk/TEMPLATE.md", "sfk/FLOW.md", "sfk/internal/", "sfk/tests/"} <= placed, placed)
        for path in sorted(placed):
            with self.subTest(path=path):
                self.assertTrue(target.path(path).exists())

    def test_名指す出力は_道具が書く(self):
        target = installed(self)
        module(target, "甲")
        named = {path for path in quoted(self.column("見る物")) if path.startswith("sfk/out/")}
        self.assertEqual(named, {"sfk/out/graph.html", "sfk/out/check.md"})
        run = target.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        out = target.path(run.json["out"]).relative_to(target.root).as_posix()
        self.assertTrue(named <= {out + "/" + path for path in run.json["written"]}, run)
        # 検査だけを打った時も，検査結果の文書は書かれる
        check = target.run("check", "--json")
        self.assertIn("sfk/out/check.md", {out + "/" + path for path in check.json["written"]}, check)

    @NEEDS_EXAMPLE
    def test_名指す設定と文献の一覧は_道具が読む物(self):
        target = with_example(self)
        config = target.run("config", "--json")
        self.assertEqual(config.code, 0, config)
        named = set(quoted(self.column("編集する物")))
        # 設定のファイルと，例題の文献の一覧を挙げる．他に挙げるのは，設定の項目，文献の PDF の置き場，
        # 自動検証が書く置き場，道具の中の経路だけ
        files = {config.json["file"], config.json["config"]["bib"]}
        self.assertTrue(files <= named, named)
        others = {word for word in named - files if not word.startswith("sfk/")}
        self.assertEqual(others, {"bib", "refs", "refs/", "verification/"})
        self.assertTrue(target.path(config.json["config"]["bib"]).is_file())
        # 文献の PDF の置き場は，設定の `refs` が決める所（既定のまま）
        self.assertEqual(config.json["config"]["refs"] + "/", "refs/", config)
        # 行動の列が名指す設定の項目（`[名前]` は，表の形の項目）と，文献の一覧の置き場を決める項目
        items = {word.strip("[]") for word in quoted(self.column("行動"))}
        self.assertTrue({"verify", "modules", "out", "title", "macros", "not_applicable"} <= items, items)
        self.assertTrue({"bib", "refs"} <= named, named)
        for item in sorted(items | {"bib", "refs"}):
            with self.subTest(item=item):
                self.assertIn(item, config.json["config"])

    def test_自動検証が書く置き場は_モジュールのフォルダの下の_verification(self):
        self.assertIn("`verification/`", self.column("編集する物"))
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        report = passed(self, repo, "甲").json["report"]
        self.assertTrue(report.startswith("modules/甲/verification/"), report)

    def test_修理の行は_修理の節を指し_編集する物を持たない(self):
        (row,) = [row for row in self.table if row["行動"] == "道具を修理する"]
        self.assertEqual(re.findall(r"「([^」]+)」", row["見る物"]), ["修理"])
        self.assertIn("修理", headings(self.text))
        self.assertTrue(row["編集する物"].startswith("なし"), row)
        self.assertEqual(quoted(row["編集する物"]), [])

    def test_名指す節は_マニュアルに在り_名指すサブコマンドは_道具が受ける(self):
        named = set(re.findall(r"「([^」]+)」", self.column("見る物")))
        self.assertTrue(named)
        self.assertTrue(named <= headings(self.text), named - headings(self.text))
        commands = {word.split()[0] for word in quoted(self.column("見る物")) if re.fullmatch(r"[a-z]+", word)}
        self.assertTrue(commands)
        self.assertTrue(commands <= set(summaries(Repo(self).run("--help").stdout)), commands)


class 道具を直す(unittest.TestCase):
    def test_名指す経路は_導入で置かれ_流れの文章を引く(self):
        part = sections(manual())["道具を直す"]
        named = {path for path in quoted(part) if path.startswith("sfk/")}
        # 同梱のテストを打つ行が指すフォルダ
        for block in fenced(part, "sh"):
            words = shlex.split(block)
            named.add(words[words.index("-s") + 1])
        self.assertEqual(
            named, {"sfk/", "sfk/FLOW.md", "sfk/VERIFYING.md", "sfk/internal/verify/vreport.py", "sfk/tests"}
        )
        target = installed(self)
        for path in sorted(named):
            with self.subTest(path=path):
                self.assertTrue(target.path(path).exists())


class v1_1_1_からの更新の注意書き(unittest.TestCase):
    """「更新」の，v1.1.1 から更新した時の注意書き：道具の中身が `sfk/internal/` の下に移った事と，その対応"""

    def setUp(self):
        update = subsections(sections(manual())["更新と削除"])["更新"]
        self.assertIn(FROM_V1_1_1, update)
        # 見出しの行から，次の見出しの行（v1.1.2 からの注意書き）の手前まで
        self.part = update.split(FROM_V1_1_1, 1)[1].split(FROM_V1_1_2, 1)[0]
        self.items = [line[2:] for line in self.part.splitlines() if line.startswith("- ")]

    def item(self, *words):
        """注意書きの箇条のうち，`words` の全てを含む，唯 1 つの項目"""
        (found,) = [item for item in self.items if all(word in item for word in words)]
        return found

    def test_モジュールは書き直さなくてよく_命令と文書の経路は変わらないと言う(self):
        unchanged = self.item("モジュールは，書き直さなくてよい")
        for word in ("書式", "検査の結果", "確度", "検証の行", "検証レポート", "変わらない"):
            with self.subTest(word=word):
                self.assertIn(word, unchanged)
        moved = self.item("命令", "文書の経路", "変わらない")
        self.assertIn("`sfk/internal/`", moved)
        # 対応は，導入先に置かれる流れの文章にも在ると言う
        self.assertIn("`sfk/FLOW.md`", moved)

    def test_古い経路と新しい経路の対応の表は_道具の配置の通り(self):
        target = installed(self)
        (table,) = [table for table in tables(self.part) if table]
        covered = set()
        for row in table:
            old, new = row.values()
            with self.subTest(old=old):
                # 新しい経路は，`sfk/internal/` の下のフォルダ 1 つで，導入先に在る
                (folder,) = quoted(new)
                self.assertTrue(folder.startswith("sfk/internal/") and folder.endswith("/"), folder)
                self.assertTrue(target.path(folder).is_dir())
                names = [name for name in quoted(old) if name != "sfk/"]
                self.assertTrue(names, old)
                for name in names:
                    # 名前は変わっていない．古い経路（`sfk/` の直下）には，もう無い
                    self.assertFalse(target.path("sfk/" + name).exists(), name)
                    if name.endswith("/"):
                        self.assertTrue(folder.endswith("/" + name), (name, folder))
                        covered.add(folder)
                    else:
                        self.assertTrue(target.path(folder + name).is_file(), (name, folder))
                        covered.add(folder + name)
        # 道具の中身（部品，口，頁の雛形，同梱の第三者の物）の全てが，表のどれかの行に当たる
        for path in ["sfk/" + path for path in parts_of(target)] + ["sfk/internal/vendor/tomli/LICENSE"]:
            with self.subTest(path=path):
                self.assertTrue(any(path == entry or (entry.endswith("/") and path.startswith(entry)) for entry in covered))

    def test_残したファイルは読まれないと言い_入口と_自分で足したファイルの注意を言う(self):
        kept = self.item("`--keep`", "読まれない")
        self.assertIn("写す", kept)
        entry = self.item("`sfk/__main__.py`", "`--keep`")
        for word in ("動かなくなる", "`--overwrite`", "同じ版", "手で"):
            with self.subTest(word=word):
                self.assertIn(word, entry)
        added = self.item("自分で足したファイル")
        for word in ("動かなくなる", "読む行"):
            with self.subTest(word=word):
                self.assertIn(word, added)


class v1_1_2_からの更新の注意書き(unittest.TestCase):
    """「更新」の，v1.1.2 から更新した時の注意書き：マニュアルが 1 枚増え，README に在った説明が移った事"""

    def setUp(self):
        update = subsections(sections(manual())["更新と削除"])["更新"]
        self.assertIn(FROM_V1_1_2, update)
        # 見出しの行から，次の見出しの行（自分で直したファイルが在る時の説明）の手前まで
        self.part = update.split(FROM_V1_1_2, 1)[1].split(MODIFIED_FILES, 1)[0]
        self.items = [line[2:] for line in self.part.splitlines() if line.startswith("- ")]

    def item(self, *words):
        """注意書きの箇条のうち，`words` の全てを含む，唯 1 つの項目"""
        (found,) = [item for item in self.items if all(word in item for word in words)]
        return found

    def test_モジュールは書き直さなくてよいと言う(self):
        unchanged = self.item("モジュールは，書き直さなくてよい")
        for word in ("書式", "検査の結果", "確度", "検証の行", "検証レポート", "変わらない"):
            with self.subTest(word=word):
                self.assertIn(word, unchanged)

    def test_命令と文書の経路は変わらないと言い_挙げる文書は_道具の中に在る(self):
        kept = self.item("命令", "文書の経路", "変わらない")
        paths = quoted(kept)
        self.assertEqual(len(paths), 5, paths)
        for path in paths:
            with self.subTest(path=path):
                self.assertTrue((HOME / path).is_file())

    def test_マニュアルが_1_枚増え_README_に在った説明が移ったと言う(self):
        added = self.item("1 枚増えた")
        self.assertEqual(quoted(added), [MANUAL])
        for word in ("このマニュアル", "配布元の README に在った説明は，このマニュアルに移った"):
            with self.subTest(word=word):
                self.assertIn(word, added)


if __name__ == "__main__":
    unittest.main()
