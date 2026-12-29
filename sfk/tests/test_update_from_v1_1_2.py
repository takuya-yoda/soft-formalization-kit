"""v1.1.2 からの更新：マニュアルを持たない v1.1.2 の導入先を，今の版の配布元の `update` で更新する

守る範囲：5（導入・更新・削除が，利用者の物を変えない事）と，1（保つ接点．文書の経路 `sfk/MANUAL.md` が，更新で置かれる事）

v1.1.2 は，マニュアル（`sfk/MANUAL.md`）を持たない．今の版への更新で増える文書は，マニュアルの 1 枚である

ここの「v1.1.2 の導入先」は，見立てである：今の道具の写しから，マニュアルを除き，版を 1.1.2 に書き換えた配布元を
一時フォルダに組んで，そこから導入した物．v1.1.2 の道具そのものは，配る物の中に持たない．
見るのは CLI の外側（配布元の `update` の終了コード，標準出力，JSON，導入先に在るファイルとフォルダ）だけである
"""
import json
import unittest

from sample import module
from support import VERSION, Repo, build_manifest, distribution, set_version
from test_documents import MANUAL, SKILL
from test_install import MANIFEST, folders, modules_and_settings

OLD = "1.1.2"


def v1_1_2(case):
    """v1.1.2 に見立てた導入先（版 1.1.2 の目録を持ち，マニュアルが無い）を，一時フォルダに組んで返す

    導入先には，利用者の物（モジュール，添付，設定，文献の一覧）も置く
    """
    old = distribution(case)
    set_version(old, OLD)
    old.path(MANUAL).unlink()
    build_manifest(old)
    target = Repo(case, tool=False)
    run = old.run("install", target.root)
    case.assertEqual(run.code, 0, run)
    module(target, "甲", derivation="- 段 1", author="- 甲野, 手計算, 2026-12-18", attachments="- [図](図.png)")
    target.write("modules/甲/図.png", b"\x89PNG")
    target.write("sfk.toml", 'title = "私の依存図"\nbib = "refs.bib"\n')
    target.write("refs.bib", "@book{landau1976,\n  title = {Mechanics},\n}\n")
    return target


class v1_1_2_からの更新(unittest.TestCase):
    def setUp(self):
        self.source = distribution(self)
        self.target = v1_1_2(self)

    def update(self, *args):
        return self.source.run("update", self.target.root, *args)

    def test_更新が通り_マニュアルが置かれ_モジュールと設定と文献の一覧は変わらない(self):
        # 更新の前は，版 1.1.2 の目録を持ち，マニュアルが無い
        manifest = json.loads(self.target.read(MANIFEST))
        self.assertEqual(manifest["version"], OLD)
        self.assertNotIn(MANUAL, manifest["files"])
        self.assertNotIn(MANUAL, self.target.files("sfk"))
        before = modules_and_settings(self.target)
        self.assertEqual(sorted(before), ["modules/甲/図.png", "modules/甲/甲.md", "refs.bib", "sfk.toml"])
        run = self.update("--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((run.json["from"], run.json["to"]), (OLD, VERSION), run)
        # 見立てた導入先に無かった物は，マニュアルだけである．それが置かれ，残した物は無い
        self.assertEqual(run.json["added"], [MANUAL], run)
        self.assertEqual(run.json["kept"], [], run)
        self.assertEqual(self.target.read(MANUAL), self.source.read(MANUAL))
        self.assertIn(MANUAL, json.loads(self.target.read(MANIFEST))["files"])
        # モジュールと設定と文献の一覧は変わらない．他は，配布元と同じになる
        self.assertEqual(modules_and_settings(self.target), before)
        after = self.target.hashes()
        self.assertEqual({path: h for path, h in after.items() if path not in before}, self.source.hashes())
        # 更新した導入先の道具が動き，今の版を言う
        version = self.target.run("--version")
        self.assertEqual((version.code, version.stdout), (0, VERSION + "\n"), version)
        checked = self.target.run("check", "--json")
        self.assertEqual((checked.code, checked.json["counts"]["errors"]), (0, 0), checked)
        self.assertEqual(modules_and_settings(self.target), before)

    def test_スキルの本文を直していた時は_何も変えずに止まり_残すか上書きするかを尋ねる(self):
        self.target.write(SKILL, self.target.read(SKILL) + "\n利用者が足した行\n")
        before, folders_before = self.target.hashes(), folders(self.target)
        run = self.update("--json")
        self.assertEqual(run.code, 2, run)
        self.assertEqual((run.json["command"], run.json["ok"]), ("update", False), run)
        self.assertEqual((run.json["modified"], run.json["undecided"]), ([SKILL], [SKILL]), run)
        # 人向けには，直されたファイルと，打ち直す時の引数を，標準エラーに出す
        run = self.update()
        self.assertEqual((run.code, run.stdout), (2, ""), run)
        for word in (SKILL, "--keep", "--overwrite"):
            self.assertIn(word, run.stderr, run)
        # 何も変わっていない．マニュアルも，置かれていない
        self.assertEqual(self.target.hashes(), before)
        self.assertEqual(folders(self.target), folders_before)
        self.assertNotIn(MANUAL, before)


if __name__ == "__main__":
    unittest.main()
