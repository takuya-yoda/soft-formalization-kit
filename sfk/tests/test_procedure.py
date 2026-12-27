"""検証する人工知能が読む手順の文書（`sfk/` の中の 1 枚）

`verify` を打って，出力が言う手順の文書の経路を見る．その経路を「読んだファイル」に書いた検証レポートで
`record` を打つ．手順の文書が言う事と，道具が実際にする事が，食い違わない事も確かめる．
見るのは CLI の外側（終了コード，標準出力の JSON，置かれたファイル）だけである
"""
import json
import re
import unittest

from sample import module
from support import GUIDES, Repo, distribution
from verifying import pair_of, prepare, record, under_modules, write_report


class 手順の文書の経路(unittest.TestCase):
    def test_verify_の_JSON_の用意した組が_手順の文書の経路を言い_そこにファイルが在る(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        # リポジトリの根からの相対で，道具のフォルダの中の `.md`
        self.assertRegex(pair["procedure"], r"^sfk/[^/]+\.md$")
        self.assertTrue(repo.path(pair["procedure"]).is_file(), pair)

    def test_人向けの出力も_同じ経路を言う(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        run = repo.run("verify", "甲")
        self.assertEqual(run.code, 0, run)
        self.assertIn("手順の文書：" + pair["procedure"], run.stdout)

    def test_外した組は_手順の文書の経路を持たない(self):
        repo = Repo(self)
        module(repo, "甲")  # 導出が「なし」なので，derivation の組は外される
        run = repo.run("verify", "甲", "--method", "derivation", "--json")
        self.assertEqual(run.code, 1, run)
        self.assertIsNone(pair_of(run, "甲")["procedure"], run)

    def test_verify_の_help_が_欄の名前と_手順の文書の経路を言う(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        usage = repo.run("verify", "--help").stdout
        self.assertRegex(usage, r"(?<![A-Za-z_])procedure(?![A-Za-z_])")
        self.assertIn(pair["procedure"], usage)


def defect_codes(run):
    """`record --json` の結果の，欠けの種類の符号の一覧"""
    return [defect["code"] for defect in run.json["defects"]]


class 読んだファイルに書いた手順の文書(unittest.TestCase):
    def test_渡された_3_つの経路を読んだと書いた検証レポートは_合格する(self):
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        pair = prepare(self, repo, "甲")
        read = "\n".join("- " + pair[field] for field in ("procedure", "material", "report"))
        write_report(repo, pair, read=read)
        run = record(repo, "甲")
        self.assertEqual(run.code, 0, run)
        self.assertTrue(run.json["passed"], run)

    def test_スキルの本文と案内ファイルを読んだと書いた検証レポートは_不合格のまま(self):
        # 手順の文書は読んでよい物に数えるが，同じ道具の物でも，スキルの本文と案内ファイルは数えない
        for path in ("sfk/SKILL.md",) + tuple(GUIDES):
            with self.subTest(path=path):
                repo = Repo(self)
                module(repo, "甲", derivation="- 段 1")
                pair = prepare(self, repo, "甲")
                before = under_modules(repo)
                write_report(repo, pair, read="- {}\n- {}\n- {}".format(pair["procedure"], pair["material"], path))
                run = record(repo, "甲")
                self.assertEqual(run.code, 1, run)
                self.assertEqual(defect_codes(run), ["read-outside"], run)
                self.assertEqual(run.json["defects"][0]["items"], [path], run)
                self.assertEqual(under_modules(repo), before)


class 手順の文書は道具の物(unittest.TestCase):
    def test_目録に載り_導入先に置かれ_導入先の_verify_が_その経路を言う(self):
        source = distribution(self)
        target = Repo(self, tool=False)
        self.assertEqual(source.run("install", target.root).code, 0)
        module(target, "甲", derivation="- 段 1")
        pair = prepare(self, target, "甲")
        self.assertIn(pair["procedure"], json.loads(source.read("sfk/manifest.json"))["files"])
        self.assertEqual(target.read(pair["procedure"]), source.read(pair["procedure"]))


def headings(text, depth):
    """文書の，その深さの見出しの一覧（囲まれたコードの外に書いた物）"""
    return re.findall(r"(?m)^{} (.+?)\s*$".format("#" * depth), text)


class 手順の文書が言う事(unittest.TestCase):
    """手順の文書が言う事と，道具が実際にする事が，食い違わない事"""

    def setUp(self):
        self.repo = Repo(self)
        module(self.repo, "甲", derivation="- 段 1")
        self.pair = prepare(self, self.repo, "甲")
        self.body = self.repo.read(self.pair["procedure"])

    def test_雛形の全ての節の名前を言う(self):
        sections = headings(self.repo.read(self.pair["report"]), 2)
        self.assertEqual(len(sections), 8, sections)
        for section in sections:
            with self.subTest(section=section):
                self.assertIn(section, self.body)

    def test_進め方を言う方法は_verify_が受ける符号の全て(self):
        named = headings(self.body, 3)
        self.assertEqual(sorted(named), ["derivation", "literature", "numerical"])
        for code in named:
            with self.subTest(method=code):
                # 当てはまらない組として外される事は在っても，知らない符号として止まらない
                run = self.repo.run("verify", "甲", "--method", code, "--json")
                self.assertIn(run.code, (0, 1), run)
                self.assertEqual([pair["method"] for pair in run.json["pairs"]], [code], run)

    def test_合否の規則を書かない(self):
        # 合否は道具が導く．手順の文書は，「合格」の語を 1 度も使わずに書く（「不合格」も含む）
        self.assertNotIn("合格", self.body)

    def test_書いた通りの検証レポートは_記録できる(self):
        # 手順の文書の「検証レポートの書き方」の通りに書いた物：全ての節が，箇条書きか「なし」の 1 語．
        # 「読んだファイル」は，1 項目に 1 つの経路か URL．検証者は，文書の例の形（例の 1 つ目）
        who = re.search(r"検証者には.*?：`([^`]+)`", self.body)
        self.assertIsNotNone(who, "検証者の書き方の例が無い")
        read = "\n".join("- " + item for item in (
            self.pair["procedure"], self.pair["material"], self.pair["report"], "https://doi.org/10.1000/182"
        ))
        write_report(self.repo, self.pair, who=who.group(1), read=read, reservations="- 公式集の積分に頼った")
        run = record(self.repo, "甲")
        self.assertEqual(run.code, 0, run)
        self.assertTrue(run.json["row"].startswith("- {}, ".format(who.group(1))), run)

    def test_配る文書の決まりに従う(self):
        for word in ("レベル", "/Users/", "/home/", "/private/"):
            self.assertNotIn(word, self.body)


if __name__ == "__main__":
    unittest.main()
