"""道具の物がシンボリックリンクに置き換えられている時の，`update` `uninstall` `install`

守る範囲：5（導入・更新・削除が，利用者の物を変えない事．リンクの先の物に，書かず，消さない事），1（保つ接点．止まった時の `--json` の欄 `links` `existing`），6（文書が，道具と食い違わない事．`update --help`）

道具の物（目録に載った経路）や，`sfk/` の中の途中のフォルダが，他所へのリンクに置き換えられていると，
そこへ書く・そこを消す事は，リンクの先の物（利用者のモジュールかも知れない）を変える事になる．
`update` と `uninstall` は，リンクの先に触れない．見るのは，終了コードと，前後のファイルの中身だけである
"""
import hashlib
import os
import unittest

from support import GUIDES, Repo, distribution
from test_update import installed, newer, older

LINKS = hasattr(os, "symlink")


def link(case, repo, path, to):
    """`path`（根からの相対）に在る物を消して，`to`（根からの相対）へのシンボリックリンクに置き換える"""
    here = repo.path(path)
    if here.is_file() or here.is_symlink():
        here.unlink()
    here.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(str(repo.path(to)), str(here))
    except (OSError, NotImplementedError):
        case.skipTest("シンボリックリンクを作れない")


def state(repo):
    """リポジトリの中身：リンクでないファイルのハッシュと，リンクである経路 → リンクの先"""
    files, links = {}, {}
    for folder, dirs, names in os.walk(str(repo.root)):
        for name in dirs + names:
            path = os.path.join(folder, name)
            key = os.path.relpath(path, str(repo.root)).replace(os.sep, "/")
            if os.path.islink(path):
                links[key] = os.readlink(path)
            elif os.path.isfile(path):
                with open(path, "rb") as reader:
                    files[key] = hashlib.sha256(reader.read()).hexdigest()
    return files, links


