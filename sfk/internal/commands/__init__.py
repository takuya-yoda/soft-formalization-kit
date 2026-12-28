"""サブコマンドの口．1 つのサブコマンドが 1 つのファイル（`commands/<名前>.py`）を持つ

入口（`sfk/__main__.py`）は，ここの `NAMES` の順にファイルを読み，次の 4 つを使う．
サブコマンドを作る・直す時は，そのサブコマンドのファイルだけを直せば足りる

- `SUMMARY`：1 行の説明．入口の `--help` の一覧と，サブコマンドの `--help` の先頭に出る
- `DETAIL`：詳しい使い方．サブコマンドの `--help` で，1 行の説明の下に出る．無ければ空の文字列
- `add_arguments(parser)`：そのサブコマンドに固有の引数を `parser`（`argparse` の物）に足す．
  `--help` と `--json` は入口が足すので，ここでは足さない
- `run(args)`：サブコマンドの本体．`args` は読み終えた引数（`args.json` は `--json` の有無）．
  `common.Result` を返す．道具が動かなかった時は `common.Stop` を投げる．
  標準出力には直に書かない（人向けの文は `Result` の `text` に入れる）
"""

# 入口の `--help` に並ぶ順
NAMES = ("check", "graph", "stamp", "verify", "record", "config", "install", "update", "uninstall")
