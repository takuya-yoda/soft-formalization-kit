"""導入：目録（道具の物の一覧）と，`install`

配布元（窓口のリポジトリを clone した物の代わり）は，補助の `distribution` が一時フォルダに作る
"""
import hashlib
import json
import os
import unittest
from pathlib import Path

from support import GUIDES, Repo, build_manifest, distribution, run_cli

MANIFEST = "sfk/manifest.json"


def manifest_of(repo):
    """リポジトリの中の目録を読む"""
    return json.loads(repo.read(MANIFEST))


class 目録(unittest.TestCase):
    def test_道具の版と書式の版と_全てのファイルのハッシュを持つ(self):
        source = distribution(self)
        manifest = manifest_of(source)
        self.assertEqual(manifest["version"], "1.0.0")
        self.assertEqual(manifest["format"], 1)
        # 目録に載るのは，`sfk/` の中の，目録自身の他の全てのファイル
        hashes = source.hashes()
        inside = {path: h for path, h in hashes.items() if path.startswith("sfk/") and path != MANIFEST}
        self.assertEqual(manifest["files"], inside)
        self.assertIn("sfk/__main__.py", manifest["files"])
        self.assertIn("sfk/tests/support.py", manifest["files"])
        # 外に置く案内ファイル 2 つは，別の欄に載る
        self.assertEqual(manifest["guides"], {guide: hashes[guide] for guide in GUIDES})

    def test_出力と_Python_のキャッシュは載せない(self):
        source = distribution(self)
        before = manifest_of(source)
        source.write("sfk/out/graph.html", "<html>")
        source.write("sfk/out/sub/page.html", "<html>")
        source.write("sfk/__pycache__/common.cpython-39.pyc", b"\x00")
        source.write("sfk/commands/__pycache__/check.cpython-313.pyc", b"\x00")
        source.write("sfk/tests/stray.pyc", b"\x00")
        build_manifest(source)
        self.assertEqual(manifest_of(source), before)
        # 載せないのは `sfk/` の直下の `out/` だけ．足されたファイルは載る
        source.write("sfk/tests/out/x.txt", "x")
        build_manifest(source)
        after = manifest_of(source)
        self.assertEqual(sorted(set(after["files"]) - set(before["files"])), ["sfk/tests/out/x.txt"])

    def test_作り直しても_中身が同じなら_目録は同じ(self):
        source = distribution(self)
        before = source.hashes()
        build_manifest(source)
        self.assertEqual(source.hashes(), before)

    def test_案内ファイルが無い所では_目録を作らずに終了コード_2(self):
        source = distribution(self)
        source.path(MANIFEST).unlink()
        source.path(GUIDES[1]).unlink()
        before = source.hashes()
        run = run_cli(source.tool / "manifest.py", [], cwd=source.root)
        self.assertEqual((run.code, run.stdout), (2, ""), run)
        self.assertIn(GUIDES[1], run.stderr, run)
        self.assertEqual(source.hashes(), before)


