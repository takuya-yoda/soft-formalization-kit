"""`graph`：検査して，検査結果と依存図の頁を出力先に作る

守る範囲：4（依存図と添付の頁の見た目と操作．依存図の頁に渡すデータと雛形）と，1（保つ接点．`graph.html`，出力の一覧，`graph` の終了コードと `--json` の欄）と，5（導入・更新・削除が，利用者の物を変えない事）と，6（文書が，道具と食い違わない事．同梱の KaTeX の説明）

一時のリポジトリで `python3 sfk graph` を打って，終了コード，標準出力，書かれたファイル，
頁に埋め込まれた JSON（図に渡すデータ）だけを見る．頁の見た目・配置・操作と，KaTeX の組版は，
ここでは試さない（人が頁を開いて見る）
"""
import json
import posixpath
import re
import unittest
from urllib.parse import unquote

from sample import module, results
from support import Repo, distribution
from test_page_render import NEEDS_NODE, render_all

# 前回書いた物の一覧のファイル名（出力先の直下）
LIST = "sfk-written.json"
# 依存図の頁（出力先からの相対）
PAGE = "graph.html"

_DATA = re.compile(r'<script id="data" type="application/json">(.*?)</script>', re.S)


def page(repo, out="sfk/out"):
    """依存図の頁の HTML"""
    return repo.read("{}/{}".format(out, PAGE))


def embedded(repo, out="sfk/out"):
    """依存図の頁に埋め込まれた JSON（図に渡すデータ）"""
    found = _DATA.findall(page(repo, out))
    if len(found) != 1:
        raise AssertionError("頁に，データの要素が 1 つだけ在るはず：{} 個".format(len(found)))
    return json.loads(found[0])


def by_id(data):
    """図に渡すデータのモジュールを，名前で引けるようにする"""
    return {m["id"]: m for m in data["modules"]}


class 依存図の頁(unittest.TestCase):
    def test_検査結果と依存図の頁を_既定の出力先に作る(self):
        repo = Repo(self)
        module(repo, "甲", attribute="- 定義")
        module(repo, "乙", premises="- `甲`")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["command"], "graph", run)
        self.assertIn("sfk/out/" + PAGE, repo.files())
        self.assertIn("sfk/out/check.md", repo.files())
        data = embedded(repo)
        self.assertEqual([m["id"] for m in data["modules"]], ["乙", "甲"])
        self.assertEqual(data["edges"], [["甲", "乙"]])
        self.assertEqual(by_id(data)["甲"]["attr"], "定義")


class 設定から入る物(unittest.TestCase):
    def test_設定が無ければ_既定の題と属性と段とマクロが入る(self):
        repo = Repo(self)
        module(repo, "甲")
        self.assertEqual(repo.run("graph").code, 0)
        html, data = page(repo), embedded(repo)
        self.assertIn("<title>依存図</title>", html)
        # 題は，頁の題（ブラウザのタブ）にだけ出る．上の帯には出さない
        self.assertNotIn("<h1", html)
        self.assertEqual(data["title"], "依存図")
        self.assertEqual(
            data["attrs"],
            [
                {"name": "共通認識", "color": "#6b7280", "dark": "#9aa3ae"},
                {"name": "定義", "color": "#1b64be", "dark": "#2f7fe0"},
                {"name": "補題", "color": "#a8641a", "dark": "#a8641a"},
                {"name": "結果", "color": "#00b894", "dark": "#00b894"},
                {"name": "先行結果", "color": "#7aa99c", "dark": "#6f9d91"},
                {"name": "解釈", "color": "#c2408a", "dark": "#c2408a"},
            ],
        )
        # 段は低い順に 0 から．対象外は，段の外の -1 で，末尾に並ぶ．暗い表示の色が設定に無い時は，通常の色
        self.assertEqual(
            data["levels"],
            [
                {"level": 0, "name": "未検証", "color": "#dc3c3d", "dark": "#dc3c3d"},
                {"level": 1, "name": "数値実験", "color": "#fbb315", "dark": "#fbb315"},
                {"level": 2, "name": "手計算・文献との一致確認", "color": "#0aac23", "dark": "#0aac23"},
                {"level": 3, "name": "機械検証", "color": "#1a73e8", "dark": "#4b93f5"},
                {"level": -1, "name": "対象外", "color": "#9ca3af", "dark": "#8b93a0"},
            ],
        )
        self.assertEqual(
            data["vkinds"], [{"key": "author", "name": "著者検証"}, {"key": "third", "name": "第三者検証"}]
        )
        self.assertEqual(data["macros"]["\\dd"], "\\mathop{}\\!\\mathrm{d}{#1}")
        self.assertIn("\\sgn", data["macros"])

    def test_設定を変えると_埋め込まれたデータが変わる(self):
        repo = Repo(self)
        repo.write(
            "sfk.toml",
            """
title = "写像の <依存> & 確度"

[[attribute]]
name = "仮説"
color = "#111111"

[[attribute]]
name = "観測"
color = "#222222"
dark = "#333333"

[[level]]
name = "未確認"
color = "#aa0000"
dark = "#bb0000"

[[level]]
name = "確認済"
color = "#00aa00"

[not_applicable]
name = "枠外"
color = "#cccccc"

[[method]]
name = "再計算"
level = "確認済"

[macros]
"\\\\R" = "\\\\mathbb{R}"
"\\\\dd" = "d"
""",
        )
        module(repo, "甲", attribute="- 観測", author="- 検証者甲, 再計算", third="- 検証者乙, 枠外")
        run = repo.run("graph", "--json")
        self.assertEqual((run.code, results(run, "warning")), (0, []), run)
        html, data = page(repo), embedded(repo)
        # 題は，頁の中では HTML として逃がしてある
        self.assertIn("<title>写像の &lt;依存&gt; &amp; 確度</title>", html)
        self.assertEqual(html.count("写像の &lt;依存&gt; &amp; 確度"), 1)
        self.assertEqual(data["title"], "写像の <依存> & 確度")
        self.assertEqual(
            data["attrs"],
            [
                {"name": "仮説", "color": "#111111", "dark": "#111111"},
                {"name": "観測", "color": "#222222", "dark": "#333333"},
            ],
        )
        self.assertEqual(
            data["levels"],
            [
                {"level": 0, "name": "未確認", "color": "#aa0000", "dark": "#bb0000"},
                {"level": 1, "name": "確認済", "color": "#00aa00", "dark": "#00aa00"},
                {"level": -1, "name": "枠外", "color": "#cccccc", "dark": "#cccccc"},
            ],
        )
        self.assertEqual(data["macros"]["\\R"], "\\mathbb{R}")
        self.assertEqual(data["macros"]["\\dd"], "d")  # 同じ名前は上書き
        self.assertIn("\\abs", data["macros"])  # 既定のマクロは残る
        self.assertEqual(by_id(data)["甲"]["levels"], {"author": 1, "third": -1})

    def test_設定に無い属性は_灰色で_属性の一覧の末尾に足される(self):
        repo = Repo(self)
        module(repo, "甲", attribute="- 仮説")
        module(repo, "乙", attribute="- 仮説")
        module(repo, "丙", attribute="- 予想")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)  # 設定に無い属性は警告で，頁は作られる
        self.assertEqual(
            embedded(repo)["attrs"][6:],
            [
                {"name": "予想", "color": "#9ca3af", "dark": "#8b93a0"},
                {"name": "仮説", "color": "#9ca3af", "dark": "#8b93a0"},
            ],
        )


