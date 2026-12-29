"""検証の資料：モジュールの一覧から，1 つのモジュールの検証の資料と，その指紋を作る

検証の資料は，自動検証で，検証する人工知能に見せる範囲の全てを，1 つの `.md` にまとめた物である．
入口は 2 つである．どちらも読むだけで，何も書かない．読むのは，渡されたモジュールの一覧と，
資料に載せる画像のファイルの中身である（画像を読めない時は，`Stop` を投げる）

    from check import checker
    from verify import material

    checked = checker.check(cfg)
    made = material.build(checked, "甲")
    made.module        対象のモジュール名
    made.text          検証の資料の文字列（`.md`）
    made.fingerprint   検証の資料の指紋（16 進 16 桁）
    made.images        資料に載せた画像の経路の一覧（リポジトリの根からの相対．資料に出る順）
    made.pdfs          資料に載せた文献の PDF の経路の一覧（リポジトリの根からの相対．資料に出る順）

    material.fingerprint(checked.modules, "甲", cfg.root)   指紋だけ．`made.fingerprint` と同じ値

`checked` は，検査の結果の全体（`checker.py` の `Checked`）である．そこの，読み取ったモジュールの全て
（`checked.modules`）から，対象のモジュールと，上流のモジュールの主張を引く．`name` は，その中に在る
モジュール名である．資料を作業の置き場に書くのは `verify`（出力の部品を通す）で，
ファイル名は下の `FILE` である．`verify` と `record` は，同じ `build` で資料を作る（`record` は，作り直した
資料の指紋を，検証レポートの指紋と比べる）

`fingerprint` は，置かれた検証レポートの指紋を，今の指紋と比べる部品の為の入口で，検査の結果の全体を
要らない．設定からは，リポジトリの根（`cfg.root`）だけを取る（貼られた画像が，リポジトリの中に在るかを決め，
資料に載せる物だけを読む為である）．渡すモジュールの一覧は，文献の部品（`bibliography.analyse`）が `module.references` を埋めた後の物である事
（埋まる前の物を渡すと，文献の項目を欠いた指紋を黙って返さずに，`TypeError` で落ちる）

検証の資料は，方法（`derivation` など）に依らない．日付も入れない．同じ中身のモジュールと画像からは，
いつ，どの機器で作っても，同じ指紋が出来る

入る物

資料は，区分（見出し 2）に分かれる．区分の見出しの下に，その区分の物の使い方を言う但し書きを 1 行置く．
検証する人工知能は，このファイルだけを見て確かめるので，但し書きは，読めば使い方が分かる文にする．
区分に物が無い時は「なし」と書く．区分は，下の `GROUPS`，`IMAGES_HEADING`，`PDFS_HEADING` で，この順に出る

1. 対象のモジュール：属性・要約・前提・導出・主張・文献の節（下の `TARGET`．この順）．書かれた通りに写す．
   節が無い時は「なし」
2. 対象のモジュールの，書式に無い節：節の名前と中身．書かれた順．同じ名前の節が 2 つ在れば，両方
3. 直接の前提が参照するモジュール：対象の前提の節が名指した各モジュールの，名前と主張の節．名前の順．
   但し書きは「導出の拠り所に使ってよい」
4. その他の上流のモジュール：直接の前提から，前提の参照を辿って届く全てのモジュールのうち，3 に無い物の，
   名前と主張の節．名前の順．但し書きは「語と記号の定義を引く為だけに使ってよい」
5. 文献の項目：対象の文献の節が引く key の，`.bib` の項目．文献の節に書かれた順．項目は，`.bib` に
   書かれた通りの文字列で，文献の部品（`bibliography.py` の `raw`）が切り出す．`.bib` に無い key は「なし」
6. 読んでよい画像：1〜4 の文に，画像の記法（`![説明](経路)`）で貼られた画像のファイルの経路．
   リポジトリの根からの相対に直して並べ，どのモジュールの文に，どう書かれていたかと，ファイルの中身の
   SHA-256 を添える．同じモジュールの文の，同じ経路は，別の節に貼られていても，1 度だけ並べる．
   リポジトリの外を指す経路（`https:` などで始まる物，`/` で始まる物，根の外へ出る物）と，
   ファイルの無い経路は，載せない．囲まれたコードと，文中のコードの中の記法は，読まない
7. 読んでよい文献の PDF：対象の文献の節が引く名前のうち，文献の PDF（設定の `refs` のフォルダの直下の
   `<名前>.pdf`）が在る物の，名前と経路．経路は，リポジトリの根からの相対．文献の節に書かれた順．
   名前から文献の PDF を引くのは，文献の部品（`bibliography.py`）で，ここは，その結果（`Reference.file`）を
   並べるだけである．**指紋には入れない**（下の「この作り方から決まる事」）

同じ上流のモジュールに，直接の参照と，他を経た参照の両方が在る時は，3 にだけ入る．参照先の無い参照と，
自分自身への参照は，飛ばす．参照が循環していても，各々のモジュールは 1 度だけ入り，対象のモジュール自身は
3 にも 4 にも入らない

入らない物

- 対象のモジュールの，著者検証・第三者検証・添付の節と，添付のファイル（名前も中身も）．
  検証する人工知能に，著者の検証の記録と，著者が付けた物を見せない為である
- 対象のモジュールの，見出し 1 と最初の節の間の文
- 上流のモジュールの，主張の他の全て（前提・導出・検証・添付・文献の節，書式に無い節）
- 文献の節が引いていない key の項目と，`.bib` の，項目の外の文
- 画像の中身そのもの（経路と，中身の SHA-256 を載せる．検証する人工知能は，経路からファイルを読む）
- 文献の PDF の中身（経路だけを載せる．道具は，文献の PDF の中身を読まない）．文献の節が引いていない
  文献の PDF は，経路も載せない

資料に書く経路は，6 と 7 の経路だけで，全てリポジトリの根からの相対である．1〜5 は，書かれた文を写した物で，
道具は，そこに経路を足さない

資料に何を入れるかは，下の `_parts`（1〜5）と `_images`（6）と `_pdfs`（7）で決まる．資料の文字列も，指紋も，
`_read` が 1 度だけ読んだ物（`_parts` が返す「部分」の並びと，`_images` が返す，部分ごとの画像）から作る．
画像のファイルを，文字列の為と指紋の為に別々に読まないので，1 度の `build` が返す文字列と指紋は，同じ時点の
同じ中身を表す．指紋に入る物は，全て資料の文字列にも出る（画像の中身は，SHA-256 として）．資料のファイルが
同じなら指紋も同じで，指紋が変われば資料のファイルも変わる．逆は成り立たない：7（読んでよい文献の PDF）は，
資料の文字列には出るが，指紋には入らない

指紋

指紋は，検証の資料の全体を表す短い文字列で，検証レポートの「対象」の節に写される．`record` は，
検証レポートの指紋を，今作り直した資料の指紋と比べて，`verify` の後に資料が変わった事を見つける．
検査は，置かれた検証レポートの指紋を，今の資料の指紋と比べて，検証の後に資料が変わった事を知らせる．
検証の印（`stamps.py`．`@` と 16 進 8 桁）とは別の物で，範囲も作り方も違う．取り違えない様に，
形も変えてある（`@` が無く，16 桁）

**ここの作り方は，道具の版を跨いで変えない．** 作り方（下の 1〜4 のどれか）が変わると，内容が
変わっていないのに，置かれた全ての検証レポートが「検証の後に，検証の資料が変わった」と知らされる

作り方

1. 資料に入れる物を，「部分」の並びにする．部分は（区分の符号，題，中身）の 3 つ組で，順は次の通り
   （画像の部分だけは，最後の項目が言う所に挟む）
   - 対象のモジュールの節：符号は `target`，題は節の名前，中身は節の中身．属性・要約・前提・導出・主張・
     文献の順に，必ず 6 つ
   - 対象のモジュールの，書式に無い節：符号は `extra`，題は節の名前，中身は節の中身．書かれた順
   - 直接の前提が参照するモジュール：符号は `direct`，題はモジュール名，中身は主張の節の中身．
     整えた名前の，文字の番号（Unicode の符号位置）の順
   - その他の上流のモジュール：符号は `upstream`，題はモジュール名，中身は主張の節の中身．同じ順
   - 文献の項目：符号は `bib`，題は key（文献の節に書かれた文字から，囲むバッククォートを外した物），
     中身は項目の生の文字列．文献の節に書かれた順．同じ key が何度書かれていても，1 度だけ
   - 画像：符号は `image`，題は文に書かれた通りの経路（`![説明](経路)` の経路．`%20` の様な符号も，
     書かれた通り），中身はファイルの中身の SHA-256（16 進の小文字 64 桁）．**上の並びの末尾にではなく，
     その画像を貼っている部分の直ぐ後ろ（次の部分の手前）に置く．** 1 つの部分（符号が `target` `extra`
     `direct` `upstream` の物）の中身に貼られた画像を，書かれた順に並べる．同じ部分に，同じ経路
     （書かれた通りの文字が同じ物）が何度書かれていても，1 度だけ（先に書かれた所の順）．別の部分に同じ画像が
     貼られていれば，各々の部分の後ろに置く．並べるのは，資料の「読んでよい画像」に載る物だけである
     （リポジトリの外を指す経路，ファイルの無い経路，コードの中の記法は，並べない）．`bib` の部分には，画像は付かない
2. 部分の各々について，題と中身の文字を整える（検証の印と同じ整え方）．整えた中身が空の時
   （節が無い，節が空，`.bib` に項目が無い）は，中身を「なし」とする．画像のファイルの中身は，整えない：
   ファイルのバイトの並びを，そのまま SHA-256 に掛ける（文字として読まない．改行の符号も，末尾の空白も，
   そのまま）．整えるのは，画像の部分の題（書かれた経路）だけである
   - Unicode の正規化形式 C（NFC）に直す
   - 行に分け（`str.splitlines`．`\\r\\n` も `\\n` も同じ），各々の行の末尾の空白を除く
     （`str.rstrip`．タブと全角の空白を含む）
   - 空の行が続く所は，空の行 1 つにする．先頭と末尾の空の行は除く
   - 行を `\\n` 1 つで繋ぐ（末尾に `\\n` は付けない）
3. 符号，題，中身，符号，題，中身，…の順に，`\\n` 3 つで繋ぐ（整えた物の中に `\\n` 3 つは現れず，
   先頭と末尾に `\\n` も無いので，境目は取り違えられない）
4. それを UTF-8 にして SHA-256 を取り，16 進（小文字）の先頭の 16 桁を指紋とする

    指紋 = sha256("\\n\\n\\n".join(符号, 題, 中身, 符号, 題, 中身, …).encode("utf-8")).hexdigest()[:16]

例：主張の節に `![図](fig.png)` を貼った，上流も文献も無いモジュールでは，部分は次の 7 つで，この順である

    target 属性 …，target 要約 …，target 前提 …，target 導出 …，
    target 主張 「… ![図](fig.png)」，image fig.png 「fig.png の中身の SHA-256」，target 文献 …

「節の中身」は，読み取りの部品が渡す物（`Module.sections` と `Module.unknown`）である：見出し 2 の行の
次から，次の見出し 2 の行の手前まで．「なし」と書かれた節は，「なし」という文字のまま使う．
書式の定める同じ名前の節が 2 つ在る時は，先の物だけが入る（検査の誤りである）．
「項目の生の文字列」は，`@種類{` の `@` から，対応する `}` まで（`{}` が閉じていない項目は，次の `@語{` の
手前まで）で，同じ key の項目が 2 つ在る時は，先の物である．
「貼られた画像」は，読み取りの部品が読む物（`modules.py` の `images`：記法の読み方．`is_outside`：
リポジトリの外を指す経路．`image_file`：経路が指すファイル．経路は，その文を持つモジュールのフォルダからの
相対で読む）で，部分の，整える前の中身から読む．リンクを辿った先がリポジトリの外でも，経路がリポジトリの
中に在れば，並べる．これらの読み方を直すと，読みが変わる（載る画像が増える・減る）モジュールでだけ，指紋が変わる

画像の部分を，貼っている部分の直ぐ後ろに置くのは，どの文の画像かを，リポジトリの中の置き場に依らずに
決める為である．題に，根からの相対の経路やモジュール名を使うと，フォルダを動かしただけ，対象のモジュールの
名前を変えただけで，指紋が変わる．書かれた経路だけを，末尾にまとめて並べると，対象と上流が同じ経路
（`fig.png`）を貼っている時に，どちらのフォルダのファイルかを取り違える

この作り方から決まる事

- 変わる：対象のモジュールの，属性・要約・前提・導出・主張・文献の節と，書式に無い節（名前と中身）
- 変わる：直接の前提が参照するモジュールの主張の節，その他の上流のモジュールの主張の節，それらの名前，
  上流のモジュールが増える事・減る事，直接の前提とその他の上流の間を移る事
- 変わる：文献の節が引く key の，`.bib` の項目（項目の種類，欄の順，行頭の空白を含む，書かれた通りの文字）
- 変わる：資料に載る画像（対象の節，書式に無い節，上流の主張に貼られた物）の，ファイルの中身．同じ経路のまま
  差し替えると変わる（1 バイトの違いでも．添付の節にも載せている画像でも）．貼られた経路にファイルが足される事，
  貼られた画像のファイルが消える事でも変わる
- 変わらない：対象のモジュールの，著者検証・第三者検証・添付の節，本文に貼っていない添付のファイル，見出し 1，
  見出し 1 と最初の節の間の文，モジュール自身の名前，フォルダの置き場
- 変わらない：上流のモジュールの，主張の他の節．上流でないモジュール
- 変わらない：引いていない key の項目，`.bib` の中の項目の位置，項目の外の文
- 変わらない：行末の空白，空の行の数（1 行と 2 行以上），節の前後の空の行，改行の符号，
  同じ文字の別の表し方（濁点の付いた仮名を 1 文字で書くか 2 文字で書くか）
- 変わらない：資料に載らない画像（上流の，主張の他の節に貼られた物．コードの中の記法の物．リポジトリの外の物）
  の中身．画像のファイルの，更新の時刻．画像の，リポジトリの根からの経路（モジュールのフォルダごと動かした時）
- 変わらない：資料の見出し・但し書き・冒頭の文の文言（下の `Group` の `heading` と `note`，`IMAGES_NOTE`，
  `_LEAD`）．指紋に入るのは符号（`code`）で，文言は，読む人工知能に伝わる様に，後から直してよい
- 変わらない：文献の PDF（置く，消す，差し替える，設定の `refs` を変える）．文献の PDF は，リポジトリと共に
  配られない事が在る（他者の著作である）．指紋に入れると，文献の PDF を持たない人の手元で，置かれた
  検証レポートが「検証の後に，検証の資料が変わった」と知らされ，文献の PDF を置いただけで，その文献を引く
  全てのモジュールの検証レポートが古くなる
- 変わらない：方法の符号，日付，設定

正規化形式 C は，Unicode の版が上がっても，既に在る文字については結果が変わらない．
`python3` の版が古いと，新しい Unicode の文字が正規化されずに残る事が在るが，その文字を
使わない限り，指紋は `python3` の版に依らない
"""
import hashlib
import re
import unicodedata
from collections import namedtuple

