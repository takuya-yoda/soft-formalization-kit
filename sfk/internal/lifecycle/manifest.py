"""目録：道具の物の全てを，版と共に記した一覧（`sfk/manifest.json`）

道具の物は，目録に載っている経路だけである．導入・更新・削除は，目録を読んで，
写す物・比べる物・消す物を決める．このファイルは，目録を作る・読む・今の中身と比べる

目録の形（JSON）

    {
      "version": "1.1.4",                      道具の版
      "format": 1,                             書式の版
      "files": {"sfk/__main__.py": "…", …},    `sfk/` の中の各ファイルの経路 → ハッシュ
      "guides": {".claude/skills/…": "…", …}   外に置く案内ファイルの経路 → ハッシュ
    }

- 経路は，リポジトリの根（`sfk/` の 1 つ上）からの相対で，区切りは `/`
- ハッシュは，ファイルの中身の SHA-256（16 進）
- `files` に載るのは，`sfk/` の中の全てのファイルから，目録自身，既定の出力先（`sfk/out/`）の中，
  Python のキャッシュ（`__pycache__/` と `*.pyc`）を除いた物
- 書式の版と，既定の出力先は，設定の部品（`config.py`）が決める．経路が相対の経路かの判定は，
  出力の部品（`output.py`）の物を使う

目録を作る

目録を作るのは，配布元を組み立てる時だけである（窓口の組み立てと，導入のテスト）．
サブコマンドではなく，このファイルを直に打つ．このファイルが在る `sfk/internal/lifecycle/` の 2 つ上の `sfk/` と，
その 1 つ上の案内ファイル 2 つから，目録を作って `sfk/manifest.json` に書く

    python3 sfk/internal/lifecycle/manifest.py   （配布元の根で．どの階層から打っても同じ）

Python から呼ぶ時は，`sfk/internal/` を import の起点に足してから，`from lifecycle import manifest` で読んで
`manifest.write(<配布元の根>)`

導入済みのリポジトリでは打たない．打つと，直したファイルが「直していない物」として
目録に載り，次の更新で，問われずに新しい版に差し替えられる
"""
import hashlib
import json
import os
import sys
from pathlib import Path

if __name__ == "__main__":
    # 直に打たれた時は，Python が，このファイルの置き場（`sfk/internal/lifecycle/`）を読む起点にする．
    # 入口（`sfk/__main__.py`）と同じく，内部の置き場（`sfk/internal/`）を，読む起点の先頭に足す
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core.common import VERSION, Stop  # noqa: E402
from core.config import DEFAULT_OUT, FORMAT  # noqa: E402
from core.output import is_inside  # noqa: E402

# 道具のフォルダと，目録の，リポジトリの根からの相対の経路
TOOL_DIR = "sfk"
MANIFEST = TOOL_DIR + "/manifest.json"

# 道具が `sfk/` の外に置く案内ファイル 2 つ（Claude Code 用と Codex 用）
GUIDES = (
    ".claude/skills/soft-formalization/SKILL.md",
    ".agents/skills/soft-formalization/SKILL.md",
)


def digest(path):
    """ファイルの中身のハッシュ（SHA-256 の 16 進）"""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _tool_files(root):
    """`sfk/` の中の，目録に載せるファイルの経路（根からの相対）を，名前順で返す"""
    tool = Path(root) / TOOL_DIR
    out = Path(root) / DEFAULT_OUT
    found = []
    for folder, dirs, names in os.walk(str(tool)):
        # 既定の出力先と Python のキャッシュには入らない
        dirs[:] = [d for d in dirs if d != "__pycache__" and Path(folder) / d != out]
        for name in names:
            relative = (Path(folder) / name).relative_to(root).as_posix()
            if relative != MANIFEST and not name.endswith(".pyc"):
                found.append(relative)
    return sorted(found)


def build(root):
    """リポジトリの根 `root` の今の中身から，目録（辞書）を作る．何も書かない"""
    root = Path(root)
    missing = [guide for guide in GUIDES if not (root / guide).is_file()]
    if missing:
        raise Stop("案内ファイルが有りません：{}．目録を作れません".format("，".join(missing)))
    return {
        "version": VERSION,
        "format": FORMAT,
        "files": {path: digest(root / path) for path in _tool_files(root)},
        "guides": {guide: digest(root / guide) for guide in GUIDES},
    }


def write(root):
    """`root` の今の中身から目録を作り，`sfk/manifest.json` に書く．作った目録を返す"""
    manifest = build(root)
    text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    (Path(root) / MANIFEST).write_bytes(text.encode("utf-8"))
    return manifest


def read(root):
    """`root` の目録を読んで返す．目録が無ければ `None`．読めない・形が違う時は止まる"""
    path = Path(root) / MANIFEST
    if not path.is_file():
        return None
    try:
        manifest = json.loads(path.read_bytes().decode("utf-8"))
        _check_shape(manifest)
    except ValueError as error:
        raise Stop("目録が壊れています：{}（{}）".format(path, error))
    return manifest


def _check_shape(manifest):
    """目録の形を確かめる．違えば `ValueError`．
    `sfk/` の中と案内ファイル 2 つの他の経路を指す目録は通さない（道具が書く・消す範囲を，ここで閉じる）"""
    if not isinstance(manifest, dict):
        raise ValueError("全体が辞書でない")
    if not isinstance(manifest.get("version"), str):
        raise ValueError("version が文字列でない")
    if not isinstance(manifest.get("format"), int):
        raise ValueError("format が整数でない")
    for field in ("files", "guides"):
        table = manifest.get(field)
        if not isinstance(table, dict):
            raise ValueError("{} が辞書でない".format(field))
        for path, value in table.items():
            if not is_inside(path):
                raise ValueError("{} の経路が，根からの相対の経路でない：{}".format(field, path))
            if not isinstance(value, str):
                raise ValueError("{} のハッシュが文字列でない：{}".format(field, path))
    for path in manifest["files"]:
        if not path.startswith(TOOL_DIR + "/") or path == MANIFEST:
            raise ValueError("files に載せられない経路：{}".format(path))
    for path in manifest["guides"]:
        if path not in GUIDES:
            raise ValueError("guides に載せられない経路：{}".format(path))


def entries(manifest):
    """目録に載った全ての経路 → ハッシュ（`files` と `guides` を合わせた辞書）"""
    found = dict(manifest["files"])
    found.update(manifest["guides"])
    return found


def differing(root, manifest):
    """目録に載った物のうち，`root` の今の中身が目録と違う物を返す

    返すのは `(中身が違う経路の一覧, ファイルが無い経路の一覧)`．どちらも名前順．
    両方が空なら，`root` の道具の物は，目録の通りである（誰も直していない）
    """
    changed, missing = [], []
    for path, expected in sorted(entries(manifest).items()):
        file = Path(root) / path
        if not file.is_file():
            missing.append(path)
        elif digest(file) != expected:
            changed.append(path)
    return changed, missing


def main():
    """直に打たれた時：このファイルが在る `sfk/internal/lifecycle/` の 2 つ上の，`sfk/` の目録を作る"""
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    root = Path(__file__).resolve().parents[3]
    try:
        manifest = write(root)
    except Stop as stop:
        sys.stderr.write("sfk: {}\n".format(stop.reason))
        return 2
    sys.stdout.write(
        "目録を作りました：{}（道具のファイル {} 個，案内ファイル {} つ）\n".format(
            root / MANIFEST, len(manifest["files"]), len(manifest["guides"])
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
