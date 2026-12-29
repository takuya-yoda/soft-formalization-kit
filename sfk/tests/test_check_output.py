"""`check` の出力：検査結果の文書，出力先と前回書いた物の一覧，人向けの出力，符号の一覧

守る範囲：1（保つ接点．既定の出力先，`check.md`，出力の一覧，`check` の終了コードと `--json` の欄，検査の符号と区分）

一時のリポジトリで `python3 sfk check` を打って，終了コード，標準出力，書かれたファイルだけを見る．
検査の中身（どの書き方が，どの符号になるか）は `test_check.py` で確かめる
"""
import json
import re
import unittest

from sample import module, results
from support import Repo

# 前回書いた物の一覧のファイル名（出力先の直下）
LIST = "sfk-written.json"


def mixed(repo):
    """誤り・警告・情報が 1 件ずつ出て，読まなかったフォルダと，書かれていないファイルの在る，小さな束を書く"""
    module(repo, "甲", attribute="- 定義", summary="- 甲の要約")
    where = module(
        repo,
        "乙",
        premises="- `甲`\n- `無いモジュール`\n- 地の文の | 前提",
        attachments="- 図 `乙.png`",
        extra="## 備考\n好きに書ける\n",
    )
    repo.write(where + "/乙.png", b"")
    repo.write(where + "/書いていない.csv", "")
    module(repo, "丙", attribute="- 仮説", premises="- `甲`\n- `乙`")
    repo.write("modules/下書き/メモ.txt", "")


