"""自動検証の合否：`record` が，検証レポートの節の中身から合否を導き，不合格と書式の誤りを伝える

守る範囲：3（合否の規則）と，1（保つ接点．`record` の終了コード，`--json` の欄，欠けの符号）

一時のリポジトリで，`verify` を打ち，出力が言う経路に検証レポートを手で書いてから，
`python3 sfk record <モジュール> --method derivation --json` を打って，終了コード，JSON，書かれたファイルだけを見る．
欠けの種類と，止まった理由は，符号（JSON の `defects` の `code` と，`problem`）で見分け，日本語の文には依らない．
通しの形の補助は `verifying.py` に在る．合格して記録する側は `test_record.py`
"""
import unittest

from sample import module
from support import Repo
from verifying import changed, prepare, record, report_text, under_modules, write_report

# 欠けの節を書く引数（`verifying.py` の `write_report`）→ 欠けの符号と，節の名前
DEFECTS = {
    "undefined": ("term-undefined", "未定義語"),
    "hidden": ("assumption-hidden", "隠れた仮定"),
    "failed": ("step-unreproduced", "再現できなかった段"),
    "unverified": ("matter-unverified", "確かめられなかった事"),
}


def prepared(case, **parts):
    """導出の在るモジュール「甲」に `verify` を打ち，`parts` の検証レポートを書く．`(repo, 組)` を返す"""
    repo = Repo(case)
    module(repo, "甲", derivation="- 段 1")
    pair = prepare(case, repo, "甲")
    write_report(repo, pair, **parts)
    return repo, pair


def defects(run):
    """`record --json` の欠けの一覧を，符号 → 項目の一覧 にする"""
    return {defect["code"]: defect["items"] for defect in run.json["defects"]}


class 欠けの在る検証レポート(unittest.TestCase):
    def test_欠けの節の_1_つだけが_なし_でないと_終了コード_1_で_その符号と項目が出る(self):
        for key, (code, title) in DEFECTS.items():
            with self.subTest(section=title):
                repo, _pair = prepared(self, **{key: "- 記号 $x$ の定義が無い\n- 段 2 から段 3 に届かない"})
                run = record(repo, "甲")
                self.assertEqual(run.code, 1, run)
                self.assertFalse(run.json["passed"], run)
                self.assertEqual(defects(run), {code: ["記号 $x$ の定義が無い", "段 2 から段 3 に届かない"]}, run)
                self.assertEqual([defect["section"] for defect in run.json["defects"]], [title], run)

    def test_複数の種類の欠けが在る時は_全ての種類が_節の順に出る(self):
        repo, _pair = prepared(self, unverified="- 積分の値", undefined="- 記号 $x$", failed="- 段 2", hidden="- 小角の近似")
        run = record(repo, "甲")
        self.assertEqual(run.code, 1, run)
        self.assertEqual(
            [(defect["code"], defect["items"]) for defect in run.json["defects"]],
            [
                ("term-undefined", ["記号 $x$"]),
                ("assumption-hidden", ["小角の近似"]),
                ("step-unreproduced", ["段 2"]),
                ("matter-unverified", ["積分の値"]),
            ],
            run,
        )

    def test_確かめた事が_なし_の検証レポートは_不合格になる(self):
        for checked in ("なし", "- なし"):
            with self.subTest(checked=checked):
                repo, _pair = prepared(self, checked=checked)
                run = record(repo, "甲")
                self.assertEqual((run.code, run.json["passed"]), (1, False), run)
                self.assertEqual(defects(run), {"check-absent": []}, run)

    def test_確かめた事が無く_欠けも在る時は_両方が出る(self):
        repo, _pair = prepared(self, checked="なし", hidden="- 小角の近似")
        run = record(repo, "甲")
        self.assertEqual(run.code, 1, run)
        self.assertEqual(defects(run), {"check-absent": [], "assumption-hidden": ["小角の近似"]}, run)

    def test_不合格の時は_モジュールの根の下が_1_バイトも変わらず_verification_も作られない(self):
        cases = [dict(undefined="- 記号 $x$"), dict(checked="なし"), dict(read="- modules/甲/note.md")]
        for parts in cases:
            with self.subTest(parts=parts):
                repo = Repo(self)
                module(repo, "乙")
                module(repo, "甲", premises="- `乙`", derivation="- 段 1", attachments="- ノート `note.md`")
                repo.write("modules/甲/note.md", "ノート\n")
                pair = prepare(self, repo, "甲")
                text = report_text(pair, **parts)
                repo.write(pair["report"], text)
                before = under_modules(repo)
                run = record(repo, "甲")
                self.assertEqual((run.code, run.json["row"]), (1, None), run)
                self.assertEqual(under_modules(repo), before)
                self.assertEqual([path for path in repo.files("modules") if "verification" in path], [])
                # 検証レポートは，作業の置き場に，書かれたまま残る
                self.assertEqual(run.json["report"], pair["report"], run)
                self.assertEqual(repo.read(pair["report"]), text)


