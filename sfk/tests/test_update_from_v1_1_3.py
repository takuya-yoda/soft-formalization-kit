"""v1.1.3 からの更新：文献の PDF を知らない v1.1.3 の導入先を，今の版の配布元の `update` で更新する

守る範囲：5（導入・更新・削除が，利用者の物を変えない事）

v1.1.3 は，設定の `refs` と，文献の PDF を知らない．今の版への更新は，利用者の物（モジュール，`sfk.toml`，`refs.bib`，
`refs/`）を変えない．`sfk.toml` を直さなくても，更新した道具は，既定の `refs/` の文献の PDF を引く

ここの「v1.1.3 の導入先」は，見立てである：今の道具の写しの版を 1.1.3 に書き換えた配布元を，一時フォルダに組んで，
そこから導入した物．v1.1.3 の道具そのものは，配る物の中に持たない．文献の PDF も，見立ての物である
（道具は，中身を読まない）．
見るのは CLI の外側（配布元の `update` の終了コード，JSON，導入先に在るファイル）だけである
"""
import json
import unittest

from sample import module
from support import VERSION, Repo, build_manifest, distribution, set_version
from test_install import MANIFEST, modules_and_settings

OLD = "1.1.3"


def v1_1_3(case):
    """v1.1.3 に見立てた導入先（版 1.1.3 の目録を持つ）を，一時フォルダに組んで返す

    導入先には，利用者の物を置く：モジュール（文献のファイルの key と，`refs/` の PDF だけの名前を引く），添付，
    `refs` の行が無い設定，文献のファイル，`refs/`（PDF と，利用者の覚え書き）
    """
    old = distribution(case)
    set_version(old, OLD)
    build_manifest(old)
    target = Repo(case, tool=False)
    run = old.run("install", target.root)
    case.assertEqual(run.code, 0, run)
    module(
        target, "甲", derivation="- 段 1", author="- 甲野, 手計算, 2026-12-18", attachments="- [図](図.png)",
        references="- landau1976\n- 講義ノート",
    )
    target.write("modules/甲/図.png", b"\x89PNG")
    target.write("sfk.toml", 'title = "私の依存図"\nbib = "refs.bib"\n')
    target.write("refs.bib", "@book{landau1976,\n  title = {Mechanics},\n  doi = {10.0000/x},\n}\n")
    target.write("refs/landau1976.pdf", b"%PDF-1.4 \x00\xff")
    target.write("refs/講義ノート.pdf", b"%PDF-1.7 \x00\xfe")
    target.write("refs/覚え書き.txt", "利用者の物\n")
    return target


def own(repo):
    """利用者の物（モジュールの根の下，`sfk.toml`，`refs.bib`，`refs/` の下）の，経路 → ハッシュ"""
    return dict(modules_and_settings(repo), **repo.hashes("refs"))


class v1_1_3_からの更新(unittest.TestCase):
    def test_更新が通り_モジュールと設定と文献のファイルと_refs_は変わらない(self):
        source = distribution(self)
        target = v1_1_3(self)
        self.assertEqual(json.loads(target.read(MANIFEST))["version"], OLD)
        before = own(target)
        self.assertEqual(
            sorted(before),
            [
                "modules/甲/図.png", "modules/甲/甲.md", "refs.bib",
                "refs/landau1976.pdf", "refs/覚え書き.txt", "refs/講義ノート.pdf", "sfk.toml",
            ],
        )
        run = source.run("update", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((run.json["from"], run.json["to"]), (OLD, VERSION), run)
        self.assertEqual((run.json["added"], run.json["removed"], run.json["kept"]), ([], [], []), run)
        # 利用者の物は変わらない．他は，配布元と同じになる
        self.assertEqual(own(target), before)
        after = target.hashes()
        self.assertEqual({path: h for path, h in after.items() if path not in before}, source.hashes())
        # 更新した導入先の道具は，設定を直さなくても，`refs/` の文献の PDF を引く（PDF だけの名前が，誤りにならない）
        checked = target.run("check", "--json")
        self.assertEqual((checked.code, checked.json["counts"]["errors"]), (0, 0), checked)
        self.assertEqual(own(target), before)


if __name__ == "__main__":
    unittest.main()
