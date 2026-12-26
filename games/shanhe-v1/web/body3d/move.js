// 動作：走路、鞠躬、下跪、磕頭、坐、抬轎、做活。每個動作是一組關節角度，隨時間算出來，不是錄好的影片。
// 身體先照姿勢長好（base.pose），這裡再轉骨頭；腳永遠落在地上，走多遠就跨多少步。
import { clamp, mix, ss, BONE } from './base.js';
const TAU = Math.PI * 2, PI = Math.PI, bump = (x, c, w) => { let d = Math.abs(((x - c) % TAU + TAU + PI) % TAU - PI); return d > w ? 0 : (1 + Math.cos(d / w * PI)) / 2; }, wave = (x, k = 1) => Math.sin(x) * k;
/** 關節。角度是弧度；th 大腿往前，kn 膝蓋彎，pel 骨盆前傾，sp 腰背前彎，a 手臂往前抬，e 手肘彎 */
const ZERO = { up: 0, seat: 0, pel: 0, sp: 0, sw: 0, tw: 0, nk: 0, hy: 0, hz: 0, thL: 0, thR: 0, knL: 0, knR: 0, fL: 0, fR: 0, wL: 0, wR: 0, aL: 0, aR: 0, bL: 0, bR: 0, eL: 0, eR: 0, dz: 0, gr: 0 }, KEYS = Object.keys(ZERO), both = (k, v) => ({ [k + 'L']: v, [k + 'R']: v });
/** 走：ph 是步伐的相位，一圈兩步 */
function gait(ph, A, o = {}) { const leg = p => ({ th: A * Math.cos(p) + A * .12, kn: .06 + (o.kn || 1.9) * A * bump(p, PI * 1.42, PI * .62), f: 1.5 * A * bump(p, PI * 1.02, PI * .42) - .7 * A * bump(p, 0, PI * .34) }), L = leg(ph), R = leg(ph + PI), arm = (o.arm ?? 1) * A; return { thL: L.th, thR: R.th, knL: L.kn, knR: R.kn, fL: L.f, fR: R.f, aL: -arm * Math.cos(ph), aR: arm * Math.cos(ph), eL: (o.run ? 1.3 : .12) * arm + arm * .3, eR: (o.run ? 1.3 : .12) * arm + arm * .3, sp: .02 + (o.lean || 0) + (o.run ? .16 : 0), tw: A * .13 * Math.cos(ph), sw: A * .06 * Math.sin(ph), up: o.run ? .5 * Math.abs(Math.sin(ph)) : 0 }; }
const KNEEL = { ...both('th', .06), ...both('kn', 1.5), ...both('f', 2.9), ...both('w', .05) }, HEEL = { ...both('th', 1.24), ...both('kn', 2.72), ...both('f', 2.95), ...both('w', .1) }, SIT = { ...both('th', 1.45), ...both('kn', 1.42), ...both('w', .07) };
const lerp = (a, b, t) => { const o = {}; for (const k of KEYS) o[k] = mix(a[k] || 0, b[k] || 0, t); return o; }, add = (...l) => { const o = {}; for (const q of l) for (const k in q) o[k] = (o[k] || 0) + q[k]; return o; }, ease = x => ss(0, 1, x), hump = (t, a, b, c, d) => ss(a, b, t) * (1 - ss(c, d, t));
/** 站著跪下去：先退一條腿 */
const down = k => { const a = ss(0, .55, k), b = ss(.35, 1, k); return { thL: mix(0, mix(1.35, .06, b), a), knL: mix(0, mix(1.5, 1.5, b), a), fL: mix(0, 2.9, b * b), thR: mix(0, mix(-.12, .06, b), a), knR: mix(0, mix(1.3, 1.5, b), a), fR: mix(0, 2.9, a * a), sp: .16 * Math.sin(k * PI), ...both('w', .05 * a) }; };
const KOW = { ...both('th', 1.02), ...both('kn', 2.62), ...both('f', 2.95), ...both('w', .1), pel: .92, sp: .82, nk: -.12, ...both('a', 1.6), ...both('e', .1), gr: 1 };
/** 動作表：f(t 秒, d 總長, o) → 關節 */
export const CLIP = {
  idle: () => ({}),
  bow: (t, d, o) => { const k = hump(t, 0, d * .34, d * .6, d) * (o.k || 1); return { pel: .16 * k, sp: .82 * k, nk: .26 * k, ...both('a', .34 * k), ...both('th', -.05 * k) }; },
  nod: (t, d) => ({ nk: .3 * hump(t, 0, d * .4, d * .5, d), sp: .08 * hump(t, 0, d * .4, d * .5, d) }),
  salute: (t, d) => { const k = hump(t, 0, d * .3, d * .65, d); return { ...both('a', .62 * k), ...both('e', .1 * k), sp: .3 * k, nk: .2 * k }; },
  kneel: (t, d) => down(clamp(t / d, 0, 1)), knelt: () => KNEEL,
  rise: (t, d) => down(1 - clamp(t / d, 0, 1)),
  kowtow: (t, d) => { const k = hump(t, d * .06, d * .42, d * .6, d * .97); return lerp(KNEEL, KOW, k); },
  heel: () => HEEL, sitdown: (t, d, o) => lerp({}, { ...SIT, seat: o.h || 4.3 }, ease(clamp(t / d, 0, 1))), sit: (t, d, o) => ({ ...SIT, seat: o.h || 4.3 }), standup: (t, d, o) => lerp({}, { ...SIT, seat: o.h || 4.3 }, 1 - ease(clamp(t / d, 0, 1))), low: () => ({ ...both('th', 1.75), ...both('kn', 2.35), ...both('f', .15), ...both('w', .16), sp: .24 }),
  drink: (t, d, o) => { const k = hump(t % d, d * .2, d * .4, d * .55, d * .75); return { aR: .55 * k, eR: .62 * k, nk: -.18 * k }; },
  talk: (t, d, o) => ({ hy: .16 * wave(t * .7 + (o.ph || 0)), nk: .05 * wave(t * 1.9 + (o.ph || 0)), aR: .12 + .12 * wave(t * 1.3 + (o.ph || 0)), eR: .16 + .16 * wave(t * 1.7 + (o.ph || 0) * 2) }),
  clap: (t, d, o) => { const k = Math.max(0, wave(t * 9 + (o.ph || 0))); return { ...both('a', .5), ...both('e', .24), bL: .1 * k, bR: .1 * k, up: o.on ? 0 : .12 * k, nk: -.06 }; },
  cheer: (t, d, o) => { const q = t * 5 + (o.ph || 0); return { ...both('a', 1.9 + .3 * Math.sin(q)), ...both('e', .5), ...both('b', .3), ...both('kn', .3 * Math.max(0, -Math.sin(q))), ...both('th', .15 * Math.max(0, -Math.sin(q))), up: .7 * Math.max(0, Math.sin(q)), nk: -.1 }; },
  wave: (t, d, o) => { const k = ss(0, .4, t) * (1 - ss(d - .4, d, t)); return { aR: 2.5 * k, bR: .3 * k, eR: .35 * k + .28 * k * Math.sin(t * 7 + (o.ph || 0)), hy: .06 * Math.sin(t * 2) }; }, point: (t, d) => { const k = hump(t, 0, d * .3, d * .7, d); return { aR: 1.25 * k, eR: -.1 * k, sp: .06 * k, hy: -.16 * k }; }, sway: (t, d, o) => ({ sw: .09 * Math.sin(t * 1.7), nk: .2 + .04 * Math.sin(t * 1.7), hy: .1 }),
  wipe: (t, d) => ({ nk: .22 + .05 * Math.sin(t * 2.2), sp: .12, aR: .1 * Math.sin(t * 2.2) }), look: (t, d, o) => ({ hy: (o.k || .5) * hump(t, 0, d * .3, d * .7, d), tw: (o.k || .5) * .3 * hump(t, 0, d * .3, d * .7, d) }),
  // 做活
  hoe: (t, d, o) => { const q = (t * (o.v || .85) + (o.ph || 0)) % 1, k = q < .55 ? ss(0, .55, q) : 1 - ss(.55, .74, q); return { ...both('a', -.1 + 1.25 * k), sp: .5 - .42 * k, pel: .2 - .16 * k, thL: .34, thR: -.22, knL: .3, knR: .16, fR: .12, nk: .1 - .1 * k }; },
  sweep: (t, d, o) => { const q = t * 2.6 + (o.ph || 0); return { sp: .3, nk: .22, tw: .3 * Math.sin(q), ...both('a', .12), thL: .16, thR: -.1, knL: .14, knR: .08, sw: .04 * Math.sin(q) }; },
  pound: (t, d, o) => { const q = (t * 1.05 + (o.ph || 0)) % 1, k = q < .6 ? ss(0, .6, q) : 1 - ss(.6, .72, q); return { ...both('a', .1 + 1 * k), sp: .22 - .16 * k, nk: .2 - .14 * k, ...both('kn', .12 * (1 - k)), ...both('th', .06 * (1 - k)) }; },
  pick: (t, d, o) => { const q = (t * .5 + (o.ph || 0)) % 1, k = hump(q, .05, .3, .6, .9); return { sp: .85 * k + .1, pel: .42 * k, nk: -.1 * k + .14, aR: .7 * k, aL: .2 * k, eR: .1, knL: .34 * k, knR: .34 * k, thL: .3 * k, thR: .1 * k }; },
  squat: (t, d, o) => ({ ...both('th', 1.75), ...both('kn', 2.4), ...both('f', .2), ...both('w', .2), sp: .34, nk: .16 + .04 * Math.sin(t * .8), aR: .72 + .12 * Math.sin(t * 2.4 + (o.ph || 0)), aL: .78, eR: .25 + .1 * Math.sin(t * 3.1), eL: .3 }),
  read: (t, d, o) => ({ sp: .16, nk: .3 + .03 * Math.sin(t * 1.4), hy: .05 * Math.sin(t * .5), sw: .025 * Math.sin(t * 1.7) }),
  write: (t, d, o) => { const q = t * 3 + (o.ph || 0); return { sp: .26, nk: .34, aR: .22 + .03 * Math.sin(q), eR: .1 + .04 * Math.sin(q * 1.7), aL: .1 }; },
  weave: (t, d, o) => { const q = t * 2.2 + (o.ph || 0), k = Math.sin(q); return { sp: .2 + .06 * Math.cos(q), nk: .22, aL: .32 + .24 * k, aR: .32 - .24 * k, eL: .2, eR: .2, tw: .08 * k, knL: -.2 * Math.max(0, k), knR: -.2 * Math.max(0, -k) }; },
  type: (t, d, o) => ({ sp: .1, nk: .14, aL: .3 + .02 * Math.sin(t * 17), aR: .3 + .02 * Math.sin(t * 14 + 1), eL: .1 + .03 * Math.sin(t * 19), eR: .1 + .03 * Math.sin(t * 16) }),
  shoot: (t, d, o) => { const q = (t * .4 + (o.ph || 0)) % 1, k = q < .7 ? ss(.05, .55, q) : 1 - ss(.7, .74, q); return { tw: -.55 * k - .1, hy: .5 * k, aL: 1.45 * k, bL: .2 * k, aR: .75 * k, eR: 2 * k, thL: .2, thR: -.22, knL: .1, knR: .1, wL: .1, wR: .1 }; },
  spar: (t, d, o) => { const q = t * 3.4 + (o.ph || 0), k = Math.max(0, Math.sin(q)), j = Math.max(0, -Math.sin(q)); return { aL: .9 + .6 * k, eL: 1.5 - 1.3 * k, aR: .9 + .6 * j, eR: 1.5 - 1.3 * j, tw: .28 * Math.sin(q), thL: .42, thR: -.35, knL: .5, knR: .3, fR: .3, sp: .1 }; },
  jump: (t, d, o) => { const q = (t * 1.5 + (o.ph || 0)) % 1, k = Math.max(0, Math.sin(q * TAU)), c = Math.max(0, -Math.sin(q * TAU)); return { up: 1.7 * k, ...both('kn', .75 * c + .2 * k), ...both('th', .42 * c + .1 * k), sp: .22 * c, ...both('a', .4 + .9 * k), ...both('e', .5), ...both('b', .3 * k) }; },
  dance: (t, d, o) => { const q = t * 3.6 + (o.ph || 0), k = Math.sin(q); return { ...both('a', .5 + .1 * k), ...both('e', .5), bL: .34 + .2 * k, bR: .34 - .2 * k, sw: .13 * k, thL: .36 * Math.max(0, k), knL: .8 * Math.max(0, k), thR: .36 * Math.max(0, -k), knR: .8 * Math.max(0, -k), up: .3 * Math.abs(k), hz: .1 * k }; },
  ride: (t, d, o) => ({ thL: .95, thR: .95, knL: 1.15, knR: 1.15, wL: o.w || .52, wR: o.w || .52, seat: (o.h || 9) + .22 * Math.abs(Math.sin(t * 4.2 + (o.ph || 0))), sp: .1 + .04 * Math.sin(t * 8.4 + (o.ph || 0)), ...both('a', .35), ...both('e', .35) }),
  crawl: (t, d, o) => { const q = t * 3.4, L = Math.sin(q); return { pel: 1.3, sp: .16, nk: -1.05, thL: 1.0 * .5 + .5 + .22 * L, thR: 1 - .22 * L, knL: 1.95 + .22 * L, knR: 1.95 - .22 * L, ...both('f', 2.7), aL: 1.44 - .2 * L, aR: 1.44 + .2 * L, ...both('w', .16) }; },
  toddle: (t, d, o) => { const g = gait(t * 5, .2, { arm: 0 }); return { ...g, wL: .14, wR: .14, sw: .12 * Math.sin(t * 5), bL: .7, bR: .7, aL: .4, aR: .4, eL: .3, eR: .3 }; },
  sleep: (t, d, o) => ({ sp: .42 + .02 * Math.sin(t * 1.1), nk: .5, hz: .12 })
};
/** 站著不動時手腳怎麼擺，由 base.pose 決定；有人抬轎時身體要跟著步伐 */
export { gait, add, lerp, ZERO };

