/* 出生與死亡：每一種政體、每一種人家，怎麼防死、怎麼送人。
   和 src/farewell_candidate.py 逐函式對應，全部整數，tests/test_farewell.py 比對兩邊。只讀，不寫回地圖。 */
(function (root) {
  'use strict';
  const D_ = (a, b) => Math.floor(a / b);
  const RANK = { head: 4, lord: 4, chief: 4, official: 4, merchant: 3, owner: 2, artisan: 2, common: 2, tenant: 1, labor: 1, low: 1, hand: 1, bond: 0 };
  const SHARE = { lord: 40, owner: 520, tenant: 360, bond: 80, official: 40, merchant: 160, artisan: 340, labor: 380, chief: 40, common: 860, hand: 180, head: 40, low: 100 };
  const OLD = ['stone', 'iron'], MID = ['song', 'clean'], KIDS = 40, BABY = 3, OWN = { forage: 'band', tribe: 'tribe', herd: 'nomad' };
  const fits = (l, v) => l[0] === '*' || l.includes(v);
  class Farewell {
    constructor(w, F) { this.w = w; this.F = F; this.by = {}; for (const [k, r] of Object.entries(F.rite)) for (const e of r.era) this.by[r.form + ',' + e] = k; }
    bel(c, y) { const q = this.w.q(y), o = {}; for (const [b, v] of Object.entries(this.w.L.b[c])) { const p = v.charCodeAt(q) - 35; if (p > 0) o[b] = p; } return o; }
    form(c, y, so) {
      const f = this.w.form(c, y), e = this.w.era(c, y);
      if (OWN[so]) return OWN[so]; if (so && f === 'band') return 'tribe';
      if (so && f === 'nomad') return OLD.includes(e) ? 'tribe' : MID.includes(e) ? 'kingdom' : 'nation'; return f;
    }
    key(c, y, so) { const f = this.form(c, y, so), e = this.w.era(c, y); return this.by[f + ',' + e] || this.by['nation,' + (e === 'now' ? 'now' : 'clean')]; }
    houses(c, y) {
      const e = this.w.era(c, y), o = [];
      for (const [so, w] of Object.entries(this.w.ways(c, y))) {
        const l = this.F.cls[so][e]; if (!l) continue; const t = Object.keys(l).reduce((a, k) => a + SHARE[k], 0);
        for (const [k, n] of Object.entries(l)) o.push([so, k, n, RANK[k], D_(w * SHARE[k], t)]);
      }
      if (this.w.own(c, y)) o.unshift(['', '', '當家的那一家', 5, 0]); return o;
    }
    turn(c, y, f, r) {
      const e = this.w.era(c, y), z = this.w.D.P[c].y, b = this.bel(c, y);
      for (const t of this.F.turn) {
        if (!(fits(t.form, f) && fits(t.era, e) && fits(t.clim, z) && t.r[0] <= r && r <= t.r[1])) continue;
        if (t.bel === 'look') { if (this.w.look(c, y) < t.min) continue; } else if (t.bel !== '*' && (b[t.bel] || 0) < t.min) continue;
        return t;
      }
      return null;
    }
    row(k, r) { const R = this.F.rite[k].r; let b = -1; for (const x of Object.keys(R).map(Number).sort((p, q) => p - q)) if (b < 0 || Math.abs(x - r) < Math.abs(b - r)) b = x; return R[b]; }
    rite(c, y, so, r) {
      const k = this.key(c, y, so), R = this.F.rite[k], a = this.row(k, r), t = this.turn(c, y, R.form, r), day = t ? t.day || a[1] : a[1], mo = a[2], st = [];
      for (const [n, p, name, txt, lo, hi] of R.s) {
        if (r < lo || r > hi) continue; let d;
        if (n >= 0) { d = n > 0 && n < 7 ? n + 1 : n; if (t && day < d && d <= a[1]) continue; } else if (n === -1) d = -1;
        else if (n === -2) { if (p >= 14 && p <= 100 && p > mo) continue; d = day + p; } else { if (mo < 7) continue; d = Math.max(day, mo); }
        st.push([d, name, txt]);
      }
      st.forEach((x, i) => x.push(i)); st.sort((x, z) => x[0] - z[0] || x[3] - z[3]); st.forEach((x) => x.pop());
      const g = { body: a[5], at: a[6], mark: a[7], bring: a[8] }; if (t) for (const x in g) g[x] = t[x] || g[x];
      return { k, n: R.n, like: R.like, ref: R.ref, who: a[0], day, mourn: mo, cost: a[3], men: a[4], ...g, tale: a[9], src: a[10], yard: t ? t.yard : R.yard, turn: t ? t.t : '', steps: st, birth: R.b };
    }
    causes(c, y, so) {
      const f = this.F.rite[this.key(c, y, so)].form, e = this.w.era(c, y), o = [], seen = new Set();
      for (const [k, F, E, t, src] of this.F.cause) if (!seen.has(k) && fits(F, f) && fits(E, e)) { seen.add(k); o.push([k, t, src]); } return o;
    }
    can(g, c, y) { return g.tech.every((t) => t.split('/').some((x) => this.w.on(x, c, y))); }
    guards(c, y, so, r) {
      const f = this.F.rite[this.key(c, y, so)].form, e = this.w.era(c, y), z = this.w.D.P[c].y, o = [];
      for (const g of this.F.guard) {
        if (!(fits(g.form, f) && fits(g.era, e) && fits(g.clim, z) && (g.so[0] === '*' || !so || g.so.includes(so)) && this.can(g, c, y))) continue;
        o.push([g.k, r < g.r[0] ? 1 : r > g.r[1] ? 0 : 2]);
      }
      return o;
    }
    life(so, e, cls) {
      if (!so) [so, cls] = e !== 'stone' ? ['town', 'official'] : ['farm', 'lord'];
      const [a, b, l, m] = this.F.life[so][e][cls]; return [a, b, l, m, D_(a * BABY + (b - a) * KIDS + (1000 - b) * (150 + l), 1000)];
    }
    toll(c, y, pop, nxt) {
      const e = this.w.era(c, y), H = this.houses(c, y), t = H.reduce((a, h) => a + h[4], 0) || 1, o = { dead: 0, baby: 0, kid: 0, mom: 0 };
      for (const [so, k, , , w] of H) { if (!so) continue; const [a, b, , m, z] = this.life(so, e, k), d = D_(pop * w * 10, t * z); o.dead += d; o.baby += D_(d * a, 1000); o.kid += D_(d * (b - a), 1000); o.mom += D_(d * m, 10000); }
      o.born = Math.max(0, o.dead + D_(nxt - pop, 10)); o.grown = o.dead - o.baby - o.kid; return o;
    }
    yard(c, y) {
      const w = this.w.ways(c, y); let so = ''; for (const k in w) if (!so || w[k] > w[so] || (w[k] === w[so] && k > so)) so = k;
      const a = this.rite(c, y, so, 2).yard, g = this.w.own(c, y); let big = 0;
      if (g && this.w.H.pol[g].cap - 1 === c) { const R = this.F.rite[this.key(c, y, '')]; big = +(R.yard === 'mound' && !this.turn(c, y, R.form, 5)); }
      return [a, big];
    }
  }
  root.FarewellCore = { Farewell, RANK, SHARE };
  if (typeof module !== 'undefined') module.exports = root.FarewellCore;
})(typeof globalThis !== 'undefined' ? globalThis : this);
