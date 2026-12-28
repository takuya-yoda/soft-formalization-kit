"""テストの補助（`support.py`）が，後のテストの頼る通りに動く事

守る範囲：5（導入・更新・削除が，利用者の物を変えない事．それを見分ける物差し：一時のリポジトリが道具の置き場の外に作られて消える事，ハッシュの比べ方，道具の写しが，前のテストに依らず，試す道具と同じ中身で始まる事，道具を打っても Python のキャッシュが書かれない事）と，1（保つ接点．終了コード，標準出力，書かれたファイルを見分ける物差し：`--json` の時に，標準出力が JSON 1 つである事，道具を同じ process の中で呼んだ結果が，別の process で打った時と同じである事）
"""
import hashlib
import os
import shutil
import stat
import sys
import tempfile
import unittest
import warnings
from pathlib import Path

from support import TOOL, VERSION, Repo, run_cli, set_version


class 一時のリポジトリ(unittest.TestCase):
    def test_一時フォルダの中に作られ_テストの後に消える(self):
        case = unittest.TestCase()
        repo = Repo(case)
        top = Path(tempfile.gettempdir()).resolve()
        self.assertIn(top, repo.root.parents)
        self.assertNotIn(TOOL.parent, [repo.root] + list(repo.root.parents))
        case.doCleanups()
        self.assertFalse(repo.root.exists())
        self.assertFalse(repo.root.parent.exists())

    def test_ハッシュを比べて_変わったファイルを見分けられる(self):
        repo = Repo(self, tool=False)
        repo.write("modules/甲/甲.md", "# 甲\n")
        repo.write("sfk.toml", "")
        before = repo.hashes()
        repo.write("sfk.toml", 'title = "図"\n')
        after = repo.hashes()
        self.assertEqual(sorted(k for k in after if after[k] != before[k]), ["sfk.toml"])
        self.assertEqual(repo.hashes("modules"), {"modules/甲/甲.md": before["modules/甲/甲.md"]})

    def test_ハッシュは_道具の写しの_大きさが同じ書き換えも見分ける(self):
        repo = Repo(self)
        path = "sfk/internal/core/common.py"
        before, original = repo.hashes(), repo.read(path)
        set_version(repo, "9" * len(VERSION))  # 版の行の長さは変わらない
        self.assertEqual(len(repo.read(path)), len(original))
        after = repo.hashes()
        self.assertEqual(sorted(k for k in after if after[k] != before.get(k)), [path])
        self.assertEqual(after[path], hashlib.sha256(repo.path(path).read_bytes()).hexdigest())
        repo.write(path, original)
        self.assertEqual(repo.hashes(), before)

    def test_道具の写しは_前のテストが何をしても_試す道具と同じ中身で始まる(self):
        # 道具の写しは，テストの間で使い回される．前のテストが足した物，直した物，消した物は，残らない
        changes = {
            "足す": lambda repo: (repo.write("sfk/足した物.txt", "x"), repo.write("sfk/internal/足したフォルダ/物.py", "x")),
            "出力と目録とキャッシュ": lambda repo: (
                repo.write("sfk/out/check.md", "x"),
                repo.write("sfk/manifest.json", "{}"),
                repo.write("sfk/internal/core/__pycache__/common.cpython-39.pyc", b"\x00"),
            ),
            "大きさを変えずに直す": lambda repo: set_version(repo, "9" * len(VERSION)),
            "直して，時刻を戻す": lambda repo: (
                repo.write("sfk/SKILL.md", repo.read("sfk/SKILL.md").replace("の", "ノ")),
                os.utime(str(repo.path("sfk/SKILL.md")), ns=(1, os.stat(str(TOOL / "SKILL.md")).st_mtime_ns)),
            ),
            "消す": lambda repo: (repo.path("sfk/FORMAT.md").unlink(), shutil.rmtree(str(repo.path("sfk/internal/vendor")))),
            "権限を変える": lambda repo: (repo.path("sfk/__main__.py").chmod(0o600), repo.path("sfk/internal").chmod(0o700)),
            "リンクに置き換える": lambda repo: (
                repo.write("外/物.md", "外の物\n"),
                repo.path("sfk/TEMPLATE.md").unlink(),
                repo.path("sfk/TEMPLATE.md").symlink_to(repo.path("外/物.md")),
                shutil.rmtree(str(repo.path("sfk/tests"))),
                repo.path("sfk/tests").symlink_to(repo.path("外"), target_is_directory=True),
            ),
            "ファイルとフォルダを入れ替える": lambda repo: (
                repo.path("sfk/VERIFYING.md").unlink(),
                repo.write("sfk/VERIFYING.md/物.txt", "x"),
                shutil.rmtree(str(repo.path("sfk/internal/core"))),
                repo.write("sfk/internal/core", "x"),
            ),
            "道具のフォルダを消す": lambda repo: shutil.rmtree(str(repo.tool)),
            "道具のフォルダを作り直す": lambda repo: (shutil.rmtree(str(repo.tool)), repo.write("sfk/__main__.py", "x")),
            "何もしない": lambda repo: None,
        }
        expected = (tool_hashes(), tool_modes())
        case = unittest.TestCase()
        self.addCleanup(case.doCleanups)
        for how, change in changes.items():
            with self.subTest(how=how):
                # 同時に 2 つ借りる（配布元と，道具を置いたリポジトリ）．どちらの写しを次に借りても，同じである
                for repo in (Repo(case), Repo(case)):
                    change(repo)
                case.doCleanups()
                for repo in (Repo(case), Repo(case)):
                    self.assertEqual(({k[4:]: v for k, v in repo.hashes("sfk").items()}, modes_of(repo.tool)), expected)
                    self.assertEqual(repo.files(), repo.files("sfk"))
                case.doCleanups()

    def test_道具を打っても_Python_のキャッシュは書かれない(self):
        repo = Repo(self)
        before = repo.hashes()
        for process in (False, True):
            repo.run("--help", process=process)
            repo.run("--version", "--json", process=process)
            repo.run("nosuch", process=process)
            self.assertEqual(repo.hashes(), before)

    def test_標準出力が_JSON_1_つでなければ_json_は失敗にする(self):
        repo = Repo(self)
        run = repo.run("--help")
        with self.assertRaises(AssertionError):
            run.json
        self.assertEqual(repo.run("--version", "--json").json["version"], VERSION)


