// 3D 人物：由 DNA 捏出身體與臉，長頭髮、穿衣、擺姿勢、做表情。只管外觀，不碰遊戲規則。
// 身體資料來自 MakeHuman（CC0）；頭髮、衣服、皮膚與眼睛由這個檔產生。打包：npm run build3d
import * as THREE from 'three';
import { gunzipSync } from 'fflate';
const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), mix = (a, b, t) => a + (b - a) * t, ss = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const rng = s => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return () => { h = Math.imul(h ^ h >>> 15, 2246822507); h = Math.imul(h ^ h >>> 13, 3266489909); h ^= h >>> 16; return (h >>> 0) / 4294967296; }; };
const v3 = (x, y, z) => new THREE.Vector3(x, y, z), D2R = Math.PI / 180;
let H, A, N, BASE, MASK, BI, BW, PART = {}, BONE = {};
const MD = {};

// ---------- 讀資料 ----------
function init(bytes) {
  const raw = gunzipSync(bytes), dv = new DataView(raw.buffer, raw.byteOffset), n = dv.getUint32(0, true); H = JSON.parse(new TextDecoder().decode(raw.subarray(4, 4 + n)));
  let o = 4 + n; o += (4 - o % 4) % 4; const buf = raw.buffer.slice(raw.byteOffset + o), T = { i2: Int16Array, u2: Uint16Array, u1: Uint8Array }; A = ([a, l, t]) => new T[t](buf, a, l);
  N = H.n; const b = A(H.arrays.base); BASE = new Float32Array(N * 3); for (let k = 0; k < 3; k++) for (let i = 0; i < N; i++) BASE[i * 3 + k] = b[k * N + i] * H.scale;
  MASK = A(H.arrays.mask); BI = A(H.arrays.bi); BW = A(H.arrays.bw); H.bones.forEach((x, i) => { BONE[x] = i; });
  for (const k in H.parts) { const p = H.parts[k], uv = A(p.uv), f = new Float32Array(uv.length); for (let i = 0; i < f.length; i++) f[i] = uv[i] / 65535; PART[k] = { v: A(p.v), uv: f, tri: A(p.tri) }; }
}
function delta(k) {
  if (MD[k]) return MD[k]; const m = H.morphs[k]; if (!m) return null; const q = A(m.d), l = q.length / 3, d = new Float32Array(q.length), i = m.i ? A(m.i) : null, sc = H.scale * 2;
  for (let c = 0; c < 3; c++) { let z = 0; for (let j = 0; j < l; j++) { z += q[c * l + j]; d[j * 3 + c] = z * sc; } } return MD[k] = { d, i, l };
}
function morph(w) {
  const P = BASE.slice(); for (const k in w) { const x = w[k], m = Math.abs(x) > 1e-4 && delta(k); if (!m) continue; const { d, i, l } = m; if (i) for (let j = 0; j < l; j++) { const a = i[j] * 3, b = j * 3; P[a] += d[b] * x; P[a + 1] += d[b + 1] * x; P[a + 2] += d[b + 2] * x; } else for (let j = 0; j < l * 3; j++) P[j] += d[j] * x; } return P;
}

