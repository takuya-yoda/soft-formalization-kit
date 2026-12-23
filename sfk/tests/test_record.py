"""自動検証の記録：`record` が，合格の検証レポートを確かめて，著者検証の節に行を書き，検証レポートを置く

一時のリポジトリで，`verify` を打ち，出力が言う経路に検証レポートを手で書いてから，
`python3 sfk record <モジュール> --method derivation --json` を打って，終了コード，JSON，書かれたファイルだけを見る．
通しの形の補助は `verifying.py` に在る．用意の側（検証の資料，雛形）は `test_verify.py`
"""
import re
import unittest

from sample import found, module, results, text_of
from support import Repo
from verifying import DATE, WHO, changed, passed, prepare, record, report_text, section, stamp, under_modules, write_report

# 既定の検証レポート（`verifying.py` の `WHO` と `DATE`）で，モジュールのフォルダに置かれる検証レポート
PLACED = "verification/{}_derivation.md".format(DATE)


def expected_row(case, repo, name, who=WHO, date=DATE):
    """書かれるはずの検証の行．検証の印は，`stamp` の表示から取る"""
    return "- {}, 手計算（レポート `verification/{}_derivation.md`）, {}, {}".format(
        who, date, date, stamp(case, repo, name)
    )


def rows(repo, name, title="著者検証"):
    """正本の検証の節の，箇条書きの行の一覧"""
    return [line for line in section(repo, name, title).splitlines() if line.startswith("- ")]


