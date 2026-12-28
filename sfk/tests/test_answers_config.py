"""設定に足した誤り：空の文字列，接頭辞の重複，モジュールの根と `sfk/` の重なり

守る範囲：1（保つ接点．`sfk.toml` の項目と形式，設定の誤りの終了コードと `--json` の `item`）と，5（更新と削除が，利用者の物を変えない事．モジュールの根が `sfk/` と重なる設定で，何も書かず，何も消さない事）

一時のリポジトリに `sfk.toml` を書いてサブコマンドを打ち，終了コードと，`--json` の `item` と理由の文だけを見る
"""
import unittest

from sample import module
from support import Repo, build_manifest, distribution, set_version

ATTRIBUTE = '[[attribute]]\nname = "仮説"\ncolor = "#111111"\n'
LEVEL = '[[level]]\nname = "未確認"\ncolor = "#111111"\n'
METHOD = '[[method]]\nname = "目視"\nlevel = "数値実験"\n'
NA = '[not_applicable]\nname = "扱わない"\ncolor = "#111111"\n'


def stopped(case, repo, toml, item, words=(), command="config"):
    """`toml` を設定に書いて打つと，終了コード 2 で止まり，`item` を名指す事を確かめる"""
    repo.write("sfk.toml", toml)
    run = repo.run(command, "--json")
    case.assertEqual(run.code, 2, run)
    case.assertEqual((run.json["ok"], run.json.get("item")), (False, item), run)
    human = repo.run(command)
    case.assertEqual((human.code, human.stdout), (2, ""), human)
    for word in list(words) + ["sfk.toml"]:
        case.assertIn(word, run.json["reason"], run)
        case.assertIn(word, human.stderr, human)
    case.assertNotIn("Traceback", human.stderr, human)
    return run


class 空の文字列(unittest.TestCase):
    def test_空であると意味を成さない項目の_空の文字列は_終了コード_2_で項目を名指す(self):
        repo = Repo(self)
        repo.write("refs.bib", "")
        cases = [
            ('modules = ""\n', "modules"),
            ('out = ""\n', "out"),
            ('bib = ""\n', "bib"),
            ('title = ""\n', "title"),
            (ATTRIBUTE.replace("仮説", ""), "attribute[0].name"),
            (ATTRIBUTE.replace("#111111", ""), "attribute[0].color"),
            (ATTRIBUTE + 'dark = ""\n', "attribute[0].dark"),
            (ATTRIBUTE + 'prefix = ""\n', "attribute[0].prefix"),
            (ATTRIBUTE + ATTRIBUTE.replace("仮説", ""), "attribute[1].name"),
            ("method = []\n" + LEVEL.replace("未確認", ""), "level[0].name"),
            ("method = []\n" + LEVEL.replace("#111111", ""), "level[0].color"),
            ("method = []\n" + LEVEL + 'dark = ""\n', "level[0].dark"),
            (NA.replace("扱わない", ""), "not_applicable.name"),
            (NA.replace("#111111", ""), "not_applicable.color"),
            (NA + 'dark = ""\n', "not_applicable.dark"),
            (METHOD.replace("目視", ""), "method[0].name"),
            (METHOD.replace("数値実験", ""), "method[0].level"),
            ('[macros]\n"" = "x"\n', "macros"),
        ]
        for toml, item in cases:
            with self.subTest(toml=toml):
                # 文は，項目の名前（表の中の項目は，その名前）を言う
                stopped(self, repo, toml, item, words=[item.split(".")[-1]])

    def test_空白だけの文字列も_空の文字列と同じ(self):
        repo = Repo(self)
        for toml, item in (
            ('modules = "  "\n', "modules"),
            ('out = "\\t"\n', "out"),
            (METHOD.replace("目視", "　"), "method[0].name"),  # 全角の空白
            (ATTRIBUTE + 'prefix = " "\n', "attribute[0].prefix"),
        ):
            with self.subTest(toml=toml):
                stopped(self, repo, toml, item)

    def test_方法の名前が空の設定では_検査も止まる(self):
        # 空の名前の方法は，全ての検証の行に当たってしまう
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, どの方法でもない")
        stopped(self, repo, METHOD.replace("目視", ""), "method[0].name", command="check")

    def test_マクロの中身は_空でもよい(self):
        repo = Repo(self)
        repo.write("sfk.toml", "[macros]\n'\\nothing' = \"\"\n")
        run = repo.run("config", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["config"]["macros"]["\\nothing"], "")


