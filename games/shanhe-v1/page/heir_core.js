/* 權力交接的規則。逐函式對應 src/heir_candidate.py，說明寫在 Python 那一份；tests/test_heir.py 比對兩邊。 */
(function (root) {
  'use strict';
  const X = root.Join || (typeof require !== 'undefined' ? require('./world_core.js') : null), D = (a, b) => Math.floor(a / b), clamp = (v, a, b) => Math.max(a, Math.min(b, v)), sum = (l) => l.reduce((a, b) => a + b, 0);
  const CODE = ['son', 'any', 'bro', 'kin', 'queen', 'pick', 'lot', 'vote', 'vice', 'fight', 'coup'];
  const HOLD = { son: 90, any: 80, bro: 76, kin: 68, queen: 56, pick: 80, lot: 86, vote: 92, vice: 86, fight: 38, coup: 30 }, LIFE = { stone: [36, 22, 20], iron: [36, 22, 22], song: [38, 22, 22], clean: [46, 22, 22], now: [58, 18, 20] };
  class Heir {
    constructor(w, F) { this.w = w; this.F = F; this.by = {}; for (const [k, r] of Object.entries(F.set)) for (const e of r.era) this.by[r.form + '|' + e] = k; this.ch = {}; }
    key(c, y) { return this.by[this.w.form(c, y) + '|' + this.w.era(c, y)]; }
    home(k) { const w = this.F.set[k].w; return w.son + w.any + w.bro + w.kin >= 500; }
    odds(k, o) {
      const S = this.F.set[k], w = { ...S.w }, L = o.kids, G = L.filter((a) => a >= 18), md = clamp(o.mood, 0, 100); let t;
      if (w.son + w.any) {
        if (!L.length) { t = w.son + w.any; w.son = w.any = 0; const b = o.bro ? D(t * 55, 100) : 0; w.bro += b; w.kin += t - b; } else {
          if (!G.length && !S.kid) { t = D((w.son + w.any) * 70, 100); const a = Math.min(t, w.any); w.any -= a; w.son -= t - a; w[o.bro ? 'bro' : 'kin'] += t; }
          if (o.named) { t = D(w.any * 70, 100); w.any -= t; w.son += t; w.fight = D(w.fight * 55, 100); } else { t = D(w.son * 60, 100); w.son -= t; w.any += t; w.fight = D(w.fight * 16, 10); }
          if (G.length > 2) w.fight = D(w.fight * (6 + G.length), 8);
          if (!G.length) w.coup = D(w.coup * (o.gen ? 5 : 3), 2);
          if (o.mom && !G.length) w.queen = w.queen * 3 + 10;
        }
        if (!o.bro) { t = w.bro; w.bro = 0; w[L.length ? 'any' : 'kin'] += t; }
      }
      if (o.gen) w.coup = D(w.coup * 25, 10) + 20;
      w.fight = D(w.fight * (160 - md), 100); w.coup = D(w.coup * (160 - md), 100);
      const T = sum(CODE.map((c) => w[c])), r = {}; for (const c of CODE) r[c] = D(w[c] * 1000, T); let b = CODE[0]; for (const c of CODE) if (r[c] > r[b]) b = c; r[b] += 1000 - sum(CODE.map((c) => r[c])); return r;
    }
    hold(k, o) { const r = this.odds(k, o), L = o.kids, G = L.filter((a) => a >= 18); let t = D(sum(CODE.map((c) => r[c] * HOLD[c])), 1000); if (this.home(k) && L.length && !G.length && this.F.set[k].kid) t -= 16; return clamp(t - (o.gen ? 6 : 0) + D(o.mood - 60, 6), 5, 97); }
    dyn(c) { let r = 0; for (const [i, p] of Object.entries(this.w.H.pol)) if (p.cap === c + 1) { r = +i; break; } return [r, r ? this.w.Z.st.filter((d) => d[0] === r && d[2] < d[3]).map((d) => [d[2], d[3], d[1]]).sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2]) : []]; }
    chain(c) {
      if (this.ch[c]) return this.ch[c];
      const H = X.h32, [r0, Ds] = this.dyn(c), L = [], q9 = {}, key = (y) => { const q = this.w.q(clamp(y, -4000, 2990)); return (q9[q] ??= this.key(c, this.w.Y[q])); }; let y = -4120 - (H('hr', c) % 25), g = 0, hs = 0;
      while (y < 3060) {
        const R = (m, ...p) => H('hr', c, g, ...p) % m, k = key(y), S = this.F.set[k], era = this.w.era(c, clamp(y, -4000, 2990)), p = L.length ? L[L.length - 1] : null;
        const now = Ds.find((d) => d[0] <= y && y < d[1]) || null, nxt = Math.min(...Ds.filter((d) => d[0] > y).map((d) => d[0]), ...(now ? [now[1]] : []), 99999), gap = Ds.length > 0 && !now && Ds[0][0] < y && y < Ds[Ds.length - 1][0] && this.w.own(c, clamp(y, -4000, 2990)) === r0;
        const o = { kids: [], named: 0, bro: 0, mom: 0, gen: 0, mood: 60 }; let rel = 'none', age = 0, sx = +(R(1000, 'sx') < S.fem), how; const [lo, hi] = S.age;
        if (!p) how = 'first'; else if (gap) how = 'war'; else if (now && now[0] === y) how = 'new'; else {
          const md = !now ? 60 : 72 - D(40 * (y - now[0]), Math.max(1, now[1] - now[0])) - (now[1] - y < 15 ? 14 : 0), a = y - p.born, big = ['dynasty', 'nomad.o', 'nomad.s'].includes(k.slice(0, 7)), m = p.sex ? 1 + R(4, 'n') : big ? 2 + R(8, 'n') : 1 + R(5, 'n'); let z = a - 19 - R(11, 'k0');
          for (let i = 0; i < m; i++) { if (z > 0 && R(100, 'kl', i) < 74) o.kids.push(Math.min(z, a - 15)); z -= 1 + R(4, 'kd', i); }
          Object.assign(o, { named: +(R(1000, 'nm') < S.nm), bro: +(R(100, 'br') < 46), mom: +(R(100, 'mm') < 40), gen: +(R(100, 'gn') < 16), mood: clamp(md - (p.reg ? 12 : 0), 0, 100) }); const w = this.odds(k, o); if (p.end === 'kill' || p.end === 'out') for (const i of ['fight', 'coup']) w[i] *= 3;
          let r = R(sum(CODE.map((i) => w[i])), 'how'); how = CODE[0]; for (const i of CODE) { r -= w[i]; if (r < 0) { how = i; break; } }
          const up = o.kids.filter((v) => v >= 18), K = S.kid ? o.kids : up, near = o.bro ? 'bro' : 'neph'; if ((how === 'son' || how === 'any') && !K.length) how = o.bro ? 'bro' : 'kin';
          if (how === 'son') { rel = 'child'; age = K[0]; } else if (how === 'any') { const G = up.length ? up : K; rel = 'child'; age = G[R(G.length, 'pk')]; } else if (how === 'bro') rel = 'bro'; else if (how === 'kin') rel = 'neph';
          else if (how === 'queen') { rel = K.length && K[0] >= 18 && R(100, 'dq') < 35 ? 'child' : 'wife'; age = rel === 'child' ? K[0] : 0; sx = 1; } else if (how === 'fight') { const j = R(100, 'fw'); if (up.length && j < 62) { rel = 'child'; age = up[R(up.length, 'pk')]; } else rel = near; } else if (how === 'coup' && (now || this.home(k))) { if (K.length && S.kid && R(100, 'cw') < 45) { rel = 'child'; age = K[K.length - 1]; } else rel = near; }
          if (rel === 'bro') age = Math.max(S.kid ? 14 : 18, y - p.born - 1 - R(14, 'ag')); else if (rel === 'neph') age = clamp(y - p.born - 18 - R(16, 'ag'), S.kid ? 5 : 18, 50); else if (rel === 'wife') age = clamp(y - p.born - R(12, 'ag'), 20, 70);
        }
        if (!age) age = lo + R(hi - lo + 1, 'ag'); if (['first', 'new', 'war'].includes(how)) age = 28 + R(22, 'ag'); const out = rel === 'none' || rel === 'wife'; if (out) hs++;
        const root = p && rel === 'wife' ? p.root : g, pa = out ? -1 : rel === 'child' ? p.root : L[p.root].pa >= 0 ? L[p.root].pa : p.root, h = out ? hs : L[p.root].hs, born = y - age, reg = Math.max(0, 18 - age), [u, v, x] = LIFE[era]; let nat = Math.max(y + 1, born + u + R(v, 'd1') + R(x, 'd2')), end = 'die';
        if (age < 15 && ['stone', 'iron', 'song'].includes(era) && R(100, 'dk') < 20) nat = y + 1 + R(10, 'dy');
        let b = nat; const kl = how !== 'war' ? D(D(S.kill * (160 - o.mood), 100) * (reg ? 3 : 2), 2) : 700;
        if (S.term) { const t = y + S.term * (S.term < 2 ? 1 + R(9, 'tm') : 1 + +(R(100, 'tm') < 42) + +(R(100, 'tm') < 14)); [b, end] = t < nat ? [t, 'term'] : [nat, 'die']; }
        if (R(1000, 'kl') < kl) { const t = y + 1 + R(Math.max(1, Math.min(14, nat - y)), 'kt'); if (t < b) [b, end] = [t, R(100, 'ko') < 58 ? 'kill' : 'out']; } else if (R(1000, 'ab') < S.abd && nat - y > 9) { const t = y + 6 + R(nat - y - 7, 'at'); if (t < b) [b, end] = [t, 'abd']; }
        if (how === 'war') b = Math.min(b, y + 3 + R(9, 'wt'));
        if (b >= nxt) [b, end] = [nxt, now && nxt === now[1] ? 'fall' : gap ? 'lost' : 'rise'];
        L.push({ g, a: y, b, born, sex: sx, how, rel, reg, by: reg ? (o.mom ? 'mom' : o.bro ? 'unc' : 'min') : '', pa, hs: h, root, end, k, dy: now ? now[2] : 0, f: o }); y = b; g++;
      }
      return (this.ch[c] = L);
    }
    at(c, y) { const L = this.chain(c); let a = 0, b = L.length - 1; while (a < b) { const m = (a + b) >> 1; if (y < L[m].b) b = m; else a = m + 1; } return L[a]; }
    facts(c, y) {
      const L = this.chain(c), p = this.at(c, y), n = L[p.g + 1] || null; let f = n ? n.f : { kids: [], named: 0, bro: 0, mom: 0, gen: 0, mood: 60 };
      if (n && ['new', 'war', 'first'].includes(n.how)) { const R = (m, ...q) => X.h32('hr', c, n.g, ...q) % m, S = this.F.set[p.k], K = []; let z = p.b - p.born - 19 - R(11, 'k0'); const m = 1 + R(5, 'n'); for (let i = 0; i < m; i++) { if (z > 0 && R(100, 'kl', i) < 74) K.push(z); z -= 1 + R(4, 'kd', i); } f = { kids: K, named: +(R(1000, 'nm') < S.nm), bro: +(R(100, 'br') < 46), mom: +(R(100, 'mm') < 40), gen: +(R(100, 'gn') < 16), mood: 60 }; }
      const now = this.dyn(c)[1].find((d) => d[0] <= y && y < d[1]) || null, md = !now ? 60 : 72 - D(40 * (y - now[0]), Math.max(1, now[1] - now[0])) - (now[1] - y < 15 ? 14 : 0); return { ...f, kids: f.kids.filter((a) => a > p.b - y).map((a) => a - (p.b - y)), mood: clamp(md, 0, 100) };
    }
    path(c, g) { const L = this.chain(c), o = [g]; while (o.length < 6 && L[o[0]].pa >= 0) o.unshift(L[o[0]].pa); return o; }
    tally(c, y0, y1) { const o = {}, L = this.chain(c).filter((p) => y0 <= p.a && p.a <= y1), add = (k) => (o[k] = (o[k] || 0) + 1); for (const p of L) { add('h.' + p.how); if (p.reg) add('h.kid'); if (p.b <= y1) add('e.' + p.end); } o.n = L.length; o.yr = sum(L.map((p) => p.b - p.a)); return o; }
  }
  const api = { Heir, CODE, HOLD }; if (typeof module !== 'undefined' && module.exports) module.exports = api; root.HeirCore = api;
})(typeof window !== 'undefined' ? window : globalThis);
