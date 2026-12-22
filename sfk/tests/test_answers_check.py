"""検査に足した警告と情報：中身の無い必須の節，モジュールの根の外を指す添付，添付の `.md` の中の画像，頁にならない添付の `.md`

一時のリポジトリに小さなモジュールを書いて `python3 sfk check --json`（と `graph --json`）を打ち，
終了コードと，結果の符号だけを見る．日本語の文は，直し方を言う語を含む事だけを見る
"""
import unittest

from sample import found, module, results
from support import Repo

# 必須の節のうち，空である事を「なし」と書く物（属性は，空の時の警告を別に持つ）と，それを書く引数の名前
REQUIRED = (
    ("前提", "premises"),
    ("導出", "derivation"),
    ("主張", "claim"),
    ("著者検証", "author"),
    ("第三者検証", "third"),
)


def check(repo):
    return repo.run("check", "--json")


def graph(repo):
    return repo.run("graph", "--json")


class 中身の無い必須の節(unittest.TestCase):
    def test_見出しだけの必須の節は_節ごとに警告になり_なしと書く事を言う(self):
        for section, key in REQUIRED:
            with self.subTest(section=section):
                repo = Repo(self)
                module(repo, "甲", **{key: ""})
                run = check(repo)
                self.assertEqual(run.code, 0, run)
                self.assertEqual(results(run, "warning"), ["section-empty"], run)
                warning = found(run, "section-empty")[0]
                self.assertEqual((warning["module"], warning["file"]), ("甲", "modules/甲/甲.md"), run)
                self.assertIn(section, warning["text"], run)
                self.assertIn("「なし」", warning["text"], run)

    def test_読みは_なしと書いた時と同じ(self):
        empty, none = Repo(self), Repo(self)
        module(empty, "甲", premises="", derivation="", claim="", author="", third="")
        module(none, "甲", premises="なし", derivation="なし", claim="なし", author="なし", third="なし")
        first, second = check(empty), check(none)
        self.assertEqual(results(first, "warning"), ["section-empty"] * 5, first)
        self.assertEqual(results(second, "warning"), [], second)
        self.assertEqual(first.json["modules"], second.json["modules"])
        self.assertEqual(results(first, "error"), [], first)

    def test_空白だけの節も_見出しだけの節と同じ(self):
        repo = Repo(self)
        module(repo, "甲", derivation="  \n\t")
        self.assertEqual(results(check(repo), "warning"), ["section-empty"])

    def test_なしと書いた節と_箇条書きのなしは_警告にならない(self):
        repo = Repo(self)
        module(repo, "甲", premises="- なし", derivation="なし", claim="なし", author="なし", third="- なし")
        self.assertEqual(check(repo).json["results"], [])

    def test_任意の節が見出しだけの時は_警告にならない(self):
        repo = Repo(self)
        module(repo, "甲", summary="", attachments="", references="")
        self.assertEqual(check(repo).json["results"], [])

    def test_属性の節が空の時の警告は_今のまま(self):
        repo = Repo(self)
        module(repo, "甲", attribute="")
        self.assertEqual(results(check(repo), "warning"), ["attribute-empty"])

    def test_graph_でも同じ警告が出る(self):
        repo = Repo(self)
        module(repo, "甲", claim="")
        self.assertEqual(results(graph(repo), "warning"), ["section-empty"])


