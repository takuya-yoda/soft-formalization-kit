"""記録：合格した検証レポートを，モジュールのフォルダに置き，著者検証の節に検証の行を書く

**道具の中で，既に在るモジュールの根の下に書くのは，ここだけである．** 他の部品とサブコマンドは，
既に在るモジュールの根の下に書かない（出力の部品 `output.py` は，モジュールの根の下に書く事を，止めて守っている）．
モジュールの根そのものを新しく置く所は，他に 1 つ在る：`install --example` が，例題を，モジュールの根ごと
導入先に写す（`installer.py` の `_example`．導入先に，その経路の物が既に在れば，何も書かずに止まる）．
ここが書くのは，次の物だけである

- 検証レポート：モジュールのフォルダの下の `verification/<日付>_<符号>.md`
- 検証の行：正本の，著者検証の節に 1 行

      - <検証者>, <方法の語>（レポート `verification/<日付>_<符号>.md`）, <日付>, <今の検証の印>

  方法の語は，設定の `[verify]` に在る，その符号の語である．`confidence.py` の `method_word` で引く
  （語を引くのは，そこだけである．語が設定の方法に当たる事も，そこが確かめる）

- 検証レポートと共に残す物（`numerical` のスクリプトと結果）：検証レポートと同じ名前のフォルダ
  `verification/<日付>_<符号>/` の下．渡された時だけ．正本の添付の節には書かない

第三者検証の節には，書かない．書く口を持たない（自動検証は，誰が頼んでも，著者検証として記録する）

ここが消すのは，打ち直しで置き換える行が指していた，古い検証レポートと，それと同じ名前のフォルダだけである
（下の「打ち直しの置き換え」）

途中で書けなくなった時は，途中まで書いた物を取り除いて，モジュールのフォルダを，打つ前の状態に戻してから
止まる（下の「書く順と，途中で書けなくなった時」）

入口は `record(cfg, module, code, verdict, content, files=())` の 1 つだけである

    from verify import recorder

    done = recorder.record(cfg, module, "derivation", verdict, content)
    done.row       書いた検証の行（行頭の `- ` から．改行は含まない）
    done.report    置いた検証レポートの経路（リポジトリの根からの相対）
    done.replaced  新しい行に置き換えた，前の行の一覧（書かれていた通り）．置き換えていなければ，空
    done.removed   消した経路の一覧（リポジトリの根からの相対）．古い検証レポートと，同じ名前のフォルダ．
                   同じ名前で置き直した検証レポートと，同じ名前で置き直したフォルダ（`files` の物を
                   置いた先）は，含まない．消していなければ，空
    done.moved     検証レポートと同じ名前のフォルダに置いた物の経路の一覧（リポジトリの根からの相対．名前の順）
    done.leftover  古い物のうち，消せずに残った物の，今在る経路の一覧（リポジトリの根からの相対）．
                   記録は済んでいる．残っていなければ，空

- `module`：対象のモジュール（`modules.py` の `Module`）．`checker.check` が返した物を渡す（今の検証の印
  `module.stamp` を，行に書く為）
- `code`：方法の符号（`vreport.py` の `METHODS`）
- `verdict`：検証レポートを読んだ結果（`vreport.py` の `Verdict`）．検証者と日付を，ここから取る
- `content`：置く検証レポートの中身（bytes）．合否を導いた物と同じ中身を，そのまま置く
- `files`：検証レポートと共に残す物．（フォルダの中での相対の経路（区切りは `/`），写す元のファイルの `Path`）の
  並び．中身をそのまま写す．写す元は消さない（作業の置き場の物を消すのは，出力の部品である）．
  どの方法で，作業の置き場のどれを残すかは，呼ぶ側（`record`）が決める

**合否は，ここでは見ない．** 合格した検証レポートだけを渡すのは，呼ぶ側（`record`）の務めである．
合否の規則は，検証レポートの部品（`vreport.py`）だけに在る

打ち直しの置き換え

- 置き換えるのは，著者検証の節の行のうち，検証者が `verdict.who` と同じで，方法の中の（検証者の欄の後ろの），
  バッククォートで囲んだ経路が，符号 `code` の検証レポートの形（`verification/<日付>_<符号>.md` か，
  番号を足した `verification/<日付>_<符号>_<番号>.md`）の行である．見分けるのは経路で，方法の語は見ない
  （方法の語は，設定で変わる）．経路の形は，下の `_report` の 1 か所に在る
- その行を，同じ位置で，新しい行に替える．当たる行が 2 つ以上在る時（手で写した時など）は，最初の行の位置の
  1 行にして，残りを消す
- 行が指していた検証レポートと，それと同じ名前のフォルダ（`numerical` のスクリプトと結果を置くフォルダ）を消す．
  同じ名前で置き直す時も，古い，同じ名前のフォルダの中身は，新しい物に混ざらない（古い物は，新しい物を置く前に，
  除けてある．下の「書く順と，途中で書けなくなった時」）
- 人が書いた行（経路の無い行，他のファイルを指す行），他の検証者の行，他の符号の行，第三者検証の節には，
  触れない．その行が指すファイルも，`verification/` の下の他の物も，消さない

検証レポートの名前

- 名前は `<日付>_<符号>`．その名前の検証レポートを，置き換える行が指していた時は，同じ名前で置き直す
- 置き換えの対象でないのに，その名前のファイルか，同じ名前のフォルダが既に在る時（同じ日に，同じ符号を，
  別の検証者で記録した時など）は，上書きせずに，`_2` から番号を足して，空いている最初の名前にする．
  規則は，下の `_place` の 1 か所に在る

正本の書き換え

- 置き換える行が在る時は，上の通りに替える．無い時は，次の通りに足す
- 著者検証の節が，「なし」か，最も低い段の名前（既定は「未検証」）だけの時は，その中身を行と入れ替える．
  箇条書きの印を付けた「- なし」「- 未検証」も同じ．節が見出しだけの時は，見出しの次に行を入れる
- 他の時は，節の最後の行（空でない行）の次に，行を足す．先に在る行は，そのまま残る
- 節の見分け方は，読み取りの部品（`modules.py`）と同じである：見出し 2 の行．囲まれたコードの中は読まない．
  同じ節が 2 つ在る時は，先の物
- 書き換えるのは，上の行（書く行と，置き換える行）だけである．他の節，他の行，改行の符号（`\\r\\n` の正本には `\\r\\n` で足す），
  先頭の BOM，末尾の改行の有無は，1 バイトも変えない
- 末尾に改行の無い正本で，重なった行のうち消す行が，正本の最後の行である時は，その前の行の改行も除く
  （末尾に改行が無いままにする為．消す行との間に空行が在れば，その空行も消える）

書く前に止まる時（`Stop`．何も書かない）

- 行に書く方法の語が，設定の方法のどれにも当たらない（書くと，行が最も低い段になる）
- 正本を UTF-8 として読めない，正本に著者検証の節が無い
- モジュールのフォルダの `verification` が，リンクである（指す先が，モジュールのフォルダの中でも，先が無くても）．
  リンクの先は，モジュールのフォルダの下ではない（リポジトリの外の事も在る）ので，そこには書かず，
  そこの物を消さない（`_unlinked`）．`verification/` の直下の物（古い検証レポート，同じ名前のフォルダ）が
  リンクの時は，止まらずに，リンクだけを除けて消す（指す先には触れない）

書く順と，途中で書けなくなった時

書く物と消す物を全て決めてから，次の順に進める（`_write`）．どの段で書けなくなっても，前の段を逆に辿って，
打つ前の状態に戻せる順である

1. 古い物（置き換える行が指していた検証レポートと，同じ名前のフォルダ）を，`verification/` の下の一時のフォルダ
   （名前が `.sfk-replaced-` で始まる物）に除ける．名前を替えるだけで，消さない
2. 新しい検証レポートと，共に残す物を置く．置く先は，1 で空いている．先に在る物には，上書きしない
3. 正本を書く．行は，置いた検証レポートを指す
4. 除けた古い物を，一時のフォルダごと消す

- 1〜3 の途中で書けなくなった時（`OSError`）は，戻す（`_undo`）：正本を元の中身に戻し，2 で置いた物を取り除き，
  1 で除けた物を元の名前に戻す．その後に `Stop`．行も，古い検証レポートも，打つ前のままである．
  戻せなかった物が在る時は，`Stop` の文が，どこに何が残ったかと，直し方を言う
- 4 で消せなかった時は，止まらない（記録は済んでいる）．残った物の経路を，`done.leftover` で返す．
  残るのは，一時のフォルダの中で，どの行も指さない
- 正本は，同じファイルに書く（別のファイルに書いて置き換える形にはしない．正本の権限と，リンクである事を，
  変えない為）．書き込み禁止の正本には，書けずに，上の通りに戻して止まる
"""
import os
import re
import shutil
import tempfile
from collections import namedtuple
from pathlib import Path

