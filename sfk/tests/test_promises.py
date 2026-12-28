"""全てのサブコマンドに共通の約束：終了コード，人向けの出力，`--json` の共通の欄

守る範囲：1（保つ接点．全てのサブコマンドの，終了コード 0・1・2 の意味，`--json` の共通の欄，引数の誤りの扱い）

サブコマンドの結果が，出力と終了コードにどう出るかは，全てのサブコマンドで同じである．
ここでは，本物のサブコマンドを打って，その約束を確かめる．見るのは CLI の外側だけ

- 終了コード 0：動いた．1：モジュールに誤りが在る（出力は作られている）．2：道具が動かなかった
- 人向けの出力は標準出力に，止まった理由は標準エラーに出る
- `--json` の時，標準出力は JSON 1 つで，共通の欄（`command` `version` `ok`．止まった時は `reason`）を持つ
"""
import unittest

from sample import module
from support import VERSION, Repo, distribution

COMMON = ("command", "version", "ok")


def with_modules(case):
    """誤りの無いモジュールが 2 つ在るリポジトリ"""
    repo = Repo(case)
    module(repo, "甲")
    module(repo, "乙", premises="- `甲`")
    return repo


def with_error(case):
    """誤りの在るモジュール（前提のモジュールが無い）を持つリポジトリ"""
    repo = Repo(case)
    module(repo, "甲", premises="- `無いモジュール`")
    return repo


def installed(case):
    """道具を導入したリポジトリと，その配布元"""
    source, target = distribution(case), Repo(case, tool=False)
    run = source.run("install", target.root)
    case.assertEqual(run.code, 0, run)
    return source, target


class 動いた時(unittest.TestCase):
    def test_人向けの文を標準出力に出して_終了コード_0(self):
        repo = with_modules(self)
        for argv in (["check"], ["graph"], ["stamp"], ["stamp", "乙"], ["config"], ["--version"]):
            with self.subTest(argv=argv):
                run = repo.run(*argv)
                self.assertEqual((run.code, run.stderr), (0, ""), run)
                # 文は，改行 1 つで終わる（改行で終わる文に，もう 1 つ足さない）
                self.assertTrue(run.stdout.strip(), run)
                self.assertTrue(run.stdout.endswith("\n") and not run.stdout.endswith("\n\n"), run)

    def test_json_の時は_共通の欄にサブコマンドの欄を足した_JSON_1_つを出す(self):
        repo = with_modules(self)
        for name in ("check", "graph", "stamp", "config"):
            with self.subTest(name=name):
                run = repo.run(name, "--json")
                self.assertEqual((run.code, run.stderr), (0, ""), run)
                self.assertEqual(
                    {key: run.json[key] for key in COMMON}, {"command": name, "version": VERSION, "ok": True}, run
                )
                self.assertNotIn("reason", run.json, run)
                # 共通の欄が先に並び，サブコマンドの欄が後ろに続く
                self.assertEqual(tuple(run.json)[:3], COMMON, run)
                self.assertGreater(len(run.json), 3, run)
                # `--json` は，サブコマンドの前に書いても同じ
                before = repo.run("--json", name)
                self.assertEqual((before.code, before.json), (run.code, run.json), before)

    def test_json_の中の日本語は_そのままの字で出す(self):
        run = with_modules(self).run("stamp", "--json")
        self.assertEqual([entry["module"] for entry in run.json["stamps"]], ["乙", "甲"], run)
        self.assertIn('"甲"', run.stdout, run)

    def test_導入_更新_削除も_同じ共通の欄を持つ(self):
        source, target = installed(self)
        fresh = Repo(self, tool=False)
        cases = [
            (source.run("install", fresh.root, "--json"), "install", 0),
            (target.run("uninstall", "--json"), "uninstall", 0),
            (source.run("update", target.root, "--json"), "update", 2),  # 同じ版なので，止まる
        ]
        for run, name, code in cases:
            with self.subTest(name=name):
                self.assertEqual(run.code, code, run)
                self.assertEqual(
                    {key: run.json[key] for key in COMMON}, {"command": name, "version": VERSION, "ok": code == 0}, run
                )
                self.assertEqual("reason" in run.json, code == 2, run)


