/* 接點：地圖上的一縣、一年，對住在那裡的人是什麼樣的處境。逐函式對應 src/world_candidate.py，兩邊的結果必須相同。
   只讀地圖的資料，不寫回去，也不抽新的災。時代只看當地會什麼，不看公元幾年。說明寫在 Python 那一份。 */
(function (root) {
  'use strict';
  const ERAS = ['stone', 'iron', 'song', 'clean', 'now'],
    SOC = ['forage', 'tribe', 'farm', 'herd', 'town'],
    Y0 = -4000,
    Y1 = 2990;
  const CROP = { cold: 1, drought: 1, locust: 1, flood: 0, erupt: 0, storm: 0 };
  const SEAS = { flood: [1, 2], storm: [1, 2], drought: [0], locust: [1], cold: [1], fire: [0, 3] };
  const FELT = 'farm ditch plough pot bronze write iron ironpl canal brick weave cotton silk paper print porcelain tile wheelw chain champa newcrop road ride ship powder gun exam school spinw match inoc vacc steam mill rail telegraph sewer germ sew photo phone bulb electric bike engine film radio fert tract plane antib fridge tv polio pill pubsch computer cont ac pc web cellp smartp solar llm eco'.split(' ');
  const WALL = 'pali moatw rammed bast barb defend brickw hollow starf fortc wire shelt samx xbow treb gun'.split(' ');
  const OWN = ['上渡城', '下渡莊']; // 示範河谷兩岸，和地圖上標的名字一樣
  const WARE = ['城', '莊', '村', '寮', '營', '地'];
  const CLS = { lord: 40, owner: 520, tenant: 360, bond: 80, official: 40, merchant: 160, artisan: 340, labor: 380, chief: 40, common: 860, hand: 180, head: 40, low: 100 };
  const D = (a, b) => Math.floor(a / b),
    d1 = (s, i) => s.charCodeAt(i) - 35,
    d2 = (s, i) => d1(s, i) * 90 + d1(s, i + 1),
    own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);

  // SHA-256，只取前四個位元組當亂數。同一個輸入，Python 和這裡得到同一個數
  const KK = [], HH = [];
  for (let n = 2; KK.length < 64; n++) {
    let p = true;
    for (let i = 2; i * i <= n; i++) if (n % i === 0) { p = false; break; }
    if (!p) continue;
    const f = (x) => ((x - Math.floor(x)) * 4294967296) | 0;
    if (HH.length < 8) HH.push(f(Math.sqrt(n)));
    KK.push(f(Math.cbrt(n)));
  }
  function sha(t) {
    const m = new TextEncoder().encode(t), l = (((m.length + 8) >> 6) + 1) * 16, w = new Int32Array(l), h = Int32Array.from(HH), W = new Int32Array(64), r = (x, n) => (x >>> n) | (x << (32 - n));
    m.forEach((b, i) => (w[i >> 2] |= b << (24 - (i % 4) * 8)));
    w[m.length >> 2] |= 128 << (24 - (m.length % 4) * 8);
    w[l - 1] = m.length * 8;
    for (let o = 0; o < l; o += 16) {
      let [a, b, c, d, e, f, g, k] = h;
      for (let i = 0; i < 64; i++) {
        if (i < 16) W[i] = w[o + i];
        else { const x = W[i - 15], y = W[i - 2]; W[i] = (W[i - 16] + (r(x, 7) ^ r(x, 18) ^ (x >>> 3)) + W[i - 7] + (r(y, 17) ^ r(y, 19) ^ (y >>> 10))) | 0; }
        const t1 = (k + (r(e, 6) ^ r(e, 11) ^ r(e, 25)) + ((e & f) ^ (~e & g)) + KK[i] + W[i]) | 0, t2 = ((r(a, 2) ^ r(a, 13) ^ r(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) | 0;
        k = g; g = f; f = e; e = (d + t1) | 0; d = c; c = b; b = a; a = (t1 + t2) | 0;
      }
      [a, b, c, d, e, f, g, k].forEach((v, i) => (h[i] = (h[i] + v) | 0));
    }
    return h;
  }
  const h32 = (...p) => sha(p.join('|'))[0] >>> 0,
    hex = (t) => [...sha(t)].map((x) => (x >>> 0).toString(16).padStart(8, '0')).join('');
  const last = (a, y, i = 0) => { let o = null; for (const v of a) { if (v[i] > y) break; o = v; } return o; };
  const pickw = (w, r) => { let n = r % Object.values(w).reduce((a, b) => a + b, 0); for (const k in w) { n -= w[k]; if (n < 0) return k; } };

  class World {
    // get(檔名) 回傳那一份資料；keys、names 是科技樹的代號和名稱
    constructor(get, keys, names) {
      [this.D, this.H, this.Z, this.N, this.C, this.M, this.U, this.E, this.L, this.R] = ['world.json', 'history.json', 'disaster.json', 'tech.json', 'culture.json', 'marks.json', 'turn.json', 'econ.json', 'lore.json', 'relief.json'].map(get);
      this.n = this.D.P.length; this.Y = this.H.Y; this.kind = this.Z.kind.map((k) => k[0]); this.st = new Map();
      this.K = Object.fromEntries(keys.map((k, i) => [k, i])); this.nm = names; this.by = this.D.P.map(() => []);
      this.Z.ev.forEach((e, i) => { for (let j = 0; j < e.h.length; j += 10) this.by[d2(e.h, j)].push([i, j]); });
      this.lost = new Map();
      for (const l of this.H.loss) for (const t of l.t) for (let i = 0; i < l.c.length; i += 3) { const k = t + ',' + l.c[i]; if (!this.lost.has(k)) this.lost.set(k, []); this.lost.get(k).push([l.c[i + 1], l.c[i + 2]]); }
      this.go = new Map(); const a = this.Z.mv;
      for (let i = 0; i < a.length; i += 10) { const k = d2(a, i + 2) + ',' + d2(a, i + 8), v = [d2(a, i + 6), -d2(a, i + 4)], o = this.go.get(k); if (!o || v[0] > o[0] || (v[0] === o[0] && v[1] > o[1])) this.go.set(k, v); }
    }
    q(y) { let i = 0; while (i + 1 < this.Y.length && this.Y[i + 1] <= y) i++; return i; }
    used(t, c, y) { return y >= this.H.U[t][c] && !(this.lost.get(t + ',' + c) || []).some(([a, b]) => a <= y && y < b); }
    look(c, y) { const u = (t) => this.used(t, c, y); return u(15) ? 7 : u(12) && u(11) ? 6 : u(9) ? 5 : u(7) && u(8) ? 4 : u(6) && u(5) ? 3 : u(3) && (u(5) || u(4)) ? 2 : u(1) ? 1 : u(0) ? 0 : -1; }
    steps(k, c) { const id = k + ',' + c; let z = this.st.get(id); if (!z) { const t = this.N.ev[this.K[k]][c]; z = []; for (let i = 0; i < t.length;) { const b = d1(t, i + 3); z.push([d2(t, i) - 4000, d1(t, i + 2), b]); i += b === 5 || b === 6 ? 6 : 4; } this.st.set(id, z); } return z; }
    on(k, c, y) { const e = last(this.steps(k, c), y); return !!e && e[1] >= 3 && e[1] <= 5; }
    own(c, y) { const o = this.H.own[c], q = this.q(y); let w = 0; for (let j = 0; j < o.length; j += 2) { if (o[j] > q) break; w = o[j + 1]; } return w; }
    rname(r, y) { if (!r) return ''; for (const [a, b] of [...this.H.pol[r].n].reverse()) if (y >= a) return b; return ''; }
    era(c, y) { return this.on('antib', c, y) && this.used(13, c, y) ? 'now' : this.on('germ', c, y) ? 'clean' : this.used(6, c, y) ? 'song' : this.used(3, c, y) || (this.used(1, c, y) && this.own(c, y)) ? 'iron' : 'stone'; }
    ways(c, y) {
      const p = this.D.P[c], k = this.look(c, y), e = this.era(c, y), g = this.own(c, y), hm = Math.floor(p.h * 1000 + 0.5); if (k < 0) return { forage: 1000 };
      const w = {}; w.herd = e === 'stone' ? 0 : p.y === 3 ? 620 : p.y === 4 || p.y === 5 ? 90 : 0; w.town = e === 'stone' ? 0 : [0, 15, 50, 110, 150, 330, 600, 640][k];
      w.tribe = !g ? (k <= 2 ? 520 : 120) : D([2, 4, 6].includes(p.y) || hm >= 600 ? 90 : 15, k >= 5 ? 3 : 1); w.forage = k <= 1 ? 60 : k <= 4 ? 20 : 2; if (e === 'clean' || e === 'now') w.herd = D(w.herd, 2);
      w.farm = Math.max(80, 1000 - (w.herd + w.town + w.tribe + w.forage)); return Object.fromEntries(SOC.filter((x) => w[x]).map((x) => [x, w[x]]));
    }
    born(c, y, seed, cls) { const e = this.era(c, y), w = Object.fromEntries(Object.entries(this.ways(c, y)).filter(([k]) => e in cls[k])), so = pickw(w, h32(seed, 'way')); return { so, era: e, cls: pickw(Object.fromEntries(Object.keys(cls[so][e]).map((k) => [k, CLS[k]])), h32(seed, 'cls')) }; }
    coast(c, side) { return +this.near(c, side).some((m) => m < -3); }
    seat(c, y) { const g = this.own(c, y), a = this.M.mb[c], q = this.q(y); let tb = -1; for (let j = 0; j < a.length; j += 2) { if (a[j] > q) break; tb = a[j + 1]; } return { c, y, q, look: this.look(c, y), era: this.era(c, y), ways: this.ways(c, y), own: g, realm: this.rname(g, y), tribe: tb, form: this.form(c, y), name: this.place(c, y), geo: +!!this.R }; }
    place(c, y) { const n = last(this.L.pn[c], y, 1), m = last(this.M.pm[c], y, 1); return n ? n[2] : m && m[2] ? m[2] : this.D.P[c].n; }

    // ---------- 這一年發生了什麼 ----------
    hits(c, y) {
      const o = [];
      for (const [i, j] of this.by[c]) {
        const e = this.Z.ev[i]; if (e.y !== y) continue; const h = e.h, k = this.kind[e.k], v = d2(h, j + 2), d = v < 4000 ? v : 4000 + (v - 4000) * 10, f = d1(h, j + 4) * 4, b = k === 'plague' ? 0 : d2(h, j + 7); if (d < 3 && f < 4 && b < 3) continue;
        const se = SEAS[k] || [0, 1, 2, 3], t = this.go.get(c + ',' + i); o.push({ i, k, d: Math.min(d, 60000), f, b: Math.min(b, 900), q: k === 'plague' ? Math.min(3, D(D(d1(h, j + 8) * 12, 10), 3)) : se[h32('q', i) % se.length], to: t ? -t[1] : -1 });
      }
      return o.sort((a, b) => a.q - b.q || a.i - b.i);
    }
    /** 改過氣候以後，養得活的人是平常的千分之幾。沒改過就是 1000 */
    lift(c, y) { return this.Z.cl ? (root.ClimateCore || require('./climate_core.js')).lift(this.Z.cl[c], y) : 1000; }
    luck(c, y) {
      let r = -1;
      for (const [i, j] of this.by[c]) { const e = this.Z.ev[i], k = this.kind[e.k]; if (!own(CROP, k) || y < e.y || y >= e.y + (CROP[k] ? Math.max(1, Math.min(6, e.s)) : 1)) continue; const d = d2(e.h, j + 2), t = d1(e.h, j + 9) * 10, l = d >= 200 || t >= 400 ? 0 : d >= 20 || t >= 100 ? 1 : -1; if (l >= 0) r = r < 0 ? l : Math.min(r, l); }
      return r;
    }
    news(c, y) {
      const o = [], q = this.q(y), g = this.own(c, y);
      if (this.Y[q] === y && q) {
        const a = this.own(c, this.Y[q - 1]); if (a !== g) o.push({ k: 'realm', i: `R-${c}-${q}`, a: this.rname(a, y - 1), b: this.rname(g, y) });
        const l = this.C.L[c]; let now = -1, was = -1; for (let j = 0; j < l.length; j += 2) { if (l[j] < q) was = l[j + 1]; if (l[j] <= q) now = l[j + 1]; } if (was >= 0 && now !== was) o.push({ k: 'lang', i: `L-${c}-${q}`, a: this.lname(was), b: this.lname(now) });
      }
      this.Z.st.forEach((d, i) => { if (d[0] !== g || !g) return; if (d[3] === y && ![8, 9].includes(d[4])) o.push({ k: 'fall', i: `S-${i}`, a: this.rname(g, y), b: d[4] < 3 ? ['old', 'dis', 'poor'][d[4]] : 'old' }); else if (d[2] === y && d[1] > 1) o.push({ k: 'rise', i: `S-${i}n`, a: this.rname(g, y), b: '' }); });
      for (const v of this.U.log[c]) if (v[0] === y && ['begin', 'done'].includes(this.U.kind[v[1]])) o.push({ k: 'script', i: `W-${c}-${y}`, a: v[2] < 0 || v[2] === v[3] ? '' : String(v[2]), b: String(v[3]) });
      for (const v of this.L.pn[c]) if (v[1] === y) o.push({ k: 'place', i: `N-${c}-${y}`, a: this.place(c, y - 1), b: v[2] });
      for (const v of this.E.mo[c]) if (v[0] === y && v[1]) o.push({ k: 'coin', i: `M-${c}-${y}`, a: '', b: this.coin(v[1]) });
      for (const v of this.C.mv[c]) if (v[1] === y && v[2] === 0 && v[7] >= 30) { const r = this.C.mr[v[6]]; o.push({ k: 'come', i: `V-${c}-${y}`, a: 'via' in r ? this.D.P[r.via].n : '', b: String(v[7]) }); }
      let n = 0;
      for (const k of FELT) { if (n === 2 || !own(this.K, k)) continue; const z = this.steps(k, c); for (let j = 0; j < z.length; j++) { const e = z[j]; if (e[0] > y) break; if (e[0] !== y || y <= Y0) continue; const a = j ? z[j - 1][1] : 0, up = e[1] >= 3 && e[1] <= 5 && !(a >= 3 && a <= 5), dn = a >= 3 && a <= 5 && e[1] >= 6 && e[2] !== 13; if (up || dn) { o.push({ k: up ? 'tech' : 'lost', i: `K-${k}-${c}-${y}`, a: this.nm[k], b: '' }); n++; break; } } }
      return o.slice(0, 3);
    }
    lname(i) { const l = this.C.lang[i]; return this.D.P[l.c].n + (l.f < 1 ? '話' : '語'); }
    coin(k) { const h = k.split('@')[0], g = this.E.good; return { 紙: '紙鈔', 數: '數字錢' }[h] || (own(g, h) && !k.includes('@') ? g[h][0] : h + (k.includes('@') ? '錢' : '')); }
    facts(c, y) { return { y, c, era: this.era(c, y), luck: this.luck(c, y), hits: this.hits(c, y), news: this.news(c, y) }; }

    // ---------- 一國 ----------
    lands(r, y) { const o = []; for (let c = 0; c < this.n; c++) if (this.own(c, y) === r) o.push(c); return o; }
    form(c, y) {
      const g = this.own(c, y), k = this.look(c, y), herd = this.D.P[c].y === 3; if (!g) return k < 0 ? 'band' : herd && this.era(c, y) !== 'stone' ? 'nomad' : 'tribe'; const cap = this.H.pol[g].cap - 1;
      if (this.used(11, cap, y) && this.used(9, cap, y)) return 'nation'; if (this.D.P[cap].y === 3) return 'nomad'; const n = this.lands(g, y).length; return n <= 3 ? 'city' : this.used(6, cap, y) && n >= 8 ? 'dynasty' : 'kingdom';
    }
    realmFacts(c, y) {
      const g = this.own(c, y), l = g ? this.lands(g, y) : [c]; let w = 0, d = 0, t = 0, big = [0, -1, '']; for (const x of l) w += this.weight(x);
      for (const x of l) { const u = this.weight(x); for (const h of this.hits(x, y)) { d += h.d * u; const b = [h.d * u, h.i, h.k]; if (b[0] > big[0] || (b[0] === big[0] && (b[1] > big[1] || (b[1] === big[1] && b[2] > big[2])))) big = b; } t += ({ 0: 60, 1: 25 }[this.luck(x, y)] || 0) * u; }
      return { y, food: Math.min(60, D(t, w)), ppl: Math.min(300, D(D(d, w), 100)), i: big[1], k: big[2], n: l.length };
    }
    weight(c) { return Math.max(1, this.D.P[c].p || 60); }

    // ---------- 地勢 ----------
    near(c, side) { const g = this.R.g[c], w = D(side * 9, D(18553249 * this.R.k[c], 65536)) + 1, v = D(side * 6, 18553249) + 1, o = []; for (let i = Math.max(0, 4 - v); i <= Math.min(8, 4 + v); i++) for (let j = Math.max(0, 7 - w); j <= Math.min(14, 7 + w); j++) o.push(d2(g, (i * 15 + j) * 2) - 2500); return o; }
    /** 給地塊和城牆用的一串：面貌|這個面貌過了千分之幾|有沒有國家|是不是都城|十六樣城防和兵器會不會 */
    guard(c, y) {
      const q = this.q(y), k = this.look(c, this.Y[q]), g = this.own(c, y); let a = q, b = q; while (a > 0 && this.look(c, this.Y[a - 1]) === k) a--; while (b + 1 < this.Y.length && this.look(c, this.Y[b + 1]) === k) b++;
      return [k, k < 0 ? 0 : D((2 * (q - a) + 1) * 500, b - a + 1), +!!g, +!!(g && this.H.pol[g].cap === c + 1), WALL.map((t) => +this.on(t, c, y)).join('')].join('|');
    }
    geo(c, y) { const n = [...this.place(c, y)].slice(0, 4).join(''); return String(this.R.k[c]).padStart(5, '0') + this.R.g[c] + WARE.map((w, i) => (c === this.D.vp - 1 && i < 2 ? OWN[i] : n + w)).join(','); }
  }

  // ---------- 收據 ----------
  const KIND = ['life', 'tile', 'polity', 'valley'], int = Number.isInteger, str = (x) => typeof x === 'string';
  const canon = (x) => (Array.isArray(x) ? '[' + x.map(canon).join(',') + ']' : x && typeof x === 'object' ? '{' + Object.keys(x).sort().map((k) => JSON.stringify(k) + ':' + canon(x[k])).join(',') + '}' : JSON.stringify(x));
  class Conflict extends Error { constructor(c) { super(c); this.code = c; } }
  const KEYS = ['id', 'k', 'c', 'y0', 'y1', 'who', 'sx', 'rev', 'end', 'tx'];
  class Book {
    constructor(rows = []) { this.r = []; for (const x of rows) this.add(x); }
    add(x) {
      const ok = x && typeof x === 'object' && Object.keys(x).length === KEYS.length && KEYS.every((k) => own(x, k)) && KIND.includes(x.k) && ['c', 'y0', 'y1', 'rev', 'end'].every((k) => int(x[k])) && ['id', 'who', 'sx', 'tx'].every((k) => str(x[k])) && x.y0 <= x.y1 && x.c >= 0 && x.c < 573 && x.id.length > 0 && [...x.id].length <= 60 && [...x.who].length <= 12 && [...x.tx].length <= 200 && [0, 1].includes(x.end) && x.rev >= 0; if (!ok) throw new Conflict('BAD_ARGS');
      const i = this.r.findIndex((o) => o.id === x.id); if (i < 0) { this.r.push({ ...x }); return 1; } const o = this.r[i]; if (canon(o) === canon(x)) return 0; if (o.end || x.rev <= o.rev || x.y0 !== o.y0 || x.y1 < o.y1 || x.k !== o.k) throw new Conflict('CONFLICT'); this.r[i] = { ...x }; return 1;
    }
  }
  root.Join = { World, Book, Conflict, ERAS, SOC, Y0, Y1, WARE, canon, hex, h32, pickw };
  if (typeof module !== 'undefined') module.exports = root.Join;
})(typeof globalThis !== 'undefined' ? globalThis : this);
