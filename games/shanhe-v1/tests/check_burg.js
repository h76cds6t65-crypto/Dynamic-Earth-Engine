// 讀 fuzz_burg.py 的結果，用網頁那一份再算一次：地塊的形狀、房子的位置、城牆都要相同。
const { T } = require('./tile_node.js'), G = require('../page/burg_core.js'), crypto = require('crypto'), runs = JSON.parse(require('fs').readFileSync(0));
const sort = v => Array.isArray(v) ? v.map(sort) : v && typeof v === 'object' ? Object.fromEntries(Object.keys(v).sort().map(k => [k, sort(v[k])])) : v, dig = v => crypto.createHash('sha256').update(JSON.stringify(sort(v))).digest('hex').slice(0, 20); let bad = 0, n = 0, h = 0;
for (const z of runs) {
  let L, M; try { L = T.land(z.o.seed, z.o.side, z.o.geo, z.o.vl || 0, z.o.rw || 0); M = T.lots(L); } catch (e) { if (!e.code) throw e; if (!z.bad) { bad++; console.log('BAD', z.o.seed); } continue; }
  if (z.bad) { bad++; console.log('BAD2', z.o.seed); continue; } n++; const m = dig(M.plots.map(q => [q.p, q.c, q.h, q.a, q.nb, q.ax, q.t, q.fr, q.w || 0, q.g || 0])); if (m !== z.m || M.plots.length !== z.n) { if (bad++ < 5) console.log('MESH', z.o.seed, z.o.side, M.plots.length, z.n); continue; }
  if (dig([M.roads, M.lanes, M.trk, L.road.map(w => w.p)]) !== z.rl && bad++ < 5) console.log('ROAD', z.o.seed, z.o.side);
  for (const [t, d, w, yd, bg, gd, hd, a9, sz] of z.rows) { if (JSON.stringify(sort(G.size(...a9))) !== JSON.stringify(sort(sz)) && bad++ < 5) console.log('SIZE', a9, sz, G.size(...a9)); const p = G.plan(M, T.spec(t)); if (dig(G.tombs(M, T.spec(t), p, yd, bg)) !== gd && bad++ < 5) console.log('TOMB', z.o.seed, t, yd, bg); h += p.hs.length; { const b = p.bk, hh = b.length ? [...new Set([0, b.length >> 1, b.length - 1])].sort((a, c) => a - c).map(z => G.houses(M, p, b[z])) : []; if (dig(hh) !== hd && bad++ < 5) console.log('BLOCK', z.o.seed, t); } if (dig(p) !== d || G.words(p) !== w) { if (bad++ < 5) console.log('PLAN', z.o.seed, t, w, G.words(p)); } }
}
console.log(JSON.stringify({ 縣: n, 房子: h, bad, 各塊數: runs.filter(z => z.n).map(z => z.n).join(' ') })); process.exit(bad ? 1 : 0);