class モジュールに誤りが在る時(unittest.TestCase):
    def test_終了コード_1_で_成否は否_出力は作られている(self):
        for name, written in (("check", ["sfk/out/check.md"]), ("graph", ["sfk/out/check.md", "sfk/out/graph.html"])):
            with self.subTest(name=name):
                repo = with_error(self)
                run = repo.run(name)
                self.assertEqual((run.code, run.stderr), (1, ""), run)
                self.assertTrue(run.stdout.strip(), run)
                run = repo.run(name, "--json")
                self.assertEqual(run.code, 1, run)
                self.assertEqual(
                    {key: run.json[key] for key in COMMON}, {"command": name, "version": VERSION, "ok": False}, run
                )
                # 道具は動いたので，止まった理由は無い
                self.assertNotIn("reason", run.json, run)
                for path in written:
                    self.assertIn(path, repo.files(), run)

    def test_誤りが在っても_印の表示は_終了コード_0(self):
        # 終了コード 1 を返すのは，検査をするサブコマンドだけ
        run = with_error(self).run("stamp", "--json")
        self.assertEqual((run.code, run.json["ok"]), (0, True), run)


class 道具が動かなかった時(unittest.TestCase):
    def assert_stopped(self, run, plain, name):
        """`--json` を付けた `run` と，付けない `plain` が，どちらも終了コード 2 で止まった"""
        self.assertEqual(run.code, 2, run)
        self.assertEqual({key: run.json[key] for key in COMMON}, {"command": name, "version": VERSION, "ok": False}, run)
        self.assertTrue(run.json["reason"].strip(), run)
        # 人向けには，理由だけが標準エラーに出る．標準出力は空
        self.assertEqual((plain.code, plain.stdout), (2, ""), plain)
        self.assertIn(run.json["reason"], plain.stderr, plain)

    def test_止まった理由を出して_終了コード_2(self):
        repo = with_modules(self)
        run = repo.run("stamp", "無いモジュール", "--json")
        self.assert_stopped(run, repo.run("stamp", "無いモジュール"), "stamp")
        # 止めた原因の一覧は，共通の欄の後ろに続く
        self.assertEqual(run.json["unknown"], ["無いモジュール"], run)
        self.assertIn("無いモジュール", run.json["reason"], run)

    def test_設定の誤りは_設定を読む全てのサブコマンドで_終了コード_2(self):
        repo = with_modules(self)
        repo.write("sfk.toml", 'nosuch = "知らない項目"\n')
        for name in ("check", "graph", "stamp", "config"):
            with self.subTest(name=name):
                run = repo.run(name, "--json")
                self.assert_stopped(run, repo.run(name), name)
                self.assertIn("nosuch", run.json["reason"], run)
        self.assertEqual(repo.files("sfk/out"), [])

    def test_モジュールの根が無い時は_終了コード_2(self):
        repo = Repo(self)
        for name in ("check", "graph", "stamp"):
            with self.subTest(name=name):
                self.assert_stopped(repo.run(name, "--json"), repo.run(name), name)

    def test_導入_更新_削除が止まった時も_終了コード_2(self):
        source, target = installed(self)
        bare = Repo(self)  # 道具は在るが，目録が無い（導入された所ではない）
        cases = [
            ("install", source, ["install", target.root]),  # 既に道具が在る
            ("update", source, ["update", target.root]),  # 同じ版
            ("uninstall", bare, ["uninstall"]),
            ("uninstall", bare, ["uninstall", "--apply"]),
        ]
        for name, repo, argv in cases:
            with self.subTest(argv=argv[:1] + argv[2:]):
                before = (target.hashes(), bare.hashes())
                self.assert_stopped(repo.run(*argv + ["--json"]), repo.run(*argv), name)
                self.assertEqual((target.hashes(), bare.hashes()), before)


