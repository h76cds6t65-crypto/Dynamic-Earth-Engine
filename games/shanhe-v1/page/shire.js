/* 鄉里：每一縣的城、市鎮、村子、田和街區，照真實大小畫。
   地形是 land_core.js，房子和地塊是 burg_core.js，和 3D 讀的是同一份，所以地圖上看到的那個村子，走進 3D 就在那裡。
   只讀資料，不改任何狀態。說明見 docs/map/SCALE_RULES.md。 */
window.Shire = (() => {
  'use strict';
  const RW = 1440, RH = 960, GW = 721, GH = 481; // 十八乘十二公里：一點 12.5 公尺；高低每 25 公尺算一次
  const cl = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), lerp = (a, b, t) => a + (b - a) * t, ss = (a, b, v) => { const t = cl((v - a) / (b - a)); return t * t * (3 - 2 * t); };
  let A = null, LC = null;
  const ents = new Map(), SZ = new Map(), S = { get on() { return !!LC; }, pend: false };

  // ---------- 規則：這一年城多大、幾個村子 ----------
  const own = (c, y) => { const J = A.J(); return J ? J.own(c, y) : 0; };
  /** 這一縣這時候的大小。人口用地圖上看到的那個數字，取快照那一年，所以地圖和 3D 一樣 */
  function size(c, y0) {
    const J = A?.J(); if (!J) return null; const y = A.snapY(y0), k9 = c + '|' + y; let o = SZ.get(k9); if (o) return o; if (SZ.size > 4000) SZ.clear();
    const [k, f, , cap] = J.guard(c, y).split('|').map(Number), g = own(c, y), pop = Math.round(A.folks(c, y)), km2 = Math.round(A.km(c)); let realm = 0; if (cap && g) for (let i = 0; i < J.n; i++) if (own(i, y) === g) realm += A.folks(i, y);
    o = { ...Burg.size(k, f, km2, pop, cap, Math.round(realm)), k, f, cap, pop, km2, y }; SZ.set(k9, o); return o;
  }
  /** 給 burg_core 和 3D 的那一串：城防後面接上城多大、幾個村子 */
  const bg = (c, y) => { const J = A.J(), z = size(c, y); return J.guard(c, A.snapY(y)) + (z ? `|${z.ha}|${z.nv}` : ''); };
  const spec = (t) => { const q = t.split('|'); return { k: +q[0], f: +q[1], own: +q[2], cap: +q[3], w: q[4], ...(q[5] === undefined ? {} : { ha: +q[5], nv: +q[6] }) }; };
  const big = (n) => A.big(n).trim();
  /** 一句話說城有多大，拿走路的時間來比 */
  function words(z) {
    if (!z || z.k < 0) return ['沒有城', '隨時搬的營地']; if (!z.ha) return ['還沒有城', '只有幾個小村子'];
    const m2 = z.ha * 1000, side = Math.sqrt(m2), km = m2 / 1e6, t = Math.max(1, Math.round(side / 80));
    return [km < 1 ? `${+(m2 / 1e4).toPrecision(2)} 公頃` : `${+km.toPrecision(2)} 平方公里`, `走路${t < 60 ? ` ${t} 分鐘` : `${+(t / 60).toFixed(1)} 小時`}橫過，住約 ${big(z.tp)}人`];
  }

  // ---------- 一縣一份：分段慢慢做，不卡畫面 ----------
  const mk = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
  function ent(c, y) {
    let e = ents.get(c); if (e) { ents.delete(c); ents.set(c, e); }
    else { e = { c, st: 0, T: null, M: null, base: null, over: null, P: null, want: '', got: '', run: null, bad: 0, paths: new Map() }; ents.set(c, e); while (ents.size > 4) ents.delete(ents.keys().next().value); e.run = ground(e, y); }
    e.want = bg(c, y); e.y = y; if (!e.run && !e.bad && e.want !== e.got) e.run = dress(e); return e;
  }
  function work(e, ms) { if (!e.run) return false; const t = performance.now(); do { const r = e.run.next(); if (r.done) { e.run = null; break; } } while (performance.now() - t < ms); return true; }
  const PAL = { 2: [111, 154, 85], 3: [168, 166, 98], 4: [160, 143, 102], 5: [207, 174, 116], 6: [127, 158, 98] };
  const palette = (c) => ({ tone: PAL[A.sty(c)] || [135, 160, 92], dry: [3, 4, 5].includes(A.sty(c)) ? 0.72 : 0.4 });
  /** 一列地面的顏色：高低、坡向、樹林、海。per 是左右兩點隔幾公尺，k 是陰影多重 */
  function tintRow(d, H, F, W, GW, GH, j, lo, per, k9, pal, fade) {
    const { tone, dry } = pal; for (let i = 0; i < GW; i++) {
      const k = j * GW + i, h = H[k], hx = H[j * GW + Math.min(GW - 1, i + 1)] - H[j * GW + Math.max(0, i - 1)], hy = H[Math.min(GH - 1, j + 1) * GW + i] - H[Math.max(0, j - 1) * GW + i], ev = Math.max(0, h - lo), sl = Math.hypot(hx, hy) / per; let r, g, b;
      if (W[k]) { const t = ss(0, 30, -h); r = lerp(70, 34, t); g = lerp(120, 88, t); b = lerp(128, 108, t); }
      else {
        const t1 = ss(1, 8, ev), t2 = ss(12, 70, ev), t3 = ss(180, 480, ev), t4 = ss(0.45, 0.9, sl); r = lerp(lerp(lerp(143, 125, t1), 100, t2), 118, t3); g = lerp(lerp(lerp(150, 143, t1), 128, t2), 122, t3); b = lerp(lerp(lerp(96, 84, t1), 74, t2), 90, t3);
        r = lerp(r, tone[0], dry); g = lerp(g, tone[1], dry); b = lerp(b, tone[2], dry); const f = F[k] * 0.62; r = lerp(r, 62, f); g = lerp(g, 88, f); b = lerp(b, 50, f); r = lerp(r, 140, t4 * 0.6); g = lerp(g, 130, t4 * 0.6); b = lerp(b, 112, t4 * 0.6);
        const sh = cl((-(hx + hy) / per) * k9 + (h01(i, j) - 0.5) * 0.05, -0.6, 0.7), m = 1 + sh * (sh < 0 ? 0.8 : 0.42); r = r * m + (sh > 0 ? sh * 16 : 0); g = g * m + (sh > 0 ? sh * 13 : 0); b = b * m + (sh < 0 ? -sh * 12 : sh * 4);
      }
      const o = k * 4; d[o] = r * 0.9; d[o + 1] = g * 0.92; d[o + 2] = b * 0.88; d[o + 3] = fade ? 255 * ss(0, fade, Math.min(i, GW - 1 - i, j, GH - 1 - j)) : 255;
    }
  }
  const CTX = [[216000, 240, 3.4], [54000, 60, 1.9]]; // 周圍：寬幾公尺、一點幾公尺、陰影多重。和中間那一片是同一條高低，所以接得起來
  /** 城外更遠的地方：只有高低、樹林和海，沒有村子的資料 */
  function* around(e, lv) {
    const T = e.T, pal = palette(e.c), J0 = -102, I0 = -70, NI = 156, NJ = 224, ct = new Float32Array(NI * NJ), n = (X, Y, c, k) => LC.vn(X, Y, c, T.K + 200 + k) / 65535; for (let i = 0; i < NI; i++) { for (let j = 0; j < NJ; j++) ct[i * NJ + j] = T.real(i + I0, j + J0) - T.z0; if (i % 30 === 29) yield; }
    const sp = (t) => { const a = 1 - t; return [a * a * a / 6, (3 * t * t * t - 6 * t * t + 4) / 6, 0, t * t * t / 6]; }, base = (X, Y) => { const gx = X / 1e6, gy = Y / 1e6, c = Math.floor(gx), r = Math.floor(gy), u = sp(gx - c), v = sp(gy - r); u[2] = 1 - u[0] - u[1] - u[3]; v[2] = 1 - v[0] - v[1] - v[3]; let t = 0; for (let i = 0; i < 4; i++) { const o = cl(r - 1 + i - I0, 0, NI - 1) * NJ; for (let j = 0; j < 4; j++) t += v[i] * u[j] * ct[o + cl(c - 1 + j - J0, 0, NJ - 1)]; } return Math.round(t); };
    e.ctx ||= []; for (const [wd, st, k9] of [CTX[lv]]) {
      const G = wd / st, V = (G * 2) / 3, H = new Float32Array(G * V), F = new Float32Array(G * V), W = new Uint8Array(G * V), x0 = 9000 - wd / 2, y0 = 6000 - wd / 3; let q = 0;
      for (let j = 0; j < V; j++) { for (let i = 0; i < G; i++) { const X = Math.round((x0 + i * st) * 1e3), Y = Math.round((y0 + j * st) * 1e3), h0 = T.rough(X, Y, base(X, Y)), wet = h0 + T.z0 < 0, h = wet || h0 > 2000 ? h0 : 2000, k = j * G + i; H[k] = h0 / 1e3; if (wet) { W[k] = 1; H[k] = (h0 + T.z0) / 1e3; } else if (h > 1800 && h < 520000) F[k] = ss(0.42, 0.66, n(X, Y, 420000, 1) * 0.62 + n(X, Y, 130000, 2) * 0.38 + ss(20000, 90000, h) * 0.2 - 0.02) * (1 - ss(330000, 520000, h) * 0.85); } if (++q % 6 === 0) yield; }
      const c = mk(G, V), x = c.getContext('2d'), im = x.createImageData(G, V); for (let j = 0; j < V; j++) { tintRow(im.data, H, F, W, G, V, j, e.lo, st * 2, k9, pal, 60); if (j % 40 === 39) yield; } x.putImageData(im, 0, 0); e.ctx.push([c, x0 - e.O[0], y0 - e.O[1], st]); S.pend = true; yield;
    }
  }
  /** 先畫在最底下的：城外那一大片 */
  function under(o) {
    const { e, X, m, x, y, w, h, al, dpr } = o; if (!e.ctx?.length) return; X.save(); X.setTransform(dpr, 0, 0, dpr, 0, 0); X.imageSmoothingEnabled = true; X.imageSmoothingQuality = 'high'; const wide = (w / m) / 1000;
    e.ctx.forEach(([c, x0, y0, st], i) => { const a = al * (i ? 1 - ss(56, 84, wide) : lerp(1, 0.42, ss(44, 150, wide))); if (a < 0.02) return; const s = st * m, X0 = x + x0 * m, Y0 = y + y0 * m, p = Math.max(0, -X0 / s), q = Math.max(0, -Y0 / s), p1 = Math.min(c.width, (w - X0) / s), q1 = Math.min(c.height, (h - Y0) / s); if (p1 <= p || q1 <= q) return; X.globalAlpha = a; X.drawImage(c, p, q, p1 - p, q1 - q, X0 + p * s, Y0 + q * s, (p1 - p) * s, (q1 - q) * s); });
    X.globalAlpha = al * 0.24; X.globalCompositeOperation = 'overlay'; const p = X.createPattern(grain(), 'repeat'); p.setTransform(new DOMMatrix().translate(x % 256, y % 256)); X.fillStyle = p; X.fillRect(0, 0, w, h); X.restore();
  }
  function* ground(e, y) {
    yield; let T; try { T = e.T = LC.land('at' + e.c, 1000000, A.J().geo(e.c, y), e.c === A.vp() ? 1 : 0, 1); } catch (z) { e.bad = 1; return; }
    yield; const M = e.M = LC.lots(T); e.O = [M.O[0] / 1e3, M.O[1] / 1e3]; e.lo = (T.lo ?? 0) / 1e3; yield* around(e, 0);
    const H = new Float32Array(GW * GH), F = new Float32Array(GW * GH), W = new Uint8Array(GW * GH); let lo = T.lo ?? 0;
    const n = (X, Y, c, k) => LC.vn(X, Y, c, T.K + 200 + k) / 65535, cut = Object.values(T.place).map((p) => [p.x / 1e3, p.y / 1e3, (p.r / 1e3) * 1.15, (p.r / 1e3) * 1.9]);
    // 樹林的密度：和 3D 的 Cover.wood() 同一條式子
    const wood = (X, Y, h) => { if (h < 1800 || h > 520000) return 0; let k = ss(0.42, 0.66, n(X, Y, 420000, 1) * 0.62 + n(X, Y, 130000, 2) * 0.38 + ss(20000, 90000, h) * 0.2 - 0.02) * (1 - ss(330000, 520000, h) * 0.85); if (k <= 0) return 0; for (const [a, b, r, o] of cut) { const d = Math.hypot(X / 1e3 - a, Y / 1e3 - b); if (d < o) k *= ss(r, o, d); } const q = k > 0 && T.river(X, Y); if (q && q[0] < 26000) k *= ss(7000, 26000, q[0]); return k; };
    for (let j = 0; j < GH; j++) { for (let i = 0; i < GW; i++) { const X = Math.min(17999999, i * 25000), Y = Math.min(11999999, j * 25000), h = T.height(X, Y), k = j * GW + i; H[k] = h / 1e3; F[k] = wood(X, Y, h); if (h < 0) W[k] = 1; } if (j % 6 === 5) yield; }
    lo /= 1e3; e.lo = lo; const c = mk(GW, GH), x = c.getContext('2d'), im = x.createImageData(GW, GH), pal = palette(e.c); for (let j = 0; j < GH; j++) { tintRow(im.data, H, F, W, GW, GH, j, lo, 50, 1.2, pal, 0); if (j % 24 === 23) yield; }
    x.putImageData(im, 0, 0); const C = mk(RW, RH), z = C.getContext('2d'); z.imageSmoothingQuality = 'high'; z.drawImage(c, 0, 0, RW, RH); z.globalCompositeOperation = 'overlay'; z.globalAlpha = 0.5; z.fillStyle = z.createPattern(grain(), 'repeat'); z.fillRect(0, 0, RW, RH); z.globalCompositeOperation = 'source-over'; z.globalAlpha = 1; yield;
    // 樹：一叢一叢，位置固定，和年份無關；有人開墾的地方再蓋掉
    const L = (e.trees = []); for (let j = 0; j < 184; j++) for (let i = 0; i < 276; i++) { const X = (i + 0.15 + h01(i, j + 900) * 0.7) * 65, Y = (j + 0.15 + h01(i + 900, j) * 0.7) * 65; if (X > 17980 || Y > 11980) continue; const k = Math.round(Y / 25) * GW + Math.round(X / 25), q = F[k]; if (h01(i + 77, j + 31) > q * 0.95) continue; L.push([X - e.O[0], Y - e.O[1], 'f' + (H[k] - lo > 70 + h01(i, j) * 90 ? 1 : 0) + ((i + j) % 3), 27 + h01(j, i) * 13]); }
    e.H = H; yield; let m = 0; for (const t of L) { A.fit(t[2], (t[0] + e.O[0]) / 12.5, (t[1] + e.O[1]) / 12.5, t[3] / 12.5, z); if (++m % 900 === 0) yield; }
    e.riv = river(T, e.O); z.save(); z.scale(0.08, 0.08); z.translate(e.O[0], e.O[1]); water(z, e.riv, 20); z.restore(); e.base = C; S.pend = true; yield; yield* dress(e); yield* around(e, 1);
  }
  const h01 = (a, b) => { let h = (Math.imul(a | 0, 374761393) + Math.imul(b | 0, 668265263)) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
  let GR = null; const grain = () => { if (GR) return GR; GR = mk(256, 256); const x = GR.getContext('2d'), im = x.createImageData(256, 256), v = (a, b, s) => { const i = Math.floor(a / s), j = Math.floor(b / s), n = 256 / s, u = a / s - i, w = b / s - j, g = (p, q) => h01((p % n) + s * 91, q % n); return lerp(lerp(g(i, j), g(i + 1, j), u), lerp(g(i, j + 1), g(i + 1, j + 1), u), w); }; for (let j = 0; j < 256; j++) for (let i = 0; i < 256; i++) { const q = 128 + (v(i, j, 2) * 0.3 + v(i, j, 8) * 0.4 + v(i, j, 32) * 0.3 - 0.5) * 130, o = (j * 256 + i) * 4; im.data[o] = im.data[o + 1] = im.data[o + 2] = q; im.data[o + 3] = 255; } x.putImageData(im, 0, 0); return GR; };
  /** 河：每一段都有自己的寬，照地形那一份 */
  function river(T, O) { const g = new Map(); for (const [ax, ay, bx, by, w0, w1] of T.segs) { const w = Math.max(1, Math.round((w0 + w1) / 2000)); let p = g.get(w); if (!p) g.set(w, (p = new Path2D())); p.moveTo(ax / 1e3 - O[0], ay / 1e3 - O[1]); p.lineTo(bx / 1e3 - O[0], by / 1e3 - O[1]); } return [...g].sort((a, b) => a[0] - b[0]); }
  function water(X, L, least) { X.lineCap = 'round'; for (const [ex, col] of [[9, 'rgba(176,164,122,.8)'], [2.5, '#2b4f5a'], [0, '#3f7180']]) for (const [w, p] of L) { X.strokeStyle = col; X.lineWidth = Math.max(w * 2, least * (ex ? 1 : 0.8)) + ex * (ex > 5 ? Math.max(1, least / 14) : 1); X.stroke(p); } }
  const poly = (p, q = new Path2D()) => { q.moveTo(p[0] / 1e3, p[1] / 1e3); for (let i = 2; i < p.length; i += 2) q.lineTo(p[i] / 1e3, p[i + 1] / 1e3); q.closePath(); return q; }, line = (p) => { const q = new Path2D(); q.moveTo(p[0] / 1e3, p[1] / 1e3); for (let i = 2; i < p.length; i += 2) q.lineTo(p[i] / 1e3, p[i + 1] / 1e3); return q; };
  // 房子從上面看：寬、深、屋頂受光和背光的顏色
  const ROOF = [[5, 5, '#b39a62', '#8d7746'], [7, 6, '#bfa57a', '#94794f'], [10, 7, '#8b8674', '#625e50'], [7.6, 10, '#7f7f7c', '#575856'], [8.6, 9.6, '#a8664e', '#7c4536'], [30, 22, '#9aa0a2', '#70777a'], [26, 13, '#cdd0cd', '#8f979b'], [22, 15, '#e4efe4', '#9dbda6']];
  const YARDC = ['#a58f5e', '#a99365', '#ab9a70', '#ad9f78', '#ada283', '#8f8a82', '#8b9093', '#93ab8c'], ST = ['#8e7a4e', '#a48d5e', '#b3a077', '#b9ab86', '#b9ae92', '#77736c', '#6b7073', '#c6d4c6'];
  /** 一串房子的屋頂：受光一半、背光一半，一次畫完 */
  function roofs(hs) { const g = {}; for (const h of hs) { const k = h[4], [w, d] = ROOF[k], x = h[0] / 1e3, y = h[1] / 1e3, fx = h[2] / 1024, fy = h[3] / 1024, rx = -fy, ry = fx, a = w / 2, b = d / 2, o = (g[k] ||= { a: new Path2D(), b: new Path2D(), s: new Path2D() }), q = (p, m, n) => { p.moveTo(x + rx * -a + fx * m, y + ry * -a + fy * m); p.lineTo(x + rx * a + fx * m, y + ry * a + fy * m); p.lineTo(x + rx * a + fx * n, y + ry * a + fy * n); p.lineTo(x + rx * -a + fx * n, y + ry * -a + fy * n); p.closePath(); }, lit = fx + fy < 0; q(lit ? o.a : o.b, 0, b); q(lit ? o.b : o.a, -b, 0); q(o.s, -b, b); } return g; }
  const drawRoofs = (X, g, m) => { for (const k in g) { const z = k > 4 ? 5 : 1.6; if (m > 0.12) { X.save(); X.translate(z, z * 0.9); X.fillStyle = 'rgba(24,20,12,.38)'; X.fill(g[k].s); X.restore(); } X.fillStyle = ROOF[k][2]; X.fill(g[k].a); X.fillStyle = ROOF[k][3]; X.fill(g[k].b); } };

  function* dress(e) {
    const key = e.want, M = e.M, sp = spec(key), P = Burg.plan(M, sp), y = e.y; yield; const yd = A.yard(e.c, y), T = yd ? Burg.tombs(M, sp, P, ...yd) : { i: -1, g: [], big: null }; yield;
    const c = mk(RW, RH), X = c.getContext('2d'), k = P.k, N = M.plots.length, by = (P.by = new Map()), n0 = M.n0; X.scale(0.08, 0.08); X.translate(e.O[0], e.O[1]); X.lineJoin = 'round'; X.lineCap = 'round';
    for (const h of P.hs) (by.get(h[5]) || by.set(h[5], []).get(h[5])).push(h);
    // 哪一格被用掉了：查點和收樹用
    const G = (P.grid = new Map()), put = (i) => { const p = M.plots[i].p; let x0 = 1e12, x1 = -1e12, y0 = 1e12, y1 = -1e12; for (let j = 0; j < p.length; j += 2) { x0 = Math.min(x0, p[j]); x1 = Math.max(x1, p[j]); y0 = Math.min(y0, p[j + 1]); y1 = Math.max(y1, p[j + 1]); } for (let a = Math.floor(x0 / 2e5); a <= Math.floor(x1 / 2e5); a++) for (let b = Math.floor(y0 / 2e5); b <= Math.floor(y1 / 2e5); b++) { const q = a + ',' + b; (G.get(q) || G.set(q, []).get(q)).push(i); } };
    for (let i = 0; i < N; i++) if (!P.off[i]) put(i); yield; P.sh = new Array(N); const sh = (i) => (P.sh[i] ||= poly(M.plots[i].p)), PT = A.PT();
    for (let i = 0, m = 0; i < N; i++) { const u = P.use[i]; if (P.off[i] || !u || u === 5) continue; X.globalAlpha = 0.86; X.fillStyle = PT[u][0]; X.fill(sh(i)); X.globalAlpha = 0.4; X.fillStyle = i % 3 ? 'rgba(60,66,30,.35)' : 'rgba(238,226,168,.35)'; X.fill(sh(i)); X.globalAlpha = 0.5; X.strokeStyle = '#5c5a34'; X.lineWidth = 9; X.stroke(sh(i)); if (++m % 250 === 0) yield; }
    X.globalAlpha = 1;
    P.rl = P.roads.map(line); P.wl = P.ways.map(line); P.ln = [...P.trk, ...P.lanes].map(line); yield;
    for (const [i] of [...P.town.map((i) => [i]), ...P.vil]) { X.globalAlpha = P.st[i] === 3 ? 0.62 : 0.92; X.fillStyle = YARDC[k]; X.fill(sh(i)); } X.globalAlpha = 1;
    // 街區：房子太多，遠看用花紋，近看才一間一間排
    if (P.bk.length) { const u = M.u, a = Math.atan2(u[1], u[0]) * 57.29578, pat = {}; let m = 0; for (const i of P.bk) { const w = blockKind(M, P, i); if (w < 0) { X.globalAlpha = 0.75; X.fillStyle = '#6f8f52'; X.fill(sh(i)); continue; } X.globalAlpha = 1; X.fillStyle = YARDC[k]; X.fill(sh(i)); const q = (pat[w] ||= (() => { const z = X.createPattern(quilt(w), 'repeat'); z.setTransform(new DOMMatrix().rotate(a).scale(5)); return z; })()); X.fillStyle = q; X.fill(sh(i)); if (++m % 150 === 0) yield; } }
    X.globalAlpha = 1; water(X, e.riv, 20); X.globalAlpha = 0.85; for (const [a, b] of [[13, k < 6 ? 'rgba(74,56,32,.6)' : '#565751'], [7.5, k < 6 ? '#c7b07c' : '#a7a79f']]) { X.lineWidth = a; X.strokeStyle = b; for (const r of P.ln) X.stroke(r); } X.globalAlpha = 1; X.lineWidth = k < 5 ? 20 : 26; X.strokeStyle = k < 5 ? 'rgba(74,56,32,.75)' : '#4c4d4c'; for (const r of P.rl) X.stroke(r); X.lineWidth = k < 5 ? 12 : 16; X.strokeStyle = k < 5 ? '#cdb888' : k < 7 ? '#a9aaa4' : '#e3ece4'; for (const r of P.rl) X.stroke(r);
    let m = 0; for (const h of P.hs) { const [w, d, a, b] = ROOF[h[4]], s = Math.max(9.5, (w + d) / 1.7), x = h[0] / 1e3, y9 = h[1] / 1e3; X.fillStyle = 'rgba(30,24,14,.4)'; X.fillRect(x - s / 2 + 4, y9 - s / 2 + 4, s, s); X.fillStyle = (m & 1) ? a : b; X.fillRect(x - s / 2, y9 - s / 2, s, s); if (++m % 1500 === 0) yield; }
    if (T.i >= 0) { X.globalAlpha = 0.7; X.fillStyle = '#8d8a62'; X.fill(sh(T.i)); X.globalAlpha = 1; } const W = P.wall; if (W && W.t > 1) { const r = poly(W.t === 4 && W.star.length ? W.star : W.ring); X.strokeStyle = 'rgba(40,30,18,.8)'; X.lineWidth = 26; X.stroke(r); X.strokeStyle = W.t === 2 ? '#c9a878' : '#a3a19a'; X.lineWidth = 15; X.stroke(r); } yield;
    const inn = (x, y9) => { for (const i of G.get(Math.floor(x / 200) + ',' + Math.floor(y9 / 200)) || []) if (P.use[i] && P.use[i] !== 4 && Burg.inside(M.plots[i].p, x * 1e3, y9 * 1e3)) return true; return false; }; P.tr = e.trees.filter((t) => !inn(t[0], t[1]));
    e.P = P; e.tomb = T; e.over = c; e.got = key; e.paths = new Map(); S.pend = true; if (e.want !== e.got) { yield; yield* dress(e); }
  }
  /** 街區是哪一種房子；-1 是公園和空地 */
  const blockKind = (M, P, i) => { const K = '_k' + P.k, q = M.plots[i]; if (q[K] === undefined) { const h = Burg.houses(M, P, i); q[K] = h.length ? h[0][4] : -1; } return q[K]; };
  const QU = {}; function quilt(k) { if (QU[k]) return QU[k]; const c = (QU[k] = mk(60, 60)), x = c.getContext('2d'), [w, d, a, b] = ROOF[k], g = { 2: [17, 17], 3: [9, 15], 4: [15, 16], 5: [40, 60], 6: [33, 48], 7: [30, 44] }[k]; x.scale(0.2, 0.2); for (let j = 0; j * g[1] < 300; j++) for (let i = 0; i * g[0] < 300; i++) { x.fillStyle = 'rgba(24,20,14,.35)'; x.fillRect(i * g[0] + 5, j * g[1] + 5, w, d); x.fillStyle = h01(i, j) < 0.5 ? a : b; x.fillRect(i * g[0] + 3, j * g[1] + 3, w, d); } return c; }

  const LANE = [1.6, 2, 2.6, 2.8, 3, 3.6, 5, 5]; // 小路幾公尺寬
  // ---------- 畫 ----------
  let MASK = null; const mask = () => { if (MASK) return MASK; MASK = mk(128, 128); const x = MASK.getContext('2d'), im = x.createImageData(128, 128); for (let j = 0; j < 128; j++) for (let i = 0; i < 128; i++) { const f = (v) => ss(0, 0.13, v) * ss(0, 0.13, 1 - v); im.data[(j * 128 + i) * 4 + 3] = 255 * f((i + 0.5) / 128) * f((j + 0.5) / 128); } x.putImageData(im, 0, 0); return MASK; };
  /** o：e 哪一縣、X 畫布、m 一公尺幾點、x y 城中心在哪、w h 視窗、al 多明顯、dpr、cut 中間那塊河谷留給原本的畫法（0 到 1） */
  function draw(o) {
    const { e, X, m, x, y, w, h, al, dpr, cut } = o; if (!e.base) return 0; const [Ox, Oy] = e.O, s = m * 12.5, X0 = x - Ox * m, Y0 = y - Oy * m, set = () => X.setTransform(m * dpr, 0, 0, m * dpr, x * dpr, y * dpr), M = e.M, P = e.P;
    X.save(); X.setTransform(dpr, 0, 0, dpr, 0, 0); X.globalAlpha = al; X.imageSmoothingEnabled = true; X.imageSmoothingQuality = m < 0.05 ? 'high' : 'medium';
    // 邊緣淡掉，和外面的大地圖接起來。邊框先裁好，鏡頭在裡面的時候就不必
    const near = X0 < 0 && Y0 < 0 && X0 + RW * s > w && Y0 + RH * s > h; const put = (c) => { const a = Math.max(0, -X0 / s), b = Math.max(0, -Y0 / s), a1 = Math.min(RW, (w - X0) / s), b1 = Math.min(RH, (h - Y0) / s); if (a1 > a && b1 > b) X.drawImage(c, a, b, a1 - a, b1 - b, X0 + a * s, Y0 + b * s, (a1 - a) * s, (b1 - b) * s); };
    if (near && !cut) { put(e.base); if (e.over) put(e.over); }
    else { const f = soft(e); put(f); if (cut > 0.01) { const z = o.vk * m; X.globalCompositeOperation = 'destination-out'; X.globalAlpha = cut; X.drawImage(mask(), x - z / 2, y - z / 2, z, z); X.globalCompositeOperation = 'source-over'; X.globalAlpha = al; } }
    // 遠一點看，路只有一個點寬，照真的比例會看不見，所以至少畫一兩個點
    const fr = al * ss(0.012, 0.03, m) * (1 - ss(0.12, 0.2, m)); if (P && fr > 0.02) { X.save(); set(); X.lineJoin = X.lineCap = 'round'; if (cut > 0 && e.c === A.vp()) { const c = new Path2D(), z = o.vk / 2; c.rect(-Ox, -Oy, RW * 12.5, RH * 12.5); c.rect(-z, -z, z * 2, z * 2); X.clip(c, 'evenodd'); } const v = ss(0.03, 0.06, m); for (const [L, a, b, q] of [[P.ln, 2, 1.1, 0.75 * v], [P.rl, 3.8, 2.2, 1], ...(e.c === A.vp() ? [[P.ln.slice(0, P.trk.length), 3.8, 2.2, 1]] : [])]) if (q > 0.02) for (const [z, k] of [[a, 'rgba(58,42,22,.72)'], [b, P.k < 5 ? '#e3cd98' : '#d5d3c8']]) { X.globalAlpha = fr * q; X.strokeStyle = k; X.lineWidth = z / m; for (const r of L) X.stroke(r); } X.restore(); X.globalAlpha = al; }
    const cr = ss(0.1, 0.2, m) * al; if (P && cr > 0.02) {
      const bx = [-x / m - 90, -y / m - 90, (w - x) / m + 90, (h - y) / m + 90], see = (q) => q.c[0] / 1e3 > bx[0] - 120 && q.c[0] / 1e3 < bx[2] + 120 && q.c[1] / 1e3 > bx[1] - 120 && q.c[1] / 1e3 < bx[3] + 120, vp = e.c === A.vp(), n0 = vp ? M.n0 : 0, k = P.k, PT = A.PT(), sh = (i) => (P.sh[i] ||= poly(M.plots[i].p)), on = []; for (let i = n0; i < M.plots.length; i++) if (!P.off[i] && see(M.plots[i])) on.push(i);
      if (m > 0.3) { X.globalAlpha = al * 0.5 * ss(0.3, 0.7, m); X.globalCompositeOperation = 'overlay'; const p = X.createPattern(grain(), 'repeat'); p.setTransform(new DOMMatrix().translate(x % 512, y % 512).scale(1.6)); X.fillStyle = p; if (!vp) X.fillRect(0, 0, w, h); X.globalCompositeOperation = 'source-over'; }
      set(); X.lineJoin = X.lineCap = 'round';
      for (const i of on) { const u = P.use[i]; if (!u || u === 5) continue; X.globalAlpha = cr; X.fillStyle = PT[u][0]; X.fill(sh(i)); const q = M.plots[i].ax, p = X.createPattern(A.field(u), 'repeat'); p.setTransform(new DOMMatrix().rotate(Math.atan2(q[1], q[0]) * 57.29578).scale(0.62)); X.fillStyle = p; X.fill(sh(i)); X.globalAlpha = cr * 0.5; X.strokeStyle = '#3f4226'; X.lineWidth = Math.max(1.2, 0.8 / m); X.stroke(sh(i)); }
      let nh = 0; for (const i of on) { const st = P.st[i]; if (!st && P.use[i]) continue; if (!st) { if (i === e.tomb.i) { X.globalAlpha = cr * 0.7; X.fillStyle = '#8f8f58'; X.fill(sh(i)); } continue; } const blk = M.plots[i].w === 3; if (blk && blockKind(M, P, i) < 0) { X.globalAlpha = cr * 0.8; X.fillStyle = '#6f8f52'; X.fill(sh(i)); continue; } X.globalAlpha = cr * (st < 3 ? 1 : 0.6); X.fillStyle = YARDC[k]; X.fill(sh(i)); if (st < 3 && !blk) { X.save(); X.clip(sh(i)); X.strokeStyle = ST[k]; X.lineWidth = 9; X.stroke(sh(i)); X.restore(); } nh += P.n[i] || 1; }
      X.globalAlpha = cr; if (!vp || cut < 1) water(X, e.riv, 1.6 / m); else { X.save(); const c = new Path2D(); c.rect(bx[0], bx[1], bx[2] - bx[0], bx[3] - bx[1]); c.rect(-o.vk / 2, -o.vk / 2, o.vk, o.vk); X.clip(c, 'evenodd'); water(X, e.riv, 1.6 / m); X.restore(); }
      // 村子的小路：人走出來的，兩三公尺寬；有汽車以後才鋪寬
      { const wd = LANE[k]; X.save(); if (vp && cut > 0) { const c = new Path2D(); c.rect(bx[0], bx[1], bx[2] - bx[0], bx[3] - bx[1]); c.rect(-o.vk / 2, -o.vk / 2, o.vk, o.vk); X.clip(c, 'evenodd'); } for (const [a, b, l] of [[wd * 1.6, k < 6 ? 'rgba(84,64,38,.75)' : '#4a4b48', 1.9], [wd, k < 6 ? '#bfa673' : '#9a9b95', 1.1]]) { X.globalAlpha = cr; X.strokeStyle = b; X.lineWidth = Math.max(a, l / m); for (const r of P.ln) X.stroke(r); } X.restore(); }
      if (!vp) { const wd = k < 5 ? 7 : 11; for (const [a, b] of [[wd * 1.5, k < 5 ? '#54432a' : '#3b3c3c'], [wd, k < 5 ? '#c4ae7e' : k < 7 ? '#8d8f8e' : '#e3efe9']]) { X.globalAlpha = cr; X.strokeStyle = b; X.lineWidth = Math.max(a, (a > wd ? 2.2 : 1.3) / m); for (const r of P.rl) X.stroke(r); } }
      if (!vp) { X.globalAlpha = cr; X.strokeStyle = ST[k]; X.lineWidth = Math.max(9, 1 / m); for (const r of P.wl) X.stroke(r); }
      X.globalAlpha = cr; const spr = m > 0.5; for (const i of on) { if (!P.st[i]) continue; let q = e.paths.get(i); if (!q) { const l = M.plots[i].w === 3 ? Burg.houses(M, P, i) : P.by.get(i) || []; e.paths.set(i, (q = { l, g: roofs(l) })); if (e.paths.size > 900) e.paths.delete(e.paths.keys().next().value); } if (!spr) drawRoofs(X, q.g, m); }
      X.setTransform(dpr, 0, 0, dpr, 0, 0); const D = []; for (const t of P.tr) if (t[0] > bx[0] && t[0] < bx[2] && t[1] > bx[1] && t[1] < bx[3] && !(vp && cut > 0.5 && Math.abs(t[0]) < o.vk * 0.46 && Math.abs(t[1]) < o.vk * 0.46)) D.push([t[1], t[0], t[2], t[3], 0]);
      if (spr) for (const i of on) for (const [j, z] of (e.paths.get(i)?.l || []).entries()) D.push([z[1] / 1e3, z[0] / 1e3, A.HSP[z[4]][(h01(j, i) * 3) | 0], A.HSZ[z[4]] * 0.415, 1]); if (P.hall && !vp && m > 0.3) D.push([P.hall[1] / 1e3, P.hall[0] / 1e3, 'u' + (k === 5 ? 4 : k), (k > 5 ? 60 : 46) * 0.415, 1]);
      D.sort((a, b) => a[0] - b[0]); X.globalAlpha = cr * (spr ? 1 : 0.92); for (const t of D) { const r = t[3] * m; if (r > 0.9) A.fit(t[2], x + t[1] * m, y + t[0] * m, r); }
    }
    X.restore(); return cr;
  }
  /** 邊緣淡掉的整張圖：底加上這一年的東西，換年才重做 */
  function soft(e) { const k = e.got + (e.over ? 1 : 0); if (e.sk === k && e.soft) return e.soft; const c = e.soft || (e.soft = mk(RW, RH)), x = c.getContext('2d'); x.globalCompositeOperation = 'source-over'; x.clearRect(0, 0, RW, RH); x.drawImage(e.base, 0, 0); if (e.over) x.drawImage(e.over, 0, 0); x.globalCompositeOperation = 'destination-in'; if (!e.fm) { const f = (e.fm = mk(180, 120)), z = f.getContext('2d'), im = z.createImageData(180, 120); for (let j = 0; j < 120; j++) for (let i = 0; i < 180; i++) { const d = Math.min(i + 0.5, 179.5 - i, j + 0.5, 119.5 - j), n = (h01(i >> 2, j >> 2) - 0.5) * 5; im.data[(j * 180 + i) * 4 + 3] = 255 * ss(1, 15, d + n * ss(0, 6, d)); } z.putImageData(im, 0, 0); } x.imageSmoothingQuality = 'high'; x.drawImage(e.fm, 0, 0, RW, RH); e.sk = k; return c; }

  // ---------- 這一點是什麼 ----------
  /** 城中心往東 x 公尺、往南 y 公尺，是哪一塊地；沒有就 -1 */
  function lotAt(e, x, y) { const P = e?.P; if (!P) return -1; for (const i of P.grid.get(Math.floor(x / 200) + ',' + Math.floor(y / 200)) || []) if (Burg.inside(e.M.plots[i].p, x * 1e3, y * 1e3)) return i; return -1; }
  const vname = (e, n, mart) => Burg.vname(e.M, n, mart);
  function about(e, i) {
    const P = e.P, q = e.M.plots[i], z = size(e.c, e.y), ha = q.a / 1e4, r = [['大小', `${ha.toFixed(1)} 公頃`]]; let t = Burg.title(P, i); if (i === e.tomb.i) t = Burg.YNAME[e.tomb.k]; else if (i === e.tomb.big?.[0]) t = '當家的大墓';
    const n = q.w === 3 && P.st[i] === 2 ? Burg.houses(e.M, P, i).length : P.n[i], v = q.w === 1 ? P.vil.find((d) => d[0] === i) : null; if (v) { t = vname(e, q.v, v[1]); if (v[1]) r.push(['市鎮', '附近十幾個村子來這裡趕集']); r.push(['住在這裡', `約 ${z.vs} 人`]); } else if (q.w === 2 && P.use[i]) r.push(['誰在種', vname(e, q.v, q.v % 12 === 1 && P.k > 1)]);
    if (n) r.push(['房子', `${n} 間`]); if (q.w !== 3 || !n) r.push(['高出河面', `${(q.h / 1000).toFixed(1)} 公尺`]); const d = Math.hypot(q.c[0] - e.M.town[0], q.c[1] - e.M.town[1]) / 1e6; if (d > 0.3) r.push(['離城', `${d.toFixed(1)} 公里，走路${d < 4.8 ? ` ${Math.max(1, Math.round(d * 12.5))} 分鐘` : `約 ${(d / 4.8).toFixed(1)} 小時`}`]); return { t, r, n };
  }
  function init(o) { A = o; LC = LandCore({ sha4: (t) => Join.h32(t), need: (q, c) => { if (!q) throw Error(c); } }); LC.init({ ...o.land, VL: o.BV }); }
  return Object.assign(S, { init, size, bg, spec, words, ent, work, draw, under, lotAt, about, vname, roofs, ents, get LC() { return LC; } });
})();