from check import confidence
from core.common import Stop
from core.modules import NONE, in_code, quoted, relative
from core.output import is_inside

# 検証の行を書く節．書式に固定で，設定では変えられない
SECTION = "著者検証"
# 検証レポートを置く，モジュールのフォルダの下のフォルダ
FOLDER = "verification"

Recorded = namedtuple("Recorded", "row report replaced removed moved leftover")


def record(cfg, module, code, verdict, content, files=()):
    """合格した検証レポートを置き，検証の行を書く．このファイルの冒頭を見よ"""
    source = _read(module)
    # 置き換える行（前の自動検証の行）を，先に見分ける．検証レポートを置く名前が，それに依る
    old = _old_rows(source, verdict.who, code)
    stale = [path for item in old for path in item.paths]
    # 置く先がリンクを通る時は，何も書かず，何も消さずに，ここで止まる
    _unlinked(module, code)
    place = _place(module, verdict.date, code, stale)
    beside = _beside(place, files)
    # 行に書く方法の語
    word = confidence.method_word(cfg, code)
    row = "- {}, {}（レポート `{}`）, {}, {}".format(verdict.who, word, place, verdict.date, module.stamp)
    # 書く物と消す物を全て決めてから，書く（途中で書けなくなった時は，打つ前の状態に戻して止まる）
    edited = _with_row(source, row, old, cfg.levels[0].name)
    target = module.folder / place
    steps = _Steps()
    try:
        _write(steps, module, stale, target, content, beside, source.raw, edited)
    except OSError as error:
        raise _stopped(module, code, error, _undo(cfg, steps, module))
    # 記録は済んだ．除けた古い物を消す．消せなくても，止まらない
    _discard(steps)
    gone = [path for path, aside in steps.moved if not os.path.lexists(str(aside))]
    kept = [aside for _path, aside in steps.moved if os.path.lexists(str(aside))]
    # 同じ名前で置き直した検証レポートとフォルダは，消した経路に出さない
    again = (target, target.with_suffix("") if beside else None)
    return Recorded(
        row,
        relative(target, cfg.root),
        [item.text for item in old],
        [relative(path, cfg.root) for path in gone if path not in again],
        sorted(relative(module.folder / path, cfg.root) for path, _origin in beside),
        [relative(path, cfg.root) for path in kept],
    )


