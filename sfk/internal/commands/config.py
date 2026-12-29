"""`config`：今効いている設定を表示する

設定の読みと確かめは，設定の部品（`sfk/internal/core/config.py`）が行う．ここでは，確かめ済みの設定を，
そのまま `sfk.toml` に保存できる TOML の形に書き出すだけである．何も書かない
"""
import re

from core.common import Result
from core.config import LISTS, load

SUMMARY = "今効いている設定を表示する"

DETAIL = """
リポジトリの根の sfk.toml を読み，今効いている設定を，既定値を含めて表示する．
sfk.toml が無ければ，全て既定値が出る．引数は無い．何も書かない（道具は，sfk.toml を作りも
直しもしない）

表示は，そのまま sfk.toml に保存できる形である．設定を変えたい時は，表示を
リポジトリの根の sfk.toml に写して，変えたい所だけを直す．直した後に，もう 1 度
このサブコマンドを打てば，読めたかどうかが分かる

- 経路（modules bib refs out）は，リポジトリの根（sfk/ の 1 つ上）からの相対で書く
- refs は，文献の PDF を置くフォルダである．「文献」の行の名前と同じ名前の PDF（<名前>.pdf）を，
  その直下に置く．フォルダは，無くてもよい（文献の PDF が 1 つも無いのと同じ）
- [[attribute]] [[level]] [[method]] と [not_applicable] は，書くと既定を丸ごと置き換える．
  要らない物は消してよいが，一部だけを変えたい時も，残す物を全て書く
- [macros] は既定に足される．同じ名前を書くと上書きする
- [verify] は，自動検証（verify と record）が，検証の行に書く方法の語である．方法の符号ごとに 1 つ書く．
  書いた符号の語だけが変わり，書かない符号は既定のままになる．既定は次の通り

      [verify]
      derivation = "手計算"
      numerical = "数値実験"
      literature = "文献との一致確認"

  語は，[[method]] のどれかの name を含む物にする（行の方法が name を含めば，その段に当たる）．
  [[method]] を置き換えた時は，[verify] の語も，新しい方法に合わせる．合わせていない符号の自動検証は，
  verify と record が，何も書かずに終了コード 2 で止まり，直す所を言う（最も低い段の行を，黙って
  書かない為）．check graph stamp と，このサブコマンドは，語が方法に当たらなくても止まらない
- 設定に誤りが在る時は，どの項目が悪いかを言って，終了コード 2 で終わる（check graph stamp と
  uninstall も，同じ誤りで止まる）．誤りになる物
    知らない項目，型の違い，要る項目（name color level）が無い，知らない format
    [verify] の，知らない符号，改行・タブかバッククォートを含む語
    空の文字列（空白だけを含む）．空でよいのは，[macros] のマクロの中身だけである
    名前の重複（属性，段，方法），[[attribute]] の prefix の重複，段と同じ名前の対象外
    段に無い名前を指す方法，段が 1 つも無い
    bib が指すファイルが無い
    refs（文献の PDF のフォルダ）が，ファイルを指す，リポジトリの根の外を指す，道具のフォルダ sfk/ と
    重なる，モジュールの根と重なる（重なるとは，同じ，その中，それを含む）
    modules（モジュールの根）が，道具のフォルダ sfk/ と重なる（同じ，その中，それを含む．modules = "."
    など）．モジュールの根は，sfk/ の外の，別のフォルダにする

既に sfk.toml が在る時に，表示を `> sfk.toml` で直に書き込まない事（読む前に空になる）．
別の名前に保存してから置き換える

--json を付けると，config の欄に設定，toml の欄に上の表示と同じ文字列，
file の欄に設定ファイルの名前，exists の欄にそれが在るかが入る
"""

# 表示に添える説明．項目の名前 → 1 行
NOTES = {
    "format": "書式の版",
    "modules": "モジュールの根",
    "bib": "文献の .bib",
    "refs": "文献の PDF のフォルダ．「文献」の行の名前と同じ名前の PDF（<名前>.pdf）を，直下に置く．無くてもよい",
    "out": "出力先",
    "title": "依存図の頁の題（ブラウザのタブに出る）",
    "attribute": "属性．並び順が図の段の順．dark（暗い表示の色）と prefix（フォルダ名の接頭辞）は任意",
    "level": "段．低い順．先頭が，検証の行が無い時の段．dark は任意",
    "not_applicable": "対象外．dark は任意",
    "method": "方法．検証の行の方法が name を含めば，level の段に当たる",
    "verify": "自動検証が検証の行に書く方法の語．方法の符号 = 語．語は，方法のどれかの name を含む物にする",
    "macros": "数式のマクロ．ここに書いた物は，既定のマクロに足される",
}


def add_arguments(parser):
    """このサブコマンドに固有の引数を足す"""


def run(args):
    cfg = load()
    data = cfg.as_dict()
    text = to_toml(data, cfg.exists)
    return Result(
        text=text,
        data={"file": cfg.file.name, "exists": cfg.exists, "config": data, "toml": text},
    )


def quoted(text):
    """文字列を TOML の書き方にする．`\\` を含む物は，読み易いように，逃がしの要らない `'…'` で書く"""
    plain = all(ch >= " " and ch != "\x7f" for ch in text)
    if "\\" in text and "'" not in text and plain:
        return "'" + text + "'"
    out = []
    for ch in text:
        if ch in ('"', "\\"):
            out.append("\\" + ch)
        elif ch == "\n":
            out.append("\\n")
        elif ch == "\t":
            out.append("\\t")
        elif ch < " " or ch == "\x7f":
            out.append("\\u{:04x}".format(ord(ch)))
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def key_of(name):
    """項目の名前を TOML の書き方にする．英数字と `_` `-` だけの名前は，そのまま書ける"""
    return name if re.fullmatch(r"[A-Za-z0-9_-]+", name) else quoted(name)


def line_of(name, value):
    """`名前 = 値` の 1 行．値は整数か文字列"""
    return "{} = {}".format(key_of(name), value if isinstance(value, int) else quoted(value))


def to_toml(data, exists):
    """設定（`sfk.toml` と同じ形の辞書）を，そのまま `sfk.toml` に保存できる文字列にする"""
    lines = [
        "# 今効いている設定（{}）".format(
            "sfk.toml と既定値から" if exists else "sfk.toml は在りません．全て既定値です"
        ),
        "# この表示をリポジトリの根の sfk.toml に写し，変えたい所だけを直せば，設定を変えられます",
        "",
    ]
    for name in ("format", "modules", "bib", "refs", "out", "title"):
        lines.append("# " + NOTES[name])
        if name in data:
            lines.append(line_of(name, data[name]))
        else:
            # 既定では無い項目は，書き方だけを見せる
            lines.append('# bib = "refs.bib"   （今は無し）')
    # 空の一覧は，表（`[…]`）より前に書く．後ろに書くと，直前の表の項目として読まれる
    for name in LISTS:
        if not data[name]:
            lines += ["# " + NOTES[name] + "（今は空）", "{} = []".format(name)]
    for name in ("attribute", "level", "not_applicable", "method", "verify"):
        entries = data[name] if name in LISTS else [data[name]]
        if not entries:
            continue
        head = "[[{}]]" if name in LISTS else "[{}]"
        lines += ["", "# " + NOTES[name]]
        for i, entry in enumerate(entries):
            lines += ([""] if i else []) + [head.format(name)]
            lines += [line_of(key, value) for key, value in entry.items()]
    lines += ["", "# " + NOTES["macros"], "[macros]"]
    lines += [line_of(name, body) for name, body in data["macros"].items()]
    return "\n".join(lines) + "\n"
