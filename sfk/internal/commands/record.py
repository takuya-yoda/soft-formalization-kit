"""`record`：検証レポートを確かめ，合格なら記録する

検証レポートを読んで合否を導くのは `vreport.py`（合否の規則は，そこだけに在る），合格した検証レポートを
モジュールのフォルダに置き，検証の行を書くのは `recorder.py`（既に在るモジュールの根の下に書くのは，そこだけである）．
ここでは，作業の置き場の検証レポートを読み，それらを順に呼ぶだけである．合格でない時は，記録の部品を呼ばない．
検証する人工知能が作業の置き場に書いた物を，検証レポートと共に残す方法（`vreport.py` の `KEEPS_WORK`）では，
作業の置き場のどれを残すかを，下の `_others` の 1 か所で決めて，記録の部品に渡す．残す物は，出力の部品が
返した物（`output.adopt` の返り値．一覧に載っていて，リンクを通らずに在る，普通のファイル）の中から選ぶ
（作業の置き場を，ここで直に歩かず，リンクかどうかも，ここでは確かめ直さない）．記録の部品は
写すだけで，作業の置き場の側は，合格の後に，出力の部品（`output.discard`）が消す
"""
from check import bibliography, checker, confidence
from core import modules, output
from core.common import EXIT_ERRORS, TOOL, Result, Stop
from core.config import load
from verify import material, recorder, vreport

SUMMARY = "検証レポートを確かめ，合格なら記録する"

