# 流れ：モジュールが，依存図と検証の結果になるまで

正本のモジュールが，どの段を通って依存図になり，どの段を通って検証の行と確度になるかを書く．読むのは，依存図と検証の結果がどう作られるかを知りたい時と，道具を直す時である

流れは 2 つ在る

- **依存図の流れ**：モジュール → 検査 → 依存図の頁 → ブラウザの中の図
- **検証の流れ**：モジュール → 検証の資料 → 人工知能が書く検証レポート → 合否 → 検証の行 → 確度

2 つの流れは，同じ検査を通る．検査は，「検査」の節に 1 度だけ書く

## 読み方

- 経路は，道具のフォルダ `sfk/` からの相対で書く．`internal/check/checker.py` は，リポジトリの根から見た `sfk/internal/check/checker.py` である
- 出力の経路は，既定の出力先 `out/` の時の物を書く．設定の `out` を変えている時は，その出力先に読み替える
- `sfk/` の外に在る利用者の物（モジュール，文献の一覧，設定の `sfk.toml`）は，名前で呼ぶ
- 段ごとに，行う者を書く
  - **Python**：道具のコード．`python3` が動かす
  - **ブラウザ**：依存図の頁を開いたブラウザ．頁の雛形と，同梱の第三者の物を動かす
  - **人工知能**：Claude Code か Codex．文書で渡された手順に従って動く
- 規則そのもの（検査の規則，合否の規則など）は，ここには書かない．在り処を，「規則の在り処」の節に並べる

## 入口から部品まで

どのサブコマンドも，同じ順で入る．`python3 sfk graph` の時は，次の通りである

```text
python3 sfk graph             打つ命令
   │
   ▼
__main__.py                   入口．引数からサブコマンドを選び，結果と終了コードを出す
   │
   ▼
internal/commands/graph.py    口．部品を順に呼ぶ
   │
   ▼
internal/graph/ など           部品．流れの段を担う
```

- 入口は，内部を読む起点を，`internal/` の 1 つにする．部品は，フォルダの名前を付けて読まれる（`from check import checker` は，`internal/check/checker.py` を読む）
- 口は，サブコマンドと同じ名前のファイルである．入口が口から使う物は，`internal/commands/__init__.py` に在る
- 部品のフォルダのうち，`internal/check/` `internal/graph/` `internal/verify/` は，その部品を呼ぶサブコマンドと同じ名前である

| サブコマンド | 口 | 部品のフォルダ |
|---|---|---|
| `check` | `internal/commands/check.py` | `internal/check/` |
| `graph` | `internal/commands/graph.py` | `internal/graph/`．検査は `internal/check/` |
| `verify` | `internal/commands/verify.py` | `internal/verify/`．検査は `internal/check/` |
| `record` | `internal/commands/record.py` | `internal/verify/`．検査は `internal/check/` |
| `stamp` | `internal/commands/stamp.py` | `internal/check/`（検証の印） |
| `config` | `internal/commands/config.py` | `internal/core/`（設定） |
| `install` | `internal/commands/install.py` | `internal/lifecycle/` |
| `update` | `internal/commands/update.py` | `internal/lifecycle/` |
| `uninstall` | `internal/commands/uninstall.py` | `internal/lifecycle/` |

## 検査

検査は，`check` `graph` `verify` `record` の 4 つの口が，同じ 1 つの入口（`internal/check/checker.py`）から行う．2 つの流れの，最初の段である．読むだけで，何も書かない

```text
設定のファイル  モジュールの根の下の正本  文献の一覧  文献の PDF のフォルダ
   │
   ▼
[Python]  設定を読む
   │
   ▼
[Python]  読み取る → 依存を見る → 確度を導く → 文献を見る
          → 行が引くファイルを見る → 添付の頁になる .md を見る
   │
   ▼
検査の結果（モジュールの一覧，線，確度，誤り・警告・情報）
```

