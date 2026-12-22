"""`check`：モジュールの読み取りと，書式・依存の検査

一時のリポジトリに小さなモジュールを書いて `python3 sfk check --json` を打ち，終了コードと，
標準出力の JSON だけを見る．検査の結果は符号で見分け，日本語の文の言い回しには依らない．
出力先に書く物（検査結果の文書，前回書いた物の一覧）は `test_check_output.py` で確かめる
"""
import unittest

from sample import found, module, results
from support import Repo


def check(repo):
    return repo.run("check", "--json")


def names(run):
    return [m["name"] for m in run.json["modules"]]


def by_name(run):
    return {m["name"]: m for m in run.json["modules"]}


def clean(case, run):
    """誤りも警告も情報も無い事を確かめる"""
    case.assertEqual(run.code, 0, run)
    case.assertEqual(run.json["results"], [], run)


class 読み取り(unittest.TestCase):
    def test_根の直下の_同じ名前の_md_を持つフォルダを_モジュールとして読む(self):
        repo = Repo(self)
        module(repo, "甲")
        repo.write("modules/README.md", "# 根の直下のファイルは読まない\n")
        repo.write("modules/.隠し/.隠し.md", "# 読まない\n")
        repo.write("modules/甲/下/下.md", "# 直下でないフォルダは読まない\n")
        run = check(repo)
        clean(self, run)
        self.assertEqual(names(run), ["甲"], run)
        self.assertEqual(run.json["skipped"], [], run)
        self.assertEqual(
            run.json["modules"][0],
            {
                "name": "甲", "folder": "甲", "file": "modules/甲/甲.md", "attribute": "結果", "summary": "",
                "confidence": {"author": "未検証", "third": "未検証"},
                "verification": {"author": [], "third": []},
                "premises": [],
                "references": [],
            },
            run,
        )

    def test_正本の無いフォルダは_読まなかったフォルダとして出る(self):
        repo = Repo(self)
        module(repo, "甲")
        repo.write("modules/図だけ/図.png", b"\x89PNG")
        repo.write("modules/下書き/メモ.md", "# メモ\n")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(names(run), ["甲"], run)
        self.assertEqual(run.json["skipped"], ["下書き", "図だけ"], run)
        # .md は在るのに正本が無いフォルダだけ，書き間違いかも知れないので警告にする
        self.assertEqual(results(run, "warning"), ["folder-without-module"], run)
        warning = found(run, "folder-without-module")[0]
        self.assertEqual((warning["module"], warning["file"]), (None, "modules/下書き/"), run)

    def test_モジュールは名前の順に並ぶ(self):
        repo = Repo(self)
        for name in ("c", "a", "b"):
            module(repo, name)
        self.assertEqual(names(check(repo)), ["a", "b", "c"])

    def test_設定でモジュールの根を変えられる(self):
        repo = Repo(self)
        repo.write("sfk.toml", 'modules = "notes/モジュール"\n')
        module(repo, "甲", root="notes/モジュール")
        module(repo, "乙")  # 既定の根は，もう読まない
        run = check(repo)
        clean(self, run)
        self.assertEqual(names(run), ["甲"], run)
        self.assertEqual(run.json["modules"][0]["file"], "notes/モジュール/甲/甲.md", run)

    def test_根が空なら_モジュール_0_個で終了コード_0(self):
        repo = Repo(self)
        repo.path("modules").mkdir()
        run = check(repo)
        clean(self, run)
        self.assertTrue(run.json["ok"], run)
        self.assertEqual(
            run.json["counts"], {"modules": 0, "edges": 0, "errors": 0, "warnings": 0, "infos": 0}, run
        )

    def test_根が無い時は終了コード_2_で_雛形から作る道を言う(self):
        repo = Repo(self)
        before = repo.files()
        run = check(repo)
        self.assertEqual(run.code, 2, run)
        self.assertFalse(run.json["ok"], run)
        for word in ("modules", "雛形"):
            self.assertIn(word, run.json["reason"], run)
        self.assertEqual(repo.files(), before, "止まった時は何も書かない")
        run = repo.run("check")
        self.assertEqual((run.code, run.stdout), (2, ""), run)
        self.assertIn("雛形", run.stderr, run)

    def test_根がフォルダでない時も終了コード_2(self):
        repo = Repo(self)
        repo.write("modules", "フォルダではない\n")
        self.assertEqual(check(repo).code, 2)

    def test_正本が_UTF8_でなくても止まらず_誤りとして出る(self):
        repo = Repo(self)
        module(repo, "甲")
        repo.write("modules/乙/乙.md", "# 乙\n\n## 属性\n結果\n".encode("utf-16"))
        run = check(repo)
        self.assertEqual(run.code, 1, run)
        self.assertEqual(sorted(names(run)), sorted(["甲", "乙"]), run)
        self.assertIn("module-not-utf8", results(run, "error"), run)


