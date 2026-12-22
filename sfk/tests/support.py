"""テストの補助：一時フォルダに小さなリポジトリを作り，道具を置いて CLI を打つ

全てのテストは，この補助の上に書く．テストが見るのは CLI の外側だけである：
終了コード，標準出力（`--json` の時は JSON 1 つ），書かれたファイル．
道具の中の関数を import して直に試さない

使い方

    import unittest
    from support import Repo

    class 検査(unittest.TestCase):
        def test_誤りの無いモジュールは終了コード_0(self):
            repo = Repo(self)                         # 一時のリポジトリ．テストの後に消える
            repo.write("modules/甲/甲.md", "# 甲\\n")   # 根からの相対の経路で書く
            run = repo.run("check", "--json")         # python3 sfk check --json を根で打つ
            self.assertEqual(run.code, 0)             # 終了コード
            self.assertTrue(run.json["ok"])           # 標準出力の JSON（1 つでなければ失敗）
            self.assertIn("sfk/out/check.md", repo.files())   # 書かれたファイル

打ち方（`discover` が，このフォルダを import の起点にする）

    python3 -m unittest discover -s kit/sfk/tests     （道具を作る束の根で）
    python3 -m unittest discover -s sfk/tests         （利用者のリポジトリの根で）

補助が持つ物

- `Repo(case)`：一時のリポジトリ．`sfk/` に，試す道具（このファイルの 2 つ上のフォルダ）
  の写しが入る．`Repo(case, tool=False)` は道具を置かない空のリポジトリ（導入先など）
- `repo.root` `repo.tool`：リポジトリの根と，その中の `sfk/` の経路
- `repo.write(経路, 中身)` `repo.read(経路)`：根からの相対の経路でファイルを書く・読む
- `repo.run(引数…, cwd=…, env=…)`：リポジトリの中の道具を打ち，`Run` を返す
- `repo.files(下)` `repo.hashes(下)`：在るファイルの一覧と，ファイルごとのハッシュ．
  打つ前後の `hashes` を比べれば，何が書かれ，何が変わらなかったかを確かめられる
- `run_cli(sfk の経路, 引数の一覧, …)`：リポジトリの外に在る道具（配布元など）を打つ
- `Run`：`code`（終了コード），`stdout`，`stderr`，`json`（標準出力を JSON として読んだ物）

決まり

- テストは一時フォルダの外に何も書かない．ファイルは `Repo` の中にだけ作る
- 道具は，テストを走らせているのと同じ `python3` で打つ．古い版での確認は，
  その版の `python3` でテストごと打ち直す
- 道具を打つ時は，Python にキャッシュ（`__pycache__`）を書かせない．書かれたファイルの
  一覧に，道具が書いた物だけが並ぶようにする為である．キャッシュを書かせたい時は
  `repo.run(…, env={"PYTHONDONTWRITEBYTECODE": ""})`
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# 試す道具（`sfk/`）．このファイルは `sfk/tests/` に在る
TOOL = Path(__file__).resolve().parents[1]

# 道具を写す時に除く物：出力と Python のキャッシュ
_NOT_COPIED = shutil.ignore_patterns("__pycache__", "*.pyc")


class Run:
    """CLI を 1 度打った結果"""

    def __init__(self, argv, code, stdout, stderr):
        self.argv = argv
        self.code = code
        self.stdout = stdout
        self.stderr = stderr

    @property
    def json(self):
        """標準出力を JSON として読む．JSON 1 つだけでなければ，テストを失敗にする"""
        try:
            return json.loads(self.stdout)
        except ValueError as e:
            raise AssertionError(
                "標準出力が JSON 1 つでない（{}）\n{}".format(e, self)
            )

    def __str__(self):
        return "$ {}\n終了コード {}\n--- 標準出力\n{}\n--- 標準エラー\n{}".format(
            " ".join(self.argv), self.code, self.stdout, self.stderr
        )


def run_cli(sfk, args, cwd=None, env=None):
    """`python3 <sfk> <引数…>` を `cwd` で打つ．`sfk` は，打つ時に書く通りの経路"""
    full_env = dict(os.environ)
    full_env["PYTHONDONTWRITEBYTECODE"] = "1"
    full_env.update(env or {})
    argv = [sys.executable, str(sfk)] + [str(a) for a in args]
    done = subprocess.run(
        argv,
        cwd=None if cwd is None else str(cwd),
        env=full_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
    )
    return Run(
        ["python3", str(sfk)] + [str(a) for a in args],
        done.returncode,
        done.stdout.decode("utf-8"),
        done.stderr.decode("utf-8"),
    )


class Repo:
    """一時フォルダの中の小さなリポジトリ．テスト（`case`）が終わると，丸ごと消える"""

    def __init__(self, case, tool=True):
        top = tempfile.mkdtemp(prefix="sfk-test-")
        case.addCleanup(shutil.rmtree, top, True)
        # 道具は経路を実体に直して扱うので，比べ易いように，根も実体の経路で持つ
        self.root = Path(top).resolve() / "repo"
        self.root.mkdir()
        self.tool = self.root / "sfk"
        if tool:
            shutil.copytree(str(TOOL), str(self.tool), ignore=self._skip)

    @staticmethod
    def _skip(folder, names):
        skipped = set(_NOT_COPIED(folder, names))
        if Path(folder) == TOOL:
            # 出力と目録は写さない．目録は，導入済みの所や窓口でテストを打つ時にだけ在る．
            # 写すと，束で打つ時と前提が変わる（目録が要るテストは `distribution` で作る）
            skipped.update(name for name in ("out", "manifest.json") if name in names)
        return skipped

    def path(self, relative):
        """根からの相対の経路を，絶対の経路にする"""
        return self.root / str(relative)

    def write(self, relative, content=""):
        """ファイルを書く．途中のフォルダは作る．`content` は文字列（UTF-8 で書く）か bytes"""
        target = self.path(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_bytes(content.encode("utf-8"))
        return target

    def read(self, relative):
        """ファイルを UTF-8 の文字列として読む"""
        return self.path(relative).read_bytes().decode("utf-8")

    def hashes(self, under=""):
        """`under`（根からの相対．省けば根）の下の全てのファイルについて，
        根からの相対の経路（`/` 区切り）→ 中身の SHA-256，の辞書を返す"""
        found = {}
        top = self.path(under) if under else self.root
        for folder, _dirs, names in os.walk(str(top)):
            for name in names:
                file = Path(folder) / name
                key = file.relative_to(self.root).as_posix()
                found[key] = hashlib.sha256(file.read_bytes()).hexdigest()
        return found

    def files(self, under=""):
        """`under` の下の全てのファイルの，根からの相対の経路を，名前順で返す"""
        return sorted(self.hashes(under))

    def run(self, *args, cwd=None, env=None):
        """リポジトリの中の道具を打つ．`cwd` は打つ場所（根からの相対か絶対．省けば根）．
        道具は，打つ場所からの相対の経路で指す（根で打てば `python3 sfk …`）"""
        where = self.root if cwd is None else self.path(cwd)
        sfk = os.path.relpath(str(self.tool), str(where))
        return run_cli(sfk, args, cwd=where, env=env)


# ---- 導入・更新・削除のテストが使う物 ----

# 道具が `sfk/` の外に置く案内ファイル 2 つ（リポジトリの根からの相対の経路）
GUIDES = (
    ".claude/skills/soft-formalization/SKILL.md",
    ".agents/skills/soft-formalization/SKILL.md",
)


def distribution(case):
    """配布元を一時フォルダに作り，`Repo` として返す．テスト（`case`）が終わると消える

    配布元は，窓口のリポジトリを clone した物の代わりである．中身は，試す道具の写し
    （`sfk/`），その 1 つ上に在る案内ファイル 2 つの写し，それらから作り直した目録
    （`sfk/manifest.json`）．目録は，写しの中の `python3 sfk/manifest.py` で作る

        source = distribution(self)              # 配布元
        target = Repo(self, tool=False)          # 導入先（空のリポジトリ）
        run = source.run("install", target.root, "--json")
        target.run("--version")                  # 導入先に置かれた道具を打つ

    新しい版に見立てた配布元が要る時は，返った `Repo` の版を `set_version` で書き換え，
    要るならファイルも書き換えてから，`build_manifest` で目録を作り直す
    """
    repo = Repo(case)
    for guide in GUIDES:
        repo.write(guide, (TOOL.parent / guide).read_bytes())
    build_manifest(repo)
    return repo


def build_manifest(repo):
    """`repo` の中の道具の目録を，今の中身から作り直す．打った結果（`Run`）を返す"""
    run = run_cli(repo.tool / "manifest.py", [], cwd=repo.root)
    if run.code != 0:
        raise AssertionError("目録を作れなかった\n{}".format(run))
    return run


def set_version(repo, version):
    """`repo` の中の道具の版を `version` に書き換える（新しい版・古い版に見立てた配布元を作る）

    道具の版が書かれている所を知っているのは，ここだけである．目録は作り直さないので，
    他の書き換えも済ませた後に，`build_manifest(repo)` を打つ
    """
    text, count = re.subn(r'(?m)^VERSION = "[^"]*"', 'VERSION = "{}"'.format(version), repo.read("sfk/common.py"))
    if count != 1:
        raise AssertionError("道具の版の行が見つからない")
    repo.write("sfk/common.py", text)
