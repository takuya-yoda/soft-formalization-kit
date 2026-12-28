"""検証レポートの「対象」の日付：暦に在る日付だけを受ける

守る範囲：3（合否の規則と，自動検証が書く範囲．「対象」の日付の読み方．日付は，置くファイルの名前になる）

日付は，検証の行と，検証レポートを置くファイル名になる．`YYYY-MM-DD` の形でも，暦に無い日付
（13 月，45 日，平年の 2 月 29 日）は，書式の誤り `date-unreadable` で止まり，何も書かない
"""
import unittest

from sample import module
from support import Repo
from verifying import changed, prepare, record, under_modules, write_report


def recorded(case, date):
    """日付 `date` の，他は合格の検証レポートで `record` を打つ．`(repo, 打つ前のハッシュ, 結果)` を返す"""
    repo = Repo(case)
    module(repo, "甲", derivation="- 段 1")
    pair = prepare(case, repo, "甲")
    write_report(repo, pair, date=date)
    before = under_modules(repo)
    return repo, before, record(repo, "甲")


class 対象の日付(unittest.TestCase):
    def test_暦に無い日付は_書式の誤りで止まり_その名前のファイルを作らない(self):
        for date in ("2026-13-45", "2026-00-10", "2026-12-00", "2026-12-32", "2027-02-29", "0000-01-01"):
            with self.subTest(date=date):
                repo, before, run = recorded(self, date)
                self.assertEqual((run.code, run.json.get("problem")), (2, "date-unreadable"), run)
                self.assertNotIn("passed", run.json, run)
                self.assertEqual(changed(before, under_modules(repo)), [])
                self.assertEqual([path for path in repo.files("modules") if "verification" in path], [])

    def test_形が違う日付も_同じ符号で止まる(self):
        for date in ("", "12 月 23 日", "2026/12/23", "20261223", "2026-12-23T00:00", "２０２６-12-23", "../2026-12-23"):
            with self.subTest(date=date):
                repo, before, run = recorded(self, date)
                self.assertEqual((run.code, run.json.get("problem")), (2, "date-unreadable"), run)
                self.assertEqual(changed(before, under_modules(repo)), [])

    def test_暦に在る日付は_記録できる(self):
        for date in ("2026-12-23", "2028-02-29", "1999-01-01"):
            with self.subTest(date=date):
                repo, _before, run = recorded(self, date)
                self.assertEqual(run.code, 0, run)
                self.assertEqual(run.json["report"], "modules/甲/verification/{}_derivation.md".format(date), run)


if __name__ == "__main__":
    unittest.main()
