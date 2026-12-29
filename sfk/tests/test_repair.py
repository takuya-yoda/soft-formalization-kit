"""修理：壊れて動かなくなった道具を，手順の命令で，導入し直す

守る範囲：5（導入・更新・削除が，利用者の物を変えない事．壊れた道具を消して導入し直す間も，モジュールと設定と文献の一覧が変わらない事）

修理の為の仕組み（サブコマンドなど）は，道具に無い．道具が壊れると，その道具の `update` も `uninstall` も
打てないので，修理は，壊れた道具を消して，配布元の道具で導入し直す．手順の命令は，次の 3 つである
（リポジトリの根で打つ．`<配布元>` は，窓口のリポジトリを一時フォルダに clone した物）

    rm -rf sfk
    rm -rf .claude/skills/soft-formalization .agents/skills/soft-formalization
    python3 <配布元>/sfk install .

1 行目と 2 行目は，下の `REMOVED` の経路を，中身ごと消す．3 行目は，下の `INSTALL` の引数で，例題を置かない
導入を打つ．`sfk/` の中に在った物は，利用者が足した物，直した物，出力も含めて，全て消える

ここでは，例題と共に導入した一時のリポジトリで，道具を壊してから，この 3 つを直に打つ（人工知能を通さない）．
例題は，配布元に置いた小さな物（下の `EXAMPLE`）で，窓口の例題が無い所（道具を導入しただけのリポジトリなど）でも走る．
見るのは CLI の外側（終了コード，標準出力の JSON，在るファイルとフォルダ）だけである
"""
import shutil
import unittest

from sample import text_of
from support import GUIDES, Repo, run_cli
from test_install import modules_and_settings, with_example

# 手順の 1 と 2 が消す物（リポジトリの根からの相対）：道具のフォルダと，案内ファイルのフォルダ 2 つ
TOOL_FOLDER = "sfk"
GUIDE_FOLDERS = tuple(guide.rsplit("/", 1)[0] for guide in GUIDES)
REMOVED = (TOOL_FOLDER,) + GUIDE_FOLDERS
# 手順の 3 が打つ，配布元の道具の引数：リポジトリの根（打つ場所）への，例題を置かない導入
INSTALL = ("install", ".")

# 壊し方：消す物（リポジトリの根からの相対）
ENTRY = "sfk/__main__.py"
INTERNAL = "sfk/internal"

# 配布元の例題に見立てた物（根からの相対の経路 → 中身）：検査を通るモジュール 2 つと添付，文献の一覧，それを指す設定
EXAMPLE = {
    "modules/甲/甲.md": text_of("甲", attachments="- [図](図.png)"),
    "modules/甲/図.png": b"\x89PNG",
    "modules/乙/乙.md": text_of("乙", premises="- `甲`"),
    "refs.bib": "@book{landau1976,\n  title = {Mechanics},\n}\n",
    "sfk.toml": 'bib = "refs.bib"\n',
}

# `sfk/` の中に，利用者が持っていた物：足した物，直した道具の物，出力先に残っていた物
ADDED = "sfk/利用者のメモ.txt"
EDITED = "sfk/TEMPLATE.md"
OUTPUT = "sfk/out/verify/甲/numerical/report.md"


def remove(repo, path):
    """`rm -rf <経路>`：リポジトリの中のファイルかフォルダを，中身ごと消す"""
    target = repo.path(path)
    if target.is_dir() and not target.is_symlink():
        shutil.rmtree(str(target))
    else:
        target.unlink()


def tool_things(repo):
    """リポジトリの中の，モジュールと設定と文献の一覧（`test_install.modules_and_settings`）の他の全ての物の，経路 → ハッシュ"""
    own = modules_and_settings(repo)
    return {path: h for path, h in repo.hashes().items() if path not in own}


class 修理(unittest.TestCase):
    def setUp(self):
        # 例題と共に導入した，一時のリポジトリ
        self.source = with_example(self, EXAMPLE)
        self.target = Repo(self, tool=False)
        run = self.source.run("install", "--example", self.target.root)
        self.assertEqual(run.code, 0, run)

    def repaired(self, broken):
        """`broken` を消して壊した道具が，手順の命令で元に戻り，モジュールと設定と文献の一覧が変わらない"""
        for path in (ADDED, EDITED, OUTPUT):
            self.target.write(path, "利用者が書いた物\n")
        before = modules_and_settings(self.target)
        self.assertEqual(sorted(before), sorted(EXAMPLE))
        remove(self.target, broken)
        # 壊れた道具は，動かない
        stuck = self.target.run("check")
        self.assertNotEqual(stuck.code, 0, stuck)
        self.assertEqual(stuck.stdout, "", stuck)
        # 手順の 1 と 2：道具のフォルダと，案内ファイルのフォルダ 2 つを消す
        for path in REMOVED:
            remove(self.target, path)
        # 手順の 3：配布元の道具で，リポジトリの根から，例題を置かない導入を打つ
        run = run_cli(self.source.tool, INSTALL + ("--json",), cwd=self.target.root)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["example"], [], run)
        # モジュールと設定と文献の一覧は変わらない．他は，配布元の道具と案内ファイルと同じになる（`sfk/` の中に利用者が足した物，
        # 直した物，出力は，残らない）
        self.assertEqual(modules_and_settings(self.target), before)
        placed = tool_things(self.target)
        self.assertEqual(placed, tool_things(self.source))
        self.assertNotIn(ADDED, placed)
        self.assertNotIn(OUTPUT, placed)
        # 導入し直した道具は動き，検査が通る
        checked = self.target.run("check", "--json")
        self.assertEqual((checked.code, checked.json["counts"]["errors"]), (0, 0), checked)
        self.assertEqual(checked.json["counts"]["modules"], 2, checked)
        self.assertEqual(modules_and_settings(self.target), before)

    def test_入口を消した道具は_手順の命令で_元に戻る(self):
        self.repaired(ENTRY)

    def test_内部を消した道具は_手順の命令で_元に戻る(self):
        self.repaired(INTERNAL)


if __name__ == "__main__":
    unittest.main()
