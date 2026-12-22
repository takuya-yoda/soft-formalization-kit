"""更新：`update`

新しい版の配布元の CLI で `update <導入先>` を打つ．配布元（古い版と新しい版）は，補助の
`distribution` が一時フォルダに作った物を書き換えて作る
"""
import hashlib
import json
import os
import unittest
from pathlib import Path

from support import GUIDES, Repo, build_manifest, distribution, set_version

MANIFEST = "sfk/manifest.json"


def manifest_of(repo):
    """リポジトリの中の目録を読む"""
    return json.loads(repo.read(MANIFEST))


def distribution_of(case, version, files=None):
    """版を `version` に書き換えた配布元．`files`（経路 → 中身）を足してから，目録を作り直す"""
    source = distribution(case)
    set_version(source, version)
    for path, content in (files or {}).items():
        source.write(path, content)
    build_manifest(source)
    return source


def older(case, files=None):
    """古い版に見立てた配布元"""
    return distribution_of(case, "0.9.0", files)


def newer(case, files=None):
    """新しい版に見立てた配布元"""
    return distribution_of(case, "99.0.0", files)


def installed(case, source=None):
    """`source`（省けば古い版の配布元）から導入した，導入先のリポジトリ"""
    target = Repo(case, tool=False)
    run = (source or older(case)).run("install", target.root)
    case.assertEqual(run.code, 0, run)
    return target


def folders(repo):
    """リポジトリの中の全てのフォルダ（根からの相対）"""
    found = []
    for folder, dirs, _names in os.walk(str(repo.root)):
        found += [(Path(folder) / d).relative_to(repo.root).as_posix() for d in dirs]
    return sorted(found)