class 道具のファイルが壊れている時(unittest.TestCase):
    """道具の不具合を，終了コード 1（モジュールに誤りが在る）と取り違えさせない

    利用者は道具の中身を直せるので，直し損ねたファイルが在り得る．ここでは，サブコマンドのファイル
    （`sfk/internal/commands/<名前>.py`）を，Python として読めない物や，読む途中で誤りを起こす物に書き換えて確かめる．
    道具の中の名前は使わない
    """

    BROKEN = {
        "読めない": "def 壊れている(:\n",
        "読む途中で誤りを起こす": 'raise RuntimeError("壊れた部品")\n',
    }

    def test_壊れたサブコマンドを打つと_終了コードは_1_でなく_2(self):
        for how, text in self.BROKEN.items():
            with self.subTest(how=how):
                repo = with_error(self)  # モジュールにも誤りが在る（壊れていなければ，終了コード 1）
                repo.write("sfk/internal/commands/check.py", text)
                run = repo.run("check")
                self.assertEqual((run.code, run.stdout), (2, ""), run)
                self.assertTrue(run.stderr.strip(), run)
                run = repo.run("check", "--json")
                self.assertEqual(run.code, 2, run)
                self.assertEqual(
                    {key: run.json[key] for key in COMMON}, {"command": "check", "version": VERSION, "ok": False}, run
                )
                if how == "読む途中で誤りを起こす":
                    self.assertIn("壊れた部品", run.json["reason"], run)
                # 他のサブコマンドは，そのまま動く
                self.assertEqual(repo.run("stamp", "--json").code, 0)

    def test_壊れたサブコマンドが在ると_入口の説明も_終了コード_2(self):
        repo = Repo(self)
        repo.write("sfk/internal/commands/graph.py", self.BROKEN["読めない"])
        run = repo.run("--help", "--json")
        self.assertEqual(run.code, 2, run)
        self.assertEqual({key: run.json[key] for key in COMMON}, {"command": None, "version": VERSION, "ok": False}, run)
        run = repo.run("--help")
        self.assertEqual((run.code, run.stdout), (2, ""), run)


class 引数の誤り(unittest.TestCase):
    def test_日本語で引数を名指して_終了コード_2(self):
        repo = Repo(self)
        cases = [
            (["install"], "<導入先>"),  # 要る引数が無い
            (["update", ".", "--keep"], "--keep"),  # 値が無い
            (["uninstall", "--appl"], "--appl"),  # 省いた書き方は受けない
            (["check", "--json=1"], "--json"),  # 値を取らない引数に値
            (["stamp", "--nosuch"], "--nosuch"),  # 知らない引数
        ]
        before = repo.hashes()
        for argv, word in cases:
            with self.subTest(argv=argv):
                run = repo.run(*argv)
                self.assertEqual((run.code, run.stdout), (2, ""), run)
                self.assertIn(word, run.stderr, run)
                # argparse の英語の文が残っていない
                for english in ("argument", "required", "expected", "invalid", "usage", "unrecognized"):
                    self.assertNotIn(english, run.stderr, run)
        self.assertEqual(repo.hashes(), before)


class サブコマンドの説明(unittest.TestCase):
    def test_help_に_固有の引数と詳しい使い方が出る(self):
        repo = Repo(self)
        cases = [
            ("install", ["<導入先>"]),
            ("update", ["<導入先>", "--keep", "--overwrite", "--keep-all", "--overwrite-all"]),
            ("uninstall", ["--apply", "--include-modified"]),
            ("stamp", ["<モジュール>"]),
        ]
        for name, words in cases:
            with self.subTest(name=name):
                run = repo.run(name, "--help")
                self.assertEqual((run.code, run.stderr), (0, ""), run)
                for word in words + ["--help", "--json"]:
                    self.assertIn(word, run.stdout, run)
        # 詳しい使い方の中の，字下げした例の行は，改行と字下げをそのままに出る
        run = repo.run("uninstall", "--help")
        self.assertIn("\n    python3 sfk uninstall --apply ", run.stdout, run)


if __name__ == "__main__":
    unittest.main()
