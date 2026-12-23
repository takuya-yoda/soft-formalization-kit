"""自動検証の用意：`verify` が，作業の置き場に，検証の資料と検証レポートの雛形を作る

一時のリポジトリで `python3 sfk verify <モジュール> --json` を打って，終了コード，JSON，書かれたファイルだけを見る．
通しの形（`verify` → 検証レポートを手で書く → `record`）の補助は `verifying.py` に在る．記録の側は `test_record.py`
"""
import datetime
import re
import unittest

from sample import module
from support import Repo
from verifying import changed, prepare, under_modules

def subject(text):
    """検証レポートの文字列から，「対象」の節の欄（名前 → 値）を取る"""
    body = text.split("## 対象", 1)[1].split("\n## ", 1)[0]
    return dict(re.findall(r"(?m)^- ([^：\n]+)：[ \t]*(.*)$", body))


def headings(text):
    """文字列の中の，見出し 2 の名前の一覧．書かれた順"""
    return re.findall(r"(?m)^## (.+)$", text)


class 作業の置き場(unittest.TestCase):
    def test_検証の資料と_検証レポートの雛形を_出力先の下に作る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        before = under_modules(repo)
        run = repo.run("verify", "甲", "--json")
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        (pair,) = run.json["pairs"]
        self.assertEqual((pair["module"], pair["method"]), ("甲", "derivation"), run)
        # 経路は，リポジトリの根からの相対．検証の資料と検証レポートは，作業の置き場の中に在る
        for key in ("material", "report"):
            self.assertTrue(pair[key].startswith(pair["workspace"] + "/"), run)
            self.assertIn(pair[key], repo.files(), run)
        self.assertTrue(pair["workspace"].startswith("sfk/out/"), run)
        # モジュールの根の下には，何も書かない
        self.assertEqual(changed(before, under_modules(repo)), [])

    def test_設定で出力先を変えると_作業の置き場は_その下に出来る(self):
        repo = Repo(self)
        repo.write("sfk.toml", 'out = "build/sfk"\n')
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        self.assertTrue(pair["workspace"].startswith("build/sfk/"), pair)
        self.assertIn(pair["material"], repo.files("build"))

    def test_人向けの出力は_3_つの経路を言う(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        run = repo.run("verify", "甲")
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        for key in ("material", "report", "workspace"):
            self.assertIn(pair[key], run.stdout, run)

    def test_無いモジュールは_終了コード_2_で_何も作らない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        before = repo.files()
        run = repo.run("verify", "無い", "--json")
        self.assertEqual(run.code, 2, run)
        self.assertEqual(run.json["unknown"], ["無い"], run)
        self.assertEqual(repo.files(), before)


def full(repo, name="甲", **parts):
    """全ての節に，その節でしか現れない目印の文を持つモジュールを書く．`乙` を前提に引く"""
    marks = dict(
        attribute="- 結果",
        summary="要約の目印",
        premises="- `乙`\n- 前提の目印",
        derivation="- 導出の目印",
        claim="主張の目印",
        author="- 甲野, 手計算の目印",
        third="- 乙川, 第三者の目印",
        attachments="- 添付の目印 `note.md`",
        references="- 文献の目印",
    )
    marks.update(parts)
    repo.write("modules/{}/note.md".format(name), "添付のファイルの目印\n")
    # 検査の誤りが在るモジュールは，組から外される．引く文献を `.bib` に置いて，誤りを無くす
    entry = "@misc{{{},\n  title = {{仮の題}},\n  url = {{https://example.com/}},\n}}\n"
    repo.write("refs.bib", entry.format("文献の目印") + entry.format("別の文献"))
    repo.write("sfk.toml", 'bib = "refs.bib"\n')
    return module(repo, name, **marks)


def premise(repo, **parts):
    """`full` のモジュールが前提に引く `乙`．主張の他の節にも，目印を持つ"""
    marks = dict(
        premises="- 乙の前提の目印",
        derivation="- 乙の導出の目印",
        claim="乙の主張の目印",
        author="- 丙田, 乙の検証の目印",
    )
    marks.update(parts)
    return module(repo, "乙", **marks)


class 検証の資料(unittest.TestCase):
    def material(self, repo, name="甲"):
        return repo.read(prepare(self, repo, name)["material"])

    def test_対象のモジュールの_属性_要約_前提_導出_主張_文献の節が入る(self):
        repo = Repo(self)
        full(repo)
        premise(repo)
        text = self.material(repo)
        for section in ("属性", "要約", "前提", "導出", "主張", "文献"):
            self.assertRegex(text, r"(?m)^#+ {}$".format(section))
        for mark in ("結果", "要約の目印", "`乙`", "前提の目印", "導出の目印", "主張の目印", "文献の目印"):
            self.assertIn(mark, text)

    def test_直接の前提が参照するモジュールの_名前と主張の節が入る(self):
        repo = Repo(self)
        full(repo)
        premise(repo)
        text = self.material(repo)
        self.assertRegex(text, r"(?m)^#+ 乙$")
        self.assertIn("乙の主張の目印", text)
        # 参照するモジュールの，主張の他の節は入らない
        for mark in ("乙の前提の目印", "乙の導出の目印", "乙の検証の目印"):
            self.assertNotIn(mark, text)

    def test_著者検証_第三者検証_添付の節と_添付のファイルは入らない(self):
        repo = Repo(self)
        full(repo)
        premise(repo)
        text = self.material(repo)
        for mark in ("手計算の目印", "第三者の目印", "添付の目印", "note.md", "添付のファイルの目印"):
            self.assertNotIn(mark, text)
        for section in ("著者検証", "第三者検証", "添付"):
            self.assertNotRegex(text, r"(?m)^#+ {}$".format(section))

    def test_前提に引いていないモジュールは入らない(self):
        repo = Repo(self)
        full(repo)
        premise(repo)
        module(repo, "丙", claim="丙の主張の目印")
        self.assertNotIn("丙の主張の目印", self.material(repo))

    def test_絶対の経路が出ない(self):
        repo = Repo(self)
        full(repo)
        premise(repo)
        self.assertNotIn(str(repo.root), self.material(repo))


class 検証の資料の指紋(unittest.TestCase):
    def fingerprint(self, repo, name="甲"):
        return prepare(self, repo, name)["fingerprint"]

    def test_指紋は_JSON_と_雛形の対象の節に出る(self):
        repo = Repo(self)
        full(repo)
        premise(repo)
        pair = prepare(self, repo, "甲")
        self.assertRegex(pair["fingerprint"], r"^[0-9a-f]{16}$")
        self.assertEqual(subject(repo.read(pair["report"]))["検証の資料の指紋"], pair["fingerprint"])

    def test_同じ中身なら_打ち直しても_別のリポジトリでも_同じ指紋になる(self):
        found = []
        for _ in range(2):
            repo = Repo(self)
            full(repo)
            premise(repo)
            found += [self.fingerprint(repo), self.fingerprint(repo)]
        self.assertEqual(len(set(found)), 1, found)

    def test_資料に入る節を変えると_指紋が変わる(self):
        repo = Repo(self)
        full(repo)
        premise(repo)
        base = self.fingerprint(repo)
        changes = [
            dict(attribute="- 定義"),
            dict(summary="別の要約"),
            dict(premises="- `乙`\n- 別の前提"),
            dict(derivation="- 別の導出"),
            dict(claim="別の主張"),
            dict(references="- 別の文献"),
        ]
        for change in changes:
            with self.subTest(change=change):
                full(repo, **change)
                self.assertNotEqual(self.fingerprint(repo), base)
        full(repo)
        self.assertEqual(self.fingerprint(repo), base)
        with self.subTest(change="前提が参照するモジュールの主張"):
            premise(repo, claim="乙の別の主張")
            self.assertNotEqual(self.fingerprint(repo), base)

    def test_検証の節と_添付を変えても_指紋は変わらない(self):
        repo = Repo(self)
        full(repo)
        premise(repo)
        base = self.fingerprint(repo)
        full(repo, author="未検証", third="- 丁原, 手計算", attachments="- 別の添付 `note.md`")
        repo.write("modules/甲/note.md", "書き換えた添付\n")
        premise(repo, derivation="- 乙の別の導出", author="未検証")
        self.assertEqual(self.fingerprint(repo), base)


class 検証レポートの雛形(unittest.TestCase):
    def test_対象の節に_モジュール_方法の符号_日付_指紋が書いてあり_検証者は空いている(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        before = datetime.date.today().isoformat()
        pair = prepare(self, repo, "甲")
        after = datetime.date.today().isoformat()
        found = subject(repo.read(pair["report"]))
        self.assertEqual(
            {key: found[key] for key in ("モジュール", "方法", "検証者", "検証の資料の指紋")},
            {"モジュール": "甲", "方法": "derivation", "検証者": "", "検証の資料の指紋": pair["fingerprint"]},
        )
        # 日付は，打った日
        self.assertIn(found["日付"], (before, after))

    def test_検証レポートの決まった節の見出しを_全て持つ(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        text = repo.read(prepare(self, repo, "甲")["report"])
        self.assertEqual(
            headings(text),
            ["対象", "読んだファイル", "確かめた事", "未定義語", "隠れた仮定", "再現できなかった段", "確かめられなかった事", "留保"],
        )


if __name__ == "__main__":
    unittest.main()