class 接頭辞(unittest.TestCase):
    PREFIXED = """
[[attribute]]
name = "定義"
color = "#111111"
prefix = "1-def"

[[attribute]]
name = "結果"
color = "#222222"
prefix = "4-result"

[[attribute]]
name = "解釈"
color = "#333333"
"""

    def test_設定に_prefix_が無ければ_フォルダ名がそのままモジュール名(self):
        repo = Repo(self)
        module(repo, "1-def_甲", attribute="- 定義")
        run = check(repo)
        clean(self, run)  # 「接頭辞が無い」の警告も出ない
        self.assertEqual(names(run), ["1-def_甲"], run)

    def test_設定に_prefix_が在れば_フォルダ名から外して読む(self):
        repo = Repo(self)
        repo.write("sfk.toml", self.PREFIXED)
        module(repo, "c", folder="1-def_c", attribute="- 定義")
        module(repo, "b", folder="4-result_b", premises="- `c`")
        module(repo, "a", premises="- `b`")  # 接頭辞の無いフォルダも読む．警告は出ない
        repo.write("modules/1-def_c/書いていない.csv", "")
        run = check(repo)
        clean(self, run)
        self.assertEqual(run.json["unlisted"], ["1-def_c/書いていない.csv"], run)  # フォルダ名は，在るがまま
        # 並びは，フォルダ名でなく，接頭辞を外した名前の順
        self.assertEqual(names(run), ["a", "b", "c"], run)
        self.assertEqual([m["folder"] for m in run.json["modules"]], ["a", "4-result_b", "1-def_c"], run)
        self.assertEqual(run.json["edges"], [["b", "a"], ["c", "b"]], run)
        self.assertEqual(run.json["modules"][2]["file"], "modules/1-def_c/c.md", run)

    def test_設定に無い接頭辞は外さない(self):
        repo = Repo(self)
        repo.write("sfk.toml", self.PREFIXED)
        module(repo, "3-lemma_甲")
        run = check(repo)
        clean(self, run)
        self.assertEqual(names(run), ["3-lemma_甲"], run)

    def test_接頭辞が属性と食い違うと警告(self):
        repo = Repo(self)
        repo.write("sfk.toml", self.PREFIXED)
        module(repo, "甲", folder="4-result_甲", attribute="- 定義")
        module(repo, "乙", folder="1-def_乙", attribute="- 解釈")  # 接頭辞を持たない属性
        module(repo, "丙", folder="1-def_丙", attribute="- 定義")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(
            sorted(r["module"] for r in found(run, "prefix-mismatch")), sorted(["甲", "乙"]), run
        )
        self.assertEqual(results(run, "warning"), ["prefix-mismatch"] * 2, run)
        # 文は，改名の先を言う
        texts = {r["module"]: r["text"] for r in found(run, "prefix-mismatch")}
        self.assertIn("1-def_甲", texts["甲"], run)

    def test_接頭辞を外した後に同じ名前が_2_つ在ると誤り(self):
        repo = Repo(self)
        repo.write("sfk.toml", self.PREFIXED)
        module(repo, "甲", folder="1-def_甲", attribute="- 定義")
        module(repo, "甲", folder="4-result_甲")
        run = check(repo)
        self.assertEqual(run.code, 1, run)
        self.assertEqual(results(run, "error"), ["module-duplicate"], run)
        # 先のフォルダを読み，後のフォルダは読まなかったフォルダに出る
        self.assertEqual(by_name(run)["甲"]["attribute"], "定義", run)
        self.assertEqual(run.json["skipped"], ["4-result_甲"], run)
        self.assertEqual(run.json["counts"]["modules"], 1, run)