// ---------- DNA → 變形 ----------
const GAIN = { F01: .5, F02: .45, F03: .55, F04: .5, F05: .7, F06: .4, F07: .45, F08: .55, F09: .55, F10: .5, F11: .5, F12: .55, F13: .55, F14: .7, F15: .6, F16: .45, F17: .5, F18: .5, F19: .5, F20: .5, F21: .55, F22: .5, F23: .35 };
function shape(e, o) {
  const W = {}, add = (k, v) => { W[k] = (W[k] || 0) + v; }, f = (k, m = 128) => clamp((e[k] - m) / 44, -1.5, 1.5), bi = (k, v) => add(k + (v > 0 ? '+' : '-'), Math.abs(v));
  const sex = o.sex === 'm' ? 'male' : 'female', age = o.age + clamp((e.V07 - 128) / 24, -2, 2) * ss(20, 50, o.age) * 1.6;
  const old = clamp((age - 28) / 58, 0, 1), young = age < 22 ? clamp((age - 9) / 13, 0, 1) : 1, tot = clamp((age - 1) / 8, 0, 1), A3 = { baby: 1 - tot, child: tot * (1 - young), young: young * (1 - old), old: young * old };
  const u = [f('F04') + f('F10') - f('F20'), f('F12') - f('F02') + f('F19'), f('F16') + f('F03') - f('F06')].map(x => x / 1.7), q = [Math.exp(.6 * u[0]), Math.exp(.6 * u[1] - .55), Math.exp(.6 * u[2] - 1.1)], t = q[0] + q[1] + q[2];
  const mus = clamp(f('B04') * .5 + (o.work || 0), -.9, .9) * (.4 + .6 * young), fat = clamp(f('B05') * .42 + (o.fed || 0), -.8, .8), tall = f('B01') * .2 + (sex === 'male' ? .05 : -.02);
  for (const a in A3) { const w = A3[a]; if (w < .003) continue; ['asian', 'caucasian', 'african'].forEach((x, i) => add(`eth.${sex}.${a}.${x}`, w * q[i] / t)); add(`uni.${sex}.${a}`, w); add(`mus${mus > 0 ? '+' : '-'}.${sex}.${a}`, w * Math.abs(mus)); add(`fat${fat > 0 ? '+' : '-'}.${sex}.${a}`, w * Math.abs(fat)); add(`tall${tall > 0 ? '+' : '-'}.${sex}.${a}`, w * Math.abs(tall)); }
  if (o.belly) add('preg', o.belly * 1.75); const soft = (.45 + .55 * young) * (.55 + .45 * tot); for (const k in GAIN) bi(k, f(k, k === 'F09' ? 142 : 128) * GAIN[k] * .8 * soft);
  bi('nw', f('F12') * .3); bi('dep', f('F04') * .15); bi('prom', f('F19') * .3 * soft); bi('neck', f('B02') * .25 + (sex === 'male' ? .1 : -.15) * young); bi('B02', f('B02') * .35); bi('vs', (sex === 'male' ? .2 : 0) + f('B04') * .15); bi('B03', f('B03') * .3);
  add('ageface', old * .55); bi('laugh', old * .5); bi('bag', old * .35 + (o.stress || 0) * .4); return { W, age, old, young, sex };
}

