"""添付の `.md` の頁：`graph` が，添付の節に載った `.md` を 1 枚ずつ頁にし，依存図のリンクを頁へ向ける

一時のリポジトリで `python3 sfk graph` を打って，書かれた頁（題，同梱の物と正本への経路，
埋め込まれた JSON）と，依存図の頁のデータの中のリンクだけを見る．頁の本文は，`.md` の文字のまま
埋め込まれ，頁の中で HTML になる．その描画は，Node が在る時だけ，頁の描画の関数に通して確かめる．
頁の見た目と，KaTeX の組版は，ここでは試さない（人が頁を開いて見る）
"""
import json
import os
import posixpath
import re
import unittest
from html import unescape as html_unescape
from urllib.parse import unquote

from sample import module, results
from support import Repo, distribution
from test_graph import LIST, by_id, embedded
from test_page_render import NEEDS_NODE, NODE, render_all

# 引き継ぎ元の束と同じ並べ方（接頭辞付きのフォルダ，根の直下の out/）の設定
PREFIXED = 'out = "out"\n[[attribute]]\nname = "定義"\ncolor = "#123456"\nprefix = "1-def"\n'

_DATA = re.compile(r'<script id="data" type="application/json">(.*?)</script>', re.S)
_SOURCE = re.compile(r'<header>正本：<a href="([^"]*)">(.*?)</a>')


def data_of(html):
    """添付の頁に埋め込まれた JSON（頁に渡すデータ）"""
    found = _DATA.findall(html)
    if len(found) != 1:
        raise AssertionError("頁に，データの要素が 1 つだけ在るはず：{} 個".format(len(found)))
    return json.loads(found[0])


def target(page, href):
    """頁（根からの相対の経路）の中のリンク `href` が指す先を，根からの相対の経路で返す

    ブラウザと同じに読む：`%` の符号を文字に戻し，頁の在るフォルダからの相対として解く
    """
    return posixpath.normpath(posixpath.join(posixpath.dirname(page), unquote(href)))


def loaded(html):
    """頁が読む同梱の物の経路：`<script src>` を書かれた順に，その後ろにスタイルシート"""
    return re.findall(r'<script src="([^"]*)"', html) + re.findall(r'<link rel="stylesheet" href="([^"]*)"', html)


def links(repo, name, out="sfk/out"):
    """依存図の頁のデータの中の，モジュール `name` の添付のリンク（ファイル名 → リンク先）"""
    found = {}
    for attachment in by_id(embedded(repo, out))[name]["attachments"]:
        found.update(attachment["files"])
    return found

def pages(repo, out="sfk/out"):
    """出力先に在る添付の頁（出力先からの相対の経路）の一覧"""
    return [path[len(out) + 1 :] for path in repo.files(out + "/attached")]


