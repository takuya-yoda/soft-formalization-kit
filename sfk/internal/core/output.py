"""出力：道具が作った物を出力先に書く．前回書いた物の一覧を持つ

出力先（設定の `out`．既定は `sfk/out/`）に書くのは，ここだけである．検査結果と頁を書く入口は 2 つ
（自動検証の作業の置き場の入口は，下の「作業の置き場」）

    from core import output

    written = output.write(cfg, {                # 出力先の，道具の物の全てを作り直す（`graph`）
        "check.md": "# 検査結果\\n…",             # 文字列は，UTF-8 で書く
        "vendor/x/x.woff2": b"…",                # bytes は，そのまま書く
        "vendor/x/x.js": Path("…/sfk/internal/vendor/x/x.js"),   # 経路（`Path`）は，そのファイルを写す
    })
    written = output.replace(cfg, {"check.md": "# 検査結果\\n…"})   # 渡した物だけを差し替える（`check`）

`files` は「出力先からの相対の経路（区切りは `/`）→ 中身」の辞書である．返るのは，書いた経路の一覧（名前の順）

出力先は，利用者が他の物と共用してよい．その為に，道具は，前回自分が書いた物の一覧
（出力先の直下の `sfk-written.json`．中身は `{"written": ["check.md", …]}`．経路は出力先
からの相対で，区切りは `/`．一覧のファイル自身は載せない）を持つ

`write` は，1 度に，出力先に置く全ての物を受けて，次の通りに作り直す．書くファイルを増やす時は，辞書に足す

1. 前回の一覧に載っている物だけを消す．消して空になったフォルダも消す．ただし，作業の置き場の物は，
   消さずに，一覧に載せたままにする（下の「作業の置き場」）
2. 新しい一覧を書いてから，`files` の物を書く（途中で止まっても，書いた物は一覧に載っている）

`replace` は，`files` の物だけを書き直す．前回の一覧の他の物（依存図の頁など）は，消さず，一覧に載せたままにする

作業の置き場．自動検証の作業の置き場は，出力先の下の `verify/<モジュール名>/<方法の符号>/` に，組ごとに 1 つ在る
（経路は `workspace(モジュール名, 方法の符号)` の 1 か所で決まる）．検証の資料，検証レポートの雛形の他に，
検証する人工知能が書く物（検証レポート，スクリプトなど）が入るので，`write`（`graph`）の作り直しの外に置く．
作業の置き場の物も，道具の出力として一覧に載る．作り，載せ，消す入口は，次の 3 つだけである

    output.prepare(cfg, {                        # その組の作業の置き場を作り直す（`verify`）
        output.workspace("甲", "derivation") + "/material.md": "…",
    })
    listed = output.adopt(cfg, "甲", "derivation")   # 検証する人工知能が書いた物を，一覧に載せる（`record`）
    output.discard(cfg, "甲", "derivation")          # その組の作業の置き場を消す（合格して記録した後の `record`）

- `prepare` は，`files` の経路が指す作業の置き場ごとに，一覧に載っている物を消してから，`files` の物を書く．
  他の組の作業の置き場と，検査結果と頁は，そのまま残る．作業の置き場か，その上のフォルダ（出力先より下）が
  リンクの時は，何も消さず，何も書かずに，`Stop` を投げる（道具は，リンクを通して書いた物と，リンクの先に
  元から在った利用者の物を，後から見分けられない．その為，リンクを通る所には，初めから書かない）
- `adopt` は，その組の作業の置き場の中に在って，一覧に無いファイルを，一覧に載せる．何も消さない．
  載せるのは，道具が用意した作業の置き場（一覧に，その中の物が 1 つでも載っている物）の中の，リンクでない
  普通のファイルだけである．リンクと，下の「守る物」は載せない．作業の置き場のフォルダそのものが，リンクを
  通る所に在る時は，何も載せない（リンクの先の，利用者の物を，道具の物として覚えない為）．
  返すのは，その作業の置き場の，一覧に載っている物のうち，今も，リンクを 1 つも通らずに，そこに在る
  普通のファイルである（一覧に載った後で，リンクに替わった物と，リンクに替わったフォルダの中の物は，返さない．
  呼ぶ側が，返った物を，作業の置き場の物として，そのまま写せる様に）
- `discard` は，その組の作業の置き場の，一覧に載っている物と，空のフォルダを消す．一覧に無い物が残る時は，
  フォルダも残る
- `write` は，作業の置き場の物を消さない．ただし，既に無い物は，一覧から外す

どの入口も，一覧に無い物には，触れない．一覧に載っている経路でも，途中のフォルダが，後からリンクに替わって，
リンクを通る物は，消さずに，一覧から外す（リンクの先は，出力先の外の，利用者の物かも知れない．出力先そのものが
リンクである事は，構わない）．次の時は，何も消さず，何も書かずに，`Stop` を投げる（終了コード 2）

- 書く先に，一覧に無いファイルが既に在る（利用者の物かも知れないので，上書きしない）
- 一覧のファイルを読めない，出力先の外を指す経路が載っている
- 消す物か書く物が，出力ではない物（下の「守る物」）を指している
- 出力先が，モジュールの根と同じか，その中に在る（道具は，モジュールの根の下に書かない）
- 出力先が，文献の PDF のフォルダ（設定の `refs`）と同じか，その中に在る（そこは，利用者が文献の PDF を置く所で，
  道具は書かない．フォルダが，まだ無くても同じ）

守る物．出力先を，リポジトリの根や道具のフォルダにすると，これらが出力先の中に入る．一覧が（手で直されて，
または壊れて）これらを指していても，道具は，出力としては消さず，書かない

- 利用者の物：モジュールの根の下，設定のファイル（`sfk.toml`），設定の `bib` のファイル
- 道具の物：目録に載った経路，目録，案内ファイル 2 つ．目録が無い所（または読めない所）では，どれが道具の物かを
  決められないので，道具のフォルダ（`sfk/`）の中の全て．ただし，出力先が `sfk/` の中に在る時の，その出力先の中は除く
  （既定の出力先 `sfk/out/` が，これである）

道具が作った出力を消すのは，ここ（作り直す時と，作業の置き場を消す時）と `uninstall`（`installer.py`）の
2 か所である．どちらも，消してよい物を `owned(cfg, out)` の 1 か所から得る．`owned` は，出力先 `out` の一覧を読み，上の 2 つ目と 3 つ目の守りを通してから返す
（一覧のファイル自身が，守る物である時も止まる）．一覧を読む所と，経路の判定は，他の部品に写さない．
どちらも，一覧に載っていても，リンクを通る物は消さない（`is_direct`）

- `owned(cfg, out, hint=…)`：道具が消してよい物（出力先からの相対の経路）の一覧．一覧のファイルが無ければ空
- `is_inside(経路)`：ある所の中を指す，相対の経路か（目録の経路の確かめにも使う）
- `is_direct(out, 経路)`：出力先からの相対の経路の物に，リンクを通らずに届くか（届かない物は，消さない）
- `is_users(cfg, 経路)`：道具が決して書かず，消さない所（モジュールの根の下，設定のファイル）か
- `guard(cfg, out)`：出力先 `out` について，経路が「守る物」かを答える関数を返す
- `LIST`：一覧のファイル名
"""
import json
import os
import shutil
from pathlib import Path

