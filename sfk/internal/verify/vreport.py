"""検証レポート：検証レポートの雛形を作り，書かれた検証レポートから，合否を導く

検証レポートは，1 回の自動検証（1 つのモジュールと 1 つの方法の組）の記録で，普通の `.md` である．
検証する人工知能が書く．人工知能は，合否を書かない．**合否は，ここが，下の「合格の条件」から導く．
合否の規則は，ここだけに在る**（スキルの本文にも，手順の文書にも，他の部品にも置かない）

入口は 2 つである．どちらも読むだけで，何も書かない

    from verify import vreport

    text = vreport.template(made, "derivation", "2026-12-23")     # 検証レポートの雛形の文字列
    verdict = vreport.judge(text, made, "derivation", readable)   # 書かれた検証レポートを読む
    verdict.passed         合格か．欠けが 1 つも無い時に真
    verdict.who            検証者（「対象」の節の物）
    verdict.date           日付（「対象」の節の物）
    verdict.defects        欠けの一覧（`Defect`）．検証レポートの節の順．合格の時は空
    verdict.reservations   留保の項目の一覧．合否には関わらない

`made` は，道具が今作った検証の資料（`material.py` の `Material`）である．`readable` は，読んでよい物を
見分ける為の材料（下の `Readable`．検証の資料・手順の文書・画像・文献の PDF・作業の置き場の経路）で，呼ぶ側が，
リポジトリの根からの相対の経路で渡す．呼ぶ側は，経路を渡すだけである．何を読んでよい物とするかは，
ここ（下の `SOURCES`）が決める
雛形を作業の置き場に書くのは `verify`，合格した検証レポートをモジュールのフォルダに置くのは記録の部品
（`recorder.py`）で，作業の置き場でのファイル名は下の `FILE` である

`judge` が返すのは，合否を導けた時だけである．検証レポートが，下の「書式の誤り」に当たる時は，
合否を導かずに `Stop` を投げる（終了コード 2．不合格の 1 とは別である）

置かれた検証レポートから，指紋だけを取り出す入口が，もう 1 つ在る．検査（行が引くファイルの部品 `linked.py`）が，
検証の後に検証の資料が変わった事を見つける為に使う．合否は導かず，書式の誤りでも止まらない

    vreport.fingerprint_of(text)   「対象」の節の「検証の資料の指紋」の値．検証レポートでない文字列
                                   （「対象」の節が無い，その欄が無い・空）では `None`

`--help` に出す一覧も，ここから作る（規則と食い違わない様に，下の定数から組み立てる）

    vreport.listing()       方法の符号の一覧
    vreport.conditions()    合格の条件の一覧
    vreport.sources()       読んでよい物の一覧
    vreport.kinds()         欠けの種類の符号の一覧
    vreport.problems()      書式の誤りの符号の一覧

方法

自動検証の方法は，道具に固定の 3 種類である．下の `METHODS` の 1 か所に定める．符号は，ファイル名と
JSON に出るので，版を跨いで変えない．検証の行に書く方法の語は，ここには置かない．語は設定の `[verify]` に在り
（既定は `config.py` の `DEFAULTS` の `verify` の 1 か所），行に書く時は `confidence.py` の `method_word` が引く．
`--help` の一覧（`listing`）に出す既定の語も，`config.py` の既定から引く．
他の部品が，ある方法を名指す時は，符号の名前（`DERIVATION` `NUMERICAL` `LITERATURE`）で引く．
どの組にどの方法を当てるか（方法の既定，当てはまらない組）は，ここでは決めない（`pairing.py`）．
`KEEPS_WORK` は，検証する人工知能が作業の置き場に書いた物を，合格の時に，検証レポートと共に
モジュールのフォルダに残す方法である

検証レポートの形

節は見出し 2 で書く．節の名前は固定で，設定では変えられない（下の `SUBJECT` と `SECTIONS`）．
この他の節は，在ってよい（途中の計算など）．読まず，合否に数えない．
同じ名前の節が 2 つ以上在る時は，全ての中身を合わせて，1 つの節として読む（下の `_merged`．
1 つでも項目が在れば，その節は「なし」でない．先の節に「なし」と書いて，後ろの節に欠けを書いても，欠けに数える）

    ## 対象
    - モジュール：甲
    - 方法：derivation
    - 検証者：（検証する人工知能が，モデルの名を埋める）
    - 日付：2026-12-23
    - 検証の資料の指紋：0123456789abcdef
    ## 読んだファイル
    ## 確かめた事
    ## 未定義語
    ## 隠れた仮定
    ## 再現できなかった段
    ## 確かめられなかった事
    ## 留保

「対象」の節は，欄を「`- 名前：値`」の行で書く（区切りは，全角か半角のコロン）．雛形では，
検証者の他の欄を，道具が埋めて渡す．同じ名前の欄が 2 つ以上在る時（「対象」の節が 2 つ在る時も）は，
値が全て同じなら，その値と読む．食い違う時は，どの値の検証レポートかを決められないので，書式の誤りである

他の節は，「なし」か，項目の並びを書く．読み方は正本と同じである（`modules.py` の `is_none` と `chunks`）

- 「なし」は，節の中身が「なし」か「- なし」だけの時
- 項目は，行頭の `- ` で始まる箇条書きの 1 つ．字下げした続きの行は，前の項目に足す
- 箇条書きの外に書いた文は，項目ではない．ただし，捨てない．「確かめた事」の件数には数えず，他の節では，
  文の塊を 1 つの項目と同じに扱う（欠けの節では欠けに数え，「読んだファイル」では経路として読む）．
  合格するには，決まった形で書く事になる

合格の条件（全てを満たす時に合格．規則は，下の `_defects` の 1 か所に在る）

- 「読んだファイル」に，読んでよい物の他が無い．1 項目は，1 つの経路か，1 つの URL だけである．
  項目の全体（全体を囲んだバッククォートと `<…>` は外す）が，読んでよい物（下の `SOURCES` の 1 か所）の
  どれか 1 つと合う時だけ，読んでよい物と読む．読んでよい物の後ろに，他の経路や但し書きを続けた項目は，
  読んでよい物の他である
  - 検証の資料，手順の文書，検証の資料に載った画像，検証の資料に載った文献の PDF：その経路と同じ項目
    （`readable` の `material` `procedure` `images` `pdfs`）．経路は，`./` と `..` を畳み，NFC に直してから比べる．
    文献の PDF は，対象のモジュールの文献の節が引く物だけが，資料に載る．引いていない文献の PDF は，
    読んでよい物の他である
  - その組の作業の置き場の中の物（検証レポートを含む）：作業の置き場（`readable.workspace`）か，その下を指す
    経路で，空白も，`..` も含まない項目．在るかは見ない（消した物を，読んだと書いてもよい）．
    空白を含む項目は，2 つの物を並べた項目と見分けられないので，1 つの経路とは読まない
  - URL：`http://` か `https://` で始まり，空白を含まない項目

  「なし」と書いた節は，この条件を満たす
- 「確かめた事」に，項目が 1 件以上在る（下の `REQUIRED`）
- 「未定義語」「隠れた仮定」「再現できなかった段」「確かめられなかった事」に，「なし」と書いてある
  （下の `MUST_BE_NONE`）
- 「留保」は問わない

満たさない条件の 1 つずつが，欠けの 1 種類である（下の `KINDS`．節ごとに 1 つ）．欠けの符号は，
JSON に出るので，版を跨いで変えない

書式の誤り（`Stop`．下の `_wellformed` の 1 か所に在る．見る順に並べる．符号は下の `PROBLEMS` で，
`Stop` の `data` の `problem` に入る．検証レポートのファイルが無い時は，呼ぶ側が，同じ形で止まる）

1. 「対象」の節が無い
2. 「対象」の節の同じ欄に，食い違う値が在る（「対象」の節が 2 つ在る時など）
3. 「対象」の節の，モジュール・方法の符号・検証の資料の指紋が，今の検証の資料（`made`）と符号（`code`）に
   合わない．`verify` の後にモジュールが書き換えられた時が，これである．検証レポートを直しても記録
   できないので，下の誤りより先に見て，`verify` から打ち直す様に言う
4. 上の形の節のどれかが無い
5. 「対象」の他の節のどれかに，何も書かれていない（未だ埋めていない節である．「なし」と書いた節ではない）
6. 「対象」の節の検証者が，空か，カンマ・バッククォート・改行を含む（検証の行が，行として読めなくなる）
7. 「対象」の節の日付が，`YYYY-MM-DD` の形（半角の数字）でないか，暦に無い日付である（`2026-13-45` など．
   日付は，検証の行と，検証レポートを置くファイル名になる）
8. 「読んだファイル」に，絶対の経路が在る（`/`，`~`，`\\`，ドライブの文字，`file:` で始まる語．
   項目の頭でなくても，項目のどこに在っても当たる．検証レポートは，モジュールのフォルダに置かれて，
   リポジトリと共に配られる）
"""
import datetime
import posixpath
import re
import unicodedata
from collections import namedtuple