# ここから下は，このファイルの中だけで使う

# 読んだ正本．`lines` は改行の符号を含む行（繋ぐと元の文字列に戻る），`bare` は改行の符号を除いた行，
# `endings` は各々の行の改行の符号（末尾に改行の無い最後の行では，空の文字列）．
# `start` は著者検証の節の見出しの行の番号，`end` は節の終わり（次の見出しの行の番号か，行の数）．
# `raw` は，読んだ通りの中身（bytes）
_Source = namedtuple("_Source", "lines bare endings start end raw")

# 置き換える行．`first` から `last` までが，その行（字下げした続きの行を含む）の行の番号．
# `text` は書かれていた行（行頭の `- ` から），`paths` は行が指していた検証レポートの経路
_Old = namedtuple("_Old", "first last text paths")

def _report(code):
    """符号 `code` の検証レポートの経路（モジュールのフォルダからの相対）の形．番号を足した名前を含む"""
    return re.compile(r"{}/\d{{4}}-\d{{2}}-\d{{2}}_{}(?:_[0-9]+)?\.md".format(re.escape(FOLDER), re.escape(code)))


def _beside(place, files):
    """検証レポートと共に残す物の，（置く経路（モジュールのフォルダからの相対），写す元）の並び

    置く先は，検証レポート `place` と同じ名前（`.md` を除いた物）のフォルダの下．そのフォルダは，
    置く時には無い：`_place` が，同じ名前のフォルダも空いている名前を選び，同じ名前で置き直す時は，
    `_write` が，古いフォルダを先に除ける
    """
    if not files:
        return []
    folder = place[: -len(".md")]
    for path, _source in files:
        if not is_inside(path):
            raise ValueError("フォルダの中での相対の経路でない：{}".format(path))
    return [("{}/{}".format(folder, path), source) for path, source in files]


