"""検証の資料の全体：`verify` が作る検証の資料に，何が，どの区分で入るかと，指紋が何で変わるか

守る範囲：3（合否の規則．読んでよい物を決める検証の資料の中身と，資料が変わった事を見分ける指紋）

一時のリポジトリで `python3 sfk verify <モジュール> --json` を打って，JSON の指紋と，書かれた検証の資料の
ファイルだけを見る．対象のモジュールの節が入る事は `test_verify.py` が見ている．
ここでは，上流（直接の前提と，その他），文献の項目，画像，書式に無い節と，指紋を見る．画像の中身と指紋は `test_material_images.py` が見る

ここの `.bib` は，テストの為に作った仮の文献である（著者も誌名も実在しない）
"""
import re
import unittest

from sample import module
from support import Repo
from verifying import prepare, record, write_report

# 区分の但し書きの中の，使ってよい範囲を言う句．区分は，この句で見分ける（見出しの文言には依らない）
BASIS = "導出の拠り所に使ってよい"
DEFINITIONS = "語と記号の定義を引く為だけに使ってよい"


def material(case, repo, name):
    """`verify <モジュール> --json` を打って，書かれた検証の資料の文字列を返す"""
    return repo.read(prepare(case, repo, name)["material"])


def fingerprint(case, repo, name):
    """`verify <モジュール> --json` を打って，検証の資料の指紋を返す"""
    return prepare(case, repo, name)["fingerprint"]


def groups(text):
    """検証の資料を，区分（見出し 2）ごとの文字列に分ける．見出しの行を含む"""
    return ["## " + part for part in re.split(r"(?m)^## ", text)[1:]]


def group_saying(case, text, phrase):
    """但し書きに句 `phrase` を持つ区分を返す．丁度 1 つである事を確かめる"""
    found = [group for group in groups(text) if phrase in group]
    case.assertEqual(len(found), 1, text)
    return found[0]


def chain(repo):
    """甲 ← 乙 ← 丙（丙が乙を，乙が甲を前提に引く）．各々の全ての節に，その節でしか現れない目印を持つ"""
    for name, premises in (("甲", "- 甲の前提の目印"), ("乙", "- `甲`\n- 乙の前提の目印"), ("丙", "- `乙`\n- 丙の前提の目印")):
        repo.write("modules/{0}/{0}-note.md".format(name), "{}の添付のファイルの目印\n".format(name))
        module(
            repo,
            name,
            premises=premises,
            derivation="- {}の導出の目印".format(name),
            claim="{}の主張の目印".format(name),
            author="- 甲野, {}の著者検証の目印".format(name),
            third="- 乙川, {}の第三者検証の目印".format(name),
            attachments="- {0}の添付の目印 `{0}-note.md`".format(name),
        )


