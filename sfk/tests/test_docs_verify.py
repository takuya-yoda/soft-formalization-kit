"""文書の約束（自動検証の分）：`verify` `record` `config` の `--help`，書式の説明（`sfk/FORMAT.md`），
マニュアル（`sfk/MANUAL.md`）の節「自動検証」

守る範囲：6（文書が，道具と食い違わない事．`verify` `record` `config` の `--help`，書式の説明，マニュアル），1（保つ接点．出力 `verify/<モジュール>/<方法>/`，`verification/` に置く名前，終了コード），3（自動検証が書く範囲．文書が言う通りに，合格の時は 2 つだけを書き，不合格の時は何も書かない事）

文書が言う事と，道具が実際にする事が，食い違わない事を確かめる．文書が書いた打ち方と例を，書かれた通りに
一時のリポジトリで打ち，文書が言う経路・名前・語を，道具の出力と比べる．自動検証は，`verify` を打ち，
出力が言う経路に検証レポートを手で書いてから，`record` を打つ（人工知能は呼ばない）．
見るのは CLI の外側（終了コード，標準出力，JSON，置かれたファイル）と，配る文書の文字だけである

マニュアルは，導入で置かれる．マニュアルが例に挙げる例題のモジュールを打つテストだけ，例題が無い所では飛ばす
"""
import re
import shlex
import unittest

from sample import module, results
from support import Repo, distribution
from test_documents import FORMAT, example_modules, fenced
from test_example import HOME, NEEDS_EXAMPLE, example
from test_manual import manual, sections, subsections
from verifying import DATE, changed, pair_of, passed, prepare, record, under_modules, write_report

# 方法の符号 → 検証の行に書く方法の語（既定）．仕様の表の通り
WORDS = {"derivation": "手計算", "numerical": "数値実験", "literature": "文献との一致確認"}

# 検証レポートの節．仕様の表の通りの順
REPORT_SECTIONS = [
    "対象",
    "読んだファイル",
    "確かめた事",
    "未定義語",
    "隠れた仮定",
    "再現できなかった段",
    "確かめられなかった事",
    "留保",
]


def usage_of(repo, name):
    """サブコマンドの `--help` の文"""
    run = repo.run(name, "--help")
    assert run.code == 0, run
    return run.stdout


def exit_codes(usage):
    """`--help` の「終了コード」の段落が挙げる，終了コード → 説明の最初の行"""
    block = usage.split("\n終了コード\n", 1)[1].split("\n\n", 1)[0]
    return dict(re.findall(r"(?m)^  ([0-9])  (.+)$", block))


def written_examples(usage, name):
    """`--help` が例として書いた打ち方（字下げした `python3 sfk <サブコマンド> …` の行）の，引数の一覧"""
    lines = re.findall(r"(?m)^    python3 sfk {} (.+)$".format(name), usage)
    return [shlex.split(line) for line in lines]


def named(usage, field):
    """`--help` が，欄の名前 `field` を言うか"""
    return re.search(r"(?<![A-Za-z_]){}(?![A-Za-z_])".format(re.escape(field)), usage) is not None


def fields_of(data, common=("command", "version", "ok", "reason")):
    """JSON の欄の名前の全て．一覧の中の辞書の欄も数える"""
    found = set()
    for key, value in data.items():
        if key in common:
            continue
        found.add(key)
        for entry in value if isinstance(value, list) else [value]:
            if isinstance(entry, dict):
                found |= fields_of(entry, common=())
    return found


def two_modules(repo):
    """`--help` の例が名指す 2 つのモジュール（導出が在る）"""
    module(repo, "甲", derivation="- 段 1")
    module(repo, "乙", premises="- `甲`", derivation="- 段 1")


