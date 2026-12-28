"""文書の約束（モジュールを書く人が，自動検証で躓く所を先に避ける為の分）：書式の説明（`sfk/FORMAT.md`）と，
窓口の README の節「自動検証」

守る範囲：6（文書が，道具と食い違わない事．書式の説明と README が言う，図の貼り方，量の符号と値の範囲，検証者の名，読めなかった文献の扱い）と，3（合否の規則．読めなかった文献を書いた節で，合否が分かれる事）

書式の説明が言う，図の貼り方，量の符号と値の範囲の書き方，検証者の名の形，検証レポートの節の表の
読めなかった文献の置き場と，README が言う，隠れた仮定に数える物，読めなかった文献の扱いが，道具が実際にする事と
食い違わない事を確かめる．文書が言う通りにモジュールを
書いて `verify` を打ち，書かれた検証の資料を見る．検証レポートを手で書いて `record` を打つ（人工知能は呼ばない）．
見るのは CLI の外側（終了コード，標準出力の JSON，書かれたファイル）と，配る文書の文字だけである

README は，例題と同じく，窓口にだけ在る．例題が無い所では，README のテストは飛ばす
"""
import re
import unittest

from sample import module, results
from support import Repo
from test_docs_verify import APPROVALS, CHECKED, SECTION, sections_of, subsections, table
from test_documents import FORMAT
from test_example import NEEDS_EXAMPLE
from test_material import DEFINITIONS, group_saying, image_lines, material
from test_procedure_rules import examples, quoted, said, unread
from test_readme import readme, sections
from verifying import prepare

# 書式の説明の節
WRITING = "導出と主張"
RECORDS = "自動検証の記録"


