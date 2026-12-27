# kapitza-pendulum-eom-eff

## 属性
補題

## 要約
遅いモードの有効的な運動方程式

## 前提
- `kapitza-pendulum-eom`

## 導出
- 運動を速いモード $\phi$ と遅いモード $\Phi$ に分ける
- 速いモード $\phi$ の 1 次までの近似をする
- 速いモード $\phi$ を時間積分する

## 主張
Kapitza 振り子において，
支点の振動が重力による振動と比べて十分速く，
かつ支点の振幅が振り子の長さと比べて十分小さいことを仮定する
$$
k \ll 1, \quad
\varepsilon \ll 1.
$$
また速いモードの 1 周期の平均が零であることも仮定する．

この下で振り子の自由度を速いモードと遅いモードに分けて $\varphi = \phi+\Phi$ とし，
速いモード $\phi$ が十分小さく遅いモード $\Phi$ が 1 周期の間でほとんど変化しないものとする
$$
\lvert \phi \rvert \ll 1, \quad
\left\lvert \frac{d\Phi}{d\tau} \right\rvert \ll 1.
$$
このとき遅いモード $\Phi$ は以下の有効的な運動方程式に従う
$$
\frac{d^2 \Phi}{d\tau^2} =  -\left( k+\frac{\varepsilon^2}{2}\cos\Phi \right) \sin\Phi
$$



## 著者検証
- Yoda, 手計算, 2026-12-27, @716e003a
- Claude Fable 5.2, 手計算（レポート `verification/2026-12-27_derivation.md`）, 2026-12-27, @716e003a

## 第三者検証
未検証

## 添付
- 導出のノート `kapitza-pendulum-eom-eff.pdf` `kapitza-pendulum-eom-eff.tex`

## 文献
- mechanics-1976
