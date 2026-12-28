"""記録の途中で書けなくなった時：`record` は，途中まで書いた物を取り除き，モジュールのフォルダを，打つ前の状態に戻す

守る範囲：3（自動検証が書く範囲．途中で書けなくなった時に，モジュールのフォルダを，打つ前の状態に戻す事）

一時のリポジトリで，`verify` → 検証レポートを手で書く → `record` の通しを打ち，途中で書けなくなる場面を，
ファイルとフォルダの権限で作る．見るのは，終了コードと，モジュールの根の下の全ての物（ファイルの中身，フォルダ，
リンク）が，打つ前と同じである事だけである．通しの形の補助は `verifying.py` に在る

- 正本に書けない（正本が書き込み禁止）
- 検証レポートと共に残す物を写せない（作業の置き場のスクリプトが読めない）
- 記録は済んだが，古い物を消せない（古い，同じ名前のフォルダの中が書き込み禁止）
"""
import os
import unittest

from sample import module
from support import Repo
from verifying import DATE, WHO, passed, prepare, record, section, stamp, write_report

# 打ち直しの前の記録の日付．既定の日付（`verifying.py` の `DATE`）より前
BEFORE = "2026-12-01"

NEEDS_LOCK = unittest.skipIf(
    os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() == 0, "書けないファイルを作れない"
)


def tree(repo, under="modules"):
    """`under` の下の全ての物：経路（根からの相対）→ 種類と中身．フォルダとリンクも並べる．打つ前後で比べる"""
    found = {}
    for folder, dirs, names in os.walk(str(repo.path(under))):
        for name in dirs + names:
            path = os.path.join(folder, name)
            key = os.path.relpath(path, str(repo.root)).replace(os.sep, "/")
            if os.path.islink(path):
                found[key] = ("link", os.readlink(path))
            elif os.path.isdir(path):
                found[key] = ("folder", None)
            else:
                with open(path, "rb") as file:
                    found[key] = ("file", file.read())
    return found


def locked(case, path, mode):
    """`path` の権限を `mode` に替える．テストの終わりに，消せる権限に戻す"""
    usual = 0o755 if os.path.isdir(str(path)) else 0o644
    os.chmod(str(path), mode)
    case.addCleanup(lambda: os.path.lexists(str(path)) and os.chmod(str(path), usual))
    return usual


def rows(repo, name="甲"):
    """正本の著者検証の節の，箇条書きの行の一覧"""
    return [line for line in section(repo, name, "著者検証").splitlines() if line.startswith("- ")]


def numerical(case, repo, files, **parts):
    """モジュール「甲」に，`numerical` の `verify` を打ち，作業の置き場に `files` を書き，合格の検証レポートを書く．
    `record` は打たない．用意された組を返す"""
    pair = prepare(case, repo, "甲", "--method", "numerical")
    for path, content in files.items():
        repo.write("{}/{}".format(pair["workspace"], path), content)
    write_report(repo, pair, **parts)
    return pair


@NEEDS_LOCK
class 正本に書けない時(unittest.TestCase):
    def rerun(self, date, **parts):
        """1 度記録した後，正本を書き込み禁止にして，日付 `date` で打ち直す．`(repo, 打つ前の物, record の結果)` を返す"""
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", date=BEFORE, checked="- 1 度目に確かめた事")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair, date=date, checked="- 2 度目に確かめた事", **parts)
        self.usual = locked(self, repo.path("modules/甲/甲.md"), 0o444)
        before = tree(repo)
        return repo, before, record(repo, "甲")

    def test_打ち直しで_終了コード_2_で止まり_前の行と古い検証レポートが_そのまま残る(self):
        repo, before, run = self.rerun(DATE)
        self.assertEqual(run.code, 2, run)
        self.assertNotIn("passed", run.json, run)
        self.assertEqual(tree(repo), before)
        # 前の行は，在る検証レポートを指したままである
        self.assertIn("modules/甲/verification/{}_derivation.md".format(BEFORE), before)
        self.assertEqual(len(rows(repo)), 1)
        self.assertIn("verification/{}_derivation.md".format(BEFORE), rows(repo)[0])

    def test_同じ日の打ち直しでも_古い検証レポートが_古い中身のまま残る(self):
        repo, before, run = self.rerun(BEFORE)
        self.assertEqual(run.code, 2, run)
        self.assertEqual(tree(repo), before)
        self.assertIn("1 度目に確かめた事", repo.read("modules/甲/verification/{}_derivation.md".format(BEFORE)))

    def test_書ける様に直して打ち直すと_番号の無い名前で置かれ_行は_1_つのまま(self):
        repo, _before, run = self.rerun(DATE)
        self.assertEqual(run.code, 2, run)
        os.chmod(str(repo.path("modules/甲/甲.md")), self.usual)
        # 検証レポートは，作業の置き場に残っているので，`record` だけを打ち直せる
        run = record(repo, "甲")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["report"], "modules/甲/verification/{}_derivation.md".format(DATE), run)
        self.assertEqual(repo.files("modules/甲/verification"), [run.json["report"]])
        self.assertEqual(rows(repo), [run.json["row"]])

    def test_初めての記録では_verification_のフォルダも残らない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair)
        locked(self, repo.path("modules/甲/甲.md"), 0o444)
        before = tree(repo)
        run = record(repo, "甲")
        self.assertEqual(run.code, 2, run)
        self.assertEqual(tree(repo), before)
        self.assertFalse(repo.path("modules/甲/verification").exists())
        # 検証レポートは，作業の置き場に残る
        self.assertIn(pair["report"], repo.files())

    def test_止まった理由が_打つ前の状態に戻した事を言う(self):
        repo, _before, run = self.rerun(DATE)
        self.assertEqual(run.code, 2, run)
        self.assertIn("打つ前の状態", run.json["reason"], run)


