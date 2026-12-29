"""導入：道具の物を，目録に従って利用者のリポジトリに置く

道具が利用者のリポジトリに書くのは，`sfk/` と案内ファイル 2 つだけである．どれを書くかは
目録（`manifest.py`）が決め，止まる条件は，全てこのファイルの中に在る．
利用者が `install --example` と頼んだ時だけ，配布元の例題も置く．置いた例題は，利用者の物になる
（目録に載せないので，`update` と `uninstall` は触れない）．
サブコマンドのファイル（`commands/install.py`）は，ここを呼んで結果を文にするだけである

- `install(配布元の根, 導入先, 例題も置くか)`：目録に載った物と目録を，導入先に写す
- `update(配布元の根, 導入先, …)`：導入先の道具の物を，配布元の版に差し替える．道具の物を置くフォルダの
  Python のキャッシュも消す（出力先の中と，利用者が足したフォルダの中のキャッシュには，触れない）
- `uninstall(根, …)`：その根の道具の物（目録に載った物，目録，道具が作った出力，Python の
  キャッシュ）を消す．既定は試行で，消す物の一覧を返すだけ

導入先の道具の物が直されているかは，導入先のファイルを，導入先の目録のハッシュと比べて決める．
道具が作った出力は，出力先に在る「前回書いた物の一覧」で見分ける．一覧を読むのと，載った経路が
出力ではない物（モジュールの根の下，`sfk.toml`，設定の `bib` のファイル，道具の物）を指していないかを確かめるのは，
出力の部品（`output.py`）である

道具が書く・消す範囲は，2 つの守りで閉じる．どちらかを通らない時は，何も書かず，何も消さずに止まる

- 目録に載った経路：`sfk/` の中と，案内ファイル 2 つだけ（`manifest.read` が確かめる．目録を読むのは，
  `install` `update` `uninstall` の全てで，そこだけ）
- リンク：道具の物の経路そのものか，`sfk/` から下の途中のフォルダが，シンボリックリンクに置き換えられている時，
  `update` は，その経路に書かず，消さない．`uninstall` は，リンクになっているファイルは，リンクそのものだけを消し
  （先には触れない），途中のフォルダがリンクの時は，何も消さない（下の `_links`）
- 出力の一覧に載った経路：出力先の中だけで，モジュールの根の下，`sfk.toml`，設定の `bib` のファイル，
  道具の物を指さない（`output.owned`）
"""
import os
import re
import shutil
from pathlib import Path

from core import config as configs, output
from core.common import Stop
from lifecycle import manifest as manifests


def install(source, target, example=False):
    """配布元の根 `source` の道具を，導入先 `target` に置く

    置くのは，配布元の目録に載った物（`sfk/` の中のファイルと案内ファイル）と，目録．
    `example` が真の時は，配布元の例題（下の `_example`）も置く．
    止まる時は，導入先に何も残さない．返すのは，導入先の絶対の経路と，書いた経路
    （導入先からの相対）の名前順の一覧と，そのうちの例題の経路の一覧（置かない時は空）
    """
    source = Path(source).resolve()
    manifest = manifests.read(source)
    if manifest is None:
        raise Stop(
            "配布元に目録（{}）が有りません．導入に使えるのは，目録を持つ道具（窓口のリポジトリを "
            "clone した物）だけです：{}".format(manifests.MANIFEST, source)
        )
    target = _target_folder(source, target)
    _stop_if_source_differs(source, manifest)
    _stop_if_occupied(target, manifest)
    examples = _example(source, target) if example else []
    # 書き込みを止められ易い案内ファイルを先に，導入が済んだ印になる目録を最後に書く
    paths = list(manifest["guides"]) + sorted(manifest["files"]) + examples + [manifests.MANIFEST]
    _place(source, target, paths)
    return {"target": str(target), "written": sorted(paths), "example": examples}


def _target_folder(source, target, hint="道具を入れるリポジトリの根を指してください"):
    """導入先を確かめて，絶対の経路で返す．`hint` は，止まる時に添える直し方"""
    given = target
    target = Path(target)
    if not target.exists():
        raise Stop("導入先が有りません：{}．{}".format(given, hint))
    if not target.is_dir():
        raise Stop("導入先がフォルダではありません：{}．{}".format(given, hint))
    target = target.resolve()
    if target == source:
        raise Stop("導入元と導入先が同じです：{}．{}".format(target, hint))
    return target