from core import modules
from core.common import Stop

# 作業の置き場に置く時のファイル名
FILE = "material.md"

# 対象のモジュールから入れる節．この順に入れる
TARGET = ("属性", "要約", "前提", "導出", "主張", "文献")
# 上流のモジュールから入れる節
CLAIM = "主張"
# 節が無い時に，中身として入れる語．物が無い区分にも，こう書く
NONE = "なし"

# 区分．`code` は指紋に入る符号で，版を跨いで変えない．`heading` は資料の見出し 2，`note` はその下の但し書きで，
# どちらも指紋に入らない（読む人工知能に伝わる様に，直してよい）
Group = namedtuple("Group", "code heading note")

TARGET_GROUP = Group(
    "target",
    "対象のモジュール",
    "確かめる対象である．属性・要約・前提・導出・主張・文献の節を，書かれた通りに写してある．無い節は「なし」",
)
EXTRA_GROUP = Group(
    "extra",
    "対象のモジュールの，書式に無い節",
    "対象のモジュールに，著者が，書式の定める節の他に足した節である．語と記号の定義を引く為に読む．前提には数えず，導出の拠り所には使えない",
)
DIRECT_GROUP = Group(
    "direct",
    "直接の前提が参照するモジュール",
    "対象のモジュールが，前提の節で名指したモジュールの，主張の節である．導出の拠り所に使ってよい",
)
UPSTREAM_GROUP = Group(
    "upstream",
    "その他の上流のモジュール",
    "直接の前提から，前提の参照を更に辿って届くモジュールの，主張の節である．"
    "語と記号の定義を引く為だけに使ってよい．導出の拠り所には使えない",
)
ENTRY_GROUP = Group(
    "bib",
    "文献の項目",
    "対象のモジュールの文献の節が引く key の，`.bib` の項目である．書かれた通りに写してある",
)
# 資料に出る順
GROUPS = (TARGET_GROUP, EXTRA_GROUP, DIRECT_GROUP, UPSTREAM_GROUP, ENTRY_GROUP)

