"""符号の名前：自動検証の符号は，検査の結果の符号と，同じ名前を使わない

守る範囲：1（保つ接点．検査の符号と，欠けの符号，組を外した理由の符号，止まった理由の符号）

道具が JSON に出す符号は，4 種類在る：検査の結果の符号（`check` の `results` の `code`），組を外した理由の符号
（`verify` の `excluded`），欠けの種類の符号（`record` の `defects` の `code`），検証レポートを読めずに止まった
理由の符号（`record` の `problem`）．同じ名前が，別の種類で別の意味を持つと，符号だけを見て分けられない．
どの符号も，各々の `--help` の一覧に在るので，その一覧どうしを比べる
"""
import re
import unittest

from support import Repo


def listed(usage, heading):
    """`--help` の文のうち，`heading` で始まる段落に並ぶ符号（行頭の 2 つの空白の次の，英字の語）の一覧"""
    # 見出しの文（2 行に渡る事が在る）の次の，字下げした行の並び
    found = re.search(r"^{}[^\n]*\n(?:[^ \n][^\n]*\n)*((?:  \S[^\n]*\n)+)".format(re.escape(heading)), usage, re.M)
    if not found:
        raise AssertionError("「{}」の一覧が無い".format(heading))
    return re.findall(r"^  ([a-z]+(?:-[a-z0-9]+)+)\s", found.group(1), re.M)


class 符号の名前(unittest.TestCase):
    def setUp(self):
        repo = Repo(self)
        self.check = listed(repo.run("check", "--help").stdout, "符号の一覧")
        self.excluded = listed(repo.run("verify", "--help").stdout, "当てはまらない組は")
        usage = repo.run("record", "--help").stdout
        self.defects = listed(usage, "欠けの種類の符号")
        self.problems = listed(usage, "検証レポートを読めずに止まった理由の符号")

    def test_どの一覧も_読めている(self):
        self.assertGreater(len(self.check), 20)
        self.assertEqual(len(self.excluded), 4, self.excluded)
        self.assertEqual(len(self.defects), 6, self.defects)
        self.assertGreater(len(self.problems), 6, self.problems)

    def test_自動検証の符号は_検査の結果の符号と重ならない(self):
        for name in ("excluded", "defects", "problems"):
            with self.subTest(codes=name):
                self.assertEqual(sorted(set(getattr(self, name)) & set(self.check)), [])

    def test_自動検証の符号どうしも_重ならない(self):
        codes = self.excluded + self.defects + self.problems
        self.assertEqual(len(codes), len(set(codes)), codes)


if __name__ == "__main__":
    unittest.main()
