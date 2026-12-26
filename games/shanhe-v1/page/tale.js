/* 「事實不變，講法會變」這一段的互動。資料和規則都由 app.js 提供，這裡只有版面 */
(() => {
  const $ = (q) => document.querySelector(q),
    el = (t, a = {}, ...c) => {
      const e = document.createElement(t);
      for (const k in a) k === 'text' ? (e.textContent = a[k]) : k.startsWith('on') ? (e[k] = a[k]) : e.setAttribute(k, a[k]);
      e.append(...c);
      return e;
    },
    yn = (y) => (y < 0 ? `前 ${-y} 年` : `公元 ${y} 年`);
  function start() {
    const M = window.__map,
      D = M.D,
      Y = M.hist().Y,
      L = M.lo(),
      F = L.fact,
      n = D.P.length;
    let e = 6,
      q = Y.indexOf(1082);
    $('#lfs').append(...F.map((f, i) => el('option', { value: i, text: `${f.n}（${yn(f.y)}）` })));
    $('#lfs').value = e;
    const T = $('#lfy');
    T.max = Y.length - 1;
    // 同一年裡，挑四個講法差最多的地方：發生地排第一，其他先挑不同程度、再挑人多的
    function four() {
      const c0 = F[e].c,
        o = [c0],
        all = [...Array(n).keys()].filter((c) => c !== c0 && M.told(c, e, q)).sort((a, b) => (D.P[b].p || 0) - (D.P[a].p || 0) || a - b),
        key = (c) => M.told(c, e, q).v.join('');
      for (const lv of [0, 1, 2, 3]) {
        const c = all.find((c) => M.told(c, e, q).lv === lv && !o.some((x) => key(x) === key(c)));
        if (c !== undefined && o.length < 4 && (M.told(c0, e, q)?.lv !== lv || all.length < 12)) o.push(c);
      }
      for (const c of all) {
        if (o.length > 3) break;
        if (!o.some((x) => M.told(x, e, q) && key(x) === key(c))) o.push(c);
      }
      return o;
    }
    function draw() {
      const f = F[e];
      if (q < f.q) q = f.q;
      T.min = f.q;
      T.value = q;
      T.setAttribute('aria-valuetext', yn(Y[q]));
      $('#lfo').textContent = `${yn(Y[q])}，過了 ${Y[q] - f.y} 年`;
      const tr = $('#lft');
      tr.replaceChildren();
      M.tellTo(tr, M.telling(f.c, e, f.q, { v: [0, 0, 0, 0, 0, 0, 0], nm: L.names[L.nr[f.c][e][1]], b: '', w: -1, g: -1 }));
      const N = [0, 0, 0, 0];
      for (let c = 0; c < n; c++) {
        const r = M.told(c, e, q);
        if (r) N[r.lv]++;
      }
      const all = N.reduce((a, b) => a + b, 0);
      $('#lfn').replaceChildren(
        el('p', { role: 'img', 'aria-label': L.level.map((t, i) => `${t} ${N[i]} 縣`).join('、') }, ...N.map((v, i) => el('i', { style: `flex:${v} 0 0;background:${M.LVC[i]}` })).filter((_, i) => N[i])),
        el('small', { text: `${all} 縣有人講：` + L.level.map((t, i) => `${t} ${N[i]}`).filter((_, i) => N[i]).join('、') }),
      );
      $('#lfc').replaceChildren(
        ...four().map((c) => {
          const r = M.told(c, e, q),
            p = el('p');
          if (r) M.tellTo(p, M.telling(c, e, q, r));
          else p.textContent = '這裡已經沒有人講了。';
          const k = r ? M.rootsT(c, e, q).filter((x) => x.p !== undefined).at(-1) : null;
          return el('article', { style: `--c:${r ? M.LVC[r.lv] : 'transparent'}` }, el('h4', { text: M.cn(c, q) + (c === F[e].c ? '（發生的地方）' : '') }), el('b', { text: r ? L.level[r.lv] : '忘了' }), p, el('small', { text: k ? `最近一次走樣：${yn(k.y)}，${k.w}。` : r ? '到現在還沒走樣。' : '' }));
        }),
      );
    }
    $('#lfs').onchange = (x) => {
      e = +x.target.value;
      q = Math.max(F[e].q, Y.indexOf(F[e].y > 1500 ? 3000 : 1082));
      draw();
    };
    T.oninput = () => ((q = +T.value), draw());
    draw();
    // 一個故事留下的東西：從事實一路到祠、地名、人名、圖
    const G = $('#lgs');
    G.append(...F.map((f, i) => el('option', { value: i, text: f.n })));
    G.value = 0;
    const at = (c, q) => M.cn(c, q),
      li = (y, b, p, no, ...x) => Object.assign(el('li', no ? { class: 'no' } : {}, el('time', { text: y }), el('div', {}, el('b', { text: b }), el('p', { text: p }), ...x)), { y: no ? 1e6 : (y[0] === '前' ? -1 : 1) * +y.match(/\d+/)[0] }),
      pict = (m, v, tool, t) => {
        const c = el('canvas', { role: 'img', 'aria-label': t });
        c.width = c.height = 264;
        const d = () => c.getContext('2d').drawImage(Picture.icon(m, v, tool, 264, { r: 0.12 }), 0, 0);
        d();
        return c;
      };
    function left() {
      const e = +G.value,
        f = F[e],
        o = M.leftOf(e),
        I = M.im(),
        idx = (y) => Math.max(0, Y.findIndex((v) => v >= y)),
        A = [li(yn(f.y), f.n, `在${D.P[f.c].n}，真的發生過。`)];
      A.push(o.legend ? li(yn(Y[o.legend[1]]), '變成傳說', `${at(...o.legend)}最先忘了實情。過了 ${Y[o.legend[1]] - f.y} 年。`) : li('還沒有', '傳說', '到公元 3000 年，還沒有人把它講成傳說。', 1));
      A.push(o.own ? li(yn(o.own[2]), '第一座祠', `${at(o.own[1], idx(o.own[2]))}信的人夠多，自己立了祠。`) : li('還沒有', '祠', '拜的人不夠多，沒有立祠。', 1));
      if (o.own) {
        const r = o.road,
          s = o.sea;
        A.push(r || s ? li(yn((r && s ? (r[2] < s[2] ? r : s) : r || s)[2]), '分到別的地方', [r && `沿道路從${at(r[3], idx(r[2]))}分到${at(r[1], idx(r[2]))}`, s && `坐船從${at(s[3], idx(s[2]))}分到${at(s[1], idx(s[2]))}（${yn(s[2])}）`].filter(Boolean).join('；') + `。前後一共立過 ${o.sh} 座${o.shut ? `，後來關掉 ${o.shut} 座` : ''}。`) : li('還沒有', '分祠', `一共 ${o.sh} 座，都是各地自己立的，還沒有人把它帶遠。`, 1));
      }
      A.push(o.place ? li(yn(o.place.a[1]), `${o.place.old}改叫${o.place.a[2]}`, `${M.whyP(o.place.c, o.place.a)}。因為這個故事改名的，前後有 ${o.places} 次。`) : li('還沒有', '地名', '沒有地方因為它改名。', 1));
      A.push(o.name && o.name.v >= 10 ? li(yn(Y[o.name.q]), `人名裡有「${o.key}」`, `${at(o.name.c, o.name.q)}最多，每一百人約有 ${Math.round(o.name.v / 10)} 個，像是${o.key}生、${o.key}保、${o.key}安。`) : li('還沒有', '人名', '信的人太少，名字裡看不出來。', 1));
      if (o.pic) {
        const { c, m, q, a, b } = o.pic,
          y = Y[q];
        A.push(li(yn(y), `${at(c, q)}改了${I.motifs[m].n}的樣子`, `${M.why('tale', { tale: e, how: o.pic.how }, c, y, m, 0, -1)}。照這個故事改圖，前後有 ${o.pics} 次。`, 0, el('figure', {}, ...(a ? [pict(m, a, M.pst(c, y), '改之前')] : []), pict(m, b, M.pst(c, y), '改之後'), el('figcaption', { text: a ? '左邊是改之前，右邊是改之後' : '第一次畫出來就是這樣' }))));
      } else A.push(li('還沒有', '圖', '沒有圖因為它改樣子。', 1));
      $('#lfg').replaceChildren(...A.map((x, i) => [x, i]).sort(([a, i], [b, j]) => a.y - b.y || i - j).map((x) => x[0]));
      $('#lgo').hidden = !o.sh;
    }
    G.onchange = left;
    left();
    matchMedia('(prefers-color-scheme:dark)').addEventListener('change', left);
    $('#lgo').onclick = () => {
      const e = +G.value,
        st = M.st,
        z = M.leftOf(e).own[1],
        s = M.hist().site[z];
      st.mode = 'year';
      M.hist2(Y.findIndex((v) => v >= 1800));
      if (M.leftOf(e).own[2] > 1800) M.hist2(Y.length - 1);
      st.lens = 'word';
      st.word = null;
      st.read = false;
      st.img = 20 + e;
      st.sel = null;
      M.chips();
      M.sync();
      $('#card').hidden = true;
      M.fly({ s: 4.1, u: s[0] / 32768, v: (s[1] / 32768) * 2 });
      Shell.toMap();
    };
    // 一個縣的信仰和文化，隨時間
    const PL = [[54, 0], [104, 0], [127, 0], [122, 0], [150, 0], [33, 0], [277, 0]].map((a) => a[0]),
      S = $('#lbs');
    S.append(...PL.map((c) => el('option', { value: c, text: D.P[c].n + '，' + L.faith[M.trait(c, 0).lang[1]][0] + '的地方' })));
    function belief() {
      const c = +S.value;
      $('#lbb').replaceChildren(
        ...[-4000, -500, 230, 670, 1082, 1500, 1800, 1932, 2026].map((y) => {
          const i = Y.indexOf(y) < 0 ? Y.findIndex((v) => v >= y) : Y.indexOf(y),
            a = M.faiths(c, i).filter((x) => x[0] >= 2);
          return el(
            'div',
            {},
            el('b', { text: yn(Y[i]) }),
            el('p', { role: 'img', 'aria-label': a.map(([v, b]) => `${M.fnm(b, c, i)} ${v}%`).join('、') }, ...a.map(([v, b]) => el('i', { style: `flex:${v} 0 0;background:${M.bcolr(b)}` }))),
            el('small', { text: `${a.slice(0, 4).map(([v, b]) => `${M.fnm(b, c, i)} ${v}%`).join('、')}。${M.cuN(M.culOf(c, i))}${M.cnAt(c, i) ? `。改叫${M.cn(c, i)}` : ''}` }),
          );
        }),
      );
    }
    S.onchange = belief;
    S.value = PL[0];
    belief();
  }
  const t = setInterval(() => {
    if (window.__map?.lo?.() && document.querySelector('#load').hidden) {
      clearInterval(t);
      start();
    }
  }, 150);
})();
