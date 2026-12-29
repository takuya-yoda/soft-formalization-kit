"""文献：`.bib` の読み，文献の節の検査，書誌の 1 行とリンク

守る範囲：2（検査の規則と，確度の導き方．文献の節と `.bib` の読み）と，4（依存図と添付の頁の見た目と操作．依存図に出す書誌の 1 行とリンク）と，1（保つ接点．検査の符号，`--json` の `references` の欄）

一時のリポジトリに，小さなモジュールと `.bib` を書いて `python3 sfk check --json` を打ち，
終了コードと，標準出力の JSON（各モジュールの `references`）だけを見る．検査の結果は符号で見分ける

ここの `.bib` は，テストの為に作った仮の文献である（著者も誌名も実在しない）
"""
import unittest

from sample import found, module, results
from support import Repo

# 仮の文献．欄の値の書き方（`"{…}"`，`{…}`，裸の数）を混ぜてある
BIB = """
@article{Kou:2020ab,
    author = "Kou, Ichiro and Otsu, Hanako and Hei, Jiro",
    title = "{A made-up study of nothing in particular}",
    eprint = "0000.00001",
    archivePrefix = "arXiv",
    doi = "10.0000/example.2020.001",
    journal = "J. Imag. Results",
    volume = "12",
    pages = "345",
    year = "2020"
}
@book{Tei:1900aa,
    author = {de T{\\'e}i, Saburo},
    title = {An invented book},
    year = 1900,
}
"""


def repo_with(case, bib=BIB, **parts):
    """`.bib` を設定で指したリポジトリに，モジュール「甲」を 1 つ書く．`parts` は節の中身"""
    repo = Repo(case)
    if bib is not None:
        repo.write("refs.bib", bib)
        repo.write("sfk.toml", 'bib = "refs.bib"\n')
    module(repo, "甲", **parts)
    return repo


def check(repo):
    return repo.run("check", "--json")


def references(run, name="甲"):
    """`--json` の，そのモジュールの文献の一覧"""
    return {m["name"]: m for m in run.json["modules"]}[name]["references"]


def cited(case, entry, **parts):
    """`.bib` の項目 1 つ（key は `k`）を引いたモジュールを検査して，その文献（辞書）を返す"""
    run = check(repo_with(case, bib=entry, references="- k", **parts))
    case.assertEqual(results(run, "error"), [], run)
    return references(run)[0]


