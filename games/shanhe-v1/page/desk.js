/* 規則台：每一個數字都能改，改完在背景真的重算，再換到地圖上。數字的清單是 dials.json，重算的步驟是 pipe.js */
(() => {
  const $ = (q) => document.querySelector(q),
    T = window.HazTech,
    KEY = 'ruledesk-draft',
    el = (t, a = {}, ...x) => {
      const e = document.createElement(t);
      for (const k in a) k === 'on' ? Object.assign(e, a[k]) : k in e && k !== 'list' ? (e[k] = a[k]) : e.setAttribute(k, a[k]);
      e.append(...x);
      return e;
    };
  let J,
    BY = {},
    SET = {},
    grp = 'tongue',
    W = null,
    OUT = null,
    ver = 0,
    EX = { clim: [], war: [] }; // 改過的氣候、寫進歷史的仗（climate.js、army.js 放進來的），和數字一起重算
  const KEYX = 'ruledesk-extra',
    ears = new Set(), // 別的視窗也想知道算到哪裡
    hear = (m) => ears.forEach((f) => f(m)),
    exn = () => EX.clim.length + EX.war.length,
    all_ = () => ({ ...SET, ...(EX.clim.length ? { 'clim.on': 1 } : {}), ...(EX.war.length ? { 'war.on': 1 } : {}) }),
    pack = (o) => JSON.stringify([sorted(o.set), o.clim || [], o.war || []]),
    exsay = (o) => [o.clim?.length && `改了 ${o.clim.length} 段氣候`, o.war?.length && `寫進 ${o.war.length} 場仗`].filter(Boolean).join('，');
  // ---------- 一個數字怎麼唸、怎麼讀回來 ----------
  const num = (v) => (Math.abs(v) >= 1e4 ? v.toLocaleString('en-US') : String(v)),
    show = (d, v) => (d.u === 'p' ? `${+(v / 10).toFixed(1)}%` : d.u === 'x' ? `${+(v / d.d).toFixed(2)} 倍` : d.u === 'y' ? `${num(v)} 年` : d.u === 'g' ? `${v} 代` : d.u === '十分之一度' ? `${v / 10} 度` : d.u === '級' ? `${v / 10} 級` : d.u === '百萬分之一天工' ? (v >= 1e6 ? `${+(v / 1e6).toPrecision(3)} 天工` : `${+(v / 1e6).toPrecision(2)} 天工`) : `${num(v)} ${d.u}`),
    read = (d, s) => {
      const m = /-?[\d,.]+/.exec(s.replace(/[０-９．]/g, (c) => (c === '．' ? '.' : String.fromCharCode(c.charCodeAt(0) - 65248))));
      if (!m) return null;
      const v = Number(m[0].replace(/,/g, ''));
      return Number.isFinite(v) ? Math.round(d.u === 'p' ? v * 10 : d.u === 'x' ? v * d.d : d.u === '十分之一度' ? v * 10 : d.u === '級' ? Math.round(v * 2) * 5 : d.u === '百萬分之一天工' ? v * 1e6 : v) : null;
    },
    // 拉桿：預設值永遠在正中間；右半邊跨很大的，用倍數拉
    at = (d, t) => {
      if (d.d <= d.lo || d.d >= d.hi) return d.lo + (d.hi - d.lo) * t;
      if (t <= 0.5) return d.lo + (d.d - d.lo) * t * 2;
      const r = t * 2 - 1;
      return d.d > 0 && d.hi / d.d > 4 ? d.d * (d.hi / d.d) ** r : d.d + (d.hi - d.d) * r;
    },
    pos = (d, v) => {
      if (d.d <= d.lo || d.d >= d.hi) return (v - d.lo) / (d.hi - d.lo || 1);
      if (v <= d.d) return (v - d.lo) / (d.d - d.lo) / 2;
      return 0.5 + (d.d > 0 && d.hi / d.d > 4 ? Math.log(v / d.d) / Math.log(d.hi / d.d) : (v - d.d) / (d.hi - d.d)) / 2;
    },
    nice = (d, v) => {
      const a = Math.abs(v),
        s = d.u === 'p' || d.u === '級' ? 5 : a < 60 ? 1 : 10 ** Math.max(0, Math.floor(Math.log10(a)) - 1);
      return Math.max(d.lo, Math.min(d.hi, Math.round(v / s) * s));
    },
    val = (k) => SET[k] ?? BY[k].d,
    put = (k, v) => {
      const d = BY[k];
      if (v === d.d) delete SET[k];
      else SET[k] = v;
      ver++;
      keep();
      bar();
    },
    keep = () => {
      try {
        localStorage.setItem(KEY, JSON.stringify(SET));
        localStorage.setItem(KEYX, JSON.stringify(EX));
      } catch (e) {}
    };
  // ---------- 一列 ----------
  function row(k) {
    const d = BY[k],
      id = 'dk-' + k,
      t = el('input', { type: 'text', id, inputMode: 'decimal', autocomplete: 'off', value: show(d, val(k)) }),
      r = el('input', { type: 'range', min: 0, max: 1000, step: 1, value: Math.round(pos(d, val(k)) * 1000), tabIndex: -1 }),
      u = el('button', { type: 'button', className: 'u', textContent: '改回來' }),
      p = el('p', { textContent: d.t || '' }),
      box = el('div', { className: 'dkr' }, el('div', { className: 'a' }, el('label', { htmlFor: id, textContent: d.n }), el('div', { className: 'v' }, t)), el('div', { className: 's' }, r), el('div', { className: 'b' }, p, u)),
      mark = () => {
        const ch = k in SET;
        box.classList.toggle('ch', ch);
        u.hidden = !ch;
        u.textContent = `改回 ${show(d, d.d)}`;
        r.setAttribute('aria-valuetext', show(d, val(k)));
      };
    r.setAttribute('aria-label', d.n);
    r.oninput = () => {
      const x = r.value / 1000,
        v = Math.abs(x - 0.5) < 0.018 && d.d > d.lo && d.d < d.hi ? d.d : nice(d, at(d, x));
      put(k, v);
      t.value = show(d, v);
      mark();
    };
    t.onfocus = () => t.select();
    t.onchange = () => {
      const v = read(d, t.value);
      if (v !== null) put(k, Math.max(d.lo, Math.min(d.hi, v)));
      t.value = show(d, val(k));
      r.value = Math.round(pos(d, val(k)) * 1000);
      mark();
    };
    t.onkeydown = (e) => e.key === 'Enter' && t.blur();
    u.onclick = () => {
      put(k, d.d);
      t.value = show(d, d.d);
      r.value = Math.round(pos(d, d.d) * 1000);
      mark();
    };
    mark();
    return box;
  }
  const NODE = (k) => k.startsWith('node.');
  function list() {
    const g = J.groups.find((x) => x[0] === grp),
      L = grp === '*' ? Object.keys(SET).map((k) => BY[k]) : J.D.filter((d) => d.g === grp),
      top = grp === '*' ? L : L.filter((d) => d.s),
      more = grp === '*' ? [] : L.filter((d) => !d.s),
      box = $('#dkl'),
      N = [];
    N.push(el('p', { className: 'dkh', textContent: grp === '*' ? '你改過的數字都在這裡。' : g[2] + '。' }));
    if (!top.length) N.push(el('p', { className: 'em', textContent: '還沒改過任何數字。' }));
    N.push(...top.map((d) => row(d.k)));
    const fold = (t, n, make) => {
      const b = el('div'),
        s = el('details', { className: 'dg' }, el('summary', {}, t, el('em', { textContent: n })), b);
      s.ontoggle = () => s.open && !b.firstChild && b.append(...make());
      return s;
    };
    if (more.length) N.push(fold('其餘的數字', `${more.length} 個`, () => more.map((d) => row(d.k))));
    if (grp === 'tech') {
      const ks = T.KEYS.filter((k) => 'node.' + k in BY);
      N.push(
        fold('每一格有多難', `${ks.length} 格`, () => {
          const f = el('input', { type: 'text', placeholder: '找一格，例如：紙', style: 'width:100%;font:16px/1.4 "Noto Sans TC",sans-serif;min-height:44px;padding:6px 10px;border:1px solid var(--line);border-radius:4px;background:transparent;color:var(--ink)' }),
            b = el('div'),
            draw = () => {
              const q = f.value.trim(),
                a = ks.filter((k) => (q ? T.NODES[k].name.includes(q) : 'node.' + k in SET)).slice(0, 12);
              b.replaceChildren(...(a.length ? a.map((k) => row('node.' + k)) : [el('p', { className: 'em', textContent: q ? '樹上沒有這樣東西。' : '在上面打字找，或在科技樹裡點一格直接改。' })]));
            };
          f.setAttribute('aria-label', '找一格');
          f.oninput = draw;
          draw();
          return [f, b];
        }),
      );
    }
    box.replaceChildren(...N);
  }
  function chips() {
    const n = Object.keys(SET).length,
      c = (k, t) => {
        const m = k === '*' ? n : Object.keys(SET).filter((x) => BY[x].g === k).length,
          b = el('button', { type: 'button' }, t, ...(m ? [el('i', { textContent: m })] : []));
        b.setAttribute('aria-pressed', grp === k);
        b.onclick = () => {
          grp = k;
          chips();
          list();
        };
        return b;
      };
    const x = $('#dkc').scrollLeft;
    $('#dkc').replaceChildren(...(n ? [c('*', '改過的')] : []), ...J.groups.map((g) => c(g[0], g[1])));
    $('#dkc').scrollLeft = x;
  }
  // ---------- 檢查：有些數字要前面小、後面大 ----------
  function wrong() {
    for (const p of J.rise) {
      const L = J.D.filter((d) => d.k.startsWith(p + '.'));
      for (let i = 1; i < L.length; i++) if (val(L[i - 1].k) > val(L[i].k)) return `「${L[i - 1].n}」不能比「${L[i].n.split('：').pop()}」大`;
    }
    for (const [a, b] of J.less) if (val(a) >= val(b)) return `「${BY[a].n}」要比「${BY[b].n}」小`;
    return '';
  }
  let all = true;
  const steps = () => PIPE.need(all_(), all),
    // 這台裝置算得多快：做同樣一小段算術，和雲端電腦比
    speed = (() => {
      let v = 0;
      return () => {
        if (v) return v;
        try {
          v = +localStorage.getItem('ruledesk-speed') || 0;
        } catch (e) {}
        if (v) return v;
        const t = performance.now();
        let a = 0;
        const m = new Map();
        for (let i = 0; i < 4e5; i++) (a += Math.exp(-(i % 97) / 31) * i), m.set(i & 4095, a);
        return (v = Math.max(0.35, Math.min(6, (performance.now() - t) / 26)));
      };
    })(),
    mins = (s) => (s < 50 ? `大約 ${Math.max(5, Math.round(s / 5) * 5)} 秒` : `大約 ${Math.max(1, Math.round(s / 60))} 分鐘`),
    secs = (L) => L.reduce((a, s) => a + PIPE.STEPS[s][4], 0) * speed();
  function bar() {
    if (W) return;
    const k = Object.keys(SET).length,
      n = k + exn(),
      bad = wrong(),
      L = n ? steps() : [],
      q = n ? PIPE.need(all_(), false) : [],
      on = RuleStore.now(),
      same = on && pack(on) === pack({ set: SET, ...EX });
    $('#dkst').innerHTML = '';
    $('#dkst').append(el('b', { textContent: n ? (bad ? '先改一下' : [k && `改了 ${k} 個數字`, exsay(EX)].filter(Boolean).join('，')) : '還沒改' }), el('small', { textContent: bad || (n ? (same ? '地圖現在就是這一版。' : `要重算 ${L.length} 步，${mins(secs(L))}`) : '現在是原本那一版。') }));
    $('#dkgo').disabled = !n || !!bad || same;
    $('#dkgo').textContent = '重算';
    const h = $('#dkhow');
    h.hidden = !n || !!bad || PIPE.need(all_(), true).length === q.length;
    h.textContent = all ? (q.length > 2 ? `只算直接用到的 ${q.length} 步` : `只算「${q.map((s) => PIPE.STEPS[s][0]).join('、')}」`) : '連帶影響的也算';
    chips();
    pre();
    $('#dktx').value = JSON.stringify({ format: J.format, name: '我的規則', set: sorted(SET), ...(EX.clim.length ? { clim: EX.clim } : {}), ...(EX.war.length ? { war: EX.war } : {}) }, null, 1);
    hear({ t: 'bar' });
  }
  const sorted = (o) => Object.fromEntries(Object.entries(o).sort((a, b) => (a[0] < b[0] ? -1 : 1)));
  // ---------- 現成的改法 ----------
  const PRE = [
    ['人再多，口語也不會變快', { 'script.GROW': 1000, 'script.FADE': 1000 }],
    ['口語變得快一倍', { 'cul.MU': 2600 }],
    ['打下來，也沒有人搬來', { 'cul.WAR': 0 }],
    ['死守自己的字', { 'turn.BASE': 800 }],
    ['故事很快就變傳說', { 'lor.SLOW': 350, 'lore.LIVE': 1, 'lore.CLEAR': 60 }],
    ['大家都愛結盟', { 'econ.BIND': 130, 'econ.GUARD': 60, 'econ.LOOSE': 40, 'econ.FEUD.0': 4, 'econ.FEUD.1': 2, 'econ.FEUD.2': 10 }],
    ['記性很好，晚點才記帳', { 'ledger.LOADS.0': 900, 'ledger.LOADS.1': 2700, 'ledger.LOADS.2': 6000, 'ledger.LOADS.3': 12000 }],
    ['走海路沒有比較便宜', { 'flow.SEA': 1000 }],
    ['沒有人抄書', { 'tech.copy': 0 }],
    ['科技快一倍', { 'tech.spark': 2000 }],
    ['沒有天災', { 'haz.quake': 0, 'haz.erupt': 0, 'haz.storm': 0, 'haz.flood': 0, 'haz.drought': 0, 'haz.plague': 0, 'haz.solar': 0 }],
  ];
  function pre() {
    const now = JSON.stringify(sorted(SET));
    $('#dkpre').replaceChildren(
      ...PRE.map(([t, s]) => {
        const b = el('button', { type: 'button', className: 'sb', textContent: t }),
          on = JSON.stringify(sorted(s)) === now;
        b.setAttribute('aria-pressed', on);
        b.onclick = () => apply(on ? {} : s);
        return b;
      }),
    );
  }
  function apply(s, g) {
    SET = { ...s };
    ver++;
    keep();
    const k = Object.keys(SET)[0];
    grp = g ?? (k ? BY[k].g : grp === '*' ? 'tongue' : grp);
    if (W) stop();
    $('#dkres').hidden = true;
    OUT = null;
    bar();
    list();
  }
  // ---------- 重算 ----------
  let lock = null;
  function stop() {
    for (const w of W?.on ?? []) w.terminate();
    W = null;
    lock?.release?.().catch(() => {});
    lock = null;
    $('#dkg').hidden = true;
  }
  function run() {
    const L = steps(),
      set = sorted(SET),
      ex = JSON.parse(JSON.stringify(EX)),
      big = (navigator.deviceMemory || 0) >= 8 && (navigator.hardwareConcurrency || 1) >= 4,
      sec = (s) => PIPE.STEPS[s][4],
      tot = L.reduce((a, s) => a + sec(s), 0),
      me = { on: new Set(), over: {}, wait: [...L], now: new Map(), done: 0, ms: 0 };
    let k = speed();
    OUT = null;
    $('#dkres').hidden = true;
    W = me;
    navigator.wakeLock?.request('screen').then((x) => (W === me ? (lock = x) : x.release())).catch(() => {});
    const say = (a, b) => ($('#dkst').replaceChildren(el('b', { textContent: a }), el('small', { textContent: b })), hear({ t: 'say', a, b })),
      part = () => [...me.now].reduce((a, [s, t]) => a + Math.min(0.95, (performance.now() - t) / 1000 / (sec(s) * k)) * sec(s), me.done),
      tick = () => {
        if (W !== me) return;
        $('#dkg i').style.width = (100 * part()) / tot + '%';
        hear({ t: 'p', p: part() / tot });
        setTimeout(tick, 400);
      },
      tell = () => {
        const n = [...me.now.keys()];
        if (n.length) say(`正在算：${n.map((s) => PIPE.STEPS[s][0]).join('、')}`, `第 ${L.length - me.wait.length} 步，共 ${L.length} 步。${mins(((tot - part()) * k) / (big && me.wait.length > 1 ? 1.2 : 1)).replace('大約', '還要大約')}`);
      },
      die = (m, at) => {
        stop();
        fail(m);
        console.error(m, at || '');
      },
      // 一步一個背景程式，算完就關掉
      send = (msg, got) => {
        let w;
        try {
          w = new Worker('sim_worker.js');
        } catch (e) {
          return die('這個瀏覽器不讓網頁在背景計算');
        }
        me.on.add(w);
        w.onmessage = ({ data: m }) => {
          if (W !== me) return;
          w.terminate();
          me.on.delete(w);
          m.t === 'err' ? die(m.m, m.at) : got(m);
        };
        w.onerror = (e) => W === me && die(e.message || '背景程式沒有跑起來');
        w.postMessage(msg);
      },
      next = () => {
        if (!me.wait.length && !me.now.size)
          return send({ brief: 1, over: me.over }, (m) => {
            const files = Object.fromEntries(Object.entries(me.over).filter(([f]) => !f.startsWith('tech_')));
            stop();
            OUT = { set, ...ex, files, before: m.before, after: m.after, steps: L };
            res();
            bar();
            say('算好了', '往下看變了什麼，再決定要不要換到地圖上。');
            hear({ t: 'done', out: OUT });
          });
        for (const s of [...me.wait]) {
          if (me.now.size >= (big ? 2 : 1)) break;
          if (PIPE.AFTER[s].some((a) => me.wait.includes(a) || me.now.has(a))) continue;
          me.wait.splice(me.wait.indexOf(s), 1);
          me.now.set(s, performance.now());
          send({ step: s, set, ...ex, over: me.over }, (m) => {
            Object.assign(me.over, m.out);
            me.now.delete(s);
            me.done += sec(s);
            me.ms += m.ms;
            k = me.ms / 1000 / me.done;
            try {
              localStorage.setItem('ruledesk-speed', k.toFixed(2));
            } catch (e) {}
            next();
          });
        }
        tell();
      };
    $('#dkg').hidden = false;
    $('#dkg i').style.width = '0';
    $('#dkhow').hidden = true;
    $('#dkgo').disabled = false;
    $('#dkgo').textContent = '停';
    say('讀原本的資料', '可以先去看地圖，別關掉這一頁');
    next();
    tick();
  }
  const fail = (t) => {
    bar();
    $('#dkst').replaceChildren(el('b', { textContent: '沒有算完' }), el('small', { textContent: t + '。數字還在，可以再按一次。' }));
    hear({ t: 'fail', m: t });
  };
  const yr = (y) => (y === null || y > 9000 ? '一直沒有' : y < 0 ? `前 ${-y} 年` : `${y} 年`),
    vf = (v, u) => (v === null ? '沒有' : u === 'y' ? yr(v) : u === 'p' ? v + '%' : num(v));
  function table(O) {
    const R = O.before.map((b, i) => [b, O.after[i]]).filter(([b]) => O.steps.includes(b[0]) || O.steps.includes('haz')),
      tb = el('table', {}, el('thead', {}, el('tr', {}, el('th', { textContent: '' }), el('th', { textContent: '原本' }), el('th', { textContent: '改過' }))), el('tbody', {}, ...R.map(([b, a]) => el('tr', {}, el('td', { textContent: b[1] }), el('td', { textContent: vf(b[2], b[3]) }), el('td', { className: b[2] === a[2] ? '' : 'x', textContent: vf(a[2], a[3]) })))));
    return [tb, R.filter(([b, a]) => b[2] !== a[2]).length, R.length];
  }
  /** 算好的那一份換到地圖上：存在這台裝置，重新載入 */
  async function swap() {
    await RuleStore.save({ set: OUT.set, clim: OUT.clim, war: OUT.war, files: OUT.files, before: OUT.before, after: OUT.after, steps: OUT.steps });
    try {
      sessionStorage.setItem('ruledesk-go', '1');
    } catch (e) {}
    location.reload();
  }
  function res() {
    const [tb, n, m] = table(OUT),
      b = $('#dkres'),
      go = el('button', { type: 'button', className: 'vo-go', textContent: '換到地圖上' }),
      no = el('button', { type: 'button', className: 'sb', textContent: '不要了' }),
      p = el('p', { style: 'margin-top:10px;font-size:15px;color:var(--mut)', textContent: '同一套規則跑出來一定一樣，但動一個數字，抽籤的結果也會跟著換，所以小小的差別不一定是規則造成的，要看大的方向。' });
    go.onclick = async () => {
      go.disabled = true;
      go.textContent = '正在換…';
      try {
        await swap();
      } catch (e) {
        go.textContent = '換不上去';
        p.textContent = '這個瀏覽器不讓網頁存東西（可能是無痕模式），所以換不到地圖上。上面的比較還是真的；也可以複製下面的規則檔，換一個瀏覽器貼上。';
      }
    };
    no.onclick = () => {
      b.hidden = true;
      OUT = null;
    };
    b.replaceChildren(el('h3', { textContent: `${m} 個大數字裡，變了 ${n} 個` }), tb, el('div', { className: 'm' }, go, no), p);
    b.hidden = false;
    b.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  function nowbox() {
    const v = RuleStore.now(),
      b = $('#dknow');
    b.hidden = !v;
    if (!v) return;
    const back = el('button', { type: 'button', className: 'vo-go', textContent: '回到原本' }),
      see = el('button', { type: 'button', className: 'sb', textContent: '變了什麼' });
    back.onclick = async () => {
      back.disabled = true;
      await RuleStore.clear();
      location.reload();
    };
    see.onclick = () => {
      const t = b.querySelector('table');
      t ? t.remove() : b.append(table(v)[0]);
    };
    see.style.marginLeft = '10px';
    b.replaceChildren(el('p', { textContent: `地圖現在是你改過的那一版${exsay(v) ? '：' + exsay(v) : ''}${Object.keys(v.set).length ? `，改了 ${Object.keys(v.set).length} 個數字：` : ''}${Object.keys(v.set).slice(0, 4).map((k) => `${BY[k]?.n ?? k} ${BY[k] ? show(BY[k], v.set[k]) : v.set[k]}`).join('、')}${Object.keys(v.set).length > 4 ? '……' : ''}` }), back, see);
  }
  // ---------- 科技樹裡直接改一格多難 ----------
  window.RuleDesk = {
    stamp: () => String(ver) + !!J,
    set: () => ({ ...SET }),
    apply: (s) => apply(s),
    /** 讀或換掉改過的氣候和寫進歷史的仗 */
    extra: (o) => {
      if (o) {
        if (W) stop();
        EX = { ...EX, ...JSON.parse(JSON.stringify(o)) };
        OUT = null;
        $('#dkres').hidden = true;
        ver++;
        keep();
        if (J) bar();
      }
      return EX;
    },
    on: (f) => (ears.add(f), () => ears.delete(f)),
    busy: () => !!W,
    stop: () => (stop(), bar()),
    /** 只算直接用到的（deep 為真才連帶算後面的） */
    go: (deep) => {
      all = !!deep;
      run();
    },
    time: (deep) => mins(secs(PIPE.need(all_(), !!deep))),
    same: () => !!RuleStore.now() && pack(RuleStore.now()) === pack({ set: SET, ...EX }),
    n: () => Object.keys(SET).length,
    swap: () => swap(),
    run: () => run(),
    out: () => OUT,
    show: (k) => (J ? show(BY[k], val(k)) : ''),
    spec: () => BY,
    wrong,
    level(k) {
      const b = el('span', { style: 'display:inline-flex;align-items:center;gap:8px;flex-wrap:wrap' });
      if (!J) return b;
      const id = 'node.' + k,
        t = el('span', { style: 'min-width:4.6em;text-align:center' }),
        n = el('span', { className: 'tc0' }),
        say = () => {
          t.textContent = `${val(id) / 10} 級`;
          n.textContent = id in SET ? `原本 ${BY[id].d / 10} 級，到「規則台」按重算才會變` : '0 到 9，每一級難 2.4 倍';
        },
        btn = (s, d, a) => {
          const e = el('button', { type: 'button', className: 'tc_', textContent: s, style: 'min-width:44px;min-height:44px;font-size:20px;background:var(--well);color:inherit' });
          e.setAttribute('aria-label', a);
          e.onclick = () => {
            put(id, Math.max(0, Math.min(90, val(id) + d)));
            say();
          };
          return e;
        };
      say();
      b.append(btn('−', -5, '容易半級'), t, btn('＋', 5, '難半級'), n);
      return b;
    },
  };
  async function start() {
    const r = await fetch('dials.json');
    J = await r.json();
    J.q = '';
    J.D = J.dials.map(([k, g, n, d, lo, hi, u, t, s]) => ({ k, g, n, d, lo, hi, u, t, s }));
    for (const d of J.D) BY[d.k] = d;
    for (const k of T.KEYS) if (!T.GIVEN.includes(k)) BY['node.' + k] = { k: 'node.' + k, g: 'tech', n: T.NODES[k].name, d: Math.round((T.HARD0?.[k] ?? T.NODES[k].hard) * 10), lo: 0, hi: 90, u: '級', t: T.NODES[k].why, s: 0 };
    await RuleStore.ready;
    try {
      const v = JSON.parse(localStorage.getItem(KEY) || 'null') || RuleStore.now()?.set || {};
      for (const k in v) if (BY[k] && Number.isInteger(v[k]) && v[k] >= BY[k].lo && v[k] <= BY[k].hi && v[k] !== BY[k].d) SET[k] = v[k];
    } catch (e) {}
    try {
      const v = JSON.parse(localStorage.getItem(KEYX) || 'null') || RuleStore.now() || {};
      EX = { clim: ClimateCore.check(v.clim || [], 573), war: MarchCore.warcheck(v.war || [], 573, Array.from({ length: 64 }, (_, i) => i)) };
    } catch (e) {}
    const f = Object.keys(SET)[0];
    if (f) grp = BY[f].g;
    $('#dkgo').onclick = () => (W ? (stop(), bar()) : run());
    $('#dkhow').onclick = () => {
      all = !all;
      bar();
    };
    $('#dkcp').onclick = async () => {
      const t = $('#dktx');
      try {
        await navigator.clipboard.writeText(t.value);
      } catch (e) {
        t.select();
        document.execCommand?.('copy');
      }
      $('#dkcp').textContent = '複製好了';
      setTimeout(() => ($('#dkcp').textContent = '複製'), 1800);
    };
    $('#dkpa').onclick = () => {
      let o,
        bad = [];
      const b = $('#dkpa');
      try {
        o = JSON.parse($('#dktx').value);
        if (o.format !== J.format || typeof o.set !== 'object' || !o.set) throw 0;
      } catch (e) {
        b.textContent = '讀不懂這段';
        setTimeout(() => (b.textContent = '照這段套用'), 2200);
        return;
      }
      const s = {};
      try {
        EX = { clim: ClimateCore.check(o.clim || [], 573), war: MarchCore.warcheck(o.war || [], 573, Array.from({ length: 64 }, (_, i) => i)) };
      } catch (e) {
        bad.push('clim');
      }
      for (const [k, v] of Object.entries(o.set)) BY[k] && Number.isInteger(v) && v >= BY[k].lo && v <= BY[k].hi && (!NODE(k) || v % 5 === 0) ? v !== BY[k].d && (s[k] = v) : bad.push(k);
      apply(s, Object.keys(s).length ? '*' : undefined);
      b.textContent = bad.length ? `有 ${bad.length} 個不合用，跳過了` : `套用了 ${Object.keys(s).length} 個`;
      setTimeout(() => (b.textContent = '照這段套用'), 2600);
    };
    addEventListener('pagehide', () => stop());
    nowbox();
    bar();
    list();
    try {
      if (sessionStorage.getItem('ruledesk-go')) {
        sessionStorage.removeItem('ruledesk-go');
        Shell.toMap();
      }
    } catch (e) {}
  }
  start().catch((e) => {
    console.error(e);
    $('#dkst').innerHTML = '<b>規則台沒有載入</b><small>重新整理這一頁再試。</small>';
  });
})();
