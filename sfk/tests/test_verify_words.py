"""設定の `[verify]`：自動検証が，検証の行に書く方法の語

一時のリポジトリに `sfk.toml` を書き，`config` `verify` `record` `check` を打って，終了コード，
標準出力の JSON，書かれたファイルだけを見る．通しの形の補助は `verifying.py` に在る．

`record` を通す場面は，主に方法の符号 `derivation` で書く．他の符号（`numerical` `literature`）は，設定の読みと
表示の他に，変えた語が行に出る事と，語が方法に当たらない時に止まる事を，1 件ずつ通す（既定の語が行に出る事は
`test_record_methods.py`）．組が複数の時（モジュール × 符号）の止まり方も，ここで見る
"""
import re
import unittest

from sample import module, results
from support import Repo
from verifying import DATE, WHO, passed, prepare, record, section, stamp, under_modules, write_report

# 既定の語．方法の符号 → 検証の行に書く方法の語
WORDS = {"derivation": "手計算", "numerical": "数値実験", "literature": "文献との一致確認"}

# 仮の文献 `k` を 1 つ持つ `.bib`．`literature` の組は，文献を引くモジュールにだけ用意される
BIB = "@article{k,\n  title = {仮の題},\n  author = {Kouno, A.},\n  year = {2020},\n  doi = {10.0000/example},\n}\n"


def words(case, repo):
    """今効いている `[verify]`（`config --json` の `config` の `verify`）"""
    run = repo.run("config", "--json")
    case.assertEqual(run.code, 0, run)
    return run.json["config"]["verify"]


def through(case, repo, name, code):
    """`verify <モジュール> --method <符号>` → 合格の検証レポート → `record`．`record` の `Run` を返す"""
    pair = prepare(case, repo, name, "--method", code)
    write_report(repo, pair)
    return record(repo, name, code)


def author_level(case, repo, name):
    """`check --json` の，モジュールの著者検証の確度．誤りと警告が無い事も確かめる"""
    checked = repo.run("check", "--json")
    case.assertEqual((checked.code, results(checked, "error"), results(checked, "warning")), (0, [], []), checked)
    (entry,) = [entry for entry in checked.json["modules"] if entry["name"] == name]
    return entry["confidence"]["author"]


class 語の既定と上書き(unittest.TestCase):
    def test_sfk_toml_が無い時は_既定の語になる(self):
        self.assertEqual(words(self, Repo(self)), WORDS)

    def test_1_つだけ書くと_その符号の語だけが変わる(self):
        for code in WORDS:
            with self.subTest(code=code):
                repo = Repo(self)
                repo.write("sfk.toml", '[verify]\n{} = "自分の語"\n'.format(code))
                self.assertEqual(words(self, repo), dict(WORDS, **{code: "自分の語"}))

    def test_全てを書くと_全ての語が変わる(self):
        repo = Repo(self)
        repo.write("sfk.toml", '[verify]\nliterature = "照合"\nderivation = "検算"\nnumerical = "試算"\n')
        self.assertEqual(words(self, repo), {"derivation": "検算", "numerical": "試算", "literature": "照合"})

    def test_空の_verify_は_既定の語のまま(self):
        repo = Repo(self)
        repo.write("sfk.toml", "[verify]\n")
        self.assertEqual(words(self, repo), WORDS)

    def test_書式の版は_1_のまま(self):
        repo = Repo(self)
        repo.write("sfk.toml", 'format = 1\n\n[verify]\nderivation = "検算"\n')
        run = repo.run("config", "--json")
        self.assertEqual((run.code, run.json["config"]["format"]), (0, 1), run)


