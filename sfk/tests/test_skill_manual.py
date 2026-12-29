"""スキルの本文（`sfk/SKILL.md`）と，マニュアル（`sfk/MANUAL.md`）：スキルの本文がマニュアルを指す所と，両方に書かれた命令

守る範囲：6（文書が，道具と食い違わない事．スキルの本文がマニュアルを指す経路と，2 つの文書の命令），1（保つ接点．文書の経路 `sfk/SKILL.md` `sfk/MANUAL.md`）

スキルの本文は，人工知能がする事を言い，マニュアルは，利用者に答える事を言う．人工知能は，道具についての
質問を受けた時に，スキルの本文から 1 段でマニュアルに辿り，読んで答える．同じ命令（検査，依存図，設定，
検証の記録，自動検証，更新，削除）が，両方の文書に書かれるので，利用者に 2 通りの案内をしない様に，
食い違わない事を確かめる

見るのは，配る文書の文字と，配布元から `install` で導入した一時のリポジトリに置かれた物だけである．
命令が道具に受けられる事は，文書ごとのテスト（`test_documents.py` `test_manual.py`）が確かめる

2 つの文書の命令を比べる支えは，ここに在る：マニュアルの打ち方がスキルの本文の打ち方に当たるかの `covers()`，
スキルの本文の全文 `skill()`．打ち方の一覧は，`test_documents.commands()` で読む

命令を書く時の決まり（このテストが頼る物）

- 道具の打ち方は，`python3 sfk <サブコマンド> <引数…>` の形で，文中のコードか，```sh の塊に書く
- マニュアルは，引数を「…」で略してよい（`python3 sfk verify …`）．略さない時は，スキルの本文と同じ引数を書く
- 更新の一時の置き場は，スキルの本文は `<一時フォルダ>`，マニュアルは `/tmp` と書く．配布元は，スキルの本文は
  `<配布元>`（節の冒頭に URL を 1 つ書く），マニュアルは URL をそのまま書く
"""
import re
import unittest

from test_docs_verify import table
from test_documents import MANUAL, SKILL, commands, fenced
from test_example import HOME
from test_flow import installed
from test_manual import manual, sections, source_url, subsections

# スキルの本文の節（見出し 2）
WHEN = "いつ使うか"
WHAT = "何を打つか"
# 道具についての質問：「いつ使うか」に挙げる語で，「何を打つか」の表の行の名前
QUESTION = "道具についての質問"
# 「何を打つか」の表の列
COLUMNS = ("頼まれた事", "する事")

# 確かめ方を選ぶ時に付ける，方法の符号
METHODS = ("derivation", "numerical", "literature")
# 引数を略した印
ELLIPSIS = "…"
# スキルの本文と，マニュアルが，一時の置き場と配布元を書く言い方
PLACE, TMP, SOURCE = "<一時フォルダ>", "/tmp", "<配布元>"


def skill():
    """スキルの本文の全文（試す道具の中の物）"""
    return (HOME / SKILL).read_bytes().decode("utf-8")


def covers(written, form):
    """マニュアルの打ち方 `written` が，スキルの本文の打ち方 `form` と同じか，その引数を「…」で略した物か"""
    return written == form or written == (form[0], ELLIPSIS)


def first_seen(items):
    """一覧から，繰り返しを除く（最初に出た順）"""
    found = []
    for item in items:
        if item not in found:
            found.append(item)
    return found


def steps(section):
    """スキルの本文の節の，番号を振った手順の行の中の，文中のコードの一覧．書かれた順"""
    lines = [line for line in section.splitlines() if re.match(r"[0-9]+\. ", line)]
    return [code for line in lines for code in re.findall(r"`([^`]+)`", line)]


class スキルの本文からマニュアルへ(unittest.TestCase):
    def setUp(self):
        self.sections = sections(skill())
        self.rows = [dict(zip(COLUMNS, row)) for row in table(self.sections[WHAT], COLUMNS[0])]

    def row(self):
        """「何を打つか」の表の，道具についての質問の行の，する事"""
        (found,) = [row["する事"] for row in self.rows if row["頼まれた事"] == QUESTION]
        return found

    def test_いつ使うかに_道具についての質問が在る(self):
        self.assertIn(QUESTION, self.sections[WHEN])

    def test_質問には_マニュアルを読んで答えると言い_経路で_1_段で指す(self):
        said = self.row()
        # 経路を，その行に直に書く（他の文書を経ずに，スキルの本文から辿れる）．その行が名指す文書は，マニュアルだけ
        self.assertEqual(re.findall(r"`([^`\s]+\.md)`", said), [MANUAL])
        self.assertIn("`{}` を読んで答える".format(MANUAL), said)

    def test_書かれていない事は_推し量らずに_書かれていないと伝えると言う(self):
        said = self.row()
        for word in ("書かれていない事は", "推し量らずに", "書かれていないと伝える"):
            with self.subTest(word=word):
                self.assertIn(word, said)

    def test_指す経路に_マニュアルが_スキルの本文と共に置かれる(self):
        placed = installed(self).files("sfk")
        for path in (SKILL, MANUAL):
            with self.subTest(path=path):
                self.assertIn(path, placed)


