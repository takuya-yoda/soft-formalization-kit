"""`check`：検証の行の読みと，確度

一時のリポジトリに小さなモジュールを書いて `python3 sfk check --json` を打ち，各モジュールの
2 つの確度（`confidence`）と，検証の行を読んだ結果（`verification`）と，検査の結果の符号を見る．
検証者の名前は，仮の名（甲野，乙川，丙田）である
"""
import unittest

from sample import found, module, results
from support import Repo

LOW = "未検証"
MIDDLE = "数値実験"
HIGH = "手計算・文献との一致確認"
TOP = "機械検証"
NA = "対象外"
# 日付も検証の印も添えず，ファイルも引いていない行の，任意の欄（任意の欄と印のテストは `test_stamp.py`，
# 行が引くファイルのテストは `test_linked_files.py`）
PLAIN = {"date": None, "stamp": None, "stale": False, "files": []}


def check(repo):
    return repo.run("check", "--json")


def by_name(run):
    return {m["name"]: m for m in run.json["modules"]}


def confidence(run, name="甲"):
    return by_name(run)[name]["confidence"]


def rows(run, kind="author", name="甲"):
    return by_name(run)[name]["verification"][kind]


def clean(case, run):
    """誤りも警告も情報も無い事を確かめる"""
    case.assertEqual(run.code, 0, run)
    case.assertEqual(run.json["results"], [], run)


class 検証の行(unittest.TestCase):
    def test_検証者と方法の行から_方法の段が_そのモジュールの確度になる(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 手計算")
        run = check(repo)
        clean(self, run)
        self.assertEqual(confidence(run), {"author": HIGH, "third": LOW}, run)
        self.assertEqual(
            rows(run),
            [{"who": "甲野", "method": "手計算", "level": HIGH, "not_applicable": False, "counted": True, **PLAIN}],
            run,
        )
        self.assertEqual(rows(run, "third"), [], run)

    def test_区切りは_半角でも全角でもよい(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野,手計算\n- 乙川，数値実験\n-   丙田 ，  数値計算  ")
        run = check(repo)
        clean(self, run)
        self.assertEqual(
            [(r["who"], r["method"], r["level"]) for r in rows(run)],
            [("甲野", "手計算", HIGH), ("乙川", "数値実験", MIDDLE), ("丙田", "数値計算", MIDDLE)],
            run,
        )

    def test_節が_なし_か_最も低い段の名前だけの時は_行が無いと見なす(self):
        repo = Repo(self)
        for name, body in (("a", "なし"), ("b", "- なし"), ("c", LOW), ("d", "- " + LOW), ("e", "")):
            module(repo, name, author=body, third=body)
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        # 見出しだけの節（e）は，読みは同じで，「なし」と書く事を勧める警告だけが出る
        self.assertEqual([(r["code"], r["module"]) for r in run.json["results"]], [("section-empty", "e")] * 2, run)
        for name in "abcde":
            self.assertEqual(confidence(run, name), {"author": LOW, "third": LOW}, name)
            self.assertEqual(by_name(run)[name]["verification"], {"author": [], "third": []}, name)

    def test_最も低い段の名前の行は_他の行が在っても_行に数えない(self):
        repo = Repo(self)
        module(repo, "甲", author="- {}\n- 甲野, 数値実験".format(LOW))
        run = check(repo)
        clean(self, run)
        self.assertEqual([r["who"] for r in rows(run)], ["甲野"], run)
        self.assertEqual(confidence(run)["author"], MIDDLE, run)

    def test_字下げした続きの行は_前の行の方法に足す(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 式 (3) までを\n  手計算")
        run = check(repo)
        clean(self, run)
        self.assertEqual(len(rows(run)), 1, run)
        self.assertEqual(confidence(run)["author"], HIGH, run)

    def test_箇条書きの外の行は_警告して読まない(self):
        repo = Repo(self)
        module(repo, "甲", author="甲野が手計算で確かめた\n\n- 乙川, 数値実験", third="丙田, 手計算")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "warning"), ["verification-outside-list"] * 2, run)
        self.assertEqual(results(run, "error") + results(run, "info"), [], run)
        first, second = found(run, "verification-outside-list")
        self.assertEqual((first["module"], first["file"]), ("甲", "modules/甲/甲.md"), run)
        self.assertIn("著者検証", first["text"])
        self.assertIn("甲野が手計算で確かめた", first["text"])
        self.assertIn("第三者検証", second["text"])
        self.assertEqual([r["who"] for r in rows(run)], ["乙川"], run)
        self.assertEqual(confidence(run), {"author": MIDDLE, "third": LOW}, run)

    def test_方法の無い行は_警告して読まない(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 数値実験\n- 乙川, \n- 丙田，")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "warning"), ["verification-no-method"] * 2, run)
        self.assertIn("乙川", found(run, "verification-no-method")[0]["text"])
        self.assertEqual([r["who"] for r in rows(run)], ["甲野"], run)
        self.assertEqual(confidence(run)["author"], MIDDLE, run)

    def test_検証者と方法の形でない行は_警告して_行の全体を方法として読む(self):
        repo = Repo(self)
        module(repo, "甲", author="- 手計算で確かめた", third="- , 数値実験")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "warning"), ["verification-malformed"] * 2, run)
        self.assertEqual(
            rows(run),
            [{"who": "", "method": "手計算で確かめた", "level": HIGH, "not_applicable": False, "counted": True, **PLAIN}],
            run,
        )
        self.assertEqual([(r["who"], r["method"]) for r in rows(run, "third")], [("", ", 数値実験")], run)
        self.assertEqual(confidence(run), {"author": HIGH, "third": MIDDLE}, run)


