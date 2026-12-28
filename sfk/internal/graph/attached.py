"""添付の頁：添付の節に載っている `.md` と，検証の行が引く `.md` を，ブラウザで読める頁にする

ブラウザは `.md` を文字のまま出すので，表や数式の在るノートは，そのままでは読めない．`graph` は，
添付の `.md` を 1 枚ずつ頁にして出力先に置き，依存図の添付のリンクを，その頁へ向ける．正本は `.md` の
ままで，頁は打つたびに作り直す

検証の行が引くファイル（方法の中に，バッククォートで囲んで書かれた経路．`linked.py`）の `.md` も，同じ仕組みで，
同じ置き場の頁にする．検証レポートが，これである．下で「添付の `.md`」と言う所は，行が引く `.md` にも当てはまる

入口は 2 つである．どちらも，何も書かない

    from graph import attached

    findings = attached.analyse(modules, cfg)   検査（`checker.check` が呼ぶ）：頁にならない `.md` と，頁の中で欠ける画像を知らせる
    made = attached.pages(checked)              頁を作る（`graph` が呼ぶ）．`checker.check` が返した物を受ける
    made.files    出力先に置く頁：出力先からの相対の経路 → 頁（文字列）．`output.write` に渡す辞書に足す
    made.links    モジュール名 → {添付の節か，検証の行の方法の中に書かれたファイル名 → 頁の経路（出力先からの相対）}．
                  `depgraph.files(checked, made.links)` に渡すと，依存図のリンクが頁へ向く

`analyse` と `pages` に渡すモジュールは，検証の行の `files` が埋まった物である（`linked.analyse` の後）

どの `.md` が頁になるかは，下の `_plan` の 1 か所で決まる（検査が知らせる事と，`graph` が作る頁が，食い違わない）

頁になる物

- 添付の節に載っているか，検証の行が引いていて，名前が `.md` で終わり（大文字でもよい），モジュールの根の下に在るファイル．
  同じ `.md` を，添付の節と検証の行の両方が引く時は，1 枚の頁を両方から引く
- 無い物は，頁にしない
- UTF-8 として読めない物と，頁の経路が，先に決まった頁の経路とファイルとフォルダで重なる物（`x.md` と，フォルダ
  `x.md.html` の中の `.md`）は，頁にしない．依存図のリンクは，元のファイルへ向いたままになる
- 実在するのに頁にならない物（根の外，読めない，経路が重なる）は，検査が情報として知らせる．
  頁になる `.md` の中の，画像の記法の画像は，ファイルが無ければ，検査が警告する（見方は，正本の本文の画像と同じ）

頁の置き場は，`.md` の置き場から決まる

    <モジュールの根>/<フォルダ>/<ファイル名>.md   →   <出力先>/attached/<フォルダ>/<ファイル名>.md.html

モジュールの根からの経路をそのまま使うので，同じ名前の `.md` が別のモジュールに在っても，頁は重ならない．
2 つのモジュールが同じ `.md` を添付した時は，1 枚の頁を両方から引く．経路の中の `%` と `\\` だけは，
頁のファイル名では `%25` `%5C` と書く（出力先の経路に `\\` を使えない為．他の文字は，そのまま）

頁は，雛形（`page/attached_template.html`）の目印を置き換えた物である．見た目は雛形が決める

    __TITLE__                               題：最初の見出し 1（`# …`）．無ければファイル名
    __SOURCE__ __SOURCE_NAME__              正本の `.md` へのリンク（頁から見た経路）と，その表示（モジュールの根からの経路）
    __KATEX__ __MARKDOWN_IT__ __PAGE__      同梱の物の置き場（頁から見た相対の経路）
    /*__DATA__*/                            頁に渡すデータ（JSON）：text（`.md` の文字のまま），
                                            images（本文に書かれた画像の経路 → 頁から見た経路），macros（数式のマクロ）

本文は HTML にせず，`.md` の文字のまま渡す．頁の側が，依存図の頁と同じ物（`page/sfk_markdown.js` と
markdown-it，KaTeX）で描く．外部の命令は呼ばない．画像は出力先に写さず，`.md` の在るフォルダから
見た経路で書かれた物を，頁から見た経路に直して引く
"""
import os
from collections import namedtuple
from html import escape
from pathlib import Path

from core import codes, modules
from core.common import INTERNAL
from graph import depgraph

# 頁を置く，出力先の下のフォルダ
FOLDER = "attached"
TEMPLATE = INTERNAL / "graph" / "page" / "attached_template.html"

Pages = namedtuple("Pages", "files links")

# 頁にする `.md` の 1 つ．`source` は `.md`，`shown` はモジュールの根からの経路，`text` は中身，
# `parts` は，出力先から頁までの経路の部分の一覧，`module` は，最初にそれを添付したモジュール
_Page = namedtuple("_Page", "source shown text parts module")