# 画像の区分．資料には，下の `IMAGES_HEADING` の一覧として，末尾に出る（`GROUPS` には入れない）．
# 指紋には，画像を貼っている部分の直ぐ後ろに，符号 `image` の部分として入る（冒頭の「作り方」の 1）
IMAGE_GROUP = Group("image", None, None)

# 画像の一覧の見出しと但し書き．文言は，指紋に入らない
IMAGES_HEADING = "読んでよい画像"
IMAGES_NOTE = (
    "上に写した文に，画像の記法（`![説明](経路)`）で貼られている画像のファイルである．読んでよい．"
    "経路は，リポジトリの根からの相対である．文の中の経路は，その文を持つモジュールのフォルダからの相対で"
    "書かれているので，下の経路に読み替える．行の末尾の SHA-256 は，道具が，そのファイルの中身から取った物である"
    "（画像が差し替えられた事を，道具が見つける為に書いてある．確かめなくてよい）"
)

# 文献の PDF の一覧の見出しと但し書き．資料の末尾に出る．指紋には，文言も，並べた物も入らない
PDFS_HEADING = "読んでよい文献の PDF"
PDFS_NOTE = (
    "対象のモジュールの文献の節が引く文献のうち，本文の PDF が手元に在る物である．読んでよい．"
    "行は，文献の節に書かれた名前と，その文献の PDF の経路である．経路は，リポジトリの根からの相対である．"
    "ここに無い文献は，本文の PDF が手元に無い"
)

