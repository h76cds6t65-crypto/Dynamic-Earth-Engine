// 自製建築模型：全部由程式幾何生成，沒有使用任何遊戲或第三方模型。單位 1 約等於 6 公尺
import * as T from 'three';
let seed = 1;
export const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647,
  reseed = (s) => {
    seed = s * 7919 + 13;
    for (let i = 0; i < 5; i++) rnd();
  };
const mats = {};
export const M = (c, o = {}) => (mats[c + JSON.stringify(o)] ??= new T.MeshLambertMaterial({ color: c, side: T.DoubleSide, ...o }));
const tex = {};
function tile(c, dk, n = 14, rows = 9) {
  return (tex[c + dk + n] ??= (() => {
    const k = document.createElement('canvas');
    k.width = k.height = 256;
    const x = k.getContext('2d');
    x.fillStyle = c;
    x.fillRect(0, 0, 256, 256);
    const w = 256 / n;
    for (let i = 0; i < n; i++) {
      const g = x.createLinearGradient(i * w, 0, (i + 1) * w, 0);
      g.addColorStop(0, dk);
      g.addColorStop(0.4, 'rgba(255,255,255,.22)');
      g.addColorStop(1, dk);
      x.globalAlpha = 0.75;
      x.fillStyle = g;
      x.fillRect(i * w, 0, w, 256);
    }
    x.globalAlpha = 0.35;
    x.fillStyle = dk;
    for (let j = 0; j < rows; j++) x.fillRect(0, (j * 256) / rows, 256, 3);
    const t = new T.CanvasTexture(k);
    t.wrapS = t.wrapT = T.RepeatWrapping;
    t.colorSpace = T.SRGBColorSpace;
    t.anisotropy = 4;
    return t;
  })());
}
export const add = (g, m, x = 0, y = 0, z = 0) => (m.position.set(x, y, z), g.add(m), m),
  box = (g, w, h, d, c, x = 0, y = 0, z = 0) => add(g, new T.Mesh(new T.BoxGeometry(w, h, d), M(c)), x, y + h / 2, z),
  cyl = (g, r0, r1, h, c, x, y, z, n = 14) => add(g, new T.Mesh(new T.CylinderGeometry(r1, r0, h, n), M(c)), x, y + h / 2, z);
// 高度場屋頂：懸山、廡殿、歇山共用，屋面內凹、翼角起翹
export function roof(
  g,
  { w, d, h, t = 'gable', ov = 0.14, cv = 1.35, lift = 0, c = '#4b5458', dk = '#22292d', y = 0, x = 0, z = 0, ridge = '#3a4245', n = 14 },
) {
  const W = w + ov * 2,
    D = d + ov * 2,
    N = 26,
    P = [],
    U = [],
    I = [],
    hx = t === 'gable' ? 1e9 : t === 'pyr' ? W / 2 : D / 2;
  const H = (a, b) => {
    const s = (D / 2 - Math.abs(b)) / (D / 2),
      e = t === 'gable' ? 9 : (W / 2 - Math.abs(a)) / Math.min(hx, W / 2);
    let m = Math.min(s, e);
    if (t === 'xie' && e < s) m = e < 0.45 ? e : s;
    m = Math.max(0, Math.min(1, m));
    return h * Math.pow(m, cv) + lift * Math.pow(Math.abs(a) / (W / 2), 5) * Math.pow(Math.abs(b) / (D / 2), 5);
  };
  for (let i = 0; i <= N; i++)
    for (let j = 0; j <= N; j++) {
      const a = (i / N - 0.5) * W,
        b = (j / N - 0.5) * D,
        s = (D / 2 - Math.abs(b)) / (D / 2),
        e = t === 'gable' ? 9 : (W / 2 - Math.abs(a)) / Math.min(hx, W / 2);
      P.push(a, H(a, b), b);
      e < s ? U.push((b * n) / 14, e) : U.push((a * n) / 14, s);
    }
  for (let i = 0; i < N; i++)
    for (let j = 0; j < N; j++) {
      const q = i * (N + 1) + j;
      I.push(q, q + 1, q + N + 1, q + 1, q + N + 2, q + N + 1);
    }
  const G = new T.BufferGeometry();
  G.setAttribute('position', new T.Float32BufferAttribute(P, 3));
  G.setAttribute('uv', new T.Float32BufferAttribute(U, 2));
  G.setIndex(I);
  G.computeVertexNormals();
  const m = new T.Mesh(G, new T.MeshLambertMaterial({ map: tile(c, dk), side: T.DoubleSide }));
  add(g, m, x, y, z);
  const th = 0.045;
  for (const [ww, dd, px, pz] of [
    [W, 0.03, 0, D / 2],
    [W, 0.03, 0, -D / 2],
    [0.03, D, W / 2, 0],
    [0.03, D, -W / 2, 0],
  ])
    if (!(t === 'gable' && ww < 0.1)) box(g, ww, th, dd, dk, x + px, y - th * 0.6, z + pz);
  if (t === 'gable') {
    box(g, W, 0.06, 0.07, ridge, x, y + h - 0.01, z);
  } else if (t !== 'pyr') box(g, Math.max(0.1, W - D * (t === 'xie' ? 0.52 : 1)), 0.07, 0.08, ridge, x, y + h - 0.01, z);
}
export function gable(g, w, d, h, c, y, x = 0, z = 0) {
  const s = new T.Shape();
  s.moveTo(-d / 2, 0);
  s.lineTo(d / 2, 0);
  s.lineTo(0, h);
  const e = new T.ExtrudeGeometry(s, { depth: w, bevelEnabled: false }),
    m = new T.Mesh(e, M(c));
  m.rotation.y = Math.PI / 2;
  add(g, m, x - w / 2, y, z);
}
export const door = (g, x, z, c = '#4a2c20', w = 0.2, h = 0.38, y = 0) => box(g, w, h, 0.03, c, x, y, z),
  win = (g, x, y, z, c = '#33302b', w = 0.14, h = 0.15) => box(g, w, h, 0.03, c, x, y, z);
