"""出力の一覧の守り：一覧（`sfk-written.json`）が，道具の物や，設定の `bib` のファイルを指す時

守る範囲：5（削除が，利用者の物を変えない事．出力の一覧が，道具の物や `.bib` を指す時に，何も消さず，何も書かない事）と，1（保つ接点．出力の一覧 `sfk-written.json` と，出力先）

`check` `graph` `uninstall` は，出力先の一覧を通して，前に書いた物を消し，書き直す．一覧が（手で直されて，
または壊れて）道具の物や `.bib` を指す時は，何も消さず，何も書かずに，終了コード 2 で止まる．
一覧は，出力の部品の代わりに，テストが書く．見るのは，終了コードと，前後のファイルのハッシュだけである
"""
import json
import os
import unittest

from sample import module
from support import GUIDES, Repo, distribution

LIST = "sfk-written.json"
MANIFEST = "sfk/manifest.json"

# 出力の一覧を読むサブコマンドの打ち方
COMMANDS = (["check"], ["graph"], ["uninstall"], ["uninstall", "--apply", "--include-modified"])


def installed(case):
    """道具を導入した（目録の在る）リポジトリ"""
    target = Repo(case, tool=False)
    run = distribution(case).run("install", target.root)
    case.assertEqual(run.code, 0, run)
    return target


def listed(repo, out, names):
    """出力先 `out` に，`names` を載せた一覧を書く（載せた物そのものは，書かない）"""
    where = LIST if out == "." else "{}/{}".format(out, LIST)
    repo.write(where, json.dumps({"written": names}, ensure_ascii=False))


class 止まる(unittest.TestCase):
    def stopped(self, repo, word, commands=COMMANDS):
        """どの打ち方でも，終了コード 2 で止まり，何も変わらず，理由が `word` を言う事を確かめる"""
        before = repo.hashes()
        for args in commands:
            with self.subTest(args=args):
                run = repo.run(*(args + ["--json"]))
                self.assertEqual(run.code, 2, run)
                self.assertIs(run.json["ok"], False, run)
                self.assertIn(word, run.json["reason"], run)
                self.assertEqual(repo.hashes(), before, run)

    def test_一覧が_目録に載った物か_目録か_案内ファイルを指す時(self):
        # 出力先をリポジトリの根にすると，道具の物も，出力先の中に在る
        for path in ("sfk/internal/core/common.py", "sfk/internal/vendor/katex/katex.min.js", MANIFEST, GUIDES[0], GUIDES[1]):
            with self.subTest(path=path):
                target = installed(self)
                target.write("sfk.toml", 'out = "."\n')
                module(target, "甲")
                target.write("check.md", "道具が作った物\n")
                listed(target, ".", ["check.md", path])
                self.stopped(target, path)

    def test_一覧が_設定の_bib_のファイルを指す時(self):
        target = installed(self)
        target.write("sfk.toml", 'out = "."\nbib = "文献/refs.bib"\n')
        target.write("文献/refs.bib", "@book{a, title = {A}}\n")
        module(target, "甲")
        listed(target, ".", ["文献/refs.bib"])
        self.stopped(target, "文献/refs.bib")

    def test_設定に書いていない_bib_は_守りの外(self):
        # 道具は，設定が指す .bib だけを知っている
        target = installed(self)
        target.write("sfk.toml", 'out = "."\n')
        target.write("古い出力.bib", "x\n")
        module(target, "甲")
        listed(target, ".", ["古い出力.bib"])
        self.assertEqual(target.run("graph").code, 0)  # graph は，一覧の物を消して作り直す
        self.assertNotIn("古い出力.bib", target.files())

    def test_目録の無い所では_道具のフォルダの中の物を守る(self):
        # 目録が無いと，どれが道具の物かを決められないので，道具のフォルダの中の物の全てを守る
        # （出力先が道具のフォルダの中に在る時の，その出力先の中だけを除く）．
        # uninstall は，目録が無ければ，それだけで止まる
        for path in ("sfk/internal/core/common.py", "sfk/利用者が足した物.txt", "sfk/tests/support.py"):
            with self.subTest(path=path):
                repo = Repo(self)
                repo.write("sfk.toml", 'out = "."\n')
                repo.write("sfk/利用者が足した物.txt", "x\n")
                module(repo, "甲")
                listed(repo, ".", [path])
                self.stopped(repo, path, commands=COMMANDS[:2])

    def test_書く先が道具の物に当たる時も_書かずに止まる(self):
        # 出力先を，道具の中身のフォルダ（`sfk/internal`）にすると，依存図が写す同梱の物が，道具の物と同じ経路になる．
        # 一覧に載っていても（前に書いた事になっていても），消して書き直さない
        target = installed(self)
        target.write("sfk.toml", 'out = "sfk/internal"\n')
        module(target, "甲")
        listed(target, "sfk/internal", ["vendor/katex/katex.min.js"])
        self.stopped(target, "vendor/katex/katex.min.js")

    @unittest.skipUnless(hasattr(os, "symlink"), "シンボリックリンクを作れない")
    def test_一覧が_リンクを通して道具の物を指す時(self):
        target = installed(self)
        module(target, "甲")
        target.write("sfk/out/check.md", "道具が作った物\n")
        try:
            os.symlink(str(target.path("sfk")), str(target.path("sfk/out/近道")))
        except (OSError, NotImplementedError):
            self.skipTest("シンボリックリンクを作れない")
        listed(target, "sfk/out", ["check.md", "近道/internal/core/common.py"])
        self.stopped(target, "近道/internal/core/common.py")


class 普通の使い方は止まらない(unittest.TestCase):
    def lifecycle(self, toml, out):
        target = installed(self)
        if toml:
            target.write("sfk.toml", toml)
        target.write("refs.bib", "@book{a, title = {A}, year = {2000}, url = {https://example.com/a}}\n")
        module(target, "甲", attachments="- ノート `note.md`", references="- a" if "bib" in toml else None)
        target.write("modules/甲/note.md", "# ノート\n")
        kept = {path: digest for path, digest in target.hashes().items() if not path.startswith(("sfk/", "."))}
        for command in ("check", "graph", "check", "graph"):
            run = target.run(command, "--json")
            self.assertEqual(run.code, 0, run)
        self.assertIn("{}/graph.html".format(out), target.files())
        self.assertEqual(target.run("uninstall", "--json").code, 0)
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.hashes(), kept, run)

    def test_既定の出力先(self):
        self.lifecycle("", "sfk/out")

    def test_設定で変えた出力先と_bib(self):
        self.lifecycle('out = "docs/図"\nbib = "refs.bib"\n', "docs/図")

    def test_道具のフォルダの中の_別の出力先(self):
        self.lifecycle('out = "sfk/別の出力"\n', "sfk/別の出力")

    def test_目録の無い所でも_既定の出力先と_変えた出力先に書ける(self):
        for toml in ("", 'out = "docs"\n', 'out = "sfk/別の出力"\n'):
            with self.subTest(toml=toml):
                repo = Repo(self)
                if toml:
                    repo.write("sfk.toml", toml)
                module(repo, "甲")
                for command in ("check", "graph", "check", "graph"):
                    self.assertEqual(repo.run(command).code, 0)


if __name__ == "__main__":
    unittest.main()
