/* 數字和帳：五個地方五套記法，拼法只有一份，和 engine/src/ledger_rules_candidate.py 的 numeral() 相同。
   方字的數字照甲骨文的樣子簡化重畫，其他四套是自創的。這裡只有畫法，資料在 ledger.json。 */
window.Ledger = (() => {
  // 把一個數寫成 [[符號, 重複幾次], …]
  function numeral(n, s) {
    if (n < 1) return s.kind === 'place' && s.zero ? [['0', 1]] : [];
    const o = [];
    if (s.kind === 'add') {
      for (const [v, g] of [...s.signs].sort((a, b) => b[0] - a[0]))
        if (n >= v) {
          o.push([g, Math.floor(n / v)]);
          n %= v;
        }
      return o;
    }
    const d = [];
    while (n) {
      d.push(n % s.base);
      n = Math.floor(n / s.base);
    }
    if (s.kind === 'place') return d.reverse().map((x) => (s.digits ? [String(x), 1] : ['k', x]));
    for (let i = d.length - 1; i >= 0; i--)
      if (d[i]) {
        if (!(i && d[i] === 1 && !o.length && s.bare)) o.push(['d' + d[i], 1]);
        if (i) o.push(['u' + i, 1]);
      }
    return o;
  }
  // 每個符號：線條（座標 0 到 100）或實心塊。w 是寬，h 是高，都以字高為 1
  const L = (...p) => ['l', ...p],
    C = (x, y, r, f) => [f ? 'd' : 'o', x, y, r],
    S = {
      d1: [L([8, 50, 92, 50])],
      d2: [L([14, 34, 86, 34]), L([8, 66, 92, 66])],
      d3: [L([18, 24, 82, 24]), L([16, 50, 84, 50]), L([8, 76, 92, 76])],
      d4: [L([16, 16, 84, 16]), L([16, 38, 84, 38]), L([16, 60, 84, 60]), L([8, 82, 92, 82])],
      d5: [L([14, 14, 86, 14]), L([14, 86, 86, 86]), L([18, 14, 82, 86]), L([82, 14, 18, 86])],
      d6: [L([14, 90, 14, 46, 50, 12, 86, 46, 86, 90])],
      d7: [L([8, 50, 92, 50]), L([50, 8, 50, 92])],
      d8: [L([36, 10, 34, 46, 14, 88]), L([64, 10, 66, 46, 86, 88])],
      d9: [L([22, 10, 60, 20, 62, 52, 30, 60]), L([60, 20, 82, 60, 76, 92])],
      u1: [L([50, 6, 50, 94])],
      u2: [L([18, 10, 82, 10]), L([50, 22, 24, 48, 24, 80, 50, 92, 76, 80, 76, 48, 50, 22]), L([40, 62, 50, 50, 60, 62])],
      u3: [L([56, 6, 40, 34, 58, 58, 54, 94]), L([40, 34, 22, 56]), L([32, 76, 78, 76])],
      u4: [L([36, 8, 24, 26, 38, 40]), L([64, 8, 76, 26, 62, 40]), L([50, 30, 34, 48, 50, 66, 66, 48, 50, 30]), L([50, 66, 50, 88, 76, 92, 80, 76])],
      點: [C(50, 50, 30, 1)],
      槓: [['p', 0, 32, 100, 32, 100, 68, 0, 68]],
      圈: [C(50, 50, 36)],
      雙圈: [C(50, 50, 40), C(50, 50, 18)],
      葉: [L([50, 94, 18, 58, 26, 22, 50, 6, 74, 22, 82, 58, 50, 94]), L([50, 94, 50, 26])],
      花: [C(50, 50, 13, 1), C(50, 22, 16), C(78, 50, 16), C(50, 78, 16), C(22, 50, 16)],
      錐: [['p', 34, 12, 66, 12, 56, 88, 44, 88]],
      丸: [C(50, 50, 28, 1)],
      大錐: [['p', 14, 4, 86, 4, 62, 98, 38, 98]],
      大錐帶丸: [
        ['p', 14, 4, 86, 4, 62, 98, 38, 98],
        ['h', 50, 34, 15],
      ],
      大丸: [C(50, 50, 46, 1)],
      劃: [L([50, 6, 50, 94])],
      叉口: [L([16, 8, 50, 90, 84, 8])],
      叉: [L([12, 8, 88, 92]), L([88, 8, 12, 92])],
      叉劃: [L([12, 20, 88, 92]), L([88, 20, 12, 92]), L([12, 6, 88, 6])],
      框: [L([14, 12, 86, 12, 86, 88, 14, 88, 14, 12])],
      半框: [L([86, 12, 14, 12, 14, 88, 86, 88])],
      滿框: [L([14, 12, 86, 12, 86, 88, 14, 88, 14, 12]), L([50, 12, 50, 88]), L([14, 50, 86, 50])],
    },
    W = { 劃: 0.3, 錐: 0.42, 點: 0.4, 槓: 1, 丸: 0.62, 大錐: 0.62, 大錐帶丸: 0.62, u1: 0.5 };
  // 排成一串：同一個符號重複時，三個一排疊起來
  function layout(t, s) {
    const o = [];
    let x = 0;
    if (s.kind === 'place' && !s.digits) {
      // 繩結：一段一個位數，打幾個結就是多少，空一段是零
      let y = 0.1;
      for (const [, d] of t) {
        for (let i = 0; i < d; i++) o.push(['結', 0.25, y + i * 0.15, 0.2]);
        y += Math.max(d, 1) * 0.15 + 0.28;
      }
      return { o, w: 0.5, h: y, cord: 1 };
    }
    if (s.signs?.some((v) => v[1] === '槓')) {
      // 點在上、槓在下，大的單位排前面
      const big = t.filter(([g]) => g !== '點' && g !== '槓');
      for (const [g, k] of big)
        for (let i = 0; i < k; i++) {
          o.push([g, x + 0.34, 0.5, 0.68]);
          x += 0.72;
        }
      const bar = t.find(([g]) => g === '槓')?.[1] || 0,
        dot = t.find(([g]) => g === '點')?.[1] || 0,
        n = bar + (dot ? 1 : 0),
        y0 = 0.5 - ((n - 1) * 0.3) / 2;
      if (n) {
        for (let i = 0; i < dot; i++) o.push(['點', x + 0.5 + (i - (dot - 1) / 2) * 0.27, y0, 0.36]);
        for (let i = 0; i < bar; i++) o.push(['槓', x + 0.5, y0 + (i + (dot ? 1 : 0)) * 0.3, 0.6, 1.0]);
        x += 1.1;
      }
      return { o, w: Math.max(x, 0.6), h: 1 };
    }
    for (const [g, k] of t) {
      const w = W[g] || 0.86;
      if (k < 4) {
        for (let i = 0; i < k; i++) {
          o.push([g, x + w / 2, 0.5, 0.9]);
          x += w * 1.06;
        }
      } else {
        const c = Math.ceil(k / 3 > 1 ? 3 : k),
          r = Math.ceil(k / c),
          z = Math.min(0.9, 0.96 / r);
        for (let i = 0; i < k; i++) o.push([g, x + ((i % c) + 0.5) * w * z * 1.1, (Math.floor(i / c) + 0.5) / r, z * 0.92]);
        x += c * w * z * 1.1;
      }
      x += 0.12;
    }
    return { o, w: Math.max(x - 0.12, 0.3), h: 1 };
  }
  function glyph(X, g, x, y, z, col, bg) {
    X.save();
    X.translate(x, y);
    X.scale(z / 100, z / 100);
    X.translate(-50, -50);
    X.lineJoin = X.lineCap = 'round';
    X.strokeStyle = X.fillStyle = col;
    X.lineWidth = Math.max(9, 130 / z);
    for (const [k, ...p] of S[g] || []) {
      X.beginPath();
      if (k === 'l') {
        const a = p[0];
        for (let i = 0; i < a.length; i += 2) i ? X.lineTo(a[i], a[i + 1]) : X.moveTo(a[i], a[i + 1]);
        X.stroke();
      } else if (k === 'p') {
        for (let i = 0; i < p.length; i += 2) i ? X.lineTo(p[i], p[i + 1]) : X.moveTo(p[i], p[i + 1]);
        X.closePath();
        X.fill();
      } else {
        X.arc(p[0], p[1], p[2], 0, 7);
        if (k === 'h') X.fillStyle = bg || '#fff';
        k === 'o' ? X.stroke() : X.fill();
        X.fillStyle = col;
      }
    }
    X.restore();
  }
  // 畫一個數，塞進 w×h 的格子，中心在 x,y
  function number(X, n, s, x, y, w, h, col, bg) {
    if (s.digits) {
      const t = String(n),
        z = Math.min(h * 0.92, (w / t.length) * 1.6);
      X.save();
      X.fillStyle = col;
      X.font = `600 ${z}px "Noto Sans",system-ui,sans-serif`;
      X.textAlign = 'center';
      X.textBaseline = 'middle';
      X.fillText(t, x, y + z * 0.04);
      X.restore();
      return;
    }
    const l = layout(numeral(n, s), s);
    // 繩子：格子寬就橫著拉，窄就直著掛
    if (l.cord) {
      const flat = w > h,
        z = Math.min((flat ? w : h) / l.h, (flat ? h : w) / 0.42, 66),
        a0 = -(l.h * z) / 2,
        at = (v) => (flat ? [x + a0 + v * z, y] : [x, y + a0 + v * z]);
      X.save();
      X.strokeStyle = X.fillStyle = col;
      X.lineWidth = Math.max(1.6, z * 0.045);
      X.lineCap = 'round';
      X.beginPath();
      X.moveTo(...at(0));
      X.lineTo(...at(l.h));
      X.stroke();
      for (const [, , b] of l.o) {
        const [x1, y1] = at(b + 0.05),
          r = Math.max(1.5, z * 0.058);
        X.beginPath();
        X.ellipse(x1, y1, flat ? r : r * 1.9, flat ? r * 1.9 : r, 0, 0, 7);
        X.fill();
      }
      X.restore();
      return;
    }
    const z = Math.min(w / l.w, h / l.h, 54);
    for (const [g, a, b, k, kx] of l.o) {
      if (g === '槓') {
        X.save();
        X.fillStyle = col;
        X.fillRect(x + (a - kx / 2 - l.w / 2) * z, y + (b - 0.085 - 0.5) * z, kx * z, 0.17 * z);
        X.restore();
      } else glyph(X, g, x + (a - l.w / 2) * z, y + (b - l.h / 2) * z, k * z, col, bg);
    }
  }
  // 寫在什麼東西上：木片、樹葉、繩子、泥板、木棒
  const MAT = [
    { n: '竹木片', c: '#d8b77c', i: '#3a2413' },
    { n: '樹葉', c: '#a9b06a', i: '#26301a' },
    { n: '繩子', c: '#cdb996', i: '#5b3a1e' },
    { n: '泥板', c: '#c08a5e', i: '#3b1c0e' },
    { n: '木棒', c: '#b98d58', i: '#2f1b0d' },
  ];
  function plate(X, k, x, y, w, h) {
    const m = MAT[k];
    X.save();
    X.translate(x, y);
    X.fillStyle = m.c;
    X.strokeStyle = 'rgba(30,16,8,.5)';
    X.lineWidth = 1.2;
    X.beginPath();
    if (k === 1) {
      X.moveTo(-w / 2, 0);
      X.bezierCurveTo(-w * 0.3, -h * 0.62, w * 0.3, -h * 0.62, w / 2, 0);
      X.bezierCurveTo(w * 0.3, h * 0.62, -w * 0.3, h * 0.62, -w / 2, 0);
    } else if (k === 3) X.roundRect(-w / 2, -h / 2, w, h, Math.min(w, h) * 0.22);
    else if (k === 4) X.roundRect(-w / 2, -h * 0.36, w, h * 0.72, h * 0.12);
    else if (k === 0) X.roundRect(-w / 2, -h * 0.42, w, h * 0.84, 2);
    if (k !== 2) {
      X.fill();
      X.stroke();
      X.globalAlpha = 0.16;
      X.strokeStyle = m.i;
      X.lineWidth = 1;
      if (k === 0 || k === 4)
        for (let i = 0; i < 4; i++) {
          X.beginPath();
          X.moveTo(-w / 2 + 3, h * (-0.27 + i * 0.18));
          X.bezierCurveTo(-w / 6, h * (-0.31 + i * 0.18), w / 6, h * (-0.22 + i * 0.18), w / 2 - 3, h * (-0.27 + i * 0.18));
          X.stroke();
        }
      if (k === 1) {
        X.beginPath();
        X.moveTo(-w / 2, 0);
        X.lineTo(w / 2, 0);
        X.stroke();
      }
    } else {
      X.strokeStyle = m.i;
      X.lineWidth = 3;
      X.beginPath();
      X.moveTo(-w / 2, -h * 0.42);
      X.quadraticCurveTo(0, -h * 0.36, w / 2, -h * 0.42);
      X.stroke();
    }
    X.restore();
    return m.i;
  }
  /* 一筆帳。k 哪一套記法，g 記到第幾步，n 多少，good 貨的圖，who 徽記，name(X,x,y,w,h,色) 畫出名字 */
  function entry(X, W_, H_, { k, g, n, sys, good, who, name, lv = 1 }) {
    const pad = 5,
      col = plate(X, k, W_ / 2, H_ / 2, W_ - pad * 2, H_ - pad * 2),
      bg = MAT[k].c,
      cells = g < 2 ? 1 : g < 3 ? 2 : 3,
      iw = (W_ - pad * 2) * (k === 1 ? 0.78 : 0.88),
      ih = (H_ - pad * 2) * (k === 1 ? 0.52 : k === 2 ? 0.72 : 0.58),
      wide = W_ > H_ * 1.25,
      yy = H_ / 2 + (k === 2 ? H_ * 0.08 : 0),
      at = (i) =>
        wide
          ? [W_ / 2 + ((i + 0.5) / cells - 0.5) * iw, yy, (iw / cells) * 0.9, ih]
          : [W_ / 2, yy + ((i + 0.5) / cells - 0.5) * ih * 1.16, iw * 0.86, (ih * 1.12) / cells];
    if (g < 1) return;
    if (g < 2) {
      // 刻痕：有幾件就刻幾劃，五個一組
      const m = Math.min(23, Math.max(3, n)),
        [x, y, w, h] = at(0),
        r = m > 12 ? 2 : 1,
        per = Math.ceil(m / r),
        dx = w / (per + Math.floor(per / 5) * 0.7 + 0.5);
      X.strokeStyle = X.fillStyle = col;
      X.lineCap = 'round';
      X.lineWidth = 2.2;
      for (let i = 0; i < m; i++) {
        const j = i % per,
          X_ = x - w / 2 + (j + 0.7 + Math.floor(j / 5) * 0.7) * dx,
          Y_ = y - h / 2 + ((Math.floor(i / per) + 0.5) * h) / r,
          l = (h / r) * 0.34;
        X.beginPath();
        if (k === 2) {
          X.ellipse(X_, Y_, 2.6, 3.6, 0, 0, 7);
          X.fill();
        } else if (k === 3) {
          X.arc(X_, Y_, 3.4, 0, 7);
          X.fill();
        } else {
          X.moveTo(X_, Y_ - l);
          X.lineTo(X_ + 1, Y_ + l);
          X.stroke();
        }
      }
      return;
    }
    const [x0, y0, w0, h0] = at(0);
    number(X, n, sys, x0, y0, w0, h0, col, bg);
    const [x1, y1, w1, h1] = at(1);
    window.Marks.draw(X, [good], x1, y1, Math.min(w1, h1) * 0.98, { c: col, lv });
    if (g > 2) {
      const [x2, y2, w2, h2] = at(2);
      if (g > 3 && name) name(X, x2, y2, w2, h2, col);
      else if (who?.length)
        window.Marks.draw(X, who, x2, y2, Math.min(w2 / window.Marks.size(who)[0], h2 / window.Marks.size(who)[1]) * 0.98, { c: col, lv });
    }
  }
  return { numeral, number, entry, MAT };
})();
