"""構想：窓口の `docs/concept.md`．道具の 1 つ上の `docs/` に在り，導入では置かれない

守る範囲：6（文書が，道具と食い違わない事．構想の置き場），5（導入・更新・削除が，利用者の物を変えない事．導入先に，構想を置かない）

構想（柔らかい形式化の背景，課題，提案）は，利用者が書く文書で，README と同じく，窓口にだけ在る．
道具の物ではないので，目録に載らず，`install` でも `install --example` でも，導入先に置かれない
（`sfk/` に置くと，構想の直しが，道具の版を上げないと導入先に届かない）

構想の本文は，確かめない（利用者が書く文書である）．見るのは，置き場と，冒頭が本文である事
（文書の管理の為の frontmatter が付いていない事）だけである

例題が無い所（道具を導入しただけのリポジトリなど）では，窓口の物を見るテストは飛ばす．導入のテストは，
配布元（窓口のリポジトリを clone した物の代わり）に，構想に見立てた物を置いて打つので，どこでも走る
"""
import unittest

from support import Repo
from test_example import HOME, NEEDS_EXAMPLE
from test_install import with_example

# 構想の経路（窓口の根からの相対）
CONCEPT = "docs/concept.md"

# 配布元に置く，窓口の他の物に見立てた物（根からの相対の経路 → 中身）：構想と，例題
CONCEPT_AND_EXAMPLE = {
    CONCEPT: "# 構想に見立てた物\n",
    "modules/甲/甲.md": "# 甲\n",
    "refs.bib": "",
    "sfk.toml": 'bib = "refs.bib"\n',
}


@NEEDS_EXAMPLE
class 構想の置き場(unittest.TestCase):
    def test_窓口の_docs_に在り_frontmatter_が付いていない(self):
        concept = HOME / CONCEPT
        self.assertTrue(concept.is_file(), "例題の在る所（窓口）に {} が無い".format(CONCEPT))
        first = concept.read_bytes().decode("utf-8").split("\n", 1)[0]
        self.assertNotEqual(first.strip(), "---")


class 導入では構想を置かない(unittest.TestCase):
    def installed(self, *options):
        """構想を持つ配布元から，空の導入先に導入する．（打った結果，導入先）を返す"""
        target = Repo(self, tool=False)
        run = with_example(self, CONCEPT_AND_EXAMPLE).run("install", *options, target.root, "--json")
        self.assertEqual(run.code, 0, run)
        return run, target

    def assert_no_concept(self, run, target):
        self.assertFalse(target.path("docs").exists(), target.files())
        self.assertEqual([path for path in target.files() if path.endswith("concept.md")], [])
        self.assertNotIn(CONCEPT, run.json["written"], run)

    def test_install_は_構想を置かない(self):
        run, target = self.installed()
        self.assert_no_concept(run, target)

    def test_install_example_は_例題を置いても_構想を置かない(self):
        run, target = self.installed("--example")
        self.assertIn("modules/甲/甲.md", run.json["example"], run)
        self.assert_no_concept(run, target)
