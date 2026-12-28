"""削除：`uninstall`

守る範囲：5（削除が，利用者の物を変えない事）と，1（保つ接点．`uninstall` の引数と `--json` の欄，出力の一覧 `sfk-written.json`）

導入先の CLI で打つ．既定は試行で，`--apply` を付けた時だけ消す．
出力先の「前回書いた物の一覧」（`sfk-written.json`）は，出力の部品の代わりに，テストが書く
"""
import json
import os
import re
import sys
import unittest
from pathlib import Path

from support import GUIDES, Repo, build_manifest, distribution, set_version

MANIFEST = "sfk/manifest.json"

# 出力先の直下に在る，前回書いた物の一覧
WRITTEN = "sfk-written.json"


def installed(case, source=None):
    """`source`（省けば今の版の配布元）から導入した，導入先のリポジトリ"""
    target = Repo(case, tool=False)
    run = (source or distribution(case)).run("install", target.root)
    case.assertEqual(run.code, 0, run)
    return target


def tool_paths(repo):
    """目録に載った物（道具のファイルと案内ファイル）と目録の経路．名前順"""
    manifest = json.loads(repo.read(MANIFEST))
    return sorted(list(manifest["files"]) + list(manifest["guides"]) + [MANIFEST])


def write_outputs(repo, out, names):
    """出力先 `out` に，道具が書いた物に見立てたファイルと，その一覧を書く"""
    for name in names:
        repo.write("{}/{}".format(out, name), "道具が作った物：{}\n".format(name))
    repo.write("{}/{}".format(out, WRITTEN), json.dumps({"written": names}, ensure_ascii=False))


def folders(repo):
    """リポジトリの中の全てのフォルダ（根からの相対）"""
    found = []
    for folder, dirs, _names in os.walk(str(repo.root)):
        found += [(Path(folder) / d).relative_to(repo.root).as_posix() for d in dirs]
    return sorted(found)


class 試行(unittest.TestCase):
    def test_引数なしは_消す物の一覧を出し_何も消さない(self):
        target = installed(self)
        target.write("modules/甲/甲.md", "# 甲\n")
        write_outputs(target, "sfk/out", ["check.md", "pages/甲.html"])
        before, folders_before = target.hashes(), folders(target)
        run = target.run("uninstall", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["command"], "uninstall", run)
        self.assertIs(run.json["applied"], False, run)
        self.assertEqual(run.json["root"], str(target.root), run)
        outputs = ["sfk/out/check.md", "sfk/out/pages/甲.html", "sfk/out/" + WRITTEN]
        self.assertEqual(run.json["files"], sorted(tool_paths(target) + outputs), run)
        for folder in ("sfk", "sfk/internal/commands", "sfk/out", "sfk/out/pages", ".claude", ".agents/skills/soft-formalization"):
            self.assertIn(folder, run.json["folders"], run)
        self.assertEqual(run.json["modified"], [], run)
        self.assertEqual(run.json["remaining"], [], run)
        self.assertEqual(target.hashes(), before, run)
        self.assertEqual(folders(target), folders_before, run)

    def test_人向けには_試行である事と_消す物と_実行の引数を言う(self):
        target = installed(self)
        before = target.hashes()
        run = target.run("uninstall")
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        for word in ["試行", "--apply", str(target.root)] + tool_paths(target):
            self.assertIn(word, run.stdout, run)
        self.assertEqual(target.hashes(), before, run)


