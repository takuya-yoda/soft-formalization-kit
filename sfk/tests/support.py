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
- `repo.run(引数…, cwd=…, env=…, process=…)`：リポジトリの中の道具を打ち，`Run` を返す
- `repo.files(下)` `repo.hashes(下)`：在るファイルの一覧と，ファイルごとのハッシュ．
  打つ前後の `hashes` を比べれば，何が書かれ，何が変わらなかったかを確かめられる
- `run_cli(sfk の経路, 引数の一覧, …)`：リポジトリの外に在る道具（配布元など）を打つ
- `distribution(case)` `build_manifest(repo)` `set_version(repo, 版)`：配布元を作る（導入・更新・削除のテスト）
- `VERSION`：試す道具の版．道具の版の行から読む．テストは，版の番号を直に書かずに，これを引く
- `Run`：`code`（終了コード），`stdout`，`stderr`，`json`（標準出力を JSON として読んだ物）
- `ask_node(Node の経路, 仲立ち, 仕事)`：頁の JavaScript のテストが，Node の仲立ちに仕事を渡す

速く打つ為の仕組み（テストの全体を，直すたびに打てる様に）．どれも，テストから見える物を変えない

- 道具は，既定では，別の process を起こさずに，テストと同じ process の中で呼ぶ（下の「道具を，この process の
  中で呼ぶ」）．入口そのものを確かめるテストは `repo.run(…, process=True)` で，環境変数を変えて打つテストは
  `repo.run(…, env={…})` で，別の process で打つ．`python3 -m sfk` の形（`run_cli("-m", ["sfk", …])`）も，
  別の process で打つ
- 道具の写しは，テストごとに作らずに，テストの後に，写した時の姿に戻して，次のテストに回す（下の「道具の写しを，
  テストの間で使い回す」）．前のテストが道具の写しに何をしても，次のテストの `sfk/` は，試す道具と同じ中身で始まる
- 配布元の目録は，最初の 1 度だけ道具に作らせて，後は同じ中身を書く．Node は，1 度だけ起こして使い回す

決まり

- テストは一時フォルダの外に何も書かない．ファイルは `Repo` の中にだけ作る
- `Repo` は，テスト（`case`）ごとに作る．組（クラス）で 1 度だけ作って，テストの間で使い回さない
- 道具は，テストを走らせているのと同じ `python3` で打つ．古い版での確認は，
  その版の `python3` でテストごと打ち直す
- 道具を打つ時は，Python にキャッシュ（`__pycache__`）を書かせない．書かれたファイルの
  一覧に，道具が書いた物だけが並ぶようにする為である．キャッシュを書かせたい時は
  `repo.run(…, env={"PYTHONDONTWRITEBYTECODE": ""})`（別の process で打たれる）
- テストの間で，process の状態（読み込んだ部品，`sys.path`，`sys.argv`，打つ場所，環境変数，標準出力）を
  持ち越さない．道具を呼ぶ所は，呼んだ後に元に戻す．テストの側でも，変えた物は `addCleanup` で戻す