class 節(unittest.TestCase):
    REQUIRED = ("属性", "前提", "導出", "主張", "著者検証", "第三者検証")
    OPTIONAL = ("要約", "添付", "文献")

    def test_必須の_6_節だけのモジュールは_何も言われない(self):
        repo = Repo(self)
        module(repo, "甲")  # 任意の 3 節（要約・添付・文献）は書いていない
        run = check(repo)
        clean(self, run)

    def test_9_節を全て書いたモジュールも_何も言われない(self):
        repo = Repo(self)
        module(repo, "甲", summary="- 甲の要約", attachments="なし", references="なし")
        run = check(repo)
        clean(self, run)
        self.assertEqual(run.json["modules"][0]["summary"], "甲の要約", run)

    def test_必須の節のどれかが無いと誤り(self):
        keys = {"属性": "attribute", "前提": "premises", "導出": "derivation", "主張": "claim",
                "著者検証": "author", "第三者検証": "third"}
        for section in self.REQUIRED:
            with self.subTest(section=section):
                repo = Repo(self)
                module(repo, "甲", **{keys[section]: None})
                run = check(repo)
                self.assertEqual(run.code, 1, run)
                self.assertFalse(run.json["ok"], run)
                self.assertEqual(results(run, "error"), ["section-missing"], run)
                missing = found(run, "section-missing")[0]
                self.assertEqual((missing["module"], missing["file"]), ("甲", "modules/甲/甲.md"), run)
                self.assertIn(section, missing["text"], run)

    def test_書式に無い節は情報になる(self):
        repo = Repo(self)
        module(repo, "甲", extra="## 備考\n好きに書ける\n\n## 元の箇所\n3 章\n")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "info"), ["section-unknown"] * 2, run)
        self.assertEqual(results(run, "error") + results(run, "warning"), [], run)
        self.assertEqual(run.json["counts"]["infos"], 2, run)

    def test_同じ節が_2_つ在ると誤りで_先の方を読む(self):
        repo = Repo(self)
        module(repo, "甲", attribute="- 定義", extra="## 属性\n- 結果\n")
        run = check(repo)
        self.assertEqual(run.code, 1, run)
        self.assertEqual(results(run, "error"), ["section-duplicate"], run)
        self.assertEqual(run.json["modules"][0]["attribute"], "定義", run)

    def test_節の順は検査しない(self):
        repo = Repo(self)
        repo.write(
            "modules/甲/甲.md",
            "# 甲\n\n## 第三者検証\n未検証\n\n## 主張\n文\n\n## 著者検証\n未検証\n\n"
            "## 導出\nなし\n\n## 前提\nなし\n\n## 属性\n結果\n",
        )
        clean(self, check(repo))

    def test_囲まれたコードの中の見出しは_節として読まない(self):
        repo = Repo(self)
        module(repo, "甲", derivation="次のように書く\n\n```\n# 見出し\n## 主張\n```\n\n~~~text\n## 備考\n~~~")
        clean(self, check(repo))

    def test_見出し_1_がモジュール名と違うと警告(self):
        repo = Repo(self)
        module(repo, "甲", title="別の名前")
        repo.write("modules/乙/乙.md", "## 属性\n結果\n\n## 前提\nなし\n\n## 導出\nなし\n\n## 主張\n文\n\n"
                   "## 著者検証\n未検証\n\n## 第三者検証\n未検証\n")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual([r["module"] for r in found(run, "title-mismatch")], ["甲"], run)
        self.assertEqual([r["module"] for r in found(run, "title-missing")], ["乙"], run)
        self.assertEqual(len(results(run, "warning")), 2, run)

    def test_見出し_1_と最初の節の間の文は警告(self):
        repo = Repo(self)
        repo.write("modules/甲/甲.md", "# 甲\n\nここに書いた文は読まれない\n\n" + "\n".join(
            "## {}\n{}\n".format(s, "結果" if s == "属性" else "なし") for s in self.REQUIRED))
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "warning"), ["text-before-sections"], run)


