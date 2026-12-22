"""Kapitza 振り子（支点が鉛直に振動する振り子）で，倒立が安定である ε の範囲を，数値で求める

打ち方（どのフォルダから打ってもよい）

    python3 boundary.py             数値を求める
    python3 boundary.py --figure    数値を求め，図も書く

打つと，結果の表を標準出力に出し，このファイルの隣に，次の 4 つを書く

    boundary.csv           下限と上限
    boundary-scan.csv      走査（下限と上限の間の他に，安定な ε が無いか）
    boundary-steps.csv     1 周期を分ける数を変えた時の，下限と上限
    boundary-results.md    同じ数値の表と，計算の条件（依存図で読む為の物．CSV の列の意味も，ここに在る）

--figure を付けると，図も，このファイルの隣に書く

    boundary.png    安定な範囲（横軸 k，縦軸 ε）

数値に要る物は，python3 の標準ライブラリだけ．乱数は使わないので，何度打っても同じ結果になる．
図には，matplotlib と，日本語のフォント（FONTS のどれか）が要る．図の画像の中身は，matplotlib の版と
フォントで変わり得るので，図は --figure を付けた時だけ書く

解く式は，モジュール kapitza-pendulum-eom の無次元の運動方程式を，倒立 φ = π の周りで線形化した式

    x'' = (k - ε cos τ) x        （x = φ - π は倒立からの角度のずれ．' は τ での微分）

である．平均の近似（有効的な運動方程式）は使わない．係数は周期 2π で繰り返す．1 周期の後の (x, x') は，
初めの (x, x') に 2 行 2 列の行列 M を掛けた物になる．M の行列式は 1 なので，全ての解が有界に留まるのは，
M の対角成分の和（跡）の絶対値が 2 より小さい時である（原理の説明は，添付の method.md）

求める物

1. 下限 ε_-(k)：跡が +2 になる ε．これより小さい ε では，倒立は不安定である
2. 上限 ε_+(k)：跡が -2 になる ε．これより大きい ε でも，倒立は不安定である
3. 有効的な運動方程式から出る条件の境目 ε = sqrt(2k) との比
4. 下限と上限の間の他に，安定な ε が無いか（ε を細かい刻みで走査する）
"""
import argparse
import csv
import io
import math
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent

STEPS = 500  # 1 周期を分ける数
TOLERANCE = 1e-10  # 二分法を止める幅
TABLE_KS = (0.0, 0.001, 0.005, 0.01, 0.02, 0.05, 0.1)  # 表に出す k
CHECK_K = 0.02  # 刻みを変えて確かめる k
CHECK_STEPS = (125, 250, 500, 1000)
UPPER_BRACKET = (0.40, 0.75)  # 上限を探す範囲
SCAN_STEP, SCAN_COUNT = 0.005, 150  # 走査する ε：SCAN_STEP の 1 倍から SCAN_COUNT 倍まで（0.005 から 0.75）

# 図．色は，面 SURFACE，文字 TEXT と MUTED，格子 GRID，数値で求めた境界 SERIES
INCHES, DPI = (7.2, 4.4), 200  # 図の大きさ（幅と高さ）と細かさ．画像は 1440 x 880 になる
K_MAX, EPSILON_MAX = 0.1, 0.7
CURVE_POINTS = 40  # 境界の曲線を描く点の数（k の区間を分ける数）
SURFACE, TEXT, MUTED, GRID, SERIES = "#ffffff", "#191919", "#666666", "#ebebeb", "#257de0"
FONTS = (  # 図の文字に使う日本語のフォント．初めに見つかった物を使う
    "Hiragino Sans",
    "Yu Gothic",
    "Meiryo",
    "Noto Sans CJK JP",
    "Noto Sans JP",
    "IPAexGothic",
    "IPAGothic",
    "TakaoGothic",
)


def trace(k, epsilon, steps=STEPS):
    """1 周期の行列 M の跡．x'' = (k - ε cos τ) x を，初めの値 (1, 0) と (0, 1) から，
    4 次のルンゲ・クッタ法で 1 周期だけ解く"""
    h = 2.0 * math.pi / steps
    x1, v1, x2, v2 = 1.0, 0.0, 0.0, 1.0
    w0 = k - epsilon
    for n in range(steps):
        w1 = k - epsilon * math.cos(math.pi * (2 * n + 1) / steps)
        w2 = k - epsilon * math.cos(math.pi * (2 * n + 2) / steps)
        x1, v1 = step(x1, v1, h, w0, w1, w2)
        x2, v2 = step(x2, v2, h, w0, w1, w2)
        w0 = w2
    return x1 + v2


