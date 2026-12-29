"""手順の文書（`sfk/` の中の 1 枚）が言う扱い：検証する人工知能が，回と製品に依らずに，同じ扱いをする為の物

守る範囲：6（文書が，道具と食い違わない事．手順の文書 `sfk/VERIFYING.md`）と，3（合否の規則．手順の文書が言う通りに書いた検証レポートの合否）

検証者の名，作業の置き場に作る物の名前，量の符号と値の範囲，Web の読み方，書誌を引く為の頁，
読めなかった文献．手順の文書が言う事と，道具が実際にする事が，食い違わない事を確かめる．
`verify` を打ち，手順の文書が言う通りに書いた検証レポートで `record` を打つ（人工知能は呼ばない）．
見るのは CLI の外側（終了コード，標準出力の JSON，書かれたファイル）と，配る文書の文字だけである

人工知能の判断そのもの（この文書で，扱いの揺れが減るか）は，ここでは試さない
"""
import re
import unittest

from sample import module
from support import Repo
from test_material import DEFINITIONS, cited, group_saying, groups, material
from verifying import prepare, record, section, under_modules, write_report


def said(body, start):
    """手順の文書の，`start` で始まる箇条書きの 1 行．丁度 1 つである事を確かめる"""
    found = [line for line in body.splitlines() if line.lstrip().startswith("- " + start)]
    if len(found) != 1:
        raise AssertionError("「{}」で始まる箇条書きが，丁度 1 つでない：{}".format(start, found))
    return found[0]


def quoted(text):
    """文の中の，バッククォートで囲んだ語の一覧．書かれた順"""
    return re.findall(r"`([^`]+)`", text)


def examples(line):
    """検証者の名を言う行が，例に挙げる名の一覧．例は，「…：`名`，`名` の形」と書かれる"""
    listed = re.search(r"：(.+?) の形", line)
    if not listed:
        raise AssertionError("行に，「…：`名`，`名` の形」の例が無い：{}".format(line))
    return quoted(listed.group(1))


def literature(case):
    """文献を 1 つ引くモジュール「甲」（`test_material.py` の `cited`）で `verify` を打ち，リポジトリと，`literature` の組を返す

    導出が「なし」で，文献を引くので，方法は，既定で `literature` になる
    """
    repo = cited(case)
    pair = prepare(case, repo, "甲")
    case.assertEqual(pair["method"], "literature", pair)
    return repo, pair


def how_literature(body):
    """手順の文書の，`literature` の進め方（見出し 3 の下．次の見出し 2 の手前まで）"""
    return body.split("\n### literature\n", 1)[1].split("\n## ", 1)[0]


# 読めなかった文献についての事柄を書く節（`write_report` の引数の名前）と，そこに書く中身
UNREAD = {
    "reservations": "- 他の文献の本文を読めなかった",
    "unverified": "- 文献の本文を読めなかった",
}


def unread(case, where):
    """読めなかった文献の通し：`literature` の検証レポートの節 `where` に，読めなかった文献についての事柄（`UNREAD`）を書いて，`record` を打つ

    - `reservations`（留保）に書くと，合格して（終了コード 0，欠けは無い），著者検証の行になる
    - `unverified`（確かめられなかった事）に書くと，不合格で（終了コード 1，欠けは `matter-unverified` だけ），モジュールの根の下は変わらない

    を確かめて，リポジトリと，`verify` の組と，`record` の `Run` を返す
    """
    repo, pair = literature(case)
    before = under_modules(repo)
    write_report(repo, pair, **{where: UNREAD[where]})
    run = record(repo, "甲", "literature")
    verdict = (run.code, run.json["passed"], [defect["code"] for defect in run.json["defects"]])
    if where == "reservations":
        case.assertEqual(verdict, (0, True, []), run)
        case.assertEqual(section(repo, "甲", "著者検証"), run.json["row"], run)
    else:
        case.assertEqual(verdict, (1, False, ["matter-unverified"]), run)
        case.assertEqual(under_modules(repo), before, run)
    return repo, pair, run