class 用意の説明(unittest.TestCase):
    """`python3 sfk verify --help`"""

    def setUp(self):
        self.repo = Repo(self)
        self.usage = usage_of(self.repo, "verify")

    def test_例として書いた打ち方は_書かれた通りに通る(self):
        two_modules(self.repo)
        examples = written_examples(self.usage, "verify")
        self.assertEqual(len(examples), 2, examples)
        pairs = []
        for words in examples:
            with self.subTest(words=words):
                run = self.repo.run("verify", *(words + ["--json"]))
                self.assertEqual(run.code, 0, run)
                pairs.append([(pair["module"], pair["method"]) for pair in run.json["pairs"]])
        # 引数：モジュールは幾つでも並べられ，符号も幾つでも並べられる．符号を書かなければ，既定の 1 つ
        self.assertEqual(pairs[0], [("甲", "derivation")])
        self.assertEqual(
            pairs[1], [("甲", "derivation"), ("甲", "numerical"), ("乙", "derivation"), ("乙", "numerical")]
        )
        self.assertRegex(self.usage, r"(?m)^  <モジュール>")
        self.assertRegex(self.usage, r"(?m)^  --method <符号>")

    def test_書く物として言う作業の置き場は_実際の置き場(self):
        two_modules(self.repo)
        before = under_modules(self.repo)
        pair = prepare(self, self.repo, "甲")
        said = re.search(r"verify/<モジュール>/<方法の符号>/", self.usage)
        self.assertTrue(said, self.usage)
        place = said.group(0).replace("<モジュール>", "甲").replace("<方法の符号>", "derivation")
        self.assertEqual(pair["workspace"] + "/", "sfk/out/" + place)
        # 作る物は 2 つ（検証の資料と，検証レポートの雛形）で，モジュールの根の下には書かない
        made = [path for path in self.repo.files("sfk/out") if path.startswith(pair["workspace"] + "/")]
        self.assertEqual(sorted(made), sorted([pair["material"], pair["report"]]))
        for word in ("検証の資料", "検証レポートの雛形", "モジュールの根の下と sfk.toml には，何も書かない"):
            self.assertIn(word, self.usage)
        self.assertEqual(under_modules(self.repo), before)

    def test_雛形の節として言う物は_実際の雛形の節(self):
        two_modules(self.repo)
        pair = prepare(self, self.repo, "甲")
        template = self.repo.read(pair["report"])
        self.assertEqual(re.findall(r"(?m)^## (.+)$", template), REPORT_SECTIONS)
        # 説明の通り，検証者だけが空いている
        self.assertIn("検証者だけが空いている", self.usage)
        blank = [line for line in template.splitlines() if re.fullmatch(r"- [^：]+：\s*", line)]
        self.assertEqual(blank, ["- 検証者："])

    def test_終了コードの_3_つの区別を言い_その通りに終わる(self):
        codes = exit_codes(self.usage)
        self.assertEqual(sorted(codes), ["0", "1", "2"], self.usage)
        two_modules(self.repo)
        module(self.repo, "丙")  # 導出も文献も「なし」なので，外される
        self.assertEqual(self.repo.run("verify", "甲", "--json").code, 0)
        self.assertEqual(self.repo.run("verify", "甲", "丙", "--json").code, 1)
        self.assertEqual(self.repo.run("verify", "無い", "--json").code, 2)
        self.assertIn("外した組", codes["1"])
        self.assertIn("道具が動かなかった", codes["2"])

    def test_json_の欄を_組の中の欄まで_全て言う(self):
        two_modules(self.repo)
        module(self.repo, "丙")
        runs = [
            self.repo.run("verify", "甲", "乙", "--json"),
            self.repo.run("verify", "甲", "丙", "--json"),
            self.repo.run("verify", "無い", "--json"),
        ]
        self.assertEqual([run.code for run in runs], [0, 1, 2])
        for run in runs:
            for field in sorted(fields_of(run.json)):
                with self.subTest(field=field):
                    self.assertTrue(named(self.usage, field), field)
        # 外した理由の符号は，説明の一覧に在る
        excluded = pair_of(runs[1], "丙", "literature")["excluded"]
        self.assertRegex(self.usage, r"(?m)^  {}\s".format(re.escape(excluded)))

    def test_方法の符号と_行に書く語は_仕様の_3_つ(self):
        listed = dict(re.findall(r"(?m)^  (derivation|numerical|literature)\s+([^．\s]+)．", self.usage))
        self.assertEqual(listed, WORDS)


