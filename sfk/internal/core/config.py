"""設定：`sfk.toml` と既定値から，確かめ済みの設定を作る

入口は `load()` の 1 つだけである．設定を使う部品は，次のように書く

    from core.config import load

    cfg = load()

`load()` は，リポジトリの根の `sfk.toml` を読み，書かれていない項目を下の既定値（`DEFAULTS`）
で補い，全ての項目を確かめてから設定を返す．`sfk.toml` が無ければ，全て既定値になる．
設定に誤りが在る時は，黙って既定値に落とさず，`Stop` を投げる（終了コード 2．文は項目を名指す）．
返った設定は確かめ済みなので，使う側で確かめ直す必要は無い

    cfg.format          書式の版（整数）
    cfg.modules         モジュールの根（絶対の経路．在るかどうかは，ここでは確かめない）
    cfg.bib             文献の .bib（絶対の経路．在る事は確かめ済み．設定に無ければ None）
    cfg.refs            文献の PDF のフォルダ（絶対の経路．在るかどうかは，ここでは確かめない．無くてもよい）
    cfg.out             出力先（絶対の経路．在るかどうかは，ここでは確かめない）
    cfg.title           依存図の頁の題（ブラウザのタブに出る）
    cfg.attributes      属性の一覧．並び順が図の段の順．各々が .name .color .dark .prefix
    cfg.levels          段の一覧．低い順（先頭が，検証の行が無い時の段）．各々が .name .color .dark
    cfg.not_applicable  対象外．.name .color .dark
    cfg.methods         方法の一覧．各々が .name .level（.level は段の名前．段に在る事は確かめ済み）
    cfg.verify          自動検証が検証の行に書く方法の語（方法の符号 → 語 の辞書）．3 つの符号の全てを持つ
    cfg.macros          数式のマクロ（名前 → 中身 の辞書）．既定のマクロに，設定のマクロを足した物
    cfg.root            リポジトリの根．cfg.file は `sfk.toml` の経路，cfg.exists はそれが在るか
    cfg.as_dict()       `sfk.toml` と同じ形の辞書（`config` の表示の元）

- `.dark`（暗い表示の色）と `.prefix`（フォルダ名の接頭辞）は任意の項目で，書かれていなければ None
- 経路（`modules` `bib` `refs` `out`）は，リポジトリの根からの相対で読む
- 一覧（`[[attribute]]` `[[level]]` `[[method]]`）と `[not_applicable]` は，書いた時に既定を
  丸ごと置き換える．`[macros]` だけは既定に足し，同じ名前は上書きする
- `[verify]` は，書いた符号の語だけを替え，書かれていない符号は既定の語のままにする．符号は
  `DEFAULTS` の `verify` に在る 3 つで，他の符号は誤り．語が方法（`cfg.methods`）のどれかに当たるかは，
  **ここでは確かめない**．確かめるのは，その語で行を書く時（`verify` と `record`）で，語を引く
  `confidence.py` の `method_word` が行う．方法の一覧を置き換えていて `[verify]` を書いていない設定でも，
  `check` `graph` `stamp` `config` を止めない為である
- 文字列の項目は，空（空白だけを含む）にできない．空でよいのは，マクロの中身だけである
- モジュールの根は，道具のフォルダ（`sfk/`）と重ねられない（同じ，その中，それを含む，のどれも誤り）．
  道具は `sfk/` に書き，モジュールの根の下には書かないので，重なると，この 2 つが両立しない
- 文献の PDF のフォルダ（`refs`）は，無くてもよい（文献の PDF が 1 つも無いのと同じ）．誤りにするのは，
  ファイルを指す，リポジトリの根の外を指す，`sfk/` と重なる，モジュールの根と重なる，の 4 つである
- 設定を読むだけで，何も書かない

TOML は，標準ライブラリに `tomllib` が在れば（`python3` 3.11 以上）それで読み，無ければ
同梱の `tomli`（`vendor/tomli/`）で読む
"""
import importlib.util
import sys
from collections import namedtuple

from core.common import INTERNAL, ROOT, TOOL, Stop

# 書式の版（モジュールの書き方の版）．この道具が書く版で，目録（`manifest.py`）にも，これが載る
FORMAT = 1
# この道具が読める書式の版
FORMATS = (FORMAT,)

