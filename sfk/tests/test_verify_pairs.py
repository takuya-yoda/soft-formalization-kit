"""自動検証の組：`verify` が，モジュールと方法の符号の組を決め，当てはまらない組を外す

一時のリポジトリで `python3 sfk verify <モジュール>… [--method <符号>…] --json` を打って，終了コード，JSON，
書かれたファイルだけを見る．検証の資料と雛形の中身は `test_verify.py`，記録の側は `test_record_methods.py`
"""
import unittest

from sample import module, results
from support import Repo
from verifying import changed, under_modules

BIB = "@article{k,\n  title = {仮の題},\n  author = {Kouno, A.},\n  year = {2020},\n  doi = {10.0000/example},\n}\n"


def with_bib(case):
    """仮の文献 `k` を 1 つ持つ `.bib` を，設定で指したリポジトリ"""
    repo = Repo(case)
    repo.write("refs.bib", BIB)
    repo.write("sfk.toml", 'bib = "refs.bib"\n')
    return repo


def prepared(run):
    """用意された組の（モジュール名，符号）の一覧．出た順"""
    return [(pair["module"], pair["method"]) for pair in run.json["pairs"] if pair["prepared"]]


def excluded(run):
    """外された組の（モジュール名，符号，理由の符号）の一覧．出た順"""
    return [(pair["module"], pair["method"], pair["excluded"]) for pair in run.json["pairs"] if not pair["prepared"]]


