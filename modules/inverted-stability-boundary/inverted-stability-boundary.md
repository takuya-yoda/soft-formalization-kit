# inverted-stability-boundary

## 属性
結果

## 要約
倒立安定条件の数値解．
ある有限の範囲でのみ倒立は安定化する．

## 前提
- `kapitza-pendulum-eom`

## 導出
- 運動方程式を倒立点周りで線形化する
- Floquet 理論を用いたモノドロミー行列解析（文献 mathematical-methods-1989）

## 主張
Kapitza 振り子の無次元化した運動方程式を，倒立 $\varphi=\pi$ 周りで線形化する．
倒立からのずれを $x = \varphi - \pi$ とすると，$x$ の 1 次までで
$$
\frac{d^2 x}{d\tau^2} = \left( k - \varepsilon \cos\tau \right) x
$$
となる．
倒立の安定性はこの線形化した方程式で判定し，全ての解 $x(\tau)$ が $\tau \ge 0$ で有界であるとき，倒立は安定であると呼ぶことにする．

線形化した方程式の解のうち，初期値が $(x, dx/d\tau) = (1, 0)$ のものを $x_1$，$(0, 1)$ のものを $x_2$ とし，
1 周期のモノドロミー行列の跡を
$$
T(k, \varepsilon) = x_1(2\pi) + \frac{d x_2}{d\tau}(2\pi)
$$
とする．
$k$ を固定したとき，$T = +2$ となる最小の $\varepsilon > 0$ を下限 $\varepsilon_-(k)$，
$T = -2$ となる最小の $\varepsilon > 0$ を上限 $\varepsilon_+(k)$ と定義する．

このとき $0 < k \le 0.1$ の範囲で，Kapitza 振り子は倒立 $\varphi=\pi$ 周りで
$$
\varepsilon_-(k) < \varepsilon < \varepsilon_+(k)
$$
のとき安定化する．ここでの下限 $\varepsilon_-(k)$ と上限 $\varepsilon_+(k)$ は下図のように振る舞う．

![倒立が安定である範囲](boundary.png)

図の破線「有効的な運動方程式の条件 $\varepsilon^2 = 2k$」は，比較の為に描いた線 $\varepsilon = \sqrt{2k}$ であり，この主張には含めない．

代表の $k$ での値は以下の通りである（小数第 5 位まで）

| $k$ | $\varepsilon_-(k)$ | $\varepsilon_+(k)$ |
|---|---|---|
| 0.001 | 0.04474 | 0.45570 |
| 0.005 | 0.10022 | 0.46241 |
| 0.01 | 0.14204 | 0.47077 |
| 0.02 | 0.20174 | 0.48745 |
| 0.05 | 0.32304 | 0.53700 |
| 0.1 | 0.46620 | 0.61817 |


## 著者検証
- Claude Fable 5.2, 数値実験（Floquet 理論を用いたモノドロミー行列解析）, 2026-12-27, @9ff39b28
- Claude Fable 5.2, 数値実験（レポート `verification/2026-12-27_numerical.md`）, 2026-12-27, @9ff39b28

## 第三者検証
未検証

## 添付
- 数値計算の方法 `method.md`
- 数値計算スクリプト `boundary.py`
- 安定な範囲の図 `boundary.png` と結果まとめ `boundary-results.md`
- 数値データ `boundary.csv` `boundary-scan.csv` `boundary-steps.csv`


## 文献
- mathematical-methods-1989
- mathieu-functions-dlmf