def _unlinked(module, code):
    """検証レポートを置くフォルダ（モジュールのフォルダの `verification`）が，リンクであれば `Stop`

    出力の部品の `_really_inside` と同じ考え方である：置く先が，リンクを 1 つも通らずに，モジュールのフォルダの下に
    在る時だけ，書く．未だ無い時は，普通のフォルダを作るので，通す
    """
    base = module.folder / FOLDER
    if os.path.lexists(str(base)) and base.resolve() != module.folder.resolve() / FOLDER:
        raise Stop(
            "モジュール `{0}` のフォルダの `{1}` が，リンクです．道具は，リンクの先には書かず，リンクの先の物を"
            "消しません．何も書かずに止まりました．`{1}` を，モジュールのフォルダの中の普通のフォルダに直してから"
            "（リンクを消し，残したい検証レポートが在れば，作ったフォルダに写す），"
            "`python3 sfk record {0} --method {2}` を打ち直してください".format(module.name, FOLDER, code)
        )


def _place(module, date, code, stale):
    """検証レポートを置く経路（モジュールのフォルダからの相対．区切りは `/`）

    `stale` は，置き換える行が指していた検証レポートの経路の一覧である．名前 `<日付>_<符号>` が空いていれば
    （その名前のファイルも，フォルダも無いか，`stale` の物なら），その名前にする．空いていなければ，
    `_2` から番号を足して，空いている最初の名前にする
    """
    number = 1
    while True:
        stem = "{}_{}".format(date, code) if number == 1 else "{}_{}_{}".format(date, code, number)
        place = "{}/{}.md".format(FOLDER, stem)
        taken = any(os.path.lexists(str(module.folder / FOLDER / name)) for name in (stem + ".md", stem))
        if place in stale or not taken:
            return place
        number += 1


# 古い物を除ける，一時のフォルダの名前の頭（`verification/` の直下に作る）
_ASIDE = ".sfk-replaced-"


class _Steps:
    """モジュールのフォルダに加えた変更の控え．途中で書けなくなった時に，`_undo` が，これを逆に辿って戻す"""

    def __init__(self):
        self.aside = None  # 古い物を除けた，一時のフォルダ．除けていなければ `None`
        self.moved = []  # 除けた物：（元の経路，除けた先）．除けた順
        self.made = []  # 新しく作った物の経路．作った順
        self.rewritten = None  # 正本を書き始めた時の，元の中身（bytes）．書き始めていなければ `None`


