# 検証レポート

## 対象

- モジュール：kapitza-pendulum-eom-eff
- 方法：derivation
- 検証者：Claude Fable 5.2
- 日付：2026-12-27
- 検証の資料の指紋：8f5be8b174e1d787

## 読んだファイル

- sfk/VERIFYING.md
- sfk/out/verify/kapitza-pendulum-eom-eff/derivation/material.md
- sfk/out/verify/kapitza-pendulum-eom-eff/derivation/verification-report.md
- modules/kapitza-pendulum/pendulum.png

## 確かめた事

- 導出の 1 段目（速いモードと遅いモードに分ける）：$\varphi = \phi + \Phi$ を，直接の前提 `kapitza-pendulum-eom` の無次元の運動方程式に代入し，$\Phi'' + \phi'' = -(k - \varepsilon\cos\tau)\sin(\Phi+\phi)$ を得た
  使った物は，直接の前提の主張と，対象の主張に在る分け方 $\varphi = \phi + \Phi$ だけである
- 導出の 2 段目（$\phi$ の 1 次までの近似）：$\sin(\Phi+\phi)$ を $\phi$ の 1 次まで展開し，$\Phi'' + \phi'' = -k\sin\Phi - k\phi\cos\Phi + \varepsilon\cos\tau\sin\Phi + \varepsilon\phi\cos\tau\cos\Phi$ を得た
  使った条件は，対象の主張に在る $\lvert\phi\rvert \ll 1$ である
- 2 段目の式を，1 周期の平均の部分と，振動する部分に分けられる事を確かめた
  使った条件は，対象の主張に在る「速いモードの 1 周期の平均が零」と「遅いモードが 1 周期の間でほとんど変化しない」（$\lvert d\Phi/d\tau\rvert \ll 1$）である
- 振動する部分の最低次が $\phi'' = \varepsilon\cos\tau\sin\Phi$ になる事を確かめた
  落とした項 $-k\phi\cos\Phi$ と $\varepsilon\cos\Phi\,(\phi\cos\tau - \langle\phi\cos\tau\rangle)$ は，対象の主張に在る $k \ll 1$ と $\varepsilon \ll 1$ の下で，$\phi''$ に比べて小さい
- 導出の 3 段目（速いモードの時間積分）：$\Phi$ を定数と見て $\phi'' = \varepsilon\cos\tau\sin\Phi$ を $\tau$ で 2 回積分し，$\phi = -\varepsilon\cos\tau\sin\Phi + C_1\tau + C_0$ を得た
  $\Phi$ を定数と見る事は，対象の主張に在る $\lvert d\Phi/d\tau\rvert \ll 1$ に拠る
- 積分定数が $C_1 = C_0 = 0$ になる事を確かめた
  $C_1 = 0$ は速いモードが周期を持つ事から，$C_0 = 0$ は対象の主張に在る「速いモードの 1 周期の平均が零」から出る
- 得た $\phi = -\varepsilon\cos\tau\sin\Phi$ の周期が $\tau$ で $2\pi$ であり，$\lvert\phi\rvert \le \varepsilon \ll 1$ で，対象の主張の条件 $\lvert\phi\rvert \ll 1$ と整合する事を確かめた
- 2 段目の式を $\tau$ の 1 周期 $2\pi$ で平均し，$\langle\cos\tau\rangle = 0$，$\langle\phi\rangle = 0$，$\langle\phi''\rangle = 0$，$\langle\cos^2\tau\rangle = 1/2$ を使って，$\Phi'' = -k\sin\Phi - \frac{\varepsilon^2}{2}\sin\Phi\cos\Phi$ を得た
- 得た式が，対象の主張の式 $\frac{d^2\Phi}{d\tau^2} = -\left(k + \frac{\varepsilon^2}{2}\cos\Phi\right)\sin\Phi$ と，符号と係数を含めて一致する事を確かめた
- 落とした項を 1 つ次の次数まで追い，遅いモードの式への補正が $k\varepsilon^2$ の大きさで，残した項 $k$ と $\varepsilon^2$ のどちらよりも小さい事を確かめた
- 対象の主張の言葉での条件が，直接の前提の定義と合う事を確かめた
  「支点の振動が重力による振動と比べて十分速い」は $k = g/(l\omega^2) \ll 1$ に，「支点の振幅が振り子の長さと比べて十分小さい」は $\varepsilon = a/l \ll 1$ に当たる