class 文献の節(unittest.TestCase):
    def test_引いた文献の_key_と書誌の_1_行とリンクが出る(self):
        run = check(repo_with(self, references="- Kou:2020ab"))
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["results"], [], run)
        self.assertEqual(
            references(run),
            [
                {
                    "cite": "Kou:2020ab",
                    "html": "Kou, Otsu, Hei, <em>A made-up study of nothing in particular</em>, "
                    "J. Imag. Results <strong>12</strong>, 345 (2020)",
                    "links": [
                        {"name": "DOI", "href": "https://doi.org/10.0000/example.2020.001"},
                        {"name": "arXiv:0000.00001", "href": "https://arxiv.org/abs/0000.00001"},
                    ],
                    "missing": False,
                    "file": None,
                }
            ],
            run,
        )

    def test_key_は_バッククォートで囲んでも_囲まなくてもよい(self):
        run = check(repo_with(self, references="- `Kou:2020ab`\n- Tei:1900aa"))
        self.assertEqual(results(run, "error") + results(run, "warning"), [], run)
        self.assertEqual([r["cite"] for r in references(run)], ["Kou:2020ab", "Tei:1900aa"], run)
        self.assertEqual([r["missing"] for r in references(run)], [False, False], run)

    def test_文献の節が無い時と_なし_の時は_文献は空で_何も知らせない(self):
        repo = repo_with(self)
        module(repo, "乙", references="なし")
        module(repo, "丙", references="- なし")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["results"], [], run)
        self.assertEqual([references(run, name) for name in ("甲", "乙", "丙")], [[], [], []], run)

    def test_文献を引くモジュールが無ければ_bib_の設定も_bib_のファイルも要らない(self):
        run = check(repo_with(self, bib=None, references="なし"))
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["results"], [], run)

    def test_key_が_bib_に無いと誤り(self):
        run = check(repo_with(self, references="- Kou:2020ab\n- Nanashi:2000aa"))
        self.assertEqual(run.code, 1, run)
        self.assertEqual(results(run, "error"), ["reference-unknown"], run)
        error = found(run, "reference-unknown")[0]
        self.assertEqual((error["module"], error["file"]), ("甲", "modules/甲/甲.md"), run)
        self.assertIn("Nanashi:2000aa", error["text"], run)
        # 無い文献も，一覧には残る（依存図が「無い」と出せるように）
        self.assertEqual(
            references(run)[1],
            {"cite": "Nanashi:2000aa", "html": "", "links": [], "missing": True, "file": None},
            run,
        )
        self.assertFalse(references(run)[0]["missing"], run)

    def test_文献を引いているのに_設定に_bib_が無いと誤り(self):
        repo = repo_with(self, bib=None, references="- Kou:2020ab\n- Tei:1900aa")
        module(repo, "乙")  # 文献を引かないモジュールには，知らせない
        run = check(repo)
        self.assertEqual(run.code, 1, run)
        # 誤りは，引いているモジュールごとに 1 件．key ごとの「.bib に無い」は重ねない
        self.assertEqual(results(run, "error"), ["bib-not-configured"], run)
        self.assertEqual(found(run, "bib-not-configured")[0]["module"], "甲", run)
        self.assertEqual([r["missing"] for r in references(run)], [True, True], run)

    def test_箇条書きの外の行は警告で_読まない(self):
        run = check(repo_with(self, references="次を引く\n\n- Kou:2020ab\nTei:1900aa"))
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "warning"), ["reference-outside-list", "reference-outside-list"], run)
        self.assertEqual([r["cite"] for r in references(run)], ["Kou:2020ab"], run)

    def test_key_が_1_つでない行は警告で_読まない(self):
        rows = ["Kou:2020ab, Tei:1900aa", "Kou:2020ab,Tei:1900aa", "`Kou:2020ab`,`Tei:1900aa`", "Kou:2020ab の 3 節", "``"]
        run = check(repo_with(self, references="".join("- {}\n".format(row) for row in rows) + "- Tei:1900aa"))
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "error"), [], run)
        self.assertEqual(results(run, "warning"), ["reference-not-one-key"] * len(rows), run)
        self.assertEqual([r["cite"] for r in references(run)], ["Tei:1900aa"], run)

    def test_文献の重複は警告で_1_つだけ読む(self):
        run = check(repo_with(self, references="- Kou:2020ab\n- `Kou:2020ab`"))
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "warning"), ["reference-duplicate"], run)
        self.assertEqual([r["cite"] for r in references(run)], ["Kou:2020ab"], run)

    def test_リンクにできる欄の無い文献は情報(self):
        run = check(repo_with(self, references="- Kou:2020ab\n- Tei:1900aa"))
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "info"), ["reference-no-link"], run)
        self.assertIn("Tei:1900aa", found(run, "reference-no-link")[0]["text"], run)
        self.assertEqual(results(run, "error") + results(run, "warning"), [], run)
        self.assertEqual(references(run)[1]["html"], "de Téi, <em>An invented book</em> (1900)", run)
        self.assertEqual(references(run)[1]["links"], [], run)

    def test_検査結果の文書の_モジュールの一覧に_文献の列が在る(self):
        repo = repo_with(self, references="- Kou:2020ab\n- Nanashi:2000aa")
        module(repo, "乙")
        run = check(repo)
        text = repo.read("sfk/out/check.md")
        self.assertIn("- `甲`：{text}（`reference-unknown`）".format(**found(run, "reference-unknown")[0]), text)
        rows = [line for line in text.splitlines() if line.startswith("|")]
        columns = [cell.strip() for cell in rows[0].strip("|").split("|")]
        self.assertIn("文献", columns, rows[0])
        cells = {row.split("|")[1].strip(): row.split("|")[columns.index("文献") + 1].strip() for row in rows[2:]}
        self.assertEqual(cells, {"`甲`": "`Kou:2020ab`，`Nanashi:2000aa`", "`乙`": "無い"})


