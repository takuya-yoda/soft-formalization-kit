"""同じ名前の節が 2 つ以上在る検証レポート：`record` は，全ての中身を合わせて読む

先の節に「なし」と書き，後ろの同じ名前の節に項目を書いた検証レポートは，その節に項目が在る物として読む
（先の節だけを読んで，合格にしない）．「対象」の節が 2 つ在って，欄の値が食い違う時は，書式の誤りである．
一時のリポジトリで，`verify` → 検証レポートを手で書く → `record` を打ち，終了コードと JSON の符号を見る．
通しの形の補助は `verifying.py` に在る
"""
import unittest

from sample import module
from support import Repo
from verifying import DATE, WHO, changed, prepare, record, report_text, under_modules

# 欠けの節の名前 → 欠けの符号
DEFECTS = {
    "未定義語": "term-undefined",
    "隠れた仮定": "assumption-hidden",
    "再現できなかった段": "step-unreproduced",
    "確かめられなかった事": "matter-unverified",
}


def recorded(case, extra, **parts):
    """合格の検証レポートの末尾に `extra`（足す節）を続けて，`record` を打つ．`(repo, 打つ前のハッシュ, 結果)` を返す"""
    repo = Repo(case)
    module(repo, "甲", derivation="- 段 1")
    pair = prepare(case, repo, "甲")
    repo.write(pair["report"], report_text(pair, extra=extra.format(**pair), **parts))
    before = under_modules(repo)
    return repo, before, record(repo, "甲")


def defects(run):
    """`record --json` の欠けの一覧を，符号 → 項目の一覧 にする"""
    return {defect["code"]: defect["items"] for defect in run.json["defects"]}


class 同じ名前の節が_2_つ(unittest.TestCase):
    def test_先が_なし_で_後ろに項目が在る欠けの節は_不合格になり_その項目が出る(self):
        for title, code in DEFECTS.items():
            with self.subTest(section=title):
                repo, before, run = recorded(self, "## {}\n\n- 後ろに書いた欠け\n".format(title))
                self.assertEqual((run.code, run.json.get("passed")), (1, False), run)
                self.assertEqual(defects(run), {code: ["後ろに書いた欠け"]}, run)
                self.assertEqual(changed(before, under_modules(repo)), [])

    def test_先に項目が在り_後ろが_なし_でも_不合格のまま(self):
        repo, _before, run = recorded(self, "## 隠れた仮定\n\nなし\n", hidden="- 先に書いた欠け")
        self.assertEqual(run.code, 1, run)
        self.assertEqual(defects(run), {"assumption-hidden": ["先に書いた欠け"]}, run)

    def test_両方に項目が在る時は_全ての項目が_書かれた順に出る(self):
        repo, _before, run = recorded(self, "## 未定義語\n\n- 後ろの記号\n", undefined="- 先の記号")
        self.assertEqual(defects(run), {"term-undefined": ["先の記号", "後ろの記号"]}, run)

    def test_後ろの_読んだファイル_に書いた_読んでよい物の他も_数える(self):
        repo, before, run = recorded(self, "## 読んだファイル\n\n- modules/甲/甲.md\n")
        self.assertEqual(run.code, 1, run)
        self.assertEqual(defects(run), {"read-outside": ["modules/甲/甲.md"]}, run)
        self.assertEqual(changed(before, under_modules(repo)), [])

    def test_後ろの_読んだファイル_に書いた絶対の経路も_書式の誤り(self):
        repo, before, run = recorded(self, "## 読んだファイル\n\n- /srv/repo/a.md\n")
        self.assertEqual((run.code, run.json.get("problem")), (2, "path-absolute"), run)
        self.assertEqual(changed(before, under_modules(repo)), [])

    def test_両方が_なし_の節は_なし_のまま_合格する(self):
        repo, _before, run = recorded(self, "## 未定義語\n\nなし\n\n## 読んだファイル\n\n- {material}\n")
        self.assertEqual((run.code, run.json.get("passed"), run.json.get("defects")), (0, True, []), run)

    def test_後ろの_確かめた事_と_留保_の項目も_読む(self):
        repo, _before, run = recorded(
            self, "## 確かめた事\n\n- 後ろに書いた事\n\n## 留保\n\n- 後ろの留保\n", checked="なし", reservations="- 先の留保"
        )
        self.assertEqual((run.code, run.json.get("passed")), (0, True), run)
        self.assertEqual(run.json["reservations"], ["先の留保", "後ろの留保"], run)

    def test_囲まれたコードの中の見出しは_節に数えない(self):
        repo, _before, run = recorded(self, "## 途中の計算\n\n```\n## 未定義語\n\n- コードの中\n```\n")
        self.assertEqual((run.code, run.json.get("passed")), (0, True), run)


class 対象の節が_2_つ(unittest.TestCase):
    SUBJECT = "## 対象\n\n- モジュール：{module}\n- 方法：{method}\n- 検証者：{who}\n- 日付：{date}\n- 検証の資料の指紋：{fingerprint}\n"

    def again(self, **fields):
        """2 つ目の「対象」の節．`fields` の欄だけを，1 つ目と違う値にする"""
        values = dict(module="{module}", method="{method}", who=WHO, date=DATE, fingerprint="{fingerprint}")
        values.update(fields)
        return self.SUBJECT.format(**values)

    def test_欄が全て同じなら_合格する(self):
        repo, _before, run = recorded(self, self.again())
        self.assertEqual((run.code, run.json.get("passed")), (0, True), run)

    def test_欄が食い違う時は_書式の誤りで止まり_何も書かない(self):
        cases = dict(who="乙川", date="2026-01-01", fingerprint="0" * 16, module="乙", method="numerical")
        for field, value in cases.items():
            with self.subTest(field=field):
                repo, before, run = recorded(self, self.again(**{field: value}))
                self.assertEqual((run.code, run.json.get("problem")), (2, "subject-conflict"), run)
                self.assertNotIn("passed", run.json, run)
                self.assertIn(value, run.json["reason"], run)
                self.assertEqual(changed(before, under_modules(repo)), [])

    def test_1_つの節の中で_同じ欄の値が食い違う時も_止まる(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        text = report_text(pair).replace("- 検証者：{}\n".format(WHO), "- 検証者：{}\n- 検証者：乙川\n".format(WHO))
        repo.write(pair["report"], text)
        before = under_modules(repo)
        run = record(repo, "甲")
        self.assertEqual((run.code, run.json.get("problem")), (2, "subject-conflict"), run)
        self.assertEqual(changed(before, under_modules(repo)), [])

    def test_help_が_その符号を言う(self):
        self.assertIn("subject-conflict", Repo(self).run("record", "--help").stdout)


if __name__ == "__main__":
    unittest.main()