def _stop_if_source_differs(source, manifest):
    """配布元の中身が目録と違う時は止まる（導入先の中身が，目録と合わなくなる為）"""
    changed, missing = manifests.differing(source, manifest)
    if changed or missing:
        raise Stop(
            "配布元の中身が目録と合いません（中身が違う：{}．無い：{}）．配布元を取り直してください".format(
                "，".join(changed) or "無し", "，".join(missing) or "無し"
            ),
            data={"changed": changed, "missing": missing},
        )


def _occupied(target, paths):
    """`paths`（導入先の根からの相対）のうち，置けない物について，塞いでいる経路を返す．
    塞いでいるのは，経路そのものに在る物か，途中の経路に在る，フォルダでない物である"""
    existing = []
    for relative in paths:
        parts = relative.split("/")
        for depth in range(1, len(parts) + 1):
            path = target.joinpath(*parts[:depth])
            if os.path.lexists(str(path)) and (depth == len(parts) or not path.is_dir()):
                existing.append("/".join(parts[:depth]))
                break
    return existing


def _stop_if_occupied(target, manifest):
    """導入先に，道具が書く経路の物が既に在る時は止まる"""
    existing = _occupied(target, [manifests.TOOL_DIR] + list(manifest["guides"]))
    if existing:
        raise Stop(
            "導入先に，道具が置く経路の物が既に在ります：{}．何も書いていません．"
            "道具が導入済みなら `update` を使い，別の物なら，動かすか消してから打ち直してください".format(
                "，".join(existing)
            ),
            data={"existing": existing},
        )


def _example(source, target):
    """配布元の例題の経路（根からの相対）を，名前順で返す．置けない時は止まる

    例題は，配布元の設定（`sfk.toml`．無ければ既定値）が指すモジュールの根の中の全てのファイルと，
    設定が指す文献のファイル，設定が指す文献の PDF のフォルダ（`refs`）の中の全てのファイル，設定そのものである．
    Python のキャッシュとリンクは，例題にしない．文献の PDF のフォルダは，配布元に無いか，中にファイルが
    無ければ，置かない．
    導入先に，モジュールの根・文献のファイル・文献の PDF のフォルダ・設定と同じ経路の物が在る時は，
    利用者の物に混ぜない為に，止まる
    """
    settings = configs.load(source)
    roots = [settings.modules] + ([settings.bib] if settings.bib is not None else [])
    outside = [str(path) for path in roots if source not in path.resolve().parents]
    if outside:
        raise Stop(
            "配布元の設定が，配布元の外を指しています：{}．例題を置けません．何も書いていません".format(
                "，".join(outside)
            )
        )
    found = _files(source, settings.modules)
    if not found:
        raise Stop(
            "配布元に例題が有りません（モジュールの根 {} にファイルが無い）．何も書いていません．"
            "例題を置かずに道具だけを入れる時は，`--example` を外して打ち直してください".format(settings.modules)
        )
    places = [settings.modules.relative_to(source).as_posix()]
    # 文献の PDF のフォルダは，リポジトリの根の中に在る（外を指す設定は，設定の誤りで止まる）
    papers = _files(source, settings.refs)
    if papers:
        places.append(settings.refs.relative_to(source).as_posix())
        found += papers
    for file in (settings.bib, settings.file):
        if file is not None and file.is_file() and not file.is_symlink():
            places.append(file.relative_to(source).as_posix())
            found.append(places[-1])
    existing = _occupied(target, places)
    if existing:
        raise Stop(
            "導入先に，例題が置く経路の物が既に在ります：{}．何も書いていません．"
            "例題を置かずに道具だけを入れる時は，`--example` を外して打ち直してください".format("，".join(existing)),
            data={"existing": existing},
        )
    return sorted(found)


def _files(source, folder):
    """配布元 `source` のフォルダ `folder` の中の全てのファイル（根からの相対．名前順）．
    Python のキャッシュとリンクは除く．フォルダが無ければ，空"""
    found = []
    for path, folders, names in os.walk(str(folder)):
        folders[:] = [name for name in folders if name != "__pycache__"]
        found += [Path(path) / name for name in names if not name.endswith(".pyc")]
    return sorted(file.relative_to(source).as_posix() for file in found if file.is_file() and not file.is_symlink())