class 属性と要約(unittest.TestCase):
    def test_箇条書きの印は_付けても付けなくてもよい(self):
        repo = Repo(self)
        module(repo, "甲", attribute="- 先行結果", summary="- 要約の文 $x$")
        module(repo, "乙", attribute="先行結果", summary="要約の文\n2 行目")
        run = check(repo)
        clean(self, run)
        self.assertEqual(by_name(run)["甲"]["attribute"], "先行結果", run)
        self.assertEqual(by_name(run)["甲"]["summary"], "要約の文 $x$", run)
        self.assertEqual(by_name(run)["乙"]["attribute"], "先行結果", run)
        self.assertEqual(by_name(run)["乙"]["summary"], "要約の文 2 行目", run)

    def test_要約が_なし_の時と無い時は_空(self):
        repo = Repo(self)
        module(repo, "甲", summary="なし")
        module(repo, "乙")
        run = check(repo)
        clean(self, run)
        self.assertEqual([m["summary"] for m in run.json["modules"]], ["", ""], run)

    def test_設定に無い属性は警告(self):
        repo = Repo(self)
        module(repo, "甲", attribute="- 仮説")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "warning"), ["attribute-unknown"], run)
        self.assertEqual(run.json["modules"][0]["attribute"], "仮説", run)

    def test_設定で属性を変えると_検査がそれに従う(self):
        repo = Repo(self)
        repo.write("sfk.toml", '[[attribute]]\nname = "仮説"\ncolor = "#123456"\n')
        module(repo, "甲", attribute="- 仮説")
        module(repo, "乙", attribute="- 結果")  # 既定の属性は，もう設定に無い
        run = check(repo)
        self.assertEqual([r["module"] for r in found(run, "attribute-unknown")], ["乙"], run)
        self.assertEqual(results(run, "warning"), ["attribute-unknown"], run)

    def test_属性が空だと警告(self):
        repo = Repo(self)
        module(repo, "甲", attribute="")
        run = check(repo)
        self.assertEqual((run.code, results(run, "warning")), (0, ["attribute-empty"]), run)

    def test_属性や要約の項目が複数在ると警告で_最初の物を使う(self):
        repo = Repo(self)
        module(repo, "甲", attribute="- 定義\n- 結果", summary="- 1 つ目\n- 2 つ目\n- 3 つ目")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "warning"), ["attribute-multiple", "summary-multiple"], run)
        self.assertEqual(run.json["modules"][0]["attribute"], "定義", run)
        self.assertEqual(run.json["modules"][0]["summary"], "1 つ目", run)