class 手順の文書(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(self)
        module(self.repo, "甲", derivation="- 段 1")
        self.pair = prepare(self, self.repo, "甲")
        self.body = self.repo.read(self.pair["procedure"])


class 検証者の名(手順の文書):
    def test_例に挙げる名は_モデルの系列と名前と版で_その通りに書いた検証レポートは_行にその通りに書かれる(self):
        line = said(self.body, "検証者には")
        for word in ("環境に示された", "モデルの正式な名", "系列・名前・版", "そのまま写す"):
            self.assertIn(word, line)
        names = examples(line)
        self.assertEqual(names, ["Claude Fable 5.2", "GPT-6.2 Sol"])
        for who in names:
            with self.subTest(who=who):
                repo = Repo(self)
                module(repo, "甲", derivation="- 段 1")
                write_report(repo, prepare(self, repo, "甲"), who=who)
                run = record(repo, "甲")
                self.assertEqual((run.code, run.json.get("problem")), (0, None), run)
                self.assertTrue(run.json["row"].startswith("- {}, ".format(who)), run)
                self.assertEqual(section(repo, "甲", "著者検証"), run.json["row"])

    def test_会社の名と_操作する道具の名は_書かないと言う(self):
        line = said(self.body, "検証者には")
        left_out = line.split(" の形", 1)[1]
        self.assertIn("書かない", left_out)
        for word in ("会社の名", "操作する道具の名と版", "`OpenAI`", "`Claude Code`", "`Codex`"):
            self.assertIn(word, left_out)
        # 前の言い方（製品の名を，検証者に含める）は，残っていない
        self.assertNotIn("製品とモデルの名", self.body)
        # 行として読めなくなる文字を使わない事は，今のままである
        for word in ("括弧", "カンマ", "バッククォート", "識別子の添え書き"):
            self.assertIn(word, line)


class 作業の置き場に作る物の名前(手順の文書):
    def test_4_つの語で始めないと言い_訳を添え_道具が用意する物の名前も_その形に当たらない(self):
        line = said(self.body, "作業の置き場に自分で作る物の名前を")
        words = quoted(line.split("で始めない", 1)[0])
        self.assertEqual(sorted(words), ["analysis", "findings", "report", "summary"])
        self.assertIn("大文字と小文字を問わない", line)
        # 訳：製品の一部の版が，その名前の物への書き込みを止める
        self.assertRegex(line, r"製品の一部の版が，[^．]*`\.md`[^．]*書き込みを止める")
        # 道具が作業の置き場に用意する物（検証の資料と，検証レポートの雛形）は，文書が言う形に当たらない
        starts = re.compile(r"^(?:{})".format("|".join(re.escape(word) for word in words)), re.IGNORECASE)
        for method in ("derivation", "numerical"):
            pair = prepare(self, self.repo, "甲", "--method", method)
            made = [path for path in self.repo.files("sfk/out") if path.startswith(pair["workspace"] + "/")]
            self.assertEqual(sorted(made), sorted([pair["material"], pair["report"]]))
            for path in made:
                self.assertIsNone(starts.match(path.split("/")[-1]), path)


class 量の符号と値の範囲(手順の文書):
    def test_隠れた仮定に数えると言い_定義に添えた値の範囲は_上流のどこに在っても使えると言う(self):
        line = said(self.body, "モジュールが導入した量の符号と値の範囲")
        counted, excepted = line.split("ただし", 1)
        self.assertIn("隠れた仮定に数える", counted)
        for word in ("記号の定義に添えて書かれた値の範囲", "定義の一部", "上流のどのモジュールの主張に在っても", "直接の前提でなくても"):
            self.assertIn(word, excepted)
        self.assertRegex(excepted, r"前提に書かれている物として使える$")
        # 直接の前提でない上流の主張も，定義に添えた値の範囲ごと，検証の資料に入っている（定義を引く為の区分）
        repo = Repo(self)
        module(repo, "上", claim="棒の長さを $l$（$l > 0$）とする")
        module(repo, "中", premises="- `上`", claim="中の主張")
        module(repo, "下", premises="- `中`", derivation="- 段 1")
        self.assertIn("棒の長さを $l$（$l > 0$）とする", group_saying(self, material(self, repo, "下"), DEFINITIONS))

    def test_定義に添えた値の範囲は_対象のモジュールの主張と_書式に無い節に在っても使えると言い_どちらも検証の資料に入る(self):
        line = said(self.body, "モジュールが導入した量の符号と値の範囲")
        excepted = line.split("ただし", 1)[1]
        for word in ("対象のモジュールの主張", "「対象のモジュールの，書式に無い節」"):
            self.assertIn(word, excepted)
        # 書式に無い節の使い方を言う行も，定義に添えた値の範囲を，隠れた仮定に数える物から除く
        beside = said(self.body, "資料の「対象のモジュールの，書式に無い節」は，前提ではない")
        self.assertRegex(beside, r"条件や仮定（記号の定義に添えて書かれた値の範囲を除く）を拠り所にしていれば，隠れた仮定に数える$")
        # 対象のモジュールの主張と，書式に無い節は，定義に添えた値の範囲ごと，検証の資料に入っている
        repo = Repo(self)
        module(repo, "甲", derivation="- 段 1", claim="棒の長さを $l$（$l > 0$）とする", extra="\n## 記号\n振幅を $a$（$a > 0$）とする\n")
        text = material(self, repo, "甲")
        self.assertIn("棒の長さを $l$（$l > 0$）とする", text)
        (group,) = [group for group in groups(text) if "振幅を $a$（$a > 0$）とする" in group]
        self.assertIn("書式に無い節", group.splitlines()[0])


class 文献と突き合わせない物(手順の文書):
    def test_定義に添えた値の範囲は_文献と突き合わせる対象にせず_文献に無くても_確かめられなかった事に書かないと言う(self):
        line = said(how_literature(self.body), "記号の定義に添えて書かれた値の範囲")
        for word in ("モジュールが置いた条件", "文献と突き合わせる対象にしない"):
            self.assertIn(word, line)
        self.assertIn("文献に同じ記述が無くても，「確かめられなかった事」に書かない．", line)
        # 文献の設定と食い違う時は，今まで通り，欠けになる
        self.assertRegex(line, r"文献の設定と食い違う時だけ，「再現できなかった段」に書く$")
        # 定義に添えた値の範囲を，定義の一部として使えると言う行と，同じ言い方である
        self.assertIn("記号の定義に添えて書かれた値の範囲", said(self.body, "モジュールが導入した量の符号と値の範囲"))


class Web_の頁(手順の文書):
    def test_頁を取得する道具で読み_命令を打って読まないと言う(self):
        line = said(self.body, "Web の頁は")
        self.assertIn("頁を取得する道具で読む", line)
        self.assertIn("`curl` などの命令を打って読まない", line)

    def test_書誌を引く為の頁を読んでよいと言い_そこを読んだと書いた検証レポートは_記録できる(self):
        line = said(self.body, "書誌が実在する事を確かめる為に")
        self.assertRegex(line, r"を読んでよい．")
        hosts = quoted(line)
        self.assertEqual(hosts, ["doi.org", "api.crossref.org", "arxiv.org"])
        # 「読んだファイル」には，今まで通り，開いた URL の全てを書く
        self.assertRegex(line, r"「読んだファイル」には，[^．]*開いた URL の全てを書く")
        repo, pair = literature(self)
        # 開いた URL の見立て（DOI は仮の物で，`.bib` の項目とは合わせていない）
        opened = [pair["procedure"], pair["material"], pair["report"]] + ["https://{}/10.1000/182".format(host) for host in hosts]
        write_report(repo, pair, read="\n".join("- " + item for item in opened))
        run = record(repo, "甲", "literature")
        self.assertEqual((run.code, run.json["defects"]), (0, []), run)


class 読めなかった文献(手順の文書):
    def setUp(self):
        super().setUp()
        self.part = how_literature(self.body)

    def test_主張の全てを読めた文献で確かめられた時は_留保に書くと言い_そう書いた検証レポートは_行になる(self):
        line = said(self.part, "主張の全てを，読めた文献で確かめられた時は")
        for word in ("読めなかった他の文献についての事柄", "本文を読めなかった事", "書誌の一部を突き合わせられなかった事"):
            self.assertIn(word, line)
        self.assertRegex(line, r"を，「留保」に書く$")
        repo, _pair, run = unread(self, "reservations")
        self.assertEqual(run.json["reservations"], [UNREAD["reservations"][2:]], run)
        # 読めなかった文献についての事柄は，記録した検証レポートの「留保」に残る
        self.assertIn("## 留保\n\n" + UNREAD["reservations"], repo.read(run.json["report"]))

    def test_書誌を全く引けなかった他の文献も_留保に書くと言い_実在を確かめていないと書いた検証レポートは_行になる(self):
        line = said(self.part, "主張の全てを，読めた文献で確かめられた時は")
        self.assertIn("書誌を全く引けなかった事", line)
        told = said(self.part, "書誌を全く引けなかった文献を「留保」に書く時は")
        (wording,) = re.findall(r"，「([^」]+)」と書く$", told)
        self.assertEqual(wording, "書誌を引けず，実在を確かめていない")
        repo, pair = literature(self)
        item = "- 他の文献の 1 つは，" + wording
        write_report(repo, pair, reservations=item)
        run = record(repo, "甲", "literature")
        self.assertEqual((run.code, run.json["passed"], run.json["defects"]), (0, True, []), run)
        self.assertEqual(run.json["reservations"], [item[2:]], run)
        self.assertEqual(section(repo, "甲", "著者検証"), run.json["row"], run)

    def test_確かめられなかった所が在る時は_今まで通り_確かめられなかった事に書くと言い_そう書いた検証レポートは_行にならない(self):
        line = said(self.part, "主張のうち，読めた文献で確かめられなかった所が在る時は")
        self.assertRegex(line, r"を，「確かめられなかった事」に書く$")
        unread(self, "unverified")

    def test_読んでいない物を合ったと書かない事と_書誌の食い違いの扱いは_今のままである(self):
        self.assertIn("- 読んでいない物を，合ったと書かない\n", self.part)
        line = said(self.part, "題・著者・年が項目と合わない所と")
        self.assertRegex(line, r"は，「再現できなかった段」に書く$")



# 文献の PDF の見立て．道具は中身を読まないので，任意のバイトでよい
PDF = b"%PDF-1.4 stand-in"


def with_pdf(case, references="- Kou:2020ab", pdfs=("Kou:2020ab",)):
    """文献の PDF を置いたリポジトリで，文献を引くモジュール「甲」に `verify` を打つ．リポジトリと，`literature` の組を返す"""
    repo = cited(case, references=references)
    for name in pdfs:
        repo.write("refs/{}.pdf".format(name), PDF)
    pair = prepare(case, repo, "甲")
    case.assertEqual(pair["method"], "literature", pair)
    return repo, pair


class 文献の_PDF(手順の文書):
    """手順の文書が，文献の PDF について言う 6 つ（読んでよい物，本文は PDF で読む，読む手段，取り出した文と画像を
    書かない，文献のファイルに項目が無い文献，題・著者・年が合わない時）と，道具がする事が，食い違わない事"""

    def setUp(self):
        super().setUp()
        self.part = how_literature(self.body)

    def test_読んでよい物に_資料の区分に並んだ_PDF_を挙げ_それを読んだと書いた検証レポートは_記録できる(self):
        allowed = self.body.split("\n## 読んでよい物\n", 1)[1].split("\n## ", 1)[0]
        listed = [line for line in allowed.splitlines() if line.startswith("- ")][:6]
        # 挙げる数は，文書が言う数と同じで，その 1 つが，検証の資料の区分の名前（`verify` が実際に書く見出し）を言う
        self.assertIn("開いてよいのは，次の 6 つだけである", allowed)
        repo, pair = with_pdf(self)
        (heading,) = [line[3:] for line in repo.read(pair["material"]).splitlines() if line.startswith("## ") and "PDF" in line]
        (line,) = [line for line in listed if "PDF" in line]
        self.assertIn("「{}」".format(heading), line)
        # 資料の区分に並んだ経路を，「読んだファイル」に書いた検証レポートは，記録できる
        (path,) = re.findall(r"`(refs/[^`]+)`", groups(repo.read(pair["material"]))[-1])
        opened = [pair["procedure"], pair["material"], pair["report"], path]
        write_report(repo, pair, read="\n".join("- " + item for item in opened))
        run = record(repo, "甲", "literature")
        self.assertEqual((run.code, run.json["defects"], run.json["no_pdf"]), (0, [], []), run)

    def test_本文は_PDF_で読み_書誌の実在は_今と同じく_Web_で引くと言う(self):
        line = said(self.part, "「読んでよい文献の PDF」に PDF が在る文献は")
        self.assertIn("本文を，その PDF で読む", line)
        self.assertRegex(line, r"書誌が実在する事は，[^．]*Web で[^．]*引く")

    def test_読む手段は_製品に任せ_命令を打ってよいと言い_読めなかった時に書く節を言う(self):
        line = said(self.part, "PDF を読む手段は")
        self.assertIn("問わない", line)
        self.assertRegex(line, r"`pdftotext` などの命令を打ってよい")
        self.assertRegex(line, r"読めなかった時は，[^．]*「留保」か「確かめられなかった事」に書く")
        # Web の頁を命令で読まない事は，今のままである
        self.assertIn("`curl` などの命令を打って読まない", said(self.body, "Web の頁は"))

    def test_取り出した文と画像を_作業の置き場にも_リポジトリの中にも_書かないと言う(self):
        line = said(self.body, "文献の PDF から取り出した文と画像を")
        for word in ("作業の置き場にも", "リポジトリの中にも", "書かない"):
            self.assertIn(word, line)
        # 訳：作業の置き場の物は，検証レポートと共に，モジュールのフォルダに残る事が在る
        self.assertRegex(line, r"作業の置き場の物は，[^．]*モジュールのフォルダに残る")

    def test_項目が無い文献は_PDF_から読んだ書誌を確かめた事に_突き合わせていない事を留保に書くと言い_そう書いた検証レポートは_行になる(self):
        line = said(self.part, "「文献の項目」に項目が無い文献は")
        self.assertRegex(line, r"題・著者・年を，PDF から読んで，「確かめた事」に書")
        self.assertRegex(line, r"項目と突き合わせていない事を，「留保」に書く")
        # 文献のファイルに項目が無く，文献の PDF だけが在る文献：資料の「文献の項目」は「なし」で，PDF の経路は並ぶ
        repo, pair = with_pdf(self, references="- memo-2024", pdfs=("memo-2024",))
        text = repo.read(pair["material"])
        self.assertRegex(text, r"(?m)^### memo-2024\n\nなし$")
        self.assertIn("`refs/memo-2024.pdf`", groups(text)[-1])
        reserved = "- memo-2024 は，書誌の項目が無く，題・著者・年を項目と突き合わせていない"
        write_report(
            repo,
            pair,
            read="- {}\n- refs/memo-2024.pdf".format(pair["material"]),
            checked="- memo-2024 の題・著者・年を，PDF の 1 頁から読んだ",
            reservations=reserved,
        )
        run = record(repo, "甲", "literature")
        self.assertEqual((run.code, run.json["passed"], run.json["defects"]), (0, True, []), run)
        self.assertEqual(run.json["reservations"], [reserved[2:]], run)
        self.assertEqual(section(repo, "甲", "著者検証"), run.json["row"], run)

    def test_PDF_の題と著者と年が_項目と合わない時は_再現できなかった段に書くと言い_そう書いた検証レポートは_行にならない(self):
        line = said(self.part, "PDF の題・著者・年が，項目と合わない時も")
        self.assertRegex(line, r"「再現できなかった段」に書く$")
        repo, pair = with_pdf(self)
        before = under_modules(repo)
        write_report(repo, pair, failed="- Kou:2020ab の PDF の題が，項目の題と合わない")
        run = record(repo, "甲", "literature")
        self.assertEqual((run.code, [defect["code"] for defect in run.json["defects"]]), (1, ["step-unreproduced"]), run)
        self.assertEqual(under_modules(repo), before, run)


if __name__ == "__main__":
    unittest.main()