class 添付の頁(unittest.TestCase):
    def test_添付の_md_が頁になり_依存図のリンクが頁へ向く(self):
        # 引き継ぎ元のテスト（添付の .md の頁）を，新しい決定に合わせて移した物
        repo = Repo(self)
        repo.write("sfk.toml", PREFIXED)
        a = module(repo, "a", folder="1-def_a", attribute="- 定義", attachments="- 備考 `a_notes.md`\n- ノート `a.tex`")
        note = "# a の備考\n\n| x | y |\n|---|---|\n| $\\dd{x}$ | 1 |\n\n![図](a.png)\n"
        repo.write(a + "/a_notes.md", note)
        repo.write(a + "/a.tex", "")
        repo.write(a + "/a.png", b"")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        page = "out/attached/1-def_a/a_notes.md.html"
        self.assertIn("attached/1-def_a/a_notes.md.html", run.json["written"])
        html = repo.read(page)
        self.assertIn("<title>a の備考</title>", html)
        # 本文は .md の文字のまま入り，数式のマクロは設定の物
        data = data_of(html)
        self.assertEqual(data["text"], note)
        self.assertEqual(data["macros"]["\\dd"], "\\mathop{}\\!\\mathrm{d}{#1}")
        # 同梱の物（KaTeX など）は，頁から見た経路で引く
        self.assertIn('<link rel="stylesheet" href="../../vendor/katex/katex.min.css">', html)
        # 頁の先頭に，正本へのリンク
        self.assertEqual(_SOURCE.findall(html), [("../../../modules/1-def_a/a_notes.md", "1-def_a/a_notes.md")])
        # 画像は，頁から見た経路
        self.assertEqual(data["images"], {"a.png": "../../../modules/1-def_a/a.png"})
        # 依存図のリンク：.md は頁を引き，他の添付は元のファイルを引く
        self.assertEqual(
            links(repo, "a", "out"),
            {"a_notes.md": "attached/1-def_a/a_notes.md.html", "a.tex": "../modules/1-def_a/a.tex"},
        )

    def test_添付の節に載っていて_実在する_md_だけが頁になる(self):
        repo = Repo(self)
        where = module(
            repo,
            "甲",
            attachments="- 載っている `note.md` と，大文字の `MEMO.MD`\n- 無い `無い.md`\n- 他の形式 `data.csv` `note.md.txt`",
        )
        for name in ("note.md", "MEMO.MD", "載っていない.md", "data.csv", "note.md.txt"):
            repo.write("{}/{}".format(where, name), "本文\n")
        run = repo.run("graph", "--json")
        self.assertEqual(results(run, "error"), ["attachment-missing"], run)  # 無い.md
        self.assertEqual(pages(repo), ["attached/甲/MEMO.MD.html", "attached/甲/note.md.html"])
        base = "../../modules/%E7%94%B2/"
        self.assertEqual(
            links(repo, "甲"),
            {
                "note.md": "attached/%E7%94%B2/note.md.html",
                "MEMO.MD": "attached/%E7%94%B2/MEMO.MD.html",
                "無い.md": None,
                "data.csv": base + "data.csv",
                "note.md.txt": base + "note.md.txt",
            },
        )

    def test_添付の無いモジュールだけなら_頁のフォルダは作られない(self):
        repo = Repo(self)
        module(repo, "甲")
        self.assertEqual(repo.run("graph").code, 0)
        self.assertFalse(repo.path("sfk/out/attached").exists())

    def test_UTF8_として読めない_md_は頁にならず_止まらない(self):
        repo = Repo(self)
        where = module(repo, "甲", attachments="- 古い文字コードのノート `sjis.md`\n- 読める `ok.md`")
        repo.write(where + "/sjis.md", "# 備考\n".encode("cp932"))
        repo.write(where + "/ok.md", "# 読める\n")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(pages(repo), ["attached/甲/ok.md.html"])
        # 頁にならなかった .md のリンクは，元のファイルへ向いたまま
        self.assertEqual(links(repo, "甲")["sjis.md"], "../../modules/%E7%94%B2/sjis.md")

    def test_BOM_付きの_md_も_題が取れる(self):
        repo = Repo(self)
        where = module(repo, "甲", attachments="- ノート `bom.md`")
        repo.write(where + "/bom.md", b"\xef\xbb\xbf# \xe5\x82\x99\xe8\x80\x83\n")
        self.assertEqual(repo.run("graph").code, 0)
        html = repo.read("sfk/out/attached/甲/bom.md.html")
        self.assertIn("<title>備考</title>", html)
        self.assertEqual(data_of(html)["text"], "# 備考\n")