class 本文(unittest.TestCase):
    def test_本文は_md_の文字のまま入る(self):
        repo = Repo(self)
        claim = "文 **強調** と $x_1 < y$\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n$$\n\\int \\dd{x}\n$$\n続き </script> <!-- 注 -->"
        module(repo, "甲", summary="- 要約の文 $x$", derivation="導出の *文*", claim=claim)
        module(repo, "乙", summary=None, derivation="なし", claim="なし")
        self.assertEqual(repo.run("graph").code, 0)
        modules = by_id(embedded(repo))
        self.assertEqual(modules["甲"]["summary"], "要約の文 $x$")
        self.assertEqual(modules["甲"]["derivation"], "導出の *文*")
        self.assertEqual(modules["甲"]["claim"], claim)
        # 要約が無い時は，モジュール名を出す．「なし」の節は，空
        self.assertEqual(modules["乙"]["summary"], "`乙`")
        self.assertEqual((modules["乙"]["derivation"], modules["乙"]["claim"]), ("", ""))
        # 本文の中の </script> が，頁を壊さない（データの要素は 1 つで，その後ろに頁の部品が続く）
        self.assertEqual(page(repo).count("</script>"), 7)

    def test_前提は_参照と地の文に分かれる(self):
        repo = Repo(self)
        module(repo, "甲")
        module(repo, "乙", premises="地の文の前提\n$$\n\tx = 1\n$$\n続きの文")
        module(repo, "丙", premises="- `甲`\n- `乙`\n- 共通認識の文 $x$\n- 2 行に渡る\n  箇条書きの文\n- `無い`")
        run = repo.run("graph", "--json")
        self.assertEqual((run.code, results(run, "error")), (1, ["premise-unknown"]), run)
        data = embedded(repo)
        modules = by_id(data)
        self.assertEqual(data["edges"], [["甲", "丙"], ["乙", "丙"]])
        self.assertEqual(modules["甲"]["premises"], [])
        # 箇条書きの外の文は，塊として描く
        self.assertEqual(
            modules["乙"]["premises"], [{"text": "地の文の前提\n$$\n\tx = 1\n$$\n続きの文", "block": True}]
        )
        self.assertEqual(
            modules["丙"]["premises"],
            [
                {"ref": "甲", "missing": False},
                {"ref": "乙", "missing": False},
                {"text": "共通認識の文 $x$", "block": False},
                {"text": "2 行に渡る\n箇条書きの文", "block": True},
                {"ref": "無い", "missing": True},
            ],
        )

    def test_画像の表は_本文に書かれた経路から_頁から見た経路を引く(self):
        repo = Repo(self)
        where = module(
            repo,
            "甲",
            summary="- 要約 ![小](s.png)",
            premises="- 前提の図 ![p](p.png)",
            derivation="![外](https://example.org/x.png) ![根](/abs.png) ![無い](無い.png)",
            claim=(
                "![図](fig 1.png) は読まれない書き方．![図](<fig 1.png>) ![符号](a%20b.png) ![下](図/結果.png)\n\n"
                '<img src="raw.png" width="200"> <img src=\'q&amp;a.png\'> <img src="https://example.org/y.png">\n\n'
                "`![コード](code.png)`"
            ),
        )
        for name in ("s.png", "p.png", "fig 1.png", "a b.png", "図/結果.png", "raw.png", "q&a.png"):
            repo.write("{}/{}".format(where, name), b"")
        run = repo.run("graph", "--json")
        self.assertEqual(results(run, "error"), ["image-missing"], run)  # 無い.png だけ
        self.assertEqual(
            by_id(embedded(repo))["甲"]["images"],
            {
                "s.png": "../../modules/%E7%94%B2/s.png",
                "p.png": "../../modules/%E7%94%B2/p.png",
                "無い.png": "../../modules/%E7%94%B2/%E7%84%A1%E3%81%84.png",
                "fig 1.png": "../../modules/%E7%94%B2/fig%201.png",
                "a%20b.png": "../../modules/%E7%94%B2/a%20b.png",
                "a b.png": "../../modules/%E7%94%B2/a%20b.png",
                "図/結果.png": "../../modules/%E7%94%B2/%E5%9B%B3/%E7%B5%90%E6%9E%9C.png",
                "raw.png": "../../modules/%E7%94%B2/raw.png",
                "q&a.png": "../../modules/%E7%94%B2/q%26a.png",
            },
        )

    def test_画像の経路は_出力先と_フォルダ名の接頭辞に従う(self):
        repo = Repo(self)
        repo.write(
            "sfk.toml",
            'out = "docs"\nmodules = "notes/mods"\n[[attribute]]\nname = "定義"\ncolor = "#1b64be"\nprefix = "1-def"\n',
        )
        where = module(repo, "a", folder="1-def_a", root="notes/mods", attribute="- 定義", claim="![図](a.png)")
        repo.write(where + "/a.png", b"")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(by_id(embedded(repo, "docs"))["a"]["images"], {"a.png": "../notes/mods/1-def_a/a.png"})


