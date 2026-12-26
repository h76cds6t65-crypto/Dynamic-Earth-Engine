{
  const $ = (q) => document.querySelector(q),
    T16 = 2048 * 16,
    INK = '#13292d',
    SILK = '#efe5c8',
    CIN = '#c23b22',
    GOLD = '#e9bd3c';
  const FONT = '"LXGW WenKai TC","Kaiti TC","BiauKai",serif',
    NUM = '"Noto Sans TC","PingFang TC",sans-serif',
    IPA = '"Noto Sans","Noto Sans TC","PingFang TC",sans-serif';
  const RC = [
    '#a49b80',
    '#e0ae33',
    '#6a64a6',
    '#c14b32',
    '#259083',
    '#3d7cc0',
    '#86a544',
    '#d8813c',
    '#bb7fb0',
    '#4a9f60',
    '#96604c',
    '#5f8093',
    '#c58f66',
    '#7f95c4',
    '#a24e74',
    '#3f8f86',
    '#7a4a3a',
    '#a8862f',
    '#8f5a86',
    '#4f7a9a',
    '#b07a3a',
    '#2f6f8f',
  ];
  const reduce = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const NOW = 12,
    RAIN = 8,
    CREST = 16,
    PEAK = 2.0,
    BAND = 0.4,
    LIFT = 0.2;
  const wrap = $('#map'),
    gc = $('#gl'),
    oc = $('#ov');
  let X = oc.getContext('2d');
  let D,
    draw3,
    w = 0,
    h = 0,
    dpr = 1,
    dirty = true,
    anim = null,
    vis = true,
    t0 = 0,
    busy = 0;
  const cam = { s: 4, u: 0.806, v: 0.333, ox: 0, oy: 0 },
    st = {
      lens: 'realm',
      role: 0,
      at: 0,
      base: 0,
      word: null,
      img: null,
      ec: null,
      dz: 'n',
      tk: 'm',
      nd: null,
      t: NOW,
      levee: false,
      sel: null,
      step: 0,
      guide: false,
      play: false,
      mode: 'year',
      p: 43,
      speed: 1,
      tech: null,
      stop: false,
    };
  const ez = { role: 0, lev: 0, t: NOW, ev: 1, realm: 1, land: 0, water: 0, people: 0, trade: 0, alarm: 0, tech: 0, word: 0, road: 0, clim: 0 }; // 畫面用的緩動值，永遠追著 st 走
  const lerp = (a, b, t) => a + (b - a) * t,
    cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)),
    ss = (a, b, x) => {
      x = cl((x - a) / (b - a));
      return x * x * (3 - 2 * x);
    },
    TAU = Math.PI * 2;

  /* ---------- 尺度：整個宇宙只有一個倍率 W（世界一圈的像素數） ---------- */
  const SC = [
      [0, '星域', '哪些勢力'],
      [1, '鄰星', '誰離我最近'],
      [2, '太陽系', '天體和補給'],
      [3, '行星', '哪片大陸'],
      [4, '天下', '誰在管'],
      [5, '郡縣', '哪條河、哪條路'],
      [5.5, '鄉里', '哪座城、哪個村子'],
      [6, '田塊', '哪一塊地'],
    ],
    SMAX = 7;
  const KX = Math.cos((22 * Math.PI) / 180),
    KA = 0.0752,
    KB = 0.0378,
    TILT = 0.74;
  const EARTH = 40030; // 赤道一圈幾公里
  let VW = (3.4 / EARTH) * 2048; // 示範河谷在大地圖上有多寬
  const pad = () => (w < 700 ? 27 : 0);
  function knots() {
    const B = Math.min(w, h * 1.12) / 390,
      F = (Math.max(w + pad() * 2, h) * 1.1 * 2048) / VW; // 示範河谷 3.4 公里寬，照真的公里算，中間沒有比例斷點
    return [
      [0, 1.24 * B],
      [1, 4.2 * B],
      [2, 41 * B],
      [3, 830 * B],
      [4, 1330 * B],
      [5, 12500 * B],
      [5.5, (w / 24) * EARTH], // 一個畫面二十四公里寬：城和它周圍的村子
      [5.7, F * 0.92],
      [6, F * 2.6],
      [SMAX, F * 8],
    ];
  }
  function wpx(s) {
    const K = knots();
    for (let i = 1; i < K.length; i++)
      if (s <= K[i][0] || i === K.length - 1) {
        const a = K[i - 1],
          b = K[i];
        return Math.exp(lerp(Math.log(a[1]), Math.log(b[1]), (s - a[0]) / (b[0] - a[0])));
      }
  }
  function sOf(W) {
    const K = knots();
    for (let i = 1; i < K.length; i++)
      if (W <= K[i][1] || i === K.length - 1) {
        const a = K[i - 1],
          b = K[i];
        return cl(a[0] + ((b[0] - a[0]) * Math.log(W / a[1])) / Math.log(b[1] / a[1]), 0, SMAX);
      }
  }
  const kappa = (s = cam.s) => {
    const x = cl((s - 3.06) / 0.9);
    return 1 - x * x * x * (x * (6 * x - 15) + 10);
  }; // 1 是球，0 是平面

  /* ---------- 向量 ---------- */
  const chainKey = (a, i) => a[i] + ',' + a[i + 1];
  function rings(C, pred) {
    // 只取兩側屬性不同的邊，接成環
    const use = [],
      ends = new Map();
    C.forEach((c, i) => {
      if (pred(c[0]) !== pred(c[1])) {
        use.push(i);
        for (const k of [chainKey(c, 2), chainKey(c, c.length - 2)]) (ends.get(k) || ends.set(k, []).get(k)).push(i);
      }
    });
    const done = new Set(),
      out = [];
    for (const i of use) {
      if (done.has(i)) continue;
      done.add(i);
      const r = C[i].slice(2),
        s = chainKey(r, 0);
      let e = chainKey(r, r.length - 2);
      while (e !== s) {
        const n = (ends.get(e) || []).find((j) => !done.has(j));
        if (n === undefined) break;
        done.add(n);
        const c = C[n];
        if (chainKey(c, 2) === e) for (let k = 4; k < c.length; k++) r.push(c[k]);
        else for (let k = c.length - 4; k >= 2; k -= 2) r.push(c[k], c[k + 1]);
        e = chainKey(r, r.length - 2);
      }
      out.push(r);
    }
    return out;
  }
  const pathOf = (rs, close = true) => {
    const p = new Path2D();
    for (const r of rs) {
      p.moveTo(r[0], r[1]);
      for (let i = 2; i < r.length; i += 2) p.lineTo(r[i], r[i + 1]);
      if (close) p.closePath();
    }
    return p;
  };
  let G = {};
  function build() {
    const C = D.C,
      own = (k) => (k ? D.P[k - 1].o : -1);
    G.prov = D.P.map((_, i) => {
      const r = rings(C, (k) => k === i + 1);
      return { r, p: pathOf(r) };
    });
    const mk = (r, c = false) => ({ r, p: pathOf(r, c) });
    G.coast = mk(C.filter((c) => !c[0] || !c[1]).map((c) => c.slice(2)));
    const rr = [[], [], [], []];
    for (const v of D.V) rr[v[0]].push(v.slice(1));
    G.riv = rr.map((r) => mk(r)); // 依流量分四級
    G.trade = D.T.map((t) => mk([t.p]));
    const grp = (f) =>
      mk(
        rings(C, (k) => k > 0 && f(D.P[k - 1])),
        true,
      );
    G.far = grp((p) => p.d > R0);
    G.old = [0, 1, 2, 3].map((i) => grp((p) => p.d > 2 && p.d <= R0 && Math.min(3, (((p.d - 2) / (R0 - 2)) * 4) | 0) === i));
    G.adj = {};
    for (const c of C)
      if (c[0] && c[1]) {
        (G.adj[c[0] - 1] ??= new Set()).add(c[1] - 1);
        (G.adj[c[1] - 1] ??= new Set()).add(c[0] - 1);
      }
    {
      const o = D.P.map((p, i) => i).sort((a, b) => (D.P[b].p || 60) - (D.P[a].p || 60));
      G.rank = new Float32Array(o.length);
      o.forEach((i, r) => {
        G.rank[i] = r / o.length;
      });
      G.tord = o;
    }
    G.pj = D.P.map((p, i) => {
      if (!p.s) return 0;
      const s = H.site[i];
      let b = 0,
        m = 1e9;
      for (let j = 1; j < s.length / 3; j++) {
        const d = Math.hypot(s[j * 3] - p.s[0], s[j * 3 + 1] - p.s[1]);
        if (d < m) {
          m = d;
          b = j;
        }
      }
      return b;
    });
    LOSS = H.tech.map(() => new Map());
    for (const l of H.loss)
      for (const t of l.t)
        for (let i = 0; i < l.c.length; i += 3) {
          const m = LOSS[t];
          (m.get(l.c[i]) || m.set(l.c[i], []).get(l.c[i])).push([l.c[i + 1], l.c[i + 2]]);
        }
    const S = D.stem.p,
      len = [0];
    for (let i = 2; i < S.length; i += 2) len.push(len.at(-1) + Math.hypot(S[i] - S[i - 2], S[i + 1] - S[i - 1]));
    G.slen = len;
    G.stemUp = mk([S.slice(D.stem.h * 2, D.stem.u * 2 + 2)]);
    const V = D.valley;
    G.plot = V.plots.map((_, i) => pathOf(rings(V.C, (k) => k === i + 1)));
    G.pl = pathOf(
      V.C.map((c) => c.slice(2)),
      false,
    );
    G.vriv = pathOf([V.river], false);
    G.lev = pathOf([V.levee], false);
    G.bridge = pathOf([V.bridge], false);
    const Z = D.star;
    G.star = [0, 1, 2, 3, 4, 5].map((k) => (k ? pathOf(rings(Z.C, (q) => q === k)) : null));
    G.haze = haze();
    G.deg = Z.P.map((_, i) => Z.E.filter((e) => e.includes(i)).length);
    const c = [D.valley.x[0] + D.valley.x[2] / 2, D.valley.x[1] + D.valley.x[2] / 2];
    G.vc = [c[0] / 2048, c[1] / 1024];
    {
      const k = D.valley.x[2] / 8192,
        x0 = D.valley.x[0],
        y0 = D.valley.x[1],
        a = D.valley.va;
      const cx = x0 + 4096 * k,
        cy = y0 + 4096 * k;
      G.vat = (x, y) => [(cx + ((x - 4096) * k) / KX) / 2048, (cy + (y - 4096) * k) / 1024];
      G.va = G.vat(a[0] + 260, a[1] + 120);
    }
    G.bm = Burg.valley(BV);
    G.vt = V.trees.map((t, i) => [t[1], t[0], 'e' + t[2], t[3] / 13, i, H.tp[i]]);
    G.boat = V.houses.filter((q) => q[2] === 20 || q[2] === 21).map((q) => [q[0], q[1]]);
    G.mill = V.houses.find((q) => q[2] === 14);
    G.dock = V.houses.find((q) => q[2] === 15);
    G.ff = V.plots.map((_, i) => H.frank[i]);
    G.pa = V.plots.map((_, i) => {
      let m = 0,
        a = 0;
      for (const c of V.C)
        if (c[0] === i + 1 || c[1] === i + 1)
          for (let k = 4; k < c.length; k += 2) {
            const dx = c[k] - c[k - 2],
              dy = c[k + 1] - c[k - 1],
              l = dx * dx + dy * dy;
            if (l > m) {
              m = l;
              a = Math.atan2(dy, dx);
            }
          }
      return a;
    });
  }
  /* ---------- 投影 ---------- */
  let M,
    FC = new Map();
  function tf() {
    const W = wpx(cam.s),
      S = cam.s,
      C = [w / 2 - pad(), h / 2],
      kB = W * KB,
      kA = W * KA,
      th = theta(BODY[HB], ez.t),
      rv = [BODY[HB].r * Math.cos(th) * kB, BODY[HB].r * Math.sin(th) * TILT * kB],
      e = ss(1.75, 2.62, S),
      pn = 1 - ss(1.4, 2.2, S),
      k = kappa(),
      cu = cam.u - Math.round(cam.u - 0.52);
    const cp = 1 - ss(3.44, 3.95, S);
    const PC = [C[0] - cam.ox * kA * pn + rv[0] * (1 - e), C[1] - cam.oy * kA * pn + rv[1] * (1 - e)],
      flat = k < 0.002,
      p0 = (0.5 - cam.v) * Math.PI,
      sd = [-Math.cos(th), Math.sin(th) * TILT, 0.75],
      n = Math.hypot(...sd);
    FC = new Map();
    return {
      W,
      kA,
      kB,
      C,
      PC,
      star: [PC[0] - rv[0], PC[1] - rv[1]],
      R: W / TAU,
      k,
      cp,
      K: Math.max(k, 1e-4),
      flat,
      cu,
      p0,
      sk: Math.sin(k * p0),
      ck: Math.cos(k * p0),
      a: (W * KX) / T16,
      d: W / T16,
      x: PC[0] - cu * W * KX,
      y: PC[1] - (cam.v * W) / 2,
      sun: sd.map((q) => q / n),
    };
  }
  // 正投影。k 是曲率：1 為球面，0 為等距圓柱平面，中間就是攤開的過程
  function P2(x, y, wrap) {
    if (M.flat) return [M.x + x * M.a, M.y + y * M.d, 1];
    let la = (x / T16 - M.cu) * TAU;
    la -= TAU * (wrap ?? Math.round(la / TAU));
    const ph = (0.5 - y / (T16 / 2)) * Math.PI,
      K = M.K,
      c = lerp(KX, Math.cos(ph), M.cp),
      D_ = ph - M.p0,
      H = (c * (1 - Math.cos(K * la))) / K,
      X_ = (c * Math.sin(K * la)) / K,
      Y_ = Math.sin(K * D_) / K + H * M.sk,
      nz = Math.cos(K * D_) - K * H * M.ck;
    return [M.PC[0] + X_ * M.R, M.PC[1] - Y_ * M.R, nz];
  }
  function inv(x, y) {
    if (M.flat) return [(x - M.x) / M.a, (y - M.y) / M.d];
    let X_ = (x - M.PC[0]) / M.R,
      Y_ = (M.PC[1] - y) / M.R;
    if (M.k > 0.98) {
      const r = X_ * X_ + Y_ * Y_;
      if (r > 1) return null;
      const z = Math.sqrt(1 - r),
        la = Math.asin(cl(Y_ * Math.cos(M.p0) + z * Math.sin(M.p0), -1, 1));
      return [(M.cu + Math.atan2(X_, z * Math.cos(M.p0) - Y_ * Math.sin(M.p0)) / TAU) * T16, ((0.5 - la / Math.PI) * T16) / 2];
    }
    let u = (M.cu + X_ / KX / TAU) * T16,
      v = (cl(cam.v - Y_ / Math.PI, 0.02, 0.98) * T16) / 2;
    for (let i = 0; i < 12; i++) {
      const p = P2(u, v),
        q = P2(u + 8, v),
        r = P2(u, v + 8),
        a = (q[0] - p[0]) / 8,
        b = (r[0] - p[0]) / 8,
        c = (q[1] - p[1]) / 8,
        d = (r[1] - p[1]) / 8,
        det = a * d - b * c;
      if (Math.abs(det) < 1e-9) break;
      const ex = x - p[0],
        ey = y - p[1];
      u += cl((d * ex - b * ey) / det, -2400, 2400);
      v = cl(v + cl((a * ey - c * ex) / det, -1600, 1600), 60, T16 / 2 - 60);
      if (Math.abs(ex) + Math.abs(ey) < 0.05) return [u, v];
    }
    const p = P2(u, v);
    return Math.hypot(p[0] - x, p[1] - y) < 3 && p[2] > 0 ? [u, v] : null;
  }
  function pj(rs, close) {
    const p = new Path2D(),
      lim = M.R / M.K;
    for (const r of rs) {
      const wr = Math.round(r[0] / T16 - M.cu);
      let pen = false;
      for (let i = 0; i < r.length; i += 2) {
        const q = P2(r[i], r[i + 1], wr);
        if (q[2] < 0) {
          if (!close) {
            pen = false;
            continue;
          }
          const dx = q[0] - M.PC[0],
            dy = q[1] - M.PC[1],
            n = lim / (Math.hypot(dx, dy) || 1);
          q[0] = M.PC[0] + dx * n;
          q[1] = M.PC[1] + dy * n;
        }
        pen ? p.lineTo(q[0], q[1]) : p.moveTo(q[0], q[1]);
        pen = true;
      }
      if (close) p.closePath();
    }
    return p;
  }
  // 平面時用快取路徑加矩陣，球面和攤開途中逐點投影；呼叫端不用分辨
  const geo = (key, g, close = true) => {
    if (M.flat) return g.p;
    let p = FC.get(key);
    if (!p) FC.set(key, (p = pj(g.r, close)));
    return p;
  };
  const setS = () => X.setTransform(dpr, 0, 0, dpr, 0, 0),
    setW = (c = X) => (M.flat ? c.setTransform(M.a * dpr, 0, 0, M.d * dpr, M.x * dpr, M.y * dpr) : c.setTransform(dpr, 0, 0, dpr, 0, 0)),
    px = (n) => (M.flat ? n / M.d : n);
  // 河谷和鄉里的格子：一格 0.415 公尺，橫豎一樣長。AN 是現在畫哪一縣，沒有就是示範河谷
  let AN = null;
  const VS = () => (D.valley.x[2] * 16) / 8192,
    vc16 = () => [(D.valley.x[0] + D.valley.x[2] / 2) * 16, (D.valley.x[1] + D.valley.x[2] / 2) * 16],
    org = () => {
      const [x, y] = AN ?? vc16(),
        k = VS() * M.d * 4096;
      return [M.x + x * M.a - k, M.y + y * M.d - k];
    },
    setV = () => {
      const k = VS() * M.d * dpr,
        [x, y] = org();
      X.setTransform(k, 0, 0, k, x * dpr, y * dpr);
    };
  const V2 = (x, y) => {
      const k = VS() * M.d,
        [a, b] = org();
      return [a + x * k, b + y * k];
    },
    toV = (x, y) => {
      const k = VS() * M.d,
        [a, b] = org();
      return [(x - a) / k, (y - b) / k];
    };
  // 真實大小的那一層：鏡頭附近是哪一縣、那一縣的城中心在大地圖的哪裡
  let shc = -1;
  const DEEP = 5.42,
    inV = () => cam.s > 5.56 && shc === D.vp - 1,
    seatOf = (c) => (c === D.vp - 1 ? vc16() : H.site[c]),
    ppm = () => (M.W / EARTH) / 1000,
    nearC = () => {
      let b = -1,
        m = 1e18;
      for (let i = 0; i < H.site.length; i++) {
        const q = H.site[i],
          d = ((q[0] / T16 - cam.u) * KX) ** 2 + ((q[1] / T16) * 1 - cam.v / 2) ** 2;
        if (d < m) (m = d), (b = i);
      }
      return b;
    };
  function hatch(col, gap = 8, lw = 2.6, dir = 1) {
    const n = gap * 2,
      c = document.createElement('canvas');
    c.width = c.height = n * 2;
    const x = c.getContext('2d');
    x.scale(2, 2);
    x.strokeStyle = col;
    x.lineWidth = lw;
    x.beginPath();
    for (let i = -n; i <= n * 2; i += gap) {
      x.moveTo(i, dir > 0 ? n : 0);
      x.lineTo(i + n, dir > 0 ? 0 : n);
    }
    x.stroke();
    return c;
  }
  const hc = {};
  function fillPat(path, key, mk) {
    const c = (hc[key] ??= mk()),
      p = X.createPattern(c, 'repeat');
    const m = X.getTransform();
    p.setTransform(m.inverse().scale(dpr / 2));
    X.fillStyle = p;
    X.fill(path, 'evenodd');
  }
  const dots = () => {
    const c = document.createElement('canvas');
    c.width = 44;
    c.height = 44;
    const x = c.getContext('2d');
    x.fillStyle = '#d8cdb0';
    x.fillRect(0, 0, 44, 44);
    x.fillStyle = 'rgba(110,98,70,.75)';
    for (const [a, b] of [
      [11, 11],
      [33, 33],
    ]) {
      x.beginPath();
      x.arc(a, b, 2.4, 0, 7);
      x.fill();
    }
    return c;
  };
  /* ---------- 資料讀法 ---------- */
  const waveIdx = (t) => lerp(D.stem.h, D.stem.u, (t - RAIN - 0.5) / (CREST - RAIN - 0.5));
  const headDays = () => D.P[D.head - 1].d;
  const heard = (t) => t >= RAIN + (st.role ? age(D.head) : 0.5);
  const level = (t) => {
    const x = t - CREST;
    return PEAK * Math.exp(-(x * x) / (x < 0 ? 5 : 16));
  };
  const band = (t) => {
    const L = level(t);
    if (t <= NOW) return [L, L];
    const b = BAND * ss(0, 3, t - NOW) * cl((L / PEAK) * 1.3);
    return [Math.max(0, L - b), L + b];
  };
  function flood(L, lev) {
    let n = 0,
      vil = 0;
    for (const p of D.valley.plots) {
      if (lev && p.pr) continue;
      if (p.h < L + (lev ? LIFT : 0)) {
        n++;
        if (p.t === 5) vil++;
      }
    }
    return { n, vil };
  }
  const FB = [
    [20, '#8f2f1d', '不足 20 日'],
    [45, '#c96f43', '20–45'],
    [90, '#dfae6a', '45–90'],
    [150, '#c9cf97', '90–150'],
    [1e9, '#6fa58a', '150 以上'],
  ];
  const fcol = (f) => FB.find((b) => f < b[0])[1];
  const pop = (n) => (n >= 10 ? n.toFixed(0) + ' 千人' : n + ' 千人');
  const alarms = () => {
    const S = snap(),
      c = Math.abs(S.y - 1082) < 70;
    return D.P.map((p, i) => ({
      p,
      k: i + 1,
      f: S.f[i],
      c: c && p.c,
      l: H.loss.some((l) => S.y >= l.y[0] && S.y < l.y[1] && l.c.includes(i) && H.tech.some((_, t) => l.t.includes(t) && tstate(t, i, S.y) === 3)),
    })).filter((q) => known(q.k) && ((S.own[q.k - 1] === 1 && ((q.f !== null && q.f < 30) || q.c)) || q.l));
  };

  /* ---------- 畫 ---------- */
  function text(s, x, y, size, o = {}) {
    X.font = `${o.w || 700} ${size}px ${o.f || FONT}`;
    X.textAlign = o.al || 'center';
    X.textBaseline = 'middle';
    if (o.halo !== 0) {
      X.lineJoin = 'round';
      X.strokeStyle = o.hc || 'rgba(241,232,206,.88)';
      X.lineWidth = o.halo || Math.max(2.5, size * 0.22);
      X.strokeText(s, x, y);
    }
    X.fillStyle = o.c || INK;
    X.fillText(s, x, y);
  }
  const labelSize = (id, S) => {
    const r = S.lab[id],
      n = pname(id).length;
    return cl(Math.min(r.H * M.d * 0.46, ((r.L * M.d * 0.74) / n) * 0.8), 0, 84);
  };
  function realmLabel(id, al, S) {
    const r = S.lab[id],
      n_ = pname(id),
      k = M.d,
      n = n_.length,
      span = r.L * k * 0.74,
      [cx, cy, z] = P2(r.x, r.y),
      size = labelSize(id, S);
    al *= ss(0.35, 0.62, z);
    if (al < 0.02 || size < 15) return false;
    const gap = Math.max(size * 1.1, Math.min(span / Math.max(1, n - 0.3), size * 2.7)),
      bend = Math.min(0.5, (gap * (n - 1)) / Math.max(60, span * 2.4)) * (r.y % 2 ? 1 : -1) * 0.7,
      pap = M.flat ? 1 - ss(2.45, 2.85, cam.s - 2) : 0;
    X.save();
    X.translate(cx, cy);
    X.rotate(r.an);
    X.globalAlpha = al * ss(15, 18, size);
    const sg = cult(S).sc[H.pol[id].cap - 1].st;
    [...n_].forEach((c, j) => {
      const u = j - (n - 1) / 2,
        a = ((u * bend) / Math.max(1, n - 1)) * 2;
      X.save();
      X.translate(u * gap, u * u * gap * bend * 0.22);
      X.rotate(a * 0.5);
      Glyph.text(X, c, 0, 0, size, sg, {
        c: pap > 0.5 ? '#2c1d10' : '#1c1a16',
        hc: pap > 0.5 ? 'rgba(242,228,192,.42)' : 'rgba(240,230,204,.42)',
        halo: size * 0.1,
      });
      X.restore();
    });
    X.restore();
    return true;
  }
  // 縣名：依當地字體畫一次就存成小圖
  const LC = new Map();
  function tag(s, x, y, sz, sg, o = {}) {
    const k = [s, sz, sg, o.fam ? 0 : Glyph.vk(sg), o.c, o.fam].join('|');
    let c = LC.get(k);
    if (!c) {
      const z = o.fam ? Glyph.size(s, o.fam) : [s.length * 1.14, 1],
        W_ = z[0] * sz + 12,
        H_ = z[1] * sz * 1.25 + 12;
      c = document.createElement('canvas');
      c.width = Math.ceil(W_ * dpr);
      c.height = Math.ceil(H_ * dpr);
      const q = c.getContext('2d');
      q.scale(dpr, dpr);
      const p = { c: o.c || '#f6ecd2', hc: o.hc || 'rgba(26,18,10,.86)', halo: 3.2 };
      if (o.fam) {
        Glyph.script(q, s, o.fam, W_ / 2, H_ / 2, sz, sg, { ...p, c: p.hc });
        Glyph.script(q, s, o.fam, W_ / 2, H_ / 2, sz, sg, { c: p.c });
      } else Glyph.text(q, s, W_ / 2, H_ / 2, sz, sg, p);
      c.w = W_;
      c.h = H_;
      if (LC.size > 1400) LC.clear();
      LC.set(k, c);
    }
    X.drawImage(c, x - c.w / 2, y - c.h / 2, c.w, c.h);
    return c;
  }
  // 字不會突然跳出來：每個標籤記住自己的透明度，慢慢進退場
  const LF = new Map();
  let B_ = [],
    rate = 1;
  const hit = (x, y, W, H) => {
      const b = [x - W / 2, y - H / 2, x + W / 2, y + H / 2];
      return b[2] < 0 || b[3] < 0 || b[0] > w || b[1] > h || B_.some((q) => b[0] < q[2] && b[2] > q[0] && b[1] < q[3] && b[3] > q[1]);
    },
    hold = (x, y, W, H) => B_.push([x - W / 2, y - H / 2, x + W / 2, y + H / 2]);
  function say(key, x, y, W, H, al, draw) {
    if (al <= 0.02) {
      LF.delete(key);
      return;
    }
    const ok = !hit(x, y, W, H),
      g = ok ? 1 : 0;
    if (ok) hold(x, y, W, H);
    let f = LF.get(key) || 0;
    f += (g - f) * rate;
    if (Math.abs(g - f) > 0.01) busy = 1;
    else f = g;
    LF.set(key, f);
    if (f < 0.02) return;
    X.save();
    X.globalAlpha = al * f;
    draw();
    X.restore();
  }
  function badge(x, y, kind, big, ph) {
    const r = big ? 15 : 10.5,
      g = X.globalAlpha;
    if (big && !reduce) {
      X.strokeStyle = CIN;
      X.lineWidth = 2;
      X.globalAlpha = g * (1 - ph);
      X.beginPath();
      X.arc(x, y, r + ph * 20, 0, 7);
      X.stroke();
      X.globalAlpha = g;
    }
    X.fillStyle = '#fbf3dc';
    X.beginPath();
    X.arc(x, y, r + 2.2, 0, 7);
    X.fill();
    X.fillStyle = kind === 'lost' ? '#5b4a7a' : CIN;
    X.beginPath();
    if (kind === 'food') {
      X.moveTo(x, y + r);
      X.lineTo(x - r, y - r * 0.7);
      X.lineTo(x + r, y - r * 0.7);
    } else if (kind === 'claim') X.rect(x - r * 0.82, y - r * 0.82, r * 1.64, r * 1.64);
    else X.arc(x, y, r, 0, 7);
    X.fill();
    text(
      { flood: '水', food: '糧', claim: '界', oxy: '氧', lost: '失' }[kind],
      x,
      y + (kind === 'food' ? -r * 0.14 : 0.5),
      r * (kind === 'food' ? 0.95 : 1.15),
      { c: '#fff6df', halo: 0 },
    );
  }

  /* ---------- 太陽系與鄰近恆星 ----------
   行星方位由 J2000 平均黃經與公轉週期推算（忽略橢圓與傾角），第 0 日對應 2026-12-10。距離用對數刻度：半徑＝32＋19.1×ln(AU)。
   設施、歸屬、人口、供氧是示範設定。 */
  const HB = 2,
    MOON = 8,
    STA = 9,
    D0 = 9840; // D0：J2000 到第 0 日的天數
  const BODY = [
    { id: 'B-01', n: '水星', r: 13.9, T: 87.969, L: 252.25, sz: 0.5, k: 'mercury', own: '無主', type: '岩質行星', wat: '極區有冰', pop: '無人' },
    { id: 'B-02', n: '金星', r: 25.8, T: 224.701, L: 181.98, sz: 0.95, k: 'venus', own: '無主', type: '濃密大氣', wat: '幾乎沒有', pop: '無人' },
    { id: 'B-03', n: '地球', r: 32, T: 365.256, L: 100.46, sz: 1, k: 'home', own: '諸國並立', type: '海陸行星', wat: '海洋約 71%', pop: '' },
    {
      id: 'B-04',
      n: '火星',
      r: 40,
      T: 686.98,
      L: 355.43,
      sz: 0.66,
      k: 'mars',
      own: '扶光盟',
      type: '岩質行星',
      wat: '地下與極區有冰',
      pop: '採礦站 30 人',
    },
    {
      id: 'B-05',
      n: '木星',
      r: 63.5,
      T: 4332.59,
      L: 34.4,
      sz: 2.05,
      k: 'jupiter',
      own: '兩家主張',
      type: '氣態巨星',
      wat: '沒有地表',
      pop: '採氣站 40 人',
    },
    {
      id: 'B-06',
      n: '土星',
      r: 75.1,
      T: 10759.2,
      L: 49.94,
      sz: 1.7,
      k: 'saturn',
      own: '無主',
      type: '氣態巨星，有環',
      wat: '環多為水冰',
      pop: '無人',
    },
    { id: 'B-07', n: '天王星', r: 88.4, T: 30688.5, L: 313.23, sz: 1.35, k: 'uranus', own: '無主', type: '冰巨星', wat: '內部含水冰', pop: '無人' },
    { id: 'B-08', n: '海王星', r: 97, T: 60182, L: 304.88, sz: 1.3, k: 'neptune', own: '無主', type: '冰巨星', wat: '內部含水冰', pop: '無人' },
    { id: 'B-09', n: '月球', own: '扶光盟', type: '無大氣岩體', wat: '極區有冰', pop: '觀測站 2 人', k: 'moon' },
    { id: 'B-10', n: '攬星站', own: '扶光盟', type: '封閉棲地', wat: '循環水 8 噸', pop: '' },
    { id: 'B-11', n: '穀神星', r: 51.5, T: 1680.5, L: 150, sz: 0.22, k: 'rock', own: '無主', type: '矮行星', wat: '地下有冰', pop: '無人' },
  ];
  const lon = (b, t) => (b.L / 360 + (D0 + t) / b.T) * TAU,
    EARTH0 = (100.46 / 360 + (D0 + NOW) / 365.256) * TAU + 0.3;
  const theta = (b) => b.A ?? 0.3,
    spaceY = () => (st.mode === 'day' ? 1082 : YR()),
    FAC = { 'B-04': 2088, 'B-05': 2170, 'B-09': 2045, 'B-10': 2060 },
    has_ = (id) => spaceY() >= (FAC[id] ?? 0),
    colony = (i) => (i ? 2450 + D.star.X[i][0] * 13 : 2100),
    oxy = (t) => Math.round(t < 22 ? 36 - t : 76 - t),
    ECL = 28.85; // ECL：這個月的朔
  const BELT = Array.from({ length: 460 }, (_, i) => {
    const a = Math.sin(i * 127.1) * 43758.5,
      b = Math.sin(i * 311.7) * 24634.6,
      f = (x) => x - Math.floor(x);
    return [46.6 + f(a) * 8 * (0.6 + f(b) * 0.4), f(b * 1.7) * TAU, f(a * 3.3)];
  });
  const STYPE = ['黃矮星', '橙矮星', '白主序星', '紅矮星', '棕矮星', '白矮星', '橙巨星'],
    STC = ['#ffe6a6', '#ffc27e', '#dcebf6', '#f28d68', '#c07a5a', '#e8f3ff', '#ffb056'],
    STR = [3.5, 3.1, 4.2, 2.7, 2.2, 2.2, 5.2],
    SOWN = ['無主', '扶光盟', '玄樞盟', '赤衡邦', '青垣諸星', '白藏院'],
    SCOL = ['#9fb8b2', '#e0ae33', '#8a84cc', '#d0634a', '#3fae9c', '#c293bd'];
  const urgent = () => (st.mode === 'day' && heard(st.t) && st.t < CREST + 8 ? 1 : 0) + (has_('B-10') && oxy(st.t) < 30 ? 1 : 0);
  const bodyLine = (b) => {
    const L = st.lens,
      e = FAC[b.id] && !has_(b.id);
    return b.id === 'B-10' && (L === 'people' || L === 'alarm')
      ? `供氧 ${oxy(st.t)} 日`
      : {
          realm: e ? '無主' : b.own,
          land: b.type,
          water: b.wat,
          people: b.k === 'home' ? `約 ${big(D.P.reduce((s, _, c) => s + folks(c, spaceY()), 0))}人` : e ? '無人' : b.pop,
          trade: b.type,
          alarm: b.type,
          clim: b.k === 'home' ? '有風有雨，有四季' : b.wat,
          road: b.k === 'home' ? '有路，也有船' : e ? '沒有路' : '只有飛船',
          word: b.k === 'home' ? `${cult().ids.length} 種口語` : e || !FAC[b.id] ? '沒有人說話' : '說地球帶去的話',
          tech: e ? '還沒有人到過' : b.k === 'home' ? '文明所在' : FAC[b.id] ? '已有設施' : '無設施',
        }[L];
  };
  const starLine = (i) => {
    const [ly, n, , bi] = D.star.X[i],
      o = spaceY() >= colony(i) ? D.star.P[i][2] : 0,
      L = st.lens;
    return {
      realm: SOWN[o],
      land: STYPE[D.star.P[i][5]] + (bi ? '，多星' : ''),
      water: n ? '有行星，水未知' : '水未知',
      people: o ? (i % 3 ? '前哨' : '有人居') : '無人',
      trade: o ? `${G.deg[i]} 條航線` : '沒有航線',
      alarm: i ? `消息晚 ${Math.ceil(ly)} 年` : '',
      road: o ? `${G.deg[i]} 條航線` : '沒有航線',
      clim: STYPE[D.star.P[i][5]],
      word: !o ? '沒有人說話' : spaceY() - colony(i) > 90 ? `離鄉 ${Math.round(spaceY() - colony(i))} 年，口音漸遠` : '說原鄉的話',
      tech: o ? `公元 ${Math.round(colony(i))} 年抵達` : '還沒有人到過',
    }[L];
  };
  let HT = [];
  function haze() {
    const N = 320,
      c = document.createElement('canvas');
    c.width = c.height = N;
    const x = c.getContext('2d'),
      d = x.createImageData(N, N);
    for (let j = 0; j < N; j++)
      for (let i = 0; i < N; i++) {
        const X_ = (i / N - 0.5) * 2,
          Y_ = (j / N - 0.5) * 2.1,
          r = Math.hypot(X_, Y_),
          a = Math.atan2(Y_, X_),
          w_ = 0.5 + 0.5 * Math.cos(2 * (a - r * 5.2 + 0.5) + Math.sin(a * 3 + r * 9) * 0.35),
          e = Math.pow(cl(1 - r), 1.1),
          arm = Math.pow(w_, 2.2) * e * cl(r * 5),
          core = Math.exp(-r * r * 26),
          k = (j * N + i) * 4;
        const t = core / (arm + core + 1e-6);
        d.data[k] = lerp(110, 244, t);
        d.data[k + 1] = lerp(196, 214, t);
        d.data[k + 2] = lerp(200, 150, t);
        d.data[k + 3] = Math.min(150, 82 * arm + 84 * core);
      }
    x.putImageData(d, 0, 0);
    return c;
  }
  function specks(al) {
    const z = Math.log2(M.W) * 0.5;
    X.fillStyle = '#cfe6e0';
    for (let L = 0; L < 3; L++) {
      const f = (((z + L / 3) % 1) + 1) % 1,
        k = Math.pow(2.6, f) * 0.62,
        a = Math.sin(Math.PI * f) * al * 0.75;
      if (a < 0.02) continue;
      for (let i = 0; i < 90; i++) {
        const j = i + L * 90,
          q = Math.sin(j * 91.7) * 1e4,
          r = Math.sin(j * 47.3) * 1e4,
          x = M.C[0] + ((q - Math.floor(q)) * 2 - 1) * w * k,
          y = M.C[1] + ((r - Math.floor(r)) * 2 - 1) * h * k * 1.1;
        if (x < 0 || y < 0 || x > w || y > h) continue;
        X.globalAlpha = a * (0.35 + (i % 5) * 0.16);
        const s = i % 11 ? 1.1 : 2;
        X.fillRect(x, y, s, s);
      }
    }
    X.globalAlpha = 1;
  }
  const ell = (p, x, y, r, t = TILT) => {
    p.moveTo(x + r, y);
    p.ellipse(x, y, r, r * t, 0, 0, TAU);
  };
  const PK = ['mercury', 'venus', 'mars', 'jupiter', 'saturn', 'uranus', 'neptune', 'moon', 'rock'],
    PC_ = ['#a89682', '#e6cd94', '#c9713f', '#dcbf98', '#dcc48c', '#a9d8dc', '#4a80c6', '#c9c5b6', '#97866c'];
  function orb(x, y, r, k, sun) {
    if (r < 0.6) return;
    const i = PK.indexOf(k),
      lx = sun[0],
      ly = -sun[1],
      ring = k === 'saturn' && r > 2.6,
      rg = (a0, a1) => {
        X.save();
        X.translate(x, y);
        X.rotate(-0.42);
        for (const [q, w_, c] of [
          [1.42, 0.2, 'rgba(150,128,92,.85)'],
          [1.72, 0.3, 'rgba(226,205,158,.95)'],
          [2.07, 0.2, 'rgba(190,168,126,.85)'],
        ]) {
          X.strokeStyle = c;
          X.lineWidth = r * w_;
          X.beginPath();
          X.ellipse(0, 0, r * q, r * q * 0.3, 0, a0, a1);
          X.stroke();
        }
        X.restore();
      };
    X.save();
    X.lineCap = 'butt';
    if (ring) rg(Math.PI, TAU);
    if (r < 2.4 || !IM.planets) {
      X.fillStyle = PC_[i];
      X.beginPath();
      X.arc(x, y, r, 0, TAU);
      X.fill();
    } else {
      const q = (r * 80) / 78.5;
      X.drawImage(IM.planets, i * 160, 0, 160, 160, x - q, y - q, q * 2, q * 2);
      const g = X.createRadialGradient(x + lx * r * 0.62, y + ly * r * 0.62, r * 0.3, x + lx * r * 0.18, y + ly * r * 0.18, r * 1.3);
      g.addColorStop(0, 'rgba(255,248,226,.12)');
      g.addColorStop(0.42, 'rgba(6,12,20,.06)');
      g.addColorStop(0.74, 'rgba(5,10,18,.62)');
      g.addColorStop(1, 'rgba(3,7,13,.93)');
      X.fillStyle = g;
      X.beginPath();
      X.arc(x, y, r + 0.4, 0, TAU);
      X.fill();
    }
    if (ring) rg(0, Math.PI);
    X.restore();
  }
  const NS = { hc: 'rgba(8,28,34,.92)', c: '#f3ead0' };
  function moonPos() {
    const a = ((ez.t - ECL) / 29.53) * TAU,
      s = M.sun,
      n = Math.hypot(s[0], s[1]),
      e = [-s[1] / n, s[0] / n, 0];
    return [0, 1, 2].map((i) => 3 * (Math.cos(a) * s[i] + Math.sin(a) * e[i]));
  }
  function space(ph) {
    const S = cam.s,
      sA = 1 - ss(3.08, 3.34, S);
    HT = [];
    if (sA < 0.01) return;
    const [x0, y0] = M.star,
      [px_, py_] = M.PC,
      R = M.R,
      kA = M.kA,
      kB = M.kB,
      Z = D.star,
      z = ez;
    setS();
    X.save();
    X.beginPath();
    X.rect(0, 0, w, h);
    if (R > 2) {
      X.moveTo(px_ + R, py_);
      X.arc(px_, py_, R * 0.995, 0, TAU);
    }
    X.clip('evenodd');
    specks(sA);
    const hz = (1 - ss(0.1, 0.85, S)) * sA;
    if (hz > 0.01) {
      const q = 4096 * kA * 1.28;
      X.globalAlpha = hz;
      X.drawImage(G.haze, x0 - q / 2, y0 - q / 2, q, q);
    }
    // 星域與鄰星：同一批星，放大後才寫細節
    const tA = (1 - ss(1.05, 1.6, S)) * sA,
      q = (i) => [x0 + (Z.P[i][0] - Z.P[0][0]) * kA, y0 + (Z.P[i][1] - Z.P[0][1]) * kA],
      unk = (i) => z.role > 0.5 && Z.P[i][4] > 5;
    if (tA > 0.01) {
      X.save();
      X.setTransform(kA * dpr, 0, 0, kA * dpr, (x0 - Z.P[0][0] * kA) * dpr, (y0 - Z.P[0][1] * kA) * dpr);
      const tg = [0, ss(2200, 2560, spaceY()), ...[2, 3, 4, 5].map(() => ss(2560, 2900, spaceY()))];
      for (let i = 1; i < 6; i++) {
        if (tg[i] < 0.02) continue;
        X.save();
        X.fillStyle = SCOL[i];
        X.globalAlpha = tg[i] * tA * lerp(0.13, 0.34, z.realm) * lerp(1, 0.42, ss(0.3, 1, S));
        X.fill(G.star[i], 'evenodd');
        X.clip(G.star[i], 'evenodd');
        X.globalAlpha = tg[i] * tA * lerp(0.35, 0.9, z.realm);
        X.strokeStyle = SCOL[i];
        X.lineWidth = 7 / kA;
        X.stroke(G.star[i]);
        X.restore();
      }
      X.restore();
    }
    const lA = (1 - ss(1.4, 1.95, S)) * sA;
    X.lineCap = 'round';
    if (lA > 0.01)
      for (const [a, b] of Z.E) {
        if ((unk(a) && unk(b)) || spaceY() < Math.max(colony(a), colony(b))) continue;
        const A = q(a),
          C = q(b);
        if (Math.max(A[0], C[0]) < 0 || Math.min(A[0], C[0]) > w || Math.max(A[1], C[1]) < 0 || Math.min(A[1], C[1]) > h) continue;
        const tr = Z.P[a][2] && Z.P[b][2] ? z.trade : 0;
        X.globalAlpha = lA * lerp(0.5, 1, tr);
        X.strokeStyle = tr > 0.5 ? '#f0d590' : '#b4d6d0';
        X.lineWidth = lerp(1.2, 2.8, tr) * (1 + ss(0.5, 1.2, S) * 0.4);
        X.beginPath();
        X.moveTo(...A);
        X.lineTo(...C);
        X.stroke();
        if (tr > 0.3 && S > 0.6) {
          X.strokeStyle = '#a4471f';
          X.lineWidth = 1.6;
          X.setLineDash([6, 10]);
          X.lineDashOffset = reduce ? 0 : -((t0 / 1000) * 14) % 16;
          X.stroke();
          X.setLineDash([]);
        }
      }
    if (S > 0.5 && S < 1.9)
      Z.P.forEach((p, i) => {
        if (i) {
          const [x, y] = q(i);
          if (x > 0 && y > 0 && x < w && y < h) hold(x, y, 20, 20);
        }
      });
    const rA = ss(0.5, 0.95, S) * (1 - ss(1.45, 1.85, S)) * sA;
    if (rA > 0.01) {
      X.strokeStyle = '#e6d9ae';
      X.lineWidth = 1.2;
      for (const ly of [4, 8, 12]) {
        const r = (ly / Z.ly) * kA;
        X.globalAlpha = rA * 0.62;
        X.setLineDash([2, 6]);
        X.beginPath();
        X.arc(x0, y0, r, 0, TAU);
        X.stroke();
        X.setLineDash([]);
        say('ly' + ly, x0, y0 - r, 92, 18, rA, () =>
          text(ly === 4 ? '消息至少 4 年' : ly + ' 光年', x0, y0 - r, 13, { ...NS, c: '#e6d9ae', f: NUM, w: 500 }),
        );
      }
    }
    const dA = (1 - ss(2.1, 2.6, S)) * sA,
      big = ss(0.3, 1.2, S),
      nmA = ss(0.55, 0.95, S) * (1 - ss(1.7, 2.1, S)) * sA;
    hold(x0, y0, 34, 34);
    if (dA > 0.01)
      Z.P.forEach((p, i) => {
        if (!i) return;
        const [x, y] = q(i);
        if (x < -20 || y < -20 || x > w + 20 || y > h + 20) return;
        const r = STR[p[5]] * (1 + big * 1.1);
        X.globalAlpha = dA;
        if (unk(i)) {
          X.strokeStyle = 'rgba(190,214,208,.7)';
          X.lineWidth = 1.3;
          X.setLineDash([1.8, 2.6]);
          X.beginPath();
          X.arc(x, y, r + 1.5, 0, TAU);
          X.stroke();
          X.setLineDash([]);
          HT.push({ k: 's', id: i, x, y, r });
          return;
        }
        const c = STC[p[5]];
        if (big > 0.05) {
          const g = X.createRadialGradient(x, y, r * 0.5, x, y, r * 3.6);
          g.addColorStop(0, c);
          g.addColorStop(1, 'rgba(0,0,0,0)');
          X.globalAlpha = dA * 0.3 * big;
          X.fillStyle = g;
          X.beginPath();
          X.arc(x, y, r * 3.6, 0, TAU);
          X.fill();
          X.globalAlpha = dA;
        }
        X.fillStyle = c;
        X.beginPath();
        if (Z.X[i][3]) {
          X.arc(x - r * 0.95 * big, y, r * 0.85, 0, TAU);
          X.arc(x + r * 0.95 * big, y + r * 0.35 * big, r * 0.62, 0, TAU);
        } else X.arc(x, y, r, 0, TAU);
        X.fill();
        const po = ss(0.75, 1.15, S) * (1 - ss(1.6, 2, S)) * sA;
        if (p[2] && !(i % 3) && po > 0.02 && spaceY() >= colony(i)) {
          X.globalAlpha = po;
          spr('z1', x + r + 13, y - 6, 5.6);
        }
        HT.push({ k: 's', id: i, x, y, r });
      });
    if (nmA > 0.01)
      Z.P.map((p, i) => i)
        .slice(1)
        .sort((a, b) => Z.X[a][0] - Z.X[b][0])
        .forEach((i) => {
          const [x, y] = q(i);
          if (x < -40 || y < -40 || x > w + 40 || y > h + 40) return;
          const u = unk(i),
            t2 = u ? '沒有消息' : starLine(i);
          say('st' + i, x, y + 28, 82, 34, nmA, () => {
            text(u ? '未知星' : Z.P[i][3], x, y + 18, 15.5, NS);
            text(t2, x, y + 34, 12.5, { ...NS, f: NUM, w: 500, c: st.lens === 'realm' ? SCOL[Z.P[i][2]] : '#b9d0c6' });
          });
        });
    const pA = (1 - ss(0.45, 0.85, S)) * sA;
    if (pA > 0.01 && spaceY() >= 2700)
      [
        [1, '扶光盟'],
        [2, '玄樞盟'],
        [3, '赤衡邦'],
        [4, '青垣諸星'],
        [5, '白藏院'],
      ].forEach(([i, n]) => {
        let a = 0,
          b = 0,
          c = 0;
        Z.P.forEach((p, j) => {
          if (p[2] === i) {
            const [x, y] = q(j);
            a += x;
            b += y;
            c++;
          }
        });
        X.globalAlpha = pA;
        text(n, a / c, b / c + (i === 1 ? 46 : -14), 17, NS);
      });
    // 恆星系：軌道、行星、小行星帶
    const oA = ss(1.05, 1.75, S) * sA,
      orbA = oA * (1 - ss(2.5, 2.9, S)),
      sr = Math.max(M.W * 0.2, lerp(5.5, 7, big));
    const near = x0 > -sr * 7 && x0 < w + sr * 7 && y0 > -sr * 7 && y0 < h + sr * 7;
    if (z.water > 0.02 && orbA > 0.01) {
      X.globalAlpha = orbA * z.water * 0.34;
      X.fillStyle = '#4db3c9';
      X.beginPath();
      ell(X, x0, y0, 41.8 * kB);
      ell(X, x0, y0, 31 * kB);
      X.fill('evenodd');
      say('hz', x0, y0 - 41.8 * kB * TILT, 76, 18, orbA * z.water, () => text('液態水帶', x0, y0 - 41.8 * kB * TILT, 13, { ...NS, c: '#a8e0ea' }));
    }
    if (orbA > 0.01) {
      X.lineWidth = 1.2;
      for (const b of BODY) {
        if (!b.r) continue;
        X.globalAlpha = orbA * 0.55;
        X.strokeStyle = z.realm > 0.5 ? (b.own === '扶光盟' || b.k === 'home' ? '#e9bd3c' : b.own === '兩家主張' ? '#e08a5a' : '#9fc4bd') : '#9fc4bd';
        X.setLineDash(b.own === '兩家主張' && z.realm > 0.5 ? [5, 5] : []);
        X.beginPath();
        ell(X, x0, y0, b.r * kB);
        X.stroke();
      }
      X.setLineDash([]);
      X.fillStyle = '#c9b48a';
      for (const [r, a, f] of BELT) {
        const t = a - (ez.t * TAU) / 1680,
          x = x0 + r * kB * Math.cos(t),
          y = y0 + r * kB * TILT * Math.sin(t);
        if (x < 0 || y < 0 || x > w || y > h) continue;
        const d = Math.max(0.9, Math.min(4, kB * 0.16 * (1 + f)));
        X.globalAlpha = orbA * (0.4 + f * 0.5);
        X.fillRect(x, y, d, d);
      }
    }
    if (near) {
      const gl = 1 - ss(2.3, 3, S) * 0.75;
      X.save();
      X.globalCompositeOperation = 'lighter';
      const gr = sr * lerp(5, 4, big),
        g = X.createRadialGradient(x0, y0, sr * 0.6, x0, y0, gr);
      g.addColorStop(0, 'rgba(255,214,130,.75)');
      g.addColorStop(0.3, 'rgba(240,160,70,.22)');
      g.addColorStop(1, 'rgba(0,0,0,0)');
      X.globalAlpha = sA * gl;
      X.fillStyle = g;
      X.beginPath();
      X.arc(x0, y0, gr, 0, TAU);
      X.fill();
      X.restore();
      X.globalAlpha = sA;
      const g2 = X.createRadialGradient(x0, y0, 0, x0, y0, sr);
      g2.addColorStop(0, '#fffdf0');
      g2.addColorStop(0.7, '#ffe49a');
      g2.addColorStop(1, '#f2a94e');
      X.fillStyle = g2;
      X.beginPath();
      X.arc(x0, y0, sr, 0, TAU);
      X.fill();
      HT.push({ k: 's', id: 0, x: x0, y: y0, r: sr });
      const rg = (1 - ss(1.2, 1.7, S)) * sA;
      if (rg > 0.01) {
        X.globalAlpha = rg;
        X.strokeStyle = GOLD;
        X.lineWidth = 2;
        X.beginPath();
        X.arc(x0, y0, sr + 6, 0, TAU);
        X.stroke();
      }
      X.globalAlpha = sA * (1 - ss(2.3, 2.6, S));
      text('太陽', x0, y0 + sr + lerp(18, 13, ss(1.2, 2, S)), 16.5, { ...NS, c: '#ffe9ae' });
    }
    const lab = (b, x, y, r, al) => {
      const two = bodyLine(b);
      hold(x, y, r * 2, r * 2);
      say(b.id, x, y + r + 20, Math.max(66, two.length * 12.5), 34, al, () => {
        text(b.n, x, y + r + 13, 15.5, NS);
        text(two, x, y + r + 29, 12.5, {
          ...NS,
          f: NUM,
          w: 500,
          c: two === '未知' ? '#e0c98e' : b.id === 'B-10' && oxy(st.t) < 30 && (st.lens === 'people' || st.lens === 'alarm') ? '#ff9d80' : '#b9d0c6',
        });
      });
      HT.push({ k: 'b', id: BODY.indexOf(b), x, y, r });
    };
    const sel = (id, x, y, r) => {
      if (st.sel?.k === 'b' && BODY[st.sel.id].id === id) {
        X.globalAlpha = sA;
        X.strokeStyle = '#fff';
        X.lineWidth = 2;
        X.beginPath();
        X.arc(x, y, r + 5, 0, TAU);
        X.stroke();
      }
    };
    if (orbA > 0.01) {
      const pos = {};
      for (const b of BODY) {
        if (!b.r) continue;
        const t = theta(b, ez.t),
          x = b.k === 'home' ? px_ : x0 + b.r * kB * Math.cos(t),
          y = b.k === 'home' ? py_ : y0 + b.r * kB * TILT * Math.sin(t);
        pos[b.id] = [x, y];
        if (b.k === 'home') continue;
        const r = (b.sz || 0.16) * R,
          v = [x0 - x, y - y0],
          n = Math.hypot(...v) || 1,
          sd = [(v[0] / n) * 0.8, (v[1] / n) * 0.8];
        if (x < -r * 3 || x > w + r * 3 || y < -r * 3 || y > h + r * 3) continue;
        X.globalAlpha = orbA;
        orb(x, y, Math.max(r, 1.8), b.k, sd);
        if (b.k === 'jupiter' && R > 5 && has_('B-05')) spr('z2', x - r * 1.5, y - r * 0.7, cl(R * 0.55, 3, 24));
        if (b.k === 'mars' && R > 7 && has_('B-04')) spr('z1', x + r * 1.9, y - r * 0.5, cl(R * 0.4, 3, 20));
      }
      if (z.trade > 0.02 && has_('B-05')) {
        const [a, b] = [pos['B-05'], pos['B-03']],
          m = [(a[0] + b[0]) / 2 + (b[1] - a[1]) * 0.28, (a[1] + b[1]) / 2 - (b[0] - a[0]) * 0.28 + 60 * kB * 0.1],
          f = (ez.t + 20) / 60,
          at = (u) => [0, 1].map((i) => (1 - u) * (1 - u) * a[i] + 2 * u * (1 - u) * m[i] + u * u * b[i]);
        ship(at, f, orbA * z.trade, '木星燃料', `在途 ${Math.round(f * 100)}%`, 'long');
      }
      const nA = ss(1.6, 1.95, S) * (1 - ss(2.4, 2.7, S)) * sA;
      hold(px_, py_, R * 2 + 6, R * 2 + 6);
      lab(BODY[HB], px_, py_, Math.max(R, 4), nA);
      for (const i of [4, 5, 3, 1, 7, 6, 0, 10]) {
        const p = pos[BODY[i].id];
        lab(BODY[i], p[0], p[1], Math.max((BODY[i].sz || 0.16) * R, 2.5), i === 10 ? nA * 0.9 : nA);
        sel(BODY[i].id, p[0], p[1], Math.max((BODY[i].sz || 0.16) * R, 2.5));
      }
      sel('B-03', px_, py_, R);
    }
    // 地月：月亮、棲地、在途的船
    const mA = ss(2.12, 2.42, S) * sA;
    if (mA > 0.01) {
      const m = moonPos(),
        mx = px_ + m[0] * R,
        my = py_ - m[1] * R,
        mr = R * 0.27;
      X.globalAlpha = mA * 0.5;
      X.strokeStyle = '#dcd6bd';
      X.lineWidth = 1.1;
      X.setLineDash([3, 5]);
      X.beginPath();
      const s = M.sun,
        n = Math.hypot(s[0], s[1]);
      for (let i = 0; i <= 64; i++) {
        const a = (i / 64) * TAU,
          x = px_ + 3 * R * (Math.cos(a) * s[0] + (Math.sin(a) * s[1]) / n),
          y = py_ - 3 * R * (Math.cos(a) * s[1] - (Math.sin(a) * s[0]) / n);
        i ? X.lineTo(x, y) : X.moveTo(x, y);
      }
      X.stroke();
      X.setLineDash([]);
      X.restore();
      X.save(); // 月亮可在行星前面
      if (!(m[2] < 0 && Math.hypot(m[0], m[1]) < 1)) {
        X.globalAlpha = mA;
        orb(mx, my, mr, 'moon', M.sun);
        lab(BODY[MOON], mx, my, mr, mA * ss(17, 30, R));
        sel('B-09', mx, my, mr);
      }
      const b = (ez.t / 11) * TAU - 7.6,
        hx = px_ + 1.62 * R * Math.cos(b),
        hy = py_ + 1.18 * R * Math.sin(b),
        hq = cl(R * 0.11, 2.4, 15);
      if (has_('B-10')) {
        X.globalAlpha = mA;
        spr('z0', hx, hy + hq * 0.5, hq * 0.95);
        lab(BODY[STA], hx, hy, hq, mA * ss(18, 34, R));
        sel('B-10', hx, hy, hq);
      }
      if (z.trade > 0.02 && has_('B-09')) {
        const q_ = Math.hypot(m[0], m[1]) || 1,
          ux = m[0] / q_,
          uy = -m[1] / q_,
          a = [px_ + ux * R * 1.03, py_ + uy * R * 1.03],
          c = [(a[0] + mx) / 2 - uy * R * 0.55, (a[1] + my) / 2 + ux * R * 0.55],
          at = (u) => [0, 1].map((i) => (1 - u) * (1 - u) * a[i] + 2 * u * (1 - u) * c[i] + u * u * [mx, my][i]),
          f = ((st.mode === 'day' ? ez.t : [9, 11, 13, 15][Q() % 4]) - 10) / 4;
        ship(
          at,
          f,
          mA * z.trade * ss(12, 26, R),
          '補給 100 公斤，2 人',
          f < 0 ? '還沒出發' : f < 1 ? `在途 ${Math.round(f * 100)}%` : '已抵達',
          'moon',
        );
      }
      if (z.alarm > 0.02 && has_('B-10') && oxy(st.t) < 30) {
        X.globalAlpha = mA * z.alarm * ss(14, 28, R);
        badge(hx, hy - hq - 14, 'oxy', false, 0);
      }
    }
    X.restore();
    X.save();
    if (R > 3) {
      const a = ss(0.86, 1, M.k) * ss(3, 16, R);
      const dx = M.sun[0] * R * 0.1,
        dy = -M.sun[1] * R * 0.1,
        g = X.createRadialGradient(px_ + dx, py_ + dy, R * 0.97, px_ + dx, py_ + dy, R * 1.24);
      g.addColorStop(0, 'rgba(120,188,236,.62)');
      g.addColorStop(0.3, 'rgba(84,150,214,.22)');
      g.addColorStop(1, 'rgba(60,120,190,0)');
      X.beginPath();
      X.rect(0, 0, w, h);
      X.moveTo(px_ + R, py_);
      X.arc(px_, py_, R * 0.997, 0, TAU);
      X.clip('evenodd');
      X.globalAlpha = a;
      X.fillStyle = g;
      X.beginPath();
      X.arc(px_ + dx, py_ + dy, R * 1.24, 0, TAU);
      X.fill();
    }
    X.restore();
    if (st.sel?.k === 's') {
      const [x, y] = q(st.sel.id);
      X.globalAlpha = dA;
      X.strokeStyle = '#fff';
      X.lineWidth = 2;
      X.beginPath();
      X.arc(x, y, st.sel.id ? 12 : sr + 10, 0, TAU);
      X.stroke();
      X.globalAlpha = 1;
    }
    // 急報往上彙總：站多遠都看得到同一件事在哪
    const n = urgent(),
      uA = z.alarm * (1 - ss(2.6, 2.9, S)) * sA;
    if (uA > 0.02 && n) {
      const y = py_ - Math.max(R, 10) - 24;
      X.globalAlpha = uA;
      badge(px_, y, 'flood', true, ph);
      text(`${S < 1.45 ? '太陽系' : '地球'}急報 ${n} 件`, px_, y - 27, 15.5, { ...NS, c: '#ffc2ad' });
      X.globalAlpha = 1;
    }
  }
  function ship(at, f, al, a, b, key) {
    if (al < 0.02) return;
    X.save();
    X.lineCap = 'round';
    X.globalAlpha = al;
    const line = (u0, u1) => {
      X.beginPath();
      for (let i = 0; i <= 26; i++) {
        const p = at(lerp(u0, u1, i / 26));
        i ? X.lineTo(...p) : X.moveTo(...p);
      }
      X.stroke();
    };
    f = cl(f);
    X.strokeStyle = '#f0d590';
    X.lineWidth = 1.8;
    X.setLineDash([3, 6]);
    line(f, 1);
    X.setLineDash([]);
    X.lineWidth = 2.8;
    if (f > 0) line(0, f);
    const p = at(f),
      q = at(Math.min(1, f + 0.02)),
      g = Math.atan2(q[1] - p[1], q[0] - p[0]);
    X.translate(...p);
    X.rotate(f < 1 ? g : 0);
    X.scale(1, Math.abs(g) > Math.PI / 2 && f < 1 ? -1 : 1);
    X.rotate(0.35);
    spr('z3', 0, 3, 11);
    X.restore();
    hold(p[0], p[1], 20, 18);
    const sx = key === 'moon' ? p[0] + (p[0] > w * 0.35 ? -80 : 80) : p[0],
      sy = key === 'moon' ? p[1] - 2 : p[1] - 28;
    say('ship' + key, sx, sy, 126, 32, al, () => {
      text(a, sx, sy - 8, 13.5, { ...NS, c: '#ffe9ae' });
      text(b, sx, sy + 8, 12.5, { ...NS, f: NUM, w: 500, c: '#e0d3a8' });
    });
  }

  /* ---------- 圖集：每個時代面貌一張，先載入眼前要用的 ---------- */
  const IM = {},
    STY = ['江南粉牆黛瓦', '北方磚院', '熱帶干欄', '草原氈帳', '高原石造', '旱地土坯', '海東木造'],
    LV = ['村', '鎮', '城', '都'];
  const LOOK = [
    ['聚落初起', '#b7a37c'],
    ['青銅夯土', '#c08a45'],
    ['鐵器磚瓦', '#8a8a56'],
    ['印刷商市', '#5f9a6c'],
    ['火器遠航', '#2f8a8c'],
    ['蒸汽工業', '#a24b38'],
    ['電力都會', '#4f78a8'],
    ['生態城市', '#86cbb0'],
  ];
  let SP = {},
    SM = {};
  const mips = (c) => {
    const o = [c];
    for (let i = 0; i < 3; i++) {
      const n = document.createElement('canvas');
      n.width = Math.ceil(c.width / 2);
      n.height = Math.ceil(c.height / 2);
      const x = n.getContext('2d');
      x.imageSmoothingQuality = 'high';
      x.drawImage(c, 0, 0, c.width, c.height, 0, 0, c.width / 2, c.height / 2);
      o.push((c = n));
    }
    return o;
  };
  // k：一個模型單位畫成幾像素
  function spr(key, x, y, k, c = X) {
    const s = SP[key],
      S = s && SM[s[7]];
    if (!S) return false;
    const f = k / s[6],
      L = cl(Math.floor(-Math.log2(f * dpr) + 0.3), 0, 3),
      q = 1 / (1 << L);
    c.drawImage(S[L], s[0] * q, s[1] * q, s[2] * q, s[3] * q, x - s[4] * f, y - s[5] * f, s[2] * f, s[3] * f);
    return true;
  }
  // 裝進半徑 r 的圓：用圖的實際外框算大小，所以不會超出格子
  function fit(key, x, y, r, c = X) {
    const s = SP[key];
    if (!s || !SM[s[7]]) return false;
    const f = r / (Math.hypot(s[2], s[3]) * 0.47);
    return spr(key, x + (s[4] - s[2] / 2) * f, y + (s[5] - s[3] / 2) * f, s[6] * f, c);
  }

  /* ---------- 長時段歷史：只有離散快照，不內插（同 history_timeline 的規則） ---------- */
  let H,
    SNAP = new Map();
  const NQ = 101;
  const yname = (y) => (y < 0 ? '前 ' + -y : '公元 ' + y) + ' 年',
    yat = (p) => {
      for (let i = 1; i < H.ax.length; i++) {
        const [a, b] = H.ax[i - 1],
          [c, d] = H.ax[i];
        if (p <= d) return lerp(a, c, (p - b) / (d - b));
      }
      return 3000;
    },
    qat = (y) => {
      let i = 0;
      while (i < NQ - 1 && H.Y[i + 1] <= y) i++;
      return i;
    };
  const Q = () => (st.mode === 'day' ? H.case : Math.floor(st.p + 1e-6)),
    YR = () => H.Y[Q()];
  const lostAt = (t, c, y) => {
    const L = LOSS[t]?.get(c);
    return !!L && L.some(([a, b]) => y >= a && y < b);
  };
  let LOSS = [];
  const used = (t, c, y) => y >= H.U[t][c] && !lostAt(t, c, y);
  const tstate = (t, c, y) => (used(t, c, y) ? 2 : y >= H.U[t][c] ? 3 : y >= H.K[t][c] ? 1 : 0); // 0 沒聽過、1 知道但造不出、2 用得起來、3 失傳
  // 面貌只看當地會什麼，不看年份
  const lookAt = (c, y) => {
    const u = (t) => used(t, c, y);
    return u(15) ? 7 : u(12) && u(11) ? 6 : u(9) ? 5 : u(7) && u(8) ? 4 : u(6) && u(5) ? 3 : u(3) && (u(5) || u(4)) ? 2 : u(1) ? 1 : u(0) ? 0 : -1;
  };
  const FRL = [
    [0.05, 0, 0],
    [0.2, 0.05, 0],
    [0.38, 0.13, 0.008],
    [0.5, 0.2, 0.02],
    [0.6, 0.26, 0.025],
    [0.72, 0.35, 0.05],
    [0.85, 0.5, 0.1],
    [0.85, 0.5, 0.1],
  ];
  const h01 = (a, b) => {
    const v = Math.sin(a * 127.1 + b * 311.7) * 43758.5453;
    return v - Math.floor(v);
  };
  function snap(q = Q()) {
    let S = SNAP.get(q);
    if (S) return S;
    const y = H.Y[q],
      n = D.P.length,
      own = new Int16Array(n),
      k = new Int8Array(n),
      v = new Int8Array(n),
      f = new Array(n),
      seat = new Set();
    for (let i = 0; i < n; i++) {
      const o = H.own[i];
      let w_ = 0;
      for (let j = 0; j < o.length && o[j] <= q; j += 2) w_ = o[j + 1];
      own[i] = w_;
      k[i] = lookAt(i, y);
    }
    for (const id in H.pol) {
      const c = H.pol[id].cap - 1;
      if (own[c] === +id) seat.add(c);
    }
    for (let i = 0; i < n; i++) {
      const F = FRL[Math.max(0, k[i])],
        r = G.rank[i];
      v[i] = seat.has(i) ? (k[i] >= 2 ? 3 : k[i] >= 1 ? 2 : 1) : r < F[2] ? 3 : r < F[1] ? 2 : r < F[0] ? 1 : 0;
      if (k[i] < 0) v[i] = 0;
      else if (EK && !seat.has(i)) v[i] = cl(v[i] + (grE(i, q) > 1.5) - (grE(i, q) < 0.55), 0, 3);
      const b = D.P[i].f;
      f[i] =
        q === H.case
          ? b
          : b === null && y < 1880
            ? null
            : Math.round((b ?? 80) * (0.42 + 1.1 * h01(i, q >> 1)) * (k[i] >= 5 ? 1.9 : k[i] >= 3 ? 1 : 0.8));
    }
    const C = D.C,
      ow = (a) => (a ? own[a - 1] : -1),
      mk = (r, c = false) => ({ r, p: pathOf(r, c) }),
      ids = [...new Set(own)].filter(Boolean).sort((a, b) => a - b),
      realm = {},
      lab = {};
    for (const id of ids) {
      const r = rings(C, (a) => ow(a) === id);
      realm[id] = { r, p: pathOf(r) };
      lab[id] = spine(id, own);
    }
    S = {
      q,
      y,
      own,
      k,
      v,
      f,
      seat,
      ids,
      realm,
      lab,
      outer: mk(C.filter((c) => c[0] && c[1] && ow(c[0]) !== ow(c[1])).map((c) => c.slice(2))),
      inner: mk(C.filter((c) => c[0] && c[1] && ow(c[0]) === ow(c[1])).map((c) => c.slice(2))),
      grp: {},
    };
    if (SNAP.size > 40) SNAP.delete(SNAP.keys().next().value);
    SNAP.set(q, S);
    return S;
  }
  // 同一類的縣併成一塊再填色
  const group = (S, key, fn) =>
    (S.grp[key] ??= (() => {
      const r = rings(D.C, (a) => a > 0 && fn(a - 1));
      return { r, p: pathOf(r) };
    })());
  // 國名沿著國土的長軸擺
  function spine(id, own) {
    const cap = H.pol[id].cap - 1,
      seen = new Set([own[cap] === id ? cap : own.indexOf(id)]),
      st_ = [...seen];
    while (st_.length)
      for (const j of G.adj[st_.pop()] || [])
        if (own[j] === id && !seen.has(j)) {
          seen.add(j);
          st_.push(j);
        }
    let W_ = 0,
      x = 0,
      y = 0;
    for (const i of seen) {
      const a = D.P[i].km,
        p = H.site[i];
      W_ += a;
      x += p[0] * a;
      y += p[1] * a;
    }
    x /= W_;
    y /= W_;
    let xx = 0,
      yy = 0,
      xy = 0;
    for (const i of seen) {
      const a = D.P[i].km / W_,
        p = H.site[i],
        u = p[0] - x,
        v = p[1] - y;
      xx += u * u * a;
      yy += v * v * a;
      xy += u * v * a;
    }
    let an = 0.5 * Math.atan2(2 * xy, xx - yy);
    const q = Math.sqrt(((xx - yy) / 2) ** 2 + xy * xy),
      l1 = Math.sqrt((xx + yy) / 2 + q),
      l2 = Math.sqrt(Math.max(0, (xx + yy) / 2 - q));
    if (Math.abs(an) > 0.95 && l1 < l2 * 1.9) an = 0;
    an = cl(an, -1.25, 1.25);
    return { x, y, an, L: l1 * 3.5 + 60, H: l2 * 3.2 + 50, n: seen.size };
  }
  const pname = (id, y = YR()) => {
    let s = '';
    for (const [a, b] of H.pol[id].n) if (y >= a) s = b;
    return s;
  };
  const home = (S = snap()) => {
    const a = [];
    for (let i = 0; i < S.own.length; i++) if (S.own[i] === 1) a.push(i);
    return a.length ? a : [H.pol[1].cap - 1];
  };
  const share = (t, S = snap()) => {
    const h_ = home(S),
      c = [0, 0, 0, 0];
    for (const i of h_) c[tstate(t, i, S.y)]++;
    return c.map((v) => v / h_.length);
  };
  const EV = () =>
    (G.ev ??= [
      ...[
        ...Object.values(LD?.born || {})
          .filter((b) => b.cause === 'names')
          .map((b) => [b.y, D.P[b.c].n + '從帳裡寫出文字']),

        [-240, '大衍併吞諸國'],
        [110, '造紙術出現'],
        [600, '大昭立國'],

        [1082, '青渡大水'],
        [1290, '雲朔汗國擴張'],
      ].map(([y, n]) => [y, n, 0]),
      [CU.std.y, CU.std.n, 2],
      [CU.hw.y, CU.hw.n, 2],
      ...CU.rev.map(([y, i]) => [y, lname(i) + '有人重新學', 2]),
      ...(TN
        ? [
            ...TN.W.filter(
              (w) =>
                w[2] === 0 &&
                ['bronze', 'iron', 'print', 'powder', 'test', 'laws', 'steam', 'rail', 'electric', 'quantum', 'net', 'eco', 'star'].includes(
                  TK[w[1]],
                ),
            ).map((w) => [w[0], tkEvT(w), 0]),
            ...TN.W.filter((w) => w[2]).map((w) => [w[0], tkEvT(w), 1]),
          ]
        : []),
      ...(DZ
        ? zAll()
            .filter(([, e]) => e.x)
            .slice(0, 9)
            .map(([, e]) => [e.y, `${zK(e)}，死了 ${zN(e.d)}`, 1])
        : []),
    ].sort((a, b) => a[0] - b[0]));

  /* ---------- 口語與文字：讀 culture.json，規則見 v0.11 的 E082 到 E087 ---------- */
  let CU, RX, HN;
  const rle = (a, q, w = 2) => {
    let j = -1;
    for (let i = 0; i < a.length && a[i] <= q; i += w) j = i;
    return j;
  };
  const langAt = (c, q) => {
      const a = CU.L[c],
        j = rle(a, q);
      return j < 0 ? -1 : a[j + 1];
    },
    biAt = (c, q) => {
      const a = CU.B[c],
        j = rle(a, q, 3);
      return j < 0 || a[j + 1] < 0 ? null : [a[j + 1], a[j + 2]];
    },
    lname = (i) => (i < 0 ? '' : D.P[CU.lang[i].c].n + (CU.lang[i].f < 1 ? '話' : '語'));
  const AP = new Map();
  // 套一條音變。規則和 generators/culture.py 相同，兩邊的結果要一樣
  function apply_(w_, r) {
    const k = w_ + r;
    let v = AP.get(k);
    if (v === undefined) {
      v = w_.replace(RX[r][0], RX[r][1]).replace(/([aiueo])\1+/g, '$1');
      if (v.length < 2 || !/[aiueo]/.test(v) || v.length > 8) v = w_;
      AP.set(k, v);
    }
    return v;
  }
  /* 方字區的語音：han.json。每縣在每個時間有一個狀態（收到哪些音變、走上哪種韻母），
     每個字在每個狀態的讀音已由 generators/han.py 算好，這裡只查表 */
  let TU,
    VSE,
    N0 = 0;
  const HI = new Map(),
    HG = Symbol();
  const hs = (c, q) => {
    const a = HN.s[c],
      j = rle(a, q);
    return j < 0 ? -1 : a[j + 1];
  };
  // 一個字在某縣某時的讀音：l 是層（0 上古、1 中古、2 走向某種方言、3 與那種方言今音相同、9 沒有上古構擬）
  function rd(ch, c, q) {
    const s = hs(c, q),
      i = HI.get(ch);
    if (s < 0 || i === undefined) return null;
    let k = HN.m[s].codePointAt(i) - 40;
    if (k > 51) k--;
    const v = HN.f[i][k],
      [b, t] = v.slice(1).split('|');
    return { l: +v[0], b, t, k: i * 100 + k };
  }
  const say_ = (r) => (!r ? '' : (r.l === 0 ? '*' : '') + (r.b || '—') + (r.t ? ' ' + r.t : '') + (r.l === 9 ? ' ?' : ''));
  // 多字詞連著唸：聲調只標在最後
  const spell = (w, c, q) => {
    const a = [...w].map((x) => rd(x, c, q)).filter(Boolean);
    return a.length ? (a.some((r) => r.l === 0) ? '*' : '') + a.map((r) => r.b || '—').join('.') : '';
  };
  // 一個字的來歷：[上古, 中古, 這裡這時]。mark 是現在走到哪一欄
  const lineage = (x, c, q) => {
    const i = HI.get(x),
      v = rd(x, c, q);
    if (!v) return null;
    const m = HN.mc[i],
      T_ = ['', '平', '上', '去', '入'];
    return {
      x,
      o: HN.oc[i] || '無構擬',
      m: m === '?' ? '還沒有' : m.replace(/[¹²³⁴]/, (d) => ' ' + T_['¹²³⁴'.indexOf(d) + 1]),
      n: v.l === 9 ? '—' : (v.l === 0 ? '*' : '') + v.b + (v.t ? ' ' + v.t : ''),
    };
  };
  // 那 12 個意思，當地用哪個字
  function wch(c, q) {
    const o = [...CU.con],
      a = HN.lx[c];
    for (let i = 0; i < a.length && a[i] <= q; i += 3) o[a[i + 1]] = a[i + 2];
    return o;
  }
  // 最近一次音變：哪一版發生、多了哪幾條
  function lastShift(c, q) {
    const a = HN.s[c],
      j = rle(a, q);
    if (j < 2 || a[j + 1] < 0 || a[j - 1] < 0) return null;
    const [m1, x1] = HN.st[a[j + 1]],
      [m0, x0] = HN.st[a[j - 1]],
      r = HN.rule.filter((_, i) => (m1 >> i) & 1 && !((m0 >> i) & 1)).map((v) => v);
    return { q: a[j], r, x: x1 !== x0 && x1 >= 0 ? HN.var[x1][1] : null };
  }
  const WD = new Map();
  // 某縣在某一版怎麼說那 12 個詞；root 是詞根編號，換過詞就不同根
  function words(c, q) {
    const key = c * 128 + q;
    let r = WD.get(key);
    if (r) return r;
    if (hs(c, q) >= 0) {
      const w = wch(c, q),
        a = w.map((x) => ([...x].length > 1 ? null : rd(x, c, q)));
      r = {
        f: a.map((v, i) => (v ? say_(v) : spell(w[i], c, q))),
        t: w.map((x) => 5000 + (HI.get(x[0]) ?? 0)),
        v: a.map((v, i) => (v ? v.k : (HI.get(w[i][0]) ?? 0) * 100 + (rd(w[i][0], c, q)?.k ?? 0))),
        w,
        h: HG,
      };
      if (WD.size > 6000) WD.clear();
      WD.set(key, r);
      return r;
    }
    let f = [...CU.proto[CU.F[c]]],
      t = f.map((_, i) => -1 - CU.F[c]);
    const a = CU.ch[c];
    let s = 0;
    for (let i = 0; i < a.length && a[i + 1] <= q; i += 2) if (a[i] < 0) s = i;
    for (let i = s; i < a.length && a[i + 1] <= q; i += 2) {
      const n = a[i];
      if (n < 0) {
        const o = words(-1 - n, a[i + 1]);
        f = [...o.f];
        t = [...o.t];
      } else if (n >= 100) {
        const k = CU.lex[(n - 100) * 2];
        f[k] = CU.lex[(n - 100) * 2 + 1];
        t[k] = n;
      } else for (let j = 0; j < f.length; j++) f[j] = apply_(f[j], n);
    }
    r = { f, t };
    if (WD.size > 6000) WD.clear();
    WD.set(key, r);
    return r;
  }
  // 外來詞：叫法跟著東西來，之後再跟著當地的音變走
  function loan(i, c, q) {
    const [t] = CU.tw[i],
      L = CU.loan[t];
    if (hs(c, q) >= 0 && L.s[c] >= 0 && L.q[c] <= q) return { w: spell(CU.tw[i][1], c, q), ch: CU.tw[i][1], src: L.s[c], own: L.o[c] };
    if (!L.w[c] || L.q[c] > q) return null;
    let v = L.w[c];
    const a = CU.ch[c];
    for (let j = 0; j < a.length && a[j + 1] <= q; j += 2) if (a[j] >= 0 && a[j] < 100 && a[j + 1] > L.q[c]) v = apply_(v, a[j]);
    return { w: v, src: L.s[c], own: L.o[c] };
  }
  // 用別種字母寫漢字音：先把音標併成那套字母有的音，和 generators/culture.py 的 adapt 相同
  let AX;
  const adapt = (s) => {
    AX ??= HN.ad.map(([a, b]) => [new RegExp(a, 'gu'), b]);
    for (const [a, b] of AX) s = s.replace(a, b);
    s = s
      .replace(/[^ptkbdgmnŋslrhwyaiueo]/gu, '')
      .replace(/([aiueo])\1+/g, '$1')
      .replace(/^([^aiueo])[^aiueowy]+/, '$1');
    if (!/[aiueo]/.test(s)) s += 'i';
    return (s.length > 1 ? s : 'h' + s).slice(0, 8);
  };
  const local = (c, q) => {
    const l_ = LO && cnl(c, q);
    if (l_) return l_;
    return sayPl(c, q);
  };
  /* ---------- 寫法：全部照 rules.js，表意和表音走同一條 ---------- */
  let MY = null; // 使用者自己的文字：{ p: 文字包, on: 代替第幾號文字 }
  const UN = {
    word: '一字記一詞',
    syllable: '一字記一個音節',
    abugida: '輔音帶元音記號',
    consonant: '只寫輔音',
    phone: '一字記一個音',
    feature: '拆成發音部位拼寫',
  };
  // 造字時的意符。鍵是符號，值是歸它管的字
  const SEM = Object.fromEntries(
    Object.entries({
      水: '汀汗汜江沅沙河洛津洲浦海淇淮渚渡渤渭湄湘溟溪漢漪潭澤瀛瀾灣川汽',
      山: '岡崑崖嶺嶼丘谷陵陂',
      土: '坊垣埠堡塔塘墟墨原',
      木: '朱東松柏桐梓椰橋',
      草: '芷荻葦蒼藥蘭',
      石: '砂硯碧磧磯玄',
      田: '里',
      日: '昭普朔陽',
      人: '伊儂公印嘉太娘',
      城: '國邑邦部關定安室寧屯',
      路: '道',
      雨: '雲電霜霧露',
      鳥: '鳴鶴鷺雁',
      金: '錦鐵',
      火: '赤丹黃',
      絲: '紅紙素網綾',
    }).flatMap(([k, v]) => [...v].map((c) => [c, k])),
  );
  const mcOf = (x) => (HN.mc[HI.get(x)] || '').replace(/[¹²³⁴?]/g, '');
  // 書寫：哪一套字、哪一個階段、一個符號記什麼。只看當地會什麼，官府統一字形是例外
  function script(c, y) {
    const e = CU.hw.c.includes(c),
      r0 = scr(c, y),
      f0 = r0.s,
      a = H.U[2][c],
      mine = MY && MY.on === f0,
      fam = mine ? 6 : f0,
      unit = mine ? MY.p.unit : r0.u;
    if (!used(2, c, y)) return { fam, unit, st: 0, lost: y >= a, two: null };
    const u = (t) => used(t, c, y);
    let s = 1;
    if (u(1) && y >= a + 280) s = 2;
    if (u(3) && y >= Math.max(H.U[3][c], a) + 120) s = 3;
    if ((y >= CU.std.y && CU.std.c.includes(c)) || (u(3) && y >= Math.max(H.U[3][c], a) + 800)) s = 4;
    if (y >= H.K[6][c]) s = 5;
    if (u(6)) s = 6;
    if (u(9)) s = 7;
    if (u(13)) s = 8;
    if (u(15) || u(16)) s = 9;
    return { fam, unit, st: s, lost: false, two: e && y >= CU.hw.y && !u(11) ? 0 : null };
  }
  // 現在的寫法照哪一版口語定的。和 generators/culture.py 的 refq 相同
  const RQ = new Map();
  function refq(c, q) {
    const k = c * 200 + q;
    let r = RQ.get(k);
    if (r !== undefined) return r;
    const y = H.Y[q],
      ch = CU.ch[c],
      a0 = H.U[2][c],
      pr = H.U[6][c];
    let ad = a0;
    for (let j = 0; j < ch.length; j += 2) if (ch[j] < 0 && ch[j + 1] <= q) ad = Math.max(ad, H.Y[ch[j + 1]]);
    for (const x of TU.sw[c]) if (x[0] <= y) ad = Math.max(ad, x[0]);
    const z = Rules.refYear(y, ad, pr <= y ? pr : null, CU.rf[c]);
    r = 0;
    for (let i = 0; i <= q; i++) if (H.Y[i] <= z) r = i;
    RQ.set(k, r);
    return r;
  }
  // 那 12 個詞：[是哪個詞, 音段]
  const WX = new Map();
  function wtext(c, q) {
    const k = c * 200 + q;
    let r = WX.get(k);
    if (r) return r;
    const w = words(c, q);
    r = w.w
      ? w.w.map((x) => [x, Rules.segs(adapt([...x].map((y) => rd(y, c, q)?.b || '').join('')))])
      : w.f.map((x, i) => [CU.con[i], Rules.segs(x)]);
    if (WX.size > 9000) WX.clear();
    WX.set(k, r);
    return r;
  }
  const gapOf = (c, q, unit = script(c, H.Y[q]).unit) => Rules.gap(unit, wtext(c, refq(c, q)), wtext(c, q));
  // 甲地寫的東西，乙地看得懂多少（千分比）。看乙地自己的寫法，也容許唸出來聽
  function legible(a, c, S) {
    const x = cult(S).sc[a],
      y = cult(S).sc[c];
    if (!x.st || !y.st || x.fam !== y.fam) return null;
    const t = wtext(a, refq(a, S.q));
    return Math.max(Rules.readable(x.unit, y.unit, t, wtext(c, refq(c, S.q))), Rules.readable(x.unit, y.unit, t, wtext(c, S.q)));
  }
  // 借漢字的音來拼別的話：每個音節找讀音最近的字
  let SYP;
  function borrowed(w) {
    if (!SYP) {
      SYP = { unit: 'syllable', signs: {} };
      const n = {};
      for (const x of [...HN.ch].slice(0, N0)) {
        const v = adapt(mcOf(x)),
          m = /^([^aiueo]?)([aiueo])/.exec(v),
          k = m && m[1] + m[2];
        if (mcOf(x) && k && (!(k in n) || v.length < n[k])) {
          n[k] = v.length;
          SYP.signs[k] = x;
        }
      }
    }
    return Rules.encode(SYP, [['', Rules.segs(w), '']])
      .map((t) => SYP.signs[t[0]] || '')
      .join('');
  }
  // 自己的表意文字要知道每個字的讀音和意思類別，才能借字、造字
  const mean = (s, c, q) => [...s].map((x) => [x, (c >= 0 && rd(x, c, q)?.b) || mcOf(x), SEM[x] || ''].join('|')).join(';');
  // 地名在當地怎麼寫：{ w: 要畫的詞, now: 現在怎麼唸, old: 照字該怎麼唸, q: 定在哪一版 }
  function writ(c, q, sc = script(c, H.Y[q])) {
    const rq = refq(c, q),
      n = cs(c, q);
    if (sc.fam === 6 && MY.p.unit === 'word') return { w: mean(n, c, rq), now: '', old: '', q: rq };
    if (sc.fam) return { w: local(c, rq), now: local(c, q), old: local(c, rq), q: rq };
    if (sc.unit === 'syllable') return { w: borrowed(local(c, rq)), now: local(c, q), old: local(c, rq), q: rq };
    return { w: n, now: '', old: '', q: rq };
  }
  const RDC = ['#7c3b3a', '#a8643f', '#c09a4c', '#9db06a', '#5fae86'];
  // 失傳以後讀得出什麼
  function lostTxt(c, S) {
    const q = cult(S).sc[c],
      kin = cult(S).sc.some((v) => v.fam === q.fam && v.st),
      d = Rules.decipher(q.unit, true, false, kin);
    return d.sense ? '拿別處同樣的字來比，還讀得懂' : d.sound ? '拼得出音，看不懂意思' : '字還在，沒人認得';
  }
  // 縣卡：寫法定在哪一年，和現在的口音差多少
  function fixRows(c, S, q) {
    const g = Math.round(gapOf(c, S.q, q.unit) / 10),
      w = writ(c, S.q, q),
      yr = yname(Math.round(H.Y[w.q])),
      R_ = [];
    if (q.unit === 'word' && q.fam && q.fam < 6) R_.push(['字和口語', '寫的是舊官府的話，念的是自己的話，整個拼法當記號']);
    else if (q.unit === 'word') {
      const a = wtext(c, w.q),
        b = wtext(c, S.q),
        i = a.findIndex((v, j) => v[0] !== b[j][0]);
      R_.push(['字和口語', i < 0 ? '沒有脫節。字記的是詞，音怎麼變都照用' : `脫節 ${g}%。寫「${a[i][0]}」，嘴上已經改說「${b[i][0]}」`]);
    } else {
      if (w.old && w.old !== w.now) R_.push(['寫的是', `${w.old}（${yr}的音）`], ['說的是', w.now]);
      R_.push(['字和口語', g ? `脫節 ${g}%` + (H.U[6][c] <= S.y ? '，印刷定住了寫法' : '') : '寫的就是說的']);
    }
    return R_;
  }
  function setMine(p, on) {
    MY = p && on >= 0 ? { p, on } : null;
    if (MY) {
      // 從最早用它的地方開始算磨損
      let b = 1e9;
      D.P.forEach((_, c) => {
        const x = TU.sw[c].find((v) => v[1] === on);
        if (x && x[0] < b) b = x[0];
      });
      Glyph.mine({ ...p, born: b > 9000 ? null : b });
    } else Glyph.mine(null);
    LC.clear();
    for (const S of SNAP.values()) S.cu = S.fe = null;
    dirty = true;
    if (st.sel) card();
    hud();
  }
  function cult(S = snap()) {
    Glyph.at(S.y);
    if (S.cu) return S.cu;
    const n = D.P.length,
      l = new Int16Array(n),
      sc = new Array(n);
    for (let i = 0; i < n; i++) {
      l[i] = langAt(i, S.q);
      sc[i] = script(i, S.y);
    }
    const ids = [...new Set(l)],
      cen = {};
    for (const id of ids) {
      const m = [];
      l.forEach((v, i) => v === id && m.push(i));
      const x = m.reduce((s, i) => s + H.site[i][0], 0) / m.length,
        y = m.reduce((s, i) => s + H.site[i][1], 0) / m.length;
      let b = m[0],
        d = 1e12;
      for (const i of m) {
        const e = (H.site[i][0] - x) ** 2 + (H.site[i][1] - y) ** 2;
        if (e < d) {
          d = e;
          b = i;
        }
      }
      cen[id] = [H.site[b][0], H.site[b][1], m.length];
    }
    return (S.cu = { l, sc, ids, cen });
  }
  const LFC = ['#c79a3a', '#7470b4', '#4f9d5e', '#b4567f', '#c98a54', '#3f8da6', '#8d7462'];
  const lcol = (i) => {
    const b = LFC[CU.lang[i].f],
      a = h01(i, 3);
    return a > 0.5 ? People.mix(b, '#fff0cc', (a - 0.5) * 0.85) : People.mix(b, '#231a14', (0.5 - a) * 0.8);
  };
  const WPA = [
      '#c79a3a',
      '#6f79b2',
      '#6b9a5c',
      '#b5644a',
      '#4a8f98',
      '#a2738f',
      '#a98d5a',
      '#5b7f6d',
      '#d0a878',
      '#8393a8',
      '#93a24e',
      '#8d5f4e',
      '#c98a8a',
      '#5f6f8f',
    ],
    wcol = (t) => WPA[(h01(t, 11) * WPA.length) | 0];

  /* ---------- 人物視角：站在哪一縣、是誰、看得多遠 ---------- */
  const R0 = 13;
  let DAYS = { k: '' };
  const KM = [101, 130]; // 驛馬一日幾公里：有鐵器、有紙。用 1082 年洪水案例的 72 縣校準
  // 消息要走幾日：走路、驛馬、海船、鐵路、電報，看兩端會什麼
  function days(c = st.at, q = Q()) {
    const rw = window.Roadway?.on() ? Roadway : null,
      k = c + '|' + q + (rw ? 'r' : '');
    if (DAYS.k === k) return DAYS.d;
    const y = H.Y[q],
      n = D.P.length,
      d = new Float32Array(n).fill(1e9);
    if (q === H.case && c === D.vp - 1) {
      D.P.forEach((p, i) => (d[i] = p.d));
    } else {
      const nb = (G.nb ??= (() => {
        const o = D.P.map(() => []),
          add = (a, b, w_, sea, r = -1) => {
            o[a].push([b, w_, sea, r]);
            o[b].push([a, w_, sea, r]);
          },
          km = (a, b) => {
            const [x, y_] = H.site[a],
              [u, v] = H.site[b],
              la = ((90 - (((y_ + v) / 2) * 180) / 16384) * Math.PI) / 180;
            return Math.hypot((x - u) * Math.cos(la), y_ - v) * 1.223;
          };
        for (const i in G.adj) for (const j of G.adj[i]) if (+i < j) add(+i, j, km(+i, j) * 1.5, 0);
        H.road.forEach((r, i) => add(r[0], r[1], km(r[0], r[1]) * 1.2, 1, i));
        for (const t of D.T) if (t.s) add(t.id[0] - 1, t.id.at(-1) - 1, km(t.id[0] - 1, t.id.at(-1) - 1) * 1.15, 2);
        return o;
      })());
      const sp = D.P.map((_, i) =>
          used(13, i, y)
            ? 1e7
            : used(11, i, y)
              ? 1e5
              : used(10, i, y)
                ? 560
                : used(9, i, y)
                  ? 260
                  : used(6, i, y)
                    ? KM[1]
                    : used(3, i, y)
                      ? KM[0]
                      : used(1, i, y)
                        ? 34
                        : 24,
        ),
        sea = D.P.map((_, i) => (used(8, i, y) ? 170 : used(4, i, y) ? 60 : 0)),
        Hq = [[0, c]],
        done = new Uint8Array(n);
      d[c] = 0;
      while (Hq.length) {
        let b = 0;
        for (let i = 1; i < Hq.length; i++) if (Hq[i][0] < Hq[b][0]) b = i;
        const [dd, i] = Hq[b];
        Hq[b] = Hq.at(-1);
        Hq.pop();
        if (done[i]) continue;
        done[i] = 1;
        if (dd > 40) continue;
        for (const [j, w_, t, r] of nb[i]) {
          // 路壞了，驛馬也快不起來；好走的大道和以前校準的一樣快
          const v = t === 2 ? Math.min(sea[i], sea[j]) : Math.min(sp[i], sp[j]) * (t ? (rw && sp[i] < 300 ? rw.pace(r, y) : 1) : 0.6);
          if (!v) continue;
          const e = dd + w_ / v;
          if (e < d[j]) {
            d[j] = e;
            Hq.push([e, j]);
          }
        }
      }
    }
    // 鄰縣的人會自己走過來，再早的年代也聽得到隔壁的事
    if (q !== H.case || c !== D.vp - 1) for (const j of G.adj[c] || []) d[j] = Math.min(d[j], 8);
    DAYS = { k, d };
    return d;
  }
  const reach = () => (used(2, st.at, YR()) ? R0 : 8); // 沒有文字時，口信走遠了就不可靠
  const age = (k) => (st.role ? days()[k - 1] : D.P[k - 1].d),
    known = (k) => !st.role || days()[k - 1] <= reach();
  const nknown = () => days().reduce((s, d) => s + (d <= reach()), 0);
  // 這個人最遠能把地圖拉到哪一層
  function smin() {
    if (!st.role || !H) return 0;
    const y = YR(),
      u = (t) => used(t, st.at, y);
    return u(16) ? 0 : u(14) ? 1.7 : u(8) || u(9) || u(11) ? 3 : u(2) ? 3.92 : 4.45;
  }
  const WHY = () => {
    const m = smin();
    return m > 4.2
      ? '他走過的地方就這麼大，還沒有天下圖'
      : m > 3.5
        ? '這時的人還沒見過整顆地球'
        : m > 2
          ? '還沒有人上過太空'
          : '還沒有人去過別的恆星';
  };
  let toastT = 0;
  function toast(t, act, fn) {
    const e = $('#toast');
    e.innerHTML = '<span></span>' + (act ? '<button></button>' : '');
    e.firstChild.textContent = t;
    if (act) {
      e.lastChild.textContent = act;
      e.lastChild.onclick = () => {
        e.hidden = true;
        fn();
      };
    }
    e.hidden = false;
    clearTimeout(toastT);
    toastT = setTimeout(() => (e.hidden = true), 5200);
  }
  // 全知以本國河谷為準；主君坐在所在國的都城；其他人就在選定的縣
  function seat() {
    const o = H && st.role === 1 ? snap().own[st.base] : 0;
    st.at = !st.role ? D.vp - 1 : o ? H.pol[o].cap - 1 : st.base;
  }
  const barred = () => toast(WHY(), '切到全知', () => setRole(0));
  function setRole(r, at, own) {
    st.mine = own ? 1 : 0; // 用正在過的那個人的眼睛看（live.js）
    if (at !== undefined) st.base = at;
    st.role = r;
    seat();
    $('#toast').hidden = true;
    st.sel = null;
    card();
    sync();
    if (cam.s < smin()) fly({ s: smin() + 0.25, u: H.site[st.at][0] / T16, v: (H.site[st.at][1] / T16) * 2 });
    who();
  }
  // 目前這個人；全知時用本國主君的時代決定介面材質
  // 任何一縣、任何一年的某個人
  const personAt = (c, r, y) => {
    const S = snap(qOf(y)),
      o = S.own[c],
      a = r === 1 && o ? H.pol[o].cap - 1 : c;
    return Object.assign(People.person(a, r, y, { look: S.k[a], sty: D.P[a].y, fam: CU.F[a] > 0, col: r === 1 && o ? RC[o] : undefined }), { l3: 1, y });
  };
  function me(q = Q()) {
    const S = snap(q),
      c = st.at,
      r = st.role || 1,
      o = S.own[c];
    const p = People.person(c, r, S.y, { look: S.k[c], sty: D.P[c].y, fam: CU ? CU.F[c] > 0 : 0, col: r === 1 && o ? RC[o] : undefined });
    Object.assign(p, { l3: 1, y: S.y });
    return st.role && st.mine && window.Live ? Live.me(p, S.y) : p;
  }
  const eraOf = () => Math.max(0, snap().k[st.at]);
  // 當地曆法：同一年的另一種叫法，換曆不換時間
  const GZ = (y) => {
      const n = ((((y > 0 ? y : y + 1) - 4) % 60) + 60) % 60;
      return '甲乙丙丁戊己庚辛壬癸'[n % 10] + '子丑寅卯辰巳午未申酉戌亥'[n % 12] + '年';
    },
    NH = ['霽蒼嵐澄暮朗穹岫皎榛', '原野湛川穗序渚霖岑翊']; // 刻意不用真實年號的字
  function cal(k = eraOf(), y = YR()) {
    const S = snap(),
      o = S.own[st.at];
    if (k <= 0) return `${me().name}活過的第 ${Skin.han(me().age)} 個冬天`;
    if (k > 4) return st.mode === 'day' ? '' : k > 6 ? '曆法：公元與軌道日並用' : '曆法：公元';
    if (!o) return GZ(y);
    const c = H.pol[o].cap - 1,
      p = People.person(c, 1, y, { look: S.k[c], sty: 0 }),
      n = y - p.since + 1;
    if (k === 1) return `${pname(o, y)}君在位第${Skin.han(n)}年`;
    const a = (h01(p.seed, 4) * 10) | 0,
      b = (h01(p.seed, 9) * 10) | 0;
    return `${NH[0][a]}${NH[1][b]}${n === 1 ? '元' : Skin.han(n)}年，${GZ(y)}`;
  }

  /* ---------- 介面：材質跟著所在地的時代，內容跟著人，儀器跟著科技 ---------- */
  const LIT = (r, s) => s > 0 && (r < 3 || (r === 3 ? s > 4 : s > 6));
  function stats() {
    const S = snap(),
      c = st.at,
      k = S.k[c],
      o = S.own[c],
      p = D.P[c],
      cu = cult(S),
      y = S.y,
      pp = (i) => folks(i, y),
      mine = [];
    S.own.forEach((v, i) => v === o && o && mine.push(i));
    const have = H.tech.filter((_, t) => used(t, c, y)).length,
      f = S.f[c] ?? 60;
    if (!st.role) {
      const w_ = cu.sc.filter((s) => s.st).length;
      const T_ = MK ? tribes(S).L.length : 0;
      if (T_ > 20)
        return [
          ['部落', T_, 260],
          ['國家', S.ids.length, 21],
          ['口語', cu.ids.length, 60],
          ['有文字', Math.round((w_ / 573) * 100), 100, '%'],
        ];
      return [
        ['國家', S.ids.length, 21],
        ['口語', cu.ids.length, 60],
        ['有文字', Math.round((w_ / 573) * 100), 100, '%'],
        ['面貌', new Set(S.k).size, 8, '種'],
      ];
    }
    if (st.mine && window.Live?.mine()?.hs) return Live.mine().hs.map(([n, v, u]) => [n, v, 0, u]); // 他自己的，不是這一縣的平均
    if (st.role === 1)
      return [
        ['縣', mine.length || 1, 60],
        ['人口', mine.reduce((s, i) => s + pp(i), 0) || pp(c), 6e8],
        ['存糧', Math.round(mine.reduce((s, i) => s + (S.f[i] ?? 60), 0) / Math.max(1, mine.length)) || f, 180, '日'],
        ['識字縣', mine.filter((i) => cu.sc[i].st).length, Math.max(1, mine.length)],
      ];
    if (st.role === 2)
      return [
        ['存糧', f, 180, '日'],
        ['人口', pp(c), 9e6],
        ['通消息', nknown(), 573, '縣'],
        ['會的事', have, 17, '項'],
      ];
    if (st.role === 3) {
      const L = new Set();
      days().forEach((d, i) => d <= reach() && L.add(cu.l[i]));
      return [
        ['走得到', nknown(), 573, '縣'],
        ['路上的話', L.size, 40, '種'],
        ['糧價', Math.round(9600 / Math.max(12, f)), 400],
        ['岔路', H.road.filter((r) => r[0] === c || r[1] === c).length, 8, '條'],
      ];
    }
    return [
      ['家裡', 3 + Math.round(h01(c, S.q) * 5), 9, '人'],
      ['田', [6, 12, 20, 24, 26, 34, 60, 40][Math.max(0, k)], 80, '畝'],
      ['存糧', Math.round(f * (0.5 + h01(c, 7) * 0.5)), 180, '日'],
      ['會的事', have, 17, '項'],
    ];
  }
  // 同一件事，每種人看到的說法不同；事件編號相同
  function issues() {
    const S = snap(),
      c = st.at,
      y = S.y,
      r = st.role,
      A = [],
      cu = cult(S),
      flood_ = st.mode === 'day' ? heard(st.t) : S.q === H.case,
      add = (k, id, n, d, go_) => A.push({ k, id, n, d, go: go_ });
    if (flood_ && (!r || known(D.vp)))
      add(
        'water',
        'E-1082-08',
        '青渡大水',
        [
          '漢水上游暴雨，洪峰第 16 日到青渡。',
          '青渡請求放糧、修堤。各縣存糧要先盤點。',
          c === D.vp - 1 ? '洪峰第 16 日到。要不要築堤，今天就得定。' : '上游放水的消息傳到了，先看自己的河。',
          '漢水停航，走水路的貨都卡在上渡。',
          '低處的秧田會先泡水，糧要搬上高處。',
        ][r],
        () => {
          Object.assign(st, { mode: 'day', lens: 'water', t: NOW });
          fly({ s: 5, u: G.vc[0], v: G.vc[1] + 0.004 });
        },
      );
    const f = S.f[c];
    if (r && f !== null && f < 34)
      add(
        'food',
        'F-' + (c + 1),
        '糧快見底',
        [, '都城存糧只剩 ', '本縣存糧只剩 ', '糧價要漲，本地存糧只剩 ', '家裡和村裡的糧只夠 '][r] + f + ' 日。',
        () => {
          st.lens = 'people';
          flyHome(4.9);
        },
      );
    const lo = H.tech.map((t, i) => [t.n, i]).filter(([, i]) => tstate(i, c, y) === 3);
    if (r && lo.length)
      add(
        'lost',
        'L-' + lo[0][1],
        '失傳：' + lo[0][0],
        r === 4 ? `老人說從前有人會${lo[0][0]}，現在沒有了。` : `這裡曾經會${lo[0][0]}，會做的人散了，東西也壞了。`,
        () => {
          st.lens = 'tech';
          st.tech = lo[0][1];
          flyHome(4.4);
        },
      );
    const kn = H.tech.map((t, i) => [t.n, i]).filter(([, i]) => tstate(i, c, y) === 1);
    if (r && kn.length) {
      const [n, i] = kn.at(-1);
      add(
        'know',
        'T-' + i,
        '聽說過' + n,
        [, '有人獻過圖樣，但缺材料和會做的人。', '公文裡提過，本縣造不出來。', '外地見過成品，這裡沒人會做。', '路過的人說過，沒見過實物。'][r],
        () => {
          st.lens = 'tech';
          st.tech = i;
          flyHome(4.4);
        },
      );
    }
    if (r) {
      const q0 = Math.max(0, S.q - 1),
        a = script(c, H.Y[q0]),
        b = cu.sc[c];
      if (a.st !== b.st || a.fam !== b.fam)
        add(
          'word',
          'W-' + S.q,
          b.lost ? '沒人認得舊字了' : b.fam !== a.fam ? '官府頒了新字' : '字換了寫法：' + Glyph.nm(b.fam, b.st)[0],
          b.lost ? '石頭上還有字，讀的人沒有了。' : LIT(r, b.st) ? '新的寫法學得會，嘴上說的話沒有變。' : '告示換了樣子，還是得請人讀。',
          () => {
            st.lens = 'word';
            flyHome(4.6);
          },
        );
      const rf = CU.rf[c].filter((v) => v <= S.y && S.y - v < 60).at(-1);
      if (rf)
        add('word', 'F-' + rf, '官府改了拼寫', '字照現在的口音重寫，老一輩要重新學。嘴上說的話沒有動。', () => {
          st.lens = 'word';
          st.sel = { k: 'p', id: st.at + 1 };
          sync();
          flyHome(4.7);
        });
      const sh = lastShift(c, S.q);
      if (sh && sh.r.length && S.y - H.Y[sh.q] < 90)
        add('talk', 'N-' + c + '-' + sh.q, '老人和小孩口音不同了', `${sh.r[0][1]}：${sh.r[0][3]}。`, () => {
          st.lens = 'word';
          st.word = 6;
          st.sel = { k: 'p', id: st.at + 1 };
          sync();
          flyHome(4.7);
        });
      const bi = biAt(c, S.q);
      if (bi && bi[1] >= 30 && r > 1)
        add('talk', 'S-' + bi[0], '年輕人改說' + lname(bi[0]), `會說的人約 ${bi[1]}%。會兩種話的人，人口仍只算一次。`, () => {
          st.lens = 'word';
          flyHome(4.6);
        });
    } else {
      const n = TN?.W.find((w) => w[2] && w[0] > tkLast(S) && w[0] <= S.y) || TN?.W.find((w) => w[0] > tkLast(S) && w[0] <= S.y);
      if (n)
        add(
          n[2] === 1 ? 'lost' : 'know',
          'K-' + n[1] + n[0],
          tkEvT(n),
          n[2] === 1 ? `${tkWho([0, 7, n[4], n[5]])}，${n[6] ? '只剩下書' : '書也沒有留下'}。` : TKN[TK[n[1]]].why + '。',
          () => tkGo(n),
        );
    }
    return A.slice(0, 4);
  }
  const flyHome = (s) => fly({ s: Math.max(s, smin()), u: H.site[st.at][0] / T16, v: (H.site[st.at][1] / T16) * 2 });
  const IC = {
    water: 'M12 3.5c4 5 5.6 7.6 5.6 10.4a5.6 5.6 0 0 1-11.2 0c0-2.800 1.600-5.400 5.600-10.400z',
    food: 'M12 21V9M12 12.500c-3.600 0-5.400-1.800-5.400-4.500 3.600 0 5.400 1.800 5.400 4.500zM12 12.500c3.600 0 5.400-1.800 5.400-4.500-3.600 0-5.400 1.800-5.400 4.500zM12 18c-3.200 0-5-1.500-5-4 3.200 0 5 1.500 5 4zM12 18c3.200 0 5-1.500 5-4-3.200 0-5 1.500-5 4z',
    lost: 'M7 3h10v5c0 2-2 3-5 4 3 1 5 2 5 4v5H7v-5c0-2 2-3 5-4-3-1-5-2-5-4zM4 4l16 16',
    know: 'M12 3a6 6 0 0 1 3.500 10.800V16h-7v-2.200A6 6 0 0 1 12 3zM9.500 19h5M10.500 21.500h3',
    word: 'M5 4h14M12 4v16M7 9c0 6 5 9 11 11M17 9c0 6-5 9-11 11',
    talk: 'M4 5h16v11h-9l-4 4v-4H4zM8 9h8M8 12.500h5',
  };
  let hudK = '',
    maskT = 0;
  function hud() {
    if (!H || !CU) return;
    const S = snap(),
      k = eraOf(),
      r = st.role,
      p = me(),
      o = S.own[st.at],
      key = [S.q, r, st.at, st.mode, st.mode === 'day' ? Math.floor(st.t) : 0, window.Live?.key()].join();
    Skin.apply($('#app'), k, r ? (r === 1 && o ? RC[o] : People.ROLE[r].c) : GOLD);
    $('#hp').innerHTML = Skin.clock(k, st.play);
    if (key === hudK) return;
    hudK = key;
    // 國徽
    {
      const c = $('#rc'),
        q = Math.min(2, devicePixelRatio || 1);
      c.width = 36 * q;
      c.height = 44 * q;
      const X0 = X;
      X = c.getContext('2d');
      X.scale(q, q);
      const t_ = tbi(st.at, Q());
      if (o) shield(18, 20, 14, o, 1);
      else if (t_ >= 0) totem(18, 21, 14, t_, Q());
      else {
        X.strokeStyle = Skin.PAL[k].dim;
        X.lineWidth = 2;
        X.setLineDash([3, 3]);
        X.beginPath();
        X.arc(18, 21, 13, 0, 7);
        X.stroke();
      }
      X = X0;
    }
    $('#rn').textContent = r ? cn(st.at) : '天下';
    $('#ra').textContent = r
      ? o
        ? pname(o)
        : tbi(st.at, Q()) >= 0
          ? tbN(tbi(st.at, Q()))
          : '沒有國家'
      : o === 1
        ? '本國 ' + pname(1)
        : o
          ? '青渡屬' + pname(o)
          : tbi(D.vp - 1, Q()) >= 0
            ? '青渡屬' + tbN(tbi(D.vp - 1, Q()))
            : '本國未立';
    $('#res').innerHTML = stats()
      .map(([n, v, m, u = '']) => {
        const [t, g] = r && !st.mine ? Skin.num(v, k, m) : [Skin.big(v), ''],
          s = t + (u && !(r && k < 1 && !st.mine) ? u : '');
        return `<div role="img" aria-label="${n} ${Math.round(v)}${u}"><i>${n}</i><b${s.length > (k < 4 && r ? 3 : 4) ? ' class="s"' : ''}>${s}</b>${g}</div>`;
      })
      .join('');
    const A = (G.is = issues());
    $('#al').innerHTML = A.map(
      (a, i) =>
        `<button data-i="${i}" class="${a.k}" aria-label="${a.n}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${IC[a.k]}"/></svg></button>`,
    ).join('');
    // 像框
    const c = $('#fc'),
      q = Math.min(2, devicePixelRatio || 1),
      s = c.clientWidth || 96;
    c.width = c.height = Math.round(s * q);
    const C = c.getContext('2d'),
      nx = r ? People.person(p.c, p.role, p.until + 0.5, { look: S.k[st.at], sty: D.P[st.at].y, fam: CU.F[st.at] > 0, col: p.col }) : null;
    if (nx) nx.age = Math.max(16, p.next.age);
    Skin.medal(
      C,
      k,
      c.width,
      (x, w_) => (r ? People.draw(x, p, w_) : eye(x, w_, k)),
      nx && !p.elect && !p.life && p.next?.sure !== false ? (x, w_) => People.draw(x, nx, w_) : null,
      r ? cl((S.y - p.since) / (p.until - p.since)) : null,
    );
    $('#fn b').textContent = r ? p.name : '全知';
    $('#fn i').textContent = r ? `${p.title}，${p.age} 歲` : '點這裡換成人';
    $('#face').setAttribute('aria-label', r ? `${p.title}${p.name}，打開人物` : '全知視角，打開人物');
    if (!$('#pp').hidden) who();
    if (r) {
      clearTimeout(maskT);
      maskT = setTimeout(mask, 90); // 拖動時先不換遮罩，停下來再換
    }
  }
  // 全知的像：一顆看著地球的眼
  function eye(C, w_, k) {
    const p = Skin.PAL[k];
    C.save();
    C.scale(w_ / 100, w_ / 100);
    const g = C.createRadialGradient(50, 48, 6, 50, 48, 62);
    g.addColorStop(0, '#2f6c86');
    g.addColorStop(1, '#0a1a24');
    C.fillStyle = g;
    C.fillRect(0, 0, 100, 124);
    for (let i = 0; i < 46; i++) {
      C.fillStyle = `rgba(250,240,210,${0.25 + h01(i, 1) * 0.6})`;
      C.fillRect(h01(i, 2) * 100, h01(i, 3) * 100, 1.1, 1.1);
    }
    const q = C.createRadialGradient(43, 40, 3, 50, 48, 24);
    q.addColorStop(0, '#bfe4d8');
    q.addColorStop(0.45, '#3f8f9c');
    q.addColorStop(1, '#0e3448');
    C.fillStyle = q;
    C.beginPath();
    C.arc(50, 48, 21, 0, 7);
    C.fill();
    C.fillStyle = '#93b36c';
    C.fill(new Path2D('M36 40q6 -10 16 -9q8 2 5 7q-3 2 -4 7q-6 2 -8 7q-8 -2 -9 -12zM56 50q8 -3 11 3q-3 9 -9 12q-5 -5 -2 -15z'));
    C.strokeStyle = '#f0d58e';
    C.lineWidth = 3;
    C.lineJoin = 'round';
    C.stroke(new Path2D('M8 50Q50 6 92 50Q50 92 8 50Z'));
    C.lineWidth = 1.4;
    for (let i = -3; i < 4; i++) C.stroke(new Path2D(`M${50 + i * 11} ${26 - Math.abs(i) * -2.6}L${50 + i * 13.5} ${13 + Math.abs(i) * 3.4}`));
    C.restore();
  }
  // 看得到的範圍畫成遮罩，交給著色器蓋上「未知」
  function mask() {
    const k = st.at + '|' + Q();
    if (G.mk === k || !draw3) return;
    G.mk = k;
    const a = document.createElement('canvas'),
      x = a.getContext('2d'),
      all = nknown() > 540;
    a.width = 512;
    a.height = 256;
    x.fillStyle = all ? '#fff' : '#000';
    x.fillRect(0, 0, 512, 256);
    if (!all) {
      x.scale(512 / T16, 512 / T16);
      x.fillStyle = x.strokeStyle = '#fff';
      x.lineWidth = 170;
      x.lineJoin = 'round';
      D.P.forEach((_, i) => {
        if (known(i + 1)) {
          x.fill(G.prov[i].p, 'evenodd');
          x.stroke(G.prov[i].p);
        }
      });
    }
    draw3.tex('known', a);
    dirty = true;
  }

  /* ---------- 人物面板 ---------- */
  /** 人物面板。不給 T 就是現在換成的那個人；給 T（縣、身分、年）就看那一個人 */
  function who(e = $('#pp'), T = null) {
    const S = T ? snap(qOf(T.y)) : snap(),
      r = T ? T.r : st.role,
      p = T ? personAt(T.c, T.r, T.y) : me(),
      c = T ? p.c : st.at,
      k = Math.max(0, S.k[c]),
      cu = cult(S),
      sc = cu.sc[c],
      bi = biAt(c, S.q),
      u = (t) => used(t, c, S.y),
      car = u(13) ? '網路，當下就到' : u(11) ? '電報與電話，當日到' : u(10) ? '火車送信' : u(8) ? '驛馬和海船' : u(2) ? '驛馬帶信' : '人走路帶口信',
      o = S.own[c];
    const rows = r
      ? [
          ...(tbi(c, S.q) >= 0 ? [['部落', `${tbN(tbi(c, S.q))}，徽記是${picN(tbP(tbi(c, S.q), S.q))}`]] : []),
          ['說的話', lname(cu.l[c]) + (bi && bi[1] >= 20 ? `，也有人說${lname(bi[0])}` : '')],
          [
            '讀的字',
            sc.lost
              ? '舊字失傳，沒人認得'
              : !sc.st
                ? '沒有文字，靠記性'
                : `${Glyph.FAM[sc.fam][0]}，${Glyph.nm(sc.fam, sc.st)[0]}${LIT(r, sc.st) ? '' : '（不識字，請人讀）'}`,
          ],
          ...(p.sur ? [['姓', p.sur]] : []),
          ...(p.why ? [['名字', p.why]] : []),
          ['消息', car],
          ['看得到', `${nknown()} 縣，${reach()} 日內傳得到的地方`],
          ...(p.heir ? [['怎麼接的', p.heir.say]] : []),
          [p.elect ? '前任' : p.prev?.rel || '上一代', p.prev ? p.prev.name : '不詳'],
          [p.elect ? '下一任' : '接手的人', p.elect ? '尚未選出' : p.next?.sure === false ? '還沒有定' : p.next ? `${p.next.rel}${p.next.name}，${p.next.age} 歲` : '還沒有定'],
        ]
      : [
          ['看得到', '全部的縣、全部的年代、全部的尺度'],
          ['不能做', '下令。全知只供觀察，不能借給角色用'],
        ];
    e.innerHTML = `<button class="x" aria-label="關閉">×</button><div class="hd"><canvas class="bust"></canvas><div><canvas class="nm" role="img"></canvas><h2></h2><p class="t"></p><p class="g"></p></div></div>
<div class="rs" role="group" aria-label="${T ? '同一個地方的人' : '換人看'}">${People.ROLE.map((q, i) => `<button data-r="${i}" aria-pressed="${i === r}"><canvas></canvas>${i ? People.TITLE[q.id][k] : q.n}</button>`).join('')}</div>
<p class="n"></p>${r ? `<ul class="tr">${p.traits.map((t) => `<li>${t}</li>`).join('')}</ul><div class="sk">${p.skill.map(([n, v]) => `<div><i>${n}</i><b>${r && k < 2 ? '' : v}</b><s style="--v:${v / 19}"></s></div>`).join('')}</div>` : ''}<dl>${rows.map(() => '<dt></dt><dd></dd>').join('')}</dl><p class="f">人物全部虛構，由種子算出。換人不會改動世界。</p>`;
    e.querySelector('h2').textContent = r ? p.name : '全知';
    e.querySelector('h2').classList.toggle('vh', !!r && sc.st > 0 && !sc.fam);
    e.querySelector('.t').textContent = r ? `${p.title}，${cn(c)}，${p.age} 歲` : '旁觀者';
    e.querySelector('.g').textContent = r
      ? p.elect
        ? `任期第 ${Math.max(1, S.y - p.since + 1)} 年`
        : p.heir
          ? `${p.heir.reg ? '還沒成年，有人代管' : `在位第 ${Math.max(1, S.y - p.since + 1)} 年`}${o && r === 1 ? '，' + pname(o) + '之主' : ''}`
          : `第 ${p.g + 1} 代${o && r === 1 ? '，' + pname(o) + '之主' : ''}`
      : '';
    e.querySelector('.n').textContent = People.ROLE[r].d + '。';
    e.querySelectorAll('dt').forEach((q, i) => (q.textContent = rows[i][0]));
    e.querySelectorAll('dd').forEach((q, i) => (q.textContent = rows[i][1]));
    const q = Math.min(2, devicePixelRatio || 1),
      b = e.querySelector('.bust'),
      w_ = b.clientWidth || 104;
    b.width = w_ * q;
    b.height = w_ * 1.2 * q;
    r ? People.draw(b.getContext('2d'), p, b.width) : eye(b.getContext('2d'), b.width, k);
    const n = e.querySelector('.nm'),
      nw = n.clientWidth || 200;
    n.width = nw * q;
    n.height = 40 * q;
    const C = n.getContext('2d');
    C.scale(q, q);
    if (r && sc.st) {
      const nat = sc.fam === 6 && MY.p.unit === 'word' ? mean(p.name, -1, S.q) : local((c * 7 + p.g * 3) % 573, S.q),
        col = Skin.PAL[k].acc;
      if (sc.fam) {
        const z = Glyph.size(nat, sc.fam),
          tb = Glyph.pack(sc.fam).dir === 'ttb',
          sz = tb ? Math.min(22, nw / z[1]) : Math.min(30, nw / z[0]);
        if (tb) {
          C.translate(0, 20);
          C.rotate(-Math.PI / 2);
          Glyph.script(C, nat, sc.fam, 0, (z[1] * sz) / 2 + 2, sz, sc.st, { c: col });
        } else Glyph.script(C, nat, sc.fam, (z[0] * sz) / 2 + 2, 20, sz, sc.st, { c: col });
      } else Glyph.text(C, p.name, (p.name.length * 33) / 2 + 2, 20, 31, sc.st, { c: col });
      n.setAttribute('aria-label', '用當地文字寫的名字');
    } else n.hidden = true;
    e.querySelectorAll('.rs canvas').forEach((z, i) => {
      z.width = z.height = 46 * q;
      const x = z.getContext('2d');
      x.beginPath();
      x.arc(23 * q, 23 * q, 23 * q, 0, 7);
      x.clip();
      const a = i === 1 && o ? H.pol[o].cap - 1 : c;
      i
        ? People.draw(x, personAt(a, i, S.y), 46 * q)
        : eye(x, 46 * q, k);
    });
    e.querySelector('.x').onclick = () => {
      e.hidden = true;
      $('#face').setAttribute('aria-expanded', 'false');
    };
    e.querySelector('.rs').onclick = (v) => {
      const t = v.target.closest('button');
      if (t) T && +t.dataset.r ? Shell.person({ c: T.c0 ?? c, r: +t.dataset.r, y: T.y }) : setRole(+t.dataset.r);
    };
    window.Live?.who(e, r, p, T);
    window.Shell?.who(e, r, p, T);
  }
  /* ---------- 圖像與文明：讀 images.json。一張圖是一串部件，每次改變都有原因；規則見 IMAGE_RULES.md ---------- */
  let IMG_;
  const NM = 6,
    IT = new Map();
  // 某縣某圖在某一版的樣子：v 部件、s 每個部件的源頭、n 每個部件是哪一次改變帶來的
  function imgv(c, m, q) {
    const k = (c * NM + m) * 128 + q;
    let r = IT.get(k);
    if (r !== undefined) return r;
    const a = IMG_.at[c][m];
    if (!a || a[0] > q) r = null;
    else {
      if (a[1] < 0) {
        const v = IMG_.proto[m][CU.F[c]];
        r = { v: [...v], s: v.map(() => CU.F[c]), n: v.map(() => -1) };
      } else {
        const o = imgv(a[1], m, a[0] - 1);
        r = { v: [...o.v], s: [...o.s], n: [...o.n] };
      }
      const L = IMG_.log[c][m];
      for (let i = 0; i < L.length && L[i] <= q; i += 6) {
        const e = IMG_.inv[L[i + 1]],
          p = e[1] >> 3;
        r.v[p] = e[1] & 7;
        r.s[p] = e[6];
        r.n[p] = L[i + 1];
      }
    }
    if (IT.size > 40000) IT.clear();
    IT.set(k, r);
    return r;
  }
  // 做圖的工具：和書寫同一套編號，但不必識字
  function pst(c, y) {
    const u = (t) => used(t, c, y),
      z = H.U[3][c];
    if (u(15) || u(16)) return 9;
    if (u(13)) return 8;
    if (u(9)) return 7;
    if (u(6)) return 6;
    if (y >= H.K[6][c] && u(3)) return 5;
    if (u(3) && ((u(5) && y >= z + 400) || y >= z + 800)) return 4;
    if (u(3) && y >= z + 120) return 3;
    if (u(1)) return 2;
    return u(0) && y >= H.U[0][c] + 600 ? 1 : 0;
  }
  const FAR = () => IMG_.far,
    shares = (s, n = 7) => {
      const o = new Array(n).fill(0);
      for (const x of s) o[x]++;
      return o.map((x) => Math.floor((x * 1000) / Math.max(1, s.length)));
    };
  // 一個地方算哪個文明：圖佔六成、字佔四成，沒有文字只看圖。和 image_rules_candidate.belongs 相同
  function civ(c, q) {
    const P_ = [];
    for (let m = 0; m < NM; m++) {
      const p = imgv(c, m, q);
      if (p) P_.push(shares(p.s));
    }
    const a = FAR().map((_, i) => Math.floor(P_.reduce((s, x) => s + x[i], 0) / P_.length)),
      e = script(c, H.Y[q]),
      f = e.fam === 6 ? MY.on : e.fam;
    const z = e.st ? [IMG_.sco[f], ...(e.two !== null ? [IMG_.sco[e.two]] : [])] : [];
    return z.length ? a.map((x, i) => Math.floor((x * 6 + Math.floor((4000 * z.filter((v) => v === i).length) / z.length)) / 10)) : a;
  }
  function civs(S) {
    return (S.cv ??= (() => {
      const all = D.P.map((_, c) => civ(c, S.q)),
        main = all.map((a) => a.indexOf(Math.max(...a))),
        two = all.map((a, c) => {
          const b = a.map((x, i) => (i === main[c] ? -1 : x)),
            i = b.indexOf(Math.max(...b));
          return b[i] >= 300 ? i : -1;
        });
      return { all, main, two };
    })());
  }
  const REAL = { 鱷頭: '鱷魚', 象頭: '大象', 獅頭: '獅子', 獅臉: '獅子', 眼斑翎: '孔雀', 掌葉: '棕櫚', 船: '大船' },
    prt = (m, e) => IMG_.motifs[m].parts[e >> 3],
    opt = (m, e) => prt(m, e).o[e & 7],
    CK = (i) => IMG_.cause[i][0];
  // 把一次改變的憑據說成一句話
  function why(k, r, c, q, m, e, via) {
    const n = (i) => cn(i),
      T_ = Picture.TOOL[r?.stage ?? 0][0];
    switch (k) {
      case 'tool':
        return r.stage > 1 ? `這裡的作坊會「${T_}」了，做得出「${opt(m, e)}」` : '做了好幾代，手藝夠了，越做越講究';
      case 'copy':
        return `離最近的作坊 ${r.far} 個縣，${r.lit ? '書上沒寫這一處' : '這裡沒有書'}，說不出它的意思，抄著抄著就省掉了`;
      case 'local': {
        const o = prt(m, e).o[r.seen];
        return `這裡沒人見過真的${REAL[o] || o}，畫成身邊有的樣子`;
      }
      case 'text':
        return r.my
          ? `${yname(r.book)}，${n(r.at)}把圖寫進書裡，多寫了這一樣。照書畫的人越來越多`
          : `書上寫得明白（${yname(r.book)}，${n(r.at)}），照書改`;
      case 'misread':
        return r.how === 'sign'
          ? `隸書抄本把「${r.a}」少寫一筆，成了「${r.b}」，照錯的書畫了下去`
          : `「${r.a}」${r.x} 和「${r.b}」${r.y} 唸起來太像，讀書的人弄混了`;
      case 'pun':
        return r.x === r.y
          ? `「${r.a}」和「${r.b}」在這裡唸起來一樣（${r.x}），畫出來取「${r.mean}」的意思`
          : `「${r.a}」${r.x} 和「${r.b}」${r.y} 唸起來很像，取「${r.mean}」的意思`;
      case 'sign':
        return {
          日: '「日」字本來就是太陽的圖變來的，識字的人把字畫回圖裡',
          壽: '「壽」是吉祥話，字形又好看，識字的人把字當成圖案',
          餘: '「魚」和「餘」同音，識字的人乾脆把「餘」字寫進圖裡',
        }[r.ch];
      case 'tale': {
        const f = LO.fact[r.tale];
        return `這裡都在講「${f.n}」，${r.how === 'b' ? '名字又聽成別的' : r.how === 'who' ? '故事裡的人已經成了神' : '說是怪物做的'}，畫的人就照著故事改`;
      }
      case 'revive':
        return `書印得多了，有人照${yname(r.old)}的古物復原`;
      case 'lost':
        return `${r.event}，會做的人散了，做不出原來的樣子`;
      case 'decree':
        return `${yname(r.y)}${pname(r.realm, r.y)}規定：都城畫五爪，別處畫四爪`;
      case 'unify':
        return `${yname(r.y)}${r.event}，圖也照都城${via >= 0 ? n(via) : ''}的官樣`;
      case 'realm':
        return `這裡歸了${pname(r.realm, H.Y[q])}，改用都城${via >= 0 ? n(via) : ''}的樣子`;
      case 'faith':
        return `蓮燈信仰${via >= 0 ? '從' + n(via) : ''}傳來，帶來「${opt(m, e)}」`;
      case 'seen':
        return r.event === '看到照片' ? '照片傳到這裡，大家看到真的獅子' : '恆原送來活獅，畫工親眼看過';
    }
    return '';
  }
  /* 一張圖的來歷，從源頭到 q。每項：q 年、b 之前、a 之後、part、text 原因、sub 憑據、go 可以跳去看的 [縣, 版本] */
  function roots(c, m, q) {
    const a = IMG_.at[c][m];
    if (!a || a[0] > q) return [];
    const R_ = [],
      n = (i) => cn(i);
    if (a[1] < 0) R_.push({ k: 'root', c, q: 0, a: imgv(c, m, 0).v, t: `${FAR()[CU.F[c]]}最早的樣子`, s: '那時大家畫的都一樣' });
    else {
      R_.push(...roots(a[1], m, a[0] - 1));
      // 沿路一站一站傳來、中間沒有改過，就併成一段
      const o = R_.at(-1),
        j = o.k === 'come';
      if (j) R_.pop();
      const f = j ? o.f : a[1],
        h_ = j ? o.h + 1 : 1,
        y0 = j ? o.y0 : a[0];
      R_.push({
        f,
        h: h_,
        y0,
        k: 'come',
        c,
        q: a[0],
        a: imgv(c, m, a[0]).v,
        t: `從${n(f)}傳到${n(c)}`,
        w:
          (IMG_.faith[c][0] <= H.Y[a[0]] && IMG_.faith[c][1] === a[1] ? '跟著蓮燈信仰來' : '沿著鄰縣和道路來') +
          (h_ > 1 ? `，走了 ${h_} 站${H.Y[a[0]] > H.Y[y0] ? `、約 ${H.Y[a[0]] - H.Y[y0]} 年` : ''}` : ''),
        s: `在那以前，${n(c)}沒有人畫${IMG_.motifs[m].n}`,
      });
    }
    const L = IMG_.log[c][m];
    for (let i = 0; i < L.length && L[i] <= q; i += 6) {
      const [y, d, via, s0, ci, ri] = L.slice(i, i + 6),
        e = IMG_.inv[d],
        k = CK(ci),
        big = IMG_.cause[ci][2],
        p = e[1] >> 3,
        b = [...R_.at(-1).a],
        v = [...b],
        o = prt(m, e[1]);
      v[p] = e[1] & 7;
      const rt = k === 'text' && R_.some((r) => r.p !== undefined && r.a[p] === v[p]) ? IMG_.ref[ri] : null, // 以前有過，是改回來
        w = rt ? `拿${yname(rt.book)}的書對過，改了回來` : k === 'learn' ? `跟${n(via)}學的` : why(k, IMG_.ref[ri], c, y, m, e[1], via),
        up =
          k === 'learn'
            ? `源頭在${yname(H.Y[e[2]])}的${n(e[3])}：${why(CK(e[4]), IMG_.ref[e[5]], e[3], e[2], m, e[1], -1).replaceAll('這裡', '那裡')}`
            : '',
        ag = Math.round((H.Y[y] - H.Y[s0]) / 30);
      R_.push({
        k,
        c,
        q: y,
        b,
        a: v,
        p,
        t: `${o.n}：${o.o[b[p]]}　→　${o.o[v[p]]}`,
        w,
        s: [up, big ? '夠大的事，不用等三代' : `${yname(H.Y[s0])}開始，過了 ${ag} 代才改`].filter(Boolean).join('。'),
        big,
        go: k === 'learn' ? [e[3], e[2]] : null,
      });
    }
    return R_;
  }
  // 地圖上的小圖。一格畫面最多新畫幾張，其餘下一格再補，拖時間才不會頓
  let PB = 0;
  function pin(c, m, q, x, y, px, ring) {
    const p = imgv(c, m, q);
    if (!p) return false;
    const k = Math.round(px * dpr);
    if (!Picture.has(m, p.v, pst(c, H.Y[q]), k, ring)) {
      if (PB <= 0) {
        dirty = true;
        X.fillStyle = 'rgba(28,20,12,.45)';
        X.beginPath();
        X.roundRect(x - px / 2, y - px / 2, px, px, px * 0.14);
        X.fill();
        return true;
      }
      PB--;
    }
    X.drawImage(Picture.icon(m, p.v, pst(c, H.Y[q]), k, { ring }), x - px / 2, y - px / 2, px, px);
    return true;
  }
  const RING = '#f3e3b6';
  // 同一個樣子的縣歸成一群，遠看時每群畫一張
  function herds(S, m) {
    return (
      (S.hd ??= {})[m] ??
      (S.hd[m] = (() => {
        const g = new Map();
        D.P.forEach((_, c) => {
          const p = imgv(c, m, S.q);
          if (!p) return;
          const k = p.v.join();
          g.has(k) ? g.get(k).push(c) : g.set(k, [c]);
        });
        return [...g.values()]
          .map((L) => {
            const x = L.reduce((s, i) => s + H.site[i][0], 0) / L.length,
              y = L.reduce((s, i) => s + H.site[i][1], 0) / L.length;
            return [
              L.reduce((a, b) => ((H.site[a][0] - x) ** 2 + (H.site[a][1] - y) ** 2 < (H.site[b][0] - x) ** 2 + (H.site[b][1] - y) ** 2 ? a : b)),
              L.length,
            ];
          })
          .sort((a, b) => b[1] - a[1]);
      })())
    );
  }
  function civSpots(S) {
    return (S.cs ??= FAR()
      .map((_, h) => {
        const L = civs(S).main.flatMap((v, c) => (v === h ? [c] : []));
        if (L.length < 3) return null;
        const x = L.reduce((s, i) => s + H.site[i][0], 0) / L.length,
          y = L.reduce((s, i) => s + H.site[i][1], 0) / L.length;
        return [
          L.reduce((a, b) => ((H.site[a][0] - x) ** 2 + (H.site[a][1] - y) ** 2 < (H.site[b][0] - x) ** 2 + (H.site[b][1] - y) ** 2 ? a : b)),
          L.length,
          h,
        ];
      })
      .filter(Boolean));
  }
  // 縣卡上的圖：左邊是上一個樣子，右邊是現在
  function diptych(cv, c, m, q) {
    const R_ = roots(c, m, q),
      W = cv.clientWidth || 260,
      z = Math.min(2, devicePixelRatio || 1),
      P_ = Skin.PAL[eraOf()],
      L = R_.filter((r) => r.p !== undefined).at(-1),
      b = Math.min(116, W / 2 - 17),
      hh = b + 20;
    cv.style.height = hh + 'px';
    cv.width = W * z;
    cv.height = hh * z;
    const x = cv.getContext('2d');
    x.scale(z, z);
    x.textAlign = 'center';
    x.font = `500 12.5px ${NUM}`;
    x.fillStyle = P_.dim;
    const put = (v, t, X_, s, l) => {
      x.drawImage(Picture.icon(m, v, t, Math.round(s * z), { ring: P_.line, r: 0.12 }), X_ - s / 2, (b - s) / 2, s, s);
      x.fillText(l, X_, b + 15);
    };
    if (L) {
      const o = R_[R_.indexOf(L) - 1];
      put(L.b, pst(c, H.Y[Math.max(0, L.q - 1)]), W / 2 - b / 2 - 13, b * 0.86, '以前');
      put(L.a, pst(c, H.Y[q]), W / 2 + b / 2 + 7, b, yname(H.Y[q]));
      x.strokeStyle = P_.acc;
      x.lineWidth = 2.4;
      x.lineCap = x.lineJoin = 'round';
      x.stroke(new Path2D(`M${W / 2 - 9} ${b / 2}h9m-4 -4l4 4l-4 4`));
      void o;
    } else if (R_.length) put(R_.at(-1).a, pst(c, H.Y[q]), W / 2, b, yname(H.Y[q]));
    return R_;
  }
  // 溯源：從現在一路追回源頭
  let TR = null;
  // 時間或圖案一換，溯源跟著換；離開圖像就收起來
  function retrace() {
    if ($('#tr').hidden || !TR) return;
    if (TR[1]?.[0] === 't') {
      if (!tkOn()) $('#tr').hidden = true;
      else if (TR[2] !== Q() || TR[3] !== st.nd) trace(TR[0], 't');
      return;
    }
    if (TR[1]?.[0] === 'z') {
      if (st.lens !== 'alarm' || !hzOn()) $('#tr').hidden = true;
      else if (TR[1] !== 'z' + st.dz || TR[2] !== Q()) trace(TR[0], 'z' + st.dz);
      return;
    }
    if (TR[1]?.[0] === 'e') {
      if (st.lens !== 'trade' || st.mode === 'day' || TR[1] !== 'e' + (st.ec === 'm' || st.ec === 'l' ? st.ec : 's')) $('#tr').hidden = true;
      else if (TR[2] !== Q()) trace(TR[0], TR[1]);
      return;
    }
    if (st.lens !== 'word' || st.img === null || (st.img < 0 && st.img > -4) || st.img === -9 || st.mode === 'day') $('#tr').hidden = true;
    else if (TR[1] !== st.img || TR[2] !== Q()) trace(TR[0], st.img);
  }
  // 選到的那一顆要看得到
  let SEEN = '';
  function seen(k) {
    if (k === SEEN || $('#words').hidden) return;
    SEEN = k;
    requestAnimationFrame(() => {
      const w = $('#words'),
        b = w.querySelector('[aria-pressed=true]');
      if (b && (b.offsetLeft < w.scrollLeft || b.offsetLeft + b.offsetWidth > w.scrollLeft + w.clientWidth))
        w.scrollLeft = b.offsetLeft - (w.clientWidth - b.offsetWidth) / 2;
    });
  }
  function trace(c, m, box = $('#tr')) {
    TR = [c, m, Q(), st.nd];
    if (typeof m === 'string') return m[0] === 't' ? traceTech(c, box) : m[0] === 'z' ? traceHaz(c, box) : traceEcon(c, m[1], box);
    if (m === -10) return traceTongue(c, box);
    if (m >= 20) return traceTale(c, m - 20, box);
    if (m === -4) return traceCul(c, box);
    if (m === -5) return tracePlace(c, box);
    if (m === -6) return traceMark(c, box);
    if (m === -7) return traceLedger(c, box);
    if (m === -8) return traceTurn(c, box);
    if (m <= -20) return traceVerse(c, box, -20 - m);
    const q = Q(),
      R_ = roots(c, m, q).reverse(),
      n = R_.filter((r) => r.p !== undefined).length;
    box.hidden = false;
    box.scrollTop = 0;
    const E = (t, p, k) => {
      const e = document.createElement(t);
      if (p) e.textContent = p;
      if (k) e.className = k;
      return e;
    };
    const hd = E('div', '', 'hd'),
      ol = E('ol'),
      x = E('button', '×', 'x');
    hd.append(x);
    x.setAttribute('aria-label', '關閉');
    x.onclick = () => (box.hidden = true);
    hd.append(
      E('h2', `${cn(c)}的${IMG_.motifs[m].n}`),
      E('p', n ? `從源頭到${yname(H.Y[q])}，改過 ${n} 次。每一次都有原因。` : `到${yname(H.Y[q])}還沒改過。`),
    );
    const z = Math.min(2, devicePixelRatio || 1);
    for (const r of R_) {
      const li = E('li', '', r.big ? 'big' : ''),
        v = document.createElement('canvas'),
        d = E('div');
      v.width = v.height = 74 * z;
      v.setAttribute('role', 'img');
      v.setAttribute('aria-label', `${yname(H.Y[r.q])}的樣子`);
      v.getContext('2d').drawImage(Picture.icon(m, r.a, pst(r.c, H.Y[r.q]), Math.round(74 * z), { r: 0.14 }), 0, 0);
      d.append(E('b', r.q ? yname(H.Y[r.q]) : '源頭'), E('span', r.t));
      if (r.w) d.append(E('p', r.w + '。'));
      if (r.s) d.append(E('small', r.s + '。'));
      if (r.q || r.go) {
        const g = E('button', r.go ? `去看${D.P[r.go[0]].n}那時的樣子` : '回到那一年', 'g');
        g.onclick = () => {
          box.hidden = true;
          const [i, j] = r.go || [r.c, r.q];
          st.mode = 'year';
          st.play = false;
          setP(j);
          const was = st.img;
          st.lens = 'word';
          st.img = m;
          if (was === null) chips();
          st.sel = { k: 'p', id: i + 1 };
          const s = H.site[i];
          fly({ s: Math.max(4.7, smin()), u: s[0] / 32768, v: (s[1] / 32768) * 2 - 0.012 });
          sync();
          card();
        };
        d.append(g);
      }
      li.append(v, d);
      ol.append(li);
    }
    box.replaceChildren(hd, ol);
  }
  // 縣卡的文字列
  function picRows(c, m, S) {
    const p = imgv(c, m, S.q);
    if (!p) return [['圖', `這裡還沒有人畫過${IMG_.motifs[m].n}`]];
    const R_ = roots(c, m, S.q),
      L = R_.filter((r) => r.p !== undefined).at(-1),
      a = shares(p.s)
        .map((v, i) => [v, i])
        .filter((v) => v[0])
        .sort((x, y) => y[0] - x[0]);
    return [
      ['畫法', Picture.TOOL[pst(c, S.y)][0]],
      ...(L
        ? [
            ['改了', L.t.replace('　→　', ' → ')],
            ['原因', `${yname(H.Y[L.q])}，${L.w}`],
          ]
        : [['改了', '從源頭到現在都沒改過']]),
      [
        '來自',
        a
          .slice(0, 3)
          .map(([v, i]) => `${FAR()[i]} ${Math.round(v / 10)}%`)
          .join('、'),
      ],
    ];
  }
  function civRows(c, S) {
    const a = civs(S).all[c],
      e = cult(S).sc[c],
      o = a
        .map((v, i) => [v, i])
        .filter((v) => v[0] >= 50)
        .sort((x, y) => y[0] - x[0]);
    return [
      [
        '文明',
        o
          .slice(0, 3)
          .map(([v, i]) => `${FAR()[i]} ${Math.round(v / 10)}%`)
          .join('、'),
      ],
      ['文字', e.st ? Glyph.FAM[e.fam][0] + '，源頭' + FAR()[IMG_.sco[e.fam === 6 ? MY.on : e.fam]] : e.lost ? '失傳，現在只看圖' : '還沒有，只看圖'],
      ['口語', lname(cult(S).l[c])],
      ['國家', S.own[c] ? pname(S.own[c]) : '沒有'],
    ];
  }
  // 縣卡上的六張小圖
  function gallery(cv, c, q) {
    const W = cv.clientWidth || 260,
      z = Math.min(2, devicePixelRatio || 1),
      s = (W - 12) / 3 - 4,
      P_ = Skin.PAL[eraOf()],
      hh = s * 2 + 14;
    cv.style.height = hh + 'px';
    cv.width = W * z;
    cv.height = hh * z;
    const x = cv.getContext('2d');
    x.scale(z, z);
    for (let m = 0; m < NM; m++) {
      const p = imgv(c, m, q),
        X_ = 6 + (m % 3) * (s + 4) + 1,
        Y_ = 5 + Math.floor(m / 3) * (s + 4);
      if (p) x.drawImage(Picture.icon(m, p.v, pst(c, H.Y[q]), Math.round(s * z), { r: 0.12 }), X_, Y_, s, s);
      else {
        x.strokeStyle = P_.dim;
        x.setLineDash([4, 4]);
        x.strokeRect(X_ + 2, Y_ + 2, s - 4, s - 4);
        x.setLineDash([]);
        x.fillStyle = P_.dim;
        x.font = `500 13px ${NUM}`;
        x.textAlign = 'center';
        x.fillText('沒有' + IMG_.motifs[m].n, X_ + s / 2, Y_ + s / 2 + 4);
      }
    }
  }
  /* ---------- 人數與變化速度：cr 是每縣每版「講同一種話、互相往來」的人數，2 的 k/3 次方 ---------- */
  const folk = (c, q) => Math.round(2 ** ((CU.cr[c].charCodeAt(q) - 35) / 3)),
    fast = (c, q) => Rules.pace(folk(c, q)),
    // 某縣某年的人口：各地區的漲落用 HYDE 3.2，縣的比例用示範世界（以 1082 年為準）
    folks = (c, y) => {
      const L = CU.pi[CU.F[c]];
      let i = 1;
      while (i < H.Y.length - 1 && H.Y[i] < y) i++;
      const t = cl((y - H.Y[i - 1]) / (H.Y[i] - H.Y[i - 1]));
      return Math.round(
        (D.P[c].p || 60) *
          Math.exp(lerp(Math.log(L[i - 1]), Math.log(L[i]), t)) *
          (EK ? 2 ** ((lerp(EK.gr[c].charCodeAt(i - 1), EK.gr[c].charCodeAt(i), t) - 60) / 24) : 1) *
          (dentZ(c, y) / 1000),
      );
    },
    big = (n) =>
      n >= 1e8
        ? `${+(n / 1e8).toPrecision(2)} 億`
        : n >= 1e4
          ? `${+(n / 1e4).toPrecision(2)} 萬`
          : n >= 1000
            ? `${Math.round(n / 100) * 100} `
            : `${n} `,
    FST = ['#efe3c4', '#e0bd82', '#cb9150', '#a9612f', '#74341c'],
    fbin = (v) => (v >= Rules.P.TOP - 30 ? 4 : v >= 2300 ? 3 : v >= 1700 ? 2 : v >= 1100 ? 1 : 0),
    times = (v) => (v / 1000).toFixed(1) + ' 倍' + (v >= Rules.P.TOP - 30 ? '，到上限了' : '');
  function paceRows(c, S) {
    const n = folk(c, S.q),
      a = CU.ch[c],
      R_ = [
        ['口語', lname(cult(S).l[c])],
        ['互相往來', `約 ${big(n)}人講這種話`],
        ['變得多快', times(fast(c, S.q))],
        ['本縣人口', D.P[c].p === null && S.y < 1880 ? '沒有紀錄' : `約 ${big(folks(c, S.y))}人`],
      ];
    // 最近一次跟鄰居借詞：人少的地方舊詞丟得快
    let j = -1;
    for (let i = 0; i < a.length && a[i + 1] <= S.q; i += 2) if (a[i] >= 100 && CU.br[a[i] - 100] !== undefined) j = i;
    if (j >= 0)
      R_.push([
        '借來的詞',
        `${yname(H.Y[a[j + 1]])}，「${CU.con[CU.lex[(a[j] - 100) * 2]]}」改說 ${CU.lex[(a[j] - 100) * 2 + 1]}，借自${D.P[CU.br[a[j] - 100]].n}`,
      ]);
    return R_;
  }
  let CLN = 'word';
  const chips = () => {
    const b = (w, t, k = '') => `<button data-w="${w}"${k ? ` class="${k}"` : ''}>${t}</button>`;
    CLN = st.lens;
    if (st.lens === 'road') {
      $('#words').innerHTML = Roadway.MODES.map(([k, n]) => b('rd' + k, n, 's')).join('');
      return;
    }
    if (st.lens === 'clim') {
      $('#words').innerHTML = Clim.MODES.map(([k, n]) => b('cm' + k, n, 's')).join('') + Clim.slide() + b('cm+', '改氣候', 's');
      return;
    }
    if (st.lens === 'tech') {
      $('#words').innerHTML =
        b('tkT', '科技樹', 's') +
        b('tk<', '‹ 上一件', 's') +
        b('tk>', '下一件 ›', 's') +
        b('tkm', '怎麼想事情', 's') +
        b('tkf', '忘掉多少', 's') +
        b('tk', '時代的樣子', 's');
      return;
    }
    if (st.lens === 'alarm') {
      $('#words').innerHTML =
        b('dz<', '‹ 上一場', 's') +
        b('dz>', '下一場 ›', 's') +
        [
          ['n', '大災'],
          ['w', '少掉的人'],
          ['q', '地震'],
          ['v', '火山'],
          ['s', '颱風'],
          ['f', '洪水'],
          ['d', '乾旱'],
          ['p', '瘟疫'],
          ['t', '買賣'],
          ['k', '國家'],
          ['g', '擋得住嗎'],
          ['', '警訊'],
        ]
          .map(([k, t]) => b('dz' + k, t, 's'))
          .join('');
      return;
    }
    if (st.lens === 'trade') {
      $('#words').innerHTML = [
        ['', '商路'],
        ['s', '買賣'],
        ['m', '錢'],
        ['l', '聯盟'],
        ['w', '換到的東西'],
        ['c', '賺到的錢'],
        ['g', '長大'],
      ]
        .map(([k, t]) => b('ec' + k, t, 's'))
        .join('');
      return;
    }
    $('#words').innerHTML =
      grpOf(st.img) === 3
        ? b('t', '回文字', 's') + b('y', '改口', 's') + b('a', '口音', 's') + b('x', '換字', 's') + VSE.poem.map((p, i) => b('p' + i, p.n)).join('')
        : grpOf(st.img) === 2
          ? b('t', '回文字', 's') +
            b('f', '信仰', 's') +
            b('k', '文化', 's') +
            b('n', '地名', 's') +
            b('o', '部落', 's') +
            b('l', '帳', 's') +
            LO.fact.map((f, i) => b('e' + i, f.n)).join('')
          : grpOf(st.img) === 0
            ? b('', '語言分布', 's') +
              b('y', '改口', 's') +
              b('a', '口音', 's') +
              b('g', '詩', 's') +
              b('x', '換字', 's') +
              b('s', '傳說', 's') +
              b('f', '信仰', 's') +
              b('k', '文化', 's') +
              b('n', '地名', 's') +
              b('o', '部落', 's') +
              b('l', '帳', 's') +
              b('i', '圖像', 's') +
              b('c', '文明', 's') +
              b('v', '變得多快', 's') +
              b('r', '誰看得懂', 's') +
              ['水', '山', '河', '城', '雨', '人', '田', '日', '火', '雲', '母', '路', '鐵', '紙', '火藥', '汽', '電', '網']
                .map((c, i) => b(i, c, i > 11 ? 'b' : ''))
                .join('')
            : b('t', '回文字', 's') + b('c', '文明', 's') + IMG_.motifs.map((m, i) => b('m' + i, m.n)).join('');
  };
  /* ---------- 傳說、信仰、文化：讀 lore.json。事實不改，改的是各地怎麼講；規則見 LORE_RULES.md ---------- */
  let LO;
  const NO_ = 10, // 前十種是信仰，後面每件事各一座祠
    grpOf = (i) => (i !== null && i <= -20 ? 3 : i === null || i < -1 ? 0 : i >= 20 ? 2 : 1),
    isT = () => st.img !== null && (st.img >= 20 || st.img < -2),
    TT = new Map();
  const last5 = (a, q) => {
    let i = -1;
    while (i + 5 < a.length + 0 && a[i + 1] <= q) i += 5;
    return i < 0 ? null : a.slice(i - 4, i + 1);
  };
  // 某縣某事在某一版的講法：v 七個部件、nm 名字、b 聽成的詞、w 併進哪件事、g 說是誰的旨意
  function told(c, e, q) {
    const k = (c * 16 + e) * 128 + q;
    let r = TT.get(k);
    if (r !== undefined) return r;
    const a = last5(LO.at[c][e], q);
    if (!a || a[1] === -2) r = null;
    else {
      let x = a[4];
      const v = LO.part.map(() => {
          const d = x % 5;
          x = (x - d) / 5;
          return d;
        }),
        L = LO.log[c][e];
      for (let i = a[3] * 6; i < L.length && L[i] <= q; i += 6) v[L[i + 1] >> 3] = L[i + 1] & 7;
      const n = last5(LO.nr[c][e], q);
      r = { v, j: a[1], y0: a[2], i0: a[3], nm: LO.names[n[1]], b: LO.names[n[2]], w: n[3], g: n[4], lv: lvOf(v), own: false };
      // 名字是在這裡聽錯的，還是故事傳來時就這樣講
      for (let i = a[3] * 6; i < L.length && L[i] <= q; i += 6) if (L[i + 1] === 10) r.own = LO.cause[L[i + 2]][0] === 'heard';
    }
    if (TT.size > 60000) TT.clear();
    TT.set(k, r);
    return r;
  }
  const lvOf = (v) => (v[0] >= 3 || (v[5] === 2 && v[3]) ? 3 : v[0] === 2 || v[1] === 2 || v[3] || v[6] ? 2 : v.some((x) => x) ? 1 : 0),
    nmOf = (r) => r.nm.split('（')[0],
    fnm = (b, c, q) => {
      if (b < NO_) return LO.faith[b][0];
      const r = c === undefined ? null : told(c, b - NO_, q);
      return (r ? nmOf(r) : LO.fact[b - NO_].n) + '祠';
    };
  // 把一個講法寫成幾段文字。每段是 [文字, 哪個部件, 是不是走樣了]
  function telling(c, e, q, r = told(c, e, q)) {
    const f = LO.fact[e],
      v = r.v,
      fill = (t) => t.replaceAll('{s}', f.s).replaceAll('{g}', r.g >= 0 ? LO.faith[r.g][1] : '老天'),
      n = nmOf(r),
      S_ = [];
    const put = (t, p) => S_.push([t, p, p !== null && v[p] > 0]);
    put([yname(f.y), '很久以前', '天地剛開的時候'][v[5]], 5);
    put('，', null);
    put(v[4] ? `就在${cn(c, q)}的${f.geo}` : `在${cn(f.c, q)}`, 4);
    put('，' + f.ev + '。', null);
    if (f.at === 'ev') {
      put(f.size[v[2]], 2);
      put('。', null);
    }
    put(fill(f.cause[v[3]]), 3);
    put('。', null);
    put([`${f.role}${n}`, `一個叫${n}的人`, (CU.F[c] === CU.F[f.c] ? '大家的祖先' : '大英雄') + n, '神明' + n, `蓮燈的護法${n}`][v[0]], 0);
    put(f.deed[v[6] ? 1 : 0], 6);
    if (v[6] === 2 && r.w >= 0) put(`，還說${LO.fact[r.w].ev.split('，')[0]}那次也是${f.s}`, 6);
    put('。', null);
    if (f.at !== 'ev') {
      put(f.size[v[2]], 2);
      put('。', null);
    }
    put(
      v[1] === 0
        ? `${n}的意思是「${f.gloss}」`
        : v[1] === 1 || !r.b
          ? `${n}是什麼意思，已經沒人知道`
          : !r.own
            ? `${n}是什麼意思沒人知道，大家都說${fill(LO.heard[r.b])}`
            : `${([...n].find((x) => LO.alike[x]?.includes(r.b)) || '名字').replace(/^(?!名字)(.)$/, '名字裡的「$1」')}聽起來像「${r.b}」，大家就說${fill(LO.heard[r.b])}`,
      1,
    );
    put('。', null);
    return S_;
  }
  const tellTo = (box, S_) =>
    box.append(
      ...S_.map(([t, , x]) => {
        if (!x) return document.createTextNode(t);
        const m = document.createElement('mark');
        m.textContent = t;
        return m;
      }),
    );
  /* 信仰的比例（百分比）和文化 */
  const pctOf = (c, b, q) => {
      const s = LO.b[c][b];
      return s ? s.charCodeAt(q) - 35 : 0;
    },
    faiths = (c, q) =>
      Object.keys(LO.b[c])
        .map((b) => [pctOf(c, b, q), +b])
        .filter((x) => x[0] > 0)
        .sort((x, y) => y[0] - x[0] || x[1] - y[1]),
    culOf = (c, q) => {
      const a = LO.cl[c];
      let k = a[1];
      for (let i = 3; i < a.length && a[i] <= q; i += 3) k = a[i + 1];
      return k;
    },
    nearOf = (c, q) => {
      const a = LO.near[c];
      let k = -1;
      for (let i = 0; i < a.length && a[i] <= q; i += 2) k = a[i + 1];
      return k;
    },
    coreOf = (k, q) => {
      let r = LO.core[k][0]?.[1] || [LO.cu[k].c];
      for (const [a, z] of LO.core[k]) if (a <= q) r = z;
      return r;
    };
  function trait(c, q) {
    const y = H.Y[q];
    return {
      faith: Array.from({ length: NO_ + LO.fact.length }, (_, b) => pctOf(c, b, q) * 10),
      tale: LO.fact.map((_, e) => told(c, e, q)?.v || null),
      lang: [langAt(c, q), CU.lang[langAt(c, q)].f],
      pic: IMG_.motifs.map((_, m) => imgv(c, m, q)?.v || null),
      script: used(2, c, y) ? scr(c, y).s : null,
    };
  }
  // 兩個地方五樣東西各有多像，和 lore_rules_candidate.bond、kin 相同
  function bond(a, b) {
    const eq = (x, y) => x.reduce((s, v, i) => s + (v === y[i]), 0),
      o = { faith: a.faith.reduce((s, v, i) => s + Math.min(v, b.faith[i]), 0) };
    const avg = (A, B, base) => {
      let n = 0,
        t = 0;
      A.forEach((x, i) => {
        const y = B[i];
        if (!x && !y) return;
        n++;
        if (x && y) t += base + Math.floor(((1000 - base) * eq(x, y)) / x.length);
      });
      return [n ? Math.floor(t / n) : null, n];
    };
    const [t, n] = avg(a.tale, b.tale, 400);
    o.tale = t;
    o.lang = a.lang[0] === b.lang[0] ? 1000 : a.lang[1] === b.lang[1] ? 450 : 0;
    o.pic = avg(a.pic, b.pic, 0)[0];
    o.script = a.script === null && b.script === null ? null : a.script === b.script ? 1000 : 0;
    o.few = Math.min(n, LO.P.TALES);
    return o;
  }
  function kin(o) {
    let w = 0,
      t = 0;
    for (const k in LO.W)
      if (o[k] !== null) {
        const g = LO.W[k] * (k === 'tale' ? o.few : LO.P.TALES);
        w += g;
        t += g * o[k];
      }
    return Math.floor(t / Math.max(1, w));
  }
  // 和一個文化的核心縣比，回傳總分和五樣各自的平均
  function likes(c, k, q) {
    const me = trait(c, q),
      B = coreOf(k, q)
        .filter((x) => x !== c)
        .map((x) => bond(me, trait(x, q)));
    if (!B.length) return { v: 1000, o: null };
    const o = {};
    for (const p in LO.W) {
      const z = B.map((b) => b[p]).filter((x) => x !== null);
      o[p] = z.length ? z.reduce((s, x) => s + x, 0) / z.length : null;
    }
    return { v: B.reduce((s, b) => s + kin(b), 0) / B.length, o };
  }
  const cuN = (k) => LO.cu[k].n + '文化',
    BCOLR = [...LFC, '#c2402b', '#e4e6da', '#5f6970'],
    bcolr = (b) => (b < NO_ ? BCOLR[b] : '#ecc54e'),
    LVC = ['#efe8cf', '#bdb5cf', '#8a76b0', '#4c3678'],
    CUC = ['', '#e7d9a6', '#2c2a3c', '#d98f6a', '#5aa39a', '#a7b56a', '#8f6aa8', '#c5b9a0'],
    // 同一個源頭分出來的文化，用同一個底色混不同的顏色
    ccol = (() => {
      const m = new Map();
      return (k) => {
        if (!m.size) {
          const n = {};
          LO.cu.forEach((u, i) => {
            const j = (n[u.f] = (n[u.f] ?? -1) + 1);
            m.set(i, j ? People.mix(LFC[u.f], CUC[((j - 1) % 7) + 1], 0.42) : LFC[u.f]);
          });
        }
        return m.get(k);
      };
    })();
  const lore = (S) =>
    (S.lo ??= (() => {
      const cul = D.P.map((_, c) => culOf(c, S.q)),
        nr = D.P.map((_, c) => nearOf(c, S.q)),
        F2 = D.P.map((_, c) => faiths(c, S.q)),
        f1 = F2.map((a) => a[0][1]),
        f2 = F2.map((a) => (a[1] && a[1][0] >= 25 ? a[1][1] : -1));
      return { cul, nr, F2, f1, f2 };
    })());
  // 一群縣的中心：最靠近平均位置的那一縣
  const mids = (v) => {
    const g = new Map();
    v.forEach((k, c) => k >= 0 && (g.has(k) ? g.get(k).push(c) : g.set(k, [c])));
    return [...g]
      .filter((a) => a[1].length > 2)
      .map(([k, L]) => {
        const x = L.reduce((s, i) => s + H.site[i][0], 0) / L.length,
          y = L.reduce((s, i) => s + H.site[i][1], 0) / L.length,
          d = (i) => (H.site[i][0] - x) ** 2 + (H.site[i][1] - y) ** 2;
        return [k, L.reduce((a, b) => (d(a) < d(b) ? a : b)), L.length];
      });
  };
  function paintLore(S, o, paint_, z) {
    const l = lore(S);
    if (st.img === -3) {
      for (const b of new Set(l.f1)) paint_('fa' + b, (c) => l.f1[c] === b, bcolr(b), o);
      for (const b of new Set(l.f2)) if (b >= 0) paint_('fb' + b, (c) => l.f2[c] === b, bcolr(b), z * 0.9, 'mix');
    } else if (st.img === -4) {
      for (const k of new Set(l.cul)) paint_('cu' + k, (c) => l.cul[c] === k, ccol(k), o);
      for (const k of new Set(l.nr)) if (k >= 0) paint_('cy' + k, (c) => l.nr[c] === k, ccol(k), z * 0.9, 'mix');
    } else if (st.img === -10) {
      const v = (S.bk ??= D.P.map((_, c) => brK(c, S.q)));
      for (let k = 0; k < 5; k++) paint_('bk' + k, (c) => v[c] === k, BR_[k], o);
      for (let k = 0; k < 7; k++) paint_('bm' + k, (c) => (biAt(c, S.q)?.[1] ?? 0) >= 20 && CU.lang[biAt(c, S.q)[0]].f === k, LFC[k], z * 0.9, 'mix');
    } else if (isV()) {
      const v = verses(S);
      for (let k = 0; k < 5; k++) paint_(`ve${pi()}_${k}`, (c) => verd(v[c]) === k && S.q >= pm().q, VC[k], o);
      if (S.q < pm().q) paint_('vn', () => true, VC[4], o);
    } else if (st.img === -9) {
      const v = accents(S),
        a = voiceHome();
      for (let k = 0; k < 4; k++) paint_(`ac${a}_${k}`, (c) => c !== a && verd(v[c]) === k, VC[k], o);
      paint_('ah' + a, (c) => c === a, '#f5e9c6', o);
    } else if (st.img === -8) {
      const v = turns(S);
      for (let k = 0; k < 5; k++) paint_('tk' + k, (c) => v[c] === k, KC[k], o);
      for (let k = 0; k < 2; k++) paint_('tn' + k, (c) => v[c] < 4 && !!bothAt(c, S.y) && (bothAt(c, S.y)[2] ? 1 : 0) === k, KC[k], z * 0.9, 'mix');
    } else if (st.img === -7) {
      const v = (S.lg ??= D.P.map((_, c) => stg(c, S.q)));
      for (let k = 0; k < 5; k++) paint_('lg' + k, (c) => v[c] === k, LDC[k], o);
    } else if (st.img === -6) {
      const T = tribes(S).v,
        O_ = olds(S);
      for (const t of new Set(O_))
        if (t >= 0) {
          paint_('oa' + t, (c) => T[c] === t, tbcol(t), o);
          paint_('ob' + t, (c) => O_[c] === t && T[c] < 0, tbcol(t), o * 0.7);
        }
    } else if (st.img === -5) {
      for (const k in TPC) paint_('tp' + k, (c) => tpk(c, S.q) === k, TPC[k], o);
    } else {
      const e = st.img - 20;
      for (let i = 0; i < 4; i++) paint_(`tl${e}_${i}`, (c) => told(c, e, S.q)?.lv === i, LVC[i], o);
      paint_(`tl${e}_n`, (c) => !told(c, e, S.q), '#3c403c', o * 0.72);
    }
  }
  // 縣名下面那一行
  const under = (c, S) => {
    const l = lore(S);
    if (st.img === -3) return `${fnm(l.f1[c], c, S.q)} ${l.F2[c][0][0]}%`;
    if (st.img === -4) return cuN(l.cul[c]);
    if (isV() || st.img === -9) {
      const r = isV() ? verses(S)[c] : accents(S)[c];
      return r ? `耳 ${r.ear}　眼 ${r.eye}` : '';
    }
    if (st.img === -8) return used(2, c, S.y) ? FN(scr(c, S.y).s) : '';
    if (st.img === -10) return lname(langAt(c, S.q));
    if (st.img === -7) return loadT(tv(c, S.q));
    if (st.img === -6) return olds(S)[c] < 0 ? '' : tbN(olds(S)[c]);
    if (st.img === -5) return cnAt(c, S.q) ? '原名' + D.P[c].n : '';
    const r = told(c, st.img - 20, S.q);
    return r ? LO.level[r.lv] : '沒人講';
  };
  // 遠看時的大字
  function spotsLore(S) {
    const l = lore(S);
    if (st.img === -3) return (l.sf ??= mids(l.f1)).map(([b, c, n]) => [c, b < NO_ ? LO.faith[b][0] : LO.fact[b - NO_].n + '祠', n + ' 縣', 'f' + b]);
    if (st.img === -4) return (l.sc ??= mids(l.cul)).map(([k, c, n]) => [c, cuN(k), n + ' 縣', 'c' + k]);
    if (st.img === -10)
      return (S.sbk ??= mids(D.P.map((_, i) => langAt(i, S.q)))).filter((v) => v[2] > 7).map(([k, i, n]) => [i, lname(k), n + ' 縣', 'q' + k]);
    if (isV()) return S.q >= pm().q ? [[pm().c, `〈${pm().n}〉`, `${yname(pm().y)}寫在這裡`, 'v' + pi()]] : [];
    if (st.img === -9) return [[voiceHome(), cn(voiceHome(), S.q), '以這裡的口音為準', 'h' + voiceHome()]];
    if (st.img === -8)
      return (S.sk ??= mids(D.P.map((_, i) => (used(2, i, S.y) ? scr(i, S.y).s : -1))))
        .filter((v) => v[0] >= 0)
        .map(([k, i, n]) => [i, FN(k), n + ' 縣', 's' + k]);
    if (st.img === -7)
      return Object.entries(LD.born)
        .filter(([, b]) => S.y >= b.y)
        .map(([k, b]) => [b.c, Glyph.FAM[k][0], `${yname(b.y)}${b.cause === 'names' ? '自創' : ''}`, 'b' + k]);
    if (st.img === -6)
      return [
        ...S.ids.filter((i) => MK.found[i] >= 0).map((i) => [H.pol[i].cap - 1, pname(i), '', MK.found[i]]),
        ...tribes(S).L.map(([t, a]) => [tbC(t, S.q), tbN(t), a.length + ' 縣', t]),
      ];
    if (st.img === -5)
      return pnord(S.q)
        .filter((c) => cnAt(c, S.q))
        .map((c) => [c, cn(c, S.q), '', c]);
    const e = st.img - 20,
      f = LO.fact[e];
    return S.y >= f.y ? [[f.c, f.n, '真的發生在這裡', 'e' + e]] : [];
  }
  function loreRows(c, S) {
    const l = lore(S),
      q = S.q,
      y = S.y;
    if (st.img === -3) {
      const a = l.F2[c].filter((x) => x[0] >= 3),
        come = (b, t, w) =>
          b[0] <= y && b[0] < 9000 && pctOf(c, w, q) > 0 ? [[t, b[1] < 0 ? `${yname(b[0])}，從這裡開始` : `${yname(b[0])}從${cn(b[1])}傳來`]] : [],
        cult_ = a.filter((x) => x[1] >= NO_)[0];
      return [
        [
          '信仰',
          a
            .slice(0, 4)
            .map(([v, b]) => `${fnm(b, c, q)} ${v}%`)
            .join('、'),
        ],
        ...come(LO.fa[c], '蓮燈', 7),
        ...come(LO.oa[c], '白石誓', 8),
        ...(cult_ ? [['祠裡拜誰', `${LO.fact[cult_[1] - NO_].n}故事裡的${LO.fact[cult_[1] - NO_].role}`]] : []),
        ...(() => {
          // 名字裡帶著哪種信仰的人最多
          const z = [7, 8, ...LO.fact.map((_, e) => e + NO_)]
            .map((b) => [LO.b[c][b] ? livingNamed(gens(c, b, y)) : 0, b])
            .sort((p, r) => r[0] - p[0])[0];
          return z[0] >= 10
            ? [
                [
                  '取這種名字',
                  `約 ${Math.round(z[0] / 10)}% 的人，名字求${z[1] < NO_ ? LO.faith[z[1]][1] : told(c, z[1] - NO_, q) ? nmOf(told(c, z[1] - NO_, q)) : LO.fact[z[1] - NO_].name}保佑`,
                ],
              ]
            : [];
        })(),
        ['老信仰', `${LO.faith[CU.F[c]][0]}還有 ${pctOf(c, CU.F[c], q)}%`],
        ['文化', cuN(l.cul[c])],
      ];
    }
    if (isV()) return verseRows(c, S);
    if (st.img === -9) return accentRows(c, S);
    if (st.img === -8) return turnRows(c, S);
    if (st.img === -10) return tongueRows(c, S);
    if (st.img === -7) return ledRows(c, S);
    if (st.img === -6) return markRows(c, S);
    if (st.img === -5) return placeRows(c, S);
    if (st.img === -4) {
      const k = l.cul[c],
        a = likes(c, k, q),
        P_ = { faith: '信仰', tale: '傳說', lang: '口語', pic: '圖像', script: '文字' },
        known_ = LO.fact.filter((_, e) => told(c, e, q)).length,
        say_ = {
          faith: `最多人信${fnm(l.f1[c], c, q)}`,
          tale: known_ ? `會講 ${known_} 則` : '還沒有傳說',
          lang: lname(langAt(c, q)),
          pic: '',
          script: used(2, c, y) ? Glyph.FAM[script(c, y).fam][0] : '沒有文字',
        };
      return [
        ['像核心', a.o ? `${Math.round(a.v / 10)}%` : '這裡就是核心'],
        ...Object.keys(P_)
          .map((p) => [
            P_[p],
            (a.o ? (a.o[p] === null ? '不比' : `${Math.round(a.o[p] / 10)}% 相同`) : '') + (say_[p] ? (a.o ? '，' : '') + say_[p] : ''),
          ])
          .filter((r) => r[1]),
        ...(l.nr[c] >= 0 ? [['也很像', `${cuN(l.nr[c])} ${Math.round(likes(c, l.nr[c], q).v / 10)}%`]] : []),
      ];
    }
    const e = st.img - 20,
      f = LO.fact[e],
      r = told(c, e, q),
      a = last5(LO.at[c][e], q);
    if (!r) return [[f.n, y < f.y ? `還沒發生，要等到${yname(f.y)}` : a ? `以前有人講，${yname(a[2])}以後沒人記得了` : '沒有傳到這裡']];
    return [
      ['離事實', LO.level[r.lv]],
      ['名字', r.nm],
      ['從哪聽來', r.j < 0 ? '事情就發生在這裡' : `${yname(r.y0)}從${cn(r.j)}傳來`],
      ['書上', readsOf(c, e, q)],
      ...(r.lv >= 2 ? [['祠', ((x) => (x ? `${yname(x[2])}${x[3] < 0 ? '自己立的' : `從${cn(x[3])}${BY[x[4]]}`}` : '沒有'))(shAt(c, e, y))]] : []),
    ];
  }
  // 這裡的人讀不讀得到寫這件事的書
  function readsOf(c, e, q) {
    const b = LO.fact[e].book,
      y = H.Y[q];
    if (!b || b.y > y) return '還沒有人寫成書';
    if (!used(2, c, y)) return '這裡沒有人識字';
    const s = trait(c, q).script;
    if (s !== b.f) return `書用${Glyph.FAM[b.f][0]}寫，這裡看不懂`;
    return `${yname(b.y)}寫成書，寫下的${lvOf(b.v) >= 2 ? '已經是' + LO.level[lvOf(b.v)] : '是' + LO.level[lvOf(b.v)]}`;
  }
  const DNAME = ['人', '名字', '數目', '原因', '地點', '年代', '做法'];
  function whyT(e, k, r, c, q, code, year) {
    const f = LO.fact[e],
      p = code >> 3,
      to = code & 7,
      n = (i) => cn(i),
      dr = r.drift ? Math.round(r.drift / 10) : 0,
      gd = r.god !== undefined ? LO.faith[r.god][1] : '';
    switch (k) {
      case 'dim':
        return `已經過了 ${r.gone} 年，親眼看過的人、聽他們講過的人都不在了`;
      case 'grow':
        return `傳了大約 ${Math.round(r.gone / 30)} 代，每一代都講得大一點`;
      case 'blur':
        return p ? `當年的話已經變了 ${dr}%，聽不太懂的地方，大家照自己的意思補` : `當年的話已經變了 ${dr}%，只聽得出他很了不起`;
      case 'worn':
        return `名字裡的「${r.a}」現在改說 ${r.y}，沒人聽得出 ${r.x} 原來的意思`;
      case 'heard':
        return r.x === r.y ? `「${r.a}」和「${r.b}」在這裡唸起來一樣（${r.x}）` : `名字裡的 ${r.x} 聽起來像「${r.b}」（${r.y}）`;
      case 'fit':
        return `${n(f.c)}在 ${r.far} 個縣以外，沒人去過，就換成身邊的${f.geo}`;
      case 'awe':
        return to === 2 ? `當年的話已經變了 ${dr}%，原因越講越奇，最後講成怪物` : `當年的話已經變了 ${dr}%，真正的原因講不清，就說是${gd}`;
      case 'root':
        return `這裡和${n(r.kin)}的人同出一支，慢慢把${f.s}認作自己的祖先`;
      case 'pray':
        return `${yname(r.since)}起當成祖先或英雄來拜，拜了 ${Math.max(3, Math.round((year - r.since) / 30))} 代`;
      case 'time':
        return `過了 ${r.gone} 年，又沒有書可以查，年代越推越早`;
      case 'join':
        return `這裡也講「${LO.fact[r.with].n}」。兩個故事都只剩名號和奇事，就併成同一個人做的`;
      case 'learn':
        return `${n(r.via)}那邊的人都這樣講，慢慢跟上`;
      case 'text':
        return `書印得多了，照${yname(r.book)}寫下的講法改回來`;
      case 'told':
        return `這裡改說${lname(r.new)}，故事跟著翻過去，名字卻翻不出意思`;
      case 'saint':
        return to === 3 ? `${pname(r.realm, r.y)}朝廷加封成神` : `${pname(r.realm, r.y)}朝廷追封${f.s}，下令立祠`;
      case 'faith':
        return r.god === 7 ? '蓮燈信仰在這裡站穩了，把老神收成護法' : '白石誓只准拜一個，老神改說成古時候的英雄';
      case 'dig':
        return `${yname(r.event)}挖到遺跡，和故事對上了`;
    }
    return '';
  }
  /* 一個講法的來歷，從事實到 q */
  function rootsT(c, e, q, yMax = 1e9) {
    let a = null;
    const A = LO.at[c][e],
      R_ = [];
    for (let i = 0; i < A.length; i += 5) if (A[i] <= q && A[i + 2] < yMax && A[i + 1] !== -2) a = A.slice(i, i + 5);
    if (!a) return R_;
    if (a[1] >= 0) {
      R_.push(...rootsT(a[1], e, a[0], a[2]));
      const o = R_.at(-1),
        j = o?.k === 'come';
      if (j) R_.pop();
      R_.push({
        k: 'come',
        c,
        q: a[0],
        y: a[2],
        h: j ? o.h + 1 : 1,
        f: j ? o.f : a[1],
        t: `從${cn(j ? o.f : a[1])}傳到${cn(c)}`,
        w: (j ? o.h + 1 : 1) > 1 ? `走了 ${o.h + 1} 站` : '沿著鄰縣和道路來',
      });
    }
    const L = LO.log[c][e];
    let x = a[4];
    const v = LO.part.map(() => {
      const d = x % 5;
      x = (x - d) / 5;
      return d;
    });
    for (let i = a[3] * 6; i < L.length && L[i] <= q && L[i + 5] < yMax; i += 6) {
      const [lq, code, ci, ri, s0, y] = L.slice(i, i + 6),
        p = code >> 3,
        to = code & 7,
        big_ = LO.cause[ci][2],
        was = v[p];
      v[p] = to;
      const same = R_.at(-1)?.y === y && R_.at(-1).p !== undefined && big_;
      R_.push({
        k: LO.cause[ci][0],
        c,
        q: lq,
        y,
        p,
        was,
        to,
        big: big_,
        t: `${DNAME[p]}：${LO.opts[p][was]} → ${LO.opts[p][to]}`,
        w: whyT(e, LO.cause[ci][0], LO.ref[ri], c, lq, code, y),
        s: same ? '' : big_ ? '夠大的事，不用等三代' : `${yname(s0)}開始，過了 ${Math.round((y - s0) / 30)} 代才改`,
      });
    }
    return R_;
  }
  const mk = (t, p, k) => {
    const e = document.createElement(t);
    if (p) e.textContent = p;
    if (k) e.className = k;
    return e;
  };
  function panel(title, sub, box) {
    const hd = mk('div', '', 'hd'),
      x = mk('button', '×', 'x');
    x.setAttribute('aria-label', '關閉');
    x.onclick = () => (box.hidden = true);
    hd.append(x, mk('h2', title), mk('p', sub));
    box.hidden = false;
    box.scrollTop = 0;
    return hd;
  }
  const jump = (label, c, q, box, img) => {
    const g = mk('button', label, 'g');
    g.onclick = () => {
      box.hidden = true;
      st.mode = 'year';
      st.play = false;
      setP(q);
      st.lens = 'word';
      st.img = img;
      chips();
      st.sel = { k: 'p', id: c + 1 };
      const s = H.site[c];
      fly({ s: Math.max(4.7, smin()), u: s[0] / 32768, v: (s[1] / 32768) * 2 - 0.012 });
      sync();
      card();
    };
    return g;
  };
  function traceTale(c, e, box = $('#tr')) {
    const q = Q(),
      f = LO.fact[e],
      r = told(c, e, q),
      R_ = rootsT(c, e, q).reverse(),
      n = R_.filter((x) => x.p !== undefined).length,
      hd = panel(
        `${cn(c)}怎麼講「${f.n}」`,
        r ? `到${yname(H.Y[q])}，${n ? `走樣 ${n} 次，現在是「${LO.level[r.lv]}」` : '還沒走樣'}。` : '這裡沒有人講這件事。',
        box,
      ),
      ol = mk('ol', '', 'tx');
    const kids = [hd];
    if (r) {
      const p = mk('p', '', 'tl');
      tellTo(p, telling(c, e, q, r));
      kids.push(p, mk('small', '畫線的地方和事實不合。', 'nt'));
    }
    for (const x of R_) {
      const li = mk('li', '', x.big ? 'big' : '');
      li.append(mk('b', yname(x.y)), mk('span', x.t));
      if (x.w) li.append(mk('p', x.w + '。'));
      if (x.s) li.append(mk('small', x.s + '。'));
      ol.append(li);
    }
    const li = mk('li', '', 'fact'),
      p = mk('p', '', 'tl');
    li.append(mk('b', yname(f.y)), mk('span', '真正發生的事'));
    tellTo(p, telling(f.c, e, f.q, { v: [0, 0, 0, 0, 0, 0, 0], nm: LO.names[LO.nr[f.c][e][1]], b: '', w: -1, g: -1 }));
    li.append(p, mk('small', '這一筆只記一次，永遠不改。'), jump('回到那一年', f.c, f.q, box, 20 + e));
    ol.append(li);
    kids.push(ol);
    box.replaceChildren(...kids);
  }
  function traceCul(c, box = $('#tr')) {
    const q = Q(),
      a = LO.cl[c],
      P_ = ['信仰', '傳說', '口語', '圖像', '文字'],
      L = [];
    for (let i = 0; i < a.length && a[i] <= q; i += 3) L.push(a.slice(i, i + 3));
    const hd = panel(`${cn(c)}的文化`, L.length > 1 ? `到${yname(H.Y[q])}，換過 ${L.length - 1} 次。` : '從頭到現在都是同一個文化。', box),
      ol = mk('ol', '', 'tx');
    L.reverse().forEach(([y, k, w], i) => {
      const li = mk('li', '', w === 6 ? 'big' : ''),
        u = LO.cu[k],
        born = u.a === y && w >= 0;
      li.append(mk('b', y ? yname(H.Y[y]) : '最早'), mk('span', cuN(k)));
      li.append(
        mk(
          'p',
          w < 0
            ? '七個源頭之一。'
            : w === 6
              ? `${cuN(L[i + 1][1])}和它已經分不出來，併成一個。`
              : born
                ? `這一帶${P_[w]}和${cuN(u.p)}差得最多，而且連續三代都是這樣，自成一個文化。`
                : `${P_[w]}先變得像那邊，連續三代都比較像，才算換了。`,
        ),
      );
      if (y) li.append(jump('去看那時候', c, y, box, -4));
      ol.append(li);
    });
    box.replaceChildren(hd, ol);
  }
  /* ---------- 傳說留下的東西：祠、地名、人名 ---------- */
  // 某縣某年叫什麼。沒改過就是原名；祠沒了、話換了，名字照用
  function cnAt(c, q) {
    const a = LO?.pn[c];
    let r = null;
    if (a) for (const x of a) if (x[0] <= q) r = x;
    return r;
  }
  const cs = (c, q = Q()) => {
      const a = cnAt(c, q);
      if (!MK) return a?.[2] || D.P[c].n;
      return a ? (raw(c, q) ? a[2].slice(0, -1) : a[2]) : ep(c, q)[2];
    },
    cn = (c, q = Q()) => {
      const s = cs(c, q);
      return s.length < 2 ? s + '村' : s;
    },
    // 不用方字、又改過名的地方，嘴上怎麼叫
    cnl = (c, q) => {
      if (!cnAt(c, q) || hs(c, q) >= 0) return null;
      let r = null;
      for (const x of LO.pl[c]) if (x[0] <= q) r = x[1];
      return r;
    },
    BY = ['自己立的', '沿道路分來', '坐船分來', '鄰縣分來'],
    shAt = (c, e, y) => {
      let r = null;
      for (const x of LO.sh) if (x[0] === e && x[1] === c && x[2] <= y) r = x;
      return r && (r[5] === null || r[5] > y) ? r : null;
    },
    TPC = { '': '#97907c', home: '#8a76b0', shrine: '#ecc54e', tower: '#c2402b', court: '#3f8da6', respell: '#74a566' },
    TPN = { '': '一直用原名', home: '故事發生地', shrine: '祠名變地名', tower: '寺塔和白石', court: '朝廷賜名', respell: '同音換字' },
    tpk = (c, q) => {
      const a = cnAt(c, q);
      return a ? LO.topo[a[3]][0] : '';
    };
  // 傳說和信仰的名號，用在人名裡。每件事取名字裡最好認的一個字
  const bornNamed = (S_) => {
      const o = [];
      S_.forEach((x, i) => o.push(Math.max(Math.floor((x * LO.P.KIDS) / 1000), i > 1 ? Math.floor((o[i - 2] * LO.P.KEEP) / 1000) : 0)));
      return o;
    },
    livingNamed = (S_) => {
      const n = bornNamed(S_).slice(-3),
        w = [2, 3, 4].slice(-n.length);
      return n.length ? Math.floor(n.reduce((s, x, i) => s + x * w[i], 0) / w.reduce((a, b) => a + b, 0)) : 0;
    },
    qAt = (y) => {
      let i = 0;
      while (i < H.Y.length - 1 && H.Y[i + 1] <= y) i++;
      return i;
    },
    gens = (c, b, y) => Array.from({ length: 9 }, (_, i) => pctOf(c, b, qAt(y - (8 - i) * 30)) * 10);
  People.naming = (c, born, r, r2) => {
    if (!LO) return null;
    const q = qAt(born);
    let x = r * 1000;
    for (const b of Object.keys(LO.b[c]).map(Number)) {
      if (b < 7 || b === 9) continue;
      const n = bornNamed(gens(c, b, born)).at(-1);
      if (x >= n) {
        x -= n;
        continue;
      }
      const p = pctOf(c, b, q),
        pick = (A) => A[(r2 * A.length) | 0],
        k =
          b === 7
            ? '蓮燈'
            : b === 8
              ? '白石之主'
              : (() => {
                  const t = told(c, b - NO_, q);
                  return t ? nmOf(t) : LO.fact[b - NO_].name;
                })(),
        h_ = b >= NO_ ? LO.fact[b - NO_].key : '';
      return {
        b,
        s:
          b === 7
            ? pick(['蓮生', '燈明', '燈安', '蓮光'])
            : b === 8
              ? pick(['石信', '誓安', '石恩', '白信'])
              : pick([h_ + '生', h_ + '保', h_ + '賜', h_ + '安']),
        t: p > 4 ? `求${k}保佑。出生那年，這裡 ${p}% 的人信` : `照祖父母的名字取的。那時信${k}的人已經很少`,
      };
    }
    return null;
  };
  const whyP = (c, a) => {
    const k = LO.topo[a[3]][0],
      r = LO.ref[a[4]],
      f = r.tale !== undefined ? LO.fact[r.tale] : null;
    return k === 'home'
      ? `大家都說「${f.n}」的故事就發生在這裡，叫久了成了地名`
      : k === 'shrine'
        ? `${yname(r.since)}立的祠邊上聚了人家，就拿祠裡的「${a[2].slice(0, -1)}」叫這裡`
        : k === 'tower'
          ? r.god === 7
            ? '蓮燈的塔成了地標，大家用塔來指路'
            : '信白石誓的人多了，用「白石」叫這裡'
          : k === 'court'
            ? `${pname(r.realm, a[1])}朝廷因為「${f.n}」的故事賜名「${a[2]}」`
            : `「${r.a}」和「${r.b}」在這裡唸起來一樣，寫著寫著換了字`;
  };
  // 名字還在，當初的理由還在不在
  const leftP = (c, a, S) => {
    const r = LO.ref[a[4]],
      k = LO.topo[a[3]][0];
    if (k === 'shrine') return shAt(c, r.tale, S.y) ? '祠還在' : '祠已經沒了，名字還在';
    if (k === 'tower') return pctOf(c, r.god, S.q) >= 20 ? `還有 ${pctOf(c, r.god, S.q)}% 的人信` : '信的人少了，名字還在';
    if (r.tale !== undefined) return told(c, r.tale, S.q) ? '故事還有人講' : '故事沒人講了，名字還在';
    return '';
  };
  function placeRows(c, S) {
    const a = cnAt(c, S.q),
      l = cnl(c, S.q) || (cult(S).sc[c].fam || hs(c, S.q) < 0 ? local(c, S.q) : spell(cn(c, S.q), c, S.q));
    if (!a)
      return [
        ['地名', `一直叫${D.P[c].n}`],
        ['嘴上怎麼叫', l],
        [
          '信仰',
          lore(S)
            .F2[c].slice(0, 2)
            .map(([v, b]) => `${fnm(b, c, S.q)} ${v}%`)
            .join('、'),
        ],
      ];
    return [
      ['原名', D.P[c].n],
      ['改名', yname(a[1])],
      ['為什麼', whyP(c, a)],
      ...(leftP(c, a, S) ? [['現在', leftP(c, a, S)]] : []),
      ['嘴上怎麼叫', l],
    ];
  }
  function tracePlace(c, box = $('#tr')) {
    const q = Q(),
      L = LO.pn[c].filter((a) => a[0] <= q),
      hd = panel(`${cn(c)}這個地名`, L.length ? `到${yname(H.Y[q])}，改過 ${L.length} 次。` : '到現在沒有改過。', box),
      ol = mk('ol', '', 'tx');
    [...L].reverse().forEach((a) => {
      const li = mk('li', '', LO.topo[a[3]][2] ? 'big' : ''),
        r = LO.ref[a[4]];
      li.append(mk('b', yname(a[1])), mk('span', `改叫${a[2]}`), mk('p', whyP(c, a) + '。'));
      li.append(
        mk('small', LO.topo[a[3]][2] ? '夠大的事，不用等。' : `${yname(a[5])}開始有人這樣叫，過了 ${Math.round((a[1] - a[5]) / 30)} 代才定下來。`),
      );
      if (r.tale !== undefined && told(c, r.tale, a[0])) li.append(jump(`看那時怎麼講「${LO.fact[r.tale].n}」`, c, a[0], box, 20 + r.tale));
      ol.append(li);
    });
    const li = mk('li');
    li.append(mk('b', '最早'), mk('span', D.P[c].n), mk('p', '示範世界一開始就用的名字。'));
    ol.append(li);
    box.replaceChildren(hd, ol);
  }
  /* ---------- 部落、徽記、最早的地名：讀 marks.json。規則見 MARK_RULES.md ---------- */
  let MK;
  const rleAt = (a, q) => {
      let r = -1;
      for (let i = 0; i < a.length && a[i] <= q; i += 2) r = a[i + 1];
      return r;
    },
    lastOf = (L, q) => {
      let r = L[0];
      for (const x of L) if (x[0] <= q) r = x;
      return r;
    },
    ep = (c, q) => lastOf(MK.pm[c], q),
    mc_ = (i) => MK.cause[i][0],
    // 還沒寫進任何簿冊：當地只有記號
    raw = (c, q) => !!MK && !MK.pm[c].some((e) => e[0] <= q && ['sign', 'record', 'town'].includes(mc_(e[4]))),
    picsOf = (c, q) => {
      const a = cnAt(c, q);
      if (!a) return [...ep(c, q)[3]];
      return [
        ...new Set(
          [...a[2]]
            .slice(0, -1)
            .map((x) => MK.look[x]?.[0])
            .filter(Boolean),
        ),
      ].slice(0, 3);
    },
    lvAt = (c, y) => Marks.worn(y + 4000),
    // 部落：某縣某版屬於哪一個；old 是最後一次屬於的那一個，歸了國也算
    tbi = (c, q) => (MK ? rleAt(MK.mb[c], q) : -1),
    old = (c, q) => {
      const a = MK.mb[c];
      let r = -1;
      for (let i = 0; i < a.length && a[i] <= q; i += 2) if (a[i + 1] >= 0) r = a[i + 1];
      return r;
    },
    tbN = (i) => MK.tb[i].k + '部',
    tbP = (i, q) => [...lastOf(MK.tb[i].log, q)[2]],
    tbC = (i, q) => {
      let r = MK.tb[i].c;
      for (const [a, c] of MK.tb[i].mv) if (a <= q) r = c;
      return r;
    },
    TBC = ['#b98a4a', '#8f9a5b', '#a9694b', '#6f8f92', '#cdb066', '#8a6f86', '#5f8a6a', '#b77f6e', '#8c7a52', '#7787a6', '#a35d62', '#a3a36a'],
    tbcol = (i) => TBC[(i * 5 + ((h01(i, 8) * 3) | 0)) % TBC.length],
    tribes = (S) =>
      (S.tb ??= (() => {
        const m = new Map(),
          v = D.P.map((_, c) => tbi(c, S.q));
        v.forEach((t, c) => t >= 0 && (m.has(t) ? m.get(t).push(c) : m.set(t, [c])));
        const r = D.C.filter((c) => c[0] && c[1] && v[c[0] - 1] !== v[c[1] - 1] && v[c[0] - 1] >= 0 && v[c[1] - 1] >= 0).map((c) => c.slice(2));
        return { v, m, L: [...m].sort((a, b) => b[1].length - a[1].length), e: { r, p: pathOf(r, false) } };
      })()),
    olds = (S) => (S.to ??= D.P.map((_, c) => old(c, S.q)));
  // 每個語系怎麼叫這樣東西。跟著當地的音變走，和那十二個詞同一條路
  function rootOf(c, q, k) {
    const a = CU.ch[c];
    let v = MK.root[CU.F[c]]?.[k],
      s = 0;
    for (let i = 0; i < a.length && a[i + 1] <= q; i += 2) if (a[i] < 0) s = i;
    for (let i = s; i < a.length && a[i + 1] <= q; i += 2) {
      const n = a[i];
      if (n < 0) v = rootOf(-1 - n, a[i + 1], k);
      else if (n < 100 && v) v = apply_(v, n);
    }
    return v || '';
  }
  // 地名後半是哪一種東西：0 水、1 山、2 河、3 城、6 田
  const TLW = { 川: 2, 溪: 2, 灣: 2, 浦: 2, 山: 1, 丘: 1, 岡: 1, 嶺: 1, 陵: 1, 谷: 1, 崖: 1, 磯: 1, 洲: 0, 渚: 0, 汀: 0, 澤: 0, 塘: 0, 陂: 0, 原: 6 },
    syl = (w) => w.match(/[^aiueo]*[aiueo]+/g) || [w],
    // 當地嘴上怎麼叫一個地方：先是那群人的名字，後來才接上「河」「山」「城」
    sayPl = (c, q) => {
      const n = cs(c, q);
      if (hs(c, q) >= 0)
        return [...n]
          .map((x) => adapt(rd(x, c, q)?.b || ''))
          .join('')
          .slice(0, 9);
      const w = rootOf(c, q, D.P[c].n[0]);
      if (n.length < 2 || !w) return w;
      const t = words(c, q).f[TLW[n.at(-1)] ?? 3],
        a = syl(w).slice(0, 2);
      return a.join('') + (syl(t)[0] || '') + (/[^aiueo]$/.test(t) ? t.at(-1) : '');
    },
    tbW = (i, q) => {
      const t = MK.tb[i];
      return hs(t.c, q) >= 0 ? spell(t.k, t.c, q) : rootOf(t.c, q, t.k) || spell(t.k, t.c, q);
    };
  // 地圖上的記號：畫一次存成小圖
  function mtag(a, x, y, sz, lv, o = {}) {
    const k = ['§' + a.join(''), sz, lv, o.c].join('|');
    let c = LC.get(k);
    if (!c) {
      const [W_, H_] = Marks.size(a).map((v) => v * sz + 10);
      c = document.createElement('canvas');
      c.width = Math.ceil(W_ * dpr);
      c.height = Math.ceil(H_ * dpr);
      const z = c.getContext('2d');
      z.scale(dpr, dpr);
      Marks.draw(z, a, W_ / 2, H_ / 2, sz, { lv, c: o.c || '#fbeecb', hc: o.hc || 'rgba(38,16,8,.9)', halo: 3.4 });
      c.w = W_;
      c.h = H_;
      if (LC.size > 1400) LC.clear();
      LC.set(k, c);
    }
    X.drawImage(c, x - c.w / 2, y - c.h / 2, c.w, c.h);
    return c;
  }
  // 部落的徽記：獸皮色的圓牌，紅土畫的圖
  function totem(x, y, r, i, q, C = X) {
    C.save();
    C.beginPath();
    for (let a = 0; a < 18; a++) {
      const t = (a / 18) * TAU,
        d = r * (1 + 0.05 * Math.sin(a * 2.4 + i));
      a ? C.lineTo(x + d * Math.cos(t), y + d * Math.sin(t)) : C.moveTo(x + d, y);
    }
    C.closePath();
    C.fillStyle = '#ecd9ae';
    C.fill();
    C.lineWidth = r * 0.13;
    C.strokeStyle = tbcol(i);
    C.stroke();
    C.lineWidth = 1;
    C.strokeStyle = 'rgba(40,20,10,.75)';
    C.stroke();
    const p = tbP(i, q);
    Marks.draw(C, p, x, y, r * (p.length > 1 ? 1.1 : 1.36), { lv: Marks.worn(H.Y[q] - MK.tb[i].y), c: '#7a2413' });
    C.restore();
  }
  // 記號上畫的是什麼
  const picN = (a) => a.map((k) => Marks.name(k)).join('加'),
    whyM = (c, e, q) => {
      const r = MK.ref[e[5]],
        k = mc_(e[4]),
        P = [...e[3]],
        nw = P.at(-1);
      return k === 'own'
        ? `住在這裡的人用${Marks.name(P[0])}當記號，地方也跟著這樣叫。`
        : k === 'clash'
          ? `${cs(r.with, q)}畫的也是${Marks.name(P[0])}。嘴上分得清，畫出來分不清，就加了${Marks.name(nw)}。`
          : k === 'same'
            ? `附近還有一個${cs(r.with, q)}，加上${Marks.name(nw)}，變成兩個字。`
            : k === 'sign'
              ? r.fam === 0
                ? `有了文字，這個記號變成字。照意思寫，形狀留了下來。`
                : `有了${Glyph.FAM[r.fam][0]}，改成照聲音拼。附近幾個部落的徽記變成了字母。`
              : k === 'record'
                ? '寫進簿冊，一個字容易弄混，補成兩個字。'
                : `${r.realm ? pname(r.realm, e[1]) + '在這裡設了' : '這裡有了'}${{ 城: '城', 堡: '堡', 坊: '坊', 墟: '市集', 屯: '屯田', 埠: '碼頭', 關: '關口', 橋: '橋', 津: '渡口', 渡: '渡口' }[D.P[c].n[1]] || '官府'}，名字跟著加。`;
    },
    endT = (i) => {
      const e = MK.tb[i].end;
      if (!e) return '';
      const r = e[3] === null ? null : MK.ref[e[3]];
      return e[2] === 'found'
        ? `${yname(e[0])}建了${pname(r.realm, e[0])}`
        : e[2] === 'ally'
          ? `${yname(e[0])}併進${tbN(r.tribe)}`
          : e[2] === 'absorb'
            ? `${yname(e[0])}併進${pname(r.realm, e[0])}`
            : `${yname(e[0])}以後不再論部落`;
    };
  // 這一縣第一個字母從哪裡來
  const abc = (c, q) => {
    const f = cult(snap(q)).sc[c].fam,
      s = MK.script[f];
    if (!s) return null;
    const k = sayPl(c, q)[0];
    return s.s.find((r) => r.k === k || r.k === '+' + k) || s.s.find((r) => r.k === '0') || null;
  };
  function markRows(c, S) {
    const q = S.q,
      i = tbi(c, q),
      o = i >= 0 ? i : old(c, q),
      R_ = [];
    if (o < 0) return [['部落', '沒有紀錄']];
    const t = MK.tb[o];
    R_.push([i >= 0 ? '部落' : '祖上', `${tbN(o)}${t.c === c ? '，中心就在這裡' : ''}`]);
    R_.push(['自己怎麼叫', tbW(o, q)]);
    R_.push(['徽記', picN(tbP(o, q))]);
    if (t.pa >= 0) R_.push(['從哪裡分出來', tbN(t.pa)]);
    if (i < 0 && endT(o)) R_.push(['後來', endT(o)]);
    else R_.push(['有幾縣', String(tribes(S).m.get(i)?.length || 1)]);
    return R_;
  }
  // 沒有文字的時候，縣卡寫的是記號
  function rawRows(c, S) {
    const e = ep(c, S.q),
      a = cnAt(c, S.q),
      i = tbi(c, S.q);
    return [
      ['文字', '還沒有，只有記號'],
      ['畫的是', picN(picsOf(c, S.q))],
      ['為什麼', a ? whyP(c, a) : whyM(c, e, S.q)],
      ...(i >= 0 ? [['部落', tbN(i) + (MK.tb[i].c === c ? '，中心就在這裡' : '')]] : []),
      ['記帳', LD.stage[stg(c, S.q)]],
      ['嘴上怎麼叫', hs(c, S.q) >= 0 ? spell(cs(c, S.q), c, S.q) : sayPl(c, S.q)],
    ];
  }
  // 從記號一路到今天的名字
  function traceMark(c, box = $('#tr')) {
    const q = Q(),
      L = MK.pm[c].filter((e) => e[0] <= q),
      hd = panel(`${cs(c, q)}：從記號到地名`, `最上面是${yname(H.Y[q])}，最下面是最早的樣子。`, box),
      ol = mk('ol');
    const pic = (a, y) => {
      const z = mk('canvas', '', 'mk'),
        d = Math.min(2, devicePixelRatio || 1);
      z.width = 74 * d;
      z.height = 74 * d;
      const x = z.getContext('2d');
      x.scale(d, d);
      a(x, y);
      z.setAttribute('aria-hidden', 'true');
      return z;
    };
    const row = (y, t, why, d) => {
      const li = mk('li');
      const v = mk('div');
      v.append(mk('b', yname(y)), mk('span', t), mk('p', why));
      li.append(pic(d, y), v);
      ol.append(li);
    };
    const now = cult(snap(q)).sc[c],
      W = (n, st_, y, sc) => (x) => {
        Glyph.at(y);
        if (sc.fam) {
          const w = writ(c, q, sc).w,
            z = Glyph.size(w, sc.fam);
          Glyph.script(x, w, sc.fam, 37, 37, Math.min(36, 70 / z[0], 66 / z[1]), st_, { c: Skin.PAL[eraOf()].ink });
        } else Glyph.text(x, n, 37, 37, n.length > 2 ? 23 : n.length > 1 ? 34 : 48, st_, { c: Skin.PAL[eraOf()].ink, y });
      };
    if (now.st) row(H.Y[q], `現在寫成${cs(c, q)}`, `${Glyph.FAM[now.fam][0]}，${Glyph.nm(now.fam, now.st)[0]}。`, W(cs(c, q), now.st, H.Y[q], now));
    const A = [...L.map((e) => ({ y: e[1], e })), ...LO.pn[c].filter((a) => a[0] <= q).map((a) => ({ y: a[1], a }))].sort((a, b) => b.y - a.y);
    const first = LO.pn[c][0]?.[1] ?? 1e6;
    for (const { y, e, a } of A) {
      if (e && y > first && mc_(e[4]) !== 'sign') continue; // 名字已經被故事換掉了
      if (a)
        row(
          y,
          `改叫${raw(c, a[0]) ? a[2].slice(0, -1) : a[2]}`,
          whyP(c, a) + '。',
          raw(c, a[0])
            ? (x) => Marks.draw(x, picsOf(c, a[0]), 37, 37, 48, { lv: lvAt(c, y), c: Skin.PAL[eraOf()].ink })
            : W(a[2], Math.max(1, script(c, H.Y[a[0]]).st), y, script(c, H.Y[a[0]])),
        );
      else {
        const k = mc_(e[4]),
          sc = script(c, H.Y[e[0]]);
        row(
          y,
          k === 'sign' ? '記號變成字' : k === 'own' ? `叫${e[2]}` : `叫${e[2]}`,
          whyM(c, e, e[0]),
          k === 'sign' && sc.st
            ? W(cs(c, e[0]), sc.st, y, sc)
            : k === 'record' || k === 'town'
              ? W(e[2], Math.max(1, sc.st), y, sc)
              : (x) => Marks.draw(x, [...e[3]], 37, 37, e[3].length > 1 ? 47 : 62, { lv: lvAt(c, y), c: Skin.PAL[eraOf()].ink }),
        );
      }
    }
    box.replaceChildren(hd, ol);
  }
  // 姓：祖上住在這裡或鄰縣的部落
  let NBR;
  People.sur = (c, r, r2) => {
    if (!MK) return null;
    NBR ??= D.P.map((_, i) => [...(G.adj[i] || [])]);
    const N = NBR[c],
      j = r < 0.62 || !N.length ? c : N[(r2 * N.length) | 0],
      t = MK.tb[MK.mb[j][1]];
    return t && MK.look[t.k] ? { k: t.k, t: `祖上是${t.k}部${j === c ? '' : '，從鄰縣搬來'}` } : null;
  };
  /* ---------- 往來和帳：讀 ledger.json。規則見 LEDGER_RULES.md ---------- */
  let LD;
  const LDC = ['#4d4a42', '#8b7f58', '#c39a45', '#c5623a', '#2f9087'],
    tv = (c, q) => 2 ** ((LD.t[c].charCodeAt(q) - 35) / 3),
    ldAt = (c, q) => {
      let r = null;
      for (const x of LD.log[c]) if (x[0] <= q) r = x;
      return r;
    },
    // 記帳走到第幾步。失傳的那幾百年，退回用徽記記
    stg = (c, q) => {
      const s = ldAt(c, q)?.[3] || 0;
      return s === 4 && !used(2, c, H.Y[q]) ? 3 : s;
    },
    ldc = (i) => LD.cause[i][0],
    big2 = (v) =>
      v < 1000
        ? Math.round(v / 10) * 10 || Math.round(v)
        : v < 1e4
          ? (Math.round(v / 100) * 100).toLocaleString('en')
          : big(Number(v.toPrecision(2))),
    loadT = (v) => big2(v) + (/萬$/.test(big2(v)) ? '馱' : ' 馱'),
    ldPr = (c, q) => rleAt(LD.pr[c], q),
    // 哪一套數字：看這一帶用哪套字
    ldK = (c) => CU.sc[c],
    ranks = (S) =>
      (S.lr ??= (() => {
        const o = D.P.map((_, c) => c).sort((a, b) => LD.t[b].charCodeAt(S.q) - LD.t[a].charCodeAt(S.q) || (D.P[b].p || 0) - (D.P[a].p || 0)),
          r = new Int16Array(o.length);
        o.forEach((c, i) => (r[c] = i + 1));
        return r;
      })());
  // 一筆示範的帳：和最常往來的那一縣換了多少東西
  function deal(c, q) {
    const j = ldPr(c, q),
      k = j < 0 ? c : j,
      g = [...LD.g[k]][0],
      t = tv(c, q);
    return { n: Math.max(3, Math.min(7999, Math.round((t * (0.05 + h01(c, 31) * 0.05)) ** 0.86))), good: g, j: k };
  }
  function tablet(X_, w, h, c, q, g = stg(c, q)) {
    const d = deal(c, q),
      sc = script(c, H.Y[q]),
      t = old(d.j, q);
    Ledger.entry(X_, w, h, {
      k: ldK(c),
      g,
      n: g < 2 ? Math.min(23, d.n) : d.n,
      sys: LD.sys[ldK(c)],
      good: d.good,
      who: t >= 0 ? tbP(t, q) : picsOf(d.j, q),
      lv: Math.max(1, lvAt(c, H.Y[q])),
      name: (x, X0, Y0, W_, H_, col) => {
        Glyph.at(H.Y[q]);
        const s = Math.max(1, sc.st);
        if (sc.fam) {
          const v = sayPl(d.j, q),
            z = Glyph.size(v, sc.fam);
          Glyph.script(x, v, sc.fam, X0, Y0, Math.min(W_ / z[0], H_ / z[1]), s, { c: col });
        } else {
          const v = cs(d.j, q);
          Glyph.text(x, v, X0, Y0, Math.min(W_ / v.length, H_ * 0.95), s, { c: col, y: H.Y[q] });
        }
      },
    });
    return d;
  }
  // 原因寫成一句話
  const whyL = (c, e) => {
      const r = LD.ref[e[5]],
        k = ldc(e[4]);
      return k === 'many'
        ? `一年經手 ${loadT(r.loads)}貨，光靠記性會漏。`
        : k === 'kinds'
          ? `經手的貨有 ${r.goods} 種，只刻數目分不清是什麼。`
          : k === 'strangers'
            ? `和 ${r.groups} 群人來往，要記清楚是誰的。`
            : k === 'copy'
              ? `和${cn(r.via, e[0])}做買賣，學他們的記法。`
              : k === 'names'
                ? `帳上的人越來越多${r.tongue >= 150 ? '，又有外地的名字，徽記畫不出來' : '，徽記分不清是哪一個人'}，只好照聲音寫。沒有別人可以學，這套字是這裡自己想出來的。`
                : k === 'learn'
                  ? `往來的${cn(r.via, e[0])}會寫字，跟著學。`
                  : k === 'idea'
                    ? `看過${cn(r.via, e[0])}的人寫字，照自己的話用另一套。`
                    : k === 'rule'
                      ? `${pname(r.realm, e[1])}管這裡，要寫簿冊。`
                      : k === 'faith'
                        ? `${LO.faith[7][0]}從${cn(r.via, e[0])}傳來，帶來經書。`
                        : k === 'school'
                          ? '往來一直不多，有了機器和學校才學寫字。'
                          : `一年只剩 ${loadT(r.loads)}，沒有人再這樣記。`;
    },
    // 離下一步還差什麼
    needL = (c, q) => {
      const s = stg(c, q),
        t = tv(c, q),
        P_ = LD.P;
      if (s > 3) return '';
      if (ldAt(c, q)?.[3] === 4) return '會寫字的人沒了，學了也留不住';
      if (t < P_.LOADS[s]) return `一年要經手 ${P_.LOADS[s].toLocaleString('en')} 馱以上`;
      return s === 0
        ? '要連續三代都這麼忙'
        : s === 1
          ? '貨要再多幾種，或跟人學'
          : s === 2
            ? '要和更多群人來往，或跟人學'
            : '要有國家的倉庫，或遇到會寫字的人';
    };
  function ledRows(c, S) {
    const q = S.q,
      s = stg(c, q),
      e = ldAt(c, q),
      j = ldPr(c, q),
      nd = needL(c, q);
    return [
      ['往來', `一年約 ${loadT(tv(c, q))}，573 縣裡排第 ${ranks(S)[c]}`],
      ['出產', [...LD.g[c]].map((g) => LD.good[g]).join('、')],
      ...(j >= 0 ? [['最常往來', `${cn(j, q)}，換${LD.good[[...LD.g[j]][0]]}`]] : []),
      ['怎麼記', LD.stage[s] + (s && s < 4 ? `，用${Ledger.MAT[ldK(c)].n}` : '')],
      ...(e ? [['為什麼', whyL(c, e)]] : []),
      ...(nd ? [['下一步', nd]] : []),
    ];
  }
  // 從記性到文字，一步一步
  function traceLedger(c, box = $('#tr')) {
    const q = Q(),
      L = LD.log[c].filter((e) => e[0] <= q),
      hd = panel(`${cn(c, q)}的帳`, L.length ? `最上面是最近的一步，圖是當時一筆帳的樣子。` : '到現在還是記在心裡。', box),
      ol = mk('ol');
    const pic = (g, q_) => {
      const z = mk('canvas'),
        d = Math.min(2, devicePixelRatio || 1);
      z.width = z.height = 74 * d;
      const x = z.getContext('2d');
      x.scale(d, d);
      if (g) tablet(x, 74, 74, c, q_, g);
      z.setAttribute('aria-hidden', 'true');
      return z;
    };
    for (const e of [...L].reverse()) {
      const li = mk('li', '', e[3] === 4 ? 'big' : ''),
        v = mk('div');
      v.append(mk('b', yname(e[1])), mk('span', LD.stage[e[3]]), mk('p', whyL(c, e)));
      if (e[3] < 4 || e[1] - e[6] > 0) v.append(mk('small', `這個理由撐了 ${Math.round((e[1] - e[6]) / 30)} 代。`));
      li.append(pic(e[3], e[0]), v);
      ol.append(li);
    }
    const li = mk('li'),
      v = mk('div');
    v.append(mk('b', '最早'), mk('span', '記在心裡'), mk('p', '東西少，來往的都是熟人，不用記。'));
    li.append(pic(0, 0), v);
    ol.append(li);
    box.replaceChildren(hd, ol);
  }
  // 往來的路：越粗走的貨越多，藍色虛線走海
  let LDR;
  function trades(S, al, sc) {
    LDR ??= new Map(WAY.P.map((r) => [Math.min(r[0], r[1]) * 1000 + Math.max(r[0], r[1]), r.slice(2)]));
    X.save();
    X.lineCap = X.lineJoin = 'round';
    const W_ = [0, 0.7, 1.4, 2.6, 4.2],
      F_ = [[], [], [], [], []];
    for (const e of LD.edge) {
      let k = 0;
      for (let i = 3; i < e.length && e[i] <= S.q; i += 2) k = e[i + 1];
      if (k < (sc < 2.3 ? 2 : 1) || (st.role && !(known(e[0] + 1) && known(e[1] + 1)))) continue;
      F_[k].push(e);
    }
    for (let k = 1; k < 5; k++)
      for (const e of F_[k]) {
        const a = P2(H.site[e[0]][0], H.site[e[0]][1]),
          b = P2(H.site[e[1]][0], H.site[e[1]][1]);
        if (
          a[2] < 0.15 ||
          b[2] < 0.15 ||
          (a[0] < -40 && b[0] < -40) ||
          (a[0] > w + 40 && b[0] > w + 40) ||
          (a[1] < -40 && b[1] < -40) ||
          (a[1] > h + 40 && b[1] > h + 40)
        )
          continue;
        X.beginPath();
        const r = e[2] === 2 && sc > 2.2 ? LDR.get(e[0] * 1000 + e[1]) : null;
        if (r)
          for (let i = 0; i < r.length; i += 2) {
            const p = P2(r[i], r[i + 1]);
            i ? X.lineTo(p[0], p[1]) : X.moveTo(p[0], p[1]);
          }
        else {
          X.moveTo(a[0], a[1]);
          const m = e[2] === 1 ? 0.14 : 0.03;
          X.quadraticCurveTo((a[0] + b[0]) / 2 - (b[1] - a[1]) * m, (a[1] + b[1]) / 2 + (b[0] - a[0]) * m, b[0], b[1]);
        }
        X.setLineDash(e[2] === 1 ? [5, 5] : []);
        const v = W_[k] * lerp(0.8, 1.5, ss(2, 3.4, sc));
        X.globalAlpha = al * (k > 2 ? 0.7 : 0.4);
        X.strokeStyle = '#1f130a';
        X.lineWidth = v + 1.8;
        X.stroke();
        X.globalAlpha = al * [0, 0.6, 0.8, 0.95, 1][k];
        X.strokeStyle = e[2] === 1 ? '#a9e3f2' : k > 2 ? '#ffe08a' : '#f0cf92';
        X.lineWidth = v;
        X.stroke();
      }
    X.restore();
  }
  /* ---------- 口音、詩、換文字：讀 verse.json 和 turn.json。規則見 VOICE_RULES.md ---------- */
  const VC = ['#2f9087', '#d2a445', '#7f8ed6', '#6b4a45', '#3c403c'],
    VCN = ['聽得懂也讀得懂', '聽不懂，讀得懂', '聽得懂，讀不懂', '都不懂', '說別種話'],
    KC = ['#b5503c', '#2f8f9d', '#8a63b8', '#d2a445', '#4d4a42'],
    KN = ['記意思', '記聲音', '借字記音', '拼法當記號', '還沒有文字'];
  // 這個縣在這一年用哪套字：{ s: 哪一套, u: 一個符號記什麼, a: 從哪一年用起 }
  function scr(c, y) {
    const a = TU.sw[c];
    let r = a[0];
    for (const x of a) if (x[0] <= y) r = x;
    return { s: r[1], u: TU.unit[r[2]], a: r[0] };
  }
  const bothAt = (c, y) => TU.both[c].find((b) => b[0] <= y && y < b[1]) || null,
    // 文字分四類：記意思、記聲音、借字記音、拼法當記號
    kindOf = (r) => (r.u === 'word' ? (r.s ? 3 : 0) : r.u === 'syllable' ? 2 : 1),
    kindAt = (c, q) => (used(2, c, H.Y[q]) ? kindOf(scr(c, H.Y[q])) : 4),
    isV = () => st.img <= -20,
    pm = () => VSE.poem[-20 - st.img],
    pi = () => -20 - st.img;
  // 一首詩在某縣某版的狀態：每個詞兩個數（耳、眼），後面是總分
  function vrow(i, c, q) {
    const p = VSE.poem[i];
    if (q < p.q) return null;
    const r = VSE.row[rleAt(VSE.at[i][c], q)];
    if (!r) return null;
    const n = p.w.length,
      g = (j) => (r.charCodeAt(n + j) - 40) * 2;
    return {
      w: [...r.slice(0, n)].map((x) => ((x = x.charCodeAt(0) - 48), x > 11 ? [0, x & 3, 1] : [x >> 2, x & 3, 0])),
      ear: g(0),
      eye: g(1),
      sense: g(2),
      sound: g(3),
      craft: g(4),
      rh: g(5),
    };
  }
  const vlev = (v) => VSE.lev[v >= 80 ? 0 : v >= 50 ? 1 : v >= 20 ? 2 : 3],
    verd = (r) => (!r ? 4 : r.ear >= 50 && r.eye >= 50 ? 0 : r.eye >= 50 ? 1 : r.ear >= 50 ? 2 : 3),
    vstate = (v) => ['完整', '殘缺', '沒了'][v >= 90 ? 0 : v >= 40 ? 1 : 2];
  // 自創語系：某樣東西的叫法從某一版開始，照這裡收到的音變走
  function from(v0, q0, c, q) {
    const a = CU.ch[c];
    let v = v0;
    for (let i = 0; i < a.length && a[i + 1] <= q; i += 2)
      if (a[i + 1] > q0) {
        if (a[i] < 0) v = from(v0, q0, -1 - a[i], a[i + 1]);
        else if (a[i] < 100) v = apply_(v, a[i]);
      }
    return v;
  }
  // 詩裡第 j 個詞，在這裡這時候怎麼念
  const VM = new Map();
  function vsay(i, j, c, q) {
    const k = [i, j, c, q].join();
    let r = VM.get(k);
    if (r !== undefined) return r;
    const p = VSE.poem[i],
      a = p.w[j];
    if (!p.f) r = rd(a, c, q)?.b || '';
    else if (hs(c, q) >= 0) r = '';
    else if (VSE.snd[a]) r = from(VSE.snd[a], p.q, c, q);
    else {
      const b = CU.con.indexOf(a);
      if (b < 0) r = rootOf(c, q, a);
      else {
        const h = words(p.c, p.q),
          w = words(c, q);
        r = w.t[b] === h.t[b] ? w.f[b] : from(h.f[b], p.q, c, q);
      }
    }
    if (VM.size > 9000) VM.clear();
    VM.set(k, r);
    return r;
  }
  const bare = (s) => s.replace(/[˥˦˧˨˩]+$/, ''),
    vline = (p, i) => {
      let a = 0;
      for (let k = 0; k < i; k++) a += p.l[k];
      return [a, a + p.l[i]];
    };
  const verses = (S) => ((S.vs ??= {})[pi()] ??= D.P.map((_, c) => vrow(pi(), c, S.q))),
    turns = (S) => (S.tk ??= D.P.map((_, c) => kindAt(c, S.q)));
  /* 口音：這裡的人聽不聽得懂那裡的人說話，讀不讀得懂他們寫的。用那 12 個詞量 */
  const voiceHome = () => st.vo ?? D.vp - 1;
  function accent(a, c, q) {
    const y = H.Y[q],
      x = wtext(a, q),
      z = wtext(c, q),
      d = (g, h) => ((g = Rules.dist(g, h)), g <= VSE.P.CLEAR ? 2 : g <= VSE.P.BLUR ? 1 : 0),
      same = words(a, q).t.map((t, i) => t === words(c, q).t[i]),
      ear = x.map((v, i) => (same[i] ? d(v[1], z[i][1]) : 0));
    let eye = null;
    if (used(2, a, y) && used(2, c, y)) {
      const r = scr(a, y),
        s = scr(c, y);
      if (r.s === s.s && (r.u === 'word') === (s.u === 'word')) {
        const fa = wtext(a, refq(a, q)),
          fc = wtext(c, refq(c, q));
        eye = x.map((v, i) => (r.u === 'word' ? (same[i] ? 2 : 1) : same[i] ? d(Rules.project(r.u, ...fa[i]), Rules.project(r.u, ...fc[i])) : 0));
      } else eye = x.map(() => 0);
    }
    const m = (v) => Math.round((v.reduce((p, w) => p + w, 0) * 50) / v.length);
    return { ear: m(ear), eye: eye ? m(eye) : 0, no: !eye, e: ear, i: eye, same };
  }
  const accents = (S) => ((S.ac ??= {})[voiceHome()] ??= D.P.map((_, c) => accent(voiceHome(), c, S.q)));
  // 換文字的原因寫成一句話
  const FN = (k) => Glyph.FAM[k][0];
  function whyTurn(c, e) {
    const [y, k, old_, to, ci] = e,
      r = TU.ref[e[5]],
      id = TU.cause[ci][0],
      kd = TU.kind[k],
      R_ = () => pname(r.realm, y),
      pc = () => Math.round((100 * r.mine) / (r.mine + r.theirs)),
      who = () =>
        id === 'court'
          ? `${R_()}管這裡，公文用${FN(to)}。國內會這兩套字的人裡，會${FN(to)}的占 ${pc()}%`
          : id === 'mass'
            ? `${R_()}國內會這兩套字的人裡，會${FN(to)}的占 ${pc()}%，辦事寫信都跟著用`
            : id === 'league'
              ? `${EK ? lgN(r.league) : '聯盟'}的帳要大家看得懂，盟裡會這兩套字的人有 ${pc()}% 會${FN(to)}`
              : id === 'trade'
                ? `做買賣的${cn(r.via, qOf(y))}那邊寫${FN(to)}`
                : id === 'faith'
                  ? `${LO.faith[r.faith][0]}的經書用${FN(to)}寫`
                  : id === 'school'
                    ? r.easier > 0
                      ? `學校要教全部的人，${FN(to)}好學，會讀的人能多 ${Math.round(r.easier / 10)}%`
                      : `學校要教全部的人，換成照這裡的話造的${FN(to)}`
                    : '';
    if (kd === 'try') return `${who()}。開始有人兩套並用。`;
    if (kd === 'done') return `${who()}。用新字的人過了八成五，舊字只剩老人和學者看得懂。`;
    if (kd === 'fail') return `換到一半沒人接著用，回到${FN(old_)}。外面的力道 ${r.pull}，擋著的 ${r.hold}。`;
    if (id === 'again') return `文字失傳過，回來時跟${cn(r.via, qOf(y))}學，用的是${FN(to)}。`;
    if (id === 'sound') return `${FN(to)}本來一字記一個意思。這裡說的是另一種話，借用 ${r.years} 年以後，只取字的聲音來拼自己的話。`;
    if (id === 'fossil')
      return `這套字是別種話的人帶來的，只有書吏會寫。用了 ${r.years} 年，寫的還是別人的話，念的是自己的話，整個拼法變成一個記號。`;
    if (id === 'spell') return `會讀的人到了 ${Math.round(r.readers / 10)}%，重新照自己的聲音拼。`;
    if (id === 'school') return `${CU.hw.n}。借來的字不合這裡的話，官府照發音造了${FN(to)}。`;
    return r.via !== undefined ? `有了文字，跟著官府用${FN(to)}。` : `有了文字，一開始就用${FN(to)}。`;
  }
  const qOf = (y) =>
      Math.max(
        0,
        H.Y.findLastIndex((v) => v <= y),
      ),
    headT = (e) => {
      const kd = TU.kind[e[1]],
        id = TU.cause[e[4]][0];
      return kd === 'try'
        ? `${FN(e[2])}、${FN(e[3])}並用`
        : kd === 'done'
          ? `換成${FN(e[3])}`
          : kd === 'fail'
            ? `${FN(e[3])}沒推成`
            : id === 'sound'
              ? '借字記音'
              : id === 'fossil'
                ? '拼法變成記號'
                : id === 'spell'
                  ? '重新照聲音拼'
                  : id === 'again'
                    ? `重新有字，用${FN(e[3])}`
                    : `用${FN(e[3])}`;
    };
  // 地名用某一套字寫的樣子，畫在小格子裡
  function signT(c, y, w, h, col = Skin.PAL[eraOf()].ink) {
    const z = mk('canvas'),
      d = Math.min(2, devicePixelRatio || 1),
      q = qOf(y);
    z.width = w * d;
    z.height = h * d;
    z.style.width = w + 'px';
    z.style.height = h + 'px';
    z.setAttribute('aria-hidden', 'true');
    const x = z.getContext('2d'),
      s = script(c, H.Y[q] < y && H.Y[q + 1] ? y : H.Y[q]);
    x.scale(d, d);
    Glyph.at(y);
    if (s.st) {
      const t = writ(c, q, s).w;
      if (s.fam) {
        const g = Glyph.size(t, s.fam);
        Glyph.script(x, t, s.fam, w / 2, h / 2, Math.min(30, (w - 8) / g[0], (h - 8) / g[1]), s.st, { c: col });
      } else Glyph.text(x, t, w / 2, h / 2, Math.min((w - 8) / [...t].length, h * 0.6), s.st, { c: col, y });
    }
    return z;
  }
  function turnRows(c, S) {
    const y = S.y,
      L = TU.log[c].filter((e) => e[0] <= y);
    if (!L.length) return [['文字', '還沒有']];
    const r = scr(c, y),
      e = [...L].reverse().find((v) => TU.kind[v[1]] !== 'try') || L[0],
      b = bothAt(c, y),
      n = L.filter((v) => ['done'].includes(TU.kind[v[1]]) || (TU.kind[v[1]] === 'begin' && v[2] >= 0)).length;
    return [
      ['現在用', used(2, c, y) ? `${FN(r.s)}，${UN[r.u] || r.u}` : '失傳了'],
      ['這是', `${KN[kindOf(r)]}的字，${yname(r.a)}用起`],
      ...(EK && styE(c, y) && used(2, c, y) ? [['寫法', `${styN(c, y)}，${whyY(styE(c, y))}`]] : []),
      ...(b ? [['正在並用', `${FN(b[2])}，${yname(b[0])}開始，${b[3] ? '後來換成了' : '後來沒推成'}`]] : []),
      ['為什麼', `${yname(e[0])}，${whyTurn(c, e)}`],
      ['換過', n ? `${n} 次` : '沒有換過'],
    ];
  }
  function traceTurn(c, box = $('#tr')) {
    const y = H.Y[Q()],
      L = TU.log[c].filter((e) => e[0] <= y),
      ol = mk('ol');
    for (const e of [...L].reverse()) {
      const kd = TU.kind[e[1]],
        li = mk('li', '', kd === 'done' || (kd === 'begin' && e[2] >= 0) ? 'big' : ''),
        v = mk('div');
      v.append(mk('b', yname(e[0])), mk('span', headT(e)), mk('p', whyTurn(c, e)));
      li.dataset.y = e[0];
      if (kd === 'try' || kd === 'done') v.append(mk('small', `外面的力道 ${e[7]}，擋著的 ${e[8]}。理由從${yname(e[6])}算起。`));
      li.append(signT(c, e[0], 74, 74), v);
      ol.append(li);
    }
    if (EK)
      for (const e of TU.vs[c].filter((v) => v[0] <= y)) {
        const li = mk('li'),
          v = mk('div');
        v.append(mk('b', yname(e[0])), mk('span', `寫法改成${EK.uk[e[1]]}部的`), mk('p', whyY(e)));
        li.append(mk('span'), v);
        li.dataset.y = e[0];
        const at = [...ol.children].find((x) => +x.dataset.y <= e[0]);
        at ? at.before(li) : ol.append(li);
      }
    box.replaceChildren(panel(`${cn(c)}換過的文字`, L.length ? '最上面是最近的一次，圖是當時寫這裡的地名。' : '到現在還沒有文字。', box), ol);
  }
  // 詩的縣卡
  function verseRows(c, S) {
    const p = pm(),
      r = vrow(pi(), c, S.q),
      y = S.y;
    if (S.q < p.q) return [['詩', `〈${p.n}〉${yname(p.y)}才寫成`]];
    const o = [['詩', `〈${p.n}〉，${yname(p.y)}寫在${D.P[p.c].n}`]];
    if (!r) return [...o, ['聽', `這裡說${CU.fam[CU.lang[langAt(c, S.q)].f]}，聽不懂`], ['讀', '用的字也不一樣']];
    const kin = CU.lang[langAt(c, S.q)].f === p.f;
    if (!kin) return [...o, ['聽', '說的是另一種話，聽不懂'], ['讀', r.eye >= 50 ? '用同一套記意思的字，一個字一個字認，懂大意' : '讀不懂']];
    const e = vwhy(pi(), c, S.q);
    o.push(
      ['耳朵', `照當年的口音念，聽懂 ${r.ear}%：${vlev(r.ear)}`],
      ['眼睛', used(2, c, y) ? `看當年寫下的字，讀懂 ${r.eye}%：${vlev(r.eye)}${e ? '。' + e : ''}` : '這裡沒有人識字'],
    );
    o.push([VSE.kind[p.k][0], `用現在的口音念，${vstate(r.craft)}`]);
    if (p.r && p.k !== 'rhyme') o.push(['押韻', vstate(r.rh)]);
    const g = r.w.map((v, i) => [i, v]).filter(([, v]) => v[2]);
    if (g.length)
      o.push([
        '不說了的詞',
        [...new Set(g.map(([i]) => p.w[i] + (VSE.syn[p.w[i]] && !p.f ? `（多半改說${VSE.syn[p.w[i]]}）` : '')))].slice(0, 5).join('、'),
      ]);
    return o;
  }
  // 為什麼讀不懂：字換掉了，還是拼法跟不上
  function vwhy(i, c, q) {
    const p = VSE.poem[i],
      a = scr(p.c, p.y),
      b = scr(c, H.Y[q]);
    if (!used(2, c, H.Y[q])) return '';
    if (a.s !== b.s) return `當年用${FN(a.s)}，這裡現在用${FN(b.s)}`;
    if ((a.u === 'word') !== (b.u === 'word')) return a.u === 'word' ? '同樣的字，這裡只拿來記音' : '同樣的字，這裡把整個拼法當記號';
    return '';
  }
  function traceVerse(c, box = $('#tr'), i = pi()) {
    const p = VSE.poem[i],
      q = Math.max(Q(), p.q),
      r = vrow(i, c, q),
      hd = panel(`〈${p.n}〉在${cn(c)}`, `${CU.fam[p.f]}的詩，${VSE.kind[p.k][0]}：${VSE.kind[p.k][1]}。`, box),
      W_ = mk('div', '', 'vs');
    p.l.forEach((_, l) => {
      const [a, b] = vline(p, l),
        P_ = mk('div', '', 'vl');
      for (let j = a; j < b; j++) {
        const t = mk('span', '', 'vw e' + (r ? r.w[j][0] : 0) + ' i' + (r ? r.w[j][1] : 0) + (r?.w[j][2] ? ' gone' : ''));
        t.append(mk('b', p.w[j]), mk('i', bare(vsay(i, j, p.c, p.q)) || '—'), mk('u', bare(vsay(i, j, c, q)) || '—'));
        P_.append(t);
      }
      P_.append(mk('p', p.say[l]));
      W_.append(P_);
    });
    const ol = mk('ol'),
      ev = [];
    let was = null;
    for (let k = p.q; k <= Q(); k++) {
      const v = vrow(i, c, k);
      if (!v) continue;
      const s = [v.ear, v.eye].map((x) => (x >= 80 ? 0 : x >= 50 ? 1 : x >= 20 ? 2 : 3)),
        cr = v.craft >= 90 ? 0 : v.craft >= 40 ? 1 : 2,
        y = H.Y[k];
      if (!was) ev.push([y, '一開始', `耳朵：${VSE.lev[s[0]]}。眼睛：${used(2, c, y) ? VSE.lev[s[1]] : '沒有人識字'}。`]);
      else {
        if (s[0] > was[0]) ev.push([y, `耳朵：${VSE.lev[s[0]]}`, v.ear < 50 ? '音變了，有些詞也不說了。' : '有幾個詞聽不出來了。']);
        if (s[1] !== was[1])
          ev.push([y, `眼睛：${VSE.lev[s[1]]}`, s[1] > was[1] ? vwhy(i, c, k) || '有些詞不說了，字也慢慢沒人認得。' : '學會了寫這首詩的那套字。']);
        if (cr > was[2])
          ev.push([
            y,
            `${VSE.kind[p.k][0]}${vstate(v.craft)}`,
            p.k === 'rhyme'
              ? '韻腳：' +
                p.g
                  .flat()
                  .map((j) => p.w[j] + ' ' + bare(vsay(i, j, c, k)))
                  .join('、')
              : '用這裡的口音念，不合原來的安排了。',
          ]);
      }
      was = [s[0], s[1], cr];
    }
    for (const [y, t, w] of ev.reverse()) {
      const li = mk('li'),
        v = mk('div');
      v.append(mk('b', yname(y)), mk('span', t), mk('p', w));
      li.append(v);
      ol.append(li);
    }
    const key = mk('p', '', 'vk');
    key.innerHTML =
      '每個詞下面，上一行是當年當地的念法，下一行是這裡現在的念法。<b class="e2">亮</b>聽得懂，<b class="e1">半亮</b>猜得出，<b class="e0">暗</b>聽不懂。底線：<b class="i2">實線</b>讀得懂，<b class="i1">虛線</b>字還認得，沒有線讀不懂，<b class="i3">紅線</b>會看錯。';
    ol.className = 'vo';
    box.replaceChildren(hd, W_, key, ol);
  }
  function accentRows(c, S) {
    const a = voiceHome(),
      r = accents(S)[c],
      q = S.q,
      y = S.y,
      x = scr(a, y),
      z = scr(c, y);
    if (a === c) return [['口音', '以這裡為準。點別的縣，看那裡的人聽不聽得懂這裡說話']];
    const j = r.e.findIndex((v) => v < 2),
      w = words(a, q).f,
      v = words(c, q).f;
    return [
      ['聽', `${cn(a, q)}的人說話，這裡聽懂 ${r.ear}%：${vlev(r.ear)}`],
      ['讀', r.no ? '有一邊還沒有文字' : `${cn(a, q)}的人寫字，這裡讀懂 ${r.eye}%：${vlev(r.eye)}`],
      ...(r.no ? [] : [['用什麼字', x.s === z.s ? `都用${FN(x.s)}，${KN[kindOf(x)]}` : `那邊${FN(x.s)}，這邊${FN(z.s)}`]]),
      ...(j >= 0 ? [['例如', `「${CU.con[j]}」那邊說 ${w[j]}，這邊說 ${v[j]}`]] : []),
      ...(!r.no && x.s === z.s && kindOf(x) === 0 && r.ear < 50 ? [['為什麼讀得懂', '字記的是意思，不管怎麼念']] : []),
    ];
  }
  /* ---------- 經濟：讀 econ.json。從換東西到聯盟，各地的錢靠金屬換算；規則見 ECONOMY_RULES.md ---------- */
  let EK;
  const ECC = ['#3b4046', '#6d6a54', '#8f8350', '#b98d43', '#d9a83c', '#e8c766', '#b9b4e2', '#5fc3cf'],
    MNC = {
      貝: '#d49bab',
      鹽: '#b4d0da',
      帛: '#8c98cf',
      玉: '#5fae86',
      羊: '#a98a66',
      穗: '#d8c264',
      石: '#878d91',
      陶: '#b5714e',
      魚: '#6fa6bf',
      木: '#7a8a4e',
      銅: '#c26a33',
      鐵: '#5c6c80',
      銀: '#d5d9dc',
      金: '#e8b62c',
      錫: '#93aba1',
      鋁: '#a9b9c9',
      紙: '#c4aee0',
      數: '#53b8c9',
    },
    GRC = ['#8a4a3a', '#b48a63', '#5b5f5a', '#5f9a7c', '#2f9f86'],
    GRN = ['掉到六成以下', '少了一到四成', '差不多', '多了一到六成', '長到 1.6 倍以上'],
    INC = ['#3b4046', '#5b6a52', '#8c9a58', '#c9ae4c', '#efd27a'],
    INN = ['不到一天', '一到三天', '三到十天', '十到三十天', '三十天以上'],
    CNC = ['#b0452f', '#c98a6c', '#5b5f5a', '#79a98c', '#2f9f86'],
    CNN = ['淨付出半天工以上', '淨付出一點', '差不多打平', '淨賺一點', '淨賺半天工以上'],
    BR_ = ['#43504f', '#c0563f', '#c9973a', '#5a93b5', '#8f7bc4'],
    BRN = ['祖上的話一路傳下來', '改過口，因為征服', '改過口，因為開墾和逃難', '改過口，因為買賣討生活', '改過口，因為官府、學校'],
    // 誰、什麼時候：[年, …] 的紀錄取不晚於那年的最後一筆
    lastY = (L, y) => {
      let r = null;
      for (const e of L) {
        if (e[0] > y) break;
        r = e;
      }
      return r;
    },
    stgE = (c, y) => lastY(EK.st[c], y)?.[1] ?? 0,
    monE = (c, y) => lastY(EK.mo[c], y)?.[1] ?? null,
    trdM = (c, y) => lastY(EK.tm[c], y)?.[1] ?? null,
    lgeE = (c, y) => {
      const a = EK.lm[c];
      let r = -1;
      for (let i = 0; i < a.length && a[i] <= y; i += 2) r = a[i + 1];
      return r;
    },
    grE = (c, q) => (EK ? 2 ** ((EK.gr[c].charCodeAt(q) - 60) / 24) : 1),
    matE = (c, q) => (2 ** ((EK.mat[c].charCodeAt(q) - 35) / 4) - 1) / 1000, // 一個人一年換進的東西，值幾天工（照機器以前的工價）
    coinE = (c, q) => {
      const v = EK.coin[c].charCodeAt(q) - 80;
      return (Math.sign(v) * (2 ** (Math.abs(v) / 2) - 1)) / 1000;
    },
    skE = (c, q) => (2 ** ((EK.sk[c].charCodeAt(q) - 35) / 3) - 1) / 1000, // 一個人手上的金屬值幾天工
    smE = (c, q) => EK.metal[EK.sm[c].charCodeAt(q) - 36]?.[0] ?? null,
    loadE = (c, q) => 2 ** ((EK.t[c].charCodeAt(q) - 35) / 2.2) - 1,
    gnE = (c, q) => EK.gn[c].charCodeAt(q) - 35,
    MIX = (m) => EK.metal.findIndex((v) => v[0] === m),
    // 一兩金屬在這裡值幾天工；沒有是 null
    worE = (m, c, q) => {
      const i = MIX(m),
        k = EK.wk[i];
      if (k) {
        const v = EK.wo[i][c].charCodeAt(q);
        return v === 35 ? null : (k[0] * 2 ** ((v - 36) / k[1])) / 1e6;
      }
      const a = EK.wo[i][c];
      let r = -1;
      for (let j = 0; j < a.length && a[j] <= q; j += 2) r = a[j + 1];
      return r < 0 ? null : r / 1e6;
    },
    TCI = { bronze: 1, iron: 3, paper: 6, ship: 8, steam: 9, electric: 11, net: 13, star: 16 },
    madeE = (m, c, y) => used(TCI[EK.metal[MIX(m)][1]], c, y),
    lgN = (l) => {
      // 同一個部落後來又牽頭結盟：後鶴盟、第三鶴盟
      const k = EK.uk[EK.lg[l].u];
      let n = 0;
      for (let i = 0; i <= l; i++) n += EK.uk[EK.lg[i].u] === k;
      return (n < 2 ? '' : n < 3 ? '後' : `第${'三四五六七八九十'[n - 3] || n}`) + k + '盟';
    },
    tms = (v) => (v < 100 ? '不到一成' : v < 1000 ? `${Math.round(v / 100)} 成` : v < 1e6 ? `${+(v / 1000).toPrecision(2)} 倍` : '上千倍'),
    byN = (b, y) => (b[0] === 'r' ? pname(+b.slice(1), y) : lgN(+b.slice(1))),
    // 錢的名字、單位、一單位值幾天工
    monN = (m, y) =>
      !m
        ? '沒有固定的錢'
        : m[1] === '@'
          ? byN(m.slice(2), y) + ({ 紙: '紙鈔', 數: '數字錢' }[m[0]] || m[0] + '錢')
          : EK.good[m]
            ? EK.good[m][0]
            : m + '塊，秤重算',
    monU = (m, y) =>
      m[1] === '@'
        ? m[0] === '紙' || m[0] === '數'
          ? ['元', byN(m.slice(2), y) + '錢']
          : ['枚', byN(m.slice(2), y) + m[0] + '錢']
        : EK.good[m]
          ? [EK.good[m][1], EK.good[m][0]]
          : ['兩', m],
    monW = (m, c, q) =>
      !m ? null : m[1] === '@' ? (m[0] === '紙' || m[0] === '數' ? 0.01 : worE(m[0], c, q) / 10) : EK.good[m] ? EK.good[m][2] / 1e6 : worE(m, c, q),
    MNK = (m) => (m ? m[0] : null),
    num_ = (n) => n.toLocaleString('en'),
    sg3 = (v) =>
      v >= 1e8
        ? `${+(v / 1e8).toPrecision(2)} 億`
        : v >= 1e4
          ? `${+(v / 1e4).toPrecision(2)} 萬`
          : v >= 100
            ? num_(Math.round(+v.toPrecision(2)))
            : v >= 0.01
              ? `${+v.toPrecision(2)}`
              : v > 0
                ? `${+v.toFixed(4)}`
                : '0',
    eref = (e, i) => EK.ref[e[i]],
    ecz = (i) => EK.cause[i][0],
    // 一個聯盟這時候有哪些縣、幾個部落、盟主在哪
    lgOf = (S) => (S.lgv ??= D.P.map((_, c) => (S.own[c] ? -1 : lgeE(c, S.y)))),
    lgHub = (l, y) => {
      let u = EK.lg[l].u;
      for (const [a, b] of EK.lg[l].mv) if (a <= y) u = b;
      return u;
    },
    lgSeat = (l, S) => {
      const u = lgHub(l, S.y),
        v = lgOf(S);
      let b = -1;
      v.forEach((k, c) => k === l && EK.u[c] === u && (b < 0 || EK.t[c].charCodeAt(S.q) > EK.t[b].charCodeAt(S.q)) && (b = c));
      if (b < 0) v.forEach((k, c) => k === l && (b < 0 || EK.t[c].charCodeAt(S.q) > EK.t[b].charCodeAt(S.q)) && (b = c));
      return b;
    },
    lgUnits = (l, S) => [...new Set(lgOf(S).flatMap((k, c) => (k === l ? [EK.u[c]] : [])))],
    unitN = (u, S) => {
      const c = D.P.findIndex((_, i) => EK.u[i] === u && !S.own[i]),
        k = c < 0 ? -1 : tbi(EK.u[EK.uc[u]] === u && !S.own[EK.uc[u]] ? EK.uc[u] : c, S.q);
      return k >= 0 ? tbN(k) : cn(EK.uc[u], S.q);
    },
    lgCol = (l) => TBC[(l * 7 + 3) % TBC.length],
    joinE = (c, l, y) =>
      [...EK.lg[l].ev].reverse().find((e) => e[2] === EK.u[c] && e[0] <= y && !['state', 'found', 'drift', 'revolt'].includes(ecz(e[1]))),
    /* ---- 為什麼 ---- */
    pct = (v) => `${Math.round(v / 10)}%`,
    whyS = (c, e) => {
      const r = eref(e, 3),
        k = ecz(e[2]);
      return {
        swap: () => `和${cn(r.via)}那邊一直有東西可換，一年 ${sg3(r.loads)} 馱。`,
        ring: () => `和 ${r.groups} 群人有往來，換來的東西可以再拿去跟別人換。`,
        weigh: () => `和不熟的人做買賣，都用${r.metal}，秤多重算多少。`,
        mint: () => `${byN(r.by, e[0])}作保，不用每次秤。`,
        bill: () => '有字有紙，欠條寫下來就能轉給別人。',
        bank: () => `${byN(r.by, e[0])}印的紙也有人收。`,
        net: () => '錢變成帳上的一筆數字。',
        fade: () => `一年只剩 ${sg3(r.loads)} 馱貨，用不著那麼麻煩。`,
        lost: () => `少了${r.need}。`,
      }[k]();
    },
    whyMo = (c, e) => {
      const r = eref(e, 3),
        k = ecz(e[2]);
      return {
        first: () => (e[1] && !EK.good[e[1]] ? '身邊的人都肯收，也不會壞。' : `身邊最多人肯收${e[1] ? monU(e[1], e[0])[1] : ''}。`),
        taken: () => `往來的人有 ${pct(r.share)} 收這種，跟著用。`,
        edict: () => `${byN(r.by, e[0])}規定用這種。`,
        mass: () => `工廠做得出${r.metal}了，要多少有多少，不能再當錢。`,
        fade: () => '往來少了，回到東西換東西。',
        lost: () => '作保的人沒了，改回秤重。',
      }[k]();
    },
    whyG = (e, l, S) => {
      const r = eref(e, 3),
        k = ecz(e[1]),
        n = unitN(e[2], S);
      return {
        trade: () => {
          // 剛結盟的兩邊，寫比較離不開對方的那一邊
          const o = EK.lg[l].ev.find((v) => v[0] === e[0] && v[2] === r.with && ecz(v[1]) === 'trade');
          return o && eref(o, 3).share > r.share
            ? `${EK.uk[r.with]}部有 ${pct(eref(o, 3).share)} 的買賣是和${n}做的。`
            : `${n}有 ${pct(r.share)} 的買賣是和${EK.uk[r.with]}部那邊做的。`;
        },
        guard: () => `${n}旁邊來了${pname(r.foe, e[0])}，一起擋。`,
        war: () => `${EK.uk[r.by]}部兵力是對方的 ${tms(r.power)}，把${n}打下來。`,
        merge: () => `${n}原來的${lgN(r.with)}併進來，兩邊有 ${pct(r.share)} 的買賣是一起做的。`,
        drift: () => `${n}和盟裡的買賣只剩 ${pct(r.share)}，自己走了。`,
        revolt: () => `盟主兵力只有${n}的 ${tms(r.power)}，管不住了。`,
        split: () => `從${lgN(r.from)}拆出來，${n}跟著走。`,
        state: () => `${n}歸了${pname(r.realm, e[0])}。`,
        found: () => `${n}從盟裡出來，建了${pname(r.realm, e[0])}。`,
      }[k]();
    },
    /* ---- 改口 ---- */
    whyV = (e) => {
      const r = CU.mr[e[6]],
        k = CU.mc[e[5]][0],
        v = cn(r.via);
      return {
        war: () => `${pname(r.realm, e[1])}打下這裡，${v}那邊的人帶著家眷和駐軍搬來。`,
        land: () => `${v}人多地少，有人過來開墾。`,
        work: () => `這裡好做買賣，${v}那邊的人搬來討生活。`,
        flee: () => (r.dis >= 0 && DZ ? `${yname(DZ.ev[r.dis].y)}${zK(DZ.ev[r.dis])}，${v}的人逃過來。` : `${v}毀了，人逃過來。`),
        learn: () => `沒有人搬來，是官府、學校或買賣要用${v}那邊的話。`,
        revive: () => '照著舊書，把不說的話學回來。',
      }[k]();
    },
    headV = (e) => {
      const [, , k, l, o, , , s] = e;
      return k === 0
        ? `來了說${lname(l)}的人，占 ${pct(s)}`
        : k === 1
          ? `過半了，改說${lname(l)}`
          : `說${lname(l)}的人改說${lname(o)}，最多時占過 ${pct(s)}`;
    },
    mvAt = (c, q) => CU.mv[c].filter((e) => e[0] <= q),
    brK = (c, q) => {
      const e = mvAt(c, q).findLast((v) => v[2] === 1);
      return e ? { war: 1, land: 2, flee: 2, work: 3, learn: 4, revive: 4 }[CU.mc[e[5]][0]] : 0;
    };
  // 同一套字，各地寫法不同。回傳 [年, 照哪個部落, 原因, 憑據, 起算]
  const styE = (c, y) => lastY(TU.vs[c], y),
    styN = (c, y) => ((e) => (e ? EK.uk[e[1]] + '部寫法' : ''))(styE(c, y)),
    whyY = (e) => {
      const r = TU.ref[e[3]],
        k = TU.vc[e[2]][0];
      return {
        own: () => '這裡的人自己寫成一種。',
        kin: () => `同一個部落，跟${cn(r.via)}寫得一樣。`,
        league: () => (r.league === undefined ? `盟裡${cn(r.via)}教的。` : `${lgN(r.league)}裡最多人這樣寫，帳要大家看得懂。`),
        court: () => (r.realm === undefined ? `${cn(r.via)}的官府教的。` : `${pname(r.realm, e[0])}的公文這樣寫。`),
        trade: () => `和${cn(r.via)}做買賣，跟著那邊寫。`,
      }[k]();
    };
  function tongueRows(c, S) {
    const q = S.q,
      L = mvAt(c, q),
      b = biAt(c, q),
      e = L.findLast((v) => v[2] === 1),
      m = L.findLast((v) => v[2] === 2),
      n = L.findLast((v) => v[2] === 0),
      f0 = CU.F[c],
      l = langAt(c, q);
    return [
      ['現在說', lname(l) + (CU.lang[l].f !== f0 ? `，屬${CU.fam[CU.lang[l].f]}；祖上說${CU.fam[f0]}` : '')],
      ...(b ? [['也有人說', `${lname(b[0])}，約 ${b[1]}%`]] : []),
      ...(e
        ? [
            ['改口', `${yname(e[1])}改說這種話，從有人搬來算起 ${Math.max(1, Math.round((e[1] - e[8]) / 30))} 代`],
            ['為什麼', whyV(e)],
          ]
        : [['改口', '沒有改過']]),
      ...(m && (!e || m[1] > e[1])
        ? [['融進來的人', `${yname(m[1])}，${headV(m)}`]]
        : !e && n
          ? [['來過的人', `${yname(n[1])}，${headV(n)}。${whyV(n)}`]]
          : []),
    ];
  }
  function traceTongue(c, box = $('#tr')) {
    const L = mvAt(c, Q()),
      ol = mk('ol', '', 'vo');
    for (const e of [...L].reverse()) {
      const li = mk('li', '', e[2] === 1 ? 'big' : ''),
        v = mk('div');
      v.append(mk('b', yname(e[1])), mk('span', headV(e)), mk('p', whyV(e)));
      if (e[2]) v.append(mk('small', `從第一批人算起 ${Math.max(1, Math.round((e[1] - e[8]) / 30))} 代。`));
      li.append(v);
      ol.append(li);
    }
    box.replaceChildren(
      panel(
        `${cn(c)}說過的話`,
        L.length ? '最上面是最近的一次。人搬來不一定會改口，要看來多少人、那種話好不好用。' : '沒有外地人大批搬來過，一直說祖上的話。',
        box,
      ),
      ol,
    );
  }
  /* ---- 經濟的縣卡 ---- */
  const parity = (c, S) => {
      const m = monE(c, S.y);
      if (!m) return null;
      const w_ = monW(m, c, S.q),
        ag = worE('銀', c, S.q),
        cu = worE('銅', c, S.q),
        [u] = monU(m, S.y);
      if (!w_) return null;
      const f = (n, x, y) => `${sg3((n * w_) / x)} 兩${y}`,
        o = [];
      let n = 1;
      const base = ag && MNK(m) !== '銀' ? [ag, '銀'] : cu && MNK(m) !== '銅' ? [cu, '銅'] : null;
      if (base) while ((n * w_) / base[0] < 0.1 && n < 1e6) n *= 10;
      if (base) o.push(f(n, ...base));
      if (base?.[1] === '銀' && cu && MNK(m) !== '銅' && cu > 0.0005) o.push(f(n, cu, '銅'));
      return { t: `${num_(n)} ${u}${monU(m, S.y)[1]} ＝ ${o.join(' ＝ ') || `${sg3(n * w_)} 天工`}`, w: w_, u };
    },
    // 最近的、用不同錢的地方
    rival = (c, S) => {
      const m = monE(c, S.y);
      let b = -1,
        d = 1e18;
      if (m)
        D.P.forEach((_, j) => {
          const z = monE(j, S.y);
          if (!z || z === m || (st.role && !known(j + 1))) return;
          const e = (H.site[j][0] - H.site[c][0]) ** 2 + (H.site[j][1] - H.site[c][1]) ** 2;
          if (e < d) ((d = e), (b = j));
        });
      return b;
    },
    swapT = (c, j, S) => {
      const a = monE(c, S.y),
        b = monE(j, S.y),
        x = monW(a, c, S.q),
        y = monW(b, j, S.q);
      if (!x || !y) return null;
      let n = 1;
      while ((n * x) / y < 1 && n < 1e6) n *= 10;
      const t = (m) => monU(m, S.y).join('');
      return `${num_(n)} ${t(a)} 換 ${sg3((n * x) / y)} ${t(b)}`;
    };
  function econRows(c, S) {
    const y = S.y,
      q = S.q,
      s = stgE(c, y),
      e = lastY(EK.st[c], y),
      m = monE(c, y),
      l = S.own[c] ? -1 : lgeE(c, y),
      t = trdM(c, y),
      k = st.ec;
    if (k === 'm') {
      const p = parity(c, S),
        j = rival(c, S),
        g = lastY(EK.mo[c], y),
        ok = EK.metal.filter(([x]) => worE(x, c, q) !== null),
        z = j >= 0 ? swapT(c, j, S) : null;
      return [
        ['這裡的錢', m ? monN(m, y) : `還沒有，${s ? '東西換東西' : '自己夠用'}`],
        ...(p ? [['值多少', p.t]] : []),
        ...(z ? [[`和${cn(j)}換`, z]] : []),
        ...(g && m ? [['為什麼用它', whyMo(c, g)]] : []),
        ['對外結帳', t ? `用${t}，秤重` : '還沒有固定用哪種金屬'],
        ...(ok.length
          ? [
              [
                '能當錢的金屬',
                ok
                  .filter(([x]) => !madeE(x, c, y))
                  .map(([x]) => x)
                  .join('、') || '沒有了，全都做得出來',
              ],
            ]
          : []),
        ...(ok.some(([x]) => madeE(x, c, y))
          ? [
              [
                '不能當錢的',
                ok
                  .filter(([x]) => madeE(x, c, y))
                  .map(([x]) => x)
                  .join('、') + '，工廠做得出來',
              ],
            ]
          : []),
      ];
    }
    if (k === 'l') {
      if (S.own[c]) return [['聯盟', `歸${pname(S.own[c])}管，不在聯盟裡`]];
      if (l < 0)
        return [
          ['聯盟', '沒有加入'],
          ['來往的部落', `${gnE(c, q)} 群`],
        ];
      const g = EK.lg[l],
        u = lgUnits(l, S),
        h = lgSeat(l, S),
        j = joinE(c, l, y),
        a = monE(h, y),
        r = scr(h, y);
      return [
        ['聯盟', `${lgN(l)}，${yname(g.y)}起，${u.length} 個部落`],
        ['盟主', `${unitN(lgHub(l, y), S)}，在${cn(h, q)}`],
        [
          '有誰',
          u
            .slice(0, 7)
            .map((x) => unitN(x, S))
            .filter((v, i, w_) => w_.indexOf(v) === i)
            .join('、') + (u.length > 7 ? '等' : ''),
        ],
        ...(j ? [['怎麼進來的', `${yname(j[0])}，${whyG(j, l, S)}`]] : []),
        ['同一種錢', a ? `盟主用${monN(a, y)}${m === a ? '，這裡也用' : m ? `，這裡用${monN(m, y)}` : ''}` : '還沒有'],
        [
          '同一種字',
          used(2, h, y)
            ? `盟主用${FN(r.s)}，${styN(h, y)}${used(2, c, y) ? (scr(c, y).s !== r.s ? `；這裡用${FN(scr(c, y).s)}` : styE(c, y)?.[1] === styE(h, y)?.[1] ? '；這裡也一樣' : `；這裡是${styN(c, y)}`) : '；這裡還沒有字'}`
            : '還沒有字',
        ],
      ];
    }
    if (k === 'w' || k === 'c') {
      const a = matE(c, q),
        b = coinE(c, q),
        z = smE(c, q);
      return [
        ['換到的東西', `一個人一年值 ${sg3(a)} 天工`],
        ['錢', Math.abs(b) < 0.02 ? '進出差不多' : `一個人一年淨${b > 0 ? '賺' : '付'} ${sg3(Math.abs(b))} 天工`],
        [
          '出產',
          [...LD.g[c]].map((x) => LD.good[x]).join('、') +
            (EK.mine.some((v, i) => v.includes(c) && worE(EK.metal[i][0], c, q) !== null)
              ? `；有${EK.mine.flatMap((v, i) => (v.includes(c) ? [EK.metal[i][0]] : [])).join('、')}礦`
              : ''),
        ],
        ...(z ? [['手上的金屬', `一個人約值 ${sg3(skE(c, q))} 天工，最值錢的是${z}`]] : []),
        ['一年經手', `約 ${loadT(loadE(c, q))}`],
      ];
    }
    if (k === 'g') {
      const g = grE(c, q);
      return [
        ['人口', big(folks(c, y)) + '人'],
        ['因為交通', `是不做買賣時的 ${g.toPrecision(2)} 倍`],
        ['經手的貨', `一年約 ${loadT(loadE(c, q))}，和 ${gnE(c, q)} 群人來往`],
        ['為什麼', g > 1.15 ? '在路口或水口，貨都從這裡過，人跟著搬來' : g < 0.85 ? '離大路遠，人慢慢搬去方便的地方' : '不特別方便，也不特別偏僻'],
      ];
    }
    const nx = s < 7 ? EK.stage[s + 1] : null;
    return [
      ['買賣', `${EK.stage[s]}${e ? `，${yname(e[0])}起` : ''}`],
      ...(e ? [['為什麼', whyS(c, e)]] : []),
      ['一年經手', `約 ${loadT(loadE(c, q))}，和 ${gnE(c, q)} 群人來往`],
      ['錢', m ? monN(m, y) : '沒有，東西換東西'],
      ...(l >= 0 ? [['聯盟', lgN(l)]] : []),
      ...(nx ? [['下一步', `${nx}，一年要 ${sg3(EK.loads[s + 1])} 馱以上`]] : []),
    ];
  }
  function traceEcon(c, k, box = $('#tr')) {
    const S = snap(),
      y = S.y,
      ol = mk('ol', '', 'vo'),
      put = (t, h_, p, b, sm) => {
        const li = mk('li', '', b ? 'big' : ''),
          v = mk('div');
        v.append(mk('b', yname(t)), mk('span', h_), mk('p', p));
        if (sm) v.append(mk('small', sm));
        li.append(v);
        ol.append(li);
      };
    if (k === 'm') {
      const L = [...EK.mo[c].map((e) => [...e, 0]), ...EK.tm[c].map((e) => [...e, 1])]
        .filter((e) => e[0] <= y)
        .sort((a, b) => b[0] - a[0] || a[4] - b[4]);
      for (const e of L)
        put(
          e[0],
          e[4] ? (e[1] ? `對外用${e[1]}結帳` : '不再用金屬結帳') : e[1] ? monN(e[1], e[0]) : '東西換東西',
          whyMo(c, e),
          !e[4] && e[1] && e[1][1] === '@',
        );
      return box.replaceChildren(
        panel(`${cn(c)}用過的錢`, L.length ? '最上面是最近的一次。自己人用的錢和對外結帳的金屬，可以是兩種東西。' : '到現在還是東西換東西。', box),
        ol,
      );
    }
    if (k === 'l') {
      const l = lgeE(c, y);
      if (l < 0) {
        const L = [];
        for (let i = 0; i < EK.lm[c].length && EK.lm[c][i] <= y; i += 2) L.push([EK.lm[c][i], EK.lm[c][i + 1]]);
        for (const [a, b] of L.reverse())
          put(a, b < 0 ? '離開聯盟' : `加入${lgN(b)}`, b < 0 ? '' : ((j) => (j ? whyG(j, b, S) : ''))(joinE(c, b, a)), b >= 0);
        return box.replaceChildren(panel(`${cn(c)}和聯盟`, L.length ? '最上面是最近的一次。' : '從來沒有加入過聯盟。', box), ol);
      }
      const g = EK.lg[l],
        gp = [];
      // 同一年、同一個理由的事合成一筆
      for (const e of g.ev) {
        const o = gp.at(-1);
        if (o && o[0] === e[0] && o[1] === e[1] && !['trade', 'guard', 'drift', 'revolt'].includes(ecz(e[1]))) o[4].push(e[2]);
        else gp.push([...e, [e[2]]]);
      }
      const L = [...gp.map((e) => [e[0], 0, e]), ...g.mv.map((e) => [e[0], 1, e])].filter((e) => e[0] <= y).sort((a, b) => b[0] - a[0]);
      let was = '';
      for (const [t, z, e] of L.slice(0, 60)) {
        if (z) {
          const t_ = `換${EK.uk[e[1]]}部當盟主`;
          if (t_ !== was) put(t, t_, '那裡的買賣變得最多。');
          was = t_;
        } else {
          const cz = ecz(e[1]);
          const nm = e[4].map((u) => EK.uk[u] + '部').join('、'),
            r = eref(e, 3);
          put(
            t,
            cz === 'merge'
              ? `${lgN(r.with)}併進來`
              : cz === 'war'
                ? `打下${nm}`
                : cz === 'state'
                  ? `${nm}歸了國家`
                  : cz === 'found'
                    ? `${nm}建國`
                    : cz === 'split'
                      ? `從${lgN(r.from)}拆出來`
                      : ['drift', 'revolt'].includes(cz)
                        ? `${nm}走了`
                        : `${nm}加入`,
            cz === 'merge'
              ? `${nm}。兩邊有 ${pct(r.share)} 的買賣是一起做的。`
              : cz === 'war'
                ? `${EK.uk[r.by]}部的兵力是對方的 ${tms(r.power)}。`
                : cz === 'split'
                  ? `有兩個差不多大的老大，${nm}跟著走。`
                  : cz === 'state'
                    ? `歸${pname(r.realm, e[0])}管，不在盟裡了。`
                    : whyG(e, l, S),
            cz === 'war' || cz === 'found',
          );
        }
      }
      return box.replaceChildren(panel(`${lgN(l)}的來歷`, `${yname(g.y)}開始。最上面是最近的事，部落用剛結盟時的老名字。`, box), ol);
    }
    const L = EK.st[c].filter((e) => e[0] <= y);
    for (const e of [...L].reverse())
      put(e[0], EK.stage[e[1]], whyS(c, e), ['weigh', 'mint', 'bank'].includes(ecz(e[2])), `這個理由撐了 ${Math.round((e[0] - e[4]) / 30)} 代。`);
    put(H.Y[0], EK.stage[0], '自己種、自己獵，夠用就好。');
    box.replaceChildren(panel(`${cn(c)}怎麼做買賣`, '最上面是最近的一步。往來少了會退回去。', box), ol);
  }
  /* ---- 上色和地圖上的字 ---- */
  const gbin = (g) => (g < 0.6 ? 0 : g < 0.87 ? 1 : g < 1.15 ? 2 : g < 1.6 ? 3 : 4),
    ibin = (v) => (v < 1 ? 0 : v < 3 ? 1 : v < 10 ? 2 : v < 30 ? 3 : 4),
    cbin = (v) => (v < -0.5 ? 0 : v < -0.02 ? 1 : v < 0.02 ? 2 : v < 0.5 ? 3 : 4);
  function paintEcon(S, paint_, z) {
    const k = st.ec,
      o = z * 0.76;
    if (k === 's') {
      const v = (S.es ??= D.P.map((_, c) => stgE(c, S.y)));
      for (let i = 0; i < 8; i++) paint_('es' + i, (c) => v[c] === i, ECC[i], o);
    } else if (k === 'm') {
      const v = (S.em ??= D.P.map((_, c) => monE(c, S.y)));
      for (const m of new Set(v.map(MNK))) paint_('em' + m, (c) => MNK(v[c]) === m, m ? MNC[m] : '#3b4046', o);
      paint_('emc', (c) => v[c]?.[1] === '@' && !'紙數'.includes(v[c][0]), '#2b2018', z * 0.32, 'mix');
    } else if (k === 'l') {
      const v = lgOf(S);
      for (const l of new Set(v)) if (l >= 0) paint_('el' + l, (c) => v[c] === l, lgCol(l), o);
      paint_('eln', (c) => v[c] < 0 && !S.own[c], '#4a4d48', o * 0.7);
      paint_('elo', (c) => !!S.own[c], '#2f3538', o);
      paint_('elw', (c) => v[c] >= 0 && ecz(joinE(c, v[c], S.y)?.[1] ?? 0) === 'war', '#b0452f', z * 0.9, 'mix');
    } else if (k === 'w') {
      const v = (S.ew ??= D.P.map((_, c) => ibin(matE(c, S.q))));
      for (let i = 0; i < 5; i++) paint_('ew' + i, (c) => v[c] === i, INC[i], o);
    } else if (k === 'c') {
      const v = (S.ec ??= D.P.map((_, c) => cbin(coinE(c, S.q))));
      for (let i = 0; i < 5; i++) paint_('ec' + i, (c) => v[c] === i, CNC[i], o);
    } else if (k === 'g') {
      const v = (S.eg ??= D.P.map((_, c) => gbin(grE(c, S.q))));
      for (let i = 0; i < 5; i++) paint_('eg' + i, (c) => v[c] === i, GRC[i], o);
    }
  }
  function spotsEcon(S) {
    const k = st.ec;
    if (k === 's')
      return (S.ks ??= mids(D.P.map((_, c) => stgE(c, S.y) || -1))).filter((v) => v[0] > 0).map(([i, c, n]) => [c, EK.stage[i], n + ' 縣', 's' + i]);
    if (k === 'm') {
      const K = (S.kmk ??= [...new Set(D.P.map((_, c) => monE(c, S.y)))].filter(Boolean));
      return (S.km ??= mids(D.P.map((_, c) => K.indexOf(monE(c, S.y))))).map(([i, c, n]) => [
        c,
        monU(K[i], S.y)[1] || monN(K[i], S.y),
        n + ' 縣',
        'm' + K[i],
      ]);
    }
    if (k === 'l')
      return (S.kl ??= [...new Set(lgOf(S))].filter((l) => l >= 0).map((l) => [lgSeat(l, S), lgN(l), `${lgUnits(l, S).length} 個部落`, 'l' + l]));
    if (k === 'g')
      return (S.kg ??= D.P.map((_, c) => [grE(c, S.q), c])
        .sort((a, b) => b[0] - a[0])
        .slice(0, 9)
        .map(([g, c]) => [c, cs(c, S.q), `${g.toPrecision(2)} 倍`, 'g' + c]));
    return [];
  }
  // 聯盟：盟主連到每個部落；礦：小菱形
  function linksEcon(S, al, sc) {
    if (al < 0.02) return;
    X.save();
    X.lineCap = 'round';
    if (st.ec === 'l')
      for (const [h_, , , k] of spotsEcon(S)) {
        const l = +k.slice(1),
          a = P2(H.site[h_][0], H.site[h_][1]);
        if (a[2] < 0.15) continue;
        for (const u of lgUnits(l, S)) {
          let c = EK.uc[u];
          if (lgOf(S)[c] !== l) c = lgOf(S).findIndex((v, i) => v === l && EK.u[i] === u);
          if (c < 0 || c === h_ || (st.role && !(known(c + 1) && known(h_ + 1)))) continue;
          const b = P2(H.site[c][0], H.site[c][1]);
          if (b[2] < 0.15) continue;
          X.beginPath();
          X.moveTo(a[0], a[1]);
          X.quadraticCurveTo((a[0] + b[0]) / 2 - (b[1] - a[1]) * 0.12, (a[1] + b[1]) / 2 + (b[0] - a[0]) * 0.12, b[0], b[1]);
          X.globalAlpha = al * 0.85;
          X.strokeStyle = 'rgba(28,18,10,.8)';
          X.lineWidth = 4;
          X.stroke();
          X.strokeStyle = '#ffe3a0';
          X.lineWidth = 1.8;
          X.stroke();
          X.beginPath();
          X.arc(b[0], b[1], 3, 0, TAU);
          X.fillStyle = '#ffe3a0';
          X.fill();
        }
      }
    if (st.ec === 'm' && sc > 2.1)
      EK.mine.forEach((v, i) => {
        const m = EK.metal[i][0];
        for (const c of v) {
          if (worE(m, c, S.q) === null || (m === '鐵' && !used(3, c, S.y)) || madeE(m, c, S.y) || (st.role && !known(c + 1))) continue;
          const p = P2(H.site[c][0], H.site[c][1]);
          if (p[2] < 0.2 || p[0] < -20 || p[1] < -20 || p[0] > w + 20 || p[1] > h + 20) continue;
          const r = sc > 3 ? 7 : 5;
          X.globalAlpha = al;
          X.beginPath();
          X.moveTo(p[0], p[1] - r);
          X.lineTo(p[0] + r, p[1]);
          X.lineTo(p[0], p[1] + r);
          X.lineTo(p[0] - r, p[1]);
          X.closePath();
          X.fillStyle = MNC[m];
          X.fill();
          X.strokeStyle = '#1d140c';
          X.lineWidth = 1.6;
          X.stroke();
        }
      });
    X.restore();
  }
  const ELG = () =>
    ({
      s: () => ECC.map((c, i) => ['f', c, EK.stage[i]]),
      m: () => [
        ...[...new Set(D.P.map((_, c) => MNK(monE(c, YR()))))]
          .filter(Boolean)
          .map((m) => ['f', MNC[m], { 紙: '紙鈔', 數: '數字錢' }[m] || (EK.good[m] ? EK.good[m][0] : m)]),
        ['f', '#3b4046', '東西換東西'],
        ['r', '#2b2018', '斜紋＝鑄成錢，有人作保'],
        ['q', '#c26a33', '礦'],
      ],
      l: () => [
        ['o', '', '一種顏色一個聯盟，線連到盟主'],
        ['r', '#b0452f', '斜紋＝打下來的'],
        ['f', '#4a4d48', '沒結盟'],
        ['f', '#2f3538', '歸國家管'],
      ],
      w: () => INC.map((c, i) => ['f', c, INN[i]]),
      c: () => CNC.map((c, i) => ['f', c, CNN[i]]),
      g: () => GRC.map((c, i) => ['f', c, GRN[i]]),
    })[st.ec]?.();
  /* ---------- 天災：讀 disaster.json。地震、颱風、河流用真實紀錄推風險，後果照 DISASTER_RULES.md 算 ---------- */
  let DZ, DZ0, own0;
  const HZ_ = window.Haz,
    ZC = {
      quake: '#b98244',
      wave: '#2f86bd',
      slide: '#8a765f',
      erupt: '#d9482d',
      cold: '#9cc3de',
      storm: '#6c93d6',
      flood: '#2a9fb2',
      drought: '#d8a53f',
      locust: '#a3a83f',
      plague: '#9a63bd',
      fire: '#e5722f',
      solar: '#e8c637',
    },
    ZG = { q: ['quake', 'wave', 'slide', 'fire'], v: ['erupt', 'cold'], s: ['storm'], f: ['flood'], d: ['drought', 'locust'], p: ['plague'] },
    DTH = ['#4d5350', '#8d7a4a', '#c08a3c', '#c95a2c', '#a02a22', '#5e1020'],
    DTN = ['挨到了，沒死多少人', '不到百分之一', '百分之一到五', '百分之五到十五', '百分之十五到三十', '三成以上'],
    RSK = ['#3b4650', '#5c6b5a', '#9a8a4c', '#cf8a3a', '#c14a2a'],
    LFT = ['#5a1420', '#a63a2a', '#cf8b4a', '#7d8a6c', '#4d5a55', '#3f8f86'],
    LFN = ['剩不到一半', '剩五到七成半', '剩七成半到九成', '剩九成到九成八', '和平常一樣', '多了，外地人逃過來'],
    GRD = ['#8d2f24', '#bf6a37', '#c9a24a', '#6f9a78', '#2c8f84'],
    ZT = { brick: 5, water: 4, write: 2, paper: 6, ship: 8, steam: 9, rail: 10, electric: 11, net: 13 },
    MOD = ['#8d2f24', '#bf5a34', '#c9a24a', '#6f9a78', '#2c8f84', '#2a1a1c'],
    MON = ['民心散了，隨時會亂', '不太安穩', '普通', '安穩', '很安穩', '沒有人管得住'],
    TRC = ['#5a1420', '#a63a2a', '#cf8b4a', '#7d8a6c', '#4d5a55'],
    TRN = ['斷了一半以上', '少了兩成半到五成', '少了一成到兩成半', '少了一點', '和平常一樣'],
    zd1 = (s, i) => s.charCodeAt(i) - 35,
    zd2 = (s, i) => zd1(s, i) * 90 + zd1(s, i + 1);
  function readDZ(J) {
    J.by = D.P.map(() => []);
    J.kids = J.ev.map(() => []);
    J.ev.forEach((e, i) => {
      e.i = i;
      e.n = J.kind[e.k][0];
      e.H = [];
      if (e.f >= 0) J.kids[e.f].push(i);
      for (let j = 0; j < e.h.length; j += 10) {
        const v = zd2(e.h, j + 2),
          h_ = { c: zd2(e.h, j), d: v < 4000 ? v : 4000 + (v - 4000) * 10, f: zd1(e.h, j + 4) * 4, g: zd1(e.h, j + 5) - 1, t: zd1(e.h, j + 9) * 10 };
        if (e.n === 'plague') ((h_.via = zd2(e.h, j + 6) - 1), (h_.m = Math.round(zd1(e.h, j + 8) * 1.2)));
        else ((h_.off = zd1(e.h, j + 6)), (h_.b = zd2(e.h, j + 7)));
        e.H.push(h_);
        J.by[h_.c].push([i, h_]);
      }
    });
    const mk_ = (L) =>
      L.map((a) => {
        const o = [];
        for (let i = 0; i < a.length; i += 5) o.push([zd2(a, i) - 4000, zd2(a, i + 2), zd1(a, i + 4) * 100]);
        return o;
      });
    J.M = mk_(J.ms);
    J.T = mk_(J.ts);
    // 各國一朝一朝：[國, 第幾朝, 立國, 亡, 原因, 哪一場災, 亂到哪一年, 亂世死了多少, 民心, 國庫, 國號]
    J.dy = {};
    J.st.forEach((d, i) => {
      d.i = i;
      (J.dy[d[0]] ??= []).push(d);
    });
    J.lk = D.P.map(() => []);
    for (const l of J.lo) J.lk[l[0]].push(l);
    J.rk = Object.keys(H.pol)
      .map(Number)
      .sort((a, b) => a - b);
    J.R = [];
    for (let i = 0; i < J.mv.length; i += 10) J.R.push([zd2(J.mv, i) - 4000, zd2(J.mv, i + 2), zd2(J.mv, i + 4), zd2(J.mv, i + 6), zd2(J.mv, i + 8)]);
    return J;
  }
  // 這一縣的人是平常的千分之幾
  const dentZ = (c, y) => {
      const e = DZ && lastY(DZ.M[c], y),
        v = e ? HZ_.heal(e[1], Math.floor((y - e[0]) / 5) * 5, e[2]) : 1000;
      return DZ?.cl ? Math.floor((v * window.ClimateCore.lift(DZ.cl[c], y)) / 1000) : v; // 改過氣候：養得活的人多了或少了
    },
    // 這一縣的買賣是平常的千分之幾
    tradeZ = (c, y) => {
      const e = DZ && lastY(DZ.T[c], y);
      return e ? HZ_.mend(e[1], Math.floor((y - e[0]) / 5) * 5, e[2]) : 1000;
    },
    techZ = (c, y) => {
      const t = new Set(Object.keys(ZT).filter((k) => used(ZT[k], c, y)));
      if (t.has('electric') && y - Math.max(H.U[11][c], ...(LOSS[11]?.get(c) || []).filter((l) => l[1] <= y).map((l) => l[1])) >= HZ_.P.REBUILD)
        t.add('frame');
      if (t.has('brick') && DZ.co[c][0] >= 700) t.add('wood');
      if (t.has('brick') && DZ.co[c][0] < 580) t.add('earth');
      return t;
    },
    // 這一縣歸哪一國（連沒有人管的時候也算）、那一國現在是哪一朝
    rlmZ = (c, S) => S.own[c] || DZ.lk[c].findLast((l) => l[1] <= S.y && S.y < l[2])?.[3] || 0,
    lostZ = (c, S) => (S.own[c] ? null : DZ.lk[c].findLast((l) => l[1] <= S.y && S.y < l[2]) || null),
    dynZ = (r, y) => (DZ.dy[r] || []).find((d) => d[2] <= y && y < d[3]) || null,
    dyn = (d) => DZ.names[d[10]] + (d[2] >= 1900 ? '政府' : '朝'),
    moodZ = (r, q) => {
      const s = DZ.mo[DZ.rk.indexOf(r)],
        a = s?.charCodeAt(q * 2) - 35;
      return a >= 0 ? [Math.min(1000, a * 12), (s.charCodeAt(q * 2 + 1) - 35) * 50 - 1500] : null;
    },
    whyD = (d) =>
      d[4] === 1
        ? `${yname(DZ.ev[d[5]].y)}的${zK(DZ.ev[d[5]])}以後，民心散了`
        : d[4] === 2
          ? '國庫空了，發不出錢'
          : d[4] === 9
            ? '被別國併走'
            : d[3] - d[2] < 60
              ? '自己人爭位，換了人當家'
              : '年久積弊，換了人當家',
    endD = (d) =>
      `${yname(d[3])}${d[4] === 9 ? '' : '亡'}，${whyD(d)}${d[6] > d[3] && d[6] < 1e6 ? `，亂了 ${d[6] - d[3]} 年` : ''}${d[7] ? `，死了 ${zN(d[7])}` : ''}`,
    // 那一年本來有多少人（沒算交通帶來的長大），和資料裡的死亡人數同一個算法
    zPop = (c, y) => {
      const L = CU.pi[CU.F[c]],
        i = Math.min(NQ - 2, qat(y)),
        t = cl((y - H.Y[i]) / (H.Y[i + 1] - H.Y[i]));
      return ((D.P[c].p || 60) * lerp(L[i], L[i + 1], t) * dentZ(c, y - 1)) / 1000;
    },
    zTot = (y) => {
      const i = qat(y);
      return ((DZ.tt ??= {})[i] ??= D.P.reduce((s, p, c) => s + (p.p || 60) * CU.pi[CU.F[c]][i], 0));
    },
    hzOn = () => !!DZ && !!st.dz && st.mode === 'year',
    zpc = (d) => (d < 10 ? '不到萬分之一' : d < 1000 ? `千分之${+(d / 100).toPrecision(1)}` : `${Math.round(d / 1000)}%`),
    zN = (v) => ((s) => s + (/[萬億]$/.test(s) ? '人' : ' 人'))(sg3(v)),
    zOrg = (e) => e.H.find((v) => v.via < 0)?.c ?? e.c,
    zK = (e) => {
      const n = e.n;
      return n === 'quake'
        ? '大地震'
        : n === 'erupt'
          ? `${DZ.vol[e.v][0]}噴發`
          : n === 'flood'
            ? e.s === 3
              ? '大水，河改了道'
              : '大水'
            : n === 'drought'
              ? '大旱'
              : n === 'storm'
                ? '颱風'
                : n === 'cold'
                  ? '寒年'
                  : DZ.kind[e.k][1];
    },
    zSay = (e) => {
      const s = e.s;
      return {
        quake: () => `規模 ${(s / 10).toFixed(1)}。`,
        wave: () => `規模 ${(s / 10).toFixed(1)} 的地震推起來的。`,
        slide: () => `土石堵住河，${s} 天後衝開。`,
        erupt: () => `噴發等級 ${s}${s > 5 ? '，灰飛到半個天下' : ''}。`,
        cold: () => (s > 1 ? `連著 ${s} 年，夏天不暖。` : '那年夏天不暖。'),
        storm: () => `最大風速每秒 ${Math.round(s * 0.514)} 公尺。`,
        flood: () => ({ 1: '河堤決了口。', 2: '河堤決了好幾處。', 3: '決口太大，河從別的地方入海。' })[s],
        drought: () => `連著 ${s} 年收成不好。`,
        locust: () => `蝗蟲鬧了 ${s} 年。`,
        plague: () => (s ? '從來沒有人得過的新病。' : '老毛病又流行起來。'),
        fire: () => '房子倒了，爐火接著燒。',
        solar: () => `強度 ${s} 級。`,
      }[e.n]();
    },
    zWhy = (e) =>
      e.f >= 0 ? `起因是${yname(DZ.ev[e.f].y)}${DZ.ev[e.f].c >= 0 && DZ.ev[e.f].n !== 'erupt' ? cn(DZ.ev[e.f].c) : ''}的${zK(DZ.ev[e.f])}。` : '',
    zHow = (h_) => (h_?.g >= 0 ? DZ.guard[h_.g][1] : ''),
    // 這一版和上一版之間的大災
    zWin = (S) => (S.zw ??= DZ.ev.filter((e) => e.y > (S.q ? H.Y[S.q - 1] : -1e9) && e.y <= S.y)),
    zIn = (k) => (!k || 'nwgtk'.includes(k) ? () => true : (e) => ZG[k].includes(e.n)),
    zSee = (e) => !st.role || (e.c >= 0 && known(e.c + 1)),
    zShow = (S) =>
      ((S.zs ??= {})[st.dz] ??= zWin(S)
        .filter((e) => e.x && zIn(st.dz)(e) && (e.d > 0 || ['erupt', 'storm', 'quake'].includes(e.n)) && !(e.n === 'cold' && !e.H.length))
        .sort((a, b) => b.d - a.d)),
    zAll = () => (DZ.all ??= DZ.ev.map((e) => [e.d / zTot(e.y), e]).sort((a, b) => b[0] - a[0])),
    zBig = () => zAll().find(([, e]) => e.n === 'plague' && e.y < 1500)[1],
    zTop = (k) =>
      ((DZ.top ??= {})[k] ??= zAll()
        .filter(([, e]) => zIn(k)(e) && e.x)
        .slice(0, k === 'n' ? 60 : 40)
        .map(([, e]) => e)
        .sort((a, b) => a.y - b.y)),
    // 最近一場瘟疫：第幾個月傳到哪裡
    zPl = (S) => (S.zp ??= DZ.ev.findLast((e) => e.n === 'plague' && e.y <= S.y && S.y - e.y < 400) || null),
    zGuard = (c, y) => {
      const t = techZ(c, y);
      return ['quake', 'storm', 'flood', 'plague'].map((k) => [k, ...HZ_.guard(k, t)]);
    },
    zq8 = (c) => (DZ.q8[c] > 0.001 ? 1000 / DZ.q8[c] : 1e6),
    zdry = (c) => HZ_.dry(2, 1000, DZ.co[c][0]),
    // 這一版和上一版之間倒掉的朝代
    zFall = (S) => (S.zd ??= DZ.st.filter((d) => d[4] < 8 && d[3] > (S.q ? H.Y[S.q - 1] : -1e9) && d[3] <= S.y));
  const zbin = {
    n: (c, S) => {
      let r = -1;
      for (const e of zWin(S))
        if (zIn(st.dz)(e))
          for (const h_ of e.H)
            if (h_.c === c) r = Math.max(r, h_.d < 20 ? 0 : h_.d < 1000 ? 1 : h_.d < 5000 ? 2 : h_.d < 15000 ? 3 : h_.d < 30000 ? 4 : 5);
      return r;
    },
    w: (c, S) => ((v) => (v < 500 ? 0 : v < 750 ? 1 : v < 900 ? 2 : v < 980 ? 3 : v <= 1010 ? 4 : 5))(dentZ(c, S.y)),
    q: (c) => ((v) => (v < 100 ? 4 : v < 300 ? 3 : v < 1000 ? 2 : v < 5000 ? 1 : 0))(zq8(c)),
    v: (c) => ((v) => (v < 50 ? 4 : v < 100 ? 3 : v < 200 ? 2 : v < 400 ? 1 : 0))(DZ.vk[c]),
    s: (c) => ((v) => (v >= 300 ? 4 : v >= 100 ? 3 : v >= 30 ? 2 : v > 0 ? 1 : 0))(DZ.ts8[c]),
    f: (c) => ((v) => (v >= 450 ? 4 : v >= 300 ? 3 : v >= 150 ? 2 : v > 0 ? 1 : 0))(DZ.co[c][4]),
    d: (c) => ((v) => (v >= 850 ? 4 : v >= 700 ? 3 : v >= 600 ? 2 : v >= 480 ? 1 : 0))(zdry(c)),
    p: (c, S) => {
      const h_ = zPl(S)?.H.find((v) => v.c === c);
      return h_ ? (h_.m < 6 ? 4 : h_.m < 12 ? 3 : h_.m < 24 ? 2 : h_.m < 48 ? 1 : 0) : -1;
    },
    g: (c, S) => ((v) => (v > 900 ? 0 : v > 600 ? 1 : v > 300 ? 2 : v > 100 ? 3 : 4))(zGuard(c, S.y).reduce((s, v) => s + v[1], 0) / 4),
  };
  zbin.t = (c, S) => ((v) => (v < 500 ? 0 : v < 750 ? 1 : v < 900 ? 2 : v < 980 ? 3 : 4))(tradeZ(c, S.y));
  zbin.k = (c, S) => {
    if (lostZ(c, S)) return 5;
    const m = S.own[c] && moodZ(S.own[c], S.q);
    return m ? (m[0] < 350 ? 0 : m[0] < 500 ? 1 : m[0] < 650 ? 2 : m[0] < 780 ? 3 : 4) : -1;
  };
  const PLC = ['#54486a', '#75559a', '#9a63bd', '#c987c9', '#f2c3d6'],
    zcol = () =>
      st.dz === 'n' ? DTH : st.dz === 'w' ? LFT : st.dz === 'g' ? GRD : st.dz === 'p' ? PLC : st.dz === 'k' ? MOD : st.dz === 't' ? TRC : RSK;
  function paintHaz(S, paint_, z) {
    const k = st.dz,
      v = ((S.zb ??= {})[k] ??= D.P.map((_, c) => zbin[k](c, S))),
      col = zcol();
    paint_('z' + k + 'x', (c) => v[c] < 0, '#353d42', z * 0.5);
    for (let i = 0; i < col.length; i++) paint_('z' + k + i, (c) => v[c] === i, col[i], z * (col === RSK && !i ? 0.5 : 0.78));
    if (k === 'f') paint_('zfs', (c) => DZ.co[c][4] > 0 && DZ.riv.some((r) => r[1] === 3 && r[2].includes(c)), '#5b3a16', z * 0.8, 'mix');
  }
  // 圖示：一個圓，裡面一筆
  function zIcon(n, x, y, r, a) {
    X.globalAlpha = a;
    X.beginPath();
    X.arc(x, y, r, 0, TAU);
    X.fillStyle = ZC[n];
    X.fill();
    X.lineWidth = Math.max(1.4, r * 0.16);
    X.strokeStyle = '#1b130b';
    X.stroke();
    if (r < 6.5) return;
    X.strokeStyle = '#fffaf0';
    X.fillStyle = '#fffaf0';
    X.lineWidth = r * 0.19;
    X.lineCap = X.lineJoin = 'round';
    const u = r * 0.56,
      L = (...p) => {
        X.beginPath();
        p.forEach(([a_, b_], i) => (i ? X.lineTo(x + a_ * u, y + b_ * u) : X.moveTo(x + a_ * u, y + b_ * u)));
        X.stroke();
      },
      W_ = (b_) => {
        X.beginPath();
        X.moveTo(x - u, y + b_ * u);
        X.quadraticCurveTo(x - u * 0.5, y + (b_ - 0.7) * u, x, y + b_ * u);
        X.quadraticCurveTo(x + u * 0.5, y + (b_ + 0.7) * u, x + u, y + b_ * u);
        X.stroke();
      };
    ({
      quake: () => L([-1, 0.1], [-0.5, 0.1], [-0.2, -0.9], [0.25, 0.9], [0.5, 0.1], [1, 0.1]),
      wave: () => {
        X.beginPath();
        X.arc(x + u * 0.1, y + u * 0.05, u * 0.75, Math.PI * 0.9, Math.PI * 1.95);
        X.stroke();
        L([-1, 0.85], [1, 0.85]);
      },
      slide: () => (L([-1, 0.9], [0, -0.9], [1, 0.9]), L([-0.35, 0.5], [0.35, 0.5])),
      erupt: () => (
        L([-1, 0.9], [-0.3, -0.15], [0.3, -0.15], [1, 0.9]),
        L([0, -0.35], [0, -1]),
        L([-0.35, -0.5], [-0.6, -0.95]),
        L([0.35, -0.5], [0.6, -0.95])
      ),
      cold: () => [0, 1, 2].forEach((i) => ((b_) => L([-Math.cos(b_), -Math.sin(b_)], [Math.cos(b_), Math.sin(b_)]))((i * Math.PI) / 3 + 0.52)),
      storm: () => {
        for (const b_ of [0, Math.PI]) {
          X.beginPath();
          X.arc(x + Math.cos(b_) * u * 0.42, y + Math.sin(b_) * u * 0.42, u * 0.6, b_ - Math.PI, b_);
          X.stroke();
        }
      },
      flood: () => (W_(-0.35), W_(0.45)),
      drought: () => {
        X.beginPath();
        X.arc(x, y, u * 0.42, 0, TAU);
        X.fill();
        for (let i = 0; i < 8; i++) ((b_) => L([Math.cos(b_) * 0.72, Math.sin(b_) * 0.72], [Math.cos(b_), Math.sin(b_)]))((i * Math.PI) / 4);
      },
      locust: () => (L([-1, -0.5], [0, 0.2], [1, -0.5]), L([-0.8, 0.35], [0, 0.75], [0.8, 0.35])),
      plague: () => {
        for (const [a_, b_, c_] of [
          [0, 0, 0.36],
          [-0.7, -0.4, 0.2],
          [0.7, -0.5, 0.2],
          [0.55, 0.65, 0.2],
          [-0.5, 0.7, 0.2],
        ]) {
          X.beginPath();
          X.arc(x + a_ * u, y + b_ * u, c_ * u, 0, TAU);
          X.fill();
        }
      },
      fire: () => {
        X.beginPath();
        X.moveTo(x, y - u);
        X.quadraticCurveTo(x + u * 1.1, y, x + u * 0.45, y + u * 0.9);
        X.lineTo(x - u * 0.45, y + u * 0.9);
        X.quadraticCurveTo(x - u * 1.05, y + u * 0.1, x, y - u);
        X.fill();
      },
      solar: () => {
        X.beginPath();
        X.arc(x, y, u * 0.5, 0, TAU);
        X.fill();
        (L([-1, 0], [-0.75, 0]), L([0.75, 0], [1, 0]), L([0, -1], [0, -0.75]), L([0, 0.75], [0, 1]));
      },
    })[n]?.();
  }
  const zKm = (x, y, km) => {
    const a = P2(x, y),
      b = P2(x, y - (km / 111.2) * 91.02);
    return Math.hypot(a[0] - b[0], a[1] - b[1]);
  };
  function drawHaz(S, al, sc) {
    if (al < 0.02) return;
    const k = st.dz,
      E = k === 'k' ? [] : zShow(S),
      on = (p, m = 40) => p[2] > 0.15 && p[0] > -m && p[1] > -m && p[0] < w + m && p[1] < h + m;
    X.save();
    X.lineCap = 'round';
    X.lineJoin = 'round';
    // 真實紀錄：1973 年以後六級半以上的地震；火山
    if (k === 'q') {
      X.fillStyle = 'rgba(255,214,150,.9)';
      X.strokeStyle = 'rgba(60,26,10,.75)';
      X.lineWidth = 0.8;
      for (let i = 0; i < DZ.eq.length; i += 3) {
        const p = P2(DZ.eq[i], DZ.eq[i + 1]);
        if (!on(p, 4)) continue;
        X.globalAlpha = al * 0.75;
        X.beginPath();
        X.arc(p[0], p[1], Math.max(0.9, (DZ.eq[i + 2] - 60) * 0.13) * cl(sc / 1.9, 0.7, 1.6), 0, TAU);
        X.fill();
        X.stroke();
      }
    }
    if (k === 'v')
      DZ.vol.forEach((v) => {
        const p = P2(v[1], v[2]);
        if (!on(p, 10)) return;
        const r = (sc > 2.4 ? 7 : 5) + (v[4] > 6 ? 2 : 0);
        X.globalAlpha = al;
        X.beginPath();
        X.moveTo(p[0], p[1] - r);
        X.lineTo(p[0] + r, p[1] + r * 0.8);
        X.lineTo(p[0] - r, p[1] + r * 0.8);
        X.closePath();
        X.fillStyle = v[4] > 6 ? '#ff6a3c' : '#e9b08c';
        X.fill();
        X.strokeStyle = '#25130a';
        X.lineWidth = 1.5;
        X.stroke();
      });
    // 1980 年以後真的走過的強颱路徑
    if (k === 's') {
      X.globalAlpha = al * 0.42;
      X.strokeStyle = '#cfe0ff';
      X.lineWidth = 1.1;
      for (const g of DZ.trk) {
        X.beginPath();
        let ok = 0;
        for (let i = 0; i < g.length; i += 2) {
          const p = P2(g[i], g[i + 1]);
          if (p[2] < 0.1) {
            ok = 0;
            break;
          }
          ok += on(p, 60);
          i ? X.lineTo(p[0], p[1]) : X.moveTo(p[0], p[1]);
        }
        if (ok) X.stroke();
      }
    }
    // 瘟疫怎麼傳：從哪一縣到哪一縣
    const pl = k === 'p' ? zPl(S) : k === 'n' ? E.find((e) => e.n === 'plague') : null;
    if (pl)
      for (const h_ of pl.H) {
        if (h_.via < 0 || (st.role && !(known(h_.c + 1) && known(h_.via + 1)))) continue;
        const a = P2(H.site[h_.via][0], H.site[h_.via][1]),
          b = P2(H.site[h_.c][0], H.site[h_.c][1]);
        if (a[2] < 0.15 || b[2] < 0.15 || (!on(a) && !on(b))) continue;
        X.beginPath();
        X.moveTo(a[0], a[1]);
        X.quadraticCurveTo((a[0] + b[0]) / 2 - (b[1] - a[1]) * 0.1, (a[1] + b[1]) / 2 + (b[0] - a[0]) * 0.1, b[0], b[1]);
        const lw = cl(sc / 4.6, 0.5, 1.5);
        X.globalAlpha = al * (k === 'p' ? 0.9 : 0.5);
        X.strokeStyle = 'rgba(24,12,30,.7)';
        X.lineWidth = 2.6 * lw;
        X.stroke();
        X.strokeStyle = h_.d >= 15000 ? '#ffd9ef' : '#d9a6e2';
        X.lineWidth = (h_.d >= 15000 ? 1.3 : 0.9) * lw;
        X.stroke();
      }
    E.slice(0, 40).forEach((e) => {
      if (!zSee(e) || !e.g) return;
      const lines = e.n === 'storm' || e.n === 'quake' ? [e.g] : [];
      for (const g of lines) {
        const q = [];
        for (let i = 0; i < g.length; i += 2) q.push(P2(g[i], g[i + 1]));
        if (q.length < 2 || q.some((p) => p[2] < 0.1) || !q.some((p) => on(p, 200))) continue;
        X.beginPath();
        q.forEach((p, i) => {
          if (!i) X.moveTo(p[0], p[1]);
          else if (e.n === 'storm' && i < q.length - 1) X.quadraticCurveTo(p[0], p[1], (p[0] + q[i + 1][0]) / 2, (p[1] + q[i + 1][1]) / 2);
          else X.lineTo(p[0], p[1]);
        });
        X.globalAlpha = al * 0.9;
        X.strokeStyle = 'rgba(16,20,28,.8)';
        X.lineWidth = e.n === 'storm' ? 4.6 : 5.4;
        X.stroke();
        X.strokeStyle = e.n === 'storm' ? '#dbe8ff' : '#ffd08a';
        X.lineWidth = 2;
        X.setLineDash(e.n === 'storm' ? [9, 6] : []);
        X.stroke();
        X.setLineDash([]);
        if (e.n === 'storm') {
          const a = q.at(-2),
            b = q.at(-1),
            t = Math.atan2(b[1] - a[1], b[0] - a[0]);
          X.beginPath();
          X.moveTo(b[0] + Math.cos(t) * 8, b[1] + Math.sin(t) * 8);
          X.lineTo(b[0] + Math.cos(t + 2.5) * 7, b[1] + Math.sin(t + 2.5) * 7);
          X.lineTo(b[0] + Math.cos(t - 2.5) * 7, b[1] + Math.sin(t - 2.5) * 7);
          X.closePath();
          X.fillStyle = '#dbe8ff';
          X.fill();
        }
      }
    });
    // 大震的搖動圈、火山灰圈
    E.slice(0, 24).forEach((e) => {
      if (!zSee(e)) return;
      const R_ =
        e.n === 'quake' ? [60, 120].map((v) => v * (e.s >= 85 ? 2.2 : e.s >= 80 ? 1.4 : 1)) : e.n === 'erupt' ? [{ 5: 48, 6: 120, 7: 320 }[e.s]] : [];
      const p = P2(...e.x);
      if (!on(p, 160)) return;
      R_.forEach((km, i) => {
        X.globalAlpha = al * (0.75 - i * 0.3);
        X.beginPath();
        X.arc(p[0], p[1], zKm(...e.x, km), 0, TAU);
        X.strokeStyle = e.n === 'quake' ? '#ffcf8f' : '#ff9a72';
        X.lineWidth = 1.7;
        X.setLineDash([3, 4]);
        X.stroke();
        X.setLineDash([]);
      });
    });
    const big = new Set(E.slice(0, 14));
    [...E].reverse().forEach((e) => {
      const p = P2(...e.x);
      if (!zSee(e) || !on(p, 14)) return;
      zIcon(e.n, p[0], p[1], big.has(e) ? cl(8 + Math.log10(Math.max(10, e.d)) * 0.7, 9, 13) : 5, al * (big.has(e) ? 1 : 0.85));
    });
    X.restore();
  }
  function spotsHaz(S) {
    if (st.dz === 'k')
      return [
        ...zFall(S).map((d) => [
          H.site[H.pol[d[0]].cap - 1],
          `${pname(d[0], d[3])}${dyn(d)}亡`,
          `${yname(d[3])}${d[4] === 1 ? `，${zK(DZ.ev[d[5]])}` : ''}`,
          'k' + d.i,
        ]),
        ...S.ids
          .filter((r) => !zFall(S).some((d) => d[0] === r))
          .map((r) => [H.site[H.pol[r].cap - 1], pname(r), ((d) => (d ? `${dyn(d)}第 ${S.y - d[2]} 年` : '剛立國'))(dynZ(r, S.y)), 'r' + r]),
      ].slice(0, 14);
    if (st.dz === 'v' && !zShow(S).length) return [];
    const o = zShow(S)
      .filter(zSee)
      .slice(0, st.dz === 'n' ? 9 : 12);
    if (st.dz === 'p' && !o.length && zPl(S)) o.push(zPl(S));
    return o.map((e) => [e.x, `${zK(e)}`, `${yname(e.y)}${e.d ? `，死 ${zN(e.d)}` : ''}`, 'z' + e.i]);
  }
  const zLast = (c, y, k) => DZ.by[c].findLast(([i, h_]) => DZ.ev[i].y <= y && zIn(k)(DZ.ev[i]) && (k !== 'n' || h_.d >= 100 || h_.off)),
    zAlive = (c, y, d) => Math.round((zPop(c, y) * d) / 1e5);
  function hazRows(c, S) {
    const k = st.dz,
      y = S.y,
      t = techZ(c, y),
      L = zLast(c, y, 'wgtk'.includes(k) ? 'n' : k),
      e = L && DZ.ev[L[0]],
      h_ = L?.[1],
      m = dentZ(c, y),
      now_ = [
        '現在的人',
        m >= 990 && m <= 1010 ? '和沒遇到災時一樣' : m > 1010 ? `多了 ${Math.round(m / 10 - 100)}%，外地人逃過來` : `剩平常的 ${Math.round(m / 10)}%`,
      ],
      gd = (k_) =>
        ((g) =>
          `${DZ.guard.find((v) => v[0] === g[1])?.[1] ?? '還沒有辦法'}${g[0] < 1000 ? `，死的人剩 ${g[0] < 10 ? '不到 1' : Math.round(g[0] / 10)}%` : ''}`)(
          HZ_.guard(k_, t),
        ),
      last_ = e ? [['上一次', `${yname(e.y)}${zK(e)}${h_.d >= 20 ? `，死了${zpc(h_.d)}` : '，沒死多少人'}`]] : [['上一次', '沒有記下來的']];
    if (k === 't') {
      const v = tradeZ(c, y),
        b = DZ.by[c].findLast(([i, h_]) => DZ.ev[i].y <= y && h_.t >= 100);
      return [
        ['現在的買賣', v >= 980 ? '和平常一樣' : `剩平常的 ${Math.round(v / 10)}%`],
        ...(b ? [['上次斷掉', `${yname(DZ.ev[b[0]].y)}${zK(DZ.ev[b[0]])}，少了 ${Math.round(b[1].t / 10)}%`]] : [['上次斷掉', '沒有斷過']]),
        ['人', now_[1]],
      ];
    }
    if (k === 'k') {
      const r = rlmZ(c, S),
        l = lostZ(c, S);
      if (!r) return [['國家', '這裡還沒有國家'], now_];
      const d = dynZ(r, y),
        p = (DZ.dy[r] || []).filter((v) => v[3] <= y && v[4] < 9).at(-1),
        m = !l && moodZ(r, S.q);
      return [
        [
          '國家',
          l ? `${yname(l[1])}起沒有人管，${l[2] - l[1]} 年後${pname(r, y)}才收回來` : `${pname(r, y)}${d ? `${dyn(d)}，立國 ${y - d[2]} 年` : ''}`,
        ],
        ...(m
          ? [
              ['民心', `${MON[m[0] < 350 ? 0 : m[0] < 500 ? 1 : m[0] < 650 ? 2 : m[0] < 780 ? 3 : 4]}（${Math.round(m[0] / 10)} 分）`],
              ['國庫', m[1] >= 100 ? `存了 ${(m[1] / 1000).toFixed(1)} 年的稅` : m[1] < -50 ? `欠了 ${(-m[1] / 1000).toFixed(1)} 年的稅` : '空的'],
            ]
          : []),
        ...(p ? [['上一朝', `${dyn(p)}，${endD(p)}`]] : []),
        now_,
      ];
    }
    if (k === 'n' || k === 'w')
      return [
        ...(e
          ? [
              ['最近的大災', `${yname(e.y)}${zK(e)}`],
              ['怎麼回事', `${zWhy(e)}${zSay(e)}`],
              ['死了多少', h_.d >= 20 ? `${zpc(h_.d)}，約 ${zN(Math.max(1, zAlive(c, e.y, h_.d)))}` : '很少'],
              ...(h_.t >= 50 ? [['買賣', `少了 ${Math.round(h_.t / 10)}%`]] : []),
              ...(zHow(h_) ? [['那時靠什麼', zHow(h_)]] : []),
            ]
          : [['最近的大災', '這裡還沒遇過']]),
        now_,
      ];
    if (k === 'g')
      return [
        ...zGuard(c, y).map(([z]) => [DZ.kind.find((v) => v[0] === z)[1], gd(z)]),
        ['餓肚子', `倉裡有 ${Math.round((HZ_.store(t, !!S.own[c], lgeE(c, y) >= 0) * 12) / 1000)} 個月的糧`],
      ];
    if (k === 'q')
      return [['多久一次', zq8(c) > 9000 ? '一萬年也難得震倒房子' : `大約 ${sg3(zq8(c))} 年一次，震得倒房子`], ['房子', gd('quake')], ...last_];
    if (k === 'v') return [['最近的火山', `${DZ.vol[DZ.vi[c]][0]}，${sg3(DZ.vk[c])} 公里`], ...last_];
    if (k === 's')
      return [
        ['多久一次', DZ.ts8[c] > 0 ? `每十年掃到 ${+(DZ.ts8[c] / 100).toPrecision(2)} 次` : '1980 年以後沒有掃到過'],
        ['住在低地海邊', `${Math.round(DZ.co[c][2] / 10)}% 的人`],
        ['擋得住嗎', gd('storm')],
        ...last_,
      ];
    if (k === 'f') {
      const r = DZ.riv.filter((v) => v[2].includes(c));
      return [
        ['河', r.length ? `${r[0][0]}，泥沙${['少', '多', '多得把河床墊高'][r[0][1] - 1]}` : '沒有大河'],
        ['住在河邊低地', `${Math.round(DZ.co[c][4] / 10)}% 的人`],
        ['擋得住嗎', gd('flood')],
        ...last_,
      ];
    }
    if (k === 'd')
      return [
        ['旱起來', `大旱一年少收 ${Math.round(zdry(c) / 100)} 成`],
        ['倉裡的糧', `夠吃 ${Math.round((HZ_.store(t, !!S.own[c], lgeE(c, y) >= 0) * 12) / 1000)} 個月`],
        ...last_,
      ];
    const p = zPl(S),
      a = p?.H.find((v) => v.c === c);
    return [
      ...(p
        ? [
            ['最近一場', `${yname(p.y)}，從${cn(zOrg(p))}開始`],
            ['傳到這裡', a ? (a.via < 0 ? '就是從這裡開始' : `第 ${Math.max(1, a.m)} 個月，從${cn(a.via)}傳來`) : '沒有傳到'],
            ...(a ? [['死了多少', `${zpc(a.d)}，約 ${zN(Math.max(1, zAlive(c, p.y, a.d)))}`]] : []),
          ]
        : [['最近一場', '四百年內沒有']]),
      ['擋得住嗎', gd('plague')],
    ];
  }
  function traceHaz(c, box = $('#tr')) {
    if (st.dz === 'k') return traceDyn(c, box);
    const y = YR(),
      L = DZ.by[c].filter(([i, h_]) => DZ.ev[i].y <= y && zIn(st.dz)(DZ.ev[i]) && (st.dz === 't' ? h_.t >= 50 : h_.d >= 20 || h_.off || h_.f)),
      ol = mk('ol', '', 'vo');
    for (const [i, h_] of [...L].reverse().slice(0, 60)) {
      const e = DZ.ev[i],
        li = mk('li', '', h_.d >= 5000 ? 'big' : ''),
        v = mk('div'),
        to = DZ.R.filter((r) => r[4] === i && r[1] === c).map((r) => cn(r[2])),
        ks = DZ.kids[i].map((j) => DZ.kind[DZ.ev[j].k][1]);
      v.append(
        mk('b', yname(e.y)),
        mk('span', zK(e)),
        mk(
          'p',
          `${zWhy(e)}${zSay(e)}${h_.d >= 20 ? `死了${zpc(h_.d)}，約 ${zN(Math.max(1, zAlive(c, e.y, h_.d)))}。` : '沒死多少人。'}${to.length ? `活下來的人往${to.slice(0, 4).join('、')}逃。` : ''}${h_.off ? `停水停電 ${h_.off} 天。` : ''}${h_.b ? `平均一個人賠掉 ${h_.b} 天工。` : ''}${h_.t >= 50 ? `買賣少了 ${Math.round(h_.t / 10)}%。` : ''}`,
        ),
      );
      const sm = [zHow(h_) && `那時靠的是：${zHow(h_)}。`, ks.length && `後面接著${[...new Set(ks)].join('、')}。`].filter(Boolean).join('');
      if (sm) v.append(mk('small', sm));
      v.append(jumpZ('看那時的地圖', e, c, box));
      li.append(v);
      ol.append(li);
    }
    box.replaceChildren(
      panel(
        `${cn(c)}遭過的災`,
        L.length ? `這裡記得 ${L.length} 場${L.length > 60 ? '，只列最近 60 場' : ''}。平常的小災不記。` : '到這時還沒有記下來的大災。',
        box,
      ),
      ol,
    );
  }
  // 這裡歷來的朝代
  function traceDyn(c, box) {
    const S = snap(),
      y = S.y,
      r = rlmZ(c, S),
      L = (DZ.dy[r] || []).filter((d) => d[2] <= y),
      ol = mk('ol', '', 'vo');
    for (const d of [...L].reverse().slice(0, 60)) {
      const on = y < d[3],
        li = mk('li', '', d[4] === 1 && !on ? 'big' : ''),
        v = mk('div');
      v.append(
        mk('b', `${yname(d[2])}${on ? '起' : ` 到 ${yname(d[3])}`}`),
        mk('span', dyn(d)),
        mk('p', on ? '還在。' : `${d[3] - d[2]} 年。${endD(d)}。`),
      );
      if (!on && d[4] === 1) v.append(jumpZ('看那場災', DZ.ev[d[5]], undefined, box));
      li.append(v);
      ol.append(li);
    }
    box.replaceChildren(
      panel(r ? `${pname(r, y)}歷來的朝代` : '這裡還沒有國家', L.length ? `到這時有 ${L.length} 朝。年份標亮的，是天災以後垮掉的。` : '', box),
      ol,
    );
  }
  const zGo = (e, c) => {
      st.mode = 'year';
      st.play = false;
      st.lens = 'alarm';
      if (st.dz === 'k') st.dz = 'n';
      const q = H.Y.findIndex((v) => v >= e.y);
      setP(q < 0 ? NQ - 1 : q);
      st.sel = { k: 'p', id: (c ?? e.c) + 1 };
      const p = c === undefined ? e.x : H.site[c],
        wide = ['plague', 'drought', 'cold', 'storm'].includes(e.n);
      fly({ s: Math.max(wide ? 3.75 : 4.2, smin()), u: p[0] / 32768, v: (p[1] / 32768) * 2 });
      sync();
      card();
    },
    jumpZ = (label, e, c, box) => {
      const g = mk('button', label, 'g');
      g.onclick = () => {
        box.hidden = true;
        zGo(e, c);
      };
      return g;
    },
    // 往前、往後找一場大災
    zStep = (d) => {
      if (st.dz === 'k') {
        const y = H.Y[Q()],
          y0 = Q() ? H.Y[Q() - 1] : -1e9,
          L = DZ.st.filter((v) => v[4] < 8 && v[6] - v[3] >= 5),
          v = d > 0 ? L.filter((v) => v[3] > y).sort((a, b) => a[3] - b[3])[0] : L.filter((v) => v[3] <= y0).sort((a, b) => b[3] - a[3])[0];
        if (!v) return false;
        st.mode = 'year';
        st.play = false;
        setP(((q) => (q < 0 ? NQ - 1 : q))(H.Y.findIndex((x) => x >= v[3])));
        st.sel = { k: 'p', id: H.pol[v[0]].cap };
        const p = H.site[H.pol[v[0]].cap - 1];
        fly({ s: Math.max(3.9, smin()), u: p[0] / 32768, v: (p[1] / 32768) * 2 });
        sync();
        card();
        return true;
      }
      const L = zTop(st.dz && !'wgt'.includes(st.dz) ? st.dz : 'n').filter(zSee),
        y = H.Y[Q()],
        y0 = Q() ? H.Y[Q() - 1] : -1e9,
        e = d > 0 ? L.find((v) => v.y > y) : L.findLast((v) => v.y <= y0);
      if (e) zGo(e);
      return !!e;
    };
  const ZLG = () => {
    const k = st.dz,
      e_ = [...new Set((zShow(snap()) || []).slice(0, 14).map((e) => e.n))];
    const L = {
      n: () => [...DTH.map((c, i) => ['f', c, DTN[i]]), ...e_.map((n) => ['q', ZC[n], DZ.kind.find((v) => v[0] === n)[1]])],
      w: () => LFT.map((c, i) => ['f', c, LFN[i]]),
      q: () => [
        ...['五千年以上才一次', '一千到五千年', '三百到一千年', '一百到三百年', '不到一百年'].map((t, i) => ['f', RSK[i], t]),
        ['q', '#ffd696', '1973 年以後的真實地震'],
      ],
      v: () => [
        ...['四百公里以外', '二百到四百公里', '一百到二百公里', '五十到一百公里', '五十公里以內'].map((t, i) => ['f', RSK[i], t]),
        ['v', '#ff6a3c', '噴得最大的火山'],
      ],
      s: () => [
        ...['1980 年以後沒掃到', '每十年不到 0.3 次', '每十年 0.3 到 1 次', '每十年 1 到 3 次', '每十年三次以上'].map((t, i) => ['f', RSK[i], t]),
        ['l', '#cfe0ff', '真實的強颱路徑'],
      ],
      f: () => [
        ...['沒有大河', '河邊低地住不到一成半', '一成半到三成', '三成到四成半', '四成半以上'].map((t, i) => ['f', RSK[i], t]),
        ['r', '#5b3a16', '斜紋＝泥沙多，河床墊高'],
      ],
      d: () => ['少收不到五成', '五到六成', '六到七成', '七成到八成半', '八成半以上'].map((t, i) => ['f', RSK[i], t]),
      p: () => [...['四年以後', '第三、四年', '第二年', '半年到一年', '半年以內'].map((t, i) => ['f', PLC[i], t]), ['f', '#353d42', '沒有傳到']],
      t: () => TRC.map((c, i) => ['f', c, TRN[i]]),
      k: () => [...MOD.map((c, i) => ['f', c, MON[i]]), ['f', '#353d42', '還沒有國家']],
      g: () => ['幾乎擋不住', '擋掉一點', '擋掉一半左右', '擋掉七到九成', '擋掉九成以上'].map((t, i) => ['f', GRD[i], t]),
    }[k]?.();
    return L && DZ.mine ? [['q', '#fff6dc', '你自己調的那一版'], ...L] : L;
  };
  // 換成自己算的那一版，或換回來。疆域、災害、人口跟著換；文字、傳說那些還是原本的
  const useDZ = (J) => {
    DZ0 ??= DZ;
    own0 ??= H.own;
    if (TN) useTC(J ? J.tc : null);
    if (!J) ((DZ = DZ0), (H.own = own0));
    else {
      DZ = readDZ({
        kind: DZ0.kind,
        guard: DZ0.guard,
        names: DZ0.names,
        riv: DZ0.riv,
        vol: DZ0.vol,
        co: DZ0.co,
        q8: DZ0.q8,
        ts8: DZ0.ts8,
        vk: DZ0.vk,
        vi: DZ0.vi,
        eq: DZ0.eq,
        trk: DZ0.trk,
        span: DZ0.span,
        mine: 1,
        ...J,
      });
      H.own = J.own;
    }
    SNAP.clear();
    $('#tr').hidden = true;
    sync();
  };
  /* ---------- 科技：讀 tech.json。突破要材料和想法，沒有人會、書也讀不到就是忘了。規則見 TECH_RULES.md ---------- */
  let TN,
    TN0,
    KU0,
    TREE,
    tkC = -1,
    tkW = false;
  const TT_ = window.HazTech,
    TR_ = window.TechTree,
    TKI = TT_.KI,
    TKN = TT_.NODES,
    TK = TT_.KEYS,
    TOL = TT_.OLD.map((k) => TKI[k]),
    TST = ['沒聽過', '聽說過', '會，但做不出來', '會，全靠口傳', '會，也有書', '沒人會了，舊的還在用', '只剩書', '忘了'],
    TSH = ['', '聽說過', '做不出來', '口傳', '有書', '吃老本', '只剩書', '忘了'],
    TSC = ['', '#8c8468', '#c9973a', '#8fbf9b', '#3f8f6c', '#d2803a', '#6f9fc8', '#ae3a26'],
    // 想事情的方式，由舊到新分成六段
    MND = [
      ['myth', '什麼都用神解釋', '#5f5868'],
      ['tally', '會記、會量', '#5f84b5'],
      ['reason', '講道理、會證明', '#3a9fae'],
      ['test', '動手試給你看', '#43a86b'],
      ['laws', '用算式說自然', '#d3b431'],
      ['compute', '什麼都能算', '#e57f3a'],
    ],
    MNO = {
      myth: 0,
      tally: 1,
      grammar: 1,
      measure: 1,
      reason: 2,
      atom: 2,
      sphere: 2,
      class: 2,
      proof: 2,
      anat: 3,
      sun: 3,
      test: 3,
      inertia: 3,
      market: 3,
      deep: 3,
      element: 3,
      chance: 3,
      cell: 3,
      evolve: 3,
      heredity: 3,
      laws: 4,
      energy: 4,
      field: 4,
      relat: 4,
      quantum: 4,
      plate: 4,
      compute: 5,
      info: 5,
      system: 5,
      cowork: 5,
    },
    FGC = ['#4a5450', '#8a7a4a', '#c08a3c', '#bf5430', '#8f2420'],
    FGN = ['什麼都沒忘', '忘了一樣', '忘了兩三樣', '忘了四到六樣', '忘了七樣以上'],
    tkn = (i) => TR_.name(TK[i]),
    tkl = (i) => TKN[TK[i]].name;
  function readTN(J) {
    J.v = J.ev.map(() => []);
    J.y0 = J.first.map((f) => (f ? f[0] : 1e9));
    // 天下的大事：[年, 哪一格, 0 第一次 1 失傳 2 又有人會, 哪一縣, 原因, 哪一場, 剩幾本書]。一開始就會的不算
    J.W = J.world.filter((w) => w[2] || ![11, 12].includes(w[4]) || TK[w[1]] === 'write').filter((w) => w[0] < 3000);
    return J;
  }
  // 一縣一格的經過：[[年, 狀態, 原因, 哪一場], …]
  const tkE = (i, c) => {
      const a = TN.v[i];
      if (a[c]) return a[c];
      const s = TN.ev[i][c],
        o = [];
      for (let j = 0; j < s.length;) {
        const e = [zd2(s, j) - 4000, zd1(s, j + 2), zd1(s, j + 3), -1];
        j += 4;
        if (e[2] === 5 || e[2] === 6) ((e[3] = zd2(s, j) - 1), (j += 2));
        o.push(e);
      }
      return (a[c] = o);
    },
    tkAt = (i, c, y) => (y < TN.y0[i] - 400 ? null : tkE(i, c).findLast((e) => e[0] <= y) || null),
    tks = (i, c, y) => tkAt(i, c, y)?.[1] ?? 0,
    // 這一版裡每一縣的樣子，算一次就好
    tkS = (S) => {
      if (S.tcs) return S.tcs;
      const y = S.y,
        m = [],
        f = [],
        n = [];
      for (let c = 0; c < D.P.length; c++) {
        let a = -1,
          b = 0,
          k = 0;
        for (let i = 0; i < TK.length; i++) {
          const s = tks(i, c, y);
          if (s >= 3 && s <= 5) {
            k++;
            const g = MNO[TK[i]];
            if (g > a) a = g;
          } else if (s >= 6 && !tkOld(i, c, y)) b++;
        }
        m.push(a);
        f.push(b);
        n.push(k);
      }
      return (S.tcs = { m, f, n });
    },
    // 被新的東西取代才沒人學的，不算忘掉
    tkOld = (i, c, y) => tkAt(i, c, y)?.[2] === 13 || !!(TT_.BY[TK[i]] && [3, 4, 5].includes(tks(TKI[TT_.BY[TK[i]][0]], c, y))),
    tkOn = () => !!TN && st.lens === 'tech' && st.tk !== '',
    tkLast = (S) => (S.q ? H.Y[S.q - 1] : -1e9),
    tkQ = (i, q, j) => TN.count[i][q * 3 + j];
  // ---- 說給人聽
  const tkWho = (e) => {
      if (e[2] === 5 && DZ && e[3] >= 0 && DZ.ev[e[3]]) {
        const z = DZ.ev[e[3]];
        return `${yname(z.y)}的${zK(z)}帶走了會的人`;
      }
      if (e[2] === 6 && DZ && e[3] >= 0 && DZ.st[e[3]]) {
        const d = DZ.st[e[3]];
        return `${pname(d[0], d[3])}${dyn(d)}垮了，會的人散了`;
      }
      return (
        {
          5: '一場大災帶走了會的人',
          6: '國家垮了，會的人散了',
          7: '材料斷了，沒人再做',
          8: '別的東西先沒了，這個也做不成',
          9: '會的人太少，沒有人接手',
          10: '書也爛光了',
          13: '有更好的，沒人再學',
          14: '人少了，養不起專門做這個的人',
        }[e[2]] || '沒有人接手'
      );
    },
    tkSay = (i, e, p, c) => {
      const s = e[1],
        w = e[2],
        got = { 1: '自己想出來的', 2: '跟鄰縣學的', 3: '照留下來的書做出來的', 4: '逃難來的人帶來的', 11: '本來就會', 12: '從帳目長出來的' }[w];
      if (s === 1) return '聽說外地有人會。';
      if (s === 5) return `${tkWho(e)}。舊的還能用一陣子。`;
      if (s === 6) return `${tkWho(e)}，只剩書。`;
      if (s === 7) return w === 10 ? '最後幾本書也爛光了，真的忘了。' : `${tkWho(e)}，這裡忘了怎麼做。`;
      if (s === 2)
        return p >= 3 && p <= 5
          ? w === 7
            ? '材料到不了，會也做不出來。'
            : w === 14
              ? '人少了，養不起專門做這個的人。'
              : `${tkLack(i, c, e[0])}沒了，會也做不出來。`
          : `${got ? got + '，' : ''}還做不出來。`;
      if (p === 3 && s === 4 && !w) return '有人把它寫成書。';
      if (p === 4 && s === 3 && !w) return '書沒了，只剩口傳。';
      if (p === 2 && !w) return '又做得出來了。';
      return got ? got + '。' : '做得出來。';
    },
    tkLack = (i, c, y) => {
      const k = TK[i],
        L = TKN[k].live,
        g = L.find((q) => !q.some((p) => [3, 4, 5].includes(tks(TKI[p], c, y)))) || L[0];
      return g ? g.map(TR_.name).join('和') : '底子';
    },
    // 熟不熟：從最近一次開始做，到現在做了幾年。千分比；沒在做是 -1
    tkG = (i, c, y) => {
      let b = null;
      for (const e of tkE(i, c)) {
        if (e[0] > y) break;
        const on = e[1] >= 3 && e[1] <= 5;
        if (on && !b) b = e;
        else if (!on) b = null;
      }
      return b ? Math.floor(TT_.grade(y - b[0], TT_.P.START[b[2]] ?? 450, TKN[TK[i]].hand, TN.dial?.ripe ?? 1000)) : -1;
    },
    tkGn = (v) => TT_.GRADE.findLast((g) => v >= g[0])?.[1] ?? '',
    // 這一縣離產地多遠
    tkOre = (m, c) => {
      const b = 1 << TT_.SK.indexOf(m);
      let d = 1e9,
        w = -1;
      for (let j = 0; j < TN.ore.length; j++)
        if (TN.ore[j] & b) {
          const v = tkKm(j, c);
          if (v < d) ((d = v), (w = j));
        }
      return [w, Math.round(d / 10) * 10];
    },
    tkKm = (a, b) => {
      const r = Math.PI / 180,
        [x1, y1] = H.site[a],
        [x2, y2] = H.site[b],
        A = (90 - (y1 / 16384) * 180) * r,
        B = (90 - (y2 / 16384) * 180) * r,
        q = Math.sin((B - A) / 2) ** 2 + Math.cos(A) * Math.cos(B) * Math.sin((((x2 - x1) / 32768) * 360 * r) / 2) ** 2;
      return 12742 * Math.asin(Math.min(1, Math.sqrt(q)));
    },
    tkEv = (w) => `${cn(w[3])}${{ 0: TKN[TK[w[1]]].lane ? '第一個做出' : '第一個想通', 2: '又做出' }[w[2]] || '忘了'}${tkl(w[1])}`,
    tkEvT = (w) => (w[2] === 1 ? `天下沒有人會${tkl(w[1])}了` : w[3] >= 0 ? tkEv(w) : tkl(w[1]));
  // ---- 上色
  function paintTech(S, paint_, z) {
    const nd = st.nd;
    if (nd !== null) {
      for (const s of [4, 3, 5]) paint_(`tk${nd}_${s}`, (c) => tks(nd, c, S.y) === s, TSC[s], z * 0.78);
      paint_(`tk${nd}_2`, (c) => tks(nd, c, S.y) === 2, TSC[2], z * 0.9, 'know');
      paint_(`tk${nd}_1`, (c) => tks(nd, c, S.y) === 1, TSC[1], z * 0.42);
      paint_(`tk${nd}_6`, (c) => tks(nd, c, S.y) === 6, TSC[6], z * 0.8);
      paint_(`tk${nd}_7`, (c) => tks(nd, c, S.y) === 7, TSC[7], z * 0.9, 'lost');
      paint_(`tk${nd}_0`, (c) => tks(nd, c, S.y) === 0, '', z, 'dots');
      return;
    }
    const K = tkS(S);
    if (st.tk === 'f') FGC.forEach((h, j) => paint_('tkf' + j, (c) => fgb(K.f[c]) === j, h, z * 0.78));
    else {
      MND.forEach((m, j) => paint_('tkm' + j, (c) => K.m[c] === j, m[2], z * 0.78));
      paint_('tkm-', (c) => K.m[c] < 0, '', z, 'dots');
    }
  }
  const fgb = (n) => (n === 0 ? 0 : n === 1 ? 1 : n < 4 ? 2 : n < 7 ? 3 : 4),
    KLG = () => {
      const S = snap();
      let L;
      if (st.nd !== null) {
        const has = new Set(D.P.map((_, c) => tks(st.nd, c, S.y)));
        L = [4, 3, 5, 2, 6, 7, 1, 0]
          .filter((s) => has.has(s) || s === 4 || s === 7)
          .map((s) => [s === 0 ? 'o' : s === 2 || s === 7 ? 'h' : 'f', TSC[s], TST[s]]);
      } else L = st.tk === 'f' ? FGC.map((c, j) => ['f', c, FGN[j]]) : MND.map((m) => ['f', m[2], m[1]]);
      return TN.mine ? [['q', '#fff6dc', '你自己調的那一版'], ...L] : L;
    },
    // 地圖上標出這一版和上一版之間的大事
    tkWin = (S) => TN.W.filter((w) => w[3] >= 0 && w[0] > tkLast(S) && w[0] <= S.y && (st.nd === null || w[1] === st.nd)),
    spotsTech = (S) => {
      const L = tkWin(S).filter((w) => !st.role || known(w[3] + 1)),
        by = {};
      for (const w of L) (by[w[3]] ??= []).push(w);
      return Object.entries(by)
        .slice(0, 7)
        .map(([c, a]) => [
          H.site[+c],
          a
            .slice(0, 2)
            .map((w) => (w[2] === 1 ? '失傳：' : w[2] === 2 ? '又會了：' : '') + tkn(w[1]))
            .join('、') + (a.length > 2 ? '等' : ''),
          yname(a[0][0]),
          't' + c,
          a.some((w) => w[2] === 1),
        ]);
    };
  // ---- 縣卡
  function techRows(c, S) {
    const y = S.y;
    if (st.nd !== null) {
      const i = st.nd,
        L = tkE(i, c).filter((e) => e[0] <= y),
        e = L.at(-1),
        f = TN.first[i],
        n = tkQ(i, S.q, 0);
      return [
        [tkn(i), TST[e ? e[1] : 0]],
        ...(e ? [[yname(e[0]), tkSay(i, e, L.at(-2)?.[1] ?? 0, c)]] : []),
        ...(tkG(i, c, y) >= 0 ? [['手藝', `${tkGn(tkG(i, c, y))}，熟到 ${Math.floor(tkG(i, c, y) / 10)}%`]] : []),
        ...(st.role
          ? []
          : [['天下', f && f[0] <= y ? (n ? `${n} 縣用得起來` : tkQ(i, S.q, 2) ? '沒有人會，只剩書' : '沒有人會了') : '還沒有人想出來']]),
        ...(!st.role && f && f[0] <= y ? [['第一次', `${yname(f[0])}，${cn(f[1])}`]] : []),
      ];
    }
    const g = (a) => TK.map((_, i) => i).filter((i) => a.includes(tks(i, c, y))),
      on = g([3, 4, 5]),
      o3 = g([3]).filter((i) => !TT_.GIVEN.includes(TK[i])),
      lo = g([6, 7]).filter((i) => !tkOld(i, c, y)),
      m = tkS(S).m[c];
    return [
      ['會的', `${on.length} 樣${o3.length ? `，${o3.length} 樣全靠口傳` : ''}`],
      ['想事情', m < 0 ? '沒有記下來' : MND[m][1]],
      ['忘掉的', lo.length ? lo.slice(0, 4).map(tkn).join('、') + (lo.length > 4 ? `等 ${lo.length} 樣` : '') : '沒有'],
    ];
  }
  // ---- 經過
  function traceTech(c, box = $('#tr')) {
    const y = YR(),
      i = st.nd,
      ol = mk('ol', '', 'vo');
    if (i !== null) {
      const L = tkE(i, c).filter((e) => e[0] <= y);
      [...L].reverse().forEach((e, j) => {
        const li = mk('li', '', e[1] >= 6 ? 'big' : ''),
          v = mk('div');
        v.append(mk('b', yname(e[0])), mk('span', TST[e[1]]), mk('p', tkSay(i, e, L[L.length - 2 - j]?.[1] ?? 0, c)));
        if (e[1] >= 6 && j === 0) v.append(tkJ(i, c, y));
        if (e[2] === 5 && DZ && e[3] >= 0 && DZ.ev[e[3]]?.x) v.append(jumpZ('看那場災', DZ.ev[e[3]], c, box));
        li.append(v);
        ol.append(li);
      });
      box.replaceChildren(panel(`${cn(c)}的${tkl(i)}`, L.length ? TKN[TK[i]].why + '。' : `到${yname(y)}，這裡還沒聽過。`, box), ol);
      return;
    }
    const L = [];
    TK.forEach((_, i) => tkE(i, c).forEach((e, j, a) => e[0] <= y && e[1] >= 6 && a[j - 1]?.[1] < 6 && L.push([e, i, a[j - 1]?.[1] ?? 0, a[j + 1]])));
    L.sort((a, b) => b[0][0] - a[0][0]);
    for (const [e, i, p, nx] of L.slice(0, 60)) {
      const li = mk('li', '', e[2] === 5 || e[2] === 6 ? 'big' : ''),
        v = mk('div');
      let back = null;
      for (const z of tkE(i, c))
        if (z[0] > e[0] && z[0] <= y && z[1] >= 2 && z[1] <= 4) {
          back = z;
          break;
        }
      v.append(
        mk('b', yname(e[0])),
        mk('span', tkl(i)),
        mk(
          'p',
          tkSay(i, e, p, c) +
            (back
              ? `${back[0] - e[0]} 年後又會了，${{ 1: '重新想出來', 2: '跟鄰縣學', 3: '照書做', 4: '逃難的人帶來' }[back[2]] || '有人教'}。`
              : ''),
        ),
      );
      if (e[2] === 5 && DZ && e[3] >= 0 && DZ.ev[e[3]]?.x) v.append(jumpZ('看那場災', DZ.ev[e[3]], c, box));
      li.append(v);
      ol.append(li);
    }
    box.replaceChildren(
      panel(
        `${cn(c)}忘掉過什麼`,
        L.length
          ? `忘過 ${L.length} 次${L.length > 60 ? '，只列最近 60 次' : ''}。年份標亮的，是天災或國家垮掉帶走的。`
          : `到${yname(y)}，這裡學會的東西都還在。`,
        box,
      ),
      ol,
    );
  }
  // 倒退判定：四個問題
  const tkJ = (i, c, y) => {
    const e = tkAt(i, c, y),
      wr = [3, 4, 5].includes(tks(TKI.write, c, y)),
      nb = ADJ_()[c].filter((j) => [2, 3, 4].includes(tks(i, j, y))),
      far = tkQ(i, Q(), 1),
      q = [
        ['這裡還有人會嗎', '沒有', 0],
        ['有書嗎，讀得懂嗎', e[1] === 6 ? '有書，也有人讀得懂' : wr ? '沒有書了' : '沒有人識字', e[1] === 6],
        [
          '鄰縣有人會嗎',
          nb.length
            ? `有，${nb
                .slice(0, 2)
                .map((j) => cn(j))
                .join('、')}`
            : '沒有',
          nb.length > 0,
        ],
        ...(st.role ? [] : [['天下還有人會嗎', far ? `還有約 ${zN(far)}` : '一個也沒有', far > 0]]),
      ],
      d = mk('div', '', 'jg');
    for (const [a, b, ok] of q) {
      const p = mk('p');
      p.append(mk('span', a), mk('b', b, ok ? 'ok' : 'no'));
      d.append(p);
    }
    d.append(
      mk(
        'small',
        e[1] === 6
          ? `可以照書再做，但${['看書就學得會', '還要自己摸一陣子', '光看書很難', '這門手藝光看書幾乎學不會'][TKN[TK[i]].hand]}。`
          : nb.length
            ? '等有人來教，才能再會。'
            : far
              ? '要等會的人搬來，或自己重新想一次。'
              : '沒有人能教，只能從頭想一次。',
      ),
    );
    return d;
  };
  let ADJ0;
  const ADJ_ = () => {
    if (ADJ0) return ADJ0;
    const a = D.P.map(() => new Set());
    for (const c of D.C) if (c[0] && c[1]) (a[c[0] - 1].add(c[1] - 1), a[c[1] - 1].add(c[0] - 1));
    return (ADJ0 = a.map((s) => [...s]));
  };
  // ---- 一件一件看
  const tkGo = (w, open) => {
      st.mode = 'year';
      st.play = false;
      st.lens = 'tech';
      st.nd = w[1];
      st.tech = TOL.indexOf(w[1]) >= 0 ? TOL.indexOf(w[1]) : null;
      if (st.tk === '') st.tk = 'm';
      const q = H.Y.findIndex((v) => v >= w[0]);
      setP(q < 0 ? NQ - 1 : q);
      if (w[3] >= 0) {
        st.sel = { k: 'p', id: w[3] + 1 };
        const p = H.site[w[3]];
        fly({ s: Math.max(4.1, smin()), u: p[0] / 32768, v: (p[1] / 32768) * 2 });
      }
      sync();
      if (st.sel) card();
      if (open) treeOpen(w[3] >= 0 ? w[3] : tkC, TK[w[1]]);
    },
    tkStep = (d) => {
      const L = TN.W.filter((w) => !st.role || w[3] < 0 || known(w[3] + 1)),
        y = tkCur && H.Y.findIndex((v) => v >= tkCur[0]) === Q() ? tkCur[0] + 1e-6 * tkCur[1] : d > 0 ? YR() : tkLast(snap()),
        key = (w) => w[0] + 1e-6 * w[1],
        w =
          d > 0
            ? L.filter((w) => key(w) > y + 1e-9).sort((a, b) => key(a) - key(b))[0]
            : L.filter((w) => key(w) < y - 1e-9).sort((a, b) => key(b) - key(a))[0];
      if (w) ((tkCur = w), tkGo(w));
      return !!w;
    };
  let tkCur = null;
  // ---- 科技樹那一頁
  function treeUI() {
    const b = $('#tree');
    b.innerHTML = `<div class="thd"><div><h2>科技樹</h2><p id="tws"></p></div><div class="tsw" role="group" aria-label="看哪裡"><button data-w="0">這一縣</button><button data-w="1">天下</button></div><button class="x" aria-label="關閉">×</button></div><div class="tnv"><div class="tsr"><input type="search" id="tfi" placeholder="找一樣東西" aria-label="找一樣東西" autocomplete="off" enterkeyhint="search"><div id="tfo" hidden></div></div><div class="tch">${TT_.LANES.map((n, l) => `<button data-l="${l}">${n}</button>`).join('')}</div></div><div class="tpb" id="tpb" hidden><span></span><button>整棵樹</button></div><div class="tlg">${[4, 3, 2, 5, 6, 7, 1].map((s) => `<span><i data-s="${s}"></i>${TST[s]}</span>`).join('')}<span>虛線是想法，點線是有一樣就行</span></div>`;
    TREE = TR_.mount(b, { pick: (k) => treePick(k) });
    b.querySelectorAll('.tch button').forEach(
      (e) =>
        (e.onclick = () => {
          const l = +e.dataset.l;
          if (TREE.pathed()) treePath(null);
          const on = TK.filter((k) => TKN[k].lane === l && [3, 4, 5].includes(tkW ? (tkQ(TKI[k], Q(), 0) ? 4 : 0) : tks(TKI[k], tkC, YR())));
          TREE.lane(l, on.at(-1) || TK.find((k) => TKN[k].lane === l), !reduce);
        }),
    );
    $('#tpb button').onclick = () => treePath(null);
    const fi = $('#tfi'),
      fo = $('#tfo'),
      find = () => {
        const q = fi.value.trim();
        const L = !q
          ? []
          : TK.filter((k) => (TKN[k].name + TR_.name(k)).includes(q))
              .concat(TK.filter((k) => !(TKN[k].name + TR_.name(k)).includes(q) && TKN[k].why.includes(q)))
              .slice(0, 12);
        fo.hidden = !q;
        fo.replaceChildren(
          ...(L.length ? L : [null]).map((k) => {
            if (!k) return mk('p', '樹上沒有這樣東西');
            const e = mk('button', TKN[k].name);
            e.append(mk('small', TT_.LANES[TKN[k].lane]));
            e.onclick = () => {
              fi.value = '';
              fo.hidden = true;
              if (TREE.pathed()) treePath(null);
              treePick(k, true);
            };
            return e;
          }),
        );
      };
    fi.oninput = find;
    fi.onfocus = find;
    fi.onkeydown = (e) => {
      if (e.key === 'Enter') fo.querySelector('button')?.click();
      if (e.key === 'Escape' && !fo.hidden) ((fo.hidden = true), e.stopPropagation());
    };
    TREE.el.addEventListener('pointerdown', () => (fo.hidden = true));
    const d = document.createElement('div');
    d.id = 'td';
    d.hidden = true;
    d.setAttribute('aria-live', 'polite');
    b.append(d);
    b.querySelector('.x').onclick = () => treeShut();
    b.querySelectorAll('.tsw button').forEach((e) => (e.onclick = () => ((tkW = e.dataset.w === '1'), treeDraw())));
    b.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') (treeShut(), e.stopPropagation());
    });
  }
  let tkP = null;
  // 只看通往 k 的路
  const treePath = (k) => {
    const n = TREE.path(k);
    $('#tpb').hidden = !k;
    if (k) $('#tpb span').textContent = `通往${TKN[k].name}的路，前面有 ${n} 樣`;
    treeDraw();
    TREE.show(k || tkP || 'pot');
    if (tkP) treeSay(tkP);
  };
  const treeShut = () => {
      $('#tree').hidden = true;
      $('#app').classList.remove('tro');
      $('#ov').focus({ preventScroll: true });
    },
    treeOpen = (c, k) => {
      if (!TREE) treeUI();
      tkC = c >= 0 ? c : st.sel?.k === 'p' ? st.sel.id - 1 : st.at;
      if (st.role && !known(tkC + 1)) tkC = st.at; // 換成人的時候，只看得到他知道的地方
      if (st.role) tkW = false;
      $('#tr').hidden = true;
      const f = $('#tree').hidden;
      $('#tree').hidden = false;
      $('#app').classList.add('tro');
      tkP = k ?? tkP;
      treeDraw();
      if (tkP) treePick(tkP, true);
      else if (f) {
        // 打開時停在這裡最近學會的那一樣
        let b = ['pot', -1e9];
        TK.forEach((k, i) => {
          const e = tkAt(i, tkC, YR());
          if (e && e[1] >= 3 && e[1] <= 5 && e[0] > b[1]) b = [k, e[0]];
        });
        TREE.show(b[0]);
      }
    };
  function treeDraw() {
    if (!TREE || $('#tree').hidden) return;
    const S = snap(),
      y = S.y;
    $('#tws').textContent = tkW ? `${yname(y)}，全天下` : `${yname(y)}，${cn(tkC, S.q)}`;
    $('#tree')
      .querySelectorAll('.tsw button')
      .forEach((b) => (b.setAttribute('aria-pressed', (b.dataset.w === '1') === tkW), (b.hidden = !!st.role)));
    TREE.paint((k) => {
      const i = TKI[k];
      if (!tkW) {
        const s = tks(i, tkC, y);
        const g = tkG(i, tkC, y);
        return [
          s,
          g >= 0 && s !== 5 ? `${tkGn(g)}・${TSH[s]}` : TSH[s],
          `${TKN[k].name}：${TST[s]}${g >= 0 ? '，手藝' + tkGn(g) : ''}`,
          g < 0 ? 0 : g < 450 ? 1 : g < 750 ? 2 : 3,
        ];
      }
      const n = tkQ(i, S.q, 0),
        m = tkQ(i, S.q, 1),
        f = TN.y0[i] <= y,
        s = !f ? 0 : n ? 4 : m ? 2 : tkQ(i, S.q, 2) ? 6 : 7,
        t = !f ? '' : n ? `${n} 縣` : m ? '做不出來' : s === 6 ? '只剩書' : '失傳';
      return [s, t, `${TKN[k].name}：${t || '還沒有人想出來'}`];
    });
    if (tkP) treeSay(tkP);
  }
  function treePick(k, jump) {
    if (TREE.pathed() && !TREE.at_(k)) treePath(null);
    tkP = tkP === k && !jump ? null : k;
    TREE.select(tkP);
    const d = $('#td');
    d.hidden = !tkP;
    if (!tkP) return;
    treeSay(k);
    d.scrollTop = 0;
    TREE.show(k, !jump && !reduce);
  }
  function treeSay(k) {
    const i = TKI[k],
      N = TKN[k],
      S = snap(),
      y = S.y,
      c = tkC,
      d = $('#td'),
      s = tks(i, c, y),
      f = TN.first[i],
      L = tkE(i, c).filter((e) => e[0] <= y),
      chip = (j) => {
        const b = mk('button', tkn(j), 'tc_');
        b.type = 'button';
        b.dataset.s = tks(j, c, y);
        b.title = TST[tks(j, c, y)];
        b.onclick = () => treePick(TK[j], true);
        return b;
      },
      row = (t, ...x) => {
        const p = mk('div', '', 'rw');
        p.append(mk('b', t));
        const v = mk('div');
        v.append(...x);
        p.append(v);
        return p;
      },
      o = [];
    const h = mk('div', '', 'dh');
    h.append(mk('h3', N.name), mk('p', N.why + '。'));
    o.push(h);
    o.push(row(cn(c, S.q), mk('span', L.length ? `${TST[s]}。${yname(L.at(-1)[0])}，${tkSay(i, L.at(-1), L.at(-2)?.[1] ?? 0, c)}` : '沒聽過。')));
    if (s >= 6 && !tkOld(i, c, y)) o.push(tkJ(i, c, y));
    const gr = tkG(i, c, y);
    if (gr >= 0)
      o.push(
        row(
          '手藝',
          mk('span', `${tkGn(gr)}，熟到 ${Math.floor(gr / 10)}%。${gr < TT_.P.ABLE ? '還撐不太起靠它做的新東西。' : '撐得起靠它做的新東西。'}`),
        ),
      );
    if (N.need.length)
      o.push(
        row(
          '先要會',
          ...N.need.flatMap((q, j) => [
            ...(j && q.length > 1 ? [mk('span', '，', 'tc0')] : []),
            ...q.flatMap((p, z) => (z ? [mk('span', '或', 'tc0'), chip(TKI[p])] : [chip(TKI[p])])),
          ]),
        ),
      );
    if (N.mode) o.push(row('要有這種想法', chip(TKI[N.mode])));
    if (N.stuff.length)
      o.push(
        row(
          '材料',
          mk(
            'span',
            N.stuff
              .map((m) => {
                const [w, km] = tkOre(m, c);
                return `${TT_.STUFF[m][0]}${w === c ? '本地就有' : `最近在${cn(w)}，約 ${km} 公里`}`;
              })
              .join('；') + '。',
          ),
        ),
      );
    const od = Object.keys(N.odd);
    if (od.length)
      o.push(
        row('解釋不了的事，從哪裡來', ...od.map((p) => (p in TKI ? chip(TKI[p]) : mk('span', { chaos: '亂世', trade: '各地說法不同' }[p], 'tc0')))),
      );
    const ad = Object.keys(N.aid).filter((p) => N.aid[p]);
    if (ad.length)
      o.push(
        row(
          '有的話比較快',
          ...ad.map((p) => (p in TKI ? chip(TKI[p]) : mk('span', { plague: '剛鬧過瘟疫', flood: '剛淹過水', quake: '剛震過' }[p], 'tc0'))),
        ),
      );
    if (N.gives)
      o.push(
        row(
          '有了它',
          mk(
            'span',
            N.gives
              .split(' ')
              .map((v) => TKV[v[0]][+v[1] - 1])
              .join('，') + '。',
          ),
        ),
      );
    const nx = TR_.KIDS[k];
    if (nx.length)
      o.push(row('接著能想', ...nx.slice(0, 12).map((p) => chip(TKI[p])), ...(nx.length > 12 ? [mk('span', `等 ${nx.length} 樣`, 'tc0')] : [])));
    if (window.RuleDesk && !st.role && !TT_.GIVEN.includes(k)) o.push(row('多難', window.RuleDesk.level(k)));
    if (st.role) o.push(row('別的地方', mk('span', '他只知道自己聽得到消息的地方。')));
    else if (f && f[0] <= y) {
      const w = TN.W.filter((w) => w[1] === i && w[0] <= y && w[2]),
        n = tkQ(i, S.q, 0),
        m = tkQ(i, S.q, 1),
        b = tkQ(i, S.q, 2),
        g =
          f[2] === 11
            ? '一開始就有人會。'
            : `${yname(f[0])}，${cn(f[1])}${N.lane ? '第一個做出來' : '第一個想通'}。${
                f[3].filter((v) => v[1] > 0).length
                  ? `那時已經攢了${f[3]
                      .filter((v) => v[1] > 0)
                      .map((v) => `${v[1]} 年的${TR_.name(v[0])}`)
                      .join('、')}。`
                  : ''
              }`;
      o.push(row('天下', mk('span', `${g}現在 ${n} 縣用得起來，約 ${zN(m)}會，${b ? `有 ${sg3(b)} 本書` : '沒有書'}。`)));
      if (w.length)
        o.push(
          row(
            '失傳過',
            mk(
              'span',
              w
                .map(
                  (v) =>
                    `${yname(v[0])}${v[2] === 1 ? `天下沒有人會了${v[4] ? `，${tkWho([0, 7, v[4], v[5]])}` : ''}` : `${v[3] >= 0 ? cn(v[3]) : ''}又想出來`}`,
                )
                .join('；') + '。',
            ),
          ),
        );
    } else o.push(row('天下', mk('span', '還沒有人想出來。')));
    if (!st.role)
      o.push(row('現實裡', mk('span', TT_FUT.includes(k) ? '還沒有，這是示範的未來。' : k in TT_REAL ? TT_REAL[k] : `約${yname(N.year)}。`)));
    const g = mk('div', '', 'bt'),
      a = mk('button', '在地圖上看'),
      z = mk('button', '這裡的經過'),
      w_ = mk('button', TREE.pathed() ? '整棵樹' : '只看這條路');
    w_.onclick = () => treePath(TREE.pathed() ? null : k);
    a.onclick = () => {
      st.nd = i;
      st.tech = TOL.indexOf(i) >= 0 ? TOL.indexOf(i) : null;
      st.lens = 'tech';
      if (st.tk === '') st.tk = 'm';
      treeShut();
      flyHome(Math.max(4, smin()));
      sync();
    };
    z.onclick = () => {
      st.nd = i;
      st.tech = TOL.indexOf(i) >= 0 ? TOL.indexOf(i) : null;
      st.lens = 'tech';
      if (st.tk === '') st.tk = 'm';
      treeShut();
      sync();
      trace(c, 't');
    };
    g.append(a, z, ...(N.need.length ? [w_] : []));
    o.push(g);
    const key = k + '|' + S.q + '|' + c + '|' + !!TN.mine + st.role + TREE.pathed() + (window.RuleDesk?.stamp() ?? '');
    if (d._k === key) return;
    d._k = key;
    d.replaceChildren(...o);
  }
  const TT_FUT = TT_.FUTURE,
    // 有了它有什麼好處：一點、不少、很多
    TKV = {
      糧: ['糧多一點', '糧多不少', '糧多很多'],
      藥: ['少病一點', '少死不少人', '救很多人'],
      房: ['住得好一點', '房子牢不少', '房子牢很多'],
      運: ['走得順一點', '運得快不少', '運得快很多'],
      工: ['做工快一點', '做工快不少', '做工快很多'],
      兵: ['打仗有點用', '打仗很有用', '打仗誰有誰贏'],
      書: ['知道多一點', '知道多不少', '知道多很多'],
      防: ['少受一點災', '少受不少災', '擋得住很多災'],
      樂: ['日子好過一點', '日子好過不少', '日子好過很多'],
    },
    TT_REAL = {
      myth: '有人以來就有。',
      farm: '約一萬年前。',
      pot: '東亞約兩萬年前就有陶片。',
      weave: '新石器時代就有。',
      brew: '約九千年前。',
      charc: '會用火以後不久。',
      canoe: '約八千年前。',
      tenon: '約七千年前。',
    };
  // 換成自己調的那一版：十七格的年份、忘掉的那幾段跟著換
  const mkLoss = () => {
      LOSS = H.tech.map(() => new Map());
      for (const l of H.loss)
        for (const t of l.t)
          for (let i = 0; i < l.c.length; i += 3) {
            const m = LOSS[t];
            (m.get(l.c[i]) || m.set(l.c[i], []).get(l.c[i])).push([l.c[i + 1], l.c[i + 2]]);
          }
    },
    tkSpan = (d) => {
      const o = [];
      for (const [y, s] of d) {
        const on = s >= 3 && s <= 5,
          l = o.at(-1);
        if (on && (!l || l[1] !== 9999)) l && l[1] === y ? (l[1] = 9999) : o.push([y, 9999]);
        else if (!on && l && l[1] === 9999) l[1] = y;
      }
      return o.filter((v) => v[0] < v[1]);
    },
    useTC = (J) => {
      TN0 ??= TN;
      KU0 ??= { U: H.U, K: H.K, loss: H.loss };
      if (!J) (Object.assign(H, KU0), (TN = TN0));
      else {
        TN = readTN({ ...J, ore: TN0.ore, cmp: TN0.cmp, mine: 1 });
        H.U = KU0.U.map((u) => [...u]);
        H.K = KU0.K.map((u) => [...u]);
        H.loss = [];
        TT_.OLD.forEach((k, t) => {
          if (k === 'farm') return;
          const cs = [];
          for (let c = 0; c < D.P.length; c++) {
            const d = tkE(TKI[k], c),
              s = tkSpan(d);
            if (k !== 'write') {
              H.U[t][c] = s.length ? s[0][0] : 9999;
              const kn = k === 'print' ? tkE(TKI.paper, c).filter((e) => e[1] >= 2) : d.filter((e) => e[1]);
              H.K[t][c] = Math.min(H.U[t][c], ...kn.map((e) => e[0]));
            }
            s.forEach((v, j) => v[1] < 9999 && cs.push(c, v[1], s[j + 1]?.[0] ?? 9999));
          }
          if (cs.length) H.loss.push({ n: '忘了' + TKN[k].name, t: [t], y: [0, 0], c: cs });
        });
      }
      mkLoss();
      G.ev = null;
      tkCur = null;
      if (TREE) $('#td')._k = '';
    };
  // 地圖上的分祠路線：實線走路，虛線坐船
  function routes(S, al, al_ = 1) {
    const e = st.img - 20;
    X.save();
    X.lineCap = 'round';
    const at = (c) => P2(H.site[c][0], H.site[c][1]),
      L = LO.sh.filter(([f, c, y, , , end]) => f === e && y <= S.y && (end === null || end > S.y) && !(st.role && !known(c + 1)) && at(c)[2] >= 0.2);
    // 先畫路線，再點祠，祠才不會被線蓋住
    X.globalAlpha = al;
    for (const [, c, , via, by] of L) {
      if (via < 0) continue;
      const a = at(c),
        b = at(via);
      if (b[2] < 0.2) continue;
      const mx = (a[0] + b[0]) / 2 - (a[1] - b[1]) * 0.18,
        my = (a[1] + b[1]) / 2 + (a[0] - b[0]) * 0.18;
      X.beginPath();
      X.moveTo(b[0], b[1]);
      X.quadraticCurveTo(mx, my, a[0], a[1]);
      X.setLineDash(by === 2 ? [5, 5] : []);
      for (const [w_, col] of [
        [4, 'rgba(24,16,10,.7)'],
        [2, by === 2 ? '#a9e3f2' : '#ffd66b'],
      ]) {
        X.lineWidth = w_;
        X.strokeStyle = col;
        X.stroke();
      }
    }
    X.setLineDash([]);
    const k = al_;
    for (const [, c, , via] of L) {
      const a = at(c);
      X.beginPath();
      X.arc(a[0], a[1], (via < 0 ? 3.4 : 2.6) * k, 0, 7);
      X.fillStyle = via < 0 ? '#ffd66b' : '#fff8e2';
      X.fill();
      X.lineWidth = 1;
      X.strokeStyle = 'rgba(24,16,10,.85)';
      X.stroke();
    }
    X.restore();
  }
  // 一件事留下了什麼：祠、分祠、地名、人名、圖。全部從資料裡找，找不到就說還沒有
  const LEFT = {};
  function leftOf(e) {
    if (LEFT[e]) return LEFT[e];
    const f = LO.fact[e],
      n = D.P.length,
      b = e + NO_,
      A = LO.sh.filter((x) => x[0] === e).sort((p, r) => p[2] - r[2] || p[1] - r[1]),
      o = {
        sh: A.length,
        shut: A.filter((x) => x[5] !== null).length,
        own: A.find((x) => x[3] < 0) || null,
        road: A.find((x) => x[4] === 1) || null,
        sea: A.find((x) => x[4] === 2) || null,
        legend: null,
        place: null,
        places: 0,
        name: null,
        pic: null,
        pics: 0,
      };
    for (let q = f.q; q < H.Y.length && !o.legend; q++)
      for (let c = 0; c < n; c++)
        if (told(c, e, q)?.lv >= 2) {
          o.legend = [c, q];
          break;
        }
    LO.pn.forEach((L, c) =>
      L.forEach((a) => {
        if (LO.ref[a[4]].tale !== e) return;
        o.places++;
        if (!o.place || a[1] < o.place.a[1]) o.place = { c, a, old: L[L.indexOf(a) - 1]?.[2] || D.P[c].n };
      }),
    );
    // 哪裡、哪一年，帶這個信仰的名字最多
    for (let c = 0; c < n; c++) {
      if (!LO.b[c][b]) continue;
      for (let q = f.q; q < H.Y.length; q++) {
        if (pctOf(c, b, q) < 6) continue;
        const v = livingNamed(gens(c, b, H.Y[q]));
        if (!o.name || v > o.name.v) o.name = { c, q, v };
      }
    }
    IMG_.log.forEach((M_, c) =>
      M_.forEach((L, m) => {
        for (let i = 0; i < (L || []).length; i += 6) {
          if (CK(L[i + 4]) !== 'tale' || IMG_.ref[L[i + 5]].tale !== e) continue;
          o.pics++;
          if (!o.pic || L[i] < o.pic.q) o.pic = { c, m, q: L[i], a: imgv(c, m, L[i] - 1)?.v, b: imgv(c, m, L[i]).v, how: IMG_.ref[L[i + 5]].how };
        }
      }),
    );
    o.key = f.key;
    return (LEFT[e] = o);
  }
  // 地名看法：改過名的先排，擠不下時留下它們
  let PNO = [-1, []];
  const pnord = (q) => (PNO[0] === q ? PNO[1] : (PNO = [q, [...G.tord].sort((a, b) => !cnAt(a, q) - !cnAt(b, q))])[1]);
  /* ---------- 盾徽：國色加一個字，遠看就認得 ---------- */
  function shield(x, y, r, id, al) {
    if (al < 0.02) return;
    const c = RC[id],
      ch = pname(id)[0],
      sg = snap().cu?.sc[H.pol[id].cap - 1].st ?? 5;
    X.save();
    X.globalAlpha *= al;
    X.translate(x, y);
    const p = new Path2D(
      `M${-r} ${-r * 0.95}Q0 ${-r * 1.22} ${r} ${-r * 0.95}L${r} ${r * 0.12}Q${r * 0.92} ${r * 0.9} 0 ${r * 1.28}Q${-r * 0.92} ${r * 0.9} ${-r} ${r * 0.12}Z`,
    );
    X.fillStyle = 'rgba(20,14,8,.42)';
    X.save();
    X.translate(1.2, 2);
    X.fill(p);
    X.restore();
    X.fillStyle = c;
    X.fill(p);
    X.save();
    X.clip(p);
    const g = X.createLinearGradient(-r, -r, r, r);
    g.addColorStop(0, 'rgba(255,244,214,.42)');
    g.addColorStop(0.5, 'rgba(255,244,214,0)');
    g.addColorStop(1, 'rgba(20,12,6,.38)');
    X.fillStyle = g;
    X.fillRect(-r * 1.2, -r * 1.3, r * 2.4, r * 2.8);
    if (id % 3 === 1) {
      X.fillStyle = 'rgba(255,246,222,.22)';
      X.fillRect(-r * 1.2, -r * 0.2, r * 2.4, r * 0.42);
    } else if (id % 3 === 2) {
      X.fillStyle = 'rgba(16,10,6,.2)';
      X.fillRect(0, -r * 1.3, r * 1.3, r * 2.8);
    }
    X.restore();
    X.strokeStyle = '#e2c98c';
    X.lineWidth = Math.max(1.4, r * 0.15);
    X.stroke(p);
    X.strokeStyle = 'rgba(34,22,10,.9)';
    X.lineWidth = Math.max(0.7, r * 0.06);
    X.stroke(p);
    Glyph.text(X, ch, 0, r * 0.06, r * 1.24, sg, { c: '#fff4d6', hc: 'rgba(30,18,8,.75)', halo: r * 0.16 });
    X.restore();
  }

  /* ---------- 郡縣層的地物：只有林子。城池不上地圖，收進縣卡 ---------- */
  const SK = [
      [0, 0, 2, 3, 3, 5, 0],
      [0, 0, 2, 3, 5, 5, 0],
    ],
    skey = (k, s, v) => `t${k}${k < 2 ? SK[k][s] : s}${k === 0 ? Math.min(v, 1) : v}`;
  function woods(al) {
    const T_ = M.d * 16,
      dim = Math.max(ez.people, ez.alarm, ez.road * 0.35, ez.word * 0.8, ez.tech * 0.55),
      a = al * ss(3.6, 5.4, 1.75 * T_) * (1 - dim) * (1 - ss(17, 34, T_)); // 一叢畫成幾十公里寬就太假了，再靠近換成真的樹
    if (a < 0.02 || !M.flat) return;
    const S = snap(),
      O = H.forest,
      cut = [0.02, 0.06, 0.16, 0.26, 0.36, 0.44, 0.46, 0.3],
      bx = [-M.x / M.a - 90, -M.y / M.d - 90, (w - M.x) / M.a + 90, (h - M.y) / M.d + 90],
      L = [];
    for (let j = 0; j < O.length; j += 6) {
      const u = O[j],
        v = O[j + 1];
      if (u < bx[0] || u > bx[2] || v < bx[1] || v > bx[3]) continue;
      const c = O[j + 4];
      if (st.role && !known(c)) continue;
      if (Math.floor(O[j + 5] / 10) / 100 < cut[Math.max(0, S.k[c - 1])]) continue;
      L.push([M.y + v * M.d, M.x + u * M.a, 'f' + O[j + 2] + O[j + 3]]);
    }
    L.sort((p, q) => p[0] - q[0]);
    X.globalAlpha = a;
    for (const [y, x, k] of L) fit(k, x, y, 1.9 * T_);
    X.globalAlpha = 1;
  }
  // 路：照道路規則（road_core.js）算出來的種類和好壞。畫法在 road.js
  function roads(al) {
    const T_ = M.d * 16,
      a = al * Math.max(ss(3.1, 4.6, T_) * (1 - Math.max(ez.people, ez.alarm, ez.word) * 0.8), ez.road * ss(1.2, 1.7, T_));
    if (a < 0.02 || !M.flat || !window.Roadway?.on()) return;
    Roadway.draw({ X, M, w, h, al: a, lens: ez.road, T_, known, y: snap().y });
  }

  // 夜側燈火：有電才亮，由示範聚落算出，不是衛星圖
  function lights() {
    const c = (G.lt ??= document.createElement('canvas'));
    c.width = 2048;
    c.height = 1024;
    const x = c.getContext('2d'),
      S = snap();
    x.fillStyle = '#000';
    x.fillRect(0, 0, 2048, 1024);
    x.globalCompositeOperation = 'lighter';
    D.P.forEach((p, i) => {
      const k = S.k[i],
        b = [0, 0, 0.02, 0.04, 0.07, 0.34, 1, 0.9][Math.max(0, k)];
      if (b < 0.03) return;
      const v = S.v[i],
        a = Math.sin(i * 12.9) * 43758.5,
        n = (2 + v * 5) * (k > 5 ? 1 : 0.5);
      for (let j = 0; j < n; j++) {
        const q = Math.sin(j * 78.2 + a) * 9973.1,
          d = (q - Math.floor(q)) * (j ? 5 + v * 1.5 : 0),
          t = a + j * 2.4,
          r = (j ? 0.8 : 1.3 + v * 0.55) * 1.5,
          X_ = p.x[0] / 16 + d * Math.cos(t),
          Y_ = p.x[1] / 16 + d * Math.sin(t),
          g = x.createRadialGradient(X_, Y_, 0, X_, Y_, r * 1.6),
          u = Math.min(1, 0.28 + Math.sqrt(p.p || 60) / 34) * (j ? 0.6 : 1) * b;
        g.addColorStop(0, `rgba(255,255,255,${u})`);
        g.addColorStop(1, 'rgba(255,255,255,0)');
        x.fillStyle = g;
        x.fillRect(X_ - r * 2, Y_ - r * 2, r * 4, r * 4);
      }
    });
    x.globalCompositeOperation = 'source-over';
    return c;
  }
  const fdc = {};
  function field(t) {
    return (fdc[t] ??= (() => {
      const c = document.createElement('canvas');
      c.width = c.height = 96;
      const x = c.getContext('2d'),
        R = (i) => {
          const v = Math.sin(i * 91.7 + t * 13) * 1e4;
          return v - Math.floor(v);
        };
      for (let i = 0; i < 6; i++) {
        const y = i * 16;
        if (t === 1) {
          x.fillStyle = 'rgba(62,72,28,.5)';
          x.fillRect(0, y + 1, 96, 4.5);
          x.fillStyle = 'rgba(214,204,136,.36)';
          x.fillRect(0, y + 8, 96, 3.6);
        } else if (t === 2) {
          x.fillStyle = 'rgba(84,66,40,.36)';
          x.fillRect(0, y, 96, 5);
          for (let k = 0; k < 12; k++) {
            x.fillStyle = k % 2 ? 'rgba(52,82,38,.7)' : 'rgba(112,142,70,.62)';
            x.beginPath();
            x.arc(k * 8 + 4, y + 10, 3.1, 0, 7);
            x.fill();
          }
        } else if (t === 3) {
          x.fillStyle = 'rgba(86,62,36,.42)';
          x.fillRect(0, y, 96, 3.4);
          x.fillStyle = 'rgba(206,178,132,.34)';
          x.fillRect(0, y + 6, 96, 2.8);
        }
      }
      if (t === 5)
        for (let i = 0; i < 46; i++) {
          x.fillStyle = i % 3 ? 'rgba(74,62,40,.16)' : 'rgba(96,116,66,.30)';
          x.beginPath();
          x.ellipse(R(i) * 96, R(i + 50) * 96, 3 + R(i + 9) * 8, 2 + R(i + 19) * 4, 0, 0, 7);
          x.fill();
        }
      if (t === 4)
        for (let i = 0; i < 40; i++) {
          x.fillStyle = i % 2 ? 'rgba(30,48,28,.42)' : 'rgba(104,130,78,.32)';
          x.beginPath();
          x.arc(R(i) * 96, R(i + 50) * 96, 4 + R(i + 9) * 6, 0, 7);
          x.fill();
        }
      return c;
    })());
  }

  function names(al) {
    const s = cam.s,
      wt = ez.water,
      T_ = M.d * 16,
      pap = 1 - ss(2.35, 2.75, s - 2),
      a = al * Math.max(ss(3, 4.4, T_) * lerp(0.8, 1, wt), wt * ss(4.1, 4.5, s)) * (1 - ez.alarm * 0.7) * (1 - ez.role);
    if (a > 0.02)
      D.N.forEach(([n, x, y, r, k], i) => {
        if (k < 2 && T_ < 3) return;
        const q = P2(x, y);
        if (q[2] < 0.2) return;
        say('rv' + i, q[0], q[1], 46, 26, a, () => {
          X.translate(q[0], q[1]);
          X.rotate(cl(r, -1.1, 1.1));
          text(n, 0, 0, k > 2 ? 16.5 : 14.5, { c: '#24485a', hc: 'rgba(226,220,196,.72)' });
        });
      });
    const o = al * ss(3.2, 3.5, s) * (1 - ss(4.4, 4.7, s));
    if (o > 0.02)
      for (const [n, x, y] of [
        ['太平洋', 29700, 6600],
        ['印度洋', 24300, 8300],
      ]) {
        const q = P2(x, y);
        if (q[2] < 0.3) continue;
        X.save();
        X.globalAlpha = o * 0.85;
        [...n].forEach((c, i) =>
          text(c, q[0] + (i - 1) * 27, q[1] + Math.abs(i - 1) * 3, 18, {
            c: lerp(0, 1, pap) > 0.5 && M.flat ? '#3c5a5c' : '#cfe4e6',
            hc: M.flat ? 'rgba(214,214,190,.4)' : 'rgba(10,44,62,.5)',
          }),
        );
        X.restore();
      }
  }
  // 比例尺：地表從頭到尾都是真的公里和公尺，太空只在鄰星以上給光年
  function bar() {
    const s = cam.s,
      W = wpx(s),
      el = $('#syn');
    let px_, t;
    const nice = (v) => {
      const p = 10 ** Math.floor(Math.log10(v)),
        m = v / p;
      return (m >= 5 ? 5 : m >= 2 ? 2 : 1) * p;
    };
    if (s < 1.6) {
      const k = (W * KA) / D.star.ly,
        n = nice(92 / k);
      px_ = n * k;
      t = n + ' 光年';
    } else if (s < 2.75) t = '距離為示意';
    else {
      const k = W / EARTH / 1000,
        n = nice(92 / k);
      px_ = n * k;
      t = n < 1000 ? n + ' 公尺' : (n / 1000).toLocaleString() + ' 公里';
    }
    const i = el.firstElementChild;
    i.style.display = px_ ? 'block' : 'none';
    if (px_) i.style.width = px_.toFixed(1) + 'px';
    if (el.children[1].textContent !== t) el.children[1].textContent = t;
  }

  /* ---------- 地表：球面、攤開、平面共用同一段 ---------- */
  function land(al, ph) {
    const s = cam.s - 2,
      L = st.lens,
      z = ez,
      S = snap(),
      day = st.mode === 'day',
      far = 1 - ss(2.3, 2.85, s),
      near = ss(3.3, 3.62, s),
      gf = lerp(0.5, 1, ss(1, 1.9, s)),
      pap = M.flat ? 1 - ss(2.36, 2.78, s) : 0,
      T_ = M.d * 16,
      wt = z.water,
      box = [-M.x / M.a, -M.y / M.d, (w - M.x) / M.a, (h - M.y) / M.d];
    const seen = M.flat
      ? (i) => {
          const p = D.P[i].x,
            m = 1100;
          return p[0] > box[0] - m && p[0] < box[2] + m && p[1] > box[1] - m && p[1] < box[3] + m;
        }
      : (i) => {
          const q = P2(...D.P[i].x);
          return q[2] > -0.15 && q[0] > -60 && q[0] < w + 60 && q[1] > -60 && q[1] < h + 60;
        };
    const prov = (i) => geo('p' + i, G.prov[i]),
      paint_ = (key, fn, col, a, pat) => {
        const g = group(S, key, fn);
        if (!g.r.length) return;
        X.globalAlpha = al * a * (1 - near);
        if (pat)
          fillPat(
            geo('g' + key, g),
            pat === 'mix' ? 'mix' + col : pat,
            pat === 'dots' ? dots : pat === 'mix' ? () => hatch(col, 10, 4) : () => hatch(col, 8, 3),
          );
        else {
          X.fillStyle = col;
          X.fill(geo('g' + key, g), 'evenodd');
        }
      };
    X.save();
    X.lineJoin = 'round';
    X.lineCap = 'round';
    if (s > 3.03) shire0(al);
    setW();
    // 國色：遠看一整塊，近看只剩邊界內側一圈
    if (z.realm > 0.01 && near < 1) {
      const o = z.realm * al * (1 - near),
        fA = lerp(0.05, lerp(0.44, 0.58, pap), far) * lerp(0.72, 1, 1 - M.k),
        bw = lerp(15, 8, far) * gf;
      for (const i of S.ids) {
        const p = geo('r' + i, S.realm[i]),
          c = RC[i];
        X.globalAlpha = o * fA;
        X.fillStyle = c;
        X.fill(p, 'evenodd');
        X.save();
        X.clip(p, 'evenodd');
        X.strokeStyle = c;
        X.globalAlpha = o * 0.2;
        X.lineWidth = px(bw * 2.5);
        X.stroke(p);
        X.globalAlpha = o * 0.3;
        X.lineWidth = px(bw * 1.5);
        X.stroke(p);
        X.globalAlpha = o * 0.8;
        X.lineWidth = px(bw * 0.62);
        X.stroke(p);
        X.restore();
      }
    }
    if (MK && z.realm > 0.01 && near < 1) {
      const T = tribes(S);
      for (const [t] of T.L) paint_('tb' + t, (c) => T.v[c] === t, tbcol(t), z.realm * lerp(0.2, 0.46, far));
      if (T.e.r.length) {
        const p = geo('tbe', T.e, false);
        X.globalAlpha = al * z.realm * (1 - near) * 0.8;
        X.strokeStyle = '#4a2a16';
        X.lineWidth = px(1.7 * gf);
        X.setLineDash([px(5), px(4)]);
        X.stroke(p);
        X.setLineDash([]);
      }
    }
    if (z.people > 0.01 && near < 1) {
      FB.forEach((b, i) => paint_('f' + i, (c) => S.f[c] !== null && FB.findIndex((q) => S.f[c] < q[0]) === i, b[1], z.people * 0.74));
      paint_('fn', (c) => S.f[c] === null, '', z.people, 'dots');
    }
    if (z.tech > 0.01 && near < 1 && TN && st.tk !== '') paintTech(S, paint_, z.tech);
    else if (z.tech > 0.01 && near < 1) {
      if (st.tech === null) {
        LOOK.forEach((l, i) => paint_('k' + i, (c) => S.k[c] === i, l[1], z.tech * 0.76));
        paint_('k-', (c) => S.k[c] < 0, '', z.tech, 'dots');
      } else {
        const t = st.tech,
          g = (v) => (c) => tstate(t, c, S.y) === v;
        paint_(`t${t}2`, g(2), '#3f8f6c', z.tech * 0.74);
        paint_(`t${t}1`, g(1), '#c9973a', z.tech * 0.9, 'know');
        paint_(`t${t}3`, g(3), CIN, z.tech * 0.9, 'lost');
        paint_(`t${t}0`, g(0), '', z.tech, 'dots');
      }
    }
    if (z.trade > 0.01 && near < 1 && st.ec && EK) paintEcon(S, paint_, z.trade);
    if (z.road > 0.01 && near < 1 && window.Roadway) Roadway.paint(paint_, z.road, S.y);
    if (z.clim > 0.01 && near < 1 && window.Clim)
      Clim.paint(paint_, z.clim * al * (1 - near), S.y, {
        X,
        flat: M.flat,
        clip: () => X.clip(geo('gland', group(S, 'land', () => true)), 'evenodd'),
        // 結冰的河：只在冷的那幾縣裡描白
        rivers: (k, f, a) => {
          const g = group(S, k, f);
          if (!g.r.length) return;
          X.save();
          X.clip(geo('g' + k, g), 'evenodd');
          X.strokeStyle = '#f4fbff';
          G.riv.forEach((r, i) => ((X.globalAlpha = a), (X.lineWidth = px([1.2, 2, 3.2, 5][i] * gf)), X.stroke(geo('v' + i, r, false))));
          X.restore();
        },
      });
    if (z.word > 0.01 && near < 1) {
      const cu = cult(S),
        o = z.word * lerp(0.7, 0.78, pap);
      if (st.img !== null) {
        const mn = civs(S);
        if (isT()) paintLore(S, o, paint_, z.word);
        else if (st.img === -2) for (let k = 0; k < 5; k++) paint_('fs' + k, (c) => fbin(fast(c, S.q)) === k, FST[k], o);
        else if (st.img < 0) {
          for (let k = 0; k < 7; k++) {
            paint_('cv' + k, (c) => mn.main[c] === k, LFC[k], o);
            paint_('cx' + k, (c) => mn.two[c] === k, LFC[k], z.word * 0.85, 'mix');
          }
        } else {
          // 顏色是主要源頭，深淺是不同的樣子
          const m = st.img,
            v = ((S.iv ??= {})[m] ??= D.P.map((_, c) => {
              const p = imgv(c, m, S.q);
              if (!p) return null;
              const a = shares(p.s);
              return a.indexOf(Math.max(...a)) + '_' + p.v.join('');
            }));
          for (const t of new Set(v)) {
            if (t === null) paint_('im' + m + 'n', (c) => v[c] === null, '#4a4740', o * 0.8);
            else {
              const a = h01([...t].reduce((s, x) => s * 31 + x.charCodeAt(0), 7) % 9973, 3);
              paint_(
                `im${m}_${t}`,
                (c) => v[c] === t,
                a > 0.5 ? People.mix(LFC[+t[0]], '#fff0cc', (a - 0.5) * 0.9) : People.mix(LFC[+t[0]], '#231a14', (0.5 - a) * 0.8),
                o,
              );
            }
          }
        }
      } else if (st.read) {
        const b = st.sel?.k === 'p' ? st.sel.id - 1 : st.at,
          m = (S.rd ??= {}),
          v = (m[b + '/' + cu.sc[b].fam] ??= D.P.map((_, c) => legible(b, c, S)));
        for (let k = 0; k < 5; k++)
          paint_(`rd${b}_${cu.sc[b].fam}_${k}`, (c) => v[c] !== null && Math.min(4, Math.floor(v[c] / 200)) === k, RDC[k], o);
        paint_(`rd${b}_${cu.sc[b].fam}_n`, (c) => v[c] === null, '#3a3f45', o * 0.72);
      } else if (st.word === null) for (const i of cu.ids) paint_('L' + i, (c) => cu.l[c] === i, lcol(i), o);
      else {
        const m = (S.wd ??= {}),
          v = (m[st.word] ??= D.P.map((_, c) => {
            if (st.word > 11) return loan(st.word - 12, c, S.q)?.src ?? null;
            const w = words(c, S.q);
            return w.v ? 1e6 + w.v[st.word] : w.t[st.word];
          })),
          // 方字區：同字不同音用同一色系的深淺，看得出音變走到哪
          col = (t) =>
            t < 1e6
              ? wcol(t)
              : ((b, a) => People.mix(b, a > 0.5 ? '#fff0cc' : '#231a14', Math.abs(a - 0.5) * 1.05))(wcol(5000 + (((t - 1e6) / 100) | 0)), h01(t, 5));
        for (const t of new Set(v))
          t === null
            ? paint_('w' + st.word + 'n', (c) => v[c] === null, '', z.word, 'dots')
            : paint_(`w${st.word}_${t}`, (c) => v[c] === t, st.word < 12 ? col(t) : lcol(t), o);
      }
      // 沒有文字的地方蓋細點；兩套字的交界畫粗虛線
      const nk = group(S, 'nw', (c) => !cu.sc[c].st);
      if (st.word === null && st.img === null && nk.r.length) {
        X.globalAlpha = al * z.word * 0.34 * (1 - near);
        fillPat(geo('nw', nk), 'dots', dots);
      }
      const e = (S.fe ??= (() => {
        const f = (a) => (a && cu.sc[a - 1].st ? cu.sc[a - 1].fam : -1),
          r = D.C.filter((c) => c[0] && c[1] && f(c[0]) !== f(c[1]) && f(c[0]) >= 0 && f(c[1]) >= 0).map((c) => c.slice(2));
        return { r, p: pathOf(r, false) };
      })());
      if (e.r.length && st.img === null) {
        X.globalAlpha = al * z.word * (1 - near);
        X.strokeStyle = '#fbf1d6';
        X.lineWidth = px(5.4 * gf);
        const p = geo('fe', e, false);
        X.stroke(p);
        X.strokeStyle = '#2a1c10';
        X.lineWidth = px(2.8 * gf);
        X.setLineDash([px(8), px(5)]);
        X.stroke(p);
        X.setLineDash([]);
      }
    }
    if (z.alarm > 0.01 && near < 1 && hzOn()) paintHaz(S, paint_, z.alarm);
    if (z.alarm > 0.01 && !hzOn()) {
      X.globalAlpha = al * z.alarm * (1 - near);
      D.P.forEach((p, i) => {
        if (S.own[i] === 1 && S.f[i] !== null && S.f[i] < 30 && known(i + 1)) fillPat(prov(i), 'food', () => hatch('rgba(194,59,34,.75)', 7, 2));
      });
    }
    X.strokeStyle = pap > 0.5 ? '#3f6672' : '#3b7386';
    [ss(2.45, 2.9, s), Math.max(ss(1.95, 2.55, s), wt * ss(1.6, 2, s)), ss(1.25, 1.9, s), ss(1.0, 1.5, s)].forEach((g, k) => {
      g *= 1 - near * 0.9;
      if (g < 0.02) return;
      X.globalAlpha = al * g * lerp(0.78, 1, wt);
      X.lineWidth = px(lerp([0.6, 1, 1.6, 2.4][k], [0.9, 1.7, 2.9, 4.5][k], wt) * lerp(1.8, 0.8, far) * gf * lerp(0.5, 1, g));
      X.stroke(geo('v' + k, G.riv[k], false));
    });
    const ia = (1 - near) * ss(2.15, 2.8, s) * lerp(0.62, 0.4, Math.max(z.land, wt));
    if (ia > 0.01) {
      X.globalAlpha = al * ia;
      X.strokeStyle = 'rgba(240,226,188,.5)';
      X.lineWidth = px(2.6);
      if (s > 2.6) X.stroke(geo('in', S.inner, false));
      X.strokeStyle = '#2b2114';
      X.lineWidth = px(1.15);
      if (M.flat) X.setLineDash([px(5), px(3)]);
      X.stroke(geo('in', S.inner, false));
      X.setLineDash([]);
    }
    X.globalAlpha = al * (1 - near * 0.8) * lerp(0.5, 0.95, z.realm);
    X.strokeStyle = '#1d1710';
    X.lineWidth = px(lerp(1.1, 1.9, z.realm) * gf);
    X.stroke(geo('out', S.outer, false));
    X.globalAlpha = al * lerp(0.7, 0.9, pap);
    X.strokeStyle = pap > 0.5 ? '#3a2a1a' : INK;
    X.lineWidth = px(gf * lerp(1, 1.5, pap));
    X.stroke(geo('co', G.coast, false));
    if (z.realm > 0.01 && Math.abs(S.y - 1082) < 70) {
      X.globalAlpha = al * z.realm * (1 - near) * ss(0.95, 1.5, s);
      D.P.forEach((p, i) => {
        if (p.c && seen(i)) fillPat(prov(i), 'h' + p.c, () => hatch(RC[p.c], 9, 3.4));
      });
    }
    if (S.realm[1]) {
      const own = geo('r1', S.realm[1]);
      X.globalAlpha = al * (1 - near) * lerp(0.75, 1, Math.max(z.alarm, z.realm)) * (1 - z.word * 0.85);
      X.strokeStyle = 'rgba(29,22,14,.8)';
      X.lineWidth = px(4.6 * gf);
      X.stroke(own);
      X.strokeStyle = GOLD;
      X.lineWidth = px(2.5 * gf);
      X.stroke(own);
    }
    const live = (t) =>
      t.s ? used(8, t.id[0] - 1, S.y) && used(8, t.id.at(-1) - 1, S.y) : S.y > -200 && Math.min(S.k[t.id[0] - 1], S.k[t.id.at(-1) - 1]) >= 2;
    if (z.trade > 0.01 && !st.ec)
      D.T.forEach((t, i) => {
        if (!live(t)) return;
        const lw = (1.4 + t.v * 0.45) * gf,
          p = geo('t' + i, G.trade[i], false),
          o = al * z.trade;
        X.globalAlpha = o * 0.9;
        X.strokeStyle = 'rgba(62,34,18,.85)';
        X.lineWidth = px(lw + 2.4 * gf);
        X.stroke(p);
        X.strokeStyle = '#e8cf94';
        X.lineWidth = px(lw);
        X.stroke(p);
        X.strokeStyle = '#9a4420';
        X.lineWidth = px(lw * 0.6);
        X.setLineDash([px(7), px(11)]);
        X.lineDashOffset = -px(reduce ? 0 : ((t0 / 1000) * 16) % 18);
        X.stroke(p);
        X.setLineDash([]);
      });
    const St = D.stem.p,
      sw = Math.max(wt, z.alarm) * z.ev * (1 - near);
    let wp = null;
    if (sw > 0.01) {
      const p = geo('st', G.stemUp, false),
        hot = z.alarm > wt;
      X.globalAlpha = al * sw;
      X.strokeStyle = '#fbf3dc';
      X.lineWidth = px(8 * gf);
      X.stroke(p);
      X.strokeStyle = hot ? CIN : '#0f7fa6';
      X.lineWidth = px(5 * gf);
      X.stroke(p);
      X.strokeStyle = '#e9f7f4';
      X.lineWidth = px(1.6 * gf);
      X.setLineDash([px(5), px(10)]);
      X.lineDashOffset = -px(reduce ? 0 : ((t0 / 1000) * 22) % 15);
      X.stroke(p);
      X.setLineDash([]);
      const f = cl(waveIdx(ez.t), 0, St.length / 2 - 2),
        i = f | 0;
      wp = P2(lerp(St[i * 2], St[i * 2 + 2], f - i), lerp(St[i * 2 + 1], St[i * 2 + 3], f - i));
    }
    if (z.role > 0.01) {
      X.fillStyle = '#d8cdb0';
      if (S.q === H.case && st.at === D.vp - 1)
        G.old.forEach((g, i) => {
          X.globalAlpha = al * z.role * (0.12 + i * 0.11) * (1 - near);
          X.fill(geo('o' + i, g), 'evenodd');
        });
      X.globalAlpha = al * z.role * (1 - near);
      const g = st.role ? group(S, 'nk' + st.at, (c) => !known(c + 1)) : G.far;
      if (g.r.length) fillPat(geo('fr', g), 'dots', dots);
    }
    if (st.sel?.k === 'p') {
      X.globalAlpha = al * (1 - near);
      const p = prov(st.sel.id - 1);
      X.strokeStyle = INK;
      X.lineWidth = px(5 * gf);
      X.stroke(p);
      X.strokeStyle = '#fff3d0';
      X.lineWidth = px(2.6 * gf);
      X.stroke(p);
    }
    setS();
    if (M.k > 0.02) {
      const c = M.PC,
        u = M.sun,
        g = X.createLinearGradient(c[0] - u[0] * M.R * 0.1, c[1] + u[1] * M.R * 0.1, c[0] - u[0] * M.R * 1.15, c[1] + u[1] * M.R * 1.15);
      g.addColorStop(0, 'rgba(7,20,27,0)');
      g.addColorStop(1, 'rgba(7,20,27,.82)');
      X.globalAlpha = al * M.k * M.k;
      X.save();
      X.globalCompositeOperation = 'destination-out';
      X.fillStyle = g;
      X.beginPath();
      X.arc(c[0], c[1], M.R, 0, TAU);
      X.fill();
      X.restore();
    } // 夜側把圖層收掉，露出底下的燈火
    roads(al * (1 - near));
    woods(al * (1 - near));
    if (pap > 0.02) sheet_(al * pap);
    names(al * (1 - near));
    marts(al, S);
    if (s > 3.26) shire(al);
    if (s > 3.42 && shc === D.vp - 1) valley(al);
    towns(al * (1 - ss(3.4, 3.52, s)), S);
    // 盾徽、字與記號
    if (st.lens === 'word' && st.img === -7 && LD) trades(S, z.word * ss(1.3, 1.7, s) * al * (1 - near), s);
    if (EK && z.trade > 0.02 && (st.ec ? 'smwcg'.includes(st.ec) : S.y <= 0))
      trades(S, z.trade * ss(1.3, 1.7, s) * al * (1 - near) * (st.ec ? 0.7 : 1), s);
    if (EK && st.ec) linksEcon(S, z.trade * ss(1.3, 1.7, s) * al * (1 - near), s);
    if (hzOn() && z.alarm > 0.02) drawHaz(S, z.alarm * ss(1.25, 1.6, s) * al * (1 - near), s);
    const lbl = al * (1 - near),
      fl = z.ev * Math.max(wt, z.alarm) * (1 - near) * al * ss(0.72, 1, s) * (1 - ss(CREST + 7, CREST + 8, ez.t)),
      sp_ = (i) => P2(H.site[i][0], H.site[i][1]),
      fq = sp_(D.vp - 1);
    if (fl > 0.02) hold(fq[0], fq[1] + 10, 130, 56);
    if (tkOn() && z.tech > 0.05 && lbl > 0.02 && st.mode === 'year') {
      const a = lbl * z.tech * ss(1.35, 1.75, s);
      if (a > 0.02)
        for (const [xy, t, n, k, bad] of spotsTech(S)) {
          const q = P2(...xy);
          if (q[2] < 0.2) continue;
          X.save();
          X.globalAlpha = a;
          X.beginPath();
          X.arc(q[0], q[1], 6.5, 0, 7);
          X.fillStyle = bad ? '#c5402a' : '#ffd45e';
          X.fill();
          X.lineWidth = 2.4;
          X.strokeStyle = '#1c120a';
          X.stroke();
          X.restore();
          hold(q[0], q[1], 16, 16);
          const W_ = Math.max(76, [...t].length * 16);
          say('Tk' + k, q[0], q[1] + 28, W_, 34, a, () => {
            text(t, q[0], q[1] + 24, 15, { c: '#fff6dc', hc: 'rgba(24,12,8,.92)', halo: 3.4 });
            text(n, q[0], q[1] + 40, 11.5, { w: 600, c: '#ffe3b4', hc: 'rgba(24,12,8,.85)', halo: 2.8 });
          });
        }
    }
    const mute = 1 - Math.max(z.alarm, z.people * 0.7, z.tech * 0.5, wt * 0.3),
      ecw = st.ec ? z.trade : 0,
      sa = lbl * ss(1.35, 1.7, s) * (1 - Math.max(z.alarm, z.word, ecw, tkOn() ? z.tech : 0)),
      rl = lbl * ss(1.2, 1.6, s) * (1 - ss(2.5, 2.9, s)) * lerp(0.55, 1, mute) * (1 - z.alarm * 0.8) * (1 - z.word) * (1 - ecw);
    cult(S);
    if (sa > 0.02) {
      const big = [...S.ids].sort((a, b) => (b === 1) - (a === 1) || S.lab[b].n - S.lab[a].n);
      for (const id of big) {
        const c = H.pol[id].cap - 1;
        if (S.own[c] !== id || !known(c + 1)) continue;
        let q = sp_(c);
        const R = (H.site[c][2] / 16) * T_;
        if (q[2] < 0.3 || q[0] < -40 || q[1] < -40 || q[0] > w + 40 || q[1] > h + 40) continue;
        const r = lerp(9, 13.5, ss(1.7, 2.2, s)) * lerp(1, 0.84, ss(2.6, 3, s)) * (id === 1 ? 1.12 : 1),
          lz = rl > 0.02 && !(st.role && S.own.reduce((n, o, i) => n + (o === id && !known(i + 1)), 0) > S.lab[id].n * 0.35) ? labelSize(id, S) : 0,
          up = ss(15, 23, R) * (r * 1.2 + 13);
        if (lz >= 15 && q[2] > 0.3) {
          X.globalAlpha = sa * 0.9;
          X.fillStyle = '#2c1d10';
          X.strokeStyle = 'rgba(244,232,200,.9)';
          X.lineWidth = 1.6;
          X.beginPath();
          X.rect(q[0] - 3, q[1] - 3, 6, 6);
          X.stroke();
          X.fill();
          const a = S.lab[id],
            p = P2(a.x, a.y);
          q = [p[0] + Math.sin(a.an) * (lz * 0.62 + r * 1.2), p[1] - Math.cos(a.an) * (lz * 0.62 + r * 1.2), 1];
        }
        const y = q[1] - (lz >= 15 ? 0 : up);
        say('S' + id, q[0], y, r * 1.7, r * 1.9, sa, () => {
          shield(q[0], y, r, id, 1);
          if (lz >= 15 && S.cu.sc[c].st > 0 && S.cu.sc[c].st < 4) {
            X.globalAlpha *= rl;
            tag(pname(id), q[0], y + r + 10, 14, 5, { c: '#2c1d10', hc: 'rgba(242,230,198,.86)' });
          }
        });
      }
      if (rl > 0.02)
        for (const id of big) {
          const c = H.pol[id].cap - 1;
          if (!known(c + 1)) continue;
          if (
            !(st.role && S.own.reduce((n, o, i) => n + (o === id && !known(i + 1)), 0) > S.lab[id].n * 0.35 ? 0 : realmLabel(id, rl, S)) &&
            cam.s > 3.5
          ) {
            const q = sp_(c),
              r = 13,
              y = q[1] + r + 11,
              n_ = pname(id);
            if (q[2] > 0.3)
              say('R' + id, q[0], y, 14.5 * n_.length, 16, rl, () =>
                tag(n_, q[0], y, 14.5, S.cu.sc[c].st > 0 && S.cu.sc[c].st < 4 ? 5 : S.cu.sc[c].st, { c: '#2c1d10', hc: 'rgba(242,230,198,.82)' }),
              );
          }
        }
    }
    if (MK && z.realm > 0.02 && sa > 0.02)
      for (const [t] of tribes(S).L) {
        const c = tbC(t, S.q),
          q = sp_(c);
        if (q[2] < 0.3 || q[0] < -30 || q[1] < -30 || q[0] > w + 30 || q[1] > h + 30 || !known(c + 1)) continue;
        const r = lerp(11, 15, ss(1.8, 2.5, s)),
          y = q[1] - ss(2.5, 2.9, s) * 26;
        say('T' + t, q[0], y + 6, r * 2.5, r * 2 + 17, sa * z.realm, () => {
          totem(q[0], y, r, t, S.q);
          text(tbN(t), q[0], y + r + 9, 13, { c: '#fdf2d3', hc: 'rgba(34,18,8,.88)', halo: 3 });
        });
      }
    if (wp && sw > 0.02 && s > 1.9) {
      const g = al * sw * ss(1.9, 2.3, s);
      X.globalAlpha = g;
      X.strokeStyle = '#fbf3dc';
      X.fillStyle = z.alarm > wt ? CIN : '#0f7fa6';
      X.lineWidth = 2.5;
      X.beginPath();
      X.arc(wp[0], wp[1], 7, 0, TAU);
      X.fill();
      X.stroke();
      X.globalAlpha = g * wt;
      if (wt > 0.5) hold(wp[0], wp[1] - 20, 96, 22);
      text(st.t >= CREST ? '洪峰已到' : st.t > NOW ? '洪峰（預測）' : '洪峰在這裡', wp[0], wp[1] - 20, 14, { c: '#0b4a60' });
      X.globalAlpha = g;
      const q = D.stem.h * 2,
        a = P2(St[q], St[q + 1]);
      cloud(a[0] - 12, a[1] - 14);
      if (wt > 0.5) hold(a[0] - 22, a[1] + 4, 104, 60);
      X.globalAlpha = g * wt;
      text(`暴雨 第 ${RAIN} 日`, a[0] - 26, a[1] + 16, 14, { c: '#0b4a60' });
    }
    if (z.trade > 0.02 && !st.ec) {
      const v = {};
      D.T.forEach((t) => {
        if (live(t)) for (const k of [t.id[0], t.id.at(-1)]) v[k] = (v[k] || 0) + t.v;
      });
      for (const k in v) {
        const p = sp_(k - 1),
          r = (3.4 + Math.sqrt(v[k]) * 1.1) * gf;
        if (p[2] < 0.1) continue;
        X.globalAlpha = lbl * z.trade;
        X.fillStyle = '#fbf3dc';
        X.strokeStyle = '#6b2f14';
        X.lineWidth = 2.2 * gf;
        X.beginPath();
        X.arc(p[0], p[1], r, 0, TAU);
        X.fill();
        X.stroke();
      }
      if (!Object.keys(v).length) {
        X.globalAlpha = lbl * z.trade;
        text('還沒有長程商路，線是鄰近部落的往來', w * 0.42, h * 0.5, 16, { c: '#6b2f14' });
      }
    }
    if (z.alarm > 0.02 && lbl > 0.02 && !hzOn()) {
      const A = alarms()
          .map((q) => ({ ...q, q: sp_(q.k - 1) }))
          .filter(({ q }) => q[2] > 0.1 && q[0] > -20 && q[0] < w + 20 && q[1] > -20 && q[1] < h + 20),
        g = lbl * z.alarm * ss(1.5, 1.95, s);
      A.forEach(({ q }) => hold(q[0], q[1], 24, 24));
      for (const { p, k, q, f, l } of A) {
        const food = S.own[k - 1] === 1 && f !== null && f < 30;
        X.globalAlpha = g;
        badge(q[0], q[1], food ? 'food' : l ? 'lost' : 'claim');
        say('a' + k, q[0], q[1] + 22, 78, 17, g * ss(2.5, 2.7, s), () =>
          text(food ? `${p.n} 糧 ${f} 日` : l ? `${p.n} 失傳` : `${p.n} 界爭`, q[0], q[1] + 22, 13),
        );
      }
    }
    if (fl > 0.02 && fq[2] > 0.1) {
      X.globalAlpha = fl;
      badge(fq[0], fq[1], 'flood', true, ph);
      text(st.t < CREST ? `青渡 洪峰 ${(CREST - st.t).toFixed(0)} 日後` : '青渡 淹水', fq[0], fq[1] + 28, 15, { c: '#8a2412' });
    }
    PB = 9;
    const tdy = st.lens === 'word' ? 0 : 13 * townA(s);
    if (lbl > 0.02 && M.flat && T_ > 2.2) {
      for (const i of L === 'word' && st.img === -5 ? pnord(S.q) : G.tord) {
        const e = H.site[i],
          R = (e[2] / 16) * T_,
          na = lbl * (1 - ss(3.32, 3.42, s)) * (L === 'word' ? ss(9, 14, R) : ss(15, 23, R)) * (1 - z.alarm * (1 - ss(3.1, 3.3, s))),
          key = 'c' + i;
        if (na < 0.02) {
          LF.delete(key);
          continue;
        }
        const q = [M.x + e[0] * M.a, M.y + e[1] * M.d + tdy];
        if (q[0] < -30 || q[1] < -60 || q[0] > w + 30 || q[1] > h + 10 || !known(i + 1)) {
          LF.delete(key);
          continue;
        }
        const p = D.P[i],
          pn_ = cs(i, S.q),
          v = S.v[i],
          old = st.role && st.mode === 'day' && age(i + 1) >= 1 && L !== 'word',
          im = L === 'word' && st.img !== null;
        if (im) {
          const a_ = lbl * ss(7, 11, R) * (isT() ? ss(2.6, 2.9, s) : st.img < 0 ? ss(4.1, 4.5, s) : 1);
          if (a_ < 0.02) {
            LF.delete(key);
            continue;
          }
          if (isT()) {
            const t_ = under(i, S),
              d_ = st.img >= 20 ? 17 : 0;
            say(key, q[0], q[1] + 6 + d_, 62, 36, a_, () => {
              text(pn_, q[0], q[1] - 3 + d_, 15, { c: '#fdf6e2', hc: 'rgba(26,18,10,.86)', halo: 3 });
              if (t_) text(t_, q[0], q[1] + 14 + d_, 12.5, { f: NUM, w: 600, c: '#ffe9ae', hc: 'rgba(28,20,12,.8)', halo: 2.8 });
            });
          } else if (st.img === -2) {
            say(key, q[0], q[1] + 6, 60, 36, a_, () => {
              text(pn_, q[0], q[1] - 3, 15, { c: '#fdf6e2', hc: 'rgba(26,18,10,.86)', halo: 3 });
              text((fast(i, S.q) / 1000).toFixed(1) + ' 倍', q[0], q[1] + 14, 12.5, {
                f: NUM,
                w: 600,
                c: '#ffe9ae',
                hc: 'rgba(28,20,12,.8)',
                halo: 2.8,
              });
            });
          } else if (st.img < 0) {
            const a = civs(S).all[i],
              j = civs(S).main[i];
            say(key, q[0], q[1] + 6, 60, 36, a_, () => {
              text(pn_, q[0], q[1] - 3, 15, { c: '#fdf6e2', hc: 'rgba(26,18,10,.86)', halo: 3 });
              text(`${IMG_.far[j]} ${Math.round(a[j] / 10)}%`, q[0], q[1] + 14, 12.5, {
                f: NUM,
                w: 600,
                c: '#ffe9ae',
                hc: 'rgba(28,20,12,.8)',
                halo: 2.8,
              });
            });
          } else {
            const z_ = v > 2 ? 50 : v > 1 ? 44 : 38;
            if (imgv(i, st.img, S.q))
              say(key, q[0], q[1] - 4, z_ + 6, z_ + 20, a_, () => {
                pin(i, st.img, S.q, q[0], q[1] - 12, z_, RING);
                text(pn_, q[0], q[1] - 12 + z_ / 2 + 10, 12.5, { c: '#fdf6e2', hc: 'rgba(26,18,10,.86)', halo: 2.8 });
              });
            else LF.delete(key);
          }
          continue;
        }
        if (!S.cu.sc[i].st && raw(i, S.q) && !(L === 'word' && (st.word !== null || st.read))) {
          // 還沒有文字：畫記號，下面附一個今天看得懂的字
          const P_ = picsOf(i, S.q),
            z_ = (v > 1 ? 34 : v ? 30 : 27) * (P_.length > 2 ? 0.92 : 1);
          say(key, q[0], q[1] + 4, Marks.size(P_)[0] * z_ + 8, z_ + 22, na, () => {
            const c = mtag(P_, q[0], q[1] - 4, z_, lvAt(i, S.y));
            text(pn_, q[0], q[1] - 4 + c.h / 2 + 5, 12.5, { c: '#f4e6c2', hc: 'rgba(28,18,10,.85)', halo: 2.8 });
          });
          continue;
        }
        const sc = S.cu.sc[i],
          W_ = L === 'word',
          far_ = W_ && (sc.fam > 0 || sc.unit === 'syllable') && sc.st > 0,
          wr = far_ && !st.read ? writ(i, S.q, sc) : null,
          rdv =
            W_ && st.read
              ? (S.rd?.[(st.sel?.k === 'p' ? st.sel.id - 1 : st.at) + '/' + S.cu.sc[st.sel?.k === 'p' ? st.sel.id - 1 : st.at].fam]?.[i] ?? null)
              : null,
          arc = !far_ && sc.st > 0 && sc.st < 5, // 古文字旁邊一定附今天的寫法
          yin = !W_ || st.word !== null || v < 2 || st.read ? '' : wr ? wr.now : spell(pn_, i, S.q),
          two =
            L === 'people' ||
            (L === 'tech' && (st.nd !== null || st.tech !== null)) ||
            (W_ && (st.word !== null || far_ || yin || st.read)) ||
            old ||
            arc,
          sz = v > 2 ? 17 : v > 1 ? 15.5 : 14,
          big = W_ ? sz + 3 : arc ? sz + 2 : sz,
          vt = far_ && sc.fam > 0 && Glyph.pack(sc.fam).dir === 'ttb' && st.word === null && !st.read;
        say(
          key,
          q[0],
          q[1] + (two && !vt ? 8 : 0),
          Math.max(big * (far_ ? 3.4 : 2.6), two && (yin || arc) ? (arc ? 30 : 4) + yin.length * 6.6 : 0),
          vt ? 64 : two ? 38 : 20,
          na,
          () => {
            if (W_ && st.word !== null) {
              const f = st.word < 12 ? words(i, S.q).f[st.word] : loan(st.word - 12, i, S.q)?.w;
              text(f || '沒有', q[0], q[1] - 3, f ? 16 : 13, { f: IPA, w: f ? 700 : 500, c: '#fdf6e2', hc: 'rgba(26,18,10,.86)', halo: 3.2 });
              text(pn_, q[0], q[1] + 14, 12.5, { c: '#eadfc2', hc: 'rgba(28,20,12,.8)', halo: 2.6 });
              return;
            }
            if (W_ && st.read) {
              text(pn_, q[0], q[1] - 3, 15, { c: '#fdf6e2', hc: 'rgba(26,18,10,.86)', halo: 3 });
              text(rdv === null ? (sc.st ? '不同文字' : '沒有文字') : Math.round(rdv / 10) + '%', q[0], q[1] + 14, 13, {
                f: NUM,
                w: 700,
                c: rdv === null ? '#cfc6ae' : '#ffe9ae',
                hc: 'rgba(28,20,12,.8)',
                halo: 2.8,
              });
              return;
            }
            if (far_) {
              const c = tag(wr.w, q[0], q[1] - (vt ? 8 : 4), vt ? 19 : 21, sc.st, sc.fam ? { fam: sc.fam } : {});
              text(pn_ + (wr.now && v > 1 ? ' ' + wr.now : ''), q[0], q[1] + (vt ? c.h / 2 : 17), 12.5, {
                f: IPA,
                w: 600,
                c: '#eadfc2',
                hc: 'rgba(28,20,12,.8)',
                halo: 2.6,
              });
              return;
            }
            tag(pn_, q[0], q[1], big, sc.st, sc.lost && W_ ? { c: '#c9bfa6' } : {});
            if (two) {
              const f = S.f[i],
                tt =
                  L === 'people'
                    ? f === null
                      ? '未知'
                      : f + ' 日'
                    : L === 'tech' && st.nd !== null && TN
                      ? TSH[tks(st.nd, i, S.y)] || '沒聽過'
                      : L === 'tech' && st.tech !== null
                        ? ['沒聽過', '造不出', '在用', '失傳'][tstate(st.tech, i, S.y)]
                        : W_
                          ? yin
                          : !old || age(i + 1) > 99
                            ? ''
                            : Math.max(1, Math.round(age(i + 1))) + ' 日前';
              text(arc ? (pn_ + ' ' + tt).trim() : tt, q[0], q[1] + 17, 12.5, {
                f: IPA,
                w: 600,
                c: L === 'people' && f !== null && f < 30 ? '#ffb39c' : '#e6dcc0',
                hc: 'rgba(28,20,12,.8)',
                halo: 2.6,
              });
            }
          },
        );
      }
    }
    // 語言名：遠看時擺在各自的中心
    if (z.word > 0.05 && lbl > 0.02 && st.word === null && !st.read && st.img === null) {
      const a = lbl * z.word * ss(1.3, 1.7, s) * (1 - ss(2.75, 3.05, s)),
        cu = S.cu;
      if (a > 0.02)
        for (const id of [...cu.ids].sort((a, b) => cu.cen[b][2] - cu.cen[a][2])) {
          const [x, y, n] = cu.cen[id],
            q = P2(x, y),
            t = lname(id),
            z_ = cl(12 + Math.sqrt(n) * 1.1, 13, 22);
          if (n < 4 || q[2] < 0.2 || (st.role && !known(CU.lang[id].c + 1))) continue;
          say('Ln' + id, q[0], q[1], t.length * z_, z_ + 6, a, () => tag(t, q[0], q[1], Math.round(z_), 5, { c: '#fdf4dc' }));
        }
    }
    // 圖像：遠看時同樣子的縣合成一張；文明：名字放在各自的中心
    if (z.word > 0.05 && lbl > 0.02 && st.img !== null) {
      const a = lbl * z.word * ss(1.3, 1.7, s) * (1 - (isT() ? ss(2.6, 2.9, s) : st.img < 0 ? ss(4.1, 4.5, s) : ss(3.6, 4.1, s)));
      if (st.img >= 20) routes(S, z.word * ss(1.3, 1.7, s), 0.7 + 0.8 * ss(2.4, 4.2, s));
      if (isT() && (a > 0.02 || st.img >= 20))
        for (const [c, t, n, k] of spotsLore(S)) {
          const q = P2(H.site[c][0], H.site[c][1]);
          if (q[2] < 0.2 || (st.role && !known(c + 1))) continue;
          if (st.img === -6) {
            say('Tb' + k, q[0], q[1] + 6, 40, 44, a, () => {
              totem(q[0], q[1], 14, k, S.q);
              text(t, q[0], q[1] + 24, 13, { c: '#fdf2d3', hc: 'rgba(34,18,8,.88)', halo: 3 });
            });
            continue;
          }
          if (st.img === -5) {
            say('Pn' + c, q[0], q[1], 60, 26, a, () => text(t, q[0], q[1], 14.5, { c: '#fff3cf', hc: 'rgba(26,18,10,.9)', halo: 3.2 }));
            continue;
          }
          say('Lo' + k, q[0], q[1], 92, 44, st.img >= 20 ? lbl * z.word : a, () => {
            tag(t, q[0], q[1] - 6, 20, 5, { c: '#fdf4dc' });
            text(n, q[0], q[1] + 15, 12.5, { f: NUM, w: 600, c: '#ffe9ae', hc: 'rgba(28,20,12,.8)', halo: 2.8 });
          });
        }
      if (a > 0.02 && st.img === -1)
        for (const [c, n, j] of civSpots(S)) {
          const q = P2(H.site[c][0], H.site[c][1]);
          if (q[2] < 0.2 || (st.role && !known(c + 1))) continue;
          say('Cv' + j, q[0], q[1], 92, 44, a, () => {
            tag(IMG_.far[j] + '文明', q[0], q[1] - 6, 21, 5, { c: '#fdf4dc' });
            text(n + ' 縣', q[0], q[1] + 15, 12.5, { f: NUM, w: 600, c: '#ffe9ae', hc: 'rgba(28,20,12,.8)', halo: 2.8 });
          });
        }
      if (a > 0.02 && st.img >= 0 && st.img < 20)
        for (const [c, n] of herds(S, st.img)) {
          if (n < 2) break;
          const q = P2(H.site[c][0], H.site[c][1]),
            z_ = Math.round(cl(27 + Math.sqrt(n) * 3.2, 30, 62) / 4) * 4;
          if (q[2] < 0.2 || q[0] < -40 || q[1] < -40 || q[0] > w + 40 || q[1] > h + 40 || (st.role && !known(c + 1))) continue;
          say('Pc' + c, q[0], q[1], z_ + 5, z_ + 5, a, () => pin(c, st.img, S.q, q[0], q[1], z_, RING));
        }
    }
    if (hzOn() && z.alarm > 0.05 && lbl > 0.02) {
      const a = lbl * z.alarm * ss(1.35, 1.75, s);
      if (a > 0.02)
        for (const [xy, t, n, k] of spotsHaz(S)) {
          const q = P2(...xy);
          if (q[2] < 0.2) continue;
          say('Hz' + k, q[0], q[1] + 25, 96, 34, a, () => {
            text(t, q[0], q[1] + 21, 15, { c: '#fff6dc', hc: 'rgba(24,12,8,.92)', halo: 3.4 });
            text(n, q[0], q[1] + 37, 11.5, { w: 600, c: '#ffe3b4', hc: 'rgba(24,12,8,.85)', halo: 2.8 });
          });
        }
    }
    if (EK && st.ec && z.trade > 0.05 && lbl > 0.02) {
      const a = lbl * z.trade * ss(1.3, 1.7, s) * (1 - ss(2.6, 2.9, s));
      if (a > 0.02)
        for (const [c, t, n, k] of spotsEcon(S)) {
          const q = P2(H.site[c][0], H.site[c][1]);
          if (q[2] < 0.2 || (st.role && !known(c + 1))) continue;
          say('Ec' + st.ec + k, q[0], q[1], 92, 44, a, () => {
            text(t, q[0], q[1] - 6, 17, { c: '#fff3cf', hc: 'rgba(26,18,10,.9)', halo: 3.4 });
            text(n, q[0], q[1] + 13, 12.5, { f: NUM, w: 600, c: '#ffe9ae', hc: 'rgba(28,20,12,.8)', halo: 2.8 });
          });
        }
    }
    // 你在這裡：插一面自己顏色的旗
    if (st.role && lbl > 0.02 && s > 1.4) {
      const q = P2(H.site[st.at][0], H.site[st.at][1]);
      if (q[2] > 0.2) {
        X.globalAlpha = lbl;
        X.translate(q[0] + (S.seat.has(st.at) ? 15 : 0), q[1] - ss(15, 23, (H.site[st.at][2] / 16) * T_) * 12);
        X.strokeStyle = '#1d140c';
        X.lineWidth = 4;
        X.stroke(new Path2D('M0 0V-26'));
        X.fillStyle = me().col;
        const f = new Path2D('M0 -26L17 -21.500L0 -15Z');
        X.lineWidth = 3.4;
        X.stroke(f);
        X.fill(f);
        X.strokeStyle = '#f6e6bd';
        X.lineWidth = 1.8;
        X.stroke(new Path2D('M0 0V-26'));
        X.setTransform(dpr, 0, 0, dpr, 0, 0);
      }
    }
    X.restore();
    if (window.Army) Army.draw({ X, M, w, h, al, known, s, lens: st.lens });
  }
  // 紙圖的邊框暗角與羅盤
  function sheet_(al) {
    X.save();
    X.globalAlpha = al * 0.5;
    const g = X.createRadialGradient(w / 2, h / 2, Math.min(w, h) * 0.42, w / 2, h / 2, Math.hypot(w, h) * 0.56);
    g.addColorStop(0, 'rgba(70,44,20,0)');
    g.addColorStop(1, 'rgba(70,44,20,.75)');
    X.fillStyle = g;
    X.fillRect(0, 0, w, h);
    const q = P2(29900, 8900),
      r = 30;
    X.globalAlpha = al * 0.62;
    X.translate(q[0], q[1]);
    X.strokeStyle = X.fillStyle = '#4a3420';
    X.lineWidth = 1;
    X.beginPath();
    X.arc(0, 0, r, 0, TAU);
    X.moveTo(r * 0.72, 0);
    X.arc(0, 0, r * 0.72, 0, TAU);
    X.stroke();
    for (let i = 0; i < 8; i++) {
      X.save();
      X.rotate((i * Math.PI) / 4);
      const l = i % 2 ? r * 0.66 : r * 1.12,
        k = i % 2 ? 3 : 5;
      X.beginPath();
      X.moveTo(0, -l);
      X.lineTo(k, -k);
      X.lineTo(0, 0);
      X.closePath();
      X.fill();
      X.beginPath();
      X.moveTo(0, -l);
      X.lineTo(-k, -k);
      X.lineTo(0, 0);
      X.closePath();
      X.stroke();
      X.restore();
    }
    text('北', 0, -r * 1.42, 14, { c: '#4a3420', hc: 'rgba(230,220,190,.6)' });
    X.restore();
  }

  function cloud(x, y) {
    X.fillStyle = 'rgba(28,62,76,.92)';
    X.beginPath();
    X.arc(x - 9, y, 7, 0, 7);
    X.arc(x, y - 5, 9.5, 0, 7);
    X.arc(x + 10, y, 7.5, 0, 7);
    X.rect(x - 10, y, 21, 7);
    X.fill();
    X.strokeStyle = '#0f7fa6';
    X.lineWidth = 2;
    X.lineCap = 'round';
    X.beginPath();
    for (const d of [-7, 0, 7]) {
      X.moveTo(x + d, y + 9);
      X.lineTo(x + d - 3, y + 15);
    }
    X.stroke();
  }

  const PT = ['', ['#9d9752', '稻田'], ['#71894a', '菜地'], ['#a5875c', '休耕'], ['#50683f', '林地'], ['#b9aa86', '聚落']];

  /* ---------- 河谷：開墾、蓋房、修路都看當年會什麼 ---------- */
  const depth = (p) => p.h + (p.pr ? 7 : -LIFT) * ez.lev;
  let WAY;
  let BV, LND; // valley.json：地圖和 3D 共用的地塊；land.json：地形的規則表，也是共用
  const VG = ['#8c8055', '#978658', '#9d8d62', '#a3946c', '#a69a76', '#8d857a', '#868a86', '#8fa886'];
  /** 地塊、房子和城牆來自 burg_core.js，3D 地形讀的是同一份：這裡有幾間房子，走進去就有幾間 */
  const BU = (v) => (v * 8192) / BV.w + 4096,
    bring = (r) => {
      const o = [];
      for (const v of r) o.push(BU(v));
      return o;
    },
    HSP = [
      ['h00', 'h02', 'h01'],
      ['h10', 'h11', 'h12'],
      ['h22', 'h20', 'h21'],
      ['h31', 'h40', 'h42'],
      ['h50', 'h51', 'h52'],
      ['u5', 'u5', 'u5'],
      ['h60', 'h62', 'h60'],
      ['h71', 'h70', 'h72'],
    ],
    HSZ = [17, 20, 23, 22, 25, 56, 46, 48];
  function vst(q = Q()) {
    const J = window.Live?.J,
      FT = window.Fate?.core() || null,
      RW = window.Roadway?.on() ? Roadway.S.r : null;
    if (G.vq === q && G.vj === J && G.vf === FT && G.vr === RW) return G.vs_;
    const S = snap(q),
      c = D.vp - 1,
      V = D.valley,
      sp_ = Shire.spec(J && Shire.on ? Shire.bg(c, H.Y[q]) : `${S.k[c]}|500|1|0|1010000000000000`),
      P = Burg.plan(G.bm, sp_),
      T = FT ? Burg.tombs(G.bm, sp_, P, ...FT.yard(c, H.Y[q])) : { i: -1, g: [], big: null },
      k = P.k,
      use = P.use,
      dl = [],
      put_ = (x, y, key, r) => dl.push([y, x, key, r]);
    P.hs.forEach((h, n) => put_(BU(h[0]), BU(h[1]), HSP[h[4]][h01(n, h[5]) * 3 | 0], HSZ[h[4]]));
    if (P.hall) put_(BU(P.hall[0]), BU(P.hall[1]), 'u' + (k === 5 ? 4 : k), k > 5 ? 60 : 46);
    if (k > 0 && k < 6) for (let i = 0; i < 6; i++) put_(BU(G.bm.town[0] + Math.cos(i * 1.05) * 23000), BU(G.bm.town[1] + Math.sin(i * 1.05) * 23000), 's13', 15);
    V.plots.forEach((p, i) => {
      if ((i === T.i && T.k !== 'tree') || i === T.big?.[0]) return; // 墓地不長樹
      if (use[i] === 0) {
        const c = H.ctr[i];
        put_(c[0], c[1], 'f' + (h01(i, 3) < 0.8 ? 1 : 0) + (i % 3), Math.min(200, c[2] * 1.6 + 40));
      } else if (use[i] === 4) {
        const e = H.slot[i];
        for (let u = 0; u < e.length; u += 2) put_(e[u], e[u + 1], 'e' + (h01(i, u) < 0.6 ? 0 : 2), 46);
      }
    });
    G.vt.forEach((t, i) => {
      if (t[5] >= 0 && use[t[5]]) return;
      i % 5 ? put_(t[1], t[0], 'f' + (t[2] === 'e1' ? 0 : 1) + (i % 3), 185) : put_(t[1], t[0], t[2], 56);
    });
    if (k > 1 && k < 5 && G.mill) put_(G.mill[0], G.mill[1], 's14', 40);
    if (k > 1 && G.dock) put_(G.dock[0], G.dock[1], k < 5 ? 's15' : 'p' + k, 60);
    G.boat.slice(0, [1, 2, 3, 4, 4, 3, 2, 3][k]).forEach(([x, y]) => put_(x, y, k < 2 ? 'b' + k : k < 5 ? 's20' : 'b' + k, k < 5 ? 50 : 70));
    dl.sort((x, y) => x[0] - y[0]);
    const W = P.wall,
      ring = W && (W.t || W.road) ? pathOf([bring(W.t === 4 && W.star.length ? W.star : W.ring)]) : null;
    G.vq = q;
    G.vj = J;
    G.vf = FT;
    G.vr = RW;
    return (G.vs_ = { T, rd: RW ? Roadway.best(c, H.Y[q]) : null, k, use, dl, P, ring, moat: P.moat ? pathOf([bring(P.moat)]) : null, ways: P.ways.map((z) => pathOf([bring(z)], false)), roads: P.roads.slice(0, P.rdn[0] + P.rdn[1]).map((z) => pathOf([bring(z)], false)), rail: P.rdn[0] });
  }
  const lotName = (i) => {
      const { P, T } = vst();
      return i === T.i ? Burg.YNAME[T.k] : i === T.big?.[0] ? '當家的大墓' : Burg.title(P, i);
    },
    lotRows = (i) => {
      const { P, T } = vst();
      if (i === T.i) return [['墓地', T.k === 'sky' ? '只有一座平台' : `看得到的有 ${T.g.length} 座`], ['為什麼在這裡', '在城外、離路近、地勢高一點，不佔種田的地']];
      if (i === T.big?.[0]) return [['大墓', '當家的人葬在這裡，離城遠一點']];
      const
        q = G.bm.plots[i],
        n = P.n[i],
        ha = q.a / 1e4,
        w = Burg.words(P);
      return [...(n ? [['房子', `${n} 間，每公頃約 ${Math.round((n * [5, 5, 5, 5, 5, 7, 90, 80][P.k]) / ha)} 人`]] : []), ...(P.st[i] && P.st[i] < 3 && w ? [['城防', w]] : [])];
    };
  const plotUse = (i) => [vst().use[i], lotName(i)];
  /** 一個縣這時候的城防和軍備：和 3D 地形的城牆讀同一串 */
  const ARMS = [['cbow', '疊弓'], ['line', '聽鼓聲走的步兵'], ['lamel', '鐵甲'], ['xbow', '弩'], ['treb', '人拉投石機'], ['cwt', '配重投石機'], ['gun', '火炮'], ['mlock', '火繩槍'], ['flint', '燧發槍'], ['rifle', '後裝步槍'], ['mgun', '機關槍'], ['tank', '坦克'], ['missl', '飛彈'], ['drone', '無人機']],
    fortRows = (c, y) => {
      const J = window.Live?.J;
      if (!J) return [];
      const [k0, f, own, cap, w] = J.guard(c, y).split('|'),
        k = +k0,
        z = (n) => w[Burg.WALL.indexOf(n)] === '1',
        t = Burg.kind({ k, f: +f, own: +own, cap: +cap, w }),
        l = [];
      if (k > 5 && (z('rammed') || z('brickw') || z('fortc'))) l.push('城牆拆了，改成環城路');
      else if (t) l.push(['', '壕溝和木柵', '夯土牆', '磚包的城牆', '稜堡'][t] + (k === 5 ? '，拆了一半' : ''));
      if ((z('moatw') && t > 1)) l.push('護城河');
      if (t > 1 && (z('bast') || t > 2)) l.push('馬面');
      if (z('barb') && t > 1 && t < 4 && k > 1) l.push('甕城');
      if (z('hollow') && t === 3) l.push('空心敵台');
      if (k > 4) for (const [q, n, o] of [['fortc', '砲台', k < 7], ['wire', '鐵絲網', k === 5], ['shelt', '防空洞', 1], ['samx', '防空飛彈', k > 5]]) if (o && z(q)) l.push(n);
      const a = ARMS.filter(([q]) => J.on(q, c, y)).slice(-3).reverse().map((q) => q[1]);
      const z9 = window.Shire?.on ? Shire.size(c, y) : null;
      return [...(z9 ? [['城有多大', Shire.words(z9).join('，')], ...(z9.nv ? [['城外', `走得到的地方有 ${z9.nv} 個村子，一村約 ${z9.vs} 人`]] : [])] : []), ['城防', l.join('、') || '沒有'], ['軍備', a.join('、') || '石頭、木棍和獵弓']];
    };
  /** 城牆、護城河、城門，畫在房子底下。單位是河谷的格子 */
  /** 墓地：每一座在哪裡和 3D 地形同一份，這裡只畫小小的樣子 */
  function tombs2(T, al, V2, U) {
    if (al < 0.02) return;
    const m = 8192 / BV.w,
      one = (x, y, k, s) => {
        const p = V2(BU(x), BU(y)),
          r = 1000 * m * U * s;
        if (p[0] < -40 || p[1] < -40 || p[0] > w + 40 || p[1] > h + 40) return;
        const u = Math.max(r, 0.55),
          box = (a, b, c, d, f) => ((X.fillStyle = f), X.fillRect(p[0] + a * u, p[1] + b * u, c * u, d * u)),
          oval = (a, b, c, d, f) => ((X.fillStyle = f), X.beginPath(), X.ellipse(p[0] + a * u, p[1] + b * u, Math.max(0.6, c * u), Math.max(0.5, d * u), 0, 0, 7), X.fill());
        if (k === 'mound' || k === 'big') {
          oval(0.8, 0.9, 3.6, 2.4, 'rgba(30,26,14,.4)');
          oval(0, 0, 3.4, 2.4, '#8d8450');
          oval(-0.7, -0.7, 2, 1.3, '#a9a064');
          box(-0.5, 1.5, 1, 1.5, '#d8cfb6');
        } else if (k === 'cairn') {
          oval(0.6, 0.7, 2.6, 1.8, 'rgba(30,26,14,.4)');
          oval(0, 0, 2.4, 1.7, '#a49c8c');
          oval(-0.4, -0.7, 1.3, 0.9, '#c3bcac');
        } else if (k === 'jar') {
          oval(0.4, 0.5, 1.5, 1.1, 'rgba(30,26,14,.4)');
          oval(0, 0, 1.3, 1.2, '#a5633a');
          oval(0, -0.5, 0.8, 0.4, '#d09a68');
        } else if (k === 'tower') {
          box(-5, -4, 13, 12, 'rgba(30,26,14,.35)');
          box(-6, -6, 12, 12, '#d9d0ba');
          box(-6, -6, 12, 4, '#8b5a44');
          for (let i = 0; i < 3; i++) box(-4.4 + i * 3.4, 0, 1.8, 3.6, '#7d7462');
        } else if (k === 'sky') {
          oval(1, 1, 7, 4.4, 'rgba(30,26,14,.35)');
          oval(0, 0, 6.6, 4.2, '#b9b09a');
          box(5, -6, 0.6, 7, '#6b4a2c');
          box(5.6, -6, 3.2, 1.8, '#b3402f');
          box(5.6, -3.6, 3.2, 1.8, '#3b7a9a');
        } else if (k === 'cliff') {
          box(-2.6, -0.2, 5.6, 1.7, 'rgba(30,26,14,.4)');
          oval(0, 0, 2.7, 1, '#7d5430');
          oval(0, -0.3, 2.1, 0.5, '#a87a4c');
        } else if (k === 'tree') oval(0, 0, 0.7, 0.5, '#efe7d0');
        else {
          box(-0.3, 0.3, 2, 1.1, 'rgba(30,26,14,.4)');
          box(-0.8, -1.4, 1.6, 2, k === 'stone' ? '#f4f1e8' : '#cfc8b6');
        }
      };
    X.globalAlpha = al;
    for (const t of T.g) one(t[0], t[1], T.k, t[4] / 100);
    if (T.big) one(T.big[1], T.big[2], 'big', 9);
  }
  function rampart(vs, al) {
    const { P, ring, moat } = vs,
      W = P.wall;
    if (!ring) return;
    X.lineJoin = 'miter';
    const line = (p, w, c, dash) => {
      X.strokeStyle = c;
      X.lineWidth = Math.max(w, 1.1 / (M.d * VS()));
      X.setLineDash(dash || []);
      X.stroke(p);
      X.setLineDash([]);
    };
    X.globalAlpha = al;
    if (W.road) {
      line(ring, 44, '#5b5e60');
      line(ring, 38, '#83878a');
      line(ring, 2.4, '#f0e8c4', [14, 12]);
    }
    if (moat && W.t) {
      if (W.t === 1) line(moat, 13, '#5d4a2e');
      else {
        line(moat, 34, '#7d6f4c');
        line(moat, 27, '#2f5f6c');
        line(moat, 18, '#4a8290');
      }
    }
    if (W.t) {
      const gap = W.gone ? [150, 95] : null;
      if (W.t === 1) {
        line(ring, 12, '#4a3520');
        line(ring, 8, '#a37d4c', [5, 3]);
      } else {
        const [a, b, c] = { 2: ['#5b3f20', '#a97b45', '#cfa56b'], 3: ['#33373a', '#777b7d', '#a9aca9'], 4: ['#4f3426', '#a5755a', '#8a9a58'] }[W.t],
          z = W.t === 4 ? 46 : 30;
        line(ring, z + 7, a, gap);
        line(ring, z, b, gap);
        line(ring, z * 0.5, c, gap);
        if (W.t === 3) line(ring, z + 5, 'rgba(24,26,28,.55)', gap || [5, 8]);
        if (W.t === 3) line(ring, z * 0.5, c, gap);
      }
      const box = (x, y, nx, ny, a, b, c, o = 0) => {
        X.save();
        X.translate(BU(x), BU(y));
        X.rotate(Math.atan2(ny, nx));
        X.fillStyle = '#2b2018';
        X.fillRect(-a - 2 + o, -b - 2, a * 2 + 4, b * 2 + 4);
        X.fillStyle = c;
        X.fillRect(-a + o, -b, a * 2, b * 2);
        X.restore();
      };
      const tc = [0, '#8a6a42', '#c0935a', '#8d9193', '#a5755a'][W.t];
      if (!W.gone) for (const [x, y, nx, ny, c] of W.tow) box(x, y, nx, ny, c ? 15 : 12, c ? 15 : 12, c && W.t === 3 ? '#7a3428' : tc, 5);
      for (const g of W.gates) {
        if (W.barb) {
          X.save();
          X.translate(BU(g[0]), BU(g[1]));
          X.rotate(Math.atan2(g[3], g[2]));
          X.strokeStyle = '#33291c';
          X.lineWidth = 19;
          X.beginPath();
          X.arc(16, 0, 40, -Math.PI / 2, Math.PI * 0.34);
          X.stroke();
          X.strokeStyle = tc;
          X.lineWidth = 13;
          X.stroke();
          X.restore();
        }
        box(g[0], g[1], g[2], g[3], 17, W.t === 1 ? 10 : 25, W.t === 1 ? '#8b7340' : '#7a3428');
        box(g[0], g[1], g[2], g[3], 18, W.t === 1 ? 5 : 7, '#1c1510');
        if (moat && W.t > 1) box(g[0] + (g[2] * (W.t === 4 ? 52e3 : 21e3)) / 1024, g[1] + (g[3] * (W.t === 4 ? 52e3 : 21e3)) / 1024, g[2], g[3], 22, 9, '#a98556');
      }
    }
    const PC = { fort: '#8f918c', wire: '#6a5a44', shelt: '#6f8248', sam: '#5f6a46' };
    for (const [k, x, y, nx, ny] of P.posts) {
      X.save();
      X.translate(BU(x), BU(y));
      X.rotate(Math.atan2(ny, nx));
      if (k === 'wire') {
        X.strokeStyle = PC.wire;
        X.lineWidth = 5;
        for (const o of [0, 16]) {
          X.setLineDash([7, 7]);
          X.beginPath();
          X.moveTo(o, -85);
          X.lineTo(o, 85);
          X.stroke();
        }
        X.setLineDash([]);
      } else {
        X.fillStyle = '#2b2a22';
        X.beginPath();
        X.arc(0, 0, k === 'fort' ? 44 : 20, 0, 7);
        X.fill();
        X.fillStyle = PC[k];
        X.beginPath();
        X.arc(0, 0, k === 'fort' ? 38 : 15, 0, 7);
        X.fill();
        if (k === 'fort') {
          X.fillStyle = '#4c5356';
          for (let i = 0; i < 3; i++) {
            X.beginPath();
            X.arc(Math.cos(i * 2.1) * 17, Math.sin(i * 2.1) * 17, 9, 0, 7);
            X.fill();
          }
        }
      }
      X.restore();
    }
    X.lineJoin = 'round';
  }
  /* ---------- 鄉里：每一縣的城和村子，照真的大小 ---------- */
  const spotOf = (c) => {
    const [x, y] = seatOf(c);
    return [M.x + x * M.a, M.y + y * M.d];
  };
  const townA = (s) => ss(2.66, 2.84, s) * (1 - ss(3.32, 3.42, s));
  /** 城的記號：古代的城在這個比例尺看不到，只能用記號；現代的大城市照真的面積畫 */
  function towns(al, S) {
    const s = cam.s - 2,
      a = al * townA(s) * (st.lens === 'word' ? 0.4 : 1);
    if (a < 0.02 || !M.flat || !Shire.on || !window.Live?.J) return;
    const k = ppm() * 1000,
      y = H.Y[S.q];
    X.save();
    for (let i = 0; i < H.site.length; i++) {
      const e = H.site[i],
        x = M.x + e[0] * M.a,
        y_ = M.y + e[1] * M.d;
      if (x < -60 || y_ < -60 || x > w + 60 || y_ > h + 60 || !known(i + 1)) continue;
      const z = Shire.size(i, y);
      if (!z) continue;
      X.globalAlpha = a;
      const r = Math.sqrt((z.ha * 1000) / Math.PI) / 1000 * k,
        lv = z.ha < 1 ? 0 : cl(Math.log2(z.ha / 60) / 6);
      if (z.k < 0 || !z.ha) {
        X.fillStyle = z.k < 0 ? '#6d5a3a' : '#5a3d22';
        X.strokeStyle = 'rgba(246,234,204,.85)';
        X.lineWidth = 1.2;
        X.beginPath();
        if (z.k < 0) X.moveTo(x, y_ - 3.4), X.lineTo(x + 3.2, y_ + 2.4), X.lineTo(x - 3.2, y_ + 2.4), X.closePath();
        else X.arc(x, y_, 1.9, 0, TAU);
        X.stroke();
        X.fill();
        continue;
      }
      if (r > 1.6 && z.k > 4) {
        // 看得到面積了：邊緣不齊的一片
        X.fillStyle = z.k > 6 ? 'rgba(226,234,222,.96)' : 'rgba(176,170,160,.95)';
        X.strokeStyle = 'rgba(52,48,44,.75)';
        X.lineWidth = 1;
        X.beginPath();
        const nq = 13,
          qp = (j) => {
            const t = (j / nq) * TAU,
              q = r * (0.74 + 0.52 * h01(i, j % nq));
            return [x + Math.cos(t) * q, y_ + Math.sin(t) * q];
          };
        for (let j = 0; j <= nq; j++) {
          const p = qp(j),
            n = qp(j + 1);
          j ? X.quadraticCurveTo(p[0], p[1], (p[0] + n[0]) / 2, (p[1] + n[1]) / 2) : X.moveTo((p[0] + n[0]) / 2, (p[1] + n[1]) / 2);
        }
        X.closePath();
        X.fill();
        X.stroke();
      }
      const d = r > 2.6 && z.k > 4 ? 1 : z.k > 4 ? 2 + lv * 1.6 : 2 + lv * 2.4;
      X.fillStyle = '#2c1d10';
      X.strokeStyle = 'rgba(248,238,210,.95)';
      X.lineWidth = 1.5;
      X.beginPath();
      X.rect(x - d, y_ - d, d * 2, d * 2);
      X.stroke();
      X.fill();
      if (z.cap) {
        X.strokeStyle = '#e9bd3c';
        X.lineWidth = 1.6;
        X.strokeRect(x - d - 3, y_ - d - 3, d * 2 + 6, d * 2 + 6);
      } else if (z.k < 5 && z.ha) {
        X.fillStyle = '#e8d5a4';
        X.fillRect(x - d / 2.6, y_ - d / 2.6, (d / 2.6) * 2, (d / 2.6) * 2);
      }
    }
    X.restore();
  }
  /* 每一格走起來多費力（hard.webp，3.7 公里一格，tools/way.py 算的）：一縣裡的鄉路照它找最省力的走法 */
  const HD = { W: 2580, H: 2070, x: (u) => (u / 32768 * 360 - 246) / 86 * 2580 - 0.5, y: (v) => (v / 16384 * 180 - 33) / 69 * 2070 - 0.5, u: (x) => (((x + 0.5) / 2580) * 86 + 246) / 360 * 32768, v: (y) => (((y + 0.5) / 2070) * 69 + 33) / 180 * 16384 };
  function hardAt(x0, y0, n, m) {
    const c = (HD.c ??= Object.assign(document.createElement('canvas'), { width: 2580, height: 2070 })),
      x = (HD.g ??= c.getContext('2d', { willReadFrequently: true }));
    if (!HD.ok) x.drawImage(HD.im, 0, 0), HD.im.close?.(), (HD.ok = 1);
    const d = x.getImageData(x0, y0, n, m).data,
      F = new Float32Array(n * m);
    for (let i = 0; i < F.length; i++) F[i] = d[i * 4] > 226 ? 40 : 2 ** (d[i * 4] / 36);
    return F;
  }
  /** 一縣裡的市鎮：位置固定，挑平地和谷地；人多了才一個一個出現。每一個都沿著最省力的路接到縣城，先順著谷走，碰到大路就併進去 */
  const mcache = new Map();
  function martsOf(c) {
    let o = mcache.get(c);
    if (o) return o;
    const p = G.prov[c].p,
      r = G.prov[c].r.flat(),
      [sx, sy] = H.site[c],
      L = [[sx, sy, null]];
    let x0 = 1e9,
      x1 = -1e9,
      y0 = 1e9,
      y1 = -1e9;
    for (let i = 0; i < r.length; i += 2) (x0 = Math.min(x0, r[i])), (x1 = Math.max(x1, r[i])), (y0 = Math.min(y0, r[i + 1])), (y1 = Math.max(y1, r[i + 1]));
    const bx = cl(Math.floor(HD.x(x0)) - 3, 0, HD.W - 9),
      by = cl(Math.floor(HD.y(y0)) - 3, 0, HD.H - 9),
      n = cl(Math.ceil(HD.x(x1)) + 3, 9, HD.W) - bx,
      m = cl(Math.ceil(HD.y(y1)) + 3, 9, HD.H) - by,
      F = hardAt(bx, by, n, m),
      at = (u, v) => cl(Math.round(HD.y(v)) - by, 0, m - 1) * n + cl(Math.round(HD.x(u)) - bx, 0, n - 1);
    // 大路已經在的地方好走：鄉路會併過去
    const big = new Uint8Array(n * m);
    WAY.P.forEach((e) => {
      if (e[0] !== c && e[1] !== c) return;
      for (let i = 2; i + 3 < e.length; i += 2) {
        const k = Math.ceil(Math.hypot(e[i + 2] - e[i], e[i + 3] - e[i + 1]) / 1.4) || 1;
        for (let j = 0; j <= k; j++) {
          const u = HD.x(lerp(e[i], e[i + 2], j / k)) - bx,
            v = HD.y(lerp(e[i + 1], e[i + 3], j / k)) - by;
          if (u >= 0 && v >= 0 && u < n - 0.5 && v < m - 0.5) big[Math.round(v) * n + Math.round(u)] = 1;
        }
      }
    });
    const kx = 3.706 * Math.cos(((57 - ((by + m / 2) / 2070) * 69) * Math.PI) / 180),
      D_ = new Float32Array(n * m).fill(1e9),
      pr = new Int32Array(n * m).fill(-1),
      s0 = at(sx, sy),
      Q_ = [[0, s0]],
      up = (i) => {
        const v = Q_[i];
        while (i) {
          const q = (i - 1) >> 1;
          if (Q_[q][0] <= v[0]) break;
          Q_[i] = Q_[q];
          i = q;
        }
        Q_[i] = v;
      },
      pop = () => {
        const t = Q_[0],
          v = Q_.pop();
        if (Q_.length) {
          let i = 0;
          for (;;) {
            let q = 2 * i + 1;
            if (q >= Q_.length) break;
            if (q + 1 < Q_.length && Q_[q + 1][0] < Q_[q][0]) q++;
            if (Q_[q][0] >= v[0]) break;
            Q_[i] = Q_[q];
            i = q;
          }
          Q_[i] = v;
        }
        return t;
      };
    D_[s0] = 0;
    while (Q_.length) {
      const [d, i] = pop();
      if (d > D_[i]) continue;
      const x = i % n,
        y = (i / n) | 0;
      for (let a = -1; a < 2; a++)
        for (let b = -1; b < 2; b++) {
          const X_ = x + a,
            Y_ = y + b;
          if ((!a && !b) || X_ < 0 || Y_ < 0 || X_ >= n || Y_ >= m) continue;
          const j = Y_ * n + X_,
            z = d + Math.hypot(a * kx, b * 3.7) * (big[i] && big[j] ? 0.45 * Math.min(F[j], 3) : F[j] * (0.85 + 0.3 * h01(bx + X_, by + Y_)));
          if (z < D_[j]) (D_[j] = z), (pr[j] = i), Q_.push([z, j]), up(Q_.length - 1);
        }
    }
    X.setTransform(1, 0, 0, 1, 0, 0);
    const C = [];
    for (let i = 0; i < 1100 && C.length < 460; i++) {
      let x = x0 + h01(c + 3, i) * (x1 - x0),
        y = y0 + h01(c + 7, i + 500) * (y1 - y0);
      if (!X.isPointInPath(p, x, y, 'evenodd')) continue;
      // 往旁邊兩格找最平的地方
      const q = at(x, y),
        qx = q % n,
        qy = (q / n) | 0;
      let bf = F[q] * 1.02,
        bi = -1;
      for (let a = -2; a < 3; a++) for (let b = -2; b < 3; b++) if (qx + a >= 0 && qx + a < n && qy + b >= 0 && qy + b < m && F[(qy + b) * n + qx + a] < bf) (bf = F[(qy + b) * n + qx + a]), (bi = (qy + b) * n + qx + a);
      if (bi >= 0) {
        const u = HD.u((bi % n) + bx + h01(i, c) * 0.6 - 0.3),
          v = HD.v(((bi / n) | 0) + by + h01(c, i) * 0.6 - 0.3);
        if (X.isPointInPath(p, u, v, 'evenodd')) (x = u), (y = v);
      }
      if (bf < 30) C.push([x, y, bf]);
    }
    const done = new Set([s0]);
    while (L.length < 72 && C.length) {
      let b = -1,
        w9 = -1;
      for (let i = 0; i < C.length; i++) {
        let d = 1e9;
        for (const q of L) d = Math.min(d, Math.hypot(C[i][0] - q[0], C[i][1] - q[1]));
        d *= 0.7 + h01(i, c) * 0.6;
        const e = d / (1 + Math.hypot(C[i][0] - sx, C[i][1] - sy) / 260) / Math.sqrt(C[i][2]);
        if (e > w9) (w9 = e), (b = i);
      }
      const [x, y] = C.splice(b, 1)[0],
        P = [[x, y]];
      let k = at(x, y);
      while (pr[k] >= 0 && !done.has(k)) {
        done.add(k);
        k = pr[k];
        P.push([HD.u((k % n) + bx), HD.v(((k / n) | 0) + by)]);
      }
      if (P.length > 3) {
        const q = P.map((v) => v.slice());
        for (let i = 1; i < P.length - 1; i++) for (const z of [0, 1]) P[i][z] = (q[i - 1][z] + 2 * q[i][z] + q[i + 1][z]) / 4;
      }
      L.push([x, y, P.flat()]);
    }
    if (mcache.size > 80) mcache.clear();
    mcache.set(c, L);
    return L;
  }
  function marts(al, S) {
    const s = cam.s - 2,
      a = al * ss(2.98, 3.08, s) * (1 - ss(3.52, 3.62, s)) * (st.lens === 'word' || st.lens === 'alarm' ? 0.35 : 0.9);
    if (a < 0.02 || !M.flat || !Shire.on || !window.Live?.J) return;
    const y = H.Y[S.q],
      T_ = M.d * 16;
    X.save();
    for (let c = 0; c < H.site.length; c++) {
      const e = H.site[c],
        x = M.x + e[0] * M.a,
        y_ = M.y + e[1] * M.d,
        R = (e[2] / 16) * T_ * 3 + 200;
      if (x < -R || y_ < -R || x > w + R || y_ > h + R || !known(c + 1)) continue;
      const z = Shire.size(c, y);
      if (!z || z.k < 1) continue;
      const n = Math.min(71, Math.round((z.pop * (1 - [0, 0.015, 0.05, 0.11, 0.15, 0.33, 0.6, 0.64][z.k])) / (z.vs * (z.k < 3 ? 40 : 18)))),
        L = martsOf(c),
        P = (q) => [M.x + q[0] * M.a, M.y + q[1] * M.d];
      X.lineCap = 'round';
      for (const [lw, col] of z.k < 5 ? [[1.5, 'rgba(84,62,34,.62)']] : [[2.6, 'rgba(60,60,58,.55)'], [1.3, 'rgba(214,212,202,.9)']]) {
        X.globalAlpha = a;
        X.strokeStyle = col;
        X.lineWidth = lw;
        if (z.k < 5) X.setLineDash([5, 3.5]);
        X.beginPath();
        for (let i = 1; i <= n && i < L.length; i++) if (L[i][2]?.length > 3) Roadway.line(X, M, [0, 0, ...L[i][2]]);
        X.stroke();
        X.setLineDash([]);
      }
      for (let i = 1; i <= n && i < L.length; i++) {
        const p = P(L[i]);
        if (c === shc && s > 3.3 && Math.abs(p[0] - x) < 9500 * ppm() && Math.abs(p[1] - y_) < 6500 * ppm()) continue; // 那一片已經照真的樣子畫了
        if (p[0] < -9 || p[1] < -9 || p[0] > w + 9 || p[1] > h + 9) continue;
        X.globalAlpha = a;
        X.fillStyle = z.k > 4 ? '#6b665e' : '#5a3d22';
        X.strokeStyle = 'rgba(246,234,204,.9)';
        X.lineWidth = 1.2;
        X.beginPath();
        X.arc(p[0], p[1], i < 8 ? 2.6 : 2, 0, TAU);
        X.stroke();
        X.fill();
      }
    }
    X.restore();
  }
  /** 先把這一縣和周圍的高低鋪在最底下，國界和路畫在上面 */
  function shire0(al) {
    if (!Shire.on || !window.Live?.J || !M.flat) return;
    if (shc < 0 || anim) shc = nearC(); // 飛的時候一路重新認
    if (shc < 0 || !known(shc + 1)) return;
    const e = Shire.ent(shc, H.Y[Q()]),
      s = cam.s - 2,
      a = al * ss(3.17, 3.29, s) * (1 - ss(3.62, 3.68, s) * (shc === D.vp - 1 ? 1 : 0)),
      o = spotOf(shc);
    // 一格畫面分一半的時間來做；慢的電腦一次多做一點，才不會等太久
    const n_ = performance.now(),
      b_ = cl((n_ - (G.sht || n_)) * 0.5, anim ? 6 : 9, 90);
    G.sht = n_;
    if (Shire.work(e, b_)) dirty = true;
    if (a > 0.02) Shire.under({ e, X, m: ppm(), x: o[0], y: o[1], w, h, al: a, dpr });
  }
  /** 鏡頭所在的那一縣：地形、城、市鎮、村子、田，和 3D 同一份 */
  function shire(al) {
    if (!Shire.on || !window.Live?.J || !M.flat) return;
    if (shc < 0 || anim) shc = nearC(); // 飛的時候一路重新認
    const s = cam.s - 2,
      c = shc,
      vp = c === D.vp - 1,
      y = H.Y[Q()],
      a = al * ss(3.28, 3.4, s);
    if (c < 0 || !known(c + 1)) return;
    const e = Shire.ent(c, y),
      m = ppm(),
      o = spotOf(c);
    if (e.bad) {
      if (s > 3.4) text('這座島太小，手上的高程資料看不到它，沒辦法畫得更細', w / 2, h / 2, 16, { c: '#fdf4dc', hc: 'rgba(28,20,12,.8)' });
      return;
    }
    if (!e.base) {
      if (s > 3.4) text('正在量這一縣的山和河', w / 2, h * 0.42, 17, { c: '#fdf4dc', hc: 'rgba(28,20,12,.8)' });
      return;
    }
    const cr = Shire.draw({ e, X, m, x: o[0], y: o[1], w, h, al: a, dpr, cut: vp ? ss(3.52, 3.62, s) : 0, vk: BV.w / 1000 });
    X.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (!e.P) return;
    if (!vp && cr > 0.02) {
      const P = e.P,
        W = P.wall,
        vs = (P.vs ||= { P, k: P.k, T: e.tomb, ring: W && (W.t || W.road) ? pathOf([bring(W.t === 4 && W.star.length ? W.star : W.ring)]) : null, moat: P.moat ? pathOf([bring(P.moat)]) : null });
      AN = seatOf(c);
      setV();
      X.lineCap = X.lineJoin = 'round';
      rampart(vs, cr);
      setS();
      tombs2(e.tomb, cr * ss(0.2, 0.35, m), V2, M.d * VS());
      AN = null;
    }
    if (st.sel?.k === 'l' && st.sel.c === c && e.P.sh[st.sel.id]) {
      X.save();
      X.setTransform(m * dpr, 0, 0, m * dpr, o[0] * dpr, o[1] * dpr);
      X.globalAlpha = a;
      for (const [lw, col] of [[5, INK], [2.6, '#fff3d0']]) (X.lineWidth = lw / m), (X.strokeStyle = col), X.stroke(e.P.sh[st.sel.id]);
      X.restore();
    }
    // 名字：城、市鎮，靠近一點才是村子
    const la = a * ss(3.34, 3.46, s),
      sg = script(c, YR()).st,
      z = Shire.size(c, y);
    if (la < 0.02) return;
    const t0_ = [o[0] + (e.M.town[0] / 1000) * m, o[1] + (e.M.town[1] / 1000) * m],
      R = Math.sqrt((z.ha * 1000) / Math.PI) * m;
    if (!vp || cr < 0.5) say('Sh' + c, t0_[0], t0_[1] - Math.min(R, 90) - 16, 90, 24, la * (1 - ss(1.2, 2, m)), () => tag(cs(c, Q()), t0_[0], t0_[1] - Math.min(R, 90) - 14, 21, sg, { c: '#fdf4dc' }));
    for (const [i, mt] of e.P.vil) {
      const q = e.M.plots[i].c,
        x = o[0] + (q[0] / 1000) * m,
        v = o[1] + (q[1] / 1000) * m;
      if (x < -30 || v < -30 || x > w + 30 || v > h + 30) continue;
      const b = la * (mt ? 1 : ss(0.05, 0.075, m));
      say('Sv' + i, x, v + 11 + 45 * m, mt ? 60 : 44, 15, b, () => text(Shire.vname(e, e.M.plots[i].v, mt), x, v + 11 + 45 * m, mt ? 16 : 13.5, { c: '#fdf2d3', hc: 'rgba(34,24,12,.86)', halo: 3 }));
    }
    if (!vp) for (const h_ of e.M.homes) {
      const p = e.T.place[h_.n],
        x = o[0] + (h_.x / 1000) * m,
        v = o[1] + (h_.y / 1000) * m;
      if (p && x > -30 && v > -30 && x < w + 30 && v < h + 30) say('Sh_' + h_.n, x, v + 12, 60, 16, la * ss(0.04, 0.06, m), () => text(p.name, x, v + 12, 14.5, { c: '#fdf2d3', hc: 'rgba(34,24,12,.86)', halo: 3 }));
    }
  }
  function valley(al) {
    const V = D.valley,
      s = cam.s - 2,
      z = ez,
      day = st.mode === 'day',
      [lo, hi] = day ? band(ez.t) : [0, 0],
      U = M.d * VS(),
      k = (U * 8192) / 900,
      vs_ = vst(),
      vk = vs_.k,
      g = (a) => ss(3.5 + (a - 3.25) * 0.25, 3.6 + (a - 3.25) * 0.25, s);
    X.save();
    X.lineCap = 'round';
    X.lineJoin = 'round';
    setV();
    const vw = (n) => n / U,
      pa = g(3.42) * al;
    if (pa > 0.01) {
      const q = Math.max(z.land * 0.9, z.people * 0.85, z.realm * 0.55, 0.7);
      V.plots.forEach((p, i) => {
        const u = vs_.use[i];
        if (!u && z.realm < 0.5) return;
        const d = depth(p),
          f = d < lo ? 0 : d < hi ? 0.35 : 1,
          r = Math.hypot(p.x[0] - 4096, p.x[1] - 4096) / 4096;
        if (!f) return;
        const a = al * g(3.34 + r * 0.2, 0.2) * q * f;
        X.globalAlpha = a;
        X.fillStyle = z.realm > 0.5 ? (p.sd ? RC[1] : '#b99a52') : u === 5 ? (vs_.P.st[i] < 3 ? VG[vk] : '#9c9a5e') : PT[u][0];
        X.fill(G.plot[i], 'evenodd');
        if (z.realm < 0.5 && (u < 5 || vk < 5)) {
          const m = X.createPattern(field(u), 'repeat');
          m.setTransform(new DOMMatrix().rotate(G.pa[i] * 57.2958).scale(1.45));
          X.fillStyle = m;
          X.fill(G.plot[i], 'evenodd');
        }
        if (u === 5 && vk > 0 && vs_.P.st[i] < 3) {
          X.save();
          X.clip(G.plot[i], 'evenodd');
          X.strokeStyle = vk < 5 ? 'rgba(206,188,146,.75)' : vk < 7 ? 'rgba(92,94,96,.8)' : 'rgba(228,238,230,.8)';
          X.lineWidth = vk < 5 ? 22 : 30;
          X.globalAlpha = a;
          X.stroke(G.plot[i]);
          X.restore();
        }
      });
      X.globalAlpha = al * 0.42 * g(3.56);
      X.strokeStyle = '#2f3224';
      X.lineWidth = vw(0.8);
      X.stroke(G.pl);
    }
    const bw = Math.max(8192 * V.bw, vw(1.7)),
      ra = g(3.25, 0.3) * al;
    X.globalAlpha = ra;
    X.strokeStyle = vk > 4 ? '#a7a496' : '#b3a780';
    X.lineWidth = bw * 2.5;
    X.stroke(G.vriv);
    X.strokeStyle = '#274a55';
    X.lineWidth = bw * 2.15;
    X.stroke(G.vriv);
    X.strokeStyle = '#3a6a78';
    X.lineWidth = bw * 1.8;
    X.stroke(G.vriv);
    X.globalAlpha = ra * g(3.6);
    X.strokeStyle = 'rgba(206,222,214,.28)';
    X.lineWidth = bw * 0.14;
    X.setLineDash([420, 260]);
    X.lineDashOffset = reduce ? 0 : -(t0 / 14) % 680;
    X.stroke(G.vriv);
    X.setLineDash([]);
    const rd = g(3.5) * al;
    if (vk > 0 && rd > 0.01) {
      let W_ = [0, 16, 22, 28, 30, 34, 44, 40][vk],
        C_ = [
          0,
          ['#6d5738', '#a58e62'],
          ['#5e4a2c', '#b8a070'],
          ['#54432a', '#cbb585'],
          ['#4e4230', '#c4b89a'],
          ['#3b3631', '#a39b8c'],
          ['#2c2e30', '#6e7174'],
          ['#5d7a76', '#e3efe9'],
        ][vk];
      // 路是什麼路、壞了沒有，照道路規則：土路、夯土大道、石板、柏油；壞了的那一段長草
      const RD = vs_.rd,
        bad = RD && RD.k > 1 && RD.st < 2;
      if (RD && vk < 6) {
        const o = { 0: null, 1: [8, '#6d5738', '#9c875c'], 2: [15, '#5e4a2c', '#b8a070'], 3: [RD.z ? 34 : 26, '#54432a', RD.z ? '#d8b878' : '#cbb07c'], 4: [22, '#57524a', '#c9c5b8'], 5: [26, '#4e4a40', '#bdb6a2'], 6: [26, '#2c2e30', '#777a7c'], 7: [44, '#2c2e30', '#6e7174'] }[RD.k];
        if (o) (W_ = o[0]), (C_ = [o[1], o[2]]);
      }
      // 鄉路和村子的小路：順著平地走，和城外那一片、3D 是同一份
      const tk = window.Shire?.on ? Shire.ents.get(D.vp - 1)?.P : null;
      if (tk?.trk) {
        tk.vtk ||= [...tk.trk.map((z) => [pathOf([bring(z)], false), 1]), ...tk.lanes.map((z) => [pathOf([bring(z)], false), 0])];
        for (const [r, big] of tk.vtk)
          for (const [lw, c, l] of [[1.55, C_[0], 1.5], [1, C_[1], 0.9]]) {
            X.globalAlpha = rd * 0.85;
            X.strokeStyle = c;
            X.lineWidth = Math.max(W_ * lw * (big ? 0.62 : 0.36), vw(l));
            X.stroke(r);
          }
        X.globalAlpha = 1;
      }
      for (const [ri, r] of vs_.roads.entries()) {
        X.globalAlpha = rd * (bad ? 0.62 : 1);
        if (bad) X.setLineDash([70, 46]);
        X.strokeStyle = C_[0];
        X.lineWidth = Math.max(W_ * 1.45, vw(1.8));
        X.stroke(r);
        X.strokeStyle = C_[1];
        X.lineWidth = Math.max(W_, vw(1));
        X.stroke(r);
        X.setLineDash([]);
        if (vk === 6) {
          X.strokeStyle = '#e9dfb8';
          X.lineWidth = 4;
          X.setLineDash([26, 26]);
          X.stroke(r);
          X.setLineDash([]);
        }
        if (vk === 5 && ri < vs_.rail) {
          X.save();
          X.translate(0, 74);
          X.strokeStyle = '#4a3a2c';
          X.lineWidth = 34;
          X.setLineDash([7, 15]);
          X.stroke(r);
          X.setLineDash([]);
          X.strokeStyle = '#aab0b2';
          X.lineWidth = 17;
          X.stroke(r);
          X.strokeStyle = '#6a6258';
          X.lineWidth = 10;
          X.stroke(r);
          X.restore();
        }
      }
      if (vk > 1) {
        X.lineCap = 'butt';
        X.strokeStyle = vk < 4 ? '#4c3018' : '#4c4a44';
        X.lineWidth = Math.max(W_ * 1.9, vw(3));
        X.stroke(G.bridge);
        X.strokeStyle = [0, 0, '#a8814f', '#b98d58', '#b4ac98', '#8d5a46', '#b9bdbd', '#eef4ef'][vk];
        X.lineWidth = Math.max(W_ * 1.3, vw(2));
        X.stroke(G.bridge);
        X.lineCap = 'round';
      }
    }
    if (rd > 0.01) {
      X.globalAlpha = rd;
      for (const p of vs_.ways) {
        X.strokeStyle = vk < 5 ? '#d8c294' : '#9da1a0';
        X.lineWidth = Math.max(26, vw(1));
        X.stroke(p);
      }
      rampart(vs_, rd);
    }
    setS();
    tombs2(vs_.T, g(3.55, 0.2) * al, V2, U);
    for (const t of vs_.dl) {
      const p = V2(t[1], t[0]),
        r = t[3] * U;
      if (p[0] < -r * 1.4 || p[1] < -r * 1.4 || p[0] > w + r * 1.4 || p[1] > h + r * 1.6 || r < 1.1) continue;
      const tr_ = t[2][0] === 'e' || t[2][0] === 'f',
        gr = tr_ ? g(3.36 + (Math.hypot(t[1] - 4096, t[0] - 4096) / 4096) * 0.2, 0.2) : g(3.55, 0.2);
      if (gr < 0.03) continue;
      X.globalAlpha = al * Math.min(1, gr * 1.6) * ss(1.1, 2.4, r);
      fit(t[2], p[0], p[1], r * lerp(0.7, 1, gr));
    }
    const la = g(3.72, 0.2) * al;
    if (z.lev > 0.01) {
      const n = Math.max(2, Math.ceil((V.levee.length / 2) * z.lev)),
        p = pathOf([V.levee.slice(0, n * 2)], false);
      setV();
      X.globalAlpha = al * g(3.5);
      X.strokeStyle = '#fff3d6';
      X.lineWidth = vw(8);
      X.lineCap = 'butt';
      X.stroke(p);
      X.strokeStyle = CIN;
      X.lineWidth = vw(4.4);
      X.setLineDash([vw(13), vw(7)]);
      X.stroke(p);
      X.setLineDash([]);
      setS();
      const i = ((V.levee.length * 0.36) | 0) * 2,
        q = V2(V.levee[i], V.levee[i + 1]);
      X.globalAlpha = la * ss(0.5, 0.9, z.lev);
      text('擬築堤線', q[0] - 50, q[1] + 6, 15, { c: '#8a2412' });
    }
    if (st.sel?.k === 'v') {
      setV();
      X.globalAlpha = al;
      X.strokeStyle = INK;
      X.lineWidth = vw(5);
      X.stroke(G.plot[st.sel.id]);
      X.strokeStyle = '#fff3d0';
      X.lineWidth = vw(2.6);
      X.stroke(G.plot[st.sel.id]);
      setS();
    }
    X.globalAlpha = la;
    const a = V2(...V.va),
      b = V2(...V.vb),
      i = Math.floor((V.river.length / 4) * 0.55) * 2,
      r = V2(V.river[i], V.river[i + 1]),
      vn = { c: '#f4ead0', hc: 'rgba(28,20,12,.8)' };
    if (vk > 0) {
      const sg = script(D.vp - 1, YR()).st;
      ((t) => tag('上渡', t[0], t[1] - 40 * U, 20, sg))(vs_.P.town.length ? V2(BU(G.bm.town[0]), BU(G.bm.town[1])) : [a[0] - 2, a[1] - 330 * U]);
      tag('下渡', b[0], b[1] - 300 * U, 20, sg);
    }
    text('漢水', r[0] + 4, r[1], 16, { c: '#e6f2ea', hc: 'rgba(24,60,74,.9)' });
    X.restore();
  }

  /* ---------- 每一格畫面 ---------- */
  let last = 0,
    wh = null,
    vel = null;
  function frame(now) {
    requestAnimationFrame(frame);
    if (!vis || !D) return;
    const dt = Math.min(50, now - (last || now));
    last = now;
    const e = (k) => 1 - Math.exp(-dt / k);
    if (anim) {
      const t = cl((now - anim.t) / anim.d),
        m = t * t * t * (t * (6 * t - 15) + 10),
        f = anim.even ? lerp(t, m, 0.45) : m,
        [x, y, W] = anim.P.at(anim.T(f));
      cam.u = x / KX;
      cam.v = y * 2;
      cam.s = sOf(w / W);
      cam.ox = anim.o[0] * (1 - f);
      cam.oy = anim.o[1] * (1 - f);
      dirty = true;
      if (t >= 1) {
        const n = anim.next;
        anim = null;
        shc = -1; // 到了才算數：電腦慢的時候，上一格畫面可能還在半路上的縣
        n?.();
      }
      syncScale();
    }
    if (wh) {
      const d = wh.z * e(70);
      wh.z -= d;
      zoomBy(d, wh.x, wh.y);
      if (wh && Math.abs(wh.z) < 0.002) wh = null;
    }
    if (vel) {
      pan(vel[0] * dt, vel[1] * dt);
      const k = Math.exp(-dt / 260);
      vel[0] *= k;
      vel[1] *= k;
      if (Math.hypot(...vel) < 0.012) vel = null;
    }
    if (st.play && st.mode === 'day') {
      st.t += (dt / 1000) * 2.4;
      if (st.t >= 30) {
        st.t = 30;
        st.play = false;
      }
      dirty = true;
      syncTime();
    } else if (st.play) {
      const q0 = Q();
      st.p = Math.min(100, st.p + (dt / 1000) * RATE * st.speed);
      if (st.p >= 100) st.play = false;
      if (Q() !== q0) {
        dirty = true;
        if (st.stop) {
          const e = EV().find((e) => e[0] > H.Y[q0] && e[0] <= YR());
          if (e) {
            st.play = false;
            st.p = Q();
          }
        }
        syncTime();
      }
      drawHist();
    }
    orbitEase(dt);
    const go_ = (k, v, tau) => {
      const d = v - ez[k];
      if (Math.abs(d) < 0.002) ez[k] = v;
      else {
        ez[k] = reduce ? v : ez[k] + d * e(tau);
        busy = 1;
      }
    };
    busy = 0;
    for (const k in LENS) go_(k, st.lens === k ? 1 : 0, 130);
    go_('role', st.role ? 1 : 0, 170);
    go_('lev', st.levee ? 1 : 0, 330);
    go_('t', st.t, 110);
    go_('ev', heard(st.t) && st.mode === 'day' ? 1 : 0, 200);
    rate = reduce ? 1 : e(110);
    if (busy) dirty = true;
    const amb =
      !reduce && ((['trade', 'alarm', 'water'].includes(st.lens) && st.mode === 'day') || st.lens === 'trade' || cam.s > 5.5) && now - t0 > 32;
    if (!dirty && !amb) return;
    t0 = now;
    dirty = false;
    busy = 0;
    paint(now);
    if (busy) dirty = true;
  }
  function paint(now) {
    M = tf();
    setS();
    X.clearRect(0, 0, w, h);
    B_ = [];
    const s = cam.s - 2,
      z = ez,
      ph = (now / 1500) % 1,
      [lo, hi] = band(ez.t),
      far = 1 - ss(2.35, 3.0, s),
      ga = ss(1.5, 4, M.R);
    const pap = M.flat || M.k < 0.5 ? (1 - ss(2.36, 2.78, s)) * ss(1.5, 1.95, s) : 0,
      sil =
        (z.realm * 0.1 * far + z.water * 0.42 + z.people * 0.72 + z.trade * 0.4 + z.alarm * 0.76 + z.tech * 0.62 + z.word * 0.66) *
        (1 - ss(3.3, 3.9, s) * 0.55) *
        lerp(1, 0.8, M.k);
    if (draw3 && G.lq !== Q() && M.k > 0.02) {
      G.lq = Q();
      draw3.tex('night', lights());
    }
    if (draw3)
      draw3(
        ga < 0.01
          ? null
          : {
              uRes: [gc.width, gc.height],
              uC: [M.PC[0] * dpr, M.PC[1] * dpr],
              uCam: [cam.u, cam.v, M.W * dpr, KX],
              uV: (() => {
                AN = null;
                const [a, b] = V2(0, 0);
                return [a * dpr, b * dpr, 8192 * VS() * M.d * dpr];
              })(),
              uF: D.F,
              uMic: ss(2.45, 3.1, s) * (M.flat ? 1 : 0),
              uCl: (1 - ss(1.1, 1.75, s)) * (1 - z.alarm * 0.5),
              uDay: ez.t,
              uPaper: pap,
              uGrade: ss(1.5, 2.2, s),
              uLof: Math.max(0, Math.log2(10800 / (M.W * dpr))),
              uKap: M.k,
              uCp: M.cp,
              uR: M.R * dpr,
              uGa: ga,
              uSun: M.sun,
              uMoon: moonPos(),
              uSil: sil,
              uRole: z.role * (1 - ss(3.2, 3.5, s)),
              uPap: 1 - ss(2.6, 3.4, s) * 0.55,
              uCon: z.land * ss(2.3, 2.9, s) * 0.8 * (M.flat ? 1 : 0),
              uVm: shc === D.vp - 1 ? ss(3.36, 3.5, s) : 0,
              uVe: ss(3.62, 3.72, s),
              uLo: st.mode !== 'day' || lo < 0.08 ? -1 : lo,
              uHi: st.mode !== 'day' || hi < 0.08 ? 0 : hi,
              uLev: z.lev,
              uLod: Math.max(0, Math.log2(4096 / (M.W * dpr))),
              uDpr: dpr,
            },
      );
    TB = null;
    space(ph);
    const la = ss(12, 60, M.R);
    if (la > 0.01) land(la, ph);
    window.Live?.draw(X, cam.s);
    const day = $('#stamp'),
      b = band(st.t),
      q =
        st.mode === 'year'
          ? Q() > H.now
            ? ['推演', 'fut']
            : Q() === H.now
              ? ['現在', 'now']
              : ['歷史，唯讀', 'past']
          : st.t < NOW - 0.01
            ? ['歷史，唯讀', 'past']
            : st.t > NOW + 0.01
              ? ['預測，水位 ±' + (b[1] - b[0] > 0.02 ? (b[1] - level(st.t)).toFixed(1) : '0') + ' 公尺', 'fut']
              : ['現在', 'now'],
      tx = q[0];
    if (day.textContent !== tx) {
      day.className = 'chip ' + q[1];
      day.textContent = tx;
    }
  }

  /* ---------- 操作 ---------- */
  function size() {
    const r = wrap.getBoundingClientRect();
    w = r.width;
    h = r.height;
    dpr = Math.min(2, devicePixelRatio || 1);
    for (const c of [gc, oc]) {
      c.width = Math.round(w * dpr);
      c.height = Math.round(h * dpr);
    }
    dirty = true;
  }
  function clampCam() {
    cam.s = cl(cam.s, smin(), SMAX);
    cam.u = ((cam.u % 1) + 1) % 1;
    cam.ox = cl(cam.ox, -1900, 1900);
    cam.oy = cl(cam.oy, -1700, 1700);
    const m = lerp(0.1, 0.04, ss(3.4, 4, cam.s));
    cam.v = cl(cam.v, m, 1 - m);
    // 越靠近，越往這一縣的城和它周圍那一片靠攏；大地圖到鄉里中間差六十倍，不帶路會飛到荒野裡
    const f = ss(5.08, 5.46, cam.s);
    if (cam.s < 5.02) shc = -1;
    else if (shc < 0 && H) shc = nearC();
    if (f > 0 && shc >= 0) {
      const k = wpx(cam.s) / EARTH / 1000, // 一公尺幾點
        [b, x0, y0, x1, y1] = [seatOf(shc), ...(Shire.on && Shire.ents.get(shc)?.O ? ((o) => [-o[0], -o[1], 18000 - o[0], 12000 - o[1]])(Shire.ents.get(shc).O) : [-9000, -6000, 9000, 6000])],
        q = (v, lo, hi, hw) => (lo + hw > hi - hw ? (lo + hi) / 2 : cl(v, lo + hw, hi - hw)),
        W = wpx(cam.s),
        ex = (w / 2 + pad()) / k,
        ey = h / 2 / k,
        px_ = ((cam.u - b[0] / T16 - Math.round(cam.u - b[0] / T16)) * W * KX) / k,
        py_ = ((cam.v / 2 - b[1] / T16) * W) / k;
      cam.u += ((q(px_, x0 + 150, x1 - 150, ex) - px_) * f * k) / (W * KX);
      cam.v += ((q(py_, y0 + 150, y1 - 150, ey) - py_) * f * k * 2) / W;
    }
  }
  // 鏡頭路徑：先拉遠再推近的最短感知路徑（van Wijk 與 Nuij, 2003）
  function route(p0, p1) {
    const r = 1.3,
      r2 = r * r,
      [x0, y0, w0] = p0,
      [x1, y1, w1] = p1,
      dx = x1 - x0,
      dy = y1 - y0,
      d2 = dx * dx + dy * dy;
    if (d2 < 1e-10) {
      const S = Math.log(w1 / w0) / r;
      return { S: Math.abs(S), at: (t) => [x0 + t * dx, y0 + t * dy, w0 * Math.exp(r * t * S)] };
    }
    const d1 = Math.sqrt(d2),
      a = -Math.asinh((w1 * w1 - w0 * w0 + r2 * r2 * d2) / (2 * w0 * r2 * d1)),
      b = -Math.asinh((w1 * w1 - w0 * w0 - r2 * r2 * d2) / (2 * w1 * r2 * d1)),
      S = (b - a) / r,
      c = Math.cosh(a);
    return {
      S,
      at: (t) => {
        const u = (w0 / (r2 * d1)) * (c * Math.tanh(r * t * S + a) - Math.sinh(a));
        return [x0 + u * dx, y0 + u * dy, (w0 * c) / Math.cosh(r * t * S + a)];
      },
    };
  }
  function fly(b, o = {}) {
    st.play = false;
    wh = vel = null;
    b = { s: cam.s, u: cam.u, v: cam.v, ...b };
    shc = -1; // 飛到哪一縣，畫的時候再認
    if (b.s < smin() - 0.05) {
      barred();
      b = { s: smin(), u: H.site[st.at][0] / T16, v: (H.site[st.at][1] / T16) * 2 };
    }
    if (reduce) {
      Object.assign(cam, b, { ox: 0, oy: 0 });
      syncScale();
      dirty = true;
      o.next?.();
      return;
    }
    if (cam.s < 1.9 && b.s > 2) {
      cam.u = b.u;
      cam.v = b.v;
    }
    if (b.s < 2) {
      b.u = cam.u;
      b.v = cam.v;
    }
    let du = b.u - cam.u;
    du -= Math.round(du);
    const P = route([cam.u * KX, cam.v / 2, w / wpx(cam.s)], [(cam.u + du) * KX, b.v / 2, w / wpx(b.s)]);
    const N = 160,
      c = [0];
    for (let i = 1, p = kappa(sOf(w / P.at(0)[2])); i <= N; i++) {
      const q = kappa(sOf(w / P.at(i / N)[2]));
      c.push(c[i - 1] + P.S / N + Math.abs(q - p) * 2.4);
      p = q;
    } // 攤開那一段倍率變化小，另外多給時間
    const T = (f) => {
      const v = f * c[N];
      let i = 1;
      while (i < N && c[i] < v) i++;
      return (i - 1 + (v - c[i - 1]) / (c[i] - c[i - 1] || 1)) / N;
    };
    anim = { P, T, t: performance.now(), d: o.d ?? cl(c[N] * 500, 700, 5200), even: o.even, next: o.next, o: [cam.ox, cam.oy] };
  }
  const ln = Math.log;
  function pan(dx, dy) {
    if (cam.s < 2.15) {
      cam.ox -= dx / M.kA;
      cam.oy -= dy / M.kA;
    } else {
      cam.u -= dx / (M.W * KX);
      cam.v -= (dy * 2) / M.W;
    }
    clampCam();
    dirty = true;
  }
  function zoomBy(d, x, y) {
    M = tf();
    if (d > 0.0005 && window.Shell && cam.s >= SMAX - 0.01) {
      // 平面地圖到底了，再往前就是 3D 地形
      const c = shc >= 0 ? shc : provAt(w / 2, h / 2);
      if (c >= 0) {
        wh = null;
        Shell.deeper(c, __map.lotAt(x, y));
        return;
      }
    }
    if (d > 0 && cam.s > 4.9 && cam.s < 5.2 && window.Shell) {
      const c = provAt(x, y); // 往哪一縣放大，就帶到那一縣的城
      if (c >= 0) shc = c;
    }
    if (d < 0 && st.role && cam.s <= smin() + 0.002) {
      if (d < -0.012) barred();
      return;
    }
    const W0 = M.W,
      a = cam.s > 2.9 ? inv(x, y) : null,
      k0 = M.kA;
    cam.s = Math.max(smin(), sOf(cl(W0 * Math.exp(d), knots()[0][1], knots().at(-1)[1])));
    if (cam.s < 1.6) {
      const k1 = wpx(cam.s) * KA;
      cam.ox += (x - M.C[0]) * (1 / k0 - 1 / k1);
      cam.oy += (y - M.C[1]) * (1 / k0 - 1 / k1);
    }
    if (a) {
      M = tf();
      const p = P2(...a);
      cam.u += (p[0] - x) / (M.W * KX);
      cam.v += ((p[1] - y) * 2) / M.W;
    }
    clampCam();
    syncScale();
    dirty = true;
  }
  function pick(x, y) {
    X.setTransform(1, 0, 0, 1, 0, 0);
    if (cam.s < 3.4) {
      let b = 1e9,
        q = null;
      for (const t of HT) {
        const d = Math.hypot(t.x - x, t.y - y) - t.r;
        if (d < 18 && d < b) {
          b = d;
          q = t;
        }
      }
      if (q && !(q.k === 'b' && q.id === 2 && M.R > 40)) {
        st.sel = { k: q.k, id: q.id };
        return card();
      }
      if (M.R < 40) {
        st.sel = null;
        return card();
      }
    }
    if (cam.s > DEEP) {
      const i = __map.lotAt(x, y);
      if (i >= 0) return __map.pickLot(i);
      if (shc >= 0) {
        st.sel = { k: 'p', id: shc + 1 };
        return card();
      }
    }
    const q = inv(x, y);
    if (!q) {
      st.sel = null;
      return card();
    }
    const i = G.prov.findIndex((p) => X.isPointInPath(p.p, q[0], q[1], 'evenodd'));
    st.sel = i < 0 ? null : { k: 'p', id: i + 1 };
    card();
  }
  // 縣卡上的小景：城池從地圖收到這裡
  function vista(c, i) {
    const S = snap(),
      k = Math.max(0, S.k[i]),
      p = D.P[i],
      q = Math.min(2, devicePixelRatio || 1),
      W = c.clientWidth || 260,
      hh = c.clientHeight || 96;
    c.width = W * q;
    c.height = hh * q;
    const x = c.getContext('2d');
    x.scale(q, q);
    const sky = [
        ['#e2b684', '#f2dfb8'],
        ['#a9b996', '#eadfb4'],
        ['#c98f6e', '#f0d9a6'],
        ['#a8c4bd', '#f0ead0'],
        ['#7fa3b4', '#ecdcb6'],
        ['#a59a88', '#d9ccb0'],
        ['#9db6c6', '#e9ece8'],
        ['#9fd2c4', '#eefaf0'],
      ][k],
      g = x.createLinearGradient(0, 0, 0, hh * 0.7);
    g.addColorStop(0, sky[0]);
    g.addColorStop(1, sky[1]);
    x.fillStyle = g;
    x.fillRect(0, 0, W, hh);
    const gc_ = { 2: '#6f9a55', 3: '#a5a862', 4: '#a08f66', 5: '#cfae74', 6: '#7f9e62' }[p.y] || '#87a05c',
      hill = (b, a, f, col, s) => {
        x.fillStyle = col;
        x.beginPath();
        x.moveTo(0, hh);
        for (let u = 0; u <= W; u += 6) x.lineTo(u, b - a * (0.6 * Math.sin(u * f + s) + 0.4 * Math.sin(u * f * 2.3 + s * 2)));
        x.lineTo(W, hh);
        x.fill();
      },
      ht = 6 + cl(p.h, 0, 3) * 9;
    hill(hh * 0.46, ht, 0.021, People.mix(gc_, '#8fa3ae', 0.62), i);
    hill(hh * 0.56, ht * 0.6, 0.03, People.mix(gc_, '#8fa3a0', 0.34), i * 2 + 1);
    hill(hh * 0.66, 2.4, 0.024, gc_, i * 3);
    const r = hh * 0.6;
    for (let j = 0; j < 7; j++)
      fit('f' + (p.y === 2 ? 2 : j % 2) + (j % 3), (j < 4 ? 4 + j * 22 : W - 8 - (j - 4) * 26) + h01(i, j) * 8, hh * (0.6 + h01(j, i) * 0.12), 13, x);
    if (S.k[i] >= 0) fit(skey(k, p.y, S.v[i]), W / 2, hh * 0.62, r, x);
    const v = x.createLinearGradient(0, hh * 0.7, 0, hh);
    v.addColorStop(0, 'rgba(20,14,8,0)');
    v.addColorStop(1, 'rgba(20,14,8,.34)');
    x.fillStyle = v;
    x.fillRect(0, 0, W, hh);
  }
  // 字的來歷：每一代一格，現在用的那一代打亮，沒見過的畫虛框
  function relics(c, i, w) {
    const S = snap(),
      e = cult(S).sc[i],
      q = Math.min(2, devicePixelRatio || 1),
      W = c.clientWidth || 260,
      P_ = Skin.PAL[eraOf()],
      own = e.fam > 0,
      L = own ? [writ(i, S.q, e).w] : [...w].slice(0, 2),
      hd = 19,
      rh = L.length > 1 ? 42 : 52,
      tb = own && Glyph.pack(e.fam).dir === 'ttb',
      // 橫寫的拼音詞比較長，排成三欄兩列才看得清楚
      co = own && !tb ? 3 : 6,
      mw = own && !tb ? 50 : W / 7,
      M0 = MK.pm[i].filter((e) => mc_(e[4]) !== 'sign' && e[0] <= S.q).at(-1),
      isRaw = !e.st && raw(i, S.q),
      rnm = cnAt(i, S.q),
      hh = own && !tb ? 112 : hd + (tb ? 66 : rh * L.length) + 5,
      ry_ = hh / (own && !tb ? 2 : 1),
      cw = (W - mw) / co,
      nm = own ? ['刻', '鑄', '長筆', '扁筆', '正寫'] : ['甲骨', '金文', '小篆', '隸書', '楷書'];
    c.style.height = hh + 'px';
    c.parentElement.style.setProperty('--bt', hh + 12 + 'px');
    c.width = W * q;
    c.height = hh * q;
    const x = c.getContext('2d');
    x.scale(q, q);
    x.textAlign = 'center';
    const on = e.st ? Math.min(6, e.st) : 0;
    if (on || isRaw) {
      x.globalAlpha = 0.26;
      x.fillStyle = P_.acc;
      x.beginPath();
      isRaw
        ? x.roundRect(1.5, 2, mw - 3, hh - 4, 4)
        : x.roundRect(mw + ((on - 1) % co) * cw + 1.5, ry_ * Math.floor((on - 1) / co) + 2, cw - 3, ry_ - 4, 4);
      x.fill();
      x.globalAlpha = 1;
    }
    // 第一格：還沒有文字的時候畫的記號。後半是城、埠這些的，那時還沒有
    x.fillStyle = isRaw ? P_.ink : P_.dim;
    x.font = `${isRaw ? 700 : 500} 12px ${NUM}`;
    x.fillText('記號', mw / 2, 15);
    {
      const y0 = hh,
        dr = (a, y, z) => {
          x.globalAlpha = isRaw ? 1 : 0.9;
          if (a.length) Marks.draw(x, a, mw / 2, y, z / Math.max(...Marks.size(a)), { c: P_.ink, lv: isRaw ? lvAt(i, S.y) : 1 });
          x.globalAlpha = 1;
        };
      if (own || L.length < 2) dr(rnm ? picsOf(i, S.q) : [...M0[3]], hd + (y0 - hd) / 2 - 1, Math.min(mw - 8, y0 - hd - 4));
      else
        L.forEach((t, j) => {
          const a =
              j || rnm
                ? [MK.tail[t] && j ? MK.tail[t] : MK.look[t]?.[0]].filter(Boolean)
                : M0[2].length > 1 && MK.tail[M0[2][1]] && M0[3].at(-1) === MK.tail[M0[2][1]]
                  ? [...M0[3]].slice(0, -1)
                  : [...M0[3]],
            y = hd + rh * (j + 0.5);
          if (a.length) dr(a, y, Math.min(mw - 6, rh - 5));
          else {
            x.strokeStyle = P_.dim;
            x.setLineDash([2.5, 3]);
            x.strokeRect(mw / 2 - 12, y - 12, 24, 24);
            x.setLineDash([]);
          }
        });
    }
    for (let k = 1; k < 7; k++) {
      const X_ = mw + (((k - 1) % co) + 0.5) * cw,
        Y0 = ry_ * Math.floor((k - 1) / co),
        s = k === 6 ? Math.max(6, e.st) : k;
      x.fillStyle = k === on ? P_.ink : P_.dim;
      x.font = `${k === on ? 700 : 500} 12px ${NUM}`;
      x.fillText(k < 6 ? nm[k - 1] : own ? Glyph.STAGE[s][0] : s === 6 ? '刻本' : Glyph.nm(0, s)[0].slice(0, 2), X_, Y0 + 15);
      L.forEach((t, j) => {
        const y = own ? Y0 + hd + (ry_ - hd) / 2 - 1 : hd + rh * (j + 0.5);
        x.globalAlpha = k > e.st ? 0.38 : k === on ? 1 : 0.86;
        if (own) {
          const z = Glyph.size(t, e.fam);
          Glyph.at(k === e.st ? S.y : 9999);
          Glyph.script(x, t, e.fam, X_, y, Math.min(32, (cw - 10) / z[0], (ry_ - hd - 4) / z[1]), s, { c: P_.ink });
        } else {
          const yr = k === e.st ? S.y : k === 2 ? -850 : 120,
            p = k < 5 ? Glyph.pick(t, k, yr) : null;
          if (k < 5 && (!p || p.miss)) {
            x.strokeStyle = P_.dim;
            x.setLineDash([2.5, 3]);
            x.strokeRect(X_ - 12, y - 12, 24, 24);
            x.setLineDash([]);
          } else Glyph.text(x, t, X_, y, k < 5 ? Math.min(37, rh - 5) : Math.min(32, rh - 8), s, { c: P_.ink, y: yr });
        }
      });
      x.globalAlpha = 1;
    }
  }
  // 同四個詞：上排當地字，下排怎麼唸
  function sample(c, i) {
    const S = snap(),
      q = Math.min(2, devicePixelRatio || 1),
      W = c.clientWidth || 240,
      e = cult(S).sc[i],
      wd = words(i, S.q),
      f = wd.f,
      rq = refq(i, S.q),
      fa = !e.fam
        ? f
        : Glyph.pack(e.fam).unit === 'word'
          ? (wd.w || CU.con).map((x) => mean([...x][0], i, rq))
          : wtext(i, rq).map((v) => v[1].join('')),
      P_ = Skin.PAL[eraOf()],
      hh = e.fam && Glyph.pack(e.fam).dir === 'ttb' && e.st ? 92 : 62;
    c.style.height = hh + 'px';
    c.width = W * q;
    c.height = hh * q;
    const x = c.getContext('2d');
    x.scale(q, q);
    x.textAlign = 'center';
    [0, 1, 2, 3].forEach((n, j) => {
      const X_ = (W / 4) * (j + 0.5),
        y = (hh - 30) / 2 + 2;
      if (!e.st) {
        x.globalAlpha = 0.5;
        x.strokeStyle = P_.dim;
        x.setLineDash([3, 3]);
        x.strokeRect(X_ - 13, y - 13, 26, 26);
        x.setLineDash([]);
        x.globalAlpha = 1;
      } else if (e.fam) {
        const z = Glyph.size(fa[n], e.fam);
        Glyph.script(x, fa[n], e.fam, X_, y, Math.min(27, (W / 4 - 8) / z[0], (hh - 34) / z[1]), e.st, { c: P_.ink });
      } else {
        const t = e.unit === 'syllable' ? borrowed(wtext(i, rq)[n][1].join('')) : (wd.w || CU.con)[n];
        Glyph.text(x, t, X_, y, Math.min(31, (W / 4 - 9) / t.length), e.st, { c: P_.ink });
      }
      x.fillStyle = P_.dim;
      const t_ = `${e.fam || e.st < 5 || e.unit === 'syllable' ? (wd.w || CU.con)[n] + ' ' : ''}${f[n]}`;
      x.font = `600 13px ${IPA}`;
      x.font = `600 ${Math.min(13, (13 * (W / 4 - 5)) / x.measureText(t_).width)}px ${IPA}`;
      x.fillText(t_, X_, hh - 7);
    });
  }
  /** 選到的東西。縣開縣的視窗（shell.js）；其他的用小卡。bare 只要文字列 */
  function card(c = $('#card'), sel = st.sel, bare = 0) {
    dirty = true;
    if (c.id === 'card' && window.Shell && !bare) {
      Shell.pick(sel);
      if (sel?.k === 'p') return void (c.hidden = true);
    }
    if (!sel) {
      c.hidden = true;
      return;
    }
    if (!bare) c.hidden = false;
    const { k, id } = sel;
    let T,
      I,
      gw = '',
      pic = -1,
      rows = [];
    if (k === 's') {
      const p = D.star.P[id],
        x = D.star.X[id],
        u = st.role && p[4] > 5;
      T = u ? '未知星' : p[3];
      I = 'S-' + String(id).padStart(3, '0');
      rows = u
        ? [['消息', '尚未收到，不顯示推測']]
        : [
            ['距離', id ? `${x[0]} 光年` : '本星'],
            ['消息', id ? `至少晚 ${Math.ceil(x[0])} 年` : '當日'],
            ['行星', id ? (x[1] ? '已知有' : '這份表未列') : '八顆'],
            ['類型', STYPE[D.star.P[id][5]] + (x[3] ? '，多星系統' : '')],
            ['歸屬', SOWN[D.star.P[id][2]] + '（示範）'],
          ];
    } else if (k === 'b') {
      const b = BODY[id];
      T = b.n;
      I = b.id;
      rows = [
        ['類型', b.type],
        ['歸屬', b.own],
        ['水', b.wat],
        [id === STA ? '供氧' : '人', id === STA ? oxy(st.t) + ' 日' : b.pop],
      ];
    } else if (k === 'p') {
      const p = D.P[id - 1],
        c_ = id - 1,
        S = snap(),
        kn = known(id),
        old = st.role && age(id) >= 1;
      T = kn ? cn(c_, S.q) : '未知縣';
      I = 'P-' + String(id).padStart(3, '0') + (kn && cs(c_, S.q) !== p.n ? (cnAt(c_, S.q) ? '　原名' : '　後來叫') + p.n : '');
      if (!kn) rows = [['消息', `離${cn(st.at)}超過 ${reach()} 日路程，沒有消息`]];
      else {
        const own = S.own[c_] ? pname(S.own[c_]) : '沒有國家',
          L = H.tech.map((t, i) => [t.n, tstate(i, c_, S.y), H.U[i][c_]]),
          hv = L.filter((q) => q[1] === 2).sort((a, b) => b[2] - a[2]),
          hk = L.filter((q) => q[1] === 1),
          lo = L.filter((q) => q[1] === 3),
          f = S.f[c_],
          cl_ = p.c && Math.abs(S.y - 1082) < 70;
        rows = {
          realm: [
            ...(EK && !S.own[c_] && lgeE(c_, S.y) >= 0 && st.mode !== 'day' ? [['聯盟', lgN(lgeE(c_, S.y))]] : []),
            ...(tbi(c_, S.q) >= 0 ? [['部落', `${tbN(tbi(c_, S.q))}，徽記是${picN(tbP(tbi(c_, S.q), S.q))}`]] : [['實際控制', own]]),
            ['主張', cl_ ? own + '、' + pname(p.c) : own],
          ],
          land: [
            ['平均高程', (p.h * 1000).toFixed(0) + ' 公尺'],
            ['歸屬', own],
          ],
          water: [
            ['水情', st.mode !== 'day' || !heard(st.t) ? '無通報' : id === D.vp ? '洪峰約第 16 日' : id === D.head ? `第 ${RAIN} 日暴雨` : '無通報'],
            ['平均高程', (p.h * 1000).toFixed(0) + ' 公尺'],
          ],
          people: [
            ['存糧', f === null ? '未知' : f + ' 日'],
            ['人口', p.p === null && S.y < 1880 ? '未知' : big(folks(c_, S.y)) + '人'],
          ],
          road: window.Roadway ? Roadway.rows(c_, S.y) : [],
          clim: window.Clim ? Clim.rows(c_, S.y) : [],
          trade:
            EK && (st.ec || S.y < 1000) && st.mode !== 'day'
              ? econRows(c_, S)
              : [
                  ['經過商路', D.T.filter((t) => t.id.includes(id)).length + ' 條'],
                  ['歸屬', own],
                ],
          alarm: hzOn()
            ? hazRows(c_, S)
            : [
                [
                  '待處理',
                  [
                    st.mode === 'day' && id === D.vp && heard(st.t) ? '洪水' : '',
                    S.own[c_] === 1 && f !== null && f < 30 ? '缺糧' : '',
                    S.own[c_] === 1 && cl_ ? '界爭' : '',
                    lo.length ? '技術失傳' : '',
                  ]
                    .filter(Boolean)
                    .join('、') || '無',
                ],
                ['歸屬', own],
              ],
          word: (() => {
            const cu = cult(S),
              q = cu.sc[c_],
              b = biAt(c_, S.q),
              n = CU.lang[cu.l[c_]],
              h_ = hs(c_, S.q),
              hx = h_ < 0 ? -1 : HN.st[h_][1],
              ls = lastShift(c_, S.q),
              im_ =
                st.img !== null
                  ? isT()
                    ? loreRows(c_, S)
                    : st.img === -2
                      ? paceRows(c_, S)
                      : st.img < 0
                        ? civRows(c_, S)
                        : picRows(c_, st.img, S)
                  : null,
              cw = st.word === null ? cs(c_, S.q) : st.word < 12 ? (h_ < 0 ? CU.con : wch(c_, S.q))[st.word] : CU.tw[st.word - 12][1];
            if (im_) return im_;
            if (!q.st && raw(c_, S.q) && st.word === null) {
              gw = cs(c_, S.q);
              return rawRows(c_, S);
            }
            gw = q.unit === 'syllable' && !q.fam && q.st ? writ(c_, S.q, q).w : cw;
            return [
              ['口語', `${lname(cu.l[c_])}（${CU.fam[n.f]}${hx >= 0 ? '，走向像' + HN.var[hx][1] : ''}）`],
              [
                '文字',
                q.lost
                  ? `失傳，${lostTxt(c_, S)}`
                  : q.st
                    ? `${Glyph.FAM[q.fam][0]}，${!q.fam && q.unit === 'syllable' ? '借音拼寫' : UN[q.unit]}，${Glyph.nm(q.fam, q.st)[0]}` +
                      (bothAt(c_, S.y) ? `；有人改用${Glyph.FAM[bothAt(c_, S.y)[2]][0]}` : q.two !== null ? `；官府另用${Glyph.FAM[q.two][0]}` : '')
                    : '沒有，靠口傳',
              ],
              ...(q.st && (st.word === null || q.unit === 'word') ? fixRows(c_, S, q) : []),
              ...(st.word === null && q.fam > 0 && q.fam < 5 && q.st
                ? ((r) =>
                    r && r.p
                      ? [['開頭的字母', `從${r.t === 'tribe' ? MK.tb[r.i].k + '部的徽記' : '記號'}「${Marks.name(r.p)}」變來。造字的地方叫它 ${r.w}`]]
                      : [])(abc(c_, S.q))
                : []),
              ...(!q.fam && q.unit === 'word' && q.st > 0 && q.st < 5 && !q.lost
                ? [['字形出處', [...cw].map((x) => `${x}：${Glyph.origin(x, q.st, S.y)}`).join('；')]]
                : []),
              ...(ls && (ls.r.length || ls.x)
                ? [
                    [
                      '最近音變',
                      `${yname(H.Y[ls.q])}前後，${
                        ls.r.length
                          ? ls.r
                              .slice(0, 2)
                              .map((v) => v[1])
                              .join('、')
                          : '韻母走向' + ls.x
                      }`,
                    ],
                  ]
                : []),
              ...(b ? [[n.rv && S.q >= n.rv ? '復振' : '也會說', `${lname(b[0])} ${b[1]}%`]] : []),
              ...(st.word !== null && st.word > 11
                ? [
                    [
                      CU.tw[st.word - 12][1] + '的叫法',
                      ((v) =>
                        v
                          ? (v.ch ? '「' + v.ch + '」' + v.w : v.w) + (v.own ? '，自己造的詞' : v.src === cu.l[c_] ? '' : '，借自' + lname(v.src))
                          : '還沒聽過')(loan(st.word - 12, c_, S.q)),
                    ],
                  ]
                : []),
            ];
          })(),
          tech: TN
            ? techRows(c_, S)
            : [
                [
                  '最近學會',
                  hv
                    .slice(0, 2)
                    .map((q) => q[0])
                    .join('、') || '採集與漁獵',
                ],
              ],
        }[st.lens];
        if (st.lens !== 'word') rows.push(['面貌', (S.k[c_] < 0 ? '採集營地' : LOOK[S.k[c_]][0]) + '，' + LV[S.v[c_]]]);
        if (hk.length && st.lens !== 'word' && !(st.lens === 'tech' && TN) && (st.lens === 'tech' || rows.length < 4))
          rows.push(['知道但造不出', hk.map((q) => q[0]).join('、')]);
        if (lo.length && st.lens !== 'word' && !(st.lens === 'tech' && TN)) rows.push(['失傳', lo.map((q) => q[0]).join('、')]);
        if (old) rows.push(['消息', Math.max(1, Math.round(age(id))) + ' 日前']);
        pic = c_;
      }
    } else if (k === 'l') {
      const e = Shire.ents.get(st.sel.c);
      if (!e?.P) return { T: '還沒量好', I: '', rows: [], kn: false };
      const a = Shire.about(e, id);
      T = a.t;
      I = `P-${String(st.sel.c + 1).padStart(3, '0')}/${String(id + 1).padStart(3, '0')}`;
      rows = a.r;
    } else {
      const p = D.valley.plots[id],
        [lo, hi] = band(st.t),
        q = p.h + (st.levee && p.pr ? 9 : -(st.levee ? LIFT : 0));
      T = PT[p.t][1];
      I = 'P-' + String(D.vp).padStart(3, '0') + '/' + String(id + 1).padStart(3, '0');
      rows = [
        ['高出河面', p.h.toFixed(1) + ' 公尺'],
        ...(st.mode === 'day' ? [[st.t > NOW ? '預測' : '水情', q < lo ? '會淹' : q < hi ? '可能淹' : '不淹']] : []),
        ['左右岸', p.sd ? '上渡側' : '下渡側'],
        ...lotRows(id),
      ];
      T = plotUse(id)[1];
    }
    if (bare) return { T, I, rows, kn: pic >= 0 };
    const led = pic >= 0 && st.lens === 'word' && st.img === -7,
      im = pic >= 0 && st.lens === 'word' && st.img !== null && st.img !== -2 && !isT(),
      wl = pic >= 0 && st.lens === 'word' && st.img === null,
      yin = wl ? [...gw].map((x) => lineage(x, pic, Q())).filter(Boolean) : [];
    c.innerHTML = `${led && stg(pic, Q()) ? '<canvas class="gly led" role="img" aria-label="這裡這時的一筆帳"></canvas>' : im ? '<canvas class="gly im" role="img" aria-label="這裡的圖像"></canvas>' : wl ? '<canvas class="gly" role="img" aria-label="這幾個字從古到今的寫法"></canvas>' : pic >= 0 ? '<canvas class="pic" aria-hidden="true"></canvas>' : ''}<b></b><i></i><dl>${rows.map(() => '<dt></dt><dd></dd>').join('')}</dl>${yin.length ? `<table class="yin"><tr><th></th><th>上古</th><th>中古</th><th>這時</th></tr>${yin.map((v) => `<tr><td>${v.x}</td><td>${v.o}</td><td>${v.m}</td><td>${v.n}</td></tr>`).join('')}</table>` : wl ? '<canvas class="smp" role="img" aria-label="當地怎麼寫、怎麼說水山河城"></canvas>' : ''}<button aria-label="關閉">×</button>${st.lens === 'tech' && TN && pic >= 0 ? `<button class="go tc" data-m="T">這裡的科技樹</button><button class="go tc" data-m="t">${st.nd !== null ? '怎麼學會，怎麼忘掉' : '忘掉過什麼'}</button>` : st.lens === 'alarm' && hzOn() && pic >= 0 ? `<button class="go tc" data-m="z">${st.dz === 'k' ? '這裡歷來的朝代' : st.dz === 't' ? '買賣斷過幾次' : '這裡遭過哪些災'}</button>` : st.lens === 'trade' && EK && st.mode !== 'day' && pic >= 0 && (st.ec || snap().y < 1000) ? `<button class="go tc" data-m="e${st.ec === 'm' || st.ec === 'l' ? st.ec : 's'}">${st.ec === 'm' ? '這裡用過哪些錢' : st.ec === 'l' ? (snap().own[pic] || lgeE(pic, snap().y) < 0 ? '加入過哪些聯盟' : '這個聯盟的來歷') : '買賣怎麼變細的'}</button>` : isT() && st.lens === 'word' && pic >= 0 && st.img !== -3 && (st.img !== -5 || cnAt(pic, Q())) && (st.img < 0 || told(pic, st.img - 20, Q())) ? `<button class="go tc">${st.img === -10 ? '這裡說過哪些話' : isV() ? '逐字看，和怎麼變成這樣' : st.img === -9 ? '以這裡的口音為準' : st.img === -8 ? '文字怎麼換的' : st.img === -7 ? '帳怎麼變成字' : st.img === -6 ? '從記號到地名' : st.img === -5 ? '這個地名怎麼來的' : st.img < 0 ? '這裡的文化怎麼變的' : '這個講法怎麼來的'}</button>` : im && st.img >= 0 ? '<button class="go tc">一路追到源頭</button>' : wl && st.word === null && !st.read ? '<button class="go tc" data-m="-6">從記號到地名</button>' : pic >= 0 && pic !== st.at ? '<button class="go">換成這裡的人</button>' : ''}`;
    c.classList.toggle('pc', pic >= 0);
    c.querySelector('b').textContent = T;
    c.querySelector('i').textContent = I;
    c.querySelectorAll('dt').forEach((e, i) => (e.textContent = rows[i][0]));
    c.querySelectorAll('dd').forEach((e, i) => (e.textContent = rows[i][1]));
    if (pic >= 0) {
      if (isT() && st.lens === 'word' && st.img >= 20 && pic >= 0) {
        const r = told(pic, st.img - 20, Q());
        if (r) {
          const p = document.createElement('p');
          p.className = 'tl';
          tellTo(p, telling(pic, st.img - 20, Q(), r));
          c.querySelector('dl').before(p);
        }
      }
      if (im) {
        const g = c.querySelector('.gly');
        if (st.img < 0) gallery(g, pic, Q());
        else diptych(g, pic, st.img, Q());
        c.style.setProperty('--bt', g.style.height ? parseFloat(g.style.height) + 12 + 'px' : '0');
      } else if (led && stg(pic, Q())) {
        const g = c.querySelector('.led'),
          d = Math.min(2, devicePixelRatio || 1),
          W = g.clientWidth || 260,
          hh = 96;
        g.style.height = hh + 'px';
        c.style.setProperty('--bt', hh + 12 + 'px');
        g.width = W * d;
        g.height = hh * d;
        const x = g.getContext('2d');
        x.scale(d, d);
        tablet(x, W, hh, pic, Q());
      } else if (wl) relics(c.querySelector('.gly'), pic, gw);
      else {
        c.style.removeProperty('--bt');
        vista(c.querySelector('.pic'), pic);
      }
      const sm = c.querySelector('.smp');
      if (sm) sample(sm, pic);
      const g = c.querySelector('.go');
      if (g?.dataset.m === 'T') {
        g.onclick = () => treeOpen(pic);
        c.querySelector('.go[data-m=t]').onclick = () => trace(pic, 't', $('#tr'));
      } else if (g)
        g.onclick = () =>
          g.classList.contains('tc') && st.img === -9 && g.dataset.m === undefined
            ? ((st.vo = pic), sync(), card())
            : g.classList.contains('tc')
              ? trace(pic, g.dataset.m === 'z' ? 'z' + st.dz : g.dataset.m?.[0] === 'e' ? g.dataset.m : +(g.dataset.m ?? st.img), $('#tr'))
              : setRole(st.role || 2, pic);
    }
    c.querySelector('button').onclick = () => {
      st.sel = null;
      card();
    };
  }
  const pt = new Map();
  let mv = 0,
    pd = 0,
    tr = [],
    tap = 0;
  oc.addEventListener('pointerdown', (e) => {
    if (e.button === 2) return; // 右鍵是選單（shell.js）
    oc.setPointerCapture(e.pointerId);
    pt.set(e.pointerId, [e.offsetX, e.offsetY]);
    mv = pt.size > 1 ? 9 : 0;
    pd = 0;
    if (pt.size === 2) {
      const [p, q] = [...pt.values()];
      pd = { d: Math.hypot(p[0] - q[0], p[1] - q[1]), c: [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2] };
    }
    tr = [];
    anim = wh = vel = null;
  });
  oc.addEventListener('pointermove', (e) => {
    const o = pt.get(e.pointerId);
    if (!o) return;
    const n = [e.offsetX, e.offsetY];
    pt.set(e.pointerId, n);
    if (pt.size === 1) {
      const dx = n[0] - o[0],
        dy = n[1] - o[1];
      mv += Math.hypot(dx, dy);
      M = tf();
      pan(dx, dy);
      tr.push([e.timeStamp, dx, dy]);
      if (tr.length > 6) tr.shift();
    } else if (pt.size === 2) {
      const [a, b] = [...pt.values()],
        d = Math.hypot(a[0] - b[0], a[1] - b[1]),
        c = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
      mv += 9;
      if (pd) {
        zoomBy(ln(d / pd.d), ...c);
        M = tf();
        pan(c[0] - pd.c[0], c[1] - pd.c[1]);
      }
      pd = { d, c };
    }
  });
  const up = (e) => {
    if (pt.has(e.pointerId) && pt.size === 1 && e.type === 'pointerup') {
      if (mv < 7) {
        if (e.timeStamp - tap < 300) {
          // 縣的尺度按兩下：進到那塊地的 3D 地形；更遠就放大
          const c3 = cam.s > 4.55 ? provAt(e.offsetX, e.offsetY) : -1;
          if (c3 >= 0 && window.Shell) Shell.into3(c3, __map.lotAt(e.offsetX, e.offsetY));
          else wh = { z: ln(2.6), x: e.offsetX, y: e.offsetY };
          tap = 0;
        } else {
          tap = e.timeStamp;
          if (!window.Army?.tap(e.offsetX, e.offsetY)) pick(e.offsetX, e.offsetY);
        }
      } else if (tr.length > 1 && !reduce) {
        const q = tr.filter((t) => e.timeStamp - t[0] < 120),
          d = q.length > 1 ? q.at(-1)[0] - q[0][0] : 0;
        if (d > 0) vel = [q.slice(1).reduce((s, t) => s + t[1], 0) / d, q.slice(1).reduce((s, t) => s + t[2], 0) / d];
      }
    }
    pt.delete(e.pointerId);
    pd = 0;
  };
  oc.addEventListener('pointerup', up);
  oc.addEventListener('pointercancel', up);
  // 這一點是哪一縣（不選它）：滑鼠停留和右鍵選單用
  const provAt = (x, y) => {
    if (cam.s < 3.3 || !D || !G.prov) return -1;
    if (cam.s > DEEP && shc >= 0) return shc;
    X.setTransform(1, 0, 0, 1, 0, 0);
    M = tf();
    const q = inv(x, y);
    return q ? G.prov.findIndex((p) => X.isPointInPath(p.p, q[0], q[1], 'evenodd')) : -1;
  };
  oc.addEventListener(
    'wheel',
    (e) => {
      const d = -e.deltaY * (e.ctrlKey ? 0.014 : 0.0032) * (e.deltaMode ? 20 : 1);
      if ((d > 0 && cam.s >= SMAX) || (d < 0 && cam.s <= 0)) return;
      e.preventDefault();
      anim = vel = null;
      wh = { z: cl((wh?.z || 0) + d, -2.4, 2.4), x: e.offsetX, y: e.offsetY };
    },
    { passive: false },
  );
  const nudge = (d) => {
    anim = null;
    wh = { z: (wh?.z || 0) + d, x: M.C[0], y: M.C[1] };
  };
  oc.addEventListener('keydown', (e) => {
    const k = { ArrowLeft: [1, 0], ArrowRight: [-1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key];
    if (k) {
      anim = null;
      vel = [k[0] * 0.34, k[1] * 0.34];
      e.preventDefault();
    } else if (e.key === '+' || e.key === '=') nudge(0.7);
    else if (e.key === '-') nudge(-0.7);
    else if (e.key === 'Enter') pick(...M.C);
  });

  /* ---------- 面板 ---------- */
  const LENS = {
    realm: [
      '疆域',
      'M4 20V5l5-2 6 2 5-2v13l-5 2-6-2-5 2',
      () =>
        cam.s > DEEP && !inV()
          ? PT.slice(1).map((p) => ['f', ...p])
          : inV()
          ? [
              ['f', RC[1], '上渡側'],
              ['f', '#b99a52', '下渡側'],
              ['d', CIN, '計畫'],
            ]
          : [
              ...(MK && tribes(snap()).L.length ? [['f', TBC[0], '部落，一塊一個']] : []),
              ['f', RC[1], '實際控制'],
              ['h', RC[3], '兩家主張'],
              ['l', GOLD, '本國'],
              ['l', INK, '國界'],
            ],
    ],
    land: [
      '地形',
      'M2 19 9 6l5 9 2-3 6 7zM9 6l-2 6 3-1',
      () =>
        cam.s > DEEP
          ? PT.slice(1).map((p) => ['f', ...p])
          : [
              ['f', '#8fa75f', '濕潤平原'],
              ['f', '#4f7a45', '林地丘陵'],
              ['f', '#cdb27c', '乾旱地'],
              ['f', '#a5906c', '高原高山'],
              ['f', '#f1f3ee', '冰雪'],
            ],
    ],
    water: [
      '水文',
      'M12 3c4 5 6 8 6 11a6 6 0 0 1-12 0c0-3 2-6 6-11zM9 15a3 3 0 0 0 3 3',
      () =>
        inV()
          ? [
              ['f', '#357788', '一定淹'],
              ['h', '#357788', '可能淹'],
              ['f', '#e9dfc2', '不淹'],
            ]
          : [
              ['l', '#1f6f8f', '線寬＝流量'],
              ['l', '#0f7fa6', '洪水來路'],
              ['c', '#0f7fa6', '洪峰'],
            ],
    ],
    people: [
      '民生',
      'M12 21V9M12 13c-4 0-6-2-6-5 4 0 6 2 6 5zM12 11c4 0 6-2 6-5-4 0-6 2-6 5zM12 18c-4 0-5-2-5-4 3 0 5 1 5 4zM12 18c4 0 5-2 5-4-3 0-5 1-5 4z',
      () => (cam.s > DEEP ? PT.slice(1).map((p) => ['f', ...p]) : [...FB.map((b) => ['f', b[1], b[2]]), ['o', '', '未知']]),
    ],
    trade: [
      '商路',
      'M3 8h15l-4-4M21 16H6l4 4',
      () =>
        (EK && st.ec && ELG()) || [
          ['l', '#a4471f', '線寬＝運量'],
          ['c', '#6b2f14', '市集'],
        ],
    ],
    alarm: [
      '災害',
      'M12 3 2.5 20h19zM12 9v5M12 17v.5',
      () =>
        (hzOn() && ZLG()) || [
          ...(st.mode === 'day' ? [['c', CIN, '洪水']] : []),
          ['v', CIN, '存糧不足 30 日'],
          ['q', CIN, '界爭'],
          ['q', '#5b4a7a', '技術失傳'],
        ],
    ],
    tech: [
      '科技',
      'M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.6 2.6M15.4 15.4 18 18M18 6l-2.6 2.6M8.6 15.4 6 18M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z',
      () =>
        (tkOn() && KLG()) ||
        (st.tech === null
          ? LOOK.map((l) => ['f', l[1], l[0]])
          : [
              ['f', '#3f8f6c', '用得起來'],
              ['h', '#c9973a', '知道但造不出'],
              ['h', CIN, '失傳'],
              ['o', '', '沒聽過'],
            ]),
    ],
    word: [
      '文字',
      'M5 4h14M12 4v16M7 9c0 6 5 9 11 11M17 9c0 6-5 9-11 11',
      () =>
        isT()
          ? st.img === -3
            ? [
                ...[...new Set(lore(snap()).f1)]
                  .sort((a, b) => a - b)
                  .filter((b, i, a) => b < NO_ || a.findIndex((x) => x >= NO_) === i)
                  .map((b) => ['f', bcolr(b), b < NO_ ? LO.faith[b][0] : '傳說裡的人，立祠來拜']),
                ['r', '#f3e3b6', '斜紋＝另有兩成半以上信別的'],
              ]
            : st.img === -4
              ? [
                  ['o', '', '一種顏色＝一個文化，同色系＝同一個源頭分出來'],
                  ['r', '#f3e3b6', '斜紋＝和另一個文化差不多像'],
                ]
              : st.img === -10
                ? [...BR_.map((c, i) => ['f', c, BRN[i]]), ['r', '#f3e3b6', '斜紋＝另有兩成以上說別的話']]
                : isV() || st.img === -9
                  ? VC.map((c, i) => ['f', c, VCN[i]]).slice(0, st.img === -9 ? 4 : 5)
                  : st.img === -8
                    ? [...KC.map((c, i) => ['f', c, KN[i]]), ['r', '#f3e3b6', '斜紋＝兩套並用']]
                    : st.img === -7
                      ? [...LDC.map((c, i) => ['f', c, LD.stage[i]]), ['l', '#ffe08a', '往來，越粗越多'], ['l', '#a9e3f2', '走海']]
                      : st.img === -6
                        ? [
                            ...TBC.slice(0, 4)
                              .map((c, i) => ['f', c, ['一種顏色一個部落', '', '', ''][i]])
                              .filter((x, i) => !i),
                            ['o', '', '濃＝還是部落'],
                            ['o', '', '淡＝歸了國，祖上是那個部落'],
                          ]
                        : st.img === -5
                          ? Object.keys(TPC).map((k) => ['f', TPC[k], TPN[k]])
                          : [
                              ...LVC.map((c, i) => ['f', c, LO.level[i]]),
                              ['f', '#3c403c', '沒人講'],
                              ['l', '#ffd66b', '沿路分祠'],
                              ['l', '#a9e3f2', '坐船分祠'],
                            ]
          : st.img === -2
            ? FST.map((c, i) => ['f', c, ['不到 1.1 倍', '1.1 到 1.7 倍', '1.7 到 2.3 倍', '2.3 到 2.8 倍', '2.8 倍，到上限'][i]]).concat([
                ['o', '', '1 倍＝一萬人互相往來的話'],
              ])
            : st.img !== null
              ? st.img < 0
                ? [...LFC.map((c, i) => ['f', c, IMG_.far[i] + '文明']), ['r', '#f3e3b6', '斜紋＝另有三成以上來自別的文明']]
                : [...LFC.map((c, i) => ['f', c, '源頭在' + IMG_.far[i]]), ['o', '', '深淺＝樣子不同'], ['o', '', '灰＝還沒人畫過']]
              : st.read
                ? [
                    ['o', '', '看的是' + D.P[st.sel?.k === 'p' ? st.sel.id - 1 : st.at].n + '寫的文書'],
                    ...RDC.map((c, i) => ['f', c, ['看得懂不到兩成', '兩到四成', '四到六成', '六到八成', '八成以上'][i]]),
                    ['f', '#3a3f45', '另一套字'],
                  ]
                : st.word === null
                  ? [...LFC.map((c, i) => ['f', c, CU.fam[i]]), ['d', '#f3e6c4', '兩套文字的交界'], ['o', '', '沒有文字']]
                  : st.word < 12
                    ? [['f', '#8fa36a', '同色系＝同一個詞；深淺＝讀音不同']]
                    : [
                        ['f', '#c79a3a', '顏色＝叫法的來源'],
                        ['o', '', '還沒聽過'],
                      ],
    ],
    road: ['道路', 'M9 3 4 21M15 3l5 18M12 4v3M12 10.500v3M12 17v3', () => Roadway.legend()],
    clim: ['氣候', 'M7 15.500a4 4 0 1 1 .9-7.900A5.200 5.200 0 0 1 18 9a3.300 3.300 0 0 1-.4 6.500zM8.500 18.500l-1 2.500M12.500 18.500l-1 2.500M16.500 18.500l-1 2.500', () => Clim.legend()],
  };
  $('#lens').innerHTML = Object.entries(LENS)
    .map(
      ([k, l]) => `<button data-k="${k}" aria-pressed="false"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="${l[1]}"/></svg>${l[0]}</button>`,
    )
    .join('');
  $('#lens').onclick = (e) => {
    const b = e.target.closest('button');
    if (b) {
      st.lens = b.dataset.k;
      sync();
    }
  };
  const SPL = {
    realm: (f) =>
      f
        ? [
            ['f', SCOL[1], '扶光盟'],
            ['f', SCOL[2], '其他勢力'],
            ['r', '#b4d6d0', '航線'],
          ]
        : [
            ['r', '#e9bd3c', '扶光盟'],
            ['r', '#e08a5a', '兩家主張'],
            ['r', '#9fc4bd', '無主'],
          ],
    land: (f) =>
      f
        ? STYPE.map((n, i) => ['c', STC[i], n])
        : [
            ['c', '#c9713f', '岩質'],
            ['c', '#dcbf98', '氣態'],
            ['c', '#a9d8dc', '冰巨星'],
            ['c', '#c9b48a', '小行星帶'],
          ],
    water: (f) => (f ? [['r', '#e6d9ae', '光走的年數']] : [['f', '#3f8fa3', '液態水帶']]),
    people: (f) => (f ? [['r', '#e6d9ae', '光走的年數']] : [['c', '#f3ead0', '棲地']]),
    trade: () => [
      ['r', '#f0d590', '已走的航程'],
      ['r', '#a4471f', '商路'],
    ],
    alarm: () => [['c', CIN, '急報彙總']],
    tech: (f) => (f ? [['r', '#e0ae33', '已有人到']] : [['c', '#f3ead0', '已有設施']]),
    word: () => [['c', '#f3ead0', '棲地沿用原鄉的話']],
    road: () => [['r', '#f0d590', '船走的航線']],
    clim: () => [['c', '#f3ead0', '看得到地表才有天氣']],
  };
  const SRC = {
    realm: '單位：縣',
    land: '單位：公尺',
    water: '單位：公尺',
    people: '存糧日數',
    trade: '單位：車隊/旬',
    alarm: '單位：處',
    tech: '單位：縣',
    word: '單位：縣',
    road: '虛線＝壞了',
    clim: '拉近到地球再看',
  };
  function legend() {
    const mk = ([t, c, n]) => {
      const s = {
        f: `<rect width="16" height="12" rx="1.5" fill="${c}"/>`,
        h: `<rect width="16" height="12" rx="1.5" fill="#e6dcbc"/><path d="M-2 12 8 0M4 14 14 0M10 14 20 0" stroke="${c}" stroke-width="2.6"/>`,
        l: `<rect width="16" height="12" rx="1.5" fill="#e6dcbc"/><path d="M0 6h16" stroke="${c}" stroke-width="3.6"/>`,
        d: `<path d="M0 6h16" stroke="${c}" stroke-width="3.6" stroke-dasharray="5 3"/>`,
        c: `<circle cx="8" cy="6" r="5" fill="${c}"/>`,
        v: `<path d="M2 1h12L8 12z" fill="${c}"/>`,
        q: `<rect x="3" y="1" width="10" height="10" fill="${c}"/>`,
        u: `<circle cx="8" cy="6" r="4.4" fill="none" stroke="#bcd6ce" stroke-width="1.5" stroke-dasharray="2 2"/>`,
        r: `<path d="M0 6h16" stroke="${c}" stroke-width="2.4"/>`,
        o: `<rect width="16" height="12" rx="1.5" fill="#d8cdb0"/><circle cx="4" cy="4" r="1.2" fill="#6e6246"/><circle cx="11" cy="8" r="1.2" fill="#6e6246"/>`,
      }[t];
      return `<span><svg width="16" height="12" viewBox="0 0 16 12">${s}</svg>${n}</span>`;
    };
    const sp = cam.s < 2.75,
      L = sp ? SPL[st.lens](cam.s < 1.5) : LENS[st.lens][2](),
      html =
        L.map(mk).join('') +
        (st.role && (sp || st.lens !== 'people') ? mk(sp ? ['u', '', '沒有消息'] : ['o', '', '沒有消息']) : '') +
        `<em>${sp ? (cam.s < 1.5 ? '單位：光年' : '方位為推算，大小與距離為示意') : cam.s > DEEP && st.lens === 'people' ? '田塊用途' : st.lens === 'alarm' && hzOn() ? { n: '這一版和上一版之間', w: '和沒遇到災時比', q: '一個地方，多久震倒一次房子', v: '離火山多遠', s: '颶風等級的風', f: '決堤會淹到的人', d: '大旱一年少收多少', p: '最近一場瘟疫，多久傳到', t: '和沒遇到災時比', k: '這一國現在的民心', g: '地震、颱風、洪水、瘟疫平均' }[st.dz] : st.lens === 'trade' && st.ec ? { s: '單位：縣', m: '單位：縣', l: '單位：部落', w: '一人一年，值幾天工', c: '一人一年，值幾天工', g: '和不做買賣時比' }[st.ec] : st.lens === 'road' && window.Roadway ? Roadway.unit() : st.lens === 'clim' && window.Clim ? Clim.unit() : SRC[st.lens]}</em>`;
    if ($('#legend').innerHTML !== html && $('#legend')._h !== html) {
      $('#legend').innerHTML = html;
      $('#legend')._h = html;
    }
  }
  $('#stops').innerHTML = '<div id="mark"></div>' + SC.map(([i, n]) => `<button data-s="${i}"><b>${n}</b></button>`).join('');
  const HOME = { u: 0.806, v: 0.333 },
    cc = () => (shc >= 0 ? shc : st.sel?.k === 'p' ? st.sel.id - 1 : cam.s > 4.4 ? Math.max(0, provAt(w / 2, h / 2) >= 0 ? provAt(w / 2, h / 2) : D.vp - 1) : D.vp - 1),
    townAt = (c) => ({ u: H.site[c][0] / T16, v: (H.site[c][1] / T16) * 2 });
  const stop = (s) => ({ s, ...(s > 5 && cc() !== D.vp - 1 ? townAt(cc()) : s > 5 ? { u: G.va[0], v: G.va[1] } : s === 5 && cam.s > 4.6 ? { u: cam.u, v: cam.v } : s === 5 ? { u: G.vc[0], v: G.vc[1] + 0.004 } : s >= 3 ? HOME : {}) });
  $('#stops').onclick = (e) => {
    const b = e.target.closest('button');
    if (b) fly(stop(+b.dataset.s));
  };
  $('#dive').onclick = () => {
    const down = () => fly({ s: 6, u: G.va[0], v: G.va[1] }, { d: 15000, even: true });
    st.mode = 'year';
    st.role = 0;
    sync();
    cam.s > 0.3 ? fly({ s: 0 }, { next: down }) : down();
  };
  function syncScale() {
    const n = SC.reduce((b, q, i) => (Math.abs(q[0] - cam.s) < Math.abs(SC[b][0] - cam.s) ? i : b), 0);
    $('#mark').style.transform = `translateX(${n * 100}%)`;
    document.querySelectorAll('#stops button').forEach((b) => {
      const v = String(+b.dataset.s === SC[n][0]);
      if (b.getAttribute('aria-current') !== v) b.setAttribute('aria-current', v);
    });
    if (H) {
      const m = smin();
      document.querySelectorAll('#stops button').forEach((b) => b.classList.toggle('lk', +b.dataset.s < m - 0.4));
    }
    if (D) {
      legend();
      bar();
    }
  }
  /* ---------- 時間軸：101 個快照，拖到哪就看哪一版 ---------- */
  const RATE = 2.6,
    hc_ = $('#hc'),
    HX = hc_.getContext('2d');
  function syncTime() {
    if (TREE) treeDraw();
    const r = $('#time');
    r.value = st.t;
    r.style.setProperty('--p', (st.t / 30) * 100 + '%');
    const d = 'M7 5h4v14H7zM14 5h4v14h-4z',
      p = 'M7 4l13 8-13 8z',
      on = st.play;
    $('#play').setAttribute('aria-label', on ? '暫停' : '播放');
    $('#play path').setAttribute('d', on ? d : p);
    $('#hp').setAttribute('aria-label', on ? '暫停' : '播放');
    if (!H) return;
    seat();
    const y = YR(),
      S = snap(),
      hm = home(S),
      cnt = new Array(9).fill(0);
    for (const i of hm) cnt[S.k[i] + 1]++;
    const m = cnt.indexOf(Math.max(...cnt)) - 1,
      nk = cnt.filter(Boolean).length;
    $('#hy').textContent = st.mode === 'day' ? `1082 年 第 ${Math.round(st.t)} 日` : yname(window.Live?.at(y) ?? y);
    const lk = m < 0 ? '採集與漁獵' : LOOK[m][0];
    $('#hs').textContent = st.role
      ? cal(eraOf(), window.Live?.at(y) ?? y)
      : st.mode === 'day'
        ? '青渡大水'
        : (S.ids.includes(1) ? pname(1, y) + '：' : '瀾南故地：') + lk + (nk > 1 ? `，${nk} 種並存` : '');
    const near_ = EV()
      .filter((e) => e[0] <= y && y - e[0] <= Math.max(30, H.Y[Q()] - H.Y[Math.max(0, Q() - 3)]))
      .at(-1);
    $('#hs2').textContent = near_ ? `${yname(near_[0])}　${near_[1]}` : Q() > H.now ? '推演，一種可能的走向' : '';
    $('#hv').querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', +b.dataset.v <= st.speed));
    hc_.setAttribute('aria-valuenow', Q());
    hc_.setAttribute('aria-valuetext', yname(y));
    techs();
    hud();
    drawHist();
    if (st.sel) card();
    if (D) legend();
    window.Shell?.tick();
    if (st.role && cam.s < smin()) {
      cam.s = smin();
      syncScale();
    }
  }
  const pat = (y) => {
    for (let i = 1; i < H.ax.length; i++) {
      const [a, b] = H.ax[i - 1],
        [c, d] = H.ax[i];
      if (y <= c) return b + ((d - b) * (Math.max(a, y) - a)) / (c - a);
    }
    return 100;
  };
  function drawHist() {
    const r = hc_.getBoundingClientRect(),
      q = Math.min(2, devicePixelRatio || 1),
      W = r.width,
      h_ = r.height;
    if (!W || !H) return;
    if (hc_.width !== Math.round(W * q)) {
      hc_.width = Math.round(W * q);
      hc_.height = Math.round(h_ * q);
      G.band = null;
    }
    const PC = Skin.PAL[Math.max(0, eraOf())];
    PC.lite = [3, 6, 7].includes(eraOf());
    const pad_ = 12,
      u = (W - pad_ * 2) / 100,
      X0 = (p) => pad_ + p * u,
      C = HX;
    C.setTransform(q, 0, 0, q, 0, 0);
    C.clearRect(0, 0, W, h_);
    // 時代帶：每一格是那一版裡各種面貌的比例，看得出新舊並存
    if (!G.band) {
      const b = (G.band = document.createElement('canvas'));
      b.width = 101;
      b.height = 60;
      const x = b.getContext('2d');
      for (let i = 0; i < NQ; i++) {
        const n = new Array(9).fill(0),
          y = H.Y[i];
        for (let c = 0; c < D.P.length; c++) n[lookAt(c, y) + 1]++;
        let t = 0;
        for (let k = 8; k >= 0; k--) {
          const a = (n[k] / D.P.length) * 60;
          x.fillStyle = k ? LOOK[k - 1][1] : '#6d6a58';
          x.fillRect(i, t, 1, a + 0.6);
          t += a;
        }
      }
    }
    C.imageSmoothingEnabled = false;
    C.save();
    C.beginPath();
    C.roundRect(pad_, 8, W - pad_ * 2, 30, 4);
    C.clip();
    C.drawImage(G.band, 0, 0, 101, 60, pad_ - u * 0.5, 8, u * 101, 30);
    C.strokeStyle = 'rgba(240,235,214,.34)';
    C.lineWidth = 1.4;
    C.beginPath();
    for (let x = X0(H.now) - 30; x < W + 30; x += 7) {
      C.moveTo(Math.max(x, X0(H.now)), x < X0(H.now) ? 38 - (X0(H.now) - x) : 38);
      C.lineTo(x + 30, 8);
    }
    C.save();
    C.beginPath();
    C.rect(X0(H.now), 8, W, 30);
    C.clip();
    C.beginPath();
    for (let x = X0(H.now) - 30; x < W + 30; x += 7) {
      C.moveTo(x, 38);
      C.lineTo(x + 30, 8);
    }
    C.stroke();
    C.restore();
    C.restore();
    for (const [y, , b] of EV()) {
      let p = 0;
      for (let i = 1; i < H.ax.length; i++) {
        const [a, c] = H.ax[i - 1],
          [d, e] = H.ax[i];
        if (y <= d) {
          p = c + ((e - c) * (y - a)) / (d - a);
          break;
        }
      }
      C.fillStyle = b === 1 ? PC.acc : b === 2 ? (PC.lite ? '#5b46a0' : '#b7a5f0') : PC.ink;
      C.beginPath();
      C.arc(X0(p), 4.4, b ? 2.8 : 2, 0, 7);
      C.fill();
    }
    C.fillStyle = PC.dim;
    C.font = `500 12px ${NUM}`;
    C.textBaseline = 'top';
    let lx = -99;
    for (const [y, p] of H.ax) {
      const t = y === 2026 ? '現在' : y < 0 ? '前' + -y : '' + y,
        x = X0(p),
        tw = C.measureText(t).width,
        x1 = cl(x - tw / 2, 2, W - tw - 2);
      C.fillStyle = y === 2026 ? PC.acc : PC.dim;
      C.fillRect(x - 0.5, 38, 1, 5);
      if (x1 < lx + 7) continue;
      C.fillText(t, x1, 46);
      lx = x1 + tw;
    }
    window.Live?.band(C, X0, pat, PC);
    const x = X0(st.p);
    C.fillStyle = PC.pn;
    C.fillRect(x - 3, 2, 6, 42);
    C.fillStyle = PC.acc;
    C.fillRect(x - 1.5, 2, 3, 42);
    C.beginPath();
    C.arc(x, 23, 9.5, 0, 7);
    C.fillStyle = PC.acc;
    C.fill();
    C.lineWidth = 3;
    C.strokeStyle = PC.lite ? '#fffdf6' : PC.ink;
    C.stroke();
  }
  function setP(p, stop = true) {
    st.p = cl(p, 0, 100);
    if (st.role && st.mine && window.Live && st.p > Live.cap()) {
      // 他的眼睛看不到還沒過的年（E083、E289）
      st.p = Live.cap();
      st.play = false;
      toast(`那是還沒發生的事，${Live.L.sx === 'f' ? '她' : '他'}不會知道。`, '切到全知', () => setRole(0));
    }
    if (stop) st.play = false;
    dirty = true;
    syncTime();
  }
  function techs() {
    if (!H) return;
    const S = snap(),
      el = $('#ht'),
      html = H.tech
        .map((t, i) => {
          const [a, b, c, d] = share(i, S),
            s =
              c >= 0.995
                ? ['普及', 'on']
                : c > 0
                  ? [Math.max(1, Math.round(c * 100)) + '%', 'on']
                  : d > 0
                    ? ['失傳', 'lo']
                    : b > 0
                      ? ['造不出', 'kn']
                      : ['', 'no'];
          return `<button data-t="${i}" class="${s[1]}" aria-pressed="${st.tech === i}"><b>${t.n}</b><i>${s[0] || '未知'}</i></button>`;
        })
        .join('');
    if (el._h !== html) {
      const x = el.scrollLeft;
      el.innerHTML = html;
      el._h = html;
      el.scrollLeft = x;
      if (el._q !== S.q && !el.matches(':active')) {
        el._q = S.q;
        const n = [...el.children].findLastIndex((b) => b.classList.contains('on')),
          b = el.children[Math.max(0, n)];
        el.scrollTo({ left: b.offsetLeft - el.offsetLeft - el.clientWidth * 0.55, behavior: reduce || st.play ? 'auto' : 'smooth' });
      }
    }
  }
  function histUI() {
    let on = false;
    const at = (e) => {
      const r = hc_.getBoundingClientRect();
      return ((e.clientX - r.left - 12) / (r.width - 24)) * 100;
    };
    hc_.addEventListener('pointerdown', (e) => {
      on = true;
      hc_.setPointerCapture(e.pointerId);
      setP(Math.round(at(e)));
    });
    hc_.addEventListener('pointermove', (e) => {
      if (on) setP(at(e));
    });
    const up_ = () => {
      if (on) {
        on = false;
        setP(Math.round(st.p));
      }
    };
    hc_.addEventListener('pointerup', up_);
    hc_.addEventListener('pointercancel', up_);
    hc_.addEventListener('keydown', (e) => {
      const k = { ArrowLeft: -1, ArrowRight: 1, ArrowDown: -1, ArrowUp: 1, PageUp: 10, PageDown: -10 }[e.key];
      if (k) {
        setP(Q() + k);
        e.preventDefault();
      } else if (e.key === 'Home') setP(0);
      else if (e.key === 'End') setP(100);
    });
    $('#hp').onclick = () => {
      st.play = !st.play;
      if (st.play && st.mode === 'year' && st.p >= 100) st.p = 0;
      if (st.play && st.mode === 'day' && st.t >= 29.9) st.t = 0;
      syncTime();
    };
    $('#hv').innerHTML = [0.5, 1, 2, 4, 8].map((v, i) => `<button data-v="${v}" aria-label="速度 ${i + 1}"></button>`).join('');
    $('#hv').onclick = (e) => {
      const b = e.target.closest('button');
      if (b) st.speed = +b.dataset.v;
      syncTime();
    };
    $('#hx').onclick = () => {
      st.stop = !st.stop;
      $('#hx').setAttribute('aria-pressed', st.stop);
    };
    $('#md').onclick = (e) => {
      const b = e.target.closest('button');
      if (b) {
        st.mode = b.dataset.m;
        st.play = false;
        if (st.mode === 'year') {
          st.levee = false;
          st.p = st.p ?? H.case;
        }
        dirty = true;
        sync();
      }
    };
    $('#ht').onclick = (e) => {
      const b = e.target.closest('button');
      if (!b) return;
      const t = +b.dataset.t;
      st.tech = st.tech === t ? null : t;
      st.nd = st.tech === null ? null : TOL[t];
      if (st.tk === '') st.tk = 'm';
      st.lens = 'tech';
      if (cam.s > 5.4 || cam.s < 3.5) fly({ s: 4.4, u: G.vc[0], v: G.vc[1] });
      sync();
    };
    new ResizeObserver(() => drawHist()).observe(hc_);
    syncTime();
  }
  // 行星方位：換年代時沿最短的角度轉過去
  function orbitEase(dt) {
    if (!D || !H) return;
    const d = (YR() - 2000) * 365.2422,
      k = reduce ? 1 : 1 - Math.exp(-dt / 220);
    for (const b of BODY) {
      if (!b.r) continue;
      const E_ = BODY[HB],
        t = b === E_ ? 0.3 - (st.mode === 'day' ? ((ez.t - NOW) / 365.25) * TAU : 0) : 0.3 - ((b.L - E_.L) / 360 + d / b.T - d / E_.T) * TAU;
      if (b.A === undefined) {
        b.A = t;
        continue;
      }
      let e = t - b.A;
      e -= Math.round(e / TAU) * TAU;
      b.A += e * k;
      if (Math.abs(e) > 0.002 && cam.s < 3.2) dirty = true;
    }
  }

  function sync() {
    document.querySelectorAll('#lens button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.k === st.lens));
    seat();
    if (IMG_) retrace();
    if (IMG_ && (st.lens === 'word' || st.lens === 'trade' || st.lens === 'road' || st.lens === 'clim' || (st.lens === 'tech' && TN) || (st.lens === 'alarm' && DZ)) && CLN !== st.lens)
      (chips(), ($('#words').scrollLeft = 0));
    $('#words').hidden =
      (st.lens !== 'word' && st.lens !== 'trade' && st.lens !== 'road' && st.lens !== 'clim' && !(st.lens === 'tech' && TN) && !(st.lens === 'alarm' && DZ)) || st.mode === 'day';
    seen(st.lens + '|' + st.tk + (st.nd ?? '') + '|' + st.dz + '|' + st.ec + '|' + st.img + '|' + st.word + '|' + st.read);
    document
      .querySelectorAll('#words button')
      .forEach((b) =>
        b.setAttribute(
          'aria-pressed',
          st.lens === 'road'
            ? b.dataset.w === 'rd' + Roadway.S.mode
            : st.lens === 'clim'
            ? b.dataset.w === 'cm' + Clim.S.mode
            : st.lens === 'tech'
            ? st.nd === null && b.dataset.w === 'tk' + st.tk
            : st.lens === 'alarm'
              ? b.dataset.w === 'dz' + st.dz
              : st.lens === 'trade'
                ? b.dataset.w === 'ec' + (st.ec || '')
                : st.img !== null
                  ? b.dataset.w ===
                    (st.img >= 20
                      ? 'e' + (st.img - 20)
                      : st.img <= -20
                        ? 'p' + (-20 - st.img)
                        : st.img < 0
                          ? 'cvfknolxay'[-1 - st.img]
                          : 'm' + st.img)
                  : b.dataset.w === 'r'
                    ? st.read
                    : !st.read && (b.dataset.w === '' ? null : +b.dataset.w) === st.word,
        ),
      );
    $('#lev').setAttribute('aria-pressed', st.levee);
    document.querySelectorAll('#md button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.m === st.mode));
    $('#tl').hidden = st.mode !== 'day';
    $('#play').hidden = st.mode === 'day';
    $('#hv').hidden = st.mode === 'day';
    $('#hb').hidden = $('#hf').hidden = st.mode === 'day';
    $('#ht').hidden = st.mode === 'day' || st.lens === 'word' || (st.lens === 'trade' && !!st.ec) || (st.lens === 'alarm' && hzOn());
    techs();
    syncTime();
    syncScale();
    guide();
    if (st.sel) card();
    dirty = true;
  }
  $('#face').onclick = () => {
    if (window.Live?.mine()) return Live.back();
    const e = $('#pp');
    e.hidden = !e.hidden;
    $('#face').setAttribute('aria-expanded', !e.hidden);
    if (!e.hidden) {
      who();
      e.scrollTop = 0;
    }
  };
  $('#rl').onclick = () => (st.role ? flyHome(5) : fly({ s: 4, ...HOME }));
  $('#al').onclick = (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    const a = G.is[+b.dataset.i],
      n = $('#toast');
    clearTimeout(toastT);
    n.innerHTML = '<b></b><i></i><span></span><button></button><button class="x" aria-label="關閉">×</button>';
    n.children[0].textContent = a.n;
    n.children[1].textContent = a.id;
    n.children[2].textContent = a.d;
    n.children[3].textContent = '去看';
    n.children[3].onclick = () => {
      n.hidden = true;
      a.go();
      sync();
    };
    n.children[4].onclick = () => (n.hidden = true);
    n.hidden = false;
  };
  $('#words').onclick = (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    const k = b.dataset.w;
    if (k === 'cm+') return void Clim.open();
    if (k.startsWith('cm')) {
      Clim.mode(k.slice(2));
      if (cam.s > 4.9) flyHome(Math.max(4.3, smin()));
      chips();
      sync();
      return;
    }
    if (k.startsWith('rd')) {
      Roadway.S.mode = k.slice(2);
      Roadway.S.trip = null;
      if (Roadway.S.mode && cam.s > 4.9) flyHome(Math.max(4.3, smin()));
      sync();
      return;
    }
    if (k.startsWith('tk')) {
      if (k[2] === 'T') return treeOpen(-1);
      if (k[2] === '<' || k[2] === '>') return void tkStep(k[2] === '>' ? 1 : -1);
      st.tk = k[2] || '';
      st.nd = st.tech = null;
      $('#tr').hidden = true;
      if (cam.s > 4.5) flyHome(Math.max(3.85, smin()));
      sync();
      return;
    }
    if (k.startsWith('dz')) {
      if (k[2] === '<' || k[2] === '>') {
        if (!st.dz) st.dz = 'n';
        zStep(k[2] === '>' ? 1 : -1);
        return;
      }
      st.dz = k[2] || '';
      $('#tr').hidden = true;
      if (st.dz && cam.s > 4.5) flyHome(Math.max(3.85, smin()));
      sync();
      return;
    }
    if (k.startsWith('ec')) {
      const was = st.ec;
      st.ec = k[2] || null;
      $('#tr').hidden = true;
      if (st.ec && was === null && cam.s > 4.5) flyHome(Math.max(3.85, smin()));
      sync();
      return;
    }
    if ('itcmvfksenolgpaxy'.includes(k[0] || '-')) {
      const was = st.img;
      st.img =
        k === 't'
          ? null
          : k === 'c'
            ? -1
            : k === 'v'
              ? -2
              : k === 'f'
                ? -3
                : k === 'k'
                  ? -4
                  : k === 'n' || k === 'o' || k === 'l'
                    ? -5 - 'nol'.indexOf(k)
                    : k === 'y'
                      ? -10
                      : k === 'x'
                        ? -8
                        : k === 'a'
                          ? -9
                          : k === 'g' || k[0] === 'p'
                            ? -20 - +(k.slice(1) || 0)
                            : k === 'i'
                              ? 2
                              : k === 's'
                                ? 20
                                : k[0] === 'e'
                                  ? 20 + +k.slice(1)
                                  : +k.slice(1);
      st.read = false;
      st.word = null;
      if (grpOf(was) !== grpOf(st.img)) {
        chips();
        $('#words').scrollLeft = 0;
      }
      if (isV()) {
        // 挑一首詩：時間不早於寫成那年，鏡頭到寫詩的地方
        const p = pm();
        if (st.p < p.q) st.p = p.q;
        if (st.role) flyHome(Math.max(3.85, smin()));
        else fly({ s: 4.1, u: H.site[p.c][0] / 32768, v: H.site[p.c][1] / 16384 });
      } else if (st.img < 0 && cam.s > 4.5) flyHome(Math.max(3.85, smin()));
      if (st.img >= 0 && st.img < 20 && grpOf(was) !== 1 && cam.s < 4.4) flyHome(4.75);
      if (st.img >= 20 && (grpOf(was) !== 2 || cam.s > 4.5)) flyHome(Math.max(3.85, smin()));
      $('#tr').hidden = true;
      sync();
      return;
    }
    st.img = null;
    st.read = k === 'r';
    st.word = k === '' || st.read ? null : +k;
    if (cam.s < 4.4 && st.word !== null) flyHome(4.7);
    if (st.read && cam.s > 4.5) flyHome(3.7);
    sync();
  };
  $('#time').oninput = (e) => {
    st.t = +e.target.value;
    st.play = false;
    dirty = true;
    syncTime();
  };
  $('#play').onclick = () => {
    st.play = !st.play;
    if (st.play && st.t >= 29.9) st.t = 0;
    syncTime();
  };
  $('#lev').onclick = () => {
    st.levee = !st.levee;
    st.mode = 'day';
    if (st.levee && cam.s < 5.5) {
      st.lens = 'water';
      if (st.t <= NOW) st.t = CREST;
      fly({ s: 5.7, u: G.vc[0], v: G.vc[1] });
    }
    sync();
  };

  /* ---------- 引導：全局 → 異常 → 原因 → 後果 → 決定 ---------- */
  const DAY = { mode: 'day', play: false, tech: null };
  const STEP = [
    [
      '先看全局',
      () => '這是公元 1082 年的天下。盾徽是各國，金線圈住本國瀾南，斜紋是兩家都說是自己的地。左下的人像可以換成當時的人，看他眼裡的世界。',
      () => ({ mode: 'year', p: H.case, play: false, tech: null, lens: 'realm', role: 0, t: NOW, levee: false }),
      () => ({ s: 4, ...HOME }),
    ],
    [
      '拉一拉時間',
      () =>
        '拖動時間條，或按播放。地名的寫法、介面的材質、這一代的人都會跟著換。各地不同步：有的早、有的晚，也有學會了又失傳的。右段斜紋是推演，不是定數。',
      () => ({ mode: 'year', p: 12, play: !reduce, speed: 1, tech: null, lens: 'land', role: 2, base: D.vp - 1, t: NOW, levee: false }),
      () => ({ s: 5, u: G.vc[0] + 0.001, v: G.vc[1] + 0.004 }),
    ],
    [
      '最早只有部落和記號',
      () =>
        '前 4000 年沒有國家，也沒有文字。每個部落拿身邊最要緊的東西當徽記，住的地方也只畫一張圖。兩處畫得一樣，分不清，才加第二張。這些記號就是後來的字。點一個縣，翻到「地名」那一頁，選「部落徽記」。',
      () => ({ mode: 'year', p: 0, play: false, tech: null, lens: 'realm', word: null, img: null, read: false, role: 0, t: NOW, levee: false }),
      () => ({ s: 4.35, u: G.vc[0] - 0.004, v: G.vc[1] - 0.01 }),
    ],
    [
      '往來多的地方先有字',
      () =>
        '按「帳」。貨多了記不住，先刻痕；貨有好幾種，加上貨物的圖；來往的人雜了，再加徽記；最後名字畫不出來，才照聲音寫成字。線越粗，走的貨越多。綠色是會寫字的地方，看它沿著粗線傳開。',
      () => ({
        mode: 'year',
        p: 12,
        play: !reduce,
        speed: 1,
        tech: null,
        lens: 'word',
        word: null,
        img: -7,
        read: false,
        role: 0,
        t: NOW,
        levee: false,
      }),
      () => ({ s: 3.9, u: 0.79, v: 0.34 }),
    ],
    [
      '換東西換成了聯盟',
      () =>
        '兩個部落先是東西換東西。貨多的地方串成一圈，挑一種大家都肯收的東西當錢，再綁成聯盟；也有打下來的，畫斜紋。線連到盟主。按「錢」看各地用什麼，按「長大」看哪些路口變多了人。',
      () => ({
        mode: 'year',
        p: H.Y.indexOf(-2000),
        play: !reduce,
        speed: 1,
        tech: null,
        lens: 'trade',
        ec: 'l',
        read: false,
        role: 0,
        t: NOW,
        levee: false,
      }),
      () => ({ s: 3.9, u: 0.79, v: 0.35 }),
    ],
    [
      '科技會突破，也會忘記',
      () => {
        const f = TN.first[TKI.laws],
          w = TN.W.find((w) => w[2] === 1);
        return `${f ? `${yname(f[0])}，${cn(f[1])}有人想通：天上和地下照的是同一條算式。想法換了，後面的東西才做得出來。` : ''}${w ? `${yname(w[0])}，天下沒有人會${tkl(w[1])}了，${TN.W.find((v) => v[1] === w[1] && v[2] === 2 && v[0] > w[0]) ? `過了 ${TN.W.find((v) => v[1] === w[1] && v[2] === 2 && v[0] > w[0])[0] - w[0]} 年才又做出來` : '到最後都沒有找回來'}。` : ''}按「科技樹」看一縣會什麼、缺什麼；按「下一件」一件一件往後看；「忘掉多少」看哪裡忘得最多。`;
      },
      () => ({
        mode: 'year',
        p: H.Y.findIndex((v) => v >= (TN.first[TKI.laws]?.[0] ?? 1700)),
        play: false,
        speed: 1,
        tech: null,
        nd: null,
        tk: 'm',
        lens: 'tech',
        read: false,
        role: 0,
        t: NOW,
        levee: false,
      }),
      () => ({ s: 3.9, u: 0.79, v: 0.35 }),
    ],
    [
      '天災隔幾代就來一次',
      () => {
        const e = zBig();
        return `${yname(e.y)}的${zK(e)}，沿著商路一個月一個月傳開，死了 ${zN(e.d)}。圓圈是這段時間的大災，顏色越深死得越多。按「下一場」往後找，按「地震」「颱風」看哪裡容易發生，按「國家」看哪一朝撐不住。數字都可以改，在下面的「天災的數字自己調」。`;
      },
      () => ({
        mode: 'year',
        p: H.Y.findIndex((v) => v >= zBig().y),
        play: false,
        speed: 1,
        tech: null,
        lens: 'alarm',
        dz: 'n',
        read: false,
        role: 0,
        t: NOW,
        levee: false,
      }),
      () => ({ s: 3.8, u: 0.79, v: 0.35 }),
    ],
    [
      '字也會變',
      () =>
        '把地圖模式換成「文字」。顏色是口語，粗虛線是兩套文字的交界。同一套字可以寫好幾種話，換字的那天，嘴上說的話並沒有變。點下面的「水」，看各地怎麼說同一個詞。',
      () => ({ mode: 'year', p: 43, play: false, tech: null, lens: 'word', word: null, img: null, read: false, role: 0, t: NOW, levee: false }),
      () => ({ s: 4.25, u: G.vc[0] - 0.004, v: G.vc[1] - 0.01 }),
    ],
    [
      '記意思的字，扛得住口音',
      () =>
        '一首前 800 年的詩。綠色的地方聽得懂也讀得懂；黃色的地方已經聽不懂，但字記的是意思，還讀得懂。把時間往後拉，看黃色怎麼蓋過綠色。再按「換字」，看打仗、買賣和經書怎麼讓一個地方換掉文字。',
      () => ({
        mode: 'year',
        p: VSE.poem[0].q,
        play: !reduce,
        speed: 1,
        tech: null,
        lens: 'word',
        word: null,
        img: -20,
        read: false,
        role: 0,
        t: NOW,
        levee: false,
      }),
      () => ({ s: 4, u: 0.806, v: 0.333 }),
    ],
    [
      '圖也會變',
      () =>
        '同一種地圖模式，換看「圖像」。這是各地畫的水獸，底色是它的源頭。圖平時不動，要滿三代有理由，或遇上夠大的事才改。點一個縣，翻到「圖像」那一頁，每一次改變都說得出原因。',
      () => ({ mode: 'year', p: 43, play: false, tech: null, lens: 'word', word: null, img: 2, read: false, role: 0, t: NOW, levee: false }),
      () => ({ s: 4.75, u: G.vc[0] - 0.004, v: G.vc[1] - 0.01 }),
    ],
    [
      '事實變成傳說',
      () =>
        `按「傳說」，看「大水」這件事。${yname(LO.fact[0].y)}真的淹過水，顏色越深，講得離事實越遠。口語變了，當年的話聽不懂，故事才跟著走樣。點一個縣，翻到「文化」那一頁選「大水」，看那裡怎麼講、怎麼來的。`,
      () => ({ mode: 'year', p: 43, play: false, tech: null, lens: 'word', word: null, img: 20, read: false, role: 0, t: NOW, levee: false }),
      () => ({ s: 3.95, u: G.vc[0] - 0.004, v: G.vc[1] - 0.01 }),
    ],
    [
      '故事留下地名和人名',
      () =>
        '按「地名」。信的人立了祠，商人和船家把祠帶遠，祠邊聚起人家，地名就跟著神叫。有顏色的縣都改過名，點一個看原因。當地人的名字，也可能帶著他信的神。',
      () => ({ mode: 'year', p: 60, play: false, tech: null, lens: 'word', word: null, img: -5, read: false, role: 0, t: NOW, levee: false }),
      () => ({ s: 4.85, u: G.vc[0] - 0.004, v: G.vc[1] - 0.01 }),
    ],
    [
      '共同的東西多了，就是文化',
      () => '按「文化」。信仰、傳說、口語、圖像、文字，五樣加起來夠像，才算同一個文化。它會分家、會併掉、會自己長出來，但都要連續三代以上才算數。',
      () => ({ mode: 'year', p: 43, play: false, tech: null, lens: 'word', word: null, img: -4, read: false, role: 0, t: NOW, levee: false }),
      () => ({ s: 3.95, u: G.vc[0] - 0.004, v: G.vc[1] - 0.01 }),
    ],
    [
      '哪裡出事',
      () =>
        `回到 1082 年，換成 30 日的尺。看眼前的警訊，其餘顏色全部退掉。朱砂記號共 ${alarms().filter((q) => !q.l).length + 1} 處，圓的是洪水、三角是缺糧、方的是界爭。最急的在青渡。`,
      () => ({ ...DAY, lens: 'alarm', role: 0, t: NOW, levee: false }),
      () => ({ s: 4.72, u: G.vc[0] + 0.002, v: G.vc[1] + 0.01 }),
    ],
    [
      '為什麼',
      () =>
        `沿亮起的河往上游看。第 ${RAIN} 日的暴雨落在鄰國玄嶺的漢水上游，洪峰正往下走。點左下的人像換成縣令，就看不到這一段：驛馬要跑 ${headDays().toFixed(1)} 日，第 ${Math.ceil(RAIN + headDays())} 日消息才到。`,
      () => ({ ...DAY, lens: 'water', role: 0, t: NOW, levee: false }),
      () => {
        const S = D.stem.p,
          i = (lerp(D.stem.h, D.stem.u, 0.5) | 0) * 2;
        return { s: 5, u: S[i] / T16 - 0.0005, v: (S[i + 1] / T16) * 2 + 0.003 };
      },
    ],
    [
      '會怎樣',
      () => {
        const a = flood(PEAK - BAND),
          b = flood(PEAK + BAND);
        return `第 ${CREST} 日洪峰到。實色一定淹，斜線可能淹：${D.valley.plots.length} 塊地裡最少 ${a.n} 塊，最多 ${b.n} 塊。`;
      },
      () => ({ ...DAY, lens: 'water', role: 0, t: CREST, levee: false }),
      () => ({ s: 5.7, u: G.vc[0], v: G.vc[1] }),
    ],
    [
      '怎麼辦',
      () => {
        const a = flood(PEAK),
          b = flood(PEAK, 1);
        const o = D.valley.plots.filter((p) => !p.pr),
          x = o.filter((p) => p.h < PEAK).length,
          y = o.filter((p) => p.h < PEAK + LIFT).length;
        return `築堤後，淹水田塊由 ${a.n} 塊降到 ${b.n} 塊；代價是堤外水位高 ${LIFT} 公尺，多淹 ${y - x} 塊。這是預覽，取消不留痕跡。`;
      },
      () => ({ ...DAY, lens: 'water', role: 0, t: CREST, levee: true }),
      () => ({ s: 5.7, u: G.vc[0], v: G.vc[1] }),
    ],
    [
      '每一套規則都能自己調',
      () => `口語、文字、傳說、經濟、天災、科技，533 個數字都能改。右邊主選單打開「規則台」（按 O），改完按重算，再換到地圖上看哪裡變了。`,
      () => STEP[0][2](),
      () => STEP[0][3](),
    ],
    [
      '走進去，成為一個人',
      () => '每一縣、每一年都住得了人。點一個縣，按「在這裡過日子」：從出生活到老、走進那塊地、坐上那一國的位子，或過完河邊的一年。右下角尺度列的「人」也通到這裡；旁邊的「3D」是走進那塊地的立體地形，在縣上按兩下也行。',
      () => ({ mode: 'year', p: H.case, play: false, tech: null, lens: 'people', role: 0, t: NOW, levee: false, sel: { k: 'p', id: D.vp } }),
      () => ({ s: 5, u: G.vc[0], v: G.vc[1] + 0.004 }),
    ],
    [
      '他會遇到地圖上的事',
      () => '那一縣哪一年有地震、改朝、學會新的手藝，他就會遇到，編號一樣。回到地圖，可以用他的眼睛看：只看得到消息傳得到的地方，也看不到還沒過的年。活過的那些年，時間軸上會多一條金線。',
      () => ({ mode: 'year', p: H.case, play: false, tech: null, lens: 'people', role: 4, base: D.vp - 1, t: NOW, levee: false }),
      () => ({ s: 4.75, u: G.vc[0], v: G.vc[1] + 0.004 }),
    ],
  ];
  function guide() {
    const g = $('#guide');
    g.hidden = !st.guide;
    $('#gt').textContent = STEP[st.step][0];
    $('#gx').textContent = STEP[st.step][1]();
    $('#gd').innerHTML = STEP.map(
      (s, i) => `<button data-i="${i}" aria-label="${s[0]}" ${i === st.step ? 'aria-current="step"' : ''}></button>`,
    ).join('');
    $('#prev').disabled = !st.step;
    $('#next').textContent = st.step === STEP.length - 1 ? '從頭再看' : '下一步：' + STEP[st.step + 1][0];
    $('#gt2').textContent = '關閉導覽';
  }
  function go(i) {
    st.step = i;
    st.mine = 0;
    st.sel = null;
    Object.assign(st, STEP[i][2]());
    $('#toast').hidden = $('#pp').hidden = $('#tr').hidden = true;
    chips();
    card();
    sync();
    const pl = st.play;
    fly(STEP[i][3](), { d: 1500 });
    st.play = pl;
  }
  $('#next').onclick = () => go((st.step + 1) % STEP.length);
  $('#prev').onclick = () => go(Math.max(0, st.step - 1));
  $('#gd').onclick = (e) => {
    const b = e.target.closest('button');
    if (b) go(+b.dataset.i);
  };
  $('#gt2').onclick = () => {
    st.guide = false;
    guide();
  };

  /* ---------- 引擎實測資料 ---------- */
  let E,
    ei = 14,
    ec = null;
  const ev = $('#eng'),
    EX = ev.getContext('2d');
  const eramp = (e) => (e < 0 ? '#2b6170' : e < 1500 ? '#dcc792' : e < 2500 ? '#b9c78d' : e < 3500 ? '#7db089' : e < 4500 ? '#4c927f' : '#3a7a8f');
  function engine() {
    if (!E) return;
    const f = E[ei],
      r = ev.getBoundingClientRect(),
      q = Math.min(2, devicePixelRatio || 1);
    ev.width = ev.height = Math.round(r.width * q);
    const W = r.width,
      c = W / 10,
      C = EX;
    C.setTransform(q, 0, 0, q, 0, 0);
    const e = f.e,
      oc_ = (i) => f.o[i] === '1';
    for (let i = 0; i < 100; i++) {
      const x = i % 10,
        y = (i / 10) | 0;
      C.fillStyle = oc_(i) ? (e[i] < 0 ? '#2b6170' : '#5d9a99') : eramp(e[i]);
      C.fillRect(x * c, y * c, c + 0.5, c + 0.5);
      const L = x ? e[i - 1] : e[i],
        U = y ? e[i - 10] : e[i],
        g = cl((e[i] - L + e[i] - U) / 4000, -1, 1);
      if (!oc_(i)) {
        C.fillStyle = g > 0 ? `rgba(255,246,214,${g * 0.4})` : `rgba(16,48,58,${-g * 0.42})`;
        C.fillRect(x * c, y * c, c + 0.5, c + 0.5);
      }
      const d = f.d[i];
      if (!oc_(i) && d >= 0.05) {
        C.fillStyle = `rgba(35,108,130,${cl(0.16 + Math.log10(d + 1) * 0.24, 0, 0.92)})`;
        C.fillRect(x * c, y * c, c + 0.5, c + 0.5);
      }
    }
    C.strokeStyle = 'rgba(20,44,48,.13)';
    C.lineWidth = 1;
    C.beginPath();
    for (let i = 1; i < 10; i++) {
      C.moveTo(i * c, 0);
      C.lineTo(i * c, W);
      C.moveTo(0, i * c);
      C.lineTo(W, i * c);
    }
    C.stroke();
    const edge = (i, j, v) => {
      const x = i % 10,
        y = (i / 10) | 0;
      return v ? [(x + 1) * c, y * c, (x + 1) * c, (y + 1) * c, 1, 0] : [x * c, (y + 1) * c, (x + 1) * c, (y + 1) * c, 0, 1];
    };
    for (let i = 0; i < 100; i++)
      for (const [j, v] of [
        [i % 10 < 9 ? i + 1 : -1, 1],
        [i < 90 ? i + 10 : -1, 0],
      ]) {
        if (j < 0) continue;
        const [x1, y1, x2, y2, nx, ny] = edge(i, j, v);
        if (oc_(i) !== oc_(j)) {
          const s = oc_(j) ? 1 : -1;
          C.strokeStyle = 'rgba(214,236,226,.8)';
          C.lineWidth = 1.1;
          for (const o of [4, 8.5]) {
            C.globalAlpha = o > 5 ? 0.5 : 0.9;
            C.beginPath();
            C.moveTo(x1 + nx * s * o, y1 + ny * s * o);
            C.lineTo(x2 + nx * s * o, y2 + ny * s * o);
            C.stroke();
          }
          C.globalAlpha = 1;
          C.strokeStyle = INK;
          C.lineWidth = 2.4;
          C.beginPath();
          C.moveTo(x1, y1);
          C.lineTo(x2, y2);
          C.stroke();
        } else if (Math.abs(e[i] - e[j]) > 900 && !oc_(i)) {
          const s = e[i] > e[j] ? 1 : -1;
          C.strokeStyle = 'rgba(24,48,46,.62)';
          C.lineWidth = 1.2;
          C.beginPath();
          C.moveTo(x1, y1);
          C.lineTo(x2, y2);
          for (let k = 0.1; k < 1; k += 0.2) {
            const a = lerp(x1, x2, k),
              b = lerp(y1, y2, k);
            C.moveTo(a, b);
            C.lineTo(a + nx * s * c * 0.13, b + ny * s * c * 0.13);
          }
          C.stroke();
        }
      }
    for (const [a, b, n] of f.f) {
      const m = Math.abs(n);
      if (m < 4) continue;
      const [i, j] = n > 0 ? [a, b] : [b, a];
      if (oc_(i) && oc_(j)) continue;
      const x1 = ((i % 10) + 0.5) * c,
        y1 = (((i / 10) | 0) + 0.5) * c,
        x2 = ((j % 10) + 0.5) * c,
        y2 = (((j / 10) | 0) + 0.5) * c,
        ax = lerp(x1, x2, 0.24),
        ay = lerp(y1, y2, 0.24),
        bx = lerp(x1, x2, 0.8),
        by = lerp(y1, y2, 0.8),
        ang = Math.atan2(y2 - y1, x2 - x1),
        lw = 1.4 + Math.sqrt(m) * 0.36;
      for (const [col, k] of [
        ['#fbf3dc', 2.6],
        ['#0d6d92', 0],
      ]) {
        C.strokeStyle = C.fillStyle = col;
        C.lineWidth = lw + k;
        C.lineCap = 'round';
        C.beginPath();
        C.moveTo(ax, ay);
        C.lineTo(bx, by);
        C.stroke();
        C.beginPath();
        const z = 4 + lw * 1.1 + k * 0.7;
        C.moveTo(bx + Math.cos(ang) * z, by + Math.sin(ang) * z);
        C.lineTo(bx + Math.cos(ang + 2.3) * z, by + Math.sin(ang + 2.3) * z);
        C.lineTo(bx + Math.cos(ang - 2.3) * z, by + Math.sin(ang - 2.3) * z);
        C.fill();
      }
    }
    for (let i = 0; i < 100; i++) {
      const d = -f.de[i];
      if (d < 10) continue;
      const x = ((i % 10) + 0.5) * c,
        y = (((i / 10) | 0) + 0.5) * c,
        z = c * (0.12 + (d / 50) * 0.17);
      C.fillStyle = CIN;
      C.strokeStyle = '#fbf3dc';
      C.lineWidth = 1.6;
      C.beginPath();
      C.moveTo(x, y + z);
      C.lineTo(x - z, y - z * 0.75);
      C.lineTo(x + z, y - z * 0.75);
      C.closePath();
      C.fill();
      C.stroke();
    }
    if (ec !== null) {
      C.strokeStyle = '#fff';
      C.lineWidth = 3;
      C.strokeRect((ec % 10) * c + 1.5, ((ec / 10) | 0) * c + 1.5, c - 3, c - 3);
    }
    $('#ev').textContent = `版本 ${f.v}，${f.t.toFixed(2)} 秒，海面 ${(f.sea / 1000).toFixed(1)} 公尺`;
    $('#eh').textContent = f.hash;
    $('#eo').textContent = [...f.o].filter((c) => c === '1').length + ' 格';
    $('#ed').textContent = -Math.min(...f.de) + ' 公釐';
    const mx = Math.max(0, ...f.f.map((x) => Math.abs(x[2])));
    $('#ef').textContent = mx > 0.5 ? Math.round(mx) + ' 公斤/秒' : '無';
    $('#ec').textContent =
      ec === null ? '點一格看數值。' : `r${(ec / 10) | 0}c${ec % 10}：高程 ${e[ec]} 公釐，水深 ${f.d[ec]} 公釐，高程變化 ${f.de[ec]} 公釐`;
  }
  $('#er').oninput = (e) => {
    ei = +e.target.value;
    engine();
  };
  ev.onclick = (e) => {
    const r = ev.getBoundingClientRect();
    ec = cl((((e.clientY - r.top) / r.height) * 10) | 0, 0, 9) * 10 + cl((((e.clientX - r.left) / r.width) * 10) | 0, 0, 9);
    engine();
  };

  /* ---------- 載入 ---------- */
  const NAMES = [...new Set(Object.values(TEX)), 'planets'].filter((n) => n !== 'night');
  let got = 0;
  const pull = async (f, blob) => {
    // 規則台換上的那一版，存在這台裝置裡
    const mine = !blob && RuleStore.file(f);
    if (mine) return JSON.parse(mine);
    const r = await fetch(f);
    if (!r.ok) throw Error(f);
    const rd = r.body.getReader(),
      ch = [];
    for (;;) {
      const { done, value } = await rd.read();
      if (done) break;
      ch.push(value);
      got += value.length;
      $('#load').textContent = `展開地圖 ${Math.round(got / 1024)} KB`;
    }
    const b = new Blob(ch);
    return blob ? b : JSON.parse(await b.text());
  };
  (async () => {
    try {
      size();
      syncScale();
      await RuleStore.ready;
      RuleStore.use();
      const bm = async (n, keep) =>
        createImageBitmap(await pull(n + '.webp', true), keep ? {} : { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
      const [bv_, lnd_, wy_, d, h_, e, sj, cu_, hn_, sk_, pk_, im_, lo_, mk_, ld_, tu_, vs_, ek_, dz_, tn_, hd_, b0, b3, ...im] = await Promise.all([
        pull('valley.json'),
        pull('land.json'),
        pull('way.json'),
        pull('world.json'),
        pull('history.json'),
        pull('engine.json'),
        pull('sprites.json'),
        pull('culture.json'),
        pull('han.json'),
        pull('strokes.json'),
        pull('packs.json'),
        pull('images.json'),
        pull('lore.json'),
        pull('marks.json'),
        pull('ledger.json'),
        pull('turn.json'),
        pull('verse.json'),
        pull('econ.json'),
        pull('disaster.json'),
        pull('tech.json'),
        bm('hard', 1),
        bm('sp-base', 1),
        bm('sp-3', 1),
        ...NAMES.map((n) => bm(n, n === 'planets')),
      ]);
      NAMES.forEach((n, i) => {
        IM[n] = im[i];
      });
      BV = bv_;
      LND = lnd_;
      // 每條路怎麼走：照真的高低挑最省力的走法。history.json 只說哪兩縣之間有路
      HD.im = hd_;
      WAY = { l: wy_.l, P: wy_.l.map((r, i) => Object.assign([...h_.road[i].slice(0, 2), ...r[5].map((v) => v / 4)], r[4].length ? { sea: r[4] } : {})) };
      D = d;
      H = h_;
      E = e;
      SP = sj;
      CU = cu_;
      IMG_ = im_;
      LO = lo_;
      MK = mk_;
      LD = ld_;
      TU = tu_;
      VSE = vs_;
      EK = ek_;
      DZ = readDZ(dz_);
      TN = readTN(tn_);
      const raw_ = { 'world.json': d, 'history.json': h_, 'disaster.json': dz_, 'tech.json': tn_, 'culture.json': cu_, 'marks.json': mk_, 'turn.json': tu_, 'econ.json': ek_, 'lore.json': lo_ };
      Marks.load(MK);
      HN = hn_;
      // 詩裡用到、地名沒用到的字，接在讀音表後面
      N0 = [...HN.ch].length;
      HN.ch += VSE.h.ch;
      HN.f.push(...VSE.h.f);
      HN.m = HN.m.map((r, i) => r + VSE.h.m[i]);
      for (const k of ['oc', 'mc', 'd']) HN[k].push(...VSE.h[k]);
      [...HN.ch].forEach((x, i) => HI.set(x, i));
      RX = CU.rule.map(([a, b], i) => [new RegExp(a, ['l', 'h'].includes(a) ? 'g' : ''), b]);
      Glyph.load(sk_);
      Glyph.packs(pk_);
      chips();
      st.at = st.base = D.vp - 1;
      SM.base = mips(b0);
      SM[3] = mips(b3);
      {
        // 示範河谷縮成真的大小：3.4 公里，城就放在這一縣原本的位置
        const V = d.valley,
          p = h_.site[d.vp - 1],
          n = (VW = (V.km / EARTH) * 2048),
          k = n / 8192;
        V.x = [p[0] / 16 - ((V.va[0] - 4096) * k) / KX - n / 2, p[1] / 16 - (V.va[1] - 4096) * k - n / 2, n];
      }
      build();
      st.p = H.case;
      IM.night = lights();
      try {
        draw3 = makeGL(gc, IM);
        for (const n of Object.values(TEX)) IM[n]?.close?.();
      } catch (x) {
        console.error(x);
      }
      (async () => {
        for (const k of [2, 1, 0, 4, 5, 6, 7]) {
          try {
            SM[k] = mips(await bm('sp-' + k, 1));
            dirty = true;
          } catch (x) {
            console.error(x);
          }
        }
      })();
      Shire.init({ land: LND, BV, J: () => window.Live?.J, vp: () => D.vp - 1, folks, big, km: (c) => D.P[c].km, sty: (c) => D.P[c].y, snapY: (y) => H.Y[qat(y)], fit: (k, x, y, r, c = X) => fit(k, x, y, r, c), field, PT: () => PT, HSP, HSZ, yard: (c, y) => window.Fate?.core()?.yard(c, y) });
      if (!draw3) gc.style.background = '#3f7f86';
      $('#load').hidden = true;
      if (RuleStore.now()) $('#rb').hidden = false;
      $('#rb').onclick = () => Shell.book('desk');
      new ResizeObserver(() => {
        size();
        engine();
      }).observe(wrap);
      new IntersectionObserver(([x]) => {
        vis = x.isIntersecting;
      }).observe(wrap);
      Object.assign(cam, STEP[0][3]());
      M = tf();
      sync();
      engine();
      histUI();
      window.Shell?.init();
      window.Live?.init();
      window.Live?.load(raw_);
      requestAnimationFrame(frame);
      {
        // 其他時代的板面等閒下來再畫，拖時間時才不會頓
        let i = 0;
        const next = () => {
          if (i < 8) {
            Skin.get(i++);
            setTimeout(next, 120);
          }
        };
        setTimeout(next, 900);
        // 考古字形檔比較大，地圖先出來再補
        pull('ancient.json')
          .then((a) => {
            Glyph.relics(a);
            LC.clear();
            dirty = true;
            if (st.sel) card();
            document.dispatchEvent(new Event('relics'));
          })
          .catch(() => {});
      }
      {
        const T_ = [
          ...new Set(
            D.P.map((p) => p.n).join('') +
              Object.values(H.pol)
                .map((p) => p.n.map((q) => q[1]).join(''))
                .join(''),
          ),
        ].join('');
        for (const f of ['700 20px "Noto Serif TC"', '700 20px "Noto Sans TC"', '400 20px "Noto Sans TC"'])
          document.fonts.load(f, T_).finally(() => {
            LC.clear();
            dirty = true;
          });
      }
      document.fonts
        .load(
          `700 20px "LXGW WenKai TC"`,
          Object.values(H.pol)
            .map((p) => p.n.map((q) => q[1]).join(''))
            .join('') +
            EV()
              .map((e) => e[1])
              .join('') +
            LOOK.map((l) => l[0]).join('') +
            H.tech.map((t) => t.n).join('') +
            D.P.map((p) => p.n).join('') +
            D.star.P.map((p) => p[3]).join('') +
            D.N.map((n) => n[0]).join('') +
            BODY.map((b) => b.n).join('') +
            SOWN.join('') +
            '太陽系液態水帶急報件消息至少年光水糧界氧上渡下漢洪峰暴雨第日擬築堤線村鎮城都太平洋印度洋',
        )
        .finally(() => {
          LC.clear();
          dirty = true;
        });
    } catch (x) {
      console.error(x);
      if (RuleStore.now()) {
        // 改過的那一版畫不出來，就換回原本
        $('#load').textContent = '改過的那一版畫不出來，換回原本';
        await RuleStore.clear();
        setTimeout(() => location.reload(), 900);
        return;
      }
      $('#load').textContent = '地圖資料沒有載入，請重新整理。';
    }
  })();
  addEventListener('resize', () => engine());
  /** 先換一下看法，做完換回來：同一張卡可以一次看好幾種 */
  const withSt = (o, f) => {
    const k = {};
    for (const i in o) ((k[i] = st[i]), (st[i] = o[i]));
    const t = TR;
    try {
      return f();
    } finally {
      Object.assign(st, k);
      TR = t;
    }
  };
  window.__map = {
    /** 這一點是哪一塊地；還沒放大到鄉里就是 -1。編號和 3D 地形相同 */
    lotAt: (x, y) => {
      if (cam.s <= DEEP || shc < 0) return -1;
      M = tf();
      if (inV()) {
        AN = null;
        const [a, b] = toV(x, y);
        X.setTransform(1, 0, 0, 1, 0, 0);
        const i = G.plot.findIndex((p) => X.isPointInPath(p, a, b, 'evenodd'));
        if (i >= 0) return i;
      }
      const e = Shire.ents.get(shc);
      if (!e?.P) return -1;
      const k = ppm(),
        o = spotOf(shc);
      return Shire.lotAt(e, (x - o[0]) / k, (y - o[1]) / k);
    },
    here: () => (cam.s > DEEP ? shc : -1),
    ways: () => WAY,
    vst: () => vst(),
    tombs: () => vst().T,
    lookLot: (i) => {
      const c = G.bm.plots[i].c,
        [u, v] = G.vat(BU(c[0]), BU(c[1]));
      shc = D.vp - 1;
      fly({ s: 6.45, u, v });
    },
    pickLot: (i) => {
      st.sel = (shc < 0 || shc === D.vp - 1) && i < G.plot.length ? { k: 'v', id: i } : { k: 'l', id: i, c: shc };
      card();
      dirty = true;
    },
    lotName: (i) => (!Shire.ents.get(shc)?.P || (shc === D.vp - 1 && i < G.plot.length) ? `${lotName(i)} ${String(i + 1).padStart(3, '0')}` : Shire.about(Shire.ents.get(shc), i).t),
    get vp() {
      return D.vp - 1;
    },
    /** 全縣的外形，公里，以這一縣的中心當原點 */
    rimOf: (c) => {
      const p = D.P[c],
        k = 40030 / 2048 / 16,
        cs = Math.cos((0.5 - p.x[1] / 16384) * Math.PI);
      return { r: G.prov[c].r.map((r) => r.map((v, i) => Math.round((i % 2 ? v - p.x[1] : (v - p.x[0]) * cs) * k * 10) / 10)) };
    },
    // 給 shell.js：視窗要讀的東西。都只讀
    withSt,
    redraw: () => (dirty = true),
    provAt,
    personAt,
    rows: (c, o) => withSt(o, () => card($('#card'), { k: 'p', id: c + 1 }, 1)),
    cardlet: (box, c, o) => withSt(o, () => card(box, { k: 'p', id: c + 1 })),
    traceIn: (box, c, m, o = {}) => withSt(o, () => trace(c, m, box)),
    crest: (cv, c, o, s = 40) => {
      const q = Math.min(2, devicePixelRatio || 1);
      cv.width = s * q;
      cv.height = s * 1.16 * q;
      const X0 = X;
      X = cv.getContext('2d');
      X.scale(q, q);
      const t = c >= 0 ? tbi(c, Q()) : -1;
      if (o) shield(s / 2, s * 0.55, s * 0.4, o, 1);
      else if (t >= 0) totem(s / 2, s * 0.56, s * 0.38, t, Q());
      X = X0;
    },
    lookOf: (k) => (k < 0 ? ['採集營地', '#6d6a58'] : LOOK[k]),
    lensOf: () => Object.entries(LENS).map(([k, v]) => [k, v[0], v[1]]),
    adj: (c) => G.adj[c] || [],
    ev: () => EV(),
    qat,
    yname: (y) => yname(y),
    pname,
    color: (o) => RC[o],
    vista,
    goP: (c, s) => {
      st.sel = { k: 'p', id: c + 1 };
      const p = H.site[c];
      fly({ s: Math.max(s || Math.max(cam.s, 4.7), smin()), u: p[0] / T16, v: (p[1] / T16) * 2 });
      card();
    },
    known: (c) => !st.role || known(c + 1),
    toast,
    guideOpen: (i = 0) => {
      st.guide = true;
      go(i);
    },
    home: () => (st.role ? flyHome(5) : fly({ s: 4, ...HOME })),
    nudge,
    step: () => STEP.length,
    // 給 live.js：同一張地圖、同一個時間，只多了一個人
    hold: (v) => {
      vis = !v;
      dirty = true;
    },
    year: () => YR(),
    fortRows,
    q: () => Q(),
    setP,
    near: (c, dx = 0) => {
      const s = Math.max(4.9, smin());
      fly({ s, u: H.site[c][0] / T16 - dx / (wpx(s) * KX), v: (H.site[c][1] / T16) * 2 });
    },
    jump: (c, y) => {
      st.mine = 0;
      st.role = 0;
      st.mode = 'year';
      st.sel = null;
      seat();
      setP(qat(y));
      sync();
      fly({ s: 5, u: H.site[c][0] / T16, v: (H.site[c][1] / T16) * 2 });
    },
    spot: (c) => {
      const p = P2(H.site[c][0], H.site[c][1]);
      return p[2] > 0 && p[0] > -40 && p[1] > -40 && p[0] < w + 40 && p[1] < h + 60 ? p : null;
    },
    person: (c, r, y) => {
      const S = snap(qat(y)),
        o = S.own[c],
        a = r === 1 && o ? H.pol[o].cap - 1 : c;
      return People.person(a, r, y, { look: S.k[a], sty: D.P[a].y, fam: CU.F[a] > 0, col: r === 1 && o ? RC[o] : undefined });
    },
    hud: () => {
      hudK = '';
      hud();
      drawHist();
    },
    hits: () => HT,
    cam,
    st,
    ez,
    go,
    sync,
    fly,
    P2,
    inv,
    tf: () => (M = tf()),
    cpu: () => {
      const d = draw3;
      draw3 = null;
      paint(performance.now());
      draw3 = d;
    },
    paint: () => {
      dirty = true;
    },
    flood,
    spr,
    fit,
    snap,
    hist: () => H,
    sheets: () => Object.keys(SM),
    me,
    setRole,
    imgv,
    pst,
    civ,
    civs,
    roots,
    trace,
    why,
    folk,
    fast,
    folks,
    big,
    chips,
    im: () => IMG_,
    lo: () => LO,
    mk: () => MK,
    ld: () => LD,
    vs: () => VSE,
    tu: () => TU,
    ek: () => EK,
    dz: () => DZ,
    tn: () => TN,
    tn0: () => TN0 || TN,
    tks,
    tkE,
    tkS,
    tkSay,
    tkEvT,
    tkOld,
    tkGo,
    tkStep,
    treeOpen,
    treeDraw,
    treePick,
    treeShut,
    techRows,
    traceTech,
    tkAt,
    used,
    tstate,
    lossMap: () => LOSS,
    dentZ,
    techZ,
    zPop,
    zTop,
    zK,
    zWhy,
    zSay,
    zGo,
    zWin,
    hazRows,
    zbin,
    tradeZ,
    moodZ,
    rlmZ,
    lostZ,
    dynZ,
    dyn,
    endD,
    useDZ,
    dz0: () => DZ0 || DZ,
    zN,
    readDZ,
    names: () => D.P.map((p) => p.n),
    stgE,
    monE,
    trdM,
    monN,
    monU,
    monW,
    worE,
    madeE,
    lgeE,
    lgN,
    tms,
    lgOf,
    lgUnits,
    unitN,
    whyG,
    whyS,
    whyMo,
    whyV,
    headV,
    grE,
    matE,
    coinE,
    skE,
    smE,
    loadE,
    gnE,
    swapT,
    parity,
    sg3,
    folks,
    lname,
    langAt,
    biAt,
    econRows,
    tongueRows,
    traceEcon,
    traceTongue,
    MNC,
    ECC,
    scr,
    bothAt,
    kindAt,
    vrow,
    vsay,
    vlev,
    vstate,
    vwhy,
    whyTurn,
    headT,
    signT,
    accent,
    traceVerse,
    traceTurn,
    KC,
    KN,
    VC,
    VCN,
    FN,
    bare,
    qOf,
    rdOf: rd,
    years: () => H.Y,
    used,
    cardNow: () => card(),
    yq: (y) => H.Y.indexOf(y),
    stg,
    tv,
    ldAt,
    whyL,
    needL,
    deal,
    tablet,
    traceLedger,
    ranks: (q) => ranks(snap(q)),
    cs,
    ep,
    raw,
    picsOf,
    tbi,
    old,
    tribes,
    tbN,
    tbP,
    tbC,
    tbW,
    endT,
    whyM,
    rootOf,
    sayPl,
    traceMark,
    totem,
    cn,
    cnAt,
    cnl,
    shAt,
    bornNamed,
    livingNamed,
    gens,
    whyP,
    tpk,
    leftP,
    leftOf,
    snapS: () => snap(),
    told,
    telling,
    tellTo,
    rootsT,
    traceTale,
    faiths,
    culOf,
    nearOf,
    coreOf,
    trait,
    bond,
    kin,
    likes,
    bcolr,
    ccol,
    fnm,
    cuN,
    lvOf,
    LVC,
    days,
    words,
    rd,
    hs,
    spell,
    han: () => HN,
    loan,
    script,
    cult,
    lname,
    local,
    refq,
    gapOf,
    writ,
    legible,
    wtext,
    setMine,
    mean,
    borrowed,
    issues,
    smin,
    KM,
    nknown,
    hist2: (p) => setP(p),
    who,
    cu: () => CU,
    get D() {
      return D;
    },
  };
}