class 出力先(unittest.TestCase):
    def test_頁は一覧に入り_添付から外した_md_の頁は_次に打った時に消える(self):
        repo = Repo(self)
        where = module(repo, "甲", attachments="- ノート `残す.md` `外す.md`")
        repo.write(where + "/残す.md", "# 残す\n")
        repo.write(where + "/外す.md", "# 外す\n")
        module(repo, "乙", attachments="- ノート `乙の備考.md`")
        repo.write("modules/乙/乙の備考.md", "# 乙の備考\n")
        first = repo.run("graph", "--json")
        self.assertEqual(first.code, 0, first)
        made = ["attached/乙/乙の備考.md.html", "attached/甲/外す.md.html", "attached/甲/残す.md.html"]
        self.assertEqual(pages(repo), made)
        for path in made:
            self.assertIn(path, first.json["written"])
        self.assertEqual(json.loads(repo.read("sfk/out/" + LIST)), {"written": first.json["written"]})
        # 利用者が，頁のフォルダに自分の物を置いている
        repo.write("sfk/out/attached/甲/利用者のメモ.txt", "消さない\n")
        # 添付から外す（.md そのものは，フォルダに残っている）．乙は，添付を無くす
        module(repo, "甲", attachments="- ノート `残す.md`")
        module(repo, "乙")
        second = repo.run("graph", "--json")
        self.assertEqual(second.code, 0, second)
        self.assertEqual(pages(repo), ["attached/甲/利用者のメモ.txt", "attached/甲/残す.md.html"])
        self.assertNotIn("attached/甲/外す.md.html", second.json["written"])
        self.assertFalse(repo.path("sfk/out/attached/乙").exists())  # 空になったフォルダも消える
        self.assertEqual(repo.read("sfk/out/attached/甲/利用者のメモ.txt"), "消さない\n")
        self.assertEqual(links(repo, "甲"), {"残す.md": "attached/%E7%94%B2/%E6%AE%8B%E3%81%99.md.html"})

    def test_頁は_打つたびに正本から作り直され_打ち直すと同じ物になる(self):
        repo = Repo(self)
        where = module(repo, "甲", attachments="- ノート `note.md`")
        repo.write(where + "/note.md", "# 初めの題\n\n初めの本文\n")
        self.assertEqual(repo.run("graph").code, 0)
        first = repo.hashes("sfk/out")
        self.assertEqual(repo.run("graph").code, 0)
        self.assertEqual(repo.hashes("sfk/out"), first)
        repo.write(where + "/note.md", "# 直した題\n\n直した本文\n")
        self.assertEqual(repo.run("graph").code, 0)
        html = repo.read("sfk/out/attached/甲/note.md.html")
        self.assertIn("<title>直した題</title>", html)
        self.assertEqual(data_of(html)["text"], "# 直した題\n\n直した本文\n")

    def test_書く先に_一覧に無いファイルが在ると_上書きせずに止まる(self):
        repo = Repo(self)
        where = module(repo, "甲", attachments="- ノート `note.md`")
        repo.write(where + "/note.md", "# 備考\n")
        repo.write("sfk/out/attached/甲/note.md.html", "利用者が自分で置いた物\n")
        before = repo.hashes()
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 2, run)
        self.assertEqual(run.json["existing"], ["attached/甲/note.md.html"], run)
        self.assertEqual(repo.hashes(), before, "止まった時は，何も消さず，何も書かない")

    def test_graph_の後に_check_を打っても_頁は残る(self):
        repo = Repo(self)
        where = module(repo, "甲", attachments="- ノート `note.md`")
        repo.write(where + "/note.md", "# 備考\n")
        self.assertEqual(repo.run("graph").code, 0)
        before = repo.hashes("sfk/out/attached")
        self.assertEqual(repo.run("check").code, 0)
        self.assertEqual(repo.hashes("sfk/out/attached"), before)
        self.assertIn("attached/甲/note.md.html", json.loads(repo.read("sfk/out/" + LIST))["written"])

    def test_打つ前後で_モジュールの根の下と設定のハッシュが変わらない(self):
        repo = Repo(self)
        repo.write("sfk.toml", 'title = "試し"\n')
        where = module(repo, "甲", attachments="- ノート `note.md` と図 `fig.png`")
        repo.write(where + "/note.md", "# 備考\n\n![図](fig.png)\n")
        repo.write(where + "/fig.png", b"\x89PNG")
        before = repo.hashes()
        self.assertEqual(repo.run("graph").code, 0)
        after = repo.hashes()
        kept = [path for path in before if not path.startswith("sfk/out/")]
        self.assertEqual({path: after[path] for path in kept}, {path: before[path] for path in kept})
        self.assertEqual([path for path in after if path not in before and not path.startswith("sfk/out/")], [])
        # 添付と画像は，出力先に写されない
        self.assertEqual(pages(repo), ["attached/甲/note.md.html"])

    def test_外部の命令を_1_つも見つけられない環境でも_頁が作られる(self):
        repo = Repo(self)
        where = module(repo, "甲", attachments="- ノート `note.md`")
        repo.write(where + "/note.md", "# 備考\n\n| x |\n|---|\n| $y$ |\n")
        empty = repo.path("空の PATH")
        empty.mkdir()
        run = repo.run("graph", "--json", env={"PATH": str(empty)})  # pandoc などを呼べない
        self.assertEqual(run.code, 0, run)
        self.assertIn("attached/甲/note.md.html", run.json["written"])


