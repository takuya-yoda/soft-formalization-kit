"""方法ごとの記録：`record` が，符号ごとの語と名前で記録し，`numerical` の作業の置き場の物を移す

一時のリポジトリで，`verify <モジュール> --method <符号>` を打ち，出力が言う経路に検証レポートを手で書いてから，
`python3 sfk record <モジュール> --method <符号> --json` を打って，終了コード，JSON，書かれたファイルだけを見る．
`derivation` の記録の細部は `test_record.py`，組の決め方は `test_verify_pairs.py`
"""
import os
import unittest

from sample import module, results
from support import Repo
from verifying import DATE, WHO, changed, prepare, record, section, stamp, under_modules, write_report

BIB = "@article{k,\n  title = {仮の題},\n  author = {Kouno, A.},\n  year = {2020},\n  doi = {10.0000/example},\n}\n"

# 検証する人工知能が，`numerical` の作業の置き場に書く物の見立て（作業の置き場からの相対の経路 → 中身）
SCRIPTS = {
    "check.py": "print(1 + 1)\n",
    "result.csv": "x,y\n1,2\n",
    "figures/plot.svg": "<svg/>\n",
}


def with_bib(case):
    """仮の文献 `k` を 1 つ持つ `.bib` を，設定で指したリポジトリ"""
    repo = Repo(case)
    repo.write("refs.bib", BIB)
    repo.write("sfk.toml", 'bib = "refs.bib"\n')
    return repo


def recorded(case, repo, name, method, files=None, **parts):
    """`verify` → 作業の置き場に `files` を書く → 検証レポートを書く → `record`．`record` の `Run` を返す

    `parts` は，検証レポートの節（`verifying.py` の `report_text` の引数）．省くと，合格の検証レポート
    """
    pair = prepare(case, repo, name, "--method", method)
    for path, content in (files or {}).items():
        repo.write("{}/{}".format(pair["workspace"], path), content)
    write_report(repo, pair, **parts)
    return record(repo, name, method)


def rows(repo, name):
    """正本の著者検証の節の，箇条書きの行の一覧"""
    return [line for line in section(repo, name, "著者検証").splitlines() if line.startswith("- ")]


def confidence(case, repo, name):
    """`check --json` の，モジュールの著者検証の確度．誤りと警告が無い事も確かめる"""
    run = repo.run("check", "--json")
    case.assertEqual((run.code, results(run, "error"), results(run, "warning")), (0, [], []), run)
    (entry,) = [entry for entry in run.json["modules"] if entry["name"] == name]
    return entry["confidence"]["author"]


