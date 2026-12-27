# 検証レポート

## 対象

- モジュール：kapitza-pendulum
- 方法：literature
- 検証者：Claude Fable 5.2
- 日付：2026-12-27
- 検証の資料の指紋：d08fd9380d0719ce

## 読んだファイル

- sfk/VERIFYING.md
- sfk/out/verify/kapitza-pendulum/literature/material.md
- sfk/out/verify/kapitza-pendulum/literature/verification-report.md
- modules/kapitza-pendulum/pendulum.png
- https://api.crossref.org/works/10.1119/5.0295025
- https://api.crossref.org/works/10.1016/B978-0-08-010973-2.50015-X
- https://arxiv.org/abs/2507.02736
- https://arxiv.org/html/2507.02736v2
- https://arxiv.org/html/2507.02736v2/pendulum_plot_2.png
- https://arxiv.org/html/2507.02736v1
- https://doi.org/10.1119/5.0295025
- https://pubs.aip.org/ajp/article/94/8/647/3399024/Kapitza-s-pendulum-as-a-classical-prelude-to
- https://aipp.silverchair-cdn.com/article-minimal/3399024
- https://aipp.silverchair-cdn.com/aipp/content_public/journal/ajp/94/8/10.1119_5.0295025/1/m_647_1_5.0295025.figures.online.f1.jpeg
- https://doi.org/10.1016/B978-0-08-010973-2.50015-X
- https://linkinghub.elsevier.com/retrieve/pii/B978008010973250015X

## 確かめた事

- floquet-magnus-2026 の書誌が実在する事を，Crossref の記録（DOI 10.1119/5.0295025）で確かめた
  題，著者 4 名，誌名，巻 94，号 8，頁 647-654，年 2026 が，項目と合う
- floquet-magnus-2026 の eprint 2507.02736 を，arXiv の頁で確かめた
  題と著者 4 名が項目と合い，誌の参照（Am. J. Phys. 94, 647-654 (2026)）と関連 DOI（10.1119/5.0295025）が項目と合う
- floquet-magnus-2026 の種別は，査読誌の論文である（Crossref の種別は journal-article．arXiv にプレプリントが在る）
- dynamical-stability-1965 の書誌を，Crossref の記録（DOI 10.1016/B978-0-08-010973-2.50015-X）で確かめた
  題，書名，頁 714-725，年 1965，出版社 Elsevier が，項目と合う（題は，記録では全て大文字）
- dynamical-stability-1965 の種別は，書籍の章である（Crossref の種別は book-chapter）
- 主張「Kapitza 振り子は，支点が鉛直方向に振動する振り子である」は，floquet-magnus-2026 の Sec. I，Sec. II の冒頭，Fig. 1 と合う
- 主張の「重力加速度 $g$，振り子の長さ $l$，質量 $m$」は，floquet-magnus-2026 の Sec. II，式 (1)，式 (2)，Fig. 1 左と合う
  文献の記号は $g$，$\ell$，$m$ である
- 主張の「角度 $\varphi$ は真下から測る」は，floquet-magnus-2026 の Sec. II の角度の定義（下向きの鉛直，負の $y$ 軸から測る）と合う
  文献の記号は $\theta$ である
- 主張の「反時計周りに測る」は，floquet-magnus-2026 の Fig. 1 左（$x$ 軸が右向き，$y$ 軸が上向きで，角度は真下から $+x$ の側へ描かれている）と，式 (1) と合う
- 主張の「支点の変位は上向きを正として $a \cos\omega t$」は，floquet-magnus-2026 の Sec. I の支点の座標，Sec. II の冒頭，式 (2)，Fig. 1 と合う
  文献の記号は $y_{\mathrm{P}}(t) = A\cos(\omega t)$ で，$y$ 軸は Fig. 1 左で上向きである
- モジュールの図（pendulum.png）の配置（支点の上下の振動，真下から測る角度，下向きの $g$，長さ，質量）は，floquet-magnus-2026 の Fig. 1 左と合う
- 主張の「$g, l, m, a, \omega$ は正の実数」は，モジュールが置いた条件であり，floquet-magnus-2026 の設定（Sec. V の数値の例）と食い違わない
- 未定義語を，主張の節で見た
  $g$，$l$，$m$，$\varphi$，$a$，$\omega$ は，主張の中で定義されている
- 隠れた仮定は，導出が「なし」なので，見る物が無い

## 未定義語

なし

## 隠れた仮定

なし

## 再現できなかった段

なし

## 確かめられなかった事

なし

## 留保

- dynamical-stability-1965 は，本文を読めなかった（出版社の頁が取得を拒んだ）
- dynamical-stability-1965 の書誌のうち，著者は Crossref の記録に無く，突き合わせていない
- floquet-magnus-2026 の本文は，頁を取得する道具が返した抜き書きで読んだ（出版社の頁と，arXiv の v2 と v1 の HTML 版）
  全文を直に見てはいない．Fig. 1 は，出版社の頁の縮小画像を直に見た
- arXiv の HTML 版では，Fig. 1 の左の図を取得できなかった
  Fig. 1 左は，出版社の頁の画像だけで見た
- 角度の回転の向きは，floquet-magnus-2026 の文には書かれていない
  Fig. 1 左と式 (1) から読んだ
- 記号は，モジュールと floquet-magnus-2026 で違う（$\varphi$ と $\theta$，$a$ と $A$，$l$ と $\ell$）
  同じ量を指す物として突き合わせた
