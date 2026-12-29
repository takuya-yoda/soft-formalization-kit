"""マニュアルと，窓口の LICENSE：道具の中の `sfk/MANUAL.md` と，道具の 1 つ上に在る `LICENSE`

守る範囲：6（文書が，道具と食い違わない事．マニュアルと LICENSE），5（導入・更新・削除が，利用者の物を変えない事．マニュアルの命令を上から打つ通し），1（保つ接点．文書の経路 `sfk/MANUAL.md`，テストを打つ行，案内ファイル 2 つの経路，`refs.bib`）

マニュアルは，道具について聞かれた人工知能が，答える為に読む文書で，導入で置かれる（v1.1.2 までの窓口の
README の節と文を受け継ぐ）．マニュアルに書いた命令が，書いた通りに通る事を確かめる．マニュアルの ```sh の塊を，
節ごとに，書かれた順に，一時フォルダの中でそのまま打つ（下の `Walk`）．見るのは，終了コードと，
書かれたファイルと，道具の `--json` だけである

マニュアルを読む支えは，ここに在る：全文 `manual()`，節に分ける `sections()` `subsections()`，
依頼文の一覧 `requests()`，文中のコードの一覧 `quoted()`，依頼文を種類で選ぶ `placing_requests()` `install_requests()`
`repair_request()` `move_request()` `uninstall_request()` `table_request()`，移動の依頼文を読む `moves()` `write_moved_settings()`．
マニュアルを見る他のテストと，窓口の README を見るテスト（`test_readme.py`）は，ここから引く．経路 `MANUAL` と，
道具の打ち方の一覧 `commands()`，打ち方を道具が受ける事を見る `assert_accepted()` は，`test_documents.py` に在る

マニュアルは，導入したリポジトリにも在る．例題と LICENSE は，窓口にだけ在る．例題を要るテスト（命令を上から
打つ通し，LICENSE の中身）は，例題が無い所（道具を導入しただけのリポジトリなど）では飛ばす．他のテストは，
例題が無い所でも走る

マニュアルを書く時の決まり（このテストが頼る物）

- 読む人が端末で打つ命令は，```sh の塊に書く．塊は，上から順に打てば通る形にする
- 打って試せない命令（ブラウザを開く命令など）と，出力の例は，```sh の塊に書かない
  （文中のコードか，```text の塊に書く）
- 配布元の URL は，スキルの本文（`sfk/SKILL.md`）の物と同じにする．一時の置き場は
  `/tmp/` の下に書く．テストは，この 2 つを一時フォルダの中の物に読み替えて打つ
- 絶対の経路は，`/tmp/` の下の物の他に書かない（書くと，テストは打たずに失敗する）
- 依頼文（人工知能に貼る文）は，```text の塊に書き，「ください」で頼む．出力の例と図には，「ください」を書かない．
  利用者が書き込む所は，`<…>` で書く
"""
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sample import found, module
from support import GUIDES, Repo, build_manifest, distribution, set_version
from test_concept import CONCEPT
from test_documents import MANUAL, SKILL, assert_accepted, commands, fenced
from test_example import HOME, MARK, NEEDS_EXAMPLE
from test_install import with_example
from test_repair import ENTRY, INSTALL, REMOVED

# マニュアルの経路 `MANUAL`（リポジトリの根からの相対．導入で置かれる）は，`test_documents.py` に在る（上で引いた）
# 窓口にだけ在る物
LICENSE = HOME / "LICENSE"
# 文献の PDF の置き場の，使い方の説明（例題と共に導入すると，置かれる）
REFS_README = "refs/README.md"

# マニュアルの節（見出し 2）．この順で在る
SECTIONS = [
    "これは何か",
    "行動から辿る",
    "要る物",
    "導入",
    "例題の依存図を見る",
    "自分のモジュールを書く",
    "自動検証",
    "設定で変える",
    "更新と削除",
    "修理",
    "道具を直す",
    "feedback",
    "ライセンス",
]

# 構想の在り処：窓口の既定の枝の，構想の頁（配布元の URL に続ける）
CONCEPT_PAGE = "/blob/main/" + CONCEPT

# 新しい版に見立てた配布元の版
NEWER = "99.0.0"

NEEDS_SHELL = unittest.skipUnless(
    os.name == "posix" and shutil.which("sh") and shutil.which("git"), "sh か git が無い"
)


def manual():
    """マニュアルの全文（試す道具の中の物）．無ければ，テストを失敗にする"""
    path = HOME / MANUAL
    if not path.is_file():
        raise AssertionError("道具の中に，マニュアルが無い：{}".format(MANUAL))
    return path.read_bytes().decode("utf-8")


def sections(text):
    """文書の，見出し 2 の名前 → その節の本文．書かれた順．囲まれたコードの中の `## ` は見出しにしない"""
    held, name, fence = {}, None, False
    for line in text.splitlines(True):
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and line.startswith("## "):
            name = line[3:].strip()
            held[name] = ""
        elif name is not None:
            held[name] += line
    return held


def subsections(body):
    """節の本文を，見出し 3 の名前 → 中身 に分ける．書かれた順．囲まれたコードの中の行は見出しにしない"""
    held, name, fence = {}, None, False
    for line in body.splitlines(True):
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and line.startswith("### "):
            name = line[4:].strip()
            held[name] = ""
        elif name is not None:
            held[name] += line
    return held


def source_url():
    """配布元の URL（スキルの本文に 1 つだけ在る）"""
    urls = re.findall(r"https?://[^\s`）)]+", (HOME / SKILL).read_bytes().decode("utf-8"))
    assert len(urls) == 1, urls
    return urls[0]


def requests(text):
    """文書の中の依頼文の一覧．書かれた順．依頼文は，```text の塊のうち，「ください」で頼む物"""
    return [block.strip() for block in fenced(text, "text") if "ください" in block]


def quoted(text):
    """文の中の，バッククォートで囲んだ語の一覧（囲まれたコードの塊の印は，数えない）"""
    return re.findall(r"(?<!`)`([^`\n]+)`(?!`)", text)


def one(case, items, word):
    """一覧 `items` のうち，`word` を含む，唯 1 つの物"""
    held = [item for item in items if word in item]
    case.assertEqual(len(held), 1, (word, held))
    return held[0]


