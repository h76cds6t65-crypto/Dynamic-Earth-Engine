/* 圖像：把「部件的樣子」畫成圖，再依工具換畫法。全部是程式畫的原創圖案。
   形象由部件決定，畫法由工具決定，兩件事分開（IMAGE_RULES.md）。
   Picture.draw(ctx, 圖案, 部件, 工具, x, y, 邊長, {bg}) */
const Picture = (() => {
  const PI = Math.PI,
    cos = Math.cos,
    sin = Math.sin,
    mix = (a, b, t) => a + (b - a) * t;
  let S = []; // 正在組的圖：{f 填色 | l 線, p 點列, c 顏色角色, w 線寬}
  const fill = (p, c = 'a') => (S.push({ f: 1, p, c }), p),
    line = (p, w = 3, c = 'k') => (S.push({ p, w, c }), p);
  const circ = (x, y, r, a0 = 0, a1 = 2 * PI, n = 30) => Array.from({ length: n + 1 }, (_, i) => [x + r * cos(mix(a0, a1, i / n)), y + r * sin(mix(a0, a1, i / n))]),
    ell = (x, y, a, b, t = 0, n = 30) => circ(0, 0, 1, 0, 2 * PI, n).map(([u, v]) => [x + a * u * cos(t) - b * v * sin(t), y + a * u * sin(t) + b * v * cos(t)]);
  // 通過各點的平滑曲線
  function curve(P, m = 9) {
    const o = [];
    for (let i = 0; i < P.length - 1; i++) {
      const a = P[Math.max(0, i - 1)],
        b = P[i],
        c = P[i + 1],
        d = P[Math.min(P.length - 1, i + 2)];
      for (let k = 0; k < m; k++) {
        const t = k / m,
          t2 = t * t,
          t3 = t2 * t;
        o.push([0, 1].map((j) => 0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t2 + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t3)));
      }
    }
    o.push(P.at(-1));
    return o;
  }
  const nor = (c, i) => {
    const a = c[Math.max(0, i - 1)],
      b = c[Math.min(c.length - 1, i + 1)],
      l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    return [-(b[1] - a[1]) / l, (b[0] - a[0]) / l];
  };
  // 粗細會變的管子：身體、尾巴、枝幹、羽毛都用它
  function tube(P, w, c = 'a', m = 9) {
    const q = P.length > 2 ? curve(P, m) : P.length === 2 ? Array.from({ length: 9 }, (_, i) => [mix(P[0][0], P[1][0], i / 8), mix(P[0][1], P[1][1], i / 8)]) : P,
      A = [],
      B = [];
    q.forEach((p, i) => {
      const n = nor(q, i),
        r = w(i / (q.length - 1));
      A.push([p[0] + n[0] * r, p[1] + n[1] * r]);
      B.unshift([p[0] - n[0] * r, p[1] - n[1] * r]);
    });
    fill([...A, ...B], c);
    return q;
  }
  const taper = (a, b) => (t) => mix(a, b, t),
    belly = (a, b, c) => (t) => (t < 0.5 ? mix(a, b, sin(t * PI)) : mix(c, b, sin(t * PI)));
  // 葉、羽、花瓣：兩頭尖
  function leaf(x, y, t, L, w, c = 'b', rib = true) {
    const A = [],
      B = [];
    for (let i = 0; i <= 10; i++) {
      const u = i / 10,
        r = w * sin(PI * Math.pow(u, 0.8));
      A.push([x + L * u * cos(t) - r * sin(t), y + L * u * sin(t) + r * cos(t)]);
      B.unshift([x + L * u * cos(t) + r * sin(t), y + L * u * sin(t) - r * cos(t)]);
    }
    fill([...A, ...B], c);
    if (rib) line([[x + L * 0.12 * cos(t), y + L * 0.12 * sin(t)], [x + L * 0.8 * cos(t), y + L * 0.8 * sin(t)]], 1.8);
  }
  const spiral = (x, y, r, n, a = 0, d = 1, w = 3, c = 'k') => line(Array.from({ length: Math.round(n * 16) + 1 }, (_, i) => [x + r * (i / (n * 16)) * cos(a + (d * i * PI) / 8), y + r * (i / (n * 16)) * sin(a + (d * i * PI) / 8)]), w, c);
  // 火舌：從根部甩出去的尖
  const flame = (x, y, t, L, w, d = 1, c = 'c') => tube([[x, y], [x + L * 0.45 * cos(t - d * 0.35), y + L * 0.45 * sin(t - d * 0.35)], [x + L * cos(t + d * 0.25), y + L * sin(t + d * 0.25)]], (u) => w * (1 - u) * (0.7 + 0.6 * sin(u * PI)) + 0.4, c, 6);
  const cloud = (x, y, s, c = 'b') => {
    for (const [a, b, r] of [[-24, 4, 11], [-8, -3, 14], [11, 1, 12], [27, 6, 9]]) fill(circ(x + a * s, y + b * s, r * s), c);
    fill([[x - 40 * s, y + 15 * s], [x - 34 * s, y + 5 * s], [x + 36 * s, y + 5 * s], [x + 48 * s, y + 13 * s], [x + 30 * s, y + 16 * s]], c);
    spiral(x - 22 * s, y + 4 * s, 7 * s, 1.4, 0, 1, 2.2);
    spiral(x - 5 * s, y - 3 * s, 9 * s, 1.5, 0, 1, 2.4);
    spiral(x + 15 * s, y + 2 * s, 7 * s, 1.4, 0, 1, 2.2);
  };
  const waves = (y, n = 5, x0 = 24, x1 = 176) => {
    const w = (x1 - x0) / n;
    for (let i = 0; i < n; i++) {
      const x = x0 + w * (i + 0.5);
      for (const r of [w * 0.5, w * 0.31, w * 0.13]) {
        if (r === w * 0.5) fill([...circ(x, y, r, PI, 2 * PI, 16)], 'b');
        line(circ(x, y, r - 1, PI, 2 * PI, 14), 2.4);
      }
    }
  };
  const lotus = (x, y, r, c = 'c') => {
    for (const a of [-2.6, -0.55, -2.15, -1, -PI / 2]) leaf(x, y, a, r * (a === -PI / 2 ? 1.12 : 1), r * 0.27, c);
    fill(ell(x, y + 1, r * 0.42, r * 0.16), 'b');
  };
  const rosette = (x, y, r, n = 8) => {
    for (let i = 0; i < n; i++) leaf(x, y, (i / n) * 2 * PI - PI / 2, r, r * 0.27, 'c');
    fill(circ(x, y, r * 0.27), 'b');
    for (let i = 0; i < 6; i++) fill(circ(x + r * 0.14 * cos(i * 1.047), y + r * 0.14 * sin(i * 1.047), r * 0.035, 0, 2 * PI, 8), 'k');
  };
  const peaks = (y, s = 1, c = 'b') => {
    fill([[100 - 70 * s, y], [100 - 42 * s, y - 30 * s], [100 - 26 * s, y - 14 * s], [100, y - 44 * s], [100 + 26 * s, y - 14 * s], [100 + 42 * s, y - 30 * s], [100 + 70 * s, y]], c);
    for (const [a, h] of [[-42, 30], [0, 44], [42, 30]]) line([[100 + (a - 13) * s, y - (h - 17) * s], [100 + a * s, y - (h - 8) * s], [100 + (a + 13) * s, y - (h - 17) * s]], 2.6);
  };
  const eye = (x, y, r) => {
    fill(circ(x, y, r, 0, 2 * PI, 14), 'w');
    fill(circ(x + r * 0.15, y, r * 0.55, 0, 2 * PI, 12), 'k');
  };
  // 小鳥剪影，給太陽和樹頂用
  function crow(x, y, s, legs = 2, c = 'k') {
    tube([[x - 17 * s, y + 5 * s], [x - 5 * s, y + 2 * s], [x + 8 * s, y - 5 * s], [x + 12 * s, y - 13 * s]], (t) => s * (t < 0.55 ? mix(2, 9, t / 0.55) : mix(9, 4.5, (t - 0.55) / 0.45)), c, 7);
    fill(circ(x + 12 * s, y - 14 * s, 5.4 * s, 0, 2 * PI, 14), c);
    fill([[x + 16 * s, y - 17 * s], [x + 25 * s, y - 13 * s], [x + 16 * s, y - 11 * s]], c);
    fill([[x - 13 * s, y + 7 * s], [x - 31 * s, y - 1 * s], [x - 29 * s, y + 5 * s], [x - 33 * s, y + 9 * s], [x - 14 * s, y + 9 * s]], c);
    for (let i = 0; i < legs; i++) {
      const a = x + (legs === 1 ? 0 : legs === 2 ? [-3, 5][i] : [-7, 0, 7][i]) * s;
      line([[a, y + 7 * s], [a - 1 * s, y + 20 * s], [a + 5 * s, y + 20 * s]], 2.6 * s, c);
    }
  }
  // 一扇翅膀：根部在 (x,y)，往 t 方向展開
  function wing(x, y, t, L, d = 1, n = 6) {
    for (let k = 0; k < 2; k++)
      for (let i = 0; i < n; i++) {
        const u = i / (n - 1),
          a = t + d * mix(-0.12, 1.2, u);
        leaf(x + L * 0.1 * k * cos(a), y + L * 0.1 * k * sin(a), a, L * mix(1, 0.62, u) * (k ? 0.56 : 1), L * 0.1, k ? 'c' : 'b');
      }
  }

  /* ---------- 日 ---------- */
  function sun([disc, ray, inn, leg, wg, base]) {
    const R = wg ? 34 : ray > 1 ? 43 : 52,
      x = 100,
      y = base ? 84 : 100;
    if (wg) {
      for (const d of [-1, 1])
        for (let k = 0; k < 3; k++) for (let i = 0; i < 6; i++) leaf(x + d * (R - 4), y - 2 + k * 5, d > 0 ? 0.02 + i * 0.115 + k * 0.1 : PI - 0.02 - i * 0.115 - k * 0.1, 62 - k * 17 - i * 3.5, 4.6, k % 2 ? 'c' : 'b', k === 0);
    }
    if (ray === 1) for (let i = 0; i < 14; i++) tube([[x + (R + 5) * cos((i * PI) / 7), y + (R + 5) * sin((i * PI) / 7)], [x + (R + 21) * cos((i * PI) / 7), y + (R + 21) * sin((i * PI) / 7)]], () => 3.2, 'a');
    if (ray === 2)
      for (let i = 0; i < 16; i++) {
        const a = (i * PI) / 8 - PI / 2,
          r = R + (i % 2 ? 26 : 42);
        fill([[x + (R + 3) * cos(a - 0.17), y + (R + 3) * sin(a - 0.17)], [x + r * cos(a), y + r * sin(a)], [x + (R + 3) * cos(a + 0.17), y + (R + 3) * sin(a + 0.17)]], i % 2 ? 'c' : 'a');
      }
    if (ray === 3) for (let i = 0; i < 12; i++) flame(x + R * 0.97 * cos((i * PI) / 6), y + R * 0.97 * sin((i * PI) / 6), (i * PI) / 6 + 0.5, i % 2 ? 34 : 42, 7.5, 1, i % 2 ? 'c' : 'a');
    if (disc === 1) {
      fill(circ(x, y, R, 0, 2 * PI, 44), 'a');
      fill(circ(x, y, R * 0.8, 0, 2 * PI, 40), 'g');
      if (!inn) fill(circ(x, y, R * 0.25), 'a');
    } else fill(circ(x, y, R, 0, 2 * PI, 44), 'a');
    if (disc === 2) for (const r of [0.86, 0.68].concat(inn ? [] : [0.46, 0.22])) line(circ(x, y, R * r, 0, 2 * PI, 36), 3);
    if (disc === 3) {
      if (inn) line(circ(x, y, R * 0.86, 0, 2 * PI, 40), 2.6);
      else for (let i = 0; i < 4; i++) line(Array.from({ length: 16 }, (_, k) => [x + R * 0.94 * (k / 15) * cos((i * PI) / 2 + k * 0.17), y + R * 0.94 * (k / 15) * sin((i * PI) / 2 + k * 0.17)]), 5);
    }
    if (disc === 4) {
      line(circ(x, y, R * 0.8, 0, 2 * PI, 40), 3.4);
      const r0 = inn ? 0.62 : 0.2;
      for (let i = 0; i < 8; i++) line([[x + R * r0 * cos((i * PI) / 4), y + R * r0 * sin((i * PI) / 4)], [x + R * 0.8 * cos((i * PI) / 4), y + R * 0.8 * sin((i * PI) / 4)]], i % 2 ? 3 : 5);
      if (!inn) fill(circ(x, y, R * 0.18), 'k');
    }
    const ik = disc === 1 ? 'd' : 'k'; // 空心的輪，裡面要用看得見的顏色
    if (inn === 1) crow(x + 1, y + 1, R / 40, leg ? 3 : 2, ik);
    if (inn === 2) {
      for (const d of [-1, 1]) {
        eye(x + d * R * 0.35, y - R * 0.12, R * 0.15);
        line([[x + d * R * 0.6, y - R * 0.32], [x + d * R * 0.34, y - R * 0.44], [x + d * R * 0.1, y - R * 0.3]], 3.6, ik);
      }
      line([[x, y - R * 0.22], [x - R * 0.09, y + R * 0.2], [x + R * 0.1, y + R * 0.2]], 3, ik);
      line(circ(x, y + R * 0.22, R * 0.34, 0.35, PI - 0.35, 12), 4, ik);
    }
    if (inn === 3) rosette(x, y, R * 0.74);
    if (inn === 4) S.push({ t: '日', x, y, s: R * 1.24, c: ik });
    if (base === 1) for (const [a, b, s] of [[58, 160, 0.72], [138, 164, 0.72], [99, 172, 0.85]]) cloud(a, b, s);
    if (base === 2) peaks(186, 1.1);
    if (base === 3) {
      tube([[26, 146], [54, 170], [100, 176], [146, 170], [176, 142]], (t) => 9 * sin(PI * mix(0.1, 0.9, t)), 'b');
      line([[52, 168], [100, 174], [148, 168]], 2.4);
      for (const a of [66, 100, 134]) line([[a, 166], [a, 150]], 3.4);
    }
  }

  /* ---------- 鳥 ---------- */
  function bird([crest, beak, neck, wg, tail, leg, skin, hold]) {
    const lift = tail === 2 || tail === 3 ? 4 : 0,
      hx = neck ? 146 : 142,
      hy = (neck ? 44 : 68) + lift;
    // 尾
    const T = [70, 124 + lift];
    if (tail === 0) for (let i = 0; i < 4; i++) leaf(T[0] + 4, T[1] - 2, PI - 0.42 + i * 0.2, 38, 6.5, i % 2 ? 'c' : 'b');
    const plume = (P, w, e) => {
      const q = tube(P, (t) => w * (0.5 + 0.7 * sin(t * PI * 0.8)), 'b');
      line(q.slice(2, -3), 1.8);
      if (e) {
        const p = q.at(-1);
        fill(circ(p[0], p[1], 11), 'c');
        fill(circ(p[0], p[1], 6.2), 'a');
        fill(circ(p[0], p[1], 3), 'k');
      } else spiral(q.at(-1)[0], q.at(-1)[1], 8, 1.2, 0, 1, 3.4, 'b');
    };
    if (tail === 1) plume([[T[0] + 8, T[1]], [44, 134], [22, 108], [26, 72], [44, 62]], 6);
    if (tail === 2) {
      plume([[T[0] + 8, T[1] - 4], [46, 116], [26, 86], [32, 46], [54, 36]], 5.6);
      plume([[T[0] + 8, T[1]], [42, 130], [16, 112], [12, 80], [24, 68]], 5.6);
      plume([[T[0] + 8, T[1] + 4], [48, 146], [22, 148], [10, 134]], 5.2);
    }
    if (tail === 3) for (const [a, L] of [[-2.05, 88], [-2.38, 94], [-2.7, 94], [-3.02, 88], [-3.34, 78], [-3.62, 66]]) plume([[T[0] + 8, T[1]], [T[0] + 4 + L * 0.5 * cos(a + 0.1), T[1] + L * 0.5 * sin(a + 0.1)], [T[0] + L * cos(a), T[1] + L * sin(a)]], 3.6, 1);
    if (tail === 4) {
      tube([[T[0] + 8, T[1] - 2], [44, 126], [14, 112]], (t) => mix(9, 1.5, t), 'b');
      tube([[T[0] + 8, T[1] + 2], [46, 138], [18, 146]], (t) => mix(9, 1.5, t), 'b');
    }
    // 腳
    const n = [2, 3, 1][leg];
    for (let i = 0; i < n; i++) {
      const a = 100 + (n === 1 ? 0 : n === 2 ? [-10, 12][i] : [-18, 0, 18][i]);
      tube([[a, 134 + lift], [a - 3, 156], [a + 1, 177]], () => 2.6, 'd');
      for (const [u, v] of [[14, 4], [9, 8], [-8, 6]]) tube([[a + 1, 176], [a + 1 + u, 176 + v]], taper(2.2, 1), 'd');
    }
    // 展翼的後翅
    if (wg) wing(92, 104 + lift, -2.15, 68, 1, 6);
    // 身和頸
    const nk = neck ? [[74, 124], [96, 122], [122, 112], [128, 84], [126, 62], [hx - 4, hy + 2 - lift]] : [[74, 124], [94, 122], [118, 108], [130, 86], [hx - 2, hy + 4 - lift]];
    const q = tube(nk.map(([a, b]) => [a, b + lift]), (t) => (t < 0.32 ? mix(9, 23, sin((t / 0.32) * PI * 0.5)) : mix(23, 7, Math.min(1, (t - 0.32) / (neck ? 0.38 : 0.62)))), 'a');
    fill(circ(hx, hy, 11.5), 'a');
    // 喙
    if (beak === 0) fill([[hx + 8, hy - 6], [hx + 25, hy + 1], [hx + 8, hy + 6]], 'd');
    if (beak === 1) fill([[hx + 6, hy - 8], [hx + 20, hy - 6], [hx + 26, hy + 3], [hx + 22, hy + 13], [hx + 18, hy + 4], [hx + 7, hy + 6]], 'd');
    if (beak === 2) fill([[hx + 8, hy - 5], [hx + 44, hy + 5], [hx + 8, hy + 5]], 'd');
    eye(hx + 3, hy - 2, 3.8);
    // 冠
    const cx = hx - 2,
      cy = hy - 9;
    if (crest === 1) tube([[cx, cy + 2], [cx - 6, cy - 12], [cx - 18, cy - 16]], taper(3.6, 1.2), 'c');
    if (crest === 2) for (const a of [-1.15, -1.72, -2.3]) {
      const e = [cx + 27 * cos(a), cy + 27 * sin(a)];
      tube([[cx, cy + 2], e], () => 1.7, 'c');
      fill(circ(e[0], e[1], 5), 'c');
    }
    if (crest === 3) for (const [a, b, r] of [[6, -1, 6.5], [-2, -5, 7], [-10, -1, 6]]) fill(circ(cx + a, cy + b, r), 'c');
    if (crest === 4) for (let i = 0; i < 5; i++) flame(cx + 5 - i * 3, cy + 3, -1.05 - i * 0.32, 25 - i, 5.4, -1, i % 2 ? 'b' : 'c');
    // 身紋
    if (skin === 1) for (let r = 0; r < 4; r++) for (let i = 0; i < 5 - (r > 2); i++) line(circ(78 + i * 11 + (r % 2) * 5, 110 + r * 7.4 + lift - i * 1.7, 5.6, 0.2, PI - 0.2, 7), 2);
    if (skin === 2) {
      spiral(98, 116 + lift, 14, 1.8, 0.4, 1, 3.6);
      spiral(122, 98 + lift, 7.5, 1.3, 1, -1, 2.8);
    }
    // 收著的翼
    if (!wg && skin !== 2) {
      for (let i = 0; i < 4; i++) leaf(110 - i * 2, 107 + i * 5 + lift, PI - 0.18 - i * 0.05, 56 - i * 7, 6.2, i % 2 ? 'c' : 'b');
    }
    if (wg) wing(102, 108 + lift, -1.98, 78, 1, 7);
    if (hold === 1) {
      tube([[hx + 12, hy + 3], [hx + 24, hy + 12], [hx + 30, hy + 26]], () => 1.8, 'd');
      for (const [a, b, t] of [[20, 9, -0.5], [25, 15, 2.3], [28, 21, 0.1], [30, 27, 1.7]]) leaf(hx + a, hy + b, t, 13, 4, 'b', false);
    }
    if (hold === 2) {
      fill(circ(hx + 27, hy + 9, 9), 'c');
      line(circ(hx + 27, hy + 9, 5, 0, 2 * PI, 16), 2);
    }
    if (hold === 3) {
      line([[hx + 18, hy + 3], [hx + 22, hy + 20]], 2.4, 'd');
      fill([[hx + 8, hy + 20], [hx + 36, hy + 20], [hx + 36, hy + 48], [hx + 8, hy + 48]], 'c');
      line([[hx + 14, hy + 26], [hx + 30, hy + 26], [hx + 30, hy + 34], [hx + 14, hy + 34], [hx + 14, hy + 42], [hx + 30, hy + 42]], 2.4);
    }
  }

  /* ---------- 水獸 ---------- */
  function beast([head, horn, body, skin, leg, claw, mane, wg, tail, hold]) {
    const B = [
        Array.from({ length: 9 }, (_, i) => { const a = mix(0.62, 5.55, i / 8); return [94 + 47 * cos(a), 104 + 47 * sin(a)]; }),
        [[40, 150], [70, 172], [112, 164], [124, 134], [98, 112], [70, 92], [78, 58], [112, 46], [138, 56]],
        [[16, 74], [22, 112], [50, 132], [78, 112], [90, 82], [114, 72], [130, 92], [146, 96], [158, 72]],
        [[46, 98], [62, 104], [96, 104], [122, 96], [138, 76], [150, 60]],
      ][body],
      W = [(t) => mix(4, 17, Math.min(1, t * 1.7)), (t) => mix(3, 14, Math.min(1, t * 2)) - (t > 0.75 ? (t - 0.75) * 10 : 0), (t) => mix(3, 13, Math.min(1, t * 2.2)) - (t > 0.8 ? (t - 0.8) * 12 : 0), (t) => (t < 0.55 ? mix(15, 20, sin((t / 0.55) * PI)) : mix(16, 9, (t - 0.55) / 0.45))][body],
      C = curve(B, 9),
      at = (t) => {
        const i = Math.round(t * (C.length - 1));
        return [C[i], nor(C, i)];
      },
      H = B.at(-1),
      ha = [0.55, 0.15, -0.05, 0.12][body],
      hs = [1.02, 0.95, 0.88, 0.95][body],
      nC = claw + 3;
    // 四條腿：遠的先畫
    const limb = (t, d, c, L = 30) => {
      const [p, n] = at(t),
        s = n[1] > 0 ? 1 : -1,
        w = W(t),
        a = [p[0] + n[0] * s * w * 0.5, p[1] + n[1] * s * w * 0.5],
        k = [a[0] + d * 12, a[1] + L * 0.52],
        f = [a[0] + d * 5, a[1] + L];
      tube([a, k, f], taper(7.5, 3.6), c);
      for (let i = 0; i < nC; i++) {
        const g = mix(-0.35, 2.5, nC === 1 ? 0.5 : i / (nC - 1));
        tube([f, [f[0] + 13 * cos(g), f[1] + 11 * sin(g)]], taper(2.7, 0.7), 'd');
      }
    };
    const LP = [[0.28, 0.66], [0.3, 0.76], [0.3, 0.68], [0.1, 0.5]][body];
    if (body === 3) {
      for (const [x, d] of [[54, -1], [116, 1]]) foot(x + 9, 110, 'b');
    } else if (leg === 2) for (const t of LP) limb(t + 0.09, 1, 'b', 27);
    function foot(x, y, c) {
      tube([[x, y], [x - 2, y + 28], [x + 2, y + 56]], taper(9, 5), c);
      for (let i = 0; i < nC; i++) tube([[x + 1, y + 55], [x + 1 + mix(-9, 15, i / (nC - 1)), y + 65]], taper(2.8, 0.9), 'd');
    }
    // 尾端
    const [t0] = at(0),
      tn = Math.atan2(C[0][1] - C[3][1], C[0][0] - C[3][0]);
    if (body === 3) {
      const e = tube([[44, 96], [24, 84], [18, 58], [32, 44]], taper(6, 2.6), 'a').at(-1);
      if (tail === 1) for (const a of [-1.9, -0.6]) leaf(e[0], e[1], a, 24, 7, 'c');
      if (tail === 2) for (const a of [-2.2, -1.5, -0.8]) flame(e[0], e[1], a, 24, 6);
    } else {
      if (tail === 1) for (const a of [-0.75, 0, 0.75]) leaf(t0[0], t0[1], tn + a, a ? 27 : 19, 6.5, 'c');
      if (tail === 2) for (const a of [-0.8, 0, 0.8]) flame(t0[0], t0[1], tn + a, a ? 25 : 31, 6.5, a < 0 ? -1 : 1);
    }
    if (wg && body !== 0) {
      const [p] = at(body === 3 ? 0.62 : body === 1 ? 0.8 : 0.62);
      wing(p[0] - 2, p[1] - 6, -2.35, 58, 1, 6);
    }
    tube(B, W, 'a');
    // 背上的鬃
    if (mane === 2) for (let i = 0; i < 9; i++) {
      const [p, n] = at(mix(0.18, 0.86, i / 8)),
        s = body === 0 ? 1 : n[1] > 0 ? -1 : 1,
        w = W(mix(0.18, 0.86, i / 8));
      if (body === 3 && i < 3) continue;
      flame(p[0] + n[0] * s * w * 0.8, p[1] + n[1] * s * w * 0.8, Math.atan2(n[1] * s, n[0] * s) - 0.5, 15, 4.6, 1);
    }
    // 身紋
    const N = [11, 14, 13, 8][body];
    for (let i = 1; i < N && skin; i++) {
      const t = mix(0.1, 0.9, i / N),
        [p, n] = at(t),
        w = W(t) * 0.74,
        d = [n[1], -n[0]];
      if (skin === 1) {
        const k = w * 0.62;
        line([[p[0] + n[0] * w, p[1] + n[1] * w], [p[0] + d[0] * k, p[1] + d[1] * k], [p[0] - n[0] * w, p[1] - n[1] * w], [p[0] - d[0] * k, p[1] - d[1] * k], [p[0] + n[0] * w, p[1] + n[1] * w]], 2.2);
      } else for (const u of [-0.62, 0, 0.62]) {
        const o = u ? 0 : 0.5,
          c = [p[0] + n[0] * w * u + d[0] * o * 7, p[1] + n[1] * w * u + d[1] * o * 7],
          a = Math.atan2(d[1], d[0]);
        line(circ(c[0], c[1], w * 0.38, a - 1.5, a + 1.5, 7), 2);
      }
    }
    // 近的腿
    if (body === 3) for (const x of [54, 116]) foot(x, 110, 'a');
    else if (leg) for (const t of LP) limb(t, -1, 'a');
    // 頭：先在自己的座標畫，再轉到身體末端
    const k0 = S.length,
      X = (x, y) => [x, y];
    if (mane) {
      if (mane === 2) for (let i = 0; i < 5; i++) flame(-10, -4 + i * 4, PI + 0.75 - i * 0.42, 27, 6, i > 2 ? -1 : 1);
    }
    if (horn === 1) for (const d of [0, 7]) tube([[-6 + d, -9], [-14 + d, -23], [-24 + d, -28]], taper(4, 1), 'd');
    if (horn === 2) for (const d of [0, 11]) {
      tube([[-6 + d, -9], [-11 + d, -27]], () => 3.2, 'd');
      fill(ell(-12 + d, -32, 7.6, 6.2, -0.3), 'd');
    }
    if (horn === 3) for (const d of [0, 9]) {
      tube([[-5 + d, -9], [-12 + d, -26], [-27 + d, -38]], taper(3.4, 1.3), 'd');
      tube([[-10 + d, -21], [-2 + d, -36]], taper(2.6, 1.1), 'd');
      tube([[-17 + d, -31], [-15 + d, -44]], taper(2.3, 1), 'd');
    }
    if (head === 0) {
      fill([...curve([[-14, -11], [4, -14], [24, -7], [33, 2], [24, 9], [2, 12], [-14, 11]], 5)], 'a');
      line([[33, 3], [44, 3], [50, -2]], 2.4, 'c');
      line([[44, 3], [50, 8]], 2.4, 'c');
      line([[30, 4], [14, 5]], 2.4);
      eye(7, -4, 4.6);
    }
    if (head === 1) {
      fill(curve([[-14, -12], [2, -15], [14, -9], [46, -7], [50, -1], [16, 2], [-14, 6]], 5), 'a');
      fill(curve([[-14, 4], [10, 7], [44, 11], [42, 16], [8, 16], [-14, 13]], 5), 'a');
      for (let i = 0; i < 5; i++) fill([[17 + i * 6, 1], [20 + i * 6, 8], [23 + i * 6, 0]], 'w');
      fill(circ(46, -8, 3.6), 'a');
      eye(3, -8, 5);
    }
    if (head === 2) {
      fill([[-4, -11], [-9, -25], [3, -14]], 'a');
      fill(curve([[-14, -11], [4, -14], [22, -5], [40, 0], [44, 9], [36, 15], [16, 12], [-2, 15], [-15, 12]], 5), 'a');
      line([[43, 9], [29, 9]], 2.4);
      fill(circ(38, 4, 2.2, 0, 2 * PI, 8), 'k');
      eye(9, -3, 4.6);
      if (mane !== 2) for (let i = 0; i < 4; i++) flame(-8 - i * 2, -8 + i * 5, PI + 0.35, 15, 4, 1);
    }
    if (head === 3) {
      fill(circ(2, 0, 18), 'a');
      tube([[14, 4], [31, 10], [36, 29], [50, 32], [56, 22]], taper(8, 3), 'a');
      tube([[13, 10], [25, 20], [38, 17]], taper(3.6, 1), 'w');
      fill(ell(-8, 1, 10, 14, 0.2), 'b');
      line(ell(-8, 1, 6, 9, 0.2), 2);
      eye(9, -6, 4);
    }
    if (head === 4) {
      if (mane !== 2) for (let i = 0; i < 9; i++) leaf(-1, 0, 1.1 + i * 0.5, 27, 5, 'c', false);
      fill(circ(4, 0, 16), 'a');
      fill(curve([[8, -8], [26, -5], [31, 4], [24, 13], [6, 13]], 5), 'a');
      fill(circ(29, -1, 3.6), 'k');
      line([[29, 6], [16, 7]], 2.4);
      fill(circ(-3, -14, 5), 'a');
      eye(10, -5, 4.2);
    }
    if (mane) {
      tube([[26, 6], [38, 20], [30, 38], [42, 48]], taper(2.4, 1), 'c');
      tube([[20, 9], [22, 28], [10, 42], [16, 54]], taper(2.4, 1), 'c');
    }
    for (let i = k0; i < S.length; i++) {
      const M = ([a, b]) => X(H[0] + hs * (a * cos(ha) - b * sin(ha)), H[1] + hs * (a * sin(ha) + b * cos(ha)));
      S[i].p = S[i].p.map(M);
    }
    if (hold === 1) {
      const p = [[162, 160], [176, 100], [184, 112], [184, 118]][body];
      const z = [[170, 164], [172, 118], [180, 128], [182, 128]][body];
      fill(circ(z[0] - 4, z[1], 10.5), 'c');
      spiral(z[0] - 4, z[1], 7, 1.2, 0, 1, 2);
      for (const a of [-1.9, -1.2]) flame(z[0] - 4, z[1] - 9, a, 15, 4, 1);
      void p;
    }
    if (hold === 2) for (const [a, b, s] of body === 2 ? [[60, 172, 0.8], [140, 160, 0.72]] : [[46, 186, 0.7], [150, 182, 0.7]]) cloud(a, b, s);
  }

  /* ---------- 獅 ---------- */
  function lion([head, mane, pose, wg, tail, foot, bell]) {
    const up = foot === 3 ? -16 : 0,
      hx = pose ? 122 : 140,
      hy = (pose ? 62 : 72) + up,
      R = 25;
    // 尾
    const te = pose ? tube([[56, 150 + up], [32, 140 + up], [26, 106 + up], [42, 88 + up]], taper(5.6, 3.4), 'a').at(-1) : tube([[46, 104 + up], [24, 92 + up], [20, 60 + up], [36, 46 + up]], taper(5.6, 3.4), 'a').at(-1);
    if (tail === 0) leaf(te[0] - 2, te[1] + 3, -0.9, 25, 8, 'c');
    if (tail === 1) for (let i = 0; i < 5; i++) flame(te[0], te[1] + 2, -2.5 + i * 0.46, 30, 7.5, i > 2 ? 1 : -1);
    if (tail === 2) {
      fill(ell(te[0] + 6, te[1] - 2, 10, 5.6, -0.4), 'c');
      line([[te[0] + 15, te[1] - 6], [te[0] + 23, te[1] - 9]], 2.2, 'c');
      eye(te[0] + 8, te[1] - 5, 2.4);
    }
    const paw = (x, y, c) => {
      fill(ell(x + 4, y, 12, 6.6), c);
      for (const d of [1, 7]) line([[x + d, y + 1], [x + d + 1, y + 6]], 2);
    };
    if (pose) {
      tube([[118, 108 + up], [120, 140 + up], [122, 168 + up]], taper(10, 7), 'b');
      paw(122, 171 + up, 'b');
      if (wg) wing(94, 108 + up, -2.45, 66, 1, 6);
      tube([[62, 152 + up], [78, 130 + up], [100, 106 + up], [116, 84 + up]], (t) => mix(26, 21, t), 'a');
      fill(ell(74, 146 + up, 28, 25, -0.35), 'a');
      line(circ(77, 145 + up, 19, 3.5, 6.0, 14), 2.6);
      paw(92, 171 + up, 'a');
      tube([[104, 104 + up], [104, 138 + up], [106, 166 + up]], taper(12, 7.5), 'a');
      paw(107, 171 + up, 'a');
    } else {
      for (const x of [64, 128]) {
        tube([[x, 112 + up], [x - 3, 140 + up], [x + 3, 164 + up]], taper(11, 6.4), 'b');
        paw(x + 3, 169 + up, 'b');
      }
      if (wg) wing(104, 96 + up, -2.35, 62, 1, 6);
      tube([[46, 106 + up], [76, 108 + up], [104, 102 + up], [132, 88 + up]], (t) => mix(20, 23, sin(t * PI)), 'a');
      for (const x of [50, 112]) {
        tube([[x, 112 + up], [x - 4, 140 + up], [x + 4, 166 + up]], taper(12, 7), 'a');
        paw(x + 4, 171 + up, 'a');
      }
    }
    // 鬃
    if (mane === 0) for (let i = 0; i < 18; i++) leaf(hx, hy, (i / 18) * 2 * PI, i % 2 ? 41 : 46, 6, i % 2 ? 'c' : 'b', false);
    if (mane === 1) for (let r = 0; r < 2; r++) for (let i = 0; i < 12; i++) {
      const a = (i / 12) * 2 * PI + r * 0.26,
        q = 38 - r * 11;
      fill(circ(hx + q * cos(a), hy + q * sin(a), 8.4, 0, 2 * PI, 14), r ? 'c' : 'b');
      spiral(hx + q * cos(a), hy + q * sin(a), 5.8, 1.1, a, 1, 2);
    }
    if (mane === 2) for (let i = 0; i < 14; i++) flame(hx + 18 * cos((i * PI) / 7), hy + 18 * sin((i * PI) / 7), (i * PI) / 7 - 0.5, 33, 8.5, -1, i % 2 ? 'c' : 'b');
    // 臉
    if (head !== 1 && head !== 3) for (const d of [-1, 1]) {
      fill(circ(hx + d * 18, hy - 19, 7.5), 'a');
      fill(circ(hx + d * 18, hy - 19, 3.6), 'k');
    }
    if (head === 1) for (const d of [-1, 1]) fill(curve([[hx + d * 14, hy - 21], [hx + d * 33, hy - 17], [hx + d * 34, hy + 4], [hx + d * 24, hy - 2]], 5), 'b');
    fill(head === 3 ? ell(hx, hy + 1, 21, 26) : ell(hx, hy, R, R * 0.96), 'a');
    if (head === 0) {
      for (const d of [-1, 1]) {
        eye(hx + d * 10.5, hy - 5, 4.2);
        line([[hx + d * 17, hy - 12], [hx + d * 9, hy - 13], [hx + d * 5, hy - 7], [hx + d * 4.5, hy + 5]], 2.4);
      }
      fill([[hx - 7, hy + 5], [hx + 7, hy + 5], [hx, hy + 12]], 'k');
      line([[hx - 12, hy + 15], [hx - 4, hy + 19], [hx, hy + 13], [hx + 4, hy + 19], [hx + 12, hy + 15]], 2.6);
    }
    if (head === 1) {
      for (const d of [-1, 1]) {
        eye(hx + d * 11, hy - 6, 6.6);
        flame(hx + d * 5, hy - 13, d > 0 ? -0.45 : PI + 0.45, 18, 4.6, -d, 'c');
      }
      fill(ell(hx, hy + 3, 7.5, 5), 'k');
      fill(curve([[hx - 19, hy + 9], [hx, hy + 12], [hx + 19, hy + 9], [hx + 13, hy + 20], [hx, hy + 23], [hx - 13, hy + 20], [hx - 19, hy + 9]], 5), 'k');
      for (let i = 0; i < 5; i++) fill([[hx - 14 + i * 6, hy + 11], [hx - 11 + i * 6, hy + 17], [hx - 8 + i * 6, hy + 11]], 'w');
    }
    if (head === 2) {
      for (const d of [-1, 1]) {
        eye(hx + d * 10.5, hy - 4, 4.6);
        for (const [a, b] of [[23, 2], [22, 8], [18, 14]]) line([[hx + d * a, hy + b], [hx + d * (a - 9), hy + b - 1]], 2.8);
      }
      for (const [y, w] of [[-20, 6], [-15.5, 5], [-11, 7]]) line([[hx - w, hy + y], [hx + w, hy + y]], 2.6);
      line([[hx, hy - 20], [hx, hy - 11]], 2.6);
      fill([[hx - 5, hy + 5], [hx + 5, hy + 5], [hx, hy + 10]], 'k');
      line(circ(hx, hy + 7, 10, 0.5, PI - 0.5, 10), 2.6);
    }
    if (head === 3) {
      for (let i = 0; i < 6; i++) fill(circ(hx - 17.5 + i * 7, hy - 19 - (i > 0 && i < 5 ? 3 : 0), 5.6, 0, 2 * PI, 12), 'b');
      for (const d of [-1, 1]) {
        eye(hx + d * 8.6, hy - 3, 3.8);
        line(circ(hx + d * 8.6, hy - 5, 6.6, PI + 0.4, 2 * PI - 0.4, 8), 2.2);
      }
      line([[hx, hy - 3], [hx - 3, hy + 7], [hx + 3, hy + 7]], 2);
      line(circ(hx, hy + 8, 7, 0.4, PI - 0.4, 8), 2.6);
      for (let i = 0; i < 4; i++) line([[hx - 9 + i * 6, hy + 19], [hx - 8 + i * 5.4, hy + 34]], 3, 'b');
    }
    if (bell) {
      tube([[hx - 22, hy + 25], [hx - 4, hy + 33], [hx + 18, hy + 27]], () => 4, 'c');
      fill(circ(hx - 3, hy + 40, 7.4), 'c');
      line([[hx - 3, hy + 40], [hx - 3, hy + 47]], 2.2);
    }
    if (foot === 1) {
      const bx = pose ? 146 : 156,
        by = 166;
      fill(circ(bx, by, 16), 'c');
      for (const a of [0, 1.05, 2.1]) line([[bx - 13 * cos(a), by - 13 * sin(a)], [bx + 13 * cos(a), by + 13 * sin(a)]], 2.2);
      line(circ(bx, by, 7, 0, 2 * PI, 14), 2.2);
    }
    if (foot === 2) {
      const bx = pose ? 152 : 160,
        by = 164;
      tube([[bx - 16, by + 6], [bx, by + 2], [bx + 8, by - 6]], () => 8.5, 'c');
      for (const d of [-14, -2, 6]) line([[bx + d, by + 8], [bx + d, by + 17]], 4.4, 'c');
      fill(circ(bx + 10, by - 11, 9.5), 'c');
      for (const d of [-7, 7]) fill(circ(bx + 10 + d, by - 19, 3.6), 'c');
      for (const d of [-3.4, 3.4]) fill(circ(bx + 10 + d, by - 12, 1.7, 0, 2 * PI, 8), 'k');
    }
    if (foot === 3) {
      for (const [y, n, c] of [[164, 7, 'c'], [172, 6, 'b']]) for (let i = 0; i < n; i++) {
        const x = 100 + (i - (n - 1) / 2) * 21;
        leaf(x, y - 4, PI / 2, 22, 9.5, c);
      }
      fill([[26, 156], [174, 156], [170, 164], [30, 164]], 'b');
    }
  }

  /* ---------- 樹 ---------- */
  function tree([trunk, bough, lf, fruit, top, foot]) {
    const by = [172, 156, 160, 172, 158][foot],
      ty = top ? 62 : 46;
    if (foot === 0) for (const d of [-1, 1]) for (const [a, b] of [[34, 10], [20, 14]]) tube([[100, by - 10], [100 + d * a * 0.5, by], [100 + d * a, by + b]], taper(5, 1.2), 'd');
    if (foot === 1) peaks(188, 1.12);
    if (trunk === 0) tube([[100, by], [99, (by + ty) / 2], [100, ty]], taper(7.5, 3), 'd');
    if (trunk === 1) {
      tube([[100, by], [112, by - 24], [90, by - 48], [109, by - 72], [100, ty]], taper(8, 3.4), 'd');
      line(curve([[98, by - 6], [108, by - 26], [92, by - 48], [106, by - 70]], 6), 2);
    }
    if (trunk === 2) for (let i = 0, k = Math.floor((by - ty) / 17); i < k; i++) {
      const y = by - i * 17;
      fill([[92, y], [108, y], [106, y - 14], [94, y - 14]], 'd');
      fill([[88, y - 13], [112, y - 13], [112, y - 17], [88, y - 17]], 'c');
    }
    const E = []; // 枝梢：位置和方向
    const br = (y, dx, dy, w = 4) => {
      for (const d of [-1, 1]) {
        const q = tube([[100, y], [100 + d * dx * 0.55, y - dy * 0.15], [100 + d * dx, y - dy]], taper(w, 1.6), 'd');
        E.push([q.at(-1), d > 0 ? -0.6 : PI + 0.6, d, q]);
      }
    };
    if (bough === 0) br(118, 50, 38);
    if (bough === 1) (br(128, 60, 28), br(98, 46, 36));
    if (bough === 2) (br(136, 64, 18), br(112, 52, 20), br(88, 38, 20));
    if (bough === 3)
      for (const [y, dx] of [[76, 58], [66, 36], [70, 18]])
        for (const d of [-1, 1]) {
          const q = tube([[100, y], [100 + d * dx * 0.6, y - 20], [100 + d * dx, y + 6], [100 + d * (dx + 3), y + 54]], taper(3.6, 1.2), 'd');
          E.push([q.at(-1), PI / 2, d, q]);
        }
    E.push([[100, ty], -PI / 2, 0, [[100, ty + 22], [100, ty]]]);
    for (const [e, a, d, q] of E) {
      const L = lf === 0 ? 0 : 1;
      void L;
      if (lf === 0) {
        for (const u of [-0.95, 0, 0.95]) fill(ell(e[0] + 10 * cos(a + u), e[1] + 10 * sin(a + u), 9.6, 7.4, a + u), u ? 'b' : 'c');
        if (d) for (const t of [0.45, 0.72]) {
          const p = q[Math.floor(t * (q.length - 1))];
          for (const s of [-1, 1]) fill(ell(p[0], p[1] + s * 9, 5.4, 7.6), 'b');
        }
      }
      if (lf === 1) {
        for (const u of [-0.8, 0, 0.8]) leaf(e[0], e[1], a + u, 27, 5.6, u ? 'b' : 'c');
        if (d) for (const t of [0.4, 0.66]) {
          const p = q[Math.floor(t * (q.length - 1))];
          for (const s of [-1, 1]) leaf(p[0], p[1], bough === 3 ? PI / 2 + s * 0.7 : -PI / 2 + s * 0.6 + (s > 0 ? PI * 0 : 0), 17, 4.2, 'b', false);
        }
      }
      if (lf === 2) {
        const s = d || 1;
        spiral(e[0] + s * 6, e[1] - 4, 12, 1.5, a, s, 4.6, 'b');
        if (!d) spiral(e[0] - 8, e[1] - 4, 12, 1.5, a, -1, 4.6, 'b');
        if (d) for (const t of [0.35, 0.68]) {
          const p = q[Math.floor(t * (q.length - 1))];
          spiral(p[0], p[1] - 9, 8, 1.3, PI / 2, s, 3.4, 'c');
          spiral(p[0], p[1] + 9, 7, 1.2, -PI / 2, -s, 3.2, 'b');
        }
      }
      if (lf === 3) for (let i = 0; i < 5; i++) {
        const t = a - 1.25 + i * 0.62;
        tube([e, [e[0] + 17 * cos(t), e[1] + 17 * sin(t)], [e[0] + 29 * cos(t + (cos(t) > 0 ? 0.35 : -0.35)), e[1] + 29 * sin(t + (cos(t) > 0 ? 0.35 : -0.35)) + 5]], taper(4.2, 0.9), i % 2 ? 'c' : 'b', 5);
      }
    }
    if (fruit) for (const [e, , d, q] of E) {
      if (!d && top) continue;
      const p = d ? q[Math.floor(0.82 * (q.length - 1))] : e,
        x = p[0],
        y = p[1] + (d ? (bough === 3 ? 0 : 15) : -4);
      if (fruit === 1) {
        fill(circ(x, y, 7), 'a');
        line(circ(x, y, 4, 2.6, 4.6, 6), 1.8);
      }
      if (fruit === 2) {
        for (let i = 0; i < 8; i++) line([[x + 8 * cos((i * PI) / 4), y + 8 * sin((i * PI) / 4)], [x + 12.5 * cos((i * PI) / 4), y + 12.5 * sin((i * PI) / 4)]], 2.4, 'a');
        fill(circ(x, y, 7), 'a');
      }
      if (fruit === 3) for (const [a, b] of [[0, 0], [7, 3], [-7, 3], [3, 9], [-4, 9], [0, -6]]) {
        fill(circ(x + a, y + b, 3.9, 0, 2 * PI, 10), 'a');
        fill(circ(x + a, y + b, 1.3, 0, 2 * PI, 6), 'k');
      }
    }
    if (top === 1) crow(96, 36, 1.12, 2, 'a');
    if (top === 2) {
      fill(circ(100, 32, 14), 'a');
      for (let i = 0; i < 12; i++) line([[100 + 18 * cos((i * PI) / 6), 32 + 18 * sin((i * PI) / 6)], [100 + 25 * cos((i * PI) / 6), 32 + 25 * sin((i * PI) / 6)]], 3, 'a');
    }
    if (top === 3) {
      fill(circ(100, 34, 24), 'c');
      S.push({ t: '壽', x: 100, y: 34, s: 34, c: 'k' });
    }
    if (foot === 2) waves(188, 5);
    if (foot === 3) for (const d of [-1, 1]) {
      const x = (v) => 100 + d * v;
      tube([[x(66), 150], [x(48), 150], [x(34), 144]], () => 9, 'c');
      tube([[x(36), 146], [x(27), 130]], taper(7, 5), 'c');
      fill(ell(x(23), 127, 9, 5.6, d * 0.35), 'c');
      tube([[x(28), 122], [x(36), 108]], taper(2.6, 1), 'c');
      tube([[x(26), 122], [x(27), 107]], taper(2.4, 1), 'c');
      for (const v of [66, 57, 41, 34]) tube([[x(v), 154], [x(v + 1), 176]], taper(4, 2.4), 'c');
      tube([[x(70), 146], [x(80), 138]], taper(3, 1.4), 'c');
      fill(circ(x(25), 126, 1.8, 0, 2 * PI, 8), 'k');
    }
    if (foot === 4) {
      fill([[72, 154], [128, 154], [119, 188], [81, 188]], 'c');
      fill([[67, 149], [133, 149], [133, 157], [67, 157]], 'b');
      line([[80, 170], [88, 164], [96, 170], [104, 164], [112, 170], [120, 164]], 2.4);
    }
  }

  /* ---------- 魚 ---------- */
  function fish([num, skin, tail, barb, head, wth]) {
    const one = (cx, cy, s, t, share) => {
      const k0 = S.length;
      // 自己的座標：頭朝右，長約 130
      if (tail === 0) for (const d of [-1, 1]) fill(curve([[-42, 0], [-58, d * 9], [-74, d * 27], [-64, d * 6], [-50, 0]], 5), 'b');
      if (tail === 1) {
        fill([[-40, 0], ...circ(-42, 0, 32, 2.35, 3.93, 12)], 'b');
        for (const a of [2.6, 2.95, 3.33, 3.68]) line([[-46, 0], [-42 + 29 * cos(a), 29 * sin(a)]], 2);
      }
      if (tail === 2) for (const [d, L] of [[-1, 0], [1, 0], [0.35, 8]]) tube([[-40, 0], [-58, d * 10], [-74 - L, d * 16], [-90 - L, d * 34]], (u) => 6.4 * sin(PI * mix(0.25, 0.97, u)) + 0.6, d === 0.35 ? 'c' : 'b');
      fill(curve([[-8, -20], [4, -36], [26, -31], [22, -20]], 5), 'b');
      for (const a of [2, 10, 18]) line([[a, -21], [a + 2, -31]], 1.8);
      fill(curve([[-2, 18], [-8, 33], [10, 29], [14, 19]], 5), 'b');
      const H = share ? 44 : 60;
      fill([...curve([[-46, 0], [-22, -15], [10, -23], [40, -17], [H, 0]], 8), ...curve([[H, 0], [40, 17], [10, 23], [-22, 15], [-46, 0]], 8)], 'a');
      if (skin === 1) for (let i = 0; i < 6; i++) {
        line([[-34 + i * 11, -12 - Math.min(i, 3) * 2.2], [-24 + i * 11, 12 + Math.min(i, 3) * 2]], 2);
        line([[-34 + i * 11, 12 + Math.min(i, 3) * 2.2], [-24 + i * 11, -12 - Math.min(i, 3) * 2]], 2);
      }
      if (skin === 2) for (let i = 0; i < 6; i++) for (let j = -2; j < 3; j++) {
        const X_ = -30 + i * 10.4 + (j & 1) * 5,
          Y_ = j * 7;
        if (Math.abs(Y_) < 4 + (X_ + 34) * 0.34 && X_ < 26) line(circ(X_, Y_, 5.2, -1.4, 1.4, 6), 1.9);
      }
      if (head === 0) {
        line(circ(24, 0, 17, -1.0, 1.0, 10), 2.8);
        if (!share) line([[H - 1, 2], [H - 11, 5]], 2.2);
        eye(share ? 36 : 43, -5, 4.6);
      } else {
        fill(circ(43, 0, 19), 'w');
        line(circ(43, 0, 19, 0, 2 * PI, 26), 2.6);
        fill([...circ(43, 0, 19, -2.2, 0.0 - 0.9, 10), [43, -8]], 'k');
        line([[35, -2], [40, -2]], 2.6);
        line([[47, -2], [52, -2]], 2.6);
        line([[43.5, -1], [43.5, 5]], 2);
        line([[39, 10], [48, 10]], 2.6);
        for (const d of [-1, 1]) leaf(48, d * 16, d * 0.85, 21, 4, 'b', false);
      }
      if (barb) for (const d of [-1, 1]) tube([[H - 4, d * 3], [H + 8, d * 12], [H + 6, d * 24]], taper(2, 0.9), 'c');
      for (let i = k0; i < S.length; i++) S[i].p = S[i].p.map(([a, b]) => [cx + s * (a * cos(t) - b * sin(t)), cy + s * (a * sin(t) + b * cos(t))]);
    };
    const low = wth === 1,
      up = wth === 2;
    if (num === 0) one(wth === 3 ? 104 : 108, low ? 86 : up ? 122 : wth === 3 ? 134 : 100, wth === 3 ? 0.94 : 1.12, 0);
    if (num === 1) (one(108, (low ? 58 : up ? 92 : wth === 3 ? 100 : 68), 0.82, 0), one(92, (low ? 116 : up ? 146 : wth === 3 ? 152 : 132), 0.82, PI));
    if (num === 2) for (let i = 0; i < 3; i++) {
      const a = -PI / 2 + (i * 2 * PI) / 3 + PI,
        y = low ? 88 : 106;
      one(100 - 40 * cos(a) * 0.86, y - 40 * sin(a) * 0.86, 0.8, a, 1);
    }
    if (low) waves(186, 5);
    if (up) {
      const x = num === 2 ? 168 : 60,
        y = num === 2 ? 48 : num === 1 ? 40 : 58;
      tube([[x, y + 6], [x + 6, y + 34], [x - 2, 176]], () => 2.2, 'd');
      lotus(x, y + 6, 30);
      if (num !== 2) {
        tube([[142, 66], [146, 100], [138, 176]], () => 2, 'd');
        fill(ell(143, 62, 28, 9, -0.12), 'b');
        line([[120, 65], [166, 59]], 2);
      }
    }
    if (wth === 3) {
      fill([[72, 14], [128, 14], [128, 70], [72, 70]], 'c');
      S.push({ t: '餘', x: 100, y: 42, s: 44, c: 'k' });
    }
  }
  const MAKE = [sun, bird, beast, lion, tree, fish];
  const MEM = new Map();
  function shapes(m, v) {
    const k = m + ':' + v.join();
    let r = MEM.get(k);
    if (!r) {
      S = [];
      MAKE[m](v);
      r = S;
      S = [];
      // 超出框的縮進來，太小的放大一點，都置中
      const b = [999, 999, -999, -999];
      for (const z of r) for (const [a, c] of z.t ? [[z.x - z.s / 2, z.y - z.s / 2], [z.x + z.s / 2, z.y + z.s / 2]] : z.p) ((b[0] = Math.min(b[0], a)), (b[1] = Math.min(b[1], c)), (b[2] = Math.max(b[2], a)), (b[3] = Math.max(b[3], c)));
      const q = Math.min(1.22, 172 / (b[2] - b[0]), 172 / (b[3] - b[1])),
        ox = 100 - (q * (b[0] + b[2])) / 2,
        oy = 100 - (q * (b[1] + b[3])) / 2,
        mv = ([a, c]) => [a * q + ox, c * q + oy];
      r = r.map((z) => (z.t ? { ...z, x: z.x * q + ox, y: z.y * q + oy, s: z.s * q } : { ...z, p: z.p.map(mv) }));
      if (MEM.size > 900) MEM.clear();
      MEM.set(k, r);
    }
    return r;
  }

  /* ---------- 畫法：十種工具。g 底、a b c d 色塊、w 眼白、k 線 ---------- */
  const TOOL = [
    ['岩畫與彩陶', { g: '#c9925c', a: '#5a1f17', b: '#5a1f17', c: '#5a1f17', d: '#5a1f17', w: '#c9925c', k: '#c9925c' }],
    ['玉石刻線', { g: '#d9d2b4', a: '#d9d2b4', b: '#d9d2b4', c: '#d9d2b4', d: '#d9d2b4', w: '#d9d2b4', k: '#4a3a26' }],
    ['青銅鑄紋', { g: '#2f4a43', a: '#8fae8f', b: '#7a9c83', c: '#a3bd95', d: '#7a9c83', w: '#c6d6ab', k: '#20332e' }],
    ['漆器彩繪', { g: '#1c1210', a: '#b8321f', b: '#cf5a2e', c: '#d9a43a', d: '#b8321f', w: '#f0d9a0', k: '#e6bd5c' }],
    ['畫像石', { g: '#d8cfb8', a: '#2a2622', b: '#2a2622', c: '#2a2622', d: '#2a2622', w: '#d8cfb8', k: '#d8cfb8' }],
    ['工筆設色', { g: '#ead9b4', a: '#c4553a', b: '#3f8d80', c: '#d9a441', d: '#7a4c2c', w: '#f8efd8', k: '#2c1d12' }],
    ['木版年畫', { g: '#f3e8ca', a: '#d93a2b', b: '#2f8a4e', c: '#f0b429', d: '#7d3f7f', w: '#fffaf0', k: '#17120e' }],
    ['石印彩圖', { g: '#efe9da', a: '#b5533f', b: '#4c7f8c', c: '#cf9a45', d: '#6b5a4a', w: '#fffdf5', k: '#2b2f38' }],
    ['像素圖示', { g: '#10202b', a: '#ff6b4a', b: '#39c6a5', c: '#ffd45a', d: '#c79a6b', w: '#ffffff', k: '#0a1218' }],
    ['光線圖', { g: '#071a22', a: '#ff9c6b', b: '#5fe0d0', c: '#ffe08a', d: '#8fb7ff', w: '#ffffff', k: '#ffffff' }],
  ];
  const h = (i, j) => {
    const s = sin(i * 127.1 + j * 311.7) * 43758.5453;
    return s - Math.floor(s);
  };
  const path = (x, p, close, wob = 0, sd = 0) => {
    x.beginPath();
    p.forEach(([a, b], i) => (wob ? x.lineTo(a + (h(i, sd) - 0.5) * wob, b + (h(sd, i) - 0.5) * wob) : x.lineTo(a, b)));
    if (close) x.closePath();
  };
  // 減點，刻出來才有稜有角
  const chip = (p, e) => {
    if (p.length < 3) return p;
    const a = p[0],
      b = p.at(-1),
      L = Math.hypot(b[0] - a[0], b[1] - a[1]);
    let m = 0,
      k = 0;
    for (let i = 1; i < p.length - 1; i++) {
      const d = L < 0.01 ? Math.hypot(p[i][0] - a[0], p[i][1] - a[1]) : Math.abs((b[0] - a[0]) * (a[1] - p[i][1]) - (a[0] - p[i][0]) * (b[1] - a[1])) / L;
      if (d > m) ((m = d), (k = i));
    }
    return m > e ? [...chip(p.slice(0, k + 1), e).slice(0, -1), ...chip(p.slice(k), e)] : [a, b];
  };
  const NOI = {};
  function noise(kind, col) {
    const k = kind + col;
    if (NOI[k]) return NOI[k];
    const c = document.createElement('canvas');
    c.width = c.height = 200;
    const x = c.getContext('2d');
    x.fillStyle = x.strokeStyle = col;
    if (kind === 'spot') for (let i = 0; i < 520; i++) {
      x.globalAlpha = 0.1 + h(i, 3) * 0.5;
      x.beginPath();
      x.arc(h(i, 1) * 200, h(i, 2) * 200, 0.3 + h(i, 4) ** 4 * 2.6, 0, 7);
      x.fill();
    }
    if (kind === 'grain') for (let i = 0; i < 90; i++) {
      x.globalAlpha = 0.05 + h(i, 5) * 0.12;
      x.fillRect(0, h(i, 6) * 200, 200, 0.5 + h(i, 7));
    }
    if (kind === 'chisel') for (let i = 0; i < 100; i++) {
      x.globalAlpha = 0.18 + h(i, 8) * 0.25;
      x.fillRect(i * 2 + h(i, 9), h(i, 10) * 20, 0.6, 200);
    }
    if (kind === 'thunder') {
      x.lineWidth = 1.5;
      x.globalAlpha = 0.62;
      for (let i = 0; i < 13; i++) for (let j = 0; j < 13; j++) {
        const a = i * 16 + 1,
          b = j * 16 + 1,
          f = (i + j) % 2;
        x.beginPath();
        (f ? [[0, 0], [13, 0], [13, 13], [3, 13], [3, 4], [10, 4], [10, 10], [6, 10], [6, 7]] : [[13, 13], [0, 13], [0, 0], [10, 0], [10, 9], [3, 9], [3, 3], [7, 3], [7, 6]]).forEach(([u, v]) => x.lineTo(a + u, b + v));
        x.stroke();
      }
    }
    return (NOI[k] = c);
  }
  function paint(x, m, v, tool, o = {}) {
    const Q = shapes(m, v),
      C = { ...TOOL[tool][1], ...(o.pal || {}) },
      bg = o.bg !== false;
    x.lineJoin = x.lineCap = 'round';
    const T = (s) => {
      if (window.Glyph) Glyph.text(x, s.t, s.x, s.y, s.s, Math.max(5, tool), { c: tool === 3 || tool === 2 ? '#140c0a' : tool === 9 ? C.c : C[s.c] });
    };
    if (bg) {
      x.fillStyle = C.g;
      x.fillRect(0, 0, 200, 200);
      if (tool === 0) x.drawImage(noise('spot', '#7d4a26'), 0, 0);
      if (tool === 1) x.drawImage(noise('spot', '#a89c74'), 0, 0);
      if (tool === 2) x.drawImage(noise('thunder', '#15231f'), 0, 0);
      if (tool === 3) x.drawImage(noise('grain', '#5a2a1c'), 0, 0);
      if (tool === 4) x.drawImage(noise('chisel', '#7d745f'), 0, 0);
      if (tool === 5 || tool === 7) x.drawImage(noise('spot', tool === 5 ? '#c8ac74' : '#d8cdb2'), 0, 0);
    }
    if (tool === 8) {
      // 像素：先畫小圖，再放大
      const n = o.px || 40,
        c = document.createElement('canvas');
      c.width = c.height = n;
      const y = c.getContext('2d', { willReadFrequently: true });
      y.scale(n / 200, n / 200);
      for (const s of Q) if (s.f) ((y.fillStyle = C[s.c]), path(y, s.p, 1), y.fill(), (y.strokeStyle = C[s.c]), (y.lineWidth = 3), y.stroke());
      else if (!s.t) ((y.strokeStyle = C[s.c]), (y.lineWidth = Math.max(4.2, s.w * 1.2)), path(y, s.p), y.stroke());
      else if (window.Glyph) Glyph.text(y, s.t, s.x, s.y, s.s, 7, { c: C[s.c] });
      const d = y.getImageData(0, 0, n, n),
        w = 200 / n;
      const pal = Object.values(C).map((z) => [parseInt(z.slice(1, 3), 16), parseInt(z.slice(3, 5), 16), parseInt(z.slice(5, 7), 16), z]);
      for (let i = 0; i < n * n; i++) {
        if (d.data[i * 4 + 3] < 120) continue;
        const [r, g, b] = [d.data[i * 4], d.data[i * 4 + 1], d.data[i * 4 + 2]];
        x.fillStyle = pal.reduce((p, q) => ((q[0] - r) ** 2 + (q[1] - g) ** 2 + (q[2] - b) ** 2 < (p[0] - r) ** 2 + (p[1] - g) ** 2 + (p[2] - b) ** 2 ? q : p))[3];
        x.fillRect((i % n) * w, Math.floor(i / n) * w, w + 0.7, w + 0.7);
      }
      return;
    }
    if (tool === 9) {
      x.save();
      x.globalCompositeOperation = bg ? 'lighter' : 'source-over';
      for (const s of Q) {
        if (s.t) { T(s); continue; }
        path(x, s.p, s.f);
        if (s.f) {
          x.globalAlpha = 0.07;
          x.fillStyle = C[s.c === 'g' ? 'b' : s.c];
          x.fill();
        }
        const c = s.c === 'g' || s.c === 'k' ? C.b : C[s.c];
        for (const [w, a] of [[6, 0.06], [3, 0.16], [1.3, 0.8]]) {
          x.globalAlpha = a;
          x.lineWidth = w;
          x.strokeStyle = c;
          x.stroke();
        }
      }
      x.restore();
      return;
    }
    const wob = tool === 0 ? 2.6 : 0;
    Q.forEach((s, i) => {
      if (s.t) return T(s);
      const p = tool === 1 ? chip(s.p, 2.2) : tool === 2 ? chip(s.p, 0.9) : s.p;
      if (s.f) {
        path(x, p, 1, wob, i);
        if (tool === 1) {
          x.fillStyle = s.c === 'k' ? C.k : C.a;
          x.fill();
          x.strokeStyle = C.k;
          x.lineWidth = 2.4;
          x.lineJoin = 'miter';
          x.stroke();
          return;
        }
        if (tool === 2) {
          // 浮起來的銅：下緣暗、上緣亮
          x.save();
          x.translate(1.6, 2.2);
          x.fillStyle = '#101b18';
          x.fill();
          x.restore();
          path(x, p, 1);
          x.fillStyle = C[s.c];
          x.fill();
          x.strokeStyle = '#1c2d28';
          x.lineWidth = 2.2;
          x.stroke();
          x.save();
          x.clip();
          x.translate(-1.5, -1.9);
          path(x, p, 1);
          x.restore();
          return;
        }
        if (tool === 6) {
          // 色版沒對準
          x.save();
          x.translate(2.2, 1.6);
          path(x, p, 1);
          x.fillStyle = C[s.c];
          x.fill();
          x.restore();
          path(x, p, 1);
          x.strokeStyle = C.k;
          x.lineWidth = 2.9;
          x.stroke();
          return;
        }
        x.fillStyle = C[s.c];
        x.fill();
        if (tool === 0) {
          // 部件之間留一道底色，剪影才看得出層次
          x.strokeStyle = s.c === 'k' || s.c === 'g' ? C[s.c] : C.g;
          x.lineWidth = 1.5;
          if (s.c !== 'g') x.stroke();
        }
        if (tool === 3) {
          x.strokeStyle = s.c === 'k' ? C.k : '#1c1210';
          x.lineWidth = 1.8;
          x.stroke();
        }
        if (tool === 4) {
          x.strokeStyle = C.g;
          x.lineWidth = 1.7;
          if (s.c !== 'g') x.stroke();
        }
        if (tool === 5) {
          const g = x.createLinearGradient(0, 20, 0, 190);
          g.addColorStop(0, 'rgba(255,250,225,.34)');
          g.addColorStop(1, 'rgba(40,20,10,.16)');
          x.fillStyle = g;
          if (s.c !== 'k' && s.c !== 'g') x.fill();
          x.strokeStyle = C.k;
          x.lineWidth = 1.6 + h(i, 1) * 0.7;
          x.stroke();
        }
        if (tool === 7) {
          if (s.c !== 'k' && s.c !== 'g' && s.c !== 'w') {
            x.save();
            x.clip();
            x.strokeStyle = 'rgba(30,30,44,.34)';
            x.lineWidth = 0.9;
            x.beginPath();
            const b = s.p.reduce((q, z) => [Math.min(q[0], z[0]), Math.min(q[1], z[1]), Math.max(q[2], z[0]), Math.max(q[3], z[1])], [999, 999, -999, -999]),
              mid = (b[1] + b[3]) / 2;
            for (let k = b[0] - (b[3] - b[1]); k < b[2]; k += 3.2) {
              x.moveTo(k, b[3]);
              x.lineTo(k + (b[3] - mid) * 1.1, mid);
            }
            x.stroke();
            x.restore();
          }
          path(x, p, 1);
          x.strokeStyle = C.k;
          x.lineWidth = 1.5;
          x.stroke();
        }
      } else {
        path(x, p, 0, wob * 0.5, i);
        x.strokeStyle = tool === 1 || tool === 2 ? C.k : C[s.c];
        x.lineWidth = s.w * (tool === 1 ? 0.75 : tool === 5 || tool === 7 ? 0.62 : tool === 3 ? 0.72 : tool === 6 ? 0.85 : tool === 0 ? 1.05 : 0.9);
        // 單色的畫法，畫在外面的線要看得見
        if ((tool === 0 || tool === 4) && s.c === 'k') x.strokeStyle = C.g;
        x.stroke();
      }
    });
    if (tool === 4 && bg) {
      x.globalAlpha = 0.8;
      x.drawImage(noise('spot', '#d8cfb8'), 0, 0);
      x.globalAlpha = 1;
    }
    if (tool === 0 && bg) {
      x.globalAlpha = 0.5;
      x.drawImage(noise('spot', '#c9925c'), 0, 0);
      x.globalAlpha = 1;
    }
    if (tool === 2 && bg) {
      x.globalAlpha = 0.35;
      x.drawImage(noise('spot', '#4e8f7f'), 0, 0);
      x.globalAlpha = 1;
    }
  }
  const PIC = new Map();
  const ik_ = (m, v, tool, px, o) => [m, v.join(), tool, px, o.ring || '', o.r ?? 0.28].join('|');
  // 小圖快取。r 是圓角比例，1 是圓
  function icon(m, v, tool, px, o = {}) {
    const k = ik_(m, v, tool, px, o);
    let c = PIC.get(k);
    if (c) return c;
    c = document.createElement('canvas');
    c.width = c.height = px;
    const x = c.getContext('2d'),
      b = o.ring ? Math.max(1.5, px * 0.045) : 0;
    x.beginPath();
    x.roundRect(b / 2, b / 2, px - b, px - b, ((o.r ?? 0.28) * px) / 2);
    x.save();
    x.clip();
    x.scale(px / 200, px / 200);
    const z = o.zoom || 1;
    x.translate(100 - 100 * z, 100 - 100 * z);
    if (z !== 1) {
      x.fillStyle = TOOL[tool][1].g;
      x.fillRect(-100, -100, 400, 400);
    }
    x.scale(z, z);
    paint(x, m, v, tool, { px: px < 90 ? 26 : 40 });
    x.restore();
    if (b) {
      x.lineWidth = b;
      x.strokeStyle = o.ring;
      x.stroke();
    }
    if (PIC.size > 1600) PIC.clear();
    PIC.set(k, c);
    return c;
  }
  return { paint, icon, has: (m, v, tool, px, ring) => PIC.has(ik_(m, v, tool, px, { ring })), TOOL, shapes, clear: () => PIC.clear() };
})();