def _place(source, target, paths):
    """`paths`（根からの相対）を，`source` から `target` に写す．既に在るファイルには書かない．
    途中で書けなくなった時は，ここで作ったファイルとフォルダを消してから止まる"""
    made_files, made_folders = [], []
    try:
        for relative in paths:
            destination = target / relative
            for folder in reversed(destination.parents):
                if target in folder.parents and not folder.is_dir():
                    folder.mkdir()
                    made_folders.append(folder)
            with open(str(source / relative), "rb") as reader:
                with open(str(destination), "xb") as writer:
                    made_files.append(destination)
                    shutil.copyfileobj(reader, writer)
    except OSError as error:
        for made, remove in ((made_files, os.remove), (made_folders, os.rmdir)):
            for path in reversed(made):
                try:
                    remove(str(path))
                except OSError:
                    pass
        raise Stop("導入先に書けませんでした（{}）．書いた物は消しました：{}".format(error, target))


# ---- 更新 ----


def update(source, target, keep=(), overwrite=(), keep_all=False, overwrite_all=False):
    """配布元の根 `source` の版で，導入先 `target` の道具を差し替える

    利用者が直したファイルの扱いは，引数で受ける：`keep`（残す経路）と `overwrite`（新しい版で
    上書きする経路）はファイルごとの指定，`keep_all` と `overwrite_all` は，ファイルごとの指定が
    無い全てに対する指定．指定の無い直されたファイルが 1 つでも在れば，何も変えずに止まる

    道具の物を置くフォルダ（導入先の目録か，配布元の目録に載ったファイルの在るフォルダ）の Python のキャッシュ
    （下の `_tool_caches`）も消す．前の版が部品を置いていたフォルダに，キャッシュだけが残らない様にする為である．
    消したキャッシュは，消した経路の一覧に入る．出力先の中と，利用者が `sfk/` に足したフォルダの中のキャッシュには，
    触れない．リンクになっているキャッシュは，消さない（`update` は，リンクを消さない）

    返すのは 2 つ．1 つ目は，導入先の絶対の経路，前の版と新しい版，差し替えた・置いた・消した・残した経路
    （導入先からの相対．名前順）の一覧を持つ辞書（`--json` の欄になる）．2 つ目（`orphaned`）は，残した経路のうち，
    新しい版に無い物の一覧（名前順）．これらは，新しい版の目録から外れ，新しい版からは読まれない
    """
    source = Path(source).resolve()
    new = manifests.read(source)
    if new is None:
        raise Stop(
            "配布元に目録（{}）が有りません．更新に使えるのは，目録を持つ道具（窓口のリポジトリを "
            "clone した物）だけです：{}".format(manifests.MANIFEST, source)
        )
    target = _target_folder(
        source, target,
        hint="update は，新しい版の配布元（窓口のリポジトリを clone した物）の道具で打ち，"
        "導入先には，道具が入っているリポジトリの根を指してください",
    )
    old = manifests.read(target)
    if old is None:
        raise Stop(
            "導入先に道具が有りません（目録 {} が無い）：{}．何も変えていません．"
            "初めて入れる時は `install` を使ってください".format(manifests.MANIFEST, target)
        )
    _stop_if_source_differs(source, new)
    _stop_if_not_newer(old["version"], new["version"])
    plan = _update_plan(target, old, new)
    kept = _decide(plan, keep, overwrite, keep_all, overwrite_all)
    _stop_if_linked(
        target,
        plan["replaced"] + plan["added"] + plan["removed"] + [manifests.MANIFEST],
        "リンクの先に書かない為に，何も変えていません．`--overwrite` を付けても進みません",
    )
    _stop_if_blocked(target, plan)
    caches = _tool_caches(target, old, new)
    removed = sorted(set(plan["removed"] + caches))
    changes = _Changes(target)
    try:
        # 消してから書く．更新が済んだ印になる目録は，最後に書く
        for path in removed:
            changes.remove(path)
        for path in sorted(plan["replaced"] + plan["added"]) + [manifests.MANIFEST]:
            changes.write(path, (source / path).read_bytes())
    except OSError as error:
        failed = changes.undo()
        raise Stop(
            "導入先を書き換えられませんでした（{}）．{}：{}".format(
                error,
                "変えた物は元に戻しましたが，次の経路は戻せませんでした：" + "，".join(failed)
                if failed
                else "変えた物は元に戻しました",
                target,
            )
        )
    done = {
        "target": str(target),
        "from": old["version"],
        "to": new["version"],
        "replaced": sorted(plan["replaced"] + [manifests.MANIFEST]),
        "added": sorted(plan["added"]),
        "removed": removed,
        "kept": kept,
    }
    orphaned = [path for path in kept if plan["modified"][path] == "removed"]
    return done, orphaned


