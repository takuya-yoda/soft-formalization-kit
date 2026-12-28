"""窓口の README と LICENSE：道具の 1 つ上に在る `README.md` と `LICENSE`

守る範囲：6（文書が，道具と食い違わない事．README と LICENSE），5（導入・更新・削除が，利用者の物を変えない事．README の命令を上から打つ通し），1（保つ接点．テストを打つ行，案内ファイル 2 つの経路，`refs.bib`）

README に書いた命令が，書いた通りに通る事を確かめる．README の ```sh の塊を，節ごとに，
書かれた順に，一時フォルダの中でそのまま打つ（下の `Walk`）．見るのは，終了コードと，
書かれたファイルと，道具の `--json` だけである

README と LICENSE は，例題と同じく，窓口にだけ在る．例題が無い所（道具を導入しただけの
リポジトリなど）では，ここのテストは全て飛ばす

README を書く時の決まり（このテストが頼る物）

- 読む人が端末で打つ命令は，```sh の塊に書く．塊は，上から順に打てば通る形にする
- 打って試せない命令（ブラウザを開く命令など）と，出力の例は，```sh の塊に書かない
  （文中のコードか，```text の塊に書く）
- 配布元の URL は，スキルの本文（`sfk/SKILL.md`）の物と同じにする．一時の置き場は
  `/tmp/` の下に書く．テストは，この 2 つを一時フォルダの中の物に読み替えて打つ
- 絶対の経路は，`/tmp/` の下の物の他に書かない（書くと，テストは打たずに失敗する）
"""
import hashlib
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from support import GUIDES, Repo, build_manifest, distribution, set_version
from test_documents import SKILL, commands_in, fenced
from test_example import HOME, NEEDS_EXAMPLE

README = HOME / "README.md"
LICENSE = HOME / "LICENSE"

# README の節（見出し 2）．この順で在る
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
    "道具を直す",
    "feedback",
    "ライセンス",
]

# 新しい版に見立てた配布元の版
NEWER = "99.0.0"

NEEDS_SHELL = unittest.skipUnless(
    os.name == "posix" and shutil.which("sh") and shutil.which("git"), "sh か git が無い"
)


def readme():
    """README の全文．無ければ，テストを失敗にする"""
    if not README.is_file():
        raise AssertionError("例題の在る所（窓口）に README.md が無い：{}".format(README))
    return README.read_bytes().decode("utf-8")


def sections(text):
    """README の，見出し 2 の名前 → その節の本文．書かれた順．囲まれたコードの中の `## ` は見出しにしない"""
    found = {}
    name, fence = None, False
    for line in text.splitlines(True):
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and line.startswith("## "):
            name = line[3:].strip()
            found[name] = ""
        elif name is not None:
            found[name] += line
    return found


def source_url():
    """配布元の URL（スキルの本文に 1 つだけ在る）"""
    urls = re.findall(r"https?://[^\s`）)]+", (HOME / SKILL).read_bytes().decode("utf-8"))
    assert len(urls) == 1, urls
    return urls[0]