Material = namedtuple("Material", "module text fingerprint images pdfs")

# 部分の並びを繋ぐ文字列（指紋を作る時）
_BETWEEN = "\n\n\n"

# 部分．`owner` は，その文を持つモジュール（`.bib` の項目では `None`）で，画像の経路を引く為に持つ．指紋に入らない
_Part = namedtuple("_Part", "group title body owner")
# 画像．`owner` は貼っているモジュールの名前，`written` は文に書かれた通りの経路，`path` は根からの相対の経路，
# `digest` はファイルの中身の SHA-256（16 進 64 桁）
_Image = namedtuple("_Image", "owner written path digest")


def build(checked, name):
    """モジュール `name` の検証の資料と指紋を作る．このファイルの冒頭を見よ"""
    written, images = _read(checked.modules, name, checked.cfg.root)
    # 資料の一覧には，同じモジュールの文の，同じ経路を，1 度だけ並べる（別の節に貼られていても）
    listed = []
    for image in (image for inside in images for image in inside):
        if image not in listed:
            listed.append(image)
    paths = []
    for image in listed:
        if image.path not in paths:
            paths.append(image.path)
    pdfs = _pdfs(checked.modules, name)
    text = _text(name, _tidied(written), listed, pdfs)
    return Material(name, text, _fingerprint(_whole(written, images)), paths, [path for _cite, path in pdfs])