"""
import atexit
import builtins
import collections
import hashlib
import importlib.machinery
import io
import json
import linecache
import locale
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import traceback
import types
import warnings
from pathlib import Path

# 試す道具（`sfk/`）．このファイルは `sfk/tests/` に在る
TOOL = Path(__file__).resolve().parents[1]


def _copied(name, top):
    """試す道具の中の `name` を，写すか．Python のキャッシュは写さない．`top`（`sfk/` の 1 段目）では，出力と
    目録も写さない：目録は，導入済みの所や窓口でテストを打つ時にだけ在る．写すと，束で打つ時と前提が変わる
    （目録が要るテストは `distribution` で作る）"""
    return not (name == "__pycache__" or name.endswith(".pyc") or (top and name in ("out", "manifest.json")))


# 道具の版が書かれている所（`sfk/` からの相対の経路と，行の形）．知っているのは，ここだけである
_VERSION_FILE = "internal/core/common.py"
_VERSION_LINE = re.compile(r'(?m)^VERSION = "([^"]*)"')


def _version_of(tool):
    """道具（`sfk/`）の版を，版の行から読む．行が 1 つでなければ，テストを失敗にする"""
    found = _VERSION_LINE.findall((Path(tool) / _VERSION_FILE).read_bytes().decode("utf-8"))
    if len(found) != 1:
        raise AssertionError("道具の版の行が見つからない")
    return found[0]


# 試す道具の版．テストの中に，版の番号を直に書かない（版を上げる時に直す所を，道具の版の行の 1 か所にする為）．
# 道具が言う版（`--version`，`--json` の共通の欄，目録）は，これと比べる
VERSION = _version_of(TOOL)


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


def run_cli(sfk, args, cwd=None, env=None, process=False):
    """`python3 <sfk> <引数…>` を `cwd` で打つ．`sfk` は，打つ時に書く通りの経路

    既定では，この process の中で呼ぶ（`_call`）．`process=True` か，`env`（足す環境変数）を渡した時と，
    `python3 -m <名前>` の形（`sfk` が `-m`）は，別の process で打つ
    """
    argv = ["python3", str(sfk)] + [str(a) for a in args]
    if process or env is not None or str(sfk) == "-m":
        return Run(argv, *_spawn(argv[1:], cwd, env))
    return Run(argv, *_call(argv[1:], cwd))


def _child_env(env=None):
    """別の process に渡す環境変数．Python にキャッシュを書かせない"""
    full_env = dict(os.environ)
    full_env["PYTHONDONTWRITEBYTECODE"] = "1"
    full_env.update(env or {})
    return full_env


def _spawn(argv, cwd, env):
    """`python3 <argv…>` を，別の process で打つ．終了コード，標準出力，標準エラーを返す"""
    done = subprocess.run(
        [sys.executable] + argv,
        cwd=None if cwd is None else str(cwd),
        env=_child_env(env),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
    )
    return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")


# ---- 道具を，この process の中で呼ぶ ----
#
# 別の process で `python3 <経路> <引数…>` と打った時と，外から見える物（終了コード，標準出力，標準エラー，
# 書かれたファイル）が同じになる様に，process の状態を，呼ぶ間だけ入れ替えて，呼んだ後に戻す
#
# - 打つ場所，引数（`sys.argv`），標準出力と標準エラー（bytes で受けて，UTF-8 で読む）
# - 部品を探す所（`sys.path`）：起こしたばかりの `python3` と同じ並びにする．テストのフォルダと，
#   テストを打った場所は入らない
# - 読み込んだ部品（`sys.modules`）：起こしたばかりの `python3` が探す所の外から読んだ部品（テスト，テストの補助）
#   は，呼ぶ間は隠す．呼ぶ間に，その外から読まれた部品（打った物の部品）は，呼んだ後に捨てる（次に呼ぶ時は，
#   その時のファイルから読み直す）
# - Python のキャッシュ（`__pycache__`）は書かせない．警告の扱いは，起こしたばかりの `python3` と同じにする
#
# 標準ライブラリの部品は，この process が読み込んだ物を，そのまま使う（捨てない）．環境変数は入れ替えない
# （`env` を渡した時は，別の process で打つ）．起動そのもの（`python3` が入口を見付ける事，端末の文字コード，
# 本物の終了コード）は，ここを通らない：入口のテスト（`test_cli.py`）が，`process=True` で確かめる．
# 道具の中で捕まえられなかった誤りと警告の表示は，写しの経路でなく，試す道具のファイルの経路を指す（`_code`）

# 起こしたばかりの `python3` の姿：部品を探す所（`path`．打つ物の置き場を除く）と，警告の扱い（`filters`）．
# 最初に呼ぶ時に，1 度だけ尋ねる
_FRESH = {}

# この process が読み込んでいる部品のうち，起こしたばかりの `python3` でも同じ所から読まれると確かめた物（名前 → 部品）
_FRESH_PARTS = {}

# 翻訳済みのコード．鍵は，ファイルの中身のハッシュと，コードに付ける経路．試す道具と同じ中身のファイルは，
# 置き場が違っても 1 度だけ翻訳する
_CODES = {}

# 試す道具（`TOOL`）の中の `.py` の，中身のハッシュ → 経路の一覧．翻訳済みのコードに付ける名前に使う
_ORIGINALS = {}


_ASK_FRESH = """
import json, sys, warnings
shown = lambda value: getattr(value, "pattern", value)
filters = [[action, shown(message), category.__name__, shown(module), line] for action, message, category, module, line in warnings.filters]
print(json.dumps({"path": sys.path[1:], "filters": filters}))
"""


def _fresh():
    """起こしたばかりの `python3` の，部品を探す所と，警告の扱い"""
    if not _FRESH:
        done = subprocess.run([sys.executable, "-c", _ASK_FRESH], env=_child_env(), stdout=subprocess.PIPE, check=True)
        _FRESH.update(json.loads(done.stdout.decode("utf-8")))
    return _FRESH


def _fresh_warnings():
    """警告の扱いを，起こしたばかりの `python3` と同じにする（`warnings.catch_warnings()` の中で呼ぶ）．
    テストを打つ時は，全ての警告が出る様に変えられている．道具の中の警告が，別の process で打った時にだけ
    出ない，という食い違いを作らない"""
    warnings.resetwarnings()
    for action, message, category, module, line in reversed(_fresh()["filters"]):
        warnings.filterwarnings(action, message or "", getattr(builtins, category), module or "", line)


def _is_fresh(part, fresh):
    """部品 `part` が，起こしたばかりの `python3` でも，同じ所から読まれる物か（組み込みの物と，標準ライブラリなど）"""
    file, folders = getattr(part, "__file__", None), getattr(part, "__path__", None) or ()
    return (file is None or file.startswith(fresh)) and all(str(folder).startswith(fresh) for folder in folders)


def _code(path):
    """`path` の Python のファイルを翻訳したコードを返す．同じ中身は，翻訳し直さない

    一時フォルダの写しは，テストの後に消える．中身が，試す道具の同じ名前のファイルと同じ時は，コードに，
    試す道具の方の経路を付ける（道具の中で誤りが起きた時に，表示が，消えた写しではなく，元のファイルを指す）
    """
    digest, named = _digest(os.path.normpath(str(path))), str(path)
    if not _ORIGINALS:
        for file in sorted(TOOL.rglob("*.py")):
            _ORIGINALS.setdefault(hashlib.sha256(file.read_bytes()).hexdigest(), []).append(file)
    for original in _ORIGINALS.get(digest, ()):
        if named.endswith(os.sep + str(original.relative_to(TOOL))):
            named = str(original)
            break
    if (digest, named) not in _CODES:
        data = Path(path).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise AssertionError("読む間に，ファイルが書き換わった：{}".format(path))
        _CODES[digest, named] = compile(data, named, "exec", dont_inherit=True)
    return _CODES[digest, named]


class _Loader(importlib.machinery.SourceFileLoader):
    """打った物の部品を，ファイルから読む．Python のキャッシュは読まず，書かない"""

    def get_code(self, fullname):
        return _code(self.get_filename(fullname))


class _Finder:
    """呼ぶ間だけ `sys.meta_path` の先頭に置く：打った物の部品（`fresh` の外で見付かる物）を，`_Loader` で読ませる"""

    def __init__(self, fresh):
        self.fresh = fresh

    def find_spec(self, name, path=None, target=None):
        if path is None and (
            importlib.machinery.BuiltinImporter.find_spec(name) or importlib.machinery.FrozenImporter.find_spec(name)
        ):
            return None  # 組み込みの部品は，同じ名前のファイルより先に読まれる
        spec = importlib.machinery.PathFinder.find_spec(name, path, target)
        if spec is None or not spec.has_location or spec.origin.startswith(self.fresh):
            return None
        if type(spec.loader) is importlib.machinery.SourceFileLoader:
            spec.loader = _Loader(spec.loader.name, spec.loader.path)
        return spec


def _pipe(errors):
    """標準出力・標準エラーの代わり．別の process の物と同じく，bytes を溜め，文字コードを入口が決め直せる"""
    return io.TextIOWrapper(io.BytesIO(), encoding=locale.getpreferredencoding(False), errors=errors)


def _call(argv, cwd):
    """`python3 <argv…>` を，この process の中で呼ぶ．終了コード，標準出力，標準エラーを返す"""
    where = os.getcwd() if cwd is None else os.path.abspath(str(cwd))
    target = os.path.join(where, argv[0])
    if os.path.isdir(target):
        folder, script = target, os.path.join(target, "__main__.py")
    else:
        folder, script = os.path.realpath(os.path.dirname(target)), target
    if not os.path.isfile(script):
        return _spawn(argv, cwd, None)  # 打てない物を打った時の文と終了コードは，`python3` に任せる

    path = _fresh()["path"]
    fresh = tuple(entry.rstrip(os.sep) + os.sep for entry in path if entry)
    saved = {
        "cwd": os.getcwd(), "argv": sys.argv, "path": list(sys.path), "meta_path": list(sys.meta_path),
        "stdout": sys.stdout, "stderr": sys.stderr, "dont_write_bytecode": sys.dont_write_bytecode,
        "modules": dict(sys.modules), "finders": set(sys.path_importer_cache),
    }
    # 起こしたばかりの `python3` からは読めない部品（テスト，テストの補助）は，呼ぶ間は隠す
    hidden = []
    for name, part in saved["modules"].items():
        if _FRESH_PARTS.get(name) is not part:
            if _is_fresh(part, fresh):
                _FRESH_PARTS[name] = part
            else:
                hidden.append(name)

    main = types.ModuleType("__main__")
    main.__dict__.update(__file__=script, __builtins__=builtins, __package__="" if folder == target else None)
    out, err = _pipe("strict"), _pipe("backslashreplace")
    code = 0
    try:
        os.chdir(where)
        sys.argv = list(argv)
        sys.path[:] = [folder] + path
        sys.meta_path.insert(0, _Finder(fresh))
        sys.stdout, sys.stderr = out, err
        sys.dont_write_bytecode = True
        for name in hidden:
            del sys.modules[name]
        sys.modules["__main__"] = main
        linecache.clearcache()  # 誤りと警告の表示に出す行を，前に読んだ時の中身から出さない
        with warnings.catch_warnings():
            _fresh_warnings()
            try:
                exec(_code(script), main.__dict__)
            except SystemExit as stop:
                if isinstance(stop.code, int):
                    code = stop.code
                elif stop.code is not None:
                    err.write("{}\n".format(stop.code))
                    code = 1
            except Exception as error:
                # 捕まえられなかった例外は，`python3` と同じく，標準エラーに出して，終了コード 1．
                # 表示から，この補助の行（`exec` と，その中）を除く
                trace = error.__traceback__.tb_next
                while trace is not None and trace.tb_frame.f_code.co_filename == __file__:
                    trace = trace.tb_next
                traceback.print_exception(type(error), error, trace)
                code = 1
    finally:
        # 呼ぶ間に読まれた部品のうち，打った物の部品を捨てる．標準ライブラリの部品は残す
        for name, part in list(sys.modules.items()):
            if saved["modules"].get(name) is not part and not _is_fresh(part, fresh):
                del sys.modules[name]
        for name in ["__main__"] + hidden:
            sys.modules[name] = saved["modules"][name]
        for entry in set(sys.path_importer_cache) - saved["finders"]:
            if not entry.startswith(fresh):
                del sys.path_importer_cache[entry]
        sys.dont_write_bytecode = saved["dont_write_bytecode"]
        sys.stdout, sys.stderr = saved["stdout"], saved["stderr"]
        sys.meta_path[:] = saved["meta_path"]
        sys.path[:] = saved["path"]
        sys.argv = saved["argv"]
        os.chdir(saved["cwd"])
    out.flush()
    err.flush()
    return code, out.buffer.getvalue().decode("utf-8"), err.buffer.getvalue().decode("utf-8")


# ---- 道具の写しを，テストの間で使い回す ----
#
# `Repo(case)` は，試す道具の写しを，リポジトリの `sfk/` に持つ．写しは，テストごとに作らずに，テストの後に
# 写した時の姿に戻して，次のテストに回す（写す事と消す事に時間が掛かる．写したばかりのファイルを最初に読む
# 所は，ウイルス対策が常駐する機器で，特に遅い）．どのテストから見ても，`sfk/` は，試す道具と同じ中身で始まる
#
# - 姿（`_look`）：ファイルは，種類と権限，inode，大きさ，中身を変えた時刻（mtime），中身か属性を変えた時刻
#   （ctime）．フォルダは，大きさの他の同じ物．ctime は，中身・権限・名前のどれを変えても進み，利用者の側からは
#   戻せない．フォルダの時刻は，中の物を足す・消す・名前を変えると進む．だから，姿が同じなら，ファイルの中身も，
#   フォルダの中の並びも，同じである
# - 戻し方（`_Copy.restore`）：姿が変わったフォルダから，テストが足した物（出力，目録，Python のキャッシュ，他）を消し，
#   姿が変わったファイルを，試す道具から写し直す
# - ファイルシステムの時刻が粗い所でも，同じ時刻のうちの書き換えを見逃さない様に，姿を覚える時は，
#   ファイルシステムの時刻が，その ctime より先に進んでいる事を確かめる（`_Shelf.past`．進んでいなければ，待つか，覚えない）
# - 姿が同じファイルは，中身のハッシュも（`_digest`），翻訳したコードも（`_code`），読み直さずに，覚えた物を使う．
#   道具の写しの他のファイル（導入先に置かれた道具など）のハッシュも，同じ決まりで覚える
# - ctime の意味が違う所（POSIX でない所）では，使い回さず（テストごとに写して，消す），何も覚えない

_REUSES = os.name == "posix"

# 試す道具の，写す物の並び．`sfk/` からの相対のフォルダ（`""` は `sfk/` そのもの）→（下のフォルダの名前，ファイルの名前）
_LAYOUT = {}

_IDLE = []  # 貸していない写し
_LENT = {}  # 貸している写し．置き場（リポジトリの `sfk/` の絶対の経路）→ 写し
_SEEN = {}  # 道具の写しの他のファイルの，絶対の経路 →（姿，中身の SHA-256）

# ファイルかフォルダの姿．フォルダは，大きさ（`size`）を見ない（`None`）
_Look = collections.namedtuple("_Look", "mode inode size mtime ctime")


def _look(path):
    """ファイルかフォルダの姿．無ければ `None`"""
    try:
        found = os.lstat(path)
    except OSError:
        return None
    size = None if stat.S_ISDIR(found.st_mode) else found.st_size
    return _Look(found.st_mode, found.st_ino, size, found.st_mtime_ns, found.st_ctime_ns)


class _Shelf:
    """貸していない写しの置き場（一時フォルダ．process が終わる時に消す）と，そこで確かめた，ファイルシステムの時刻"""

    def __init__(self):
        self._folder = None  # 最初に使う時に作る
        self._clock = 0  # 最後に確かめた，ファイルシステムの時刻

    def folder(self):
        if self._folder is None:
            self._folder = tempfile.mkdtemp(prefix="sfk-test-tool-")
            atexit.register(shutil.rmtree, self._folder, True)
        return self._folder

    def past(self, ctime):
        """ファイルシステムの時刻が，`ctime` より先に進んでいるか．進んでいれば，この後の書き換えは，
        必ず `ctime` より新しい ctime を持つ"""
        if ctime >= self._clock:
            probe = os.path.join(self.folder(), "時刻")
            with open(probe, "wb"):
                pass
            self._clock = os.lstat(probe).st_ctime_ns
            os.unlink(probe)
        return ctime < self._clock


_SHELF = _Shelf()


def _layout():
    if not _LAYOUT:
        for folder, dirs, names in os.walk(str(TOOL)):
            top = Path(folder) == TOOL
            dirs[:] = sorted(d for d in dirs if _copied(d, top))
            relative = "" if top else os.path.relpath(folder, str(TOOL))
            _LAYOUT[relative] = (list(dirs), sorted(name for name in names if _copied(name, top)))
    return _LAYOUT


def _remove(path):
    """ファイルか，リンクか，フォルダ（中身ごと）を消す"""
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path)
    else:
        os.unlink(path)


def _copy_file(source, target):
    """ファイルを，中身と権限だけ写す．時刻は写さない：書いた後に時刻を変えたファイルは，ウイルス対策が常駐する
    機器で，最初に読む時に待たされる"""
    shutil.copyfile(source, target)
    mode = stat.S_IMODE(os.stat(source).st_mode)
    if stat.S_IMODE(os.stat(target).st_mode) != mode:
        os.chmod(target, mode)


def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class _Copy:
    """道具の写し 1 つ．写した時の姿を覚えていて，その姿に戻せる"""

    def __init__(self, folder):
        self.folder = folder  # 今の置き場
        self._looks = {}  # 写しの中の経路（フォルダは，末尾に区切り）→ 写した時の姿
        self._digests = {}  # 写しの中のファイルの経路 → 中身の SHA-256（写した時の姿のままの物だけ）

    def restore(self):
        """写しを，試す道具と同じ中身にする．写した時の姿のままの物には，触れない．姿を覚え直した時は，
        ファイルシステムの時刻が，覚え直した姿の ctime より先に進むまで待つ"""
        touched = self._restore("")
        if touched:
            newest = max(self._looks[inside].ctime for inside in touched)
            while not _SHELF.past(newest):
                time.sleep(0.001)

    def _restore(self, relative):
        """写しの中のフォルダ `relative` を，試す道具と同じ中身にする．姿を覚え直した物の経路の一覧を返す"""
        source, folder = os.path.join(str(TOOL), relative), os.path.join(self.folder, relative)
        dirs, names = _layout()[relative]
        # 写しそのもの（`relative` が空）の姿は，覚えない：置き場を移すたびに，時刻が変わる
        key, look = relative + os.sep, _look(folder)
        changed = look is None or look != self._looks.get(key)
        if changed:
            if look is not None and not stat.S_ISDIR(look.mode):  # ファイルかリンクに置き換わっている
                os.unlink(folder)
                look = None
            if look is None:
                os.mkdir(folder)
            shutil.copystat(source, folder)
            for name in set(os.listdir(folder)) - set(dirs) - set(names):
                _remove(os.path.join(folder, name))
        touched = []
        for name in names:
            inside, path = os.path.join(relative, name), os.path.join(folder, name)
            look = _look(path)
            if look is None or look != self._looks.get(inside):
                if look is not None:
                    _remove(path)
                _copy_file(os.path.join(source, name), path)
                self._looks[inside] = _look(path)
                self._digests.pop(inside, None)
                touched.append(inside)
        for name in dirs:
            touched += self._restore(os.path.join(relative, name))
        if relative and (changed or touched):
            self._looks[key] = _look(folder)
            touched.append(key)
        return touched

    def move(self, folder):
        """写しを，`folder`（無いか，空のフォルダ）に移す"""
        os.rename(self.folder, folder)
        self.folder = folder

    def holds(self, path):
        """絶対の経路 `path` が，この写しの中か"""
        return path.startswith(self.folder + os.sep)

    def digest(self, path, look):
        """写しの中のファイル `path`（今の姿は `look`）の，中身の SHA-256．写した時の姿のままの物は，
        読み直さない．姿が変わっている物は，ここでは答えない（`None`）"""
        inside = path[len(self.folder) + 1 :]
        if not _REUSES or look is None or self._looks.get(inside) != look:
            return None
        if inside not in self._digests:
            self._digests[inside] = _sha256(path)
        return self._digests[inside]


def _lend(target):
    """道具の写しを，`target`（リポジトリの `sfk/`）に置いて，貸す"""
    if _IDLE:
        copy = _IDLE.pop()
    else:
        copy = _Copy(tempfile.mkdtemp(dir=_SHELF.folder()))
        copy.restore()
    copy.move(str(target))
    _LENT[copy.folder] = copy
    return copy


def _take_back(copy):
    """貸した写しを，写した時の姿に戻して，次に貸す時の為に取って置く．戻せない時は，捨てる（リポジトリと共に消える）"""
    del _LENT[copy.folder]
    if not _REUSES or os.path.islink(copy.folder) or not os.path.isdir(copy.folder):
        return
    try:
        copy.restore()
        copy.move(tempfile.mkdtemp(dir=_SHELF.folder()))
    except OSError:
        return
    _IDLE.append(copy)


def _digest(path):
    """ファイルの中身の SHA-256（16 進）．覚えた時の姿のままのファイルは，読み直さない"""
    look = _look(path)
    for copy in _LENT.values():
        if copy.holds(path):
            digest = copy.digest(path, look)
            if digest is not None:
                return digest
            break
    seen = _SEEN.get(path)
    if seen is not None and seen[0] == look:
        return seen[1]
    digest = _sha256(path)
    # リンクは，指す先の中身が，リンクの姿を変えずに変わるので，覚えない
    if _REUSES and look is not None and stat.S_ISREG(look.mode) and _SHELF.past(look.ctime):
        if len(_SEEN) >= 4096:
            _SEEN.clear()
        _SEEN[path] = (look, digest)
    return digest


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
            # 後に足した片付けが，先に走る：写しを返してから，一時フォルダを消す
            case.addCleanup(_take_back, _lend(self.tool))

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

    def _walk(self, under):
        """`under` の下の全てのファイルの，（根からの相対の経路，絶対の経路）"""
        top, start = str(self.path(under) if under else self.root), len(str(self.root)) + 1
        for folder, _dirs, names in os.walk(top):
            for name in names:
                file = os.path.join(folder, name)
                yield file[start:].replace(os.sep, "/"), file

    def hashes(self, under=""):
        """`under`（根からの相対．省けば根）の下の全てのファイルについて，
        根からの相対の経路（`/` 区切り）→ 中身の SHA-256，の辞書を返す"""
        return {key: _digest(file) for key, file in self._walk(under)}

    def files(self, under=""):
        """`under` の下の全てのファイルの，根からの相対の経路を，名前順で返す．中身は読まない"""
        return sorted(key for key, _file in self._walk(under))

    def run(self, *args, cwd=None, env=None, process=False):
        """リポジトリの中の道具を打つ．`cwd` は打つ場所（根からの相対か絶対．省けば根）．
        道具は，打つ場所からの相対の経路で指す（根で打てば `python3 sfk …`）．
        `env` と `process` は `run_cli` と同じ"""
        where = self.root if cwd is None else self.path(cwd)
        sfk = os.path.relpath(str(self.tool), str(where))
        return run_cli(sfk, args, cwd=where, env=env, process=process)


# ---- 導入・更新・削除のテストが使う物 ----

# 目録（リポジトリの根からの相対の経路）
_MANIFEST = "sfk/manifest.json"

# 道具が `sfk/` の外に置く案内ファイル 2 つ（リポジトリの根からの相対の経路）
GUIDES = (
    ".claude/skills/soft-formalization/SKILL.md",
    ".agents/skills/soft-formalization/SKILL.md",
)


# 配布元に置く物：案内ファイル 2 つの中身と，試す道具の目録の中身．最初の配布元を作る時に，1 度だけ読む・作る
_DISTRIBUTED = {}


def distribution(case):
    """配布元を一時フォルダに作り，`Repo` として返す．テスト（`case`）が終わると消える

    配布元は，窓口のリポジトリを clone した物の代わりである．中身は，試す道具の写し
    （`sfk/`），その 1 つ上に在る案内ファイル 2 つの写し，それらから作った目録
    （`sfk/manifest.json`）．目録は，写しの中の `python3 sfk/internal/lifecycle/manifest.py` で作る．
    どの配布元も，この時点では同じ中身なので，目録を作るのは最初の 1 度だけで，後は，その中身を書く

        source = distribution(self)              # 配布元
        target = Repo(self, tool=False)          # 導入先（空のリポジトリ）
        run = source.run("install", target.root, "--json")
        target.run("--version")                  # 導入先に置かれた道具を打つ

    新しい版に見立てた配布元が要る時は，返った `Repo` の版を `set_version` で書き換え，
    要るならファイルも書き換えてから，`build_manifest` で目録を作り直す
    """
    repo = Repo(case)
    if not _DISTRIBUTED:
        _DISTRIBUTED.update({guide: (TOOL.parent / guide).read_bytes() for guide in GUIDES})
    for guide in GUIDES:
        repo.write(guide, _DISTRIBUTED[guide])
    if _MANIFEST not in _DISTRIBUTED:
        build_manifest(repo)
        _DISTRIBUTED[_MANIFEST] = repo.path(_MANIFEST).read_bytes()
    else:
        repo.write(_MANIFEST, _DISTRIBUTED[_MANIFEST])
    return repo


def build_manifest(repo):
    """`repo` の中の道具の目録を，今の中身から作り直す．打った結果（`Run`）を返す"""
    run = run_cli(repo.tool / "internal" / "lifecycle" / "manifest.py", [], cwd=repo.root)
    if run.code != 0:
        raise AssertionError("目録を作れなかった\n{}".format(run))
    return run


def set_version(repo, version):
    """`repo` の中の道具の版を `version` に書き換える（新しい版・古い版に見立てた配布元を作る）

    目録は作り直さないので，他の書き換えも済ませた後に，`build_manifest(repo)` を打つ
    """
    path = "sfk/" + _VERSION_FILE
    text, count = _VERSION_LINE.subn('VERSION = "{}"'.format(version), repo.read(path))
    if count != 1:
        raise AssertionError("道具の版の行が見つからない")
    repo.write(path, text)


# ---- 頁の JavaScript のテストが使う物 ----

_NODES = {}  # 仲立ちの経路 → 起こしたままの Node と，その標準エラーを受けるファイル


def ask_node(node, driver, request):
    """Node の仲立ち（`driver`．`page_render_driver.js` など）に，仕事を 1 つ渡して，答えを受け取る

    `node` は Node の経路，`request` は JSON にできる値．Node は，仲立ちごとに，最初に 1 度だけ起こして，
    テストの全体が終わるまで使い回す（起こすたびに 0.1 秒ほど掛かる）．仲立ちは，仕事ごとに，頁の JavaScript を
    読み直すので，前の仕事は，後の仕事に響かない．仲立ちが止まった時は，テストを失敗にする
    """
    key = str(driver)
    if key not in _NODES or _NODES[key][0].poll() is not None:
        errors = tempfile.TemporaryFile()
        worker = subprocess.Popen([str(node), key], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors)
        _NODES[key] = (worker, errors)
        atexit.register(_stop_node, worker, errors)
    worker, errors = _NODES[key]
    worker.stdin.write(json.dumps(request).encode("utf-8") + b"\n")
    worker.stdin.flush()
    line = worker.stdout.readline()
    reply = json.loads(line.decode("utf-8")) if line else {"error": "Node が，答えを返さずに終わった"}
    if "error" in reply:
        errors.seek(0)
        raise AssertionError("Node の仲立ちが止まった：{}\n{}\n{}".format(key, reply["error"], errors.read().decode("utf-8")))
    return reply["result"]


def _stop_node(worker, errors):
    """起こしたままの Node を終わらせる（標準入力を閉じると，仲立ちは終わる）"""
    worker.stdin.close()
    try:
        worker.wait(timeout=10)
    except subprocess.TimeoutExpired:
        worker.kill()
        worker.wait()
    worker.stdout.close()
    errors.close()
