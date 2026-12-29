# 検証レポート

## 対象

- モジュール：kapitza-pendulum
- 方法：literature
- 検証者：Claude Opus 5.6
- 日付：2026-12-29
- 検証の資料の指紋：3f9cf633b063c094

## 読んだファイル

- sfk/VERIFYING.md
- sfk/out/verify/kapitza-pendulum/literature/material.md
- sfk/out/verify/kapitza-pendulum/literature/verification-report.md
- modules/kapitza-pendulum/pendulum.png
- refs/mechanics-1976.pdf
- https://api.crossref.org/works/10.1016/C2009-0-25569-3
- https://api.crossref.org/works/10.1016/B978-0-08-010973-2.50015-X
- https://doi.org/10.1016/C2009-0-25569-3
- https://doi.org/10.1016/B978-0-08-010973-2.50015-X
- https://linkinghub.elsevier.com/retrieve/pii/C20090255693
- https://linkinghub.elsevier.com/retrieve/pii/B978008010973250015X
- https://www.sciencedirect.com/science/article/pii/B978008010973250015X

## 確かめた事

- mechanics-1976 の書誌：DOI を Crossref で引き，題・年（1976）・出版社・ISBN が項目と合った．Crossref の記録に著者の欄は無いので，著者は PDF の標題紙で確かめ，項目と合った
- mechanics-1976 の PDF：標題紙と奥付の題・著者・年（第 3 版，1976）が，項目と合った．奥付の 10 桁の ISBN も，項目の 13 桁の ISBN に対応する
- mechanics-1976 の種別：書籍（教科書）
- dynamical-stability-1965 の書誌：DOI を Crossref で引き，題・収録書の題・頁（714--725）・年（1965）・出版社が項目と合った
- dynamical-stability-1965 の種別：書籍（論文集）の章
- 支点が鉛直方向に振動する振り子である事：mechanics-1976 の §5 問題 3 (c)（11--12 頁）と，§30 問題 1（95 頁）の設定と合う
- 記号 $g, l, m, a$：mechanics-1976 の §5 の問題の前書き（10 頁）と問題 3（11--12 頁）の，重力加速度，長さ，質量，支点の振幅と合う
- 角度 $\varphi$ を真下から測る事：mechanics-1976 の §5 問題 3 の座標の式と Fig. 3，§30 問題 1 の真下（$\phi = 0$）と真上（$\phi = \pi$）の値と合う．$x$ を右向き，$y$ を下向きに取り，質点の水平の変位が $l\sin\phi$ なので，正の向きは反時計回りであり，これも合う
- 支点の変位 $a\cos\omega t$：mechanics-1976 の §5 問題 3 (c) の振動の式と，同じ形である．振動数の記号は，文献の $\gamma$ がモジュールの $\omega$ に当たる
- 支点の変位の正の向き：文献は $y$ 軸が下向き，モジュールは上向きを正とする．時刻の原点を半周期ずらす（$t \to t + \pi/\omega$）と互いに移るので，同じ系の，座標の取り方の違いであり，食い違いではない
- 図 `pendulum.png`：支点の鉛直の振動，$g$ の向き，$l$，$m$，$\varphi$ の測り方が，主張の文と，上の文献の設定に合う

## 未定義語

なし

## 隠れた仮定

なし

## 再現できなかった段

なし

## 確かめられなかった事

なし

## 留保

- dynamical-stability-1965 の本文は，手元に PDF が無く，出版社の頁も開けず（HTTP 403），読めていない．主張の設定は，mechanics-1976 だけで確かめた
- dynamical-stability-1965 の著者は，Crossref の記録に著者の欄が無く，直に突き合わせていない．収録書の題に Kapitza の名が在る事だけを見た
- 「Kapitza 振り子」という呼び名は，mechanics-1976 の読んだ箇所（§5 の問題，§30，索引）には無い．§30 の脚注（94 頁）が，導出の考えを Kapitza に帰している事だけを見た．呼び名は，モジュールが付けた名として扱い，設定の中身を突き合わせた
- mechanics-1976 は，標題紙から序文まで，9--13 頁，91--96 頁，167--170 頁だけを読んだ
