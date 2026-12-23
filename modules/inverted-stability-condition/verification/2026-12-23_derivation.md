# 検証レポート

## 対象

- モジュール：inverted-stability-condition
- 方法：derivation
- 検証者：Claude Fable 5.2
- 日付：2026-12-23
- 検証の資料の指紋：5837ad781f70afc7

## 読んだファイル

- sfk/VERIFYING.md
- sfk/out/verify/inverted-stability-condition/derivation/material.md
- sfk/out/verify/inverted-stability-condition/derivation/report.md

## 確かめた事

- 導出の段「固定点周りの安定性解析」を，前提 `kapitza-pendulum-eom-eff` の有効的な運動方程式だけから，手で導き直した
  途中の計算は「途中の計算」の節に在る
- $\Phi = \pi$ が有効的な運動方程式の固定点である事を，右辺に代入して確かめた（$\sin\pi = 0$）
- $\Phi = \pi + \delta$ と置いて $\delta$ の 1 次まで展開し，線形化した方程式 $d^2\delta/d\tau^2 = -(\varepsilon^2/2 - k)\,\delta$ を得た
- 線形化した方程式が，$\varepsilon^2/2 > k$ の時に調和振動，$\varepsilon^2/2 < k$ の時に指数的な発散になる事を確かめた
  $\varepsilon > 0$ より，安定の条件は $\varepsilon > \sqrt{2k}$ で，主張と合う
- 有効ポテンシャル $V(\Phi) = -k\cos\Phi + (\varepsilon^2/4)\sin^2\Phi$ を作り，$V''(\pi) = \varepsilon^2/2 - k$ を確かめた
  $\varepsilon > \sqrt{2k}$ の時，$\Phi = \pi$ は $V$ の狭義の極小で，線形化に依らずに安定である
- 境界 $\varepsilon = \sqrt{2k}$ では，$\delta$ の 3 次の項が $+k\delta^3/2$ で，倒立は安定でない事を確かめた
  主張の不等号が等号を含まない事と合う
- $\varepsilon = a/l$，$k = g/(l\omega^2)$ を代入して，$\varepsilon > \sqrt{2k}$ と $\omega > \sqrt{2gl}/a$ が同値である事を確かめた
- 微小な運動の角振動数が，$\tau$ について $\sqrt{\varepsilon^2/2 - k}$，$\tau = \omega t$ より $t$ について $\Omega = \omega\sqrt{\varepsilon^2/2 - k}$ である事を確かめた
  主張の式と合う
- 安定の条件 $\sqrt{2k} < \varepsilon$ が，前提の条件 $k \ll 1$，$\varepsilon \ll 1$ と両立する事を確かめた

## 未定義語

なし

## 隠れた仮定

なし

## 再現できなかった段

なし

## 確かめられなかった事

なし

## 留保

- 確かめたのは，遅いモード $\Phi$ の有効的な運動方程式の範囲での安定性である
  速いモード $\phi$ を含む元の運動方程式での安定性は，確かめていない
- 狭義の極小から安定を言う所は，保存系の標準の定理（Lagrange–Dirichlet の定理）に，導き直さずに頼った
- 2 つの条件の同値には，$a > 0$，$l > 0$，$\omega > 0$，$g > 0$ を，振幅・長さ・角振動数・重力加速度の標準の符号として使った
- 文献 `mechanics-1976` と `dynamical-stability-1965` は，導出の段が自分で導き直せたので，開いていない

## 途中の計算

有効的な運動方程式

$$
\frac{d^2\Phi}{d\tau^2} = -\left(k + \frac{\varepsilon^2}{2}\cos\Phi\right)\sin\Phi
$$

に $\Phi = \pi + \delta$ を入れる．$\sin(\pi+\delta) = -\sin\delta$，$\cos(\pi+\delta) = -\cos\delta$ より

$$
\frac{d^2\delta}{d\tau^2} = \left(k - \frac{\varepsilon^2}{2}\cos\delta\right)\sin\delta
= -\left(\frac{\varepsilon^2}{2} - k\right)\delta + \left(\frac{\varepsilon^2}{3} - \frac{k}{6}\right)\delta^3 + O(\delta^5)
$$

1 次の項から，$\varepsilon^2/2 > k$ の時，角振動数 $\sqrt{\varepsilon^2/2 - k}$（$\tau$ について）の調和振動である．$t$ に戻すと

$$
\Omega = \omega\sqrt{\frac{\varepsilon^2}{2} - k}
$$

境界 $\varepsilon^2 = 2k$ では，1 次の項が消え，3 次の係数は $2k/3 - k/6 = k/2 > 0$ で，$\delta$ は $0$ から離れる

条件の書き換え

$$
\varepsilon^2 > 2k
\;\Leftrightarrow\; \frac{a^2}{l^2} > \frac{2g}{l\omega^2}
\;\Leftrightarrow\; \omega^2 > \frac{2gl}{a^2}
\;\Leftrightarrow\; \omega > \frac{\sqrt{2gl}}{a}
$$

有効ポテンシャル

$$
V(\Phi) = -k\cos\Phi + \frac{\varepsilon^2}{4}\sin^2\Phi, \quad
V'(\Phi) = \left(k + \frac{\varepsilon^2}{2}\cos\Phi\right)\sin\Phi, \quad
V''(\pi) = \frac{\varepsilon^2}{2} - k
$$
