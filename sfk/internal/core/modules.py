"""モジュールの読み取り：モジュールの根と設定から，モジュールの一覧と，読み取りの時点の検査の結果を作る

入口は `read(cfg)` の 1 つだけである

    from core import modules
    from core.config import load

    found = modules.read(load())
    found.modules    読み取ったモジュール（下の `Module`）の一覧．名前の順
    found.skipped    読まなかったフォルダの名前の一覧（正本が無い，名前が重複している）
    found.findings   読み取りの時点の検査の結果（`codes.py` の `Finding`）の一覧

モジュールの根が無い時は，`Stop` を投げる（終了コード 2）．読むだけで，何も書かない

名指されたモジュールを引く入口が，もう 1 つ在る．モジュールを名前で受けるサブコマンド（`stamp` `verify` `record`）
が使う．名指された名前のモジュールが無い時の止まり方は，ここの 1 か所に在る

    by_name = modules.by_name(found.modules, ["甲", "乙"])   名前 → `Module` の辞書（全てのモジュール）．
                                                            名指した名前に，無い物が在れば `Stop`

読み方

- モジュールの根の直下のフォルダで，モジュール名と同じ名前の `.md`（正本）を持つ物を，
  1 つのモジュールとして読む．`.` で始まるフォルダと，根の直下のファイルは読まない
- フォルダ名は，そのままモジュール名である．設定の属性に `prefix` が在る時だけ，
  `<接頭辞>_<モジュール名>` の形のフォルダ名から接頭辞を外す
- 節は見出し 2（`## `）で分ける．書式が定める節は下の `SECTIONS` の 9 つで，名前は設定では変えられない

ここで読む節は，属性・要約・前提・導出・主張・添付である．検証（著者検証・第三者検証）と
文献の節は，在るか無いかだけを見て，生の中身を `Module.sections` に渡す．それらを読むのは，
確度の部品と文献の部品である．それらの部品は，下の `is_none` と `bullets` で節を読み，
自分の読みを，`Module` の決まった属性（下の `Module` の説明の「後から埋まる属性」）に入れる

依存（参照先が在るか，循環していないか）は，ここでは見ない．依存の部品（`depend.py`）が見る
"""
import os
import re
from collections import namedtuple
from urllib.parse import unquote

from core import codes
from core.common import Stop

# 書式が定める節．書式の説明に書く順
SECTIONS = ("属性", "要約", "前提", "導出", "主張", "著者検証", "第三者検証", "添付", "文献")
# 無くてもよい節．無い時は「なし」と同じに扱う
OPTIONAL = ("要約", "添付", "文献")
# 空である事を「なし」と書く節（必須の節のうち，属性の他）．見出しだけの時は，「なし」と同じに読んで，警告する
NONE_WRITTEN = ("前提", "導出", "主張", "著者検証", "第三者検証")
# 本文として頁に出る節．画像と，表の中の数式は，ここを見る
BODY = ("要約", "前提", "導出", "主張")
# 節が空である事を表す語
NONE = "なし"

Reading = namedtuple("Reading", "modules skipped findings")


