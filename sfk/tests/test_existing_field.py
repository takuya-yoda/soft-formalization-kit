"""書く先に，一覧に無いファイルが在って止まった時の欄 `existing` を，`--help` が言う

守る範囲：1（保つ接点．出力先に書くサブコマンドが止まった時の `--json` の欄 `existing` と，終了コード 2）と，6（文書が，道具と食い違わない事．`--help` が，欄の名前を全て言う）

出力先に書くサブコマンド（`check` `graph` `verify`）は，書く先に，前回書いた物の一覧に無いファイルが在ると，
上書きせずに終了コード 2 で止まり，`--json` に，そのファイルの一覧を欄 `existing` で出す．
`--json` が出す欄の名前は，全て，そのサブコマンドの `--help` に在る
"""
import unittest

from sample import module
from support import Repo

# 共通の欄（入口の `--help` と，`common.py` の `as_json` が言う）
COMMON = {"command", "version", "ok", "reason"}

# サブコマンドの引数 → 先に置く，利用者の物（出力先からの相対）
TAKEN = {
    ("check",): "check.md",
    ("graph",): "graph.html",
    ("verify", "甲"): "verify/甲/derivation/verification-report.md",
}


class 書く先に一覧に無いファイルが在る時(unittest.TestCase):
    def test_止まった時の欄の名前が_全て_help_に在る(self):
        for args, taken in TAKEN.items():
            with self.subTest(command=args[0]):
                repo = Repo(self)
                module(repo, "甲", derivation="- 段 1")
                repo.write("sfk/out/" + taken, "利用者の物\n")
                before = repo.hashes()
                run = repo.run(*(args + ("--json",)))
                self.assertEqual(run.code, 2, run)
                self.assertEqual(run.json["existing"], [taken], run)
                self.assertEqual(repo.hashes(), before)
                usage = repo.run(args[0], "--help").stdout
                for field in set(run.json) - COMMON:
                    self.assertRegex(usage, r"(?<![A-Za-z_-]){}(?![A-Za-z_-])".format(field), field)


if __name__ == "__main__":
    unittest.main()