class 検証と確度(unittest.TestCase):
    def test_著者検証と第三者検証の確度を_別々に持つ(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 数値実験\n- 乙川, 文献との一致", third="- 丙山, 数値計算")
        module(repo, "乙", author="- 甲野, 対象外", third="未検証")
        module(repo, "丙", author="- 甲野, 対象外\n- 乙川, 手計算, 2026-12-18", third="- 丙山, 対象外")
        run = repo.run("graph", "--json")
        self.assertEqual((run.code, results(run, "warning")), (0, []), run)
        modules = by_id(embedded(repo))
        self.assertEqual(modules["甲"]["levels"], {"author": 2, "third": 1})
        self.assertEqual(modules["乙"]["levels"], {"author": -1, "third": 0})
        self.assertEqual(modules["丙"]["levels"], {"author": 2, "third": -1})  # 他の方法の行が在る時は，その行の段
        self.assertEqual(
            modules["甲"]["verification"],
            {
                "author": [
                    {"who": "甲野", "method": "数値実験", "level": 1, "date": None, "stamp": None, "stale": False, "files": []},
                    {"who": "乙川", "method": "文献との一致", "level": 2, "date": None, "stamp": None, "stale": False, "files": []},
                ],
                "third": [
                    {"who": "丙山", "method": "数値計算", "level": 1, "date": None, "stamp": None, "stale": False, "files": []},
                ],
            },
        )
        self.assertEqual(modules["乙"]["verification"]["third"], [])
        self.assertEqual(
            modules["丙"]["verification"]["author"],
            [
                {"who": "甲野", "method": "対象外", "level": -1, "date": None, "stamp": None, "stale": False, "files": []},
                {"who": "乙川", "method": "手計算", "level": 2, "date": "2026-12-18", "stamp": None, "stale": False, "files": []},
            ],
        )

    def test_印が食い違う行には_その旨が付き_確度に数えられていない(self):
        repo = Repo(self)
        module(repo, "甲", claim="初めの主張")
        now = {s["module"]: s["stamp"] for s in repo.run("stamp", "--json").json["stamps"]}["甲"]
        rows = "- 甲野, 手計算, 2026-12-01, {}\n- 乙川, 数値実験".format(now)
        module(repo, "甲", claim="初めの主張", author=rows, third="- 丙山, 手計算, {}".format(now))
        self.assertEqual(repo.run("graph").code, 0)
        fresh = by_id(embedded(repo))["甲"]
        self.assertEqual(fresh["levels"], {"author": 2, "third": 2})
        self.assertEqual([row["stale"] for row in fresh["verification"]["author"]], [False, False])
        self.assertEqual(fresh["verification"]["author"][0]["stamp"], now)

        # 検証の後に，主張が変わった
        module(repo, "甲", claim="変えた主張", author=rows, third="- 丙山, 手計算, {}".format(now))
        run = repo.run("graph", "--json")
        self.assertEqual((run.code, results(run, "warning")), (0, ["verification-stale"] * 2), run)
        stale = by_id(embedded(repo))["甲"]
        self.assertEqual(stale["levels"], {"author": 1, "third": 0})  # 食い違う行は，数えない
        self.assertEqual([row["stale"] for row in stale["verification"]["author"]], [True, False])
        self.assertEqual(
            stale["verification"]["third"],
            [{"who": "丙山", "method": "手計算", "level": 2, "date": None, "stamp": now, "stale": True, "files": []}],
        )
        # 頁は，その行に，この文を添える
        self.assertIn("検証の後に内容が変わった", page(repo))


BIB = """
@article{Kou:2015,
    author = "Kou, Taro and Otsu, Jiro and Hei, Saburo",
    title = "{A study of $x^2$ maps}",
    eprint = "1405.3988",
    archivePrefix = "arXiv",
    doi = "10.1000/example.114",
    journal = "J. Example",
    volume = "114",
    pages = "110505",
    year = "2015"
}
"""

# 見立ての文献の PDF．道具は中身を読まないので，任意のバイトでよい
PDF = b"%PDF-1.4 \x00\xff not a real paper\n"


class 添付と文献(unittest.TestCase):
    def test_添付は写されず_相対の経路で引かれ_画像はプレビューが出る(self):
        repo = Repo(self)
        where = module(
            repo,
            "甲",
            attachments="- 図：`a.png` と，元の `plot 1.py`\n- ノート `a.tex`\n- 読めない形式 `data.bin` `下/図.SVG`\n- 無い画像 `無い.png`",
        )
        repo.write(where + "/a.png", b"\x89PNG")
        repo.write(where + "/plot 1.py", "print(1)\n")
        repo.write(where + "/data.bin", bytes(range(256)))
        repo.write(where + "/下/図.SVG", "<svg/>")
        run = repo.run("graph", "--json")
        self.assertEqual(results(run, "error"), ["attachment-missing"] * 2, run)  # a.tex と 無い.png
        base = "../../modules/%E7%94%B2/"
        self.assertEqual(
            by_id(embedded(repo))["甲"]["attachments"],
            [
                {
                    "text": "図：`a.png` と，元の `plot 1.py`",
                    "files": {"a.png": base + "a.png", "plot 1.py": base + "plot%201.py"},
                    "images": [{"name": "a.png", "href": base + "a.png"}],
                },
                {"text": "ノート `a.tex`", "files": {"a.tex": None}, "images": []},
                {
                    "text": "読めない形式 `data.bin` `下/図.SVG`",
                    "files": {"data.bin": base + "data.bin", "下/図.SVG": base + "%E4%B8%8B/%E5%9B%B3.SVG"},
                    "images": [{"name": "下/図.SVG", "href": base + "%E4%B8%8B/%E5%9B%B3.SVG"}],
                },
                {"text": "無い画像 `無い.png`", "files": {"無い.png": None}, "images": []},
            ],
        )
        # 添付は，出力先に写されない
        written = " ".join(repo.files("sfk/out"))
        for name in ("a.png", "plot", "data.bin", "SVG"):
            self.assertNotIn(name, written)

    def test_添付が無いモジュールは_空の一覧(self):
        repo = Repo(self)
        module(repo, "甲")
        module(repo, "乙", attachments="なし", references="なし")
        self.assertEqual(repo.run("graph").code, 0)
        for found in embedded(repo)["modules"]:
            self.assertEqual((found["attachments"], found["refs"]), ([], []), found["id"])

    def test_文献の欄に_書誌の_1_行とリンクが入る(self):
        repo = Repo(self)
        repo.write("refs.bib", BIB)
        repo.write("sfk.toml", 'bib = "refs.bib"\n')
        module(repo, "甲", references="- Kou:2015\n- Nobody:2000")
        run = repo.run("graph", "--json")
        self.assertEqual((run.code, results(run, "error")), (1, ["reference-unknown"]), run)
        known, unknown = by_id(embedded(repo))["甲"]["refs"]
        self.assertEqual(known["cite"], "Kou:2015")
        self.assertFalse(known["missing"])
        self.assertEqual(
            known["html"],
            'Kou, Otsu, Hei, <em>A study of <span class="math inline">x^2</span> maps</em>, '
            "J. Example <strong>114</strong>, 110505 (2015)",
        )
        self.assertEqual(
            known["links"],
            [
                {"name": "DOI", "href": "https://doi.org/10.1000/example.114"},
                {"name": "arXiv:1405.3988", "href": "https://arxiv.org/abs/1405.3988"},
            ],
        )
        self.assertEqual(unknown, {"cite": "Nobody:2000", "html": "", "links": [], "missing": True})
        # check --json の文献の欄は，これに `file`（文献の PDF の経路．ここでは無い）を足した物
        self.assertEqual(
            {m["name"]: m for m in run.json["modules"]}["甲"]["references"],
            [dict(known, file=None), dict(unknown, file=None)],
        )

    def test_文献の_PDF_が在る文献は_リンクの末尾に_PDF_のリンクを持つ(self):
        repo = Repo(self)
        repo.write("refs.bib", BIB)
        repo.write("sfk.toml", 'bib = "refs.bib"\n')
        repo.write("refs/Kou:2015.pdf", PDF)
        repo.write("refs/Shiryo:2000aa.pdf", PDF)
        module(repo, "甲", references="- Kou:2015\n- Shiryo:2000aa")
        run = repo.run("graph", "--json")
        self.assertEqual((run.code, results(run, "error")), (0, []), run)
        both, only = by_id(embedded(repo))["甲"]["refs"]
        # リンク先は，頁（sfk/out/graph.html）からの相対の経路
        self.assertEqual(
            both["links"],
            [
                {"name": "DOI", "href": "https://doi.org/10.1000/example.114"},
                {"name": "arXiv:1405.3988", "href": "https://arxiv.org/abs/1405.3988"},
                {"name": "PDF", "href": "../../refs/Kou%3A2015.pdf"},
            ],
        )
        # 文献の PDF だけの文献は，書誌の 1 行の所に，ファイル名が出る
        self.assertEqual(
            only,
            {
                "cite": "Shiryo:2000aa",
                "html": "Shiryo:2000aa.pdf",
                "links": [{"name": "PDF", "href": "../../refs/Shiryo%3A2000aa.pdf"}],
                "missing": False,
            },
        )
        # 文献の PDF は，出力先に写されない（添付と同じ）
        self.assertNotIn(".pdf", " ".join(repo.files("sfk/out")))
        # check --json のリンクには足されない（そちらは，欄 `file` が経路を持つ）
        self.assertEqual(
            [
                (found["file"], [link["name"] for link in found["links"]])
                for found in {m["name"]: m for m in run.json["modules"]}["甲"]["references"]
            ],
            [("refs/Kou:2015.pdf", ["DOI", "arXiv:1405.3988"]), ("refs/Shiryo:2000aa.pdf", [])],
        )

    def test_出力先と文献の_PDF_の置き場を変えても_PDF_のリンクは_頁から文献の_PDF_を指す(self):
        repo = Repo(self)
        repo.write("sfk.toml", 'out = "docs/図"\nrefs = "文献/pdf"\n')
        repo.write("文献/pdf/Shiryo:2000aa.pdf", PDF)
        module(repo, "甲", references="- Shiryo:2000aa")
        self.assertEqual(repo.run("graph").code, 0)
        (found,) = by_id(embedded(repo, "docs/図"))["甲"]["refs"]
        (link,) = found["links"]
        self.assertEqual(link["name"], "PDF")
        # ブラウザと同じに読む：`%` の符号を文字に戻し，頁の在るフォルダからの相対として解く
        self.assertEqual(
            posixpath.normpath(posixpath.join("docs/図", unquote(link["href"]))), "文献/pdf/Shiryo:2000aa.pdf"
        )
        self.assertNotIn(":", link["href"])  # `%` の符号にした形


class 同梱の物(unittest.TestCase):
    def test_頁が要る物が出力先に写され_出力先だけで頁が開ける(self):
        repo = Repo(self)
        module(repo, "甲")
        empty = repo.path("空の PATH")
        empty.mkdir()
        # 外部の命令（pandoc など）を 1 つも見つけられない環境で打つ
        run = repo.run("graph", "--json", env={"PATH": str(empty)})
        self.assertEqual(run.code, 0, run)
        written = run.json["written"]
        for path in (
            "graph.html",
            "check.md",
            "page/sfk_markdown.js",
            "page/sfk_layout.js",
            "vendor/markdown-it/markdown-it.umd.min.js",
            "vendor/markdown-it/LICENSE",
            "vendor/markdown-it/LICENSE-dependencies",
            "vendor/katex/katex.min.js",
            "vendor/katex/katex.min.css",
            "vendor/katex/LICENSE",
            "vendor/katex/fonts/KaTeX_Main-Regular.woff2",
            "vendor/katex/fonts/KaTeX_Math-Italic.woff2",
        ):
            self.assertIn(path, written)
        self.assertEqual(len([path for path in written if path.startswith("vendor/katex/fonts/")]), 20, written)
        # 書いた物の一覧は，出力先に在る物の全て（一覧のファイル自身を除く）
        self.assertEqual(repo.files("sfk/out"), sorted("sfk/out/" + path for path in written + [LIST]))
        self.assertEqual(json.loads(repo.read("sfk/out/" + LIST)), {"written": written})
        # 写しは，道具の中の物と同じ中身．道具の中では，`vendor/` は内部の直下，`page/` は依存図の部品の隣に在る
        hashes = repo.hashes()
        for path in written:
            if path.startswith("vendor/"):
                self.assertEqual(hashes["sfk/out/" + path], hashes["sfk/internal/" + path], path)
            if path.startswith("page/"):
                self.assertEqual(hashes["sfk/out/" + path], hashes["sfk/internal/graph/" + path], path)
        # 頁が読む物は，全て出力先の中に在る（ネットワークは要らない）
        html = page(repo)
        loaded = re.findall(r'<script src="([^"]*)"', html) + re.findall(r'<link rel="stylesheet" href="([^"]*)"', html)
        self.assertEqual(
            loaded,
            [
                "vendor/katex/katex.min.js",
                "vendor/markdown-it/markdown-it.umd.min.js",
                "page/sfk_markdown.js",
                "page/sfk_layout.js",
                "vendor/katex/katex.min.css",
            ],
        )
        for path in loaded:
            self.assertIn(path, written)
        self.assertNotRegex(html, r'(src|href)="(https?:)?//')
        # KaTeX の CSS が引くフォントのうち，woff2 の物が全て在る
        fonts = re.findall(r"url\((fonts/[^)]*\.woff2)\)", repo.read("sfk/out/vendor/katex/katex.min.css"))
        self.assertEqual(len(fonts), 20)
        for font in fonts:
            self.assertIn("vendor/katex/" + font, written)

    def test_同梱の_KaTeX_に_版とライセンスの文が在る(self):
        repo = Repo(self)
        self.assertIn('version:"0.16.11"', repo.read("sfk/internal/vendor/katex/katex.min.js"))
        self.assertIn("Permission is hereby granted, free of charge", repo.read("sfk/internal/vendor/katex/LICENSE"))
        self.assertIn("0.16.11", repo.read("sfk/internal/vendor/katex/README.md"))


class 出力先(unittest.TestCase):
    def shared(self):
        """利用者の物と，前回道具が書いた物が混ざった出力先（docs/）を持つリポジトリを作る"""
        repo = Repo(self)
        repo.write("sfk.toml", 'out = "docs"\n')
        module(repo, "甲")
        repo.write("docs/index.html", "<p>利用者の頁</p>\n")
        repo.write("docs/vendor/利用者の物.js", "消さない\n")
        repo.write("docs/page/利用者のメモ.txt", "消さない\n")
        # 前回道具が書いた物：今回は書かない物も含む
        repo.write("docs/check.md", "古い検査結果\n")
        repo.write("docs/graph.html", "古い頁\n")
        repo.write("docs/vendor/katex/katex.min.js", "古い KaTeX\n")
        repo.write("docs/vendor/古い物/古い.js", "今の版は書かない\n")
        repo.write("docs/古いフォルダ/下/古い頁.html", "今の版は書かない\n")
        listed = ["check.md", "graph.html", "vendor/katex/katex.min.js", "vendor/古い物/古い.js",
                  "古いフォルダ/下/古い頁.html", "既に無い.html"]
        repo.write("docs/" + LIST, json.dumps({"written": listed}))
        return repo

    def test_設定の出力先で_前回書いた物だけを消して作り直し_一覧に無いファイルに触れない(self):
        repo = self.shared()
        before = repo.hashes()
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["out"], str(repo.root / "docs"), run)
        self.assertEqual(repo.files("sfk/out"), [])
        after = repo.hashes()
        mine = ["docs/index.html", "docs/vendor/利用者の物.js", "docs/page/利用者のメモ.txt"]
        for path in mine:
            self.assertEqual(after[path], before[path], path)
        # 在るのは，利用者の物と，今回書いた物と，一覧だけ．前回の物で今回書かない物は，消えている
        written = run.json["written"]
        self.assertEqual(repo.files("docs"), sorted(mine + ["docs/" + path for path in written + [LIST]]))
        self.assertNotIn("vendor/古い物/古い.js", written)
        self.assertFalse(repo.path("docs/vendor/古い物").exists())
        self.assertFalse(repo.path("docs/古いフォルダ").exists())
        self.assertEqual(json.loads(repo.read("docs/" + LIST)), {"written": written})
        # 前回の物は，作り直されている
        self.assertNotEqual(after["docs/graph.html"], before["docs/graph.html"])
        self.assertEqual(after["docs/vendor/katex/katex.min.js"], after["sfk/internal/vendor/katex/katex.min.js"])
        self.assertEqual(embedded(repo, "docs")["modules"][0]["id"], "甲")

    def test_書く先に_一覧に無いファイルが在ると_上書きせずに止まる(self):
        for taken in ("graph.html", "vendor/katex/katex.min.css", "page/sfk_markdown.js"):
            with self.subTest(taken=taken):
                repo = Repo(self)
                module(repo, "甲")
                repo.write("sfk/out/" + taken, "利用者が自分で置いた物\n")
                before = repo.hashes()
                run = repo.run("graph", "--json")
                self.assertEqual(run.code, 2, run)
                self.assertEqual(run.json["existing"], [taken], run)
                self.assertEqual(repo.hashes(), before, "止まった時は，何も消さず，何も書かない")

    def test_打ち直すと_同じ物になる(self):
        repo = Repo(self)
        module(repo, "甲", claim="$x$")
        module(repo, "乙", premises="- `甲`")
        self.assertEqual(repo.run("graph").code, 0)
        first = repo.hashes("sfk/out")
        self.assertEqual(repo.run("graph").code, 0)
        self.assertEqual(repo.hashes("sfk/out"), first)

    def test_graph_の後に_check_を打っても_依存図の頁と同梱の物は残る(self):
        repo = Repo(self)
        module(repo, "甲")
        drawn = repo.run("graph", "--json")
        self.assertEqual(drawn.code, 0, drawn)
        before = repo.hashes("sfk/out")
        module(repo, "乙", premises="- `甲`")  # 検査結果が変わる
        run = repo.run("check", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["written"], ["check.md"], run)  # check が書くのは，自分の文書だけ
        after = repo.hashes("sfk/out")
        self.assertEqual(sorted(after), sorted(before))
        changed = sorted(path for path in after if after[path] != before[path])
        self.assertEqual(changed, ["sfk/out/check.md"])
        self.assertIn("`乙`", repo.read("sfk/out/check.md"))
        # 一覧には，依存図の物が載ったまま（次の graph と uninstall が，道具の物として扱える）
        self.assertEqual(json.loads(repo.read("sfk/out/" + LIST)), {"written": drawn.json["written"]})
        again = repo.run("graph", "--json")
        self.assertEqual(again.code, 0, again)
        self.assertEqual([m["id"] for m in embedded(repo)["modules"]], ["乙", "甲"])