def fingerprint(all_modules, name, root):
    """モジュール `name` の検証の資料の指紋だけを作る．`build` が返す指紋と同じ値．このファイルの冒頭を見よ"""
    return _fingerprint(_whole(*_read(all_modules, name, root)))


# ここから下は，このファイルの中だけで使う


def _read(all_modules, name, root):
    """モジュール `name` の検証の資料に入れる物の全て：（文の部分の並び，部分ごとの画像の一覧）

    資料の文字列も，指紋も，ここで 1 度だけ読んだ物から作る（画像のファイルを，別々に 2 度読まない）
    """
    by_name = {module.name: module for module in all_modules}
    written = _parts(by_name[name], by_name)
    return written, _images(written, root)


def _whole(parts, images):
    """指紋に入れる部分の並び．文の部分の各々の直ぐ後ろに，その部分に貼られた画像の部分を挟み，文字を整える"""
    whole = []
    for part, inside in zip(parts, images):
        whole.append(part)
        whole += [_Part(IMAGE_GROUP, image.written, image.digest, None) for image in inside]
    return _tidied(whole)


def _parts(module, by_name):
    """検証の資料に入れる文の全てを，部分の並びにする（冒頭の「作り方」の 1．画像の他）．文字は，未だ整えていない"""
    parts = [_Part(TARGET_GROUP, section, module.sections.get(section, ""), module) for section in TARGET]
    parts += [_Part(EXTRA_GROUP, section, body, module) for section, body in module.unknown]
    direct, others = _upstream(module, by_name)
    for group, names in ((DIRECT_GROUP, direct), (UPSTREAM_GROUP, others)):
        for ref in sorted(names, key=lambda ref: (_tidy(ref), ref)):
            parts.append(_Part(group, ref, by_name[ref].sections.get(CLAIM, ""), by_name[ref]))
    # `module.references` が `None`（文献の部品が未だ埋めていない）の時は，ここで落ちる．文献の項目を欠いた
    # 指紋を，黙って返さない為である
    for reference in module.references:
        parts.append(_Part(ENTRY_GROUP, reference.cite, reference.entry or "", None))
    return parts


