// 一次重算：照順序跑選到的幾步，每一步讀寫同一份檔案清單（Map：檔名 → 內容）。網頁的背景程式和 node 的檢查共用。
// 除了天災和科技（haz_engine.js、haz_tech.js 本來就是手寫的），其他都是 py2js.py 從 Python 翻過來的同一份程式。
const PIPE = (() => {
  'use strict';
  // 代號: [名稱, 要跑的程式, 寫出哪幾個檔, 這一步吃哪幾組數字, 用這台雲端電腦大約幾秒（只拿來分配進度條）]
  const STEPS = {
      haz: ['天災與科技', null, ['disaster.json', 'tech.json', 'history.json'], ['haz', 'tech', 'node', 'disaster', 'tech_', 'clim', 'war'], 14],
      ledger: ['帳與數字', 'ledger', ['ledger.json', 'history.json'], ['ledger', 'led', 'flow', 'mark', 'mrk'], 20],
      econ: ['經濟與聯盟', 'econ', ['econ.json'], ['econ', 'eco', 'flow', 'mark', 'mrk'], 28],
      culture: ['口語與文字', 'culture', ['culture.json', 'han.json'], ['script', 'tongue', 'cul'], 9],
      turn: ['換文字', 'turn', ['turn.json'], ['turn', 'script', 'flow'], 15],
      lore: ['傳說、信仰、地名', 'lore', ['lore.json'], ['lore', 'lor', 'script'], 40],
      imagery: ['圖像', 'imagery', ['images.json'], ['image', 'img', 'script'], 17],
      marks: ['部落與徽記', 'marks', ['marks.json'], ['mark', 'mrk', 'script'], 13],
      verse: ['詩與詞', 'verse', ['verse.json'], ['verse', 'ver', 'script'], 12],
    },
    ORDER = Object.keys(STEPS),
    // 前面這一步變了，後面哪幾步要跟著重算
    NEXT = { haz: ['ledger', 'econ', 'culture', 'turn', 'lore', 'imagery', 'marks', 'verse'], ledger: ['econ', 'culture', 'turn', 'lore', 'imagery', 'marks', 'verse'], econ: ['culture', 'turn', 'lore', 'imagery', 'marks', 'verse'], culture: ['turn', 'lore', 'imagery', 'marks', 'verse'], turn: ['lore', 'imagery', 'marks', 'verse'], lore: ['imagery'], imagery: ['lore'], marks: [], verse: [] },
    // 要等哪幾步先算完
    AFTER = Object.fromEntries(ORDER.map((s, i) => [s, ['marks', 'verse'].includes(s) ? ORDER.slice(0, 5) : ORDER.slice(0, i)])),
    head = (k) => k.split('.')[0],
    direct = (set) => ORDER.filter((s) => Object.keys(set).some((k) => STEPS[s][3].includes(head(k)))), // 改氣候、改戰爭寫成 clim.、war. 開頭，算在第一步
    // 改了這些數字，哪幾步要重算。all：後面受影響的也算
    need = (set, all = true) => {
      const a = new Set(direct(set));
      if (all) for (const s of [...a]) for (const t of NEXT[s]) a.add(t);
      return ORDER.filter((s) => a.has(s));
    };
  // ---------- 天災與科技：和 haz/disaster.py 同一件事 ----------
  const zd = (s, i) => s.charCodeAt(i) - 35,
    NO = 9999;
  function read(s) {
    const o = [];
    for (let i = 0; i < s.length; ) {
      const y = zd(s, i) * 90 + zd(s, i + 1) - 4000,
        a = zd(s, i + 2),
        b = zd(s, i + 3);
      i += 4;
      let r = -1;
      if (b === 5 || b === 6) (r = zd(s, i) * 90 + zd(s, i + 1) - 1), (i += 2);
      o.push([y, a, b, r]);
    }
    return o;
  }
  function spans(d) {
    const o = [];
    for (const [y, s] of d) {
      const on = s === 3 || s === 4 || s === 5,
        e = o[o.length - 1];
      if (on && (!e || e[1] !== NO)) {
        if (e && e[1] === y) e[1] = NO;
        else o.push([y, NO]);
      } else if (!on && e && e[1] === NO) e[1] = y;
    }
    return o.filter((v) => v[0] < v[1]);
  }
  function hist(T, H, ev) {
    const L = [];
    T.OLD.forEach((k, t) => {
      if (k === 'farm') return;
      const i = T.KI[k],
        q = [];
      let lo = NO,
        hi = -NO;
      ev[i].forEach((s, c) => {
        const d = read(s),
          z = spans(d);
        if (k !== 'write') {
          H.U[t][c] = z.length ? z[0][0] : NO;
          const kn = k !== 'print' ? d.filter((v) => v[1]).map((v) => v[0]) : read(ev[T.KI.paper][c]).filter((v) => v[1] >= 2).map((v) => v[0]);
          H.K[t][c] = Math.min(H.U[t][c], ...kn);
        }
        z.forEach(([, a], j) => {
          const b = j + 1 < z.length ? z[j + 1][0] : NO;
          if (a < NO) q.push(c, a, b), (lo = Math.min(lo, a)), (hi = Math.max(hi, Math.min(b, 3000)));
        });
      });
      if (q.length) L.push({ n: '忘了' + ({ print: '印書', canal: '水利' }[k] ?? T.NODES[k].name), t: [t], y: [lo, hi], c: q });
    });
    H.loss = L;
    return H;
  }
  function haz(F, cfg, G) {
    const set = cfg.set || {},
      E = G.HazEngine,
      T = G.HazTech,
      X = G.Haz,
      part = (p) => Object.fromEntries(Object.entries(set).filter(([k]) => head(k) === p).map(([k, v]) => [k.slice(p.length + 1), v])),
      back = [];
    // 規則裡的常數也能改：先換上，跑完換回來
    for (const [p, m] of [['disaster', X], ['tech_', T]])
      for (const [k, v] of Object.entries(part(p))) {
        const a = k.split('.');
        let o = Array.isArray(m[a[0]]) && a.length > 1 ? m : m.P;
        while (a.length > 1) o = o[a.shift()];
        back.push([o, a[0], o[a[0]]]);
        o[a[0]] = v;
      }
    // 打下來的縣先寫進歸屬表；氣候照改過的算
    let J;
    const W0 = F.get('haz_world.json'),
      pol = F.get('history.json').pol,
      W = cfg.war?.length ? { ...W0, own: G.MarchCore.graft(W0.own, W0.Y, Object.fromEntries(Object.entries(pol).map(([k, v]) => [k, v.cap])), G.MarchCore.warcheck(cfg.war, W0.own.length, Object.keys(pol))) } : W0,
      K = cfg.clim?.length ? G.ClimateCore.make(F.get('climate.json'), F.get('history.json'), W0, cfg.clim) : null;
    try {
      J = new E.Run(new E.World(W), { dial: part('haz'), tech: part('tech'), hard: part('node'), ...(K ? { clim: K } : {}) }).run();
    } finally {
      for (const [o, k, v] of back.reverse()) o[k] = v;
    }
    const tc = J.tc,
      old = F.get('disaster.json'),
      n = W.co.length,
      Y = W.Y;
    delete J.tc;
    J.stat.ctrl = old.stat.ctrl ?? {};
    const O = {};
    for (const k of ['kind', 'guard', 'names', 'riv', 'vol', 'co', 'q8', 'ts8', 'vk', 'vi', 'eq', 'trk', 'span', 'hold']) O[k] = old[k];
    F.set('disaster.json', JSON.parse(JSON.stringify({ ...O, ...J })));
    F.set('tech.json', JSON.parse(JSON.stringify({ ev: tc.ev, first: tc.first, world: tc.world, count: tc.count, lost: tc.lost, dial: tc.dial, seed: tc.seed, ore: W.tw.ore, cmp: F.get('tech.json')?.cmp ?? null })));
    const H = structuredClone(F.get('history.json')),
      lo = new Map();
    for (const [c, a, b, r] of J.lo) (lo.get(c) ?? lo.set(c, []).get(c)).push([a, b, r]);
    H.own = W.own.map((w, c) => {
      const o = [];
      let j = 0,
        cur = 0,
        p = null;
      for (let q = 0; q < Y.length; q++) {
        while (j < w.length && w[j] <= q) (cur = w[j + 1]), (j += 2);
        const v = (lo.get(c) || []).some(([a, b, r]) => a <= Y[q] && Y[q] < b && r === cur) ? 0 : cur;
        if (p === null || v !== p) o.push(q, v);
        p = v;
      }
      return o;
    });
    hist(T, H, tc.ev);
    F.set('history.json', H);
    F.set('tech_first.json', { forge: tc.first[T.KI.bronze]?.slice(0, 2) ?? [NO, 0], lamp: tc.first[T.KI.ship]?.slice(0, 2) ?? [NO, 0], steam: tc.first[T.KI.steam]?.slice(0, 2) ?? [NO, 0] });
    F.set('tech_years.json', { U6: H.U[6].slice(), K6: H.K[6].slice() });
  }
  function step(s, F, cfg, mods, G) {
    const set = cfg?.set || {};
    if (s === 'haz') return haz(F, cfg || {}, G);
    F.set('rules.json', { format: 'rules-dials-v1', name: '', set });
    return new PY.Proc(mods, F, Object.keys(set).length ? { RULES: 'rules.json' } : {}).run(STEPS[s][1]);
  }
  // 一份歷史的幾個大數字，拿來比改之前和改之後。[哪一步, 說明, 值, 種類：n 個數、y 年份、p 百分比]
  function brief(F, T) {
    const g = (f) => F.get(f),
      H = g('history.json'),
      Y = H.Y,
      q = Y.indexOf(2026),
      n = H.own.length,
      sum = (a) => a.reduce((x, y) => x + y, 0),
      mid = (a) => a.slice().sort((x, y) => x - y)[a.length >> 1],
      o = [],
      C = g('culture.json'),
      E = g('econ.json'),
      U = g('turn.json'),
      L = g('lore.json'),
      M = g('marks.json'),
      V = g('verse.json'),
      I = g('images.json'),
      D = g('disaster.json'),
      K = g('tech.json');
    if (T && K) {
      for (const k of ['iron', 'print', 'laws', 'steam', 'net']) o.push(['haz', '第一次：' + T.NODES[k].name, K.first[T.KI[k]]?.[0] ?? null, 'y']);
      o.push(['haz', '今天一縣平均用得起幾樣東西', Math.round(sum(K.count.map((c) => c[q * 3])) / n), 'n'], ['haz', '縣裡忘掉過幾次', sum(K.lost), 'n']);
    }
    o.push(['haz', '大災幾場', D.ev.length, 'n'], ['haz', '一共幾朝', D.st.length, 'n']);
    o.push(['ledger', '最早寫字', Math.min(...H.U[2]), 'y'], ['ledger', '一半的縣會寫字', mid(H.U[2]), 'y']);
    o.push(['econ', '結過幾個聯盟', E.lg.length, 'n'], ['econ', '公元 500 年用幾種錢', E.stat.kinds['500'] ?? 0, 'n'], ['econ', '公元 1082 年會鑄錢的縣', sum((E.stat.stage['1082'] || []).slice(4)), 'n']);
    o.push(['culture', '一共出現過幾種話', C.lang.length, 'n'], ['culture', '今天還有幾種話', C.lang.filter((l) => l.a <= q && (l.b == null || l.b > q)).length, 'n'], ['culture', '改過口的縣', C.ch.filter((a) => a.some((v, i) => i % 2 === 0 && v < 0)).length, 'n']);
    o.push(['turn', '整套換過字，共幾縣次', sum(Object.entries(U.stat).filter(([k]) => k.startsWith('to_')).map((v) => v[1])), 'n']);
    o.push(['lore', '講法一共變過幾次', L.stat.slow + L.stat.big, 'n'], ['lore', '改過名的地方', L.pn.filter((a) => a.length).length, 'n'], ['lore', '分出去幾座廟', L.sh.length, 'n'], ['lore', '今天有幾個文化', L.cu.filter((c) => c.a <= q && (c.b == null || c.b > q)).length, 'n']);
    o.push(['imagery', '圖案一共改過幾次', sum(I.stat), 'n']);
    o.push(['marks', '最早有幾個部落', M.tb.filter((t) => t.q === 0).length, 'n'], ['marks', '分家和合併', (M.stat.split || 0) + (M.stat.ally || 0) + (M.stat.ally0 || 0), 'n']);
    o.push(['verse', '《南林》過半的縣聽不懂了', ((k) => (k < 0 ? null : Y[V.poem[0].q + k]))(V.stat[0].findIndex((v) => v[0] < 50)), 'y']);
    return o;
  }
  return { STEPS, ORDER, NEXT, AFTER, direct, need, step, read, spans, brief };
})();
if (typeof module !== 'undefined') module.exports = PIPE;
