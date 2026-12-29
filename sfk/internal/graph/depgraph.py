"""依存図：検査の結果から，依存図の頁と，頁が読む同梱の物を作る

入口は `files(checked)` の 1 つである．`checker.check` が返した物を受けて，出力先に置く物を
「出力先からの相対の経路 → 中身」の辞書で返す（`output.write` に渡す形）．何も書かない

    from graph import depgraph

    files = depgraph.files(checked)
    files["graph.html"]                   依存図の頁（文字列）
    files["vendor/katex/katex.min.js"]    頁が読む同梱の物（道具の中のファイルの経路．`output.write` が写す）

頁は，雛形（`page/graph_template.html`）の目印を置き換えた物である．見た目・配置・操作は雛形が決め，
ここは，雛形に差し込む物を作るだけである

    __TITLE__                               頁の題（設定の `title`．HTML として逃がした物）．`<title>` にだけ出る
    __KATEX__ __MARKDOWN_IT__ __PAGE__      同梱の物の置き場（頁から見た相対の経路）
    /*__DATA__*/                            図に渡すデータ（JSON）

本文（要約・前提・導出・主張・添付の行）は，HTML にせず，`.md` の文字のまま渡す．頁の側が，
同梱の markdown-it と数式の規則（`page/sfk_markdown.js`）で HTML にし，KaTeX で数式を組む．
手で動かした配置は，頁がブラウザに覚えさせる（`page/sfk_layout.js`．道具は関わらない）．
外部の命令は呼ばない．添付と画像と文献の PDF は出力先に写さず，元のファイルを，頁からの相対の経路で引く

図に渡すデータ（頁の `<script id="data" type="application/json">` の中の JSON）

    title      題
    attrs      属性の一覧．1 つが name color dark．設定の順（図の段の順）．設定に無い属性は，灰色で末尾に足す
    levels     段と対象外の一覧．1 つが level name color dark．level は番号で，段は低い順に 0 から，
               対象外は -1（末尾に置く）．dark（暗い表示の色）が設定に無い時は，color と同じ
    vkinds     検証の種類．{"key": "author", "name": "著者検証"} と {"key": "third", "name": "第三者検証"}
    macros     数式のマクロ（名前 → 中身）．KaTeX に渡す
    modules    モジュールの一覧（名前の順）．1 つが，下の欄を持つ
    edges      線の一覧．1 本が [前提のモジュール名, それを使うモジュール名]

    モジュールの欄
    id            モジュール名
    attr          属性
    summary       要約（.md の 1 行）．要約が無い時は，バッククォートで囲んだモジュール名
    premises      前提の一覧．参照は {"ref": モジュール名, "missing": 線を引けなかったか}，
                  地の文は {"text": .md の文字列, "block": 塊として描くか（偽なら 1 行の項目）}
    derivation    導出（.md の文字列．「なし」の時は空）
    claim         主張（同上）
    images        画像の表（本文に書かれた画像の経路 → 頁から見た経路）．下の `images`
    verification  検証の行．{"author": [行…], "third": [行…]}．1 行が who method level date stamp stale files．
                  level は，方法から当てた段の番号（対象外の行は -1）．stale が真の行は，検証の印が今の内容と
                  食い違う行（確度に数えていない）で，頁は「検証の後に内容が変わった」と添える．
                  date（行に添えられた日付．無ければ null）は，在る行にだけ，頁が検証者の後ろに出す．
                  stamp（検証の印）は，頁には出さない．
                  files は，行が引くファイル（方法の中に，バッククォートで囲んで書かれた経路）の一覧で，
                  経路の無い行では空．1 つが name（書かれた通りの経路），href（頁から見たリンク先．
                  ファイルが無い時は null），outdated（検証レポートで，検証の後に検証の資料が変わったか）．
                  頁は，方法の中の `name` をリンクにし，outdated が真の物に「検証の後に，検証の資料が変わった」と
                  添える（確度には関わらない）
    levels        確度．{"author": 番号, "third": 番号}
    attachments   添付の行の一覧．1 行が text（.md の 1 行），files（ファイル名 → 頁から見たリンク先．
                  ファイルが無い時は null），images（プレビューを出す画像．1 つが name と href）
    refs          文献の一覧．1 件が cite html links missing（`bibliography.py` の `Reference`．`check --json` の
                  欄のうち，file は持たない）．文献の PDF が在る文献は，links の末尾に，名前「PDF」のリンクを持つ
                  （リンク先は，頁から見た相対の経路．`check --json` の links には無い）

添付の頁などを足す部品が使える物

- `files(checked, pages)`：`pages` は「モジュール名 → {ファイル名 → 出力先からの相対の経路}」．
  ファイル名は，添付の節か，検証の行の方法の中に書かれた通りの経路である．ここに在るファイルは，
  元のファイルの代わりに，その経路（頁にした物）を引く
- `page(雛形の経路, 目印 → 差し込む文字列)`：雛形の目印を置き換える
- `bundled_marks(up)`：同梱の物の置き場の目印．`up` は，頁から出力先までの相対の経路
- `embed(値)`：頁の中に埋め込める JSON
- `images(フォルダ, 本文の一覧, 頁のフォルダ)` と `href(ファイル, 頁のフォルダ)`：頁から見た相対の経路
"""
import json
import os
import re
from html import escape, unescape
from urllib.parse import quote, unquote