class 方法と段(unittest.TestCase):
    def test_方法は_設定の方法の名前を含めば当たる(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 式 (2) を手計算で追った", third="- 乙川, 小さな系での数値実験（3 通り）")
        run = check(repo)
        clean(self, run)
        self.assertEqual(confidence(run), {"author": HIGH, "third": MIDDLE}, run)

    def test_方法が複数に当たれば_高い段を取る(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 数値計算・手計算", third="- 乙川, 手計算, 数値実験")
        run = check(repo)
        clean(self, run)
        self.assertEqual(confidence(run), {"author": HIGH, "third": HIGH}, run)
        # 方法の中のカンマは，方法の一部として読む
        self.assertEqual(rows(run, "third")[0]["method"], "手計算, 数値実験", run)

    def test_どの方法にも当たらなければ_警告して_最も低い段(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 目視", third="- 乙川, 目視\n- 丙田, 数値実験")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "warning"), ["verification-method-unknown"] * 2, run)
        self.assertIn("目視", found(run, "verification-method-unknown")[0]["text"])
        self.assertEqual(
            rows(run),
            [{"who": "甲野", "method": "目視", "level": LOW, "not_applicable": False, "counted": True, **PLAIN}],
            run,
        )
        self.assertEqual(confidence(run), {"author": LOW, "third": MIDDLE}, run)

    def test_確度は_数える行の段のうち_最も高い段(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 数値実験\n- 乙川, 手計算\n- 丙田, 数値計算")
        run = check(repo)
        clean(self, run)
        self.assertEqual([r["level"] for r in rows(run)], [MIDDLE, HIGH, MIDDLE], run)
        self.assertEqual(confidence(run)["author"], HIGH, run)


class 対象外(unittest.TestCase):
    def test_方法の欄が対象外の名前と同じ行は_対象外で_それだけなら確度は対象外(self):
        repo = Repo(self)
        module(repo, "甲", attribute="- 定義", author="- 甲野, 対象外")
        run = check(repo)
        clean(self, run)
        self.assertEqual(
            rows(run),
            [{"who": "甲野", "method": NA, "level": NA, "not_applicable": True, "counted": True, **PLAIN}],
            run,
        )
        self.assertEqual(confidence(run), {"author": NA, "third": LOW}, run)

    def test_他の方法の行が在れば_その段(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 対象外\n- 乙川, 数値実験", third="- 丙田, 対象外\n- 丙田, 対象外")
        run = check(repo)
        clean(self, run)
        self.assertEqual([r["not_applicable"] for r in rows(run)], [True, False], run)
        self.assertEqual(confidence(run), {"author": MIDDLE, "third": NA}, run)

    def test_対象外の行と_どの方法にも当たらない行だけなら_最も低い段(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 対象外\n- 乙川, 目視")
        run = check(repo)
        self.assertEqual(results(run, "warning"), ["verification-method-unknown"], run)
        self.assertEqual(confidence(run)["author"], LOW, run)

    def test_対象外の名前を含むだけの方法は_対象外でない(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 対象外・手計算", third="- 乙川, 対象外とする")
        run = check(repo)
        self.assertEqual(results(run, "warning"), ["verification-method-unknown"], run)
        self.assertEqual([r["not_applicable"] for r in rows(run) + rows(run, "third")], [False, False], run)
        self.assertEqual(confidence(run), {"author": HIGH, "third": LOW}, run)

    def test_節に対象外の名前だけを_行の形でなく書いた時は_警告して最も低い段(self):
        repo = Repo(self)
        module(repo, "甲", author="対象外")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "warning"), ["verification-outside-list"], run)
        # 文が，行の形での書き方を言う
        self.assertIn("- 検証者, 対象外", found(run, "verification-outside-list")[0]["text"])
        self.assertEqual(rows(run), [], run)
        self.assertEqual(confidence(run), {"author": LOW, "third": LOW}, run)

    def test_検証者の無い対象外の行は_形でない行として警告し_対象外と読む(self):
        repo = Repo(self)
        module(repo, "甲", author="- 対象外")
        run = check(repo)
        self.assertEqual(results(run, "warning"), ["verification-malformed"], run)
        self.assertEqual(
            rows(run), [{"who": "", "method": NA, "level": NA, "not_applicable": True, "counted": True, **PLAIN}], run
        )
        self.assertEqual(confidence(run)["author"], NA, run)


class 著者検証と第三者検証(unittest.TestCase):
    def test_確度は_著者検証と第三者検証で別々に導く(self):
        # 引き継ぎ元のテスト「著者検証と第三者検証で確度を別々に持つ」を移した物
        repo = Repo(self)
        module(repo, "a", author="- 甲野, 数値実験\n- 乙川, 文献との一致", third="- 丙田, 数値計算")
        module(repo, "b", author="- 甲野, 量子論の標準的な記法との一致")
        module(repo, "c", author="- 甲野, 数値実験\n- 乙川, ")
        module(repo, "d", author="- 甲野, 手計算", third="- 丙田, 手計算・数値計算")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(confidence(run, "a"), {"author": HIGH, "third": MIDDLE}, run)
        self.assertEqual(confidence(run, "b"), {"author": HIGH, "third": LOW}, run)
        self.assertEqual(confidence(run, "c"), {"author": MIDDLE, "third": LOW}, run)
        # 手計算は最も高い段．1 行に複数の方法が在る時は高い方
        self.assertEqual(confidence(run, "d"), {"author": HIGH, "third": HIGH}, run)
        self.assertEqual([r["who"] for r in rows(run, name="c")], ["甲野"], run)
        # 方法の無い行だけが警告になる
        self.assertEqual([r["module"] for r in run.json["results"]], ["c"], run)
        self.assertEqual(results(run, "warning"), ["verification-no-method"], run)

    def test_検証の節が無い時は_その確度は最も低い段(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 手計算", third=None)
        run = check(repo)
        self.assertEqual(run.code, 1, run)  # 必須の節が無い事は，読み取りの側の誤り
        self.assertEqual(results(run, "error"), ["section-missing"], run)
        self.assertEqual(results(run, "warning"), [], run)
        self.assertEqual(confidence(run), {"author": HIGH, "third": LOW}, run)
        self.assertEqual(rows(run, "third"), [], run)


class 既定の設定(unittest.TestCase):
    """既定の設定で，引き継ぎ元の道具と同じ確度になる．期待する段は，引き継ぎ元の対応の表から手で引いた．
    機械検証だけは，引き継ぎ元と違い，その上に足した最も高い段になる"""

    # （方法，確度）
    TABLE = (
        ("手計算", HIGH),
        ("文献との一致", HIGH),
        ("定義との一致", HIGH),
        ("記法との一致", HIGH),
        ("量子論の標準的な記法との一致", HIGH),
        ("機械検証", TOP),
        ("手計算と機械検証", TOP),
        ("レビュー済", HIGH),
        ("レビュー済み", HIGH),
        ("数値実験", MIDDLE),
        ("数値計算", MIDDLE),
        ("手計算・数値計算", HIGH),
        ("数値実験と文献との一致", HIGH),
        ("対象外", NA),
    )

    def test_方法ごとの確度(self):
        repo = Repo(self)
        for i, (method, _level) in enumerate(self.TABLE):
            module(repo, "m{:02d}".format(i), author="- 甲野, " + method)
        run = check(repo)
        clean(self, run)
        got = [(m["verification"]["author"][0]["method"], m["confidence"]["author"]) for m in run.json["modules"]]
        self.assertEqual(got, list(self.TABLE), run)

    def test_レビュー済は手計算の段で_未レビューには当たらない(self):
        # 引き継ぎ元のテスト「レビュー済」を移した物
        repo = Repo(self)
        module(repo, "a", attribute="- 定義", author="- 甲野, レビュー済", third="- 乙川, レビュー済み")
        module(repo, "b", attribute="- 定義", author="- 甲野, 未レビュー")
        run = check(repo)
        self.assertEqual(confidence(run, "a"), {"author": HIGH, "third": HIGH}, run)
        self.assertEqual(confidence(run, "b"), {"author": LOW, "third": LOW}, run)
        self.assertEqual(results(run, "warning"), ["verification-method-unknown"], run)
        self.assertEqual(found(run, "verification-method-unknown")[0]["module"], "b", run)

    def test_対象外は_段の外の区分(self):
        # 引き継ぎ元のテスト「対象外」を移した物
        repo = Repo(self)
        module(repo, "a", attribute="- 定義", author="- 甲野, 対象外")
        module(repo, "b", attribute="- 定義", author="- 甲野, 対象外\n- 乙川, 手計算", third="- 丙田, 対象外")
        module(repo, "c", attribute="- 定義", author="対象外")
        run = check(repo)
        self.assertEqual(confidence(run, "a"), {"author": NA, "third": LOW}, run)
        self.assertEqual(
            rows(run, name="a"),
            [{"who": "甲野", "method": "対象外", "level": NA, "not_applicable": True, "counted": True, **PLAIN}],
            run,
        )
        # 他の方法の行が在る時は，その行の段
        self.assertEqual(confidence(run, "b"), {"author": HIGH, "third": NA}, run)
        # 「対象外」だけの節は，区分にしない
        self.assertEqual(confidence(run, "c"), {"author": LOW, "third": LOW}, run)
        self.assertEqual([(r["module"], r["code"]) for r in run.json["results"]], [("c", "verification-outside-list")], run)


LEVELS = """
[[level]]
name = "未確認"
color = "#111111"
[[level]]
name = "{}"
color = "#222222"
[[level]]
name = "{}"
color = "#333333"

[[method]]
name = "輪読"
level = "輪読済"
[[method]]
name = "追試"
level = "追試済"

[not_applicable]
name = "範囲外"
color = "#444444"
"""


class 設定(unittest.TestCase):
    def modules(self, repo):
        module(repo, "a", author="未確認", third="- 甲野, 研究室での輪読")
        module(repo, "b", author="- 甲野, 輪読\n- 乙川, 追試", third="- 丙田, 輪読と追試")
        module(repo, "c", author="- 甲野, 範囲外", third="- 甲野, 範囲外\n- 乙川, 輪読")

    def test_設定の段と方法と対象外に従って_確度を導く(self):
        repo = Repo(self)
        repo.write("sfk.toml", LEVELS.format("輪読済", "追試済"))
        self.modules(repo)
        run = check(repo)
        clean(self, run)
        self.assertEqual(confidence(run, "a"), {"author": "未確認", "third": "輪読済"}, run)
        self.assertEqual(confidence(run, "b"), {"author": "追試済", "third": "追試済"}, run)
        self.assertEqual(confidence(run, "c"), {"author": "範囲外", "third": "輪読済"}, run)
        self.assertEqual(
            rows(run, name="c"),
            [{"who": "甲野", "method": "範囲外", "level": "範囲外", "not_applicable": True, "counted": True, **PLAIN}],
            run,
        )

    def test_段の高さは_設定に書いた順で決まる(self):
        repo = Repo(self)
        repo.write("sfk.toml", LEVELS.format("追試済", "輪読済"))  # 段の順を入れ替える
        self.modules(repo)
        run = check(repo)
        clean(self, run)
        self.assertEqual(confidence(run, "b"), {"author": "輪読済", "third": "輪読済"}, run)

    def test_設定を変えると_既定の語は効かなくなる(self):
        repo = Repo(self)
        repo.write("sfk.toml", LEVELS.format("輪読済", "追試済"))
        module(repo, "a", author="未検証", third="- 甲野, 手計算")
        module(repo, "b", author="- 甲野, 対象外", third="未確認")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(
            [(r["module"], r["code"]) for r in run.json["results"]],
            [
                ("a", "verification-outside-list"),  # 「未検証」は，もう最も低い段の名前でない
                ("a", "verification-method-unknown"),
                ("b", "verification-method-unknown"),  # 「対象外」は，もう対象外の名前でない
            ],
            run,
        )
        self.assertEqual(confidence(run, "a"), {"author": "未確認", "third": "未確認"}, run)
        self.assertEqual(confidence(run, "b"), {"author": "未確認", "third": "未確認"}, run)
        unknown = found(run, "verification-method-unknown")[0]["text"]
        self.assertIn("未確認", unknown)  # 最も低い段の名前
        self.assertIn("輪読", unknown)  # 設定に在る方法

    def test_方法だけを置き換えられる(self):
        repo = Repo(self)
        repo.write("sfk.toml", '[[method]]\nname = "検算"\nlevel = "数値実験"\n')
        module(repo, "甲", author="- 甲野, 検算", third="- 乙川, 手計算")
        run = check(repo)
        self.assertEqual(results(run, "warning"), ["verification-method-unknown"], run)
        self.assertEqual(confidence(run), {"author": MIDDLE, "third": LOW}, run)


class 検査結果の文書(unittest.TestCase):
    def test_モジュールの一覧に_2_つの確度の列が出る(self):
        repo = Repo(self)
        module(repo, "a", author="- 甲野, 手計算", third="- 乙川, 数値実験")
        module(repo, "b", attribute="- 定義", author="- 甲野, 対象外")
        self.assertEqual(repo.run("check").code, 0)
        text = repo.read("sfk/out/check.md")
        table = [line for line in text.splitlines() if line.startswith("|")]
        self.assertEqual(
            table[0],
            "| モジュール | 属性 | 確度（著者検証） | 確度（第三者検証） | 前提（モジュール） | 前提（地の文） | 文献 | 使うモジュールの数 |",
            text,
        )
        self.assertEqual(table[1].count("---|"), table[0].count("|") - 1, text)
        self.assertEqual(
            table[2:],
            [
                "| `a` | 結果 | 手計算・文献との一致確認 | 数値実験 | 無い | 無い | 無い | 0 |",
                "| `b` | 定義 | 対象外 | 未検証 | 無い | 無い | 無い | 0 |",
            ],
            text,
        )

    def test_設定の段の名前が_そのまま出る(self):
        repo = Repo(self)
        repo.write("sfk.toml", LEVELS.format("輪読済", "追試|済").replace('level = "追試済"', 'level = "追試|済"'))
        module(repo, "a", author="- 甲野, 追試")
        self.assertEqual(repo.run("check").code, 0)
        text = repo.read("sfk/out/check.md")
        self.assertIn("| `a` | 結果 | 追試\\|済 | 未確認 |", text)


class 使い方の文(unittest.TestCase):
    def test_help_が_JSON_の確度の欄を言う(self):
        repo = Repo(self)
        run = repo.run("check", "--help")
        self.assertEqual(run.code, 0, run)
        for word in ("confidence", "verification", "author", "third", "not_applicable", "counted"):
            self.assertIn(word, run.stdout)


if __name__ == "__main__":
    unittest.main()
