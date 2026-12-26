/* 地圖上的氣候：畫氣溫、雨、雪、一年幾熟；氣候台（改哪幾年、哪裡、冷多少、雨多少）；改了以後先看收成，再真的重算天災、人口和國家。
   規則在 climate_core.js（和 src/climate_candidate.py 相同），重算交給 desk.js 的背景程式。這裡不改任何歷史檔。 */
window.Clim = (() => {
  'use strict';
  const C = window.ClimateCore,
    S = { mode: 't', m: 7, J: null, im: null, near: null, K: null, K0: null, sig: '', tab: 'edit', st: '', p: 0, out: null, deep: false, orig: null, cmp: null, at: null };
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; };
  const A = () => window.__map, D_ = (a, b) => Math.floor(a / b), T16 = 32768, N = 573;
  const deg = (v, s) => { const x = (Math.abs(v) / 10).toFixed(1).replace(/\.0$/, ''); return s ? `${v < 0 ? '−' : ''}${x} 度` : `${x} 度`; };
  const yn = (y) => A().yname(y), L_ = () => window.RuleDesk?.extra?.().clim || window.RuleStore?.now?.()?.clim || [];

  /* ---------- 資料 ---------- */
  let wait = null;
  const make = (L) => C.make(S.J, A().hist(), { riv: A().dz0().riv, chill: S.J.chill }, L);
  /** 第一次用到才讀：每縣十二個月的溫和雨（climate.json）、整片的底圖（clim.webp） */
  const load = () => (wait ??= (async () => {
    const [j, b] = await Promise.all([fetch('climate.json').then((r) => r.json()), fetch('clim.webp').then((r) => r.blob())]);
    const m = await createImageBitmap(b, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), c = el('canvas'); c.width = m.width; c.height = m.height; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(m, 0, 0);
    S.W = m.width / 8; S.H = m.height / 3; const d = x.getImageData(0, 0, m.width, m.height).data, n = S.W * S.H; S.T = []; S.P = [];
    for (let k = 0; k < 12; k++) { const t = new Float32Array(n), p = new Float32Array(n), ox = (k % 4) * S.W, oy = (k >> 2) * S.H; for (let i = 0; i < n; i++) { const X = i % S.W, Y = (i / S.W) | 0, a = ((oy + Y) * m.width + ox + X) * 4, b_ = ((oy + Y) * m.width + ox + 4 * S.W + X) * 4; t[i] = d[a] * 4 - 500; p[i] = (d[b_] / 6) ** 2; } S.T.push(t); S.P.push(p); }
    S.J = j; S.K0 = make([]); fresh(); A()?.redraw?.(); return S;
  })().catch((e) => { wait = null; throw e; }));
  const ok = () => !!S.K;
  /** 改法換了，就換一份氣候 */
  function fresh() { const L = L_(), k = JSON.stringify(L); if (S.J && (k !== S.sig || !S.K)) { S.K = L.length ? make(L) : S.K0; S.sig = k; S.im = null; S.cmp = null; S.grid = null; } return S.K; }
  const core = async (L) => (await load(), make(L));
  const applied = () => window.RuleStore?.now?.()?.clim?.length > 0;
  const pending = () => L_().length > 0 && JSON.stringify(L_()) !== JSON.stringify(window.RuleStore?.now?.()?.clim || []);
  const cl = (y) => Math.max(-4000, Math.min(3000, y));

  /* ---------- 顏色 ---------- */
  const TC = [[-300, 66, 36, 92], [-200, 70, 74, 148], [-100, 78, 126, 180], [0, 150, 190, 204], [50, 196, 212, 196], [100, 214, 214, 160], [150, 226, 204, 118], [200, 228, 172, 82], [250, 214, 124, 58], [300, 184, 68, 44], [350, 126, 28, 34]],
    PC = [[0, 206, 176, 122], [10, 214, 194, 142], [30, 206, 206, 150], [60, 160, 192, 140], [100, 104, 170, 140], [160, 62, 138, 150], [250, 44, 100, 142], [400, 44, 62, 118], [700, 58, 34, 86]],
    PY = PC.map(([v, ...c]) => [v * 8, ...c]);
  const ramp = (T, v) => { if (v <= T[0][0]) return T[0].slice(1); for (let i = 1; i < T.length; i++) if (v < T[i][0]) { const a = T[i - 1], b = T[i], f = (v - a[0]) / (b[0] - a[0]); return [1, 2, 3].map((k) => a[k] + (b[k] - a[k]) * f); } return T.at(-1).slice(1); };
  const hex = (c) => `rgb(${c.map((v) => Math.round(v)).join(',')})`;
  const KC = ['#2f7d5a', '#7fa84e', '#c9b458', '#cf9a4c', '#c98a5e', '#6f8fa6', '#9aa0b0'], HC = ['#6b5a48', '#b98a4a', '#c9b458', '#7fa84e', '#2f7d5a'];
  const EC = [[600, '#7c2f28', '少四成以上'], [800, '#b8543a', '少兩到四成'], [930, '#d99a5e', '少一到兩成'], [980, '#e6cf9a', '少一點'], [1021, '#cfcab4', '差不多'], [1071, '#b9cf9a', '多一點'], [1201, '#7fae72', '多一到兩成'], [1e9, '#2f7d5a', '多兩成以上']];
  const MODES = [['t', '氣溫'], ['p', '雨'], ['s', '雪和冰'], ['k', '氣候帶'], ['h', '一年幾熟'], ['e', '改了差多少']];

  /* ---------- 整片的底圖：四分之一度一格 ---------- */
  const EL = (lat, lon, e) => { const w = e.w; if (w[0] === 'all') return 1000; if (w[0] === 'lat') return Math.max(0, Math.min(1000, Math.min(lat - w[1], w[2] - lat) * 25 + 1000)); if (w[0] === 'at') { const s = A().hist().site[w[1]], la = 900 - (s[1] / 16384) * 1800, lo = (s[0] / T16) * 3600 - 1800, d = Math.hypot(((lon - lo) / 10) * Math.cos((((lat + la) / 20) * Math.PI) / 180), (lat - la) / 10) * 111.2; return Math.max(0, Math.min(1000, ((w[2] * 1.5 - d) * 2000) / Math.max(1, w[2]))); } return null; };
  function nearest() { if (S.near) return S.near; const o = new Int16Array(S.W * S.H), s = A().hist().site; for (let y = 0; y < S.H; y += 2) for (let x = 0; x < S.W; x += 2) { const u = ((66 + x / 4 + 180) / 360) * T16, v = ((90 - (57 - y / 4)) / 180) * 16384, k = Math.cos(((57 - y / 4) * Math.PI) / 180); let b = 1e12, c = 0; for (let i = 0; i < N; i++) { const dx = (s[i][0] - u) * k, dy = s[i][1] - v, d = dx * dx + dy * dy; if (d < b) { b = d; c = i; } } for (const [a, b_] of [[0, 0], [1, 0], [0, 1], [1, 1]]) if (x + a < S.W && y + b_ < S.H) o[(y + b_) * S.W + x + a] = c; } return (S.near = o); }
  /** 每一列緯度：這一年比測站那三十年冷多少（十分之一度），雨是幾倍 */
  function field(y, mine = true) {
    const K = S.K0, J = S.J, t = new Float32Array(S.W * S.H), p = new Float32Array(S.W * S.H).fill(1), L = mine ? S.K.L.filter((e) => e.a <= y && y < e.b) : [], i = Math.max(0, Math.min(699, D_(y + 4000, 10))), f = Math.max(0, Math.min(10, y + 4000 - i * 10)), [a, b] = J.c.map((q) => (q[i] * (10 - f) + q[i + 1] * f) / 10), nr = L.some((e) => e.w[0] === 'c') ? nearest() : null;
    const ks = L.map((e) => { const r = Math.max(1, Math.min(20, D_(e.b - e.a, 4))); return Math.min(1000, ((y - e.a + 5) * 1000) / r, ((e.b - y) * 1000) / r) / 1000; }), W0 = K.wetr(D_(N, 2), y), mon0 = Math.max(1, J.mon[D_(N, 2)]);
    for (let r = 0; r < S.H; r++) { const lat = 570 - r * 2.5, amp = 1 + (Math.max(0, Math.min(450, Math.abs(lat) - 150)) * 4) / 3000, k = Math.max(0, Math.min(1, (Math.abs(lat) - 150) / 300)), d = ((a * (1 - k) + b * k) * amp) / 10 - (J.ref * amp) / 10;
      for (let c = 0; c < S.W; c++) { const lon = 660 + c * 2.5, j = r * S.W + c; let dt = d, m = 1; const mb = Math.max(0, 1 - Math.abs(lat / 10 - 39) / 9) * Math.max(0, Math.min(1, (lon / 10 - 88) / 8, (132 - lon / 10) / 8)); m += (W0 / mon0) * Math.max(0.12, mb);
        for (let q = 0; q < L.length; q++) { const e = L[q], w = (EL(lat, lon, e) ?? S.K.wt[S.K.L.indexOf(e)][nr[j]]) * ks[q] / 1000; if (w) { dt += (e.t || 0) * w; m *= 1 + ((e.p || 0) / 1000) * w; } } t[j] = dt; p[j] = Math.max(0.05, Math.min(4, m)); } }
    return { t, p };
  }
  function image(y) {
    const K = fresh(), key = [S.mode, S.m, y, S.sig].join('|'); if (S.im?.key === key) return S.im.c; const g = S.im?.y === y + S.sig ? S.im.g : field(y), c = S.im?.c || el('canvas'); c.width = S.W; c.height = S.H; const x = c.getContext('2d'), I = x.createImageData(S.W, S.H), d = I.data, n = S.W * S.H, m = S.m, all = m === 12;
    const ramps = (T, lo, hi) => { const o = new Uint8Array(1024 * 3); for (let i = 0; i < 1024; i++) o.set(ramp(T, lo + ((hi - lo) * i) / 1023).map(Math.round), i * 3); return o; };
    if (S.mode === 't' || S.mode === 'p') {
      const te = S.mode === 't', T = te ? TC : all ? PY : PC, lo = T[0][0], hi = T.at(-1)[0], lut = ramps(T, lo, hi);
      for (let i = 0; i < n; i++) { let v = 0; if (all) { for (let k = 0; k < 12; k++) v += te ? S.T[k][i] / 12 : S.P[k][i]; } else v = te ? S.T[m][i] : S.P[m][i]; v = te ? v + g.t[i] * (all ? 1 : m === 11 || m < 2 ? 1.25 : m > 4 && m < 8 ? 0.8 : 0.975) : v * g.p[i]; const q = Math.max(0, Math.min(1023, Math.round(((v - lo) / (hi - lo)) * 1023))) * 3, j = i * 4; d[j] = lut[q]; d[j + 1] = lut[q + 1]; d[j + 2] = lut[q + 2]; d[j + 3] = 255; }
    } else { // 雪：前八個月積起來、化掉的
      const mm = all ? 0 : m; for (let i = 0; i < n; i++) { let s = 0; for (let b = 7; b >= 0; b--) { const k = (mm - b + 12) % 12, t = S.T[k][i] + g.t[i] * (k === 11 || k < 2 ? 1.25 : k > 4 && k < 8 ? 0.8 : 0.975), w = b ? 1 : 0.5, r = S.P[k][i] * g.p[i]; if (t < 5) s += r * w * Math.min(1, (15 - t) * 0.02) * 0.8; else s = Math.max(0, s - (t - 5) * 3 * w); } const j = i * 4, a = Math.min(1, s / 26); d[j] = 238; d[j + 1] = 244; d[j + 2] = 248; d[j + 3] = Math.round(a ** 0.6 * 245); }
    }
    x.putImageData(I, 0, 0); S.im = { key, c, g, y: y + S.sig }; return c;
  }
  /** 地圖塗色（app.js 的 land() 呼叫）。攤平時畫整片的底圖，用陸地當框；球面上一縣一色 */
  function paint(paint_, al, y, { X, flat, clip, rivers }) {
    if (!S.K) { load().catch((e) => console.warn(e)); return; } y = cl(y); const m = S.mode, K = fresh();
    if (flat && 'tps'.includes(m)) {
      const c = image(y), u0 = ((66 + 180) / 360) * T16, u1 = ((152 + 180) / 360) * T16, v0 = ((90 - 57) / 180) * 16384, v1 = ((90 + 12) / 180) * 16384;
      X.save(); clip(); if (m === 's') { X.globalAlpha = al * 0.62; X.fillStyle = '#6f7a5c'; X.fillRect(u0, v0, u1 - u0, v1 - v0); } X.globalAlpha = al * (m === 's' ? 1 : 0.8); X.imageSmoothingEnabled = true; X.imageSmoothingQuality = 'high'; X.drawImage(c, u0, v0, u1 - u0, v1 - v0); X.restore();
      if (m === 's') { const k = S.m === 12 ? 0 : S.m; rivers(`ice${k}${S.sig.length}|${y}`, (c_) => K.ice(c_, y, k), al); } return;
    }
    const g = grid(y), key = `cm${m}${S.m}${y}${S.sig.length}`;
    if (m === 'k') KC.forEach((c, i) => paint_(key + i, (j) => g.k[j] === i, c, al * 0.74)); else if (m === 'h') HC.forEach((c, i) => paint_(key + i, (j) => g.h[j] === i, c, al * 0.74)); else if (m === 'e') EC.forEach(([, c], i) => paint_(key + i, (j) => EC.findIndex((q) => g.e[j] < q[0]) === i, c, al * 0.78));
    else { const v = (j) => { const [T, R] = K.year(j, y), k = S.m; return m === 't' ? (k === 12 ? T.reduce((a, b) => a + b) / 12 : T[k]) : m === 'p' ? (k === 12 ? R.reduce((a, b) => a + b) / 8 : R[k]) : K.snow(T, R, k === 12 ? 0 : k, 500); }, T = m === 't' ? TC : m === 'p' ? PC : [[0, 111, 122, 92], [1, 150, 160, 150], [10, 205, 212, 214], [40, 240, 245, 248]], V = Array.from({ length: N }, (_, j) => v(j)); T.forEach((q, i) => paint_(key + i, (j) => (i === 0 || V[j] >= q[0]) && (i === T.length - 1 || V[j] < T[i + 1][0]), hex(q.slice(1)), al * 0.76)); }
  }
  /** 這一年每一縣的氣候帶、一年幾熟、差多少 */
  function grid(y) { const K = fresh(), k = y + S.sig; if (S.grid?.key === k) return S.grid; const o = { key: k, k: [], h: [], e: [], T: [], R: [] }; for (let c = 0; c < N; c++) { const [T, R] = K.year(c, y), [g, w] = K.cap(c, y); o.k.push(K.kind(T, R)); o.h.push(K.harvest(g, w)); o.e.push(K.L.length ? K.food(c, y) : 1000); } return (S.grid = o); }
  function legend() {
    const m = S.mode; if (m === 'k') return C.KIND.map((n, i) => ['f', KC[i], n]); if (m === 'h') return C.CROP.map((n, i) => ['f', HC[i], n]); if (m === 'e') return EC.map(([, c, n]) => ['f', c, n]);
    if (m === 's') return [['f', '#eef4f8', '積雪'], ['f', '#a9b3a6', '薄薄一層'], ['f', '#6f7a5c', '沒有雪'], ['l', '#f2fbff', '結冰的河']];
    return m === 't' ? [-200, -100, 0, 100, 200, 300].map((v) => ['f', hex(ramp(TC, v)), `${v / 10} 度`.replace('-', '−')]) : (S.m === 12 ? [80, 240, 480, 800, 1280, 2000] : [10, 30, 60, 100, 160, 250]).map((v) => ['f', hex(ramp(S.m === 12 ? PY : PC, v)), v + ' 毫米']);
  }
  const mon = (m = S.m) => (m === 12 ? '全年' : `${m + 1} 月`);
  const unit = () => `${{ t: mon() + '平均', p: `${mon()}下多少`, s: mon(S.m === 12 ? 0 : S.m), k: '照溫度和雨分', h: '照溫度和雨算，沒算田在哪', e: L_().length ? '養得活的人' : '還沒改氣候，都一樣' }[S.mode]}${pending() ? '，照你改的畫' : applied() ? '，改過的那一版' : ''}`;
  const slide = () => (['t', 'p', 's'].includes(S.mode) ? `<label class="cmon"><input type="range" min="0" max="12" step="1" value="${S.m}" data-clim="m" aria-label="月份"><output>${mon()}</output></label>` : '');
  document.addEventListener('input', (e) => { if (e.target?.dataset?.clim !== 'm') return; S.m = +e.target.value; e.target.nextElementSibling.textContent = mon(); A().redraw(); A().paint(); clearTimeout(S.lt); S.lt = setTimeout(() => A().sync(), 120); });
  function mode(k) { S.mode = k; if (!S.K) load().then(() => A().sync()).catch(() => A().toast('氣候資料沒有讀到，重新整理再試。')); }

  /* ---------- 圖 ---------- */
  const NS = (w, h, x, l) => `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${l}">${x}</svg>`;
  /** 一縣十二個月：柱子是雨，線是溫度 */
  function months(c, y) {
    const K = fresh(), [T, R] = K.year(c, y), [T0, R0] = S.K0.year(c, y), ch = K.L.length && !K.same(c, y), W = 440, H = 176, l = 34, r = 38, b = 24, bw = (W - l - r) / 12, pm = Math.max(200, ...R, ...R0) * 1.05, lo = Math.min(-100, ...T, ...T0) - 20, hi = Math.max(300, ...T, ...T0) + 20, X = (i) => l + bw * (i + 0.5), Yt = (v) => 12 + ((H - b - 12) * (hi - v)) / (hi - lo), Yp = (v) => H - b - ((H - b - 12) * v) / pm, line = (q) => q.map((v, i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)} ${Yt(v).toFixed(1)}`).join('');
    const now = (window.__map.st.lens === 'clim' && S.m < 12 ? S.m : -1); return NS(W, H, `${now >= 0 ? `<rect x="${X(now) - bw / 2}" y="8" width="${bw}" height="${H - b - 8}" fill="rgba(120,80,30,.13)"/>` : ''}<path d="M${l} ${Yt(0)}H${W - r}" stroke="rgba(60,90,120,.4)" stroke-dasharray="3 3"/><text x="${l - 4}" y="${Yt(0) + 4}" text-anchor="end">0</text><text x="${l - 4}" y="${Yt(200) + 4}" text-anchor="end">20</text>${lo < -200 ? `<text x="${l - 4}" y="${Yt(-200) + 4}" text-anchor="end">−20</text>` : ''}<text x="${l - 4}" y="10" text-anchor="end">度</text><text x="${W - r + 4}" y="10">毫米</text><text x="${W - r + 4}" y="${Yp(pm / 2) + 4}">${Math.round(pm / 20) * 10}</text>${R.map((v, i) => `${ch ? `<rect x="${X(i) - bw * 0.36}" y="${Yp(R0[i])}" width="${bw * 0.72}" height="${H - b - Yp(R0[i])}" fill="none" stroke="#6f8796" stroke-dasharray="2 2"/>` : ''}<rect x="${X(i) - bw * 0.32}" y="${Yp(v)}" width="${bw * 0.64}" height="${Math.max(0, H - b - Yp(v))}" fill="${T[i] < 5 ? '#b7c9d6' : '#4f8aa6'}"/><text x="${X(i)}" y="${H - 7}" text-anchor="middle">${i + 1}</text>`).join('')}${ch ? `<path d="${line(T0)}" fill="none" stroke="#8a7f70" stroke-width="1.6" stroke-dasharray="4 3"/>` : ''}<path d="${line(T)}" fill="none" stroke="#b23a22" stroke-width="2.6"/>${T.map((v, i) => `<circle cx="${X(i)}" cy="${Yt(v)}" r="2.6" fill="#b23a22"/>`).join('')}`, '每個月的溫度和雨');
  }
  const YT = [-4000, -3000, -2000, -1000, 1, 1000, 2000, 3000];
  /** 七千年的冷暖：灰線是原本，紅線是改過的 */
  function curve(c, y, W = 620, H = 168) {
    const K = fresh(), l = 36, r = 10, b = 22, X = (v) => l + ((W - l - r) * (v + 4000)) / 7000, st = 10, Y = Array.from({ length: 701 }, (_, i) => -4000 + i * st), ref = D_(S.J.ref * K.amp[c], 1000), a = Y.map((v) => S.K0.real(c, v) - ref), z = Y.map((v, i) => a[i] + K.edit(c, v)[0]), lo = Math.min(-60, ...z) - 15, hi = Math.max(60, ...z, ...a) + 15, YY = (v) => 8 + ((H - b - 8) * (hi - v)) / (hi - lo), P = (q) => q.map((v, i) => `${i ? 'L' : 'M'}${X(Y[i]).toFixed(1)} ${YY(v).toFixed(1)}`).join(''), step = hi - lo > 900 ? 400 : hi - lo > 450 ? 200 : hi - lo > 220 ? 100 : 50, ticks = []; for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) ticks.push(v);
    return NS(W, H, `${K.L.map((e, i) => (K.wt[i][c] ? `<rect x="${X(e.a)}" y="6" width="${Math.max(2, X(e.b) - X(e.a))}" height="${H - b - 6}" fill="${e.t < 0 || (!e.t && e.p > 0) ? 'rgba(60,110,160,.14)' : 'rgba(180,80,30,.14)'}"/>` : '')).join('')}${ticks.map((v) => `<path d="M${l} ${YY(v)}H${W - r}" stroke="rgba(80,50,20,${v ? 0.14 : 0.45})"/><text x="${l - 5}" y="${YY(v) + 4}" text-anchor="end">${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v / 100)}</text>`).join('')}${YT.map((v) => `<text x="${X(v)}" y="${H - 5}" text-anchor="${v === -4000 ? 'start' : v === 3000 ? 'end' : 'middle'}">${v < 0 ? '前 ' + -v : v}</text>`).join('')}<path d="${P(a)}" fill="none" stroke="${K.L.length ? '#8a7f70' : '#8f4a1c'}" stroke-width="${K.L.length ? 1.4 : 2}"/>${K.L.length ? `<path d="${P(z)}" fill="none" stroke="#b23a22" stroke-width="2.2"/>` : ''}<path d="M${X(cl(y))} 4V${H - b}" stroke="#2f6f7d" stroke-width="1.6"/><path d="M${X(cl(y)) - 4} 2h8l-4 6z" fill="#2f6f7d"/>`, '七千年的冷暖');
  }
  function curveBox(c, y, redo) { const d = el('div', 'ccv'); d.innerHTML = curve(c, y); d.title = '點一下，地圖就到那一年'; d.onclick = (e) => { const s = d.firstChild.getBoundingClientRect(), v = ((e.clientX - s.left) / s.width) * 620; A().setP(A().qat(cl(Math.round(((v - 36) / 574) * 7000 - 4000)))); A().sync(); setTimeout(redo, 60); }; return d; }

  /* ---------- 縣 ---------- */
  function facts(c, y) {
    const K = fresh(), [T, R] = K.year(c, y), [g, w, f] = K.cap(c, y), av = Math.round(T.reduce((a, b) => a + b) / 12), sum = R.reduce((a, b) => a + b), sn = [], ic = []; for (let m = 0; m < 12; m++) { if (K.snow(T, R, m, 500) > 2) sn.push(m); if (K.ice(c, y, m)) ic.push(m); } const d = K.real(c, y) - D_(S.J.ref * K.amp[c], 1000) + K.edit(c, y)[0]; return { T, R, g, w, f, av, sum, sn, ic, d, kind: K.kind(T, R), h: K.harvest(g, w) };
  }
  const span = (l) => { if (!l.length) return '沒有'; if (l.length === 12) return '一整年'; const o = [], s = new Set(l); for (const m of l) { if (s.has((m + 11) % 12)) continue; let e = m; while (s.has((e + 1) % 12)) e = (e + 1) % 12; o.push(e === m ? `${m + 1} 月` : `${m + 1} 月到 ${e + 1} 月`); } return o.join('、'); };
  // d 是百分之一度
  const cmpNow = (d) => ((d /= 10), Math.abs(d) < 1 ? '和 1961 到 1990 年差不多' : `比 1961 到 1990 年${d < 0 ? '冷' : '暖'} ${deg(d)}`);
  function rows(c, y) { if (!S.K) return [['氣候', '還在讀']]; y = cl(y); const f = facts(c, y), m = S.m; return [['氣候', C.KIND[f.kind]], [`${m === 12 ? '全年平均' : mon()}`, `${deg(m === 12 ? f.av : f.T[m], 1)}，${m === 12 ? f.sum : f.R[m]} 毫米`], ['這一年', cmpNow(f.d)], ['積雪', span(f.sn)], ['糧', C.CROP[f.h]], ...(S.K.L.length ? [['改了以後', pct(S.K.food(c, y))]] : [])]; }
  const pct = (v) => (v > 985 && v < 1015 ? '和原本差不多' : v < 1000 ? `養得活的人少 ${Math.round((1000 - v) / 10)}%` : `養得活的人多 ${Math.round((v - 1000) / 10)}%`);
  function tab(c, y, u) {
    if (!S.K) { const p = el('p', '', '正在讀氣候…'); load().then(u.redo).catch(() => (p.textContent = '氣候資料沒有讀到，重新整理再試。')); return [p]; }
    y = cl(y); S.at = c; const f = facts(c, y), K = S.K, d = el('div', 'rch'), hot = f.T.indexOf(Math.max(...f.T)), cold = f.T.indexOf(Math.min(...f.T)); d.innerHTML = months(c, y);
    const box = [el('p', 'say', `${C.KIND[f.kind]}。最熱 ${hot + 1} 月，平均 ${deg(f.T[hot], 1)}；最冷 ${cold + 1} 月，平均 ${deg(f.T[cold], 1)}。這一年${cmpNow(f.d)}。`), d, u.kv([['一年平均', deg(f.av, 1)], ['一年下雨', `${f.sum} 毫米`], ['夠不夠種', f.w >= 850 ? '雨水夠' : f.w >= 600 ? '夏天常缺一點水' : f.w >= 330 ? '要靠渠水或耐旱的作物' : '太乾，種不起來'], ['糧', C.CROP[f.h]], ['積雪', span(f.sn)], ['河結冰', span(f.ic)], ...(K.L.length ? [['改了以後', pct(K.food(c, y))]] : [])])];
    if (K.L.length && !K.same(c, y)) box.push(el('p', 'hint', '虛線是原本的，實線是你改過的。'));
    box.push(u.h4('七千年的冷暖', '點一下跳到那一年'), curveBox(c, y, u.redo), u.act([['改這一帶的氣候', () => open({ at: c }), 'hot'], ['在地圖上看', () => { Object.assign(A().st, { lens: 'clim', mode: 'year' }); A().chips(); A().sync(); u.redo(); }]])); return box;
  }

  /* ---------- 氣候台 ---------- */
  const mk = (a, b, t, p, w = ['all']) => ({ a, b, t, p, w });
  const PRE = () => { const y = cl(A().year()), z = Math.min(2990, y); return [
    ['小冰期沒有來', [mk(1300, 1850, 6, 0)], '1300 到 1850 年不變冷'], ['小冰期再冷兩度', [mk(1300, 1850, -20, 0)], '同樣那五百年，冷得更厲害'],
    ['四千年前的大旱沒有來', [mk(-2250, -1900, 0, 220, ['lat', 280, 430])], '前 2250 到前 1900 年，北方照常下雨'], ['季風一百年不來', [mk(1100, 1200, 0, -400, ['lat', 200, 450])], '1100 到 1200 年，北緯 20 到 45 度的雨少四成'],
    ['火山冬天三年', [mk(z, z + 3, -30, -150)], `從${yn(z)}起，冷三度，雨也少`], ['北方一直多三成雨', [mk(-4000, 3000, 0, 300, ['lat', 330, 480])], '七千年都這樣'],
    ['七千年都暖兩度', [mk(-4000, 3000, 20, 0)], ''], ['全球再暖三度', [mk(2027, 3000, 30, 50)], '2027 年起'], ['回到冰河時代', [mk(-4000, 3000, -60, -200)], '一直冷六度，雨少兩成']]; };
  const set = (L) => { window.RuleDesk.extra({ clim: C.check(L, N) }); fresh(); A().redraw(); A().paint(); if (A().st.lens === 'clim') A().sync(); };
  const where = (e) => { const w = e.w; if (w[0] === 'all') return '全部的地方'; if (w[0] === 'lat') { const h = { '330,480': '北方（北緯 33 到 48 度）', '230,330': '南方（北緯 23 到 33 度）', '-900,230': '熱帶（北緯 23 度以南）', '420,900': '草原和更北（北緯 42 度以北）' }[w.slice(1).join()]; return h || `北緯 ${w[1] / 10} 到 ${w[2] / 10} 度`; } if (w[0] === 'at') return `${A().cn(w[1])}方圓 ${w[2]} 公里`; return `${w.length - 1} 個縣`; };
  const how = (e) => [e.t && `${e.t < 0 ? '冷' : '暖'} ${deg(e.t)}`, e.p && `雨${e.p < 0 ? '少' : '多'} ${Math.abs(e.p / 10)}%`].filter(Boolean).join('，') || '沒有變';
  function card(e, i, u, redo) {
    const L = L_().map((v) => ({ ...v, w: [...v.w] })), d = el('div', 'cseg'), put = (o) => { Object.assign(L[i], o); try { set(L); } catch (x) { A().toast(x.message + '。'); } redo(); }, h = el('div', 'cs0'); h.append(el('b', '', how(e)), el('span', '', `${yn(e.a)}到${yn(e.b)}，${where(e)}`), u.btn('拿掉', () => { L.splice(i, 1); set(L); redo(); }, 'ln')); d.append(h);
    const yr = (n, v, f) => { const l = el('label', 'cyr'), x = el('input'); x.type = 'number'; x.min = -4000; x.max = 3000; x.step = 1; x.value = v; x.onchange = () => f(Math.max(-4000, Math.min(3000, Math.round(+x.value) || 0))); l.append(el('span', '', n), x); return l; }, y2 = el('div', 'cy2'); y2.append(yr('從', e.a, (v) => put({ a: Math.min(v, e.b - 1) })), yr('到', e.b, (v) => put({ b: Math.max(v, e.a + 1) })), el('small', '', '西元前寫負的')); d.append(y2);
    const sl = (n, v, mn, mx, st, t, f) => { const l = el('label', 'rsl'); l.append(el('span', '', n)); const x = el('input'); x.type = 'range'; x.min = mn; x.max = mx; x.step = st; x.value = v; const o = el('output', '', t(v)); x.oninput = () => (o.textContent = t(+x.value)); x.onchange = () => f(+x.value); l.append(x, o); return l; };
    d.append(sl('冷熱', e.t, -100, 100, 5, (v) => (v ? `${v < 0 ? '冷' : '暖'} ${deg(v)}` : '不變'), (v) => put({ t: v })), sl('雨', e.p, -900, 2000, 50, (v) => (v ? `${v < 0 ? '少' : '多'} ${Math.abs(v / 10)}%` : '不變'), (v) => put({ p: v })));
    const c = A().st.sel?.k === 'p' ? A().st.sel.id - 1 : e.w[0] === 'at' ? e.w[1] : S.at ?? 176, k = e.w[0] === 'at' ? 'at' : e.w.join(), P = [['all', '全部'], ['lat,330,480', '北方'], ['lat,230,330', '南方'], ['lat,-900,230', '熱帶'], ['lat,420,900', '草原以北'], ['at', `${A().cn(e.w[0] === 'at' ? e.w[1] : c)}一帶`]]; if (!P.some((q) => q[0] === k)) P.push([k, where(e)]);
    d.append(u.pills(P, k, (v) => put({ w: v === 'at' ? ['at', c, 600] : v.split(',').map((x, j) => (j ? +x : x)) }))); if (e.w[0] === 'at') { d.append(sl('方圓多遠', e.w[2], 100, 3000, 100, (v) => v + ' 公里', (v) => put({ w: ['at', e.w[1], v] }))); if (c !== e.w[1]) d.append(u.act([[`改成以${A().cn(c)}為中心`, () => put({ w: ['at', c, e.w[2]] })]])); } return d;
  }
  /** 改了以後，還沒重算之前就看得到的：收成、雪、河冰 */
  function instant(u, y) {
    const K = fresh(), L = K.L, o = []; if (!L.length) return [el('p', '', '還沒改氣候。先到「改氣候」加一段。')];
    const e0 = L.reduce((a, e) => (Math.abs(e.t) * 12 + Math.abs(e.p) > Math.abs(a.t) * 12 + Math.abs(a.p) ? e : a)), Y = L.some((e) => e.a <= y && y < e.b) ? y : Math.min(e0.b - 1, e0.a + Math.min(100, D_(e0.b - e0.a, 2))), g = grid(cl(Y)), pop = Array.from({ length: N }, (_, c) => Math.max(1, A().folks(c, Y))), tot = pop.reduce((a, b) => a + b), w = pop.reduce((a, p, c) => a + p * g.e[c], 0) / tot;
    const by = C.KIND.map((n, k) => { const q = [], K0 = S.K0; for (let c = 0; c < N; c++) { const [T, R] = K0.year(c, cl(Y)); if (K0.kind(T, R) === k) q.push(c); } const pp = q.reduce((a, c) => a + pop[c], 0); return { n, v: q.length, e: q.length ? Math.round(q.reduce((a, c) => a + pop[c] * g.e[c], 0) / Math.max(1, pp)) : 1000 }; }).filter((r) => r.v);
    const cnt = (K_) => { let s = 0, i = 0, h = [0, 0, 0, 0, 0]; for (let c = 0; c < N; c++) { const [T, R] = K_.year(c, cl(Y)), [a, b] = K_.cap(c, cl(Y)); s += K_.snow(T, R, 0, 500) > 2; i += K_.ice(c, cl(Y), 0); h[K_.harvest(a, b)]++; } return [s, i, ...h]; }, a = cnt(S.K0), b = cnt(K);
    o.push(el('p', 'say', `${yn(Y)}，${w > 995 && w < 1005 ? '整個天下的糧和原本差不多' : `整個天下養得活的人，${w < 1000 ? '少' : '多'}了大約 ${Math.max(1, Math.round(Math.abs(1000 - w) / 10))}%`}。糧少了，人不會馬上少；大約二、三十年才降到新的數目。`));
    const t = el('table', 'tb'); t.innerHTML = `<thead><tr><th>原本是</th><th>縣</th><th>養得活的人</th></tr></thead><tbody>${by.map((r) => `<tr><td>${r.n}</td><td>${r.v}</td><td class="${r.e < 985 ? 'dn' : r.e > 1015 ? 'up' : ''}">${r.e > 985 && r.e < 1015 ? '差不多' : `${r.e < 1000 ? '−' : '+'}${Math.round(Math.abs(1000 - r.e) / 10)}%`}</td></tr>`).join('')}</tbody>`; o.push(t);
    const v = (i, n) => [n, a[i] === b[i] ? `${a[i]} 個縣，沒有變` : `${a[i]} 個縣 → ${b[i]} 個縣`]; o.push(u.h4('田和雪'), u.kv([...C.CROP.map((n, i) => [i + 2, n]).filter(([i]) => a[i] || b[i]).map(([i, n]) => v(i, n)), v(0, '一月有積雪'), v(1, '一月河結冰')]));
    const z = g.e.map((e, c) => ({ n: A().cn(c), c, e, l: (pop[c] * (e - 1000)) / 1000 })).filter((r) => Math.abs(r.e - 1000) > 15).sort((p, q) => Math.abs(q.l) - Math.abs(p.l)).slice(0, 8); if (z.length) { o.push(u.h4('差最多的地方', '點開看')); const q = el('div', 'cgo'); for (const r of z) { const b_ = u.btn(`${r.n}　${r.e < 1000 ? '−' : '+'}${Math.round(Math.abs(1000 - r.e) / 10)}%`, () => A().goP(r.c)); q.append(b_); } o.push(q); }
    o.push(u.act([['在地圖上看差多少', () => { S.mode = 'e'; Object.assign(A().st, { lens: 'clim', mode: 'year' }); if (Y !== y) A().setP(A().qat(Y)); A().chips(); A().sync(); }, 'on'], ['接著算後果', () => { S.tab = 'res'; draw(); }, 'hot']])); return o;
  }

  /* ---------- 算後果：天災、人口、國家重跑一遍 ---------- */
  const tot = (Z, y) => { const B = S.base, i = A().qat(y); let s = 0; for (let c = 0; c < N; c++) { const e = Z.M[c], q = last(e, y), v = q ? window.Haz.heal(q[1], D_(y - q[0], 5) * 5, q[2]) : 1000; s += ((B[c][i] * v) / 1000) * (Z.cl ? C.lift(Z.cl[c], y) / 1000 : 1); } return s; };
  const last = (L, y) => { let lo = 0, hi = L.length; while (lo < hi) { const m = (lo + hi) >> 1; if (L[m][0] <= y) lo = m + 1; else hi = m; } return lo ? L[lo - 1] : null; };
  const WHY = { 1: '災後民心散了', 2: '國庫空了', 9: '被別國併走' };
  async function compare(O) {
    if (S.cmp?.O === O) return S.cmp; const H = A().hist(), rd = (j) => A().readDZ(j); S.orig ??= rd(await (await fetch('disaster.json')).json()); S.own0 ??= (await (await fetch('history.json')).json()).own;
    if (!S.base) { const Q = H.Y.length; S.base = Array.from({ length: N }, (_, c) => Array.from({ length: Q }, (_, i) => A().folks(c, H.Y[i]) / Math.max(1, A().dentZ(c, H.Y[i])) * 1000)); }
    const a = S.orig, b = rd(JSON.parse(O.files['disaster.json'])), Y = H.Y.filter((y) => y <= 2990), k = (Z) => { const o = {}; for (const e of Z.ev) o[e.k] = (o[e.k] || 0) + 1; return o; }, ls = (Z) => Z.lo.reduce((s, l) => s + (Math.min(3000, l[2]) - l[1]), 0);
    const h1 = JSON.parse(O.files['history.json']); let diff = 0; h1.own.forEach((v, c) => { if (JSON.stringify(v) !== JSON.stringify(S.own0[c])) diff++; });
    return (S.cmp = { O, Y, A: Y.map((y) => tot(a, y)), B: Y.map((y) => tot(b, y)), ka: k(a), kb: k(b), st: [a.st.length, b.st.length], lo: [ls(a), ls(b)], why: [a, b].map((Z) => { const o = {}; for (const d of Z.st) o[d[4]] = (o[d[4]] || 0) + 1; return o; }), diff });
  }
  /** 人口比原本多或少幾成：往下是少，往上是多 */
  function popc(z) {
    const W = 620, H = 168, l = 44, b = 22, q = z.B.map((v, i) => (v / z.A[i] - 1) * 100), m = Math.max(2, ...q.map(Math.abs)) * 1.1, X = (y) => l + ((W - l - 8) * (y + 4000)) / 7000, Y = (v) => 8 + ((H - b - 8) * (m - v)) / (2 * m), st = m > 45 ? 25 : m > 18 ? 10 : m > 8 ? 5 : m > 3.5 ? 2 : 1, T = []; for (let v = -Math.floor(m / st) * st; v <= m; v += st) T.push(v);
    const P = q.map((v, i) => `${i ? 'L' : 'M'}${X(z.Y[i]).toFixed(1)} ${Y(v).toFixed(1)}`).join('');
    return NS(W, H, `${T.map((v) => `<path d="M${l} ${Y(v)}H${W - 8}" stroke="rgba(80,50,20,${v ? 0.14 : 0.5})"/><text x="${l - 5}" y="${Y(v) + 4}" text-anchor="end">${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v)}%</text>`).join('')}${YT.map((v) => `<text x="${X(v)}" y="${H - 5}" text-anchor="${v === -4000 ? 'start' : v === 3000 ? 'end' : 'middle'}">${v < 0 ? '前 ' + -v : v}</text>`).join('')}<path d="${P}L${X(z.Y.at(-1))} ${Y(0)}L${X(z.Y[0])} ${Y(0)}z" fill="rgba(178,58,34,.2)"/><path d="${P}" fill="none" stroke="#b23a22" stroke-width="2.2"/>`, '總人口比原本多或少幾成');
  }
  /** 「算後果」這一塊，氣候台和軍隊共用。u 是畫面零件，redo 是重畫 */
  function after(u, redo) {
    const D = window.RuleDesk, X = D.extra(), o = [], n = X.clim.length + X.war.length + D.n(), now = window.RuleStore.now(), O = D.out();
    if (!n && !now) return [el('p', '', '還沒改任何東西，所以沒有後果可以算。')];
    const l = []; if (X.clim.length) l.push(['改了的氣候', X.clim.map((e) => `${yn(e.a)}到${yn(e.b)}，${where(e)}，${how(e)}`).join('；')]); if (X.war.length) l.push(['寫進歷史的仗', X.war.map((e) => `${yn(e.y)}，${A().pname(e.to)}拿下${e.c.length > 1 ? A().cn(e.c[0]) + `等 ${e.c.length} 個縣` : A().cn(e.c[0])}`).join('；')]); if (D.n()) l.push(['規則台改的數字', `${D.n()} 個`]); if (l.length) o.push(u.kv(l));
    if (X.war.length) o.push(u.act(X.war.map((e, i) => [`拿掉${yn(e.y)}那一仗`, () => { D.extra({ war: X.war.filter((_, j) => j !== i) }); redo(); }])));
    if (D.same()) o.push(el('p', 'say', '地圖現在就是改過的這一版。'));
    else if (n) {
      if (D.busy()) { const b = el('div', 'cbar'); b.innerHTML = `<i style="width:${Math.round(S.p * 100)}%"></i>`; o.push(el('p', 'say', S.st || '正在算…'), b, u.act([['停下來', () => (D.stop(), redo())]])); }
      else if (!O) o.push(el('p', 'say', '按下去，天災、人口、科技和每一國的興亡從前 4000 年重跑一遍。在這台電腦上算，不會動到原本的歷史。'), u.pills([[false, `只算天災、人口、國家（${D.time(false)}）`], [true, `連買賣、語言、文字也算（${D.time(true)}）`]], S.deep, (v) => { S.deep = v; redo(); }), u.act([['開始算', () => { S.p = 0; S.st = ''; D.go(S.deep); redo(); }, 'hot']]), S.err ? el('p', 'hint', `上一次沒有算完：${S.err}。可以再按一次。`) : '');
      else {
        const box = el('div'); o.push(box); const show = (z) => { const g = el('div', 'rch'); g.innerHTML = popc(z); const t = el('table', 'tb'), r = (n_, a, b, f = (v) => v) => (f(a) === f(b) ? `<tr><td>${n_}</td><td>${f(a)}</td><td>一樣</td></tr>` : `<tr><td>${n_}</td><td>${f(a)}</td><td class="x">${f(b)}</td></tr>`), at = (y) => z.Y.reduce((m, v, i) => (Math.abs(v - y) < Math.abs(z.Y[m] - y) ? i : m), 0), big = (v) => A().big(v) + '人', ys = [-2000, 200, 1300, 1800, 2026].map(at), dmin = z.B.map((v, i) => v / z.A[i]).reduce((m, v, i, a) => (Math.abs(Math.log(v)) > Math.abs(Math.log(a[m])) ? i : m), 0);
          t.innerHTML = `<thead><tr><th></th><th>原本</th><th>改過</th></tr></thead><tbody>${ys.map((i) => r(`${yn(z.Y[i])}的人口`, Math.round(z.A[i]), Math.round(z.B[i]), big)).join('')}${S.orig.kind.map(([, n_], k) => (z.ka[k] || z.kb[k] ? r(n_, z.ka[k] || 0, z.kb[k] || 0, (v) => v + ' 場') : '')).join('')}${r('一共換過幾朝', z.st[0], z.st[1], (v) => v + ' 朝')}${r('因為災後民心散了而亡', z.why[0][1] || 0, z.why[1][1] || 0, (v) => v + ' 次')}${r('因為國庫空了而亡', z.why[0][2] || 0, z.why[1][2] || 0, (v) => v + ' 次')}${r('沒有人管的年頭，各縣加起來', z.lo[0], z.lo[1], (v) => v.toLocaleString('en-US') + ' 年')}</tbody>`;
          const q = z.B[dmin] / z.A[dmin]; box.append(el('p', 'say', `差最多的時候是${yn(z.Y[dmin])}：人口${Math.abs(q - 1) < 0.005 ? '幾乎一樣' : `${q < 1 ? '少' : '多'}了 ${Math.max(1, Math.round(Math.abs(q - 1) * 100))}%`}。${z.diff ? `有 ${z.diff} 個縣，歸誰管的歷史不一樣了。` : '每個縣歸誰管，沒有變。'}`), g, el('p', 'ckey', '總人口比原本多或少百分之幾。'), t, el('p', 'hint', '改一個地方，後面抽籤的結果也會跟著換，所以小差別不一定是你改的那件事造成的，看大的方向就好。'), u.act([['換到地圖上', async (e) => { e.target.disabled = true; e.target.textContent = '正在換…'; try { await D.swap(); } catch (x) { e.target.textContent = '換不上去'; A().toast('這個瀏覽器不讓網頁存東西（可能是無痕模式），所以換不到地圖上。'); } }, 'hot'], ['不換，再改', () => { S.tab = 'edit'; D.extra({}); redo(); }]])); };
        compare(O).then(show).catch((e) => box.append(el('p', '', '比較沒有做出來：' + e.message)));
      }
    }
    if (now) o.push(u.h4('地圖上的這一版'), el('p', '', now.clim?.length || now.war?.length ? `地圖現在是改過的：${[now.clim?.length && `${now.clim.length} 段氣候`, now.war?.length && `${now.war.length} 場仗`, Object.keys(now.set).length && `${Object.keys(now.set).length} 個數字`].filter(Boolean).join('、')}。` : '地圖現在是規則台改過的那一版。'), u.act([['換回原本的歷史', async (e) => { e.target.disabled = true; await RuleStore.clear(); D.extra({ clim: [], war: [] }); location.reload(); }]]));
    return o.filter(Boolean);
  }
  let hooked = 0;
  const views = new Set();
  function hook() { if (hooked++ || !window.RuleDesk) return; RuleDesk.on((m) => { if (m.t === 'say') S.st = `${m.a}。${m.b}。`; if (m.t === 'p') { S.p = m.p; document.querySelectorAll('.cbar i').forEach((i) => (i.style.width = Math.round(m.p * 100) + '%')); return; } if (m.t === 'fail') S.err = m.m; if (m.t === 'done') S.err = null; if (m.t === 'bar') fresh(); clearTimeout(S.ht); S.ht = setTimeout(() => views.forEach((f) => f()), 40); }); }

  let w = null;
  function open(o = {}) {
    const U = Shell.kit; w = Shell.win('clim', { side: 'right', w: 660, title: '氣候', front: 1 }); w.b.classList.add('clm'); hook(); views.add(draw); if (o.tab) S.tab = o.tab;
    if (!S.K) { U.fill(w, el('p', '', '正在讀氣候…')); return load().then(() => open(o)).catch(() => U.fill(w, el('p', '', '氣候資料沒有讀到，重新整理再試。'))); }
    if (o.at >= 0) { S.at = o.at; const y = cl(A().year()), b = Math.min(3000, y + 100); S.tab = 'edit'; const L = L_(); if (!L.some((e) => e.w[0] === 'at' && e.w[1] === o.at)) set([...L, mk(Math.min(y, 2990), Math.max(Math.min(y, 2990) + 1, b), -10, -200, ['at', o.at, 600])]); }
    draw(); Shell.rail?.();
  }
  function draw() {
    if (!w || w.e.hidden || !S.K) return; const U = Shell.kit, y = cl(A().year()), c = A().st.sel?.k === 'p' ? A().st.sel.id - 1 : S.at ?? 176, L = L_(), box = []; fresh(); S.at = c;
    U.head(w, U.tabs([['edit', '改氣候'], ['see', '改了，田會怎樣'], ['res', '改了，歷史會怎樣']], S.tab, (k) => { S.tab = k; w.b.scrollTop = 0; draw(); }));
    if (S.tab === 'edit') {
      const f = facts(c, y); box.push(el('p', 'say', `${A().cn(c)}，${yn(y)}：${C.KIND[f.kind]}，一年平均 ${deg(f.av, 1)}，下 ${f.sum} 毫米的雨，${cmpNow(f.d)}。`), curveBox(c, y, draw), el('p', 'ckey', L.length ? '灰線是原本，紅線是改過的。0 是 1961 到 1990 年的平均。點圖上任何一年，地圖就到那一年。' : '0 是 1961 到 1990 年的平均。點圖上任何一年，地圖就到那一年。點地圖上別的縣，換看那一縣。'));
      box.push(U.h4('現成的改法', '點一下就加進去')); const q = el('div', 'cpre'); for (const [n, l, t] of PRE()) { const k = JSON.stringify(l), on = L.some((e) => JSON.stringify(e) === JSON.stringify(l[0])), b = U.btn('', () => { set(on ? L.filter((e) => JSON.stringify(e) !== JSON.stringify(l[0])) : [...L, ...l]); draw(); }); b.append(el('b', '', n), el('span', '', t)); b.setAttribute('aria-pressed', on); q.append(b); } box.push(q);
      box.push(U.h4(L.length ? `改了 ${L.length} 段` : '自己改一段', L.length ? '一段一段加起來' : '')); if (!L.length) box.push(el('p', '', '選哪幾年、哪個地方，冷多少、雨多少，都可以自己調。')); L.forEach((e, i) => box.push(card(e, i, U, draw)));
      box.push(U.act([['再加一段', () => { const a = Math.min(y, 2900); set([...L, mk(a, Math.min(3000, a + 100), -10, 0, L.length ? ['at', c, 600] : ['all'])]); draw(); }], L.length ? ['看田會怎樣', () => { S.tab = 'see'; w.b.scrollTop = 0; draw(); }, 'hot'] : null, L.length ? ['全部拿掉', () => { set([]); draw(); }] : null], 1));
    } else if (S.tab === 'see') box.push(...instant(U, y)); else box.push(...after(U, draw));
    U.fill(w, ...box);
  }
  /** 這一年這個月、這一縣大概的天氣：3D 用。雨雪多的月份就看得到在下 */
  const wx = (c, y) => { const K = fresh(), m = S.m === 12 ? 6 : S.m, [T, R] = K.year(c, cl(y)), sn = K.snow(T, R, m, 500); return { t: T[m], rain: R[m] >= 110 || (T[m] < 5 && R[m] >= 12) ? Math.max(3, Math.round(R[m] / 12)) : 0, snow: sn, mud: K.mud(T, R, m, T[m]) }; };
  /** 哪一天、哪一縣的天氣：給軍隊和 3D */
  const day = (c, y, d, s = 0) => (S.K ? fresh().day(c, cl(y), d, s) : null);
  return { S, load, core, ok, paint, legend, unit, MODES, slide, mode, rows, tab, open, draw, after, views, hook, day, wx, K: () => fresh(), L: L_, mon, deg, where, how, applied, pending, months, facts };
})();
