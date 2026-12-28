"""スキルの本文（`sfk/SKILL.md`）が言う終了コード：自動検証の 2 つのサブコマンドの 1 の意味

守る範囲：6（文書が，道具と食い違わない事．スキルの本文 `sfk/SKILL.md` が言う終了コード）と，1（保つ接点．`verify` と `record` の終了コード 1）

本文は，終了コードの 1 を「モジュールに誤りが在る」と言う．`verify` と `record` の 1 は，それとは別の事を
表す（外した組が在る，不合格）．本文が，この 2 つの 1 を，道具の実際の振る舞いの通りに言う事を確かめる．
道具を打って終了コード 1 を出させ，その時に起きている事を，本文の終了コードの行が言っているかを見る

見るのは CLI の外側（終了コード，標準出力の JSON）と，配る文書の文字だけである
"""
import unittest

from sample import module
from support import Repo
from test_documents import SKILL
from verifying import write_report


def exit_code_lines(body):
    """本文の，終了コードの意味を言う行（「終了コードは，」で始まる箇条書き）"""
    return "\n".join(line for line in body.splitlines() if line.startswith("- 終了コードは，"))


class 自動検証の終了コード(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(self)
        self.said = exit_code_lines(self.repo.read(SKILL))

    def test_verify_の_1_は_外した組が在る時で_本文がそう言う(self):
        module(self.repo, "甲")  # 導出が「なし」．検査の誤りは無い
        self.assertEqual(self.repo.run("check", "--json").code, 0)
        run = self.repo.run("verify", "甲", "--method", "derivation", "--json")
        self.assertEqual(run.code, 1, run)
        self.assertIs(run.json["pairs"][0]["prepared"], False, run)
        self.assertRegex(self.said, r"`verify` の 1 は[^．]*外した組が在る")

    def test_record_の_1_は_不合格の時で_本文がそう言う(self):
        module(self.repo, "甲", derivation="- 段 1")
        pair = self.repo.run("verify", "甲", "--json").json["pairs"][0]
        write_report(self.repo, pair, undefined="- 記号 $x$ の定義が無い")
        run = self.repo.run("record", "甲", "--method", "derivation")
        self.assertEqual(run.code, 1, run)
        self.assertTrue(run.stdout.startswith("不合格："), run)
        self.assertRegex(self.said, r"`record` の 1 は[^．]*不合格")


if __name__ == "__main__":
    unittest.main()
