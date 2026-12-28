"""検証の印：検証用の束から，検証の印を作る

**ここの作り方は，道具の版を跨いで変えない．** 利用者は，表示された印を検証の行に写して残す．
作り方（下の 1〜4 のどれか）が変わると，内容が変わっていないのに，写された全ての印が
食い違い，全ての検証が確度に数えられなくなる

入口は `of(modules)` の 1 つだけである

    from check import stamps

    current = stamps.of(found.modules)   # モジュール名 → 今の検証の印（`@` と 16 進 8 桁）
    current["甲"]                         # "@b7e262fe"

`modules` は，読み取ったモジュール（`modules.py` の `Module`）の全てを渡す（参照先の主張を引く為）．
読むだけで，何も書かない．印を作るのは，ここだけである（`check` も `stamp` も，ここを呼ぶ）

作り方

1. 検証用の束を，「部分」の並びにする．順は次の通り
   - そのモジュールの，前提の節の中身（地の文を含む，節の全体）
   - そのモジュールの，主張の節の中身
   - 前提が参照するモジュールの各々について，その名前と，その主張の節の中身（この順の 2 つ）．
     参照するモジュールは，名前の順に並べる（整えた名前の，文字の番号（Unicode の符号位置）の順）．
     同じモジュールへの参照が何度在っても，1 度だけ並べる．参照先の無い参照と，
     自分自身への参照は，飛ばす
2. 部分の各々の文字を整える
   - Unicode の正規化形式 C（NFC）に直す
   - 行に分け（`str.splitlines`．`\\r\\n` も `\\n` も同じ），各々の行の末尾の空白を除く
     （`str.rstrip`．タブと全角の空白を含む）
   - 空の行が続く所は，空の行 1 つにする．先頭と末尾の空の行は除く
   - 行を `\\n` 1 つで繋ぐ（末尾に `\\n` は付けない）
3. 整えた部分を，この順に，`\\n` 3 つで繋ぐ（整えた部分の中に `\\n` 3 つは現れないので，
   部分の境目は取り違えられない）
4. それを UTF-8 にして SHA-256 を取り，16 進（小文字）の先頭の 8 桁に `@` を付ける

    印 = "@" + sha256("\\n\\n\\n".join(整えた部分の並び).encode("utf-8")).hexdigest()[:8]

「節の中身」は，読み取りの部品が渡す物（`Module.sections`）である：見出し 2 の行の次から，
次の見出し 2 の行の手前まで．前後の空白と空の行は除かれている．節が無い時は，空の文字列．
「なし」と書かれた節は，「なし」という文字のまま使う．参照は，前提の箇条書きの行の，
バッククォートで囲んだ名前（`Module.premises` の `.ref`）

この作り方から決まる事

- 変わらない：行末の空白，空の行の数（1 行と 2 行以上），節の前後の空の行，改行の符号，
  同じ文字の別の表し方（濁点の付いた仮名を 1 文字で書くか 2 文字で書くか）
- 変わらない：導出・要約・属性・検証・添付・文献の節，添付のファイル，書式に無い節，
  モジュール自身の名前，参照先の主張の他の節
- 変わる：前提の節，主張の節，参照先の名前と主張の節の，上の他の全ての違い．行頭と行の途中の空白，
  空の行の有無（0 行と 1 行），全角と半角の違い，前提の行の順を含む

正規化形式 C は，Unicode の版が上がっても，既に在る文字については結果が変わらない．
`python3` の版が古いと，新しい Unicode の文字が正規化されずに残る事が在るが，その文字を
使わない限り，印は `python3` の版に依らない
"""
import hashlib
import unicodedata

# 検証用の束に入る節
PREMISES = "前提"
CLAIM = "主張"

# 整えた部分を繋ぐ文字列
_BETWEEN = "\n\n\n"


def of(modules):
    """全てのモジュールの今の検証の印を作る．`{モジュール名: 印}` を返す．このファイルの冒頭を見よ"""
    by_name = {module.name: module for module in modules}
    return {module.name: _stamp(_bundle(module, by_name)) for module in modules}


# ここから下は，このファイルの中だけで使う


def _bundle(module, by_name):
    """検証用の束を，整える前の部分の並びにする（冒頭の 1）"""
    parts = [module.sections.get(PREMISES, ""), module.sections.get(CLAIM, "")]
    refs = {p.ref for p in module.premises if p.ref is not None and p.ref in by_name and p.ref != module.name}
    for name in sorted(refs, key=lambda name: (_tidy(name), name)):
        parts += [name, by_name[name].sections.get(CLAIM, "")]
    return parts


def _tidy(text):
    """部分の文字を整える（冒頭の 2）"""
    lines = []
    for line in unicodedata.normalize("NFC", text).splitlines():
        line = line.rstrip()
        # 空の行は，前の行が空でない時だけ残す（先頭の空の行と，続く空の行が落ちる）
        if line or (lines and lines[-1]):
            lines.append(line)
    if lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def _stamp(parts):
    """部分の並びから，検証の印を作る（冒頭の 2〜4）"""
    joined = _BETWEEN.join(_tidy(part) for part in parts)
    return "@" + hashlib.sha256(joined.encode("utf-8")).hexdigest()[:8]