from core.common import Stop

# 前回書いた物の一覧のファイル名（出力先の直下）
LIST = "sfk-written.json"

# 一覧を使えずに止まる時に添える直し方（`check` と `graph` の時）
HINT = (
    "一覧のファイルが自分の物なら，sfk.toml の `out` を別のフォルダに直してください．"
    "道具が作った物なら，一覧のファイルと，前に道具が作った出力を消してから，打ち直してください"
)

# 自動検証の作業の置き場を並べるフォルダ（出力先の直下）
WORK = "verify"


def workspace(module, method):
    """自動検証の組（モジュール名，方法の符号）の作業の置き場．出力先からの相対の経路（区切りは `/`）"""
    return "{}/{}/{}".format(WORK, module, method)


def write(cfg, files):
    """設定 `cfg` の出力先の，道具の物の全てを，`files` の物で作り直す．作業の置き場の物だけは，消さずに残す．
    このファイルの冒頭を見よ"""
    out = cfg.out
    # 作業の置き場の物でも，既に無い物は，一覧から外す（無い物を，道具の物として覚え続けない）
    return _write(cfg, files, lambda path: not (_in_work(path) and _exists(out / path)))


def replace(cfg, files):
    """設定 `cfg` の出力先の，`files` の物だけを差し替える．前回の一覧の他の物は残す．このファイルの冒頭を見よ"""
    return _write(cfg, files, lambda path: False)


def prepare(cfg, files):
    """作業の置き場を，`files` の物で作り直す．`files` は，`write` と同じ形で，経路は，全て作業の置き場
    （`workspace(…)`）の中を指す．経路が指す作業の置き場ごとに，一覧に載っている物を消してから，書く．
    他の作業の置き場と，他の出力は，そのまま残る．このファイルの冒頭の「作業の置き場」を見よ
    """
    if not files:
        return []
    folders = {_workspace_of(path) for path in files}
    linked = sorted(set(filter(None, (_link_above(cfg.out, path) for path in files))))
    if linked:
        raise Stop(
            "作業の置き場が，リンクを通る所に在ります：{}．道具は，リンクの先に書かず，リンクの先の物を"
            "消しません．何もせずに止まりました．リンクを消して（普通のフォルダにして）から，打ち直して"
            "ください．別の所に置きたい時は，sfk.toml の `out` を直してください".format(
                " ".join(str(cfg.out / path) for path in linked)
            )
        )
    return _write(cfg, files, lambda path: any(_is_within(path, folder) for folder in folders))


