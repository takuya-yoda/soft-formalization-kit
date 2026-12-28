"""書式の版

守る範囲：1（保つ接点．書式の版 1，目録 `sfk/manifest.json` の `version` と `format`）

道具の版が上がっても，書式の版は 1 のままである：目録は，道具の版の行（補助の `VERSION` が読む）の版と，
書式の版 1 を持ち，設定に書式の版を書いたリポジトリも，そのまま読まれる．
見るのは CLI の外側（終了コード，標準出力の JSON，置かれたファイル）だけである

道具の版の表示（`--version`）は `test_cli.py` が，前の版からの更新は `test_migration.py`（v1.1.1 の配置から）と
`test_update.py`（版の行だけを書き換えた配布元から）が見る
"""
import json
import unittest

from support import VERSION, Repo, distribution

FORMAT = 1


class 版(unittest.TestCase):
    def test_書式の版は_1_のまま(self):
        source = distribution(self)
        manifest = json.loads(source.read("sfk/manifest.json"))
        self.assertEqual((manifest["version"], manifest["format"]), (VERSION, FORMAT))
        # 設定に書式の版を書いたリポジトリ（v1.0 の時に書いた物）も，そのまま読まれる
        repo = Repo(self)
        repo.write("sfk.toml", "format = {}\n".format(FORMAT))
        shown = repo.run("config", "--json")
        self.assertEqual((shown.code, shown.json["config"]["format"]), (0, FORMAT), shown)


if __name__ == "__main__":
    unittest.main()
