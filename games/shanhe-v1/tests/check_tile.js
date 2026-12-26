// 讀取 fuzz_tile.py 的指令串，在 JavaScript 核心重跑：地形高度、錯誤碼、狀態雜湊、存檔都要相同，存檔要讀得回來。
const { V, T } = require('./tile_node.js'), runs = JSON.parse(require('fs').readFileSync(0)); let n = 0, bad = 0, pts = 0; const codes = {}, kinds = {};
for (const run of runs) {
  const g = new T.Realm(run.o), L = T.L(g.s); for (const [x, y, h, w] of run.land) { pts++; const q = L.water(x, y); if (L.height(x, y) !== h || (q === null ? -1 : q) !== w) { if (bad++ < 5) console.log('LAND', run.o, x, y, h, L.height(x, y), w, q); break; } }
  for (const [i, [op, a, code, d]] of run.rows.entries()) { let c = ''; try { g.send(op, a); } catch (e) { if (!e.code) throw e; c = e.code; } n++; codes[c] = (codes[c] || 0) + 1; if (c !== code || d && V.digest(g.s).slice(0, 16) !== d) { if (bad++ < 5) console.log('DIFF', JSON.stringify(run.o), i, op, JSON.stringify(a), code, c, g.s.on.k); break; } }
  const sv = g.save(); if (V.digest(g.s) !== run.end || V.digest(T.view(g.s)) !== run.view || V.digest(sv) !== run.save) { if (bad++ < 5) console.log('END', run.o); } else if (V.digest(T.Realm.load(sv).s) !== run.end) { bad++; console.log('LOAD', run.o); } for (const z of g.s.log) kinds[z.k + ':' + z.by] = (kinds[z.k + ':' + z.by] || 0) + 1;
}
console.log(JSON.stringify({ runs: runs.length, commands: n, land: pts, bad, codes, kinds })); process.exit(bad ? 1 : 0);
