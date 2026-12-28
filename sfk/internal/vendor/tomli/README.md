# tomli（同梱の第三者の物）

TOML を読む部品．`python3` が 3.11 未満の時に，設定の部品（`sfk/internal/core/config.py`）が `sfk.toml` を読むのに使う．3.11 以上では，標準ライブラリの `tomllib` を使うので，この部品は読まれない

| | |
|---|---|
| 版 | 2.3.2（Python 3.8 以上で動く．TOML v1.0.0 を読む） |
| 作者 | Taneli Hukkinen |
| ライセンス | MIT（このフォルダの `LICENSE`） |
| 取得元 | PyPI の `tomli-2.3.2-py3-none-any.whl`（<https://pypi.org/project/tomli/2.3.2/>） |
| SHA-256 | `d29fba4bd126060fc106865d5703e8380d62b23e43d6318633637c99b413f76c` |

- wheel の中の `tomli/` の 5 つのファイル（`__init__.py` `_parser.py` `_re.py` `_types.py` `py.typed`）と，`LICENSE` を，変えずに置いている
- 2.4 以上の版を選ばないのは，それらが TOML v1.1.0 を読み，3.11〜3.14 の標準ライブラリ（TOML v1.0.0）と，読める書き方が食い違う為である
