/* 「字也從帳裡長出來」這一段的互動。資料由 app.js 提供，數字和帳由 ledger.js 畫 */
(() => {
  const $ = (q) => document.querySelector(q),
    el = (t, a = {}, ...c) => {
      const e = document.createElement(t);
      for (const k in a) k === 'text' ? (e.textContent = a[k]) : e.setAttribute(k, a[k]);
      e.append(...c);
      return e;
    },
    ink = () => getComputedStyle($('#ld')).color;
  function cv(w, h, draw, label) {
    const c = el('canvas', label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': 'true' }),
      d = Math.min(2, devicePixelRatio || 1);
    c.width = w * d;
    c.height = h * d;
    const x = c.getContext('2d');
    x.scale(d, d);
    draw(x);
    return c;
  }
  const yn = (y) => (y < 0 ? `前 ${-y} 年` : `公元 ${y} 年`);
  function start() {
    const M = window.__map,
      L = M.ld(),
      D = M.D,
      S = $('#lds'),
      I = $('#ldi'),
      R = $('#ldr'),
      born = Object.values(L.born).sort((a, b) => a.y - b.y),
      wait = (c) => (L.log[c].at(-1)[1] < 2026 ? L.log[c].at(-1)[1] - (L.log[c].find((e) => e[3] === 3)?.[1] ?? 1e4) : 0),
      late = D.P.map((_, c) => c).sort((a, b) => wait(b) - wait(a))[0],
      fade = D.P.findIndex((_, c) => L.log[c].some((e) => L.cause[e[4]][0] === 'fade'));
    for (const [c, why] of [
      ...born.map((b) => [b.c, b.cause === 'names' ? '自己想出文字' : '看過別人的字，另造一套']),
      [fade, '記過帳，後來又不記了'],
      [late, '有徽記帳，隔最久才有字'],
    ])
      if (c >= 0) S.append(el('option', { value: c, text: `${D.P[c].n}（${why}）` }));
    function place() {
      const c = +S.value,
        G = L.log[c],
        A = [
          el(
            'figure',
            {},
            cv(150, 150, (x) => Marks.draw(x, ['心'], 75, 75, 74, { c: ink(), lv: 1 })),
            el('b', { text: '一開始' }),
            el('small', { text: '記在心裡。東西少，都是熟人' }),
          ),
        ];
      for (const e of G)
        A.push(
          el(
            'figure',
            {},
            cv(150, 150, (x) => e[3] && M.tablet(x, 150, 150, c, e[0], e[3]), `${yn(e[1])}的一筆帳，${L.stage[e[3]]}`),
            el('b', { text: `${yn(e[1])}　${L.stage[e[3]]}` }),
            el('small', { text: M.whyL(c, e) }),
          ),
        );
      const w = G.find((e) => e[3] === 4),
        a = G.find((e) => e[3] > 0);
      $('#ldw').textContent = a && w ? `從第一次刻痕到寫出文字，花了 ${(w[1] - a[1]).toLocaleString('en')} 年。` : '';
      $('#ldo').replaceChildren(...A);
      $('#ldo').scrollLeft = 0;
    }
    S.onchange = place;
    const NM = ['方字區', '藤部', '鞍部', '砂部', '雪頂', '機器時代以後'],
      SY = [...Object.values(L.sys), L.zero];
    function nums() {
      const n = Math.max(1, Math.min(7999, Math.round(+I.value) || 1)),
        col = ink();
      $('#ldn').replaceChildren(
        ...SY.map((s, i) => {
          const t = Ledger.numeral(n, s),
            k = t.reduce((a, b) => a + (s.kind === 'place' && !s.digits ? b[1] : Math.max(1, b[1])), 0),
            c = cv(240, 72, (x) => Ledger.number(x, n, s, 120, 36, 228, 64, col, 'transparent'), `${n} 的${s.n}寫法`);
          return el(
            'li',
            {},
            el('b', { text: s.n }, el('span', { text: NM[i] })),
            c,
            el('small', { text: `${s.how}。這個數要 ${k} ${i === 2 ? '個結' : '個記號'}。` }),
          );
        }),
      );
    }
    I.oninput = () => {
      if (+I.value >= 1 && +I.value <= 7999) R.value = I.value;
      nums();
    };
    I.onchange = () => {
      I.value = Math.max(1, Math.min(7999, Math.round(+I.value) || 1));
      R.value = I.value;
      nums();
    };
    R.oninput = () => {
      I.value = R.value;
      nums();
    };
    place();
    nums();
    const again = () => (place(), nums());
    matchMedia('(prefers-color-scheme:dark)').addEventListener('change', again);
    new MutationObserver(again).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    let n = 0;
    const w = setInterval(() => {
      if (Glyph.pick('雲', 1, -1200) || ++n > 60) {
        clearInterval(w);
        place();
      }
    }, 500);
    $('#ldm').onclick = () => {
      const st = M.st;
      st.mode = 'year';
      st.lens = 'word';
      st.word = st.sel = null;
      st.img = -7;
      st.read = false;
      M.hist2(M.yq(-500));
      M.chips();
      M.sync();
      $('#card').hidden = true;
      M.fly({ s: 3.9, u: 0.79, v: 0.34 });
      Shell.toMap();
    };
  }
  const t = setInterval(() => {
    if (window.__map?.ld?.() && window.Ledger && document.querySelector('#load').hidden) {
      clearInterval(t);
      start();
    }
  }, 150);
})();
