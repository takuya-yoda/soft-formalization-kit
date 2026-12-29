"""設定：`sfk.toml` の読みと，`config` の表示

守る範囲：1（保つ接点．`sfk.toml` の項目と形式と既定値，モジュールの根と出力先の既定，設定に書く書式の版，`config` の終了コードと `--json` の欄）と，6（文書が，道具と食い違わない事．マニュアル（`sfk/MANUAL.md`）が言う，同梱の `tomli` のライセンスの文の置き場）

一時のリポジトリに `sfk.toml` を書き（または書かずに）`python3 sfk config` を打って，
終了コード，標準出力，書かれたファイルだけを見る
"""
import shutil
import sys
import unittest

from support import TOOL, Repo

# 既定値．引き継ぎ元の道具に固定で書かれていた語彙・色・マクロと同じ
DEFAULTS = {
    "format": 1,
    "modules": "modules",
    "refs": "refs",
    "out": "sfk/out",
    "title": "依存図",
    "attribute": [
        {"name": "共通認識", "color": "#6b7280", "dark": "#9aa3ae"},
        {"name": "定義", "color": "#1b64be", "dark": "#2f7fe0"},
        {"name": "補題", "color": "#a8641a", "dark": "#a8641a"},
        {"name": "結果", "color": "#00b894", "dark": "#00b894"},
        {"name": "先行結果", "color": "#7aa99c", "dark": "#6f9d91"},
        {"name": "解釈", "color": "#c2408a", "dark": "#c2408a"},
    ],
    "level": [
        {"name": "未検証", "color": "#dc3c3d"},
        {"name": "数値実験", "color": "#fbb315"},
        {"name": "手計算・文献との一致確認", "color": "#0aac23"},
        {"name": "機械検証", "color": "#1a73e8", "dark": "#4b93f5"},
    ],
    "not_applicable": {"name": "対象外", "color": "#9ca3af", "dark": "#8b93a0"},
    "method": [
        {"name": "手計算", "level": "手計算・文献との一致確認"},
        {"name": "文献との一致", "level": "手計算・文献との一致確認"},
        {"name": "定義との一致", "level": "手計算・文献との一致確認"},
        {"name": "記法との一致", "level": "手計算・文献との一致確認"},
        {"name": "レビュー済", "level": "手計算・文献との一致確認"},
        {"name": "機械検証", "level": "機械検証"},
        {"name": "数値実験", "level": "数値実験"},
        {"name": "数値計算", "level": "数値実験"},
    ],
    "verify": {"derivation": "手計算", "numerical": "数値実験", "literature": "文献との一致確認"},
    "macros": {
        "\\dd": "\\mathop{}\\!\\mathrm{d}{#1}",
        "\\dv": "\\frac{\\mathrm{d}#1}{\\mathrm{d}#2}",
        "\\abs": "\\left|#1\\right|",
        "\\norm": "\\left\\|#1\\right\\|",
        "\\comm": "\\left[#1,#2\\right]",
        "\\acomm": "\\left\\{#1,#2\\right\\}",
        "\\order": "\\mathcal{O}\\left(#1\\right)",
        "\\Tr": "\\operatorname{Tr}",
        "\\tr": "\\operatorname{tr}",
        "\\ut": "\\mathbf{1}",
        "\\sgn": "\\mathrm{sgn}",
    },
}

# 表の全ての項目を書いた設定
FULL = """
format = 1
modules = "notes/モジュール"
bib = "文献/refs.bib"
refs = "文献/pdf"
out = "docs/図"
title = "試しの依存図"

[[attribute]]
name = "仮説"
color = "#111111"
dark = "#222222"
prefix = "0-hyp"

[[attribute]]
name = "観測"
color = "#333333"

[[level]]
name = "未確認"
color = "#444444"
dark = "#555555"

[[level]]
name = "確認済"
color = "#666666"

[not_applicable]
name = "扱わない"
color = "#777777"

[[method]]
name = "再計算"
level = "確認済"

[verify]
derivation = "再計算"
numerical = "数値での再計算"
literature = "文献との照合"

[macros]
'\\RR' = '\\mathbb{R}'
"""

