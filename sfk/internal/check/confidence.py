"""確度と検証の印：検証の節（著者検証・第三者検証）の行を読み，印を今の内容と比べて，モジュールの確度を導く

入口は 3 つである．検査が使う `analyse(modules, cfg)`，自動検証が使う `method_word(cfg, code)`（下の
「自動検証が行に書く方法の語」），記録の部品が，置き換える行を見分ける為に使う `split_row(項目)`
（検証の行の 1 項目を，検証者と，その後ろに分ける．行の読み方を，この部品の 1 か所に置く為の入口である）

    from check import confidence

    findings = confidence.analyse(found.modules, cfg)
    findings   検査の結果（`codes.py` の `Finding`）の一覧

`analyse` は，各々のモジュールの，次の 3 つの属性を埋める（属性は `modules.py` の `Module` が宣言していて，
読み取りの時点では `None`）．鍵は，下の `KINDS` の `author`（著者検証）と `third`（第三者検証）である

    module.verification   {"author": [Row, …], "third": [Row, …]}   検証の行を読んだ結果．書かれた順
    module.confidence     {"author": 名前, "third": 名前}            確度．段の名前か，対象外の名前
    module.stamp          "@a1b2c3d4"                                今の検証の印

確度は，人が書く物ではない．検証の行から，次のように導く（著者検証と第三者検証で別々に）

- 数える行の段のうち，最も高い段
- 数える行が無ければ，最も低い段（設定の `[[level]]` の先頭）
- 数える行が対象外だけなら，対象外

段・方法・対象外は，設定（`cfg.levels` `cfg.methods` `cfg.not_applicable`）に従う

検証の行の読み方

- 行は「`- 検証者, 方法`」．区切りは，半角か全角のカンマ
- 後ろに，任意の欄を足せる：`- 検証者, 方法, 2026-12-18, @a1b2c3d4`．欄は形で見分ける．
  `YYYY-MM-DD` は日付，`@` と 16 進 8 桁は検証の印．行の末尾から見て，この形に合う欄を取り
  （日付も印も 1 つまで．順は問わない），最初のカンマの後ろの残りの全てを方法とする．
  方法の中のカンマは，そのまま残る
- 節が「なし」か，最も低い段の名前だけの時は，行が無い．最も低い段の名前だけの行も，行に数えない
- 方法が，設定の方法の名前を含めば，その段に当たる．複数に当たれば高い段．
  どれにも当たらなければ，警告して最も低い段
- 方法が対象外の名前と同じ行は，対象外
- 箇条書きの外の行と，方法の無い行は，警告して読まない．「検証者, 方法」の形でない行は，
  警告して，行の全体（任意の欄を除く）を方法として読む

検証の印

- 検証の印は，検証した時点の検証用の束（そのモジュールの前提と主張，前提が参照するモジュールの
  主張）を表す．今の内容の印を作るのは `stamps.py` で，作り方はそこに在る
- 印の在る行は，その印を今の印と比べる．食い違う行（検証の後に内容が変わった行）は，
  警告して，確度に数えない
- 印の無い行は，比べずに数える

自動検証が行に書く方法の語

    word = confidence.method_word(cfg, "derivation")   # 既定の設定では「手計算」

- 自動検証（`verify` と `record`）が，方法の符号の検証の行に書く方法の語は，設定の `[verify]`（`cfg.verify`）に在る．
  **その語を引くのは，`method_word` だけである．** 行を書く部品も，用意の入口も，ここを通して引く
- `method_word` は，引いた語が，上の読み方で設定の方法のどれかに当たる事を確かめてから返す．当たらない語で
  行を書くと，その行は警告と共に最も低い段になるので，当たらない時は，語を返さずに `Stop` を投げる
  （終了コード 2．文は，設定の直し方を言う．`--json` の `item` の欄は `verify.<符号>`）
- この確かめは，設定を読む時には行わない（`config.py` の冒頭）．語を引いた符号についてだけ行う

読むだけで，何も書かない
"""

import re

from check import stamps
from core import codes
from core.common import Stop
from core.modules import brief, bullets, is_none

# 検証の種類：（鍵，節の名前）．この区別は書式に固定で，設定では変えられない
KINDS = (("author", "著者検証"), ("third", "第三者検証"))


