"""文献：`.bib` から書誌の 1 行を作り，文献の PDF を探し，文献の節を検査する

入口は `analyse(modules, cfg)` の 1 つである．検査の全体（`checker.py`）が呼ぶ

    from check import bibliography

    findings = bibliography.analyse(found.modules, cfg)
    findings             文献に関する検査の結果（`codes.py` の `Finding`）の一覧
    module.references    各モジュールの，引いた文献の一覧（下の `Reference`）．書かれた順．属性は `modules.py` の
                         `Module` が宣言していて（読み取りの時点では `None`），ここが埋める

    bibliography.as_json(module)   機械向けの形（辞書の一覧）．`check --json` が使う

`.bib` の項目の，生の文字列（`Reference.entry`）も持つ．検証の資料の部品（`material.py`）が，それを使う

文献の PDF（設定の `refs` のフォルダの直下の `<名前>.pdf`）を名前から引く所は，ここの 1 か所である

    reference.file                     検査の後の，各文献の，文献の PDF の経路（根からの相対．無ければ `None`）
    bibliography.pdf_place(cfg, name)  文献の PDF を置く経路（根からの相対）．在るかは見ない．置けない名前では `None`

読むだけで，何も書かない．文献の PDF の中身は読まない．外部の命令（`pandoc` など）は使わない

文献の節の書き方

- 箇条書きに，名前を 1 つずつ書く．バッククォートで囲んでも，囲まなくてもよい
- 名前は，`.bib` の key と，文献の PDF（拡張子を除いたファイル名）を，同時に指す．どちらか一方が在れば引ける．
  両方が在れば，同じ文献の書誌と本文である．どちらにも無い名前は，誤り
- `.bib` は，設定の `bib` が指す 1 つ．文献を引くモジュールが無い時と，引いた名前の全てに文献の PDF が在る時は，
  設定も `.bib` も要らない

書誌の 1 行の形

    著者, 題, 誌名 巻, 頁 (年)

- 著者は姓だけ．4 人以上は，最初の 1 人と et al.
- 題は `<em>`，巻は `<strong>` で囲む．誌名が無い時は，`booktitle`，`publisher` の順に代える
- 1 行は HTML である．`.bib` の中の `<` `>` `&` は逃がしてある
- 題などの中の数式（`$…$`）は，`<span class="math inline">TeX</span>` にして残す
  （本文の数式と同じ要素．頁の側で KaTeX が組む）

リンクは，`doi` と `eprint`（arXiv）の両方．どちらも無い時だけ `url`（`http://` `https://` で始まる物）
"""
import posixpath
import re
import unicodedata
from html import escape, unescape
from urllib.parse import quote

from core import codes, modules as reading

# `.bib` の項目のうち，文献でない物
_NOT_ENTRIES = ("comment", "string", "preamble")


class Reference:
    """モジュールが引いた文献の 1 つ

    - `cite`：文献の行の名前（`.bib` の key．書かれた文字のまま．HTML ではない）
    - `html`：書誌の 1 行（HTML．そのまま頁に置ける）．`.bib` に無く，文献の PDF だけが在る時は，その
      ファイル名（`<名前>.pdf`）．どちらにも無い時は空の文字列
    - `links`：リンクの一覧．1 つが `{"name": 表示する名前, "href": リンク先}`（どちらも HTML ではない．
      頁に置く側が逃がす）．`.bib` の欄から作った物だけである
    - `missing`：`.bib` にも，文献の PDF にも無いか
    - `file`：文献の PDF の経路（リポジトリの根からの相対．区切りは `/`）．無ければ `None`
    - `entry`：`.bib` の項目の，生の文字列（下の `raw` が切り出した物）．`.bib` に無い時は `None`．
      機械向けの形（`as_json`）には出さない

    欄の名前を `key` にしないのは，出力を git に置いた時に，機密を探す道具が `"key": "…"` を
    鍵と見誤る事が在る為である
    """

    def __init__(self, cite, fields=None, entry=None, file=None):
        self.cite = cite
        self.missing = fields is None and file is None
        self.entry = entry
        self.file = file
        if fields is not None:
            self.html = citation(fields)
        else:
            self.html = "" if file is None else escape(posixpath.basename(file), quote=False)
        self.links = [] if fields is None else links(fields)

    def as_json(self):
        return {
            "cite": self.cite,
            "html": self.html,
            "links": self.links,
            "missing": self.missing,
            "file": self.file,
        }