def skipped(name, top):
    """道具を写す時に除く物か：Python のキャッシュと，1 段目の出力と目録"""
    return name == "__pycache__" or name.endswith(".pyc") or (top and name in ("out", "manifest.json"))


def tool_hashes():
    """試す道具（`TOOL`）の，写される全てのファイルの，`sfk/` からの相対の経路 → 中身の SHA-256．補助を通さずに作る"""
    found = {}
    for folder, dirs, names in os.walk(str(TOOL)):
        top = Path(folder) == TOOL
        dirs[:] = [d for d in dirs if not skipped(d, top)]
        for name in names:
            if not skipped(name, top):
                file = Path(folder) / name
                found[file.relative_to(TOOL).as_posix()] = hashlib.sha256(file.read_bytes()).hexdigest()
    return found


def tool_modes():
    """試す道具の，写される全てのフォルダとファイル（`sfk/` からの相対）の，権限"""
    found = {}
    for folder, dirs, names in os.walk(str(TOOL)):
        top = Path(folder) == TOOL
        dirs[:] = [d for d in dirs if not skipped(d, top)]
        for name in dirs + [name for name in names if not skipped(name, top)]:
            file = Path(folder) / name
            found[file.relative_to(TOOL).as_posix()] = stat.S_IMODE(os.stat(str(file)).st_mode)
    return found


def modes_of(top):
    """`top` の下の全てのフォルダとファイル（`top` からの相対）の，権限．リンクは辿らない"""
    found = {}
    for folder, dirs, names in os.walk(str(top)):
        for name in dirs + names:
            file = Path(folder) / name
            found[file.relative_to(top).as_posix()] = stat.S_IMODE(os.lstat(str(file)).st_mode)
    return found


def state():
    """道具を呼ぶ事で変わり得る，この process の状態"""
    return {
        "打つ場所": os.getcwd(),
        "引数": list(sys.argv),
        "部品を探す所": list(sys.path),
        "部品の探し方": list(sys.meta_path),
        "環境変数": dict(os.environ),
        "標準出力": sys.stdout,
        "標準エラー": sys.stderr,
        "__main__": sys.modules["__main__"],
        "キャッシュを書かない指定": sys.dont_write_bytecode,
        "警告の扱い": list(warnings.filters),
    }


def loaded_from(folder):
    """この process が読み込んでいる部品のうち，`folder` の下のファイルから読んだ物の名前"""
    found = []
    for name, part in list(sys.modules.items()):
        file = getattr(part, "__file__", None)
        if file and Path(folder) in Path(os.path.realpath(file)).parents:
            found.append(name)
    return sorted(found)


SCRIPTS = {
    "終了コードを決めて終わる": "import sys\nprint('出力')\nsys.stderr.write('誤り\\n')\nsys.exit(3)\n",
    "終了コードを決めずに終わる": "print('出力')\n",
    "文を渡して終わる": "import sys\nsys.exit('止まった')\n",
    "捕まえていない例外": "print('途中まで')\nraise RuntimeError('壊れた')\n",
    "警告": (
        "import json, warnings\n"
        "warnings.warn('古い書き方', DeprecationWarning)\n"
        "warnings.warn('利用者への警告')\n"
        "json.loads('1', encoding='utf-8') if False else None\n"
        "exec(compile('import warnings\\nwarnings.warn(\"部品の中の古い書き方\", DeprecationWarning)', '部品.py', 'exec'), {'__name__': '部品'})\n"
    ),
}