def analyse(found, cfg):
    """モジュールの一覧 `found` の添付の `.md` を見て，検査の結果の一覧を返す．このファイルの冒頭を見よ"""
    planned, _links, findings = _plan(found, cfg)
    for path in planned:
        page = planned[path]
        for name in dict.fromkeys(modules.images(page.text)):
            if not modules.is_outside(name) and modules.image_file(page.source.parent, name) is None:
                file = modules.relative(page.source, cfg.root)
                findings.append(codes.ATTACHED_IMAGE_MISSING.at_file(page.module, file, name=name))
    return findings


def pages(checked):
    """このファイルの冒頭を見よ"""
    cfg = checked.cfg
    planned, links, _findings = _plan(checked.modules, cfg)
    return Pages({path: _html(page, cfg) for path, page in planned.items()}, links)


def _plan(found, cfg):
    """どの `.md`（添付と，検証の行が引くファイル）を，どの経路の頁にするかを決める．何も書かない

    返すのは `(頁の経路 → _Page, モジュール名 → {書かれたファイル名 → 頁の経路}, 頁にならない物の検査の結果)`．
    頁の経路は，出力先からの相対
    """
    root = Path(os.path.normpath(str(cfg.modules)))
    planned, links, findings = {}, {}, []
    for module in found:
        for name in dict.fromkeys(_names(module)):
            source = Path(os.path.normpath(str(module.folder / name)))
            if source.suffix.lower() != ".md" or not source.is_file():
                continue
            if not modules.is_under_root(cfg, module.folder, name):
                findings.append(codes.ATTACHED_PAGE_OUTSIDE_MODULES.at(module, name=name))
                continue
            parts = [FOLDER] + [_file_name(part) for part in source.relative_to(root).parts]
            path = "/".join(parts) + ".html"
            if path not in planned:
                # 先に決まった頁の経路と，ファイルとフォルダで重なる経路（`x.md.html` と `x.md.html/y.md.html`）は，書けない
                clash = [other for other in planned if path.startswith(other + "/") or other.startswith(path + "/")]
                if clash:
                    findings.append(codes.ATTACHED_PAGE_PATH_CONFLICT.at(module, name=name, path=path, other=clash[0]))
                    continue
                try:
                    text = source.read_bytes().decode("utf-8-sig")
                except UnicodeDecodeError:
                    why, fix = "UTF-8 でない", "UTF-8 で保存し直してください"
                    findings.append(codes.ATTACHED_PAGE_UNREADABLE.at(module, name=name, why=why, fix=fix))
                    continue
                except OSError as error:
                    why, fix = "開けない：{}".format(error.strerror or error), "ファイルを読めるようにしてください"
                    findings.append(codes.ATTACHED_PAGE_UNREADABLE.at(module, name=name, why=why, fix=fix))
                    continue
                planned[path] = _Page(source, source.relative_to(root), text, parts, module)
            links.setdefault(module.name, {})[name] = path
    return planned, links, findings


def _names(module):
    """モジュールが引くファイルの名前（モジュールのフォルダからの相対の経路）：添付の節の物，検証の行が引く物の順"""
    names = [name for attachment in module.attachments for name in attachment.files]
    for rows in module.verification.values():
        names += [file.name for row in rows for file in row.files]
    return names


def _file_name(part):
    """経路の 1 つの部分を，出力先に書ける名前にする（`%` と `\\` だけを符号にする．違う名前は，違う名前のまま）"""
    return part.replace("%", "%25").replace("\\", "%5C")


def _html(page, cfg):
    """頁にする `.md`（`_Page`）から，頁（文字列）を作る"""
    folders = page.parts[:-1]
    folder = cfg.out.joinpath(*folders)
    values = depgraph.bundled_marks("../" * len(folders))
    values["__TITLE__"] = escape(_title(page.text) or page.source.name)
    values["__SOURCE__"] = escape(depgraph.href(page.source, folder))
    values["__SOURCE_NAME__"] = escape(page.shown.as_posix())
    values["/*__DATA__*/"] = depgraph.embed(
        {
            "text": page.text,
            "images": depgraph.images(page.source.parent, [page.text], folder),
            "macros": dict(cfg.macros),
        }
    )
    return depgraph.page(TEMPLATE, values)


def _title(text):
    """最初の見出し 1（`# …`）の文字列．囲まれたコードの中の行は読まない（判定は，モジュールの正本を
    読む時と同じ `modules.in_code`）．無ければ `None`"""
    lines = text.splitlines()
    for line, code in zip(lines, modules.in_code(lines)):
        if not code and line.startswith("# "):
            return line[2:].strip()
    return None