def analyse(modules, cfg):
    """各モジュールの文献の節を読んで `module.references` を埋め，検査の結果を返す．このファイルの冒頭を見よ"""
    findings = []
    entries, texts = None, {}  # `.bib` は，文献を引くモジュールが在る時にだけ読む
    pdfs = None  # 文献の PDF のフォルダも，同じ
    for module in modules:
        keys = _keys(module, findings)
        module.references = []
        if keys and pdfs is None:
            pdfs = _pdfs(cfg)
        if keys and cfg.bib is not None and entries is None:
            entries, texts = _read_file(cfg, findings)
        for key in keys:
            reference = Reference(key, (entries or {}).get(key), texts.get(key), _pdf_in(pdfs, key))
            module.references.append(reference)
            if cfg.bib is None:
                continue
            if reference.missing:
                findings.append(
                    codes.REFERENCE_UNKNOWN.at(
                        module,
                        key=key,
                        bib=reading.relative(cfg.bib, cfg.root),
                        refs=reading.relative(cfg.refs, cfg.root),
                    )
                )
            elif not reference.links and reference.file is None:
                findings.append(codes.REFERENCE_NO_LINK.at(module, key=key))
        if cfg.bib is None:
            # 文献のファイルが無くても，文献の PDF が在る名前は引ける．誤りは，引いているモジュールごとに 1 件
            lost = [reference.cite for reference in module.references if reference.missing]
            if lost:
                shown = "，".join("`{}`".format(key) for key in lost)
                findings.append(
                    codes.BIB_NOT_CONFIGURED.at(module, keys=shown, refs=reading.relative(cfg.refs, cfg.root))
                )
    return findings


def pdf_place(cfg, name):
    """名前 `name` の文献の PDF を置く経路（リポジトリの根からの相対．区切りは `/`）．在るかは見ない

    ここに置いたファイルが，次の検査で，`Reference.file` に入る（設定の `refs` が指すフォルダの直下の `<名前>.pdf`）．
    名前に `/` か `\\` が在る時は，文献の PDF を探さないので，置く経路も無い（`None`）
    """
    if _unplaceable(name):
        return None
    return reading.relative(cfg.refs / (name + PDF_SUFFIX), cfg.root)


# 文献の PDF の拡張子．小文字だけを読む
PDF_SUFFIX = ".pdf"


def _unplaceable(name):
    """名前 `name` が，文献の PDF を持てない名前か：`/` か `\\` が在る（名前で，フォルダの外のファイルを指せなくする為）"""
    return "/" in name or "\\" in name


def _pdfs(cfg):
    """設定の `refs` のフォルダの直下に在る文献の PDF：名前（拡張子を除く．NFC）→ 根からの相対の経路

    ファイル名は，フォルダの一覧から読む（大文字と小文字を区別しない機器でも，`.PDF` を読まない為）
    """
    if not cfg.refs.is_dir():
        return {}
    found = {}
    for path in sorted(cfg.refs.iterdir()):
        if path.name.endswith(PDF_SUFFIX) and path.is_file():
            name = unicodedata.normalize("NFC", path.name[: -len(PDF_SUFFIX)])
            found.setdefault(name, reading.relative(path, cfg.root))
    return found


def _pdf_in(pdfs, name):
    """`_pdfs` の一覧から，名前 `name` の文献の PDF の経路を引く．名前に `/` か `\\` が在る時は，探さない"""
    if _unplaceable(name):
        return None
    return pdfs.get(unicodedata.normalize("NFC", name))


def as_json(module):
    """モジュールの文献の一覧を，機械向けの形にする"""
    return [reference.as_json() for reference in module.references]


# key 1 つの形：空白，`,`，バッククォート，`{}` を含まない（`.bib` の key に書けない字と，複数を並べた形を除く）
_ONE_KEY = re.compile(r"[^\s,`{}]+$")