| 段 | 行う者 | する事 | 担うファイル | 受け取る物 → 渡す物 |
|---|---|---|---|---|
| 設定を読む | Python | 設定のファイルを読み，書かれていない項目を既定値で補い，全ての項目を確かめる | `internal/core/config.py`（`python3` に TOML を読む部品が無い時は，同梱の `internal/vendor/tomli/` で読む） | 設定のファイル（無ければ，全て既定値） → 確かめ済みの設定 |
| 検査の全体 | Python | 下の 6 つの段を，この順に呼び，結果を 1 つにまとめる | `internal/check/checker.py` | 確かめ済みの設定 → 検査の結果 |
| 読み取る | Python | モジュールの根の直下のフォルダから正本を読み，節，属性，前提，添付，本文の画像に分ける | `internal/core/modules.py` | 正本 → モジュールの一覧 |
| 依存を見る | Python | 前提の参照から線を作る．参照先が無い参照，自分自身への参照，重複，循環を見つける | `internal/check/depend.py` | モジュールの一覧 → 線 |
| 確度を導く | Python | 検証の節の行を読み，行の検証の印を今の印と比べ，著者検証と第三者検証の確度を導く | `internal/check/confidence.py`．今の検証の印を作るのは `internal/check/stamps.py` | モジュールの一覧，設定の段と方法 → 検証の行の読み，確度 |
| 文献を見る | Python | 文献の節を読み，文献の一覧から，書誌の 1 行とリンクを作る．文献の PDF のフォルダから，名前が合う PDF を探す | `internal/check/bibliography.py` | モジュールの一覧，文献の一覧，文献の PDF のフォルダ（設定の `refs`） → 引いた文献 |
| 行が引くファイルを見る | Python | 検証の行の方法の中に書かれた経路を，ファイルとして読む．検証レポートの時は，そこに書かれた指紋を，今の検証の資料の指紋と比べる | `internal/check/linked.py` | 検証の行の読み → 行が引くファイル |
| 添付の頁になる `.md` を見る | Python | 頁にならない `.md` と，頁の中で欠ける画像を見つける | `internal/graph/attached.py` | モジュールの一覧 → 頁についての結果 |

- どの段も，見つけた事を，検査の結果（誤り・警告・情報）に足す．結果の符号と文は，`internal/core/codes.py` の 1 か所に在る
- 確度は，人が書かず，この検査の中で，検証の行から導かれる

## 依存図の流れ

`python3 sfk graph` が，1 から 5 までを 1 度に通す．口は `internal/commands/graph.py` である．6 は，出来た頁を開いたブラウザが行う

```text
設定のファイル  モジュールの根の下の正本  文献の一覧  文献の PDF のフォルダ
   │
   ▼
[Python]    1 検査する
   │           検査の結果
   ▼
[Python]    2 添付の頁を作る
[Python]    3 検査結果の文書を作る
[Python]    4 依存図の頁を作る
   │           頁と文書の中身
   ▼
[Python]    5 出力先に書く
   │           out/graph.html  out/check.md  out/attached/  out/page/  out/vendor/
   ▼
[ブラウザ]  6 頁を描く
   │
   ▼
画面の依存図（箱，線，確度の丸印，選んだモジュールの詳細）
```