class Module:
    """読み取ったモジュールの 1 つ

    - `name`：モジュール名（フォルダ名から，設定に在る接頭辞を外した物）
    - `folder`：フォルダ（絶対の経路）．`prefix` は，フォルダ名から外した接頭辞（無ければ `None`）
    - `file`：正本（絶対の経路）．`path` は，リポジトリの根からの相対の経路（区切りは `/`）
    - `title`：見出し 1（無ければ `None`）
    - `sections`：節の名前 → 生の中身（前後の空行を除いた文字列）．書式が定める節のうち，
      在った物だけを持つ．同じ節が 2 つ在る時は，先の物
    - `unknown`：書式に無い節の一覧．1 つが `(節の名前, 生の中身)`．書かれた順．同じ名前の節が 2 つ在れば，両方を持つ
    - `attribute`：属性（書かれた通りの文字列．設定に在るとは限らない）
    - `summary`：要約（無ければ空の文字列）
    - `premises`：前提の一覧（下の `Premise`）．書かれた順
    - `derivation` `claim`：導出と主張の本文（`.md` の文字のまま．「なし」の時は空の文字列）
    - `attachments`：添付の行の一覧（下の `Attachment`）
    - `unlisted`：フォルダに在って，添付の節に書かれていないファイルの名前の一覧

    後から埋まる属性．ここ（読み取り）では `None` のままで，検査の全体（`checker.check`）が呼ぶ部品が埋める．
    `checker.check` が返したモジュールでは，全て埋まっている．`modules.read` だけを呼んだ時は `None`

    - `verification`：検証の行を読んだ結果．`{"author": [Row, …], "third": [Row, …]}`（書かれた順）．
      埋めるのは確度の部品（`confidence.analyse`）．`Row` と鍵（`KINDS`）は `confidence.py`
    - `confidence`：確度．`{"author": 名前, "third": 名前}`（段の名前か，対象外の名前）．埋めるのは同じく確度の部品
    - `stamp`：今の検証の印（`"@a1b2c3d4"`）．埋めるのは確度の部品（作るのは `stamps.py`）
    - `references`：引いた文献の一覧（`bibliography.py` の `Reference`．書かれた順）．
      埋めるのは文献の部品（`bibliography.analyse`）

    前提の `Premise.missing` は，依存の部品（`depend.analyse`）が決める
    """

    def __init__(self, name, folder, file, path, prefix):
        self.name = name
        self.folder = folder
        self.file = file
        self.path = path
        self.prefix = prefix
        self.title = None
        self.sections = {}
        self.unknown = []
        self.attribute = ""
        self.summary = ""
        self.premises = []
        self.derivation = ""
        self.claim = ""
        self.attachments = []
        self.unlisted = []
        # 後から埋まる属性（上の説明）
        self.verification = None  # confidence.analyse
        self.confidence = None  # confidence.analyse
        self.stamp = None  # confidence.analyse
        self.references = None  # bibliography.analyse

    def body(self, section):
        """節の中身．節が無い時と「なし」の時は，空の文字列"""
        text = self.sections.get(section, "")
        return "" if is_none(text) else text


class Premise:
    """前提の 1 つ．他のモジュールへの参照（`ref` がモジュール名）か，地の文（`text`）

    - `bullet`：箇条書きの行に書かれていたか（地の文の塊なら偽）
    - `missing`：参照先に線を引けなかったか（参照先が無い，自分自身）．依存の部品が決める
    """

    def __init__(self, ref=None, text=None, bullet=True):
        self.ref = ref
        self.text = text
        self.bullet = bullet
        self.missing = False


# 添付の行．`text` は行の全体（説明とファイル名），`files` はバッククォートで囲まれたファイル名の一覧
Attachment = namedtuple("Attachment", "text files")


def read(cfg):
    """設定 `cfg` のモジュールの根を読む．このファイルの冒頭を見よ"""
    root = cfg.modules
    if not root.is_dir():
        shown = relative(root, cfg.root)
        raise Stop(
            "モジュールの根が有りません：{0}．最初のモジュールは，雛形 sfk/TEMPLATE.md を "
            "{0}/<モジュール名>/<モジュール名>.md に写し，見出し 1 を `# <モジュール名>` に直して作ります"
            "（書き方は sfk/FORMAT.md）．モジュールを別のフォルダに置いている時は，"
            "sfk.toml の `modules` に，その経路を書いてください".format(shown)
        )
    prefixes = [a.prefix for a in cfg.attributes if a.prefix]
    folders = [p for p in root.iterdir() if p.is_dir() and not p.name.startswith(".")]
    named = [(_split_folder_name(p.name, prefixes), p) for p in folders]
    modules, skipped, findings, seen = [], [], [], {}
    # 接頭辞を外した名前の順に読む（フォルダ名の接頭辞を変えても，並びが変わらないように）
    for (prefix, name), folder in sorted(named, key=lambda item: (item[0][1], item[1].name)):
        file = folder / (name + ".md")
        if not file.is_file():
            skipped.append(folder.name)
            if any(p.suffix == ".md" for p in folder.iterdir() if p.is_file()):
                findings.append(
                    codes.FOLDER_WITHOUT_MODULE.at_path(
                        relative(folder, cfg.root) + "/", folder=folder.name, name=name
                    )
                )
            continue
        module = Module(name, folder, file, relative(file, cfg.root), prefix)
        if name in seen:
            skipped.append(folder.name)
            findings.append(codes.MODULE_DUPLICATE.at(module, first=seen[name], second=folder.name))
            continue
        seen[name] = folder.name
        _read_module(module, cfg, findings)
        modules.append(module)
    return Reading(modules, sorted(skipped), findings)


