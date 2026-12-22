# KaTeX（同梱の第三者の物）

数式を組む物．依存図の頁と添付の頁が使う．`graph` が，このフォルダの中身（この説明を除く）を出力先の `vendor/katex/` に写し，頁は出力先の中の写しを読む（ネットワークは要らない）

| 項目 | 中身 |
|---|---|
| 版 | 0.16.11 |
| 取得元 | npm の配布物 `katex@0.16.11` の `dist/` から，`katex.min.js`，`katex.min.css`，`fonts/` の `.woff2` の 20 個．手を加えずに置いた |
| SHA-256（`katex.min.js`） | `e6bfe5deebd4c7ccd272055bab63bd3ab2c73b907b6e6a22d352740a81381fd4` |
| SHA-256（`katex.min.css`） | `717bc9ae7853b61f0f76455dddf0ecd4f527a783f42de2ac24684899c1c46258` |
| ライセンス | MIT（`LICENSE`．配布物に入っている文そのまま） |

- フォントは `.woff2` だけを置いている．`katex.min.css` は `.woff` と `.ttf` も引くが，`.woff2` を読めるブラウザは他を読みに行かない
- 頁が KaTeX を読めない時は，数式は TeX の文字のまま出る

## 版を上げる時

1. 新しい版の `dist/` の `katex.min.js`，`katex.min.css`，`fonts/*.woff2`，`LICENSE` に差し替え，この表を直す
2. 依存図の頁を開いて，数式が組まれる事を目で確かめる（KaTeX の組版は，自動のテストでは試していない）
