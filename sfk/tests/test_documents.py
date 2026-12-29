"""道具の中の文書：モジュールの雛形（`sfk/TEMPLATE.md`），書式の説明（`sfk/FORMAT.md`），
スキルの本文（`sfk/SKILL.md`），各サブコマンドの `--help`

守る範囲：6（文書が，道具と食い違わない事．雛形，書式の説明，スキルの本文，`--help`），1（保つ接点．文書の経路 `sfk/FORMAT.md` `sfk/TEMPLATE.md` と，`sfk/SKILL.md`，`--help` が言う `--json` の欄），4（添付の頁の見た目．書式の説明が言う頁の描画）

文書が言う事と，道具が実際にする事が，食い違わない事を確かめる．文書の例は，書かれた通りに
リポジトリに置いて，道具を打つ．見るのは CLI の外側（終了コード，標準出力の JSON）だけである
"""
import re
import unittest

from support import Repo, distribution
from test_page_render import NEEDS_NODE, maths, render

TEMPLATE = "sfk/TEMPLATE.md"
FORMAT = "sfk/FORMAT.md"
SKILL = "sfk/SKILL.md"
# マニュアル．スキルの本文が，道具についての質問を受けた時に読む物として指す
MANUAL = "sfk/MANUAL.md"


def from_template(repo, name, root="modules"):
    """雛形を写し，フォルダ名とファイル名と見出し 1 を `name` に揃えて，モジュールを 1 つ作る"""
    text, count = re.subn(r"(?m)^# .*$", "# " + name, repo.read(TEMPLATE), count=1)
    assert count == 1, "雛形に見出し 1 が無い"
    repo.write("{0}/{1}/{1}.md".format(root, name), text)


class 雛形(unittest.TestCase):
    def test_写して名前を揃えたモジュールは_誤りも警告も無い(self):
        repo = Repo(self)
        from_template(repo, "my-first-module")
        for command in ("check", "graph"):
            with self.subTest(command=command):
                run = repo.run(command, "--json")
                self.assertEqual(run.code, 0, run)
                counts = run.json["counts"]
                self.assertEqual(
                    (counts["modules"], counts["errors"], counts["warnings"], counts["infos"]), (1, 0, 0, 0), run
                )
                self.assertEqual([m["name"] for m in run.json["modules"]], ["my-first-module"], run)

    def test_モジュールの根が無い時の文が言う雛形と書式の説明が_導入先に在る(self):
        target = Repo(self, tool=False)
        self.assertEqual(distribution(self).run("install", target.root).code, 0)
        for command in ("check", "graph", "stamp"):
            with self.subTest(command=command):
                run = target.run(command, "--json")
                self.assertEqual(run.code, 2, run)
                # 文が名指す 2 つの文書は，道具と共に置かれている
                for path in (TEMPLATE, FORMAT):
                    self.assertIn(path, run.json["reason"], run)
                    self.assertIn(path, target.files("sfk"), run)
        # 文の言う通りに雛形から作ると，最初のモジュールが検査を通る
        from_template(target, "甲")
        run = target.run("check", "--json")
        self.assertEqual(run.code, 0, run)
        counts = run.json["counts"]
        self.assertEqual((counts["modules"], counts["errors"], counts["warnings"]), (1, 0, 0), run)

    def test_雛形は_設定でモジュールの根を変えた時も_その根の名前で案内される(self):
        repo = Repo(self)
        repo.write("sfk.toml", 'modules = "notes/mods"\n')
        run = repo.run("check", "--json")
        self.assertEqual(run.code, 2, run)
        self.assertIn(TEMPLATE, run.json["reason"], run)
        self.assertIn("notes/mods/", run.json["reason"], run)


def fenced(text, language):
    """文書の中の，囲まれたコード（```<language> で始まる塊）の中身の一覧．書かれた順

    箇条書きの中に字下げして書かれた塊は，その字下げを除いて返す
    """
    found = re.findall(r"(?ms)^( *)```" + re.escape(language) + r"\n(.*?)^\1```$", text)
    return [re.sub(r"(?m)^" + indent, "", body) for indent, body in found]


