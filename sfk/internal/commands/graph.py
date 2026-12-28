"""`graph`：検査して，検査結果と依存図と添付の頁を作る

検査は `check` と同じ物（`checker.py`）で，依存図の頁を作るのは `depgraph.py`，添付の `.md`
（と，検証の行が引く `.md`）の頁を作るのは `attached.py`，出力先に書くのは `output.py` である．
ここでは，それらを順に呼ぶだけである
"""
from check import checker
from core import output, report
from core.common import Result
from core.config import load
from graph import attached, depgraph

SUMMARY = "検査して，検査結果と依存図と添付の頁を作る"

DETAIL = """
check と同じ検査を行い，検査結果と共に，依存図の頁と，添付の頁を作る．依存図の頁をブラウザで開くと，
モジュールの依存と，著者検証・第三者検証それぞれの確度が見える．モジュールを選ぶと，要約・前提・導出・
主張・検証・添付・文献が，数式と表の組まれた形で読める．属性・段・対象外の名前と色，数式のマクロ，
題は，設定（sfk.toml）から入る（今の設定は python3 sfk config）．引数は無い

標準出力に出す物（--json を付けない時）は，check と同じ件数の行，誤りと警告の文，検査結果の文書の
経路と，最後の行の，依存図の頁の経路である

添付の節に載っている .md は，ブラウザがそのままでは文字のまま出すので，1 枚ずつ頁にする（添付の頁）．
依存図の添付のリンクは，.md の代わりに，その頁を開く．頁の題は，.md の最初の見出し 1（無ければ
ファイル名）で，先頭に正本の .md へのリンクが在る．表示（ライト／ダーク）は，依存図の頁で選んだ物に
従う．正本は .md のままで，頁は打つたびに作り直す．.md の他の添付は，元のファイルを開く

検証の行の方法の中に，バッククォートで囲んで書いた経路（モジュールのフォルダからの相対）は，依存図の
詳細の検証の行で，そのファイルへのリンクになる．自動検証が書いた行の検証レポート（verification/ の下）が，
これである．.md は，添付の .md と同じく頁にして，リンクをその頁へ向ける．検証レポートの後に検証の資料
（導出など）が変わっている時は，リンクに「検証の後に，検証の資料が変わった」と添える（確度は変わらない）

書く物は，出力先（既定は sfk/out/．設定の out）の次の物だけである
  graph.html         依存図の頁．ブラウザで開く．手で編集しない
  check.md           検査結果の文書．手で編集しない
  attached/          添付の頁（検証の行が引く .md の頁を含む）．モジュールの根の <フォルダ>/<名前>.md の頁は，
                     attached/<フォルダ>/<名前>.md.html．手で編集しない
  vendor/ page/      頁が読む同梱の物の写し（KaTeX，markdown-it，本文を描く sfk_markdown.js，
                     配置の記憶を当てはめる sfk_layout.js）
  sfk-written.json   道具が出力先に書いた物の一覧
頁は，出力先の中の物だけで開ける（ネットワークは要らない）．添付と本文の画像（添付の .md の中の
画像を含む）は，出力先に写さず，モジュールのフォルダの元のファイルを，相対の経路で引く．出力先を
別の所へ移す時は，モジュールの根との位置の関係を保つ

添付の頁になるのは，添付の節に載っているか，検証の行が引いていて，実在し，モジュールの根の下に在る .md だけである．
モジュールの根の外を指す .md，UTF-8 として読めない .md，頁の経路が他の頁とファイルとフォルダで
重なる .md は，頁にせず，検査の情報（attached-page-…）で知らせる．依存図のリンクは元のファイルを開く．
頁にする .md の中の画像（![説明](ファイル名)）のファイルが無い時は，警告（attached-image-missing）になる

出力先では，前に道具が書いた物（sfk-written.json に載った物）だけを消して作り直す．他のファイルには
触れない．書く先に，道具が書いた覚えの無いファイルが在る時は，上書きせずに止まる．
自動検証の作業の置き場（出力先の verify/ の下．python3 sfk verify が作る）は，消さずに残す．
モジュールの根の下と sfk.toml には，何も書かない．出力先の一覧（sfk-written.json）か，書く先が，
出力ではない物（モジュールの根の下，sfk.toml，設定の bib のファイル，道具の物）を指す時は，
何も消さず，何も書かずに，終了コード 2 で止まる．外部の命令（pandoc など）は呼ばない

終了コード
  0  誤り無し（警告と情報は在ってよい）
  1  モジュールに誤りが在る（検査結果と依存図は作られている）
  2  道具が動かなかった（設定の誤り，モジュールの根が無い，出力先に書けない）

--json は，check --json と同じ欄（counts results modules edges skipped unlisted out written）を
出す．欄の説明と，符号の一覧は python3 sfk check --help に在る．
written は，出力先に書いたファイルの全ての一覧（出力先からの相対）で，依存図の頁は graph.html，
添付の頁は attached/ の下の物である．書く先に，前回書いた物の一覧に無いファイルが在って止まった時
（終了コード 2）は，check と同じく，existing の欄に，そのファイルの一覧（出力先からの相対）を出す
"""


def add_arguments(parser):
    """このサブコマンドに固有の引数を足す"""


def run(args):
    cfg = load()
    checked = checker.check(cfg)
    # 添付の .md と，検証の行が引く .md の頁．依存図のリンクは，元の .md の代わりに，この頁へ向ける
    pages = attached.pages(checked)
    # 出力先に置く物の全て（出力先からの相対の経路 → 中身）
    files = {report.FILE: report.document(checked)}
    files.update(depgraph.files(checked, pages.links))
    files.update(pages.files)
    written = output.write(cfg, files)
    data = report.as_json(checked)
    data["out"] = str(cfg.out)
    data["written"] = written
    text = "{}\n検査結果：{}\n依存図：{}".format(
        report.summary(checked), cfg.out / report.FILE, cfg.out / depgraph.FILE
    )
    return Result(text=text, data=data, code=checked.code)
