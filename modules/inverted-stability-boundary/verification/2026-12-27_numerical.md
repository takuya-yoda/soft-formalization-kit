# 検証レポート

## 対象

- モジュール：inverted-stability-boundary
- 方法：numerical
- 検証者：Claude Fable 5.2
- 日付：2026-12-27
- 検証の資料の指紋：3f29a9edf7917d75

## 読んだファイル

- sfk/VERIFYING.md
- sfk/out/verify/inverted-stability-boundary/numerical/material.md
- sfk/out/verify/inverted-stability-boundary/numerical/verification-report.md
- modules/inverted-stability-boundary/boundary.png
- modules/kapitza-pendulum/pendulum.png
- sfk/out/verify/inverted-stability-boundary/numerical/kapitza_lin.py
- sfk/out/verify/inverted-stability-boundary/numerical/check_linearization.py
- sfk/out/verify/inverted-stability-boundary/numerical/table_roots.py
- sfk/out/verify/inverted-stability-boundary/numerical/stability_scan.py
- sfk/out/verify/inverted-stability-boundary/numerical/figure_probe.py
- sfk/out/verify/inverted-stability-boundary/numerical/figure_shade_probe.py
- sfk/out/verify/inverted-stability-boundary/numerical/figure_compare.py
- sfk/out/verify/inverted-stability-boundary/numerical/out_linearization.txt
- sfk/out/verify/inverted-stability-boundary/numerical/out_table_roots.txt
- sfk/out/verify/inverted-stability-boundary/numerical/out_stability_scan.txt
- sfk/out/verify/inverted-stability-boundary/numerical/out_figure_compare.txt

## 確かめた事

- 使った物と版：python3 3.10.11，numpy 2.2.4，scipy 1.15.3，sympy 1.13.1，Pillow 11.2.1
- 線形化の式 $d^2x/d\tau^2 = (k - \varepsilon\cos\tau)x$ を，前提 `kapitza-pendulum-eom` の無次元化した運動方程式から確かめた（`check_linearization.py`）
  - 右辺 $f = -(k-\varepsilon\cos\tau)\sin\varphi$ は，$\varphi=\pi$ で 0（200 組の $(k,\varepsilon,\tau)$ で絶対値 $9.1\times10^{-17}$ 以下）
  - $\varphi=\pi$ での $\partial f/\partial\varphi$ の中心差分は，$k-\varepsilon\cos\tau$ と $7.5\times10^{-12}$ 以内で合う
  - 残り $f(\pi+x) - (k-\varepsilon\cos\tau)x$ は $x^3$ で縮み，係数は $|k-\varepsilon\cos\tau|/6$ に寄る（$x=10^{-1}$ から $10^{-3}$）
  - sympy の級数展開でも，$x$ の 1 次の係数は $k-\varepsilon\cos\tau$，次の項は $x^3$
- モノドロミー行列の跡 $T(k,\varepsilon) = x_1(2\pi) + dx_2/d\tau(2\pi)$ を，主張の定義の通りに，初期値 $(1,0)$ と $(0,1)$ の解を $\tau=2\pi$ まで積分して求めた（`kapitza_lin.py`）
  - 積分は，scipy の DOP853（相対許容 $10^{-13}$）と，自分で書いた 4 次の Runge–Kutta（4000 刻みと 8000 刻み）の 2 通り
  - 根での行列式は，1 から $1.4\times10^{-14}$ 以内
  - $\varepsilon=0$ では，$T = 2\cosh(2\pi\sqrt{k})$ と $1.3\times10^{-13}$ 以内で合う
- 表の 12 個の値（$k = 0.001, 0.005, 0.01, 0.02, 0.05, 0.1$ の $\varepsilon_-$ と $\varepsilon_+$）が，全て小数第 5 位まで合う事を確かめた（`table_roots.py`，値は下の「数値の控え」）
  - A：DOP853 の $T$ を，$\varepsilon$ の格子（0 から 1，刻み $5\times10^{-4}$）で走査して，$T-2$ と $T+2$ の最初の符号の変わり目を取り，brentq で詰めた
  - B：同じ事を，4 次の Runge–Kutta の $T$ で行った
  - C：積分を使わない方法．解を Fourier 級数に置いた行列の固有値問題（周期 $2\pi$ の解が $T=+2$，反周期の解が $T=-2$）で，最小の正の $\varepsilon$ を，最大の固有値の逆数として求めた（121 項と 61 項）
  - D：scipy.special の Mathieu の特性値で，$a_0(2\varepsilon) = -4k$ と $b_1(2\varepsilon) = -4k$ を解いた
  - A から D の値の開きは，12 個の全てで $3\times10^{-14}$ 以下
  - 表の値 $\pm 5\times10^{-6}$ で，$T \mp 2$ の符号が 12 個の全てで変わる