| 段 | 行う者 | する事 | 担うファイル | 受け取る物 → 渡す物 |
|---|---|---|---|---|
| 1 検査する | Python | 「検査」の節の全て | `internal/check/checker.py` | 設定のファイル，正本，文献の一覧，文献の PDF のフォルダ → 検査の結果 |
| 2 添付の頁を作る | Python | 添付の節に載った `.md` と，検証の行が引く `.md`（検証レポートなど）を，1 枚ずつ頁にする．`.md` の文字は，HTML にせず，そのまま頁に埋める | `internal/graph/attached.py`．雛形は `internal/graph/page/attached_template.html` | 検査の結果 → 添付の頁，依存図のリンクの向け先 |
| 3 検査結果の文書を作る | Python | 検査の結果を，文書と，標準出力の要約と，`--json` の欄にする | `internal/core/report.py` | 検査の結果 → 検査結果の文書 |
| 4 依存図の頁を作る | Python | 検査の結果と設定（属性と段の名前と色，題，数式のマクロ）を，図に渡すデータにして，雛形に埋める．本文は，`.md` の文字のまま埋める．箱の配置は，ここでは決めない | `internal/graph/depgraph.py`．雛形は `internal/graph/page/graph_template.html` | 検査の結果，2 の向け先 → 依存図の頁，頁が読む同梱の物の一覧 |
| 5 出力先に書く | Python | 出力先の，前回書いた物（一覧に載った物）だけを消して，作り直す．一覧に無いファイルには触れない．モジュールの根の下には書かない | `internal/core/output.py` | 2〜4 の物 → `out/graph.html`，`out/check.md`，添付の頁 `out/attached/`，頁が読む同梱の物の写し `out/page/` `out/vendor/`，書いた物の一覧 `out/sfk-written.json` |
| 6 頁を描く | ブラウザ | 頁に埋められたデータから，箱と線の配置を決めて描く．本文を HTML にし，数式を組む．選択，絞り込み，箱の移動，拡大と縮小に応える．手で動かした配置を，ブラウザに覚えさせる | `internal/graph/page/graph_template.html`（配置，描画，操作），`internal/graph/page/sfk_markdown.js`（本文を HTML にする），`internal/graph/page/sfk_layout.js`（覚えていた配置を，今の図に当てはめる），同梱の `internal/vendor/markdown-it/`（Markdown を読む）と `internal/vendor/katex/`（数式を組む）．添付の頁は `internal/graph/page/attached_template.html` | `out/graph.html` と，出力先の中の写し → 画面の依存図 |

- 依存図は，打つたびに，正本から作り直される．出力先の物を手で直しても，次に打つと，作り直される
- 6 でブラウザが動かすのは，頁（`out/graph.html`）の中の雛形と，出力先に写された物（`out/page/` `out/vendor/`）である．ネットワークは使わない．添付と画像は，出力先に写されず，頁が，モジュールのフォルダの元のファイルを，相対の経路で引く
- 確度は，1 で決まる．6 は，それを丸印の色にして出すだけである
- `python3 sfk check` は，1 と 3 だけを行い，`out/check.md` と，書いた物の一覧 `out/sfk-written.json` だけを書き直す．口は `internal/commands/check.py` である

## 検証の流れ

自動検証は，`python3 sfk verify` と `python3 sfk record` の 2 つの命令と，その間の人工知能で進む．口は `internal/commands/verify.py` と `internal/commands/record.py` である．命令を打つのは，自動検証を頼まれた人工知能である

```text
モジュールの根の下の正本
   │
   ▼  python3 sfk verify <モジュール>
[Python]     1 検査する
[Python]     2 組を決める
[Python]     3 検証の資料を作る
[Python]     4 検証レポートの雛形を作る
[Python]     5 作業の置き場に書く
   │            検証の資料，検証レポートの雛形，手順の文書の経路
   ▼
[人工知能]   6 別の文脈を起こす
[人工知能]   7 確かめて，検証レポートを書く
   │            検証レポート
   ▼  python3 sfk record <モジュール> --method <方法の符号>
[Python]     8 検査する
[Python]     9 検証レポートを読む
[Python]    10 検証の資料を作り直す
[Python]    11 合否を導く
[Python]    12 記録する（合格の時だけ）
[Python]    13 作業の置き場を消す（合格の時だけ）
   │            正本の検証の行，モジュールのフォルダの下の検証レポート
   ▼  python3 sfk check，python3 sfk graph
[Python]    14 確度を導く
```