class 上流の区分(unittest.TestCase):
    def test_直接の前提の主張は_導出の拠り所の区分に_その他の上流の主張は_定義を引く為だけの区分に入る(self):
        repo = Repo(self)
        chain(repo)
        text = material(self, repo, "丙")
        basis, definitions = group_saying(self, text, BASIS), group_saying(self, text, DEFINITIONS)
        self.assertRegex(basis, r"(?m)^### 乙$")
        self.assertIn("乙の主張の目印", basis)
        self.assertRegex(definitions, r"(?m)^### 甲$")
        self.assertIn("甲の主張の目印", definitions)
        # 互いの区分には入らない
        self.assertNotIn("甲の主張の目印", basis)
        self.assertNotIn("乙の主張の目印", definitions)

    def test_上流のモジュールの_主張の他の節は入らない(self):
        repo = Repo(self)
        chain(repo)
        text = material(self, repo, "丙")
        for name in ("甲", "乙"):
            for section in ("前提", "導出", "著者検証", "第三者検証", "添付", "添付のファイル"):
                self.assertNotIn("{}の{}の目印".format(name, section), text)
            self.assertNotIn("{}-note.md".format(name), text)

    def test_直接の参照と_他を経た参照の両方が在るモジュールは_直接の前提の側に_1_度だけ入る(self):
        repo = Repo(self)
        module(repo, "甲", claim="甲の主張の目印")
        module(repo, "乙", premises="- `甲`", claim="乙の主張の目印")
        module(repo, "丙", premises="- `乙`\n- `甲`", derivation="- 段")
        text = material(self, repo, "丙")
        self.assertEqual(text.count("甲の主張の目印"), 1, text)
        self.assertIn("甲の主張の目印", group_saying(self, text, BASIS))
        self.assertNotRegex(group_saying(self, text, DEFINITIONS), r"(?m)^### ")

    def test_何段も離れた上流と_枝分かれした上流が_全て入る(self):
        repo = Repo(self)
        module(repo, "根", claim="根の主張の目印")
        module(repo, "左", premises="- `根`", claim="左の主張の目印")
        module(repo, "右", premises="- `根`", claim="右の主張の目印")
        module(repo, "中", premises="- `左`\n- `右`", claim="中の主張の目印")
        module(repo, "末", premises="- `中`", derivation="- 段")
        module(repo, "外", claim="外の主張の目印")
        text = material(self, repo, "末")
        self.assertIn("中の主張の目印", group_saying(self, text, BASIS))
        definitions = group_saying(self, text, DEFINITIONS)
        for name in ("根", "左", "右"):
            self.assertEqual(text.count("{}の主張の目印".format(name)), 1, text)
            self.assertIn("{}の主張の目印".format(name), definitions)
        # 上流でないモジュールは入らない
        self.assertNotIn("外の主張の目印", text)

    def test_参照が循環していても止まらず_対象のモジュール自身は上流に入らない(self):
        repo = Repo(self)
        module(repo, "甲", premises="- `丙`", derivation="- 段", claim="甲の主張の目印")
        module(repo, "乙", premises="- `甲`", claim="乙の主張の目印")
        module(repo, "丙", premises="- `乙`", claim="丙の主張の目印")
        # 循環は検査の誤りで，循環の中の 1 つ（ここでは丙）に付く．誤りの付いたモジュールの組は外されるので，
        # 循環の中の，誤りの付かないモジュール（甲）を対象にする
        text = material(self, repo, "甲")
        self.assertIn("丙の主張の目印", group_saying(self, text, BASIS))
        definitions = group_saying(self, text, DEFINITIONS)
        self.assertIn("乙の主張の目印", definitions)
        self.assertNotIn("甲の主張の目印", definitions)
        # 対象のモジュールの主張は，対象の節として 1 度だけ出る
        self.assertEqual(text.count("甲の主張の目印"), 1, text)

    def test_上流が無い時は_どちらの区分にも_なし_と書く(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段")
        text = material(self, repo, "甲")
        for phrase in (BASIS, DEFINITIONS):
            self.assertRegex(group_saying(self, text, phrase), r"(?m)^なし$")


# 仮の文献．`Kou:2020ab` は引く物，`Tei:1900aa` は引かない物
BIB = """
@article{Kou:2020ab,
    author = "Kou, Ichiro and Otsu, Hanako",
    title = "{A made-up study of nothing in particular}",
    doi = "10.0000/example.2020.001",
    journal = "J. Imag. Results",
    year = "2020"
}
@book{Tei:1900aa,
    author = {Tei, Saburo},
    title = {An invented book},
    year = 1900,
}
"""


def cited(case, bib=BIB, references="- Kou:2020ab", **parts):
    """`.bib` を設定で指したリポジトリに，文献を引くモジュール「甲」を 1 つ書く"""
    repo = Repo(case)
    repo.write("refs.bib", bib)
    repo.write("sfk.toml", 'bib = "refs.bib"\n')
    module(repo, "甲", references=references, **parts)
    return repo


class 文献の項目(unittest.TestCase):
    def test_文献の節が引く_key_の項目が_bib_に書かれた通りに入る(self):
        text = material(self, cited(self), "甲")
        self.assertRegex(text, r"(?m)^### Kou:2020ab$")
        # 項目の種類（`@article`）から，閉じる括弧までが，書かれた通りに入る
        entry = BIB.strip().split("\n@book")[0]
        self.assertIn(entry, text)

    def test_引いていない_key_の項目は入らない(self):
        text = material(self, cited(self), "甲")
        for mark in ("Tei:1900aa", "An invented book", "@book"):
            self.assertNotIn(mark, text)

    def test_項目は_文献の節に書かれた順に入る(self):
        text = material(self, cited(self, references="- `Tei:1900aa`\n- Kou:2020ab"), "甲")
        self.assertLess(text.index("### Tei:1900aa"), text.index("### Kou:2020ab"))
        self.assertIn("An invented book", text)

    def test_上流のモジュールが引く文献の項目は入らない(self):
        repo = cited(self, references=None, premises="- `乙`", derivation="- 段")
        module(repo, "乙", references="- Kou:2020ab")
        text = material(self, repo, "甲")
        self.assertNotIn("A made-up study", text)

    def test_文献を引かないモジュールでは_区分に_なし_と書く(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段")
        (group,) = [group for group in groups(material(self, repo, "甲")) if ".bib" in group]
        self.assertRegex(group, r"(?m)^なし$")

    def test_bib_に無い_key_を引くモジュールは_組から外され_record_は資料が変わった事を言って止まる(self):
        # `.bib` に無い key は検査の誤りなので，`verify` は，その組を外す（検証の資料は作られない）
        repo = cited(self, references="- Mu:0000zz")
        run = repo.run("verify", "甲", "--json")
        (pair,) = run.json["pairs"]
        self.assertEqual((run.code, pair["excluded"], pair["material"]), (1, "check-errors", None), run)
        # `verify` の後に，無い key を引いた時：`record` は，今の検証の資料を作り直して比べる．
        # 道具の中の誤りにはならず，資料が変わった事を言って止まる
        repo = cited(self)
        pair = prepare(self, repo, "甲")
        write_report(repo, pair)
        module(repo, "甲", references="- Mu:0000zz")
        run = record(repo, "甲", pair["method"])
        self.assertEqual((run.code, run.json["problem"]), (2, "subject-mismatch"), run)

    def test_括弧が閉じていない項目は_次の項目の手前までが入る(self):
        broken = BIB.replace('year = "2020"\n}', 'year = "2020"')
        text = material(self, cited(self, bib=broken), "甲")
        self.assertIn('year = "2020"', text)
        self.assertNotIn("An invented book", text)


# 文献の PDF の見立て．道具は中身を読まないので，任意のバイトでよい
PDF = b"%PDF-1.4 stand-in"


def pdf_lines(case, text):
    """文献の PDF の区分の，箇条書きの行の一覧．区分は，資料の末尾（画像の区分の後ろ）に在る"""
    last = groups(text)[-1]
    case.assertIn("文献の PDF", last.splitlines()[0], text)
    case.assertIn(READABLE, last)
    return [line for line in last.splitlines() if line.startswith("- ")]


class 文献の_PDF(unittest.TestCase):
    def test_引いた文献の_PDF_の名前と経路が_根からの相対で_文献の節に書かれた順に入る(self):
        # `Tei:1900aa` は書誌と PDF の両方，`memo-2024` は PDF だけ，`Kou:2020ab` は書誌だけ．`other` は引いていない
        repo = cited(self, references="- `Tei:1900aa`\n- Kou:2020ab\n- memo-2024")
        for name in ("memo-2024", "Tei:1900aa", "other"):
            repo.write("refs/{}.pdf".format(name), PDF)
        text = material(self, repo, "甲")
        lines = pdf_lines(self, text)
        self.assertEqual(len(lines), 2, lines)
        for name, line in zip(("Tei:1900aa", "memo-2024"), lines):
            self.assertIn("`{}`".format(name), line)
            self.assertIn("`refs/{}.pdf`".format(name), line)
        for mark in ("other", "Kou:2020ab.pdf", str(repo.root)):
            self.assertNotIn(mark, text)

    def test_設定の_refs_を変えると_新しい場所の経路が入る(self):
        repo = cited(self)
        repo.write("sfk.toml", 'bib = "refs.bib"\nrefs = "papers/pdf"\n')
        repo.write("papers/pdf/Kou:2020ab.pdf", PDF)
        repo.write("refs/Kou:2020ab.pdf", PDF)
        (line,) = pdf_lines(self, material(self, repo, "甲"))
        self.assertIn("`papers/pdf/Kou:2020ab.pdf`", line)

    def test_文献の_PDF_が無い時は_区分に_なし_と書く(self):
        text = material(self, cited(self), "甲")
        self.assertEqual(pdf_lines(self, text), [])
        self.assertRegex(groups(text)[-1], r"(?m)^なし$")


# 画像の区分の但し書きの中の句
READABLE = "読んでよい"


def image_lines(case, text):
    """画像の区分の，箇条書きの行の一覧"""
    (group,) = [group for group in groups(text) if "画像" in group.splitlines()[0]]
    case.assertIn(READABLE, group)
    return [line for line in group.splitlines() if line.startswith("- ")]


class 画像(unittest.TestCase):
    def test_本文に画像の記法で貼られた画像の経路が_根からの相対で_読んでよいと書かれて入る(self):
        repo = Repo(self)
        for name in ("a.png", "b.png", "c.png", "d.png"):
            repo.write("modules/甲/" + name, b"\x89PNG")
        module(
            repo,
            "甲",
            summary="要約 ![図](a.png)",
            premises="- 前提 ![図](b.png)",
            derivation="- 導出 ![図](c.png)",
            claim="主張\n\n![図](d.png)",
            attachments="- 図 `a.png` `b.png` `c.png` `d.png`",
        )
        lines = image_lines(self, material(self, repo, "甲"))
        self.assertEqual(len(lines), 4, lines)
        for name, line in zip(("a.png", "b.png", "c.png", "d.png"), lines):
            self.assertIn("`modules/甲/{}`".format(name), line)

    def test_添付の節に書かれたファイルの名前と中身は入らない(self):
        repo = Repo(self)
        repo.write("modules/甲/fig.png", b"\x89PNG")
        repo.write("modules/甲/note.md", "添付のファイルの目印\n")
        repo.write("modules/甲/other.png", b"\x89PNG")
        module(
            repo, "甲", derivation="- 段", claim="主張 ![図](fig.png)", attachments="- 図の目印 `fig.png`\n- ノート `note.md` `other.png`"
        )
        text = material(self, repo, "甲")
        self.assertEqual(len(image_lines(self, text)), 1, text)
        for mark in ("note.md", "other.png", "添付のファイルの目印", "図の目印"):
            self.assertNotIn(mark, text)

    def test_上流の主張に貼られた画像は_その上流のフォルダの経路で入る_主張の他の節の画像は入らない(self):
        repo = Repo(self)
        for path in ("modules/甲/x.png", "modules/甲/hidden.png", "modules/乙/x.png", "modules/丙/x.png"):
            repo.write(path, b"\x89PNG")
        module(repo, "甲", derivation="- ![図](hidden.png)", claim="甲の主張 ![図](x.png)", attachments="- 図 `x.png` `hidden.png`")
        module(repo, "乙", premises="- `甲`", claim="乙の主張 ![図](x.png)", attachments="- 図 `x.png`")
        module(repo, "丙", premises="- `乙`", derivation="- 段", claim="丙の主張 ![図](x.png)", attachments="- 図 `x.png`")
        text = material(self, repo, "丙")
        lines = image_lines(self, text)
        self.assertEqual(len(lines), 3, lines)
        # 対象，直接の前提，その他の上流の順．どのモジュールの文の画像かが分かる
        for name, line in zip(("丙", "乙", "甲"), lines):
            self.assertIn("`modules/{}/x.png`".format(name), line)
            self.assertIn("`{}`".format(name), line)
        self.assertNotIn("hidden.png", text)

    def test_同じ画像を何度貼っても_1_度だけ入る(self):
        repo = Repo(self)
        repo.write("modules/甲/fig.png", b"\x89PNG")
        module(repo, "甲", derivation="- ![図](fig.png)", claim="![図](fig.png)", attachments="- 図 `fig.png`")
        self.assertEqual(len(image_lines(self, material(self, repo, "甲"))), 1)

    def test_符号で書かれた経路は_ファイルの名前に戻して入る(self):
        repo = Repo(self)
        repo.write("modules/甲/my fig.png", b"\x89PNG")
        module(repo, "甲", derivation="- 段", claim="![図](my%20fig.png)", attachments="- 図 `my fig.png`")
        (line,) = image_lines(self, material(self, repo, "甲"))
        self.assertIn("`modules/甲/my fig.png`", line)

    def test_設定でモジュールの根を変えても_経路は_リポジトリの根からの相対である(self):
        repo = Repo(self)
        repo.write("sfk.toml", 'modules = "notes/mods"\n')
        repo.write("notes/mods/甲/fig.png", b"\x89PNG")
        module(repo, "甲", root="notes/mods", derivation="- 段", claim="![図](fig.png)", attachments="- 図 `fig.png`")
        (line,) = image_lines(self, material(self, repo, "甲"))
        self.assertIn("`notes/mods/甲/fig.png`", line)

    def test_リポジトリの外を指す画像と_ファイルの無い画像と_コードの中の記法は_載せない(self):
        repo = Repo(self)
        repo.write("modules/乙/fig.png", b"\x89PNG")
        claim = "![図](https://example.com/a.png) ![図](/tmp/b.png) ![図](../../../c.png) ![図](missing.png) `![図](fig.png)`"
        module(repo, "乙", claim=claim, attachments="- 図 `fig.png`")
        module(repo, "甲", premises="- `乙`", derivation="- 段")
        text = material(self, repo, "甲")
        self.assertEqual(image_lines(self, text), [], text)

    def test_画像が無い時は_区分に_なし_と書く(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段")
        (group,) = [group for group in groups(material(self, repo, "甲")) if "画像" in group.splitlines()[0]]
        self.assertRegex(group, r"(?m)^なし$")


class 経路(unittest.TestCase):
    def test_絶対の経路が出ない(self):
        repo = cited(self, premises="- `乙`", claim="主張 ![図](fig.png)", attachments="- 図 `fig.png`")
        repo.write("modules/甲/fig.png", b"\x89PNG")
        repo.write("modules/乙/fig.png", b"\x89PNG")
        module(repo, "乙", claim="乙の主張 ![図](fig.png)", attachments="- 図 `fig.png`")
        text = material(self, repo, "甲")
        self.assertEqual(len(image_lines(self, text)), 2, text)
        self.assertNotIn(str(repo.root), text)
        # 経路として書かれた物（バッククォートで囲んだ物のうち，`/` を持つ物）は，全て `/` で始まらない
        for path in re.findall(r"`([^`\n]*/[^`\n]*)`", text):
            self.assertFalse(path.startswith("/"), path)


class 書式に無い節(unittest.TestCase):
    def test_対象のモジュールの_書式に無い節が_名前と共に_書かれた順に入る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段", extra="## 記号\n記号の目印\n\n## 備考\n\n備考の目印\n")
        text = material(self, repo, "甲")
        (group,) = [group for group in groups(text) if "記号の目印" in group]
        self.assertIn("書式に無い節", group.splitlines()[0])
        self.assertRegex(group, r"(?m)^### 記号$")
        self.assertRegex(group, r"(?m)^### 備考$")
        self.assertLess(group.index("記号の目印"), group.index("備考の目印"))

    def test_同じ名前の_書式に無い節が_2_つ在る時は_両方入る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段", extra="## 備考\n備考の目印 1\n\n## 備考\n備考の目印 2\n")
        text = material(self, repo, "甲")
        self.assertIn("備考の目印 1", text)
        self.assertIn("備考の目印 2", text)

    def test_書式に無い節の画像も_読んでよい画像に入る(self):
        repo = Repo(self)
        repo.write("modules/甲/fig.png", b"\x89PNG")
        module(repo, "甲", derivation="- 段", attachments="- 図 `fig.png`", extra="## 備考\n![図](fig.png)\n")
        (line,) = image_lines(self, material(self, repo, "甲"))
        self.assertIn("`modules/甲/fig.png`", line)

    def test_上流のモジュールの_書式に無い節は入らない(self):
        repo = Repo(self)
        module(repo, "乙", extra="## 備考\n乙の備考の目印\n")
        module(repo, "甲", premises="- `乙`", derivation="- 段")
        self.assertNotIn("乙の備考の目印", material(self, repo, "甲"))

    def test_書式に無い節が無い時は_区分に_なし_と書く(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段")
        (group,) = [group for group in groups(material(self, repo, "甲")) if "書式に無い節" in group.splitlines()[0]]
        self.assertRegex(group, r"(?m)^なし$")


# `whole` の丙の節
WHOLE = dict(
    summary="要約",
    premises="- `乙`",
    derivation="- 段",
    claim="丙の主張",
    references="- k",
    extra="## 備考\n注\n",
)


def whole(case):
    """全ての区分に物が在るリポジトリ：丙 ← 乙 ← 甲．丙は，文献 `k` を引き，書式に無い節「備考」を持つ"""
    repo = Repo(case)
    repo.write("refs.bib", "@misc{k,\n  title = {T},\n}\n")
    repo.write("sfk.toml", 'bib = "refs.bib"\n')
    module(repo, "甲", claim="甲の主張")
    module(repo, "乙", premises="- `甲`", claim="乙の主張")
    module(repo, "丙", **WHOLE)
    return repo


class 指紋の作り方(unittest.TestCase):
    """指紋は，検証の資料に入れる物を（区分の符号，題，中身）の並びにし，整えて繋いだ文字列から作る

    ここの指紋の値は，道具を通さずに作った物である：その文字列を手で組み立て，
    `printf '…' | shasum -a 256` の先頭の 16 桁を取った．道具の版が変わっても，この値は変わってはならない
    （検証レポートに写された指紋が，道具の更新で一斉に食い違う事になる）
    """

    def test_上流も文献も無いモジュールの指紋は_対象の_6_つの節から決まる(self):
        repo = Repo(self)
        # 属性は「- 結果」，前提は「なし」，導出は「- 段」，主張は「主張の文」，要約と文献は無い．
        # 導出も「なし」のモジュールは，文献も無いと，どの方法の組からも外されて，検証の資料が作られない
        # （その時の指紋は 8708fa1d22dd6c9e．下の文字列の導出を「なし」にした物）
        module(repo, "甲", derivation="- 段")
        # printf 'target\n\n\n属性\n\n\n- 結果\n\n\ntarget\n\n\n要約\n\n\nなし\n\n\ntarget\n\n\n前提\n\n\nなし\n\n\n
        #         target\n\n\n導出\n\n\n- 段\n\n\ntarget\n\n\n主張\n\n\n主張の文\n\n\ntarget\n\n\n文献\n\n\nなし'
        self.assertEqual(fingerprint(self, repo, "甲"), "148dd1127e7bc1bd")

    def test_全ての区分に物が在る時は_対象_書式に無い節_直接の前提_その他の上流_文献の項目の順に繋ぐ(self):
        # 上の対象の 6 つの節（属性「- 結果」，要約「要約」，前提「- `乙`」，導出「- 段」，主張「丙の主張」，文献「- k」）
        # の後ろに，次を，同じく改行 3 つで繋いだ物
        #   extra，備考，注，direct，乙，乙の主張，upstream，甲，甲の主張，bib，k，'@misc{k,\n  title = {T},\n}'
        self.assertEqual(fingerprint(self, whole(self), "丙"), "6e9e3158e83c1ad9")

    def test_同じ中身なら_モジュール名が違っても_同じ指紋になる(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段")
        module(repo, "乙", derivation="- 段")
        self.assertEqual(fingerprint(self, repo, "甲"), fingerprint(self, repo, "乙"))


class 指紋が変わる違い(unittest.TestCase):
    """検証の資料に入る物を変えると，指紋が変わる．対象の節と，直接の前提の主張は，`test_verify.py` が見ている"""

    def changed(self, change):
        repo = whole(self)
        before = fingerprint(self, repo, "丙")
        change(repo)
        return before != fingerprint(self, repo, "丙")

    def test_その他の上流の主張(self):
        self.assertTrue(self.changed(lambda repo: module(repo, "甲", claim="甲の別の主張")))

    def test_引いた_bib_の項目(self):
        self.assertTrue(self.changed(lambda repo: repo.write("refs.bib", "@misc{k,\n  title = {U},\n}\n")))

    def test_引いた_bib_の項目の_種類と_行頭の空白(self):
        for bib in ("@book{k,\n  title = {T},\n}\n", "@misc{k,\n    title = {T},\n}\n"):
            with self.subTest(bib=bib):
                self.assertTrue(self.changed(lambda repo: repo.write("refs.bib", bib)))

    def test_書式に無い節の_中身と名前(self):
        for extra in ("## 備考\n別の注\n", "## 補足\n注\n"):
            with self.subTest(extra=extra):
                self.assertTrue(self.changed(lambda repo: module(repo, "丙", **dict(WHOLE, extra=extra))))

    def test_上流のモジュールが増える(self):
        def change(repo):
            module(repo, "根", claim="根の主張")
            module(repo, "甲", premises="- `根`", claim="甲の主張")

        self.assertTrue(self.changed(change))


class 指紋が変わらない違い(unittest.TestCase):
    """検証の資料に入らない物と，空白や空行だけの違いでは，指紋は変わらない"""

    def changed(self, change):
        repo = whole(self)
        before = fingerprint(self, repo, "丙")
        change(repo)
        return before != fingerprint(self, repo, "丙")

    def test_対象の_検証の節と_添付の節と_添付のファイル(self):
        def change(repo):
            repo.write("modules/丙/note.md", "添付のファイル\n")
            changes = dict(author="- 甲野, 手計算, 2026-12-23", third="- 乙川, 数値実験", attachments="- ノート `note.md`")
            module(repo, "丙", **dict(WHOLE, **changes))

        self.assertFalse(self.changed(change))

    def test_添付のファイルの中身(self):
        repo = whole(self)
        repo.write("modules/丙/note.md", "添付のファイル\n")
        before = fingerprint(self, repo, "丙")
        repo.write("modules/丙/note.md", "書き換えた添付のファイル\n")
        self.assertEqual(fingerprint(self, repo, "丙"), before)

    def test_上流のモジュールの_主張の他の節(self):
        def change(repo):
            module(repo, "甲", premises="- 甲の別の前提", derivation="- 甲の別の導出", claim="甲の主張",
                   author="- 甲野, 手計算", extra="## 備考\n甲の注\n")
            module(repo, "乙", premises="- `甲`\n- 乙の別の前提", derivation="- 乙の別の導出", claim="乙の主張",
                   third="- 乙川, 手計算")

        self.assertFalse(self.changed(change))

    def test_引いていない_bib_の項目と_項目の外の文と_項目の位置(self):
        bib = "% 項目の外の文\n@book{other,\n  title = {O},\n}\n\n\n@misc{k,\n  title = {T},\n}\n@misc{k,\n  title = {2 つ目},\n}\n"
        self.assertFalse(self.changed(lambda repo: repo.write("refs.bib", bib)))

    def test_上流でないモジュール(self):
        self.assertFalse(self.changed(lambda repo: module(repo, "外", premises="- `丙`", claim="外の主張")))

    def test_行末の空白と_続く空行の数と_改行の符号(self):
        def change(repo):
            repo.write("refs.bib", "@misc{k,  \r\n  title = {T},\t\r\n}\r\n")
            module(repo, "甲", claim="甲の主張  \n\n\n")
            repo.write("modules/乙/乙.md", "# 乙\r\n\r\n## 属性\r\n- 結果\r\n\r\n## 前提\r\n- `甲`\r\n\r\n## 導出\r\nなし\r\n\r\n"
                       "## 主張\r\n\r\n\r\n乙の主張\u3000\r\n\r\n## 著者検証\r\n未検証\r\n\r\n## 第三者検証\r\n未検証\r\n")
            module(
                repo, "丙", summary="要約 \n\n", premises="- `乙`  ", derivation="\n- 段\t", claim="丙の主張\n\n\n",
                references="- k ", extra="## 備考  \n\n\n注  \n\n\n",
            )

        self.assertFalse(self.changed(change))

    def test_続く空行の数は_1_行と_2_行以上を区別しない(self):
        def body(gap):
            return dict(WHOLE, derivation="- 段 1{}- 段 2".format(gap))

        repo = whole(self)
        module(repo, "丙", **body("\n\n"))
        one = fingerprint(self, repo, "丙")
        module(repo, "丙", **body("\n\n\n\n"))
        self.assertEqual(fingerprint(self, repo, "丙"), one)
        # 空行が在るか無いかは，区別する
        module(repo, "丙", **body("\n"))
        self.assertNotEqual(fingerprint(self, repo, "丙"), one)

    def test_文献の_PDF_を置く_差し替える_設定の_refs_で場所を変える_消す(self):
        # 丙は文献 `k` を引く．指紋は，`whole` の指紋の値（上の `指紋の作り方`）のままである
        repo = whole(self)
        before = fingerprint(self, repo, "丙")
        self.assertEqual(before, "6e9e3158e83c1ad9")
        repo.write("refs/k.pdf", PDF)
        self.assertIn("`refs/k.pdf`", material(self, repo, "丙"))
        self.assertEqual(fingerprint(self, repo, "丙"), before, "置いた")
        repo.write("refs/k.pdf", PDF + b" replaced")
        self.assertEqual(fingerprint(self, repo, "丙"), before, "差し替えた")
        repo.write("sfk.toml", 'bib = "refs.bib"\nrefs = "papers"\n')
        repo.write("papers/k.pdf", PDF)
        self.assertIn("`papers/k.pdf`", material(self, repo, "丙"))
        self.assertEqual(fingerprint(self, repo, "丙"), before, "場所を変えた")
        for path in ("refs/k.pdf", "papers/k.pdf"):
            repo.path(path).unlink()
        self.assertEqual(fingerprint(self, repo, "丙"), before, "消した")

    def test_モジュールの根の置き場(self):
        first, second = whole(self), Repo(self)
        second.write("refs.bib", first.read("refs.bib"))
        second.write("sfk.toml", 'bib = "refs.bib"\nmodules = "notes"\n')
        for name in ("甲", "乙", "丙"):
            second.write("notes/{0}/{0}.md".format(name), first.read("modules/{0}/{0}.md".format(name)))
        self.assertEqual(fingerprint(self, second, "丙"), fingerprint(self, first, "丙"))


if __name__ == "__main__":
    unittest.main()
