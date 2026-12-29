"""窓口の README：道具の 1 つ上に在る `README.md`．初めての利用者が，上から読み，依頼文を順に貼る文書

守る範囲：6（文書が，道具と食い違わない事．README の依頼文の中の命令，名指す経路，リンクの先と，README とマニュアルの依頼文）

README は，窓口にだけ在り，導入では置かれない．利用者は，README の依頼文（人工知能に貼る文）を，Claude Code か
Codex に貼って，導入，依存図，自動検証，設定の変更，更新，削除，修理を頼む．README に無い事は，聞き方の
依頼文で人工知能に聞き，人工知能は，マニュアル（`sfk/MANUAL.md`）を読んで答える．その為，README は，
マニュアルも，開発者向けの文章も，読む事を求めない

確かめるのは，次の事である．節の名前と順は，縛らない（人が決める）

- 依頼文の中の導入と移動の命令を，書いた通りに打つと，書いた通りに済む．依頼文の外に書いた道具の命令を，道具が受ける
- 名指す経路が，例題と共に導入した一時のリポジトリに在る（道具が書く物は，道具を打った後に在る）
- リンクの先（`LICENSE`，構想，Issues）が在る
- マニュアルが，README と同じ依頼文を載せている（人工知能は，利用者が貼った文と同じ文を，マニュアルで引ける）．
  依頼文の文だけで決まる事（依頼文の中の命令を道具が受ける，導入の依頼文が配布元の URL を言い，取った物を
  消させる，修理の依頼文が固定した手順の命令を書く，設定だけを編集させる，聞き方の形など）は，マニュアルの
  テスト（`test_manual.py`）が，同じ文で見るので，ここでは，同じ文である事だけを見る．ここで見るのは，
  README にだけ在る事（依頼文の外の文，命令を打った結果）である

人工知能は呼ばない．依頼文が言う命令を，テストが直に打つ．見るのは，配る文書の文字と，CLI の外側
（終了コード，標準出力の JSON，在るファイルとフォルダ）だけである

README を読む支えは，ここに在る：全文 `readme()`，導入の後のフォルダの図 `tree()`，文中の経路 `named()`．
依頼文の一覧 `requests()` と，依頼文を種類で選ぶ支え，移動の依頼文を読む支えは，マニュアルのテスト
（`test_manual.py`）の物を，道具の打ち方の一覧 `commands()` と，打ち方を道具が受ける事を見る `assert_accepted()` は，
`test_documents.py` の物を使う

README は，窓口にだけ在るので，例題が無い所（道具を導入しただけのリポジトリなど）では，README を見るテストを全て飛ばす

README を書く時の決まり（このテストが頼る物．依頼文の書き方の決まりは，`test_manual.py` に在る）

- 道具の中の文書は，`sfk/` からの経路で書く（`sfk/SKILL.md` など）．導入先には，同じ名前の `SKILL.md` が，
  案内ファイルにも在る．ファイルの名前だけで書くのは，導入の後のフォルダの図の中だけである
"""
import re
import shutil
import unittest

from sample import module, text_of
from support import GUIDES, Repo, run_cli
from test_concept import CONCEPT
from test_documents import MANUAL, assert_accepted, commands, fenced
from test_example import HOME, NEEDS_EXAMPLE
from test_install import with_example
from test_manual import (
    install_requests, manual, move_request, moves, one, quoted, repair_request, requests, source_url, write_moved_settings,
)
from test_repair import INSTALL
from verifying import passed, prepare, record, write_report

# README（窓口の根に在る．導入では置かれない）
README = "README.md"
# 窓口にだけ在り，README がリンクで指す物
LICENSE = "LICENSE"
WINDOW_ONLY = (LICENSE, CONCEPT)

# README が名指してよい，道具の中の文書
DOCUMENTS = ("sfk/SKILL.md", "sfk/FORMAT.md", "sfk/TEMPLATE.md", "sfk/VERIFYING.md", "sfk/FLOW.md")

# 配布元の例題に見立てた物（根からの相対の経路 → 中身）：自動検証を頼めるモジュール 1 つ，文献の一覧，それを指す設定，
# 文献の PDF の置き場（置き方の説明だけが入っている）
MODULE = "甲"
EXAMPLE = {
    "modules/甲/甲.md": text_of(MODULE, derivation="- 段 1"),
    "refs.bib": "@book{landau1976,\n  title = {Mechanics},\n}\n",
    "refs/README.md": "# 文献の PDF の置き場\n",
    "sfk.toml": 'bib = "refs.bib"\n',
}

