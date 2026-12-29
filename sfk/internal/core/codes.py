"""検査の結果の符号：全ての符号と，その区分と文を，ここの 1 か所に置く

検査の結果は 1 件ずつ，区分（誤り・警告・情報），変わらない英字の符号，モジュール，ファイル，
日本語の文を持つ（下の `Finding`）．機械（`--json` を読む人工知能や自動化）は，符号で結果の
種類を見分ける．文の言い回しは直してよいが，**符号は版を跨いで変えない**

符号を足す時は，下の一覧の，主題が合う塊に 1 つ足す

    名前 = _code(区分, "英字の符号", "日本語の文．直し方まで言う．{語} には，結果を作る時の語が入る")

符号は「何が-どう悪い」の形の，英小文字と `-` で書く．同じ符号を 2 度書くと，道具は動かない
（読み込みの時に止まる）ので，重複は残らない

検査の部品は，次のようにして結果を作る

    from core import codes

    findings.append(codes.SECTION_MISSING.at(module, section="主張"))   # モジュールについての結果
    findings.append(codes.ATTACHED_IMAGE_MISSING.at_file(module, "modules/甲/note.md", name="図.png"))  # モジュールの，正本の他のファイル
    findings.append(codes.FOLDER_WITHOUT_MODULE.at_path("modules/下書き/", name="下書き"))  # その他

`module` は，読み取ったモジュール（`modules.py` の `Module`．`.name` と `.path` を使う）
"""

import re

# 区分．`--json` には，この英字が出る．並びは，重い順
ERROR = "error"
WARNING = "warning"
INFO = "info"
SEVERITIES = (ERROR, WARNING, INFO)

# 区分の日本語の名前（人向けの出力と，検査結果の文書に出る）
SEVERITY_NAMES = {ERROR: "誤り", WARNING: "警告", INFO: "情報"}


class Finding:
    """検査の結果の 1 件

    - `severity`：区分（`ERROR` `WARNING` `INFO`）
    - `code`：変わらない英字の符号
    - `module`：モジュール名．モジュールについての結果でない時は `None`
    - `file`：見るべきファイル（フォルダの時は `/` で終わる）．リポジトリの根からの相対で，区切りは `/`
    - `text`：日本語の文．直し方まで言う
    """

    def __init__(self, code, module, file, text):
        self.severity = code.severity
        self.code = code.code
        self.module = module
        self.file = file
        self.text = text

    def as_json(self):
        return {
            "severity": self.severity,
            "code": self.code,
            "module": self.module,
            "file": self.file,
            "text": self.text,
        }


class Code:
    """符号の 1 つ．作るのは，下の `_code` だけ"""

    def __init__(self, severity, code, text):
        self.severity = severity
        self.code = code
        self.text = text

    def at(self, module, **words):
        """モジュール（`.name` と `.path` を持つ物）についての結果を作る"""
        return Finding(self, module.name, module.path, self.text.format(**words))

    def at_file(self, module, path, **words):
        """モジュールの，正本の他のファイル（添付の `.md` など）についての結果を作る．`path` は根からの相対の経路"""
        return Finding(self, module.name, path, self.text.format(**words))

    def at_path(self, path, **words):
        """モジュールでない物（読まなかったフォルダなど）についての結果を作る"""
        return Finding(self, None, path, self.text.format(**words))


# 全ての符号．書いた順
ALL = []


def _code(severity, code, text):
    if severity not in SEVERITIES:
        raise ValueError("知らない区分：{}".format(severity))
    if any(known.code == code for known in ALL):
        raise ValueError("符号が重複している：{}".format(code))
    ALL.append(Code(severity, code, text))
    return ALL[-1]


def count(findings, severity):
    """結果の一覧のうち，その区分の件数"""
    return sum(1 for finding in findings if finding.severity == severity)


def listing():
    """全ての符号の一覧（`check --help` に出す）．1 行が，符号，区分，文の最初の 1 文"""
    width = max(len(code.code) for code in ALL)
    lines = []
    for code in ALL:
        first = re.sub(r"\{\w+\}", "…", code.text.split("．")[0])
        lines.append("  {}  {}  {}".format(code.code.ljust(width), SEVERITY_NAMES[code.severity], first))
    return "\n".join(lines)


# ---------------------------------------------------------------------------------------
# 符号の一覧．主題ごとの塊に分けて書く．塊の並びは，モジュールの書式の節の順
# ---------------------------------------------------------------------------------------

# ---- フォルダと正本 ----