def by_name(modules, names):
    """モジュールの一覧 `modules` を，名前 → `Module` の辞書にして返す．名指された名前 `names` に，
    無い名前が在れば `Stop`（終了コード 2．`--json` の `unknown` の欄に，無かった名前の一覧．書かれた順）"""
    found = {module.name: module for module in modules}
    unknown = [name for name in dict.fromkeys(names) if name not in found]
    if unknown:
        raise Stop(
            "モジュールが有りません：{}．モジュール名は，正本のファイル名から .md を除いた物です．"
            "在るモジュールの名前は，名前を書かずに `python3 sfk stamp` と打つと並びます".format("，".join(unknown)),
            data={"unknown": unknown},
        )
    return found


# ---- 節を読む補助．確度の部品と文献の部品も使う ----


def relative(path, root):
    """リポジトリの根 `root` からの相対の経路．区切りは `/`（検査の文と JSON に出す経路の形）"""
    return os.path.relpath(str(path), str(root)).replace(os.sep, "/")


def is_none(body):
    """節の中身が空か（何も無い，「なし」，「- なし」）"""
    return body.strip() in ("", NONE, "- " + NONE)


def chunks(body):
    """節の中身を，箇条書きの項目と，その外の文の塊に分ける

    `[("item" か "prose", 文)]` を，書かれた順に返す．箇条書きの項目は，行頭の `- ` で始まる行．
    字下げした続きの行は，前の項目に足す．箇条書きの外で続く行は，空行をまたいで 1 つの塊にする
    """
    out = []
    for line in body.splitlines():
        if line.startswith("- "):
            out.append(["item", line[2:].strip()])
        elif out and out[-1][0] == "item" and line.strip() and line[:1] in " \t":
            out[-1][1] += "\n" + line.strip()
        elif out and out[-1][0] == "prose":
            out[-1][1] += "\n" + line
        elif line.strip():
            out.append(["prose", line])
    return [(kind, text.strip()) for kind, text in out]


def bullets(body):
    """節の中身を，箇条書きとして読む．`(項目の一覧, 箇条書きの外の行の一覧)` を返す"""
    parts = chunks(body)
    items = [text for kind, text in parts if kind == "item"]
    rest = [line.strip() for kind, text in parts if kind == "prose" for line in text.splitlines() if line.strip()]
    return items, rest


def brief(text, limit=60):
    """検査の文に引く為に，改行を詰めて，長い文を切る"""
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit] + "…"


# ---- 本文のコードと画像を読む補助．依存図の部品と，添付の頁の部品も使う ----

# 囲まれたコードを開く・閉じる行（``` か ~~~）
_FENCE = re.compile(r"\s*(`{3,}|~{3,})")


