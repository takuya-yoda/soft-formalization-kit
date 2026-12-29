"""`check`：検査して，検査結果を出す

検査そのものは `checker.py`（とそれが呼ぶ部品），結果の形は `report.py`，出力先に書く事は
`output.py` が行う．ここでは，それらを順に呼ぶだけである
"""
from check import checker
from core import codes, output, report
from core.common import Result
from core.config import load

SUMMARY = "検査して，検査結果を出す"

DETAIL = """
モジュールの根（既定は modules/．設定の modules）を読み，各モジュールが書式に従っているかと，
依存が壊れていないかを検査して，結果を誤り・警告・情報に分けて出す．引数は無い

モジュールの書き方は sfk/FORMAT.md に在る．新しいモジュールは，雛形 sfk/TEMPLATE.md を
<モジュールの根>/<モジュール名>/<モジュール名>.md に写して作る

標準出力に出す物（--json を付けない時）
  1 行目    件数：モジュール，線，誤り，警告，情報
  続く行    誤りと警告の文．1 行に 1 件で，モジュール名，文（直し方まで言う），符号
  最後の行  検査結果の文書の経路
情報の文と，モジュールの一覧（属性，確度，前提，文献），読まなかったフォルダ，添付の節に
書かれていないファイルは，検査結果の文書と --json に出る

書く物は，出力先（既定は sfk/out/．設定の out）の 2 つだけである
  check.md           検査結果の文書．手で編集しない
  sfk-written.json   道具が出力先に書いた物の一覧
出力先では，この 2 つだけを書き直す．前に graph が作った依存図の頁と，自動検証の作業の置き場と，
他のファイルには触れない（依存図の頁は，graph を打つまで，前の内容のままである）．
モジュールの根の下と sfk.toml には，何も書かない．出力先の一覧（sfk-written.json）が，出力ではない物
（モジュールの根の下，sfk.toml，設定の bib のファイル，道具の物）を指す時は，何も消さず，何も書かずに，
終了コード 2 で止まる

終了コード
  0  誤り無し（警告と情報は在ってよい）
  1  モジュールに誤りが在る（検査結果は書かれている）
  2  道具が動かなかった（設定の誤り，モジュールの根が無い，出力先に書けない）

--json は，次の欄を出す
  counts    件数（modules edges errors warnings infos）
  results   結果の一覧．1 件が severity（error warning info），code（符号），module，file，text（文）
  modules   モジュールの一覧．1 つが name folder file attribute summary confidence verification premises references
            confidence は確度．author（著者検証）と third（第三者検証）の各々が，段の名前か，対象外の名前
            verification は検証の行を読んだ結果．author と third の各々が，行の一覧．
            1 行が who（検証者），method（方法），level（方法から当てた段の名前．対象外の行は対象外の名前），
            not_applicable（対象外の行か），counted（確度に数えたか），
            date（行に添えられた日付．無ければ null），stamp（行に添えられた検証の印．無ければ null），
            stale（行の印が今の内容と食い違うか．食い違う行は，検証の後に内容が変わった行で，
            確度に数えない．今の印は python3 sfk stamp が表示する），
            files（行が引くファイルの一覧．方法の中に，バッククォートで囲んで書いた経路を，モジュールの
            フォルダからの相対のファイルとして読む．経路の無い行では空．1 つが name（書かれた通りの経路），
            missing（ファイルが無い時に true），outdated（ファイルが検証レポートで，その指紋が今の
            検証の資料の指紋と食い違う時に true．検証の後に，導出などの検証の資料が変わっている）．
            確度には関わらない）
            references は引いた文献の一覧．1 件が cite（文献の行の名前．.bib の key），html（書誌の 1 行．
            .bib に無く，文献の PDF だけが在る時は，そのファイル名），links（リンクの一覧．1 つが name と href），
            missing（.bib にも，文献の PDF にも無い時に true），file（文献の PDF の経路．リポジトリの根からの
            相対．無ければ null．文献の PDF は，設定の refs のフォルダの直下の <名前>.pdf）
  edges     線の一覧．1 本が [前提のモジュール名, それを使うモジュール名]
  skipped   読まなかったフォルダの一覧
  unlisted  添付の節に書かれていないファイルの一覧
  out       出力先．written は，今回そこに書いたファイルの一覧（出力先からの相対）
  existing  書く先に，前回書いた物の一覧に無いファイルが在って止まった時（終了コード 2）にだけ在る．
            そのファイルの一覧（出力先からの相対）．上書きしていない

結果の種類は，符号（code）で見分ける．符号は，道具の版が変わっても変わらない．
符号の一覧（符号，区分，文の始め）
""" + codes.listing()


def add_arguments(parser):
    """このサブコマンドに固有の引数を足す"""


def run(args):
    cfg = load()
    checked = checker.check(cfg)
    # 自分の文書だけを差し替える．前に `graph` が書いた依存図の頁などは，そのまま残る
    written = output.replace(cfg, {report.FILE: report.document(checked)})
    data = report.as_json(checked)
    data["out"] = str(cfg.out)
    data["written"] = written
    text = "{}\n検査結果：{}".format(report.summary(checked), cfg.out / report.FILE)
    return Result(text=text, data=data, code=checked.code)