class 更新(unittest.TestCase):
    def test_直されていない道具は_新しい版と同じ中身になる(self):
        target = installed(self, older(self, {"sfk/古い版/無くなる物.txt": "古い\n", "sfk/変わる物.txt": "古い\n"}))
        source = newer(self, {"sfk/新しい版/足される物.txt": "新しい\n", "sfk/変わる物.txt": "新しい\n"})
        run = source.run("update", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        self.assertIs(run.json["ok"], True, run)
        # 差し替わり，無くなった物は消え，足された物は置かれ，目録は新しい版の物になる
        self.assertEqual(target.hashes(), source.hashes())
        self.assertEqual(folders(target), folders(source))
        self.assertEqual(manifest_of(target)["version"], "99.0.0")
        # 導入先の CLI は新しい版になっている
        version = target.run("--version")
        self.assertEqual((version.code, version.stdout), (0, "99.0.0\n"), version)
        # 変えた・消した経路の一覧
        self.assertEqual(run.json["target"], str(target.root), run)
        self.assertEqual((run.json["from"], run.json["to"]), ("0.9.0", "99.0.0"), run)
        self.assertEqual(run.json["replaced"], ["sfk/common.py", MANIFEST, "sfk/変わる物.txt"], run)
        self.assertEqual(run.json["added"], ["sfk/新しい版/足される物.txt"], run)
        self.assertEqual(run.json["removed"], ["sfk/古い版/無くなる物.txt"], run)
        self.assertEqual(run.json["kept"], [], run)

    def test_人向けには_版と_変えた経路を言う(self):
        target = installed(self, older(self, {"sfk/無くなる物.txt": "古い\n"}))
        source = newer(self, {"sfk/足される物.txt": "新しい\n"})
        run = source.run("update", target.root)
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        for word in (str(target.root), "0.9.0", "99.0.0", "sfk/common.py", "sfk/足される物.txt", "sfk/無くなる物.txt"):
            self.assertIn(word, run.stdout, run)

    def test_案内ファイルは_中身が同じなら触れない(self):
        target = installed(self)
        source = newer(self)
        # 書き込みが起きれば止まるように，案内ファイルとその置き場を，書けなくしておく
        locked = []
        for guide in GUIDES:
            locked += [target.path(guide), target.path(guide).parent]
        stats = {}
        for path in locked:
            os.chmod(str(path), 0o444 if path.is_file() else 0o555)
            self.addCleanup(os.chmod, str(path), 0o644 if path.is_file() else 0o755)
            stats[path] = os.stat(str(path))
        run = source.run("update", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        for path in locked:
            after = os.stat(str(path))
            self.assertEqual((after.st_ino, after.st_mtime_ns), (stats[path].st_ino, stats[path].st_mtime_ns), path)
        for guide in GUIDES:
            self.assertNotIn(guide, run.json["replaced"] + run.json["added"] + run.json["removed"], run)

    def test_モジュールと設定と出力先と_利用者が足したファイルに触れない(self):
        target = installed(self, older(self, {"sfk/古い版/無くなる物.txt": "古い\n"}))
        mine = [
            "modules/甲/甲.md",
            "modules/甲/図.png",
            "sfk.toml",
            "sfk/out/graph.html",
            "sfk/out/sfk-written.json",
            "sfk/利用者のメモ.txt",
            "sfk/古い版/利用者の物.txt",
            "sfk/tests/test_利用者の物.py",
            ".claude/skills/別のスキル/SKILL.md",
            "README.md",
        ]
        for path in mine:
            target.write(path, "利用者の物：{}\n".format(path))
        before = target.hashes()
        source = newer(self, {"sfk/新しい版/足される物.txt": "新しい\n"})
        run = source.run("update", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        after = target.hashes()
        self.assertEqual({path: after[path] for path in mine}, {path: before[path] for path in mine})
        # 利用者の物の他は，新しい版と同じ
        self.assertEqual({path: h for path, h in after.items() if path not in mine}, source.hashes())
        self.assertNotIn("sfk/古い版/無くなる物.txt", after)


class 更新が止まる時(unittest.TestCase):
    """どの時も，終了コード 2 で，導入先の何も変えない"""

    def stopped_update(self, source, target, *args):
        """打つ前後で導入先が変わらない事を確かめて，打った結果を返す"""
        before, folders_before = target.hashes(), folders(target)
        run = source.run("update", *(args or (target.root,)) + ("--json",))
        self.assertEqual(run.code, 2, run)
        self.assertEqual(run.json["command"], "update", run)
        self.assertIs(run.json["ok"], False, run)
        self.assertEqual(target.hashes(), before, run)
        self.assertEqual(folders(target), folders_before, run)
        return run

    def test_導入先の版が同じか新しい(self):
        target = installed(self, distribution_of(self, "2.10.0"))
        for version in ("2.10.0", "2.9.5", "2.9"):
            with self.subTest(version=version):
                source = distribution_of(self, version, {"sfk/足される物.txt": "x"})
                run = self.stopped_update(source, target)
                self.assertEqual((run.json["installed"], run.json["available"]), ("2.10.0", version), run)
                for word in ("2.10.0", version):
                    self.assertIn(word, run.json["reason"], run)
        # 新しい版なら進む（版は，文字の順ではなく，数の順で比べる）
        run = distribution_of(self, "2.11.0").run("update", target.root, "--json")
        self.assertEqual(run.code, 0, run)

    def test_新しい版が足すファイルの経路に_目録に無い物が在る(self):
        source = newer(self, {"sfk/足される物.txt": "新しい\n", "sfk/新しい版/足される物.txt": "新しい\n"})
        cases = [
            ("sfk/足される物.txt", ["sfk/足される物.txt"]),  # 同じ経路にファイルが在る
            ("sfk/足される物.txt/利用者の物.txt", ["sfk/足される物.txt"]),  # 同じ経路にフォルダが在る
            ("sfk/新しい版", ["sfk/新しい版"]),  # 途中の経路が，フォルダでない
        ]
        for path, existing in cases:
            with self.subTest(path=path):
                target = installed(self)
                target.write(path, "利用者の物\n")
                run = self.stopped_update(source, target)
                self.assertEqual(run.json["existing"], existing, run)
                self.assertIn(existing[0], run.json["reason"], run)
        # 中身が新しい版と同じでも，目録に無い物には書かない
        target = installed(self)
        target.write("sfk/足される物.txt", "新しい\n")
        run = self.stopped_update(source, target)
        self.assertEqual(run.json["existing"], ["sfk/足される物.txt"], run)

    def test_導入先に道具が無い(self):
        source = newer(self)
        target = Repo(self, tool=False)
        target.write("modules/甲/甲.md", "# 甲\n")
        run = self.stopped_update(source, target)
        self.assertIn("install", run.json["reason"], run)
        # `sfk/` が在っても，目録が無ければ，道具が導入された所とは見ない
        target.write("sfk/利用者の物.txt", "x")
        run = self.stopped_update(source, target)
        self.assertIn("目録", run.json["reason"], run)

    def test_導入先が無い_フォルダでない_導入元と同じ(self):
        source = newer(self)
        target = installed(self)
        target.write("file.txt", "x")
        for where in (target.root / "nosuch", target.root / "file.txt", source.root, source.tool / ".."):
            with self.subTest(where=where):
                source_before = source.hashes()
                run = self.stopped_update(source, target, where)
                self.assertEqual(source.hashes(), source_before, run)

    def test_導入先の道具で_自分自身を更新しようとしても止まる(self):
        target = installed(self)
        before = target.hashes()
        run = target.run("update", ".", "--json")
        self.assertEqual(run.code, 2, run)
        self.assertEqual(target.hashes(), before, run)

    def test_配布元に目録が無い_配布元の中身が目録と合わない(self):
        target = installed(self)
        source = newer(self)
        source.write("sfk/SKILL.md", source.read("sfk/SKILL.md") + "目録の後に直した\n")
        run = self.stopped_update(source, target)
        self.assertEqual(run.json["changed"], ["sfk/SKILL.md"], run)
        source.path(MANIFEST).unlink()
        run = self.stopped_update(source, target)
        self.assertIn("目録", run.json["reason"], run)

    def test_導入先の目録が壊れている(self):
        target = installed(self)
        target.write(MANIFEST, "{")
        run = self.stopped_update(newer(self), target)
        self.assertIn("目録", run.json["reason"], run)

    def test_目録が_道具のフォルダと案内ファイルの他を指す時は_何も変えない(self):
        # 導入先の目録が利用者の物を指す（新しい版に無いので，消す物に数えられ得る）時と，
        # 配布元の目録が利用者の物を指す（導入先に書く物に数えられ得る）時
        mine = {"modules/甲/甲.md": "# 甲\n", "sfk.toml": 'title = "題"\n'}
        for where in ("導入先", "配布元"):
            for field, path in (("files", "modules/甲/甲.md"), ("files", "sfk.toml"), ("files", "sfk/../sfk.toml"), ("guides", "sfk.toml")):
                with self.subTest(where=where, field=field, path=path):
                    source, target = newer(self), installed(self)
                    for repo in (source, target):
                        for name, content in mine.items():
                            repo.write(name, content)
                    broken = target if where == "導入先" else source
                    manifest = manifest_of(broken)
                    # ハッシュは，今の中身に合わせておく（直されていない道具の物に見える）
                    manifest[field][path] = hashlib.sha256(mine[os.path.normpath(path)].encode("utf-8")).hexdigest()
                    broken.write(MANIFEST, json.dumps(manifest, ensure_ascii=False))
                    run = self.stopped_update(source, target)
                    self.assertIn("目録", run.json["reason"], run)

    @unittest.skipIf(not hasattr(os, "geteuid") or os.geteuid() == 0, "書き込みを止められない環境")
    def test_途中で書けなくなった時は_元に戻して止まる(self):
        target = installed(self, older(self, {"sfk/古い版/無くなる物.txt": "古い\n", "sfk/甲.txt": "古い\n"}))
        source = newer(self, {"sfk/甲.txt": "新しい\n", "sfk/書けない所/足される物.txt": "新しい\n"})
        # 新しい版がファイルを足すフォルダを，書けなくしておく（消す物と差し替える物は，書ける所に在る）
        locked = target.path("sfk/書けない所")
        locked.mkdir()
        os.chmod(str(locked), 0o555)
        self.addCleanup(os.chmod, str(locked), 0o755)
        run = self.stopped_update(source, target)
        self.assertIn("元に戻", run.json["reason"], run)
        self.assertEqual(target.read("sfk/甲.txt"), "古い\n")
        self.assertEqual(target.read("sfk/古い版/無くなる物.txt"), "古い\n")


class 直されたファイル(unittest.TestCase):
    """利用者が道具の中身を直していた時"""

    def setUp(self):
        self.target = installed(self, older(self, {"sfk/甲.txt": "古い\n", "sfk/乙.txt": "古い\n"}))
        self.source = newer(self, {"sfk/甲.txt": "新しい\n", "sfk/乙.txt": "新しい\n"})
        self.target.write("sfk/甲.txt", "利用者が直した\n")
        self.target.write("sfk/乙.txt", "利用者が直した\n")

    def update(self, *args):
        return self.source.run("update", self.target.root, "--json", *args)

    def assert_stopped(self, run, before):
        """何も変えずに，終了コード 2 で止まった"""
        self.assertEqual(run.code, 2, run)
        self.assertEqual(run.json["command"], "update", run)
        self.assertIs(run.json["ok"], False, run)
        self.assertEqual(self.target.hashes(), before, run)

    def test_何も変えずに終了コード_2_で止まり_一覧を出す(self):
        before = self.target.hashes()
        run = self.update()
        self.assert_stopped(run, before)
        self.assertEqual(run.json["modified"], ["sfk/乙.txt", "sfk/甲.txt"], run)
        self.assertEqual(run.json["undecided"], ["sfk/乙.txt", "sfk/甲.txt"], run)
        # 人向けには，一覧と，打ち直す時の引数を，標準エラーに出す
        run = self.source.run("update", self.target.root)
        self.assertEqual((run.code, run.stdout), (2, ""), run)
        for word in ("sfk/甲.txt", "sfk/乙.txt", "--keep", "--overwrite"):
            self.assertIn(word, run.stderr, run)
        self.assertEqual(self.target.hashes(), before, run)

    def test_指定の無い直されたファイルが残っていれば_止まる(self):
        before = self.target.hashes()
        run = self.update("--keep", "sfk/甲.txt")
        self.assert_stopped(run, before)
        self.assertEqual(run.json["modified"], ["sfk/乙.txt", "sfk/甲.txt"], run)
        self.assertEqual(run.json["undecided"], ["sfk/乙.txt"], run)

    def test_ファイルごとに_残す_上書きする_を指定すると進む(self):
        run = self.update("--keep", "sfk/甲.txt", "--overwrite", "sfk/乙.txt")
        self.assertEqual(run.code, 0, run)
        expected = dict(self.source.hashes())
        expected["sfk/甲.txt"] = self.target.hashes()["sfk/甲.txt"]
        self.assertEqual(self.target.hashes(), expected)
        self.assertEqual(self.target.read("sfk/甲.txt"), "利用者が直した\n")
        self.assertEqual(self.target.read("sfk/乙.txt"), "新しい\n")
        self.assertEqual(run.json["kept"], ["sfk/甲.txt"], run)
        self.assertIn("sfk/乙.txt", run.json["replaced"], run)
        self.assertNotIn("sfk/甲.txt", run.json["replaced"], run)

    def test_全てに対して_残す_を指定できる(self):
        run = self.update("--keep-all")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["kept"], ["sfk/乙.txt", "sfk/甲.txt"], run)
        for path in ("sfk/甲.txt", "sfk/乙.txt"):
            self.assertEqual(self.target.read(path), "利用者が直した\n")
        self.assertEqual(manifest_of(self.target), manifest_of(self.source))

    def test_全てに対して_上書きする_を指定できる(self):
        run = self.update("--overwrite-all")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["kept"], [], run)
        self.assertEqual(self.target.hashes(), self.source.hashes())

    def test_ファイルごとの指定は_全てに対する指定より先に効く(self):
        run = self.update("--overwrite-all", "--keep", "sfk/乙.txt")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["kept"], ["sfk/乙.txt"], run)
        self.assertEqual(self.target.read("sfk/甲.txt"), "新しい\n")
        self.assertEqual(self.target.read("sfk/乙.txt"), "利用者が直した\n")

    def test_残したファイルは_次の更新でも直されたファイルとして見つかる(self):
        self.assertEqual(self.update("--keep-all").code, 0)
        later = distribution_of(self, "100.0.0", {"sfk/甲.txt": "更に新しい\n", "sfk/乙.txt": "新しい\n"})
        before = self.target.hashes()
        run = later.run("update", self.target.root, "--json")
        self.assertEqual(run.code, 2, run)
        self.assertEqual(run.json["modified"], ["sfk/乙.txt", "sfk/甲.txt"], run)
        self.assertEqual(self.target.hashes(), before, run)

    def test_指定が食い違う時と_直されていない経路を指した時は_何も変えずに止まる(self):
        before = self.target.hashes()
        cases = [
            (["--keep", "sfk/甲.txt", "--overwrite", "sfk/甲.txt", "--keep", "sfk/乙.txt"], "sfk/甲.txt"),
            (["--keep-all", "--overwrite-all"], "--keep-all"),
            (["--keep-all", "--overwrite", "sfk/common.py"], "sfk/common.py"),
            (["--keep-all", "--keep", "sfk/無い物.txt"], "sfk/無い物.txt"),
        ]
        for args, word in cases:
            with self.subTest(args=args):
                run = self.update(*args)
                self.assert_stopped(run, before)
                self.assertIn(word, run.json["reason"], run)

    def test_消されたファイルも_直されたファイルとして扱う(self):
        self.target.path("sfk/甲.txt").unlink()
        before = self.target.hashes()
        run = self.update("--keep", "sfk/乙.txt")
        self.assert_stopped(run, before)
        self.assertEqual(run.json["undecided"], ["sfk/甲.txt"], run)
        # 残すと，無いまま．次の更新でも見つかる
        run = self.update("--keep-all")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["kept"], ["sfk/乙.txt", "sfk/甲.txt"], run)
        self.assertFalse(self.target.path("sfk/甲.txt").exists())
        later = distribution_of(self, "100.0.0", {"sfk/甲.txt": "新しい\n", "sfk/乙.txt": "新しい\n"})
        run = later.run("update", self.target.root, "--json", "--keep", "sfk/乙.txt")
        self.assertEqual(run.code, 2, run)
        self.assertEqual(run.json["undecided"], ["sfk/甲.txt"], run)
        # 上書きすると，新しい版の物が置かれる
        run = later.run("update", self.target.root, "--json", "--overwrite-all")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(self.target.hashes(), later.hashes())
        self.assertIn("sfk/甲.txt", run.json["added"], run)

    def test_新しい版で無くなるファイルを直していた時も_指定が要る(self):
        source = newer(self, {"sfk/乙.txt": "新しい\n"})  # 甲は，新しい版に無い
        before = self.target.hashes()
        run = source.run("update", self.target.root, "--json", "--overwrite", "sfk/乙.txt")
        self.assert_stopped(run, before)
        self.assertEqual(run.json["undecided"], ["sfk/甲.txt"], run)
        # 残すと，そのまま在る（目録からは外れる）
        run = source.run("update", self.target.root, "--json", "--overwrite", "sfk/乙.txt", "--keep", "sfk/甲.txt")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["kept"], ["sfk/甲.txt"], run)
        self.assertEqual(self.target.read("sfk/甲.txt"), "利用者が直した\n")
        self.assertNotIn("sfk/甲.txt", manifest_of(self.target)["files"])

    def test_新しい版で無くなるファイルを直していた時に_上書きすると消える(self):
        source = newer(self, {"sfk/乙.txt": "新しい\n"})
        run = source.run("update", self.target.root, "--json", "--overwrite-all")
        self.assertEqual(run.code, 0, run)
        self.assertIn("sfk/甲.txt", run.json["removed"], run)
        self.assertEqual(self.target.hashes(), source.hashes())

    def test_既に新しい版と同じ中身のファイルは_直されたファイルに数えない(self):
        self.target.write("sfk/甲.txt", "新しい\n")
        run = self.update("--keep", "sfk/乙.txt")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["kept"], ["sfk/乙.txt"], run)
        self.assertNotIn("sfk/甲.txt", run.json["replaced"], run)


if __name__ == "__main__":
    unittest.main()
