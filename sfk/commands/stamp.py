"""`stamp`：今の検証の印を表示する

モジュールを読むのは読み取りの部品（`modules.py`），印を作るのは `stamps.py` である．
ここでは，名指されたモジュールの印を並べるだけである．何も書かない
"""
import modules
import stamps
from common import Result, Stop
from config import load

SUMMARY = "今の検証の印を表示する"

DETAIL = """
モジュールの今の内容から検証の印を作り，1 行に 1 つ，モジュール名と印を表示する．
モジュール名を書かなければ，全てのモジュールの印を，名前の順に表示する．何も書かない

    python3 sfk stamp 甲
    甲  @a1b2c3d4

検証の印は，検証した時点の内容を表す短い文字列である．内容を確かめた人（か人工知能）が，
検証の行の末尾に，日付と共に写す．道具は，モジュールに書き込まない

    - 検証者, 方法, 2026-12-18, @a1b2c3d4

検証の行の書き方は sfk/FORMAT.md に在る

印が見る範囲（検証用の束）は，そのモジュールの前提の節と主張の節，前提が参照する各モジュールの
名前と主張の節である．このどれかが変わると，印が変わる．導出や添付など，他の所が変わっても，
印は変わらない．行末の空白や，続く空行の数だけの違いでも，変わらない

check は，行に書かれた印を今の印と比べ，食い違う行を確度に数えずに，警告を出す
（検証の後に内容が変わった）．その時は，今の内容を確かめ直してから，行の日付と印を書き換える．
確かめていない行の印を，今の印に書き換えない事．印も日付も無い行は，今まで通り数える

印の作り方は sfk/stamps.py の冒頭に在る．作り方は，道具の版が変わっても変わらない

終了コード
  0  表示した（モジュールが検査の誤りを持っていてもよい）
  2  道具が動かなかった（名指したモジュールが無い，設定の誤り，モジュールの根が無い）

--json は，次の欄を出す
  stamps    印の一覧．1 つが module（モジュール名），file（正本．リポジトリの根からの相対），
            stamp（今の検証の印．@ と 16 進 8 桁）
  unknown   名指したモジュールが無くて止まった時にだけ在る．無かった名前の一覧
"""


def add_arguments(parser):
    """このサブコマンドに固有の引数を足す"""
    parser.add_argument(
        "modules",
        nargs="*",
        metavar="<モジュール>",
        help="印を表示するモジュールの名前．書かなければ，全てのモジュール",
    )


def run(args):
    found = modules.read(load())
    by_name = {module.name: module for module in found.modules}
    # 同じ名前を 2 度書かれても，1 度だけ出す
    names = list(dict.fromkeys(args.modules)) or [module.name for module in found.modules]
    unknown = [name for name in names if name not in by_name]
    if unknown:
        raise Stop(
            "モジュールが有りません：{}．モジュール名は，正本のファイル名から .md を除いた物です．"
            "在るモジュールの名前は，名前を書かずに `python3 sfk stamp` と打つと並びます".format("，".join(unknown)),
            data={"unknown": unknown},
        )
    current = stamps.of(found.modules)
    entries = [{"module": name, "file": by_name[name].path, "stamp": current[name]} for name in names]
    lines = ["{}  {}".format(entry["module"], entry["stamp"]) for entry in entries]
    text = "\n".join(lines) or "モジュールが 1 つも有りません"
    return Result(text=text, data={"stamps": entries})