from core.common import Stop
from core.config import DEFAULTS
from core.modules import NONE, bullets, chunks, in_code, is_none

# 作業の置き場に置く時のファイル名．`report` `summary` `findings` `analysis` で始まる名前にしない：
# Claude Code には，別の文脈が，その名前の `.md` を書く事を，本体が止める版が在る（検証する人工知能が，
# 検証レポートを書けなくなる．`tests/test_workspace_names.py`）
FILE = "verification-report.md"

# 検証する人工知能が読む手順の文書の，道具のフォルダ（`sfk/`）の中でのファイル名．検証レポートの書き方は，
# そこに在る（合否の規則は，そこには書かない）．`verify` が経路を出力で言い，`record` が，読んでよい物に数える
PROCEDURE = "VERIFYING.md"

# 方法の符号．他の部品は，符号を文字列で書かずに，この名前で引く
DERIVATION, NUMERICAL, LITERATURE = "derivation", "numerical", "literature"

# 方法：符号，する事．検証の行に書く方法の語は，設定の `[verify]` に在る（既定は `config.py` の `DEFAULTS`）
Method = namedtuple("Method", "code does")
METHODS = (
    Method(DERIVATION, "前提だけから，導出の手順に従って，主張を導き直す"),
    Method(NUMERICAL, "コードを書いて走らせ，主張と数値で突き合わせる"),
    Method(LITERATURE, "文献の節が引く文献と，主張を突き合わせる"),
)
# 検証する人工知能が作業の置き場に書いた物（スクリプト，結果）を，検証レポートと共に残す方法
KEEPS_WORK = (NUMERICAL,)

