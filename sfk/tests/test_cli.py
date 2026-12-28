"""入口の振る舞い：版の表示，`--help`，打つ場所，引数の誤り

守る範囲：1（保つ接点．サブコマンド 9 個の名前，入口のオプション `--help` `--version` `--json`，終了コード 2，`--json` の共通の欄，入口 `sfk/__main__.py` の 2 つの打ち方，既定の出力先 `sfk/out/` を git から外す指定）

入口そのもの（`python3` が入口を見付けて読む事，2 つの打ち方，打つ場所，端末の文字コード，終了コードと，標準出力・
標準エラーの分かれ方）は，道具を別の process で打って確かめる（`process=True`．補助の `run_cli` の説明）．
引数の読み方の場合分けは，他のテストと同じく，同じ process の中で呼ぶ
"""
import os
import shutil
import subprocess
import unittest

from support import VERSION, Repo, run_cli


class 版の表示(unittest.TestCase):
    def test_版を出して終了コード_0_で終わる(self):
        run = Repo(self).run("--version", process=True)
        self.assertEqual((run.code, run.stdout), (0, VERSION + "\n"), run)

    def test_json_を付けると_版を共通の欄で出す(self):
        run = Repo(self).run("--version", "--json", process=True)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json, {"command": None, "version": VERSION, "ok": True}, run)


SUBCOMMANDS = ["check", "graph", "stamp", "verify", "record", "config", "install", "update", "uninstall"]


def has_japanese(text):
    """ひらがな・カタカナ・漢字を 1 字でも含むか"""
    return any("\u3040" <= c <= "\u30ff" or "\u4e00" <= c <= "\u9fff" for c in text)


def summaries(help_text):
    """入口の `--help` の文から，サブコマンドの名前 → 1 行の説明，を取り出す"""
    found = {}
    for line in help_text.splitlines():
        words = line.split(None, 1)
        if len(words) == 2 and words[0] in SUBCOMMANDS:
            found[words[0]] = words[1].strip()
    return found


class 入口の説明(unittest.TestCase):
    def test_9_つのサブコマンドを_1_行の日本語の説明と共に出す(self):
        run = Repo(self).run("--help", process=True)
        self.assertEqual(run.code, 0, run)
        found = summaries(run.stdout)
        self.assertEqual(sorted(found), sorted(SUBCOMMANDS), run)
        for name, summary in found.items():
            self.assertTrue(has_japanese(summary), (name, summary))

    def test_各サブコマンドが_help_を持ち_日本語で使い方を出す(self):
        repo = Repo(self)
        listed = summaries(repo.run("--help").stdout)
        for name in SUBCOMMANDS:
            with self.subTest(name=name):
                run = repo.run(name, "--help")
                self.assertEqual(run.code, 0, run)
                self.assertIn("python3 sfk " + name, run.stdout, run)
                self.assertIn(listed[name], run.stdout, run)
                self.assertIn("--help", run.stdout, run)
                self.assertIn("--json", run.stdout, run)
                # argparse の英語の決まり文句が残っていない
                for english in ("usage:", "options:", "optional arguments:", "show this help"):
                    self.assertNotIn(english, run.stdout, run)

    def test_help_に_json_を付けると_使い方の文を_共通の欄と共に_JSON_1_つで出す(self):
        repo = Repo(self)
        cases = [(["--help", "--json"], None), (["--json", "-h"], None), (["--json", "check", "-h"], "check")]
        cases += [([name, "--help", "--json"], name) for name in SUBCOMMANDS]
        for argv, command in cases:
            with self.subTest(argv=argv):
                run = repo.run(*argv)
                self.assertEqual((run.code, run.stderr), (0, ""), run)
                # 使い方の文は，`--json` を付けない時に標準出力に出る物と同じ
                plain = repo.run(*[a for a in argv if a != "--json"])
                self.assertTrue(has_japanese(plain.stdout), plain)
                self.assertEqual(
                    run.json, {"command": command, "version": VERSION, "ok": True, "help": plain.stdout}, run
                )

    def test_端末の文字コードの設定に依らず_UTF_8_で出す(self):
        repo = Repo(self)
        for env in ({"PYTHONIOENCODING": "ascii"}, {"LC_ALL": "C", "PYTHONCOERCECLOCALE": "0", "PYTHONUTF8": "0"}):
            with self.subTest(env=env):
                run = repo.run("--help", env=env)
                self.assertEqual(run.code, 0, run)
                self.assertTrue(has_japanese(run.stdout), run)
                run = repo.run("nosuch", env=env)
                self.assertEqual(run.code, 2, run)
                self.assertTrue(has_japanese(run.stderr), run)


