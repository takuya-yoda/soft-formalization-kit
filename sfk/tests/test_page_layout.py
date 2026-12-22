"""配置の記憶：覚えていた配置を，今の図のモジュールに当てはめる JavaScript の関数（`sfk/page/sfk_layout.js`）

この関数は，依存図の頁の中で動く．ここでは Node で起動して，渡した指定と，返った配置だけを見る．
Node が無い機器では，このファイルのテストは飛ばされる（道具を使うのに Node は要らない）

ブラウザへの保存と，ボタンの切り替えは，ここでは試さない（人が頁を開いて見る）．確かめるのは，
モジュールが増えたり減ったりした時に，覚えていた配置から，出す配置が決まりの通りに作られる所である
"""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
DRIVER = TESTS / "page_layout_driver.js"
NODE = shutil.which("node")
NEEDS_NODE = unittest.skipUnless(NODE, "Node が無いので，配置の記憶のテストを飛ばす")

WIDTH, HEIGHT, GAP = 232, 80, 16


def merge(load_as="node", **spec):
    """指定を関数に渡して，返った配置（モジュール名 → {x, y}）を返す．箱の幅と高さは，書かなければ決まった値"""
    spec.setdefault("width", WIDTH)
    spec.setdefault("heights", {name: HEIGHT for name in spec["ids"]})
    spec.setdefault("edges", [])
    done = subprocess.run(
        [NODE, str(DRIVER)],
        input=json.dumps({"as": load_as, "calls": [spec]}).encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=120,
    )
    if done.returncode != 0:
        raise AssertionError("配置を作る関数が止まった\n" + done.stderr.decode("utf-8"))
    return json.loads(done.stdout.decode("utf-8"))[0]


def at(x, y):
    return {"x": x, "y": y}


def apart(a, b, gap=GAP, height=HEIGHT):
    """2 つの箱（左上の位置）が，間を `gap` 以上空けて離れているか"""
    return abs(a["x"] - b["x"]) >= WIDTH + gap or abs(a["y"] - b["y"]) >= height + gap


# 縦に並ぶ 3 つ：a → b → c
INIT = {"a": at(0, 0), "b": at(0, 150), "c": at(0, 300)}
CHAIN = [["a", "b"], ["b", "c"]]


@NEEDS_NODE
class 覚えていたモジュール(unittest.TestCase):
    def test_記憶が無ければ_初期配置のまま(self):
        self.assertEqual(merge(ids=list(INIT), init=INIT, saved={}, edges=CHAIN), INIT)

    def test_覚えていた位置に置く(self):
        saved = {"a": at(500, 40), "b": at(-300, 90), "c": at(10, 900)}
        self.assertEqual(merge(ids=list(INIT), init=INIT, saved=saved, edges=CHAIN), saved)

    def test_今の図に無いモジュールの記憶は_返す物に入らない(self):
        saved = {"a": at(500, 40), "b": at(-300, 90), "c": at(10, 900), "消えた物": at(1, 2)}
        got = merge(ids=list(INIT), init=INIT, saved=saved, edges=CHAIN)
        self.assertEqual(sorted(got), ["a", "b", "c"])
        self.assertEqual(got["a"], at(500, 40))

    def test_重なっていても_覚えていた位置は動かさない(self):
        # 人が決めた位置を，道具は変えない
        saved = {"a": at(0, 0), "b": at(10, 10), "c": at(20, 20)}
        self.assertEqual(merge(ids=list(INIT), init=INIT, saved=saved, edges=CHAIN), saved)

    def test_数でない値は_記憶に無い物として扱う(self):
        for broken in (None, "x", {"x": 1}, {"x": "1", "y": 2}, {"x": None, "y": 2}, [1, 2]):
            with self.subTest(broken=broken):
                got = merge(ids=["a", "b"], init={"a": at(0, 0), "b": at(0, 150)}, saved={"a": broken})
                self.assertEqual(got, {"a": at(0, 0), "b": at(0, 150)})