FOLDER_WITHOUT_MODULE = _code(
    WARNING,
    "folder-without-module",
    "フォルダ `{folder}` に .md は在りますが，正本 `{name}.md` が無いので，モジュールとして読みませんでした．"
    "モジュールにするなら，正本のファイル名を `{name}.md` にしてください",
)
MODULE_DUPLICATE = _code(
    ERROR,
    "module-duplicate",
    "同じ名前のモジュールが 2 つ在ります（フォルダ `{first}` と `{second}`）．後の方は読みませんでした．"
    "どちらかのモジュール名（フォルダ名と正本のファイル名と見出し 1）を変えてください",
)
MODULE_NOT_UTF8 = _code(
    ERROR,
    "module-not-utf8",
    "正本を UTF-8 として読めません．読めない所を飛ばして検査しました．UTF-8 で保存し直してください",
)
PREFIX_MISMATCH = _code(
    WARNING,
    "prefix-mismatch",
    "フォルダ名 `{folder}` の接頭辞が，属性「{attribute}」と違います．フォルダ名を `{want}` に変えるか，"
    "節「属性」を直してください",
)

# ---- 見出し 1 と節 ----

TITLE_MISSING = _code(
    WARNING,
    "title-missing",
    "見出し 1 が有りません．正本の先頭に `# {name}` と書いてください",
)
TITLE_MISMATCH = _code(
    WARNING,
    "title-mismatch",
    "見出し 1（`{title}`）がモジュール名と違います．見出し 1 を `# {name}` に直すか，"
    "フォルダ名と正本のファイル名を見出し 1 に合わせてください",
)
TEXT_BEFORE_SECTIONS = _code(
    WARNING,
    "text-before-sections",
    "見出し 1 と最初の節の間の文は読みません：{text}．どれかの節の中に移してください",
)
SECTION_MISSING = _code(
    ERROR,
    "section-missing",
    "節「{section}」が有りません．`## {section}` を足してください．{hint}",
)
SECTION_EMPTY = _code(
    WARNING,
    "section-empty",
    "節「{section}」が見出しだけで，中身が有りません．「{none}」と同じに読みました．"
    "空である事は「{none}」と書いてください（書き忘れと見分ける為）",
)
SECTION_DUPLICATE = _code(
    ERROR,
    "section-duplicate",
    "節「{section}」が 2 つ在ります．後の方は読みませんでした．1 つにまとめてください",
)
SECTION_UNKNOWN = _code(
    INFO,
    "section-unknown",
    "節「{section}」は書式に無い節です．在ってよいですが，検査と依存図では読みません",
)

# ---- 属性と要約 ----

ATTRIBUTE_EMPTY = _code(
    WARNING,
    "attribute-empty",
    "節「属性」が空です．設定に在る属性（{known}）のどれか 1 つを書いてください",
)
ATTRIBUTE_UNKNOWN = _code(
    WARNING,
    "attribute-unknown",
    "属性「{attribute}」は設定に有りません．設定に在る属性（{known}）のどれかに直すか，"
    "sfk.toml の `[[attribute]]` に足してください",
)
ATTRIBUTE_MULTIPLE = _code(
    WARNING,
    "attribute-multiple",
    "節「属性」に項目が {count} 個在ります．最初の物を使いました．属性は 1 つだけ書いてください",
)
SUMMARY_MULTIPLE = _code(
    WARNING,
    "summary-multiple",
    "節「要約」に項目が {count} 個在ります．最初の物を使いました．要約は 1 つにまとめてください",
)

# ---- 前提と依存 ----

PREMISE_OUTSIDE_LIST = _code(
    WARNING,
    "premise-outside-list",
    "前提の箇条書きの外に在る名前（{names}）は，参照として読みません．他のモジュールを前提にする時は，"
    "箇条書きの行（`- `）に書いてください",
)
PREMISE_EXTRA_TEXT = _code(
    WARNING,
    "premise-extra-text",
    "前提の行のうち，モジュール名の他の文は読みません：{text}．参照の行にはモジュール名だけを書き，"
    "文は別の行に分けてください",
)
PREMISE_UNKNOWN = _code(
    ERROR,
    "premise-unknown",
    "前提 `{name}` という名前のモジュールが有りません．線は引きませんでした．名前を直すか，"
    "そのモジュールを作ってください．参照でない語は，バッククォートで囲まずに書きます",
)
PREMISE_SELF = _code(
    ERROR,
    "premise-self",
    "前提に自分自身（`{name}`）が在ります．線は引きませんでした．その行を消してください",
)
PREMISE_DUPLICATE = _code(
    WARNING,
    "premise-duplicate",
    "前提 `{name}` が 2 回在ります．1 回にしてください",
)
DEPENDENCY_CYCLE = _code(
    ERROR,
    "dependency-cycle",
    "依存が循環しています：{cycle}（矢印は，前提から，それを使うモジュールへ）．"
    "どれかの前提を外して，循環を断ってください",
)