class 前提と依存(unittest.TestCase):
    def test_箇条書きの中の囲んだ名前が線になり_囲まない行は地の文として残る(self):
        repo = Repo(self)
        module(repo, "a")
        module(repo, "b", premises="地の文の前提\n$$\n\tx = 1\n$$\n続きの文")
        module(repo, "c", premises="- `a`\n- `b`\n- 共通認識の文")
        run = check(repo)
        clean(self, run)
        self.assertEqual(run.json["edges"], [["a", "c"], ["b", "c"]], run)
        self.assertEqual(run.json["counts"]["edges"], 2, run)
        self.assertEqual(by_name(run)["b"]["premises"], [{"text": "地の文の前提\n$$\n\tx = 1\n$$\n続きの文"}], run)
        self.assertEqual(by_name(run)["c"]["premises"], [{"ref": "a"}, {"ref": "b"}, {"text": "共通認識の文"}], run)

    def test_1_行に複数の名前を書ける(self):
        repo = Repo(self)
        module(repo, "a")
        module(repo, "b")
        module(repo, "c", premises="- `a`，`b`")
        run = check(repo)
        clean(self, run)
        self.assertEqual(run.json["edges"], [["a", "c"], ["b", "c"]], run)

    def test_参照先が無い_自分自身を引く_循環する_は誤り(self):
        repo = Repo(self)
        module(repo, "a", premises="- `nowhere`\n- `a`")
        module(repo, "b", premises="- `c`")
        module(repo, "c", premises="- `b`")
        run = check(repo)
        self.assertEqual(run.code, 1, run)
        self.assertEqual(sorted(run.json["edges"]), [["b", "c"], ["c", "b"]], run)
        self.assertEqual(sorted(results(run, "error")), ["dependency-cycle", "premise-self", "premise-unknown"], run)
        self.assertEqual(found(run, "premise-unknown")[0]["module"], "a", run)
        self.assertIn("nowhere", found(run, "premise-unknown")[0]["text"], run)
        self.assertEqual(found(run, "premise-self")[0]["module"], "a", run)
        # 線を引けなかった参照には，印が付く
        self.assertEqual(
            by_name(run)["a"]["premises"], [{"ref": "nowhere", "missing": True}, {"ref": "a", "missing": True}], run
        )
        cycle = found(run, "dependency-cycle")[0]
        self.assertIn("`b`", cycle["text"], run)
        self.assertIn("`c`", cycle["text"], run)

    def test_長い循環も_1_件の誤りになる(self):
        repo = Repo(self)
        module(repo, "a", premises="- `c`")
        module(repo, "b", premises="- `a`")
        module(repo, "c", premises="- `b`")
        module(repo, "d", premises="- `c`")  # 循環に入っていないモジュール
        run = check(repo)
        self.assertEqual(results(run, "error"), ["dependency-cycle"], run)

    def test_循環が無ければ_同じ前提を別々の道で引いてよい(self):
        repo = Repo(self)
        module(repo, "a")
        module(repo, "b", premises="- `a`")
        module(repo, "c", premises="- `a`")
        module(repo, "d", premises="- `b`\n- `c`")
        run = check(repo)
        clean(self, run)
        self.assertEqual(run.json["counts"]["edges"], 4, run)

    def test_前提の重複は警告で_線は_1_本(self):
        repo = Repo(self)
        module(repo, "a")
        module(repo, "b", premises="- `a`\n- `a`")
        run = check(repo)
        self.assertEqual((run.code, results(run, "warning")), (0, ["premise-duplicate"]), run)
        self.assertEqual(run.json["edges"], [["a", "b"]], run)

    def test_箇条書きの外の参照は警告で_線にならない(self):
        repo = Repo(self)
        module(repo, "a")
        module(repo, "b", premises="`a` を使う")
        run = check(repo)
        self.assertEqual((run.code, results(run, "warning")), (0, ["premise-outside-list"]), run)
        self.assertEqual(run.json["edges"], [], run)
        self.assertEqual(by_name(run)["b"]["premises"], [{"text": "`a` を使う"}], run)

    def test_行の中のモジュール名の他の文は警告(self):
        repo = Repo(self)
        module(repo, "a")
        module(repo, "b", premises="- `a` の主張を使う")
        run = check(repo)
        self.assertEqual((run.code, results(run, "warning")), (0, ["premise-extra-text"]), run)
        self.assertEqual(run.json["edges"], [["a", "b"]], run)


