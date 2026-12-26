/* 徽記：部落和最早的地名用的圖。圖的筆畫在 marks.json，這裡只負責畫。
   用久了會簡化：第 0 級畫得仔細，第 1 級省掉細線，第 2 級只剩同樣粗的線。規則見 MARK_RULES.md。 */
window.Marks = (() => {
  let PIC = {},
    WEAR = [900, 1900];
  const MEMO = new Map();
  const smooth = (P, p, cl) => {
    const n = p.length,
      at = (i) => (cl ? p[(i + n) % n] : p[Math.min(n - 1, Math.max(0, i))]);
    P.moveTo(...p[0]);
    for (let i = 0; i < (cl ? n : n - 1); i++) {
      const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
      P.bezierCurveTo(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6, c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, c[0], c[1]);
    }
    if (cl) P.closePath();
  };
  // 一張圖拆成幾條路徑：[路徑, 線寬, 要不要填滿]
  function parts(k, lv) {
    const key = k + lv;
    let r = MEMO.get(key);
    if (r) return r;
    let L = PIC[k]?.[1] || [];
    if (lv > 0) {
      // 細線省掉大半，但留下認得出是什麼的那幾條
      const thin = L.filter(([t, w]) => 'sSlL'.includes(t) && w <= 4),
        drop = new Set(thin.slice(thin.length > L.length / 2 ? Math.ceil(thin.length / 2) : 0)),
        thick = L.filter((q) => !drop.has(q));
      if (thick.length) L = thick;
    }
    r = L.map(([t, w, ...n]) => {
      const P = new Path2D(),
        p = [];
      if (t === 'o') {
        P.ellipse(n[0], n[1], n[2], n[3], 0, 0, 7);
        return [P, lv > 1 ? 6.5 : w, false];
      }
      if (t === 'd') {
        P.arc(n[0], n[1], lv > 1 ? Math.min(n[2], 6) : n[2], 0, 7);
        return [P, 0, true];
      }
      for (let i = 0; i < n.length; i += 2) p.push([n[i], n[i + 1]]);
      const cl = 'SfLp'.includes(t),
        fill = 'fp'.includes(t) && lv < 2;
      if (lv < 2 && 'sSf'.includes(t)) smooth(P, p, cl);
      else {
        p.forEach((q, i) => (i ? P.lineTo(...q) : P.moveTo(...q)));
        if (cl) P.closePath();
      }
      return [P, fill ? 2 : lv > 1 ? 6.5 : Math.max(w, lv ? 5 : 0), fill];
    });
    MEMO.set(key, r);
    return r;
  }
  // 幾張圖怎麼擺：[橫移, 直移, 縮放]；第一張是主，第二張靠右，第三張墊底
  const LAY = [, [[0, 0, 1]], [[-0.38, 0, 0.78], [0.38, 0.03, 0.74]], [[-0.34, -0.24, 0.64], [0.34, -0.22, 0.62], [0, 0.36, 0.66]]],
    size = (a) => (a.length < 2 ? [1, 1] : a.length < 3 ? [1.52, 0.86] : [1.34, 1.34]);
  function draw(C, a, x, y, sz, o = {}) {
    a = [...a].slice(0, 3);
    if (!a.length) return;
    const go = (pass) =>
      LAY[a.length].forEach(([dx, dy, k], i) => {
        const s = (sz * k * 0.92) / 100;
        C.save();
        C.translate(x + dx * sz, y + dy * sz);
        C.scale(s, s);
        C.translate(-50, -50);
        C.lineJoin = C.lineCap = 'round';
        C.fillStyle = C.strokeStyle = pass ? o.c || '#5a1d10' : o.hc;
        for (const [P, w, f] of parts(a[i], o.lv || 0)) {
          C.lineWidth = Math.max(w, 1.15 / s) + (pass ? 0 : (o.halo || 3) / s);
          if (f && pass) C.fill(P);
          if (w || !pass) C.stroke(P);
        }
        C.restore();
      });
    if (o.hc) go(0);
    go(1);
  }
  // 圖到字母中間的樣子：給幾條折線，放大到同樣大小
  function lines(C, L, x, y, sz, o = {}) {
    const X = L.flatMap((p) => p.filter((_, i) => !(i % 2))),
      Y = L.flatMap((p) => p.filter((_, i) => i % 2));
    if (!X.length) return;
    const a = Math.min(...X),
      b = Math.max(...X),
      c = Math.min(...Y),
      d = Math.max(...Y),
      s = (sz * 0.9) / Math.max(b - a, d - c, 24);
    C.save();
    C.translate(x, y);
    C.scale(s, s);
    C.translate(-(a + b) / 2, -(c + d) / 2);
    C.lineJoin = C.lineCap = 'round';
    C.strokeStyle = o.c || '#5a1d10';
    C.lineWidth = Math.max((sz * 0.075) / s, 1.2 / s);
    for (const p of L) {
      C.beginPath();
      for (let i = 0; i < p.length; i += 2) i ? C.lineTo(p[i], p[i + 1]) : C.moveTo(p[i], p[i + 1]);
      C.stroke();
    }
    C.restore();
  }
  return { load: (m) => ((PIC = m.pic), (WEAR = m.wear), MEMO.clear()), draw, lines, size, worn: (y) => WEAR.filter((w) => y >= w).length, name: (k) => PIC[k]?.[0] || k };
})();
