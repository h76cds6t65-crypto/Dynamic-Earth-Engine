/* 字形引擎。
   方字的前四代用考古字形的輪廓（ancient.json，逐字有著錄號或器名），楷書以後用字型；
   沒有古文字字形的字，用現代筆順骨架代替，並標成代替。
   其餘文字都是文字包（packs/*.json），包含使用者自己做的，全部走同一條畫法。 */
window.Glyph = (() => {
  const K = {};
  let S = null,
    AN = null,
    YR = 1800;
  // 方字各代的真實名稱；別種文字用 STAGE 的通稱
  const HAN = [
    ['口傳', '沒有文字，靠人記'],
    ['甲骨文', '刀刻在龜甲獸骨上，筆畫直而尖'],
    ['金文', '鑄在銅器上，筆畫粗而圓'],
    ['小篆', '線條等粗，字形修長'],
    ['隸書', '寫在竹簡、帛和碑上，字形變扁'],
    ['楷書', '紙上毛筆，一筆一筆分開'],
    ['刻本宋體', '雕版和活字，橫細直粗'],
    ['鉛字黑體', '機器排版，筆畫一樣粗'],
    ['點陣字', '螢幕上的點陣'],
    ['光字', '直接投在空中的單線'],
  ];
  const BY = [-1150, -980, -880, -800, -600, -330],
    CY = [-215, -100, 15, 120, 270, 350],
    KN = { o: '甲骨文', b: '金文', s: '小篆', c: '隸書' };
  const near = (L, y) => L.reduce((a, b) => (Math.abs((b.y ?? b) - y) < Math.abs((a.y ?? a) - y) ? b : a));
  // 某個字在某一代、某一年用哪個考古字形。那一代沒見過這個字，就往最近的一代借
  function pick(c, st, y = YR) {
    const e = AN && AN[c];
    if (!e || st < 1 || st > 4) return null;
    const w = 'obsc'[st - 1];
    for (const k of { 1: 'obs', 2: 'bos', 3: 'scb', 4: 'csb' }[st]) {
      const g = e[k];
      if (!g) continue;
      const v = Array.isArray(g) ? (st === 1 ? g[0] : near(g, y)) : g;
      return { g: v, k, miss: k !== w };
    }
    return null;
  }
  // 逐字說明出處
  function origin(c, st, y = YR) {
    if (st < 1 || st > 4) return '';
    const p_ = pick(c, st, y);
    if (!p_) return '古文字未收，用楷書筆順代替';
    return (p_.miss ? `未見${KN['obsc'[st - 1]]}，借${KN[p_.k]}：` : '') + p_.g.s;
  }
  const STAGE = [
    ['口傳', '沒有文字，靠人記'],
    ['刻文', '刀刻在骨、陶上，筆畫直而尖'],
    ['鑄文', '鑄在銅器上，筆畫粗而圓'],
    ['長筆', '寫在竹簡和絹上，線條等粗'],
    ['扁筆', '官府抄寫用，橫畫帶波'],
    ['正寫', '紙上毛筆，一筆一筆分開'],
    ['版刻', '雕版和活字，橫細直粗'],
    ['鉛字', '機器排版，筆畫一樣粗'],
    ['點字', '螢幕上的點陣'],
    ['光字', '直接投在空中的單線'],
  ];
  const FAM = [
    ['方字', '一字一音一義，可借給別的話用'],
    ['藤書', '圓筆字母，寫在葉片上才不會裂'],
    ['鞍文', '直行連寫，一根脊線到底'],
    ['砂文', '由右往左連寫，靠點分辨'],
    ['雪頂文', '字母掛在一道橫線下'],
    ['環字', '拆成聲母、韻母再拼成方塊'],
  ];
  const h1 = (n) => {
    const v = Math.sin(n * 91.345 + 7.13) * 47453.17;
    return v - Math.floor(v);
  };
  const pts = (a) => {
    const o = [];
    for (let i = 0; i < a.length; i += 2) o.push([a[i], a[i + 1]]);
    return o;
  };
  // 折線化簡
  const rdp = (p, e) => {
    if (p.length < 3) return p;
    const [a, b] = [p[0], p.at(-1)],
      L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    let m = 0,
      k = 0;
    for (let i = 1; i < p.length - 1; i++) {
      // 頭尾相接的圈，改量離起點多遠，才不會縮成一個點
      const d = a[0] === b[0] && a[1] === b[1] ? Math.hypot(p[i][0] - a[0], p[i][1] - a[1]) : Math.abs((b[0] - a[0]) * (a[1] - p[i][1]) - (a[0] - p[i][0]) * (b[1] - a[1])) / L;
      if (d > m) {
        m = d;
        k = i;
      }
    }
    return m > e ? [...rdp(p.slice(0, k + 1), e).slice(0, -1), ...rdp(p.slice(k), e)] : [a, b];
  };
  const chai = (p, n) => {
    while (n--) {
      if (p.length < 3) return p;
      const o = [p[0]];
      for (let i = 0; i < p.length - 1; i++) {
        const [a, b] = [p[i], p[i + 1]];
        if (i) o.push([a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25]);
        if (i < p.length - 2) o.push([a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75]);
      }
      o.push(p.at(-1));
      p = o;
    }
    return p;
  };
  const dens = (p, st = 3) => {
    const o = [];
    for (let i = 0; i < p.length - 1; i++) {
      const [a, b] = [p[i], p[i + 1]],
        n = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / st));
      for (let j = 0; j < n; j++) o.push([a[0] + ((b[0] - a[0]) * j) / n, a[1] + ((b[1] - a[1]) * j) / n]);
    }
    o.push(p.at(-1));
    return o;
  };
  // 近水平、近垂直的線拉正
  const snap = (p, t = 0.22) => {
    const o = p.map((q) => [...q]);
    for (let i = 0; i < o.length - 1; i++) {
      const dx = Math.abs(o[i + 1][0] - o[i][0]),
        dy = Math.abs(o[i + 1][1] - o[i][1]);
      if (dy < dx * t) o[i][1] = o[i + 1][1] = (o[i][1] + o[i + 1][1]) / 2;
      else if (dx < dy * t) o[i][0] = o[i + 1][0] = (o[i][0] + o[i + 1][0]) / 2;
    }
    return o;
  };
  // 有粗細變化的筆畫
  function ink(P, p, wf) {
    p = dens(p, 2.4);
    const n = p.length,
      L = [],
      R = [];
    let len = 0;
    const l = [0];
    for (let i = 1; i < n; i++) l.push((len += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])));
    for (let i = 0; i < n; i++) {
      const a = p[Math.max(0, i - 1)],
        b = p[Math.min(n - 1, i + 1)],
        dx = b[0] - a[0],
        dy = b[1] - a[1],
        d = Math.hypot(dx, dy) || 1,
        w = wf(len ? l[i] / len : 0, Math.atan2(dy, dx), len) / 2;
      L.push([p[i][0] - (dy / d) * w, p[i][1] + (dx / d) * w]);
      R.push([p[i][0] + (dy / d) * w, p[i][1] - (dx / d) * w]);
    }
    [...L, ...R.reverse()].forEach((q, i) => (i ? P.lineTo(q[0], q[1]) : P.moveTo(q[0], q[1])));
    P.closePath();
  }
  const len_ = (p) => p.reduce((s, q, i) => (i ? s + Math.hypot(q[0] - p[i - 1][0], q[1] - p[i - 1][1]) : 0), 0);
  // 每種寫法：回傳 {fill:Path2D, line:Path2D, lw}，座標是 100 單位的方格
  function form(sk, st, seed, own) {
    const F = new Path2D(),
      Q = new Path2D();
    let lw = 0;
    const mv = (p) => p.forEach((q, i) => (i ? Q.lineTo(q[0], q[1]) : Q.moveTo(q[0], q[1])));
    const S_ = sk.map(pts),
      dn = own ? 1 : Math.min(1, Math.max(0.6, 1.16 - sk.length * 0.034)); // 筆畫多的字收細，才不會糊成一團
    if (st === 1) {
      S_.forEach((p, i) => {
        const q = rdp(p, 9),
          r = (h1(seed + i * 3.7) - 0.5) * 0.09,
          c = [(q[0][0] + q.at(-1)[0]) / 2, (q[0][1] + q.at(-1)[1]) / 2],
          t = q.map(([x, y]) => [50 + (c[0] + (x - c[0]) * Math.cos(r) - (y - c[1]) * Math.sin(r) - 50) * 0.84, c[1] + (x - c[0]) * Math.sin(r) + (y - c[1]) * Math.cos(r)]);
        for (let j = 0; j < t.length - 1; j++) {
          const [a, b] = [t[j], t[j + 1]],
            d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1,
            e = 4 / d;
          ink(F, [[a[0] - (b[0] - a[0]) * e, a[1] - (b[1] - a[1]) * e], [b[0] + (b[0] - a[0]) * e, b[1] + (b[1] - a[1]) * e]], (u) => 1.4 + 6.4 * Math.sin(Math.PI * Math.min(1, u * 0.9 + 0.05)) ** 0.7);
        }
      });
    } else if (st === 2) {
      S_.forEach((p, i) => ink(F, chai(rdp(p, 5), 3), (u) => (len_(p) < 24 ? 14 : 11) * dn * (0.62 + 0.52 * Math.sin(Math.PI * (0.18 + u * 0.74))) + h1(seed + i) * 1.6));
      lw = 2.4;
      S_.forEach((p) => mv(chai(rdp(p, 5), 3)));
    } else if (st === 3) {
      lw = 6.6;
      S_.forEach((p) => {
        let q = snap(rdp(p, 5), 0.3);
        q = chai(q, 3).map(([x, y]) => [50 + (x - 50) * 0.84, 48 + (y - 48) * 1.12]);
        mv(q);
      });
    } else if (st === 4) {
      const Z = S_.map((p) => snap(rdp(p, 5), 0.3));
      let tail = -1,
        bl = 0;
      Z.forEach((p, i) => {
        const a = p[0],
          b = p.at(-1),
          d = b[0] - a[0];
        if (d > bl && d > 34 && p.length < 4) {
          bl = d;
          tail = i;
        }
      });
      Z.forEach((p, i) => {
        const q = chai(p, 2).map(([x, y]) => [50 + (x - 50) * 1.12, 52 + (y - 52) * 0.8]);
        if (i === tail) {
          const e = q.at(-1),
            d = dens(q, 6);
          const m = d.map(([x, y], j) => {
            const u = j / (d.length - 1);
            return [x, y + 3.4 * Math.sin(u * Math.PI * 1.25) - (u > 0.78 ? (u - 0.78) * 30 : 0)];
          });
          m.push([e[0] + 7, e[1] - 9]);
          ink(F, m, (u) => (u < 0.1 ? 6.4 + u * 24 : u < 0.68 ? 8.2 * dn : u < 0.88 ? 8.2 * dn + (u - 0.68) * 32 : 14.6 * (1 - (u - 0.88) / 0.12)));
        } else ink(F, q, (u) => (7.8 + 1.4 * Math.cos(u * Math.PI * 2)) * dn);
      });
      lw = 1.6;
      Z.forEach((p, i) => i !== tail && mv(chai(p, 2).map(([x, y]) => [50 + (x - 50) * 1.12, 52 + (y - 52) * 0.8])));
    } else if (st === 5) {
      S_.forEach((p) => ink(F, own ? chai(p, 2) : p, (u, a) => (u < 0.12 ? 6 + u * 46 : u > 0.8 ? 10 * (1 - (u - 0.8) / 0.22) + 1 : 8 + 3 * Math.cos(u * 6)) * (0.8 + 0.34 * Math.abs(Math.sin(a)))));
    } else if (st === 6) {
      S_.forEach((p) => ink(F, own ? chai(p, 2) : p, (u, a) => 3 + 9.6 * Math.abs(Math.sin(a)) ** 1.2 + (u > 0.9 && Math.abs(Math.sin(a)) < 0.4 ? 6 : 0)));
      lw = 1;
    } else if (st === 7) {
      lw = 10.5;
      S_.forEach((p) => mv(own ? chai(p, 2) : snap(rdp(p, 4))));
    } else {
      lw = st === 9 ? 4.4 : 9;
      S_.forEach((p) => {
        const q = own ? chai(p, 2) : chai(snap(rdp(p, 4), 0.3), 2);
        mv(q);
        if (st === 9)
          for (const e of [q[0], q.at(-1)]) {
            F.moveTo(e[0] + 3.5, e[1]);
            F.arc(e[0], e[1], 3.5, 0, 7);
          }
      });
    }
    return { F, Q, lw, cap: st === 7 ? 'square' : 'round' };
  }
  const FONT = { 5: '"LXGW WenKai TC","Kaiti TC","BiauKai",serif', 6: '"Noto Serif TC","Songti TC","PMingLiU",serif', 7: '"Noto Sans TC","PingFang TC",sans-serif', 8: '"Noto Sans TC","PingFang TC",sans-serif' };
  const FC = new Map();
  const formOf = (key, sk, st, own) => {
    const k = key + st;
    let f = FC.get(k);
    if (!f) FC.set(k, (f = form(sk, st, [...key].reduce((s, c) => s + c.codePointAt(0), 0) % 997, own)));
    return f;
  };
  // 點陣：先畫在小格子上，再放大成方點
  const PX = new Map();
  function pixel(c, draw) {
    let g = PX.get(c);
    if (g) return g;
    const n = 19,
      v = document.createElement('canvas');
    v.width = v.height = n * 4;
    const x = v.getContext('2d', { willReadFrequently: true });
    x.scale(4, 4);
    draw(x, n);
    const d = x.getImageData(0, 0, n * 4, n * 4).data;
    g = [];
    for (let j = 0; j < n; j++)
      for (let i = 0; i < n; i++) {
        let s = 0;
        for (let b = 0; b < 4; b++) for (let a = 0; a < 4; a++) s += d[((j * 4 + b) * n * 4 + i * 4 + a) * 4 + 3];
        if (s > 255 * 16 * 0.42) g.push(i, j);
      }
    PX.set(c, g);
    return g;
  }
  // 畫一個方字，中心在 x,y
  function one(C, c, x, y, sz, st, o) {
    const has = S && S[c],
      old = pick(c, st, o.y);
    C.save();
    C.translate(x, y);
    if (old) relic(C, old.g, sz, o);
    else if (st === 0) {
      C.font = `400 ${sz * 0.82}px ${FONT[7]}`;
      C.textAlign = 'center';
      C.textBaseline = 'middle';
      if (o.hc) {
        C.strokeStyle = o.hc;
        C.lineWidth = o.halo;
        C.lineJoin = 'round';
        C.strokeText(c, 0, 0);
      }
      C.fillStyle = o.c;
      C.globalAlpha *= 0.78;
      C.fillText(c, 0, 0);
    } else if (st === 8) {
      const g = pixel(c, (q, n) => {
          q.font = `500 ${n * 0.96}px ${FONT[8]}`;
          q.textAlign = 'center';
          q.textBaseline = 'middle';
          q.fillText(c, n / 2, n * 0.54);
        }),
        k = sz / 19;
      const p = new Path2D();
      for (let i = 0; i < g.length; i += 2) p.rect((g[i] - 9.5) * k, (g[i + 1] - 9.5) * k, k * 0.94, k * 0.94);
      if (o.hc) {
        C.strokeStyle = o.hc;
        C.lineWidth = o.halo;
        C.lineJoin = 'round';
        C.stroke(p);
      }
      C.fillStyle = o.c;
      C.fill(p);
    } else if ((st > 4 && st < 8) || !has) {
      const f = st < 5 || st === 9 ? FONT[5] : FONT[st];
      C.font = `${st === 7 ? 700 : 700} ${sz}px ${f}`;
      C.textAlign = 'center';
      C.textBaseline = 'middle';
      if (o.hc) {
        C.strokeStyle = o.hc;
        C.lineWidth = o.halo;
        C.lineJoin = 'round';
        C.strokeText(c, 0, 0);
      }
      C.fillStyle = o.c;
      C.fillText(c, 0, 0);
    } else shape(C, formOf(c, has, st), sz, o, st);
    C.restore();
  }
  // 考古字形：輪廓直接填色
  function relic(C, g, sz, o) {
    if (!g.P) {
      g.P = new Path2D();
      for (const q of g.p) {
        g.P.moveTo(q[0], q[1]);
        for (let i = 2; i < q.length; i += 2) g.P.lineTo(q[i], q[i + 1]);
        g.P.closePath();
      }
    }
    const k = (sz * 1.04) / 200;
    C.scale(k, k);
    C.translate(-100, -99);
    C.lineJoin = 'round';
    if (o.hc) {
      C.strokeStyle = o.hc;
      C.lineWidth = o.halo / k;
      C.stroke(g.P);
    }
    C.fillStyle = C.strokeStyle = o.c;
    C.fill(g.P, 'evenodd');
    if (sz < 34) {
      C.lineWidth = (0.75 - sz * 0.016) / k;
      C.stroke(g.P);
    }
  }
  function shape(C, f, sz, o, st) {
    const k = (sz * 1.02) / 100;
    C.scale(k, k);
    C.translate(-50, -48);
    C.lineJoin = 'round';
    C.lineCap = 'round';
    if (o.hc) {
      C.strokeStyle = o.hc;
      C.lineWidth = f.lw + (o.halo / k) * 1;
      C.stroke(f.Q);
      if (st !== 3 && st !== 7) {
        C.lineWidth = o.halo / k;
        C.stroke(f.F);
      }
    }
    C.fillStyle = C.strokeStyle = o.c;
    C.fill(f.F);
    if (f.lw) {
      C.lineCap = f.cap;
      C.lineWidth = Math.max(f.lw, (st === 9 ? 1.1 : 0.9) / k);
      C.stroke(f.Q);
    } else if (sz < 20) {
      C.lineWidth = 0.35 / k;
      C.stroke(f.F);
    }
  }
  /* ---------- 文字包：自創文字都走這一條 ----------
     包裡只有符號的筆畫。怎麼拼、缺了怎麼辦、多複雜，由 rules.js 決定；工具換了長什麼樣，由上面的 form() 決定。 */
  const PK = [],
    NEED = [...'ptkbdgmnŋslrhwyaiueo'],
    LAY = { spine: 0.8, join: 0.66, bar: 0.74, round: 0.92, plain: 0.94 },
    // 借來的符號加的記號
    MARK = [[], [[50, -8, 56, 0]], [[38, -8, 44, 0], [58, -8, 64, 0]], [[34, -4, 66, -4]], [[50, -10, 58, -4, 50, 2, 42, -4, 50, -10]], [[36, -8, 50, 0, 64, -8]], [[36, 0, 50, -9, 64, 0]]],
    VOID = [[22, 22, 78, 22, 78, 78, 22, 78, 22, 22]];
  const at_ = (g, x, y, kx, ky = kx) => g.map((p) => p.map((v, i) => (i % 2 ? y + v * ky : x + v * kx)));
  // 新造的字：頭一百多年磨掉多餘的筆畫，之後不再變簡單
  function signsOf(p) {
    if (p.born === undefined || p.born === null) return p.signs;
    const b = Math.floor(Math.min(Rules.P.PRESS, Math.max(0, YR - p.born)) / 34) * 34;
    return ((p.cx ??= {})[b] ??= Rules.compress(p.signs, b));
  }
  const parse = (w) =>
    w.split(';').map((x) => {
      const [l, r = '', c = ''] = x.split('|');
      return [l, Rules.segs(r), c];
    });
  const tokens = (w, fam, st = 5) => Rules.encode(PK[fam], PK[fam].unit === 'word' ? parse(w) : [['', Rules.segs(w), '']], NEED, st);
  function glyphOf(p, S, [k, m, v, sem, small]) {
    let g = k ? (k[0] === '@' ? k.split(/(?=\+)/).flatMap((x) => S[x] || []) : S[k]) || VOID : VOID;
    g = [...g, ...MARK[Math.min(m, MARK.length - 1)]];
    if (v === '-') g = [...g, [58, 88, 74, 100]];
    else if (v) g = [...g, ...(S['+' + v] || at_(S[v] || [], 66, 2, 0.34))];
    if (sem) g = [...at_(S[sem], 0, 6, 0.44, 0.88), ...at_(g, 44, 4, 0.56, 0.92)];
    return small ? at_(g, 30, 36, 0.62) : g;
  }
  // 一個詞的骨架與寬高（單位：字高 = 1）
  const WC = new Map(),
    OF = new Map();
  function word(w, fam, st = 5) {
    const p = PK[fam],
      S = signsOf(p),
      e = p.unit === 'word' ? (st < Rules.P.COMPOUND ? 1 : 2) : 0,
      k = [fam, w, e, p.born === undefined ? '' : Object.keys(p.cx || {}).length + '/' + Math.max(-1, Math.min(170, YR - p.born))].join('~');
    let r = WC.get(k);
    if (r) return r;
    const T = tokens(w, fam, st),
      G = [];
    let W = 1,
      H = 1;
    if (p.layout === 'block' || (p.unit === 'feature' && !p.layout)) {
      // 拼方塊：聲母在左上，韻母包在旁邊，收音在底下
      const B = [];
      const isv = (t) => t && t[0] && t[0][0] !== '@' && Rules.isV(t[0]);
      for (let i = 0; i < T.length; ) {
        const b = {};
        if (!isv(T[i])) b.a = T[i++];
        if (isv(T[i])) b.v = T[i++];
        if (b.v && T[i] && !isv(T[i]) && !isv(T[i + 1])) b.z = T[i++];
        B.push(b);
      }
      B.forEach(({ a, v, z }, i) => {
        const round = v && 'ou'.includes(v[0]),
          h = z ? 0.58 : 0.96,
          g = [];
        if (a) g.push(...at_(glyphOf(p, S, a), round || !v ? 26 : 2, 4, 0.5, v ? 0.5 * (z ? 0.8 : 1.25) : 0.8));
        if (v) g.push(...at_(glyphOf(p, S, v), 0, 2, 1, h));
        if (z) g.push(...at_(glyphOf(p, S, z), 27, 62, 0.46, 0.38));
        G.push([g, i * 1.08, 0]);
      });
      W = Math.max(1, B.length) * 1.08;
    } else {
      const n = T.length,
        u = LAY[p.layout] || LAY.plain;
      T.forEach((t, i) => {
        const g = glyphOf(p, S, t);
        if (p.dir === 'ttb') G.push(p.layout === 'spine' ? [g, 0, i * 0.62, 0.8, 0.62] : [g, 0, i * 0.98]);
        else if (p.dir === 'rtl') G.push([g, (n - 1 - i) * u, 0, p.layout === 'join' ? u : 1, 1]);
        else G.push([g, i * u, 0, p.layout === 'bar' ? 0.76 : p.layout === 'round' ? 0.92 : 1, 1]);
      });
      if (p.dir === 'ttb') {
        W = p.layout === 'spine' ? 0.8 : 1;
        H = Math.max(1, n) * (p.layout === 'spine' ? 0.62 : 0.98);
      } else W = Math.max(1, n) * u;
    }
    r = { sk: G, W, H, k };
    if (WC.size > 4000) {
      WC.clear();
      OF.clear();
    }
    WC.set(k, r);
    return r;
  }
  function script(C, w, fam, x, y, sz, st, o) {
    st = Math.max(1, st);
    const r = word(w, fam, st);
    C.save();
    C.translate(x - (r.W * sz) / 2, y - (r.H * sz) / 2);
    r.sk.forEach(([g, gx, gy, sx = 1, sy = 1], i) => {
      const k = r.k + i + '|' + st;
      let f = OF.get(k);
      if (!f) {
        const a = g.map((p) => p.map((v, j) => (j % 2 ? v * sy : v * sx)));
        OF.set(k, (f = form(a, st === 8 ? 7 : st, i * 13 + fam, true)));
      }
      C.save();
      C.translate((gx + 0.5) * sz, (gy + 0.48) * sz);
      shape(C, f, sz * 0.98, o, st === 8 ? 7 : st);
      C.restore();
    });
    C.restore();
  }
  return {
    STAGE,
    FAM,
    HAN,
    nm: (fam, st) => (fam ? STAGE : HAN)[st],
    load: (d) => (S = d),
    relics: (d) => (AN = d),
    pick,
    origin,
    at: (y) => (YR = y),
    // 快取用的代號：同一代裡換了時期，標籤要重畫
    vk: (st, y = YR) => (st === 2 ? near(BY, y) : st === 4 ? near(CY, y) : 0),
    ready: () => !!S,
    text(C, s, x, y, sz, st, o = {}) {
      o = { c: '#1c1a16', ...o };
      const a = [...s],
        gap = sz * (o.gap || (st === 4 ? 1.12 : st === 3 ? 0.9 : 1.02));
      if (o.hc) a.forEach((c, i) => one(C, c, x + (i - (a.length - 1) / 2) * gap, y, sz, st, { ...o, c: o.hc }));
      a.forEach((c, i) => one(C, c, x + (i - (a.length - 1) / 2) * gap, y, sz, st, { ...o, hc: null }));
    },
    script,
    tokens,
    pack: (f) => PK[f],
    // 第 1 到 5 號是示範文字，6 號留給使用者自己的
    packs(L) {
      L.forEach((p, i) => {
        PK[i + 1] = p;
        FAM[i + 1] = [p.name, p.note || ''];
      });
    },
    mine(p) {
      PK[6] = p && { ...p, cx: {} };
      FAM[6] = p ? [p.name, p.note || ''] : undefined;
      WC.clear();
      OF.clear();
    },
    size: (w, fam) => {
      const r = word(w, fam);
      return [r.W, r.H];
    },
  };
})();