class 記録の説明(unittest.TestCase):
    """`python3 sfk record --help`"""

    def setUp(self):
        self.repo = Repo(self)
        self.usage = usage_of(self.repo, "record")

    def test_例として書いた打ち方は_書かれた通りに通り_書く物は説明の通り(self):
        two_modules(self.repo)
        (words,) = written_examples(self.usage, "record")
        pair = prepare(self, self.repo, "甲")
        write_report(self.repo, pair)
        before = under_modules(self.repo)
        run = self.repo.run("record", *(words + ["--json"]))
        self.assertEqual(run.code, 0, run)
        # 検証レポートの置き場：説明が言う形に，日付と符号を入れた物
        said = re.search(r"<モジュールのフォルダ>/(verification/<日付>_<符号>\.md)", self.usage)
        self.assertTrue(said, self.usage)
        place = "modules/甲/" + said.group(1).replace("<日付>", DATE).replace("<符号>", "derivation")
        self.assertEqual(run.json["report"], place)
        # 書いた物は，検証レポートと，正本（著者検証の節の 1 行）だけ
        self.assertEqual(changed(before, under_modules(self.repo)), sorted(["modules/甲/甲.md", place]))
        # 行の形：説明の例と同じ並び（検証者，方法の語と経路，日付，検証の印）
        example = re.search(r"(?m)^    - <検証者>, (.+)$", self.usage)
        self.assertTrue(example, self.usage)
        shape = re.escape(example.group(1))
        shape = shape.replace(re.escape("2026-12-23"), r"\d{4}-\d{2}-\d{2}").replace("a1b2c3d4", "[0-9a-f]{8}")
        self.assertRegex(run.json["row"], r"^- [^,]+, {}$".format(shape))
        self.assertIn("第三者検証の節には，書かない", self.usage)

    def test_引数を言う(self):
        self.assertRegex(self.usage, r"(?m)^  <モジュール>")
        self.assertRegex(self.usage, r"(?m)^  --method <符号>")
        # 符号は必ず書く
        two_modules(self.repo)
        self.assertEqual(self.repo.run("record", "甲", "--json").code, 2)

    def test_終了コードの_3_つの区別を言い_その通りに終わる(self):
        codes = exit_codes(self.usage)
        self.assertEqual(sorted(codes), ["0", "1", "2"], self.usage)
        self.assertIn("合格", codes["0"])
        self.assertIn("不合格", codes["1"])
        self.assertIn("道具が動かなかった", codes["2"])
        two_modules(self.repo)
        pair = prepare(self, self.repo, "甲")
        self.assertEqual(record(self.repo, "甲").code, 2)  # 雛形のまま（検証者が空）
        write_report(self.repo, pair, hidden="- 段 1 が，前提に無い近似を使っている")
        self.assertEqual(record(self.repo, "甲").code, 1)
        write_report(self.repo, pair)
        self.assertEqual(record(self.repo, "甲").code, 0)

    def test_json_の欄を_欠けの中の欄まで_全て言う(self):
        two_modules(self.repo)
        runs = [self.repo.run("record", "無い", "--method", "derivation", "--json")]
        pair = prepare(self, self.repo, "甲")
        runs.append(record(self.repo, "甲"))  # 止まる（書式の誤り）
        write_report(self.repo, pair, undefined="- 記号 $x$ の定義が無い", reservations="- 試した範囲は $n \\le 10$")
        runs.append(record(self.repo, "甲"))  # 不合格
        write_report(self.repo, pair)
        runs.append(record(self.repo, "甲"))  # 合格
        runs.append(passed(self, self.repo, "甲"))  # 打ち直し（置き換え）
        self.assertEqual([run.code for run in runs], [2, 2, 1, 0, 0])
        self.assertTrue(runs[4].json["replaced"], runs[4])
        for run in runs:
            for field in sorted(fields_of(run.json)):
                with self.subTest(field=field):
                    self.assertTrue(named(self.usage, field), field)
        # 止まった理由の符号と，欠けの種類の符号は，説明の一覧に在る
        codes = [runs[1].json["problem"]] + [defect["code"] for defect in runs[2].json["defects"]]
        self.assertEqual(len(codes), 2, runs)
        for code in codes:
            self.assertRegex(self.usage, r"(?m)^  {}\s".format(re.escape(code)))

    def test_不合格の時と_止まった時は_何も書かないと言い_その通りである(self):
        self.assertIn("不合格の時と，道具が動かなかった時は，モジュールの根の下に何も書かない", self.usage)
        two_modules(self.repo)
        pair = prepare(self, self.repo, "甲")
        before = under_modules(self.repo)
        record(self.repo, "甲")
        write_report(self.repo, pair, failed="- 段 1 から主張に届かない")
        record(self.repo, "甲")
        self.assertEqual(under_modules(self.repo), before)


class 設定の説明(unittest.TestCase):
    """`python3 sfk config --help` と，`config` の表示"""

    def test_自動検証が行に書く語の項目と_既定の語を言う(self):
        repo = Repo(self)
        usage = usage_of(repo, "config")
        shown = repo.run("config", "--json")
        self.assertEqual(shown.json["config"]["verify"], WORDS, shown)
        self.assertIn("[verify]", usage)
        for code, word in WORDS.items():
            line = '{} = "{}"'.format(code, word)
            self.assertIn(line, usage)
            self.assertIn(line, shown.json["toml"])


def sections_of(text):
    """文書を，見出し 2 の名前 → 中身 に分ける．囲まれたコードの中の `## ` は見出しにしない"""
    found, name, fence = {}, None, False
    for line in text.splitlines(True):
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and line.startswith("## "):
            name = line[3:].strip()
            found[name] = ""
        elif name is not None:
            found[name] += line
    return found


def table(text, head):
    """文書の中の，最初の欄の見出しが `head` の表の行の一覧（見出しと区切りの行を除く．欄の一覧）"""
    rows, inside = [], False
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")] if line.strip().startswith("|") else None
        if cells is None:
            inside = False
        elif inside:
            if not set(cells[0]) <= set("-: "):
                rows.append(cells)
        elif cells[0] == head:
            inside = True
    return rows


def rows_of(run, name, kind="author"):
    """`check --json` `graph --json` の，モジュール `name` の検証の行（読んだ結果）の一覧"""
    (entry,) = [m for m in run.json["modules"] if m["name"] == name]
    return entry["verification"][kind]