# 見立ての文献の PDF．道具は中身を読まないので，任意のバイトでよい
PDF = b"%PDF-1.4 \x00\xff not a real paper\n"


class 文献の_PDF(unittest.TestCase):
    """「文献」の行の名前は，文献のファイルの key と，設定の `refs` のフォルダの直下の `<名前>.pdf` を，同時に指す"""

    def test_文献の_PDF_だけの文献は_文献のファイルに_key_が無くても_誤りにならない(self):
        repo = repo_with(self, references="- Shiryo:2000aa")
        repo.write("refs/Shiryo:2000aa.pdf", PDF)
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["results"], [], run)
        # 書誌の 1 行の所は，ファイル名になる
        self.assertEqual(
            references(run),
            [
                {
                    "cite": "Shiryo:2000aa",
                    "html": "Shiryo:2000aa.pdf",
                    "links": [],
                    "missing": False,
                    "file": "refs/Shiryo:2000aa.pdf",
                }
            ],
            run,
        )

    def test_文献のファイルにも_文献の_PDF_にも在る文献は_書誌の_1_行と_PDF_の経路を持つ(self):
        repo = repo_with(self, references="- Tei:1900aa")
        repo.write("refs/Tei:1900aa.pdf", PDF)
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        # リンクにできる欄が無い文献でも，文献の PDF が在れば，知らせない
        self.assertEqual(run.json["results"], [], run)
        self.assertEqual(
            references(run),
            [
                {
                    "cite": "Tei:1900aa",
                    "html": "de Téi, <em>An invented book</em> (1900)",
                    "links": [],
                    "missing": False,
                    "file": "refs/Tei:1900aa.pdf",
                }
            ],
            run,
        )

    def test_文献のファイルにも_文献の_PDF_にも無い名前は誤り(self):
        repo = repo_with(self, references="- Nanashi:2000aa")
        repo.write("refs/Betsu:2000aa.pdf", PDF)  # どのモジュールも引かない PDF には，何も言わない
        run = check(repo)
        self.assertEqual(run.code, 1, run)
        self.assertEqual([r["code"] for r in run.json["results"]], ["reference-unknown"], run)
        # 文は，探した 2 つの所（文献のファイルと，文献の PDF のフォルダ）を言う
        text = found(run, "reference-unknown")[0]["text"]
        for word in ("Nanashi:2000aa", "`refs.bib`", "`refs`", ".pdf"):
            self.assertIn(word, text, run)
        self.assertEqual(
            references(run),
            [{"cite": "Nanashi:2000aa", "html": "", "links": [], "missing": True, "file": None}],
            run,
        )

    def test_設定に_bib_が無い時の誤りは_文献の_PDF_が無い名前だけを言う(self):
        repo = repo_with(self, bib=None, references="- Shiryo:2000aa\n- Nanashi:2000aa")
        repo.write("refs/Shiryo:2000aa.pdf", PDF)
        run = check(repo)
        self.assertEqual(run.code, 1, run)
        self.assertEqual([r["code"] for r in run.json["results"]], ["bib-not-configured"], run)
        text = found(run, "bib-not-configured")[0]["text"]
        for word in ("Nanashi:2000aa", "`bib`", "`refs`", ".pdf"):
            self.assertIn(word, text, run)
        self.assertNotIn("Shiryo:2000aa", text, run)
        self.assertEqual([r["missing"] for r in references(run)], [False, True], run)

    def test_設定の_refs_を変えると_新しい場所の_PDF_を引く(self):
        repo = repo_with(self, bib=None, references="- Shiryo:2000aa\n- Moto:2000aa")
        repo.write("sfk.toml", 'refs = "文献/pdf"\n')
        repo.write("文献/pdf/Shiryo:2000aa.pdf", PDF)
        repo.write("refs/Moto:2000aa.pdf", PDF)  # 既定の場所は，もう見ない
        run = check(repo)
        self.assertEqual(run.code, 1, run)
        self.assertEqual(
            [(r["cite"], r["file"]) for r in references(run)],
            [("Shiryo:2000aa", "文献/pdf/Shiryo:2000aa.pdf"), ("Moto:2000aa", None)],
            run,
        )
        self.assertIn("`文献/pdf`", found(run, "bib-not-configured")[0]["text"], run)

    def test_名前に_斜線が在る時は_文献の_PDF_を探さない(self):
        # フォルダの下のフォルダと，フォルダの外の PDF は，名前で指せない
        repo = repo_with(self, bib=None, references="- 下/Shiryo\n- ../Soto")
        repo.write("refs/下/Shiryo.pdf", PDF)
        repo.write("Soto.pdf", PDF)
        run = check(repo)
        self.assertEqual(run.code, 1, run)
        self.assertEqual([r["code"] for r in run.json["results"]], ["bib-not-configured"], run)
        self.assertEqual([(r["missing"], r["file"]) for r in references(run)], [(True, None), (True, None)], run)


