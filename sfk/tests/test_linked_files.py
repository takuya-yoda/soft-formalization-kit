"""行が引くファイル：検証の行の方法の中の，バッククォートで囲んだ経路を，`check` と `graph` がファイルとして読む

一時のリポジトリで `python3 sfk check --json` と `python3 sfk graph --json` を打って，終了コード，
標準出力の JSON（検査の結果の符号，検証の行の `files`，確度），書かれた頁，依存図の頁に埋め込まれた
JSON（図に渡すデータ）だけを見る．検証レポートは，`verifying.py` の通し（`verify` → 手で書く → `record`）で置く．
頁の見た目は，ここでは試さない（人が頁を開いて見る）
"""
import os
import unittest

from sample import found, module, results
from support import Repo
from test_attached_pages import data_of, pages, target
from test_graph import by_id, embedded, page
from verifying import DATE, passed, section, under_modules

MISSING = "verification-file-missing"
OUTSIDE = "verification-file-outside-modules"
OUTDATED = "verification-report-outdated"
UNCHECKED = "verification-report-unchecked"

# 自動検証が合格した時に置かれる検証レポートの経路（モジュールのフォルダからの相対）
REPORT = "verification/{}_derivation.md".format(DATE)


def rows(run, name="甲", kind="author"):
    """`check --json` `graph --json` の，モジュール `name` の検証の行（読んだ結果）の一覧"""
    (entry,) = [m for m in run.json["modules"] if m["name"] == name]
    return entry["verification"][kind]


def confidence(run, name="甲"):
    """`check --json` の，モジュール `name` の確度"""
    (entry,) = [m for m in run.json["modules"] if m["name"] == name]
    return entry["confidence"]


def repo_author(repo, name="甲"):
    """正本の，今の著者検証の節の中身（記録された行を保ったまま，他の節を書き換える為）"""
    return section(repo, name, "著者検証")


def drawn(repo, name="甲", kind="author"):
    """図に渡すデータの，モジュール `name` の検証の行の一覧"""
    return by_id(embedded(repo))[name]["verification"][kind]


class 在るファイル(unittest.TestCase):
    def test_方法の中の経路のファイルが在れば_行の欄に出て_依存図でリンクになる(self):
        repo = Repo(self)
        a = module(repo, "甲", author="- 甲野, 数値実験（`run.py` を打った）, 2026-12-20")
        repo.write(a + "/run.py", "print(1)\n")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((results(run, "error"), results(run, "warning"), results(run, "info")), ([], [], []), run)
        (row,) = rows(run)
        self.assertEqual(row["method"], "数値実験（`run.py` を打った）", run)
        self.assertEqual(row["files"], [{"name": "run.py", "missing": False, "outdated": False}], run)
        # 図に渡すデータ：.md でないファイルは，元のファイルへのリンク（頁から見た経路）
        (shown,) = drawn(repo)
        self.assertEqual(shown["files"], [{"name": "run.py", "href": "../../modules/%E7%94%B2/run.py", "outdated": False}])
        self.assertEqual(target("sfk/out/graph.html", shown["files"][0]["href"]), "modules/甲/run.py")
        self.assertEqual(pages(repo), [])

    def test_人が書いた行でも_第三者検証の行でも_同じに読む(self):
        repo = Repo(self)
        a = module(repo, "甲", third="- 乙川, 手計算（`notes/check.txt`）\n- 丙田, 数値実験")
        repo.write(a + "/notes/check.txt", "確かめた\n")
        run = repo.run("graph", "--json")
        self.assertEqual((run.code, results(run, "warning")), (0, []), run)
        self.assertEqual(rows(run), [], run)
        linked, plain = rows(run, kind="third")
        self.assertEqual(linked["files"], [{"name": "notes/check.txt", "missing": False, "outdated": False}], run)
        self.assertEqual(plain["files"], [], run)
        shown = drawn(repo, kind="third")[0]["files"][0]
        self.assertEqual(target("sfk/out/graph.html", shown["href"]), "modules/甲/notes/check.txt")

    def test_1_つの行が複数のファイルを引ける_同じ経路は_1_度だけ(self):
        repo = Repo(self)
        a = module(repo, "甲", author="- 甲野, 数値実験（`run.py` と `run.csv`．`run.py` は 2 度打った）")
        repo.write(a + "/run.py", "")
        repo.write(a + "/run.csv", "")
        run = repo.run("check", "--json")
        self.assertEqual((run.code, results(run, "warning")), (0, []), run)
        self.assertEqual([file["name"] for file in rows(run)[0]["files"]], ["run.py", "run.csv"], run)


