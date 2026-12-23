"""検証の印：検証の行の任意の欄（日付と印），`stamp` の表示，印の作り方，食い違う行の扱い

一時のリポジトリに小さなモジュールを書いて，`python3 sfk stamp --json` と
`python3 sfk check --json` を打ち，表示された印と，検証の行を読んだ結果（`verification`）と，
確度と，検査の結果の符号を見る．検証者の名前は，仮の名（甲野，乙川，丙田）である
"""
import unittest

from sample import found, module, results
from support import Repo

LOW = "未検証"
MIDDLE = "数値実験"
HIGH = "手計算・文献との一致確認"
NA = "対象外"

STALE = "verification-stale"


def check(repo):
    return repo.run("check", "--json")


def by_name(run):
    return {m["name"]: m for m in run.json["modules"]}


def confidence(run, name="甲"):
    return by_name(run)[name]["confidence"]


def rows(run, kind="author", name="甲"):
    return by_name(run)[name]["verification"][kind]


class 任意の欄(unittest.TestCase):
    """行の末尾から，日付と検証の印を取り，残りを方法とする"""

    def fields(self, line):
        repo = Repo(self)
        module(repo, "甲", author=line)
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        (row,) = rows(run)
        return row["who"], row["method"], row["date"], row["stamp"]

    def test_日付と印を_末尾から取る(self):
        self.assertEqual(
            self.fields("- 甲野, 手計算, 2026-12-18, @a1b2c3d4"),
            ("甲野", "手計算", "2026-12-18", "@a1b2c3d4"),
        )

    def test_日付だけ_印だけでもよい(self):
        self.assertEqual(self.fields("- 甲野, 手計算, 2026-12-18"), ("甲野", "手計算", "2026-12-18", None))
        self.assertEqual(self.fields("- 甲野, 手計算, @a1b2c3d4"), ("甲野", "手計算", None, "@a1b2c3d4"))

    def test_印が先で_日付が後でもよい(self):
        self.assertEqual(
            self.fields("- 甲野, 手計算, @a1b2c3d4, 2026-12-18"),
            ("甲野", "手計算", "2026-12-18", "@a1b2c3d4"),
        )

    def test_方法の中にカンマが在る行も読める(self):
        self.assertEqual(
            self.fields("- 甲野, 式 (1), (2) を手計算, 数値実験でも確認, 2026-12-18, @a1b2c3d4"),
            ("甲野", "式 (1), (2) を手計算, 数値実験でも確認", "2026-12-18", "@a1b2c3d4"),
        )

    def test_区切りは全角でもよく_前後の空白は読まない(self):
        self.assertEqual(
            self.fields("- 甲野，手計算，2026-12-18 ，  @a1b2c3d4  "),
            ("甲野", "手計算", "2026-12-18", "@a1b2c3d4"),
        )

    def test_字下げした続きの行に書いた欄も取る(self):
        self.assertEqual(
            self.fields("- 甲野, 手計算,\n  2026-12-18, @a1b2c3d4"),
            ("甲野", "手計算", "2026-12-18", "@a1b2c3d4"),
        )

    def test_任意の欄の無い行は_今まで通りに読める(self):
        self.assertEqual(self.fields("- 甲野, 手計算"), ("甲野", "手計算", None, None))
        self.assertEqual(self.fields("- 甲野, 手計算, 数値実験"), ("甲野", "手計算, 数値実験", None, None))

    def test_形に合わない欄は_方法の一部として読む(self):
        # 桁の足りない日付，16 進でない印，8 桁でない印
        for tail in ("2026-12-8", "@a1b2c3dg", "@a1b2c3d", "@a1b2c3d4e", "a1b2c3d4"):
            with self.subTest(tail=tail):
                self.assertEqual(self.fields("- 甲野, 手計算, " + tail), ("甲野", "手計算, " + tail, None, None))

    def test_末尾でない所の日付と印は_方法の一部として読む(self):
        self.assertEqual(
            self.fields("- 甲野, 2026-12-18, @a1b2c3d4, 手計算"),
            ("甲野", "2026-12-18, @a1b2c3d4, 手計算", None, None),
        )

    def test_同じ形の欄が_2_つ在る時は_末尾の物だけを取る(self):
        self.assertEqual(
            self.fields("- 甲野, 手計算, 2026-12-01, 2026-12-18"),
            ("甲野", "手計算, 2026-12-01", "2026-12-18", None),
        )

    def test_印の英字は_大文字で書いても同じに読む(self):
        self.assertEqual(self.fields("- 甲野, 手計算, @A1B2C3D4"), ("甲野", "手計算", None, "@a1b2c3d4"))

    def test_方法の段は_任意の欄を除いた方法から当てる(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 数値実験, 2026-12-18", third="- 乙川, 対象外, 2026-12-18")
        run = check(repo)
        self.assertEqual(run.json["results"], [], run)
        self.assertEqual(confidence(run), {"author": MIDDLE, "third": NA}, run)
        self.assertTrue(rows(run, "third")[0]["not_applicable"], run)

    def test_任意の欄だけで_方法の無い行は_方法が無いと警告して読まない(self):
        repo = Repo(self)
        module(repo, "甲", author="- 甲野, 2026-12-18, @a1b2c3d4", third="- @a1b2c3d4")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(results(run, "warning"), ["verification-no-method"] * 2, run)
        self.assertEqual(rows(run) + rows(run, "third"), [], run)


def stamps(repo, *names):
    """`stamp --json` が表示した印：モジュール名 → 印"""
    run = repo.run("stamp", "--json", *names)
    if run.code != 0:
        raise AssertionError(str(run))
    return {entry["module"]: entry["stamp"] for entry in run.json["stamps"]}


def stamp(repo, name="甲"):
    return stamps(repo, name)[name]


class 印の表示(unittest.TestCase):
    """`stamp` は，今の検証の印を表示する．何も書かない"""

    def repo(self):
        repo = Repo(self)
        module(repo, "甲")
        module(repo, "乙", premises="- `甲`", claim="乙の主張")
        module(repo, "丙", premises="- `乙`", claim="丙の主張")
        return repo

    def test_名前が無ければ_全てのモジュールの印を_名前の順に出す(self):
        repo = self.repo()
        run = repo.run("stamp", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((run.json["command"], run.json["ok"]), ("stamp", True), run)
        self.assertEqual([entry["module"] for entry in run.json["stamps"]], ["丙", "乙", "甲"], run)
        self.assertEqual(
            [entry["file"] for entry in run.json["stamps"]],
            ["modules/丙/丙.md", "modules/乙/乙.md", "modules/甲/甲.md"],
            run,
        )
        for entry in run.json["stamps"]:
            self.assertRegex(entry["stamp"], r"^@[0-9a-f]{8}$")
        # 中身の違うモジュールは，印が違う
        self.assertEqual(len({entry["stamp"] for entry in run.json["stamps"]}), 3, run)

    def test_名指したモジュールの印だけを_名指した順に出す(self):
        repo = self.repo()
        every = stamps(repo)
        run = repo.run("stamp", "甲", "丙", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(
            [(entry["module"], entry["stamp"]) for entry in run.json["stamps"]],
            [("甲", every["甲"]), ("丙", every["丙"])],
            run,
        )

    def test_人向けの表示は_1_行がモジュール名と印(self):
        repo = self.repo()
        every = stamps(repo)
        run = repo.run("stamp")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(
            [line.split() for line in run.stdout.splitlines()],
            [[name, every[name]] for name in ("丙", "乙", "甲")],
            run,
        )
        run = repo.run("stamp", "乙")
        self.assertEqual(run.stdout.split(), ["乙", every["乙"]], run)

    def test_無いモジュール名は_終了コード_2(self):
        repo = self.repo()
        run = repo.run("stamp", "甲", "丁", "--json")
        self.assertEqual(run.code, 2, run)
        self.assertFalse(run.json["ok"], run)
        self.assertIn("丁", run.json["reason"], run)
        self.assertEqual(run.json["unknown"], ["丁"], run)
        self.assertNotIn("stamps", run.json, run)
        run = repo.run("stamp", "丁")
        self.assertEqual((run.code, run.stdout), (2, ""), run)
        self.assertIn("丁", run.stderr, run)

    def test_モジュールの根が無い時は_終了コード_2(self):
        repo = Repo(self)
        run = repo.run("stamp", "--json")
        self.assertEqual(run.code, 2, run)
        self.assertIn("modules", run.json["reason"], run)

    def test_モジュールが_1_つも無い時は_空の一覧で_終了コード_0(self):
        repo = Repo(self)
        repo.path("modules").mkdir()
        run = repo.run("stamp", "--json")
        self.assertEqual((run.code, run.json["stamps"]), (0, []), run)
        run = repo.run("stamp")
        self.assertEqual(run.code, 0, run)
        self.assertNotIn("@", run.stdout, run)

    def test_検査の誤りが在るモジュールの印も出す(self):
        repo = Repo(self)
        module(repo, "甲", premises="- `無い`", claim=None)
        run = repo.run("stamp", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertRegex(run.json["stamps"][0]["stamp"], r"^@[0-9a-f]{8}$")

    def test_設定のモジュールの根と接頭辞に従う(self):
        repo = Repo(self)
        repo.write(
            "sfk.toml",
            'modules = "notes"\n[[attribute]]\nname = "結果"\ncolor = "#111111"\nprefix = "res"\n',
        )
        module(repo, "甲", root="notes", folder="res_甲")
        run = repo.run("stamp", "甲", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(
            [(entry["module"], entry["file"]) for entry in run.json["stamps"]], [("甲", "notes/res_甲/甲.md")], run
        )

    def test_何も書かない(self):
        repo = self.repo()
        module(repo, "丁", author="- 甲野, 手計算, 2026-12-18, @00000000")
        before = repo.hashes()
        for args in ((), ("--json",), ("甲",), ("丁", "--json"), ("無い",)):
            repo.run("stamp", *args)
        self.assertEqual(repo.hashes(), before)

    def test_help_が_印の写し方と_JSON_の欄を言う(self):
        repo = Repo(self)
        run = repo.run("stamp", "--help")
        self.assertEqual(run.code, 0, run)
        for word in ("@", "stamps", "module", "file", "stamp", "unknown"):
            self.assertIn(word, run.stdout)


class 印の作り方(unittest.TestCase):
    """検証の印は，検証用の束（前提の節，主張の節，前提が参照する各モジュールの名前と主張の節）から作る

    ここの印の値は，道具を通さずに作った物である：検証用の束の文字列を手で組み立て，
    `printf '…' | shasum -a 256` の先頭の 8 桁を取った．道具の版が変わっても，この値は変わってはならない
    （利用者が検証の行に写した印が，道具の更新で一斉に食い違う事になる）
    """

    def test_参照の無いモジュールの印は_前提の節と主張の節から決まる(self):
        repo = Repo(self)
        module(repo, "甲")  # 前提は「なし」，主張は「主張の文」
        # printf 'なし\n\n\n主張の文' | shasum -a 256
        self.assertEqual(stamp(repo), "@b7e262fe")

    def test_参照先は_名前の順に_1_度ずつ_名前と主張の節を足す(self):
        repo = Repo(self)
        premises = "- `乙`\n- `丙`\n- 地の文の前提\n- `丙`\n- `無い`\n- `甲`"
        module(repo, "甲", premises=premises, claim="x は $1$ に近づく")
        module(repo, "乙", claim="乙の主張")
        module(repo, "丙", claim="丙の\n\n主張")
        # 参照先は，前提に書かれた順（乙，丙）でなく，名前の文字の番号の順（丙 U+4E19，乙 U+4E59）．
        # 2 度目の 丙，無いモジュール，自分自身は飛ばす．束は，前提の節，主張の節，「丙」，丙の主張の節，
        # 「乙」，乙の主張の節 を，改行 3 つで繋いだ物
        self.assertEqual(stamp(repo), "@8a8e4443")

    def test_前提の節も主張の節も無い時は_空の節として作る(self):
        repo = Repo(self)
        module(repo, "甲", premises=None, claim=None)
        # printf '\n\n\n' | shasum -a 256
        self.assertEqual(stamp(repo), "@6a3cf519")

    def test_同じ中身なら_別のリポジトリで打っても_何度打っても_同じ印になる(self):
        first, second = Repo(self), Repo(self)
        for repo in (first, second):
            module(repo, "甲", premises="- `乙`\n- 地の文", claim="主張 $x^2$")
            module(repo, "乙", claim="乙の主張")
        self.assertEqual(stamps(first), stamps(second))
        self.assertEqual(stamps(first), stamps(first))

    def test_モジュール名が違っても_検証用の束が同じなら_同じ印になる(self):
        repo = Repo(self)
        module(repo, "甲")
        module(repo, "乙")
        self.assertEqual(stamp(repo, "甲"), stamp(repo, "乙"))


PREMISES = "- `乙`\n- 系は $N$ 個の成分を持つ\n\n地の文の段落"
CLAIM = "次が成り立つ\n\n$$\nx_{n+1} = r x_n (1 - x_n)\n$$\n\n- 場合 1\n- 場合 2"
UPSTREAM = "乙の主張\n\n2 つ目の段落"


class 印が変わらない違い(unittest.TestCase):
    """空白や空行だけの違いと，検証用の束の外の違いでは，印は変わらない"""

    def base(self, repo):
        module(repo, "甲", premises=PREMISES, claim=CLAIM)
        module(repo, "乙", claim=UPSTREAM)
        return stamp(repo)

    def same(self, **changed):
        """`changed`（モジュール名 → 書き直す時の引数）で書き直しても，甲の印が変わらない事を確かめる"""
        repo = Repo(self)
        before = self.base(repo)
        parts = {"甲": dict(premises=PREMISES, claim=CLAIM), "乙": dict(claim=UPSTREAM)}
        for name, args in changed.items():
            parts[name].update(args)
            module(repo, name, **parts[name])
        self.assertEqual(stamp(repo), before)

    def test_行末の空白(self):
        self.same(
            甲=dict(
                premises=PREMISES.replace("\n", "  \n") + " \t",
                claim=CLAIM.replace("\n", "\u3000\n"),  # 全角の空白
            ),
            乙=dict(claim=UPSTREAM.replace("\n", " \n")),
        )

    def test_続く空行の数と_節の前後の空行(self):
        self.same(
            甲=dict(
                premises="\n\n" + PREMISES.replace("\n\n", "\n\n\n\n") + "\n\n\n",
                claim="\n" + CLAIM.replace("\n\n", "\n \n\t\n") + "\n\n",
            ),
            乙=dict(claim="\n\n" + UPSTREAM.replace("\n\n", "\n\n\n") + "\n"),
        )

    def test_改行の符号(self):
        repo = Repo(self)
        before = self.base(repo)
        for name in ("甲", "乙"):
            path = "modules/{0}/{0}.md".format(name)
            text = repo.read(path)
            self.assertNotIn("\r", text)
            repo.write(path, text.replace("\n", "\r\n"))
        self.assertEqual(stamp(repo), before)

    def test_同じ文字の別の表し方(self):
        # 「が」を，1 文字（U+304C）で書いても，「か」と濁点（U+3099）の 2 文字で書いても同じ
        repo = Repo(self)
        module(repo, "甲", premises="- 仮定が在る", claim="主張が成り立つ")
        before = stamp(repo)
        module(repo, "甲", premises="- 仮定か\u3099在る", claim="主張か\u3099成り立つ")
        self.assertEqual(stamp(repo), before)

    def test_導出の節(self):
        self.same(甲=dict(derivation="導出を書き直した\n\n$$a = b$$"))

    def test_要約と属性と検証の節(self):
        self.same(甲=dict(summary="要約を足した", attribute="- 定義", author="- 甲野, 手計算", third="- 乙川, 数値実験"))

    def test_添付と文献と_書式に無い節(self):
        repo = Repo(self)
        before = self.base(repo)
        repo.write("modules/甲/図.png", b"\x89PNG")
        module(
            repo,
            "甲",
            premises=PREMISES,
            claim=CLAIM,
            attachments="- 図 `図.png`",
            references="- key2026",
            extra="## 備考\n後で直す\n",
        )
        self.assertEqual(stamp(repo), before)
        repo.write("modules/甲/図.png", b"\x89PNG2")
        self.assertEqual(stamp(repo), before)

    def test_参照先の_主張の他の節(self):
        self.same(乙=dict(premises="- 乙の前提を足した", derivation="乙の導出", summary="乙の要約", author="- 甲野, 手計算"))

    def test_参照していないモジュール(self):
        repo = Repo(self)
        before = self.base(repo)
        module(repo, "丙", premises="- `甲`", claim="丙の主張")
        self.assertEqual(stamp(repo), before)

    def test_フォルダ名の接頭辞(self):
        # モジュール名が同じなら，フォルダ名に接頭辞を付けても同じ
        repo = Repo(self)
        before = self.base(repo)
        prefixed = Repo(self)
        prefixed.write("sfk.toml", '[[attribute]]\nname = "結果"\ncolor = "#111111"\nprefix = "res"\n')
        module(prefixed, "甲", folder="res_甲", premises=PREMISES, claim=CLAIM)
        module(prefixed, "乙", folder="res_乙", claim=UPSTREAM)
        self.assertEqual(stamp(prefixed), before)


class 印が変わる違い(unittest.TestCase):
    """前提の節，主張の節，参照先の主張の節のどれかが変わると，印が変わる"""

    def changed(self, **parts):
        """（書き直す前の甲の印，`parts`（モジュール名 → 引数）で書き直した後の甲の印）"""
        repo = Repo(self)
        base = {"甲": dict(premises=PREMISES, claim=CLAIM), "乙": dict(claim=UPSTREAM)}
        for name, args in base.items():
            module(repo, name, **args)
        before = stamp(repo)
        for name, args in parts.items():
            base.setdefault(name, {}).update(args)
            module(repo, name, **base[name])
        return before, stamp(repo)

    def test_前提の地の文(self):
        self.assertNotEqual(*self.changed(甲=dict(premises=PREMISES.replace("$N$ 個", "$M$ 個"))))

    def test_前提の_箇条書きの外の文(self):
        self.assertNotEqual(*self.changed(甲=dict(premises=PREMISES.replace("地の文の段落", "地の文の段落．但し書き"))))

    def test_主張(self):
        self.assertNotEqual(*self.changed(甲=dict(claim=CLAIM.replace("1 - x_n", "1 + x_n"))))

    def test_参照先の主張(self):
        self.assertNotEqual(*self.changed(乙=dict(claim=UPSTREAM.replace("2 つ目", "3 つ目"))))

    def test_参照を足す(self):
        before, after = self.changed(丙=dict(claim="丙の主張"), 甲=dict(premises=PREMISES + "\n- `丙`"))
        self.assertNotEqual(before, after)

    def test_行頭と行の途中の空白(self):
        self.assertNotEqual(*self.changed(甲=dict(claim=CLAIM.replace("- 場合 2", "  - 場合 2"))))
        self.assertNotEqual(*self.changed(甲=dict(claim=CLAIM.replace("場合 1", "場合  1"))))

    def test_空行の有無(self):
        # 空行は段落を分けるので，在るか無いかは，中身の違いとして扱う
        self.assertNotEqual(*self.changed(甲=dict(claim=CLAIM.replace("次が成り立つ\n\n", "次が成り立つ\n"))))

    def test_全角と半角の違い(self):
        self.assertNotEqual(*self.changed(甲=dict(claim=CLAIM.replace("1", "１"))))


class 参照先が無い時(unittest.TestCase):
    def test_参照先が無い参照は飛ばして作り_参照先が出来ると印が変わる(self):
        repo = Repo(self)
        module(repo, "甲", premises="- `乙`", claim="甲の主張")
        # 乙が無い間は，前提の節と主張の節だけから作る：printf -- '- `乙`\n\n\n甲の主張' | shasum -a 256
        self.assertEqual(stamp(repo), "@69eff78f")
        module(repo, "乙", claim="乙の主張")
        self.assertNotEqual(stamp(repo), "@69eff78f")

    def test_箇条書きの外に書いた名前は_参照でない(self):
        repo = Repo(self)
        module(repo, "甲", premises="`乙` を使う", claim="甲の主張")
        module(repo, "乙", claim="乙の主張")
        before = stamp(repo)
        module(repo, "乙", claim="乙の主張を変えた")
        self.assertEqual(stamp(repo), before)


def stamped(repo, name, kind="author", method="手計算", who="甲野", **parts):
    """モジュールを書き，今の印を添えた検証の行を足して，書き直す．添えた印を返す"""
    module(repo, name, **parts)
    now = stamp(repo, name)
    parts[kind] = "- {}, {}, 2026-12-18, {}".format(who, method, now)
    module(repo, name, **parts)
    return now


class 印の食い違い(unittest.TestCase):
    """印が今の内容と食い違う行は，確度に数えず，警告を出す"""

    def test_印が今の内容と合う行は_数える(self):
        repo = Repo(self)
        now = stamped(repo, "甲", premises="- 地の文の前提", claim="甲の主張")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["results"], [], run)
        self.assertEqual(
            rows(run),
            [
                {
                    "who": "甲野",
                    "method": "手計算",
                    "level": HIGH,
                    "not_applicable": False,
                    "counted": True,
                    "date": "2026-12-18",
                    "stamp": now,
                    "stale": False,
                    "files": [],
                }
            ],
            run,
        )
        self.assertEqual(confidence(run), {"author": HIGH, "third": LOW}, run)

    def test_検証の行を足しても_印は合ったまま(self):
        # 検証の節は検証用の束の外なので，印を写す事で印が変わる事は無い
        repo = Repo(self)
        now = stamped(repo, "甲")
        self.assertEqual(stamp(repo), now)

    def test_主張を変えると_印の在る行は食い違い_確度に数えない(self):
        repo = Repo(self)
        old = stamped(repo, "甲", claim="甲の主張")
        module(repo, "甲", claim="甲の主張を変えた", author="- 甲野, 手計算, 2026-12-18, " + old)
        run = check(repo)
        self.assertEqual(run.code, 0, run)  # 警告であって，誤りではない
        self.assertEqual(results(run, "warning"), [STALE], run)
        self.assertEqual(results(run, "error") + results(run, "info"), [], run)
        (row,) = rows(run)
        self.assertEqual((row["stale"], row["counted"], row["stamp"]), (True, False, old), run)
        # 読めた段は，行に残る．確度には数えない
        self.assertEqual(row["level"], HIGH, run)
        self.assertEqual(confidence(run), {"author": LOW, "third": LOW}, run)

    def test_警告の文が_どの行かと_今の印と_直し方を言う(self):
        repo = Repo(self)
        old = stamped(repo, "甲", kind="third", who="乙川", claim="甲の主張")
        module(repo, "甲", claim="甲の主張を変えた", third="- 乙川, 手計算, 2026-12-18, " + old)
        run = check(repo)
        (warning,) = found(run, STALE)
        self.assertEqual((warning["module"], warning["file"]), ("甲", "modules/甲/甲.md"), run)
        for word in ("第三者検証", "乙川", old, stamp(repo), "stamp"):
            self.assertIn(word, warning["text"], run)
        # 人向けの要約と，検査結果の文書にも出る
        human = repo.run("check")
        self.assertIn(STALE, human.stdout, human)
        self.assertIn(STALE, repo.read("sfk/out/check.md"))

    def test_前提を変えても_食い違う(self):
        repo = Repo(self)
        old = stamped(repo, "甲", premises="- 地の文の前提")
        module(repo, "甲", premises="- 地の文の前提を変えた", author="- 甲野, 手計算, 2026-12-18, " + old)
        run = check(repo)
        self.assertEqual(results(run, "warning"), [STALE], run)
        self.assertEqual(confidence(run)["author"], LOW, run)

    def test_導出だけを変えても_食い違わない(self):
        repo = Repo(self)
        old = stamped(repo, "甲", derivation="元の導出")
        module(repo, "甲", derivation="書き直した導出", author="- 甲野, 手計算, 2026-12-18, " + old)
        run = check(repo)
        self.assertEqual(run.json["results"], [], run)
        self.assertEqual(confidence(run)["author"], HIGH, run)

    def test_印の無い行は_内容が変わっても数える(self):
        repo = Repo(self)
        module(repo, "甲", claim="甲の主張", author="- 甲野, 手計算\n- 乙川, 数値実験, 2026-12-18")
        module(repo, "甲", claim="甲の主張を変えた", author="- 甲野, 手計算\n- 乙川, 数値実験, 2026-12-18")
        run = check(repo)
        self.assertEqual(run.json["results"], [], run)
        self.assertEqual([(r["stamp"], r["stale"], r["counted"]) for r in rows(run)], [(None, False, True)] * 2, run)
        self.assertEqual(confidence(run)["author"], HIGH, run)

    def test_確度は_食い違わない行だけから導く(self):
        repo = Repo(self)
        old = stamped(repo, "甲", claim="甲の主張")
        lines = "- 甲野, 手計算, 2026-12-01, {}\n- 乙川, 数値実験, 2026-12-18, {}\n- 丙田, 数値計算"
        module(repo, "甲", claim="甲の主張を変えた", author=lines.format(old, "@00000000"))
        now = stamp(repo)
        module(repo, "甲", claim="甲の主張を変えた", author=lines.format(old, now))
        run = check(repo)
        self.assertEqual(results(run, "warning"), [STALE], run)
        self.assertEqual([(r["who"], r["stale"], r["counted"]) for r in rows(run)],
                         [("甲野", True, False), ("乙川", False, True), ("丙田", False, True)], run)
        # 最も高い段の行（手計算）が食い違ったので，残りの行の段になる
        self.assertEqual(confidence(run)["author"], MIDDLE, run)

    def test_著者検証と第三者検証の行を_別々に比べる(self):
        repo = Repo(self)
        now = stamped(repo, "甲")
        module(repo, "甲", author="- 甲野, 手計算, " + now, third="- 乙川, 数値実験, @00000000")
        run = check(repo)
        self.assertEqual(results(run, "warning"), [STALE], run)
        self.assertIn("第三者検証", found(run, STALE)[0]["text"], run)
        self.assertEqual(confidence(run), {"author": HIGH, "third": LOW}, run)

    def test_食い違う対象外の行も_数えない(self):
        repo = Repo(self)
        module(repo, "甲", attribute="- 定義", author="- 甲野, 対象外, 2026-12-18, @00000000")
        run = check(repo)
        self.assertEqual(results(run, "warning"), [STALE], run)
        (row,) = rows(run)
        self.assertEqual((row["not_applicable"], row["stale"], row["counted"]), (True, True, False), run)
        self.assertEqual(confidence(run)["author"], LOW, run)

    def test_大文字で写した印も_今の印と合う(self):
        repo = Repo(self)
        now = stamped(repo, "甲")
        module(repo, "甲", author="- 甲野, 手計算, " + now.upper())
        run = check(repo)
        self.assertEqual(run.json["results"], [], run)
        self.assertEqual(confidence(run)["author"], HIGH, run)

    def test_食い違う行を_今の印に書き換えると_また数える(self):
        repo = Repo(self)
        old = stamped(repo, "甲", claim="甲の主張")
        module(repo, "甲", claim="甲の主張を変えた", author="- 甲野, 手計算, 2026-12-18, " + old)
        self.assertEqual(results(check(repo), "warning"), [STALE])
        module(repo, "甲", claim="甲の主張を変えた", author="- 甲野, 手計算, 2026-12-19, " + stamp(repo))
        run = check(repo)
        self.assertEqual(run.json["results"], [], run)
        self.assertEqual(confidence(run)["author"], HIGH, run)


class 上流の変更(unittest.TestCase):
    """上流のモジュールの主張を変えると，それを前提に引く下流のモジュールの，印の在る行が食い違う"""

    def repo(self):
        repo = Repo(self)
        module(repo, "上流", claim="上流の主張")
        module(repo, "無関係", claim="無関係の主張")
        self.down = stamped(repo, "下流", premises="- `上流`", claim="下流の主張")
        self.far = stamped(repo, "孫", premises="- `下流`", claim="孫の主張")
        return repo

    def test_変える前は_どの行も数える(self):
        run = check(self.repo())
        self.assertEqual(run.json["results"], [], run)
        self.assertEqual(confidence(run, "下流")["author"], HIGH, run)
        self.assertEqual(confidence(run, "孫")["author"], HIGH, run)

    def test_上流の主張を変えると_下流の行が食い違う(self):
        repo = self.repo()
        module(repo, "上流", claim="上流の主張を変えた")
        run = check(repo)
        self.assertEqual(run.code, 0, run)
        self.assertEqual([(r["module"], r["code"]) for r in run.json["results"]], [("下流", STALE)], run)
        self.assertEqual(confidence(run, "下流")["author"], LOW, run)
        self.assertTrue(rows(run, name="下流")[0]["stale"], run)
        # 印が見るのは，直に参照するモジュールの主張まで．下流の主張は変わっていないので，孫の行は数える
        self.assertEqual(confidence(run, "孫")["author"], HIGH, run)
        self.assertFalse(rows(run, name="孫")[0]["stale"], run)

    def test_上流の導出や前提を変えても_下流の行は食い違わない(self):
        repo = self.repo()
        module(repo, "上流", claim="上流の主張", premises="- 上流の前提を足した", derivation="上流の導出を書き直した")
        run = check(repo)
        self.assertEqual(run.json["results"], [], run)
        self.assertEqual(confidence(run, "下流")["author"], HIGH, run)

    def test_参照していないモジュールを変えても_食い違わない(self):
        repo = self.repo()
        module(repo, "無関係", claim="無関係の主張を変えた")
        run = check(repo)
        self.assertEqual(run.json["results"], [], run)

    def test_上流が消えると_下流の行が食い違う(self):
        repo = self.repo()
        repo.path("modules/上流/上流.md").unlink()
        repo.path("modules/上流").rmdir()
        run = check(repo)
        self.assertEqual(run.code, 1, run)  # 参照先が無い事は，依存の側の誤り
        self.assertEqual(results(run, "error"), ["premise-unknown"], run)
        self.assertEqual(results(run, "warning"), [STALE], run)
        self.assertEqual(found(run, STALE)[0]["module"], "下流", run)


class 使い方の文(unittest.TestCase):
    def test_check_の_help_が_行の欄と符号を言う(self):
        repo = Repo(self)
        run = repo.run("check", "--help")
        self.assertEqual(run.code, 0, run)
        for word in ("date", "stamp", "stale", STALE):
            self.assertIn(word, run.stdout)


if __name__ == "__main__":
    unittest.main()
