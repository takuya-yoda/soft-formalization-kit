"""道具の版と書式の版：v1.1.1（v1.1.0 の誤りと宿題を直した版）

道具の版は 1.1.1 で，書式の版は 1 のままである．前の版（v1.0.0，v1.1.0）の道具を導入したリポジトリは，
今の版の配布元の `update` で更新でき，モジュールと設定は変わらない．
見るのは CLI の外側（終了コード，標準出力，JSON，置かれたファイル）だけである

束の履歴から取り出した前の版の道具そのものからの更新は，ここでは試さない（配る物の中に，
古い版の道具を持たない為）．ここの「前の版の道具」は，今の道具の版の行だけを書き換えた物である
"""
import json
import unittest

from sample import module
from support import Repo, build_manifest, distribution, set_version
from verifying import passed

VERSION = "1.1.1"
V1_0_0 = "1.0.0"
V1_1_0 = "1.1.0"
FORMAT = 1


def previous(case, version):
    """前の版 `version` に見立てた配布元"""
    source = distribution(case)
    set_version(source, version)
    build_manifest(source)
    return source


class 版(unittest.TestCase):
    def test_道具の版は_1_1_1(self):
        run = Repo(self).run("--version")
        self.assertEqual((run.code, run.stdout), (0, VERSION + "\n"), run)

    def test_書式の版は_1_のまま(self):
        source = distribution(self)
        manifest = json.loads(source.read("sfk/manifest.json"))
        self.assertEqual((manifest["version"], manifest["format"]), (VERSION, FORMAT))
        # 設定に書式の版を書いたリポジトリ（v1.0 の時に書いた物）も，そのまま読まれる
        repo = Repo(self)
        repo.write("sfk.toml", "format = {}\n".format(FORMAT))
        shown = repo.run("config", "--json")
        self.assertEqual((shown.code, shown.json["config"]["format"]), (0, FORMAT), shown)


class v1_0_からの更新(unittest.TestCase):
    def test_v1_0_の版の導入先は_今の版に更新でき_モジュールと設定は変わらない(self):
        target = Repo(self, tool=False)
        self.assertEqual(previous(self, V1_0_0).run("install", target.root).code, 0)
        module(target, "甲", derivation="- 段 1", author="- 甲野, 手計算, 2026-12-18")
        target.write("sfk.toml", 'title = "私の依存図"\n')
        before = (target.hashes("modules"), target.hashes()["sfk.toml"])
        checked = target.run("check", "--json").json
        run = distribution(self).run("update", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((run.json["from"], run.json["to"]), (V1_0_0, VERSION), run)
        version = target.run("--version")
        self.assertEqual((version.code, version.stdout), (0, VERSION + "\n"), version)
        self.assertEqual((target.hashes("modules"), target.hashes()["sfk.toml"]), before)
        # 検査の結果（件数，確度，検査の結果の符号）は，更新の前後で同じ
        after = target.run("check", "--json").json
        for field in ("counts", "results", "edges"):
            self.assertEqual(after[field], checked[field], field)
        self.assertEqual(
            [(m["name"], m["confidence"]) for m in after["modules"]],
            [(m["name"], m["confidence"]) for m in checked["modules"]],
        )

    def test_更新した導入先で_自動検証を記録できる(self):
        target = Repo(self, tool=False)
        self.assertEqual(previous(self, V1_0_0).run("install", target.root).code, 0)
        module(target, "甲", derivation="- 段 1")
        self.assertEqual(distribution(self).run("update", target.root).code, 0)
        run = passed(self, target, "甲")
        self.assertIs(run.json["passed"], True, run)
        self.assertTrue(target.path(run.json["report"]).is_file(), run)

    def test_同じ版の導入先には_何も変えずに止まる(self):
        source = distribution(self)
        target = Repo(self, tool=False)
        self.assertEqual(source.run("install", target.root).code, 0)
        before = target.hashes()
        run = source.run("update", target.root, "--json")
        self.assertEqual(run.code, 2, run)
        self.assertEqual((run.json["installed"], run.json["available"]), (VERSION, VERSION), run)
        self.assertEqual(target.hashes(), before)


class v1_1_0_からの更新(unittest.TestCase):
    def test_v1_1_0_の版の導入先は_今の版に更新でき_モジュールと設定は変わらない(self):
        target = Repo(self, tool=False)
        self.assertEqual(previous(self, V1_1_0).run("install", target.root).code, 0)
        # v1.1.0 の利用者の物：人が書いた検証の行，自動検証の行と検証レポート，設定
        module(target, "甲", derivation="- 段 1", author="- 甲野, 手計算, 2026-12-18")
        module(target, "乙", premises="- `甲`", derivation="- 段 1")
        recorded = passed(self, target, "乙")
        target.write("sfk.toml", 'title = "私の依存図"\n')
        before = (target.hashes("modules"), target.hashes()["sfk.toml"])
        self.assertIn(recorded.json["report"], before[0])
        checked = target.run("check", "--json").json
        run = distribution(self).run("update", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((run.json["from"], run.json["to"]), (V1_1_0, VERSION), run)
        version = target.run("--version")
        self.assertEqual((version.code, version.stdout), (0, VERSION + "\n"), version)
        self.assertEqual(json.loads(target.read("sfk/manifest.json"))["version"], VERSION)
        self.assertEqual((target.hashes("modules"), target.hashes()["sfk.toml"]), before)
        # 検査の結果（件数，確度，検査の結果の符号）は，更新の前後で同じ
        after = target.run("check", "--json").json
        for field in ("counts", "results", "edges"):
            self.assertEqual(after[field], checked[field], field)
        self.assertEqual(
            [(m["name"], m["confidence"]) for m in after["modules"]],
            [(m["name"], m["confidence"]) for m in checked["modules"]],
        )


if __name__ == "__main__":
    unittest.main()
