/* 氣候：每一縣每個月多熱、下多少雨；七千年冷暖怎麼變；改了以後收成、天災和路會差多少。
   和 src/climate_candidate.py 逐函式相同，說明寫在那一份。溫度是十分之一度，雨是毫米，倍數是千分比。 */
(function (root) {
'use strict';
const D = (a, b) => Math.floor(a / b), clamp = (x, a, b) => Math.max(a, Math.min(b, x)), isqrt = n => { let r = Math.floor(Math.sqrt(n)); while (r * r > n) r--; while ((r + 1) * (r + 1) <= n) r++; return r; };
const MON = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31], DAY0 = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334, 365], Y0 = -4000, Y1 = 3000;
const GDD = [[800, 0], [1600, 230], [2400, 430], [3400, 640], [4500, 840], [5500, 1000], [6500, 1140], [7500, 1220], [9000, 1240], [11000, 1170]];
const WAT = [[0, 0], [200, 130], [350, 350], [500, 590], [650, 790], [800, 930], [1000, 1000]], GRA = [[0, 0], [100, 20], [250, 70], [400, 130], [700, 180], [1500, 200]];
const P = { HOT: 300, HEAT: 6, SOIL: 90, RUN: 850, DOWN: 5, UP: 14, WONT: 8, LOW: 150, TOP: 2500, DRY: 3500, COLD: 5, ICE: -50, ICES: -15, SNOW: 5, MELT: 30 }, LIM = { t: [-100, 100], p: [-900, 2000] };
const two = (s, i) => (s.charCodeAt(2 * i) - 35) * 90 + s.charCodeAt(2 * i + 1) - 35, int = Number.isInteger;
function tab(t, x) { if (x <= t[0][0]) return t[0][1]; for (let i = 0; i + 1 < t.length; i++) if (x < t[i + 1][0]) return t[i][1] + D((t[i + 1][1] - t[i][1]) * (x - t[i][0]), t[i + 1][0] - t[i][0]); return t[t.length - 1][1]; }
const h32 = (x, y, k) => { let h = (Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(k, 2246822519 | 0)) >>> 0; h = Math.imul(h ^ (h >>> 13), 1274126177) >>> 0; return (h ^ (h >>> 16)) >>> 0; };
function check(L, n) {
  if (!Array.isArray(L) || L.length > 60) throw new Error('改法太多');
  return L.map(e => { const { a, b, t = 0, p = 0, w = ['all'] } = e; if (![a, b, t, p].every(int) || !(Y0 <= a && a < b && b <= Y1) || t < LIM.t[0] || t > LIM.t[1] || p < LIM.p[0] || p > LIM.p[1]) throw new Error('年份或度數超出範圍');
    const k = Array.isArray(w) && w[0]; if (!['all', 'lat', 'at', 'c'].includes(k) || !w.slice(1).every(int) || w.length !== { all: 1, lat: 3, at: 3, c: w.length }[k] || k === 'c' && !(w.length >= 2 && w.length <= 80)) throw new Error('範圍不對');
    if (k === 'lat' && !(-900 <= w[1] && w[1] < w[2] && w[2] <= 900) || k === 'at' && !(w[1] >= 0 && w[1] < n && w[2] >= 50 && w[2] <= 4000) || k === 'c' && !w.slice(1).every(c => c >= 0 && c < n)) throw new Error('範圍不對'); return { a, b, t, p, w: [...w] }; });
}
class Climate {
  constructor(J, pt, river = [], L = null, chill = []) {
    this.J = J; this.pt = pt; const n = this.n = J.t.length, r = new Set(river), un = (q, o) => Array.from({ length: 12 }, (_, m) => two(q, m) - o); this.T = J.t.map(q => un(q, 500)); this.R = J.p.map(q => un(q, 0)); this.F = J.f.map(q => un(q, 0)); this.irr = Array.from({ length: n }, (_, c) => r.has(c) ? 400 : 120); this.lat = J.lat; this.mon = J.mon;
    this.L = check(L || [], n); this.chill = chill; this.amp = this.lat.map(v => 1000 + D(clamp(Math.abs(v) - 150, 0, 450) * 4, 3)); this.wt = this.L.map(e => this.weigh(e.w)); this.path_ = new Map(); this.cap_ = new Map();
  }
  km(a, b) { const [x, y] = this.pt[a], [u, v] = this.pt[b], q = D(Math.abs(this.lat[a] + this.lat[b]), 2), m = Math.max(300, 1000 - D(q * q * 122, 1000000)); let d = Math.abs(x - u); d = Math.min(d, 32768 - d); const dx = D(d * 12217 * m, 10000000), dy = D(Math.abs(y - v) * 12217, 10000); return isqrt(dx * dx + dy * dy); }
  weigh(w) { const n = this.n, k = w[0], f = g => Array.from({ length: n }, (_, c) => g(c)); if (k === 'all') return f(() => 1000); if (k === 'lat') return this.lat.map(v => clamp(Math.min(v - w[1], w[2] - v) * 25 + 1000, 0, 1000)); if (k === 'at') return f(c => clamp(D((D(w[2] * 3, 2) - this.km(w[1], c)) * 2000, Math.max(1, w[2])), 0, 1000)); const z = new Set(w.slice(1)); return f(c => z.has(c) ? 1000 : 0); }
  real(c, y) { const i = clamp(D(y - Y0, 10), 0, 699), f = clamp(y - Y0 - i * 10, 0, 10), [a, b] = this.J.c.map(q => q[i] * (10 - f) + q[i + 1] * f), k = clamp(D((Math.abs(this.lat[c]) - 150) * 1000, 300), 0, 1000); return D(D(a * (1000 - k) + b * k, 10000) * this.amp[c], 1000); }
  wetr(c, y) { const W = this.J.wet; y = clamp(y, Y0, Y1); let v = 0; for (let i = 0; i + 1 < W.length; i++) { const [a, u] = W[i], [b, w] = W[i + 1]; if (a <= y && y <= b) { v = u + D((w - u) * (y - a), b - a); break; } } return D(v * this.mon[c], 1000); }
  edit(c, y) { let t = 0, p = 1000; for (let i = 0; i < this.L.length; i++) { const e = this.L[i], w = this.wt[i][c]; if (!w || !(e.a <= y && y < e.b)) continue; const r = Math.max(1, Math.min(20, D(e.b - e.a, 4))), k = D(Math.min(1000, D((y - e.a + 5) * 1000, r), D((e.b - y) * 1000, r)) * w, 1000); t += D(e.t * k, 100); p = D(p * (1000 + D(e.p * k, 1000)), 1000); } return [t, clamp(p, 50, 4000)]; }
  year(c, y, mine = true) { const [t, p] = mine && this.L.length ? this.edit(c, y) : [0, 1000], d = this.real(c, y) - D(this.J.ref * this.amp[c], 1000) + t, w = D((1000 + this.wetr(c, y)) * p, 1000), o = []; for (let m = 0; m < 12; m++) { const k = (this.lat[c] >= 0 ? m : m + 6) % 12; o.push(this.T[c][m] + D(d * (k === 11 || k < 2 ? 1250 : k > 4 && k < 8 ? 800 : 975), 10000)); } return [o, this.R[c].map(v => D(v * w, 1000))]; }
  crop(c, T, R) {
    let g = 0, need = 0, have = 0, soil = 0; const irr = this.irr[c]; T.forEach((t, m) => { if (t >= 100) g += D(t * MON[m], 10); });
    for (let m = 0; m < 12; m++) { const t = T[m], r = D(R[m] * P.RUN, 1000); if (t < 50) { soil = Math.min(P.SOIL, soil + D(r, 2)); continue; } const q = D(t, 2), got = Math.min(q, r + soil); soil = clamp(soil + r - q, 0, P.SOIL); need += q; have += got; }
    let w = need ? D(have * 1000, need) : 0; w += D((1000 - w) * irr, 1000); let hot = 0, sum = 0; for (const t of T) if (t > P.HOT) hot += t - P.HOT; for (const r of R) sum += r; let f = D(tab(GDD, g) * tab(WAT, w), 1000); f = D(f * Math.max(300, 1000 - hot * P.HEAT), 1000); const h = tab(GRA, sum); return [g, w, Math.max(f, h) + D(Math.min(f, h), 3)];
  }
  cap(c, y, mine = true) { const k = (y - Y0) * 2048 + c * 2 + +mine; let v = this.cap_.get(k); if (!v) this.cap_.set(k, v = this.crop(c, ...this.year(c, y, mine))); return v; }
  on(c) { return this.wt.some(w => w[c]); }
  same(c, y) { const [t, p] = this.edit(c, y); return t === 0 && p === 1000; }
  ratio(c, y) { if (!this.L.length || !this.on(c) || this.same(c, y)) return 1000; return clamp(D((this.cap(c, y)[2] + 15) * 1000, this.cap(c, y, false)[2] + 15), P.LOW, P.TOP); }
  path(c) { let v = this.path_.get(c); if (!v) { let x = 1000, w = 1000, q = 1000; const X = [], W = []; for (let i = 0; i <= D(Y1 - Y0, 5); i++) { if (i % 2 === 0) q = this.ratio(c, Y0 + i * 5); const d = q - x; x += d < 0 ? D(d, P.DOWN) : D(d + P.UP - 1, P.UP); const e = x - w; w += e < 0 ? D(e, P.WONT) : D(e + P.WONT - 1, P.WONT); X.push(x); W.push(w); } this.path_.set(c, v = [X, W]); } return v; }
  food(c, y) { return !this.L.length || !this.on(c) ? 1000 : this.path(c)[0][clamp(D(y - Y0, 5), 0, 1400)]; }
  wont(c, y) { return !this.L.length || !this.on(c) ? 1000 : this.path(c)[1][clamp(D(y - Y0, 5), 0, 1400)]; }
  dry(c, y) { if (!this.L.length || !this.on(c) || this.same(c, y)) return 1000; const bal = m => { const [T, R] = this.year(c, y, m); let r = 0, t = 0; for (const v of R) r += v; for (const v of T) if (v > 0) t += D(v, 2); return D(r * 1000, Math.max(60, t)); }, a = bal(false), b = Math.max(20, bal(true)), q = clamp(D(a * 1000, b), 200, 3000); return clamp(D(D(q * q, 1000) * 3, 4) + D(q, 4), 80, P.DRY); }
  wet(c, y) { if (!this.L.length || !this.on(c)) return 1000; const p = this.edit(c, y)[1]; return clamp(D(p * p, 1000), 50, 3500); }
  world(y) { if (!this.L.length) return 0; if (this.wy !== y) { let s = 0; for (let c = 0; c < this.n; c++) s += this.edit(c, y)[0]; this.wy = y; this.wv = D(s * 10, this.n); } return this.wv; }
  cold(y) { const a = this.chill.some(([p, q]) => p <= y && y < q); if (!this.L.length) return a; const w = this.world(y); return w ? -w + (a ? 500 : 0) >= 500 : a; }
  month(d) { d = ((d % 365) + 365) % 365; let m = 11; while (DAY0[m] > d) m--; return [m, D((d - DAY0[m]) * 1000, MON[m])]; }
  day(c, y, d, seed = 0) {
    const [T, R] = this.year(c, y), [m, f] = this.month(d), [a, b] = f >= 500 ? [m, (m + 1) % 12] : [(m + 11) % 12, m], g = f >= 500 ? f - 500 : f + 500, q = y & 1023, k = j => h32(d + j + 400 * q, c, 71 + seed); let t = D(T[a] * (1000 - g) + T[b] * g, 1000), rain = 0; const wd = clamp(D(R[m], 9) + 1, 1, 26), spell = h32(D(d + 3, 4) + 131 * q, c, 77 + seed) % 1000, hit = D(k(0) % 1000 + spell, 2) < D(D(wd * 1000, MON[m]) * 11, 10);
    if (hit && R[m]) rain = Math.max(1, D(D(R[m] * (400 + k(1) % 1300), 1000), wd));
    t += (k(2) % 61 - 30) + (h32(D(d + 5, 6) + 97 * q, c, 79 + seed) % 71 - 35) - (rain ? 15 : 0); return [t, rain, this.snow(T, R, m, f), this.mud(T, R, m, t)];
  }
  snow(T, R, m, f) { let d = 0; for (let j = 7; j >= 0; j--) { const q = (m - j + 12) % 12, w = j ? 1000 : f; if (T[q] < P.SNOW) d += D(D(D(R[q] * w, 1000) * Math.min(1000, (P.SNOW + 10 - T[q]) * 20), 1000) * 8, 10); else d = Math.max(0, d - D((T[q] - P.SNOW) * 3 * w, 1000)); } return Math.min(200, d); }
  mud(T, R, m, t) { if (T[m] < -20) return 60; let b = clamp(R[m] * 5 - D(Math.max(0, T[m]), 2), 0, 900); const a = (m + 11) % 12; if (T[a] < 0 && 0 <= T[m] + 20) b = Math.max(b, 620); return clamp(b, 0, 1000); }
  ice(c, y, m, big = 1) { return this.year(c, y)[0][m] < (big ? P.ICE : P.ICES); }
  kind(T, R) { const s = l => l.reduce((a, b) => a + b, 0), a = D(s(T), 12), r = s(R), lo = Math.min(...T), hi = Math.max(...T), dry = 200 + Math.max(0, a) * 2; return hi < 130 ? 6 : r * 2 < dry ? 4 : r < dry ? 3 : lo >= 180 ? 0 : lo >= 0 ? 1 : lo >= -130 ? 2 : 5; }
  harvest(g, w) { return w < 330 || g < 1300 ? 0 : g < 3500 ? 1 : g < 4300 ? 2 : g < 6300 ? 3 : 4; }
  out() { const o = [], C2 = v => String.fromCharCode(35 + D(v, 90), 35 + v % 90); for (let c = 0; c < this.n; c++) { if (!this.L.length || !this.on(c)) { o.push(''); continue; } const X = this.path(c)[0]; let q = '', last = null; for (let i = 0; i < 1401; i += 4) { const v = X[i], nx = X[Math.min(1400, i + 4)]; if (last === null || v !== last || nx !== v) q += C2(i * 5) + C2(v); last = v; } o.push(X.every(v => v === 1000) ? '' : q); } return o; }
}
/** 讀 out() 那一串：這一年是平常的千分之幾 */
function lift(q, y) { const n = q.length >> 2; if (!n) return 1000; let lo = 0, hi = n; while (lo < hi) { const m = (lo + hi) >> 1; if (two(q, 2 * m) + Y0 <= y) lo = m + 1; else hi = m; } if (!lo) return two(q, 1); const a = two(q, 2 * lo - 2) + Y0, u = two(q, 2 * lo - 1); if (lo === n) return u; const b = two(q, 2 * lo) + Y0, v = two(q, 2 * lo + 1); return u + D((v - u) * (y - a), b - a); }
root.ClimateCore = { Climate, check, lift, h32, tab, P, LIM, MON, DAY0, Y0, Y1, KIND: ['熱帶', '副熱帶', '溫帶季風', '半乾草原', '沙漠', '寒溫帶', '高寒地'], CROP: ['種不了糧', '一年一熟', '兩年三熟', '一年兩熟', '一年三熟'], make: (J, H, Z, L) => new Climate(J, H.site.map(v => v.slice(0, 2)), [...new Set(Z.riv.flatMap(r => r[2]))], L, Z.chill) };
if (typeof module !== 'undefined' && module.exports) module.exports = root.ClimateCore;
})(typeof window !== 'undefined' ? window : globalThis);