class 語の誤り(unittest.TestCase):
    def test_設定の誤りは_終了コード_2_で止まり_文が項目を名指す(self):
        # （sfk.toml の中身，--json の item の欄，文に出る語）
        cases = [
            # 知らない符号
            ('[verify]\nproof = "証明"\n', "verify.proof", ["verify", "proof"]),
            ('[verify]\nderivation = "検算"\n"手計算" = "検算"\n', "verify.手計算", ["verify", "手計算"]),
            # 文字列でない値
            ("[verify]\nderivation = 1\n", "verify.derivation", ["verify", "derivation"]),
            ("[verify]\nnumerical = true\n", "verify.numerical", ["verify", "numerical"]),
            ('[verify]\nliterature = ["照合"]\n', "verify.literature", ["verify", "literature"]),
            ('[verify.derivation]\nname = "検算"\n', "verify.derivation", ["verify", "derivation"]),
            # 空の文字列（空白だけを含む）
            ('[verify]\nderivation = ""\n', "verify.derivation", ["verify", "derivation"]),
            ('[verify]\nliterature = "  "\n', "verify.literature", ["verify", "literature"]),
            # 表でない
            ('verify = "検算"\n', "verify", ["verify"]),
            ('[[verify]]\nderivation = "検算"\n', "verify", ["verify"]),
            # 検証の行を壊す字（改行，バッククォート）
            ('[verify]\nderivation = "検算\\nの続き"\n', "verify.derivation", ["verify", "derivation"]),
            ('[verify]\nnumerical = "`試算`"\n', "verify.numerical", ["verify", "numerical"]),
        ]
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        for toml, item, mentioned in cases:
            with self.subTest(toml=toml):
                repo.write("sfk.toml", toml)
                run = repo.run("config", "--json")
                self.assertEqual(run.code, 2, run)
                self.assertEqual((run.json["ok"], run.json["item"]), (False, item), run)
                for word in mentioned + ["sfk.toml"]:
                    self.assertIn(word, run.json["reason"], run)
                # 設定の誤りなので，設定を読む他のサブコマンドも，同じ項目で止まる
                for name in ("check", "verify"):
                    other = repo.run(*([name] + (["甲"] if name == "verify" else []) + ["--json"]))
                    self.assertEqual((other.code, other.json["item"]), (2, item), other)


class 語の表示(unittest.TestCase):
    def roundtrip(self, repo):
        """`config` の表示を `sfk.toml` に保存して読み直し，前後の設定（`config --json` の `config`）を返す"""
        before = repo.run("config", "--json")
        self.assertEqual(before.code, 0, before)
        shown = repo.run("config")
        self.assertEqual((shown.code, shown.stderr), (0, ""), shown)
        repo.write("sfk.toml", shown.stdout)
        after = repo.run("config", "--json")
        self.assertEqual(after.code, 0, after)
        return before.json["config"], after.json["config"]

    def test_表示に_verify_が_説明の注釈と共に出る(self):
        repo = Repo(self)
        repo.write("sfk.toml", '[verify]\nnumerical = "試算"\n')
        lines = repo.run("config").stdout.splitlines()
        at = lines.index("[verify]")
        # 表の直前の行が，説明の注釈
        self.assertRegex(lines[at - 1], r"^# .*自動検証", lines)
        # 書いていない符号も，今効いている語（既定）が出る
        self.assertEqual(
            lines[at + 1 : at + 4],
            ['derivation = "手計算"', 'numerical = "試算"', 'literature = "文献との一致確認"'],
        )

    def test_表示を保存して読み直すと_同じ設定になる(self):
        cases = {
            "既定": None,
            "1 つだけ": '[verify]\nliterature = "照合"\n',
            "全て": '[verify]\nderivation = "検算"\nnumerical = "試算"\nliterature = "照合"\n',
            "書き方の難しい語": '[verify]\nderivation = \'検算 "A" \\ # = [x], その 2\'\n',
            "方法が空": 'method = []\n\n[verify]\nderivation = "検算"\n',
            "マクロと共に": '[verify]\nderivation = "検算"\n\n[macros]\n\'\\RR\' = \'\\mathbb{R}\'\n',
        }
        for name, toml in cases.items():
            with self.subTest(case=name):
                repo = Repo(self)
                if toml is not None:
                    repo.write("sfk.toml", toml)
                before, after = self.roundtrip(repo)
                self.assertEqual(before, after)
                self.assertEqual(sorted(after["verify"]), sorted(WORDS))
        self.assertEqual(after["verify"]["derivation"], "検算")
        self.assertEqual(after["macros"]["\\RR"], "\\mathbb{R}")

    def test_config_の_help_が_verify_の書き方を言う(self):
        usage = Repo(self).run("config", "--help")
        self.assertEqual(usage.code, 0, usage)
        self.assertIn("[verify]", usage.stdout)
        # 符号の全てと，既定の語を，そのまま写せる形で言う
        for code, word in WORDS.items():
            self.assertIn('{} = "{}"'.format(code, word), usage.stdout)
        # 語が方法に当たらない時にどうなるかと，直す所を言う
        self.assertIn("[[method]]", usage.stdout)


# 方法の一覧を，既定の語（手計算，数値実験，文献との一致確認）のどれも含まない物に置き換えた設定．
# 段は既定のまま．v1.0 の利用者が，方法の名前を自分の言葉に変えた場面
OWN_METHODS = """
[[method]]
name = "検算"
level = "数値実験"

[[method]]
name = "査読"
level = "手計算・文献との一致確認"
"""


