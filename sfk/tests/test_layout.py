"""配置：導入したリポジトリの `sfk/` の 1 段目に在るのは，入口，読む文書，目録，git から外す指定，`internal/` `tests/` だけである

守る範囲：1（保つ接点．動かせない経路，文書の経路，既定の出力先が，`sfk/` の 1 段目に在る）

道具の中身（部品，サブコマンドの口，頁の雛形，同梱の第三者の物）は，全て `sfk/internal/` の下に在り，
`sfk/` の 1 段目には無い．出力を作った後は，1 段目に `out/` が加わる．
見るのは CLI の外側（配布元から `install` で導入した一時のリポジトリに，置かれた物）だけである

`sfk/.gitignore`（出力と Python のキャッシュを git から外す指定．中身は `test_cli.py` が確かめている）も，
1 段目に在る物である．出力が今までと同じ置き場に出て，利用者が自分の `.gitignore` の行を直さずに済む事は，
これが在る事に頼る

`sfk/internal/` の中は，流れのフォルダに分かれていて，部品は，フォルダの名前を付けて読まれる
（例：`from check import checker`）．部品と同じ名前のファイルが，`sfk/` の 1 段目や `sfk/internal/` の直下に
在っても，流れのフォルダと同じ名前のパッケージが，リポジトリの根に在っても，それは読まれない
"""
import re
import unittest

from sample import module
from support import Repo, build_manifest, distribution, run_cli

# `sfk/` の 1 段目に在る物：入口，スキルの本文，マニュアル，書式の説明，雛形，手順の文書，流れの文章，目録，git から外す指定
FILES = {"__main__.py", "SKILL.md", "MANUAL.md", "FORMAT.md", "TEMPLATE.md", "VERIFYING.md", "FLOW.md", "manifest.json", ".gitignore"}
# 内部と，同梱のテスト
FOLDERS = {"internal", "tests"}
# 出力を作った後に加わる，既定の出力先
OUT = "out"

# `sfk/internal/` の中の，流れのフォルダと，その中の部品
PARTS = {
    "core": ("common", "config", "modules", "output", "codes", "report"),
    "check": ("checker", "depend", "bibliography", "confidence", "stamps", "linked"),
    "graph": ("depgraph", "attached"),
    "verify": ("pairing", "material", "vreport", "recorder"),
    "lifecycle": ("installer", "manifest"),
}
# `sfk/internal/` の直下に在るフォルダ：流れのフォルダと，サブコマンドの口，同梱の第三者の物
INSIDE = set(PARTS) | {"commands", "vendor"}
# 読まれてはならない所に置く，壊れたファイルの中身
BROKEN = "raise RuntimeError('このファイルを読んではならない')\n"


def first_level(repo):
    """`sfk/` の 1 段目に在る物：（ファイルの名前の集まり，フォルダの名前の集まり）"""
    entries = list(repo.tool.iterdir())
    files = {entry.name for entry in entries if entry.is_file()}
    return files, {entry.name for entry in entries} - files


class 配置(unittest.TestCase):
    def setUp(self):
        self.target = Repo(self, tool=False)
        run = distribution(self).run("install", self.target.root)
        self.assertEqual(run.code, 0, run)

    def test_導入した直後の_1_段目は_入口と文書と目録と_internal_と_tests_だけ(self):
        self.assertEqual(first_level(self.target), (FILES, FOLDERS))

    def test_出力を作った後は_1_段目に_out_が加わる(self):
        module(self.target, "甲")
        run = self.target.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(first_level(self.target), (FILES, FOLDERS | {OUT}))

    def test_道具の中身は_internal_の下に在る(self):
        inside = self.target.files("sfk/internal")
        for kind, suffix in (("部品とサブコマンドの口", ".py"), ("頁の雛形", ".html"), ("同梱の第三者の物", "LICENSE")):
            with self.subTest(kind=kind):
                self.assertTrue([path for path in inside if path.endswith(suffix)], inside)

    def test_internal_の直下は_フォルダ_7_つだけ(self):
        entries = list((self.target.tool / "internal").iterdir())
        self.assertEqual([entry.name for entry in entries if not entry.is_dir()], [])
        self.assertEqual({entry.name for entry in entries}, INSIDE)
        self.assertEqual(len(INSIDE), 7)

    def test_部品は_流れのフォルダに在る(self):
        inside = self.target.files("sfk/internal")
        for folder, names in PARTS.items():
            for name in names:
                with self.subTest(folder=folder, name=name):
                    self.assertIn("sfk/internal/{}/{}.py".format(folder, name), inside)
                    self.assertNotIn("sfk/internal/{}.py".format(name), inside)

    def test_頁の雛形は_graph_の下に在る(self):
        pages = [path for path in self.target.files("sfk/internal") if path.endswith((".html", ".js")) and "/vendor/" not in path]
        self.assertEqual(
            pages,
            ["sfk/internal/graph/page/" + name for name in ("attached_template.html", "graph_template.html", "sfk_layout.js", "sfk_markdown.js")],
        )

    def test_同梱の第三者の物の説明が名指す道具の経路は_在る(self):
        readmes = [path for path in self.target.files("sfk/internal/vendor") if path.endswith("/README.md")]
        self.assertEqual(len(readmes), 3, readmes)
        named = {path for readme in readmes for path in re.findall(r"`(sfk/[^`]+)`", self.target.read(readme))}
        self.assertTrue(named)
        for path in sorted(named):
            with self.subTest(path=path):
                self.assertTrue(self.target.path(path).exists())

    def test_update_の_help_の例の経路は_部品の在るフォルダを指す(self):
        usage = self.target.run("update", "--help").stdout
        folders = set(re.findall(r"(sfk/(?:[A-Za-z0-9_]+/)*)[甲乙]\.py", usage))
        self.assertTrue(folders)
        parts = {"sfk/internal/{}/".format(folder) for folder in PARTS}
        for folder in sorted(folders):
            with self.subTest(folder=folder):
                self.assertIn(folder, parts)


class 読む起点(unittest.TestCase):
    def works(self, repo):
        """道具が動く：入口の `--help`（9 個の口の全てと，口が読む部品の全てを読む）と，依存図"""
        module(repo, "甲")
        for argv in (["--help"], ["graph", "--json"]):
            with self.subTest(argv=argv):
                self.assertEqual(repo.run(*argv, process=True).code, 0)
                run = run_cli("-m", ["sfk"] + argv, cwd=repo.root)
                self.assertEqual(run.code, 0, run)

    def test_部品と同じ名前の壊れたファイルが_sfk_の_1_段目と_internal_の直下に在っても_道具が動く(self):
        source = distribution(self)
        for names in PARTS.values():
            for name in names:
                source.write("sfk/{}.py".format(name), BROKEN)
                source.write("sfk/internal/{}.py".format(name), BROKEN)
        # 目録を作る部品を直に打つ時も，壊れたファイルを読まない
        build_manifest(source)
        target = Repo(self, tool=False)
        run = source.run("install", target.root)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.read("sfk/internal/common.py"), BROKEN)
        self.works(target)

    def test_流れのフォルダと同じ名前のパッケージが_リポジトリの根に在っても_道具が動く(self):
        repo = Repo(self)
        for folder in PARTS:
            repo.write(folder + "/__init__.py", BROKEN)
        self.works(repo)


if __name__ == "__main__":
    unittest.main()
