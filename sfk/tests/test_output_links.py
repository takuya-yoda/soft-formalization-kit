"""作業の置き場の途中のフォルダが，一覧に載った後でリンクに替わった時：道具は，リンクの先の物を消さない

守る範囲：3（自動検証が書く範囲．リンクの先の物を消さない事）と，5（削除が，利用者の物を変えない事）

`record` を 1 度打つと，検証する人工知能が作業の置き場に書いた物（例：`sub/data.csv`）が，前回書いた物の一覧に載る．
その後で，途中のフォルダ（`sub`）が，作業の置き場の外のフォルダへのリンクに替わっても，作業の置き場を消す
合格の `record` と，作り直す `verify` の打ち直しと，出力を消す `uninstall` は，リンクの先の，同じ名前の
ファイルを消さない．`record` と `verify` は，リンクを通る経路を，道具の物として覚え続けない（一覧から外す）
"""
import json
import os
import shutil
import unittest

from sample import module
from support import Repo, distribution
from verifying import prepare, record, write_report

LIST = "sfk/out/sfk-written.json"


@unittest.skipUnless(hasattr(os, "symlink"), "シンボリックリンクを作れない")
class 途中のフォルダがリンクに替わった作業の置き場(unittest.TestCase):
    def setUp(self):
        self.scene(Repo(self))

    def scene(self, repo):
        self.repo = repo
        module(repo, "甲", derivation="- 段 1")
        repo.write("outside/data.csv", "外の表\n")
        self.pair = pair = prepare(self, repo, "甲", "--method", "numerical")
        self.inner = pair["workspace"] + "/sub/data.csv"
        repo.write(self.inner, "作業の置き場の物\n")
        # 1 度目は不合格．作業の置き場の物は，一覧に載る
        write_report(repo, pair, failed="- 数値が合わない")
        self.assertEqual(record(repo, "甲", "numerical").code, 1)
        self.assertTrue(any(path.endswith("/sub/data.csv") for path in self.listed()))
        shutil.rmtree(str(repo.path(pair["workspace"] + "/sub")))
        try:
            os.symlink(str(repo.path("outside")), str(repo.path(pair["workspace"] + "/sub")))
        except (OSError, NotImplementedError):
            self.skipTest("シンボリックリンクを作れない")

    def listed(self):
        return json.loads(self.repo.read(LIST))["written"]

    def outside_kept(self):
        self.assertEqual(self.repo.files("outside"), ["outside/data.csv"])
        self.assertEqual(self.repo.read("outside/data.csv"), "外の表\n")

    def test_合格の_record_は_リンクの先の物を消さない(self):
        write_report(self.repo, self.pair)
        run = record(self.repo, "甲", "numerical")
        self.assertEqual(run.code, 0, run)
        self.outside_kept()
        self.assertFalse(any(path.endswith("/sub/data.csv") for path in self.listed()))

    def test_verify_の打ち直しは_リンクの先の物を消さない(self):
        run = self.repo.run("verify", "甲", "--method", "numerical", "--json")
        self.assertEqual(run.code, 0, run)
        self.outside_kept()
        self.assertFalse(any(path.endswith("/sub/data.csv") for path in self.listed()))

    def test_uninstall_は_リンクの先の物を消さない(self):
        self.scene(distribution(self))  # 目録の在る所（導入された道具）で，同じ場面を作り直す
        shown = self.repo.run("uninstall", "--json")
        self.assertEqual(shown.code, 0, shown)
        self.assertFalse(any(path.endswith("/sub/data.csv") for path in shown.json["files"]), shown)
        run = self.repo.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.outside_kept()


@unittest.skipUnless(hasattr(os, "symlink"), "シンボリックリンクを作れない")
class ファイルがリンクに替わった作業の置き場(unittest.TestCase):
    def test_verify_の打ち直しは_リンクだけを消し_先の物を残す(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        repo.write("outside/data.csv", "外の表\n")
        pair = prepare(self, repo, "甲", "--method", "numerical")
        inner = pair["workspace"] + "/data.csv"
        repo.write(inner, "作業の置き場の物\n")
        write_report(repo, pair, failed="- 数値が合わない")
        self.assertEqual(record(repo, "甲", "numerical").code, 1)
        repo.path(inner).unlink()
        try:
            os.symlink(str(repo.path("outside/data.csv")), str(repo.path(inner)))
        except (OSError, NotImplementedError):
            self.skipTest("シンボリックリンクを作れない")
        run = repo.run("verify", "甲", "--method", "numerical", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(repo.read("outside/data.csv"), "外の表\n")
        self.assertFalse(os.path.lexists(str(repo.path(inner))))


if __name__ == "__main__":
    unittest.main()