# 既定の出力先（リポジトリの根からの相対）．目録に載せない所（`manifest.py`）と，
# `uninstall` が出力を探す所（`installer.py`）も，これを見る
DEFAULT_OUT = "sfk/out"

# 既定値．`sfk.toml` と同じ形で書く．`bib` は既定では無い
DEFAULTS = {
    "format": FORMAT,
    "modules": "modules",
    "refs": "refs",
    "out": DEFAULT_OUT,
    "title": "依存図",
    # 属性と色．「先行結果」は「結果」と同じ色相で，彩度を落として目立たなくした色なので，「結果」の次に並べる．
    # 暗い表示では地が暗いので，灰と青を明るい段に変える
    "attribute": [
        {"name": "共通認識", "color": "#6b7280", "dark": "#9aa3ae"},
        {"name": "定義", "color": "#1b64be", "dark": "#2f7fe0"},
        {"name": "補題", "color": "#a8641a", "dark": "#a8641a"},
        {"name": "結果", "color": "#00b894", "dark": "#00b894"},
        {"name": "先行結果", "color": "#7aa99c", "dark": "#6f9d91"},
        {"name": "解釈", "color": "#c2408a", "dark": "#c2408a"},
    ],
    "level": [
        {"name": "未検証", "color": "#dc3c3d"},
        {"name": "数値実験", "color": "#fbb315"},
        {"name": "手計算・文献との一致確認", "color": "#0aac23"},
        # 最も高い段．青は，暗い表示では地に沈むので，明るい段に変える
        {"name": "機械検証", "color": "#1a73e8", "dark": "#4b93f5"},
    ],
    "not_applicable": {"name": "対象外", "color": "#9ca3af", "dark": "#8b93a0"},
    # 検証の行の方法が，ここの名前を含めば，その段に当たる
    "method": [
        {"name": "手計算", "level": "手計算・文献との一致確認"},
        {"name": "文献との一致", "level": "手計算・文献との一致確認"},
        {"name": "定義との一致", "level": "手計算・文献との一致確認"},
        {"name": "記法との一致", "level": "手計算・文献との一致確認"},
        {"name": "レビュー済", "level": "手計算・文献との一致確認"},
        {"name": "機械検証", "level": "機械検証"},
        {"name": "数値実験", "level": "数値実験"},
        {"name": "数値計算", "level": "数値実験"},
    ],
    # 自動検証が，検証の行に書く方法の語．方法の符号 → 語．符号は道具に固定で，ここに在る 3 つである
    "verify": {"derivation": "手計算", "numerical": "数値実験", "literature": "文献との一致確認"},
    # KaTeX に無い命令．依存図の頁で KaTeX に渡す
    "macros": {
        "\\dd": "\\mathop{}\\!\\mathrm{d}{#1}",
        "\\dv": "\\frac{\\mathrm{d}#1}{\\mathrm{d}#2}",
        "\\abs": "\\left|#1\\right|",
        "\\norm": "\\left\\|#1\\right\\|",
        "\\comm": "\\left[#1,#2\\right]",
        "\\acomm": "\\left\\{#1,#2\\right\\}",
        "\\order": "\\mathcal{O}\\left(#1\\right)",
        "\\Tr": "\\operatorname{Tr}",
        "\\tr": "\\operatorname{tr}",
        "\\ut": "\\mathbf{1}",
        "\\sgn": "\\mathrm{sgn}",
    },
}

# 根に書ける項目と，その型
SCALARS = {"format": int, "modules": str, "bib": str, "refs": str, "out": str, "title": str}
# 表に書ける項目：（要る項目，任意の項目）．値は全て文字列
TABLES = {
    "attribute": (("name", "color"), ("dark", "prefix")),
    "level": (("name", "color"), ("dark",)),
    "not_applicable": (("name", "color"), ("dark",)),
    "method": (("name", "level"), ()),
}
LISTS = ("attribute", "level", "method")
KNOWN = tuple(SCALARS) + ("attribute", "level", "not_applicable", "method", "verify", "macros")

Attribute = namedtuple("Attribute", "name color dark prefix")
Level = namedtuple("Level", "name color dark")
Method = namedtuple("Method", "name level")