class 節の読み方(unittest.TestCase):
    def test_箇条書きは_行頭の_ハイフンと空白で読み_字下げした続きの行は_前の項目に足す(self):
        repo, _pair = prepared(self, hidden="- 小角の近似を，\n  範囲を示さずに使っている\n\n- 摩擦を無視している")
        run = record(repo, "甲")
        self.assertEqual(
            defects(run), {"assumption-hidden": ["小角の近似を，\n範囲を示さずに使っている", "摩擦を無視している"]}, run
        )

    def test_なし_は_正本と同じ読み方をする(self):
        for none in ("なし", "- なし", "\nなし\n", "  なし  "):
            with self.subTest(none=none):
                repo, _pair = prepared(self, undefined=none, hidden=none, failed=none, unverified=none, reservations=none)
                run = record(repo, "甲")
                self.assertEqual((run.code, run.json["defects"], run.json["reservations"]), (0, [], []), run)

    def test_なし_の他の文は_箇条書きでなくても_欠けに数えて_そのまま出す(self):
        for body in ("なし．ただし記号 $x$ は怪しい", "記号 $x$ の定義が無い", "* 記号 $x$", "無し"):
            with self.subTest(body=body):
                repo, _pair = prepared(self, undefined=body)
                run = record(repo, "甲")
                self.assertEqual(run.code, 1, run)
                self.assertEqual(defects(run), {"term-undefined": [body]}, run)

    def test_確かめた事は_行頭の_ハイフンと空白の項目だけを数える(self):
        for body in ("導出を追った", "* 導出を追った", "-導出を追った"):
            with self.subTest(body=body):
                repo, _pair = prepared(self, checked=body)
                run = record(repo, "甲")
                self.assertEqual(run.code, 1, run)
                self.assertEqual(defects(run), {"check-absent": []}, run)

    def test_表に無い節が在る検証レポートも_読める(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        text = report_text(pair, reservations="- 精度は 3 桁")
        # 決まった節の間と，末尾に，他の節を足す．囲まれたコードの中の見出しは，節として読まない
        text = text.replace("## 未定義語", "## 途中の計算\n\n- $1 + 1 = 2$\n\n### 小見出し\n\n```markdown\n## 未定義語\n- 見出しではない\n```\n\n## 未定義語")
        text += "\n## 使った物\n\n- python3 3.9\n"
        repo.write(pair["report"], text)
        run = record(repo, "甲")
        self.assertEqual((run.code, run.json["passed"], run.json["defects"]), (0, True, []), run)
        self.assertEqual(run.json["reservations"], ["精度は 3 桁"], run)

    def test_表に無い節の中身は_合否に数えない(self):
        repo, pair = prepared(self)
        repo.write(pair["report"], repo.read(pair["report"]) + "\n## 気付いた事\n\n- 記号 $x$ は紛らわしい\n")
        self.assertEqual(record(repo, "甲").code, 0)


class 読んだファイル(unittest.TestCase):
    def test_読んでよい物の他の経路が在ると_不合格になり_その経路が出る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1", attachments="- ノート `note.md`")
        repo.write("modules/甲/note.md", "ノート\n")
        pair = prepare(self, repo, "甲")
        others = ["modules/甲/note.md", "modules/甲/甲.md", "sfk/out/verify/乙/derivation/material.md", "README.md"]
        write_report(repo, pair, read="\n".join("- " + path for path in [pair["material"]] + others))
        before = under_modules(repo)
        run = record(repo, "甲")
        self.assertEqual((run.code, run.json["passed"]), (1, False), run)
        self.assertEqual(defects(run), {"read-outside": others}, run)
        self.assertEqual(changed(before, under_modules(repo)), [])

    def test_検証の資料に載った画像は_合格を妨げない_載っていない画像は_読んでよい物の他(self):
        repo = Repo(self)
        for name in ("fig.png", "other.png"):
            repo.write("modules/甲/" + name, b"\x89PNG")
        module(repo, "甲", derivation="- 段 1", claim="主張 ![図](fig.png)", attachments="- 図 `fig.png` `other.png`")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair, read="- {}\n- modules/甲/fig.png".format(pair["material"]))
        run = record(repo, "甲")
        self.assertEqual((run.code, run.json["passed"], run.json["defects"]), (0, True, []), run)
        pair = prepare(self, repo, "甲")
        write_report(repo, pair, read="- {}\n- modules/甲/fig.png\n- modules/甲/other.png".format(pair["material"]))
        run = record(repo, "甲")
        self.assertEqual(run.code, 1, run)
        self.assertEqual(defects(run), {"read-outside": ["modules/甲/other.png"]}, run)

    def test_引いた文献の_PDF_は_合格を妨げない_引いていない_PDF_は_読んでよい物の他(self):
        # 文献の PDF の見立て（道具は中身を読まない）．`memo` は引いている物，`other` は引いていない物
        repo = Repo(self)
        for name in ("memo", "other"):
            repo.write("refs/{}.pdf".format(name), b"%PDF-1.4 stand-in")
        module(repo, "甲", derivation="- 段 1", references="- memo")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair, read="- {}\n- refs/memo.pdf".format(pair["material"]))
        run = record(repo, "甲")
        self.assertEqual((run.code, run.json["passed"], run.json["defects"]), (0, True, []), run)
        pair = prepare(self, repo, "甲")
        write_report(repo, pair, read="- {}\n- `refs/memo.pdf`\n- refs/other.pdf".format(pair["material"]))
        run = record(repo, "甲")
        self.assertEqual(run.code, 1, run)
        self.assertEqual(defects(run), {"read-outside": ["refs/other.pdf"]}, run)

    def test_経路は_囲んだバッククォートと_先頭の_ドット_を除いて読む(self):
        repo, pair = prepared(self)
        write_report(
            repo,
            pair,
            read="- `{0}`\n- ./{0}\n- <https://example.com/a>\n- https://example.com/b（要旨だけ）".format(pair["material"]),
        )
        self.assertEqual(record(repo, "甲").code, 0)

    def test_作業の置き場から外へ出る経路は_読んでよい物の他(self):
        repo, pair = prepared(self)
        escaping = pair["workspace"] + "/../../../../modules/甲/甲.md"
        beside = pair["workspace"] + "-old/material.md"
        write_report(repo, pair, read="- {}\n- {}\n- {}".format(pair["material"], escaping, beside))
        run = record(repo, "甲")
        self.assertEqual(run.code, 1, run)
        self.assertEqual(defects(run), {"read-outside": [escaping, beside]}, run)

    def test_経路でも_URL_でもない文は_読んでよい物の他に数える(self):
        repo, pair = prepared(self)
        write_report(repo, pair, read="- {}\n\n著者のノートも参考にした".format(pair["material"]))
        run = record(repo, "甲")
        self.assertEqual(run.code, 1, run)
        self.assertEqual(defects(run), {"read-outside": ["著者のノートも参考にした"]}, run)