def _write(steps, module, stale, target, content, beside, original, edited):
    """モジュールのフォルダに書く．順は，このファイルの冒頭の「書く順と，途中で書けなくなった時」の 1〜3

    した事を，その度に `steps` に控える．書けなくなった時は，`OSError` のまま返す（戻すのは，呼ぶ側）
    """
    base = module.folder / FOLDER
    # 1. 古い物を除ける．リンクは，辿らずに，リンクだけを除ける
    for path in dict.fromkeys(stale):
        file = module.folder / path
        folder = file.with_suffix("")
        for item, found in ((file, file.is_symlink() or file.is_file()), (folder, folder.is_symlink() or folder.is_dir())):
            if found:
                if steps.aside is None:
                    steps.aside = Path(tempfile.mkdtemp(prefix=_ASIDE, dir=str(base)))
                os.rename(str(item), str(steps.aside / item.name))
                steps.moved.append((item, steps.aside / item.name))
    # 2. 新しい物を置く．先に在る物には，上書きしない（作れなければ，`OSError`）
    if not base.is_dir():
        os.mkdir(str(base))
        steps.made.append(base)
    if beside:
        os.mkdir(str(target.with_suffix("")))
        steps.made.append(target.with_suffix(""))
        for path, origin in beside:
            (module.folder / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(str(origin), str(module.folder / path))
    with open(str(target), "xb") as file:
        steps.made.append(target)
        file.write(content)
    # 3. 行は最後に書く（行が，無い検証レポートを指さない様に）
    steps.rewritten = original
    module.file.write_bytes(edited)


def _undo(cfg, steps, module):
    """`_write` が途中までした事を，逆に辿って戻す．戻せなかった物について，残った所と直し方を言う文の一覧を返す

    文の中の経路は，リポジトリの根からの相対
    """
    failed = []

    def shown(path):
        return relative(path, cfg.root)

    if steps.rewritten is not None:
        try:
            if module.file.read_bytes() != steps.rewritten:
                module.file.write_bytes(steps.rewritten)
        except OSError:
            failed.append("正本 {} が，書きかけのままです（版の管理から，元の中身に戻してください）".format(shown(module.file)))
    for path in reversed(steps.made):
        try:
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(str(path))
            else:
                path.unlink()
        except OSError:
            failed.append("{} が，置かれたままです（消してください）".format(shown(path)))
    for path, aside in reversed(steps.moved):
        try:
            os.rename(str(aside), str(path))
        except OSError:
            failed.append("{} が，除けたままです（{} に戻してください）".format(shown(aside), shown(path)))
    if steps.aside is not None:
        # 一時のフォルダは，空の時だけ消す（戻せなかった物が中に残っている時は，消さない）
        try:
            os.rmdir(str(steps.aside))
        except OSError:
            pass
    return failed


def _discard(steps):
    """除けた古い物を，一時のフォルダごと消す．消せない物は，残す（何が残ったかは，呼ぶ側が見る）"""
    if steps.aside is not None:
        shutil.rmtree(str(steps.aside), ignore_errors=True)


def _stopped(module, code, error, failed):
    """途中で書けなくなった時の `Stop`．`failed` は，戻せなかった物の文の一覧（`_undo`）"""
    again = "`python3 sfk record {} --method {}`".format(module.name, code)
    if not failed:
        return Stop(
            "モジュール `{}` のフォルダに書けません：{}．途中まで書いた物は取り除き，モジュールのフォルダを，"
            "打つ前の状態に戻しました（行も，前の検証レポートも，そのままです）．書ける様に直してから，"
            "{} を打ち直してください".format(module.name, error, again)
        )
    return Stop(
        "モジュール `{}` のフォルダに書けません：{}．打つ前の状態に戻そうとしましたが，戻せなかった物が在ります："
        "{}．上の通りに直してから，{} を打ち直してください".format(module.name, error, "．".join(failed), again)
    )


def _read(module):
    """正本を読んで，行に分け，著者検証の節を見付ける（`_Source`）．読めない時と，節が無い時は `Stop`"""
    raw = module.file.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise Stop(
            "モジュール `{}` の正本を，UTF-8 として読めません．何も書かずに止まりました．"
            "正本を UTF-8 で保存し直してから，`python3 sfk verify` から打ち直してください".format(module.name)
        )
    lines, bare = text.splitlines(True), text.splitlines()
    endings = [line[len(plain) :] for line, plain in zip(lines, bare)]
    # 先頭の BOM は，見出しの判定の邪魔になるので，判定の時だけ外す
    if bare and bare[0].startswith("\ufeff"):
        bare[0] = bare[0][1:]
    heads = [i for i, (line, code) in enumerate(zip(bare, in_code(bare))) if line.startswith("## ") and not code]
    start = next((i for i in heads if bare[i][3:].strip() == SECTION), None)
    if start is None:
        raise Stop(
            "モジュール `{}` の正本に，「{}」の節が有りません．何も書かずに止まりました．"
            "`python3 sfk check` の誤りを直してから，`python3 sfk verify` から打ち直してください".format(
                module.name, SECTION
            )
        )
    end = next((i for i in heads if i > start), len(lines))
    return _Source(lines, bare, endings, start, end, raw)


def _old_rows(source, who, code):
    """著者検証の節の行のうち，置き換える行（`_Old`）の一覧．書かれた順

    置き換えるのは，検証者が `who` と同じで，方法の中の経路が，符号 `code` の検証レポートを指す行である．
    箇条書きの項目の読み方は，読み取りの部品（`modules.py` の `chunks`）と同じである：行頭の `- ` で始まる行と，
    字下げした続きの行
    """
    report, bare, found = _report(code), source.bare, []
    i = source.start + 1
    while i < source.end:
        first = i
        i += 1
        if not bare[first].startswith("- "):
            continue
        while i < source.end and bare[i].strip() and bare[i][:1] in " \t":
            i += 1
        item = "\n".join([bare[first][2:].strip()] + [line.strip() for line in bare[first + 1 : i]])
        # 行の読み方（検証者と，その後ろ．バッククォートで囲んだ経路）は，確度の部品と，読み取りの部品の物
        parts = confidence.split_row(item)
        if not parts or parts[0] != who:
            continue
        paths = [path for path in quoted(parts[1]) if report.fullmatch(path)]
        if paths:
            found.append(_Old(first, i - 1, "\n".join(bare[first:i]), paths))
    return found


def _with_row(source, row, old, lowest):
    """正本に，検証の行 `row` を書いた物（bytes）を返す．書き換え方は，このファイルの冒頭．ここでは書かない

    `old` は置き換える行（`_old_rows`），`lowest` は最も低い段の名前
    """
    lines, bare, endings, start, end = source[:5]
    lines = list(lines)
    if old:
        # 最初の物を，その位置で，行と入れ替える．残りは消す．行の番号がずれない様に，後ろから直す
        for item in reversed(old[1:]):
            del lines[item.first : item.last + 1]
        lines[old[0].first : old[0].last + 1] = [row + endings[old[0].last]]
        text = "".join(lines)
        if not endings[-1]:
            # 末尾に改行の無い正本：最後の行を消すと，前の行の改行が末尾に残る．それ（と，間の空行）を除く
            text = text.rstrip("\r\n")
        return text.encode("utf-8")
    filled = [i for i in range(start + 1, end) if bare[i].strip()]
    body = "\n".join(bare[start + 1 : end]).strip()
    if filled and body in (NONE, "- " + NONE, lowest, "- " + lowest):
        # 中身を，行と入れ替える．改行の符号は，入れ替える行の物
        lines[filled[0] : filled[-1] + 1] = [row + endings[filled[-1]]]
    else:
        # 節の最後の行（無ければ見出し）の次に，行を足す．改行の符号は，その行の物
        last = filled[-1] if filled else start
        if endings[last]:
            lines.insert(last + 1, row + endings[last])
        else:
            # 末尾に改行の無い正本：前の行に改行を足して，行を，改行を付けずに足す
            lines[last] += endings[0] or "\n"
            lines.insert(last + 1, row)
    return "".join(lines).encode("utf-8")
