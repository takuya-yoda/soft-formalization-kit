"""作業の置き場に道具が用意するファイルの名前：検証する人工知能が，書き込みを止められない名前である

Claude Code には，別の文脈（subagent）が，名前が `report` `summary` `findings` `analysis` で始まる `.md` を
`Write` で書く事を，本体が止める版が在る（大文字と小文字は区別しない．版 2.1.289 と 2.1.346 で見た．
止める時の文は「Subagents should return findings as text, not write report files.」）．検証レポートは，
検証する人工知能が，別の文脈から，`verify` の言う経路に書く．その名前が，これに当たると，自動検証が通らない
"""
import re
import unittest

from sample import module
from support import Repo
from verifying import prepare, record, write_report

# 別の文脈からの書き込みが止められる名前（Claude Code の本体の条件の写し）
BLOCKED = re.compile(r"^(report|summary|findings|analysis).*\.md$", re.IGNORECASE)


class 作業の置き場のファイルの名前(unittest.TestCase):
    def test_検証レポートと検証の資料の名前は_書き込みを止められる名前でない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        for method in ("derivation", "numerical"):
            pair = prepare(self, repo, "甲", "--method", method)
            for key in ("report", "material"):
                name = pair[key].split("/")[-1]
                self.assertIsNone(BLOCKED.match(name), "{}（{}）：{}".format(key, method, pair[key]))

    def test_その名前の検証レポートを書くと_記録できる(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair)
        run = record(repo, "甲")
        self.assertEqual(run.code, 0, run)


if __name__ == "__main__":
    unittest.main()