class モジュールの根の外を指す添付(unittest.TestCase):
    def test_上のフォルダへ出て根の外を指す添付は_在っても警告になる(self):
        repo = Repo(self)
        repo.write("data/結果.csv", "x\n")
        module(repo, "甲", attachments="- 根の外の表 `../../data/結果.csv`")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "error"), [], run)
        self.assertEqual(results(run, "warning"), ["attachment-outside-modules"], run)
        text = found(run, "attachment-outside-modules")[0]["text"]
        self.assertIn("../../data/結果.csv", text, run)
        # 直し方（モジュールのフォルダの中に置く）と，理由（公開すると階層が読める）を言う
        self.assertIn("モジュールのフォルダの中", text, run)
        self.assertIn("公開", text, run)

    def test_絶対の経路の添付は_在っても警告になる(self):
        repo = Repo(self)
        outside = repo.root.parent / "外.txt"
        outside.write_bytes(b"x")
        module(repo, "甲", attachments="- 絶対の経路 `{}`".format(outside))
        run = check(repo)
        self.assertEqual(results(run, "error"), [], run)
        self.assertEqual(results(run, "warning"), ["attachment-outside-modules"], run)

    def test_モジュールの根の中に在る絶対の経路も_警告になる(self):
        repo = Repo(self)
        inside = repo.write("modules/甲/a.txt", "x")
        module(repo, "甲", attachments="- 絶対の経路 `{}`".format(inside))
        self.assertEqual(results(check(repo), "warning"), ["attachment-outside-modules"])

    def test_無い時の誤りは今のままで_警告も出る(self):
        repo = Repo(self)
        module(repo, "甲", attachments="- 無い物 `../../無い.csv`")
        run = check(repo)
        self.assertEqual(run.code, 1, run)
        self.assertEqual(results(run, "error"), ["attachment-missing"], run)
        self.assertEqual(results(run, "warning"), ["attachment-outside-modules"], run)

    def test_他のモジュールのフォルダの中を指す添付は_警告にならない(self):
        repo = Repo(self)
        module(repo, "甲", attachments="- 自分のノート `note.md`\n- 下のフォルダの表 `data/結果.csv`")
        repo.write("modules/甲/note.md", "# ノート\n")
        repo.write("modules/甲/data/結果.csv", "x\n")
        module(repo, "乙", attachments="- 甲のノート `../甲/note.md`")
        run = check(repo)
        self.assertEqual(results(run, "warning"), [], run)
        self.assertEqual(results(run, "error"), [], run)

    def test_モジュールの根そのものの直下を指す添付は_警告にならない(self):
        repo = Repo(self)
        repo.write("modules/共通.txt", "x")
        module(repo, "甲", attachments="- 根の直下の物 `../共通.txt`")
        self.assertEqual(results(check(repo), "warning"), [])

    def test_graph_でも同じ警告が出て_頁は作られる(self):
        repo = Repo(self)
        repo.write("data/結果.csv", "x\n")
        module(repo, "甲", attachments="- 根の外の表 `../../data/結果.csv`")
        run = graph(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "warning"), ["attachment-outside-modules"], run)
        self.assertIn("graph.html", run.json["written"], run)


class 添付の_md_の中の画像(unittest.TestCase):
    def repo(self, note, attachments="- ノート `note.md`"):
        repo = Repo(self)
        module(repo, "甲", attachments=attachments)
        repo.write("modules/甲/note.md", note)
        return repo

    def test_画像のファイルが無い時は_check_でも_graph_でも警告になる(self):
        repo = self.repo("# ノート\n\n![図](無い.png)\n")
        for run in (check(repo), graph(repo)):
            self.assertEqual(run.code, 0, run)
            self.assertEqual(results(run, "error"), [], run)
            self.assertEqual(results(run, "warning"), ["attached-image-missing"], run)
            warning = found(run, "attached-image-missing")[0]
            self.assertEqual(warning["module"], "甲", run)
            self.assertEqual(warning["file"], "modules/甲/note.md", run)
            self.assertIn("無い.png", warning["text"], run)

    def test_在る画像と_URL_と_コードの中の画像は_警告にならない(self):
        repo = self.repo(
            "# ノート\n\n![在る](fig.png)\n![外](https://example.com/a.png)\n"
            "`![文中のコード](無い1.png)`\n\n```\n![囲まれたコード](無い2.png)\n```\n"
        )
        repo.write("modules/甲/fig.png", b"\x89PNG")
        run = check(repo)
        self.assertEqual(results(run, "warning"), [], run)

    def test_画像の経路は_その_md_の在るフォルダからの相対で見る(self):
        repo = self.repo("![図](fig.png)\n", attachments="- ノート `notes/note.md`")
        repo.write("modules/甲/notes/note.md", "![図](fig.png)\n![上](../上.png)\n")
        repo.write("modules/甲/fig.png", b"\x89PNG")  # 正本のフォルダに在っても，ノートのフォルダには無い
        repo.write("modules/甲/上.png", b"\x89PNG")
        run = check(repo)
        self.assertEqual(results(run, "warning"), ["attached-image-missing"], run)
        self.assertEqual(found(run, "attached-image-missing")[0]["file"], "modules/甲/notes/note.md", run)

    def test_2_つのモジュールが同じ_md_を添付しても_1_度だけ出る(self):
        repo = self.repo("![図](無い.png)\n")
        module(repo, "乙", attachments="- 甲のノート `../甲/note.md`")
        run = check(repo)
        self.assertEqual(results(run, "warning"), ["attached-image-missing"], run)

    def test_添付の節に載っていない_md_と_無い_md_は見ない(self):
        repo = self.repo("# ノート\n", attachments="- ノート `note.md`")
        repo.write("modules/甲/他.md", "![図](無い.png)\n")
        run = check(repo)
        self.assertEqual(results(run, "warning"), [], run)

    def test_頁にならない_md_の中は見ない(self):
        repo = Repo(self)
        repo.write("外/note.md", "![図](無い.png)\n")
        module(repo, "甲", attachments="- 根の外のノート `../../外/note.md`")
        run = check(repo)
        self.assertEqual(found(run, "attached-image-missing"), [], run)