class 導入(unittest.TestCase):
    def test_目録に載った物と案内ファイルを_導入先に置く(self):
        source = distribution(self)
        target = Repo(self, tool=False)
        target.write("README.md", "利用者の物\n")
        run = source.run("install", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        self.assertIs(run.json["ok"], True, run)
        # 導入先に在るのは，配布元と同じ中身の `sfk/`（目録を含む）と案内ファイル 2 つ，元から在った物
        expected = dict(source.hashes())
        expected["README.md"] = target.hashes()["README.md"]
        self.assertEqual(target.hashes(), expected)
        # 導入先のファイルのハッシュが，導入先の目録と合う
        manifest = manifest_of(target)
        listed = dict(manifest["files"])
        listed.update(manifest["guides"])
        hashes = target.hashes()
        self.assertEqual({path: hashes[path] for path in listed}, listed)
        # 書いた経路の一覧
        self.assertEqual(run.json["target"], str(target.root), run)
        self.assertEqual(run.json["written"], sorted(source.hashes()), run)
        # 導入先の CLI が動く
        version = target.run("--version")
        self.assertEqual((version.code, version.stdout), (0, "1.0.0\n"), version)

    def test_モジュールの根と設定と例題を作らない(self):
        source = distribution(self)
        target = Repo(self, tool=False)
        run = source.run("install", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        outside = [path for path in target.files() if not path.startswith("sfk/")]
        self.assertEqual(sorted(outside), sorted(GUIDES))
        self.assertFalse(target.path("modules").exists())
        self.assertFalse(target.path("sfk.toml").exists())

    def test_目録に載っていない物は写さず_配布元には何も書かない(self):
        source = distribution(self)
        source.write("sfk/out/graph.html", "<html>")
        source.write("sfk/__pycache__/common.cpython-39.pyc", b"\x00")
        source.write("sfk/目録の後に足した物.txt", "x")
        source.write("modules/甲/甲.md", "# 甲\n")
        source.write("sfk.toml", "")
        before = source.hashes()
        target = Repo(self, tool=False)
        run = source.run("install", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(source.hashes(), before)
        manifest = manifest_of(source)
        expected = sorted(list(manifest["files"]) + list(manifest["guides"]) + [MANIFEST])
        self.assertEqual(target.files(), expected)

    def test_人向けには_導入先と置いた物を言う(self):
        source = distribution(self)
        target = Repo(self, tool=False)
        run = source.run("install", target.root)
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        for word in [str(target.root), "sfk/"] + list(GUIDES):
            self.assertIn(word, run.stdout, run)

    def test_導入先は_打つ場所からの相対の経路でも指せる(self):
        source = distribution(self)
        target = Repo(self, tool=False)
        target.write("sub/x.txt", "x")
        run = run_cli(source.tool, ["install", "..", "--json"], cwd=target.path("sub"))
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["target"], str(target.root), run)
        self.assertIn("sfk/__main__.py", target.files())

    def test_導入先の道具から_更に別の所へ導入できる(self):
        source = distribution(self)
        first = Repo(self, tool=False)
        second = Repo(self, tool=False)
        self.assertEqual(source.run("install", first.root).code, 0)
        run = first.run("install", second.root, "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(second.hashes(), first.hashes())


class 導入が止まる時(unittest.TestCase):
    """どの時も，終了コード 2 で，導入先に何も書かない"""

    def assert_stopped(self, run, target, before):
        self.assertEqual(run.code, 2, run)
        self.assertEqual(run.json["command"], "install", run)
        self.assertIs(run.json["ok"], False, run)
        self.assertEqual(target.hashes(), before, run)
        self.assertEqual(folders(target), self.folders_before, run)

    def stopped_install(self, source, target, *args):
        """打つ前後で導入先が変わらない事を確かめて，打った結果を返す"""
        before = target.hashes()
        self.folders_before = folders(target)
        run = source.run("install", *(args or (target.root,)) + ("--json",))
        self.assert_stopped(run, target, before)
        return run

    def test_配布元に目録が無い(self):
        source = distribution(self)
        source.path(MANIFEST).unlink()
        target = Repo(self, tool=False)
        run = self.stopped_install(source, target)
        self.assertIn("目録", run.json["reason"], run)
        # 人向けには，理由を標準エラーに出す
        run = source.run("install", target.root)
        self.assertEqual((run.code, run.stdout), (2, ""), run)
        self.assertIn("目録", run.stderr, run)

    def test_導入先に_道具が置く経路の物が既に在る(self):
        cases = [
            ("sfk/利用者の物.txt", ["sfk"]),  # `sfk/` がフォルダとして在る
            ("sfk", ["sfk"]),  # `sfk` がファイルとして在る
            (GUIDES[0], [GUIDES[0]]),
            (GUIDES[1], [GUIDES[1]]),
            (".claude", [".claude"]),  # 案内ファイルの途中の経路が，フォルダでない
            (".agents/skills", [".agents/skills"]),
        ]
        source = distribution(self)
        for path, existing in cases:
            with self.subTest(path=path):
                target = Repo(self, tool=False)
                target.write(path, "利用者の物\n")
                run = self.stopped_install(source, target)
                self.assertEqual(run.json["existing"], existing, run)
                self.assertIn(existing[0], run.json["reason"], run)

    def test_在った経路は_全て言う(self):
        source = distribution(self)
        target = Repo(self, tool=False)
        for path in ("sfk/x.txt",) + GUIDES:
            target.write(path, "利用者の物\n")
        run = self.stopped_install(source, target)
        self.assertEqual(sorted(run.json["existing"]), sorted(("sfk",) + GUIDES), run)

    def test_案内ファイルの置き場のフォルダが在るだけなら_止まらない(self):
        source = distribution(self)
        target = Repo(self, tool=False)
        target.write(".claude/settings.json", "{}\n")
        target.write(".claude/skills/別のスキル/SKILL.md", "利用者の物\n")
        target.path(".agents/skills/soft-formalization").mkdir(parents=True)
        before = target.hashes()
        run = source.run("install", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        after = target.hashes()
        self.assertEqual({path: after[path] for path in before}, before)
        self.assertEqual(sorted(set(after) - set(before)), run.json["written"])

    def test_導入先が無い_フォルダでない_配布元と同じ(self):
        source = distribution(self)
        target = Repo(self, tool=False)
        target.write("file.txt", "x")
        for where in (target.root / "nosuch", target.root / "file.txt", source.root):
            with self.subTest(where=where):
                source_before = source.hashes()
                run = self.stopped_install(source, target, where)
                self.assertIn(str(where), run.json["reason"], run)
                self.assertEqual(source.hashes(), source_before, run)
        self.assertFalse(target.path("nosuch").exists())

    def test_配布元と同じ所は_別の書き方で指しても止まる(self):
        source = distribution(self)
        before = source.hashes()
        for cwd, where in ((source.root, "."), (source.tool, ".."), (source.root, "sfk/..")):
            with self.subTest(where=where):
                run = run_cli(source.tool, ["install", where, "--json"], cwd=cwd)
                self.assertEqual(run.code, 2, run)
                self.assertEqual(source.hashes(), before, run)

    def test_配布元の中身が目録と合わない(self):
        target = Repo(self, tool=False)
        for change in ("直した", "消した"):
            with self.subTest(change=change):
                source = distribution(self)
                if change == "直した":
                    source.write("sfk/common.py", source.read("sfk/common.py") + "# 直した\n")
                else:
                    source.path(GUIDES[0]).unlink()
                run = self.stopped_install(source, target)
                self.assertEqual(
                    (run.json["changed"], run.json["missing"]),
                    (["sfk/common.py"], []) if change == "直した" else ([], [GUIDES[0]]),
                    run,
                )

    def test_目録が壊れている(self):
        target = Repo(self, tool=False)
        good = manifest_of(distribution(self))
        # 経路が `sfk/` と案内ファイルの他を指す目録．ハッシュは合わせておく
        extra = hashlib.sha256(b"x").hexdigest()
        outside = dict(good, files=dict(good["files"], **{"sfk/../外.txt": extra}))
        elsewhere = dict(good, guides=dict(good["guides"], **{"外.txt": extra}))
        for broken in ("{", "[]", json.dumps(dict(good, files=[])), json.dumps(outside), json.dumps(elsewhere)):
            with self.subTest(broken=broken[:40]):
                source = distribution(self)
                source.write(MANIFEST, broken)
                source.write("外.txt", "x")
                run = self.stopped_install(source, target)
                self.assertIn("目録", run.json["reason"], run)
                self.assertNotIn("changed", run.json, run)

    @unittest.skipIf(not hasattr(os, "geteuid") or os.geteuid() == 0, "書き込みを止められない環境")
    def test_途中で書けなくなった時は_書いた物を消して止まる(self):
        source = distribution(self)
        target = Repo(self, tool=False)
        # 2 つ目の案内ファイルの置き場を，書けないフォルダにする（1 つ目は書ける）
        locked = target.path(".agents")
        locked.mkdir()
        os.chmod(str(locked), 0o555)
        self.addCleanup(os.chmod, str(locked), 0o755)
        run = self.stopped_install(source, target)
        self.assertIn(str(target.root), run.json["reason"], run)


class 案内ファイルとスキルの本文(unittest.TestCase):
    def setUp(self):
        self.target = Repo(self, tool=False)
        run = distribution(self).run("install", self.target.root)
        self.assertEqual(run.code, 0, run)

    def test_案内ファイル_2_つは中身が同じで_名前と説明と_本文を読む指示だけを持つ(self):
        first, second = [self.target.read(guide) for guide in GUIDES]
        self.assertEqual(first, second)
        opening, front, body = first.split("---\n", 2)
        self.assertEqual(opening, "")
        # frontmatter は，両製品に共通の 2 項目だけ
        fields = dict(line.split(": ", 1) for line in front.splitlines())
        self.assertEqual(list(fields), ["name", "description"])
        self.assertEqual(fields["name"], "soft-formalization")
        self.assertTrue(fields["description"].strip())
        # 本文は，スキルの本文を全文読む指示の 1 文だけ
        lines = [line for line in body.splitlines() if line.strip()]
        self.assertEqual(len(lines), 1, body)
        self.assertIn("`sfk/SKILL.md`", lines[0])
        self.assertIn("全文", lines[0])

    def test_スキルの本文が道具の中に在り_check_と_help_の打ち方を言う(self):
        self.assertIn("sfk/SKILL.md", manifest_of(self.target)["files"])
        body = self.target.read("sfk/SKILL.md")
        for word in ("python3 sfk check", "python3 sfk --help", "--json"):
            self.assertIn(word, body)


def folders(repo):
    """リポジトリの中の全てのフォルダ（根からの相対）"""
    found = []
    for folder, dirs, _names in os.walk(str(repo.root)):
        found += [(Path(folder) / d).relative_to(repo.root).as_posix() for d in dirs]
    return sorted(found)


if __name__ == "__main__":
    unittest.main()