@unittest.skipUnless(LINKS, "シンボリックリンクを作れない")
class 更新(unittest.TestCase):
    def stopped(self, source, target, linked, *options):
        """`update` が，何も変えずに終了コード 2 で止まり，リンクの経路 `linked` を言う事を確かめる"""
        before = state(target)
        run = source.run("update", target.root, "--json", *options)
        self.assertEqual(run.code, 2, run)
        self.assertEqual(run.json["links"], [linked], run)
        self.assertIn(linked, run.json["reason"], run)
        # 直し方：リンクを外してから打ち直す
        self.assertIn("リンクを外して", run.json["reason"], run)
        self.assertEqual(state(target), before, run)
        return run

    def test_直された道具のファイルがリンクの時は_上書きの指定でも進まず_リンクの先に書かない(self):
        target = installed(self)
        mine = target.write("modules/甲/補助.md", "利用者の物\n")
        link(self, target, "sfk/FORMAT.md", "modules/甲/補助.md")
        source = newer(self)
        for options in (["--overwrite", "sfk/FORMAT.md"], ["--overwrite-all"]):
            with self.subTest(options=options):
                self.stopped(source, target, "sfk/FORMAT.md", *options)
        self.assertEqual(mine.read_bytes().decode("utf-8"), "利用者の物\n")

    def test_リンクのファイルを_残す_と指定すれば進み_リンクにも_その先にも触れない(self):
        target = installed(self)
        mine = target.write("modules/甲/補助.md", "利用者の物\n")
        link(self, target, "sfk/FORMAT.md", "modules/甲/補助.md")
        run = newer(self).run("update", target.root, "--json", "--keep", "sfk/FORMAT.md")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["kept"], ["sfk/FORMAT.md"], run)
        self.assertTrue(target.path("sfk/FORMAT.md").is_symlink())
        self.assertEqual(mine.read_bytes().decode("utf-8"), "利用者の物\n")

    def test_中身が同じでも_リンクなら_差し替えずに止まる(self):
        # 中身が目録と同じなので，直されたファイルには数えられない．指定なしで差し替えに進む所で止まる
        target = installed(self, older(self, {"sfk/変わる物.txt": "古い\n"}))
        mine = target.write("modules/甲/写し.txt", "古い\n")
        link(self, target, "sfk/変わる物.txt", "modules/甲/写し.txt")
        self.stopped(newer(self, {"sfk/変わる物.txt": "新しい\n"}), target, "sfk/変わる物.txt")
        self.assertEqual(mine.read_bytes().decode("utf-8"), "古い\n")

    def test_新しい版で無くなるファイルがリンクの時は_消さずに止まる(self):
        target = installed(self, older(self, {"sfk/古い版/無くなる物.txt": "古い\n"}))
        target.write("modules/甲/写し.txt", "古い\n")
        link(self, target, "sfk/古い版/無くなる物.txt", "modules/甲/写し.txt")
        self.stopped(newer(self), target, "sfk/古い版/無くなる物.txt")

    def test_新しい版が置く経路に_先の無いリンクが在る時も_止まる(self):
        target = installed(self)
        link(self, target, "sfk/新しい物.txt", "modules/甲/未だ無い.txt")
        self.stopped(newer(self, {"sfk/新しい物.txt": "新しい\n"}), target, "sfk/新しい物.txt")
        self.assertFalse(target.path("modules/甲/未だ無い.txt").exists())

    def test_道具のフォルダの中の途中のフォルダがリンクの時は_止まる(self):
        target = installed(self, older(self, {"sfk/部品/変わる物.txt": "古い\n"}))
        mine = target.write("modules/甲/部品/変わる物.txt", "古い\n")
        target.path("sfk/部品/変わる物.txt").unlink()
        target.path("sfk/部品").rmdir()
        link(self, target, "sfk/部品", "modules/甲/部品")
        self.stopped(newer(self, {"sfk/部品/変わる物.txt": "新しい\n"}), target, "sfk/部品")
        self.assertEqual(mine.read_bytes().decode("utf-8"), "古い\n")

    def test_案内ファイルがリンクの時も_止まる(self):
        target = installed(self)
        mine = target.write("modules/甲/案内の写し.md", target.read(GUIDES[0]))
        link(self, target, GUIDES[0], "modules/甲/案内の写し.md")
        self.stopped(newer(self, {GUIDES[0]: "新しい案内\n"}), target, GUIDES[0])
        self.assertNotEqual(mine.read_bytes().decode("utf-8"), "新しい案内\n")

    def test_触れない経路のリンクは_更新を止めない(self):
        # 利用者が足した物（目録に無い物）がリンクでも，更新は，それに触れずに進む
        target = installed(self)
        target.write("modules/甲/メモ.txt", "利用者の物\n")
        link(self, target, "sfk/利用者のメモ.txt", "modules/甲/メモ.txt")
        run = newer(self).run("update", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        self.assertTrue(target.path("sfk/利用者のメモ.txt").is_symlink())

    def test_help_が_リンクで止まる事を言う(self):
        usage = distribution(self).run("update", "--help").stdout
        for word in ("シンボリックリンク", "links"):
            self.assertIn(word, usage)


class 残した後(unittest.TestCase):
    def test_help_が_残した後は同じ版で打ち直せない事と_手で写す道を言う(self):
        usage = distribution(self).run("update", "--help").stdout
        for word in ("同じ版", "打ち直せない", "配布元の同じファイルを，手で導入先に写す"):
            self.assertIn(word, usage)

    def test_残した後に_同じ版で打ち直すと_止まる(self):
        # --help に書いた通りである事を，打って確かめる
        target = installed(self)
        target.write("sfk/internal/core/common.py", target.read("sfk/internal/core/common.py") + "# 利用者の直し\n")
        source = newer(self)
        self.assertEqual(source.run("update", target.root, "--keep", "sfk/internal/core/common.py").code, 0)
        run = source.run("update", target.root, "--json", "--overwrite", "sfk/internal/core/common.py")
        self.assertEqual(run.code, 2, run)
        self.assertEqual((run.json["installed"], run.json["available"]), ("99.0.0", "99.0.0"), run)
        # 配布元の同じファイルを手で写すと，直されたファイルでなくなる
        target.write("sfk/internal/core/common.py", source.read("sfk/internal/core/common.py"))
        run = target.run("uninstall", "--json")
        self.assertEqual((run.code, run.json["modified"]), (0, []), run)


@unittest.skipUnless(LINKS, "シンボリックリンクを作れない")
class 削除(unittest.TestCase):
    def test_リンクに置き換えられた道具のファイルは_リンクだけが消え_先は残る(self):
        target = installed(self)
        mine = target.write("modules/甲/補助.md", "利用者の物\n")
        link(self, target, "sfk/FORMAT.md", "modules/甲/補助.md")
        # 中身が目録と違うので，直されたファイルとして止まる
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual((run.code, run.json["modified"]), (2, ["sfk/FORMAT.md"]), run)
        self.assertTrue(target.path("sfk/FORMAT.md").is_symlink())
        run = target.run("uninstall", "--apply", "--include-modified", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.files(), ["modules/甲/補助.md"])
        self.assertEqual(mine.read_bytes().decode("utf-8"), "利用者の物\n")

    def test_中身が同じリンクも_リンクだけが消え_先は残る(self):
        target = installed(self)
        mine = target.write("modules/甲/写し.md", target.read("sfk/FORMAT.md"))
        link(self, target, "sfk/FORMAT.md", "modules/甲/写し.md")
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.files(), ["modules/甲/写し.md"])
        self.assertTrue(mine.is_file())

    def test_先の無いリンクや_フォルダへのリンクに置き換えられた道具のファイルも_リンクだけが消える(self):
        target = installed(self)
        target.write("modules/甲/フォルダ/利用者の物.txt", "x\n")
        link(self, target, "sfk/FORMAT.md", "modules/甲/未だ無い.md")
        link(self, target, "sfk/TEMPLATE.md", "modules/甲/フォルダ")
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        files, links = state(target)
        self.assertEqual((sorted(files), links), (["modules/甲/フォルダ/利用者の物.txt"], {}), run)
        self.assertFalse(target.path("sfk").exists())

    def test_道具のフォルダの中の途中のフォルダがリンクの時は_何も消さずに止まる(self):
        # リンクのフォルダを通して消すと，リンクの先のファイルが消える
        target = installed(self)
        for path in target.files("sfk/internal/vendor/markdown-it"):
            target.write("modules/甲/markdown-it/" + path.split("/")[-1], target.path(path).read_bytes())
            target.path(path).unlink()
        target.path("sfk/internal/vendor/markdown-it").rmdir()
        link(self, target, "sfk/internal/vendor/markdown-it", "modules/甲/markdown-it")
        before = state(target)
        for options in ((), ("--apply",), ("--apply", "--include-modified")):
            with self.subTest(options=options):
                run = target.run("uninstall", "--json", *options)
                self.assertEqual(run.code, 2, run)
                self.assertEqual(run.json["links"], ["sfk/internal/vendor/markdown-it"], run)
                self.assertIn("リンクを外して", run.json["reason"], run)
                self.assertEqual(state(target), before, run)