# 配布元（窓口のリポジトリを clone した物の代わり）に置く物：例題と，窓口にだけ在る物に見立てた物
EXAMPLE_AND_WINDOW_ONLY = dict(EXAMPLE, **{path: "窓口にだけ在る物\n" for path in WINDOW_ONLY})

# 導入の依頼文が言う，配布元の道具の打ち方（導入先の根で打つ）：例題あり．例題なしは，修理の手順と同じ `test_repair.INSTALL`
EXAMPLE_FORM = ("install", "--example", ".")


def readme():
    """README の全文（試す道具の 1 つ上の物）．無ければ，テストを失敗にする"""
    path = HOME / README
    if not path.is_file():
        raise AssertionError("例題の在る所（窓口）に，README が無い：{}".format(README))
    return path.read_bytes().decode("utf-8")


def placed(case):
    """README の導入の依頼文の命令（例題あり）を，空の導入先の根で打って出来た，一時のリポジトリ

    配布元には，窓口にだけ在る物（`LICENSE`，構想）に見立てた物も在る．置かれるのは，道具と案内ファイルと例題だけである
    """
    target = Repo(case, tool=False)
    run = run_cli(with_example(case, EXAMPLE_AND_WINDOW_ONLY).tool, EXAMPLE_FORM + ("--json",), cwd=target.root)
    case.assertEqual(run.code, 0, run)
    case.assertEqual(run.json["example"], sorted(EXAMPLE), run)
    return target


def figure(text):
    """README の，導入の後のフォルダの図（```text の塊のうち，枝の印を持つ，唯 1 つの物）"""
    (block,) = [block for block in fenced(text, "text") if "├── " in block]
    return block


def tree(text):
    """README の，導入の後のフォルダの図に挙げた経路の一覧（図の根からの相対．フォルダは `/` で終わる）"""
    found, folder = [], ""
    for line in figure(text).splitlines():
        entry = re.match(r"([│ ]*)[├└]── (\S+)", line)
        if not entry or entry.group(2) == "...":
            continue
        if not entry.group(1):
            folder = entry.group(2) if entry.group(2).endswith("/") else ""
            found.append(entry.group(2))
        else:
            found.append(folder + entry.group(2))
    return found


def named(text):
    """文中のコードに書いた経路の集まり．命令（空白を含む物），URL，設定の項目の名前，オプションは除く"""
    found = set()
    for word in quoted(text):
        if re.search(r"\s", word) or word.startswith(("http", "-", "[", "<")):
            continue
        if "/" in word or re.search(r"\.(md|toml|bib|html)$", word):
            found.add(word)
    return found