- $0 < k \le 0.1$ で，$\varepsilon_-(k) < \varepsilon < \varepsilon_+(k)$ のとき安定である事を，格子で確かめた（`stability_scan.py`）
  - 格子は，$k$ が $10^{-6}$ から $0.1$ の 448 点，$\varepsilon$ が 0 から 0.7 の 1401 点（刻み $5\times10^{-4}$）
  - 448 点の全ての $k$ で $\varepsilon_- < \varepsilon_+$（開きの最小は $k=0.1$ の $0.15197$）
  - $\varepsilon_- < \varepsilon < \varepsilon_+$ の 285863 点の全てで $|T| < 2$
  - $\varepsilon < \varepsilon_-$ の 161445 点の全てで $T > 2$，$\varepsilon_+ < \varepsilon \le 0.7$ の 180340 点の全てで $T < -2$
  - どの $k$ でも，この格子の上で，$T-2$ の符号の変わり目は 1 つ，$T+2$ の符号の変わり目は 1 つで，$T$ は $\varepsilon$ について減っている
- 有界である事そのものを，$k = 0.001, 0.01, 0.05, 0.1$ の各 5 点（計 20 点）で確かめた（`stability_scan.py`）
  - 範囲の中の 12 点（中央と，両端から $2\times10^{-3}$ だけ内側）では，モノドロミー行列の固有値の絶対値が 1 で，20000 周期ぶんの行列の冪の成分の最大は 115 以下，300 周期を直に積分した $|x|$ の最大も 115 以下
  - 範囲の外の 8 点（両端から $2\times10^{-3}$ だけ外側）では，固有値の絶対値の最大が 1.06 から 1.28 で，$|x|$ は $10^{9}$ を超えて伸びる
- 図 `boundary.png` の 2 本の実線が，計算した $\varepsilon_-(k)$ と $\varepsilon_+(k)$ に合う事を確かめた（`figure_compare.py`）
  - 画像の格子線で軸を合わせ，実線の画素の中心を，$k$ が 0.0021 から 0.0994 の 1227 列で読んだ
  - 画像と計算の差の最大は，下限で 0.00097，上限で 0.00077（1 画素は $\varepsilon$ で 0.00096）
  - 淡い青の塗りは，2 本の実線の間に在る（実線の縁の 1 画素を除く）
  - 図の「安定」「不安定」の区分は，上の格子の結果（$\varepsilon \le 0.7$）と合う
- 主張が使う記号 $x$，$T$，$x_1$，$x_2$，$\varepsilon_-$，$\varepsilon_+$ は主張の中に，$\varphi$，$\tau$，$k$，$\varepsilon$ は `kapitza-pendulum-eom` と `kapitza-pendulum` の主張に，定義が在る事を見た
- 図の凡例の語「有効的な運動方程式の条件」は，主張の文が，線 $\varepsilon = \sqrt{2k}$ の名前として定め，主張に含めないとしているので，未定義語に数えなかった
- 導出の 2 つの段が使う物は，前提 `kapitza-pendulum-eom` の無次元化した運動方程式と，標準の Floquet 理論だけである事を見た
  - $k > 0$ と $\varepsilon > 0$ は，`kapitza-pendulum` の主張が，記号の定義に添えて $g, l, a, \omega$ を正としている事から出る

## 未定義語

なし

## 隠れた仮定

なし

## 再現できなかった段

なし

## 確かめられなかった事

なし

## 留保