@NEEDS_LOCK
class 共に残す物を写せない時(unittest.TestCase):
    def test_同じ日の打ち直しで_古いフォルダと古い検証レポートが_そのまま残る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = numerical(self, repo, {"old.py": "print(1)\n", "結果/out.csv": "1\n"}, checked="- 1 度目に確かめた事")
        self.assertEqual(record(repo, "甲", "numerical").code, 0)
        pair = numerical(self, repo, {"a.py": "print(2)\n", "z.py": "print(3)\n"}, checked="- 2 度目に確かめた事")
        # 2 つ目のスクリプトを読めなくする（1 つ目を写した後で，止まる）
        locked(self, repo.path(pair["workspace"] + "/z.py"), 0)
        before = tree(repo)
        run = record(repo, "甲", "numerical")
        self.assertEqual(run.code, 2, run)
        self.assertEqual(tree(repo), before)
        folder = "modules/甲/verification/{}_numerical".format(DATE)
        self.assertEqual(repo.files("modules/甲/verification"), [folder + ".md", folder + "/old.py", folder + "/結果/out.csv"])
        # 作業の置き場の物は，残っている
        self.assertTrue(repo.path(pair["workspace"] + "/a.py").is_file())

    def test_初めての記録では_書きかけのフォルダが残らない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = numerical(self, repo, {"a.py": "print(2)\n", "z.py": "print(3)\n"})
        locked(self, repo.path(pair["workspace"] + "/z.py"), 0)
        before = tree(repo)
        run = record(repo, "甲", "numerical")
        self.assertEqual(run.code, 2, run)
        self.assertEqual(tree(repo), before)
        self.assertEqual(section(repo, "甲", "著者検証"), "未検証")


@NEEDS_LOCK
class 古い物を消せない時(unittest.TestCase):
    """記録は済んでいるので，終了コードは 0．消せなかった物は，どこに残ったかを言う"""

    def setUp(self):
        self.repo = repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", date=BEFORE)
        # 古い，同じ名前のフォルダの中に，消せない物を置く
        self.old = "modules/甲/verification/{}_derivation".format(BEFORE)
        repo.write(self.old + "/守られた物/out.csv", "1\n")
        locked(self, repo.path(self.old + "/守られた物"), 0o555)
        self.pair = prepare(self, repo, "甲")
        write_report(repo, self.pair, date=DATE)

    def unlock(self):
        """消せなかった物の権限を戻す（テストの後に，一時フォルダを消せる様に）"""
        for folder, dirs, _names in os.walk(str(self.repo.path("modules"))):
            for name in dirs:
                os.chmod(os.path.join(folder, name), 0o755)

    def test_記録は済み_終了コードは_0_で_行は新しい検証レポートを指す(self):
        try:
            run = record(self.repo, "甲")
        finally:
            self.unlock()
        self.assertEqual((run.code, run.json["passed"]), (0, True), run)
        self.assertEqual(run.json["report"], "modules/甲/verification/{}_derivation.md".format(DATE), run)
        self.assertEqual(rows(self.repo), [run.json["row"]])
        self.assertIn(run.json["report"], self.repo.files("modules"))
        # 消せた古い検証レポートだけが，消した経路に出る．消せなかったフォルダは，出ない
        self.assertEqual(run.json["removed"], [self.old + ".md"], run)
        # 消せなかった物は，中身ごと残っている
        kept = [path for path in self.repo.files("modules") if path.endswith("守られた物/out.csv")]
        self.assertEqual(len(kept), 1, self.repo.files("modules"))

    def test_人向けの出力が_合格と_残った物の経路を言う(self):
        try:
            run = self.repo.run("record", "甲", "--method", "derivation")
        finally:
            self.unlock()
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        self.assertIn("合格", run.stdout, run)
        kept = [path for path in self.repo.files("modules") if path.endswith("守られた物/out.csv")]
        self.assertEqual(len(kept), 1, self.repo.files("modules"))
        # 残った物を持つフォルダ（`verification/` の直下の物）の経路が，出力に在る
        self.assertIn("/".join(kept[0].split("/")[:4]), run.stdout, run)


class 書けなくならない時(unittest.TestCase):
    def test_打ち直しの後に_道具が途中で使った物は残らない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", date=BEFORE)
        repo.write("modules/甲/verification/{}_derivation/run.py".format(BEFORE), "print(1)\n")
        run = passed(self, repo, "甲", date=DATE)
        mark = stamp(self, repo, "甲")
        self.assertEqual(sorted(tree(repo, "modules/甲/verification")), [run.json["report"]])
        self.assertEqual(rows(repo), ["- {}, 手計算（レポート `verification/{}_derivation.md`）, {}, {}".format(WHO, DATE, DATE, mark)])


if __name__ == "__main__":
    unittest.main()