class 方法の既定(unittest.TestCase):
    def test_導出の在るモジュールは_derivation_導出が_なし_のモジュールは_literature(self):
        repo = with_bib(self)
        module(repo, "甲", derivation="- 段 1", references="- k")
        module(repo, "乙", derivation="なし", references="- k")
        run = repo.run("verify", "甲", "乙", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(prepared(run), [("甲", "derivation"), ("乙", "literature")], run)

    def test_属性を入れ替えても_既定は変わらない(self):
        for first, second in (("- 結果", "- 定義"), ("- 定義", "- 結果")):
            with self.subTest(first=first):
                repo = with_bib(self)
                module(repo, "甲", attribute=first, derivation="- 段 1", references="- k")
                module(repo, "乙", attribute=second, derivation="なし", references="- k")
                run = repo.run("verify", "甲", "乙", "--json")
                self.assertEqual(run.code, 0, run)
                self.assertEqual(prepared(run), [("甲", "derivation"), ("乙", "literature")], run)


class 複数の組(unittest.TestCase):
    def test_符号を_2_つ書くと_モジュールごとに_2_つの組が用意される(self):
        for args in (("--method", "derivation", "numerical"), ("--method", "derivation", "--method", "numerical")):
            with self.subTest(args=args):
                repo = Repo(self)
                module(repo, "甲", derivation="- 段 1")
                module(repo, "乙", derivation="- 段 1")
                run = repo.run("verify", "甲", "乙", *(args + ("--json",)))
                self.assertEqual(run.code, 0, run)
                self.assertEqual(
                    prepared(run),
                    [("甲", "derivation"), ("甲", "numerical"), ("乙", "derivation"), ("乙", "numerical")],
                    run,
                )

    def test_組ごとに_別の作業の置き場に_検証の資料と雛形が出来る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        module(repo, "乙", derivation="- 段 1")
        run = repo.run("verify", "甲", "乙", "--method", "derivation", "numerical", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(len({pair["workspace"] for pair in run.json["pairs"]}), 4, run)
        for pair in run.json["pairs"]:
            for field in ("material", "report"):
                self.assertTrue(pair[field].startswith(pair["workspace"] + "/"), run)
                self.assertIn(pair[field], repo.files(), run)
            # 雛形の「対象」の節は，その組の物
            report = repo.read(pair["report"])
            self.assertIn("- モジュール：{}".format(pair["module"]), report)
            self.assertIn("- 方法：{}".format(pair["method"]), report)
            self.assertEqual((pair["excluded"], pair["why"]), (None, None), run)

    def test_1_つの組に打ち直すと_その組の作業の置き場だけが作り直され_他の組の物は残る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        module(repo, "乙", derivation="- 段 1")
        run = repo.run("verify", "甲", "乙", "--method", "derivation", "numerical", "--json")
        self.assertEqual(run.code, 0, run)
        # 検証する人工知能が，全ての組の検証レポートを書いた後の見立て
        for pair in run.json["pairs"]:
            repo.write(pair["report"], "書いた検証レポート\n")
        before = repo.hashes("sfk/out/verify")
        again = repo.run("verify", "甲", "--method", "numerical", "--json")
        self.assertEqual(again.code, 0, again)
        (pair,) = again.json["pairs"]
        self.assertEqual(changed(before, repo.hashes("sfk/out/verify")), [pair["report"]])

    def test_同じ名前と同じ符号を_2_度書いても_組は_1_つ(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        run = repo.run("verify", "甲", "甲", "--method", "derivation", "derivation", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(prepared(run), [("甲", "derivation")], run)

    def test_人向けの出力は_全ての組の経路を言う(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pairs = repo.run("verify", "甲", "--method", "derivation", "numerical", "--json").json["pairs"]
        run = repo.run("verify", "甲", "--method", "derivation", "numerical")
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        for pair in pairs:
            for field in ("material", "report", "workspace"):
                self.assertIn(pair[field], run.stdout, run)


def workspaces(repo):
    """作業の置き場に在るファイルの一覧（出力先 `sfk/out` の下の `verify/`）"""
    return [path for path in repo.files() if path.startswith("sfk/out/verify/")]


class 当てはまらない組(unittest.TestCase):
    """外す 4 つの場合．どれも，同じ命令の他の組（`良`）は用意される"""

    def assert_excluded(self, repo, args, expected):
        """`verify <args> --json` が，`expected`（モジュール名，符号，理由の符号）の組だけを外す"""
        before = under_modules(repo)
        run = repo.run("verify", *(args + ("--json",)))
        self.assertEqual(run.code, 1, run)
        self.assertEqual(excluded(run), expected, run)
        for pair in run.json["pairs"]:
            if pair["prepared"]:
                self.assertIn(pair["report"], repo.files(), run)
                continue
            # 外した組は，理由の文を持ち，経路を持たない．作業の置き場も無い
            self.assertTrue(pair["why"], run)
            for field in ("fingerprint", "material", "report", "workspace"):
                self.assertIsNone(pair[field], run)
            inside = "sfk/out/verify/{}/{}/".format(pair["module"], pair["method"])
            self.assertEqual([path for path in repo.files() if path.startswith(inside)], [], run)
        self.assertEqual(changed(before, under_modules(repo)), [])
        return run

    def test_導出が_なし_のモジュールに_derivation_か_numerical(self):
        for method in ("derivation", "numerical"):
            with self.subTest(method=method):
                repo = Repo(self)
                module(repo, "甲", derivation="なし")
                module(repo, "良", derivation="- 段 1")
                run = self.assert_excluded(repo, ("甲", "良", "--method", method), [("甲", method, "derivation-none")])
                self.assertEqual(prepared(run), [("良", method)], run)

    def test_文献が_なし_か無いモジュールに_literature(self):
        for references in ("なし", None):
            with self.subTest(references=references):
                repo = with_bib(self)
                module(repo, "甲", derivation="- 段 1", references=references)
                module(repo, "良", derivation="- 段 1", references="- k")
                run = self.assert_excluded(
                    repo, ("甲", "良", "--method", "literature"), [("甲", "literature", "references-none")]
                )
                self.assertEqual(prepared(run), [("良", "literature")], run)

    def test_導出も文献も_なし_のモジュールは_既定の_literature_で外される(self):
        repo = Repo(self)
        module(repo, "甲", derivation="なし")
        module(repo, "良", derivation="- 段 1")
        run = self.assert_excluded(repo, ("甲", "良"), [("甲", "literature", "references-none")])
        self.assertEqual(prepared(run), [("良", "derivation")], run)

    def test_著者検証の節に_対象外の行が在るモジュール(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1", author="- 甲野, 対象外")
        module(repo, "良", derivation="- 段 1")
        run = self.assert_excluded(
            repo,
            ("甲", "良", "--method", "derivation", "numerical"),
            [("甲", "derivation", "not-applicable"), ("甲", "numerical", "not-applicable")],
        )
        self.assertEqual(prepared(run), [("良", "derivation"), ("良", "numerical")], run)

    def test_第三者検証の節の対象外の行では_外さない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1", third="- 乙川, 対象外")
        run = repo.run("verify", "甲", "--json")
        self.assertEqual((run.code, prepared(run)), (0, [("甲", "derivation")]), run)

    def test_検査の誤りが在るモジュール(self):
        repo = Repo(self)
        # 前提が，無いモジュールを参照している（検査の誤り）
        module(repo, "甲", premises="- `無い`", derivation="- 段 1")
        module(repo, "良", derivation="- 段 1")
        check = repo.run("check", "--json")
        self.assertEqual([r["module"] for r in check.json["results"] if r["severity"] == "error"], ["甲"], check)
        run = self.assert_excluded(repo, ("甲", "良"), [("甲", "derivation", "check-errors")])
        self.assertEqual(prepared(run), [("良", "derivation")], run)

    def test_警告だけのモジュールは_外さない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1", author="- 甲野, 知らない方法")
        check = repo.run("check", "--json")
        self.assertEqual((results(check, "error"), results(check, "warning")), ([], ["verification-method-unknown"]))
        run = repo.run("verify", "甲", "--json")
        self.assertEqual((run.code, prepared(run)), (0, [("甲", "derivation")]), run)

    def test_検査の誤りは_他の理由より先に言う(self):
        repo = Repo(self)
        module(repo, "甲", premises="- `無い`", derivation="なし", author="- 甲野, 対象外")
        run = repo.run("verify", "甲", "--method", "derivation", "--json")
        self.assertEqual((run.code, excluded(run)), (1, [("甲", "derivation", "check-errors")]), run)

    def test_全ての組が外された時も_終了コード_1_で_出力先に何も作らない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="なし")
        before = repo.files()
        run = repo.run("verify", "甲", "--method", "derivation", "--json")
        self.assertEqual((run.code, excluded(run)), (1, [("甲", "derivation", "derivation-none")]), run)
        self.assertEqual(repo.files(), before)

    def test_人向けの出力は_外した組と_理由の文を言う(self):
        repo = Repo(self)
        module(repo, "甲", derivation="なし")
        module(repo, "良", derivation="- 段 1")
        (why,) = [
            pair["why"]
            for pair in repo.run("verify", "甲", "良", "--method", "derivation", "--json").json["pairs"]
            if not pair["prepared"]
        ]
        run = repo.run("verify", "甲", "良", "--method", "derivation")
        self.assertEqual((run.code, run.stderr), (1, ""), run)
        self.assertIn(why, run.stdout, run)
        self.assertIn("derivation-none", run.stdout, run)


class 道具が動かなかった時(unittest.TestCase):
    def test_無いモジュール名は_終了コード_2_で_何も作らない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        before = repo.files()
        run = repo.run("verify", "甲", "無い", "他に無い", "--json")
        self.assertEqual(run.code, 2, run)
        self.assertEqual(run.json["unknown"], ["無い", "他に無い"], run)
        self.assertEqual(repo.files(), before)

    def test_知らない符号は_終了コード_2_で_何も作らない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        before = repo.files()
        for args in (("--method", "知らない"), ("--method", "derivation", "知らない"), ("--method",)):
            with self.subTest(args=args):
                run = repo.run("verify", "甲", *(args + ("--json",)))
                self.assertEqual(run.code, 2, run)
                self.assertIn("--method", run.json["reason"], run)
                # 引数の誤りの文は，日本語で言う（argparse の英語の文が，そのまま出ない）
                for english in ("argument", "expected", "invalid"):
                    self.assertNotIn(english, run.json["reason"], run)
                self.assertEqual(repo.files(), before)

    def test_モジュール名が無い時は_終了コード_2(self):
        repo = Repo(self)
        run = repo.run("verify", "--json")
        self.assertEqual(run.code, 2, run)
        self.assertIn("<モジュール>", run.json["reason"], run)


if __name__ == "__main__":
    unittest.main()