# 「対象」の節と，その欄の名前．雛形に書く順
SUBJECT = "対象"
MODULE, METHOD, WHO, DATE, FINGERPRINT = "モジュール", "方法", "検証者", "日付", "検証の資料の指紋"
FIELDS = (MODULE, METHOD, WHO, DATE, FINGERPRINT)

# 「対象」の他の節．雛形に書く順
READ, CHECKED, RESERVATIONS = "読んだファイル", "確かめた事", "留保"
MUST_BE_NONE = ("未定義語", "隠れた仮定", "再現できなかった段", "確かめられなかった事")
REQUIRED = (CHECKED,)
SECTIONS = (READ, CHECKED) + MUST_BE_NONE + (RESERVATIONS,)

# 欠けの種類：符号，それを書く節，人向けの出力での見出し，その節の合格の条件（`--help` に出す文）．
# 節ごとに 1 つで，検証レポートの節の順に並べる．符号は JSON に出るので，版を跨いで変えない
Kind = namedtuple("Kind", "code section title wants")
KINDS = (
    Kind("read-outside", READ, READ + "（読んでよい物の他が在る）", "読んでよい物の他が無い"),
    Kind("check-absent", CHECKED, CHECKED + "（1 件も無い）", "項目が 1 件以上在る"),
    Kind("term-undefined", "未定義語", "未定義語", "「なし」と書いてある"),
    Kind("assumption-hidden", "隠れた仮定", "隠れた仮定", "「なし」と書いてある"),
    Kind("step-unreproduced", "再現できなかった段", "再現できなかった段", "「なし」と書いてある"),
    Kind("matter-unverified", "確かめられなかった事", "確かめられなかった事", "「なし」と書いてある"),
)