def _tidied(parts):
    """部分の並びの，題と中身の文字を整える（冒頭の「作り方」の 2）．整えた中身が空の時は「なし」"""
    return [part._replace(title=_tidy(part.title), body=_tidy(part.body) or NONE) for part in parts]


def _refs(module, by_name):
    """モジュールの前提が参照する，在るモジュールの名前の集合．自分自身への参照は除く"""
    return {p.ref for p in module.premises if p.ref is not None and p.ref in by_name and p.ref != module.name}


def _upstream(module, by_name):
    """上流を，（直接の前提が参照するモジュールの名前の集合，その他の上流のモジュールの名前の集合）に分ける

    その他の上流は，直接の前提から，前提の参照を辿って届く全てのモジュールのうち，直接の前提にも，
    対象のモジュール自身にも当たらない物．参照が循環していても，各々のモジュールを 1 度だけ辿る
    """
    direct = _refs(module, by_name)
    reached, waiting = set(direct) | {module.name}, sorted(direct)
    while waiting:
        for ref in _refs(by_name[waiting.pop()], by_name) - reached:
            reached.add(ref)
            waiting.append(ref)
    return direct, reached - direct - {module.name}


def _images(parts, root):
    """部分の各々について，その文に，画像の記法で貼られた画像のうち，リポジトリの中に在るファイルの一覧

    `parts` と同じ長さの一覧を返す．1 つが，その部分の画像（`_Image`）の一覧で，書かれた順．
    同じ部分に，同じ経路が何度書かれていても，1 度だけ並べる．リポジトリの外を指す経路
    （`https:` などで始まる物，`/` で始まる物，根の外へ出る物）と，ファイルの無い経路は，載せない．
    ファイルの中身は，ここで読む（同じファイルは 1 度だけ）．読めなければ `Stop`
    """
    found, digests = [], {}
    for part in parts:
        inside = []
        for written in modules.images(part.body) if part.owner is not None else []:
            file = None if modules.is_outside(written) else modules.image_file(part.owner.folder, written)
            if file is None or any(image.written == written for image in inside):
                continue
            path = modules.relative(file, root)
            # 根からの相対の経路が `../` で始まる物は，リポジトリの外に在る
            if path.startswith("../"):
                continue
            if path not in digests:
                digests[path] = _digest(file, path)
            inside.append(_Image(part.owner.name, written, path, digests[path]))
        found.append(inside)
    return found


