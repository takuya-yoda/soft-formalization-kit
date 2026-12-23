"""自動検証の打ち直し：`record` が，前の自動検証の行を，新しい行に置き換える

一時のリポジトリで，`verify` → 検証レポートを手で書く → `record` の通しを 2 度打って，著者検証の節の行，
`verification/` の下のファイル，`record` の JSON だけを見る．通しの形の補助は `verifying.py` に在る．
1 度目の記録（行の形，正本の他が変わらない事）は `test_record.py`

置き換えるのは，検証者が同じで，方法の中の経路が，同じ符号の検証レポートを指す行だけである．
別の符号の行と，同じ名前のフォルダは，その形の行・ファイル・フォルダを，テストが先に置いて確かめる
（方法の符号が増えても，同じテストが通る）．`numerical` の打ち直し（スクリプトと結果を置いたフォルダごと
置き換わる事）だけは，`record --method numerical` を 2 度打って確かめる
"""
import unittest

from sample import found, module, results, text_of
from support import Repo
from verifying import DATE, WHO, changed, passed, prepare, record, section, stamp, under_modules, write_report

# 打ち直しの前の記録の日付．既定の日付（`verifying.py` の `DATE`）より前
BEFORE = "2026-12-01"


def placed(date=DATE, code="derivation", number=None):
    """検証レポートを置く経路（モジュールのフォルダからの相対）．`number` は，名前に足す番号"""
    return "verification/{}_{}{}.md".format(date, code, "" if number is None else "_{}".format(number))


def row_of(who, date, place, mark, word="手計算"):
    """自動検証の行．`place` は検証レポートの経路，`mark` は検証の印"""
    return "- {}, {}（レポート `{}`）, {}, {}".format(who, word, place, date, mark)


def rows(repo, name="甲"):
    """正本の著者検証の節の，箇条書きの行の一覧"""
    return [line for line in section(repo, name, "著者検証").splitlines() if line.startswith("- ")]


def reports(repo, name="甲"):
    """モジュールのフォルダの `verification/` の下の全てのファイル（モジュールのフォルダからの相対）"""
    head = "modules/{}/".format(name)
    return sorted(path[len(head) :] for path in repo.files() if path.startswith(head + "verification/"))


def numerical(case, repo, files, **parts):
    """モジュール「甲」に，`numerical` の通しを打つ：`verify` → 作業の置き場に `files`（相対の経路 → 中身）を書く →
    合格の検証レポート → `record`．`record` の終了コード 0 を確かめて，その `Run` を返す．`parts` は検証レポートの引数"""
    pair = prepare(case, repo, "甲", "--method", "numerical")
    for path, content in files.items():
        repo.write("{}/{}".format(pair["workspace"], path), content)
    write_report(repo, pair, **parts)
    run = record(repo, "甲", "numerical")
    case.assertEqual(run.code, 0, run)
    return run


def rewrite_claim(repo, text, **parts):
    """モジュール「甲」の主張を書き換える（検証の印が変わる）．著者検証の節は，今の中身のまま"""
    parts.setdefault("author", section(repo, "甲", "著者検証"))
    module(repo, "甲", derivation="- 段 1", claim=text, **parts)


