/* 「字從部落的記號長出來」這一段的互動。資料由 app.js 提供，圖由 mark.js 畫 */
(() => {
  const $ = (q) => document.querySelector(q),
    el = (t, a = {}, ...c) => {
      const e = document.createElement(t);
      for (const k in a) k === 'text' ? (e.textContent = a[k]) : e.setAttribute(k, a[k]);
      e.append(...c);
      return e;
    },
    dark = matchMedia('(prefers-color-scheme:dark)'),
    ink = () => getComputedStyle($('#mk')).color;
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
  function start() {
    const M = window.__map,
      K = M.mk(),
      D = M.D,
      N = Marks.name,
      stems = [...new Set(D.P.map((p) => p.n[0]))].sort((a, b) => (K.look[b].length > 1) - (K.look[a].length > 1)),
      S = $('#mks'),
      F = $('#mkf');
    S.append(...stems.map((k) => el('option', { value: k, text: `${k}（${N(K.look[k][0])}）` })));
    S.value = '淇';
    function word() {
      const k = S.value,
        [a, b] = [...K.look[k]],
        twin = stems.filter((x) => x !== k && K.look[x][0] === a).slice(0, 3),
        fig = (d, t, s, old, bg) => el('figure', old ? { class: 'old' } : {}, d, el('b', { text: t }), el('small', { text: s }));
      $('#mkw').textContent = `最早只畫${N(a)}。${twin.length ? `${twin.join('、')}也畫${N(a)}，${b ? `所以${k}再加${N(b)}。` : '只能靠嘴上說清楚。'}` : '附近沒有人畫一樣的，不用再加。'}`;
      const A = [fig(cv(132, 132, (x) => Marks.draw(x, [a], 66, 66, 104, { lv: 0, c: '#7a2413' }), `${k}最早的記號`), '前 4000 年', '畫在陶器和獸皮上，看得出是什麼', 1), fig(cv(132, 132, (x) => Marks.draw(x, [a], 66, 66, 104, { lv: 2, c: '#7a2413' }), `${k}簡化的記號`), '用了兩千年', '細節省掉，只剩一樣粗的線', 1)];
      if (b) A.push(fig(cv(132, 132, (x) => Marks.draw(x, [a, b], 66, 66, 84, { lv: 2, c: '#7a2413' }), `${k}加了一張圖`), '分不清了', `加上${N(b)}`, 1));
      const nm = ['甲骨文', '金文', '小篆', '隸書'],
        yr = [-1200, -850, -100, 120];
      for (let s = 1; s < 5; s++) {
        const p = Glyph.pick(k, s, yr[s - 1]);
        if (!p || p.miss) continue;
        A.push(fig(cv(132, 132, (x) => (Glyph.at(yr[s - 1]), Glyph.text(x, k, 66, 66, 100, s, { c: ink(), y: yr[s - 1] })), `${k}的${nm[s - 1]}`), nm[s - 1], Glyph.origin(k, s, yr[s - 1])));
      }
      A.push(fig(cv(132, 132, (x) => Glyph.text(x, k, 66, 66, 96, 5, { c: ink() }), `${k}的楷書`), '楷書', '今天的寫法'));
      $('#mko').replaceChildren(...A);
      $('#mko').scrollLeft = 0;
    }
    S.onchange = word;
    for (const f in K.script) F.append(el('option', { value: f, text: `${Glyph.FAM[f][0]}（${D.P[K.script[f].c].n}，${K.script[f].y < 0 ? '前 ' + -K.script[f].y : '公元 ' + K.script[f].y} 年）` }));
    function abc() {
      const f = +F.value,
        P = Glyph.pack(f);
      $('#mka').replaceChildren(
        ...K.script[f].s.map((r) => {
          const w = 230,
            z = 42,
            c = cv(w, 46, (x) => {
              const col = ink(),
                L = P.signs[r.k];
              if (r.p) {
                Marks.draw(x, [r.p], 24, 23, z, { c: col });
                r.m.forEach((m, i) => Marks.lines(x, m, 82 + i * 56, 23, z - 6, { c: col }));
              } else Marks.lines(x, P.signs.n || [], 138, 23, z - 6, { c: col });
              Marks.lines(x, L, 204, 23, z - 4, { c: col });
              x.fillStyle = col;
              x.globalAlpha = 0.45;
              for (const X of r.p ? [53, 110, 171] : [171]) {
                x.beginPath();
                x.moveTo(X - 2, 19);
                x.lineTo(X + 3, 23);
                x.lineTo(X - 2, 27);
                x.fill();
              }
            }, `${r.k} 的來歷`),
            who = r.t === 'tribe' ? `${K.tb[r.i].k}部的徽記` : r.t === 'place' ? `${D.P[r.i].n[0]}這個地方的記號` : r.t === 'derive' ? '' : '身邊的東西';
          return el('figure', {}, c, el('figcaption', {}, el('b', { text: r.k === '0' ? '無輔音' : r.k.replace('+', '') }), r.t === 'derive' ? '從 n 加一筆，沒有自己的圖' : `${who}：${N(r.p)}，叫 `, el('i', { text: r.w || '' })));
        }),
      );
    }
    F.onchange = abc;
    word();
    abc();
    const again = () => (word(), abc());
    dark.addEventListener('change', again);
    new MutationObserver(again).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    // 古文字的檔案比較大，晚一點才到
    let n = 0;
    const w = setInterval(() => {
      if (Glyph.pick('雲', 1, -1200) || ++n > 60) {
        clearInterval(w);
        word();
      }
    }, 500);
    $('#mkm').onclick = () => {
      const st = M.st;
      st.mode = 'year';
      st.lens = 'realm';
      st.word = st.img = st.sel = null;
      st.read = false;
      M.hist2(0);
      M.chips();
      M.sync();
      $('#card').hidden = true;
      M.fly({ s: 4.3, u: 0.8, v: 0.33 });
      Shell.toMap();
    };
  }
  const t = setInterval(() => {
    if (window.__map?.mk?.() && document.querySelector('#load').hidden) {
      clearInterval(t);
      start();
    }
  }, 150);
})();