DETAIL = """
python3 sfk verify が用意した作業の置き場から，検証する人工知能が書いた検証レポートを読み，合否を導く．
合否は，人工知能が書くのではなく，道具が，検証レポートの節の中身から導く

    python3 sfk record 甲 --method derivation

合格の時だけ，モジュールのフォルダに，次の物を書く．他の物は，1 バイトも変えない
  検証レポート  <モジュールのフォルダ>/verification/<日付>_<符号>.md に置く
  検証の行      正本の著者検証の節に，1 行を書く．検証者と日付は，検証レポートの「対象」の節の物，
                方法の語は，符号ごとに決まった語（下の「方法の符号」），検証の印は，今の検証の印
                （python3 sfk stamp）である

    - <検証者>, 手計算（レポート `verification/2026-12-23_derivation.md`）, 2026-12-23, @a1b2c3d4

  スクリプトと結果  numerical の時だけ．検証する人工知能が作業の置き場に書いた物（検証の資料と検証レポートの他の
                全てのファイル．__pycache__ と .pyc とリンクは除く）を，検証レポートと同じ名前のフォルダ
                <モジュールのフォルダ>/verification/<日付>_numerical/ に移す．正本の添付の節には書かない

著者検証の節が「なし」か「未検証」だけの時は，その中身を行と入れ替える．先に行が在る時は，その後ろに足す．
自動検証は，著者検証としてだけ記録する．第三者検証の節には，書かない

打ち直した時は，前の行を，新しい行に置き換える（行は増えない）．置き換えるのは，著者検証の節の行のうち，
検証者が同じで，方法の中の経路が，同じ符号の検証レポート（verification/<日付>_<符号>.md）を指す行である．
その行を，同じ位置で新しい行に替え，行が指していた古い検証レポートと，それと同じ名前のフォルダを消す．
日付が同じ時は，同じ名前のファイルを，新しい中身で置き直す．人が書いた行（経路の無い行，他のファイルを指す行），
他の検証者の行，他の符号の行には，触れない（新しい行が，後ろに並ぶ）

置き換えないのに，検証レポートの名前が重なる時（同じ日に，同じ符号を，別の検証者で記録した時など）は，
先に在る物を上書きせずに，_2 から番号を足した名前（verification/<日付>_<符号>_2.md）で置く

合格して記録した後は，その組の作業の置き場を消す（他の組の作業の置き場には触れない）．
作業の置き場の中のフォルダが，後からリンクに替わった時は，そのリンクを通る物を，消さない（リンクの先は，
出力先の外の物かも知れない）．
不合格の時と，道具が動かなかった時は，モジュールの根の下に何も書かない．検証レポートは，作業の置き場に残る．
不合格の時は，欠けの項目を，検証レポートの文のまま並べる．留保は，合否に関わらず並べる

literature（文献との一致確認）の時に，モジュールが引く文献のうち，文献の PDF（設定の refs のフォルダの直下の
<名前>.pdf．既定は refs/<名前>.pdf）が無い物が在れば，合格でも不合格でも，出力の末尾に，その名前と，
PDF を置く経路を並べる．本文を読めなかった文献は，そこに PDF を置いて，verify から打ち直すと，検証する
人工知能が，本文を PDF で読める．名前に / か \\ が在る文献は，文献の PDF を持てないので，並べない．
他の方法の時と，全ての文献に文献の PDF が在る時は，何も足さない．終了コードは変えない

モジュールのフォルダの verification が，リンクの時は，何も書かず，何も消さずに，終了コード 2 で止まる
（リンクの先は，モジュールのフォルダの下ではないので，道具は，そこに書かず，そこの物を消さない）．
普通のフォルダに直してから，打ち直す

記録の途中で書けなくなった時（正本が書き込み禁止，など）は，途中まで書いた物を取り除き，モジュールのフォルダを，
打つ前の状態に戻してから，終了コード 2 で止まる．前の行も，前の検証レポートも，そのまま残る．戻せなかった物が
在る時は，止まった理由の文が，どこに何が残ったかと，直し方を言う．記録が済んだ後に，古い検証レポートや，
同じ名前のフォルダを消せなかった時は，止まらない（終了コード 0）．残った物の経路を，人向けの出力で言う
（verification/ の下の，名前が .sfk-replaced- で始まるフォルダの中．どの行も指していないので，手で消す）

検証する人工知能が作業の置き場に書いた物（検証レポートの他の，スクリプトなど）は，道具の出力として，
出力先の一覧（sfk-written.json）に載せる．載せた物は，合格の時の他に，同じ組への verify の打ち直しと，
uninstall が消す．check と graph は消さない

合格の条件（検証レポートの節ごと．全てを満たす時に合格）
{conditions}
読んでよい物（「読んだファイル」の 1 項目は，次のどれか 1 つの，経路か URL だけである．後ろに，他の経路や
但し書きを続けた項目は，読んでよい物の他に数える）
{sources}
検証レポートの節の書き方は，手順の文書（sfk/{procedure}）に在る．合否の規則は sfk/internal/verify/vreport.py に在る
（規則は，そこの 1 か所だけに在る）

方法の符号（符号，検証の行に書く方法の語，する事）
{methods}
行に書く語は，設定の [verify] で変えられる（上は既定．python3 sfk config --help）．語が，設定の方法
（[[method]]）のどれにも当たらない時は，検証レポートを読まずに，何も書かずに終了コード 2 で止まる
（--json の item の欄が verify.<符号> になる）

終了コード
  0  合格して，記録した
  1  不合格（何も書いていない）
  2  道具が動かなかった（名指したモジュールが無い，検証レポートが無い，検証レポートの書式の誤り，
     設定の誤り，モジュールの根が無い，出力先の一覧が壊れている，モジュールのフォルダに書けない，
     モジュールのフォルダの verification がリンクである）

--json は，次の欄を出す．経路は，リポジトリの根からの相対である
  module        モジュール名
  method        方法の符号
  passed        合否．合格の時に true
  defects       欠けの一覧．検証レポートの節の順．合格の時は空．1 つが code（欠けの種類の符号），
                section（それを書いた節の名前），items（項目の一覧．検証レポートの文のまま）
  reservations  留保の項目の一覧．検証レポートの文のまま．合否には関わらない
  row           著者検証の節に書いた行．書いていない時は null
  report        検証レポートの経路．合格の時は，モジュールのフォルダに置いた物．不合格の時は，作業の置き場に残した物
  replaced      新しい行に置き換えた，前の行の一覧（書かれていた通り）．置き換えていない時は，空の一覧
  removed       置き換えに伴って消した経路の一覧（古い検証レポートと，それと同じ名前のフォルダ）．
                同じ名前で置き直した検証レポートと，同じ名前で置き直したフォルダは，含まない．
                消せずに残った物も，含まない．消していない時は，空の一覧
  moved         検証レポートと同じ名前のフォルダに移した物の，移した先の経路の一覧．無い時は，空の一覧
  no_pdf        literature の時に，モジュールが引く文献のうち，文献の PDF が無い物の名前の一覧．文献の節に
                書かれた順．他の方法の時と，全ての文献に文献の PDF が在る時は，空の一覧
  unknown       名指したモジュールが無くて止まった時にだけ在る．無かった名前の一覧
  problem       検証レポートを読めずに止まった時（終了コード 2）にだけ在る．理由の符号

欠けの種類の符号（defects の code．符号と，人向けの出力での見出し）
{kinds}

検証レポートを読めずに止まった理由の符号（problem）．verify から打ち直す物の他は，検証レポートを直して，
record を打ち直す．subject-mismatch は，verify の後にモジュールが書き換えられた時に出る
{problems}
""".format(
    conditions=vreport.conditions(),
    sources=vreport.sources(),
    methods=vreport.listing(),
    kinds=vreport.kinds(),
    problems=vreport.problems(),
    procedure=vreport.PROCEDURE,
)