class Config:
    """確かめ済みの設定．作るのは `load()` だけ．項目の説明は，このファイルの冒頭"""

    def __init__(self, root, exists, data):
        self.root = root
        self.file = root / "sfk.toml"
        self.exists = exists
        self._data = data
        self.format = data["format"]
        self.modules = root / data["modules"]
        self.bib = root / data["bib"] if "bib" in data else None
        self.refs = root / data["refs"]
        self.out = root / data["out"]
        self.title = data["title"]
        self.attributes = [
            Attribute(a["name"], a["color"], a.get("dark"), a.get("prefix")) for a in data["attribute"]
        ]
        self.levels = [Level(v["name"], v["color"], v.get("dark")) for v in data["level"]]
        na = data["not_applicable"]
        self.not_applicable = Level(na["name"], na["color"], na.get("dark"))
        self.methods = [Method(m["name"], m["level"]) for m in data["method"]]
        self.verify = dict(data["verify"])
        self.macros = dict(data["macros"])

    def as_dict(self):
        """`sfk.toml` と同じ形の辞書．経路は書かれた通りの文字列．書かれていない任意の項目は無い"""
        out = dict(self._data)
        for key in LISTS:
            out[key] = [dict(entry) for entry in out[key]]
        out["not_applicable"] = dict(out["not_applicable"])
        out["verify"] = dict(out["verify"])
        out["macros"] = dict(out["macros"])
        return out


def load(root=ROOT):
    """`root`（省けばリポジトリの根）の `sfk.toml` と既定値から，確かめ済みの設定を作る"""
    file = root / "sfk.toml"
    exists = file.is_file()
    written = _read(file) if exists else {}
    return Config(root, exists, _checked(root, written))


# ここから下は，このファイルの中だけで使う


def _stop(item, label, text):
    """設定の誤りで止まる．`item` は機械向けの項目の名前（`--json` の `item` の欄），`label` は人向け"""
    raise Stop("設定（sfk.toml）の誤りです：{}：{}".format(label, text), data={"item": item})


def _toml():
    """TOML を読む部品を返す：標準ライブラリの `tomllib`，無ければ同梱の `tomli`"""
    try:
        import tomllib

        return tomllib
    except ImportError:
        pass
    folder = INTERNAL / "vendor" / "tomli"
    if not (folder / "__init__.py").is_file():
        raise Stop(
            "同梱の tomli が有りません：{}．この python3（3.11 未満）で sfk.toml を読むのに要ります．"
            "道具を入れ直してください".format(folder)
        )
    # 他所の `tomli` と取り違えないように，経路を指して，別の名前で読む
    name = "_sfk_tomli"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            name, str(folder / "__init__.py"), submodule_search_locations=[str(folder)]
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            del sys.modules[name]
            raise
    return sys.modules[name]


def _read(file):
    """`sfk.toml` を TOML として読んで，辞書を返す"""
    toml = _toml()
    try:
        text = file.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Stop("設定（sfk.toml）を読めません：UTF-8 で保存してください")
    try:
        return toml.loads(text)
    except toml.TOMLDecodeError as error:
        raise Stop("設定（sfk.toml）を TOML として読めません：{}".format(error))


def _type_name(value):
    names = [(bool, "真偽の値"), (str, "文字列"), (int, "整数"), (float, "小数"), (list, "配列"), (dict, "表")]
    return next((name for kind, name in names if isinstance(value, kind)), "日付や時刻")


def _typed(value, kind, item, label):
    """型を確かめる．真偽の値は整数として受けない"""
    if type(value) is not kind:
        want = {str: "文字列", int: "整数", list: "表の配列", dict: "表"}[kind]
        _stop(item, label, "{}で書いてください（今は{}）".format(want, _type_name(value)))
    return value


def _filled(value, item, label, hint):
    """文字列が空（空白だけを含む）でない事を確かめる．`hint` は直し方"""
    if not value.strip():
        _stop(item, label, "空の文字列です．{}".format(hint))
    return value


def _entry(value, table, item, label):
    """属性・段・対象外・方法の 1 つ分の表を確かめて，写しを返す"""
    required, optional = TABLES[table]
    _typed(value, dict, item, label)
    for key in value:
        if key not in required + optional:
            _stop(
                "{}.{}".format(item, key),
                "{} の `{}`".format(label, key),
                "知らない項目です．ここに書けるのは {}".format(" ".join(required + optional)),
            )
    for key in required:
        if key not in value:
            _stop("{}.{}".format(item, key), "{} の `{}`".format(label, key), "この項目が要ります")
    for key in value:
        _typed(value[key], str, "{}.{}".format(item, key), "{} の `{}`".format(label, key))
        hint = "値を書いてください" if key in required else "値を書くか，この行を消してください"
        _filled(value[key], "{}.{}".format(item, key), "{} の `{}`".format(label, key), hint)
    # 項目の順を，書かれた順でなく，決まった順に揃える
    return {key: value[key] for key in required + optional if key in value}