class bib_の読み(unittest.TestCase):
    def test_comment_と_string_と_preamble_は飛ばす(self):
        bib = """
% 行の注釈
@comment{
    @article{Kakushi:0000aa, title = {An entry inside a comment}, url = {https://example.org/hidden}}
}
@string{jir = "J. Imag. Results"}
@STRING{long = {A longer, made-up name}}
@preamble{"\\newcommand{\\noop}[1]{}"}
@Comment{Chu:0000aa, title = {Looks like an entry}, url = {https://example.org/comment}}
項目の外の文は読まない
@article{Kou:2020ab, title = {The only entry}, url = {https://example.org/only}}
"""
        run = check(repo_with(self, bib=bib, references="- Kou:2020ab\n- Kakushi:0000aa\n- Chu:0000aa\n- jir\n- long"))
        self.assertEqual(results(run, "error"), ["reference-unknown"] * 4, run)
        self.assertEqual([r["missing"] for r in references(run)], [False, True, True, True, True], run)
        self.assertEqual(references(run)[0]["html"], "<em>The only entry</em>", run)

    def test_欄の値は_波括弧でも_引用符でも_裸の数でも書ける(self):
        entry = """
@ARTICLE{k,
    Author = {Kou, Ichiro},
    TITLE = "A {Braced} word and
             a second line",
    journal = {J. {Imag}. Results},
    volume = 7,
    pages = "10" ,
    year = 2021,
    url = "https://example.org/k",
}
"""
        self.assertEqual(
            cited(self, entry)["html"],
            "Kou, <em>A Braced word and a second line</em>, J. Imag. Results <strong>7</strong>, 10 (2021)",
        )

    def test_引用符の値の中の_波括弧の中の引用符は_値を閉じない(self):
        entry = '@misc{k, title = "A {"}quoted{"} word", year = "2000", url = "https://example.org/k"}'
        self.assertEqual(cited(self, entry)["html"], '<em>A "quoted" word</em> (2000)')

    def test_同じ_key_が_2_つ在る時は_先の物を使う(self):
        bib = "@misc{k, title = {First}, url = {https://example.org/1}}\n@misc{k, title = {Second}}\n"
        self.assertEqual(cited(self, bib)["html"], "<em>First</em>")

    def test_先頭の_BOM_は読み飛ばす(self):
        repo = repo_with(self, bib=None, references="- k")
        repo.write("refs.bib", "\ufeff@misc{k, title = {With a mark}, url = {https://example.org/k}}".encode("utf-8"))
        repo.write("sfk.toml", 'bib = "refs.bib"\n')
        run = check(repo)
        self.assertEqual(run.json["results"], [], run)

    def test_UTF_8_として読めない_bib_は誤りで_読める所は読む(self):
        repo = repo_with(self, bib=None, references="- k")
        repo.write("文献/refs.bib", b"@misc{k, title = {Caf\xe9 notes}, url = {https://example.org/k}}")
        repo.write("sfk.toml", 'bib = "文献/refs.bib"\n')
        run = check(repo)
        self.assertEqual(run.code, 1, run)
        self.assertEqual(results(run, "error"), ["bib-not-utf8"], run)
        error = found(run, "bib-not-utf8")[0]
        self.assertEqual((error["module"], error["file"]), (None, "文献/refs.bib"), run)
        self.assertFalse(references(run)[0]["missing"], run)

    def test_UTF_8_として読めない_bib_でも_文献を引くモジュールが無ければ読まない(self):
        repo = repo_with(self, bib=None)
        repo.write("refs.bib", b"\xff\xfe")
        repo.write("sfk.toml", 'bib = "refs.bib"\n')
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["results"], [], run)

    def test_閉じていない項目が在っても_道具は止まらず_後の項目も読む(self):
        bib = "@misc{Kowareta:0000aa, title = {Never closed,\n\n@misc{k, title = {After the broken one}, url = {https://example.org/k}}\n"
        run = check(repo_with(self, bib=bib, references="- k\n- Kowareta:0000aa"))
        self.assertIn(run.code, (0, 1), run)
        self.assertFalse(references(run)[0]["missing"], run)
        self.assertEqual(references(run)[0]["html"], "<em>After the broken one</em>", run)

    def test_空の_bib_でも止まらない(self):
        run = check(repo_with(self, bib="", references="- k"))
        self.assertEqual(run.code, 1, run)
        self.assertEqual(results(run, "error"), ["reference-unknown"], run)