class 書式の説明(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(self)
        self.sections = sections_of(self.repo.read(FORMAT))


class 主張が頼る図(書式の説明):
    def test_画像の記法で主張に貼ると言い_貼った図は_上流の物も_検証の資料に入り_添付の節だけの図は入らない(self):
        line = said(self.sections[WRITING], "主張が図に頼る時は")
        self.assertRegex(line, r"画像の記法（[^）]*）で主張に貼る")
        self.assertIn("添付の節に書いただけの図は，自動検証で読まれない", line)
        self.assertIn("上流のモジュールの主張に貼った図は，下流のモジュールの自動検証でも読まれる", line)
        # 文書が言う記法（`![説明](ファイル名)`）の通りに，主張に貼る
        (notation,) = [word for word in quoted(line) if word.startswith("![")]
        self.assertEqual(notation, "![説明](ファイル名)")
        for path in ("modules/上/up.png", "modules/中/mid.png", "modules/下/own.png", "modules/下/only.png"):
            self.repo.write(path, b"\x89PNG")
        module(self.repo, "上", claim="上の主張 " + notation.replace("ファイル名", "up.png"))
        module(self.repo, "中", premises="- `上`", claim="中の主張 " + notation.replace("ファイル名", "mid.png"))
        module(
            self.repo, "下", premises="- `中`", derivation="- 段 1",
            claim="下の主張 " + notation.replace("ファイル名", "own.png"), attachments="- 添付の節だけの図 `only.png`",
        )
        self.assertEqual(results(self.repo.run("check", "--json"), "error"), [])
        text = material(self, self.repo, "下")
        lines = image_lines(self, text)
        # 対象の主張，直接の前提の主張，その他の上流の主張に貼った図が，読んでよい画像に並ぶ
        self.assertEqual(len(lines), 3, lines)
        for path, line in zip(("modules/下/own.png", "modules/中/mid.png", "modules/上/up.png"), lines):
            self.assertIn("`{}`".format(path), line)
        self.assertNotIn("only.png", text)


class 量の符号と値の範囲の書き方(書式の説明):
    def test_隠れた仮定に数えられると言い_定義に添える例の通りに書くと_直接の前提に引かない下流の検証の資料にも入る(self):
        line = said(self.sections[WRITING], "モジュールが導入した量の符号と値の範囲")
        self.assertIn("隠れた仮定に数えられる", line)
        self.assertIn("記号の定義に添えて書く", line)
        self.assertRegex(line, r"定義の一部として，そのモジュールでも，下流のどのモジュールでも使える")
        # 文書が例に挙げる書き方
        example = re.search(r"例：「([^」]+)」", line)
        self.assertTrue(example, line)
        defined = "棒の{}の振り子を考える".format(example.group(1))
        module(self.repo, "上", claim=defined)
        module(self.repo, "中", premises="- `上`", claim="中の主張")
        module(self.repo, "下", premises="- `中`", derivation="- 段 1")
        run = self.repo.run("check", "--json")
        self.assertEqual((run.code, results(run, "error"), results(run, "warning")), (0, [], []), run)
        self.assertIn(defined, group_saying(self, material(self, self.repo, "下"), DEFINITIONS))


class 検証者の名の形(書式の説明):
    def test_モデルの正式な名と言い_例は_手順の文書が挙げる例と同じ(self):
        line = said(self.sections[RECORDS], "検証者は")
        self.assertIn("モデルの正式な名（系列・名前・版）", line)
        self.assertRegex(line, r"会社の名と，操作する道具の名と版[^．]*は，書かれない")
        names = examples(line)
        module(self.repo, "甲", derivation="- 段 1")
        procedure = self.repo.read(prepare(self, self.repo, "甲")["procedure"])
        self.assertEqual(names, examples(said(procedure, "検証者には")))
        self.assertEqual(len(names), 2, line)
        # 人が，人工知能の検証を手で行にする時の書き方も，同じ形を引く
        by_hand = said(self.sections["著者検証と第三者検証"], "人工知能が行った検証は")
        self.assertIn("モデルの正式な名", by_hand)
        self.assertIn("「検証の行」", by_hand)


class 検証レポートの節の表(書式の説明):
    def test_読めなかった文献を_手順の文書の表と同じく_留保にも挙げ_そう書かれた検証レポートは_行になる(self):
        listed = {row[0]: row[1] for row in table(self.sections[RECORDS], "節")}
        self.assertIn("読めなかった他の文献", listed["留保"])
        self.assertIn("読めなかった文献（留保に書かれる時を除く）", listed["確かめられなかった事"])
        # 留保に書かれた検証レポートは，合格して，行になる
        repo, pair, _run = unread(self, "reservations")
        # 手順の文書の表も，同じ 2 つの節に挙げる
        told = {row[0]: row[1] for row in table(repo.read(pair["procedure"]), "節")}
        self.assertIn("読めなかった他の文献", told["留保"])
        self.assertIn("読めなかった文献（留保に書く時を除く）", told["確かめられなかった事"])


@NEEDS_EXAMPLE
class README_の自動検証の節(unittest.TestCase):
    def setUp(self):
        self.body = sections(readme())[SECTION]
        self.parts = subsections(self.body)

    def test_隠れた仮定に数える物に_量の符号と値の範囲を挙げる(self):
        line = said(self.parts[CHECKED], "**隠れた仮定が無い事**")
        counted, excepted = line.split("ただし", 1)
        self.assertRegex(counted, r"量の符号と値の範囲[^．]*も，数える")
        self.assertRegex(excepted, r"記号の定義に添えて書いた値の範囲は，[^．]*そのモジュールの主張に在っても，上流のどのモジュールの主張に在っても使える$")

    def test_読めなかった文献の扱いは_道具の振る舞いと食い違わない(self):
        self.assertNotIn("読めなかった文献は，確かめられなかった事になり，合格にならない", self.body)
        line = said(self.parts[APPROVALS], "文献の頁は")
        reserved = re.search(r"主張の全てを，読めた文献で確かめられた時は，[^．]*読めなかった他の文献[^．]*留保に書かれる", line)
        unverified = re.search(r"読めた文献で確かめられなかった所が在る時は，[^．]*確かめられなかった事になり，合格にならない", line)
        self.assertTrue(reserved and unverified, line)
        # 読めなかった他の文献を留保に書いた検証レポートは，行になる
        unread(self, "reservations")
        # 確かめられなかった事に書いた検証レポートは，行にならない
        unread(self, "unverified")


@NEEDS_EXAMPLE
class README_の更新の節(unittest.TestCase):
    def test_v1_1_0_から更新した時に_モジュールは書き直さなくてよく_自動検証の合否は前と違い得ると言う(self):
        body = sections(readme())["更新と削除"]
        self.assertIn("\nv1.1.0 から更新した時\n", body)
        # 見出しの行から，次の空行で区切られた箇条書きの終わりまで
        part = body.split("\nv1.1.0 から更新した時\n", 1)[1].lstrip("\n").split("\n\n", 1)[0]
        unchanged = said(part, "モジュールは，書き直さなくてよい")
        for word in ("書式は変わっていない", "検査の結果", "検証の行", "検証レポート", "変わらない"):
            self.assertIn(word, unchanged)
        differs = said(part, "自動検証を頼み直すと")
        self.assertIn("合否が，前と違う事が在る", differs)
        for word in ("量の符号と値の範囲", "隠れた仮定", "読めなかった文献", "「何を確かめるか」", "「承認の問い」"):
            self.assertIn(word, differs)
        # 引いている 2 つの節は，README の「自動検証」の節に在る
        parts = subsections(sections(readme())[SECTION])
        self.assertIn(CHECKED, parts)
        self.assertIn(APPROVALS, parts)
        # v1.0 から更新した時の説明は，残っている
        self.assertIn("\nv1.0 から更新した時\n", body)

if __name__ == "__main__":
    unittest.main()
