"""不合格の時に，モジュールの根の下が何も変わらない事を，欠けの種類の全てで確かめる

守る範囲：3（合否の規則と，自動検証が書く範囲．不合格の時に，何も書かない事）と，1（保つ接点．欠けの符号）

`record` は，不合格の時，モジュールのフォルダに何も書かない．欠けの 4 種類（未定義語，隠れた仮定，
再現できなかった段，確かめられなかった事）と，読んでよい物の他を読んだ場合と，確かめた事が無い場合の各々で，
終了コード 1，JSON の欠けの符号，モジュールの根の下の全てのファイルの，打つ前後のハッシュを見る．
前の自動検証の行と検証レポートが在るモジュールでも，同じである（不合格の打ち直しは，前の記録を消さない）
"""
import unittest

from sample import module
from support import Repo
from verifying import passed, prepare, record, under_modules, write_report

# 打ち直しの前の記録の日付
BEFORE = "2026-12-01"

# 検証レポートの節を書く引数（`verifying.py` の `write_report`）→ 出る欠けの符号
CASES = (
    (dict(undefined="- 記号 $x$ の定義が無い"), "term-undefined"),
    (dict(hidden="- 小角の近似を，断らずに使っている"), "assumption-hidden"),
    (dict(failed="- 段 2 から段 3 が出ない"), "step-unreproduced"),
    (dict(unverified="- 積分を，最後まで計算できなかった"), "matter-unverified"),
    (dict(read="- modules/甲/note.md"), "read-outside"),
    (dict(checked="なし"), "check-absent"),
)


def ready(case):
    """前提と添付を持つモジュール「甲」と，その前提「乙」を持つリポジトリ"""
    repo = Repo(case)
    module(repo, "乙")
    module(repo, "甲", premises="- `乙`", derivation="- 段 1", attachments="- ノート `note.md`")
    repo.write("modules/甲/note.md", "ノート\n")
    return repo


class 不合格の時のモジュールの根の下(unittest.TestCase):
    def assert_unchanged(self, repo):
        for parts, code in CASES:
            with self.subTest(defect=code):
                pair = prepare(self, repo, "甲")
                write_report(repo, pair, **parts)
                before = under_modules(repo)
                run = record(repo, "甲")
                self.assertEqual((run.code, run.json["passed"], run.json["row"]), (1, False, None), run)
                self.assertEqual([defect["code"] for defect in run.json["defects"]], [code], run)
                self.assertEqual(under_modules(repo), before)
        return before

    def test_初めての自動検証では_何も変わらず_verification_も作られない(self):
        repo = ready(self)
        before = self.assert_unchanged(repo)
        self.assertEqual(sorted(before), ["modules/乙/乙.md", "modules/甲/note.md", "modules/甲/甲.md"])
        self.assertFalse(repo.path("modules/甲/verification").exists())

    def test_前の記録が在る時は_前の行と検証レポートが_そのまま残る(self):
        repo = ready(self)
        done = passed(self, repo, "甲", date=BEFORE)
        before = self.assert_unchanged(repo)
        self.assertIn(done.json["report"], before)
        self.assertIn(done.json["row"], repo.read("modules/甲/甲.md"))


if __name__ == "__main__":
    unittest.main()