@NEEDS_EXAMPLE
class 依頼文の命令(unittest.TestCase):
    def setUp(self):
        self.text = readme()
        self.requests = requests(self.text)

    def test_依頼文の外に書いた道具の命令は_道具が受ける物(self):
        # 依頼文の中の命令は，マニュアルのテストが，同じ文で見る（`test_manual.依頼文`）
        outside = self.text
        for request in self.requests:
            self.assertIn(request, self.text)
            outside = outside.replace(request, "")
        found = commands(outside)
        self.assertTrue({form[0] for form in found} <= {"install", "config", "check"}, found)
        assert_accepted(self, Repo(self), found)

    def test_導入の依頼文の命令は_書いた通りに打つと_例題ありと例題なしで置く(self):
        forms = {form for request in self.requests for form in commands(request) if form[0] == "install"}
        self.assertEqual(forms, {EXAMPLE_FORM, INSTALL})
        # 例題あり：道具と案内ファイルと例題が置かれる（`placed` が，その形で打って，置かれた例題を確かめる）
        with_examples = placed(self)
        # 例題なし：道具と案内ファイルだけが置かれる
        plain = Repo(self, tool=False)
        run = run_cli(with_example(self, EXAMPLE).tool, INSTALL + ("--json",), cwd=plain.root)
        self.assertEqual(run.code, 0, run)
        self.assertEqual(run.json["example"], [], run)
        for target in (with_examples, plain):
            for path in ("sfk/SKILL.md",) + tuple(GUIDES):
                self.assertTrue(target.path(path).is_file(), path)
        self.assertEqual(sorted(set(with_examples.files()) - set(plain.files())), sorted(EXAMPLE))

    def test_移動の依頼文の通りに移して設定を直すと_検査が誤り無く通る(self):
        request = move_request(self, self.requests)
        # 移す物と移す先の組
        pairs = moves(request)
        self.assertEqual([old.rstrip("/") for old, _new in pairs], ["modules", "refs.bib", "refs"])
        self.assertIn("`python3 sfk check`", request)
        target = placed(self)
        # 利用者が，文献の PDF を置き，それだけを引く（文献の一覧に key が無い）モジュールを書いて在る
        target.write("refs/手元の文献.pdf", b"%PDF-1.4 \x00\xff")
        module(target, "乙", references="- 手元の文献")
        before = target.run("check", "--json")
        self.assertEqual(before.code, 0, before)
        mine = {path[len("modules/"):]: digest for path, digest in target.hashes("modules").items()}
        for old, new in pairs:
            self.assertFalse(target.path(new).exists(), new)
            target.path(new).parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(target.path(old)), str(target.path(new)))
        # 移しただけでは，設定の誤りで止まる
        self.assertEqual(target.run("check", "--json").code, 2)
        # 依頼文が名指す設定の項目（移す物と同じ順）に，移す先を書く
        places = write_moved_settings(self, target, request)
        after = target.run("check", "--json")
        self.assertEqual(after.code, 0, after)
        self.assertEqual(after.json["counts"], before.json["counts"], after)
        self.assertEqual(after.json["counts"]["errors"], 0, after)
        # モジュールの中身は，移した先で同じ
        root = places["modules"] + "/"
        self.assertEqual({path[len(root):]: digest for path, digest in target.hashes(places["modules"]).items()}, mine)
        # 文献の PDF は，移した先の物が引かれる
        (read,) = {found["name"]: found for found in after.json["modules"]}["乙"]["references"]
        self.assertEqual(read["file"], places["refs"] + "/手元の文献.pdf", after)

    def test_初めの導入の依頼文の後に_Codex_にサンドボックスの外で打ってよいかと尋ねられた時も_承認して良いと言う(self):
        # 導入の依頼文は，サンドボックスに止められた命令を，外で打ち直させる（`test_manual.依頼文`）．外で打ち直す時に，
        # Codex は「サンドボックスの外で打ってよいか」を尋ねる事が在る．上から読む利用者が，初めに貼る導入の依頼文の所で，
        # 承認して良いと分かる（尋ねられる命令を並べた文の，続きに書く）
        first = install_requests(self.requests)[0]
        after = self.text.split(first, 1)[1].split("\n#", 1)[0]
        asked = [line for line in after.splitlines() if "尋ねられ" in line]
        self.assertEqual(len(asked), 2, after)
        self.assertIn("`rm -rf <一時フォルダ>`", asked[0])
        for word in ("Codex に", "「サンドボックスの外で打ってよいか」", "尋ねられた時も", "承認して良い"):
            with self.subTest(word=word):
                self.assertIn(word, asked[1])

    def test_修理の依頼文に_消える物の注意書きを添える(self):
        # 注意書きは，依頼文の外の文である（マニュアルと同じ文である事は，確かめていない）ので，README の物を見る
        after = self.text.split(repair_request(self, self.requests), 1)[1]
        note = after.split("```", 1)[1].split("\n#", 1)[0]
        (line,) = [line for line in note.splitlines() if line.startswith("注意")]
        for word in ("`sfk/` の中", "直した物", "足した物", "不合格の検証レポート", "消える", "写"):
            with self.subTest(word=word):
                self.assertIn(word, line)

    def test_修理の依頼文の後に_尋ねられる事と_承認して良い事を言う(self):
        # 尋ねられる訳は，マニュアルの「修理」が言う（`test_manual.修理の節`）．README は，利用者に，承認して良い事を，短く言う：
        # Claude が，依頼文の 2 の `rm -rf` で尋ねる事と，Codex に，サンドボックスの外で打ってよいかと尋ねられた時の事
        request = repair_request(self, self.requests)
        self.assertIn("\n2. `rm -rf .claude/", request)
        after = self.text.split(request, 1)[1].split("\n#", 1)[0]
        asked = [line for line in after.splitlines() if "尋ね" in line]
        self.assertEqual(len(asked), 2, after)
        for line, words in (
            (asked[0], ("Claude は", "依頼文の 2 の `rm -rf`", "`.claude/` の下を消す", "打ってよいかを尋ねる", "承認して良い")),
            (asked[1], ("Codex に", "「サンドボックスの外で打ってよいか」", "尋ねられた時も", "承認して良い")),
        ):
            for word in words:
                with self.subTest(word=word):
                    self.assertIn(word, line)