class 接頭辞の重複(unittest.TestCase):
    def test_2_つの属性に同じ接頭辞を書くと_終了コード_2_で項目を名指す(self):
        repo = Repo(self)
        first = ATTRIBUTE + 'prefix = "1-def"\n'
        second = ATTRIBUTE.replace("仮説", "観測") + 'prefix = "1-def"\n'
        stopped(self, repo, first + second, "attribute[1].prefix", words=["attribute", "prefix", "1-def"])

    def test_接頭辞が違えば通り_接頭辞の無い属性は幾つ在ってもよい(self):
        repo = Repo(self)
        toml = (
            ATTRIBUTE + 'prefix = "1-def"\n'
            + ATTRIBUTE.replace("仮説", "観測") + 'prefix = "2-obs"\n'
            + ATTRIBUTE.replace("仮説", "甲")
            + ATTRIBUTE.replace("仮説", "乙")
        )
        repo.write("sfk.toml", toml)
        self.assertEqual(repo.run("config", "--json").code, 0)


class モジュールの根と道具のフォルダの重なり(unittest.TestCase):
    OVERLAPPING = (".", "sfk", "sfk/", "sfk/モジュール", "sfk/out/モジュール", "./sfk/../sfk/x", "modules/../sfk")

    def test_モジュールの根が_sfk_と同じか_その中か_それを含む時は_設定の誤り(self):
        repo = Repo(self)
        for modules in self.OVERLAPPING:
            with self.subTest(modules=modules):
                run = stopped(self, repo, 'modules = "{}"\n'.format(modules), "modules", words=["modules", "sfk/"])
                # 直し方：sfk/ の外の，別のフォルダにする
                self.assertIn("外", run.json["reason"], run)

    def test_絶対の経路で指しても同じ(self):
        repo = Repo(self)
        for modules in (repo.root, repo.root / "sfk" / "x", repo.root.parent):
            with self.subTest(modules=modules):
                stopped(self, repo, 'modules = "{}"\n'.format(modules), "modules")

    def test_設定を読むサブコマンドは_どれも止まり_何も書かず_何も消さない(self):
        target = Repo(self, tool=False)
        self.assertEqual(distribution(self).run("install", target.root).code, 0)
        module(target, "甲", root="sfk/モジュール")
        target.write("sfk.toml", 'modules = "sfk/モジュール"\n')
        before = target.hashes()
        for args in (["check"], ["graph"], ["stamp"], ["config"], ["uninstall"], ["uninstall", "--apply"]):
            with self.subTest(args=args):
                run = target.run(*(args + ["--json"]))
                self.assertEqual((run.code, run.json.get("item")), (2, "modules"), run)
                self.assertEqual(target.hashes(), before)
        # 設定を直せば，削除できる．利用者が sfk/ の中に置いた物は残る
        target.write("sfk.toml", 'modules = "notes"\n')
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.files("sfk"), ["sfk/モジュール/甲/甲.md"])

    def test_update_は設定を読まないので_この誤りが在っても進む(self):
        target = Repo(self, tool=False)
        self.assertEqual(distribution(self).run("install", target.root).code, 0)
        target.write("sfk.toml", 'modules = "."\n')
        newer = distribution(self)
        set_version(newer, "9.9.9")
        build_manifest(newer)
        run = newer.run("update", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.read("sfk.toml"), 'modules = "."\n')

    def test_sfk_の外のフォルダと_名前が似ているだけのフォルダは通る(self):
        repo = Repo(self)
        for modules in ("modules", "notes/sfk", "sfk-modules", "sfkx", "../外のモジュール"):
            with self.subTest(modules=modules):
                repo.write("sfk.toml", 'modules = "{}"\n'.format(modules))
                self.assertEqual(repo.run("config", "--json").code, 0)


if __name__ == "__main__":
    unittest.main()