from check import confidence
from core import modules
from core.common import INTERNAL, Stop

# 依存図の流れの物の置き場（`sfk/internal/graph/`）．頁の雛形と，頁が読む JavaScript（`page/`）は，この下に在る
GRAPH = INTERNAL / "graph"

# 依存図の頁（出力先からの相対）と，その雛形
FILE = "graph.html"
TEMPLATE = GRAPH / "page" / "graph_template.html"

# 頁が読む同梱の物：（道具の中での起点，起点からの相対のフォルダ，その中の名前の一覧）．フォルダの名前は，その中のファイルの全て．
# 出力先に写すのは，頁が読むファイルと，そのライセンスの文だけである
BUNDLED = (
    (GRAPH, "page", ("sfk_markdown.js", "sfk_layout.js")),
    (INTERNAL, "vendor/markdown-it", ("markdown-it.umd.min.js", "LICENSE", "LICENSE-dependencies")),
    (INTERNAL, "vendor/katex", ("katex.min.js", "katex.min.css", "LICENSE", "fonts")),
)
# 雛形の中の，同梱の物の置き場の目印 → 出力先からの相対のフォルダ
MARKS = {"__KATEX__": "vendor/katex", "__MARKDOWN_IT__": "vendor/markdown-it", "__PAGE__": "page"}

# 設定に無い属性の色（通常の表示，暗い表示）．雛形の中の色（`--ax`）と同じ灰色
UNKNOWN_COLOR, UNKNOWN_DARK = "#9ca3af", "#8b93a0"


def files(checked, pages=None):
    """このファイルの冒頭を見よ"""
    values = bundled_marks()
    values["__TITLE__"] = escape(checked.cfg.title)
    values["/*__DATA__*/"] = embed(data(checked, pages))
    found = {FILE: page(TEMPLATE, values)}
    found.update(bundled())
    return found


def bundled():
    """頁が読む同梱の物：出力先からの相対の経路 → 道具の中のファイル（`output.write` が写す）

    出力先での置き場は，道具の中での起点（`page/` は `sfk/internal/graph/`，`vendor/` は `sfk/internal/`）からの
    相対の経路と同じである
    """
    found = {}
    for top, folder, names in BUNDLED:
        for name in names:
            source = top / folder / name
            for file in _files_in(source) if source.is_dir() else [source]:
                if not file.is_file():
                    raise Stop(
                        "道具の中に，依存図の頁が要るファイルが有りません：{}．道具を入れ直してください".format(file)
                    )
                found[file.relative_to(top).as_posix()] = file
    return found


def _files_in(folder):
    """フォルダの直下のファイル（`.` で始まる物を除く）．名前の順"""
    return sorted(p for p in folder.iterdir() if p.is_file() and not p.name.startswith("."))


def bundled_marks(up=""):
    """雛形の中の，同梱の物の置き場の目印 → 頁から見た経路．`up` は，頁から出力先までの相対の経路

    出力先の直下の頁では `up` は空，`attached/a/` の下の頁では `"../../"` である
    """
    return {mark: up + folder for mark, folder in MARKS.items()}