// ---------- 把關節套到骨頭 ----------
const HANG = new Set(['stand', 'hip', 'slump', 'open']), B = (c, n) => c.bones[BONE[n]];
export function prep(c) { // 量這個人的腿
  const r = c.r, W = n => r.W(n), m = {}; m.root = W('root').clone(); for (const s of 'LR') { const h = W('upperleg01.' + s), k = W('lowerleg01.' + s), a = W('foot.' + s); m[s] = { o: [h.y - m.root.y, h.z - m.root.z], t: [k.y - h.y, k.z - h.z], s: [a.y - k.y, a.z - k.z], a: a.y }; } m.hip = W('upperleg01.L').y; m.len = Math.hypot(...m.L.t) + Math.hypot(...m.L.s); return m; }
const rot = (y, z, a) => [y * Math.cos(a) - z * Math.sin(a), y * Math.sin(a) + z * Math.cos(a)];
export function apply(c, C, idle = {}) {
  const m = c.leg || (c.leg = prep(c)), i = idle; let lo = 1e9; const pel = C.pel;
  for (const s of 'LR') { const g = m[s], th = C['th' + s], kn = C['kn' + s], f = C['f' + s], fw = f > .8 ? f : f, o = rot(g.o[0], g.o[1], pel), t = rot(g.t[0], g.t[1], -th), sh = rot(g.s[0], g.s[1], kn - th), hy = m.root.y + o[0], ky = hy + t[0], ay = ky + sh[0], hl = rot(-g.a, -.55, fw)[0], to = rot(-g.a, 1.75, fw)[0]; lo = Math.min(lo, ay + hl, ay + to, ky - .62); B(c, 'upperleg01.' + s).rotation.set(-th - pel, 0, (s === 'L' ? 1 : -1) * C['w' + s]); B(c, 'lowerleg01.' + s).rotation.x = kn; B(c, 'foot.' + s).rotation.x = fw + th - kn; }
  const y = C.seat ? mix(-lo, C.seat + .85 - m.hip - (rot(m.L.o[0], m.L.o[1], pel)[0] - m.L.o[0]), Math.min(1, C.seat / 2)) : -lo; const R = B(c, 'root'); R.position.set(m.root.x + C.sw * 2, m.root.y + y + C.up, m.root.z + C.dz); R.rotation.set(pel, 0, -C.sw * .35);
  const sp = C.sp; B(c, 'spine05').rotation.set(sp * .16, C.tw * .3, 0); B(c, 'spine03').rotation.set(sp * .42 + (i.s3 || 0), C.tw * .35 + (i.y3 || 0), C.sw * .4); B(c, 'spine01').rotation.set(sp * .42 + (i.s1 || 0), C.tw * .35, 0); B(c, 'neck02').rotation.set(C.nk * .4 + (i.n || 0), C.hy * .45 + (i.ny || 0), C.hz * .5 + (i.nz || 0)); B(c, 'head').rotation.set(C.nk * .6 + (i.h || 0), C.hy * .55 + (i.hy || 0), C.hz * .5);
  const free = HANG.has(c.o.pose || 'stand'), sit = free ? Math.min(1, C.seat / 4) : 0, ground = free ? C.gr : 0;
  for (const s of 'LR') { const g = s === 'L' ? 1 : -1; B(c, 'upperarm01.' + s).rotation.set(-C['a' + s] - .34 * sit, 0, g * C['b' + s] + (i.u || 0) * g); B(c, 'lowerarm01.' + s).rotation.x = -C['e' + s] - .5 * sit - 1.35 * ground; }
  return y;
}