# 書式の誤り：符号と，その意味（`--help` に出す文）．符号は JSON に出るので，版を跨いで変えない．
# 検査の結果の符号（`codes.py`）と同じ名前は，使わない（検査の `section-missing` `section-empty` は，
# 正本の節についての，別の意味の符号である）．同梱のテスト `test_code_names.py` が，重なりを見る．
# `REPORT_MISSING` だけは，ここでは投げない（ファイルを読むのは呼ぶ側で，この符号で止まるのも呼ぶ側である）
Problem = namedtuple("Problem", "code says")
REPORT_MISSING = Problem("report-missing", "検証レポートのファイルが無い．verify を先に打つ")
SUBJECT_CONFLICT = Problem("subject-conflict", "「対象」の節の同じ欄に，食い違う値が在る（「対象」の節が 2 つ在る時など）")
SUBJECT_MISMATCH = Problem("subject-mismatch", "「対象」の節が，今の検証の資料と合わない．verify から打ち直す")
SECTION_MISSING = Problem("report-section-missing", "検証レポートの節が欠けている")
SECTION_EMPTY = Problem("report-section-empty", "検証レポートの節に何も書かれていない")
VERIFIER_UNREADABLE = Problem("verifier-unreadable", "検証者が空か，カンマ・バッククォート・改行を含む")
DATE_UNREADABLE = Problem("date-unreadable", "日付が YYYY-MM-DD の形でないか，暦に無い日付である")
PATH_ABSOLUTE = Problem("path-absolute", "「読んだファイル」に絶対の経路が在る")
PROBLEMS = (
    REPORT_MISSING,
    SUBJECT_CONFLICT,
    SUBJECT_MISMATCH,
    SECTION_MISSING,
    SECTION_EMPTY,
    VERIFIER_UNREADABLE,
    DATE_UNREADABLE,
    PATH_ABSOLUTE,
)

# 検証レポートに在った欠けの 1 種類：種類（`Kind`）の符号・節・見出しと，項目の一覧（検証レポートの文のまま）
Defect = namedtuple("Defect", "code section title items")
Verdict = namedtuple("Verdict", "passed who date defects reservations")

# 読んでよい物を見分ける為の材料．呼ぶ側が渡す．経路は，リポジトリの根からの相対（区切りは `/`）
# - `material`：検証の資料の経路
# - `procedure`：手順の文書の経路
# - `images`：検証の資料に載った画像の経路の一覧
# - `pdfs`：検証の資料に載った文献の PDF の経路の一覧
# - `workspace`：その組の作業の置き場（フォルダ）の経路
Readable = namedtuple("Readable", "material procedure images pdfs workspace")


def listing():
    """方法の一覧（`--help` に出す）．1 行が，符号，検証の行に書く方法の語の既定，する事"""
    width = max(len(known.code) for known in METHODS)
    words = DEFAULTS["verify"]
    return "\n".join("  {}  {}．{}".format(known.code.ljust(width), words[known.code], known.does) for known in METHODS)


