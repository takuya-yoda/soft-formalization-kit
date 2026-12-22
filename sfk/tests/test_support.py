"""テストの補助（`support.py`）が，後のテストの頼る通りに動く事"""
import tempfile
import unittest
from pathlib import Path

from support import TOOL, Repo


class 一時のリポジトリ(unittest.TestCase):
    def test_一時フォルダの中に作られ_テストの後に消える(self):
        case = unittest.TestCase()
        repo = Repo(case)
        top = Path(tempfile.gettempdir()).resolve()
        self.assertIn(top, repo.root.parents)
        self.assertNotIn(TOOL.parent, [repo.root] + list(repo.root.parents))
        case.doCleanups()
        self.assertFalse(repo.root.exists())
        self.assertFalse(repo.root.parent.exists())

    def test_道具の写しが_sfk_に入る(self):
        repo = Repo(self)
        self.assertEqual(repo.tool, repo.root / "sfk")
        self.assertIn("sfk/__main__.py", repo.files())
        self.assertIn("sfk/tests/support.py", repo.files("sfk/tests"))
        self.assertEqual([f for f in repo.files() if not f.startswith("sfk/")], [])
        self.assertEqual([f for f in repo.files() if "__pycache__" in f], [])

    def test_道具を置かない空のリポジトリも作れる(self):
        repo = Repo(self, tool=False)
        self.assertTrue(repo.root.is_dir())
        self.assertEqual(repo.files(), [])

    def test_ファイルを書いて読める(self):
        repo = Repo(self, tool=False)
        path = repo.write("modules/甲/甲.md", "# 甲\n")
        self.assertEqual(path, repo.root / "modules" / "甲" / "甲.md")
        self.assertEqual(repo.read("modules/甲/甲.md"), "# 甲\n")
        repo.write("modules/甲/図.png", b"\x89PNG\x00")
        self.assertEqual(repo.files("modules"), ["modules/甲/図.png", "modules/甲/甲.md"])
        self.assertEqual(repo.files(), repo.files("modules"))

    def test_ハッシュを比べて_変わったファイルを見分けられる(self):
        repo = Repo(self, tool=False)
        repo.write("modules/甲/甲.md", "# 甲\n")
        repo.write("sfk.toml", "")
        before = repo.hashes()
        repo.write("sfk.toml", 'title = "図"\n')
        after = repo.hashes()
        self.assertEqual(sorted(k for k in after if after[k] != before[k]), ["sfk.toml"])
        self.assertEqual(repo.hashes("modules"), {"modules/甲/甲.md": before["modules/甲/甲.md"]})

    def test_道具を打っても_Python_のキャッシュは書かれない(self):
        repo = Repo(self)
        before = repo.hashes()
        repo.run("--help")
        repo.run("--version", "--json")
        repo.run("nosuch")
        self.assertEqual(repo.hashes(), before)

    def test_標準出力が_JSON_1_つでなければ_json_は失敗にする(self):
        repo = Repo(self)
        run = repo.run("--help")
        with self.assertRaises(AssertionError):
            run.json
        self.assertEqual(repo.run("--version", "--json").json["version"], "1.0.0")


if __name__ == "__main__":
    unittest.main()
