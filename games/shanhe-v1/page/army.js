/* 地圖上的軍隊：選從哪出發、打哪裡、多少人、哪個月、糧怎麼來，然後一天一天走給你看。
   縱隊照真的長度畫在路上，糧隊在後面來回。規則在 march_core.js（和 src/march_candidate.py 相同），這裡只負責畫和說明。
   打贏了可以「寫進歷史」，那一步交給規則台重算；原本的歷史檔不會動。 */
window.Army = (() => {
  'use strict';
  const C = window.MarchCore, K_ = window.ClimateCore, el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; };
  const S = { m: null, sig: '', a: -1, b: -1, mo: 8, n: 0, mode: 'auto', feed: 'both', crew: 500, guard: 0, cut: [], tab: 'plan', r: null, war: null, t: 0, play: false, sp: 1, follow: false, pick: null, G: null, ps: new Map(), W: null, whole: false, near: true };
  const A = () => window.__map, D_ = (a, b) => Math.floor(a / b), clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const num = (v) => (v >= 1e8 ? (v / 1e8).toFixed(v < 1e9 ? 1 : 0) + ' 億' : v >= 1e4 ? (v / 1e4).toFixed(v < 1e5 ? 1 : 0).replace(/\.0$/, '') + ' 萬' : Math.round(v).toLocaleString('en-US')), nu = (v, u) => { const t = num(v); return /[萬億]$/.test(t) ? t + u : `${t} ${u}`; };
  const yr = () => clamp(A().year(), -4000, 2989), cn = (c) => A().cn(c), own = (c, y) => window.Live.J.own(c, y), who = (c, y) => { const g = own(c, y); return g ? A().pname(g) : `${cn(c)}的部落`; };
  const ton = (kg) => (kg >= 1e6 ? nu(kg / 1000, '噸') : kg >= 1000 ? `${(kg / 1000).toFixed(kg < 1e4 ? 1 : 0).replace(/\.0$/, '')} 噸` : `${Math.round(kg)} 公斤`);
  const kmt = (m) => (m < 950 ? `${Math.max(10, Math.round(m / 10) * 10)} 公尺` : `${(m / 1000).toFixed(m < 1e4 ? 1 : 0).replace(/\.0$/, '')} 公里`);
  const UN = { cav: ['騎兵', '#c08a2e'], foot: ['步兵', '#8a3324'], chariot: ['戰車', '#b06a2a'], gun: ['砲', '#4a4a48'], cart: ['輜重車', '#6e5231'], pack: ['馱馬', '#8a6b43'], porter: ['挑夫', '#a98f62'], scout: ['偵察車', '#5f7a55'], tank: ['裝甲車', '#4f5b3c'], truck: ['運兵車', '#6d7350'], supply: ['補給車', '#6e5231'] };
  const HC = { porter: '#8a6b43', pack: '#8a6b43', ox: '#6e5231', wagon: '#6e5231', boat: '#1f5f7c', junk: '#1f5f7c', steamer: '#1f5f7c', train: '#3b322b', truck: '#4f5b3c', sled: '#7f8f9a' }, HV = { porter: '人', pack: '匹', ox: '輛', wagon: '輛', boat: '艘', junk: '艘', steamer: '艘', train: '列', truck: '輛', sled: '架' };

  /* ---------- 算 ---------- */
  /** 路、氣候都讀好才算得出來 */
  function core() { const J = window.Live?.J, R = window.Roadway?.core?.(), k = window.Clim?.ok?.() ? Clim.K() : null; if (!J || !R || !k) return null; if (!S.m || S.m.w !== J || S.m.c !== k || S.m.r !== R) { S.m = new C.March(J, R, k); S.W = S.m.wars(); S.ps = new Map(); S.q = []; } return S.m; }
  const prep = async () => { await window.Clim.load(); return core(); };
  const cfg = () => ({ a: S.a, b: S.b, y: yr(), d: K_.DAY0[S.mo] + 2, n: S.n, mode: S.mode, feed: S.feed, crew: Math.round((S.n * S.crew) / 1000), guard: S.guard, cut: S.cut.map((c) => [...c]), seed: 1 });
  const WHYNOT = { MEN: '人數不對，這裡調不出這麼多兵。', NO_WAY: '這時候走不到那裡：沒有路，也沒有能渡海的船。', BAD_ARGS: '選的地方或數字不對。' };
  function calc() { const m = core(); S.err = ''; if (!m || S.a < 0 || S.b < 0) { S.r = null; return null; } const mx = m.most(S.a, yr()); S.n = clamp(S.n || Math.max(100, Math.min(D_(mx, 3), 30000)), 100, mx); try { S.r = m.run(cfg()); } catch (e) { if (!e.code) throw e; S.r = null; S.err = WHYNOT[e.code] || e.message; } S.war = null; S.G = null; return S.r; }
  /** 路線的每一點：照地圖上畫的那條路，公里數和規則裡的一樣 */
  function geo(r) {
    if (S.G?.r === r) return S.G; const H = A().hist().site, P = A().ways().P, o = []; let km = 0;
    for (const l of r.R) {
      let p = []; if (l[6] >= 0 && ['road', 'rail', 'canal'].includes(l[2]) && P[l[6]]) { const e = P[l[6]]; for (let i = 2; i < e.length - 1; i += 2) p.push([e[i], e[i + 1]]); if (e[0] !== l[0]) p.reverse(); } else if (l[2] === 'river' && (p = Roadway.stream(l[0], l[1]))) p = p.map((q) => [...q]); else { p = []; const [x, y] = H[l[0]], [u, v] = H[l[1]], k = l[2] === 'sea' ? 0.12 : 0.05, cx = (x + u) / 2 - (v - y) * k, cy = (y + v) / 2 + (u - x) * k; for (let i = 0; i <= 14; i++) { const t = i / 14, s = 1 - t; p.push([s * s * x + 2 * s * t * cx + t * t * u, s * s * y + 2 * s * t * cy + t * t * v]); } }
      const d = p.map((q, i) => (i ? Math.hypot(q[0] - p[i - 1][0], q[1] - p[i - 1][1]) : 0)), L = d.reduce((a, b) => a + b, 0) || 1; let s = 0; p.forEach((q, i) => { s += d[i]; if (i || !o.length) o.push([q[0], q[1], km + (l[3] * s) / L]); }); km += l[3];
    }
    return (S.G = { r, p: o, km });
  }
  function at(G, k) { const p = G.p; k = clamp(k, 0, G.km); let lo = 0, hi = p.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (p[m][2] <= k) lo = m; else hi = m; } const a = p[lo], b = p[hi], t = b[2] > a[2] ? (k - a[2]) / (b[2] - a[2]) : 0; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, b[0] - a[0], b[1] - a[1]]; }
  const row = (r, t) => r.F[clamp(Math.floor(t), 0, r.F.length - 1)];
  /** 兩天之間的位置：隊伍不是一跳一跳的 */
  function headAt(r, t) { const i = clamp(Math.floor(t), 0, r.F.length - 1), p1 = r.F[i][1], p0 = i ? r.F[i - 1][1] : 0; return p0 + (p1 - p0) * clamp(t - i, 0, 1); }
  const date = (r, t) => { const d = r.o.d + Math.floor(t), y = r.o.y + D_(d, 365), q = ((d % 365) + 365) % 365; let m = 11; while (K_.DAY0[m] > q) m--; return [y, m, q - K_.DAY0[m] + 1]; };
  const where = (r, t) => { let k = headAt(r, t), i = 0; for (const l of r.R) { if (k <= l[3] || i === r.R.length - 1) return [k < l[3] / 2 ? l[0] : l[1], l]; k -= l[3]; i++; } return [r.o.b, r.R.at(-1)]; };
  /** 這一天後面有多少車船人馬在運糧，一段一段 */
  function supply(r, t) {
    const m = core(), F = row(r, t), pos = headAt(r, t), k = Math.floor(t) + '|' + Math.round(pos), o = r.o; if (S.sup?.r === r && S.sup.k === k) return S.sup; if (o.feed === 'live' || pos < 1) return (S.sup = { r, k, w: [], cap: 0, n: 0 });
    const [yy, mo] = date(r, t), Q = []; let s = 0; for (const l of r.R) { if (pos <= s) break; Q.push([l, Math.min(l[3], pos - s), (l[2] === 'river' || l[2] === 'canal') && m.c.ice(l[1], Math.min(3000, yy), mo, +(l[2] === 'river'))]); s += l[3]; }
    const slow = clamp(1000 - D_(F[9] * 40, 100) - Math.min(500, F[8] * 9), 250, 1000), [cap, , w] = m.line(Q, o.crew, o.y, o.a, slow); return (S.sup = { r, k, w, cap, n: w.reduce((a, v) => a + v[2], 0) });
  }

  /* ---------- 畫 ---------- */
  const FONT = '"Noto Sans TC",sans-serif';
  function label(X, s, x, y, z = 13, c = '#2a1a0c', al = 'center') { X.font = `700 ${z}px ${FONT}`; X.textAlign = al; X.textBaseline = 'middle'; X.lineJoin = 'round'; X.strokeStyle = 'rgba(244,235,208,.94)'; X.lineWidth = Math.max(3, z * 0.3); X.strokeText(s, x, y); X.fillStyle = c; X.fillText(s, x, y); }
  const colr = (g) => (g ? A().color(g) || '#8f2b1a' : '#7a4a22');
  function flag(X, x, y, g, k = 1) { const c = colr(g); X.save(); X.translate(x, y); X.scale(k, k); X.strokeStyle = '#2a1a0c'; X.lineWidth = 2; X.lineCap = 'round'; X.beginPath(); X.moveTo(0, 0); X.lineTo(0, -30); X.stroke(); X.beginPath(); X.moveTo(1, -30); X.quadraticCurveTo(9, -33, 14, -29); X.quadraticCurveTo(18, -27, 23, -29); X.lineTo(20, -22); X.lineTo(23, -15); X.quadraticCurveTo(16, -13, 12, -16); X.quadraticCurveTo(7, -18, 1, -15); X.closePath(); X.fillStyle = c; X.fill(); X.strokeStyle = 'rgba(30,16,6,.8)'; X.lineWidth = 1.2; X.stroke(); X.restore(); }
  const kpx = (M) => (M.d * 32768) / 40030; // 一公里幾個像素
  function strip(X, M, G, k0, k1, off = 0) { if (k1 <= k0) return; const st = Math.max(0.02, (k1 - k0) / 60), P = []; for (let k = k0; ; k += st) { const z = k >= k1, q = at(G, z ? k1 : k), dx = q[2] * M.a, dy = q[3] * M.d, n = Math.hypot(dx, dy) || 1; P.push([M.x + q[0] * M.a - (dy / n) * off, M.y + q[1] * M.d + (dx / n) * off]); if (z) break; } P.forEach((p, i) => (i ? X.lineTo(p[0], p[1]) : X.moveTo(p[0], p[1]))); }
  /** 一個人、一匹馬、一輛車：近到看得出一個一個的時候才畫 */
  function man(X, u, z, c) {
    if (u === 'foot') { X.fillStyle = c; X.fillRect(-z * 0.34, -z * 0.42, z * 0.68, z * 0.84); X.fillStyle = '#e2b98c'; X.beginPath(); X.arc(z * 0.05, 0, z * 0.27, 0, 7); X.fill(); X.strokeStyle = '#4a3520'; X.lineWidth = Math.max(0.6, z * 0.08); X.beginPath(); X.moveTo(-z * 0.5, z * 0.42); X.lineTo(z * 1.1, z * 0.42); X.stroke(); }
    else if (u === 'porter') { X.strokeStyle = '#6b4a22'; X.lineWidth = z * 0.12; X.beginPath(); X.moveTo(-z, 0); X.lineTo(z, 0); X.stroke(); X.fillStyle = '#c9a45c'; for (const s of [-1, 1]) { X.beginPath(); X.arc(z * s, 0, z * 0.36, 0, 7); X.fill(); } X.fillStyle = c; X.beginPath(); X.arc(0, 0, z * 0.34, 0, 7); X.fill(); }
    else if (u === 'cav' || u === 'pack') { X.fillStyle = u === 'pack' ? '#7a5a34' : '#5e3d20'; X.beginPath(); X.ellipse(0, 0, z * 1.05, z * 0.36, 0, 0, 7); X.fill(); X.beginPath(); X.ellipse(z * 1.15, 0, z * 0.38, z * 0.17, 0, 0, 7); X.fill(); X.fillStyle = u === 'pack' ? '#c9a45c' : c; X.fillRect(-z * 0.4, -z * 0.42, z * 0.66, z * 0.84); if (u === 'cav') { X.fillStyle = '#e2b98c'; X.beginPath(); X.arc(0, 0, z * 0.24, 0, 7); X.fill(); } }
    else { const mo = ['truck', 'tank', 'supply', 'scout'].includes(u), w = z * (u === 'tank' ? 1.7 : u === 'scout' ? 1.4 : 2.1); X.fillStyle = c; X.fillRect(-w, -z * 0.8, w * 1.7, z * 1.6); X.strokeStyle = 'rgba(30,18,8,.7)'; X.lineWidth = z * 0.1; X.strokeRect(-w, -z * 0.8, w * 1.7, z * 1.6); if (mo) { X.fillStyle = '#c9d2c4'; X.fillRect(w * 0.42, -z * 0.6, w * 0.16, z * 1.2); if (u === 'tank') { X.fillStyle = '#39422b'; X.fillRect(0, -z * 0.12, w * 1.3, z * 0.24); X.beginPath(); X.arc(0, 0, z * 0.5, 0, 7); X.fill(); } } else { X.fillStyle = u === 'gun' ? '#2f2f2e' : '#d9c08a'; X.fillRect(-w * 0.8, -z * 0.5, w * 1.1, z); X.fillStyle = '#5a4630'; for (const s of u === 'chariot' ? [-0.4, 0.4] : [0]) { X.beginPath(); X.ellipse(w * 1.35, z * s, z * 0.95, z * 0.36, 0, 0, 7); X.fill(); } } }
  }
  function column(X, M, G, r, t, al, vw, vh) {
    const F = row(r, t), head = headAt(r, t), k = kpx(M), dir = F[0] === 3 ? -1 : 1, sc = F[2] / Math.max(1, r.o.n) / r.cols, full = (r.len * sc) / 1000, ppm = k / 1000, g = own(r.o.a, r.o.y), c = colr(g), wid = clamp(ppm * 9, 4.2, 60), lanes = r.cols;
    const Li = Array.from({ length: lanes }, (_, i) => (i % 2 ? -1 : 1) * Math.ceil(i / 2) * Math.max(wid * 1.5, k * 2.2)); // 第一路走大路，其他幾路走兩旁兩公里外的小路
    const tot = r.col.reduce((s, z) => s + z[3], 0) || 1, lg = where(r, t)[1][2];
    if (AFLOAT[lg]) return fleet(X, M, G, r, F, head, dir, k, al, lg, c);
    for (const off of Li) {
      let s = 0; if (full * k < 9) { X.globalAlpha = al; X.lineCap = 'butt'; X.strokeStyle = '#2a1a0c'; X.lineWidth = wid + 2.4; X.beginPath(); strip(X, M, G, Math.max(0, dir > 0 ? head - 9 / k : head), dir > 0 ? head : head + 9 / k, off); X.stroke(); X.strokeStyle = c; X.lineWidth = wid; X.stroke(); continue; }
      for (const [u, n, ab, m] of r.col) {
        const a = head - dir * ((s / tot) * full), len = (m / tot) * full; s += m; if (ppm > 0.14 && ppm < 4) { figs(X, M, G, u, a, dir, len, k, Math.max(1, Math.round(n * sc)), ab, u === 'foot' || u === 'cav' ? c : UN[u][1], off, vw, vh, al); continue; } const b = a - dir * len, k0 = Math.max(0, Math.min(a, b)), k1 = Math.max(a, b); if (k1 <= 0) continue; const col = UN[u][1], cnt = Math.max(1, Math.round(n * sc)), rows = Math.max(1, Math.ceil(cnt / ab)), gap = len / rows, px = gap * k;
        if (px > (u === 'foot' || u === 'porter' ? 3.2 : 5)) { // 一個一個畫：只畫看得到的
          const z = clamp(ppm * (u === 'foot' || u === 'porter' ? 0.62 : u === 'cav' || u === 'pack' ? 1.05 : 1.15), 1.4, 40), sx = clamp(ppm * (u === 'foot' ? 0.95 : 1.9), 2.6, 80); let dr = 0; X.globalAlpha = al;
          for (let i = 0; i < rows && dr < 5200; i++) { const p = a - dir * (i + 0.5) * gap; if (p < 0) continue; const q = at(G, p), x = M.x + q[0] * M.a, y = M.y + q[1] * M.d; if (x < -40 || y < -40 || x > vw + 40 || y > vh + 40) continue; const an = Math.atan2(q[3] * M.d * dir, q[2] * M.a * dir), in_ = Math.min(ab, cnt - i * ab); X.save(); X.translate(x, y); X.rotate(an); for (let j = 0; j < in_; j++) { X.save(); X.translate(((i * 7 + j * 13) % 5) * z * 0.08, off + (j - (ab - 1) / 2) * sx); man(X, u, z, u === 'foot' || u === 'cav' ? c : col); X.restore(); dr++; } X.restore(); }
        } else {
          X.globalAlpha = al; X.lineCap = 'butt'; X.strokeStyle = 'rgba(30,16,6,.85)'; X.lineWidth = wid + 2; X.beginPath(); strip(X, M, G, k0, k1, off); X.stroke(); X.strokeStyle = col; X.lineWidth = wid; X.beginPath(); strip(X, M, G, k0, k1, off); X.stroke();
          const bl = Math.max(0.12, len / Math.max(1, Math.round(cnt / 500))) * k; if (bl > 5) { X.strokeStyle = 'rgba(250,240,214,.75)'; X.lineWidth = wid * 0.72; X.setLineDash([bl * 0.82, bl * 0.18]); X.globalAlpha = al * 0.28; X.stroke(); X.setLineDash([]); }
          if (len * k > 74) { const q = at(G, (k0 + k1) / 2), x = M.x + q[0] * M.a, y = M.y + q[1] * M.d; if (!off) { X.globalAlpha = al; label(X, `${UN[u][0]} ${kmt(len * 1000)}`, x - 46, y - 8, 12.5); } }
        }
      }
    }
    X.globalAlpha = al; const q = at(G, head), x = M.x + q[0] * M.a, y = M.y + q[1] * M.d; return [x, y, k, full];
  }
  /** 還沒近到一個一個都看得清楚：畫一排一排的小人，一個代表好幾個。隊伍的長度還是照真的 */
  function figs(X, M, G, u, a, dir, len, k, cnt, ab, c, off, vw, vh, al) {
    const big = u !== 'foot' && u !== 'porter', sz = clamp(0.85 + (k / 1000) * 0.55, 0.9, 1.5), z = (big ? 6.2 : 4.6) * sz, st = ((big ? 21 : 10.5) * sz) / k, rows = Math.max(1, Math.floor(len / st)), w_ = Math.min(ab, big ? (u === 'cav' ? 2 : 1) : 3), each = cnt / (rows * w_); S.each = Math.max(S.each || 0, u === 'foot' ? each : 0); X.globalAlpha = al; for (let i = 0; i < rows; i++) { const p = a - dir * (i + 0.5) * (len / rows); if (p < 0) continue; const q = at(G, p), x = M.x + q[0] * M.a, y = M.y + q[1] * M.d; if (x < -30 || y < -30 || x > vw + 30 || y > vh + 30) continue; X.save(); X.translate(x, y); X.rotate(Math.atan2(q[3] * M.d * dir, q[2] * M.a * dir)); for (let j = 0; j < w_; j++) { X.save(); X.translate(((i * 5 + j * 3) % 4) * 0.5, off + (j - (w_ - 1) / 2) * (big ? 10 : 7) * sz); man(X, u, z, c); X.restore(); } X.restore(); }
    if (len * k > 90 && !off) { let q = null; for (let i = 0; i <= 20 && !q; i++) { const p = a - dir * len * (0.5 + ((i % 2 ? 1 : -1) * Math.ceil(i / 2)) / 21); if (p < 0) continue; const v = at(G, p), x = M.x + v[0] * M.a, y = M.y + v[1] * M.d; if (x > vw * 0.4 && x < vw - 120 && y > 130 && y < vh - 240) q = [x, y]; } if (q) label(X, `${UN[u][0]} ${kmt(len * 1000)}`, q[0] - 52, q[1] - 14, 12.5); }
  }
  /** 天氣：雪地從隊伍四周白出去；下雨下雪的那幾天，頭上飄一陣 */
  function wx(X, M, G, r, t, al, vw, vh) {
    const F = row(r, t), q = at(G, headAt(r, t)), x = M.x + q[0] * M.a, y = M.y + q[1] * M.d, k = kpx(M); if (F[8] > 1) { const R = Math.max(90, 260 * k), g = X.createRadialGradient(x, y, R * 0.15, x, y, R), a = Math.min(0.72, 0.18 + F[8] / 60); g.addColorStop(0, `rgba(240,245,250,${a})`); g.addColorStop(0.6, `rgba(240,245,250,${a * 0.7})`); g.addColorStop(1, 'rgba(240,245,250,0)'); X.globalAlpha = al; X.fillStyle = g; X.fillRect(0, 0, vw, vh); }
    if (F[7] > 0) { const ice = F[6] < 5, n = clamp(14 + F[7] * 2, 16, 90), p = S.play ? t * (ice ? 1.1 : 2.6) : performance.now() / (ice ? 2600 : 900); X.strokeStyle = 'rgba(60,96,128,.62)'; X.fillStyle = 'rgba(250,253,255,.95)'; X.lineWidth = 1.2; X.beginPath(); for (let i = 0; i < n; i++) { const a = ((i * 73) % 101) / 101, b = (((i * 37) % 97) / 97 + p * (0.7 + ((i * 13) % 7) / 14)) % 1, u = x + (a - 0.5) * 150 + (ice ? Math.sin(p * 5 + i) * 4 : b * 9), v = y - 74 + b * 96; X.globalAlpha = al * Math.min(1, 4 * b, 4 * (1 - b)); if (ice) { X.fillRect(u, v, 2.6, 2.6); } else { X.moveTo(u, v); X.lineTo(u + 2, v + 9); } } X.globalAlpha = al; X.stroke(); }
  }
  const AFLOAT = { river: 60, canal: 50, sea: 200, rail: 900 };
  const boats = (F, lg) => Math.max(1, Math.ceil(F[2] / AFLOAT[lg]));
  const flen = (F, lg) => (lg === 'rail' ? boats(F, lg) * 4 : (boats(F, lg) * (lg === 'sea' ? 90 : 55)) / 3 / 1000); // 船三艘並排；火車一班隔四公里
  /** 坐船、坐火車的那幾段：畫船隊和列車 */
  function fleet(X, M, G, r, F, head, dir, k, al, lg, c) {
    const L = flen(F, lg), n = boats(F, lg), z = clamp((k / 1000) * (lg === 'rail' ? 120 : 16), 3.6, 46), px = Math.max(L * k, z * 3), m = Math.min(lg === 'rail' ? n : Math.ceil(n / 3), Math.max(1, Math.floor(px / (z * 2.7)))), gap = px / k / m;
    for (let i = 0; i < m; i++) { const q = at(G, clamp(head - dir * i * gap, 0, G.km)), an = Math.atan2(q[3] * M.d * dir, q[2] * M.a * dir), x = M.x + q[0] * M.a, y = M.y + q[1] * M.d; X.globalAlpha = al; X.save(); X.translate(x, y); X.rotate(an); for (const o of lg === 'rail' ? [0] : [-1, 0, 1]) { X.save(); X.translate((o * o * z) / 2, o * z * 0.95); X.fillStyle = lg === 'rail' ? '#3b322b' : '#6b4522'; X.strokeStyle = '#22150a'; X.lineWidth = 0.9; X.beginPath(); if (lg === 'rail') X.rect(-z, -z * 0.18, z * 2, z * 0.36); else { X.moveTo(z, 0); X.quadraticCurveTo(z * 0.3, z * 0.42, -z * 0.9, z * 0.3); X.lineTo(-z * 0.9, -z * 0.3); X.quadraticCurveTo(z * 0.3, -z * 0.42, z, 0); } X.fill(); X.stroke(); X.fillStyle = c; X.fillRect(-z * 0.35, -z * 0.17, z * 0.62, z * 0.34); X.restore(); } X.restore(); }
    const q = at(G, head); return [M.x + q[0] * M.a, M.y + q[1] * M.d, k, L];
  }
  /** 隊伍後面：糧道、來回的車船、糧倉、被斷的地方 */
  function lines(X, M, G, r, t, al, vw, vh) {
    const k = kpx(M), F = row(r, t), sp = supply(r, t), head = headAt(r, t), full = (r.len * F[2]) / Math.max(1, r.o.n) / r.cols / 1000, z = clamp(Math.sqrt(k) * 3, 2.4, 9), cut = F[12]; let s = 0;
    for (const [i, km, , u] of sp.w) {
      const h = C.HAUL[i], a = s, b = Math.min(s + km, head); s += km; X.globalAlpha = al * 0.95; X.lineCap = 'butt'; X.strokeStyle = 'rgba(250,240,214,.9)'; X.lineWidth = 5.2; X.beginPath(); strip(X, M, G, a, b); X.stroke(); X.strokeStyle = cut ? '#b23a22' : HC[h.k]; X.lineWidth = 2; X.setLineDash(cut ? [6, 6] : []); X.beginPath(); strip(X, M, G, a, b); X.stroke(); X.setLineDash([]);
      if (cut || !u) continue; const L = (b - a) * k, n = Math.max(1, Math.min(Math.round(L / (z * 3.4)), u, 70)), gap = (b - a) / n, ph = ((t * h.v) / gap) % 1;
      for (let j = 0; j < n; j++) for (const d of [1, -1]) { const p = d > 0 ? a + (j + ph) * gap : b - (j + ph) * gap; if (p < a || p > b) continue; const q = at(G, p), dx = q[2] * M.a, dy = q[3] * M.d, m = Math.hypot(dx, dy) || 1, x = M.x + q[0] * M.a + (dy / m) * d * z * 0.75, y = M.y + q[1] * M.d - (dx / m) * d * z * 0.75; if (x < -20 || y < -20 || x > vw + 20 || y > vh + 20) continue; X.save(); X.translate(x, y); X.rotate(Math.atan2(dy * d, dx * d)); X.globalAlpha = al * (d > 0 ? 1 : 0.62); X.fillStyle = HC[h.k]; if (['boat', 'junk', 'steamer'].includes(h.k)) { X.beginPath(); X.ellipse(0, 0, z * 0.95, z * 0.4, 0, 0, 7); X.fill(); } else X.fillRect(-z * 0.7, -z * 0.36, z * 1.4, z * 0.72); if (d > 0) { X.fillStyle = '#e8c877'; X.fillRect(-z * 0.5, -z * 0.22, z * 0.75, z * 0.44); } X.restore(); }
    }
    if (r.o.feed !== 'live') for (const [p, d] of r.dep) { if (d > t || p > head + 0.5) continue; const q = at(G, p), x = M.x + q[0] * M.a, y = M.y + q[1] * M.d; X.globalAlpha = al; X.fillStyle = '#d9b56a'; X.strokeStyle = '#3a2410'; X.lineWidth = 1.3; X.beginPath(); X.rect(x - 5, y - 4, 10, 8); X.fill(); X.stroke(); X.fillStyle = '#8a3f1c'; X.beginPath(); X.moveTo(x - 7, y - 4); X.lineTo(x, y - 10); X.lineTo(x + 7, y - 4); X.closePath(); X.fill(); X.stroke(); if (k > 0.8) label(X, p ? '糧倉' : '出發的糧倉', x, y + 13, 11.5); }
    if (cut) { const q = at(G, head * 0.55), x = M.x + q[0] * M.a, y = M.y + q[1] * M.d; X.globalAlpha = al; X.strokeStyle = '#b23a22'; X.lineWidth = 4; X.lineCap = 'round'; X.beginPath(); X.moveTo(x - 8, y - 8); X.lineTo(x + 8, y + 8); X.moveTo(x + 8, y - 8); X.lineTo(x - 8, y + 8); X.stroke(); label(X, '糧道被斷', x, y - 19, 13, '#8f2b1a'); }
  }
  /** 圍城：營帳圍著那座城，人馬越多圈越大 */
  function camp(X, M, r, t, al) { const F = row(r, t), s = A().hist().site[r.o.b], x = M.x + s[0] * M.a, y = M.y + s[1] * M.d, k = kpx(M), R = clamp(Math.sqrt(F[2]) * 0.012 * k + 6, 15, 260), n = clamp(Math.round(Math.sqrt(F[2]) / 9), 8, 46), c = colr(own(r.o.a, r.o.y)), z = clamp(R / 7, 3, 13); X.globalAlpha = al * 0.9; X.strokeStyle = c; X.lineWidth = 1.6; X.setLineDash([4, 3]); X.beginPath(); X.arc(x, y, R * 1.12, 0, 7); X.stroke(); X.setLineDash([]); for (let i = 0; i < n; i++) { const a = (i / n) * 6.283, q = R * (0.93 + ((i * 37) % 11) / 60), u = x + Math.cos(a) * q, v = y + Math.sin(a) * q; X.fillStyle = '#f0e2b8'; X.strokeStyle = '#4a2c12'; X.lineWidth = 1; X.beginPath(); X.moveTo(u - z, v + z * 0.55); X.lineTo(u, v - z * 0.85); X.lineTo(u + z, v + z * 0.55); X.closePath(); X.fill(); X.stroke(); X.fillStyle = c; X.fillRect(u - z * 0.15, v - z * 0.9, z * 0.3, z * 0.3); } return [x, y - R]; }
  const sky = (F) => (F[7] > 0 ? (F[6] < 5 ? '下雪' : F[7] >= 25 ? '大雨' : '下雨') : F[8] > 2 ? '積雪' : F[6] > 320 ? '大熱' : F[6] < -100 ? '嚴寒' : '晴');
  /** app.js 畫完城以後叫一次 */
  function draw({ X, M, w, h, al, known, s, lens }) {
    S.hot = []; if (!M.flat) return; X.save();
    const sel = S.r && isOpen(), r = sel ? S.r : null;
    if (!r && lens === 'realm') past_(X, M, w, h, al, known, s);
    if (r) {
      const G = geo(r), t = S.t, F = row(r, t), g = own(r.o.a, r.o.y), k = kpx(M); X.lineJoin = 'round'; S.each = 0; wx(X, M, G, r, t, al, w, h);
      X.globalAlpha = al * 0.9; X.strokeStyle = 'rgba(250,240,214,.85)'; X.lineWidth = 4.4; X.beginPath(); strip(X, M, G, 0, G.km); X.stroke(); X.strokeStyle = '#8f2b1a'; X.lineWidth = 1.8; X.setLineDash([2, 6]); X.lineCap = 'round'; X.stroke(); X.setLineDash([]);
      lines(X, M, G, r, t, al, w, h); let p; if (F[0] === 1 || F[0] === 2) p = camp(X, M, r, t, al); else { const c = column(X, M, G, r, t, al, w, h); p = [c[0], c[1]]; }
      const b = A().hist().site[r.o.b], bx = M.x + b[0] * M.a, by = M.y + b[1] * M.d; X.globalAlpha = al; if (F[0] !== 1 && F[0] !== 2) { X.strokeStyle = '#8f2b1a'; X.lineWidth = 2.6; X.beginPath(); X.arc(bx, by, 11, 0, 7); X.moveTo(bx - 16, by); X.lineTo(bx - 6, by); X.moveTo(bx + 6, by); X.lineTo(bx + 16, by); X.moveTo(bx, by - 16); X.lineTo(bx, by - 6); X.moveTo(bx, by + 6); X.lineTo(bx, by + 16); X.stroke(); }
      flag(X, p[0], p[1] - 3, g, 1.05); const [, mo, dd] = date(r, t); label(X, `${nu(F[2], '人')}${F[0] === 3 ? '，往回走' : ''}`, p[0] + 27, p[1] - 30, 14, '#2a1a0c', 'left'); if (S.each > 1.6) label(X, `一個小人代表 ${num(Math.max(2, S.each < 20 ? Math.round(S.each) : +S.each.toPrecision(2)))} 個人`, p[0] + 27, p[1] + 3, 11.5, '#4a3520', 'left'); label(X, `${mo + 1} 月 ${dd} 日，${Clim.deg(F[6], 1)}，${sky(F)}`, p[0] + 27, p[1] - 13, 12, '#4a3520', 'left');
    }
    X.restore();
  }
  /** 歷史上打下來的地方：這一段年份裡的，畫一支旗和一條走過的路 */
  const span = () => { const Y = A().hist().Y, q = A().q(); return [Y[q], Y[q + 1] ?? 3001]; };
  function now() { const m = core(); if (!m) return []; const [a, b] = span(), k = a + '|' + S.W.length; if (S.nowk !== k) { S.nowk = k; S.now = S.W.map((w, i) => [m.when(i, S.W), i]).filter(([y]) => y >= a && y < b).map((v) => v[1]); } return S.now; }
  function one(i) { if (S.ps.has(i)) return S.ps.get(i); const v = core().past(i, S.W); S.ps.set(i, v); return v; }
  let idle = 0;
  function past_(X, M, w, h, al, known, s) {
    if (s > 3.6 || !core()) return; for (const i of now()) {
      if (!S.ps.has(i)) { if (!idle) { idle = 1; setTimeout(() => { idle = 0; try { one(i); } catch (e) { S.ps.set(i, null); } A().redraw(); }, 30); } continue; } const r = S.ps.get(i); if (!r || !known(r.o.a + 1) || !known(r.o.b + 1)) continue;
      const G = (r.G ??= ((S.G = null), geo(r))), c = colr(r.war.g); X.globalAlpha = al * 0.95; X.lineCap = 'round'; X.lineJoin = 'round'; X.strokeStyle = 'rgba(250,240,214,.92)'; X.lineWidth = 6.4; X.beginPath(); strip(X, M, G, 0, G.km); X.stroke(); X.strokeStyle = c; X.lineWidth = 3.4; X.stroke(); const q = at(G, G.km), n = at(G, G.km * 0.93), x = M.x + q[0] * M.a, y = M.y + q[1] * M.d, an = Math.atan2(y - M.y - n[1] * M.d, x - M.x - n[0] * M.a); X.fillStyle = c; X.strokeStyle = '#2a1a0c'; X.lineWidth = 1.2; X.save(); X.translate(x, y); X.rotate(an); X.beginPath(); X.moveTo(5, 0); X.lineTo(-11, -8); X.lineTo(-7, 0); X.lineTo(-11, 8); X.closePath(); X.fill(); X.stroke(); X.restore();
      const p = at(G, G.km * 0.5), px = M.x + p[0] * M.a, py = M.y + p[1] * M.d; flag(X, px, py, r.war.g, 0.95); S.hot.push([px + 8, py - 16, i]); if (s > 1.9) label(X, `${A().yname(r.o.y)}，${nu(r.o.n, '人')}`, px + 28, py - 20, 12.5, '#2a1a0c', 'left');
    }
    S.G = null;
  }
  /** 地圖上點到旗子：打開那一仗 */
  function tap(x, y) { const h = (S.hot || []).find((v) => Math.hypot(v[0] - x, v[1] - y) < 20); if (!h) return false; seePast(h[2]); return true; }

  /* ---------- 播放 ---------- */
  let last = 0, raf = 0;
  function loop(n) { raf = 0; if (!S.play || !S.r) return; const dt = Math.min(60, n - (last || n)); last = n; S.t = Math.min(S.r.F.length - 1, S.t + (dt / 1000) * [1.6, 5, 16][S.sp]); if (S.t >= S.r.F.length - 1) stop(); A().redraw(); if (S.follow) follow(); const k = Math.floor(S.t); if (k !== S.dk) { S.dk = k; live(); } if (S.play) raf = requestAnimationFrame(loop); else draw_(); }
  function go() { if (!S.r) return; if (S.t >= S.r.F.length - 1) S.t = 0; S.play = true; last = 0; if (!raf) raf = requestAnimationFrame(loop); live(); }
  function stop() { S.play = false; last = 0; live(); }
  function follow() { const G = geo(S.r), q = at(G, headAt(S.r, S.t)), c = A().cam; c.u = q[0] / 32768; c.v = (q[1] / 32768) * 2; }
  /** 拉近到整條隊伍剛好看得清楚 */
  function zoom(k = 1) { const r = S.r, F = row(r, S.t), L = Math.max(0.6, (r.len * F[2]) / r.o.n / r.cols / 1000), G = geo(r), dir = F[0] === 3 ? 1 : -1, q = at(G, clamp(headAt(r, S.t) + dir * (k > 1 ? Math.min(L * 0.5, 0.1) : L * 0.5), 0, G.km)), a = A(), M = a.tf(), now_ = kpx(M), want = (k > 1 ? 400 : 520) / (k > 1 ? Math.min(L, 0.34) : L), W1 = (want / now_), s0 = a.cam.s; let lo = 3.4, hi = 7; const k0 = kpx(a.tf()); for (let i = 0; i < 24; i++) { const m = (lo + hi) / 2; a.cam.s = m; if (kpx(a.tf()) / k0 < W1) lo = m; else hi = m; } a.cam.s = s0; a.tf(); a.fly({ s: Math.min(lo, 7.2), u: q[0] / 32768 - (innerWidth * 0.14) / ((M.a * (() => { a.cam.s = lo; const z = a.tf().a; a.cam.s = s0; a.tf(); return z / M.a; })()) * 32768), v: (q[1] / 32768) * 2 }); }
  function whole_() { const G = geo(S.r), xs = G.p.map((p) => p[0]), ys = G.p.map((p) => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), a = A(), M = a.tf(), f = Math.min((innerWidth * 0.42) / Math.max(20, (x1 - x0) * M.a), (innerHeight * 0.5) / Math.max(20, (y1 - y0) * M.d)), k0 = M.a, s0 = a.cam.s; let lo = 3.2, hi = 6; for (let i = 0; i < 22; i++) { const m = (lo + hi) / 2; a.cam.s = m; if (a.tf().a / k0 < f) lo = m; else hi = m; } a.cam.s = lo; const m2 = a.tf(), du = (innerWidth * 0.13) / m2.a / 32768; a.cam.s = s0; a.tf(); a.fly({ s: lo, u: (x0 + x1) / 2 / 32768 - du, v: ((y0 + y1) / 2 / 32768) * 2 }); }

  /* ---------- 視窗 ---------- */
  let w = null; const isOpen = () => !!w && !w.e.hidden, U = () => Shell.kit;
  const MON = Array.from({ length: 12 }, (_, i) => `${i + 1} 月`), PH = ['往前走', '圍城', '進城了', '往回走'], RES = { win: '打下來了', lose: '打輸了', quit: '沒打成，退回來了', gone: '全軍散了' }, HOW = { ladder: '雲梯' };
  function guess(a) { const m = core(), y = yr(), g = own(a, y), R = m.r; let b = -1, bd = 1e9; for (let c = 0; c < R.n; c++) { if (c === a || (g && own(c, y) === g)) continue; const o = own(c, y), cap = o && A().hist().pol[o].cap - 1 === c, d = R.far(a, c) * (cap ? 0.45 : o ? 0.9 : 1.3); if (d < bd) { bd = d; b = c; } } return b; }
  function open(o = {}) {
    w = Shell.win('army', { side: 'left', w: 560, title: '軍隊', front: 1, off: () => { stop(); A().redraw(); } }); w.b.classList.add('arm'); window.Clim.hook(); Clim.views.add(redraw);
    if (!core()) { U().fill(w, el('p', '', '正在讀路和氣候…')); return void prep().then((m) => (m ? open(o) : setTimeout(() => open(o), 700))).catch(() => U().fill(w, el('p', '', '資料沒有讀到，重新整理再試。'))); }
    const y = yr(), sel = A().st.sel?.k === 'p' ? A().st.sel.id - 1 : -1, cap = (c) => { const g = c >= 0 && own(c, y); return g ? A().hist().pol[g].cap - 1 : c; };
    if (o.a >= 0) { S.a = o.a; if (S.b === S.a || S.b < 0) S.b = guess(S.a); fresh(); } else if (o.b >= 0) { S.b = o.b; if (S.a < 0 || S.a === S.b) { const m = core(); let a = -1, bd = 1e9; for (let c = 0; c < m.r.n; c++) { const g = own(c, y); if (c === S.b || !g || g === own(S.b, y) || A().hist().pol[g].cap - 1 !== c) continue; const d = m.r.far(c, S.b); if (d < bd) { bd = d; a = c; } } S.a = a >= 0 ? a : guess(S.b); } fresh(); } else if (S.a < 0) { S.a = cap(sel >= 0 ? sel : A().st.at ?? 126); if (S.a < 0) S.a = 126; S.b = guess(S.a); fresh(); }
    draw_(); Shell.rail?.(); A().redraw();
  }
  function fresh() { S.tab = 'plan'; S.n = 0; S.t = 0; S.cut = []; S.keepy = yr(); calc(); }
  const redraw = () => isOpen() && S.tab === 'res' && draw_();
  /** 時間換了：還在準備的那一仗照新的年份重算 */
  function year() { if (!isOpen() || S.war || S.play || !S.r && !S.err) { if (isOpen() && S.tab === 'past') draw_(); return; } if (S.keepy !== yr()) { S.keepy = yr(); S.t = 0; calc(); draw_(); } }
  function draw_() {
    if (!isOpen()) return; const u = U(); u.head(w, u.tabs([['plan', '準備出兵'], ['go', '行軍'], ['res', '寫進歷史'], ['past', '歷史上的仗']], S.tab, (k) => { S.tab = k; w.b.scrollTop = 0; if (k === 'plan' && S.war) { const o = S.war.o; Object.assign(S, { a: o.a, b: o.b, n: o.n, mo: date(S.war, 0)[1], mode: o.mode, feed: o.feed, crew: Math.round((o.crew / o.n) * 1000), guard: o.guard, cut: [], t: 0 }); calc(); } draw_(); }));
    u.fill(w, ...({ plan, go: march, res: after, past: list }[S.tab] || plan)(u)); A().redraw(); if (S.tab === 'go') live();
  }
  const sl = (n, v, mn, mx, st, t, f) => { const l = el('label', 'rsl'); l.append(el('span', '', n)); const x = el('input'); x.type = 'range'; x.min = mn; x.max = mx; x.step = st; x.value = v; const o = el('output', '', t(v)); x.oninput = () => (o.textContent = t(+x.value)); x.onchange = () => f(+x.value); l.append(x, o); return l; };
  const re = () => { S.t = 0; calc(); draw_(); };
  function plan(u) {
    const m = core(), y = yr(), o = [], a = A(), pickb = (k, t) => u.btn(cn(S[k]), () => { S.pick = k; a.toast(`在地圖上點${t}。`); }, 'ln'), mx = m.most(S.a, y), T = m.force(S.b, y);
    const h = el('div', 'agh'); h.append(el('span', '', '從'), pickb('a', '出發的縣'), el('span', '', '打'), pickb('b', '要打的縣'), u.btn('兩邊對調', () => { [S.a, S.b] = [S.b, S.a]; S.n = 0; re(); }, 'sm')); o.push(h);
    o.push(el('p', 'say', `${who(S.a, y)}最多調得出 ${nu(mx, '人')}。${cn(S.b)}屬於${who(S.b, y)}，守軍 ${nu(T.home, '人')}${T.help > 200 ? `，圍久了會有 ${nu(T.help, '人')}來救` : ''}，${['沒有牆', '有木柵或矮土牆', '有夯土牆', '有磚牆', '有稜堡'][T.wall]}。`));
    const ln = Math.log(mx / 100), v = Math.round((Math.log(S.n / 100) / Math.max(0.01, ln)) * 100), un = (x) => { const n = 100 * Math.exp((ln * x) / 100); return x >= 100 ? mx : clamp(+n.toPrecision(2), 100, mx); };
    o.push(sl('出多少人', v, 0, 100, 1, (x) => nu(un(x), '人'), (x) => { S.n = un(x); re(); }), sl('哪個月出發', S.mo, 0, 11, 1, (x) => MON[x], (x) => { S.mo = x; re(); }));
    o.push(u.h4('怎麼走'), u.pills([['auto', '挑最快的'], ['land', '只走陸路'], ['water', '多走水路']], S.mode, (k) => { S.mode = k; re(); }));
    o.push(u.h4('糧從哪裡來'), u.pills([['both', '後面送，路上也找'], ['line', '全靠後面送'], ['live', '全靠路上找']], S.feed, (k) => { S.feed = k; re(); }));
    if (S.feed !== 'live') o.push(sl('運糧的人', S.crew, 0, 6000, 100, (x) => (x ? `每個兵配 ${(x / 1000).toFixed(1)} 個` : '沒有'), (x) => { S.crew = x; re(); }), sl('派去護糧', S.guard, 0, 400, 50, (x) => (x ? `${x / 10}% 的兵` : '不派'), (x) => { S.guard = x; re(); }));
    if (S.feed !== 'live') { const q = el('div', 'agc'); S.cut.forEach(([d, n], i) => q.append(u.btn(`第 ${d} 天起斷 ${n} 天　×`, () => { S.cut.splice(i, 1); re(); }))); if (S.cut.length < 3) q.append(u.btn('假如糧道被斷一次', () => { const F = S.r?.F.length || 30; S.cut.push([Math.max(3, Math.min(200, Math.round(F * 0.3))), 12]); re(); })); o.push(q); }
    const r = S.r; if (!r) o.push(el('p', 'say bad', S.err || '選好兩個地方。')); else { const t = r.F.findIndex((f) => f[0] > 0), d = t < 0 ? r.F.length : t; o.push(u.h4('照這樣走', '同樣的條件，每次都一樣'), u.kv([['路', `${nu(r.km, '公里')}，${ways(r)}`], ['隊伍', `${r.cols > 1 ? `分 ${r.cols} 路走，每一路` : '一路縱隊，'}從頭到尾 ${kmt(r.len / r.cols)}`], ['一天吃', `${ton(r.want)}（人吃的、馬吃的、燒的用的）`], ['結果', `${t < 0 ? '沒走到' : `第 ${d} 天走到，`}${RES[r.res]}。回得來 ${nu(r.men, '人')}`]])); o.push(u.act([['出發', () => { S.tab = 'go'; S.t = 0; w.b.scrollTop = 0; draw_(); whole_(); setTimeout(go, 900); }, 'hot'], ['看看路線', () => whole_()]], 1)); }
    return o;
  }
  const WN = { road: '走路', rail: '坐火車', canal: '運河', river: '坐船走河', sea: '坐船過海', wild: '沒有路的地方' };
  const ways = (r) => { const o = {}; for (const l of r.R) o[l[2]] = (o[l[2]] || 0) + l[3]; return Object.entries(o).sort((a, b) => b[1] - a[1]).map(([k, v]) => `${WN[k]} ${nu(v, '公里')}`).join('、'); };
  /** 整條縱隊的樣子，照比例 */
  function strip2(r, F) {
    const W = 520, tot = r.col.reduce((s, z) => s + z[3], 0) || 1, sc = F[2] / r.o.n / r.cols; let x = 0; const c = colr(own(r.o.a, r.o.y)), P = [], T = {}; for (const [u, n, , m] of r.col) { const wd = (m / tot) * W, X = W - x - wd; x += wd; T[u] = T[u] || [0, 0]; T[u][0] += n * sc; T[u][1] += m * sc; const st = u === 'foot' ? 7 : u === 'porter' ? 8 : 15, k = Math.max(1, Math.floor(wd / st)); for (let i = 0; i < k; i++) { const q = X + ((i + 0.5) * wd) / k; P.push(fig(u, q, c)); } }
    const d = el('div', 'acol'); d.innerHTML = `<svg viewBox="0 0 ${W} 46" role="img" aria-label="縱隊從前到後"><path d="M0 40H${W}" stroke="#8a6a3a" stroke-width="3"/>${P.join('')}<text x="${W - 2}" y="9" text-anchor="end">隊頭</text><text x="2" y="9">隊尾</text></svg>`; const k = el('div', 'mk'); for (const [u, [n, m]] of Object.entries(T)) { const s = el('span'); s.innerHTML = `<i style="background:${u === 'foot' || u === 'cav' ? c : UN[u][1]}"></i>`; s.append(`${UN[u][0]} ${nu(n, ['foot', 'cav', 'porter'].includes(u) ? '人' : u === 'pack' ? '匹' : u === 'gun' ? '門' : '輛')}，排 ${kmt(m)}`); k.append(s); } d.append(k); return d;
  }
  const fig = (u, x, c) => { const b = 38, y = (n) => (b - n).toFixed(1), f = (n) => x.toFixed(1); if (u === 'foot') return `<g><path d="M${f()} ${y(11)}v6l-1.600 5M${f()} ${y(5)}l1.700 5" stroke="${c}" stroke-width="2.2" fill="none"/><circle cx="${f()}" cy="${y(13)}" r="1.900" fill="#5a3a20"/><path d="M${(x + 2.4).toFixed(1)} ${y(0)}V${y(19)}" stroke="#4a3520" stroke-width=".8"/></g>`; if (u === 'porter') return `<g><path d="M${(x - 4).toFixed(1)} ${y(10)}h8" stroke="#5a3a20"/><rect x="${(x - 5).toFixed(1)}" y="${y(9)}" width="3" height="4" fill="#c9a45c"/><rect x="${(x + 2).toFixed(1)}" y="${y(9)}" width="3" height="4" fill="#c9a45c"/><path d="M${f()} ${y(10)}v9" stroke="#8a6b43" stroke-width="2"/><circle cx="${f()}" cy="${y(12)}" r="1.700" fill="#5a3a20"/></g>`; if (u === 'cav' || u === 'pack') return `<g><path d="M${(x - 6).toFixed(1)} ${y(8)}h9l3-4 1.500 2-2 4v2l-1 6M${(x - 5).toFixed(1)} ${y(7)}v7" stroke="#5e3d20" stroke-width="2.400" fill="none"/>${u === 'cav' ? `<path d="M${(x - 1).toFixed(1)} ${y(9)}v-6" stroke="${c}" stroke-width="3"/><circle cx="${(x - 1).toFixed(1)}" cy="${y(17)}" r="1.900" fill="#5a3a20"/>` : `<rect x="${(x - 5).toFixed(1)}" y="${y(13)}" width="6" height="5" fill="#c9a45c"/>`}</g>`; const mo = ['truck', 'tank', 'supply', 'scout'].includes(u); return `<g><rect x="${(x - 6).toFixed(1)}" y="${y(mo ? 12 : 11)}" width="${mo ? 12 : 8}" height="7" fill="${UN[u][1]}"/>${mo ? `<circle cx="${(x - 3.5).toFixed(1)}" cy="${y(2.5)}" r="2.400" fill="#2f2a22"/><circle cx="${(x + 3.5).toFixed(1)}" cy="${y(2.5)}" r="2.400" fill="#2f2a22"/>` : `<circle cx="${(x - 2).toFixed(1)}" cy="${y(3)}" r="3" fill="none" stroke="#3a2410" stroke-width="1.300"/><path d="M${(x + 2).toFixed(1)} ${y(7)}h5v5" stroke="#5a4630" stroke-width="2.200" fill="none"/>`}</g>`; };
  const EVT = { go: (r) => `${nu(r.o.n, '人')}從${cn(r.o.a)}出發`, join: () => '會合', depot: (r, c, p) => `在${cn(c)}旁邊設了糧倉，離出發地 ${nu(p, '公里')}`, short: () => '糧不夠吃了', starve: () => '餓了好幾天，有人倒下，有人逃走', snow: (r, c) => `${cn(c)}一帶積雪很深`, mud: (r, c) => `${cn(c)}一帶全是爛泥，車輪陷住`, heat: (r, c) => `${cn(c)}一帶熱得走不動`, cold: (r, c) => `${cn(c)}一帶凍得厲害`, fever: (r, c) => `${cn(c)}一帶又濕又熱，開始有人發燒`, raid: (r, n, my) => (my ? `糧道斷了 ${n} 天（你安排的）` : `糧隊被襲，斷了 ${n} 天`), field: (r, c) => `走到${cn(c)}，在城外打了一仗`, siege: (r, c) => `走到${cn(c)}，開始圍城`, relief: (r, n) => `${nu(n, '人')}來救，在城外交手`, storm: () => '攻上城牆', win: (r) => `拿下${cn(r.o.b)}`, lose: () => '打輸了，往回走', back: () => '決定退兵', home: (r, n) => `回到${cn(r.o.a)}，剩 ${nu(n, '人')}`, gone: () => '人散光了', river: (r, c) => `${cn(c)}的河結冰了，船走不了，踩著冰過` };
  function march(u) {
    const r = S.r; if (!r) return [el('p', '', '還沒有隊伍。先到「準備出兵」選好地方，或到「歷史上的仗」挑一場。')]; const o = [], T = r.F.length, wv = r.war;
    o.push(el('p', 'say', wv ? `${A().yname(r.o.y)}，${A().pname(wv.g)}打${A().pname(wv.f)}，${wv.n > 1 ? `後來拿下 ${wv.n} 個縣。這裡走的是到${cn(r.o.b)}的那一路。` : `拿下${cn(r.o.b)}。`}${wv.sure ? '人數和日子是推算的。' : '照這套規則，光靠一路打不下來；歷史上可能是分路、圍更久，或靠談判。'}` : `${A().yname(r.o.y)}，${who(r.o.a, r.o.y)}打${cn(r.o.b)}。`));
    const c = el('div', 'agp'), b = u.btn(S.play ? '停' : '走', () => (S.play ? stop() : go()), 'hot'), i = el('input'), d = el('output'); b.id = 'agb'; i.id = 'agt'; i.type = 'range'; i.min = 0; i.max = T - 1; i.step = 1; i.value = Math.floor(S.t); i.setAttribute('aria-label', '第幾天'); i.oninput = () => { S.play = false; S.t = +i.value; A().redraw(); live(); }; d.id = 'agd'; c.append(b, i, d); o.push(c);
    const z = el('div', 'agz'); z.append(u.pills([[0, '慢'], [1, '快'], [2, '很快']], S.sp, (k) => { S.sp = k; draw_(); }), u.btn('看整條路', () => { S.follow = false; whole_(); }), u.btn('看整支隊伍', () => zoom()), u.btn('看近一點', () => zoom(2)), u.btn(S.follow ? '不跟了' : '鏡頭跟著走', () => { S.follow = !S.follow; if (S.follow) follow(); draw_(); })); o.push(z);
    const n = el('div'); n.id = 'agn'; o.push(n, u.h4('整趟路', '點圖跳到那一天')); const g = el('div', 'rch agg'); g.innerHTML = graph(r); g.onclick = (e) => { const s = g.firstChild.getBoundingClientRect(); S.play = false; S.t = clamp(Math.round((((e.clientX - s.left) / s.width) * 520 - 34) / (478 / Math.max(1, T - 1))), 0, T - 1); A().redraw(); live(); }; o.push(g, el('p', 'ckey', '紅線是人數，底下是吃的從哪裡來：黃色是後面送的，綠色是路上找的，淡色是吃身上帶的，紅色是餓著。上面的灰底是雪，藍底是大雨。'));
    o.push(u.h4('路上的事')); const l = el('ul', 'agl'); for (const [day, k, ...a] of r.ev) { const e = C.EV[k], x = el('li'); x.append(u.btn(`第 ${day} 天`, () => { S.play = false; S.t = Math.min(T - 1, day); A().redraw(); live(); }, 'ln'), document.createTextNode('　' + (EVT[e] ? EVT[e](r, ...a) : e))); l.append(x); } o.push(l);
    const dd = r.dead, ds = [['餓的和逃的', dd.hunger], ['生病', dd.ill], ['受凍', dd.cold], ['打仗', dd.fight]].filter((v) => v[1] > 0), su = r.sum; o.push(u.h4('最後'), u.kv([['結果', RES[r.res]], ['少了的人', ds.length ? ds.map(([a, b]) => `${a} ${nu(b, '人')}`).join('、') : '沒有'], ['吃掉', ton(su.ate)], ['後面送來', ton(su.line)], ['路上找到', ton(su.live)], ...(su.lost ? [['被搶走', ton(su.lost)]] : [])]));
    o.push(u.act([['走進隊伍裡看', () => into(), 'on', '用 3D 站在路邊，看這支隊伍走過去'], r.res === 'win' && !wv ? ['寫進歷史', () => { S.tab = 'res'; draw_(); }, 'hot'] : null, ['換個走法', () => { S.tab = 'plan'; if (S.war) { const q = S.war.o; Object.assign(S, { a: q.a, b: q.b, n: q.n, mo: date(S.war, 0)[1], mode: q.mode, feed: q.feed, crew: Math.round((q.crew / q.n) * 1000), guard: q.guard, cut: [], t: 0 }); calc(); } draw_(); }]], 1)); return o;
  }
  /** 只換這一天的數字，不重排整個視窗 */
  function live() {
    const r = S.r, n = document.getElementById('agn'); if (!r || !n) return; const u = U(), F = row(r, S.t), [y, mo, d] = date(r, S.t), [c] = where(r, S.t), sp = supply(r, S.t), i = document.getElementById('agt'); if (i && document.activeElement !== i) i.value = Math.floor(S.t); else if (i && S.play) i.value = Math.floor(S.t); document.getElementById('agd').textContent = `第 ${Math.floor(S.t)} 天`; document.getElementById('agb').textContent = S.play ? '停' : '走';
    const m = document.getElementById('agm'); if (m) m.setAttribute('d', `M${34 + (478 * Math.floor(S.t)) / Math.max(1, r.F.length - 1)} 6V150`);
    const dy = (v) => (v >= 95 ? (v / 100).toFixed(1).replace(/\.0$/, '') : (v / 100).toFixed(v < 10 ? 2 : 1)), fd = F[3] / 10, eat = [F[4] ? `後面送來夠吃 ${dy(F[4])} 天的` : '', F[5] ? `路上找到夠吃 ${dy(F[5])} 天的` : ''].filter(Boolean).join('，') || '沒有'; const kv = u.kv([['日子', `${mo + 1} 月 ${d} 日，${Clim.deg(F[6], 1)}，${F[7] ? `下了 ${F[7]} 毫米${F[6] < 5 ? '的雪' : '的雨'}` : '沒有下雨'}${F[8] > 2 ? `，雪深 ${F[8]} 公分` : ''}${F[9] > 400 ? '，路上都是泥' : ''}`], ['走到', `${cn(c)}附近，離出發地 ${nu(Math.round(headAt(r, S.t)), '公里')}，${PH[F[0]]}`], ['人', `${nu(F[2], '人')}${F[2] < r.o.n ? `，少了 ${nu(r.o.n - F[2], '人')}` : ''}`], ['身上的糧', F[11] ? `沒了，餓了 ${F[11]} 天` : `還夠吃 ${fd < 10 ? fd.toFixed(1) : Math.round(fd)} 天`], ['今天進來的糧', eat], ['士氣', F[10] > 650 ? '很高' : F[10] > 450 ? '還好' : F[10] > 260 ? '低落' : '快散了']]);
    const lg = where(r, S.t)[1][2], af = AFLOAT[lg] && F[0] !== 1 && F[0] !== 2, x = [kv, ...(af ? [u.h4('隊伍', `從頭到尾 ${kmt(flen(F, lg) * 1000)}`), el('p', 'hint', lg === 'rail' ? `人、馬和砲都在火車上，要 ${nu(boats(F, lg), '列')}，一列一列開。下車以後才排成縱隊。` : `人和馬都在船上，大約 ${nu(boats(F, lg), '艘')}，三艘並排往前走。上岸以後才排成縱隊。`)] : F[0] === 1 || F[0] === 2 ? [u.h4('隊伍'), el('p', 'hint', '營帳圍著城。糧隊把糧送進營裡，一部分的兵守糧倉。')] : [u.h4('隊伍', `${r.cols > 1 ? `${r.cols} 路，每一路` : '從頭到尾'} ${kmt((r.len * F[2]) / r.o.n / r.cols)}`), strip2(r, F)])]; if (r.o.feed !== 'live') { x.push(u.h4('糧道', F[12] ? '斷了' : sp.n ? `一共 ${nu(sp.n, '人')}在運` : '')); if (!sp.w.length) x.push(el('p', 'hint', sp.cap || headAt(r, S.t) < 1 ? '還在出發地，直接從倉庫領。' : '太遠了，車馬在路上就把載的糧吃光，送不到。')); else { const q = el('div', 'ags'); for (const [k, km, men, un] of sp.w) { const h = C.HAUL[k], e = el('div'); e.append(el('b', '', h.n), el('span', '', `${nu(Math.max(1, un), HV[h.k])}，每趟載 ${ton(h.cap)}，走 ${nu(Math.round(km), '公里')}`), el('i', '', nu(men, '人'))); q.append(e); } x.push(q); } }
    n.replaceChildren(...x);
  }
  function graph(r) {
    const W = 520, l = 34, w_ = 478, T = r.F.length, X = (i) => l + (w_ * i) / Math.max(1, T - 1), n = r.o.n, Y = (v) => 8 + 66 * (1 - v / n), st = Math.max(1, Math.floor(T / 170)), bw = Math.max(1.4, (w_ / T) * st * 0.92), s = []; for (let i = 0; i < T; i += st) { const F = r.F[i], a = Math.min(100, F[4]), b = Math.min(100 - a, F[5]), H = 40; if (F[8] > 5) s.push(`<rect x="${(X(i) - bw / 2).toFixed(1)}" y="6" width="${bw.toFixed(1)}" height="70" fill="rgba(150,160,170,${Math.min(0.42, F[8] / 90)})"/>`); if (F[7] >= 25 && F[6] > 5) s.push(`<rect x="${(X(i) - bw / 2).toFixed(1)}" y="6" width="${bw.toFixed(1)}" height="70" fill="rgba(70,120,160,.24)"/>`); s.push(`<rect x="${(X(i) - bw / 2).toFixed(1)}" y="${132 - (H * a) / 100}" width="${bw.toFixed(1)}" height="${(H * a) / 100}" fill="#d0a040"/><rect x="${(X(i) - bw / 2).toFixed(1)}" y="${132 - (H * (a + b)) / 100}" width="${bw.toFixed(1)}" height="${(H * b) / 100}" fill="#7f9a55"/>${a + b < 99 ? `<rect x="${(X(i) - bw / 2).toFixed(1)}" y="${132 - H}" width="${bw.toFixed(1)}" height="${(H * (100 - a - b)) / 100}" fill="${F[11] ? '#a8402c' : '#ead9ae'}"/>` : ''}`); }
    const P = r.F.map((F, i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(F[2]).toFixed(1)}`).join(''), tk = T > 200 ? 60 : T > 90 ? 30 : T > 40 ? 10 : 5, k = []; for (let i = 0; i < T; i += tk) k.push(`<text x="${X(i)}" y="147" text-anchor="middle">${i}</text>`); const ph = r.F.findIndex((F) => F[0] === 1), bk = r.F.findIndex((F) => F[0] === 3);
    return `<svg viewBox="0 0 ${W} 152" role="img" aria-label="每一天的人數和吃的">${s.join('')}<path d="M${l} 74H${W - 8}M${l} 132H${W - 8}M${l} 92H${W - 8}" stroke="rgba(80,50,20,.25)"/><text x="${l - 4}" y="14" text-anchor="end">${num(n)}</text><text x="${l - 4}" y="78" text-anchor="end">0</text><text x="${l - 4}" y="98" text-anchor="end">吃飽</text><text x="${l - 4}" y="135" text-anchor="end">0</text>${k.join('')}<path d="${P}" fill="none" stroke="#b23a22" stroke-width="2.4"/>${ph > 0 ? `<path d="M${X(ph)} 6V74" stroke="#3a2410" stroke-dasharray="2 2"/><text x="${X(ph) + 3}" y="86">走到了</text>` : ''}${bk > 0 ? `<path d="M${X(bk)} 6V74" stroke="#3a2410" stroke-dasharray="2 2"/><text x="${X(bk) + 3}" y="86">回頭</text>` : ''}<path id="agm" d="M${X(0)} 6V150" stroke="#2f6f7d" stroke-width="1.8"/></svg>`;
  }
  /* ---------- 寫進歷史 ---------- */
  function after(u) {
    const o = [], r = S.r, y = yr(), D = window.RuleDesk; if (r && r.res === 'win' && !r.war) {
      const g = own(r.o.a, r.o.y), f = own(r.o.b, r.o.y), cap = f && A().hist().pol[f].cap - 1 === r.o.b, all = f ? window.Live.J.lands(f, r.o.y) : [r.o.b], cs = cap && S.whole ? [r.o.b, ...all.filter((c) => c !== r.o.b)].slice(0, 120) : [r.o.b], in_ = D.extra().war.some((e) => e.y === r.o.y && e.to === g && e.c.includes(r.o.b));
      if (!g) o.push(el('p', '', '出兵的這一縣還沒有國家，打贏了也沒有國家可以接手，所以寫不進歷史。')); else if (g === f) o.push(el('p', '', '打的是自己國家的縣，不會換人管。')); else {
        o.push(el('p', 'say', in_ ? `${A().yname(r.o.y)}${A().pname(g)}拿下${cn(r.o.b)}這件事，已經放進要重算的歷史。` : `${A().yname(r.o.y)}，${A().pname(g)}打下了${cn(r.o.b)}。放進歷史以後，這裡就歸${A().pname(g)}，一直到原本的歷史裡它下一次換人管為止。`)); if (cap && all.length > 1) o.push(u.pills([[false, `只拿${cn(r.o.b)}`], [true, `都城破了，全國 ${all.length} 個縣都拿下`]], S.whole, (v) => { S.whole = v; draw_(); }));
        if (!in_) o.push(u.act([['放進歷史', () => { const W = D.extra().war.filter((e) => !(e.y === r.o.y && e.c.includes(r.o.b))); try { D.extra({ war: C.warcheck([...W, { y: r.o.y, to: g, c: cs }], 573, Object.keys(A().hist().pol)) }); } catch (e) { A().toast('放不進去：一次最多改四十場仗。'); } draw_(); }, 'hot']])); }
      o.push(u.h4('重算'));
    } else if (!D.extra().war.length && !D.extra().clim.length) return [el('p', 'say', '先出一次兵，打贏了，就能把那個縣換人管這件事寫進歷史，再從頭算一遍看後來會怎樣。'), ...(window.RuleStore.now() ? Clim.after(u, draw_) : [])];
    o.push(...Clim.after(u, draw_)); return o;
  }
  /* ---------- 歷史上的仗 ---------- */
  function seePast(i) { const m = core(), r = one(i); if (!r) return A().toast('那時候這一國在地圖上沒有別的縣，推不出從哪裡出兵。'); open(); S.r = S.war = r; S.G = null; S.t = 0; S.tab = 'go'; w.b.scrollTop = 0; const Y = A().hist().Y; let q = 0; while (q + 1 < Y.length && Y[q + 1] <= r.o.y) q++; if (A().q() !== q) A().setP(q); draw_(); whole_(); setTimeout(() => S.r === r && go(), 1000); }
  function list(u) {
    const m = core(), a = A(), o = [], y = yr(), cap = window.Live?.living?.() ? window.Live.cap?.() : null, L = S.W.map((w_, i) => ({ i, y: m.when(i, S.W), w: w_ })).filter((v) => !(cap != null && a.st.mine) || v.y <= y).sort((p, q) => p.y - q.y), N = S.near ? L.filter((v) => Math.abs(v.y - y) <= 260) : L;
    o.push(el('p', 'say', '地圖上每一次換人管，背後都有一支隊伍走過去。人數、日子和路線是照那時候的人口、路和天氣推出來的。'), u.pills([[true, `${a.yname(y)}前後`], [false, `全部 ${L.length} 場`]], S.near, (v) => { S.near = v; draw_(); })); if (!N.length) o.push(el('p', '', '這前後兩百多年沒有哪一國吞掉別國的縣。'));
    const q = el('div', 'agw'); for (const v of N) { const b = u.btn('', () => seePast(v.i)); b.append(el('b', '', a.yname(v.y)), el('span', '', `${a.pname(v.w.g)}拿下${a.pname(v.w.f)}的${v.w.cs.length > 1 ? ` ${v.w.cs.length} 個縣` : cn(v.w.cs[0])}`)); q.append(b); } o.push(q); return o;
  }
  /** 選地方：地圖上點到的縣交給軍隊視窗 */
  function take(c) { if (!S.pick || !isOpen()) return false; const k = S.pick; S.pick = null; if (c === S[k === 'a' ? 'b' : 'a']) { A().toast('出發和要打的不能是同一個縣。'); return true; } S[k] = c; if (k === 'a') S.n = 0; S.tab = 'plan'; re(); return true; }
  const hr = (m, k) => { const h = m / 1000 / (k >= 7 ? 25 : 4); return h < 0.75 ? `${Math.max(5, Math.round(h * 12) * 5)} 分鐘` : `${h < 10 ? h.toFixed(1).replace(/\.0$/, '') : Math.round(h)} 小時`; };
  /** 3D 裡每一段走過來的時候說一句：這一段是誰、多少、排多長 */
  function tale3(r, F) {
    const sc = F[2] / r.o.n / r.cols, seen = {}, T = r.m.herd ? { cav: ['整支軍隊都騎馬，每個人還多牽兩三匹，累了就換。', '後面還是騎兵。'] } : { cav: ['走在最前面的是騎兵。他們先去看前面有沒有敵人、橋還在不在。', '最後面也是騎兵，防著有人從後面追上來。'], foot: ['先頭的步兵。他們要一邊走一邊修路、搭橋。', '這是主力。前面的人已經走了很遠，後面的人才剛出營。', '走在最後的步兵，護著車隊。'], chariot: ['戰車。一輛車兩匹馬，車上站著駕車的和拿武器的。'], gun: ['砲。一門要好幾匹馬拉，走得最慢，路一爛就陷住。'], cart: ['輜重車，載糧、帳篷和鍋。車隊壞一輛，後面全部跟著停。'], pack: ['馱馬。沒有好路、車走不了的地方，全靠牠們。'], porter: ['挑夫。每個人挑的糧，自己在路上也要吃掉一部分。'], scout: ['偵察車走在最前面。'], tank: ['裝甲車。每走一天要吃掉好幾百公升的油。'], truck: ['運兵車。一輛載十六個人，車和車之間要隔開，免得一次被炸到。'], supply: ['補給車：油、彈藥、糧。前面的車全靠它們。'] };
    return r.col.map(([u, n, , m]) => { const i = (seen[u] = (seen[u] ?? -1) + 1), t = T[u] || [''], w = t[Math.min(i, t.length - 1)]; return `${UN[u][0]} ${nu(Math.max(1, n * sc), ['foot', 'cav', 'porter'].includes(u) ? '人' : u === 'pack' ? '匹' : u === 'gun' ? '門' : '輛')}，排了 ${kmt(m * sc)}。${w}${F[11] > 2 ? '他們好幾天沒吃飽了。' : ''}`; });
  }
  /** 給 3D：這一天、這支隊伍長什麼樣子。只給畫面，不進規則也不進存檔 */
  function scene(r = S.r, t = S.t) { if (!r) return null; const F = row(r, t), [y, mo, d] = date(r, t), [c] = where(r, t), g = own(r.o.a, r.o.y); return { c, y: Math.min(2989, y), mo, d, n: F[2], k: r.m.k, herd: r.m.herd, col: r.col.map((v) => [v[0], Math.max(1, Math.round((v[1] * F[2]) / r.o.n)), v[2]]), len: r.len, cols: r.cols, g: colr(g), ph: F[0], t: F[6], rain: F[7], snow: F[8], mud: F[9], mor: F[10], hun: F[11], t_: r.m.t, say: tale3(r, F), sub: `${nu(F[2], '人')}，${r.cols > 1 ? `分 ${r.cols} 路，每一路` : ''}從頭到尾 ${kmt((r.len * F[2]) / r.o.n / r.cols)}，全部走過去要 ${hr((r.len * F[2]) / r.o.n / r.cols, r.m.k)}。這裡每一段只演前面一小截。${Clim.deg(F[6], 1)}，${sky(F)}。`, sup: supply(r, t).w.map((v) => [C.HAUL[v[0]].k, v[3]]) }; }
  function into() { const m = scene(); stop(); if (!m) return; window.Live.go('tile', { c: m.c, y: m.y, march: m }); }
  return { S, core, open, draw, tap, take, year, scene, go, stop, zoom, whole: whole_, seePast, calc, draw_, get on() { return isOpen() && !!S.r; } };
})();
