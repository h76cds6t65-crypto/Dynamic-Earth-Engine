/* 「天災隔幾代就來一次」一段的互動。資料由 app.js 提供 */
(() => {
  const $ = (q) => document.querySelector(q),
    Z = window.Haz,
    sv = (t, a = {}, x) => {
      const e = document.createElementNS('http://www.w3.org/2000/svg', t);
      for (const k in a) e.setAttribute(k, a[k]);
      if (x !== undefined) e.textContent = x;
      return e;
    },
    yn = (y) => (y < 0 ? `前 ${-y}` : `${y}`);
  // 六個時代會的東西；最後兩個數是平常一人經手幾馱貨、遠方救濟
  const ERA = [
      ['部落', [], 0.01, 0],
      ['磚瓦和堤', ['brick', 'water', 'write'], 0.2, 0],
      ['印刷和帆船', ['brick', 'water', 'write', 'paper', 'ship'], 0.65, 0],
      ['蒸汽和鐵路', ['brick', 'water', 'write', 'paper', 'ship', 'steam', 'rail'], 1.2, 0],
      ['有了電', ['brick', 'water', 'write', 'paper', 'ship', 'steam', 'rail', 'electric', 'frame'], 2.3, 240],
      ['衛星和網路', ['brick', 'water', 'write', 'paper', 'ship', 'steam', 'rail', 'electric', 'frame', 'net'], 10, 490],
    ],
    fl = Math.floor,
    KD = {
      quake: {
        n: '地震',
        max: 10,
        v: 6,
        s: (x) => `規模 ${(6.5 + x * 0.25).toFixed(2).replace(/0$/, '')}，離二十公里`,
        r: (x, t) => {
          const l = Z.shake(Math.round(65 + x * 2.5), 20),
            g = Z.guard('quake', t),
            a = Z.crush(l, ['brick']);
          return { d: Z.crush(l, t), g: g[1], b: Z.damage(fl(((Math.min(900, fl((a / 12000) * 1000)) + (l >= 800 ? 60 : 0)) * g[0]) / 1000), t), o: Z.outage(Math.min(1000, fl(a / 9)), t) };
        },
      },
      storm: {
        n: '颱風',
        max: 10,
        v: 6,
        s: (x) => `最大風速每秒 ${33 + x * 5} 公尺，淺灘外海，剛好漲潮，三成的人住低地`,
        r: (x, t) => {
          const w = Math.round((33 + x * 5) / 0.514),
            cm = Z.surge(w, 600, 200),
            g = Z.guard('storm', t);
          return { d: Z.drown(cm, 300, t) + Z.gale(w, t), g: g[1], b: Z.damage(Math.min(500, (w - 60) * 4 + fl((300 * Math.min(900, cm)) / 2500)), t), o: Z.outage(Math.min(900, Math.max(0, w - 50) * 12), t) };
        },
      },
      flood: {
        n: '洪水',
        max: 2,
        v: 1,
        s: (x) => ['一處決口', '好幾處決口', '河改了道'][x] + '，一半的人住河邊低地',
        r: (x, t) => {
          const g = Z.guard('flood', t);
          return { d: Z.breach(x + 1, 500, t), g: g[1], b: Z.damage(fl((fl((500 * [20, 45, 80][x]) / 100) * g[0]) / 1000), t), o: Z.outage(fl((500 * (x + 1)) / 3) * 2, t) };
        },
      },
      drought: {
        n: '乾旱',
        max: 6,
        v: 1,
        s: (x) => `連著 ${x + 1} 年沒收成，半乾的農地`,
        r: (x, t, e) => {
          const kept = Z.store(t, t.includes('write'), false),
            br = Z.haul(fl(e[2] * 300000), 300000, t, 500, e[3]),
            h = Z.hunger(Z.dry(2, 1000, 450), x + 1, kept, br);
          return { d: h[1], g: null, how: `倉裡有 ${Math.round((kept * 12) / 1000)} 個月的糧，每年運得進 ${Math.round(br / 10)}%`, f: h[2] };
        },
      },
      plague: {
        n: '瘟疫',
        max: 7,
        v: 0,
        s: (x) => (x ? `${x} 成的人得過` : '從來沒有人得過'),
        r: (x, t) => ({ d: Z.sick(true, 1000, x * 100, t), g: Z.guard('plague', t)[1] }),
      },
    };
  const pc = (d) => (d <= 0 ? '0' : d < 10 ? `${d}/十萬` : d < 1000 ? `${+(d / 1000).toFixed(2)}%` : `${+(d / 1000).toPrecision(2)}%`);
  const pp = (d) => (d <= 0 ? '0 個' : d < 100 ? '不到 0.1 個' : `${+(d / 1000).toPrecision(2)} 個`);
  let era = 1;
  function lab() {
    const k = KD[$('#hzk').value],
      x = +$('#hzr').value,
      R = ERA.map((e) => k.r(x, e[1], e)),
      m = Math.max(...R.map((r) => r.d), 1),
      r = R[era];
    $('#hzs').textContent = k.s(x);
    const o = document.createElement('div');
    o.innerHTML = `<p class="eq">${ERA[era][0]}的時代，每一百個人死 ${pp(r.d)}</p>` + R.map((v, i) => `<div class="r${i === era ? ' on' : ''}"><b>${ERA[i][0]}</b><u><i style="--w:${((v.d / m) * 100).toFixed(1)}"></i></u><em>${pc(v.d)}</em></div>`).join('') + `<p class="t">${r.g ? `${$('#hzk').value === 'quake' ? '那時的房子' : '那時靠的是'}：${Z.GD[r.g][0]}。` : r.how ? `${r.how}。` : '那時還沒有辦法。'}${r.f ? `活下來的人裡，每一百個走掉 ${Math.round(r.f / 10)} 個。` : ''}${r.b ? `平均一個人賠掉 ${r.b} 天工。` : ''}${r.o ? `停水停電 ${r.o} 天。` : ''}</p>`;
    $('#hzo').replaceChildren(...o.childNodes);
  }
  const KC = [
    ['plague', '瘟疫', ['#8a4fb0', '#b583d6']],
    ['drought', '乾旱和蝗災', ['#b9801f', '#dba63e']],
    ['cold', '寒年', ['#5f93b8', '#8fbfe0']],
    ['flood', '洪水', ['#16808f', '#35a9ba']],
    ['rest', '地震、颱風、火山和其他', ['#b8452e', '#e0745a']],
  ];
  function bars() {
    const J = window.__map.dz(),
      K = J.kind.map((k) => k[0]),
      E = J.stat.era,
      dark = matchMedia('(prefers-color-scheme:dark)').matches && document.documentElement.dataset.theme !== 'light' ? 1 : document.documentElement.dataset.theme === 'dark' ? 1 : 0,
      W = Math.max(330, Math.min(760, $('#hze').clientWidth || 760)),
      nar = W < 560,
      x0 = nar ? 104 : 140,
      rh = 34,
      v = E.map((e) => {
        const g = (n) => e[3 + K.indexOf(n)] / 100,
          t = { plague: g('plague'), drought: g('drought') + g('locust'), cold: g('cold'), flood: g('flood') };
        t.rest = e[2] / 100 - t.plague - t.drought - t.cold - t.flood;
        return t;
      }),
      tot = E.map((e) => e[2] / 100),
      m = Math.max(...tot),
      H = E.length * rh + 6,
      s = sv('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': '各時代每十萬人一年死於天災的人數' });
    E.forEach((e, i) => {
      const y = i * rh + 6;
      s.append(sv('text', { x: 0, y: y + 15 }, nar ? `${e[0] < 0 ? '前' + -e[0] : e[0]}–${e[1] < 0 ? '前' + -e[1] : e[1]}` : `${yn(e[0])} 到 ${yn(e[1])} 年`));
      let x = x0;
      for (const [k, , c] of KC) {
        const w = Math.max(0, (v[i][k] / m) * (W - x0 - 52));
        if (w > 0.4) s.append(sv('rect', { x: x.toFixed(1), y, width: Math.max(0.6, w - (w > 3 ? 1.5 : 0)).toFixed(1), height: 20, fill: c[dark], rx: 1.5 }));
        x += w;
      }
      s.append(sv('text', { x: x + 6, y: y + 15, class: 'n' }, tot[i] < 10 ? tot[i].toFixed(1) : Math.round(tot[i])));
    });
    $('#hze').replaceChildren(s);
    $('#hzl').innerHTML = KC.map(([, n, c]) => `<span><i style="background:${c[dark]}"></i>${n}</span>`).join('');
  }
  const dark = () => (matchMedia('(prefers-color-scheme:dark)').matches && document.documentElement.dataset.theme !== 'light') || document.documentElement.dataset.theme === 'dark',
    wid = (q) => Math.max(330, Math.min(760, $(q).clientWidth || 760)),
    big = (v) => (v >= 1e8 ? `${+(v / 1e8).toPrecision(2)} 億` : v >= 1e4 ? `${(+(v / 1e4).toPrecision(2)).toLocaleString('en')} 萬` : `${Math.round(v).toLocaleString('en')} `),
    yr = (y) => (y < 0 ? `前 ${-y}` : `${y}`);
  // ---------- 真實的災：算出來的和紀錄 ----------
  function dots() {
    const C = JSON.parse($('#hzd').dataset.c),
      W = wid('#hzd'),
      H = Math.min(W, 470),
      x0 = 56,
      y1 = H - 46,
      lo = 2.7,
      hi = 7.7,
      X = (v) => x0 + ((Math.log10(v) - lo) / (hi - lo)) * (W - x0 - 14),
      Y = (v) => y1 - ((Math.log10(Math.max(v, 600)) - lo) / (hi - lo)) * (y1 - 12),
      s = sv('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': '真實災害的死亡人數：橫的是紀錄，直的是算出來的' }),
      T = [[1e3, '一千'], [1e4, '一萬'], [1e5, '十萬'], [1e6, '一百萬'], [1e7, '一千萬']];
    for (const [v, t] of T) s.append(sv('line', { x1: X(v), x2: X(v), y1: 12, y2: y1, stroke: 'var(--line)' }), sv('line', { x1: x0, x2: W - 14, y1: Y(v), y2: Y(v), stroke: 'var(--line)' }), sv('text', { x: X(v), y: y1 + 18, 'text-anchor': 'middle' }, t), sv('text', { x: x0 - 6, y: Y(v) + 4, 'text-anchor': 'end' }, t));
    const ln = (k, a) => {
      const A = Math.max(10 ** lo, 10 ** lo / k),
        B = Math.min(10 ** hi, 10 ** hi / k);
      s.append(sv('line', { x1: X(A), y1: y1 - ((Math.log10(A * k) - lo) / (hi - lo)) * (y1 - 12), x2: X(B), y2: y1 - ((Math.log10(B * k) - lo) / (hi - lo)) * (y1 - 12), ...a }));
    };
    ln(1, { stroke: 'var(--ink)', 'stroke-width': 1.6 });
    ln(3, { stroke: 'var(--mut)', 'stroke-width': 1, 'stroke-dasharray': '4 5' });
    ln(1 / 3, { stroke: 'var(--mut)', 'stroke-width': 1, 'stroke-dasharray': '4 5' });
    const NM = { quake: '地震', storm: '颱風', flood: '洪水', hunger: '饑荒', erupt: '火山', plague: '瘟疫' },
      say = (c) => ($('#hzdr').textContent = `${c[1]} 年${c[2]}${c[0] === 'plague' ? '' : NM[c[0]]}：紀錄死了 ${c[4] === c[5] ? big(c[4]) : `${big(c[4])}到 ${big(c[5])}`}人，算出來 ${big(c[3])}人。${c[6] ? '考試用的。' : '校準用的。'}`),
      P = [];
    C.forEach((c) => {
      const m = Math.sqrt(Math.max(1, c[4]) * c[5]) || c[5],
        x = X(Math.max(m, 600)),
        y = Y(c[3]);
      if (c[5] > c[4] * 1.2 && c[4]) s.append(sv('line', { x1: X(c[4]), x2: X(c[5]), y1: y, y2: y, stroke: c[6] ? 'var(--b)' : 'var(--a)', 'stroke-width': 2, opacity: 0.45 }));
      s.append(sv('circle', { cx: x.toFixed(1), cy: y.toFixed(1), r: 5, fill: c[6] ? 'var(--b)' : 'var(--bg)', stroke: c[6] ? 'var(--bg)' : 'var(--a)', 'stroke-width': c[6] ? 1.5 : 2.2 }));
      P.push([x, y, c]);
    });
    const pick = s.appendChild(sv('circle', { r: 9, fill: 'none', stroke: 'var(--ink)', 'stroke-width': 2, cx: -99, cy: -99 }));
    for (const [n, dx, dy, a] of [['1556 陝西', 10, 18, 'start'], ['1970 孟加拉', -9, -9, 'end'], ['1876 華北', -9, -8, 'end'], ['2008 汶川', 10, 16, 'start']]) {
      const p = P.find((v) => `${v[2][1]} ${v[2][2]}` === n);
      if (p) s.append(sv('text', { x: p[0] + dx, y: p[1] + dy, class: 'n', 'text-anchor': a, stroke: 'var(--bg)', 'stroke-width': 4, 'paint-order': 'stroke', 'stroke-linejoin': 'round' }, n));
    }
    s.append(sv('text', { x: W - 14, y: H - 6, 'text-anchor': 'end' }, '紀錄上死了多少人 →'), sv('text', { x: x0 + 6, y: 24 }, '↑ 算出來死多少人'));
    s.onpointermove = s.onpointerdown = (e) => {
      const b = s.getBoundingClientRect(),
        k = W / b.width,
        x = (e.clientX - b.left) * k,
        y = (e.clientY - b.top) * k,
        p = P.reduce((m, v) => ((d) => (d < m[0] ? [d, v] : m))(Math.hypot(v[0] - x, v[1] - y)), [30, null])[1];
      if (p) pick.setAttribute('cx', p[0]), pick.setAttribute('cy', p[1]), say(p[2]);
    };
    const L = document.createElement('p');
    L.style.cssText = 'display:flex;flex-wrap:wrap;gap:4px 18px;font-size:14.5px;margin:4px 0 0';
    L.innerHTML = '<span><svg width="13" height="13" style="display:inline-block;width:13px;vertical-align:-1px"><circle cx="6.5" cy="6.5" r="5.5" fill="var(--b)"/></svg> 考試用</span><span><svg width="13" height="13" style="display:inline-block;width:13px;vertical-align:-1px"><circle cx="6.5" cy="6.5" r="4.6" fill="none" stroke="var(--a)" stroke-width="2.2"/></svg> 校準用</span>';
    $('#hzd').replaceChildren(s, L);
  }
  // ---------- 朝代活多久 ----------
  function life() {
    const h = JSON.parse($('#hzy').dataset.h),
      W = wid('#hzy'),
      H = 190,
      x0 = 8,
      bw = (W - x0 * 2) / h.length,
      m = Math.max(...h),
      s = sv('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': '朝代撐了多少年，每五十年一格' }),
      y1 = H - 44;
    h.forEach((v, i) => {
      const t = (v / m) * (y1 - 26);
      s.append(sv('path', { d: `M${x0 + i * bw + 1} ${y1}v${-Math.max(0, t - 4)}q0 -4 4 -4h${bw - 10}q4 0 4 4v${Math.max(0, t - 4)}z`, fill: 'var(--jade)' }), sv('text', { x: x0 + (i + 0.5) * bw, y: y1 - t - 7, 'text-anchor': 'middle', class: 'n' }, v >= 1 ? `${Math.round(v)}%` : '<1%'), sv('text', { x: x0 + i * bw, y: y1 + 18, 'text-anchor': i ? 'middle' : 'start' }, i * 50));
    });
    s.append(sv('line', { x1: x0, x2: W - x0, y1, y2: y1, stroke: 'var(--mut)' }), sv('text', { x: W - x0, y: H - 6, 'text-anchor': 'end' }, `撐了幾年（最右邊是 ${(h.length - 1) * 50} 年以上）`));
    $('#hzy').replaceChildren(s);
  }
  // ---------- 自己調 ----------
  const E = () => window.HazEngine,
    TE = window.HazTech,
    DD = () => ({ ...E().DIALS, ...TE.DIALS }),
    PC = (k) => !['warm', 'ahead'].includes(k),
    GRP = [
      ['天有多兇', ['quake', 'big', 'erupt', 'storm', 'wind', 'flood', 'drought', 'plague', 'solar', 'warm']],
      ['人擋得住多少', ['house', 'dyke', 'alarm', 'germ', 'store', 'haul']],
      ['買賣和國家', ['trade', 'relief', 'tax', 'tough', 'heal']],
      ['科技', ['spark', 'open', 'teach', 'copy', 'keep', 'ore', 'talk']],
    ],
    NONE = { quake: 0, erupt: 0, storm: 0, flood: 0, drought: 0, plague: 0, solar: 0 },
    PRE = [
      ['照真實紀錄', {}, []],
      ['沒有天災', NONE, ['cast']],
      ['地震多一倍', { quake: 2000 }, []],
      ['旱災多一倍', { drought: 2000 }, []],
      ['再暖三度', { warm: 30 }, []],
      ['從來不防災', {}, ['guard']],
      ['官府不賑災', { relief: 0 }, []],
      ['糧倉多一倍', { store: 2000 }, []],
      ['買賣多一倍', { trade: 2000 }, []],
      ['沒有人寫書', { copy: 0 }, []],
      ['守著老想法', { open: 200 }, []],
      ['大災不斷，又沒有書', { flood: 2500, drought: 2000, plague: 3000, teach: 400, copy: 0 }, []],
    ],
    // 種類: [名稱, 多大的說法, 最小, 最大, 一格, 平常, 換成機制要的樣子]
    KD2 = {
      quake: ['地震', '規模', 6.5, 9.2, 0.1, 8, (v) => ({ mag: Math.round(v * 10) })],
      storm: ['颱風', '最大風速，每秒幾公尺', 35, 85, 1, 60, (v) => ({ wind: Math.round(v / 0.514) })],
      flood: ['大河決口', '一到三級，三是改道', 1, 3, 1, 3, (v) => ({ size: v })],
      erupt: ['火山', '噴發等級，五到七', 5, 7, 1, 7, (v) => ({ vei: v })],
      drought: ['大旱', '連著幾年', 1, 7, 1, 3, (v) => ({ size: v < 2 ? 1 : v < 3 ? 2 : 3, years: v })],
      plague: ['瘟疫', '新的病寫 1，老毛病寫 0', 0, 1, 1, 1, (v) => ({ fresh: v })],
      solar: ['太陽風暴', '一到三級', 1, 3, 1, 3, (v) => ({ force: v })],
    },
    ts = () => new Promise((f) => setTimeout(f, 0));
  let W0, K0 = null, J1, C1, seed, busy, ADD = [], OFF = [], line = 0;
  const load = async () => {
    if (W0) return W0;
    await RuleStore.ready;
    const r = await fetch('haz_world.json');
    if (!r.ok) throw new Error('讀不到世界檔');
    const j = await r.json(),
      n = RuleStore.now(); // 地圖上是改過氣候、寫進過仗的那一版，這裡也照那一版
    if (n?.war?.length) j.own = MarchCore.graft(j.own, j.Y, Object.fromEntries(Object.entries(j.pol).map(([k, v]) => [k, v[1]])), n.war);
    if (n?.clim?.length) K0 = await Clim.core(n.clim);
    return (W0 = new (E().World)(j));
  };
  const val = (k) => {
      const v = Number($('#hzi-' + k).value),
        d = DD()[k],
        x = k === 'ahead' ? Math.round(v) : Math.round(v * 10);
      if ($('#hzi-' + k).value.trim() === '' || !Number.isFinite(v) || x < d[2] || x > d[3]) throw new Error(`${d[0]}要在 ${k === 'ahead' ? d[2] : d[2] / 10} 到 ${k === 'ahead' ? d[3] : d[3] / 10} 之間`);
      return x;
    },
    put = (k, v) => {
      $('#hzi-' + k).value = k === 'ahead' ? v : v / 10;
      mark();
    },
    mark = () => {
      for (const [n, ks] of GRP) {
        let c = 0;
        for (const k of ks) {
          const i = $('#hzi-' + k),
            d = DD()[k][1],
            on = Number(i.value) !== (k === 'ahead' ? d : d / 10);
          i.classList.toggle('ch', on);
          c += on;
        }
        $(`#haz details[data-g="${n}"] em`).textContent = c ? `改了 ${c} 個` : '';
      }
      const now = JSON.stringify([read(1), OFF]);
      document.querySelectorAll('#hzp button').forEach((b, i) => b.setAttribute('aria-pressed', JSON.stringify([PRE[i][1], PRE[i][2]]) === now));
    },
    read = (soft) => {
      const o = {};
      for (const [, ks] of GRP)
        for (const k of ks)
          try {
            const v = val(k);
            if (v !== DD()[k][1]) o[k] = v;
          } catch (e) {
            if (!soft) throw e;
          }
      return Object.fromEntries(Object.keys(DD()).filter((k) => k in o).map((k) => [k, o[k]]));
    },
    tell = (t, er) => (($('#hzst').textContent = t), $('#hzst').classList.toggle('er', !!er));
  function adds() {
    const N = window.__map.names();
    $('#hza').replaceChildren(
      ...ADD.map((a, i) => {
        const l = document.createElement('li'),
          b = document.createElement('button');
        l.append(`${yr(a.y)} 年，${N[a.c]}，${KD2[a.k][0]}（${a.say}）`);
        b.type = 'button';
        b.textContent = '拿掉';
        b.onclick = () => (ADD.splice(i, 1), adds());
        l.append(b);
        return l;
      })
    );
  }
  const sizeUI = (k, v) => {
    const d = KD2[k];
    $('#hzsl').textContent = d[1];
    Object.assign($('#hzsz'), { min: d[2], max: d[3], step: d[4], value: v ?? d[5] });
  };
  async function go() {
    if (busy) return;
    let dial;
    try {
      dial = read();
    } catch (e) {
      return tell(e.message, 1);
    }
    busy = 1;
    $('#hzrun').disabled = $('#hzdice').disabled = true;
    try {
      tell('讀世界檔…');
      await ts();
      const w = await load();
      await ts();
      const cut = (S) => Object.fromEntries(Object.entries(dial).filter(([k]) => k in S));
      C1 = { dial: cut(E().DIALS), tech: cut(TE.DIALS), seed, tseed: seed === E().SEED ? TE.SEED : seed, off: OFF, add: ADD.map(({ say, real, ...a }) => a), ...(K0 ? { clim: K0 } : {}) };
      const r = new (E().Run)(w, C1);
      for (const y of r.steps(100)) {
        tell(`算到 ${yr(y)} 年`);
        await ts();
      }
      const J = r.result(),
        Y = w.Y;
      // 誰的縣：沒有人管的年份寫 0
      J.own = w.own.map((o, c) => {
        const L = J.lo.filter((l) => l[0] === c),
          a = [];
        let p = -1;
        o.forEach((v, q) => {
          const x = L.some((l) => l[1] <= Y[q] && Y[q] < l[2] && l[3] === v) ? 0 : v;
          if (x !== p) a.push(q, (p = x));
        });
        return a;
      });
      J1 = J;
      show();
      tell('算好了。');
    } catch (e) {
      tell(`沒有算完：${e.message}`, 1);
    }
    busy = 0;
    $('#hzrun').disabled = $('#hzdice').disabled = false;
  }
  const sum1 = (J) => {
    const E_ = J.stat.era,
      rate = (a) => E_.find((e) => e[0] === a)[2] / 100,
      w = [...J.ev].sort((a, b) => b.d - a.d)[0],
      K = E().KK,
      KN = window.__map.dz().kind,
      old = J.st.filter((d) => d[4] < 8);
    return {
      tot: J.ev.reduce((s, e) => s + e.d, 0),
      mid: rate(1500),
      now: rate(1950),
      worst: w ? `${yr(w.y)} 年的${KN[w.k][1]}，${big(w.d)}人` : '沒有',
      pop: Math.min(...J.stat.now.map((v) => v[0])),
      tr: Math.min(...J.stat.now.map((v) => v[1])),
      n: J.stat.life[0],
      mean: J.stat.life[1],
      dis: old.length ? Math.round((100 * old.filter((d) => d[4] === 1).length) / old.length) : 0,
    };
  };
  // 科技：第一次的年份、縣裡忘掉幾次（被新東西取代的不算）、天下失傳過幾樣
  const sum2 = (J) => {
    const g = (s, i) => s.charCodeAt(i) - 35,
      at = (k) => ((f) => (f ? `${yr(f[0])} 年` : '沒有想出來'))(J.first[TE.KI[k]]);
    let n = 0;
    for (const E_ of J.ev)
      for (const s of E_)
        for (let i = 0, p = 0; i < s.length; ) {
          const a = g(s, i + 2),
            c = g(s, i + 3);
          if (a >= 6 && p >= 2 && p <= 5 && c !== 13) n++;
          p = a;
          i += c === 5 || c === 6 ? 6 : 4;
        }
    return { laws: at('laws'), steam: at('steam'), electric: at('electric'), n: `${n.toLocaleString()} 次`, w: `${new Set(J.world.filter((v) => v[2] === 1).map((v) => v[1])).size} 樣` };
  };
  // 接著引出來的災又死了多少
  const after = (J, e) => {
    const i = J.ev.indexOf(e),
      KN = window.__map.dz().kind,
      o = {};
    J.ev.forEach((v) => v.f === i && v.d && (o[v.k] = (o[v.k] || 0) + v.d));
    return Object.entries(o).map(([k, d]) => `，接著的${KN[k][1]}又死了 ${big(d)}人`).join('');
  };
  function show() {
    const M = window.__map,
      D0 = M.dz0(),
      a = sum1(D0),
      b = sum1(J1),
      t0 = sum2(M.tn0()),
      t1 = sum2(J1.tc),
      f1 = (v) => (v < 10 ? v.toFixed(1) : `${Math.round(v)}`),
      R = [
        ['七千年死在大災裡', big(a.tot), big(b.tot)],
        ['1500 到 1800 年，每十萬人一年死', f1(a.mid), f1(b.mid)],
        ['1950 到 2050 年，每十萬人一年死', f1(a.now), f1(b.now)],
        ['最慘的一場', a.worst, b.worst],
        ['人最少的時候，是平常的', `${Math.round(a.pop / 10)}%`, `${Math.round(b.pop / 10)}%`],
        ['買賣最少的時候，是平常的', `${Math.round(a.tr / 10)}%`, `${Math.round(b.tr / 10)}%`],
        ['垮掉過幾朝', a.n, b.n],
        ['一朝平均幾年', a.mean, b.mean],
        ['垮在天災以後的', `${a.dis}%`, `${b.dis}%`],
        ['想通「天地同一條理」', t0.laws, t1.laws],
        ['做出蒸汽機', t0.steam, t1.steam],
        ['點亮電燈', t0.electric, t1.electric],
        ['縣裡忘掉一樣東西', t0.n, t1.n],
        ['天下失傳過', t0.w, t1.w],
      ],
      o = $('#hzr2'),
      N = M.names(),
      mine = J1.ev.filter((e) => e.p === 'mine');
    o.hidden = false;
    o.innerHTML = `<h3 style="margin-top:14px">你的七千年</h3><table class="vt"><thead><tr><th></th><th>原本</th><th>你的</th></tr></thead><tbody>${R.map((r) => `<tr><th>${r[0]}</th><td>${r[1]}</td><td${String(r[1]) !== String(r[2]) ? ' class="x"' : ''}>${r[2]}</td></tr>`).join('')}</tbody></table>${mine.length ? `<ul class="hzmy">${mine.map((e) => ((q) => `<li><b>${yr(e.y)} 年，${N[e.c]}，${KD2[E().KK[e.k]][0]}</b>死了 ${big(e.d)}人${after(J1, e)}。${q?.real ? `真實紀錄：${q.real}。` : ''}</li>`)(ADD.find((v) => v.y === e.y && v.c === e.c && v.k === E().KK[e.k]))).join('')}</ul>` : ''}<div class="ctl" style="margin-top:14px"><label>看哪一條線<select id="hzls"><option value="0">天下的人，是平常的幾成</option><option value="1">買賣，是平常的幾成</option><option value="2">有國家管得住的縣，佔幾成</option></select></label></div><div id="hzt2"></div><p class="hzrd" id="hzlr"></p><p style="display:flex;flex-wrap:wrap;gap:10px;margin-top:8px"><button class="vo-go" style="margin:0" id="hzon" type="button">放到地圖上看</button><button class="sb" id="hzback" type="button">地圖換回原本的</button><button class="sb" id="hzcp" type="button">複製這組數字</button></p>`;
    $('#hzls').value = line;
    $('#hzls').onchange = () => ((line = +$('#hzls').value), lines());
    $('#hzon').onclick = () => {
      Object.assign(M.st, { role: 0, word: null, read: false, play: false, tech: null, dz: 'n', lens: 'alarm', mode: 'year' });
      M.useDZ(J1);
      M.chips();
      const e = mine[0] || [...J1.ev].filter((v) => v.x).sort((x, y) => y.d - x.d)[0];
      if (e) M.zGo(M.dz().ev[J1.ev.indexOf(e)]);
      tell('地圖現在是你調的那一版。');
      Shell.toMap();
    };
    $('#hzback').onclick = () => (M.useDZ(null), tell('地圖換回照真實紀錄的那一版。'));
    $('#hzcp').onclick = async () => {
      const t = JSON.stringify(C1);
      try {
        await navigator.clipboard.writeText(t);
        tell('複製好了，貼給寫程式的人就能跑出同樣的結果。');
      } catch {
        tell(t);
      }
    };
    lines();
  }
  function lines() {
    const M = window.__map,
      A = M.dz0().stat.now,
      B = J1.stat.now,
      Y = M.years(),
      W = wid('#hzt2'),
      H = 230,
      x0 = 44,
      X = (y) => x0 + ((y + 4000) / 7000) * (W - x0 - 12),
      lo = Math.min(...A.map((v) => v[line]), ...B.map((v, i) => (line === 2 && Y[i] < -1400 ? 1000 : v[line])), 900),
      m = Math.max(0, Math.floor(lo / 100) * 100),
      Y_ = (v) => 14 + ((1000 - Math.max(m, v)) / (1000 - m)) * (H - 50),
      s = sv('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': '七千年的變化，原本和你的' }),
      st = 1000 - m > 500 ? 200 : 100,
      ok = (i) => line !== 2 || Y[i] >= -1400;
    for (let v = 1000; v >= m; v -= st) s.append(sv('line', { x1: x0, x2: W - 12, y1: Y_(v), y2: Y_(v), stroke: 'var(--line)' }), sv('text', { x: x0 - 6, y: Y_(v) + 4, 'text-anchor': 'end' }, `${v / 10}%`));
    for (const y of [-4000, -2000, 0, 1500, 3000]) s.append(sv('text', { x: X(y), y: H - 14, 'text-anchor': y === -4000 ? 'start' : y === 3000 ? 'end' : 'middle' }, y < 0 ? `前 ${-y}` : y || '元年'));
    const P = (L) => 'M' + L.map((v, i) => [i, v[line]]).filter(([i]) => ok(i)).map(([i, v]) => `${X(Y[i]).toFixed(1)} ${Y_(v).toFixed(1)}`).join('L');
    s.append(sv('path', { d: P(A), fill: 'none', stroke: 'var(--a)', 'stroke-width': 2 }), sv('path', { d: P(B), fill: 'none', stroke: 'var(--b)', 'stroke-width': 2 }));
    const c = s.appendChild(sv('line', { y1: 14, y2: H - 36, x1: -9, x2: -9, stroke: 'var(--ink)' })),
      rd = $('#hzlr'),
      at = (i) => {
        c.setAttribute('x1', X(Y[i]));
        c.setAttribute('x2', X(Y[i]));
        rd.innerHTML = `${yr(Y[i])} 年：<span style="white-space:nowrap"><i style="display:inline-block;width:14px;height:3px;vertical-align:4px;background:light-dark(#6b7f7b,#93a8a1)"></i> 原本 ${(A[i][line] / 10).toFixed(0)}%</span>，<span style="white-space:nowrap"><i style="display:inline-block;width:14px;height:3px;vertical-align:4px;background:light-dark(#b5442f,#f08a72)"></i> 你的 ${(B[i][line] / 10).toFixed(0)}%</span>`;
      };
    s.onpointermove = s.onpointerdown = (e) => {
      const b = s.getBoundingClientRect(),
        x = ((e.clientX - b.left) * W) / b.width;
      let k = -1;
      Y.forEach((y, i) => ok(i) && (k < 0 || Math.abs(X(y) - x) < Math.abs(X(Y[k]) - x)) && (k = i));
      at(k);
    };
    $('#hzt2').replaceChildren(s);
    let k = Y.length - 1;
    B.forEach((v, i) => ok(i) && Math.abs(v[line] - A[i][line]) > Math.abs(B[k][line] - A[k][line]) && (k = i));
    at(k);
  }
  function panel() {
    const D = DD();
    seed = E().SEED;
    $('#hzp').replaceChildren(
      ...PRE.map(([n, d, off]) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'sb';
        b.textContent = n;
        b.onclick = () => {
          OFF = off;
          for (const [, ks] of GRP) for (const k of ks) put(k, d[k] ?? D[k][1]);
          tell('數字改好了，按「重算七千年」。');
        };
        return b;
      })
    );
    $('#hzn').innerHTML = GRP.map(([n, ks]) => `<details class="dg" data-g="${n}"><summary>${n}<em></em></summary><div class="dl">${ks.map((k) => `<label><span>${D[k][0]}<small>${D[k][5]}</small></span><input type="number" id="hzi-${k}" inputmode="${['warm', 'ahead'].includes(k) ? 'text' : 'numeric'}" min="${k === 'ahead' ? D[k][2] : D[k][2] / 10}" max="${k === 'ahead' ? D[k][3] : D[k][3] / 10}" step="${k === 'warm' ? 0.5 : k === 'ahead' ? 10 : 5}" value="${k === 'ahead' ? D[k][1] : D[k][1] / 10}"><u>${k === 'ahead' ? '年' : k === 'warm' ? '度' : '%'}</u></label>`).join('')}</div></details>`).join('');
    $('#hzn').addEventListener('input', () => mark());
    $('#hzn details').open = true;
    mark();
    const N = window.__map.names();
    $('#hzpn').innerHTML = N.map((n) => `<option value="${n}">`).join('');
    $('#hzw').innerHTML = Object.entries(KD2).map(([k, v]) => `<option value="${k}">${v[0]}</option>`).join('');
    $('#hzw').onchange = () => (sizeUI($('#hzw').value), ($('#hzv').value = ''));
    const RL = JSON.parse($('#hzd').dataset.r);
    $('#hzv').innerHTML = '<option value="">自己填</option>' + RL.map((r, i) => `<option value="${i}">${r[0]}</option>`).join('');
    const real = () => {
      const r = RL[+$('#hzv').value];
      if ($('#hzv').value === '' || !r) return;
      $('#hzw').value = r[1];
      $('#hzyr').value = r[2];
      $('#hzpl').value = N[r[3]];
      sizeUI(r[1], r[4]);
    };
    $('#hzv').onchange = real;
    $('#hzv').value = '0';
    real();
    $('#hzad').onclick = () => {
      const k = $('#hzw').value,
        d = KD2[k],
        y = Number($('#hzyr').value),
        v = Number($('#hzsz').value),
        c = N.indexOf($('#hzpl').value.trim()),
        r = $('#hzv').value === '' ? null : RL[+$('#hzv').value];
      if (!Number.isInteger(y) || y < -3999 || y > 2999 || !y) return tell('年份要在前 3999 到 2999 之間，沒有 0 年。', 1);
      if (c < 0) return tell('找不到這個縣，照地圖上的名字寫。', 1);
      if (!(v >= d[2] && v <= d[3]) || (d[4] === 1 && !Number.isInteger(v))) return tell(`${d[1]}：填 ${d[2]} 到 ${d[3]}。`, 1);
      if (ADD.length >= 12) return tell('一次最多加十二場。', 1);
      const same = r && r[1] === k && r[2] === y && r[3] === c && r[4] === v;
      ADD.push({ y, k, c, ...d[6](v), say: k === 'plague' ? (v ? '新的病' : '老毛病') : `${{ quake: '規模 ', storm: '每秒 ', drought: '連著 ' }[k] || ''}${v}${{ storm: ' 公尺', drought: ' 年', flood: ' 級', erupt: ' 級', solar: ' 級' }[k] || ''}`, ...(same ? { real: r[5] } : {}) });
      adds();
      tell('加進去了，按「重算七千年」。');
    };
    $('#hzrun').onclick = go;
    $('#hzdice').onclick = () => {
      seed = 1 + Math.floor(Math.random() * 1e6);
      tell(`換成第 ${seed} 號運氣。`);
      go();
    };
  }
  function start() {
    const M = window.__map;
    $('#hzk').innerHTML = Object.entries(KD).map(([k, v]) => `<option value="${k}">${v.n}</option>`).join('');
    $('#hzt').innerHTML = ERA.map((e, i) => `<option value="${i}">${e[0]}</option>`).join('');
    $('#hzt').value = era;
    const pick = () => {
      const k = KD[$('#hzk').value];
      $('#hzr').max = k.max;
      $('#hzr').value = k.v;
      lab();
    };
    $('#hzk').onchange = pick;
    $('#hzr').oninput = lab;
    $('#hzt').onchange = () => ((era = +$('#hzt').value), lab());
    pick();
    bars();
    dots();
    life();
    panel();
    const wd = () => $('#haz').clientWidth;
    let rw = wd();
    addEventListener('resize', () => wd() !== rw && ((rw = wd()), bars(), dots(), life(), J1 && lines()));
    matchMedia('(prefers-color-scheme:dark)').addEventListener('change', bars);
    new MutationObserver(bars).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
    $('#hzm').onclick = () => {
      const e = M.zTop('p').findLast((v) => v.y < 1500 && v.d > 1e7);
      Object.assign(M.st, { role: 0, word: null, read: false, play: false, tech: null, dz: 'p', lens: 'alarm', mode: 'year' });
      M.chips();
      M.zGo(e);
      Shell.toMap();
    };
  }
  const w = () => (window.__map?.dz?.() && window.__map.years?.() && document.querySelector('#load').hidden ? start() : setTimeout(w, 400));
  w();
})();