def example_modules(text):
    """書式の説明の中の，例のモジュール（見出し 1 で始まる ```markdown の塊）．モジュール名 → 正本の文字列"""
    found = {}
    for block in fenced(text, "markdown"):
        if block.startswith("# "):
            found[block.splitlines()[0][2:].strip()] = block
    return found


class 書式の説明(unittest.TestCase):
    # 例のモジュールが添付の節に載せているファイル（中身は問われない）
    ATTACHED = {"kapitza-pendulum-eom": ("eom_check.py", "note.md")}

    def setUp(self):
        """書式の説明の例（モジュール，設定，文献の .bib）を，書かれた通りにリポジトリに置く"""
        self.repo = Repo(self)
        text = self.repo.read(FORMAT)
        self.examples = example_modules(text)
        for name, body in self.examples.items():
            self.repo.write("modules/{0}/{0}.md".format(name), body)
        for name, files in self.ATTACHED.items():
            for file in files:
                self.repo.write("modules/{}/{}".format(name, file), "# 添付\n")
        (settings,) = fenced(text, "toml")
        (bib,) = fenced(text, "bibtex")
        self.repo.write("sfk.toml", settings)
        self.repo.write("refs.bib", bib)

    def test_例のモジュールは_書かれた通りに置くと_誤りも警告も情報も無い(self):
        self.assertEqual(sorted(self.examples), ["kapitza-pendulum", "kapitza-pendulum-eom"])
        run = self.repo.run("graph", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["results"], [], run)
        self.assertEqual(run.json["counts"]["modules"], 2, run)
        self.assertEqual(run.json["unlisted"], [], run)

    def test_例から導かれる線と確度は_説明に書いた通り(self):
        run = self.repo.run("check", "--json")
        self.assertEqual(run.json["edges"], [["kapitza-pendulum", "kapitza-pendulum-eom"]], run)
        confidence = {m["name"]: m["confidence"] for m in run.json["modules"]}
        self.assertEqual(
            confidence,
            {
                "kapitza-pendulum": {"author": "手計算・文献との一致確認", "third": "未検証"},
                "kapitza-pendulum-eom": {"author": "手計算・文献との一致確認", "third": "未検証"},
            },
            run,
        )

    def test_例の検証の行に写してある印は_今の印と合い_確度に数えられる(self):
        run = self.repo.run("check", "--json")
        (module,) = [m for m in run.json["modules"] if m["name"] == "kapitza-pendulum-eom"]
        stamped = [row for row in module["verification"]["author"] if row["stamp"]]
        self.assertEqual(len(stamped), 1, run)
        self.assertEqual((stamped[0]["stale"], stamped[0]["counted"]), (False, True), run)
        self.assertEqual(stamped[0]["date"], "2026-12-18", run)
        shown = self.repo.run("stamp", "kapitza-pendulum-eom", "--json")
        self.assertEqual(shown.json["stamps"][0]["stamp"], stamped[0]["stamp"], shown)

    def test_説明に書いた既定の名前は_設定の既定の通り(self):
        bare = Repo(self)
        shown = bare.run("config", "--json")
        self.assertIs(shown.json["exists"], False, shown)
        config = shown.json["config"]
        names = [entry["name"] for key in ("attribute", "level", "method") for entry in config[key]]
        names.append(config["not_applicable"]["name"])
        text = bare.read(FORMAT)
        for name in names:
            self.assertIn(name, text)
        # 例のモジュールの置き場と，設定の例も，既定の通り
        self.assertEqual((config["modules"], config["out"]), ("modules", "sfk/out"), shown)

    def test_例の添付の_md_は頁になる(self):
        run = self.repo.run("graph", "--json")
        self.assertIn("attached/kapitza-pendulum-eom/note.md.html", run.json["written"], run)


