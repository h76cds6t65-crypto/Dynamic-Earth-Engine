/* 軍隊：一支隊伍排起來多長、一天走幾里、一天吃多少、糧從哪裡來、斷了糧會怎樣。
   和 src/march_candidate.py 逐函式相同，說明寫在那一份。只讀歷史、道路和氣候。 */
(function (root) {
'use strict';
const K = root.ClimateCore || require('./climate_core.js'), { h32 } = K, D = (a, b) => Math.floor(a / b), clamp = (x, a, b) => Math.max(a, Math.min(b, x)), isqrt = n => { let r = Math.floor(Math.sqrt(n)); while (r * r > n) r--; while ((r + 1) * (r + 1) <= n) r++; return r; }, int = Number.isInteger;
const MOB = [40, 30, 25, 25, 20, 14, 30, 40, 6], PACE = [17, 17, 17, 18, 18, 17, 20, 120, 160], QUAL = [70, 80, 100, 125, 150, 200, 420, 1500, 2600], LOAD = [110, 110, 110, 115, 125, 220, 900, 4000, 5000], FOOD = [110, 110, 110, 110, 110, 115, 120, 150, 150], CAV = [0, 0, 0, 120, 200, 150, 120, 0, 0], GAR = [15, 12, 9, 9, 9, 8, 8, 4, 1], GUNS = [0, 0, 0, 0, 1, 3, 5, 6, 6];
const HAUL = [['porter', '挑夫', 36, 20, 12, 1, 2], ['pack', '馱馬', 110, 26, 40, 1, 4], ['ox', '牛車', 540, 16, 82, 2, 13], ['wagon', '馬車', 900, 24, 170, 2, 16], ['boat', '木船', 20000, 30, 80, 7, 0], ['junk', '海船', 120000, 70, 600, 50, 0], ['steamer', '輪船', 600000, 250, 4000, 60, 0], ['train', '火車', 250000, 250, 25000, 30, 0], ['truck', '卡車', 3000, 180, 600, 2, 50], ['sled', '雪橇', 450, 24, 80, 1, 10]].map(([k, n, cap, v, eat, men, len]) => ({ k, n, cap, v, eat, men, len })), HK = Object.fromEntries(HAUL.map((h, i) => [h.k, i]));
const WALL = [[0, 6], [1, 14], [2, 45], [3, 90], [4, 130]], MODE = ['land', 'auto', 'water'], FEED = ['line', 'live', 'both'], P = { STRIP: 16, SHARE: 80, GRAIN: 250, OWN: 350, CARRY: 5, REST: 6, TURN: 2, MAXD: 540, HURT: 3, MINM: 100, SELF: 100 };
const EV = ['go', 'join', 'depot', 'short', 'starve', 'snow', 'mud', 'heat', 'cold', 'fever', 'raid', 'field', 'siege', 'relief', 'storm', 'win', 'lose', 'back', 'home', 'gone', 'river', 'forage', 'harvest'], SEAS = [300, 250, 200, 200, 350, 700, 900, 1000, 1000, 900, 650, 450], E = k => clamp(k + 1, 0, 8), WET = new Set(['river', 'canal', 'sea', 'rail']), TW = 'pali moatw rammed bast barb defend brickw hollow starf fortc wire shelt samx xbow treb gun'.split(' ');
const bad = m => { throw Object.assign(new Error(m), { code: m }); };
/** 把打下來的縣寫進歸屬表：這一縣從下一個年份起歸 to，直到原本的歷史裡它下一次換人管，或打下它的國丟了自己的都城。說明見 Python 那一份 */
function graft(own, Y, cap, war) {
  const N = Y.length, z = own.map(v => [...v]), X = new Map(), Z = new Map(), row = v => { const o = []; let j = 0, w = 0; for (let q = 0; q < N; q++) { while (j < v.length && v[j] <= q) { w = v[j + 1]; j += 2; } o.push(w); } return o; }, orig = c => { if (!X.has(c)) { X.set(c, row(own[c])); Z.set(c, [...X.get(c)]); } return X.get(c); };
  for (const e of [...war].sort((a, b) => a.y - b.y || a.to - b.to)) { const g = e.to, k = cap[g] - 1; orig(k); let q0 = Y.findIndex(y => y > e.y); if (q0 < 0) q0 = N; for (const c of e.c) { const x = orig(c); if (c === k || q0 >= N) continue; const old = x[Math.max(0, q0 - 1)]; for (let q = q0; q < N; q++) { if (x[q] !== old || Z.get(k)[q] !== g) break; Z.get(c)[q] = g; } } }
  for (const [c, a] of Z) { const o = []; let p = null; a.forEach((v, q) => { if (v !== p) { o.push(q, v); p = v; } }); if (a.some((v, q) => v !== X.get(c)[q])) z[c] = o; } return z;
}
function warcheck(war, n, R) { if (!Array.isArray(war) || war.length > 40) bad('WAR'); const h = new Set([...R].map(Number)); return war.map(({ y, to, c }) => { if (!(int(y) && y >= K.Y0 && y < K.Y1 && int(to) && h.has(to) && Array.isArray(c) && c.length >= 1 && c.length <= 120 && new Set(c).size === c.length && c.every(v => int(v) && v >= 0 && v < n))) bad('WAR'); return { y, to, c: [...c] }; }); }
class March {
  constructor(w, r, c) { this.w = w; this.r = r; this.c = c; this.lg = null; }
  on(k, c, y) { return k in this.w.K && this.w.on(k, c, y); }
  folk(c, y) { return this.r.folk[this.w.q(y)][c]; }
  realm(g, y) { const o = this.r.own[this.w.q(y)], l = []; for (let c = 0; c < this.r.n; c++) if (o[c] === g) l.push(c); return l; }
  most(a, y) { const q = this.w.q(y), g = this.r.own[q][a], k = E(this.r.look[q][a]), f = this.r.folk[q], p = g ? this.realm(g, y).reduce((s, c) => s + f[c], 0) : f[a]; return Math.max(50, p * (g ? MOB[k] : D(MOB[k], 2))); }
  force(c, y) { const q = this.w.q(y), g = this.r.own[q][c], k = E(this.r.look[q][c]), cap = !!g && this.w.H.pol[g].cap === c + 1, m = clamp(this.r.folk[q][c] * GAR[k] * (cap ? 2 : 1), 80, 120000); return { g, k, cap: +cap, home: m, help: g ? clamp(D(this.most(c, y), 5) - m, 0, k >= 7 ? 80000 : 250000) : 0, wall: this.wall(c, y) }; }
  wall(c, y) { const f = this.w.guard(c, y).split('|'), k = +f[0], own = f[2] === '1', cap = f[3] === '1', z = t => f[4][TW.indexOf(t)] === '1'; if (k < 1) return +(k === 0 && z('pali')); if (k > 5) return 0; if (z('starf') && own && k > 2 && k < 5) return 4; if (z('brickw') && own && (z('gun') || cap) && k > 2) return 3; return z('rammed') || z('brickw') ? 2 : +z('pali'); }
  herds(a, y) { return (this.w.ways(a, y).herd || 0) >= 350 && this.on('ride', a, y); }
  make(a, y, n) {
    const q = this.w.q(y), k = E(this.r.look[q][a]), H = this.r.has;
    if (this.herds(a, y) && k < 6) return { k, n, cav: D(n * 85, 100), ch: 0, gun: 0, cart: H.wheel[q][a] ? D(n * 8, 1000) + 1 : 0, t: 'ox', pack: D(n, 10) + 1, port: 0, horse: n * 3, ox: D(n * 16, 1000), fly: 0, tank: 0, herd: 1 };
    const cav = this.on('ride', a, y) ? D(n * CAV[k], 1000) : 0, ch = k === 2 && this.on('horse', a, y) ? D(n * 15, 1000) : 0, gun = D(n * GUNS[k], 1000), car = !!H.wheel[q][a], hs = !!H.horse[q][a] || this.on('ride', a, y);
    if (k >= 7 && H.engine[q][a]) return { k, n, cav: 0, ch: 0, gun, cart: D(n * 60, 1000) + 1, t: 'truck', pack: 0, port: 0, horse: 0, ox: 0, fly: +this.on('plane', a, y), tank: D(n * 8, 1000), herd: 0 };
    const t = car && hs && k >= 4 ? 'wagon' : car ? 'ox' : hs ? 'pack' : 'porter', cart = car ? D(n * 20, 1000) + 1 : 0, pack = t === 'pack' ? D(n, 7) + 1 : 0, port = t === 'porter' ? D(n, 4) + 1 : 0;
    return { k, n, cav, ch, gun, cart, t, pack, port, horse: D(cav * 13, 10) + ch * 2 + gun * 6 + (t === 'wagon' ? cart * 3 : 0) + pack, ox: t === 'ox' ? cart * 2 : 0, fly: 0, tank: 0, herd: 0 };
  }
  files(w) { return clamp(D(Math.max(3, w) * 10, 11), 2, 8); }
  column(m, w) {
    const f = this.files(w), c2 = clamp(D(w, 2), 1, 4), d = w >= 8 ? 2 : 1, n = m.n, o = [], cav = m.cav, foot = Math.max(0, n - cav - m.ch * 3 - m.gun * 8), L = (u, k, a, e) => { if (k > 0) o.push([u, k, a, D(D(k + a - 1, a) * e, 10)]); };
    if (m.k >= 7) { L('scout', D(n, 60) + 1, 1, 500); L('tank', m.tank, 1, 500); L('truck', D(n - D(n, 60), 16) + 1, 1, 500); L('gun', m.gun, 1, 500); L('supply', m.cart, 1, 500); return o; }
    L('cav', D(cav, 2), c2, 38); L('foot', D(foot, 8), f, 16); L('chariot', m.ch, d, 70); L('foot', foot - D(foot, 8) - D(foot, 10), f, 16); L('gun', m.gun, 1, 160); L('cart', m.cart, d, m.t === 'ox' ? 130 : 160); L('pack', m.pack, d, 40); L('porter', m.port, Math.max(1, D(f, 2)), 20); L('foot', D(foot, 10), f, 16); L('cav', cav - D(cav, 2), c2, 38); return o;
  }
  length(col) { return D(col.reduce((s, z) => s + z[3], 0) * 5, 4) + 40; }
  road(l, y) { if (l[2] === 'road') { const r = this.r.at(l[6], y); return [Math.max(1, r.w), r.k === 1 ? 700 : !r.k ? 450 : 550 + D(450 * Math.min(1000, D(r.t * 5, 4)), 1000), +(r.k >= 4)]; } return [3, 420, 0]; }
  pace(m, l, y, wx, L, cols = 1) {
    const k = m.k, [t, rain, snow, mud] = wx; if (WET.has(l[2])) { const v = Math.min(l[4], 300); return Math.max(4, D(v * (snow > 40 && l[2] !== 'rail' ? 600 : 1000), 1000)); }
    const [, q, pav] = this.road(l, y), f = l[6] >= 0 && l[2] === 'road' ? this.r.E[l[6]].f : 170; let v = D(PACE[k] * 1000 * q, 1000); v = D(v * 100, 100 + D((f - 100) * (k < 7 ? 3 : 2), 5));
    if (m.t === 'ox') v = D(v * 88, 100); if (m.cav * 10 > m.n * 8) v = D(v * 3, 2); v = D(v * (1000 - D(mud * (pav ? 12 : 48), 100)), 1000); v = D(v * (1000 - Math.min(620, snow * 11)), 1000); if (rain >= 25) v = D(v * 82, 100); if (t > 310) v = D(v * 86, 100); if (t < -150) v = D(v * 80, 100); if (k < 7) v = Math.max(D(v * 45, 100), v - D(D(L, cols) * 280, 1000)); return Math.max(2, D(v, 1000));
  }
  grass(T, R, m) { return T[m] >= 60 && (R[m] >= 15 || R[(m + 11) % 12] >= 30); }
  need(m, grass, deep = 0) { const k = m.k, men = m.n + m.port + m.cart * 2 + D(m.pack, 3), o = D(men * (LOAD[k] - FOOD[k]), 100); let f = D(men * FOOD[k], 100), h = m.horse * (grass ? 2 : 7) + m.ox * (grass ? 1 : 6); if (m.herd) { f = D(f * (grass ? 35 : 55), 100); h = grass || deep < 15 ? 0 : D(m.horse * 3, 2); } return [f + o + h, f]; }
  haul(l, y, a) {
    const q = this.w.q(y), H = this.r.has, hs = H.horse[q][a]; if (l[2] === 'rail') return HK.train; if (l[2] === 'sea') return H.steams[q][a] ? HK.steamer : HK.junk; if (l[2] === 'river' || l[2] === 'canal') return H.steams[q][a] && l[2] === 'river' && l[4] >= 150 ? HK.steamer : HK.boat;
    if (H.engine[q][a] && H.engine[q][l[1]] && l[2] === 'road') return HK.truck; if (l[2] === 'wild' || this.r.at(l[6], y).k < 2) return hs || this.on('ride', a, y) ? HK.pack : HK.porter; if (!H.wheel[q][a]) return hs ? HK.pack : HK.porter; return hs && this.r.look[q][a] >= 3 ? HK.wagon : HK.ox;
  }
  line(L, crew, y, a, slow = 1000) {
    let per = 1000, tot = 0; const w = []; for (let i = L.length - 1; i >= 0; i--) { const [l, km, ice] = L[i]; if (km <= 0) continue; const h = HAUL[ice ? (this.r.has.wheel[this.w.q(y)][a] || this.on('ride', a, y) ? HK.sled : HK.porter) : this.haul(l, y, a)]; let v = h.v; if (['boat', 'junk', 'steamer', 'train'].includes(h.k)) v = Math.min(v, Math.max(8, l[4])); else v = Math.max(4, D(v * slow, 1000));
      const d = D(2 * km * 100, v) + P.TURN * 100, net = h.cap * 100 - D(h.eat * d, 10); if (net <= h.cap * 8) return [0, 0, []]; const u = D(per * d * 10, h.cap); tot += D(u * h.men, 100); w.push([HK[h.k], km, u, h.men]); per = D(per * h.cap * 100, net); }
    if (!tot) return [1073741824, 1000, []]; const F = D(crew * 10000, Math.max(1, tot)); return [F, per, w.reverse().map(([k, km, u, n]) => [k, km, D(F * u * n, 1000000), D(F * u, 1000000)])];
  }
  legs(y) { const q = this.w.q(y); if (!this.lg || this.lg.q !== q) { const G = Array.from({ length: this.r.n }, () => []); for (const l of this.r.legs(y)) G[l[0]].push(l); this.lg = { q, G }; } return this.lg.G; }
  route(a, b, y, mode = 'auto', m = null) {
    const G = this.legs(y), g = this.r.own[this.w.q(y)], dist = new Map([[a, 0]]), fr = new Map(), V = new Set(), todo = new Set([a]), k = m ? m.k : 3;
    const cost = l => { const t = l[2]; if (t === 'rail' && (!g[l[0]] || g[l[0]] !== g[l[1]] || g[l[0]] !== g[a]) || (t === 'river' || t === 'canal' || t === 'sea') && mode === 'land') return null; if (WET.has(t)) { const v = Math.min(l[4], 300) * (mode === 'water' && t !== 'rail' ? 3 : 1); return D(l[3] * 1000, v) + (t !== 'rail' ? 1500 : 1000); } const [, q] = this.road(l, y), f = t === 'road' ? this.r.E[l[6]].f : 170, v = D(D(PACE[k] * q, 1000) * 100, 100 + D((f - 100) * 3, 5)); return D(l[3] * 1000, Math.max(2, v)) + 100; };
    while (todo.size) { let c = -1, bd = Infinity; for (const x of todo) { const d = dist.get(x); if (d < bd || d === bd && x < c) { bd = d; c = x; } } todo.delete(c); if (c === b) break; V.add(c); for (const l of G[c]) { if (V.has(l[1])) continue; const z = cost(l); if (z !== null && (!dist.has(l[1]) || bd + z < dist.get(l[1]))) { dist.set(l[1], bd + z); fr.set(l[1], l); todo.add(l[1]); } } }
    if (!dist.has(b)) return null; const o = []; let c = b; while (c !== a) { o.push(fr.get(c)); c = fr.get(c)[0]; } return o.reverse();
  }
  plan(o) {
    const { a, b, y, d, n, mode = 'auto', feed = 'both', cut = [], guard = 0, seed = 1 } = o, r = this.r.n; if (![a, b, y, d, n].every(int) || !(a >= 0 && a < r && b >= 0 && b < r && a !== b && y >= K.Y0 && y <= K.Y1 - 10 && d >= 0 && d < 365)) bad('BAD_ARGS'); if (!(n >= P.MINM && n <= this.most(a, y))) bad('MEN'); if (!MODE.includes(mode) || !FEED.includes(feed)) bad('BAD_ARGS');
    const crew = o.crew ?? D(n, 2); if (!int(guard) || guard < 0 || guard > 400 || !int(crew) || crew < 0 || crew > n * 6 || !Array.isArray(cut) || cut.length > 8 || !cut.every(x => Array.isArray(x) && x.length === 2 && x.every(v => int(v) && v >= 0 && v <= 400))) bad('BAD_ARGS');
    const m = this.make(a, y, n), R = this.route(a, b, y, mode, m); if (!R) bad('NO_WAY'); return [{ a, b, y, d, n, mode, feed, crew, guard, cut, seed }, m, R];
  }
  run(o0) {
    const [o, m, R] = this.plan(o0), { a, b, y, d: d0, n, seed: sd } = o, q = this.w.q(y), own = this.r.own[q], g = own[a], T = this.force(b, y), kf = T.k, help = T.help, cum = [0]; for (const l of R) cum.push(cum[cum.length - 1] + l[3]);
    const end = cum[cum.length - 1], w0 = this.road(R.find(l => l[2] === 'road' || l[2] === 'wild') || R[0], y)[0], col = this.column(m, w0), L = this.length(col), hot = m.k >= 7, flat = D(R.reduce((s, l) => s + l[3] * (l[2] === 'road' ? this.r.E[l[6]].f : 170), 0), Math.max(1, end)), cols = clamp(1 + D(n, 10000), 1, flat < 130 ? 6 : flat < 170 ? 4 : 2), food0 = this.need(m, true)[0];
    const cap = D(n * P.CARRY * FOOD[m.k], 100) + m.cart * (m.t === 'truck' ? 3000 : m.t === 'wagon' ? 900 : 540) + m.pack * 110 + m.port * 30; let men = n, foe = T.home, food = cap, pos = 0, mor = 700, phase = 0, day = 0, sg = 0, need = 0, cutn = 0, hun = 0, ate = 0, gl = 0, gf = 0, loss = 0, front = 0, res = '', rel = -1; const F = [], evs = [], seen = {}, dead = { hunger: 0, ill: 0, cold: 0, fight: 0 }, dep = [[0, 0]], rav = new Map();
    const leg = p => { let i = 0; while (i + 1 < R.length && cum[i + 1] <= p) i++; return i; }, say = (k, ...v) => evs.push([day, k, ...v]), kill = (k, x) => { x = Math.min(men, Math.max(0, x)); men -= x; dead[k] += x; }; say(0, n);
    while (day < P.MAXD) {
      const i = leg(pos), l = R[i], at = pos - cum[i] < D(l[3], 2) ? l[0] : l[1], dd = d0 + day, yy = y + D(dd, 365), wx = this.c.day(at, yy, dd % 365, sd), [Tm, Rm] = this.c.year(at, yy), mo = this.c.month(dd)[0], gr = this.grass(Tm, Rm, mo), mm = { ...m, n: men }, [want, eat] = this.need(mm, gr, wx[2]), home = g && own[at] === g; let mv = 0, fsh = 0;
      if (phase === 0 || phase === 3) { const rest = day % P.REST === P.REST - 1 && !hot; if (!rest) { const fz = (l[2] === 'river' || l[2] === 'canal') && this.c.ice(at, yy, mo, +(l[2] === 'river')); if (fz && day - (seen.ice ?? -99) > 60) { seen.ice = day; say(20, at); } mv = this.pace(mm, fz ? [l[0], l[1], 'wild', l[3], l[4], l[5], -1] : l, y, wx, D(L * men, Math.max(1, n)), cols); if (hun > 1) mv = Math.max(1, D(mv * 7, 10)); pos = phase === 0 ? Math.min(end, pos + mv) : Math.max(0, pos - mv); } }
      if (o.feed !== 'line') { const j = D(pos, 20), km2 = P.STRIP * Math.max(8, mv || 6), dens = Math.min(400, D(this.r.folk[q][at] * 1000, this.area(at)) * (this.r.look[q][at] >= 1 ? 3 : 2)), used = rav.get(j) || 0, k_ = SEAS[this.c.lat[at] >= 0 ? mo : (mo + 6) % 12]; let x = D(D(D(D(D(km2 * dens * P.GRAIN, 1000) * P.SHARE, 1000) * k_, 1) * (home ? P.OWN : 1000), 1000) * Math.max(0, 1000 - used), 1000); x = Math.min(x, D(eat * 14, 10) + (gr ? 0 : want - eat)); fsh = x; rav.set(j, Math.min(1000, used + (mv ? 45 : 60) + Math.min(400, D(x * 120, Math.max(1, eat))))); gf += x; }
      cutn = Math.max(0, cutn - 1); for (const [c0, cn] of o.cut) if (day === c0) { cutn = Math.max(cutn, cn); say(10, cn, 1); } let lsh = 0;
      if (o.feed !== 'live') {
        const Q = []; for (let j = 0; j <= i; j++) if (pos > cum[j]) Q.push([R[j], Math.min(R[j][3], pos - cum[j]), (R[j][2] === 'river' || R[j][2] === 'canal') && this.c.ice(R[j][1], yy, mo, +(R[j][2] === 'river'))]); const slow = clamp(1000 - D(wx[3] * 40, 100) - Math.min(500, wx[2] * 9), 250, 1000), c_ = this.line(Q, o.crew, y, a, slow)[0], top = Math.min(c_, D(want * 13, 10)); front += front < pos ? D(18 * slow, 1000) + (hot ? 160 : 0) + (WET.has(l[2]) ? 60 : 0) : 0; lsh = cutn ? 0 : front >= D(pos * 8, 10) ? top : D(top * front, Math.max(1, pos)); if (phase === 3) front = Math.min(front, pos);
        let hos = 0; for (const [z, x] of Q) if (own[z[1]] !== g || !g) hos += x; const raid = h32(day, b, sd + 5) % 1000; if (hos > 60 && !cutn && lsh && kf >= 1 && raid < D(D(Math.min(60, D(hos, 12)) * (kf >= 3 ? 13 : 8), 10) * Math.max(100, 1000 - o.guard * 5), 1000) && phase < 3) { cutn = 2 + h32(day, a, sd + 6) % 6; loss += lsh * 3; say(10, cutn, 0); }
      }
      gl += lsh; ate += want; food = Math.min(phase === 1 || phase === 2 ? cap * 3 : cap, food + fsh + lsh) - want;
      if (food < 0) { hun++; const lack = Math.min(1000, D(-food * 1000, Math.max(1, want))); food = 0; mor = Math.max(0, mor - D(lack * 45, 1000)); if (hun === 2) say(3); if (hun >= 4) kill('hunger', D(men * Math.min(45, (hun - 3) * 4) * lack, 1000000) + (mor < 300 ? D(men * (300 - mor), 20000) : 0)); if (hun === 6) say(4); } else { hun = Math.max(0, hun - 2); mor = Math.min(800, mor + 4); }
      const t = wx[0]; let ill = 30 + (phase === 1 || phase === 2 ? 45 : 0) + (t > 260 && Rm[mo] > 130 ? 70 : 0) + hun * 10; ill = m.k < 6 ? ill : m.k < 7 ? D(ill, 3) : D(ill, 12); kill('ill', D(men * ill, 100000) + +(h32(day, 3, sd) % 100000 < men * ill % 100000)); if (t < -120) kill('cold', D(D(men * Math.min(900, (-120 - t) * 5) * (1000 + hun * 300), 1000), 100000));
      for (const [k_, c_, lim] of [['snow', wx[2] > 25, 5], ['mud', wx[3] > 640 && (l[2] === 'road' || l[2] === 'wild'), 6], ['heat', t > 320, 7], ['cold', t < -150, 8], ['fever', t > 260 && Rm[mo] > 130 && m.k < 6, 9]]) if (c_ && day - (seen[k_] ?? -99) > 30) { seen[k_] = day; say(lim, at); }
      if (phase === 0 && pos - dep[dep.length - 1][0] >= (hot ? 300 : 110) && o.feed !== 'live') { dep.push([pos, day]); say(2, at, pos); }
      const mine = D(men * (1000 - o.guard), 1000), lose = () => { phase = 3; res = 'lose'; say(16); };
      if (phase === 0 && pos >= end) { say(foe * 10 > men * 3 && T.wall < 2 ? 11 : 12, b); phase = 1; const far = Math.min(60, 12 + D(isqrt(help), 12)); rel = help > 200 ? day + far : -1; need = Math.max(1, D(WALL[T.wall][1] * this.siege(a, y), 1000)); if (T.wall < 2) { const k = this.fight(mine, foe, m.k, kf, mor, 90, day, b, sd); kill('fight', D(men * k[1], 1000)); foe = D(foe * (1000 - k[2]), 1000); if (!k[0]) lose(); else need = Math.max(1, D(need, 3)); } }
      else if (phase === 1) { sg += D(1000 * Math.min(2, 1 + D(men, Math.max(1, foe * 6))), 1 + (hun > 2)); kill('fight', D(men * (T.wall > 1 ? 2 : 1), 3000)); if (rel === day) { say(13, help); const k = this.fight(D(men * (1000 - o.guard), 1000), help + D(foe, 3), m.k, kf, mor, 105, day, b, sd + 1); kill('fight', D(men * k[1], 1000)); rel = -1; if (!k[0]) lose(); else need = D(need * 7, 10); } if (phase === 1 && sg >= need * 1000) { kill('fight', D(men * (T.wall > 1 ? 40 : 15), 1000)); say(14); say(15); res = 'win'; phase = 2; } else if (phase === 1 && (mor < 220 || men * 3 < n)) { phase = 3; res = res || 'quit'; say(17); } }
      else if (phase === 0 && (mor < 160 || men * 5 < n * 2)) { phase = 3; res = 'quit'; say(17); }
      else if (phase === 3 && pos <= 0) { say(18, men); res = res || 'quit'; F.push([phase, pos, men, D(food * 10, Math.max(1, want)), D(lsh * 100, Math.max(1, want)), D(fsh * 100, Math.max(1, want)), ...wx, mor, hun, +(cutn > 0)]); break; }
      F.push([phase, pos, men, D(food * 10, Math.max(1, want)), Math.min(999, D(lsh * 100, Math.max(1, want))), Math.min(999, D(fsh * 100, Math.max(1, want))), ...wx, mor, hun, +(cutn > 0)]); if (men < Math.max(20, D(n, 50))) { say(19); res = 'gone'; break; } if (phase === 2) break; day++;
    }
    return { o, m, R: R.map(l => [...l]), km: end, col, len: L, cols, F, ev: evs, dep, res: res || 'quit', men, dead, foe: [T.home, T.help, T.wall, T.g], sum: { line: gl, live: gf, ate, lost: loss }, want: food0 };
  }
  area(c) { return Math.max(100, this.w.D.P[c].km); }
  siege(a, y) { let k = 1000; for (const [t, v] of [['ladder', 850], ['treb', 800], ['cwt', 800], ['gun', 700], ['rifle', 500], ['plane', 400]]) if (this.on(t, a, y)) k = D(k * v, 1000); return k; }
  fight(men, foe, k, kf, mor, edge, day, b, sd) { const x = D(D(men * QUAL[k], 100) * (300 + mor), 1000), z = Math.max(1, D(D(foe * QUAL[kf], 100) * edge, 100)), r = clamp(D(D(x * 1000, z) * (800 + h32(day, b, sd + 9) % 401), 1000), 50, 20000); return r >= 1000 ? [1, clamp(D(90000, r), 8, 300), clamp(D(r, 4) + 200, 250, 950)] : [0, clamp(150 + D(1000 - r, 3), 150, 480), clamp(D(r, 5), 10, 200)]; }
  wars() { const r = this.r, o = [], Y = this.w.Y; for (let q = 1; q < Y.length; q++) { const G = new Map(); for (let c = 0; c < r.n; c++) { const x = r.own[q - 1][c], z = r.own[q][c]; if (x && z && x !== z) { const k = x * 1000 + z; (G.get(k) || G.set(k, []).get(k)).push(c); } } for (const k of [...G.keys()].sort((a, b) => a - b)) o.push({ y0: Y[q - 1], y1: Y[q], g: k % 1000, f: D(k, 1000), cs: G.get(k) }); } return o; }
  when(i, W) { const w = W[i]; return w.y1 - 1 - h32(i, w.g * 64 + w.f, 5) % Math.max(1, Math.min(9, w.y1 - w.y0 - 1)); }
  past(i, W) {
    const w = W[i], r = this.r, q1 = this.w.q(w.y1), u = h32(i, w.g * 64 + w.f, 5), y = this.when(i, W), q = this.w.q(y), capf = this.w.H.pol[w.f].cap - 1, S = new Set(w.cs), f = r.folk[q]; let b = w.cs[0]; if (S.has(capf)) b = capf; else for (const c of w.cs) if (f[c] > f[b] || f[c] === f[b] && c < b) b = c;
    const mine = Q => { const l = []; for (let c = 0; c < r.n; c++) if (r.own[Q][c] === w.g && !S.has(c)) l.push(c); return l; }; let own = mine(q); if (!own.length) own = mine(q1); if (!own.length) return null; let a = -1, bd = Infinity; for (const c of own) { const d = D(r.far(c, b) * 1000, 80 + D(isqrt(f[c]), 2)); if (d < bd) { bd = d; a = c; } }
    const lat = this.c.lat[b], v = D(u, 16), mo = this.herds(a, y) ? [7, 8, 7][v % 3] : lat < 420 ? [2, 8, 3, 9, 7, 4][v % 6] : [4, 5, 6][v % 3], d = K.DAY0[mo] + D(u, 128) % 25, M = this.most(a, y), T = this.force(b, y), n0 = clamp(D((T.home + T.help) * 12, 10), P.MINM * 3, Math.min(M, r.look[q][a] >= 6 ? 100000 : 300000)); let best = null;
    for (const k of [10, 15, 22, 33, 50, 80]) { const n = clamp(D(n0 * k, 10), P.MINM, M); let x; try { x = this.run({ a, b, y, d, n, crew: n, seed: i + 1 }); } catch (e) { if (!e.code) throw e; return null; } if (!best || x.res === 'win' || x.men * best.o.n > best.men * n) best = x; if (x.res === 'win' || n >= M) break; }
    best.war = { i, g: w.g, f: w.f, n: w.cs.length, cs: w.cs, sure: +(best.res === 'win') }; return best;
  }
}
root.MarchCore = { March, graft, warcheck, HAUL, HK, EV, WALL, MODE, FEED, P, MOB, PACE, E };
if (typeof module !== 'undefined' && module.exports) module.exports = root.MarchCore;
})(typeof window !== 'undefined' ? window : globalThis);
