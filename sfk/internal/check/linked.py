"""行が引くファイル：検証の行の方法の中の，バッククォートで囲んだ経路を，ファイルとして読む

検証の行の方法は，自由な文を含められる欄である．その中に，バッククォートで囲んで書いた所を，
モジュールのフォルダからの相対の経路として読む．自動検証が書いた行（検証レポートの経路を持つ）に限らず，
人が書いた行でも，著者検証でも第三者検証でも，同じである

    - 甲野, 手計算（レポート `verification/2026-12-23_derivation.md`）, 2026-12-23, @6270e6e5
    - 乙川, 数値実験（`run.py` を打ち，`run-results.md` と比べた）

入口は `analyse(modules, cfg)` の 1 つだけである．読むだけで，何も書かない

    from check import linked

    findings = linked.analyse(found.modules, cfg)
    findings   検査の結果（`codes.py` の `Finding`）の一覧

`analyse` は，各々の検証の行（`confidence.py` の `Row`）の `files` を，下の `Linked` の一覧で埋める．
方法の中に書かれた順で，同じ行の同じ経路は 1 度だけ．経路の無い行では，空の一覧のままである．
呼ぶのは，確度の部品（`confidence.analyse`．行を読む）と，文献の部品（`bibliography.analyse`．指紋に
入る文献の項目を読む）の後である．依存図（`depgraph.py`）と添付の頁（`attached.py`）は，埋まった `files` を使う

**確度には関わらない．** 行を数えるか（`Row.counted`）も，確度も，ここでは変えない．検証の印が食い違う行を
数えない事（`confidence.py`）とは，別の仕組みである

見る事

- ファイルが無い：警告（`verification-file-missing`）．行は，今まで通り確度に数える．フォルダを指す経路も，
  ファイルが無い事になる
- 経路が，絶対の経路か，`..` でモジュールの根の外へ出る：警告（`verification-file-outside-modules`）．
  添付と同じ見方（`modules.is_under_root`）で，ファイルが在っても知らせる
- ファイルが検証レポートで，その指紋が，今の検証の資料の指紋と食い違う：情報（`verification-report-outdated`）．
  検証の後に，検証の資料（導出など）が変わっている．`Linked.outdated` を真にする

検証レポートかどうかは，中身で決める：名前が `.md` で終わり（大文字でもよい），UTF-8 として読めて，
「対象」の節に「検証の資料の指紋」の値を持つ物．その読み方は，検証レポートの部品（`vreport.fingerprint_of`）に在る．
置き場（`verification/` の下か）と，名前の形は問わない．検証レポートでないファイルは，古いとも言わず，情報も出さない

今の検証の資料の指紋は，検証の資料の部品（`material.fingerprint`）が作る．比べるのは，行を持つモジュールの
指紋である（検証レポートの「対象」のモジュール名は見ない．指紋は，モジュール自身の名前に依らない）．
指紋は，検証レポートを引く行が在るモジュールでだけ，1 度だけ作る（引かないモジュールでは，貼られた画像を読まない）

指紋を作れない時（本文に貼られた画像を読めない時に，`material.fingerprint` が `Stop` を投げる）は，
検査を止めない．その検証レポートを，古いとも言わずに，情報（`verification-report-unchecked`）で，
確かめられなかった事と訳を知らせる．読めない物が在っても，検査と依存図を止めない為である
"""
import os

from check import confidence
from core import codes, modules
from core.common import Stop
from verify import material, vreport


class Linked:
    """検証の行が引くファイルの 1 つ

    - `name`：方法の中に書かれた通りの経路（モジュールのフォルダからの相対）
    - `missing`：ファイルが無いか
    - `outdated`：ファイルが検証レポートで，その指紋が，今の検証の資料の指紋と食い違うか
      （検証の後に，検証の資料が変わった）．検証レポートでないファイルと，無いファイルでは，偽
    """

    def __init__(self, name, missing, outdated):
        self.name = name
        self.missing = missing
        self.outdated = outdated

    def as_json(self):
        """機械向けの欄（`check --json` の，検証の行の `files` の 1 つ）"""
        return {"name": self.name, "missing": self.missing, "outdated": self.outdated}


def analyse(all_modules, cfg):
    """このファイルの冒頭を見よ"""
    findings = []
    for module in all_modules:
        now = _Now(all_modules, module, cfg)
        for key, section in confidence.KINDS:
            for row in module.verification[key]:
                row.files = [
                    _read(module, section, name, cfg, now, findings)
                    for name in dict.fromkeys(modules.quoted(row.method))
                ]
    return findings


# ここから下は，このファイルの中だけで使う


class _Now:
    """モジュールの，今の検証の資料の指紋．検証レポートを引く行に初めて当たった時に，1 度だけ作る

    `get()` が返すのは `(指紋, None)`．作れない時は `(None, 訳)`：貼られた画像を読めない時に，検証の資料の部品が
    `Stop` を投げる．検査の途中なので，止めずに，訳を返す
    """

    def __init__(self, all_modules, module, cfg):
        self._args = (all_modules, module.name, cfg.root)
        self._made = None

    def get(self):
        if self._made is None:
            try:
                self._made = (material.fingerprint(*self._args), None)
            except Stop as stop:
                self._made = (None, stop.reason)
        return self._made


def _read(module, section, name, cfg, now, findings):
    """モジュール `module` の，節 `section` の行が引く経路 `name` を読んで，`Linked` を返す．検査の結果を `findings` に足す

    `now` は，そのモジュールの今の指紋（`_Now`）
    """
    file = module.folder / name
    missing = not file.is_file()
    if missing:
        findings.append(codes.VERIFICATION_FILE_MISSING.at(module, section=section, name=name))
    # 在っても知らせる：頁に埋める経路から，根までの階層が読める（添付と同じ）
    if os.path.isabs(name) or not modules.is_under_root(cfg, module.folder, name):
        findings.append(codes.VERIFICATION_FILE_OUTSIDE_MODULES.at(module, section=section, name=name))
    then = None if missing else _fingerprint_in(file)
    outdated = False
    if then is not None:
        current, why = now.get()
        if current is None:
            findings.append(codes.VERIFICATION_REPORT_UNCHECKED.at(module, section=section, name=name, why=why))
        elif current != then:
            outdated = True
            findings.append(
                codes.VERIFICATION_REPORT_OUTDATED.at(
                    module, section=section, name=name, then=modules.brief(then, 40), now=current, target=module.name
                )
            )
    return Linked(name, missing, outdated)


def _fingerprint_in(file):
    """ファイルが検証レポートなら，そこに書かれた指紋．検証レポートでない物と，読めない物では `None`"""
    if file.suffix.lower() != ".md":
        return None
    try:
        text = file.read_bytes().decode("utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None
    return vreport.fingerprint_of(text)