def in_code(lines):
    """各行が，囲まれたコード（``` や ~~~ で挟んだ行．挟む行を含む）の中かどうかを返す

    囲まれたコードの判定は，ここの 1 か所である（節の見出し，本文の画像と表，添付の頁の題が，同じ判定を使う）

    - 開く行は，``` か ~~~ が 3 つ以上で始まる行（字下げは問わない）．``` で開く行は，後ろに ` を含まない
    - 閉じる行は，開いた記号と同じ記号が，開いた数以上で始まり，後ろに何も無い行
    """
    marks, fence = [], None
    for line in lines:
        match = _FENCE.match(line)
        if fence is None:
            opens = bool(match) and not (match.group(1)[0] == "`" and "`" in line[match.end() :])
            if opens:
                fence = match.group(1)
            marks.append(opens)
        else:
            marks.append(True)
            closes = match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence)
            if closes and not line[match.end() :].strip():
                fence = None
    return marks


def without_code(body):
    """本文の行の一覧を，囲まれたコードの行と，文中のコード（`…`）を除いて返す"""
    lines = body.splitlines()
    return [_CODE_SPAN.sub("", line) for line, code in zip(lines, in_code(lines)) if not code]


def images(body):
    """本文に，画像の記法（`![説明](経路)`）で書かれた経路の一覧．書かれた順で，書かれた通りの文字列

    コードの中は読まない．生の HTML で書かれた `<img>` も読まない
    """
    found = _IMAGE.finditer("\n".join(without_code(body)))
    return [match.group(1) if match.group(1) is not None else match.group(2) for match in found]


def is_outside(path):
    """画像の経路が，リポジトリの外を指すか（`https:` などで始まる物と，`/` で始まる物）"""
    return bool(_OUTSIDE.match(path))


def image_file(folder, name):
    """画像の経路（正本のフォルダ `folder` からの相対）が指すファイル．無ければ `None`

    `%20` のように書かれた経路は，その通りの名前のファイルが無ければ，符号を文字に戻した名前で探す
    """
    for file in (folder / name, folder / unquote(name)):
        if file.is_file():
            return file
    return None


# ---- 添付の経路を見る補助．添付の頁の部品と，行が引くファイルの部品も使う ----


def quoted(text):
    """文の中の，バッククォートで囲んだ名前の一覧．書かれた順で，書かれた通りの文字列

    添付の行のファイル名と，検証の行の方法の中の経路を，同じ読み方で読む為の入口である
    """
    return _REFERENCE.findall(text)


def is_under_root(cfg, folder, name):
    """フォルダ `folder` からの経路 `name`（添付のファイル名）が，モジュールの根の下を指すか

    経路の字面で決める（`..` は畳む．リンクは辿らない）．絶対の経路でも，根の下を指せば真
    """
    root = os.path.normpath(str(cfg.modules))
    return os.path.normpath(os.path.join(str(folder), name)).startswith(root + os.sep)


# ここから下は，このファイルの中だけで使う


def _split_folder_name(folder_name, prefixes):
    """フォルダ名 → （接頭辞，モジュール名）．設定に無い接頭辞は外さず，接頭辞を `None` とする"""
    for prefix in sorted(prefixes, key=len, reverse=True):
        if folder_name.startswith(prefix + "_") and len(folder_name) > len(prefix) + 1:
            return prefix, folder_name[len(prefix) + 1 :]
    return None, folder_name


def _split_sections(text):
    """正本の文字列を，（見出し 1，見出し 1 と最初の節の間の文，[（節の名前，中身）]）に分ける

    囲まれたコードの中の `# ` `## ` は，見出しとして読まない
    """
    title, preamble, sections, current = None, [], [], None
    lines = text.splitlines()
    for line, code in zip(lines, in_code(lines)):
        if line.startswith("## ") and not code:
            current = [line[3:].strip(), []]
            sections.append(current)
        elif current is not None:
            current[1].append(line)
        elif title is None and line.startswith("# ") and not code:
            title = line[2:].strip()
        else:
            preamble.append(line)
    return title, "\n".join(preamble).strip(), [(name, "\n".join(body).strip()) for name, body in sections]


