"""検証の資料の画像：貼られた画像のファイルの中身が，検証の資料の指紋に入る

一時のリポジトリで `python3 sfk verify <モジュール> --json` を打って，JSON の指紋と，書かれた検証の資料の
ファイルだけを見る．画像の経路が資料に載る事は `test_material.py` が見ている．ここでは，画像の中身と指紋を見る

ここの画像は，テストの為の短いバイトの並びで，本物の画像ではない（道具は，画像を開かずに，バイトのまま扱う）
"""
import os
import re
import unittest

from sample import module
from support import Repo
from verifying import prepare, record, under_modules, write_report

# 画像の中身．差し替えの前と後．SHA-256 は，道具を通さずに，`printf '\\x89PNG old' | shasum -a 256` で取った物
OLD, NEW = b"\x89PNG old", b"\x89PNG new"
OLD_SHA = "916a4348d4c1666f744911d6b3984b183c2543878e1ab608c6c162ae6086b4b4"
NEW_SHA = "c90543f3b7e2b7401943e22c662e8f99a45496dffe10baa3db77c6d4a8b284eb"


def fingerprint(case, repo, name):
    """`verify <モジュール> --json` を打って，検証の資料の指紋を返す"""
    return prepare(case, repo, name)["fingerprint"]


def image_lines(case, repo, name):
    """`verify <モジュール> --json` を打って，書かれた検証の資料の，画像の区分の箇条書きの行の一覧を返す"""
    text = repo.read(prepare(case, repo, name)["material"])
    (group,) = [part for part in re.split(r"(?m)^## ", text)[1:] if "画像" in part.splitlines()[0]]
    return [line for line in group.splitlines() if line.startswith("- ")]


def chain(repo):
    """丙 ← 乙 ← 甲（丙が乙を，乙が甲を前提に引く）．各々が，主張に，自分のフォルダの `fig.png` を貼る

    導出も文献も「なし」のモジュールは，どの方法の組からも外されて，検証の資料が作られない．
    ここのテストの対象のモジュールには，導出（`- 段`）を書く
    """
    for name, premises in (("甲", "なし"), ("乙", "- `甲`"), ("丙", "- `乙`")):
        repo.write("modules/{}/fig.png".format(name), OLD)
        module(repo, name, premises=premises, derivation="- 段", claim="{}の主張 ![図](fig.png)".format(name))


