# kapitza-pendulum-eom

## 属性
補題

## 要約
Kapitza 振り子の運動方程式

## 前提
- `kapitza-pendulum`
- 棒は質量の無い剛体で，おもりは質点である．摩擦と空気抵抗は無い

## 導出
- 解析力学の共通認識

## 主張
Kapitza 振り子の Lagrangian は，以下で与えられる
$$
\begin{aligned}
L = {} & \frac{m}{2} \left( l^2 \dot\varphi^2 - 2 a \omega l \, \dot\varphi \sin\omega t \, \sin\varphi + a^2 \omega^2 \sin^2\omega t \right) \\
& - m g \left( a \cos\omega t - l \cos\varphi \right)
\end{aligned}
$$
運動方程式は
$$
\ddot\varphi = - \frac{g}{l} \sin\varphi + \frac{a \omega^2}{l} \cos\omega t \, \sin\varphi
$$
無次元化して整理すると
$$
\frac{d^2 \varphi}{d\tau^2} = - \left( k - \varepsilon \cos\tau \right) \sin\varphi
$$
ここで
$$
\tau = \omega t, \quad
k = \frac{g}{l\omega^2}, \quad
\varepsilon = \frac{a}{l}
$$


## 著者検証
- Yoda, 手計算, 2026-12-27, @77097235
- Claude Fable 5.2, 手計算（レポート `verification/2026-12-27_derivation.md`）, 2026-12-27, @77097235

## 第三者検証
未検証

## 添付

## 文献
- dynamical-stability-1965