# 依頼文の種類を見分ける語（その種類の依頼文だけが持つ文字）：配布元の `install` を打たせる（導入の 3 つと，修理），
# 道具を消させる（修理だけ），モジュールの根と文献の一覧と文献の PDF の置き場を移させる（移動だけ），道具を削除させる（削除だけ）
PLACES_TOOL = "install"
REMOVES_TOOL = "rm -rf"
MOVES = "移動し"
UNINSTALLS = "削除してください"


def placing_requests(items):
    """依頼文の一覧のうち，道具を置かせる物（導入の依頼文と，修理の依頼文）．書かれた順"""
    return [request for request in items if PLACES_TOOL in request]


def install_requests(items):
    """依頼文の一覧のうち，導入の依頼文（道具を置かせる物のうち，修理の他）．書かれた順"""
    return [request for request in placing_requests(items) if REMOVES_TOOL not in request]


def repair_request(case, items):
    """依頼文の一覧の中の，唯 1 つの，修理の依頼文"""
    return one(case, items, REMOVES_TOOL)


def move_request(case, items):
    """依頼文の一覧の中の，唯 1 つの，移動の依頼文"""
    return one(case, items, MOVES)


def uninstall_request(case, items):
    """依頼文の一覧の中の，唯 1 つの，削除の依頼文"""
    return one(case, items, UNINSTALLS)


def table_request(case, items, table):
    """依頼文の一覧の中の，唯 1 つの，設定の表 `table`（`[[attribute]]` か `[[level]]`）を編集させる依頼文"""
    return one(case, items, "`{}`）を編集".format(table))


def moves(request):
    """移動の依頼文が言う，（移す物，移す先）の組の一覧．書かれた順"""
    return re.findall(r"`([^`]+)` を `([^`]+)` に", request)


def write_moved_settings(case, repo, request):
    """移動の依頼文が名指す設定の項目 3 つ（`modules`，`bib`，`refs`）に，移す先を書いた `sfk.toml` を，`repo` に置く
    （在る物は，置き換える）．項目は，移す物と同じ順に名指してある．項目 → 移す先 を返す"""
    pairs = moves(request)
    named = re.search(r"`sfk\.toml` の ((?:`\w+`，?)+) を", request)
    items = re.findall(r"`(\w+)`", named.group(1)) if named else []
    case.assertEqual((len(pairs), len(items)), (3, 3), request)
    places = dict(zip(items, [new.rstrip("/") for _old, new in pairs]))
    case.assertEqual(sorted(places), ["bib", "modules", "refs"], request)
    repo.write("sfk.toml", "".join('{} = "{}"\n'.format(item, place) for item, place in sorted(places.items())))
    return places