class 画像の中身で指紋が変わる(unittest.TestCase):
    def test_本文に貼った画像を_同じ経路のまま差し替えると_指紋が変わる(self):
        repo = Repo(self)
        repo.write("modules/甲/fig.png", OLD)
        module(repo, "甲", derivation="- 段", claim="主張 ![図](fig.png)")
        before = fingerprint(self, repo, "甲")
        repo.write("modules/甲/fig.png", NEW)
        self.assertNotEqual(fingerprint(self, repo, "甲"), before)

    def test_本文に貼った画像を_添付の節にも載せている時も_差し替えると_指紋が変わる(self):
        repo = Repo(self)
        repo.write("modules/甲/fig.png", OLD)
        module(repo, "甲", derivation="- 段 ![図](fig.png)", attachments="- 図 `fig.png`")
        before = fingerprint(self, repo, "甲")
        repo.write("modules/甲/fig.png", NEW)
        self.assertNotEqual(fingerprint(self, repo, "甲"), before)

    def test_対象の_どの節に貼った画像でも_書式に無い節に貼った画像でも_差し替えると_指紋が変わる(self):
        for part in ("summary", "premises", "derivation", "claim", "extra"):
            with self.subTest(part=part):
                repo = Repo(self)
                repo.write("modules/甲/fig.png", OLD)
                body = "## 備考\n![図](fig.png)\n" if part == "extra" else "- 文 ![図](fig.png)"
                module(repo, "甲", **dict({"derivation": "- 段"}, **{part: body}))
                before = fingerprint(self, repo, "甲")
                repo.write("modules/甲/fig.png", NEW)
                self.assertNotEqual(fingerprint(self, repo, "甲"), before)

    def test_直接の前提の主張と_その他の上流の主張に貼られた画像を差し替えると_指紋が変わる(self):
        for name in ("乙", "甲"):
            with self.subTest(upstream=name):
                repo = Repo(self)
                chain(repo)
                before = fingerprint(self, repo, "丙")
                repo.write("modules/{}/fig.png".format(name), NEW)
                self.assertNotEqual(fingerprint(self, repo, "丙"), before)

    def test_貼られた経路に_画像のファイルが足されると_指紋が変わる(self):
        # 貼った画像のファイルが無い事は検査の誤りで，`verify` は，誤りの在るモジュールの組を外す（指紋が出ない）．
        # 上流のモジュールの誤りでは，対象の組は外されないので，直接の前提の主張に貼られた画像で見る
        repo = Repo(self)
        module(repo, "乙", claim="主張 ![図](fig.png)")
        module(repo, "甲", premises="- `乙`", derivation="- 段")
        before = fingerprint(self, repo, "甲")
        repo.write("modules/乙/fig.png", OLD)
        self.assertNotEqual(fingerprint(self, repo, "甲"), before)

    def test_貼られた画像のファイルが消えると_指紋が変わる(self):
        # 上流の主張に貼られた画像（上のテストと同じ訳で，上流の側で見る）
        repo = Repo(self)
        repo.write("modules/乙/fig.png", OLD)
        module(repo, "乙", claim="主張 ![図](fig.png)")
        module(repo, "甲", premises="- `乙`", derivation="- 段")
        before = fingerprint(self, repo, "甲")
        repo.path("modules/乙/fig.png").unlink()
        self.assertNotEqual(fingerprint(self, repo, "甲"), before)
        # 対象に貼られた画像：`verify` の後に消すと，`record` は，今の検証の資料を作り直して比べ，
        # 資料が変わった事を言って止まる
        repo = Repo(self)
        repo.write("modules/甲/fig.png", OLD)
        module(repo, "甲", derivation="- 段", claim="主張 ![図](fig.png)")
        pair = prepare(self, repo, "甲")
        write_report(repo, pair)
        repo.path("modules/甲/fig.png").unlink()
        run = record(repo, "甲", pair["method"])
        self.assertEqual((run.code, run.json["problem"]), (2, "subject-mismatch"), run)

    def test_画像は_バイトのまま比べる_改行の符号や末尾の空白だけの違いでも_指紋が変わる(self):
        # 文字の節では，これらの違いは整えられて，指紋が変わらない．画像の中身は，整えない
        for other in (b"<svg>\r\n</svg>\r\n", b"<svg>  \n</svg>\n", b"<svg>\n</svg>\n\n", b"<svg>\n</svg>"):
            with self.subTest(other=other):
                repo = Repo(self)
                repo.write("modules/甲/fig.svg", b"<svg>\n</svg>\n")
                module(repo, "甲", derivation="- 段", claim="主張 ![図](fig.svg)")
                before = fingerprint(self, repo, "甲")
                repo.write("modules/甲/fig.svg", other)
                self.assertNotEqual(fingerprint(self, repo, "甲"), before)

    def test_2_つの画像の中身を入れ替えると_指紋が変わる(self):
        repo = Repo(self)
        repo.write("modules/甲/a.png", OLD)
        repo.write("modules/甲/b.png", NEW)
        module(repo, "甲", derivation="- 段", claim="主張 ![図](a.png) ![図](b.png)")
        before = fingerprint(self, repo, "甲")
        repo.write("modules/甲/a.png", NEW)
        repo.write("modules/甲/b.png", OLD)
        self.assertNotEqual(fingerprint(self, repo, "甲"), before)

    def test_同じ中身の画像が_対象の側に在るか_上流の側に在るかで_指紋が違う(self):
        # 対象も，直接の前提も，主張に `fig.png` を貼っている．2 つのファイルの中身を，対象の側と上流の側とで
        # 取り替える（片方のフォルダにだけ置くと，ファイルの無い側が検査の誤りになり，対象の組が外され得る）
        def made(target, upstream):
            repo = Repo(self)
            module(repo, "乙", claim="主張 ![図](fig.png)")
            module(repo, "甲", premises="- `乙`", derivation="- 段", claim="主張 ![図](fig.png)")
            repo.write("modules/甲/fig.png", target)
            repo.write("modules/乙/fig.png", upstream)
            return fingerprint(self, repo, "甲")

        self.assertNotEqual(made(OLD, NEW), made(NEW, OLD))


