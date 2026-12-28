"""スキルの本文（`sfk/SKILL.md`）：Codex で別の文脈を起動する引数と，人工知能自身が行った検証の検証者の書き方

守る範囲：6（文書が，道具と食い違わない事．スキルの本文 `sfk/SKILL.md` が言う，別の文脈の起こし方と，検証者の書き方）

Codex は，別の文脈（subagent）に会話の履歴を継がせない事を，引数で渡す．その引数の名前は，版で違う
（`fork_turns` を持つ版と，`fork_turns` が無く `fork_context` を持つ版を，実機で見た）．どちらの版でも，
省くと会話の履歴を継ぐので，本文が，2 つの名前と，それぞれに渡す値を言う

見るのは，配る文書の文字だけである（別の文脈の人工知能は，呼ばない）
"""
import unittest

from support import Repo
from test_documents import SKILL
from test_procedure_rules import said
from test_skill_verify import SECTION, sections_of


class スキルの本文(unittest.TestCase):
    def setUp(self):
        self.sections = sections_of(Repo(self).read(SKILL))


class Codex_の別の文脈(スキルの本文):
    def setUp(self):
        super().setUp()
        self.line = said(self.sections[SECTION], "Codex：")

    def test_引数の名前が版で違う事と_それぞれに渡す値を言う(self):
        self.assertIn("`spawn_agent`", self.line)
        self.assertRegex(self.line, r"引数の名前は，版で違う")
        self.assertRegex(self.line, r'`fork_turns` を持つ版では `"none"` を渡す')
        self.assertRegex(self.line, r"`fork_turns` が無く `fork_context` を持つ版では `false` を渡す")

    def test_どちらの版でも_必ず渡すと言う(self):
        self.assertRegex(self.line, r"どちらの版でも，省くと[^．]*会話の履歴を[^．]*継ぐので，必ず渡す")


class 検証の記録の検証者(スキルの本文):
    def test_人工知能自身が行った検証の検証者は_モデルの正式な名と言う(self):
        (line,) = [line for line in self.sections["検証の記録"].splitlines() if "あなた自身が行った検証" in line]
        self.assertRegex(line, r"検証者に[^．]*モデルの正式な名[^．]*を書く")
        # 前の言い方（製品の名でもよい）は，残っていない
        self.assertNotIn("製品", line)


if __name__ == "__main__":
    unittest.main()