def _entries(written, table):
    """`[[属性など]]` の一覧を確かめる．書かれていなければ既定の一覧"""
    if table not in written:
        return [dict(entry) for entry in DEFAULTS[table]]
    label = "`[[{}]]`".format(table)
    entries = _typed(written[table], list, table, label)
    return [
        _entry(value, table, "{}[{}]".format(table, i), "{} の {} つ目".format(label, i + 1))
        for i, value in enumerate(entries)
    ]


def _no_duplicates(names, what="名前"):
    """`names` は（名前，機械向けの項目，人向けの項目）の一覧．同じ名前が 2 度出たら止まる"""
    seen = set()
    for name, item, label in names:
        if name in seen:
            _stop(item, label, "{0}「{1}」が重複しています．どちらかを，別の{0}にしてください".format(what, name))
        seen.add(name)


def _words(written):
    """`[verify]`（方法の符号 → 検証の行に書く方法の語）を確かめる．書かれていない符号は既定の語

    語が設定の方法のどれかに当たるかは，ここでは確かめない（このファイルの冒頭）
    """
    words = dict(DEFAULTS["verify"])
    if "verify" not in written:
        return words
    for code, word in _typed(written["verify"], dict, "verify", "`[verify]`").items():
        item, label = "verify.{}".format(code), "`[verify]` の `{}`".format(code)
        if code not in words:
            _stop(item, label, "知らない方法の符号です．ここに書けるのは {}".format(" ".join(words)))
        hint = "語を書くか，この行を消してください（消すと，既定の {} になります）".format(words[code])
        _filled(_typed(word, str, item, label), item, label, hint)
        # 語は，検証の行「- 検証者, 方法の語（レポート `経路`）, 日付, 印」の中に，そのまま書かれる
        if "`" in word or any(ch < " " or ch == "\x7f" for ch in word):
            _stop(item, label, "検証の行に書けない字を含んでいます．改行・タブとバッククォートを除いてください")
        words[code] = word
    return words


def _is_under(path, folder):
    """`path` が，`folder` と同じか，その中に在るか（リンクは辿って比べる）"""
    path, folder = path.resolve(), folder.resolve()
    return path == folder or folder in path.parents