class 画像の中身が同じなら指紋は同じ(unittest.TestCase):
    def test_打ち直しても_ファイルを同じ中身で書き直しても_同じ指紋になる(self):
        repo = Repo(self)
        chain(repo)
        before = fingerprint(self, repo, "丙")
        self.assertEqual(fingerprint(self, repo, "丙"), before)
        for name in ("甲", "乙", "丙"):
            file = repo.path("modules/{}/fig.png".format(name))
            file.unlink()
            file.write_bytes(OLD)
            # 更新の時刻は，指紋に入らない
            os.utime(str(file), (0, 0))
        self.assertEqual(fingerprint(self, repo, "丙"), before)

    def test_別のリポジトリでも_モジュールの根の置き場が違っても_同じ指紋になる(self):
        first, second = Repo(self), Repo(self)
        chain(first)
        second.write("sfk.toml", 'modules = "notes/mods"\n')
        for name in ("甲", "乙", "丙"):
            for file in ("{}.md".format(name), "fig.png"):
                source = first.path("modules/{}/{}".format(name, file))
                second.write("notes/mods/{}/{}".format(name, file), source.read_bytes())
        self.assertEqual(fingerprint(self, second, "丙"), fingerprint(self, first, "丙"))

    def test_同じ中身なら_モジュール名が違っても_同じ指紋になる(self):
        repo = Repo(self)
        for name in ("甲", "乙"):
            repo.write("modules/{}/fig.png".format(name), OLD)
            module(repo, name, derivation="- 段", claim="主張 ![図](fig.png)")
        self.assertEqual(fingerprint(self, repo, "甲"), fingerprint(self, repo, "乙"))


class 資料に載らない画像では指紋は変わらない(unittest.TestCase):
    def test_本文に貼っていない_添付の画像を差し替えても_足しても_消しても_指紋は変わらない(self):
        repo = Repo(self)
        repo.write("modules/甲/fig.png", OLD)
        repo.write("modules/甲/other.png", OLD)
        module(repo, "甲", derivation="- 段", claim="主張 ![図](fig.png)", attachments="- 図 `fig.png` `other.png`")
        before = fingerprint(self, repo, "甲")
        repo.write("modules/甲/other.png", NEW)
        self.assertEqual(fingerprint(self, repo, "甲"), before)
        repo.write("modules/甲/more.png", NEW)
        self.assertEqual(fingerprint(self, repo, "甲"), before)
        # 消す時は，添付の節の行からも除く（載せたままファイルを消すと，検査の誤りになり，組が外される）
        repo.path("modules/甲/other.png").unlink()
        module(repo, "甲", derivation="- 段", claim="主張 ![図](fig.png)", attachments="- 図 `fig.png`")
        self.assertEqual(fingerprint(self, repo, "甲"), before)

    def test_上流の_主張の他の節に貼られた画像を差し替えても_指紋は変わらない(self):
        repo = Repo(self)
        repo.write("modules/乙/hidden.png", OLD)
        module(repo, "乙", derivation="- 段 ![図](hidden.png)", extra="## 備考\n![図](hidden.png)\n")
        module(repo, "甲", premises="- `乙`", derivation="- 段")
        before = fingerprint(self, repo, "甲")
        repo.write("modules/乙/hidden.png", NEW)
        self.assertEqual(fingerprint(self, repo, "甲"), before)

    def test_上流でないモジュールの画像を差し替えても_指紋は変わらない(self):
        repo = Repo(self)
        chain(repo)
        before = fingerprint(self, repo, "乙")
        repo.write("modules/丙/fig.png", NEW)
        self.assertEqual(fingerprint(self, repo, "乙"), before)

    def test_コードの中の記法の画像と_リポジトリの外の画像を差し替えても_指紋は変わらない(self):
        repo = Repo(self)
        outside = repo.root.parent / "outside.png"  # 一時フォルダの中で，リポジトリの根の 1 つ上
        outside.write_bytes(OLD)
        repo.write("modules/甲/code.png", OLD)
        claim = "主張 `![図](code.png)` ![図](../../../outside.png) ![図]({})".format(outside)
        module(repo, "甲", derivation="- 段", claim=claim)
        before = fingerprint(self, repo, "甲")
        self.assertEqual(image_lines(self, repo, "甲"), [])
        repo.write("modules/甲/code.png", NEW)
        outside.write_bytes(NEW)
        self.assertEqual(fingerprint(self, repo, "甲"), before)


