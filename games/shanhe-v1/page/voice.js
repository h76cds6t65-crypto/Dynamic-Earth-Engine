/* 「口音變了，詩還懂嗎」和「文字也會整套換掉」兩段的互動。資料由 app.js 提供 */
(() => {
  const $ = (q) => document.querySelector(q),
    el = (t, a = {}, ...c) => {
      const e = document.createElement(t);
      for (const k in a) k === 'text' ? (e.textContent = a[k]) : e.setAttribute(k, a[k]);
      e.append(...c);
      return e;
    },
    sv = (t, a = {}, x) => {
      const e = document.createElementNS('http://www.w3.org/2000/svg', t);
      for (const k in a) e.setAttribute(k, a[k]);
      if (x !== undefined) e.textContent = x;
      return e;
    },
    yn = (y) => (y < 0 ? `前 ${-y} 年` : `公元 ${y} 年`),
    big = (n) => n.toLocaleString('en');
  function start() {
    const M = window.__map,
      V = M.vs(),
      T = M.tu(),
      D = M.D,
      N = V.poem.length,
      P = $('#vop'),
      C = $('#voc'),
      R = $('#voq'),
      Y = M.years(),
      last = Y.findLastIndex((y) => y <= 2026);
    V.poem.forEach((p, i) => P.append(el('option', { value: i, text: `〈${p.n}〉${V.kind[p.k][0]}，${yn(p.y)}` })));
    function places() {
      C.replaceChildren(...V.place[+P.value].map(([c, w]) => el('option', { value: c, text: D.P[c].n + (w ? `（${w}）` : '') })));
      const p = V.poem[+P.value];
      R.min = p.q;
      R.max = last;
      R.value = Math.min(last, Math.max(p.q, Y.findLastIndex((y) => y <= p.y + 1000)));
    }
    function show() {
      const i = +P.value,
        p = V.poem[i],
        c = +C.value,
        q = +R.value,
        r = M.vrow(i, c, q),
        s = M.scr(c, Y[q]),
        wr = M.used(2, c, Y[q]);
      $('#voy').textContent = `${yn(Y[q])}，寫成 ${big(Y[q] - p.y)} 年後`;
      const tile = (n, a, b) => el('div', {}, el('span', { text: a }), el('b', { text: n }), el('small', { text: b }));
      if (!r) $('#vot').replaceChildren(el('div', {}, el('span', { text: '這裡已經改說別的話，聽不懂也讀不懂。' })));
      else
        $('#vot').replaceChildren(
          tile(r.ear + '%', '用耳朵聽', M.vlev(r.ear)),
          tile(wr ? r.eye + '%' : '—', '用眼睛讀', wr ? `${M.vlev(r.eye)}。${M.vwhy(i, c, q) || `用${M.FN(s.s)}`}` : '這時沒有人識字'),
          tile(`${r.sense}%`, '假如用記意思的字', M.vlev(r.sense)),
          tile(`${r.sound}%`, '假如用記聲音的字', M.vlev(r.sound)),
        );
      const o = [];
      p.l.reduce((a, n, l) => {
        const d = el('div', { class: 'vl' });
        for (let j = a; j < a + n; j++) {
          const w = r?.w[j] || [0, 0, 0];
          d.append(el('span', { class: `vw e${w[0]} i${w[1]}${w[2] ? ' gone' : ''}` }, el('b', { text: p.w[j] }), el('i', { text: M.bare(M.vsay(i, j, p.c, p.q)) || '—' }), el('u', { text: M.bare(M.vsay(i, j, c, q)) || '—' })));
        }
        d.append(el('p', { text: p.say[l] }));
        o.push(d);
        return a + n;
      }, 0);
      if (r) o.push(el('p', { text: `${V.kind[p.k][0]}：${M.vstate(r.craft)}${p.r && p.k !== 'rhyme' ? `；押韻：${M.vstate(r.rh)}` : ''}。用這一年這裡的口音念。` }));
      $('#vov').replaceChildren(...o);
      chart(i, q);
    }
    // 折線：整個語系裡懂大意以上的人
    function chart(i, q) {
      const p = V.poem[i],
        S = V.stat[i].slice(0, last - p.q + 1),
        G = $('#vog'),
        W = Math.max(300, Math.min(760, G.clientWidth || 340)),
        H = 230,
        L = 44,
        B = 26,
        x = (y) => L + ((y - p.y) / (2026 - p.y)) * (W - L - 12),
        y_ = (v) => 10 + (1 - v / 100) * (H - B - 14),
        g = sv('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': `〈${p.n}〉寫成以後，聽得懂、讀得懂的人的比例` });
      for (const v of [0, 50, 100]) g.append(sv('line', { x1: L, x2: W - 12, y1: y_(v), y2: y_(v), stroke: 'var(--line)' }), sv('text', { x: L - 6, y: y_(v) + 4, 'text-anchor': 'end' }, v + '%'));
      const st = 2026 - p.y > 2000 ? 500 : 250;
      for (let y = Math.ceil(p.y / st) * st; y <= 2026; y += st) if (x(y) < W - 30) g.append(sv('text', { x: x(y), y: H - 6, 'text-anchor': 'middle' }, y < 0 ? '前' + -y : y));
      const K = [
        [0, 'var(--e)', '用耳朵聽'],
        [2, 'var(--s)', '假如用記意思的字'],
        [3, 'var(--p)', '假如用記聲音的字'],
      ];
      for (const [k, c] of K)
        g.append(sv('path', { d: S.map((s, j) => (j ? 'L' : 'M') + x(Y[p.q + j]).toFixed(1) + ' ' + y_(s[k]).toFixed(1)).join(''), fill: 'none', stroke: c, 'stroke-width': 2, 'stroke-linejoin': 'round' }));
      const j = Math.min(S.length - 1, q - p.q);
      g.append(sv('line', { x1: x(Y[q]), x2: x(Y[q]), y1: 6, y2: H - B, stroke: 'var(--ink)', 'stroke-width': 1, 'stroke-dasharray': '3 3' }));
      for (const [k, c] of K) g.append(sv('circle', { cx: x(Y[q]), cy: y_(S[j][k]), r: 4.5, fill: c, stroke: 'var(--bg)', 'stroke-width': 2 }));
      const key = el('div', { class: 'k' }, ...K.map(([k, c, n]) => el('span', {}, el('i', { style: 'background:' + c }), `${n} ${S[j][k]}%`)));
      // 在圖上按或拖，等於拉上面的年份
      const pick = (e) => {
        const b = g.getBoundingClientRect(),
          y = p.y + (((e.clientX - b.left) / b.width) * W - L) * ((2026 - p.y) / (W - L - 12));
        let z = p.q;
        for (let k = p.q; k <= last; k++) if (Math.abs(Y[k] - y) < Math.abs(Y[z] - y)) z = k;
        if (z !== +R.value) {
          R.value = z;
          show();
        }
      };
      g.onpointerdown = pick;
      g.onpointermove = (e) => (e.pointerType === 'mouse' || e.buttons) && pick(e);
      G.replaceChildren(key, g);
    }
    P.onchange = () => (places(), show());
    C.onchange = show;
    R.oninput = show;
    places();
    show();
    let rz;
    addEventListener('resize', () => (clearTimeout(rz), (rz = setTimeout(show, 200))));

    // ---- 換文字 ----
    const S = $('#tus'),
      ck = (e) => T.cause[e[4]][0],
      kd = (e) => T.kind[e[1]],
      find = (f) => T.log.findIndex(f),
      done = (e, a, b) => kd(e) === 'done' && a(e[2]) && b(e[3]),
      z = [],
      put = (c, w) => c >= 0 && !z.some((v) => v[0] === c) && z.push([c, w]);
    put(
      find((l) => l.some((e) => done(e, (a) => a === 0, (b) => b > 0) && ck(e) === 'court') && l.some((e) => done(e, (a) => a > 0, (b) => b === 0) && ck(e) === 'court')),
      '兩次征服，換過去又換回來',
    );
    put(V.poem.find((p) => p.k === 'head').c, '被征服，後來借字記音');
    put(find((l) => l.some((e) => kd(e) === 'unit' && ck(e) === 'fossil') && l.some((e) => ck(e) === 'spell')), '拼法變成記號，又變回來');
    put(find((l) => l.some((e) => done(e, (a) => a === 0, (b) => b > 0) && ck(e) === 'faith')), '跟著經書換');
    put(find((l) => l.some((e) => kd(e) === 'begin' && e[2] >= 0 && ck(e) === 'school')), '自己造字');
    put(find((l) => l.some((e) => kd(e) === 'fail') && !l.some((e) => kd(e) === 'done')), '推過，沒推成');
    for (const [c, w] of z) S.append(el('option', { value: c, text: `${D.P[c].n}（${w}）` }));
    const ink = () => getComputedStyle($('#tu')).color;
    function turn() {
      const c = +S.value;
      $('#tuo').replaceChildren(
        ...T.log[c].map((e) =>
          el('figure', {}, M.signT(c, Math.min(3000, e[0] + (kd(e) === 'try' ? 0 : 1)), 190, 96, ink()), el('b', { text: `${yn(e[0])}　${M.headT(e)}` }), el('small', { text: M.whyTurn(c, e) })),
        ),
      );
      $('#tuo').scrollLeft = 0;
    }
    S.onchange = turn;
    turn();
    let n = 0;
    const w = setInterval(() => {
      if (Glyph.pick('雲', 1, -1200) || ++n > 60) {
        clearInterval(w);
        turn();
      }
    }, 500);
    matchMedia('(prefers-color-scheme:dark)').addEventListener('change', turn);
    new MutationObserver(turn).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    const go = (img, y, s) => () => {
      const st = M.st;
      st.mode = 'year';
      st.lens = 'word';
      st.word = st.sel = null;
      st.img = img;
      st.read = false;
      M.hist2(M.yq(y));
      M.chips();
      M.sync();
      $('#card').hidden = true;
      M.fly({ s, u: 0.8, v: 0.335 });
      Shell.toMap();
    };
    $('#vom').onclick = go(-20, 230, 4);
    $('#tum').onclick = go(-8, 1500, 3.9);
  }
  const t = setInterval(() => {
    if (window.__map?.vs?.() && document.querySelector('#load').hidden) {
      clearInterval(t);
      start();
    }
  }, 150);
})();
