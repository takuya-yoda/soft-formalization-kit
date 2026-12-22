"""出力：道具が作った物を出力先に書く．前回書いた物の一覧を持つ

出力先（設定の `out`．既定は `sfk/out/`）に書くのは，ここだけである．入口は 2 つ

    import output

    written = output.write(cfg, {                # 出力先の，道具の物の全てを作り直す（`graph`）
        "check.md": "# 検査結果\\n…",             # 文字列は，UTF-8 で書く
        "vendor/x/x.woff2": b"…",                # bytes は，そのまま書く
        "vendor/x/x.js": Path("…/sfk/vendor/x/x.js"),   # 経路（`Path`）は，そのファイルを写す
    })
    written = output.replace(cfg, {"check.md": "# 検査結果\\n…"})   # 渡した物だけを差し替える（`check`）

`files` は「出力先からの相対の経路（区切りは `/`）→ 中身」の辞書である．返るのは，書いた経路の一覧（名前の順）

出力先は，利用者が他の物と共用してよい．その為に，道具は，前回自分が書いた物の一覧
（出力先の直下の `sfk-written.json`．中身は `{"written": ["check.md", …]}`．経路は出力先
からの相対で，区切りは `/`．一覧のファイル自身は載せない）を持つ

`write` は，1 度に，出力先に置く全ての物を受けて，次の通りに作り直す．書くファイルを増やす時は，辞書に足す

1. 前回の一覧に載っている物だけを消す．消して空になったフォルダも消す
2. 新しい一覧を書いてから，`files` の物を書く（途中で止まっても，書いた物は一覧に載っている）

`replace` は，`files` の物だけを書き直す．前回の一覧の他の物（依存図の頁など）は，消さず，一覧に載せたままにする

どちらも，一覧に無い物には，触れない．次の時は，何も消さず，何も書かずに，`Stop` を投げる（終了コード 2）

- 書く先に，一覧に無いファイルが既に在る（利用者の物かも知れないので，上書きしない）
- 一覧のファイルを読めない，出力先の外を指す経路が載っている
- 消す物か書く物が，出力ではない物（下の「守る物」）を指している
- 出力先が，モジュールの根と同じか，その中に在る（道具は，モジュールの根の下に書かない）

守る物．出力先を，リポジトリの根や道具のフォルダにすると，これらが出力先の中に入る．一覧が（手で直されて，
または壊れて）これらを指していても，道具は，出力としては消さず，書かない

- 利用者の物：モジュールの根の下，設定のファイル（`sfk.toml`），設定の `bib` のファイル
- 道具の物：目録に載った経路，目録，案内ファイル 2 つ．目録が無い所（または読めない所）では，どれが道具の物かを
  決められないので，道具のフォルダ（`sfk/`）の中の全て．ただし，出力先が `sfk/` の中に在る時の，その出力先の中は除く
  （既定の出力先 `sfk/out/` が，これである）

道具が作った出力を消すのは，ここ（作り直す時）と `uninstall`（`installer.py`）の 2 か所である．どちらも，消してよい物を
`owned(cfg, out)` の 1 か所から得る．`owned` は，出力先 `out` の一覧を読み，上の 2 つ目と 3 つ目の守りを通してから返す
（一覧のファイル自身が，守る物である時も止まる）．一覧を読む所と，経路の判定は，他の部品に写さない

- `owned(cfg, out, hint=…)`：道具が消してよい物（出力先からの相対の経路）の一覧．一覧のファイルが無ければ空
- `is_inside(経路)`：ある所の中を指す，相対の経路か（目録の経路の確かめにも使う）
- `is_users(cfg, 経路)`：道具が決して書かず，消さない所（モジュールの根の下，設定のファイル）か
- `guard(cfg, out)`：出力先 `out` について，経路が「守る物」かを答える関数を返す
- `LIST`：一覧のファイル名
"""
import json
import os
import shutil
from pathlib import Path

from common import Stop

# 前回書いた物の一覧のファイル名（出力先の直下）
LIST = "sfk-written.json"

# 一覧を使えずに止まる時に添える直し方（`check` と `graph` の時）
HINT = (
    "一覧のファイルが自分の物なら，sfk.toml の `out` を別のフォルダに直してください．"
    "道具が作った物なら，一覧のファイルと，前に道具が作った出力を消してから，打ち直してください"
)


def write(cfg, files):
    """設定 `cfg` の出力先の，道具の物の全てを，`files` の物で作り直す．このファイルの冒頭を見よ"""
    return _write(cfg, files, keep=False)


def replace(cfg, files):
    """設定 `cfg` の出力先の，`files` の物だけを差し替える．前回の一覧の他の物は残す．このファイルの冒頭を見よ"""
    return _write(cfg, files, keep=True)