# 書式の説明の節
RECORDS = "自動検証の記録"
ROWS = "著者検証と第三者検証"

# 自動検証が書く行の形：検証者，方法の語（レポート `経路`），日付，検証の印
AUTO_ROW = r"- ([^,`]+), ([^,`（]+)（レポート `(verification/[^`]+\.md)`）, (\d{4}-\d{2}-\d{2}), @([0-9a-f]{8})"


class 書式の説明の_自動検証の分(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(self)
        self.text = self.repo.read(FORMAT)
        self.sections = sections_of(self.text)
        self.records = self.sections.get(RECORDS, "")

    def place_examples(self):
        """書式の説明の例のモジュールを，書かれた通りに置く（添付の節のファイルも）"""
        for name, body in example_modules(self.text).items():
            self.repo.write("modules/{0}/{0}.md".format(name), body)
            for file in re.findall(r"`([^`]+)`", sections_of(body).get("添付", "")):
                self.repo.write("modules/{}/{}".format(name, file), "# 添付\n")
        self.repo.write("sfk.toml", fenced(self.text, "toml")[0])
        self.repo.write("refs.bib", fenced(self.text, "bibtex")[0])

    def test_例の検証の行が_バッククォートで引くファイルは_検査を通り_行の欄に出る(self):
        self.place_examples()
        run = self.repo.run("graph", "--json")
        self.assertEqual((run.code, run.json["results"]), (0, []), run)
        linked = [row for row in rows_of(run, "kapitza-pendulum-eom") if row["files"]]
        self.assertEqual(len(linked), 1, run)
        self.assertEqual(linked[0]["files"], [{"name": "eom_check.py", "missing": False, "outdated": False}], run)
        # 行の書き方の節が，その書き方を言う
        self.assertIn("バッククォート", self.sections[ROWS])
        self.assertIn("リンク", self.sections[ROWS])

    def test_方法の中の_ファイルでない語は_警告になるが_行は確度に数えられる(self):
        # 説明の通り：囲んだ語は，全て経路として読まれる．ファイルが無いと警告で，行は数えられる
        self.assertIn("ファイルが無いと，警告になる", self.sections[ROWS])
        module(self.repo, "甲", author="- 甲野, 手計算（`式 3` を確かめた）")
        run = self.repo.run("check", "--json")
        self.assertEqual((run.code, results(run, "warning")), (0, ["verification-file-missing"]), run)
        (row,) = rows_of(run, "甲")
        self.assertIs(row["counted"], True, run)

    def test_自動検証の行の例は_道具が書く行と同じ形で_置けば警告なく読まれる(self):
        examples = [found for block in fenced(self.records, "text") for found in re.finditer("(?m)^" + AUTO_ROW + "$", block)]
        self.assertEqual(len(examples), 1, self.records)
        who, word, path, date, _stamp = examples[0].groups()
        self.assertEqual((word, path), (WORDS["derivation"], "verification/{}_derivation.md".format(date)))
        # 道具が実際に書く行も，同じ形である
        module(self.repo, "甲", derivation="- 段 1")
        written = passed(self, self.repo, "甲", who=who, date=date)
        found = re.fullmatch(AUTO_ROW, written.json["row"])
        self.assertTrue(found, written)
        self.assertEqual(found.groups()[:4], (who, word, path, date))
        self.assertEqual(written.json["report"], "modules/甲/" + path)
        # 書かれた行は，警告なく読まれ，人の手計算と同じ段に数えられる
        run = self.repo.run("check", "--json")
        self.assertEqual((run.code, results(run, "warning"), results(run, "info")), (0, [], []), run)
        (entry,) = [m for m in run.json["modules"] if m["name"] == "甲"]
        self.assertEqual(entry["confidence"]["author"], "手計算・文献との一致確認", run)
        self.assertEqual(entry["confidence"]["third"], "未検証", run)

    def test_置き場と名前は_説明の通り(self):
        said = re.findall(r"`(verification/<日付>_<符号>[^`]*)`", self.records)
        self.assertEqual(
            sorted(set(said)),
            ["verification/<日付>_<符号>.md", "verification/<日付>_<符号>/", "verification/<日付>_<符号>_2.md"],
        )
        module(self.repo, "甲", derivation="- 段 1")

        def place(form, code):
            return "modules/甲/" + form.replace("<日付>", DATE).replace("<符号>", code)

        # 検証レポート
        first = passed(self, self.repo, "甲")
        self.assertEqual(first.json["report"], place("verification/<日付>_<符号>.md", "derivation"))
        # 同じ日に，別の検証者が同じ符号で記録すると，番号を足した名前になる
        second = passed(self, self.repo, "甲", who="乙川")
        self.assertEqual(second.json["report"], place("verification/<日付>_<符号>_2.md", "derivation"))
        # 数値実験のスクリプトと結果は，検証レポートと同じ名前のフォルダ
        pair = pair_of(self.repo.run("verify", "甲", "--method", "numerical", "--json"), "甲", "numerical")
        write_report(self.repo, pair)
        self.repo.write(pair["workspace"] + "/check.py", "print(1)\n")
        third = record(self.repo, "甲", "numerical")
        self.assertEqual(third.code, 0, third)
        self.assertEqual(third.json["moved"], [place("verification/<日付>_<符号>/", "numerical") + "check.py"])
        # `verification/` の下の物は，「添付の節に書かれていないファイル」に出ない
        self.assertIn("添付の節に書かれていないファイル", self.records)
        self.assertEqual(self.repo.run("check", "--json").json["unlisted"], [])

    def test_方法の符号と語の表は_設定の既定の通り(self):
        listed = {row[0].strip("`"): row[1] for row in table(self.records, "方法の符号")}
        self.assertEqual(listed, self.repo.run("config", "--json").json["config"]["verify"])
        self.assertEqual(listed, WORDS)

    def test_検証レポートの節の表は_雛形の節と同じ(self):
        listed = [row[0] for row in table(self.records, "節")]
        self.assertEqual(listed, REPORT_SECTIONS)
        module(self.repo, "甲", derivation="- 段 1")
        pair = prepare(self, self.repo, "甲")
        self.assertEqual(re.findall(r"(?m)^## (.+)$", self.repo.read(pair["report"])), listed)

    def test_道具が使う名前の形を言い_別の形の名前で置いた人の記録は_打ち直しでも残る(self):
        self.assertIn("道具が使う", self.records)
        # 説明が，人の記録の名前の例として挙げる物
        (mine,) = re.findall(r"例：`(verification/[^`<>]+)`", self.records)
        self.assertIsNone(re.fullmatch(r"verification/\d{4}-\d{2}-\d{2}_[a-z]+(_\d+)?\.md", mine))
        module(self.repo, "甲", derivation="- 段 1", author="- 甲野, 手計算（`{}`）".format(mine))
        self.repo.write("modules/甲/" + mine, "自分で確かめた記録\n")
        for _ in range(2):
            passed(self, self.repo, "甲")  # 検証者は，人の行と同じ「甲野」
        self.assertEqual(self.repo.read("modules/甲/" + mine), "自分で確かめた記録\n")
        run = self.repo.run("check", "--json")
        self.assertEqual([row["files"][0]["name"] for row in rows_of(run, "甲")], [mine, "verification/{}_derivation.md".format(DATE)])

    def test_検証の後に導出を変えると_情報が出て_確度は変わらないと言い_その通りである(self):
        self.assertIn("検証の後に，検証の資料が変わった", self.records)
        folder = module(self.repo, "甲", derivation="- 段 1")
        passed(self, self.repo, "甲")
        text = self.repo.read(folder + "/甲.md")
        self.repo.write(folder + "/甲.md", text.replace("- 段 1", "- 段 1 を書き換えた"))
        run = self.repo.run("check", "--json")
        self.assertEqual((results(run, "warning"), results(run, "info")), ([], ["verification-report-outdated"]), run)
        (row,) = rows_of(run, "甲")
        self.assertEqual((row["counted"], row["files"][0]["outdated"]), (True, True), run)

    def test_検証の資料に_引いた文献の_PDF_の経路が入ると言い_PDF_を変えても指紋は変わらないと言い_その通りである(self):
        self.assertRegex(self.records, r"(?m)^  - 文献の節が引く文献の PDF の経路")
        self.assertRegex(self.records, r"文献の PDF を置いても，消しても，差し替えても，[^\n]*変わらない")
        repo = cited_with_pdf(self)
        pair = prepare(self, repo, "甲")
        self.assertIn("`refs/k.pdf`", repo.read(pair["material"]))
        write_report(repo, pair, read="- {}\n- refs/k.pdf".format(pair["material"]))
        self.assertEqual(record(repo, "甲", "literature").code, 0)
        # 検証の後に，文献の PDF を差し替えても，消しても，検査は，検証の資料が変わったと言わない
        for change in (lambda: repo.write("refs/k.pdf", b"%PDF-1.4 replaced"), repo.path("refs/k.pdf").unlink):
            change()
            run = repo.run("check", "--json")
            self.assertEqual((run.code, results(run, "warning"), results(run, "info")), (0, [], []), run)

    def test_設定で変えられる物に_自動検証が行に書く語が在る(self):
        self.assertIn("`[verify]`", self.sections["設定で変えられる物"])
        # 語を変えると，書かれる行の語が変わる
        self.repo.write("sfk.toml", '[verify]\nderivation = "手計算（人工知能）"\n')
        module(self.repo, "甲", derivation="- 段 1")
        self.assertIn(", 手計算（人工知能）（レポート ", passed(self, self.repo, "甲").json["row"])

    def test_書式に無い節の_自動検証での使われ方を言う(self):
        # 検証の資料の但し書きと同じ事を言う：定義を引く為だけに使い，前提には数えない
        (line,) = [line for line in self.sections["節"].splitlines() if line.startswith("- 書式に無い節")]
        self.assertIn("前提には数えない", line)
        module(self.repo, "甲", derivation="- 段 1", extra="\n## 備考\n記号 $x$ は，試料の長さである\n")
        pair = prepare(self, self.repo, "甲")
        material = self.repo.read(pair["material"])
        self.assertIn("記号 $x$ は，試料の長さである", material)
        self.assertIn("前提には数えず", material)


def cited_with_pdf(case):
    """仮の文献 `k`（`.bib` に項目が在り，文献の PDF も在る）を引く，導出が「なし」のモジュール「甲」を持つリポジトリ

    文献の PDF は，見立ての物である（道具は中身を読まない）
    """
    repo = Repo(case)
    repo.write("refs.bib", "@article{k,\n  title = {仮の題},\n  year = {2020},\n  doi = {10.0000/example},\n}\n")
    repo.write("sfk.toml", 'bib = "refs.bib"\n')
    repo.write("refs/k.pdf", b"%PDF-1.4 stand-in")
    module(repo, "甲", references="- k")
    return repo


# マニュアルの節「自動検証」と，その小見出し（見出し 3）．この順で在る
SECTION = "自動検証"
CHECKED, UNCHECKED, ASKING, RESULTS, APPROVALS = "何を確かめるか", "何を確かめないか", "頼み方", "結果の受け取り方", "承認の問い"


def bold_items(text):
    """箇条書きの行頭の，太字の言い出しの一覧"""
    return re.findall(r"(?m)^- \*\*([^*]+)\*\*", text)


class マニュアルの自動検証の節(unittest.TestCase):
    def setUp(self):
        self.text = manual()
        self.body = sections(self.text).get(SECTION, "")
        self.parts = subsections(self.body)

    def test_小見出しが_5_つ_決まった順で在る(self):
        self.assertEqual(list(self.parts), [CHECKED, UNCHECKED, ASKING, RESULTS, APPROVALS])

    def test_確かめる_3_つの観点と_合格の意味を言う(self):
        part = self.parts[CHECKED]
        self.assertEqual(len(bold_items(part)), 3, part)
        for word in ("未定義語", "再現", "隠れた仮定", "合格"):
            self.assertIn(word, part)
        # 合格の条件の全ての在り処として言う説明は，実際に条件の一覧を持つ
        self.assertIn("`python3 sfk record --help`", part)
        self.assertIn("合格の条件", usage_of(Repo(self), "record"))

    def test_確かめない事を_確かめる事と同じ重さで言う(self):
        checked, unchecked = self.parts[CHECKED], self.parts[UNCHECKED]
        # 確かめる事と同じ形（太字で言い出す箇条書き）で，同じ数より多く挙げる
        self.assertGreaterEqual(len(bold_items(unchecked)), len(bold_items(checked)), unchecked)
        # 文献は実在と一致までで，中身の正しさは見ない．留保は確かめた範囲の限り．
        # 独立は指示で守っていて強制ではない．著者検証としてだけ記録し，第三者検証にしない
        for words in (("文献", "中身"), ("留保", "範囲"), ("指示", "申告"), ("著者検証", "第三者検証")):
            lines = [line for line in unchecked.splitlines() if all(word in line for word in words)]
            self.assertTrue(lines, words)

    @NEEDS_EXAMPLE
    def test_頼む文の例のモジュールは_例題に在り_自動検証を用意できる(self):
        (asked,) = fenced(self.parts[ASKING], "text")
        self.assertIn("自動検証して", asked)
        names = sorted(entry.name for entry in (HOME / "modules").iterdir() if entry.is_dir())
        named_modules = [name for name in names if re.search(r"(?<![a-z-]){}(?![a-z-])".format(name), self.parts[ASKING])]
        self.assertTrue([name for name in named_modules if name in asked], asked)
        run = example(self).run("verify", *(named_modules + ["--json"]))
        self.assertEqual(run.code, 0, run)
        self.assertEqual([pair["prepared"] for pair in run.json["pairs"]], [True] * len(named_modules), run)

    @NEEDS_EXAMPLE
    def test_確かめ方の表の語と_選ばない時の既定は_道具の通り(self):
        part = self.parts[ASKING]
        rows = table(part, "確かめ方")
        self.assertEqual([row[0] for row in rows], [WORDS[code] for code in ("derivation", "numerical", "literature")])
        self.assertEqual(Repo(self).run("config", "--json").json["config"]["verify"], WORDS)
        # 選ばなければ，導出の在るモジュールは手計算，導出が「なし」のモジュールは文献との一致確認
        said = re.search(r"選ばなければ，導出の在るモジュールは(\S+?)，導出が「なし」のモジュールは(\S+?)になる", part)
        self.assertTrue(said, part)
        codes = {word: code for code, word in WORDS.items()}
        repo = example(self)
        run = repo.run("verify", "kapitza-pendulum-eom", "kapitza-pendulum", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(
            [pair["method"] for pair in run.json["pairs"]], [codes[said.group(1)], codes[said.group(2)]], run
        )

    def test_合格の時に書かれる物は_節が言う_2_つだけ(self):
        part = self.parts[RESULTS]
        rows = [found for block in fenced(part, "text") for found in re.finditer("(?m)^" + AUTO_ROW + "$", block)]
        self.assertEqual(len(rows), 1, part)
        who, word, path, date, _stamp = rows[0].groups()
        for word_said in ("著者検証の節", "`verification/`", "検証レポート"):
            self.assertIn(word_said, part)
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1", third="- 乙川, 手計算")
        before = under_modules(repo)
        run = passed(self, repo, "甲", who=who, date=date)
        self.assertEqual(changed(before, under_modules(repo)), sorted(["modules/甲/甲.md", "modules/甲/" + path]))
        self.assertEqual(re.fullmatch(AUTO_ROW, run.json["row"]).groups()[:4], (who, word, path, date))

    def test_不合格の時は_何も変わらないと言い_その通りである(self):
        part = self.parts[RESULTS]
        self.assertRegex(part, r"不合格の時は，[^\n]*何も変わらない")
        # 節が挙げる欠けの名前は，道具が人向けの出力に出す見出し
        listed = [row[0] for row in table(part, "欠け")]
        self.assertEqual(
            listed, ["未定義語", "隠れた仮定", "再現できなかった段", "確かめられなかった事", "読んだファイル", "確かめた事"]
        )
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        before = under_modules(repo)
        write_report(
            repo,
            pair,
            read="- {}\n- modules/甲/甲.md".format(pair["material"]),
            checked="なし",
            undefined="- 記号 $x$",
            hidden="- 近似の条件",
            failed="- 段 1",
            unverified="- 文献を読めなかった",
        )
        run = repo.run("record", "甲", "--method", "derivation")
        self.assertEqual(run.code, 1, run)
        # 道具が出す見出しは，節が挙げる 6 つで尽きる（字下げの無い行のうち，最初の行と，検証レポートの経路の行の他）
        headings = [line.split("（")[0] for line in run.stdout.splitlines()[1:] if line[:1] not in (" ", "")]
        self.assertEqual(sorted(headings[:-1]), sorted(listed), run)
        self.assertTrue(headings[-1].startswith("検証レポート："), run)
        self.assertEqual(under_modules(repo), before)

    def test_本文を読めなかった文献の_PDF_を置く案内を言い_道具は_その文と経路を出す(self):
        # 検証の資料に入る物として，引いた文献の PDF を挙げる
        self.assertRegex(self.body.split("\n### ", 1)[0], r"検証の資料に入るのは，[^\n]*文献の PDF")
        part = self.parts[RESULTS]
        (told,) = re.findall(r"「(本文を読めなかった文献が在る時は，[^」]+)」", part)
        self.assertIn("`refs/<名前>.pdf`", part)
        # 文献の PDF が無い時：道具の出力に，マニュアルが言う文と，置く経路が出る（終了コードは変わらない）
        repo = cited_with_pdf(self)
        repo.path("refs/k.pdf").unlink()
        write_report(repo, prepare(self, repo, "甲"))
        run = repo.run("record", "甲", "--method", "literature")
        self.assertEqual(run.code, 0, run)
        self.assertIn(told, run.stdout.splitlines(), run)
        self.assertRegex(run.stdout, r"(?m)^  k：refs/k\.pdf$")
        # 置いてから頼み直すと，案内は出ない
        repo.write("refs/k.pdf", b"%PDF-1.4 stand-in")
        write_report(repo, prepare(self, repo, "甲"))
        run = repo.run("record", "甲", "--method", "literature")
        self.assertEqual(run.code, 0, run)
        self.assertNotIn(told, run.stdout, run)

    def test_作業の置き場として言う経路は_実際の置き場で_不合格で残り_合格で消える(self):
        part = self.parts[RESULTS]
        self.assertIn("`sfk/out/verify/`", part)
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        self.assertTrue(pair["workspace"].startswith("sfk/out/verify/"), pair)
        write_report(repo, pair, failed="- 段 1")
        self.assertEqual(record(repo, "甲").code, 1)
        # 不合格の後も，検査と依存図は，作業の置き場を消さない
        for command in ("check", "graph"):
            self.assertEqual(repo.run(command).code, 0)
        self.assertTrue(repo.path(pair["report"]).is_file())
        write_report(repo, pair)
        self.assertEqual(record(repo, "甲").code, 0)
        self.assertFalse(repo.path(pair["workspace"]).exists())

    def test_承認の問いが挙げる命令と規則は_道具の打ち方と置き場に合う(self):
        part = self.parts[APPROVALS]
        for word in ("Claude Code", "Codex", "`python3 sfk verify …`", "`python3 sfk record …`"):
            self.assertIn(word, part)
        # 省く規則として挙げる物：道具の命令と，作業の置き場への書き込み
        for rule in ("`Bash(python3 sfk *)`", "`Edit(sfk/out/**)`"):
            self.assertIn(rule, part)
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        for field in ("material", "report", "workspace"):
            self.assertTrue(pair[field].startswith("sfk/out/"), pair)
        # Codex の設定は，利用者が自分で足す物で，道具は足さない
        (setting,) = fenced(part, "toml")
        self.assertEqual(setting.split(), ["[sandbox_workspace_write]", "network_access", "=", "true"])
        self.assertRegex(part, r"道具は，この設定を足さず，変えない")

    def test_節の中に_端末で打つ命令の塊は無い(self):
        # 自動検証は，人工知能に頼んで行う．マニュアルの命令を上から打つテストは，この節を通らない
        self.assertEqual(fenced(self.body, "sh"), [])


class マニュアルの他の節の_自動検証で変わる所(unittest.TestCase):
    def setUp(self):
        self.text = manual()
        self.body = sections(self.text)

    def test_道具がモジュールに書く所を_自動検証の_2_つだけと言う(self):
        part = self.body["これは何か"]
        self.assertNotIn("道具は，モジュールの `.md` を読むだけで，書き換えない", self.text)
        (line,) = [line for line in part.splitlines() if "道具がモジュールに書く" in line]
        for word in ("自動検証が合格した時だけ", "著者検証の節の検証の行", "`verification/`"):
            self.assertIn(word, line)
        # 検査と依存図は，モジュールの根の下を変えない
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        before = under_modules(repo)
        for command in ("check", "graph", "stamp", "config"):
            self.assertEqual(repo.run(command).code, 0)
        self.assertEqual(under_modules(repo), before)

    def test_例題の節が_検証レポートの開き方を言う(self):
        part = self.body["例題の依存図を見る"]
        self.assertIn("検証レポート", part)
        self.assertIn("リンク", part)

    def test_検証を記録する所が_方法の中の経路と_自動検証を言う(self):
        part = subsections(self.body["自分のモジュールを書く"])["検証を記録する"]
        self.assertIn("バッククォート", part)
        self.assertIn("「自動検証」", part)

    def test_設定の節が_自動検証が行に書く語の項目を言う(self):
        part = self.body["設定で変える"]
        self.assertIn("`[verify]`", part)
        self.assertIn("[verify]", Repo(self).run("config").stdout)

    def test_更新の節が言う警告は_ファイルでない語をバッククォートで書いた行に出る(self):
        part = subsections(self.body["更新と削除"])["更新"]
        (code,) = set(re.findall(r"`(verification-[a-z-]+)`", part))
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 手計算（`式 3` を確かめた）")
        run = repo.run("check", "--json")
        self.assertEqual((run.code, results(run, "warning")), (0, [code]), run)
        (entry,) = run.json["modules"]
        self.assertEqual(entry["confidence"]["author"], "手計算・文献との一致確認", run)

    def test_削除の後に_検証レポートは残り_作業の置き場は消える(self):
        part = subsections(self.body["更新と削除"])["削除"]
        self.assertIn("`verification/`", part)
        self.assertIn("作業の置き場", part)
        target = Repo(self, tool=False)
        self.assertEqual(distribution(self).run("install", target.root).code, 0)
        module(target, "甲", derivation="- 段 1")
        report = passed(self, target, "甲").json["report"]
        pair = pair_of(target.run("verify", "甲", "--method", "numerical", "--json"), "甲", "numerical")
        self.assertTrue(target.path(pair["workspace"]).is_dir())
        self.assertEqual(target.run("uninstall", "--apply").code, 0)
        self.assertTrue(target.path(report).is_file())
        self.assertFalse(target.path(pair["workspace"]).exists())

    def test_道具を直す節が_手順の文書と_合否の規則の在り処を言う(self):
        part = self.body["道具を直す"]
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        procedure = prepare(self, repo, "甲")["procedure"]
        self.assertIn("`{}`".format(procedure), part)
        # 合否の規則の在り処は，`record --help` が言う物と同じ
        (rules,) = set(re.findall(r"`(sfk/(?:[a-z_]+/)*[a-z_]+\.py)`", part))
        self.assertIn("合否の規則は {} に在る".format(rules), usage_of(repo, "record"))
        self.assertTrue(repo.path(rules).is_file())

    def test_避ける語を使っていない(self):
        texts = {"MANUAL.md": self.text, "FORMAT.md": Repo(self).read(FORMAT)}
        for name, text in texts.items():
            for word in ("レベル", "報告書", "信頼度", "種別"):
                with self.subTest(document=name, word=word):
                    self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
