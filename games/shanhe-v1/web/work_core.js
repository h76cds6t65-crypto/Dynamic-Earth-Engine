/* 職業：用目標來分。逐函式對應 src/work_candidate.py，兩邊狀態雜湊必須相同。說明寫在 Python 那一份。 */
(function (root) {
'use strict';
const V = root.Valley || require('./core.js'), H = root.Hand || require('./hand_core.js'); let K = null, J = null, WAY = null, ERAS = [], T = null;
const D = (a, b) => Math.floor(a / b), clamp = (x, a, b) => Math.max(a, Math.min(b, x)), int = x => typeof x === 'number' && Number.isInteger(x), need = (ok, c) => { if (!ok) throw new V.Rejected(c); }, has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
const roll = (s, m, ...p) => V.u32(V.shaRaw([s.seed, ...p].join('|'))) % m, PLACES = ['port', 'farm1', 'farm2', 'tribe', 'herd', 'camp'], sum = l => l.reduce((a, b) => a + b, 0);
const low = (l, f) => { let b = null, v = null; for (const q of l) { const k = f(q); if (v === null || k[0] < v[0] || k[0] === v[0] && k[1] < v[1]) { v = k; b = q; } } return b; };

// ---------- 查 ----------
const era = s => s.era || 'song', so = p => T.B.place[p].so;
const title = (s, k, p, e) => { e = e || era(s); const q = J[k], a = p && q.alt[so(p)]; return (a || ERAS.map(z => q.n[z]))[ERAS.indexOf(e)]; }, job = (s, i) => ((s.w || {}).js || []).find(j => j.i === i) || null;
function shore(s, p) {
  const L = T.L(s), q = L.place[p], m = L._sh ||= {}; if (!(p in m)) {
    let b = null; for (let a = 0; a < 24; a++) { const u = H.si(a * 171), v = H.co(a * 171), d0 = D(q.r * 4, 10); for (let d = d0; d < d0 + 2600000; d += 6000) { if (b && d >= b[0]) break; const x = q.x + D(u * d, 10000), y = q.y + D(v * d, 10000); if (D(y, s.side) !== q.k[0] || D(x, s.side) !== q.k[1] || x < 0 || y < 0) break; if (L.depth(x, y) > 900) { if (b === null || d < b[0]) { let e = d; while (e > 0 && L.depth(q.x + D(u * e, 10000), q.y + D(v * e, 10000)) > 500) e -= 700; b = [d, [q.x + D(u * e, 10000), q.y + D(v * e, 10000)], [q.x + D(u * (d + 6000), 10000), q.y + D(v * (d + 6000), 10000)]]; } break; } } }
    m[p] = b ? b.slice(1) : 0;
  } return m[p];
}
function can(s, k, p) { if (!title(s, k, p)) return 'NOT_YET'; if (!J[k].so.includes(so(p))) return 'NOT_HERE'; if (era(s) === 'stone' && ['town', 'herd'].includes(so(p))) return 'NOT_YET'; if (k === 'fish' && !shore(s, p)) return 'NO_SEA'; if (s.me.y < 14) return 'YOUNG'; if (k === 'fight' && s.me.y < 18) return 'ADULT'; return ''; }
const skill = (w, k) => Math.max(w.sk[k] || 0, 0, ...Object.entries(w.sk).filter(([q]) => J[q].fam === J[k].fam && q !== k).map(([, v]) => D(v * 4, 10))), rank = (w, k) => { const v = skill(w, k); return v < 200 ? 0 : v < 650 ? 1 : 2; };
const auto = (s, j) => clamp(38 + D(skill(s.w, j.k), 22) - D(s.w.tired, 5) + { care: 8, norm: 0, push: -12 }[j.way], 8, 92);
const far = (s, a, b) => { const L = T.L(s), A = L.place[a], Z = L.place[b], v = { stone: 4, iron: 4, song: 5, clean: 16, now: 30 }[era(s)]; return D(T.hyp(A.x - Z.x, A.y - Z.y) * 2, v * 100000); };
function plan(s, js) {
  js = js || s.w.js; const n = js.length, trip = {}, home = n ? js[0].p : ''; for (const j of js) if (j.p !== home && j.k !== 'trade') trip[j.p] = far(s, home, j.p);
  return { h: js.map(j => { const m = js.filter(z => z.p === j.p && z.k !== 'trade').length, t = j.k !== 'trade' ? D(trip[j.p] || 0, Math.max(1, m)) : 0; return D(Math.max(0, j.h * 10 - t) * Math.max(80, 104 - 4 * n), 100); }), walk: sum(Object.values(trip)), all: sum(js.map(j => j.h)) * 10 };
}
const pairs = js => { const k = new Set(js.map(j => j.k)); return K.pair.filter(q => k.has(q[0]) && k.has(q[1]) && (q[2] === 'good' || q[0] !== 'trade' || new Set(js.filter(j => j.k === q[0] || j.k === q[1]).map(j => j.p)).size === 1)); };

// ---------- 接下來、不做了、改時間 ----------
const FRESH = { grow: () => ({ g: 0, m: 50, d: 8, got: 0 }), hunt: () => ({ pop: 8000, a: 0, got: 0 }), herd: (r, z) => ({ n: D(24 * z, 100), f: 60 }), fish: () => ({ pop: 9000, a: 0, got: 0 }), make: () => ({ pr: 0, done: 0, bad: 0 }), heal: r => ({ pt: [[35 + r(40, 'a'), 0], [30 + r(30, 'b'), 0]], ok: 0, dead: 0 }), trade: () => ({ got: 0, coin: 0, fr: '', to: '', go: 0 }), guard: () => ({ th: 0, nab: 0 }), fight: () => ({ dr: 300 }), build: () => ({ r: 62, b: 58, d: 55, fell: 0 }), teach: (r, z) => ({ kid: Array.from({ length: Math.max(2, D(6 * z, 100)) }, (_, i) => 8 + r(26, 'k', i)) }), book: () => ({ er: 20, lag: 0 }), rite: () => ({ a: 0 }) };
const size = (k, h) => k === 'fight' || k === 'rite' ? 100 : clamp(D(h * 100, J[k].hn), 20, 130), boot = s => s.w ||= { js: [], sk: {}, tired: 0, sick: 0, coin: 0, n: 1, log: [], hist: [] };
function check(s, a) {
  const o = a.op, w = s.w || { js: [], n: 1 }; need(['take', 'quit', 'set'].includes(o), 'BAD_ARGS'); const h = a.h, way = a.way === undefined ? 'norm' : a.way, okH = int(h) && h >= 1 && h <= 14, okW = typeof way === 'string' && has(WAY, way); let js;
  if (o === 'take') { const { k, p } = a; need(typeof k === 'string' && has(J, k), 'NO_JOB'); need(PLACES.includes(p), 'BAD_ARGS'); const c = can(s, k, p); need(!c, c || 'NO_JOB'); need(!w.js.some(j => j.k === k), 'HAVE'); need(w.js.length < 6, 'TOO_MANY'); need(okH && okW, 'BAD_ARGS'); js = [...w.js, { k, p, h }]; }
  else { const j = w.js.find(j => j.i === a.i); need(j, 'NO_JOB'); if (o === 'quit') return; need((h === undefined || h === null || okH) && okW, 'BAD_ARGS'); js = w.js.map(z => z === j ? { ...z, h: h || z.h } : z); }
  need(sum(js.map(j => j.h)) <= 16, 'HOURS'); need(js.every(j => j.k === 'trade' || far(s, js[0].p, j.p) <= 60), 'SPLIT');
}
function apply(s, a) {
  const w = boot(s), o = a.op; if (o === 'take') { const i = w.n++, z = size(a.k, a.h); w.js.push({ i, k: a.k, p: a.p, h: a.h, way: a.way || 'norm', d0: s.day, z, tq: -1, sd: -1, hq: 0, c: FRESH[a.k]((m, ...t) => roll(s, m, 'w', i, ...t), z) }); note(s, 'take', i, a.k, a.p); }
  else if (o === 'quit') { const j = job(s, a.i); w.js.splice(w.js.indexOf(j), 1); note(s, 'quit', j.i, j.k, j.p); } else { const j = job(s, a.i); if (a.h) j.h = a.h; if (a.way) j.way = a.way; }
}
const note = (s, c, i, k, p, ...a) => { const l = s.w.log; l.push([s.day, c, i, k, p, ...a]); if (l.length > 80) l.shift(); };

// ---------- 一天 ----------
function day(s) {
  const w = s.w; if (!w || !w.js.length) return; const pl = plan(s), tot = pl.all + pl.walk, js = w.js.slice(), good = {}; for (const [a, b, kind, , v] of pairs(js)) if (kind === 'good') { good[a] = (good[a] || 0) + v; good[b] = (good[b] || 0) + v; }
  const rest = w.sick > 0, ps = js.filter(j => j.way === 'push').length; if (rest) { w.sick--; w.tired = Math.max(0, w.tired - 14); } else { w.tired = clamp(tot >= 110 ? w.tired + D(tot - 100, 10) - D(w.tired, 25) + ps * 2 : w.tired - 4 + ps, 0, 100); if (w.tired >= 96) { w.sick = 3; note(s, 'spent', 0, '', ''); } }
  js.forEach((j, n) => {
    const h = pl.h[n], q = j.tq >= 0 ? j.tq : auto(s, j), k = j.k, e = rest ? 0 : D(D(D(D(h * 1000, J[k].hn * j.z) * q, 62) * WAY[j.way][2], 100) * (100 + Math.min(30, good[k] || 0)), 100), r = (m, ...t) => roll(s, m, 'w', j.i, s.day, ...t);
    DAY[k](s, w, j, j.c, e, q, r); const v = w.sk[k] || 0; if (!rest) w.sk[k] = Math.min(1000, v + Math.max(1, D(Math.min(h, 100) * (40 + q) * (1000 - v), j.tq < 0 ? 700000 : 350000))); const u = w.sk[k] || 0; if ((v < 200) !== (u < 200) || (v < 650) !== (u < 650)) note(s, 'bigger', j.i, k, j.p, rank(w, k)); j.tq = -1; if (s.day - j.d0 >= J[k].term) due(s, w, j);
  });
}
function due(s, w, j) {
  const k = j.k, [, a, , ok] = state(s, j), m = s.me; w.hist.push([s.day, j.i, k, j.p, +ok, ...a]); w.hist = w.hist.slice(-60); note(s, ok ? 'won' : 'lost', j.i, k, j.p, ...a); m.name = clamp(m.name + (ok ? 4 : -3), 0, 100); m.st = clamp(m.st + (ok ? -6 : 7), 0, 100); w.coin += D(J[k].term * j.h, ok ? 8 : 20);
  for (const [x, y, kind, , v] of pairs(w.js)) if (kind === 'bad' && k === x && roll(s, 100, 'w', j.i, s.day, 'doubt') < 60) { note(s, 'doubt', j.i, x, j.p, y); if (x === 'heal') m.st = clamp(m.st + v, 0, 100); else m.name = clamp(m.name - v, 0, 100); }
  const z0 = j.z; j.z = size(k, j.h); const c = j.c, f = FRESH[k]((m, ...t) => roll(s, m, 'w', j.i, s.day, ...t), j.z); if (['hunt', 'fish', 'herd', 'fight', 'build', 'book'].includes(k)) for (const z of ['pop', 'n', 'f', 'dr', 'r', 'b', 'd', 'er']) if (z in c) f[z] = k === 'build' ? Math.max(c[z], 20) : z === 'pop' ? Math.max(c[z], 1200) : c[z];
  if (k === 'herd') f.n = Math.max(2, D(c.n * j.z, z0)); if (k === 'heal') f.pt = c.pt; j.c = f; j.d0 = s.day;
}
const wild = (j, c, e, q, k, eat, poach = 0) => { const n = D(e * c.pop * k, 1000000); c.a += n * j.z; c.got += D(c.a, 1000); c.a %= 1000; c.pop = clamp(c.pop - D(n * eat * (q < 72 ? 100 : 74), 1000) - poach + D(c.pop * (12000 - c.pop), 240000), 0, 12000); };
const DAY = {
  grow(s, w, j, c, e, q, r) { if (r(100, 'rain') < 22) c.m += 30 + r(25, 'mm'); c.d = clamp(c.d + 5 - D(e * 6, 100), 0, 90); c.m = clamp(c.m - 6 + (c.m < 45 ? D(e * 9, 100) : 0), 0, 100); c.g += D(clamp(c.m * 2, 25, 100) * (100 - c.d), 100); c.got = D(c.g * j.z, 2000); },
  hunt(s, w, j, c, e, q, r) { const n = ['clean', 'now'].includes(era(s)); wild(j, c, e, q, 50, n ? 4 : 44, n ? Math.max(0, 230 - e * 2) : 0); }, fish(s, w, j, c, e, q) { wild(j, c, e, q, 80, 25); },
  herd(s, w, j, c, e, q, r) { c.f = clamp(c.f + D(e * 6, 100) - 4, 0, 100); if (r(100, 'stray') < 1 + D(7 * (100 - Math.min(100, e)), 100)) c.n = Math.max(0, c.n - 1); if (c.f < 35 && r(100, 'thin') < 9) c.n = Math.max(0, c.n - 1); if (c.f > 58 && r(100, 'calf') < 2 + D(c.n, 8)) c.n++; },
  make(s, w, j, c, e, q, r) { c.pr += D(e * 6 * j.z, 1000); while (c.pr >= 100) { c.pr -= 100; c.done++; s.pool[j.p].goods++; s.made.goods++; if (r(100, 'bad', c.done) > q + 24) c.bad++; } },
  heal(s, w, j, c, e, q, r) {
    if (r(100, 'new') < D(50 * j.z, 100) && c.pt.length < 14) c.pt.push([28 + r(48, 'sev'), 0]); c.pt = c.pt.map((p, i) => [p, i]).sort((a, b) => b[0][0] - a[0][0] || b[0][1] - a[0][1] || a[1] - b[1]).map(q => q[0]); let left = D(e * 27 * j.z, 10000); const keep = [];
    c.pt.forEach((p, i) => { const g = Math.min(10, left); left -= g; p[0] += 1 + r(5, 'up', i) - g - (r(100, 'self', i) < 45 ? 3 : 0); p[1]++; if (p[0] <= 0) { c.ok++; note(s, 'cured', j.i, 'heal', j.p); } else if (p[0] >= 100) { c.dead++; note(s, 'died', j.i, 'heal', j.p); } else keep.push(p); }); c.pt = keep;
  },
  trade(s, w, j, c, e, q, r) {
    const P = s.pool, rate = p => D(P[p].goods * 1000, Math.max(1, P[p].ppl)), E = era(s);
    if (!c.to) { const l = PLACES.filter(p => p !== 'camp' && !(E === 'stone' && ['town', 'herd'].includes(so(p)))); c.fr = P[j.p].goods >= 40 ? j.p : low(l, p => [-rate(p), PLACES.indexOf(p)]); c.to = low(l.filter(p => p !== c.fr), p => [rate(p), PLACES.indexOf(p)]); c.go = 0; }
    c.go += e; const L = T.L(s), h = L.place[j.p], A = L.place[c.fr], Z = L.place[c.to], X = T.hyp(A.x - Z.x, A.y - Z.y) + T.hyp(A.x - h.x, A.y - h.y), n = 60 + D(X, { stone: 250000, iron: 350000, song: 400000, clean: 1500000, now: 3000000 }[E]) * 10; if (c.go < n) return;
    const k = Math.min(Math.max(1, D((E === 'stone' || E === 'iron' ? 8 : E === 'song' ? 10 : 16) * j.z, 100)), Math.max(0, P[c.fr].goods - 12)), a = c.to; c.go = 0; c.to = ''; if (!k) return; P[c.fr].goods -= k;
    if (r(100, 'rob') < 4) { s.gone.goods += k; P[c.fr].lost += k; c.coin -= k * 2; note(s, 'theft', j.i, 'trade', j.p); return; } P[a].goods += k; c.got += k; const g = D(k * clamp(q - 40, -10, 50), 20); c.coin += g; w.coin += g;
  },
  guard(s, w, j, c, e, q, r) { const P = s.pool[j.p]; if (r(100, 'try') < D((16 + D(Math.max(0, 50 - P.mood), 4)) * Math.max(60, j.z), 100)) { if (r(100, 'stop') < 25 + Math.min(70, D(e * 7, 10))) { if (r(2, 'nab')) { c.nab++; note(s, 'nab', j.i, 'guard', j.p); } } else { c.th++; note(s, 'theft', j.i, 'guard', j.p); if (P.goods > 0) { P.goods--; s.gone.goods++; P.lost++; } } } },
  fight(s, w, j, c, e) { c.dr = clamp(c.dr + D(e * 30, 100) - 12, 0, 1000); },
  build(s, w, j, c, e, q, r) { for (const z of 'rbd') c[z] = Math.max(0, c[z] - r(3, z)); if (r(100, 'storm') < 5) { const z = 'rbd'[r(3, 'which')]; c[z] = Math.max(0, c[z] - 16); note(s, 'storm', j.i, 'build', j.p, z); } for (let i = D(e * 45, 1000); i > 0; i--) { const z = worst(c); c[z] = Math.min(100, c[z] + 1); } for (const z of 'rbd') if (c[z] === 0) { c.fell++; c[z] = 20; note(s, 'fell', j.i, 'build', j.p, z); } },
  teach(s, w, j, c, e, q, r) { c.kid.forEach((v, i) => { if (v < 0) return; const ap = 65 + roll(s, 70, 'w', j.i, 'apt', i), g = D(e * 12 * ap, 1000); c.kid[i] = v + D(g, 100) + +(r(100, 'bit', i) < g % 100); if ((e < 24 || j.way === 'push') && r(100, 'bore', i) < 2) c.kid[i] = -1; }); },
  book(s, w, j, c, e, q, r) { c.lag = clamp(c.lag + 10 - D(e * 16, 100), 0, 200); c.er = clamp(c.er + +(c.lag > 15) + r(2, 'er') - (c.lag <= 15 ? D(e * 2, 100) : 0) + (r(100, 'slip') > q + 28 ? 3 : 0), 0, 100); },
  rite(s, w, j, c, e, q, r) { const P = s.pool[j.p]; c.a += D(e * 6, 10); if (P.mood > 45 && !r(5, 'fade')) P.mood--; while (c.a >= 100) { c.a -= 100; P.mood = Math.min(100, P.mood + 1); } }
};
const worst = c => low('rbd', z => [c[z], 'rbd'.indexOf(z)]);
function state(s, j) {
  const k = j.k, c = j.c, t = J[k].term, a = s.day - j.d0, pc = (v, g) => clamp(D(v * 100, Math.max(1, g)), 0, 100);
  if (k === 'grow') { const n = 4 * j.z; return [pc(c.got, n), [c.got, n], c.m < 28 ? 'DRY' : c.d > 38 ? 'WEED' : a > 88 ? 'LATE' : 'OK', c.got >= n]; }
  if (k === 'hunt' || k === 'fish') { const n = D((k === 'hunt' ? 92 : 118) * j.z, 100), p = D(c.pop, 100), lo = k === 'hunt' ? 50 : 45; return [Math.min(pc(c.got, n), pc(p, lo)), [c.got, n, p], p < lo + 8 ? 'FEW' : c.got * t < D(n * a * 9, 10) ? 'SLOW' : 'OK', c.got >= n && p >= lo]; }
  if (k === 'herd') { const n = D(24 * j.z, 100); return [Math.min(pc(c.n, n), pc(c.f, 50)), [c.n, n, c.f], c.f < 50 ? 'THIN' : c.n < n ? 'LOST' : 'OK', c.n >= n && c.f >= 50]; }
  if (k === 'make') { const n = Math.max(2, D(10 * j.z, 100)); return [Math.max(0, pc(c.done, n) - Math.max(0, c.bad - 1) * 20), [c.done, n, c.bad], c.bad > 1 ? 'BAD' : c.done * t < D(n * a * 8, 10) ? 'SLOW' : 'OK', c.done >= n && c.bad <= 1]; }
  if (k === 'heal') return [clamp(100 - Math.max(0, c.dead - 1) * 50 - c.pt.filter(p => p[0] > 70).length * 12, 0, 100), [c.ok, c.dead, c.pt.length], c.pt.length > 6 ? 'MANY' : c.pt.some(p => p[0] > 66) ? 'HARD' : 'OK', c.dead <= 1];
  if (k === 'trade') { const n = D(60 * j.z, 100), v = pc(c.got, n); return [c.coin >= 0 ? v : D(v, 2), [c.got, n, c.coin], c.got * t < D(n * a * 8, 10) ? 'SLOW' : 'OK', c.got >= n && c.coin >= 0]; }
  if (k === 'guard') return [clamp(100 - c.th * 34, 0, 100), [c.th, 2, c.nab], s.pool[j.p].mood < 40 ? 'POOR' : c.th ? 'THIN' : 'OK', c.th <= 2]; if (k === 'fight') return [pc(c.dr, 700), [D(c.dr, 10), 70], c.dr < 700 ? 'RUST' : 'OK', c.dr >= 700];
  if (k === 'build') { const v = Math.min(c.r, c.b, c.d); return [c.fell ? 0 : pc(v, 50), [c.r, c.b, c.d], v >= 50 ? 'OK' : { r: 'ROOF', b: 'BRIDGE', d: 'DIKE' }[worst(c)], v >= 50 && !c.fell]; }
  if (k === 'teach') { const m = c.kid.length, g = D(m * 2 + 2, 3), n = c.kid.filter(v => v >= 70).length; return [Math.min(100, D(sum(c.kid.slice().sort((a, b) => a - b).slice(-g).map(v => clamp(v, 0, 70))) * 100, 70 * g)), [n, g], Math.min(...c.kid) < 0 ? 'BORED' : sum(c.kid) < (15 + a) * m ? 'SLOW' : 'OK', n >= g]; }
  if (k === 'book') return [clamp(100 - Math.max(0, c.er - 10) * 3, 0, 100), [c.er, 10], c.lag > 15 ? 'LAG' : c.er > 10 ? 'OFF' : 'OK', c.er <= 10]; const v = s.pool[j.p].mood; return [pc(v, 60), [v, 60], v < 60 ? 'LOW' : 'OK', v >= 60];
}

// ---------- 親手做一班 ----------
function begin(s, x, i) {
  const j = job(s, i); need(j, 'NO_JOB'); const L = T.L(s), q = L.place[j.p], [r, c] = q.k; need(x.at === T.cid(r, c), 'NO_WORK'); need(j.sd !== s.day, 'LATER'); x.wk = { j: i, k: j.k, st: [], i: 0, sc: 0, mx: 0, bag: [] }; const [st, bag, hr] = shift(s, x, j, q, L); x.wk.st = st; x.wk.bag = bag; x.hour = hr; const m = x.me, z = st[0]; let p = z.p || [z.a || z.b || (z.at || [[m.x, m.y]])[0]]; if (Array.isArray(p[0])) p = p[0];
  const sea = z.v === 'shoot' && !!z.p, f = sea ? z.at[0] : z.v === 'drive' ? z.b : null; if (z.v === 'drive') p = z.at[0]; const a = f ? H.ang(p[0] - f[0], p[1] - f[1]) : H.ang(x.cx - p[0], x.cy - p[1]), d = sea ? 1200 : f ? 9000 : 7000; [m.x, m.y] = stand(s, x, p[0] + D(H.si(a) * d, 10000), p[1] + D(H.co(a) * d, 10000)); m.tx = m.x; m.ty = m.y; m.b = 0;
}
function stand(s, x, px, py, deep = 400) { const L = T.L(s), S = s.side, [r, c] = T.rc(x.at); for (let d = 0; d < 60000; d += 4000) for (let a = 0; a < (d ? 8 : 1); a++) { const u = px + D(H.si(a * 512) * d, 10000), v = py + D(H.co(a * 512) * d, 10000); if (u >= 6000 && u < S - 6000 && v >= 6000 && v < S - 6000 && L.depth(c * S + u, r * S + v) < deep && Math.abs(L.height(c * S + u + 3000, r * S + v) - L.height(c * S + u, r * S + v)) < 2600) return [u, v]; } return [clamp(px, 6000, S - 6001), clamp(py, 6000, S - 6001)]; }
function shift(s, x, j, q, L) {
  const k = j.k, e = era(s), S = s.side, [r0, c0] = q.k, cx = q.x - c0 * S, cy = q.y - r0 * S, R = q.r, P = Math.min(21000, D(R * 29, 100)), si = H.si, co = H.co, rr = (m, ...t) => roll(s, m, 'w', j.i, s.day, 'st', ...t), a0 = rr(4096, 'a'), seq = (n, f) => Array.from({ length: n }, (_, i) => f(i));
  const at = (a, d) => stand(s, x, cx + D(si(a) * d, 10000), cy + D(co(a) * d, 10000)), pt = l => l.map(([u, v]) => [u, v, 0, -1]), ring = (n, d, a = 0) => seq(n, i => at(a0 + a + D(i * 4096, n), d)), old = ['stone', 'iron', 'song'].includes(e), hit = (n, it, ds, l, t, o = {}) => ({ v: 'hit', t, it, ds, n, p: pt(l), ...o }), carry = (what, a, b, n, t) => ({ v: 'carry', t, what, a, b, n, c: 0 }), hand = (it, sq, l, n, t) => ({ v: 'hand', t, it, q: sq, n, p: pt(l) }), ask = (p, l, t) => ({ v: 'ask', t, p, q: l.map(z => [z, K.q[z][1].map(o => o[1])]), c: 0 }), visit = (l, h, t) => ({ v: 'visit', t, p: l.map(([u, v]) => [u, v, 0, 0]), hold: h });
  const grid = (o, nx, ny, g) => { const f = [si(a0), co(a0)], l = []; for (let n = 0; n < ny; n++) for (let i = 0; i < nx; i++) l.push(stand(s, x, o[0] + D(((i * 2 - nx + 1) * f[1] + (n * 2 - ny + 1) * f[0]) * g, 20000), o[1] + D((-(i * 2 - nx + 1) * f[0] + (n * 2 - ny + 1) * f[1]) * g, 20000))); return l; };
  if (k === 'grow') {
    let o = null; for (let i = 0; i < 8 && !o; i++) { const p = at(a0 + i * 512, R + 26000); if (T.hyp(p[0] - cx, p[1] - cy) > R) o = p; } if (!o) o = at(a0, R + 26000); const well = stand(s, x, o[0] + 13000, o[1] + 6000), a = s.day - j.d0;
    if (so(j.p) === 'forage') return [[visit(ring(5, D(R * 13, 10)), 34, 'walk'), carry('sheaf', at(a0, D(R * 12, 10)), [cx, cy], 2, 'sheaf')], [], 8]; if (a >= 88) return [[hit(2, 'sickle', [0, 1], grid(o, 4, 2, 2400), 'reap', { alt: 1 }), carry('sheaf', o, stand(s, x, o[0] - 14000, o[1]), 3, 'sheaf')], ['sickle'], 9];
    if (a < 20) return [[hit(3, 'hoe', [2], grid(o, 3, 2, 2600), 'till'), carry('water', well, o, 2, 'water')], ['hoe'], 7]; return [[hit(2, 'hoe', [0, 1], grid(o, 3, 2, 2600), 'weed'), carry('water', well, o, 3, 'water')], ['hoe'], 7];
  }
  if (k === 'hunt') { if (old) { const g = at(a0, D(R * 16, 10) + 40000); return [[{ v: 'shoot', t: 'bow', it: 'bow', an: 'deer', n: 2, max: 9, c: 0, at: seq(6, i => stand(s, x, g[0] + (i % 3 - 1) * 9000, g[1] + D(i, 3) * 9000 - 4000)) }], ['bow'], 7]; } return [[visit(ring(6, D(R * 15, 10)), 30, 'walk')], [], 7]; }
  if (k === 'herd') { const o = at(a0, D(R * 12, 10) + 14000), b = at(a0 + 300, D(R * 95, 100)); return [[{ v: 'drive', t: 'pen', an: 'sheep', n: 6, c: 0, b, r: 8500, at: seq(8, i => stand(s, x, o[0] + (i % 4 * 2 - 3) * 2200, o[1] + (D(i, 4) * 2 - 1) * 2600)) }, carry('water', stand(s, x, b[0] + 12000, b[1]), b, 2, 'water')], ['crook'], 16]; }
  if (k === 'fish') { let [a, b] = shore(s, j.p); a = stand(s, x, a[0] - c0 * S, a[1] - r0 * S, 700); b = [b[0] - c0 * S, b[1] - r0 * S]; const d = Math.max(1, T.hyp(b[0] - a[0], b[1] - a[1])), u = D((b[0] - a[0]) * 1000, d), v = D((b[1] - a[1]) * 1000, d), w = clamp(d, 9000, 12000); return [[{ v: 'shoot', t: 'net', it: 'net', an: 'fish', n: 4, max: 11, c: 0, p: [a], at: [[0, 0], [2000, 6000], [1000, -6000], [4000, 12000], [3000, -12000], [5000, 2000]].map(([f, g]) => [clamp(a[0] + D(u * (w + f), 1000) - D(v * g, 1000), 1000, S - 1001), clamp(a[1] + D(v * (w + f), 1000) + D(u * g, 1000), 1000, S - 1001)]) }], ['net'], 6]; }
  if (k === 'make') { const a = at(a0, D(P * 6, 10)), f = stand(s, x, a[0] + 11000, a[1] + 3000); if (e === 'stone') return [[carry('stone', f, a, 1, 'haul'), hit(10, 'hammer', [0, 1], [a], 'knap', { alt: 1 })], ['hammer'], 9]; if (old) return [[carry('coal', f, a, 1, 'coal'), hit(12, 'hammer', [2], [a], 'forge', { per: 26, win: 5 })], ['hammer'], 9]; return [[hand('lever', [2, 3, 0, 1], grid(a, 3, 1, 5200), 4, 'gear')], ['lever'], 9]; }
  if (k === 'heal') { const a = at(a0, D(P * 5, 10)); return [[carry('med', stand(s, x, a[0] + 10000, a[1] - 4000), a, 1, 'wash'), hand('', [3, 0, 1, 2], grid(a, 3, 1, 5200), 4, 'cure'), ask(a, ['h1'], 'talk')], [], 10]; }
  if (k === 'trade') { const a = at(a0, P), b = at(a0 + 1700, D(P * 8, 10)); return [[carry('crate', a, b, 4, 'load'), ask(b, ['p1', 'p2', 'p3'], 'deal')], [], 10]; }
  if (k === 'guard') { const g = at(a0 + 900, P + 9000); return [[visit(ring(5, P + 3000, 300), 22, 'round'), { v: 'catch', t: 'thief', an: 'thief', at: [g] }], ['torch'], 22]; } if (k === 'fight') return [[{ v: 'spar', t: 'spar', n: 3, c: 0, p: [at(a0, D(P * 6, 10))] }], ['staff'], 8];
  if (k === 'build') { const a = at(a0, P), b = at(a0 + 900, D(P * 7, 10)); return [[carry(e === 'stone' || e === 'iron' ? 'stone' : 'plank', a, b, 4, 'haul'), hit(2, 'hammer', [2], grid(b, 4, 1, 2400), 'nail')], ['hammer'], 9]; }
  if (k === 'teach') { const a = at(a0, D(P * 6, 10)); return [[ask(a, ['t1', 't2', 't3'], 'ask'), hand('brush', [1, 3, 0, 2, 1, 3], [a], 6, 'write')], ['brush'], 9]; }
  if (k === 'book') { const l = ring(4, D(P * 8, 10)), n = seq(4, i => 20 + rr(40, 'n', i)), w = rr(4, 'w'), o = n.map((v, i) => v + (i === w ? 3 + rr(6, 'off') : 0)), v = visit(l, 24, 'count'); v.num = n; const z = ask([cx, cy], [], 'find'); z.q = [['b1', seq(4, i => i === w ? 100 : 15)]]; z.led = o; z.p = at(a0, D(P, 4)); return [[v, z], [], 14]; }
  const a = at(a0, D(P * 5, 10)); return [[carry('bowl', at(a0 + 1400, P), a, 3, 'offer'), hand('', [2, 3], [a], 6, 'bow2'), ask(a, [rr(2, 'r') ? 'r1' : 'r2'], 'talk')], [], 17];
}
const ended = (s, x) => { const w = x.wk, j = w ? job(s, w.j) : null; return j && w.mx ? [j.i, H.grade(x, auto(s, j))] : null; }, done = (s, a) => { const j = job(s, a[0]); if (j) { j.tq = a[1]; j.sd = s.day; j.hq++; note(s, 'hand', j.i, j.k, j.p, a[1]); } };

// ---------- 給畫面看的 ----------
function view(s) { const w = s.w; if (!w) return { js: [], plan: { h: [], walk: 0, all: 0 }, pair: [] }; return { js: w.js.map(j => { const st = state(s, j); return { i: j.i, k: j.k, p: j.p, n: title(s, j.k, j.p), lv: rank(w, j.k), sk: skill(w, j.k), q: auto(s, j), left: J[j.k].term - (s.day - j.d0), st: [st[0], st[1], st[2], st[3]], hand: +(j.sd === s.day) }; }), plan: plan(s), pair: pairs(w.js) }; }
const api = { init(k) { K = k; J = k.job; WAY = k.way; ERAS = Object.keys(k.era); api.ERAS = ERAS; api.K = K; }, link(t) { T = t; }, ERAS: [], PLACES, era, so, title, job, can, shore, skill, rank, auto, far, plan, pairs, check, apply, day, state, begin, ended, done, view, size };
root.Work = api; if (typeof module !== 'undefined') module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
