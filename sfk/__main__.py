"""入口：`python3 sfk <サブコマンド> [引数…]`

引数からサブコマンドを選び，そのファイル（`internal/commands/<名前>.py`）を呼んで，
人向けか機械向け（`--json`）の出力と，終了コードを出す．
サブコマンドを作る・直す時に，このファイルを直す必要は無い（口の形は `internal/commands/__init__.py`）
"""
import argparse
import importlib
import json
import re
import os
import sys
import traceback

# 道具の中身（内部）は，打ち方に依らず，このファイルの置き場（`sfk/`）の中の `internal/` から読む
sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "internal"))

import commands  # noqa: E402
from core.common import EXIT_OK, EXIT_STOPPED, VERSION, Stop, as_json  # noqa: E402

PROG = "python3 sfk"


def load(name):
    """サブコマンドのファイルを読む"""
    return importlib.import_module("commands." + name)


def top_help():
    """入口の `--help` の文"""
    width = max(len(name) for name in commands.NAMES)
    lines = [
        "使い方: {} <サブコマンド> [引数…]".format(PROG),
        "",
        "柔らかい形式化の道具（版 {}）．モジュールを検査し，依存図を作る".format(VERSION),
        "",
        "サブコマンド:",
    ]
    for name in commands.NAMES:
        lines.append("  {}  {}".format(name.ljust(width), load(name).SUMMARY))
    lines += [
        "",
        "オプション:",
        "  -h, --help  この説明を出して終わる",
        "  --version   道具の版を出して終わる",
        "  --json      結果を，JSON 1 つで標準出力に出す（--help と併せた時は，この説明を help の欄に入れる）",
        "",
        "サブコマンドの詳しい使い方: {} <サブコマンド> --help".format(PROG),
    ]
    return "\n".join(lines) + "\n"


# argparse が言う引数の誤り（英語）を，日本語に直す表．表に無い文は，そのまま出す
ARGPARSE_MESSAGES = [
    (r"unrecognized arguments: (.*)", "知らない引数：{}"),
    (r"the following arguments are required: (.*)", "要る引数が有りません：{}"),
    (r"argument (.*): expected one argument", "{} には，値が 1 つ要ります"),
    (r"argument (.*): expected at least one argument", "{} には，値が 1 つ以上要ります"),
    (r"argument (.*): ignored explicit argument (.*)", "{} は，値を取りません：{}"),
    (r"argument (.*): invalid choice: (.*) \(choose from (.*)\)", "{} に {} は選べません．選べるのは {}"),
]


class Formatter(argparse.RawDescriptionHelpFormatter):
    """`--help` の文を，説明の改行をそのままに，日本語の見出しで作る"""

    def add_usage(self, usage, actions, groups, prefix=None):
        argparse.RawDescriptionHelpFormatter.add_usage(self, usage, actions, groups, "使い方: ")


class Help(Exception):
    """サブコマンドの `--help` が読まれた時に投げる．入口が，`text`（使い方の文）を出して終わる"""

    def __init__(self, text):
        Exception.__init__(self, text)
        self.text = text


class HelpAction(argparse.Action):
    """`--help`：使い方の文を，自分で出さずに入口に渡す（`--json` の時に，JSON の欄に入れて出す為）"""

    def __init__(self, option_strings, dest=argparse.SUPPRESS, default=argparse.SUPPRESS, help=None):
        argparse.Action.__init__(self, option_strings, dest=dest, default=default, nargs=0, help=help)

    def __call__(self, parser, namespace, values, option_string=None):
        raise Help(parser.format_help())


class Parser(argparse.ArgumentParser):
    """引数の誤りを，自分で終わらずに `Stop` で知らせる"""

    def error(self, message):
        for pattern, japanese in ARGPARSE_MESSAGES:
            match = re.fullmatch(pattern, message)
            if match:
                message = japanese.format(*match.groups())
                break
        raise Stop("引数の誤りです：{}．使い方は `{} --help`".format(message, self.prog))


def build_parser(name, module):
    """サブコマンドの引数を読む物を作る．`--help` と `--json` は，ここで全てのサブコマンドに足す"""
    detail = module.DETAIL.strip("\n")
    parser = Parser(
        prog="{} {}".format(PROG, name),
        description=module.SUMMARY + ("\n\n" + detail if detail else ""),
        formatter_class=Formatter,
        add_help=False,
        allow_abbrev=False,
    )
    parser._positionals.title = "引数"
    parser._optionals.title = "オプション"
    module.add_arguments(parser)
    parser.add_argument("-h", "--help", action=HelpAction, help="この説明を出して終わる")
    parser.add_argument(
        "--json", action="store_true",
        help="結果を，JSON 1 つで標準出力に出す（--help と併せた時は，この説明を help の欄に入れる）",
    )
    return parser


def emit(as_machine, command, code, text="", data=None, reason=None):
    """結果を出して，終了コードを返す．`--json` の時，標準出力には JSON 1 つだけを出す"""
    if as_machine:
        out = as_json(command, code, data=data, reason=reason)
        sys.stdout.write(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    elif reason is not None:
        sys.stderr.write("sfk: {}\n".format(reason))
    elif text:
        sys.stdout.write(text if text.endswith("\n") else text + "\n")
    return code


def show_help(as_machine, command, text):
    """使い方の文を出して，終了コード 0 を返す．`--json` の時は，共通の欄の後ろの `help` の欄に入れる"""
    return emit(as_machine, command, EXIT_OK, text=text, data={"help": text})


def main(argv):
    # 端末の文字コードの設定に依らず，UTF-8 で出す
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    as_machine = "--json" in argv
    command = None
    try:
        # サブコマンドの名前は，`-` で始まらない最初の引数
        at = next((i for i, a in enumerate(argv) if not a.startswith("-")), len(argv))
        before, name = argv[:at], (argv[at] if at < len(argv) else None)
        unknown = [a for a in before if a not in ("-h", "--help", "--version", "--json")]
        if unknown:
            raise Stop("引数の誤りです：知らない引数：{}．使い方は `{} --help`".format(" ".join(unknown), PROG))
        if "-h" in before or "--help" in before:
            return show_help(as_machine, None, top_help())
        if "--version" in before:
            return emit(as_machine, None, EXIT_OK, text=VERSION)
        if name is None:
            raise Stop("引数の誤りです：サブコマンドが有りません．サブコマンドの一覧は `{} --help`".format(PROG))
        if name not in commands.NAMES:
            raise Stop("引数の誤りです：知らないサブコマンド：{}．サブコマンドの一覧は `{} --help`".format(name, PROG))
        command = name
        module = load(name)
        args = build_parser(name, module).parse_args(argv[at + 1 :])
        args.json = as_machine
        result = module.run(args)
        return emit(as_machine, command, result.code, text=result.text, data=result.data)
    except Help as shown:
        return show_help(as_machine, command, shown.text)
    except Stop as stop:
        return emit(as_machine, command, EXIT_STOPPED, data=stop.data, reason=stop.reason)
    except Exception as error:
        # 道具の不具合を，終了コード 1（モジュールに誤りが在る）と取り違えさせない
        traceback.print_exc()
        reason = "道具の中で誤りが起きました（{}: {}）．道具の不具合か，道具のファイルが壊れています".format(
            type(error).__name__, error
        )
        return emit(as_machine, command, EXIT_STOPPED, reason=reason)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