class 留保(unittest.TestCase):
    def test_留保だけが_なし_でない検証レポートは_合格し_留保の項目が出る(self):
        repo, _pair = prepared(self, reservations="- 公式集の積分に頼った\n- 試した値は $0 < x < 1$ だけ")
        run = record(repo, "甲")
        self.assertEqual((run.code, run.json["passed"], run.json["defects"]), (0, True, []), run)
        self.assertEqual(run.json["reservations"], ["公式集の積分に頼った", "試した値は $0 < x < 1$ だけ"], run)
        self.assertIsNotNone(run.json["row"], run)

    def test_不合格の時も_留保が出る(self):
        repo, _pair = prepared(self, undefined="- 記号 $x$", reservations="- 精度は 3 桁")
        run = record(repo, "甲")
        self.assertEqual((run.code, run.json["reservations"]), (1, ["精度は 3 桁"]), run)
        self.assertEqual(defects(run), {"term-undefined": ["記号 $x$"]}, run)


# 検証レポートの節（「対象」の他）を書く引数 → 節の名前
TITLES = {
    "read": "読んだファイル",
    "checked": "確かめた事",
    "undefined": "未定義語",
    "hidden": "隠れた仮定",
    "failed": "再現できなかった段",
    "unverified": "確かめられなかった事",
    "reservations": "留保",
}