def conditions():
    """合格の条件の一覧（`--help` に出す）．1 行が，節の名前と，その条件"""
    rows = [(kind.section, kind.wants) for kind in KINDS] + [(RESERVATIONS, "問わない")]
    return "\n".join("  {}{}".format(_padded(name, 24), text) for name, text in rows)


def sources():
    """読んでよい物の一覧（`--help` に出す）．1 行が，読んでよい物の 1 種類"""
    return "\n".join("  " + source.says for source in SOURCES)


def kinds():
    """欠けの種類の一覧（`--help` に出す）．1 行が，符号と，人向けの出力での見出し"""
    return _coded((kind.code, kind.title) for kind in KINDS)


def problems():
    """書式の誤りの一覧（`--help` に出す）．1 行が，符号と，その意味"""
    return _coded(PROBLEMS)


def template(made, code, date):
    """検証レポートの雛形の文字列を作る

    `made` は検証の資料（`Material`），`code` は方法の符号，`date` は日付（`YYYY-MM-DD`）．
    「対象」の節は，検証者の他を埋める．他の節は，見出しだけを書く
    """
    values = {MODULE: made.module, METHOD: code, WHO: "", DATE: date, FINGERPRINT: made.fingerprint}
    lines = ["# 検証レポート", "", "## " + SUBJECT, ""]
    lines += ["- {}：{}".format(name, values[name]) for name in FIELDS]
    for section in SECTIONS:
        lines += ["", "## " + section]
    return "\n".join(lines) + "\n"


def judge(text, made, code, readable):
    """書かれた検証レポート `text` を読んで，合否（`Verdict`）を返す．このファイルの冒頭を見よ

    `made` は，道具が今作った検証の資料（`Material`），`code` は方法の符号，`readable` は，読んでよい物の
    経路（`Readable`）である．検証レポートが書式の誤りに当たる時は，`Stop` を投げる
    """
    sections = _sections(text)
    subject = _wellformed(sections, made, code)
    defects = _defects(sections, readable)
    return Verdict(not defects, subject[WHO], subject[DATE], defects, _items(sections[RESERVATIONS]))


def fingerprint_of(text):
    """文字列 `text` を検証レポートとして読み，「対象」の節の指紋の値を返す．このファイルの冒頭を見よ

    検証レポートでない文字列（「対象」の節が無い，指紋の欄が無い・空）では `None`．読むだけで，`Stop` を投げない
    """
    sections = _sections(text)
    if SUBJECT not in sections:
        return None
    return _fields(sections).get(FINGERPRINT) or None


# ここから下は，このファイルの中だけで使う


def _defects(sections, readable):
    """合格の条件（このファイルの冒頭）に照らして，欠けの一覧を返す．合否の規則は，この関数の 1 か所である

    欠けが 1 つも無い時が，合格である．並びは，検証レポートの節の順（`KINDS` の順）．
    `sections` は，書式の誤りが無いと確かめた物（`_wellformed`）
    """
    defects = []
    for kind in KINDS:
        items = _items(sections[kind.section])
        if kind.section == READ:
            # 読んでよい物の他が在る事が，欠けである．それだけを並べる
            items = [item for item in items if not _may_read(item, readable)]
            lacking = bool(items)
        elif kind.section in REQUIRED:
            # 項目（行頭の `- ` の箇条書き）が 1 件も無い事が，欠けである．並べる項目は無い
            lacking = is_none(sections[kind.section]) or not bullets(sections[kind.section])[0]
            items = []
        else:
            # 「なし」でない事が，欠けである．書かれた物の全てを並べる
            lacking = bool(items)
        if lacking:
            defects.append(Defect(kind.code, kind.section, kind.title, items))
    return defects