class 実行(unittest.TestCase):
    def test_道具の物だけが消え_モジュールと設定は残る(self):
        target = installed(self)
        mine = ["modules/甲/甲.md", "modules/甲/図.png", "sfk.toml", "README.md", ".claude/settings.json"]
        for path in mine:
            target.write(path, 'title = "利用者の物"\n' if path == "sfk.toml" else "利用者の物：{}\n".format(path))
        before = target.hashes()
        expected = tool_paths(target)
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertIs(run.json["ok"], True, run)
        self.assertIs(run.json["applied"], True, run)
        self.assertEqual(run.json["files"], expected, run)
        # 残るのは利用者の物だけで，中身は変わらない
        self.assertEqual(target.hashes(), {path: before[path] for path in mine})
        # 空になった親のフォルダも消える．利用者の物が在るフォルダは残る
        self.assertEqual(folders(target), [".claude", "modules", "modules/甲"])
        for folder in ("sfk", "sfk/internal/commands", ".agents", ".claude/skills"):
            self.assertIn(folder, run.json["folders"], run)
        self.assertNotIn(".claude", run.json["folders"], run)

    def test_道具が作った出力は_前回書いた一覧の物だけが消える(self):
        target = installed(self)
        write_outputs(target, "sfk/out", ["check.md", "graph.html", "vendor/katex/katex.min.js", "既に無い物.html"])
        target.path("sfk/out/既に無い物.html").unlink()
        target.write("sfk/out/利用者の物.txt", "利用者の物\n")
        target.write("sfk/out/vendor/利用者の物.txt", "利用者の物\n")
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.files(), ["sfk/out/vendor/利用者の物.txt", "sfk/out/利用者の物.txt"])
        self.assertEqual(folders(target), ["sfk", "sfk/out", "sfk/out/vendor"])
        self.assertEqual(run.json["remaining"], ["sfk/out/vendor/利用者の物.txt", "sfk/out/利用者の物.txt"], run)
        for path in ("sfk/out/check.md", "sfk/out/vendor/katex/katex.min.js", "sfk/out/" + WRITTEN):
            self.assertIn(path, run.json["files"], run)
        self.assertNotIn("sfk/out/既に無い物.html", run.json["files"], run)
        self.assertIn("sfk/out/vendor/katex", run.json["folders"], run)

    def test_一覧の無い出力先には触れない(self):
        target = installed(self)
        target.write("sfk/out/graph.html", "一覧が無いので，道具の物とは言えない\n")
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.files(), ["sfk/out/graph.html"])

    def test_設定で変えた出力先の出力も消える(self):
        target = installed(self)
        target.write("sfk.toml", 'out = "docs/site"\n')
        target.write("docs/README.md", "利用者の物\n")
        write_outputs(target, "docs/site", ["graph.html", "pages/甲.html"])
        # 設定を変える前に，既定の出力先に作った物も残っている
        write_outputs(target, "sfk/out", ["check.md"])
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.files(), ["docs/README.md", "sfk.toml"])
        self.assertEqual(folders(target), ["docs"])
        for path in ("docs/site/graph.html", "docs/site/pages/甲.html", "docs/site/" + WRITTEN, "sfk/out/check.md"):
            self.assertIn(path, run.json["files"], run)

    def test_根の外の出力先では_出力先より上のフォルダを消さない(self):
        target = installed(self)
        target.write("sfk.toml", 'out = "../外/site"\n')
        outside = target.root.parent / "外"  # 一時フォルダの中で，リポジトリの外
        write_outputs(target, "../外/site", ["graph.html"])
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.files(), ["sfk.toml"])
        # 空になった出力先は消えるが，その上のフォルダは，空でも残る
        self.assertEqual(os.listdir(str(outside)), [])
        self.assertIn(str(outside / "site" / "graph.html"), run.json["files"], run)
        self.assertIn(str(outside / "site"), run.json["folders"], run)

    def test_Python_のキャッシュも消える(self):
        target = installed(self)
        target.write("sfk/tests/__pycache__/support.cpython-39.pyc", b"\x00")
        target.write("sfk/internal/commands/__pycache__/check.cpython-313.pyc", b"\x00")
        target.write("sfk/__pycache__/利用者の物.txt", "キャッシュでない物は残す\n")
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.files(), ["sfk/__pycache__/利用者の物.txt"])
        self.assertEqual(folders(target), ["sfk", "sfk/__pycache__"])
        for path in ("sfk/tests/__pycache__/support.cpython-39.pyc", "sfk/internal/commands/__pycache__/check.cpython-313.pyc"):
            self.assertIn(path, run.json["files"], run)

    @unittest.skipIf(sys.pycache_prefix is not None, "この python3 は，キャッシュを道具のフォルダの外に書く")
    def test_削除を打つ時に_Python_が書くキャッシュも残らない(self):
        target = installed(self)
        target.write("sfk.toml", 'title = "題"\n')  # 設定を読む部品（古い python3 では，同梱の tomli）も読ませる
        run = target.run("uninstall", "--apply", "--json", env={"PYTHONDONTWRITEBYTECODE": ""})
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.files(), ["sfk.toml"])
        self.assertEqual(folders(target), [])
        self.assertTrue([path for path in run.json["files"] if re.search(r"sfk/internal/core/__pycache__/common\..*\.pyc$", path)], run)

    def test_利用者が足したファイルと_そのフォルダは残る(self):
        target = installed(self)
        mine = ["sfk/利用者のメモ.txt", "sfk/internal/commands/利用者の物.py", ".claude/skills/soft-formalization/利用者の物.md"]
        for path in mine:
            target.write(path, "利用者の物\n")
        before = target.hashes()
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.hashes(), {path: before[path] for path in mine})
        self.assertEqual(folders(target), [".claude", ".claude/skills", ".claude/skills/soft-formalization", "sfk", "sfk/internal", "sfk/internal/commands"])
        self.assertEqual(run.json["remaining"], ["sfk/internal/commands/利用者の物.py", "sfk/利用者のメモ.txt"], run)

    def test_既に消されている道具の物が在っても_進む(self):
        target = installed(self)
        target.path("sfk/SKILL.md").unlink()
        target.path(GUIDES[0]).unlink()
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.files(), [])
        self.assertEqual(folders(target), [])
        self.assertNotIn("sfk/SKILL.md", run.json["files"], run)

    def test_道具のフォルダの中から打っても_同じに消える(self):
        target = installed(self)
        target.write("modules/甲/甲.md", "# 甲\n")
        run = target.run("uninstall", "--apply", "--json", cwd="sfk/internal/commands")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.files(), ["modules/甲/甲.md"])

    def test_人向けには_消した物と_モジュールと設定が残る事を言う(self):
        target = installed(self)
        expected = tool_paths(target)
        run = target.run("uninstall", "--apply")
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        for word in ["消しました", "モジュール", str(target.root)] + expected:
            self.assertIn(word, run.stdout, run)
        self.assertNotIn("試行", run.stdout, run)


