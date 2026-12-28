"""重なった行を消す打ち直しでも，正本の末尾の改行の有無が変わらない

守る範囲：3（自動検証が書く範囲．著者検証の節の検証の行の他を，1 バイトも変えない事）

同じ検証者・同じ符号の検証レポートを指す行が，著者検証の節に 2 つ以上在る時（手で行を写した時），`record` は，
最初の行を新しい行に替え，残りを消す．消される行が，末尾に改行の無い正本の最後の行である時にも，
書き換えの後の正本は，末尾に改行が無いままである．一時のリポジトリに，著者検証の節で終わる正本を，
バイトの並びで書いてから，`verify` → 検証レポートを手で書く → `record` を打ち，正本のバイトの並びを見る
"""
import unittest

from support import Repo
from verifying import DATE, WHO, passed, stamp

FILE = "modules/甲/甲.md"

# 著者検証の節で終わる正本の，著者検証の節より前．節の中身は，テストが続ける
HEAD = "# 甲\n\n## 属性\n- 結果\n\n## 前提\nなし\n\n## 導出\n- 段 1\n\n## 主張\n主張の文\n\n## 第三者検証\n未検証\n\n## 著者検証\n"


def old(date):
    """前の自動検証の行（検証者は，既定の検証者）"""
    return "- {}, 手計算（レポート `verification/{}_derivation.md`）".format(WHO, date)


def rerun(case, body, newline="\n"):
    """著者検証の節の中身が `body` の正本を書いて，自動検証を通す．`(書く前のバイト, 書いた後のバイト, 新しい行)` を返す"""
    repo = Repo(case)
    before = (HEAD + body).replace("\n", newline).encode("utf-8")
    repo.write(FILE, before)
    passed(case, repo, "甲")
    row = "- {0}, 手計算（レポート `verification/{1}_derivation.md`）, {1}, {2}".format(WHO, DATE, stamp(case, repo, "甲"))
    return before, repo.path(FILE).read_bytes(), row


class 末尾に改行の無い正本(unittest.TestCase):
    def test_消される行が最後の行でも_末尾に改行が付かない(self):
        for newline in ("\n", "\r\n"):
            with self.subTest(newline=newline):
                body = "\n".join([old("2026-12-01"), "- 乙川, 手計算", old("2026-12-02")])
                before, after, row = rerun(self, body, newline)
                expected = (HEAD + "\n".join([row, "- 乙川, 手計算"])).replace("\n", newline)
                self.assertEqual(after.decode("utf-8"), expected)
                self.assertFalse(before.endswith(b"\n") or after.endswith(b"\n"))

    def test_消される最後の行が_続きの行を持つ時も_末尾に改行が付かない(self):
        body = "\n".join([old("2026-12-01"), "- 乙川, 手計算", old("2026-12-02") + ",", "  2026-12-02, @00000000"])
        _before, after, row = rerun(self, body)
        self.assertEqual(after.decode("utf-8"), HEAD + "\n".join([row, "- 乙川, 手計算"]))

    def test_消される最後の行の前が空行の時は_その空行ごと消えて_末尾に改行が付かない(self):
        body = "\n".join([old("2026-12-01"), "- 乙川, 手計算", "", old("2026-12-02")])
        _before, after, row = rerun(self, body)
        self.assertEqual(after.decode("utf-8"), HEAD + "\n".join([row, "- 乙川, 手計算"]))

    def test_置き換える行が最後の行の時も_末尾に改行が付かない(self):
        body = "\n".join(["- 乙川, 手計算", old("2026-12-01")])
        _before, after, row = rerun(self, body)
        self.assertEqual(after.decode("utf-8"), HEAD + "\n".join(["- 乙川, 手計算", row]))


class 末尾に改行の在る正本(unittest.TestCase):
    def test_消される行が最後の行でも_末尾の改行は_1_つのまま(self):
        body = "\n".join([old("2026-12-01"), "- 乙川, 手計算", old("2026-12-02")]) + "\n"
        _before, after, row = rerun(self, body)
        self.assertEqual(after.decode("utf-8"), HEAD + "\n".join([row, "- 乙川, 手計算"]) + "\n")

    def test_末尾の空行の数も変わらない(self):
        body = "\n".join([old("2026-12-01"), "- 乙川, 手計算", old("2026-12-02")]) + "\n\n\n"
        _before, after, row = rerun(self, body)
        self.assertEqual(after.decode("utf-8"), HEAD + "\n".join([row, "- 乙川, 手計算"]) + "\n\n\n")


if __name__ == "__main__":
    unittest.main()