class 結果の出し方(unittest.TestCase):
    def mixed(self):
        """誤りと警告の在る，小さな束を書く"""
        repo = Repo(self)
        repo.write("sfk.toml", 'title = "試し"\n')
        module(repo, "甲", attribute="- 定義")
        where = module(repo, "乙", premises="- `甲`\n- `無い`", attachments="- 読めない形式 `乙.bin`")
        repo.write(where + "/乙.bin", bytes(range(256)))
        module(repo, "丙", attribute="- 仮説", premises="- `乙`", author="- 甲野, 祈り")
        return repo

    def test_モジュールに誤りが在っても頁は作られ_終了コードは_1(self):
        repo = self.mixed()
        run = repo.run("graph", "--json")
        self.assertEqual((run.code, run.json["ok"]), (1, False), run)
        self.assertEqual(results(run, "error"), ["premise-unknown"], run)
        self.assertIn("graph.html", run.json["written"], run)
        self.assertEqual([m["id"] for m in embedded(repo)["modules"]], ["丙", "乙", "甲"])
        self.assertIn("premise-unknown", repo.read("sfk/out/check.md"))

    def test_json_は_check_と同じ中身に加えて_書いたファイルの一覧を持つ(self):
        repo = self.mixed()
        graph = repo.run("graph", "--json")
        check = repo.run("check", "--json")
        self.assertEqual((graph.code, check.code), (1, 1), graph)
        self.assertEqual(sorted(graph.json), sorted(check.json))
        for key in check.json:
            if key not in ("command", "written"):
                self.assertEqual(graph.json[key], check.json[key], key)
        self.assertEqual(graph.json["counts"], {"modules": 3, "edges": 2, "errors": 1, "warnings": 2, "infos": 0})
        self.assertEqual(graph.json["out"], str(repo.root / "sfk" / "out"), graph)
        self.assertEqual(sorted("sfk/out/" + path for path in graph.json["written"] + [LIST]), repo.files("sfk/out"))

    def test_人向けには_件数と_検査結果と依存図の経路を出す(self):
        repo = self.mixed()
        run = repo.run("graph")
        self.assertEqual((run.code, run.stderr), (1, ""), run)
        lines = run.stdout.splitlines()
        self.assertEqual(lines[0], "モジュール 3 個，線 2 本，誤り 1 件，警告 2 件，情報 0 件", run)
        self.assertEqual(
            lines[-2:],
            [
                "検査結果：{}".format(repo.root / "sfk" / "out" / "check.md"),
                "依存図：{}".format(repo.root / "sfk" / "out" / "graph.html"),
            ],
            run,
        )

    def test_打つ前後で_モジュールの根の下と設定のハッシュが変わらない(self):
        repo = self.mixed()
        kept = dict(repo.hashes("modules"), **{"sfk.toml": repo.hashes()["sfk.toml"]})
        tool = {path: digest for path, digest in repo.hashes("sfk").items() if not path.startswith("sfk/out/")}
        for argv in (["graph"], ["graph", "--json"], ["check"], ["graph"]):
            run = repo.run(*argv)
            self.assertEqual(run.code, 1, run)
            now = repo.hashes()
            self.assertEqual({path: now[path] for path in kept}, kept, run)
            self.assertEqual(repo.files("modules"), sorted(path for path in kept if path != "sfk.toml"), run)
            # 書かれるのは，出力先だけ
            self.assertEqual({p: d for p, d in now.items() if not p.startswith("sfk/out/") and p not in kept}, tool, run)

    def test_モジュールの根が無い時は_何も書かずに終了コード_2(self):
        repo = Repo(self)
        before = repo.hashes()
        run = repo.run("graph", "--json")
        self.assertEqual((run.code, run.json["ok"]), (2, False), run)
        self.assertEqual(repo.hashes(), before)

    def test_モジュールが_1_つも無くても_頁は作られる(self):
        repo = Repo(self)
        repo.path("modules").mkdir()
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        data = embedded(repo)
        self.assertEqual((data["modules"], data["edges"]), ([], []))

    def test_頁の文言に_ブロック_が残っていない(self):
        repo = Repo(self)
        module(repo, "甲")
        self.assertEqual(repo.run("graph").code, 0)
        self.assertNotIn("ブロック", page(repo))
        self.assertIn("モジュールを選ぶと", page(repo))
        # モジュールを選んでいない時の詳細に出すのは，題と，この 1 行だけ（凡例と操作の一覧は出さない）
        self.assertIn("<p>1 モジュール = 前提から導出を経て主張を出す塊</p>", page(repo))
        for gone in ("モジュールの色：属性", "右上の丸印", "<h3>操作</h3>"):
            self.assertNotIn(gone, page(repo))
        self.assertNotIn("ブロック", repo.read("sfk/out/check.md"))

    def test_頁の文言が_文献のファイルにも文献の_PDF_にも無い文献だと言う(self):
        repo = Repo(self)
        module(repo, "甲")
        self.assertEqual(repo.run("graph").code, 0)
        self.assertIn("文献の一覧（.bib）にも，文献の PDF にも無い", page(repo))
        self.assertNotIn("文献の一覧（.bib）に無い", page(repo))

    def test_雛形に_行頭の数式の塊の余白と_食い違う行の表示が在る(self):
        # 見た目そのものは人が見る．ここでは，雛形が，頁の描画の出す要素（p.math-block）と，
        # データの欄（stale）を受けている事だけを確かめる
        repo = Repo(self)
        module(repo, "甲")
        self.assertEqual(repo.run("graph").code, 0)
        html = page(repo)
        self.assertRegex(html, r"p\.math-block \{ margin: 0; \}")
        self.assertIn("v.stale", html)
        self.assertIn("sfkMarkdown.render", html)
        self.assertIn("katex.render", html)

    def test_使い方の文が_書く物と終了コードを言う(self):
        repo = Repo(self)
        run = repo.run("graph", "--help")
        self.assertEqual(run.code, 0, run)
        for word in ("graph.html", "check.md", "sfk-written.json", "vendor/", "sfk.toml", "終了コード"):
            self.assertIn(word, run.stdout, run)