@NEEDS_NODE
class 新しいモジュール(unittest.TestCase):
    def test_繋がる相手が動かされた分だけ_初期配置からずれる(self):
        # a と b を右へ 400，c を左へ 1000 動かしてあった．新しい d は b に繋がるので，b と同じだけ右へずれる
        init = dict(INIT, d=at(300, 300))
        saved = {"a": at(400, 0), "b": at(400, 150), "c": at(-1000, 300)}
        got = merge(ids=list(init), init=init, saved=saved, edges=CHAIN + [["b", "d"]])
        self.assertEqual(got["d"], at(700, 300))
        self.assertEqual({name: got[name] for name in saved}, saved)

    def test_線の向きに依らず_前提の側も_使う側も_相手に数える(self):
        # d は，a を使い，c に使われる．a は右へ 200，c は右へ 600 → 平均の 400
        init = dict(INIT, d=at(300, 150))
        saved = {"a": at(200, 0), "b": at(0, 150), "c": at(600, 300)}
        got = merge(ids=list(init), init=init, saved=saved, edges=CHAIN + [["a", "d"], ["d", "c"]])
        self.assertEqual(got["d"], at(700, 150))

    def test_繋がる相手に記憶が無ければ_覚えていた全ての平均だけずれる(self):
        # d は，同じく新しい e にだけ繋がる．覚えていた a・b・c は，下へ 90・180・300 → 平均の 190
        init = dict(INIT, d=at(600, 0), e=at(600, 150))
        saved = {"a": at(0, 90), "b": at(0, 330), "c": at(0, 600)}
        got = merge(ids=list(init), init=init, saved=saved, edges=CHAIN + [["d", "e"]])
        self.assertEqual((got["d"], got["e"]), (at(600, 190), at(600, 340)))

    def test_他の箱に重なる時は_重ならない所へずらす(self):
        # c を，新しい d の初期配置の真上に動かしてあった
        init = dict(INIT, d=at(300, 300))
        saved = {"a": at(0, 0), "b": at(0, 150), "c": at(300, 300)}
        got = merge(ids=list(init), init=init, saved=saved, edges=CHAIN + [["b", "d"]])
        self.assertNotEqual(got["d"], at(300, 300))
        for name in saved:
            self.assertTrue(apart(got["d"], got[name]), (name, got))
        # 遠くへは飛ばさない
        self.assertLess(abs(got["d"]["x"] - 300) + abs(got["d"]["y"] - 300), 400, got)

    def test_新しいモジュール同士も_重ならない(self):
        # d・e・f の初期配置は，どれも，動かしてあった c の上に重なる
        init = dict(INIT, d=at(300, 300), e=at(310, 310), f=at(320, 320))
        saved = {"a": at(0, 0), "b": at(0, 150), "c": at(300, 300)}
        got = merge(ids=list(init), init=init, saved=saved, edges=CHAIN)
        names = list(init)
        for i, one in enumerate(names):
            for other in names[i + 1 :]:
                if {one, other} <= set(saved):
                    continue
                self.assertTrue(apart(got[one], got[other]), (one, other, got))

    def test_間に空ける幅と_箱の高さを見る(self):
        # 高い箱（高さ 300）の下に新しい箱を置く．間を 40 空ける
        init = {"a": at(0, 0), "d": at(0, 100)}
        got = merge(ids=["a", "d"], init=init, saved={"a": at(0, 0)}, heights={"a": 300, "d": 80}, gap=40)
        d = got["d"]
        self.assertTrue(abs(d["x"]) >= WIDTH + 40 or d["y"] >= 300 + 40 or d["y"] + 80 + 40 <= 0, got)

    def test_同じ指定からは_同じ配置が出来る(self):
        init = dict(INIT, d=at(300, 300), e=at(310, 310))
        saved = {"a": at(0, 0), "b": at(0, 150), "c": at(300, 300)}
        spec = dict(ids=list(init), init=init, saved=saved, edges=CHAIN)
        self.assertEqual(merge(**spec), merge(**spec))


@NEEDS_NODE
class 読み込み方(unittest.TestCase):
    def test_頁と同じ読み方でも_同じ配置が出来る(self):
        init = dict(INIT, d=at(300, 300))
        saved = {"a": at(400, 0), "b": at(400, 150), "c": at(300, 300)}
        spec = dict(ids=list(init), init=init, saved=saved, edges=CHAIN + [["b", "d"]])
        self.assertEqual(merge(load_as="page", **spec), merge(load_as="node", **spec))


if __name__ == "__main__":
    unittest.main()