def adopt(cfg, module, method):
    """組（モジュール名，方法の符号）の作業の置き場に，検証する人工知能が書いた物を，前回書いた物の一覧に載せる

    返すのは，その作業の置き場の，一覧に載っている物のうち，今も，リンクを 1 つも通らずに，そこに在る
    普通のファイル（出力先からの相対の経路．名前の順）．何も消さず，一覧の他には，何も書かない．
    このファイルの冒頭の「作業の置き場」を見よ
    """
    out = cfg.out
    previous = _previous(cfg)
    folder = workspace(module, method)
    known = [path for path in previous if _is_within(path, folder)]
    # 道具が用意した覚えの無いフォルダの物は，載せない
    found = _unlisted(cfg, out, folder, previous) if known else []
    if found:
        try:
            _write_list(out, previous + found)
        except OSError as error:
            raise Stop("出力先（{}）に書けません：{}".format(out, error))
    return sorted(path for path in known + found if _is_plain(out, path))


def discard(cfg, module, method):
    """組（モジュール名，方法の符号）の作業の置き場を消す：一覧に載っている物と，空になったフォルダ

    一覧に無い物には触れない（残っていれば，フォルダも残る）．このファイルの冒頭の「作業の置き場」を見よ
    """
    out = cfg.out
    folder = workspace(module, method)
    if not any(_is_within(path, folder) for path in _previous(cfg)):
        return
    _write(cfg, {}, lambda path: _is_within(path, folder))
    _remove_empty_folders(out, folder)


def _write(cfg, files, drop):
    """前回の一覧の物のうち，`drop(経路)` が真の物を消して，`files` の物を書く．他の物は，消さずに一覧に残す"""
    out = cfg.out
    for path in files:
        if not is_inside(path) or path == LIST:
            raise ValueError("出力先からの相対の経路でない：{}".format(path))
    previous = _previous(cfg)
    kept_out = guard(cfg, out)
    users = sorted(path for path in files if kept_out(out / path))
    if users:
        raise Stop(
            "出力先（{}）で道具が書く物に，出力ではない物（{}）を指す経路が在ります：{}．"
            "道具は，そこに書きません．何もせずに止まりました．sfk.toml の `out` を別のフォルダに"
            "直してください".format(out, GUARDED, " ".join(users))
        )
    taken = sorted(path for path in files if path not in previous and _exists(out / path))
    if taken:
        raise Stop(
            "出力先（{}）に，道具が書いた覚えの無いファイルが既に在ります：{}．上書きせずに止まりました．"
            "自分のファイルなら，別の名前に変えるか，sfk.toml の `out` を別のフォルダに直してください．"
            "前に道具が作った物なら，消してから打ち直してください".format(out, " ".join(taken)),
            data={"existing": taken},
        )

    # 1. 前回書いた物だけを消す
    kept = [path for path in previous if path not in files and not drop(path)]
    names = sorted(files)
    try:
        for path in previous:
            target = out / path
            # リンクを通る経路の物は，出力先の外の物なので，消さない（一覧からは外れる）
            if path not in kept and is_direct(out, path) and (target.is_file() or target.is_symlink()):
                target.unlink()
                _remove_empty_parents(target, out)
        # 2. 新しい一覧を書いてから，物を書く
        out.mkdir(parents=True, exist_ok=True)
        _write_list(out, kept + names)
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


def is_direct(out, path):
    """出力先からの相対の経路 `path` の物が在るフォルダに，出力先 `out` から，リンクを 1 つも通らずに届くか

    届かない物は，出力先の外の物かも知れないので，道具は消さない．物そのものがリンクかは，見ない
    （リンクを消しても，指す先は消えない）
    """
    return (out / path).parent.resolve() == out.resolve().joinpath(*path.split("/")[:-1])


def is_users(cfg, path):
    """`path` が，道具が決して書かず，消さない所（モジュールの根の下，設定のファイル）か．リンクは辿って確かめる"""
    return _is_under(path, cfg.modules) or path.resolve() == cfg.file.resolve()


# 守る物の名前（止まる時の文に出す）
GUARDED = "モジュールの根の下，sfk.toml，文献の .bib，道具の物"


def guard(cfg, out):
    """出力先 `out` について，経路が「守る物」（このファイルの冒頭）かを答える関数を返す．リンクは辿って確かめる"""
    # 目録の部品は，この部品の `is_inside` を使うので，ここで読む
    from lifecycle import manifest as manifests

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


