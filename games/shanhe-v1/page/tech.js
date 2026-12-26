/* 「科技會突破，也會忘記」一段的互動。規則從 haz_tech.js 來，和地圖用的是同一份 */
(() => {
  const $ = (q) => document.querySelector(q),
    T = window.HazTech,
    fl = Math.floor,
    sv = (t, a = {}, x) => {
      const e = document.createElementNS('http://www.w3.org/2000/svg', t);
      for (const k in a) e.setAttribute(k, a[k]);
      if (x !== undefined) e.textContent = x;
      return e;
    },
    yr = (y) => (y < 0 ? `前 ${-y}` : `${y}`),
    sp = (y) => (y < 0 ? yr(y) : ' ' + yr(y)),
    wid = (q) => Math.max(320, Math.min(760, $(q).clientWidth || 760)),
    nm = (y) => (y >= 1e8 ? '幾乎不可能' : y >= 1e4 ? `${Math.round(y / 1e4).toLocaleString()} 萬年` : y >= 100 ? `${(Math.round(y / 10) * 10).toLocaleString()} 年` : y >= 10 ? `${Math.round(y)} 年` : '不到 10 年'),
    YRN = [0, 5, 10, 20, 40, 80, 150, 300],
    ripe = (N, y) => Math.min(1, ...N.need.map((q) => Math.max(...q.map((p) => T.grade(y, T.GIVEN.includes(p) ? 1000 : T.P.START[1], T.NODES[p].hand))) / T.P.ABLE)),
    LITN = [200, 500, 1000, 3000, 10000, 30000, 100000, 300000, 1000000],
    big = (v) => (v >= 1e4 ? `${v / 1e4} 萬人` : `${v.toLocaleString()} 人`);
  // ---------- 突破要什麼 ----------
  function rate(k, o) {
    const N = T.NODES[k],
      th = N.lane === 0,
      head = th ? 1000 : N.mode ? 700 : N.hand === 0 ? 300 : 0,
      aid = o.aid ? Object.values(N.aid).reduce((a, b) => a + b, 0) : 0,
      full = Object.keys(N.odd).length ? fl((o.odd * o.odd) / 1000) : 1000,
      craft = fl(Math.sqrt((o.pop * T.P.CRAFT) / 1000));
    return ((T.spark(craft, fl(Math.sqrt(o.lit)), head, N.hard, aid, o.mode || !N.mode, o.heard, full) * 700) / 1000) * ripe(N, o.old);
  }
  function lab1() {
    const k = $('#tk1').value,
      N = T.NODES[k],
      th = N.lane === 0,
      odd = Object.keys(N.odd).length,
      lit = LITN[+$('#tkl').value],
      o = { pop: Math.max(300000, lit * 3), lit, odd: +$('#tko').value * 100, mode: $('#tkm1').checked, aid: $('#tka').checked, heard: $('#tkh').checked, old: YRN[+$('#tkg').value] },
      w = (x) => 1 / Math.max(1e-12, rate(k, { ...o, ...x })),
      nm_ = (ks) => ks.map((p) => T.NODES[p]?.name || { plague: '剛鬧過瘟疫', flood: '剛淹過水', quake: '剛震過' }[p]).join('、');
    $('#tkls').textContent = `這一縣識字的有 ${big(lit)}`;
    $('#tkos').textContent = `解釋不了的事，攢了 ${$('#tko').value} 成`;
    $('#tkgs').textContent = `底子做了 ${o.old} 年，${(T.GRADE.findLast((g) => 1000 * ripe(N, o.old) * 0.6 >= g[0]) || ['', '粗做'])[1]}`;
    $('#tkgb').hidden = N.need.every((q) => q.some((p) => T.GIVEN.includes(p)));
    $('#tkob').hidden = !odd;
    $('#tkmb').hidden = !N.mode;
    $('#tkab').hidden = !Object.values(N.aid).some((v) => v);
    $('#tkmt').textContent = N.mode ? `已經有「${T.NODES[N.mode].name}」這種想法` : '';
    $('#tkat').textContent = `幫手都在：${nm_(Object.keys(N.aid).filter((p) => N.aid[p]))}`;
    const R = [
        ['照上面這樣', w({})],
        N.mode && [o.mode ? '沒有那種想法' : '有了那種想法', w({ mode: !o.mode })],
        odd && ['怪事攢滿', w({ odd: 1000 })],
        o.old < 150 && !$('#tkgb').hidden && ['底子練到很熟', w({ old: 300 })],
        ['識字的多一百倍', w({ lit: o.lit * 100, pop: o.pop * 10 })],
        [o.heard ? '沒聽過別人會' : '聽說別人做得出來', w({ heard: !o.heard })],
      ].filter(Boolean),
      m = Math.log10(Math.max(...R.map((r) => Math.min(1e8, r[1])), 100)),
      x = w({});
    $('#tkr').innerHTML =
      `<p class="eq">${N.name}：一縣自己想，平均要等 ${nm(x)}</p>` +
      R.map((r, i) => `<div class="r${i ? '' : ' on'}"><b>${r[0]}</b><u><i style="--w:${Math.max(3, (100 * Math.log10(Math.min(1e8, Math.max(1.5, r[1])))) / m).toFixed(1)}"></i></u><em>${nm(r[1])}</em></div>`).join('') +
      `<p class="t">長條是十倍一級，短一截就快好幾倍。五十個這樣的縣一起想，平均 ${nm(x / 50)}就有一個想出來。先要會：${N.need.map((q) => q.map((p) => T.NODES[p].name).join('或')).join('、') || '沒有'}。${N.stuff.length ? `材料：${N.stuff.map((s) => T.STUFF[s][0]).join('、')}。` : ''}${th ? '' : '底子或材料少一樣，就等不到。'}</p>`;
  }
  // ---------- 忘掉：同一種處境試四百次 ----------
  const MENN = [1, 2, 3, 5, 8, 12, 20, 40, 100, 300],
    BKN = [0, 1, 2, 5, 10, 30, 100];
  function tries(o) {
    let h = 20261224;
    const u = () => ((h = (Math.imul(h, 1103515245) + 12345) & 0x7fffffff), fl(h / 2147484)),
      out = { know: 0, book: 0, near: 0, lost: 0 };
    for (let n = 0; n < 400; n++) {
      let m = T.whole(o.men * (1 - o.hit), u()),
        b = T.whole(o.book * (1 - o.hit * 0.7), u());
      const want = Math.max(1, o.men);
      for (let y = 0; y < 100; y += 20) {
        if (m > 0) {
          m = T.whole(T.shake(T.pupils(m, want, 20, o.hand, b, 1000, o.think), 20, u(), b), u());
          b = T.whole(o.lit && m ? T.shelf(T.rot(b, 20), (o.book * m) / want, 20) : T.rot(b, 20), u());
        } else {
          b = T.whole(T.rot(b, 20), u());
          if (b > 0 && o.lit && T.odds((((T.READ[o.hand] / 1000) * T.P.STUDY) / 1000) * Math.min(3, b) / 3, 20) * 1000 > u()) m = 2;
          else if (o.near && T.odds(0.006, 20) * 1000 > u()) m = 2;
        }
      }
      out[T.judge(m, b, o.lit ? 1 : 0, o.near, 0)]++;
    }
    return out;
  }
  function lab2() {
    const k = $('#tk2').value,
      N = T.NODES[k],
      o = { hand: N.hand, think: N.lane === 0, men: MENN[+$('#tkn').value], book: BKN[+$('#tkb').value], hit: +$('#tkd').value / 100, lit: $('#tkw').checked, near: $('#tkj').checked },
      R = tries(o),
      L = [
        ['know', '還有人會', 'var(--jade)'],
        ['book', '只剩書', 'light-dark(#5b86ad,#8fb8dc)'],
        ['near', '忘了，鄰縣還會', 'light-dark(#b07a2a,#dba95a)'],
        ['lost', '真的忘了', 'var(--cin)'],
      ],
      p = (v) => Math.round(v / 4);
    $('#tkns').textContent = `會的有 ${o.men} 個人`;
    $('#tkbs').textContent = o.book ? `寫下來的有 ${o.book} 本` : '一本書也沒有';
    $('#tkds').textContent = o.hit ? `一場大災帶走 ${Math.round(o.hit * 100)}%` : '沒有遇到大災';
    $('#tkf').innerHTML =
      `<p class="eq">一百年後，每一百次有 ${p(R.lost)} 次真的忘了</p><div class="sb2" role="img" aria-label="${L.map((l) => `${l[1]} ${p(R[l[0]])}%`).join('，')}">${L.filter((l) => R[l[0]]).map((l) => `<i style="--w:${R[l[0]] / 4};--c:${l[2]}"></i>`).join('')}</div><p class="lg">${L.map((l) => `<span><i style="--c:${l[2]}"></i>${l[1]} ${p(R[l[0]])}</span>`).join('')}</p>` +
      `<p class="t">${N.name}${['看書就學得會', '看書學得會一半，其餘靠摸索', '光看書很難學會', '非師傅帶不可，光看書幾乎學不會'][N.hand]}。${N.life ? `沒有人會以後，舊的還能用 ${N.life} 年左右。` : ''}</p>`;
  }
  // ---------- 和真實的比 ----------
  function dots() {
    const C = JSON.parse($('#tkc').dataset.c),
      W = wid('#tkc'),
      H = Math.min(430, W * 0.92),
      x0 = 54,
      y1 = H - 40,
      lo = Math.log(2076 - 2016),
      hi = Math.log(2076 + 4200),
      X = (y) => x0 + ((hi - Math.log(2076 - Math.max(-4000, Math.min(2016, y)))) / (hi - lo)) * (W - x0 - 14),
      Y = (y) => y1 - ((hi - Math.log(2076 - Math.max(-4000, Math.min(2016, y)))) / (hi - lo)) * (y1 - 12),
      s = sv('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': '每樣東西真實第一次出現的年份，和機制算出來的年份' }),
      tick = [-3000, -1000, 0, 1000, 1500, 1800, 1900, 1970];
    for (const t of tick) s.append(sv('line', { x1: X(t), x2: X(t), y1: 12, y2: y1, stroke: 'var(--line)' }), sv('line', { x1: x0, x2: W - 14, y1: Y(t), y2: Y(t), stroke: 'var(--line)' }), sv('text', { x: x0 - 6, y: Y(t) + 4, 'text-anchor': 'end' }, t ? yr(t) : '元年'));
    for (const t of W < 480 ? [-3000, 0, 1500, 1800, 1970] : tick) s.append(sv('text', { x: X(t), y: y1 + 17, 'text-anchor': 'middle' }, t ? yr(t) : '元年'));
    s.append(sv('text', { x: W - 14, y: y1 + 34, 'text-anchor': 'end' }, '真實的年份'), sv('text', { x: x0 + 4, y: 24 }, '算出來的年份'), sv('path', { d: `M${X(-4000)} ${Y(-4000)}L${X(2016)} ${Y(2016)}`, stroke: 'var(--mut)', 'stroke-width': 1.5, fill: 'none' }));
    const PT = C.map((c) => {
      const p = [X(c[1]), Y(c[2]), c];
      s.append(sv('line', { x1: p[0], x2: p[0], y1: Y(c[3]), y2: Y(c[4]), stroke: c[5] ? 'var(--b)' : 'var(--a)', 'stroke-width': 1.2, opacity: 0.4 }));
      return p;
    });
    for (const p of PT) s.append(sv('circle', p[2][5] ? { cx: p[0], cy: p[1], r: 5.5, fill: 'var(--b)', stroke: 'var(--bg)', 'stroke-width': 1.5 } : { cx: p[0], cy: p[1], r: 4.6, fill: 'var(--bg)', stroke: 'var(--a)', 'stroke-width': 2.2 }));
    const pick = s.appendChild(sv('circle', { r: 11, cx: -99, cy: -99, fill: 'none', stroke: 'var(--ink)', 'stroke-width': 2 }));
    s.onpointerdown = s.onpointermove = (e) => {
      const b = s.getBoundingClientRect(),
        k = W / b.width,
        x = (e.clientX - b.left) * k,
        y = (e.clientY - b.top) * k,
        p = PT.reduce((m, v) => ((d) => (d < m[0] ? [d, v] : m))(Math.hypot(v[0] - x, v[1] - y)), [32, null])[1];
      if (!p) return;
      const c = p[2];
      pick.setAttribute('cx', p[0]);
      pick.setAttribute('cy', p[1]);
      $('#tkcr').textContent = `${c[0]}：真實約${sp(c[1])} 年，算出來是${sp(c[2])} 年（九成的時候在${sp(c[3])} 到 ${yr(c[4])} 年）。${c[5] ? '考試用。' : '調整用。'}`;
    };
    const L = document.createElement('p');
    L.className = 'lg';
    L.innerHTML = '<span><svg width="13" height="13"><circle cx="6.5" cy="6.5" r="5.5" fill="var(--b)"/></svg>考試用</span><span><svg width="13" height="13"><circle cx="6.5" cy="6.5" r="4.6" fill="none" stroke="var(--a)" stroke-width="2.2"/></svg>調整用</span><span>直線是九成的範圍</span>';
    $('#tkc').replaceChildren(s, L);
  }
  function opts(q, ks, v) {
    $(q).innerHTML = T.LANES.map((n, l) => ((L) => (L.length ? `<optgroup label="${n}">${L.map((k) => `<option value="${k}">${T.NODES[k].name}</option>`).join('')}</optgroup>` : ''))(ks.filter((k) => T.NODES[k].lane === l))).join('');
    $(q).value = v;
  }
  function start() {
    opts('#tk1', T.KEYS.filter((k) => !T.GIVEN.includes(k)), 'laws');
    opts('#tk2', T.KEYS.filter((k) => !['myth', 'farm'].includes(k)), 'clock');
    for (const q of ['#tk1', '#tkl', '#tkg', '#tko', '#tkm1', '#tka', '#tkh']) $(q).addEventListener('input', lab1);
    for (const q of ['#tk2', '#tkn', '#tkb', '#tkd', '#tkw', '#tkj']) $(q).addEventListener('input', lab2);
    $('#tkgo').onclick = () => {
      window.__map.treeOpen(-1);
      Shell.toMap();
    };
    lab1();
    lab2();
    dots();
    const wd = () => $('#tech').clientWidth;
    let w = wd();
    addEventListener('resize', () => wd() !== w && ((w = wd()), dots()));
  }
  const go = () => (window.__map?.tn?.() ? start() : setTimeout(go, 200));
  go();
})();