export const HOUSE = [
  (g, v = 0) => {
    const w = 1.35 + v * 0.25,
      d = 0.84,
      h = v ? 0.98 : 0.62;
    box(g, w, h, d, '#ece8dc');
    roof(g, { w: w - 0.02, d, h: 0.4, ov: 0.07, y: h, c: '#4d565b', dk: '#262d31' });
    gable(g, w - 0.1, d, 0.34, '#e6e1d3', h);
    for (const s of [-1, 1]) {
      const X = s * (w / 2 + 0.015);
      box(g, 0.07, h + 0.26, d * 0.98, '#f1ede1', X);
      box(g, 0.07, 0.15, d * 0.58, '#f1ede1', X, h + 0.26);
      box(g, 0.07, 0.12, d * 0.24, '#f1ede1', X, h + 0.41);
      box(g, 0.12, 0.035, d * 1.04, '#3b4448', X, h + 0.26);
      box(g, 0.12, 0.035, d * 0.64, '#3b4448', X, h + 0.41);
      box(g, 0.12, 0.035, d * 0.3, '#3b4448', X, h + 0.53);
    }
    door(g, 0, d / 2);
    win(g, -w * 0.31, 0.27, d / 2);
    win(g, w * 0.31, 0.27, d / 2);
    if (v) for (const q of [-0.32, 0, 0.32]) win(g, q * w, 0.68, d / 2, '#5a3c28', 0.22, 0.16);
  },
  (g, v = 0) => {
    const w = 1.4,
      d = 0.8,
      h = 0.6;
    box(g, w, 0.07, d + 0.12, '#8d8a80');
    box(g, w, h, d, '#a29b8c', 0, 0.06);
    gable(g, w, d, 0.36, '#978f80', h + 0.06);
    roof(g, { w: w - 0.02, d, h: 0.4, ov: 0.08, y: h + 0.06, c: '#6d6f6b', dk: '#383b39', ridge: '#50534f' });
    door(g, 0, d / 2 + 0.01, '#7c2f22', 0.24, 0.42, 0.06);
    win(g, -0.42, 0.26, d / 2 + 0.01, '#7d5a3a', 0.26, 0.2);
    win(g, 0.42, 0.26, d / 2 + 0.01, '#7d5a3a', 0.26, 0.2);
    if (v) {
      const s = new T.Group();
      box(s, 0.9, 0.5, 0.56, '#a29b8c');
      gable(s, 0.9, 0.56, 0.26, '#978f80', 0.5);
      roof(s, { w: 0.9, d: 0.56, h: 0.28, ov: 0.06, y: 0.5, c: '#6d6f6b', dk: '#383b39' });
      s.rotation.y = Math.PI / 2;
      s.position.set(-0.82, 0, 0.78);
      g.add(s);
      const e = s.clone();
      e.position.x = 0.82;
      g.add(e);
      box(g, 1.9, 0.34, 0.07, '#968f80', 0, 0, 1.34);
      box(g, 0.34, 0.5, 0.12, '#7c2f22', 0.3, 0, 1.36);
      roof(g, { w: 0.4, d: 0.2, h: 0.14, ov: 0.06, y: 0.5, x: 0.3, z: 1.36 });
    }
  },
  (g, v = 0) => {
    const w = 1.1,
      d = 0.84,
      b = 0.36;
    for (const x of [-0.5, 0, 0.5]) for (const z of [-0.36, 0.36]) cyl(g, 0.035, 0.035, b + 0.5, '#5b4029', x, 0, z, 6);
    box(g, w + 0.2, 0.05, d + 0.22, '#7b5836', 0, b);
    box(g, w, 0.44, d, '#a77f4e', 0, b + 0.05);
    roof(g, { w, d, h: 0.74, ov: 0.24, cv: 1.12, y: b + 0.47, c: '#9b7b48', dk: '#5a421f', ridge: '#6b4f29', n: 26 });
    gable(g, w, d, 0.66, '#8e6a3f', b + 0.47);
    door(g, 0.1, d / 2 + 0.01, '#3a2616', 0.2, 0.34, b + 0.05);
    for (let i = 0; i < 4; i++) box(g, 0.26, 0.03, 0.07, '#7b5836', 0.1, b * (1 - i / 4) - 0.06, d / 2 + 0.16 + i * 0.09);
  },
  (g, v = 0) => {
    const s = v ? 1.35 : 1;
    cyl(g, 0.56 * s, 0.55 * s, 0.4 * s, '#efe8d6', 0, 0, 0, 22);
    cyl(g, 0.575 * s, 0.575 * s, 0.05 * s, '#a8482f', 0, 0.3 * s, 0, 22);
    cyl(g, 0.6 * s, 0.13 * s, 0.3 * s, '#f5efdf', 0, 0.4 * s, 0, 22);
    cyl(g, 0.14 * s, 0.12 * s, 0.06 * s, '#6b5a44', 0, 0.69 * s, 0, 12);
    box(g, 0.22 * s, 0.32 * s, 0.05, '#8c3a26', 0, 0, 0.56 * s);
  },
  (g, v = 0) => {
    const h = v ? 1.15 : 0.78,
      w = 1.12,
      q = new T.Mesh(new T.CylinderGeometry(0.74, 0.82, h, 4), M('#efe9da'));
    q.rotation.y = Math.PI / 4;
    add(g, q, 0, h / 2, 0);
    box(g, w * 0.96, 0.09, w * 0.96, '#7e3a2a', 0, h - 0.02);
    box(g, w * 1.0, 0.035, w * 1.0, '#e9e2d0', 0, h + 0.07);
    for (const y of v ? [0.24, 0.7] : [0.34])
      for (const x of [-0.32, 0, 0.32]) {
        win(g, x, y, 0.575 - y * 0.06, '#1f1c1a', 0.17, 0.22);
        box(g, 0.22, 0.03, 0.06, '#8a4a30', x, y + 0.22, 0.58 - y * 0.06);
      }
  },
  (g, v = 0) => {
    box(g, 1.0, 0.62, 0.84, '#c9a678');
    box(g, 0.94, 0.06, 0.78, '#b58f60', 0, 0.6);
    for (const [a, b, c, e] of [
      [1.0, 0.05, 0, 0.4],
      [1.0, 0.05, 0, -0.4],
      [0.05, 0.84, 0.48, 0],
      [0.05, 0.84, -0.48, 0],
    ])
      box(g, a, 0.1, b, '#d4b385', c, 0.62, e);
    box(g, 0.52, 0.38, 0.46, '#d0ad7e', -0.2, 0.62, -0.12);
    box(g, 0.56, 0.05, 0.5, '#bb9566', -0.2, 0.99, -0.12);
    if (v) {
      add(g, new T.Mesh(new T.SphereGeometry(0.3, 20, 12, 0, 6.3, 0, 1.57), M('#5f9aa0')), 0.2, 0.66, 0.05);
    }
    door(g, 0.18, 0.43, '#5c3d24', 0.2, 0.36);
    win(g, -0.24, 0.3, 0.43, '#3d2a1a', 0.13, 0.13);
    for (let i = -2; i < 3; i++) cyl(g, 0.015, 0.015, 0.1, '#6d4c2c', i * 0.18, 0.52, 0.44, 5);
  },
  (g, v = 0) => {
    const w = 1.36,
      d = 0.86;
    box(g, w + 0.16, 0.1, d + 0.16, '#8a8478');
    box(g, w, 0.5, d, '#e4dcc8', 0, 0.1);
    for (const x of [-0.68, -0.34, 0, 0.34, 0.68]) box(g, 0.05, 0.5, d + 0.03, '#4b3526', x, 0.1);
    box(g, w + 0.02, 0.05, d + 0.03, '#4b3526', 0, 0.34);
    roof(g, {
      w,
      d,
      h: v ? 0.5 : 0.62,
      t: 'xie',
      ov: 0.22,
      lift: 0.05,
      y: 0.6,
      c: v ? '#525a60' : '#8d7350',
      dk: v ? '#2b3135' : '#4b3a22',
      ridge: v ? '#3c4347' : '#5e4a2d',
      n: v ? 14 : 26,
    });
    door(g, 0.17, d / 2 + 0.02, '#d9cba6', 0.26, 0.32, 0.1);
  },
];
export const house = (s, v) => {
  const g = new T.Group();
  HOUSE[s](g, v);
  return g;
};
export function hall(
  g,
  { w = 2.2, d = 1.3, two = 1, c = '#c99a35', dk = '#7a5614', base = '#d9d3c4', col = '#a23a28', wall = '#c98f5f', x = 0, z = 0, s = 1 },
) {
  const q = new T.Group();
  box(q, w + 0.7, 0.16, d + 0.7, base);
  box(q, w + 0.4, 0.12, d + 0.4, '#e6e0d2', 0, 0.16);
  box(q, w - 0.2, 0.62, d - 0.2, wall, 0, 0.28);
  for (let i = 0; i <= 6; i++) cyl(q, 0.045, 0.045, 0.64, col, -w / 2 + (i * w) / 6, 0.28, d / 2, 8);
  for (let i = 1; i < 6; i += 2) box(q, (w / 6) * 0.8, 0.44, 0.03, '#6d3422', -w / 2 + ((i + 0.5) * w) / 6, 0.3, d / 2 - 0.09);
  roof(q, { w, d, h: two ? 0.34 : 0.62, t: 'hip', ov: 0.22, lift: 0.12, y: 0.92, c, dk, ridge: dk });
  if (two) {
    box(q, w * 0.7, 0.34, d * 0.62, wall, 0, 1.14);
    roof(q, { w: w * 0.74, d: d * 0.68, h: 0.5, t: 'xie', ov: 0.18, lift: 0.12, y: 1.46, c, dk, ridge: dk });
  }
  q.scale.setScalar(s);
  q.position.set(x, 0, z);
  g.add(q);
  return q;
}
export function pagoda(g, x, z, n = 5, s = 1, c = '#4d565b', wall = '#e2d6bd') {
  const q = new T.Group();
  cyl(q, 0.55, 0.52, 0.14, '#b9b2a2', 0, 0, 0, 8);
  let y = 0.14;
  for (let i = 0; i < n; i++) {
    const r = 0.4 - i * 0.042,
      h = 0.34 - i * 0.015;
    cyl(q, r, r, h, wall, 0, y, 0, 8);
    for (let k = 0; k < 4; k++) {
      const a = (k * Math.PI) / 2 + Math.PI / 8;
      const m = new T.Mesh(new T.BoxGeometry(0.12, 0.17, 0.02), M('#6b3a26'));
      m.position.set(Math.sin(a) * r * 0.95, y + h * 0.5, Math.cos(a) * r * 0.95);
      m.rotation.y = a;
      q.add(m);
    }
    y += h;
    const m = new T.Mesh(new T.CylinderGeometry(r * 0.62, r + 0.19, 0.13, 8), M(c));
    add(q, m, 0, y + 0.05, 0);
    y += 0.11;
  }
  cyl(q, 0.05, 0.015, 0.42, '#c59a3a', 0, y, 0, 8);
  q.scale.setScalar(s);
  q.position.set(x, 0, z);
  g.add(q);
}
function wall(g, w, d, h, c, cap, tower, gate = 1) {
  const t = 0.24,
    seg = (a, b, x, z, ry) => {
      const L = Math.hypot(a, b) || a;
    };
  for (const [ww, dd, x, z] of [
    [w, t, 0, -d / 2],
    [t, d, -w / 2, 0],
    [t, d, w / 2, 0],
  ])
    box(g, ww, h, dd, c, x, 0, z);
  const gw = gate ? 0.5 : 0;
  box(g, (w - gw) / 2, h, t, c, -(w + gw) / 4, 0, d / 2);
  box(g, (w - gw) / 2, h, t, c, (w + gw) / 4, 0, d / 2);
  const cr = (x, z, a) => box(g, a ? 0.06 : 0.12, 0.09, a ? 0.12 : 0.06, cap, x, h, z);
  for (let x = -w / 2; x <= w / 2; x += 0.24) {
    if (Math.abs(x) > 0.7) cr(x, d / 2 + 0.09);
    cr(x, -d / 2 - 0.09);
  }
  for (let z = -d / 2; z <= d / 2; z += 0.24) {
    cr(-w / 2 - 0.09, z, 1);
    cr(w / 2 + 0.09, z, 1);
  }
  tower?.(0, d / 2, 1.0, 1);
  for (const [x, z] of [
    [-1, -1],
    [1, -1],
    [-1, 1],
    [1, 1],
  ])
    tower?.((x * w) / 2, (z * d) / 2, 0.62, 0);
}
const gateT =
  (c, dk, wc = '#a89c86', bw = '#b98d62') =>
  (g, h) =>
  (x, z, s, big) => {
    const q = new T.Group();
    box(q, 1.2 * s, h + 0.12, 0.62 * s, wc);
    if (big) box(q, 0.34, h * 0.72, 0.66 * s, '#2b211a');
    box(q, 0.92 * s, 0.36 * s, 0.42 * s, bw, 0, h + 0.12);
    roof(q, { w: 0.98 * s, d: 0.5 * s, h: 0.34 * s, t: 'xie', ov: 0.14, lift: 0.06, y: h + 0.12 + 0.36 * s, c, dk, ridge: dk });
    q.position.set(x, 0, z);
    g.add(q);
  };