def _keys(module, findings):
    """文献の節に書かれた key の一覧．節の書き方についての検査の結果を `findings` に足す"""
    items, rest = reading.bullets(module.body("文献"))
    for line in rest:
        findings.append(codes.REFERENCE_OUTSIDE_LIST.at(module, text=reading.brief(line)))
    keys = []
    for item in items:
        key = item.strip().strip("`").strip()
        if not _ONE_KEY.match(key):
            findings.append(codes.REFERENCE_NOT_ONE_KEY.at(module, text=reading.brief(item)))
        elif key in keys:
            findings.append(codes.REFERENCE_DUPLICATE.at(module, key=key))
        else:
            keys.append(key)
    return keys


def _read_file(cfg, findings):
    """設定の `.bib` を読む．（key → 欄，key → 項目の生の文字列）を返す．UTF-8 として読めない所は，飛ばして読む"""
    data = cfg.bib.read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        findings.append(codes.BIB_NOT_UTF8.at_path(reading.relative(cfg.bib, cfg.root)))
        text = data.decode("utf-8", errors="replace")
    return read(text), raw(text)


# ---- `.bib` を読む ----

_ENTRY = re.compile(r"@(\w+)\s*\{")
_KEY = re.compile(r"\s*([^,\s{}]+)\s*,")


def read(text):
    """`.bib` の文字列を読んで，key → 欄（名前は小文字．値は，外側の `{}` や `""` を外した文字列）の辞書を返す

    項目は `@種類{key, 欄 = 値, …}` の形．`@comment` `@string` `@preamble` は，中身ごと飛ばす．
    項目の外の文は読まない．同じ key が 2 つ在る時は，先の物を使う．
    `{}` が閉じていない項目が在っても止まらず，その後ろの項目も読む
    """
    entries = {}
    for key, _start, inside, end in _entries(text):
        entries.setdefault(key, _fields(text[inside : len(text) if end is None else end - 1]))
    return entries


def raw(text):
    """`.bib` の文字列を読んで，key → 項目の生の文字列 の辞書を返す

    項目の生の文字列は，`@種類{` の `@` から，対応する `}` までを，書かれた通りに切り出した物．
    `{}` が閉じていない項目は，次の `@語{` の手前まで（無ければ，末尾まで）．前後の空白は除く．
    どれを項目と読むかと，同じ key が 2 つ在る時に先の物を使う事は，`read` と同じである

    **ここの切り出し方は，道具の版を跨いで変えない．** 切り出した文字列は，検証の資料の指紋に入る
    （`material.py` の冒頭）．変えると，内容が変わっていないのに，指紋が食い違う
    """
    entries = {}
    for key, start, _inside, end in _entries(text):
        if end is None:
            following = _ENTRY.search(text, start + 1)
            end = following.start() if following else len(text)
        entries.setdefault(key, text[start:end].strip())
    return entries


def _entries(text):
    """`.bib` の文字列の中の項目を，書かれた順に，（key，`@` の位置，key の後ろの位置，閉じる `}` の直後の位置）で返す

    `{}` が閉じていない項目では，最後の物が `None`．`@comment` `@string` `@preamble` は，中身ごと飛ばす
    """
    at = 0
    while True:
        match = _ENTRY.search(text, at)
        if not match:
            return
        skipped = match.group(1).lower() in _NOT_ENTRIES
        end = _closing(text, match.end(), 1)
        key = None if skipped else _KEY.match(text, match.end())
        if key:
            yield key.group(1), match.start(), key.end(), end
        # 読んだ項目と，飛ばす物（`@comment` など）は，閉じる `}` の後ろから続ける．`{}` が閉じていない時と，
        # key が無くて項目でなかった時は，その中に在る項目を読めるように，頭の直後から続ける
        at = end if end is not None and (key or skipped) else match.end()


def _closing(text, start, depth=0):
    """`start` から読んで，`{}` の深さが 0 に戻った直後の位置を返す．戻らなければ `None`"""
    for i in range(start, len(text)):
        depth += (text[i] == "{") - (text[i] == "}")
        if depth == 0:
            return i + 1
    return None


_FIELD = re.compile(r"\s*([A-Za-z][\w-]*)\s*=\s*")
_COMMA = re.compile(r"\s*,")