def _stop_if_not_newer(installed, available):
    """導入先の版 `installed` が，配布元の版 `available` と同じか新しい時は止まる．
    版は，中の数を順に比べる（`2.10.0` は `2.9.5` より新しい）"""

    def key(version):
        return [int(number) for number in re.findall(r"[0-9]+", version)]

    if key(installed) < key(available):
        return
    if key(installed) == key(available):
        text = "導入先の道具は，既に同じ版です（{}）．何も変えていません".format(installed)
    else:
        text = (
            "導入先の道具（{}）の方が，この配布元（{}）より新しい版です．何も変えていません．"
            "新しい版の配布元を取り直してください".format(installed, available)
        )
    raise Stop(text, data={"installed": installed, "available": available})


def _update_plan(target, old, new):
    """導入先の今の中身と，古い目録 `old`・新しい目録 `new` から，する事を決める．何も書かない

    返す辞書の `replaced`（差し替える）`added`（置く）`removed`（消す）は，利用者が直していない
    物についての，する事．`modified` は，利用者が直したファイル → 上書きすると決まった時に
    入る先（`replaced` `added` `removed` のどれか）．直されたファイルとは，導入先の目録に
    載っていて，今の中身が目録とも新しい版とも違う物（消されている物を含む）である
    """
    old, new = manifests.entries(old), manifests.entries(new)
    plan = {"replaced": [], "added": [], "removed": [], "modified": {}}
    for path in sorted(set(old) | set(new)):
        file = target / path
        now = manifests.digest(file) if file.is_file() else None
        if path not in old:
            plan["added"].append(path)
        elif now == new.get(path):
            pass  # 既に新しい版と同じ（新しい版に無い物は，既に無い）
        elif now == old[path]:
            plan["removed" if path not in new else "replaced"].append(path)
        elif now is None:
            plan["modified"][path] = "added"
        else:
            plan["modified"][path] = "removed" if path not in new else "replaced"
    return plan


def _decide(plan, keep, overwrite, keep_all, overwrite_all):
    """直されたファイルの扱いを，引数の指定から決める．上書きする物を `plan` のする事に足し，
    残す経路の一覧を返す．指定が食い違う時と，指定の無い直されたファイルが在る時は止まる"""
    modified = plan["modified"]
    if keep_all and overwrite_all:
        raise Stop("--keep-all と --overwrite-all は，同時に指定できません．何も変えていません")
    both = sorted(set(keep) & set(overwrite))
    if both:
        raise Stop(
            "同じ経路に --keep と --overwrite の両方が指定されています：{}．何も変えていません".format("，".join(both))
        )
    unknown = sorted(path for path in set(keep) | set(overwrite) if path not in modified)
    if unknown:
        raise Stop(
            "--keep と --overwrite に指定できるのは，直されたファイルの経路（導入先の根からの相対）だけです．"
            "直されたファイルでない経路：{}．何も変えていません．直されたファイル：{}".format(
                "，".join(unknown), "，".join(sorted(modified)) or "無し"
            ),
            data={"modified": sorted(modified)},
        )
    kept, undecided = [], []
    for path, action in sorted(modified.items()):
        if path in keep or (keep_all and path not in overwrite):
            kept.append(path)
        elif path in overwrite or overwrite_all:
            plan[action].append(path)
        else:
            undecided.append(path)
    if undecided:
        lines = ["利用者が直したファイルが在ります．何も変えていません"]
        lines += ["  {}".format(path) for path in undecided]
        lines.append(
            "ファイルごとに `--keep <経路>`（残す）か `--overwrite <経路>`（新しい版で上書きする）を付けて，"
            "打ち直してください．全てに同じ指定をする時は `--keep-all` か `--overwrite-all`"
        )
        raise Stop("\n".join(lines), data={"modified": sorted(modified), "undecided": undecided})
    return kept