- 対象のモジュールが使う語と記号の定義を引けた
  $k$，$\varepsilon$，$\tau$ は直接の前提 `kapitza-pendulum-eom` の主張に，Kapitza 振り子，支点，$\varphi$，$g$，$l$，$a$，$\omega$ は上流の `kapitza-pendulum` の主張と図に，$\phi$ と $\Phi$ は対象の主張に在る

## 未定義語

なし

## 隠れた仮定

なし

## 再現できなかった段

なし

## 確かめられなかった事

なし

## 留保

- 導出の 3 段目の「時間積分」を，速いモードの式を $\tau$ で 2 回積分して $\phi$ を求める事と，式を速いモードの 1 周期で平均する事の，両方を指すと読んで追った
- 「速いモードの 1 周期」を，支点の振動の 1 周期（$\tau$ で $2\pi$）と読んだ．導き直した $\phi$ の周期は，これと一致した
- 近似は最低次で確かめた．落とした項は，1 つ次の次数を手で追っただけで，誤差の厳密な評価はしていない
- 文献 mechanics-1976 は開いていない．導出の段が文献を引いておらず，前提だけから導き直せた為である

## 導き直しの計算

- 記法：$'$ は $\tau$ での微分，$\langle\cdot\rangle$ は $\tau$ の 1 周期 $2\pi$ での平均
- 出発点（直接の前提）：$\varphi'' = -(k - \varepsilon\cos\tau)\sin\varphi$
- 代入と 1 次の展開：$\Phi'' + \phi'' = -k\sin\Phi - k\phi\cos\Phi + \varepsilon\cos\tau\sin\Phi + \varepsilon\phi\cos\tau\cos\Phi$
- 平均の部分：$\Phi'' = -k\sin\Phi + \varepsilon\cos\Phi\,\langle\phi\cos\tau\rangle$
- 振動する部分：$\phi'' = \varepsilon\cos\tau\sin\Phi - k\phi\cos\Phi + \varepsilon\cos\Phi\,(\phi\cos\tau - \langle\phi\cos\tau\rangle)$
- 振動する部分の最低次：$\phi'' = \varepsilon\cos\tau\sin\Phi$
- 積分：$\phi = -\varepsilon\cos\tau\sin\Phi$
- 平均の計算：$\langle\phi\cos\tau\rangle = -\varepsilon\sin\Phi\,\langle\cos^2\tau\rangle = -\frac{\varepsilon}{2}\sin\Phi$
- 結果：$\Phi'' = -k\sin\Phi - \frac{\varepsilon^2}{2}\sin\Phi\cos\Phi = -\left(k + \frac{\varepsilon^2}{2}\cos\Phi\right)\sin\Phi$
- 次の次数の速いモード：$\phi_1'' = k\varepsilon\cos\tau\sin\Phi\cos\Phi - \varepsilon^2\sin\Phi\cos\Phi\left(\cos^2\tau - \frac{1}{2}\right)$ から $\phi_1 = -k\varepsilon\cos\tau\sin\Phi\cos\Phi + \frac{\varepsilon^2}{8}\cos 2\tau\sin\Phi\cos\Phi$
- 次の次数の補正：$\varepsilon\cos\Phi\,\langle\phi_1\cos\tau\rangle = -\frac{k\varepsilon^2}{2}\sin\Phi\cos^2\Phi$
- $\Phi$ の時間変化からの補正：$\phi$ に $2\varepsilon\sin\tau\cos\Phi\,\Phi'$ が加わるが，$\langle\sin\tau\cos\tau\rangle = 0$ なので，遅いモードの式には最低次で寄与しない
- 倒立点での確かめ：$\Phi = \pi + x$ と置くと $x'' = \left(k - \frac{\varepsilon^2}{2}\right)x$ となり，$\varepsilon^2 > 2k$ で倒立が安定になる