def _items(body):
    """節の中身を，項目の一覧として読む．「なし」の節は，空の一覧

    項目は，行頭の `- ` の箇条書き（字下げした続きの行は，前の項目に足す）．箇条書きの外に書いた文も，
    捨てずに，塊ごとに 1 つの項目として並べる（書かれた順）
    """
    return [] if is_none(body) else [text for _kind, text in chunks(body)]


def _same(item, path):
    """項目 `item` が，経路 `path` と同じ物を指すか（`./` と `..` を畳み，NFC に直して比べる）"""
    return _normal(item) == _normal(path)


def _in_workspace(item, folder):
    """項目 `item` が，作業の置き場 `folder` か，その下を指す，1 つの経路か

    空白を含む項目は，2 つの物を並べた項目と見分けられないので，1 つの経路とは読まない．`..` を含む項目も読まない
    """
    path = unicodedata.normalize("NFC", item).replace("\\", "/")
    if re.search(r"\s", path) or ".." in path.split("/"):
        return False
    return (_normal(path) + "/").startswith(_normal(folder) + "/")


# URL の形：`http://` か `https://` で始まり，空白を含まない
_URL = re.compile(r"https?://\S+", re.I)

# 読んでよい物：`--help` に出す文と，項目がそれに当たるかを答える関数（項目，材料 `Readable`）．
# 「読んだファイル」の 1 項目は，このどれか 1 つと，全体で合う時だけ，読んでよい物である．
# 読んでよい物を足す時は，ここに足す（`Readable` に材料が要れば，それも）．`--help` の一覧は，ここから出来る
Source = namedtuple("Source", "says holds")
SOURCES = (
    Source("検証の資料", lambda item, given: _same(item, given.material)),
    Source("手順の文書（sfk/{}）".format(PROCEDURE), lambda item, given: _same(item, given.procedure)),
    Source(
        "検証の資料が「読んでよい画像」に並べた画像",
        lambda item, given: any(_same(item, image) for image in given.images),
    ),
    Source(
        "検証の資料が「読んでよい文献の PDF」に並べた PDF",
        lambda item, given: any(_same(item, pdf) for pdf in given.pdfs),
    ),
    Source(
        "その組の作業の置き場と，その中の物（検証レポートを含む．経路に，空白と .. を含まない物）",
        lambda item, given: _in_workspace(item, given.workspace),
    ),
    Source("http:// か https:// で始まる URL（空白を含まない物）", lambda item, given: bool(_URL.fullmatch(item))),
)


def _may_read(item, readable):
    """「読んだファイル」の項目 `item` が，読んでよい物（上の `SOURCES`）の 1 つと，全体で合うか"""
    item = _bare(item)
    return any(source.holds(item, readable) for source in SOURCES)


def _bare(item):
    """「読んだファイル」の項目から，全体を囲んだバッククォートか `<…>` を外す"""
    item = item.strip()
    for opens, closes in (("`", "`"), ("<", ">")):
        if len(item) >= 2 and item.startswith(opens) and item.endswith(closes):
            item = item[1:-1].strip()
    return item


def _normal(path):
    """経路を，比べる為に整える（NFC，区切りは `/`，`./` と `..` を畳む）"""
    return posixpath.normpath(unicodedata.normalize("NFC", path).replace("\\", "/"))


def _sections(text):
    """検証レポートの文字列を，節の名前 → 中身 に分ける．読み方は正本と同じである

    見出し 2 で分ける．囲まれたコードの中の `## ` は，見出しとして読まない．同じ名前の節が 2 つ以上在る時は，
    全ての中身を合わせる（`_merged`．正本の読み方とは，ここが違う：正本は先の物だけを読み，検査が誤りを言う）
    """
    found, current = {}, None
    lines = text.splitlines()
    for line, code in zip(lines, in_code(lines)):
        if line.startswith("## ") and not code:
            current = []
            found.setdefault(line[3:].strip(), []).append(current)
        elif current is not None:
            current.append(line)
    return {name: _merged(["\n".join(body).strip() for body in bodies]) for name, bodies in found.items()}


