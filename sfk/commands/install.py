"""`install`：道具と案内ファイルを置く

配布元の道具で打って，導入先に道具を写す．する事と止まる条件は，導入の部品（`installer.py`）に在る
"""
import installer
from common import ROOT, Result

SUMMARY = "道具と案内ファイルを置く"

DETAIL = """
配布元（窓口のリポジトリを clone した物）の道具で打つ

    python3 <配布元>/sfk install <導入先>

置く物
  <導入先>/sfk/                                         道具の本体と，目録（sfk/manifest.json）
  <導入先>/.claude/skills/soft-formalization/SKILL.md   案内ファイル（Claude Code 用）
  <導入先>/.agents/skills/soft-formalization/SKILL.md   案内ファイル（Codex 用）

この他には何も書かない．モジュールの根，設定（sfk.toml），例題は作らない

導入の後は，導入先で打つ．モジュールの書き方は <導入先>/sfk/FORMAT.md に在り，最初のモジュールは，
雛形 <導入先>/sfk/TEMPLATE.md を写して作る

次の時は，何も書かずに終了コード 2 で止まる
  - 導入先に sfk か，案内ファイルと同じ経路の物が既に在る（在った経路を言う）
  - 導入先が無い，フォルダでない，配布元と同じ
  - 配布元に目録が無い，配布元の中身が目録と合わない
途中で書けなくなった時は，書いた物を消してから，終了コード 2 で止まる

--json は，導入先（target）と，書いた経路の一覧（written．導入先からの相対）を出す
"""


def add_arguments(parser):
    """このサブコマンドに固有の引数を足す"""
    parser.add_argument("target", metavar="<導入先>", help="道具を入れるリポジトリの根（既に在るフォルダ）")


def run(args):
    done = installer.install(ROOT, args.target)
    tool_files = [path for path in done["written"] if path.startswith("sfk/")]
    lines = ["導入しました：{}".format(done["target"]), "  sfk/（道具．ファイル {} 個）".format(len(tool_files))]
    lines += ["  {}（案内ファイル）".format(path) for path in done["written"] if path not in tool_files]
    lines.append("使い方は，導入先で `python3 sfk --help`")
    return Result(text="\n".join(lines), data=done)