def _pdfs(all_modules, name):
    """モジュール `name` の文献の節が引く名前のうち，文献の PDF が在る物：（名前，根からの相対の経路）の並び

    文献の節に書かれた順．名前から文献の PDF を引くのは，文献の部品である（`bibliography.py`．検査が
    `module.references` を埋める）．ここでは探し直さず，ファイルも開かない．指紋には入れない
    """
    (module,) = [module for module in all_modules if module.name == name]
    return [(reference.cite, reference.file) for reference in module.references if reference.file is not None]


def _digest(file, path):
    """画像のファイルの中身の SHA-256（16 進の小文字 64 桁）．中身は，整えずに，バイトのまま使う"""
    digest = hashlib.sha256()
    try:
        with open(str(file), "rb") as opened:
            for block in iter(lambda: opened.read(1 << 20), b""):
                digest.update(block)
    except OSError as error:
        raise Stop(
            "検証の資料に載せる画像を読めません：{}（{}）．画像の中身は，検証の資料の指紋に入ります．"
            "ファイルを読める様に直してから，打ち直してください".format(path, error.strerror or type(error).__name__)
        )
    return digest.hexdigest()


def _tidy(text):
    """文字を整える（冒頭の「作り方」の 2 の箇条書き）

    検証の印（`stamps.py`）と同じ整え方だが，そちらを呼ばずに，ここに持つ．印の作り方は版を跨いで
    変えない約束で，指紋の作り方と，別々に保つ為である
    """
    lines = []
    for line in unicodedata.normalize("NFC", text).splitlines():
        line = line.rstrip()
        if line or (lines and lines[-1]):
            lines.append(line)
    if lines and not lines[-1]:
        lines.pop()
    return "\n".join(lines)


def _fingerprint(parts):
    """整えた部分の並びから，指紋を作る（冒頭の「作り方」の 3 と 4）"""
    joined = _BETWEEN.join(field for part in parts for field in (part.group.code, part.title, part.body))
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]


def _text(name, parts, images, pdfs):
    """整えた部分の並びと，画像の一覧と，文献の PDF の一覧から，検証の資料の文字列を作る．区分が見出し 2，題が見出し 3 になる"""
    lines = ["# 検証の資料：{}".format(name), "", _LEAD.format(name), ""]
    for group in GROUPS:
        lines += ["## {}".format(group.heading), "", group.note, ""]
        inside = [part for part in parts if part.group is group]
        if not inside:
            lines += [NONE, ""]
        for part in inside:
            fenced = group is ENTRY_GROUP and part.body != NONE
            lines += ["### {}".format(part.title), "", _fenced(part.body) if fenced else part.body, ""]
    lines += ["## {}".format(IMAGES_HEADING), "", IMAGES_NOTE, ""]
    for image in images:
        lines.append(_IMAGE_LINE.format(image.path, image.owner, image.written, image.digest))
    lines += [""] if images else [NONE, ""]
    lines += ["## {}".format(PDFS_HEADING), "", PDFS_NOTE, ""]
    for cite, path in pdfs:
        lines.append(_PDF_LINE.format(cite, path))
    lines += [""] if pdfs else [NONE, ""]
    return "\n".join(lines)


def _fenced(body):
    """`.bib` の項目を，囲まれたコードにする．囲む記号は，中身に在るどの ` の並びよりも長くする"""
    longest = max([len(run) for run in re.findall("`+", body)] + [2])
    fence = "`" * (longest + 1)
    return "{}bibtex\n{}\n{}".format(fence, body, fence)


# 画像の一覧の 1 行．文言は，指紋に入らない
_IMAGE_LINE = "- `{}`（`{}` の文の中では `{}`．中身の SHA-256 は `{}`）"

# 文献の PDF の一覧の 1 行（名前，経路）．文言は，指紋に入らない
_PDF_LINE = "- `{}`：`{}`"

# 資料の冒頭の文．指紋に入らない
_LEAD = (
    "モジュール `{}` の自動検証で，確かめる側に見せる範囲を，この 1 つのファイルにまとめてある．"
    "区分（見出し 2）ごとに，見出しの下の 1 行が，その区分の物の使い方を言う．物が無い区分には「なし」と書いてある"
)