| 段 | 行う者 | する事 | 担うファイル | 受け取る物 → 渡す物 |
|---|---|---|---|---|
| 1 検査する | Python | 「検査」の節の全て | `internal/check/checker.py` | 設定のファイル，正本，文献の一覧，文献の PDF のフォルダ → 検査の結果 |
| 2 組を決める | Python | モジュールと方法の符号の組ごとに，用意するか，外すかを決める．方法が選ばれていない時は，モジュールごとに，既定の 1 つを当てる | `internal/verify/pairing.py` | 検査の結果，名指されたモジュール，選ばれた方法の符号 → 用意する組，外す組とその理由 |
| 3 検証の資料を作る | Python | 人工知能に見せる範囲の全てを，1 つの `.md` にまとめ，その指紋を作る．著者検証と第三者検証と添付の節は，入れない | `internal/verify/material.py` | 検査の結果 → 検証の資料，指紋 |
| 4 検証レポートの雛形を作る | Python | モジュール，方法の符号，日付，指紋を書き込んだ雛形を作る．検証者だけを空けておく | `internal/verify/vreport.py` | 指紋，方法の符号 → 検証レポートの雛形 |
| 5 作業の置き場に書く | Python | 組ごとの作業の置き場に，検証の資料と雛形を書く．モジュールの根の下には書かない．書いた経路と，手順の文書の経路を，出力で言う | `internal/core/output.py` | 3 と 4 の物 → `out/verify/<モジュール>/<方法の符号>/` の下の，検証の資料と雛形 |
| 6 別の文脈を起こす | 人工知能（頼まれた会話の物） | 用意された組ごとに，会話の履歴を継がない別の文脈を起こし，5 の出力が言う経路だけを渡す．検証の資料と検証レポートを，自分では読まない | `SKILL.md` | 5 の出力 → 別の文脈への指示 |
| 7 確かめて，検証レポートを書く | 人工知能（別の文脈の物） | 手順の文書に従い，検証の資料を読んで，主張が前提から出るかを確かめ，雛形の経路に検証レポートを書く．合否は書かない | `VERIFYING.md` | 検証の資料，雛形 → 作業の置き場の検証レポート．数値実験の時は，スクリプトと結果も |
| 8 検査する | Python | 「検査」の節の全て．1 と同じ | `internal/check/checker.py` | 設定のファイル，正本，文献の一覧，文献の PDF のフォルダ → 検査の結果 |
| 9 検証レポートを読む | Python | 人工知能が作業の置き場に書いた物を，道具の出力の一覧に載せてから，検証レポートを読む | `internal/commands/record.py`，`internal/core/output.py` | 作業の置き場 → 検証レポートの中身 |
| 10 検証の資料を作り直す | Python | 今の正本から，検証の資料と指紋を作り直す | `internal/verify/material.py` | 検査の結果 → 今の検証の資料，今の指紋 |
| 11 合否を導く | Python | 検証レポートを，今の検証の資料に照らして読み，合否と，欠けの一覧を導く．検証レポートの指紋が今の指紋と合わない時と，形が崩れている時は，合否を導かずに止まる | `internal/verify/vreport.py` | 検証レポートの中身，10 の物 → 合否，欠けの一覧 |
| 12 記録する | Python | 合格の時だけ行う．検証レポートを，モジュールのフォルダの下の `verification/` に置き，正本の著者検証の節に，検証の行を 1 行書く．行には，検証者，方法の語，検証レポートの経路，日付，今の検証の印が入る．同じ検証者の，同じ方法の符号の前の行は，置き換える | `internal/verify/recorder.py`．行に書く方法の語は，`internal/check/confidence.py` が，設定から引く | 合格した検証レポート，今の検証の印 → 検証の行，置かれた検証レポート |
| 13 作業の置き場を消す | Python | 記録した組の作業の置き場を消す | `internal/core/output.py` | 作業の置き場 → なし |
| 14 確度を導く | Python | 次に `check` か `graph` を打った時に，検査が，書かれた検証の行から，確度を導く．依存図では，丸印の色と，検証レポートを開くリンクになる | `internal/check/confidence.py` | 検証の行 → 確度 |

- 不合格の時（終了コード 1）と，止まった時（終了コード 2）は，12 と 13 を行わない．モジュールのフォルダには，何も書かれない
- 道具の中で，既に在るモジュールの根の下に書くのは，12 だけである．書くのは，著者検証の節の検証の行と，モジュールのフォルダの下の `verification/` に限る．第三者検証の節には，書かない
- `verify` は 3 の前に，`record` は 9 の前に，行に書く方法の語が，設定の方法のどれかに当たる事を確かめる（`internal/check/confidence.py`）．当たらない時は，何も書かずに止まる

