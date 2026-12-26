/* 跨地塊的大事：一件事同時占好幾格。逐函式對應 src/span_candidate.py，說明寫在 Python 那一份。 */
(function (root) {
'use strict';
const V = root.Valley || require('./core.js'), HR = 3600; let T = null;
const D = (a, b) => Math.floor(a / b), clamp = (x, a, b) => Math.max(a, Math.min(b, x)), copy = x => JSON.parse(JSON.stringify(x)), int = x => typeof x === 'number' && Number.isInteger(x), sum = l => l.reduce((a, b) => a + b, 0), cmp = (a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1; return 0; };
const need = (ok, c) => { if (!ok) throw new V.Rejected(c); }, roll = (s, m, ...p) => V.u32(V.shaRaw([s.seed, ...p].join('|'))) % m, cid = k => `r${k[0]}c${k[1]}`, K = b => T.B.big[b.k], zeros = () => ({ ppl: 0, food: 0, goods: 0, ship: 0, cargo: 0 }), top = l => l.reduce((a, b) => Math.max(a, b), 0), low0 = l => l.length ? Math.min(...l) : 0, HOST = ['hostA', 'hostB'];

// ---------- 路線 ----------
const nav = (L, k) => { const q = L.kind[cid(k)]; return ['ocean', 'sea'].includes(q.t) && q.hi < -2500; }, soil = (L, k) => ['plain', 'hill', 'coast'].includes(L.kind[cid(k)].t) && L.mid[cid(k)] > 1200;
function chain(L, stops, ok) { const P = [stops[0]]; for (const z of stops.slice(1)) { const nx = L.flow([z], (b, a) => (ok(L, a) && ok(L, b) ? 12 : 90000) + D(Math.abs(L.mid[cid(a)] - L.mid[cid(b)]), 3000)); while (cid(P[P.length - 1]) !== cid(z)) P.push(nx[cid(P[P.length - 1])]); } return P.every(k => ok(L, k)) ? P : null; }
const line = (L, P, tag) => L.bend(P, tag);
function lens(p) { const o = [0]; for (let i = 0; i + 1 < p.length; i++) o.push(o[i] + Math.max(1, T.hyp(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]))); return o; }
function seek(Ds, s) { let a = 0, b = Ds.length; while (a < b) { const m = (a + b) >> 1; if (s < Ds[m]) b = m; else a = m + 1; } return a; }
function at(p, Ds, s, off = 0) { s = clamp(s, 0, Ds[Ds.length - 1]); const i = clamp(seek(Ds, s) - 1, 0, p.length - 2), d = Ds[i + 1] - Ds[i], q = s - Ds[i], dx = p[i + 1][0] - p[i][0], dy = p[i + 1][1] - p[i][1]; return [p[i][0] + D(dx * q, d) - D(dy * off, d), p[i][1] + D(dy * q, d) + D(dx * off, d), D(dx * 1000, d), D(dy * 1000, d)]; }
function cells(L, p) { const o = [], Ds = lens(p), st = Math.max(1, D(L.S, 24)), e = D(Ds[Ds.length - 1], st); for (let i = 0; i <= e; i++) { const [x, y] = at(p, Ds, i * st), k = cid(L.cell(x, y)); if (!o.includes(k)) o.push(k); } return o; }
function sites(L) {
  const o = {}, port = L.place.port.k, W = L.cells.filter(k => nav(L, k)), last = P => P[P.length - 1];
  if (W.length) {
    const near = k => { const a = Math.abs(k[0] - port[0]), b = Math.abs(k[1] - port[1]); return [Math.max(a, b) * 10 + a + b, ...k]; }; let a = W[0]; for (const k of W) if (cmp(near(k), near(a)) < 0) a = k; const nx = L.flow([a], (b, c) => nav(L, b) && nav(L, c) ? 10 : 90000); let best = null;
    for (const k of W) { const P = [k]; while (cid(last(P)) !== cid(a) && nav(L, last(P))) P.push(nx[cid(last(P))]); if (cid(last(P)) === cid(a)) { const v = [P.length * 100 + L.rnd(90, 'far', ...k), ...k]; if (!best || cmp(v, best[0]) > 0) best = [v, P]; } }
    if (best && best[1].length >= 3) o.voyage = best[1].reverse();
  }
  o.pilgrim = [L.place.farm2.k, L.place.farm1.k, port]; const home = new Set([...Object.values(L.place).map(p => cid(p.k)), cid(L.site.altar.k)]), l = [];
  for (const [r, c] of L.cells) { const t = [[r - 1, c], [r, c], [r + 1, c]]; if (wide(L, r, c) && !t.some(k => home.has(cid(k)))) l.push([sum(t.map(k => { const q = L.kind[cid(k)]; return q.hi - q.lo + (L.near[cid(k)] ? 24000 : 0); })) + L.rnd(9000, 'front', r, c), r, c]); }
  if (l.length) o.front = l.sort(cmp).slice(0, 3).map(q => [q[1], q[2]]);
  let fl = []; for (const P of L.course) if (P.length > fl.length || P.length === fl.length && cmp(P.flat(), fl.flat()) > 0) fl = P; fl = fl.filter(k => L.mid[cid(k)] > -400); if (fl.length >= 3) o.flood = fl.slice(-9); return o;
}
const wide = (L, r, c) => [[r - 1, c], [r, c], [r + 1, c]].every(k => { const q = L.kind[cid(k)]; return q && ['plain', 'hill'].includes(q.t) && q.lo > 600; }) && [[r, c - 1], [r, c + 1]].every(k => cid(k) in L.kind && L.mid[cid(k)] > 800);
function road(L, a, b) { for (const w of L.road) { if (w.a === a && w.b === b) return w.p.map(q => [...q]); if (w.b === a && w.a === b) return w.p.map(q => [...q]).reverse(); } }
function route(L, k, via = []) {
  const q = L.span[k]; need(q, 'NOT_SUPPORTED'); const e = q[q.length - 1]; if (k === 'voyage') { const P = via.length ? chain(L, [q[0], ...via, e], nav) : q; need(P, 'NO_WATER'); return line(L, P, 'sea'); }
  if (k === 'pilgrim') { if (!via.length) return [...road(L, 'farm2', 'farm1'), ...road(L, 'farm1', 'port').slice(1)]; const P = chain(L, [q[0], ...via, e], soil); need(P, 'NO_LAND'); const a = L.place.farm2, z = L.place.port, m = line(L, P, 'walk'); return [[a.x, a.y], ...m.slice(5, Math.max(6, m.length - 6)), [z.x, z.y]]; }
}
function plan(s, k, via = []) {
  const L = T.L(s); need(k in L.span, 'NOT_SUPPORTED'); const q = L.span[k]; if (k === 'voyage' || k === 'pilgrim') return cells(L, route(L, k, via));
  if (k === 'front') { const [r, c] = via.length ? via[0] : q[0]; need(wide(L, r, c), 'NO_LAND'); return [[r - 1, c], [r, c], [r + 1, c], [r, c - 1], [r, c + 1]].map(cid); } return q.map(cid);
}

// ---------- 開始 ----------
function begin(s, q, al, via = []) { const k = q.k; flow(s, Math.max((60 - s.sec % 60) % 60, T.B.big[k].hour * HR - s.sec)); const b = { i: q.i, k, id: `b${q.i}`, seed: `${s.seed}|big|${q.i}`, al, d0: s.day, t: 0, c0: s.sec, cells: plan(s, k, via), path: [], gr: [], sec: [], act: {}, ask: '', aw: 0, say: [], out: zeros(), acc: {}, fx: {}, mk: [], win: -1, hot: -1, end: 0, f: {} }; START[k](s, b, via); word(b, 'go'); return b; }
const word = (b, c, ...a) => { if (b.say.length < 90) b.say.push([b.t, c, ...a]); }, opts = (b, k) => K(b).ask[k].opt.filter(o => k !== 'turn' || o[0] !== 'send' || b.f.res[0]), usual = (b, k) => opts(b, k).find(o => o[3] === 'c')[0];
function ask(s, b, k) { if (k in b.act || b.ask) return; b.ask = k; b.aw = b.t + 600; word(b, 'ask', k); if (b.al !== 'lead') choose(s, b, pick(b, k), 0); }
function pick(b, k) { const l = opts(b, k); return roll(b, 100, 'own', k) < 30 ? l[roll(b, l.length, 'mood', k)][0] : usual(b, k); }
function choose(s, b, k, mine) { const a = b.ask; need(a && opts(b, a).some(o => o[0] === k), 'STALE'); need(!mine || b.al === 'lead', 'NO_AUTHORITY'); b.act[a] = k; b.ask = ''; word(b, mine ? 'pick' : 'auto', a, k); DO[b.k](s, b, a, k); }
const hour = b => D(b.c0 + b.t, HR) % 24, night = b => { const h = (b.c0 + b.t) % 86400; return h < 5 * HR + 1800 || h >= 18 * HR + 1800; }, spread = b => { const l = b.gr.filter(g => ['sail', 'walk', 'wait', 'port', 'rest', 'astray'].includes(g.st)).map(g => g.s); return l.length ? Math.max(...l) - Math.min(...l) : 0; };
const fx = (b, p, k, d) => { const q = b.fx[p] ||= {}; q[k] = (q[k] || 0) + d; }, part = (n, k, i) => D(n, k) + +(i < n % k);
const START = {
  voyage(s, b, via) {
    const L = T.L(s), p = s.pool.fleet, n = p.ship; need(n >= 2 && p.ppl >= 30, 'LACK_PEOPLE'); b.path = route(L, 'voyage', via).map(q => [...q]); b.len = lens(b.path).pop(); T.take(s, b, 'fleet', { ppl: p.ppl, ship: n, cargo: p.cargo, food: Math.min(p.food, 2400) }); const a = b.acc.fleet, bt = [0, 0], u = Math.min(45000, D(L.S, 40));
    for (let i = 0; i < n; i++) { const j = bt[0] <= bt[1] ? 0 : 1; bt[j] += (34 + roll(b, 46, 'load', i)) * 60 * (roll(b, 100, 'heavy', i) < 24 ? 2 : 1); const m = part(a.ppl[0], n, i); b.gr.push({ k: 'ship', p: 'fleet', n: m, n0: m, st: 'port', s: (n - 1 - i) * u, v: 0, rd: bt[j] - bt[j] % 60, tr: 94 + roll(b, 14, 'trim', i), hull: 100 - roll(b, 9, 'hull', i), cargo: part(a.cargo[0], n, i), off: (i % 4 * 2 - 3) * Math.min(30000, D(L.S, 40)), tm: 0, ta: 0, lo: 0 }); }
    b.f = { sq: (3 + roll(b, 11, 'squall')) * HR, mode: '', slow: 0, moor: -1 };
  },
  pilgrim(s, b, via) {
    const L = T.L(s); b.path = route(L, 'pilgrim', via).map(q => [...q]); const Ds = lens(b.path); b.len = Ds[Ds.length - 1]; const a = Math.min(D(s.pool.farm2.ppl, 3), 170), c = Math.min(D(s.pool.farm1.ppl, 4), 190); need(a + c >= 60, 'LACK_PEOPLE'); T.take(s, b, 'farm2', { ppl: a, food: a * 3, goods: 8 }); T.take(s, b, 'farm1', { ppl: c, food: c * 3, goods: 12 }); const n = a + c, q = { flag: Math.min(24, D(n, 10)), seat: Math.min(20, D(n, 12)) }; q.old = D(n * 24, 100); q.kid = D(n * 12, 100); q.folk = n - sum(Object.values(q));
    for (const [k, v, w] of [['flag', 1220, 4], ['seat', 1050, 4], ['folk', 1180, 6], ['kid', 1010, 4], ['old', 760, 4]]) b.gr.push({ k, p: 'farm2', n: q[k], n0: q[k], st: 'walk', s: 0, v: 0, bv: v, w, off: 0, tm: 0, ta: 0, hurt: 0 });
    const f1 = L.place.farm1; let st = 0, z = Infinity; b.path.forEach(([x, y], i) => { const d = Math.abs(x - f1.x) + Math.abs(y - f1.y); if (d < z) { z = d; st = i; } }); b.f = { stop: Ds[st], mode: '', slow: 0, moor: -1, hot: 22 + roll(b, 13, 'heat'), camp: 0 };
  },
  front(s, b) {
    const [r, c] = T.rc(b.cells[1]), m = Math.min(...HOST.map(h => Math.min(D(s.pool[h].ppl * 8, 10), 2200))); need(m >= 400, 'LACK_PEOPLE'); for (const h of HOST) T.take(s, b, h, { ppl: m, food: m });
    b.f = { res: [D(m * 18, 100), D(m * 18, 100)], mv: [], bres: 11 + roll(b, 14, 'bres'), n0: [m, m], r, c }; const e = [30, 30, 30]; e[roll(b, 3, 'bmain')] += 10; b.f.bw = e; b.f.aw = [30, 30, 30];
    for (let i = 0; i < 3; i++) b.sec.push({ at: b.cells[i], n: [0, 0], n0: [1, 1], mo: [66 + roll(b, 16, 'mo', 0), 66 + roll(b, 16, 'mo', 1)], st: 'wait', go: 600 + roll(b, 8, 'go', i) * 60, fl: [0, 0], dn: 0, lk: [88 + roll(b, 25, 'luck', i, 0), 88 + roll(b, 25, 'luck', i, 1)] }); split(b);
  },
  flood(s, b) {
    const L = T.L(s), S = L.S, P = b.cells.map(k => T.rc(k)), home = {}; for (const n in L.place) home[cid(L.place[n].k)] = n; let n = 0; for (const p of ['farm1', 'farm2']) { const m = Math.min(120, D(s.pool[p].ppl, 4)); T.take(s, b, p, { ppl: m, food: m * 2 }); n += m; } need(n >= 40, 'LACK_PEOPLE');
    P.forEach((k, i) => { const [x, y] = bank(L, k, L.place[home[cid(k)]]); b.sec.push({ at: cid(k), pl: home[cid(k)] || '', x, y, lv: 0, pk: 250 + roll(b, 150, 'peak') + roll(b, 60, 'pk', i), dk: 285 + roll(b, 90, 'dike', i), ar: 1800 + i * D(S, 2000), st: 'dry', cut: 0, hit: 0 }); });
    for (let i = 0; i < 3; i++) b.gr.push({ k: 'team', p: 'farm1', n: part(n, 3, i), n0: part(n, 3, i), st: 'walk', j: -1, to: -1, tm: 0, s: 0 }); b.f = { warn: 0, mode: '' };
  }
};
function split(b) { const f = b.f; for (const [sd, w] of [[0, f.aw], [1, f.bw]]) { const m = f.n0[sd] - f.res[sd], t = sum(w); b.sec.forEach((q, i) => { q.n[sd] = D(m * w[i], t) + (i === 1 ? m - sum(w.map(z => D(m * z, t))) : 0); q.n0[sd] = Math.max(1, q.n[sd]); }); } }
function bank(L, k, p) { const [r, c] = k, S = L.S, w = p ? 5 : 1, U = p ? p.x : c * S + D(S, 2), W = p ? p.y : r * S + D(S, 2); let best = null; for (let i = 3; i < 22; i++) for (let j = 3; j < 22; j++) { const x = c * S + D(j * S, 24), y = r * S + D(i * S, 24), q = L.river(x, y); if (!q || q[0] < 7000) continue; const v = [Math.abs(q[0] - 27000) + D((Math.abs(x - U) + Math.abs(y - W)) * 24 * 900 * w, S), x - c * S, y - r * S]; if (!best || cmp(v, best) < 0) best = v; } if (!best) return [D(S, 2), D(S, 2)]; const [, X, Y] = best; best = null; for (let i = -10; i < 11; i++) for (let j = -10; j < 11; j++) { const x = X + D(j * S, 240), y = Y + D(i * S, 240), q = L.river(c * S + x, r * S + y); if (!q || q[0] < 20000) continue; const v = [Math.abs(q[0] - 27000) + (Math.abs(i) + Math.abs(j)) * 300, x, y]; if (!best || cmp(v, best) < 0) best = v; } return best ? [best[1], best[2]] : [X, Y]; }

// ---------- 選了什麼 ----------
const DO = {
  voyage(s, b, a, k) { const f = b.f, far = () => top(b.gr.filter(g => g.st === 'sail' || g.st === 'wait').map(g => g.s)); if (a === 'order') f.mode = k; else if (a === 'gap') { if (k === 'slow') f.slow = 1; else if (k === 'moor') f.moor = far(); } else if (a === 'miss') { f.find = k; if (k === 'back') f.slow = 1; else if (k === 'lamp') f.moor = far(); else fx(b, 'fleet', 'mood', -6); } },
  pilgrim(s, b, a, k) { const f = b.f; if (a === 'pace') { f.mode = k; fx(b, 'farm2', 'mood', { own: 0, slow: 3, cart: 1 }[k]); if (k === 'cart') T.take(s, b, 'farm2', { goods: 24 }); } else if (a === 'gap') { if (k === 'moor') f.moor = top(b.gr.filter(g => g.st === 'walk' || g.st === 'wait').map(g => g.s)); else if (k === 'on') fx(b, 'farm1', 'mood', -3); } else if (a === 'dark') { f.dark = k; f.camp = +(k !== 'on'); } },
  front(s, b, a, k) { const f = b.f; if (a === 'main') { f.aw[{ left: 0, mid: 1, right: 2 }[k]] += 12; split(b); } else if (a === 'res') { if (k !== 'keep') send(s, b, 0, needy(b, 0, k === 'push')); } else if (a === 'turn') { if (k === 'back') { b.win = 1; word(b, 'back'); stop(b); } else if (k === 'send') send(s, b, 0, needy(b, 0, false)); } },
  flood(s, b, a, k) {
    const m = b.sec.length; let home = b.sec.map((q, i) => q.pl ? i : -1).filter(i => i >= 0); if (!home.length) home = [D(m, 2)]; const h = home[home.length - 1];
    if (a === 'send') { const w = { up: [0, 0, Math.min(1, m - 1)], town: [h, h, home[0]], even: [0, D(m, 2), m - 1] }[k]; b.gr.forEach((g, i) => order(s, b, g, w[i])); }
    else if (a === 'cut') { b.f.mode = k; if (k === 'cut') { const j = Math.max(0, home[0] - 1); b.sec[j].cut = 1; b.sec[j].pk += 60; word(b, 'cut', j); for (const q of b.sec.slice(j + 1)) q.pk -= 90; } else if (k === 'leave') { b.f.warn = 1; fx(b, 'farm1', 'mood', -2); } }
    else if (a === 'after') { for (const p of ['farm1', 'farm2']) fx(b, p, 'mood', { food: 6, dike: 2, own: -4 }[k]); if (k === 'food') T.spend(b, 'farm1', 'food', b.acc.farm1.food[0]); }
  }
};
function needy(b, sd, best) { const l = b.sec.map((q, i) => [q.mo[sd] - q.mo[1 - sd], i]).filter(([, i]) => ['fight', 'wait'].includes(b.sec[i].st)).sort(cmp); return l.length ? (best ? l[l.length - 1] : l[0])[1] : 1; }
const hike = s => Math.min(D(s.side, 1250), 1500);
function send(s, b, sd, i) { const f = b.f, n = f.res[sd]; if (n) { f.res[sd] = 0; f.mv.push([sd, n, i, b.t + hike(s), 0]); word(b, 'res', sd, i); } }
function order(s, b, g, i) { g.to = i; g.st = 'walk'; g.tm = b.t + (g.j >= 0 ? D(Math.abs(i - g.j) * s.side, 1300) : 1200); if (g.j < 0) g.j = i; }

// ---------- 時間 ----------
const move = (b, d) => { for (const g of b.gr) if (g.v) g.s = Math.min(b.len, g.s + g.v * d); }, minute = (s, b) => { if (b.ask && b.t >= b.aw) choose(s, b, usual(b, b.ask), 0); STEP[b.k](s, b); }, stop = b => { b.end = 1; b.ask = ''; };
function flow(s, d) {
  const n0 = s.en, w = s.big.id ? s.big.say.length : 0;
  while (d > 0) { const b = s.big, on = !!b.id, e = Math.min(d, on ? 60 - s.sec % 60 : 86400 - s.sec); s.sec += e; d -= e; if (on) { b.t += e; move(b, e); if (s.sec % 60 === 0) { minute(s, b); if (b.end) T.settle(s, close(s, b), 1); } } if (s.sec >= 86400) { s.sec -= 86400; T.dawn(s); } }
  return s.en !== n0 || !!s.big.id && s.big.say.length !== w;
}
function sink(b, i, g, pal) { const a = b.acc.fleet, m = D(g.n * (pal ? 72 : 14), 100); g.st = 'sunk'; g.v = 0; a.ship[2] += 1; a.cargo[2] += g.cargo; a.ppl[3] += g.n - m; a.ppl[4] += D(m, 4); g.n = 0; g.cargo = 0; b.f.sv = (b.f.sv || 0) + m; word(b, 'sink', i, m); }
const hurt = (b, sd, n) => { const d = D(n * 33, 100), a = b.acc[HOST[sd]].ppl; a[2] += d; a[4] += n - d; };
const STEP = {
  voyage(s, b) {
    const G = b.gr, f = b.f, t = b.t, dark = night(b), is = (g, ...l) => l.includes(g.st), sea = G.filter(g => is(g, 'sail', 'wait')), rd = G.filter(g => g.st === 'port' && t >= g.rd), left = G.filter(g => g.st === 'port'); if (rd.length) ask(s, b, 'order');
    if (f.mode && rd.length) { const h = D(G.length + 1, 2), all = rd.length === left.length, out = f.mode === 'go' ? rd : f.mode === 'all' ? (all ? rd : []) : left.length === G.length && rd.length >= h ? rd.slice(0, h) : left.length < G.length && all ? rd : []; for (const g of out) { g.st = 'sail'; g.td = t; word(b, 'off', G.indexOf(g)); } }
    if (t % 1800 === 0) f.w = 86 + roll(b, 30, 'wind', D(t, 1800)); const sq = f.sq <= t && t < f.sq + 5400, far = top(sea.map(g => g.s)), low = low0(G.filter(g => is(g, 'port', 'sail', 'wait')).map(g => g.s)); if (t === f.sq && sea.length) word(b, 'squall');
    G.forEach((g, i) => {
      if (g.st === 'astray') { g.v = 0; if (t >= g.tm) { if (roll(b, 100, 'gone', i) < { back: 8, lamp: 16, leave: 42 }[f.find || 'leave']) { const a = b.acc.fleet; g.st = 'lost'; a.ship[2] += 1; a.cargo[2] += g.cargo; a.ppl[3] += g.n; g.n = 0; g.cargo = 0; word(b, 'lost', i); } else { g.st = 'sail'; word(b, 'found', i); } } return; }
      if (!is(g, 'sail', 'wait')) { g.v = 0; return; } const pal = G.some(q => q !== g && is(q, 'sail', 'wait') && Math.abs(q.s - g.s) < 3000000); g.lo = pal ? 0 : g.lo + 1; let v = D(D(D(3100 * g.tr, 100) * (f.w === undefined ? 100 : f.w), 100) * (sq ? 72 : 100), 100);
      if (f.slow && g.s - low > 2000000) v = D(v * 55, 100); if (f.moor >= 0 && g.s >= f.moor && g.s - low > 2500000 && b.len - g.s > 0) { v = 0; g.st = 'wait'; } else if (g.st === 'wait') g.st = 'sail'; g.v = v;
      if (sq && t % 600 === 0) { g.hull -= roll(b, 12, 'sq', i, t) + (g.lo ? roll(b, 9, 'sq2', i, t) : 0); if (g.hull <= 0) { sink(b, i, g, pal); return; } }
      if (g.lo >= 60 && t % 1800 === 0) { const z = roll(b, 1000, 'lone', i, t); if (dark && z < 60) { g.st = 'astray'; g.v = 0; g.tm = t + (2 + roll(b, 6, 'ast', i)) * HR; word(b, 'astray', i); } else if (z >= 965 && g.cargo) { const d = D(g.cargo, 3), h = Math.min(g.n, 2 + roll(b, 5, 'rob', i)); g.cargo -= d; b.acc.fleet.cargo[2] += d; b.acc.fleet.ppl[4] += h; word(b, 'rob', i); } }
      if (g.s >= b.len) { g.st = 'in'; g.v = 0; g.ta = t; word(b, 'in', i); }
    });
    if (sea.length && low + Math.max(3000000, D(b.len, 5)) < far && far * 10 > b.len * 2) ask(s, b, 'gap'); if (G.some(g => g.st === 'astray')) ask(s, b, 'miss'); if (G.every(g => is(g, 'in', 'lost', 'sunk')) || t >= 72 * HR) stop(b);
  },
  pilgrim(s, b) {
    const G = b.gr, f = b.f, t = b.t, dark = night(b), l = G.filter(g => ['walk', 'wait', 'rest', 'sleep'].includes(g.st)).map(g => g.s), far = top(l), low = low0(l); if (t === 60) ask(s, b, 'pace'); if (dark && G.some(g => g.st === 'walk' || g.st === 'wait')) ask(s, b, 'dark');
    G.forEach((g, i) => {
      if (g.st === 'in') return; if (f.camp && dark) { if (g.st !== 'sleep') { g.st = 'sleep'; g.v = 0; g.ss = g.s; } return; } if (g.st === 'sleep') g.st = 'walk'; if (g.st === 'rest') { if (t < g.tm) { g.v = 0; return; } g.st = 'walk'; }
      let v = g.bv; if (f.mode === 'slow') v = Math.min(v, 800); if (f.mode === 'cart' && (g.k === 'old' || g.k === 'kid')) v = 1060; if (dark) v = D(v * 70, 100); if (f.moor >= 0 && g.s >= f.moor && g.s - low > 600000) { g.st = 'wait'; v = 0; } else if (g.st === 'wait') g.st = 'walk'; g.v = v;
      if (!g.rs && g.s >= f.stop) { g.rs = 1; g.st = 'rest'; g.tm = t + 2700; g.v = 0; word(b, 'rest', i); }
      if (v && t % HR === 0) { const z = roll(b, 1000, 'tire', i, t), c = (f.hot - 18) * (g.k === 'old' && f.mode !== 'cart' ? 3 : 1) + (dark ? 30 : 0); if (z < c * (f.mode === 'slow' ? 4 : 6)) { const h = 1 + roll(b, 3, 'tn', i, t); g.hurt += h; b.acc[g.p].ppl[4] += h; word(b, 'tire', i, h); } }
      if (g.s >= b.len) { g.st = 'in'; g.v = 0; g.ta = t; word(b, 'in', i); }
    });
    if (far - low > Math.max(1500000, D(b.len, 7)) && far < b.len) ask(s, b, 'gap'); if (G.every(g => g.st === 'in') || t >= 60 * HR) stop(b);
  },
  front(s, b) {
    const f = b.f, t = b.t, Q = b.sec, busy = () => Q.some(q => q.st === 'fight'); if (t === 60) ask(s, b, 'main');
    for (const m of f.mv) { if (m[4] || t < m[3] || b.hot === m[2]) continue; m[4] = 1; const q = Q[m[2]], a = m[0]; q.n[a] += m[1]; q.n0[a] += m[1]; q.mo[a] = Math.min(95, q.mo[a] + 10); word(b, 'join', a, m[2], m[1]); if ((q.st === 'a' || q.st === 'b') && q.st !== 'ab'[a]) { q.st = 'fight'; q.mo = q.mo.map(z => Math.max(40, z)); } }
    Q.forEach((q, i) => {
      if (q.st === 'wait' && t >= q.go && 'main' in b.act) { q.st = 'fight'; word(b, 'clash', i); } if (q.st !== 'fight' || b.hot === i) return; const M = D(t, 60), L = [0, 0];
      for (const sd of [0, 1]) L[1 - sd] = Math.min(q.n[1 - sd], D(D(D(Math.min(q.n[sd], D(q.n[1 - sd] * 14, 10)) * (q.mo[sd] + 45) * (11 + roll(b, 9, 'k', i, sd, M)) * (q.fl[sd] ? 125 : 100), 100) * q.lk[sd], 11500) + roll(b, 1000, 'r', i, sd, M), 1000));
      for (const sd of [0, 1]) { hurt(b, sd, L[sd]); q.n[sd] -= L[sd]; q.dn += L[sd]; q.mo[sd] = Math.max(0, q.mo[sd] - D(L[sd] * 165, Math.max(30, q.n0[sd])) + +(t % 180 === 0)); } fall(s, b, i);
    });
    const lost = [0, 1].map(sd => Q.filter(q => q.st === 'ba'[sd]).length); if (f.res[0] && (Q.some(q => q.st === 'fight' && q.mo[0] < 56) || t >= 1500)) ask(s, b, 'res'); if (f.res[1] && (Q.some(q => q.st === 'fight' && q.mo[1] < 56) || t >= f.bres * 60 + 900)) send(s, b, 1, needy(b, 1, roll(b, 100, 'push') < 25)); if (lost[0] && busy()) ask(s, b, 'turn'); if (b.end) return;
    const go = f.mv.some(m => !m[4]); if (!Q.some(q => q.st === 'fight' || q.st === 'wait') && !go || Math.max(...lost) >= 2 && !busy()) { b.win = lost[1] > lost[0] ? 0 : lost[0] > lost[1] ? 1 : -1; stop(b); } else if (t >= 9 * HR) { b.win = -1; word(b, 'dusk'); stop(b); }
  },
  flood(s, b) {
    const Q = b.sec, t = b.t; if (t === 60) ask(s, b, 'send');
    b.gr.forEach((g, i) => { if (g.st === 'walk' && g.to >= 0 && t >= g.tm) { g.j = g.to; g.st = 'work'; word(b, 'there', i, g.j); } if (g.st === 'work') { const q = Q[g.j]; if ((q.st === 'dry' || q.st === 'rise') && t % 120 === 0 && q.dk < 420) q.dk += Math.max(1, D(g.n, 30)); } });
    Q.forEach((q, i) => { const u = t - q.ar; q.lv = u <= 0 ? 0 : u < 7200 ? D(q.pk * u, 7200) : u < 14400 ? q.pk : Math.max(0, q.pk - D(q.pk * (u - 14400), 21600)); if (q.st === 'dry' && u > 0) { q.st = 'rise'; word(b, 'rise', i); } if (q.st === 'rise' && (q.lv > q.dk || q.cut)) { q.st = 'over'; drown(s, b, i, q); } if ((q.st === 'rise' || q.st === 'over') && u >= 14400 && q.lv < D(q.dk * 6, 10)) { q.st = 'down'; word(b, 'down', i); } });
    if (Q.some(q => q.pl && q.pk > q.dk && t > q.ar - 1200 && (q.st === 'dry' || q.st === 'rise'))) ask(s, b, 'cut'); if (Q.every(q => q.st === 'down')) ask(s, b, 'after'); if ('after' in b.act || t >= 40 * HR) stop(b);
  }
};
function fall(s, b, i) {
  const Q = b.sec, q = Q[i], br = [0, 1].map(sd => q.mo[sd] < 22 || q.n[sd] * 100 < q.n0[sd] * 40), nb = [i - 1, i + 1].filter(j => j >= 0 && j < 3); if (!br[0] && !br[1]) return; const w = br[1] && !br[0] ? 0 : br[0] && !br[1] ? 1 : q.mo[0] >= q.mo[1] ? 0 : 1; q.st = 'ab'[w]; word(b, 'broke', 1 - w, i);
  for (const j of nb) if (Q[j].st === 'fight') Q[j].mo[1 - w] = Math.max(0, Q[j].mo[1 - w] - 8); const j = nb.find(z => Q[z].st === 'fight' || Q[z].st === 'wait'); if (j !== undefined) { const n = D(q.n[w] * 6, 10); q.n[w] -= n; b.f.mv.push([w, n, j, b.t + 480 + hike(s), 0]); Q[j].fl[w] = 1; word(b, 'turn', w, j); }
}
function drown(s, b, i, q) { if (!q.pl) { q.hit = 1; word(b, 'over', i); return; } const p = s.pool[q.pl], w = b.f.warn, f = D(p.food * (w ? 6 : 18), 100), g = D(p.goods * (w ? 5 : 14), 100); T.take(s, b, q.pl, { food: f, goods: g, ppl: Math.min(D(p.ppl, 6), 60) }); const a = b.acc[q.pl], d = w ? 0 : roll(b, 7, 'dead', i), h = 3 + roll(b, 9, 'hu', i); a.food[2] += f; a.goods[2] += g; a.ppl[2] += d; a.ppl[4] += h; q.hit = 2; fx(b, q.pl, 'mood', -8); word(b, 'town', i, d); }

// ---------- 結束 ----------
function mark(s, b, k, x, y, n) { const L = T.L(s), [r, c] = L.cell(x, y); b.mk.push([k, x - c * L.S, y - r * L.S, n, cid([r, c])]); }
const KEEP = ['astray', 'lost', 'found', 'rob', 'sink', 'squall', 'tire', 'broke', 'back', 'dusk', 'over', 'town', 'cut'];
function close(s, b, by) {
  let gain = {}; const L = T.L(s), S = L.S, k = b.k, Ds = b.path.length ? lens(b.path) : null, A = b.acc, gap = l => l.length ? D(Math.max(...l) - Math.min(...l), 60) : 0; by = by || (b.al === 'lead' || b.al === 'see' ? 'me' : 'auto');
  if (k === 'voyage') {
    const a = A.fleet, l = b.gr.filter(g => g.st === 'in'); a.food[2] = D(a.food[0] * 7, 10); a.ppl[4] = Math.min(a.ppl[4], a.ppl[0] - a.ppl[3]); const late = b.f.late = gap(l.map(g => g.ta)); fx(b, 'fleet', 'mood', 4 - Math.min(12, D(late, 60)) - 5 * a.ship[2]); gain = { port: { goods: D(sum(l.map(g => g.cargo * Math.max(30, 118 - 6 * D(g.ta, HR)))), 4000) } };
    for (const g of b.gr) if (g.st === 'sunk') { const [x, y] = at(b.path, Ds, g.s, g.off); mark(s, b, 'wreck', x, y, 1); } if (l.length < b.gr.length && b.t >= 72 * HR) for (const g of b.gr) if (['port', 'sail', 'wait', 'astray'].includes(g.st)) { g.st = 'in'; g.ta = b.t; }
  } else if (k === 'pilgrim') {
    for (const p of ['farm1', 'farm2']) { const a = A[p]; a.food[2] = D(a.food[0] * 8, 10); a.goods[2] = a.goods[0]; a.ppl[4] = Math.min(a.ppl[4], a.ppl[0]); fx(b, p, 'mood', 7 - Math.min(6, D(a.ppl[4], 3))); } b.f.late = gap(b.gr.filter(g => g.st === 'in').map(g => g.ta));
    for (const g of b.gr) if ('ss' in g && (g.k === 'folk' || g.k === 'old')) { const [x, y] = at(b.path, Ds, g.ss); mark(s, b, 'camp', x, y, 1); } const z = b.path[b.path.length - 1]; mark(s, b, 'altar', z[0], z[1], 1);
  } else if (k === 'front') {
    for (const h of HOST) A[h].food[2] = A[h].food[0]; if (b.win >= 0) { const a = A[HOST[1 - b.win]].ppl, c = Math.min(a[0] - a[2] - a[3] - a[4], D(a[0] - a[2], 14)); a[3] += Math.max(0, c); fx(b, HOST[b.win], 'mood', 12); fx(b, HOST[1 - b.win], 'mood', -16); }
    for (const q of b.sec) { const [r, c] = T.rc(q.at), x = c * S + D(S, 2), y = r * S + D(S, 2), d = D(q.dn * 33, 100); if (d) { mark(s, b, 'grave', x - 30000, y + 26000, d); mark(s, b, 'broken', x, y, Math.min(60, d)); } } mark(s, b, 'camp', (b.f.c - 1) * S + D(S, 2), b.f.r * S + D(S, 2), 1);
  } else { for (const q of b.sec) if (q.hit) { const [r, c] = T.rc(q.at); mark(s, b, 'mud', c * S + q.x, r * S + q.y, 1); } for (const p of ['farm1', 'farm2']) if (p in A) A[p].food[2] = Math.max(A[p].food[2], D(A[p].food[0] * 5, 10)); }
  for (const a of Object.values(A)) { a.ppl[1] = a.ppl[0] - a.ppl[2] - a.ppl[3]; a.ppl[4] = Math.min(a.ppl[4], a.ppl[1]); for (const i of ['food', 'goods', 'ship', 'cargo']) a[i][1] = a[i][0] - a[i][2]; }
  return copy({ id: `e${s.en}`, k, at: b.cells[0], cells: b.cells, big: 1, cue: b.i, day: b.d0, hour: D(b.c0, HR), sec: 0, min: D(b.t, 60), by, al: b.al, early: 0, act: b.act, acc: A, fx: b.fx, mk: b.mk.slice(0, 12), got: [], say: b.say.filter(z => KEEP.includes(z[1])).slice(0, 16), win: b.win, late: b.f.late || 0, gain, who: b.path.length ? b.gr.map(g => [g.k, g.st, D(g.ta || 0, 60)]) : b.sec.map(q => [q.at, q.st]) });
}
function alone(s, q) { const t = copy(s); t.big = {}; let b; try { b = begin(t, q, 'auto'); } catch (e) { if (!e.code) throw e; return null; } while (!b.end && b.t < 80 * HR) { b.t += 60; move(b, 60); minute(t, b); } return close(t, b, 'auto'); }

// ---------- 走進大事的某一格 ----------
function inside(s, b, k) { if (!b.path.length) return []; const L = T.L(s), S = L.S, [r, c] = T.rc(k), Ds = lens(b.path), o = []; b.gr.forEach((g, i) => { if (g.k === 'ship' && ['in', 'lost', 'sunk'].includes(g.st) || g.n < 1) return; let [x, y, hx, hy] = at(b.path, Ds, g.s); const q = L.cell(x, y); if (q[0] !== r || q[1] !== c) return; [x, y] = at(b.path, Ds, g.s, g.off); o.push([i, clamp(x - c * S, 0, S - 1), clamp(y - r * S, 0, S - 1), hx, hy]); }); return o; }
function enter(s, a) {
  const b = s.big, k = a.at; need(!!b.id, 'NO_CUE'); need(b.cells.includes(k), 'NOT_THERE'); need(!K(b).adult || s.me.y >= 18, 'UNDERAGE'); const [r, c] = T.rc(k), L = T.L(s), S = s.side, i = b.cells.indexOf(k), h = D(S, 2);
  const x = { id: `v${b.i}`, seed: `${b.seed}|${k}|${b.t}`, k: b.k, at: k, cue: 0, big: b.i, al: b.al, t: 0, ph: 0, pt: 0, day: s.day, hour: hour(b), wind: { f: 4, x: 1, y: 0 }, gr: [], act: {}, say: [], out: zeros(), acc: {}, fx: {}, mk: [], sp: L.spots(r, c), got: [], end: 0, cx: h, cy: h, me: { x: 0, y: 0, tx: 0, ty: 0, run: 0, on: -1, b: 0, st: 'idle' }, seg: [], nx: '' };
  SCENE[b.k](s, b, x, L, r, c, i); const on = a.on === undefined ? -1 : a.on; need(int(on), 'BAD_ARGS'); if (b.path.length && on >= 0 && on < x.gr.length && x.gr[on].st !== 'off') { const g = x.gr[on]; Object.assign(x.me, { on, x: g.x, y: g.y, tx: g.x, ty: g.y }); } else T.landMe(s, x, L, r, c); s.on = x; T.tell(x, 'open'); return { id: x.id };
}
const ROLE = { flag: 'flag', seat: 'bear', folk: 'folk', old: 'elder', kid: 'kid', ship: 'ship' }, LOOK = { port: 'sail', sail: 'sail', wait: 'sail', astray: 'sail', walk: 'walk', rest: 'eat', sleep: 'sit' };
function scenePath(s, b, x, L, r, c) {
  const S = s.side, Ds = lens(b.path), st = Math.max(1, D(S, 40)), e = D(Ds[Ds.length - 1], st), h = D(S, 2); let m = null; for (let j = 0; j <= e; j++) { const [px, py] = at(b.path, Ds, j * st), q = L.cell(px, py); if (q[0] === r && q[1] === c) { const u = px - c * S, v = py - r * S, d = T.hyp(u - h, v - h); if (!m || d < m[0]) m = [d, u, v]; } } if (m) { x.cx = m[1]; x.cy = m[2]; }
  for (const g of b.gr) { const q = T.G(x, ROLE[g.k], g.p, g.n, 0, 0, g.k === 'ship' ? 'deck' : 'march', g.w || 0, 0, 1000, 0); q.v = 0; if (g.k === 'ship') { q.hull = g.hull; q.cargo = g.cargo; } } place(s, b, x);
}
function place(s, b, x) {
  const now = new Map(inside(s, b, x.at).map(q => [q[0], q])); b.gr.forEach((g, i) => {
    const q = x.gr[i], w = now.get(i); q.n = g.n; if (!w) { if (q.st !== 'off' && x.t) T.tell(x, 'gone', i); q.st = 'off'; return; } [, q.x, q.y, q.hx, q.hy] = w; q.tx = q.x + q.hx * 40; q.ty = q.y + q.hy * 40; if (q.st === 'off' && x.t) T.tell(x, 'came', i);
    q.st = g.v || g.st === 'rest' || g.st === 'sleep' || g.k === 'ship' ? LOOK[g.st] || 'idle' : 'look'; if (g.k === 'ship') { q.hull = Math.max(1, g.hull); q.cargo = g.cargo; q.pt = +(g.st === 'port'); }
  });
}
const SCENE = {
  voyage: scenePath, pilgrim: scenePath,
  front(s, b, x, L, r, c, i) {
    const S = s.side, h = D(S, 2); if (i > 2) { const sd = i - 3, n = b.f.res[sd] || 24, p = HOST[sd], o = () => ({ sd, od: 'hold', tg: -1, am: 0 }), dx = sd === 0 ? 1000 : -1000; x.k = 'camp'; for (let j = 0; j < 4; j++) T.G(x, 'foot', p, part(n, 4, j), h - 36000 + (j % 2) * 30000, h + (D(j, 2) * 2 - 1) * 24000, 'block', clamp(D(n, 20), 6, 24), 0, dx, 0, o()); T.G(x, 'lead', p, 13, h + 26000, h, 'block', 5, 0, dx, 0, o()); return; }
    const q = b.sec[i]; x.k = 'battle'; x.sec = i; x.ph = 1; x.act = { array: 'line' }; x.plan = 'line'; HOST.forEach((p, sd) => { x.acc[p] = { ppl: [q.n[sd], 0, 0, 0, 0], food: [0, 0, 0], goods: [0, 0, 0], ship: [0, 0, 0], cargo: [0, 0, 0] }; });
    const on = q.st === 'wait' || q.st === 'fight'; T.array(s, x, HOST.map((p, sd) => [sd, p, sd === 0 ? -1 : 1, on || q.st === 'ab'[sd] ? q.n[sd] : 0, q.mo[sd]]), q.st === 'wait' ? Math.min(170000, D(S, 5)) : Math.min(70000, D(S, 9))); if (on) { b.hot = i; x.seg.push(['hot', i]); } else { x.ph = 2; x.win = 'ab'.indexOf(q.st); }
  },
  flood(s, b, x, L, r, c, i) { const q = b.sec[i]; x.cx = q.x; x.cy = q.y; x.sec = i; x.lv = q.lv; x.dk = q.dk; b.gr.forEach((g, j) => { T.G(x, 'work', g.p, g.n, q.x + (j - 1) * 26000, q.y, 'swarm', 9000, 0).st = team(g, i); }); if (q.pl) { const n = Math.min(140, D(s.pool[q.pl].ppl, 3)), m = D(n * 7, 10); T.G(x, 'folk', q.pl, m, q.x + 30000, q.y + 22000, 'swarm', 16000, 0); T.G(x, 'elder', q.pl, n - m, q.x - 34000, q.y + 26000, 'swarm', 9000, 0); } }
};
const team = (g, i) => g.j === i || g.to === i ? (g.st === 'work' ? 'work' : 'walk') : 'off';
function tick(s, x) {
  const L = T.L(s), S = s.side, [r, c] = T.rc(x.at), m = x.me, seg = x.seg, l = seg[seg.length - 1]; x.t += 1; x.pt += 1; if (l && l[0] === 'sec') l[1] += 1; else seg.push(['sec', 1]); flow(s, 1); const b = s.big, on = !!b.id;
  if (x.k === 'battle' && 'sec' in x) { T.STEP.battle(s, x); const sk = x.skip; delete x.skip; if (sk) { x.ph = 2; x.pt = 0; if (on) cool(s, x); } }
  else if (on) { x.hour = hour(b); if (b.path.length) place(s, b, x); else if (x.k === 'flood') { const q = b.sec[x.sec]; x.lv = q.lv; x.dk = q.dk; b.gr.forEach((g, i) => { x.gr[i].st = team(g, x.sec); }); } if (x.k === 'voyage') x.wind.f = b.f.sq <= b.t && b.t < b.f.sq + 5400 ? 8 : 4; }
  const K9 = root.Hand || require('./hand_core.js'), hd = !!(x.h && x.h.on);
  if (hd && K9.second(s, x)); else if (m.on >= 0) { const g = x.gr[m.on]; if (g.st === 'off' || g.n < 1) { if (hd) K9.off(s, x); x.nx = on && g.n ? where(s, b)[m.on] : ''; m.ride = m.on; m.on = -1; m.b = +!T.dry(L, S, r, c, m.x, m.y); m.tx = m.x; m.ty = m.y; m.st = 'idle'; T.tell(x, 'left', m.ride); } else { m.x = m.tx = g.x; m.y = m.ty = g.y; m.st = 'ride'; } }
  else if (m.x !== m.tx || m.y !== m.ty) T.stroll(s, x, L, r, c); else m.st = 'idle';
  x.sp.forEach(([k, px, py], i) => { if (!x.got.includes(i) && T.hyp(m.x - px, m.y - py) < (x.k === 'voyage' || m.b ? 60000 : 14000)) { x.got.push(i); T.tell(x, 'spot', k); } }); if (!on) x.end = 1;
}
const up = g => g.st !== 'flee' && g.st !== 'gone' && g.n > 0;
function cool(s, x) { const A = x.acc, p = { i: x.sec, n: [], mo: [], dead: HOST.map(h => A[h].ppl[2]), hurt: HOST.map(h => A[h].ppl[4]), win: x.win === undefined ? -2 : x.win }; for (const sd of [0, 1]) { const l = x.gr.filter(g => g.sd === sd && up(g)), n = sum(l.map(g => g.n)); p.n.push(n); p.mo.push(n ? D(sum(l.map(g => g.n * g.mo)), n) : 0); } x.seg.push(['cool', p]); chill(s, p); }
function chill(s, p) { const b = s.big, q = b.sec[p.i]; b.hot = -1; q.st = 'fight'; q.n = [...p.n]; q.mo = [...p.mo]; HOST.forEach((h, sd) => { const a = b.acc[h].ppl; a[2] += p.dead[sd]; a[4] += p.hurt[sd]; q.dn += p.dead[sd] + p.hurt[sd]; }); if (p.win >= 0) { q.mo[1 - p.win] = 0; q.mo[p.win] = Math.max(40, q.mo[p.win]); } fall(s, b, p.i); }
function leave(s, x) { if (s.big.id && s.big.hot >= 0) cool(s, x); const z = { at: x.at, got: [...x.got].sort((a, b) => a - b), k: x.k, t: x.t }; been(s, z); s.on = {}; return z; }
const touch = (s, d) => { const m = s.me; m.st = clamp(m.st + (d.st || 0), 0, 100); m.name = clamp(m.name + (d.name || 0), 0, 100); };
function been(s, z) { const m = s.me; m.went += 1; m.st = clamp(m.st + ({ battle: 6, camp: 1, flood: 3, voyage: 1, pilgrim: -3 }[z.k] || 0), 0, 100); if (z.got.length) s.kn[z.at] = [...new Set([...(s.kn[z.at] || []), ...z.got])].sort((a, b) => a - b); if (z.me) touch(s, z.me); }
function pass(s, m, halt) { let n = 0; while (n < m * 60) { const d = 60 - s.sec % 60, hit = flow(s, d); n += d; if (!s.big.id || halt && hit) break; } return n; }
function where(s, b) { const L = T.L(s); if (!b.path.length) return b.sec.map(q => q.at); const Ds = lens(b.path); return b.gr.map(g => { const [x, y] = at(b.path, Ds, g.s); return cid(L.cell(x, y)); }); }
function options(s) { const b = s.big; return !b.id || !b.ask ? [] : opts(b, b.ask).map(o => ({ k: o[0], t: o[1], w: o[2], ok: +(b.al === 'lead') })); }
function look(s) { const b = s.big; return { i: b.i, k: b.k, t: b.t, hour: hour(b), night: +night(b), ask: b.ask, opt: options(s), cells: b.cells, at: where(s, b), spread: spread(b), len: b.len || 0 }; }
const api = { link(t) { T = t; }, sites, wide, nav, soil, route, plan, lens, at, begin, choose, flow, alone, enter, tick, chill, been, touch, leave, pass, where, inside, options, look, hour, night, spread, hike, cid };
root.Span = api; if (typeof module !== 'undefined') module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
