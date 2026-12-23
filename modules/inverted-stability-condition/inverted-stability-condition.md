# inverted-stability-condition

## 属性
結果

## 要約
有効的な運動方程式において，
支点の振動が十分に速いとき倒立は安定化する．

## 前提
- `kapitza-pendulum-eom-eff`

## 導出
- 固定点周りの安定性解析

## 主張
有効的な運動方程式 `kapitza-pendulum-eom-eff` が成り立つ限り，
倒立 $\varphi = \pi$ 周りの運動は
$$
\omega > \frac{\sqrt{2gl}}{a} \quad\Leftrightarrow\quad \varepsilon > \sqrt{2k}
$$
で安定になる．
なお倒立 $\varphi = \pi$ 周りの微小な運動は，角振動数
$$
\Omega = \omega\sqrt{\frac{\varepsilon^2}{2}-k}
$$
の振動運動である．


## 著者検証
- Yoda, 手計算, 2026-12-22, @6270e6e5
- Claude, 数値実験（平均する前の運動方程式を数値的に解いた）, 2026-12-22, @6270e6e5
- Claude Fable 5.2, 手計算（レポート `verification/2026-12-23_derivation.md`）, 2026-12-23, @6270e6e5

## 第三者検証
未検証

## 添付
- 導出のノート `derivation.pdf` `derivation.tex`
- 倒立の近くの運動を数値で解くスクリプト `inverted.py`
- スクリプトの結果の表 `inverted-results.md` と，同じ数値の CSV `inverted.csv`

## 文献
- mechanics-1976
- dynamical-stability-1965