class 検査結果の文書(unittest.TestCase):
    def test_既定の出力先は_sfk_out_で_書くのは文書と一覧だけ(self):
        repo = Repo(self)
        module(repo, "甲")
        before = repo.hashes()
        run = repo.run("check", "--json")
        self.assertEqual(run.code, 0, run)
        after = repo.hashes()
        self.assertEqual(sorted(set(after) - set(before)), ["sfk/out/check.md", "sfk/out/" + LIST])
        self.assertEqual({k: after[k] for k in before}, before, "在った物は変わらない")
        self.assertEqual(run.json["out"], str(repo.root / "sfk" / "out"), run)
        self.assertEqual(run.json["written"], ["check.md"], run)
        self.assertEqual(json.loads(repo.read("sfk/out/" + LIST)), {"written": ["check.md"]})

    def test_設定に_out_が在れば_そこに書く(self):
        repo = Repo(self)
        repo.write("sfk.toml", 'out = "docs/図"\n')
        module(repo, "甲")
        run = repo.run("check", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(repo.files("docs"), ["docs/図/check.md", "docs/図/" + LIST])
        self.assertEqual(repo.files("sfk/out"), [])
        self.assertEqual(run.json["out"], str(repo.root / "docs" / "図"), run)

    def test_文書は_件数と_区分ごとの結果と_モジュールの一覧を持つ(self):
        repo = Repo(self)
        mixed(repo)
        run = repo.run("check", "--json")
        self.assertEqual(run.code, 1, run)  # 誤りが在っても，文書は書かれている
        self.assertEqual(
            run.json["counts"], {"modules": 3, "edges": 3, "errors": 1, "warnings": 1, "infos": 1}, run
        )
        text = repo.read("sfk/out/check.md")
        self.assertTrue(text.startswith("# 検査結果\n"), text)
        self.assertIn("手で編集しない", text)
        self.assertIn("- モジュール 3 個，線 3 本\n", text)
        self.assertIn("- 誤り 1 件，警告 1 件，情報 1 件\n", text)
        self.assertNotIn("ブロック", text)
        # 節の並び
        heads = re.findall(r"^## (.*)$", text, re.M)
        self.assertEqual(
            heads,
            ["誤り", "警告", "情報", "モジュールの一覧", "モジュールとして読まなかったフォルダ",
             "添付の節に書かれていないファイル"],
            text,
        )
        # 結果は，区分ごとの節に，モジュール名・文・符号で出る．JSON の結果と同じ物
        sections = dict(zip(heads, re.split(r"^## .*$", text, flags=re.M)[1:]))
        for head, severity in (("誤り", "error"), ("警告", "warning"), ("情報", "info")):
            listed = [r for r in run.json["results"] if r["severity"] == severity]
            self.assertEqual(len(listed), 1, run)
            lines = [line for line in sections[head].splitlines() if line.startswith("- ")]
            self.assertEqual(lines, ["- `{module}`：{text}（`{code}`）".format(**listed[0])], text)
        # モジュールの一覧の表
        rows = [line for line in sections["モジュールの一覧"].splitlines() if line.startswith("|")]
        self.assertEqual(rows[0], "| モジュール | 属性 | 確度（著者検証） | 確度（第三者検証） | 前提（モジュール） | 前提（地の文） | 文献 | 使うモジュールの数 |", text)
        self.assertEqual(rows[1], "|---|---|---|---|---|---|---|---|", text)
        self.assertEqual(
            rows[2:],
            [
                "| `丙` | 仮説 | 未検証 | 未検証 | `甲`，`乙` | 無い | 無い | 0 |",
                "| `乙` | 結果 | 未検証 | 未検証 | `甲`，`無いモジュール` | 地の文の \\| 前提 | 無い | 1 |",
                "| `甲` | 定義 | 未検証 | 未検証 | 無い | 無い | 無い | 2 |",
            ],
            text,
        )
        self.assertIn("- `下書き/`\n", sections["モジュールとして読まなかったフォルダ"], text)
        self.assertIn("- `乙/書いていない.csv`\n", sections["添付の節に書かれていないファイル"], text)

    def test_何も無い時は_各節に_無い_と出る(self):
        repo = Repo(self)
        repo.path("modules").mkdir()
        self.assertEqual(repo.run("check").code, 0)
        text = repo.read("sfk/out/check.md")
        self.assertIn("- モジュール 0 個，線 0 本\n", text)
        self.assertEqual(text.count("\n無い\n"), 5, text)  # 誤り・警告・情報・読まなかったフォルダ・書かれていないファイル

    def test_打ち直すと_同じ文書になる(self):
        repo = Repo(self)
        mixed(repo)
        repo.run("check")
        first = repo.hashes("sfk/out")
        repo.run("check")
        self.assertEqual(repo.hashes("sfk/out"), first)


class 出力先(unittest.TestCase):
    def shared(self):
        """利用者の物と，前回道具が書いた物が混ざった出力先（docs/）を持つリポジトリを作る"""
        repo = Repo(self)
        repo.write("sfk.toml", 'out = "docs"\n')
        module(repo, "甲")
        repo.write("docs/index.html", "<p>利用者の頁</p>\n")
        repo.write("docs/attached/利用者のメモ.txt", "消さない\n")
        repo.write("docs/空に見えるフォルダ/.keep", "")
        # 前回道具が書いた物：今回は書かない頁も含む
        repo.write("docs/check.md", "古い検査結果\n")
        repo.write("docs/attached/古い頁.html", "古い頁\n")
        repo.write("docs/古いフォルダ/下/古い頁.html", "古い頁\n")
        repo.write(
            "docs/" + LIST,
            json.dumps({"written": ["check.md", "attached/古い頁.html", "古いフォルダ/下/古い頁.html", "既に無い.html"]}),
        )
        return repo

    def test_自分の文書だけを差し替え_一覧の他の物にも_一覧に無いファイルにも触れない(self):
        repo = self.shared()
        before = repo.hashes("docs")
        run = repo.run("check", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["written"], ["check.md"], run)
        after = repo.hashes("docs")
        # 変わるのは，検査結果の文書と一覧だけ．前に道具が書いた頁（`graph` の物）も，利用者の物も残る
        self.assertEqual(sorted(after), sorted(before))
        changed = sorted(path for path in after if after[path] != before[path])
        self.assertEqual(changed, ["docs/check.md", "docs/" + LIST])
        self.assertTrue(repo.read("docs/check.md").startswith("# 検査結果\n"))
        # 前に書いた頁は，一覧に載ったまま（次の `graph` と `uninstall` が，道具の物として消せる）
        self.assertEqual(
            json.loads(repo.read("docs/" + LIST)),
            {"written": ["attached/古い頁.html", "check.md", "古いフォルダ/下/古い頁.html", "既に無い.html"]},
        )

    def assert_stopped_untouched(self, repo, word=None):
        before = repo.hashes()
        run = repo.run("check", "--json")
        self.assertEqual(run.code, 2, run)
        self.assertFalse(run.json["ok"], run)
        if word:
            self.assertIn(word, run.json["reason"], run)
        self.assertEqual(repo.hashes(), before, "止まった時は，何も消さず，何も書かない")
        return run

    def test_書く先に_一覧に無いファイルが在ると_上書きせずに止まる(self):
        repo = Repo(self)
        repo.write("sfk.toml", 'out = "docs"\n')
        module(repo, "甲")
        repo.write("docs/check.md", "利用者が自分で書いた検査の覚え書き\n")
        run = self.assert_stopped_untouched(repo, "check.md")
        self.assertEqual(run.json["existing"], ["check.md"], run)

    def test_一覧を読めない時は_何も消さずに止まる(self):
        for content in ("{ 壊れた JSON", '["check.md"]', '{"written": "check.md"}', '{"written": [1]}'):
            with self.subTest(content=content):
                repo = self.shared()
                repo.write("docs/" + LIST, content)
                self.assert_stopped_untouched(repo, LIST)

    def test_一覧が出力先の外を指す時は_何も消さずに止まる(self):
        outside = ("../他の物.txt", "attached/../../他の物.txt", "../modules/甲/甲.md", "/etc/hosts", "./check.md", "", LIST)
        for path in outside:
            with self.subTest(path=path):
                repo = self.shared()
                repo.write("他の物.txt", "出力先の外に在る，利用者の物\n")
                repo.write("docs/" + LIST, json.dumps({"written": ["check.md", path]}))
                self.assert_stopped_untouched(repo, LIST)

    def test_一覧がモジュールや設定を指す時は_何も消さずに止まる(self):
        # 出力先をリポジトリの根にすると，モジュールの根も設定も，出力先の中に在る
        for path in ("modules/甲/甲.md", "sfk.toml"):
            with self.subTest(path=path):
                repo = Repo(self)
                repo.write("sfk.toml", 'out = "."\n')
                module(repo, "甲")
                repo.write(LIST, json.dumps({"written": [path]}))
                self.assert_stopped_untouched(repo, LIST)

    def test_出力先がモジュールの根の中に在る時は_書かずに止まる(self):
        for out in ("modules", "modules/out", "modules/甲"):
            with self.subTest(out=out):
                repo = Repo(self)
                repo.write("sfk.toml", 'out = "{}"\n'.format(out))
                module(repo, "甲")
                self.assert_stopped_untouched(repo, "out")

    def test_出力先が文献の_PDF_のフォルダの中に在る時は_書かずに止まる(self):
        # （出力先，設定の `refs`．無ければ既定の `refs`）．フォルダは，在っても無くても同じ
        for out, refs in (("refs", None), ("refs/out", None), ("文献/pdf/出力", "文献/pdf")):
            with self.subTest(out=out, refs=refs):
                repo = Repo(self)
                repo.write("sfk.toml", 'out = "{}"\n'.format(out) + ('refs = "{}"\n'.format(refs) if refs else ""))
                module(repo, "甲")
                if refs:
                    repo.write(refs + "/key.pdf", b"%PDF-")
                run = self.assert_stopped_untouched(repo, "out")
                self.assertIn(refs or "refs", run.json["reason"], run)

    def test_出力先がフォルダでない時は_終了コード_2(self):
        repo = Repo(self)
        repo.write("sfk.toml", 'out = "docs"\n')
        module(repo, "甲")
        repo.write("docs", "フォルダではない\n")
        self.assert_stopped_untouched(repo)

    def test_出力先をリポジトリの根にしても_モジュールと設定に触れない(self):
        repo = Repo(self)
        repo.write("sfk.toml", 'out = "."\n')
        module(repo, "甲")
        before = repo.hashes()
        self.assertEqual(repo.run("check").code, 0)
        after = repo.hashes()
        self.assertEqual(sorted(set(after) - set(before)), ["check.md", LIST])
        self.assertEqual({k: after[k] for k in before}, before)


class 利用者の物に触れない(unittest.TestCase):
    def test_打つ前後で_モジュールの根の下と設定のハッシュが変わらない(self):
        repo = Repo(self)
        repo.write("sfk.toml", 'title = "試し"\n')
        mixed(repo)
        repo.write("modules/乙/乙.bin", bytes(range(256)))
        kept = dict(repo.hashes("modules"), **{"sfk.toml": repo.hashes()["sfk.toml"]})
        for argv in (["check"], ["check", "--json"], ["check"]):
            run = repo.run(*argv)
            self.assertEqual(run.code, 1, run)
            now = repo.hashes()
            self.assertEqual({k: now[k] for k in kept}, kept, run)
            self.assertEqual(repo.files("modules"), sorted(k for k in kept if k != "sfk.toml"), run)
        # 道具の中にも，出力の他は書かれない
        self.assertEqual(
            [p for p in repo.files() if p.startswith("sfk/out/")], ["sfk/out/check.md", "sfk/out/" + LIST]
        )


class 人向けの出力(unittest.TestCase):
    def test_件数と_誤りと警告の文と_検査結果の経路を出す(self):
        repo = Repo(self)
        mixed(repo)
        run = repo.run("check")
        self.assertEqual((run.code, run.stderr), (1, ""), run)
        lines = run.stdout.splitlines()
        self.assertEqual(lines[0], "モジュール 3 個，線 3 本，誤り 1 件，警告 1 件，情報 1 件", run)
        listed = repo.run("check", "--json").json["results"]
        for r in listed:
            shown = [line for line in lines if r["text"] in line]
            # 情報は，件数だけ．誤りと警告は，文と符号が出る
            self.assertEqual(len(shown), 0 if r["severity"] == "info" else 1, run)
            for line in shown:
                self.assertIn(r["code"], line, run)
        self.assertIn(str(repo.root / "sfk" / "out" / "check.md"), lines[-1], run)

    def test_誤りが無ければ_終了コード_0(self):
        repo = Repo(self)
        module(repo, "甲")
        run = repo.run("check")
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        self.assertIn("誤り 0 件", run.stdout, run)


class 符号(unittest.TestCase):
    def listed(self, repo):
        """`check --help` の符号の一覧を，[（符号，区分）] で返す"""
        run = repo.run("check", "--help")
        self.assertEqual(run.code, 0, run)
        return re.findall(r"^  ([a-z][a-z0-9-]*) +(誤り|警告|情報)  \S", run.stdout, re.M)

    def test_help_に_全ての符号が_重複無く並ぶ(self):
        repo = Repo(self)
        listed = self.listed(repo)
        codes = [code for code, _severity in listed]
        self.assertGreater(len(codes), 20)
        self.assertEqual(len(codes), len(set(codes)), "符号が重複している")
        for code in codes:
            self.assertRegex(code, r"^[a-z]+(-[a-z0-9]+)+$")

    def test_結果の符号と区分は_help_の一覧の通り(self):
        repo = Repo(self)
        mixed(repo)
        module(repo, "丁", title="別の名前", premises="- `丁`\n- `甲`\n- `甲`", attachments="- 無い `無い.pdf`")
        severities = {"誤り": "error", "警告": "warning", "情報": "info"}
        listed = {code: severities[name] for code, name in self.listed(repo)}
        run = repo.run("check", "--json")
        self.assertGreaterEqual(len(run.json["results"]), 7, run)
        for r in run.json["results"]:
            self.assertEqual(listed.get(r["code"]), r["severity"], r)
            self.assertEqual(sorted(r), ["code", "file", "module", "severity", "text"], r)
            self.assertTrue(r["text"], r)
        self.assertEqual(len(results(run, "error")), run.json["counts"]["errors"], run)


if __name__ == "__main__":
    unittest.main()
