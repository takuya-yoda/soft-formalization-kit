// 配置の記憶のテスト（test_page_layout.py）が Node で起動する，小さな仲立ち．
// 標準入力から，1 行に 1 つの JSON（仕事）を読み，配置を作る関数を呼び，返った配置の一覧を，1 行の JSON で
// 標準出力に返す．起こされたまま，標準入力が閉じるまで，仕事を受け続ける（補助の `ask_node`）．
// 配置を作る JavaScript は，仕事ごとに読み直す（前の仕事の時に読んだ物を，使い回さない）
//
//   入力：{"as": "node" か "page", "calls": [指定, …]}（指定は sfkLayout.merge に渡す物）
//   出力：{"result": [{モジュール名: {x, y}}, …]}（calls と同じ順）．止まった時は {"error": "…"}
//
// "node" は，Node の部品として読む（require）．
// "page" は，頁が <script> で読む時と同じ形で読む：require も module も無い場所に，
// ファイルを流し込み，大域の名前 sfkLayout から呼ぶ
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const LAYOUT = path.join(__dirname, "..", "internal", "graph", "page", "sfk_layout.js");

function load(as) {
  if (as === "node") {
    delete require.cache[require.resolve(LAYOUT)];
    return require(LAYOUT);
  }
  if (as === "page") {
    const page = vm.createContext({});
    vm.runInContext(fs.readFileSync(LAYOUT, "utf8"), page, { filename: LAYOUT });
    return vm.runInContext("sfkLayout", page);
  }
  throw new Error("as は node か page：" + as);
}

function answer(input) {
  const sfkLayout = load(input.as);
  return input.calls.map(call => sfkLayout.merge(call));
}

require("readline").createInterface({ input: process.stdin }).on("line", line => {
  let reply;
  try {
    reply = { result: answer(JSON.parse(line)) };
  } catch (error) {
    reply = { error: String((error && error.stack) || error) };
  }
  process.stdout.write(JSON.stringify(reply) + "\n");
});
