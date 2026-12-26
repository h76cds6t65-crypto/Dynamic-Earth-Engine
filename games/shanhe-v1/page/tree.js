/* 科技樹的畫面。資料和名字從 haz_tech.js 來，每一格現在怎樣由呼叫的人告訴它 */
(() => {
  const T = window.HazTech,
    SH = { tally: '記下來再比', measure: '量和算', reason: '講道理', atom: '小粒組成', sphere: '大地是圓的', proof: '推理證明', anat: '自己剖開看', sun: '地球繞太陽', test: '動手試', inertia: '不擋就一直動', laws: '天地同一條理', market: '價錢自己平衡', element: '元素', chance: '算運氣', cell: '細胞', energy: '能量不滅', evolve: '生物會變', field: '場', heredity: '遺傳', relat: '時間會變慢', quantum: '量子', compute: '什麼都能算', info: '消息可以秤', system: '看整套', cowork: '和機器一起想', fallow: '輪種', seedd: '三行耬車', newcrop: '玉米和番薯', kiln: '高溫窯', cofus: '灌鋼', openh: '平爐鋼', archb: '空肚石拱橋', lift: '安全電梯', bulkh: '隔艙', polio: '全民打疫苗', crispr: '剪基因', analy: '卡片齒輪機', micro: '微處理器', reuse: '會飛回的火箭', city: '街和水溝', deep: '大地很老', sewer: '下水道', map: '比例地圖', yingz: '營造書', collar: '胸帶和肩套', longit: '航海鐘', lathe: '工具機', interch: '互換零件', period: '元素表', green: '矮稈稻麥', ct: '切片掃描', gmo: '改基因作物', genome: '讀完基因', print3d: '三維列印', rockt2: '液體火箭', bessemer: '大量煉鋼', concrete: '鋼骨混凝土', scope: '望遠鏡', lens: '透鏡', engine: '內燃機', herb: '醫書', germ: '消毒', electric: '電力網', pump: '真空', ash: '火山灰水泥', ai: '會學的機器', zero: '數字和零', algebra: '用字母算' },
    name = (k) => SH[k] || T.NODES[k].name,
    CW = 126,
    RH = 60,
    NW = 106,
    NH = 46,
    X0 = 34,
    ups = (k) => [...T.NODES[k].need.flat(), T.NODES[k].mode].filter(Boolean),
    KIDS = Object.fromEntries(T.KEYS.map((k) => [k, []]));
  for (const j of T.KEYS) for (const p of new Set(ups(j))) KIDS[p].push(j);
  // 一欄一欄往右：大致照先後，底子一定在左邊。每一欄放得下差不多多的格子
  const EDGE = (() => {
    const y = T.KEYS.map((k) => T.NODES[k].year).sort((a, b) => a - b),
      o = [];
    for (let i = 13; i < y.length; i += 13) if (y[i] > (o.at(-1) ?? -9e9)) o.push(y[i]);
    return o;
  })();
  // ks：要排哪幾格。short：只看一條路的時候，照疊了幾層排，比較短
  function layout(ks, short) {
    const S = new Set(ks),
      COL = {},
      ROW = {},
      LH = [];
    for (const k of T.KEYS) {
      if (!S.has(k)) continue;
      let c = short ? 0 : EDGE.findIndex((y) => T.NODES[k].year < y);
      if (c < 0) c = EDGE.length;
      for (const p of ups(k)) if (S.has(p)) c = Math.max(c, COL[p] + 1);
      COL[k] = c;
    }
    let top = 0;
    T.LANES.forEach((n, l) => {
      const used = {};
      let h = 0;
      for (const k of ks)
        if (T.NODES[k].lane === l) {
          const r = (used[COL[k]] = (used[COL[k]] ?? -1) + 1);
          ROW[k] = [top + r, LH.length];
          h = Math.max(h, r + 1);
        }
      if (h) LH.push([n, top, h, l]), (top += h);
    });
    const W = X0 + (Math.max(...Object.values(COL)) + 1) * CW + 10;
    return { COL, ROW, LH, W, H: top * RH + LH.length * 14 + 10, x: (k) => X0 + 6 + COL[k] * CW, y: (k) => 8 + ROW[k][0] * RH + ROW[k][1] * 14, has: (k) => S.has(k) };
  }
  const el = (t, c, s) => {
      const e = document.createElement(t);
      if (c) e.className = c;
      if (s !== undefined) e.textContent = s;
      return e;
    },
    NS = 'http://www.w3.org/2000/svg',
    // 通往這一格的路：底子、底子的底子……有好幾條路的，每一條都算
    roots = (k) => {
      const o = new Set(),
        go = (a) => ups(a).forEach((p) => o.has(p) || (o.add(p), go(p)));
      go(k);
      return o;
    };
  /* box：放在哪裡；o.pick(k)：點了一格 */
  function mount(box, o) {
    const sc = el('div', 'tsc'),
      in_ = el('div', 'tin'),
      sv = document.createElementNS(NS, 'svg'),
      B = {},
      wire = [],
      lanes = [];
    let L = null,
      sel = null,
      only = null;
    sv.setAttribute('aria-hidden', 'true');
    in_.append(sv);
    for (const k of T.KEYS) {
      const N = T.NODES[k];
      for (const p of new Set(ups(k))) {
        const e = document.createElementNS(NS, 'path');
        e.setAttribute('class', N.mode === p && !N.need.flat().includes(p) ? 'w m' : N.need.some((q) => q.length > 1 && q.includes(p)) ? 'w a' : 'w');
        sv.append(e);
        wire.push([p, k, e]);
      }
      const b = el('button', 'tn');
      b.type = 'button';
      b.dataset.k = k;
      b.append(el('b', '', name(k)), el('i'));
      b.onclick = () => o.pick(k);
      in_.append(b);
      B[k] = b;
    }
    sc.append(in_);
    box.append(sc);
    const place = () => {
      L = only ? layout(T.KEYS.filter((k) => only.has(k)), true) : layout(T.KEYS, false);
      in_.style.cssText = `width:${L.W}px;height:${L.H}px`;
      sv.setAttribute('width', L.W);
      sv.setAttribute('height', L.H);
      for (const d of lanes.splice(0)) d.remove();
      L.LH.forEach(([n, a, h], i) => {
        const d = el('div', 'tln');
        d.style.cssText = `top:${8 + a * RH + i * 14 - 5}px;height:${h * RH - 4}px;width:${L.W}px`;
        d.append(el('b', '', h > 1 ? n : n.split('與')[0]));
        sv.after(d);
        lanes.push(d);
      });
      for (const k of T.KEYS) {
        B[k].hidden = !L.has(k);
        if (L.has(k)) B[k].style.cssText = `left:${L.x(k)}px;top:${L.y(k)}px;width:${NW}px;height:${NH}px`;
      }
      for (const [p, k, e] of wire) {
        const on = L.has(p) && L.has(k);
        e.style.display = on ? '' : 'none';
        if (!on) continue;
        const x1 = L.x(p) + NW,
          y1 = L.y(p) + NH / 2,
          x2 = L.x(k),
          y2 = L.y(k) + NH / 2,
          m = Math.max(14, Math.min(46, (x2 - x1) / 2));
        e.setAttribute('d', `M${x1} ${y1}C${x1 + m} ${y1} ${x2 - m} ${y2} ${x2} ${y2}`);
      }
    };
    const mark = () => {
      const up = sel ? roots(sel) : new Set(),
        dn = new Set(sel ? KIDS[sel] : []);
      in_.classList.toggle('pk', !!sel && !only);
      for (const k of T.KEYS) {
        B[k].setAttribute('aria-pressed', k === sel);
        B[k].classList.toggle('up', !only && up.has(k));
        B[k].classList.toggle('dn', dn.has(k));
      }
      for (const [p, k, e] of wire) {
        const on = sel && ((up.has(p) && (up.has(k) || k === sel)) || p === sel);
        e.classList.toggle('on', !!on && !only);
        if (on) sv.append(e);
      }
    };
    place();
    return {
      el: sc,
      // f(k) → [狀態 0..7, 底下那行小字, 唸給看不到的人聽的話, 熟不熟 0..2]
      paint(f) {
        for (const k of T.KEYS) {
          const [s, t, a, g = 0] = f(k),
            b = B[k];
          if (b._s !== s) (b._s = s), (b.dataset.s = s);
          if (b._g !== g) (b._g = g), (b.dataset.g = g);
          if (b._t !== t) (b._t = t), (b.lastChild.textContent = t);
          b.setAttribute('aria-label', a);
        }
      },
      select(k) {
        sel = k;
        mark();
      },
      // 只看通往這一格的路；null 是整棵樹
      path(k) {
        only = k ? new Set([...roots(k), k]) : null;
        place();
        mark();
        return only ? only.size - 1 : T.KEYS.length;
      },
      pathed: () => !!only,
      show(k, smooth) {
        if (!L.has(k)) return;
        sc.scrollTo({ left: Math.max(0, L.x(k) - sc.clientWidth * 0.42), top: Math.max(0, L.y(k) - sc.clientHeight * 0.3), behavior: smooth ? 'smooth' : 'auto' });
      },
      // 跳到某一類：停在 y 年附近
      lane(l, k, smooth) {
        const h = L.LH.find((v) => v[3] === l);
        if (h) sc.scrollTo({ left: Math.max(0, k && L.has(k) ? L.x(k) - sc.clientWidth * 0.42 : sc.scrollLeft), top: Math.max(0, 8 + h[1] * RH + L.LH.indexOf(h) * 14 - 12), behavior: smooth ? 'smooth' : 'auto' });
      },
      size: () => [L.W, L.H],
      at: (k) => [L.x(k), L.y(k)],
      at_: (k) => L.has(k),
    };
  }
  window.TechTree = { mount, name, ups, roots, layout, KIDS };
})();