class 指紋の作り方(unittest.TestCase):
    """画像は，貼っている部分の直ぐ後ろに，（`image`，書かれた経路，中身の SHA-256）の部分として入る

    ここの指紋の値は，道具を通さずに作った物である（`test_material.py` の同じ名前の組と同じ作り方）：
    文字列を手で組み立て，`printf '%s' '…' | shasum -a 256` の先頭の 16 桁を取った．画像の SHA-256 も，
    `shasum` で取った（上の `OLD_SHA` `NEW_SHA`）．道具の版が変わっても，これらの値は変わってはならない
    """

    def test_画像の部分は_貼っている節の直ぐ後ろ_次の節の手前に入る(self):
        repo = Repo(self)
        repo.write("modules/甲/fig.png", OLD)
        module(repo, "甲", derivation="- 段", claim="主張 ![図](fig.png)")
        # 対象の 6 つの節（属性「- 結果」，要約・前提「なし」，導出「- 段」，主張「主張 ![図](fig.png)」，文献「なし」）を，
        # 符号・題・中身の順に，改行 3 つで繋ぐ．主張の中身と，文献の符号の間に，次の 3 つが入る
        #   image，fig.png，OLD_SHA
        self.assertEqual(fingerprint(self, repo, "甲"), "167a0691fd694462")

    def test_全ての区分に画像が在る時は_各々の部分の後ろに_書かれた順に入る_別の部分に貼った同じ画像は_各々に入る(self):
        repo = Repo(self)
        repo.write("refs.bib", "@misc{k,\n  title = {T},\n}\n")
        repo.write("sfk.toml", 'bib = "refs.bib"\n')
        for path, content in (
            ("modules/丙/a.png", OLD), ("modules/丙/sub/c.png", NEW), ("modules/乙/b.png", NEW),
            ("modules/甲/b.png", OLD), ("modules/甲/a.png", NEW),
        ):
            repo.write(path, content)
        module(repo, "甲", claim="甲の主張 ![図](b.png) ![図](a.png)")
        module(repo, "乙", premises="- `甲`", claim="乙の主張 ![図](b.png)")
        module(
            repo, "丙", summary="要約", premises="- `乙`", derivation="- 段 ![図](a.png)",
            claim="丙の主張 ![図](a.png)", references="- k", extra="## 備考\n注 ![図](sub/c.png)\n",
        )
        # 次を，改行 3 つで繋いだ物（1 行が 1 つの部分で，符号・題・中身）
        #   target，属性，- 結果
        #   target，要約，要約
        #   target，前提，- `乙`
        #   target，導出，- 段 ![図](a.png)
        #   image，a.png，OLD_SHA
        #   target，主張，丙の主張 ![図](a.png)
        #   image，a.png，OLD_SHA
        #   target，文献，- k
        #   extra，備考，注 ![図](sub/c.png)
        #   image，sub/c.png，NEW_SHA
        #   direct，乙，乙の主張 ![図](b.png)
        #   image，b.png，NEW_SHA
        #   upstream，甲，甲の主張 ![図](b.png) ![図](a.png)
        #   image，b.png，OLD_SHA
        #   image，a.png，NEW_SHA
        #   bib，k，'@misc{k,\n  title = {T},\n}'
        self.assertEqual(fingerprint(self, repo, "丙"), "47ab9c4aaa397286")

    def test_同じ節に_同じ経路を何度貼っても_指紋は_1_度貼った時と同じ画像の部分を持つ(self):
        # 主張の文が違うので，指紋そのものは比べられない．2 度貼った主張の指紋を，手で作った値と比べる：
        # 上の 1 つ目のテストの並びで，主張の中身だけを「主張 ![図](fig.png) ![再掲](fig.png)」にした物
        # （image の部分は 1 つのまま）
        repo = Repo(self)
        repo.write("modules/甲/fig.png", OLD)
        module(repo, "甲", derivation="- 段", claim="主張 ![図](fig.png) ![再掲](fig.png)")
        self.assertEqual(fingerprint(self, repo, "甲"), "9f8d9d33437d4c93")