def step(x, v, h, w0, w1, w2):
    """ルンゲ・クッタ法の 1 歩．w0, w1, w2 は，歩の初め，中央，終わりでの係数 k - ε cos τ"""
    a1 = w0 * x
    xb, vb = x + 0.5 * h * v, v + 0.5 * h * a1
    a2 = w1 * xb
    xc, vc = x + 0.5 * h * vb, v + 0.5 * h * a2
    a3 = w1 * xc
    xd, vd = x + h * vc, v + h * a3
    a4 = w2 * xd
    return x + h * (v + 2.0 * vb + 2.0 * vc + vd) / 6.0, v + h * (a1 + 2.0 * a2 + 2.0 * a3 + a4) / 6.0


def crossing(k, target, low, high, steps=STEPS):
    """跡が target を上から下へ横切る ε を，二分法で求める．low では跡が target より大きく，
    high では小さい事を，初めに確かめる"""
    if not (trace(k, low, steps) > target > trace(k, high, steps)):
        raise SystemExit("探す範囲 [{}, {}] が，k = {} の境界を挟んでいません".format(low, high, k))
    while high - low > TOLERANCE:
        middle = 0.5 * (low + high)
        if trace(k, middle, steps) > target:
            low = middle
        else:
            high = middle
    return 0.5 * (low + high)


def lower(k, steps=STEPS):
    """下限 ε_-(k)．k = 0 では 0（どんなに小さい ε でも，跡は 2 より小さい）"""
    if k == 0.0:
        return 0.0
    averaged = math.sqrt(2.0 * k)
    return crossing(k, 2.0, 0.5 * averaged, 1.5 * averaged, steps)


def upper(k, steps=STEPS):
    """上限 ε_+(k)"""
    return crossing(k, -2.0, UPPER_BRACKET[0], UPPER_BRACKET[1], steps)


def scan(k, low, high):
    """ε を走査して，跡の絶対値が 2 より小さい（安定な）点が，low と high の間の点だけであるかを見る．
    返すのは，（安定な点の数，そのうち low と high の間に無い点の数，間に在るのに安定でない点の数）"""
    stable = outside = missing = 0
    for j in range(1, SCAN_COUNT + 1):
        epsilon = SCAN_STEP * j
        inside = low < epsilon < high
        if abs(trace(k, epsilon)) < 2.0:
            stable += 1
            outside += 0 if inside else 1
        elif inside:
            missing += 1
    return stable, outside, missing


def row(cells, widths):
    """表の 1 行．全角の文字を 2 桁と数えて，右に揃える"""
    out = []
    for cell, width in zip(cells, widths):
        used = sum(2 if unicodedata.east_asian_width(ch) in "FW" else 1 for ch in cell)
        out.append(" " * (width - used) + cell)
    return " ".join(out)


def figure(curve, target):
    """安定な範囲の図を，PNG のファイル target に書く．curve は (k, 下限, 上限) の列"""
    try:
        import matplotlib
    except ImportError:
        raise SystemExit("図を書くには matplotlib が要ります（python3 -m pip install matplotlib）")
    matplotlib.use("Agg")  # 画面を開かずに，ファイルに書く
    from matplotlib import font_manager, pyplot

    installed = {font.name for font in font_manager.fontManager.ttflist}
    fonts = [name for name in FONTS if name in installed]
    if not fonts:
        raise SystemExit("図を書くには，日本語のフォントが要ります（{} のどれか）".format("，".join(FONTS)))
    matplotlib.rcParams["font.family"] = fonts[0]

    fig, ax = pyplot.subplots(figsize=INCHES, dpi=DPI)
    fig.subplots_adjust(left=0.09, right=0.965, top=0.955, bottom=0.125)
    ks = [k for k, _low, _high in curve]
    lows = [low for _k, low, _high in curve]
    highs = [high for _k, _low, high in curve]
    # 安定な範囲（下限と上限の間）を塗る
    ax.fill_between(ks, lows, highs, color=SERIES, alpha=0.12, linewidth=0)
    # 比べる線：有効的な運動方程式から出る条件の境目 ε = sqrt(2k)．境界の線の下に描く
    dashed = dict(color=MUTED, linewidth=1.1, linestyle=(0, (4, 2.7)), zorder=2)
    reference = [K_MAX * i / 200.0 for i in range(201)]
    ax.plot(reference, [math.sqrt(2.0 * k) for k in reference], **dashed)
    # 数値で求めた境界
    solid = dict(color=SERIES, linewidth=1.5, solid_capstyle="round", solid_joinstyle="round", zorder=3, clip_on=False)
    ax.plot(ks, lows, **solid)
    ax.plot(ks, highs, **solid)
    # 線と範囲の名前
    ax.text(0.056, 0.585, "上限 $\\varepsilon_+(k)$", ha="right", fontsize=10, color=TEXT)
    ax.text(0.074, 0.43, "下限 $\\varepsilon_-(k)$", ha="right", fontsize=10, color=TEXT)
    ax.text(0.033, 0.40, "安定", ha="center", fontsize=11.5, color=TEXT)
    ax.text(0.02, 0.62, "不安定", ha="center", fontsize=11.5, color=MUTED)
    ax.text(0.075, 0.16, "不安定", ha="center", fontsize=11.5, color=MUTED)
    ax.plot([0.05, 0.0544], [0.278, 0.278], **dashed)
    ax.text(0.0557, 0.27, "有効的な運動方程式の条件 $\\varepsilon^2 = 2k$", ha="left", fontsize=10, color=TEXT)
    # 軸，目盛り，格子
    ax.set_xlim(0.0, K_MAX)
    ax.set_ylim(0.0, EPSILON_MAX)
    ax.set_xticks([0.02 * i for i in range(6)])
    ax.set_yticks([0.1 * i for i in range(8)])
    ax.set_xlabel("$k = g / (l \\omega^2)$", fontsize=9.5, color=MUTED, labelpad=8)
    ax.set_ylabel("$\\varepsilon = a / l$", fontsize=9.5, color=MUTED, labelpad=8)
    ax.tick_params(length=0, labelsize=9, labelcolor=MUTED, pad=6)
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_visible(False)
    # 画像に matplotlib の版を書き込まない
    fig.savefig(str(target), dpi=DPI, facecolor=SURFACE, metadata={"Software": None})
    pyplot.close(fig)