class 題(unittest.TestCase):
    def titles(self, *texts):
        """`.md` の本文ごとに，頁の `<title>` の中身（HTML のまま）を返す"""
        repo = Repo(self)
        names = ["n{}.md".format(number) for number in range(len(texts))]
        where = module(repo, "甲", attachments="\n".join("- ノート `{}`".format(name) for name in names))
        for name, text in zip(names, texts):
            repo.write("{}/{}".format(where, name), text)
        self.assertEqual(repo.run("graph").code, 0)
        found = []
        for name in names:
            html = repo.read("sfk/out/attached/甲/{}.html".format(name))
            found.append(re.search(r"<title>(.*?)</title>", html, re.S).group(1))
        return found

    def test_題は_最初の見出し_1_から取り_無ければファイル名(self):
        self.assertEqual(
            self.titles(
                "前書き\n\n# 最初の題 \n\n# 次の題\n",
                "## 見出し 2 だけ\n\n本文\n",
                "",
                "```sh\n# コードの中の行\n```\n\n# `run.py` の使い方\n",
                "#見出しでない\n\n# \n",
            ),
            ["最初の題", "n1.md", "n2.md", "`run.py` の使い方", "n4.md"],
        )

    def test_囲まれたコードの判定は_モジュールの正本を読む時と同じ(self):
        self.assertEqual(
            self.titles(
                "````\n```\n# 4 つで開いた囲みの中\n````\n\n# 題\n",  # 開いた数より少ない記号では，閉じない
                "```\n``` sh\n# 後ろに語の在る行では閉じない\n```\n\n# 題\n",
                "- 項目\n\n    ```\n# 字下げした囲みの中\n    ```\n\n# 題\n",  # 字下げした囲みも，囲まれたコード
                "~~~\n```\n# 別の記号では閉じない\n~~~\n\n# 題\n",
            ),
            ["題", "題", "題", "題"],
        )

    def test_題の中の記号は_HTML_として逃がされる(self):
        self.assertEqual(self.titles("# a < b & </title><script>alert(1)</script>\n"),
                         ["a &lt; b &amp; &lt;/title&gt;&lt;script&gt;alert(1)&lt;/script&gt;"])


