"""頁の描画：`.md` の文字列を HTML にする JavaScript の関数（`sfk/page/sfk_markdown.js`）

この関数は，依存図の頁と添付の頁の中で動く．ここでは Node で起動して，渡した `.md` の
文字列と，返った HTML だけを見る．Node が無い機器では，このファイルのテストは飛ばされる
（道具を使うのに Node は要らない．要るのは，頁の描画を直した時に確かめる人だけである）

KaTeX の組版と，頁の見た目は，ここでは試さない．確かめるのは，数式が「TeX の文字列と，
表示か文中かの別を保った要素」になる所までである
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
TOOL = TESTS.parent
DRIVER = TESTS / "page_render_driver.js"
NODE = shutil.which("node")
NEEDS_NODE = unittest.skipUnless(NODE, "Node が無いので，頁の描画のテストを飛ばす")


def render_all(calls, load_as="node"):
    """`calls`（`(本文, 指定)` の一覧）を 1 度の起動で描き，HTML の一覧を返す"""
    done = subprocess.run(
        [NODE, str(DRIVER)],
        input=json.dumps({"as": load_as, "calls": calls}).encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
    )
    if done.returncode != 0:
        raise AssertionError("頁の描画が止まった\n" + done.stderr.decode("utf-8"))
    return json.loads(done.stdout.decode("utf-8"))


def render(text, **options):
    """`.md` の文字列を描いて，HTML を返す．`options` は関数に渡す指定（inline，images，files）"""
    return render_all([(text, options)])[0]


_MATH = re.compile(r'<span class="math (inline|display)">(.*?)</span>', re.S)


def maths(page):
    """HTML の中の数式の要素を，(「文中」か「表示」, TeX の文字列) の一覧にする．
    TeX の中の空白と改行の並びは，空白 1 つに揃える"""
    kinds = {"inline": "文中", "display": "表示"}
    return [(kinds[kind], " ".join(html.unescape(tex).split())) for kind, tex in _MATH.findall(page)]


def without_maths(page):
    """HTML から数式の要素を除く（数式の外に何が出たかを見る為）"""
    return _MATH.sub("", page)


@NEEDS_NODE
class 本文(unittest.TestCase):
    def test_見出しと段落が_HTML_になる(self):
        page = render("# 題\n\n本文の段落\n")
        self.assertEqual(page, "<h1>題</h1>\n<p>本文の段落</p>\n")

    def test_本文が空の時は_空の文字列を返す(self):
        self.assertEqual(render_all([("", {}), (None, {}), (None, {"inline": True}), ("", None)]), ["", "", "", ""])


@NEEDS_NODE
class 文中の数式(unittest.TestCase):
    def test_ドル_1_つで囲んだ所が_TeX_を保った文中の数式になる(self):
        page = render("関数$f(x_1)$は連続で，値 $g_2$ を取る\n")
        self.assertEqual(maths(page), [("文中", "f(x_1)"), ("文中", "g_2")])
        self.assertEqual(
            page,
            '<p>関数<span class="math inline">f(x_1)</span>は連続で，'
            '値 <span class="math inline">g_2</span> を取る</p>\n',
        )

    def test_数式の中の下線と星印は_強調に取られない(self):
        page = render("$a_1$ と $b_2$ を足すと $c_{12}$ になる．$a^*$ と $b^*$ の積．*強調* はそのまま\n")
        self.assertEqual(
            maths(page),
            [("文中", "a_1"), ("文中", "b_2"), ("文中", "c_{12}"), ("文中", "a^*"), ("文中", "b^*")],
        )
        self.assertEqual(re.findall(r"<em>(.*?)</em>", page), ["強調"])

    def test_数式の中の逆斜線は_Markdown_の記法に取られない(self):
        page = render("集合 $\\{a, b\\}$ と，間隔 $a\\,b$ と，改行 $a \\\\ b$\n")
        self.assertEqual(maths(page), [("文中", "\\{a, b\\}"), ("文中", "a\\,b"), ("文中", "a \\\\ b")])

    def test_数式の中の不等号は_タグにならず_文字のまま保たれる(self):
        page = render("$a<b$ とし $c>d$ とする．$x < y$ も\n")
        self.assertEqual(maths(page), [("文中", "a<b"), ("文中", "c>d"), ("文中", "x < y")])
        self.assertIn('<span class="math inline">a&lt;b</span>', page)

    def test_太字の中の数式も読める(self):
        page = render("**$a_1$ は重要** で，__$b_2$__ も\n")
        self.assertEqual(maths(page), [("文中", "a_1"), ("文中", "b_2")])
        self.assertEqual(len(re.findall(r"<strong>", page)), 2)

    def test_角括弧と丸括弧を含む数式は_リンクに取られない(self):
        page = render("区間 $[a,b](c)$ と [リンク](https://example.com)\n")
        self.assertEqual(maths(page), [("文中", "[a,b](c)")])
        self.assertEqual(re.findall(r'<a href="([^"]*)">', page), ["https://example.com"])

    def test_文中の数式は_改行をまたげる(self):
        page = render("長い式 $a_1 + b_2 +\nc_3$ の続き\n")
        self.assertEqual(maths(page), [("文中", "a_1 + b_2 + c_3")])


@NEEDS_NODE
class 数式にしない書き方(unittest.TestCase):
    def assert_no_math(self, text, *kept):
        page = render(text)
        self.assertEqual(maths(page), [], page)
        for piece in kept:
            self.assertIn(piece, page)

    def test_開くドルの直後が空白の時(self):
        self.assert_no_math("値は $ a$ と書く\n", "$ a$")

    def test_閉じるドルの直前が空白の時(self):
        self.assert_no_math("値は $a $ と書く\n", "$a $")

    def test_全角の空白も_空白として扱う(self):
        self.assert_no_math("値は $\u3000a$ と $b\u3000$ と書く\n")

    def test_閉じるドルの直後が数字の時(self):
        self.assert_no_math("価格は $5 と $10 です\n", "$5 と $10")
        self.assert_no_math("符号 $a$1 も\n", "$a$1")

    def test_逆斜線を付けたドル(self):
        page = render("価格は \\$5 で，数式は $x$\n")
        self.assertEqual(maths(page), [("文中", "x")])
        self.assertIn("価格は $5 で", page)

    def test_文中のコードの中(self):
        page = render("`$x$` はコード．$y$ は数式\n")
        self.assertEqual(maths(page), [("文中", "y")])
        self.assertIn("<code>$x$</code>", page)

    def test_囲んだコードの中(self):
        page = render("```\necho $HOME $$ $a$\n```\n\n$z$\n")
        self.assertEqual(maths(page), [("文中", "z")])
        self.assertIn("echo $HOME $$ $a$", page)

    def test_字下げしたコードの中(self):
        self.assert_no_math("文\n\n    $$\n    a = b\n    $$\n", "<pre><code>$$\na = b\n$$\n</code></pre>")

    def test_逆斜線と丸括弧_角括弧の区切り(self):
        self.assert_no_math("文中 \\\\(a_1\\\\) と\n\n\\\\[\nb_1\n\\\\]\n", "(a_1", "b_1")
        self.assert_no_math("文中 \\(a + b\\) と \\[c + d\\]\n", "(a + b)", "[c + d]")

    def test_ドルで囲まない_begin(self):
        self.assert_no_math("\\begin{align}\na &= b\n\\end{align}\n", "\\begin{align}", "\\end{align}")

    def test_中身の無いドル(self):
        self.assert_no_math("空の $$ は数式でない\n\n$$$$ も\n\n$$\n$$\n")


@NEEDS_NODE
class 表示の数式(unittest.TestCase):
    def test_文の途中のドル_2_つは_同じ段落の中の表示の数式になる(self):
        page = render("$$a_1 = b_1$$ と書く\n")
        self.assertEqual(page, '<p><span class="math display">a_1 = b_1</span> と書く</p>\n')

    def test_行頭のドル_2_つは塊として読まれ_前後の文は別の段落になる(self):
        page = render("次の式が成り立つ\n$$\na = b + c\n$$\nただし $c>0$\n")
        self.assertEqual(maths(page), [("表示", "a = b + c"), ("文中", "c>0")])
        self.assertEqual(
            without_maths(page),
            '<p>次の式が成り立つ</p>\n<p class="math-block"></p>\n<p>ただし </p>\n',
        )

    def test_1_行に収めた行頭のドル_2_つも塊になる(self):
        page = render("$$a = b$$\n")
        self.assertEqual(page, '<p class="math-block"><span class="math display">a = b</span></p>\n')

    def test_塊の中の_TeX_は_書いた通りに保たれる(self):
        page = render("$$\\begin{align}\na_1 &= b_1 \\\\\nc_1 &= d_1\n\\end{align}$$\n")
        self.assertEqual(maths(page), [("表示", "\\begin{align} a_1 &= b_1 \\\\ c_1 &= d_1 \\end{align}")])

    def test_塊の中の行頭の負号と正号は_箇条書きに取られない(self):
        page = render("$$\na_1\n- b_1\n+ c_1\n$$\n")
        self.assertEqual(maths(page), [("表示", "a_1 - b_1 + c_1")])
        self.assertNotIn("<ul>", page)

    def test_塊の中の字下げした続きの行も_そのまま読まれる(self):
        page = render("$$\na_1 = b_1\n  - c_1\n  + d_1\n$$\n")
        self.assertEqual(maths(page), [("表示", "a_1 = b_1 - c_1 + d_1")])
        self.assertNotIn("<ul>", page)

    def test_塊の中の行頭の不等号は_引用に取られない(self):
        page = render("$$\na_1\n> b_1\n$$\n")
        self.assertEqual(maths(page), [("表示", "a_1 > b_1")])
        self.assertNotIn("<blockquote>", page)

    def test_塊の中の番号で始まる行は_番号付きの箇条書きに取られない(self):
        page = render("$$\nx =\n2. 5 y\n$$\n")
        self.assertEqual(maths(page), [("表示", "x = 2. 5 y")])
        self.assertNotIn("<ol>", page)

    def test_段落の途中から始まる塊でも_中の行頭の負号は読まれる(self):
        page = render("次の式\n$$\na_1\n- b_1\n$$\nが成り立つ\n")
        self.assertEqual(maths(page), [("表示", "a_1 - b_1")])
        self.assertNotIn("<ul>", page)
        self.assertIn("<p>次の式</p>", page)
        self.assertIn("<p>が成り立つ</p>", page)

    def test_塊の直後の文は消えない(self):
        page = render("$$\na_1 = b_1\n$$\nここで $a_1$ は定数\n")
        self.assertEqual(maths(page), [("表示", "a_1 = b_1"), ("文中", "a_1")])
        self.assertIn("ここで", page)
        self.assertIn("は定数", page)

    def test_閉じるドルの後ろに文が続く時は_段落の中の表示の数式として読まれる(self):
        page = render("$$\na_1 = b_1\n$$ が成り立つ\n")
        self.assertEqual(maths(page), [("表示", "a_1 = b_1")])
        self.assertEqual(len(re.findall(r"<p[ >]", page)), 1)
        self.assertIn("が成り立つ", page)

    def test_途中に空行の在る表示の数式は_数式にならない(self):
        page = render("$$\na\n\nb\n$$\n")
        self.assertEqual(maths(page), [])


@NEEDS_NODE
class 入れ物の中の数式(unittest.TestCase):
    def test_箇条書きの中の数式(self):
        page = render("- 項目 1\n  $$\n  x_1 = y_1\n  $$\n- 項目 2 は $x_2$\n")
        self.assertEqual(maths(page), [("表示", "x_1 = y_1"), ("文中", "x_2")])
        self.assertEqual(len(re.findall(r"<li>", page)), 2)

    def test_箇条書きの中の塊でも_行頭の負号は箇条書きに取られない(self):
        page = render("- 項目\n  $$\n  a_1\n  - b_1\n  $$\n- 次\n")
        self.assertEqual(maths(page), [("表示", "a_1 - b_1")])
        self.assertEqual(len(re.findall(r"<li>", page)), 2)

    def test_入れ子の箇条書きの中の数式(self):
        page = render("- 親\n  - 子 $x_1$\n    - 孫\n- 親 2\n")
        self.assertEqual(maths(page), [("文中", "x_1")])
        self.assertEqual(len(re.findall(r"<ul>", page)), 3)

    def test_引用の中の数式には_引用の記号が混ざらない(self):
        page = render("> 引用の中 $r_1$\n> $$\n> p_1 = q_1\n> $$\n")
        self.assertEqual(maths(page), [("文中", "r_1"), ("表示", "p_1 = q_1")])
        inside = re.search(r"<blockquote>(.*)</blockquote>", page, re.S).group(1)
        self.assertEqual(len(maths(inside)), 2)

    def test_表の中の数式(self):
        page = render(
            "| 量 | 式 |\n|---|---|\n| 絶対値 | $\\lvert x_1 \\rvert$ |\n| 縦線 | $a \\mid b$ |\n"
        )
        self.assertEqual(maths(page), [("文中", "\\lvert x_1 \\rvert"), ("文中", "a \\mid b")])
        cells = re.findall(r"<td>(.*?)</td>", page, re.S)
        self.assertEqual([without_maths(c) for c in cells], ["絶対値", "", "縦線", ""])


@NEEDS_NODE
class 日本語の改行(unittest.TestCase):
    def test_行の途中の改行は_前後が共に全角の文字の時だけ消える(self):
        page = render("これは一行目で\nこれは二行目．English line\n続きの日本語，\nnext English\nlast line\n")
        self.assertEqual(
            page,
            "<p>これは一行目でこれは二行目．English line\n続きの日本語，\nnext English\nlast line</p>\n",
        )

    def test_全角の約物と括弧の間の改行も消える(self):
        page = render("前の文．\n「次の文」（補足）\nＡ は全角の英字\n")
        self.assertEqual(page, "<p>前の文．「次の文」（補足）Ａ は全角の英字</p>\n")

    def test_数式や強調に接する改行は消えない(self):
        page = render("値は\n$x_1$\nである．**強調**\nの後ろ\n")
        self.assertEqual(
            page,
            '<p>値は\n<span class="math inline">x_1</span>\nである．<strong>強調</strong>\nの後ろ</p>\n',
        )

    def test_箇条書きと引用の中の改行にも効く(self):
        page = render("- 一つ目の\n  続き\n\n> 引用の\n> 続き\n")
        self.assertIn("一つ目の続き", page)
        self.assertIn("引用の続き", page)

    def test_行末に空白を_2_つ置いた改行は_改行の要素のまま残る(self):
        page = render("一行目  \n二行目\n")
        self.assertEqual(page, "<p>一行目<br>\n二行目</p>\n")


@NEEDS_NODE
class 書いた通りに出す物(unittest.TestCase):
    def test_引用符と記号を置き換えない(self):
        page = render("\"quoted\" と 'single' と it's と a -- b と c --- d と e... と (c) (tm)\n")
        self.assertEqual(
            page,
            "<p>&quot;quoted&quot; と 'single' と it's と a -- b と c --- d と e... と (c) (tm)</p>\n",
        )

    def test_URL_を自動でリンクにしない(self):
        page = render("詳しくは https://example.com/a_b を見る\n")
        self.assertEqual(page, "<p>詳しくは https://example.com/a_b を見る</p>\n")

    def test_文の中の生の_HTML_を通す(self):
        page = render('上<br>下 と <span style="color:red">赤</span>\n')
        self.assertEqual(page, '<p>上<br>下 と <span style="color:red">赤</span></p>\n')

    def test_塊の生の_HTML_を通し_間の本文は描く(self):
        page = render("<details>\n<summary>補足</summary>\n\n中の文 $x_1$\n\n</details>\n")
        self.assertIn("<details>\n<summary>補足</summary>\n", page)
        self.assertIn('<p>中の文 <span class="math inline">x_1</span></p>', page)
        self.assertIn("</details>", page)

    def test_画像は_キャプション付きの枠にならない(self):
        page = render("![図の説明](fig.png)\n")
        self.assertEqual(page, '<p><img src="fig.png" alt="図の説明"></p>\n')

    def test_表が描ける(self):
        page = render("| 量 | 値 |\n|:--|--:|\n| 甲 | 1 |\n| 乙 | 2 |\n")
        self.assertEqual(re.findall(r"<th[^>]*>(.*?)</th>", page), ["量", "値"])
        self.assertEqual(re.findall(r"<td[^>]*>(.*?)</td>", page), ["甲", "1", "乙", "2"])
        self.assertEqual(len(re.findall(r"<tr>", page)), 3)
        self.assertIn('<td style="text-align:right">1</td>', page)

    def test_空行を挟まずに始まる箇条書きは_箇条書きとして読む(self):
        page = render("次の 2 つ\n- 一つ目\n- 二つ目\n")
        self.assertEqual(page, "<p>次の 2 つ</p>\n<ul>\n<li>一つ目</li>\n<li>二つ目</li>\n</ul>\n")


@NEEDS_NODE
class 段落で包まない描き方(unittest.TestCase):
    def test_inline_を指定すると_1_行の文として描く(self):
        page = render("**要約** の $x_1$ と `名前`", inline=True)
        self.assertEqual(
            page,
            '<strong>要約</strong> の <span class="math inline">x_1</span> と <code>名前</code>',
        )


@NEEDS_NODE
class 画像の経路の直し(unittest.TestCase):
    def test_表に在る画像の経路は_表のリンク先に直る(self):
        page = render("![図の説明](fig.png)\n", images={"fig.png": "../../modules/a/fig.png"})
        self.assertEqual(page, '<p><img src="../../modules/a/fig.png" alt="図の説明"></p>\n')

    def test_表の鍵は_本文に書かれた経路そのまま_日本語と空白を含んでよい(self):
        images = {"図/結果 1.png": "../../modules/a/%E5%9B%B3/%E7%B5%90%E6%9E%9C%201.png", "図.png": "x/%E5%9B%B3.png"}
        page = render("![甲](<図/結果 1.png>)\n\n![乙](図.png \"題\")\n", images=images)
        self.assertEqual(
            re.findall(r'<img src="([^"]*)"', page),
            ["../../modules/a/%E5%9B%B3/%E7%B5%90%E6%9E%9C%201.png", "x/%E5%9B%B3.png"],
        )
        self.assertIn('title="題"', page)

    def test_表に無い経路は_そのまま残る(self):
        text = "![外](https://example.com/a.png) ![他](other.png)\n"
        page = render(text, images={"fig.png": "x/fig.png"})
        self.assertEqual(re.findall(r'<img src="([^"]*)"', page), ["https://example.com/a.png", "other.png"])
        self.assertEqual(render(text), page)

    def test_生の_HTML_で書いた画像も_表に従って直る(self):
        page = render(
            '<img src="fig.png" width="200">\n\n文の中の <img alt="小" src=\'small.png\'> も\n',
            images={"fig.png": "x/fig.png", "small.png": "x/small.png"},
        )
        self.assertEqual(re.findall(r'<img [^>]*src="([^"]*)"', page), ["x/fig.png", "x/small.png"])
        self.assertIn('width="200"', page)

    def test_コードと数式の中の_img_の文字は直さない(self):
        page = render('`<img src="fig.png">` と $<img src="fig.png">$\n', images={"fig.png": "x/fig.png"})
        self.assertNotIn("x/fig.png", page)

    def test_リンク先は_属性の値として安全な形で書かれる(self):
        page = render("![図](fig.png)\n", images={"fig.png": 'a&b"c.png'})
        self.assertEqual(page, '<p><img src="a&amp;b&quot;c.png" alt="図"></p>\n')


@NEEDS_NODE
class 添付のファイル名のリンク(unittest.TestCase):
    def test_表に在るファイル名は_リンクになる(self):
        page = render("計算の手順 `run.py`", inline=True, files={"run.py": "../../modules/a/run.py"})
        self.assertEqual(
            page,
            '計算の手順 <a href="../../modules/a/run.py" target="_blank" rel="noopener">run.py</a>',
        )

    def test_リンク先が空のファイル名は_ファイルが無いと添えて出す(self):
        page = render("結果 `result.csv`", inline=True, files={"result.csv": None})
        self.assertEqual(page, '結果 <span class="none">result.csv（ファイルが無い）</span>')

    def test_表に無い名前と_表を渡さない時は_コードのまま(self):
        self.assertEqual(
            render("`run.py` と `他の語`", inline=True, files={"run.py": "x/run.py"}),
            '<a href="x/run.py" target="_blank" rel="noopener">run.py</a> と <code>他の語</code>',
        )
        self.assertEqual(render("`run.py`", inline=True), "<code>run.py</code>")

    def test_ファイル名とリンク先は_安全な形で書かれる(self):
        page = render("`a<b>&c.txt`", inline=True, files={"a<b>&c.txt": 'x/a"b.txt'})
        self.assertEqual(
            page,
            '<a href="x/a&quot;b.txt" target="_blank" rel="noopener">a&lt;b&gt;&amp;c.txt</a>',
        )

    def test_囲んだコードの中のファイル名は_リンクにしない(self):
        page = render("```\nrun.py\n```\n", files={"run.py": "x/run.py"})
        self.assertEqual(page, "<pre><code>run.py\n</code></pre>\n")


@NEEDS_NODE
class 使えない書き方の今の振る舞い(unittest.TestCase):
    """書式の説明が「使えない書き方」とする 3 つ．数式として読めない事を，今の振る舞いとして
    記しておく（読めない事は誤りではない）．読めるように直した時は，ここを書き直す"""

    def test_表の中の数式に縦棒を直に書くと_表の区切りに取られる(self):
        page = render("| 量 | 式 |\n|---|---|\n| 絶対値 | $|x_1|$ |\n")
        self.assertEqual(maths(page), [])
        self.assertEqual(re.findall(r"<td>(.*?)</td>", page), ["絶対値", "$"])

    def test_文中の数式が改行をまたぎ_次の行が負号か正号と空白で始まると_箇条書きに取られる(self):
        for sign in ("-", "+"):
            with self.subTest(sign=sign):
                page = render("長い式 $a_1 + b_2\n" + sign + " c_3$ の続き\n")
                self.assertEqual(maths(page), [])
                self.assertEqual(page, "<p>長い式 $a_1 + b_2</p>\n<ul>\n<li>c_3$ の続き</li>\n</ul>\n")

    def test_文の途中で開いた表示の数式の中の行が_負号か正号と空白で始まると_箇条書きに取られる(self):
        for sign in ("-", "+"):
            with self.subTest(sign=sign):
                page = render("次の式 $$\na_1\n" + sign + " b_1\n$$ が成り立つ\n")
                self.assertEqual(maths(page), [])
                self.assertEqual(
                    page, "<p>次の式 $$\na_1</p>\n<ul>\n<li>b_1\n$$ が成り立つ</li>\n</ul>\n"
                )


@NEEDS_NODE
class 頁の中からの呼び出し(unittest.TestCase):
    def test_script_で読んだ時も_同じ関数が同じ_HTML_を返す(self):
        calls = [
            ("次の式\n$$\na_1\n- b_1\n$$\nが成り立つ．値は\n$c_1$ で\nある\n", {}),
            ("**要約** の $x_1$", {"inline": True}),
            ("![図](fig.png) と `run.py`\n", {"images": {"fig.png": "x/fig.png"}, "files": {"run.py": "x/run.py"}}),
        ]
        in_page = render_all(calls, load_as="page")
        self.assertEqual(in_page, render_all(calls, load_as="node"))
        self.assertEqual(in_page[1], '<strong>要約</strong> の <span class="math inline">x_1</span>')


class 同梱の物(unittest.TestCase):
    def test_markdown_it_の_1_ファイルと_ライセンスの文が在る(self):
        folder = TOOL / "vendor" / "markdown-it"
        self.assertEqual(
            sorted(f.name for f in folder.iterdir()),
            ["LICENSE", "LICENSE-dependencies", "README.md", "markdown-it.umd.min.js"],
        )
        self.assertIn("Permission is hereby granted, free of charge", (folder / "LICENSE").read_text("utf-8"))
        # 縮小版に畳み込まれている物のライセンスの文も添えてある
        bundled = (folder / "LICENSE-dependencies").read_text("utf-8")
        for name in ("mdurl", "entities", "uc.micro", "linkify-it", "punycode.js"):
            self.assertIn(name, bundled)
        self.assertIn("15.1.0", (folder / "README.md").read_text("utf-8"))


@NEEDS_NODE
class Node_が無い機器(unittest.TestCase):
    def test_頁の描画のテストは飛ばされ_失敗にならない(self):
        empty = tempfile.mkdtemp(prefix="sfk-test-")
        self.addCleanup(shutil.rmtree, empty, True)
        env = dict(os.environ, PATH=empty, PYTHONDONTWRITEBYTECODE="1")
        done = subprocess.run(
            [sys.executable, "-m", "unittest", "test_page_render.本文", "test_page_render.表示の数式"],
            cwd=str(TESTS),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=120,
        )
        report = done.stderr.decode("utf-8")
        self.assertEqual(done.returncode, 0, report)
        self.assertRegex(report, r"OK \(skipped=\d+\)")


if __name__ == "__main__":
    unittest.main()