class 行に書く語(unittest.TestCase):
    def test_変えた語が行に出て_その語が当たる段が確度になる(self):
        repo = Repo(self)
        repo.write("sfk.toml", OWN_METHODS + '\n[verify]\nderivation = "検算で確かめた"\n')
        module(repo, "甲", derivation="- 段 1")
        run = passed(self, repo, "甲")
        row = "- {}, 検算で確かめた（レポート `verification/{}_derivation.md`）, {}, {}".format(
            WHO, DATE, DATE, stamp(self, repo, "甲")
        )
        self.assertEqual(run.json["row"], row, run)
        self.assertEqual(section(repo, "甲", "著者検証"), row)
        checked = repo.run("check", "--json")
        self.assertEqual(checked.code, 0, checked)
        self.assertEqual((results(checked, "error"), results(checked, "warning")), ([], []), checked)
        (entry,) = checked.json["modules"]
        self.assertEqual(entry["confidence"]["author"], "数値実験", checked)

    def test_numerical_の変えた語が行に出て_その語が当たる段が確度になる(self):
        repo = Repo(self)
        # 既定の語（数値実験）の段とは別の段に当たる語にする．段は，符号ではなく，行に書いた語で決まる
        repo.write("sfk.toml", OWN_METHODS + '\n[verify]\nnumerical = "査読を兼ねた試算"\n')
        module(repo, "甲", derivation="- 段 1")
        run = through(self, repo, "甲", "numerical")
        self.assertEqual(run.code, 0, run)
        row = "- {}, 査読を兼ねた試算（レポート `verification/{}_numerical.md`）, {}, {}".format(
            WHO, DATE, DATE, stamp(self, repo, "甲")
        )
        self.assertEqual(run.json["row"], row, run)
        self.assertEqual(section(repo, "甲", "著者検証"), row)
        self.assertEqual(author_level(self, repo, "甲"), "手計算・文献との一致確認")

    def test_literature_の変えた語が行に出て_その語が当たる段が確度になる(self):
        repo = Repo(self)
        repo.write("refs.bib", BIB)
        # 既定の語（文献との一致確認）の段とは別の段に当たる語にする
        repo.write("sfk.toml", 'bib = "refs.bib"\n' + OWN_METHODS + '\n[verify]\nliterature = "文献での検算"\n')
        module(repo, "甲", references="- k")
        run = through(self, repo, "甲", "literature")
        self.assertEqual(run.code, 0, run)
        row = "- {}, 文献での検算（レポート `verification/{}_literature.md`）, {}, {}".format(
            WHO, DATE, DATE, stamp(self, repo, "甲")
        )
        self.assertEqual(run.json["row"], row, run)
        self.assertEqual(section(repo, "甲", "著者検証"), row)
        self.assertEqual(author_level(self, repo, "甲"), "数値実験")

    def test_verify_を書かなければ_既定の語が行に出る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        run = passed(self, repo, "甲")
        self.assertIn(", 手計算（レポート ", run.json["row"], run)

    def test_他の符号の語だけを変えても_行の語は変わらない(self):
        repo = Repo(self)
        repo.write("sfk.toml", '[verify]\nnumerical = "試算"\nliterature = "照合"\n')
        module(repo, "甲", derivation="- 段 1")
        run = passed(self, repo, "甲")
        self.assertIn(", 手計算（レポート ", run.json["row"], run)