class 経路(unittest.TestCase):
    def test_名前に日本語や空白や記号が在っても_リンクと_頁から見た経路が正しく引ける(self):
        repo = Repo(self)
        name = "写像 #1 50%&?"
        note = "備考 #2 100%+a&b='c';=.md"
        where = module(repo, name, attachments="- ノート `{}`".format(note))
        text = "# 備考\n\n![図](<図 #3 30%.png>)\n\n![図](fig%201.png)\n"
        repo.write("{}/{}".format(where, note), text)
        repo.write(where + "/図 #3 30%.png", b"\x89PNG")
        repo.write(where + "/fig 1.png", b"\x89PNG")
        run = repo.run("graph", "--json")
        self.assertEqual((run.code, results(run, "error")), (0, []), run)
        # 頁のファイル名では，% だけが %25 になる
        page = "sfk/out/attached/写像 #1 50%25&?/備考 #2 100%25+a&b='c';=.md.html"
        self.assertEqual(pages(repo), [page[len("sfk/out/") :]])
        files = repo.files()
        # 依存図の頁のリンクは，頁を指す
        link = links(repo, name)[note]
        self.assertEqual(target("sfk/out/graph.html", link), page)
        for mark in " #?'":
            self.assertNotIn(mark, link)  # 経路を切る文字は，% の符号になっている
        # 頁から見た，正本と，同梱の物と，画像
        html = repo.read(page)
        (href, shown), = _SOURCE.findall(html)
        self.assertEqual(target(page, href), "{}/{}".format(where, note))
        self.assertEqual(shown, "写像 #1 50%&amp;?/備考 #2 100%+a&amp;b=&#x27;c&#x27;;=.md")
        self.assertEqual(len(loaded(html)), 4)
        for path in loaded(html):
            self.assertIn(target(page, path), files)
        images = data_of(html)["images"]
        self.assertEqual(target(page, images["図 #3 30%.png"]), where + "/図 #3 30%.png")
        self.assertEqual(target(page, images["fig%201.png"]), where + "/fig 1.png")
        if NODE:
            # 頁の側の関数が描いた <img> の経路も，画像を指す
            drawn = render_all([(text, {"images": images})], load_as="page")[0]
            found = [target(page, html_unescape(src)) for src in re.findall(r'<img src="([^"]*)"', drawn)]
            self.assertEqual(found, [where + "/図 #3 30%.png", where + "/fig 1.png"])

    @unittest.skipIf(os.sep == "\\", "名前に \\ を使えない OS")
    def test_名前に逆斜線が在っても_頁が作られ_リンクが引ける(self):
        repo = Repo(self)
        where = module(repo, "甲", attachments="- ノート `a\\b.md`")
        repo.write(where + "/a\\b.md", "# 備考\n")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        page = "sfk/out/attached/甲/a%5Cb.md.html"
        self.assertEqual(pages(repo), ["attached/甲/a%5Cb.md.html"])
        self.assertEqual(target("sfk/out/graph.html", links(repo, "甲")["a\\b.md"]), page)
        (href, _shown), = _SOURCE.findall(repo.read(page))
        self.assertEqual(target(page, href), where + "/a\\b.md")

    def test_同じ名前の_md_が別のモジュールに在っても_頁は重ならない(self):
        repo = Repo(self)
        repo.write("sfk.toml", PREFIXED)
        for name, folder in (("甲", "1-def_甲"), ("乙", "乙")):
            where = module(repo, name, folder=folder, attachments="- ノート `note.md`")
            repo.write(where + "/note.md", "# {} の備考\n".format(name))
        self.assertEqual(repo.run("graph").code, 0)
        self.assertEqual(pages(repo, "out"), ["attached/1-def_甲/note.md.html", "attached/乙/note.md.html"])
        self.assertIn("<title>甲 の備考</title>", repo.read("out/attached/1-def_甲/note.md.html"))
        self.assertIn("<title>乙 の備考</title>", repo.read("out/attached/乙/note.md.html"))
        self.assertEqual(target("out/graph.html", links(repo, "甲", "out")["note.md"]), "out/attached/1-def_甲/note.md.html")
        self.assertEqual(target("out/graph.html", links(repo, "乙", "out")["note.md"]), "out/attached/乙/note.md.html")

    def test_下のフォルダの_md_は_その_md_の在るフォルダから画像を引く(self):
        repo = Repo(self)
        repo.write("sfk.toml", 'out = "docs/図"\n')
        where = module(repo, "甲", attachments="- ノート `下/note.md`")
        repo.write(where + "/下/note.md", "![隣](fig.png)\n\n![上](../top.png)\n\n![外](https://example.com/x.png)\n")
        repo.write(where + "/下/fig.png", b"")
        repo.write(where + "/top.png", b"")
        self.assertEqual(repo.run("graph").code, 0)
        page = "docs/図/attached/甲/下/note.md.html"
        self.assertEqual(pages(repo, "docs/図"), ["attached/甲/下/note.md.html"])
        html = repo.read(page)
        self.assertIn("<title>note.md</title>", html)  # 見出し 1 が無いので，ファイル名
        images = data_of(html)["images"]
        self.assertEqual(sorted(images), ["../top.png", "fig.png"])  # リポジトリの外を指す画像は，表に入れない
        self.assertEqual(target(page, images["fig.png"]), where + "/下/fig.png")
        self.assertEqual(target(page, images["../top.png"]), where + "/top.png")
        (href, shown), = _SOURCE.findall(html)
        self.assertEqual((target(page, href), shown), (where + "/下/note.md", "甲/下/note.md"))
        self.assertEqual(loaded(html)[0], "../../../vendor/katex/katex.min.js")
        self.assertEqual(target("docs/図/graph.html", links(repo, "甲", "docs/図")["下/note.md"]), page)

    def test_別のモジュールのフォルダの_md_を添付した時は_1_枚の頁を両方から引く(self):
        repo = Repo(self)
        where = module(repo, "甲", attachments="- ノート `note.md` `./note.md`")
        repo.write(where + "/note.md", "# 共用の備考\n")
        module(repo, "乙", attachments="- 甲のノート `../甲/note.md`")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(pages(repo), ["attached/甲/note.md.html"])
        page = "attached/%E7%94%B2/note.md.html"
        self.assertEqual(links(repo, "甲"), {"note.md": page, "./note.md": page})
        self.assertEqual(links(repo, "乙"), {"../甲/note.md": page})

    def test_モジュールの根の外の_md_は頁にならず_元のファイルへ向いたまま(self):
        repo = Repo(self)
        module(repo, "甲", attachments="- 根の外のノート `../../docs/外.md`")
        repo.write("docs/外.md", "# 外\n")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(pages(repo), [])
        self.assertEqual(target("sfk/out/graph.html", links(repo, "甲")["../../docs/外.md"]), "docs/外.md")

    def test_頁の経路がフォルダと重なる時も_止まらない(self):
        # 「x.md」の頁（x.md.html）と，フォルダ「x.md.html」の中の .md の頁は，同じ経路を取り合う
        repo = Repo(self)
        where = module(repo, "甲", attachments="- ノート `x.md`\n- フォルダの中 `x.md.html/y.md`")
        repo.write(where + "/x.md", "# x\n")
        repo.write(where + "/x.md.html/y.md", "# y\n")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        # 先に書かれた物が頁になり，後の物は，元のファイルへ向いたまま
        self.assertEqual(pages(repo), ["attached/甲/x.md.html"])
        self.assertEqual(
            links(repo, "甲"),
            {"x.md": "attached/%E7%94%B2/x.md.html", "x.md.html/y.md": "../../modules/%E7%94%B2/x.md.html/y.md"},
        )