// ---------- 骨架與姿勢 ----------
const qAxis = (x, y, z, d) => new THREE.Quaternion().setFromAxisAngle(v3(x, y, z).normalize(), d * D2R), qE = (x, y, z) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x * D2R, y * D2R, z * D2R, 'YXZ'));
class Rig {
  constructor(P) {
    this.n = H.bones.length; this.h = []; this.t = []; const o = H.used; for (let i = 0; i < this.n; i++) { const a = (o + i * 2) * 3, b = a + 3; this.h.push(v3(P[a], P[a + 1], P[a + 2])); this.t.push(v3(P[b], P[b + 1], P[b + 2])); }
    this.q = this.h.map(() => new THREE.Quaternion()); this.wq = this.h.map(() => new THREE.Quaternion()); this.wp = this.h.map(p => p.clone()); this.off = v3(0, 0, 0);
  }
  i(b) { return BONE[b]; } H(b) { return this.h[BONE[b]]; } W(b) { return this.wp[BONE[b]]; }
  rot(b, q) { this.q[BONE[b]].premultiply(q); return this; }
  solve() { for (let i = 0; i < this.n; i++) { const p = H.parent[i]; if (p < 0) { this.wq[i].copy(this.q[i]); this.wp[i].copy(this.h[i]).add(this.off); } else { this.wq[i].copy(this.wq[p]).multiply(this.q[i]); this.wp[i].copy(this.h[i]).sub(this.h[p]).applyQuaternion(this.wq[p]).add(this.wp[p]); } } return this; }
  pt(b, p) { const i = BONE[b]; return p.clone().sub(this.h[i]).applyQuaternion(this.wq[i]).add(this.wp[i]); }
  /** 讓骨頭從現在的世界方向 a 轉到 b */
  aim(b, a, c) { const i = BONE[b], p = H.parent[i], q = new THREE.Quaternion().setFromUnitVectors(a.clone().normalize(), c.clone().normalize()), pq = this.wq[p]; this.q[i].premultiply(pq.clone().invert().multiply(q).multiply(pq)); this.solve(); }
  hand(s) { // 現在的手掌座標：指向、掌心法線
    const w = this.W('wrist.' + s), a = this.W('finger3-1.' + s).clone().sub(w).normalize(), k = this.W('finger2-1.' + s).clone().sub(this.W('finger5-1.' + s)).normalize(); const n = k.clone().cross(a).normalize(); if (s === 'L') n.negate(); return { a, n }; }
  reach(s, T, pole, point, palm) {
    this.solve(); const S = this.W('upperarm01.' + s).clone(), E = this.W('lowerarm01.' + s).clone(), Q = this.W('wrist.' + s).clone(), a = S.distanceTo(E), b = E.distanceTo(Q), d0 = T.clone().sub(S), d = Math.min(d0.length(), (a + b) * .995), u = d0.normalize(), x = (a * a - b * b + d * d) / (2 * d), y = Math.sqrt(Math.max(0, a * a - x * x)), k = pole.clone().addScaledVector(u, -pole.dot(u)).normalize(), E2 = S.clone().addScaledVector(u, x).addScaledVector(k, y), T2 = S.clone().addScaledVector(u, d);
    this.aim('upperarm01.' + s, E.sub(S), E2.clone().sub(S)); this.aim('lowerarm01.' + s, this.W('wrist.' + s).clone().sub(this.W('lowerarm01.' + s)), T2.sub(this.W('lowerarm01.' + s)));
    if (point) { let h = this.hand(s); this.aim('wrist.' + s, h.a, point); h = this.hand(s); const ax = h.a, g = palm.clone().addScaledVector(ax, -palm.dot(ax)).normalize(); let r = Math.atan2(h.n.clone().cross(g).dot(ax), h.n.dot(g)); const tw = (bone, r) => { const i = BONE[bone + '.' + s], p = H.parent[i], q = new THREE.Quaternion().setFromAxisAngle(this.t[i] && bone !== 'wrist' ? this.W('wrist.' + s).clone().sub(this.W('lowerarm01.' + s)).normalize() : ax, r), pq = this.wq[p]; this.q[i].premultiply(pq.clone().invert().multiply(q).multiply(pq)); this.solve(); }; tw('lowerarm02', r * .6); h = this.hand(s); r = Math.atan2(h.n.clone().cross(g).dot(h.a), h.n.dot(g)); tw('wrist', r); }
  }
  curl(s, c, thumb = c * .5) { const w = this.H('wrist.' + s), k = this.H('finger2-1.' + s).clone().sub(this.H('finger5-1.' + s)).normalize(); const sg = s === 'L' ? 1 : -1, mid = this.H('finger3-1.' + s).clone().sub(w).normalize(), pn = mid.clone().cross(k).normalize(); for (const f of [2, 4, 5]) { const a = this.H(`finger${f}-3.${s}`).clone().sub(this.H(`finger${f}-1.${s}`)).normalize(), ang = Math.atan2(a.clone().cross(mid).dot(pn), a.dot(mid)); this.rot(`finger${f}-1.${s}`, new THREE.Quaternion().setFromAxisAngle(pn, ang * .7)); } for (let f = 1; f <= 5; f++) for (let j = 1; j <= 3; j++) { const m = f === 1 ? thumb * (j === 1 ? .4 : .7) : c * (j === 1 ? .75 : 1) * (1 + (f - 3) * .06); const ax = f === 1 ? this.H('finger1-1.' + s).clone().sub(w).cross(this.H('finger2-1.' + s).clone().sub(w)).normalize().multiplyScalar(sg) : k; this.rot(`finger${f}-${j}.${s}`, new THREE.Quaternion().setFromAxisAngle(ax, (f === 1 ? 1 : 1) * m * D2R * sg)); } this.solve(); }
}
const POSES = ['stand', 'clasp', 'behind', 'hip', 'chin', 'fold', 'worry', 'open', 'bow', 'slump', 'carryL', 'carryR', 'hold', 'desk', 'book', 'blow', 'load', 'cupped'];
function pose(r, name, stress = 0) {
  const S = b => r.W(b), slump = name === 'slump' ? 1 : name === 'worry' ? .6 : stress * .5;
  for (const s of 'LR') { const g = s === 'L' ? 1 : -1; r.rot('upperleg01.' + s, qAxis(0, 0, 1, -5.5 * g)); r.rot('foot.' + s, qAxis(0, 0, 1, 4 * g)); r.rot('clavicle.' + s, qAxis(0, 0, 1, (-4 - 3 * slump) * g)); }
  const lean = name === 'bow' ? 16 : name === 'bear' ? 5 : name === 'rope' ? 6 : 0; r.rot('spine05', qE(lean * .4 + slump * 2, 0, 1.2)); r.rot('spine03', qE(lean * .4 + slump * 5, 0, -1)); r.rot('spine01', qE(lean * .3 + slump * 5, 0, 0)); r.rot('neck01', qE(slump * 5 + 2, 0, 0)); r.rot('head', qE((name === 'bow' ? 12 : 0) + slump * 9 - 2, name === 'chin' ? 8 : 0, name === 'chin' ? -5 : name === 'hip' ? 3 : 0)); r.solve();
  const pel = S('spine05').clone(), ch = S('spine01').clone(), sw = Math.abs(S('upperarm01.L').x - S('upperarm01.R').x) / 2, front = v3(0, 0, 1), down = v3(0, -1, 0), L = S('upperarm01.L').distanceTo(S('wrist.L')), hang = s => { const g = s === 'L' ? 1 : -1, sh = S('upperarm01.' + s); r.reach(s, v3(sh.x + g * L * .17, sh.y - L * .93, sh.z + L * .12 + slump * .3), v3(g * .5, 0, -1), v3(g * .06, -1, .12), v3(-g, 0, .25)); r.curl(s, 22, 14); };
  const belly = v3(0, mix(pel.y, ch.y, .28), pel.z), bz = r.belly || 1.35;
  if (name === 'clasp' || name === 'bow') { const y = belly.y + (name === 'bow' ? L * .28 : 0), z = belly.z + bz + (name === 'bow' ? L * .28 : .28) + lean * .03; r.reach('L', v3(.62, y, z + .1), v3(1, -.55, -.2), v3(-1, -.18, .12), v3(0, .1, -1)); r.reach('R', v3(-.62, y - .12, z + .32), v3(-1, -.55, -.2), v3(1, -.18, .1), v3(0, .1, -1)); r.curl('L', 26, 10); r.curl('R', 24, 10); }
  else if (name === 'behind') { for (const s of 'LR') { const g = s === 'L' ? 1 : -1; r.reach(s, v3(g * .55, pel.y + .35, pel.z - bz * .95), v3(g, -.1, -.5), v3(-g, -.5, 0), v3(0, 0, -1)); r.curl(s, 30, 15); } }
  else if (name === 'hip') { hang('L'); const p = v3(-sw * 1.2, pel.y + .55, pel.z + .15); r.reach('R', p, v3(-1, -.1, -.35), v3(.3, -.35, .9), v3(1, .1, -.3)); r.curl('R', 26, 10); }
  else if (name === 'chin' || name === 'worry') { const hd = S('head'), y = name === 'chin' ? hd.y - .35 : hd.y + .75, x = name === 'chin' ? -.12 : -.75; r.reach('R', v3(x - .3, y - (name === 'chin' ? 1.5 : .98), hd.z + (name === 'chin' ? 1.55 : 1.18)), v3(-.55, -1, .1), name === 'chin' ? v3(.28, 1, -.05) : v3(.35, .9, -.25), v3(.25, .1, -1)); r.curl('R', name === 'chin' ? 58 : 26, 12); r.reach('L', v3(-sw * .35, belly.y + .55, belly.z + bz + .3), v3(1, -.6, -.1), v3(-1, .1, .1), v3(0, .2, -1)); r.curl('L', 24, 8); }
  else if (name === 'rope') { const sh = S('upperarm01.L'), y = sh.y - L * .1, z = Math.max(sh.z + L * .46, belly.z + bz * .55), x = .55; r.grip = v3(x, y + .3, z + .4); for (const s of 'LR') { const g = s === 'L' ? 1 : -1; r.reach(s, v3(x + g * .42, y + (g > 0 ? .5 : -.1), z), v3(g * .75, -1, -.25), v3(-g * .45, .35, .75), v3(-g, 0, .1)); r.curl(s, 74, 40); } r.rot('head', qE(6, -6, 4)); r.solve(); }
  else if (name === 'carryL' || name === 'carryR') { const s = name.slice(-1), o2 = s === 'L' ? 'R' : 'L', g = s === 'L' ? 1 : -1, sh = S('upperarm01.' + s); hang(o2); r.reach(s, v3(sh.x + g * .1, sh.y + .5, sh.z + L * .42), v3(g * .9, -1, -.1), v3(-g * .75, .55, .3), v3(0, -.5, -1)); r.curl(s, 62, 34); r.tool = v3(sh.x - g * .3, sh.y + 1.02, sh.z); r.rot('head', qE(3, g * -3, g * -6)); r.solve(); }
  else if (name === 'hold') { const sh = S('upperarm01.L'), y = sh.y - L * .5, z = belly.z + bz + L * .22; r.reach('R', v3(-.1, y + .62, z), v3(-.8, -1, -.2), v3(.5, -.2, .8), v3(1, .2, -.5)); r.reach('L', v3(.25, y - .55, z + .05), v3(.8, -1, -.2), v3(-.5, -.2, .8), v3(-1, .2, -.5)); r.curl('R', 72, 40); r.curl('L', 72, 40); r.tool = v3(.08, y + .05, z + .5); }
  else if (name === 'desk') { for (const s of 'LR') { const g = s === 'L' ? 1 : -1; r.reach(s, v3(g * .72, pel.y + 1.55, belly.z + bz + L * .3), v3(g, -1, -.2), v3(-g * .35, -.12, 1), v3(0, -1, 0)); r.curl(s, s === 'R' ? 40 : 14, 14); } r.tool = v3(-.72, pel.y + 1.5, belly.z + bz + L * .42); }
  else if (name === 'book') { for (const s of 'LR') { const g = s === 'L' ? 1 : -1; r.reach(s, v3(g * .62, pel.y + 2.25, belly.z + bz + L * .2), v3(g, -1, -.2), v3(-g * .25, .5, .8), v3(-g * .6, .8, -.3)); r.curl(s, 34, 20); } r.tool = v3(0, pel.y + 2.75, belly.z + bz + L * .3); }
  else if (name === 'cupped') { for (const s of 'LR') { const g = s === 'L' ? 1 : -1; r.reach(s, v3(g * .36, mix(pel.y, ch.y, .62), belly.z + bz + L * .22), v3(g, -1, -.2), v3(-g * .5, .35, .9), v3(-g * .8, .5, -.2)); r.curl(s, 44, 22); } r.tool = v3(0, mix(pel.y, ch.y, .62) + .5, belly.z + bz + L * .3); }
  else if (name === 'blow') { const hd = S('head'); for (const s of 'LR') { const g = s === 'L' ? 1 : -1; r.reach(s, v3(g * .34, hd.y - .55 - (g > 0 ? .55 : 0), hd.z + L * .3 + (g > 0 ? .7 : 0)), v3(g, -.6, -.1), v3(-g * .4, .5, .6), v3(-g, .1, -.2)); r.curl(s, 56, 26); } r.tool = v3(0, hd.y + .62, hd.z + 1.25); }
  else if (name === 'load') { for (const s of 'LR') { const g = s === 'L' ? 1 : -1; r.reach(s, v3(g * sw * .95, belly.y + .35, belly.z + bz + L * .16), v3(g, -.9, -.4), v3(-g * .2, -.1, 1), v3(-g * .3, .9, .2)); r.curl(s, 30, 12); } r.tool = v3(0, belly.y + .55, belly.z + bz + L * .3); }
  else if (name === 'cradle') { const y = mix(pel.y, ch.y, .34), z = belly.z + bz; r.reach('L', v3(-sw * .55, y + .12, z + .42), v3(1, -.62, .12), v3(-1, .1, .12), v3(0, .75, -.6)); r.reach('R', v3(sw * .1, y - .3, z + .86), v3(-1, -.7, .1), v3(1, .12, -.15), v3(0, .9, -.4)); r.curl('L', 30, 12); r.curl('R', 26, 10); r.rot('head', qE(14, 13, -5)); r.solve(); }
  else if (name === 'belly' || name === 'bear') { const y = belly.y; for (const s of name === 'bear' ? 'LR' : 'R') { const g = s === 'L' ? 1 : -1; r.reach(s, v3(g * (sw * 1.22 + .42), pel.y + .55, pel.z - .35), v3(g, -.1, -.35), v3(-g * .12, -.45, .85), v3(-g, .1, -.2)); r.curl(s, 26, 10); }
    if (name === 'belly') { r.reach('L', v3(.55, y + .3, belly.z + bz + .16), v3(1, -.5, -.3), v3(-1, -.05, .15), v3(0, -.05, -1)); r.curl('L', 20, 8); } r.rot('head', qE(name === 'bear' ? 11 : 9, 0, 0)); r.solve(); }
  else if (name === 'fold') { const y = mix(pel.y, ch.y, .62); r.reach('L', v3(-sw * .18, y + .1, belly.z + bz + .15), v3(1, -.7, .1), v3(-1, .15, -.1), v3(0, .1, -1)); r.reach('R', v3(sw * .18, y - .12, belly.z + bz + .5), v3(-1, -.7, .1), v3(1, .2, -.1), v3(0, .1, -1)); r.curl('L', 44, 14); r.curl('R', 40, 14); }
  else if (name === 'open') { hang('L'); const sh = S('upperarm01.R'); r.reach('R', v3(sh.x - .75, belly.y + .7, belly.z + bz + 1.15), v3(-.6, -1, -.3), v3(-.35, .12, 1), v3(.1, 1, .1)); r.curl('R', 16, 4); }
  else { hang('L'); hang('R'); }
  r.solve(); return r;
}
function skin(P, idx, r, out, bi = BI, bw = BW, map = null) { const n = idx ? idx.length : P.length / 3, t = v3(); const M = r.wq.map((q, i) => { const m = new THREE.Matrix4().makeRotationFromQuaternion(q), e = m.elements, h = r.h[i], w = r.wp[i]; t.copy(h).applyQuaternion(q); return [e[0], e[4], e[8], e[1], e[5], e[9], e[2], e[6], e[10], w.x - t.x, w.y - t.y, w.z - t.z]; });
  for (let j = 0; j < n; j++) { const i = idx ? idx[j] : j, k = (map ? map[j] : i) * 4, x = P[i * 3], y = P[i * 3 + 1], z = P[i * 3 + 2]; let a = 0, b = 0, c = 0; for (let g = 0; g < 4; g++) { const w = bw[k + g] / 255; if (!w) continue; const m = M[bi[k + g]]; a += w * (m[0] * x + m[1] * y + m[2] * z + m[9]); b += w * (m[3] * x + m[4] * y + m[5] * z + m[10]); c += w * (m[6] * x + m[7] * y + m[8] * z + m[11]); } out[j * 3] = a; out[j * 3 + 1] = b; out[j * 3 + 2] = c; } return out; }