class 合格の記録(unittest.TestCase):
    def test_著者検証の節に_行が_1_つ増える(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair)
        run = record(repo, "甲")
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        self.assertEqual(rows(repo, "甲"), [expected_row(self, repo, "甲")])

    def test_検証者と日付は_検証レポートの対象の節の物(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", who="Claude Opus 5.5", date="2026-11-30")
        self.assertEqual(rows(repo, "甲"), [expected_row(self, repo, "甲", "Claude Opus 5.5", "2026-11-30")])
        self.assertIn("modules/甲/verification/2026-11-30_derivation.md", repo.files())

    def test_検証レポートが_モジュールのフォルダの下の_verification_に在る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        written = repo.path(write_report(repo, pair, extra="## 途中の計算\n\n$1 + 1 = 2$\n")).read_bytes()
        self.assertEqual(record(repo, "甲").code, 0)
        # 置かれた検証レポートは，書かれた物と 1 バイトも違わない
        self.assertEqual(repo.path("modules/甲/" + PLACED).read_bytes(), written)

    def test_JSON_は_合否と_書いた行と_検証レポートの経路を持つ(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        run = passed(self, repo, "甲")
        self.assertEqual(
            {key: run.json[key] for key in ("module", "method", "passed", "row", "report")},
            {
                "module": "甲",
                "method": "derivation",
                "passed": True,
                "row": expected_row(self, repo, "甲"),
                "report": "modules/甲/" + PLACED,
            },
            run,
        )
        self.assertTrue(run.json["ok"], run)

    def test_人向けの出力は_合格と_書いた行と_検証レポートの経路を言う(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        write_report(repo, prepare(self, repo, "甲"))
        run = repo.run("record", "甲", "--method", "derivation")
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        for word in ("合格", expected_row(self, repo, "甲"), "modules/甲/" + PLACED):
            self.assertIn(word, run.stdout, run)
        self.assertTrue(run.stdout.endswith("\n") and not run.stdout.endswith("\n\n"), run)

    def test_フォルダ名に接頭辞の在るモジュールにも_記録する(self):
        repo = Repo(self)
        repo.write("sfk.toml", '[[attribute]]\nname = "結果"\ncolor = "#00b894"\nprefix = "res"\n')
        module(repo, "甲", folder="res_甲", derivation="- 段 1")
        run = passed(self, repo, "甲")
        self.assertEqual(run.json["report"], "modules/res_甲/" + PLACED, run)
        self.assertIn(run.json["report"], repo.files())


class 著者検証の節の書き方(unittest.TestCase):
    def test_節が_なし_か_未検証_だけの時は_その中身が行と入れ替わる(self):
        for body in ("未検証", "なし", "- 未検証", "- なし"):
            with self.subTest(body=body):
                repo = Repo(self)
                module(repo, "甲", derivation="- 段 1", author=body)
                passed(self, repo, "甲")
                self.assertEqual(section(repo, "甲", "著者検証"), expected_row(self, repo, "甲"))

    def test_先に人が書いた行は残り_新しい行が後ろに足される(self):
        repo = Repo(self)
        human = "- 乙川, 数値実験, 2026-12-01\n- 丙田, 手計算"
        module(repo, "甲", derivation="- 段 1", author=human)
        passed(self, repo, "甲")
        self.assertEqual(section(repo, "甲", "著者検証"), human + "\n" + expected_row(self, repo, "甲"))

    def test_節の見出しだけの時は_見出しの次に行が入る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1", author="")
        passed(self, repo, "甲")
        self.assertEqual(section(repo, "甲", "著者検証"), expected_row(self, repo, "甲"))


class 正本の他は変わらない(unittest.TestCase):
    """著者検証の節の行の他は，1 バイトも変わらない．書かれるはずの正本を，元のバイトの並びから作って比べる"""

    def assert_only_row_added(self, repo, before, old, new):
        """正本が，元のバイトの並び `before` の，`old` を `new`（`{row}` が書かれた行）に替えた物と同じ"""
        self.assertEqual(before.count(old), 1)
        row = expected_row(self, repo, "甲").encode("utf-8")
        self.assertEqual(repo.path("modules/甲/甲.md").read_bytes(), before.replace(old, new.replace(b"{row}", row)))

    def test_未検証を入れ替える時_他の節は_1_バイトも変わらない(self):
        repo = Repo(self)
        module(
            repo, "甲", summary="要約  ", derivation="- 段 1\n\n\n- 段 2", third="- 乙川, 手計算",
            attachments="なし", references="なし", extra="\n\n## 書式に無い節\n末尾に空白 \n",
        )
        before = repo.path("modules/甲/甲.md").read_bytes()
        passed(self, repo, "甲")
        self.assert_only_row_added(repo, before, "## 著者検証\n未検証\n".encode("utf-8"), "## 著者検証\n{row}\n".encode("utf-8"))

    def test_行を足す時_先の行と他の節は_1_バイトも変わらない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1", author="- 乙川, 手計算  \n\n", third="- 丙田, 手計算")
        before = repo.path("modules/甲/甲.md").read_bytes()
        passed(self, repo, "甲")
        self.assert_only_row_added(
            repo, before, "- 乙川, 手計算  \n".encode("utf-8"), "- 乙川, 手計算  \n{row}\n".encode("utf-8")
        )

    def test_改行が_CRLF_の正本は_CRLF_のまま(self):
        repo = Repo(self)
        text = text_of("甲", derivation="- 段 1", author="- 乙川, 手計算").replace("\n", "\r\n")
        repo.write("modules/甲/甲.md", text)
        before = text.encode("utf-8")
        passed(self, repo, "甲")
        self.assert_only_row_added(
            repo, before, "- 乙川, 手計算\r\n".encode("utf-8"), "- 乙川, 手計算\r\n{row}\r\n".encode("utf-8")
        )

    def test_先頭に_BOM_の在る正本は_BOM_のまま(self):
        repo = Repo(self)
        before = b"\xef\xbb\xbf" + text_of("甲", derivation="- 段 1").encode("utf-8")
        repo.write("modules/甲/甲.md", before)
        passed(self, repo, "甲")
        self.assert_only_row_added(repo, before, "## 著者検証\n未検証\n".encode("utf-8"), "## 著者検証\n{row}\n".encode("utf-8"))

    def test_著者検証が最後の節で_末尾に改行が無い正本(self):
        repo = Repo(self)
        head = "# 甲\n\n## 属性\n- 結果\n\n## 前提\nなし\n\n## 導出\n- 段 1\n\n## 主張\n主張の文\n\n## 第三者検証\n未検証\n\n"
        for tail, wanted in (("## 著者検証\n- 乙川, 手計算", "## 著者検証\n- 乙川, 手計算\n{row}"), ("## 著者検証\n未検証", "## 著者検証\n{row}")):
            with self.subTest(tail=tail):
                before = (head + tail).encode("utf-8")
                repo.write("modules/甲/甲.md", before)
                passed(self, repo, "甲")
                self.assert_only_row_added(repo, before, tail.encode("utf-8"), wanted.encode("utf-8"))
                repo.path("modules/甲/" + PLACED).unlink()

    def test_囲まれたコードの中の見出しは_節として読まない(self):
        repo = Repo(self)
        fenced = "- 段 1\n\n```markdown\n## 著者検証\n未検証\n```"
        module(repo, "甲", derivation=fenced)
        passed(self, repo, "甲")
        text, row = repo.read("modules/甲/甲.md"), expected_row(self, repo, "甲")
        # コードの中の「未検証」は残り，行は，主張の後ろの，本当の著者検証の節に入る
        self.assertIn(fenced, text)
        self.assertEqual(text.count(row), 1)
        self.assertGreater(text.index(row), text.index("## 主張"))

    def test_第三者検証の節は変わらない(self):
        for third in ("未検証", "- 丙田, 手計算, 2026-12-01"):
            with self.subTest(third=third):
                repo = Repo(self)
                module(repo, "甲", derivation="- 段 1", third=third)
                passed(self, repo, "甲")
                self.assertEqual(section(repo, "甲", "第三者検証"), third)

    def test_モジュールの根の下で変わるのは_正本と_置かれた検証レポートだけ(self):
        repo = Repo(self)
        module(repo, "乙")
        module(repo, "甲", premises="- `乙`", derivation="- 段 1", attachments="- ノート `note.md`")
        repo.write("modules/甲/note.md", "ノート\n")
        repo.write("modules/甲/verification/人が置いた物.md", "人が置いた物\n")
        before = under_modules(repo)
        passed(self, repo, "甲")
        self.assertEqual(changed(before, under_modules(repo)), ["modules/甲/" + PLACED, "modules/甲/甲.md"])


class 記録の後の検査(unittest.TestCase):
    def test_著者検証の確度が_手計算の段になり_警告が出ない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲")
        run = repo.run("check", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((results(run, "error"), results(run, "warning")), ([], []), run)
        (entry,) = run.json["modules"]
        self.assertEqual(entry["confidence"], {"author": "手計算・文献との一致確認", "third": "未検証"}, run)
        (row,) = entry["verification"]["author"]
        self.assertEqual(
            (row["who"], row["date"], row["stamp"], row["counted"], row["stale"]),
            (WHO, DATE, stamp(self, repo, "甲"), True, False),
            run,
        )
        # 置かれた検証レポートは，「添付の節に書かれていないファイル」に出ない
        self.assertEqual(run.json["unlisted"], [], run)

    def test_前提を引くモジュールでも_行の印は_今の検証の印と合う(self):
        repo = Repo(self)
        module(repo, "乙", claim="乙の主張")
        module(repo, "甲", premises="- `乙`", derivation="- 段 1")
        passed(self, repo, "甲")
        run = repo.run("check", "--json")
        self.assertEqual(found(run, "verification-stale"), [], run)


class 記録しない時(unittest.TestCase):
    """合格でない検証レポートと，読めない検証レポートでは，モジュールの根の下に何も書かない"""

    def test_合格でない検証レポートは_終了コード_1_で_何も書かない(self):
        cases = [
            dict(undefined="- 記号 $x$ の定義が無い"),
            dict(hidden="- 小角の近似"),
            dict(failed="- 段 2 から段 3"),
            dict(unverified="- 積分の値"),
            dict(checked="なし"),
        ]
        for parts in cases:
            with self.subTest(parts=parts):
                repo = Repo(self)
                module(repo, "甲", derivation="- 段 1")
                pair = prepare(self, repo, "甲")
                write_report(repo, pair, **parts)
                before = under_modules(repo)
                run = record(repo, "甲")
                self.assertEqual(run.code, 1, run)
                self.assertEqual((run.json["passed"], run.json["row"]), (False, None), run)
                self.assertEqual(changed(before, under_modules(repo)), [])
                # 検証レポートは，作業の置き場に残る
                self.assertEqual(run.json["report"], pair["report"], run)
                self.assertIn(pair["report"], repo.files())

    def test_節が空か_欠けている検証レポートは_記録しない(self):
        for parts in (dict(undefined=""), dict(hidden=None), dict(checked=""), dict(unverified=None)):
            with self.subTest(parts=parts):
                repo = Repo(self)
                module(repo, "甲", derivation="- 段 1")
                write_report(repo, prepare(self, repo, "甲"), **parts)
                before = under_modules(repo)
                self.assertNotEqual(record(repo, "甲").code, 0)
                self.assertEqual(changed(before, under_modules(repo)), [])

    def test_verify_の後にモジュールを書き換えると_終了コード_2_で_verify_から打ち直す様に言う(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        write_report(repo, prepare(self, repo, "甲"))
        module(repo, "甲", derivation="- 段 1", claim="書き換えた主張")
        before = under_modules(repo)
        run = record(repo, "甲")
        self.assertEqual(run.code, 2, run)
        self.assertIn("python3 sfk verify 甲", run.json["reason"], run)
        self.assertEqual(changed(before, under_modules(repo)), [])

    def test_対象の節が_今の検証の資料と合わない検証レポートは_終了コード_2(self):
        cases = (dict(fingerprint="0" * 16), dict(module="乙"), dict(method="numerical"), dict(subject=False))
        for parts in cases:
            with self.subTest(parts=parts):
                repo = Repo(self)
                module(repo, "甲", derivation="- 段 1")
                module(repo, "乙", derivation="- 段 1")
                write_report(repo, prepare(self, repo, "甲"), **parts)
                before = under_modules(repo)
                self.assertEqual(record(repo, "甲").code, 2)
                self.assertEqual(changed(before, under_modules(repo)), [])

    def test_検証者が空か_行を壊す字を含む検証レポートは_終了コード_2(self):
        for who in ("", "甲野, 乙川", "甲野，乙川", "`甲野`", "甲野\n  乙川"):
            with self.subTest(who=who):
                repo = Repo(self)
                module(repo, "甲", derivation="- 段 1")
                write_report(repo, prepare(self, repo, "甲"), who=who)
                before = under_modules(repo)
                self.assertEqual(record(repo, "甲").code, 2)
                self.assertEqual(changed(before, under_modules(repo)), [])

    def test_日付が_日付の形でない検証レポートは_終了コード_2(self):
        for date in ("", "12 月 23 日", "../2026-12-23"):
            with self.subTest(date=date):
                repo = Repo(self)
                module(repo, "甲", derivation="- 段 1")
                write_report(repo, prepare(self, repo, "甲"), date=date)
                before = repo.files()
                self.assertEqual(record(repo, "甲").code, 2)
                self.assertEqual(repo.files(), before)

    def test_留保だけが在る検証レポートは_合格する(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        run = passed(self, repo, "甲", reservations="- 公式集の積分に頼った")
        self.assertTrue(run.json["passed"], run)

    def test_雛形のままの検証レポートは_記録しない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        prepare(self, repo, "甲")
        before = under_modules(repo)
        run = record(repo, "甲")
        self.assertNotEqual(run.code, 0, run)
        self.assertEqual(changed(before, under_modules(repo)), [])

    def test_検証レポートが無い時は_終了コード_2_で_verify_を先に打つ様に言う(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        before = repo.files()
        run = record(repo, "甲")
        self.assertEqual(run.code, 2, run)
        self.assertIn("python3 sfk verify 甲", run.json["reason"], run)
        self.assertEqual(repo.files(), before)

    def test_無いモジュールと_知らない符号は_終了コード_2(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        write_report(repo, prepare(self, repo, "甲"))
        before = under_modules(repo)
        run = record(repo, "無い")
        self.assertEqual((run.code, run.json["unknown"]), (2, ["無い"]), run)
        run = record(repo, "甲", "知らない")
        self.assertEqual(run.code, 2, run)
        run = repo.run("record", "甲", "--json")
        self.assertEqual(run.code, 2, run)
        self.assertIn("--method", run.json["reason"], run)
        self.assertEqual(changed(before, under_modules(repo)), [])

    def test_同じ名前のファイルが既に在る時は_それを上書きしない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        repo.write("modules/甲/" + PLACED, "先に在った物\n")
        write_report(repo, prepare(self, repo, "甲"))
        record(repo, "甲")
        self.assertEqual(repo.read("modules/甲/" + PLACED), "先に在った物\n")


class 雛形からの通し(unittest.TestCase):
    def test_道具が作った雛形を埋めた検証レポートで_記録できる(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        text = repo.read(pair["report"])
        # 検証する人工知能がする様に，検証者を埋め，見出しの下に中身を書く
        text = text.replace("- 検証者：", "- 検証者：" + WHO)
        fills = {"読んだファイル": "- " + pair["material"], "確かめた事": "- 導出を追った"}
        for title in re.findall(r"(?m)^## (.+)$", text):
            if title != "対象":
                text = text.replace("## {}\n".format(title), "## {}\n\n{}\n".format(title, fills.get(title, "なし")))
        repo.write(pair["report"], text)
        run = record(repo, "甲")
        self.assertEqual(run.code, 0, run)
        date = re.search(r"(?m)^- 日付：(.+)$", text).group(1)
        self.assertEqual(rows(repo, "甲"), [expected_row(self, repo, "甲", WHO, date)])

    def test_補助が作る検証レポートは_雛形と同じ節を_同じ順で持つ(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        pattern = r"(?m)^## (.+)$"
        self.assertEqual(re.findall(pattern, report_text(pair)), re.findall(pattern, repo.read(pair["report"])))


class サブコマンドの説明(unittest.TestCase):
    """`--help` が言う事と，道具が実際に出す物が，食い違わない事"""

    COMMON = {"command", "version", "ok", "reason"}

    def assert_help_names_fields(self, repo, name, run):
        usage = repo.run(name, "--help")
        self.assertEqual(usage.code, 0, usage)
        fields = set(run.json) - self.COMMON
        for entry in run.json.get("pairs", []):
            fields |= set(entry)
        self.assertTrue(fields, run)
        for field in sorted(fields):
            self.assertRegex(usage.stdout, r"(?<![A-Za-z_]){}(?![A-Za-z_])".format(field), (name, field))

    def test_verify_と_record_の_help_が_json_の欄を全て言う(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        run = repo.run("verify", "甲", "--json")
        self.assert_help_names_fields(repo, "verify", run)
        self.assert_help_names_fields(repo, "verify", repo.run("verify", "無い", "--json"))
        write_report(repo, run.json["pairs"][0], undefined="- 記号")
        self.assert_help_names_fields(repo, "record", record(repo, "甲"))
        write_report(repo, run.json["pairs"][0])
        self.assert_help_names_fields(repo, "record", record(repo, "甲"))
        self.assert_help_names_fields(repo, "record", record(repo, "無い"))

    def test_help_が_方法の符号と_終了コードの意味を言う(self):
        repo = Repo(self)
        for name in ("verify", "record"):
            usage = repo.run(name, "--help").stdout
            self.assertIn("derivation", usage, name)
            self.assertIn("終了コード", usage, name)

    def test_record_の_help_が_合格の条件を_節ごとに言う(self):
        usage = Repo(self).run("record", "--help").stdout
        for title in ("確かめた事", "未定義語", "隠れた仮定", "再現できなかった段", "確かめられなかった事", "留保"):
            self.assertRegex(usage, r"(?m)^  {}\s+\S".format(title))

    def test_json_は_サブコマンドの前に書いても同じ(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        run = repo.run("verify", "甲", "--json")
        before = repo.run("--json", "verify", "甲")
        self.assertEqual((before.code, before.json), (run.code, run.json), before)
        self.assertEqual(tuple(run.json)[:3], ("command", "version", "ok"), run)


if __name__ == "__main__":
    unittest.main()
