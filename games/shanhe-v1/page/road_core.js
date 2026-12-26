/* 道路和水路：哪裡有路、誰修的、現在還能不能走。逐函式對應 src/road_candidate.py，兩邊的結果必須相同。
   只讀地圖的資料，不寫回去。路有兩層：路面壞得快，路基壞得慢。全部整數，說明寫在 Python 那一份。 */
(function (root) {
  'use strict';
  const D_ = (a, b) => Math.floor(a / b), d1 = (s, i) => s.charCodeAt(i) - 35, d2 = (s, i) => d1(s, i) * 90 + d1(s, i + 1),
    isqrt = (n) => { let r = Math.floor(Math.sqrt(n)); while (r * r > n) r--; while ((r + 1) * (r + 1) <= n) r++; return r; };
  const STEP = 10, ONE = 1000000;
  //           路寬 修一公里 養一公里 路面 路基 一天走 運一噸一公里
  const KIND = [['none', '沒有路', 0, 0, 0, 1, 1, 12, 14000], ['path', '小徑', 1, 0, 0, 20, 30, 18, 9000], ['cart', '車路', 4, 400, 25, 3, 15, 22, 4600], ['great', '夯土大道', 12, 6000, 60, 8, 80, 30, 3700], ['stone', '石板路', 6, 30000, 40, 60, 600, 32, 3300], ['gravel', '碎石路', 7, 4000, 90, 6, 100, 45, 2200], ['paved', '柏油路', 9, 3000, 30, 12, 60, 500, 450], ['motor', '高速公路', 25, 30000, 120, 15, 120, 800, 300]].map(([k, n, w, b, u, t, d, v, c]) => ({ k, n, w, b, u, t, d, v, c }));
  const THICK = { 3: { n: '直道', w: 22, b: 100000, d: 1500 }, 4: { n: '厚石大道', w: 8, b: 90000, d: 1600 } };
  const RAIL = [null, { k: 'rail', n: '鐵路', b: 15000, u: 300, t: 10, v: 400, c: 180 }, { k: 'hsr', n: '高速鐵路', b: 60000, u: 500, t: 12, v: 2400, c: 180 }];
  const CANAL = { k: 'canal', n: '運河', w: 30, b: 60000, u: 3000, t: 12, v: 30, c: 600 };
  const TER = [100, 160, 320], WET = [0, 2, 6];
  const P2 = Array.from({ length: 1024 }, (_, i) => Math.floor(65536 * Math.pow(2, -i / 1024) + 0.5)), G24 = Array.from({ length: 160 }, (_, i) => Math.floor(1000 * Math.pow(2, (i - 60) / 24) + 0.5));
  const DAYS0 = 40, DAYS = [60, 120, 200, 250, 250, 1200, 9000, 15000];
  const TECH = ['wheel', 'iron', 'road', 'brick', 'rammed', 'canal', 'mill', 'rail', 'engine', 'concrete', 'hsr', 'canoe', 'sail', 'ship', 'steams', 'cont', 'horse'];
  const fade = (v, yrs, half) => { const n = D_(yrs * 1024, Math.max(1, half)); return n >= 1024 * 20 ? 0 : D_(D_(v * P2[n % 1024], 65536), 2 ** D_(n, 1024)); };
  const cmp = (a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1; return 0; };

  class Roads {
    constructor(w, way = null) {
      this.w = w; this.Y = w.Y; this.n = w.n; const P = w.D.P, H = w.H, k = w.R.k; this.E = []; this.nb = P.map(() => []); this.trunk = new Set();
      for (const t of w.D.T) if (!t.s) for (let i = 0; i + 1 < t.id.length; i++) this.trunk.add(Math.min(t.id[i], t.id[i + 1]) - 1 + ',' + (Math.max(t.id[i], t.id[i + 1]) - 1));
      this.ru = P.map((_, c) => this.rough(c)); this.wet = P.map((p) => +WET.includes(p.y));
      H.road.forEach((r, i) => {
        const a = r[0], b = r[1], cs = k[a] + k[b]; let m = 0;
        for (let j = 2; j < r.length - 3; j += 2) { const dx = D_((r[j + 2] - r[j]) * 16 * cs, 131072), dy = (r[j + 3] - r[j + 1]) * 16; m += isqrt(dx * dx + dy * dy); }
        this.E.push({ i, a, b, km: Math.max(1, D_(m * 1223 * 12, 160000)), f: TER[Math.max(this.ru[a], this.ru[b])], wet: +!!(this.wet[a] || this.wet[b]), tr: +this.trunk.has(Math.min(a, b) + ',' + Math.max(a, b)), up: 0, st: 0 }); if (way) Object.assign(this.E[i], { km: Math.max(1, way[i][0]), f: way[i][1], up: way[i][2], st: way[i][3] }); this.nb[a].push(i); this.nb[b].push(i);
      });
      const base = (c) => P[c].p || 60;
      this.order = this.E.map((e) => [-e.tr, -(base(e.a) + base(e.b)), e.i]).sort(cmp).map((x) => x[2]);
      const S = new Map(); for (const e of w.D.C) if (e[0] > 0 && e[1] > 0) S.set(Math.min(e[0], e[1]) + ',' + Math.max(e[0], e[1]), [Math.min(e[0], e[1]) - 1, Math.max(e[0], e[1]) - 1]);
      this.adj = [...S.values()].sort(cmp); this.coast = [...new Set(w.D.C.filter((e) => Math.min(e[0], e[1]) < 1).map((e) => Math.max(e[0], e[1]) - 1))].sort((a, b) => a - b);
      this.water(); this.seen(); this.run();
    }

    // ---------- 不會變的東西 ----------
    rough(c) {
      const g = this.w.R.g[c], h = []; for (let i = 0; i < 270; i += 2) h.push(d2(g, i) - 2500); let t = 0, n = 0;
      for (let r = 2; r < 7; r++) for (let q = 3; q < 11; q++) { const a = h[r * 15 + q], b = h[r * 15 + q + 1]; if (a > -3 && b > -3) { t += Math.abs(a - b); n++; } }
      const m = n ? D_(t, n) : 0; return m < 70 ? 0 : m < 230 ? 1 : 2;
    }
    far(a, b) { const s = this.w.H.site, k = this.w.R.k, [x, y] = s[a], [u, v] = s[b], dx = D_((x - u) * 16 * (k[a] + k[b]), 131072), dy = (y - v) * 16; return Math.max(1, D_(isqrt(dx * dx + dy * dy) * 1223, 16000)); }
    water() {
      this.RV = []; this.SEA = []; const seen = new Set(), co = this.coast, got = new Set();
      this.w.Z.riv.forEach((r, i) => { for (let j = 0; j + 1 < r[2].length; j++) { const a = r[2][j], b = r[2][j + 1]; if (!seen.has(a + ',' + b) && !seen.has(b + ',' + a) && this.far(a, b) < 1100) { seen.add(a + ',' + b); this.RV.push([a, b, D_(this.far(a, b) * 14, 10), i]); } } });
      for (const a of co) for (const [d, b] of co.filter((b) => b !== a).map((b) => [this.far(a, b), b]).filter((x) => x[0] < 900).sort(cmp).slice(0, 6)) { const x = Math.min(a, b), z = Math.max(a, b); if (!got.has(x + ',' + z)) { got.add(x + ',' + z); this.SEA.push([x, z, D_(d * 12, 10)]); } }
      this.SEA.sort(cmp);
    }

    // ---------- 每一段年代，各縣的條件 ----------
    seen() {
      const w = this.w, Q = this.Y.length, C = Array.from({ length: this.n }, (_, c) => c), at = (f) => this.Y.map((y) => C.map((c) => f(c, y)));
      this.look = at((c, y) => w.look(c, y)); this.own = at((c, y) => w.own(c, y)); this.has = Object.fromEntries(TECH.map((t) => [t, at((c, y) => +w.on(t, c, y))]));
      const F = w.C.F, pi = w.C.pi, gr = w.E.gr; this.folk = this.Y.map((y, q) => C.map((c) => Math.max(1, D_(D_(D_((w.D.P[c].p || 60) * pi[F[c]][q], 1000) * G24[Math.min(159, gr[c].charCodeAt(q))], 1000) * w.lift(c, y), 1000))));
      this.size = this.own.map((o) => { const m = {}; for (const g of o) m[g] = (m[g] || 0) + 1; return m; }); this.T = []; this.TQ = [];
      for (let q = 0; q < Q; q++) { let y = this.Y[q]; const e = q + 1 < Q ? this.Y[q + 1] : y + 1; while (y < e) { this.T.push(y); this.TQ.push(q); y += STEP; } }
      this.hit = new Map();
      for (let c = 0; c < this.n; c++) for (const [i, j] of w.by[c]) { const e = w.Z.ev[i]; if (w.kind[e.k] === 'plague' || this.Y[0] > e.y) continue; const b = Math.min(900, d2(e.h, j + 7)); if (b >= 30) { const k = this.tick(e.y) * 1000 + c; this.hit.set(k, Math.max(this.hit.get(k) || 0, b)); } }
    }
    tick(y) { let lo = 0, hi = this.T.length - 1; while (lo < hi) { const m = D_(lo + hi + 1, 2); if (this.T[m] <= y) lo = m; else hi = m - 1; } return lo; }
    both(t, e, q) { const h = this.has[t][q]; return h[e.a] && h[e.b]; }
    want(e, q) {
      const { a, b } = e, lo = Math.min(this.look[q][a], this.look[q][b]), g = this.own[q][a], same = g && g === this.own[q][b];
      if (lo < 0) return 0;
      if (lo >= 6 && this.both('engine', e, q)) return this.both('concrete', e, q) && (e.tr || Math.min(this.folk[q][a], this.folk[q][b]) >= 4000) ? 7 : 6;
      if (lo >= 5 && this.both('mill', e, q)) return 5;
      if (lo >= 1 && same && this.both('rammed', e, q) && (lo >= 2 || this.size[q][g] >= 12)) return e.wet && lo >= 3 && this.both('brick', e, q) ? 4 : 3;
      if (lo >= 1 && this.both('wheel', e, q)) return 2;
      return 1;
    }
    railwant(e, q) { const lo = Math.min(this.look[q][e.a], this.look[q][e.b]), p = Math.min(this.folk[q][e.a], this.folk[q][e.b]); if (lo >= 6 && this.both('hsr', e, q) && (e.tr || p >= 8000)) return 2; return +!!(lo >= 5 && this.both('rail', e, q) && (e.tr || p >= 300)); }
    spec(k, z) { return z && THICK[k] ? { ...KIND[k], ...THICK[k] } : KIND[k]; }
    build(e, k, z, old = 0, q = null) { return D_(D_(D_(this.spec(k, z).b * e.km * e.f, 100) * (1000 - D_(old * 6, 10)), 1000) * (q === null || this.both('iron', e, q) ? 100 : 160), 100); }
    /** 路撐幾年：濕的地方短。改過氣候的話，雨多就壞得快，雨少就壞得慢（w.clim 是改過的氣候，沒改就沒有） */
    life(e, h, y = null) { const v = D_(h * (e.wet ? 75 : 130), 100), K = this.w.clim; return Math.max(1, y === null || !K?.L?.length ? v : D_(v * 2000, 1000 + D_(K.edit(e.a, y)[1] + K.edit(e.b, y)[1], 2))); }

    // ---------- 一步十年 ----------
    run() {
      const m = this.E.length, z0 = () => new Array(m).fill(0), K = z0(), Zk = z0(), T = z0(), B = z0(), W = z0(), R = z0(), RT = z0(), M = z0(), bad = z0(), done = {}; this.log = this.E.map(() => []); this.S = []; this.big = []; this.CN = []; let pq = -1; const st = { K, Zk, T, B, bad, done };
      this.T.forEach((y, i) => {
        const q = this.TQ[i], L = (i + 1 < this.T.length ? this.T[i + 1] : y + 1) - y, lk = this.look[q], ow = this.own[q], fk = this.folk[q], left = [], hit = (c) => this.hit.get(i * 1000 + c) || 0;
        for (let c = 0; c < this.n; c++) { left[c] = D_(fk[c] * (ow[c] ? DAYS[Math.max(0, lk[c])] : DAYS0), 2); if (hit(c) >= 150) left[c] = D_(left[c], 2); }
        if (q !== pq) { for (const g of [...new Set(ow.filter((x) => x))].sort((a, b) => a - b)) this.grand(g, q, y, st); pq = q; }
        const wt = this.E.map((e) => this.want(e, q));
        for (const j of this.order) {
          const e = this.E[j], { a, b } = e; if (K[j] < 2) { M[j] = K[j] ? 1000 : 0; continue; }
          const need = Math.max(1, D_(this.spec(K[j], Zk[j]).u * e.km * e.f, 100)), h = D_(need, 2), x = Math.min(h, left[a]), z = Math.min(need - h, left[b]); left[a] -= x; left[b] -= z; let v = D_((x + z) * 1000, need);
          if (K[j] >= 3 && !(ow[a] && ow[a] === ow[b])) v = Math.min(v, !ow[a] || !ow[b] ? 200 : K[j] < 5 ? 300 : 1000); M[j] = v;
        }
        this.E.forEach((e, j) => {
          const { a, b } = e, k = K[j], d = Math.max(hit(a), hit(b)), rk = this.railwant(e, q), lg = this.log[j];
          if (R[j]) {
            if (ow[a] && ow[b] && Math.min(lk[a], lk[b]) >= 5) { RT[j] = Math.min(1000, RT[j] + 40 * L); RT[j] -= D_(RT[j] * d, 2000); } else RT[j] = fade(RT[j], L, RAIL[R[j]].t);
            if (RT[j] < 200) { R[j] = 0; RT[j] = 0; lg.push([y, 'norail', 0]); }
          }
          if (rk > R[j] && ow[a] && ow[b]) { R[j] = rk; RT[j] = 1000; lg.push([y, ['', 'rail', 'hsr'][rk], D_(RAIL[rk].b * e.km * e.f, 100)]); }
          if (k) {
            const p = this.spec(k, Zk[j]), v = M[j];
            T[j] = v >= 900 ? Math.min(ONE, T[j] + 30000 * L) : fade(T[j], L * (1000 - v), this.life(e, p.t, y) * 1000); B[j] = v >= 900 ? Math.min(ONE, B[j] + 3000 * L) : fade(B[j], L * (1000 - v), this.life(e, p.d, y) * 1000);
            if (k > 1) T[j] -= D_(T[j] * d, 1500);
            if (k > 1 && T[j] < 250000 && !bad[j]) { bad[j] = 1; lg.push([y, 'bad', v]); } else if (bad[j] && T[j] >= 700000) { bad[j] = 0; lg.push([y, 'back', 0]); }
            if (k > 1 && T[j] < 60000 && (B[j] < 120000 || wt[j] < 2)) { K[j] = wt[j] ? 1 : 0; T[j] = 500000; Zk[j] = 0; B[j] = 0; bad[j] = 0; W[j] = 0; lg.push([y, 'gone', 0]); return; }
          }
          if (!wt[j]) { if (K[j] === 1) K[j] = T[j] = B[j] = 0; return; }
          if (!K[j]) { K[j] = 1; T[j] = 600000; lg.push([y, 'path', 0]); }
        });
        for (const j of this.order) {
          const e = this.E[j], { a, b } = e, k = K[j]; if (wt[j] < 2 || (k >= wt[j] && T[j] >= 500000)) continue;
          const up = Math.max(wt[j], k), z = up === k ? Zk[j] : 0, t0 = D_(T[j], 1000), b0 = D_(B[j], 1000), cost = Math.max(1, up > k ? this.build(e, up, z, b0, q) : D_(D_(D_(this.build(e, k, z, 0, q) * (1000 - t0), 1000) * (1000 - D_(b0 * 8, 10)), 1000) * 35, 100)), x = Math.min(left[a], cost), v = Math.min(left[b], cost);
          left[a] -= x; left[b] -= v; W[j] += (x + v) * L; if (W[j] < cost) continue; W[j] = 0; T[j] = ONE; const was = bad[j]; bad[j] = 0;
          if (up > k) { K[j] = up; Zk[j] = z; B[j] = ONE; this.log[j].push([y, KIND[up].k, cost]); } else { B[j] = Math.min(ONE, B[j] + 400000); if (was) this.log[j].push([y, 'back', cost]); }
        }
        this.ditch(i, y, L, q); this.S.push([K.slice(), Zk.slice(), T.map((x) => D_(x, 1000)), B.map((x) => D_(x, 1000)), M.slice(), R.slice(), RT.slice()]);
      });
    }
    realm(g, q) { const o = []; this.own[q].forEach((x, c) => x === g && o.push(c)); return o; }
    reach(g, q, src) {
      const ow = this.own[q], D = new Map([[src, 0]]), V = new Set(), fr = new Map(), todo = new Set([src]);
      while (todo.size) {
        let c = -1; for (const x of todo) if (c < 0 || D.get(x) < D.get(c) || (D.get(x) === D.get(c) && x < c)) c = x; todo.delete(c); V.add(c);
        for (const i of this.nb[c]) { const e = this.E[i], o = e.a + e.b - c; if (ow[o] !== g || V.has(o)) continue; const d = D.get(c) + D_(e.km * e.f, 100); if (!D.has(o) || d < D.get(o)) { D.set(o, d); fr.set(o, i); todo.add(o); } }
      }
      return [D, fr];
    }
    path(fr, src, c) { const o = []; while (c !== src) { const i = fr.get(c); o.push(i); c = this.E[i].a + this.E[i].b - c; } return o.reverse(); }
    grand(g, q, y, { K, Zk, T, B, bad, done }) {
      const E = this.E, cap = this.w.H.pol[g].cap - 1, ow = this.own[q]; if (ow[cap] !== g || this.look[q][cap] < 1 || this.look[q][cap] > 4 || this.has.engine[q][cap]) return; const l = this.realm(g, q); if (l.length < 12) return;
      const men = l.reduce((a, c) => a + this.folk[q][c], 0) * 500, [D, fr] = this.reach(g, q, cap), edge = new Set(); for (const [a, b] of this.adj) { if (ow[a] === g && ow[b] !== g) edge.add(a); if (ow[b] === g && ow[a] !== g) edge.add(b); }
      const since = (k) => y - (done[k] ?? -9999), yr = (cost) => Math.max(2, Math.ceil(cost / (men * 6)));
      if (this.has.rammed[q][cap] && since('r' + g) >= 400) {
        for (const [, c] of [...D].filter(([c]) => edge.has(c) && c !== cap).map(([c, d]) => [d, c]).sort((a, b) => cmp(b, a)).slice(0, 12)) {
          const p = this.path(fr, cap, c); let cost = 0; for (const i of p) cost += this.build(E[i], this.fine(E[i], q), 1, D_(B[i], 1000), q); if (p.length < 3 || cost > men * 60) continue;
          const yrs = yr(cost); done['r' + g] = y; this.big.push({ y, g, k: 'thick', p, a: cap, b: c, cost, yrs, men: D_(cost, yrs * 300), km: p.reduce((a, i) => a + E[i].km, 0) });
          for (const i of p) { K[i] = Math.max(K[i], this.fine(E[i], q)); Zk[i] = 1; T[i] = B[i] = ONE; bad[i] = 0; this.log[i].push([y, 'thick', this.build(E[i], K[i], 1, 0, q)]); } break;
        }
      }
      if (this.has.canal[q][cap] && l.length >= 16 && since('c' + g) >= 400 && !this.CN.some((c) => c.g === g && c.t >= 200)) {
        const wet = this.basin(q, g), home = wet.has(cap) ? wet.get(cap) : -1, pop = new Map(); for (const c of l) if (wet.has(c) && wet.get(c) !== home) pop.set(wet.get(c), (pop.get(wet.get(c)) || 0) + this.folk[q][c]);
        if (pop.size) {
          const t = [...pop].map(([k, v]) => [-v, k]).sort(cmp)[0][1];
          for (const [, c] of [...D].filter(([c]) => wet.has(c) && wet.get(c) === t).map(([c, d]) => [d, c]).sort(cmp).slice(0, 3)) {
            let r = []; for (const i of this.path(fr, cap, c).reverse()) { r.push(i); if (home >= 0 && (wet.get(E[i].a) === home || wet.get(E[i].b) === home)) break; } r = r.reverse();
            const cost = r.reduce((a, i) => a + D_(CANAL.b * E[i].km * E[i].f, 100), 0), km = r.reduce((a, i) => a + E[i].km, 0); if (!r.length || r.some((i) => E[i].f > 160) || cost > men * 60 || km > 1800) continue;
            const yrs = yr(cost); done['c' + g] = y; this.CN.push({ g, y, p: r, t: 1000, end: 0, km, cost, u: r.reduce((a, i) => a + CANAL.u * E[i].km, 0), h: [[y, 1000]] }); this.big.push({ y, g, k: 'canal', p: r, a: cap, b: c, cost, yrs, men: D_(cost, yrs * 300), km }); for (const i of r) this.log[i].push([y, 'canal', cost]); break;
          }
        }
      }
    }
    fine(e, q) { return e.wet && this.both('brick', e, q) ? 4 : 3; }
    basin(q, g) {
      const o = new Map(); for (const [a, b] of this.RV) { if (this.own[q][a] !== g || this.own[q][b] !== g) continue; if (!o.has(a)) o.set(a, a); if (!o.has(b)) o.set(b, b); const x = o.get(a), z = o.get(b); if (x !== z) for (const c of o.keys()) if (o.get(c) === Math.max(x, z)) o.set(c, Math.min(x, z)); } return o;
    }
    ditch(i, y, L, q) {
      for (const c of this.CN) {
        if (c.end) continue; const gs = new Set(); for (const j of c.p) { gs.add(this.own[q][this.E[j].a]); gs.add(this.own[q][this.E[j].b]); } const g = gs.size === 1 ? [...gs][0] : 0; let s = 0; if (g) this.own[q].forEach((x, k) => { if (x === g) s += this.folk[q][k]; });
        c.t = g && s * 500 >= c.u ? Math.min(1000, c.t + 30 * L) : fade(c.t, L, CANAL.t); if (g) c.g = g; if (c.t !== c.h[c.h.length - 1][1]) c.h.push([y, c.t]); if (c.t < 100) { c.end = y; for (const j of c.p) this.log[j].push([y, 'silt', 0]); }
      }
    }

    // ---------- 問 ----------
    at(j, y) {
      const [K, Z, T, B, M, R, RT] = this.S[this.tick(y)].map((x) => x[j]), e = this.E[j], p = this.spec(K, Z);
      return { i: j, a: e.a, b: e.b, km: e.km, k: K, z: Z, t: T, d: B, m: M, r: R, rt: RT, w: p.w, st: this.state(K, T, B), need: D_(p.u * e.km * e.f, 100), cn: this.canal(j, y), po: +!!(K >= 3 && T >= 400 && this.both('road', e, this.w.q(y))) };
    }
    state(k, t, b) { return !k ? 0 : k === 1 ? 4 : t >= 700 ? 3 : t >= 400 ? 2 : t >= 150 ? 1 : b < 200 ? 0 : -1; }
    canal(j, y) { let o = 0; for (const c of this.CN) if (y >= c.y && c.p.includes(j)) { let v = 0; for (const [a, t] of c.h) if (a <= y) v = t; o = Math.max(o, v); } return o; }
    speed(r) { const b = KIND[r.k ? 1 : 0].v, f = KIND[r.k].v, t = r.k > 1 ? r.t : 1000; return b + D_((f - b) * Math.min(1000, D_(t * 5, 4)), 1000); }
    fee(r) { const b = KIND[r.k ? 1 : 0].c, f = KIND[r.k].c, t = r.k > 1 ? r.t : 1000; return b - D_((b - f) * Math.min(1000, D_(t * 5, 4)), 1000); }
    county(c, y) { const l = this.nb[c].map((j) => this.at(j, y)), q = this.w.q(y), n = D_(l.reduce((a, r) => a + (r.k > 1 ? r.need : 0), 0), 2), men = this.folk[q][c] * 500; return { l, need: n, men, per: D_(n * 1000, Math.max(1, men)), days: this.own[q][c] ? DAYS[Math.max(0, this.look[q][c])] : DAYS0 }; }
    legs(y) {
      const q = this.w.q(y), H = this.has, o = [], rd = new Set(), two = (a, b, k, d, v, f, i) => { o.push([a, b, k, d, v, f, i]); o.push([b, a, k, d, v, f, i]); };
      this.E.forEach((e, j) => { const r = this.at(j, y); rd.add(Math.min(e.a, e.b) + ',' + Math.max(e.a, e.b)); two(e.a, e.b, 'road', e.km, this.speed(r), this.fee(r), j); if (r.r) two(e.a, e.b, 'rail', e.km, RAIL[r.r].v, RAIL[r.r].c, j); if (r.cn >= 200) two(e.a, e.b, 'canal', e.km, CANAL.v, CANAL.c, j); });
      for (const [a, b] of this.adj) if (!rd.has(a + ',' + b)) two(a, b, 'wild', D_(this.far(a, b) * 15, 10), KIND[0].v, KIND[0].c, -1);
      for (const [a, b, d, i] of this.RV) { if (!H.canoe[q][a] || !H.canoe[q][b]) continue; const st = H.steams[q][a] && H.steams[q][b], sl = H.sail[q][a] && H.sail[q][b]; o.push([b, a, 'river', d, st ? 200 : 55, st ? 110 : sl ? 360 : 700, i]); o.push([a, b, 'river', d, st ? 150 : 18, st ? 140 : sl ? 720 : 1600, i]); }
      for (const [a, b, d] of this.SEA) { const x = (t) => H[t][q][a] && H[t][q][b]; if (!(x('ship') || (x('sail') && d <= 400))) continue; const [v, f] = x('cont') ? [700, 8] : x('steams') ? [350, 30] : x('ship') ? [120, 60] : [70, 90]; two(a, b, 'sea', d, v, f, -1); }
      return o;
    }
    trip(a, b, y, by = 'fee', only = null) {
      const G = new Map(); for (const l of this.legs(y)) { if (only && !only.includes(l[2])) continue; if (!G.has(l[0])) G.set(l[0], []); G.get(l[0]).push(l); }
      const cost = by === 'fee' ? (l) => l[3] * l[5] + 20000 : (l) => D_(l[3] * 1000, l[4]) + 50, D = new Map([[a, 0]]), fr = new Map(), V = new Set(), todo = new Set([a]);
      while (todo.size) { let c = -1; for (const x of todo) if (c < 0 || D.get(x) < D.get(c) || (D.get(x) === D.get(c) && x < c)) c = x; todo.delete(c); if (c === b) break; V.add(c); for (const l of G.get(c) || []) { const d = D.get(c) + cost(l); if (!V.has(l[1]) && (!D.has(l[1]) || d < D.get(l[1]))) { D.set(l[1], d); fr.set(l[1], l); todo.add(l[1]); } } }
      if (!D.has(b)) return null; const o = []; let c = b; while (c !== a) { o.push(fr.get(c)); c = fr.get(c)[0]; } o.reverse(); return { l: o, km: o.reduce((s, l) => s + l[3], 0), day: o.reduce((s, l) => s + D_(l[3] * 100, l[4]), 0), fee: o.reduce((s, l) => s + l[3] * l[5], 0) };
    }
    /** 從 a 出去，到每一縣要多少：[公里, 百分之幾天, 每噸公克]。到不了是 null */
    spread(a, y, by = 'day') {
      const G = Array.from({ length: this.n }, () => []); for (const l of this.legs(y)) G[l[0]].push(l);
      const cost = by === 'fee' ? (l) => l[3] * l[5] + 20000 : (l) => D_(l[3] * 1000, l[4]) + 50, D = new Map([[a, 0]]), o = new Array(this.n).fill(null), V = new Set(), todo = new Set([a]); o[a] = [0, 0, 0];
      while (todo.size) { let c = -1; for (const x of todo) if (c < 0 || D.get(x) < D.get(c) || (D.get(x) === D.get(c) && x < c)) c = x; todo.delete(c); V.add(c); for (const l of G[c]) { const d = D.get(c) + cost(l), b = l[1]; if (!V.has(b) && (!D.has(b) || d < D.get(b))) { D.set(b, d); o[b] = [o[c][0] + l[3], o[c][1] + D_(l[3] * 100, l[4]), o[c][2] + l[3] * l[5]]; todo.add(b); } } }
      return o;
    }
    plan(j, y, k, z, keep, men) {
      const e = this.E[j], c = this.build(e, k, z, 0, this.w.q(y)), p = this.spec(k, z), o = [[0, 1000, 1000]]; let n = 0, t = 1000, b = 1000;
      for (const w of [10, 40, 50, 100, 300, 500, 1000]) { n += w; if (keep < 900) [t, b] = ['t', 'd'].map((x) => D_(fade(ONE, n * (1000 - keep), this.life(e, p[x]) * 1000), 1000)); o.push([n, t, b]); }
      return { cost: c, up: D_(p.u * e.km * e.f, 100), yrs: Math.ceil(c / Math.max(1, men * 300)), life: o, km: e.km, f: e.f, w: p.w, v: p.v, c: p.c };
    }
  }
  root.RoadCore = { Roads, KIND, THICK, RAIL, CANAL, TER, DAYS, DAYS0, fade };
  if (typeof module !== 'undefined') module.exports = root.RoadCore;
})(typeof globalThis !== 'undefined' ? globalThis : this);