def add_arguments(parser):
    """このサブコマンドに固有の引数を足す"""
    parser.add_argument("module", metavar="<モジュール>", help="記録するモジュールの名前")
    parser.add_argument(
        "--method",
        required=True,
        choices=[known.code for known in vreport.METHODS],
        metavar="<符号>",
        help="方法の符号．verify が用意した組の物",
    )


def run(args):
    cfg = load()
    checked = checker.check(cfg)
    name, code = args.module, args.method
    by_name = modules.by_name(checked.modules, [name])
    # 行に書く方法の語が，設定の方法に当たらない時は，検証レポートを読む前に止まる．設定を直すまで
    # 記録できないので，出力先の一覧にも載せない（何も書かない）
    confidence.method_word(cfg, code)
    # 検証する人工知能が作業の置き場に書いた物を，道具の出力として，前回書いた物の一覧に載せる
    # （uninstall と，次の verify が消せる様に）．出力先の一覧を使えない時は，ここで止まる．
    # 記録より先に通すので，その時も，モジュールの根の下には何も書かれない
    listed = output.adopt(cfg, name, code)
    # 1. 作業の置き場の検証レポートを読む
    file = cfg.out / output.workspace(name, code) / vreport.FILE
    content = _read(cfg, file, name)
    # 2. 検証の資料を作り直し，それに照らして，合否を導く
    made = material.build(checked, name)
    text = _decoded(cfg, file, content)
    try:
        verdict = vreport.judge(text, made, code, _readable(cfg, name, code, made))
    except Stop as stop:
        # 書式の誤り．どのファイルを直すかを，理由に添える
        raise Stop("{}（検証レポート：{}）".format(stop.reason, modules.relative(file, cfg.root)), data=stop.data)
    # 文献の PDF を置く案内は，合格でも不合格でも出す
    no_pdf = _no_pdf(cfg, by_name[name], code)
    # 3. 合格の時だけ，記録する
    if not verdict.passed:
        return _failed(cfg, name, code, file, verdict, no_pdf)
    others = _others(cfg, name, code, listed) if code in vreport.KEEPS_WORK else []
    done = recorder.record(cfg, by_name[name], code, verdict, content, others)
    # 4. 記録した組の作業の置き場を消す．消せなくても，記録は済んでいるので，止めない
    #    （終了コード 2 は，何も書いていない事を表す）．残った物は，次の verify か uninstall が消す
    try:
        output.discard(cfg, name, code)
    except Stop as stop:
        return _passed(name, code, done, verdict, no_pdf, left=stop.reason)
    return _passed(name, code, done, verdict, no_pdf)