def _one_line(body):
    """1 つだけ書く節（属性・要約）を読む．（値，項目の数）を返す．箇条書きの印が付いていれば外す"""
    items, rest = bullets(body)
    if items and not rest:
        return " ".join(items[0].split()), len(items)
    return " ".join(body.split()), 1


def _read_module(module, cfg, findings):
    """正本を読んで，`module` を埋める．読み取りの時点の検査の結果を `findings` に足す"""
    data = module.file.read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        findings.append(codes.MODULE_NOT_UTF8.at(module))
        text = data.decode("utf-8", errors="replace")
    module.title, preamble, sections = _split_sections(text)

    if module.title is None:
        findings.append(codes.TITLE_MISSING.at(module, name=module.name))
    elif module.title != module.name:
        findings.append(codes.TITLE_MISMATCH.at(module, title=module.title, name=module.name))
    if preamble:
        findings.append(codes.TEXT_BEFORE_SECTIONS.at(module, text=brief(preamble)))

    for name, body in sections:
        if name not in SECTIONS:
            findings.append(codes.SECTION_UNKNOWN.at(module, section=name))
            module.unknown.append((name, body))
        elif name in module.sections:
            findings.append(codes.SECTION_DUPLICATE.at(module, section=name))
        else:
            module.sections[name] = body
    for name in SECTIONS:
        if name not in module.sections and name not in OPTIONAL:
            hint = (
                "設定に在る属性を 1 つ書きます"
                if name == "属性"
                else "中身が無い時は「{}」と書きます".format(NONE)
            )
            findings.append(codes.SECTION_MISSING.at(module, section=name, hint=hint))
    for name in NONE_WRITTEN:
        if name in module.sections and not module.sections[name].strip():
            findings.append(codes.SECTION_EMPTY.at(module, section=name, none=NONE))

    _read_attribute(module, cfg, findings)
    if not is_none(module.sections.get("要約", "")):
        module.summary, count = _one_line(module.sections["要約"])
        if count > 1:
            findings.append(codes.SUMMARY_MULTIPLE.at(module, count=count))
    _read_premises(module, findings)
    module.derivation = module.body("導出")
    module.claim = module.body("主張")
    _read_attachments(module, cfg, findings)
    for name in BODY:
        _check_body(module, module.body(name), findings)


def _read_attribute(module, cfg, findings):
    """属性の節を読み，設定の属性と，フォルダ名の接頭辞に照らす"""
    known = {a.name: a for a in cfg.attributes}
    if "属性" in module.sections:
        module.attribute, count = _one_line(module.sections["属性"])
        if count > 1:
            findings.append(codes.ATTRIBUTE_MULTIPLE.at(module, count=count))
        listed = "・".join(known)
        if not module.attribute:
            findings.append(codes.ATTRIBUTE_EMPTY.at(module, known=listed))
        elif module.attribute not in known:
            findings.append(codes.ATTRIBUTE_UNKNOWN.at(module, attribute=module.attribute, known=listed))
    # 接頭辞は属性の写しである．フォルダ名に接頭辞が在って，それが属性の物でない時だけ知らせる
    # （接頭辞が無い事は，知らせない）
    if module.prefix is not None and module.attribute in known:
        want = known[module.attribute].prefix
        if want != module.prefix:
            findings.append(
                codes.PREFIX_MISMATCH.at(
                    module,
                    folder=module.folder.name,
                    attribute=module.attribute,
                    want=(want + "_" if want else "") + module.name,
                )
            )


_REFERENCE = re.compile(r"`([^`]+)`")