class 添付(unittest.TestCase):
    def test_添付の節に書かれたファイルが在れば_何も言われない(self):
        repo = Repo(self)
        where = module(repo, "甲", attachments="- 図：`甲.png`\n- TeX ノート：`甲.pdf` `甲.tex`")
        for name in ("甲.png", "甲.pdf", "甲.tex"):
            repo.write("{}/{}".format(where, name), b"")
        run = check(repo)
        clean(self, run)
        self.assertEqual(run.json["unlisted"], [], run)

    def test_添付の節に書かれたファイルが無いと誤り(self):
        repo = Repo(self)
        where = module(repo, "甲", attachments="- 図：`甲.png`\n- ノート `甲.tex`")
        repo.write(where + "/甲.png", b"")
        run = check(repo)
        self.assertEqual(run.code, 1, run)
        self.assertEqual(results(run, "error"), ["attachment-missing"], run)
        self.assertIn("甲.tex", found(run, "attachment-missing")[0]["text"], run)

    def test_バッククォートの無い行と_箇条書きの外の行は警告(self):
        repo = Repo(self)
        module(repo, "甲", attachments="添付の説明\n\n- ファイル名を囲んでいない行 甲.png")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(sorted(results(run, "warning")), ["attachment-no-file", "attachment-outside-list"], run)

    def test_フォルダに在って添付の節に書かれていないファイルが_一覧に出る(self):
        repo = Repo(self)
        where = module(repo, "甲", attachments="- 図：`書いた.png`")
        for path in (where + "/書いた.png", where + "/書いていない.csv", where + "/.隠し", where + "/下/深い.txt"):
            repo.write(path, b"")
        run = check(repo)
        clean(self, run)  # 書かれていないファイルは，誤りでも警告でもない
        self.assertEqual(run.json["unlisted"], ["甲/書いていない.csv"], run)

    def test_読めない形式の添付が在っても止まらない(self):
        repo = Repo(self)
        where = module(repo, "甲", attachments="- データ `甲.bin`\n- 壊れた文書 `甲_notes.md`\n- 図 `甲.png`")
        repo.write(where + "/甲.bin", bytes(range(256)) * 4)
        repo.write(where + "/甲_notes.md", b"\xff\xfe\x00\x80 UTF-8 \xe3\x81 \x00")
        repo.write(where + "/甲.png", b"\x89PNG\r\n\x1a\n\x00\x00")
        repo.write(where + "/書いていない.dat", b"\x00\xff")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        # 読めない .md は，頁にならない事を情報で知らせるだけで，誤りにも警告にもならない
        self.assertEqual([r["code"] for r in run.json["results"]], ["attached-page-unreadable"], run)
        self.assertEqual(results(run, "info"), ["attached-page-unreadable"], run)
        self.assertEqual(run.json["unlisted"], ["甲/書いていない.dat"], run)


class 本文(unittest.TestCase):
    def test_本文の画像のファイルが無いと誤り(self):
        repo = Repo(self)
        where = module(
            repo,
            "甲",
            claim="文\n\n![在る図](甲.png)\n\n![無い図](無い.png)\n\n![題の付いた図](甲.png \"題\")",
            derivation="![空白の在る名前](<図 1.png>) と ![別の書き方](図%201.png)",
            premises="- 前提の図 ![前提の無い図](前提.svg)",
        )
        repo.write(where + "/甲.png", b"")
        repo.write(where + "/図 1.png", b"")
        run = check(repo)
        self.assertEqual(run.code, 1, run)
        self.assertEqual(results(run, "error"), ["image-missing"] * 2, run)
        texts = " ".join(r["text"] for r in found(run, "image-missing"))
        self.assertIn("無い.png", texts, run)
        self.assertIn("前提.svg", texts, run)

    def test_外の画像と_コードの中の画像の記法は_検査しない(self):
        repo = Repo(self)
        module(
            repo,
            "甲",
            claim="![外](https://example.com/a.png) ![根から](/a.png) `![コード](無い.png)`\n\n"
            "```\n![囲まれたコード](無い.png)\n```",
        )
        clean(self, check(repo))

    def test_表の中の数式に縦棒が直に書かれていると警告(self):
        repo = Repo(self)
        module(
            repo,
            "甲",
            claim="| 量 | 式 |\n|---|---|\n| 絶対値 | $\\lvert x_1 \\rvert$ |\n| 縦線 | $a \\mid b$ |\n"
            "| 縦棒そのまま | $|x|$ |\n",
            derivation="| ノルム |\n|:-:|\n| $\\|v\\|$ |",
        )
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "warning"), ["table-math-pipe"] * 2, run)
        self.assertEqual(results(run, "error"), [], run)

    def test_表の外の数式の縦棒と_表の中の縦棒の無い数式は_何も言われない(self):
        repo = Repo(self)
        module(
            repo,
            "甲",
            claim="絶対値は $|x|$ で，条件付き確率は $p(a|b)$\n\n$$\n|x| + |y|\n$$\n\n"
            "| 量 | 式 | 値段 |\n|---|---|---|\n| 和 | $a + b$ | $5 |\n| 積 | $ab$ | `a|b` |\n\n"
            "```\n| a | b |\n|---|---|\n| $|x|$ | 1 |\n```",
        )
        clean(self, check(repo))


if __name__ == "__main__":
    unittest.main()