class 経路の無い行(unittest.TestCase):
    def test_経路の無い行は_今まで通りに読まれ_引いたファイルの欄は空(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 手計算, 2026-12-18\n- 乙川, 対象外", third="- 丙田, 文献との一致")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((results(run, "warning"), results(run, "info")), ([], []), run)
        self.assertEqual([row["files"] for row in rows(run) + rows(run, kind="third")], [[], [], []], run)
        self.assertEqual([row["files"] for row in drawn(repo) + drawn(repo, kind="third")], [[], [], []])
        self.assertEqual(confidence(run), {"author": "手計算・文献との一致確認", "third": "手計算・文献との一致確認"}, run)
        self.assertEqual(pages(repo), [])


class 無いファイル(unittest.TestCase):
    def test_方法の中の経路のファイルが無いと_警告が出て_行は確度に数えられたまま(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 手計算")
        before = confidence(repo.run("check", "--json"))
        module(repo, "甲", author="- 甲野, 手計算（`verification/無い.md`）")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((results(run, "error"), results(run, "warning")), ([], [MISSING]), run)
        (finding,) = found(run, MISSING)
        self.assertEqual((finding["module"], finding["file"]), ("甲", "modules/甲/甲.md"), run)
        self.assertIn("verification/無い.md", finding["text"])
        self.assertIn("著者検証", finding["text"])
        (row,) = rows(run)
        self.assertEqual((row["counted"], row["level"], row["stale"]), (True, "手計算・文献との一致確認", False), run)
        self.assertEqual(row["files"], [{"name": "verification/無い.md", "missing": True, "outdated": False}], run)
        self.assertEqual(confidence(run), before, run)
        self.assertEqual(before["author"], "手計算・文献との一致確認")
        # 図に渡すデータ：リンク先が無い（頁は「ファイルが無い」と出す）．頁も作らない
        self.assertEqual(drawn(repo)[0]["files"], [{"name": "verification/無い.md", "href": None, "outdated": False}])
        self.assertEqual(pages(repo), [])

    def test_フォルダを指す経路は_ファイルが無い事になる(self):
        repo = Repo(self)
        a = module(repo, "甲", author="- 甲野, 数値実験（`runs`）")
        repo.write(a + "/runs/1.csv", "")
        run = repo.run("check", "--json")
        self.assertEqual((run.code, results(run, "warning")), (0, [MISSING]), run)

    def test_ファイルが無い行が_2_つ在れば_行ごとに警告する(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 手計算（`a.md`）", third="- 乙川, 手計算（`a.md`）")
        run = repo.run("check", "--json")
        self.assertEqual((run.code, results(run, "warning")), (0, [MISSING, MISSING]), run)
        self.assertEqual(["著者検証" in f["text"] for f in found(run, MISSING)], [True, False], run)


class モジュールの根の外(unittest.TestCase):
    def test_根の外へ出る経路は_在っても警告する_リンクは元のファイル(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 手計算（`../../notes/計算.md`）")
        repo.write("notes/計算.md", "# 計算\n")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((results(run, "error"), results(run, "warning")), ([], [OUTSIDE]), run)
        self.assertIn("../../notes/計算.md", found(run, OUTSIDE)[0]["text"])
        self.assertEqual(rows(run)[0]["files"], [{"name": "../../notes/計算.md", "missing": False, "outdated": False}], run)
        self.assertEqual(confidence(run)["author"], "手計算・文献との一致確認", run)
        # 根の外の .md は，添付と同じく，頁にしない（情報で知らせる）．リンクは，元のファイルを開く
        self.assertEqual(results(run, "info"), ["attached-page-outside-modules"], run)
        self.assertEqual(pages(repo), [])
        self.assertEqual(target("sfk/out/graph.html", drawn(repo)[0]["files"][0]["href"]), "notes/計算.md")

    def test_絶対の経路と_他のモジュールのフォルダ(self):
        repo = Repo(self)
        absolute = str(repo.path("modules/甲/a.txt"))
        b = module(repo, "乙")
        repo.write(b + "/b.txt", "")
        a = module(repo, "甲", author="- 甲野, 手計算（`{}` と `../乙/b.txt` と `../../無い.txt`）".format(absolute))
        repo.write(a + "/a.txt", "")
        run = repo.run("check", "--json")
        # 絶対の経路は，根の下を指していても警告．他のモジュールのフォルダ（根の下）は，警告しない．
        # 根の外の，無いファイルは，2 つの警告
        self.assertEqual((run.code, results(run, "warning")), (0, [OUTSIDE, MISSING, OUTSIDE]), run)
        self.assertEqual([file["missing"] for file in rows(run)[0]["files"]], [False, False, True], run)


NOTE = "# 確かめた記録\n\n| $x$ | 値 |\n|---|---|\n| $a_1$ | 1 |\n\n$$\n\\int f\\dd{x}\n$$\n"


class 頁(unittest.TestCase):
    def test_行が引く_md_は頁になり_リンクが頁へ向く(self):
        repo = Repo(self)
        a = module(repo, "甲", author="- 甲野, 手計算（`notes/計算.md` と `data.csv`）")
        repo.write(a + "/notes/計算.md", NOTE)
        repo.write(a + "/data.csv", "x\n")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((results(run, "warning"), results(run, "info")), ([], []), run)
        made = "attached/甲/notes/計算.md.html"
        self.assertEqual(pages(repo), [made])
        self.assertIn(made, run.json["written"])
        md, csv = drawn(repo)[0]["files"]
        # .md は頁へ，他は元のファイルへ
        self.assertEqual(target("sfk/out/graph.html", md["href"]), "sfk/out/" + made)
        self.assertEqual(target("sfk/out/graph.html", csv["href"]), "modules/甲/data.csv")
        # 頁は，添付の頁と同じ雛形：本文は .md の文字のまま入り，先頭に元の .md へのリンクが在る
        html = repo.read("sfk/out/" + made)
        self.assertIn("<title>確かめた記録</title>", html)
        self.assertEqual(data_of(html)["text"], NOTE)
        self.assertIn("sfkMarkdown.render(D.text, { images: D.images })", html)
        self.assertIn("katex.render", html)
        self.assertIn('<a href="../../../../../modules/%E7%94%B2/notes/%E8%A8%88%E7%AE%97.md">甲/notes/計算.md</a>', html)

    def test_添付の節にも載っている_md_は_1_枚の頁を両方から引く(self):
        repo = Repo(self)
        a = module(repo, "甲", author="- 甲野, 手計算（`note.md`）", attachments="- ノート `note.md`")
        repo.write(a + "/note.md", NOTE)
        run = repo.run("graph", "--json")
        self.assertEqual((run.code, results(run, "info")), (0, []), run)
        self.assertEqual(pages(repo), ["attached/甲/note.md.html"])
        data = by_id(embedded(repo))["甲"]
        self.assertEqual(data["verification"]["author"][0]["files"][0]["href"], data["attachments"][0]["files"]["note.md"])

    def test_読めない_md_は頁にならず_止まらない_リンクは元のファイル(self):
        repo = Repo(self)
        a = module(repo, "甲", author="- 甲野, 手計算（`sjis.md`）")
        repo.write(a + "/sjis.md", "# 備考\n".encode("cp932"))
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((results(run, "warning"), results(run, "info")), ([], ["attached-page-unreadable"]), run)
        self.assertIn("sjis.md", found(run, "attached-page-unreadable")[0]["text"])
        self.assertEqual(pages(repo), [])
        self.assertEqual(target("sfk/out/graph.html", drawn(repo)[0]["files"][0]["href"]), "modules/甲/sjis.md")

    def test_行から外した_md_の頁は_次に打った時に消える(self):
        repo = Repo(self)
        a = module(repo, "甲", author="- 甲野, 手計算（`note.md`）")
        repo.write(a + "/note.md", NOTE)
        self.assertEqual(repo.run("graph").code, 0)
        self.assertEqual(pages(repo), ["attached/甲/note.md.html"])
        module(repo, "甲", author="- 甲野, 手計算")
        self.assertEqual(repo.run("graph").code, 0)
        self.assertFalse(repo.path("sfk/out/attached").exists())


class 検証レポート(unittest.TestCase):
    def recorded(self, **parts):
        """導出を持つモジュール「甲」に，合格した自動検証を記録したリポジトリ"""
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲", **parts)
        return repo

    def test_記録した検証レポートは_行からリンクになり_頁になる(self):
        repo = self.recorded()
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((results(run, "error"), results(run, "warning"), results(run, "info")), ([], [], []), run)
        (row,) = rows(run)
        self.assertEqual(row["files"], [{"name": REPORT, "missing": False, "outdated": False}], run)
        self.assertEqual((row["counted"], confidence(run)["author"]), (True, "手計算・文献との一致確認"), run)
        made = "attached/甲/{}.html".format(REPORT)
        self.assertEqual(pages(repo), [made])
        (shown,) = drawn(repo)[0]["files"]
        self.assertEqual((shown["name"], shown["outdated"]), (REPORT, False))
        self.assertEqual(target("sfk/out/graph.html", shown["href"]), "sfk/out/" + made)
        # 頁の本文は，置かれた検証レポートの文字のまま
        self.assertEqual(data_of(repo.read("sfk/out/" + made))["text"], repo.read("modules/甲/" + REPORT))
        # 検証レポートは，「添付の節に書かれていないファイル」に出ない
        self.assertEqual(run.json["unlisted"], [], run)
        self.assertNotIn("verification", repo.read("sfk/out/check.md").split("## 添付の節に書かれていないファイル")[1])

    def test_導出だけを書き換えると_印は変わらず_検証レポートだけが古くなる(self):
        repo = self.recorded()
        before = repo.run("check", "--json")
        module(repo, "甲", derivation="- 段 1\n- 足した段", author=repo_author(repo))
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        # 情報が 1 件．警告は無い（検証の印は，導出に依らない）
        self.assertEqual((results(run, "error"), results(run, "warning"), results(run, "info")), ([], [], [OUTDATED]), run)
        (finding,) = found(run, OUTDATED)
        self.assertEqual((finding["module"], finding["file"]), ("甲", "modules/甲/甲.md"), run)
        self.assertIn(REPORT, finding["text"])
        (row,) = rows(run)
        self.assertEqual((row["stale"], row["counted"]), (False, True), run)
        self.assertEqual(row["files"], [{"name": REPORT, "missing": False, "outdated": True}], run)
        # 確度は変わらない
        self.assertEqual(confidence(run), confidence(before), run)
        self.assertEqual(confidence(run)["author"], "手計算・文献との一致確認", run)
        (shown,) = drawn(repo)[0]["files"]
        self.assertEqual((shown["outdated"], shown["href"] is not None), (True, True))
        self.assertEqual(by_id(embedded(repo))["甲"]["levels"]["author"], 2)

    def test_主張を書き換えると_印の警告と_検証レポートの情報の両方が出る(self):
        repo = self.recorded()
        module(repo, "甲", derivation="- 段 1", claim="直した主張", author=repo_author(repo))
        run = repo.run("check", "--json")
        # 印が食い違う行は，今まで通り，数えずに警告する
        self.assertEqual((run.code, results(run, "warning"), results(run, "info")), (0, ["verification-stale"], [OUTDATED]), run)
        (row,) = rows(run)
        self.assertEqual((row["stale"], row["counted"], row["files"][0]["outdated"]), (True, False, True), run)
        self.assertEqual(confidence(run)["author"], "未検証", run)

    def test_検証と添付の節を書き換えても_検証レポートは古くならない(self):
        repo = self.recorded()
        a = module(
            repo,
            "甲",
            derivation="- 段 1",
            author=repo_author(repo) + "\n- 乙川, 数値実験",
            third="- 丙田, 手計算",
            attachments="- ノート `note.txt`",
        )
        repo.write(a + "/note.txt", "")
        run = repo.run("check", "--json")
        self.assertEqual((run.code, results(run, "warning"), results(run, "info")), (0, [], []), run)
        self.assertFalse(rows(run)[0]["files"][0]["outdated"], run)

    def test_上流の主張が変わると_検証レポートが古くなる(self):
        repo = Repo(self)
        module(repo, "丙", claim="丙の主張")
        module(repo, "乙", premises="- `丙`", claim="乙の主張")
        module(repo, "甲", premises="- `乙`", derivation="- 段 1")
        passed(self, repo, "甲")
        # 直接の前提ではない上流（丙）の主張：検証の印には入らないが，検証の資料には入る
        module(repo, "丙", claim="直した主張")
        run = repo.run("check", "--json")
        self.assertEqual((run.code, results(run, "warning"), results(run, "info")), (0, [], [OUTDATED]), run)
        self.assertEqual(found(run, OUTDATED)[0]["module"], "甲", run)
        self.assertEqual((rows(run)[0]["counted"], rows(run)[0]["files"][0]["outdated"]), (True, True), run)

    def test_検証レポートでない_md_を引く行は_古いと言わない(self):
        repo = Repo(self)
        a = module(repo, "甲", derivation="- 段 1", author="- 甲野, 手計算（`a.md` `b.md` `c.md` `d.txt`）")
        # 「対象」の節が無い．「対象」の節に指紋の欄が無い．指紋の欄が空．.md でない
        repo.write(a + "/a.md", "# ノート\n\n## 確かめた事\n\n- 検証の資料の指紋：0123456789abcdef\n")
        repo.write(a + "/b.md", "# ノート\n\n## 対象\n\n- モジュール：甲\n- 日付：2026-12-23\n")
        repo.write(a + "/c.md", "# ノート\n\n## 対象\n\n- 検証の資料の指紋：\n")
        repo.write(a + "/d.txt", "## 対象\n\n- 検証の資料の指紋：0123456789abcdef\n")
        run = repo.run("graph", "--json")
        self.assertEqual((run.code, results(run, "warning"), results(run, "info")), (0, [], []), run)
        self.assertEqual([file["outdated"] for file in rows(run)[0]["files"]], [False] * 4, run)
        self.assertEqual([file["outdated"] for file in drawn(repo)[0]["files"]], [False] * 4)

    def test_人が書いた行が引く_指紋を持つ_md_も_今の指紋と比べる(self):
        repo = self.recorded()
        report = repo.read("modules/甲/" + REPORT)
        # 置き場と名前の形は問わない．別の所に写した検証レポートを，人が書いた行が引く
        repo.write("modules/甲/写し.md", report)
        repo.write("modules/甲/古い写し.md", report.replace("検証の資料の指紋：", "検証の資料の指紋：0000"))
        module(repo, "甲", derivation="- 段 1", author="- 乙川, 手計算（`写し.md`）", third="- 丙田, 手計算（`古い写し.md`）")
        run = repo.run("check", "--json")
        self.assertEqual((run.code, results(run, "warning"), results(run, "info")), (0, [], [OUTDATED]), run)
        self.assertIn("古い写し.md", found(run, OUTDATED)[0]["text"])
        self.assertIn("第三者検証", found(run, OUTDATED)[0]["text"])
        self.assertFalse(rows(run)[0]["files"][0]["outdated"], run)
        self.assertTrue(rows(run, kind="third")[0]["files"][0]["outdated"], run)

    @unittest.skipIf(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0), "読めないファイルを作れない")
    def test_貼られた画像を読めなくても_検査と依存図は止まらない(self):
        repo = Repo(self)
        a = module(repo, "甲", derivation="- 段 1", claim="主張の文\n\n![図](fig.png)")
        repo.write(a + "/fig.png", b"\x89PNG")
        module(repo, "乙", author="- 乙川, 手計算")
        passed(self, repo, "甲")
        locked = repo.path(a + "/fig.png")
        os.chmod(str(locked), 0)
        self.addCleanup(os.chmod, str(locked), 0o644)
        for command in ("check", "graph"):
            with self.subTest(command=command):
                run = repo.run(command, "--json")
                self.assertEqual(run.code, 0, run)
                # 今の指紋を作れないので，古いとは言わずに，確かめられなかったと知らせる．他のモジュールは，今まで通り
                self.assertEqual((results(run, "error"), results(run, "warning"), results(run, "info")), ([], [], [UNCHECKED]), run)
                (finding,) = found(run, UNCHECKED)
                self.assertEqual(finding["module"], "甲", run)
                self.assertIn("modules/甲/fig.png", finding["text"])
                self.assertEqual(rows(run)[0]["files"], [{"name": REPORT, "missing": False, "outdated": False}], run)
                self.assertEqual((rows(run)[0]["counted"], confidence(run)["author"]), (True, "手計算・文献との一致確認"), run)
                self.assertEqual(confidence(run, "乙")["author"], "手計算・文献との一致確認", run)
        self.assertEqual(pages(repo), ["attached/甲/{}.html".format(REPORT)])

    @unittest.skipIf(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0), "読めないファイルを作れない")
    def test_検証レポートを引かないモジュールでは_貼られた画像を読まない(self):
        repo = Repo(self)
        a = module(repo, "甲", claim="主張の文\n\n![図](fig.png)", author="- 甲野, 手計算（`note.md`）")
        repo.write(a + "/fig.png", b"\x89PNG")
        repo.write(a + "/note.md", "# ノート\n")
        os.chmod(str(repo.path(a + "/fig.png")), 0)
        self.addCleanup(os.chmod, str(repo.path(a + "/fig.png")), 0o644)
        run = repo.run("check", "--json")
        self.assertEqual((run.code, results(run, "warning"), results(run, "info")), (0, [], []), run)


class 書かない事(unittest.TestCase):
    def test_check_と_graph_は_検証レポートが在っても_モジュールの根の下と設定を変えない(self):
        repo = Repo(self)
        repo.write("sfk.toml", 'title = "題"\n')
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲")
        module(repo, "甲", derivation="- 直した段", author=repo_author(repo) + "\n- 乙川, 手計算（`無い.md`）")
        before = (under_modules(repo), repo.read("sfk.toml"))
        for command in ("check", "graph", "check"):
            run = repo.run(command, "--json")
            self.assertEqual((run.code, results(run, "warning"), results(run, "info")), (0, [MISSING], [OUTDATED]), run)
            self.assertEqual((under_modules(repo), repo.read("sfk.toml")), before, command)


class 雛形と使い方の文(unittest.TestCase):
    def test_雛形が_引いたファイルの欄を受け_リンクと添え書きを出す(self):
        # 見た目そのものは人が見る．ここでは，雛形が，データの欄（files の name href outdated）を受けて，
        # 検証の行の方法の中の経路をリンクにし，添え書きの文を持つ事だけを確かめる
        repo = Repo(self)
        module(repo, "甲")
        self.assertEqual(repo.run("graph").code, 0)
        html = page(repo)
        for word in ("v.files", "f.href", "f.outdated", "検証の後に，検証の資料が変わった", "（ファイルが無い）"):
            self.assertIn(word, html)
        # 検証の印が食い違う行の添え書き（v1.0）は，そのまま在る
        self.assertIn("検証の後に内容が変わった", html)

    def test_足した符号と欄を_check_の使い方の文が言う(self):
        repo = Repo(self)
        run = repo.run("check", "--help")
        self.assertEqual(run.code, 0, run)
        for code, severity in ((MISSING, "警告"), (OUTSIDE, "警告"), (OUTDATED, "情報"), (UNCHECKED, "情報")):
            self.assertRegex(run.stdout, r"(?m)^  {}\s+{}  \S".format(code, severity))
        for field in ("files", "name", "missing", "outdated"):
            self.assertRegex(run.stdout, r"(?<![A-Za-z_]){}(?![A-Za-z_])".format(field))

    def flawed(self):
        """無いファイルを引く行，根の外を引く行，古くなった検証レポートを引く行を持つモジュール「甲」"""
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        passed(self, repo, "甲")
        self.recorded = repo_author(repo)
        module(repo, "甲", derivation="- 直した段", author=self.recorded + "\n- 乙川, 手計算（`無い.md` `../../外.md`）")
        return repo

    def test_足した検査の結果は_符号で出て_文が_当たる経路と_打つ命令を言う(self):
        # 結果の種類は，符号で見分ける．文は，日本語の言い回しに依らずに，当たる経路と，打つ命令を含む事だけを見る
        repo = self.flawed()
        run = repo.run("check", "--json")
        self.assertEqual(run.code, 0, run)
        texts = {code: [finding["text"] for finding in found(run, code)] for code in (MISSING, OUTSIDE, OUTDATED)}
        self.assertEqual([len(texts[code]) for code in (OUTSIDE, OUTDATED)], [1, 1], run)
        self.assertTrue(any("`無い.md`" in text for text in texts[MISSING]), run)
        self.assertIn("`../../外.md`", texts[OUTSIDE][0])
        self.assertIn("python3 sfk verify 甲", texts[OUTDATED][0])
        # 人向けの出力：警告は文が出て，情報は件数だけ
        plain = repo.run("check")
        self.assertIn("（`{}`）".format(MISSING), plain.stdout)
        self.assertNotIn(OUTDATED, plain.stdout)
        self.assertIn("（`{}`）".format(OUTDATED), repo.read("sfk/out/check.md"))

    def test_足した検査の結果は_直すと出なくなる(self):
        repo = self.flawed()
        # 無いファイル：ファイルを指す語でなければ，バッククォートを外す．根の外：モジュールのフォルダの中に置いて，そこを指す
        repo.write("modules/甲/中.md", "ノート\n")
        module(repo, "甲", derivation="- 直した段", author=self.recorded + "\n- 乙川, 手計算（無い.md `中.md`）")
        run = repo.run("check", "--json")
        self.assertEqual((found(run, MISSING), found(run, OUTSIDE)), ([], []), run)
        self.assertEqual(len(found(run, OUTDATED)), 1, run)
        # 古くなった検証レポート：verify から打ち直す
        passed(self, repo, "甲")
        run = repo.run("check", "--json")
        self.assertEqual(found(run, OUTDATED), [], run)

    def test_graph_の使い方の文が_行が引くファイルのリンクと頁を言う(self):
        repo = Repo(self)
        run = repo.run("graph", "--help")
        self.assertEqual(run.code, 0, run)
        for word in ("検証の行", "検証レポート", "検証の後に，検証の資料が変わった"):
            self.assertIn(word, run.stdout, run)
