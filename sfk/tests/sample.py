"""テストの補助：一時のリポジトリに，小さなモジュールを書く

モジュールを読むサブコマンド（`check` `graph` `stamp`）のテストが使う．`support.py` の `Repo` の上に書く

    from sample import module, results
    from support import Repo

    repo = Repo(self)
    module(repo, "甲")                                   # modules/甲/甲.md．書式に従う，誤りの無いモジュール
    module(repo, "乙", premises="- `甲`\\n- 地の文の前提")  # 節の中身は，引数で差し替える
    run = repo.run("check", "--json")
    results(run, "error")                                # 誤りの符号の一覧

持つ物

- `module(repo, 名前, …)`：モジュールを 1 つ書いて，フォルダの経路（根からの相対）を返す．
  引数は節の中身で，省くと下の既定になる．`None` を渡した節は書かない．
  `folder` はフォルダ名（省くとモジュール名），`root` はモジュールの根（省くと `modules`），
  `extra` は末尾に足す文字列（書式に無い節など）
- `results(run, 区分)`：`--json` の結果の一覧から，その区分（`error` `warning` `info`）の符号を，出た順に返す
- `found(run, 符号)`：その符号の結果（辞書）を，出た順に返す
"""

# 節と，それを書く引数の名前．この順に書く
SECTIONS = (
    ("属性", "attribute"),
    ("要約", "summary"),
    ("前提", "premises"),
    ("導出", "derivation"),
    ("主張", "claim"),
    ("著者検証", "author"),
    ("第三者検証", "third"),
    ("添付", "attachments"),
    ("文献", "references"),
)

# 省いた時の中身．任意の節（要約・添付・文献）は，省くと書かない
DEFAULTS = {
    "attribute": "- 結果",
    "summary": None,
    "premises": "なし",
    "derivation": "なし",
    "claim": "主張の文",
    "author": "未検証",
    "third": "未検証",
    "attachments": None,
    "references": None,
}


def text_of(name, title=None, extra="", **parts):
    """モジュールの正本の文字列を作る．`title` は見出し 1（省くとモジュール名）"""
    unknown = set(parts) - set(DEFAULTS)
    if unknown:
        raise TypeError("知らない節の引数：{}".format(" ".join(sorted(unknown))))
    lines = ["# {}".format(name if title is None else title), ""]
    for section, key in SECTIONS:
        body = parts.get(key, DEFAULTS[key])
        if body is not None:
            lines += ["## " + section, body, ""]
    return "\n".join(lines) + extra


def module(repo, name, folder=None, root="modules", title=None, extra="", **parts):
    """モジュールを 1 つ書いて，フォルダの経路（根からの相対）を返す"""
    where = "{}/{}".format(root, folder or name)
    repo.write("{}/{}.md".format(where, name), text_of(name, title=title, extra=extra, **parts))
    return where


def results(run, severity):
    """`--json` の結果の一覧から，その区分の符号を，出た順に返す"""
    return [r["code"] for r in run.json["results"] if r["severity"] == severity]


def found(run, code):
    """`--json` の結果の一覧から，その符号の結果を，出た順に返す"""
    return [r for r in run.json["results"] if r["code"] == code]