### 人工知能が決める事と，コードが決める事

| 決める事 | 決める者 | 段 | 在り処 |
|---|---|---|---|
| 主張が前提から出るか．確かめて分かった事と，見つけた欠けを，検証レポートに書く | 人工知能 | 7 | 確かめ方は，手順の文書 `VERIFYING.md` |
| どの組を用意し，どの組を外すか | コード | 2 | `internal/verify/pairing.py` |
| 人工知能に何を見せるか | コード | 3，10 | `internal/verify/material.py` |
| 合否 | コード | 11 | `internal/verify/vreport.py` |
| 検証の行と，検証レポートの置き場 | コード | 12 | `internal/verify/recorder.py` |
| 確度 | コード | 14 | `internal/check/confidence.py` |

- 人工知能は，合否も，検証の行も，確度も，書かない．コードは，主張が前提から出るかを，判断しない
- 6 と 7 は，文書の指示に頼っている．別の文脈が会話の履歴を継がない事と，検証の資料の他を読まない事は，仕組みでは塞いでいない．11 が見るのは，検証レポートに書かれた，読んだ物の申告である
- 記録の後に，前提か主張が変わると，行の検証の印が今の印と食い違い，14 は，その行を確度に数えない．導出など，検証の資料の他の所（文献の PDF を除く）が変わると，検証レポートの指紋が今の指紋と食い違い，検査が，情報として知らせる（確度は変わらない）

## フォルダの名前からは読めない依存

部品は，フォルダを跨いで，互いを読む．直す時に，見落とし易い物を挙げる

- **検査は，2 つの流れが共に使う**．`internal/check/checker.py` は，`check` と `graph` の他に，`verify` と `record` の口からも呼ばれる．検査の部品を直すと，依存図にも，自動検証にも効く
- **検査の部品が，自動検証の部品を読む**．`internal/check/linked.py` は，`internal/verify/material.py`（今の指紋）と `internal/verify/vreport.py`（検証レポートに書かれた指紋）を読む．検証の資料に入れる物を変えると，検査が出す情報も変わる
- **検証レポートの部品は，雛形と合否の両方を持つ**．`internal/verify/vreport.py` は，4 の雛形を作り，11 の合否を導く．節の名前は，この 1 つのファイルが，両方に使う
- **検査の全体が，依存図の部品を読む**．`internal/check/checker.py` は，`internal/graph/attached.py` を呼ぶ．どの `.md` が添付の頁になるかは，検査が知らせる事と，`graph` が作る頁の両方に効く
- **確度の部品は，検査の外からも読まれる**．`internal/check/confidence.py` を，`internal/graph/depgraph.py`（図に渡すデータ），`internal/verify/recorder.py` と `verify` `record` の口（行に書く方法の語）が読む
- **文献の部品は，検査の外からも読まれる**．`internal/check/bibliography.py` を，`internal/core/report.py` と `internal/commands/record.py` が読む．`internal/graph/depgraph.py` は，読む行を持たないが，文献の部品が作った，引いた文献を使う．`internal/verify/material.py` は，読む行を持たないが，文献の部品が読み取った `.bib` の項目と，文献の PDF の経路を使う
- **添付の頁の部品は，依存図の頁の部品を読む**．`internal/graph/attached.py` は，雛形を埋める所と，頁から見た経路を作る所を，`internal/graph/depgraph.py` から使う
- **出力の部品は，目録の部品を読む**．`internal/core/output.py` は，道具の物を出力として消さない為に，`internal/lifecycle/manifest.py` を読む
- **口と，流れのフォルダは，同じ名前である**．`internal/commands/check.py` は口で，`internal/check/` は部品のフォルダである．`graph` と `verify` も同じである

## 導入・更新・削除と，共通の部品

流れではないので，置き場と役割だけを書く

