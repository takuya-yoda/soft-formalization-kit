"""「読んだファイル」の読み方：1 項目は，1 つの経路か，1 つの URL だけである

守る範囲：3（合否の規則．「読んだファイル」の読み方），6（文書が，道具と食い違わない事．手順の文書 `sfk/VERIFYING.md`），1（保つ接点．`record` の `--help` が，読んでよい物を，種類ごとに言う事）

`record` は，項目の全体が，読んでよい物の 1 つと合う時だけ，読んでよい物と読む．読んでよい物の経路の後ろに，
他の経路や文を続けた項目は，読んでよい物の他に数える（不合格）．絶対の経路は，項目のどこに在っても，
書式の誤りである（終了コード 2）．一時のリポジトリで，`verify` → 検証レポートを手で書く → `record` を打ち，
終了コード，JSON の符号，モジュールの根の下が変わらない事を見る．通しの形の補助は `verifying.py` に在る
"""
import unittest

from sample import module
from support import Repo
from verifying import changed, prepare, record, under_modules, write_report


def prepared(case):
    """導出の在るモジュール「甲」に `verify` を打つ．`(repo, 組)` を返す"""
    repo = Repo(case)
    module(repo, "甲", derivation="- 段 1", attachments="- ノート `note.md`")
    repo.write("modules/甲/note.md", "ノート\n")
    return repo, prepare(case, repo, "甲")


def outside(run):
    """`record --json` の，読んでよい物の他の項目の一覧．その欠けが無ければ `None`"""
    found = [defect["items"] for defect in run.json.get("defects", []) if defect["code"] == "read-outside"]
    return found[0] if found else None


class 読んでよい物の後ろに続けた物(unittest.TestCase):
    def assert_outside(self, item_of):
        """`item_of(組)` の 1 項目を書いた検証レポートが，不合格になり，その項目が出て，何も書かれない"""
        repo, pair = prepared(self)
        item = item_of(pair)
        write_report(repo, pair, read="- {}\n- {}".format(pair["material"], item))
        before = under_modules(repo)
        run = record(repo, "甲")
        self.assertEqual((run.code, run.json.get("passed")), (1, False), run)
        self.assertEqual(outside(run), [item], run)
        self.assertEqual(changed(before, under_modules(repo)), [])

    def test_作業の置き場の経路の後ろに_他の経路を続けた項目(self):
        self.assert_outside(lambda pair: "{} と modules/甲/甲.md".format(pair["material"]))

    def test_検証レポートの経路の後ろに_他の経路を続けた項目(self):
        self.assert_outside(lambda pair: "{}　modules/甲/note.md".format(pair["report"]))

    def test_作業の置き場の経路に_但し書きを添えた項目(self):
        self.assert_outside(lambda pair: "{} を読み，著者のノートも見た".format(pair["workspace"] + "/run.py"))

    def test_囲んだ経路を_2_つ並べた項目(self):
        self.assert_outside(lambda pair: "`{}` `modules/甲/甲.md`".format(pair["material"]))

    def test_URL_の後ろに_空白を挟んで_他の経路を続けた項目(self):
        self.assert_outside(lambda pair: "https://example.com/paper と modules/甲/甲.md")

    def test_作業の置き場の中の経路でも_途中に_親へ戻る印を含む項目(self):
        self.assert_outside(lambda pair: pair["workspace"] + "/sub/../run.py")


class 丁度_1_つの読んでよい物(unittest.TestCase):
    def test_1_項目に_1_つずつ書いた検証レポートは_合格する(self):
        repo = Repo(self)
        repo.write("modules/甲/図 1.png", b"\x89PNG")
        module(repo, "甲", derivation="- 段 1", claim="主張 ![図](<図 1.png>)", attachments="- 図 `図 1.png`")
        pair = prepare(self, repo, "甲")
        read = [
            pair["procedure"],
            pair["material"],
            "`{}`".format(pair["report"]),
            "./" + pair["material"],
            pair["workspace"],
            pair["workspace"] + "/run.py",
            pair["workspace"] + "/結果/out.csv",
            # 検証の資料に載った画像は，名前に空白が在っても，その経路の通りなら読んでよい
            "modules/甲/図 1.png",
            "https://doi.org/10.1000/182",
            "<https://example.com/a?b=c#d>",
            "https://ja.wikipedia.org/wiki/倒立振子",
        ]
        write_report(repo, pair, read="\n".join("- " + item for item in read))
        run = record(repo, "甲")
        self.assertEqual((run.code, run.json.get("passed"), run.json.get("defects")), (0, True, []), run)


class 項目の途中の絶対の経路(unittest.TestCase):
    def test_項目のどこに在っても_書式の誤りで止まり_何も書かない(self):
        items = (
            "`/srv/repo/a.md` を読んだ",
            "{material} /srv/repo/a.md",
            "{material} と `~/notes/memo.md`",
            "{material}（C:\\work\\memo.md も）",
            "{material}，file:///tmp/x.md",
            "https://example.com/a と /etc/hosts",
        )
        for item in items:
            with self.subTest(item=item):
                repo, pair = prepared(self)
                item = item.format(material=pair["material"])
                write_report(repo, pair, read="- {}\n- {}".format(pair["material"], item))
                before = under_modules(repo)
                run = record(repo, "甲")
                self.assertEqual((run.code, run.json.get("problem")), (2, "path-absolute"), run)
                self.assertNotIn("passed", run.json, run)
                self.assertIn(item, run.json["reason"], run)
                self.assertEqual(changed(before, under_modules(repo)), [])

    def test_経路の途中の区切りと_URL_は_絶対の経路に数えない(self):
        repo, pair = prepared(self)
        read = [pair["material"], "https://example.com/~user/C:/a", "http://example.com//double"]
        write_report(repo, pair, read="\n".join("- " + item for item in read))
        run = record(repo, "甲")
        self.assertEqual((run.code, run.json.get("passed")), (0, True), run)


class サブコマンドの説明(unittest.TestCase):
    def test_help_が_読んでよい物を_種類ごとに言う(self):
        repo, pair = prepared(self)
        usage = repo.run("record", "--help").stdout
        for word in ("検証の資料", pair["procedure"], "読んでよい画像", "読んでよい文献の PDF", "作業の置き場", "https://"):
            self.assertIn(word, usage)

    def test_手順の文書が_1_項目に_1_つの経路か_URL_と言う(self):
        # 道具の読み方（1 項目が，丁度 1 つの読んでよい物）と，手順の文書の書き方が，食い違わない
        repo, pair = prepared(self)
        body = " ".join(repo.read(pair["procedure"]).split())
        self.assertRegex(body, r"「読んだファイル」は，1 項目に，1 つの経路か，1 つの URL だけを書く")
        self.assertRegex(body, r"経路に，空白と `\.\.` を使わない")


if __name__ == "__main__":
    unittest.main()