class Row:
    """検証の行の 1 つを読んだ結果

    - `who`：検証者．「検証者, 方法」の形でない行は，空の文字列
    - `method`：方法（書かれた通り）
    - `level`：方法から当てた段の名前．対象外の行は，対象外の名前
    - `not_applicable`：対象外の行か
    - `counted`：確度に数えるか．読めた行は数える．数えない事にした行は，確度を導く時に無い物として扱う
    - `date`：行の末尾に添えられた日付（`YYYY-MM-DD`）．無ければ `None`
    - `stamp`：行の末尾に添えられた検証の印（`@` と 16 進 8 桁．英字は小文字に直す）．無ければ `None`
    - `stale`：行の印が，今の内容の印と食い違うか（検証の後に内容が変わった）．食い違う行は数えない．
      印の無い行は，偽
    - `files`：行が引くファイルの一覧（`linked.py` の `Linked`．方法の中に，バッククォートで囲んで書かれた順）．
      ここでは空のままで，行が引くファイルの部品（`linked.analyse`）が埋める．確度には関わらない

    行に欄を足す時は，ここの属性と，下の `as_json` の両方に足す
    """

    def __init__(self, who, method, level, not_applicable, date=None, stamp=None):
        self.who = who
        self.method = method
        self.level = level
        self.not_applicable = not_applicable
        self.counted = True
        self.date = date
        self.stamp = stamp
        self.stale = False
        self.files = []  # linked.analyse

    def as_json(self):
        """機械向けの欄（`check --json` の `verification` の 1 行）"""
        return {
            "who": self.who,
            "method": self.method,
            "level": self.level,
            "not_applicable": self.not_applicable,
            "counted": self.counted,
            "date": self.date,
            "stamp": self.stamp,
            "stale": self.stale,
            "files": [file.as_json() for file in self.files],
        }


def analyse(modules, cfg):
    """このファイルの冒頭を見よ"""
    findings = []
    # 1. 全てのモジュールの検証の行を読む
    for module in modules:
        module.verification = {key: _read_rows(module, section, cfg, findings) for key, section in KINDS}
    # 2. 行の印を，今の内容の印と比べる．食い違う行は，確度に数えない
    current = stamps.of(modules)
    for module in modules:
        module.stamp = current[module.name]
        for key, section in KINDS:
            _compare_stamps(module, section, module.verification[key], findings)
    # 3. 確度を導く．数える行（`Row.counted`）だけを見る
    for module in modules:
        module.confidence = {key: _derive(module.verification[key], cfg) for key, _section in KINDS}
    return findings


def rank(cfg, name):
    """段の名前 → 低い方から数えた番号（最も低い段が 0）．対象外は，どの段よりも低い -1"""
    names = [level.name for level in cfg.levels]
    return names.index(name) if name in names else -1


def method_word(cfg, code):
    """自動検証が，方法の符号 `code` の検証の行に書く方法の語．設定の `[verify]`（`cfg.verify`）から引く

    行に書く語を引くのは，ここだけである．語が設定の方法のどれにも当たらない時は，`Stop`（このファイルの冒頭）
    """
    word = cfg.verify[code]
    if _level_of(word, cfg) is None:
        names = " ".join(m.name for m in cfg.methods)
        if names:
            fix = (
                "次のどちらかで直してください．(1) sfk.toml の `[verify]` に `{code} = \"<語>\"` を書き，語を，"
                "方法の名前（{names}）のどれかを含む物にする．(2) `[[method]]` に，`name` が「{word}」に含まれる方法を足す"
                "（`[[method]]` は，書くと既定を丸ごと置き換えるので，残す方法も全て書きます）"
            )
        else:
            fix = (
                "設定に方法が 1 つも有りません．`[[method]]` に，`name` が「{word}」に含まれる方法を足してください"
                "（語を変える時は，sfk.toml の `[verify]` に `{code} = \"<語>\"` を書きます）"
            )
        raise Stop(
            "設定（sfk.toml）の `[verify]` の `{code}` の語「{word}」が，方法（`[[method]]`）のどれにも当たりません．"
            "この語で検証の行を書くと，確度が最も低い段（{lowest}）になるので，何も書かずに止まりました．{fix}．"
            "今効いている設定と書き方は，`python3 sfk config` と `python3 sfk config --help` で見られます".format(
                code=code, word=word, lowest=cfg.levels[0].name, fix=fix.format(code=code, word=word, names=names)
            ),
            data={"item": "verify.{}".format(code)},
        )
    return word


def split_row(item):
    """検証の行（箇条書きの 1 項目．行頭の `- ` を除いた物）を，（検証者，その後ろの全て）に分ける

    「検証者, 方法」の形でない項目では `None`．後ろの全ては，方法と，任意の欄（日付，検証の印）を含む．
    記録の部品（`recorder.py`）は，これで，置き換える行の検証者と，方法の中の経路を読む
    """
    match = _ROW.match(item)
    return (match.group(1).strip(), match.group(2)) if match else None


