"""作業の置き場と，出力の守り：自動検証の作業の置き場を，誰が作り，誰が消し，誰が消さないか

守る範囲：3（自動検証が書く範囲．作業の置き場と出力の一覧の他に，書かず，消さない事），1（保つ接点．出力 `verify/<モジュール>/<方法>/` と，出力の一覧 `sfk-written.json`），5（削除が，利用者の物を変えない事）

作業の置き場は，出力先の下に，組（モジュールと方法の符号）ごとに 1 つ在る．一時のリポジトリで，`verify` `record`
`check` `graph` `uninstall` を打って，終了コード，JSON，出力先とモジュールの根のファイルだけを見る．
検証する人工知能の代わりに，テストが，作業の置き場に検証レポートなどを書く（補助は `verifying.py`）
"""
import json
import os
import shutil
import unittest

from sample import module
from support import Repo, distribution
from verifying import passed, prepare, record, section, write_report

# 前回書いた物の一覧のファイル名（出力先の直下）
LIST = "sfk-written.json"


def ready(case, *names):
    """導出を持つモジュール `names` を持つリポジトリ"""
    repo = Repo(case)
    for name in names:
        module(repo, name, derivation="- 段 1")
    return repo


def listed(repo, out="sfk/out"):
    """出力先 `out` の，前回書いた物の一覧に載っている経路（出力先からの相対）"""
    return json.loads(repo.read("{}/{}".format(out, LIST)))["written"]


class 検査と依存図は_作業の置き場を消さない(unittest.TestCase):
    def test_verify_の後に_check_と_graph_を打っても_検証の資料と雛形が残る(self):
        repo = ready(self, "甲")
        pair = prepare(self, repo, "甲")
        kept = {path: repo.hashes()[path] for path in (pair["material"], pair["report"])}
        for argv in (["check"], ["graph"], ["check"], ["graph"]):
            run = repo.run(*argv)
            self.assertEqual(run.code, 0, run)
            now = repo.hashes()
            self.assertEqual({path: now.get(path) for path in kept}, kept, run)

    def test_不合格の_record_の後に_graph_を打っても_検証レポートが残る(self):
        repo = ready(self, "甲")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair, undefined="- 記号 $x$ の定義が無い")
        self.assertEqual(record(repo, "甲").code, 1)
        report = repo.read(pair["report"])
        self.assertIn("記号 $x$ の定義が無い", report)
        for argv in (["graph"], ["check"], ["graph"]):
            run = repo.run(*argv)
            self.assertEqual(run.code, 0, run)
            self.assertEqual(repo.read(pair["report"]), report, run)

    def test_graph_は_依存図と検査結果と添付の頁を_今までと同じに作り直す(self):
        # 作業の置き場が在っても，前回の頁で今は要らない物は消え，graph が書いた物の一覧は，作業の置き場を含まない
        repo = ready(self, "甲")
        module(repo, "乙", attachments="- `ノート.md`：途中の計算")
        repo.write("modules/乙/ノート.md", "# ノート\n")
        pair = prepare(self, repo, "甲")
        work = [pair["material"], pair["report"]]
        first = repo.run("graph", "--json")
        self.assertEqual(first.code, 0, first)
        page = "attached/乙/ノート.md.html"
        self.assertIn(page, first.json["written"], first)
        # 添付を外すと，その頁は消える
        module(repo, "乙")
        repo.path("modules/乙/ノート.md").unlink()
        second = repo.run("graph", "--json")
        self.assertEqual(second.code, 0, second)
        self.assertEqual(sorted(first.json["written"]), sorted(second.json["written"] + [page]), second)
        self.assertFalse([path for path in second.json["written"] if path.startswith("verify/")], second)
        # 出力先に在るのは，graph が書いた物と，一覧と，作業の置き場の物だけ
        self.assertEqual(
            repo.files("sfk/out"), sorted(["sfk/out/" + path for path in second.json["written"] + [LIST]] + work)
        )


