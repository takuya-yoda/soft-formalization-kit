// 頁の描画のテスト（test_page_render.py）が Node で起動する，小さな仲立ち．
// 標準入力から，1 行に 1 つの JSON（仕事）を読み，頁の描画の関数を呼び，描いた HTML の一覧を，1 行の JSON で
// 標準出力に返す．起こされたまま，標準入力が閉じるまで，仕事を受け続ける（補助の `ask_node`）．
// 頁の描画の JavaScript は，仕事ごとに読み直す（前の仕事の時に読んだ物を，使い回さない）
//
//   入力：{"as": "node" か "page", "calls": [[本文, 指定], …]}
//   出力：{"result": ["<p>…</p>\n", …]}（calls と同じ順）．止まった時は {"error": "…"}
//
// "node" は，Node の部品として読む（require）．頁の描画は，markdown-it を，自分から見た ../vendor/markdown-it/ から
// 読む．これは出力先での並び（page/ と vendor/ が並ぶ）で，道具の中の並び（internal/graph/page/ と internal/vendor/）
// とは違うので，一時フォルダに，出力先と同じ並びで 2 つのファイルを写して，そこから読む．
// "page" は，頁が <script> で読む時と同じ形で読む：require も module も無い場所に，
// markdown-it と頁の描画の 2 つのファイルを順に流し込み，大域の名前 sfkMarkdown から呼ぶ
"use strict";
const fs = require("fs");
const os = require("os");
const path = require("path");
const vm = require("vm");

const INTERNAL = path.join(__dirname, "..", "internal");
const MARKDOWN_IT = path.join(INTERNAL, "vendor", "markdown-it", "markdown-it.umd.min.js");
const RENDER = path.join(INTERNAL, "graph", "page", "sfk_markdown.js");

function loadAsNode() {
  const top = fs.mkdtempSync(path.join(os.tmpdir(), "sfk-test-"));
  try {
    const render = path.join(top, "page", path.basename(RENDER));
    const markdownIt = path.join(top, "vendor", "markdown-it", path.basename(MARKDOWN_IT));
    for (const [from, to] of [[RENDER, render], [MARKDOWN_IT, markdownIt]]) {
      fs.mkdirSync(path.dirname(to), { recursive: true });
      fs.copyFileSync(from, to);
    }
    return require(render);
  } finally {
    fs.rmSync(top, { recursive: true, force: true });
  }
}

function load(as) {
  if (as === "node") return loadAsNode();
  if (as === "page") {
    const page = vm.createContext({});
    for (const file of [MARKDOWN_IT, RENDER]) vm.runInContext(fs.readFileSync(file, "utf8"), page, { filename: file });
    return vm.runInContext("sfkMarkdown", page);
  }
  throw new Error("as は node か page：" + as);
}

function answer(input) {
  const sfkMarkdown = load(input.as);
  return input.calls.map(([text, options]) => sfkMarkdown.render(text, options));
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