# 書き方の難しい値（引用符，`\\`，改行，`#`，空白の在る名前）を持つ設定
TRICKY = """
modules = "notes/モジュール"
bib = "文献/refs's.bib"
out = 'C:\\図'
title = "「題」に \\"引用符\\" と ' と \\\\ と\\t字下げと\\n改行"

[[attribute]]
color = "#111111"
prefix = "0-hyp"
name = "仮説 = \\"H\\""

[[attribute]]
name = '観測 # 印'
color = "rgb(1, 2, 3)"
dark = "#222222"

[[level]]
name = "未確認"
color = "#444444"

[not_applicable]
name = "扱わない"
color = "#777777"

[[method]]
name = "目視, 概算"
level = "未確認"

[macros]
'\\RR' = '\\mathbb{R}'
"\\\\q" = "\\\\text{'}"
"名前 に 空白" = ""
bare-key_1 = "x"
"""


def changed(**items):
    """既定値の一部を差し替えた設定"""
    out = dict(DEFAULTS)
    out.update(items)
    return out


class 設定の読み(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(self)

    def config(self, toml=None):
        """`sfk.toml` を書いて（`None` なら書かずに）`config --json` を打ち，効いている設定を返す"""
        if toml is not None:
            self.repo.write("sfk.toml", toml)
        run = self.repo.run("config", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertIs(run.json["ok"], True, run)
        return run.json["config"]

    def test_設定ファイルが無い時は_既定値が効く(self):
        run = self.repo.run("config", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["config"], DEFAULTS, run)
        self.assertEqual((run.json["file"], run.json["exists"]), ("sfk.toml", False), run)

    def test_表の全ての項目を読める(self):
        self.repo.write("文献/refs.bib", "")
        self.assertEqual(
            self.config(FULL),
            {
                "format": 1,
                "modules": "notes/モジュール",
                "bib": "文献/refs.bib",
                "refs": "文献/pdf",
                "out": "docs/図",
                "title": "試しの依存図",
                "attribute": [
                    {"name": "仮説", "color": "#111111", "dark": "#222222", "prefix": "0-hyp"},
                    {"name": "観測", "color": "#333333"},
                ],
                "level": [
                    {"name": "未確認", "color": "#444444", "dark": "#555555"},
                    {"name": "確認済", "color": "#666666"},
                ],
                "not_applicable": {"name": "扱わない", "color": "#777777"},
                "method": [{"name": "再計算", "level": "確認済"}],
                "verify": {"derivation": "再計算", "numerical": "数値での再計算", "literature": "文献との照合"},
                "macros": dict(DEFAULTS["macros"], **{"\\RR": "\\mathbb{R}"}),
            },
        )

    def test_書いた項目だけが変わり_他は既定値のまま(self):
        self.assertEqual(self.config('title = "別の題"\n'), changed(title="別の題"))
        run = self.repo.run("config", "--json")
        self.assertEqual((run.json["file"], run.json["exists"]), ("sfk.toml", True), run)
        # 空の設定ファイルは，無いのと同じ設定になる
        self.assertEqual(self.config(""), DEFAULTS)

    def test_経路は_打つ場所でなく_リポジトリの根からの相対で解く(self):
        self.repo.write("refs/根の.bib", "")
        self.repo.write("modules/甲/下の.bib", "")
        # 根に在るファイルは，下のフォルダから打っても見つかる
        self.repo.write("sfk.toml", 'bib = "refs/根の.bib"\n')
        run = self.repo.run("config", "--json", cwd="modules/甲")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["config"]["bib"], "refs/根の.bib", run)
        # 打つ場所に在るだけのファイルは，見つからない
        self.repo.write("sfk.toml", 'bib = "下の.bib"\n')
        run = self.repo.run("config", "--json", cwd="modules/甲")
        self.assertEqual((run.code, run.json["item"]), (2, "bib"), run)

    def test_属性と段と方法の一覧は_書くと既定を丸ごと置き換える(self):
        one = [{"name": "仮説", "color": "#111111"}]
        self.assertEqual(
            self.config('[[attribute]]\nname = "仮説"\ncolor = "#111111"\n'), changed(attribute=one)
        )
        method = [{"name": "目視", "level": "数値実験"}]
        self.assertEqual(self.config('[[method]]\nname = "目視"\nlevel = "数値実験"\n'), changed(method=method))
        levels = [{"name": "未検証", "color": "#000000"}, {"name": "数値実験", "color": "#ffffff"}]
        toml = (
            '[[level]]\nname = "未検証"\ncolor = "#000000"\n'
            '[[level]]\nname = "数値実験"\ncolor = "#ffffff"\n'
            '[[method]]\nname = "目視"\nlevel = "数値実験"\n'
        )
        self.assertEqual(self.config(toml), changed(level=levels, method=method))
        # 空の一覧も書ける（段を除く）
        self.assertEqual(self.config("attribute = []\nmethod = []\n"), changed(attribute=[], method=[]))

    def test_対象外は_書くと既定を丸ごと置き換える(self):
        # 既定の暗い表示の色は残らない（書かなければ，通常の色が使われる）
        self.assertEqual(
            self.config('[not_applicable]\nname = "対象外"\ncolor = "#123456"\n'),
            changed(not_applicable={"name": "対象外", "color": "#123456"}),
        )

    def test_マクロは既定に足され_同じ名前は上書きされる(self):
        got = self.config("[macros]\n'\\RR' = '\\mathbb{R}'\n'\\abs' = '\\lvert #1 \\rvert'\n")
        want = dict(DEFAULTS["macros"])
        want["\\RR"] = "\\mathbb{R}"
        want["\\abs"] = "\\lvert #1 \\rvert"
        self.assertEqual(got["macros"], want)
        self.assertEqual(len(want), len(DEFAULTS["macros"]) + 1)

    def test_設定の誤りは_終了コード_2_で止まり_文が項目を名指す(self):
        attribute = '[[attribute]]\nname = "仮説"\ncolor = "#111111"\n'
        level = '[[level]]\nname = "未確認"\ncolor = "#111111"\n'
        method = '[[method]]\nname = "目視"\nlevel = "数値実験"\n'
        na = '[not_applicable]\nname = "対象外"\ncolor = "#111111"\n'
        # （sfk.toml の中身，--json の item の欄，文に出る語）
        cases = [
            # 知らない項目
            ('colour = "#111111"\n', "colour", ["colour"]),
            (attribute + 'colour = "#222222"\n', "attribute[0].colour", ["attribute", "colour"]),
            (
                attribute + attribute.replace("仮説", "観測") + "order = 2\n",
                "attribute[1].order",
                ["attribute", "order"],
            ),
            (level + 'prefix = "0"\n', "level[0].prefix", ["level", "prefix"]),
            (method + 'color = "#111111"\n', "method[0].color", ["method", "color"]),
            (na + 'prefix = "x"\n', "not_applicable.prefix", ["not_applicable", "prefix"]),
            # 表の後ろに書いた項目は，その表の項目として読まれる
            (level + "method = []\n", "level[0].method", ["level", "method"]),
            # 型の違い
            ('format = "1"\n', "format", ["format"]),
            ("format = true\n", "format", ["format"]),
            ("format = 1.0\n", "format", ["format"]),
            ("modules = 3\n", "modules", ["modules"]),
            ('bib = ["refs.bib"]\n', "bib", ["bib"]),
            ("refs = 3\n", "refs", ["refs"]),
            ("out = false\n", "out", ["out"]),
            ("title = 2026-12-18\n", "title", ["title"]),
            ('attribute = "仮説"\n', "attribute", ["attribute"]),
            ('[attribute]\nname = "仮説"\ncolor = "#111111"\n', "attribute", ["attribute"]),
            ('attribute = ["仮説"]\n', "attribute[0]", ["attribute"]),
            ('[[attribute]]\nname = "仮説"\ncolor = 111111\n', "attribute[0].color", ["attribute", "color"]),
            ('[[level]]\nname = 1\ncolor = "#111111"\n', "level[0].name", ["level", "name"]),
            ('[[method]]\nname = "目視"\nlevel = 1\n', "method[0].level", ["method", "level"]),
            ('not_applicable = "対象外"\n', "not_applicable", ["not_applicable"]),
            ('macros = "RR"\n', "macros", ["macros"]),
            ("[macros]\n'\\RR' = 1\n", "macros.\\RR", ["macros", "\\RR"]),
            # 要る項目が無い
            ('[[attribute]]\nname = "仮説"\n', "attribute[0].color", ["attribute", "color"]),
            ('[[level]]\ncolor = "#111111"\n', "level[0].name", ["level", "name"]),
            ('[[method]]\nname = "目視"\n', "method[0].level", ["method", "level"]),
            ('[not_applicable]\ncolor = "#111111"\n', "not_applicable.name", ["not_applicable", "name"]),
            # 段に無い名前を指す方法
            (method.replace("数値実験", "目で見た"), "method[0].level", ["method", "level", "目で見た"]),
            (
                method + method.replace("数値実験", "目で見た").replace("目視", "概算"),
                "method[1].level",
                ["method", "level", "目で見た"],
            ),
            # 段を変えたのに，方法を書いていない（既定の方法が，無くなった段を指す）
            (level, "method", ["method", "level"]),
            # 名前の重複
            (attribute + attribute, "attribute[1].name", ["attribute", "name", "仮説"]),
            ("method = []\n" + level + level, "level[1].name", ["level", "name", "未確認"]),
            (method + method, "method[1].name", ["method", "name", "目視"]),
            (na.replace("対象外", "数値実験"), "not_applicable.name", ["not_applicable", "name", "数値実験"]),
            # 段が 1 つも無い
            ("level = []\nmethod = []\n", "level", ["level"]),
            # bib が指すファイルが無い
            ('bib = "無い.bib"\n', "bib", ["bib", "無い.bib"]),
            ('bib = "modules"\n', "bib", ["bib"]),  # フォルダは，ファイルでない
            # refs（文献の PDF のフォルダ）が，ファイルを指す．フォルダが無いのは，誤りでない
            ('refs = "sfk.toml"\n', "refs", ["refs", "フォルダ"]),
            # refs が，リポジトリの根の外を指す
            ('refs = "../外"\n', "refs", ["refs", "../外", "根の外"]),
            # refs が，道具のフォルダと重なる（同じ，その中，それを含む）
            ('refs = "sfk"\n', "refs", ["refs", "sfk/"]),
            ('refs = "sfk/refs"\n', "refs", ["refs", "sfk/"]),
            ('refs = "."\n', "refs", ["refs", "sfk/"]),
            # refs が，モジュールの根と重なる（同じ，その中，それを含む）
            ('refs = "modules"\n', "refs", ["refs", "モジュールの根"]),
            ('refs = "modules/甲"\n', "refs", ["refs", "モジュールの根"]),
            ('modules = "文献/pdf/modules"\nrefs = "文献/pdf"\n', "refs", ["refs", "モジュールの根"]),
            # 知らない format
            ("format = 2\n", "format", ["format", "2"]),
            ("format = 0\n", "format", ["format"]),
        ]
        self.repo.write("modules/甲/甲.md", "# 甲\n")
        for toml, item, words in cases:
            with self.subTest(toml=toml):
                self.repo.write("sfk.toml", toml)
                run = self.repo.run("config", "--json")
                self.assertEqual(run.code, 2, run)
                self.assertEqual((run.json["ok"], run.json["item"]), (False, item), run)
                self.assertNotIn("config", run.json, run)
                # 人向けには，理由の文だけが標準エラーに出る
                human = self.repo.run("config")
                self.assertEqual((human.code, human.stdout), (2, ""), human)
                for word in words + ["sfk.toml"]:
                    self.assertIn(word, run.json["reason"], run)
                    self.assertIn(word, human.stderr, human)
                self.assertNotIn("Traceback", human.stderr, human)

    def test_TOML_として読めない設定は_終了コード_2_で止まる(self):
        cases = ["format = \n", 'title = "閉じていない\n', "[[level]\n", b'title = "\xff\xfe"\n']
        for toml in cases:
            with self.subTest(toml=toml):
                self.repo.write("sfk.toml", toml)
                run = self.repo.run("config", "--json")
                self.assertEqual((run.code, run.json["ok"]), (2, False), run)
                self.assertIn("sfk.toml", run.json["reason"], run)
                human = self.repo.run("config")
                self.assertEqual((human.code, human.stdout), (2, ""), human)
                self.assertNotIn("Traceback", human.stderr, human)


class 設定の表示(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(self)

    def roundtrip(self):
        """`config` の表示を `sfk.toml` に保存して読み直し，前後の設定（`config --json`）を返す"""
        before = self.repo.run("config", "--json")
        self.assertEqual(before.code, 0, before)
        shown = self.repo.run("config")
        self.assertEqual((shown.code, shown.stderr), (0, ""), shown)
        # --json の toml の欄は，人向けの表示と同じ
        self.assertEqual(before.json["toml"], shown.stdout, before)
        self.repo.write("sfk.toml", shown.stdout)
        after = self.repo.run("config", "--json")
        self.assertEqual(after.code, 0, after)
        # 保存した表示は，もう 1 度表示しても変わらない（設定ファイルの有無を言う先頭の行を除く）
        again = self.repo.run("config")
        self.assertEqual(shown.stdout.split("\n", 1)[1], again.stdout.split("\n", 1)[1], again)
        return before.json["config"], after.json["config"]

    def test_既定値の表示を保存して読み直すと_同じ設定になる(self):
        before, after = self.roundtrip()
        self.assertEqual(before, DEFAULTS)
        self.assertEqual(after, DEFAULTS)

    def test_全ての項目を書いた設定の表示を保存して読み直すと_同じ設定になる(self):
        self.repo.write("文献/refs.bib", "")
        self.repo.write("sfk.toml", FULL)
        before, after = self.roundtrip()
        self.assertEqual(before, after)
        self.assertEqual(after["bib"], "文献/refs.bib")

    def test_書き方の難しい値の表示を保存して読み直すと_同じ設定になる(self):
        self.repo.write("文献/refs's.bib", "")
        self.repo.write("sfk.toml", TRICKY)
        before, after = self.roundtrip()
        self.assertEqual(before, after)
        # 読めている事を，幾つかの値で確かめる
        self.assertEqual(after["title"], "「題」に \"引用符\" と ' と \\ と\t字下げと\n改行")
        self.assertEqual(after["out"], "C:\\図")
        self.assertEqual(after["bib"], "文献/refs's.bib")
        self.assertEqual(after["attribute"][0], {"name": '仮説 = "H"', "color": "#111111", "prefix": "0-hyp"})
        self.assertEqual(after["attribute"][1]["name"], "観測 # 印")
        self.assertEqual(after["macros"]["\\q"], "\\text{'}")
        self.assertEqual(after["macros"]["名前 に 空白"], "")
        self.assertEqual(len(after["macros"]), len(DEFAULTS["macros"]) + 4)

    def test_空の一覧の表示を保存して読み直すと_同じ設定になる(self):
        self.repo.write("sfk.toml", "attribute = []\nmethod = []\n")
        before, after = self.roundtrip()
        self.assertEqual(before, after)
        self.assertEqual((after["attribute"], after["method"]), ([], []))

    def test_表示に_refs_の行と_その説明の行が在る(self):
        shown = self.repo.run("config")
        self.assertEqual(shown.code, 0, shown)
        lines = shown.stdout.splitlines()
        # 既定値．フォルダが無くても，誤りにならない
        self.assertFalse(self.repo.path("refs").exists())
        at = lines.index('refs = "refs"')
        self.assertTrue(lines[at - 1].startswith("# "), shown)
        self.assertIn("文献の PDF", lines[at - 1], shown)
        self.repo.write("sfk.toml", 'refs = "文献/pdf"\n')
        self.assertIn('refs = "文献/pdf"', self.repo.run("config").stdout.splitlines())

    def test_config_は何も書かない(self):
        self.repo.write("modules/甲/甲.md", "# 甲\n")
        for toml in (None, 'title = "別の題"\n', "format = 2\n"):
            with self.subTest(toml=toml):
                if toml is not None:
                    self.repo.write("sfk.toml", toml)
                before = self.repo.hashes()
                self.repo.run("config")
                self.repo.run("config", "--json")
                self.repo.run("config", "--json", cwd="modules/甲")
                self.assertEqual(self.repo.hashes(), before)

    def test_help_が_設定の変え方を言う(self):
        run = self.repo.run("config", "--help")
        self.assertEqual(run.code, 0, run)
        for word in ("sfk.toml", "既定値", "--json"):
            self.assertIn(word, run.stdout, run)


# 標準ライブラリが TOML を読める `python3` か（3.11 以上）
HAS_TOMLLIB = sys.version_info >= (3, 11)


class TOML_の読み手(unittest.TestCase):
    """3.11 以上では標準ライブラリ，それ未満では同梱の `tomli` で読む

    道具は，標準ライブラリに `tomllib` が在ればそれを使い，無ければ同梱の `tomli` を使う．
    どの `python3` でテストを打っても両方の道を通るように，その `python3` には無い方の道は，
    `python3` に見せる部品を変えて作る（3.11 未満には，`tomllib` の名前の読み手を足す．
    3.11 以上からは，`tomllib` を隠す）．どちらの道を通ったかは，同梱の `tomli` を消しても
    読めるかどうかで見分ける
    """

    def setUp(self):
        self.repo = Repo(self)
        self.repo.write("sfk.toml", "title = \"読めた\"\n[macros]\n'\\RR' = '\\mathbb{R}'\n")
        self.side = Repo(self, tool=False)  # `python3` に見せる部品の置き場
        self.env = {"PYTHONPATH": str(self.side.root)}

    def assert_read(self, run):
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["config"]["title"], "読めた", run)
        self.assertEqual(run.json["config"]["macros"]["\\RR"], "\\mathbb{R}", run)

    def test_同梱の_tomli_に_ライセンスの文が添えてある(self):
        self.assertIn("MIT License", self.repo.read("sfk/internal/vendor/tomli/LICENSE"))

    def test_標準ライブラリで読める時は_同梱の_tomli_を使わない(self):
        if not HAS_TOMLLIB:
            # 標準ライブラリの tomllib は，tomli を取り込んだ物である．無い版には，その名前で足す
            shutil.copytree(str(TOOL / "internal" / "vendor" / "tomli"), str(self.side.root / "tomllib"))
        shutil.rmtree(str(self.repo.tool / "internal" / "vendor" / "tomli"))
        self.assert_read(self.repo.run("config", "--json", env=self.env))

    def test_標準ライブラリで読めない時は_同梱の_tomli_で読む(self):
        if HAS_TOMLLIB:
            self.side.write("tomllib.py", "raise ImportError('試し：tomllib の無い python3')\n")
        self.assert_read(self.repo.run("config", "--json", env=self.env))
        # 同梱の tomli を消すと，読めずに止まる（上で読めたのは，同梱の tomli に依る）
        shutil.rmtree(str(self.repo.tool / "internal" / "vendor" / "tomli"))
        run = self.repo.run("config", "--json", env=self.env)
        self.assertEqual((run.code, run.json["ok"]), (2, False), run)
        self.assertIn("tomli", run.json["reason"], run)
        # 設定ファイルが無ければ，読み手は要らない
        self.repo.path("sfk.toml").unlink()
        run = self.repo.run("config", "--json", env=self.env)
        self.assertEqual((run.code, run.json["config"]), (0, DEFAULTS), run)


if __name__ == "__main__":
    unittest.main()
