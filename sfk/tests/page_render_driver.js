// 頁の描画のテスト（test_page_render.py）が Node で起動する，小さな仲立ち．
// 標準入力の JSON を読み，頁の描画の関数を呼び，描いた HTML の一覧を JSON で標準出力に返す
//
//   入力：{"as": "node" か "page", "calls": [[本文, 指定], …]}
//   出力：["<p>…</p>\n", …]（calls と同じ順）
//
// "node" は，Node の部品として読む（require）．
// "page" は，頁が <script> で読む時と同じ形で読む：require も module も無い場所に，
// markdown-it と頁の描画の 2 つのファイルを順に流し込み，大域の名前 sfkMarkdown から呼ぶ
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const TOOL = path.join(__dirname, "..");
const MARKDOWN_IT = path.join(TOOL, "vendor", "markdown-it", "markdown-it.umd.min.js");
const RENDER = path.join(TOOL, "page", "sfk_markdown.js");

function load(as) {
  if (as === "node") return require(RENDER);
  if (as === "page") {
    const page = vm.createContext({});
    for (const file of [MARKDOWN_IT, RENDER]) vm.runInContext(fs.readFileSync(file, "utf8"), page, { filename: file });
    return vm.runInContext("sfkMarkdown", page);
  }
  throw new Error("as は node か page：" + as);
}

const input = JSON.parse(fs.readFileSync(0, "utf8"));
const sfkMarkdown = load(input.as);
const out = input.calls.map(([text, options]) => sfkMarkdown.render(text, options));
process.stdout.write(JSON.stringify(out));