# ここから下は，このファイルの中だけで使う


def _readable(cfg, name, code, made):
    """読んでよい物を見分ける為の材料（`vreport.py` の `Readable`）．経路は，リポジトリの根からの相対

    `made` は，今作った検証の資料（`material.py` の `Material`）．ここでは，経路を渡すだけである．
    何を読んでよい物とするかは，検証レポートの部品（`vreport.py` の `SOURCES`）が決める
    """
    folder = modules.relative(cfg.out / output.workspace(name, code), cfg.root)
    return vreport.Readable(
        material=folder + "/" + material.FILE,
        procedure=modules.relative(TOOL / vreport.PROCEDURE, cfg.root),
        images=list(made.images),
        pdfs=list(made.pdfs),
        workspace=folder,
    )


def _no_pdf(cfg, module, code):
    """文献の PDF を置く案内に並べる物：（文献の名前，文献の PDF を置く経路）の並び．文献の節に書かれた順

    文献との一致確認（`literature`）の時に，対象のモジュール `module` が引く文献のうち，文献の PDF が無い物である．
    他の方法の時と，全ての文献に文献の PDF が在る時は，空．名前から文献の PDF を引く所と，置く経路は，
    文献の部品（`bibliography.py`）に在る．文献の PDF を持てない名前（置く経路が無い物）は，並べない
    """
    if code != vreport.LITERATURE:
        return []
    lacking = [reference.cite for reference in module.references if reference.file is None]
    places = [(cite, bibliography.pdf_place(cfg, cite)) for cite in lacking]
    return [(cite, place) for cite, place in places if place is not None]


# 文献の PDF を置く案内の文．下に，名前と，置く経路を並べる
_NO_PDF = "本文を読めなかった文献が在る時は，PDF を次の経路に置いて，検証し直してください"


def _guide(no_pdf):
    """文献の PDF を置く案内の行．並べる物が無ければ，何も出さない"""
    return [_NO_PDF] + ["  {}：{}".format(cite, place) for cite, place in no_pdf] if no_pdf else []


def _passed(name, code, done, verdict, no_pdf, left=None):
    """合格して記録した時の結果．`done` は，記録の部品が書いた物（`recorder.py` の `Recorded`）．
    `no_pdf` は，文献の PDF を置く案内に並べる物（`_no_pdf`）．`left` は，作業の置き場を消せなかった時の，その理由"""
    data = _data(name, code, verdict, done.row, done.report, no_pdf)
    data.update(replaced=done.replaced, removed=done.removed, moved=done.moved)
    lines = ["合格：{}（{}）．著者検証の節に，検証の行を書きました".format(name, code), "  " + done.row]
    lines += _reserved(verdict) + ["検証レポート：{}".format(done.report)]
    if done.replaced:
        lines += ["前の行を，新しい行に置き換えました"] + [_indented(row) for row in done.replaced]
    if done.removed:
        lines += ["古い検証レポートを消しました"] + ["  " + path for path in done.removed]
    if done.moved:
        lines += ["検証レポートと同じ名前のフォルダに移した物："] + ["  " + path for path in done.moved]
    if done.leftover:
        lines += ["古い物を消せずに，次の所に残しています（記録は済んでいます．どの行も指していないので，手で消してください）"]
        lines += ["  " + path for path in done.leftover]
    if left is not None:
        lines += ["作業の置き場は，消せずに残っています（記録は済んでいます）：{}".format(left)]
    return Result(text="\n".join(lines + _guide(no_pdf)), data=data)