@NEEDS_EXAMPLE
class 名指す経路(unittest.TestCase):
    def setUp(self):
        self.text = readme()

    def test_フォルダの図の物と_文中の経路は_例題と共に導入したリポジトリか_窓口に在る(self):
        target = placed(self)
        # 導入の後のフォルダの図に挙げた物
        listed = tree(self.text)
        self.assertTrue({"sfk/", "modules/", "sfk.toml", "refs.bib", "refs/", ".claude/", ".agents/"} <= set(listed), listed)
        for path in listed:
            with self.subTest(figure=path):
                self.assertTrue(target.path(path).exists())
                self.assertEqual(target.path(path).is_dir(), path.endswith("/"))
        # 窓口にだけ在る物（README がリンクで指す `LICENSE` と構想）は，配布元に在っても，導入先に置かれない
        for path in WINDOW_ONLY:
            with self.subTest(window=path):
                self.assertFalse(target.path(path).exists())
        # 文中のコードに書いた経路
        moved = {new for _old, new in moves(move_request(self, requests(self.text)))}
        paths = named(self.text)
        self.assertTrue({"sfk/", "modules/", "sfk.toml", "refs.bib", "sfk/out/graph.html"} <= paths, paths)
        # 依存図は，道具を打った後に在る
        graph = target.run("graph", "--json")
        self.assertEqual(graph.code, 0, graph)
        for path in sorted(paths):
            with self.subTest(path=path):
                if "<" in path:
                    # 利用者が読み替える所を持つ経路は，下のテストが見る
                    self.assertEqual(path, "modules/<モジュール名>/verification/")
                elif path in WINDOW_ONLY:
                    self.assertTrue((HOME / path).is_file())
                    self.assertFalse(target.path(path).exists())
                elif any(new.startswith(path) for new in moved):
                    # 移動の依頼文の，移す先（の例）．導入の直後には無い
                    self.assertFalse(target.path(path).exists())
                elif path == "sfk/out/verify/":
                    # 自動検証の作業の置き場．下のテストが見る
                    out = target.path(graph.json["out"]).relative_to(target.root).as_posix()
                    self.assertTrue(path.startswith(out + "/"), out)
                else:
                    self.assertTrue(target.path(path).exists())
                    self.assertEqual(target.path(path).is_dir(), path.endswith("/"))

    def test_フォルダの図は_文献の_PDF_の置き場を_文献のファイルと並べて書き_設定で移せると言う(self):
        # 図の行（枝の印の後の名前 → その行）
        rows = {row.group(1): row.group(0) for row in re.finditer(r"[├└]── (\S+).*", figure(self.text))}
        self.assertIn("refs/", rows, figure(self.text))
        # 文献のファイル `refs.bib` と，隣り合う
        listed = tree(self.text)
        self.assertEqual(abs(listed.index("refs/") - listed.index("refs.bib")), 1, listed)
        # 説明は，文献の PDF の置き場である事と，設定で移せる事（モジュールの根，文献のファイルと同じ言い方）
        self.assertIn("PDF", rows["refs/"])
        (movable,) = set(re.findall(r"（設定で[^）]*）", rows["modules/"]))
        for name in ("refs.bib", "refs/"):
            with self.subTest(name=name):
                self.assertIn(movable, rows[name])

    def test_検証レポートの置き場は_不合格と合格で_書いた通り(self):
        places = [path for path in named(self.text) if "verif" in path]
        self.assertEqual(sorted(places), ["modules/<モジュール名>/verification/", "sfk/out/verify/"])
        target = placed(self)
        # 不合格：検証レポートは，作業の置き場に残り，モジュールのフォルダの下には書かれない
        pair = prepare(self, target, MODULE)
        write_report(target, pair, undefined="- 記号 $x$ の定義が無い")
        failed = record(target, MODULE)
        self.assertEqual(failed.code, 1, failed)
        self.assertTrue(pair["report"].startswith("sfk/out/verify/"), pair)
        self.assertTrue(target.path(pair["report"]).is_file())
        self.assertFalse(target.path("modules/{}/verification".format(MODULE)).exists())
        # 合格：検証レポートは，モジュールのフォルダの下の `verification/` に置かれる
        report = passed(self, target, MODULE).json["report"]
        self.assertTrue(report.startswith("modules/<モジュール名>/verification/".replace("<モジュール名>", MODULE)), report)
        self.assertTrue(target.path(report).is_file())

    def test_自動検証の依頼文が名指すモジュールは_窓口の例題に在る(self):
        request = one(self, requests(self.text), "を自動検証してください")
        name = request.split(" ", 1)[0]
        self.assertTrue((HOME / "modules" / name / (name + ".md")).is_file(), name)


