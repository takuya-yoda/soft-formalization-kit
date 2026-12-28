"""`verification/` がリンクの時：`record` は，リンクの先に書かず，リンクの先の物を消さずに，止まる

守る範囲：3（自動検証が書く範囲．モジュールのフォルダの下の `verification/` の他に，書かず，消さない事）

記録の部品が書く・消すのは，モジュールのフォルダの下の物だけである．モジュールのフォルダの `verification` が
リンクに替えられていると，その先は，モジュールのフォルダの下ではない（リポジトリの外の事も在る）．
一時のリポジトリで，`verification` をリンクに替えてから `record` を打ち，終了コードと，リンクの先とモジュールの
根の下の全ての物が，打つ前と同じである事を見る．通しの形の補助は `verifying.py` に在る
"""
import os
import shutil
import unittest

from sample import module
from support import Repo
from test_record_undo import tree
from verifying import DATE, passed, prepare, record, section, write_report

# 打ち直しの前の記録の日付．既定の日付（`verifying.py` の `DATE`）より前
BEFORE = "2026-12-01"

LINK = "modules/甲/verification"


def link(case, repo, to):
    """モジュール「甲」の `verification` を，`to`（根からの相対）へのリンクにする"""
    try:
        os.symlink(str(repo.path(to)), str(repo.path(LINK)), target_is_directory=True)
    except (OSError, NotImplementedError):
        case.skipTest("シンボリックリンクを作れない")


@unittest.skipUnless(hasattr(os, "symlink"), "シンボリックリンクを作れない")
class リンクの_verification(unittest.TestCase):
    def assert_untouched(self, repo, before, run):
        """`record` が，終了コード 2 で止まり，リポジトリの中の，出力先の他の全ての物が，打つ前と同じ"""
        self.assertEqual(run.code, 2, run)
        self.assertNotIn("passed", run.json, run)
        self.assertEqual({under: tree(repo, under) for under in before}, before)

    def test_初めての記録で_リンクの先に_検証レポートを書かない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        repo.write("elsewhere/keep.txt", "利用者の物\n")
        link(self, repo, "elsewhere")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair)
        before = {under: tree(repo, under) for under in ("modules", "elsewhere")}
        run = record(repo, "甲")
        self.assert_untouched(repo, before, run)
        self.assertEqual(repo.files("elsewhere"), ["elsewhere/keep.txt"])
        self.assertEqual(section(repo, "甲", "著者検証"), "未検証")
        # 検証レポートは，作業の置き場に残る
        self.assertIn(pair["report"], repo.files())

    def test_打ち直しで_リンクの先の_古い検証レポートと_同じ名前のフォルダを消さない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", date=BEFORE)
        # 利用者が，`verification/` を，モジュールの根の外へ移して，リンクに替えた
        shutil.move(str(repo.path(LINK)), str(repo.path("elsewhere")))
        repo.write("elsewhere/{}_derivation/keep.txt".format(BEFORE), "利用者の物\n")
        link(self, repo, "elsewhere")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair, date=DATE)
        before = {under: tree(repo, under) for under in ("modules", "elsewhere")}
        run = record(repo, "甲")
        self.assert_untouched(repo, before, run)
        self.assertEqual(
            repo.files("elsewhere"),
            ["elsewhere/{}_derivation.md".format(BEFORE), "elsewhere/{}_derivation/keep.txt".format(BEFORE)],
        )

    def test_同じ日の打ち直しでも_リンクの先の物を置き直さない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", checked="- 1 度目に確かめた事")
        shutil.move(str(repo.path(LINK)), str(repo.path("elsewhere")))
        link(self, repo, "elsewhere")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair, checked="- 2 度目に確かめた事")
        before = {under: tree(repo, under) for under in ("modules", "elsewhere")}
        self.assert_untouched(repo, before, record(repo, "甲"))

    def test_モジュールの根の中を指すリンクでも_止まる(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        repo.write("modules/甲/保管/keep.txt", "利用者の物\n")
        link(self, repo, "modules/甲/保管")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair)
        before = {"modules": tree(repo, "modules")}
        self.assert_untouched(repo, before, record(repo, "甲"))

    def test_先の無いリンクでも_止まる(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        link(self, repo, "無い所")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair)
        before = {"modules": tree(repo, "modules")}
        self.assert_untouched(repo, before, record(repo, "甲"))
        self.assertFalse(repo.path("無い所").exists())

    def test_リンクを普通のフォルダに直すと_記録できる(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        repo.write("elsewhere/keep.txt", "利用者の物\n")
        link(self, repo, "elsewhere")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair)
        self.assertEqual(record(repo, "甲").code, 2)
        repo.path(LINK).unlink()
        run = record(repo, "甲")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(repo.files("modules/甲/verification"), [run.json["report"]])
        self.assertEqual(repo.files("elsewhere"), ["elsewhere/keep.txt"])


if __name__ == "__main__":
    unittest.main()