const pull = (P, v) => { const o = new Float32Array(v.length * 3); for (let i = 0; i < v.length; i++) { o[i * 3] = P[v[i] * 3]; o[i * 3 + 1] = P[v[i] * 3 + 1]; o[i * 3 + 2] = P[v[i] * 3 + 2]; } return o; };
function normals(p, tri, weld) { const n = new Float32Array(p.length); for (let t = 0; t < tri.length; t += 3) { const a = tri[t] * 3, b = tri[t + 1] * 3, c = tri[t + 2] * 3, ux = p[b] - p[a], uy = p[b + 1] - p[a + 1], uz = p[b + 2] - p[a + 2], vx = p[c] - p[a], vy = p[c + 1] - p[a + 1], vz = p[c + 2] - p[a + 2], x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx; for (const i of [a, b, c]) { n[i] += x; n[i + 1] += y; n[i + 2] += z; } }
  if (weld) { const s = {}; for (let i = 0; i < weld.length; i++) { const k = weld[i], q = s[k] || (s[k] = [0, 0, 0]); q[0] += n[i * 3]; q[1] += n[i * 3 + 1]; q[2] += n[i * 3 + 2]; } for (let i = 0; i < weld.length; i++) { const q = s[weld[i]]; n[i * 3] = q[0]; n[i * 3 + 1] = q[1]; n[i * 3 + 2] = q[2]; } }
  for (let i = 0; i < n.length; i += 3) { const l = Math.hypot(n[i], n[i + 1], n[i + 2]) || 1; n[i] /= l; n[i + 1] /= l; n[i + 2] /= l; } return n; }
export { THREE, init, delta, morph, shape, Rig, pose, POSES, skin, pull, normals, rng, clamp, mix, ss, v3, H, N, BASE, MASK, BI, BW, PART, BONE, qE, qAxis };