def _stop_if_blocked(target, plan):
    """置くファイルの経路に，目録に無い物が在る時は止まる（利用者の物に書かない為）

    見るのは，置くファイルの経路そのものと，途中の経路．途中の経路は，フォルダか，
    この更新で消すファイルであればよい
    """
    existing = []
    for path in plan["added"]:
        parts = path.split("/")
        for depth in range(1, len(parts) + 1):
            prefix = "/".join(parts[:depth])
            here = target / prefix
            if not os.path.lexists(str(here)) or prefix in plan["removed"]:
                continue
            if depth == len(parts) or not here.is_dir():
                existing.append(prefix)
                break
    if existing:
        existing = sorted(set(existing))
        raise Stop(
            "新しい版が置くファイルの経路に，目録に無い物（道具の物でない物）が在ります：{}．"
            "何も変えていません．動かすか消してから，打ち直してください".format("，".join(existing)),
            data={"existing": existing},
        )


def _links(root, paths, leaf=True):
    """`paths`（根 `root` からの相対）のうち，シンボリックリンクを通る物について，リンクである経路を，名前順で返す

    見るのは，経路そのもの（`leaf` が真の時）と，`sfk/` から下の途中のフォルダ．案内ファイルは，経路そのものだけを見る
    （案内ファイルの上のフォルダ `.claude/` などは，利用者がリンクにしている事が在り，道具の物でもない）
    """
    found = set()
    for path in paths:
        parts = path.split("/")
        first = 1 if parts[0] == manifests.TOOL_DIR else len(parts)
        for depth in range(first, len(parts) + (1 if leaf else 0)):
            if root.joinpath(*parts[:depth]).is_symlink():
                found.add("/".join(parts[:depth]))
                break
    return sorted(found)


def _stop_if_linked(root, paths, done, leaf=True):
    """`paths` に，シンボリックリンクを通る物が在る時は止まる．`done` は，何もしなかった事を言う文"""
    links = _links(root, paths, leaf)
    if links:
        raise Stop(
            "道具の物の経路が，シンボリックリンクに置き換えられています：{}．{}．"
            "リンクを外してから（元のファイルやフォルダに戻すか，消してから），打ち直してください".format(
                "，".join(links), done
            ),
            data={"links": links},
        )


def _make_parents(target, file):
    """`file` の親のフォルダのうち，導入先の中の，未だ無い物を作る"""
    for folder in reversed(file.parents):
        if target in folder.parents and not folder.is_dir():
            folder.mkdir()


def _prune(target, folder):
    """`folder` から導入先の根に向かって，空のフォルダを消す．空でない所で止まる"""
    while target in folder.parents and not os.listdir(str(folder)):
        folder.rmdir()
        folder = folder.parent


class _Changes:
    """導入先への変更を，元に戻せる形で行う．変える前の中身を覚えておく"""

    def __init__(self, target):
        self.target = target
        self.saved = []  # (経路, 変える前の中身．無かった物は None)．変えた順

    def _save(self, relative):
        file = self.target / relative
        self.saved.append((relative, file.read_bytes() if file.is_file() else None))
        return file

    def write(self, relative, content):
        """ファイルに `content` を書く．途中のフォルダは作る．無かったファイルは，新しく作る時だけ書く"""
        file = self._save(relative)
        _make_parents(self.target, file)
        with open(str(file), "xb" if self.saved[-1][1] is None else "wb") as writer:
            writer.write(content)

    def remove(self, relative):
        """ファイルを消す．空になった親のフォルダも消す"""
        file = self._save(relative)
        os.remove(str(file))
        _prune(self.target, file.parent)

    def undo(self):
        """変えた物を，新しい順に元に戻す．戻せなかった経路の一覧を返す"""
        failed = []
        for relative, content in reversed(self.saved):
            file = self.target / relative
            try:
                if content is None:
                    if os.path.lexists(str(file)):
                        os.remove(str(file))
                        _prune(self.target, file.parent)
                else:
                    _make_parents(self.target, file)
                    file.write_bytes(content)
            except OSError:
                failed.append(relative)
        return sorted(failed)


# ---- 削除 ----

# 道具が作った出力とは，出力先の「前回書いた物の一覧」（`output.LIST`．形は `output.py` の冒頭）に載った物と，
# 一覧のファイル自身である．一覧に無い物には触れない．一覧の無い出力先にも触れない．
# 設定の `out` を変える前に作られた出力も消せるように，設定の出力先に加えて，既定の出力先も見る

