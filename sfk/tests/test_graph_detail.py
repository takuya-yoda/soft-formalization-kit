"""依存図の詳細表示の並びと区切り：`graph` が書いた頁で，詳細表示が組まれる順と，添付の前の区切り

守る範囲：4（依存図と添付の頁の見た目と操作．詳細表示の並びと区切り）と，6（文書が，道具と食い違わない事．README の依存図の操作の説明と，書式の説明）

一時のリポジトリで `python3 sfk graph` を打って，書かれた頁の文字と，頁に埋め込まれた JSON だけを見る．
詳細表示は，頁の雛形の中で組まれるので，頁の描画の境目（Node）からは届かない．ここでは，雛形が詳細表示を
組む所の文字の並びを見る．見た目そのもの（余白，線の太さと色）は，ここでは試さない（人が頁を開いて見る）

文書の約束も，ここで見る：README の依存図の操作の説明と，書式の説明の「節の順は自由」が，頁の並びと食い違わない．
README は窓口にだけ在るので，例題が無い所では，README を見るテストは飛ばす
"""
import re
import unittest

from sample import module, results
from test_documents import FORMAT
from test_example import NEEDS_EXAMPLE
from test_graph import embedded, page
from test_procedure_rules import said
from test_readme import readme, sections
from test_record_methods import with_bib

# 詳細表示に出る節．この順に出る
SHOWN = ["前提", "導出", "主張", "文献", "著者検証", "第三者検証", "添付"]

# 区切りの要素．中身を持てない要素（`<hr>`）なので，文字は入らない
SEPARATOR = '<hr class="divide">'


def heading(name):
    """詳細表示の中の，節の見出し"""
    return "<h3>{}</h3>".format(name)


def detail(html):
    """頁の雛形の中の，箱を選んだ時の詳細表示を組む所の文字（題から，末尾の節まで）"""
    body = html.split("function showDetail(", 1)[1].split("function guideHtml(", 1)[0]
    return body.split("detail.innerHTML = `", 1)[1]


def verification(html):
    """詳細表示の中の，検証の節（検証の種類ごとに 1 つ）が入る所の目印

    検証の節は，図に渡すデータの検証の種類（`vkinds`）の順に組まれ，1 つの塊として詳細表示に入る
    """
    found = re.findall(r"const (\w+) = D\.vkinds\.map\(", html)
    if len(found) != 1:
        raise AssertionError("頁に，検証の節を組む所が 1 つだけ在るはず：{} 個".format(len(found)))
    return "${" + found[0] + "}"


def built(case):
    """主張・文献・検証・添付の全てを持つモジュールで `graph` を打ち，頁の HTML と，図に渡すデータを返す"""
    repo = with_bib(case)
    where = module(
        repo,
        "甲",
        derivation="- 段 1",
        author="- 甲野, 手計算",
        third="- 丙山, 数値実験",
        attachments="- 図 `甲.png`",
        references="- `k`",
    )
    repo.write(where + "/甲.png", b"")
    run = repo.run("graph", "--json")
    case.assertEqual(run.code, 0, run)
    return page(repo), embedded(repo)


class 詳細表示の並び(unittest.TestCase):
    def test_主張の下に_文献_著者検証_第三者検証_添付の順に組まれる(self):
        html, data = built(self)
        shown = detail(html)
        marks = [heading(name) for name in ("前提", "導出", "主張", "文献")] + [verification(html), heading("添付")]
        at = [shown.find(mark) for mark in marks]
        self.assertNotIn(-1, at, list(zip(marks, at)))
        self.assertEqual(at, sorted(at), list(zip(marks, at)))
        for mark in marks:
            self.assertEqual(shown.count(mark), 1, mark)
        # 検証の節は，著者検証 → 第三者検証の順に，種類の名前を見出しにして組まれる
        self.assertEqual([kind["name"] for kind in data["vkinds"]], ["著者検証", "第三者検証"])
        self.assertIn("<h3>${esc(k.name)}</h3>", html)


