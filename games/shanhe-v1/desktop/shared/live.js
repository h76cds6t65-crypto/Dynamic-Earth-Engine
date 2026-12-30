/* 住在地圖裡：把一縣、一年交給人物那一層（human.html），再把那個人現在怎樣畫回地圖。
   世界只有這裡一份。人物那層要什麼，用訊息來問；還回來的只有「他現在在哪、幾歲」和收據。
   收據記在旁邊的簿子裡，地圖的歷史一個字都不改（v0.11 的 E093、E301、E309）。 */
window.Live = (() => {
  const $ = (q) => document.querySelector(q),
    LOOK = ['聚落初起', '青銅夯土', '鐵器磚瓦', '印刷商市', '火器遠航', '蒸汽工業', '電力都會', '生態城市'],
    ERA = { stone: '早期農村', iron: '古代', song: '近古', clean: '消毒之後', now: '現代' },
    SO = { forage: '採集', tribe: '山裡的部落', farm: '種田', herd: '放牧', town: '城裡' },
    FORM = { band: '遊群', tribe: '部落', nomad: '游牧聯盟', city: '城邦', kingdom: '王國', dynasty: '王朝', nation: '工業國家' },
    MODE = { life: '一輩子', tile: '走進一塊地', polity: '誰說了算', valley: '河谷一年' },
    KEY = () => 'dee.live.v2.' + historyId,
    yn = (y) => (y < 0 ? `前 ${-y} 年` : `${y} 年`),
    el = (t, c, x) => {
      const e = document.createElement(t);
      if (c) e.className = c;
      if (x !== undefined) e.textContent = x;
      return e;
    };
  let J = null, // 接點
    A = null, // 地圖的介面 window.__map
    book = null,
    L = null, // 正在過的這個人
    face = null, // 他的臉
    frame = null,
    ready = null,
    CLS = null,
    on = false,
    sig = 'base',
    historyId = null,
    previous = null,
    readOnly = true,
    at = null; // 面板開在哪一縣哪一年
  const ta = () => (L && L.sx === 'f' ? '她' : '他');
  // The standalone map has one baseline. An engine adapter supplies its own
  // origin. Object key order is immaterial, but the order of edits is not.
  function historyKey(config, origin) {
    const rules = config ? { set: config.set ?? {}, clim: config.clim ?? [], war: config.war ?? [] } : null;
    return Join.hex(Join.canon({
      world: origin.world ?? 'shanhe-v1',
      branch: origin.branch ?? 'local',
      genesis: origin.genesis ?? 'ae87b747f70784c3163d6d3c798a41d0ff1bc172',
      dataVersion: origin.dataVersion ?? window.RuleStore?.VER ?? 'v1',
      ruleVersion: config?.v ?? null, rules
    }));
  }

  function restore(config) {
    book = new Join.Book();
    L = null;
    previous = null;
    readOnly = true;
    try {
      // v1 did not identify the climate or war history. Leave those slots intact.
      const old = config ? Join.hex(Join.canon(config.set || {})).slice(0, 12) : 'base';
      const legacy = localStorage.getItem('dee.live.v1.' + old);
      previous = localStorage.getItem(KEY());
      if (previous !== null) {
        const d = JSON.parse(previous);
        if (d?.history !== historyId || d.format !== 2 || !Array.isArray(d.r) ||
            (d.L !== null && d.L?.r !== sig) ||
            d.checksum !== Join.hex(JSON.stringify([historyId, d.L, d.r]))) throw Error('snapshot');
        const loaded = new Join.Book(d.r);
        if (loaded.r.length !== d.r.length) throw Error('duplicate receipt');
        book = loaded;
        L = d.L;
      } else if (legacy !== null) {
        A.toast?.('舊版存檔缺少完整的歷史識別，已保留原檔。這次使用新的存檔。');
      }
      readOnly = false;
    } catch {
      A.toast?.('無法核對地圖存檔，已停止寫入。請保留原檔並重新開啟。');
    }
  }

  function save() {
    try {
      if (readOnly || localStorage.getItem(KEY()) !== previous) {
        readOnly = true;
        A.toast?.('存檔已變更或無法讀取，這次未儲存。請重新開啟地圖。');
        return false;
      }
      // Keep the latest revision of every receipt. Limit only the UI list.
      const r = book.r;
      const checksum = Join.hex(JSON.stringify([historyId, L, r]));
      const next = JSON.stringify({ format: 2, history: historyId, L, r, checksum });
      localStorage.setItem(KEY(), next);
      previous = next;
      return true;
    } catch {
      A.toast?.('地圖紀錄未儲存。請檢查瀏覽器的儲存空間與權限後重試。');
      return false;
    }
  }

  const seats = new Map(),
    seat = (c, y) => {
      const k = c + ',' + y;
      if (!seats.has(k)) seats.set(k, J.seat(c, y));
      return seats.get(k);
    };

  /* ---------- 接上資料 ---------- */
  async function load(raw, origin = {}) {
    A = window.__map;
    try {
      const r = await fetch('relief.json');
      raw['relief.json'] = r.ok ? await r.json() : null;
    } catch (e) {
      raw['relief.json'] = null;
    }
    const T = window.HazTech;
    J = new Join.World((f) => raw[f], T.KEYS, Object.fromEntries(T.KEYS.map((k) => [k, T.NODES[k].name])));
    window.Succ?.load().catch(() => {});
    const n = window.RuleStore?.now();
    historyId = historyKey(n, origin);
    // The character protocol caps r at 40 characters. Storage uses all 64.
    sig = 'v2-' + historyId.slice(0, 32);
    seats.clear();
    face = null;
    restore(n);
    paintAll();
    Shell.ready();
    window.Roadway?.warm();
    window.Fate?.load().then(() => A.redraw?.(), () => {});
  }

  /* ---------- 人物那一層 ---------- */
  function mount() {
    if (ready) return ready;
    const box = el('div');
    box.id = 'layer';
    box.classList.add('off');
    box.innerHTML = '<div class="lb"><button type="button"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 6l6-2 6 2 6-2v14l-6 2-6-2-6 2zM9 4v14M15 6v14"/></svg>看地圖</button><b></b><span></span></div><div class="lw"><b></b><span></span><u></u><p></p></div><iframe title="人物：在這一縣過日子" allow="fullscreen; clipboard-write"></iframe>';
    $('#app').append(box);
    box.addEventListener('focusin', top);
    box.querySelector('.lb button').onclick = () => (now_.mode === 'saga' && L && L.w.c === now_.c ? hear({ op: 'map' }) : (post({ op: 'leave' }), hear({ op: 'home' })));
    frame = box.querySelector('iframe');
    ready = new Promise((ok) => {
      const f = (e) => {
        if (e.source !== frame.contentWindow || e.data?.dee !== 1) return;
        if (e.data.op === 'ready') ok();
        else hear(e.data);
      };
      addEventListener('message', f);
    });
    clip([]);
    frame.src = 'human.html#map'; // 有 #map 才是從地圖打開的；單獨放在別的網頁框裡，照樣是原來的河谷一年
    return ready;
  }
  let now_ = {};
  /** 最上面那一條：人在哪裡、哪一年 */
  const bar = (n, y) => {
    const b = $('#layer .lb');
    b.querySelector('b').textContent = n;
    b.querySelector('span').textContent = y === undefined ? '' : yn(y);
  };
  const post = (m) => frame.contentWindow.postMessage({ dee: 1, ...m }, '*');
  /** 整片蓋住地圖的只有要自己走路的那幾種；其他的是浮在地圖上的視窗 */
  const FULL = { tile: 1, valley: 1, free: 1 },
    SAY = ['地形的大形是真的高程，十八公里以內的起伏是補上去的。', '走進場景以後，按 W A S D 自己走，滑鼠轉頭。', '離開以後場景會拆掉，只留下一筆紀錄。', '同一個地方，換一個年代進去，房子和人都不一樣。', '每一縣會什麼，決定你看到的屋子、工具和衣服。'];
  let shown_ = null;
  let CS = null; // 用鏡頭看的時候，頁面顏色要一致，透明的地方才會真的透明
  function top() {
    const b = $('#layer');
    if (b && !b.classList.contains('full') && +b.style.zIndex !== Shell.z) b.style.zIndex = Shell.raise();
  }
  function cover(v) {
    on = v;
    const b = $('#layer'),
      f = v && !!FULL[now_.mode];
    if (b) {
      b.classList.toggle('off', !v);
      b.classList.toggle('full', f);
      b.style.zIndex = '';
      if (v && !f) top();
      if (!v) clip([]);
    }
    document.documentElement.classList.toggle('inlayer', f);
    A?.hold(f);
    if (v) setTimeout(() => frame.focus(), 60);
    Shell.tick();
  }
  /** 人物那一層是一整片透明的玻璃，只有這幾塊畫了東西；其他地方要點得到後面的地圖 */
  function clip(l) {
    if (!frame) return;
    l = l.filter((v) => v[3] > 1);
    frame.style.clipPath = l.length ? `path("${l.map(([x, y, w, h]) => `M${x} ${y}h${w}v${h}h${-w}z`).join('')}")` : 'inset(50%)';
  }
  /** 一段年份的事實，連同逃難會去的那幾縣 */
  function pack(c, y0, y1) {
    const o = {},
      go = (k, a) => {
        if (o[k]) return;
        const l = (o[k] = []);
        for (let y = a; y <= Math.min(3000, y1); y++) l.push(J.facts(k, y));
      };
    go(c, y0);
    let n = 0;
    for (const f of [...o[c]]) for (const h of f.hits) if (h.to >= 0 && n < 6 && !o[h.to]) (go(h.to, f.y), n++);
    return o;
  }
  const realms = (c, y0, y1) => ({ c, l: Array.from({ length: Math.min(3000, y1) - y0 + 1 }, (_, i) => J.realmFacts(c, y0 + i)) });
  /** 那一年那一縣的河：旱災少、水災多，沒有災就是平常 */
  function sky(c, y) {
    const f = J.facts(c, y),
      k = new Set(f.hits.map((h) => h.k));
    return k.has('flood')
      ? [[100, 128], '地圖上，這一年這裡鬧大水。雨季的水會比平常高很多。']
      : k.has('storm')
        ? [[100, 114], '地圖上，這一年有大風雨從海上來。']
        : f.luck === 0
          ? [[66, 78], '地圖上，這一年是荒年。河裡的水只有平常的六、七成。']
          : f.luck === 1
            ? [[84, 90], '地圖上，這一年收成不好，水比平常少。']
            : [[100, 100], '地圖上，這一年這裡沒有大災。'];
  }
  /** 視窗的材質，跟地圖這邊同一套 */
  const skin = () => {
    const s = $('#app').style,
      o = {};
    for (const k of ['pn', 'ink', 'dim', 'line', 'acc', 'on', 'onk', 'well', 'tx', 'fr', 'hf', 'rd', 'bad', 'good', 'me']) o[k] = s.getPropertyValue('--' + k);
    return o;
  };
  const line = (Z) => `${Z.look < 0 ? '採集營地' : LOOK[Z.look]}，${Z.realm ? Z.realm + '管著' : '沒有國家'}`;
  async function go(mode, o = {}) {
    if (!J) return;
    const c = o.c ?? at?.c ?? A.st.at,
      y = Math.min(Join.Y1, o.y ?? at?.y ?? A.year()),
      Z = { ...seat(c, y) },
      m = { op: 'open', mode, win: FULL[mode] ? 0 : 1, theme: document.documentElement.dataset.theme || '', skin: null };
    mount();
    delete frame.dataset.seed; // 那一層換了別的過法，原來那一生要重新接回來
    now_ = { mode, c, y };
    cover(true);
    clip([]);
    $('#layer').classList.add('wait');
    if (!FULL[mode] && mode !== 'meet') {
      // 地圖跟著過去
      A.jump(c, y);
      Shell.pick(null);
      Shell.clear();
    }
    $('#layer .lw b').textContent = mode === 'free' ? '河谷' : J.place(c, y);
    $('#layer .lw span').textContent = { tile: '正在堆出這裡的山和河', valley: '正在走進這條河谷', free: '正在走進河谷' }[mode] || '';
    $('#layer .lw p').textContent = SAY[Math.floor(Math.random() * SAY.length)];
    bar(mode === 'free' ? '不在地圖裡，自己選地方' : J.place(c, y), mode === 'free' ? undefined : y);
    await ready;
    if (mode !== 'free') {
      const n = [...J.place(c, y)][0];
      Object.assign(m, { w: { c, y, r: sig }, seat: Z, place: J.place(c, y), look: Z.look, line: line(Z), names: Array.from({ length: J.n }, (_, i) => J.place(i, y)), villages: [n + '上村', n + '下村'] });
      // 走進那塊地和那一國的位子：不管從哪裡進去，都是同一份
      m.geo = J.R ? J.geo(c, y) : '';
      m.bg = m.geo && window.Burg ? (window.Shire?.on ? Shire.bg(c, y) : J.guard(c, y)) : '';
      m.vl = c === A.vp ? 1 : 0;
      if (m.bg && o.lot >= 0) m.lot = o.lot;
      m.rim = A.rimOf(c);
      try {
        // 路是什麼路、墓地在哪裡、怎麼送人：只給畫面用，不進規則，也不進存檔
        await window.Fate?.load();
        const f = window.Fate?.core();
        m.rd = window.Roadway?.best(c, y) || null;
        if (f && m.bg) {
          m.fu0 = Fate.scene(c, y, ...(o.fate || []));
          m.yd = o.fate ? [m.fu0.yard, 0] : f.yard(c, y);
          m.fuGo = o.fate ? 1 : 0;
          if (!o.fate && m.fu0.yard !== m.yd[0]) m.fu0 = { ...m.fu0, yard: m.yd[0] };
        }
      } catch (e) {
        console.warn(e);
      }
      if (o.march) (m.mar = o.march), (m.marGo = 1);
      else if (A.st.lens === 'clim' && window.Clim?.ok()) m.wx = Clim.wx(c, y); // 在氣候模式選了月份，進去就是那個月的天氣
      m.side = J.coast(c, 1e6) ? 1e6 : J.coast(c, 5e6) ? 5e6 : 1e6;
      if (m.side > 1e6 && (o.lot >= 0 || A.here() === c)) (m.side = 1e6), (m.near = 1); // 從鄉里走進去，要和地圖上看到的那一片是同一張
      m.ppl = Math.round((Z.own ? J.lands(Z.own, y) : [c]).reduce((a, i) => a + A.folks(i, y), 0));
      if (mode === 'saga') {
        m.facts = pack(c, y, y + 110);
        try {
          await Fate.load();
          m.rt = Fate.pack(c, y);
          await window.Succ?.load();
          m.hr9 = window.Succ?.homes(c, y) || null;
        } catch (e) {
          console.warn(e); // 規矩的文字沒讀到，就照舊的過，不擋人
        }
        m.lot = CLS ? Array.from({ length: 60 }, (_, i) => J.born(c, y, `${c}|${y}|${i}`, CLS)) : [];
        for (const k of ['so', 'cls', 'sex', 'resume']) if (o[k] !== undefined) m[k] = o[k];
      } else if (mode === 'polity') {
        m.realm = realms(c, y, y + 60);
        m.role = o.role || 'head';
      } else if (mode === 'valley') [m.sky, m.skyT] = sky(c, y);
      else if (mode === 'meet') m.who = o.who;
    }
    if (!FULL[mode]) m.skin = skin(); // 地圖已經跳到那一年，材質跟著那個時代
    const seen = new Promise((ok) => ((shown_ = ok), setTimeout(ok, 9000)));
    post(m);
    await seen;
    $('#layer').classList.remove('wait');
  }
  function hear(m) {
    if (m.op === 'cls') CLS = m.cls;
    else if (m.op === 'need') {
      if (m.k === 'life') post({ op: 'facts', id: m.id, facts: pack(m.c, m.y0, m.y1) });
      else post({ op: 'facts', id: m.id, realm: realms(m.c, m.y0, m.y1) });
    } else if (m.op === 'life') {
      const { dee, op, ...x } = m;
      if (!L || L.seed !== x.seed || L.p !== x.p) face = null;
      L = { ...x, w: L && L.seed === x.seed ? L.w : { c: x.c, y: x.year }, r: sig, img: L && L.seed === x.seed && L.p === x.p ? L.img : '' };
      if (now_.mode === 'saga') {
        bar(J.place(L.c, L.year), L.year);
        frame.dataset.seed = L.seed;
        // 地圖的時間和位置跟著他走
        if (on && !A.st.mine) mineOn();
        else if (mine() && (A.st.base !== L.c || A.q() !== cap())) {
          if (A.st.base !== L.c) mineOn();
          else A.setP(cap());
        }
      }
      save();
      paintAll();
    } else if (m.op === 'face') {
      if (m.id !== 'me') got3(m);
      else if (L) {
        L.img = m.src;
        const i = new Image();
        i.onload = () => {
          face = i;
          paintAll();
        };
        i.src = m.src;
        save();
      }
    } else if (m.op === 'receipt') {
      const before = book.r.slice();
      try {
        if (!book.add(m.x)) return { status: 'duplicate', receipt: { ...m.x } };
      } catch (e) {
        if (!(e instanceof Join.Conflict)) throw e;
        return { status: e.code };
      }
      if (!save()) {
        book.r = before;
        return { status: 'unsaved' };
      }
      paintAll();
      return { status: 'saved', receipt: { ...m.x } };
    } else if (m.op === 'map') {
      post({ op: 'pause' });
      cover(false);
      mineOn();
    } else if (m.op === 'rects') clip(m.l, m.pad);
    else if (m.op === 'shown') shown_?.();
    else if (m.op === 'top') top();
    else if (m.op === 'toast') A.toast(m.t);
    else if (m.op === 'key') Shell.key(m);
    else if (m.op === 'live') mineOn(); else if (m.op === 'home') {
      cover(false);
      paintAll();
    } else if (m.op === 'liveas') {
      const p = m.who;
      go('saga', { c: p.c, y: Math.max(Join.Y0, Math.min(Join.Y1, p.born)), so: p.so, cls: p.cls, sex: p.sex ? 'f' : 'm' });
    }
  }
  /** 回到他身邊 */
  function back() {
    if (!L) return;
    if (frame && frame.dataset.seed === L.seed) {
      now_ = { mode: 'saga', c: L.w.c, y: L.w.y };
      if (!living()) mineOn();
      cover(true);
      post({ op: 'show' });
    } else go('saga', { c: L.w.c, y: L.w.y, resume: 1 });
  }

  /* ---------- 3D 的臉：地圖上每個人都由人物那一層拍一張，拍好換上 ---------- */
  const F3 = new Map(), // 代號 → 圖，或等著換上的畫布
    faceKey = (p) => [p.c, p.role, p.heir ? 'h' : p.elect ? 'e' : '', p.g, Math.round(p.age / 6), p.look].join('.');
  function face3(p, C, S) {
    if (!J || p.life) return null;
    const k = faceKey(p),
      f = F3.get(k);
    if (f instanceof Image) return f;
    if (f) {
      if (f.length < 60) f.push([C, p, S]);
      return null;
    }
    F3.set(k, [[C, p, S]]);
    mount().then(() => post({ op: 'face', id: k, who: folk({ ...p, age: Math.max(p.heir ? 4 : 18, p.age) }, p.c, Math.min(Join.Y1, p.y ?? A.year())) }));
    return null;
  }
  function got3(m) {
    const w = F3.get(m.id);
    if (!Array.isArray(w)) return;
    const i = new Image();
    i.onload = () => {
      F3.set(m.id, i);
      let hud = 0;
      for (const [C, p, S] of w) {
        if (C.canvas.id === 'fc') hud = 1;
        else if (C.canvas.isConnected) ((p.img = i), People.draw(C, p, S));
      }
      if (hud) A.hud();
    };
    i.src = m.src;
  }
  /** 人物視窗裡會動的那一個。空位在哪裡，3D 就跟到哪裡 */
  let S3 = null;
  function stage(e, p, w) {
    S3 = e ? { e, w, who: folk({ ...p, age: Math.max(p.heir ? 4 : 18, p.age) }, p.c, Math.min(Join.Y1, p.y ?? A.year())), k: '' } : null;
    if (!e) return frame && post({ op: 'stage' });
    mount().then(follow3);
  }
  function follow3() {
    if (!S3) return;
    if (!S3.e.isConnected || S3.w.e.hidden) {
      S3 = null;
      post({ op: 'stage' });
      return;
    }
    if (!on) {
      const r = S3.e.getBoundingClientRect(),
        b = S3.w.b.getBoundingClientRect(),
        y0 = Math.max(r.top, b.top),
        y1 = Math.min(r.bottom - 62, b.bottom),
        k = [r.left, r.top, r.width, r.height, y0, y1, S3.w.e.style.zIndex].map(Math.round).join();
      if (k !== S3.k) {
        const z = S3.k.split(',').slice(2, 4).join() !== k.split(',').slice(2, 4).join();
        S3.k = k;
        $('#layer').style.zIndex = +S3.w.e.style.zIndex + 1;
        post({ op: 'stage', who: S3.who, sized: z, r: [r.left, r.top, r.width, r.height], v: [r.left, y0, r.width, Math.max(0, y1 - y0)] });
      }
    } else S3.k = '';
    requestAnimationFrame(follow3);
  }

  /* ---------- 地圖上的他 ---------- */
  const role = () => (['lord', 'official', 'chief', 'head'].includes(L.cls) ? 2 : L.cls === 'merchant' ? 3 : 4),
    cap = () => (L ? J.q(L.year) : 100);
  /** 用他自己的眼睛看地圖：只看得到消息傳得到的地方，也看不到還沒過的年 */
  function mineOn() {
    if (!L) return;
    frame && (frame.dataset.seed = L.seed);
    A.st.mode = 'year';
    A.setRole(role(), L.c, 1);
    A.setP(cap());
    A.near(L.c, on ? 200 : 0);
    paintAll();
  }
  const mine = () => (L && A?.st.mine ? L : null),
    /** 正在過日子：右下角換成過一年、快轉那幾顆 */
    living = () => !!(mine() && frame && frame.dataset.seed === L.seed),
    act = (k) => {
      if (!frame) return back();
      if (!on || now_.mode !== 'saga') back();
      post({ op: 'act', k });
    },
    esc = () => {
      // 最上面是人物那一層：先收起來
      if (!on || FULL[now_.mode]) return 0;
      if (now_.mode === 'saga') hear({ op: 'map' });
      else (post({ op: 'leave' }), hear({ op: 'home' }));
      return 1;
    },
    layerTop = () => (on && !FULL[now_.mode] ? +$('#layer').style.zIndex || 0 : 0);
  function me(p, y) {
    const l = mine();
    if (!l) return p;
    const now = J.q(l.year) === J.q(y),
      a = now ? l.age : y - l.born;
    return Object.assign(p, { name: l.name || '還沒有名字', sex: l.sx === 'f' ? 1 : 0, age: Math.max(0, a), title: l.clsn, born: l.born, since: l.born, until: Math.max(l.born + 60, l.year + 6), elect: false, prev: null, next: { rel: '家裡的人', name: '', age: 20 }, why: '', sur: '', traits: [], img: face, life: 1, soon: a < 0 });
  }

  /* ---------- 畫面 ---------- */
  const chip = (t, f, c = '') => {
    const b = el('button', c, t);
    b.type = 'button';
    b.onclick = f;
    return b;
  };
  /** 縣視窗裡「過日子」那一頁 */
  function panel(e, c, y) {
    if (!J) return;
    if (A.st.mode === 'day') y = 1082;
    y = Math.min(y, Join.Y1);
    at = { c, y };
    const Z = seat(c, y),
      n = J.place(c, y),
      w = Object.entries(Z.ways).sort((a, b) => b[1] - a[1]),
      all = w.reduce((a, [, v]) => a + v, 0),
      f = J.facts(c, y),
      ppl = Math.round((Z.own ? J.lands(Z.own, y) : [c]).reduce((a, i) => a + A.folks(i, y), 0));
    e.innerHTML = '<p class="hd0"></p><ul class="ways" aria-label="這裡的人怎麼過日子"></ul><p class="nt"></p><div class="ms"></div><div class="pk"></div><p class="nt f">時代只看當地現在會什麼，不看是哪一年。社會各占多少是設計值。大災、改朝和技術都來自這張地圖，編號一樣；還沒發生的不會先說。</p>';
    e.querySelector('.hd0').textContent = `${yn(y)}，${line(Z)}，「${ERA[Z.era]}」的日子。這裡的人這樣討生活：`;
    e.querySelector('.ways').append(
      ...w.map(([k, v]) => {
        const li = el('li'),
          p = Math.round((v * 100) / all);
        li.style.setProperty('--w', Math.max(2, p) + '%');
        li.append(el('b', '', SO[k]), el('i'), el('span', '', p < 1 ? '不到 1%' : p + '%'));
        return li;
      }),
    );
    const news = [...f.hits.map((h) => `今年有${A.dz().kind.find((q) => q[0] === h.k)[1]}`), ...(f.luck === 0 ? ['今年是荒年'] : [])];
    e.querySelector('.nt').textContent = (news.length ? [...new Set(news)].join('，') + '。' : '') + (y > 2920 ? '地圖只算到公元 3000 年，過到那一年就會停下。' : '');
    const M = [
      ['saga', '活一輩子', L && L.alive ? `從出生到老，再由家人接下去。會取代${L.name || '現在這個人'}` : '從出生到老，再由家人接下去'],
      ['tile', '走進這塊地', J.R ? '照這裡真實的高低，自己走、自己動手、選職業' : '自己走、自己動手、選職業'],
      ['polity', '誰說了算', `${Z.realm || n}，${FORM[Z.form]}，${A.big(ppl)}人。位子怎麼分、怎麼裁`],
      ['valley', '過這一年', `兩個村共用一條河，三十六旬。${sky(c, y)[1].replace('地圖上，', '')}`],
    ];
    if (L && L.c === c && L.alive) M.unshift(['back', `回到${L.name || ta()}身邊`, `${L.age} 歲，${yn(L.year)}`]);
    if (M.filter((m) => m[0] !== 'back' && !(m[0] === 'saga' && !(L && L.c === c && L.alive))).length % 2) M.at(-1)[3] = 1;
    e.querySelector('.ms').append(
      ...M.map(([k, t, d, z]) => {
        const b = chip('', () => (k === 'back' ? back() : go(k, { c, y })), (k === 'back' || (k === 'saga' && !(L && L.alive)) ? 'a ' : '') + (z || k === 'back' || (k === 'saga' && !(L && L.c === c && L.alive)) ? 'w' : ''));
        b.append(el('b', '', t), el('span', '', d));
        return b;
      }),
    );
    const own = book.r.filter((x) => x.c === c).slice(-4).reverse();
    if (own.length) e.querySelector('.pk').append(el('h3', '', '你在這裡過過的'), list(own));
  }
  /** 地圖上的人，換成人物那層看得懂的樣子：同一個人，同一條傳承線，DNA 由那邊照編號算 */
  function folk(p, c, y) {
    const Z = seat(c, y),
      B = seat(c, Math.max(Join.Y0, Math.min(Join.Y1, p.born))),
      cast = (E, form) => {
        const so = Z.ways, main = Object.entries(E.ways).sort((a, b) => b[1] - a[1])[0][0], town = E.era !== 'stone' && E.look >= 1;
        void so;
        if (main === 'forage') return ['forage', 'common'];
        if (p.role < 3) return form === 'tribe' || form === 'band' ? ['tribe', 'head'] : form === 'nomad' && E.era !== 'stone' ? ['herd', 'chief'] : town ? ['town', 'official'] : ['farm', 'lord'];
        if (p.role === 3) return town ? ['town', 'merchant'] : ['farm', 'owner'];
        return main === 'town' ? ['farm', 'owner'] : [main, main === 'farm' ? 'owner' : 'common'];
      },
      a = cast(Z, Z.form),
      b = cast(B, B.form);
    void b;
    return { c, role: p.role, g: p.g, elect: p.elect && !p.heir ? 1 : 0, ...(p.heir ? { path: p.heir.path } : {}), sex: p.sex, age: p.age, born: Math.max(Join.Y0, p.born), name: p.name, title: `${p.title}，${J.place(c, y)}，${yn(y)}`, line: Z.realm ? `${Z.realm}的人。` : '這裡沒有國家。', traits: p.traits, rows: [['時代', ERA[Z.era]], p.heir ? ['怎麼接的', p.heir.tag] : ['第幾代', p.elect ? '選出來的' : `第 ${p.g + 1} 代`], [p.elect ? '前任' : p.prev?.rel || '上一代', p.prev?.name || '不詳']], so: a[0], cls: a[1], era: Z.era };
  }
  /** 人物面板多幾顆按鈕。T 是「看別人」；沒有 T 就是現在換成的那個人 */
  function who(e, r, p, T) {
    if (!J) return;
    const l = T ? null : mine(),
      c = T ? p.c : A.st.at,
      y = Math.min(Join.Y1, T ? T.y : A.year()),
      b = el('div', 'act'),
      add = (t, f, k = '') => b.append(chip(t, f, k));
    if (r && !l) {
      const w = folk(p, c, y);
      add('看全身', () => go('meet', { c, y, who: w }), 'on');
      add(`從出生那年活起`, () => hear({ op: 'liveas', who: w }), 'hot');
      if (T) add('用這個人的眼睛看', () => (A.jump(c, y), A.setRole(r, c)));
    }
    if (L && !T) add(l ? `回到${L.name || ta()}身邊` : `用${L.name || ta()}的眼睛看`, () => (l ? back() : mineOn()), l ? 'hot' : '');
    if (l) {
      e.querySelector('.sk')?.remove();
      e.querySelector('.tr')?.remove();
      const d = e.querySelector('dl');
      while (d.children.length > 2 && !['看得到'].includes(d.children[d.children.length - 2].textContent)) (d.lastChild.remove(), d.lastChild.remove());
      e.querySelector('.g').textContent = p.soon ? `那時${ta()}還沒出生` : `第 ${l.gen} 代，${l.son}`;
      e.querySelector('.n').textContent = l.alive ? '這是你正在過的這個人。只看得到消息傳得到的地方，也看不到還沒過的年。' : `${ta()}已經走了。`;
      e.querySelector('.f').textContent = '換人看不會改動世界。切到全知，看得到全部，但全知不能替人做決定。';
    }
    if (b.children.length) e.querySelector('.rs').after(b);
  }
  /** 時間軸上，活過的那些年畫成一條金線 */
  function band(C, X0, pos, pc) {
    if (!book) return;
    for (const x of book.r) {
      if (x.k !== 'life' && x.k !== 'polity') continue;
      const a = X0(pos(x.y0)),
        b = Math.max(a + 3, X0(pos(x.y1))),
        now = L && x.id === `L-${L.seed}-${L.p}`;
      C.fillStyle = now ? '#fff3c4' : x.k === 'life' ? '#e9bd3c' : '#8fd3ff';
      C.strokeStyle = 'rgba(20,12,6,.75)';
      C.lineWidth = 1;
      C.beginPath();
      C.roundRect(a, x.k === 'life' ? 32 : 27, b - a, 4, 2);
      C.fill();
      C.stroke();
    }
  }
  /** 地圖上的腳印：活過的縣是小點，現在這個人站在他那一縣 */
  function draw(X, s) {
    if (!book || s < 3.4 || s > 6.2) return;
    const seen = new Set();
    for (const x of book.r) {
      if (seen.has(x.c)) continue;
      seen.add(x.c);
      const p = A.spot(x.c);
      if (!p) continue;
      X.beginPath();
      X.arc(p[0], p[1], 5, 0, 7);
      X.fillStyle = '#e9bd3c';
      X.strokeStyle = '#2a1a0c';
      X.lineWidth = 2;
      X.fill();
      X.stroke();
    }
    if (!L || J.q(L.year) !== A.q()) return;
    const p = A.spot(L.c);
    if (!p) return;
    const r = 19;
    X.save();
    X.translate(p[0], p[1] - r - 12);
    X.beginPath();
    X.moveTo(-6, r - 3);
    X.lineTo(0, r + 10);
    X.lineTo(6, r - 3);
    X.fillStyle = '#e9bd3c';
    X.fill();
    X.beginPath();
    X.arc(0, 0, r, 0, 7);
    X.fillStyle = '#e9bd3c';
    X.fill();
    X.beginPath();
    X.arc(0, 0, r - 3, 0, 7);
    X.fillStyle = '#4d3524';
    X.fill();
    X.clip();
    if (face) X.drawImage(face, -r, -r, r * 2, (r * 2 * face.height) / face.width);
    else {
      X.fillStyle = '#f6e6c6';
      X.font = '700 17px "LXGW WenKai TC",serif';
      X.textAlign = 'center';
      X.textBaseline = 'middle';
      X.fillText([...(L.name || '你')][0], 0, 1);
    }
    X.restore();
  }
  function list(rows) {
    const u = el('ul', 'fp');
    for (const x of rows) {
      const li = el('li'),
        b = chip('', () => {
          Shell.toMap();
          A.jump(x.c, x.y0);
        });
      b.append(el('b', '', `${x.who || J.place(x.c, x.y0)}`), el('i', '', `${x.y0 === x.y1 ? yn(x.y0) : `${yn(x.y0)}到${yn(x.y1)}`}，${J.place(x.c, x.y1)}`), el('span', '', `${MODE[x.k]}。${x.tx}`));
      li.append(b);
      u.append(li);
    }
    return u;
  }
  function paintAll() {
    if (!J) return;
    if (L && L.img && !face) {
      const i = new Image();
      i.onload = () => {
        face = i;
        A.paint();
        A.hud();
      };
      i.src = L.img;
    }
    const b = $('#mine');
    b.hidden = !L;
    if (L) {
      b.querySelector('b').textContent = L.alive ? `回到${L.name || ta()}身邊` : `${L.name || ta()}走了`;
      b.querySelector('i').textContent = `${L.age} 歲，${J.place(L.c, L.year)}，${yn(L.year)}`;
    }
    const f = $('#fpl');
    if (f) f.replaceChildren(book.r.length ? list(book.r.slice(-24).reverse()) : el('p', 'nt', '還沒有。過完一段日子，這裡會多一張收據。'));
    A.paint();
    A.hud();
    Shell.tick();
  }
  /** 尺度尺最底下那一格：一個人 */
  function start() {
    const c = A.st.sel?.k === 'p' ? A.st.sel.id - 1 : A.st.at;
    Shell.live(c, A.year());
  }
  const init = () => {
    $('#man').onclick = start;
    $('#mine').onclick = back;
    document.querySelectorAll('[data-live]').forEach(
      (b) =>
        (b.onclick = () => {
          const [k, c, y] = b.dataset.live.split(',');
          if (k === 'free') return go('free');
          Shell.toMap();
          A.jump(+c, +y);
          k === 'open' ? Shell.live(+c, +y) : go(k, { c: +c, y: +y });
        }),
    );
  };
  /** 看的正是他活著的這一版：年份寫他的，不寫那一版快照的 */
  const yat = (y) => (mine() && J.q(L.year) === J.q(y) ? L.year : undefined);
  return { at: yat, load, init, panel, face3, stage, warm: mount, skin: () => on && post({ op: 'skin', skin: skin() }), seat3: (c, y) => go('tile', { c, y }), who, me, mine, living, act, esc, layerTop, face: () => face, place: (c, y) => J.place(c, y), cap, band, draw, go, back, hear, seat, mineOn, get on() { return on; }, get L() { return L; }, get J() { return J; }, get book() { return book; }, key: () => (L ? L.seed + L.p + L.year + !!face + (A?.st.mine ? 'm' : '') : '') };
})();