export function tree(k, s = 1) {
  const g = new T.Group();
  if (k === 1) {
    cyl(g, 0.05, 0.03, 0.4, '#5a4330', 0, 0, 0, 6);
    for (let i = 0; i < 4; i++)
      cyl(g, 0.4 - i * 0.085, 0.02, 0.46 - i * 0.05, ['#33563f', '#3a5f46', '#43694d', '#4c7354'][i], 0, 0.22 + i * 0.25, 0, 9);
  } else if (k === 2) {
    for (let i = 0; i < 7; i++) {
      const a = i * 2.4,
        r = 0.06 + (i % 3) * 0.07,
        h = 0.7 + rnd() * 0.5;
      const m = cyl(g, 0.018, 0.014, h, '#8aa04f', Math.cos(a) * r, 0, Math.sin(a) * r, 5);
      m.rotation.z = (rnd() - 0.5) * 0.3;
      const b = new T.Mesh(new T.IcosahedronGeometry(0.17 + rnd() * 0.06, 1), M(['#7d9450', '#6d8747', '#8b9f5a'][i % 3]));
      b.scale.y = 0.8;
      add(g, b, Math.cos(a) * r * 1.9 + (rnd() - 0.5) * 0.1, h, Math.sin(a) * r * 1.9);
    }
  } else if (k === 3) {
    const m = cyl(g, 0.05, 0.035, 1.0, '#8b6f4a', 0, 0, 0, 7);
    m.rotation.z = 0.08;
    for (let i = 0; i < 9; i++) {
      const a = (i / 9) * 6.283,
        q = new T.Mesh(new T.ConeGeometry(0.07, 0.62, 4), M(i % 2 ? '#61853f' : '#527539'));
      q.scale.z = 0.35;
      q.position.set(-0.08 + Math.cos(a) * 0.25, 1.0 - 0.03, Math.sin(a) * 0.25);
      q.rotation.set(Math.sin(a) * 1.95, 0, -Math.cos(a) * 1.95);
      g.add(q);
    }
  } else {
    cyl(g, 0.06, 0.045, 0.36, '#5e4631', 0, 0, 0, 7);
    for (let i = 0; i < 8; i++) {
      const a = i * 2.39,
        r = i ? 0.2 : 0,
        b = new T.Mesh(new T.IcosahedronGeometry(0.25 - (i % 3) * 0.025, 2), M(['#5f7f45', '#526f3d', '#6d8a4d', '#597641'][i % 4]));
      b.scale.y = 0.86;
      add(g, b, Math.cos(a) * r, 0.5 + (i % 3) * 0.13, Math.sin(a) * r);
    }
  }
  g.scale.setScalar(s);
  return g;
}
const place = (g, m, x, z, r = 0, s = 1) => {
  m.position.set(x, 0, z);
  m.rotation.y = r;
  m.scale.multiplyScalar(s);
  g.add(m);
};
export const TREE = [0, 0, 3, 1, 1, 3, 1];
export const PAL = [
    ['#4d565b', '#262d31'],
    ['#6d6f6b', '#383b39'],
    ['#9b7b48', '#5a421f'],
    ['#f5efdf', '#a8482f'],
    ['#b88a36', '#6e4c14'],
    ['#c9a678', '#8a6338'],
    ['#525a60', '#2b3135'],
  ],
  WALL = [
    ['#a9a393', '#bdb7a7'],
    ['#a48f6c', '#b8a37f'],
    ['#8d6d45', '#a5835a'],
    ['#c8b88f', '#d8caa3'],
    ['#c9bda6', '#ded3bd'],
    ['#c09a69', '#d3b080'],
    ['#9b968a', '#b3aea2'],
  ];