class 符号ごとの語と名前(unittest.TestCase):
    def test_numerical_は_数値実験の語で書かれ_確度が数値実験の段になる(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        run = recorded(self, repo, "甲", "numerical")
        self.assertEqual(run.code, 0, run)
        row = "- {}, 数値実験（レポート `verification/{}_numerical.md`）, {}, {}".format(
            WHO, DATE, DATE, stamp(self, repo, "甲")
        )
        self.assertEqual((run.json["row"], rows(repo, "甲")), (row, [row]), run)
        self.assertEqual(confidence(self, repo, "甲"), "数値実験")

    def test_literature_は_文献との一致確認の語で書かれ_その段になる(self):
        repo = with_bib(self)
        module(repo, "甲", derivation="なし", references="- k")
        run = recorded(self, repo, "甲", "literature")
        self.assertEqual(run.code, 0, run)
        row = "- {}, 文献との一致確認（レポート `verification/{}_literature.md`）, {}, {}".format(
            WHO, DATE, DATE, stamp(self, repo, "甲")
        )
        self.assertEqual((run.json["row"], rows(repo, "甲")), (row, [row]), run)
        self.assertEqual(confidence(self, repo, "甲"), "手計算・文献との一致確認")

    def test_検証レポートの名前は_符号ごとに決まる(self):
        for method in ("derivation", "numerical", "literature"):
            with self.subTest(method=method):
                repo = with_bib(self)
                module(repo, "甲", derivation="- 段 1", references="- k")
                before = under_modules(repo)
                run = recorded(self, repo, "甲", method)
                self.assertEqual(run.code, 0, run)
                placed = "modules/甲/verification/{}_{}.md".format(DATE, method)
                self.assertEqual(run.json["report"], placed, run)
                self.assertEqual(changed(before, under_modules(repo)), sorted(["modules/甲/甲.md", placed]))

    def test_derivation_と_numerical_の両方を記録すると_行が_2_つ並び_確度は高い方の段になる(self):
        for first, second in (("derivation", "numerical"), ("numerical", "derivation")):
            with self.subTest(first=first):
                repo = Repo(self)
                module(repo, "甲", derivation="- 段 1")
                for method in (first, second):
                    self.assertEqual(recorded(self, repo, "甲", method).code, 0)
                words = {"derivation": "手計算", "numerical": "数値実験"}
                self.assertEqual(
                    [row.split(", ")[1].split("（")[0] for row in rows(repo, "甲")], [words[first], words[second]]
                )
                self.assertEqual(confidence(self, repo, "甲"), "手計算・文献との一致確認")


class 数値実験の物を移す(unittest.TestCase):
    FOLDER = "modules/甲/verification/{}_numerical".format(DATE)

    def test_合格で_スクリプトと結果が_検証レポートと同じ名前のフォルダに移る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        before = under_modules(repo)
        run = recorded(self, repo, "甲", "numerical", files=SCRIPTS)
        self.assertEqual(run.code, 0, run)
        moved = sorted("{}/{}".format(self.FOLDER, path) for path in SCRIPTS)
        # モジュールの根の下で変わるのは，正本，検証レポート，移した物だけ
        self.assertEqual(
            changed(before, under_modules(repo)), sorted(["modules/甲/甲.md", self.FOLDER + ".md"] + moved)
        )
        for path, content in SCRIPTS.items():
            self.assertEqual(repo.read("{}/{}".format(self.FOLDER, path)), content)
        self.assertEqual(run.json["moved"], moved, run)
        # 移した元は，作業の置き場に残らない（合格の後に，その組の作業の置き場が消える）
        self.assertFalse(repo.path("sfk/out/verify/甲/numerical").exists(), repo.files("sfk/out"))

    def test_検証の資料と検証レポートは_フォルダに入らない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        recorded(self, repo, "甲", "numerical", files=SCRIPTS)
        inside = [path[len(self.FOLDER) + 1 :] for path in repo.files("modules") if path.startswith(self.FOLDER + "/")]
        self.assertEqual(sorted(inside), sorted(SCRIPTS))

    def test_正本の添付の節は変わらず_添付の節に書かれていないファイルにも出ない(self):
        repo = Repo(self)
        repo.write("modules/甲/note.md", "ノート\n")
        module(repo, "甲", derivation="- 段 1", attachments="- `note.md`：著者のノート")
        run = recorded(self, repo, "甲", "numerical", files=SCRIPTS)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(section(repo, "甲", "添付"), "- `note.md`：著者のノート")
        check = repo.run("check", "--json")
        self.assertEqual((check.code, check.json["unlisted"]), (0, []), check)
        self.assertEqual((results(check, "error"), results(check, "warning")), ([], []), check)

    def test_人向けの出力は_移した物を言う(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲", "--method", "numerical")
        repo.write(pair["workspace"] + "/check.py", SCRIPTS["check.py"])
        write_report(repo, pair)
        run = repo.run("record", "甲", "--method", "numerical")
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        self.assertIn(self.FOLDER + "/check.py", run.stdout, run)

    def test_作業の置き場に他の物が無ければ_フォルダを作らない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        run = recorded(self, repo, "甲", "numerical")
        self.assertEqual((run.code, run.json["moved"]), (0, []), run)
        self.assertEqual(sorted(repo.files("modules")), ["modules/甲/verification/{}_numerical.md".format(DATE), "modules/甲/甲.md"])

    def test_翻訳済みのコードの控えは_移さない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        files = dict(SCRIPTS)
        files["__pycache__/helper.cpython-39.pyc"] = b"\x00"
        files["helper.pyc"] = b"\x00"
        run = recorded(self, repo, "甲", "numerical", files=files)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["moved"], sorted("{}/{}".format(self.FOLDER, path) for path in SCRIPTS), run)

    def test_リンクは_移さない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        repo.write("outside.txt", "作業の置き場の外の物\n")
        pair = prepare(self, repo, "甲", "--method", "numerical")
        repo.write(pair["workspace"] + "/check.py", SCRIPTS["check.py"])
        try:
            os.symlink(str(repo.path("outside.txt")), str(repo.path(pair["workspace"] + "/link.txt")))
        except (OSError, NotImplementedError):
            self.skipTest("リンクを作れない")
        write_report(repo, pair)
        run = record(repo, "甲", "numerical")
        self.assertEqual((run.code, run.json["moved"]), (0, [self.FOLDER + "/check.py"]), run)
        self.assertEqual(
            sorted(repo.files("modules")), sorted(["modules/甲/甲.md", self.FOLDER + ".md", self.FOLDER + "/check.py"])
        )

    def test_不合格では_スクリプトは作業の置き場に残り_モジュールの根の下は変わらない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲", "--method", "numerical")
        for path, content in SCRIPTS.items():
            repo.write("{}/{}".format(pair["workspace"], path), content)
        write_report(repo, pair, failed="- 数値が主張と食い違う")
        before, work = under_modules(repo), repo.hashes(pair["workspace"])
        run = record(repo, "甲", "numerical")
        self.assertEqual((run.code, run.json["passed"], run.json["moved"]), (1, False, []), run)
        self.assertEqual(changed(before, under_modules(repo)), [])
        self.assertEqual(repo.hashes(pair["workspace"]), work)

    def test_derivation_と_literature_では_作業の置き場の他の物を移さない(self):
        for method in ("derivation", "literature"):
            with self.subTest(method=method):
                repo = with_bib(self)
                module(repo, "甲", derivation="- 段 1", references="- k")
                run = recorded(self, repo, "甲", method, files={"memo.txt": "途中の計算\n"})
                self.assertEqual((run.code, run.json["moved"]), (0, []), run)
                self.assertEqual(
                    sorted(repo.files("modules")),
                    ["modules/甲/verification/{}_{}.md".format(DATE, method), "modules/甲/甲.md"],
                )

    def test_同じ名前のフォルダが既に在る時は_中の物と混ぜずに_番号を足した名前に置く(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        repo.write(self.FOLDER + "/old.py", "先に在った物\n")
        before = under_modules(repo)
        run = recorded(self, repo, "甲", "numerical", files=SCRIPTS)
        self.assertEqual(run.code, 0, run)
        moved = sorted("{}_2/{}".format(self.FOLDER, path) for path in SCRIPTS)
        self.assertEqual((run.json["report"], run.json["moved"]), (self.FOLDER + "_2.md", moved), run)
        # 先に在ったフォルダの中は，変わらない
        self.assertEqual(
            changed(before, under_modules(repo)), sorted(["modules/甲/甲.md", self.FOLDER + "_2.md"] + moved)
        )


class サブコマンドの説明(unittest.TestCase):
    COMMON = {"command", "version", "ok", "reason"}

    def assert_help_names_fields(self, repo, name, run):
        """`run`（`--json` を付けて打った結果）の欄の全てを，そのサブコマンドの `--help` が言う"""
        usage = repo.run(name, "--help").stdout
        fields = set(run.json) - self.COMMON
        for entry in run.json.get("pairs", []):
            fields |= set(entry)
        self.assertTrue(fields, run)
        for field in sorted(fields):
            self.assertRegex(usage, r"(?<![A-Za-z_]){}(?![A-Za-z_])".format(field), (name, field))

    def test_help_が_方法の符号の一覧を言う(self):
        repo = Repo(self)
        for name in ("verify", "record"):
            usage = repo.run(name, "--help").stdout
            for method, word in (("derivation", "手計算"), ("numerical", "数値実験"), ("literature", "文献との一致確認")):
                self.assertRegex(usage, r"(?m)^  {}\s+{}".format(method, word), name)

    def test_verify_の_help_が_外す理由の符号と_終了コード_1_の意味を言う(self):
        usage = Repo(self).run("verify", "--help").stdout
        for reason in ("check-errors", "not-applicable", "derivation-none", "references-none"):
            self.assertRegex(usage, r"(?m)^  {}\s+\S".format(reason))
        self.assertRegex(usage, r"(?m)^  1  外した組が在る")

    def test_help_が_json_の欄を全て言う(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        module(repo, "乙", derivation="なし")
        run = repo.run("verify", "甲", "乙", "--method", "numerical", "--json")
        self.assertEqual(run.code, 1, run)
        self.assert_help_names_fields(repo, "verify", run)
        pair = run.json["pairs"][0]
        repo.write(pair["workspace"] + "/check.py", SCRIPTS["check.py"])
        write_report(repo, pair)
        self.assert_help_names_fields(repo, "record", record(repo, "甲", "numerical"))


if __name__ == "__main__":
    unittest.main()
