# 検証レポート

## 対象

- モジュール：inverted-stability-condition
- 方法：derivation
- 検証者：Claude Fable 5.2
- 日付：2026-12-27
- 検証の資料の指紋：a250364cd04af21f

## 読んだファイル

- sfk/VERIFYING.md
- sfk/out/verify/inverted-stability-condition/derivation/material.md
- sfk/out/verify/inverted-stability-condition/derivation/verification-report.md
- modules/kapitza-pendulum/pendulum.png

## 確かめた事

- 導出の段「固定点周りの安定性解析」を，直接の前提 `kapitza-pendulum-eom-eff` の有効的な運動方程式だけから，手で導き直した
  途中の計算は，下の「途中の計算」の節に在る
- $\Phi = \pi$ が有効的な運動方程式の固定点である事を確かめた
  右辺の因子 $\sin\Phi$ が $\Phi = \pi$ で零になる事に依る
- $\Phi = \pi + \eta$ と置いて $\eta$ の 1 次まで展開し，線形化した式 $d^2\eta/d\tau^2 = -(\varepsilon^2/2 - k)\,\eta$ を得た
- 線形化した式の係数 $\varepsilon^2/2 - k$ が正である事と，$\varepsilon > \sqrt{2k}$ が同値である事を確かめた
  $\varepsilon = a/l > 0$ と $k = g/(l\omega^2) > 0$ を使った
- $\varepsilon > \sqrt{2k}$ と $\omega > \sqrt{2gl}/a$ が同値である事を，$k$ と $\varepsilon$ の定義を代入して確かめた
  $g, l, a, \omega$ が正の実数である事を使った
- $\varepsilon > \sqrt{2k}$ の下で，$\eta$ が $\tau$ について角振動数 $\sqrt{\varepsilon^2/2 - k}$ の単振動をする事を確かめた
- $\tau = \omega t$ を使って，$t$ についての角振動数が $\Omega = \omega\sqrt{\varepsilon^2/2 - k}$ になる事を確かめた
- $\varepsilon > \sqrt{2k}$ の下で，有効ポテンシャル $U(\Phi) = -k\cos\Phi + (\varepsilon^2/4)\sin^2\Phi$ が $\Phi = \pi$ で狭義の極小を持つ事を確かめた
  $U''(\pi) = \varepsilon^2/2 - k > 0$ に依る
- 有効的な運動方程式が，保存量 $E = \tfrac{1}{2}(d\Phi/d\tau)^2 + U(\Phi)$ を持つ事を確かめた
  これと $U$ の狭義の極小から，線形化に依らずに，$\Phi = \pi$ 周りの運動が安定である事に届いた
- 得た角振動数が，直接の前提の条件と矛盾しない事を確かめた
  $\varepsilon \ll 1$ の下で $\sqrt{\varepsilon^2/2 - k} \ll 1$ であり，微小な振幅の運動は $\lvert d\Phi/d\tau \rvert \ll 1$ を満たす
- 安定の条件 $\varepsilon > \sqrt{2k}$ が，直接の前提の条件 $k \ll 1$，$\varepsilon \ll 1$ と両立する事を確かめた
  $k$ が $\varepsilon^2$ の程度の時に両立する
- 対象のモジュールが使う語と記号の全てに，定義が在る事を確かめた
  $\Phi$ と有効的な運動方程式は `kapitza-pendulum-eom-eff`，$g, l, a, \omega$ と角度の測り方は `kapitza-pendulum`，$k, \varepsilon, \tau$ は `kapitza-pendulum-eom`，$\Omega$ は対象のモジュールの主張に在る
- 画像 `modules/kapitza-pendulum/pendulum.png` で，倒立が $\varphi = \pi$ に当たる事を確かめた
- 導き直しに使った物が，直接の前提の主張，上流の主張に在る記号の定義と値の範囲，微積分の標準の道具だけである事を確かめた

## 未定義語

なし