// ---------- 一個人的節目 ----------
/** l：[[動作, 秒, 選項]]。walk 的選項有 to:[x,z]、v 速度、face 停下來面向哪裡。算好每段從哪裡走到哪裡 */
export function plan(l, x, z, ry, loop) {
  let t = 0; const S = []; for (const q of l) { const [a, d, o = {}] = q; if (a === 'walk' || a === 'run') { const [tx, tz] = o.to, dx = tx - x, dz = tz - z, D = Math.hypot(dx, dz), v = o.v || (a === 'run' ? 11 : 5.6), dir = o.back ? ry : Math.atan2(dx, dz), T = d || Math.max(.3, D / v); S.push({ a, t, d: T, o, x, z, tx, tz, r0: ry, r1: dir, D }); t += T; x = tx; z = tz; ry = dir; if (o.face != null) { S.push({ a: 'turn', t, d: .55, o, x, z, tx: x, tz: z, r0: ry, r1: o.face }); t += .55; ry = o.face; } } else if (a === 'turn') { S.push({ a, t, d: d || .55, o, x, z, tx: x, tz: z, r0: ry, r1: o.to }); t += d || .55; ry = o.to; } else { S.push({ a, t, d, o, x, z, tx: x, tz: z, r0: ry, r1: ry }); t += d; } }
  return { S, T: t, loop: loop == null ? -1 : loop, x, z, ry };
}
const angle = (a, b, t) => { let d = (b - a) % TAU; if (d > PI) d -= TAU; if (d < -PI) d += TAU; return a + d * t; };
/** 節目在第 t 秒的樣子 */
export function at(P, t, len, big = 1) {
  let q = t; if (P.loop >= 0 && t > P.T) { const t0 = P.S[P.loop].t; q = t0 + (t - t0) % Math.max(.01, P.T - t0); } let i = P.S.length - 1; while (i > 0 && P.S[i].t > q) i--; const s = P.S[i], u = Math.min(s.d, q - s.t), F = z => frame(z, z === s ? u : z.d, len, big, t), c = F(s), bl = .34, pr = i > 0 ? P.S[i - 1] : P.loop >= 0 && t > P.T ? P.S[P.S.length - 1] : null; const C = pr && u < bl && !s.o.cut ? lerp(F(pr), c, ease(u / bl)) : lerp(c, c, 0); const k = s.d ? clamp(u / s.d, 0, 1) : 1, mv = s.a === 'walk' || s.a === 'run'; return { C, x: mix(s.x, s.tx, mv ? k : 1), z: mix(s.z, s.tz, mv ? k : 1), ry: mv ? angle(s.r0, s.r1, clamp(u / .4, 0, 1)) : s.a === 'turn' ? angle(s.r0, s.r1, ease(k)) : s.r1, mv, a: s.a };
}
/** 坐著、跪著時，上半身另外做事：選項 on 是下半身的樣子 */
const DESK = new Set(['read', 'write', 'weave', 'type', 'sleep']);
function frame(s0, u, len, big, t) {
  const s = s0.o.h ? { ...s0, o: { ...s0.o, h: s0.o.h * big } } : s0;
  if (s.a === 'walk' || s.a === 'run' || s.a === 'step') { const run = s.a === 'run', o = s.o, A = o.A || (run ? .62 : .3) * (o.k || 1), S = 4 * len * Math.sin(A) * .92 / big, step = s.a === 'step', ph = step ? t * TAU / (o.p || 1.25) + (o.ph || 0) : (s.D * u / s.d) / S * TAU + (o.ph || 0), e = step ? 1 : clamp(Math.min(u / .3, (s.d - u) / .3), 0, 1), g = gait(ph, A, { arm: o.arm, run, lean: o.lean }); return lerp({}, add(g, o.hold ? CLIP[o.hold](t, 1, o) : {}), e); }
  if (s.a === 'turn') { const k = Math.sin(clamp(u / s.d, 0, 1) * PI) * Math.min(1, Math.abs(((s.r1 - s.r0 + PI) % TAU + TAU) % TAU - PI)); return { ...both('kn', .2 * k), ...both('th', .1 * k) }; }
  const c = (CLIP[s.a] || CLIP.idle)(s.d > 90 ? t : u, s.d, s.o), on = s.o.on ?? (DESK.has(s.a) ? 'sit' : ''); return on ? add(CLIP[on](t, 1, s.o), c) : c;
}
/** 一步走多遠（給原地走的轎夫和路邊的東西用） */
export const stride = (len, A = .3) => 4 * len * Math.sin(A) * .92;
