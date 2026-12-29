"""例題（カピッツァの振り子）：道具の隣に置いた例題が，検査を誤りも警告も無く通り，依存図になる事

守る範囲：6（文書が，道具と食い違わない事．マニュアル（`sfk/MANUAL.md`）が見せる例題が，検査を誤りも警告も無く通り，依存図になり，マニュアルが言う物（未検証の主張，検証の記録，`python3` だけで動く添付）を持つ事）と，1（保つ接点．例題の `sfk.toml` と `refs.bib`）

例題は，道具（`sfk/`）の 1 つ上に在る：モジュールの根 `modules/`，設定 `sfk.toml`，文献の `.bib`．
これらを一時のリポジトリに写し，そこで道具を打って，終了コード，標準出力の JSON，書かれたファイル
だけを見る（例題の在るフォルダには，何も書かない）

例題が無い所（道具を導入しただけのリポジトリなど）では，ここのテストは全て飛ばす．在るかどうかは，
例題の定義のモジュール（下の `MARK`）が在るかで見分ける
"""
import os
import shutil
import subprocess
import sys
import unittest

from support import TOOL, Repo
from test_graph import embedded

# 例題の在る所（道具の 1 つ上）
HOME = TOOL.parent
# 例題が在る事の目印：例題の定義のモジュールの正本
MARK = "modules/kapitza-pendulum/kapitza-pendulum.md"

EXISTS = (HOME / MARK).is_file()
NEEDS_EXAMPLE = unittest.skipUnless(EXISTS, "例題が無い（道具の隣に {} が無い）".format(MARK))

# 既定の属性（`sfk/internal/core/config.py` の既定値と同じ並び）と，例題が必ず使う属性，最も低い段
ATTRIBUTES = ["共通認識", "定義", "補題", "結果", "先行結果", "解釈"]
USED = {"定義", "補題", "結果", "解釈"}
LOWEST = "未検証"


def example(case):
    """例題を写した一時のリポジトリ．写すのは，モジュールの根，設定，根の直下の `.bib`"""
    repo = Repo(case)
    shutil.copytree(str(HOME / "modules"), str(repo.root / "modules"))
    for file in sorted(HOME.iterdir()):
        if file.is_file() and (file.name == "sfk.toml" or file.suffix == ".bib"):
            shutil.copy(str(file), str(repo.root / file.name))
    return repo


def checked(case):
    """例題を検査した結果（`check --json` の JSON）"""
    run = example(case).run("check", "--json")
    case.assertEqual(run.code, 0, run)
    return run.json


@NEEDS_EXAMPLE
class 例題の検査(unittest.TestCase):
    def test_検査は_誤りも警告も無く通る(self):
        run = example(self).run("check", "--json")
        self.assertEqual(run.code, 0, run)
        counts = run.json["counts"]
        self.assertEqual((counts["errors"], counts["warnings"]), (0, 0), run)
        self.assertEqual(run.json["skipped"], [])

    def test_モジュールは_5_個から_8_個で_名前は小文字の英語とハイフン(self):
        modules = checked(self)["modules"]
        self.assertIn(len(modules), (5, 6, 7, 8))
        for module in modules:
            self.assertRegex(module["name"], r"^[a-z]+(-[a-z]+)*$")
            self.assertEqual(module["file"], "modules/{0}/{0}.md".format(module["name"]))

    def test_属性は既定の物だけで_定義_補題_結果_解釈が_それぞれ_1_度は現れる(self):
        found = {module["attribute"] for module in checked(self)["modules"]}
        self.assertLessEqual(USED, found)
        self.assertLessEqual(found, set(ATTRIBUTES))

    def test_前提の参照で_モジュールが_1_つの繋がった図になる(self):
        data = checked(self)
        names = [module["name"] for module in data["modules"]]
        # 線の向きを問わずに，最初のモジュールから辿れる範囲を広げる
        reached, grew = {names[0]}, True
        while grew:
            grew = False
            for source, target in data["edges"]:
                if (source in reached) != (target in reached):
                    reached |= {source, target}
                    grew = True
        self.assertEqual(reached, set(names))

    def test_設定は_文献を指すだけで_他は既定値のまま(self):
        config = example(self).run("config", "--json").json["config"]
        default = Repo(self).run("config", "--json").json["config"]
        self.assertIn("bib", config)
        self.assertEqual({key: value for key, value in config.items() if key != "bib"}, default)


@NEEDS_EXAMPLE
class 例題の検証(unittest.TestCase):
    def test_未検証のまま残した主張が在る(self):
        lowest = [m["name"] for m in checked(self)["modules"] if m["confidence"]["author"] == LOWEST]
        self.assertTrue(lowest)

    def test_日付と検証の印を添えた数値実験の行が在り_今の内容と合っている(self):
        rows = [row for m in checked(self)["modules"] for row in m["verification"]["author"]]
        stamped = [row for row in rows if row["level"] == "数値実験" and row["date"] and row["stamp"]]
        self.assertTrue(stamped)
        self.assertEqual([row for row in stamped if row["stale"] or not row["counted"]], [])

    def test_行に添えた検証の印は_stamp_の表示と同じ(self):
        repo = example(self)
        shown = {entry["module"]: entry["stamp"] for entry in repo.run("stamp", "--json").json["stamps"]}
        for module in repo.run("check", "--json").json["modules"]:
            for kind in ("author", "third"):
                for row in module["verification"][kind]:
                    if row["stamp"] is not None:
                        self.assertEqual(row["stamp"], shown[module["name"]], module["name"])