class 添付の前の区切り(unittest.TestCase):
    def test_区切りの要素が_第三者検証と添付の間に_1_つだけ在る(self):
        html, _data = built(self)
        shown = detail(html)
        self.assertEqual(shown.count(SEPARATOR), 1)
        # 検証の節（第三者検証で終わる）と，添付の節の間に在るのは，区切りの要素だけである
        between = shown.split(verification(html), 1)[1].split('<section class="sub">' + heading("添付"), 1)[0]
        self.assertEqual(between.strip(), SEPARATOR)

    def test_区切りに_文字は無い(self):
        html, _data = built(self)
        # 区切りは，中身を持てない要素で，雛形は，その前後に文字を足す決まり（::before と ::after）を持たない
        self.assertRegex(SEPARATOR, r"^<hr\b[^>]*>$")
        style = html.split("</style>", 1)[0]
        rules = re.findall(r"[^{}]*\bhr\.divide\b[^{}]*\{[^}]*\}", style)
        self.assertTrue(rules, "雛形に，区切りの見た目の決まりが無い")
        for rule in rules:
            self.assertNotIn("content", rule)
            self.assertNotIn("::", rule)


def operations():
    """README の「依存図の操作」の説明（見出し 3 の下，次の見出しまで）"""
    body = sections(readme())["例題の依存図を見る"]
    if body.count("### 依存図の操作\n") != 1:
        raise AssertionError("README に，依存図の操作の説明が 1 つだけ在るはず")
    return body.split("### 依存図の操作\n", 1)[1].split("\n### ", 1)[0]


@NEEDS_EXAMPLE
class README_の依存図の操作の説明(unittest.TestCase):
    def test_詳細表示に出る物を_頁と同じ並びで言う(self):
        html, data = built(self)
        shown = detail(html)
        kinds = [kind["name"] for kind in data["vkinds"]]
        marks = {name: verification(html) if name in kinds else heading(name) for name in SHOWN}
        on_page = sorted(SHOWN, key=lambda name: (shown.index(marks[name]), kinds.index(name) if name in kinds else 0))
        line = said(operations(), "箱をクリックすると")
        self.assertEqual([name for name in SHOWN if name not in line], [], line)
        in_readme = sorted(SHOWN, key=line.index)
        self.assertEqual(in_readme, on_page, line)
        self.assertEqual(on_page, SHOWN)

    def test_区切りの線の上下の意味を_1_文で言う(self):
        lines = [line for line in operations().splitlines() if "線の上" in line]
        self.assertEqual(len(lines), 1, lines)
        (sentence,) = [part for part in lines[0].split("．") if "線の上" in part]
        for word in ("検証の対象（前提・導出・主張）", "拠り所（文献）", "検証の記録", "線の下", "添付", "検証の対象の外"):
            self.assertIn(word, sentence)
        at = [sentence.index(word) for word in ("線の上", "検証の記録", "線の下", "検証の対象の外")]
        self.assertEqual(at, sorted(at), sentence)
        # 人の検証は，添付のスクリプトを使い得る．添付を見ないのは，自動検証である
        self.assertNotIn("検証に使わない", readme())


class 節の順(unittest.TestCase):
    def test_書式の説明は_節の順は自由と言い_詳細表示と違う順に書いたモジュールも_そのまま通る(self):
        repo = with_bib(self)
        self.assertIn("節の順は自由", repo.read(FORMAT))
        text = (
            "# 甲\n\n## 添付\n- 図 `甲.png`\n\n## 第三者検証\n- 丙山, 数値実験\n\n## 著者検証\n- 甲野, 手計算\n\n"
            "## 文献\n- `k`\n\n## 主張\n主張の文\n\n## 導出\n- 段 1\n\n## 前提\nなし\n\n## 属性\n- 結果\n"
        )
        repo.write("modules/甲/甲.md", text)
        repo.write("modules/甲/甲.png", b"")
        run = repo.run("graph", "--json")
        self.assertEqual((run.code, results(run, "error"), results(run, "warning")), (0, [], []), run)
        # 正本は，書かれた順のまま
        self.assertEqual(repo.read("modules/甲/甲.md"), text)
        (shown,) = embedded(repo)["modules"]
        self.assertEqual([row["who"] for row in shown["verification"]["author"]], ["甲野"])
        self.assertEqual([row["who"] for row in shown["verification"]["third"]], ["丙山"])
        self.assertEqual([ref["cite"] for ref in shown["refs"]], ["k"])
        self.assertEqual([image["name"] for a in shown["attachments"] for image in a["images"]], ["甲.png"])


if __name__ == "__main__":
    unittest.main()