def _write(cfg, files, keep):
    """`keep` が真なら，前回の一覧の物のうち，`files` に無い物を，消さずに一覧に残す"""
    out = cfg.out
    for path in files:
        if not is_inside(path) or path == LIST:
            raise ValueError("出力先からの相対の経路でない：{}".format(path))
    if _is_under(out, cfg.modules):
        raise Stop(
            "出力先（{}）が，モジュールの根（{}）と同じか，その中に在ります．道具は，モジュールの根の下に"
            "書きません．sfk.toml の `out` を，モジュールの根の外のフォルダに直してください".format(out, cfg.modules)
        )
    if out.exists() and not out.is_dir():
        raise Stop("出力先（{}）が，フォルダでは有りません．sfk.toml の `out` を直してください".format(out))
    previous = owned(cfg, out)
    kept_out = guard(cfg, out)
    users = sorted(path for path in files if kept_out(out / path))
    if users:
        raise Stop(
            "出力先（{}）で道具が書く物に，出力ではない物（{}）を指す経路が在ります：{}．"
            "道具は，そこに書きません．何もせずに止まりました．sfk.toml の `out` を別のフォルダに"
            "直してください".format(out, GUARDED, " ".join(users))
        )
    taken = sorted(
        path for path in files if path not in previous and ((out / path).exists() or (out / path).is_symlink())
    )
    if taken:
        raise Stop(
            "出力先（{}）に，道具が書いた覚えの無いファイルが既に在ります：{}．上書きせずに止まりました．"
            "自分のファイルなら，別の名前に変えるか，sfk.toml の `out` を別のフォルダに直してください．"
            "前に道具が作った物なら，消してから打ち直してください".format(out, " ".join(taken)),
            data={"existing": taken},
        )

    # 1. 前回書いた物だけを消す
    kept = [path for path in previous if path not in files] if keep else []
    for path in previous:
        target = out / path
        if path not in kept and (target.is_file() or target.is_symlink()):
            target.unlink()
            _remove_empty_parents(target, out)
    # 2. 新しい一覧を書いてから，物を書く
    names = sorted(files)
    try:
        out.mkdir(parents=True, exist_ok=True)
        listing = {"written": sorted(set(kept) | set(names))}
        _write_text(out / LIST, json.dumps(listing, ensure_ascii=False, indent=2) + "\n")
        for path in names:
            target = out / path
            target.parent.mkdir(parents=True, exist_ok=True)
            content = files[path]
            if isinstance(content, Path):
                shutil.copyfile(str(content), str(target))
            elif isinstance(content, bytes):
                target.write_bytes(content)
            else:
                _write_text(target, content)
    except OSError as error:
        raise Stop("出力先（{}）に書けません：{}".format(out, error))
    return names


def owned(cfg, out, hint=HINT):
    """出力先 `out` で，道具が消してよい物：前回書いた物の一覧に載った経路（出力先からの相対）

    一覧のファイルが無ければ空．一覧を読めない時，出力先の外を指す経路が載っている時，一覧か，
    載っている経路が，出力ではない物（このファイルの冒頭の「守る物」）を指す時は，`Stop`（何も消させない）．
    `hint` は，止まる時に添える直し方
    """
    file = out / LIST
    if not (file.exists() or file.is_symlink()):
        return []
    try:
        data = json.loads(file.read_bytes().decode("utf-8"))
        paths = data["written"]
        good = isinstance(paths, list) and all(isinstance(p, str) and is_inside(p) and p != LIST for p in paths)
    except (OSError, ValueError, KeyError, TypeError):
        good = False
    if not good:
        raise Stop(
            "出力先の，前回書いた物の一覧（{}）を読めません．道具が作った一覧では無いか，壊れています．"
            "何も消さずに止まりました．{}".format(file, hint)
        )
    kept_out = guard(cfg, out)
    if kept_out(file):
        raise Stop(
            "前回書いた物の一覧（{}）が，出力ではない物（{}）を指しています．道具は，そこの物を"
            "消しません．何も消さずに止まりました．{}".format(file, GUARDED, hint)
        )
    users = sorted(path for path in paths if kept_out(out / path))
    if users:
        raise Stop(
            "出力先の，前回書いた物の一覧（{}）に，出力ではない物（{}）を指す経路が在ります：{}．"
            "道具は，そこの物を消しません．何も消さずに止まりました．{}".format(file, GUARDED, " ".join(users), hint)
        )
    return paths


def is_inside(path):
    """ある所（出力先，リポジトリの根）の中を指す，相対の経路か（区切りは `/`．絶対でなく，空の部分や `.` `..` を含まない）"""
    parts = path.split("/")
    return not ("" in parts or "." in parts or ".." in parts or "\\" in path or os.path.isabs(path))


def is_users(cfg, path):
    """`path` が，道具が決して書かず，消さない所（モジュールの根の下，設定のファイル）か．リンクは辿って確かめる"""
    return _is_under(path, cfg.modules) or path.resolve() == cfg.file.resolve()


# 守る物の名前（止まる時の文に出す）
GUARDED = "モジュールの根の下，sfk.toml，文献の .bib，道具の物"


def guard(cfg, out):
    """出力先 `out` について，経路が「守る物」（このファイルの冒頭）かを答える関数を返す．リンクは辿って確かめる"""
    # 目録の部品は，この部品の `is_inside` を使うので，ここで読む
    import manifest as manifests

    tool = cfg.root / manifests.TOOL_DIR
    try:
        manifest = manifests.read(cfg.root)
    except Stop:
        manifest = None  # 読めない目録は，無いのと同じに扱う（道具のフォルダの中の全てを守る）
    listed = {manifests.MANIFEST} | set(manifests.GUIDES) | set(manifests.entries(manifest) if manifest else ())
    exact = {(cfg.root / path).resolve() for path in listed}
    if cfg.bib is not None:
        exact.add(cfg.bib.resolve())
    out_in_tool = _is_under(out, tool)

    def guarded(path):
        if is_users(cfg, path) or path.resolve() in exact:
            return True
        return manifest is None and _is_under(path, tool) and not (out_in_tool and _is_under(path, out))

    return guarded


# ここから下は，このファイルの中だけで使う


def _is_under(path, folder):
    """`path` が，`folder` と同じか，その中に在るか"""
    path, folder = path.resolve(), folder.resolve()
    return path == folder or folder in path.parents


def _remove_empty_parents(target, out):
    """消したファイルの親のフォルダを，空なら消す．出力先そのものは消さない"""
    for folder in target.parents:
        if folder == out or out not in folder.parents:
            return
        try:
            folder.rmdir()
        except OSError:
            return


def _write_text(target, text):
    """文字列を UTF-8 で書く．改行は，OS に依らず，書かれた通り"""
    target.write_bytes(text.encode("utf-8"))