class 端から端までの通し(unittest.TestCase):
    """引き継ぎ元の束と同じ並べ方（接頭辞付きのフォルダ，根の直下の out/）で，検査から頁までを通す"""

    def build(self):
        repo = Repo(self)
        repo.write("ref.bib", BIB)
        repo.write(
            "sfk.toml",
            'out = "out"\nbib = "ref.bib"\n'
            + "".join(
                '[[attribute]]\nname = "{}"\ncolor = "#123456"\nprefix = "{}"\n'.format(name, prefix)
                for name, prefix in (("定義", "1-def"), ("先行結果", "2-prior"), ("結果", "4-result"))
            ),
        )
        a = module(
            repo,
            "a",
            folder="1-def_a",
            attribute="- 定義",
            summary="- a の要約 $x$",
            claim="文\n\n![図](a.png)\n\n$$\n\\int\\dd{x}\n$$",
            attachments="- 図：`a.png`\n- ノート `a.tex`",
            references="- Kou:2015\n- Nobody:2000",
        )
        repo.write(a + "/a.png", b"")
        module(repo, "b", folder="4-result_b", premises="- `a`", author="- 甲野, 数値実験", third="- 丙山, 機械検証")
        return repo

    def test_検査結果と_頁と_同梱の物が出来て_データが揃う(self):
        repo = self.build()
        kept = dict(repo.hashes("modules"), **{name: repo.hashes()[name] for name in ("sfk.toml", "ref.bib")})
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 1, run)  # 誤りが在るので 1
        self.assertEqual(results(run, "error"), ["attachment-missing", "reference-unknown"], run)
        data = embedded(repo, "out")
        modules = by_id(data)
        self.assertEqual(list(modules), ["a", "b"])
        self.assertEqual(data["edges"], [["a", "b"]])
        self.assertEqual([kind["name"] for kind in data["vkinds"]], ["著者検証", "第三者検証"])
        self.assertEqual([attr["name"] for attr in data["attrs"]], ["定義", "先行結果", "結果"])
        self.assertIn("\\dd", data["macros"])
        self.assertEqual(
            [level["name"] for level in data["levels"]],
            ["未検証", "数値実験", "手計算・文献との一致確認", "機械検証", "対象外"],
        )
        self.assertEqual(modules["b"]["levels"], {"author": 1, "third": 3})
        self.assertEqual(modules["a"]["levels"], {"author": 0, "third": 0})
        # 本文は .md の文字のまま．画像と添付は，頁から見た相対の経路で引く
        self.assertEqual(modules["a"]["claim"], "文\n\n![図](a.png)\n\n$$\n\\int\\dd{x}\n$$")
        self.assertEqual(modules["a"]["images"], {"a.png": "../modules/1-def_a/a.png"})
        figure, note = modules["a"]["attachments"]
        self.assertEqual(figure["files"], {"a.png": "../modules/1-def_a/a.png"})
        self.assertEqual(figure["images"], [{"name": "a.png", "href": "../modules/1-def_a/a.png"}])
        self.assertEqual((note["files"], note["images"]), ({"a.tex": None}, []))
        known, unknown = modules["a"]["refs"]
        self.assertTrue(known["links"][0]["href"].startswith("https://doi.org/"), known)
        self.assertIn("<em>", known["html"])
        self.assertTrue(unknown["missing"])
        self.assertEqual(unknown["links"], [])
        # 同梱の物と，検査結果の文書
        self.assertTrue(repo.path("out/vendor/katex/katex.min.js").is_file())
        check = repo.read("out/check.md")
        self.assertIn("`a.tex`", check)
        self.assertIn("`Nobody:2000`", check)
        self.assertIn("確度（著者検証） | 確度（第三者検証）", check)
        # 利用者の物は，変わらない
        now = repo.hashes()
        self.assertEqual({path: now[path] for path in kept}, kept)

    @NEEDS_NODE
    def test_頁の側の関数が_埋め込まれたデータから_本文と添付を描ける(self):
        repo = self.build()
        self.assertEqual(repo.run("graph").code, 1)
        a = by_id(embedded(repo, "out"))["a"]
        figure, note = a["attachments"]
        summary, claim, linked, missing = render_all(
            [
                (a["summary"], {"inline": True, "images": a["images"]}),
                (a["claim"], {"images": a["images"]}),
                (figure["text"], {"inline": True, "files": figure["files"]}),
                (note["text"], {"inline": True, "files": note["files"]}),
            ],
            load_as="page",
        )
        self.assertEqual(summary, 'a の要約 <span class="math inline">x</span>')
        self.assertIn('<img src="../modules/1-def_a/a.png" alt="図">', claim)
        self.assertIn('<p class="math-block"><span class="math display">', claim)
        self.assertIn("\\int\\dd{x}", claim)
        self.assertIn('<a href="../modules/1-def_a/a.png" target="_blank" rel="noopener">a.png</a>', linked)
        self.assertIn('<span class="none">a.tex（ファイルが無い）</span>', missing)


class 導入先での依存図(unittest.TestCase):
    def test_導入した道具で頁が作れ_uninstall_で出力が消え_モジュールと設定は残る(self):
        target = Repo(self, tool=False)
        self.assertEqual(distribution(self).run("install", target.root).code, 0)
        target.write("sfk.toml", 'title = "試し"\n')
        where = module(target, "甲", claim="![図](甲.png)", attachments="- 図 `甲.png`")
        target.write(where + "/甲.png", b"")
        kept = dict(target.hashes("modules"), **{"sfk.toml": target.hashes()["sfk.toml"]})
        run = target.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(embedded(target)["title"], "試し")
        self.assertIn("sfk/out/vendor/katex/fonts/KaTeX_Main-Regular.woff2", target.files("sfk/out"))
        self.assertEqual(target.run("check").code, 0)  # check を挟んでも，依存図の物は一覧に残る
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.hashes(), kept, run)  # 残るのは，モジュールと設定だけ


if __name__ == "__main__":
    unittest.main()
