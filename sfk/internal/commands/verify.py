"""`verify`：自動検証を用意する．組ごとに，検証の資料と検証レポートの雛形を，作業の置き場に作る

検証の資料を作るのは `material.py`，検証レポートの雛形を作るのは `vreport.py`，作業の置き場の経路を決め，
出力先に書くのは `output.py`，組（モジュールと方法の符号）を決め，当てはまらない組を外すのは `pairing.py` である．
ここでは，それらを順に呼ぶだけである．モジュールの根の下には，何も書かない
"""
import datetime

from check import checker, confidence
from core import modules, output
from core.common import EXIT_ERRORS, EXIT_OK, TOOL, Result
from core.config import load
from verify import material, pairing, vreport

SUMMARY = "自動検証を用意する（検証の資料と検証レポートの雛形を作る）"

DETAIL = """
自動検証は，人工知能が，検証の資料だけを見て，モジュールの主張が前提から出るかを確かめる事である．
このサブコマンドは，その用意をする．モジュールと方法の組ごとに，出力先（既定は sfk/out/．設定の out）の
下の作業の置き場に，次の 2 つを作る．モジュールの根の下と sfk.toml には，何も書かない

  検証の資料          検証する人工知能に見せる範囲の全て．次の物を，区分して入れる
                        対象のモジュールの，属性・要約・前提・導出・主張・文献の節と，書式に無い節
                        直接の前提が参照する各モジュールの，名前と主張の節（導出の拠り所に使ってよい）
                        その他の上流（前提の参照を更に辿って届く各モジュール）の，名前と主張の節
                        （語と記号の定義を引く為だけに使ってよい）
                        文献の節が引く key の，.bib の項目
                        本文に画像の記法で貼られた画像の経路と，ファイルの中身の SHA-256（読んでよい）
                        文献の節が引く文献の PDF（設定の refs のフォルダの直下の <名前>.pdf）の，名前と経路
                        （読んでよい．道具は，中身を読まない）
                      著者検証・第三者検証・添付の節と，添付のファイルは入らない．上流のモジュールの，
                      主張の他の節も入らない
  検証レポートの雛形  検証する人工知能が，全ての節を埋めて，検証レポートにする．「対象」の節には，モジュール，
                      方法の符号，日付（打った日），検証の資料の指紋が書いてある．検証者だけが空いている

    python3 sfk verify 甲
    python3 sfk verify 甲 乙 --method derivation numerical

作業の置き場は，出力先の verify/<モジュール>/<方法の符号>/ で，組ごとに 1 つ在る．同じ組に打ち直すと，
その組の作業の置き場は，新しい検証の資料と雛形に作り直される（前の検証レポートは残らない）．
他の組の作業の置き場には触れない．check と graph は，作業の置き場を消さない．消すのは，合格して記録した時の
record（その組の物だけ）と，uninstall である．道具が作業の置き場に書いた物は，出力先の一覧
（sfk-written.json）に載る．出力先の，一覧に無いファイルには触れない

検証する人工知能は，手順の文書 sfk/{procedure} を読み，その通りに確かめて，雛形の経路に検証レポートを書く．
手順の文書は，道具の物で，検証する人工知能が読んでよい物，確かめる観点，方法ごとの進め方，検証レポートの
節の書き方を言う．確かめ方を自分の分野に合わせる時は，この文書を直す．書き終えたら，
python3 sfk record 甲 --method derivation が，検証レポートを確かめ，合格なら記録する．
合格の条件は，手順の文書には無く，sfk/internal/verify/vreport.py の冒頭に在る

モジュールは，幾つでも並べられる．--method は，モジュールの名前の後ろに書く．符号も，幾つでも並べられる．
モジュールと符号の全ての組について，作業の置き場を 1 つずつ作る

方法の符号（符号，検証の行に書く方法の語，する事）
{methods}
行に書く語は，設定の [verify] で変えられる（上は既定．python3 sfk config --help）．語が，設定の方法
（[[method]]）のどれにも当たらない符号は，用意せずに，何も書かずに終了コード 2 で止まる
（--json の item の欄が verify.<符号> になる）．用意する組に，その符号が 1 つでも在れば，他の組も用意しない．
外した組の符号の語は，確かめない

--method を書かない時は，モジュールごとに，導出の節が「なし」でなければ derivation，「なし」なら literature に
なる．属性の名前では決めない

当てはまらない組は，理由を言って外し，作業の置き場を作らない．他の組は用意する．外す理由（符号，当たる組）
{reasons}
1 つの組が複数に当たる時は，上の順で，最初の 1 つを言う．規則は sfk/internal/verify/pairing.py に在る

作業の置き場か，その上のフォルダ（出力先より下）が，リンクの時は，何も書かず，何も消さずに，終了コード 2 で
止まる（道具は，リンクの先に書かない．出力先そのものがリンクである事は，構わない）．
作業の置き場の中のフォルダが，後からリンクに替わった時は，そのリンクを通る物を，消さずに，
出力先の一覧から外す

検証の資料の指紋は，資料の全体を表す短い文字列（16 進 16 桁）である．同じ中身のモジュールと画像からは，
いつ打っても同じ指紋が出る．資料に入る物（上の節，上流の主張，引いた .bib の項目，貼られた画像のファイルの
中身）を変えると変わり，検証の節，添付の節，本文に貼っていない添付のファイル，行末の空白と続く空行の数を
変えても変わらない．貼られた画像は，同じ経路のまま差し替えても，指紋が変わる（添付の節にも載せている画像でも）．
文献の PDF は，指紋に入らない．置いても，消しても，差し替えても，設定の refs を変えても，指紋は変わらない．
検証の印（python3 sfk stamp）とは別の物である．作り方は sfk/internal/verify/material.py の冒頭に在る

終了コード
  0  全ての組を用意した
  1  外した組が在る（他の組は用意した）
  2  道具が動かなかった（名指したモジュールが無い，知らない符号，設定の誤り，モジュールの根が無い，
     出力先に書けない，出力先の一覧が壊れている，書く先に一覧に無いファイルが在る，
     作業の置き場か，その上のフォルダ（出力先より下）がリンクである）．何も作っていない

--json は，次の欄を出す．経路は，全てリポジトリの根からの相対である
  pairs     組の一覧．モジュールの順，その中で符号の順．1 つが module（モジュール名），method（方法の符号），
            prepared（用意したか．外した組は false），excluded（外した理由の符号），why（外した理由の文），
            fingerprint（検証の資料の指紋），material（検証の資料の経路），
            report（検証レポートを書く経路．雛形が置いてある），workspace（作業の置き場の経路），
            procedure（検証する人工知能が読む手順の文書の経路）．
            用意した組の excluded と why，外した組の fingerprint と 4 つの経路は null
  unknown   名指したモジュールが無くて止まった時にだけ在る．無かった名前の一覧
  existing  書く先に，出力先の一覧に無いファイルが在って止まった時にだけ在る．そのファイルの一覧
            （これだけは，出力先からの相対）．上書きしていない
""".format(methods=vreport.listing(), reasons=pairing.listing(), procedure=vreport.PROCEDURE)