def entries(case, fields):
    """欄の書き方（`.bib` の項目の中身）の一覧を，項目 `k0` `k1` … にして引き，文献（辞書）の一覧を返す

    リンクの無い事の情報の他に，検査の結果が無い事も確かめる
    """
    bib = "".join("@misc{{k{}, {}}}\n".format(i, body) for i, body in enumerate(fields))
    keys = "\n".join("- k{}".format(i) for i in range(len(fields)))
    run = check(repo_with(case, bib=bib, references=keys))
    case.assertEqual(results(run, "error") + results(run, "warning"), [], run)
    return references(run)


def lines(case, fields):
    """`entries` の，書誌の 1 行だけ"""
    return [reference["html"] for reference in entries(case, fields)]


class 書誌の_1_行(unittest.TestCase):
    def test_著者は姓だけで_3_人までは並べ_4_人以上は_et_al(self):
        self.assertEqual(
            lines(
                self,
                [
                    "author = {Kou, Ichiro}",
                    "author = {Kou, Ichiro and Otsu, Hanako}",
                    "author = {Kou, Ichiro and Otsu, Hanako and Hei, Jiro}",
                    "author = {Kou, Ichiro and Otsu, Hanako and Hei, Jiro and Tei, Saburo}",
                    "author = {Kou, T. and Otsu, H. and Hei, J. and Tei, S. and Bo, G.}",
                ],
            ),
            ["Kou", "Kou, Otsu", "Kou, Otsu, Hei", "Kou et al.", "Kou et al."],
        )

    def test_著者の名前は_姓が先でも後でも_姓を取る(self):
        self.assertEqual(
            lines(
                self,
                [
                    "author = {Ichiro Kou and Hanako Q. Otsu}",
                    "author = {de Kou, Ichiro and Otsu, Jr, Hanako}",
                    "author = {{The Imaginary Collaboration} and Hei, Jiro}",
                    "author = {{Kou and Otsu Research Group}}",
                    "author = {Kou, Ichiro\n   and\n   Otsu, Hanako}",
                    "author = {Kou, Ichiro and others}",
                ],
            ),
            [
                "Kou, Otsu",
                "de Kou, Otsu",
                "The Imaginary Collaboration, Hei",
                "Kou and Otsu Research Group",
                "Kou, Otsu",
                "Kou et al.",
            ],
        )

    def test_著者_題_誌名と巻_頁_年の順に並ぶ(self):
        self.assertEqual(
            lines(
                self,
                [
                    "author = {Kou, Ichiro}, title = {A title}, journal = {J. Imag.}, volume = {3}, pages = {12}, year = {2001}",
                    "title = {A title}, journal = {J. Imag.}, year = {2001}",
                    "author = {Kou, Ichiro}, journal = {J. Imag.}, pages = {12}",
                    "author = {Kou, Ichiro}, year = {2001}",
                    "title = {A title}",
                    "year = 2001",
                    "note = {Nothing to show}",
                ],
            ),
            [
                "Kou, <em>A title</em>, J. Imag. <strong>3</strong>, 12 (2001)",
                "<em>A title</em>, J. Imag. (2001)",
                "Kou, J. Imag., 12",
                "Kou (2001)",
                "<em>A title</em>",
                "(2001)",
                "",
            ],
        )

    def test_誌名が無い時は_収録先_出版社の順に代える(self):
        self.assertEqual(
            lines(
                self,
                [
                    "title = {T}, journal = {J. Imag.}, booktitle = {Proc. of Nothing}, publisher = {Nowhere Press}",
                    "title = {T}, booktitle = {Proc. of Nothing}, publisher = {Nowhere Press}, pages = {1--9}",
                    "title = {T}, publisher = {Nowhere Press}, volume = {2}",
                    "title = {T}, volume = {2}, pages = {5}",  # 誌名などが無ければ，巻と頁は出さない
                ],
            ),
            [
                "<em>T</em>, J. Imag.",
                "<em>T</em>, Proc. of Nothing, 1–9",
                "<em>T</em>, Nowhere Press <strong>2</strong>",
                "<em>T</em>",
            ],
        )