class Walk:
    """マニュアルの命令を打つ場．全てが 1 つの一時フォルダの中に在り，テスト（`case`）が終わると消える

    - `origin`：配布元．窓口の代わりの git のリポジトリ（道具，目録，案内ファイル，例題，README，LICENSE）
    - `home`：読む人が居る所．ここで窓口を clone する
    - `target`：道具を導入するリポジトリ（`home` の下の，空の git のリポジトリ）
    - マニュアルの `/tmp/` は `tmp` に，配布元の URL は `origin` の `file://` の URL に読み替える
    """

    def __init__(self, case):
        self.case = case
        top = Path(tempfile.mkdtemp(prefix="sfk-test-")).resolve()
        case.addCleanup(shutil.rmtree, str(top), True)
        self.top = top
        self.url = source_url()
        self.tmp = top / "tmp"
        self.home = top / "home"
        self.origin = top / "origin" / self.url.rsplit("/", 1)[1]
        for folder in (self.tmp, self.home, top / "bin", top / "user"):
            folder.mkdir(parents=True)
        # 命令の `python3` を，テストを走らせているのと同じ python3 にする
        shim = top / "bin" / "python3"
        shim.write_text('#!/bin/sh\nexec {} "$@"\n'.format(shlex.quote(sys.executable)), encoding="utf-8")
        shim.chmod(0o755)
        self.env = dict(os.environ)
        self.env.update(
            PATH=str(top / "bin") + os.pathsep + self.env.get("PATH", ""),
            # 利用者の領域（家のフォルダ，git の設定，Python のキャッシュ）に触れないようにする
            HOME=str(top / "user"),
            XDG_CONFIG_HOME=str(top / "user" / "xdg"),
            GIT_CONFIG_NOSYSTEM="1",
            GIT_CONFIG_GLOBAL=os.devnull,
            PYTHONDONTWRITEBYTECODE="1",
        )
        self._publish(distribution(case), "最初の版")
        # 導入先は，`home` の下に置く（`Repo` の読み書きと `run` を使う為に，根だけを付け替える）
        self.target = Repo(case, tool=False)
        self.target.root = self.home / "my-notes"
        self.target.tool = self.target.root / "sfk"
        self.target.root.mkdir()
        self._git(self.target.root, "init", "-q")

    def _git(self, where, *args):
        argv = ["git", "-C", str(where), "-c", "user.name=sfk-test", "-c", "user.email=sfk-test@example.com"]
        done = subprocess.run(argv + list(args), env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if done.returncode != 0:
            raise AssertionError("git {} が通らない\n{}".format(" ".join(args), done.stdout.decode("utf-8", "replace")))

    def _publish(self, source, message):
        """配布元 `source`（道具，目録，案内ファイル）に，窓口の他の物を足して，`origin` に commit する"""
        shutil.copytree(str(HOME / "modules"), str(source.root / "modules"))
        # 文献の PDF の置き場は，説明の 1 枚だけを写す（手元に置いた文献の PDF は，窓口に無いので，写さない）
        if (HOME / REFS_README).is_file():
            (source.root / REFS_README).parent.mkdir()
            shutil.copy(str(HOME / REFS_README), str(source.root / REFS_README))
        for file in sorted(HOME.iterdir()):
            if file.is_file() and not file.name.startswith("."):
                shutil.copy(str(file), str(source.root / file.name))
        fresh = not self.origin.exists()
        if fresh:
            self.origin.mkdir(parents=True)
            self._git(self.origin, "init", "-q")
        for entry in self.origin.iterdir():
            if entry.name != ".git":
                shutil.rmtree(str(entry)) if entry.is_dir() else entry.unlink()
        for entry in source.root.iterdir():
            if entry.is_dir():
                shutil.copytree(str(entry), str(self.origin / entry.name))
            else:
                shutil.copy(str(entry), str(self.origin / entry.name))
        self._git(self.origin, "add", "-A")
        self._git(self.origin, "commit", "-q", "-m", message)

    def publish_newer(self):
        """配布元を，新しい版に見立てた物にする"""
        source = distribution(self.case)
        set_version(source, NEWER)
        build_manifest(source)
        self._publish(source, "新しい版")

    def script(self, block):
        """マニュアルの塊を，この場で打てる形に読み替える．場の外を指す経路が在れば，打たずに失敗にする"""
        text = block.replace(self.url, "file://" + str(self.origin))
        text = re.sub(r"(?<![\w./~-])/tmp/", str(self.tmp) + "/", text)
        for line in text.splitlines():
            for word in shlex.split(line, comments=True):
                inside = word.startswith(str(self.top)) or word.startswith("file://" + str(self.top))
                if (word.startswith("/") or "://" in word) and not inside:
                    raise AssertionError("マニュアルの命令が，一時フォルダの外を指している：{}".format(line))
                if ".." in Path(word).parts:
                    raise AssertionError("マニュアルの命令が，上のフォルダを指している：{}".format(line))
        return text

    def run(self, block, cwd):
        """塊を `cwd` で打つ．途中の命令が 0 の他の終了コードで終われば，テストを失敗にする．標準出力を返す"""
        done = subprocess.run(
            ["sh", "-e", "-c", self.script(block)],
            cwd=str(cwd), env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300,
        )
        out, err = done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")
        if done.returncode != 0:
            raise AssertionError(
                "マニュアルの命令が通らない（終了コード {}）\n{}\n--- 標準出力\n{}\n--- 標準エラー\n{}".format(
                    done.returncode, block, out, err
                )
            )
        return out

    def run_section(self, body, cwd):
        """節の中の ```sh の塊を，書かれた順に打つ．塊ごとの標準出力の一覧を返す"""
        return [self.run(block, cwd) for block in fenced(body, "sh")]

    def example(self):
        """配布元の例題（モジュールの根の中，文献のファイル，文献の PDF の置き場の中，設定）の，根からの相対の経路 → 中身の SHA-256"""
        files = [file for folder in ("modules", "refs") for file in (self.origin / folder).rglob("*") if file.is_file()]
        files += [self.origin / "refs.bib", self.origin / "sfk.toml"]
        return {file.relative_to(self.origin).as_posix(): hashlib.sha256(file.read_bytes()).hexdigest() for file in files}

    def leftovers(self):
        """一時の置き場に残っている物"""
        return sorted(entry.name for entry in self.tmp.iterdir())


@NEEDS_EXAMPLE
@NEEDS_SHELL
class 書いてある命令(unittest.TestCase):
    def test_上から順に打つと_導入から削除までが通り_モジュールと設定は変わらない(self):
        body = sections(manual())
        walk = Walk(self)
        target = walk.target

        # 要る物：版を確かめる命令
        self.assertTrue(walk.run_section(body["要る物"], target.root))

        # 導入：リポジトリに，道具と案内ファイルと例題だけが置かれ，一時の置き場は残らない．既に在る物は変わらない
        mine = {".claude/settings.json": "{}\n", "README.md": "利用者の物\n"}
        for path, content in mine.items():
            target.write(path, content)
        before = {path: digest for path, digest in target.hashes().items() if not path.startswith(".git/")}
        self.assertTrue(walk.run_section(body["導入"], target.root))
        placed = {path: digest for path, digest in target.hashes().items() if not path.startswith(".git/")}
        self.assertEqual({path: placed[path] for path in before}, before)
        self.assertIn("sfk/manifest.json", placed)
        example = walk.example()
        outside = {path: digest for path, digest in placed.items() if not path.startswith("sfk/") and path not in before}
        expected = dict(example)
        expected.update({guide: placed[guide] for guide in GUIDES})
        self.assertEqual(outside, expected)
        self.assertEqual(walk.leftovers(), [])
        # 導入の節が挙げる「置かれる物」は，実際に置かれた物（根の直下の名前と，案内ファイル）と同じ
        tops = {path.split("/")[0] + ("/" if "/" in path else "") for path in example} | {"sfk/"} | set(GUIDES)
        listed = set(re.findall(r"(?m)^\| `([^`]+)` \|", body["導入"].split("### 置かれる物")[1].split("###")[0]))
        self.assertEqual(listed, tops)

        # 例題の依存図を見る：導入したリポジトリで，例題の依存図が出来る
        outputs = walk.run_section(body["例題の依存図を見る"], target.root)
        self.assertTrue(outputs)
        self.assertIn("sfk/out/graph.html", target.files("sfk/out"))
        # マニュアルが写している件数の行は，実際に出る行と同じ
        counts = [line for line in "".join(outputs).splitlines() if line.startswith("モジュール ")]
        self.assertTrue(counts, outputs)
        self.assertIn(counts[-1], body["例題の依存図を見る"])
        examples = target.run("check", "--json").json["counts"]["modules"]

        # 自分のモジュールを書く：雛形から作ったモジュールが，例題の隣で読まれ，誤りが無く，依存図が出来る
        self.assertTrue(walk.run_section(body["自分のモジュールを書く"], target.root))
        check = target.run("check", "--json")
        self.assertEqual(check.code, 0, check)
        self.assertEqual((check.json["counts"]["modules"], check.json["counts"]["errors"]), (examples + 1, 0), check)
        self.assertIn("sfk/out/graph.html", target.files("sfk/out"))
        modules = target.hashes("modules")
        # 例題のモジュールは，そのまま残っている
        self.assertEqual({path: modules[path] for path in example if path in modules}, {path: digest for path, digest in example.items() if path.startswith("modules/")})

        # 設定で変える：表示を写した sfk.toml が出来て，読める
        self.assertTrue(walk.run_section(body["設定で変える"], target.root))
        config = target.run("config", "--json")
        self.assertEqual(config.code, 0, config)
        self.assertIs(config.json["exists"], True, config)
        self.assertEqual(target.hashes("modules"), modules)
        settings = target.hashes()["sfk.toml"]
        # 文献の PDF の置き場に，利用者が，文献の PDF（見立ての物）を置く
        target.write("refs/手元の文献.pdf", b"%PDF-1.4 \x00\xff")
        papers = target.hashes("refs")
        self.assertEqual(sorted(papers), [REFS_README, "refs/手元の文献.pdf"])

        # 更新と削除：新しい版になり，消した後に残るのは，モジュールと設定と，文献のファイルと，文献の PDF の置き場だけ
        walk.publish_newer()
        blocks = fenced(body["更新と削除"], "sh")
        self.assertEqual(len(blocks), 2, "更新の塊と，削除の塊")
        walk.run(blocks[0], target.root)
        version = target.run("--version")
        self.assertEqual((version.code, version.stdout), (0, NEWER + "\n"), version)
        self.assertEqual(walk.leftovers(), [])
        self.assertEqual((target.hashes("modules"), target.hashes()["sfk.toml"]), (modules, settings))
        self.assertEqual(target.hashes("refs"), papers)
        walk.run(blocks[1], target.root)
        left = {path: digest for path, digest in target.hashes().items() if not path.startswith(".git/")}
        expected = dict(modules, **before)
        expected["sfk.toml"] = settings
        expected["refs.bib"] = example["refs.bib"]
        expected.update(papers)
        self.assertEqual(left, expected)

    def test_設定を写す命令は_既に在る設定を失わない(self):
        body = sections(manual())
        walk = Walk(self)
        walk.run_section(body["導入"], walk.target.root)
        walk.target.write("sfk.toml", 'title = "私の依存図"\n')
        walk.run_section(body["設定で変える"], walk.target.root)
        config = walk.target.run("config", "--json")
        self.assertEqual(config.code, 0, config)
        self.assertEqual(config.json["config"]["title"], "私の依存図", config)

    def test_文献のファイルを移す手順は_書いた通りに通る(self):
        body = sections(manual())
        walk = Walk(self)
        target = walk.target
        walk.run_section(body["導入"], target.root)
        # 手順が挙げる設定の行と，動かす先
        (block,) = [block.strip() for block in fenced(body["設定で変える"], "toml")]
        setting = re.fullmatch(r'bib = "([^"]+)"', block)
        self.assertTrue(setting, block)
        moved = setting.group(1)
        self.assertIn("`refs.bib` を，`{}` に動かす".format(moved), body["設定で変える"])
        # 動かしただけでは，設定の誤りで止まる
        target.path(moved).parent.mkdir(parents=True)
        target.path("refs.bib").rename(target.path(moved))
        self.assertEqual(target.run("check", "--json").code, 2)
        # 設定の行を直すと，例題が，前と同じく誤りなしで通る
        settings = target.read("sfk.toml")
        self.assertEqual(settings.count('bib = "refs.bib"'), 1, settings)
        target.write("sfk.toml", settings.replace('bib = "refs.bib"', block))
        check = target.run("check", "--json")
        self.assertEqual(check.code, 0, check)
        self.assertEqual((check.json["counts"]["errors"], check.json["counts"]["warnings"]), (0, 0), check)


class 置き場(unittest.TestCase):
    def test_導入で置かれ_目録に載る(self):
        target = Repo(self, tool=False)
        run = distribution(self).run("install", target.root)
        self.assertEqual(run.code, 0, run)
        self.assertIn(MANUAL, target.files("sfk"))
        self.assertIn(MANUAL, json.loads(target.read("sfk/manifest.json"))["files"])
        # 置かれた物は，配布元の物と同じ中身
        self.assertEqual(target.read(MANUAL), manual())


class 書いてある事(unittest.TestCase):
    def setUp(self):
        self.text = manual()

    def test_冒頭で_誰が_いつ読む文書かを_1_文か_2_文で言う(self):
        # 見出し 1 から，最初の節の手前まで：道具について聞かれた人工知能が，答える為に読む
        title, _, said = self.text.split("\n## ", 1)[0].partition("\n")
        self.assertTrue(title.startswith("# "), title)
        for word in ("マニュアル", "人工知能", "聞かれた時", "答える為に読む"):
            with self.subTest(word=word):
                self.assertIn(word, said)
        # 文は「．」で区切り，行の終わりには書かない
        lines = [line.strip().rstrip("．") for line in said.splitlines() if line.strip()]
        self.assertIn(sum(line.count("．") + 1 for line in lines), (1, 2), said)

    def test_自分を_README_と呼ばない(self):
        # v1.1.2 までの README の文を受け継いだ文書である．自分を指す時は，マニュアルと言う
        self.assertNotIn("この README", self.text)
        self.assertNotIn("README", sections(self.text)["行動から辿る"])

    def test_節が_決まった順で在る(self):
        self.assertEqual(list(sections(self.text)), SECTIONS)

    def test_テストの打ち方は_このテストの在るフォルダを指す(self):
        blocks = fenced(sections(self.text)["道具を直す"], "sh")
        lines = [line.strip() for block in blocks for line in block.splitlines() if line.strip()]
        self.assertEqual(len(lines), 1, "道具を直す節の命令は，テストの 1 行だけ（このテストは，その行を打たない）")
        words = shlex.split(lines[0])
        self.assertEqual(words[:4], ["python3", "-m", "unittest", "discover"])
        self.assertEqual(words[4], "-s")
        self.assertEqual((HOME / words[5]).resolve(), Path(__file__).resolve().parent)
        self.assertEqual(words[6:], [])

    def test_例題と共に導入した所では_配布元にだけ在る物を読むテストが落ちると断り_同梱のテストもその通り(self):
        # 「最後に `OK` と出れば，通っている」への断り．配布元にだけ在る物（README，`LICENSE`，構想）を読むテストは，
        # 例題が在る所を，配布元と見て走る（`test_example.NEEDS_EXAMPLE`）．例題と共に導入した所には，例題は在るが，
        # それらは置かれないので，何も直していなくても，落ちる．例題を置かずに導入した所では，飛ばされる
        notes = [line[2:] for line in sections(self.text)["道具を直す"].splitlines() if line.startswith("- ")]
        said = one(self, notes, "`FAILED`")
        self.assertEqual(notes.index(said), notes.index(one(self, notes, "最後に `OK` と出れば，通っている")) + 1)
        for word in (
            "例題と共に導入したリポジトリでは，何も直していなくても", "配布元のリポジトリにだけ在る物", "README", "`LICENSE`", "構想",
            "導入では置かれない", "例題を置かずに導入したリポジトリでは", "飛ばされ", "最後に `OK` と出る",
        ):
            with self.subTest(word=word):
                self.assertIn(word, said)
        # 同梱のテストの実際：導入先の同梱のテストのうち，構想の置き場を見る組（1 件）だけを，別の process で打つ
        source = with_example(self, {MARK: "# 例題に見立てた物\n", "refs.bib": "", "sfk.toml": 'bib = "refs.bib"\n'})
        for options, ending in ((("--example",), "FAILED (failures=1)"), ((), "OK (skipped=1)")):
            with self.subTest(options=options):
                target = Repo(self, tool=False)
                run = source.run("install", *options, target.root, "--json")
                self.assertEqual(run.code, 0, run)
                self.assertEqual(target.path(MARK).is_file(), bool(options))
                self.assertFalse(target.path(CONCEPT).exists())
                done = subprocess.run(
                    [sys.executable, "-m", "unittest", "test_concept.構想の置き場"],
                    cwd=str(target.path("sfk/tests")),
                    env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=120,
                )
                report = done.stderr.decode("utf-8")
                self.assertEqual(report.strip().splitlines()[-1], ending, report)
                self.assertEqual(done.returncode, 1 if options else 0, report)

    def test_書いてあるサブコマンドとオプションは_道具が受ける物(self):
        repo = Repo(self)
        forms = commands(self.text)
        self.assertEqual(
            {form[0] for form in forms},
            {"check", "graph", "stamp", "verify", "record", "config", "install", "update", "uninstall"},
        )
        assert_accepted(self, repo, forms)

    def test_引いている道具の中の物は_在る(self):
        # 文中のコードに書いた `sfk/…` の経路．出力（`sfk/out/`）は，道具を打つまで無い
        paths = set(re.findall(r"`(sfk/[^`\s<>…]*)`", self.text))
        paths = {path for path in paths if not path.startswith("sfk/out/")}
        self.assertTrue({"sfk/", "sfk/FORMAT.md", "sfk/TEMPLATE.md", "sfk/SKILL.md"} <= paths, paths)
        for path in sorted(paths):
            with self.subTest(path=path):
                self.assertTrue((HOME / path).exists())

    def test_他人のリポジトリで道具を打つ事の意味を_道具を直す節で言う(self):
        # 道具はリポジトリの持ち主が直せる，という説明の続きに置く（導入の節には置かない）
        sentence = "他人のリポジトリで道具を打つ事は，その中のコードを実行する事である"
        self.assertEqual(self.text.count(sentence), 1)
        self.assertIn(sentence, sections(self.text)["道具を直す"])

    def test_URL_は配布元の物だけで_feedback_の節が_Issues_を引く(self):
        url = source_url()
        for seen in re.findall(r"https?://[^\s`）)]+", self.text):
            with self.subTest(url=seen):
                self.assertIn(seen, (url, url + "/issues", url + CONCEPT_PAGE))
        self.assertIn("({}/issues)".format(url), sections(self.text)["feedback"])

    def test_目的の要約が_構想の在り処を_窓口の_URL_で言う(self):
        # 構想は，窓口にだけ在り，導入では置かれない（`test_concept.py`）．人工知能は，在り処を URL で伝える
        body = sections(self.text)["これは何か"]
        (line,) = [line for line in body.splitlines() if "構想" in line]
        self.assertIn("({}{})".format(source_url(), CONCEPT_PAGE), line)
        self.assertIn("導入では置かれない", line)
        self.assertFalse((HOME / "sfk" / CONCEPT).exists())

    def test_導入先に置かれる物として挙げる案内ファイルは_道具が置く_2_つ(self):
        placed = set(re.findall(r"`(\.[a-z]+/skills/[^`\s]+)`", sections(self.text)["導入"]))
        self.assertEqual(placed, set(GUIDES))

    @NEEDS_EXAMPLE
    def test_窓口の_LICENSE_は_MIT(self):
        self.assertTrue(LICENSE.is_file(), "LICENSE が無い")
        licence = LICENSE.read_bytes().decode("utf-8")
        self.assertTrue(licence.startswith("MIT License\n"))
        self.assertIn("\nCopyright (c) 2026 Takuya Yoda\n", licence)

    def test_ライセンスの節は_MIT_と言い_同梱の物のライセンスの置き場を全て挙げる(self):
        body = sections(self.text)["ライセンス"]
        self.assertIn("MIT", body)
        self.assertIn("`LICENSE`", body)
        bundled = sorted(entry.name for entry in (HOME / "sfk" / "internal" / "vendor").iterdir() if entry.is_dir())
        self.assertTrue(bundled)
        for name in bundled:
            with self.subTest(bundled=name):
                self.assertIn("`sfk/internal/vendor/{}/LICENSE`".format(name), body)

    def test_窓口にだけ在る物は_配布元の物と言い_導入先の物と取り違えさせない(self):
        # マニュアルは，導入先で読まれる．「このリポジトリ」は，読む人工知能には，導入先である
        self.assertNotIn("このリポジトリに在る物", self.text)
        what = sections(self.text)["これは何か"]
        self.assertIn("\n配布元のリポジトリに在る物\n", what)
        (example,) = [line for line in what.splitlines() if line.startswith("- 例題")]
        self.assertIn("配布元の `modules/`", example)
        self.assertIn("例題と共に導入した時は，導入先の `modules/` に置かれる", example)
        (licence,) = [line for line in sections(self.text)["ライセンス"].splitlines() if "MIT License" in line]
        self.assertIn("配布元のリポジトリの `LICENSE`", licence)
        self.assertIn("導入では置かれない", licence)
        # 道具の実際は，他のテストが見る：例題と共に導入すると，例題が置かれる（`test_install.py`）．配布元の根の
        # `LICENSE` は，例題と共に導入しても，置かれない（`test_readme.py` の `名指す経路`）

    def test_開発の文書と_個人の経路に触れない(self):
        for word in ("CLAUDE.md", "GLOSSARY.md", "/Users/", "/home/"):
            with self.subTest(word=word):
                self.assertNotIn(word, self.text)
        # `docs/` の下で指すのは，窓口の構想だけ
        self.assertEqual(set(re.findall(r"docs/[\w./-]+", self.text)), {CONCEPT})


class 依頼文(unittest.TestCase):
    """マニュアルに載せた依頼文（窓口の README と同じ文．`test_readme.py`）と，その説明"""

    def setUp(self):
        self.text = manual()
        self.body = sections(self.text)
        self.requests = requests(self.text)

    def test_依頼文の中の道具の命令は_道具が受ける物(self):
        repo = Repo(self)
        seen = sorted({form for request in self.requests for form in commands(request)})
        self.assertEqual({form[0] for form in seen}, {"install", "config", "check"})
        self.assertTrue({("install", "--example", "."), INSTALL} <= set(seen), seen)
        assert_accepted(self, repo, seen)

    def test_導入の依頼文は_依存図を作らせず_依存図の依頼文を別に持つ(self):
        installs = placing_requests(requests(self.body["導入"]))
        self.assertEqual(len(installs), 3, "例題あり，例題なし，試し用の作業フォルダ")
        # 導入の依頼文は，この節の 3 つで全てである（他に `install` を打たせるのは，修理の依頼文だけ）
        self.assertEqual(installs, install_requests(self.requests))
        for request in installs:
            with self.subTest(request=request):
                self.assertNotIn("graph", request)
                self.assertIn("`{}`".format(source_url()), request)
                self.assertIn("一時フォルダを消してください", request)
        one(self, requests(self.body["導入"]), "依存図")

    def test_道具を置く依頼文は_サンドボックスに止められた命令を_サンドボックスの外で打ち直させる(self):
        # 案内ファイルの置き場 `.agents/` への書き込みと，そこからの削除は，Codex のサンドボックスが止める．依頼文は
        # 「止まった時は，出た文をそのまま教えてください」と言うので，この 1 文が無いと，Codex は，サンドボックスの外で
        # 打ち直さずに止まる（v1.1.3 の実機の確かめで見た）．外で打ち直す時に，Codex は「サンドボックスの外で打ってよいか」を
        # 尋ねる．尋ねられた利用者が承認してよい事は，「導入」の節が言う（修理の依頼文については，「修理」の節も言う．
        # 下の `修理の節` の組が見る）
        placing = placing_requests(self.requests)
        self.assertEqual(len(placing), 4, "導入の 3 つと，修理")
        for request in placing:
            with self.subTest(request=request):
                self.assertIn("ただし，サンドボックスに止められた命令は，サンドボックスの外で打ち直してください", request)
                # 他の訳で止まった時に，出た文をそのまま伝えさせる事は，保つ
                self.assertIn("出た文をそのまま教えてください", request)
        self.assertIn("「サンドボックスの外で打ってよいか」と尋ねた時も，承認する", self.body["導入"])

    def test_聞き方の依頼文は_先にスキルの本文を読ませ_知りたい事を書き込む形で_マニュアルを読んで答えると添える(self):
        # 質問の文だけでは，人工知能が，案内ファイルからスキルの本文に進まず，マニュアルにも届かない回が在った
        # （v1.1.3 の実機の確かめで見た）．依頼文は，先に，スキルの本文を名指して読ませる．スキルの本文が，質問を
        # マニュアルへ送る（`test_skill_manual.py`）
        after = subsections(self.body["導入"])["導入の後"]
        request = one(self, requests(after), "<知りたい事>")
        self.assertEqual(
            request,
            "`{}` を読んで，柔らかい形式化の道具（`sfk/`）について教えてください：<知りたい事>．ファイルは変更しないでください".format(SKILL),
        )
        # 聞き方の依頼文は，文書の全体で，この 1 つである
        self.assertEqual(one(self, self.requests, "<知りたい事>"), request)
        (line,) = [line for line in after.splitlines() if "`<知りたい事>`" in line]
        for word in ("このマニュアルを読んで答える", "書かれていない事は，書かれていないと答える"):
            with self.subTest(word=word):
                self.assertIn(word, line)

    def test_削除の依頼文は_消える物の一覧を_まとめずに_ファイルにも写さずに_そのまま見せさせる(self):
        # 消える物の一覧は，長い（道具の物の全て）．「先に，消える物の一覧を見せてください」だけでは，人工知能が，一覧を
        # 種類ごとの表と個数にまとめて見せ，一覧そのものは，リポジトリの外のファイルに写した回が在った（v1.1.3 の
        # 実機の確かめで見た）
        request = uninstall_request(self, self.requests)
        self.assertIn(request, self.body["更新と削除"])
        (shown,) = [sentence for sentence in request.split("．") if "一覧" in sentence]
        self.assertEqual(shown, "先に，消える物の一覧を，まとめたり，ファイルに写したりせずに，そのまま見せてください")
        # 打つ命令は，依頼文に書かない．スキルの本文の「削除」が言い，そこでも，一覧は，そのまま見せる
        self.assertEqual(commands(request), [])
        self.assertIn("消える物の一覧を，そのまま利用者に見せる", sections((HOME / SKILL).read_bytes().decode("utf-8"))["削除"])

    def test_属性と段の依頼文は_設定だけを編集させ_検査の結果をそのまま伝えさせる(self):
        config = Repo(self).run("config", "--json")
        self.assertEqual(config.code, 0, config)
        for table, others in (("[[attribute]]", ()), ("[[level]]", ("[[method]]", "level", "[verify]"))):
            with self.subTest(table=table):
                request = table_request(self, requests(self.body["設定で変える"]), table)
                # 変えたい事を書き込む所が，1 つ在る
                self.assertEqual(len(re.findall(r"<例：[^<>]+>", request)), 1, request)
                for word in ("`python3 sfk config`", "`python3 sfk config --help`", "`sfk.toml` だけ", "`python3 sfk check`"):
                    self.assertIn(word, request)
                for word in ("モジュールは変更しないでください", "直さずに", "結果をそのまま教えてください"):
                    self.assertIn(word, request)
                # 名指す設定の表と項目は，道具の表示に在る
                for word in (table,) + others:
                    self.assertIn("`{}`".format(word), request)
                    self.assertRegex(config.json["toml"], r"(?m)^{}( =|$)".format(re.escape(word)))

    def test_使われている属性と方法を消した時に出ると言う警告は_道具が出す物(self):
        notes = [line for line in self.body["設定で変える"].splitlines() if line.startswith("- ") and "警告（`" in line]
        codes = [re.search(r"警告（`([a-z-]+)`）", line).group(1) for line in notes]
        self.assertEqual(codes, ["attribute-unknown", "verification-method-unknown"])
        repo = Repo(self)
        module(repo, "甲", attribute="- 結果", author="- 甲野, 手計算, 2026-12-18")
        config = repo.run("config", "--json").json
        shown = config["toml"]
        # 属性「結果」と，方法「手計算」を消した設定
        for name, key in (("結果", "attribute"), ("手計算", "method")):
            shown, count = re.subn(r'\[\[{}\]\]\nname = "{}"\n(?:\w+ = "[^"\n]*"\n)*\n'.format(key, name), "", shown)
            self.assertEqual(count, 1, (name, shown))
        repo.write("sfk.toml", shown)
        run = repo.run("check", "--json")
        self.assertEqual(run.code, 0, run)
        for code in codes:
            with self.subTest(code=code):
                self.assertEqual(len(found(run, code)), 1, run)
        # 方法が設定に無い行は，最も低い段に数えられる
        (entry,) = run.json["modules"]
        self.assertEqual(entry["confidence"]["author"], config["config"]["level"][0]["name"], run)

    def test_段と方法を消して_verify_の語が方法に当たらなくなった時に止まると言う自動検証は_道具が止める(self):
        # 依頼文は，検査を打たせる前に，`[verify]` の語が方法に当たらなくなる事を，直させずに，伝えさせる
        request = table_request(self, requests(self.body["設定で変える"]), "[[level]]")
        (asked,) = [sentence for sentence in request.split("．") if "`[verify]`" in sentence]
        for word in ("`python3 sfk config` の表示", "直さずに", "教えてください"):
            with self.subTest(word=word):
                self.assertIn(word, asked)
        self.assertLess(request.find(asked), request.find("済んだら `python3 sfk check`"), request)
        # 箇条は，その時に，その符号の自動検証が，何も書かずに止まると言う
        notes = [line for line in self.body["設定で変える"].splitlines() if line.startswith("- ")]
        note = one(self, notes, "`[verify]` の語が，どの方法にも当たらなくなる時")
        (stopped,) = re.findall(r"自動検証（([^（）]+)）が，何も書かずに，終了コード (\d) で止まり", note)
        self.assertEqual(stopped, ("`verify` と `record` の `--method`", "2"))
        self.assertIn("止まった時の文が，直し方を言う", note)
        # 道具の実際：依頼文の通りに，段「数値実験」と，その段を指す方法を消した設定
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1")
        shown = repo.run("config", "--json").json["toml"]
        shown, levels = re.subn(r'\[\[level\]\]\nname = "数値実験"\n(?:\w+ = "[^"\n]*"\n)*\n', "", shown)
        shown, methods = re.subn(r'\[\[method\]\]\nname = "[^"\n]+"\nlevel = "数値実験"\n\n', "", shown)
        self.assertEqual((levels, methods), (1, 2), shown)
        self.assertIn('[verify]\nderivation = "手計算"\nnumerical = "数値実験"\n', shown)
        repo.write("sfk.toml", shown)
        # 検査と依存図は，止まらない
        for name in ("check", "graph"):
            self.assertEqual(repo.run(name, "--json").code, 0, name)
        # 何も書かない：モジュールの根の下（検証の行と検証レポート）も，出力先（検証の資料の置き場）も，変わらない
        before = repo.hashes("modules"), repo.files("sfk/out")
        for name in ("verify", "record"):
            with self.subTest(command=name):
                run = repo.run(name, "甲", "--method", "numerical", "--json")
                self.assertEqual((run.code, run.json["item"]), (2, "verify.numerical"), run)
                # 止まった時の文は，直す所（`[verify]` の語か，方法）を言う
                for word in ("`[verify]`", 'numerical = "<語>"', "`[[method]]`"):
                    self.assertIn(word, run.json["reason"], run)
                self.assertEqual((repo.hashes("modules"), repo.files("sfk/out")), before)
        # 語が方法に当たる符号の自動検証は，動く
        self.assertEqual(repo.run("verify", "甲", "--method", "derivation", "--json").code, 0)

    def test_移動の依頼文は_設定の行や_sfk_toml_が無い時に足させ_足せば_移した先が読まれる(self):
        # 例題の設定に `modules` の行は無く，例題を置かずに導入した所に `sfk.toml` は無い．在る行を直す形では頼まない
        request = move_request(self, requests(self.body["設定で変える"]))
        self.assertIn("（行や `sfk.toml` が無ければ，足す）", request)
        self.assertNotIn("直してください", request)
        moved = dict(moves(request))
        self.assertEqual(sorted(moved), ["modules/", "refs.bib", "refs/"], request)
        # 道具の実際：`sfk.toml` が無いリポジトリで，依頼文の移す先に，モジュールと文献の一覧と文献の PDF が在る．
        # モジュールは，文献の PDF だけの文献（文献の一覧に key が無い）を引く
        repo = Repo(self)
        self.assertIs(repo.run("config", "--json").json["exists"], False)
        module(repo, "甲", root=moved["modules/"].rstrip("/"), references="- 手元の文献")
        repo.write(moved["refs.bib"], "")
        repo.write(moved["refs/"] + "手元の文献.pdf", b"%PDF-1.4 \x00\xff")
        self.assertEqual(repo.run("check", "--json").code, 2)
        # `sfk.toml` を足して，3 つの行を書くと，移した先が読まれる（例題の設定が在る所から移す時は，`test_readme.py` が見る）
        places = write_moved_settings(self, repo, request)
        run = repo.run("check", "--json")
        self.assertEqual(run.code, 0, run)
        self.assertEqual((run.json["counts"]["modules"], run.json["counts"]["errors"]), (1, 0), run)
        (read,) = run.json["modules"][0]["references"]
        self.assertEqual(read["file"], places["refs"] + "/手元の文献.pdf", run)


class 修理の節(unittest.TestCase):
    """節「修理」：壊れた道具を消して，導入し直す依頼文と，消える物の注意書き"""

    def setUp(self):
        self.body = sections(manual())["修理"]
        self.request = repair_request(self, requests(self.body))

    def test_依頼文は_固定した手順の命令を_全て_その順に書く(self):
        # 固定した手順の命令は，`test_repair.py` が直に打つ物
        request = self.request
        # 手順の 1 と 2：道具のフォルダと，案内ファイルのフォルダ 2 つを消す
        removed = [path for code in quoted(request) if code.startswith("rm -rf ") for path in code.split()[2:]]
        self.assertEqual(tuple(removed), REMOVED)
        # 手順の 3：配布元を取り，例題を置かない導入を打ち，取った物を消す．済んだら，検査を打つ
        self.assertEqual(commands(request), [INSTALL, ("check",)])
        url = "`{}`".format(source_url())
        words = ("`rm -rf sfk`", "`rm -rf .", url, "sfk install", "一時フォルダを消", "`python3 sfk check`")
        order = [request.find(word) for word in words]
        self.assertNotIn(-1, order, request)
        self.assertEqual(order, sorted(order), request)
        # 利用者の物には触れさせない．止まった時に，更新に替えさせない（同じ版への更新は，何も変えずに止まる）
        for word in ("`modules/`", "`sfk.toml`", "`refs.bib`", "変更しないでください", "`update`", "出た文をそのまま"):
            with self.subTest(word=word):
                self.assertIn(word, request)

    def test_依頼文に_消える物の注意書きを添える(self):
        (line,) = [line for line in self.body.split(self.request, 1)[1].splitlines() if line.startswith("注意")]
        for word in ("`sfk/` の中", "直した物", "足した物", "不合格の検証レポート", "消える", "写"):
            with self.subTest(word=word):
                self.assertIn(word, line)

    def test_尋ねられる事と_承認してよい事を言う(self):
        # v1.1.3 の実機の確かめで見た事：Claude Code は，依頼文の 2 の `rm -rf`（`.claude/` の下を消す）を，その命令を許す
        # 規則が在っても，尋ねた．Codex は，依頼文の 2 と 4（案内ファイルの置き場 `.agents/` の下を消す所と，そこに書く所）を，
        # サンドボックスに止められて，外で打ち直した（外で打ち直す時に，「サンドボックスの外で打ってよいか」を尋ねる）
        notes = [line[2:] for line in self.body.splitlines() if line.startswith("- ")]
        asked = one(self, notes, "承認")
        for word in (
            "Claude Code は，依頼文の 2 の `rm -rf`", "許す規則が在っても", "`.claude/` の下を消す",
            "Codex は，依頼文の 2 と 4", "`.agents/`", "サンドボックスに止められた時", "サンドボックスの外で打ち直し",
            "「サンドボックスの外で打ってよいか」", "承認してよい",
        ):
            with self.subTest(word=word):
                self.assertIn(word, asked)
        # 依頼文の 2 と 4 は，案内ファイルのフォルダを消す命令と，配布元の `install` である
        steps = dict(re.findall(r"^(\d)\. (.*)$", self.request, re.M))
        self.assertIn("`rm -rf .claude/skills/soft-formalization .agents/skills/soft-formalization`", steps["2"])
        self.assertIn("sfk install .`", steps["4"])

    def test_変わらない物と_更新では直らない事と_端末での打ち方を言う(self):
        notes = [line[2:] for line in self.body.splitlines() if line.startswith("- ")]
        kept = one(self, notes, "変わらない物")
        for word in ("モジュール", "文献のファイル", "`sfk.toml`", "`verification/`"):
            with self.subTest(word=word):
                self.assertIn(word, kept)
        stuck = one(self, notes, "修理にならない")
        for word in ("`install`", "何も書かずに止まる", "`update`", "同じ版"):
            with self.subTest(word=word):
                self.assertIn(word, stuck)
        self.assertIn("端末", one(self, notes, "人工知能に頼まずに"))
        # 修理の命令は，依頼文の中にだけ書く（```sh の塊は，上から打つ通しが打つ）
        self.assertEqual(fenced(self.body, "sh"), [])

    def test_壊れた道具の_uninstall_は動かず_配布元の_update_は動いて止まると言い_道具もその通り(self):
        (said,) = [line for line in self.body.splitlines() if "道具を通さずに消す" in line]
        # 壊れた道具で打つ `uninstall` は，動かない．`update` は，配布元の道具で打つので，動く
        self.assertIn("その `uninstall` も動かない", said)
        self.assertNotIn("`update` も `uninstall` も動かない", said)
        self.assertIn("`update` は，配布元の道具で打つので動く", said)
        (same,) = re.findall(r"同じ版の時は，「([^」]+)」と言って，何も変えずに止まり", said)
        self.assertIn("新しい版の時は，壊れたファイルを，利用者が直したファイルとして挙げ，残すか上書きするかを尋ねて止まる", said)
        # 道具の実際：入口を消した導入先で打つ
        source = distribution(self)
        target = Repo(self, tool=False)
        self.assertEqual(source.run("install", target.root).code, 0)
        target.path(ENTRY).unlink()
        before = target.hashes()
        stuck = target.run("uninstall")
        self.assertNotEqual(stuck.code, 0, stuck)
        self.assertEqual(stuck.stdout, "", stuck)
        # 同じ版の配布元の `update`：マニュアルが引く文を言って，何も変えずに止まる
        run = source.run("update", target.root, "--json")
        self.assertEqual(run.code, 2, run)
        self.assertIn(same, run.json["reason"], run)
        # 新しい版の配布元の `update`：消えた入口を，直したファイルとして挙げて，何も変えずに止まる
        set_version(source, NEWER)
        build_manifest(source)
        run = source.run("update", target.root, "--json")
        self.assertEqual((run.code, run.json["modified"], run.json["undecided"]), (2, [ENTRY], [ENTRY]), run)
        self.assertEqual(target.hashes(), before)

    def test_未だ定まっていないと言う所は_残っていない(self):
        self.assertNotIn("未だ定まっていない", manual())


class 読む支え(unittest.TestCase):
    """上のテストと，README のテストが頼る読み方が，食い違いを見逃さない事"""

    def test_依頼文は_text_の塊のうち_頼む物だけ(self):
        text = "```text\n甲を検査してください\n```\n- 箇条\n\n  ```text\n  乙を見せてください\n  ```\n```text\n誤り 0 件\n```\n```sh\necho ください\n```\n"
        self.assertEqual(requests(text), ["甲を検査してください", "乙を見せてください"])


if __name__ == "__main__":
    unittest.main()