@NEEDS_NODE
class 書式の説明が言う頁の描画(unittest.TestCase):
    """書式の説明の「本文の書き方」が言う事のうち，頁の描画の他のテスト（`test_page_render.py`）が
    見ていない物．今の振る舞いを記す．描き方を直した時は，書式の説明と共に，ここを書き直す"""

    def test_pandoc_に固有の記法は_文字のまま出る(self):
        for text in (
            "用語\n: 定義の文",
            "文 [語]{.smallcaps} の続き",
            "先行研究 [@sample2000] に依る",
            "H~2~O と x^2^",
            "脚注の印[^1] だけを書いた文",
        ):
            with self.subTest(text=text):
                self.assertEqual(render(text + "\n"), "<p>{}</p>\n".format(text))

    def test_脚注は_定義の行を書くと_リンクに化ける(self):
        page = render("文[^1] の続き\n\n[^1]: 脚注の文\n")
        self.assertRegex(page, r'^<p>文<a href="[^"]+">\^1</a> の続き</p>\n$')

    def test_HTML_の塊の中の数式は_読まれない(self):
        page = render("<details>\n<summary>補足</summary>\n中身 $x_1$\n</details>\n")
        self.assertEqual(maths(page), [])
        self.assertIn("中身 $x_1$", page)

    def test_空白を含む画像の経路は_山括弧で囲んだ時だけ画像になる(self):
        self.assertEqual(render("![図](<図 1.png>)\n").count("<img "), 1)
        self.assertEqual(render("![図](図 1.png)\n"), "<p>![図](図 1.png)</p>\n")


def commands(text):
    """文書に書かれた道具の打ち方の一覧．書かれた順．1 つが，（サブコマンド，引数…）の組

    `python3 sfk check` も，配布元の道具を打つ `python3 /tmp/甲/sfk update .` も，置き場の中に空白が在る
    `python3 <clone 先>/sfk install .` も拾う．引数は，空白で区切った語で，シェルの記号（`>` `&&` など）の
    手前までを取る．`python3 sfk --help` と，サブコマンドを `<…>` や「…」で書いた物は，拾わない

    スキルの本文，マニュアル，窓口の README のテストは，全て，これで読む
    """
    found = []
    for name, rest in re.findall(r"python3 (?:(?:<[^<>`\n]+>|[^\s`<>])*/)?sfk ([a-z]+)([^`\n|]*)", text):
        words = []
        for word in rest.split():
            if word in (">", ">>", "&&", ";"):
                break
            words.append(word)
        found.append((name,) + tuple(words))
    return found


def options_of(form):
    """打ち方（`commands` の 1 つ）の引数の中の，オプションの名前（`--…`）の一覧．書かれた順"""
    return re.findall(r"--[a-z][a-z-]*", " ".join(form[1:]))


def assert_accepted(case, repo, forms):
    """打ち方（`commands` の物）の 1 つ 1 つを，`repo` の道具が受ける：サブコマンドの `--help` が通り，オプションの全てが，
    その説明の，オプションの行に在る（短い形を持つ `-h, --help` の行も，オプションの行）．同じ打ち方は，1 度だけ見る"""
    for form in sorted(set(forms)):
        with case.subTest(form=form):
            usage = repo.run(form[0], "--help")
            case.assertEqual(usage.code, 0, usage)
            for option in options_of(form):
                case.assertRegex(usage.stdout, r"(?m)^  (?:-\w, )?{}\b".format(re.escape(option)))


class 打ち方を読む支え(unittest.TestCase):
    """文書のテスト（スキルの本文，マニュアル，窓口の README）が頼る読み方 `commands` が，食い違いを見逃さない事"""

    def test_打ち方は_置き場に空白が在る形も拾い_サブコマンドと引数に分かれる(self):
        text = "`python3 <clone 先>/sfk install --example .` と `python3 /tmp/x/sfk update .` と `python3 sfk check`"
        self.assertEqual(commands(text), [("install", "--example", "."), ("update", "."), ("check",)])

    def test_打ち方は_サブコマンドと引数に分かれ_シェルの記号の手前で切れる(self):
        text = "`python3 sfk check` と `python3 <置き場>/sfk update . --keep <経路>`\n```sh\npython3 sfk config > 甲.toml && mv 甲.toml 乙.toml\n```\n"
        self.assertEqual(commands(text), [("check",), ("update", ".", "--keep", "<経路>"), ("config",)])

    def test_サブコマンドを書いていない打ち方は_拾わない(self):
        self.assertEqual(commands("`python3 sfk --help` `python3 sfk <サブコマンド> --help` `python3 sfk …`"), [])