def _fields(body):
    """項目の中身（key の後ろ）を，欄の名前 → 値 に分ける．値は `{…}`，`"…"`，裸の語（数など）"""
    fields, i, n = {}, 0, len(body)
    while True:
        match = _FIELD.match(body, i)
        if not match:
            return fields
        i = j = match.end()
        if i < n and body[i] == "{":
            end = _closing(body, i)
            value, j = (body[i + 1 :], n) if end is None else (body[i + 1 : end - 1], end)
        elif i < n and body[i] == '"':
            # 引用符の値は，`{}` の外の引用符で閉じる
            depth, j = 0, i + 1
            while j < n and not (body[j] == '"' and depth == 0):
                depth += (body[j] == "{") - (body[j] == "}")
                j += 1
            value, j = body[i + 1 : j], j + 1
        else:
            while j < n and body[j] not in ",\n":
                j += 1
            value = body[i:j]
        fields[match.group(1).lower()] = " ".join(value.split())
        comma = _COMMA.match(body, j)
        i = comma.end() if comma else j


# ---- 書誌の 1 行 ----


def citation(fields):
    """欄の辞書 → 書誌の 1 行（HTML）．形は，このファイルの冒頭を見よ"""
    title = tex_to_html(fields.get("title", ""))
    venue = tex_to_html(fields.get("journal") or fields.get("booktitle") or fields.get("publisher") or "")
    if venue and fields.get("volume"):
        venue += " <strong>{}</strong>".format(tex_to_html(fields["volume"]))
    if venue and fields.get("pages"):
        venue += ", " + tex_to_html(fields["pages"])
    parts = [_authors(fields.get("author", "")), "<em>{}</em>".format(title) if title else "", venue]
    year = "({})".format(tex_to_html(fields["year"])) if fields.get("year") else ""
    return " ".join(x for x in (", ".join(x for x in parts if x), year) if x)


def _authors(author):
    """`author` の欄 → 姓を並べた文字列（HTML）．4 人以上と，`and others` で終わる時は，最初の 1 人と et al."""
    people = _split(author, r"\s+and\s+")
    others = people[-1:] == ["others"]
    names = [tex_to_html(_surname(person)) for person in (people[:-1] if others else people)]
    names = [name for name in names if name]
    if names and (others or len(names) > 3):
        return names[0] + " et al."
    return ", ".join(names)


def _surname(person):
    """著者 1 人の名前 → 姓．「姓, 名」なら `,` の前，「名 姓」なら最後の語．`{…}` で囲んだ名前は分けない"""
    family = _split(person, ",")
    if len(family) > 1:
        return family[0]
    return (_split(person, r"\s+") or [""])[-1]


def _split(text, pattern):
    """`{}` の外に在る区切り（正規表現）で分ける．前後の空白を除き，空の物は捨てる"""
    depth, outside = 0, []
    for c in text:
        depth += c == "{"
        outside.append("x" if depth else c)  # `{}` の中は，区切りに当たらない字に置き換えて探す
        depth = max(depth - (c == "}"), 0)
    pieces, last = [], 0
    for match in re.finditer(pattern, "".join(outside)):
        pieces.append(text[last : match.start()])
        last = match.end()
    pieces.append(text[last:])
    return [piece.strip() for piece in pieces if piece.strip()]


# ---- リンク ----

# `.bib` の欄に書かれる，LaTeX の逃がし（`\_` `\%` など）
_ESCAPED = re.compile(r"\\([_%&#$~{}])")
# `doi` と `eprint` の欄の頭に書かれている事の在る，要らない部分
_DOI_HEAD = re.compile(r"^(https?://(dx\.)?doi\.org/|doi:)\s*", re.I)
_ARXIV_HEAD = re.compile(r"^arxiv:\s*", re.I)
_URL_COMMAND = re.compile(r"\\url\s*\{(.*)\}$")