class 語が方法に当たらない時(unittest.TestCase):
    """行に書く語が，設定の方法のどれにも当たらないと，書かれた行は最も低い段になる．書く前に止まる"""

    # （場面，sfk.toml の中身）
    CASES = (
        ("方法を置き換えて verify を書いていない", OWN_METHODS),
        ("語を，方法に無い言葉に変えた", '[verify]\nderivation = "目で追った"\n'),
        ("方法が 1 つも無い", "method = []\n"),
    )

    def assert_says_how_to_fix(self, run, code="derivation"):
        """止まった理由が，符号を名指し，設定の直す所（`[verify]` と `[[method]]`）を言う"""
        self.assertEqual((run.json["ok"], run.json["item"]), (False, "verify.{}".format(code)), run)
        for word in ("sfk.toml", "[verify]", code, "[[method]]"):
            self.assertIn(word, run.json["reason"], run)

    def test_verify_は_その符号の組を用意せずに_終了コード_2_で止まる(self):
        for case, toml in self.CASES:
            with self.subTest(case=case):
                repo = Repo(self)
                repo.write("sfk.toml", toml)
                module(repo, "甲", derivation="- 段 1")
                before = repo.hashes()
                run = repo.run("verify", "甲", "--json")
                self.assertEqual(run.code, 2, run)
                self.assert_says_how_to_fix(run)
                self.assertNotIn("pairs", run.json, run)
                # 作業の置き場も，他の何も，作られていない
                self.assertEqual(repo.hashes(), before)
                # 人向けには，理由の文だけが標準エラーに出る
                human = repo.run("verify", "甲")
                self.assertEqual((human.code, human.stdout), (2, ""), human)
                self.assertIn("[verify]", human.stderr, human)

    def test_record_も_終了コード_2_で止まり_モジュールの根の下は変わらない(self):
        for case, toml in self.CASES:
            with self.subTest(case=case):
                repo = Repo(self)
                module(repo, "甲", derivation="- 段 1")
                # 用意と，合格の検証レポートは，語が当たる設定の内に済ませる．その後で設定を変える
                pair = prepare(self, repo, "甲")
                write_report(repo, pair)
                repo.write("sfk.toml", toml)
                before = repo.hashes()
                run = record(repo, "甲")
                self.assertEqual(run.code, 2, run)
                self.assert_says_how_to_fix(run)
                self.assertEqual(repo.hashes(), before)
                self.assertEqual(section(repo, "甲", "著者検証"), "未検証")

    def test_record_は_合格でない検証レポートでも_同じに止まる(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair, undefined="- 記号 $x$ の定義が無い")
        repo.write("sfk.toml", OWN_METHODS)
        run = record(repo, "甲")
        self.assertEqual(run.code, 2, run)
        self.assert_says_how_to_fix(run)

    def test_numerical_と_literature_でも_verify_と_record_は_何も書かずに止まる(self):
        for code in ("numerical", "literature"):
            with self.subTest(code=code):
                repo = Repo(self)
                repo.write("refs.bib", BIB)
                repo.write("sfk.toml", 'bib = "refs.bib"\n')
                module(repo, "甲", derivation="- 段 1", references="- k")
                # 用意と，合格の検証レポートは，語が当たる設定の内に済ませる．その後で，その符号の語を変える
                pair = prepare(self, repo, "甲", "--method", code)
                write_report(repo, pair)
                # 検証する人工知能が作業の置き場に書いた物（出力先の一覧には，未だ載っていない）
                repo.write(pair["workspace"] + "/check.py", "print(1 + 1)\n")
                repo.write("sfk.toml", 'bib = "refs.bib"\n\n[verify]\n{} = "目で追った"\n'.format(code))
                before = repo.hashes()
                run = record(repo, "甲", code)
                self.assertEqual(run.code, 2, run)
                self.assert_says_how_to_fix(run, code)
                # 検証レポートを読めずに止まったのではないので，`problem` の欄は無い（設定の項目 `item` で言う）
                self.assertNotIn("problem", run.json, run)
                # モジュールの根の下も，作業の置き場も，出力先の一覧も，変わらない
                self.assertEqual(repo.hashes(), before)
                self.assertEqual(section(repo, "甲", "著者検証"), "未検証")
                again = repo.run("verify", "甲", "--method", code, "--json")
                self.assertEqual(again.code, 2, again)
                self.assert_says_how_to_fix(again, code)
                self.assertNotIn("pairs", again.json, again)
                self.assertEqual(repo.hashes(), before)

    def test_verify_は_用意する組に_語が当たらない符号が_1_つでも在れば_どの組も用意しない(self):
        repo = Repo(self)
        repo.write("sfk.toml", '[verify]\nnumerical = "目で追った"\n')
        module(repo, "甲", derivation="- 段 1")
        module(repo, "乙", derivation="- 段 1")
        before = repo.hashes()
        run = repo.run("verify", "甲", "乙", "--method", "derivation", "numerical", "--json")
        self.assertEqual(run.code, 2, run)
        self.assert_says_how_to_fix(run, "numerical")
        self.assertNotIn("pairs", run.json, run)
        # 語が当たる符号（derivation）の組の作業の置き場も，作られていない
        self.assertEqual(repo.hashes(), before)
        # 語が当たる符号だけを名指せば，用意される
        only = repo.run("verify", "甲", "乙", "--method", "derivation", "--json")
        self.assertEqual((only.code, [pair["prepared"] for pair in only.json["pairs"]]), (0, [True, True]), only)

    def test_verify_は_外した組の符号の語を確かめない(self):
        repo = Repo(self)
        repo.write("sfk.toml", '[verify]\nliterature = "聞いた"\n')
        # 文献の節が無いので，literature の組は外される．その符号の語では，行を書かない
        module(repo, "甲", derivation="- 段 1")
        run = repo.run("verify", "甲", "--method", "derivation", "literature", "--json")
        self.assertEqual(run.code, 1, run)
        prepared = {pair["method"]: pair["prepared"] for pair in run.json["pairs"]}
        self.assertEqual(prepared, {"derivation": True, "literature": False}, run)

    def test_直し方の通りに_verify_の語を変えると_通る(self):
        repo = Repo(self)
        repo.write("sfk.toml", OWN_METHODS + '\n[verify]\nderivation = "査読"\n')
        module(repo, "甲", derivation="- 段 1")
        run = passed(self, repo, "甲")
        self.assertIn(", 査読（レポート ", run.json["row"], run)

    def test_直し方の通りに_method_に足すと_通る(self):
        repo = Repo(self)
        repo.write("sfk.toml", OWN_METHODS + '\n[[method]]\nname = "手計算"\nlevel = "数値実験"\n')
        module(repo, "甲", derivation="- 段 1")
        run = passed(self, repo, "甲")
        self.assertIn(", 手計算（レポート ", run.json["row"], run)
        checked = repo.run("check", "--json")
        self.assertEqual(checked.json["modules"][0]["confidence"]["author"], "数値実験", checked)

    def test_使わない符号の語が当たらなくても_止まらない(self):
        repo = Repo(self)
        repo.write("sfk.toml", '[verify]\nnumerical = "目で追った"\nliterature = "聞いた"\n')
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲")

    def test_語は_方法の名前を含めば当たる(self):
        repo = Repo(self)
        repo.write("sfk.toml", '[verify]\nderivation = "人工知能による手計算の追試"\n')
        module(repo, "甲", derivation="- 段 1")
        run = passed(self, repo, "甲")
        self.assertIn(", 人工知能による手計算の追試（レポート ", run.json["row"], run)
        checked = repo.run("check", "--json")
        self.assertEqual(results(checked, "warning"), [], checked)
        self.assertEqual(checked.json["modules"][0]["confidence"]["author"], "手計算・文献との一致確認", checked)


