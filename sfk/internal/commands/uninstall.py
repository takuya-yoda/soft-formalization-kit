"""`uninstall`：道具の物を消す

導入先の道具で打って，その道具の物だけを消す．消す範囲と止まる条件は，導入の部品（`installer.py`）に在る
"""
from core.common import ROOT, Result
from lifecycle import installer

SUMMARY = "道具の物を消す"

DETAIL = """
道具を導入したリポジトリの中の道具で打つ．既定は試行で，消す物の一覧を出すだけである

    python3 sfk uninstall                              試行．何も消さない
    python3 sfk uninstall --apply                      実際に消す
    python3 sfk uninstall --apply --include-modified   利用者が直した道具のファイルも消す

消す物
  - 目録（sfk/manifest.json）に載った物：sfk/ の中の道具のファイルと，案内ファイル 2 つ
  - 目録
  - 道具が作った出力：出力先（設定の out．既定は sfk/out）の sfk-written.json（前回書いた物の
    一覧）に載った物と，その一覧．自動検証の作業の置き場（出力先の verify/ の下）の物も，
    一覧に載っているので，消える
  - sfk/ の中の，Python が作ったキャッシュ（__pycache__ の中の *.pyc）
  - 上を消して空になったフォルダ
道具のファイルが，シンボリックリンクに置き換えられている時は，リンクそのものだけを消す（リンクの先には
触れない）．
出力先の中のフォルダが，シンボリックリンクに置き換えられている時は，そのリンクを通る出力を，消さない
（リンクの先には触れない．リンクは残る）．
この他には触れない．モジュールの根（自動検証が verification/ に置いた検証レポートを含む）と
設定（sfk.toml）は，そのまま残る．sfk/ の中や出力先に
利用者が足したファイルと，それが在るフォルダも残る

利用者が直した道具のファイルが在る時
  --apply だけでは，何も消さずに一覧を出して，終了コード 2 で止まる．残したい物は，他所へ写してから，
  --apply --include-modified を付けて打ち直す．直されたファイルとは，目録に載っていて，今の中身が
  目録と違う物である

次の時は，何も消さずに終了コード 2 で止まる
  - 目録が無い（道具が導入された所ではない），目録が壊れている
  - 設定（sfk.toml）に誤りが在る（出力先と，モジュールの根が分からない．モジュールの根が sfk/ と重なる
    設定も，ここで止まる．sfk.toml を直してから，打ち直す）
  - 出力先の，前回書いた物の一覧が壊れている
  - sfk/ の中の途中のフォルダが，シンボリックリンクに置き換えられている（その経路を言う．リンクを
    通して消すと，リンクの先のファイルが消える為である．リンクを外してから，打ち直す）
  - 出力先の，前回書いた物の一覧が，出力ではない物を指している：モジュールの根の下，sfk.toml，
    設定の bib のファイル，道具の物（目録に載った物，目録，案内ファイル）．一覧のファイル自身が
    モジュールの根の下に在る時を含む．道具は，出力としては，そこの物を消さない

--json は，根（root），実際に消したか（applied），消す・消したファイル（files）と，空になって
消える・消えたフォルダ（folders），直されたファイル（modified），sfk/ の中に残る・残ったファイル
（remaining）の一覧を出す．経路は根からの相対（根の外の出力先の物は，絶対の経路）．止まった時は，
原因の一覧（modified，links）を出す
"""


def add_arguments(parser):
    """このサブコマンドに固有の引数を足す"""
    parser.add_argument("--apply", action="store_true", help="実際に消す（付けなければ試行で，消す物の一覧を出すだけ）")
    parser.add_argument(
        "--include-modified", action="store_true",
        help="利用者が直した道具のファイルも消す（--apply と共に付ける）",
    )


def run(args):
    done = installer.uninstall(ROOT, apply=args.apply, include_modified=args.include_modified)
    applied = done["applied"]
    lines = ["{}：{}".format("消しました" if applied else "試行です．何も消していません", done["root"])]
    lines.append("{}：{} 個".format("消したファイル" if applied else "消すファイル", len(done["files"])))
    lines += [
        "  {}{}".format(path, "（直されている）" if path in done["modified"] else "") for path in done["files"]
    ]
    if done["folders"]:
        lines.append("{}：{} 個".format("消したフォルダ" if applied else "空になって消えるフォルダ", len(done["folders"])))
        lines += ["  {}/".format(path) for path in done["folders"]]
    if done["remaining"]:
        lines.append(
            "sfk/ の中に{}ファイル（利用者が足した物）：{} 個".format("残した" if applied else "残る", len(done["remaining"]))
        )
        lines += ["  {}".format(path) for path in done["remaining"]]
    if applied:
        lines.append("モジュールと設定（sfk.toml）は，そのまま残っています")
    elif done["modified"]:
        lines.append(
            "利用者が直したファイルが {} 個在ります．それも含めて実際に消すには："
            "python3 sfk uninstall --apply --include-modified".format(len(done["modified"]))
        )
    else:
        lines.append("実際に消すには：python3 sfk uninstall --apply")
    return Result(text="\n".join(lines), data=done)
