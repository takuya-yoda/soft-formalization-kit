"""手順の文書の経路：`verify` が言う手順の文書の経路は，`sfk/VERIFYING.md` である

守る範囲：1（保つ接点．文書の経路 `sfk/VERIFYING.md`）

手順の文書の経路は，検証する人工知能に渡す文と，記録済みの検証レポートの「読んだファイル」に書かれる．
道具の中身の置き場を変えても，この経路は変えない．他のテスト（`test_procedure.py` など）は，経路を
`verify` の出力から取るので，名前が変わっても通る．ここでは，経路そのものを確かめる．
見るのは CLI の外側（`verify --json` の `procedure` と，その経路のファイル）だけである
"""
import unittest

from sample import module
from support import Repo
from verifying import prepare

PROCEDURE = "sfk/VERIFYING.md"


class 手順の文書の経路(unittest.TestCase):
    def test_verify_の_JSON_の_procedure_は_sfk_VERIFYING_md_で_そこにファイルが在る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        self.assertEqual(pair["procedure"], PROCEDURE, pair)
        self.assertTrue(repo.path(PROCEDURE).is_file(), repo.files("sfk"))


if __name__ == "__main__":
    unittest.main()
