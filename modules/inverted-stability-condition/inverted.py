"""支点が上下に振動する振り子で，倒立が安定になる条件と，その周りの遅い振動の振動数を，数値で確かめる

打ち方（どのフォルダから打ってもよい）

    python3 inverted.py

打つと，結果の表を標準出力に出し，このファイルの隣に，次の 2 つを書く

    inverted.csv           結果の数値（他のプログラムで読む為の物．列の意味は inverted-results.md）
    inverted-results.md    同じ数値の表と，計算の条件（依存図で読む為の物）

要る物は python3 の標準ライブラリだけ．乱数は使わないので，何度打っても同じ結果になる

解く式は，モジュール kapitza-pendulum-eom の無次元の運動方程式（平均していない，元の非線形の式）

    φ'' = -(k - ε cos τ) sin φ        （' は τ での微分．φ = π が倒立）

である．4 次のルンゲ・クッタ法で解く．初めに，倒立から少しだけ傾けて，静かに放す

確かめる事

1. ε^2 > 2k の時，振り子は倒立の近くに留まるか．ε^2 < 2k の時，倒れるか
2. 留まる時，支点の振動の 1 周期ごとに平均した傾きが，式 Ω/ω = sqrt(ε^2/2 - k) の振動数で振動するか
"""
import csv
import io
import math
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent

EPSILON = 0.1  # ε = a / l．境目は k = ε^2 / 2 = 0.005
KS = (0.001, 0.002, 0.004, 0.006, 0.008)  # 調べる k = g / (l ω^2)．境目の両側を含む
TILT = 0.05  # 初めの傾き（倒立からの角度．ラジアン）
STEPS = 200  # 支点の振動の 1 周期を分ける数
PERIODS = 400  # 解く長さ（支点の振動の周期の数）
FALLEN = math.pi / 2  # 傾きがこれを越えたら「倒れた」と判定する

# 半分の刻みごとの cos τ．τ = π j / STEPS（j = 0, …, 2 STEPS - 1）
COS = [math.cos(math.pi * j / STEPS) for j in range(2 * STEPS)]


def solve(k):
    """倒立から TILT だけ傾けて放した運動．返すのは，
    （倒れた周期の番号か None，傾きの絶対値の最大，周期ごとに平均した傾きの列）"""
    h = 2.0 * math.pi / STEPS
    phi, v = math.pi + TILT, 0.0
    largest, means = 0.0, []
    for period in range(PERIODS):
        total = 0.0
        for n in range(STEPS):
            tilt = phi - math.pi
            total += tilt
            largest = max(largest, abs(tilt))
            if abs(tilt) > FALLEN:
                return period, largest, means
            c0, c1, c2 = COS[2 * n], COS[2 * n + 1], COS[(2 * n + 2) % (2 * STEPS)]
            a1 = -(k - EPSILON * c0) * math.sin(phi)
            a2 = -(k - EPSILON * c1) * math.sin(phi + 0.5 * h * v)
            v2 = v + 0.5 * h * a1
            a3 = -(k - EPSILON * c1) * math.sin(phi + 0.5 * h * v2)
            v3 = v + 0.5 * h * a2
            a4 = -(k - EPSILON * c2) * math.sin(phi + h * v3)
            v4 = v + h * a3
            phi += h * (v + 2.0 * v2 + 2.0 * v3 + v4) / 6.0
            v += h * (a1 + 2.0 * a2 + 2.0 * a3 + a4) / 6.0
        means.append(total / STEPS)
    return None, largest, means


def slow_frequency(means):
    """周期ごとに平均した傾きの列から，遅い振動の振動数 Ω/ω を測る．
    符号が変わる所（直線で補間する）の間隔の平均が，遅い振動の半周期である"""
    crossings = []
    for p in range(len(means) - 1):
        if (means[p] > 0.0) != (means[p + 1] > 0.0):
            crossings.append(p + means[p] / (means[p] - means[p + 1]))
    half = (crossings[-1] - crossings[0]) / (len(crossings) - 1)
    return 1.0 / (2.0 * half)


def row(cells, widths=(6, 11, 9, 9, 8, 9, 20)):
    """表の 1 行．全角の文字を 2 桁と数えて，右に揃える"""
    out = []
    for cell, width in zip(cells, widths):
        used = sum(2 if unicodedata.east_asian_width(ch) in "FW" else 1 for ch in cell)
        out.append(" " * (width - used) + cell)
    return " ".join(out)


def results():
    """調べる k のそれぞれの結果．1 件が，表の 1 行に当たる辞書．
    倒れた時は，振動数と最大の傾きは None で，fell が倒れた周期の番号（1 から数える）"""
    out = []
    for k in KS:
        margin = EPSILON * EPSILON / 2.0 - k
        fell, largest, means = solve(k)
        if fell is None:
            formula = math.sqrt(margin)
            measured = slow_frequency(means)
            out.append(
                dict(k=k, margin=margin, formula=formula, measured=measured, difference=(measured - formula) / formula,
                     largest=largest, fell=None)
            )
        else:
            out.append(dict(k=k, margin=margin, formula=None, measured=None, difference=None, largest=None, fell=fell + 1))
    return out


