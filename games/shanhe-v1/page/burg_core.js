/* 地塊、房子和城牆：地圖的田塊層和 3D 地形讀的是同一份，所以地圖上有房子的地方，走進去一定有房子。
   逐函式對應 src/burg_candidate.py，兩邊的結果必須相同。全部是整數：長度公釐，方向是 1024 分之幾。說明寫在 Python 那一份。 */
(function (root) {
  'use strict';
  const D = (a, b) => Math.floor(a / b),
    clamp = (v, a, b) => Math.max(a, Math.min(b, v)),
    isqrt = (n) => { let r = Math.floor(Math.sqrt(n)); while (r * r > n) r--; while ((r + 1) * (r + 1) <= n) r++; return r; },
    hyp = (a, b) => isqrt(a * a + b * b),
    h32 = (x, y, k) => { let h = (Math.imul(x, 374761393) + Math.imul(y, 668265263) + Math.imul(k, 2246822519 | 0)) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); return (h ^ (h >>> 16)) >>> 0; },
    cmp = (a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1; return 0; };
  /** 城防認得的東西，照這個順序寫成一串 0 和 1 */
  const WALL = ['pali', 'moatw', 'rammed', 'bast', 'barb', 'defend', 'brickw', 'hollow', 'starf', 'fortc', 'wire', 'shelt', 'samx', 'xbow', 'treb', 'gun'];
  // 面貌：聚落初起 青銅夯土 鐵器磚瓦 印刷商市 火器遠航 蒸汽工業 電力都會 生態城市
  const TOWN = [0, 2, 5, 11, 14, 19, 28, 24], //            城裡加城外街區，幾塊地
    IN = [0, 2, 5, 9, 11, 11, 11, 11], //                  牆圍住幾塊
    HAM = [1, 3, 4, 5, 6, 6, 5, 4], //                     一個村子散在幾塊地上
    LONE = [1, 2, 4, 6, 9, 9, 6, 5], //                    單獨的農家
    FLD = [8, 34, 82, 140, 178, 172, 128, 104]; //         開墾到第幾塊
  /** 牆外面要空出多寬：護城河、護岸 */
  const OUT = [0, 13000, 34000, 34000, 66000];
  /** 一種房子：左右隔多遠、前後隔多遠、背對背隔多遠 */
  const LOT = [[7600, 15000, 0], [8600, 23000, 10000], [10400, 25500, 11500], [8000, 25500, 9800], [9400, 27000, 12000], [40000, 60000, 0], [33000, 48000, 0], [30000, 44000, 0]];

  // ---------- 幾何 ----------
  const pts = (p) => { const o = []; for (let i = 0; i < p.length; i += 2) o.push([p[i], p[i + 1]]); return o; };
  const area2 = (p) => { let s = 0; for (let i = 0; i < p.length; i += 2) { const j = (i + 2) % p.length; s += p[i] * p[j + 1] - p[j] * p[i + 1]; } return s; };
  const inside = (p, x, y) => { let c = false; for (let i = 0, j = p.length - 2; i < p.length; j = i, i += 2) { const xi = p[i], yi = p[i + 1], xj = p[j], yj = p[j + 1]; if (yi > y !== yj > y) { const t = (xj - xi) * (y - yi) - (x - xi) * (yj - yi); if (yj > yi ? t > 0 : t < 0) c = !c; } } return c; };
  /** 點到線段的距離 */
  function seg(x, y, ax, ay, bx, by) { const dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy, t = clamp(D((x - ax) * dx + (y - ay) * dy, Math.max(1, D(L, 1024))), 0, 1024); return hyp(ax + D(dx * t, 1024) - x, ay + D(dy * t, 1024) - y); }
  /** 大路到城邊就停，城裡換成從城門通到廣場的街 */
  function trim(E, core, r) { const out = []; let cur = []; for (let i = 0; i + 3 < r.length; i += 2) { const ax = r[i], ay = r[i + 1], rx = r[i + 2] - ax, ry = r[i + 3] - ay, ts = [0, 1024]; for (const e of E) { const ex = D(e.dx * e.l, 1024), ey = D(e.dy * e.l, 1024), q = rx * ey - ry * ex; if (!q) continue; const a = (e.x - ax) * ey - (e.y - ay) * ex, b = (e.x - ax) * ry - (e.y - ay) * rx, s = q < 0 ? -1 : 1; if (a * s >= 0 && a * s <= q * s && b * s >= 0 && b * s <= q * s) ts.push(Math.min(1024, D(a * s, Math.max(1, D(q * s, 1024))))); } ts.sort((a, b) => a - b); const z = (t) => [ax + D(rx * t, 1024), ay + D(ry * t, 1024)]; for (let j = 0; j + 1 < ts.length; j++) { const t0 = ts[j], t1 = ts[j + 1]; if (t1 <= t0) continue; if (inside(core, ...z(D(t0 + t1, 2)))) { if (cur.length) out.push(cur); cur = []; } else { if (!cur.length) cur = z(t0); cur.push(...z(t1)); } } } if (cur.length) out.push(cur); return out; }
  /** 離一條折線多遠；超過 lim 就不細算 */
  function near(l, x, y, lim) { let b = lim; for (let i = 0; i + 3 < l.length; i += 2) { const ax = l[i], ay = l[i + 1], bx = l[i + 2], by = l[i + 3]; if (x < Math.min(ax, bx) - b || x > Math.max(ax, bx) + b || y < Math.min(ay, by) - b || y > Math.max(ay, by) + b) continue; b = Math.min(b, seg(x, y, ax, ay, bx, by)); } return b; }
  /** 幾塊地併起來的外圍。相鄰的兩塊共用同一條邊、方向相反，會抵消 */
  function outline(ps) {
    const E = new Map(), k4 = (a, b, c, d) => a + ',' + b + ',' + c + ',' + d; for (const p of ps) for (let i = 0; i < p.length; i += 2) { const j = (i + 2) % p.length, b = k4(p[j], p[j + 1], p[i], p[i + 1]); if (E.has(b)) E.delete(b); else E.set(k4(p[i], p[i + 1], p[j], p[j + 1]), [p[i], p[i + 1], p[j], p[j + 1]]); }
    const S = new Map(); for (const e of E.values()) { const k = e[0] + ',' + e[1]; (S.get(k) || S.set(k, []).get(k)).push(e); } let best = [], ba = 0; for (const e0 of E.values()) { const s = e0[0] + ',' + e0[1]; if (!S.get(s) || !S.get(s).includes(e0)) continue; const r = []; let e = e0; for (;;) { const k = e[0] + ',' + e[1], l = S.get(k); l.splice(l.indexOf(e), 1); r.push(e[0], e[1]); const n = S.get(e[2] + ',' + e[3]); if (!n || !n.length) break; e = n[0]; } const a = Math.abs(area2(r)); if (a > ba) { ba = a; best = r; } } return best;
  }
  /** 去掉幾乎在直線上的點 */
  function simple(p, eps) { const q = pts(p); for (;;) { let b = eps, k = -1; if (q.length <= 4) break; for (let i = 0; i < q.length; i++) { const a = q[(i + q.length - 1) % q.length], c = q[(i + 1) % q.length], d = seg(q[i][0], q[i][1], a[0], a[1], c[0], c[1]); if (d < b) { b = d; k = i; } } if (k < 0) break; q.splice(k, 1); } return q.flat(); }
  const unit = (dx, dy) => { const l = Math.max(1, hyp(dx, dy)); return [D(dx * 1024, l), D(dy * 1024, l)]; };
  /** 整圈往外推 d */
  function push(p, d) { const q = pts(p), n = q.length, sg = area2(p) > 0 ? 1 : -1, N = q.map((a, i) => { const b = q[(i + 1) % n], [x, y] = unit(b[0] - a[0], b[1] - a[1]); return [y * sg, -x * sg]; }), o = []; for (let i = 0; i < n; i++) { const a = N[(i + n - 1) % n], b = N[i], x = a[0] + b[0], y = a[1] + b[1], [ux, uy] = unit(x, y), c = Math.max(640, D(ux * b[0] + uy * b[1], 1024)); o.push(q[i][0] + D(ux * d, c), q[i][1] + D(uy * d, c)); } return o; }
  /** 沿著一圈，每一段：起點、方向、長度、往外的方向 */
  function edges(p) { const q = pts(p), sg = area2(p) > 0 ? 1 : -1; return q.map((a, i) => { const b = q[(i + 1) % q.length], [x, y] = unit(b[0] - a[0], b[1] - a[1]); return { x: a[0], y: a[1], dx: x, dy: y, l: hyp(b[0] - a[0], b[1] - a[1]), nx: y * sg, ny: -x * sg }; }); }

  // ---------- 地塊 ----------
  function size9(q) { const p = q.p; if (!q.c) { let sx = 0, sy = 0; const m = p.length / 2; for (let i = 0; i < p.length; i += 2) { sx += p[i]; sy += p[i + 1]; } q.c = [D(sx, m), D(sy, m)]; } q.a = D(Math.abs(area2(p)), 2000000); const e = edges(simple(p, 9000)); let b = e[0]; for (const z of e) if (z.l > b.l) b = z; q.ax = [b.dx, b.dy]; return q; }
  /** 每塊地補上中心、面積、鄰居、長邊的方向 */
  function finish(M) {
    const E = new Map(); M.plots.forEach((q, n) => { const p = q.p; for (let i = 0; i < p.length; i += 2) { const j = (i + 2) % p.length; E.set(p[i] + ',' + p[i + 1] + ',' + p[j] + ',' + p[j + 1], n); } size9(q); });
    M.plots.forEach((q, n) => { const s = new Set(), p = q.p; let open = 0; for (let i = 0; i < p.length; i += 2) { const j = (i + 2) % p.length, k = E.get(p[j] + ',' + p[j + 1] + ',' + p[i] + ',' + p[i + 1]); if (k === undefined) open++; else if (k !== n) s.add(k); } q.nb = [...s].sort((a, b) => a - b); q.open = open; }); return M;
  }
  /** 示範河谷：地塊是地圖原本畫好的，換算成公釐，原點在河谷正中央 */
  function valley(V) { const z = (v) => D((v - V.q / 2) * V.w, V.q), Z = (l) => l.map(z); return finish({ vl: 1, K: V.k, u: V.u, town: Z(V.va), homes: [{ n: 'farm1', x: z(V.vb[0]), y: z(V.vb[1]), m: 10 }], roads: [...V.roads.map(Z), Z(V.bridge)], river: Z(V.river), rw: V.rw, plots: V.plots.map((p, i) => ({ p: Z(p), c: Z(V.c[i]), h: V.h[i], sd: V.sd[i], t: V.t[i], fr: V.fr[i] })) }); }
  const A = 150000;
  /** 歪歪扭扭的格子：一格約 150 公尺。別的縣的地塊、每一縣城外的村子和街區都從這張格子切出來 */
  function lattice(T, ox, oy, u, K) {
    const SX = T.S * 18, SY = T.S * 12;
    const v = [-u[1], u[0]], VC = new Map(), MC = new Map(), rv = (x, y) => T.river(x + ox, y + oy), jit = (i, j, k, m) => D(((h32(i, j, K + k) % 2001) - 1000) * m, 1000), at = (a, b) => [D(u[0] * a + v[0] * b, 1024), D(u[1] * a + v[1] * b, 1024)], calm = (i, j) => { const [x, y] = at(i * A, j * A); return x * x + y * y < 480000 * 480000; };
    const vx = (i, j) => { const k = i + ',' + j; let q = VC.get(k); if (q) return q; const m = calm(i, j) ? 12000 : 42000; q = at(i * A + jit(i, j, 301, m), j * A + jit(i, j, 302, m)); let r = rv(...q); if (r && r[0] < 11000) { out: for (let s = 1; s < 8; s++) for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, 1], [1, -1], [-1, -1]]) { const z = [q[0] + a * s * 9000, q[1] + b * s * 9000]; r = rv(...z); if (!r || r[0] >= 11000) { q = z; break out; } } } VC.set(k, q); return q; };
    const mid = (i, j, a) => { const k = i + ',' + j + ',' + a; let q = MC.get(k); if (q) return q; const p = vx(i, j), z = a ? vx(i, j + 1) : vx(i + 1, j), m = calm(i, j) ? 2500 : 13000, d = unit(z[0] - p[0], z[1] - p[1]), w = jit(i, j, 303 + a, m); q = [D(p[0] + z[0], 2) + D(-d[1] * w, 1024), D(p[1] + z[1], 2) + D(d[0] * w, 1024)]; MC.set(k, q); return q; };
    const ring = (i, j) => [vx(i, j), mid(i, j, 0), vx(i + 1, j), mid(i + 1, j, 1), vx(i + 1, j + 1), mid(i, j + 1, 0), vx(i, j + 1), mid(i, j, 1)], ok = new Map(), good = (i, j) => { const k = i + ',' + j; if (ok.has(k)) return ok.get(k); let g = 1, lo = 1e12, hi = -1e12; const r = ring(i, j), c = [D(r[0][0] + r[4][0], 2), D(r[0][1] + r[4][1], 2)]; for (const [x, y] of [c, ...r]) { const X = x + ox, Y = y + oy; if (X < 2000 || Y < 2000 || X >= SX - 2000 || Y >= SY - 2000) { g = 0; break; } const q = T.river(X, Y), h = T.height(X, Y); if (q && q[0] < 5000 || h < 1300) { g = 0; break; } lo = Math.min(lo, h); hi = Math.max(hi, h); } if (g && hi - lo > 28000) g = 0; if (g) { for (let i2 = 0; i2 < 8 && g; i2 += 2) { const a = r[i2], b = r[(i2 + 4) % 8], q = rv(D(a[0] + b[0] + 2 * c[0], 4), D(a[1] + b[1] + 2 * c[1], 4)); if (q && q[0] < 5000) g = 0; } } ok.set(k, g); return g; };
    return { at, rv, calm, ring, good };
  }
  /** 別的縣：從城的位置鋪一張歪歪扭扭的格子，避開河和陡坡。原點在城中心，座標加上 O 就是整張地形的座標 */
  function mesh(T) {
    const P = T.place, ox = P.port.x, oy = P.port.y, K = T.K, H = [['port', 1000000], ['farm1', 520000], ['farm2', 520000]].map(([n, r]) => ({ n, x: P[n].x - ox, y: P[n].y - oy, r })); let u = [[1024, 0], [1003, 205], [989, -265], [946, 392]][K % 4], best = 500000; for (const g of T.segs) { const d = seg(ox, oy, g[0], g[1], g[2], g[3]); if (d < best) { best = d; u = unit(g[2] - g[0], g[3] - g[1]); } }
    const v = [-u[1], u[0]], { at, rv, calm, ring, good } = lattice(T, ox, oy, u, K);
    const C = []; for (const h of H) { const a = D(h.x * u[0] + h.y * u[1], 1024), b = D(h.x * v[0] + h.y * v[1], 1024), i0 = D(a, A), j0 = D(b, A), n = D(h.r, A) + 1; for (let j = j0 - n; j <= j0 + n; j++) for (let i = i0 - n; i <= i0 + n; i++) { const [x, y] = at(i * A + D(A, 2), j * A + D(A, 2)), dx = x - h.x, dy = y - h.y; if (dx * dx + dy * dy < h.r * h.r) C.push([i, j]); } }
    const seen = new Set(), L = []; for (const [i, j] of C) { const k = i + ',' + j; if (seen.has(k) || !good(i, j)) continue; seen.add(k); const r = ring(i, j), z = h32(i, j, K + 305) % 100, t = calm(i, j), k2 = i + 1 + ',' + j; if (!t && z < 22 && !seen.has(k2) && C.some((q) => q[0] === i + 1 && q[1] === j) && good(i + 1, j)) { seen.add(k2); L.push([outline([r.flat(), ring(i + 1, j).flat()]), i, j, 0]); } else if (!t && z >= 22 && z < 46) { L.push([[r[0], r[1], r[5], r[6], r[7]].flat(), i, j, 0]); L.push([[r[1], r[2], r[3], r[4], r[5]].flat(), i, j, 1]); } else L.push([r.flat(), i, j, 0]); }
    const plots = L.map(([p, i, j, s]) => { let sx = 0, sy = 0; const m = p.length / 2; for (let n = 0; n < p.length; n += 2) { sx += p[n]; sy += p[n + 1]; } const c = [D(sx, m), D(sy, m)], q = rv(...c), z = T.height(c[0] + ox, c[1] + oy), e = h32(i, j, K + 307 + s) % 100, d = Math.min(...H.map((h) => hyp(c[0] - h.x, c[1] - h.y))); return { p, c, h: q ? Math.max(0, z - q[2]) : Math.max(0, z - T.place.port.z + 3000), sd: 1, t: e < 52 ? 1 : e < 74 ? 2 : e < 88 ? 3 : 4, fr: 0, o: [d + (e % 40) * 6000, j, i, s] }; }).sort((a, b) => cmp(a.o, b.o)); plots.forEach((q, i) => { q.fr = i; });
    const loc = (p) => p.flatMap(([x, y]) => [x - ox, y - oy]); return finish({ vl: 0, O: [ox, oy], K, u, town: [0, 0], homes: H.slice(1).map((h) => ({ n: h.n, x: h.x, y: h.y, m: 9 })), roads: T.road.map((r) => loc(r.p)), river: null, rw: 0, plots, cs: new Set(C.map((q) => q[0] + ',' + q[1])) });
  }

  // ---------- 真實大小：城有多大、旁邊有幾個村子 ----------
  const HA = [[0, 0], [200, 47], [500, 85], [1000, 133], [2000, 209], [5000, 379], [10000, 595], [20000, 934], [50000, 1694], [100000, 2658], [200000, 4171], [500000, 7567], [1000000, 11874], [3000000, 24250]],
    URB = [0, 15, 50, 110, 150, 330, 600, 640],
    SHR = [[1, 1000], [2, 667], [4, 480], [8, 368], [16, 296], [32, 246], [64, 211]],
    PRIME = [0, 20, 12, 10, 12, 30, 25, 20],
    DEN = [0, 0, 0, 0, 0, 130, 75, 85],
    VS = [60, 120, 250, 330, 400, 450, 500, 380],
    NEAR = [6, 6, 5, 4, 4, 3, 2, 2],
    DCAP = [8, 20, 60, 160, 260, 320, 300, 260];
  const tab = (t, x) => { if (x <= t[0][0]) return t[0][1]; for (let i = 0; i + 1 < t.length; i++) if (x < t[i + 1][0]) return t[i][1] + D((t[i + 1][1] - t[i][1]) * (x - t[i][0]), t[i + 1][0] - t[i][0]); return t[t.length - 1][1]; };
  /** 這一縣的城有多大、城邊看得到幾個村子。係數的出處寫在 Python 那一份 */
  function size(k, f, km2, pop, cap = 0, realm = 0) {
    if (k < 0) return { tp: 0, ha: 0, nv: 0, vs: 0, den: 0, n: 0 };
    const n = Math.max(1, D(km2, 1200)), g = Math.min(7, k + 1), u = URB[k] + D((URB[g] - URB[k]) * f * 7, 10000), city = D(pop * u, 1000); let tp = D(city * tab(SHR, n), 1000); if (cap) tp = Math.min(tp + D(realm * PRIME[k], 1000), Math.max(tp, D(pop * 6, 10)));
    let a = tab(HA, tp); if (k === 5) a = Math.max(a, a + D((D(tp * 10, DEN[5]) - a) * f, 1000)); if (k === 6) a = Math.max(a, D(tp * 10, DEN[5] + D((DEN[6] - DEN[5]) * f, 1000))); if (k === 7) a = Math.max(a, D(tp * 10, DEN[7]));
    const den = Math.min(DCAP[k], D(Math.max(0, pop - city) * NEAR[k], Math.max(1, km2))); return { tp, ha: k ? Math.min(999999, a) : 0, nv: clamp(D(den * 216, VS[k]), den < 1 ? 0 : 1, 46), vs: VS[k], den, n };
  }
  /** 城外：村子、村邊的田、以後才蓋得到的街區，都先切好排好隊，哪一年用到第幾個由 plan() 決定。接在原本的地塊後面，前面的編號不動 */
  function wide(M, T) {
    if (M.n0 !== undefined) return M;
    const P = M.plots, n0 = P.length, K = M.K, u = M.u, [ox, oy] = M.O, [tx, ty] = M.town, S = T.S, { at, rv, good, ring } = lattice(T, ox, oy, u, K), v = [-u[1], u[0]], cs = M.cs, SX = S * 18, SY = S * 12, H2 = D(A, 2); M.n0 = n0; M.rv = M.vl ? [] : T.segs.map((g) => [g[0] - ox, g[1] - oy, g[2] - ox, g[3] - oy, Math.max(g[4], g[5])]); delete M.cs;
    const used = (i, j) => { if (cs) return cs.has(i + ',' + j); const [x, y] = at(i * A + H2, j * A + H2); return Math.abs(x) < 1800000 && Math.abs(y) < 1800000; }, cell = (x, y) => [D(D(x * u[0] + y * u[1], 1024), A), D(D(x * v[0] + y * v[1], 1024), A)], Q = [], toRoad = (x, y, lim) => { let m = lim; for (const l of M.roads) m = Math.min(m, near(l, x, y, lim)); return m; };
    for (const [r, c] of T.cells) {
      if (!['plain', 'hill', 'coast'].includes(T.kind['r' + r + 'c' + c].t)) continue;
      for (let z = 0; z < 5; z++) {
        let x = c * S + D(S * (60 + (h32(r * 64 + c, z, K + 401) % 880)), 1000) - ox, y = r * S + D(S * (60 + (h32(r * 64 + c, z, K + 402) % 880)), 1000) - oy; const [i, j] = cell(x, y);
        if (hyp(x - tx, y - ty) < 1250000 || used(i, j) || !good(i, j)) continue;
        [x, y] = at(i * A + H2, j * A + H2); const q = rv(x, y), d = q ? D(q[0], 1000) : 700, rd = D(toRoad(x, y, 900000), 1000);
        Q.push([D(Math.abs(d - 350), 2) + D(Math.max(0, T.height(x + ox, y + oy) - T.lo), 500) + D(rd, 3) + (h32(i, j, K + 403) % 160), i, j, x, y]);
      }
    }
    const vs = []; for (const q of Q.sort(cmp)) { if (vs.length === 46) break; if (vs.every((z) => hyp(q[3] - z[2], q[4] - z[3]) >= 950000) && M.homes.every((h) => hyp(q[3] - h.x, q[4] - h.y) >= 800000)) vs.push(q.slice(1)); }
    const took = new Set(vs.map((q) => q[0] + ',' + q[1])); M.vs = [];
    const plot = (i, j, o) => { const q = size9({ p: ring(i, j).flat(), ...o }), r = rv(...q.c), z = T.height(q.c[0] + ox, q.c[1] + oy), e = h32(i, j, K + 307) % 100; q.h = r ? Math.max(0, z - r[2]) : Math.max(0, z - T.place.port.z + 3000); q.sd = 1; q.t = e < 52 ? 1 : e < 74 ? 2 : e < 88 ? 3 : 4; q.nb = []; q.open = 1; q.g = [i, j, 1]; P.push(q); };
    vs.forEach(([i, j], n) => {
      const a = P.length; plot(i, j, { w: 1, v: n, fr: 0 }); const l = []; for (let di = -2; di < 3; di++) for (let dj = -2; dj < 3; dj++) if (di || dj) l.push([di * di + dj * dj, h32(i + di, j + dj, K + 404), i + di, j + dj]); let m = 0;
      for (const [, , i2, j2] of l.sort(cmp)) { const k = i2 + ',' + j2; if (took.has(k) || used(i2, j2) || !good(i2, j2)) continue; took.add(k); plot(i2, j2, { w: 2, v: n, fr: m }); m++; }
      M.vs.push([a, P.length]);
    });
    const flat = (l) => l.flatMap(([x, y]) => [x - ox, y - oy]); M.trk = T.rw && M.vl ? T.road.filter((w) => w.a === 'farm1' || w.a === 'farm2').map((w) => flat(w.p)) : []; M.lanes = T.rw ? T.lanes(M.vs.map(([a]) => [P[a].c[0] + ox, P[a].c[1] + oy])).map(flat) : [];
    const L = [], [ci, cj] = cell(tx, ty);
    for (let j = D(cj, 2) * 2 - 62; j < D(cj, 2) * 2 + 64; j += 2) for (let i = D(ci, 2) * 2 - 62; i < D(ci, 2) * 2 + 64; i += 2) {
      const f = []; for (const b of [0, 1]) for (const a of [0, 1]) if (!used(i + a, j + b)) f.push([i + a, j + b, 1]);
      for (const [a, b, m] of f.length === 4 ? [[i, j, 2]] : f) {
        const [x, y] = at(a * A + D(A * m, 2), b * A + D(A * m, 2)), h = m === 2 ? 143000 : 45000, X = x + ox, Y = y + oy; if (Math.abs(x - tx) > 9000000 || Math.abs(y - ty) > 6500000 || X < h * 2 || Y < h * 2 || X >= SX - h * 2 || Y >= SY - h * 2) continue;
        const p = []; for (const [e, g] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) p.push(x + D(u[0] * e * h + v[0] * g * h, 1024), y + D(u[1] * e * h + v[1] * g * h, 1024)); let H = [];
        for (const [e, g] of [[x, y], ...pts(p)]) { const r = rv(e, g), z = T.height(e + ox, g + oy); if (r && r[0] < 5000 || z < 1300) { H = null; break; } H.push(z); }
        if (!H || Math.max(...H) - Math.min(...H) > 15000 * m) continue;
        const rd = toRoad(x, y, 260000); L.push({ p, c: [x, y], w: 3, o: [hyp(x - tx, y - ty) + (h32(a, b, K + 405) % 140) * 1000 - (260000 - rd), a, b], h: Math.max(0, H[0] - T.place.port.z + 3000), sd: 1, t: 1, fr: 0, a: D(4 * h * h, 1000000), ax: [...u], nb: [], open: 1, g: [a, b, m] });
      }
    }
    L.sort((a, b) => cmp(a.o, b.o)); M.b0 = P.length; for (const q of L) P.push(q); return M;
  }

  // ---------- 這個時候長什麼樣子 ----------
  /** 牆的種類：0 沒有、1 壕溝木柵、2 夯土牆、3 磚包的城牆、4 稜堡 */
  function kind(sp) { const f = (k) => sp.w[WALL.indexOf(k)] === '1', k = sp.k; if (k < 1) return k === 0 && f('pali') ? 1 : 0; if (k > 5) return 0; if (f('starf') && sp.own && k > 2 && k < 5) return 4; if (f('brickw') && sp.own && (f('gun') || sp.cap) && k > 2) return 3; if (f('rammed') || f('brickw')) return 2; return f('pali') ? 1 : 0; }
  const grow = (T, k, f) => D(T[k] * 1000 + (T[Math.min(7, k + 1)] - T[k]) * D(f * 7, 10) + 500, 1000);
  /** sp：k 面貌 −1 到 7、f 這個面貌過了千分之幾、w 城防那一串、own 有沒有國家、cap 是不是都城 */
  function plan(M, sp) {
    const P = M.plots, N = P.length, n = M.n0 ?? N, k = Math.max(0, sp.k), f = (z) => sp.w[WALL.indexOf(z)] === '1', st = new Array(N).fill(0), use = new Array(N).fill(0), [tx, ty] = M.town, dist = (i, x, y) => hyp(P[i].c[0] - x, P[i].c[1] - y), out = { st, use, town: [], hs: [], wall: null, plaza: k ? 30000 : 12000, hall: null, ways: [], moat: null, k, n: new Array(N).fill(0), posts: [], roads: M.roads, rdn: M.roads.map(() => 1), off: P.map((_, i) => +(i >= n)), bk: [], vil: [], ha: 0, lanes: [], trk: [] }; if (!n) return out; out.lanes = (M.lanes || []).slice(0, sp.nv || 0); out.trk = M.trk || [];
    let s0 = 0; for (let i = 0; i < n; i++) if (dist(i, tx, ty) < dist(s0, tx, ty)) s0 = i; for (let i = 0; i < n; i++) if (inside(P[i].p, tx, ty)) { s0 = i; break; }
    // 城鎮：從中心一塊接一塊往外長，不跳過，也不過河；旁邊越多已經是城的越先，才不會東凸一塊西凸一塊
    const ha = sp.ha, lim = ha === undefined ? 0 : ha * 1000; let wl = D(lim * [0, 100, 100, 82, 79, 50, 30, 30][k], 100); if (k > 4) wl = Math.min(wl, 1200000); const core9 = new Set(); let top = 0; for (let i = 0; i < n; i++) if (M.vl || dist(i, tx, ty) < 1050000) { core9.add(i); if (P[i].sd === P[s0].sd) top += P[i].a; } top = D(top * (M.vl ? 60 : 90), 100);
    const nT = sp.k < 1 ? 0 : ha === undefined ? grow(TOWN, k, sp.f) : 9999, T = []; let nW = ha === undefined ? Math.min(nT, IN[k]) : 0, got = 0; if (nT) { const S = new Set([s0]); T.push(s0); got = P[s0].a; if (ha !== undefined) nW = 1; while (T.length < nT && (ha === undefined || got < Math.min(lim, top))) { let b = null; for (const i of T) for (const j of P[i].nb) if (!S.has(j) && P[j].sd === P[s0].sd && (ha === undefined || core9.has(j))) { const c = [dist(j, tx, ty) + (P[j].h < 900 ? 70000 : 0) + D(P[j].h, 40) - P[j].nb.filter((z) => S.has(z)).length * 45000, j]; if (!b || cmp(c, b) < 0) b = c; } if (!b) break; S.add(b[1]); T.push(b[1]); got += P[b[1]].a; if (ha !== undefined && got <= wl) nW = T.length; } }
    const hole = (l) => { const S = new Set(l); for (let i = 0; i < n; i++) if (!S.has(i) && !P[i].open && P[i].nb.length && P[i].nb.every((j) => S.has(j))) l.push(i); return l; }, W = hole(T.slice(0, nW)), all = hole([...new Set([...W, ...T])]); W.forEach((i) => { st[i] = 1; }); all.forEach((i) => { if (!st[i]) st[i] = 2; }); out.town = all;
    // 村莊：散在自己那一帶；單獨的農家隔得更開
    const homes = sp.k < 1 ? [{ n: 'port', x: tx, y: ty, m: 6 }, ...M.homes] : M.homes, vil = []; for (const h of homes) { const l = P.slice(0, n).map((q, i) => [dist(i, h.x, h.y) + (h32(i, 7, M.K) % 60) * 1000, i]).filter((q) => !st[q[1]] && q[0] < 420000).sort(cmp).slice(0, Math.min(h.m, HAM[k])); l.forEach(([, i], j) => { st[i] = 3; vil.push([i, j, h]); }); }
    const lone = []; for (const [, i] of P.slice(0, n).map((q, i) => [h32(i, 11, M.K), i]).sort(cmp)) { if (lone.length >= LONE[k]) break; if (st[i] || P[i].h < 700 || P[i].a < 4000 || [...lone, ...vil.map((q) => q[0])].some((j) => dist(j, ...P[i].c) < 230000) || all.some((j) => dist(j, ...P[i].c) < 170000)) continue; lone.push(i); st[i] = 4; }
    const nF = sp.k < 0 ? 0 : ha === undefined ? D(grow(FLD, k, sp.f) * n, 249) : 0; P.slice(0, n).forEach((q, i) => { use[i] = st[i] ? 5 : q.fr < nF ? (q.t === 5 ? 2 : q.t) : 0; });
    // 城牆：牆裡那幾塊地的外圍
    if (ha !== undefined && sp.k >= 0) { const l = []; for (let i = 0; i < n; i++) if (!st[i]) l.push([P[i].fr, i]); l.sort(cmp); for (const [, i] of l.slice(0, D(l.length * (ha >= 1000 && k < 6 ? 92 : [12, 34, 62, 80, 88, 86, 70, 52][k]), 100))) use[i] = P[i].t === 5 ? 2 : P[i].t; }
    const w = kind(sp), rim = W.length ? outline(W.map((i) => P[i].p)) : [], onRim = new Set(); for (let i = 0; i < rim.length; i += 2) { const j = (i + 2) % rim.length; onRim.add([rim[i], rim[i + 1], rim[j], rim[j + 1]].join()); }
    const core = rim.length ? push(simple(rim, w === 1 ? 6000 : 15000), 4000) : [], E = core.length ? edges(core) : [], gates = [];
    if (E.length) {
      const hit = (ax, ay, bx, by) => { for (const e of E) { const ex = D(e.dx * e.l, 1024), ey = D(e.dy * e.l, 1024), rx = bx - ax, ry = by - ay, q = rx * ey - ry * ex; if (!q) continue; const a = (e.x - ax) * ey - (e.y - ay) * ex, b = (e.x - ax) * ry - (e.y - ay) * rx, s = q < 0 ? -1 : 1; if (a * s >= 0 && a * s <= q * s && b * s >= 0 && b * s <= q * s) { const t = clamp(D(b * s, Math.max(1, D(q * s, e.l))), 13000, Math.max(13000, e.l - 13000)); return [e.x + D(e.dx * t, 1024), e.y + D(e.dy * t, 1024), e.nx, e.ny]; } } return null; }, add = (g, d) => { if (g && gates.every((q) => hyp(q[0] - g[0], q[1] - g[1]) > d)) gates.push(g); };
      for (const r of M.roads) for (let i = 0; i + 3 < r.length && gates.length < 4; i += 2) add(hit(r[i], r[i + 1], r[i + 2], r[i + 3]), 150000); const need = k > 2 ? 4 : 2; for (const [a, b] of [M.u, [-M.u[0], -M.u[1]], [-M.u[1], M.u[0]], [M.u[1], -M.u[0]]]) if (gates.length < need) add(hit(tx, ty, tx + a * 1500, ty + b * 1500), 170000); gates.forEach((g) => out.ways.push([tx, ty, g[0], g[1]])); const cl = M.roads.map((r) => trim(E, core, r)); out.roads = cl.flat(); out.rdn = cl.map((l) => l.length); out.lanes = out.lanes.flatMap((l) => trim(E, core, l));
      const tow = [], far = (x, y, d) => gates.every((g) => hyp(g[0] - x, g[1] - y) > d); if (w > 1) E.forEach((e, i) => { const q = E[(i + E.length - 1) % E.length], [nx, ny] = unit(q.nx + e.nx, q.ny + e.ny); if (far(e.x, e.y, 16000)) tow.push([e.x, e.y, nx, ny, 1]); if (f('bast') || w > 2) { const m = D(e.l, 68000); for (let j = 1; j <= m; j++) { const t = D(e.l * j, m + 1), x = e.x + D(e.dx * t, 1024), y = e.y + D(e.dy * t, 1024); if (far(x, y, 34000)) tow.push([x, y, e.nx, e.ny, 0]); } } });
      const star = []; if (w === 4) for (const e of E) { const m = Math.max(1, D(e.l, 190000)); for (let j = 0; j < m; j++) { const a = D(e.l * j, m), z = (t, o) => star.push(e.x + D(e.dx * t + e.nx * o, 1024), e.y + D(e.dy * t + e.ny * o, 1024)); z(a, 34000); z(a + 21000, 9000); z(a + 21000, 0); z(D(e.l * (j + 1), m) - 21000, 0); z(D(e.l * (j + 1), m) - 21000, 9000); } }
      const wet = f('moatw') && w > 1 || w === 1; out.wall = { t: w, ring: core, gates, tow, star, barb: +(f('barb') && w > 1 && w < 4 && k > 1), hollow: +(f('hollow') && w === 3), gone: +(sp.k === 5), road: +(sp.k > 5 && (f('rammed') || f('brickw') || f('fortc'))), crew: f('gun') ? 3 : f('treb') ? 2 : f('xbow') ? 1 : 0 }; if (wet) out.moat = push(core, w === 1 ? 7000 : w === 4 ? 52000 : 21000);
      // 沒有城牆以後的防守：砲台、鐵絲網、防空，擺在城外的路口
      if (k >= 5) gates.forEach((g, i) => { const z = (o, a) => [g[0] + D(g[2] * o - g[3] * a, 1024), g[1] + D(g[3] * o + g[2] * a, 1024), g[2], g[3]]; if (f('fortc') && k < 7) out.posts.push(['fort', ...z(150000, 60000)]); if (f('wire') && k === 5) out.posts.push(['wire', ...z(230000, -30000)]); if (f('shelt') && i < 2) out.posts.push(['shelt', ...z(-60000, 24000)]); if (f('samx') && k > 5 && !i) out.posts.push(['sam', ...z(320000, 90000)]); });
    }
    // 房子
    const hs = out.hs, G = 60000, B = new Map(), clash = (x, y, r) => { const a = D(x, G), b = D(y, G); for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const q of B.get(a + i + ',' + (b + j)) || []) if ((q[0] - x) ** 2 + (q[1] - y) ** 2 < r * r) return true; return false; }, put = (x, y, dx, dy, kd, i) => { hs.push([x, y, dx, dy, kd, i]); out.n[i]++; const q = D(x, G) + ',' + D(y, G); (B.get(q) || B.set(q, []).get(q)).push([x, y]); };
    const roads = out.roads, free = (x, y, r) => roads.every((l) => near(l, x, y, r + 1) > r) && out.ways.every((l) => near(l, x, y, r + 1) > r), room = (i, x, y, m) => { const p = P[i].p; if (!inside(p, x, y)) return false; for (let a = 0; a < p.length; a += 2) { const b = (a + 2) % p.length, z = !w ? 0 : onRim.has([p[a], p[a + 1], p[b], p[b + 1]].join()) ? (w === 4 ? 20000 : 12000) : onRim.has([p[b], p[b + 1], p[a], p[a + 1]].join()) ? OUT[w] : 0; if (seg(x, y, p[a], p[a + 1], p[b], p[b + 1]) < m + z) return false; } return true; };
    if (sp.k >= 1) { out.hall = [tx, ty - out.plaza - 6000]; const kd = [0, 1, 2, 2, 2, 4, 6, 7][k];
      for (const [at9, i] of all.entries()) { const q = P[i], [ax, ay] = M.vl ? q.ax : M.u, big = k > 5 && (st[i] === 1 || h32(i, 3, M.K) % 3), core0 = dist(i, tx, ty) < 170000; let K1 = k > 5 ? (big ? kd : 4) : k > 2 && k < 5 && core0 ? 3 : kd; if (k === 5 && st[i] === 2 && h32(i, 5, M.K) % 4 === 0) K1 = 5; let [px, py, bk] = LOT[K1]; if (ha !== undefined && k < 5 && at9 > 13) { px = D(px * 14, 10); py = D(py * 13, 10); bk = D(bk * 13, 10); } const wt = wetland(M, q.c, 260000), ln = M.vl ? [] : bylane(out, q.c, 260000), R = 260000, nx = D(R, px), ny = D(R, py), sx = (h32(i, 21, M.K) % 1000) * D(px, 1000), sy = (h32(i, 22, M.K) % 1000) * D(py, 1000), mg = K1 > 4 ? 15000 : 5500;
        for (let b = -ny; b <= ny; b++) for (const s of bk ? [0, 1] : [0]) for (let a = -nx; a <= nx; a++) { const X = a * px + sx, Y = b * py + sy + s * bk, x = q.c[0] + D(ax * X - ay * Y, 1024), y = q.c[1] + D(ay * X + ax * Y, 1024), e = h32(a + 40 * b, i * 2 + s, M.K + 31); if (e % 100 < 7 || hyp(x - tx, y - ty) < out.plaza + 5000 + (K1 > 4 ? 12000 : 0) || hyp(x - out.hall[0], y - out.hall[1]) < 14000 + (K1 > 4 ? 12000 : 0) || !room(i, x, y, mg) || !dry(wt, x, y, 9000) || !clear9(ln, x, y, K1 > 4 ? 15000 : 7500) || !free(x, y, K1 > 4 ? 15000 : 7500)) continue; const g = s || !bk && b & 1 ? 1 : -1; put(x, y, -ay * g, ax * g, K1 === 3 && e % 5 === 0 ? 2 : K1, i); } } }
    const vk = [0, 1, 1, 2, 2, 2, 4, 7][k], farmhouse = (i, m, gap, cx, cy, clear) => { const q = P[i], p = q.p; let x0 = p[0], x1 = p[0], y0 = p[1], y1 = p[1]; for (let a = 0; a < p.length; a += 2) { x0 = Math.min(x0, p[a]); x1 = Math.max(x1, p[a]); y0 = Math.min(y0, p[a + 1]); y1 = Math.max(y1, p[a + 1]); } let g = 0; const wt = wetland(M, q.c, 260000), ln = M.vl ? [] : bylane(out, q.c, 260000); for (let t = 0; t < 40 && g < m; t++) { const x = x0 + D((x1 - x0) * (h32(t, i, M.K + 41) % 1000), 1000), y = y0 + D((y1 - y0) * (h32(t, i, M.K + 42) % 1000), 1000); if (clear && hyp(x - cx, y - cy) < clear || !room(i, x, y, 8000) || !dry(wt, x, y, 9000) || !clear9(ln, x, y, 8500) || !free(x, y, 8500) || clash(x, y, gap)) continue; const [dx, dy] = clear ? unit(cx - x, cy - y) : h32(t, i, M.K + 43) & 1 ? q.ax : [-q.ax[1], q.ax[0]]; put(x, y, dx, dy, vk, i); g++; } };
    for (const [i, j, h] of vil) farmhouse(i, j < 1 ? 7 : j < 3 ? 5 : 2 + (h32(i, 51, M.K) % 3), j < 3 ? 17000 : 24000, h.x, h.y, 34000); for (const i of lone) farmhouse(i, 1 + (h32(i, 52, M.K) % 3), 16000, 0, 0, 0); out.ha = got; return N > n && ha !== undefined ? outer(M, sp, out, lim - got) : out;
  }
  const PARK = [0, 0, 2, 4, 4, 6, 12, 30], FV = [1, 6, 14, 20, 23, 23, 18, 15], HV = [6, 14, 34, 48, 60, 62, 60, 46];
  /** 老城裝不下的，一個街區一個街區往外蓋；城外的村子照人口開到第幾個。街區裡的房子太多，要看的時候才用 houses() 排 */
  function outer(M, sp, out, rest) {
    const P = M.plots, k = out.k, { st, use, off } = out, act = new Set();
    if (sp.k > 0) for (let i = M.b0; i < P.length && rest > 0; i++) { const [a, b, m] = P[i].g, pk = h32(i, 71, M.K) % 100 < PARK[k]; st[i] = pk ? 0 : 2; use[i] = pk ? 4 : 5; off[i] = 0; out.bk.push(i); rest -= P[i].a; out.ha += P[i].a; for (let x = 0; x < m; x++) for (let y = 0; y < m; y++) act.add(a + x + ',' + (b + y)); }
    M.vs.slice(0, sp.nv || 0).forEach(([a, b], n) => { const q = P[a], in9 = (q) => act.has(q.g[0] + ',' + q.g[1]); if (in9(q)) return; st[a] = 3; use[a] = 5; off[a] = 0; const mart = +(k > 1 && n % 12 === 1); out.vil.push([a, mart]); for (let i = a + 1; i < b; i++) if (P[i].fr < FV[k] && !in9(P[i])) { use[i] = P[i].t; off[i] = 0; } hamlet(M, out, a, n, mart); });
    // 大城要很多田養：近郊一塊接一塊，直到夠了或遇到村子
    if (sp.k > 0) { let need = Math.min(120, D(Math.max(0, out.ha - 1000000) * [0, 3, 4, 4, 3, 1, 0, 0][k], 81796)); const busy = new Set(act); for (let i = M.n0; i < M.b0; i++) if (!off[i]) busy.add(P[i].g[0] + ',' + P[i].g[1]); for (let i = M.b0 + out.bk.length; i < P.length && need > 0; i++) { const [a, b, m] = P[i].g; if (m < 2 || [0, 1].some((x) => [0, 1].some((y) => busy.has(a + x + ',' + (b + y))))) continue; const e = h32(i, 74, M.K) % 100; use[i] = e < 60 ? 1 : e < 82 ? 2 : 3; off[i] = 0; need--; } }
    return out;
  }
  const segs = (p) => { const o = []; for (let i = 0; i < p.length; i += 2) o.push([p[i], p[i + 1], p[(i + 2) % p.length], p[(i + 3) % p.length]]); return o; };
  /** 離 c 不到 lim 的河段。房子不蓋在河裡，也不貼著水 */
  const bylane = (out, c, lim) => [...out.trk, ...out.lanes].filter((l) => near(l, c[0], c[1], lim + 1) <= lim), clear9 = (L, x, y, r) => L.every((l) => near(l, x, y, r + 1) > r);
  const wetland = (M, c, lim) => (M.rv || []).filter((g) => seg(c[0], c[1], g[0], g[1], g[2], g[3]) < lim + g[4]), dry = (L, x, y, r) => L.every((g) => seg(x, y, g[0], g[1], g[2], g[3]) >= g[4] + r);
  /** 一個村子的房子：從中間一間一間往外添。每十二個村子有一個是市鎮，中間多一條街 */
  function hamlet(M, out, i, n, mart) {
    const q = M.plots[i], K = M.K, k = out.k, [cx, cy] = q.c, S = segs(q.p), rl = [...M.roads.filter((l) => near(l, cx, cy, 160001) <= 160000), ...bylane(out, q.c, 160000)], B = [], gap = [11, 12, 13, 14, 14, 14, 16, 18][k] * 1000, [ax, ay] = q.ax, vk = [0, 1, 1, 2, 2, 2, 4, 4][k], wt = wetland(M, q.c, 160000);
    const ok = (x, y, r) => inside(q.p, x, y) && dry(wt, x, y, 9000) && S.every((e) => seg(x, y, ...e) >= 7000) && rl.every((l) => near(l, x, y, 8501) > 8500) && B.every((z) => (z[0] - x) ** 2 + (z[1] - y) ** 2 >= r * r), put = (x, y, dx, dy, kd) => { out.hs.push([x, y, dx, dy, kd, i]); out.n[i]++; B.push([x, y]); };
    if (mart) for (let a = -7; a < 8; a++) for (const g of [-1, 1]) { const X = a * 8200, Y = g * 8000, x = cx + D(ax * X - ay * Y, 1024), y = cy + D(ay * X + ax * Y, 1024); if (ok(x, y, 7000)) put(x, y, ay * g, -ax * g, k < 5 ? 3 : 4); }
    const m = D(HV[k] * (60 + (h32(i, 53, K) % 81)), 100) + B.length; let t = 0;
    while (B.length < m && t < 4 * HV[k] + 40) { const r = D(gap * isqrt(t * 256), 40), [dx, dy] = unit((h32(t, i, K + 44) % 2001) - 1000, (h32(t, i, K + 45) % 2001) - 1000), x = cx + D(dx * r, 1024), y = cy + D(dy * r, 1024), z = h32(t, i, K + 46) % 3; t++; if (ok(x, y, gap)) z ? put(x, y, ax, ay, vk) : put(x, y, -ay, ax, vk); }
  }
  /** 第 i 塊街區裡的房子，現排 */
  function houses(M, out, i) {
    const q = M.plots[i], K = M.K, k = out.k; if (h32(i, 71, K) % 100 < PARK[k]) return [];
    const e = h32(i, 72, K) % 100, far = hyp(q.c[0] - M.town[0], q.c[1] - M.town[1]) > 2200000, K1 = k < 5 ? (e < 22 ? 3 : 2) : k === 5 ? (e < 24 ? 5 : 4) : k === 6 ? (far && e < 36 ? 4 : far && e < 50 ? 5 : 6) : 7, [px, py, bk] = { 2: [17000, 35000, 15500], 3: [9000, 30000, 12000], 4: [15000, 32000, 13500] }[K1] || LOT[K1], h = q.g[2] === 2 ? 143000 : 45000, mg = K1 > 4 ? 15000 : 7000, [ax, ay] = M.u, [cx, cy] = q.c, rl = [...M.roads.filter((l) => near(l, cx, cy, 230001) <= 230000), ...bylane(out, q.c, 230000)], wt = wetland(M, q.c, 230000), o = [], r = K1 > 4 ? 15000 : 8000;
    for (let b = 0, Y = mg - h; Y + bk <= h - mg; b++, Y += py) for (const s of bk ? [0, 1] : [0]) for (let a = 1, X = mg - h; X <= h - mg; a++, X += px) { const y9 = Y + s * bk, x = cx + D(ax * X - ay * y9, 1024), y = cy + D(ay * X + ax * y9, 1024); if (h32(a + 60 * b, i * 2 + s, K + 73) % 100 < 7 || !dry(wt, x, y, 14000) || !rl.every((l) => near(l, x, y, r + 1) > r)) continue; const g = s || !bk && b & 1 ? 1 : -1; o.push([x, y, -ay * g, ax * g, K1, i]); } return o;
  }
  const NAMES = ['草屋', '夯土屋', '農家', '店鋪', '磚房', '廠房', '樓房', '生態住宅'];
  /** 城防現在是什麼，一句話 */
  function words(o) { const w = o.wall; if (!w) return ''; const l = []; if (!w.t && !w.road) return ''; if (w.t) l.push(['', '壕溝和木柵', '夯土牆', '磚包的城牆', '稜堡'][w.t] + (w.gone ? '，拆了一半' : '')); else if (w.road) l.push('城牆拆了，改成環城路'); if (w.t > 1 && o.moat) l.push('護城河'); if (w.tow.some((q) => !q[4])) l.push('馬面'); if (w.barb) l.push('甕城'); if (w.hollow) l.push('空心敵台'); for (const [k, n] of [['fort', '砲台'], ['wire', '鐵絲網'], ['shelt', '防空洞'], ['sam', '防空飛彈']]) if (o.posts.some((q) => q[0] === k)) l.push(n); return l.join('、'); }
  /** 第 i 塊地是什麼 */
  /* ---------- 墓地：和 src/burg_candidate.py 的 tombs() 相同 ---------- */
  const YARD = ['cairn', 'jar', 'row', 'tower', 'mound', 'church', 'stele', 'stone', 'sky', 'cliff', 'tree'], SPC = { cairn: [13000, 14000, 5000], jar: [5200, 6400, 1400], row: [3600, 5200, 200], tower: [26000, 26000, 0], mound: [10500, 12500, 2600], church: [3400, 5000, 500], stele: [7600, 9000, 900], stone: [3000, 4600, 200], sky: [1, 1, 0], cliff: [9000, 9000, 1500], tree: [9000, 9000, 1800] }, TOMB = [5, 16, 40, 70, 80, 110, 90, 60];
  const YNAME = { cairn: '石堆', jar: '放甕的山坡', row: '公墓', tower: '骨灰塔', mound: '祖墳', church: '廟邊的墓園', stele: '路邊的墓碑', stone: '白石墓園', sky: '山頂的平台', cliff: '放船棺的地方', tree: '樹葬林' };
  function tombs(M, sp, o, kind, big) {
    const P = M.plots, n = P.length, K = M.K, [tx, ty] = M.town, r = { k: kind, i: -1, g: [], big: null }, k = Math.max(0, sp.k); if (!n) return r;
    const dt = (q) => hyp(q.c[0] - tx, q.c[1] - ty); const n0 = M.n0 ?? n, b0 = M.b0 ?? n; let s0 = 0; for (let i = 1; i < n0; i++) if (dt(P[i]) < dt(P[s0])) s0 = i; let edge = 60000; for (const i of [...o.town, ...(o.bk || [])]) edge = Math.max(edge, dt(P[i]));
    const pick = (want, need, skip) => { for (const [i0, i1] of [[0, n0], [b0, n]]) { let bz = 0, bi = -1; for (let i = i0; i < i1; i++) { const q = P[i]; if (o.st[i] || i === skip || q.a < need || q.h < 1500 || q.sd !== P[s0].sd) continue; let rd = 260000; for (const l of o.roads) rd = Math.min(rd, near(l, q.c[0], q.c[1], 260000)); const z = D(Math.abs(dt(q) - want), 400) + D(rd, 700) - D(Math.min(q.h, 40000), 160) + (o.use[i] === 0 || o.use[i] === 4 ? 0 : 160) + (h32(i, 61, K) % 60); if (bi < 0 || z < bz) { bz = z; bi = i; } } if (bi >= 0) return bi; } return -1; };
    if (YARD.includes(kind)) {
      const i = pick(edge + (kind === 'church' ? 60000 : kind === 'sky' || kind === 'cliff' ? 420000 : 190000), 2500, -1); r.i = i; if (i >= 0 && o.off) o.off[i] = 0;
      if (i >= 0) {
        const q = P[i], p = q.p, [ax, ay] = q.ax, [px, py, jt] = SPC[kind], [cx, cy] = q.c, cap = kind === 'tower' ? 1 + (k > 5) + (k > 6) : kind === 'cliff' ? Math.min(7, TOMB[k]) : TOMB[k];
        const fine = (x, y, w) => { if (!inside(p, x, y)) return false; for (let j = 0; j < p.length; j += 2) if (seg(x, y, p[j], p[j + 1], p[(j + 2) % p.length], p[(j + 3) % p.length]) < w) return false; return o.roads.every((l) => near(l, x, y, 9001) > 9000); };
        if (kind === 'sky') r.g = [[cx, cy, ax, ay, 100]];
        else {
          const c = [];
          for (let b = -24; b <= 24; b++) for (let a = -24; a <= 24; a++) {
            const X = a * px, Y = b * py; let x = cx + D(ax * X - ay * Y, 1024), y = cy + D(ay * X + ax * Y, 1024);
            if (jt) { x += (h32(a + 50 * b, 62, K) % (2 * jt + 1)) - jt; y += (h32(a + 50 * b, 63, K) % (2 * jt + 1)) - jt; }
            if (a * a * px * px + b * b * py * py < 130000 ** 2 && fine(x, y, 6500)) c.push([D(a * a * px, 1000) * px + D(b * b * py, 1000) * py, b, a, x, y]);
          }
          c.sort((u, v) => u[0] - v[0] || u[1] - v[1] || u[2] - v[2]); r.g = c.slice(0, cap).map(([, b, a, x, y]) => [x, y, -ay, ax, 82 + (h32(a + 50 * b, 64, K) % 37)]);
        }
      }
    }
    if (big) { const i = pick(edge + 620000, 9000, r.i); if (i >= 0) { r.big = [i, ...P[i].c]; if (o.off) o.off[i] = 0; } } return r;
  }

  const CH = [...'柳石楊李白青高下大小東西南北新舊長橋井松竹梅槐桃馬牛羊鹿泉沙'], NV = [...'村莊屯塘坪寮埔灣'];
  /** 第 n 個村子叫什麼：照編號固定，不隨年份改；市鎮的字尾是鎮 */
  const vname = (M, n, mart) => { const a = CH[h32(n, 5, M.K + 81) % CH.length], b = CH[h32(n, 9, M.K + 81) % CH.length]; return a + (a === b ? '' : b) + (mart ? '鎮' : NV[h32(n, 3, M.K + 81) % NV.length]); };
  const title = (P, i) => (P.bk?.length && i >= P.bk[0] && i <= P.bk[P.bk.length - 1] ? (!P.st[i] ? (P.k > 4 ? '公園' : '園子') : P.k < 5 ? '城外的街' : '街區') : P.st[i] === 1 ? ['草屋', '夯土屋', '城裡的街坊', '城裡的街坊', '城裡的街坊', '工人街', '住宅區', '生態社區'][P.k] : P.st[i] === 2 ? '城外的街' : P.st[i] === 3 ? '村莊' : P.st[i] === 4 ? '單獨的農家' : ['荒地', '稻田', '菜地', '休耕', '林地'][P.use[i]]);
  const api = { size, wide, vname, houses, lattice, title, tombs, YNAME, YARD, WALL, NAMES, A, valley, mesh, plan, kind, words, outline, simple, push, edges, inside, area2, seg, hyp };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; root.Burg = api;
})(typeof window !== 'undefined' ? window : globalThis);
