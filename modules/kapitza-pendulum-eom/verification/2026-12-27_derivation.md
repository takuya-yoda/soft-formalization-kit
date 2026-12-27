# 検証レポート

## 対象

- モジュール：kapitza-pendulum-eom
- 方法：derivation
- 検証者：Claude Fable 5.2
- 日付：2026-12-27
- 検証の資料の指紋：4620e44b7aa44f73

## 読んだファイル

- sfk/VERIFYING.md
- sfk/out/verify/kapitza-pendulum-eom/derivation/material.md
- sfk/out/verify/kapitza-pendulum-eom/derivation/verification-report.md
- modules/kapitza-pendulum/pendulum.png

## 確かめた事

- 導出の段「解析力学の共通認識」を，Lagrangian を $T - U$ で作り，Euler–Lagrange 方程式を立てる標準の手順として，手で追った
  途中の式は「途中の計算」の節に在る
- おもりの位置を，`kapitza-pendulum` の主張（支点の変位は上向きを正として $a\cos\omega t$，角度 $\varphi$ は真下から測る，長さ $l$）と図から，$x = l\sin\varphi$，$y = a\cos\omega t - l\cos\varphi$ と書けた
- 運動エネルギーが $\frac{m}{2}\left(l^2\dot\varphi^2 - 2a\omega l\,\dot\varphi\sin\omega t\,\sin\varphi + a^2\omega^2\sin^2\omega t\right)$ になる事を，速度の 2 乗を展開して確かめた
  主張の Lagrangian の第 1 項と，符号と係数まで合う
- 位置エネルギーが $mg\left(a\cos\omega t - l\cos\varphi\right)$ になる事を，高さの基準を支点の振動の中心に置いて確かめた
  主張の Lagrangian の第 2 項と合う
- Euler–Lagrange 方程式を立てると，$\dot\varphi\sin\omega t\cos\varphi$ の項が両辺で消え，$m l^2$ で割って，主張の運動方程式 $\ddot\varphi = -\frac{g}{l}\sin\varphi + \frac{a\omega^2}{l}\cos\omega t\,\sin\varphi$ に届く事を確かめた
- 同じ運動方程式に，Newton の運動方程式から棒の張力を消去する別の道でも届く事を確かめた
- $\tau = \omega t$ と置くと $\frac{d^2}{dt^2} = \omega^2\frac{d^2}{d\tau^2}$ になり，$\omega^2$ で割って，主張の無次元の式 $\frac{d^2\varphi}{d\tau^2} = -\left(k - \varepsilon\cos\tau\right)\sin\varphi$ に届く事を確かめた
- $k = \frac{g}{l\omega^2}$ と $\varepsilon = \frac{a}{l}$ が，次元を持たない事を確かめた
- 割り算に使う $m$，$l$，$\omega$ が 0 でない事は，`kapitza-pendulum` の主張の「$g, l, m, a, \omega$ は正の実数」に在る事を確かめた
- 導出が使う事柄（棒が質量の無い剛体，おもりが質点，摩擦と空気抵抗が無い，支点が鉛直方向に $a\cos\omega t$ で動く）が，全て，対象のモジュールの前提か `kapitza-pendulum` の主張に在る事を確かめた
- 主張が使う記号 $m, l, \varphi, a, \omega, g$ の定義は `kapitza-pendulum` の主張に在り，$\tau, k, \varepsilon$ の定義は対象のモジュールの主張に在る事を確かめた

## 未定義語

なし

## 隠れた仮定

なし

## 再現できなかった段

なし

## 確かめられなかった事

なし

## 留保

- 導出の節は「解析力学の共通認識」の 1 行だけで，途中の段が書かれていない
  追ったのは，検証者が標準の手順で補った段である
- Euler–Lagrange 方程式が，時間に依る拘束（支点の強制振動）の下でも成り立つ事は，導き直さず，教科書の標準の結果として頼った
- Lagrangian は，時間の全微分と位置エネルギーの基準の分だけ任意である
  主張の式は，高さの基準を支点の振動の中心に置いた $T - U$ として確かめた
- 文献 dynamical-stability-1965 は，導出の段が引いていないので，読んでいない

## 途中の計算

- 座標：水平右向きに $x$，鉛直上向きに $y$，原点は支点の振動の中心
- 支点の位置：$(0,\ a\cos\omega t)$
- おもりの位置：$x = l\sin\varphi$，$y = a\cos\omega t - l\cos\varphi$
- 速度：$\dot x = l\dot\varphi\cos\varphi$，$\dot y = -a\omega\sin\omega t + l\dot\varphi\sin\varphi$
- 速度の 2 乗：$\dot x^2 + \dot y^2 = l^2\dot\varphi^2 - 2a\omega l\,\dot\varphi\sin\omega t\,\sin\varphi + a^2\omega^2\sin^2\omega t$
- 運動エネルギー：$T = \frac{m}{2}\left(\dot x^2 + \dot y^2\right)$
- 位置エネルギー：$U = mgy = mg\left(a\cos\omega t - l\cos\varphi\right)$
- $\frac{\partial L}{\partial\dot\varphi} = m l^2\dot\varphi - m a\omega l\sin\omega t\,\sin\varphi$
- $\frac{d}{dt}\frac{\partial L}{\partial\dot\varphi} = m l^2\ddot\varphi - m a\omega^2 l\cos\omega t\,\sin\varphi - m a\omega l\,\dot\varphi\sin\omega t\,\cos\varphi$
- $\frac{\partial L}{\partial\varphi} = -m a\omega l\,\dot\varphi\sin\omega t\,\cos\varphi - m g l\sin\varphi$
- Euler–Lagrange 方程式：$m l^2\ddot\varphi - m a\omega^2 l\cos\omega t\,\sin\varphi = -m g l\sin\varphi$
- $m l^2$ で割る：$\ddot\varphi = -\frac{g}{l}\sin\varphi + \frac{a\omega^2}{l}\cos\omega t\,\sin\varphi$
- Newton の道：棒の張力を $S$ として，$m\ddot x = -S\sin\varphi$，$m\ddot y = S\cos\varphi - mg$
- $S$ を消去：$\ddot x\cos\varphi + \ddot y\sin\varphi = -g\sin\varphi$
- 加速度：$\ddot x = l\ddot\varphi\cos\varphi - l\dot\varphi^2\sin\varphi$，$\ddot y = -a\omega^2\cos\omega t + l\ddot\varphi\sin\varphi + l\dot\varphi^2\cos\varphi$
- 代入：$l\ddot\varphi - a\omega^2\cos\omega t\,\sin\varphi = -g\sin\varphi$
  Euler–Lagrange 方程式から得た式と同じである
- 無次元化：$\tau = \omega t$ より $\ddot\varphi = \omega^2\frac{d^2\varphi}{d\tau^2}$
- $\omega^2$ で割る：$\frac{d^2\varphi}{d\tau^2} = -\frac{g}{l\omega^2}\sin\varphi + \frac{a}{l}\cos\tau\,\sin\varphi = -\left(k - \varepsilon\cos\tau\right)\sin\varphi$
