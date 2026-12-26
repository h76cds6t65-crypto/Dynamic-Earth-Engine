/* 親手操縱自己的身體和手臂。逐函式對應 src/hand_candidate.py，兩邊狀態雜湊必須相同。說明寫在 Python 那一份。 */
(function (root) {
'use strict';
const V = root.Valley || require('./core.js'); let H = null, T = null, W = null;
const D = (a, b) => Math.floor(a / b), clamp = (x, a, b) => Math.max(a, Math.min(b, x)), int = x => typeof x === 'number' && Number.isInteger(x), need = (ok, c) => { if (!ok) throw new V.Rejected(c); };
const roll = (s, m, ...p) => V.u32(V.shaRaw([s.seed, ...p].join('|'))) % m, BEATS = 20, DASH = 1, JUMP = 2, ATK = 4, GRD = 8, USE = 64, WET = 1150, has = (o, k) => Object.prototype.hasOwnProperty.call(o, k), full = o => !!o && Object.keys(o).length > 0;
const top = (l, f) => { let b = null, v = null; for (const q of l) { const k = f(q); if (v === null || k < v) { v = k; b = q; } } return b; };

// ---------- 角度 ----------
const si = a => { a &= 4095; const q = a >> 10, r = (a & 1023) >> 2, v = q % 2 === 0 ? H.sin[r] : H.sin[256 - r]; return q < 2 ? v : -v || 0; }, co = a => si(a + 1024);
const ang = (dx, dy) => { const a = Math.abs(dx), b = Math.abs(dy); if (!a && !b) return 0; let t = a <= b ? H.atn[D(a * 256, b)] : 1024 - H.atn[D(b * 256, a)]; if (dy < 0) t = 2048 - t; return (dx < 0 ? 4096 - t : t) & 4095; };
const turn = (a, b) => ((b - a + 2048) & 4095) - 2048, faces = (ya, dx, dy, d, lim) => dx * si(ya) + dy * co(ya) >= d * lim * 10;

// ---------- 開始、結束 ----------
const ev = (h, ...a) => { h.ev.push([h.bt, ...a]); if (h.ev.length > 40) h.ev.shift(); };
function grab(s, x, on) {
  const m = x.me; need(!x.end, 'STALE'); let h = x.h; if (!on) { need(h && h.on, 'STALE'); off(s, x); return; }
  need(!(h && h.on), 'STALE'); need(!(h && h.dn), 'DOWN'); need(!m.b, 'IN_BOAT');
  if (!h) { const war = x.k === 'battle', bag = x.wk ? x.wk.bag.slice() : war ? ['spear', 'blade', 'bow'] : []; h = x.h = { on: 0, bt: 0, vx: 0, vy: 0, z: 0, vz: 0, ya: ang(x.cx - m.x, x.cy - m.y), pi: 0, st: 1000, hp: 100, a: '', d: 0, n: 0, pw: 0, it: bag[0] || '', nx: '', bag, load: '', sp: 0, sh: 100, am: 24, fo: [], fi: 0, cd: 30, ar: [], an: [], ai: 0, ev: [], dn: 0, km: 0, wd: 0, ld: 9, pb: 0, lg: -1, dk: 0, dx: 0, dy: 0, hs: {} }; }
  if (m.on >= 0) { const g = x.gr[m.on]; if (g.k === 'ship') Object.assign(h, { dk: 1, dx: -4200, dy: -1500 }); else if (g.me) { h.lg = m.on; m.on = -1; } else m.on = -1; }
  m.tx = m.x; m.ty = m.y; Object.assign(h, { on: 1, vx: 0, vy: 0, a: '', n: 0, pb: 0 });
  const z = step(x); if (z && !h.bt) { let p = z.v === 'shoot' ? [z.at[0]] : z.p || [z.a || z.b || (z.at || [[x.cx, x.cy]])[0]]; if (Array.isArray(p[0])) p = p[0]; h.ya = ang(p[0] - m.x, p[1] - m.y); }
  if (!full(h.hs) && !h.dk && horsey(s, x)) { const p = [3072, 1024, 2500, 1600].map(a => [m.x + D(si(h.ya + a) * 7000, 10000), m.y + D(co(h.ya + a) * 7000, 10000)]).find(([a, b]) => foot(s, x, m.x, m.y, a, b, 900)); h.hs = p ? { x: p[0], y: p[1], ya: h.ya, v: 0, on: 0 } : {}; }
  startWork(s, x);
}
const horsey = (s, x) => { if (x.k === 'battle') return true; if (x.k !== 'look' || s.era === 'stone' || x.wk && !['herd', 'trade'].includes(x.wk.k)) return false; const p = Object.values(T.L(s).place).find(p => T.cid(...p.k) === x.at); return !['forage', 'tribe'].includes(p ? p.so : 'farm'); };
function off(s, x) { const h = x.h, m = x.me; Object.assign(h, { on: 0, vx: 0, vy: 0, z: 0, vz: 0, a: '', n: 0, fo: [], ar: [], load: '' }); if (full(h.hs)) { h.hs.on = 0; h.hs.v = 0; } if (h.lg >= 0 && T.up(x.gr[h.lg])) { m.on = h.lg; Object.assign(x.gr[h.lg], { od: 'hold', by: 0 }); } h.lg = -1; m.tx = m.x; m.ty = m.y; m.st = 'idle'; }
function total(s, x) { const h = x.h, o = {}; if (!h) return o; if (h.on) off(s, x); const war = x.k === 'battle', st = war ? Math.min(8, h.km) + (h.dn ? 14 : Math.min(6, h.wd)) : 0, name = war ? Math.min(8, h.km * 2) : 0; if (h.km) T.tell(x, 'duel', h.km); if (st) o.st = st; if (name) o.name = name; return o; }

// ---------- 站得住嗎 ----------
function bridge(L, X, Y) { for (const w of L.road) for (let i = 0; i + 1 < w.p.length; i++) { const [ax, ay] = w.p[i], [bx, by] = w.p[i + 1]; if (X < Math.min(ax, bx) - 2300 || X > Math.max(ax, bx) + 2300 || Y < Math.min(ay, by) - 2300 || Y > Math.max(ay, by) + 2300) continue; const dx = bx - ax, dy = by - ay, q = Math.max(1, dx * dx + dy * dy), t = clamp(D(((X - ax) * dx + (Y - ay) * dy) * 1000, q), 0, 1000); if (T.hyp(ax + D(dx * t, 1000) - X, ay + D(dy * t, 1000) - Y) < 2300) return 1; } return 0; }
function foot(s, x, ox, oy, px, py, deep = WET) { const L = T.L(s), S = s.side, [r, c] = T.rc(x.at); if (!(px >= 0 && px < S && py >= 0 && py < S)) return 0; const X = c * S + px, Y = r * S + py; if (L.depth(X, Y) > deep) return bridge(L, X, Y); return +(Math.abs(L.height(X, Y) - L.height(c * S + ox, r * S + oy)) <= D(T.hyp(px - ox, py - oy) * 13, 10) + 25 || L.depth(c * S + ox, r * S + oy) > deep); }
function slide(s, x, o, vx, vy, deep = WET) { for (const [a, b] of [[vx, vy], [vx, 0], [0, vy]]) { const px = o.x + D(a, BEATS), py = o.y + D(b, BEATS); if ((a || b) && foot(s, x, o.x, o.y, px, py, deep)) { o.x = px; o.y = py; return [a, b]; } } return [0, 0]; }

// ---------- 一拍 ----------
function beat(s, x, q) {
  const h = x.h, m = x.me, [A, M, ya, pi, b] = q; h.bt++; const nw = b & ~h.pb; h.pb = b; if (h.dn || !h.on) return; h.ya = ya; h.pi = pi; const w = W[h.it]; h.cd = Math.max(0, h.cd - 1); if (nw & USE) use(s, x, h, m);
  if (h.dk) deck(s, x, h, A, M); else if (full(h.hs) && h.hs.on) ride(s, x, h, m, A, M, b); else walk(s, x, h, m, A, M, b, nw);
  arms(s, x, h, m, w, b); arrows(s, x, h); foes(s, x, h, m); beasts(s, x, h, m); work(s, x, h, m, M);
}
const SLOW = { g: 58, u: 76, x: 30, h: 80 };
function walk(s, x, h, m, A, M, b, nw) {
  const [r, c] = T.rc(x.at), S = s.side, L = T.L(s); let sp = D(M * H.run, 100), k = 100; const dash = b & DASH && M > 60 && h.st > 60 && !h.load && (h.a === '' || h.a === 'b');
  if (dash) { sp = H.dash; h.st -= 9; } else if (h.st < 1000 && h.a !== 'u') h.st = Math.min(1000, h.st + (M ? 6 : 9));
  if (h.load) k = D(k * H.load[h.load].k, 100); k = D(k * (has(SLOW, h.a) ? SLOW[h.a] : 100), 100); if (M && Math.abs(turn(h.ya, A)) > 1250) k = D(k * 66, 100);
  if (h.bt % 4 === 0) h.ld = L.depth(c * S + m.x, r * S + m.y); if (h.ld > 250) k = D(k * (h.ld > 700 ? 38 : 64), 100);
  const tx = D(D(si(A) * sp, 10000) * k, 100), ty = D(D(co(A) * sp, 10000) * k, 100), g = h.z === 0 ? 26 : 5; h.vx += D((tx - h.vx) * g, 100); h.vy += D((ty - h.vy) * g, 100); if (!M && Math.abs(h.vx) + Math.abs(h.vy) < 90) h.vx = h.vy = 0;
  if (h.vx || h.vy) [h.vx, h.vy] = slide(s, x, m, h.vx, h.vy);
  if (nw & JUMP && h.z === 0 && h.st > 130 && h.ld < 700) { h.vz = 4300; h.st -= 90; h.sp += 25; ev(h, 'jump'); }
  if (h.vz || h.z) { h.z += D(h.vz, BEATS); h.vz -= 490; if (h.z <= 0) { h.z = h.vz = 0; ev(h, 'land'); } }
}
function deck(s, x, h, A, M) { const v = D(M * 2600, 100); h.dx = clamp(h.dx + D(D(co(A) * v, 10000), BEATS), -6100, 9500); const e = 2300 - D(Math.abs(h.dx), 9); h.dy = clamp(h.dy + D(D(si(A) * v, 10000), BEATS), -e, e); h.vx = M ? D(co(A) * v, 10000) : 0; h.vy = M ? D(si(A) * v, 10000) : 0; h.st = Math.min(1000, h.st + 6); }
function ride(s, x, h, m, A, M, b) {
  const o = h.hs, tv = M ? (b & DASH && M > 60 ? 10500 : D(M * 5500, 100)) : 0; o.v += clamp(tv - o.v, -520, 230); if (M) { const r = Math.max(18, 74 - D(o.v, 190)); o.ya = (o.ya + clamp(turn(o.ya, A), -r, r)) & 4095; }
  if (o.v > 0) { const z = slide(s, x, o, D(si(o.ya) * o.v, 10000), D(co(o.ya) * o.v, 10000), 900); if (!z[0] && !z[1]) { o.v = 0; ev(h, 'stop'); } }
  m.x = o.x; m.y = o.y; h.vx = D(si(o.ya) * o.v, 10000); h.vy = D(co(o.ya) * o.v, 10000); h.st = Math.min(1000, h.st + 5);
}
function use(s, x, h, m) {
  if (workUse(s, x, h, m)) return; const o = h.hs; if (full(o) && o.on) { if (o.v < 1800) { o.on = 0; o.v = 0; ev(h, 'off'); } return; }
  if (full(o) && !h.load && T.hyp(o.x - m.x, o.y - m.y) < 2600) { o.on = 1; m.x = o.x; m.y = o.y; h.z = h.vz = 0; ev(h, 'on'); return; } if (h.load) { ev(h, 'put', h.load); h.load = ''; h.sp = 0; }
}

// ---------- 手臂 ----------
function arms(s, x, h, m, w, b) {
  const a = h.a, k = b >> 4 & 3, it = b >> 7 & 7; h.n++; const n = h.n;
  if (it && ['', 'b', 'g'].includes(a) && it <= h.bag.length + 1) { const z = it === 1 ? '' : h.bag[it - 2]; if (z !== h.it && !h.load) { h.it = z; h.a = 'w'; h.n = 0; ev(h, 'draw', z); return; } }
  if (a === 'w') { if (n >= 6) h.a = ''; } else if (a === '') { if (h.load) return; if (b & GRD && w.gd) { h.a = 'g'; h.d = k; h.n = 0; } else if (b & ATK && (w.shot !== 1 || h.am > 0)) { h.a = 'u'; h.d = k; h.n = 0; } }
  else if (a === 'u') {
    if (n < 4) h.d = k; if (n > w.up && w.shot !== 1) h.st = Math.max(0, h.st - 3); else if (w.shot === 1 && n > w.up + 40) h.st = Math.max(0, h.st - 8);
    if (b & GRD) { h.a = w.gd ? 'g' : ''; h.d = k; h.n = 0; } else if (!(b & ATK)) { if (n * 2 < w.up) { h.a = ''; h.n = 0; } else { h.pw = D(Math.min(100, D(n * 100, w.up)) * (h.st < 80 ? 70 : 100), 100); h.a = 'h'; h.n = 0; h.st = Math.max(0, h.st - 30); ev(h, 'swing', h.d); } }
  } else if (a === 'h') { if (n === w.hit) { if (w.shot) shoot(s, x, h, m, w); else strike(s, x, h, m, w); } if (h.a === 'h' && n > w.hit) { h.a = 'b'; h.n = 0; } } else if (a === 'b') { if (n >= w.back) { h.a = ''; h.n = 0; } } else if (a === 'g') { h.d = k; if (!(b & GRD)) { h.a = ''; h.n = 0; } } else if (a === 'x' && n >= 7) { h.a = ''; h.n = 0; }
}
function strike(s, x, h, m, w) {
  const k = h.d, v = T.hyp(h.vx, h.vy), on = full(h.hs) && !!h.hs.on, r = w.r + (on ? 300 : 0); let best = null; for (const f of h.fo) { if (f.a === 'f') continue; const dx = f.x - m.x, dy = f.y - m.y, d = T.hyp(dx, dy); if (d <= r && faces(h.ya, dx, dy, d, H.arc[k]) && (best === null || d < best[0])) best = [d, f]; }
  if (best) { slash(s, x, h, best[1], D(D(w.d[k] * h.pw, 100) * (100 + D(v, on ? 90 : 260)), 100), k); return; } if (workHit(s, x, h, m, k)) return; ev(h, 'air', k);
}
function slash(s, x, h, f, dm, k) {
  if (f.a === 'g' && f.d === k) { ev(h, 'clang', f.i); h.a = 'b'; h.n = -5; f.a = ''; f.n = 0; f.w = 3; return; } f.hp -= dm; f.a = 'x'; f.n = 0; ev(h, 'cut', f.i, k, dm); if (f.hp > 0) return;
  f.a = 'f'; f.n = 0; h.cd = 34; ev(h, 'fell', f.i); if (f.g >= 0) { h.km++; one(x, f.g); } else sparEnd(x, h, 1);
}
function one(x, j) { const e = x.gr[j], h = x.h; if (e.n < 1) return; const a = x.acc[e.p].ppl, d = +(roll(x, 100, 'duel', h.fi, h.bt, h.km) < 33); a[2] += d; a[4] += 1 - d; e.n--; e.dn = (e.dn || 0) + 1; e.mo = Math.max(0, e.mo - 1 - D(150, Math.max(20, e.n0))); if (e.mo < 22 || e.n * 100 < e.n0 * 38) T.rout(x, j, e); }
function hurt(s, x, h, m, dm, f) { h.hp -= dm; h.wd++; h.a = 'x'; h.n = 0; h.load = ''; ev(h, 'hurt', dm); if (h.hp > 0) return; if (f.g < 0) { h.hp = 60; sparEnd(x, h, 0); return; } h.hp = 0; h.dn = 1; h.a = 'f'; h.fo = []; h.ar = []; h.vx = h.vy = 0; if (full(h.hs)) h.hs.on = 0; T.tell(x, 'fell'); ev(h, 'down'); }

// ---------- 飛出去的東西 ----------
function shoot(s, x, h, m, w) {
  const [r, c] = T.rc(x.at), S = s.side, net = w.shot === 2, v = net ? 5000 + D(7000 * h.pw, 100) : 16000 + D(30000 * h.pw, 100), pi = net ? 420 : clamp(h.pi, -900, 900), vh = D(v * co(pi), 10000); if (!net) h.am--;
  h.ar.push([m.x + D(si(h.ya) * 500, 10000), m.y + D(co(h.ya) * 500, 10000), T.L(s).height(c * S + m.x, r * S + m.y) + 1500 + h.z + (full(h.hs) && h.hs.on ? 900 : 0), D(vh * si(h.ya), 10000), D(vh * co(h.ya), 10000), D(v * si(pi), 10000), 0, +net, h.bt]); ev(h, 'loose', +net); workShot(x);
}
const span = g => D(Math.max(g.w, D(g.n + g.w - 1, g.w)) * T.B.troop[g.k].gap * 6, 10);
function arrows(s, x, h) {
  if (!h.ar.length) return; const L = T.L(s), S = s.side, [r, c] = T.rc(x.at), keep = [];
  for (const a of h.ar) {
    a[6]++; let done = a[6] > 110;
    for (let i = 0; i < 4 && !done; i++) {
      a[0] += D(a[3], 80); a[1] += D(a[4], 80); a[2] += D(a[5], 80); a[5] -= 122; if (!(a[0] >= 0 && a[0] < S && a[1] >= 0 && a[1] < S)) { done = true; break; } const gz = Math.max(L.height(c * S + a[0], r * S + a[1]), a[7] ? 0 : -1e9), up = a[2] - gz;
      if (a[7]) { if (up <= 0) { done = true; ev(h, 'splash', a[0], a[1]); workNet(x, h, a); } continue; } if (up <= 0) { done = true; ev(h, 'stick', a[0], a[1], a[2], a[3], a[4], a[5]); break; }
      const f = h.fo.find(f => f.a !== 'f' && up < 1850 && T.hyp(f.x - a[0], f.y - a[1]) < 480); if (f) { done = true; slash(s, x, h, f, D(40 * T.hyp(T.hyp(a[3], a[4]), a[5]), 46000), 3); break; }
      const z = h.an.find(z => z.k === 'deer' && z.s !== 'f' && up < 1300 && T.hyp(z.x - a[0], z.y - a[1]) < 700); if (z) { done = true; z.s = 'f'; z.n = 0; ev(h, 'game', z.i); workGot(x, 'deer'); break; }
      if (x.k === 'battle' && up < 1900 && i === 0) { const j = x.gr.findIndex(g => g.sd === 1 && T.up(g) && T.hyp(g.x - a[0], g.y - a[1]) < span(g)); if (j >= 0 && roll(x, 100, 'arrow', a[8], a[6]) < 38) { done = true; h.km++; ev(h, 'far', j); one(x, j); } }
    }
    if (!done) keep.push(a);
  }
  h.ar = keep;
}

// ---------- 對手 ----------
function foes(s, x, h, m) {
  const war = x.k === 'battle' && T.phase(x).k === 'fight', fo = h.fo; if (war && !h.cd && !h.dk && fo.filter(f => f.a !== 'f').length < 1 + +(h.km >= 2) + +(h.km >= 6)) come(s, x, h, m);
  for (const f of fo.slice()) {
    const dx = m.x - f.x, dy = m.y - f.y, d = T.hyp(dx, dy), a = f.a; f.n++; const n = f.n, drop = () => fo.splice(fo.indexOf(f), 1); if (a === 'f') { if (n >= 60) drop(); continue; } if (f.g >= 0 && (!T.up(x.gr[f.g]) || d > 45000 || !war)) { drop(); continue; }
    f.ya = (f.ya + clamp(turn(f.ya, ang(dx, dy)), -120, 120)) & 4095; const rg = f.rg; let v = 0;
    if (a === 'x') { if (n >= 9) { f.a = ''; f.w = Math.max(f.w, 6); } } else if (a === 'u') { v = d > rg - 200 ? 900 : 0; if (n >= f.up) { f.a = 'h'; f.n = 0; } } else if (a === 'h') { if (n === 3) bite(s, x, h, m, f, -dx, -dy, d); if (f.a === 'h' && n >= 5) { f.a = 'b'; f.n = 0; } } else if (a === 'b') { if (n >= 9) { f.a = ''; f.n = 0; f.w = 7 + roll(x, 24, 'wait', f.i, h.bt) - D(f.sk, 12); } } else if (a === 'g' && (n > 12 && h.a !== 'u' && h.a !== 'h' || n > 40)) { f.a = ''; f.n = 0; }
    if (f.a === '' || f.a === 'g') v = d >= D(rg * 6, 10) && d <= D(rg * 9, 10) ? 0 : d > rg ? (d > 6000 ? 2900 : f.a === '' ? 2000 : 1200) : -1300;
    if (v) { const t = { x: f.x, y: f.y }; slide(s, x, t, D(dx * v, Math.max(1, d)), D(dy * v, Math.max(1, d))); if (fo.every(z => z === f || z.a === 'f' || T.hyp(z.x - t.x, z.y - t.y) > 1000 || T.hyp(z.x - t.x, z.y - t.y) > T.hyp(z.x - f.x, z.y - f.y))) { f.x = t.x; f.y = t.y; } }
    f.mv = v; if (f.a === '') { f.w--; if (h.a === 'u' && h.n === 5 && d < 3600 && roll(x, 100, 'see', f.i, h.bt) < f.sk + 12) { f.a = 'g'; f.n = 0; f.d = roll(x, 100, 'read', f.i, h.bt) < f.sk + 20 ? h.d : roll(x, 4, 'miss', f.i, h.bt); } else if (f.w <= 0 && d <= rg && fo.filter(z => z.a === 'u' || z.a === 'h').length < (fo.length < 3 ? 1 : 2)) { f.a = 'u'; f.n = 0; f.d = roll(x, 4, 'dir', f.i, h.bt); f.up = 17 - D(f.sk, 12) + roll(x, 5, 'up', f.i, h.bt); } }
  }
}
function come(s, x, h, m) {
  let b = null; x.gr.forEach((g, j) => { if (g.sd === 1 && T.up(g) && ['foot', 'lead', 'bow'].includes(g.k) && g.n > 0) { const d = T.hyp(g.x - m.x, g.y - m.y), e = d - span(g); if (e < 9000 && (b === null || e < b[0])) b = [e, j, d]; } }); if (!b) { h.cd = 10; return; }
  const g = x.gr[b[1]], d = Math.max(1, b[2]), r = clamp(d - 5200, 0, span(g)), q = H.foe[g.k], i = ++h.fi, o = roll(x, 5000, 'side', i) - 2500, S = s.side;
  h.fo.push({ i, g: b[1], k: g.k, x: clamp(g.x + D((m.x - g.x) * r, d) - D((m.y - g.y) * o, d), 0, S - 1), y: clamp(g.y + D((m.y - g.y) * r, d) + D((m.x - g.x) * o, d), 0, S - 1), ya: ang(m.x - g.x, m.y - g.y), hp: q.hp, rg: q.rg, sk: clamp(q.sk + roll(x, 30, 'sk', i) - 15, 5, 90), a: '', d: 0, n: 0, w: 14, up: 16, mv: 0 }); h.cd = 40; ev(h, 'foe', i);
}
function bite(s, x, h, m, f, dx, dy, d) {
  if (d > f.rg + 350 || !faces(f.ya, -dx, -dy, d, 780)) { ev(h, 'whiff', f.i); return; }
  if (h.a === 'g' && faces(h.ya, dx, dy, d, 300)) { const gd = W[h.it].gd; if (gd === 2 && h.sh > 0 || h.d === f.d) { h.st = Math.max(0, h.st - 60); if (gd === 2) h.sh = Math.max(0, h.sh - 6); f.a = 'b'; f.n = -9; ev(h, 'block', f.i, f.d); return; } }
  const dm = 10 + roll(x, 9, 'bite', f.i, h.bt) + (f.d === 2 ? 5 : 0); hurt(s, x, h, m, f.g < 0 ? D(dm, 2) : dm, f);
}

// ---------- 動物，還有跑掉的人 ----------
function beasts(s, x, h, m) {
  const fl = h.an.filter(q => q.k === 'sheep' && (q.s === '' || q.s === 'r')), gx = fl.length ? D(fl.reduce((a, q) => a + q.x, 0), fl.length) : 0, gy = fl.length ? D(fl.reduce((a, q) => a + q.y, 0), fl.length) : 0;
  for (const z of h.an) {
    z.n++; const k = z.k; if (['f', 'in', 'c'].includes(z.s) || k === 'fish') { if (k === 'fish' && z.s === '') { const a = z.ya + h.bt * 6; z.x = z.hx + D(si(a) * 2600, 10000); z.y = z.hy + D(co(a) * 2600, 10000); } continue; }
    const dx = z.x - m.x, dy = z.y - m.y, d = T.hyp(dx, dy), sp = T.hyp(h.vx, h.vy), near = k === 'deer' ? (sp < 1900 ? 9000 : sp < 4200 ? 21000 : 30000) : k === 'sheep' ? 6500 : 1e7; let v = 0;
    if (d < near && z.s === '') { z.s = 'r'; z.n = 0; if (k === 'deer') ev(h, 'bolt', z.i); }
    const mate = k === 'sheep' && d < 17000 ? h.an.find(q => q !== z && q.k === k && q.s === 'r' && T.hyp(q.x - z.x, q.y - z.y) < 6000) : null; if (mate && z.s === '') { z.s = 'r'; z.n = 6; z.ya = mate.ya; }
    if (z.s === 'r') {
      v = D(H.an[k].v * (k === 'deer' ? 100 : k === 'thief' ? Math.max(62, 100 - D(z.n, 14)) : clamp(150 - D(d, 90), 40, 130)), 100); const e = Math.max(1, d), a = k === 'sheep' ? ang(D(dx * 7000, e) + clamp(gx - z.x, -5000, 5000), D(dy * 7000, e) + clamp(gy - z.y, -5000, 5000)) : ang(dx, dy);
      z.ya = (z.ya + clamp(turn(z.ya, a + (k !== 'sheep' ? roll(x, 700, 'run', z.i, D(h.bt, 30)) - 350 : roll(x, 300, 'run', z.i, D(h.bt, 30)) - 150)), -190, 190)) & 4095; if (z.n > (k === 'deer' ? 70 : 14) && d >= D(near * 13, 10)) { z.s = ''; z.n = 0; }
    } else if (z.n % 160 < 34 + z.i % 5 * 9) { v = 700; if (z.n % 8 === 0) z.ya = (z.ya + (roll(x, 90, 'roam', z.i, D(h.bt, 40)) - 45)) & 4095; }
    if (z.s === '' && k === 'sheep' && T.hyp(gx - z.x, gy - z.y) > 5000) { v = 900; z.ya = ang(gx - z.x, gy - z.y); }
    if (v) { const q = slide(s, x, z, D(si(z.ya) * v, 10000), D(co(z.ya) * v, 10000), 500); if (!q[0] && !q[1]) z.ya = (z.ya + 1100) & 4095; } z.v = v;
  }
}

// ---------- 親手做活 ----------
const step = x => { const w = x.wk; return w && w.i < w.st.length ? w.st[w.i] : null; }, near = (m, p, r) => T.hyp(p[0] - m.x, p[1] - m.y) <= r, left = z => z.p.filter(p => p[2] < z.n);
function score(x, v, u = 100) { const w = x.wk; w.sc += D(v * u, 100); w.mx += u; ev(x.h, 'work', v); }
function forward(s, x) { const w = x.wk; w.i++; ev(x.h, 'next', w.i); if (w.i >= w.st.length) { T.tell(x, 'shift'); ev(x.h, 'done'); } else startWork(s, x); }
function startWork(s, x) { const z = step(x), h = x.h; if (!z || z.on) return; z.on = 1; h.an = z.v !== 'drive' ? h.an.filter(q => q.s === 'f') : []; (z.at || []).forEach(([px, py], i) => { h.ai++; h.an.push({ i: h.ai, k: z.an, x: px, y: py, hx: px, hy: py, ya: roll(x, 4096, 'an', h.ai), s: '', n: i * 23, v: 0 }); }); }
function workHit(s, x, h, m, k) {
  const z = step(x); if (!z) return 0;
  if ((z.v === 'hit' || z.v === 'hand') && h.it === (z.it || '')) {
    const l = left(z).map((p, i) => [T.hyp(p[0] - m.x, p[1] - m.y), i, p]).sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(q => q[2]);
    for (const p of l) {
      const dx = p[0] - m.x, dy = p[1] - m.y, d = T.hyp(dx, dy); if (d > 2300) return 0; if (d > 500 && !faces(h.ya, dx, dy, d, 640)) continue; const ok = z.v === 'hand' ? k === z.q[p[2] % z.q.length] : z.ds.includes(k) && !(z.alt && p[3] === k); let v = ok ? (h.pw >= 85 ? 100 : 40 + D(h.pw, 2)) : 30;
      if (ok && z.per) { let e = h.bt % z.per; e = Math.min(e, z.per - e); v = e <= z.win ? v : 45; } p[2]++; p[3] = k; score(x, v); ev(h, 'dig', p[0], p[1], +ok); if (!left(z).length) forward(s, x); return 1;
    }
    return 0;
  }
  if (z.v === 'catch') { const q = h.an.find(q => q.k === 'thief' && q.s === 'r' && near(m, [q.x, q.y], 1700)); if (q) { q.s = 'c'; score(x, 100, 300); ev(h, 'caught'); forward(s, x); return 1; } } return 0;
}
function workUse(s, x, h, m) {
  const z = step(x); if (!z) return 0;
  if (z.v === 'carry') { if (!h.load && near(m, z.a, 2600)) { h.load = z.what; h.sp = 0; h.a = ''; ev(h, 'take', z.what); return 1; } if (h.load === z.what && near(m, z.b, 2800)) { const v = 100 - (H.load[z.what].sp ? Math.min(70, h.sp) : 0); h.load = ''; z.c++; score(x, v); ev(h, 'give', z.what); if (z.c >= z.n) forward(s, x); return 1; } }
  if (z.v === 'catch') return workHit(s, x, h, m, 3); return 0;
}
function workShot(x) { const z = step(x); if (z && z.v === 'shoot') { x.wk.mx += 25; z.sh = (z.sh || 0) + 1; } }
function workNet(x, h, a) { const q = h.an.find(q => q.k === 'fish' && q.s === '' && T.hyp(q.x - a[0], q.y - a[1]) < 3300); if (q) { q.s = 'f'; ev(h, 'haul', q.i); workGot(x, 'fish'); } }
function workGot(x, k) { const z = step(x); if (z && z.v === 'shoot' && z.an === k) { z.c++; x.wk.sc += 100; x.wk.mx += 75; ev(x.h, 'work', 100); } }
function sparEnd(x, h, win) { const z = step(x); h.fo = h.fo.filter(f => f.a === 'f'); h.cd = 40; if (z && z.v === 'spar') { z.c++; score(x, win ? 100 : 45); } }
function work(s, x, h, m, M) {
  const z = step(x); if (!z) return; const v = z.v; if (h.load && H.load[h.load].sp && M > 62 && h.bt % 3 === 0) h.sp++;
  if (v === 'visit') { const p = z.p.find(p => !p[2] && near(m, p, 2700)); if (p) { p[3]++; if (p[3] >= z.hold) { p[2] = 1; score(x, 100); ev(h, 'seen', z.p.indexOf(p)); } if (z.p.every(p => p[2])) forward(s, x); } }
  else if (v === 'drive') { for (const q of h.an) if ((q.s === '' || q.s === 'r') && T.hyp(q.x - z.b[0], q.y - z.b[1]) < z.r) { q.s = 'in'; z.c++; ev(h, 'pen', q.i); if (z.t0 === undefined) z.t0 = h.bt; score(x, clamp(130 - D(h.bt - z.t0, 60), 45, 100)); } if (z.c >= z.n) forward(s, x); }
  else if (v === 'catch') { const q = h.an.find(q => q.k === 'thief'); if (!q || q.s === 'r' && (!near(m, [q.x, q.y], 70000) || q.n > 1500)) { score(x, 0, 300); ev(h, 'lost'); h.an = []; forward(s, x); } }
  else if (v === 'spar') {
    if (z.c >= z.n) forward(s, x); else if (!h.cd && !h.fo.some(f => f.a !== 'f')) { h.fi++; const q = H.foe.spar, p = [[D(si(h.ya) * 6000, 10000), D(co(h.ya) * 6000, 10000)], [6000, 0], [-6000, 0], [0, 6000], [0, -6000]].map(([a, b]) => [m.x + a, m.y + b]).find(([a, b]) => foot(s, x, m.x, m.y, a, b)) || [m.x, m.y]; h.fo.push({ i: h.fi, g: -1, k: 'spar', x: p[0], y: p[1], ya: ang(m.x - p[0], m.y - p[1]), hp: q.hp, rg: q.rg, sk: q.sk + z.c * 12, a: '', d: 0, n: 0, w: 16, up: 16, mv: 0 }); h.cd = 40; h.hp = Math.max(h.hp, 60); ev(h, 'foe', h.fi); }
  } else if (v === 'shoot' && (z.c >= z.n || (z.sh || 0) >= z.max) && !h.ar.length) { x.wk.mx += 75 * Math.max(0, z.n - z.c); forward(s, x); }
}
function answer(s, x, k) { const z = step(x), h = x.h; need(z && z.v === 'ask' && h && h.on, 'STALE'); need(near(x.me, z.p, 4200), 'TOO_FAR'); need(int(k) && k >= 0 && k < z.q[z.c][1].length, 'BAD_ARGS'); const v = z.q[z.c][1][k]; z.c++; score(x, v); if (z.c >= z.q.length) forward(s, x); }
const UN = { hit: z => z.p.length * z.n, hand: z => z.p.length * z.n, carry: z => z.n, visit: z => z.p.length, drive: z => z.n, catch: () => 3, spar: z => z.n, shoot: z => z.n, ask: z => z.q.length }, units = st => st.reduce((n, z) => n + UN[z.v](z) * 100, 0);
function grade(x, auto) { const w = x.wk, u = Math.max(w.mx, w.i < w.st.length ? units(w.st) : w.mx, 1); return clamp(D(w.sc * 100 + (u - w.mx) * auto, u), 0, 100); }

// ---------- 一秒 ----------
function feed(s, x, l) {
  need(x.h && x.h.on, 'STALE'); need(Array.isArray(l) && l.length >= 1 && l.length <= BEATS && l.every(q => Array.isArray(q) && q.length === 6 && q.every(int) && q[0] >= 1 && q[0] <= BEATS && q[1] >= 0 && q[1] < 4096 && q[2] >= 0 && q[2] <= 100 && q[3] >= 0 && q[3] < 4096 && q[4] >= -1024 && q[4] <= 1024 && q[5] >= 0 && q[5] < 1024) && l.reduce((a, q) => a + q[0], 0) === BEATS, 'BAD_ARGS');
  x.h.ev = []; for (const [n, ...q] of l) for (let i = 0; i < n; i++) beat(s, x, q);
}
function second(s, x) {
  const h = x.h, m = x.me; if (h.dk && m.on >= 0) { const g = x.gr[m.on]; if (g.st === 'off' || g.n < 1) return 0; m.x = g.x; m.y = g.y; } m.tx = m.x; m.ty = m.y; m.st = h.dn ? 'down' : 'hand';
  if (h.lg >= 0) { const g = x.gr[h.lg], q = T.hyp(g.x - m.x, g.y - m.y); if (T.up(g) && x.t % 3 === 0 && q > 9000) Object.assign(g, { od: 'go', tx: m.x + D((g.x - m.x) * 5000, q), ty: m.y + D((g.y - m.y) * 5000, q), by: 1 }); } return 1;
}
const api = { init(h) { H = h; W = h.tool; api.H = h; }, link(t) { T = t; }, H: null, BEATS, DASH, JUMP, ATK, GRD, USE, si, co, ang, turn, faces, grab, off, total, foot, beat, step, left, grade, units, feed, second, answer, near, span };
root.Hand = api; if (typeof module !== 'undefined') module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