@unittest.skipUnless(LINKS, "シンボリックリンクを作れない")
class 導入(unittest.TestCase):
    def test_導入先の_道具が置く経路が_先の無いリンクでも_何も書かずに止まる(self):
        for path in ("sfk", GUIDES[0], GUIDES[1]):
            with self.subTest(path=path):
                target = Repo(self, tool=False)
                link(self, target, path, "他所/未だ無い物")
                before = state(target)
                run = distribution(self).run("install", target.root, "--json")
                self.assertEqual(run.code, 2, run)
                self.assertEqual(run.json["existing"], [path], run)
                self.assertEqual(state(target), before, run)
                self.assertFalse(target.path("他所").exists())

    def test_導入先の_道具が置く経路が_在る物へのリンクでも_何も書かずに止まる(self):
        target = Repo(self, tool=False)
        target.write("他所/道具/利用者の物.txt", "x\n")
        target.write("他所/SKILL.md", "利用者の物\n")
        link(self, target, "sfk", "他所/道具")
        link(self, target, GUIDES[0], "他所/SKILL.md")
        before = state(target)
        run = distribution(self).run("install", target.root, "--json")
        self.assertEqual(run.code, 2, run)
        self.assertEqual(run.json["existing"], ["sfk", GUIDES[0]], run)
        self.assertEqual(state(target), before, run)


if __name__ == "__main__":
    unittest.main()