class 打つ場所(unittest.TestCase):
    def test_どの階層から打っても同じに動く(self):
        repo = Repo(self)
        repo.write("modules/甲/甲.md", "# 甲\n")
        outside = repo.root.parent  # リポジトリの外（一時フォルダの中）
        for argv in (["--version"], ["--help"], ["check", "--json"], ["nosuch", "--json"]):
            with self.subTest(argv=argv):
                at_root = repo.run(*argv, process=True)
                runs = [
                    repo.run(*argv, cwd="modules/甲", process=True),
                    repo.run(*argv, cwd="sfk", process=True),
                    repo.run(*argv, cwd=outside, process=True),
                    run_cli(repo.tool, argv, cwd=outside, process=True),  # 絶対の経路で指す
                ]
                for run in runs:
                    self.assertEqual(
                        (run.code, run.stdout, run.stderr),
                        (at_root.code, at_root.stdout, at_root.stderr),
                        run,
                    )

    def test_python3_m_sfk_と打っても同じに動く(self):
        repo = Repo(self)
        repo.write("commands/__init__.py", "raise RuntimeError('利用者の物を読んではならない')\n")
        for argv in (["--version"], ["check", "--json"]):
            with self.subTest(argv=argv):
                usual = repo.run(*argv, process=True)
                run = run_cli("-m", ["sfk"] + argv, cwd=repo.root)
                self.assertEqual((run.code, run.stdout), (usual.code, usual.stdout), run)


@unittest.skipUnless(shutil.which("git"), "git が無い")
class git_から外す指定(unittest.TestCase):
    def ignored(self, repo, paths):
        """`paths` のうち git が無視する物と，それを決めた指定の在り処を返す"""
        env = dict(os.environ)
        # 利用者の git の設定（全体の無視の指定など）に左右されないようにする
        env.update(
            HOME=str(repo.root.parent),
            XDG_CONFIG_HOME=str(repo.root.parent / "xdg"),
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=os.devnull,
        )
        subprocess.run(["git", "init", "-q", str(repo.root)], env=env, check=True)
        done = subprocess.run(
            ["git", "check-ignore", "--no-index", "-v"] + paths,
            cwd=str(repo.root), env=env, stdout=subprocess.PIPE,
        )
        found = {}
        for line in done.stdout.decode("utf-8").splitlines():
            source, path = line.split("\t")
            found[path] = source.split(":")[0]
        return found

    def test_sfk_の中の_out_と_Python_のキャッシュだけを外す(self):
        repo = Repo(self)
        inside = [
            "sfk/out/graph.html",
            "sfk/out/sub/page.html",
            "sfk/internal/core/__pycache__/common.cpython-39.pyc",
            "sfk/internal/commands/__pycache__/check.cpython-313.pyc",
            "sfk/tests/__pycache__/support.cpython-39.pyc",
        ]
        outside = [
            "out/graph.html",
            "modules/out/out.md",
            "modules/__pycache__/x.pyc",
            "__pycache__/x.pyc",
            "sfk/__main__.py",
            "sfk/tests/out/x",
            "sfk.toml",
        ]
        found = self.ignored(repo, inside + outside)
        self.assertEqual(sorted(found), sorted(inside))
        # 指定は `sfk/` の中に在る
        self.assertEqual(set(found.values()), {"sfk/.gitignore"})


class 道具が動かなかった時(unittest.TestCase):
    """引数の誤りなど，道具が動かなかった時は，終了コード 2 で終わる"""

    def assert_stopped(self, run, command):
        """終了コード 2 で，標準出力が JSON 1 つ（共通の欄と，理由の文）である事を確かめる"""
        self.assertEqual(run.code, 2, run)
        self.assertEqual(run.json["command"], command, run)
        self.assertEqual(run.json["version"], VERSION, run)
        self.assertIs(run.json["ok"], False, run)
        self.assertTrue(has_japanese(run.json["reason"]), run)

    def test_知らないサブコマンドは_理由を標準エラーに出して終了コード_2(self):
        run = Repo(self).run("nosuch", process=True)
        self.assertEqual(run.code, 2, run)
        self.assertEqual(run.stdout, "", run)
        self.assertIn("nosuch", run.stderr, run)
        self.assertTrue(has_japanese(run.stderr), run)

    def test_知らないサブコマンドに_json_を付けると_標準出力は_JSON_1_つ(self):
        repo = Repo(self)
        for argv in (["nosuch", "--json"], ["--json", "nosuch"]):
            with self.subTest(argv=argv):
                run = repo.run(*argv)
                self.assert_stopped(run, None)
                self.assertIn("nosuch", run.json["reason"], run)

    def test_サブコマンドが無い時は_終了コード_2(self):
        repo = Repo(self)
        run = repo.run(process=True)
        self.assertEqual((run.code, run.stdout), (2, ""), run)
        self.assertTrue(has_japanese(run.stderr), run)
        self.assert_stopped(repo.run("--json", process=True), None)

    def test_知らない引数は_その引数を名指して終了コード_2(self):
        repo = Repo(self)
        cases = [
            (["--nosuch", "--json"], None, "--nosuch"),
            (["--nosuch", "check", "--json"], None, "--nosuch"),
            (["--nosuch", "--version", "--json"], None, "--nosuch"),
            (["check", "--nosuch", "--json"], "check", "--nosuch"),
            (["config", "--json", "extra"], "config", "extra"),
        ]
        for argv, command, word in cases:
            with self.subTest(argv=argv):
                run = repo.run(*argv)
                self.assert_stopped(run, command)
                self.assertIn(word, run.json["reason"], run)
                run = repo.run(*[a for a in argv if a != "--json"])
                self.assertEqual((run.code, run.stdout), (2, ""), run)
                self.assertIn(word, run.stderr, run)


if __name__ == "__main__":
    unittest.main()