# ---- 本文（要約・前提・導出・主張） ----

IMAGE_MISSING = _code(
    ERROR,
    "image-missing",
    "本文の画像のファイルが有りません：`{name}`．ファイルをモジュールのフォルダに置くか，"
    "画像の経路（正本のフォルダからの相対）を直してください",
)
TABLE_MATH_PIPE = _code(
    WARNING,
    "table-math-pipe",
    "表の中の数式に `|` が直に書かれています：{math}．表の区切りに取られて数式が崩れるので，"
    "`\\vert` `\\lvert` `\\rvert` `\\mid`（`\\|` は `\\Vert`）で書いてください",
)

# ---- 検証（著者検証・第三者検証） ----

VERIFICATION_OUTSIDE_LIST = _code(
    WARNING,
    "verification-outside-list",
    "節「{section}」の，箇条書きの外の行は読みません：{text}．検証は，箇条書きの行（`- 検証者, 方法`）に書いてください．"
    "検証の対象にしない時も，行の形で `- 検証者, {not_applicable}` と書きます",
)
VERIFICATION_NO_METHOD = _code(
    WARNING,
    "verification-no-method",
    "節「{section}」の行に方法が無いので，読みませんでした：{text}．`- 検証者, 方法` の形で，方法を書いてください",
)
VERIFICATION_MALFORMED = _code(
    WARNING,
    "verification-malformed",
    "節「{section}」の行が「検証者, 方法」の形でありません：{text}．行の全体を方法として読みました．"
    "`- 検証者, 方法` の形に直してください",
)
VERIFICATION_METHOD_UNKNOWN = _code(
    WARNING,
    "verification-method-unknown",
    "節「{section}」の方法「{method}」は，設定のどの方法にも当たりません．最も低い段（{lowest}）としました．"
    "設定に在る方法（{known}）を含む語で書くか，sfk.toml の `[[method]]` に足してください",
)
VERIFICATION_STALE = _code(
    WARNING,
    "verification-stale",
    "節「{section}」の行（{text}）の検証の印 {stamp} が，今の内容の印 {current} と食い違います．"
    "検証の後に，このモジュールの前提か主張，または前提が参照するモジュールの主張が変わりました．"
    "この行は確度に数えていません．今の内容を確かめ直してから，行の日付と印を書き換えてください"
    "（今の印は `python3 sfk stamp {name}` でも表示できます）",
)
VERIFICATION_FILE_MISSING = _code(
    WARNING,
    "verification-file-missing",
    "節「{section}」の行が引くファイルが有りません：`{name}`．検証の行の方法の中の，バッククォートで囲んだ所は，"
    "モジュールのフォルダからの相対の経路として読みます．この行は，今まで通り確度に数えています．"
    "ファイルを置くか，経路を直してください．ファイルを指す語でなければ，バッククォートを外してください",
)
VERIFICATION_FILE_OUTSIDE_MODULES = _code(
    WARNING,
    "verification-file-outside-modules",
    "節「{section}」の行が引くファイル `{name}` が，絶対の経路か，`..` でモジュールの根の外へ出る経路で書かれています．"
    "ファイルは，モジュールのフォルダの中に置いて，そこからの相対の経路で書いてください．"
    "依存図の頁は，この経路をそのまま持つので，出力先を公開すると，頁からフォルダの階層が読めます",
)
VERIFICATION_REPORT_OUTDATED = _code(
    INFO,
    "verification-report-outdated",
    "節「{section}」の行が引く検証レポート（`{name}`）の後に，検証の資料が変わりました．"
    "検証レポートの指紋 {then} が，今の検証の資料の指紋 {now} と食い違います．検証レポートは，変わる前の内容"
    "（このモジュールの属性・要約・前提・導出・主張・文献の節，上流のモジュールの主張，引いた文献の項目，"
    "本文に貼った画像）の記録です．行の確度への数え方は，変えていません．今の内容を確かめ直す時は，"
    "自動検証を打ち直してください（`python3 sfk verify {target}`）",
)
VERIFICATION_REPORT_UNCHECKED = _code(
    INFO,
    "verification-report-unchecked",
    "節「{section}」の行が引く検証レポート（`{name}`）が，今の検証の資料の記録かを，確かめられませんでした．"
    "今の検証の資料の指紋を作れません：{why}",
)

# ---- 添付 ----

