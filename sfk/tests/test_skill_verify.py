"""スキルの本文（`sfk/SKILL.md`）の「自動検証」の節

守る範囲：6（文書が，道具と食い違わない事．スキルの本文 `sfk/SKILL.md` の「自動検証」の節）と，1（保つ接点．案内ファイル 2 つの中身）

節が言う通りに道具を打って（`verify` → 出力の経路に検証レポートを書く → `record`），節が言う欄・引数・出力が，
実際に在る事を確かめる．別の文脈の人工知能は呼ばない（その代わりに，テストが検証レポートを書く）．
見るのは CLI の外側（終了コード，標準出力，JSON）と，配る文書の文字だけである
"""
import hashlib
import re
import unittest

from sample import module
from support import GUIDES, Repo, distribution
from test_documents import SKILL, commands_in
from verifying import write_report

SECTION = "自動検証"


def sections_of(text):
    """文書を，見出し 2 の名前 → 中身 に分ける"""
    found, current = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            current = found.setdefault(line[3:].strip(), [])
        elif current is not None:
            current.append(line)
    return {name: "\n".join(body) for name, body in found.items()}


def handed(section):
    """節が，別の文脈に渡せと言う文（節の中の，引用の行）"""
    return "\n".join(line.strip()[1:].strip() for line in section.splitlines() if line.strip().startswith(">"))


class 自動検証の節(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(self)
        self.body = self.repo.read(SKILL)
        self.sections = sections_of(self.body)
        self.section = self.sections.get(SECTION, "")

    def test_いつ使うかと_何を打つかに_自動検証が在り_節が在る(self):
        self.assertIn(SECTION, self.sections["いつ使うか"])
        rows = [line for line in self.sections["何を打つか"].splitlines() if line.startswith("| " + SECTION)]
        self.assertEqual(len(rows), 1, self.sections["何を打つか"])
        self.assertIn("「{}」".format(SECTION), rows[0])
        self.assertIn(SECTION, self.sections)

    def test_人が確かめた検証を行にする節は_そのまま在る(self):
        # v1.0 の「検証の記録」の節．人が確かめた検証は，印を写して，手で行にする
        self.assertEqual([name for name, _options in commands_in(self.sections["検証の記録"])], ["stamp", "check"])

    def test_verify_を打ち_別の文脈の後に_record_を打つ(self):
        named = commands_in(self.section)
        self.assertEqual([name for name, _options in named], ["verify", "record"])
        self.assertEqual(dict(named)["verify"], ["--json"])
        self.assertEqual(dict(named)["record"], ["--method"])
        # 確かめ方を選ぶ引数と，選べる符号
        self.assertRegex(self.section, r"`--method <[^>`]+>`")
        for name in ("verify", "record"):
            self.assertRegex(self.repo.run(name, "--help").stdout, r"(?m)^  --method\b")

    def test_節が言う通りに打つと_合格まで通る(self):
        module(self.repo, "sum-of-odd-numbers", derivation="- 段 1")
        run = self.repo.run("verify", "sum-of-odd-numbers", "--json")
        self.assertEqual(run.code, 0, run)
        pair = run.json["pairs"][0]
        # 節が名指す欄は，全て，用意した組に在る
        # （`true` `false` と，方法の符号の他の，英小文字だけの語）
        named = set(re.findall(r"`([a-z_]+)`", self.section.split("\n2. ")[0]))
        fields = named - {"true", "false", "derivation", "numerical", "literature"}
        self.assertLessEqual({"pairs", "prepared", "module", "method", "material", "report", "procedure"}, fields)
        self.assertEqual(fields - set(pair) - set(run.json), set(), run)
        self.assertIs(pair["prepared"], True, run)
        # 別の文脈に渡す文の，替える所は，その欄の 3 つの経路
        places = re.findall(r"<([a-z]+)>", handed(self.section))
        self.assertEqual(sorted(places), ["material", "procedure", "report"])
        # 別の文脈の代わりに，渡された 3 つを読んだと書いた検証レポートを，渡された経路に書く
        write_report(self.repo, pair, read="\n".join("- " + pair[place] for place in places))
        run = self.repo.run("record", pair["module"], "--method", pair["method"])
        self.assertEqual(run.code, 0, run)
        self.assertTrue(run.stdout.startswith("合格："), run)

    def test_節が言う符号は_verify_が受ける(self):
        codes = re.findall(r"`(derivation|numerical|literature)`", self.section)
        self.assertEqual(sorted(codes), ["derivation", "literature", "numerical"])
        module(self.repo, "甲", derivation="- 段 1")
        for code in codes:
            with self.subTest(method=code):
                run = self.repo.run("verify", "甲", "--method", code, "--json")
                self.assertIn(run.code, (0, 1), run)

    def test_外された組は_節が言う欄に_理由の文を持つ(self):
        module(self.repo, "甲")  # 導出が「なし」
        run = self.repo.run("verify", "甲", "--method", "derivation", "--json")
        self.assertEqual(run.code, 1, run)
        pair = run.json["pairs"][0]
        self.assertIs(pair["prepared"], False, run)
        self.assertIn("`why`", self.section)
        self.assertTrue(pair["why"], run)

    def test_不合格の出力は_欠けの項目を_検証レポートの文のまま並べる(self):
        # 節は，record の出力を言い換えずに伝えよと言う．その出力に，欠けの項目がそのまま在る
        module(self.repo, "甲", derivation="- 段 1")
        pair = self.repo.run("verify", "甲", "--json").json["pairs"][0]
        write_report(self.repo, pair, undefined="- 記号 $x$ の定義が無い", hidden="- 段 1 が，小さい角度を仮定している")
        run = self.repo.run("record", "甲", "--method", "derivation")
        self.assertEqual(run.code, 1, run)
        self.assertTrue(run.stdout.startswith("不合格："), run)
        for item in ("記号 $x$ の定義が無い", "段 1 が，小さい角度を仮定している"):
            self.assertIn(item, run.stdout)

    def test_別の文脈の起こし方を_両方の製品について言う(self):
        # 実機で確かめた指定．Claude Code は会話を継がない種類を名指し，Codex は継がない事を引数で渡す
        for word in ("general-purpose", "fork", "spawn_agent", "fork_turns", '"none"'):
            self.assertIn(word, self.section)

    def test_合否の規則を書かない(self):
        # 合否は道具が導く．スキルの本文は，検証レポートの節（どれが「なし」なら合格か）に触れない
        module(self.repo, "甲", derivation="- 段 1")
        pair = self.repo.run("verify", "甲", "--json").json["pairs"][0]
        names = re.findall(r"(?m)^## (.+?)\s*$", self.repo.read(pair["report"]))
        self.assertEqual(len(names), 8, names)
        for name in names:
            with self.subTest(section=name):
                self.assertNotIn(name, self.body)


class 案内ファイル(unittest.TestCase):
    def test_2_つとも_v1_0_の時から変わっていない(self):
        # 自動検証は，スキルの本文に節を足すだけで，案内ファイルを変えない．値は，v1.0 の案内ファイルの SHA-256
        source = distribution(self)
        for guide in GUIDES:
            with self.subTest(guide=guide):
                self.assertEqual(
                    hashlib.sha256(source.path(guide).read_bytes()).hexdigest(),
                    "62c39f601bc9cb49233983199481a6cdf6c7358b24093d7dd88453a2ac4fc254",
                )


if __name__ == "__main__":
    unittest.main()