- 安定の範囲は，格子の点で確かめた（$k$ は $10^{-6}$ から $0.1$ の 448 点，$\varepsilon$ は 0 から 0.7 を刻み $5\times10^{-4}$）．格子の間と，$k < 10^{-6}$ は試していない
- 計算は倍精度．根は，方法の間で $3\times10^{-14}$ 以内で合う．格子の $T$ は，4 次の Runge–Kutta の 2000 刻みで，4000 刻みとの差は $1.3\times10^{-11}$ 以下
- 表の「小数第 5 位まで」は，四捨五入と読んだ
- 「最小の $\varepsilon > 0$」は，A と B では，刻み $5\times10^{-4}$ の格子での最初の符号の変わり目として取った．格子の間で $T$ が $\pm 2$ に触れて戻る根は，走査では見つからない．C は走査に依らず，A，B と合う
- 格子の点の安定は，$|T| < 2$ で判定した．$|T| < 2$ なら全ての解が有界で，$|T| > 2$ なら有界でない解が在る，という Floquet 理論の標準の結果に，導き直さずに頼った
- 有界である事を直に見たのは，20 点で，20000 周期（行列の冪）と 300 周期（直の積分）までである
- D は，Mathieu の特性値と周期解の標準の関係と，scipy.special の実装に，導き直さずに頼った
- 図は，画素から読んだ．精度は 1 画素（$\varepsilon$ で約 0.001）．$k < 0.002$ は，下限の線が立っていて，画素では比べていない
- 非線形の運動方程式での有界性は，試していない．主張が，安定性を線形化した方程式で判定すると定めている為
- $\varepsilon > 0.7$（図の外）は，主張が何も言っておらず，確かめる対象にしていない．$\varepsilon \le 6$ まで広げた走査では，表の 6 個の $k$ の全てで，$\varepsilon \approx 3.76$ から $4.01$ の辺りに，$|T| < 2$ となる幅 約 0.03 の区間が，もう 1 つ在った

## 数値の控え

- 表の値と，計算した根（小数第 10 位まで．A から D は，この桁まで同じ）
  - $k = 0.001$：$\varepsilon_-$ は表 0.04474，計算 0.0447409191．$\varepsilon_+$ は表 0.45570，計算 0.4557019498
  - $k = 0.005$：$\varepsilon_-$ は表 0.10022，計算 0.1002184118．$\varepsilon_+$ は表 0.46241，計算 0.4624088763
  - $k = 0.01$：$\varepsilon_-$ は表 0.14204，計算 0.1420381668．$\varepsilon_+$ は表 0.47077，計算 0.4707742453
  - $k = 0.02$：$\varepsilon_-$ は表 0.20174，計算 0.2017392648．$\varepsilon_+$ は表 0.48745，計算 0.4874450932
  - $k = 0.05$：$\varepsilon_-$ は表 0.32304，計算 0.3230408211．$\varepsilon_+$ は表 0.53700，計算 0.5369978453
  - $k = 0.1$：$\varepsilon_-$ は表 0.46620，計算 0.4662033644．$\varepsilon_+$ は表 0.61817，計算 0.6181702772
- $\varepsilon \le 6$ の走査（刻み $10^{-3}$）で，$|T| < 2$ となった格子の点の区間
  - $k = 0.001$：0.045 から 0.455 と，3.760 から 3.792
  - $k = 0.005$：0.101 から 0.462 と，3.769 から 3.800
  - $k = 0.01$：0.143 から 0.470 と，3.780 から 3.811
  - $k = 0.02$：0.202 から 0.487 と，3.803 から 3.833
  - $k = 0.05$：0.324 から 0.536 と，3.870 から 3.898
  - $k = 0.1$：0.467 から 0.618 と，3.981 から 4.005
- 走らせた命令（リポジトリの根から）
  - `python3 sfk/out/verify/inverted-stability-boundary/numerical/check_linearization.py`
  - `python3 sfk/out/verify/inverted-stability-boundary/numerical/table_roots.py`
  - `python3 sfk/out/verify/inverted-stability-boundary/numerical/stability_scan.py`
  - `python3 sfk/out/verify/inverted-stability-boundary/numerical/figure_probe.py`
  - `python3 sfk/out/verify/inverted-stability-boundary/numerical/figure_shade_probe.py`
  - `python3 sfk/out/verify/inverted-stability-boundary/numerical/figure_compare.py`
- 結果のファイルは，同じフォルダの `out_linearization.txt`，`out_table_roots.txt`，`out_stability_scan.txt`，`out_figure_compare.txt`