## 隠れた仮定

なし

## 再現できなかった段

なし

## 確かめられなかった事

なし

## 留保

- 導出の節は「固定点周りの安定性解析」の 1 行だけであり，段の内訳（固定点の確認，線形化，符号の条件，変数の書き換え）は，検証者が補って追った
- 角振動数 $\Omega$ の主張は，直前の文の条件 $\varepsilon > \sqrt{2k}$ の下の物と読んで確かめた
- 保存系で，ポテンシャルの狭義の極小が安定な釣り合いである事（Lagrange–Dirichlet の定理）は，導き直さずに，標準の結果として頼った
- 文献 `mechanics-1976` と `dynamical-stability-1965` は，開いていない
  導出の段が文献を引いておらず，自分で導き直せた為である

## 途中の計算

- 有効的な運動方程式は $d^2\Phi/d\tau^2 = -\left(k + \tfrac{\varepsilon^2}{2}\cos\Phi\right)\sin\Phi$ である
- $\Phi = \pi + \eta$ と置くと，$\sin(\pi + \eta) = -\sin\eta$，$\cos(\pi + \eta) = -\cos\eta$ である
- 代入すると，$d^2\eta/d\tau^2 = \left(k - \tfrac{\varepsilon^2}{2}\cos\eta\right)\sin\eta$ になる
  この式は，近似の無い，厳密な書き換えである
- $\eta$ の 1 次までで，$d^2\eta/d\tau^2 = \left(k - \tfrac{\varepsilon^2}{2}\right)\eta = -\left(\tfrac{\varepsilon^2}{2} - k\right)\eta$ になる
- $\tfrac{\varepsilon^2}{2} - k > 0$ の時，解は $\eta = A\cos\left(\sqrt{\tfrac{\varepsilon^2}{2} - k}\;\tau + \delta\right)$ である
- $\tau = \omega t$ を入れると，$\eta = A\cos(\Omega t + \delta)$，$\Omega = \omega\sqrt{\tfrac{\varepsilon^2}{2} - k}$ になる
- $\varepsilon > 0$，$k > 0$ なので，$\tfrac{\varepsilon^2}{2} > k \Leftrightarrow \varepsilon > \sqrt{2k}$ である
- $\varepsilon = a/l$，$k = g/(l\omega^2)$ を入れると，$\tfrac{a}{l} > \sqrt{\tfrac{2g}{l\omega^2}} = \tfrac{1}{\omega}\sqrt{\tfrac{2g}{l}}$ になる
- 両辺に $\omega l/a > 0$ を掛けると，$\omega > \tfrac{l}{a}\sqrt{\tfrac{2g}{l}} = \tfrac{\sqrt{2gl}}{a}$ になる
- 有効ポテンシャルを $U(\Phi) = -k\cos\Phi + \tfrac{\varepsilon^2}{4}\sin^2\Phi$ と置くと，$-dU/d\Phi = -\left(k + \tfrac{\varepsilon^2}{2}\cos\Phi\right)\sin\Phi$ であり，運動方程式の右辺と合う
- $U''(\Phi) = k\cos\Phi + \tfrac{\varepsilon^2}{2}\cos 2\Phi$ なので，$U'(\pi) = 0$，$U''(\pi) = \tfrac{\varepsilon^2}{2} - k$ である
- 運動方程式に $d\Phi/d\tau$ を掛けて積分すると，$E = \tfrac{1}{2}(d\Phi/d\tau)^2 + U(\Phi)$ が一定になる
- 主張が求めていない向きも見た：$\varepsilon < \sqrt{2k}$ の時は，線形化した式の係数が負になり，$\eta$ は指数関数で増える
- 主張が求めていない境目も見た：$\varepsilon = \sqrt{2k}$ の時は，$U(\pi + \eta) = k - \tfrac{k}{8}\eta^4 + O(\eta^6)$ で，$\Phi = \pi$ は $U$ の極大になる
