// 配置の記憶のテスト（test_page_layout.py）が Node で起動する，小さな仲立ち．
// 標準入力の JSON を読み，配置を作る関数を呼び，返った配置の一覧を JSON で標準出力に返す
//
//   入力：{"as": "node" か "page", "calls": [指定, …]}（指定は sfkLayout.merge に渡す物）
//   出力：[{モジュール名: {x, y}}, …]（calls と同じ順）
//
// "node" は，Node の部品として読む（require）．
// "page" は，頁が <script> で読む時と同じ形で読む：require も module も無い場所に，
// ファイルを流し込み，大域の名前 sfkLayout から呼ぶ
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const LAYOUT = path.join(__dirname, "..", "page", "sfk_layout.js");

function load(as) {
  if (as === "node") return require(LAYOUT);
  if (as === "page") {
    const page = vm.createContext({});
    vm.runInContext(fs.readFileSync(LAYOUT, "utf8"), page, { filename: LAYOUT });
    return vm.runInContext("sfkLayout", page);
  }
  throw new Error("as は node か page：" + as);
}

const input = JSON.parse(fs.readFileSync(0, "utf8"));
const sfkLayout = load(input.as);
process.stdout.write(JSON.stringify(input.calls.map(call => sfkLayout.merge(call))));
