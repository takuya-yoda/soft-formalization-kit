"""`update`：新しい版に差し替える

新しい版の配布元の道具で打って，導入先の道具を差し替える．する事と止まる条件は，
導入の部品（`installer.py`）に在る
"""
from core.common import ROOT, Result
from lifecycle import installer

SUMMARY = "新しい版に差し替える"

DETAIL = """
新しい版の配布元（窓口のリポジトリを clone した物）の道具で打つ

    python3 <配布元>/sfk update <導入先>

する事（導入先のファイルを，導入先の目録 sfk/manifest.json のハッシュと比べて決める）
  - 利用者が直していない道具の物を，新しい版に差し替える
  - 新しい版で無くなったファイルを消し，新しい版が足すファイルを置く
  - 導入先の目録を，新しい版の物にする
  - 道具の物を置くフォルダ（導入先の目録か，新しい版の目録に載ったファイルの在るフォルダ）の Python の
    キャッシュ（__pycache__/ の中の *.pyc）を消す．消して空になったフォルダも消える．消したキャッシュは，
    消した物の一覧に載る．出力先の中のキャッシュと，利用者が sfk/ に足したフォルダの中のキャッシュ，リンクを
    通って届く物，リンクになっているキャッシュには触れない
  - 残した物（下の --keep）のうち，新しい版に無い経路の物が在る時は，それらが新しい版からは読まれない事と，
    古い経路と新しい経路の対応の在り処（sfk/MANUAL.md の「更新」と，sfk/FLOW.md）を言う
中身が新しい版と同じファイルには，書かない（案内ファイルは，版が上がっても変わらない）．
モジュールの根，設定（sfk.toml），出力先，利用者が足したファイルには触れない

利用者が直したファイルが在る時
  何も変えずに，直されたファイルの一覧を出して，終了コード 2 で止まる．直されたファイルとは，
  目録に載っていて，今の中身が目録とも新しい版とも違う物（消されている物を含む）である．
  ファイルごとに扱いを指定して打ち直すと，進む

    python3 <配布元>/sfk update <導入先> --keep sfk/internal/check/甲.py --overwrite sfk/internal/check/乙.py

  --keep <経路>       残す．今の中身のまま置く（消されている物は，無いままにする）
  --overwrite <経路>  上書きする．新しい版の物にする（新しい版に無い物は，消す）
  --keep-all          ファイルごとの指定が無い，全ての直されたファイルを残す
  --overwrite-all     ファイルごとの指定が無い，全ての直されたファイルを上書きする

  経路は，一覧に出た通り（導入先の根からの相対）に書く．全ての直されたファイルに指定が在れば進む．
  残したファイルは，次の更新でも直されたファイルとして見つかる（新しい版に無い物を残すと，
  目録から外れて，利用者の物になる）

  --keep で残した後は，同じ版では打ち直せない（導入先の版が，配布元の版と同じになっているので，
  止まる）．残した後に，やはり上書きしたくなった時は，配布元の同じファイルを，手で導入先に写す
  （例：cp <配布元>/sfk/internal/check/甲.py <導入先>/sfk/internal/check/甲.py）．写した物は，直されたファイルでなくなる

次の時は，何も変えずに終了コード 2 で止まる
  - 指定の無い直されたファイルが在る（一覧を出す）
  - 新しい版が足すファイルの経路に，目録に無い物が在る（在った経路を言う）
  - 差し替える・消す・置く先の経路か，sfk/ の中の途中のフォルダが，シンボリックリンクに置き換えられて
    いる（その経路を言う）．リンクの先に書かない為で，--overwrite を付けても進まない．リンクを外して
    から（元のファイルやフォルダに戻すか，消してから），打ち直す．--keep で残すファイルのリンクは，
    そのままでよい
  - 導入先の版が，配布元の版と同じか新しい
  - 導入先に道具が無い（目録が無い），導入先が無い，フォルダでない，配布元と同じ
  - 配布元に目録が無い，配布元の中身が目録と合わない，導入先の目録が壊れている
  - 指定が食い違う（同じ経路に --keep と --overwrite，直されていない経路の指定）
途中で書けなくなった時は，変えた物を元に戻してから，終了コード 2 で止まる

--json は，導入先（target），前の版と新しい版（from，to），差し替えた・置いた・消した・残した
経路の一覧（replaced，added，removed，kept．導入先からの相対）を出す．止まった時は，原因の一覧
（modified と undecided，existing，links，installed と available）を出す
"""


def add_arguments(parser):
    """このサブコマンドに固有の引数を足す"""
    parser.add_argument("target", metavar="<導入先>", help="道具が入っているリポジトリの根")
    parser.add_argument(
        "--keep", metavar="<経路>", action="append", default=[],
        help="直されたファイルを，そのまま残す（導入先の根からの相対の経路．繰り返せる）",
    )
    parser.add_argument(
        "--overwrite", metavar="<経路>", action="append", default=[],
        help="直されたファイルを，新しい版で上書きする（導入先の根からの相対の経路．繰り返せる）",
    )
    parser.add_argument("--keep-all", action="store_true", help="指定の無い直されたファイルを，全て残す")
    parser.add_argument("--overwrite-all", action="store_true", help="指定の無い直されたファイルを，全て新しい版で上書きする")


def run(args):
    done, orphaned = installer.update(
        ROOT, args.target,
        keep=args.keep, overwrite=args.overwrite, keep_all=args.keep_all, overwrite_all=args.overwrite_all,
    )
    lines = ["更新しました：{}（{} → {}）".format(done["target"], done["from"], done["to"])]
    for field, label in (
        ("replaced", "差し替えた物"),
        ("added", "置いた物"),
        ("removed", "消した物"),
        ("kept", "残した物（直されたまま．次の更新でも問われる）"),
    ):
        if done[field]:
            lines.append("{}：{} 個".format(label, len(done[field])))
            lines += ["  {}".format(path) for path in done[field]]
    if orphaned:
        # 個々のファイルの新しい経路は，言わない（版ごとの対応の表を，道具に持たせない）
        lines.append("残した物のうち，新しい版に無い経路の物：{} 個".format(len(orphaned)))
        lines += ["  {}".format(path) for path in orphaned]
        lines.append(
            "これらは，新しい版からは読まれません（目録から外れて，利用者の物になりました）．"
            "直しを使い続ける時は，新しい置き場へ自分で写してください"
        )
        lines.append("古い経路と新しい経路の対応は，sfk/MANUAL.md の「更新」と，sfk/FLOW.md に在ります")
    return Result(text="\n".join(lines), data=done)
