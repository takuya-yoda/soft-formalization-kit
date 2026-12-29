"""方法ごとの記録：`record` が，符号ごとの語と名前で記録し，`numerical` の作業の置き場の物を移す

守る範囲：1（保つ接点．`--method` の符号，`--json` の欄，`verification/` に置く名前），2（確度の導き方．方法の語が当たる段），3（自動検証が書く範囲．`numerical` の物を移す先）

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


# 文献の PDF の見立て．道具は中身を読まないので，任意のバイトでよい
PDF = b"%PDF-1.4 stand-in"
# 文献の PDF を置く案内の文（人向けの出力）
GUIDE = "本文を読めなかった文献が在る時は，PDF を次の経路に置いて，検証し直してください"


def guided(run):
    """人向けの出力の，文献の PDF を置く案内の下に並んだ行の一覧（字下げを除く）．案内が無ければ `None`"""
    lines = run.stdout.splitlines()
    found = [at for at, line in enumerate(lines) if line.startswith(GUIDE)]
    if not found:
        return None
    (at,) = found
    rows = []
    for line in lines[at + 1 :]:
        if not line.startswith("  "):
            break
        rows.append(line.strip())
    return rows


class 文献の_PDF_を置く案内(unittest.TestCase):
    """文献との一致確認で，文献の PDF が無い文献が在る時にだけ，`no_pdf` と，人向けの案内が出る"""

    def prepared(self, method="literature", references="- k\n- memo", pdfs=("memo",), toml=None, **parts):
        """文献 `k`（`.bib` に在る）と `memo`（`.bib` に無い）を引くモジュール「甲」に `verify` を打ち，検証レポートを書く

        `pdfs` は，文献の PDF を置く名前．`parts` は，検証レポートの節
        """
        repo = with_bib(self)
        if toml is not None:
            repo.write("sfk.toml", toml)
        for name in pdfs:
            repo.write("refs/{}.pdf".format(name), PDF)
        module(repo, "甲", derivation="- 段 1", references=references)
        write_report(repo, prepare(self, repo, "甲", "--method", method), **parts)
        return repo

    def test_文献の_PDF_が無い文献が在ると_合格でも不合格でも_名前と置く経路が出る(self):
        for code, parts in ((0, {}), (1, {"unverified": "- 文献 k の本文を読めなかった"})):
            with self.subTest(code=code):
                run = record(self.prepared(**parts), "甲", "literature")
                self.assertEqual((run.code, run.json["passed"], run.json["no_pdf"]), (code, code == 0, ["k"]), run)
                run = self.prepared(**parts).run("record", "甲", "--method", "literature")
                self.assertEqual((run.code, run.stderr), (code, ""), run)
                (row,) = guided(run)
                self.assertRegex(row, r"(?<![\w/])k(?![\w/.])")
                self.assertIn("refs/k.pdf", row)
                self.assertNotIn("memo", "".join(guided(run)))

    def test_置く経路は_設定の_refs_に従う(self):
        # 既定の場所（`refs/`）に置いた PDF は，設定を変えた後は，文献の PDF ではない
        given = dict(toml='bib = "refs.bib"\nrefs = "papers/pdf"\n', references="- k", pdfs=("k",))
        run = record(self.prepared(**given), "甲", "literature")
        self.assertEqual((run.code, run.json["no_pdf"]), (0, ["k"]), run)
        run = self.prepared(**given).run("record", "甲", "--method", "literature")
        self.assertEqual([row.split("：")[-1] for row in guided(run)], ["papers/pdf/k.pdf"], run)

    def test_名前に_区切りの字が在る文献は_文献の_PDF_を持てないので_並べない(self):
        # 名前に `/` が在る文献は，文献の PDF を探さない（置いても引けない）．置く経路を案内しない
        repo = with_bib(self)
        repo.write("refs.bib", BIB + "@misc{a/b,\n  title = {仮の題 2},\n  url = {https://example.com/},\n}\n")
        module(repo, "甲", derivation="- 段 1", references="- a/b\n- k")
        write_report(repo, prepare(self, repo, "甲", "--method", "literature"))
        run = record(repo, "甲", "literature")
        self.assertEqual((run.code, run.json["no_pdf"]), (0, ["k"]), run)

    def test_全ての文献に文献の_PDF_が在る時と_他の方法の時は_空の一覧で_案内は出ない(self):
        for method, pdfs in (("literature", ("k", "memo")), ("derivation", ("memo",)), ("numerical", ("memo",))):
            with self.subTest(method=method):
                run = record(self.prepared(method=method, pdfs=pdfs), "甲", method)
                self.assertEqual((run.code, run.json["no_pdf"]), (0, []), run)
                run = self.prepared(method=method, pdfs=pdfs).run("record", "甲", "--method", method)
                self.assertEqual((run.code, guided(run)), (0, None), run)
                self.assertNotIn("PDF", run.stdout, run)


class サブコマンドの説明(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