def _read_premises(module, findings):
    """前提の節を読む．箇条書きの中の，バッククォートで囲んだ名前が，他のモジュールへの参照．他は地の文"""
    for kind, text in chunks(module.body("前提")):
        names = _REFERENCE.findall(text)
        if kind == "prose":
            if names:
                shown = "，".join("`{}`".format(name) for name in names)
                findings.append(codes.PREMISE_OUTSIDE_LIST.at(module, names=shown))
            module.premises.append(Premise(text=text, bullet=False))
        elif names:
            module.premises += [Premise(ref=name) for name in names]
            left = _REFERENCE.sub("", text).strip(" ，,、")
            if left:
                findings.append(codes.PREMISE_EXTRA_TEXT.at(module, text=brief(left)))
        else:
            module.premises.append(Premise(text=text))


def _read_attachments(module, cfg, findings):
    """添付の節を読む．行は「説明 `ファイル名` …」．添付の中身は読まない（在るかどうかだけを見る）"""
    items, rest = bullets(module.body("添付"))
    for line in rest:
        findings.append(codes.ATTACHMENT_OUTSIDE_LIST.at(module, text=brief(line)))
    for item in items:
        files = _REFERENCE.findall(item)
        if not files:
            findings.append(codes.ATTACHMENT_NO_FILE.at(module, text=brief(item)))
        for name in files:
            if not (module.folder / name).is_file():
                findings.append(codes.ATTACHMENT_MISSING.at(module, name=name))
            # 在っても知らせる：頁に埋める経路から，根までの階層が読める
            if os.path.isabs(name) or not is_under_root(cfg, module.folder, name):
                findings.append(codes.ATTACHMENT_OUTSIDE_MODULES.at(module, name=name))
        module.attachments.append(Attachment(item, files))
    listed = {name for attachment in module.attachments for name in attachment.files}
    module.unlisted = sorted(
        p.name
        for p in module.folder.iterdir()
        if p.is_file() and p != module.file and p.name not in listed and not p.name.startswith(".")
    )


# 文中のコード（`…`）
_CODE_SPAN = re.compile(r"(`+).+?\1")
# 画像の記法 `![説明](経路)` `![説明](経路 "題")` `![説明](<空白の在る経路>)`．説明の中の `[…]` は 1 重まで
_IMAGE = re.compile(
    r"!\[(?:[^\[\]]|\[[^\[\]]*\])*\]"
    r"\(\s*(?:<([^<>\n]*)>|((?:[^()\s]|\([^()\s]*\))+))(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^()]*\)))?\s*\)"
)
# リポジトリの外を指す経路：`https:` などで始まる物と，`/` で始まる物
_OUTSIDE = re.compile(r"[a-z][a-z0-9+.-]*:|/", re.I)
# 表の，見出しの行と中身の行を分ける行（`|---|:-:|` など）．引用（`>`）の中でもよい
_TABLE_RULE = re.compile(r"[\s>]*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
# 文中の数式 `$…$`．開く `$` の直後と，閉じる `$` の直前は，空白でない．閉じる `$` の直後は，数字でない
_MATH = re.compile(r"(?<!\\)\$(?!\s)((?:\\.|[^$\\])+?)(?<!\s)\$(?!\d)")


def _check_body(module, body, findings):
    """本文の節の中身を見る：画像のファイルが在るか，表の中の数式に `|` が直に書かれていないか

    囲まれたコードと，文中のコードの中は見ない
    """
    for name in images(body):
        if not is_outside(name) and image_file(module.folder, name) is None:
            findings.append(codes.IMAGE_MISSING.at(module, name=name))
    for row in _table_rows(without_code(body)):
        for match in _MATH.finditer(row):
            if "|" in match.group(1):
                findings.append(codes.TABLE_MATH_PIPE.at(module, math="`{}`".format(match.group(0))))


def _table_rows(lines):
    """表の行（見出しの行と，中身の行）を取り出す"""
    rows, i = [], 1
    while i < len(lines):
        if "|" in lines[i] and "|" in lines[i - 1] and _TABLE_RULE.match(lines[i]):
            rows.append(lines[i - 1])
            i += 1
            while i < len(lines) and lines[i].strip():
                rows.append(lines[i])
                i += 1
        i += 1
    return rows
