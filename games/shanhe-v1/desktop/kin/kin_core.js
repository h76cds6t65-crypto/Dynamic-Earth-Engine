/* 家族樹的規則。逐函式對應 src/kin_candidate.py，說明寫在 Python 那一份；tests/test_kin.py 比對兩邊。 */
(function (root) {
  'use strict';
  const X = root.Join || (typeof require !== 'undefined' ? require('./world_core.js') : null), D = (a, b) => Math.floor(a / b), clamp = (v, a, b) => Math.max(a, Math.min(b, v)), H = X.h32;
  const LIFE = { stone: [36, 22, 20], iron: [36, 22, 22], song: [38, 22, 22], clean: [46, 22, 22], now: [58, 18, 20] }, ERA = ['stone', 'iron', 'song', 'clean', 'now'];
  const MANY = ['dynasty', 'nomad.o', 'nomad.s'], WAR = { stone: 300, iron: 300, song: 300, clean: 45, now: 8 }, WED = 400;
  const ROW = { band: ['tribe', 'common'], tribe: ['tribe', 'head'], nomad: ['herd', 'chief'], city: ['town', 'official'], kingdom: ['farm', 'lord'], dynasty: ['town', 'official'], nation: ['town', 'official'], mag: ['town', 'official'], mer: ['town', 'merchant'], far: ['farm', 'owner'] };
  const FATE = { m: [['stay', 560], ['army', 760], ['book', 900], ['monk', 1000]], f: [['wed', 860], ['monk', 910], ['stay', 1000]] };
  const least = (l, f) => l.reduce((a, b) => (a === null ? b : cmp(f(b), f(a)) < 0 ? b : a), null), cmp = (a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1; return 0; }, big = (k) => MANY.includes(k.slice(0, 7));
  class Kin {
    constructor(h, life, role = 1) { this.h = h; this.w = h.w; this.life = life; this.role = role; this.a = role === 1 ? 'hr' : 'hr' + role; this.b = role === 1 ? 'kn' : 'kn' + role; this.kd = {}; this.wv = {}; this.al = null; this.sh = {}; }
    era(c, y) { return this.w.era(c, clamp(y, -4000, 2990)); }
    row(k, era) { const [so, cl] = (ROW[k.split('.')[0]] || ROW[this.h.F?.set?.[k]?.form]), T = this.life[so], n = ERA.indexOf(era), e = T[era] || T[least(Object.keys(T), (x) => [Math.abs(ERA.indexOf(x) - n)])]; return e[cl] || Object.values(e)[0]; }
    slots(c, g) {
      const L = this.h.chain(c), p = L[g], n = L[g + 1]; if (!n) return [];
      const r = (m, ...q) => H(this.a, c, n.g, ...q) % m, a = n.a - p.born, own = ['new', 'war', 'first'].includes(n.how), m = own ? 1 + r(5, 'n') : p.sex ? 1 + r(4, 'n') : big(n.k) ? 2 + r(8, 'n') : 1 + r(5, 'n'), o = []; let z = a - 19 - r(11, 'k0');
      for (let i = 0; i < m; i++) { if (z > 0) o.push([n.a - (own ? z : Math.min(z, a - 15)), +(r(100, 'kl', i) < 74)]); z -= 1 + r(4, 'kd', i); } return o;
    }
    died(c, g) { const p = this.h.chain(c)[g]; if (p.end === 'die' || p.end === 'kill') return p.b; const r = (m, ...q) => H(this.a, c, g, ...q) % m, [u, v, x] = LIFE[this.era(c, p.a)], nat = Math.max(p.a + 1, p.born + u + r(v, 'd1') + r(x, 'd2')); return p.end === 'fall' && H(this.b, c, g, 'fl') % 100 < 40 ? p.b : Math.max(p.b + (p.end !== 'fall' ? 1 : 0), nat); }
    kids(c, g) {
      const K9 = c + '.' + g; if (this.kd[K9]) return this.kd[K9];
      const L = this.h.chain(c), p = L[g], n = L[g + 1] || null, q = (m, ...a) => H(this.b, c, g, ...a) % m, Q = this.slots(c, g).map(([born, ok]) => ({ born, ok, g: -1 })); let hr = -1;
      if (n && n.rel === 'child' && n.pa === p.root && p.root === g) { let b = least(Q.filter((x) => x.ok), (x) => [Math.abs(x.born - n.born), x.born]); if (!b) Q.push((b = { born: n.born, ok: 1, g: -1 })); b.g = hr = n.g; b.born = n.born; }
      for (const o of L.slice(g + 1)) { if (L[o.root].hs !== L[g].hs && o.rel !== 'wife') break; if (o.g !== hr && o.rel !== 'none' && o.rel !== 'wife' && this.par(c, o.g) === 'g' + g) { const b = least(Q.filter((x) => x.g < 0 && x.ok && Math.abs(x.born - o.born) < 7), (x) => [Math.abs(x.born - o.born), x.born]); if (!b) Q.push({ born: o.born, ok: 1, g: o.g }); else { b.g = o.g; b.born = o.born; } } }
      const end = this.died(c, g), [im, u15] = this.row(p.k, this.era(c, p.a)), dm = u15 >= 990 ? 1000 : D(u15 * 740000, 260 * (1000 - u15)), O = [];
      Q.forEach((x, j) => { if (x.ok || q(1000, 'ms', j) < dm) O.push(x); if (dm > 1000 && q(1000, 'ex', j) < D((dm - 1000) * 260, 740)) { const y = x.born + 1 + q(2, 'ey', j); if (y < end) O.push({ born: y, ok: 0, g: -1 }); } });
      O.forEach((x, i) => (x.z = i)); O.sort((a, b) => a.born - b.born || b.g - a.g || a.ok - b.ok || a.z - b.z);
      O.forEach((x, i) => {
        const r = (m, ...a) => H(this.b, c, g, i, ...a) % m, e = this.era(c, x.born); delete x.z; x.i = i;
        if (x.g >= 0) Object.assign(x, { sex: L[x.g].sex, died: this.died(c, x.g), fate: 'rule' }); else {
          x.sex = +(r(100, 'sx') < 49);
          if (!x.ok) { x.died = Math.min(end, x.born + (r(1000, 'da') * u15 < im * 1000 ? 0 : 1 + r(13, 'dy'))); x.fate = x.died - x.born < 1 ? 'babe' : 'child'; } else {
            const [u, v, w] = LIFE[e]; x.died = Math.max(end + 1, x.born + u + r(v, 'd1') + r(w, 'd2')); const f = r(1000, 'ft'); x.fate = FATE[x.sex ? 'f' : 'm'].find((t) => f < t[1])[0];
            if (!x.sex && r(1000, 'wr') < WAR[e]) { x.died = Math.min(x.died, Math.max(end, x.born + 18) + 1 + r(18, 'wy')); x.fate = 'fell'; }
            if ((e === 'stone' || e === 'iron') && x.fate === 'book') x.fate = 'stay'; if (e === 'stone' && x.fate === 'monk') x.fate = 'stay'; if (x.died - x.born < 18 && x.fate !== 'fell') x.fate = 'stay';
          }
        } delete x.ok;
      }); return (this.kd[K9] = O);
    }
    wives(c, g) {
      const K9 = c + '.' + g; if (this.wv[K9]) return this.wv[K9];
      const L = this.h.chain(c), p = L[g], O = this.kids(c, g), q = (m, ...a) => H(this.b, c, g, 'w', ...a) % m, W = [], end = this.died(c, g), many = big(p.k) && !p.sex, mom = this.row(p.k, this.era(c, p.a))[3], nx = L[g + 1] || null, wd = nx && nx.rel === 'wife' && nx.root === g ? nx : null;
      const add = (j, y, born = null) => { const [u, v, w] = LIFE[this.era(c, y)], b = born !== null ? born : y - 18 - q(7, j, 'ag'), x = { j, sex: p.sex ? 0 : 1, born: b, mar: y - b >= 18 && y - p.born >= 18 ? y : -9999, died: Math.max(y + 1, b + u + q(v, j, 'd1') + q(w, j, 'd2')), end: 'old', of: 0, g: -1, m0: y }; W.push(x); return x; };
      if (!O.length && end - p.born < 24) return (this.wv[K9] = W);
      const y0 = Math.min(O.length ? O[0].born - 1 : p.born + 19 + q(6, 'y0'), end - 1);
      if (wd) { const x = add(0, y0, Math.min(wd.born, y0 - 15)); x.born = wd.born; x.g = wd.g; x.died = this.died(c, wd.g); x.mar = y0 - wd.born >= 18 && y0 - p.born >= 18 ? y0 : -9999; } else add(0, y0);
      const nw = many ? q(3, 'nw') + (O.length > 5 ? 1 : 0) : 0; for (let j = 1; j < 1 + nw; j++) add(j, y0 + 1 + q(9, j, 'y'));
      for (const x of O) { const y = x.born; let A = W.filter((w) => w.m0 < y && y <= w.died && y - w.born < 46); if (!A.length) A = [add(W.length, y - 1 - q(2, W.length, 'z'))]; const w = x.g >= 0 && L[x.g].how === 'son' ? A[0] : A[q(A.length, x.i, 'ma')]; x.ma = w.j; if (w.sex && w.g < 0 && q(10000, x.i, 'mb') < mom) { w.died = y; w.end = 'birth'; } }
      if (!many && W.length && W[W.length - 1].died + 3 < end && end - p.born < 70 && q(100, 'rm') < 55) add(W.length, W[W.length - 1].died + 1 + q(3, 'ry'));
      return (this.wv[K9] = W);
    }
    lands() { return Object.entries(this.w.H.pol).map(([i, p]) => [+i, p.cap - 1]).sort((a, b) => a[0] - b[0]); }
    ties() { let r; for (r of this.tying()); return this.al || [{}, {}]; }
    /** 一國一國算，中間可以停下來讓畫面動 */
    *tying() {
      if (this.role !== 1 || this.al) return; const M = [], Ds = [], caps = [...new Set(this.lands().map((x) => x[1]))].sort((a, b) => a - b);
      for (const c of caps) { const dy = this.h.dyn(c)[1]; let n9 = 0; for (const p of this.h.chain(c)) { if (++n9 % 60 === 0) yield 0; if (p.dy === 0 && !dy.some(([a, b]) => a <= p.a && p.a < b)) continue; if (!this.h.home(p.k) || p.a < -2400) continue; for (const x of this.kids(c, p.g)) if (x.sex && x.g < 0 && x.fate === 'wed' && x.died - x.born > 19) Ds.push([x.born, c, p.g, x.i, x.died]); if (p.sex || p.rel === 'wife') continue; const W = this.wives(c, p.g); if (W.length && W[0].g < 0 && W[0].m0 - p.born >= 18 && H(this.b, c, p.g, 'al') % 1000 < WED) M.push([W[0].m0, c, p.g, W[0].died, W[0].end]); } yield c; }
      Ds.sort(cmp); M.sort(cmp); const used = new Set(), A = {}, B = {};
      for (const [y, c, g] of M) { const C = Ds.filter((d) => y - 28 <= d[0] && d[0] <= y - 18 && d[1] !== c && d[4] > y + 1 && !used.has(d)); if (!C.length) continue; const d = C[H(this.b, c, g, 'pk') % C.length]; used.add(d); A[c + '.' + g] = d.slice(1, 4); B[d.slice(1, 4).join('.')] = [c, g, y]; }
      for (const [k, [c2, g2, i]] of Object.entries(A)) { const [c, g] = k.split('.').map(Number), w = this.wives(c, g)[0], x = this.kids(c2, g2)[i]; w.born = x.born; w.mar = w.m0; w.of = [c2, g2, i]; if (w.end === 'birth') x.died = w.died; else { w.died = Math.max(x.died, ...this.kids(c, g).filter((k2) => k2.ma === 0).map((k2) => k2.born)); x.died = w.died; } x.to = [c, g, w.m0]; }
      this.al = [A, B];
    }
    par(c, g) { const K9 = c + '.' + g, L = this.h.chain(c), p = L[g]; if (this.sh[K9] !== undefined) return this.sh[K9]; let o; if (p.rel === 'none' || p.rel === 'wife') o = ''; else if (p.rel === 'child') o = 'g' + p.pa; else { const r = L[g - 1].root; o = this.par(c, r) || 'x' + r; while (o[0] === 'g' && p.born - this.birth(c, o) < 15) { const i = +o.slice(1); o = this.par(c, i) || 'x' + i; } if (p.rel === 'neph' && p.born - this.birth(c, o) >= 34) o = 's' + g; } return (this.sh[K9] = o); }
    birth(c, v) { const L = this.h.chain(c), i = +v.slice(1); if (v[0] === 'g') return L[i].born; if (v[0] === 'x') return L[i].born - 25 - (H(this.b, c, i, 'xb') % 8); const r = L[i - 1].root, u = this.birth(c, this.par(c, r) || 'x' + r); return Math.max(u + 16, Math.min(L[i].born - 17, L[i].born - 24 - (H(this.b, c, i, 'sb') % 9))); }
    house(c, g) {
      this.ties(); const L = this.h.chain(c), base = L[L[g].root].hs, M = L.filter((p) => L[p.root].hs === base), N = {}, Xs = new Set(), put = (id, o) => (N[id] = { id, up: '', ...o });
      for (const p of M) if (p.rel !== 'wife') put('g' + p.g, { k: 'g', g: p.g, sex: p.sex, born: p.born, died: this.died(c, p.g), a: p.a, b: p.b, how: p.how, end: p.end });
      for (const p of M) { if (p.rel === 'wife') continue; const u = this.par(c, p.g), r = p.g ? L[p.g - 1].root : 0; if (u === 's' + p.g) { const v = this.par(c, r) || 'x' + r; put(u, { k: 's', g: p.g, sex: 0, born: this.birth(c, u), died: -9999, ma: -1 }); N[u].up = v; Xs.add(v); } else if (u) Xs.add(u); N['g' + p.g].up = u; }
      for (const v of [...Xs].sort()) if (v[0] === 'x' && !N[v]) { const r = +v.slice(1); put(v, { k: 'x', g: r, sex: 0, born: this.birth(c, v), died: -9999 }); if (!N['g' + r].up) N['g' + r].up = v; }
      for (const p of M) { if (p.rel === 'wife') continue; const g0 = 'g' + p.g; this.wives(c, p.g); for (const x of this.kids(c, p.g)) { if (x.g >= 0) { N['g' + x.g].ma = x.ma || 0; continue; } const id = `k${p.g}.${x.i}`; put(id, { k: 'k', g: p.g, i: x.i, sex: x.sex, born: x.born, died: x.died, fate: x.fate, ma: x.ma || 0, to: x.to || 0 }); N[id].up = g0; } for (const w of this.wives(c, p.g)) { const id = `w${p.g}.${w.j}`; put(id, { k: 'w', g: p.g, i: w.j, sex: w.sex, born: w.born, died: w.died, mar: w.mar, end: w.end, of: w.of || 0, rg: w.g }); N[id].sp = g0; } }
      const O = Object.values(N).sort((a, b) => a.born - b.born || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0)); return { root: O.find((n) => !n.up && n.k !== 'w').id, n: O };
    }
    mate(c, g, j) { const w = this.wives(c, g)[j]; if (w.g >= 0) return String(w.g); const L = this.h.chain(c), h = this.kids(c, g).find((x) => x.g >= 0 && x.ma === j && L[x.g].rel === 'child'); return h ? h.g + '|m' : `w${g}.${j}`; }
    line(c, id) { if (id[0] === 'x' || id[0] === 's') return null; const a = id.slice(1).split('.').map(Number); if (id[0] === 'g') return [c, this.h.path(c, a[0]), null]; if (id[0] === 'w') return [c, null, [this.mate(c, ...a)]]; const x = this.kids(c, a[0])[a[1]]; this.wives(c, a[0]); if (x.to) return [x.to[0], null, [this.mate(x.to[0], x.to[1], 0)]]; return [c, this.h.path(c, a[0]), [id, this.mate(c, a[0], x.ma || 0)]]; }
    tally(c, g) { const T = this.house(c, g).n, G = T.filter((n) => n.k === 'g'), K = T.filter((n) => n.k === 'k'), W = T.filter((n) => n.k === 'w'), cnt = (l, f) => l.filter(f).length; return { rule: G.length, a: Math.min(...G.map((n) => n.a)), b: Math.max(...G.map((n) => n.b)), kids: K.length + cnt(G, (n) => n.up[0] === 'g'), young: cnt(K, (n) => n.fate === 'babe' || n.fate === 'child'), fell: cnt(K, (n) => n.fate === 'fell'), birth: cnt(W, (n) => n.end === 'birth'), out: cnt(K, (n) => n.to), into: cnt(W, (n) => n.of), slain: cnt(G, (n) => ['kill', 'out', 'fall'].includes(n.end)), wives: W.length }; }
  }
  const api = { Kin }; if (typeof module !== 'undefined' && module.exports) module.exports = api; root.KinCore = api;
})(typeof window !== 'undefined' ? window : globalThis);