class 書式の誤り(unittest.TestCase):
    """検証レポートから合否を導けない時は，終了コード 2 で，理由と直し方を言い，何も書かない"""

    def assert_stopped(self, repo, pair, before, problem, *named):
        """`record` が，符号 `problem` で止まり，理由の文が `named` の語を全て含み，何も変わっていない"""
        run = record(repo, "甲")
        self.assertEqual(run.code, 2, run)
        self.assertEqual(run.json["problem"], problem, run)
        for word in named:
            self.assertIn(word, run.json["reason"], run)
        self.assertEqual(changed(before, under_modules(repo)), [])
        self.assertNotIn("passed", run.json, run)
        if pair is not None:
            self.assertIn(pair["report"], repo.files())
        return run

    def stopped(self, problem, *named, **parts):
        repo, pair = prepared(self, **parts)
        return self.assert_stopped(repo, pair, under_modules(repo), problem, *named)

    def test_検証レポートのファイルが無い(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        before = under_modules(repo)
        self.assert_stopped(repo, None, before, "report-missing", "python3 sfk verify 甲")
        pair = prepare(self, repo, "甲")
        repo.path(pair["report"]).unlink()
        self.assert_stopped(repo, None, before, "report-missing", pair["report"], "python3 sfk verify 甲")

    def test_節が_1_つ欠けている(self):
        for key, title in TITLES.items():
            with self.subTest(section=title):
                self.stopped("report-section-missing", "「{}」".format(title), **{key: None})
        with self.subTest(section="対象"):
            self.stopped("report-section-missing", "「対象」", subject=False)

    def test_欠けている節が複数の時は_全ての名前を言う(self):
        self.stopped("report-section-missing", "「隠れた仮定」", "「留保」", hidden=None, reservations=None)

    def test_節の中身が空(self):
        for key, title in TITLES.items():
            with self.subTest(section=title):
                self.stopped("report-section-empty", "「{}」".format(title), **{key: ""})

    def test_雛形のままの検証レポートは_書式の誤り(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        before = under_modules(repo)
        run = record(repo, "甲")
        self.assertEqual(run.code, 2, run)
        self.assertIn(pair["report"], run.json["reason"], run)
        self.assertEqual(changed(before, under_modules(repo)), [])

    def test_対象の指紋が違う(self):
        self.stopped("subject-mismatch", "0000000000000000", "python3 sfk verify 甲", fingerprint="0" * 16)

    def test_対象のモジュールか符号が違う(self):
        self.stopped("subject-mismatch", "「乙」", "python3 sfk verify 甲", module="乙")
        self.stopped("subject-mismatch", "「numerical」", "python3 sfk verify 甲", method="numerical")

    def test_検証者が空か_行を壊す字を含む(self):
        for who in ("", "甲野, 乙川", "甲野，乙川", "`甲野`", "甲野\n  乙川"):
            with self.subTest(who=who):
                self.stopped("verifier-unreadable", "「検証者」", who=who)

    def test_読んだファイルに絶対の経路が在る(self):
        for path in ("/srv/repo/modules/甲/甲.md", "~/notes/memo.md", "C:\\work\\memo.md", "`/tmp/x.md`", "file:///tmp/x.md"):
            with self.subTest(path=path):
                repo, pair = prepared(self)
                write_report(repo, pair, read="- {}\n- {}".format(pair["material"], path))
                self.assert_stopped(repo, pair, under_modules(repo), "path-absolute", path, "「読んだファイル」")

    def test_verify_の後に主張を書き換えると_verify_から打ち直す様に言う(self):
        repo, pair = prepared(self)
        module(repo, "甲", derivation="- 段 1", claim="書き換えた主張")
        self.assert_stopped(repo, pair, under_modules(repo), "subject-mismatch", "python3 sfk verify 甲")

    def test_資料が変わった時は_他の誤りより先に_verify_から打ち直す様に言う(self):
        # 節を埋め直させてから，打ち直しを言う事にならない様に
        repo, pair = prepared(self, hidden="", who="", read="- /tmp/x.md")
        module(repo, "甲", derivation="- 段 1", claim="書き換えた主張")
        self.assert_stopped(repo, pair, under_modules(repo), "subject-mismatch", "python3 sfk verify 甲")

    def test_書式の誤りは_欠けより先に見る(self):
        self.stopped("report-section-empty", "「留保」", undefined="- 記号 $x$", reservations="")


class 人向けの出力(unittest.TestCase):
    def test_不合格の時は_合否と_欠けの項目が_検証レポートの文のまま出る(self):
        repo, pair = prepared(
            self,
            read="- {}\n- modules/甲/note.md".format("sfk/out/verify/甲/derivation/material.md"),
            undefined="- 記号 $\\omega_0$ の定義が，前提にも上流にも無い\n  （主張の式 (2) で使っている）",
            hidden="- 小角の近似 $\\sin\\theta \\approx \\theta$ を，範囲を示さずに使っている",
            reservations="- 精度は 3 桁",
        )
        run = repo.run("record", "甲", "--method", "derivation")
        self.assertEqual((run.code, run.stderr), (1, ""), run)
        self.assertRegex(run.stdout, r"\A不合格：甲（derivation）")
        self.assertNotIn("合格：", run.stdout.replace("不合格：", ""), run)
        lines = run.stdout.splitlines()
        for wanted in (
            "  - modules/甲/note.md",
            "  - 記号 $\\omega_0$ の定義が，前提にも上流にも無い",
            "    （主張の式 (2) で使っている）",
            "  - 小角の近似 $\\sin\\theta \\approx \\theta$ を，範囲を示さずに使っている",
            "  - 精度は 3 桁",
        ):
            self.assertIn(wanted, lines, run)
        for title in ("未定義語", "隠れた仮定", "留保", "読んだファイル"):
            self.assertIn(title, run.stdout, run)
        # 欠けの無い節は，並べない
        for title in ("再現できなかった段", "確かめられなかった事"):
            self.assertNotIn(title, run.stdout, run)
        self.assertIn(pair["report"], run.stdout, run)
        self.assertTrue(run.stdout.endswith("\n") and not run.stdout.endswith("\n\n"), run)

    def test_確かめた事が無い時は_そう言う(self):
        repo, _pair = prepared(self, checked="なし")
        run = repo.run("record", "甲", "--method", "derivation")
        self.assertEqual(run.code, 1, run)
        self.assertRegex(run.stdout, r"\A不合格：甲（derivation）")
        self.assertIn("確かめた事", run.stdout, run)

    def test_合格の時は_合否と_書いた行と_留保が出る(self):
        repo, _pair = prepared(self, reservations="- 公式集の積分に頼った")
        run = repo.run("record", "甲", "--method", "derivation")
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        self.assertRegex(run.stdout, r"\A合格：甲（derivation）")
        lines = run.stdout.splitlines()
        self.assertIn("  - 公式集の積分に頼った", lines, run)
        (row,) = [line for line in repo.read("modules/甲/甲.md").splitlines() if line.startswith("- 甲野")]
        self.assertIn("  " + row, lines, run)

    def test_留保が無い合格では_留保を並べない(self):
        repo, _pair = prepared(self)
        run = repo.run("record", "甲", "--method", "derivation")
        self.assertEqual(run.code, 0, run)
        self.assertNotIn("留保", run.stdout, run)

    def test_書式の誤りは_標準エラーに_理由と_検証レポートの経路を言う(self):
        repo, pair = prepared(self, hidden=None)
        run = repo.run("record", "甲", "--method", "derivation")
        self.assertEqual((run.code, run.stdout), (2, ""), run)
        for word in ("「隠れた仮定」", pair["report"], "python3 sfk record 甲 --method derivation"):
            self.assertIn(word, run.stderr, run)


class サブコマンドの説明(unittest.TestCase):
    """`record --help` が言う事と，道具が実際に出す物が，食い違わない事"""

    def assert_named(self, usage, word):
        self.assertRegex(usage, r"(?<![A-Za-z_-]){}(?![A-Za-z_-])".format(word), word)

    def test_help_が_欠けの符号と_その欄を全て言う(self):
        repo, pair = prepared(
            self,
            read="- modules/甲/甲.md",
            checked="なし",
            undefined="- 記号",
            hidden="- 近似",
            failed="- 段 2",
            unverified="- 積分",
            reservations="- 精度",
        )
        run = record(repo, "甲")
        usage = repo.run("record", "--help").stdout
        self.assertEqual(len(run.json["defects"]), 6, run)
        for defect in run.json["defects"]:
            self.assert_named(usage, defect["code"])
            for field in defect:
                self.assert_named(usage, field)
        for field in set(run.json) - {"command", "version", "ok"}:
            self.assert_named(usage, field)

    def test_help_が_止まった理由の符号を全て言う(self):
        usage = Repo(self).run("record", "--help").stdout
        cases = [
            dict(hidden=None),
            dict(hidden=""),
            dict(fingerprint="0" * 16),
            dict(who=""),
            dict(date="12 月 23 日"),
            dict(read="- /tmp/x.md"),
        ]
        problems = set()
        for parts in cases:
            repo, pair = prepared(self, **parts)
            run = record(repo, "甲")
            self.assertEqual(run.code, 2, run)
            problems.add(run.json["problem"])
            repo.path(pair["report"]).unlink()
            problems.add(record(repo, "甲").json["problem"])
        self.assertEqual(len(problems), len(cases) + 1, problems)
        self.assert_named(usage, "problem")
        for problem in problems:
            self.assert_named(usage, problem)

    def test_help_が_合格の条件を_節ごとに言う(self):
        usage = Repo(self).run("record", "--help").stdout
        for title in TITLES.values():
            self.assertRegex(usage, r"(?m)^  {}\s+\S".format(title))
        self.assertIn("sfk/internal/verify/vreport.py", usage)


if __name__ == "__main__":
    unittest.main()