class リンク(unittest.TestCase):
    def links(self, fields):
        return [reference["links"] for reference in entries(self, fields)]

    def test_DOI_と_arXiv_は両方出し_URL_はどちらも無い時だけ出す(self):
        doi = {"name": "DOI", "href": "https://doi.org/10.0000/x.1"}
        arxiv = {"name": "arXiv:0000.00002", "href": "https://arxiv.org/abs/0000.00002"}
        self.assertEqual(
            self.links(
                [
                    "doi = {10.0000/x.1}, eprint = {0000.00002}, archivePrefix = {arXiv}, url = {https://example.org/a}",
                    "doi = {10.0000/x.1}, url = {https://example.org/a}",
                    "eprint = {0000.00002}, url = {https://example.org/a}",
                    "url = {https://example.org/a?b=1&c=2}",
                ],
            ),
            [[doi, arxiv], [doi], [arxiv], [{"name": "URL", "href": "https://example.org/a?b=1&c=2"}]],
        )

    def test_arXiv_の他の_eprint_は_arXiv_のリンクにしない(self):
        self.assertEqual(
            self.links(
                [
                    "eprint = {12345}, archivePrefix = {OtherArchive}, url = {https://example.org/a}",
                    "eprint = {old-cat/0000001}, archiveprefix = {ARXIV}",
                    "eprint = {arXiv:0000.00003}",
                ],
            ),
            [
                [{"name": "URL", "href": "https://example.org/a"}],
                [{"name": "arXiv:old-cat/0000001", "href": "https://arxiv.org/abs/old-cat/0000001"}],
                [{"name": "arXiv:0000.00003", "href": "https://arxiv.org/abs/0000.00003"}],
            ],
        )

    def test_DOI_は_リンクの形で書かれていても読み_記号は符号にする(self):
        self.assertEqual(
            self.links(
                [
                    "doi = {https://doi.org/10.0000/x.1}",
                    "doi = {http://dx.doi.org/10.0000/x.1}",
                    "doi = {doi:10.0000/x.1}",
                    "doi = {10.0000/a\\_b<c>(d)}",
                ],
            ),
            [
                [{"name": "DOI", "href": "https://doi.org/10.0000/x.1"}],
                [{"name": "DOI", "href": "https://doi.org/10.0000/x.1"}],
                [{"name": "DOI", "href": "https://doi.org/10.0000/x.1"}],
                [{"name": "DOI", "href": "https://doi.org/10.0000/a_b%3Cc%3E%28d%29"}],
            ],
        )

    def test_URL_は_http_と_https_だけをリンクにする(self):
        bib = (
            "@misc{k0, title = {T}, url = {javascript:alert(1)}}\n"
            "@misc{k1, title = {T}, url = {www.example.org/a}}\n"
            "@misc{k2, title = {T}, url = {\\url{http://example.org/a\\_b}}}\n"
        )
        run = check(repo_with(self, bib=bib, references="- k0\n- k1\n- k2"))
        self.assertEqual(
            [r["links"] for r in references(run)],
            [[], [], [{"name": "URL", "href": "http://example.org/a_b"}]],
            run,
        )
        # リンクにできなかった文献は，リンクが無い文献として知らせる
        self.assertEqual(results(run, "info"), ["reference-no-link"] * 2, run)