def data(checked, pages=None):
    """図に渡すデータ．欄は，このファイルの冒頭を見よ"""
    cfg = checked.cfg
    pages = pages or {}
    return {
        "title": cfg.title,
        "attrs": _attributes(checked),
        "levels": _levels(cfg),
        "vkinds": [{"key": key, "name": section} for key, section in confidence.KINDS],
        "macros": dict(cfg.macros),
        "modules": [_module(module, cfg, pages.get(module.name, {})) for module in checked.modules],
        "edges": [list(edge) for edge in checked.edges],
    }


def _attributes(checked):
    """属性の一覧：設定の属性（並び順が図の段の順）に，設定に無い属性を，出た順に足した物"""
    listed = [_colored(attribute) for attribute in checked.cfg.attributes]
    known = {attribute["name"] for attribute in listed}
    for module in checked.modules:
        if module.attribute not in known:
            known.add(module.attribute)
            listed.append({"name": module.attribute, "color": UNKNOWN_COLOR, "dark": UNKNOWN_DARK})
    return listed


def _levels(cfg):
    """段の一覧（低い順に 0 から）と，その後ろの対象外（段の外の -1）．図の凡例と上の帯に，この順で出る"""
    listed = [dict(_colored(level), level=number) for number, level in enumerate(cfg.levels)]
    return listed + [dict(_colored(cfg.not_applicable), level=confidence.rank(cfg, cfg.not_applicable.name))]


def _colored(item):
    """名前と色．暗い表示の色が設定に無い時は，通常の色を使う"""
    return {"name": item.name, "color": item.color, "dark": item.dark or item.color}


def _module(module, cfg, linked):
    """図に渡す，モジュール 1 つ分のデータ．本文は `.md` の文字のままで，頁の側が HTML にする

    `linked` は，このモジュールの添付と，検証の行が引くファイルのうち，元のファイルの代わりに引く頁
    （ファイル名 → 出力先からの相対の経路）
    """
    texts = [module.summary, module.derivation, module.claim]
    texts += [premise.text for premise in module.premises if premise.ref is None]
    return {
        "id": module.name,
        "attr": module.attribute,
        # 要約が無い時は，モジュール名を出す
        "summary": module.summary or "`{}`".format(module.name),
        "premises": [_premise(premise) for premise in module.premises],
        "derivation": module.derivation,
        "claim": module.claim,
        "images": images(module.folder, texts, cfg.out),
        # 検証の行と確度．著者検証と第三者検証で別々に持つ．段は番号（`_levels` の `level`）で渡す
        # （`module.verification` と `module.confidence` は，確度の部品 `confidence.analyse` が埋めた物）
        "verification": {
            key: [_row(module, row, cfg, linked) for row in module.verification[key]]
            for key, _section in confidence.KINDS
        },
        "levels": {key: confidence.rank(cfg, module.confidence[key]) for key, _section in confidence.KINDS},
        "attachments": [_attachment(module, attachment, cfg.out, linked) for attachment in module.attachments],
        # 文献：1 件が `cite`（.bib の key），`html`（書誌の 1 行），`links`（`name` と `href`），`missing`
        "refs": [_reference(reference, cfg) for reference in module.references],
    }


# 文献の PDF を開くリンクの名前
PDF_LINK = "PDF"


def _reference(reference, cfg):
    """文献の 1 件．`check --json` の欄のうち，`file`（文献の PDF の，根からの相対の経路）は持たない

    文献の PDF が在る文献は，リンクの並びの末尾に，それを開くリンクを持つ．添付と同じく，PDF は写さず，
    元のファイルを，頁からの相対の経路で引く
    """
    out = reference.as_json()
    file = out.pop("file")
    if file is not None:
        out["links"] = out["links"] + [{"name": PDF_LINK, "href": href(cfg.root / file, cfg.out)}]
    return out


def _premise(premise):
    """前提の 1 つ．参照は，前提の札になる．地の文は，1 行なら箇条書きの項目，そうでなければ塊として描く"""
    if premise.ref is not None:
        return {"ref": premise.ref, "missing": premise.missing}
    return {"text": premise.text, "block": not premise.bullet or "\n" in premise.text}


# 図の中にプレビューを出す，画像の添付の拡張子
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp")


