"""作業の置き場の物が，一覧に載った後でリンクに替わった時：`record` は，リンクの先の物を，モジュールのフォルダに写さない

守る範囲：3（自動検証が書く範囲．リンクの先の物を，モジュールのフォルダに写さない事）

`numerical` の合格では，検証する人工知能が作業の置き場に書いた物を，検証レポートと同じ名前のフォルダに移す．
移すのは，出力の部品が一覧に載せた物のうち，今も，リンクを 1 つも通らずに作業の置き場の中に在る，普通のファイル
だけである．1 度 `record` を打って（不合格），一覧に載った物を，リンクに替えてから，合格の `record` を打って見る
"""
import os
import shutil
import unittest

from sample import module
from support import Repo
from verifying import DATE, prepare, record, write_report

FOLDER = "modules/甲/verification/{}_numerical".format(DATE)


@unittest.skipUnless(hasattr(os, "symlink"), "シンボリックリンクを作れない")
class 一覧に載った後でリンクに替わった物(unittest.TestCase):
    def setUp(self):
        self.repo = repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        repo.write("outside/secret.txt", "作業の置き場の外の物\n")
        repo.write("outside/data.csv", "外の表\n")
        self.pair = pair = prepare(self, repo, "甲", "--method", "numerical")
        for path in ("check.py", "plain.py", "sub/data.csv"):
            repo.write("{}/{}".format(pair["workspace"], path), "作業の置き場の物\n")
        # 1 度目は不合格．作業の置き場の物は，一覧に載る
        write_report(repo, pair, failed="- 数値が合わない")
        self.assertEqual(record(repo, "甲", "numerical").code, 1)
        write_report(repo, pair)

    def link(self, at, to):
        try:
            os.symlink(str(self.repo.path(to)), str(self.repo.path(at)))
        except (OSError, NotImplementedError):
            self.skipTest("シンボリックリンクを作れない")

    def test_ファイルがリンクに替わった時は_その物を移さない(self):
        repo, work = self.repo, self.pair["workspace"]
        repo.path(work + "/check.py").unlink()
        self.link(work + "/check.py", "outside/secret.txt")
        run = record(repo, "甲", "numerical")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["moved"], [FOLDER + "/plain.py", FOLDER + "/sub/data.csv"], run)
        self.assertEqual(repo.files(FOLDER), run.json["moved"])
        self.assertEqual(repo.read("outside/secret.txt"), "作業の置き場の外の物\n")

    def test_途中のフォルダがリンクに替わった時は_その中の物を移さない(self):
        repo, work = self.repo, self.pair["workspace"]
        shutil.rmtree(str(repo.path(work + "/sub")))
        self.link(work + "/sub", "outside")
        run = record(repo, "甲", "numerical")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["moved"], [FOLDER + "/check.py", FOLDER + "/plain.py"], run)
        self.assertEqual(repo.files(FOLDER), run.json["moved"])
        self.assertEqual(repo.read("outside/secret.txt"), "作業の置き場の外の物\n")


if __name__ == "__main__":
    unittest.main()