export function mark(g, s, x, z, k) {
  // 各地域的主體建築
  if (s < 2) hall(g, { x, z, s: k, two: k > 0.8, c: k > 0.8 ? '#c99a35' : PAL[s][0], dk: k > 0.8 ? '#7a5614' : PAL[s][1] });
  else if (s === 2) {
    const q = new T.Group();
    for (let i = 0; i < 4; i++) box(q, 2 - i * 0.36, 0.22, 1.7 - i * 0.3, i % 2 ? '#b8a581' : '#a8946f', 0, i * 0.22);
    for (let i = 0; i < 6; i++) cyl(q, 0.4 - i * 0.06, 0.37 - i * 0.06, 0.24, i % 2 ? '#cdb98f' : '#b9a377', 0, 0.88 + i * 0.24, 0, 8);
    cyl(q, 0.08, 0.01, 0.5, '#d2a740', 0, 2.3, 0, 8);
    for (const [a, b] of [
      [-1, -1],
      [1, -1],
      [-1, 1],
      [1, 1],
    ]) {
      cyl(q, 0.15, 0.12, 0.5, '#b9a377', a * 0.72, 0.44, b * 0.58, 8);
      cyl(q, 0.13, 0.01, 0.34, '#cdb98f', a * 0.72, 0.94, b * 0.58, 8);
    }
    q.scale.setScalar(k);
    q.position.set(x, 0, z);
    g.add(q);
  } else if (s === 3) {
    const q = new T.Group();
    box(q, 3, 0.1, 2.4, '#b7a272');
    const y = house(3, 1);
    y.scale.setScalar(1.5);
    y.position.y = 0.1;
    q.add(y);
    cyl(q, 0.1, 0.05, 0.25, '#c99a35', 0, 1.62, 0, 10);
    for (const a of [-1.25, 1.25]) {
      cyl(q, 0.025, 0.02, 1.7, '#6d4b2e', a, 0.1, 0.8, 6);
      box(q, 0.34, 0.5, 0.02, a < 0 ? '#b2432b' : '#d2a740', a + 0.19, 1.2, 0.8);
    }
    q.scale.setScalar(k);
    q.position.set(x, 0, z);
    g.add(q);
  } else if (s === 4) {
    const q = new T.Group();
    for (let i = 0; i < 3; i++) {
      box(q, 3 - i * 0.7, 0.62, 1.7 - i * 0.42, i === 2 ? '#8b3b2a' : '#efe9da', 0, i * 0.6, -i * 0.18);
      for (let a = -3; a <= 3; a++)
        if (Math.abs(a) * 0.38 < 1.35 - i * 0.32) win(q, a * 0.38, i * 0.6 + 0.22, 0.86 - i * 0.39, '#1f1c1a', 0.15, 0.22);
    }
    roof(q, { w: 1.0, d: 0.6, h: 0.34, t: 'xie', ov: 0.12, lift: 0.08, y: 1.85, z: -0.36, c: '#c99a35', dk: '#7a5614', ridge: '#7a5614' });
    q.scale.setScalar(k);
    q.position.set(x, 0, z);
    g.add(q);
  } else if (s === 5) {
    const q = new T.Group();
    box(q, 2.1, 0.9, 1.7, '#cfae80');
    box(q, 0.7, 1.12, 0.14, '#dbbd92', 0, 0, 0.86);
    box(q, 0.34, 0.74, 0.16, '#4f7f88', 0, 0, 0.88);
    add(q, new T.Mesh(new T.SphereGeometry(0.68, 26, 16, 0, 6.3, 0, 1.6), M('#4f96a3')), 0, 1.02, -0.1);
    cyl(q, 0.7, 0.7, 0.18, '#dbbd92', 0, 0.88, -0.1, 24);
    cyl(q, 0.03, 0.01, 0.3, '#d2a740', 0, 1.68, -0.1, 6);
    for (const a of [-1.1, 1.1]) {
      cyl(q, 0.18, 0.14, 1.7, '#d4b385', a, 0, 0.8, 12);
      cyl(q, 0.2, 0.2, 0.09, '#4f7f88', a, 1.6, 0.8, 12);
      add(q, new T.Mesh(new T.SphereGeometry(0.16, 14, 8, 0, 6.3, 0, 1.6), M('#4f96a3')), a, 1.7, 0.8);
    }
    q.scale.setScalar(k);
    q.position.set(x, 0, z);
    g.add(q);
  } else {
    const q = new T.Group();
    const b = new T.Mesh(new T.CylinderGeometry(1.05, 1.4, 0.62, 4), M('#928c7f'));
    b.rotation.y = Math.PI / 4;
    add(q, b, 0, 0.31, 0);
    let y = 0.62;
    for (let i = 0; i < 4; i++) {
      const w = 1.5 - i * 0.3,
        d = 1.2 - i * 0.24;
      box(q, w, 0.36, d, '#f0ece0', 0, y);
      for (let a = -1; a < 2; a++) win(q, a * w * 0.28, y + 0.12, d / 2 + 0.01, '#3b3a38', 0.12, 0.12);
      y += 0.36;
      roof(q, { w, d, h: i === 3 ? 0.42 : 0.16, t: 'xie', ov: 0.17, lift: 0.06, y, c: '#4f5a61', dk: '#293036', ridge: '#39434a' });
      y += i === 3 ? 0.42 : 0.1;
    }
    q.scale.setScalar(k);
    q.position.set(x, 0, z);
    g.add(q);
  }
}
export function town(s, v) {
  reseed(s * 10 + v + 3);
  const g = new T.Group(),
    jit = (q) => (rnd() - 0.5) * q,
    hs = (x, z, k = 1, vv = 0, q = 0) => place(g, house(s, vv), x, z, jit(0.3) + (q ? Math.PI / 2 : 0), k * (0.9 + rnd() * 0.22));
  const tr = (x, z, k = 1) => place(g, tree(TREE[s], 1), x, z, rnd() * 6, k * (0.8 + rnd() * 0.4));
  if (v === 0) {
    [
      [-1.15, -0.75],
      [0.7, -0.95],
      [-0.2, 0.35],
      [1.55, 0.45],
      [-1.75, 0.75],
    ].forEach(([x, z], i) => hs(x, z, 0.92, i === 2 && s !== 1));
    [
      [-2.3, -0.2],
      [2.3, -0.55],
      [0.15, -1.75],
      [-0.7, 1.45],
      [2.0, 1.4],
    ].forEach(([x, z]) => s !== 3 && s !== 5 && tr(x, z));
  } else if (v === 1) {
    for (let r = 0; r < 3; r++)
      for (let i = 0; i < 4; i++) {
        const x = (i - 1.5) * 1.68 + (r % 2 ? 0.4 : -0.2) + jit(0.25),
          z = (r - 1) * 1.55 + jit(0.25);
        if (r === 1 && i === 1) {
          if (s < 2) pagoda(g, x + 0.5, z, 3, 0.85, PAL[s][0]);
          else mark(g, s, x + 0.6, z, 0.5);
        } else if (!(r === 1 && i === 2)) hs(x, z, 0.84, rnd() < 0.35 && s !== 1);
      }
    for (let i = 0; i < 6; i++)
      if (s !== 3 && s !== 5) {
        const a = (i / 6) * 6.283 + 0.4;
        tr(Math.cos(a) * 3.6, Math.sin(a) * 2.6);
      }
  } else {
    const big = v === 3,
      W = big ? 9.4 : 6.6,
      D = big ? 7.2 : 5.0,
      h = big ? 0.72 : 0.56,
      [wc, cap] = WALL[s];
    const gt =
      s === 3
        ? null
        : s === 5 || s === 4
          ? ((G, H) => (x, z, k, m) => {
              box(G, 0.9 * k, H + 0.45, 0.8 * k, wc, x, 0, z);
              if (m) box(G, 0.32, H * 0.75, 0.86 * k, '#2b211a', x, 0, z);
              for (let i = -1; i < 2; i++) box(G, 0.16 * k, 0.12, 0.82 * k, cap, x + i * 0.32 * k, H + 0.45, z);
            })(g, h)
          : s === 2
            ? ((G, H) => (x, z, k, m) => {
                box(G, 1.0 * k, H + 0.1, 0.6 * k, wc, x, 0, z);
                if (m) box(G, 0.34, H * 0.75, 0.66 * k, '#2b211a', x, 0, z);
                roof(G, { w: 1.0 * k, d: 0.6 * k, h: 0.6 * k, ov: 0.16, y: H + 0.1, x, z, c: PAL[2][0], dk: PAL[2][1], n: 26 });
              })(g, h)
            : gateT(PAL[s][0], PAL[s][1], wc, s === 6 ? '#e4dcc8' : '#b98d62')(g, h);
    wall(g, W, D, h, wc, cap, gt);
    mark(g, s, 0, big ? -D * 0.2 : -D * 0.22, big ? 1.12 : 0.78);
    const cx = big ? 4 : 3,
      rows = big ? 4 : 3;
    for (let r = 0; r < rows; r++)
      for (let i = 0; i < cx * 2; i++) {
        const side = i < cx ? -1 : 1,
          k = i % cx,
          x = side * (0.95 + (k * (W / 2 - 1.35)) / (cx - 0.35)),
          z = -D / 2 + 0.85 + ((r * (D - 1.6)) / (rows - 1)) * 0.98;
        if (Math.abs(x) < (big ? 2.3 : 1.55) && z < (big ? 0.55 : 0.2)) continue;
        if (Math.abs(x) > W / 2 - 0.6) continue;
        const u = rnd();
        if (u < 0.13 && s !== 3 && s !== 5) {
          tr(x + jit(0.3), z + jit(0.2), 0.8);
          tr(x + 0.5, z + jit(0.4), 0.7);
          continue;
        }
        hs(x + jit(0.2), z + jit(0.16), big ? 0.7 : 0.68, rnd() < 0.4 && s !== 1, u > 0.72 && s !== 3);
      }
    if (s < 2 || s === 6) {
      pagoda(g, -W * 0.33, -D * 0.27, big ? 7 : 5, big ? 0.95 : 0.85, PAL[s][0], s === 6 ? '#b56a48' : '#e2d6bd');
      if (big) pagoda(g, W * 0.33, -D * 0.27, 7, 0.95, PAL[s][0], s === 6 ? '#b56a48' : '#e2d6bd');
    } else if (big) {
      mark(g, s, -W * 0.33, -D * 0.25, 0.5);
      mark(g, s, W * 0.33, -D * 0.25, 0.5);
    }
    for (let i = 0; i < (big ? 6 : 4); i++) {
      const x = (i - (big ? 2.5 : 1.5)) * 1.8 + jit(0.3);
      if (Math.abs(x) > 0.7) hs(x, D / 2 + 1.0 + jit(0.2), 0.7);
    }
    if (s !== 3 && s !== 5)
      for (let i = 0; i < 9; i++) {
        const a = -0.3 + (i / 9) * 6.283,
          x = Math.cos(a) * (W / 2 + 0.9),
          z = Math.sin(a) * (D / 2 + 1.0);
        if (z < D / 2 - 0.4 || Math.abs(x) > W * 0.45) tr(x, z, 1);
      }
  }
  return g;
}
export function junk(big = 1) {
  const g = new T.Group(),
    s = new T.Shape();
  s.moveTo(-1.1, 0.1);
  s.quadraticCurveTo(-1.2, 0.55, -1.35, 0.62);
  s.lineTo(1.35, 0.55);
  s.quadraticCurveTo(1.1, 0.1, 0.8, 0);
  s.lineTo(-0.8, 0);
  const e = new T.Mesh(
    new T.ExtrudeGeometry(s, { depth: 0.62, bevelEnabled: true, bevelSize: 0.05, bevelThickness: 0.08, bevelSegments: 2 }),
    M('#7a4a2c'),
  );
  add(g, e, 0, 0, -0.31);
  box(g, 2.0, 0.05, 0.6, '#b08452', 0, 0.5, 0);
  box(g, 0.7, 0.34, 0.56, '#94623a', -0.75, 0.52, 0);
  roof(g, { w: 0.72, d: 0.56, h: 0.16, ov: 0.06, y: 0.86, x: -0.75, c: '#6d5236', dk: '#3d2c1b' });
  const sail = (x, h, w) => {
    cyl(g, 0.035, 0.025, h + 0.5, '#5d4129', x, 0.5, 0, 6);
    const q = new T.Mesh(new T.PlaneGeometry(w, h, 6, 5), M('#d9bd83'));
    const p = q.geometry.attributes.position;
    for (let i = 0; i < p.count; i++) p.setZ(i, 0.16 * Math.cos((p.getX(i) / w) * 2.6));
    q.geometry.computeVertexNormals();
    q.rotation.y = 0.5;
    add(g, q, x + 0.06, 0.75 + h / 2, 0.03);
    for (let k = 0; k < 5; k++) {
      const b = box(g, w, 0.03, 0.03, '#8a5c34', x + 0.06, 0.75 + (k * h) / 4.4, 0.14);
      b.rotation.y = 0.5;
    }
  };
  sail(0.25, 1.35, 1.0);
  if (big) {
    sail(1.0, 0.85, 0.6);
    sail(-0.95, 0.7, 0.5);
  }
  return g;
}
export function special(k) {
  const g = new T.Group();
  reseed(k + 40);
  if (k === 10) {
    hall(g, { s: 0.82, two: 0, c: '#5a6468', dk: '#2b3236', w: 1.9, d: 1.1 });
    pagoda(g, 1.55, -0.35, 5, 0.82);
    place(g, tree(0), -1.45, 0.2, 0, 0.9);
  } // 寺塔
  else if (k === 11)
    hall(g, { s: 0.78, two: 0, c: '#4d565b', dk: '#262d31', w: 1.8, d: 1.0, wall: '#ece8dc', col: '#6b3a26' }); // 祠堂
  else if (k === 12) {
    for (const [x, z] of [
      [-0.5, -0.2],
      [0.55, 0.1],
      [-0.1, 0.65],
    ]) {
      cyl(g, 0.42, 0.42, 0.62, '#d8c9a3', x, 0, z, 18);
      cyl(g, 0.54, 0.02, 0.36, '#9b7b48', x, 0.62, z, 18);
    }
  } // 穀倉
  else if (k === 13) {
    const c = ['#b2432b', '#d2a740', '#3f7f86', '#e6dcc0'];
    for (let i = 0; i < 4; i++) {
      const x = (i % 2) * 1.1 - 0.55,
        z = (i >> 1) * 0.9 - 0.4;
      for (const a of [-0.34, 0.34]) for (const b of [-0.24, 0.24]) cyl(g, 0.025, 0.025, 0.5, '#5b4029', x + a, 0, z + b, 5);
      const q = new T.Mesh(new T.CylinderGeometry(0.02, 0.62, 0.24, 4), M(c[i]));
      q.rotation.y = Math.PI / 4;
      add(g, q, x, 0.6, z);
      box(g, 0.5, 0.2, 0.3, '#a77f4e', x, 0, z);
    }
  } // 市集
  else if (k === 14) {
    HOUSE[0](g);
    const w = new T.Group();
    const r = new T.Mesh(new T.TorusGeometry(0.56, 0.035, 6, 28), M('#6d4b2e'));
    w.add(r);
    const r2 = r.clone();
    r2.position.z = 0.22;
    w.add(r2);
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * 6.283,
        b = new T.Mesh(new T.BoxGeometry(0.2, 0.03, 0.24), M('#8a6239'));
      b.position.set(Math.cos(a) * 0.56, Math.sin(a) * 0.56, 0.11);
      b.rotation.z = a;
      w.add(b);
      const s = new T.Mesh(new T.BoxGeometry(0.55, 0.025, 0.025), M('#6d4b2e'));
      s.position.set(Math.cos(a) * 0.28, Math.sin(a) * 0.28, 0.11);
      s.rotation.z = a;
      w.add(s);
    }
    w.position.set(0.35, 0.46, 0.62);
    g.add(w);
  } // 水車磨坊
  else if (k === 15) {
    for (let i = 0; i < 5; i++) for (const z of [-0.2, 0.2]) cyl(g, 0.035, 0.035, 0.3, '#5b4029', -0.9 + i * 0.45, 0, z, 5);
    box(g, 2.2, 0.06, 0.52, '#a77f4e', 0, 0.26);
    box(g, 0.5, 0.06, 1.1, '#a77f4e', 0.85, 0.26, 0.3);
    place(g, junk(0), 0.1, 0.95, 0.05, 0.62);
    for (const [x, z] of [
      [-0.7, 0.02],
      [-0.5, -0.1],
    ])
      box(g, 0.2, 0.18, 0.18, '#8a6239', x, 0.32, z);
  } // 碼頭
  else if (k === 20) place(g, junk(0), 0, 0, 0.3, 0.8);
  else if (k === 21) {
    const s = new T.Shape();
    s.moveTo(-0.9, 0.22);
    s.quadraticCurveTo(0, -0.12, 0.9, 0.22);
    s.lineTo(0.7, 0.26);
    s.lineTo(-0.7, 0.26);
    const e = new T.Mesh(new T.ExtrudeGeometry(s, { depth: 0.34, bevelEnabled: false }), M('#6d4b2e'));
    add(g, e, 0, 0, -0.17);
    const c = new T.Mesh(new T.CylinderGeometry(0.24, 0.24, 0.7, 14, 1, true, 0, Math.PI), M('#b79a62'));
    c.rotation.z = Math.PI / 2;
    c.rotation.y = 0;
    add(g, c, 0, 0.2, 0);
    g.rotation.y = -0.4;
  } else if (k === 22) {
    junk(1)
      .children.slice()
      .forEach((c) => g.add(c));
    g.rotation.y = 0.35;
  } // 海船
  else if (k === 23) {
    box(g, 3.4, 0.09, 0.5, '#a77f4e', 0.2, 0.2, 0.55);
    box(g, 0.46, 0.09, 1.6, '#a77f4e', -0.9, 0.2, 1.1);
    box(g, 0.46, 0.09, 1.6, '#a77f4e', 1.1, 0.2, 1.1);
    for (const x of [-1.05, -0.7, 0.95, 1.3]) for (const z of [0.8, 1.3, 1.8]) cyl(g, 0.035, 0.035, 0.34, '#5b4029', x, 0, z, 5);
    place(g, junk(1), 0.1, 1.45, 0.1, 0.62);
    place(g, junk(0), 2.0, 1.5, 0.5, 0.52);
    box(g, 0.9, 0.5, 0.5, '#c9b48a', -0.6, 0.2, 0);
    roof(g, { w: 0.9, d: 0.5, h: 0.28, y: 0.7, x: -0.6 });
    box(g, 0.9, 0.5, 0.5, '#c9b48a', 0.7, 0.2, 0);
    roof(g, { w: 0.9, d: 0.5, h: 0.28, y: 0.7, x: 0.7 });
  } // 港
  return g;
}
export function forest(t, j) {
  reseed(t * 7 + j + 90);
  const g = new T.Group(),
    k = [1, 0, 3][t];
  for (let i = 0; i < 9; i++) {
    const a = i * 2.4 + j,
      r = 0.28 + Math.sqrt(i) * 0.42;
    place(
      g,
      tree(i % 4 === 3 && t === 2 ? 0 : i % 5 === 4 && t === 1 ? 1 : k),
      Math.cos(a) * r * 1.25,
      Math.sin(a) * r * 0.9,
      rnd() * 6,
      0.9 + rnd() * 0.5,
    );
  }
  return g;
}
export function station(k) {
  const g = new T.Group(),
    W = '#e4e6e2',
    D = '#6c7a80',
    G = '#d2a740',
    P = '#2d5c86';
  const panel = (x, y, z, w = 1.5, h = 0.5, r = 0) => {
    const q = new T.Group();
    box(q, w, 0.03, h, P);
    for (let i = -2; i < 3; i++) box(q, 0.015, 0.035, h, '#9fb6c6', (i * w) / 5);
    q.rotation.z = r;
    q.position.set(x, y, z);
    g.add(q);
  };
  if (k === 0) {
    const t = new T.Mesh(new T.TorusGeometry(1.25, 0.2, 14, 60), M(W));
    t.rotation.x = Math.PI / 2;
    add(g, t, 0, 0.6, 0);
    const u = new T.Mesh(new T.TorusGeometry(1.25, 0.206, 8, 60, 6.283), M('#5f8f68'));
    u.rotation.x = Math.PI / 2;
    u.scale.set(0.93, 0.93, 0.8);
    add(g, u, 0, 0.62, 0);
    for (let i = 0; i < 4; i++) {
      const a = (i * Math.PI) / 2,
        m = cyl(g, 0.06, 0.06, 1.2, D, 0, 0, 0, 8);
      m.rotation.z = Math.PI / 2;
      m.rotation.y = a;
      m.position.set(Math.cos(a) * 0.6, 0.6, -Math.sin(a) * 0.6);
    }
    cyl(g, 0.24, 0.24, 1.3, W, 0, 0, 0, 16);
    cyl(g, 0.3, 0.3, 0.16, G, 0, 0.55, 0, 16);
    panel(-2.2, 0.6, 0);
    panel(2.2, 0.6, 0);
    cyl(g, 0.03, 0.03, 0.6, D, 0, 1.3, 0, 6);
  } // 居住環
  else if (k === 1) {
    cyl(g, 0.34, 0.34, 1.9, W, 0, 0, 0, 12);
    for (const y of [0.35, 0.95, 1.5]) cyl(g, 0.56, 0.56, 0.16, y > 1 ? G : D, 0, y, 0, 12);
    for (let i = 0; i < 3; i++) {
      const a = i * 2.094 + 0.5;
      box(g, 0.24, 0.2, 1.1, D, Math.cos(a) * 0.75, 0.9, Math.sin(a) * 0.75).rotation.y = -a + Math.PI / 2;
      cyl(g, 0.22, 0.22, 0.3, W, Math.cos(a) * 1.35, 0.82, Math.sin(a) * 1.35, 10);
    }
    cyl(g, 0.02, 0.02, 0.7, D, 0, 1.9, 0, 6);
    panel(-1.5, 1.45, 0.2, 1.1, 0.4, 0.1);
    panel(1.5, 1.45, 0.2, 1.1, 0.4, -0.1);
  } // 星港
  else if (k === 2) {
    const s = new T.Mesh(new T.SphereGeometry(0.55, 24, 16), M('#c99a62'));
    add(g, s, -0.5, 1.0, 0);
    const u = s.clone();
    u.position.x = 0.75;
    g.add(u);
    box(g, 2.6, 0.14, 0.3, D, 0.1, 0.93, 0);
    box(g, 0.7, 0.3, 0.6, W, 0.1, 1.05, 0);
    cyl(g, 0.05, 0.02, 1.3, D, 0.1, -0.3, 0, 6);
    panel(0, 1.65, 0, 1.6, 0.4);
  } // 採氣平台
  else {
    box(g, 1.7, 0.34, 0.4, W, 0, 0.5);
    for (const x of [-0.45, 0.1, 0.65]) {
      const c = cyl(g, 0.26, 0.26, 0.46, x > 0.5 ? G : D, x, 0.36, 0, 14);
      c.rotation.z = Math.PI / 2;
      c.position.y = 0.67;
    }
    const n = cyl(g, 0.3, 0.12, 0.4, D, -1.05, 0.47, 0, 14);
    n.rotation.z = -Math.PI / 2;
    n.position.y = 0.67;
    const c = cyl(g, 0.2, 0.05, 0.4, W, 1.05, 0.47, 0, 12);
    c.rotation.z = -Math.PI / 2;
    c.position.y = 0.67;
    panel(-0.2, 0.95, 0.55, 1.1, 0.5);
  } // 貨船
  return g;
}