def number(value, form, missing="—"):
    """数値を，決まった桁数の文字にする．値が無い時（None）は missing"""
    return missing if value is None else form.format(value)


def table(rows):
    """人が読む表の行（Markdown の表の欄）"""
    out = []
    for r in rows:
        out.append(
            (
                "{}".format(r["k"]),
                "{:+.4f}".format(r["margin"]),
                number(r["formula"], "{:.5f}"),
                number(r["measured"], "{:.5f}"),
                number(None if r["difference"] is None else 100.0 * r["difference"], "{:+.2f}%"),
                number(r["largest"], "{:.4f}"),
                "留まる" if r["fell"] is None else "倒れる（{} 周期目）".format(r["fell"]),
            )
        )
    return out


def write_csv(rows):
    """結果の数値を inverted.csv に書く．値の無い欄は空にする"""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(
        ("epsilon", "k", "margin", "frequency_formula", "frequency_measured", "relative_difference", "max_tilt",
         "stays", "fell_at_period")
    )
    for r in rows:
        writer.writerow(
            (
                "{}".format(EPSILON),
                "{}".format(r["k"]),
                "{:.4f}".format(r["margin"]),
                number(r["formula"], "{:.5f}", ""),
                number(r["measured"], "{:.5f}", ""),
                number(r["difference"], "{:.4f}", ""),
                number(r["largest"], "{:.4f}", ""),
                "1" if r["fell"] is None else "0",
                number(r["fell"], "{}", ""),
            )
        )
    (HERE / "inverted.csv").write_bytes(out.getvalue().encode("utf-8"))


def write_results(rows):
    """同じ数値の表と，計算の条件を，inverted-results.md に書く"""
    lines = [
        "# 倒立の近くの運動：数値実験の結果",
        "",
        "このファイルは，スクリプト `inverted.py` が書く．手で直さない．同じ数値が，`inverted.csv` に在る",
        "",
        "## 計算の条件",
        "",
        "- 解く式は，モジュール `kapitza-pendulum-eom` の無次元の運動方程式（平均する前の，元の非線形の式）である",
        "- $\\varepsilon = {}$ とする．モジュール `inverted-stability-condition` の条件の境目は，$k = \\varepsilon^2 / 2 = {:.4f}$ である".format(
            EPSILON, EPSILON * EPSILON / 2.0
        ),
        "- 初めに，倒立から {} rad 傾けて，静かに放す".format(TILT),
        "- 支点の振動 {} 周期を，1 周期を {} に分けて，4 次のルンゲ・クッタ法で解く".format(PERIODS, STEPS),
        "- 傾きの絶対値が $\\pi / 2$ を越えたら，倒れたと判定する",
        "",
        "## 結果",
        "",
        "| $k$ | $\\varepsilon^2 / 2 - k$ | 式の $\\Omega / \\omega$ | 測った $\\Omega / \\omega$ | 相対差 | 最大の傾き（rad） | 判定 |",
        "|---|---|---|---|---|---|---|",
    ]
    lines += ["| " + " | ".join(cells) + " |" for cells in table(rows)]
    lines += [
        "",
        "## 列の意味",
        "",
        "| 表の列 | `inverted.csv` の列 | 意味 |",
        "|---|---|---|",
        "| — | `epsilon` | $\\varepsilon$．全ての行で同じ |",
        "| $k$ | `k` | 調べた $k$ |",
        "| $\\varepsilon^2 / 2 - k$ | `margin` | 正の時，条件 $\\varepsilon^2 > 2k$ を満たす |",
        "| 式の $\\Omega / \\omega$ | `frequency_formula` | 主張の式 $\\sqrt{\\varepsilon^2 / 2 - k}$ の値 |",
        "| 測った $\\Omega / \\omega$ | `frequency_measured` | 支点の振動の 1 周期ごとに平均した傾きの，符号が変わる間隔から測った値 |",
        "| 相対差 | `relative_difference` | （測った値 − 式の値）÷ 式の値．表は百分率，CSV は比 |",
        "| 最大の傾き | `max_tilt` | 傾きの絶対値の最大（rad） |",
        "| 判定 | `stays` | 倒立の近くに留まった時 1，倒れた時 0 |",
        "| 判定の括弧の中 | `fell_at_period` | 倒れた周期の番号（1 から数える） |",
        "",
        "値の無い欄は，表では「—」，CSV では空である（倒れた時の振動数と最大の傾き，留まった時の倒れた周期）",
    ]
    (HERE / "inverted-results.md").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))


def main():
    rows = results()
    write_csv(rows)
    write_results(rows)
    lines = [
        "倒立から {} rad 傾けて放した振り子（ε = {}，支点の振動 {} 周期，1 周期を {} に分ける）".format(
            TILT, EPSILON, PERIODS, STEPS
        ),
        "",
        "境目 k = ε^2 / 2 = {:.4f}".format(EPSILON * EPSILON / 2.0),
        "",
        row(("k", "ε^2/2 - k", "式の Ω/ω", "測った値", "相対差", "最大の傾き", "判定")),
    ]
    lines += [row(cells) for cells in table(rows)]
    print("\n".join(lines))


if __name__ == "__main__":
    main()