class 資料に書かれる事(unittest.TestCase):
    def test_画像の行に_経路と共に_ファイルの中身の_SHA_256_が書かれる(self):
        repo = Repo(self)
        chain(repo)
        repo.write("modules/乙/fig.png", NEW)
        lines = image_lines(self, repo, "丙")
        self.assertEqual(len(lines), 3, lines)
        for name, sha, line in zip(("丙", "乙", "甲"), (OLD_SHA, NEW_SHA, OLD_SHA), lines):
            self.assertIn("`modules/{}/fig.png`".format(name), line)
            self.assertIn("`{}`".format(sha), line)

    def test_画像を差し替えると_資料の行の_SHA_256_も変わる_資料のファイルと指紋が_共に変わる(self):
        repo = Repo(self)
        repo.write("modules/甲/fig.png", OLD)
        module(repo, "甲", derivation="- 段", claim="主張 ![図](fig.png)")
        first = prepare(self, repo, "甲")
        before = repo.read(first["material"])
        repo.write("modules/甲/fig.png", NEW)
        second = prepare(self, repo, "甲")
        after = repo.read(second["material"])
        self.assertNotEqual(second["fingerprint"], first["fingerprint"])
        self.assertEqual(after, before.replace(OLD_SHA, NEW_SHA))
        self.assertNotEqual(after, before)


class 記録の前の差し替え(unittest.TestCase):
    def test_verify_の後に画像を差し替えると_record_は記録せずに止まる(self):
        repo = Repo(self)
        repo.write("modules/甲/fig.png", OLD)
        module(repo, "甲", derivation="- 段 ![図](fig.png)", attachments="- 図 `fig.png`")
        write_report(repo, prepare(self, repo, "甲"))
        repo.write("modules/甲/fig.png", NEW)
        before = under_modules(repo)
        run = record(repo, "甲")
        self.assertEqual(run.code, 2, run)
        self.assertIn("verify", run.stderr + run.stdout)
        self.assertEqual(under_modules(repo), before)

    def test_verify_の後に画像を差し替えていなければ_record_は記録する(self):
        repo = Repo(self)
        repo.write("modules/甲/fig.png", OLD)
        module(repo, "甲", derivation="- 段 ![図](fig.png)", attachments="- 図 `fig.png`")
        write_report(repo, prepare(self, repo, "甲"))
        run = record(repo, "甲")
        self.assertEqual(run.code, 0, run)


class 読めない画像(unittest.TestCase):
    @unittest.skipIf(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0), "読めないファイルを作れない")
    def test_貼られた画像を読めない時は_指紋を作らずに_理由を言って止まる(self):
        repo = Repo(self)
        file = repo.write("modules/甲/fig.png", OLD)
        module(repo, "甲", derivation="- 段", claim="主張 ![図](fig.png)")
        os.chmod(str(file), 0)
        self.addCleanup(os.chmod, str(file), 0o600)
        run = repo.run("verify", "甲", "--json")
        self.assertEqual(run.code, 2, run)
        self.assertIn("modules/甲/fig.png", run.stderr + run.stdout)
        self.assertNotIn("Traceback", run.stderr)
        self.assertNotIn(str(repo.root), run.stderr + run.stdout)


if __name__ == "__main__":
    unittest.main()
