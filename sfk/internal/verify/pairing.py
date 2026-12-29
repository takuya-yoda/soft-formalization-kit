"""組：`verify` が用意する組（モジュールと方法の符号）を決める．方法の既定と，当てはまらない組

自動検証は，1 つのモジュールと 1 つの方法の組について行う．どの組を用意し，どの組を外すかは，
コードで決められる判定なので，人工知能に判断させずに，ここで決める．**方法の既定と，組を外す規則は，
ここだけに在る**（スキルの本文にも，手順の文書にも，他の部品にも置かない）

入口は `decide(checked, names, methods)` の 1 つだけである．読むだけで，何も書かない

    from check import checker
    from verify import pairing

    checked = checker.check(cfg)
    for pair in pairing.decide(checked, ["甲", "乙"], ["derivation", "numerical"]):
        pair.module      モジュール名
        pair.method      方法の符号（`vreport.py` の `METHODS`）
        pair.excluded    外した理由（下の `Reason`．`.code` が符号）．用意する組では `None`
        pair.why         外した理由の文（直し方まで言う）．用意する組では `None`

- `checked`：検査の結果の全体（`checker.py` の `Checked`）
- `names`：モジュール名の並び．全て，`checked.modules` に在る名前である事（無い名前を止めるのは，呼ぶ側）
- `methods`：方法の符号の並び．空の時は，モジュールごとに，下の「方法の既定」の 1 つ

返るのは，モジュールと符号の全ての組である．並びは，モジュールの順，その中で符号の順．同じ名前と
同じ符号を 2 度渡されても，組は 1 つである

方法の既定（下の `default`）

- 導出の節が「なし」でないモジュールは `derivation`
- 導出の節が「なし」のモジュールは `literature`

属性の名前では決めない（属性の種類は，利用者が決める物である）

当てはまらない組（下の `REASONS`．理由の符号は，JSON に出るので，版を跨いで変えない）

- `check-errors`：検査の誤りが在るモジュール（方法に依らない）．読み取れていない節が在り得るので，先に直す
- `not-applicable`：著者検証の節に，対象外の行が在るモジュール（方法に依らない）
- `derivation-none`：導出の節が「なし」のモジュールに，`derivation` か `numerical`．追う導出も，
  数値で突き合わせる導出も無い
- `references-none`：文献の節が「なし」か無いモジュールに，`literature`．確かめる拠り所が無い

1 つの組が複数に当たる時は，上の順で，最初の 1 つを理由にする（利用者が直す順である）

`--help` に出す一覧も，ここから作る（`listing()`）
"""
from collections import namedtuple

from core import codes
from core.modules import is_none
from verify import vreport

# 外す理由：変わらない英字の符号，どの組が当たるか（`--help` に出す），利用者に言う文（直し方まで言う．
# `{module}` `{method}` などが入る）
Reason = namedtuple("Reason", "code when text")

Pair = namedtuple("Pair", "module method excluded why")

# 導出の節が「なし」のモジュールに，当てはまらない方法
NEEDS_DERIVATION = (vreport.DERIVATION, vreport.NUMERICAL)
# 文献の節が「なし」か無いモジュールに，当てはまらない方法
NEEDS_REFERENCES = (vreport.LITERATURE,)

CHECK_ERRORS = Reason(
    "check-errors",
    "検査の誤りが在るモジュール",
    "モジュール `{module}` に，検査の誤りが {errors} 件在ります．先に `python3 sfk check` の誤りを直してから，"
    "打ち直してください",
)
NOT_APPLICABLE = Reason(
    "not-applicable",
    "著者検証の節に，対象外（設定の not_applicable の名前）の行が在るモジュール",
    "モジュール `{module}` の著者検証の節に，{not_applicable}の行が在ります．検証の対象にしないモジュールは，"
    "自動検証しません．自動検証するなら，その行を消してから，打ち直してください",
)
DERIVATION_NONE = Reason(
    "derivation-none",
    "導出の節が「なし」のモジュールに，{}".format(" か ".join(NEEDS_DERIVATION)),
    "モジュール `{module}` の導出の節が「なし」なので，{method} で確かめる導出が有りません．導出を持たない"
    "モジュールは，文献の節に文献を引いて，`--method {literature}` で確かめます",
)
REFERENCES_NONE = Reason(
    "references-none",
    "文献の節が「なし」か無いモジュールに，{}".format(" か ".join(NEEDS_REFERENCES)),
    "モジュール `{module}` の文献の節が「なし」か，節が無いので，{method} で突き合わせる文献が有りません．"
    "文献の節に，.bib の key か，文献の PDF の名前（拡張子を除く）を書いてから，打ち直してください",
)
# 全ての理由．1 つの組が複数に当たる時は，この順で，最初の 1 つを理由にする
REASONS = (CHECK_ERRORS, NOT_APPLICABLE, DERIVATION_NONE, REFERENCES_NONE)


def default(module):
    """方法を指定しない時の，モジュール `module` の方法の符号．このファイルの冒頭を見よ"""
    return vreport.LITERATURE if _is_none(module, "導出") else vreport.DERIVATION


def decide(checked, names, methods):
    """用意する組と，外す組を決める．このファイルの冒頭を見よ"""
    by_name = {module.name: module for module in checked.modules}
    decided = []
    for name in dict.fromkeys(names):
        module = by_name[name]
        errors = sum(1 for f in checked.findings if f.severity == codes.ERROR and f.module == name)
        for method in dict.fromkeys(methods) or [default(module)]:
            reason = _reason(module, method, errors)
            words = dict(
                module=name,
                method=method,
                errors=errors,
                not_applicable=checked.cfg.not_applicable.name,
                literature=vreport.LITERATURE,
            )
            decided.append(Pair(name, method, reason, None if reason is None else reason.text.format(**words)))
    return decided


def listing():
    """外す理由の一覧（`--help` に出す）．1 行が，符号と，どの組が当たるか"""
    width = max(len(reason.code) for reason in REASONS)
    return "\n".join("  {}  {}".format(reason.code.ljust(width), reason.when) for reason in REASONS)


# ここから下は，このファイルの中だけで使う


def _reason(module, method, errors):
    """組を外す理由（`Reason`）．当てはまる組は `None`．組を外す規則は，この関数の 1 か所である

    `errors` は，そのモジュールについての，検査の誤りの件数
    """
    if errors:
        return CHECK_ERRORS
    if any(row.not_applicable for row in module.verification["author"]):
        return NOT_APPLICABLE
    if method in NEEDS_DERIVATION and _is_none(module, "導出"):
        return DERIVATION_NONE
    if method in NEEDS_REFERENCES and _is_none(module, "文献"):
        return REFERENCES_NONE
    return None


def _is_none(module, section):
    """モジュールの節が，「なし」か，無いか"""
    return is_none(module.sections.get(section, ""))
