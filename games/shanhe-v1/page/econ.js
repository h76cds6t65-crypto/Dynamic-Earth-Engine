/* 「從換東西，到部落聯盟」和「征服和移民，也會換掉口語」兩段的互動。資料由 app.js 提供 */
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
    yn = (y) => (y < 0 ? `前 ${-y} 年` : `公元 ${y} 年`);
  /* ---- 改口的規則。和 tongue_rules_candidate.py 逐步相同，全用整數 ---- */
  const isq = (v) => {
      if (v < 2n) return v;
      let x = BigInt(Math.floor(Math.sqrt(Number(v))));
      while (x * x > v) x--;
      while ((x + 1n) * (x + 1n) <= v) x++;
      return x;
    },
    E9 = 10n ** 9n,
    memo = new Map(),
    root16 = (x, k) => {
      const key = x * 16 + k;
      if (memo.has(key)) return memo.get(key);
      let v = BigInt(Math.max(0, Math.min(1000, x))) * 10n ** 15n,
        o = E9;
      for (let i = 0; i < 4; i++) {
        v = isq(v) * E9;
        if ((k >> (3 - i)) & 1) o = (o * (v / E9)) / E9;
      }
      const r = Number(o / 10n ** 6n);
      memo.set(key, r);
      return r;
    },
    fl = Math.floor,
    lure = (x, s) => fl((fl((x * root16(x, 5)) / 1000) * s) / 1000),
    use = (P, a) =>
      P.EVEN + fl((P.COURT * Math.min(P.RAMP, Math.max(0, a.court || 0))) / P.RAMP) + fl((P.REACH * (a.reach || 0)) / 1000) + fl((P.TRADE * (a.trade || 0)) / 1000) + (a.book ? P.BOOK : 0) + fl((P.CLASS * (a.school || 0)) / 1000),
    status = (a, b) => fl((1000 * a) / Math.max(1, a + b)),
    tide = (P, x, s, school = 0, akin = false) => {
      if (x === 0 || x === 1000) return x;
      let r = P.RATE + fl((P.SCHOOLED * school) / 1000);
      if (akin) r = fl((r * P.AKIN) / 1000);
      const g = fl(((1000 - x) * lure(x, s)) / 1000),
        l = fl((x * lure(1000 - x, 1000 - s)) / 1000);
      return Math.max(0, Math.min(1000, x + fl(((g - l) * r) / 1000)));
    },
    tip = (s) => {
      let a = 0,
        b = 1000;
      while (b - a > 1) {
        const x = (a + b) >> 1;
        (1000 - x) * lure(x, s) > x * lure(1000 - x, 1000 - s) ? (b = x) : (a = x);
      }
      return b;
    };
  window.Tongue = { root16, lure, use, status, tide, tip };
  function start() {
    const M = window.__map,
      E = M.ek(),
      D = M.D,
      Y = M.years(),
      last = Y.findLastIndex((y) => y <= 2026);
    /* ---- 兩個地方的錢 ---- */
    const at = (y) => Y.findLastIndex((v) => v <= y),
      q0 = at(-410),
      byM = new Map();
    // 挑前 410 年用不同錢的地方，人多的優先
    [...D.P.keys()]
      .sort((a, b) => (D.P[b].p || 0) - (D.P[a].p || 0))
      .forEach((c) => {
        const m = M.monE(c, Y[q0]);
        if (m && !byM.has(m)) byM.set(m, c);
      });
    const pick = [...byM.values()].slice(0, 12),
      opt = (s, d) => {
        s.replaceChildren(...pick.map((c) => el('option', { value: c, text: `${D.P[c].n}（前 410 年用${M.monN(M.monE(c, Y[q0]), Y[q0])}）` })));
        s.value = pick[d];
      };
    opt($('#exa'), 0);
    opt($('#exb'), Math.min(2, pick.length - 1));
    const R = $('#exq');
    R.min = at(-2000);
    R.max = last;
    R.value = q0;
    function money() {
      const q = +R.value,
        y = Y[q],
        a = +$('#exa').value,
        b = +$('#exb').value,
        S = { y, q, own: [] },
        m = [M.monE(a, y), M.monE(b, y)],
        one = (c, k) => {
          const w = M.monW(m[k], c, q),
            g = E.metal.filter(([x]) => M.worE(x, c, q) !== null && !M.madeE(x, c, y)),
            ag = M.worE('銀', c, q),
            t = m[k] ? el('b', {}, el('i', { class: 'sw', style: `background:${M.MNC[m[k][0]]}` }), `${D.P[c].n}：${M.monN(m[k], y)}`) : el('b', { text: `${D.P[c].n}：還沒有錢` });
          return el(
            'div',
            {},
            t,
            m[k] && w ? `一${M.monU(m[k], y)[0]}值 ${M.sg3(w)} 天工` : '東西換東西，每次現談',
            el('small', { text: g.length ? `這裡能當錢的金屬：${g.map(([x]) => ((r) => (!ag || x === '銀' ? x : r >= 0.5 ? `一兩${x}換 ${M.sg3(r)} 兩銀` : `一兩銀換 ${M.sg3(1 / r)} 兩${x}`))(M.worE(x, c, q) / ag)).join('，')}` : '這裡還沒有能當錢的金屬' }),
          );
        },
        r = m[0] && m[1] ? M.swapT(a, b, S) : null;
      $('#exy').textContent = yn(y);
      $('#exo').replaceChildren(el('p', { class: 'eq', text: r && a !== b ? r : a === b ? '同一個地方，不用換' : '有一邊還沒有錢，只能東西換東西' }), el('div', { class: 'two' }, one(a, 0), one(b, 1)));
    }
    for (const i of ['#exa', '#exb', '#exq']) $(i).oninput = money;
    money();
    /* ---- 聯盟 ---- */
    const L = E.lg
      .map((g, i) => ({ i, g, end: g.end ? g.end[0] : 3000, u: new Set(g.ev.map((e) => e[2])).size, k: new Set(g.ev.map((e) => E.cause[e[1]][0])).size }))
      .filter((v) => v.g.y < 1500)
      .sort((a, b) => b.k * 3 + b.u - a.k * 3 - a.u)
      .slice(0, 10)
      .sort((a, b) => a.g.y - b.g.y);
    $('#els').replaceChildren(...L.map((v) => el('option', { value: v.i, text: `${M.lgN(v.i)}，${yn(v.g.y)}到${v.end >= 3000 ? '現在' : yn(v.end)}` })));
    $('#els').value = L.slice().sort((a, b) => b.k - a.k)[0].i;
    function league() {
      const i = +$('#els').value,
        g = E.lg[i],
        out = new Set(['state', 'found', 'drift', 'revolt']),
        end = Math.min(2026, g.end ? g.end[0] : 2026),
        pts = [],
        ins = new Set();
      for (const [y, c, u] of g.ev) {
        if (y > end) break;
        const k = E.cause[c][0];
        if (out.has(k)) {
          if (k !== 'found' || !g.ev.some((e) => e[2] === u && e[0] > y)) ins.delete(u);
        } else ins.add(u);
        pts.length && pts.at(-1)[0] === y ? (pts.at(-1)[1] = ins.size) : pts.push([y, ins.size]);
      }
      pts.push([end, g.end && g.end[0] <= 2026 ? 0 : ins.size]);
      const W = Math.max(300, Math.min(760, $('#elc').clientWidth || 760)),
        H = 210,
        l = 34,
        r = 12,
        t = 14,
        b = 30,
        mx = Math.max(4, ...pts.map((p) => p[1])),
        x = (y) => l + ((y - g.y) / Math.max(1, end - g.y)) * (W - l - r),
        yy = (v) => H - b - (v / mx) * (H - t - b),
        s = sv('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': `${M.lgN(i)}有幾個部落，從${yn(g.y)}到${yn(end)}` });
      for (let v = 0; v <= mx; v += mx > 8 ? 4 : 2) {
        s.append(sv('path', { d: `M${l} ${yy(v)}H${W - r}`, stroke: 'var(--line)' }), sv('text', { x: l - 8, y: yy(v) + 4, 'text-anchor': 'end' }, v));
      }
      s.append(sv('path', { d: 'M' + pts.map(([y, v], j) => `${x(y).toFixed(1)} ${j ? yy(pts[j - 1][1]).toFixed(1) + 'L' + x(y).toFixed(1) + ' ' : ''}${yy(v).toFixed(1)}`).join('L'), fill: 'none', stroke: 'var(--a)', 'stroke-width': 2.4, 'stroke-linejoin': 'round' }));
      for (const f of [0, 0.5, 1]) s.append(sv('text', { x: x(g.y + (end - g.y) * f), y: H - 8, 'text-anchor': f ? (f < 1 ? 'middle' : 'end') : 'start' }, yn(Math.round((g.y + (end - g.y) * f) / 10) * 10)));
      s.append(sv('text', { x: l, y: 10, class: 'n' }, '部落數'));
      $('#elc').replaceChildren(s);
      const seen = new Set(),
        S = (y) => ({ y, q: Math.max(0, Y.findLastIndex((v) => v <= y)), own: [], lgv: null }),
        o = [];
      for (const e of g.ev) {
        const k = E.cause[e[1]][0],
          n = seen.has(k) ? 1 : 0;
        if (e[0] > 2026 || o.length > 8) continue;
        // 同一年打下好幾個，合成一筆
        const m = o.at(-1);
        if (m && m[0] === e[0] && m[1] === k && k === 'war') {
          m[3].push(E.uk[e[2]] + '部');
          m[2] = `${E.uk[E.ref[e[3]].by]}部兵力是對方的 ${M.tms(E.ref[e[3]].power)}，把${m[3].join('、')}打下來。`;
          continue;
        }
        if ((n && !['found', 'war'].includes(k)) || (k === 'war' && o.filter((v) => v[1] === 'war').length > 1)) continue;
        seen.add(k);
        o.push([e[0], k, M.whyG(e, i, { ...S(e[0]), own: D.P.map(() => 0) }), [E.uk[e[2]] + '部']]);
      }
      if (g.end && g.end[0] <= 2026) o.push([g.end[0], 'end', { feud: '談不攏，散了。', empty: '只剩一個部落，散了。', merge: '併進另一個聯盟。', war: '被另一個聯盟打下來。' }[E.cause[g.end[1]][0]]]);
      $('#ele').replaceChildren(...o.map(([y, , w]) => el('li', {}, el('b', { text: yn(y) }), el('span', { text: w }))));
    }
    $('#els').oninput = league;
    league();
    /* ---- 改口 ---- */
    const TP = M.cu().TP,
      CK = [
        ['court', '官府說這種話', 1],
        ['many', '國內大多數人說這種話', 0],
        ['trade', '做買賣的對方說這種話', 0],
        ['book', '這種話有文字，當地沒有', 0],
        ['school', '學校只教這種話', 0],
      ];
    $('#spk').replaceChildren(...CK.map(([k, t, v]) => el('label', {}, Object.assign(el('input', { type: 'checkbox', 'data-k': k }), { checked: !!v }), t)));
    function sim() {
      const on = Object.fromEntries([...$('#spk').querySelectorAll('input')].map((e) => [e.dataset.k, e.checked])),
        x0 = +$('#spx').value * 10,
        sc = on.school ? 800 : 0,
        a = use(TP, { court: on.court ? 120 : 0, reach: on.many ? 850 : x0, trade: on.trade ? 800 : x0, book: on.book, school: sc }),
        b = use(TP, { reach: on.many ? 150 : 1000 - x0, trade: on.trade ? 200 : 1000 - x0 }),
        s = status(a, b),
        v = [x0];
      for (let i = 0; i < 40; i++) v.push(tide(TP, v.at(-1), s, sc));
      const h = v.findIndex((z) => z > 500),
        g = v.findIndex((z) => z < 15);
      $('#spl').textContent = `搬來的人占 ${x0 / 10}%`;
      $('#spt').textContent =
        x0 > 500
          ? '一來就過半，這裡當下就改了口。'
          : h > 0
            ? `${h} 代以後過半，大約 ${h * 30} 年，當地改口。`
            : g > 0
              ? `${g} 代以後就融進去了，大約 ${g * 30} 年，搬來的人改說當地話。`
              : v.at(-1) > x0
                ? '四十代以後還沒過半，但越來越多人說。'
                : '四十代以後還有人說，但越來越少。';
      const W = Math.max(300, Math.min(760, $('#spc').clientWidth || 760)),
        H = 250,
        l = 48,
        r = 14,
        t = 14,
        bt = 32,
        X = (i) => l + (i / 40) * (W - l - r),
        Yy = (z) => H - bt - (z / 1000) * (H - t - bt),
        svg = sv('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': $('#spt').textContent });
      for (const z of [0, 500, 1000]) svg.append(sv('path', { d: `M${l} ${Yy(z)}H${W - r}`, stroke: 'var(--line)' }), sv('text', { x: l - 8, y: Yy(z) + 4, 'text-anchor': 'end' }, z / 10 + '%'));
      const tp = tip(s);
      if (tp > 12 && tp < 990) svg.append(sv('path', { d: `M${l} ${Yy(tp)}H${W - r}`, stroke: 'var(--b)', 'stroke-dasharray': '6 5', 'stroke-width': 1.6 }), sv('text', { x: W - r, y: Yy(tp) + (tp > 880 ? 16 : -6), 'text-anchor': 'end' }, `分水嶺：一開始要有 ${Math.round(tp / 10)}%`));
      svg.append(sv('path', { d: 'M' + v.map((z, i) => `${X(i).toFixed(1)} ${Yy(z).toFixed(1)}`).join('L'), fill: 'none', stroke: 'var(--a)', 'stroke-width': 2.6 }), sv('circle', { cx: X(0), cy: Yy(x0), r: 5, fill: 'var(--a)' }));
      for (const i of [0, 10, 20, 30, 40]) svg.append(sv('text', { x: X(i), y: H - 9, 'text-anchor': i ? (i < 40 ? 'middle' : 'end') : 'start' }, i ? `${i} 代` : '剛搬來'));
      $('#spc').replaceChildren(svg);
    }
    $('#spx').oninput = sim;
    $('#spk').oninput = sim;
    sim();
    const wd = () => $('#eco').clientWidth + $('#mvs').clientWidth;
    let rw = wd();
    addEventListener('resize', () => wd() !== rw && ((rw = wd()), league(), sim()));
    const go = (o) => {
      Object.assign(M.st, { mode: 'year', role: 0, sel: null, word: null, read: false, play: false, tech: null }, o);
      M.chips();
      M.sync();
      M.fly({ s: 4, u: 0.8, v: 0.34 });
      Shell.toMap();
    };
    $('#ecm').onclick = () => go({ lens: 'trade', ec: 'l', p: at(-500) });
    $('#spm').onclick = () => go({ lens: 'word', img: -10, p: at(1500) });
  }
  const w = () => (window.__map?.ek?.() && window.__map.years?.() && document.querySelector('#load').hidden ? start() : setTimeout(w, 400));
  w();
})();