def links(fields):
    """欄の辞書 → リンクの一覧（`[{"name": 表示する名前, "href": リンク先}]`）

    `doi` と，arXiv の `eprint` の両方．どちらも無い時だけ `url`．`url` は，`http://` か `https://` で
    始まる物だけをリンクにする（他の物は，頁の中で押せるリンクにしない）
    """

    def plain(name):
        return _ESCAPED.sub(r"\1", fields.get(name, "")).strip()

    found = []
    doi = _DOI_HEAD.sub("", plain("doi"))
    if doi:
        found.append({"name": "DOI", "href": "https://doi.org/" + quote(doi, safe="/")})
    eprint = plain("eprint")
    if eprint and fields.get("archiveprefix", "arXiv").lower() == "arxiv":
        eprint = _ARXIV_HEAD.sub("", eprint)
        found.append({"name": "arXiv:" + eprint, "href": "https://arxiv.org/abs/" + quote(eprint, safe="/")})
    if not found:
        wrapped = _URL_COMMAND.match(fields.get("url", "").strip())
        url = _ESCAPED.sub(r"\1", wrapped.group(1)).strip() if wrapped else plain("url")
        if re.match(r"https?://", url, re.I):
            found.append({"name": "URL", "href": url})
    return found


# ---- LaTeX の命令を文字に直す ----

# アクセントの命令 → 重ねる符号．`\'e` `\'{e}` `{\'e}` `\c{c}` `\v s` の，どの書き方でも読む
_ACCENTS = {
    "'": "\u0301",
    "`": "\u0300",
    "^": "\u0302",
    '"': "\u0308",
    "~": "\u0303",
    "=": "\u0304",
    ".": "\u0307",
    "u": "\u0306",
    "v": "\u030c",
    "H": "\u030b",
    "c": "\u0327",
    "k": "\u0328",
    "r": "\u030a",
    "d": "\u0323",
    "b": "\u0331",
}
# 文字と記号の命令 → 文字
_SYMBOLS = {
    "o": "ø",
    "O": "Ø",
    "ss": "ß",
    "ae": "æ",
    "AE": "Æ",
    "oe": "œ",
    "OE": "Œ",
    "aa": "å",
    "AA": "Å",
    "l": "ł",
    "L": "Ł",
    "i": "ı",
    "j": "ȷ",
    "dh": "ð",
    "DH": "Ð",
    "th": "þ",
    "TH": "Þ",
    "textendash": "–",
    "textemdash": "—",
    "textquotedblleft": "“",
    "textquotedblright": "”",
    "textquoteleft": "‘",
    "textquoteright": "’",
    "textquotedbl": '"',
    "textquotesingle": "'",
    "ldots": "…",
    "dots": "…",
    "textellipsis": "…",
    "S": "§",
    "P": "¶",
    "copyright": "©",
    "pounds": "£",
    "textregistered": "®",
    "texttrademark": "™",
    "textdegree": "°",
    "textbullet": "•",
    "textperiodcentered": "·",
    "textbackslash": "\\",
    "textasciitilde": "~",
    "textasciicircum": "^",
    "textunderscore": "_",
    "textbar": "|",
    "textless": "<",
    "textgreater": ">",
    "slash": "/",
    "LaTeX": "LaTeX",
    "TeX": "TeX",
}
# 記号 1 字の命令（`\&` など）は，その字になる．下は，別の字になる物
_CONTROL_SYMBOLS = {",": "\u2009", " ": " ", "\\": " ", "/": "", "-": "", "@": ""}
# 引数を要素で囲む命令（`\emph{…}`）と，その後ろを `}` まで囲む命令（`{\em …}`）
_STYLES = {
    "emph": "em",
    "textit": "em",
    "textsl": "em",
    "textbf": "strong",
    "texttt": "code",
    "textsuperscript": "sup",
    "textsubscript": "sub",
}
_DECLARATIONS = {
    "em": "em",
    "it": "em",
    "sl": "em",
    "itshape": "em",
    "slshape": "em",
    "bf": "strong",
    "bfseries": "strong",
    "tt": "code",
    "ttfamily": "code",
}
# TeX が別の字に組む，文字の並び．長い物を先に見る
_LIGATURES = (("---", "—"), ("--", "–"), ("``", "“"), ("''", "”"), ("`", "‘"), ("'", "’"), ("~", "\u00a0"))
_WORD = re.compile(r"\\([A-Za-z]+)\s*")
_MATH = '<span class="math inline">{}</span>'