class 直されたファイル(unittest.TestCase):
    def setUp(self):
        self.target = installed(self)
        self.target.write("sfk/SKILL.md", self.target.read("sfk/SKILL.md") + "利用者が直した\n")
        self.target.write(GUIDES[1], self.target.read(GUIDES[1]) + "利用者が直した\n")
        self.modified = sorted([GUIDES[1], "sfk/SKILL.md"])

    def test_試行は_直されたファイルを言う(self):
        run = self.target.run("uninstall", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["modified"], self.modified, run)
        run = self.target.run("uninstall")
        self.assertIn("--include-modified", run.stdout, run)

    def test_実行の引数だけでは_何も消さずに止まり_一覧を出す(self):
        before = self.target.hashes()
        run = self.target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 2, run)
        self.assertIs(run.json["ok"], False, run)
        self.assertEqual(run.json["modified"], self.modified, run)
        self.assertEqual(self.target.hashes(), before, run)
        run = self.target.run("uninstall", "--apply")
        self.assertEqual((run.code, run.stdout), (2, ""), run)
        for word in self.modified + ["--include-modified"]:
            self.assertIn(word, run.stderr, run)
        self.assertEqual(self.target.hashes(), before, run)

    def test_別の明示の引数を付けると_直されたファイルも消える(self):
        run = self.target.run("uninstall", "--apply", "--include-modified", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(self.target.files(), [])
        self.assertEqual(run.json["modified"], self.modified, run)

    def test_実行の引数が無ければ_別の引数だけでは消さない(self):
        before = self.target.hashes()
        run = self.target.run("uninstall", "--include-modified", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertIs(run.json["applied"], False, run)
        self.assertEqual(self.target.hashes(), before, run)


class 削除が止まる時(unittest.TestCase):
    """どの時も，終了コード 2 で，何も消さない"""

    def stopped_uninstall(self, repo):
        before, folders_before = repo.hashes(), folders(repo)
        for args in (["--apply", "--include-modified", "--json"], ["--json"]):
            run = repo.run("uninstall", *args)
            self.assertEqual(run.code, 2, run)
            self.assertEqual(run.json["command"], "uninstall", run)
            self.assertIs(run.json["ok"], False, run)
            self.assertEqual(repo.hashes(), before, run)
            self.assertEqual(folders(repo), folders_before, run)
        return run

    def test_目録が無い所では_何も消さない(self):
        repo = Repo(self)  # 道具は在るが，目録が無い（導入された所ではない）
        for guide in GUIDES:
            repo.write(guide, "x")
        write_outputs(repo, "sfk/out", ["check.md"])
        run = self.stopped_uninstall(repo)
        self.assertIn("目録", run.json["reason"], run)

    def test_目録が壊れている(self):
        target = installed(self)
        target.write(MANIFEST, "{")
        run = self.stopped_uninstall(target)
        self.assertIn("目録", run.json["reason"], run)

    def test_設定を読めない(self):
        target = installed(self)
        target.write("sfk.toml", "out = [\n")
        run = self.stopped_uninstall(target)
        self.assertIn("sfk.toml", run.json["reason"], run)

    def test_出力の一覧が壊れている(self):
        broken = [
            "{",
            "[]",
            json.dumps({"written": "check.md"}),
            json.dumps({"written": [1]}),
            json.dumps({"written": ["../../modules/甲/甲.md"]}),
            json.dumps({"written": ["/etc/hosts"]}),
            json.dumps({"written": ["a//b"]}),
            json.dumps({"written": ["a\\b"]}),
        ]
        for text in broken:
            with self.subTest(text=text):
                target = installed(self)
                target.write("modules/甲/甲.md", "# 甲\n")
                target.write("sfk/out/check.md", "x")
                target.write("sfk/out/" + WRITTEN, text)
                run = self.stopped_uninstall(target)
                self.assertIn("sfk/out/" + WRITTEN, run.json["reason"], run)

    def test_出力の一覧がモジュールや設定を指す時は_何も消さない(self):
        # 出力先をリポジトリの根にすると，モジュールの根も設定も，出力先の中に在る
        for path in ("modules/甲/甲.md", "sfk.toml"):
            with self.subTest(path=path):
                target = installed(self)
                target.write("sfk.toml", 'out = "."\n')
                target.write("modules/甲/甲.md", "# 甲\n")
                target.write("check.md", "道具が作った物\n")
                target.write(WRITTEN, json.dumps({"written": ["check.md", path]}, ensure_ascii=False))
                run = self.stopped_uninstall(target)
                self.assertIn(path, run.json["reason"], run)

    def test_モジュールの根の中の一覧には_触れずに止まる(self):
        # 出力先がモジュールの根の中に在る時，check と graph は書かない．そこに在る一覧は，道具の物ではない
        target = installed(self)
        target.write("sfk.toml", 'out = "modules/出力"\n')
        target.write("modules/甲/甲.md", "# 甲\n")
        write_outputs(target, "modules/出力", ["check.md"])
        run = self.stopped_uninstall(target)
        self.assertIn("modules/出力", run.json["reason"], run)

    @unittest.skipUnless(hasattr(os, "symlink"), "シンボリックリンクを作れない")
    def test_出力の一覧が_リンクを通してモジュールを指す時も_何も消さない(self):
        target = installed(self)
        target.write("modules/甲/甲.md", "# 甲\n")
        write_outputs(target, "sfk/out", ["check.md"])
        try:
            os.symlink(str(target.path("modules")), str(target.path("sfk/out/近道")))
        except (OSError, NotImplementedError):
            self.skipTest("シンボリックリンクを作れない")
        target.write("sfk/out/" + WRITTEN, json.dumps({"written": ["check.md", "近道/甲/甲.md"]}, ensure_ascii=False))
        run = self.stopped_uninstall(target)
        self.assertIn("近道/甲/甲.md", run.json["reason"], run)

    def test_目録が_道具のフォルダと案内ファイルの他を指す時は_何も消さない(self):
        for field, path in (("files", "modules/甲/甲.md"), ("files", "sfk.toml"), ("files", "sfk/../sfk.toml"), ("guides", "sfk.toml")):
            with self.subTest(field=field, path=path):
                target = installed(self)
                target.write("modules/甲/甲.md", "# 甲\n")
                target.write("sfk.toml", 'title = "題"\n')
                manifest = json.loads(target.read(MANIFEST))
                manifest[field][path] = "0" * 64
                target.write(MANIFEST, json.dumps(manifest, ensure_ascii=False))
                run = self.stopped_uninstall(target)
                self.assertIn("目録", run.json["reason"], run)


class 通し(unittest.TestCase):
    def test_導入_更新_削除を通しても_モジュールと設定のハッシュが変わらない(self):
        target = Repo(self, tool=False)
        mine = ["modules/甲/甲.md", "modules/甲/添付.bin", "modules/乙/乙.md", "sfk.toml"]
        for path in mine:
            target.write(path, 'title = "題"\n' if path == "sfk.toml" else "利用者の物：{}\n".format(path))
        before = target.hashes()
        old = distribution(self)
        self.assertEqual(old.run("install", target.root).code, 0)
        self.assertEqual({path: h for path, h in target.hashes().items() if path in mine}, before)
        # 新しい版に見立てた配布元で更新する
        new = distribution(self)
        set_version(new, "99.0.0")
        build_manifest(new)
        run = new.run("update", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual({path: h for path, h in target.hashes().items() if path in mine}, before)
        # 導入先の（新しい版の）道具で消す
        write_outputs(target, "sfk/out", ["check.md", "graph.html"])
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["version"], "99.0.0", run)
        self.assertEqual(target.hashes(), before)
        self.assertEqual(folders(target), ["modules", "modules/乙", "modules/甲"])


if __name__ == "__main__":
    unittest.main()
