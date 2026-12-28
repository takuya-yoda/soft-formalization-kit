// 配置の記憶：覚えていた配置と，今の図の初期配置から，出す配置を作る
//
// 依存図の頁は，手で動かしたモジュールの位置を，ブラウザに覚えさせる（覚える・読む・ボタンの切り替えは，
// 頁の雛形 graph_template.html が行う）．頁を作り直すと，モジュールが増えたり減ったりする．この関数は，
// 覚えていた位置を，今の図のモジュールに当てはめる所だけを受け持つ．
// 画面（document）にも保存（localStorage）にも触れないので，頁の中でも Node でも同じに動く
//
// ---- 読み込み方
//
//   頁の中：大域の名前 sfkLayout が出来る
//       <script src="…/sfk_layout.js"></script>
//   Node（テスト）：const sfkLayout = require("…/sfk/internal/graph/page/sfk_layout.js");
//
// ---- 呼び方
//
//   sfkLayout.merge(指定)  →  { モジュール名 : { x, y } }（今の図の全てのモジュール）
//
//   指定
//     ids     : 今の図のモジュール名の一覧
//     init    : 今の図の初期配置．{ モジュール名 : { x, y } }（箱の左上）
//     saved   : 覚えていた配置．{ モジュール名 : { x, y } }．今の図に無い名前が在ってよい
//     edges   : 線の一覧．1 本が [前提のモジュール名, それを使うモジュール名]
//     heights : 箱の高さ．{ モジュール名 : 高さ }
//     width   : 箱の幅
//     gap     : 新しい箱と他の箱の間に空ける幅（省けば 16）
//
// ---- 決まり
//
//   - 覚えていたモジュールは，覚えていた位置に置く．箱の高さが変わって重なっても，動かさない
//     （人が決めた位置を，道具が変えない）
//   - 今の図に無いモジュールの記憶は，使わない（返す物にも入らない）
//   - 新しいモジュール（記憶に無い物）は，初期配置での位置に，繋がる相手（線の両側）のうち
//     覚えていた物が動かされた分の平均を足した所に置く．繋がる相手に覚えていた物が無ければ，
//     覚えていた全てのモジュールの平均を足す
//   - その位置が他の箱に重なる時は，重ならない最も近い所へずらす（24 の刻みで探す．同じ近さなら，
//     下，右の順に選ぶ）．探した範囲に空きが無ければ，ずらさない
//   - 記憶の中の，数でない値は，記憶に無い物として扱う
//   - 今の図のモジュールが 1 つも記憶に無ければ，初期配置をそのまま返す
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.sfkLayout = factory();
})(typeof globalThis !== "undefined" ? globalThis : self, function () {
  "use strict";

  const STEP = 24, REACH = 30;   // 空きを探す刻みと，探す範囲（刻みの数．上下左右に 720）
  const valid = p => !!p && typeof p === "object" && Number.isFinite(p.x) && Number.isFinite(p.y);

  // 探す順：近い順．同じ近さなら，下，右を先に
  const OFFSETS = [];
  for (let i = -REACH; i <= REACH; i++) for (let j = -REACH; j <= REACH; j++) OFFSETS.push([i, j]);
  OFFSETS.sort((a, b) => (a[0] * a[0] + a[1] * a[1]) - (b[0] * b[0] + b[1] * b[1]) || b[1] - a[1] || b[0] - a[0]);

  function merge(o) {
    const ids = o.ids || [], init = o.init || {}, saved = o.saved || {}, heights = o.heights || {};
    const width = o.width, gap = o.gap == null ? 16 : o.gap;
    const kept = ids.filter(id => valid(saved[id]) && valid(init[id]));
    const pos = {};
    for (const id of ids) pos[id] = { x: init[id].x, y: init[id].y };
    if (!kept.length) return pos;
    for (const id of kept) pos[id] = { x: saved[id].x, y: saved[id].y };

    const keptSet = new Set(kept), near = new Map(ids.map(id => [id, []]));
    for (const [s, t] of o.edges || []) {
      if (near.has(s) && keptSet.has(t)) near.get(s).push(t);
      if (near.has(t) && keptSet.has(s)) near.get(t).push(s);
    }
    const shift = list => {
      let dx = 0, dy = 0;
      for (const n of list) { dx += saved[n].x - init[n].x; dy += saved[n].y - init[n].y; }
      return { dx: dx / list.length, dy: dy / list.length };
    };
    const box = id => ({ x: pos[id].x, y: pos[id].y, h: heights[id] || 0 });
    const placed = kept.map(box);
    const free = (x, y, h) => placed.every(b => x + width + gap <= b.x || b.x + width + gap <= x || y + h + gap <= b.y || b.y + b.h + gap <= y);

    for (const id of ids) {
      if (keptSet.has(id)) continue;
      const d = shift(near.get(id).length ? near.get(id) : kept), h = heights[id] || 0;
      const x = Math.round(init[id].x + d.dx), y = Math.round(init[id].y + d.dy);
      const at = OFFSETS.find(([i, j]) => free(x + i * STEP, y + j * STEP, h)) || [0, 0];
      pos[id] = { x: x + at[0] * STEP, y: y + at[1] * STEP };
      placed.push(box(id));
    }
    return pos;
  }

  return { merge, valid };
});
