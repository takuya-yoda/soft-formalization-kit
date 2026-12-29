"""移行：v1.1.1 の配置の導入先を，今の版の配布元の `update` で更新する

守る範囲：5（導入・更新・削除が，利用者の物を変えない事）と，1（保つ接点．`update` の引数と，`--json` の欄の名前と形）

v1.1.1 は，道具の中身（部品 20 個，サブコマンドの口，頁の雛形，同梱の第三者の物）を，`sfk/` の 1 段目と，
その下の `commands/` `page/` `vendor/` に置いていた．今の版は，それらを `sfk/internal/` の下に置く．
更新は，古い目録と新しい目録を比べて，新しい版に無い経路を消し，新しい版が足す経路に置く．
ファイルの移動は追わない

ここの「v1.1.1 の導入先」は，一時フォルダに組んだ物である：v1.1.1 の経路に置いた中身の代わりのファイルと，
それらを載せた版 1.1.1 の目録．v1.1.1 の道具そのものは，配る物の中に持たない（束の履歴から取り出した
v1.1.1 の道具からの更新は，道具を作る束でだけ確かめる）．導入先の古い道具は，打たない．
見るのは CLI の外側（配布元の `update` の終了コード，標準出力，JSON，導入先に在るファイルとフォルダ）だけである
"""
import hashlib
import json
import os
import unittest
from pathlib import Path

from sample import module
from support import GUIDES, VERSION, Repo, distribution, run_cli
from test_documents import MANUAL
from test_install import modules_and_settings
from test_layout import BROKEN, PARTS as FOLDERS
from test_manual import sections, subsections

MANIFEST = "sfk/manifest.json"

# `update --json` の欄：共通の欄と，進んだ時の欄，直されたファイルが在って止まった時の欄
COMMON = {"command", "version", "ok"}
DONE = COMMON | {"target", "from", "to", "replaced", "added", "removed", "kept"}
STOPPED = COMMON | {"reason", "modified", "undecided"}
LISTS = ("replaced", "added", "removed", "kept")

# v1.1.1 の配置（`sfk/` からの相対）．今の版には無い経路．部品の名前は，今の版と同じである（v1.1.2 は，置き場だけを
# 変えた）ので，今の配置の表（`test_layout.py`）から，名前だけを引く
PARTS = tuple(sorted(name for names in FOLDERS.values() for name in names))
COMMANDS = ("__init__", "check", "config", "graph", "install", "record", "stamp", "uninstall", "update", "verify")
PAGES = ("attached_template.html", "graph_template.html", "sfk_layout.js", "sfk_markdown.js")
# 同梱の第三者の物は，フォルダの深さが違う物を，幾つかだけ置く
VENDOR = (
    "katex/LICENSE", "katex/katex.min.js", "katex/fonts/KaTeX_Main-Regular.woff2",
    "markdown-it/markdown-it.umd.min.js", "tomli/__init__.py", "tomli/_parser.py",
)
OLD_ONLY = (
    tuple("sfk/{}.py".format(name) for name in PARTS)
    + tuple("sfk/commands/{}.py".format(name) for name in COMMANDS)
    + tuple("sfk/page/" + name for name in PAGES)
    + tuple("sfk/vendor/" + name for name in VENDOR)
)
# v1.1.1 と今の版で，経路が同じ物．文書は，中身も同じ（配布元から写す）．他は，中身が違う
DOCUMENTS = ("sfk/SKILL.md", "sfk/FORMAT.md", "sfk/TEMPLATE.md", "sfk/VERIFYING.md")
SAME_PATH = ("sfk/__main__.py", "sfk/.gitignore", "sfk/tests/support.py", "sfk/tests/test_cli.py")


def sha(content):
    return hashlib.sha256(content).hexdigest()


