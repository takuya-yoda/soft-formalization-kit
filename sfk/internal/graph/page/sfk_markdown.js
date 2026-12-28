// 頁の描画：.md の文字列を，HTML の文字列にする
//
// モジュールの本文は，.md の文字のまま頁に埋め込まれ，頁の中で，この関数が HTML にする．
// 中身は，同梱の markdown-it に，自前の規則を足した物である（出来合いの数式のプラグインは
// 使っていない）．数式を組むのは KaTeX で，それは頁の側が行う．この関数は，数式を
// 「TeX の文字列と，表示か文中かの別を保った要素」にする所までを受け持つ．
// 画面（document）には触れないので，頁の中でも Node でも同じに動く
//
// ---- 読み込み方
//
//   頁の中：markdown-it を先に読む．大域の名前 sfkMarkdown が出来る
//       <script src="…/markdown-it.umd.min.js"></script>
//       <script src="…/sfk_markdown.js"></script>
//   Node（テスト）：const sfkMarkdown = require("…/sfk/internal/graph/page/sfk_markdown.js");
//       markdown-it は，このファイルから見た ../vendor/markdown-it/ から読む
//
// ---- 呼び方
//
//   sfkMarkdown.render(本文, 指定)  →  HTML の文字列
//
//   本文：.md の文字列（null の時は，空の文字列と同じ）
//   指定：省いてよい．次の 3 つを持てる
//     inline : true の時，段落（<p>）で包まず，1 行の文として描く（要約，添付の行など）
//     images : 画像の経路の表．{ 本文に書かれた画像の経路 : 頁から見たリンク先 }
//                例 { "fig.png": "../../modules/a/fig.png", "図/結果 1.png": "../../modules/a/%E5%9B%B3/…" }
//              鍵は，本文に書かれた経路（% の符号にしていない形）．値は，そのまま src に書く
//              （% の符号にするのは，表を作る側）．表に在る経路の <img> だけを直す．
//              表に無い経路（http から始まる物など）は，書かれた通りに残す．
//              Markdown の記法の画像にも，生の HTML で書いた <img> にも効く
//     files  : 添付のファイル名の表．{ ファイル名 : 頁から見たリンク先 か null }
//                例 { "run.py": "../../modules/a/run.py", "note.md": "attached/a/note.md.html", "無い.csv": null }
//              本文に `ファイル名` と書かれた所（文中のコード）のうち，表に在る名前を置き換える
//                リンク先が在る  →  <a href="リンク先" target="_blank" rel="noopener">ファイル名</a>
//                null            →  <span class="none">ファイル名（ファイルが無い）</span>
//              表に無い名前は <code> のまま．値は，そのまま href に書く
//
//   例
//     el.innerHTML = sfkMarkdown.render(m.claim, { images: m.images });
//     el.innerHTML = sfkMarkdown.render(a.text, { inline: true, files: a.files });
//
// ---- 数式の要素の形
//
//   文中の数式 $…$                <span class="math inline">TeX</span>
//   段落の中の表示の数式 $$…$$    <span class="math display">TeX</span>
//   行頭の $$ で始まる塊          <p class="math-block"><span class="math display">TeX</span></p>
//
//   TeX は，要素の中に文字として入っている（< > & は置き換えてある）．textContent で，
//   書かれた通りの TeX が取れる．KaTeX には，頁の側で次のように渡す
//     root.querySelectorAll("span.math").forEach(m => {
//       katex.render(m.textContent, m, { displayMode: m.classList.contains("display"), throwOnError: false, macros });
//     });
//   行頭の $$ の塊は，前後の文と別の段落になる．余白を詰める時は，p.math-block を手掛かりにする
//
// ---- 描き方の決まり
//
//   数式
//   - 区切りは $…$ と $$…$$ だけ．\(…\) と \[…\]，$$ で囲まない \begin{…} は，数式にしない
//   - $…$：開く $ の直後と，閉じる $ の直前は，空白でない．閉じる $ の直後は，数字でない
//     （「$5 と $10」は数式にならない）
//   - \$ と，コードの中の $ は，数式にしない
//   - 行頭の $$ は，塊として先に読む．段落・箇条書き・引用の途中でも始められ，中の行が
//     「- 」「+ 」「> 」「1. 」で始まっても，Markdown の記法に取られない
//   - 表示の数式の途中に空行が在る時は，数式にしない
//   - 数式の中の _ * \ [ ] < > は，Markdown の記法にも HTML にも取られない
//   - 数式として読めない書き方が 3 つ在る（書式の説明 FORMAT.md に載せる．tests/test_page_render.py の
//     「使えない書き方の今の振る舞い」に，今の振る舞いを記してある）：表の中の数式に | を直に書く事，
//     文中の数式を改行でまたいで次の行を「- 」「+ 」で始める事，文の途中で開いた $$ の中の行を
//     「- 」「+ 」で始める事
//
//   数式の他
//   - 日本語の行の途中の改行は，前後が共に全角の文字の時だけ消す（他は，空白として見える）
//   - 引用符と記号（" ' -- ... など）を，自動で置き換えない．URL を自動でリンクにしない
//   - 本文の中の生の HTML は，そのまま通す
//   - 画像は <img> のまま出す（キャプション付きの枠にしない）
//   - 表と取り消し線は，markdown-it の既定のまま使える
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(require("../vendor/markdown-it/markdown-it.umd.min.js"));
  else root.sfkMarkdown = factory(root.markdownit);
})(typeof globalThis !== "undefined" ? globalThis : self, function (markdownit) {
  "use strict";
  if (typeof markdownit !== "function") throw new Error("sfk_markdown.js より先に，markdown-it を読み込む");

  const DOLLAR = 0x24, BACKSLASH = 0x5c;
  const isSpace = c => /\s/.test(c);
  const isDigit = c => c >= "0" && c <= "9";

  // 数式の要素．TeX の文字列を，文字のまま（HTML で特別な文字だけを置き換えて）中に持つ
  function mathElement(md, tex, display) {
    return '<span class="math ' + (display ? "display" : "inline") + '">' + md.utils.escapeHtml(tex) + "</span>";
  }

  // src の from から to の手前までで，最初の「$$」の位置を返す．無ければ -1．\ の次の 1 字は読み飛ばす
  function findDollars(src, from, to) {
    for (let pos = from; pos + 1 < to; pos++) {
      const c = src.charCodeAt(pos);
      if (c === BACKSLASH) pos++;
      else if (c === DOLLAR && src.charCodeAt(pos + 1) === DOLLAR) return pos;
    }
    return -1;
  }

  // 文の中の数式：$…$（文中）と $$…$$（表示）
  function inlineMath(state, silent) {
    const src = state.src, start = state.pos, max = state.posMax;
    if (src.charCodeAt(start) !== DOLLAR) return false;
    const display = src.charCodeAt(start + 1) === DOLLAR;
    const width = display ? 2 : 1, from = start + width;
    let end = -1;
    if (display) {
      end = findDollars(src, from, max);
    } else {
      if (from >= max || isSpace(src[from])) return false;
      for (let pos = from; pos < max; pos++) {
        const c = src.charCodeAt(pos);
        if (c === BACKSLASH) { pos++; continue; }
        if (c !== DOLLAR) continue;
        if (isSpace(src[pos - 1])) continue;
        if (pos + 1 < src.length && isDigit(src[pos + 1])) continue;
        end = pos;
        break;
      }
    }
    if (end < 0 || src.slice(from, end).trim() === "") return false;
    if (!silent) {
      const token = state.push(display ? "math_display" : "math_inline", "math", 0);
      token.content = src.slice(from, end);
      token.markup = display ? "$$" : "$";
    }
    state.pos = end + width;
    return true;
  }

  // 行頭の $$ で始まる表示の数式は，塊として先に読む（段落・箇条書き・引用の途中でも始められる）．
  // 中の行が「- 」「+ 」「> 」「1. 」で始まっても，箇条書きや引用に取られない．
  // 次の時は塊にしない：閉じる $$ の後ろに文が続く（上の文の中の規則が読む），途中に空行が在る（数式にしない）
  function blockMath(state, startLine, endLine, silent) {
    if (state.sCount[startLine] - state.blkIndent >= 4) return false;
    const src = state.src;
    const open = state.bMarks[startLine] + state.tShift[startLine];
    if (src.charCodeAt(open) !== DOLLAR || src.charCodeAt(open + 1) !== DOLLAR) return false;
    let line = startLine, from = open + 2, close;
    for (;;) {
      close = findDollars(src, from, state.eMarks[line]);
      if (close >= 0) break;
      line++;
      if (line >= endLine || state.isEmpty(line) || state.sCount[line] < state.blkIndent) return false;
      from = state.bMarks[line] + state.tShift[line];
    }
    if (src.slice(close + 2, state.eMarks[line]).trim() !== "") return false;
    const tex = state.getLines(startLine, line + 1, state.blkIndent, false).trim().slice(2, -2);
    if (tex.trim() === "") return false;
    if (silent) return true;
    const token = state.push("math_block", "math", 0);
    token.block = true;
    token.content = tex;
    token.markup = "$$";
    token.map = [startLine, line + 1];
    state.line = line + 1;
    return true;
  }

  function mathRules(md) {
    md.block.ruler.before("fence", "math_block", blockMath, { alt: ["paragraph", "reference", "blockquote", "list"] });
    md.inline.ruler.before("escape", "math", inlineMath);
    md.renderer.rules.math_inline = (tokens, i) => mathElement(md, tokens[i].content, false);
    md.renderer.rules.math_display = (tokens, i) => mathElement(md, tokens[i].content, true);
    md.renderer.rules.math_block = (tokens, i) => '<p class="math-block">' + mathElement(md, tokens[i].content, true) + "</p>\n";
  }

  // 全角と見なす文字：ひらがな・カタカナ・漢字・全角の約物と記号・全角の英数字
  const WIDE = /[\u2E80-\u9FFF\uF900-\uFAFF\uFF00-\uFF60\uFFE0-\uFFE6\u{20000}-\u{3FFFF}]/u;

  // 行の途中の改行のうち，直前の文字と直後の文字が共に全角である物を消す．
  // 数式・強調・コードなどに接する改行は，そのまま残す（空白として見える）
  function wideLineBreaks(md) {
    md.core.ruler.push("sfk_wide_line_breaks", state => {
      for (const block of state.tokens) {
        if (block.type !== "inline" || !block.children) continue;
        const kids = block.children;
        for (let i = kids.length - 2; i > 0; i--) {
          if (kids[i].type !== "softbreak") continue;
          const before = kids[i - 1], after = kids[i + 1];
          if (before.type !== "text" || after.type !== "text" || !before.content || !after.content) continue;
          const last = Array.from(before.content).pop(), first = Array.from(after.content)[0];
          if (WIDE.test(last) && WIDE.test(first)) kids.splice(i, 1);
        }
      }
    });
  }

  const has = (table, key) => table != null && Object.prototype.hasOwnProperty.call(table, key);

  // 添付のファイル名：`名前` と書かれた所のうち，files の表に在る名前を，リンクに置き換える
  function fileLinks(md) {
    const code = md.renderer.rules.code_inline;
    md.renderer.rules.code_inline = (tokens, i, options, env, self) => {
      const name = tokens[i].content;
      if (!has(env.files, name)) return code(tokens, i, options, env, self);
      const href = env.files[name], shown = md.utils.escapeHtml(name);
      if (href == null) return '<span class="none">' + shown + "（ファイルが無い）</span>";
      return '<a href="' + md.utils.escapeHtml(String(href)) + '" target="_blank" rel="noopener">' + shown + "</a>";
    };
  }

  // 画像の経路：描いた後の <img> の src のうち，images の表に在る経路を，表のリンク先に置き換える．
  // Markdown の記法の画像も，生の HTML で書いた <img> も同じに扱う．コードと数式の中の文字は，
  // 描いた時に < が置き換わっているので，ここには掛からない
  const IMG_SRC = /(<img\b[^>]*?\ssrc\s*=\s*)(?:"([^"]*)"|'([^']*)')/gi;
  const unescapeAttr = s => s.replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
  function fixImages(md, html, images) {
    return html.replace(IMG_SRC, (all, head, double, single) => {
      const written = unescapeAttr(double != null ? double : single);
      let decoded = written;
      try { decoded = decodeURIComponent(written); } catch (e) { /* % の並びが符号でない時は，書かれた通りに引く */ }
      const key = has(images, decoded) ? decoded : has(images, written) ? written : null;
      return key == null ? all : head + '"' + md.utils.escapeHtml(String(images[key])) + '"';
    });
  }

  const md = markdownit({ html: true, linkify: false, typographer: false }).use(mathRules).use(wideLineBreaks).use(fileLinks);

  function render(text, options) {
    const o = options || {};
    const src = text == null ? "" : String(text);
    const env = { files: o.files || null };
    const html = o.inline ? md.renderInline(src, env) : md.render(src, env);
    return o.images ? fixImages(md, html, o.images) : html;
  }

  return { render };
});