# ここから下は，このファイルの中だけで使う


# 検証の行「検証者, 方法」．区切りは，半角か全角のカンマ．方法の中のカンマは，方法の一部として読む
_ROW = re.compile(r"\s*([^,，]+)[,，]\s*(.*)$", re.S)
# 行の末尾の任意の欄．形で見分ける：`YYYY-MM-DD` は日付，`@` と 16 進 8 桁は検証の印
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_STAMP = re.compile(r"@[0-9a-fA-F]{8}")
# 末尾の欄 1 つ（その手前のカンマから，行の終わりまで）
_LAST_FIELD = re.compile(r"(?:^|[,，])\s*([^,，\s]+)\s*$")


def _read_rows(module, section, cfg, findings):
    """モジュールの検証の節を読んで，行（`Row`）の一覧を返す．検査の結果を `findings` に足す"""
    body = module.sections.get(section, "")
    lowest = cfg.levels[0].name
    # 節が「なし」か，最も低い段の名前だけの時は，行が無い
    if is_none(body) or body.strip() == lowest:
        return []
    items, rest = bullets(body)
    for line in rest:
        findings.append(
            codes.VERIFICATION_OUTSIDE_LIST.at(
                module, section=section, text=brief(line), not_applicable=cfg.not_applicable.name
            )
        )
    rows = []
    for item in items:
        if item == lowest:
            continue
        match = split_row(item)
        # 形でない行は，行の全体を方法として読む
        who, rest = match or ("", item)
        method, date, stamp = _split_optional(rest)
        if not method:
            findings.append(codes.VERIFICATION_NO_METHOD.at(module, section=section, text=brief(item)))
            continue
        if not match:
            findings.append(codes.VERIFICATION_MALFORMED.at(module, section=section, text=brief(item)))
        # 方法の欄が対象外の名前と同じ行は，対象外．名前を含むだけの方法は，他の方法と同じに読む
        if method == cfg.not_applicable.name:
            rows.append(Row(who, method, cfg.not_applicable.name, True, date, stamp))
            continue
        level = _level_of(method, cfg)
        if level is None:
            findings.append(
                codes.VERIFICATION_METHOD_UNKNOWN.at(
                    module,
                    section=section,
                    method=brief(method),
                    lowest=lowest,
                    known="・".join(m.name for m in cfg.methods),
                )
            )
            level = lowest
        rows.append(Row(who, method, level, False, date, stamp))
    return rows


def _split_optional(text):
    """行の「検証者,」の後ろを，（方法，日付，検証の印）に分ける．日付と印は，無ければ `None`

    末尾から見て，日付か印の形に合う欄を取り，残りの全てを方法とする．取るのは，日付も印も
    1 つまで．形に合わない欄に当たった所で止めるので，方法の中のカンマは，そのまま残る
    """
    date = stamp = None
    while True:
        last = _LAST_FIELD.search(text)
        field = last.group(1) if last else ""
        if date is None and _DATE.fullmatch(field):
            date = field
        elif stamp is None and _STAMP.fullmatch(field):
            stamp = field.lower()
        else:
            return text.strip(), date, stamp
        text = text[: last.start()]


def _compare_stamps(module, section, rows, findings):
    """節の行のうち，印の在る物を，モジュールの今の印と比べる．食い違う行は数えない事にして，警告する"""
    for row in rows:
        if row.stamp is None or row.stamp == module.stamp:
            continue
        row.stale = True
        row.counted = False
        findings.append(
            codes.VERIFICATION_STALE.at(
                module,
                section=section,
                text=brief(", ".join(part for part in (row.who, row.method, row.date) if part)),
                stamp=row.stamp,
                current=module.stamp,
                name=module.name,
            )
        )


def _level_of(method, cfg):
    """方法に当たる段の名前．方法が，設定の方法の名前を含めば当たる．複数に当たれば高い段．当たらなければ `None`"""
    hits = [m.level for m in cfg.methods if m.name in method]
    return max(hits, key=lambda name: rank(cfg, name)) if hits else None


def _derive(rows, cfg):
    """行の一覧から，確度（段の名前か，対象外の名前）を導く"""
    counted = [row for row in rows if row.counted]
    graded = [row.level for row in counted if not row.not_applicable]
    if graded:
        return max(graded, key=lambda name: rank(cfg, name))
    return cfg.not_applicable.name if counted else cfg.levels[0].name
