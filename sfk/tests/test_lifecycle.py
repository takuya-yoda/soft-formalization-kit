"""道具の一生の通し：導入 → モジュールを置く → 検査 → 依存図 → 更新 → 削除

守る範囲：5（導入・更新・削除が，利用者の物を変えない事．検査と依存図を挟んだ通し）

空のリポジトリに道具を導入し，利用者がモジュールと設定を置き，検査し，依存図を作り，新しい版に
更新し，削除する．その間，利用者の物（モジュールの根の下と `sfk.toml`）が 1 バイトも変わらず，
削除の後には，利用者の物だけが残る事を確かめる

サブコマンドごとの細かい振る舞いは，それぞれのテスト（`test_install.py` `test_check.py`
`test_graph.py` `test_update.py` `test_uninstall.py`）が見る．ここで見るのは，繋げた時の約束だけである

配布元は，試す道具の写しから作る（`support.py` の `distribution`）．例題にも窓口にも依らないので，
道具を導入しただけのリポジトリでも走る
"""
import unittest
from pathlib import PurePosixPath

from sample import module
from support import GUIDES, Repo, build_manifest, distribution, set_version
from test_documents import from_template
from test_uninstall import folders

# 新しい版に見立てた配布元の版と，その版が足すファイル
NEWER = "99.0.0"
ADDED = "sfk/新しい部品.py"

# 添付の `.md`（頁になる）と，道具が読めない形式の添付
NOTE = "# 手順の覚え書き\n\n$x_{n+1} = r x_n (1 - x_n)$ を 100 回くり返した\n\n| r | 値 |\n|---|---|\n| 2 | 0.5 |\n"
BINARY = bytes(range(256))


def newer(case):
    """新しい版に見立てた配布元：版を上げ，ファイルを 1 つ足し，1 つ直してある"""
    source = distribution(case)
    set_version(source, NEWER)
    source.write(ADDED, "# 新しい版が足す部品\n")
    source.write("sfk/FORMAT.md", source.read("sfk/FORMAT.md") + "\n新しい版が足した説明\n")
    build_manifest(source)
    return source


class 通し(unittest.TestCase):
    def lifecycle(self, settings, modules, out):
        """一生を通す．`settings` は `sfk.toml` の中身，`modules` はモジュールの根，`out` は出力先（どちらも根からの相対）"""
        target = Repo(self, tool=False)

        # 導入：空のリポジトリに，道具と案内ファイルだけが置かれる
        run = distribution(self).run("install", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        tool = target.files()
        self.assertTrue(all(path.startswith("sfk/") or path in GUIDES for path in tool), tool)

        # 利用者が，設定とモジュールを置く．1 つは雛形から（`FORMAT.md` の手順），1 つはそれを前提に引き，添付を持つ
        target.write("sfk.toml", settings)
        from_template(target, "土台", root=modules)
        folder = module(
            target, "結果", root=modules, premises="- `土台`",
            attachments="- 手順の覚え書き `手順.md`\n- 生のデータ `data.bin`",
        )
        target.write(folder + "/手順.md", NOTE)
        target.write(folder + "/data.bin", BINARY)
        target.write(modules + "/根の直下の覚え書き.txt", "道具が読まないファイル\n")
        mine = dict(target.hashes(modules), **{"sfk.toml": target.hashes()["sfk.toml"]})
        self.assertEqual(len(mine), 6)
        # 利用者の物が在るフォルダ（それより上のフォルダを含む）
        mine_folders = sorted(
            {parent.as_posix() for path in mine for parent in PurePosixPath(path).parents} - {"."}
        )

        def untouched(step):
            """モジュールの根の下と設定が，置いた時のままである（直されても，足されても，消されてもいない）"""
            now = dict(target.hashes(modules), **{"sfk.toml": target.hashes().get("sfk.toml")})
            self.assertEqual(now, mine, "{}の後で，利用者の物が変わった".format(step))

        # 検査
        run = target.run("check", "--json")
        self.assertEqual(run.code, 0, run)
        counts = run.json["counts"]
        self.assertEqual((counts["modules"], counts["edges"], counts["errors"], counts["warnings"]), (2, 1, 0, 0), run)
        self.assertIn(out + "/check.md", target.files())
        untouched("検査")

        # 依存図：頁と，添付の `.md` の頁が出来る
        run = target.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertIn("graph.html", run.json["written"], run)
        self.assertIn("attached/結果/手順.md.html", run.json["written"], run)
        outputs = [out + "/" + name for name in run.json["written"]]
        self.assertEqual([path for path in outputs if path not in target.files()], [])
        untouched("依存図")

        # 更新：新しい版に見立てた配布元から
        run = newer(self).run("update", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        self.assertIn(ADDED, target.files())
        self.assertIn("新しい版が足した説明", target.read("sfk/FORMAT.md"))
        untouched("更新")
        # 更新は出力に触れず，更新の後の道具も動く
        self.assertEqual([path for path in outputs if path not in target.files()], [])
        run = target.run("graph", "--json")
        self.assertEqual((run.code, run.json["version"]), (0, NEWER), run)
        untouched("更新の後の依存図")

        # 削除：試行は何も消さない
        before = target.hashes()
        run = target.run("uninstall", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.hashes(), before)

        # 削除：実行すると，利用者の物だけが残る（ファイルも，フォルダも）
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.hashes(), mine)
        self.assertEqual(folders(target), mine_folders)

    def test_既定の置き場で_一生を通しても_モジュールと設定が変わらず_削除の後はそれだけが残る(self):
        self.lifecycle('title = "通しの題"\n', "modules", "sfk/out")

    def test_モジュールの根と出力先を変えても_同じである(self):
        self.lifecycle('modules = "notes/formal"\nout = "public/graph"\n', "notes/formal", "public/graph")


if __name__ == "__main__":
    unittest.main()