class 設定を読むだけのサブコマンド(unittest.TestCase):
    def test_方法を置き換えて_verify_を書いていない設定で_check_graph_stamp_config_は止まらない(self):
        repo = Repo(self)
        repo.write("sfk.toml", OWN_METHODS)
        module(repo, "甲", author="- 甲野, 検算, 2026-12-18")
        module(repo, "乙", premises="- `甲`", author="- 乙川, 査読")
        for args in (("check",), ("graph",), ("stamp",), ("stamp", "甲"), ("config",)):
            with self.subTest(args=args):
                run = repo.run(*(args + ("--json",)))
                self.assertEqual((run.code, run.json["ok"]), (0, True), run)
                human = repo.run(*args)
                self.assertEqual((human.code, human.stderr), (0, ""), human)
        checked = repo.run("check", "--json")
        self.assertEqual((results(checked, "error"), results(checked, "warning")), ([], []), checked)
        confidence = {entry["name"]: entry["confidence"]["author"] for entry in checked.json["modules"]}
        self.assertEqual(confidence, {"甲": "数値実験", "乙": "手計算・文献との一致確認"})
        # `[verify]` は，既定の語のまま読まれている
        self.assertEqual(words(self, repo), WORDS)


class 説明の文(unittest.TestCase):
    def test_verify_と_record_の_help_が言う語は_設定の既定の語と同じ(self):
        repo = Repo(self)
        defaults = words(self, repo)
        for name in ("verify", "record"):
            with self.subTest(command=name):
                usage = repo.run(name, "--help").stdout
                # 方法の符号の一覧の行：「  符号  語．する事」
                listed = dict(re.findall(r"(?m)^  ({})\s+([^．\s]+)．".format("|".join(WORDS)), usage))
                self.assertIn("derivation", listed, usage)
                self.assertEqual(listed, {code: defaults[code] for code in listed}, usage)
                # 語を変える所と，語が方法に当たらない時の事を言う
                for word in ("[verify]", "[[method]]", "item"):
                    self.assertIn(word, usage)