# 出力の一覧を使えずに止まる時に添える直し方
_LIST_HINT = (
    "一覧のファイルが自分の物なら，他所へ動かしてください．道具が作った物なら，一覧に載った出力を"
    "自分で確かめて消し，一覧のファイルも消してください．その後に，uninstall を打ち直してください"
)


def uninstall(root, apply=False, include_modified=False):
    """リポジトリの根 `root` に導入された，道具の物を消す

    `apply` が偽なら試行で，何も消さない．利用者が直したファイルが在る時は，`include_modified`
    も真でなければ，何も消さずに止まる．返すのは，根の絶対の経路，実際に消したか（`applied`），
    消す（消した）ファイルと，空になって消える（消えた）フォルダ，直されたファイル，
    `sfk/` の中に残る（残った）ファイルの一覧．経路は根からの相対（根の外の出力先の物は，絶対の経路）
    """
    root = Path(root).resolve()
    manifest = manifests.read(root)
    if manifest is None:
        raise Stop(
            "ここには，導入された道具が有りません（目録 {} が無い）：{}．何も消していません．"
            "uninstall は，道具を導入したリポジトリの中の道具で打ってください".format(manifests.MANIFEST, root)
        )
    modified, _missing = manifests.differing(root, manifest)
    cfg = _config(root)
    # リンクになっているファイルは，下で，リンクそのものだけが消える．途中のフォルダがリンクの時は，
    # そこを通して消すと，リンクの先のファイルが消えるので，止まる
    _stop_if_linked(root, manifests.entries(manifest), "リンクの先の物を消さない為に，何も消していません", leaf=False)
    # 消すファイルと，そのファイルの親のフォルダを空なら消してよい範囲（この外のフォルダは消さない）．
    # 消す順に並べる：出力，キャッシュ，目録に載った物．削除が済んだ印になる目録は，最後に消す
    doomed = {}
    for out in _output_folders(cfg):
        inside = out == root or root in out.parents
        for file in _outputs(cfg, out):
            doomed.setdefault(file, root if inside else out.parent)
    for file in _caches(root):
        doomed.setdefault(file, root)
    absent = {}  # 目録に載っているが，既に無い物．親のフォルダが空なら，それは消す
    for path in sorted(manifests.entries(manifest)):
        # リンクに置き換えられた物（先が無い物，フォルダを指す物を含む）は，リンクそのものが消える
        if (root / path).is_file() or (root / path).is_symlink():
            doomed.setdefault(root / path, root)
        elif not os.path.lexists(str(root / path)):
            absent[root / path] = root
    doomed[root / manifests.MANIFEST] = doomed.pop(root / manifests.MANIFEST, root)
    emptied = _emptied(doomed, absent)
    if apply:
        if modified and not include_modified:
            lines = ["利用者が直したファイルが在ります．何も消していません"]
            lines += ["  {}".format(path) for path in modified]
            lines.append("直されたファイルも消す時は，`--apply --include-modified` を付けて打ち直してください")
            raise Stop("\n".join(lines), data={"modified": modified})
        removed = []
        try:
            for file in doomed:
                os.remove(str(file))
                removed.append(file)
        except OSError as error:
            raise Stop(
                "消せませんでした（{}）．ここまでに消したファイルは {} 個です．"
                "原因を除いてから，同じ命令を打ち直してください".format(error, len(removed))
            )
        for folder in list(emptied):
            try:
                folder.rmdir()
            except OSError:
                emptied.remove(folder)
    return {
        "root": str(root),
        "applied": bool(apply),
        "files": sorted(_shown(root, file) for file in doomed),
        "folders": sorted(_shown(root, folder) for folder in emptied),
        "modified": modified,
        "remaining": _remaining(root, doomed),
    }


def _shown(root, path):
    """根の中の経路は根からの相対（区切りは `/`）で，根の外の経路は絶対の経路で表す"""
    return path.relative_to(root).as_posix() if root in path.parents else str(path)


def _config(root):
    """根 `root` の設定．出力先と，利用者の物（モジュールの根，`sfk.toml`）の在り処を知る為に読む"""
    try:
        return configs.load(root)
    except Stop as stop:
        raise Stop(
            "{}\nuninstall は，出力先を知る為に設定を読みます．何も消していません．"
            "sfk.toml を直してから，打ち直してください".format(stop.reason),
            data=stop.data,
        )