def _attachment(module, attachment, out, linked):
    """添付の行の 1 つ．添付は写さず，元のファイルを，頁からの相対の経路で引く

    - `text`：行の全体（`.md` の文字のまま）．頁の側が，バッククォートで囲んだファイル名をリンクにする
    - `files`：ファイル名 → リンク先．ファイルが無い時は `null`（頁は「ファイルが無い」と出す）
    - `images`：プレビューを出す画像（在るファイルのうち，拡張子が画像の物）の `name` と `href`
    """
    links = {name: _link(module, name, out, linked) for name in attachment.files}
    previews = [
        {"name": name, "href": href(module.folder / name, out)}
        for name in dict.fromkeys(attachment.files)
        if links[name] is not None and os.path.splitext(name)[1].lower() in IMAGE_SUFFIXES
    ]
    return {"text": attachment.text, "files": links, "images": previews}


def _link(module, name, out, linked):
    """モジュールのフォルダからの経路 `name` のファイルの，頁から見たリンク先．ファイルが無い時は `None`

    `linked`（ファイル名 → 出力先からの相対の経路）に在る物は，元のファイルの代わりに，その頁を引く
    """
    if not (module.folder / name).is_file():
        return None
    if name in linked:
        return quote(linked[name])
    return href(module.folder / name, out)


def _row(module, row, cfg, linked):
    """検証の行の 1 つ．`stale` が真の行は，印が今の内容と食い違う行（確度に数えていない）で，
    頁は，その行に「検証の後に内容が変わった」と添える

    `files` は，行が引くファイル（`linked.py` の `Linked`）．添付と同じく，写さずに，元のファイルか，
    頁にした物を引く．`outdated` が真の物は，検証の後に検証の資料が変わった検証レポートである
    """
    return {
        "who": row.who,
        "method": row.method,
        "level": confidence.rank(cfg, row.level),
        "date": row.date,
        "stamp": row.stamp,
        "stale": row.stale,
        "files": [
            {"name": file.name, "href": _link(module, file.name, cfg.out, linked), "outdated": file.outdated}
            for file in row.files
        ],
    }


# 生の HTML で書かれた画像（`<img … src="…">`）の経路．引用符で囲まれた物だけを読む
_RAW_IMAGE = re.compile(r"<img\b[^>]*?\ssrc\s*=\s*(?:\"([^\"]*)\"|'([^']*)')", re.I)


def images(folder, texts, base):
    """画像の表：本文に書かれた画像の経路 → 頁から見た経路

    `texts` は本文（`.md` の文字列）の一覧，`folder` は，その本文のファイルが在るフォルダ，`base` は
    頁が置かれるフォルダである．画像は写さず，元のファイルを，頁からの相対の経路（`%` の符号にした形）で引く．
    表に入るのは，リポジトリの中を指す経路だけで，画像の記法（`![説明](経路)`）の物と，生の HTML の
    `<img>` の物の両方である．`%20` のように書かれた経路は，符号を文字に戻した形でも引けるようにする．
    頁の側は，この表に在る経路の `<img>` だけを直す（`page/sfk_markdown.js` の `images`）
    """
    table = {}
    for text in texts:
        raw = _RAW_IMAGE.findall("\n".join(modules.without_code(text)))
        for name in modules.images(text) + [unescape(double or single) for double, single in raw]:
            if not name or modules.is_outside(name):
                continue
            file = modules.image_file(folder, name) or folder / name
            table[name] = table[unquote(name)] = href(file, base)
    return table


def href(path, base):
    """ファイル `path` を，フォルダ `base` に置かれる頁から引く，相対の経路（`%` の符号にした形）"""
    return quote(os.path.relpath(str(path), str(base)).replace(os.sep, "/"))


def embed(value):
    """頁の `<script type="application/json">` の中に書ける JSON にする（`<` を `\\u003c` と書く）"""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def page(template, values):
    """雛形（経路）の中の目印を，`values`（目印 → 差し込む文字列）で置き換えた頁を返す

    置き換えは 1 度に行う（差し込んだ文字列の中に目印と同じ並びが在っても，置き換えない）
    """
    try:
        text = template.read_bytes().decode("utf-8")
    except OSError:
        raise Stop("道具の中に，頁の雛形が有りません：{}．道具を入れ直してください".format(template))
    marks = re.compile("|".join(re.escape(mark) for mark in sorted(values, key=len, reverse=True)))
    return marks.sub(lambda match: values[match.group(0)], text)
