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
Kapitza 振り子は倒立 $\varphi=\pi$ 周りで
$$
\varepsilon_-(k) < \varepsilon < \varepsilon_+(k)
$$
のとき安定化する．ここでの下限 $\varepsilon_-(k)$ と上限 $\varepsilon_+(k)$ は図 `boundary.png` のように振る舞う．


## 著者検証
- Claude, 数値実験（Floquet 理論を用いたモノドロミー行列解析）, 2026-12-22, @f72c7603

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