class Walk:
    """README の命令を打つ場．全てが 1 つの一時フォルダの中に在り，テスト（`case`）が終わると消える

    - `origin`：配布元．窓口の代わりの git のリポジトリ（道具，目録，案内ファイル，例題，README，LICENSE）
    - `home`：読む人が居る所．ここで窓口を clone する
    - `target`：道具を導入するリポジトリ（`home` の下の，空の git のリポジトリ）
    - README の `/tmp/` は `tmp` に，配布元の URL は `origin` の `file://` の URL に読み替える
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
        """README の塊を，この場で打てる形に読み替える．場の外を指す経路が在れば，打たずに失敗にする"""
        text = block.replace(self.url, "file://" + str(self.origin))
        text = re.sub(r"(?<![\w./~-])/tmp/", str(self.tmp) + "/", text)
        for line in text.splitlines():
            for word in shlex.split(line, comments=True):
                inside = word.startswith(str(self.top)) or word.startswith("file://" + str(self.top))
                if (word.startswith("/") or "://" in word) and not inside:
                    raise AssertionError("README の命令が，一時フォルダの外を指している：{}".format(line))
                if ".." in Path(word).parts:
                    raise AssertionError("README の命令が，上のフォルダを指している：{}".format(line))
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
                "README の命令が通らない（終了コード {}）\n{}\n--- 標準出力\n{}\n--- 標準エラー\n{}".format(
                    done.returncode, block, out, err
                )
            )
        return out

    def run_section(self, body, cwd):
        """節の中の ```sh の塊を，書かれた順に打つ．塊ごとの標準出力の一覧を返す"""
        return [self.run(block, cwd) for block in fenced(body, "sh")]

    def example(self):
        """配布元の例題（モジュールの根の中，文献のファイル，設定）の，根からの相対の経路 → 中身の SHA-256"""
        files = [file for file in (self.origin / "modules").rglob("*") if file.is_file()]
        files += [self.origin / "refs.bib", self.origin / "sfk.toml"]
        return {file.relative_to(self.origin).as_posix(): hashlib.sha256(file.read_bytes()).hexdigest() for file in files}

    def leftovers(self):
        """一時の置き場に残っている物"""
        return sorted(entry.name for entry in self.tmp.iterdir())


@NEEDS_EXAMPLE
@NEEDS_SHELL
class 書いてある命令(unittest.TestCase):
    def test_上から順に打つと_導入から削除までが通り_モジュールと設定は変わらない(self):
        body = sections(readme())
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
        # README が写している件数の行は，実際に出る行と同じ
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

        # 更新と削除：新しい版になり，消した後に残るのは，モジュールと設定だけ
        walk.publish_newer()
        blocks = fenced(body["更新と削除"], "sh")
        self.assertEqual(len(blocks), 2, "更新の塊と，削除の塊")
        walk.run(blocks[0], target.root)
        version = target.run("--version")
        self.assertEqual((version.code, version.stdout), (0, NEWER + "\n"), version)
        self.assertEqual(walk.leftovers(), [])
        self.assertEqual((target.hashes("modules"), target.hashes()["sfk.toml"]), (modules, settings))
        walk.run(blocks[1], target.root)
        left = {path: digest for path, digest in target.hashes().items() if not path.startswith(".git/")}
        expected = dict(modules, **before)
        expected["sfk.toml"] = settings
        expected["refs.bib"] = example["refs.bib"]
        self.assertEqual(left, expected)

    def test_設定を写す命令は_既に在る設定を失わない(self):
        body = sections(readme())
        walk = Walk(self)
        walk.run_section(body["導入"], walk.target.root)
        walk.target.write("sfk.toml", 'title = "私の依存図"\n')
        walk.run_section(body["設定で変える"], walk.target.root)
        config = walk.target.run("config", "--json")
        self.assertEqual(config.code, 0, config)
        self.assertEqual(config.json["config"]["title"], "私の依存図", config)

    def test_文献のファイルを移す手順は_書いた通りに通る(self):
        body = sections(readme())
        walk = Walk(self)
        target = walk.target
        walk.run_section(body["導入"], target.root)
        # 手順が挙げる設定の行と，動かす先
        (block,) = [block.strip() for block in fenced(body["設定で変える"], "toml")]
        found = re.fullmatch(r'bib = "([^"]+)"', block)
        self.assertTrue(found, block)
        moved = found.group(1)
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

    def test_テストの打ち方は_このテストの在るフォルダを指す(self):
        blocks = fenced(sections(readme())["道具を直す"], "sh")
        lines = [line.strip() for block in blocks for line in block.splitlines() if line.strip()]
        self.assertEqual(len(lines), 1, "道具を直す節の命令は，テストの 1 行だけ（このテストは，その行を打たない）")
        words = shlex.split(lines[0])
        self.assertEqual(words[:4], ["python3", "-m", "unittest", "discover"])
        self.assertEqual(words[4], "-s")
        self.assertEqual((HOME / words[5]).resolve(), Path(__file__).resolve().parent)
        self.assertEqual(words[6:], [])


@NEEDS_EXAMPLE
class 書いてある事(unittest.TestCase):
    def setUp(self):
        self.text = readme()

    def test_節が_決まった順で在る(self):
        self.assertEqual(list(sections(self.text)), SECTIONS)

    def test_書いてあるサブコマンドとオプションは_道具が受ける物(self):
        repo = Repo(self)
        found = commands_in(self.text)
        self.assertEqual(
            {name for name, _options in found},
            {"check", "graph", "stamp", "verify", "record", "config", "install", "update", "uninstall"},
        )
        for name, options in found:
            with self.subTest(command=name, options=options):
                usage = repo.run(name, "--help")
                self.assertEqual(usage.code, 0, usage)
                for option in options:
                    self.assertRegex(usage.stdout, r"(?m)^  (?:-\w, )?{}\b".format(re.escape(option)))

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
        for found in re.findall(r"https?://[^\s`）)]+", self.text):
            with self.subTest(url=found):
                self.assertIn(found, (url, url + "/issues"))
        self.assertIn("({}/issues)".format(url), sections(self.text)["feedback"])

    def test_導入先に置かれる物として挙げる案内ファイルは_道具が置く_2_つ(self):
        placed = set(re.findall(r"`(\.[a-z]+/skills/[^`\s]+)`", sections(self.text)["導入"]))
        self.assertEqual(placed, set(GUIDES))

    def test_ライセンスは_MIT_で_同梱の物のライセンスの置き場を全て挙げる(self):
        self.assertTrue(LICENSE.is_file(), "LICENSE が無い")
        licence = LICENSE.read_bytes().decode("utf-8")
        self.assertTrue(licence.startswith("MIT License\n"))
        self.assertIn("\nCopyright (c) 2026 Takuya Yoda\n", licence)
        body = sections(self.text)["ライセンス"]
        self.assertIn("MIT", body)
        self.assertIn("`LICENSE`", body)
        bundled = sorted(entry.name for entry in (HOME / "sfk" / "internal" / "vendor").iterdir() if entry.is_dir())
        self.assertTrue(bundled)
        for name in bundled:
            with self.subTest(bundled=name):
                self.assertIn("`sfk/internal/vendor/{}/LICENSE`".format(name), body)

    def test_開発の文書と_個人の経路に触れない(self):
        for word in ("docs/", "CLAUDE.md", "GLOSSARY.md", "/Users/", "/home/"):
            with self.subTest(word=word):
                self.assertNotIn(word, self.text)


if __name__ == "__main__":
    unittest.main()