def write_csv(name, header, rows):
    """表を CSV のファイルに書く．rows は，文字にした欄の組の列"""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    (HERE / name).write_bytes(out.getvalue().encode("utf-8"))


def markdown(header, rows, missing="—"):
    """Markdown の表の行．空の欄は missing にする"""
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(cell or missing for cell in cells) + " |" for cells in rows]
    return lines


def write_results(bounds, scans, checks):
    """同じ数値の表と，計算の条件を，boundary-results.md に書く"""
    lines = [
        "# 倒立が安定である範囲：数値計算の結果",
        "",
        "このファイルは，スクリプト `boundary.py` が書く．手で直さない．方法の原理は，`method.md` に在る",
        "",
        "## 計算の条件",
        "",
        "- 解く式は，モジュール `kapitza-pendulum-eom` の無次元の運動方程式を，倒立の周りで線形化した式である",
        "- 1 周期の行列の跡 $T$ は，1 周期を {} に分けて，4 次のルンゲ・クッタ法で求める".format(STEPS),
        "- 下限 $\\varepsilon_-$（$T = +2$ になる $\\varepsilon$）と，上限 $\\varepsilon_+$（$T = -2$ になる $\\varepsilon$）は，二分法で求める．区間の幅が {:.0e} になるまで続ける".format(
            TOLERANCE
        ),
        "",
        "## 下限と上限",
        "",
        "同じ数値が，`boundary.csv` に在る．比は，下限を $\\sqrt{2k}$ で割った物である．$\\sqrt{2k}$ は，有効的な運動方程式から出る条件（モジュール `inverted-stability-condition`）の境目である",
        "",
    ]
    lines += markdown(("$k$", "$\\sqrt{2k}$", "下限 $\\varepsilon_-$", "比", "上限 $\\varepsilon_+$"), bounds)
    lines += [
        "",
        "## 走査",
        "",
        "同じ数値が，`boundary-scan.csv` に在る．$\\varepsilon$ を {} から {} まで {} 刻みで変え，倒立が安定な点（$\\lvert T \\rvert < 2$ の点）を数えた".format(
            SCAN_STEP, SCAN_STEP * SCAN_COUNT, SCAN_STEP
        ),
        "",
    ]
    lines += markdown(("$k$", "安定な点", "そのうち，下限と上限の間に無い点", "下限と上限の間で，安定でない点"), scans)
    lines += [
        "",
        "## 1 周期を分ける数を変えた時の値",
        "",
        "同じ数値が，`boundary-steps.csv` に在る",
        "",
    ]
    lines += markdown(("$k$", "1 周期を分ける数", "下限 $\\varepsilon_-$", "上限 $\\varepsilon_+$"), checks)
    lines += [
        "",
        "## 図",
        "",
        "![倒立が安定である範囲．横軸は k，縦軸は ε．実線は数値で求めた下限と上限，破線は有効的な運動方程式の条件の境目](boundary.png)",
        "",
        "- 実線は，数値で求めた下限と上限である．その間（色を付けた範囲）で，倒立は安定である",
        "- 破線は，比べる為の線 $\\varepsilon = \\sqrt{2k}$ である",
        "- 図は，`python3 boundary.py --figure` と打った時だけ，書き直される（作り方は `method.md`）",
        "",
        "## CSV の列",
        "",
        "| ファイル | 列 | 意味 |",
        "|---|---|---|",
        "| 3 つ共通 | `k` | $k = g / (l \\omega^2)$ |",
        "| `boundary.csv` | `sqrt_2k` | $\\sqrt{2k}$ |",
        "| `boundary.csv` と `boundary-steps.csv` | `epsilon_lower` | 下限 $\\varepsilon_-$ |",
        "| `boundary.csv` と `boundary-steps.csv` | `epsilon_upper` | 上限 $\\varepsilon_+$ |",
        "| `boundary.csv` | `ratio` | 下限 ÷ $\\sqrt{2k}$．$k = 0$ では空 |",
        "| `boundary-scan.csv` | `stable_points` | 走査した点のうち，安定な点の数 |",
        "| `boundary-scan.csv` | `stable_outside_range` | 安定な点のうち，下限と上限の間に無い点の数 |",
        "| `boundary-scan.csv` | `unstable_inside_range` | 下限と上限の間に在るのに，安定でない点の数 |",
        "| `boundary-steps.csv` | `steps_per_period` | 1 周期を分ける数 |",
    ]
    (HERE / "boundary-results.md").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description="倒立が安定である ε の範囲を，数値で求める")
    parser.add_argument("--figure", action="store_true", help="図 boundary.png も書く（matplotlib が要る）")
    args = parser.parse_args()

    # 3 つの表．欄は，決まった桁数の文字にしておく（値の無い欄は空）
    bounds, scans = [], []
    for k in TABLE_KS:
        averaged, low, high = math.sqrt(2.0 * k), lower(k), upper(k)
        bounds.append(
            (
                "{}".format(k),
                "{:.5f}".format(averaged),
                "{:.5f}".format(low),
                "{:.4f}".format(low / averaged) if k > 0.0 else "",
                "{:.5f}".format(high),
            )
        )
        scans.append(("{}".format(k),) + tuple("{}".format(n) for n in scan(k, low, high)))
    checks = [
        ("{}".format(CHECK_K), "{}".format(steps), "{:.7f}".format(lower(CHECK_K, steps)), "{:.7f}".format(upper(CHECK_K, steps)))
        for steps in CHECK_STEPS
    ]
    write_csv("boundary.csv", ("k", "sqrt_2k", "epsilon_lower", "ratio", "epsilon_upper"), bounds)
    write_csv("boundary-scan.csv", ("k", "stable_points", "stable_outside_range", "unstable_inside_range"), scans)
    write_csv("boundary-steps.csv", ("k", "steps_per_period", "epsilon_lower", "epsilon_upper"), checks)
    write_results(bounds, scans, checks)

    # 標準出力には，人が読む表を出す
    lines = [
        "倒立が安定である ε の範囲（1 周期を {} に分ける．二分法の幅 {:.0e}）".format(STEPS, TOLERANCE),
        "",
        row(("k", "sqrt(2k)", "下限", "比", "上限"), (6, 9, 9, 8, 9)),
    ]
    lines += [row(tuple(cell or "—" for cell in cells), (6, 9, 9, 8, 9)) for cells in bounds]
    lines += [
        "",
        "走査（ε = {} から {} まで，{} 刻み）．安定な点が，下限と上限の間の点だけであるか".format(
            SCAN_STEP, SCAN_STEP * SCAN_COUNT, SCAN_STEP
        ),
        "",
        row(("k", "安定な点", "範囲の外", "範囲の中で不安定"), (6, 9, 9, 17)),
    ]
    lines += [row(cells, (6, 9, 9, 17)) for cells in scans]
    lines += [
        "",
        "刻みを変えた時の値（k = {}）".format(CHECK_K),
        "",
        row(("分ける数", "下限", "上限"), (8, 11, 11)),
    ]
    lines += [row(cells[1:], (8, 11, 11)) for cells in checks]
    print("\n".join(lines))

    if args.figure:
        # 下限は k の平方根に近いので，k を 2 乗の刻みで取る（曲線の点が，縦にほぼ等しい間隔で並ぶ）
        ks = [K_MAX * (i / CURVE_POINTS) ** 2 for i in range(CURVE_POINTS + 1)]
        figure([(k, lower(k), upper(k)) for k in ks], HERE / "boundary.png")


if __name__ == "__main__":
    main()
