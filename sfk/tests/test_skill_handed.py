"""スキルの本文（`sfk/SKILL.md`）の「自動検証」の節が，別の文脈に渡せと言う文

守る範囲：6（文書が，道具と食い違わない事．スキルの本文 `sfk/SKILL.md` が，別の文脈に渡せと言う文）

別の文脈は，渡された文を最初に読む．スキルを使わない事を，手順の文書だけが言うと，別の文脈は，
手順の文書を開くより前に，スキルの案内ファイルを開いてしまう事が在る（実機の Codex で起きた．
案内ファイルは，読んでよい物に無いので，その検証は必ず不合格になる）．よって，渡す文そのものが，
手順の文書を名指すより前に，スキルを使わないと言う

見るのは，配る文書の文字だけである
"""
import unittest

from support import Repo
from test_documents import SKILL
from test_skill_verify import SECTION, handed, sections_of


class 別の文脈に渡す文(unittest.TestCase):
    def setUp(self):
        self.handed = handed(sections_of(Repo(self).read(SKILL))[SECTION])

    def test_手順の文書を名指すより前に_スキルを使わないと言う(self):
        self.assertIn("スキルは使いません", self.handed)
        self.assertLess(self.handed.index("スキルは使いません"), self.handed.index("<procedure>"))


if __name__ == "__main__":
    unittest.main()
