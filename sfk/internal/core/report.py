"""検査の結果を，人向け（短い要約と，検査結果の文書）と機械向け（`--json` の欄）の形にする

入口は 3 つで，どれも `checker.check` が返した物（`Checked`）を受ける．何も書かない

    from core import report

    report.summary(checked)     人向けの短い要約（文字列）
    report.as_json(checked)     `--json` に足す欄（辞書）
    report.document(checked)    検査結果の文書（文字列）．出力先に `report.FILE` の名前で書く

モジュールごとの読みのうち，確度（`module.confidence` `module.verification`）は確度の部品（`confidence.py`）が，
文献（`module.references`）は文献の部品（`bibliography.py`）が埋めた物である（`modules.py` の `Module` の説明）．
モジュールごとの読みを増やす時は，機械向けには下の `_module_json` に欄を，文書には下の `COLUMNS` に列を足す
"""
from check import bibliography
from core import codes

# 検査結果の文書のファイル名（出力先からの相対）
FILE = "check.md"


def counts(checked):
    """件数：モジュール，線，誤り，警告，情報"""
    return {
        "modules": len(checked.modules),
        "edges": len(checked.edges),
        "errors": checked.count(codes.ERROR),
        "warnings": checked.count(codes.WARNING),
        "infos": checked.count(codes.INFO),
    }


def summary(checked):
    """人向けの短い要約：件数の 1 行と，誤りと警告の文（情報は件数だけ）"""
    n = counts(checked)
    lines = [
        "モジュール {modules} 個，線 {edges} 本，誤り {errors} 件，警告 {warnings} 件，情報 {infos} 件".format(**n)
    ]
    for severity in (codes.ERROR, codes.WARNING):
        for finding in checked.findings:
            if finding.severity == severity:
                lines.append("{} {}".format(codes.SEVERITY_NAMES[severity], _line(finding)))
    return "\n".join(lines)


def as_json(checked):
    """`--json` に足す欄

    - `counts`：件数（`modules` `edges` `errors` `warnings` `infos`）
    - `results`：検査の結果の一覧．1 件が `severity`（`error` `warning` `info`），`code`（符号），
      `module`（モジュール名か `null`），`file`（リポジトリの根からの相対），`text`（日本語の文）
    - `modules`：モジュールの一覧（名前の順）．各々の欄は下の `_module_json`
    - `edges`：線の一覧．1 本が `[前提のモジュール名, それを使うモジュール名]`
    - `skipped`：読まなかったフォルダの名前の一覧
    - `unlisted`：添付の節に書かれていないファイルの一覧（`フォルダ名/ファイル名`）
    """
    return {
        "counts": counts(checked),
        "results": [finding.as_json() for finding in checked.findings],
        "modules": [_module_json(module) for module in checked.modules],
        "edges": [list(edge) for edge in checked.edges],
        "skipped": list(checked.skipped),
        "unlisted": _unlisted(checked),
    }


def _module_json(module):
    """機械向けの，モジュール 1 つ分の欄"""
    out = {
        "name": module.name,
        "folder": module.folder.name,
        "file": module.path,
        "attribute": module.attribute,
        "summary": module.summary,
    }

    # 確度：2 つの確度（段の名前か，対象外の名前）と，検証の行を読んだ結果（欄は `confidence.py` の `Row`）
    out["confidence"] = dict(module.confidence)
    out["verification"] = {key: [row.as_json() for row in rows] for key, rows in module.verification.items()}

    # 前提：参照は `{"ref": モジュール名}`，地の文は `{"text": 文}`．線を引けなかった参照には `missing`
    out["premises"] = [_premise_json(premise) for premise in module.premises]

    # 文献：1 件が `cite`（.bib の key），`html`（書誌の 1 行），`links`（`name` と `href`），
    # `missing`（.bib にも，文献の PDF にも無い），`file`（文献の PDF の経路．無ければ `None`）
    out["references"] = bibliography.as_json(module)

    return out


def _premise_json(premise):
    if premise.ref is None:
        return {"text": premise.text}
    return {"ref": premise.ref, "missing": True} if premise.missing else {"ref": premise.ref}


def _unlisted(checked):
    return ["{}/{}".format(module.folder.name, name) for module in checked.modules for name in module.unlisted]


# ---- 検査結果の文書 ----


def _cell(text, limit=40):
    """表の 1 マスに収める：改行を詰め，`|` を逃がし，長い文は切る"""
    text = " ".join(text.split())
    text = text if len(text) <= limit else text[:limit] + "…"
    return text.replace("|", "\\|")


def _names(names):
    """名前の一覧を，表の 1 マスに書く"""
    return "，".join("`{}`".format(_cell(name, 200)) for name in names) or "無い"


# モジュールの一覧の表の列：（見出し，モジュールと検査の結果の全体から，マスの文字列を作る関数）
COLUMNS = [
    ("モジュール", lambda module, checked: "`{}`".format(_cell(module.name, 200))),
    ("属性", lambda module, checked: _cell(module.attribute)),
    ("確度（著者検証）", lambda module, checked: _cell(module.confidence["author"])),
    ("確度（第三者検証）", lambda module, checked: _cell(module.confidence["third"])),
    ("前提（モジュール）", lambda module, checked: _names(p.ref for p in module.premises if p.ref is not None)),
    (
        "前提（地の文）",
        lambda module, checked: "，".join(_cell(p.text) for p in module.premises if p.ref is None) or "無い",
    ),
    ("文献", lambda module, checked: _names(reference.cite for reference in module.references)),
    (
        "使うモジュールの数",
        lambda module, checked: str(sum(1 for source, _target in checked.edges if source == module.name)),
    ),
]


def _line(finding):
    """結果の 1 件を 1 行にする：どこの，何が，どの符号か"""
    where = finding.module if finding.module is not None else finding.file
    return "`{}`：{}（`{}`）".format(where, finding.text, finding.code)


def document(checked):
    """検査結果の文書（Markdown）を作る"""
    n = counts(checked)
    lines = [
        "# 検査結果",
        "",
        "`python3 sfk check`（または `graph`）が作る．手で編集しない",
        "",
        "- モジュール {modules} 個，線 {edges} 本".format(**n),
        "- 誤り {errors} 件，警告 {warnings} 件，情報 {infos} 件".format(**n),
        "",
    ]
    for severity in codes.SEVERITIES:
        rows = ["- " + _line(finding) for finding in checked.findings if finding.severity == severity]
        lines += ["## " + codes.SEVERITY_NAMES[severity], ""] + (rows or ["無い"]) + [""]
    lines += [
        "## モジュールの一覧",
        "",
        "| " + " | ".join(title for title, _cell_of in COLUMNS) + " |",
        "|" + "---|" * len(COLUMNS),
    ]
    for module in checked.modules:
        lines.append("| " + " | ".join(cell_of(module, checked) for _title, cell_of in COLUMNS) + " |")
    lines += ["", "## モジュールとして読まなかったフォルダ", ""]
    lines += ["- `{}/`".format(name) for name in checked.skipped] or ["無い"]
    lines += [
        "",
        "## 添付の節に書かれていないファイル",
        "",
        "モジュールのフォルダに在るが，依存図からは引いていない",
        "",
    ]
    lines += ["- `{}`".format(path) for path in _unlisted(checked)] or ["無い"]
    return "\n".join(lines) + "\n"