def _output_folders(cfg):
    """道具が出力を書いた事が有り得るフォルダ：設定の出力先と，既定の出力先"""
    folders = [Path(os.path.normpath(str(cfg.out)))]
    if cfg.root / configs.DEFAULT_OUT not in folders:
        folders.append(cfg.root / configs.DEFAULT_OUT)
    return folders


def _outputs(cfg, out):
    """出力先 `out` の，道具が作った出力：前回書いた物の一覧に載っていて今も在るファイルと，
    一覧のファイル自身．一覧が無ければ，何も返さない（その出力先には触れない）．
    一覧に載っていても，リンクを通って届く物は，返さない（リンクの先の物を消さない）．
    一覧が壊れている時と，出力ではない物（利用者の物，道具の物）を指す時は，`output.owned` が止める"""
    listing = out / output.LIST
    if not listing.is_file():
        return []
    names = output.owned(cfg, out, hint=_LIST_HINT)
    # 途中のフォルダがリンクに替わった物は，リンクの先の物なので，消さない
    return [out / name for name in names if output.is_direct(out, name) and (out / name).is_file()] + [listing]


def _caches(root):
    """根 `root` の `sfk/` の中の，Python が作ったキャッシュ（`__pycache__/` の中の `*.pyc`）．`uninstall` が消す．
    リンクになっているフォルダの中には入らない（リンクを通って届く物には触れない）．
    モジュールの根は `sfk/` と重ならない（重なる設定は，設定の誤りで止まる）ので，ここに利用者のモジュールの物は無い"""
    found = []
    for folder, _dirs, names in os.walk(str(root / manifests.TOOL_DIR)):
        if os.path.basename(folder) == "__pycache__":
            found += [Path(folder) / name for name in sorted(names) if name.endswith(".pyc")]
    return sorted(found)


def _tool_caches(root, *listed):
    """根 `root` の，道具の物を置くフォルダの，Python が作ったキャッシュ（根からの相対．名前順）．`update` が消す

    道具の物を置くフォルダとは，目録 `listed`（導入先の，更新の前の目録と，配布元の目録）のどれかの `files` に
    載った経路の，親のフォルダである．キャッシュは，その直下の `__pycache__/` の中の `*.pyc`．
    出力先の中と，利用者が `sfk/` に足したフォルダの中のキャッシュは，ここに入らない．利用者が，道具の物を置く
    フォルダに直に足した Python のファイルのキャッシュは，道具の物のキャッシュと同じフォルダに入るので，ここに入る．
    リンクを通って届く物（途中のフォルダか，`__pycache__/` がリンク）と，リンクになっているキャッシュは，返さない"""
    folders = {path.rpartition("/")[0] + "/__pycache__" for manifest in listed for path in manifest["files"]}
    found = []
    for folder in sorted(folders):
        if _links(root, [folder]) or not (root / folder).is_dir():
            continue
        for name in os.listdir(str(root / folder)):
            file = root / folder / name
            if name.endswith(".pyc") and file.is_file() and not file.is_symlink():
                found.append(folder + "/" + name)
    return sorted(found)


def _emptied(doomed, absent):
    """`doomed`（消すファイル → 親のフォルダを消してよい範囲）を消すと空になるフォルダを，深い順で返す．
    `absent`（既に無い道具の物 → 範囲）の親のフォルダも，空なら返す．
    範囲そのものと，その外のフォルダは返さない"""
    gone = set(doomed)
    candidates = set()
    for file, bound in list(doomed.items()) + list(absent.items()):
        for folder in file.parents:
            if bound not in folder.parents:
                break
            if folder.is_dir():
                candidates.add(folder)
    emptied = []
    for folder in sorted(candidates, key=lambda f: (-len(f.parts), str(f))):
        if all(folder / name in gone for name in os.listdir(str(folder))):
            gone.add(folder)
            emptied.append(folder)
    return emptied


def _remaining(root, doomed):
    """`sfk/` の中の，消さない（利用者が足した）ファイル．根からの相対．名前順"""
    found = []
    for folder, _dirs, names in os.walk(str(root / manifests.TOOL_DIR)):
        found += [Path(folder) / name for name in names if Path(folder) / name not in doomed]
    return sorted(file.relative_to(root).as_posix() for file in found)
