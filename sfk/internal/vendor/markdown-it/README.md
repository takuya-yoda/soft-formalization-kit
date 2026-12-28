# markdown-it（同梱の第三者の物）

モジュールの本文（`.md`）を，依存図の頁と添付の頁の中で HTML にする為の物．頁の描画（`sfk/internal/graph/page/sfk_markdown.js`）が使う

| 項目 | 中身 |
|---|---|
| 版 | 15.1.0 |
| 取得元 | npm の配布物 `markdown-it@15.1.0` の `dist/browser/markdown-it.umd.min.js`（ブラウザ用の縮小版）．1 ファイルだけを，手を加えずに置いた |
| 大きさ | 103,133 バイト |
| SHA-256 | `477bf88cf6f75fe1d90c7e9f64e6494b4bb5f61c8502a13ac85257ec803f2d1c` |
| ライセンス | MIT（`LICENSE`．配布物に入っている文そのまま） |

縮小版には，markdown-it が頼る次の 5 つが畳み込まれている．それぞれのライセンスの文（各々の npm の配布物に入っている文そのまま）を `LICENSE-dependencies` に並べた

| 物 | 版 | ライセンス |
|---|---|---|
| mdurl | 2.1.0 | MIT |
| entities | 8.1.0 | BSD-2-Clause |
| uc.micro | 3.0.0 | MIT |
| linkify-it | 6.1.2 | MIT |
| punycode.js | 2.3.1 | MIT |

## 版を上げる時

1. 新しい版の `dist/browser/markdown-it.umd.min.js` と `LICENSE` に差し替え，この表を直す
2. 畳み込まれている物が変わっていないかを確かめ，`LICENSE-dependencies` を直す
3. テストを打つ（頁の描画のテストは Node が在る時だけ走る）