def add_arguments(parser):
    """このサブコマンドに固有の引数を足す"""
    parser.add_argument(
        "modules",
        nargs="+",
        metavar="<モジュール>",
        help="自動検証を用意するモジュールの名前．幾つでも並べられる",
    )
    parser.add_argument(
        "--method",
        nargs="+",
        action="append",
        choices=[known.code for known in vreport.METHODS],
        metavar="<符号>",
        help="方法の符号．幾つでも並べられる．書かなければ，モジュールごとに，既定の 1 つ",
    )


def run(args):
    cfg = load()
    checked = checker.check(cfg)
    modules.by_name(checked.modules, args.modules)
    # 検証レポートの日付は，用意した日
    today = datetime.date.today().isoformat()
    files, pairs = {}, []
    # `--method` は，何度書いてもよく，1 度に幾つ並べてもよい
    methods = [code for group in args.method or [] for code in group]
    for decided in pairing.decide(checked, args.modules, methods):
        name, code = decided.module, decided.method
        if decided.excluded is not None:
            # 当てはまらない組は，理由を言って外す．作業の置き場を作らない
            pairs.append(
                {
                    "module": name,
                    "method": code,
                    "prepared": False,
                    "excluded": decided.excluded.code,
                    "why": decided.why,
                    "fingerprint": None,
                    "material": None,
                    "report": None,
                    "workspace": None,
                    "procedure": None,
                }
            )
            continue
        # 行に書く方法の語が，設定の方法に当たらない符号は，用意せずに止まる（書く物は，最後にまとめて書くので，
        # 他の組も作られない）．外した組の符号の語は，行に書かないので，確かめない
        confidence.method_word(cfg, code)
        made = material.build(checked, name)
        folder = output.workspace(name, code)
        files[folder + "/" + material.FILE] = made.text
        files[folder + "/" + vreport.FILE] = vreport.template(made, code, today)
        pairs.append(
            {
                "module": name,
                "method": code,
                "prepared": True,
                "excluded": None,
                "why": None,
                "fingerprint": made.fingerprint,
                "material": _shown(cfg, folder + "/" + material.FILE),
                "report": _shown(cfg, folder + "/" + vreport.FILE),
                "workspace": _shown(cfg, folder),
                "procedure": modules.relative(TOOL / vreport.PROCEDURE, cfg.root),
            }
        )
    # 用意する組の作業の置き場だけを作り直す．前に道具が書いた他の物（検査結果，依存図の頁，
    # 他の組の作業の置き場）は，そのまま残る．用意する組が 1 つも無い時は，出力先に触れない
    if files:
        output.prepare(cfg, files)
    code = EXIT_OK if all(pair["prepared"] for pair in pairs) else EXIT_ERRORS
    return Result(text="\n".join(_lines(pair) for pair in pairs), data={"pairs": pairs}, code=code)


# ここから下は，このファイルの中だけで使う


def _shown(cfg, path):
    """出力先からの相対の経路を，リポジトリの根からの相対の経路にする"""
    return modules.relative(cfg.out / path, cfg.root)


def _lines(pair):
    """組の 1 つについての，人向けの文"""
    if not pair["prepared"]:
        return "{module}（{method}）は，自動検証の組から外しました（{excluded}）\n  {why}".format(**pair)
    return (
        "{module}（{method}）の自動検証を用意しました\n"
        "  検証の資料：{material}（指紋 {fingerprint}）\n"
        "  検証レポートを書く経路：{report}\n"
        "  作業の置き場：{workspace}\n"
        "  手順の文書：{procedure}"
    ).format(**pair)