class LaTeX_の命令(unittest.TestCase):
    def titles(self, texts):
        """題に書いた LaTeX の一覧 → 書誌の 1 行の題（`<em>` の中身）の一覧"""
        got = lines(self, ["title = {" + text + "}" for text in texts])
        for line in got:
            self.assertTrue(line.startswith("<em>") and line.endswith("</em>"), line)
        return [line[len("<em>") : -len("</em>")] for line in got]

    def test_アクセントの命令は_アクセントの付いた文字に直る(self):
        self.assertEqual(
            self.titles(
                [
                    "{\\'e} \\'{e} \\'e \\`a \\^o \\\"u \\\"{u} \\~n \\=a \\.z",
                    "\\c{c} \\c c \\v{s} \\H{o} \\u{g} \\k{a} \\r{a} \\d{s} \\b{b}",
                    "Mart\\'{\\i}nez Mart{\\'\\i}nez Mart\\'inez \\\"{\\i}",
                    "\\'E \\\"O \\v{C}",
                ],
            ),
            [
                "é é é à ô ü ü ñ ā ż",
                "ç ç š ő ğ ą å ṣ ḇ",
                "Martínez Martínez Martínez ï",
                "É Ö Č",
            ],
        )

    def test_文字の命令は_その文字に直る(self):
        self.assertEqual(
            self.titles(
                [
                    "{\\o} \\O{} {\\ss} {\\ae} {\\AE} \\oe{} {\\OE} {\\aa} {\\AA} {\\l} \\L",
                    # 英字の命令の直後の空白は，TeX と同じく，命令の終わりの印として読む
                    "S{\\o}ren and stra{\\ss}e and \\o re",
                ]
            ),
            ["ø Ø ß æ Æ œ Œ å Å ł Ł", "Søren and straße and øre"],
        )

    def test_引用符と_ダッシュと_記号の命令は_文字に直る(self):
        self.assertEqual(
            self.titles(
                [
                    "``Quoted'' and `single' and it's",
                    "\\textquotedblleft a\\textquotedblright{} \\textquoteleft b\\textquoteright",
                    "1--2 and a---b and 3\\textendash 4 and c\\textemdash d",
                    "A \\& B, 5\\%, a\\_b, \\#1, \\$2, \\{x\\}",
                    "a~b and a\\,b and a\\ b and a\\ldots",
                ],
            ),
            [
                "“Quoted” and ‘single’ and it’s",
                "“a” ‘b’",
                "1–2 and a—b and 3–4 and c—d",
                "A &amp; B, 5%, a_b, #1, $2, {x}",
                "a\u00a0b and a\u2009b and a b and a…",
            ],
        )

    def test_強調の命令は_要素に直る(self):
        self.assertEqual(
            self.titles(
                [
                    "A \\emph{stressed} and \\textit{slanted} and \\textbf{bold} word",
                    "A {\\em stressed} and {\\it slanted} and {\\bf bold} word",
                    "H\\textsubscript{2}O and x\\textsuperscript{2} and \\texttt{code}",
                ],
            ),
            [
                "A <em>stressed</em> and <em>slanted</em> and <strong>bold</strong> word",
                "A <em>stressed</em> and <em>slanted</em> and <strong>bold</strong> word",
                "H<sub>2</sub>O and x<sup>2</sup> and <code>code</code>",
            ],
        )

    def test_知らない命令は_名前を落として_中身を残す(self):
        self.assertEqual(
            self.titles(["A \\textsc{Small} and \\unknowncommand{kept} word", "Ends with a backslash \\"]),
            ["A Small and kept word", "Ends with a backslash "],
        )

    def test_題の中の数式は_頁の側で組めるように_TeX_のまま要素に残る(self):
        self.assertEqual(
            self.titles(
                [
                    "The $O(n^2)$ bound for $\\mathbb{Z}_2$ and $\\frac{1}{2}$",
                    "When $a<b$ \\& $b>c$",
                    "A price of \\$5 and an unclosed $ sign",
                    "Inline \\(x_{i}'\\) form",
                ],
            ),
            [
                'The <span class="math inline">O(n^2)</span> bound for '
                '<span class="math inline">\\mathbb{Z}_2</span> and <span class="math inline">\\frac{1}{2}</span>',
                'When <span class="math inline">a&lt;b</span> &amp; <span class="math inline">b&gt;c</span>',
                "A price of $5 and an unclosed $ sign",
                "Inline <span class=\"math inline\">x_{i}'</span> form",
            ],
        )

    def test_bib_の中の_HTML_の記号は_逃がす(self):
        got = entries(
            self,
            [
                "author = {<b>Kou</b>, Ichiro and O'Tsu & Sons, H.}, title = {<script>alert(1)</script> & <img src=x onerror=y>}, "
                "journal = {J. <i>Imag</i>.}, volume = {<3>}, pages = {1<2}, year = {<2001>}, url = {https://example.org/k}",
            ],
        )
        self.assertEqual(
            got[0]["html"],
            "&lt;b&gt;Kou&lt;/b&gt;, O’Tsu &amp; Sons, <em>&lt;script&gt;alert(1)&lt;/script&gt; &amp; "
            "&lt;img src=x onerror=y&gt;</em>, J. &lt;i&gt;Imag&lt;/i&gt;. <strong>&lt;3&gt;</strong>, 1&lt;2 (&lt;2001&gt;)",
        )

    def test_著者と誌名の_LaTeX_の命令も_文字に直る(self):
        self.assertEqual(
            lines(
                self,
                [
                    "author = {K{\\\"o}u, Ichiro and \\O tsu, Hanako and Hanako {\\v{S}}ei}, "
                    "journal = {Ann. Imag. \\& Unreal}, pages = {10--20}",
                ],
            ),
            ["Köu, Øtsu, Šei, Ann. Imag. &amp; Unreal, 10–20"],
        )


if __name__ == "__main__":
    unittest.main()