@NEEDS_EXAMPLE
class 例題の文献(unittest.TestCase):
    """例題は，文献の PDF を置かない状態で写す（`example` は，`refs/` を写さない）"""

    def test_読めなかった文献の代わりに足した文献は_例題のどこにも無い(self):
        # 本文を読めなかった文献の代わりに足して在った文献（key と，arXiv の番号）．文献のファイル，モジュール，
        # 検証レポートの，どれにも残さない
        repo = example(self)
        files = [path for path in repo.files() if not path.startswith("sfk/")]
        self.assertTrue([path for path in files if path.endswith(".bib")], files)
        for gone in (b"floquet-magnus-2026", b"2507.02736"):
            self.assertEqual([path for path in files if gone in repo.path(path).read_bytes()], [], gone)

    def test_定義のモジュールは_文献を_2_つ引き_どちらも文献のファイルに在る(self):
        (module,) = [m for m in checked(self)["modules"] if m["name"] == "kapitza-pendulum"]
        cited = [(reference["cite"], reference["missing"]) for reference in module["references"]]
        self.assertEqual(cited, [("mechanics-1976", False), ("dynamical-stability-1965", False)])


@NEEDS_EXAMPLE
class 例題の添付(unittest.TestCase):
    def test_添付のスクリプトを打ち直しても_図も数値の記録も_1_バイトも変わらない(self):
        repo = example(self)
        # 検証レポートの置き場（`verification/`）のスクリプトは，検証者が書いた記録であり，添付ではない
        scripts = [
            path for path in repo.files("modules") if path.endswith(".py") and "/verification/" not in path
        ]
        self.assertTrue(scripts)
        before = repo.hashes("modules")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        for script in scripts:
            done = subprocess.run(
                [sys.executable, str(repo.path(script))],
                cwd=str(repo.root),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=120,
            )
            self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8", "replace"))
            # スクリプトは，数値の記録（同じ名前の .csv）と，同じ数値の表（-results.md）を，隣に書く
            for record in (script[: -len(".py")] + ".csv", script[: -len(".py")] + "-results.md"):
                self.assertIn(record, before, script)
        # 記録も表も図も，打ち直す前と同じ
        self.assertEqual(repo.hashes("modules"), before)

    def test_スクリプトと_図と_md_のノートと_導出のノートが_添付に在る(self):
        repo = example(self)
        self.assertEqual(repo.run("graph", "--json").code, 0)
        attached = {
            os.path.splitext(name)[1]
            for module in embedded(repo)["modules"]
            for attachment in module["attachments"]
            for name in attachment["files"]
        }
        for suffix in (".py", ".csv", ".md", ".png", ".tex", ".pdf"):
            self.assertIn(suffix, attached)
        self.assertEqual(repo.run("check", "--json").json["unlisted"], [])

    def test_本文に数式が在り_図が_本文か添付に在る(self):
        repo = example(self)
        self.assertEqual(repo.run("graph", "--json").code, 0)
        modules = embedded(repo)["modules"]
        bodies = "\n".join(module["derivation"] + "\n" + module["claim"] for module in modules)
        self.assertIn("$$", bodies)
        # 図は，本文に画像として書いてもよいし，添付の行に書いてもよい（添付の画像は，詳細にプレビューが出る）
        in_body = any(module["images"] for module in modules)
        attached = any(attachment["images"] for module in modules for attachment in module["attachments"])
        self.assertTrue(in_body or attached)

    def test_表が_本文か_頁になる添付の_md_に在る(self):
        # 例題は，数値の表を，本文でなく，添付の .md（スクリプトの結果の表など）に置いてよい．
        # 添付の .md は頁になるので，表が組まれた形で読める事は，どちらに置いても見せられる
        repo = example(self)
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        texts = [module["derivation"] + "\n" + module["claim"] for module in embedded(repo)["modules"]]
        # 頁になった添付（attached/<フォルダ>/<名前>.md.html）の元は，モジュールの根の <フォルダ>/<名前>.md
        pages = [path for path in run.json["written"] if path.startswith("attached/") and path.endswith(".md.html")]
        texts += [repo.read("modules/" + path[len("attached/") : -len(".html")]) for path in pages]
        self.assertTrue(any("|---|" in text for text in texts), pages)


@NEEDS_EXAMPLE
class 例題の依存図(unittest.TestCase):
    def test_依存図の頁と_添付の_md_の頁が作られ_モジュールの根と設定は変わらない(self):
        repo = example(self)
        before = {path: digest for path, digest in repo.hashes().items() if not path.startswith("sfk/")}
        run = repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertIn("graph.html", run.json["written"])
        pages = [path for path in run.json["written"] if path.startswith("attached/") and path.endswith(".md.html")]
        self.assertTrue(pages, run.json["written"])
        data = embedded(repo)
        self.assertEqual(len(data["modules"]), run.json["counts"]["modules"])
        after = {path: digest for path, digest in repo.hashes().items() if not path.startswith("sfk/")}
        self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