def v1_1_1(case, source):
    """v1.1.1 の配置の導入先を，一時フォルダに組んで返す．`source` は，今の版の配布元（文書と案内ファイルを写す）

    導入先には，利用者の物（モジュール，添付，設定，文献の一覧）も置く
    """
    target = Repo(case, tool=False)
    files = {}
    for path in OLD_ONLY + SAME_PATH:
        files[path] = "v1.1.1 の時の {} の中身の代わり\n".format(path).encode("utf-8")
    for path in DOCUMENTS + GUIDES:
        files[path] = source.path(path).read_bytes()
    for path, content in files.items():
        target.write(path, content)
    manifest = {
        "version": "1.1.1",
        "format": 1,
        "files": {path: sha(content) for path, content in sorted(files.items()) if path not in GUIDES},
        "guides": {path: sha(files[path]) for path in GUIDES},
    }
    target.write(MANIFEST, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    module(target, "甲", derivation="- 段 1", author="- 甲野, 手計算, 2026-12-18", attachments="- [図](図.png)")
    target.write("modules/甲/図.png", b"\x89PNG")
    target.write("sfk.toml", 'title = "私の依存図"\nbib = "refs.bib"\n')
    target.write("refs.bib", "@book{landau1976,\n  title = {Mechanics},\n}\n")
    return target


def folders(repo, under=""):
    """リポジトリの中の全てのフォルダ（根からの相対）"""
    found = []
    for folder, dirs, _names in os.walk(str(repo.path(under) if under else repo.root)):
        found += [(Path(folder) / d).relative_to(repo.root).as_posix() for d in dirs]
    return sorted(found)


class Case(unittest.TestCase):
    def setUp(self):
        self.source = distribution(self)
        self.target = v1_1_1(self, self.source)

    def update(self, *args):
        return self.source.run("update", self.target.root, *args)

    def assert_same_as_source(self, but=()):
        """導入先の道具の物が，配布元と同じ（古い経路に，`but` の他は，何も残っていない）"""
        after = self.target.hashes()
        own = modules_and_settings(self.target)
        rest = {path: h for path, h in after.items() if path not in own and path not in but}
        self.assertEqual(rest, self.source.hashes())
        if not but:
            self.assertEqual(folders(self.target, "sfk"), folders(self.source, "sfk"))

    def assert_done_fields(self, run):
        """進んだ時の `--json` の欄の名前と形が，今までのままである"""
        self.assertEqual(set(run.json), DONE, run)
        for field in LISTS:
            self.assertIsInstance(run.json[field], list, run)
            self.assertTrue(all(isinstance(path, str) for path in run.json[field]), run)

    def works(self, repo):
        """道具が動く：入口の `--help`（9 個の口の全てと，口が読む部品の全てを読む），検査，依存図"""
        for argv in (["--help"], ["check", "--json"], ["graph", "--json"]):
            with self.subTest(argv=argv):
                run = repo.run(*argv, process=True)
                self.assertEqual(run.code, 0, run)
                run = run_cli("-m", ["sfk"] + argv, cwd=repo.root)
                self.assertEqual(run.code, 0, run)


class v1_1_1_からの更新(Case):

    def test_更新が通り_モジュールと設定と文献の一覧は変わらない(self):
        before = modules_and_settings(self.target)
        self.assertEqual(sorted(before), ["modules/甲/図.png", "modules/甲/甲.md", "refs.bib", "sfk.toml"])
        run = self.update("--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((run.json["from"], run.json["to"]), ("1.1.1", VERSION), run)
        self.assert_done_fields(run)
        self.assertEqual(modules_and_settings(self.target), before)
        # 古い経路の道具の物は消え，空になったフォルダも消える．導入先の道具の物は，配布元と同じになる
        self.assert_same_as_source()
        for path in OLD_ONLY:
            self.assertIn(path, run.json["removed"], run)
        self.assertEqual(run.json["kept"], [], run)
        # 更新した導入先の道具が動き，今の版を言う
        version = self.target.run("--version")
        self.assertEqual((version.code, version.stdout), (0, VERSION + "\n"), version)
        checked = self.target.run("check", "--json")
        self.assertEqual((checked.code, checked.json["counts"]["errors"]), (0, 0), checked)
        self.assertEqual(modules_and_settings(self.target), before)

    def test_古い経路に_Python_のキャッシュも_空のフォルダも残らない(self):
        # v1.1.1 の道具を打った時に，Python が書いたキャッシュ（古い経路の部品の物と，経路が変わらない物の物）
        caches = [
            "sfk/__pycache__/common.cpython-39.pyc",
            "sfk/__pycache__/checker.cpython-313.pyc",
            "sfk/commands/__pycache__/check.cpython-39.pyc",
            "sfk/vendor/tomli/__pycache__/_parser.cpython-39.pyc",
            "sfk/tests/__pycache__/support.cpython-39.pyc",
        ]
        for path in caches:
            self.target.write(path, b"\x00")
        before = modules_and_settings(self.target)
        run = self.update("--json")
        self.assertEqual(run.code, 0, run)
        self.assert_same_as_source()
        self.assertEqual(modules_and_settings(self.target), before)
        # 消したキャッシュは，消した物の一覧に載る
        for path in caches:
            self.assertIn(path, run.json["removed"], run)
        self.assertEqual(run.json["removed"], sorted(run.json["removed"]), run)
        self.assert_done_fields(run)
        # 人向けの出力にも，消した物として出る
        again = v1_1_1(self, self.source)
        again.write(caches[0], b"\x00")
        run = self.source.run("update", again.root)
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        self.assertIn("  " + caches[0] + "\n", run.stdout, run)

    def test_キャッシュでない物と_利用者が足した物は_古い経路に残る(self):
        kept = ["sfk/__pycache__/利用者の物.txt", "sfk/commands/利用者の物.py", "sfk/メモ.txt"]
        for path in kept:
            self.target.write(path, "利用者の物\n")
        self.target.write("sfk/commands/__pycache__/利用者の物.cpython-39.pyc", b"\x00")
        before = self.target.hashes()
        run = self.update("--json")
        self.assertEqual(run.code, 0, run)
        after = self.target.hashes()
        self.assertEqual({path: after.get(path) for path in kept}, {path: before[path] for path in kept})
        # 道具の物を置いていたフォルダの `__pycache__/` は，Python が，そのフォルダの全ての `.py` のキャッシュを入れる所で，
        # 利用者が，そこに直に足した Python のファイルのキャッシュも，道具の物のキャッシュと共に消える
        self.assertEqual(
            [path for path in self.target.files("sfk") if path.startswith(("sfk/__pycache__/", "sfk/commands/"))],
            ["sfk/__pycache__/利用者の物.txt", "sfk/commands/利用者の物.py"],
        )
        self.assertNotIn("sfk/commands/__pycache__", folders(self.target, "sfk"))

    def test_利用者が足したフォルダの中のキャッシュは_残る(self):
        kept = [
            "sfk/mine/道具.py",
            "sfk/mine/__pycache__/道具.cpython-39.pyc",
            # キャッシュだけを持つフォルダ
            "sfk/古い物/__pycache__/道具.cpython-39.pyc",
        ]
        for path in kept:
            self.target.write(path, b"\x00")
        before = self.target.hashes()
        run = self.update("--json")
        self.assertEqual(run.code, 0, run)
        after = self.target.hashes()
        self.assertEqual({path: after.get(path) for path in kept}, {path: before[path] for path in kept})
        self.assertEqual([path for path in run.json["removed"] if path in kept], [], run)
        # 他は，配布元と同じ（古い経路に，道具の物も，道具の物のキャッシュも残っていない）
        self.assert_same_as_source(but=kept)

    def test_出力先の中のキャッシュは_残る(self):
        # 検証する人工知能が，作業の置き場でスクリプトを打った時に，Python が書いたキャッシュ．出力先は，道具の物を
        # 置くフォルダではない
        cache = "sfk/out/verify/甲/numerical/__pycache__/計算.cpython-39.pyc"
        self.target.write(cache, b"\x00")
        run = self.update("--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(self.target.files("sfk/out"), [cache])
        self.assertNotIn(cache, run.json["removed"], run)

    @unittest.skipUnless(hasattr(os, "symlink"), "シンボリックリンクを作れない")
    def test_リンクを通って届くキャッシュには触れない(self):
        outside = self.target.root.parent / "外"  # 一時フォルダの中で，リポジトリの外
        for path in ("__pycache__/甲.cpython-39.pyc", "乙.cpython-39.pyc"):
            (outside / path).parent.mkdir(parents=True, exist_ok=True)
            (outside / path).write_bytes(b"\x00")
        self.target.path("sfk/__pycache__").mkdir()
        links = {
            "sfk/近道": outside,  # フォルダへのリンク．その先に，キャッシュのフォルダが在る
            "sfk/commands/__pycache__": outside / "__pycache__",  # キャッシュのフォルダそのものが，リンク
            "sfk/__pycache__/丙.cpython-39.pyc": outside / "乙.cpython-39.pyc",  # キャッシュそのものが，リンク
        }
        try:
            for link, to in links.items():
                os.symlink(str(to), str(self.target.path(link)))
        except (OSError, NotImplementedError):
            self.skipTest("シンボリックリンクを作れない")
        run = self.update("--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(sorted(path.name for path in outside.rglob("*.pyc")), ["乙.cpython-39.pyc", "甲.cpython-39.pyc"])
        for link, to in links.items():
            self.assertTrue(self.target.path(link).is_symlink(), link)
            self.assertEqual(os.readlink(str(self.target.path(link))), str(to), link)
        self.assertEqual([path for path in run.json["removed"] if path.endswith(".pyc")], [], run)


class 直されていた部品(Case):
    """利用者が，v1.1.1 の部品（今の版には無い経路）を直していた時"""

    PART = "sfk/checker.py"
    NOW = "sfk/internal/check/checker.py"  # 同じ部品の，今の版での経路

    def setUp(self):
        Case.setUp(self)
        self.target.write(self.PART, BROKEN)

    def test_何も変えずに止まり_一覧を出す(self):
        self.target.write("sfk/__pycache__/checker.cpython-39.pyc", b"\x00")
        before, folders_before = self.target.hashes(), folders(self.target)
        run = self.update("--json")
        self.assertEqual(run.code, 2, run)
        self.assertEqual(set(run.json), STOPPED, run)
        self.assertEqual((run.json["command"], run.json["ok"]), ("update", False), run)
        self.assertEqual((run.json["modified"], run.json["undecided"]), ([self.PART], [self.PART]), run)
        # 人向けには，一覧と，打ち直す時の引数を，標準エラーに出す
        run = self.update()
        self.assertEqual((run.code, run.stdout), (2, ""), run)
        for word in (self.PART, "--keep", "--overwrite"):
            self.assertIn(word, run.stderr, run)
        # キャッシュも含めて，何も変わっていない
        self.assertEqual(self.target.hashes(), before)
        self.assertEqual(folders(self.target), folders_before)

    def test_overwrite_で_古い経路から消える(self):
        before = modules_and_settings(self.target)
        run = self.update("--json", "--overwrite", self.PART)
        self.assertEqual(run.code, 0, run)
        self.assert_done_fields(run)
        self.assertIn(self.PART, run.json["removed"], run)
        self.assertEqual(run.json["kept"], [], run)
        self.assert_same_as_source()
        self.assertEqual(modules_and_settings(self.target), before)

    def test_keep_で_古い経路に残り_目録から外れる(self):
        before = modules_and_settings(self.target)
        run = self.update("--json", "--keep", self.PART)
        self.assertEqual(run.code, 0, run)
        self.assert_done_fields(run)
        self.assertEqual(run.json["kept"], [self.PART], run)
        self.assertNotIn(self.PART, run.json["removed"], run)
        self.assertEqual(self.target.read(self.PART), BROKEN)
        self.assertNotIn(self.PART, json.loads(self.target.read(MANIFEST))["files"])
        # 残した物の他は，配布元と同じ
        self.assert_same_as_source(but=(self.PART,))
        self.assertEqual(modules_and_settings(self.target), before)

    def test_残した物が新しい版に無い経路の時は_読まれない事と_対応の在り処を言う(self):
        run = self.update("--keep", self.PART)
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        note = run.stdout.split("残した物", 1)[1]
        for word in (self.PART, "読まれません", "{} の「更新」".format(MANUAL), "sfk/FLOW.md"):
            self.assertIn(word, note, run)
        # 個々のファイルの新しい経路は，言わない
        self.assertNotIn(self.NOW, note, run)
        # 導入先に無い文書（窓口の README）は，名指さない
        self.assertNotIn("README", note, run)
        # 名指す 2 つの文書は，更新で導入先に置かれていて，マニュアルには「更新」の節が在る
        for path in (MANUAL, "sfk/FLOW.md"):
            self.assertIn(path, self.target.files("sfk"), run)
        self.assertIn("更新", subsections(sections(self.target.read(MANUAL))["更新と削除"]))

    def test_説明文が言う_対応の在り処は_表示が言う物と同じ(self):
        usage = self.source.run("update", "--help")
        self.assertEqual(usage.code, 0, usage)
        self.assertIn("（{} の「更新」と，sfk/FLOW.md）".format(MANUAL), usage.stdout, usage)
        self.assertNotIn("README", usage.stdout, usage)

    def test_残した物が新しい版にも在る経路の時は_読まれないとは言わない(self):
        target = v1_1_1(self, self.source)
        target.write("sfk/FORMAT.md", "利用者が直した書式の説明\n")
        run = self.source.run("update", target.root, "--keep-all")
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        kept = run.stdout.split("残した物", 1)[1]
        self.assertIn("sfk/FORMAT.md", kept, run)
        for word in ("読まれません", "の「更新」"):
            self.assertNotIn(word, run.stdout, run)
        # 流れの文章は，新しい版が置く物として，置いた物の一覧には出る．残した物の後ろには，出ない
        self.assertNotIn("sfk/FLOW.md", kept, run)
        # 両方が在る時は，新しい版に無い経路の物だけを，読まれない物として並べる
        self.target.write("sfk/FORMAT.md", "利用者が直した書式の説明\n")
        run = self.update("--keep-all")
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        kept, note = run.stdout.split("残した物", 2)[1:]
        self.assertIn("  sfk/FORMAT.md\n", kept, run)
        self.assertIn("  {}\n".format(self.PART), kept, run)
        self.assertNotIn("sfk/FORMAT.md\n", note, run)
        self.assertIn("  {}\n".format(self.PART), note, run)

    def test_json_では_残した物についての文の為の欄を足さない(self):
        run = self.update("--json", "--keep-all")
        self.assertEqual(run.code, 0, run)
        self.assert_done_fields(run)
        self.assertEqual(run.json["kept"], [self.PART], run)

    def test_残したファイルが壊れていても_道具が動く(self):
        # 部品の全てと，サブコマンドの口と，同梱の第三者の物を，古い経路で直して（壊して）残す
        broken = ["sfk/{}.py".format(name) for name in PARTS]
        broken += ["sfk/commands/__init__.py", "sfk/commands/check.py", "sfk/vendor/tomli/__init__.py"]
        for path in broken:
            self.target.write(path, BROKEN)
        run = self.update("--json", "--keep-all")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["kept"], sorted(broken), run)
        for path in broken:
            self.assertEqual(self.target.read(path), BROKEN)
        self.works(self.target)


if __name__ == "__main__":
    unittest.main()
