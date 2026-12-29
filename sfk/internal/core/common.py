"""全ての部品が使う共通の物：道具の版，置き場，結果の返し方

サブコマンドの結果の返し方は，ここの 1 か所で決まる

- 動いた時：`run` が `Result` を返す．終了コードは 0（誤り無し）か 1（モジュールに誤りが在る）
- 動かなかった時：どの部品からでも `Stop("理由の文")` を投げる．終了コードは 2

標準出力と終了コードを実際に出すのは入口（`sfk/__main__.py`）で，部品は直に出さない．
`--json` を付けた時に標準出力に出る JSON の形は，下の `as_json` が決める
"""
from pathlib import Path

# 道具の版
VERSION = "1.1.3"

# 内部の置き場（`sfk/internal/`），道具の置き場（その 1 つ上の `sfk/`），リポジトリの根（更に 1 つ上）．
# 打った場所ではなく，このファイルの置き場（`sfk/internal/core/`）から求める
INTERNAL = Path(__file__).resolve().parents[1]
TOOL = INTERNAL.parent
ROOT = TOOL.parent

# 終了コード
EXIT_OK = 0  # 誤り無し（警告と情報は在ってよい）
EXIT_ERRORS = 1  # モジュールに誤りが在る（出力は作られている）
EXIT_STOPPED = 2  # 道具が動かなかった（引数の誤り，設定の誤りなど）

# `--json` の共通の欄の名前．サブコマンドが足す欄に，同じ名前は使えない
COMMON_FIELDS = ("command", "version", "ok", "reason")


def _own_fields(data):
    """サブコマンドが足す欄を確かめて，写しを返す"""
    data = dict(data or {})
    for key in data:
        if key in COMMON_FIELDS:
            raise ValueError("共通の欄と同じ名前の欄は足せない：{}".format(key))
    return data


class Result:
    """サブコマンドが動いた時の結果

    - `text`：人向けの出力（日本語の短い要約と，書いたファイルの経路）．`--json` の時は出ない
    - `data`：`--json` の時に，共通の欄の後ろに足して出す欄の辞書．人向けには出ない
    - `code`：終了コード．`EXIT_OK` か `EXIT_ERRORS`
    """

    def __init__(self, text="", data=None, code=EXIT_OK):
        self.text = text
        self.data = _own_fields(data)
        self.code = code


class Stop(Exception):
    """道具が動かなかった時に投げる．入口が理由を出し，終了コード 2 で終わる

    - `reason`：理由の文（日本語．直し方が在れば，それも言う）．人向けには，これだけが
      標準エラーに出る
    - `data`：`--json` の時に，共通の欄の後ろに足して出す欄の辞書（止めた原因の一覧など）
    """

    def __init__(self, reason, data=None):
        Exception.__init__(self, reason)
        self.reason = reason
        self.data = _own_fields(data)


def as_json(command, code, data=None, reason=None):
    """`--json` の時に標準出力に出す JSON（の元の辞書）を作る

    共通の欄は次の通り．その後ろに，サブコマンドが足す欄（`data`）が続く

    - `command`：サブコマンドの名前．サブコマンドが決まる前に終わった時は `null`
    - `version`：道具の版
    - `ok`：成否．終了コードが 0 の時だけ `true`
    - `reason`：理由の文．道具が動かなかった時（終了コード 2）にだけ在る
    """
    out = {"command": command, "version": VERSION, "ok": code == EXIT_OK}
    if reason is not None:
        out["reason"] = reason
    out.update(data or {})
    return out