class スキルの本文(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(self)
        self.body = self.repo.read(SKILL)

    def test_頼まれる場面ごとの打ち方を言う(self):
        named = {form[0] for form in commands(self.body)}
        self.assertEqual(named, {"check", "graph", "verify", "record", "stamp", "config", "update", "uninstall"})
        # モジュールを書く・直す時に読む物と，サブコマンドの詳しい使い方の在り処
        for word in (FORMAT, TEMPLATE, "python3 sfk --help", "python3 sfk <サブコマンド> --help", "--json"):
            self.assertIn(word, self.body)

    def test_書いてあるサブコマンドとオプションは_道具が受ける物(self):
        assert_accepted(self, self.repo, commands(self.body))

    def test_引く文書は_書式の説明と雛形とマニュアルだけ(self):
        documents = set(re.findall(r"[^\s`（(]+\.md\b", self.body))
        self.assertEqual(documents, {FORMAT, TEMPLATE, MANUAL})

    def test_配布元の_URL_を_1_か所だけに持つ(self):
        urls = re.findall(r"https?://[^\s`）)]+", self.body)
        self.assertEqual(len(urls), 1, urls)
        self.assertRegex(urls[0], r"^https://github\.com/[^/]+/soft-formalization-kit$")

    def test_削除は_試行を先に打つ(self):
        steps = [options_of(form) for form in commands(self.body) if form[0] == "uninstall"]
        self.assertEqual(steps[0], [], "最初に書く uninstall は，何も消さない試行")
        self.assertIn(["--apply"], steps)

    def test_更新で止まった時に付ける指定は_update_が受ける物(self):
        options = re.findall(r"`(--[a-z-]+) <経路>`", self.body)
        self.assertEqual(sorted(options), ["--keep", "--overwrite"])
        usage = self.repo.run("update", "--help").stdout
        for option in options:
            self.assertRegex(usage, r"(?m)^  {} <経路>".format(re.escape(option)))


COMMON_FIELDS = {"command", "version", "ok", "reason"}


class サブコマンドの説明(unittest.TestCase):
    """`--help` が言う事と，道具が実際に出す物が，食い違わない事"""

    def assert_help_names_fields(self, repo, name, run):
        """`run`（`--json` を付けて打った結果）の欄の全てを，そのサブコマンドの `--help` が言う"""
        usage = repo.run(name, "--help")
        self.assertEqual(usage.code, 0, usage)
        for field in sorted(set(run.json) - COMMON_FIELDS):
            self.assertRegex(usage.stdout, r"(?<![A-Za-z_]){}(?![A-Za-z_])".format(field), (name, field))

    def test_モジュールを読むサブコマンドの_help_が_json_の欄を全て言う(self):
        repo = Repo(self)
        from_template(repo, "甲")
        for name in ("check", "graph", "stamp", "config"):
            with self.subTest(command=name):
                run = repo.run(name, "--json")
                self.assertEqual(run.code, 0, run)
                self.assert_help_names_fields(repo, name, run)
        with self.subTest(command="stamp", case="無いモジュール"):
            run = repo.run("stamp", "無い", "--json")
            self.assertEqual(run.code, 2, run)
            self.assert_help_names_fields(repo, "stamp", run)

    def test_導入と更新と削除の_help_が_json_の欄を全て言う(self):
        source = distribution(self)
        target = Repo(self, tool=False)
        run = source.run("install", target.root, "--json")
        self.assertEqual(run.code, 0, run)
        self.assert_help_names_fields(source, "install", run)
        # 同じ版なので，更新は止まる．止まった時の欄も，説明に在る
        run = source.run("update", target.root, "--json")
        self.assertEqual(run.code, 2, run)
        self.assert_help_names_fields(source, "update", run)
        for options in ((), ("--apply",)):
            with self.subTest(command="uninstall", options=options):
                run = target.run("uninstall", "--json", *options)
                self.assertEqual(run.code, 0, run)
                self.assert_help_names_fields(source, "uninstall", run)

    def test_検査の_help_が_書式の説明と雛形の在り処を言う(self):
        repo = Repo(self)
        usage = repo.run("check", "--help").stdout
        for path in (FORMAT, TEMPLATE):
            self.assertIn(path, usage)
            self.assertIn(path, repo.files("sfk"))


if __name__ == "__main__":
    unittest.main()