class 合格の後(unittest.TestCase):
    def test_その組の作業の置き場が消え_他の組の作業の置き場は残る(self):
        repo = ready(self, "甲", "乙")
        mine, other = prepare(self, repo, "甲"), prepare(self, repo, "乙")
        write_report(repo, mine)
        write_report(repo, other, undefined="- 記号 $x$ の定義が無い")
        # 検証する人工知能が，作業の置き場に書いた物と，作った空のフォルダ
        repo.write(mine["workspace"] + "/計算/途中.py", "print(1)\n")
        repo.path(mine["workspace"] + "/計算/結果/空").mkdir(parents=True)
        repo.write(other["workspace"] + "/途中.txt", "乙の途中の計算\n")
        kept = repo.hashes(other["workspace"])
        run = record(repo, "甲")
        self.assertEqual(run.code, 0, run)
        # 甲の作業の置き場は，フォルダごと無い．検証レポートは，モジュールのフォルダに在る
        self.assertFalse(repo.path(mine["workspace"]).exists(), repo.files("sfk/out"))
        self.assertFalse(repo.path("sfk/out/verify/甲").exists(), repo.files("sfk/out"))
        self.assertIn(run.json["report"], repo.files("modules"), run)
        # 乙の作業の置き場は，そのまま
        self.assertEqual(repo.hashes(other["workspace"]), kept)
        self.assertEqual(len(kept), 3, kept)
        # 一覧にも，甲の作業の置き場の物は残らない
        self.assertEqual(listed(repo), sorted(path[len("sfk/out/") :] for path in (other["material"], other["report"])))

    def test_最後の組が合格すると_作業の置き場を並べるフォルダも残らない(self):
        repo = ready(self, "甲")
        passed(self, repo, "甲")
        self.assertEqual(repo.files("sfk/out"), ["sfk/out/" + LIST])
        self.assertEqual(listed(repo), [])

    @unittest.skipIf(not hasattr(os, "geteuid") or os.geteuid() == 0, "書けないフォルダを作れない")
    def test_作業の置き場を消せなくても_記録は済んでいて_終了コードは_0(self):
        # 終了コード 2 は「何も書いていない」を表すので，記録した後の片付けの失敗では，使わない
        repo = ready(self, "甲")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair)
        folder = repo.path(pair["workspace"])
        os.chmod(str(folder), 0o555)
        try:
            run = record(repo, "甲")
        finally:
            os.chmod(str(folder), 0o755)
        self.assertEqual((run.code, run.json["passed"]), (0, True), run)
        self.assertIn(run.json["row"], section(repo, "甲", "著者検証"), run)
        self.assertIn(run.json["report"], repo.files("modules"), run)
        # 作業の置き場は残り，一覧に載ったままである（次の verify と uninstall が消せる）
        self.assertEqual(repo.files(pair["workspace"]), sorted([pair["material"], pair["report"]]))
        self.assertEqual(listed(repo), sorted(path[len("sfk/out/") :] for path in (pair["material"], pair["report"])))

    @unittest.skipIf(not hasattr(os, "geteuid") or os.geteuid() == 0, "書けないフォルダを作れない")
    def test_作業の置き場を消せなかった時_人向けの出力は_合格と_残った事を言う(self):
        repo = ready(self, "甲")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair)
        folder = repo.path(pair["workspace"])
        os.chmod(str(folder), 0o555)
        try:
            run = repo.run("record", "甲", "--method", "derivation")
        finally:
            os.chmod(str(folder), 0o755)
        self.assertEqual((run.code, run.stderr), (0, ""), run)
        self.assertIn("合格", run.stdout, run)
        self.assertIn("作業の置き場", run.stdout, run)


class 打ち直し(unittest.TestCase):
    def test_同じ組に_verify_を打ち直すと_検証の資料と雛形が新しくなり_前の検証レポートは残らない(self):
        repo = ready(self, "甲", "乙")
        first = prepare(self, repo, "甲")
        other = prepare(self, repo, "乙")
        template = repo.read(first["report"])
        # 検証する人工知能が，検証レポートと，途中の計算を書き，不合格になった
        write_report(repo, first, failed="- 段 1 から主張に届かない")
        repo.write(first["workspace"] + "/途中.py", "print(1)\n")
        self.assertEqual(record(repo, "甲").code, 1)
        write_report(repo, other, failed="- 乙の段 1 から主張に届かない")
        kept = repo.hashes(other["workspace"])
        # 利用者がモジュールを直して，打ち直す
        module(repo, "甲", derivation="- 段 1\n- 段 2")
        second = prepare(self, repo, "甲")
        self.assertEqual((second["workspace"], second["report"]), (first["workspace"], first["report"]))
        self.assertNotEqual(second["fingerprint"], first["fingerprint"])
        # 作業の置き場に在るのは，新しい検証の資料と，雛形だけ
        self.assertEqual(repo.files(second["workspace"]), sorted([second["material"], second["report"]]))
        self.assertIn("段 2", repo.read(second["material"]))
        self.assertEqual(repo.read(second["report"]), template.replace(first["fingerprint"], second["fingerprint"]))
        # 他の組の作業の置き場は，そのまま
        self.assertEqual(repo.hashes(other["workspace"]), kept)