def _checked(root, written):
    """読んだ辞書を確かめ，既定値で補って，`sfk.toml` と同じ形の辞書を返す"""
    for key in written:
        if key not in KNOWN:
            _stop(key, "`{}`".format(key), "知らない項目です．書ける項目は {}".format(" ".join(KNOWN)))
    data = {}
    for key, kind in SCALARS.items():
        if key in written:
            data[key] = _typed(written[key], kind, key, "`{}`".format(key))
            if kind is str:
                default = "既定の {} になります".format(DEFAULTS[key]) if key in DEFAULTS else "無しになります"
                _filled(data[key], key, "`{}`".format(key), "値を書くか，この行を消してください（消すと，{}）".format(default))
        elif key in DEFAULTS:
            data[key] = DEFAULTS[key]
    if data["format"] not in FORMATS:
        _stop(
            "format",
            "`format`",
            "知らない書式の版です：{}．この道具が読める版は {}".format(
                data["format"], " ".join(str(v) for v in FORMATS)
            ),
        )
    # 道具は sfk/ に書き，モジュールの根の下には書かない．重なると，この 2 つが両立しない
    modules, tool = root / data["modules"], root / TOOL.name
    if _is_under(modules, tool) or _is_under(tool, modules):
        _stop(
            "modules",
            "`modules`",
            "モジュールの根（{}）が，道具のフォルダ sfk/ と重なっています（同じか，その中か，それを含む）．"
            "モジュールの根は，sfk/ の外の，別のフォルダ（例：modules）にしてください".format(data["modules"]),
        )
    if "bib" in data and not (root / data["bib"]).is_file():
        _stop(
            "bib",
            "`bib`",
            "ファイルが有りません：{}．経路は，リポジトリの根（sfk/ の 1 つ上）からの相対で書きます".format(
                data["bib"]
            ),
        )
    # 文献の PDF のフォルダは，利用者の物である．無くてもよいが，リポジトリの中の，道具の物ともモジュールとも
    # 重ならないフォルダでなければならない
    refs = root / data["refs"]
    if refs.exists() and not refs.is_dir():
        _stop(
            "refs",
            "`refs`",
            "フォルダでは有りません：{}．文献の PDF を置くフォルダを，リポジトリの根（sfk/ の 1 つ上）からの"
            "相対で書いてください".format(data["refs"]),
        )
    if not _is_under(refs, root):
        _stop(
            "refs",
            "`refs`",
            "文献の PDF のフォルダ（{}）が，リポジトリの根の外を指しています．リポジトリの中のフォルダ"
            "（例：refs）にしてください".format(data["refs"]),
        )
    if _is_under(refs, tool) or _is_under(tool, refs):
        _stop(
            "refs",
            "`refs`",
            "文献の PDF のフォルダ（{}）が，道具のフォルダ sfk/ と重なっています（同じか，その中か，それを含む）．"
            "sfk/ の外の，別のフォルダ（例：refs）にしてください".format(data["refs"]),
        )
    if _is_under(refs, modules) or _is_under(modules, refs):
        _stop(
            "refs",
            "`refs`",
            "文献の PDF のフォルダ（{}）が，モジュールの根（{}）と重なっています（同じか，その中か，それを含む）．"
            "モジュールの根の外の，別のフォルダ（例：refs）にしてください".format(data["refs"], data["modules"]),
        )

    for table in LISTS:
        data[table] = _entries(written, table)
    if "not_applicable" in written:
        data["not_applicable"] = _entry(
            written["not_applicable"], "not_applicable", "not_applicable", "`[not_applicable]`"
        )
    else:
        data["not_applicable"] = dict(DEFAULTS["not_applicable"])

    if not data["level"]:
        _stop("level", "`[[level]]`", "段が 1 つも有りません．段を 1 つ以上書くか，`level` を消して既定に戻してください")
    for table in LISTS:
        _no_duplicates(
            (entry["name"], "{}[{}].name".format(table, i), "`[[{}]]` の {} つ目の `name`".format(table, i + 1))
            for i, entry in enumerate(data[table])
        )
    # 接頭辞は，フォルダ名から属性を決める．2 つの属性に同じ接頭辞は書けない
    _no_duplicates(
        (
            (entry["prefix"], "attribute[{}].prefix".format(i), "`[[attribute]]` の {} つ目の `prefix`".format(i + 1))
            for i, entry in enumerate(data["attribute"])
            if "prefix" in entry
        ),
        what="接頭辞",
    )
    # 対象外は，段と並んで確度の値になるので，段と同じ名前にできない
    level_names = [entry["name"] for entry in data["level"]]
    if data["not_applicable"]["name"] in level_names:
        _stop(
            "not_applicable.name",
            "`[not_applicable]` の `name`",
            "名前「{}」が段と重複しています".format(data["not_applicable"]["name"]),
        )
    for i, entry in enumerate(data["method"]):
        if entry["level"] not in level_names and "method" not in written:
            # 段を変えたのに方法を書いていない時は，既定の方法が，無くなった段を指す
            _stop(
                "method",
                "`[[method]]`",
                "既定の方法「{}」の `level` が，段に無い名前を指しています：{}．`[[level]]` を変えた時は，"
                "`[[method]]` も書いて，方法を新しい段（{}）に対応させてください".format(
                    entry["name"], entry["level"], " ".join(level_names)
                ),
            )
        if entry["level"] not in level_names:
            _stop(
                "method[{}].level".format(i),
                "`[[method]]` の {} つ目（{}）の `level`".format(i + 1, entry["name"]),
                "段に無い名前を指しています：{}．段は {}".format(entry["level"], " ".join(level_names)),
            )

    data["verify"] = _words(written)

    macros = dict(DEFAULTS["macros"])
    if "macros" in written:
        _typed(written["macros"], dict, "macros", "`[macros]`")
        for name, body in written["macros"].items():
            _filled(name, "macros", "`[macros]` の名前", "マクロの名前（`\\RR` など）を書いてください")
            macros[name] = _typed(body, str, "macros.{}".format(name), "`[macros]` の `{}`".format(name))
    data["macros"] = macros
    return data