| 置き場 | 役割 |
|---|---|
| `internal/lifecycle/installer.py` | 導入・更新・削除の本体．道具の物を，目録に従って置く，差し替える，消す．止まる条件は，全てここに在る |
| `internal/lifecycle/manifest.py` | 目録（`manifest.json`）を作る，読む，今の中身と比べる |
| `internal/core/common.py` | 道具の版，置き場，結果の返し方（終了コード，`--json` の共通の欄） |
| `internal/core/config.py` | 設定を読み，確かめる．既定値を持つ |
| `internal/core/modules.py` | モジュールを読み取る．節と箇条書きの読み方を持つ |
| `internal/core/output.py` | 出力先に書く．前回書いた物の一覧を持ち，利用者の物と道具の物を守る |
| `internal/core/codes.py` | 検査の結果の符号と文 |
| `internal/core/report.py` | 検査の結果を，人向けと機械向けの形にする |
| `internal/vendor/` | 同梱の第三者の物．`internal/vendor/katex/`，`internal/vendor/markdown-it/`，`internal/vendor/tomli/`．ライセンスの文は，各々のフォルダに在る |
| `tests/` | 同梱のテスト．道具を直した後に，リポジトリの根で `python3 -m unittest discover -s sfk/tests` を打つ |

- 部品のフォルダ 5 つ（`internal/core/` `internal/check/` `internal/graph/` `internal/verify/` `internal/lifecycle/`）は，`internal/check/__init__.py` の様な，説明文だけのファイルを持つ．フォルダの名前を付けて部品を読む為の物で，消さない

## 規則の在り処

規則は，ここに写さない．直す時は，次の所を見る

| 規則 | 在り処 |
|---|---|
| モジュールの書式 | `FORMAT.md` |
| 検査の結果の符号の一覧 | `python3 sfk check --help`．元は `internal/core/codes.py` |
| 検査の規則 | 「検査」の節の，各々の段を担うファイルの，冒頭の説明文 |
| 確度の導き方，検証の行の読み方 | `internal/check/confidence.py` の冒頭 |
| 検証の印の作り方 | `internal/check/stamps.py` の冒頭 |
| 方法の既定と，組を外す規則 | `internal/verify/pairing.py` の冒頭．一覧は `python3 sfk verify --help` |
| 検証の資料に入れる物と，指紋の作り方 | `internal/verify/material.py` の冒頭 |
| 合否の規則 | `internal/verify/vreport.py` の冒頭．一覧は `python3 sfk record --help` |
| 人工知能の確かめ方 | `VERIFYING.md` |
| 検証の行の書き方と，検証レポートの置き場 | `internal/verify/recorder.py` の冒頭 |
| 設定の項目と既定値 | `python3 sfk config` と `python3 sfk config --help`．元は `internal/core/config.py` |
| 道具が書く範囲と，消す範囲 | `internal/core/output.py` と `internal/lifecycle/installer.py` の冒頭 |

## v1.1.1 までの置き場との対応

v1.1.1 までは，道具の中身が，`sfk/` の直下に並んでいた．v1.1.2 で，全てを `internal/` の下に移した．ファイルの名前は，1 つも変わっていない

| v1.1.1 までの置き場 | 今の置き場 |
|---|---|
| `sfk/` の直下の，部品のファイル | `internal/` の下の，5 つのフォルダ（`internal/core/` `internal/check/` `internal/graph/` `internal/verify/` `internal/lifecycle/`）のどれか．この文書を，ファイルの名前で探すと，今の経路が出る |
| `sfk/` の直下の，口のフォルダ | `internal/commands/` |
| `sfk/` の直下の，頁の雛形のフォルダ | `internal/graph/page/` |
| `sfk/` の直下の，同梱の第三者の物のフォルダ | `internal/vendor/` |

- 入口（`__main__.py`），文書（`SKILL.md` `FORMAT.md` `TEMPLATE.md` `VERIFYING.md`），目録（`manifest.json`），同梱のテスト（`tests/`），出力先（`out/`）は，動いていない
- 入口が読むのは，`internal/` の下だけである．`sfk/` の直下に残っている古い部品は，読まれない．古い部品に加えていた直しは，今の経路の，同じ名前のファイルに写す