def _merged(bodies):
    """同じ名前の節の中身 `bodies`（書かれた順）を，1 つの節の中身に合わせる

    「なし」でない中身を，書かれた順に繋ぐ（1 つでも項目が在れば，その節は「なし」でない）．
    全てが「なし」か空の時は，「なし」（全てが空の時は，空）
    """
    written = [body for body in bodies if body and not is_none(body)]
    return "\n\n".join(written) if written else next((body for body in bodies if body), "")


# 「対象」の節の欄「名前：値」．区切りは，全角か半角のコロン
_FIELD = re.compile(r"\s*([^：:]+?)\s*[：:]\s*(.*)$", re.S)
# 検証者に書けない文字．検証の行（「- 検証者, 方法（レポート `経路`）, 日付, 印」）が，行として読めなくなる
_NOT_IN_WHO = re.compile(r"[,，`\r\n]")
_DATE = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})")


def _is_date(text):
    """文字列が，`YYYY-MM-DD` の形（半角の数字）で，暦に在る日付か"""
    match = _DATE.fullmatch(text)
    if not match:
        return False
    try:
        datetime.date(*map(int, match.groups()))
    except ValueError:
        return False
    return True


def _fields(sections):
    """「対象」の節の欄（名前 → 値）．同じ名前の欄が 2 つ以上在る時は，先の物．`sections` は「対象」の節を持つ物"""
    return {name: values[0] for name, values in _values(sections).items()}


def _values(sections):
    """「対象」の節の欄（名前 → 書かれた値の一覧．同じ値は 1 つに数える．書かれた順）"""
    values = {}
    for item in bullets(sections[SUBJECT])[0]:
        match = _FIELD.match(item)
        if match and match.group(2).strip() not in values.setdefault(match.group(1), []):
            values[match.group(1)].append(match.group(2).strip())
    return values