class 頁にならなかった添付の_md(unittest.TestCase):
    def test_モジュールの根の外を指す_md_は_情報と警告の両方が出る(self):
        repo = Repo(self)
        repo.write("外/note.md", "# 外のノート\n")
        module(repo, "甲", attachments="- 根の外のノート `../../外/note.md`")
        for run in (check(repo), graph(repo)):
            self.assertEqual(run.code, 0, run)
            self.assertEqual(results(run, "warning"), ["attachment-outside-modules"], run)
            self.assertEqual(results(run, "info"), ["attached-page-outside-modules"], run)
            info = found(run, "attached-page-outside-modules")[0]
            self.assertEqual(info["module"], "甲", run)
            self.assertIn("../../外/note.md", info["text"], run)

    def test_UTF8_として読めない_md_は_情報が出る(self):
        repo = Repo(self)
        module(repo, "甲", attachments="- ノート `note.md`")
        repo.write("modules/甲/note.md", "ノート".encode("shift_jis"))
        for run in (check(repo), graph(repo)):
            self.assertEqual(run.code, 0, run)
            self.assertEqual(results(run, "warning"), [], run)
            self.assertEqual(results(run, "info"), ["attached-page-unreadable"], run)
            self.assertIn("UTF-8", found(run, "attached-page-unreadable")[0]["text"], run)
        self.assertEqual(repo.files("sfk/out/attached"), [])

    def test_頁の経路がファイルとフォルダで重なる_md_は_情報が出る(self):
        repo = Repo(self)
        module(repo, "甲", attachments="- ノート `x.md`\n- 下のノート `x.md.html/y.md`")
        repo.write("modules/甲/x.md", "# 上\n")
        repo.write("modules/甲/x.md.html/y.md", "# 下\n")
        for run in (check(repo), graph(repo)):
            self.assertEqual(run.code, 0, run)
            self.assertEqual(results(run, "info"), ["attached-page-path-conflict"], run)
            info = found(run, "attached-page-path-conflict")[0]
            self.assertIn("x.md.html/y.md", info["text"], run)
        # 知らせた通り，先の 1 枚だけが頁になっている
        self.assertEqual(repo.files("sfk/out/attached"), ["sfk/out/attached/甲/x.md.html"])

    def test_頁になる_md_と_md_でない添付と_無い_md_は_情報にならない(self):
        repo = Repo(self)
        module(repo, "甲", attachments="- ノート `note.md`\n- 表 `a.csv`")
        repo.write("modules/甲/note.md", "# ノート\n")
        repo.write("modules/甲/a.csv", "x\n")
        run = check(repo)
        self.assertEqual(run.json["results"], [], run)

    def test_結果と件数は_check_と_graph_で同じ(self):
        repo = Repo(self)
        module(repo, "甲", attachments="- a `a.md`\n- b `a.md.html/b.md`\n- c `c.md`")
        repo.write("modules/甲/a.md", "# a\n")
        repo.write("modules/甲/a.md.html/b.md", "# b\n")
        repo.write("modules/甲/c.md", b"\xff\xfe")
        first, second = check(repo), graph(repo)
        self.assertEqual(first.json["results"], second.json["results"])
        self.assertEqual(first.json["counts"], second.json["counts"])


if __name__ == "__main__":
    unittest.main()