class 削除(unittest.TestCase):
    def installed(self, config=None):
        """道具を導入した（目録の在る）リポジトリ．導出を持つモジュール 甲・乙 を持つ"""
        target = Repo(self, tool=False)
        run = distribution(self).run("install", target.root)
        self.assertEqual(run.code, 0, run)
        if config is not None:
            target.write("sfk.toml", config)
        for name in ("甲", "乙"):
            module(target, name, derivation="- 段 1")
        return target

    def test_uninstall_の後_作業の置き場が無く_検証レポートを置いたフォルダは残る(self):
        for config, out in ((None, "sfk/out"), ('out = "build/sfk"\n', "build/sfk")):
            with self.subTest(out=out):
                target = self.installed(config)
                # 甲は合格して記録した．乙は不合格で，検証レポートと途中の計算が，作業の置き場に残っている
                done = passed(self, target, "甲")
                pair = prepare(self, target, "乙")
                self.assertTrue(pair["workspace"].startswith(out + "/verify/"), pair)
                write_report(target, pair, hidden="- 段 1 が，前提に無い近似を使っている")
                target.write(pair["workspace"] + "/途中.py", "print(1)\n")
                self.assertEqual(record(target, "乙").code, 1)
                self.assertEqual(target.run("graph").code, 0)
                target.write(out + "/利用者の物.txt", "利用者の物\n")
                kept = dict(target.hashes("modules"), **{out + "/利用者の物.txt": target.hashes()[out + "/利用者の物.txt"]})
                if config is not None:
                    kept["sfk.toml"] = target.hashes()["sfk.toml"]
                self.assertIn(done.json["report"], kept, done)
                run = target.run("uninstall", "--apply", "--json")
                self.assertEqual(run.code, 0, run)
                # 残るのは，モジュールの根の下（verification/ の検証レポートを含む）と，設定と，利用者の物だけ
                self.assertEqual(target.hashes(), kept, run)
                self.assertFalse(target.path(out + "/verify").exists(), run)
                for path in (pair["material"], pair["report"], pair["workspace"] + "/途中.py"):
                    self.assertIn(path, run.json["files"], run)

    def test_uninstall_は_一覧に無い作業の置き場の物に触れない(self):
        # record を打つ前に，検証する人工知能が書いた物は，一覧に載っていない
        target = self.installed()
        pair = prepare(self, target, "甲")
        target.write(pair["workspace"] + "/途中.py", "print(1)\n")
        run = target.run("uninstall", "--apply", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(target.files("sfk"), [pair["workspace"] + "/途中.py"], run)


class 出力先の設定(unittest.TestCase):
    def test_出力先を変えると_作業の置き場は_その下に作られ_そこで守られる(self):
        repo = ready(self, "甲", "乙")
        repo.write("sfk.toml", 'out = "build/sfk"\n')
        mine, other = prepare(self, repo, "甲"), prepare(self, repo, "乙")
        for pair in (mine, other):
            self.assertTrue(pair["workspace"].startswith("build/sfk/verify/"), pair)
        self.assertEqual(repo.files("sfk/out") if repo.path("sfk/out").exists() else [], [])
        kept = repo.hashes("build/sfk/verify")
        self.assertEqual(len(kept), 4, kept)
        self.assertEqual(repo.run("graph").code, 0)
        self.assertEqual(repo.run("check").code, 0)
        self.assertEqual(repo.hashes("build/sfk/verify"), kept)
        write_report(repo, mine)
        self.assertEqual(record(repo, "甲").code, 0)
        self.assertEqual(repo.files("build/sfk/verify"), sorted([other["material"], other["report"]]))


class 利用者の物(unittest.TestCase):
    def test_出力先に利用者が置いたファイルに_verify_と_record_は触れない(self):
        repo = ready(self, "甲", "乙")
        # 一覧に無い物．出力先の直下，作業の置き場を並べるフォルダの中，他の組の作業の置き場の隣
        users = ("sfk/out/メモ.txt", "sfk/out/verify/メモ.txt", "sfk/out/verify/甲/メモ.txt", "sfk/out/verify/丙/derivation/verification-report.md")
        for path in users:
            repo.write(path, "利用者の物：{}\n".format(path))
        kept = {path: repo.hashes()[path] for path in users}

        def untouched(run):
            now = repo.hashes()
            self.assertEqual({path: now.get(path) for path in kept}, kept, run)
            self.assertFalse(set(listed(repo)) & {path[len("sfk/out/") :] for path in users}, run)

        run = repo.run("verify", "甲", "--json")
        self.assertEqual(run.code, 0, run)
        untouched(run)
        pair = run.json["pairs"][0]
        write_report(repo, pair, undefined="- 記号 $x$ の定義が無い")
        run = record(repo, "甲")
        self.assertEqual(run.code, 1, run)
        untouched(run)
        run = repo.run("verify", "甲", "--json")
        self.assertEqual(run.code, 0, run)
        untouched(run)
        write_report(repo, pair)
        run = record(repo, "甲")
        self.assertEqual(run.code, 0, run)
        untouched(run)
        # 利用者の物が在るフォルダは，残る
        self.assertEqual(repo.files("sfk/out/verify"), sorted(users[1:]))

    def test_verify_は_モジュールの根の下と設定に_何も書かない(self):
        repo = ready(self, "甲")
        module(repo, "乙", premises="- `甲`", derivation="- 段 1", references="- `a`")
        repo.write("sfk.toml", 'bib = "refs.bib"\n')
        repo.write("refs.bib", "@book{a, title = {A}, author = {A}, year = {2000}}\n")
        before = {path: digest for path, digest in repo.hashes().items() if not path.startswith("sfk/out/")}
        for name in ("乙", "甲", "乙"):
            run = repo.run("verify", name, "--json")
            self.assertEqual(run.code, 0, run)
            now = repo.hashes()
            # 書かれるのは，出力先だけ．モジュールの根の下，設定，文献，道具の物は，1 バイトも変わらない
            self.assertEqual({p: d for p, d in now.items() if not p.startswith("sfk/out/")}, before, run)
            self.assertTrue(all(p == "sfk/out/" + LIST or p.startswith("sfk/out/verify/") for p in now if p not in before), run)


def link(case, repo, target, at):
    """`at`（根からの相対）に，`target`（根からの相対）を指すシンボリックリンクを作る．作れなければ，テストを飛ばす"""
    repo.path(at).parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(str(repo.path(target)), str(repo.path(at)))
    except (AttributeError, OSError, NotImplementedError):
        case.skipTest("シンボリックリンクを作れない")


class 守り(unittest.TestCase):
    """出力の部品の守りは，`verify` と `record` でも同じである：一覧に無い物に触れず，壊れた一覧を通して消さない"""

    def stopped(self, repo, word=None):
        """`verify` も `record` も，終了コード 2 で止まり，リポジトリの中の何も変わらない事を確かめる"""
        before = repo.hashes()
        for argv in (["verify", "甲", "--json"], ["record", "甲", "--method", "derivation", "--json"]):
            with self.subTest(argv=argv):
                run = repo.run(*argv)
                self.assertEqual((run.code, run.json["ok"]), (2, False), run)
                if word is not None:
                    self.assertIn(word, run.json["reason"], run)
                self.assertEqual(repo.hashes(), before, run)

    def prepared(self, config=None):
        """甲 の自動検証を用意し，合格の検証レポートと，途中の計算を，作業の置き場に書いたリポジトリ"""
        repo = ready(self, "甲")
        if config is not None:
            repo.write("sfk.toml", config)
        pair = prepare(self, repo, "甲")
        write_report(repo, pair)
        repo.write(pair["workspace"] + "/途中.py", "print(1)\n")
        return repo, pair

    def test_一覧が壊れている時は_何も消さず_何も書かずに止まる(self):
        broken = [
            "{",
            "[]",
            json.dumps({"written": "verify/甲/derivation/verification-report.md"}),
            json.dumps({"written": ["../../modules/甲/甲.md"]}),
            json.dumps({"written": ["verify/甲/derivation/../../../../../modules/甲/甲.md"]}),
            json.dumps({"written": ["/etc/hosts"]}),
        ]
        for text in broken:
            with self.subTest(text=text):
                repo, _pair = self.prepared()
                repo.write("sfk/out/" + LIST, text)
                self.stopped(repo, LIST)

    def test_一覧が_モジュールや設定を指す時は_何も消さず_何も書かずに止まる(self):
        # 出力先をリポジトリの根にすると，モジュールの根も設定も，出力先の中に在る
        for path in ("modules/甲/甲.md", "sfk.toml"):
            with self.subTest(path=path):
                repo, _pair = self.prepared('out = "."\n')
                repo.write(LIST, json.dumps({"written": listed(repo, ".") + [path]}, ensure_ascii=False))
                self.stopped(repo, path)

    def test_一覧が_作業の置き場の中のリンクを通してモジュールを指す時も_止まる(self):
        repo, pair = self.prepared()
        link(self, repo, "modules/甲", pair["workspace"] + "/近道")
        through = pair["workspace"][len("sfk/out/") :] + "/近道/甲.md"
        repo.write("sfk/out/" + LIST, json.dumps({"written": listed(repo) + [through]}, ensure_ascii=False))
        self.stopped(repo, through)

    def test_出力先がモジュールの根の中に在る時は_verify_は書かない(self):
        repo = ready(self, "甲")
        repo.write("sfk.toml", 'out = "modules/出力"\n')
        before = repo.hashes()
        run = repo.run("verify", "甲", "--json")
        self.assertEqual((run.code, run.json["ok"]), (2, False), run)
        self.assertEqual(repo.hashes(), before, run)

    def test_書く先に_一覧に無いファイルが在る時は_verify_は上書きせずに止まる(self):
        repo = ready(self, "甲")
        repo.write("sfk/out/verify/甲/derivation/verification-report.md", "利用者の物\n")
        before = repo.hashes()
        run = repo.run("verify", "甲", "--json")
        self.assertEqual((run.code, run.json["ok"]), (2, False), run)
        self.assertEqual(run.json["existing"], ["verify/甲/derivation/verification-report.md"], run)
        self.assertEqual(repo.hashes(), before, run)

    def test_道具が用意した覚えの無い作業の置き場の物は_合格しても_載せず_消さない(self):
        # 一覧が消されると，作業の置き場の物は，道具の物とは言えなくなる
        repo, pair = self.prepared()
        repo.path("sfk/out/" + LIST).unlink()
        kept = repo.hashes("sfk/out")
        run = record(repo, "甲")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(repo.hashes("sfk/out"), kept, run)

    def test_作業の置き場の中のリンクは_載せず_リンクの先の物は消えない(self):
        repo, pair = self.prepared()
        repo.write("ノート/利用者の物.txt", "利用者の物\n")
        link(self, repo, "ノート", pair["workspace"] + "/近道")
        link(self, repo, "modules/甲/甲.md", pair["workspace"] + "/正本.md")
        link(self, repo, "ノート/利用者の物.txt", pair["workspace"] + "/写し.txt")
        write_report(repo, pair, undefined="- 記号 $x$ の定義が無い")
        self.assertEqual(record(repo, "甲").code, 1)
        work = pair["workspace"][len("sfk/out/") :]
        self.assertEqual(listed(repo), sorted(work + "/" + name for name in ("material.md", "verification-report.md", "途中.py")))
        # 一覧は，検査と依存図を止めない
        self.assertEqual(repo.run("graph").code, 0)
        write_report(repo, pair)
        run = record(repo, "甲")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(repo.read("ノート/利用者の物.txt"), "利用者の物\n")
        self.assertIn(run.json["row"], repo.read("modules/甲/甲.md"), run)
        # リンクは一覧に無いので，作業の置き場に残る
        self.assertEqual(sorted(os.listdir(str(repo.path(pair["workspace"])))), ["写し.txt", "正本.md", "近道"])

    def test_作業の置き場の中に在る_設定の_bib_のファイルは_載せず_消さない(self):
        # 守る物（設定が指す .bib）を一覧に載せると，次の検査が止まる．載せなければ，道具は触れない
        repo = ready(self, "甲")
        bib = "sfk/out/verify/甲/derivation/refs.bib"
        repo.write("sfk.toml", 'bib = "{}"\n'.format(bib))
        repo.write(bib, "@book{a, title = {A}}\n")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair, undefined="- 記号 $x$ の定義が無い")
        self.assertEqual(record(repo, "甲").code, 1)
        self.assertNotIn(bib[len("sfk/out/") :], listed(repo))
        self.assertEqual(repo.run("graph").code, 0)
        write_report(repo, pair)
        self.assertEqual(record(repo, "甲").code, 0)
        self.assertEqual(repo.files("sfk/out/verify"), [bib])

    def test_作業の置き場がリンクの時は_verify_が_リンクの先に何も書かずに止まる(self):
        # 道具は，リンクを通して書いた物と，リンクの先に元から在った物を，後から見分けられない．
        # その為，リンクを通る作業の置き場には，初めから書かない
        repo = ready(self, "甲")
        repo.write("ノート/利用者の物.txt", "利用者の物\n")
        link(self, repo, "ノート", "sfk/out/verify/甲/derivation")
        run = self.stopped_verify(repo, "sfk/out/verify/甲/derivation")
        self.assertEqual(repo.files("ノート"), ["ノート/利用者の物.txt"])
        # 普通のフォルダに直すと，用意できる
        repo.path("sfk/out/verify/甲/derivation").unlink()
        self.assertEqual(repo.run("verify", "甲", "--json").code, 0)
        self.assertEqual(repo.files("ノート"), ["ノート/利用者の物.txt"])

    def test_作業の置き場の上のフォルダがリンクの時も_verify_が_何も書かずに止まる(self):
        repo = ready(self, "甲", "乙")
        repo.write("ノート/利用者の物.txt", "利用者の物\n")
        link(self, repo, "ノート", "sfk/out/verify")
        # リンクを通る組が 1 つでも在れば，他の組も用意しない
        self.stopped_verify(repo, "sfk/out/verify", "甲", "乙")
        self.assertEqual(repo.files("ノート"), ["ノート/利用者の物.txt"])

    def test_先の無いリンクの作業の置き場にも_verify_が_書かずに止まる(self):
        repo = ready(self, "甲")
        link(self, repo, "未だ無いフォルダ", "sfk/out/verify/甲/derivation")
        # 先の無いリンクは，ハッシュを取れないので，在る物の名前で見る
        self.stopped_verify(repo, "sfk/out/verify/甲/derivation", hashed=False)
        self.assertFalse(repo.path("未だ無いフォルダ").exists())
        self.assertEqual(os.listdir(str(repo.path("sfk/out"))), ["verify"])

    def test_verify_の後で作業の置き場がリンクに替わった時は_打ち直しが_リンクの先の物を書き換えず_消さない(self):
        repo = ready(self, "甲")
        pair = prepare(self, repo, "甲")
        repo.write("ノート/material.md", "利用者の覚え書き\n")
        shutil.rmtree(str(repo.path(pair["workspace"])))
        link(self, repo, "ノート", pair["workspace"])
        self.stopped_verify(repo, pair["workspace"])
        self.assertEqual(repo.files("ノート"), ["ノート/material.md"])
        self.assertEqual(repo.read("ノート/material.md"), "利用者の覚え書き\n")

    def test_出力先そのものがリンクの時は_verify_が_用意する(self):
        # 出力先は，利用者が設定で決める所なので，リンクでも構わない．見るのは，出力先から下だけである
        repo = ready(self, "甲")
        repo.path("別の所").mkdir()
        link(self, repo, "別の所", "sfk/out")
        pair = prepare(self, repo, "甲")
        self.assertEqual(repo.files("別の所/verify"), ["別の所/verify/甲/derivation/material.md", "別の所/verify/甲/derivation/verification-report.md"])
        write_report(repo, pair)
        self.assertEqual(record(repo, "甲").code, 0)
        self.assertEqual(repo.files("別の所/verify"), [])

    def stopped_verify(self, repo, linked, *names, hashed=True):
        """`verify` が，リンク `linked`（根からの相対）を名指して，何も書かずに，終了コード 2 で止まる事を確かめる"""
        before = repo.hashes() if hashed else None
        run = repo.run("verify", *(names or ("甲",)), "--json")
        self.assertEqual(run.code, 2, run)
        self.assertIn(linked, run.json["reason"], run)
        if hashed:
            self.assertEqual(repo.hashes(), before)
        return run

    def test_手で消された作業の置き場の物は_graph_が一覧から外す(self):
        other = ready(self, "甲")
        pair = prepare(self, other, "甲")
        shutil.rmtree(str(other.path("sfk/out/verify")))
        self.assertEqual(other.run("check").code, 0)
        self.assertEqual(other.run("graph").code, 0)
        self.assertFalse([path for path in listed(other) if path.startswith("verify/")])
        # 同じ経路に利用者が置いた物は，もう道具の物ではない
        other.write(pair["report"], "利用者の物\n")
        self.assertEqual(other.run("graph").code, 0)
        self.assertEqual(other.read(pair["report"]), "利用者の物\n")
        self.assertFalse([path for path in listed(other) if path.startswith("verify/")])


if __name__ == "__main__":
    unittest.main()