def _wellformed(sections, made, code):
    """書式の誤り（このファイルの冒頭）に当たれば，`Stop`．当たらなければ，「対象」の節の欄（名前 → 値）を返す

    書式の誤りは，この関数の 1 か所である．見る順は，冒頭の一覧の順
    """
    again = "`python3 sfk record {} --method {}`".format(made.module, code)
    missing = [name for name in SECTIONS if name not in sections]
    if SUBJECT not in sections:
        raise Stop(
            "検証レポートに，節「{0}」が有りません．どの検証の資料についての検証レポートかが分からないので，"
            "何も書かずに止まりました．`python3 sfk verify` が作った雛形の「{0}」の節は，消さずに使います．"
            "`python3 sfk verify {1}` から打ち直してください".format(SUBJECT, made.module),
            data={"problem": SECTION_MISSING.code},
        )
    fields = _fields(sections)
    clashing = ["「{}」（{}）".format(name, "，".join(values)) for name, values in _values(sections).items() if len(values) > 1]
    if clashing:
        raise Stop(
            "検証レポートの「{0}」の節の同じ欄に，食い違う値が在ります：{1}．「{0}」の節が 2 つ在るか，同じ欄が 2 つ"
            "在ります．どの値の検証レポートかを決められないので，何も書かずに止まりました．「{0}」の節と，その欄を，"
            "1 つずつにしてから，{2} を打ち直してください".format(SUBJECT, "".join(clashing), again),
            data={"problem": SUBJECT_CONFLICT.code},
        )
    # 資料が変わった時は，検証レポートを直しても記録できない．節を埋め直させる前に，これを言う
    for name, now in ((MODULE, made.module), (METHOD, code), (FINGERPRINT, made.fingerprint)):
        if fields.get(name, "") != now:
            raise Stop(
                "検証レポートの「{0}」の節の「{1}」が，今の検証の資料と合いません（検証レポートは「{2}」，今は「{3}」）．"
                "何も書かずに止まりました．`python3 sfk verify` の後にモジュールが書き換えられたか，別の組の"
                "検証レポートです．`python3 sfk verify {4}` から打ち直してください".format(
                    SUBJECT, name, fields.get(name, ""), now, made.module
                ),
                data={"problem": SUBJECT_MISMATCH.code},
            )
    if missing:
        raise _missing(missing, again)
    empty = [name for name in SECTIONS if not sections[name].strip()]
    if empty:
        raise Stop(
            "検証レポートの節{}に，何も書かれていません．合否を導けないので，何も書かずに止まりました．"
            "項目を行頭の `- ` の箇条書きで書くか，項目が無ければ「{}」と書いてから，{} を打ち直してください".format(
                _named(empty), NONE, again
            ),
            data={"problem": SECTION_EMPTY.code},
        )
    who, date = fields.get(WHO, ""), fields.get(DATE, "")
    if not who or _NOT_IN_WHO.search(who):
        raise Stop(
            "検証レポートの「{0}」の節の「{1}」を読めません．何も書かずに止まりました．「- {1}：<モデルの名>」の形で，"
            "検証した人工知能のモデルの名を 1 行で書いてから，{2} を打ち直してください．"
            "カンマとバッククォートは使えません".format(SUBJECT, WHO, again),
            data={"problem": VERIFIER_UNREADABLE.code},
        )
    if not _is_date(date):
        raise Stop(
            "検証レポートの「{0}」の節の「{1}」を読めません．何も書かずに止まりました．「- {1}：2026-12-23」の形で，"
            "暦に在る日付を書いてください．`python3 sfk verify` が作った雛形の「{0}」の節は，検証者の他を"
            "書き換えずに使います".format(SUBJECT, DATE),
            data={"problem": DATE_UNREADABLE.code},
        )
    absolute = [item for item in _items(sections[READ]) if _ABSOLUTE.search(item)]
    if absolute:
        raise Stop(
            "検証レポートの「{}」の節に，絶対の経路が在ります：{}．何も書かずに止まりました．"
            "経路を，リポジトリの根からの相対に書き直してから，{} を打ち直してください".format(
                READ, "，".join(absolute), again
            ),
            data={"problem": PATH_ABSOLUTE.code},
        )
    return fields


# 絶対の経路の形：`/`，`~`，`\\`，ドライブの文字，`file:` で始まる語．項目のどこに在っても当たる．
# 語の頭は，項目の頭か，空白・括弧・引用の印・読点の次である（経路の途中の `/` と，URL の `//` には当たらない）
_ABSOLUTE = re.compile(r"(?:^|(?<=[\s`'\"<>()\[\]（）「」『』，、,;；]))(?:[/~\\]|[A-Za-z]:[/\\]|file:)", re.I)


def _missing(missing, again):
    """節 `missing` が欠けている時の `Stop`"""
    return Stop(
        "検証レポートに，節{}が有りません．合否を導けないので，何も書かずに止まりました．"
        "見出し 2（`## 節の名前`）で節を足し，項目を行頭の `- ` の箇条書きで書くか，項目が無ければ「{}」と"
        "書いてから，{} を打ち直してください".format(_named(missing), NONE, again),
        data={"problem": SECTION_MISSING.code},
    )


def _named(names):
    """節の名前の一覧を，文に入れる形にする"""
    return "".join("「{}」".format(name) for name in names)


def _coded(rows):
    """符号と文の組の一覧を，`--help` に出す形にする．1 行が，符号と文"""
    rows = list(rows)
    width = max(len(code) for code, _text in rows)
    return "\n".join("  {}  {}".format(code.ljust(width), text) for code, text in rows)


def _padded(text, width):
    """文字列を，表示の幅 `width` まで空白で埋める（全角の字は幅 2 に数える）"""
    shown = sum(1 if ord(c) < 0x2000 else 2 for c in text)
    return text + " " * max(2, width - shown)