def _previous(cfg):
    """設定 `cfg` の出力先の，前回書いた物の一覧（`owned`）．出力先に書けない設定（出力先が，モジュールの根か，
    文献の PDF のフォルダの中に在る．出力先がフォルダでない）の時は，`Stop`

    出力先に書く・消す入口は，全て，先にここを通る
    """
    out = cfg.out
    if _is_under(out, cfg.modules):
        raise Stop(
            "出力先（{}）が，モジュールの根（{}）と同じか，その中に在ります．道具は，モジュールの根の下に"
            "書きません．sfk.toml の `out` を，モジュールの根の外のフォルダに直してください".format(out, cfg.modules)
        )
    if _is_under(out, cfg.refs):
        raise Stop(
            "出力先（{}）が，文献の PDF のフォルダ（{}）と同じか，その中に在ります．道具は，文献の PDF のフォルダの"
            "中に書きません．sfk.toml の `out` を，文献の PDF のフォルダの外のフォルダに直してください".format(out, cfg.refs)
        )
    if out.exists() and not out.is_dir():
        raise Stop("出力先（{}）が，フォルダでは有りません．sfk.toml の `out` を直してください".format(out))
    return owned(cfg, out)


def _write_list(out, paths):
    """出力先 `out` の，前回書いた物の一覧を，`paths` で書き直す"""
    listing = {"written": sorted(set(paths))}
    _write_text(out / LIST, json.dumps(listing, ensure_ascii=False, indent=2) + "\n")


def _is_within(path, folder):
    """出力先からの相対の経路 `path` が，フォルダ `folder`（同じく相対）の中を指すか"""
    return path.startswith(folder + "/")


def _really_inside(out, folder):
    """`out / folder` が，リンクを 1 つも通らずに，出力先 `out` の中に在るフォルダか"""
    base = out / folder
    return base.is_dir() and base.resolve() == out.resolve().joinpath(*folder.split("/"))


def _is_plain(out, path):
    """出力先からの相対の経路 `path` の物が，リンクを 1 つも通らずに，出力先 `out` の中に在る，普通のファイルか"""
    file = out / path
    return not file.is_symlink() and file.is_file() and file.resolve() == out.resolve().joinpath(*path.split("/"))


def _link_above(out, path):
    """出力先からの相対の経路 `path` の物が在るフォルダまでの途中（出力先より下）に在る，最初のリンク
    （出力先からの相対の経路）．無ければ `None`．先の無いリンクも，リンクである"""
    parts = path.split("/")[:-1]
    for depth in range(1, len(parts) + 1):
        if out.joinpath(*parts[:depth]).is_symlink():
            return "/".join(parts[:depth])
    return None


def _unlisted(cfg, out, folder, previous):
    """作業の置き場 `folder`（出力先からの相対）の中に在って，一覧 `previous` に無いファイル（出力先からの相対）

    載せてよい物だけを返す：リンクでない普通のファイルで，一覧に書ける経路で，「守る物」でない物．
    リンクのフォルダの中へは，入らない．作業の置き場そのものが，リンクを通る所に在る時は，何も返さない
    （リンクの先の物を，道具の物として覚えない為）
    """
    if not _really_inside(out, folder):
        return []
    kept_out = guard(cfg, out)
    found = []
    for current, _dirs, names in os.walk(str(out / folder)):
        for name in names:
            file = Path(current) / name
            path = folder + "/" + "/".join(file.relative_to(out / folder).parts)
            if path in previous or file.is_symlink() or not file.is_file():
                continue
            if is_inside(path) and not kept_out(file):
                found.append(path)
    return found


def _remove_empty_folders(out, folder):
    """作業の置き場 `folder`（出力先からの相対）の中の空のフォルダと，空になった親のフォルダを消す．ファイルは消さない"""
    base = out / folder
    if _really_inside(out, folder):
        for current, _dirs, _names in os.walk(str(base), topdown=False):
            try:
                os.rmdir(current)
            except OSError:
                pass  # 空でない（一覧に無い物が残っている）
    _remove_empty_parents(base, out)


def _workspace_of(path):
    """出力先からの相対の経路 `path` が属する，作業の置き場（出力先からの相対）．作業の置き場の中でなければ `ValueError`"""
    parts = path.split("/")
    if len(parts) < 4 or parts[0] != WORK:
        raise ValueError("作業の置き場の中の経路でない：{}".format(path))
    return workspace(parts[1], parts[2])


def _in_work(path):
    """出力先からの相対の経路が，作業の置き場を並べるフォルダの中を指すか"""
    return path.startswith(WORK + "/")


def _exists(path):
    """`path` に，何かが在るか（先の無いリンクも，在ると数える）"""
    return path.exists() or path.is_symlink()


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