class 両方に書かれた命令(unittest.TestCase):
    """スキルの本文が打つと言う形は，マニュアルが利用者に伝える形でもある"""

    def setUp(self):
        self.skill = sections(skill())
        self.manual = sections(manual())
        self.lifecycle = subsections(self.manual["更新と削除"])

    def test_スキルの本文の打ち方は_マニュアルにも_同じ形か_引数を略した形で在る(self):
        written = commands(manual())
        asked = commands(skill())
        # スキルの本文は，頼まれる場面ごとの 8 個のサブコマンドを書く（`test_documents.py`）．その全ての打ち方を比べる
        self.assertEqual(len({form[0] for form in asked}), 8, asked)
        for form in sorted(set(asked)):
            with self.subTest(command=" ".join(form)):
                self.assertTrue(any(covers(found, form) for found in written), [f for f in written if f[0] == form[0]])

    def test_削除は_同じ打ち方を_同じ順に言う(self):
        # 試行，実行，利用者が直したファイルも消す時．同じ打ち方を繰り返し書いた時は，最初の物の順で比べる
        asked = first_seen(form for form in commands(self.skill["削除"]) if form[0] == "uninstall")
        written = first_seen(form for form in commands(self.lifecycle["削除"]) if form[0] == "uninstall")
        self.assertEqual(len(asked), 3, asked)
        self.assertEqual(written, asked)

    def test_更新は_配布元を同じ形で取り_同じ形で_update_を打ち_取った物を消す(self):
        asked = steps(self.skill["更新"])
        self.assertEqual(len(asked), 4, asked)
        made, clone, update, remove = asked
        # スキルの本文は，一時フォルダを作ってから，その中に取る．済んだら，一時フォルダごと消す
        self.assertEqual((made, remove), ("mktemp -d", "rm -rf " + PLACE))
        # マニュアルは，一時の置き場の下に直に取り，済んだら，取った物を消す
        written = [line.strip() for line in fenced(self.lifecycle["更新"], "sh")[0].splitlines() if line.strip()]
        self.assertEqual(len(written), 3, written)
        # 取る行と，`update` の行は，一時の置き場と配布元の言い方を読み替えると，同じ
        fill = lambda line: line.replace(PLACE, TMP).replace(SOURCE, source_url())  # noqa: E731
        self.assertEqual(written[:2], [fill(clone), fill(update)])
        self.assertEqual(written[2], "rm -rf " + written[0].split()[-1])
        self.assertTrue(written[2].startswith("rm -rf {}/".format(TMP)), written)

    def test_更新が止まった時に付ける指定は_同じ(self):
        asked = set(re.findall(r"`(--[a-z-]+ <経路>)`", self.skill["更新"]))
        self.assertEqual(asked, {"--keep <経路>", "--overwrite <経路>"})
        written = set(re.findall(r"`(--[a-z-]+ <経路>)`", self.lifecycle["更新"]))
        self.assertEqual(written, asked)

    def test_自動検証で選べる確かめ方は_同じ_3_つ(self):
        # スキルの本文は，確かめ方ごとに，付ける符号を言う．マニュアルは，確かめ方の表を持つ
        asked = re.findall(r"([^\s：，`]+)は `(?:{})`".format("|".join(METHODS)), self.skill["自動検証"])
        self.assertEqual(len(asked), len(METHODS), asked)
        written = [row[0] for row in table(subsections(self.manual["自動検証"])["頼み方"], "確かめ方")]
        self.assertEqual(written, asked)


class 打ち方を比べる支え(unittest.TestCase):
    """上のテストが頼る比べ方が，食い違いを見逃さない事（打ち方の読み方 `commands` を試す物は，`test_documents.py` に在る）"""

    def test_略した形は_同じサブコマンドのどの引数にも当たり_略さない形は_同じ引数にだけ当たる(self):
        asked = ("verify", "<モジュール名>", "--json")
        self.assertTrue(covers(("verify", ELLIPSIS), asked))
        self.assertTrue(covers(("verify", "<モジュール名>", "--json"), asked))
        for written in (("verify",), ("verify", "<モジュール名>"), ("record", ELLIPSIS), ("verify", "--json", "<モジュール名>")):
            with self.subTest(written=written):
                self.assertFalse(covers(written, asked))


if __name__ == "__main__":
    unittest.main()