class 同じ検証者と同じ符号の打ち直し(unittest.TestCase):
    def test_行は_1_つのままで_日付と検証の印と経路が新しい物になる(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", date=BEFORE)
        old = stamp(self, repo, "甲")
        self.assertEqual(rows(repo), [row_of(WHO, BEFORE, placed(BEFORE), old)])
        rewrite_claim(repo, "直した主張")
        passed(self, repo, "甲", date=DATE)
        new = stamp(self, repo, "甲")
        self.assertNotEqual(new, old)
        self.assertEqual(rows(repo), [row_of(WHO, DATE, placed(DATE), new)])

    def test_古い検証レポートのファイルが消える(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", date=BEFORE)
        self.assertEqual(reports(repo), [placed(BEFORE)])
        passed(self, repo, "甲", date=DATE)
        self.assertEqual(reports(repo), [placed(DATE)])

    def test_古い検証レポートと同じ名前のフォルダも消える(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", date=BEFORE)
        # 数値実験のスクリプトと結果が置かれる形：検証レポートと同じ名前のフォルダ
        repo.write("modules/甲/verification/{}_derivation/run.py".format(BEFORE), "print(1)\n")
        repo.write("modules/甲/verification/{}_derivation/結果/out.csv".format(BEFORE), "1\n")
        passed(self, repo, "甲", date=DATE)
        self.assertEqual(reports(repo), [placed(DATE)])
        self.assertFalse(repo.path("modules/甲/verification/{}_derivation".format(BEFORE)).exists())

    def test_日付が同じ時は_同じ名前のファイルが新しい中身になる(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", checked="- 1 度目に確かめた事")
        repo.write("modules/甲/verification/{}_derivation/run.py".format(DATE), "print(1)\n")
        run = passed(self, repo, "甲", checked="- 2 度目に確かめた事")
        self.assertEqual(run.json["report"], "modules/甲/" + placed(), run)
        self.assertEqual(reports(repo), [placed()])
        self.assertIn("2 度目に確かめた事", repo.read("modules/甲/" + placed()))
        self.assertEqual(rows(repo), [row_of(WHO, DATE, placed(), stamp(self, repo, "甲"))])

    def test_検証の印が食い違った自動検証の行も置き換わり_警告が消える(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", date=BEFORE)
        rewrite_claim(repo, "直した主張")
        run = repo.run("check", "--json")
        self.assertEqual(len(found(run, "verification-stale")), 1, run)
        self.assertEqual(run.json["modules"][0]["confidence"]["author"], "未検証", run)
        passed(self, repo, "甲", date=DATE)
        run = repo.run("check", "--json")
        self.assertEqual((results(run, "error"), results(run, "warning")), ([], []), run)
        self.assertEqual(run.json["modules"][0]["confidence"]["author"], "手計算・文献との一致確認", run)
        self.assertEqual(len(run.json["modules"][0]["verification"]["author"]), 1, run)


class 数値実験の打ち直し(unittest.TestCase):
    """`numerical` は，検証レポートと同じ名前のフォルダに，スクリプトと結果を持つ．打ち直しで，フォルダごと置き換わる"""

    def folder(self, date=DATE):
        return "verification/{}_numerical".format(date)

    def test_古い行が置き換わり_古い検証レポートと同じ名前のフォルダが消え_新しいフォルダにスクリプトが在る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        # 別の符号（`derivation`）の行と検証レポートは，`numerical` の打ち直しで変わらない
        passed(self, repo, "甲", date=BEFORE)
        mark = stamp(self, repo, "甲")
        other = row_of(WHO, BEFORE, placed(BEFORE), mark)
        old = numerical(self, repo, {"old.py": "print(1)\n", "結果/out.csv": "1\n"}, date=BEFORE)
        gone = self.folder(BEFORE)
        self.assertEqual(rows(repo), [other, row_of(WHO, BEFORE, placed(BEFORE, "numerical"), mark, word="数値実験")])
        self.assertEqual(
            reports(repo), sorted([placed(BEFORE), gone + ".md", gone + "/old.py", gone + "/結果/out.csv"])
        )
        run = numerical(self, repo, {"new.py": "print(2)\n"}, date=DATE)
        kept = self.folder(DATE)
        self.assertEqual(rows(repo), [other, row_of(WHO, DATE, placed(DATE, "numerical"), mark, word="数値実験")])
        self.assertEqual(reports(repo), sorted([placed(BEFORE), kept + ".md", kept + "/new.py"]))
        self.assertEqual(repo.read("modules/甲/" + kept + "/new.py"), "print(2)\n")
        self.assertEqual(run.json["replaced"], [old.json["row"]], run)
        self.assertEqual(run.json["removed"], ["modules/甲/" + gone + ".md", "modules/甲/" + gone], run)
        self.assertEqual(run.json["moved"], ["modules/甲/" + kept + "/new.py"], run)

    def test_日付が同じ時は_フォルダの中が新しい物だけになり_置き直したフォルダは_消した経路に出ない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        numerical(self, repo, {"old.py": "print(1)\n"})
        run = numerical(self, repo, {"new.py": "print(2)\n"})
        kept = self.folder()
        self.assertEqual(reports(repo), [kept + ".md", kept + "/new.py"])
        self.assertEqual((run.json["removed"], run.json["moved"]), ([], ["modules/甲/" + kept + "/new.py"]), run)

    def test_日付が同じでも_新しいスクリプトが無い時は_古いフォルダが消え_消した経路に出る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        numerical(self, repo, {"old.py": "print(1)\n"})
        run = numerical(self, repo, {})
        kept = self.folder()
        self.assertEqual(reports(repo), [kept + ".md"])
        self.assertEqual((run.json["removed"], run.json["moved"]), (["modules/甲/" + kept], []), run)


class 置き換えない行(unittest.TestCase):
    """他の検証者の行，他の符号の行，人が書いた行には触れない．行が並ぶ"""

    def test_別の検証者で記録すると_行が_2_つ並び_前の行と検証レポートは残る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", who="甲野", date=BEFORE)
        first = repo.path("modules/甲/" + placed(BEFORE)).read_bytes()
        passed(self, repo, "甲", who="乙川", date=DATE)
        mark = stamp(self, repo, "甲")
        self.assertEqual(
            rows(repo), [row_of("甲野", BEFORE, placed(BEFORE), mark), row_of("乙川", DATE, placed(DATE), mark)]
        )
        self.assertEqual(reports(repo), [placed(BEFORE), placed(DATE)])
        self.assertEqual(repo.path("modules/甲/" + placed(BEFORE)).read_bytes(), first)

    def test_検証者の名前が_前の行の名前を含むだけの時は_別の検証者(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", who="Claude Opus 5.5", date=BEFORE)
        passed(self, repo, "甲", who="Claude Opus 5", date=DATE)
        self.assertEqual(len(rows(repo)), 2)
        self.assertEqual(reports(repo), [placed(BEFORE), placed(DATE)])

    def test_別の符号の行は残り_行が_2_つ並ぶ(self):
        repo = Repo(self)
        other = row_of(WHO, BEFORE, placed(BEFORE, "numerical"), "@00000000", word="数値実験")
        module(repo, "甲", derivation="- 段 1", author=other)
        # 別の符号の検証レポートと，同じ名前のフォルダ（数値実験のスクリプト）
        repo.write("modules/甲/" + placed(BEFORE, "numerical"), "別の符号の検証レポート\n")
        repo.write("modules/甲/verification/{}_numerical/run.py".format(BEFORE), "print(1)\n")
        before = under_modules(repo)
        passed(self, repo, "甲", date=BEFORE)
        self.assertEqual(rows(repo), [other, row_of(WHO, BEFORE, placed(BEFORE), stamp(self, repo, "甲"))])
        self.assertEqual(
            changed(before, under_modules(repo)), ["modules/甲/" + placed(BEFORE), "modules/甲/甲.md"]
        )

    def test_人が書いた行は_検証者が同じでも_置き換わらない(self):
        human = [
            # 経路の無い行
            "- {}, 手計算, 2026-11-30".format(WHO),
            # verification/ の他を指す経路の行
            "- {}, 手計算（ノート `notes/2026-11-30_derivation.md`）, 2026-11-30".format(WHO),
            # verification/ の下でも，符号の名前のファイルでない物を指す行
            "- {}, 手計算（メモ `verification/メモ.md`）".format(WHO),
            "- {}, 手計算（`verification/sub/2026-11-30_derivation.md`）".format(WHO),
            "- {}, 手計算（`verification/2026-11-30_derivation.txt`）".format(WHO),
            "- {}, 手計算（`old/verification/2026-11-30_derivation.md`）".format(WHO),
            "- {}, 手計算（`verification/2026-11-30_derivation.md.bak`）".format(WHO),
            # 検証者の欄でなく，方法の中に名前が在るだけの行
            "- 乙川, {} と手計算（`verification/2026-11-30_derivation.md`）".format(WHO),
        ]
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1", author="\n".join(human))
        for path in ("notes/2026-11-30_derivation.md", "verification/メモ.md", "verification/2026-11-30_derivation.md"):
            repo.write("modules/甲/" + path, "人が置いた物\n")
        before = under_modules(repo)
        passed(self, repo, "甲")
        self.assertEqual(rows(repo), human + [row_of(WHO, DATE, placed(), stamp(self, repo, "甲"))])
        self.assertEqual(changed(before, under_modules(repo)), ["modules/甲/" + placed(), "modules/甲/甲.md"])

    def test_第三者検証の節の_同じ形の行には触れない(self):
        repo = Repo(self)
        third = row_of(WHO, BEFORE, placed(BEFORE), "@00000000")
        module(repo, "甲", derivation="- 段 1", third=third)
        repo.write("modules/甲/" + placed(BEFORE), "第三者が置いた物\n")
        passed(self, repo, "甲")
        self.assertEqual(section(repo, "甲", "第三者検証"), third)
        self.assertEqual(reports(repo), [placed(BEFORE), placed()])


class 検証レポートの名前が重なる時(unittest.TestCase):
    def test_同じ日と同じ符号で_別の検証者の検証レポートが在る時は_番号を足した名前になる(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", who="甲野")
        first = repo.path("modules/甲/" + placed()).read_bytes()
        run = passed(self, repo, "甲", who="乙川")
        mark = stamp(self, repo, "甲")
        self.assertEqual(run.json["report"], "modules/甲/" + placed(number=2), run)
        self.assertEqual(rows(repo), [row_of("甲野", DATE, placed(), mark), row_of("乙川", DATE, placed(number=2), mark)])
        self.assertEqual(reports(repo), [placed(), placed(number=2)])
        self.assertEqual(repo.path("modules/甲/" + placed()).read_bytes(), first)
        # 3 人目は，次の番号
        run = passed(self, repo, "甲", who="丙田")
        self.assertEqual(run.json["report"], "modules/甲/" + placed(number=3), run)

    def test_番号を足した名前の行も_打ち直しで_同じ名前のまま置き換わる(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", who="甲野")
        passed(self, repo, "甲", who="乙川")
        passed(self, repo, "甲", who="乙川", checked="- 2 度目に確かめた事")
        mark = stamp(self, repo, "甲")
        self.assertEqual(rows(repo), [row_of("甲野", DATE, placed(), mark), row_of("乙川", DATE, placed(number=2), mark)])
        self.assertEqual(reports(repo), [placed(), placed(number=2)])
        self.assertIn("2 度目に確かめた事", repo.read("modules/甲/" + placed(number=2)))
        # 日付が変わると，番号の無い名前に戻り，番号を足した古い物が消える
        passed(self, repo, "甲", who="乙川", date="2026-12-24")
        self.assertEqual(reports(repo), [placed(), placed("2026-12-24")])

    def test_行が指していない_同じ名前のファイルは上書きせず_番号を足す(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        repo.write("modules/甲/" + placed(), "先に在った物\n")
        run = passed(self, repo, "甲")
        self.assertEqual(run.json["report"], "modules/甲/" + placed(number=2), run)
        self.assertEqual(repo.read("modules/甲/" + placed()), "先に在った物\n")
        self.assertEqual(rows(repo), [row_of(WHO, DATE, placed(number=2), stamp(self, repo, "甲"))])

    def test_同じ名前のフォルダだけが在る時も_番号を足す(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        repo.write("modules/甲/verification/{}_derivation/run.py".format(DATE), "print(1)\n")
        before = under_modules(repo)
        run = passed(self, repo, "甲")
        self.assertEqual(run.json["report"], "modules/甲/" + placed(number=2), run)
        self.assertEqual(changed(before, under_modules(repo)), ["modules/甲/" + placed(number=2), "modules/甲/甲.md"])


class 置き換えで変わる物(unittest.TestCase):
    """置き換えで変わるのは，置き換える行と，その行が指していた検証レポートと，同じ名前のフォルダだけである"""

    def rerun(self, repo, text):
        """正本を `text`（`{row}` が 1 度目の自動検証の行の位置）から作り，1 度記録してから，主張を変えずに打ち直す

        打ち直しの前の正本のバイトの並びと，前の行と，新しい行を返す
        """
        repo.write("modules/甲/甲.md", text.replace("{row}", "未検証").encode("utf-8"))
        mark = stamp(self, repo, "甲")
        old = row_of(WHO, BEFORE, placed(BEFORE), mark)
        repo.write("modules/甲/甲.md", text.replace("{row}", old).encode("utf-8"))
        repo.write("modules/甲/" + placed(BEFORE), "前の検証レポート\n")
        before = repo.path("modules/甲/甲.md").read_bytes()
        passed(self, repo, "甲", date=DATE)
        return before, old, row_of(WHO, DATE, placed(DATE), mark)

    def test_行の位置は変わらず_他の行と他の節は_1_バイトも変わらない(self):
        repo = Repo(self)
        author = "- 乙川, 数値実験, 2026-11-01  \n{row}\n\n- 丙田, 手計算\n- 乙川, 手計算（レポート `verification/2026-11-02_derivation.md`）"
        text = text_of(
            "甲", summary="要約  ", derivation="- 段 1\n\n\n- 段 2", author=author, third="- 乙川, 手計算",
            attachments="なし", extra="\n\n## 書式に無い節\n末尾に空白 \n",
        )
        before, old, new = self.rerun(repo, text)
        self.assertEqual(before.count(old.encode("utf-8")), 1)
        self.assertEqual(
            repo.path("modules/甲/甲.md").read_bytes(), before.replace(old.encode("utf-8"), new.encode("utf-8"))
        )

    def test_改行が_CRLF_の正本は_CRLF_のまま(self):
        repo = Repo(self)
        text = text_of("甲", derivation="- 段 1", author="- 乙川, 手計算\n{row}\n- 丙田, 手計算").replace("\n", "\r\n")
        before, old, new = self.rerun(repo, text)
        self.assertIn(b"\r\n", before)
        self.assertEqual(
            repo.path("modules/甲/甲.md").read_bytes(), before.replace(old.encode("utf-8"), new.encode("utf-8"))
        )

    def test_著者検証が最後の節で_末尾に改行が無い正本(self):
        repo = Repo(self)
        head = "# 甲\n\n## 属性\n- 結果\n\n## 前提\nなし\n\n## 導出\n- 段 1\n\n## 主張\n主張の文\n\n## 第三者検証\n未検証\n\n"
        before, old, new = self.rerun(repo, head + "## 著者検証\n- 乙川, 手計算\n{row}")
        self.assertTrue(before.endswith(old.encode("utf-8")))
        self.assertEqual(
            repo.path("modules/甲/甲.md").read_bytes(), before.replace(old.encode("utf-8"), new.encode("utf-8"))
        )

    def test_消すのは_置き換える行が指していた検証レポートと_同じ名前のフォルダだけ(self):
        repo = Repo(self)
        module(repo, "乙")
        module(repo, "甲", premises="- `乙`", derivation="- 段 1", attachments="- ノート `note.md`")
        repo.write("modules/甲/note.md", "ノート\n")
        passed(self, repo, "甲", date=BEFORE)
        stem = "modules/甲/verification/{}_derivation".format(BEFORE)
        repo.write(stem + "/run.py", "print(1)\n")
        # 残る物：verification/ の下の他の物と，モジュールのフォルダの他の物
        for path in (
            "verification/人が置いた物.md",
            "verification/{}_derivation.txt".format(BEFORE),
            "verification/{}_derivation_2.md".format(BEFORE),
            "verification/{}_derivation_2/run.py".format(BEFORE),
            "verification/{}_numerical.md".format(BEFORE),
            "verification/{}_numerical/run.py".format(BEFORE),
            "verification/2026-11-30_derivation.md",
            "{}_derivation.md".format(BEFORE),
            "{}_derivation/run.py".format(BEFORE),
        ):
            repo.write("modules/甲/" + path, "人が置いた物\n")
        # 別のモジュールの，同じ名前の検証レポート
        repo.write("modules/乙/" + placed(BEFORE), "乙の検証レポート\n")
        before = under_modules(repo)
        passed(self, repo, "甲", date=DATE)
        self.assertEqual(
            changed(before, under_modules(repo)),
            ["modules/甲/" + placed(BEFORE), stem + "/run.py", "modules/甲/" + placed(DATE), "modules/甲/甲.md"],
        )
        self.assertFalse(repo.path(stem).exists())

    def test_字下げした続きの行を持つ行も_1_行に置き換わる(self):
        repo = Repo(self)
        old = "- {},\n  手計算（レポート `{}`）,\n  {}".format(WHO, placed(BEFORE), BEFORE)
        module(repo, "甲", derivation="- 段 1", author="- 乙川, 手計算\n" + old + "\n- 丙田, 手計算")
        repo.write("modules/甲/" + placed(BEFORE), "前の検証レポート\n")
        run = passed(self, repo, "甲", date=DATE)
        new = row_of(WHO, DATE, placed(DATE), stamp(self, repo, "甲"))
        self.assertEqual(section(repo, "甲", "著者検証"), "- 乙川, 手計算\n" + new + "\n- 丙田, 手計算")
        self.assertEqual(run.json["replaced"], [old], run)
        self.assertEqual(reports(repo), [placed(DATE)])

    def test_同じ検証者と同じ符号の行が_2_つ在る時は_最初の行の位置の_1_行になる(self):
        repo = Repo(self)
        first = row_of(WHO, "2026-11-01", placed("2026-11-01"), "@00000000")
        second = row_of(WHO, "2026-11-02", placed("2026-11-02", number=2), "@00000000")
        module(repo, "甲", derivation="- 段 1", author="\n".join([first, "- 乙川, 手計算", second, "- 丙田, 手計算"]))
        repo.write("modules/甲/" + placed("2026-11-01"), "前の検証レポート\n")
        repo.write("modules/甲/" + placed("2026-11-02", number=2), "前の検証レポート\n")
        run = passed(self, repo, "甲", date=DATE)
        new = row_of(WHO, DATE, placed(DATE), stamp(self, repo, "甲"))
        self.assertEqual(rows(repo), [new, "- 乙川, 手計算", "- 丙田, 手計算"])
        self.assertEqual(run.json["replaced"], [first, second], run)
        self.assertEqual(reports(repo), [placed(DATE)])

    def test_行が指す検証レポートが既に無くても_行は置き換わる(self):
        repo = Repo(self)
        old = row_of(WHO, BEFORE, placed(BEFORE), "@00000000")
        module(repo, "甲", derivation="- 段 1", author=old)
        run = passed(self, repo, "甲", date=DATE)
        self.assertEqual(rows(repo), [row_of(WHO, DATE, placed(DATE), stamp(self, repo, "甲"))])
        self.assertEqual((run.json["replaced"], run.json["removed"]), ([old], []), run)

    def test_同じ名前のフォルダがリンクの時は_リンクだけを消し_指す先には触れない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", date=BEFORE)
        repo.write("elsewhere/keep.txt", "残る物\n")
        link = repo.path("modules/甲/verification/{}_derivation".format(BEFORE))
        link.symlink_to(repo.path("elsewhere"), target_is_directory=True)
        passed(self, repo, "甲", date=DATE)
        self.assertFalse(link.is_symlink())
        self.assertEqual(repo.read("elsewhere/keep.txt"), "残る物\n")


class 置き換えの出力(unittest.TestCase):
    def test_JSON_に_置き換えた行と_消した経路が出る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        run = passed(self, repo, "甲", date=BEFORE)
        old = run.json["row"]
        # 置き換えていない時は，どちらも空の一覧
        self.assertEqual((run.json["replaced"], run.json["removed"]), ([], []), run)
        stem = "modules/甲/verification/{}_derivation".format(BEFORE)
        repo.write(stem + "/run.py", "print(1)\n")
        run = passed(self, repo, "甲", date=DATE)
        self.assertEqual(run.json["replaced"], [old], run)
        self.assertEqual(run.json["removed"], [stem + ".md", stem], run)
        self.assertEqual(run.json["row"], row_of(WHO, DATE, placed(DATE), stamp(self, repo, "甲")), run)

    def test_日付が同じ時は_置き直した検証レポートは_消した経路に出ない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        old = passed(self, repo, "甲").json["row"]
        run = passed(self, repo, "甲")
        self.assertEqual((run.json["replaced"], run.json["removed"]), ([old], []), run)

    def test_別の検証者で記録した時は_置き換えた行も_消した経路も無い(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", who="甲野")
        run = passed(self, repo, "甲", who="乙川")
        self.assertEqual((run.json["replaced"], run.json["removed"]), ([], []), run)

    def test_人向けの出力は_置き換えた行と_消した経路を言う(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        old = passed(self, repo, "甲", date=BEFORE).json["row"]
        write_report(repo, prepare(self, repo, "甲"), date=DATE)
        run = repo.run("record", "甲", "--method", "derivation")
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        for word in ("置き換え", old, "modules/甲/" + placed(BEFORE)):
            self.assertIn(word, run.stdout, run)
        self.assertTrue(run.stdout.endswith("\n") and not run.stdout.endswith("\n\n"), run)

    def test_help_が_置き換えの欄を言う(self):
        usage = Repo(self).run("record", "--help").stdout
        for field in ("replaced", "removed"):
            self.assertRegex(usage, r"(?m)^  {}\s+\S".format(field))
        self.assertIn("置き換え", usage)


if __name__ == "__main__":
    unittest.main()
