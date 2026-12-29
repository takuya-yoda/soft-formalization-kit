"""`install`：道具と案内ファイルを置く

配布元の道具で打って，導入先に道具を写す．する事と止まる条件は，導入の部品（`installer.py`）に在る
"""
from core.common import ROOT, Result
from lifecycle import installer

SUMMARY = "道具と案内ファイルを置く"

DETAIL = """
配布元（窓口のリポジトリを clone した物）の道具で打つ

    python3 <配布元>/sfk install <導入先>

置く物
  <導入先>/sfk/                                         道具の本体と，目録（sfk/manifest.json）
  <導入先>/.claude/skills/soft-formalization/SKILL.md   案内ファイル（Claude Code 用）
  <導入先>/.agents/skills/soft-formalization/SKILL.md   案内ファイル（Codex 用）

この他には何も書かない．モジュールの根，文献の PDF の置き場（refs/），設定（sfk.toml），例題は，
--example を付けない限り作らない．導入先に既に在る物（.claude/ の中の他のファイルなど）は，変えない

--example を付けると，配布元の例題も置く

    python3 <配布元>/sfk install --example <導入先>

  <導入先>/modules/   例題のモジュール（配布元の設定が指す，モジュールの根の中の全てのファイル）
  <導入先>/refs.bib   例題の文献（配布元の設定が指す，文献のファイル）
  <導入先>/refs/      文献の PDF の置き場（配布元の設定の refs が指すフォルダの中の全てのファイル．
                      窓口の物では，置き方の説明 README.md の 1 枚．配布元に無ければ，置かない）
  <導入先>/sfk.toml   配布元の設定（文献のファイルを指す）

置いた例題は，利用者の物になる．update と uninstall は，例題に触れない．要らなくなった例題の
モジュールは，フォルダごと消してよい

導入の後は，導入先で打つ．モジュールの書き方は <導入先>/sfk/FORMAT.md に在り，最初のモジュールは，
雛形 <導入先>/sfk/TEMPLATE.md を写して作る．例題を置いた時は，python3 sfk graph が，例題の依存図を作る

次の時は，何も書かずに終了コード 2 で止まる
  - 導入先に sfk か，案内ファイルと同じ経路の物が既に在る（在った経路を言う）
  - --example を付けた時に，導入先に，例題のモジュールの根・文献のファイル・文献の PDF の置き場・設定と
    同じ経路の物が既に在る（在った経路を言う．道具も置かない．道具だけを入れる時は，--example を外す）
  - --example を付けた時に，配布元に例題が無い
  - 導入先が無い，フォルダでない，配布元と同じ
  - 配布元に目録が無い，配布元の中身が目録と合わない
途中で書けなくなった時は，書いた物を消してから，終了コード 2 で止まる

--json は，導入先（target）と，書いた経路の一覧（written．導入先からの相対）と，そのうちの例題の
経路の一覧（example．例題を置かない時は空）を出す
"""


def add_arguments(parser):
    """このサブコマンドに固有の引数を足す"""
    parser.add_argument("target", metavar="<導入先>", help="道具を入れるリポジトリの根（既に在るフォルダ）")
    parser.add_argument("--example", action="store_true", help="配布元の例題（モジュール，文献，設定）も置く")


def run(args):
    done = installer.install(ROOT, args.target, example=args.example)
    example = done["example"]
    tool_files = [path for path in done["written"] if path.startswith("sfk/")]
    guides = [path for path in done["written"] if path not in tool_files and path not in example]
    lines = ["導入しました：{}".format(done["target"]), "  sfk/（道具．ファイル {} 個）".format(len(tool_files))]
    lines += ["  {}（案内ファイル）".format(path) for path in guides]
    if example:
        # 例題は，置いた所（根の直下の名前）だけを言う．フォルダには `/` を付ける
        tops = sorted({path.split("/")[0] + ("/" if "/" in path else "") for path in example})
        lines.append("  {}（例題．ファイル {} 個）".format("，".join(tops), len(example)))
    lines.append("使い方は，導入先で `python3 sfk --help`")
    if example:
        lines.append("例題の依存図は，導入先で `python3 sfk graph`")
    return Result(text="\n".join(lines), data=done)