def tex_to_html(tex):
    r"""`.bib` の欄の値（LaTeX）→ HTML

    - アクセント（`\'e`），文字（`\o` `\ss`），記号（`\&` `\textendash`），引用符（`` `` ''）と
      ダッシュ（`--`）は，文字に直す．`{}` は外す
    - `\emph{…}` `\textbf{…}` などは，要素（`<em>` `<strong>`）に直す
    - 数式（`$…$`）は，`<span class="math inline">TeX</span>` にして残す．頁の側で組む
    - 知らない命令は，名前を落として，引数の中身を残す
    - 他の文字は，HTML の記号（`<` `>` `&`）を逃がして出す．出て来る要素は，ここで作った物だけである
    """
    out, i, n = [], 0, len(tex)
    while i < n:
        c = tex[i]
        if c == "$":
            mark = "$$" if tex.startswith("$$", i) else "$"
            end = _math_end(tex, i + len(mark), mark)
            if end is None:
                out.append("$")
                i += 1
            else:
                out.append(_MATH.format(escape(tex[i + len(mark) : end].strip(), quote=False)))
                i = end + len(mark)
        elif c == "\\":
            word = _WORD.match(tex, i)
            name = word.group(1) if word else tex[i + 1 : i + 2]
            after = word.end() if word else i + 2
            if name == "(" and _math_end(tex, after, "\\)") is not None:
                end = _math_end(tex, after, "\\)")
                out.append(_MATH.format(escape(tex[after:end].strip(), quote=False)))
                i = end + 2
            elif name in _ACCENTS:
                argument, i = _argument(tex, after)
                out.append(_accented(_ACCENTS[name], argument))
            elif not word:
                out.append(escape(_CONTROL_SYMBOLS.get(name, name), quote=False))
                i = after
            elif name in _STYLES:
                argument, i = _argument(tex, after)
                out.append("<{0}>{1}</{0}>".format(_STYLES[name], tex_to_html(argument)))
            elif name in _DECLARATIONS:
                # ここは `{…}` の中身なので，残りの全てが，この命令の効く範囲
                out.append("<{0}>{1}</{0}>".format(_DECLARATIONS[name], tex_to_html(tex[after:])))
                i = n
            else:
                out.append(escape(_SYMBOLS.get(name, ""), quote=False))
                i = after
        elif c == "{":
            inner, i = _argument(tex, i)
            out.append(tex_to_html(inner))
        elif c == "}":
            i += 1  # 対の無い `}` は捨てる
        else:
            for written, shown in _LIGATURES:
                if tex.startswith(written, i):
                    out.append(shown)
                    i += len(written)
                    break
            else:
                out.append(escape(c, quote=False))
                i += 1
    return "".join(out)


def _math_end(tex, start, mark):
    r"""数式を閉じる印（`$` など）の位置．`\$` のように逃がした字は飛ばす．無ければ `None`"""
    i = start
    while i < len(tex):
        if tex.startswith(mark, i):
            return i
        i += 2 if tex[i] == "\\" else 1
    return None


def _argument(tex, i):
    r"""`i` から，命令の引数を 1 つ取る：`{…}` の中身か，命令 1 つ（`\i`）か，1 字．`(引数, 次の位置)` を返す"""
    while i < len(tex) and tex[i] == " ":
        i += 1
    if tex.startswith("{", i):
        depth, j = 0, i
        while j < len(tex):
            if tex[j] == "\\":
                j += 2  # `\{` `\}` は数えない
                continue
            depth += (tex[j] == "{") - (tex[j] == "}")
            j += 1
            if depth == 0:
                return tex[i + 1 : j - 1], j
        return tex[i + 1 :], len(tex)
    word = _WORD.match(tex, i)
    if word:
        return tex[i : word.end()], word.end()
    return tex[i : i + 1], i + 1


def _accented(mark, argument):
    """アクセントの命令の引数（LaTeX）に，符号を重ねた文字（HTML）"""
    base = unescape(tex_to_html(argument))
    # 点の無い ı・ȷ（`\i` `\j`）は，アクセントを重ねる為の書き方．í・ĵ にする
    base = {"ı": "i", "ȷ": "j"}.get(base[:1], base[:1]) + base[1:]
    return escape(unicodedata.normalize("NFC", base[:1] + mark + base[1:]) if base else "", quote=False)
