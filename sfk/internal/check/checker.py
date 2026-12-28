"""検査の全体：検査の部品を順に呼んで，結果を 1 つにまとめる

入口は `check(cfg)` の 1 つだけである．`check` と `graph` が，同じ検査を，ここから行う

    from check import checker
    from core.config import load

    checked = checker.check(load())
    checked.cfg        設定
    checked.modules    読み取ったモジュールの一覧（`modules.py` の `Module`）．名前の順．
                       検査の部品が，自分の読み（確度，検証の印，文献）を，各々のモジュールの
                       決まった属性（`Module` の説明の「後から埋まる属性」）に入れている．
                       検証の行が引くファイルは，行（`confidence.py` の `Row`）の `files` に入っている
    checked.edges      線の一覧．1 本が `[前提のモジュール名, それを使うモジュール名]`
    checked.skipped    読まなかったフォルダの名前の一覧
    checked.findings   検査の結果の一覧（`codes.py` の `Finding`）．部品を呼んだ順
    checked.code       終了コード．誤りが無ければ 0，在れば 1

読むだけで，何も書かない．結果を人向け・機械向けの形にするのは `report.py`，
出力先に書くのは `output.py` である．モジュールの根が無い時は，`Stop` が投げられる（終了コード 2）

検査の部品を足す時は，下の `check` の中の，その部品の所に，呼び出しを足す
"""
from check import bibliography, confidence, depend, linked
from core import codes, modules
from core.common import EXIT_ERRORS, EXIT_OK
from graph import attached


class Checked:
    """検査の結果の全体．このファイルの冒頭を見よ"""

    def __init__(self, cfg, found, edges, findings):
        self.cfg = cfg
        self.modules = found.modules
        self.skipped = found.skipped
        self.edges = edges
        self.findings = findings

    def count(self, severity):
        """その区分（`codes.ERROR` など）の結果の件数"""
        return codes.count(self.findings, severity)

    @property
    def code(self):
        return EXIT_ERRORS if self.count(codes.ERROR) else EXIT_OK


def check(cfg):
    """このファイルの冒頭を見よ"""
    # モジュールの読み取り：節，属性，前提，添付，本文の画像
    found = modules.read(cfg)
    findings = list(found.findings)

    # 依存：参照先，自分自身，重複，循環
    edges, more = depend.analyse(found.modules)
    findings += more

    # 確度：検証の行と確度，検証の印
    findings += confidence.analyse(found.modules, cfg)

    # 文献：文献の節と .bib
    findings += bibliography.analyse(found.modules, cfg)

    # 行が引くファイル：検証の行の方法の中の経路．無いファイル，根の外，古い検証レポート
    # （今の検証の資料の指紋に，文献の項目が入るので，文献の後に呼ぶ）
    findings += linked.analyse(found.modules, cfg)

    # 添付の頁：頁にならない .md（添付と，行が引くファイル），頁の中で欠ける画像
    findings += attached.analyse(found.modules, cfg)

    return Checked(cfg, found, edges, findings)
