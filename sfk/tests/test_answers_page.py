"""依存図の頁の文言：検証の行の日付と，用語（「段」），上の帯の見出し

一時のリポジトリで `python3 sfk graph` を打って，書かれた頁と，配る文書と，`--help` の文だけを見る．
頁の見た目そのものは，ここでは試さない（人が頁を開いて見る）．雛形が，データの欄を受けている事だけを確かめる
"""
import re
import unittest

from sample import module
from support import Repo
from test_graph import by_id, embedded, page

SUBCOMMANDS = ("check", "graph", "stamp", "verify", "record", "config", "install", "update", "uninstall")


class 検証の行の日付(unittest.TestCase):
    def test_日付は頁に渡り_雛形は_日付が在る行にだけ添える(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 数値実験, 2026-12-18\n- 乙川, 手計算")
        self.assertEqual(repo.run("graph").code, 0)
        rows = by_id(embedded(repo))["甲"]["verification"]["author"]
        self.assertEqual([row["date"] for row in rows], ["2026-12-18", None])
        html = page(repo)
        # 見た目そのものは人が見る．ここでは，雛形が，データの欄（date）を受けている事だけを確かめる
        self.assertIn("v.date", html)
        self.assertRegex(html, r"ul\.ver \.date \{[^}]*\}")

    def test_検証の印は_頁の行に出さない(self):
        repo = Repo(self)
        module(repo, "甲")
        self.assertEqual(repo.run("graph").code, 0)
        script = page(repo).split("</style>")[-1]
        self.assertNotIn("v.stamp", script)


class 上の帯(unittest.TestCase):
    def test_属性と確度の見出しが_各々の組のボタンの入れ物と並ぶ(self):
        repo = Repo(self)
        module(repo, "甲")
        self.assertEqual(repo.run("graph").code, 0)
        html = page(repo)
        # 見た目そのものは人が見る．ここでは，見出しと，その組のボタンを並べる入れ物が，1 つの組に在る事だけを確かめる
        for label in ("属性", "確度"):
            self.assertIn('<span class="lbl">{}</span><div class="its"></div></div>'.format(label), html)

    def test_既定の段の機械検証は_頁に青で渡る(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 機械検証")
        self.assertEqual(repo.run("graph").code, 0)
        data = embedded(repo)
        (top,) = [level for level in data["levels"] if level["name"] == "機械検証"]
        self.assertEqual((top["color"], top["dark"]), ("#1a73e8", "#4b93f5"))
        # 最も高い段で，方法「機械検証」は，この段に当たる
        self.assertEqual(top["level"], max(level["level"] for level in data["levels"]))
        self.assertEqual(by_id(data)["甲"]["levels"]["author"], top["level"])


class 配置の記憶(unittest.TestCase):
    def test_頁は_配置を当てはめる関数を読み_ボタンの_2_つの文言を持つ(self):
        repo = Repo(self)
        module(repo, "甲")
        self.assertEqual(repo.run("graph").code, 0)
        html = page(repo)
        # 動きそのものは人が見る．ここでは，雛形が，関数と，切り替わるボタンの文言を持つ事だけを確かめる
        self.assertIn('<script src="page/sfk_layout.js"></script>', html)
        self.assertIn("sfkLayout.merge(", html)
        for label in ("初期配置に戻す", "前の配置に戻す"):
            self.assertIn('"{}"'.format(label), html)
        # 道具は，配置を出力先に書かない（覚えるのはブラウザ）
        self.assertEqual([name for name in repo.files("sfk/out") if "layout" in name], ["sfk/out/page/sfk_layout.js"])


class 用語(unittest.TestCase):
    def test_配る物の文言に_レベル_が残っていない(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 数値実験")
        self.assertEqual(repo.run("graph").code, 0)
        texts = {"graph.html": page(repo), "check.md": repo.read("sfk/out/check.md")}
        for name in ("FORMAT.md", "SKILL.md", "TEMPLATE.md"):
            texts[name] = repo.read("sfk/" + name)
        texts["--help"] = repo.run("--help").stdout
        for name in SUBCOMMANDS:
            texts[name + " --help"] = repo.run(name, "--help").stdout
        texts["config"] = repo.run("config").stdout
        for name, text in texts.items():
            self.assertTrue(text, name)
            # 同梱の物（KaTeX など）は頁に埋め込まれないので，ここに在るのは道具の文言だけである
            self.assertIsNone(re.search("レベル", text), name)


if __name__ == "__main__":
    unittest.main()
