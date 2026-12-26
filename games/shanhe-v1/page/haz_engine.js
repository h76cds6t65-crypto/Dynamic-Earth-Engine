/* 天災機制：和 disaster_engine_candidate.py 逐步相同。給世界檔、一組數字、種子，算出七千年的大災和影響 */
((root) => {
  const X = root.Haz,
    P = X.P,
    fl = Math.floor,
    mn = Math.min,
    mx = Math.max,
    KK = Object.keys(X.CUT_ORDER || { quake: 0, wave: 0, slide: 0, erupt: 0, cold: 0, storm: 0, flood: 0, drought: 0, locust: 0, plague: 0, fire: 0, solar: 0 }),
    KI = Object.fromEntries(KK.map((k, i) => [k, i])),
    GK = Object.keys(X.GD),
    SEED = 35,
    STD = new Set(['brick']),
    DIALS = {"quake": ["地震次數", 1000, 0, 5000, "千分比", "多久震一次"], "big": ["大地震的比例", 1000, 500, 1500, "千分比", "越大，八級以上的越多"], "erupt": ["火山次數", 1000, 0, 5000, "千分比", "多久噴一次"], "storm": ["颱風次數", 1000, 0, 4000, "千分比", "一年幾個掃過來"], "wind": ["颱風強度", 1000, 500, 1400, "千分比", "風速乘幾倍"], "flood": ["決堤次數", 1000, 0, 5000, "千分比", "大河多久決一次"], "drought": ["乾旱次數", 1000, 0, 4000, "千分比", "多久旱一次"], "plague": ["瘟疫次數", 1000, 0, 4000, "千分比", "多久流行一次"], "solar": ["太陽風暴次數", 1000, 0, 5000, "千分比", "多久一次"], "warm": ["多暖幾度", 0, -20, 60, "十分之一度", "1900 年以後再多暖多少"], "house": ["房子多容易倒", 1000, 0, 3000, "千分比", "越大，地震壓死越多人"], "dyke": ["堤防多容易破", 1000, 0, 3000, "千分比", "越大，淹死越多人"], "alarm": ["警報漏掉多少", 1000, 0, 3000, "千分比", "越大，颱風、海嘯、火山死越多人"], "germ": ["病有多兇", 1000, 0, 2500, "千分比", "越大，瘟疫死越多人"], "store": ["存糧", 1000, 0, 4000, "千分比", "倉裡的糧"], "haul": ["運糧", 1000, 0, 4000, "千分比", "災時運得進多少"], "trade": ["平常的買賣", 1000, 100, 3000, "千分比", "越多，救得快，瘟疫也傳得遠"], "relief": ["官府賑災", 1000, 0, 3000, "千分比", "國庫願意拿出多少"], "tax": ["稅", 1000, 500, 2000, "千分比", "重稅國庫滿，民心低"], "tough": ["國家多耐得住", 1000, 200, 5000, "千分比", "越大，越不容易倒"], "heal": ["人口補回來多快", 1000, 200, 4000, "千分比", "越大，越快"], "ahead": ["防災技術提早幾年", 0, -1000, 1000, "年", "負數是延後"]},
    NAMES = "靖熙祥嘉寧康昌隆延景承啟弘德通建定貞豐盛朔桓湛彥衡岳澄翊徽瀚榮裕穆慶徵璟毓睿曜霖琮紹沛淳頤謙篤崇儀宣敬肅憲懿章",
    SLOT = {"quake": 60, "erupt": 2, "storm": 12, "flood": 30, "drought": 4, "plague": 1, "solar": 1},
    RATE = {"e5": 29, "e6": 8, "e7": 1, "storm": 4000, "drought": 200, "plague": 16, "solar": 7},
    LUCK = [350, 500, 700, 900, 1100, 1500, 2200, 3500],
    BIG = [1000, 10000, 100000, 1000000],
    U = 4294967296;
  const mix = (h, v) => {
      h = Math.imul(h ^ v, 0x9e3779b1) >>> 0;
      h = Math.imul(h ^ (h >>> 15), 0x85ebca77) >>> 0;
      return (h ^ (h >>> 13)) >>> 0;
    },
    key = (...a) => {
      let h = 0x2545f491;
      for (const v of a) h = mix(h, v);
      return h;
    },
    num = (v) => {
      if (v < 100) return v;
      const p = 10 ** (String(v).length - 2);
      return fl((v + fl(p / 2)) / p) * p;
    },
    ch = (v) => String.fromCharCode(35 + mx(0, mn(89, v))),
    ch2 = (v) => ((v = mx(0, mn(8099, v))), ch(fl(v / 90)) + ch(v % 90)),
    o1 = (s, i) => s.charCodeAt(i) - 35,
    o2 = (s, i) => (s.charCodeAt(i) - 35) * 90 + s.charCodeAt(i + 1) - 35,
    oN = (s, i) => {
      const v = o2(s, i);
      return v < 100 ? v : (100 + ((v - 100) % 900)) * 10 ** fl((v - 100) / 900);
    },
    // 取最大、最小：同分的時候挑前面的
    best = (L, f) => {
      let b, m = -Infinity;
      for (const x of L) {
        const v = f(x);
        if (v > m) (m = v), (b = x);
      }
      return b;
    },
    sum = (L, f) => {
      let s = 0;
      for (const x of L) s += f(x);
      return s;
    },
    num_ = (a, b) => a - b,
    range = (n) => Array.from({ length: n }, (_, i) => i),
    round = (v) => {
      const r = Math.round(v);
      return Math.abs(v % 1) === 0.5 && r % 2 ? r - 1 : r;
    };
  const dials = (d = {}) => {
    const o = {};
    for (const k in DIALS) o[k] = DIALS[k][1];
    for (const k in d) {
      if (!(k in DIALS)) throw new Error('不認得的數字：' + k);
      if (!Number.isInteger(d[k]) || d[k] < DIALS[k][2] || d[k] > DIALS[k][3]) throw new Error(DIALS[k][0] + '超出範圍');
      o[k] = d[k];
    }
    return o;
  };
  const km = (a, b) => {
      const x = a[0] - b[0],
        y = a[1] - b[1],
        z = a[2] - b[2];
      return fl(fl(Math.sqrt(x * x + y * y + z * z)) / 10);
    },
    near2 = (p, S) => {
      let m = Infinity;
      for (const s of S) {
        const x = s[0] - p[0],
          y = s[1] - p[1],
          z = s[2] - p[2],
          v = x * x + y * y + z * z;
        if (v < m) m = v;
      }
      return m;
    },
    find = (cum, v) => {
      let a = 0,
        b = cum.length - 1;
      while (a < b) {
        const m = (a + b) >> 1;
        if (cum[m] > v) b = m;
        else a = m + 1;
      }
      return a;
    };
  class World {
    constructor(W) {
      this.W = W;
      this.Y = W.Y;
      this.mask = Uint8Array.from(atob(W.mask.d), (c) => c.charCodeAt(0));
      const n = (this.n = W.pt.length),
        N = range(n);
      this.N = N;
      this.nq = W.Y.length;
      this.B = W.B.map((s) => N.map((c) => oN(s, c * 2)));
      this.T = W.T.map((s) => N.map((c) => oN(s, c * 2)));
      this.lk = W.lk.map((s) => [...s].map((a) => +a * 100));
      this.nb = N.map(() => []);
      for (let i = 0; i < W.ed.length; i += 3) {
        const [a, b, k] = W.ed.slice(i, i + 3);
        this.nb[a].push([b, k, i / 3]);
        this.nb[b].push([a, k, i / 3]);
      }
      this.S = range(32768).map((i) => round(Math.sin((i * Math.PI) / 16384) * 1000000));
      this.D10 = range(1200).map((k) => fl((6931 * X.lg(k * k + 225)) / 100000));
      this.DEC = range(500).map((d) => (d <= 45 ? 1000 : round(1000 * (45 / d) ** 0.62)));
      this.P = W.pt.map((p) => {
        const o = [];
        for (let i = 0; i < p.length; i += 2) o.push(this.xyz(p[i], p[i + 1]));
        return o;
      });
      this.rad = this.P.map((p) => mx(...p.map((q) => km(p[0], q))));
      this.co = W.co;
      this.onr = N.map(() => []);
      W.riv.forEach((r, i) => r[2].forEach((c, k) => this.onr[c].push([i, k])));
      this.cell = [];
      for (let i = 0; i < W.cell.length; i += 7) this.cell.push(W.cell.slice(i, i + 7));
      let t = 0;
      this.cum = this.cell.map((c) => (t += c[6]));
      this.own = W.own.map((o) => {
        const v = [];
        let j = 0,
          cur = 0;
        for (let q = 0; q < this.nq; q++) {
          while (j < o.length && o[j] <= q) (cur = o[j + 1]), (j += 2);
          v.push(cur);
        }
        return v;
      });
      this.pol = W.pol;
      this.RK = Object.keys(W.pol).map(Number).sort(num_);
      t = 0;
      this.dw = this.co.map((c) => (t += c[9]));
      this.prof = new Map();
      this.nearc = new Map();
    }
    xyz(x, y) {
      const S = this.S;
      x = ((x % 32768) + 32768) % 32768;
      y = mx(0, mn(16384, y));
      const m = (v) => ((v % 32768) + 32768) % 32768,
        cl = S[m(16384 - y)],
        g = (v) => fl((fl((cl * v) / 1000000) * 63710) / 1000000);
      return [g(S[m(x - 8192)]), g(S[m(x - 16384)]), fl((S[m(8192 - y)] * 63710) / 1000000)];
    }
    sea(x, y) {
      const { w, h, s, lo0, la0 } = this.W.mask,
        d = this.mask,
        i = Math.trunc((90 - (y / 16384) * 180 - la0) / s),
        j = Math.trunc(((x / 32768) * 360 - 180 - lo0) / s);
      if (!(i >= 0 && i < h && j >= 0 && j < w)) return 1;
      const k = i * w + j;
      return (d[k >> 3] >> (7 - (k & 7))) & 1;
    }
  }
  class Run {
    constructor(world, cfg = {}) {
      const w = (this.w = world),
        n = w.n,
        Y = w.Y,
        Z = (v) => new Array(n).fill(v);
      this.d = dials(cfg.dial);
      this.seed = cfg.seed ?? SEED;
      this.off = new Set(cfg.off || []);
      this.K = cfg.clim?.L?.length ? cfg.clim : null; // 改過的氣候（climate_core.js 的 Climate）。沒有就是原本的樣子
      this.kq = [null, null, 1000, 1000];
      this.y0 = Y[0];
      this.y1 = Y[w.nq - 1];
      this.y = this.y0;
      this.q = 0;
      this.m = Z(1000);
      this.my = Z(this.y0);
      this.ml = Z(0);
      this.t = Z(1000);
      this.ty = Z(this.y0);
      this.tl = Z(0);
      this.MS = Z('');
      this.TS = Z('');
      this.imm = Z(0);
      this.imy = Z(this.y0);
      this.lost = Z(null).map(() => [0, 0]);
      this.LO = [];
      this.LOG = [];
      this.MV = [];
      this.ST = [];
      this.BL = [];
      this.R = {};
      this.wait = new Map();
      this.tiny = {};
      this.cnt = {};
      this.mood = Object.fromEntries(w.RK.map((r) => [r, '']));
      this.REBUILD = P.REBUILD;
      this.S = w.W.tw && !this.off.has('tech') ? new root.HazTech.Tech(this, cfg.tech, cfg.tseed ?? (this.seed === SEED ? root.HazTech.SEED : this.seed), this.off, cfg.hard) : null;
      this.tch = this.S ? null : w.N.map((c) => this._tech(c));
      this.E = {};
      this.aid = {};
      const b = fl((w.W.b * 1000) / this.d.big) / 1000;
      this.G = [...new Array(65).fill(0), ...range(31).map((i) => round(10 ** ((-b * i) / 10) * 1000000000))];
      this.RL = [];
      this.RC = [];
      let a = 0;
      w.W.riv.forEach((r, i) =>
        r[2].forEach((c, k) => {
          if (w.co[c][4] >= 200)
            for (const s of [1, 2, 3]) {
              const v = X.levee(s, r[1], 1000, 0);
              if (v) (a += v), this.RL.push([i, k, s, v]), this.RC.push(a);
            }
        })
      );
      this.RT = a;
      for (const v of [...(this.off.has('cast') ? [] : w.W.cast), ...(cfg.add || [])]) this.put(mx(this.y0, v.y) || 1, { ...v, cast: v.cast || 'mine' });
    }
    put(y, e) {
      this.wait.has(y) ? this.wait.get(y).push(e) : this.wait.set(y, [e]);
    }
    take(y) {
      const L = this.wait.get(y) || [];
      this.wait.delete(y);
      return L;
    }
    warm(y) {
      return mx(-2000, mn(8000, y < 1900 ? 0 : mn(2500, fl(((y - 1900) * 1200) / 126)) + fl((this.d.warm * 100 * mn(126, y - 1900)) / 126)) + (this.K ? this.K.world(y) : 0));
    }
    _tech(c) {
      const w = this.w,
        a = this.d.ahead,
        cut = new Set([this.y0 - 9999]),
        on = {};
      for (const k in w.W.tech) {
        const v = w.W.tech[k];
        on[k] = v[c] < 9000 ? [[v[c] - a, 1099511627776]] : [];
        for (const [t, i, p, q] of w.W.loss) if (t === k && i === c) on[k] = on[k].flatMap(([s, e]) => [[s, mn(e, p)], [mx(s, q), e]].filter((z) => z[0] < z[1]));
      }
      on.frame = on.electric.filter(([s, e]) => s + P.REBUILD < e).map(([s, e]) => [s + P.REBUILD, e]);
      for (const k in on) for (const [s, e] of on[k]) cut.add(s), cut.add(e);
      return [...cut].sort(num_).map((y) => {
        const t = new Set(Object.keys(on).filter((k) => on[k].some(([s, e]) => s <= y && y < e)));
        if (t.has('brick') && w.co[c][0] >= 700) t.add('wood');
        if (t.has('brick') && w.co[c][0] < 580) t.add('earth');
        return [y, t];
      });
    }
    tech(c) {
      if (this.S) return this.S.tags[c];
      const a = this.tch[c];
      let i = a.length - 1;
      while (a[i][0] > this.y) i--;
      return a[i][1];
    }
    gt(t) {
      return this.off.has('guard') ? new Set(['brick', 'wood', 'earth'].filter((k) => t.has(k))) : t;
    }
    /** 改過的氣候：這十年每一縣旱和水的機會是平常的幾倍，還有最大的那一個 */
    risk(y) {
      const a = fl(y / 10);
      if (this.kq[0] !== a) {
        const v = this.w.N.map((c) => [this.K.dry(c, a * 10), this.K.wet(c, a * 10)]);
        this.kq = [a, v, v.reduce((m, x) => mx(m, x[0]), 1000), v.reduce((m, x) => mx(m, x[1]), 1000)];
      }
      return this.kq;
    }
    base(c) {
      const v = this.base0(c);
      return this.K ? mx(1, fl((v * this.K.food(c, this.y)) / 1000)) : v;
    }
    base0(c) {
      const { w, q, y } = this;
      if (q >= w.nq - 1) return mx(1, w.B[q][c]);
      const a = w.B[q][c],
        b = w.B[q + 1][c];
      return mx(1, a + fl(((b - a) * (y - w.Y[q])) / (w.Y[q + 1] - w.Y[q])));
    }
    now(c) {
      const k = fl((this.y - this.my[c]) / 5);
      if (k > 0) {
        const h = this.d.heal;
        this.m[c] = X.heal(this.m[c], k * 5, this.ml[c], fl((P.HEAL * 1000) / h), fl((P.HEAL_HUB * 1000) / h));
        this.my[c] += k * 5;
      }
      return this.m[c];
    }
    tr(c) {
      const k = fl((this.y - this.ty[c]) / 5);
      if (k > 0) {
        this.t[c] = X.mend(this.t[c], k * 5, this.tl[c]);
        this.ty[c] += k * 5;
      }
      return this.t[c];
    }
    setm(c, v) {
      const l = fl((this.w.lk[this.q][c] * (500 + fl(this.tr(c) / 2))) / 1000);
      this.m[c] = mx(20, mn(1500, v));
      this.my[c] = this.y;
      this.ml[c] = fl(l / 100) * 100;
      this.MS[c] += ch2(this.y + 4000) + ch2(this.m[c]) + ch(fl(l / 100));
    }
    sett(c, v) {
      if (this.off.has('trade')) return;
      this.t[c] = mx(50, mn(1000, v));
      this.ty[c] = this.y;
      this.tl[c] = this.w.lk[this.q][c];
      this.TS[c] += ch2(this.y + 4000) + ch2(this.t[c]) + ch(fl(this.tl[c] / 100));
    }
    people(c) {
      return mx(1, fl((this.base(c) * this.now(c)) / 1000));
    }
    realm(c) {
      const r = this.w.own[c][this.q],
        l = this.lost[c];
      return l[1] === r && this.y < l[0] ? 0 : r;
    }
    edge(i) {
      if (this.E.q !== this.q) {
        const s = this.w.W.E[this.q],
          V = this.w.W.EV;
        const v = new Array(s.length);
        for (let j = 0; j < v.length; j++) v[j] = V[s.charCodeAt(j) - 35];
        this.E = { q: this.q, v };
      }
      return this.E.v[i];
    }
    safe(c, bad) {
      let t = 0,
        b = 0;
      for (const [j, , i] of this.w.nb[c]) {
        const v = this.edge(i);
        t += v;
        if (bad.has(j)) b += v;
      }
      return t ? 1000 - fl((1000 * b) / t) : 0;
    }
    helped() {
      if (!(this.q in this.aid)) {
        const y = this.y;
        this.y = this.w.Y[this.q];
        this.aid[this.q] = fl(sum(this.w.N, (c) => 400 * this.tech(c).has('electric') + 300 * this.tech(c).has('net')) / this.w.n);
        this.y = y;
      }
      return this.off.has('guard') ? 0 : this.aid[this.q];
    }
    found(r, luck) {
      const p = this.R[r],
        k = p ? p.k + 1 : 1;
      this.R[r] = { k, since: this.y, order: 700 + (luck % 200), pot: 300, down: 0, hurt: [], cs: [], who: (r * 17 + k * 7) % NAMES.length };
    }
    fall(r, why, ref, till, dead = 0) {
      const s = this.R[r];
      this.ST.push([r, s.k, s.since, this.y, why, ref, till, num(dead), s.order, s.pot, s.who]);
      s.down = till;
    }
    hold(r, a = 0) {
      return this.w.W.hold.some(([i, b, e]) => i === r && b - a <= this.y && this.y < e);
    }
    govern(y) {
      const { w, q } = this,
        base = {},
        NO = 1073741824;
      for (const c of w.N) {
        const r = w.own[c][q];
        if (r) (base[r] ??= []).push(c);
      }
      const ks = (o) => Object.keys(o).map(Number).sort(num_);
      for (const r of ks(this.R)) if (!(r in base) && this.R[r].down === 0) this.fall(r, 9, -1, NO);
      for (const r of ks(base)) {
        const cs = base[r],
          u = key(this.seed, 8, y, r);
        let s = this.R[r];
        if (!s || (s.down && y >= s.down) || s.down === NO) {
          this.found(r, u >>> 8);
          s = this.R[r];
        }
        if (s.down) continue;
        const own = (s.cs = cs.filter((c) => this.realm(c)));
        if (!own.length) continue;
        let P_ = 0,
          usual = 0,
          hit = 0;
        for (const c of own) {
          const v = fl((this.base(c) * this.now(c)) / 1000);
          P_ += v;
          hit += fl((v * this.tr(c)) / 1000);
        }
        for (const c of cs) usual += this.K ? fl((this.base0(c) * this.K.wont(c, y)) / 1000) : this.base(c);
        let got = fl((X.income(P_, usual, fl((1000 * hit) / mx(1, P_))) * this.d.tax) / 1000);
        if (this.off.has('state')) got = 1000;
        s.pot = X.purse(s.pot, got, 5);
        const age = y - s.since;
        s.order = X.calm(s.order, age, s.pot, this.d.tax);
        const cap = w.pol[r][1] - 1;
        if (this.hold(r)) continue;
        if (fl(((u % 1000000) * this.d.tough) / 1000) < X.topple(s.order, age, this.tech(cap).has('electric'))) {
          const hurt = s.hurt.filter((h) => y - h[0] <= 25),
            tot = sum(hurt, (h) => h[1]),
            top = hurt.length ? best(hurt, (h) => h[1]) : null,
            why = top && tot >= 90 ? 1 : s.pot < 0 ? 2 : 0;
          let [n_, die, left] = X.ruin(s.order, key(u, 1) % 1000);
          const nxt = mn(NO, ...w.W.hold.filter(([a, b]) => a === r && b > y).map((v) => v[1]));
          n_ = mn(n_, mx(0, nxt - 25 - y));
          let dead = 0;
          if (n_ >= 5) {
            for (const c of own) {
              const f = fl((die * (600 + (key(u, 2, c) % 800))) / 1000);
              const N = this.people(c);
              dead += fl((N * f) / 1000);
              this.sett(c, fl((this.tr(c) * left) / 1000));
              if (this.S) this.S.hit(c, 'war', fl((N * f) / 1000), 0, N, mn(1000, fl(((1000 - left) * (c === cap ? 1400 : 1000)) / 1000)), this.ST.length);
              if (f >= 8) this.setm(c, fl((this.now(c) * (1000 - f)) / 1000));
            }
            const D = new Map(own.map((c) => [c, km(w.P[c][0], w.P[cap][0])])),
              far = [...own].sort((a, b) => D.get(a) - D.get(b) || a - b);
            far.forEach((c, i) => this.lose(c, y + n_ + (i * 2 < far.length ? 0 : 5 * (key(u, 3, c) % 7)), r, -2 - this.ST.length));
          }
          this.fall(r, why, why === 1 ? top[2] : -1, n_ >= 5 ? y + n_ : y, dead);
          if (n_ < 5) this.found(r, u >>> 8);
        }
      }
    }
    snap() {
      if (this.S) this.S.snap();
      const { w, q } = this,
        NO = 1073741824,
        there = new Set(w.N.map((c) => w.own[c][q]));
      for (const r of w.RK) {
        const s = this.R[r];
        this.mood[r] += !there.has(r) || (s && s.down && s.down !== NO) ? '  ' : !s || s.down ? ch(66) + ch(36) : ch(fl(s.order / 12)) + ch(fl((s.pot + 1500) / 50));
      }
      let a = 0,
        b = 0,
        t = 0,
        u = 0;
      for (const c of w.N) {
        const v = this.base0(c);
        a += v;
        b += fl(((this.K ? this.base(c) : v) * this.now(c)) / 1000);
        t += w.T[q][c];
        u += fl((w.T[q][c] * this.tr(c)) / 1000);
      }
      const k = sum(w.N, (c) => +(w.own[c][q] > 0));
      this.now_.push([fl((1000 * b) / a), fl((1000 * u) / mx(1, t)), k ? fl((1000 * sum(w.N, (c) => +(this.realm(c) > 0))) / k) : 0]);
    }
    lose(c, till, r, ref) {
      if (till > this.y && !this.off.has('state')) {
        this.lost[c] = [till, r];
        this.LO.push([c, this.y, till, r, ref]);
      }
    }
    settle(e, hits, ref) {
      const { w, y } = this,
        i = this.LOG.length,
        cs = [...hits.keys()].sort(num_),
        bad = new Set(cs.filter((c) => sum(hits.get(c)[0], (v) => v[1]) >= 1000 || hits.get(c)[1] >= 20)),
        rec = [],
        out = [],
        room = new Map(),
        loss = {};
      for (const c of cs) {
        const [parts, go_, how, off, dmg, hard] = hits.get(c),
          N = this.people(c);
        let left = N;
        for (const [, v] of parts) left -= mn(left, fl((left * v) / 100000));
        const dead = N - left;
        let per = fl((fl((left * go_) / 1000) * (1000 - P.BACK)) / 1000);
        if (per) {
          let ring = w.W.adj[c].filter((j) => !bad.has(j));
          if (!ring.length) ring = [...new Set(w.W.adj[c].flatMap((j) => w.W.adj[j]))].filter((j) => !bad.has(j) && j !== c).sort(num_);
          const rs = ring.map((j) => {
            if (!room.has(j)) room.set(j, fl((this.people(j) * P.ROOM) / 1000));
            return [j, room.get(j)];
          });
          rs.sort((a, b) => b[1] - a[1] || a[0] - b[0]);
          let l = per;
          for (const [j, r] of rs) {
            const t = mn(l, mx(0, r));
            if (t) {
              l -= t;
              room.set(j, room.get(j) - t);
              out.push([j, t, c]);
            }
          }
          per -= l;
        }
        const cut = X.cut(e.k, hard);
        rec.push([c, N, dead, per, how, off, dmg, cut]);
        const r = this.realm(c);
        if (r) {
          const a = (loss[r] ??= [0, 0]);
          a[0] += dead;
          a[1] += per;
        }
        if (this.S && (dead || per || hard >= 100)) this.S.hit(c, e.k, dead, per, N, hard, i);
        const chg = fl((1000 * (dead + per)) / N);
        if (chg >= 8) this.setm(c, fl((this.now(c) * (1000 - chg)) / 1000));
        if (cut >= 20) this.sett(c, fl((this.tr(c) * (1000 - cut)) / 1000));
      }
      const src = new Map(rec.map((h) => [h[0], h[1]]));
      for (const [j, v, c] of out) {
        if (this.S) this.S.move(c, j, v, src.get(c));
        const s = fl((1000 * v) / this.people(j));
        if (s >= 8) this.setm(j, this.now(j) + mx(1, fl((this.now(j) * s) / 1000)));
        if (s >= 5) this.MV.push([y, c, j, s, i]);
      }
      this.blame(i, loss, e.fed || {});
      for (const [c, N, dead] of rec) {
        const r = this.realm(c),
          s = this.R[r];
        if (r && s && dead * 1000 >= N * 80 && s.order < 640 && c !== w.pol[r][1] - 1 && key(e.key, 9, c) % 1000 < 700 - s.order && !this.hold(r, 60)) this.lose(c, y + 5 + 5 * (key(e.key, 10, c) % 12), r, i);
      }
      this.count(e.k, sum(rec, (h) => h[2]));
      this.LOG.push({ ...e, hit: rec, ref });
      return i;
    }
    blame(i, loss, fed) {
      if (this.off.has('state')) return;
      for (const r of [...new Set([...Object.keys(loss), ...Object.keys(fed)])].map(Number).sort(num_)) {
        const s = this.R[r];
        if (!s || s.down || !s.cs.length) continue;
        const P_ = sum(s.cs, (c) => this.people(c)),
          v = X.anger(fl((1000 * (loss[r]?.[0] ?? 0)) / mx(1, P_)), fed[r] ?? 0);
        if (v) {
          s.order = mx(50, s.order - v);
          this.BL.push([this.y, r, v, i]);
          s.hurt = [...s.hurt.filter((h) => this.y - h[0] <= 25), [this.y, v, i]];
        }
      }
    }
    cn(k) {
      return ((this.cnt[k] ??= {})[fl((this.y - this.y0) / 50)] ??= [0, 0, 0, 0, 0, 0]);
    }
    count(k, dead) {
      const a = this.cn(k);
      a[4]++;
      a[5] += dead;
      BIG.forEach((b, j) => dead >= b && a[j]++);
    }
    small(k, dead) {
      this.tiny[k] = (this.tiny[k] || 0) + 1;
      this.count(k, dead);
    }
    kid(src, y, kind, a) {
      if (this.off.has('chain')) return;
      y = y || 1;
      this.put(y, { ...a, k: kind, y, frm: src, key: key(this.LOG[src].key, KI[kind], 77) });
    }
    starve(L, years, kept, e) {
      const { w, d } = this,
        cs = [...L.keys()].sort(num_),
        bad = new Set(cs.filter((c) => L.get(c) >= 150)),
        o = [],
        want = {};
      for (const c of cs) {
        const N = this.people(c),
          t = this.gt(this.tech(c)),
          r = this.realm(c),
          s = this.R[r],
          l = L.get(c),
          br = mn(1000, X.haul(fl((fl((fl((w.T[this.q][c] * this.tr(c)) / 1000) * d.trade) / 1000) * d.haul) / 1000), N, t, this.safe(c, bad), fl((this.helped() * d.haul) / 1000)));
        let k = kept ?? fl((X.store(r ? new Set([...t, 'write']) : t, !!r, false) * (s ? 400 + fl((600 * s.order) / 800) : 1000)) / 1000);
        k = fl((k * d.store) / 1000);
        const short = mx(0, fl((mx(0, l - br) * X.LAST[mn(7, years)]) / 1000) - k);
        o.push([c, l, br, k, r, t]);
        if (r && short) {
          const a = (want[r] ??= [0, 0]);
          a[0] += N * mn(short, P.REACH * years * (t.has('electric') ? 6 : t.has('rail') ? 3 : 1));
          a[1] += N * short;
        }
      }
      const fed = {},
        un = {};
      for (const r of Object.keys(want).map(Number).sort(num_)) {
        const s = this.R[r],
          P_ = mx(1, sum(s.cs, (c) => this.people(c))),
          a = fl((fl(want[r][0] / P_) * d.relief) / 1000),
          b = fl(want[r][1] / P_);
        let [sh, cost] = this.off.has('state') ? [0, 0] : X.relief(s.pot, s.order, a);
        sh = fl((sh * d.relief) / 1000);
        s.pot -= cost;
        fed[r] = mn(1000, sh);
        un[r] = mx(0, b - fl((a * sh) / 1000));
      }
      const out = new Map();
      for (let [c, l, br, k, r, t] of o) {
        if (r && fed[r]) br = mn(1000, br + fl((P.REACH * (t.has('electric') ? 6 : t.has('rail') ? 3 : 1) * fed[r]) / 1000));
        const [s, dead, go] = X.hunger(l, years, k, br);
        out.set(c, [dead, go, s]);
      }
      if (e) e.fed = un;
      return out;
    }
    draw(y) {
      const { w, d, seed: sd } = this,
        o = [];
      let n = SLOT.quake;
      const p = ((((w.cum.at(-1) / 1000000) * d.quake) / 1000) / n) * U;
      for (let j = 0; j < n; j++) {
        const k = key(sd, 1, y, j);
        if (k < p) o.push({ k: 'quake', y, key: k });
      }
      [[5, 'e5'], [6, 'e6'], [7, 'e7']].forEach(([v, r], j) => {
        const k = key(sd, 2, y, j);
        if (k < ((RATE[r] * d.erupt) / 1000 / 1000) * U) o.push({ k: 'erupt', y, key: k, vei: v });
      });
      n = SLOT.storm;
      for (let j = 0; j < n; j++) {
        const k = key(sd, 3, y, j);
        if (k < ((RATE.storm * d.storm) / 1000 / 1000 / n) * U) o.push({ k: 'storm', y, key: k });
      }
      n = SLOT.flood;
      for (let j = 0; j < n; j++) {
        const k = key(sd, 4, y, j);
        const h = ((fl((this.RT * 125) / 100) * d.flood) / 1000 / 10000 / n) * U;
        if (k < (this.K ? (h * this.risk(y)[3]) / 1000 : h)) o.push({ k: 'flood', y, key: k, ...(this.K ? { lim: h } : {}) });
      }
      const z = (this.K ? this.K.cold(y) : w.W.chill.some(([a, b]) => a <= y && y < b)) ? 1000 : fl(1000000 / P.COLD);
      n = SLOT.drought;
      for (let j = 0; j < n; j++) {
        const k = key(sd, 5, y, j);
        const h = ((((RATE.drought * d.drought) / 1000) * z) / 1000 / 1000 / n) * U;
        if (k < (this.K ? (h * this.risk(y)[2]) / 1000 : h)) o.push({ k: 'drought', y, key: k, ...(this.K ? { lim: h } : {}) });
      }
      let k = key(sd, 6, y, 0);
      if (y >= -2600 && k < ((((RATE.plague * d.plague) / 1000) * z) / 1000 / 1000) * U) o.push({ k: 'plague', y, key: k });
      k = key(sd, 7, y, 0);
      if (k < ((RATE.solar * d.solar) / 1000 / 1000) * U) o.push({ k: 'solar', y, key: k });
      return o;
    }
    // 照那一縣現在的人數，換成死了幾個
    deaths(H, f) {
      let s = 0;
      for (const [c, h] of H) s += fl((this.people(c) * f(h)) / 100000);
      return s;
    }
    quake(e) {
      const { w } = this,
        k = e.key,
        mine = 'c' in e;
      let x, y, mg, az, land, near, i;
      if (mine) {
        [x, y] = w.W.pt[e.c];
        mg = e.mag;
        az = e.az ?? key(k, 5) % 180;
        land = 1;
        near = 0;
        i = -1;
      } else {
        let mxm;
        i = find(w.cum, key(k, 1) % w.cum.at(-1));
        [x, y, mxm, az, land, near] = w.cell[i];
        const G = this.G,
          t = G[mxm + 1] + fl((key(k, 2) * (1000000000 - G[mxm + 1])) / U);
        mg = 65;
        while (mg < mxm && G[mg + 1] >= t) mg++;
        if (!(az >= 0 && mxm > 80)) az = key(k, 5) % 180;
        x += (key(k, 3) % 47) - 23;
        y += (key(k, 4) % 47) - 23;
      }
      for (const b of [65, 70, 75, 80]) if (mg >= b) this.cn('m' + b)[4]++;
      const L = X.rupture(mg);
      let reach = 0;
      while (reach < 1190 && 13 * mg + 536 - w.D10[reach] >= 700) reach += 10;
      if (near > reach + 40 + fl(L / 2) && mg < 86) return;
      const dp = land ? 8 + (key(k, 6) % 15) : 12 + (key(k, 6) % 49),
        S = w.S,
        az_ = fl((az * 32768) / 360),
        cl = mx(200000, S[(((16384 - y) % 32768) + 32768) % 32768]),
        hx = fl(fl((L * 8188 * S[az_]) / cl) / 20000),
        hy = fl(fl((-L * 8188 * S[(az_ + 8192) % 32768]) / 1000000) / 20000),
        seg = range(9).map((j) => w.xyz(x + fl((hx * (j - 4)) / 4), y + fl((hy * (j - 4)) / 4))),
        lim = reach + 30;
      let cs = i >= 0 ? w.nearc.get(i) : null;
      if (!cs) {
        const o = i >= 0 ? w.xyz(w.cell[i][0], w.cell[i][1]) : seg[4];
        cs = w.N.filter((c) => km(w.P[c][0], o) < 1300);
        if (i >= 0) w.nearc.set(i, cs);
      }
      const H = new Map(),
        lv = new Map(),
        luck = mine ? 1000 : LUCK[key(k, 9) % 8];
      let top = 0;
      for (const c of cs) {
        const P_ = w.P[c];
        if (fl(fl(Math.sqrt(near2(P_[0], seg))) / 10) > lim + w.rad[c]) continue;
        let tot = 0,
          mxl = 0;
        for (const p of P_) {
          const l = mx(0, mn(1200, 13 * mg + 536 - w.D10[mn(1199, fl(fl(Math.sqrt(near2(p, seg))) / 10))]));
          tot += X.ramp(X.QD, l);
          if (l > mxl) mxl = l;
        }
        const avg = fl(tot / P_.length);
        if (avg >= 60) {
          const t = this.gt(this.tech(c));
          let [g, how] = X.guard('quake', t);
          g = fl((g * this.d.house) / 1000);
          const v = mn(60000, fl((fl((avg * g) / 1000) * luck) / 1000)),
            ru = fl(((mn(900, fl((avg * 1000) / 12000)) + (mxl >= 800 ? 60 : 0)) * mn(1000, g)) / 1000);
          lv.set(c, mxl);
          top = mx(top, avg);
          H.set(c, [[['quake', v]], mn(120, fl(v / 60)), how, X.outage(mn(1000, fl(avg / 9)), t), X.damage(ru, t), mn(1000, fl(((mn(900, fl(avg / 12)) + (mxl >= 850 ? 150 : 0)) * (300 + fl((7 * mn(1000, g)) / 10))) / 1000))]);
        }
      }
      const dead = this.deaths(H, (h) => h[0][0][1]);
      if (!(mine || top >= 3000 || dead >= 20000 || (!land && mg >= 86))) {
        if (dead) this.small('quake', dead);
        return;
      }
      Object.assign(e, { xy: [x, y], g: [x - hx, y - hy, x, y, x + hx, y + hy], s: mg });
      const r = this.settle(e, H, { mag: mg, depth: dp });
      if (!H.size && land) return;
      const ls = [...lv.keys()].sort(num_),
        hub = lv.size ? best(ls, (c) => lv.get(c)) : null,
        t = hub !== null ? this.tech(hub) : new Set(),
        st = ls.filter((c) => w.onr[c].length).map((c) => fl(w.co[c][1] / 10));
      if (!land && mg >= 78 && dp <= 50) this.kid(r, this.y, 'wave', { seg, mag: mg, xy: [x, y] });
      if (hub !== null && lv.get(hub) >= 850 && t.has('brick') && (mine || key(k, 7) % 1000 < 350)) {
        const z = new Map(ls.filter((c) => lv.get(c) >= 850 && this.tech(c).has('brick')).map((c) => [c, lv.get(c)]));
        if (z.size) this.kid(r, this.y, 'fire', { z, xy: [x, y] });
      }
      if (mg >= 72 && mx(0, ...st) >= 10) {
        const z = ls.filter((c) => w.onr[c].length && w.co[c][1] >= 100 && lv.get(c) >= 800);
        if (z.length) this.kid(r, this.y, 'slide', { c: best(z, (c) => lv.get(c)), days: 20 + (key(k, 8) % 250) });
      }
    }
    wave(e) {
      const { w } = this,
        H = new Map();
      let std = 0;
      for (const c of w.N) {
        const low = w.co[c][2];
        if (!low) continue;
        const p = w.P[c][0];
        let d = Infinity;
        for (const s of e.seg) d = mn(d, km(p, s));
        const cm = X.runup(e.mag, d);
        if (cm < 500 || (d > 150 && !this.open(w.W.pt[c], e.xy))) continue;
        const t = this.gt(this.tech(c)),
          v = X.drown(cm, low, STD, 'wave'),
          [g, how] = X.guard('wave', t);
        std = mx(std, v);
        H.set(c, [[['wave', mn(60000, fl((v * mn(1500, fl((g * this.d.alarm) / 1000))) / 1000))]], 30, how, X.outage(mn(900, fl((low * cm) / 900)), t), X.damage(mn(700, fl((low * mn(1000, cm)) / 1000)), t), mn(900, fl((low * mn(1500, cm)) / 1000))]);
      }
      if (std < 800) return;
      e.s = e.mag;
      this.settle(e, H, { mag: e.mag });
    }
    open(p, q) {
      let n = 0;
      for (let j = 0; j < 14; j++) {
        const t = 12 + (76 * j) / 13;
        n += this.w.sea(p[0] + ((q[0] - p[0]) * t) / 100, p[1] + ((q[1] - p[1]) * t) / 100);
      }
      return n >= 11;
    }
    fire(e) {
      const H = new Map();
      for (const [c, l] of e.z) {
        const t = this.gt(this.tech(c)),
          [g, how] = X.guard('fire', t);
        H.set(c, [[['fire', X.blaze(l, t.has('electric') ? 300 : t.has('steam') ? 200 : 120, t)]], 10, how, 0, X.damage(fl(((l - 700) * g) / 2000), t), fl(((l - 700) * g) / 1500)]);
      }
      e.s = mx(...e.z.values()) - 700;
      this.settle(e, H, { share: e.s });
    }
    slide(e) {
      const c = e.c;
      e.xy = this.w.W.pt[c].slice(0, 2);
      e.s = e.days;
      const [r, p] = this.w.onr[c][0],
        i = this.settle(e, new Map([[c, [[], 0, null, 0, 0, 250]]]), { days: e.days });
      if (p >= 1) this.kid(i, this.y + (e.days > 200 ? 1 : 0), 'flood', { riv: r, i: p - 1, size: 2, burst: 1 });
    }
    erupt(e) {
      const { w } = this,
        k = e.key,
        VO = w.W.vol;
      if (!('vol' in e)) {
        if ('c' in e) {
          const o = w.xyz(...w.W.pt[e.c].slice(0, 2));
          e.vol = best(range(VO.length), (j) => -km(w.xyz(VO[j][1], VO[j][2]), o));
        } else {
          const L = VO.map((v) => (v[4] >= e.vei ? v[3] : 0));
          let a = key(k, 1) % sum(L, (v) => v),
            j = 0;
          while (a >= L[j]) a -= L[j++];
          e.vol = j;
        }
      }
      const v = VO[e.vol],
        V = w.xyz(v[1], v[2]),
        H = new Map();
      for (const c of w.N) {
        const P_ = w.P[c];
        if (km(P_[0], V) >= 900) continue;
        const a = fl(sum(P_, (p) => X.ash(e.vei, km(p, V))) / P_.length);
        if (a >= 4) {
          const t = this.gt(this.tech(c)),
            [g, how] = X.guard('erupt', t);
          H.set(c, [[['erupt', mn(60000, fl((fl((a * 12 * g) / 1000) * this.d.alarm) / 1000))]], mn(300, fl(a / 3)), how, X.outage(mn(1000, a * 2), t), X.damage(fl((a * 8) / 10), t), a]);
        }
      }
      if (!H.size && e.vei < 6 && !e.cast) return;
      e.xy = [v[1], v[2]];
      e.s = e.vei;
      const i = this.settle(e, H, { vei: e.vei, vol: e.vol });
      if (e.vei >= 6) this.kid(i, this.y + 1, 'cold', { vei: e.vei, years: e.vei === 6 ? 1 : 2, xy: e.xy });
    }
    cold(e) {
      const { w } = this,
        L = new Map(w.N.map((c) => [c, X.chill(e.vei, w.co[c][6])])),
        F = this.starve(L, e.years, null, e),
        H = new Map();
      for (const c of w.N) {
        const f = F.get(c);
        if (f[0] >= 300 || L.get(c) >= 150) H.set(c, [[['cold', f[0]]], f[1], null, 0, 0, mn(900, L.get(c) + fl(f[2] / 2))]);
      }
      e.s = e.years;
      const i = this.settle(e, H, { years: e.years, vei: e.vei });
      if (H.size) {
        const c = best([...H.keys()].sort(num_), (c) => H.get(c)[0][0][1]);
        if (H.get(c)[0][0][1] >= 3000 && key(e.key, 1) % 1000 < 150) this.kid(i, this.y + 1, 'plague', { c, fresh: 0 });
      }
    }
    profile(trk, dx, dy) {
      const { w } = this,
        a = trk + '|' + dx + '|' + dy;
      if (w.prof.has(a)) return w.prof.get(a);
      const tr = w.W.trk[trk],
        Q = [],
        pts = [];
      for (let i = 0; i < tr.length; i += 3) Q.push([tr[i] + dx, tr[i + 1] + dy, tr[i + 2]]);
      for (let j = 0; j < Q.length - 1; j++) for (let s = 0; s < 4; s++) pts.push([0, 1, 2].map((z) => Q[j][z] + fl(((Q[j + 1][z] - Q[j][z]) * s) / 4)));
      pts.push(Q.at(-1));
      const S = pts.map((p) => w.xyz(p[0], p[1])),
        rough = [...S.filter((_, i) => i % 6 === 0), S.at(-1)],
        o = [];
      for (const c of w.N) {
        const P_ = w.P[c];
        if (near2(P_[0], rough) > 81000000) continue;
        const near = range(S.length).filter((j) => km(P_[0], S[j]) < 420);
        if (!near.length) continue;
        let tot = 0,
          top = 0;
        for (const p of P_) {
          let v = 0;
          for (const j of near) {
            const d = km(p, S[j]);
            if (d < 500) v = mx(v, pts[j][2] * w.DEC[d]);
          }
          tot += v;
          top = mx(top, v);
        }
        if (top >= 45000) o.push([c, fl(tot / P_.length), top]);
      }
      const r = [o, pts];
      w.prof.set(a, r);
      return r;
    }
    storm(e) {
      const { w, d } = this,
        k = e.key;
      let trk, dx, dy, K;
      if ('c' in e) {
        const [x, y] = w.W.pt[e.c];
        let b = Infinity,
          i = 0;
        w.W.trk.forEach((tr, j) => {
          for (let z = 0; z < tr.length; z += 3) {
            const a = Math.abs(tr[z] - x) + Math.abs(tr[z + 1] - y);
            if (a < b) (b = a), (trk = j), (i = z);
          }
        });
        const tr = w.W.trk[trk];
        dx = x - tr[i];
        dy = y - tr[i + 1];
        let m = 0;
        for (let z = mx(0, i - 6) + 2; z < i + 9 && z < tr.length; z += 3) m = mx(m, tr[z]);
        K = fl((e.wind * 1000) / m);
      } else {
        trk = key(k, 1) % w.W.trk.length;
        dx = ((key(k, 2) % 5) - 2) * 91;
        dy = ((key(k, 3) % 3) - 1) * 91;
        K = fl((fl(((750 + (key(k, 4) % 451)) * d.wind) / 1000) * (1000 + fl((35 * this.warm(this.y)) / 1000))) / 1000);
      }
      const [o, pts] = this.profile(trk, dx, dy),
        tide = 'c' in e ? (e.tide ?? 250) : (key(k, 5) % 501) - 250,
        T = new Map(),
        L = new Map();
      let b0 = 0,
        bc = -1,
        dead = 0;
      for (const [c, mean, top] of o) {
        const wc = mn(175, fl((mean * K) / 1000000)),
          tp = mn(175, fl((top * K) / 1000000));
        if (tp < 64) continue;
        const t = this.gt(this.tech(c)),
          low = w.co[c][2],
          cm = w.co[c][7] ? X.surge(tp, w.co[c][3], tide) : 0,
          [g, how] = X.guard('storm', t),
          std = X.drown(cm, low, STD) + X.gale(wc, STD),
          v = mn(60000, fl((std * mn(2000, fl((g * d.alarm) / 1000))) / 1000));
        dead += fl((this.people(c) * v) / 100000);
        if (std > b0 || (std === b0 && c > bc)) (b0 = std), (bc = c);
        T.set(c, [v, how, X.outage(mn(900, mx(0, wc - 50) * 12), t), X.damage(mn(500, mx(0, wc - 60) * 4 + fl((low * mn(900, cm)) / 2500)), t), mn(900, mx(0, tp - 64) * 6 + fl((low * mn(900, cm)) / 1500))]);
        L.set(c, mn(400, mx(0, wc - 60) * 4));
      }
      if (!('c' in e || b0 >= 700 || dead >= 20000)) {
        if (dead) this.small('storm', dead);
        return;
      }
      const F = this.starve(L, 1, null, e),
        H = new Map();
      for (const [c, h] of T) H.set(c, [[['storm', h[0]], ['hunger', F.get(c)[0]]], mn(200, F.get(c)[1] + fl(h[0] / 50)), ...h.slice(1)]);
      if (bc < 0) return;
      const p0 = w.P[bc][0],
        N = pts.length - 1,
        j = best(range(N + 1), (z) => -km(w.xyz(pts[z][0], pts[z][1]), p0)),
        ix = [...new Set([...range(9).map((i) => fl((N * i) / 8)), j])].sort(num_);
      e.xy = [pts[j][0], pts[j][1]];
      e.g = ix.flatMap((i) => pts[i].slice(0, 2));
      e.s = mn(175, fl((mx(...pts.slice(mx(0, j - 4), j + 4).map((p) => p[2])) * K) / 1000));
      const r = this.settle(e, H, { wind: e.s });
      for (const c of [...H.keys()].sort(num_))
        if (w.onr[c].length && w.co[c][4] >= 250 && key(k, 6, c) % 1000 < 170) {
          const [i, p] = w.onr[c][0];
          this.kid(r, this.y, 'flood', { riv: i, i: p, size: 1 });
          break;
        }
    }
    flood(e) {
      const { w, d } = this,
        k = e.key,
        free = 'c' in e;
      let c,
        r = null,
        p = null;
      if (free) {
        c = e.c;
        if (w.onr[c].length) [r, p] = w.onr[c][0];
      } else if ('riv' in e) (r = e.riv), (p = e.i);
      else {
        let top;
        [r, p, e.size, top] = this.RL[find(this.RC, key(k, 1) % this.RC.at(-1))];
        const up = w.W.riv[r][2].slice(p, p + 6);
        c = w.W.riv[r][2][p];
        const lim = e.lim;
        delete e.lim;
        if (lim !== undefined && k >= (lim * this.risk(this.y)[1][c][1]) / 1000) return; // 改過的氣候：這裡沒有那麼容易淹
        const pl = fl(sum(up, (u) => (this.tech(u).has('water') ? mn(1000, fl(fl((this.people(u) * 1000) / mx(1, w.co[u][8])) / 55)) : 0)) / up.length),
          od = this.R[this.realm(c)]?.order ?? 700,
          v = fl((X.levee(e.size, w.W.riv[r][1], pl, this.off.has('state') ? 1000 : mn(1000, od + 150)) * (1000 + fl((P.WARM * this.warm(this.y)) / 1000))) / 1000);
        if (key(k, 2) % fl((top * 5) / 4) >= v) return;
      }
      const sz = e.size,
        cs = [],
        H = new Map();
      if (p === null) cs.push(c);
      else for (let x = p; x > mx(-1, p - [0, 1, 3, 6][sz]); x--) cs.push(w.W.riv[r][2][x]);
      let std = 0,
        dead = 0;
      cs.forEach((c, j) => {
        const t = this.gt(this.tech(c)),
          pl = fl((mx(w.co[c][4], free ? 300 : 0) * (100 - 12 * j)) / 100);
        let [g, how] = X.guard('flood', t);
        g = mn(2000, fl((g * d.dyke) / 1000));
        const a = X.breach(sz, fl((pl * [0, 200, 700, 1000][sz]) / 1000), new Set()) * (e.burst && !j ? 3 : 1),
          v = mn(60000, fl((a * g) / 1000)),
          g1 = mn(1000, g);
        std = mx(std, a);
        dead += fl((this.people(c) * v) / 100000);
        H.set(c, [[['flood', v]], mn(300, fl(([0, 15, 50, 120][sz] * g1) / 1000)), how, X.outage(fl((pl * sz) / 3) * 2, t), X.damage(fl((fl((pl * [0, 20, 45, 80][sz]) / 100) * g1) / 1000), t), mn(900, fl((fl((pl * [0, 250, 500, 1000][sz]) / 600) * (300 + fl((7 * g1) / 10))) / 1000))]);
      });
      this.cn('riv' + (r === null ? 'None' : r))[sz - 1]++;
      if (!(e.cast || std >= 900 || dead >= 20000)) {
        if (dead) this.small('flood', dead);
        return;
      }
      e.xy = w.W.pt[cs[0]].slice(0, 2);
      e.g = cs;
      e.s = sz;
      if (r !== null) e.r = r;
      const i = this.settle(e, H, { size: sz });
      c = cs.at(-1);
      if (w.co[c][5] && key(k, 3) % 1000 < 240 && !this.tech(c).has('electric')) this.kid(i, this.y + 1, 'locust', { c, years: 1 });
      if (H.get(c)[0][0][1] >= 600 && key(k, 4) % 1000 < 60) this.kid(i, this.y + 1, 'plague', { c, fresh: 0 });
    }
    drought(e) {
      const { w } = this,
        k = e.key,
        R0 = [0, 420, 850, 1200];
      let c0, sz, yr, R, az;
      if ('c' in e) ({ c: c0, size: sz, years: yr } = e), (R = e.R || R0[sz]), (az = e.az ?? 80);
      else {
        c0 = find(w.dw, key(k, 1) % w.dw.at(-1));
        const lim = e.lim;
        delete e.lim;
        if (lim !== undefined && k >= (lim * this.risk(this.y)[1][c0][0]) / 1000) return;
        const u = key(k, 2) % 100;
        sz = u < 62 ? 1 : u < 93 ? 2 : 3;
        yr = sz + (key(k, 3) % [0, 2, 2, 3][sz]);
        az = key(k, 4) % 180;
        R = fl((R0[sz] * (800 + (key(k, 5) % 401))) / 1000);
      }
      const S = w.S,
        a = fl((az * 32768) / 360),
        sn = S[a] / 1000000,
        co = S[(a + 8192) % 32768] / 1000000,
        [x0, y0] = w.W.pt[c0],
        cl = S[16384 - y0] / 1000000,
        L = new Map();
      for (const c of w.N) {
        const [x, y] = w.W.pt[c],
          dx = (x - x0) * 1.2213 * cl,
          dy = (y0 - y) * 1.2213,
          u = (dx * sn + dy * co) / R,
          v = (dx * co - dy * sn) / (R * 0.62),
          q = 1000 - (u * u + v * v) * 1000;
        if (q >= 150) L.set(c, X.dry(sz, Math.trunc(q), w.co[c][0]));
      }
      let std = 0;
      for (const v of L.values()) std = mx(std, X.hunger(v, yr, 260, 0)[1]);
      const F = this.starve(L, yr, null, e),
        dead = this.deaths(F, (f) => f[0]);
      if (!(e.cast || std >= 4000 || dead >= 50000)) {
        if (dead) this.small('drought', dead);
        return;
      }
      const H = new Map();
      for (const [c, l] of L) {
        const f = F.get(c);
        if (f[0] >= 200 || l >= 200) H.set(c, [[['drought', f[0]]], f[1], null, 0, X.damage(fl(l / 20), this.gt(this.tech(c))), mn(900, fl(l / 3) + f[2])]);
      }
      Object.assign(e, { xy: [x0, y0], g: [R, az], s: yr, z: sz });
      const i = this.settle(e, H, { years: yr, size: sz }),
        hs = [...H.keys()].sort(num_),
        z = hs.filter((c) => w.co[c][5] && L.get(c) >= 180 && !this.tech(c).has('electric'));
      if (z.length && yr >= 2 && key(k, 6) % 1000 < 650) this.kid(i, this.y + yr - 1, 'locust', { c: best(z, (c) => L.get(c)), years: mn(3, yr - 1) });
      if (H.size) {
        const c = best(hs, (c) => H.get(c)[0][0][1]);
        if (H.get(c)[0][0][1] >= 6000 && key(k, 7) % 1000 < 220) this.kid(i, this.y + yr, 'plague', { c, fresh: 0 });
      }
    }
    locust(e) {
      const { w } = this,
        R = 230 + 130 * e.years,
        o = w.P[e.c][0],
        L = new Map(),
        H = new Map();
      for (const c of w.N) {
        const d = km(w.P[c][0], o);
        if (d < R && w.co[c][0] >= 150 && w.co[c][0] <= 960 && w.co[c][1] < 140) L.set(c, fl((mn(500, 180 + 110 * e.years) * (1000 - fl((600 * d * d) / (R * R)))) / 1000));
      }
      const F = this.starve(L, 1, 60, e);
      for (const [c, l] of L) {
        const f = F.get(c);
        if (f[0] >= 100 || l >= 150) H.set(c, [[['locust', f[0]]], f[1], null, 0, 0, l]);
      }
      if (!H.size) return;
      Object.assign(e, { xy: w.W.pt[e.c].slice(0, 2), g: [R], s: e.years });
      this.settle(e, H, { years: e.years });
    }
    plague(e) {
      const { w, d } = this,
        k = e.key;
      let c0 = e.c;
      if (c0 === undefined) {
        const W_ = w.N.map((c) => mn(1000000, w.T[this.q][c]) * (w.co[c][0] < 500 ? 2 : 1)),
          s = sum(W_, (v) => v);
        if (s <= 0) return;
        let a = Number((BigInt(key(k, 1)) * BigInt(s)) / 4294967296n);
        c0 = 0;
        while (a >= W_[c0]) a -= W_[c0++];
      }
      const fresh = e.fresh ?? +(key(k, 2) % 1000 < (this.y > -600 ? 130 : 40)),
        K = fresh ? 2200 : 16000,
        lim = fresh ? 8000 : 3000,
        D = new Map([[c0, 0]]),
        via = new Map([[c0, -1]]),
        done = [],
        fin = new Set(),
        Q = [c0],
        push = (v) => {
          let i = Q.push(v) - 1;
          while (i && Q[(i - 1) >> 1] > Q[i]) ([Q[i], Q[(i - 1) >> 1]] = [Q[(i - 1) >> 1], Q[i]]), (i = (i - 1) >> 1);
        },
        pop = () => {
          const t = Q[0],
            l = Q.pop();
          if (Q.length) {
            Q[0] = l;
            for (let i = 0; ; ) {
              let j = 2 * i + 1;
              if (j >= Q.length) break;
              if (j + 1 < Q.length && Q[j + 1] < Q[j]) j++;
              if (Q[i] <= Q[j]) break;
              [Q[i], Q[j]] = [Q[j], Q[i]];
              i = j;
            }
          }
          return t;
        };
      while (Q.length) {
        const v = pop(),
          t0 = fl(v / 1000),
          a = v % 1000;
        if (fin.has(a)) continue;
        fin.add(a);
        done.push(a);
        const ta = this.tech(a);
        for (const [b, l, i] of w.nb[a]) {
          const g = fl((this.edge(i) * d.trade) / 1000);
          if (key(k, 3, mn(a, b), mx(a, b)) % 1000 >= fl((1000 * g) / (g + K))) continue;
          const tb = this.tech(b),
            sp = ta.has('electric') && tb.has('electric') ? 20000 : ta.has('rail') && tb.has('rail') ? 8000 : w.co[a][7] && w.co[b][7] && ta.has('ship') ? 1600 : 520,
            t1 = t0 + fl((1000 * l) / sp) + 50;
          if (t1 <= lim && t1 < (D.get(b) ?? 99999)) D.set(b, t1), via.set(b, a), push(t1 * 1000 + b);
        }
      }
      if (done.length < 4 && !e.cast && !('frm' in e)) return;
      const H = new Map();
      for (const c of done) {
        let t = this.gt(this.tech(c));
        if (this.helped() >= 100) t = new Set([...t, 'electric']);
        const v = mn(70000, fl((X.sick(fresh, 600 + (key(k, 4, c) % 801), X.fade(this.imm[c], this.y - this.imy[c]), t) * d.germ) / 1000));
        H.set(c, [[['plague', v]], mn(60, fl(v / 150)), X.guard('plague', t)[1], 0, 0, mn(500, (fresh ? 150 : 60) + fl(v / 80))]);
      }
      Object.assign(e, { xy: w.W.pt[c0].slice(0, 2), s: fresh, way: new Map(done.map((c) => [c, [via.get(c), mn(89, fl(D.get(c) / 100))]])) });
      this.settle(e, H, { fresh });
      for (const c of done) (this.imm[c] = P.IMMUNE), (this.imy[c] = this.y);
    }
    solar(e) {
      const { w } = this,
        u = key(e.key, 1) % 100,
        f = e.force || (u < 60 ? 1 : u < 90 ? 2 : 3),
        H = new Map();
      for (const c of w.N) {
        const t = this.tech(c);
        if (t.has('electric')) {
          const l = f * (70 + fl((Math.abs(8192 - w.W.pt[c][1]) * 40) / 1000));
          if (l >= 100) {
            const a = X.outage(l, t);
            H.set(c, [[['solar', fl((a * l) / 4000)]], 0, null, a, X.damage(fl(l / 12), t), l]);
          }
        }
      }
      Object.assign(e, { xy: null, s: f });
      this.settle(e, H, { force: f });
    }
    *steps(every = 100) {
      const w = this.w;
      const at = new Set(w.Y);
      this.now_ = [];
      for (let y = this.y0; y <= this.y1; y++) {
        this.y = y;
        while (this.q < w.nq - 1 && w.Y[this.q + 1] <= y) this.q++;
        if ((y - this.y0) % 5 === 0) {
          this.govern(y);
          if (this.S && (y - this.y0) % (y < 1500 ? 20 : y < 1800 ? 10 : 5) === 0) this.S.step();
        }
        if (at.has(y)) this.snap();
        if (y < this.y1 && y) {
          let L = this.take(y);
          L.forEach((e, j) => (e.key ??= key(this.seed, 99, y, j)));
          L = L.concat(this.draw(y));
          while (L.length) {
            for (const e of L) this[e.k]({ ...e });
            L = this.take(y);
          }
        }
        if ((y - this.y0) % every === 0) yield y;
      }
      for (const r of Object.keys(this.R).map(Number).sort(num_)) if (!this.R[r].down) this.fall(r, 8, -1, 1073741824);
    }
    run() {
      for (const _ of this.steps());
      return this.result();
    }
    hits(e) {
      const way = e.way,
        L = way ? [...e.hit].sort((a, b) => way.get(a[0])[1] - way.get(b[0])[1] || a[0] - b[0]) : e.hit;
      let o = '';
      for (const [c, N, dead, gone, how, off, dmg, cut] of L) {
        const d = fl((100000 * dead) / N);
        o += ch2(c) + ch2(d < 4000 ? d : 4000 + fl((d - 4000) / 10)) + ch(fl(fl((1000 * gone) / N) / 4)) + ch(how ? GK.indexOf(how) + 1 : 0);
        o += (way ? ch2(way.get(c)[0] + 1) + ch(way.get(c)[1]) : ch(off) + ch2(dmg)) + ch(fl(cut / 10));
      }
      return o;
    }
    result() {
      const w = this.w,
        ev = this.LOG.map((e) => {
          const tot = sum(e.hit, (h) => h[2]);
          let c = -1;
          if (e.cast) c = e.c;
          else if (tot) c = best(e.hit, (h) => h[2])[0];
          else if (e.xy) {
            const v = w.xyz(...e.xy);
            c = best(w.N, (c) => -km(w.P[c][0], v));
          }
          const o = { y: e.y, k: KI[e.k], s: e.s, c, d: num(tot), f: e.frm ?? -1, x: e.xy ?? null, h: this.hits(e) };
          for (const [a, b] of [['g', 'g'], ['vol', 'v'], ['z', 'z'], ['r', 'r']]) if (a in e && !(e[a] instanceof Map)) o[b] = e[a];
          if (e.cast) o.p = e.cast;
          return o;
        });
      return { ev, ms: this.MS, ts: this.TS, mv: this.MV.map(([y, c, j, s, i]) => ch2(y + 4000) + ch2(c) + ch2(j) + ch2(s) + ch2(i)).join(''), st: this.ST, lo: this.LO, mo: w.RK.map((r) => this.mood[r]), stat: this.stat(), cfg: { dial: this.d, seed: this.seed }, ...(this.K ? { cl: this.K.out(), clim: this.K.L } : {}), ...(this.S ? { tc: this.S.result() } : {}) };
    }
    stat() {
      const w = this.w,
        bp = w.B.map((b) => sum(b, (v) => v)),
        at = (v) => fl((v - this.y0) / 50),
        dv = (a, b) => Number((10000000n * BigInt(a)) / BigInt(b)),
        era = [[-4000, -2000], [-2000, -500], [-500, 500], [500, 1500], [1500, 1800], [1800, 1950], [1950, 2050], [2050, 3000]].map(([a, b]) => {
          let q = 0;
          while (q < w.nq - 1 && w.Y[q + 1] <= fl((a + b) / 2)) q++;
          const v = KK.map((k) => {
              let s = 0;
              for (let i = at(a); i < at(b); i++) s += this.cnt[k]?.[i]?.[5] ?? 0;
              return s;
            }),
            f = (x) => fl(dv(x, bp[q]) / (b - a));
          return [a, b, f(sum(v, (x) => x)), ...v.map(f)];
        }),
        big = {},
        yr = [0, 1, 2].map((j) => {
          let s = 0;
          for (let i = 68; i < 118; i++) s += this.cnt.riv0?.[i]?.[j] ?? 0;
          return s;
        }),
        ln = this.ST.filter((s) => s[4] < 8).map((s) => s[3] - s[2]).sort(num_);
      for (const k of [...KK, 'm70', 'm75', 'm80']) big[k] = [115, 116, 117, 118, 119, 120].filter((i) => this.cnt[k]?.[i]).map((i) => [this.y0 + i * 50, ...this.cnt[k][i]]);
      return { era, now: this.now_, big, river: [yr[0] + yr[1] + yr[2], yr[2]], tiny: Object.fromEntries(Object.keys(this.tiny).sort().map((k) => [k, this.tiny[k]])), n: Object.fromEntries(KK.map((k) => [k, this.LOG.filter((e) => e.k === k).length])), kid: Object.fromEntries(KK.map((k) => [k, this.LOG.filter((e) => e.k === k && 'frm' in e).length])), life: [ln.length, fl(sum(ln, (v) => v) / mx(1, ln.length)), ln[ln.length >> 1] ?? 0, ln.at(-1) ?? 0], why: [0, 1, 2, 8, 9].map((i) => this.ST.filter((s) => s[4] === i).length) };
    }
  }
  root.HazEngine = { SEED, World, Run, dials, key, DIALS, NAMES, SLOT, RATE, KK };
})(typeof window === 'undefined' ? globalThis : window);