class 同じ_process_の中で呼ぶ(unittest.TestCase):
    """道具は，既定では，テストと同じ process の中で呼ぶ．別の process で打った時と，見える物が同じである"""

    ARGVS = (["--version"], ["--help"], ["check", "--json"], ["check"], ["nosuch"], ["check", "--nosuch", "--json"])

    def test_別の_process_で打った時と_同じ終了コードと出力と書かれたファイルになる(self):
        repo = Repo(self)
        repo.write("modules/甲/甲.md", "# 甲\n")
        for argv, cwd in [(argv, None) for argv in self.ARGVS] + [(["check", "--json"], "modules/甲")]:
            with self.subTest(argv=argv, cwd=cwd):
                shutil.rmtree(str(repo.path("sfk/out")), ignore_errors=True)
                there = repo.run(*argv, cwd=cwd, process=True)
                written = repo.hashes()
                shutil.rmtree(str(repo.path("sfk/out")), ignore_errors=True)
                here = repo.run(*argv, cwd=cwd)
                self.assertEqual((here.code, here.stdout, here.stderr), (there.code, there.stdout, there.stderr))
                self.assertEqual(here.argv, there.argv)
                self.assertEqual(repo.hashes(), written)

    def test_道具でないスクリプトも_別の_process_で打った時と同じに終わる(self):
        repo = Repo(self, tool=False)
        for how, text in SCRIPTS.items():
            with self.subTest(how=how):
                script = repo.write("試し.py", text)
                here = run_cli(script, ["引数"], cwd=repo.root)
                there = run_cli(script, ["引数"], cwd=repo.root, process=True)
                self.assertEqual((here.code, here.stdout, here.stderr), (there.code, there.stdout, there.stderr), here)

    def test_呼んだ後に_process_の状態は元のまま(self):
        repo = Repo(self)
        repo.write("modules/甲/甲.md", "# 甲\n")
        repo.write("sfk.toml", 'title = "題"\n')
        before = state()
        for argv in self.ARGVS + (["graph", "--json"], ["config", "--json"]):
            repo.run(*argv, cwd="modules/甲")
        run_cli(repo.write("試し.py", SCRIPTS["捕まえていない例外"]), [], cwd=repo.root)
        self.assertEqual(state(), before)
        self.assertEqual(loaded_from(repo.root), [])

    def test_道具の外の部品は_呼ぶ間_見えない(self):
        # 別の process で打った道具からは，テストの補助も，テストを打った場所の物も読めない
        repo = Repo(self, tool=False)
        script = repo.write("試し.py", "import support\n")
        here, there = run_cli(script, [], cwd=repo.root), run_cli(script, [], cwd=repo.root, process=True)
        self.assertEqual((here.code, there.code), (1, 1), here)
        self.assertEqual(here.stderr.splitlines()[-1:], there.stderr.splitlines()[-1:], here)

    def test_中身の違う道具を続けて呼んでも_前に読んだ部品が残らない(self):
        old, new = Repo(self), Repo(self)
        for repo in (old, new):
            repo.write("modules/甲/甲.md", "# 甲\n")
        set_version(old, "0.9.0")
        self.assertEqual([repo.run("--version").stdout for repo in (old, new, old)], ["0.9.0\n", VERSION + "\n", "0.9.0\n"])
        # 同じ置き場の道具を書き換えた時も，書き換えた後の中身で動く
        set_version(new, "99.0.0")
        self.assertEqual(new.run("--version").stdout, "99.0.0\n")
        new.write("sfk/internal/commands/check.py", 'raise RuntimeError("壊れた部品")\n')
        # 壊した部品は，壊した道具でだけ読まれる（終了コード 1 は，モジュールの誤り．道具は動いている）
        self.assertEqual((new.run("check", "--json").code, old.run("check", "--json").code), (2, 1))

    def test_環境変数を渡した時と_process_を指した時は_別の_process_で打つ(self):
        repo = Repo(self)
        script = repo.write("試し.py", "import os\nprint(os.getpid(), os.environ.get('SFK_試し'))\n")
        here = run_cli(script, [], cwd=repo.root).stdout.split()
        self.assertEqual(here, [str(os.getpid()), "None"])
        for how in ({"env": {"SFK_試し": "値"}}, {"process": True}):
            with self.subTest(how=sorted(how)):
                pid, value = run_cli(script, [], cwd=repo.root, **how).stdout.split()
                self.assertNotEqual(pid, str(os.getpid()))
                self.assertEqual(value, how.get("env", {}).get("SFK_試し", "None"))


if __name__ == "__main__":
    unittest.main()
