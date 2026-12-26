/* 「人越多，變得越快，快到上限就停」：互動曲線和歷史人口圖。規則呼叫 rules.js，人數讀 culture.json */
(() => {
  const $ = (q) => document.querySelector(q),
    NS = 'http://www.w3.org/2000/svg',
    sv = (t, a = {}, s) => {
      const e = document.createElementNS(NS, t);
      for (const k in a) e.setAttribute(k, a[k]);
      if (s !== undefined) e.textContent = s;
      return e;
    },
    el = (t, s, c) => {
      const e = document.createElement(t);
      if (s) e.textContent = s;
      if (c) e.className = c;
      return e;
    },
    yn = (y) => (y < 0 ? `前 ${-y} 年` : `公元 ${y} 年`),
    X2 = (n) => (n / 1000).toFixed(1) + ' 倍';
  function start() {
    const M = window.__map,
      H = M.hist(),
      C = M.cu(),
      big = (n) => M.big(n).trim(),
      TOP = Rules.P.TOP;
    /* ---------- 曲線：200 人到 1 億人 ---------- */
    const L0 = Math.log10(200),
      L1 = 8,
      R = $('#cwr'),
      at = () => Math.round(10 ** (L0 + (R.value / 1000) * (L1 - L0)));
    function curve() {
      const B = $('#cwa'),
        W = B.clientWidth || 340,
        hh = 178,
        l = 40,
        r = 12,
        t = 22,
        b = 26,
        x = (n) => l + ((Math.log10(n) - L0) / (L1 - L0)) * (W - l - r),
        y = (v) => t + (1 - v / 3000) * (hh - t - b),
        s = sv('svg', { height: hh, viewBox: `0 0 ${W} ${hh}`, role: 'img', 'aria-label': '人數和變化速度的關係，約 36 萬人到上限 2.8 倍' }),
        n = at(),
        v = Rules.pace(n);
      for (const g of [0, 1000, 2000]) s.append(sv('line', { x1: l, x2: W - r, y1: y(g), y2: y(g), stroke: 'var(--line)' }), sv('text', { x: l - 6, y: y(g) + 4, 'text-anchor': 'end' }, g / 1000 + ' 倍'));
      for (const [g, k] of [[1000, '1 千人'], [1e4, '1 萬'], [1e5, '10 萬'], [1e6, '100 萬'], [1e7, '1 千萬'], [1e8, '1 億']]) if (W > 420 || g !== 1e5) s.append(sv('text', { x: x(g), y: hh - 7, 'text-anchor': g === 1e8 ? 'end' : 'middle' }, k));
      s.append(sv('line', { x1: l, x2: W - r, y1: y(TOP), y2: y(TOP), stroke: 'var(--mut)', 'stroke-width': 1.5, 'stroke-dasharray': '6 4' }), sv('text', { x: l + 2, y: y(TOP) - 7 }, '上限 ' + X2(TOP)));
      let d = '';
      for (let i = 0; i <= 160; i++) {
        const m = Math.round(10 ** (L0 + (i / 160) * (L1 - L0)));
        d += (i ? 'L' : 'M') + x(m).toFixed(1) + ' ' + y(Rules.pace(m)).toFixed(1);
      }
      s.append(sv('path', { d, fill: 'none', stroke: 'var(--s0)', 'stroke-width': 2, 'stroke-linejoin': 'round' }), sv('circle', { cx: x(n), cy: y(v), r: 6, fill: 'var(--s0)', stroke: 'var(--bg)', 'stroke-width': 2 }));
      B.replaceChildren(s);
      $('#cwt').textContent = `${big(n)}${n < 1e4 ? ' ' : ''}人互相往來：新說法 ${X2(v)}${v >= TOP ? '，到上限了' : ''}，舊詞丟失 ${X2(Rules.fade(n))}`;
      R.setAttribute('aria-valuetext', $('#cwt').textContent);
    }
    R.oninput = curve;
    /* ---------- 三個地方的人口和速度 ---------- */
    const Q1 = H.Y.indexOf(2026),
      SR = [[0, '瀾川'], [1, '朔野'], [6, '雪原']].map(([f, n], i) => {
        const cs = C.F.flatMap((v, c) => (v === f ? [c] : [])),
          pop = [],
          sp = [];
        for (let q = 0; q <= Q1; q++) {
          const w = cs.map((c) => M.folks(c, H.Y[q])),
            a = w.reduce((s, v) => s + v, 0);
          pop.push(a);
          sp.push(cs.reduce((s, c, j) => s + M.fast(c, q) * w[j], 0) / a);
        }
        return { n, c: `var(--s${i})`, pop, sp };
      });
    const ax = H.ax,
      px = (y) => {
        for (let i = 1; i < ax.length; i++) if (y <= ax[i][0]) return ax[i - 1][1] + ((y - ax[i - 1][0]) / (ax[i][0] - ax[i - 1][0])) * (ax[i][1] - ax[i - 1][1]);
        return 100;
      },
      PX = px(2026);
    $('#cwl').replaceChildren(
      ...SR.map((s) => {
        const e = el('span', s.n),
          i = el('i');
        i.style.setProperty('--c', s.c);
        e.prepend(i);
        return e;
      }),
    );
    let hot = null;
    function pair() {
      for (const [id, title, key, lo, hi, ticks, log, f] of [
        ['#cwb', '人口', 'pop', 5, 9.5, [[1e6, '100 萬'], [1e8, '1 億']], true, (v) => big(v) + '人'],
        ['#cwc', '變化速度', 'sp', 0, 3000, [[0, '0'], [1000, '1 倍'], [2000, '2 倍']], false, X2],
      ]) {
        const B = $(id),
          W = B.clientWidth || 340,
          hh = 168,
          l = 46,
          r = 10,
          t = 20,
          b = 24,
          x = (q) => l + (px(H.Y[q]) / PX) * (W - l - r),
          y = (v) => t + (1 - ((log ? Math.log10(v) : v) - lo) / (hi - lo)) * (hh - t - b),
          s = sv('svg', { height: hh, viewBox: `0 0 ${W} ${hh}`, tabindex: 0, role: 'img', 'aria-label': `${title}，前 4000 年到 2026 年。${SR.map((z) => `${z.n}從 ${f(z[key][0])} 到 ${f(z[key].at(-1))}`).join('；')}` });
        for (const [g, k] of ticks) s.append(sv('line', { x1: l, x2: W - r, y1: y(g), y2: y(g), stroke: 'var(--line)' }), sv('text', { x: l - 6, y: y(g) + 4, 'text-anchor': 'end' }, k));
        for (const g of W > 520 ? [-4000, -1000, 500, 1082, 1500, 1800, 2026] : [-4000, 500, 1082, 1800, 2026]) {
          const X = l + (px(g) / PX) * (W - l - r);
          s.append(sv('text', { x: X, y: hh - 6, 'text-anchor': g === 2026 ? 'end' : g === -4000 ? 'start' : 'middle' }, g < 0 ? '前' + -g : g));
        }
        if (!log) s.append(sv('line', { x1: l, x2: W - r, y1: y(TOP), y2: y(TOP), stroke: 'var(--mut)', 'stroke-width': 1.5, 'stroke-dasharray': '6 4' }), sv('text', { x: l + 2, y: y(TOP) - 6 }, '上限 ' + X2(TOP)));
        for (const z of SR) s.append(sv('path', { d: z[key].map((v, q) => (q ? 'L' : 'M') + x(q).toFixed(1) + ' ' + y(v).toFixed(1)).join(''), fill: 'none', stroke: z.c, 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }));
        const kids = [el('h4', title), s];
        if (hot !== null) {
          s.append(sv('line', { x1: x(hot), x2: x(hot), y1: t - 6, y2: hh - b, stroke: 'var(--mut)' }));
          for (const z of SR) s.append(sv('circle', { cx: x(hot), cy: y(z[key][hot]), r: 4.5, fill: z.c, stroke: 'var(--bg)', 'stroke-width': 2 }));
          const p = el('div', '', 'tip');
          p.append(el('div', yn(H.Y[hot])));
          for (const z of SR) {
            const d = el('div'),
              i = el('i');
            i.style.setProperty('--c', z.c);
            d.append(i, el('b', f(z[key][hot])), z.n);
            p.append(d);
          }
          x(hot) > W * 0.55 ? (p.style.right = W - x(hot) + 10 + 'px') : (p.style.left = x(hot) + 10 + 'px');
          kids.push(p);
        }
        const go = (e) => {
          const u = e.clientX - B.getBoundingClientRect().left;
          let k = 0;
          for (let q = 0; q <= Q1; q++) if (Math.abs(x(q) - u) < Math.abs(x(k) - u)) k = q;
          if (k !== hot) ((hot = k), pair());
        };
        const F = document.activeElement?.parentElement === B;
        B.replaceChildren(...kids);
        if (F) s.focus({ preventScroll: true });
        B.onpointermove = B.onpointerdown = go;
        B.onpointerleave = () => hot !== null && ((hot = null), pair());
        s.onkeydown = (e) => {
          const d = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
          if (!d) return;
          e.preventDefault();
          hot = Math.max(0, Math.min(Q1, (hot ?? Q1) + d));
          pair();
        };
      }
    }
    {
      const T = el('table'),
        h = el('tr');
      h.append(el('th', '年'), ...SR.flatMap((z) => [el('th', z.n + '人口'), el('th', '速度')]));
      T.append(h);
      for (const y of [-4000, -2000, -140, 230, 730, 1082, 1290, 1500, 1800, 1900, 2026]) {
        const q = H.Y.indexOf(y),
          r = el('tr');
        r.append(el('td', y < 0 ? '前' + -y : y), ...SR.flatMap((z) => [el('td', big(z.pop[q])), el('td', X2(z.sp[q]))]));
        T.append(r);
      }
      const d = $('#cwd div');
      d.style.overflowX = 'auto';
      d.append(T);
    }
    const all = () => (curve(), pair());
    all();
    let w = 0;
    new ResizeObserver(() => {
      const v = $('#cwa').clientWidth;
      if (v !== w) ((w = v), all());
    }).observe($('#cwa'));
  }
  const t = setInterval(() => {
    if (window.__map?.cu?.()?.cr && document.querySelector('#load').hidden) {
      clearInterval(t);
      start();
    }
  }, 150);
})();