def _failed(cfg, name, code, file, verdict, no_pdf):
    """不合格の時の結果．何も書いていない．検証レポートは，作業の置き場（`file`）に残っている．
    `no_pdf` は，文献の PDF を置く案内に並べる物（`_no_pdf`）"""
    shown = modules.relative(file, cfg.root)
    data = _data(name, code, verdict, None, shown, no_pdf)
    data.update(replaced=[], removed=[], moved=[])
    lines = ["不合格：{}（{}）．モジュールのフォルダには，何も書いていません".format(name, code)]
    for defect in verdict.defects:
        lines += _listed(defect.title, defect.items)
    lines += _reserved(verdict) + ["検証レポート：{}".format(shown)]
    return Result(text="\n".join(lines + _guide(no_pdf)), data=data, code=EXIT_ERRORS)


def _reserved(verdict):
    """留保の項目を並べた行．留保が無ければ，何も並べない"""
    return _listed(vreport.RESERVATIONS, verdict.reservations) if verdict.reservations else []


def _listed(title, items):
    """見出し `title` の下に，項目を，検証レポートの文のまま並べた行"""
    lines = [title]
    for item in items:
        rows = item.splitlines()
        lines += ["  - " + rows[0]] + ["    " + row for row in rows[1:]]
    return lines


def _data(name, code, verdict, row, report, no_pdf):
    """`--json` に足す欄．`verdict` は，検証レポートを読んだ結果（`vreport.py` の `Verdict`），
    `no_pdf` は，文献の PDF を置く案内に並べる物（`_no_pdf`）"""
    defects = [{"code": d.code, "section": d.section, "items": list(d.items)} for d in verdict.defects]
    return {
        "module": name,
        "method": code,
        "passed": verdict.passed,
        "defects": defects,
        "reservations": list(verdict.reservations),
        "row": row,
        "report": report,
        "no_pdf": [cite for cite, _place in no_pdf],
    }


def _indented(row):
    """人向けの出力に並べる行．続きの行（字下げした行）を持つ行も，全ての行を下げる"""
    return "\n".join("  " + line for line in row.splitlines())


# 作業の置き場の物のうち，検証レポートと共に残さない物：道具が置いた物と，翻訳済みのコードの控え
# （控えは，打ち直せば出来る物で，中に絶対の経路を持つ）
_NOT_KEPT = (material.FILE, vreport.FILE)
_CACHE = "__pycache__"


def _others(cfg, name, code, listed):
    """作業の置き場の物のうち，検証レポートと共に残す物：（作業の置き場からの相対の経路，その `Path`）の並び．名前の順

    `listed` は，出力の部品が，その作業の置き場の物として返した物（`output.adopt` の返り値．出力先からの相対の
    経路）．一覧に載っていて，今も，リンクを通らずに作業の置き場に在る，普通のファイルだけが入っている
    （それを確かめるのは，出力の部品である．ここでは確かめ直さない）．ここから，検証の資料と検証レポートと，
    翻訳済みのコードの控えを除いた，全てのファイルを取る
    """
    top = output.workspace(name, code)
    found = []
    for listed_path in listed:
        path = listed_path[len(top) + 1 :]
        if path in _NOT_KEPT or _CACHE in path.split("/")[:-1] or path.endswith(".pyc"):
            continue
        found.append((path, cfg.out / listed_path))
    return sorted(found)


def _read(cfg, file, name):
    """作業の置き場の検証レポートの中身（bytes）．無ければ `Stop`"""
    shown = modules.relative(file, cfg.root)
    if not file.is_file():
        raise Stop(
            "検証レポートが有りません：{0}．何も書かずに止まりました．先に `python3 sfk verify {1}` を打ち，"
            "検証する人工知能に，その出力が言う経路へ検証レポートを書かせてから，打ち直してください".format(shown, name),
            data={"problem": vreport.REPORT_MISSING.code},
        )
    try:
        return file.read_bytes()
    except OSError as error:
        raise Stop("検証レポート（{}）を読めません：{}".format(shown, error))


def _decoded(cfg, file, content):
    """検証レポートの中身を，文字列にする．UTF-8 として読めなければ `Stop`"""
    try:
        return content.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Stop(
            "検証レポート（{}）を，UTF-8 として読めません．何も書かずに止まりました．"
            "UTF-8 で書き直してから，打ち直してください".format(modules.relative(file, cfg.root))
        )
