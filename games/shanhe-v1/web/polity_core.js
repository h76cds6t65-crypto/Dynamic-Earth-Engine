/* 社會結構與政府的規則。逐函式對應 src/polity_candidate.py，兩邊狀態雜湊必須相同。說明寫在 Python 那一份。 */
(function (root) {
'use strict';
const V = root.Valley || require('./core.js'), F9 = root.Fate || require('./fate_core.js'); let B = null;
const D = (a, b) => Math.floor(a / b), clamp = (x, a, b) => Math.max(a, Math.min(b, x)), copy = x => JSON.parse(JSON.stringify(x)), int = x => typeof x === 'number' && Number.isInteger(x), str = x => typeof x === 'string', obj = x => !!x && typeof x === 'object' && !Array.isArray(x), sum = l => l.reduce((a, b) => a + b, 0), has = (o, k) => Object.prototype.hasOwnProperty.call(o, k), len = x => [...x].length, cmp = (a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1; return 0; };
const top = (l, f) => { let b, k; for (const x of l) { const q = f(x); if (b === undefined || cmp(q, k) > 0) { b = x; k = q; } } return b; }, low = (l, f) => { let b, k; for (const x of l) { const q = f(x); if (b === undefined || cmp(q, k) < 0) { b = x; k = q; } } return b; };
const need = (ok, c) => { if (!ok) throw new V.Rejected(c); }, roll = (s, m, ...p) => V.u32(V.shaRaw([s.seed, ...p].join('|'))) % m, isqrt = n => { let r = Math.floor(Math.sqrt(n)); while (r * r > n) r--; while ((r + 1) * (r + 1) <= n) r++; return r; };
const EFF = [100, 62, 46, 38, 32, 28], MIX = [100, 70, 50, 35], BOSS = { talk: 6, council: 16, khan: 24, assembly: 24, lords: 22, edict: 34, bill: 16 };
const NEW = { birth: [32, 45], pick: [45, 32], exam: [58, 30], vote: [46, 36], lot: [36, 32], skill: [60, 28], age: [50, 28], clan: [44, 34], order: [48, 32], term: [58, 28], all: [50, 1] }, LOY = { birth: 50, pick: 72, exam: 58, vote: 46, lot: 54, skill: 52, age: 56, clan: 46, order: 48, term: 52, all: 50 }, AGE = { birth: [18, 28], age: [60, 14], lot: [30, 28], vote: [34, 26], exam: [30, 24], pick: [28, 30], skill: [28, 24], clan: [34, 26], order: [36, 28], term: [44, 16], all: [40, 1] };

// ---------- 查 ----------
const F = s => B.form[s.form], fns = s => [...Object.keys(F(s).fn), ...s.ex], node = (s, i) => s.n.find(n => n.i === i), kids = (s, i) => s.n.filter(n => n.up === i && !n.sh), hold = (s, f) => s.n.filter(n => n.fn.includes(f)), age = (s, p) => D(s.t - p.b, 4), offName = (s, f) => B.off[s.form][f] || B.fn[f][0] + '的人', orphan = s => fns(s).filter(f => !s.n.some(n => n.fn.includes(f)));
const note = (s, code, a = {}) => { s.log.push([s.t, code, a]); if (s.log.length > 400) s.log.shift(); }, bump = (s, k, d, hi = 100) => { s[k] = clamp(s[k] + d, 0, hi); };

// ---------- 人 ----------
function someone(s, how, y, sx) {
  const k = s.np; s.np += 1; const r = (m, ...p) => roll(s, m, 'p', k, ...p), [a, b] = NEW[how], f = s.form, N = B.nm[f]; sx = sx || (r(100, 'sx') < { band: 50, tribe: 40, nomad: 12, city: 0, kingdom: 14, dynasty: 0, nation: 36 }[f] ? 'f' : 'm'); const [u, v] = AGE[how]; y = y || u + r(v, 'y');
  const abl = a + r(b, 'a') - (how === 'exam' ? D(s.bk.school || 0, 10) : 0) - (how === 'exam' || how === 'pick' ? D(s.bk.post || 0, 12) : 0);
  return { k, nm: N.sur[r(N.sur.length, 'n1')] + N[sx][r(N[sx].length, 'n2')], sx, b: s.t - y * 4 - r(4, 'q'), abl: clamp(abl, 15, 95), loy: clamp(LOY[how] + r(17, 'l') - 8, 5, 95), amb: 20 + r(70, 'm'), sus: r(100, 's'), at: s.t };
}
const zero = f => { const o = {}; for (const k in f.fn) o[k] = 0; return o; };
function genesis(o) {
  need(obj(o) && str(o.seed) && len(o.seed) >= 1 && len(o.seed) <= 40 && str(o.form) && has(B.form, o.form) && ['head', 'seat', 'see'].includes(has(o, 'role') ? o.role : 'head'), 'BAD_ARGS'); need(Object.keys(o).every(k => ['seed', 'form', 'role', 'seat', 'name', 'me', 'w', 'ppl', 'hr'].includes(k)) && (!has(o, 'hr') || o.hr === 1), 'BAD_ARGS'); const f = B.form[o.form], nm = has(o, 'name') ? o.name : f.n; need(str(nm) && len(nm) >= 1 && len(nm) <= 8, 'BAD_ARGS');
  const s = { schema: 1, seed: o.seed, name: nm, form: o.form, role: o.role || 'head', me: -1, t: 0, ppl: f.ppl, p0: f.ppl, food: f.food, cash: f.cash, legit: 60, unrest: 14, threat: 38, dam: 66, n: [], np: 0, nn: 0, ar: f.ar || 0, ex: [], bk: zero(f), dem: {}, cap: {}, bud: [0, 0, 0, 0], cr: {}, win: 0, wf: [], cool: 6, last: -9, ft: 0, lob: {}, rf: 0, lt: [], cut: {}, reg: 0, fav: 50, short: 0, bad: 0, stk: -99, whm: 0, tries: 0, log: [], hist: [] };
  if (has(o, 'w')) { const z = F9.begin(o.w); s.w = { c: z.c, y0: z.y0, r: z.r, fed: z.fed, got: '' }; } if (has(o, 'ppl')) { need(int(o.ppl) && o.ppl >= 1 && o.ppl <= 1e10, 'BAD_ARGS'); s.ppl = s.p0 = clamp(o.ppl, Math.max(24, D(f.ppl, 20)), D(f.max * 9, 10)); }
  for (const q of f.o) put(s, q.k, q.nm, q.up, q.fn, q.how, q.st, 100, { kd: q.kd || '', area: q.area || 0, fix: q.fix || 0, temp: q.temp || 0 }); const me = o.me;
  if (s.role === 'seat') { const q = s.n.slice(1).find(n => n.k === o.seat); need(q, 'NO_NODE'); s.me = q.i; q.h = someone(s, q.how); q.h.me = 1; q.h.loy = 70; } else if (s.role === 'head') s.n[0].h.me = 1;
  if (me !== undefined && me !== null && s.role !== 'see') { need(obj(me) && Object.keys(me).sort().join() === 'nm,sx,y' && str(me.nm) && len(me.nm) >= 1 && len(me.nm) <= 12 && ['f', 'm'].includes(me.sx) && int(me.y) && me.y >= 18 && me.y <= 90, 'BAD_ARGS'); const h = (node(s, s.me) || s.n[0]).h; Object.assign(h, { nm: me.nm, sx: me.sx, b: -me.y * 4 }); }
  tot(s); for (const n of s.n) n.pow = aim(s, n); note(s, 'open', { name: nm }); past(s); if (has(o, 'hr')) { s.hr = { l: [], nm: -1, gd: -1, ot: -99, of: -1, kid: {}, x: {} }; family(s); } return s;
}
function put(s, k, nm, up, fn, how, st, real, x = {}) { const n = { i: s.nn, k, nm, up, fn: [...fn], how, st, real, sp: 14, pow: 10, rot: 8, t: s.t, h: someone(s, how), kd: '', area: 0, fix: 0, temp: 0, sh: 0, ...x }; s.nn += 1; s.n.push(n); return n; }

// ---------- 做不做得完 ----------
const growth = s => isqrt(D(s.ppl * 10000, Math.max(1, s.p0)));
function work(s, full) {
  const f = F(s), g = growth(s), H = s.n[0], O = orphan(s), drag = Math.min(25, D(s.bk.edict || 0, 6)), ofn = s.n.filter(n => !n.sh).length, dem = {}; for (const k of fns(s)) dem[k] = g + (k === 'war' ? Math.max(0, s.threat - 38) : k === 'edict' ? 4 * Math.max(0, ofn - f.o.length) : 0); const A = {}, L = {}, own = {};
  for (const n of s.n) {
    const l = n === H ? [...n.fn, ...O] : n.fn; own[n.i] = {}; if (!l.length) continue; let e = D(n.st * (50 + (n.how === 'all' ? 50 : n.h.abl)), 100); e = D(e * (100 - Math.min(60, 8 * Math.max(0, kids(s, n.i).length - f.span))), 100); e = D(e * (100 - D(n.rot * 6, 10)), 100); e = D(e * (full ? 100 : n.real), 100); if (n !== H && !n.fn.includes('edict')) e = D(e * (100 - drag), 100); if (n === H && s.reg) e = D(e * 85, 100);
    for (const k of l) { const c = D(e * EFF[Math.min(l.length, 6) - 1], 100); own[n.i][k] = c; if (n.area && s.ar) A[k] = (A[k] || 0) + c; else (L[k] ||= []).push(c); }
  }
  const cap = {}; for (const k in dem) { const l = [...(L[k] || []), ...(k in A ? [D(A[k], s.ar)] : [])].sort((a, b) => b - a); cap[k] = sum(l.map((c, i) => D(c * MIX[Math.min(i, 3)], 100))); } return [dem, cap, own];
}
function tot(s) { const [a, b, c] = work(s); s.dem = a; s.cap = b; return c; }
const rate = (s, k) => k in s.cap ? Math.min(200, D(s.cap[k] * 100, Math.max(1, s.dem[k]))) : 100;
function aim(s, n, own) { own = own || work(s)[2]; const me = own[n.i], H = s.n[0]; let w = 0; for (const k in me) { const t = sum(s.n.map(m => own[m.i][k] || 0)); w += D(B.fn[k][1] * 2 * me[k], Math.max(1, t)); } if (n === H) w += BOSS[F(s).rule] + D(s.legit, 5) - (s.reg ? 15 : 0); return clamp(w + (n.how === 'birth' && n !== H ? 8 : 0) + (n.fn.includes('war') ? D(Math.max(0, n.st - 100), 10) : 0) + (n.sh ? 6 : 0), 1, 100); }
const pay = s => { const f = F(s); return D(f.pay * sum(s.n.filter(n => !n.sh).map(n => n.st)), sum(f.o.map(q => q.st))); };
function why(s, k) {
  const l = hold(s, k).filter(n => !n.sh), H = s.n[0]; if (!l.length || l.length === 1 && l[0] === H && k in s.cut) return k in s.cut ? ['CUT', { f: k, n: H.nm, y: D(s.cut[k], 4) + 1 }] : ['NO_ONE', { f: k, head: H.nm }]; const n = top(l, q => [q.st, -q.i]), a = { f: k, n: n.nm }, c = kids(s, n.i).length;
  if (s.bud[3] * 100 < s.bud[2] * 75 && F(s).pay) return ['UNPAID', a]; if (c > F(s).span) return ['SPAN', { ...a, c }]; if (n.real < 60) return ['NEW', a]; if (n.rot > 50) return ['ROT', a]; if (l.filter(q => !q.area).length >= 3) return ['MANY', { ...a, c: l.length }]; if (n.how !== 'all' && n.h.abl < 45) return ['WEAK', { ...a, p: n.h.nm }]; if (n.fn.length >= 2) return ['BUSY', { ...a, c: n.fn.length + (n === H ? orphan(s).length : 0) }]; return [(s.bk[k] || 0) > 20 ? 'GROW' : 'OK', a];
}

// ---------- 改制：怎麼改 ----------
const OPS = ['cut', 'add', 'merge', 'give', 'take', 'how', 'under', 'staff', 'seat', 'own', 'form'];
function apply(s, a) {
  const o = a.op; need(OPS.includes(o), 'BAD_OP'); const H = s.n[0], f = F(s), g = (k = 'n') => int(a[k]) ? node(s, a[k]) : undefined;
  if (o === 'cut') { const n = g(); need(n, 'NO_NODE'); need(n !== H, 'HEAD'); need(!n.fix, 'FIXED'); need(!n.sh || s.win || rate(s, 'watch') >= 110 && 'watch' in s.cap, 'SHADOW'); return gone(s, n, node(s, n.up) || H); }
  if (o === 'add') {
    const l = a.fn; need(Array.isArray(l) && l.length >= 1 && l.length <= 4 && l.every(str) && new Set(l).size === l.length, 'BAD_ARGS'); need(l.every(k => fns(s).includes(k) || f.grow.includes(k)), 'NO_FN'); need(s.n.length < 26, 'FULL'); const up = has(a, 'up') ? a.up : 0; need(int(up) && node(s, up) && !node(s, up).sh, 'NO_NODE'); const how = a.how; need(f.hows.includes(how), 'NOT_HERE');
    if (has(a, 'from')) { const src = g('from'); need(src, 'NO_NODE'); need(l.every(k => src.fn.includes(k)), 'NO_FN'); need(src === H || src.fn.length > l.length, 'LAST'); src.fn = src.fn.filter(k => !l.includes(k)); } else H.fn = H.fn.filter(k => !l.includes(k));
    for (const k of l) { if (!fns(s).includes(k)) { s.ex.push(k); s.bk[k] = 0; } delete s.cut[k]; } let nm = a.nm || offName(s, l[0]); need(str(nm) && len(nm) >= 1 && len(nm) <= 8, 'BAD_ARGS'); const have = new Set(s.n.map(n => n.nm)); nm = [nm, ...[...'二三四五'].map(z => [...nm].slice(0, 7).join('') + z)].find(q => !have.has(q)); need(nm, 'FULL');
    put(s, 'x' + l[0], nm, up, l, how, 60 + 20 * l.length, 20); s.cash = Math.max(0, s.cash - (f.pay ? 12 : 6)); return ['add', { n: nm, fs: [...l] }];
  }
  if (o === 'merge') { const n = g('a'), m = g('b'); need(n && m && n !== m, 'NO_NODE'); need(m !== H && !n.sh && !m.sh, 'HEAD'); need(!m.fix && !n.fix, 'FIXED'); need(n.area === m.area, 'AREA'); need(new Set([...n.fn, ...m.fn]).size <= 6, 'FULL'); n.fn.push(...m.fn.filter(k => !n.fn.includes(k))); n.st = Math.min(320, n.st + D(m.st * 6, 10)); n.real = Math.min(n.real, 70); let u = node(s, n.up); while (u && u !== m) u = node(s, u.up); if (u) n.up = m.up; for (const q of s.n) if (q.up === m.i) q.up = n.i; drop(s, m); return ['merge', { n: n.nm, m: m.nm }]; }
  if (o === 'give') { const k = a.f, m = g('a'), n = g('b'); need(m && n && m !== n, 'NO_NODE'); need(m.fn.includes(k) || m === H && orphan(s).includes(k), 'NO_FN'); need(!n.fn.includes(k), 'SAME'); need(m === H || m.fn.length > 1, 'LAST'); need(!m.fix && !n.fix, 'FIXED'); need(n.fn.length < 6, 'FULL'); m.fn = m.fn.filter(q => q !== k); n.fn.push(k); n.real = Math.min(n.real, 75); delete s.cut[k]; return ['give', { f: k, n: n.nm, m: m.nm }]; }
  if (o === 'take') { const k = a.f, n = g('b'), l = s.n.filter(q => q.area && q.fn.includes(k)); need(n && !n.area && !n.sh, 'NO_NODE'); need(l.length, 'NO_FN'); need(l.every(q => q.fn.length > 1), 'LAST'); need(!n.fix, 'FIXED'); need(n.fn.includes(k) || n.fn.length < 6, 'FULL'); for (const q of l) q.fn = q.fn.filter(x => x !== k); if (!n.fn.includes(k)) n.fn.push(k); n.real = Math.min(n.real, 60); delete s.cut[k]; return ['take', { f: k, n: n.nm, c: l.length }]; }
  if (o === 'how') { const n = g(), h = a.how; need(n, 'NO_NODE'); need(f.hows.includes(h) && !n.sh, 'NOT_HERE'); need(h !== n.how, 'SAME'); need(!n.fix, 'FIXED'); need(n !== H || n.kd === 'head', 'HEAD'); if (n.how === 'birth') n.h.loy = Math.max(5, n.h.loy - 30); n.how = h; return ['how', { n: n.nm, h }]; }
  if (o === 'under') { const n = g(), m = g('up'); need(n && m && n !== m, 'NO_NODE'); need(n !== H, 'HEAD'); need(!n.fix && !n.sh && !m.sh, 'FIXED'); need(n.up !== m.i, 'SAME'); let q = m; while (q) { need(q !== n, 'LOOP'); q = node(s, q.up); } n.up = m.i; return ['under', { n: n.nm, m: m.nm }]; }
  if (o === 'staff') { const n = g(), d = a.d; need(n, 'NO_NODE'); need(d === 20 || d === -20, 'BAD_ARGS'); need(!n.sh, 'SHADOW'); need(n !== H || n.kd === 'group' || f.rule === 'bill', 'HEAD'); need(n.st + d >= 20 && n.st + d <= 320, 'LIMIT'); n.st += d; return [d > 0 ? 'staff+' : 'staff-', { n: n.nm }]; }
  if (o === 'seat') { const n = g(); need(n, 'NO_NODE'); need(n !== H, 'HEAD'); need(n.how !== 'birth', 'BORN'); need(['pick', 'exam', 'skill', 'age', 'term'].includes(n.how) && !n.fix && !n.sh, 'NOT_YOURS'); const q = n.h; n.h = someone(s, n.how); n.real = Math.min(n.real, 80); return ['seat', { n: n.nm, q: q.nm, p: n.h.nm }]; }
  if (o === 'own') { const n = g(); need(n && n.sh, 'NO_NODE'); n.sh = 0; if (n.fn[0] === 'edict') n.nm = offName(s, n.fn[0]); n.st += 40; n.h.loy = Math.min(95, n.h.loy + 20); return ['own', { n: n.nm }]; }
  const t = a.to; need(str(t) && has(B.next[s.form] || {}, t), 'BAD_ARGS'); need(ready(s, t).every(q => q[1]), 'NOT_READY'); return turn(s, t);
}
function gone(s, n, m) { const fs = [...n.fn]; for (const k of fs) if (hold(s, k).length === 1) { s.cut[k] = s.t; if (!m.fn.includes(k) && m.fn.length < 6 && !m.fix) m.fn.push(k); } for (const q of s.n) if (q.up === n.i) q.up = m.i; drop(s, n); return ['cut', { n: n.nm, fs, m: m.nm }]; }
function drop(s, n) { s.n.splice(s.n.indexOf(n), 1); if (n.i === s.me) lost(s); }
function lost(s) { s.me = -1; s.role = 'see'; note(s, 'myout'); }
function ready(s, t) {
  const H = s.n[0]; return B.next[s.form][t].map(([c, v, tx]) => {
    let ok; if (['ppl', 'food', 'cash', 'legit'].includes(c)) ok = v >= 0 ? s[c] >= v : s[c] < -v; else if (c === 'has') ok = hold(s, v).some(n => n !== H && !n.sh && n.real >= 80); else if (c === 'own') { const l = hold(s, v).filter(n => !n.sh); ok = l.length === 1 && !l[0].area && l[0] !== H && l[0].real >= 80; } else if (c === 'year') ok = s.t - s.ft >= v * 4; else if (c === 'win') ok = s.win > 0;
    else if (c === 'perm') ok = hold(s, v).some(n => !n.temp && n !== H && (!n.area || s.form === 'nomad')); else if (c === 'over') ok = hold(s, v).some(n => n !== H && n.pow > H.pow); else if (c === 'nobirth') ok = !s.n.some(n => n.how === 'birth' && (!v || n !== H)); else { const l = s.n.filter(n => n !== H).map(n => n.pow).sort((a, b) => b - a); ok = H.pow >= (v ? sum(l.slice(0, 3)) : l.length ? l[0] : 0); } return [tx, +ok];
  });
}
function turn(s, t) {
  const a = F(s).n, f = B.form[t], H = s.n[0]; s.form = t; s.ft = s.t; s.ex = s.ex.filter(k => f.grow.includes(k) && !(k in f.fn)); const now = new Set([...Object.keys(f.fn), ...s.ex]);
  for (const n of s.n) { n.fn = n.fn.filter(k => now.has(k)); if (!f.hows.includes(n.how) && n !== H) n.how = f.hows[0]; }
  for (const n of s.n.slice(1)) if (!n.fn.length || n.sh) { for (const q of s.n) if (q.up === n.i) q.up = 0; drop(s, n); }
  const q = f.o[0], rest = s.n.slice(1), taken = k => rest.some(n => n.fn.includes(k)); Object.assign(H, { nm: q.nm, kd: q.kd, how: q.how, st: Math.max(q.st, 100), real: 80 }); H.fn = H.fn.filter(k => q.fn.includes(k) || !taken(k)); if (!H.fn.length) H.fn = q.fn.filter(k => !taken(k)).slice(0, 2);
  if (t === 'nation') for (const n of rest) if (n.fn.includes('law') || n.fn.includes('judge') && n.fn.length === 1) { n.up = -1; n.fix = 1; } for (const n of rest) if (n.temp && t !== 'tribe') n.temp = 0;
  s.ar = s.n.filter(n => n.area).length; const bk = {}; for (const k of fns(s)) bk[k] = D(s.bk[k] || 0, 2); s.bk = bk; s.p0 = Math.max(1, Math.min(f.ppl, D(s.ppl * 3, 2))); for (const k of Object.keys(s.cut)) if (!(k in bk)) delete s.cut[k]; s.cr = {}; s.cool = 6; bump(s, 'legit', 10); return ['form', { a, b: f.n }];
}

// ---------- 改制：准不准 ----------
function hit(s, a) {
  const o = a.op, d = new Map(), add = (i, v) => d.set(i, (d.get(i) || 0) + v), n = node(s, a.n);
  if (o === 'cut') { add(a.n, -70); for (const q of s.n) if (q.i !== a.n && q.pow < n.pow && !q.sh) add(q.i, 6); } else if (o === 'merge') { add(a.b, -60); add(a.a, 25); } else if (o === 'give') { add(a.a, -34); add(a.b, 22); } else if (o === 'take') { for (const q of s.n) if (q.area && q.fn.includes(a.f)) add(q.i, -44); add(a.b, 22); }
  else if (o === 'how') { add(a.n, n.how === 'birth' ? -70 : -12); if (n.how === 'birth') for (const q of s.n.slice(1)) if (q.how === 'birth' && q.i !== a.n) add(q.i, a.n ? -14 : -40); } else if (o === 'under') add(a.n, -14); else if (o === 'staff') add(a.n, a.d > 0 ? 14 : -26); else if (o === 'seat') add(a.n, -46); else if (o === 'add' && has(a, 'from')) add(a.from, -26); else if (o === 'own') { add(a.n, 40); for (const q of s.n.slice(1)) if (q.i !== a.n) add(q.i, -10); } return d;
}
function plan(s, a) {
  const t = copy(s); t.log = []; const [d0, c0] = work(s, 1), p0 = pay(s), msg = apply(t, a), [d1, c1] = work(t, 1), ch = {}; void d0; for (const k in d1) if (!(k in c0) || Math.abs(c1[k] - c0[k]) > 2) ch[k] = [d1[k], c0[k] || 0, c1[k]]; const l = Object.entries(ch);
  let up = Math.max(0, ...l.filter(([, v]) => v[2] > v[1]).map(([k, v]) => Math.min(24, D(s.bk[k] || 0, 5)) + (v[1] < v[0] && v[0] <= v[2] ? 8 : 0))); const dn = Math.max(0, ...l.filter(([, v]) => v[2] < v[1]).map(([, v]) => Math.min(24, D(Math.max(0, v[0] - v[2]), 4)))); if (a.op === 'form') up += 14;
  const m = l.some(([k]) => s.wf.includes(k)) || (a.op === 'seat' || a.op === 'how') && (node(s, a.n)?.fn || []).some(k => s.wf.includes(k)), base = 38 + D(s.legit, 8) + (s.win && m ? 30 : s.win ? 14 : 0) + up - dn - (p0 < pay(t) ? 6 : 0), H = hit(s, a); return { msg, ch, pay: [p0, pay(t)], vote: ask(s, a, base, H), base };
}
function voters(s, a, H) { const r = F(s).rule, W = B.voter[r]; if (W) return W.map((q, i) => [`v${i}`, q[0], q[1], null]); let l = s.n.slice(1).filter(n => !n.sh && !n.temp); if (r === 'council' || r === 'lords') { const z = l.filter(n => n.area); if (z.length) l = z; } if (r === 'lords' && ![...H.keys()].some(i => node(s, i)?.area) && a.op !== 'form') l = []; return l.map(n => [`n${n.i}`, n.nm, 1, n]); }
function ask(s, a, base, H) {
  const r = F(s).rule, L = [], hv = [...H.values()]; for (const [k, nm, w, n] of voters(s, a, H)) { let v = base + (s.lob[k] || 0) + (roll(s, 25, 'lean', k, D(s.t, 8)) - 12); if (n) v += (H.get(n.i) || 0) + D(n.h.loy - 50, 4); else if (r === 'bill') { const z = [...H].filter(([i]) => node(s, i)?.sh).map(q => q[1]); v += D(z.length ? Math.min(...z) : 0, 3) - (a.op === 'cut' ? 10 : 0); } else if (hv.length) v += D(Math.min(...hv), 6); L.push([k, nm, w, clamp(v, 0, 99)]); }
  const big = a.op === 'form'; if (r === 'assembly' || r === 'bill') { let yes = 0, no = 0; for (const q of L) { const here = D(q[2] * clamp((r === 'bill' ? 62 : 44) + D(Math.abs(q[3] - 50), 2) + D(s.legit, 5), 20, 98), 100); q.push(here); yes += q[3] > 35 && q[3] < 65 ? D(here * q[3], 100) : q[3] >= 65 ? here : 0; no += here; } no -= yes; const ok = yes + no >= 50 && (big ? yes * 3 >= (yes + no) * 2 : yes > no); return { rule: r, l: L, yes, no, out: 100 - yes - no, ok: +ok, why: ok ? '' : yes + no < 50 ? 'NO_QUORUM' : 'NO_VOTE' }; }
  const yes = sum(L.filter(q => q[3] >= 50).map(q => q[2])), n = sum(L.map(q => q[2])), ok = r === 'edict' || !n ? true : r === 'talk' || r === 'council' ? yes * 4 >= n * 3 : yes * 2 > n || r === 'khan' && yes * 2 === n; return { rule: r, l: L, yes, no: n - yes, out: 0, ok: +ok, why: ok ? '' : 'NO_VOTE' };
}
function reform(s, a, who) {
  const p = plan(s, a), v = p.vote, r = v.rule; if ((r === 'assembly' || r === 'bill') && who !== 'whim') { s.tries += 1; const d = roll(s, 13, 'vote', s.t, s.tries) - 6, yes = Math.max(0, v.yes + d), no = Math.max(0, v.no - D(d, 2)), ok = yes + no >= 50 && (a.op === 'form' ? yes * 3 >= (yes + no) * 2 : yes > no); note(s, ok ? 'pass' : 'fail', { a: yes, b: no, c: Math.max(0, 100 - yes - no) }); if (!ok) { bump(s, 'legit', -2); s.last = s.t; return { ok: 0, yes, no }; } } else need(v.ok || who === 'whim', 'NO_VOTE');
  const mad = new Set(v.l.filter(q => q[3] < 50).map(q => q[0])), [c, x] = apply(s, a); note(s, c, x); const w = sum(s.n.filter(n => mad.has('n' + n.i)).map(n => n.pow)); for (const n of s.n) { if (mad.has('n' + n.i)) n.h.loy = Math.max(5, n.h.loy - (r === 'edict' ? 9 : 16)); if (n.t === s.t && n.real <= 20 && !n.sh) n.sp = clamp(18 - D(w, 14) + (s.win ? 6 : 0), 4, 24); }
  if (r === 'edict') bump(s, 'legit', -Math.min(8, D(w, 16))); if (r === 'talk' && mad.size) { const d = D(s.ppl * mad.size * 3, 100); s.ppl -= d; if (d) note(s, 'leave', { c: v.l.filter(q => mad.has(q[0])).map(q => q[1]).join('、'), a: d }); } if (a.op === 'cut') bump(s, 'unrest', 3); s.last = s.t; tot(s); return { ok: 1 };
}
function fix(s, k) {
  const f = F(s), H = s.n[0], l = hold(s, k).filter(n => !n.sh), c = why(s, k)[0], n = top(l.filter(q => !q.area), q => [q.st, -q.i]), hw = ['exam', 'skill', 'pick', 'vote', 'lot', 'clan', 'birth'].find(h => f.hows.includes(h)), o = [], sh = hold(s, k).find(q => q.sh), one = !!n && n !== H && n.fn.length === 1, nw = { op: 'add', fn: [k], up: !n || n === H || kids(s, 0).length < f.span ? 0 : n.up, how: hw };
  if (n && n !== H && n.fn.length > 1 && !n.fix) nw.from = n.i; if (nw.up === -1) nw.up = 0; if (sh) o.push({ op: 'own', n: sh.i }); if (c === 'SPAN' && fns(s).includes('edict') && hold(s, 'edict').every(q => q === H || q.sh || q.area)) o.push({ op: 'add', fn: ['edict'], up: 0, how: f.hows.includes('pick') ? 'pick' : hw }); const old = !!n && s.t - n.h.at >= 8; if (c === 'WEAK' && old) o.push({ op: 'seat', n: n.i });
  if (c === 'ROT' && n) { if (old) o.push({ op: 'seat', n: n.i }); if (hold(s, 'watch').length < 2 && (fns(s).includes('watch') || f.grow.includes('watch'))) o.push({ op: 'add', fn: ['watch'], up: 0, how: hw }); } if (c === 'MANY') { const q = l.filter(z => !z.area && z !== H).sort((a, b) => cmp([-a.st, a.i], [-b.st, b.i])); if (q.length > 1) o.push({ op: 'merge', a: q[0].i, b: q[1].i }); } if (c === 'UNPAID') { const q = top(s.n.slice(1).filter(z => !z.sh && z.st > 60), z => [z.st, -z.i]); if (q) o.push({ op: 'staff', n: q.i, d: -20 }); }
  const poor = f.pay && s.bud[1] - s.bud[2] < 4 && s.cash < 90; if (poor) { const mine = l.map(m => m.i), g = q => Math.min(...q.fn.map(x => rate(s, x))), q = top(s.n.slice(1).filter(z => !z.sh && !mine.includes(z.i) && z.st >= 60 && z.fn.length && g(z) >= 106), z => [g(z), -z.i]); if (q) o.push({ op: 'staff', n: q.i, d: -20 }); } if (poor && (s.bk[k] || 0) < 90) return tidy(s, o);
  if ((one || c === 'GROW' || c === 'NEW') && n && n !== H && n.st < 200) o.push({ op: 'staff', n: n.i, d: 20 }); if (c !== 'NEW' && (!one || n.st >= 200) && (fns(s).includes(k) || f.grow.includes(k))) o.push(nw); if (n && n !== H) { o.push({ op: 'staff', n: n.i, d: 20 }); if (old) o.push({ op: 'seat', n: n.i }); } return tidy(s, o);
}
function tidy(s, o) { const r = [], seen = new Set(); for (const a of o) { const k = V.canon ? V.canon(a) : JSON.stringify(Object.keys(a).sort().map(q => [q, a[q]])); if (seen.has(k)) continue; try { apply(copy(s), a); r.push(a); seen.add(k); } catch (e) { if (!e.code) throw e; } } return r.slice(0, 4); }

// ---------- 一季 ----------
function quarter(s) {
  s.t += 1; lives(s); const own = tot(s); ledger(s); world(s); minds(s, own); shadows(s); s.win = Math.max(0, s.win - 1); s.cool = Math.max(0, s.cool - 1); const lob = {}; for (const k in s.lob) if (s.lob[k] > 6) lob[k] = s.lob[k] - 6; s.lob = lob; s.lt = []; if (!s.win) s.wf = [];
  if (!s.cr.k && !s.cool) strike(s); if (s.cr.k && s.role !== 'head') face(s, choice(s)); if (s.role !== 'head') ruler(s); fall(s); tot(s); if (s.t % 4 === 0) past(s);
}
function past(s) { s.hist.push([s.t, s.n.filter(n => !n.sh).length, sum(s.n.map(n => n.sh)), s.ppl, s.legit, s.unrest, fns(s).length]); if (s.hist.length > 240) s.hist.shift(); }
function lives(s) {
  const H = s.n[0]; if (s.hr) family(s); if (s.reg) { s.reg -= 1; if (!s.reg && s.hr?.kid.nm) { const me = H.h.me; H.h = seated(s, s.hr.kid); if (me) H.h.me = 1; Object.assign(s.hr, { kid: {}, of: H.h.k }); note(s, 'grown'); } else if (!s.reg) { const me = H.h.me; H.h = someone(s, 'birth', 18); if (me) H.h.me = 1; note(s, 'grown'); } }
  for (const n of [...s.n]) {
    const p = n.h, y = age(s, p), how = n.how, mine = p.me; if (how === 'all') continue; if (how === 'lot' && (s.t - p.at) % 4 === 0) { n.h = someone(s, how); if (mine) lost(s); continue; }
    if (how === 'vote' && s.t % (s.form === 'nation' ? 16 : 4) === 0) { if (roll(s, 100, 'el', n.i, s.t) >= 25 + D(s.legit, 2) - D(s.unrest, 3)) { n.h = someone(s, how); if (n === H) { note(s, 'elect', { q: n.h.nm, n: n.nm }); if (mine) n.h.me = 1; } else if (mine) lost(s); } continue; }
    const die = roll(s, 1000, 'die', n.i, s.t) < 2 + D(Math.max(0, y - 38) ** 2, 22), old = ['exam', 'pick', 'term'].includes(how) && y >= 72; if (!die && !old) continue; if (n === H && how === 'birth' && !s.reg) { (s.hr ? heir9 : heir)(s, n, p, mine); continue; }
    if (n === H && die && how === 'vote' && s.hr) { const v = top(s.n.slice(1).filter(q => !q.sh && !q.h.me), q => [q.pow, -q.i]); n.h = v ? v.h : someone(s, how); if (v) v.h = someone(s, v.how); note(s, 'vice', { p: p.nm, q: n.h.nm }); bump(s, 'legit', -3); if (mine) n.h.me = 1; continue; }
    n.h = someone(s, how); n.real = Math.min(n.real, 85); if (n === H || n.pow >= 22) note(s, die ? 'die' : 'retire', { n: n.nm, p: p.nm, q: n.h.nm }); if (mine) { if (n === H) n.h.me = 1; else lost(s); }
  }
}
// ---------- 接班：誰能接、定好沒有、走了以後會不會吵。說明寫在 Python 那一份 ----------
const GIRL = { nomad: 8, kingdom: 36 }, SUP = { son: [18, 24], bro: [24, 28], neph: [8, 18] }, yr9 = (s, c) => D(s.t - c.b, 4), sons = Z => Z.l.filter(c => c.rel === 'son'), eldest = Z => top(sons(Z), q => [-q.b, -q.k]);
const surname = (s, nm) => [...B.nm[s.form].sur].sort((a, b) => [...b].length - [...a].length || (a < b ? -1 : a > b ? 1 : 0)).find(x => x && nm.startsWith(x)) ?? [...nm][0];
function kin9(s, rel, b, sn) { const k = s.np; s.np += 1; const r = (m, ...p) => roll(s, m, 'k9', k, ...p), N = B.nm[s.form], sx = r(100, 'sx') < (GIRL[s.form] || 0) ? 'f' : 'm', [u, v] = SUP[rel]; return { k, nm: sn + N[sx][r(N[sx].length, 'n')], sx, b, abl: 24 + r(62, 'a'), amb: 12 + r(80, 'm'), sup: u + r(v, 's'), rel, aw: 0 }; }
function family(s) {
  const Z = s.hr, H = s.n[0], p = H.h; if (s.reg) { /* 代管的時候不動 */ } else if (H.how !== 'birth') { Object.assign(Z, { l: [], nm: -1, gd: -1, of: p.k }); return; } else if (Z.of !== p.k) {
    Object.assign(Z, { l: [], nm: -1, gd: -1, of: p.k, kid: {} }); const y = age(s, p), sn = surname(s, p.nm), m = 1 + roll(s, 4, 'f9n', p.k); let z = y - 20 - roll(s, 8, 'f9', p.k); for (let i = 0; i < m; i++) { if (z >= 0) Z.l.push(kin9(s, 'son', s.t - z * 4 - i % 4, sn)); z -= 2 + roll(s, 5, 'f9g', p.k, i); }
    if (y < 62 && roll(s, 100, 'f9b', p.k) < 55 && age(s, p) > 28) Z.l.push(kin9(s, 'bro', p.b + 8 + roll(s, 40, 'f9y', p.k), sn));
  }
  if (s.t % 4 !== 1) return;
  for (const c of [...Z.l]) { const y = yr9(s, c); if (roll(s, 1000, 'd9', c.k, s.t) < (y < 3 ? 55 : y < 15 ? 10 : 4 + D(Math.max(0, y - 38) ** 2, 10))) { Z.l.splice(Z.l.indexOf(c), 1); if (Z.nm === c.k || y > 11) note(s, 'dead9', { q: c.nm }); if (Z.nm === c.k) Z.nm = -1; continue; } c.sup = clamp(c.sup + (c.sup < 70 ? Z.nm === c.k ? 3 : c.aw ? -1 : c.amb > 60 && y > 17 ? 1 : 0 : -1), 0, 100); }
  if (!s.reg && age(s, p) < 54 && sons(Z).length < 6 && roll(s, 100, 'b9', p.k, s.t) < 24) { const c = kin9(s, 'son', s.t, surname(s, p.nm)); Z.l.push(c); note(s, 'born9', { q: c.nm }); }
  if (s.role !== 'head' && !s.reg && Z.nm < 0) { const l = sons(Z).filter(c => yr9(s, c) >= 8); if (l.length && roll(s, 100, 'nm9', s.t) < 34) { const by = s.form === 'dynasty' && roll(s, 100, 'by9', s.t) < 40, c = low(l, q => [by ? -q.abl : q.b, q.k]); Z.nm = c.k; note(s, 'name', { q: c.nm }); } }
}
function claim(s, c) { const Z = s.hr, y = yr9(s, c), S = sons(Z), el = S.length ? eldest(Z).k : -1, up = S.some(q => yr9(s, q) >= 18), st = s.form === 'nomad'; return c.sup + D(c.abl, 2) + (Z.nm === c.k ? 52 : 0) + (el === c.k ? 22 : 0) - (y < 14 ? st ? 60 : 22 : y < 18 ? st ? 30 : 9 : 0) - (c.aw ? 15 : 0) + (c.rel === 'bro' && !up ? 10 : 0) - (c.rel === 'neph' ? 8 : 0); }
const line9 = s => [...s.hr.l].sort((a, b) => cmp([-claim(s, a), a.k], [-claim(s, b), b.k]));
function strife(s) { const l = line9(s), b = l.slice(1).find(c => yr9(s, c) >= 16 && c.amb >= 40); if (!b) return [-99, null]; return [30 + D(60 - s.legit, 3) - (s.t - s.hr.ot <= 16 ? 14 : 0) + D(b.amb - 60, 4) - (claim(s, l[0]) - claim(s, b)), b]; }
const seated = (s, c) => ({ k: c.k, nm: c.nm, sx: c.sx, b: Math.min(c.b, s.t - 72), abl: clamp(c.abl, 15, 95), loy: 62, amb: c.amb, sus: roll(s, 100, 'su9', c.k), at: s.t });
function after(s, a, k) { const Z = s.hr, L = Z.l.filter(c => c.k !== a.k && c.rel !== 'neph'), own = []; for (const c of L) c.rel = a.rel === 'son' && c.rel === 'son' ? 'bro' : 'neph'; const y = yr9(s, a), sn = surname(s, a.nm), m = 1 + roll(s, 3, 'f9n', a.k); let z = y - 20 - roll(s, 6, 'f9', a.k); for (let i = 0; i < m; i++) { if (z >= 0) own.push(kin9(s, 'son', s.t - z * 4 - i % 4, sn)); z -= 2 + roll(s, 5, 'f9g', a.k, i); } Object.assign(Z, { l: [...own, ...L], nm: -1, of: k, x: {} }); }
function heir9(s, n, p, mine) {
  const Z = s.hr, l = line9(s); let [d, b] = strife(s); d += roll(s, 25, 'hd', s.t) - 12;
  if (!l.length) { n.h = someone(s, 'birth', 20 + roll(s, 22, 'far', s.t)); n.h.nm = surname(s, p.nm) + [...n.h.nm].slice([...surname(s, n.h.nm)].length).join(''); note(s, 'take2', { p: p.nm, q: n.h.nm }); bump(s, 'legit', -10); Z.of = -1; if (mine) n.h.me = 1; return; }
  const a = l[0], y = yr9(s, a), A = claim(s, a), C = b ? claim(s, b) : 0;
  if (y < 18) { const g = node(s, Z.gd); if (g && g !== n && !g.h.me) { n.h = { ...g.h, at: s.t }; } else n.h = someone(s, 'pick', 0, roll(s, 100, 'reg', s.t) < 55 ? 'f' : 'm'); if (g && g !== n && n.h.k === g.h.k) g.h = someone(s, g.how); s.reg = Math.max(1, 72 - (s.t - a.b)); note(s, 'regent', { p: p.nm, y, q: n.h.nm }); bump(s, 'legit', g ? -2 : -8); after(s, a, n.h.k); Z.kid = a; }
  else { n.h = seated(s, a); after(s, a, a.k); if (!(d > 0)) note(s, 'take', { p: p.nm, q: a.nm }); }
  delete n.h.me; if (mine) n.h.me = 1; Z.gd = -1;
  if (d > 0 && b && Z.l.some(c => c.k === b.k)) { Z.x = { k: b.k, a: A, b: C }; const f = B.cr.heir.fn.find(x => x in s.bk) || fns(s)[0]; s.cr = { k: 'heir', sv: 1 + +(d > 12) + +(d > 26), f, why: ['HEIR', { p: a.nm, q: b.nm, a: A, b: C }], t: s.t, use: 0, n: -1 }; note(s, 'cr', { c: B.cr.heir.n, why: s.cr.why, sv: s.cr.sv }); }
}
function claimx(s, k, v) {
  const Z = s.hr, H = s.n[0], x = Z.x, b = Z.l.find(c => c.k === x.k); Z.x = {}; if (!b) return; const a = Z.kid.nm ? Z.kid : { nm: H.h.nm }, lead = x.a - x.b, W = hold(s, 'war'), mil = D(sum(W.map(q => q.h.loy)), Math.max(1, W.length)); let win;
  if (k === 1) { Object.assign(b, { aw: 1, amb: Math.max(10, b.amb - 18), sup: Math.max(0, b.sup - 12) }); s.cash = Math.max(0, s.cash - 12 * v); bump(s, 'legit', -2); note(s, 'hx1', { q: b.nm }); return; }
  if (k === 2) { win = lead + D(mil - 45, 2) + roll(s, 61, 'hxf', s.t) - 24 > 0; bump(s, 'legit', -4 - 3 * v); bump(s, 'unrest', 4 + 4 * v); s.ppl = Math.max(12, D(s.ppl * (1000 - 2 * v), 1000)); } else { win = lead + roll(s, 31, 'hxm', s.t) - 15 > 0; bump(s, 'legit', win ? 3 : -3); bump(s, 'unrest', 2); }
  if (win) { if (k === 2) Z.l.splice(Z.l.indexOf(b), 1); else Object.assign(b, { amb: Math.max(10, b.amb - 25), sup: Math.max(0, b.sup - 10) }); note(s, k === 2 ? 'hx2' : 'hx4', { p: a.nm, q: b.nm }); return; }
  const me = H.h.me; H.h = seated(s, b); if (me) H.h.me = 1; s.reg = 0; Z.kid = {}; after(s, { ...b, rel: 'bro' }, b.k); note(s, k === 2 ? 'hx3' : 'hx5', { q: b.nm });
}
function crown(s, a) {
  const Z = s.hr, o = a.op, H = s.n[0]; need(H.how === 'birth' && !s.reg, 'NOT_HERE'); need(!s.lt.includes('h' + o), 'ONCE'); const c = int(a.k) ? Z.l.find(q => q.k === a.k) : undefined, p = F(s).pay ? 1 : 0, cost = v => { need(s.cash >= v, 'NO_CASH'); s.cash -= v; };
  if (o === 'name') { need(c, 'NO_KIN'); need(Z.nm !== c.k, 'SAME_HEIR'); const q = Z.l.find(q => q.k === Z.nm); Z.nm = c.k; const el = sons(Z).length ? eldest(Z) : null; if (q) { q.amb = Math.min(100, q.amb + 26); bump(s, 'legit', -7); note(s, 'name2', { p: q.nm, q: c.nm }); } else note(s, 'name', { q: c.nm }); if (el && el !== c) { el.amb = Math.min(100, el.amb + 12); bump(s, 'legit', -2); } }
  else if (o === 'teach') { need(c, 'NO_KIN'); need(yr9(s, c) >= 6, 'TOO_YOUNG9'); cost(4 + 4 * p); c.abl = Math.min(92, c.abl + 4); c.sup = Math.min(90, c.sup + 5); c.aw = 0; note(s, 'teach', { q: c.nm }); }
  else if (o === 'away') { need(c, 'NO_KIN'); need(yr9(s, c) >= 12, 'TOO_YOUNG9'); need(!c.aw, 'SAME'); need(Z.nm !== c.k, 'SAME_HEIR'); cost(5 + 7 * p); Object.assign(c, { aw: 1, sup: Math.max(0, c.sup - 16), amb: Math.min(100, c.amb + 5) }); note(s, 'away', { q: c.nm }); }
  else if (o === 'oath') { need(Z.nm >= 0, 'NO_KIN'); need(s.t - Z.ot > 12, 'ONCE'); cost(6 + 10 * p); Z.ot = s.t; note(s, 'oath'); }
  else if (o === 'guard') { const n = int(a.n) ? node(s, a.n) : null; need(n && n !== H && !n.sh && n.how !== 'all', 'NO_NODE'); need(Z.gd !== n.i, 'SAME'); Z.gd = n.i; note(s, 'guard', { p: n.h.nm }); } else need(0, 'BAD_OP');
  s.lt.push('h' + o); return { ok: 1 };
}
function heir(s, n, p, mine) { const y = clamp(roll(s, 46, 'heir', s.t) - 2, 3, 40); if (y < 18) { n.h = someone(s, 'pick', 0, roll(s, 100, 'reg', s.t) < 55 ? 'f' : 'm'); s.reg = (18 - y) * 4; note(s, 'regent', { p: p.nm, y, q: n.h.nm }); bump(s, 'legit', -6); } else { n.h = someone(s, 'birth', y); if (roll(s, 100, 'two', s.t) < 24) { note(s, 'heir2', { q: n.h.nm }); bump(s, 'legit', -12); bump(s, 'unrest', 12); } else note(s, 'die', { n: n.nm, p: p.nm, q: n.h.nm }); } if (mine) n.h.me = 1; }
const rotten = s => D(sum(s.n.map(n => n.rot)), s.n.length), cut6 = d => d >= 0 ? D(d, 6) : -D(-d, 6), cut4 = d => d >= 0 ? D(d, 4) : -D(-d, 4), unpaid = s => s.bud[2] ? 100 - D(s.bud[3] * 100, s.bud[2]) : 0;
function ledger(s) { const f = F(s), g = growth(s), b = s.bk; let got = D(D(g * Math.min(100, rate(s, 'share')), 100) * (100 - D(rotten(s), 3)), 100) + ('trade' in s.cap ? Math.min(16, D(rate(s, 'trade'), 8)) : 0) - D(b.coin || 0, 12) - D(s.threat > 60 ? s.threat - 60 : 0, 3); got = Math.max(0, f.pay ? got : D(got, 6)); const p = pay(s), out = Math.min(p, s.cash + got); s.cash = clamp(s.cash + got - out - (f.pay ? 0 : D(s.cash, 12)), 0, 400); s.bud = [g, got, p, out]; }
function world(s) {
  const f = F(s), b = s.bk, t = s.t, g = growth(s); for (const k in b) { const d = clamp(D((s.dem[k] - s.cap[k]) * 300, Math.max(1, s.dem[k])), 0, 300) - b[k]; b[k] = clamp(d > 0 ? b[k] + D(d + 4, 5) : b[k] - D(4 - d, 5), 0, 300); }
  let w = roll(s, 61, 'sky', t) - 30; if (roll(s, 100, 'dry', t) < 5) w = -60; const p = 8 + D(w, 2) + ('water' in b ? D(s.dam - 50, 6) : 0) + ('move' in b ? D(Math.min(130, rate(s, 'move')) - 100, 5) : 0) + ('local' in b ? D(Math.min(120, rate(s, 'local')) - 100, 8) : 0) - D(g - 100, 12), hi = 'store' in b ? 120 + 2 * Math.min(120, rate(s, 'store')) : s.form === 'band' ? 100 : 170; let x = s.food + p - D(b.store || 0, 14); s.short = Math.max(0, -x); s.food = clamp(x, 0, hi);
  if ('water' in b) s.dam = clamp(s.dam - 3 + D(Math.min(130, rate(s, 'water')), 25) - (t % 4 === 2 ? roll(s, 7, 'rain', t) : 0), 0, 100); s.threat = clamp('war' in b ? s.threat + roll(s, 15, 'th', t) - 7 + D(42 - s.threat, 10) - D(Math.min(140, rate(s, 'war')) - 100, 20) : s.threat, 0, 100);
  const gr = D(Math.max(-6, (s.food > 25 ? 1 + D(s.legit, 30) : -3) - D(b.health || 0, 40)) * Math.max(0, f.max - s.ppl), f.max); x = s.ppl * Math.abs(gr); let d = D(x, 1000) + +(roll(s, 1000, 'gr', t) < x % 1000); s.ppl = Math.max(12, s.ppl + (gr >= 0 ? d : -d)); if (['band', 'tribe'].includes(s.form) && s.legit >= 55 && s.food >= 40 && roll(s, 100, 'join', t) < 7) { d = D(s.ppl * (6 + roll(s, 10, 'jn', t)), 100); s.ppl += d; note(s, 'join', { a: d }); }
  const load = sum(['judge', 'order', 'labor', 'local', 'share'].map(k => b[k] || 0)), un = unpaid(s), rot = rotten(s); let tg = 66 - D(sum(Object.values(b)), 4 * Object.keys(b).length) - D(rot, 4) + (rate(s, 'rite') >= 100 ? 4 : -6) - (s.food < 20 ? 12 : 0) - D(un, 6); bump(s, 'legit', cut6(tg - s.legit)); tg = 12 + D(load, 7) + D(rot, 4) + (s.food < 15 ? 30 : 0) + D(50 - s.legit, 4); bump(s, 'unrest', cut6(tg - s.unrest)); if (un > 20 && t % 4 === 0) note(s, 'nopay', { a: s.bud[2], b: s.bud[3], c: s.bud[2] - s.bud[3] });
}
function minds(s, own) {
  const H = s.n[0], w = 'watch' in s.cap ? Math.min(140, rate(s, 'watch')) : 60, un = unpaid(s); for (const n of s.n) { n.real = Math.min(100, n.real + n.sp + (s.win ? 6 : 0)); n.pow += cut4(aim(s, n, own) - n.pow); const p = n.h; p.loy = clamp(p.loy + cut6(46 + D(s.legit, 6) + (n.how === 'pick' ? 12 : 0) - D(p.amb, 6) - D(un, 4) - (n.pow > H.pow ? 10 : 0) - p.loy), 0, 100); n.rot = F(s).pay ? clamp(n.rot + +(s.t % 3 === 0) + D(un, 34) + +(s.t - p.at > 32) + D(s.bk.post || 0, 80) - D(w, 60) - +(n.how === 'lot' && s.t % 2 === 1), 0, 95) : Math.max(0, n.rot - 1); }
  if (s.me >= 0) { const n = node(s, s.me), r = n.fn.length ? Math.min(...n.fn.map(k => rate(s, k))) : 100; bump(s, 'fav', (r >= 100 ? 3 : -2) + (H.h.sus < 40 ? 1 : 0)); }
  for (const n of [...s.n]) if (n.temp && s.threat < 34 && s.t - n.t > 3) { if (n.h.amb > 62 && n.pow + 6 >= H.pow) { n.temp = 0; note(s, 'stay', { p: n.h.nm, n: n.nm }); } else { note(s, 'temp0', { n: n.nm }); gone(s, n, H); delete s.cut.war; } }
  if (s.form === 'tribe' && s.threat >= 52 && hold(s, 'war').every(n => n === H)) { H.fn = H.fn.filter(k => k !== 'war'); const n = put(s, 'warlead', '戰時頭領', 0, ['war'], 'skill', 90, 70, { temp: 1 }); note(s, 'temp1', { p: n.h.nm, n: n.nm }); }
}
function shade(s, k) { const q = (B.shadow[s.form] || {})[k]; if (!q || s.n.some(n => n.k === 'sh' + k || n.sh && n.fn.includes(k)) || s.n.length >= 26) return; const n = put(s, 'sh' + k, q[0], -1, [k], k === 'labor' ? 'vote' : 'pick', 70, 60, { sh: 1 }); n.rot = 30; note(s, 'shadow', { n: n.nm, f: k }); }
function shadows(s) { const b = s.bk, H = s.n[0]; if ((b.edict || 0) > 70 && hold(s, 'edict').every(n => n === H)) shade(s, 'edict'); if (s.reg && s.form === 'dynasty' && s.reg % 4 === 1) shade(s, 'post'); if (s.win && s.wf.includes('labor') && (b.labor || 0) > 40) shade(s, 'labor'); if ((b.law || 0) > 60) shade(s, 'law'); if (s.form === 'nation' && s.t > 24 && (b.trade || 0) > 30) shade(s, 'trade'); }

// ---------- 出事 ----------
function risk(s, k) {
  const b = s.bk, H = s.n[0], step = (v, a, c) => 1 + +(v >= a) + +(v >= c), rot = rotten(s); if (k === 'famine') return [s.short ? 100 : 0, step(s.short, 14, 34)]; if (k === 'flood') return [s.t % 4 === 2 && 'water' in b ? 2 + D(Math.max(0, 56 - s.dam) * 3, 2) : 0, step(62 - s.dam, 22, 42)]; if (k === 'revolt') return [Math.max(0, s.unrest - 50) * 2, step(s.unrest, 72, 86)]; if (k === 'split') return [Math.max(0, s.unrest - 26) * 2, step(s.unrest, 60, 80)]; if (k === 'raid') { const r = Math.min(150, rate(s, 'war')); return [Math.max(0, s.threat - 54) * 2, r < 55 ? 3 : r < 85 ? 2 : 1]; }
  if (k === 'feud') return [b.judge >= 55 ? 12 + D(b.judge, 6) : 0, step(b.judge, 110, 190)]; if (k === 'graft') return [Math.max(0, rot - 34) * 2, step(rot, 50, 66)]; if (k === 'coup') { const n = bully(s); return [n && s.legit < 64 ? 9 + Math.max(0, n.pow - H.pow) : 0, 2]; } if (k === 'secede') return [rebel(s) ? 15 : 0, 2]; if (k === 'plague') { const h = b.health || 0; return [1 + D(h, 9), step(h, 60, 140)]; } if (k === 'strike') return [b.labor >= 55 ? 14 + D(b.labor, 8) : 0, step(b.labor, 110, 190)]; if (k === 'run') return [b.coin >= 60 || s.cash === 0 ? 16 + D(b.coin, 8) : 0, step(b.coin, 110, 190)]; const e = b.edict || 0; return [e >= 100 ? 22 : 0, step(e, 160, 230)];
}
const bully = s => { const H = s.n[0]; return top(s.n.slice(1).filter(n => (n.fn.includes('war') || n.fn.includes('order')) && n.pow + 6 >= H.pow && n.h.loy < 42 && n.h.amb > 50 && !n.h.me), n => [n.pow, -n.i]); }, rebel = s => s.ar > 1 ? low(s.n.filter(n => n.area && n.h.loy < 32 && !n.h.me), n => [n.h.loy, n.i]) : undefined;
function strike(s) {
  for (const k of B.cs[s.form]) { const [p, v] = risk(s, k); if (p > 0 && roll(s, 100, 'cr', k, s.t) < p) { const C = B.cr[k], l = C.fn.filter(x => x in s.bk), f = top(l.length ? l : [fns(s)[0]], x => [s.bk[x], C.fn.includes(x) ? -C.fn.indexOf(x) : 0]), n = k === 'coup' ? bully(s) : k === 'secede' ? rebel(s) : undefined; let w = why(s, f); if (n) w = [k === 'coup' ? 'STRONG' : 'COLD', { n: n.nm, p: n.h.nm, head: s.n[0].nm }]; else if (w[0] === 'OK') w = [{ famine: 'SKY', flood: 'SKY', raid: 'FOE', plague: 'SICK' }[k] || 'LUCK', {}]; s.cr = { k, sv: v, f, why: w, t: s.t, use: 0, n: n ? n.i : -1 }; note(s, 'cr', { c: C.n, why: copy(w), sv: v }); return; } }
}
function choice(s) { const l = B.cr[s.cr.k].opt, p = s.n[0].h, r = roll(s, 100, 'pick', s.t); return r < 30 + D(p.abl, 2) ? l[0].k : r < 82 ? l[1].k : l[2].k; }
function face(s, k) {
  const c = s.cr; need(!!c.k, 'NO_CR'); const C = B.cr[c.k], o = C.opt.find(q => q.k === k); need(o, 'BAD_ARGS'); const e = o.e, v = c.sv, z = x => x >= 0 ? D(x * (2 + v), 3) : -D(-x * (2 + v), 3), H = s.n[0]; note(s, 'face', { c: C.n, o: o.t }); for (const q of ['food', 'cash', 'legit', 'unrest', 'dam', 'threat']) if (q in e) s[q] = clamp(s[q] + z(e[q]), 0, q === 'food' || q === 'cash' ? 400 : 100);
  if ('ppl' in e) s.ppl = Math.max(12, D(s.ppl * (100 + (e.ppl < -9 ? e.ppl : e.ppl * v)), 100)); if ('rot' in e) for (const n of s.n) n.rot = clamp(n.rot + e.rot, 0, 95); if ('loy' in e) for (const n of s.n.slice(1)) n.h.loy = clamp(n.h.loy + e.loy, 0, 100); if ('jam' in e) s.bk.edict = Math.max(0, s.bk.edict + e.jam); if ('head' in e) H.h.b += e.head; if ('shadow' in e) shade(s, e.shadow); if ('army' in e) for (const n of hold(s, 'war')) n.pow = Math.min(100, n.pow + 6);
  if ('raid' in e) { const r = 'war' in s.cap ? Math.min(150, rate(s, 'war')) + roll(s, 41, 'fight', s.t) - 20 : 40, ok = r >= (e.raid === 2 ? s.threat + v * 8 : s.threat - 10); s.threat = Math.max(0, s.threat - (ok && e.raid === 2 ? 46 : 24)); note(s, ok ? 'win' : 'lose'); if (ok) { bump(s, 'legit', e.raid === 2 ? 8 : 3); for (const n of hold(s, 'war')) n.pow = Math.min(100, n.pow + (e.raid === 2 ? 10 : 3)); } else { bump(s, 'legit', -12); s.food = Math.max(0, s.food - 24); s.ppl = Math.max(12, D(s.ppl * (100 - v), 100)); } }
  if ('hrx' in e) claimx(s, e.hrx, v); if ('coup' in e) rise(s, e.coup, node(s, c.n)); if ('sec' in e) part(s, e.sec, node(s, c.n)); s.win = 8; const wf = C.fn.filter(x => x in s.bk); s.wf = wf.length ? wf : [c.f]; s.cr = {}; s.cool = 3; s.rf = 0; tot(s);
}
const might = (s, n) => sum(s.n.slice(1).filter(q => q !== n && (q.fn.includes('war') || q.fn.includes('order')) && q.h.loy >= 40).map(q => D(q.st * q.h.loy, 100)));
function rise(s, k, n) {
  const H = s.n[0]; if (!n) return; if (k === 2 && might(s, n) + roll(s, 60, 'siege', s.t) >= n.st + 10) { const m = top(s.n.slice(1).filter(q => q !== n), q => [q.h.loy, -q.i]); note(s, 'coup2', { m: m.nm, p: n.h.nm }); n.h = someone(s, 'pick'); n.pow = D(n.pow, 2); return; }
  if (k === 1) { n.h.loy = Math.min(90, n.h.loy + 45); n.h.amb = Math.max(10, n.h.amb - 24); n.pow = Math.min(100, n.pow + 12); if ('edict' in s.bk && !n.fn.includes('edict') && n.fn.length < 6) n.fn.push('edict'); note(s, 'coup1', { p: n.h.nm }); return; }
  note(s, 'coup3', { p: n.h.nm, n: H.nm }); const p = n.h, mine = H.h.me; H.h = p; p.loy = 80; n.h = someone(s, n.how !== 'birth' ? n.how : 'pick'); s.reg = 0; bump(s, 'legit', -18); bump(s, 'unrest', 8); if (mine) { s.role = 'see'; note(s, 'myout'); }
}
function part(s, k, n) { if (!n) return; if (k === 1) { n.h.loy = Math.min(90, n.h.loy + 46); return; } if (k === 2 && might(s, n) + roll(s, 60, 'march', s.t) >= n.st - 20) { n.h = someone(s, 'pick'); n.h.loy = 78; note(s, 'win'); return; } if (k === 2) note(s, 'lose'); const d = D(s.ppl, Math.max(2, s.ar + 1)); s.ppl -= d; note(s, 'gone', { n: n.nm, a: d }); for (const q of s.n) if (q.up === n.i) q.up = 0; drop(s, n); s.ar = Math.max(1, s.ar - 1); s.p0 = Math.max(1, D(s.p0 * s.ar, s.ar + 1)); }
function fall(s) {
  s.bad = s.legit <= 6 && s.unrest >= 70 ? s.bad + 1 : 0; if (s.bad < 3) return; const t = B.fall[s.form]; s.bad = 0; let H = s.n[0];
  if (t) { const a = F(s).n, f = B.form[t], p = H.h; note(s, 'fall', { a, b: f.n }); if (s.n.slice(1).some(n => n.i === s.me)) lost(s); Object.assign(s, { form: t, ft: s.t, n: [], nn: 0, ex: [], bk: zero(f), cut: {}, ar: f.ar || 0, reg: 0, ppl: Math.min(s.ppl, D(f.ppl * 5, 4)), p0: f.ppl, lob: {} }); for (const q of f.o) put(s, q.k, q.nm, q.up, q.fn, q.how, q.st, 70, { kd: q.kd || '', area: q.area || 0, fix: q.fix || 0, temp: q.temp || 0 }); H = s.n[0]; if (H.how !== 'all') H.h = p; else if (p.me) H.h.me = 1; }
  Object.assign(s, { legit: 38, unrest: 40, food: Math.max(30, s.food), cr: {}, cool: 8 }); if (!t) { const mine = H.h.me; H.h = someone(s, H.how); if (mine) H.h.me = 1; }
}

// ---------- 當家的人不是你的時候 ----------
function ruler(s) {
  const H = s.n[0], p = H.h, r = F(s).rule, f = F(s);
  if (s.win && s.t - s.last >= 2 && s.rf < 2) { const L = [...s.wf].sort((a, b) => cmp([-(s.bk[a] || 0), a], [-(s.bk[b] || 0), b])), x = low(Object.keys(s.bk), k => [-s.bk[k], k]); if (s.bk[x] >= 90 && !L.includes(x)) L.push(x); for (const k of L) { if ((s.bk[k] || 0) < 24 && ['OK', 'BUSY', 'MANY', 'GROW', 'NEW'].includes(why(s, k)[0])) continue; for (const a of fix(s, k).slice(0, 3)) { let ok; try { ok = plan(s, a).vote.ok; } catch (e) { if (!e.code) throw e; continue; } if (ok && reform(s, a, 'ai').ok) { s.rf += 1; return; } } } if (s.t - s.stk > 12 && Math.max(0, ...s.wf.map(k => s.bk[k] || 0)) >= 24) { s.stk = s.t; note(s, 'stuck', { f: s.wf[0] }); } }
  if (s.t % 4 !== 3 || s.win || H.kd !== 'head' || r === 'bill') return; const n = top(s.n.slice(1).filter(q => !q.sh && !q.area && !q.fix && !q.temp && (p.sus >= 90 || ['edict', 'post', 'war', 'order'].some(k => q.fn.includes(k)))), q => [q.pow, -q.i]);
  if (n && s.t - s.whm > 20 && p.sus >= 58 && n.pow * 100 >= H.pow * 48 && roll(s, 100, 'whim', s.t) < 34) { s.whm = s.t; note(s, 'whim', { p: p.nm, n: n.nm }); reform(s, { op: 'cut', n: n.i }, 'whim'); return; }
  for (const k of ['law', 'trade', 'health', 'labor', 'post', 'watch', 'water', 'road', 'coin', 'store']) if (f.grow.includes(k) && !fns(s).includes(k) && p.abl >= 66 && growth(s) >= 112 && roll(s, 100, 'fore', k, s.t) < 5) { try { reform(s, { op: 'add', fn: [k], up: 0, how: ['exam', 'pick', 'skill', 'vote', 'birth'].find(h => f.hows.includes(h)) }, 'ai'); } catch (e) { if (!e.code) throw e; } return; }
}
function urge(s, a) { const H = s.n[0], p = H.h, n = node(s, s.me); need(n, 'NO_AUTHORITY'); need(!s.lt.includes(s.t), 'ONCE'); const q = plan(s, a), h = hit(s, a), v = 20 + D(s.fav, 3) + (q.base - 38) - ((h.get(n.i) || 0) > 0 ? D(p.sus, 3) : 0) - ((h.get(0) || 0) < 0 ? 14 : 0); s.lt.push(s.t); bump(s, 'fav', -12); if (v < 50) return { ok: 0, v }; need(q.vote.ok, 'NO_VOTE'); return { ...reform(s, a, 'ai'), v }; }

// ---------- 給畫面看的 ----------
function view(s) {
  const f = F(s), H = s.n[0], O = orphan(s), N = s.n.map(n => { const l = n === H ? [...n.fn, ...O] : [...n.fn], c = kids(s, n.i).length; return { i: n.i, load: Math.max(0, ...l.map(k => s.bk[k] || 0)), rate: l.length ? Math.min(...l.map(k => D(s.cap[k] * 100, Math.max(1, s.dem[k])))) : 100, over: Math.max(0, c - f.span), kids: c, fn: l, age: age(s, n.h) }; });
  const bad = fns(s).filter(k => s.bk[k] >= 20 || s.cap[k] * 100 < s.dem[k] * 90).sort((a, b) => cmp([-s.bk[a], D(s.cap[a] * 100, Math.max(1, s.dem[a])), a], [-s.bk[b], D(s.cap[b] * 100, Math.max(1, s.dem[b])), b])), nx = {}, rk = {}; for (const t in B.next[s.form] || {}) nx[t] = ready(s, t); for (const k of B.cs[s.form]) rk[k] = risk(s, k)[0]; return { n: N, orphan: O, bad: bad.map(k => [k, why(s, k)]), next: nx, risk: rk, g: growth(s), ...(s.hr ? { hr: { l: line9(s).map(c => [c.k, yr9(s, c), claim(s, c)]), d: strife(s)[0] } } : {}) };
}
const fed = s => !has(s, 'w') || s.w.fed >= s.w.y0 + D(s.t, 4), CMD = ['tick', 'do', 'lobby', 'face', 'urge', 'feed', 'world', 'crown'], HALT = ['cr', 'whim', 'coup3', 'form', 'fall', 'regent', 'heir2', 'stay', 'shadow', 'cut', 'myout', 'elect', 'temp1', 'take', 'take2', 'vice', 'hx3', 'hx5'];
class Polity {
  constructor(o, rows = []) { this.o = obj(o) ? copy(o) : {}; this.s = genesis(this.o); this.rows = []; for (const [op, a] of rows) this.send(op, a); }
  send(op, a) {
    need(CMD.includes(op), 'BAD_OP'); a = a || {}; need(obj(a), 'BAD_ARGS'); const s = copy(this.s); let r = {};
    if (op === 'tick') { const n = has(a, 'n') ? a.n : 1; need(int(n) && n >= 1 && n <= 40, 'BAD_ARGS'); need(!s.cr.k, 'FACE_IT'); need(fed(s), 'NO_FACTS'); let k = 0; while (k < n && !s.cr.k && fed(s)) { quarter(s); k++; if (a.halt && s.log.some(z => z[0] === s.t && HALT.includes(z[1]))) break; } r = { n: k }; a = { n: k }; }
    else if (op === 'world') { need(has(s, 'w'), 'NO_WORLD'); const z = F9.realm(s, a); if (z) note(s, 'sky', { i: z.i, k: z.k, food: z.food, ppl: z.ppl }); }
    else if (op === 'do') { need(s.role === 'head', 'NO_AUTHORITY'); need(!s.cr.k, 'FACE_IT'); r = reform(s, a, 'me'); } else if (op === 'urge') { need(s.role === 'seat', 'NO_AUTHORITY'); r = urge(s, a); }
    else if (op === 'lobby') { need(s.role === 'head', 'NO_AUTHORITY'); const k = a.v, m = str(k) && /^([vn])([0-9]+)$/.exec(k); need(m && (m[1] === 'v' ? +m[2] < (B.voter[F(s).rule] || []).length : node(s, +m[2])), 'BAD_ARGS'); need(!s.lt.includes(k), 'ONCE'); const c = F(s).pay ? 14 : 4; need(s.cash >= c, 'NO_CASH'); s.cash -= c; s.lob[k] = (s.lob[k] || 0) + 18; s.lt.push(k); }
    else if (op === 'crown') { need(!!s.hr, 'BAD_OP'); need(s.role === 'head', 'NO_AUTHORITY'); need(!s.cr.k, 'FACE_IT'); r = crown(s, a); }
    else if (op === 'face') { need(s.role === 'head', 'NO_AUTHORITY'); face(s, a.k); } else { const c = s.cr, q = a.q; need(!!c.k, 'NO_CR'); need(!c.use, 'USED'); need(B.cr[c.k].link && B.cr[c.k].link === a.k && int(q) && q >= 0 && q <= 100, 'BAD_ARGS'); c.use = 1; c.sv = q >= 60 ? Math.max(1, c.sv - 1) : q < 30 ? Math.min(3, c.sv + 1) : c.sv; bump(s, 'legit', D(q, 12)); note(s, 'back', { o: q >= 60 ? '很順利' : q < 30 ? '不太順利' : '還可以' }); }
    check(s); this.s = s; const l = this.rows[this.rows.length - 1]; if (op === 'tick' && l && l[0] === 'tick' && l[1].n + a.n <= 40) this.rows[this.rows.length - 1] = ['tick', { n: l[1].n + a.n }]; else this.rows.push([op, copy(a)]); return r;
  }
  save() { return copy({ schema: 1, o: this.o, rows: this.rows, digest: V.digest(this.s) }); }
  static load(d) { need(obj(d) && d.schema === 1, 'BAD_ARGS'); const g = new Polity(d.o, d.rows); need(V.digest(g.s) === d.digest, 'SAVE_MISMATCH'); return g; }
}
function check(s) { const I = new Set(s.n.map(n => n.i)), ok = I.size === s.n.length && s.n[0].i === 0 && s.n.every(n => (n.up === -1 || I.has(n.up)) && n.fn.every(k => fns(s).includes(k)) && age(s, n.h) >= 18) && s.bud[3] <= s.bud[2] && s.cash >= 0 && s.ppl >= 12; if (!ok) throw new Error('社會結構檢查失敗'); }
const api = { fed, init(b) { B = b; api.B = b; }, Polity, view, plan, fix, why, ready, risk, work, rate, pay, node, kids, hold, fns, F, age, orphan, growth, quarter, HALT };
root.PolityCore = api; if (typeof module !== 'undefined') module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