class 頁の中身(unittest.TestCase):
    NOTE = (
        "# 備考 $x$\n\n文中の数式 $\\dd{x}$ と，行頭の数式\n\n$$\n\\int f\\dd{x}\n$$\n\n"
        "| 量 | 値 |\n|---|---|\n| $a_1$ | 1 |\n\n![図](fig.png)\n"
    )

    def build(self, text=None, toml=""):
        repo = Repo(self)
        if toml:
            repo.write("sfk.toml", toml)
        where = module(repo, "甲", attachments="- ノート `note.md`")
        repo.write(where + "/note.md", self.NOTE if text is None else text)
        repo.write(where + "/fig.png", b"\x89PNG")
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        return repo, run, repo.read("sfk/out/attached/甲/note.md.html")

    def test_頁が読む物は_全て出力先の中に在り_依存図の頁と同じ順で読む(self):
        repo, run, html = self.build()
        self.assertEqual(
            loaded(html),
            [
                "../../vendor/katex/katex.min.js",
                "../../vendor/markdown-it/markdown-it.umd.min.js",
                "../../page/sfk_markdown.js",
                "../../vendor/katex/katex.min.css",
            ],
        )
        for path in loaded(html):
            self.assertIn(target("attached/甲/note.md.html", path), run.json["written"])
        self.assertNotRegex(html, r'(src|href)="(https?:)?//')  # ネットワークは要らない
        self.assertNotRegex(html, r"__[A-Z_]+__")  # 雛形の目印は，全て置き換わっている

    def test_数式のマクロは_設定の物が入る(self):
        _repo, _run, html = self.build(toml='[macros]\n"\\\\RR" = "\\\\mathbb{R}"\n')
        macros = data_of(html)["macros"]
        self.assertEqual(macros["\\RR"], "\\mathbb{R}")
        self.assertIn("\\dd", macros)  # 既定のマクロに足される

    def test_本文に_script_の閉じや雛形の目印が在っても_書かれた通りに入る(self):
        text = "# __TITLE__ と __KATEX__\n\n</script><script>alert(1)</script> <!-- /*__DATA__*/ __SOURCE__\n"
        _repo, _run, html = self.build(text=text)
        self.assertEqual(data_of(html)["text"], text)
        self.assertIn("<title>__TITLE__ と __KATEX__</title>", html)
        self.assertNotIn("<script>alert(1)</script>", html)

    def test_雛形が_表示の選択と_表の枠と_数式を受けている(self):
        # 見た目そのものは人が見る．ここでは，雛形が，依存図の頁で選んだ表示を同じ鍵で読み，表を横に送れる
        # 枠に入れ，頁の描画の出す数式の要素を KaTeX に渡している事だけを確かめる
        repo, _run, html = self.build()
        graph = repo.read("sfk/out/graph.html")
        key = re.search(r'localStorage\.setItem\("([^"]+)", dark \? "dark" : "light"\)', graph).group(1)
        self.assertIn('localStorage.getItem("{}") === "dark"'.format(key), html)
        self.assertIn(':root[data-theme="dark"]', html)
        self.assertRegex(html, r"\.tbl \{ overflow-x: auto;")
        self.assertIn('w.className = "tbl"', html)
        self.assertRegex(html, r"p\.math-block \{ margin: 0; \}")
        self.assertIn("sfkMarkdown.render(D.text, { images: D.images })", html)
        self.assertIn("katex.render", html)
        self.assertIn("D.macros", html)
        self.assertNotIn("ブロック", html)

    @NEEDS_NODE
    def test_頁の側の関数が_埋め込まれたデータから_表と数式と画像を描ける(self):
        _repo, _run, html = self.build()
        data = data_of(html)
        drawn = render_all([(data["text"], {"images": data["images"]})], load_as="page")[0]
        self.assertIn('<h1>備考 <span class="math inline">x</span></h1>', drawn)
        self.assertIn("<table>", drawn)
        self.assertIn('<td><span class="math inline">a_1</span></td>', drawn)
        self.assertIn('<span class="math inline">\\dd{x}</span>', drawn)
        self.assertRegex(drawn, r'<p class="math-block"><span class="math display">\s*\\int f\\dd\{x\}\s*</span></p>')
        # 頁は sfk/out/attached/甲/ に在るので，根までは 4 つ上
        self.assertIn('<img src="../../../../modules/%E7%94%B2/fig.png" alt="図">', drawn)


class 使い方の文(unittest.TestCase):
    def test_graph_の使い方の文が_添付の頁を言う(self):
        repo = Repo(self)
        run = repo.run("graph", "--help")
        self.assertEqual(run.code, 0, run)
        for word in ("添付の頁", "attached/", ".md"):
            self.assertIn(word, run.stdout, run)
        listed = repo.run("--help")
        self.assertRegex(listed.stdout, r"graph\s+検査して，検査結果と依存図と添付の頁を作る")


class 導入先での添付の頁(unittest.TestCase):
    def test_導入した道具で頁が作れ_uninstall_で頁が消え_添付の_md_は残る(self):
        installed = Repo(self, tool=False)
        self.assertEqual(distribution(self).run("install", installed.root).code, 0)
        where = module(installed, "甲", attachments="- ノート `note.md`")
        installed.write(where + "/note.md", "# 備考\n")
        kept = installed.hashes("modules")
        run = installed.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(pages(installed), ["attached/甲/note.md.html"])
        run = installed.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(installed.hashes(), kept, run)  # 残るのは，モジュール（と，その添付）だけ


if __name__ == "__main__":
    unittest.main()
