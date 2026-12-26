/* 地圖上的道路：畫路、畫多遠要走幾天、縣視窗的「道路」頁、試修一條路。
   規則在 road_core.js（和 src/road_candidate.py 相同），這裡只負責畫和說明，不寫回地圖。 */
window.Roadway = (() => {
  'use strict';
  const C = window.RoadCore,
    S = { r: null, sig: null, mode: '', to: -1, by: 'fee', trip: null, pick: null, pj: 0, pk: 3, pz: 1, keep: 0, men: 100000, sp: {} };
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; };
  const num = (v) => (v >= 1e8 ? (v / 1e8).toFixed(v < 1e9 ? 1 : 0) + ' 億' : v >= 1e4 ? (v / 1e4).toFixed(v < 1e5 ? 1 : 0).replace(/\.0$/, '') + ' 萬' : Math.round(v).toLocaleString('en-US'));
  const A = () => window.__map, J = () => window.Live?.J;
  /** 第一次用到才算。歷史換過規則就重算 */
  function core() {
    const j = J();
    if (!j || !C) return null;
    const L = window.RuleStore?.now?.()?.clim; if (L?.length && !j.clim) { if (!S.kw && window.Clim) { S.kw = 1; Clim.core(L).then((k) => { j.clim = k; S.r = null; A()?.redraw?.(); }).catch(() => { j.clim = { L: [] }; }); } return S.r?.w === j ? S.r : null; } // 地圖上是改過氣候的那一版：路壞得快慢也跟著雨
    if (S.r?.w !== j) { S.r = new C.Roads(j, A()?.ways?.().l); S.sp = {}; S.trip = null; }
    return S.r;
  }
  const on = () => !!(S.r && S.r.w === J());
  /** 頁面閒著的時候先算好 */
  const warm = () => (window.requestIdleCallback || ((f) => setTimeout(f, 300)))(() => { try { core(); A()?.redraw?.(); } catch (e) { console.warn(e); } });

  const ST = { 3: ['好走', 'var(--good)'], 2: ['有坑洞', 'var(--acc)'], 1: ['很難走', 'var(--bad)'], 0: ['認不出來', 'var(--dim)'], '-1': ['只剩路基', 'var(--dim)'], 4: ['人踩出來的', 'var(--dim)'] };
  /** 數字後面接單位：「3.5 萬個工」「320 個工」 */
  const nu = (v, u) => { const t = num(v); return /[萬億]$/.test(t) ? t + u : `${t} ${u}`; };
  const name = (r) => (r.z && C.THICK[r.k] ? C.THICK[r.k].n : C.KIND[r.k].n);
  const LOG = { path: '有人走出一條小徑', cart: '修成車路', great: '修成夯土大道', stone: '鋪成石板路', gravel: '鋪上碎石', paved: '鋪柏油', motor: '開了高速公路', thick: '花大錢修成直道', rail: '鐵路通車', hsr: '高速鐵路通車', canal: '挖通運河', bad: '沒有人養，壞了', back: '修好了', gone: '長草，和旁邊的地分不出來', silt: '運河淤死了', norail: '鐵路停了' };

  /* ---------- 畫在地圖上 ---------- */
  const BASE = { 1: ['rgba(92,66,36,.8)', 0.9], 2: ['#c2a672', 1.5], 3: ['#d9b56a', 2.5], 4: ['#d3d0c3', 2.2], 5: ['#cfc8b2', 2.3], 6: ['#4b4e52', 2.3], 7: ['#3a3d42', 3.1] };
  function draw(o) {
    const { X, M, w, h, al, lens, T_, known, y } = o, r = S.r, i = r.tick(y), [K, Z, T, B, , R] = r.S[i], z = Math.max(0.6, Math.min(1.9, T_ / 6.4)) * (1 + 0.35 * lens), H = A().ways().P,
      bx = [-M.x / M.a - 200, -M.y / M.d - 200, (w - M.x) / M.a + 200, (h - M.y) / M.d + 200], G = new Map();
    const put = (k, e, off = 0) => { if (!G.has(k)) G.set(k, []); G.get(k).push([e, off]); };
    H.forEach((e, j) => {
      const x = e[2], y_ = e[3], X_ = e.at(-2), Y_ = e.at(-1);
      if (Math.max(x, X_) < bx[0] || Math.min(x, X_) > bx[2] || Math.max(y_, Y_) < bx[1] || Math.min(y_, Y_) > bx[3] || !known(e[0] + 1) || !known(e[1] + 1)) return;
      const s = r.state(K[j], T[j], B[j]); if (K[j]) put(K[j] + (Z[j] ? 'z' : '') + '|' + s, e); if (R[j]) put('r' + R[j], e, K[j] ? 1 : 0); if (r.CN.length && r.canal(j, y) >= 200) put('c', e, -1);
    });
    const path = (L, lw, c, d, of = 0) => {
      X.strokeStyle = c; X.lineWidth = lw * z; X.setLineDash(d ? d.map((v) => v * z) : []); X.beginPath();
      for (const [e, off] of L) { const s = off * 2.6 * z + of, dx = -(e.at(-1) - e[3]) * M.d, dy = (e.at(-2) - e[2]) * M.a, n = Math.hypot(dx, dy) || 1; line(X, M, e, (dx / n) * s, (dy / n) * s); }
      X.stroke(); X.setLineDash([]);
    };
    X.lineCap = 'butt'; X.lineJoin = 'round';
    const a = al * (lens > 0.5 ? 0.95 : 0.66);
    for (const k of [...G.keys()].sort()) {
      const L = G.get(k); X.globalAlpha = a;
      if (k === 'c') { path(L, 3.4, '#2c5f78'); path(L, 1.9, '#8fd0e0'); continue; }
      if (k[0] === 'r') { path(L, 2.6, k === 'r2' ? '#f4f6f6' : 'rgba(40,30,22,.9)', k === 'r2' ? null : [0.7, 1.5]); path(L, 1, k === 'r2' ? '#3b6ea5' : '#3b322b'); continue; }
      const kd = +k[0], th = k[1] === 'z', s = +k.split('|')[1], [c, lw0] = BASE[kd], lw = lw0 * (th ? 1.7 : 1);
      if (kd === 1) { X.globalAlpha = a * 0.75; path(L, lw, c, [2.4, 2.6]); continue; }
      if (s <= 0) { X.globalAlpha = a * (lens > 0.5 && s < 0 ? 1 : 0.6); if (lens > 0.5 && s < 0) path(L, lw + 1.4, 'rgba(236,226,246,.5)', [2.6, 2]); path(L, lw + (s < 0 ? 0 : 0.6), s < 0 ? 'rgba(86,58,116,.85)' : 'rgba(92,66,36,.35)', s < 0 ? [2.6, 2] : [1.2, 3.4]); continue; }
      X.globalAlpha = a * (s === 1 ? 0.8 : 1);
      path(L, lw + 1.1, kd > 5 ? '#e8e2cd' : 'rgba(58,38,18,.78)', s === 1 ? [6, 3.4] : null); path(L, lw, c, s === 1 ? [6, 3.4] : null);
      if (th) path(L, 0.8, '#8a3f1c');
      if (kd === 4) path(L, lw * 0.95, 'rgba(70,64,52,.55)', [0.6, 2.4]);
      if (kd === 5) path(L, lw * 0.6, 'rgba(120,112,92,.7)', [0.8, 1.6]);
      if (kd === 6) path(L, 0.5, '#efe7c9', [2, 2]);
      if (kd === 7) path(L, 0.7, '#f0b54a');
      if (s === 2) path(L, lw * 0.7, 'rgba(110,86,48,.6)', [1.1, 4]);
      if (s === 1 && lens > 0.5) path(L, lw * 0.5, '#b2542a', [2, 7.4]);
    }
    { // 過海的那幾段：渡船，點點
      const L = [...G.entries()].filter(([k]) => /^[1-7]/.test(k)).flatMap(([, l]) => l.map((q) => q[0])).filter((e) => e.sea); if (L.length) { X.globalAlpha = a; X.strokeStyle = 'rgba(244,238,214,.9)'; X.lineWidth = 1.5 * z; X.setLineDash([1.5 * z, 4 * z]); X.beginPath(); for (const e of L) for (const i of e.sea) { X.moveTo(M.x + e[2 + i * 2] * M.a, M.y + e[3 + i * 2] * M.d); X.lineTo(M.x + e[4 + i * 2] * M.a, M.y + e[5 + i * 2] * M.d); } X.stroke(); X.setLineDash([]); }
    }
    if (lens > 0.02 && S.mode === 'w') waters(o, z, a * lens);
    const t = S.trip;
    if (t && lens > 0.02 && t.y === y) {
      X.lineCap = 'round'; X.globalAlpha = al * lens;
      for (const [c, lw] of [['rgba(48,16,6,.85)', 6.4], ['#ffcf5c', 3.4]]) { X.strokeStyle = c; X.lineWidth = lw * Math.min(1.4, z); X.beginPath(); for (const l of t.l) legs(X, M, H, r, l); X.stroke(); }
    }
    X.globalAlpha = 1; X.lineCap = 'butt';
  }
  /** 這條路好不好走：難度、爬多高、最陡的地方 */
  const lay = (e) => `${e.f < 125 ? '一路平' : e.f < 200 ? '走丘陵' : '走山谷'}${e.up > 60 ? `，上上下下一共 ${num(Math.round(e.up / 10) * 10)} 公尺，最陡的地方一公里升 ${Math.max(1, e.st)} 公尺` : ''}`;
  /** 一條路：照真的高低走出來的點（tools/way.py），中間用圓一點的彎接起來。過海的那幾段不畫路，另外畫渡船 */
  function line(X, M, e, sx = 0, sy = 0) {
    if (e.sea) {
      let run = null; const n = e.length / 2 - 2, end = () => { if (run) line(X, M, run, sx, sy); run = null; };
      for (let i = 0; i < n; i++) { if (e.sea.includes(i)) end(); else (run ||= [e[0], e[1], e[2 + i * 2], e[3 + i * 2]]).push(e[4 + i * 2], e[5 + i * 2]); }
      return end();
    }
    X.moveTo(M.x + e[2] * M.a + sx, M.y + e[3] * M.d + sy);
    for (let i = 4; i < e.length - 2; i += 2) { const x = M.x + e[i] * M.a + sx, y = M.y + e[i + 1] * M.d + sy, x2 = M.x + e[i + 2] * M.a + sx, y2 = M.y + e[i + 3] * M.d + sy, z = i + 4 >= e.length; X.quadraticCurveTo(x, y, z ? x2 : (x + x2) / 2, z ? y2 : (y + y2) / 2); }
  }
  /* 河：船照真的河道走。河是一段一段的折線（world.json 的 V），接成一張網，找兩個縣之間順著河最短的那一條 */
  let RN = null; const RS = new Map();
  function stream(a, b) {
    const k = a < b ? a + ',' + b : b + ',' + a; if (RS.has(k)) return RS.get(k) && (a < b ? RS.get(k) : [...RS.get(k)].reverse()); const J_ = J(); if (!J_) return null;
    if (!RN) { const P = [], E = [], id = new Map(), node = (x, y) => { const q = x + ',' + y; if (!id.has(q)) { id.set(q, P.length); P.push([x, y]); E.push([]); } return id.get(q); }, link = (i, j) => { const d = Math.hypot(P[i][0] - P[j][0], P[i][1] - P[j][1]); E[i].push([j, d]); E[j].push([i, d]); }, ends = []; for (const v of J_.D.V) { let p = -1; for (let i = 1; i < v.length; i += 2) { const n = node(v[i], v[i + 1]); if (p >= 0 && p !== n) link(p, n); if (p < 0 || i + 2 >= v.length) ends.push(n); p = n; } } const G = new Map(); P.forEach(([x, y], i) => { const q = (x >> 5) + ',' + (y >> 5); (G.get(q) || G.set(q, []).get(q)).push(i); }); for (const e of ends) { if (E[e].length > 1) continue; let bd = 26, bi = -1; const [x, y] = P[e]; for (let u = -1; u < 2; u++) for (let v = -1; v < 2; v++) for (const i of G.get((x >> 5) + u + ',' + ((y >> 5) + v)) || []) { if (i === e || E[e].some((z) => z[0] === i)) continue; const d = Math.hypot(P[i][0] - x, P[i][1] - y); if (d < bd) { bd = d; bi = i; } } if (bi >= 0) link(e, bi); } RN = { P, E }; }
    const s = J_.H.site, lo = Math.min(a, b), hi = Math.max(a, b), A0 = s[lo], B0 = s[hi], L = Math.hypot(A0[0] - B0[0], A0[1] - B0[1]), { P, E } = RN, near = (c) => { let bd = 1e9, bi = -1; P.forEach(([x, y], i) => { const d = Math.hypot(x - c[0], y - c[1]); if (d < bd) { bd = d; bi = i; } }); return [bi, bd]; }, [i0, d0] = near(A0), [i1, d1] = near(B0); let out = null;
    if (d0 < 70 && d1 < 70 && i0 !== i1) { const D = new Map([[i0, 0]]), F = new Map(), H = [[0, i0]], cap = L * 2.6 + 60, done = new Set(); while (H.length) { let m = 0; for (let i = 1; i < H.length; i++) if (H[i][0] < H[m][0]) m = i; const [d, i] = H.splice(m, 1)[0]; if (done.has(i)) continue; done.add(i); if (i === i1) break; for (const [j, w] of E[i]) { const e = d + w; if (e > cap || done.has(j) || e >= (D.get(j) ?? 1e12)) continue; D.set(j, e); F.set(j, i); H.push([e, j]); } } if (done.has(i1)) { out = [[B0[0], B0[1]]]; for (let i = i1; i !== undefined; i = F.get(i)) out.push(P[i]); out.push([A0[0], A0[1]]); out.reverse(); } }
    RS.set(k, out); return out && (a < b ? out : [...out].reverse());
  }
  function legs(X, M, H, r, l) {
    if (l[6] >= 0 && ['road', 'rail', 'canal'].includes(l[2])) return line(X, M, A().ways().P[l[6]]);
    if (l[2] === 'river') { const p = stream(l[0], l[1]); if (p) return p.forEach(([x, y], i) => X[i ? 'lineTo' : 'moveTo'](M.x + x * M.a, M.y + y * M.d)); }
    const s = r.w.H.site, a = s[l[0]], b = s[l[1]], x = M.x + a[0] * M.a, y = M.y + a[1] * M.d, x2 = M.x + b[0] * M.a, y2 = M.y + b[1] * M.d, k = l[2] === 'sea' ? 0.12 : 0.05;
    X.moveTo(x, y); X.quadraticCurveTo((x + x2) / 2 - (y2 - y) * k, (y + y2) / 2 + (x2 - x) * k, x2, y2);
  }
  function waters({ X, M, y, known }, z, a) {
    const r = S.r, q = r.w.q(y), H = r.has, s = r.w.H.site, seg = (L, c, lw, d) => { X.strokeStyle = c; X.lineWidth = lw * z; X.setLineDash(d || []); X.beginPath(); for (const [p, n, k] of L) { if (k === 0.05) { const q = stream(p, n); if (q) { q.forEach(([u, v], i) => X[i ? 'lineTo' : 'moveTo'](M.x + u * M.a, M.y + v * M.d)); continue; } } const x = M.x + s[p][0] * M.a, y0 = M.y + s[p][1] * M.d, x2 = M.x + s[n][0] * M.a, y2 = M.y + s[n][1] * M.d; X.moveTo(x, y0); X.quadraticCurveTo((x + x2) / 2 - (y2 - y0) * k, (y0 + y2) / 2 + (x2 - x) * k, x2, y2); } X.stroke(); X.setLineDash([]); };
    const two = (t, p, n) => H[t][q][p] && H[t][q][n], kn = (p, n) => known(p + 1) && known(n + 1);
    const rv = r.RV.filter(([p, n]) => two('canoe', p, n) && kn(p, n)).map(([p, n]) => [p, n, 0.05]), se = r.SEA.filter(([p, n, d]) => kn(p, n) && (two('ship', p, n) || (two('sail', p, n) && d <= 400))).map(([p, n]) => [p, n, 0.12]);
    X.globalAlpha = a * 0.8; seg(se, 'rgba(16,58,84,.75)', 1, [4 * z, 4 * z]); X.globalAlpha = a; seg(rv, '#1d5f7c', 3.2); seg(rv, '#8fd6ea', 1.7);
  }

  /* ---------- 整張地圖塗色：走幾天、運一噸、誰在養 ---------- */
  const DAY = [[3, '#2f7d62', '三天內'], [7, '#6fa36a', '七天內'], [15, '#b9b867', '半個月內'], [30, '#d99a4e', '一個月內'], [60, '#c26138', '兩個月內'], [1e9, '#7c3b35', '更久']],
    FEE = [[50, '#2f7d62', '吃掉不到半成'], [100, '#6fa36a', '一成以內'], [250, '#b9b867', '四分之一以內'], [500, '#d99a4e', '一半以內'], [1000, '#c26138', '剩不到一半'], [1e12, '#7c3b35', '還沒到就吃光']],
    KEEP = [[200, '#7c3b35', '幾乎沒有人養'], [600, '#c26138', '養不起一半'], [900, '#d9b04e', '養得不太夠'], [1001, '#3f8f6c', '養得住']];
  function from() { const s = A().st; return s.sel?.k === 'p' ? s.sel.id - 1 : S.at ?? 176; }
  function spread(c, y, by) { const r = S.r, i = r.tick(y), k = `${c}|${i}|${by}`; if (!S.sp[k]) { if (Object.keys(S.sp).length > 30) S.sp = {}; S.sp[k] = r.spread(c, y, by); } return S.sp[k]; }
  function paint(paint_, al, y) {
    if (!on() || !S.mode || S.mode === 'w') return;
    if (S.mode === 'm') { const r = S.r, [K, , , , M] = r.S[r.tick(y)], v = r.nb.map((l) => { const x = l.filter((j) => K[j] > 1); return x.length ? x.reduce((a, j) => a + M[j], 0) / x.length : -1; }); KEEP.forEach(([t, c], i) => paint_('rm' + i, (k) => v[k] >= 0 && KEEP.findIndex((q) => v[k] < q[0]) === i, c, al * 0.66)); return; }
    const c = from(), fee = S.mode === 'f', o = spread(c, y, fee ? 'fee' : 'day'), L = fee ? FEE : DAY, v = o.map((x) => (x ? (fee ? x[2] / 1000 : x[1] / 100) : -1));
    L.forEach(([t, k], i) => paint_('rs' + S.mode + i, (j) => v[j] >= 0 && L.findIndex((q) => v[j] <= q[0]) === i, k, al * 0.68));
  }
  function legend() {
    const m = S.mode; if (m === 'd') return DAY.map(([, c, n]) => ['f', c, n]); if (m === 'f') return FEE.map(([, c, n]) => ['f', c, n]); if (m === 'm') return KEEP.map(([, c, n]) => ['f', c, n]);
    if (m === 'w') return [['l', '#1d5f7c', '河，順流快、逆流慢'], ['d', '#12405c', '沿海航線'], ['l', '#8fd0e0', '運河']];
    return [['d', '#5c4224', '小徑'], ['l', '#c2a672', '車路'], ['l', '#d9b56a', '夯土大道'], ['l', '#8a3f1c', '直道'], ['l', '#b9b6a8', '石板路'], ['l', '#4b4e52', '柏油路'], ['d', '#7a6b8f', '只剩路基'], ['l', '#8fd0e0', '運河']];
  }
  const unit = () => ({ '': '虛線＝壞了', d: `從${A().cn(from())}出發，走最快的路`, f: `從${A().cn(from())}運糧，路上要吃掉多少`, w: '單位：航線', m: '每一縣大路的養護' })[S.mode];
  const MODES = [['', '路況'], ['d', '走幾天到'], ['f', '運糧划不划算'], ['w', '水路'], ['m', '誰在養路']];

  /* ---------- 路的樣子：一張剖面小圖 ---------- */
  function cut(k, z, t, b, w = 132, h = 50) {
    const g = 34, H = k < 2 ? 1.5 : (z ? 11 : 5) * (0.35 + 0.65 * (b / 1000)), W = [0, 14, 30, 50, 40, 44, 50, 78][k] * (z ? 1.25 : 1), c = ['#8f9b62', '#a98a58', '#b0915c', '#cfa75e', '#b9b6a8', '#aba58f', '#4c5054', '#42464b'][k], x = w / 2, l = x - W / 2, r = x + W / 2, top = g - H, s = [];
    s.push(`<rect y="${g}" width="${w}" height="${h - g}" fill="#8a744c"/><path d="M0 ${g}H${w}" stroke="#7a8a4a" stroke-width="3"/>`);
    if (k > 1) s.push(`<path d="M${l - 9} ${g + 1}l3 5 3-5M${r + 3} ${g + 1}l3 5 3-5" fill="#5d4d30" stroke="none"/><path d="M${l - 5} ${g + 1}L${l + 2} ${top}H${r - 2}L${r + 5} ${g + 1}z" fill="${z ? '#b58a49' : '#a58350'}"/>`);
    if (z) for (let i = 1; i < 4; i++) s.push(`<path d="M${l + 2 - i * 1.6} ${top + (H * i) / 4}H${r - 2 + i * 1.6}" stroke="#7d5a2a" stroke-width=".7"/>`);
    const n = Math.max(0, Math.round((t / 1000) * 12)); if (k) for (let i = 0; i < 12; i++) if ((i * 5) % 12 < n || k < 2) s.push(`<rect x="${l + 2 + ((W - 4) * i) / 12}" y="${top - 2}" width="${(W - 4) / 12 + 0.4}" height="${k === 4 ? 3.4 : 2.6}" fill="${c}" ${k === 4 ? 'stroke="#6f6b5e" stroke-width=".5"' : ''}/>`);
    if (t < 420 && k > 1) for (let i = 0; i < 7; i++) s.push(`<path d="M${l + 5 + ((W - 9) * i) / 6} ${top}q-1-4-2-5m2 5q0-5 1-6m-1 6q1-3 3-4" stroke="#5f7a3a" fill="none" stroke-width=".9"/>`);
    const man = (a, y) => `<g fill="#3a2a1c"><circle cx="${a}" cy="${y - 11}" r="2"/><path d="M${a - 2} ${y - 9}h4l1 5h-1.500l.5 4h-1.600l-.4-3-.4 3h-1.600l.5-4h-1.500z"/></g>`;
    if (k === 1 || k === 0) s.push(man(x, top - 1)); else if (k < 5) s.push(man(x - 13, top - 2), `<g stroke="#3a2a1c" fill="none"><circle cx="${x + 5}" cy="${top - 6}" r="4"/><path d="M${x - 8} ${top - 9}h20v-5h-13"/></g>`); else if (k === 5) s.push(`<g fill="#3a2a1c"><rect x="${x - 7}" y="${top - 14}" width="15" height="8" rx="1.500"/><circle cx="${x - 4}" cy="${top - 5}" r="3"/><circle cx="${x + 5}" cy="${top - 5}" r="3"/></g>`); else for (const d of k === 7 ? [-24, 14] : [-7]) s.push(`<g><path d="M${x + d} ${top - 4}v-5l3-4h7l3 4h2v5z" fill="${d < 0 ? '#a33d2a' : '#2f6f7d'}"/><circle cx="${x + d + 4}" cy="${top - 3.500}" r="2" fill="#1c1c1c"/><circle cx="${x + d + 12}" cy="${top - 3.500}" r="2" fill="#1c1c1c"/></g>`);
    return `<svg class="rcut" viewBox="0 0 ${w} ${h}" aria-hidden="true">${s.join('')}</svg>`;
  }

  /* ---------- 縣視窗：道路 ---------- */
  const WHO = { band: '沒有人專門修路，走的人順手撥開樹枝', tribe: '部落約好日子，每一戶出人一起整路', nomad: '路是牛羊踩出來的，驛站由各部輪流供馬', city: '城邦用公款包給工頭，也叫債務人和犯人去做', kingdom: '領主叫莊民每年出幾天工，教會勸人捐橋', dynasty: '官府徵徭役，一戶出一丁；驛站有驛丁，直道由士兵和刑徒修', nation: '政府收稅請工人和機器，養路工一人管幾公里' };
  const share = (g) => { const v = g / 1000; return v >= 1000 ? '還沒到，糧就吃光了' : `一噸糧，路上要吃掉 ${Math.max(1, Math.round(v))} 公斤`; };
  const days = (d) => (d < 20 ? '不到一天' : d < 950 ? (d / 100).toFixed(1).replace(/\.0$/, '') + ' 天' : Math.round(d / 100) + ' 天');
  const BYN = { road: '走路', rail: '火車', canal: '運河', river: '河', sea: '海', wild: '沒有路的地方' };
  function route(c, d, y, by) { const r = core(), t = d >= 0 && d !== c ? r.trip(c, d, y, by) : null; S.trip = t && { ...t, a: c, b: d, y, by }; A().redraw?.(); return t; }
  /** 這一縣最好的那條路：3D 和田塊層用來決定路長什麼樣子 */
  function best(c, y) { const r = core(); if (!r) return null; const L = r.county(c, Math.max(-4000, Math.min(2989, y))).l.filter((x) => x.k); return L.length ? L.reduce((m, x) => (x.k > m.k || (x.k === m.k && x.st > m.st) ? x : m)) : null; }
  /** 縣的小卡要的幾行 */
  function rows(c, y) {
    const r = core(); if (!r) return []; const q = r.county(c, y), L = q.l.filter((x) => x.k || x.r); if (!L.length) return [['道路', '沒有路']];
    const b = L.reduce((m, x) => (x.k > m.k ? x : m), L[0]); return [['最好的路', `${name(b)}，${ST[b.st][0]}`], ['通到', L.map((x) => A().cn(x.a === c ? x.b : x.a)).join('、')], ...(q.need ? [['一年要養', `${nu(q.need, '個工')}`]] : [])];
  }
  /** 接下來在地圖上點到的縣，就是目的地 */
  function take(c) { if (!S.pick) return false; const f = S.pick; S.pick = null; f(c); return true; }
  function tab(c, y, u) {
    const r = core(); if (!r) return [el('p', '', '道路還在算，等一下。')];
    S.at = c; const q = r.county(c, y), a = A(), box = [], Z = window.Live.J.seat(c, Math.max(-4000, Math.min(2990, y))), L = q.l.filter((x) => x.k || x.r), other = (x) => (x.a === c ? x.b : x.a), good = L.filter((x) => x.k > 1);
    if (!L.length) box.push(el('p', '', r.nb[c].length ? '這時候這裡和鄰縣之間還沒有路。要去隔壁，得自己找路走。' : '這一縣四周是海或高山，沒有通到鄰縣的大路，只能坐船。'));
    else {
      const km = L.reduce((s, x) => s + x.km, 0), bad = good.filter((x) => x.st < 2).length;
      box.push(el('p', 'say', good.length ? `通往鄰縣的路有 ${L.length} 條，共 ${nu(km, '公里')}。養這些路，這一縣每年要出 ${nu(q.need, '個工')}，${q.per ? `平均每 ${num(1000 / q.per)} 個大人出一天` : '分到每個大人身上很少'}。${bad ? `有 ${bad} 條已經壞了。` : ''}` : `有 ${L.length} 條人踩出來的小徑，沒有人修，也不用人養。`));
      box.push(u.kv([['誰來修', WHO[Z.form] || WHO.tribe], ...(L.some((x) => x.po) ? [['驛站', '路邊隔一段就有一站，換馬、過夜、傳信']] : [])]));
    }
    box.push(u.h4('每一條路', '點開看它的一生'));
    for (const x of L.sort((m, n) => n.k - m.k || m.i - n.i)) {
      const d = el('details', 'rd'), s = el('summary'), o = other(x), m = el('div'), [sn, sc] = ST[x.st]; s.innerHTML = cut(x.k, x.z, x.k === 1 ? 700 : x.t, x.d);
      m.append(el('b', '', `往${a.cn(o)}`), el('span', '', `${name(x)}，${x.km} 公里${x.r ? '，旁邊有' + C.RAIL[x.r].n : ''}${x.cn >= 200 ? '，也通運河' : ''}`)); const st = el('i', '', sn); st.style.color = sc; m.append(st); s.append(m); d.append(s);
      if (x.k > 1) { const bar = (n, v, t) => { const b = el('div', 'rbar'); b.innerHTML = `<span>${n}</span><u><i style="width:${Math.max(1, v / 10)}%"></i></u><em>${t}</em>`; return b; }; d.append(bar('路面', x.t, `${Math.round(x.t / 10)}%`), bar('路基', x.d, `${Math.round(x.d / 10)}%`), bar('養護', x.m, x.m >= 900 ? '夠' : x.m >= 400 ? '不太夠' : '幾乎沒有')); }
      d.append(el('p', 'say', lay(r.E[x.i]) + '。')); const log = squeeze(r.log[x.i].filter((l) => l[0] <= y)); const ul = el('ul', 'rlog'); for (const [yy, k, v, n] of log.slice(-9)) ul.append(el('li', '', `${a.yname(yy)}　${LOG[k]}${v > 9999 && !['bad', 'silt', 'gone', 'norail'].includes(k) ? `，用了 ${nu(v, '個工')}` : ''}${n > 1 ? `（這樣壞了又修 ${n} 次）` : ''}`)); d.append(ul); box.push(d);
    }
    // 去哪裡
    box.push(u.h4('從這裡去別的地方'));
    const w = el('div', 'rgo'), go = u.btn(S.to >= 0 && S.to !== c ? `到${a.cn(S.to)}` : '在地圖上選一個地方', () => { S.pick = (d) => { S.to = d; u.redo(); }; a.toast('在地圖上點要去的縣。'); }, 'ln'); w.append(go); if (S.to < 0 || S.to === c) { const cap = Z.own ? window.Live.J.H.pol[Z.own].cap - 1 : -1; if (cap >= 0 && cap !== c) w.append(u.btn(`到都城${a.cn(cap)}`, () => { S.to = cap; u.redo(); }, 'ln')); }
    w.append(u.pills([['fee', '最省'], ['day', '最快']], S.by, (k) => { S.by = k; u.redo(); })); box.push(w);
    if (S.to >= 0 && S.to !== c) {
      const t = route(c, S.to, y, S.by);
      if (!t) box.push(el('p', '', '這時候到不了那裡。'));
      else { box.push(u.kv([['路程', `${nu(t.km, '公里')}`], ['貨要走', days(t.day)], ['運糧', share(t.fee) + (t.fee >= 1e6 ? '。這麼遠只能運絲綢、香料、鹽這種貴的東西' : '')], ['怎麼走', t.l.reduce((o, l) => { const n = BYN[l[2]]; if (o.at(-1)?.[0] === n) o.at(-1)[1] += l[3]; else o.push([n, l[3]]); return o; }, []).map(([n, k]) => `${n} ${nu(k, '公里')}`).join(' → ')]])); const land = r.trip(c, S.to, y, 'fee', ['road', 'wild']); if (land && land.fee < 1e6 && t.l.some((l) => !['road', 'wild'].includes(l[2])) && t.fee) box.push(el('p', 'hint', `只走陸路的話，${share(land.fee)}，是現在的 ${Math.max(1, Math.round((land.fee / t.fee) * 10) / 10)} 倍。`)); }
    } else if (S.trip) { S.trip = null; }
    box.push(...trial(c, y, u, r), u.h4('把地圖換成'), u.pills(MODES, a.st.lens === 'road' ? S.mode : null, (k) => { S.mode = k; S.trip = null; Object.assign(a.st, { lens: 'road', mode: 'year' }); a.chips(); a.sync(); u.redo(); }));
    if (a.st.lens === 'road') { const p = el('p', 'rkey'); p.innerHTML = legend().map(([t, k, n]) => `<span><i style="${t === 'd' ? `border-top:3px dashed ${k};height:0` : `background:${k}`}"></i>${n}</span>`).join('') + `<em>${unit()}</em>`; box.push(p); } return box;
  }
  /** 同樣的「壞了、修好」一直重複時，合成一筆 */
  function squeeze(l) { const o = []; for (const [y, k, v] of l) { if (k === 'path' && o.length) continue; const p = o.at(-1), q = o.at(-2); if (k === 'back' && p?.[1] === 'bad' && q?.[1] === 'back' && y - q[0] < 260) { o.pop(); q[0] = y; q[2] = v; q[3] = (q[3] || 1) + 1; continue; } o.push([y, k, v, 1]); } return o; }

  /* ---------- 試修一條路 ---------- */
  function trial(c, y, u, r) {
    const a = A(), L = r.nb[c]; if (!L.length) return []; if (!L.includes(S.pj)) S.pj = L[0];
    const e = r.E[S.pj], q = r.w.q(y), hz = (k) => ({ 2: r.both('wheel', e, q), 3: r.both('rammed', e, q), 4: r.both('brick', e, q), 5: r.both('mill', e, q), 6: r.both('engine', e, q), 7: r.both('concrete', e, q) && r.both('engine', e, q) })[k];
    const d = el('div', 'rtry'), P = r.plan(S.pj, y, S.pk, S.pz && C.THICK[S.pk] ? 1 : 0, S.keep, S.men), kn = hz(S.pk);
    d.append(u.pills(L.map((j) => [j, `往${a.cn(r.E[j].a === c ? r.E[j].b : r.E[j].a)}`]), S.pj, (j) => { S.pj = j; u.redo(); }), u.pills([2, 3, 4, 5, 6, 7].map((k) => [k, C.KIND[k].n]), S.pk, (k) => { S.pk = k; u.redo(); }));
    if (C.THICK[S.pk]) d.append(u.pills([[0, '普通做'], [1, '花大錢做，路基又寬又厚']], S.pz, (k) => { S.pz = k; u.redo(); }));
    const sl = (n, v, mn, mx, st, f, t) => { const l = el('label', 'rsl'); l.innerHTML = `<span>${n}</span>`; const i = el('input'); i.type = 'range'; i.min = mn; i.max = mx; i.step = st; i.value = v; const o = el('output', '', t(v)); i.oninput = () => (o.textContent = t(+i.value)); i.onchange = () => { f(+i.value); u.redo(); }; l.append(i, o); return l; };
    d.append(sl('多少人去修', Math.round(Math.log10(S.men) * 10), 20, 57, 1, (v) => (S.men = Math.round(10 ** (v / 10))), (v) => nu(Math.round(10 ** (v / 10)), '人')), sl('以後每年養護', S.keep / 10, 0, 100, 10, (v) => (S.keep = v * 10), (v) => (v ? v + '%' : '不養')));
    const yr = P.cost / (S.men * 300), folk = Math.min(r.folk[q][e.a], r.folk[q][e.b]) * 1000;
    d.append(el('p', 'say', `${e.km} 公里，${lay(e)}，路寬 ${P.w} 公尺。要 ${nu(P.cost, '個工')}，${nu(S.men, '人')}做 ${yr < 1 ? Math.max(1, Math.round(yr * 12)) + ' 個月' : (yr < 10 ? yr.toFixed(1).replace(/\.0$/, '') : num(yr)) + ' 年'}。修好以後，每年還要 ${nu(P.up, '個工')}才養得住。${kn ? '' : `這時候這兩縣還不會做${C.KIND[S.pk].n}。`}${S.men > folk / 4 ? `這一帶只有 ${nu(folk, '人')}，抽不出這麼多人。` : ''}`)); d.append(chart(P));
    const last = P.life.at(-1), hun = P.life[3], half = P.life.find((x) => x[1] < 250);
    d.append(el('p', 'hint', S.keep >= 900 ? '一直有人養，路就一直在。' : `${half ? `第 ${half[0]} 年，路面已經很難走。` : ''}一百年後路基還剩 ${Math.round(hun[2] / 10)}%，兩千年後剩 ${Math.round(last[2] / 10)}%${last[2] >= 150 ? '，還看得出來。' : '。'}`)); return [u.h4('試修一條路', '只是試算，不會改地圖'), d];
  }
  function chart(P) {
    const W = 440, H = 132, l = 34, b = 20, n = P.life.length, X = (i) => l + 6 + ((W - l - 40) * i) / (n - 1), Y = (v) => 10 + ((H - b - 10) * (1000 - v)) / 1000, ln = (k) => P.life.map((p, i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(p[k]).toFixed(1)}`).join(''), s = el('div', 'rch');
    s.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="路面和路基隨時間剩下多少"><path d="M${l} ${Y(500)}H${W - 12}M${l} ${Y(1000)}H${W - 12}" stroke="rgba(80,50,20,.18)"/><path d="M${l} ${Y(0)}H${W - 12}" stroke="rgba(80,50,20,.5)"/><text x="${l - 5}" y="${Y(1000) + 4}" text-anchor="end">好</text><text x="${l - 5}" y="${Y(0) + 1}" text-anchor="end">沒了</text>${P.life.map((p, i) => `<text x="${X(i)}" y="${H - 5}" text-anchor="middle">${p[0]}${i === n - 1 ? ' 年' : ''}</text>`).join('')}<path d="${ln(2)}" fill="none" stroke="#8a5a1f" stroke-width="3"/><path d="${ln(1)}" fill="none" stroke="#2f7d8c" stroke-width="3" stroke-dasharray="6 4"/></svg><div class="rk"><span><i style="background:#2f7d8c"></i>路面</span><span><i style="background:#8a5a1f"></i>路基</span></div>`; return s;
  }

  /* ---------- 國家視窗：大工程 ---------- */
  function works(o, y, u) {
    const r = core(); if (!r) return [el('p', '', '還在算，等一下。')]; const L = r.big.filter((b) => b.g === o && b.y <= y), a = A(), out = [];
    out.push(el('p', 'say', L.length ? `到${a.yname(y)}為止，這一國修過 ${L.length} 件大工程。` : '這一國還沒有修過直道或運河。要有十二縣以上、會夯土，都城才調得動那麼多人。'));
    for (const b of L) {
      const st = b.k === 'canal' ? r.canal(b.p[0], y) : 0, now = b.p.map((j) => r.at(j, y)), d = el('div', 'rwk'), km = b.k === 'canal' ? 0 : now.filter((x) => x.z && (x.st === 3 || x.st === 2)).reduce((s, x) => s + x.km, 0), left = now.filter((x) => x.z).reduce((s, x) => s + x.km * x.d, 0) / Math.max(1, now.reduce((s, x) => s + x.km, 0));
      d.innerHTML = b.k === 'canal' ? '' : cut(3, 1, km ? 900 : 100, 1000); d.append(el('b', '', `${a.yname(b.y)}，${b.k === 'canal' ? '運河' : '直道'}`), el('p', '', `從${a.cn(b.a)}到${a.cn(b.b)}，${nu(b.km, '公里')}。${nu(b.men, '人')}做了 ${b.yrs} 年，用掉 ${nu(b.cost, '個工')}。`), el('p', 'hint', b.k === 'canal' ? (st >= 700 ? '現在還通船。' : st >= 200 ? '淤了一部分，小船還過得去。' : '早就淤死了，剩一條長滿草的溝。') : km ? `現在還有 ${nu(km, '公里')}能走。` : left > 150 ? `路面早就沒有了，路基還剩 ${Math.round(left / 10)}%，走在上面看得出來。` : '後來改修成別的路，或已經平了。')); d.append(u.btn('在地圖上看', () => { a.st.lens = 'road'; S.mode = ''; S.trip = { l: b.p.map((j) => { const e = r.E[j]; return [e.a, e.b, 'road', e.km, 1, 1, j]; }), a: b.a, b: b.b, y }; a.chips(); a.sync(); a.goP(b.a, 4.1); }, 'ln')); out.push(d);
    }
    return out;
  }
  /** 消息走這一段要打幾折：路壞了，驛馬也快不起來 */
  function pace(j, y) { if (!on()) return 1; const r = S.r, i = r.tick(y), [K, , T] = r.S[i], k = K[j]; return k < 2 ? 0.62 : 0.62 + (0.38 * Math.min(1, T[j] / 750) * (k === 2 ? 0.7 : 1)); }
  return { S, core, on, warm, draw, paint, legend, unit, MODES, tab, take, works, pace, cut, name, ST, num, route, rows, best, line, stream };
})();