ATTACHMENT_OUTSIDE_LIST = _code(
    WARNING,
    "attachment-outside-list",
    "節「添付」の，箇条書きの外の行は読みません：{text}．添付は，箇条書きの行（`- 説明 `ファイル名``）に書いてください",
)
ATTACHMENT_NO_FILE = _code(
    WARNING,
    "attachment-no-file",
    "添付の行にファイル名が有りません：{text}．ファイル名をバッククォートで囲んで書いてください",
)
ATTACHMENT_MISSING = _code(
    ERROR,
    "attachment-missing",
    "添付のファイルが有りません：`{name}`．ファイルをモジュールのフォルダに置くか，節「添付」の行を直してください",
)
ATTACHMENT_OUTSIDE_MODULES = _code(
    WARNING,
    "attachment-outside-modules",
    "添付 `{name}` が，絶対の経路か，`..` でモジュールの根の外へ出る経路で書かれています．"
    "添付は，モジュールのフォルダの中に置いて，そこからの相対の経路で書いてください．"
    "依存図の頁は，この経路をそのまま持つので，出力先を公開すると，頁からフォルダの階層が読めます",
)
ATTACHED_IMAGE_MISSING = _code(
    WARNING,
    "attached-image-missing",
    "添付の節か検証の行が引く .md の中の画像のファイルが有りません：`{name}`．その .md の頁で，この画像が欠けます．"
    "ファイルを置くか，画像の経路（その .md の在るフォルダからの相対）を直してください",
)
ATTACHED_PAGE_OUTSIDE_MODULES = _code(
    INFO,
    "attached-page-outside-modules",
    "添付の節か検証の行が引く .md（`{name}`）は，モジュールの根の外に在るので，頁にしません．"
    "依存図のリンクは，元のファイルを開きます．"
    "頁にするなら，モジュールのフォルダの中に置いてください",
)
ATTACHED_PAGE_UNREADABLE = _code(
    INFO,
    "attached-page-unreadable",
    "添付の節か検証の行が引く .md（`{name}`）は，読めないので（{why}），頁にしません．"
    "依存図のリンクは，元のファイルを開きます．"
    "頁にするなら，{fix}",
)
ATTACHED_PAGE_PATH_CONFLICT = _code(
    INFO,
    "attached-page-path-conflict",
    "添付の節か検証の行が引く .md（`{name}`）は，頁の経路（`{path}`）が，他の頁（`{other}`）と，ファイルとフォルダで"
    "重なるので，頁にしません．依存図のリンクは，元のファイルを開きます．頁にするなら，.md かフォルダの名前を変えてください",
)

# ---- 文献 ----

REFERENCE_OUTSIDE_LIST = _code(
    WARNING,
    "reference-outside-list",
    "節「文献」の，箇条書きの外の行は読みません：{text}．文献は，箇条書きの行（`- key`）に，"
    ".bib の key を 1 つずつ書いてください",
)
REFERENCE_NOT_ONE_KEY = _code(
    WARNING,
    "reference-not-one-key",
    "文献の行が key 1 つの形でないので，読みませんでした：{text}．1 行に，.bib の key を 1 つだけ書いてください"
    "（複数の文献は行を分け，説明の文は書きません）",
)
REFERENCE_DUPLICATE = _code(
    WARNING,
    "reference-duplicate",
    "文献 `{key}` が 2 回在ります．1 回にしてください",
)
BIB_NOT_CONFIGURED = _code(
    ERROR,
    "bib-not-configured",
    "文献を引いていますが（{keys}），設定に `bib` が無く，文献の PDF のフォルダ（`{refs}`）にも，その名前の PDF が"
    "有りません．sfk.toml に `bib = \"文献の .bib の経路\"` を書くか（経路は，リポジトリの根からの相対），"
    "そのフォルダの直下に，文献の PDF を `<名前>.pdf` の名前で置いてください（名前に `/` か `\\` が在る時は，"
    "PDF を探しません）．文献を引かないなら，節「文献」を「なし」にします",
)
BIB_NOT_UTF8 = _code(
    ERROR,
    "bib-not-utf8",
    "文献の .bib を UTF-8 として読めません．読めない所を飛ばして読みました．UTF-8 で保存し直してください",
)
REFERENCE_UNKNOWN = _code(
    ERROR,
    "reference-unknown",
    "文献 `{key}` が，文献の .bib（`{bib}`）にも，文献の PDF のフォルダ（`{refs}`）にも有りません．"
    "key を直すか，.bib にその文献を足すか，そのフォルダの直下に，文献の PDF を `<名前>.pdf` の名前で"
    "置いてください（名前に `/` か `\\` が在る時は，PDF を探しません）",
)
REFERENCE_NO_LINK = _code(
    INFO,
    "reference-no-link",
    "文献 `{key}` に，リンクにできる欄（doi・eprint・url）が有りません．在れば，.bib に足してください",
)