@NEEDS_EXAMPLE
class リンクと_引く文書(unittest.TestCase):
    def setUp(self):
        self.text = readme()

    def test_相対のリンクは_LICENSE_と構想で_先が窓口に在る(self):
        links = [link for link in re.findall(r"\]\(([^)\s]+)\)", self.text) if "://" not in link]
        self.assertEqual(sorted(set(links)), sorted(WINDOW_ONLY))
        for link in WINDOW_ONLY:
            with self.subTest(link=link):
                self.assertTrue((HOME / link).is_file())
        self.assertIn("MIT License", self.text)
        self.assertTrue((HOME / LICENSE).read_bytes().decode("utf-8").startswith("MIT License\n"))

    def test_URL_は配布元の物だけで_Issues_をリンクで引く(self):
        url = source_url()
        for found in re.findall(r"https?://[^\s`）)]+", self.text):
            with self.subTest(url=found):
                self.assertIn(found, (url, url + "/issues"))
        self.assertIn("]({}/issues)".format(url), self.text)

    def test_マニュアルも_開発者向けの文章も_名指さない(self):
        for word in ("マニュアル", "MANUAL", "CLAUDE.md", "GLOSSARY.md", "sfk/tests", "/Users/", "/home/"):
            with self.subTest(word=word):
                self.assertNotIn(word, self.text)
        self.assertNotIn(MANUAL, self.text)
        # `docs/` の下で指すのは，構想だけ
        self.assertEqual(set(re.findall(r"docs/[\w./-]+", self.text)), {CONCEPT})

    def test_名指す文書は_道具の中の_5_つと_構想に限り_道具の中の文書は_sfk_からの経路で書く(self):
        # フォルダの図の中だけは，ファイルの名前だけで書く（図の物が在る事は，`名指す経路` が見る）
        outside = self.text.replace(figure(self.text), "")
        documents = set(re.findall(r"[\w./-]+\.md\b", outside))
        # 名指してよい物に限る（5 つの全てを名指す事は，求めない）．`sfk/` を付けない名前（`SKILL.md` など）は，名指してよい物に無い
        allowed = set(DOCUMENTS) | {CONCEPT}
        self.assertTrue(documents <= allowed, documents - allowed)
        # スキルの本文と，書き方と雛形の依頼文が読ませる 2 つは，名指す
        self.assertTrue(set(DOCUMENTS[:3]) <= documents, documents)

    def test_自動検証の合格が_意味しない事を言う(self):
        # 合格の説明の段落（空行で区切った 1 つ）が，合格は，前提が正しい事も，証明された事も，意味しないと言う
        (said,) = [block for block in re.split(r"\n[ \t]*\n", self.text) if "意味しない" in block]
        sentences = said.replace("\n", "").split("．")
        for word in ("前提が正しい事", "証明された事"):
            with self.subTest(word=word):
                denied = [sentence for sentence in sentences if word in sentence and "意味しない" in sentence]
                self.assertEqual(len(denied), 1, said)
                self.assertIn("合格", denied[0])


@NEEDS_EXAMPLE
class README_とマニュアルの依頼文(unittest.TestCase):
    """人工知能は，利用者が README から貼った文と同じ文を，マニュアルで引ける"""

    def test_マニュアルは_README_の依頼文の全てを_同じ文で載せ_他の依頼文を持たない(self):
        mine, theirs = requests(readme()), requests(manual())
        self.assertTrue(mine)
        for request in mine:
            with self.subTest(request=request):
                self.assertIn(request, theirs, "マニュアルに無い依頼文")
        for request in theirs:
            with self.subTest(request=request):
                self.assertIn(request, mine, "README に無い依頼文")


class 読む支え(unittest.TestCase):
    """上のテストが頼る読み方が，食い違いを見逃さない事"""

    def test_図の経路は_フォルダの下の物を_そのフォルダからの経路にする(self):
        text = "```text\n根/\n├── 甲/      # 説明\n│   ├── 乙.md\n│   └── ...\n├── 丙.bib\n└── 丁.toml\n```\n"
        self.assertEqual(tree(text), ["甲/", "甲/乙.md", "丙.bib", "丁.toml"])


if __name__ == "__main__":
    unittest.main()
