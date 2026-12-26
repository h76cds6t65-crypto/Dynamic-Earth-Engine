/* 「圖跟著人和文字，慢慢變」這一段的互動。資料和規則都由 app.js 提供，這裡只有版面 */
(() => {
  const $ = (q) => document.querySelector(q),
    el = (t, a = {}, ...c) => {
      const e = document.createElement(t);
      for (const k in a) k === 'text' ? (e.textContent = a[k]) : k.startsWith('on') ? (e[k] = a[k]) : e.setAttribute(k, a[k]);
      e.append(...c);
      return e;
    };
  function start() {
    const M = window.__map,
      D = M.D,
      Y = M.hist().Y,
      I = M.im(),
      z = Math.min(2, devicePixelRatio || 1),
      yn = (y) => (y < 0 ? `前 ${-y} 年` : `公元 ${y} 年`),
      now = Y.indexOf(2026),
      art = (m, v, t, s, l) => {
        const c = el('canvas', { role: 'img', 'aria-label': l });
        c.width = c.height = s * z;
        c.getContext('2d').drawImage(Picture.icon(m, v, t, s * z, { r: 0.12 }), 0, 0);
        return c;
      };
    // 挑幾個走法不同的地方
    const PL = [[524, '水獸怎麼長成現在這樣', 2], [113, '獅子一路走到東方', 3], [288, '魚和餘唸成了一樣', 5], [182, '太陽裡的鳥少了一隻腳', 0], [264, '手藝失傳的地方', 2], [104, '海東', 0], [127, '瀾川中部', 1]];
    let c = PL[0][0],
      m = PL[0][2];
    $('#imp').append(...PL.map(([i, t]) => el('option', { value: i, text: `${D.P[i].n}，${t}` })));
    $('#imm').append(...I.motifs.map((o, i) => el('button', { 'data-m': i, text: o.n, onclick: () => ((m = i), draw()) })));
    $('#imp').onchange = (e) => {
      c = +e.target.value;
      m = PL.find((p) => p[0] === c)[2];
      draw();
    };
    function draw() {
      const R = M.roots(c, m, now),
        n = R.filter((r) => r.p !== undefined).length;
      document.querySelectorAll('#imm button').forEach((b) => b.setAttribute('aria-pressed', +b.dataset.m === m));
      $('#ims').textContent = R.length ? `到 2026 年改過 ${n} 次${n ? '，往右滑看每一次的原因' : ''}。` : `這裡還沒有人畫過${I.motifs[m].n}。`;
      $('#imo').replaceChildren(
        ...R.map((r) =>
          el(
            'figure',
            r.big ? { class: 'big' } : {},
            art(m, r.a, M.pst(r.c, Y[r.q]), 180, r.t),
            el('b', { text: r.q ? yn(Y[r.q]) : '源頭' }),
            el('span', { text: r.t.replace('　→　', ' → ') }),
            el('small', { text: [r.w, r.s].filter(Boolean).join('。') + '。' }),
          ),
        ),
      );
      $('#imo').scrollLeft = 0;
      const l = R.at(-1);
      $('#imt').replaceChildren(...(l ? Picture.TOOL.map(([t], i) => el('figure', {}, art(m, l.a, i, 128, t), el('b', { text: t }))) : []));
    }
    draw();
    // 字和圖同一個源頭
    const pair = () => {
      $('#img').replaceChildren(
        ...[['日', 0], ['鳥', 1], ['龍', 2], ['木', 4], ['魚', 5]].map(([w, k]) => {
          const a = el('canvas', { role: 'img', 'aria-label': '甲骨文的' + w });
          a.width = a.height = 90 * z;
          const x = a.getContext('2d');
          x.scale(z, z);
          x.fillStyle = '#d9d2b4';
          x.fillRect(0, 0, 90, 90);
          Glyph.text(x, w, 45, 45, 66, 1, { c: '#4a3a26', y: -1150 });
          const o = Glyph.origin(w, 1, -1150);
          return el('figure', {}, a, art(k, I.proto[k][0], 1, 90, '瀾川最早的' + I.motifs[k].n), el('figcaption', { text: `甲骨文「${w}」${o ? '，' + o : ''}` }));
        }),
      );
    };
    document.addEventListener('relics', pair);
    Glyph.pick('日', 1) && pair();
    // 文明的組成
    const COL = ['#c79a3a', '#7470b4', '#4f9d5e', '#b4567f', '#c98a54', '#3f8da6', '#8d7462'],
      t = 104;
    $('#imc').append(
      ...[-600, 500, 1082, 1400, 1800, 2026].map((y) => {
        const q = Y.indexOf(y),
          a = M.civ(t, q),
          s = M.script(t, y),
          o = a.map((v, i) => [v, i]).filter((v) => v[0] > 40).sort((p, r) => r[0] - p[0]);
        return el(
          'div',
          {},
          el('b', { text: yn(y) }),
          el('p', { role: 'img', 'aria-label': o.map(([v, i]) => `${I.far[i]} ${Math.round(v / 10)}%`).join('、') }, ...o.map(([v, i]) => el('i', { style: `flex:${v} 0 0;background:${COL[i]}` }))),
          el('small', { text: `${o.slice(0, 3).map(([v, i]) => `${I.far[i]} ${Math.round(v / 10)}%`).join('、')}。${s.st ? '用' + Glyph.FAM[s.fam][0] + (s.two !== null ? '，官府還用' + Glyph.FAM[s.two][0] : '') : '還沒有文字'}` }),
        );
      }),
    );
  }
  const t = setInterval(() => {
    if (window.__map?.im?.() && document.querySelector('#load').hidden) {
      clearInterval(t);
      start();
    }
  }, 150);
})();
