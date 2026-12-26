// 由 port/py2js.py 從 Python 產生器翻過來的，不要直接改。改 Python 再跑 build.sh
// Python 的行為在 JavaScript 裡怎麼做：字典、集合、排序、取整、亂數、numpy 的一小部分。給 py2js.py 翻出來的程式用。
const PY = (() => {
  'use strict';
  const isA = Array.isArray;
  // ---------- 鍵 ----------
  const en = (v) => (typeof v === 'string' ? "'" + v : typeof v === 'number' ? '' + v : v === null || v === undefined ? 'N' : typeof v === 'boolean' ? (v ? '1' : '0') : isA(v) ? '(' + v.map(en).join('\u0002') + ')' : v instanceof PSet ? '{' + [...v.m.keys()].map(en).sort().join('\u0002') + '}' : bad('不能當鍵'));
  const ky = (k) => {
    switch (typeof k) {
      case 'number':
      case 'string':
        return k;
      case 'boolean':
        return +k;
      case 'undefined':
        return null;
    }
    if (k === null) return null;
    if (isA(k)) {
      let s = '\u0001';
      for (let i = 0; i < k.length; i++) {
        const v = k[i];
        s += typeof v === 'number' ? v + '\u0002' : typeof v === 'string' ? "'" + v + '\u0002' : en(v) + '\u0002';
      }
      return s;
    }
    if (k instanceof PSet) return '\u0001' + en(k);
    return k;
  };
  const bad = (m) => {
    throw new Error(m);
  };
  class Dict {
    constructor(f) {
      this.m = new Map();
      this.o = null;
      this.f = f || null;
      this.cn = false;
    }
    set(k, v) {
      if (typeof k === 'object' && k !== null) {
        const s = ky(k);
        if (typeof s === 'string') {
          (this.o ??= new Map()).set(s, k);
        }
        this.m.set(s, v);
      } else this.m.set(typeof k === 'boolean' ? +k : k, v);
      return this;
    }
    at(k) {
      const v = this.m.get(ky(k));
      if (v !== undefined) return v;
      if (this.f) {
        const z = this.f();
        this.set(k, z);
        return z;
      }
      if (this.cn) return 0;
      throw new Error('KeyError ' + JSON.stringify(k));
    }
    get(k, d = null) {
      const v = this.m.get(ky(k));
      return v === undefined ? d : v;
    }
    has(k) {
      return this.m.has(ky(k));
    }
    del(k) {
      const s = ky(k);
      this.o?.delete(s);
      return this.m.delete(s);
    }
    keys() {
      if (!this.o || !this.o.size) return [...this.m.keys()];
      const r = [];
      for (const k of this.m.keys()) r.push(typeof k === 'string' && k.charCodeAt(0) === 1 ? this.o.get(k) : k);
      return r;
    }
    items() {
      const r = [];
      if (!this.o || !this.o.size) for (const [k, v] of this.m) r.push([k, v]);
      else for (const [k, v] of this.m) r.push([typeof k === 'string' && k.charCodeAt(0) === 1 ? this.o.get(k) : k, v]);
      return r;
    }
  }
  class PSet {
    constructor() {
      this.m = new Map();
    }
    add(k) {
      const s = ky(k);
      if (!this.m.has(s)) this.m.set(s, k);
      return null;
    }
    has(k) {
      return this.m.has(ky(k));
    }
    vals() {
      return [...this.m.values()];
    }
  }
  // ---------- numpy 的一小部分 ----------
  const prod = (s) => {
    let n = 1;
    for (const v of s) n *= v;
    return n;
  };
  class ND {
    constructor(d, sh, k) {
      this.d = d;
      this.shape = sh;
      this.k = k;
    }
    get size() {
      return this.d.length;
    }
    get T() {
      if (this.shape.length < 2) return this;
      const [n, m] = this.shape,
        o = mkd(n * m, this.k),
        d = this.d;
      for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) o[j * n + i] = d[i * m + j];
      return new ND(o, [m, n], this.k);
    }
    rows() {
      if (this.shape.length === 1) return this.k === 'b' ? Array.from(this.d, (v) => !!v) : Array.from(this.d);
      const [n, ...r] = this.shape,
        z = prod(r),
        o = [];
      for (let i = 0; i < n; i++) o.push(new ND(this.d.subarray(i * z, i * z + z), r, this.k));
      return o;
    }
  }
  const mkd = (n, k) => (k === 'b' ? new Uint8Array(n) : new Float64Array(n));
  const arr = (x, dt) => {
    let k = kd(dt);
    if (x instanceof ND) {
      const d = mkd(x.d.length, k || x.k);
      if (k === 'i' && x.k === 'f') for (let i = 0; i < d.length; i++) d[i] = Math.trunc(x.d[i]);
      else d.set(x.d);
      return new ND(d, x.shape.slice(), k || x.k);
    }
    if (!isA(x)) {
      if (x instanceof Dict || x instanceof PSet) bad('np.array');
      const d = mkd(1, k || 'f');
      d[0] = x;
      return new ND(d, [], k || 'f');
    }
    const sh = [];
    let y = x;
    while (isA(y) || y instanceof ND) {
      if (y instanceof ND) {
        sh.push(...y.shape);
        break;
      }
      sh.push(y.length);
      y = y[0];
    }
    if (!k) k = typeof y === 'boolean' || (y instanceof ND && y.k === 'b') ? 'b' : 'f';
    const d = mkd(prod(sh), k);
    let i = 0;
    const go = (v) => {
      if (isA(v)) for (const z of v) go(z);
      else if (v instanceof ND) for (const z of v.d) d[i++] = z;
      else d[i++] = v;
    };
    go(x);
    if (i !== d.length) bad('陣列長短不一');
    return new ND(d, sh, k);
  };
  const kd = (t) => (t === undefined || t === null ? null : t === 'i' || t === R.b_int ? 'i' : t === 'b' || t === R.b_bool ? 'b' : 'f');
  const as = (x) => (x instanceof ND ? x : arr(x));
  const same = (a, b) => a.length === b.length && a.every((v, i) => v === b[i]);
  // 一段連續的格子一起算。c：哪一種運算；sa、sb：每格往前幾步（0 就是同一個數）
  function ker(c, A, x, sa, B, y, sb, O, z, n, f) {
    const e = z + n;
    if (sb === 0) {
      const v = B[y];
      switch (c) {
        case '+': for (; z < e; z++, x += sa) O[z] = A[x] + v; return;
        case '-': for (; z < e; z++, x += sa) O[z] = A[x] - v; return;
        case '*': for (; z < e; z++, x += sa) O[z] = A[x] * v; return;
        case '/': for (; z < e; z++, x += sa) O[z] = A[x] / v; return;
        case '=': for (; z < e; z++, x += sa) O[z] = A[x] === v ? 1 : 0; return;
        case '<': for (; z < e; z++, x += sa) O[z] = A[x] < v ? 1 : 0; return;
        case '<=': for (; z < e; z++, x += sa) O[z] = A[x] <= v ? 1 : 0; return;
        case '>': for (; z < e; z++, x += sa) O[z] = A[x] > v ? 1 : 0; return;
        case '>=': for (; z < e; z++, x += sa) O[z] = A[x] >= v ? 1 : 0; return;
        case '^': for (; z < e; z++, x += sa) O[z] = Math.pow(A[x], v); return;
        case '//': for (; z < e; z++, x += sa) O[z] = Math.floor(A[x] / v); return;
        case '&': for (; z < e; z++, x += sa) O[z] = A[x] & v; return;
        case '|': for (; z < e; z++, x += sa) O[z] = A[x] | v; return;
        case 'M': for (; z < e; z++, x += sa) O[z] = A[x] > v || A[x] !== A[x] ? A[x] : v; return;
        case 'm': for (; z < e; z++, x += sa) O[z] = A[x] < v || A[x] !== A[x] ? A[x] : v; return;
      }
    } else if (sa === 0) {
      const v = A[x];
      switch (c) {
        case '+': for (; z < e; z++, y += sb) O[z] = v + B[y]; return;
        case '-': for (; z < e; z++, y += sb) O[z] = v - B[y]; return;
        case '*': for (; z < e; z++, y += sb) O[z] = v * B[y]; return;
        case '/': for (; z < e; z++, y += sb) O[z] = v / B[y]; return;
        case '=': for (; z < e; z++, y += sb) O[z] = v === B[y] ? 1 : 0; return;
        case '&': for (; z < e; z++, y += sb) O[z] = v & B[y]; return;
        case '|': for (; z < e; z++, y += sb) O[z] = v | B[y]; return;
        case 'M': for (; z < e; z++, y += sb) O[z] = v > B[y] || v !== v ? v : B[y]; return;
        case 'm': for (; z < e; z++, y += sb) O[z] = v < B[y] || v !== v ? v : B[y]; return;
      }
    } else {
      switch (c) {
        case '+': for (; z < e; z++, x++, y++) O[z] = A[x] + B[y]; return;
        case '-': for (; z < e; z++, x++, y++) O[z] = A[x] - B[y]; return;
        case '*': for (; z < e; z++, x++, y++) O[z] = A[x] * B[y]; return;
        case '/': for (; z < e; z++, x++, y++) O[z] = A[x] / B[y]; return;
        case '=': for (; z < e; z++, x++, y++) O[z] = A[x] === B[y] ? 1 : 0; return;
        case '<': for (; z < e; z++, x++, y++) O[z] = A[x] < B[y] ? 1 : 0; return;
        case '>': for (; z < e; z++, x++, y++) O[z] = A[x] > B[y] ? 1 : 0; return;
        case '>=': for (; z < e; z++, x++, y++) O[z] = A[x] >= B[y] ? 1 : 0; return;
        case '&': for (; z < e; z++, x++, y++) O[z] = A[x] & B[y]; return;
        case '|': for (; z < e; z++, x++, y++) O[z] = A[x] | B[y]; return;
        case 'M': for (; z < e; z++, x++, y++) O[z] = A[x] > B[y] || A[x] !== A[x] ? A[x] : B[y]; return;
        case 'm': for (; z < e; z++, x++, y++) O[z] = A[x] < B[y] || A[x] !== A[x] ? A[x] : B[y]; return;
      }
    }
    for (; z < e; z++, x += sa, y += sb) O[z] = f(A[x], B[y]);
  }
  const ONE = [new Float64Array(1), new Float64Array(1)];
  function op(a, b, f, k, c) {
    k = k || 'f';
    if (!(a instanceof ND) && !isA(a)) {
      b = as(b);
      const o = mkd(b.d.length, k),
        v = ONE[0];
      v[0] = +a;
      ker(c, v, 0, 0, b.d, 0, 1, o, 0, o.length, f);
      return new ND(o, b.shape.slice(), k);
    }
    a = as(a);
    if (!(b instanceof ND) && !isA(b)) {
      const o = mkd(a.d.length, k),
        v = ONE[1];
      v[0] = +b;
      ker(c, a.d, 0, 1, v, 0, 0, o, 0, o.length, f);
      return new ND(o, a.shape.slice(), k);
    }
    b = as(b);
    const A = a.d,
      B = b.d;
    if (same(a.shape, b.shape)) {
      const o = mkd(A.length, k);
      ker(c, A, 0, 1, B, 0, 1, o, 0, o.length, f);
      return new ND(o, a.shape.slice(), k);
    }
    const n = Math.max(a.shape.length, b.shape.length),
      pa = Array(n - a.shape.length).fill(1).concat(a.shape),
      pb = Array(n - b.shape.length).fill(1).concat(b.shape),
      sh = pa.map((v, i) => (v === pb[i] ? v : v === 1 ? pb[i] : pb[i] === 1 ? v : bad('形狀不合')));
    const o = mkd(prod(sh), k),
      st = (p) => {
        const s = Array(n).fill(0);
        let z = 1;
        for (let i = n - 1; i >= 0; i--) {
          s[i] = p[i] === 1 ? 0 : z;
          z *= p[i];
        }
        return s;
      },
      sa = st(pa),
      sb = st(pb),
      w = sh[n - 1],
      ix = Array(n).fill(0);
    for (let z = 0; z < o.length; z += w) {
      let x = 0,
        y = 0;
      for (let i = 0; i < n - 1; i++) {
        x += ix[i] * sa[i];
        y += ix[i] * sb[i];
      }
      ker(c, A, x, sa[n - 1], B, y, sb[n - 1], o, z, w, f);
      for (let i = n - 2; i >= 0; i--) {
        if (++ix[i] < sh[i]) break;
        ix[i] = 0;
      }
    }
    return new ND(o, sh, k);
  }
  const un = (a, f, k) => {
    if (!(a instanceof ND) && !isA(a)) return f(a);
    a = as(a);
    const o = mkd(a.d.length, k || 'f'),
      d = a.d;
    for (let i = 0; i < o.length; i++) o[i] = f(d[i]);
    return new ND(o, a.shape.slice(), k || 'f');
  };
  // numpy 的成對加總，順序和它一樣
  function pw(d, a, n) {
    if (n < 8) {
      let r = 0;
      for (let i = 0; i < n; i++) r += d[a + i];
      return r;
    }
    if (n <= 128) {
      let r0 = d[a], r1 = d[a + 1], r2 = d[a + 2], r3 = d[a + 3], r4 = d[a + 4], r5 = d[a + 5], r6 = d[a + 6], r7 = d[a + 7], i;
      for (i = 8; i < n - (n % 8); i += 8) {
        r0 += d[a + i];
        r1 += d[a + i + 1];
        r2 += d[a + i + 2];
        r3 += d[a + i + 3];
        r4 += d[a + i + 4];
        r5 += d[a + i + 5];
        r6 += d[a + i + 6];
        r7 += d[a + i + 7];
      }
      let r = r0 + r1 + (r2 + r3) + (r4 + r5 + (r6 + r7));
      for (; i < n; i++) r += d[a + i];
      return r;
    }
    let m = Math.floor(n / 2);
    m -= m % 8;
    return pw(d, a, m) + pw(d, a + m, n - m);
  }
  function red(x, ax, whole, line, cols) {
    x = as(x);
    if (ax === undefined || ax === null || x.shape.length === 1) return whole(x.d, 0, x.d.length);
    const n = x.shape.length;
    if (ax < 0) ax += n;
    if (ax === n - 1) {
      const m = x.shape[n - 1],
        r = x.d.length / m,
        o = new Float64Array(r);
      for (let i = 0; i < r; i++) o[i] = line(x.d, i * m, m);
      return new ND(o, x.shape.slice(0, -1), 'f');
    }
    if (n === 2 && ax === 0) return cols(x);
    bad('沒有這個方向');
  }
  const sum = (x, ax) =>
    red(x, ax, pw, pw, (x) => {
      const [n, m] = x.shape,
        o = new Float64Array(m),
        d = x.d;
      for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) o[j] += d[i * m + j];
      return new ND(o, [m], 'f');
    });
  const ext = (g) => {
    const w = (d, a, n) => {
      let r = d[a];
      for (let i = 1; i < n; i++) if (g(d[a + i], r)) r = d[a + i];
      return r;
    };
    return (x, ax) => red(x, ax, w, w, (x) => np.array(x.T.rows().map((v) => w(v.d, 0, v.d.length))));
  };
  const arg = (g) => {
    const w = (d, a, n) => {
      let r = 0;
      for (let i = 1; i < n; i++) if (g(d[a + i], d[a + r])) r = i;
      return r;
    };
    return (x, ax) => red(x, ax, w, w, (x) => np.array(x.T.rows().map((v) => w(v.d, 0, v.d.length))));
  };
  const list = (x) => (x instanceof ND ? (x.shape.length === 1 ? x.rows() : x.rows().map(list)) : x);
  const med = (a) => {
    a.sort((x, y) => x - y);
    const n = a.length,
      m = n >> 1;
    return n ? (n % 2 ? a[m] : (a[m - 1] + a[m]) / 2) : NaN;
  };
  const np = {
    nan: NaN,
    int64: 'i',
    int8: 'i',
    log2_: (x) => un(x, Math.log2),
    array: arr,
    zeros: (s, t) => new ND(mkd(prod(isA(s) ? s : [s]), kd(t) || 'f'), isA(s) ? s.slice() : [s], kd(t) || 'f'),
    full: (s, v, t) => {
      const o = np.zeros(s, t);
      o.d.fill(v);
      return o;
    },
    arange: (n) => np.array(Array.from({ length: n }, (_, i) => i)),
    maximum: (a, b) => (typeof a === 'number' && typeof b === 'number' ? Math.max(a, b) : op(a, b, null, 'f', 'M')),
    minimum: (a, b) => (typeof a === 'number' && typeof b === 'number' ? Math.min(a, b) : op(a, b, null, 'f', 'm')),
    where: (c, a, b) => {
      const z = as(c);
      const f = (v) => (v instanceof ND ? (same(v.shape, z.shape) ? (i) => v.d[i] : bad('where')) : () => v),
        p = f(a),
        q = f(b),
        o = new Float64Array(z.d.length);
      for (let i = 0; i < o.length; i++) o[i] = z.d[i] ? p(i) : q(i);
      return new ND(o, z.shape.slice(), 'f');
    },
    nonzero: (x) => {
      x = as(x);
      const o = [];
      for (let i = 0; i < x.d.length; i++) if (x.d[i]) o.push(i);
      return [new ND(Float64Array.from(o), [o.length], 'i')];
    },
    isnan: (x) => un(x, (v) => v !== v, 'b'),
    isinf: (x) => un(x, (v) => v === Infinity || v === -Infinity, 'b'),
    exp: (x) => un(x, Math.exp),
    sqrt: (x) => un(x, Math.sqrt),
    abs: (x) => un(x, Math.abs),
    floor: (x) => un(x, Math.floor),
    divide: (a, b) => R.div(a, b),
    outer: (a, b) => {
      a = as(a).d;
      b = as(b).d;
      const n = a.length,
        m = b.length,
        o = new Float64Array(n * m);
      for (let i = 0, z = 0; i < n; i++) for (let j = 0; j < m; j++) o[z++] = a[i] * b[j];
      return new ND(o, [n, m], 'f');
    },
    fill_diagonal: (x, v) => {
      const m = x.shape[1];
      for (let i = 0; i < x.shape[0] && i < m; i++) x.d[i * m + i] = v;
      return null;
    },
    diag: (x) => np.array(Array.from({ length: x.shape[0] }, (_, i) => x.d[i * x.shape[1] + i])),
    argsort: (x) => {
      const d = as(x).d,
        o = Array.from(d, (_, i) => i);
      o.sort((a, b) => d[a] - d[b] || a - b || 0);
      if (d.some((v) => v === Infinity || v === -Infinity)) o.sort((a, b) => (d[a] < d[b] ? -1 : d[a] > d[b] ? 1 : a - b));
      return new ND(Float64Array.from(o), [o.length], 'i');
    },
    sort: (x) => new ND(Float64Array.from(as(x).d).sort(), as(x).shape.slice(), 'f'),
    median: (x) => med(Array.from(as(x).d)),
    percentile: (x, q) => {
      const a = Array.from(as(x).d).sort((x, y) => x - y),
        f = (q) => {
          const v = (q / 100) * (a.length - 1),
            i = Math.floor(v),
            t = v - i,
            p = a[i],
            r = a[Math.min(i + 1, a.length - 1)],
            d = r - p;
          return t >= 0.5 ? r - d * (1 - t) : p + d * t;
        };
      return isA(q) ? np.array(q.map(f)) : f(q);
    },
    stack: (L, ax) => {
      L = L.map(as);
      const n = L[0].d.length,
        z = np.zeros([L.length, n]);
      L.forEach((v, i) => z.d.set(v.d, i * n));
      return ax === 1 ? z.T : z;
    },
    vstack: (L) => {
      L = R.it(L).map(as);
      const m = L[0].shape[1] ?? L[0].d.length,
        o = [];
      for (const v of L) for (const x of v.d) o.push(x);
      return new ND(Float64Array.from(o), [o.length / m, m], 'f');
    },
    nan_to_num: (x) => un(x, (v) => (v !== v ? 0 : v)),
    nanmin: (x) => as(x).d.reduce((a, v) => (v !== v ? a : Math.min(a, v)), Infinity),
    nanmax: (x) => as(x).d.reduce((a, v) => (v !== v ? a : Math.max(a, v)), -Infinity),
    mean: (x) => {
      x = as(x);
      return pw(x.d, 0, x.d.length) / x.d.length;
    },
    hypot: (a, b) => op(a, b, (x, y) => Math.sqrt(x * x + y * y)),
    diff: (x, n, ax) => {
      x = as(x);
      if (x.shape.length === 1) return op(new ND(x.d.subarray(1), [x.d.length - 1], 'f'), new ND(x.d.subarray(0, -1), [x.d.length - 1], 'f'), (a, b) => a - b);
      const [r, c] = x.shape;
      return op(new ND(x.d.subarray(c), [r - 1, c], 'f'), new ND(x.d.subarray(0, -c), [r - 1, c], 'f'), (a, b) => a - b);
    },
    cumsum: (x) => {
      let s = 0;
      return un(x, (v) => (s += v));
    },
    linspace: (a, b, n) => {
      const s = (b - a) / (n - 1),
        o = Array.from({ length: n }, (_, i) => i * s + a);
      o[n - 1] = b;
      return np.array(o);
    },
    interp: (x, xp, fp) => {
      const X = as(xp).d,
        F = as(fp).d,
        n = X.length;
      return un(x, (v) => {
        if (v !== v) return v;
        if (v > X[n - 1]) return F[n - 1];
        if (v < X[0]) return F[0];
        let lo = 0,
          hi = n;
        while (lo < hi) {
          const m = (lo + hi) >> 1;
          if (v >= X[m]) lo = m + 1;
          else hi = m;
        }
        const j = lo - 1;
        if (j === n - 1) return F[j];
        if (X[j] === v) return F[j];
        const s = (F[j + 1] - F[j]) / (X[j + 1] - X[j]);
        let r = s * (v - X[j]) + F[j];
        if (r !== r) {
          r = s * (v - X[j + 1]) + F[j + 1];
          if (r !== r && F[j] === F[j + 1]) r = F[j];
        }
        return r;
      });
    },
    ptp: (x, ax) => R.sub(R.m_max(x, ax), R.m_min(x, ax)),
    roll: (x, k, ax) => {
      const [n, m] = x.shape,
        o = new Float64Array(n * m);
      for (let i = 0; i < n; i++) o.set(x.d.subarray(i * m, i * m + m), ((((i + k) % n) + n) % n) * m);
      return new ND(o, [n, m], 'f');
    },
    c_: (...a) => {
      a = a.map(as);
      const n = a[0].shape[0],
        w = a.map((v) => v.shape[1] ?? 1),
        m = w.reduce((x, y) => x + y),
        o = new Float64Array(n * m);
      for (let i = 0; i < n; i++) {
        let z = i * m;
        a.forEach((v, k) => {
          for (let j = 0; j < w[k]; j++) o[z++] = v.d[i * w[k] + j];
        });
      }
      return new ND(o, [n, m], 'f');
    },
    r_: (...a) => np.array(a.flatMap((v) => (v instanceof ND ? Array.from(v.d) : [v]))),
  };
  // 一組索引選到哪幾格：回傳 [形狀, 位置]
  function sel(x, I) {
    const st = [];
    let z = 1;
    for (let i = x.shape.length - 1; i >= 0; i--) {
      st[i] = z;
      z *= x.shape[i];
    }
    const ax = [];
    let k = 0,
      many = 0;
    for (const i of I) {
      if (i === null) {
        ax.push({ n: 1, v: [0] });
        continue;
      }
      const n = x.shape[k],
        s = st[k++];
      if (typeof i === 'number') {
        ax.push({ v: [(i < 0 ? i + n : i) * s], one: 1 });
      } else if (i instanceof Sl) {
        const [a, b, c] = lim(i.a, i.b, i.c, n),
          v = [];
        for (let j = a; c > 0 ? j < b : j > b; j += c) v.push(j * s);
        ax.push({ v });
      } else {
        const a = i instanceof ND && i.k === 'b' ? np.nonzero(i)[0].d : as(i).d;
        ax.push({ v: Array.from(a, (j) => (j < 0 ? j + n : j) * s), f: 1 });
        many++;
      }
    }
    for (; k < x.shape.length; k++) ax.push({ v: Array.from({ length: x.shape[k] }, (_, j) => j * st[k]) });
    if (many > 1) {
      const F = ax.filter((a) => a.f),
        n = F[0].v.length;
      if (ax.length !== F.length) bad('索引');
      return [[n], Array.from({ length: n }, (_, i) => F.reduce((s, a) => s + a.v[i], 0))];
    }
    let p = [0];
    for (const a of ax) {
      const q = [];
      for (const u of p) for (const v of a.v) q.push(u + v);
      p = q;
    }
    return [ax.filter((a) => !a.one).map((a) => a.v.length), p];
  }
  class Sl {
    constructor(a, b, c) {
      this.a = a;
      this.b = b;
      this.c = c;
    }
  }
  const lim = (a, b, c, n) => {
    c = c ?? 1;
    const f = (v, d, lo, hi) => (v === null || v === undefined ? d : ((v = v < 0 ? v + n : v), v < lo ? lo : v > hi ? hi : v));
    return c > 0 ? [f(a, 0, 0, n), f(b, n, 0, n), c] : [f(a, n - 1, -1, n - 1), f(b, -1, -1, n - 1), c];
  };
  const take = (x, i) => {
    // x[陣列]
    if (i.k === 'b') {
      if (i.shape.length === x.shape.length) {
        const o = [];
        for (let j = 0; j < i.d.length; j++) if (i.d[j]) o.push(x.d[j]);
        return new ND(x.k === 'b' ? Uint8Array.from(o) : Float64Array.from(o), [o.length], x.k);
      }
      i = np.nonzero(i)[0];
    }
    const r = x.shape.slice(1),
      z = prod(r),
      o = mkd(i.d.length * z, x.k);
    if (z === 1 && !r.length) {
      const n = x.d.length;
      for (let j = 0; j < i.d.length; j++) o[j] = x.d[i.d[j] < 0 ? i.d[j] + n : i.d[j]];
    } else for (let j = 0; j < i.d.length; j++) o.set(x.d.subarray(i.d[j] * z, i.d[j] * z + z), j * z);
    return new ND(o, i.shape.concat(r), x.k);
  };
  const put = (x, p, v) => {
    if (typeof v === 'number' || typeof v === 'boolean') for (const i of p) x.d[i] = v;
    else {
      const d = as(v).d;
      if (d.length !== p.length) bad('放不進去');
      for (let i = 0; i < p.length; i++) x.d[p[i]] = d[i];
    }
  };
  const rowv = (x, i) => {
    const n = x.shape[0];
    if (i < 0) i += n;
    if (x.shape.length === 1) return x.k === 'b' ? !!x.d[i] : x.d[i];
    const r = x.shape.slice(1),
      z = prod(r);
    return new ND(x.d.subarray(i * z, i * z + z), r, x.k);
  };
  // ---------- SHA ----------
  const K2 = new Int32Array([0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3, 0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2]);
  const WW = new Int32Array(64),
    BF = new Uint8Array(4096);
  const utf = (s) => {
    let n = 0;
    for (let i = 0; i < s.length; i++) {
      let c = s.charCodeAt(i);
      if (c < 128) BF[n++] = c;
      else if (c < 2048) {
        BF[n++] = 192 | (c >> 6);
        BF[n++] = 128 | (c & 63);
      } else if (c >= 0xd800 && c < 0xdc00) {
        c = 0x10000 + ((c - 0xd800) << 10) + s.charCodeAt(++i) - 0xdc00;
        BF[n++] = 240 | (c >> 18);
        BF[n++] = 128 | ((c >> 12) & 63);
        BF[n++] = 128 | ((c >> 6) & 63);
        BF[n++] = 128 | (c & 63);
      } else {
        BF[n++] = 224 | (c >> 12);
        BF[n++] = 128 | ((c >> 6) & 63);
        BF[n++] = 128 | (c & 63);
      }
    }
    return n;
  };
  const HH = new Int32Array(8);
  function sha(s) {
    // 結果放在 HH
    let n = utf(s);
    const bits = n * 8;
    BF[n++] = 128;
    while (n % 64 !== 56) BF[n++] = 0;
    BF[n++] = 0;
    BF[n++] = 0;
    BF[n++] = 0;
    BF[n++] = 0;
    BF[n++] = bits >>> 24;
    BF[n++] = (bits >>> 16) & 255;
    BF[n++] = (bits >>> 8) & 255;
    BF[n++] = bits & 255;
    let h0 = 0x6a09e667, h1 = 0xbb67ae85 | 0, h2 = 0x3c6ef372, h3 = 0xa54ff53a | 0, h4 = 0x510e527f, h5 = 0x9b05688c | 0, h6 = 0x1f83d9ab, h7 = 0x5be0cd19;
    for (let o = 0; o < n; o += 64) {
      for (let i = 0; i < 16; i++) {
        const z = o + i * 4;
        WW[i] = (BF[z] << 24) | (BF[z + 1] << 16) | (BF[z + 2] << 8) | BF[z + 3];
      }
      for (let i = 16; i < 64; i++) {
        const x = WW[i - 15],
          y = WW[i - 2];
        WW[i] = (WW[i - 16] + (((x >>> 7) | (x << 25)) ^ ((x >>> 18) | (x << 14)) ^ (x >>> 3)) + WW[i - 7] + (((y >>> 17) | (y << 15)) ^ ((y >>> 19) | (y << 13)) ^ (y >>> 10))) | 0;
      }
      let a = h0, b = h1, c = h2, d = h3, e = h4, f = h5, g = h6, h = h7;
      for (let i = 0; i < 64; i++) {
        const t = (h + (((e >>> 6) | (e << 26)) ^ ((e >>> 11) | (e << 21)) ^ ((e >>> 25) | (e << 7))) + ((e & f) ^ (~e & g)) + K2[i] + WW[i]) | 0,
          u = ((((a >>> 2) | (a << 30)) ^ ((a >>> 13) | (a << 19)) ^ ((a >>> 22) | (a << 10))) + ((a & b) ^ (a & c) ^ (b & c))) | 0;
        h = g;
        g = f;
        f = e;
        e = (d + t) | 0;
        d = c;
        c = b;
        b = a;
        a = (t + u) | 0;
      }
      h0 = (h0 + a) | 0;
      h1 = (h1 + b) | 0;
      h2 = (h2 + c) | 0;
      h3 = (h3 + d) | 0;
      h4 = (h4 + e) | 0;
      h5 = (h5 + f) | 0;
      h6 = (h6 + g) | 0;
      h7 = (h7 + h) | 0;
    }
    HH[0] = h0;
    HH[1] = h1;
    HH[2] = h2;
    HH[3] = h3;
    HH[4] = h4;
    HH[5] = h5;
    HH[6] = h6;
    HH[7] = h7;
    return h0 >>> 0;
  }
  function sha512(bytes) {
    // 只給文字種子用，很少呼叫
    const M = (1n << 64n) - 1n,
      P = [];
    for (let c = 2; P.length < 80; c++) if (P.every((p) => c % p)) P.push(c);
    const root = (p, e) => {
        // 小數部分的前 64 位
        let lo = 0n,
          hi = 1n << 70n;
        const t = BigInt(p) << (e === 2n ? 128n : 192n);
        while (hi - lo > 1n) {
          const m = (lo + hi) >> 1n;
          if (m ** e <= t) lo = m;
          else hi = m;
        }
        return lo & M;
      },
      K = P.map((p) => root(p, 3n)),
      H = P.slice(0, 8).map((p) => root(p, 2n)),
      ro = (x, n) => ((x >> n) | (x << (64n - n))) & M;
    const b = [...bytes, 128];
    while (b.length % 128 !== 112) b.push(0);
    const L = BigInt(bytes.length * 8);
    for (let i = 15; i >= 0; i--) b.push(Number((L >> BigInt(i * 8)) & 255n));
    for (let o = 0; o < b.length; o += 128) {
      const w = [];
      for (let i = 0; i < 16; i++) {
        let v = 0n;
        for (let j = 0; j < 8; j++) v = (v << 8n) | BigInt(b[o + i * 8 + j]);
        w.push(v);
      }
      for (let i = 16; i < 80; i++) w.push((w[i - 16] + (ro(w[i - 15], 1n) ^ ro(w[i - 15], 8n) ^ (w[i - 15] >> 7n)) + w[i - 7] + (ro(w[i - 2], 19n) ^ ro(w[i - 2], 61n) ^ (w[i - 2] >> 6n))) & M);
      let [a, c, d, e, f, g, h, k] = H;
      for (let i = 0; i < 80; i++) {
        const t = (k + (ro(f, 14n) ^ ro(f, 18n) ^ ro(f, 41n)) + ((f & g) ^ (~f & M & h)) + K[i] + w[i]) & M,
          u = ((ro(a, 28n) ^ ro(a, 34n) ^ ro(a, 39n)) + ((a & c) ^ (a & d) ^ (c & d))) & M;
        k = h;
        h = g;
        g = f;
        f = (e + t) & M;
        e = d;
        d = c;
        c = a;
        a = (t + u) & M;
      }
      [a, c, d, e, f, g, h, k].forEach((v, i) => (H[i] = (H[i] + v) & M));
    }
    return H.flatMap((v) => Array.from({ length: 8 }, (_, i) => Number((v >> BigInt(56 - i * 8)) & 255n)));
  }
  const rep = (v) => (typeof v === 'number' ? '' + v : typeof v === 'string' ? "'" + v + "'" : v === null || v === undefined ? 'None' : typeof v === 'boolean' ? (v ? 'True' : 'False') : '(' + v.map(rep).join(', ') + (v.length === 1 ? ',)' : ')'));
  // ---------- 亂數：和 Python 的 random.Random 一樣 ----------
  class Random {
    constructor(seed) {
      let key;
      if (typeof seed === 'string') {
        const b = Array.from(BF.subarray(0, utf(seed)));
        const all = b.concat(sha512(b));
        key = [];
        for (let i = all.length; i > 0; i -= 4) key.push(((all[i - 1] ?? 0) | ((all[i - 2] ?? 0) << 8) | ((all[i - 3] ?? 0) << 16) | ((all[i - 4] ?? 0) << 24)) >>> 0);
        while (key.length > 1 && key[key.length - 1] === 0) key.pop();
      } else {
        seed = Math.abs(seed);
        key = seed ? [] : [0];
        while (seed) {
          key.push(seed % 4294967296);
          seed = Math.floor(seed / 4294967296);
        }
      }
      const m = (this.m = new Uint32Array(624));
      m[0] = 19650218;
      for (let i = 1; i < 624; i++) m[i] = Math.imul(1812433253, m[i - 1] ^ (m[i - 1] >>> 30)) + i;
      let i = 1,
        j = 0;
      for (let k = Math.max(624, key.length); k; k--) {
        m[i] = (m[i] ^ Math.imul(m[i - 1] ^ (m[i - 1] >>> 30), 1664525)) + key[j] + j;
        i++;
        j++;
        if (i >= 624) {
          m[0] = m[623];
          i = 1;
        }
        if (j >= key.length) j = 0;
      }
      for (let k = 623; k; k--) {
        m[i] = (m[i] ^ Math.imul(m[i - 1] ^ (m[i - 1] >>> 30), 1566083941)) - i;
        i++;
        if (i >= 624) {
          m[0] = m[623];
          i = 1;
        }
      }
      m[0] = 0x80000000;
      this.i = 624;
    }
    u32() {
      const m = this.m;
      if (this.i >= 624) {
        for (let k = 0; k < 624; k++) {
          const y = (m[k] & 0x80000000) | (m[(k + 1) % 624] & 0x7fffffff);
          m[k] = m[(k + 397) % 624] ^ (y >>> 1) ^ (y & 1 ? 0x9908b0df : 0);
        }
        this.i = 0;
      }
      let y = m[this.i++];
      y ^= y >>> 11;
      y ^= (y << 7) & 0x9d2c5680;
      y ^= (y << 15) & 0xefc60000;
      y ^= y >>> 18;
      return y >>> 0;
    }
    random() {
      const a = this.u32() >>> 5,
        b = this.u32() >>> 6;
      return (a * 67108864 + b) / 9007199254740992;
    }
    below(n) {
      const k = 32 - Math.clz32(n);
      let r = this.u32() >>> (32 - k);
      while (r >= n) r = this.u32() >>> (32 - k);
      return r;
    }
  }
  // ---------- 正規表示式 ----------
  const RC = new Map();
  const rx = (p) => {
    if (p instanceof RegExp) p = p.source;
    let r = RC.get(p);
    if (!r) {
      const q = p.replace(/\(\?P</g, '(?<');
      r = { p, g: new RegExp(q, 'g'), y: new RegExp(q, 'y'), f: new RegExp('^(?:' + q + ')$'), s: new RegExp(q) };
      RC.set(p, r);
    }
    return r;
  };
  const TC = new Map();
  const tpl = (r) => {
    let t = TC.get(r);
    if (!t) {
      t = [];
      let last = 0;
      for (const g of r.matchAll(/\\(\d)|\\\\/g)) {
        if (g.index > last) t.push(r.slice(last, g.index));
        t.push(g[1] ? +g[1] : '\\');
        last = g.index + g[0].length;
      }
      if (last < r.length) t.push(r.slice(last));
      TC.set(r, t);
    }
    return t;
  };
  const rsub = (R_, r, s, count) => {
    const g = R_.g,
      t = tpl(r);
    g.lastIndex = 0;
    let n = 0;
    return s.replace(g, (...m) => {
      if (count && n >= count) return m[0];
      n++;
      let o = '';
      for (const x of t) o += typeof x === 'number' ? (m[x] ?? '') : x;
      return o;
    });
  };
  const mat = (g) => (g ? g : null);
  // ---------- 比大小 ----------
  const eq = (a, b) => {
    if (a === b) return true;
    const t = typeof a,
      u = typeof b;
    if (t !== 'object' && u !== 'object') return (t === 'boolean' || u === 'boolean') && t !== 'string' && u !== 'string' && a !== undefined && b !== undefined ? +a === +b : a == null && b == null;
    if (a instanceof ND || b instanceof ND) return op(a, b, null, 'b', '=');
    if (a == null || b == null) return a == null && b == null;
    if (isA(a)) {
      if (!isA(b) || a.length !== b.length) return false;
      for (let i = 0; i < a.length; i++) if (a[i] !== b[i] && !eq(a[i], b[i])) return false;
      return true;
    }
    if (a instanceof Dict && b instanceof Dict) {
      if (a.m.size !== b.m.size) return false;
      for (const [k, v] of a.m) if (!b.m.has(k) || !eq(v, b.m.get(k))) return false;
      return true;
    }
    if (a instanceof PSet && b instanceof PSet) return a.m.size === b.m.size && [...a.m.keys()].every((k) => b.m.has(k));
    return false;
  };
  const cmp = (a, b) => {
    if (typeof a === 'string' && typeof b === 'string') return a < b ? -1 : a > b ? 1 : 0;
    if (isA(a) && isA(b)) {
      const n = Math.min(a.length, b.length);
      for (let i = 0; i < n; i++) {
        const x = a[i],
          y = b[i];
        if (x === y) continue;
        if (typeof x === 'number' && typeof y === 'number') return x < y ? -1 : 1;
        const c = cmp(x, y);
        if (c) return c;
      }
      return a.length - b.length;
    }
    if ((typeof a === 'number' || typeof a === 'boolean') && (typeof b === 'number' || typeof b === 'boolean')) return +a < +b ? -1 : +a > +b ? 1 : 0;
    return bad('不能比大小 ' + typeof a + ' ' + typeof b + ' ' + String(a).slice(0, 40) + ' ' + String(b).slice(0, 40));
  };
  const rel = (f, g, c) => (a, b) => {
    if (typeof a === 'number' && typeof b === 'number') return f(a, b);
    if (a instanceof ND || b instanceof ND) return op(a, b, (x, y) => (f(x, y) ? 1 : 0), 'b', c);
    if (a instanceof PSet && b instanceof PSet) return g(a.m, b.m);
    return f(cmp(a, b), 0);
  };
  const sub_ = (a, b) => a.size <= b.size && [...a.keys()].every((k) => b.has(k));
  const ari = (c, f, g) => (a, b) => (typeof a === 'number' && typeof b === 'number' ? f(a, b) : a instanceof ND || b instanceof ND ? op(a, b, f, 'f', c) : g ? g(a, b) : num2(a, b, f));
  const num2 = (a, b, f) => ((typeof a === 'number' || typeof a === 'boolean') && (typeof b === 'number' || typeof b === 'boolean') ? f(+a, +b) : bad('不能算 ' + typeof a + ' ' + typeof b));
  const T32 = 4294967296;
  const bits = (f) => (a, b) => (a >= 0 && b >= 0 && a < 2147483648 && b < 2147483648 ? f(a, b) : f(Math.floor(a / T32), Math.floor(b / T32)) * T32 + (f(a % T32 | 0, b % T32 | 0) >>> 0));
  const bw = (c, f, s) => (a, b) => {
    if (typeof a === 'boolean' && typeof b === 'boolean') return !!f(+a, +b);
    if (a instanceof PSet) return s(a, b);
    if (a instanceof ND || b instanceof ND) return op(a, b, f, 'b', c);
    return bits(f)(+a, +b);
  };
  const cp = (s) => {
    const o = new PSet();
    for (const [k, v] of s.m) o.m.set(k, v);
    return o;
  };
  const inpl = (c) => (a, b) => {
    // ND 就地改
    if (b instanceof ND) {
      if (same(a.shape, b.shape)) ker(c, a.d, 0, 1, b.d, 0, 1, a.d, 0, a.d.length);
      else a.d.set(op(a, b, null, 'f', c).d);
    } else {
      ONE[1][0] = +b;
      ker(c, a.d, 0, 1, ONE[1], 0, 0, a.d, 0, a.d.length);
    }
    return a;
  };
  const ia = inpl('+'),
    is = inpl('-'),
    im = inpl('*');
  const str = (x) => (typeof x === 'string' ? x : typeof x === 'number' ? '' + x : x === null || x === undefined ? 'None' : typeof x === 'boolean' ? (x ? 'True' : 'False') : rep(x));
  const hev = (x) => {
    // 四捨六入五成雙
    const f = Math.floor(x),
      d = x - f;
    return d < 0.5 ? f : d > 0.5 ? f + 1 : f % 2 === 0 ? f : f + 1;
  };
  const sig = (v, n) => {
    // 留 n 位有效數字，剛好一半的進到雙數
    const e = Math.floor(Math.log10(Math.abs(v))) - n + 1,
      p = 10 ** e;
    if (e > 0 && Math.abs(v % p) === p / 2) return hev(v / p) * p;
    return Number(v.toPrecision(n));
  };
  const plain = (x) => {
    if (x === null || x === undefined) return null;
    if (typeof x !== 'object') return x;
    if (isA(x)) return x.map(plain);
    if (x instanceof Dict) {
      const o = {};
      for (const [k, v] of x.items()) o[k === null ? 'null' : k] = plain(v);
      return o;
    }
    if (x instanceof ND) return list(x);
    if (x instanceof PSet) bad('集合不能存檔');
    return x;
  };
  const pyify = (x) => {
    if (x === null || typeof x !== 'object') return x;
    if (isA(x)) {
      const n = x.length,
        o = Array(n);
      for (let i = 0; i < n; i++) {
        const v = x[i];
        o[i] = v === null || typeof v !== 'object' ? v : pyify(v);
      }
      return o;
    }
    const d = new Dict();
    for (const k in x) d.m.set(k, pyify(x[k]));
    return d;
  };
  const gather = (a, key, rev) => {
    const n = a.length;
    if (!key) {
      let nu = true;
      for (let i = 0; i < n; i++)
        if (typeof a[i] !== 'number') {
          nu = false;
          break;
        }
      return nu ? a.sort(rev ? (x, y) => y - x : (x, y) => x - y) : a.sort(rev ? (x, y) => cmp(y, x) : cmp);
    }
    const k = Array(n);
    let nu = true;
    for (let i = 0; i < n; i++) {
      const v = (k[i] = key(a[i]));
      if (typeof v !== 'number') nu = false;
    }
    const ix = Array(n);
    for (let i = 0; i < n; i++) ix[i] = i;
    ix.sort(nu ? (rev ? (x, y) => k[y] - k[x] : (x, y) => k[x] - k[y]) : rev ? (x, y) => cmp(k[y], k[x]) : (x, y) => cmp(k[x], k[y]));
    const b = ix.map((i) => a[i]);
    for (let i = 0; i < n; i++) a[i] = b[i];
    return a;
  };
  const best = (g) => (x, key, d) => {
    const a = R.it(x);
    if (!a.length) return d === undefined ? bad('空的') : d;
    let r = a[0],
      k = key ? key(r) : r;
    for (let i = 1; i < a.length; i++) {
      const v = key ? key(a[i]) : a[i];
      if (g(v, k)) {
        k = v;
        r = a[i];
      }
    }
    return r;
  };
  let pend = null;
  const R = {
    np,
    Dict,
    PSet,
    ND,
    plain,
    pyify,
    bad,
    eq,
    cmp,
    t: (x) => {
      switch (typeof x) {
        case 'boolean':
          return x;
        case 'number':
          return x !== 0;
        case 'string':
          return x !== '';
        case 'undefined':
          return false;
        case 'function':
          return true;
      }
      if (x === null) return false;
      if (isA(x)) return x.length > 0;
      if (x instanceof Dict || x instanceof PSet) return x.m.size > 0;
      if (x instanceof ND) return x.d.length === 1 ? !!x.d[0] : bad('整個陣列不能當真假');
      return true;
    },
    ne: (a, b) => {
      const r = eq(a, b);
      return r instanceof ND ? R.inv(r) : !r;
    },
    lt: rel((a, b) => a < b, (a, b) => a.size < b.size && sub_(a, b), '<'),
    le: rel((a, b) => a <= b, sub_, '<='),
    gt: rel((a, b) => a > b, (a, b) => a.size > b.size && sub_(b, a), '>'),
    ge: rel((a, b) => a >= b, (a, b) => sub_(b, a), '>='),
    add: ari(
      '+',
      (a, b) => a + b,
      (a, b) => (typeof a === 'string' && typeof b === 'string' ? a + b : isA(a) && isA(b) ? a.concat(b) : num2(a, b, (x, y) => x + y))
    ),
    sub: ari(
      '-',
      (a, b) => a - b,
      (a, b) => {
        if (!(a instanceof PSet)) return num2(a, b, (x, y) => x - y);
        const o = new PSet();
        for (const [k, v] of a.m) if (!b.m.has(k)) o.m.set(k, v);
        return o;
      }
    ),
    mul: ari(
      '*',
      (a, b) => a * b,
      (a, b) => {
        if (typeof a === 'number' && typeof b !== 'boolean') [a, b] = [b, a];
        if (typeof a === 'string') return a.repeat(Math.max(0, b));
        if (isA(a)) {
          const o = [];
          for (let i = 0; i < b; i++) for (let j = 0; j < a.length; j++) o.push(a[j]);
          return o;
        }
        return num2(a, b, (x, y) => x * y);
      }
    ),
    div: ari('/', (a, b) => a / b),
    fd: ari('//', (a, b) => Math.floor(a / b)),
    mod: ari('%', (a, b) => ((a % b) + b) % b),
    pow: ari('^', Math.pow),
    neg: (a) => (typeof a === 'number' ? -a : a instanceof ND ? un(a, (x) => -x) : -a),
    inv: (a) => (a instanceof ND ? un(a, (x) => (x ? 0 : 1), 'b') : -a - 1),
    and: bw('&', (a, b) => a & b, (a, b) => {
      const o = new PSet();
      for (const [k, v] of a.m) if (b.m.has(k)) o.m.set(k, v);
      return o;
    }),
    or: bw('|', (a, b) => a | b, (a, b) => {
      const o = cp(a);
      for (const [k, v] of b.m) if (!o.m.has(k)) o.m.set(k, v);
      return o;
    }),
    xor: bw('x', (a, b) => a ^ b, (a, b) => R.or(R.sub(a, b), R.sub(b, a))),
    shl: (a, b) => a * 2 ** b,
    shr: (a, b) => (a >= 0 && a < 2147483648 && b < 32 ? a >> b : Math.floor(a / 2 ** b)),
    mat: (a, b) => {
      const [n, p] = a.shape,
        m = b.shape[1] ?? 1,
        o = new Float64Array(n * m),
        A = a.d,
        B = b.d;
      for (let i = 0; i < n; i++)
        for (let k = 0; k < p; k++) {
          const v = A[i * p + k];
          if (v) for (let j = 0; j < m; j++) o[i * m + j] += v * B[k * m + j];
        }
      return new ND(o, b.shape.length > 1 ? [n, m] : [n], 'f');
    },
    iadd: (a, b) => {
      if (typeof a === 'number' && typeof b === 'number') return a + b;
      if (isA(a)) {
        const z = R.it(b);
        for (let i = 0, n = z.length; i < n; i++) a.push(z[i]);
        return a;
      }
      return a instanceof ND ? ia(a, b) : R.add(a, b);
    },
    isub: (a, b) => {
      if (typeof a === 'number' && typeof b === 'number') return a - b;
      if (a instanceof PSet) {
        for (const k of b.m.keys()) a.m.delete(k);
        return a;
      }
      return a instanceof ND ? is(a, b) : R.sub(a, b);
    },
    imul: (a, b) => (a instanceof ND ? im(a, b) : R.mul(a, b)),
    idiv: (a, b) => R.div(a, b),
    iand: (a, b) => R.and(a, b),
    ior: (a, b) => {
      if (a instanceof PSet) {
        for (const [k, v] of b.m) if (!a.m.has(k)) a.m.set(k, v);
        return a;
      }
      return R.or(a, b);
    },
    in: (x, y) => {
      if (isA(y)) {
        if (typeof x !== 'object' || x === null) {
          for (let i = 0; i < y.length; i++) if (y[i] === x) return true;
          if (typeof x !== 'boolean') return false;
        }
        for (let i = 0; i < y.length; i++) if (eq(y[i], x)) return true;
        return false;
      }
      if (typeof y === 'string') return y.includes(x);
      if (y instanceof Dict || y instanceof PSet) return y.has(x);
      if (y instanceof ND) return y.d.includes(x);
      return bad('in');
    },
    // ---------- 取值、放值 ----------
    ix: (x, i) => {
      if (isA(x)) {
        i = +i;
        const v = x[i < 0 ? i + x.length : i];
        return v === undefined ? bad('IndexError ' + i + '/' + x.length) : v;
      }
      if (x instanceof Dict) return x.at(i);
      if (typeof x === 'string') return x[i < 0 ? i + x.length : i] ?? bad('IndexError');
      if (x instanceof ND) return typeof i === 'number' ? rowv(x, i) : take(x, as(i));
      return bad('取不到 ' + typeof x + ' ' + String(i));
    },
    ixt: (x, i) => {
      if (x instanceof Dict) return x.at(i);
      if (i.length === 2 && typeof i[0] === 'number' && typeof i[1] === 'number' && x.shape.length === 2) {
        const [n, m] = x.shape,
          a = i[0] < 0 ? i[0] + n : i[0],
          b = i[1] < 0 ? i[1] + m : i[1],
          v = x.d[a * m + b];
        return x.k === 'b' ? !!v : v;
      }
      return R.nd(x, i);
    },
    gk: (x, k) => (x instanceof Dict ? (x.m.get(k) ?? (x.m.has(k) ? null : x.at(k))) : bad('不是字典 ' + k)),
    set: (x, i, v) => {
      if (isA(x)) {
        i = +i;
        if (i < 0) i += x.length;
        if (i >= x.length) bad('IndexError 放');
        x[i] = v;
      } else if (x instanceof Dict) x.set(i, v);
      else if (x instanceof ND) {
        if (typeof i === 'number') {
          if (x.shape.length === 1) x.d[i < 0 ? i + x.d.length : i] = v;
          else {
            const z = x.d.length / x.shape[0];
            if (typeof v === 'number') x.d.fill(v, i * z, i * z + z);
            else x.d.set(as(v).d, i * z);
          }
        } else {
          i = as(i);
          if (i.k === 'b' && i.shape.length === x.shape.length) {
            if (typeof v === 'number' || typeof v === 'boolean') {
              for (let j = 0; j < i.d.length; j++) if (i.d[j]) x.d[j] = v;
            } else put(x, np.nonzero(i)[0].d, v);
          } else put(x, sel(x, [i])[1], v);
        }
      } else bad('放不進去 ' + typeof x);
    },
    sett: (x, i, v) => {
      if (x instanceof Dict) x.set(i, v);
      else if (i.length === 2 && typeof i[0] === 'number' && typeof i[1] === 'number') {
        const [n, m] = x.shape;
        x.d[(i[0] < 0 ? i[0] + n : i[0]) * m + (i[1] < 0 ? i[1] + m : i[1])] = v;
      } else R.setnd(x, i, v);
    },
    S: (a, b, c) => new Sl(a, b, c),
    nd: (x, I) => {
      const [sh, p] = sel(x, I);
      if (!sh.length) return x.k === 'b' ? !!x.d[p[0]] : x.d[p[0]];
      const o = mkd(p.length, x.k),
        d = x.d;
      for (let i = 0; i < p.length; i++) o[i] = d[p[i]];
      return new ND(o, sh, x.k);
    },
    setnd: (x, I, v) => put(x, sel(x, I)[1], v),
    sl: (x, a, b, c) => {
      if (x instanceof ND) return R.nd(x, [new Sl(a, b, c)]);
      if (c === null && (a === null || a >= 0) && (b === null || b >= 0)) return x.slice(a ?? 0, b ?? undefined);
      const [i, j, s] = lim(a, b, c, x.length),
        o = [];
      for (let k = i; s > 0 ? k < j : k > j; k += s) o.push(x[k]);
      return typeof x === 'string' ? o.join('') : o;
    },
    setsl: (x, a, b, c, v) => {
      const [i, j] = lim(a, b, c, x.length);
      x.splice(i, Math.max(0, j - i), ...R.it(v));
    },
    del: (x, k) => {
      if (x instanceof Dict) x.del(k) || bad('KeyError del');
      else x.splice(k < 0 ? k + x.length : k, 1);
    },
    it: (x) => {
      if (isA(x)) return x;
      if (typeof x === 'string') return Array.from(x);
      if (x instanceof Dict) return x.keys();
      if (x instanceof PSet) {
        if (R.dbg && x.m.size > 1) R.dbg(x);
        return x.vals();
      }
      if (x instanceof ND) return x.rows();
      return bad('不能一個一個拿 ' + typeof x + ' ' + String(x).slice(0, 60));
    },
    u: (x) => (isA(x) ? x : R.it(x)),
    at: (o, k) => {
      const v = o[k];
      return typeof v === 'function' && !(k in {}) && !Object.prototype.hasOwnProperty.call(o, k) ? Object.assign(v.bind(o), { $p: v.$p, $r: v.$r }) : v;
    },
    bm: (o, k) => (...a) => R['m_' + k](o, ...a),
    // ---------- 函式 ----------
    fn: (f, p, r) => {
      f.$p = p;
      f.$r = r;
      return f;
    },
    tk: () => {
      const p = pend || new Dict();
      pend = null;
      return p;
    },
    kw: (f, a, k) => R.kwm(null, f, a, k),
    kwm: (o, f, a, k) => {
      if (typeof f === 'string') f = o[f];
      if (!f.$p) bad('不知道參數的名字 ' + f.name);
      let left = null;
      for (const [n, v] of k.items()) {
        const i = f.$p.indexOf(n);
        if (i >= 0) {
          while (a.length < i) a.push(undefined);
          a[i] = v;
        } else if (f.$r) (left ??= new Dict()).set(n, v);
        else bad('沒有這個參數 ' + n);
      }
      pend = left;
      return f.apply(o, a);
    },
    D: (e) => {
      const d = new Dict();
      if (e) for (let i = 0; i < e.length; i++) d.set(e[i][0], e[i][1]);
      return d;
    },
    dm: (...a) => {
      const d = new Dict();
      for (const x of a) for (const [k, v] of x instanceof Dict ? x.items() : R.it(x)) d.set(k, v);
      return d;
    },
    stop: () => bad('StopIteration'),
    exit: () => bad('EXIT'),
    // ---------- 內建 ----------
    b_len: (x) => (isA(x) || typeof x === 'string' ? x.length : x instanceof ND ? x.shape[0] : x.m.size),
    b_int: (x = 0, b) => (typeof x === 'number' ? Math.trunc(x) : typeof x === 'boolean' ? +x : typeof x === 'string' ? parseInt(x, b || 10) : x instanceof ND ? Math.trunc(x.d[0]) : bad('int')),
    b_float: (x = 0) => (typeof x === 'string' ? parseFloat(x) : x instanceof ND ? x.d[0] : +x),
    b_str: (x = '') => str(x),
    b_repr: rep,
    b_bool: (x) => R.t(x),
    b_abs: (x) => (x instanceof ND ? np.abs(x) : Math.abs(x)),
    b_round: (x, n) => {
      x = +x;
      if (n === undefined || n === null) return hev(x);
      const s = x.toFixed(n),
        p = 10 ** n;
      if (Math.abs(x) * p % 1 === 0.5 && (Math.abs(x) * p) / p === Math.abs(x)) return hev(x * p) / p;
      return +s;
    },
    b_sum: (x, s = 0) => {
      const a = R.it(x);
      if (!a.length) return s;
      if (typeof a[0] === 'object') return a.reduce((p, v) => R.add(p, v), s);
      let h = +s,
        l = 0;
      for (let i = 0; i < a.length; i++) {
        const v = +a[i],
          t = h + v;
        l += Math.abs(h) >= Math.abs(v) ? h - t + v : v - t + h;
        h = t;
      }
      return l && Number.isFinite(l) ? h + l : h;
    },
    b_max: (x) => R.b_maxk(x, null),
    b_min: (x) => R.b_mink(x, null),
    b_maxk: best((v, k) => (typeof v === 'number' && typeof k === 'number' ? v > k : cmp(v, k) > 0)),
    b_mink: best((v, k) => (typeof v === 'number' && typeof k === 'number' ? v < k : cmp(v, k) < 0)),
    max2: (a, b) => (R.gt(b, a) ? b : a),
    min2: (a, b) => (R.lt(b, a) ? b : a),
    b_any: (x) => R.it(x).some(R.t),
    b_all: (x) => R.it(x).every(R.t),
    b_sorted: (x, k, r) => gather(R.it(x).slice(), k, r),
    b_set: (x) => {
      const s = new PSet();
      if (x !== undefined) for (const v of R.it(x)) s.add(v);
      return s;
    },
    b_list: (x) => (x === undefined ? [] : R.it(x).slice()),
    b_dict: (x) => (x === undefined ? new Dict() : R.dm(x)),
    b_range: (a, b, c = 1) => {
      if (b === undefined) [a, b] = [0, a];
      const o = [];
      if (c > 0) for (let i = a; i < b; i += c) o.push(i);
      else for (let i = a; i > b; i += c) o.push(i);
      return o;
    },
    b_enumerate: (x, s = 0) => R.it(x).map((v, i) => [i + s, v]),
    b_zip: (...a) => {
      a = a.map(R.it);
      const n = Math.min(...a.map((v) => v.length)),
        o = Array(n);
      for (let i = 0; i < n; i++) o[i] = a.map((v) => v[i]);
      return o;
    },
    b_map: (f, ...a) => (a.length === 1 ? R.it(a[0]).map((v) => f(v)) : R.b_zip(...a).map((v) => f(...v))),
    b_reversed: (x) => R.it(x).slice().reverse(),
    b_Counter: (x) => {
      const d = new Dict();
      d.cn = true;
      if (x !== undefined) R.m_update(d, x);
      return d;
    },
    b_defaultdict: (f, x) => {
      const d = new Dict(f);
      if (x) for (const [k, v] of x.items()) d.set(k, v);
      return d;
    },
    b_deque: (x) => (x === undefined ? [] : R.it(x).slice()),
    b_bin: (x) => '0b' + x.toString(2),
    b_divmod: (a, b) => [R.fd(a, b), R.mod(a, b)],
    b_isqrt: (v) => R.isqrt(v),
    b_ord: (x) => x.charCodeAt(0),
    b_chr: (x) => String.fromCharCode(x),
    b_noseed: () => null,
    fromkeys: (x, v = null) => {
      const d = new Dict();
      for (const k of R.it(x)) if (!d.has(k)) d.set(k, v);
      return d;
    },
    maketrans: (a, b, c = '') => {
      const d = new Map();
      for (let i = 0; i < a.length; i++) d.set(a[i], b[i]);
      for (const x of c) d.set(x, '');
      return d;
    },
    isi: (x, t) =>
      t.some((k) =>
        k === 'int' ? typeof x === 'number' && Number.isInteger(x) : k === 'float' ? typeof x === 'number' && !Number.isInteger(x) : k === 'str' ? typeof x === 'string' : k === 'list' || k === 'tuple' ? isA(x) : k === 'dict' ? x instanceof Dict : k === 'set' ? x instanceof PSet : k === 'bool' ? typeof x === 'boolean' : bad('isinstance ' + k)
      ),
    type: (x) => ({ __name__: typeof x }),
    fmt: (x, s) => {
      if (!s) return str(x);
      let g = /^\.(\d+)f$/.exec(s);
      if (g) return x.toFixed(+g[1]);
      if (s === 'g') return '' + Number((+x).toPrecision(6));
      if (s === ',') return Math.round(x).toLocaleString('en');
      g = /^0?(\d+)d?$/.exec(s);
      if (g) return String(x).padStart(+g[1], s[0] === '0' ? '0' : ' ');
      return bad('格式 ' + s);
    },
    pct: (f, a) => {
      a = isA(a) ? a : [a];
      let i = 0;
      return f.replace(/%(?:(%)|(\.(\d+))?([dsfg]))/g, (_, p, q, n, t) => {
        if (p) return '%';
        const v = a[i++];
        if (t === 'd') return '' + Math.trunc(v);
        if (t === 's') return str(v);
        if (t === 'f') return v.toFixed(n === undefined ? 6 : +n);
        return v === 0 ? '0' : '' + sig(v, +n);
      });
    },
    dumps: (x, sort) => {
      const o = plain(x),
        s = (v) => (v === null || typeof v !== 'object' ? JSON.stringify(v) : isA(v) ? '[' + v.map(s).join(',') + ']' : '{' + (sort ? Object.keys(v).sort() : Object.keys(v)).map((k) => JSON.stringify(k) + ':' + s(v[k])).join(',') + '}');
      return s(o);
    },
    json: { loads: (s) => pyify(JSON.parse(s)) },
    log: (x, b) => (b === undefined ? Math.log(x) : Math.log(x) / Math.log(b)),
    rad: (x) => x * (Math.PI / 180),
    dist: (a, b) => Math.sqrt(a.reduce((s, v, i) => s + (v - b[i]) ** 2, 0)),
    isqrt: (v) => {
      let r = Math.floor(Math.sqrt(v));
      while (r * r > v) r--;
      while ((r + 1) * (r + 1) <= v) r++;
      return r;
    },
    h1000: (x) => sha(rep(x)) % 1000,
    hashlib: { sha256: (s) => ({ hex: (sha(s), Array.from(HH, (v) => (v >>> 0).toString(16).padStart(8, '0')).join('')) }) },
    unicodedata: { normalize: (f, s) => s.normalize(f) },
    random: { Random: (s) => new Random(s) },
    time: { time: () => Date.now() / 1000 },
    sys: { argv: [''] },
    re: {
      compile: (p) => rx(p),
      sub: (p, r, s, c = 0) => rsub(p.g ? p : rx(p), r, s, c),
      match: (p, s) => {
        const r = p.y ? p : rx(p);
        r.y.lastIndex = 0;
        return mat(r.y.exec(s));
      },
      search: (p, s) => mat((p.s ? p : rx(p)).s.exec(s)),
      fullmatch: (p, s) => mat((p.f ? p : rx(p)).f.exec(s)),
      findall: (p, s) => Array.from(s.matchAll((p.g ? p : rx(p)).g), (m) => (m.length === 1 ? m[0] : m.length === 2 ? (m[1] ?? '') : m.slice(1).map((v) => v ?? ''))),
    },
    csv: {
      reader: (h, d) => {
        // 只處理沒有跨行引號的檔
        return h
          .read()
          .replace(/\r/g, '')
          .split('\n')
          .filter((l) => l !== '')
          .map((l) =>
            l.includes('"')
              ? (() => {
                  const o = [];
                  let c = '',
                    q = false;
                  for (let i = 0; i < l.length; i++) {
                    const x = l[i];
                    if (q) {
                      if (x === '"' && l[i + 1] === '"') {
                        c += '"';
                        i++;
                      } else if (x === '"') q = false;
                      else c += x;
                    } else if (x === '"' && c === '') q = true;
                    else if (x === d) {
                      o.push(c);
                      c = '';
                    } else c += x;
                  }
                  o.push(c);
                  return o;
                })()
              : l.split(d)
          );
      },
      DictReader: (h, d) => {
        const [k, ...r] = R.csv.reader(h, d);
        return r.map((v) => R.D(k.map((x, i) => [x, v[i] ?? null])));
      },
    },
    heapq: {
      heapify: (a) => {
        a.sort(cmp);
        return null;
      },
      heappush: (a, v) => {
        let i = a.push(v) - 1;
        while (i > 0) {
          const p = (i - 1) >> 1;
          if (cmp(a[p], v) <= 0) break;
          a[i] = a[p];
          i = p;
        }
        a[i] = v;
        return null;
      },
      heappop: (a) => {
        const r = a[0],
          v = a.pop();
        const n = a.length;
        if (n) {
          let i = 0;
          for (;;) {
            let c = 2 * i + 1;
            if (c >= n) break;
            if (c + 1 < n && cmp(a[c + 1], a[c]) < 0) c++;
            if (cmp(v, a[c]) <= 0) break;
            a[i] = a[c];
            i = c;
          }
          a[i] = v;
        }
        return r;
      },
    },
    sp: {
      csr_matrix: (a, sh) => ({ w: a[0], i: a[1][0], j: a[1][1], n: sh[0] }),
      Levenshtein: {
        normalized_distance: (a, b) => {
          const n = a.length,
            m = b.length;
          if (!n && !m) return 0;
          let p = Array.from({ length: m + 1 }, (_, i) => i);
          for (let i = 1; i <= n; i++) {
            const q = [i];
            for (let j = 1; j <= m; j++) q[j] = Math.min(p[j] + 1, q[j - 1] + 1, p[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
            p = q;
          }
          return p[m] / Math.max(n, m);
        },
      },
      spearmanr: (a, b) => {
        const rk = (x) => {
            const d = Array.from(as(x).d),
              o = d.map((_, i) => i).sort((p, q) => d[p] - d[q]),
              r = Array(d.length);
            for (let i = 0; i < o.length; ) {
              let j = i;
              while (j < o.length && d[o[j]] === d[o[i]]) j++;
              for (let k = i; k < j; k++) r[o[k]] = (i + j - 1) / 2;
              i = j;
            }
            return r;
          },
          x = rk(a),
          y = rk(b),
          n = x.length,
          m = (n - 1) / 2;
        let p = 0,
          q = 0,
          s = 0;
        for (let i = 0; i < n; i++) {
          p += (x[i] - m) * (y[i] - m);
          q += (x[i] - m) ** 2;
          s += (y[i] - m) ** 2;
        }
        return { statistic: p / Math.sqrt(q * s) };
      },
      linear_sum_assignment: (c) => {
        // 最省的一對一。列不多於行
        const [n, m] = c.shape,
          C = c.d;
        if (n > m) {
          const [i, j] = R.sp.linear_sum_assignment(c.T),
            z = R.it(j).map((v, k) => [v, R.it(i)[k]]).sort((a, b) => a[0] - b[0]);
          return [np.array(z.map((v) => v[0])), np.array(z.map((v) => v[1]))];
        }
        const u = new Float64Array(n + 1),
          v = new Float64Array(m + 1),
          p = new Int32Array(m + 1),
          w = new Int32Array(m + 1);
        for (let i = 1; i <= n; i++) {
          p[0] = i;
          let j0 = 0;
          const mv = new Float64Array(m + 1).fill(Infinity),
            us = new Uint8Array(m + 1);
          do {
            us[j0] = 1;
            const i0 = p[j0];
            let d = Infinity,
              j1 = 0;
            for (let j = 1; j <= m; j++)
              if (!us[j]) {
                const x = C[(i0 - 1) * m + j - 1] - u[i0] - v[j];
                if (x < mv[j]) {
                  mv[j] = x;
                  w[j] = j0;
                }
                if (mv[j] < d) {
                  d = mv[j];
                  j1 = j;
                }
              }
            for (let j = 0; j <= m; j++)
              if (us[j]) {
                u[p[j]] += d;
                v[j] -= d;
              } else mv[j] -= d;
            j0 = j1;
          } while (p[j0]);
          do {
            const j1 = w[j0];
            p[j0] = p[j1];
            j0 = j1;
          } while (j0);
        }
        const o = Array(n);
        for (let j = 1; j <= m; j++) if (p[j]) o[p[j] - 1] = j - 1;
        return [np.arange(n), np.array(o)];
      },
    },
    // ---------- 方法 ----------
    m_append: (o, v) => {
      o.push(v);
      return null;
    },
    m_extend: (o, v) => (R.iadd(o, v), null),
    m_insert: (o, i, v) => (o.splice(i, 0, v), null),
    m_reverse: (o) => (o.reverse(), null),
    m_get: (o, k, d = null) => {
      if (o instanceof Dict) {
        const v = o.m.get(ky(k));
        return v === undefined ? d : v;
      }
      return o instanceof Map ? (o.get(k) ?? d) : bad('get');
    },
    m_items: (o) => o.items(),
    m_keys: (o) => o.keys(),
    m_values: (o) => (o instanceof Dict ? [...o.m.values()] : bad('values')),
    m_setdefault: (o, k, d = null) => {
      const s = ky(k),
        v = o.m.get(s);
      if (v !== undefined) return v;
      o.set(k, d);
      return d;
    },
    m_update: (o, x, k) => {
      if (o instanceof PSet) {
        for (const v of R.it(x)) o.add(v);
        return null;
      }
      for (const z of [x, k]) {
        if (z === undefined) continue;
        if (o.cn) {
          if (z instanceof Dict) for (const [a, b] of z.items()) o.set(a, o.get(a, 0) + b);
          else for (const a of R.it(z)) o.set(a, o.get(a, 0) + 1);
        } else for (const [a, b] of z instanceof Dict ? z.items() : R.it(z)) o.set(a, b);
      }
      return null;
    },
    m_pop: (o, k, d) => {
      if (isA(o)) {
        if (!o.length) bad('pop 空的');
        return k === undefined ? o.pop() : o.splice(k < 0 ? k + o.length : k, 1)[0];
      }
      if (o instanceof PSet) {
        const [a, v] = o.m.entries().next().value;
        o.m.delete(a);
        return v;
      }
      const v = o.m.get(ky(k));
      if (v === undefined) return d === undefined ? bad('KeyError pop') : d;
      o.del(k);
      return v;
    },
    m_popleft: (o) => o.shift(),
    m_appendleft: (o, v) => (o.unshift(v), null),
    m_index: (o, v) => {
      if (typeof o === 'string') {
        const i = o.indexOf(v);
        return i < 0 ? bad('index') : i;
      }
      for (let i = 0; i < o.length; i++) if (o[i] === v || eq(o[i], v)) return i;
      return bad('index 找不到 ' + String(v));
    },
    m_count: (o, v) => (typeof o === 'string' ? o.split(v).length - 1 : o.filter((x) => eq(x, v)).length),
    m_add: (o, v) => (o instanceof PSet ? o.add(v) : o.add(v)),
    m_discard: (o, v) => (o.m.delete(ky(v)), null),
    m_remove: (o, v) => {
      if (o instanceof PSet) o.m.delete(ky(v)) || bad('remove');
      else o.splice(R.m_index(o, v), 1);
      return null;
    },
    m_clear: (o) => {
      if (isA(o)) o.length = 0;
      else {
        o.m.clear();
        o.o?.clear();
      }
      return null;
    },
    m_copy: (o) => {
      if (isA(o)) return o.slice();
      if (o instanceof ND) return new ND(o.d.slice(), o.shape.slice(), o.k);
      if (o instanceof PSet) return cp(o);
      const d = new Dict(o.f);
      d.cn = o.cn;
      for (const [k, v] of o.items()) d.set(k, v);
      return d;
    },
    m_sort: (o, k, r) => (gather(o, k ?? null, !!r), null),
    m_most_common: (o, n) => {
      const a = o.items().sort((x, y) => y[1] - x[1]);
      return n === undefined ? a : a.slice(0, n);
    },
    m_join: (o, x) => R.it(x).join(o),
    m_replace: (o, a, b, n) => (n === undefined ? o.replaceAll(a, b) : n === 1 ? o.replace(a, () => b) : bad('replace')),
    m_split: (o, s, n) => {
      if (s === undefined || s === null) return o.trim() === '' ? [] : o.trim().split(/\s+/);
      if (n === undefined) return o.split(s);
      const a = o.split(s);
      return a.length <= n + 1 ? a : a.slice(0, n).concat(a.slice(n).join(s));
    },
    m_strip: (o, c) => R.m_rstrip(R.m_lstrip(o, c), c),
    m_lstrip: (o, c) => {
      if (c === undefined) return o.trimStart();
      let i = 0;
      while (i < o.length && c.includes(o[i])) i++;
      return o.slice(i);
    },
    m_rstrip: (o, c) => {
      if (c === undefined) return o.trimEnd();
      let i = o.length;
      while (i > 0 && c.includes(o[i - 1])) i--;
      return o.slice(0, i);
    },
    m_startswith: (o, x) => (isA(x) ? x.some((v) => o.startsWith(v)) : o.startsWith(x)),
    m_endswith: (o, x) => (isA(x) ? x.some((v) => o.endsWith(v)) : o.endsWith(x)),
    m_partition: (o, x) => {
      const i = o.indexOf(x);
      return i < 0 ? [o, '', ''] : [o.slice(0, i), x, o.slice(i + x.length)];
    },
    m_translate: (o, m) => Array.from(o, (x) => (m.has(x) ? m.get(x) : x)).join(''),
    m_encode: (o) => o,
    m_hexdigest: (o) => o.hex,
    m_write: (o, s) => o.write(s),
    m_read: (o) => o.read(),
    m_group: (o, i = 0) => o[i] ?? null,
    m_groups: (o) => o.slice(1).map((v) => v ?? null),
    m_sub: (o, r, s, c = 0) => rsub(o, r, s, c),
    m_match: (o, s) => R.re.match(o, s),
    m_search: (o, s) => R.re.search(o, s),
    m_fullmatch: (o, s) => R.re.fullmatch(o, s),
    m_findall: (o, s) => R.re.findall(o, s),
    m_random: (o) => o.random(),
    m_choice: (o, a) => {
      if (a instanceof ND) a = a.rows();
      return a[o.below(a.length)];
    },
    m_randrange: (o, a, b) => (b === undefined ? o.below(a) : a + o.below(b - a)),
    m_randint: (o, a, b) => a + o.below(b - a + 1),
    m_uniform: (o, a, b) => a + (b - a) * o.random(),
    m_permutation: () => null,
    m_sum: (o, ax) => sum(o, ax),
    m_max: ext((a, b) => a > b),
    m_min: ext((a, b) => a < b),
    m_argmax: arg((a, b) => a > b),
    m_argmin: arg((a, b) => a < b),
    m_mean: (o, ax) => (ax === undefined ? np.mean(o) : R.div(sum(o, ax), o.shape[ax])),
    m_astype: (o, t) => arr(o, t),
    m_tolist: (o) => list(o),
    m_any: (o) => o.d.some((v) => v),
    m_all: (o) => o.d.every((v) => v),
  };
  R.b_tuple = R.b_list;
  R.b_frozenset = R.b_set;
  R.fn(R.sp.spearmanr, ['a', 'b'], false);
  // 每一點到每一點最短的路：二元堆，距離一樣時先到先贏
  R.sp.dijkstra = R.fn(
    (g) => {
      const { w, i, j, n } = g,
        W = as(w).d,
        deg = new Int32Array(n + 1);
      for (const a of i) deg[a + 1]++;
      for (let k = 0; k < n; k++) deg[k + 1] += deg[k];
      const at = deg.slice(),
        to = new Int32Array(i.length),
        we = new Float64Array(i.length);
      for (let k = 0; k < i.length; k++) {
        const z = at[i[k]]++;
        to[z] = j[k];
        we[z] = W[k];
      }
      const D = new Float64Array(n * n).fill(Infinity),
        P = new Float64Array(n * n).fill(-9999),
        H = new Int32Array(n + 1),
        pos = new Int32Array(n);
      for (let s = 0; s < n; s++) {
        const o = s * n;
        let m = 0;
        pos.fill(-1);
        const up = (k) => {
            const v = H[k],
              x = D[o + v];
            while (k > 0) {
              const p = (k - 1) >> 1;
              if (D[o + H[p]] <= x) break;
              H[k] = H[p];
              pos[H[k]] = k;
              k = p;
            }
            H[k] = v;
            pos[v] = k;
          },
          down = (k) => {
            const v = H[k],
              x = D[o + v];
            for (;;) {
              let c = 2 * k + 1;
              if (c >= m) break;
              if (c + 1 < m && D[o + H[c + 1]] < D[o + H[c]]) c++;
              if (D[o + H[c]] >= x) break;
              H[k] = H[c];
              pos[H[k]] = k;
              k = c;
            }
            H[k] = v;
            pos[v] = k;
          };
        D[o + s] = 0;
        H[m++] = s;
        pos[s] = 0;
        while (m) {
          const u = H[0],
            d = D[o + u];
          pos[u] = -2;
          m--;
          if (m) {
            H[0] = H[m];
            pos[H[0]] = 0;
            down(0);
          }
          for (let k = deg[u]; k < deg[u + 1]; k++) {
            const v = to[k],
              x = d + we[k];
            if (pos[v] !== -2 && x < D[o + v]) {
              D[o + v] = x;
              P[o + v] = u;
              if (pos[v] < 0) {
                H[m] = v;
                pos[v] = m;
                m++;
              }
              up(pos[v]);
            }
          }
        }
      }
      return [new ND(D, [n, n], 'f'), new ND(P, [n, n], 'i')];
    },
    ['g', 'return_predecessors'],
    false
  );
  R.kinds = { a: 1 };
  // ---------- 一次執行：一個主程式、一組環境變數、一堆檔案 ----------
  class Proc {
    constructor(mods, files, env = {}) {
      this.M = mods;
      this.files = files; // Map：檔名 → 物件或文字
      this.mods = {};
      this.env = R.D(Object.entries(env));
      this.main = '';
      this.out = {};
    }
    exp(m, g) {
      const o = (this.mods[m] = {});
      for (const k in g) Object.defineProperty(o, k, { get: g[k][0], set: g[k][1], enumerable: true });
    }
    imp(m) {
      if (!this.mods[m]) {
        if (!this.M[m]) bad('沒有這個模組 ' + m);
        this.M[m](this, R);
      }
      return this.mods[m];
    }
    base(p) {
      return p.slice(p.lastIndexOf('/') + 1);
    }
    dirname(p) {
      return p.slice(0, Math.max(0, p.lastIndexOf('/')));
    }
    abspath(p) {
      return p;
    }
    exists(p) {
      return this.files.has(this.base(p));
    }
    open(p, m) {
      const b = this.base(p),
        F = this.files,
        self = this;
      return {
        b,
        read: () => F.get(b) ?? bad('沒有檔案 ' + b),
        write: (s) => {
          F.set(b, JSON.parse(s));
          self.out[b] = 1;
        },
      };
    }
    jload(h) {
      return pyify(this.files.get(h.b) ?? bad('沒有檔案 ' + h.b));
    }
    jdump(x, h) {
      this.files.set(h.b, plain(x));
      this.out[h.b] = 1;
      return null;
    }
    run(m) {
      this.main = m;
      try {
        this.imp(m);
      } catch (e) {
        if (e.message !== 'EXIT') throw e;
      }
      return this.out;
    }
  }
  R.Proc = Proc;
  return R;
})();
if (typeof module !== 'undefined') module.exports = PY;

// 由 py2js.py 從 Python 翻過來，不要直接改這個檔。改 Python 以後重跑一次。
const MODS={};
MODS['flow']=($X,$)=>{'use strict';let HERE_,fast,DL,P_,rd,D,H,C,SEED,P,n,Y,NQ,F,h01,LL,km,hi,land,coast,e,a,b,road,ROAD_,k,CO,sea,d,LOSS,l,i,t,UY,used,BT,L0,CITY,_e,GR,NOW_,dent,DZ,_,TZ,gro,pop,GAP,CART,RAIL,SEA_,FAR_,SCALE,GOOD,produce,MK,diff,flows,y,q,T,f,E,th,top;
$X.exp('flow',{HERE_:[()=>HERE_,$v=>{HERE_=$v}],fast:[()=>fast,$v=>{fast=$v}],DL:[()=>DL,$v=>{DL=$v}],P_:[()=>P_,$v=>{P_=$v}],rd:[()=>rd,$v=>{rd=$v}],D:[()=>D,$v=>{D=$v}],H:[()=>H,$v=>{H=$v}],C:[()=>C,$v=>{C=$v}],SEED:[()=>SEED,$v=>{SEED=$v}],P:[()=>P,$v=>{P=$v}],n:[()=>n,$v=>{n=$v}],Y:[()=>Y,$v=>{Y=$v}],NQ:[()=>NQ,$v=>{NQ=$v}],F:[()=>F,$v=>{F=$v}],h01:[()=>h01,$v=>{h01=$v}],LL:[()=>LL,$v=>{LL=$v}],km:[()=>km,$v=>{km=$v}],hi:[()=>hi,$v=>{hi=$v}],land:[()=>land,$v=>{land=$v}],coast:[()=>coast,$v=>{coast=$v}],e:[()=>e,$v=>{e=$v}],a:[()=>a,$v=>{a=$v}],b:[()=>b,$v=>{b=$v}],road:[()=>road,$v=>{road=$v}],ROAD_:[()=>ROAD_,$v=>{ROAD_=$v}],k:[()=>k,$v=>{k=$v}],CO:[()=>CO,$v=>{CO=$v}],sea:[()=>sea,$v=>{sea=$v}],d:[()=>d,$v=>{d=$v}],LOSS:[()=>LOSS,$v=>{LOSS=$v}],l:[()=>l,$v=>{l=$v}],i:[()=>i,$v=>{i=$v}],t:[()=>t,$v=>{t=$v}],UY:[()=>UY,$v=>{UY=$v}],used:[()=>used,$v=>{used=$v}],BT:[()=>BT,$v=>{BT=$v}],L0:[()=>L0,$v=>{L0=$v}],CITY:[()=>CITY,$v=>{CITY=$v}],_e:[()=>_e,$v=>{_e=$v}],GR:[()=>GR,$v=>{GR=$v}],NOW_:[()=>NOW_,$v=>{NOW_=$v}],dent:[()=>dent,$v=>{dent=$v}],DZ:[()=>DZ,$v=>{DZ=$v}],_:[()=>_,$v=>{_=$v}],TZ:[()=>TZ,$v=>{TZ=$v}],gro:[()=>gro,$v=>{gro=$v}],pop:[()=>pop,$v=>{pop=$v}],GAP:[()=>GAP,$v=>{GAP=$v}],CART:[()=>CART,$v=>{CART=$v}],RAIL:[()=>RAIL,$v=>{RAIL=$v}],SEA_:[()=>SEA_,$v=>{SEA_=$v}],FAR_:[()=>FAR_,$v=>{FAR_=$v}],SCALE:[()=>SCALE,$v=>{SCALE=$v}],GOOD:[()=>GOOD,$v=>{GOOD=$v}],produce:[()=>produce,$v=>{produce=$v}],MK:[()=>MK,$v=>{MK=$v}],diff:[()=>diff,$v=>{diff=$v}],flows:[()=>flows,$v=>{flows=$v}],y:[()=>y,$v=>{y=$v}],q:[()=>q,$v=>{q=$v}],T:[()=>T,$v=>{T=$v}],f:[()=>f,$v=>{f=$v}],E:[()=>E,$v=>{E=$v}],th:[()=>th,$v=>{th=$v}],top:[()=>top,$v=>{top=$v}]});

HERE_=$X.dirname($X.abspath('/flow.py'));



fast=$X.imp('fast');
DL=$X.imp('dials_candidate');
P_=$X.env.get('PAGE','../page/');
rd=((f)=>$X.jload($X.open($.add(P_,f),'r')));
{const $t1=$.u($.b_map(rd,['world.json','history.json','culture.json']));D=$t1[0];H=$t1[1];C=$t1[2];}
SEED=$.b_int($X.env.get('SEED','41'));
P=$.gk(D,'P');
n=$.b_len(P);
Y=$.gk(H,'Y');
NQ=$.b_len(Y);
F=$.gk(C,'F');
h01=$.fn(function(...a){return $.h1000($.add([SEED],a));
},[],false);
LL=(()=>{const $r=[];for(let $t2=$.it(P),$t3=0;$t3<$t2.length;$t3++){const p=$t2[$t3];$r.push([$.sub($.mul($.div($.ix($.gk(p,'x'),0),32768),360),180),$.sub(90,$.mul($.div($.ix($.gk(p,'x'),1),16384),180))]);}return $r;})();
km=$.fn(function(a,b){let x,y,u,v,q;{const $t4=$.ix(LL,a),$t5=$.ix(LL,b);const $t6=$.u($t4);x=$t6[0];y=$t6[1];const $t7=$.u($t5);u=$t7[0];v=$t7[1];}
{const $t8=$.rad(y),$t9=$.rad(v);y=$t8;v=$t9;}
q=(Math.pow(Math.sin($.div($.sub(v,y),2)),2)+((Math.cos(y)*Math.cos(v))*Math.pow(Math.sin(($.rad($.sub(u,x))/2)),2)));
return (12742*Math.asin(Math.min(1,Math.sqrt(q))));
},['a','b'],false);
hi=(()=>{const $r=[];for(let $t10=$.it(P),$t11=0;$t11<$t10.length;$t11++){const p=$t10[$t11];$r.push($.max2(0,$.sub($.gk(p,'h'),1.2)));}return $r;})();
land=$.D([]);
coast=$.b_set();
for(let $t12=$.it($.gk(D,'C')),$t13=0;$t13<$t12.length;$t13++){e=$t12[$t13];{const $t14=$.sub($.ix(e,0),1),$t15=$.sub($.ix(e,1),1);a=$t14;b=$t15;}
if(($.t($.lt(a,0))||$.t($.lt(b,0)))){$.m_add(coast,$.max2(a,b));
}else {$.sett(land,[$.min2(a,b),$.max2(a,b)],$.mul($.mul(km(a,b),$.add(1,$.mul(0.7,$.max2($.ix(hi,a),$.ix(hi,b))))),1.35));
}
}
road=(()=>{const $r=$.b_set();for(let $t16=$.it($.gk(H,'road')),$t17=0;$t17<$t16.length;$t17++){const r=$t16[$t17];$r.add([$.min2($.ix(r,0),$.ix(r,1)),$.max2($.ix(r,0),$.ix(r,1))]);}return $r;})();
ROAD_=DL.v('flow.ROAD');
for(let $t18=$.it(land),$t19=0;$t19<$t18.length;$t19++){k=$t18[$t19];if($.in(k,road)){{const $t20=land,$t21=k;$.set($t20,$t21,$.imul($.ix($t20,$t21),ROAD_));}
}
}
CO=$.b_sorted(coast,null,false);
sea=$.D([]);
for(let $t22=$.it(CO),$t23=0;$t23<$t22.length;$t23++){a=$t22[$t23];for(let $t24=$.it($.sl($.b_sorted((()=>{const $r=[];for(let $t26=$.it(CO),$t27=0;$t27<$t26.length;$t27++){const b=$t26[$t27];if($.t($.ne(b,a))){$r.push([km(a,b),b]);}}return $r;})(),null,false),null,6,null)),$t25=0;$t25<$t24.length;$t25++){const $t28=$.u($t24[$t25]);d=$t28[0];b=$t28[1];if(($.t($.lt(d,900))&&!$.in([$.min2(a,b),$.max2(a,b)],land))){$.sett(sea,[$.min2(a,b),$.max2(a,b)],d);
}else if($.t($.lt(d,900))){$.sett(land,[$.min2(a,b),$.max2(a,b)],$.min2($.ixt(land,[$.min2(a,b),$.max2(a,b)]),$.mul(d,0.6)));
}

}
}
LOSS=(()=>{const $r=[];for(let $t29=0,$t30=17;$t29<$t30;$t29++){const _=$t29;$r.push((()=>{const $r=[];for(let $t31=0,$t32=n;$t31<$t32;$t31++){const _=$t31;$r.push([]);}return $r;})());}return $r;})();
for(let $t33=$.it($.gk(H,'loss')),$t34=0;$t34<$t33.length;$t34++){l=$t33[$t34];for(let $t35=$.it($.b_range(0,$.b_len($.gk(l,'c')),3)),$t36=0;$t36<$t35.length;$t36++){i=$t35[$t36];for(let $t37=$.it($.gk(l,'t')),$t38=0;$t38<$t37.length;$t38++){t=$t37[$t38];$.m_append($.ix($.ix(LOSS,t),$.ix($.gk(l,'c'),i)),[$.ix($.gk(l,'c'),(i+1)),$.ix($.gk(l,'c'),(i+2))]);
}
}
}
UY=$.gk(H,'U');
used=$.fn(function(t,c,y){let a,b;if($.t($.lt(y,$.ix($.ix(UY,t),c)))){return false;
}
for(let $t39=$.it($.ix($.ix(LOSS,t),c)),$t40=0;$t40<$t39.length;$t40++){const $t41=$.u($t39[$t40]);a=$t41[0];b=$t41[1];if(($.t($.le(a,y))&&$.t($.lt(y,b)))){return false;
}
}
return true;
},['t','c','y'],false);
BT=$X.jload($X.open((()=>{for(let $t42=$.it([$.add(HERE_,'/base_tech.json'),$.add(HERE_,'/base_tech.json')]),$t43=0;$t43<$t42.length;$t43++){const p=$t42[$t43];if($.t($X.exists(p))){return p;}}return $.stop();})(),'r'));
L0=$.gk($.ix($.gk(BT,'loss'),0),'c');
CITY=(()=>{const $r=$.D();for(let $t44=$.it($.b_range(0,$.b_len(L0),3)),$t45=0;$t45<$t44.length;$t45++){const i=$t44[$t45];$r.set($.ix(L0,i),$.ix(L0,(i+1)));}return $r;})();
_e=$.add(P_,'econ.json');
GR=(($.t($X.exists(_e))&&!$.t($X.env.get('NOECON')))?$.gk($X.jload($X.open(_e,'r')),'gr'):null);
NOW_=null;
dent=$X.imp('dent');
if(($.t($X.env.get('NODZ'))&&$.t($X.exists($.add(HERE_,'/base_own.json'))))){$.set(H,'own',$.gk($X.jload($X.open($.add(HERE_,'/base_own.json'),'r')),'own'));
}
{const $t46=$.u(dent.load(P_));DZ=$t46[0];_=$t46[1];}
TZ=dent.trade(P_);
gro=$.fn(function(c,q){return ($.t(NOW_)?$.div($.ix(NOW_,c),1000):($.t(GR)?Math.pow(2,(($.ix($.ix(GR,c),q).charCodeAt(0)-60)/24)):1.0));
},['c','q'],false);
pop=$.fn(function(c,q){let v;let $t47;v=$.mul($.mul($.mul(($.t($t47=$.gk($.ix(P,c),'p'))?$t47:60),$.ix($.ix($.gk(C,'pi'),$.ix(F,c)),q)),gro(c,q)),DZ(c,$.ix(Y,q)));
if(($.in(c,CITY)&&$.t($.lt($.ix(Y,q),$.ix(CITY,c))))){v=$.imul(v,$.add(1,$.mul(24,$.min2(1.0,$.max2(0.0,$.div($.add($.ix(Y,q),3700),500))))));
}
return v;
},['c','q'],false);
GAP=DL.v('flow.GAP');
{const $t48=DL.v('flow.CART'),$t49=DL.v('flow.RAIL'),$t50=DL.v('flow.SEA');CART=$t48;RAIL=$t49;SEA_=$t50;}
FAR_=(()=>{const $r=[];for(let $t51=0,$t52=5;$t51<$t52;$t51++){const i=$t51;$r.push(DL.v(('flow.FAR.'+$.b_str(i))));}return $r;})();
SCALE=DL.v('flow.SCALE');
GOOD=$.D([['穗','糧'],['魚','魚'],['鹽','鹽'],['陶','陶器'],['帛','布'],['金','銅料'],['玉','玉'],['羊','羊'],['木','木料'],['石','石刀']]);
produce=$.fn(function(c){let p,a,o,k,_;p=$.ix(P,c);
a=[['穗',500],['陶',260],['帛',240],['木',200],['石',150]];
if($.in(c,coast)){a=$.iadd(a,[['魚',420],['鹽',360]]);
}
if($.t($.gt($.gk(p,'h'),0.9))){a=$.iadd(a,[['玉',200],['金',330],['木',150]]);
}else if($.t($.gt($.gk(p,'h'),0.35))){a=$.iadd(a,[['金',170]]);
}

if($.in($.gk(p,'y'),[3,5])){a=$.iadd(a,[['羊',900]]);
}
$.m_sort(a,((x)=>$.mul($.neg($.ix(x,1)),$.add(200,h01('gd',c,$.ix(x,0))))));
o=[];
for(let $t53=$.it(a),$t54=0;$t54<$t53.length;$t54++){const $t55=$.u($t53[$t54]);k=$t55[0];_=$t55[1];if(!$.in(k,o)){$.m_append(o,k);
}
}
return $.sl(o,null,2,null);
},['c'],false);
MK=(()=>{const $r=[];for(let $t56=0,$t57=n;$t56<$t57;$t56++){const c=$t56;$r.push(produce(c));}return $r;})();
diff=$.np.array((()=>{const $r=[];for(let $t58=0,$t59=n;$t58<$t59;$t58++){const i=$t58;$r.push((()=>{const $r=[];for(let $t60=0,$t61=n;$t60<$t61;$t60++){const j=$t60;$r.push(($.t($.ne($.ix($.ix(MK,i),0),$.ix($.ix(MK,j),0)))?1.0:0.45));}return $r;})());}return $r;})());
flows=(($t62)=>$.fn(function(q,scale=$t62,edges=false){let y,I,J,W,boat,rail,iron,a,b,d,w,dist,pre,m,L,mm,f,thru,E;y=$.ix(Y,q);
I=[];
J=[];
W=[];
boat=(()=>{const $r=[];for(let $t63=0,$t64=n;$t63<$t64;$t63++){const c=$t63;$r.push(($.t(used(8,c,y))?1.0:($.t(used(3,c,y))?0.55:($.t(used(1,c,y))?0.4:0.25))));}return $r;})();
rail=(()=>{const $r=[];for(let $t65=0,$t66=n;$t65<$t66;$t65++){const c=$t65;$r.push(used(10,c,y));}return $r;})();
iron=(()=>{const $r=[];for(let $t67=0,$t68=n;$t67<$t68;$t67++){const c=$t67;$r.push(used(3,c,y));}return $r;})();
for(let $t69=$.it($.m_items(land)),$t70=0;$t70<$t69.length;$t70++){const $t71=$.u($t69[$t70]);const $t72=$.u($t71[0]);a=$t72[0];b=$t72[1];d=$t71[1];I=$.iadd(I,[a,b]);
J=$.iadd(J,[b,a]);
w=$.mul(d,(($.t($.ix(rail,a))&&$.t($.ix(rail,b)))?RAIL:(($.t($.ix(iron,a))&&$.t($.ix(iron,b)))?CART:1)));
W=$.iadd(W,[w,w]);
}
for(let $t73=$.it($.m_items(sea)),$t74=0;$t74<$t73.length;$t74++){const $t75=$.u($t73[$t74]);const $t76=$.u($t75[0]);a=$t76[0];b=$t76[1];d=$t75[1];w=$.mul($.div($.mul(d,SEA_),$.min2($.ix(boat,a),$.ix(boat,b))),0.5);
I=$.iadd(I,[a,b]);
J=$.iadd(J,[b,a]);
W=$.iadd(W,[w,w]);
}
{const $t77=$.u(fast.paths(I,J,W,n));dist=$t77[0];pre=$t77[1];}
flows.dist=dist;
m=(()=>{const $r=[];for(let $t78=0,$t79=n;$t78<$t79;$t78++){const c=$t78;$r.push($.div(pop(c,q),1000));}return $r;})();
L=(()=>{const $r=[];for(let $t80=0,$t81=n;$t80<$t81;$t80++){const c=$t80;$r.push(($.t($.ix(rail,c))?$.ix(FAR_,4):($.t(used(8,c,y))?$.ix(FAR_,3):($.t($.ix(iron,c))?$.ix(FAR_,2):($.t(used(1,c,y))?$.ix(FAR_,1):$.ix(FAR_,0))))));}return $r;})();
mm=(()=>{const $r=[];for(let $t82=0,$t83=n;$t82<$t83;$t82++){const c=$t82;$r.push($.mul($.ix(m,c),(($.t(used(1,c,y))&&$.in('金',$.ix(MK,c)))?1.6:1.0)));}return $r;})();
f=fast.gravity(mm,dist,L,diff,(()=>{const $r=[];for(let $t84=0,$t85=n;$t84<$t85;$t84++){const c=$t84;$r.push($.b_sum((()=>{const $r=[];for(let $t86=$.it([1,3,4,5,6,7]),$t87=0;$t87<$t86.length;$t87++){const t=$t86[$t87];$r.push(used(t,c,y));}return $r;})()));}return $r;})(),GAP,(()=>{const $r=[];for(let $t88=0,$t89=n;$t88<$t89;$t88++){const c=$t88;$r.push(TZ(c,y));}return $r;})(),scale);
{const $t90=$.u(fast.carry(f,dist,pre,n,edges));thru=$t90[0];E=$t90[1];}
return [$.add($.m_sum(f,1),$.mul(thru,0.5)),f,E,thru];
},['q','scale','edges'],false))($.b_float($X.env.get('SCALE','1')));
if((($X.main==='flow'?'__main__':'flow')==='__main__')){
for(let $t91=$.it([(-4000),(-3000),(-2400),(-2000),(-1400),(-1000),(-500),0,1082,1800,2026]),$t92=0;$t92<$t91.length;$t92++){y=$t91[$t92];q=$.b_mink($.b_range(NQ),((i)=>$.b_abs($.sub($.ix(Y,i),y))));
t=$.time.time();
{const $t93=$.u(flows(q));T=$t93[0];f=$t93[1];E=$t93[2];th=$t93[3];}
top=$.sl($.np.argsort($.neg(T)),null,6,null);
undefined;
}
}
};
MODS['ledger']=($X,$)=>{'use strict';let HERE_,LD,FL,FW,P,D,H,C,F,Y,NQ,n,h01,used,LL,GD,P_,B0,_ty,DL,SCALE,SHUF,lag,rle,own,LG,cap,SC,tribes0,adjw,c,r,FA,run,known,SYS,ZERO,save,used_w,LOG,WR,TT,EE,TOP,PR,tot,s,e,U0,W,f,z,y,st,q0,t,o,k,spearmanr;
$X.exp('ledger',{HERE_:[()=>HERE_,$v=>{HERE_=$v}],LD:[()=>LD,$v=>{LD=$v}],FL:[()=>FL,$v=>{FL=$v}],FW:[()=>FW,$v=>{FW=$v}],P:[()=>P,$v=>{P=$v}],D:[()=>D,$v=>{D=$v}],H:[()=>H,$v=>{H=$v}],C:[()=>C,$v=>{C=$v}],F:[()=>F,$v=>{F=$v}],Y:[()=>Y,$v=>{Y=$v}],NQ:[()=>NQ,$v=>{NQ=$v}],n:[()=>n,$v=>{n=$v}],h01:[()=>h01,$v=>{h01=$v}],used:[()=>used,$v=>{used=$v}],LL:[()=>LL,$v=>{LL=$v}],GD:[()=>GD,$v=>{GD=$v}],P_:[()=>P_,$v=>{P_=$v}],B0:[()=>B0,$v=>{B0=$v}],_ty:[()=>_ty,$v=>{_ty=$v}],DL:[()=>DL,$v=>{DL=$v}],SCALE:[()=>SCALE,$v=>{SCALE=$v}],SHUF:[()=>SHUF,$v=>{SHUF=$v}],lag:[()=>lag,$v=>{lag=$v}],rle:[()=>rle,$v=>{rle=$v}],own:[()=>own,$v=>{own=$v}],LG:[()=>LG,$v=>{LG=$v}],cap:[()=>cap,$v=>{cap=$v}],SC:[()=>SC,$v=>{SC=$v}],tribes0:[()=>tribes0,$v=>{tribes0=$v}],adjw:[()=>adjw,$v=>{adjw=$v}],c:[()=>c,$v=>{c=$v}],r:[()=>r,$v=>{r=$v}],FA:[()=>FA,$v=>{FA=$v}],run:[()=>run,$v=>{run=$v}],known:[()=>known,$v=>{known=$v}],SYS:[()=>SYS,$v=>{SYS=$v}],ZERO:[()=>ZERO,$v=>{ZERO=$v}],save:[()=>save,$v=>{save=$v}],used_w:[()=>used_w,$v=>{used_w=$v}],LOG:[()=>LOG,$v=>{LOG=$v}],WR:[()=>WR,$v=>{WR=$v}],TT:[()=>TT,$v=>{TT=$v}],EE:[()=>EE,$v=>{EE=$v}],TOP:[()=>TOP,$v=>{TOP=$v}],PR:[()=>PR,$v=>{PR=$v}],tot:[()=>tot,$v=>{tot=$v}],s:[()=>s,$v=>{s=$v}],e:[()=>e,$v=>{e=$v}],U0:[()=>U0,$v=>{U0=$v}],W:[()=>W,$v=>{W=$v}],f:[()=>f,$v=>{f=$v}],z:[()=>z,$v=>{z=$v}],y:[()=>y,$v=>{y=$v}],st:[()=>st,$v=>{st=$v}],q0:[()=>q0,$v=>{q0=$v}],t:[()=>t,$v=>{t=$v}],o:[()=>o,$v=>{o=$v}],k:[()=>k,$v=>{k=$v}],spearmanr:[()=>spearmanr,$v=>{spearmanr=$v}]});



HERE_=$X.dirname($X.abspath('/ledger.py'));

LD=$X.imp('ledger_rules_candidate');FL=$X.imp('flow');FW=$X.imp('faith');
{const $t1=$X.imp('flow');P=$t1.P;D=$t1.D;H=$t1.H;C=$t1.C;F=$t1.F;Y=$t1.Y;NQ=$t1.NQ;n=$t1.n;h01=$t1.h01;used=$t1.used;LL=$t1.LL;GD=$t1.MK;P_=$t1.P_;}
if($.t($X.env.get('SNAP'))){$X.jdump($.D([['K2',$.ix($.gk(H,'K'),2)],['U2',$.ix($.gk(H,'U'),2)],['U6',$.ix($.gk(H,'U'),6)]]),$X.open($.add(HERE_,'/base_writing.json'),'w'));
undefined;
$.exit();
}
B0=$X.jload($X.open($.add(HERE_,'/base_writing.json'),'r'));
$.set($.gk(H,'U'),2,$.b_list($.gk(B0,'U2')));
$.set($.gk(H,'K'),2,$.b_list($.gk(B0,'K2')));
_ty=(()=>{for(let $t2=$.it([$.add(HERE_,'/tech_years.json'),$.add(HERE_,'/tech_years.json')]),$t3=0;$t3<$t2.length;$t3++){const p=$t2[$t3];if($.t($X.exists(p))){return p;}}return null;})();
$.set(B0,'U6',($.t(_ty)?$.gk($X.jload($X.open(_ty,'r')),'U6'):$.gk(B0,'U6')));
$.set($.gk(H,'U'),6,$.b_list($.gk(B0,'U6')));
DL=FL.DL;
DL.use('ledger',LD);
SCALE=FL.SCALE;
SHUF=$.t($X.env.get('SHUFFLE'));
lag=$.fn(function(mean,...a){return $.b_int($.mul((-$.log($.div($.add(h01(...$.it(a)),1),1001))),mean));
},['mean'],false);
rle=$.fn(function(a,q,w=2){let v,i;v=null;
for(let $t4=$.it($.b_range(0,$.b_len(a),w)),$t5=0;$t5<$t4.length;$t5++){i=$t4[$t5];if($.t($.le($.ix(a,i),q))){v=$.ix(a,(i+1));
}else {break;
}
}
return v;
},['a','q','w'],false);
own=(()=>{const $r=[];for(let $t6=0,$t7=n;$t6<$t7;$t6++){const c=$t6;$r.push((()=>{const $r=[];for(let $t8=0,$t9=NQ;$t8<$t9;$t8++){const q=$t8;let $t10;$r.push(($.t($t10=rle($.ix($.gk(H,'own'),c),q))?$t10:0));}return $r;})());}return $r;})();
LG=$.np.array((()=>{const $r=[];for(let $t11=0,$t12=n;$t11<$t12;$t11++){const c=$t11;$r.push((()=>{const $r=[];for(let $t13=0,$t14=NQ;$t13<$t14;$t13++){const q=$t13;$r.push(rle($.ix($.gk(C,'L'),c),q));}return $r;})());}return $r;})());
cap=(()=>{const $r=$.D();for(let $t15=$.it($.m_items($.gk(H,'pol'))),$t16=0;$t16<$t15.length;$t16++){const $t17=$.u($t15[$t16]);const k=$t17[0];const v=$t17[1];$r.set($.b_int(k),$.sub($.gk(v,'cap'),1));}return $r;})();
SC=$.gk(C,'sc');
tribes0=$.fn(function(){let MX;MX=$X.imp('marks');
MX.first();
return $.b_list(MX.MB);
},[],false);
adjw=$.b_defaultdict($.b_dict);
for(let $t18=$.it($.gk(D,'C')),$t19=0;$t19<$t18.length;$t19++){c=$t18[$t19];if(($.t($.ix(c,0))&&$.t($.ix(c,1)))){{const $t20=620;$.set($.ix(adjw,$.sub($.ix(c,0),1)),$.sub($.ix(c,1),1),$t20);$.set($.ix(adjw,$.sub($.ix(c,1),1)),$.sub($.ix(c,0),1),$t20);}
}
}
for(let $t21=$.it($.gk(H,'road')),$t22=0;$t22<$t21.length;$t22++){r=$t21[$t22];{const $t23=1000;$.set($.ix(adjw,$.ix(r,0)),$.ix(r,1),$t23);$.set($.ix(adjw,$.ix(r,1)),$.ix(r,0),$t23);}
}
FA=FW.wave(adjw,F,P,h01);
run=$.fn(function(){let T0,ST,PR,LOG,WR,TT,TOP,perm,lastq,EE,q,T,f,E,thru,S0,groups,k_,v_,c,g_,S,tongue,goods,bp,y1,y0,k,i,y,T_,act,s,t,X,o,w,j,can,v,sh,same,e;let $t74;T0=tribes0();
ST=(()=>{const $r=[];for(let $t24=0,$t25=n;$t24<$t25;$t24++){const _=$t24;$r.push(LD.fresh($.ix(Y,0)));}return $r;})();
PR=(()=>{const $r=[];for(let $t26=0,$t27=n;$t26<$t27;$t26++){const _=$t26;$r.push([]);}return $r;})();
LOG=(()=>{const $r=[];for(let $t28=0,$t29=n;$t28<$t29;$t28++){const _=$t28;$r.push([]);}return $r;})();
WR=$.mul([null],n);
TT=[];
TOP=[];
perm=($.t(SHUF)?$.b_noseed():null);
lastq=null;
EE=[];
for(let $t30=0,$t31=NQ;$t30<$t31;$t30++){q=$t30;{const $t32=$.u(FL.flows(q,SCALE,true));T=$t32[0];f=$t32[1];E=$t32[2];thru=$t32[3];}
S0=$.np.maximum($.m_sum(f,1),1);
groups=(()=>{const $r=[];for(let $t33=0,$t34=n;$t33<$t34;$t33++){const c=$t33;$r.push($.b_len($.or((()=>{const $r=$.b_set();for(let $t35=$.it($.ix($.np.nonzero($.ge($.ix(f,c),$.mul(0.02,$.ix(S0,c)))),0)),$t36=0;$t36<$t35.length;$t36++){const j=$t35[$t36];$r.add($.ix(T0,j));}return $r;})(),(($.t($.ix($.ix(own,c),q))&&$.t($.eq($.m_get(cap,$.ix($.ix(own,c),q)),c)))?(()=>{const $r=$.b_set();for(let $t37=0,$t38=n;$t37<$t38;$t37++){const j=$t37;if($.t($.eq($.ix($.ix(own,j),q),$.ix($.ix(own,c),q)))){$r.add($.ix(T0,j));}}return $r;})():$.b_set()))));}return $r;})();
for(let $t39=$.it($.m_items(cap)),$t40=0;$t40<$t39.length;$t40++){const $t41=$.u($t39[$t40]);k_=$t41[0];v_=$t41[1];if($.t($.ne($.ix($.ix(own,v_),q),k_))){continue;
}
for(let $t42=0,$t43=n;$t42<$t43;$t42++){c=$t42;if(($.t($.eq($.ix($.ix(own,c),q),k_))&&$.t($.ne(c,v_)))){g_=$.mul($.div(FL.pop(c,q),1000),$.gk(LD.P,'TITHE'));
{const $t44=f,$t45=[v_,c];$.sett($t44,$t45,$.iadd($.ixt($t44,$t45),g_));}
{const $t46=f,$t47=[c,v_];$.sett($t46,$t47,$.iadd($.ixt($t46,$t47),g_));}
{const $t48=T,$t49=v_;$.set($t48,$t49,$.iadd($.ix($t48,$t49),g_));}
{const $t50=T,$t51=c;$.set($t50,$t51,$.iadd($.ix($t50,$t51),g_));}
}
}
}
$.m_append(TT,T);
$.m_append(EE,E);
S=$.np.maximum($.m_sum(f,1),1);
if($.t(SHUF)){T=$.ix(T,perm);
}
tongue=(()=>{const $r=[];for(let $t52=0,$t53=n;$t52<$t53;$t52++){const c=$t52;$r.push($.b_int($.div($.mul(1000,$.m_sum($.ix($.ix(f,c),$.ne($.nd(LG,[$.S(null,null,null),q]),$.ixt(LG,[c,q]))))),$.ix(S,c))));}return $r;})();
goods=(()=>{const $r=[];for(let $t54=0,$t55=n;$t54<$t55;$t54++){const c=$t54;$r.push($.b_len($.or((()=>{const $r=$.b_set();for(let $t56=$.it($.ix($.np.nonzero($.ge($.ix(f,c),$.mul(0.02,$.ix(S,c)))),0)),$t57=0;$t57<$t56.length;$t57++){const j=$t56[$t57];for(let $t58=$.it($.sl($.ix(GD,j),null,1,null)),$t59=0;$t59<$t58.length;$t59++){const g=$t58[$t59];$r.add(g);}}return $r;})(),$.b_set($.ix(GD,c)))));}return $r;})();
$.m_append(TOP,[groups,tongue,goods]);
bp=(()=>{const $r=[];for(let $t60=$.it($.m_argmax(f,1)),$t61=0;$t61<$t60.length;$t61++){const x=$t60[$t61];$r.push($.b_int(x));}return $r;})();
for(let $t62=0,$t63=n;$t62<$t63;$t62++){c=$t62;if(($.t($.gt($.m_max($.ix(f,c)),0))&&(!$.t($.ix(PR,c))||$.t($.ne($.ix($.ix(PR,c),(-1)),$.ix(bp,c)))))){{const $t64=PR,$t65=c;$.set($t64,$t65,$.iadd($.ix($t64,$t65),[q,$.ix(bp,c)]));}
}
}
y1=$.ix(Y,q);
y0=((q!==0)?$.ix(Y,(q-1)):y1);
k=Math.max(1,Math.ceil($.div($.sub(y1,y0),30)));
for(let $t66=1,$t67=$.add(k,1);$t66<$t67;$t66++){i=$t66;y=$.add(y0,$.fd($.mul($.sub(y1,y0),i),k));
T_=((!(q!==0)||$.t(SHUF))?T:$.add($.ix(TT,(q-1)),$.div($.mul($.sub(T,$.ix(TT,(q-1))),i),k)));
act=[];
for(let $t68=0,$t69=n;$t68<$t69;$t68++){c=$t68;s=$.ix(ST,c);
if($.t($.eq($.gk(s,'stage'),4))){continue;
}
t=$.b_int($.ix(T_,c));
X=[];
o=$.ix($.ix(own,c),q);
w=LD.wants($.gk(s,'stage'),t,$.ix(goods,c),$.ix(groups,c));
if($.t(w)){$.m_append(X,$.D([['cause',w],['ref',$.ix($.D([['many',$.D([['loads',t]])],['kinds',$.D([['goods',$.ix(goods,c)]])],['strangers',$.D([['groups',$.ix(groups,c)]])]]),w)],['more',lag(DL.v('led.STEP'),'st',c,$.gk(s,'stage'))]]));
}
if($.t($.lt($.gk(s,'stage'),3))){j=$.b_maxk((()=>{const $r=[];for(let $t70=$.it($.ix($.np.nonzero($.ge($.ix(f,c),$.mul(0.03,$.ix(S,c)))),0)),$t71=0;$t71<$t70.length;$t71++){const j=$t70[$t71];if($.t($.gt($.gk($.ix(ST,j),'stage'),$.gk(s,'stage')))){$r.push(j);}}return $r;})(),((j)=>$.ixt(f,[c,j])),null);
if(((j!=null)&&$.t($.ge(t,$.mul($.ix($.gk(LD.P,'LOADS'),$.gk(s,'stage')),0.6))))){$.m_append(X,$.D([['cause','copy'],['ref',$.D([['via',$.b_int(j)]])],['more',lag(DL.v('led.COPY'),'cp',c,$.gk(s,'stage'))]]));
}
}
if(($.t($.gk(s,'stage'))&&$.t($.lt(t,$.fd($.mul($.ix($.gk(LD.P,'LOADS'),$.sub($.gk(s,'stage'),1)),$.gk(LD.P,'FADE')),1000))))){$.m_append(X,$.D([['cause','fade'],['ref',$.D([['loads',t]])],['more',lag(DL.v('led.FADE'),'fd',c,$.gk(s,'stage'))]]));
}
can=used_w(c,y);
v=(()=>{const $r=[];for(let $t72=$.it($.ix($.np.nonzero($.gt($.ix(f,c),0)),0)),$t73=0;$t73<$t72.length;$t73++){const j=$t72[$t73];if((($.ix(WR,j)!=null)&&$.t(used_w(j,y)))){$r.push($.b_int(j));}}return $r;})();
if(($.t(can)&&!$.t(v)&&$.t(LD.coins($.gk(s,'stage'),$.gk(s,'at'),y,t,$.ix(tongue,c),$.ix(groups,c),($.t($t74=o)?$t74:($.in(c,FL.CITY)?$.lt(y,$.ix(FL.CITY,c)):false)))))){$.m_append(X,$.D([['cause','names'],['ref',$.D([['tongue',$.ix(tongue,c)],['groups',$.ix(groups,c)],['since',$.gk(s,'at')]])],['more',lag(DL.v('led.NAMES'),'nm',c)]]));
}
if(($.t(can)&&$.t(v)&&$.t($.ge($.gk(s,'stage'),2)))){sh=$.div($.mul(1000,$.b_sum((()=>{const $r=[];for(let $t75=$.it(v),$t76=0;$t76<$t75.length;$t76++){const j=$t75[$t76];$r.push($.ixt(f,[c,j]));}return $r;})())),$.ix(S,c));
j=$.b_maxk(v,((j)=>$.ixt(f,[c,j])));
if($.t($.ge(sh,$.gk(LD.P,'SHARE')))){same=(()=>{for(let $t77=$.it(v),$t78=0;$t78<$t77.length;$t78++){const j=$t77[$t78];if($.t($.eq($.ix(SC,j),$.ix(SC,c))))return true;}return false;})();
$.m_append(X,$.D([['cause',($.t(same)?'learn':'idea')],['ref',$.D([['via',$.b_maxk((()=>{const $r=[];for(let $t79=$.it(v),$t80=0;$t80<$t79.length;$t80++){const j=$t79[$t80];if($.t($.eq($.ix(SC,j),$.ix(SC,c)))){$r.push(j);}}return $r;})(),((j)=>$.ixt(f,[c,j])),j)]])],['more',lag($.mul(($.t(same)?DL.v('led.LEARN'):DL.v('led.IDEA')),$.max2(0.35,$.min2(3.0,$.pow($.div($.mul($.ix($.gk(LD.P,'LOADS'),2),2.5),Math.max(t,1)),0.5)))),'ln',c)]]));
}
}
k_=$.m_get(cap,o);
if(($.t(can)&&$.t(o)&&(k_!=null)&&$.t($.ne(k_,c))&&$.t($.eq($.ix($.ix(own,k_),q),o))&&($.ix(WR,k_)!=null)&&$.t(used_w(k_,y)))){$.m_append(X,$.D([['cause','rule'],['ref',$.D([['realm',o]])],['more',lag(DL.v('led.RULE'),'rl',c)]]));
}
if(($.t(can)&&$.in(c,FA)&&$.t($.ge($.ix($.ix(FA,c),1),0))&&$.t($.ge(y,$.ix($.ix(FA,c),0)))&&($.ix(WR,$.ix($.ix(FA,c),1))!=null))){$.m_append(X,$.D([['cause','faith'],['ref',$.D([['via',$.ix($.ix(FA,c),1)]])],['more',lag(DL.v('led.FAITH'),'fa',c)]]));
}
if(($.t($.ge(y,$.ix($.gk(B0,'U2'),c)))&&$.t($.ge(y,1750)))){$.m_append(X,$.D([['cause','school'],['ref',$.D([['year',y]])]]));
}
{const $t81=$.u(LD.step(s,y,X));$.set(ST,c,$t81[0]);e=$t81[1];}
if($.t(e)){$.set(e,'q',q);
$.m_append($.ix(LOG,c),e);
$.m_append(act,[c,e]);
}
}
for(let $t82=$.it(act),$t83=0;$t83<$t82.length;$t83++){const $t84=$.u($t82[$t83]);c=$t84[0];e=$t84[1];if($.t($.eq($.gk(e,'to'),4))){$.set(WR,c,y);
$.set(known,$.ix(SC,c),true);
}
}
}
}
return [LOG,WR,TT,EE,TOP,PR];
},[],false);
known=$.b_defaultdict($.b_bool);
SYS=$.D([[0,$.D([['n','疊橫畫'],['kind','mult'],['base',10],['bare',1],['how','一到四橫畫疊起來，五以後另有記號；先寫幾個，再寫百、千']])],[1,$.D([['n','點和槓'],['kind','add'],['base',20],['signs',[[1,'點'],[5,'槓'],[20,'圈'],[100,'雙圈'],[400,'葉'],[8000,'花']]],['how','一點是一，一槓是五，二十進一圈']])],[2,$.D([['n','繩結'],['kind','place'],['base',10],['how','繩上分段打結，越前面的段單位越大；空一段就是沒有']])],[3,$.D([['n','泥丸印'],['kind','add'],['base',60],['signs',[[1,'錐'],[10,'丸'],[60,'大錐'],[600,'大錐帶丸'],[3600,'大丸']]],['how','小錐是一，圓丸是十，六十換大錐']])],[4,$.D([['n','刻痕'],['kind','add'],['base',10],['signs',[[1,'劃'],[5,'叉口'],[10,'叉'],[50,'叉劃'],[100,'框'],[500,'半框'],[1000,'滿框']]],['how','一劃一個，五個刻開口，十個刻叉']])]]);
ZERO=$.D([['n','位值和零'],['kind','place'],['base',10],['digits',1],['zero',1],['how','十個記號，擺在哪一位就是多少，空位寫零']]);
save=$.fn(function(LOG,WR,TT,EE,TOP,PR){let REF,RI,ref,ck,keys,cls,q,v,z,m,t,ed,i,a,b,o,born,s,c,e,tot,q0,k,W,spearmanr,J,x;REF=[];
RI=$.D([]);
WR=(()=>{const $r=[];for(let $t85=$.it(WR),$t86=0;$t86<$t85.length;$t86++){const w=$t85[$t86];$r.push(((w==null)?9999:w));}return $r;})();
ref=$.fn(function(d){let k;k=$.dumps(d,true);
if(!$.in(k,RI)){$.set(RI,k,$.b_len(REF));
$.m_append(REF,d);
}
return $.ix(RI,k);
},['d'],false);
ck=$.b_list(LD.CAUSES);
keys=$.b_sorted((()=>{const $r=$.b_set();for(let $t87=$.it(EE),$t88=0;$t88<$t87.length;$t88++){const E=$t87[$t88];for(let $t89=$.it(E),$t90=0;$t90<$t89.length;$t90++){const e=$t89[$t90];$r.add(e);}}return $r;})(),null,false);
cls=[];
for(let $t91=0,$t92=NQ;$t91<$t92;$t91++){q=$t91;v=$.np.array((()=>{const $r=[];for(let $t93=$.it(keys),$t94=0;$t94<$t93.length;$t94++){const e=$t93[$t94];$r.push($.m_get($.ix(EE,q),e,0.0));}return $r;})());
z=$.sl($.np.sort(v),null,null,(-1));
m=$.b_len(z);
t=(()=>{const $r=[];for(let $t95=$.it([[0.03,1.5],[0.09,1],[0.2,0.5],[0.42,0.2]]),$t96=0;$t96<$t95.length;$t96++){const $t97=$.u($t95[$t96]);const x=$t97[0];const y=$t97[1];$r.push($.max2($.ix(z,$.b_int($.mul(m,x))),$.mul($.ix($.gk(LD.P,'LOADS'),0),y)));}return $r;})();
$.m_append(cls,$.m_sum($.ge($.nd(v,[$.S(null,null,null),null]),$.nd($.np.array(t),[null,$.S(null,null,null)])),1));
}
cls=$.np.array(cls).T;
ed=[];
for(let $t98=$.it(keys),$t99=0;$t99<$t98.length;$t99++){i=$t99;const $t100=$.u($t98[$t99]);a=$t100[0];b=$t100[1];o=[];
for(let $t101=0,$t102=NQ;$t101<$t102;$t101++){q=$t101;if((!$.t(o)||$.t($.ne($.ix(o,(-1)),$.ix($.ix(cls,i),q))))){o=$.iadd(o,[q,$.b_int($.ix($.ix(cls,i),q))]);
}
}
if($.b_any($.sl(o,1,null,2))){$.m_append(ed,$.add([a,b,($.in([a,b],FL.road)?2:($.in([a,b],FL.sea)?1:0))],o));
}
}
born=$.D([]);
for(let $t103=0,$t104=5;$t103<$t104;$t103++){s=$t103;c=$.b_mink((()=>{const $r=[];for(let $t105=0,$t106=n;$t105<$t106;$t105++){const c=$t105;if($.t($.eq($.ix(SC,c),s))){$r.push(c);}}return $r;})(),((c)=>$.ix(WR,c)));
e=($.t($.lt($.ix(WR,c),9999))?$.ix($.ix(LOG,c),(-1)):$.D([['cause','school'],['ref',$.D([])]]));
$.set(born,s,$.D([['c',c],['y',$.ix(WR,c)],['cause',$.gk(e,'cause')],['via',$.m_get($.gk(e,'ref'),'via',(-1))]]));
}
tot=$.b_Counter((()=>{const $r=[];for(let $t107=$.it(LOG),$t108=0;$t108<$t107.length;$t108++){const L=$t107[$t108];for(let $t109=$.it(L),$t110=0;$t110<$t109.length;$t110++){const e=$t109[$t110];$r.push($.gk(e,'cause'));}}return $r;})());
q0=$.m_index(Y,(-1000));
o=$.np.argsort($.neg($.ix(TT,q0)),undefined,'stable');
k=$.fd(n,5);
W=$.np.array(WR);
spearmanr=$.sp.spearmanr;
J=$.D([['good',FL.GOOD],['g',(()=>{const $r=[];for(let $t111=$.it(GD),$t112=0;$t112<$t111.length;$t112++){const x=$t111[$t112];$r.push($.m_join('',x));}return $r;})()],['stage',LD.STAGES],['cause',(()=>{const $r=[];for(let $t113=$.it($.m_items(LD.CAUSES)),$t114=0;$t114<$t113.length;$t114++){const $t115=$.u($t113[$t114]);const k_=$t115[0];const v=$t115[1];$r.push([k_,$.ix(v,0),(($.ix(v,1)==null)?(-1):$.ix(v,1))]);}return $r;})()],['P',LD.P],['sys',SYS],['zero',ZERO],['t',(()=>{const $r=[];for(let $t116=0,$t117=n;$t116<$t117;$t116++){const c=$t116;$r.push($.m_join('',(()=>{const $r=[];for(let $t118=0,$t119=NQ;$t118<$t119;$t118++){const q=$t118;$r.push(String.fromCharCode($.add(35,Math.min(90,$.b_round((3*Math.log2($.max2(1,$.ix($.ix(TT,q),c)))))))));}return $r;})()));}return $r;})()],['pr',PR],['log',(()=>{const $r=[];for(let $t120=$.it(LOG),$t121=0;$t121<$t120.length;$t121++){const L=$t120[$t121];$r.push((()=>{const $r=[];for(let $t122=$.it(L),$t123=0;$t123<$t122.length;$t123++){const e=$t122[$t123];$r.push([$.gk(e,'q'),$.gk(e,'year'),$.gk(e,'old'),$.gk(e,'to'),$.m_index(ck,$.gk(e,'cause')),ref($.gk(e,'ref')),$.gk(e,'since')]);}return $r;})());}return $r;})()],['ref',REF],['edge',ed],['born',born],['stat',$.D([['by',$.dm(tot)],['fifth',(()=>{const $r=[];for(let $t124=0,$t125=5;$t124<$t125;$t124++){const i=$t124;$r.push($.b_int($.np.median($.ix(W,$.sl(o,$.mul(i,k),$.mul((i+1),k),null)))));}return $r;})()],['rho',$.b_round($.b_float($.at(spearmanr($.ix(TT,q0),W),'statistic')),2)],['old',(()=>{const $r=[];for(let $t126=0,$t127=5;$t126<$t127;$t126++){const i=$t126;$r.push($.b_int($.np.median($.ix($.np.array($.gk(B0,'U2')),$.sl(o,$.mul(i,k),$.mul((i+1),k),null)))));}return $r;})()],['ctrl',($.t($X.exists($.add(HERE_,'/ledger_control.json')))?$X.jload($X.open($.add(HERE_,'/ledger_control.json'),'r')):null)]])]]);
x=$.dumps(J,false);
$.m_write($X.open($.add(P_,'ledger.json'),'w'),x);
undefined;
$.set($.gk(H,'U'),2,(()=>{const $r=[];for(let $t128=$.it(WR),$t129=0;$t129<$t128.length;$t129++){const w=$t128[$t129];$r.push($.b_int(w));}return $r;})());
$.set($.gk(H,'K'),2,(()=>{const $r=[];for(let $t130=0,$t131=n;$t130<$t131;$t130++){const c=$t130;$r.push(($.t($.lt($.ix(WR,c),9999))?$.b_int($.gk($.ix($.ix(LOG,c),(-1)),'since')):9999));}return $r;})());
$.set($.gk(H,'U'),6,(()=>{const $r=[];for(let $t132=$.it($.b_zip($.gk(B0,'U6'),WR)),$t133=0;$t133<$t132.length;$t133++){const $t134=$.u($t132[$t133]);const a=$t134[0];const w=$t134[1];$r.push($.min2(9999,$.max2(a,$.add(w,13))));}return $r;})());
$X.jdump(H,$X.open($.add(P_,'history.json'),'w'));
},['LOG','WR','TT','EE','TOP','PR'],false);
used_w=$.fn(function(c,y){return (!(()=>{for(let $t135=$.it($.ix($.ix(FL.LOSS,2),c)),$t136=0;$t136<$t135.length;$t136++){const $t137=$.u($t135[$t136]);const a=$t137[0];const b=$t137[1];if(($.t($.le(a,y))&&$.t($.lt(y,b))))return true;}return false;})());
},['c','y'],false);
if((($X.main==='ledger'?'__main__':'ledger')==='__main__')){if($.t($X.env.get('BASE'))){$X.jdump(H,$X.open($.add(P_,'history.json'),'w'));
undefined;
$.exit();
}
{const $t138=$.u(run());LOG=$t138[0];WR=$t138[1];TT=$t138[2];EE=$t138[3];TOP=$t138[4];PR=$t138[5];}
tot=$.b_Counter((()=>{const $r=[];for(let $t139=$.it(LOG),$t140=0;$t140<$t139.length;$t140++){const L=$t139[$t140];for(let $t141=$.it(L),$t142=0;$t142<$t141.length;$t142++){const e=$t141[$t142];$r.push($.gk(e,'cause'));}}return $r;})());
undefined;
undefined;
for(let $t143=0,$t144=5;$t143<$t144;$t143++){s=$t143;c=$.b_mink((()=>{const $r=[];for(let $t145=0,$t146=n;$t145<$t146;$t145++){const c=$t145;if(($.t($.eq($.ix(SC,c),s))&&($.ix(WR,c)!=null))){$r.push(c);}}return $r;})(),((c)=>$.ix(WR,c)));
e=$.ix($.ix(LOG,c),(-1));
undefined;
}
U0=$.np.array($.gk(B0,'U2'));
W=$.np.array((()=>{const $r=[];for(let $t147=$.it(WR),$t148=0;$t148<$t147.length;$t148++){const w=$t147[$t148];$r.push(((w==null)?9999:w));}return $r;})());
undefined;
for(let $t149=0,$t150=7;$t149<$t150;$t149++){f=$t149;z=(()=>{const $r=[];for(let $t151=0,$t152=n;$t151<$t152;$t151++){const c=$t151;if($.t($.eq($.ix(F,c),f))){$r.push(c);}}return $r;})();
undefined;
}
for(let $t153=$.it([(-3500),(-3000),(-2500),(-2000),(-1500),(-1000),(-500),0,500,1000]),$t154=0;$t154<$t153.length;$t154++){y=$t153[$t154];st=(()=>{const $r=[];for(let $t155=$.it(LOG),$t156=0;$t156<$t155.length;$t156++){const L=$t155[$t156];$r.push($.b_max($.add([0],$.sl((()=>{const $r=[];for(let $t157=$.it(L),$t158=0;$t158<$t157.length;$t158++){const e=$t157[$t158];if($.t($.le($.gk(e,'year'),y))){$r.push($.gk(e,'to'));}}return $r;})(),(-1),null,null))));}return $r;})();
undefined;
}
q0=$.m_index(Y,(-1000));
t=$.ix(TT,q0);
o=$.np.argsort($.neg(t));
k=$.fd(n,5);
undefined;
spearmanr=$.sp.spearmanr;
undefined;
if($.t(SHUF)){$X.jdump($.D([['fifth',(()=>{const $r=[];for(let $t159=0,$t160=5;$t159<$t160;$t159++){const i=$t159;$r.push($.b_int($.np.median($.ix(W,$.sl(o,$.mul(i,k),$.mul((i+1),k),null)))));}return $r;})()],['rho',$.b_round($.b_float($.at(spearmanr(t,W),'statistic')),2)]]),$X.open($.add(HERE_,'/ledger_control.json'),'w'));
}else if(!$.t($X.env.get('DRY'))){save(LOG,WR,TT,EE,TOP,PR);
}

}
};
MODS['econ']=($X,$)=>{'use strict';let HERE_,E,FL,fast,P,D,H,C,F,Y,NQ,n,h01,used,LL,GD,P_,coast,DL,SCALE,STEP,NOWAR,NOPULL,NOLEAGUE,lag,own,c,o,v,j,cur,q,cap,TT,tech,MT,ORE,h,lat,_or,YIELD,MORE,WEAR,VAL,CHEAP,best,val0,other,p0,fam,units,U,T0,NU,UC,NB,a,b,adjc,run,ISS,leagues,ch,save,stat,R,Z,k,f,J;
$X.exp('econ',{HERE_:[()=>HERE_,$v=>{HERE_=$v}],E:[()=>E,$v=>{E=$v}],FL:[()=>FL,$v=>{FL=$v}],fast:[()=>fast,$v=>{fast=$v}],P:[()=>P,$v=>{P=$v}],D:[()=>D,$v=>{D=$v}],H:[()=>H,$v=>{H=$v}],C:[()=>C,$v=>{C=$v}],F:[()=>F,$v=>{F=$v}],Y:[()=>Y,$v=>{Y=$v}],NQ:[()=>NQ,$v=>{NQ=$v}],n:[()=>n,$v=>{n=$v}],h01:[()=>h01,$v=>{h01=$v}],used:[()=>used,$v=>{used=$v}],LL:[()=>LL,$v=>{LL=$v}],GD:[()=>GD,$v=>{GD=$v}],P_:[()=>P_,$v=>{P_=$v}],coast:[()=>coast,$v=>{coast=$v}],DL:[()=>DL,$v=>{DL=$v}],SCALE:[()=>SCALE,$v=>{SCALE=$v}],STEP:[()=>STEP,$v=>{STEP=$v}],NOWAR:[()=>NOWAR,$v=>{NOWAR=$v}],NOPULL:[()=>NOPULL,$v=>{NOPULL=$v}],NOLEAGUE:[()=>NOLEAGUE,$v=>{NOLEAGUE=$v}],lag:[()=>lag,$v=>{lag=$v}],own:[()=>own,$v=>{own=$v}],c:[()=>c,$v=>{c=$v}],o:[()=>o,$v=>{o=$v}],v:[()=>v,$v=>{v=$v}],j:[()=>j,$v=>{j=$v}],cur:[()=>cur,$v=>{cur=$v}],q:[()=>q,$v=>{q=$v}],cap:[()=>cap,$v=>{cap=$v}],TT:[()=>TT,$v=>{TT=$v}],tech:[()=>tech,$v=>{tech=$v}],MT:[()=>MT,$v=>{MT=$v}],ORE:[()=>ORE,$v=>{ORE=$v}],h:[()=>h,$v=>{h=$v}],lat:[()=>lat,$v=>{lat=$v}],_or:[()=>_or,$v=>{_or=$v}],YIELD:[()=>YIELD,$v=>{YIELD=$v}],MORE:[()=>MORE,$v=>{MORE=$v}],WEAR:[()=>WEAR,$v=>{WEAR=$v}],VAL:[()=>VAL,$v=>{VAL=$v}],CHEAP:[()=>CHEAP,$v=>{CHEAP=$v}],best:[()=>best,$v=>{best=$v}],val0:[()=>val0,$v=>{val0=$v}],other:[()=>other,$v=>{other=$v}],p0:[()=>p0,$v=>{p0=$v}],fam:[()=>fam,$v=>{fam=$v}],units:[()=>units,$v=>{units=$v}],U:[()=>U,$v=>{U=$v}],T0:[()=>T0,$v=>{T0=$v}],NU:[()=>NU,$v=>{NU=$v}],UC:[()=>UC,$v=>{UC=$v}],NB:[()=>NB,$v=>{NB=$v}],a:[()=>a,$v=>{a=$v}],b:[()=>b,$v=>{b=$v}],adjc:[()=>adjc,$v=>{adjc=$v}],run:[()=>run,$v=>{run=$v}],ISS:[()=>ISS,$v=>{ISS=$v}],leagues:[()=>leagues,$v=>{leagues=$v}],ch:[()=>ch,$v=>{ch=$v}],save:[()=>save,$v=>{save=$v}],stat:[()=>stat,$v=>{stat=$v}],R:[()=>R,$v=>{R=$v}],Z:[()=>Z,$v=>{Z=$v}],k:[()=>k,$v=>{k=$v}],f:[()=>f,$v=>{f=$v}],J:[()=>J,$v=>{J=$v}]});



HERE_=$X.dirname($X.abspath('/econ.py'));

$.set($X.env,'NOECON','1');
E=$X.imp('econ_rules_candidate');FL=$X.imp('flow');fast=$X.imp('fast');
{const $t1=$X.imp('flow');P=$t1.P;D=$t1.D;H=$t1.H;C=$t1.C;F=$t1.F;Y=$t1.Y;NQ=$t1.NQ;n=$t1.n;h01=$t1.h01;used=$t1.used;LL=$t1.LL;GD=$t1.MK;P_=$t1.P_;coast=$t1.coast;}
DL=FL.DL;
DL.use('econ',E);
SCALE=FL.SCALE;
STEP=30;
NOWAR=$X.env.get('NOWAR');
NOPULL=$X.env.get('NOPULL');
NOLEAGUE=$X.env.get('NOLEAGUE');
lag=$.fn(function(mean,...a){return $.b_int($.mul((-$.log($.div($.add(h01(...$.it(a)),1),1001))),mean));
},['mean'],false);
own=[];
for(let $t2=0,$t3=n;$t2<$t3;$t2++){c=$t2;o=$.ix($.gk(H,'own'),c);
v=$.mul([0],NQ);
j=0;
cur=0;
for(let $t4=0,$t5=NQ;$t4<$t5;$t4++){q=$t4;while(((j<$.b_len(o))&&$.t($.le($.ix(o,j),q)))){cur=$.ix(o,(j+1));
j=(j+2);
}
$.set(v,q,cur);
}
$.m_append(own,v);
}
cap=(()=>{const $r=$.D();for(let $t6=$.it($.m_items($.gk(H,'pol'))),$t7=0;$t7<$t6.length;$t7++){const $t8=$.u($t6[$t7]);const k=$t8[0];const v=$t8[1];$r.set($.b_int(k),$.sub($.gk(v,'cap'),1));}return $r;})();
TT=$.D([['bronze',1],['iron',3],['paper',6],['powder',7],['ship',8],['steam',9],['rail',10],['electric',11],['net',13],['star',16]]);
tech=$.fn(function(c,y){return $.b_frozenset((()=>{const $r=[];for(let $t9=$.it($.m_items(TT)),$t10=0;$t10<$t9.length;$t10++){const $t11=$.u($t9[$t10]);const k=$t11[0];const t=$t11[1];if($.t(used(t,c,y))){$r.push(k);}}return $r;})());
},['c','y'],false);
MT=$.b_list(E.METALS);
ORE=(()=>{const $r=$.D();for(let $t12=$.it(MT),$t13=0;$t13<$t12.length;$t13++){const m=$t12[$t13];$r.set(m,[]);}return $r;})();
for(let $t14=0,$t15=n;$t14<$t15;$t14++){c=$t14;h=$.gk($.ix(P,c),'h');
lat=$.ix($.ix(LL,c),1);
if(($.in('金',$.ix(GD,c))&&$.t($.lt(h01('cu',c),520)))){$.m_append($.gk(ORE,'銅'),c);
}
if(($.t($.gt(h,0.45))&&$.t($.lt(h01('au',c),75)))){$.m_append($.gk(ORE,'金'),c);
}
if(($.t($.gt(h,0.45))&&$.t($.lt(h01('ag',c),85)))){$.m_append($.gk(ORE,'銀'),c);
}
if(($.t($.gt(h,0.3))&&$.t($.lt(h01('sn',c),38)))){$.m_append($.gk(ORE,'錫'),c);
}
if($.t($.lt(h01('fe',c),170))){$.m_append($.gk(ORE,'鐵'),c);
}
if(($.t($.lt(lat,26))&&$.t($.lt(h01('al',c),90)))){$.m_append($.gk(ORE,'鋁'),c);
}
}
_or=$.gk($.gk($X.jload($X.open($.add(P_,'haz_world.json'),'r')),'tw'),'ore');
$.set(ORE,'銅',(()=>{const $r=[];for(let $t16=0,$t17=n;$t16<$t17;$t16++){const c=$t16;if($.t($.and($.ix(_or,c),1))){$r.push(c);}}return $r;})());
$.set(ORE,'錫',(()=>{const $r=[];for(let $t18=0,$t19=n;$t18<$t19;$t18++){const c=$t18;if($.t($.and($.ix(_or,c),2))){$r.push(c);}}return $r;})());
$.set(ORE,'金',(()=>{const $r=[];for(let $t20=0,$t21=n;$t20<$t21;$t20++){const c=$t20;if($.t($.and($.shr($.ix(_or,c),12),1))){$r.push(c);}}return $r;})());
$.set(ORE,'銀',(()=>{const $r=[];for(let $t22=0,$t23=n;$t22<$t23;$t22++){const c=$t22;if($.t($.and($.shr($.ix(_or,c),13),1))){$r.push(c);}}return $r;})());
$.set(ORE,'鋁',(()=>{const $r=[];for(let $t24=0,$t25=n;$t24<$t25;$t24++){const c=$t24;if($.t($.and($.shr($.ix(_or,c),17),1))){$r.push(c);}}return $r;})());
YIELD=DL.table('eco.YIELD');
MORE=[['',1],['bronze',10],['iron',22],['paper',40],['ship',70],['steam',600],['electric',5000],['net',26000]];
WEAR=DL.table('eco.WEAR');
VAL=$.D([['穗',12],['魚',15],['鹽',40],['陶',20],['帛',90],['金',120],['玉',700],['羊',40],['木',8],['石',30]]);
CHEAP=[['',1000],['paper',800],['ship',650],['steam',160],['electric',40],['net',8]];
best=$.fn(function(t,T_){let r,k,v;r=$.ix($.ix(t,0),1);
for(let $t26=$.it(t),$t27=0;$t27<$t26.length;$t27++){const $t28=$.u($t26[$t27]);k=$t28[0];v=$t28[1];if((!$.t(k)||$.in(k,T_))){r=v;
}
}
return r;
},['t','T_'],false);
val0=$.np.array((()=>{const $r=[];for(let $t29=0,$t30=n;$t29<$t30;$t29++){const c=$t29;$r.push($.ix(VAL,$.ix($.ix(GD,c),0)));}return $r;})(),$.b_float);
other=$.np.array((()=>{const $r=[];for(let $t31=0,$t32=n;$t31<$t32;$t31++){const i=$t31;$r.push((()=>{const $r=[];for(let $t33=0,$t34=n;$t33<$t34;$t33++){const j=$t33;$r.push(($.t($.ne($.ix($.ix(GD,i),0),$.ix($.ix(GD,j),0)))?1.0:0.3));}return $r;})());}return $r;})());
p0=$.np.array((()=>{const $r=[];for(let $t35=0,$t36=n;$t35<$t36;$t35++){const c=$t35;let $t37;$r.push(($.t($t37=$.gk($.ix(P,c),'p'))?$t37:60));}return $r;})(),$.b_float);
fam=$.np.array(F);
units=$.fn(function(){let MX;MX=$X.imp('marks');
MX.first();
return [$.b_list(MX.MB),MX.T];
},[],false);
{const $t38=$.u(units());U=$t38[0];T0=$t38[1];}
NU=$.b_len(T0);
UC=(()=>{const $r=[];for(let $t39=0,$t40=NU;$t39<$t40;$t39++){const u=$t39;$r.push((()=>{const $r=[];for(let $t41=0,$t42=n;$t41<$t42;$t41++){const c=$t41;if($.t($.eq($.ix(U,c),u))){$r.push(c);}}return $r;})());}return $r;})();
NB=$.b_defaultdict($.b_set);
for(let $t43=$.it($.add($.b_list(FL.land),$.b_list(FL.sea))),$t44=0;$t44<$t43.length;$t44++){const $t45=$.u($t43[$t44]);a=$t45[0];b=$t45[1];if($.t($.ne($.ix(U,a),$.ix(U,b)))){$.m_add($.ix(NB,$.ix(U,a)),$.ix(U,b));
$.m_add($.ix(NB,$.ix(U,b)),$.ix(U,a));
}
}
adjc=$.b_defaultdict($.b_set);
for(let $t46=$.it(FL.land),$t47=0;$t47<$t46.length;$t47++){const $t48=$.u($t46[$t47]);a=$t48[0];b=$t48[1];$.m_add($.ix(adjc,a),b);
$.m_add($.ix(adjc,b),a);
}
run=$.fn(function(){let G,ST,LOG,MO,MLOG,TM,TLOG,MW,S,mined,worn,LE,UL,UW,LM,FOUND,O,WL,ev,mem,f0,q,y1,y0,ks,T_,f,_,thru,dist,pp,TE,WO,SRC,i,m,js,a,k,z,b,made,ok,cheap,y,lg,mc,mi,f1,S1,T,grp,gn,c,l,by,BY,hub,sv,tot,tmi,sh,ch,cs,now,w,cz,rf,te,can,lack,ref,e,coinm,issue,new$,s,h,hs,want,t,shr,j,g,b_,LG_,w0,net,mat,hd,fa,md;let $t121;G=$.mul([1000],n);
ST=(()=>{const $r=[];for(let $t49=0,$t50=n;$t49<$t50;$t49++){const _=$t49;$r.push(E.fresh($.ix(Y,0)));}return $r;})();
LOG=(()=>{const $r=[];for(let $t51=0,$t52=n;$t51<$t52;$t51++){const _=$t51;$r.push([]);}return $r;})();
MO=$.mul([null],n);
MLOG=(()=>{const $r=[];for(let $t53=0,$t54=n;$t53<$t54;$t53++){const _=$t53;$r.push([]);}return $r;})();
TM=$.mul([null],n);
TLOG=(()=>{const $r=[];for(let $t55=0,$t56=n;$t55<$t56;$t55++){const _=$t55;$r.push([]);}return $r;})();
MW=(()=>{const $r=[];for(let $t57=0,$t58=n;$t57<$t58;$t57++){const _=$t57;$r.push($.D([]));}return $r;})();
S=$.np.zeros([n,$.b_len(MT)]);
mined=$.np.zeros($.b_len(MT));
worn=$.np.zeros($.b_len(MT));
LE=[];
UL=$.mul([(-1)],NU);
UW=$.D([]);
LM=(()=>{const $r=[];for(let $t59=0,$t60=n;$t59<$t60;$t59++){const _=$t59;$r.push([]);}return $r;})();
FOUND=$.b_set();
O=$.D([['gr',[]],['mat',[]],['coin',[]],['st',[]],['wo',[]],['rate',[]],['grp',[]],['T',[]],['hold',[]]]);
WL=$.b_Counter();
ev=$.fn(function(l,y,cause,u,ref){
$.m_append($.gk($.ix(LE,l),'ev'),[y,cause,u,ref]);
},['l','y','cause','u','ref'],false);
mem=$.fn(function(l){return (()=>{const $r=[];for(let $t61=0,$t62=NU;$t61<$t62;$t61++){const u=$t61;if($.t($.eq($.ix(UL,u),l))){$r.push(u);}}return $r;})();
},['l'],false);
f0=null;
for(let $t63=0,$t64=NQ;$t63<$t64;$t63++){q=$t63;y1=$.ix(Y,q);
y0=((q!==0)?$.ix(Y,(q-1)):y1);
ks=Math.max(1,Math.ceil($.div($.sub(y1,y0),STEP)));
FL.NOW_=G;
{const $t65=$.u(FL.flows(q,SCALE));T_=$t65[0];f=$t65[1];_=$t65[2];thru=$t65[3];}
dist=$.at(FL.flows,'dist');
pp=$.np.array((()=>{const $r=[];for(let $t66=0,$t67=n;$t66<$t67;$t66++){const c=$t66;$r.push(FL.pop(c,q));}return $r;})());
TE=(()=>{const $r=[];for(let $t68=0,$t69=n;$t68<$t69;$t68++){const c=$t68;$r.push(tech(c,y1));}return $r;})();
WO=$.np.full([n,$.b_len(MT)],$.np.nan);
SRC=$.np.full([n,$.b_len(MT)],(-1));
for(let $t70=$.it(MT),$t71=0;$t71<$t70.length;$t71++){i=$t71;m=$t70[$t71];js=(()=>{const $r=[];for(let $t72=$.it($.ix(ORE,m)),$t73=0;$t73<$t72.length;$t73++){const j=$t72[$t73];if((E.cost(m,$.ix(TE,j))!=null)){$r.push(j);}}return $r;})();
if($.t(js)){a=$.mul($.np.array((()=>{const $r=[];for(let $t74=$.it(js),$t75=0;$t75<$t74.length;$t75++){const j=$t74[$t75];$r.push([E.cost(m,$.ix(TE,j))]);}return $r;})(),$.b_float),$.add(1,$.div($.mul($.ix(dist,js),$.gk(E.P,'FAR')),1000000.0)));
k=$.m_argmin(a,0);
$.setnd(WO,[$.S(null,null,null),i],$.m_min(a,0));
$.setnd(SRC,[$.S(null,null,null),i],$.ix($.np.array(js),k));
}
if((m==='鐵')){z=$.b_float($.ix($.ix($.gk($.ix(E.METALS,m),'cost'),0),1));
b=$.or($.np.isnan($.nd(WO,[$.S(null,null,null),i])),$.gt($.nd(WO,[$.S(null,null,null),i]),z));
$.sett(WO,[b,i],z);
$.sett(SRC,[b,i],(-1));
}
}
$.set(WO,$.np.isinf(WO),$.np.nan);
WO=$.np.floor(WO);
made=$.np.array((()=>{const $r=[];for(let $t76=0,$t77=n;$t76<$t77;$t76++){const c=$t76;$r.push((()=>{const $r=[];for(let $t78=$.it(MT),$t79=0;$t79<$t78.length;$t79++){const i=$t79;const m=$t78[$t79];let $t80;$r.push(($.in($.gk($.ix(E.METALS,m),'made'),$.ix(TE,c))?true:($.t($t80=$.ge($.ixt(SRC,[c,i]),0))?($.in($.gk($.ix(E.METALS,m),'made'),$.ix(TE,$.ixt(SRC,[c,i])))?$.lt($.ixt(dist,[$.ixt(SRC,[c,i]),c]),2500):false):$t80)));}return $r;})());}return $r;})());
ok=$.and($.inv($.np.isnan(WO)),$.inv(made));
cheap=$.div($.np.array((()=>{const $r=[];for(let $t81=$.it(TE),$t82=0;$t82<$t81.length;$t82++){const t=$t81[$t82];$r.push(best(CHEAP,t));}return $r;})()),1000);
for(let $t83=1,$t84=$.add(ks,1);$t83<$t84;$t83++){k=$t83;y=$.add(y0,$.fd($.mul($.sub(y1,y0),k),ks));
lg=(()=>{const $r=[];for(let $t85=0,$t86=n;$t85<$t86;$t85++){const c=$t85;$r.push(($.t($.eq($.ix($.ix(own,c),q),0))?$.ix(UL,$.ix(U,c)):(-1)));}return $r;})();
mc=(()=>{const $r=$.D();for(let $t87=$.it($.fromkeys(MO)),$t88=0;$t88<$t87.length;$t88++){const i=$t88;const m=$t87[$t88];$r.set(m,i);}return $r;})();
mi=(()=>{const $r=[];for(let $t89=$.it(MO),$t90=0;$t90<$t89.length;$t90++){const m=$t89[$t90];$r.push(($.t(m)?$.ix(mc,m):(-1)));}return $r;})();
{const $t91=$.u(fast.favour(f,lg,mi,DL.v('eco.TOLL'),DL.v('eco.SAME')));f1=$t91[0];S1=$t91[1];}
T=$.add(S1,$.mul(thru,0.5));
grp=$.ge(fast.pool(f1,U,NU),$.gk(E.P,'PARTNER'));
$.sett(grp,[$.np.arange(n),U],false);
gn=$.m_sum(grp,1);
if(!$.t(NOLEAGUE)){leagues(y,q,f1,T,pp,TE,UL,UW,LE,ev,mem,FOUND,(()=>{const $r=[];for(let $t92=$.it(ST),$t93=0;$t93<$t92.length;$t93++){const s=$t92[$t93];$r.push($.gk(s,'stage'));}return $r;})());
}
for(let $t94=0,$t95=n;$t94<$t95;$t94++){c=$t94;l=($.t($.eq($.ix($.ix(own,c),q),0))?$.ix(UL,$.ix(U,c)):(-1));
if($.t($.ne(($.t($.ix(LM,c))?$.ix($.ix($.ix(LM,c),(-1)),1):(-1)),l))){$.m_append($.ix(LM,c),[y,l]);
}
}
by=$.fn(function(c){let o,l,j;o=$.ix($.ix(own,c),q);
if($.t(o)){return (''+'r'+$.fmt(o,''));
}
l=$.ix(UL,$.ix(U,c));
if($.t($.ge(l,0))){return ($.t($.ge($.sub(y,$.gk($.ix(LE,l),'y')),$.gk(E.P,'STANDARD')))?(''+'l'+$.fmt(l,'')):null);
}
j=$.b_int($.m_argmax($.ix(f1,c)));
return (($.t($.ix($.ix(own,j),q))&&$.t($.ge($.gk($.ix(ST,j),'stage'),4))&&$.t($.ge($.ixt(f1,[c,j]),$.mul(0.05,$.ix(S1,c)))))?(''+'r'+$.fmt($.ix($.ix(own,j),q),'')):null);
},['c'],false);
BY=(()=>{const $r=[];for(let $t96=0,$t97=n;$t96<$t97;$t96++){const c=$t96;$r.push(by(c));}return $r;})();
hub=(()=>{const $r=$.D();for(let $t98=$.it(cap),$t99=0;$t99<$t98.length;$t99++){const o=$t98[$t99];$r.set((''+'r'+$.fmt(o,'')),$.ix(cap,o));}return $r;})();
for(let $t100=$.it((()=>{const $r=$.b_set();for(let $t102=$.it(BY),$t103=0;$t103<$t102.length;$t103++){const b=$t102[$t103];if(($.t(b)&&($.ix(b,0)==='l'))){$r.add(b);}}return $r;})()),$t101=0;$t101<$t100.length;$t101++){l=$t100[$t101];$.set(hub,l,$.b_maxk($.ix(UC,$.gk($.ix(LE,$.b_int($.sl(l,1,null,null))),'u')),((c)=>$.ix(T,c))));
}
sv=$.mul($.np.where($.np.isnan(WO),0,WO),S);
tot=$.np.maximum($.m_sum(sv,1),1e-09);
tmi=(()=>{const $r=[];for(let $t104=$.it(TM),$t105=0;$t105<$t104.length;$t105++){const m=$t104[$t105];$r.push(($.t(m)?$.m_index(MT,m):(-1)));}return $r;})();
sh=$.div(fast.pool(f1,tmi,$.b_len(MT)),$.nd(S1,[$.S(null,null,null),null]));
ch=[];
for(let $t106=0,$t107=n;$t106<$t107;$t106++){c=$t106;if(($.t($.lt($.gk($.ix(ST,c),'stage'),2))||$.t($.lt($.ix(T,c),$.mul($.ix(E.LOADS,3),0.5))))){if(($.t($.ix(TM,c))&&$.t($.lt($.ix(T,c),$.mul($.ix(E.LOADS,3),0.3))))){$.m_append(ch,[c,null,'fade',$.D([['loads',$.b_int($.ix(T,c))]])]);
}
continue;
}
cs=(()=>{const $r=$.D();for(let $t108=$.it(MT),$t109=0;$t109<$t108.length;$t109++){const i=$t109;const m=$t108[$t109];if(($.t($.ixt(ok,[c,i]))&&($.t($.gt($.ixt(S,[c,i]),0))||$.t($.ge($.ixt(sh,[c,i]),0.05))))){$r.set(m,$.kw(E.appeal,[m,$.b_int($.mul(1000,$.ixt(sh,[c,i])))],$.D([['value',$.b_int($.ixt(WO,[c,i]))],['holding',$.b_int($.div($.mul(1000,$.ixt(sv,[c,i])),$.ix(tot,c)))]])));}}return $r;})();
now=$.ix(TM,c);
if(($.t(now)&&!$.t($.ixt(ok,[c,$.m_index(MT,now)])))){$.m_append(ch,($.t(cs)?[c,E.pick(cs),'mass',$.D([['metal',now]])]:[c,null,'mass',$.D([['metal',now]])]));
continue;
}
b=E.pick(cs,now);
if($.t($.ne(b,now))){w=$.m_setdefault($.ix(MW,c),['t',b],y);
if(($.t($.ge($.sub(y,w),90))||(now==null))){$.m_append(ch,[c,b,($.t(now)?'taken':'first'),$.D([['share',$.b_int($.mul(1000,$.ixt(sh,[c,$.m_index(MT,b)])))]])]);
}
}else {$.set(MW,c,(()=>{const $r=$.D();for(let $t110=$.it($.m_items($.ix(MW,c))),$t111=0;$t111<$t110.length;$t111++){const $t112=$.u($t110[$t111]);const k_=$t112[0];const v=$t112[1];if(($.ix(k_,0)!=='t')){$r.set(k_,v);}}return $r;})());
}
}
for(let $t113=$.it(ch),$t114=0;$t114<$t113.length;$t114++){const $t115=$.u($t113[$t114]);c=$t115[0];b=$t115[1];cz=$t115[2];rf=$t115[3];$.set(TM,c,b);
$.m_append($.ix(TLOG,c),[y,b,cz,rf]);
$.set(MW,c,(()=>{const $r=$.D();for(let $t116=$.it($.m_items($.ix(MW,c))),$t117=0;$t117<$t116.length;$t117++){const $t118=$.u($t116[$t117]);const k_=$t118[0];const v=$t118[1];if(($.ix(k_,0)!=='t')){$r.set(k_,v);}}return $r;})());
}
for(let $t119=0,$t120=n;$t119<$t120;$t119++){c=$t119;te=$.ix(TE,c);
{const $t122=$.u(E.reach($.b_int($.ix(T,c)),$.b_int($.ix(gn,c)),$.ix(TM,c),$.ix(BY,c),used(1,c,y),used(3,c,y),used(2,c,y),used(6,c,y),($.t($t121=used(8,c,y))?$t121:used(9,c,y)),used(13,c,y)));can=$t122[0];lack=$t122[1];}
ref=$.D([['loads',$.b_int($.ix(T,c))],['groups',$.b_int($.ix(gn,c))],['metal',$.ix(TM,c)],['by',$.ix(BY,c)],['via',($.t($.gt($.m_max($.ix(f1,c)),0))?$.b_int($.m_argmax($.ix(f1,c))):null)]]);
{const $t123=$.u(E.step($.ix(ST,c),y,can,$.b_int($.ix(T,c)),ref,lack));$.set(ST,c,$t123[0]);e=$t123[1];}
if($.t(e)){$.m_append($.ix(LOG,c),e);
}
}
coinm=$.D([]);
issue=$.fn(function(b,h){let z,old;if(!$.in(b,coinm)){z=(()=>{const $r=$.D();for(let $t124=$.it(MT),$t125=0;$t125<$t124.length;$t125++){const i=$t125;const m=$t124[$t125];if(($.t($.ixt(ok,[h,i]))&&!(m==='錫'||m==='鋁')&&($.t($.gt($.ixt(S,[h,i]),0))||$.t($.eq(m,$.ix(TM,h)))))){$r.set(m,$.kw(E.appeal,[m,0],$.D([['value',$.b_int($.ixt(WO,[h,i]))],['holding',$.b_int($.div($.mul(1000,$.ixt(sv,[h,i])),$.ix(tot,h)))],['coin',true]])));}}return $r;})();
old=$.m_get(ISS,b);
z=(()=>{const $r=$.D();for(let $t126=$.it($.m_items(z)),$t127=0;$t127<$t126.length;$t127++){const $t128=$.u($t126[$t127]);const k_=$t128[0];const v=$t128[1];$r.set(k_,$.add(v,($.t($.eq(k_,old))?300:0)));}return $r;})();
{const $t129=($.t(z)?$.b_maxk($.b_sorted(z,null,false),((m)=>$.ix(z,m))):null);$.set(coinm,b,$t129);$.set(ISS,b,$t129);}
}
return $.ix(coinm,b);
},['b','h'],false);
new$=[];
for(let $t130=0,$t131=n;$t130<$t131;$t130++){c=$t130;s=$.gk($.ix(ST,c),'stage');
now=$.ix(MO,c);
b=$.ix(BY,c);
w=$.ix(MW,c);
if($.t($.lt(s,2))){if($.t(now)){$.m_append(new$,[c,null,'fade',$.D([['loads',$.b_int($.ix(T,c))]])]);
}
continue;
}
if(($.t($.ge(s,4))&&$.t(b))){h=$.ix(hub,b);
hs=$.gk($.ix(ST,h),'stage');
m=issue(b,h);
want=($.t($.ge(s,7))?(''+'數@'+$.fmt(b,'')):($.t($.ge(s,6))?(''+'紙@'+$.fmt(b,'')):($.t(m)?(''+$.fmt(m,'')+'@'+$.fmt(b,'')):null)));
if(($.t(want)&&$.t($.ne(want,now)))){t=$.m_setdefault(w,['e',want],y);
if($.t($.ge($.sub(y,t),((!$.t(now)||!$.in('@',now)||$.t($.ne($.ix(now,0),$.ix(want,0))))?0:30)))){$.m_append(new$,[c,want,'edict',$.D([['by',b]])]);
continue;
}
}else if($.t(want)){$.m_pop(w,['e',want],null);
}

continue;
}
if(($.t(now)&&$.in('@',now)&&$.t($.ge(s,3))&&$.t($.ne(s,4))&&!$.t(b))){continue;
}
if(($.t(now)&&$.in('@',now))){if($.t($.ge(s,4))){continue;
}
m=$.ix(now,0);
if(($.in(m,MT)&&$.t($.ixt(ok,[c,$.m_index(MT,m)])))){$.m_append(new$,[c,m,'lost',$.D([['need','作保的國家或聯盟']])]);
continue;
}
now=null;
}
cs=$.D([]);
shr=$.b_Counter();
for(let $t132=$.it($.ix($.np.nonzero($.ge($.ix(f1,c),$.mul(0.02,$.ix(S1,c)))),0)),$t133=0;$t133<$t132.length;$t133++){j=$t132[$t133];if($.t($.ix(MO,j))){{const $t134=shr,$t135=$.ix($.ix(MO,j),0);$.set($t134,$t135,$.iadd($.ix($t134,$t135),$.div($.ixt(f1,[c,j]),$.ix(S1,c))));}
}
}
for(let $t136=$.it($.or($.or($.b_set((()=>{const $r=[];for(let $t138=$.it($.ix(GD,c)),$t139=0;$t139<$t138.length;$t139++){const x=$t138[$t139];if((x!=='金')){$r.push(x);}}return $r;})()),($.in(c,coast)?$.b_set(['貝']):$.b_set())),(()=>{const $r=$.b_set();for(let $t140=$.it($.m_items(shr)),$t141=0;$t141<$t140.length;$t141++){const $t142=$.u($t140[$t141]);const k_=$t142[0];const v=$t142[1];if($.t($.ge(v,0.05))){$r.add(k_);}}return $r;})())),$t137=0;$t137<$t136.length;$t137++){g=$t136[$t137];if($.in(g,E.GOODS)){$.set(cs,g,$.kw(E.appeal,[g,$.b_int($.mul(1000,$.ix(shr,g))),($.in(g,$.ix(GD,c))||((g==='貝')&&$.in(c,coast)))],$.D([['habit',h01('hb',$.ix(U,c),g)]])));
}else if(($.in(g,MT)&&$.t($.ge(s,3))&&$.t($.ixt(ok,[c,$.m_index(MT,g)])))){$.set(cs,g,$.kw(E.appeal,[g,$.b_int($.mul(1000,$.ix(shr,g)))],$.D([['value',$.b_int($.ixt(WO,[c,$.m_index(MT,g)]))]])));
}

}
if(($.t($.ge(s,3))&&$.t($.ix(TM,c)))){$.set(cs,$.ix(TM,c),$.kw(E.appeal,[$.ix(TM,c),$.b_int($.mul(1000,$.add($.ix(shr,$.ix(TM,c)),$.mul($.ixt(sh,[c,$.m_index(MT,$.ix(TM,c))]),0.5))))],$.D([['value',$.b_int($.ixt(WO,[c,$.m_index(MT,$.ix(TM,c))]))]])));
}
l=($.t($.eq($.ix($.ix(own,c),q),0))?$.ix(UL,$.ix(U,c)):(-1));
if(($.t($.ge(l,0))&&$.t($.ge($.sub(y,$.gk($.ix(LE,l),'y')),$.gk(E.P,'STANDARD'))))){g=$.ix(MO,$.ix(hub,(''+'l'+$.fmt(l,''))));
if(($.t(g)&&!$.in('@',g)&&($.in(g,E.GOODS)||($.t($.ge(s,3))&&$.t($.ixt(ok,[c,$.m_index(MT,g)])))))){$.set(cs,g,$.kw(E.appeal,[g,$.b_int($.mul(1000,$.ix(shr,g))),false,true],$.D([['value',($.in(g,MT)?$.b_int($.ixt(WO,[c,$.m_index(MT,g)])):null)]])));
}
}
b_=E.pick(cs,now);
if(($.t(b_)&&$.t($.ne(b_,now)))){t=$.m_setdefault(w,['m',b_],y);
LG_=($.in((''+'l'+$.fmt(l,'')),hub)?$.eq(b_,$.ix(MO,$.ix(hub,(''+'l'+$.fmt(l,''))))):false);
if(($.t($.ge($.sub(y,t),90))||!$.t(now))){$.m_append(new$,[c,b_,(($.in(now,MT)&&$.t($.ixt(made,[c,$.m_index(MT,now)])))?'mass':(!$.t(now)?'first':(($.t(LG_)&&$.t($.lt($.sub($.ix(cs,b_),$.gk(E.P,'EDICT')),$.add($.m_get(cs,now,0),$.gk(E.P,'MARGIN')))))?'edict':'taken'))),$.D([['share',$.b_int($.mul(1000,$.ix(shr,b_)))],['by',($.t($.ge(l,0))?(''+'l'+$.fmt(l,'')):null)],['metal',now]])]);
}
}
}
for(let $t143=$.it(new$),$t144=0;$t144<$t143.length;$t144++){const $t145=$.u($t143[$t144]);c=$t145[0];m=$t145[1];cz=$t145[2];rf=$t145[3];$.set(MO,c,m);
$.m_append($.ix(MLOG,c),[y,m,cz,(()=>{const $r=$.D();for(let $t146=$.it($.ix($.ix(E.CAUSES,cz),1)),$t147=0;$t147<$t146.length;$t147++){const k_=$t146[$t147];$r.set(k_,$.ix(rf,k_));}return $r;})()]);
$.set(MW,c,(()=>{const $r=$.D();for(let $t148=$.it($.m_items($.ix(MW,c))),$t149=0;$t149<$t148.length;$t149++){const $t150=$.u($t148[$t149]);const k_=$t150[0];const v=$t150[1];if(($.ix(k_,0)==='t')){$r.set(k_,v);}}return $r;})());
}
for(let $t151=$.it(MT),$t152=0;$t152<$t151.length;$t152++){i=$t152;m=$t151[$t152];for(let $t153=$.it($.ix(ORE,m)),$t154=0;$t154<$t153.length;$t154++){c=$t153[$t154];if((E.cost(m,$.ix(TE,c))!=null)){z=(((m==='鐵')&&!$.in('iron',$.ix(TE,c)))?40:$.fd($.mul($.ix(YIELD,m),best(MORE,$.ix(TE,c))),10));
{const $t155=S,$t156=[c,i];$.sett($t155,$t156,$.iadd($.ixt($t155,$t156),z));}
{const $t157=mined,$t158=i;$.set($t157,$t158,$.iadd($.ix($t157,$t158),z));}
}
}
z=$.fd($.mul($.nd(S,[$.S(null,null,null),i]),$.ix(WEAR,m)),1000);
{const $t159=S,$t160=[$.S(null,null,null),i];$.setnd($t159,$t160,$.isub($.nd($t159,$t160),z));}
{const $t161=worn,$t162=i;$.set($t161,$t162,$.iadd($.ix($t161,$t162),$.m_sum(z)));}
}
w0=$.np.where($.np.isnan(WO),0,WO);
{const $t165=$.u(fast.settle(f1,S1,thru,$.mul(val0,cheap),(()=>{const $r=[];for(let $t163=$.it(ST),$t164=0;$t164<$t163.length;$t164++){const s_=$t163[$t164];$r.push($.gk(s_,'stage'));}return $r;})(),S,w0,$.gk(E.P,'BUDGET')));S=$t165[0];net=$t165[1];}
mat=$.div($.mul($.mul($.m_sum($.mul($.mul($.div(f1,2),$.nd(val0,[null,$.S(null,null,null)])),other),1),0.3),1000000.0),pp);
if(!$.t(NOPULL)){hd=$.div(T,$.pow($.np.maximum($.div(pp,1000),1e-09),0.72));
for(let $t166=0,$t167=7;$t166<$t167;$t166++){fa=$t166;z=$.ix($.np.nonzero($.eq(fam,fa)),0);
md=$.np.median($.ix(hd,z));
for(let $t168=$.it(z),$t169=0;$t169<$t168.length;$t169++){c=$t168[$t169];$.set(G,c,E.grow($.ix(G,c),E.aim($.b_int($.div($.mul(1000,$.ix(hd,c)),$.max2(md,1e-09))),$.gk($.ix(ST,c),'stage'),$.in('rail',$.ix(TE,c)))));
}
a=$.div($.m_sum($.mul($.ix(p0,z),$.np.array((()=>{const $r=[];for(let $t170=$.it(z),$t171=0;$t171<$t170.length;$t171++){const c=$t170[$t171];$r.push($.ix(G,c));}return $r;})()))),$.m_sum($.ix(p0,z)));
for(let $t172=$.it(z),$t173=0;$t173<$t172.length;$t173++){c=$t172[$t173];$.set(G,c,Math.max(300,$.b_round($.div($.mul($.ix(G,c),1000),a))));
}
}
}
}
$.m_append($.gk(O,'gr'),$.b_list(G));
$.m_append($.gk(O,'mat'),mat);
$.m_append($.gk(O,'coin'),$.div($.div(net,30),pp));
$.m_append($.gk(O,'wo'),$.m_copy(WO));
$.m_append($.gk(O,'st'),(()=>{const $r=[];for(let $t174=$.it(ST),$t175=0;$t175<$t174.length;$t175++){const s=$t174[$t175];$r.push($.gk(s,'stage'));}return $r;})());
$.m_append($.gk(O,'grp'),$.m_copy(gn));
$.m_append($.gk(O,'T'),$.m_copy(T));
$.m_append($.gk(O,'hold'),$.m_copy(S));
}
return $.D([['G',G],['LOG',LOG],['MLOG',MLOG],['TLOG',TLOG],['LE',LE],['LM',LM],['O',O],['mined',mined],['worn',worn],['S',S]]);
},[],false);
ISS=$.D([]);
leagues=$.fn(function(y,q,f1,T,pp,TE,UL,UW,LE,ev,mem,FOUND,SG){let free,FF,allu,tu,B,pu,Tu,live,core,te,pw,sg,wait,L,out,stop,l,u,o,ck,nw,m,h,s,p_,w,size,rm,foe,c_,z,th,k,v,s2,a,b,war,prize,top,side,pa,l2,vs,pb,x,o_,r,go;let $t211,$t212,$t295;free=(()=>{const $r=[];for(let $t176=0,$t177=n;$t176<$t177;$t176++){const c=$t176;$r.push($.eq($.ix($.ix(own,c),q),0));}return $r;})();
FF=fast.pool2(f1,U,NU,free,free);
allu=fast.pool2(f1,U,NU,free,$.mul([1],n));
tu=$.np.maximum($.sub($.m_sum(allu,1),$.np.diag(allu)),1e-09);
B=$.div(FF,$.nd(tu,[$.S(null,null,null),null]));
$.np.fill_diagonal(B,0);
pu=(()=>{const $r=[];for(let $t178=0,$t179=NU;$t178<$t179;$t178++){const u=$t178;$r.push($.b_sum((()=>{const $r=[];for(let $t180=$.it($.ix(UC,u)),$t181=0;$t181<$t180.length;$t181++){const c=$t180[$t181];if($.t($.ix(free,c))){$r.push($.b_int($.ix(pp,c)));}}return $r;})()));}return $r;})();
Tu=(()=>{const $r=[];for(let $t182=0,$t183=NU;$t182<$t183;$t182++){const u=$t182;$r.push($.b_float($.b_sum((()=>{const $r=[];for(let $t184=$.it($.ix(UC,u)),$t185=0;$t185<$t184.length;$t185++){const c=$t184[$t185];if($.t($.ix(free,c))){$r.push($.ix(T,c));}}return $r;})())));}return $r;})();
live=(()=>{const $r=[];for(let $t186=0,$t187=NU;$t186<$t187;$t186++){const u=$t186;if($.t($.gt($.ix(pu,u),0))){$r.push(u);}}return $r;})();
core=(()=>{const $r=[];for(let $t188=0,$t189=NU;$t188<$t189;$t188++){const u=$t188;$r.push($.b_maxk((()=>{const $r=[];for(let $t190=$.it($.ix(UC,u)),$t191=0;$t191<$t190.length;$t191++){const c=$t190[$t191];if($.t($.ix(free,c))){$r.push(c);}}return $r;})(),((c)=>$.ix(T,c)),null));}return $r;})();
te=(()=>{const $r=[];for(let $t192=0,$t193=NU;$t192<$t193;$t192++){const u=$t192;$r.push((($.ix(core,u)!=null)?$.ix(TE,$.ix(core,u)):$.b_frozenset()));}return $r;})();
pw=(()=>{const $r=[];for(let $t194=0,$t195=NU;$t194<$t195;$t194++){const u=$t194;$r.push(E.strength($.b_int($.ix(pu,u)),$.ix(te,u)));}return $r;})();
sg=(()=>{const $r=[];for(let $t196=0,$t197=NU;$t196<$t197;$t196++){const u=$t196;let $t198;$r.push($.b_max(($.t($t198=(()=>{const $r=[];for(let $t199=$.it($.ix(UC,u)),$t200=0;$t200<$t199.length;$t200++){const c=$t199[$t200];if($.t($.ix(free,c))){$r.push($.ix(SG,c));}}return $r;})())?$t198:[0])));}return $r;})();
wait=$.fn(function(k,need){let t;t=$.m_setdefault(UW,k,y);
return $.ge($.sub(y,t),need);
},['k','need'],false);
L=(()=>{const $r=[];for(let $t201=0,$t202=$.b_len(LE);$t201<$t202;$t201++){const l=$t201;if(($.gk($.ix(LE,l),'end')==null)){$r.push(l);}}return $r;})();
out=$.fn(function(l,u,cause,ref){$.set(UL,u,(-1));
ev(l,y,cause,u,ref);
},['l','u','cause','ref'],false);
stop=$.fn(function(l,cause,ref){let u;for(let $t203=$.it(mem(l)),$t204=0;$t204<$t203.length;$t204++){u=$t203[$t204];$.set(UL,u,(-1));
}
$.set($.ix(LE,l),'end',[y,cause,ref]);
},['l','cause','ref'],false);
for(let $t205=$.it(L),$t206=0;$t206<$t205.length;$t206++){l=$t205[$t206];for(let $t207=$.it(mem(l)),$t208=0;$t208<$t207.length;$t208++){u=$t207[$t208];if($.t($.gt($.ix(pu,u),0))){continue;
}
o=($.t($t211=$.ix($.ix(own,$.gk($.ix(T0,u),'c')),q))?$t211:(()=>{for(let $t209=$.it($.ix(UC,u)),$t210=0;$t210<$t209.length;$t210++){const c=$t209[$t210];if($.t($.ix($.ix(own,c),q))){return $.ix($.ix(own,c),q);}}return 0;})());
ck=$.m_get(cap,o);
nw=((ck!=null)?($.t($t212=$.eq($.ix(U,ck),u))?!$.in(o,FOUND):$t212):false);
if($.t(nw)){$.m_add(FOUND,o);
}
out(l,u,($.t(nw)?'found':'state'),$.D([['realm',o]]));
}
for(let $t213=$.it($.m_items(cap)),$t214=0;$t214<$t213.length;$t214++){const $t215=$.u($t213[$t214]);o=$t215[0];ck=$t215[1];if((!$.in(o,FOUND)&&$.t($.eq($.ix($.ix(own,ck),q),o))&&$.t($.eq($.ix(UL,$.ix(U,ck)),l)))){$.m_add(FOUND,o);
ev(l,y,'found',$.ix(U,ck),$.D([['realm',o]]));
}
}
m=mem(l);
if(($.b_len(m)<2)){stop(l,'empty',$.D([]));
continue;
}
if((!$.in($.gk($.ix(LE,l),'u'),m)||$.t($.gt($.b_max((()=>{const $r=[];for(let $t216=$.it(m),$t217=0;$t217<$t216.length;$t217++){const u=$t216[$t217];$r.push($.ix(Tu,u));}return $r;})()),$.mul(1.6,$.ix(Tu,$.gk($.ix(LE,l),'u'))))))){$.set($.ix(LE,l),'u',$.b_maxk(m,((u)=>$.ix(Tu,u))));
$.m_append($.gk($.ix(LE,l),'mv'),[y,$.gk($.ix(LE,l),'u')]);
}
}
for(let $t218=$.it($.m_items(cap)),$t219=0;$t219<$t218.length;$t219++){const $t220=$.u($t218[$t219]);o=$t220[0];ck=$t220[1];if($.t($.eq($.ix($.ix(own,ck),q),o))){$.m_add(FOUND,o);
}
}
for(let $t221=$.it(L),$t222=0;$t222<$t221.length;$t222++){l=$t221[$t222];if($.t($.gk($.ix(LE,l),'end'))){continue;
}
m=mem(l);
if($.t(E.feud($.sub(y,$.gk($.ix(LE,l),'y')),$.b_len(m),$.b_len((()=>{const $r=$.b_set();for(let $t223=$.it(m),$t224=0;$t224<$t223.length;$t224++){const u=$t223[$t224];$r.add($.ix(F,$.gk($.ix(T0,u),'c0')));}return $r;})()),h01('fd',l,y)))){stop(l,'feud',$.D([['members',$.b_len(m)]]));
}
}
for(let $t225=$.it(L),$t226=0;$t226<$t225.length;$t226++){l=$t225[$t226];if($.t($.gk($.ix(LE,l),'end'))){continue;
}
m=mem(l);
h=$.gk($.ix(LE,l),'u');
for(let $t227=$.it(m),$t228=0;$t228<$t227.length;$t228++){u=$t227[$t228];if($.t($.eq(u,h))){continue;
}
s=$.b_int($.div($.mul(1000,$.b_sum((()=>{const $r=[];for(let $t229=$.it(m),$t230=0;$t230<$t229.length;$t230++){const v=$t229[$t230];$r.push($.ixt(FF,[u,v]));}return $r;})())),$.ix(tu,u)));
p_=$.fd($.mul(1000,$.b_sum((()=>{const $r=[];for(let $t231=$.it(m),$t232=0;$t232<$t231.length;$t232++){const v=$t231[$t232];if(($.t($.ne(v,u))&&($.m_get($.gk($.ix(LE,l),'how'),v)!=='war'))){$r.push($.ix(pw,v));}}return $r;})())),$.max2(1,$.ix(pw,u)));
if($.t(E.stays($.m_get($.gk($.ix(LE,l),'how'),u,'trade'),s,p_))){$.m_pop(UW,['out',u],null);
}else if($.t(wait(['out',u],90))){$.m_pop(UW,['out',u]);
w=($.m_get($.gk($.ix(LE,l),'how'),u)==='war');
out(l,u,($.t(w)?'revolt':'drift'),($.t(w)?$.D([['power',p_]]):$.D([['share',s]])));
}

}
if(($.b_len(mem(l))<2)){stop(l,'empty',$.D([]));
}
}
L=(()=>{const $r=[];for(let $t233=0,$t234=$.b_len(LE);$t233<$t234;$t233++){const l=$t233;if(($.gk($.ix(LE,l),'end')==null)){$r.push(l);}}return $r;})();
size=((l)=>$.b_len(mem(l)));
rm=((u)=>E.room($.in('bronze',$.ix(te,u)),$.in('iron',$.ix(te,u)),(()=>{for(let $t235=$.it($.ix(UC,u)),$t236=0;$t236<$t235.length;$t236++){const c=$t235[$t236];if($.t(used(2,c,y)))return true;}return false;})()));
foe=((u)=>{let $t237;return $.b_max(($.t($t237=(()=>{const $r=[];for(let $t238=$.it((()=>{const $r=$.b_set();for(let $t240=$.it($.ix(UC,u)),$t241=0;$t241<$t240.length;$t241++){const c=$t240[$t241];if($.t($.ix(free,c))){for(let $t242=$.it($.ix(adjc,c)),$t243=0;$t243<$t242.length;$t243++){const j=$t242[$t243];if($.t($.ix($.ix(own,j),q))){$r.add($.ix($.ix(own,j),q));}}}}return $r;})()),$t239=0;$t239<$t238.length;$t239++){const o=$t238[$t239];$r.push($.b_sum((()=>{const $r=[];for(let $t244=0,$t245=n;$t244<$t245;$t244++){const c=$t244;if($.t($.eq($.ix($.ix(own,c),q),o))){$r.push($.ix(pp,c));}}return $r;})()));}return $r;})())?$t237:[0]))});
for(let $t246=$.it($.b_sorted(live,((u)=>$.neg($.ix(Tu,u))),false)),$t247=0;$t247<$t246.length;$t247++){u=$t246[$t247];if(($.t($.ge($.ix(UL,u),0))||$.t($.lt($.ix(sg,u),1)))){continue;
}
c_=(()=>{const $r=[];for(let $t248=$.it((()=>{const $r=$.b_set();for(let $t250=$.it($.ix(NB,u)),$t251=0;$t251<$t250.length;$t251++){const v=$t250[$t251];if($.t($.ge($.ix(UL,v),0))){$r.add($.ix(UL,v));}}return $r;})()),$t249=0;$t249<$t248.length;$t249++){const l=$t248[$t249];$r.push([$.div($.b_sum((()=>{const $r=[];for(let $t252=$.it(mem(l)),$t253=0;$t253<$t252.length;$t253++){const v=$t252[$t253];$r.push($.ixt(FF,[u,v]));}return $r;})()),$.ix(tu,u)),l]);}return $r;})();
c_=(()=>{const $r=[];for(let $t254=$.it(c_),$t255=0;$t255<$t254.length;$t255++){const x=$t254[$t255];if($.t($.lt(size($.ix(x,1)),rm($.gk($.ix(LE,$.ix(x,1)),'u'))))){$r.push(x);}}return $r;})();
if($.t(c_)){{const $t256=$.u($.b_max(c_));s=$t256[0];l=$t256[1];}
s=$.b_int($.mul(1000,s));
if($.t($.ge(s,$.gk(E.P,'GUARD')))){z=foe(u);
th=$.ge(z,$.mul(3,$.ix(pu,u)));
k=E.binds(s,th);
if(($.t(k)&&$.t(wait(['in',u,l],((k==='trade')?90:30))))){$.m_pop(UW,['in',u,l]);
$.set(UL,u,l);
$.set($.gk($.ix(LE,l),'how'),u,k);
ev(l,y,k,u,((k==='trade')?$.dm($.dm($.D([['share',s]]),$.D([['with',$.gk($.ix(LE,l),'u')]]))):$.D([['share',s],['foe',$.b_int((()=>{for(let $t257=$.it($.ix(UC,u)),$t258=0;$t258<$t257.length;$t258++){const c=$t257[$t258];if($.t($.ix(free,c))){for(let $t259=$.it($.ix(adjc,c)),$t260=0;$t260<$t259.length;$t260++){const j=$t259[$t260];if(($.t($.ix($.ix(own,j),q))&&$.t($.eq($.b_sum((()=>{const $r=[];for(let $t261=0,$t262=n;$t261<$t262;$t261++){const x=$t261;if($.t($.eq($.ix($.ix(own,x),q),$.ix($.ix(own,j),q)))){$r.push($.ix(pp,x));}}return $r;})()),z)))){return $.ix($.ix(own,j),q);}}}}return $.stop();})())]])));
continue;
}
}else {$.m_pop(UW,['in',u,l],null);
}
}
v=$.b_maxk((()=>{const $r=[];for(let $t263=$.it($.ix(NB,u)),$t264=0;$t264<$t263.length;$t264++){const v=$t263[$t264];if(($.t($.lt($.ix(UL,v),0))&&$.t($.gt($.ix(pu,v),0)))){$r.push(v);}}return $r;})(),((v)=>$.add($.ixt(B,[u,v]),$.ixt(B,[v,u]))),null);
if((v==null)){continue;
}
s=$.b_int($.mul(1000,$.max2($.ixt(B,[u,v]),$.ixt(B,[v,u]))));
s2=$.b_int($.mul(1000,$.min2($.ixt(B,[u,v]),$.ixt(B,[v,u]))));
if(($.t($.ge(s,$.gk(E.P,'BIND')))&&$.t($.ge(s2,$.fd($.gk(E.P,'BIND'),4)))&&$.t($.ge($.max2($.ix(sg,u),$.ix(sg,v)),2))&&$.t($.ge($.min2($.ix(sg,u),$.ix(sg,v)),1)))){if($.t(wait(['new',$.min2(u,v),$.max2(u,v)],$.add(90,lag(DL.v('eco.PACT'),'lg',$.min2(u,v),$.max2(u,v)))))){$.m_pop(UW,['new',$.min2(u,v),$.max2(u,v)]);
{const $t265=$.u(($.t($.ge($.ix(Tu,u),$.ix(Tu,v)))?[u,v]:[v,u]));a=$t265[0];b=$t265[1];}
l=$.b_len(LE);
$.m_append(LE,$.D([['u',a],['u0',a],['y',y],['end',null],['ev',[]],['mv',[]],['how',$.D([[a,'trade'],[b,'trade']])]]));
{const $t266=l;$.set(UL,a,$t266);$.set(UL,b,$t266);}
ev(l,y,'trade',a,$.dm($.dm($.D([['share',$.b_int($.mul(1000,$.ixt(B,[a,b])))]]),$.D([['with',b]]))));
ev(l,y,'trade',b,$.dm($.dm($.D([['share',$.b_int($.mul(1000,$.ixt(B,[b,a])))]]),$.D([['with',a]]))));
}
}else {$.m_pop(UW,['new',$.min2(u,v),$.max2(u,v)],null);
}
}
if($.t(NOWAR)){war=false;
}else {war=true;
}
prize=$.np.array((()=>{const $r=[];for(let $t267=0,$t268=NU;$t267<$t268;$t267++){const u=$t267;$r.push($.b_sum((()=>{const $r=[];for(let $t269=$.it(ORE),$t270=0;$t270<$t269.length;$t270++){const m=$t269[$t270];for(let $t271=$.it($.ix(ORE,m)),$t272=0;$t272<$t271.length;$t272++){const c=$t271[$t272];if(($.t($.eq($.ix(U,c),u))&&$.t($.ix(free,c)))){$r.push(1);}}}return $r;})()));}return $r;})());
top=($.t(live)?$.np.percentile((()=>{const $r=[];for(let $t273=$.it(live),$t274=0;$t274<$t273.length;$t274++){const u=$t273[$t274];$r.push($.ix(Tu,u));}return $r;})(),80):0);
if($.t(war)){for(let $t275=$.it($.b_sorted(live,((u)=>$.neg($.ix(pw,u))),false)),$t276=0;$t276<$t275.length;$t276++){u=$t275[$t276];l=$.ix(UL,u);
if((($.t($.ge(l,0))&&$.t($.ne($.gk($.ix(LE,l),'u'),u)))||!$.in('bronze',$.ix(te,u)))){continue;
}
side=($.t($.ge(l,0))?mem(l):[u]);
pa=$.b_sum((()=>{const $r=[];for(let $t277=$.it(side),$t278=0;$t278<$t277.length;$t278++){const v=$t277[$t278];$r.push($.ix(pw,v));}return $r;})());
if($.t($.ge($.b_len(side),rm(u)))){continue;
}
for(let $t279=$.it($.b_sorted($.sub((()=>{const $r=$.b_set();for(let $t281=$.it(side),$t282=0;$t282<$t281.length;$t282++){const x=$t281[$t282];for(let $t283=$.it($.ix(NB,x)),$t284=0;$t284<$t283.length;$t284++){const v=$t283[$t284];$r.add(v);}}return $r;})(),$.b_set(side)),null,false)),$t280=0;$t280<$t279.length;$t280++){v=$t279[$t280];if(($.t($.le($.ix(pu,v),0))||!($.t($.ix(prize,v))||$.t($.ge($.ix(Tu,v),top))))){continue;
}
l2=$.ix(UL,v);
if(($.t($.ge(l2,0))&&$.t($.ne($.gk($.ix(LE,l2),'u'),v)))){continue;
}
vs=($.t($.ge(l2,0))?mem(l2):[v]);
pb=$.b_sum((()=>{const $r=[];for(let $t285=$.it(vs),$t286=0;$t286<$t285.length;$t286++){const x=$t285[$t286];$r.push($.ix(pw,x));}return $r;})());
if(($.t($.gt(($.b_len(side)+$.b_len(vs)),rm(u)))||!$.t(E.beats(pa,pb)))){continue;
}
if($.t($.ge(h01('wr',u,v,$.fd(y,90)),70))){continue;
}
p_=$.fd($.mul(1000,pa),$.max2(1,pb));
if($.t($.lt(l,0))){l=$.b_len(LE);
$.m_append(LE,$.D([['u',u],['u0',u],['y',y],['end',null],['ev',[]],['mv',[]],['how',$.D([[u,'trade']])],['war',1]]));
$.set(UL,u,l);
}
if($.t($.ge(l2,0))){stop(l2,'war',$.D([['by',u],['power',p_]]));
}
for(let $t287=$.it(vs),$t288=0;$t288<$t287.length;$t288++){x=$t287[$t288];$.set(UL,x,l);
$.set($.gk($.ix(LE,l),'how'),x,'war');
ev(l,y,'war',x,$.D([['by',u],['power',p_]]));
}
break;
}
}
}
for(let $t289=0,$t290=$.b_len(LE);$t289<$t290;$t289++){l=$t289;if($.t($.gk($.ix(LE,l),'end'))){continue;
}
m=mem(l);
h=$.gk($.ix(LE,l),'u');
o_=$.b_sorted((()=>{const $r=[];for(let $t291=$.it(m),$t292=0;$t292<$t291.length;$t292++){const u=$t291[$t292];if($.t($.ne(u,h))){$r.push(u);}}return $r;})(),((u)=>$.neg($.ix(Tu,u))),false);
if(($.t(o_)&&$.t(E.rivals($.b_len(m),$.b_int($.ix(Tu,$.ix(o_,0))),$.b_int($.ix(Tu,h)))))){r=$.ix(o_,0);
if($.t(wait(['rv',l],$.add(90,lag(DL.v('eco.TWO'),'rv',l,h))))){$.m_pop(UW,['rv',l]);
go=(()=>{const $r=[];for(let $t293=$.it(m),$t294=0;$t294<$t293.length;$t294++){const u=$t293[$t294];if(($.t($.ne(u,h))&&($.t($.eq(u,r))||$.t($.gt($.add($.ixt(B,[u,r]),$.ixt(B,[r,u])),$.add($.ixt(B,[u,h]),$.ixt(B,[h,u]))))))){$r.push(u);}}return $r;})();
if(((2<=($t295=$.b_len(go)))&&($t295<=($.b_len(m)-2)))){k=$.b_len(LE);
$.m_append(LE,$.D([['u',r],['u0',r],['y',y],['end',null],['ev',[]],['mv',[]],['how',(()=>{const $r=$.D();for(let $t296=$.it(go),$t297=0;$t297<$t296.length;$t297++){const u=$t296[$t297];$r.set(u,$.m_get($.gk($.ix(LE,l),'how'),u,'trade'));}return $r;})()],['pa',l]]));
for(let $t298=$.it(go),$t299=0;$t299<$t298.length;$t299++){u=$t298[$t299];$.set(UL,u,k);
ev(k,y,'split',u,$.D([['from',l]]));
}
}
}
}else {$.m_pop(UW,['rv',l],null);
}
}
for(let $t300=$.it((()=>{const $r=[];for(let $t302=0,$t303=$.b_len(LE);$t302<$t303;$t302++){const l=$t302;if(($.gk($.ix(LE,l),'end')==null)){$r.push(l);}}return $r;})()),$t301=0;$t301<$t300.length;$t301++){l=$t300[$t301];if($.t($.gk($.ix(LE,l),'end'))){continue;
}
m=mem(l);
w=$.b_Counter();
for(let $t304=$.it(m),$t305=0;$t305<$t304.length;$t305++){u=$t304[$t305];for(let $t306=$.it($.ix(NB,u)),$t307=0;$t307<$t306.length;$t307++){v=$t306[$t307];if(($.t($.ge($.ix(UL,v),0))&&$.t($.ne($.ix(UL,v),l)))){{const $t308=w,$t309=$.ix(UL,v);$.set($t308,$t309,$.iadd($.ix($t308,$t309),0));}
}
}
}
for(let $t310=$.it(w),$t311=0;$t311<$t310.length;$t311++){k=$t310[$t311];$.set(w,k,$.div($.b_sum((()=>{const $r=[];for(let $t312=$.it(m),$t313=0;$t313<$t312.length;$t313++){const u=$t312[$t313];for(let $t314=$.it(mem(k)),$t315=0;$t315<$t314.length;$t315++){const v=$t314[$t315];$r.push($.ixt(FF,[u,v]));}}return $r;})()),$.b_sum((()=>{const $r=[];for(let $t316=$.it(m),$t317=0;$t317<$t316.length;$t317++){const u=$t316[$t317];$r.push($.ix(tu,u));}return $r;})())));
}
if(!$.t(w)){continue;
}
k=$.b_maxk($.b_sorted(w,null,false),((k)=>$.ix(w,k)));
s=$.b_int($.mul(1000,$.ix(w,k)));
if(($.t($.ge(s,$.gk(E.P,'BIND')))&&$.t($.ge($.b_sum((()=>{const $r=[];for(let $t318=$.it(mem(k)),$t319=0;$t319<$t318.length;$t319++){const u=$t318[$t319];$r.push($.ix(Tu,u));}return $r;})()),$.b_sum((()=>{const $r=[];for(let $t320=$.it(m),$t321=0;$t321<$t320.length;$t321++){const u=$t320[$t321];$r.push($.ix(Tu,u));}return $r;})())))&&$.t($.le($.add($.b_len(m),size(k)),rm($.gk($.ix(LE,k),'u')))))){if($.t(wait(['mg',l,k],90))){stop(l,'merge',$.dm($.dm($.D([['share',s]]),$.D([['with',k]]))));
for(let $t322=$.it(m),$t323=0;$t323<$t322.length;$t323++){u=$t322[$t323];$.set(UL,u,k);
$.set($.gk($.ix(LE,k),'how'),u,$.m_get($.gk($.ix(LE,l),'how'),u,'trade'));
ev(k,y,'merge',u,$.dm($.dm($.D([['share',s]]),$.D([['with',l]]))));
}
}
}else {$.m_pop(UW,['mg',l,k],null);
}
}
},['y','q','f1','T','pp','TE','UL','UW','LE','ev','mem','FOUND','SG'],false);
ch=$.fn(function(v,k,b=35){return ($.t(v)?String.fromCharCode($.add(b,$.b_int($.b_round(k)))):String.fromCharCode(b));
},['v','k','b'],false);
save=$.fn(function(R){let O,REF,RI,ck,ref,L2,g2,g3,wo,wk,i,m,a,lo,k,o,r,x,z,q,v,sv,pp,row,J;O=$.gk(R,'O');
REF=[];
RI=$.D([]);
ck=$.b_list(E.CAUSES);
ref=$.fn(function(d){let k;d=(()=>{const $r=$.D();for(let $t324=$.it($.m_items(d)),$t325=0;$t325<$t324.length;$t325++){const $t326=$.u($t324[$t325]);const k_=$t326[0];const v=$t326[1];$r.set(k_,((k_==='loads'||k_==='power')?g2(v):((k_==='share')?$.mul($.fd(v,10),10):v)));}return $r;})();
k=$.dumps(d,true);
if(!$.in(k,RI)){$.set(RI,k,$.b_len(REF));
$.m_append(REF,d);
}
return $.ix(RI,k);
},['d'],false);
L2=$.np.log2_;
g2=((v)=>$.b_int($.b_float($.pct('%.2g',v))));
g3=((v)=>$.b_int($.b_float($.pct('%.3g',v))));
wo=[];
wk=[];
for(let $t327=$.it(MT),$t328=0;$t328<$t327.length;$t328++){i=$t328;m=$t327[$t328];a=$.np.array((()=>{const $r=[];for(let $t329=0,$t330=NQ;$t329<$t330;$t329++){const q=$t329;$r.push($.nd($.ix($.gk(O,'wo'),q),[$.S(null,null,null),i]));}return $r;})()).T;
if((m==='金'||m==='銀'||m==='銅'||m==='鐵')){lo=$.b_float($.np.nanmin(a));
k=$.b_int($.div(86,L2(($.b_float($.np.nanmax(a))/lo))));
$.m_append(wk,[g3(lo),k]);
$.m_append(wo,(()=>{const $r=[];for(let $t331=$.it(a),$t332=0;$t332<$t331.length;$t332++){const r=$t331[$t332];$r.push($.m_join('',(()=>{const $r=[];for(let $t333=$.it(r),$t334=0;$t334<$t333.length;$t334++){const v=$t333[$t334];$r.push(String.fromCharCode(($.t($.np.isnan(v))?35:(36+$.b_round($.mul(k,L2($.max2(1,$.div(v,g3(lo))))))))));}return $r;})()));}return $r;})());
}else {$.m_append(wk,null);
o=[];
for(let $t335=$.it(a),$t336=0;$t336<$t335.length;$t336++){r=$t335[$t336];x=[];
z=null;
for(let $t337=$.it(r),$t338=0;$t338<$t337.length;$t338++){q=$t338;v=$t337[$t338];v=($.t($.np.isnan(v))?null:g3(v));
if((!$.t(x)||$.ne((v==null),(z==null))||((v!=null)&&$.t($.gt($.b_abs($.sub(v,z)),$.mul(0.1,z)))))){x=$.iadd(x,[q,((v==null)?(-1):v)]);
z=v;
}
}
$.m_append(o,x);
}
$.m_append(wo,o);
}
}
sv=(()=>{const $r=[];for(let $t339=0,$t340=NQ;$t339<$t340;$t339++){const q=$t339;$r.push($.mul($.np.nan_to_num($.ix($.gk(O,'wo'),q)),$.ix($.gk(O,'hold'),q)));}return $r;})();
pp=(()=>{const $r=[];for(let $t341=0,$t342=NQ;$t341<$t342;$t341++){const q=$t341;$r.push($.np.array((()=>{const $r=[];for(let $t343=0,$t344=n;$t343<$t344;$t343++){const c=$t343;let $t345;$r.push($.mul($.div($.mul($.mul(($.t($t345=$.gk($.ix(P,c),'p'))?$t345:60),$.ix($.ix($.gk(C,'pi'),$.ix(F,c)),q)),$.ix($.ix($.gk(O,'gr'),q),c)),1000),FL.DZ(c,$.ix(Y,q))));}return $r;})()));}return $r;})();
row=((f)=>(()=>{const $r=[];for(let $t346=0,$t347=n;$t346<$t347;$t346++){const c=$t346;$r.push($.m_join('',(()=>{const $r=[];for(let $t348=0,$t349=NQ;$t348<$t349;$t348++){const q=$t348;$r.push(String.fromCharCode(f(q,c)));}return $r;})()));}return $r;})());
J=$.D([['gr',row(((q,c)=>(60+$.b_round($.mul(24,L2($.div($.ix($.ix($.gk(O,'gr'),q),c),1000)))))))],['t',row(((q,c)=>(35+$.b_round($.mul(2.2,L2($.add(1,$.ix($.ix($.gk(O,'T'),q),c))))))))],['gn',row(((q,c)=>$.add(35,Math.min(80,$.b_int($.ix($.ix($.gk(O,'grp'),q),c))))))],['mat',row(((q,c)=>(35+$.b_round($.mul(4,L2($.add(1,$.div($.ix($.ix($.gk(O,'mat'),q),c),1000.0))))))))],['coin',row(((q,c)=>$.add(80,$.mul(($.t($.ge($.ix($.ix($.gk(O,'coin'),q),c),0))?1:(-1)),Math.min(44,$.b_round($.mul(2,L2($.add(1,$.div($.b_abs($.ix($.ix($.gk(O,'coin'),q),c)),1000.0))))))))))],['sk',row(((q,c)=>$.add(35,Math.min(88,$.b_round($.mul(3,L2($.add(1,$.div($.div($.m_sum($.ix($.ix(sv,q),c)),$.ix($.ix(pp,q),c)),1000.0)))))))))],['sm',row(((q,c)=>(35+($.t($.gt($.m_sum($.ix($.ix(sv,q),c)),0))?($.b_int($.m_argmax($.ix($.ix(sv,q),c)))+1):0))))],['metal',(()=>{const $r=[];for(let $t350=$.it(MT),$t351=0;$t351<$t350.length;$t351++){const m=$t350[$t351];$r.push([m,$.gk($.ix(E.METALS,m),'made')]);}return $r;})()],['good',(()=>{const $r=$.D();for(let $t352=$.it($.m_items(E.GOODS)),$t353=0;$t353<$t352.length;$t353++){const $t354=$.u($t352[$t353]);const k=$t354[0];const v=$t354[1];$r.set(k,[$.gk(v,'n'),$.gk(v,'unit'),$.gk(v,'day')]);}return $r;})()],['mine',(()=>{const $r=[];for(let $t355=$.it(MT),$t356=0;$t356<$t355.length;$t356++){const m=$t355[$t356];$r.push($.ix(ORE,m));}return $r;})()],['wo',wo],['wk',wk],['stage',E.STAGES],['loads',E.LOADS],['cause',(()=>{const $r=[];for(let $t357=$.it($.m_items(E.CAUSES)),$t358=0;$t358<$t357.length;$t358++){const $t359=$.u($t357[$t358]);const k=$t359[0];const v=$t359[1];$r.push([k,$.ix(v,0),$.ix(v,2)]);}return $r;})()],['P',E.P],['st',(()=>{const $r=[];for(let $t360=$.it($.gk(R,'LOG')),$t361=0;$t361<$t360.length;$t361++){const l=$t360[$t361];$r.push((()=>{const $r=[];for(let $t362=$.it(l),$t363=0;$t363<$t362.length;$t363++){const e=$t362[$t363];$r.push([$.gk(e,'year'),$.gk(e,'to'),$.m_index(ck,$.gk(e,'cause')),ref($.gk(e,'ref')),$.gk(e,'since')]);}return $r;})());}return $r;})()],['mo',(()=>{const $r=[];for(let $t364=$.it($.gk(R,'MLOG')),$t365=0;$t365<$t364.length;$t365++){const l=$t364[$t365];$r.push((()=>{const $r=[];for(let $t366=$.it(l),$t367=0;$t367<$t366.length;$t367++){const $t368=$.u($t366[$t367]);const y=$t368[0];const m=$t368[1];const cz=$t368[2];const rf=$t368[3];$r.push([y,m,$.m_index(ck,cz),ref(rf)]);}return $r;})());}return $r;})()],['tm',(()=>{const $r=[];for(let $t369=$.it($.gk(R,'TLOG')),$t370=0;$t370<$t369.length;$t370++){const l=$t369[$t370];$r.push((()=>{const $r=[];for(let $t371=$.it(l),$t372=0;$t372<$t371.length;$t372++){const $t373=$.u($t371[$t372]);const y=$t373[0];const m=$t373[1];const cz=$t373[2];const rf=$t373[3];$r.push([y,m,$.m_index(ck,cz),ref(rf)]);}return $r;})());}return $r;})()],['u',U],['uk',(()=>{const $r=[];for(let $t374=$.it(T0),$t375=0;$t375<$t374.length;$t375++){const t=$t374[$t375];$r.push($.gk(t,'k'));}return $r;})()],['uc',(()=>{const $r=[];for(let $t376=$.it(T0),$t377=0;$t377<$t376.length;$t377++){const t=$t376[$t377];$r.push($.gk(t,'c'));}return $r;})()],['lm',(()=>{const $r=[];for(let $t378=$.it($.gk(R,'LM')),$t379=0;$t379<$t378.length;$t379++){const l=$t378[$t379];$r.push((()=>{const $r=[];for(let $t380=$.it(l),$t381=0;$t381<$t380.length;$t381++){const x=$t380[$t381];for(let $t382=$.it(x),$t383=0;$t383<$t382.length;$t383++){const v=$t382[$t383];$r.push(v);}}return $r;})());}return $r;})()],['lg',(()=>{const $r=[];for(let $t384=$.it($.gk(R,'LE')),$t385=0;$t385<$t384.length;$t385++){const l=$t384[$t385];$r.push($.dm($.dm($.D([['u',$.gk(l,'u0')],['y',$.gk(l,'y')],['end',($.t($.gk(l,'end'))?[$.ix($.gk(l,'end'),0),$.m_index(ck,$.ix($.gk(l,'end'),1)),ref($.ix($.gk(l,'end'),2))]:null)],['mv',$.gk(l,'mv')],['ev',(()=>{const $r=[];for(let $t386=$.it($.gk(l,'ev')),$t387=0;$t387<$t386.length;$t387++){const $t388=$.u($t386[$t387]);const y=$t388[0];const cz=$t388[1];const u=$t388[2];const rf=$t388[3];$r.push([y,$.m_index(ck,cz),u,ref(rf)]);}return $r;})()]]),($.t($.m_get(l,'war'))?$.D([['war',1]]):$.D([])),($.in('pa',l)?$.D([['pa',$.gk(l,'pa')]]):$.D([])))));}return $r;})()],['ref',REF]]);
$.set(J,'stat',stat(R));
x=$.dumps(J,false);
$.m_write($X.open($.add(P_,'econ.json'),'w'),x);
undefined;
},['R'],false);
stat=$.fn(function(R){let O,qa,Z,at,money,same,A,B,i,l,y0,y1,f,a,b,life,q0,hd,k,o;let $t444;O=$.gk(R,'O');
qa=((y)=>$.b_max((()=>{const $r=[];for(let $t389=0,$t390=NQ;$t389<$t390;$t389++){const i=$t389;if($.t($.le($.ix(Y,i),y))){$r.push(i);}}return $r;})()));
Z=$.D([['by',$.dm($.b_Counter((()=>{const $r=[];for(let $t391=$.it($.gk(R,'LOG')),$t392=0;$t392<$t391.length;$t392++){const l=$t391[$t392];for(let $t393=$.it(l),$t394=0;$t394<$t393.length;$t394++){const e=$t393[$t394];$r.push($.gk(e,'cause'));}}return $r;})()))],['lg',$.dm($.b_Counter((()=>{const $r=[];for(let $t395=$.it($.gk(R,'LE')),$t396=0;$t396<$t395.length;$t396++){const l=$t395[$t396];for(let $t397=$.it($.gk(l,'ev')),$t398=0;$t398<$t397.length;$t398++){const e=$t397[$t398];$r.push($.ix(e,1));}}return $r;})()))],['end',$.dm($.b_Counter((()=>{const $r=[];for(let $t399=$.it($.gk(R,'LE')),$t400=0;$t400<$t399.length;$t400++){const l=$t399[$t400];$r.push(($.t($.gk(l,'end'))?$.ix($.gk(l,'end'),1):'now'));}return $r;})()))]]);
at=$.fn(function(a,y){let r,x;r=null;
for(let $t401=$.it(a),$t402=0;$t402<$t401.length;$t402++){x=$t401[$t402];if($.t($.le($.ix(x,0),y))){r=x;
}
}
return r;
},['a','y'],false);
$.set(Z,'stage',(()=>{const $r=$.D();for(let $t403=$.it([(-3000),(-2000),(-1000),(-140),500,1082,1800,2026]),$t404=0;$t404<$t403.length;$t404++){const y=$t403[$t404];$r.set(y,(()=>{const $r=[];for(let $t405=0,$t406=8;$t405<$t406;$t405++){const k=$t405;$r.push($.m_count($.ix($.gk(O,'st'),qa(y)),k));}return $r;})());}return $r;})());
money=$.fn(function(y){let k,l,m;let $t409;k=$.b_Counter();
for(let $t407=$.it($.gk(R,'MLOG')),$t408=0;$t408<$t407.length;$t408++){l=$t407[$t408];m=$.ix(($.t($t409=at(l,y))?$t409:[0,null]),1);
if($.t(m)){{const $t410=k,$t411=(!$.in('@',m)?m:$.add($.ix(m,0),'@'));$.set($t410,$t411,$.iadd($.ix($t410,$t411),1));}
}
}
return $.dm($.m_most_common(k));
},['y'],false);
$.set(Z,'money',(()=>{const $r=$.D();for(let $t412=$.it([(-2000),(-1000),(-140),500,1082,1800,2026]),$t413=0;$t413<$t412.length;$t413++){const y=$t412[$t413];$r.set(y,money(y));}return $r;})());
$.set(Z,'kinds',(()=>{const $r=$.D();for(let $t414=$.it([(-2000),(-1000),(-140),500,1082,1800,2026]),$t415=0;$t415<$t414.length;$t415++){const y=$t414[$t415];$r.set(y,$.b_len($.sub((()=>{const $r=$.b_set();for(let $t416=$.it($.gk(R,'MLOG')),$t417=0;$t417<$t416.length;$t417++){const l=$t416[$t417];let $t418;$r.add($.ix(($.t($t418=at(l,y))?$t418:[0,null]),1));}return $r;})(),$.b_set([null]))));}return $r;})());
$.set(Z,'tm',(()=>{const $r=$.D();for(let $t419=$.it([(-2000),(-1000),(-140),500,1082,1800,2026]),$t420=0;$t420<$t419.length;$t420++){const y=$t419[$t420];$r.set(y,$.dm($.m_most_common($.b_Counter((()=>{const $r=[];for(let $t421=$.it($.gk(R,'TLOG')),$t422=0;$t422<$t421.length;$t422++){let $t423;const l=$t421[$t422];if($.t($.ix(($.t($t423=at(l,y))?$t423:[0,null]),1))){let $t424;$r.push($.ix(($.t($t424=at(l,y))?$t424:[0,null]),1));}}return $r;})()))));}return $r;})());
same=((y,cs)=>((k)=>($.t(k)?$.div($.b_max($.m_values(k)),$.b_sum($.m_values(k))):0))($.b_Counter((()=>{const $r=[];for(let $t425=$.it((()=>{const $r=[];for(let $t427=$.it(cs),$t428=0;$t428<$t427.length;$t428++){const c=$t427[$t428];let $t429;$r.push($.ix(($.t($t429=at($.ix($.gk(R,'MLOG'),c),y))?$t429:[0,null]),1));}return $r;})()),$t426=0;$t426<$t425.length;$t426++){const m=$t425[$t426];if($.t(m)){$r.push(m);}}return $r;})())));
A=[];
B=[];
for(let $t430=$.it($.gk(R,'LE')),$t431=0;$t431<$t430.length;$t431++){i=$t431;l=$t430[$t431];y0=$.gk(l,'y');
y1=$.add(y0,150);
if((($.t($.gk(l,'end'))&&$.t($.lt($.ix($.gk(l,'end'),0),y1)))||$.t($.gt(y0,1500)))){continue;
}
f=((y)=>(()=>{const $r=[];for(let $t432=0,$t433=n;$t432<$t433;$t432++){let $t434;const c=$t432;if($.t($.eq($.ix(($.t($t434=at($.ix($.gk(R,'LM'),c),y))?$t434:[0,(-1)]),1),i))){$r.push(c);}}return $r;})());
{const $t435=f(y0),$t436=f(y1);a=$t435;b=$t436;}
if((($.b_len(a)>2)&&($.b_len(b)>2)&&$.t($.gt($.b_sum((()=>{const $r=[];for(let $t437=$.it(a),$t438=0;$t438<$t437.length;$t438++){const c=$t437[$t438];let $t439;$r.push($.t($.ix(($.t($t439=at($.ix($.gk(R,'MLOG'),c),y0))?$t439:[0,null]),1)));}return $r;})()),2)))){$.m_append(A,same(y0,a));
$.m_append(B,same(y1,b));
}
}
$.set(Z,'same',[$.b_round($.div($.mul(100,$.b_sum(A)),Math.max(1,$.b_len(A)))),$.b_round($.div($.mul(100,$.b_sum(B)),Math.max(1,$.b_len(B)))),$.b_len(A)]);
life=$.b_sorted((()=>{const $r=[];for(let $t440=$.it($.gk(R,'LE')),$t441=0;$t441<$t440.length;$t441++){const l=$t440[$t441];$r.push($.sub(($.t($.gk(l,'end'))?$.ix($.gk(l,'end'),0):3000),$.gk(l,'y')));}return $r;})(),null,false);
$.set(Z,'life',($.t(life)?(()=>{const $r=[];for(let $t442=$.it([1,5,9]),$t443=0;$t443<$t442.length;$t443++){const k=$t442[$t443];$r.push($.ix(life,$.fd($.mul($.b_len(life),k),10)));}return $r;})():[]));
$.set(Z,'first',$.b_min(($.t($t444=(()=>{const $r=[];for(let $t445=$.it($.gk(R,'LE')),$t446=0;$t446<$t445.length;$t446++){const l=$t445[$t446];$r.push($.gk(l,'y'));}return $r;})())?$t444:[0])));
q0=qa((-1000));
hd=$.np.array((()=>{const $r=[];for(let $t447=0,$t448=n;$t447<$t448;$t447++){const c=$t447;let $t449;$r.push($.div($.ix($.ix($.gk(O,'T'),q0),c),$.pow($.max2($.div($.mul($.mul(($.t($t449=$.gk($.ix(P,c),'p'))?$t449:60),$.ix($.ix($.gk(C,'pi'),$.ix(F,c)),q0)),$.ix($.ix($.gk(O,'gr'),q0),c)),1000000.0),1e-09),0.72)));}return $r;})());
k=$.fd(n,5);
o=$.np.argsort($.neg(hd),undefined,'stable');
$.set(Z,'fifth',(()=>{const $r=$.D();for(let $t450=$.it([(-1000),1082,2026]),$t451=0;$t451<$t450.length;$t451++){const y=$t450[$t451];$r.set(y,(()=>{const $r=[];for(let $t452=0,$t453=5;$t452<$t453;$t452++){const i=$t452;$r.push($.b_round($.b_float($.np.mean((()=>{const $r=[];for(let $t454=$.it($.sl(o,$.mul(i,k),$.mul((i+1),k),null)),$t455=0;$t455<$t454.length;$t455++){const c=$t454[$t455];$r.push($.ix($.ix($.gk(O,'gr'),qa(y)),c));}return $r;})()))));}return $r;})());}return $r;})());
$.set(Z,'mined',(()=>{const $r=[];for(let $t456=$.it($.gk(R,'mined')),$t457=0;$t457<$t456.length;$t457++){const x=$t456[$t457];$r.push($.b_int(x));}return $r;})());
$.set(Z,'worn',(()=>{const $r=[];for(let $t458=$.it($.gk(R,'worn')),$t459=0;$t459<$t458.length;$t459++){const x=$t458[$t459];$r.push($.b_int(x));}return $r;})());
$.set(Z,'left',(()=>{const $r=[];for(let $t460=$.it($.m_sum($.gk(R,'S'),0)),$t461=0;$t461<$t460.length;$t461++){const x=$t460[$t461];$r.push($.b_int(x));}return $r;})());
f=$.add(HERE_,'/econ_control.json');
if($.t($X.exists(f))){$.set(Z,'ctrl',$X.jload($X.open(f,'r')));
}
return Z;
},['R'],false);
if((($X.main==='econ'?'__main__':'econ')==='__main__')){R=run();
undefined;
Z=stat(R);
undefined;
k=($.t($X.env.get('NODZ'))?'nodz':($.t(NOWAR)?'nowar':($.t(NOPULL)?'nopull':($.t(NOLEAGUE)?'noleague':null))));
if($.t(k)){f=$.add(HERE_,'/econ_control.json');
J=($.t($X.exists(f))?$X.jload($X.open(f,'r')):$.D([]));
$.set(J,k,$.D([['lg',$.gk(Z,'lg')],['fifth',$.gk(Z,'fifth')],['same',$.gk(Z,'same')],['kinds',$.gk(Z,'kinds')],['stage',$.gk(Z,'stage')],['n',$.b_len($.gk(R,'LE'))]]));
$X.jdump($.json.loads($.dumps(J,false)),$X.open(f,'w'));
}else if(!$.t($X.env.get('DRY'))){save(R);
}

}
};
MODS['culture']=($X,$)=>{'use strict';let HERE_,han,scr,DL,TG,SR,Lv,LX,MU,LOST,SND,BORDER,KIN_,HANX,RCH,P_,D,H,P,n,Y,NQ,TH,THH,CONTACT,R,RULE,LEX,SHF,PY,memo,app,CON,TW,step,coin,FAMN,fam_of,own,c,o,v,j,cur,q,hz,F0,PROTO,adj,r,sea,t,BT,_LS,_l,_i,_t,used,reach,HY,REG,FUT,lin,hyde,PI,POPX,_e,EC,gro,dent,DZ,RUN,pop,CR,cw,PC_,crowds,ORG,BR,HC,HK,H0,isH,W,CH,sim_,hsim,sim,SNAP,SN,lang,L,B,died,LOAN,snapW,written,EVT,rev,RH,HN,WAVE,UE,DELAY,comps,LINK,dd,G_,a,rest,L2,_,i,g,CAP,Bset,allow,put,start,deg,far,XO,PLAN,x,DX,hstep,ST,STL,HS,sid,HLX,note,TWC,spoken,AD,adapt,kind,MX,MR_,MV,SRC,SUBS,RUL,GID,CTRL,famc,LLc,km,hh,lge,schl,come,grid,lead,mix_step,LEAVE,y,dt,N,NL,z,s,seen,fr,got,nx,nb,e,p,k,f,T,alive,rep,new$,best,bs,par,cnt,m,live,l,cs,todo,pr,w0,q0,src,w,own_,SF,SC,HJ,STD,std,HW,UNIT,RF,GAP,XS,unit_,school,refq,G,row,u,_q,_z,CF,MK_,REFM,RIM,refm,MVO,C,F_,enc,mask,X,b,J,say,hat,xs,nm;let $t428,$t429,$t461;
$X.exp('culture',{HERE_:[()=>HERE_,$v=>{HERE_=$v}],han:[()=>han,$v=>{han=$v}],scr:[()=>scr,$v=>{scr=$v}],DL:[()=>DL,$v=>{DL=$v}],TG:[()=>TG,$v=>{TG=$v}],SR:[()=>SR,$v=>{SR=$v}],Lv:[()=>Lv,$v=>{Lv=$v}],LX:[()=>LX,$v=>{LX=$v}],MU:[()=>MU,$v=>{MU=$v}],LOST:[()=>LOST,$v=>{LOST=$v}],SND:[()=>SND,$v=>{SND=$v}],BORDER:[()=>BORDER,$v=>{BORDER=$v}],KIN_:[()=>KIN_,$v=>{KIN_=$v}],HANX:[()=>HANX,$v=>{HANX=$v}],RCH:[()=>RCH,$v=>{RCH=$v}],P_:[()=>P_,$v=>{P_=$v}],D:[()=>D,$v=>{D=$v}],H:[()=>H,$v=>{H=$v}],P:[()=>P,$v=>{P=$v}],n:[()=>n,$v=>{n=$v}],Y:[()=>Y,$v=>{Y=$v}],NQ:[()=>NQ,$v=>{NQ=$v}],TH:[()=>TH,$v=>{TH=$v}],THH:[()=>THH,$v=>{THH=$v}],CONTACT:[()=>CONTACT,$v=>{CONTACT=$v}],R:[()=>R,$v=>{R=$v}],RULE:[()=>RULE,$v=>{RULE=$v}],LEX:[()=>LEX,$v=>{LEX=$v}],SHF:[()=>SHF,$v=>{SHF=$v}],PY:[()=>PY,$v=>{PY=$v}],memo:[()=>memo,$v=>{memo=$v}],app:[()=>app,$v=>{app=$v}],CON:[()=>CON,$v=>{CON=$v}],TW:[()=>TW,$v=>{TW=$v}],step:[()=>step,$v=>{step=$v}],coin:[()=>coin,$v=>{coin=$v}],FAMN:[()=>FAMN,$v=>{FAMN=$v}],fam_of:[()=>fam_of,$v=>{fam_of=$v}],own:[()=>own,$v=>{own=$v}],c:[()=>c,$v=>{c=$v}],o:[()=>o,$v=>{o=$v}],v:[()=>v,$v=>{v=$v}],j:[()=>j,$v=>{j=$v}],cur:[()=>cur,$v=>{cur=$v}],q:[()=>q,$v=>{q=$v}],hz:[()=>hz,$v=>{hz=$v}],F0:[()=>F0,$v=>{F0=$v}],PROTO:[()=>PROTO,$v=>{PROTO=$v}],adj:[()=>adj,$v=>{adj=$v}],r:[()=>r,$v=>{r=$v}],sea:[()=>sea,$v=>{sea=$v}],t:[()=>t,$v=>{t=$v}],BT:[()=>BT,$v=>{BT=$v}],_LS:[()=>_LS,$v=>{_LS=$v}],_l:[()=>_l,$v=>{_l=$v}],_i:[()=>_i,$v=>{_i=$v}],_t:[()=>_t,$v=>{_t=$v}],used:[()=>used,$v=>{used=$v}],reach:[()=>reach,$v=>{reach=$v}],HY:[()=>HY,$v=>{HY=$v}],REG:[()=>REG,$v=>{REG=$v}],FUT:[()=>FUT,$v=>{FUT=$v}],lin:[()=>lin,$v=>{lin=$v}],hyde:[()=>hyde,$v=>{hyde=$v}],PI:[()=>PI,$v=>{PI=$v}],POPX:[()=>POPX,$v=>{POPX=$v}],_e:[()=>_e,$v=>{_e=$v}],EC:[()=>EC,$v=>{EC=$v}],gro:[()=>gro,$v=>{gro=$v}],dent:[()=>dent,$v=>{dent=$v}],DZ:[()=>DZ,$v=>{DZ=$v}],RUN:[()=>RUN,$v=>{RUN=$v}],pop:[()=>pop,$v=>{pop=$v}],CR:[()=>CR,$v=>{CR=$v}],cw:[()=>cw,$v=>{cw=$v}],PC_:[()=>PC_,$v=>{PC_=$v}],crowds:[()=>crowds,$v=>{crowds=$v}],ORG:[()=>ORG,$v=>{ORG=$v}],BR:[()=>BR,$v=>{BR=$v}],HC:[()=>HC,$v=>{HC=$v}],HK:[()=>HK,$v=>{HK=$v}],H0:[()=>H0,$v=>{H0=$v}],isH:[()=>isH,$v=>{isH=$v}],W:[()=>W,$v=>{W=$v}],CH:[()=>CH,$v=>{CH=$v}],sim_:[()=>sim_,$v=>{sim_=$v}],hsim:[()=>hsim,$v=>{hsim=$v}],sim:[()=>sim,$v=>{sim=$v}],SNAP:[()=>SNAP,$v=>{SNAP=$v}],SN:[()=>SN,$v=>{SN=$v}],lang:[()=>lang,$v=>{lang=$v}],L:[()=>L,$v=>{L=$v}],B:[()=>B,$v=>{B=$v}],died:[()=>died,$v=>{died=$v}],LOAN:[()=>LOAN,$v=>{LOAN=$v}],snapW:[()=>snapW,$v=>{snapW=$v}],written:[()=>written,$v=>{written=$v}],EVT:[()=>EVT,$v=>{EVT=$v}],rev:[()=>rev,$v=>{rev=$v}],RH:[()=>RH,$v=>{RH=$v}],HN:[()=>HN,$v=>{HN=$v}],WAVE:[()=>WAVE,$v=>{WAVE=$v}],UE:[()=>UE,$v=>{UE=$v}],DELAY:[()=>DELAY,$v=>{DELAY=$v}],comps:[()=>comps,$v=>{comps=$v}],LINK:[()=>LINK,$v=>{LINK=$v}],dd:[()=>dd,$v=>{dd=$v}],G_:[()=>G_,$v=>{G_=$v}],a:[()=>a,$v=>{a=$v}],rest:[()=>rest,$v=>{rest=$v}],L2:[()=>L2,$v=>{L2=$v}],_:[()=>_,$v=>{_=$v}],i:[()=>i,$v=>{i=$v}],g:[()=>g,$v=>{g=$v}],CAP:[()=>CAP,$v=>{CAP=$v}],Bset:[()=>Bset,$v=>{Bset=$v}],allow:[()=>allow,$v=>{allow=$v}],put:[()=>put,$v=>{put=$v}],start:[()=>start,$v=>{start=$v}],deg:[()=>deg,$v=>{deg=$v}],far:[()=>far,$v=>{far=$v}],XO:[()=>XO,$v=>{XO=$v}],PLAN:[()=>PLAN,$v=>{PLAN=$v}],x:[()=>x,$v=>{x=$v}],DX:[()=>DX,$v=>{DX=$v}],hstep:[()=>hstep,$v=>{hstep=$v}],ST:[()=>ST,$v=>{ST=$v}],STL:[()=>STL,$v=>{STL=$v}],HS:[()=>HS,$v=>{HS=$v}],sid:[()=>sid,$v=>{sid=$v}],HLX:[()=>HLX,$v=>{HLX=$v}],note:[()=>note,$v=>{note=$v}],TWC:[()=>TWC,$v=>{TWC=$v}],spoken:[()=>spoken,$v=>{spoken=$v}],AD:[()=>AD,$v=>{AD=$v}],adapt:[()=>adapt,$v=>{adapt=$v}],kind:[()=>kind,$v=>{kind=$v}],MX:[()=>MX,$v=>{MX=$v}],MR_:[()=>MR_,$v=>{MR_=$v}],MV:[()=>MV,$v=>{MV=$v}],SRC:[()=>SRC,$v=>{SRC=$v}],SUBS:[()=>SUBS,$v=>{SUBS=$v}],RUL:[()=>RUL,$v=>{RUL=$v}],GID:[()=>GID,$v=>{GID=$v}],CTRL:[()=>CTRL,$v=>{CTRL=$v}],famc:[()=>famc,$v=>{famc=$v}],LLc:[()=>LLc,$v=>{LLc=$v}],km:[()=>km,$v=>{km=$v}],hh:[()=>hh,$v=>{hh=$v}],lge:[()=>lge,$v=>{lge=$v}],schl:[()=>schl,$v=>{schl=$v}],come:[()=>come,$v=>{come=$v}],grid:[()=>grid,$v=>{grid=$v}],lead:[()=>lead,$v=>{lead=$v}],mix_step:[()=>mix_step,$v=>{mix_step=$v}],LEAVE:[()=>LEAVE,$v=>{LEAVE=$v}],y:[()=>y,$v=>{y=$v}],dt:[()=>dt,$v=>{dt=$v}],N:[()=>N,$v=>{N=$v}],NL:[()=>NL,$v=>{NL=$v}],z:[()=>z,$v=>{z=$v}],s:[()=>s,$v=>{s=$v}],seen:[()=>seen,$v=>{seen=$v}],fr:[()=>fr,$v=>{fr=$v}],got:[()=>got,$v=>{got=$v}],nx:[()=>nx,$v=>{nx=$v}],nb:[()=>nb,$v=>{nb=$v}],e:[()=>e,$v=>{e=$v}],p:[()=>p,$v=>{p=$v}],k:[()=>k,$v=>{k=$v}],f:[()=>f,$v=>{f=$v}],T:[()=>T,$v=>{T=$v}],alive:[()=>alive,$v=>{alive=$v}],rep:[()=>rep,$v=>{rep=$v}],new$:[()=>new$,$v=>{new$=$v}],best:[()=>best,$v=>{best=$v}],bs:[()=>bs,$v=>{bs=$v}],par:[()=>par,$v=>{par=$v}],cnt:[()=>cnt,$v=>{cnt=$v}],m:[()=>m,$v=>{m=$v}],live:[()=>live,$v=>{live=$v}],l:[()=>l,$v=>{l=$v}],cs:[()=>cs,$v=>{cs=$v}],todo:[()=>todo,$v=>{todo=$v}],pr:[()=>pr,$v=>{pr=$v}],w0:[()=>w0,$v=>{w0=$v}],q0:[()=>q0,$v=>{q0=$v}],src:[()=>src,$v=>{src=$v}],w:[()=>w,$v=>{w=$v}],own_:[()=>own_,$v=>{own_=$v}],SF:[()=>SF,$v=>{SF=$v}],SC:[()=>SC,$v=>{SC=$v}],HJ:[()=>HJ,$v=>{HJ=$v}],STD:[()=>STD,$v=>{STD=$v}],std:[()=>std,$v=>{std=$v}],HW:[()=>HW,$v=>{HW=$v}],UNIT:[()=>UNIT,$v=>{UNIT=$v}],RF:[()=>RF,$v=>{RF=$v}],GAP:[()=>GAP,$v=>{GAP=$v}],XS:[()=>XS,$v=>{XS=$v}],unit_:[()=>unit_,$v=>{unit_=$v}],school:[()=>school,$v=>{school=$v}],refq:[()=>refq,$v=>{refq=$v}],G:[()=>G,$v=>{G=$v}],row:[()=>row,$v=>{row=$v}],u:[()=>u,$v=>{u=$v}],_q:[()=>_q,$v=>{_q=$v}],_z:[()=>_z,$v=>{_z=$v}],CF:[()=>CF,$v=>{CF=$v}],MK_:[()=>MK_,$v=>{MK_=$v}],REFM:[()=>REFM,$v=>{REFM=$v}],RIM:[()=>RIM,$v=>{RIM=$v}],refm:[()=>refm,$v=>{refm=$v}],MVO:[()=>MVO,$v=>{MVO=$v}],C:[()=>C,$v=>{C=$v}],F_:[()=>F_,$v=>{F_=$v}],enc:[()=>enc,$v=>{enc=$v}],mask:[()=>mask,$v=>{mask=$v}],X:[()=>X,$v=>{X=$v}],b:[()=>b,$v=>{b=$v}],J:[()=>J,$v=>{J=$v}],say:[()=>say,$v=>{say=$v}],hat:[()=>hat,$v=>{hat=$v}],xs:[()=>xs,$v=>{xs=$v}],nm:[()=>nm,$v=>{nm=$v}]});

HERE_=$X.dirname($X.abspath('/culture.py'));

han=$X.imp('han');scr=$X.imp('scr');
DL=$X.imp('dials_candidate');
TG=$X.imp('tongue_rules_candidate');
SR=$X.imp('script_rules_candidate');
DL.use('tongue',TG);
DL.use('script',SR);

Lv=$.sp.Levenshtein;
LX=DL.v('cul.LX');
MU=DL.v('cul.MU');
LOST=DL.v('cul.LOST');
SND=DL.v('cul.SND');
BORDER=DL.v('cul.BORDER');
KIN_=DL.v('cul.KIN');
HANX=DL.v('cul.HAN');
RCH=(()=>{const $r=[];for(let $t1=0,$t2=6;$t1<$t2;$t1++){const i=$t1;$r.push(DL.v(('cul.RCH.'+$.b_str(i))));}return $r;})();
P_=$X.env.get('PAGE','../page/');
D=$X.jload($X.open($.add(P_,'world.json'),'r'));
H=$X.jload($X.open($.add(P_,'history.json'),'r'));
P=$.gk(D,'P');
n=$.b_len(P);
Y=$.gk(H,'Y');
NQ=$.b_len(Y);
TH=DL.v('cul.TH');
THH=DL.v('cul.THH');
CONTACT=DL.v('cul.CONTACT');
R=$.random.Random($.b_int($X.env.get('SEED','41')));
RULE=[['p([aou])','h$1'],['k([ie])','s$1'],['t(i)','s$1'],['b([aeiou])','w$1'],['([aeiou])d([aeiou])','$1r$2'],['g([aeiou])','y$1'],['s([aou])','h$1'],['l','r'],['r([aeiou])','l$1'],['([aeiou])p([aeiou])','$1b$2'],['([aeiou])t([aeiou])','$1d$2'],['([aeiou])k([aeiou])','$1g$2'],['h',''],['([aeiou].*[^aeiou])[aeiou]$','$1'],['n$','ŋ'],['m$','n'],['[ptk]$',''],['a([ptkbdg])','o$1'],['e([^aeiou])','i$1'],['o([nmŋ])','u$1'],['a([^aeiou]i)','e$1'],['u([lrs])','i$1'],['w([ie])','b$1'],['y([ou])','s$1'],['^([aiueo])','h$1'],['[bdg]$','k'],['i$','e'],['([aeiou])h','$1'],['m([ie])','n$1'],['u$','o'],['e([^aiueo])','ai$1'],['([ptkmn])o','$1au'],['([ptkmnŋs])$','$1u'],['^s','is'],['^([mn])([aiueo])','$1w$2'],['ŋ([aiueo])','ŋg$1'],['^l','r'],['w','m'],['^r','d'],['y([aeiou])$','i$1'],['i([aou])$','e$1']];
LEX=[];
SHF=[];
PY=(()=>{const $r=[];for(let $t3=$.it(RULE),$t4=0;$t4<$t3.length;$t4++){const $t5=$.u($t3[$t4]);const a=$t5[0];const b=$t5[1];$r.push([$.re.compile(a),$.re.sub('\\$(\\d)','\\\\\\1',b)]);}return $r;})();
memo=$.D([]);
app=$.fn(function(w,r){let k,v,a,b;if($.t($.ge(r,100))){return w;
}
k=$.add(w,$.b_str(r));
v=$.m_get(memo,k);
if((v==null)){{const $t6=$.u($.ix(PY,r));a=$t6[0];b=$t6[1];}
v=$.m_sub(a,b,w,($.in($.ix($.ix(RULE,r),0),['l','h'])?0:1));
v=$.re.sub('([aiueo])\\1+','\\1',v);
if((($.b_len(v)<2)||!$.t($.re.search('[aiueo]',v))||($.b_len(v)>8))){v=w;
}
$.set(memo,k,v);
}
return v;
},['w','r'],false);
CON=['水','山','河','城','雨','人','田','日','火','雲','母','路'];
TW=[[3,'鐵'],[6,'紙'],[7,'火藥'],[9,'汽'],[11,'電'],[13,'網']];
step=$.fn(function(W_,r){let k,f;if($.t($.ge(r,100))){{const $t7=$.u($.ix(LEX,$.sub(r,100)));k=$t7[0];f=$t7[1];}
W_=$.sl(W_,null,null,null);
$.set(W_,k,f);
return W_;
}
return (()=>{const $r=[];for(let $t8=$.it(W_),$t9=0;$t9<$t8.length;$t9++){const w=$t8[$t9];$r.push(app(w,r));}return $r;})();
},['W_','r'],false);
coin=$.fn(function(k=2){let s;s=$.m_join('',(()=>{const $r=[];for(let $t10=0,$t11=k;$t10<$t11;$t10++){const _=$t10;$r.push($.add($.m_choice(R,'ptkbdgmnslrhwy'),$.m_choice(R,'aaiiuueo')));}return $r;})());
return $.add(s,($.t($.lt($.m_random(R),0.45))?$.m_choice(R,'nmtkslr'):''));
},['k'],false);
FAMN=['瀾語系','朔語系','椰語系','恆語系','沙語系','東嶼語系','高原語系'];
fam_of=$.D([[0,0],[1,0],[2,2],[3,1],[4,6],[5,4],[6,5]]);
own=[];
for(let $t12=0,$t13=n;$t12<$t13;$t12++){c=$t12;o=$.ix($.gk(H,'own'),c);
v=$.mul([0],NQ);
j=0;
cur=0;
for(let $t14=0,$t15=NQ;$t14<$t15;$t14++){q=$t14;while(($.t($.lt(j,$.b_len(o)))&&$.t($.le($.ix(o,j),q)))){cur=$.ix(o,$.add(j,1));
j=$.iadd(j,2);
}
$.set(v,q,cur);
}
$.m_append(own,v);
}
hz=$.b_set((()=>{const $r=[];for(let $t16=0,$t17=n;$t16<$t17;$t16++){const i=$t16;if((()=>{for(let $t18=20,$t19=60;$t18<$t19;$t18++){const q=$t18;if($.in($.ix($.ix(own,i),q),[14,18]))return true;}return false;})()){$r.push(i);}}return $r;})());
F0=(()=>{const $r=[];for(let $t20=0,$t21=n;$t20<$t21;$t20++){const i=$t20;$r.push(($.in(i,hz)?3:$.ix(fam_of,$.gk($.ix(P,i),'y'))));}return $r;})();
PROTO=(()=>{const $r=[];for(let $t22=$.it(FAMN),$t23=0;$t23<$t22.length;$t23++){const _=$t22[$t23];$r.push((()=>{const $r=[];for(let $t24=$.it(CON),$t25=0;$t25<$t24.length;$t25++){const _=$t24[$t25];$r.push(coin($.m_choice(R,[2,2,3])));}return $r;})());}return $r;})();
adj=$.b_defaultdict($.b_dict);
for(let $t26=$.it($.gk(D,'C')),$t27=0;$t27<$t26.length;$t27++){c=$t26[$t27];if(($.t($.ix(c,0))&&$.t($.ix(c,1)))){$.set($.ix(adj,$.sub($.ix(c,0),1)),$.sub($.ix(c,1),1),0.62);
$.set($.ix(adj,$.sub($.ix(c,1),1)),$.sub($.ix(c,0),1),0.62);
}
}
for(let $t28=$.it($.gk(H,'road')),$t29=0;$t29<$t28.length;$t29++){r=$t28[$t29];{const $t30=1.0;$.set($.ix(adj,$.ix(r,0)),$.ix(r,1),$t30);$.set($.ix(adj,$.ix(r,1)),$.ix(r,0),$t30);}
}
sea=[];
for(let $t31=$.it($.gk(D,'T')),$t32=0;$t32<$t31.length;$t32++){t=$t31[$t32];if($.t($.gk(t,'s'))){$.m_append(sea,[$.sub($.ix($.gk(t,'id'),0),1),$.sub($.ix($.gk(t,'id'),(-1)),1)]);
}
}
BT=$X.jload($X.open((()=>{for(let $t33=$.it([$.add(HERE_,'/base_tech.json'),$.add(HERE_,'/base_tech.json')]),$t34=0;$t34<$t33.length;$t34++){const p=$t33[$t34];if($.t($X.exists(p))){return p;}}return $.stop();})(),'r'));
_LS=(()=>{const $r=[];for(let $t35=0,$t36=17;$t35<$t36;$t35++){const _=$t35;$r.push((()=>{const $r=[];for(let $t37=0,$t38=n;$t37<$t38;$t37++){const _=$t37;$r.push([]);}return $r;})());}return $r;})();
for(let $t39=$.it($.gk(H,'loss')),$t40=0;$t40<$t39.length;$t40++){_l=$t39[$t40];for(let $t41=$.it($.b_range(0,$.b_len($.gk(_l,'c')),3)),$t42=0;$t42<$t41.length;$t42++){_i=$t41[$t42];for(let $t43=$.it($.gk(_l,'t')),$t44=0;$t44<$t43.length;$t44++){_t=$t43[$t44];$.m_append($.ix($.ix(_LS,_t),$.ix($.gk(_l,'c'),_i)),[$.ix($.gk(_l,'c'),(_i+1)),$.ix($.gk(_l,'c'),(_i+2))]);
}
}
}
used=$.fn(function(t,c,y){let a,b;if($.t($.lt(y,$.ix($.ix($.gk(H,'U'),t),c)))){return false;
}
for(let $t45=$.it($.ix($.ix(_LS,t),c)),$t46=0;$t46<$t45.length;$t46++){const $t47=$.u($t45[$t46]);a=$t47[0];b=$t47[1];if(($.t($.le(a,y))&&$.t($.lt(y,b)))){return false;
}
}
return true;
},['t','c','y'],false);
reach=$.fn(function(c,y){return ($.t(used(13,c,y))?$.ix(RCH,5):($.t(used(11,c,y))?$.ix(RCH,4):(($.t(used(10,c,y))||$.t(used(9,c,y)))?$.ix(RCH,3):($.t(used(6,c,y))?$.ix(RCH,2):($.t(used(3,c,y))?$.ix(RCH,1):$.ix(RCH,0))))));
},['c','y'],false);

HY=$.D([]);
for(let $t48=$.it($.csv.DictReader($X.open($.add(HERE_,'/hyde_pop.csv'),'r'),',')),$t49=0;$t49<$t48.length;$t49++){r=$t48[$t49];$.m_append($.m_setdefault(HY,$.gk(r,'region'),[]),[$.b_int($.gk(r,'year')),$.b_int($.gk(r,'population'))]);
}
REG=['China','Rest of Asia','Rest of Asia','India','Middle East','Rest of Asia','Rest of Asia'];
FUT=[[2016,1.0],[2026,1.0],[2100,0.945],[2200,0.818],[3000,0.818]];
lin=$.fn(function(T,y){let a,p,b,z;for(let $t50=$.it($.b_zip(T,$.sl(T,1,null,null))),$t51=0;$t51<$t50.length;$t51++){const $t52=$.u($t50[$t51]);const $t53=$.u($t52[0]);a=$t53[0];p=$t53[1];const $t54=$.u($t52[1]);b=$t54[0];z=$t54[1];if($.t($.le(y,b))){return Math.exp($.add($.log(p),$.div($.mul(($.log(z)-$.log(p)),$.sub($.max2(y,a),a)),$.sub(b,a))));
}
}
return $.ix($.ix(T,(-1)),1);
},['T','y'],false);
hyde=$.fn(function(r,y){return $.mul(lin($.ix(HY,r),$.min2(y,2016)),lin(FUT,$.max2(y,2016)));
},['r','y'],false);
PI=(()=>{const $r=[];for(let $t55=$.it(REG),$t56=0;$t56<$t55.length;$t56++){const r=$t55[$t56];$r.push((()=>{const $r=[];for(let $t57=$.it(Y),$t58=0;$t58<$t57.length;$t58++){const y=$t57[$t58];$r.push($.b_round($.div($.mul(1000,hyde(r,y)),hyde(r,1082))));}return $r;})());}return $r;})();
POPX=DL.v('cul.POPX');
_e=$.add(P_,'econ.json');
EC=(($.t($X.exists(_e))&&!$.t($X.env.get('NOECON')))?$X.jload($X.open(_e,'r')):null);
gro=$.fn(function(c,q){return ($.t(EC)?Math.pow(2,(($.ix($.ix($.gk(EC,'gr'),c),q).charCodeAt(0)-60)/24)):1.0);
},['c','q'],false);
dent=$X.imp('dent');
{const $t59=$.u(dent.load(P_));DZ=$t59[0];RUN=$t59[1];}
pop=$.fn(function(c,q){let $t60;return $.b_int($.mul($.mul($.mul($.mul(($.t($t60=$.gk($.ix(P,c),'p'))?$t60:60),$.ix($.ix(PI,$.ix(F0,c)),q)),gro(c,q)),DZ(c,$.ix(Y,q))),POPX));
},['c','q'],false);
CR=[];
cw=$.mul([1],n);
PC_=$.mul([1000],n);
crowds=$.fn(function(q){let y,lg,o,c,seen,fr,_,nx,a,j,e,w;y=$.ix(Y,q);
lg=((c)=>($.t(q)?$.ix(cur,c):$.sub((-1),$.ix(F0,c))));
o=[];
for(let $t61=0,$t62=n;$t61<$t62;$t61++){c=$t61;seen=$.D([[c,1.0]]);
fr=[c];
for(let $t63=0,$t64=4;$t63<$t64;$t63++){_=$t63;nx=[];
for(let $t65=$.it(fr),$t66=0;$t66<$t65.length;$t66++){a=$t65[$t66];for(let $t67=$.it($.m_items($.ix(adj,a))),$t68=0;$t68<$t67.length;$t68++){const $t69=$.u($t67[$t68]);j=$t69[0];e=$t69[1];w=$.mul($.mul($.mul($.ix(seen,a),e),reach(a,y)),0.5);
if(($.t($.eq(lg(j),lg(c)))&&$.t($.gt(w,0.02))&&$.t($.gt(w,$.m_get(seen,j,0))))){if(!$.in(j,seen)){$.m_append(nx,j);
}
$.set(seen,j,w);
}
}
}
fr=nx;
}
$.m_append(o,SR.crowd((()=>{const $r=[];for(let $t70=$.it($.b_sorted($.m_items(seen),null,false)),$t71=0;$t71<$t70.length;$t71++){const $t72=$.u($t70[$t71]);const j=$t72[0];const w=$t72[1];$r.push([pop(j,q),$.b_int($.mul(w,1000))]);}return $r;})()));
}
return o;
},['q'],false);
ORG=[];
BR=$.D([]);
HC=$.b_sorted($.b_set(($.m_join('',$.m_values($X.jload($X.open($.add(han.HERE,'/need.json'),'r'))))+'川嶺江邑儂太陽娘道')),null,false);
HK=han.build(HC);
H0=$.add(['H',0,(-1)],$.b_tuple(CON));
isH=((w)=>($.ix(w,0)==='H'));
W=(()=>{const $r=[];for(let $t73=0,$t74=n;$t73<$t74;$t73++){const c=$t73;$r.push(($.t($.eq($.ix(F0,c),0))?$.b_list(H0):$.sl($.ix(PROTO,$.ix(F0,c)),null,null,null)));}return $r;})();
CH=(()=>{const $r=[];for(let $t75=0,$t76=n;$t75<$t76;$t75++){const _=$t75;$r.push([]);}return $r;})();
sim_=$.D([]);
hsim=$.fn(function(a,b){let d;d=$.add($.add($.add($.mul($.m_count($.b_bin($.and($.xor($.ix(a,1),$.ix(b,1)),han.A_)),'1'),0.5),$.m_count($.b_bin($.shr($.xor($.ix(a,1),$.ix(b,1)),han.NA)),'1')),($.t($.ne($.ix(a,2),$.ix(b,2)))?5.5:0)),$.b_sum((()=>{const $r=[];for(let $t77=$.it($.b_zip($.sl(a,3,null,null),$.sl(b,3,null,null))),$t78=0;$t78<$t77.length;$t78++){const $t79=$.u($t77[$t78]);const x=$t79[0];const y=$t79[1];$r.push($.ne(x,y));}return $r;})()));
return $.max2(0.0,$.sub(1,$.div(d,16)));
},['a','b'],false);
sim=$.fn(function(a,b){let k,v;if($.t($.eq(a,b))){return 1.0;
}
if(($.t(isH(a))||$.t(isH(b)))){return (($.t(isH(a))&&$.t(isH(b)))?hsim(a,b):0.05);
}
k=($.t($.lt(a,b))?[a,b]:[b,a]);
v=$.m_get(sim_,k);
if((v==null)){{const $t80=$.div($.b_sum((()=>{const $r=[];for(let $t81=$.it($.b_zip(a,b)),$t82=0;$t82<$t81.length;$t82++){const $t83=$.u($t81[$t82]);const x=$t83[0];const y=$t83[1];$r.push($.sub(1,Lv.normalized_distance(x,y)));}return $r;})()),$.b_len(a));v=$t80;$.set(sim_,k,$t80);}
}
return v;
},['a','b'],false);
SNAP=$.D([]);
SN=[];
lang=[];
L=(()=>{const $r=[];for(let $t84=0,$t85=n;$t84<$t85;$t84++){const _=$t84;$r.push([]);}return $r;})();
B=(()=>{const $r=[];for(let $t86=0,$t87=n;$t86<$t87;$t86++){const _=$t86;$r.push([]);}return $r;})();
cur=$.mul([(-1)],n);
died=$.D([]);
LOAN=(()=>{const $r=$.D();for(let $t88=$.it(TW),$t89=0;$t89<$t88.length;$t89++){const $t90=$.u($t88[$t89]);const t=$t90[0];const _=$t90[1];$r.set(t,$.mul([null],n));}return $r;})();
snapW=[];
written=$.b_set();
EVT=[];
rev=[];
RH=$.random.Random((($.b_int($X.env.get('SEED','41'))*7)+3));
HN=(()=>{const $r=[];for(let $t91=0,$t92=n;$t91<$t92;$t91++){const c=$t91;if($.t($.eq($.ix(F0,c),0))){$r.push(c);}}return $r;})();
WAVE=[];
UE=$.D([]);
DELAY=$.D([]);
comps=$.fn(function(){let left,o,q,g,c,j;left=$.b_set(HN);
o=[];
while($.t(left)){q=[$.m_pop(left)];
g=$.b_set(q);
while($.t(q)){c=$.m_pop(q);
for(let $t93=$.it($.ix(adj,c)),$t94=0;$t94<$t93.length;$t94++){j=$t93[$t94];if($.in(j,left)){$.m_discard(left,j);
$.m_add(g,j);
$.m_append(q,j);
}
}
}
$.m_append(o,$.b_sorted(g,null,false));
}
return $.b_sorted(o,$.b_len,true);
},[],false);
LINK=$.b_defaultdict($.b_dict);
dd=((a,b)=>$.add($.pow($.sub($.ix($.gk($.ix(P,a),'x'),0),$.ix($.gk($.ix(P,b),'x'),0)),2),$.pow($.sub($.ix($.gk($.ix(P,a),'x'),1),$.ix($.gk($.ix(P,b),'x'),1)),2)));
G_=comps();
while(($.b_len(G_)>1)){a=$.m_pop(G_);
rest=(()=>{const $r=[];for(let $t95=$.it(G_),$t96=0;$t96<$t95.length;$t96++){const g=$t95[$t96];for(let $t97=$.it(g),$t98=0;$t98<$t97.length;$t98++){const c=$t97[$t98];$r.push(c);}}return $r;})();
L2=$.sl($.b_sorted((()=>{const $r=[];for(let $t99=$.it(a),$t100=0;$t100<$t99.length;$t100++){const i=$t99[$t100];for(let $t101=$.it(rest),$t102=0;$t102<$t101.length;$t102++){const j=$t101[$t102];$r.push([dd(i,j),i,j]);}}return $r;})(),null,false),null,3,null);
for(let $t103=$.it(L2),$t104=0;$t104<$t103.length;$t104++){const $t105=$.u($t103[$t104]);_=$t105[0];i=$t105[1];j=$t105[2];{const $t106=0.6;$.set($.ix(LINK,i),j,$t106);$.set($.ix(LINK,j),i,$t106);}
}
for(let $t107=$.it(G_),$t108=0;$t108<$t107.length;$t108++){g=$t107[$t108];if($.in($.ix($.ix(L2,0),2),g)){g=$.iadd(g,a);
break;
}
}
$.m_sort(G_,$.b_len,true);
}
CAP=$.D([['官',0.36],['晉',0.07],['吳',0.14],['湘',0.08],['贛',0.09],['客',0.08],['粵',0.14],['閩',0.09]]);
Bset=((st)=>$.and($.ix(st,1),$.inv(han.A_)));
allow=$.fn(function(st,w){let k,i;let $t111,$t112,$t116;{const $t109=$.gk(w,'k'),$t110=$.gk(w,'i');k=$t109;i=$t110;}
if((k==='r')){return (!$.t($.and($.shr($.ix(st,1),i),1))?($.t($t112=$.lt(i,han.NA))?$t112:($.t($t111=$.lt($.ix(st,2),0))?$t111:$.and($.shr($.ix(han.PROF,$.ix(st,2)),i),1))):false);
}
if((k==='x')){return ($.t($t116=$.lt($.ix(st,2),0))?(!$.t($.and(Bset(st),$.inv($.ix(han.PROF,i))))?$.lt($.b_sum((()=>{const $r=[];for(let $t113=$.it(W),$t114=0;$t114<$t113.length;$t114++){const z=$t113[$t114];let $t115;$r.push(($.t($t115=isH(z))?$.eq($.ix(z,2),i):$t115));}return $r;})()),$.mul($.ix(CAP,$.ix($.ix(han.VAR,i),0)),$.b_len(HN))):false):$t116);
}
return $.ne($.ix(st,$.add(3,$.ix($.ix(han.SYN,i),0))),$.ix($.ix(han.SYN,i),1));
},['st','w'],false);
put=$.fn(function(c,w,q){let st,k,i;st=$.ix(W,c);
{const $t117=$.gk(w,'k'),$t118=$.gk(w,'i');k=$t117;i=$t118;}
if((k==='r')){{const $t119=st,$t120=1;$.set($t119,$t120,$.ior($.ix($t119,$t120),$.shl(1,i)));}
}else if((k==='x')){$.set(st,2,i);
{const $t121=st,$t122=1;$.set($t121,$t122,$.ior($.ix($t121,$t122),han.A_));}
}else {$.set(st,$.add(3,$.ix($.ix(han.SYN,i),0)),$.ix($.ix(han.SYN,i),1));
}

},['c','w','q'],false);
start=$.fn(function(k,i,y,c,dur){let w;w=$.D([['k',k],['i',i],['y',y],['dur',dur],['fr',[c]],['n',$.b_len(WAVE)]]);
$.m_append(WAVE,w);
return w;
},['k','i','y','c','dur'],false);
deg=((c)=>$.b_sum((()=>{const $r=[];for(let $t123=$.it($.ix(adj,c)),$t124=0;$t124<$t123.length;$t124++){const j=$t123[$t124];if($.t($.eq($.ix(F0,j),0))){$r.push(1);}}return $r;})()));
far=$.fn(function(cs,used_){return $.b_maxk(cs,((c)=>{let $t125;return $.add($.b_min(($.t($t125=(()=>{const $r=[];for(let $t126=$.it(used_),$t127=0;$t127<$t126.length;$t127++){const u=$t126[$t127];$r.push($.pow($.add($.pow($.sub($.ix($.gk($.ix(P,c),'x'),0),$.ix($.gk($.ix(P,u),'x'),0)),2),$.pow($.sub($.ix($.gk($.ix(P,c),'x'),1),$.ix($.gk($.ix(P,u),'x'),1)),2)),0.5));}return $r;})())?$t125:[$.mul($.m_random(RH),10000.0)])),$.mul($.m_random(RH),1500))}));
},['cs','used_'],false);
XO=[];
PLAN=[];
for(let $t128=$.it(han.RULES),$t129=0;$t129<$t128.length;$t129++){i=$t129;x=$t128[$t129];$.m_append(PLAN,[$.add($.ix(x,2),$.m_randint(RH,(-50),50)),'r',i]);
}
for(let $t130=$.it(han.VAR),$t131=0;$t131<$t130.length;$t131++){i=$t131;v=$t130[$t131];$.m_append(PLAN,[$.ix(v,3),'x',i]);
}
for(let $t132=$.it(han.SYN),$t133=0;$t133<$t132.length;$t133++){i=$t133;x=$t132[$t133];$.m_append(PLAN,[$.add($.ix(x,2),$.m_randint(RH,(-120),120)),'l',i]);
}
$.m_sort(PLAN);
DX=$.D([['官',620],['晉',300],['吳',420],['湘',420],['贛',420],['客',420],['粵',420],['閩',400]]);
hstep=$.fn(function(q,y,dt){let ch,_,k,i,cs,v,z,c,f,m,x,d,w,nx,j,e,u,sameX,p;let $t139,$t145,$t148,$t177;ch=$.b_set();
while(($.t(PLAN)&&$.t($.le($.ix($.ix(PLAN,0),0),y)))){{const $t134=$.u($.m_pop(PLAN,0));_=$t134[0];k=$t134[1];i=$t134[2];}
cs=(()=>{const $r=[];for(let $t135=$.it(HN),$t136=0;$t136<$t135.length;$t136++){const c=$t135[$t136];if($.t(isH($.ix(W,c)))){$r.push(c);}}return $r;})();
if(!$.t(cs)){continue;
}
if((k==='x')){v=$.ix(han.VAR,i);
z=($.t($t139=(()=>{const $r=[];for(let $t140=$.it(cs),$t141=0;$t141<$t140.length;$t141++){const c=$t140[$t141];if(($.t($.eq($.gk($.ix(P,c),'y'),(($.ix(v,4)==='n')?1:0)))&&$.t($.lt($.ix($.ix(W,c),2),0)))){$r.push(c);}}return $r;})())?$t139:(()=>{const $r=[];for(let $t137=$.it(cs),$t138=0;$t138<$t137.length;$t138++){const c=$t137[$t138];if($.t($.lt($.ix($.ix(W,c),2),0))){$r.push(c);}}return $r;})());
if(!$.t(z)){continue;
}
c=(($.ix(v,0)==='官')?$.b_maxk(z,((c)=>{let $t142;return ($.t($t142=$.gk($.ix(P,c),'p'))?$t142:0)})):far(z,XO));
$.m_append(XO,c);
start(k,i,y,c,$.b_int($.mul($.ix(DX,$.ix(v,0)),HANX)));
}else if((k==='r')){z=($.t($.ge(i,han.NA))?(()=>{const $r=[];for(let $t143=$.it(cs),$t144=0;$t144<$t143.length;$t144++){const c=$t143[$t144];if($.t($.eq($.gk($.ix(P,c),'y'),1))){$r.push(c);}}return $r;})():cs);
start(k,i,y,$.m_choice(RH,($.t($t145=z)?$t145:cs)),$.b_int($.mul(430,HANX)));
}else {f=$.ix($.ix(han.SYN,i),1);
z=((f==='太陽'||f==='江'||f==='儂')?(()=>{const $r=[];for(let $t146=$.it(cs),$t147=0;$t147<$t146.length;$t147++){const c=$t146[$t147];if($.t($.eq($.gk($.ix(P,c),'y'),((f==='太陽')?1:0)))){$r.push(c);}}return $r;})():cs);
start(k,i,y,$.m_choice(RH,($.t($t148=z)?$t148:cs)),$.b_int($.mul(240,HANX)));
}

}
for(let $t149=0,$t150=han.NA;$t149<$t150;$t149++){i=$t149;m=(()=>{const $r=[];for(let $t151=0,$t152=n;$t151<$t152;$t151++){const c=$t151;if(($.t(isH($.ix(W,c)))&&!$.t($.and($.shr($.ix($.ix(W,c),1),i),1)))){$r.push(c);}}return $r;})();
if(($.t($.ge(y,$.add($.ix($.ix(han.RULES,i),2),130)))&&$.t($.lt(y,900))&&($.b_len(m)>(0.05*$.b_len(HN)))&&$.t($.lt($.m_random(RH),0.8)))){start('r',i,y,$.b_maxk(m,((c)=>{let $t153;return ($.t($t153=$.gk($.ix(P,c),'p'))?$t153:30)})),$.b_int($.mul(260,HANX)));
}
}
for(let $t154=0,$t155=$.b_len(han.VAR);$t154<$t155;$t154++){x=$t154;z=(()=>{const $r=[];for(let $t156=0,$t157=n;$t156<$t157;$t156++){const c=$t156;if(($.t(isH($.ix(W,c)))&&$.t($.eq($.ix($.ix(W,c),2),x)))){$r.push(c);}}return $r;})();
if(!$.t(z)){continue;
}
for(let $t158=han.NA,$t159=$.b_len(han.RULES);$t158<$t159;$t158++){i=$t158;if(!$.t($.and($.shr($.ix(han.PROF,x),i),1))){continue;
}
d=$.m_setdefault(DELAY,[x,i],$.m_randint(RH,20,260));
if($.t($.ge(y,$.add($.max2($.ix($.ix(han.RULES,i),2),$.ix($.ix(han.VAR,x),3)),d)))){m=(()=>{const $r=[];for(let $t160=$.it(z),$t161=0;$t161<$t160.length;$t161++){const c=$t160[$t161];if(!$.t($.and($.shr($.ix($.ix(W,c),1),i),1))){$r.push(c);}}return $r;})();
if(($.t(m)&&$.t($.lt($.m_random(RH),$.div($.mul($.min2(0.9,$.div(dt,60)),$.b_max((()=>{const $r=[];for(let $t162=$.it(m),$t163=0;$t163<$t162.length;$t163++){const c=$t162[$t163];$r.push($.ix(PC_,c));}return $r;})())),$.gk(SR.P,'TOP')))))){start('r',i,y,$.b_maxk(m,((c)=>{let $t164;return ($.t($t164=$.gk($.ix(P,c),'p'))?$t164:30)})),$.b_int($.mul(260,HANX)));
}
}
}
}
for(let $t165=0,$t166=$.max2(1,Math.min(8,$.b_round($.div(dt,24))));$t165<$t166;$t165++){_=$t165;for(let $t167=$.it(WAVE),$t168=0;$t168<$t167.length;$t168++){w=$t167[$t168];if(($.t($.gt($.sub(y,$.gk(w,'y')),$.gk(w,'dur')))||!$.t($.gk(w,'fr')))){continue;
}
nx=[];
for(let $t169=$.it($.gk(w,'fr')),$t170=0;$t170<$t169.length;$t170++){c=$t169[$t170];if(!$.t(isH($.ix(W,c)))){continue;
}
if($.t(allow($.ix(W,c),w))){put(c,w,q);
$.m_add(ch,c);
}else if(!$.in(c,$.m_setdefault(w,'s',$.b_set([c])))){continue;
}

$.m_add($.m_setdefault(w,'s',$.b_set()),c);
for(let $t171=$.it($.add($.add($.b_list($.m_items($.ix(adj,c))),$.b_list($.m_items($.ix(LINK,c)))),(()=>{const $r=[];for(let $t173=$.it(sea),$t174=0;$t174<$t173.length;$t174++){const $t175=$.u($t173[$t174]);const a_=$t175[0];const b=$t175[1];if(($.in(c,[a_,b])&&$.t(used(8,c,y)))){$r.push([($.t($.eq(c,a_))?b:a_),0.7]);}}return $r;})())),$t172=0;$t172<$t171.length;$t172++){const $t176=$.u($t171[$t172]);j=$t176[0];e=$t176[1];if(($.in(j,$.gk(w,'s'))||!$.t(isH($.ix(W,j)))||!$.t(allow($.ix(W,j),w)))){continue;
}
u=$.m_setdefault(UE,[$.gk(w,'k'),$.gk(w,'i'),$.min2(c,j),$.max2(c,j)],$.m_randrange(RH,1000));
sameX=$.eq($.ix($.ix(W,c),2),$.ix($.ix(W,j),2));
p=$.b_int($.mul(SR.spread($.b_int($.mul(reach(c,y),1000)),$.b_int($.mul(e,1000)),$.eq($.ix($.ix(own,c),q),$.ix($.ix(own,j),q)),($.t($t177=sameX)?$t177:($.gk(w,'k')!=='r'))),CONTACT));
if($.t($.lt(u,p))){if($.t($.lt($.m_randrange(RH,$.gk(SR.P,'TOP')),$.ix(PC_,j)))){$.m_add($.gk(w,'s'),j);
$.m_append(nx,j);
}else {$.m_append(nx,c);
}
}else {($.t($.lt($.m_random(RH),0.0))?$.m_append(nx,c):null);
}
}
}
$.set(w,'fr',$.b_list($.fromkeys(nx)));
}
}
if($.t($.gt(y,1500))){for(let $t178=0,$t179=n;$t178<$t179;$t178++){c=$t178;if(($.t(isH($.ix(W,c)))&&$.t($.lt($.ix($.ix(W,c),2),0)))){m=$.b_Counter((()=>{const $r=[];for(let $t180=$.it($.add($.b_list($.ix(adj,c)),$.b_list($.ix(LINK,c)))),$t181=0;$t181<$t180.length;$t181++){const j=$t180[$t181];if(($.t(isH($.ix(W,j)))&&$.t($.ge($.ix($.ix(W,j),2),0))&&!$.t($.and(Bset($.ix(W,c)),$.inv($.ix(han.PROF,$.ix($.ix(W,j),2))))))){$r.push($.ix($.ix(W,j),2));}}return $r;})());
if(($.t(m)&&$.t($.lt($.m_random(RH),0.5)))){put(c,$.D([['k','x'],['i',$.ix($.ix($.m_most_common(m,1),0),0)]]),q);
$.m_add(ch,c);
}
}
}
}
return ch;
},['q','y','dt'],false);
ST=$.D([]);
STL=[];
HS=(()=>{const $r=[];for(let $t182=0,$t183=n;$t182<$t183;$t182++){const _=$t182;$r.push([]);}return $r;})();
sid=$.fn(function(st){let k;k=[$.ix(st,1),$.ix(st,2)];
if(!$.in(k,ST)){$.set(ST,k,$.b_len(STL));
$.m_append(STL,k);
}
return $.ix(ST,k);
},['st'],false);
HLX=(()=>{const $r=[];for(let $t184=0,$t185=n;$t184<$t185;$t184++){const _=$t184;$r.push([]);}return $r;})();
note=$.fn(function(c,q){let st,v,k;st=$.ix(W,c);
v=($.t(isH(st))?sid(st):(-1));
if($.t($.ne(($.t($.ix(HS,c))?$.ix($.ix(HS,c),(-1)):(-1)),v))){if(($.t($.ix(HS,c))&&$.t($.eq($.ix($.ix(HS,c),(-2)),q)))){$.set($.ix(HS,c),(-1),v);
}else {{const $t186=HS,$t187=c;$.set($t186,$t187,$.iadd($.ix($t186,$t187),[q,v]));}
}
}
if($.t(isH(st))){for(let $t188=0,$t189=12;$t188<$t189;$t188++){k=$t188;if($.t($.ne((()=>{for(let $t190=$.it($.b_range(($.b_len($.ix(HLX,c))-3),(-1),(-3))),$t191=0;$t191<$t190.length;$t191++){const z=$t190[$t191];if($.t($.eq($.ix($.ix(HLX,c),(z+1)),k))){return $.ix($.ix(HLX,c),(z+2));}}return $.ix(CON,k);})(),$.ix(st,(3+k))))){{const $t192=HLX,$t193=c;$.set($t192,$t193,$.iadd($.ix($t192,$t193),[q,k,$.ix(st,(3+k))]));}
}
}
}
},['c','q'],false);
TWC=$.dm(TW);
spoken=$.fn(function(ch,st){return $.m_join('',(()=>{const $r=[];for(let $t194=$.it(ch),$t195=0;$t195<$t194.length;$t195++){const x=$t194[$t195];if($.in(x,HK)){$r.push($.ix(han.say($.ix(HK,x),$.ix(st,1),$.ix(st,2)),0));}}return $r;})());
},['ch','st'],false);
AD=[['tɕʰ|tɕ|dʑ|ʈʂʰ|ʈʂ|ɖʐ|tʂʰ|tʂ|dʐ|tsʰ|ts|dz|tʃʰ|tʃ|dʒ|[ɕʑʂʐʃʒz]','s'],['[fɸvʋ]','w'],['[xɣɦ]','h'],['[ʈɖ]','t'],['ɲ','n'],['ɳ','n'],['[ɡ]','g'],['[jɥ]','y'],['ʔ|ʰ|ː|ʷ|ˤ|[˥˦˧˨˩]|[̀-ͯ]|\\*|\\.',''],['[æɑɐʌ]','a'],['[ɛɘəɤɜ]','e'],['[ɪɨɯʅɿ]','i'],['[ɔɒœøɵ]','o'],['[ʊyʏ]','u']];
adapt=$.fn(function(s){let a,b;for(let $t196=$.it(AD),$t197=0;$t197<$t196.length;$t197++){const $t198=$.u($t196[$t197]);a=$t198[0];b=$t198[1];s=$.re.sub(a,b,s);
}
s=$.re.sub('[^ptkbdgmnŋslrhwyaiueo]','',s);
s=$.re.sub('([aiueo])\\1+','\\1',s);
s=$.re.sub('^([^aiueo])[^aiueowy]+','\\1',s);
if(!$.t($.re.search('[aiueo]',s))){s=$.iadd(s,'i');
}
return $.sl((($.b_len(s)>1)?s:$.add('h',s)),null,8,null);
},['s'],false);
kind=$.fn(function(q,c){let y;y=$.ix(Y,q);
return used(2,c,y);
},['q','c'],false);
MX=(()=>{const $r=[];for(let $t199=0,$t200=n;$t199<$t200;$t199++){const _=$t199;$r.push($.D([]));}return $r;})();
MR_=(()=>{const $r=[];for(let $t201=0,$t202=n;$t201<$t202;$t201++){const _=$t201;$r.push($.D([]));}return $r;})();
MV=(()=>{const $r=[];for(let $t203=0,$t204=n;$t203<$t204;$t203++){const _=$t203;$r.push([]);}return $r;})();
SRC=(()=>{const $r=[];for(let $t205=0,$t206=n;$t205<$t206;$t205++){const _=$t205;$r.push($.D([]));}return $r;})();
SUBS=$.D([]);
RUL=$.mul([[0,0]],n);
GID=[0];
CTRL=$X.env.get('STAY','');
famc=((c)=>($.t($.ge($.ix(cur,c),0))?$.gk($.ix(lang,$.ix(cur,c)),'f'):$.ix(F0,c)));
LLc=(()=>{const $r=[];for(let $t207=$.it(P),$t208=0;$t208<$t207.length;$t208++){const p=$t207[$t208];$r.push([$.sub($.mul($.div($.ix($.gk(p,'x'),0),32768),360),180),$.sub(90,$.mul($.div($.ix($.gk(p,'x'),1),16384),180))]);}return $r;})();
km=$.fn(function(a,b){let x,y,u,v,z;{const $t209=$.ix(LLc,a),$t210=$.ix(LLc,b);const $t211=$.u($t209);x=$t211[0];y=$t211[1];const $t212=$.u($t210);u=$t212[0];v=$t212[1];}
{const $t213=$.rad(y),$t214=$.rad(v);y=$t213;v=$t214;}
z=(Math.pow(Math.sin($.div($.sub(v,y),2)),2)+((Math.cos(y)*Math.cos(v))*Math.pow(Math.sin(($.rad($.sub(u,x))/2)),2)));
return (12742*Math.asin(Math.min(1,Math.sqrt(z))));
},['a','b'],false);
hh=$.fn(function(...a){return $.h1000($.add([41],a));
},[],false);
lge=$.fn(function(c,y){let r,a,i;if(!$.t(EC)){return (-1);
}
r=(-1);
a=$.ix($.gk(EC,'lm'),c);
for(let $t215=$.it($.b_range(0,$.b_len(a),2)),$t216=0;$t216<$t215.length;$t216++){i=$t215[$t216];if($.t($.le($.ix(a,i),y))){r=$.ix(a,(i+1));
}
}
return r;
},['c','y'],false);
schl=$.fn(function(c,y){return $.add($.add($.add($.add(40,$.mul(100,used(6,c,y))),$.mul(250,used(9,c,y))),$.mul(300,used(11,c,y))),$.mul(200,used(13,c,y)));
},['c','y'],false);
come=$.fn(function(c,k,v,cause,ref,y){let r;if(($.t($.le(v,0))||$.t($.eq(k,$.ix(cur,c)))||((CTRL==='move')&&!(cause==='learn'||cause==='revive'))||((CTRL==='war')&&(cause==='war')))){return null;
}
$.set(MX,c,TG.arrive($.ix(MX,c),k,$.b_int(v)));
r=$.m_get($.ix(MR_,c),k);
if((r==null)){{const $t217=GID,$t218=0;$.set($t217,$t218,$.iadd($.ix($t217,$t218),1));}
{const $t219=$.D([['id',$.ix(GID,0)],['first',y],['peak',0],['by',$.b_Counter()],['ref',$.D([])],['said',false]]);r=$t219;$.set($.ix(MR_,c),k,$t219);}
}
{const $t220=$.gk(r,'by'),$t221=cause;$.set($t220,$t221,$.iadd($.ix($t220,$t221),$.b_int(v)));}
$.m_setdefault($.gk(r,'ref'),cause,ref);
$.set($.ix(SRC,c),k,$.gk(ref,'via'));
},['c','k','v','cause','ref','y'],false);
grid=$.fn(function(v){return (Math.floor($.mul(v,1024))/1024);
},['v'],false);
lead=$.fn(function(r){let a,z;let $t222;a=$.m_most_common($.gk(r,'by'));
z=($.t($t222=(()=>{const $r=[];for(let $t223=$.it(a),$t224=0;$t224<$t223.length;$t224++){const x=$t223[$t224];if(($.ix(x,0)!=='learn')){$r.push(x);}}return $r;})())?$t222:a);
return $.ix($.ix(z,0),0);
},['r'],false);
mix_step=$.fn(function(q,y1,y0){let spk,c,k,s,z,a,v,r,pp,cp,RP,LGE,LP,near,TRD,AR,w,j,e,d0,ks,l,i,y,WANT,o,since,ck,g0,g1,inc,ot,tt,war,Ps,sc,rp,rt,g,U_,rv,old,mv,ms,W0,gave,o_,me,f,pk;spk=$.b_defaultdict($.b_list);
for(let $t225=0,$t226=n;$t225<$t226;$t225++){c=$t225;$.m_append($.ix(spk,$.ix(cur,c)),c);
}
for(let $t227=0,$t228=n;$t227<$t228;$t227++){c=$t227;for(let $t229=$.it((()=>{const $r=[];for(let $t231=$.it($.ix(MX,c)),$t232=0;$t232<$t231.length;$t232++){const k=$t231[$t232];if(($.t($.ne(k,$.ix(cur,c)))&&!$.in(k,spk))){$r.push(k);}}return $r;})()),$t230=0;$t230<$t229.length;$t230++){k=$t229[$t230];s=$.m_get($.ix(SRC,c),k);
z=((s!=null)?$.ix(cur,s):null);
a=z;
while(((a!=null)&&$.t($.ge(a,0))&&$.t($.ne(a,k)))){a=$.gk($.ix(lang,a),'p');
}
if(($.t($.eq(a,k))&&$.t($.ne(z,k)))){v=$.m_pop($.ix(MX,c),k);
$.set($.ix(MX,c),z,$.add($.m_get($.ix(MX,c),z,0),v));
r=$.m_pop($.ix(MR_,c),k,null);
$.set($.ix(SRC,c),z,s);
if(($.t($.ne(z,$.ix(cur,c)))&&$.t(r)&&!$.in(z,$.ix(MR_,c)))){$.set($.ix(MR_,c),z,r);
}
}
}
}
pp=(()=>{const $r=[];for(let $t233=0,$t234=n;$t233<$t234;$t233++){const c=$t233;$r.push(pop(c,q));}return $r;})();
cp=(()=>{const $r=[];for(let $t235=$.it((()=>{const $r=[];for(let $t237=0,$t238=n;$t237<$t238;$t237++){const c=$t237;$r.push($.ix($.ix(own,c),q));}return $r;})()),$t236=0;$t236<$t235.length;$t236++){const o=$t235[$t236];$r.push(($.t(o)?$.sub($.gk($.ix($.gk(H,'pol'),$.b_str(o)),'cap'),1):(-1)));}return $r;})();
RP=$.b_defaultdict($.b_Counter);
LGE=(()=>{const $r=[];for(let $t239=0,$t240=n;$t239<$t240;$t239++){const c=$t239;$r.push((!$.t($.ix($.ix(own,c),q))?lge(c,y1):(-1)));}return $r;})();
LP=$.b_defaultdict($.b_Counter);
for(let $t241=0,$t242=n;$t241<$t242;$t241++){c=$t241;if($.t($.ix($.ix(own,c),q))){{const $t243=$.ix(RP,$.ix($.ix(own,c),q)),$t244=$.ix(cur,c);$.set($t243,$t244,$.iadd($.ix($t243,$t244),$.ix(pp,c)));}
}
if($.t($.ge($.ix(LGE,c),0))){{const $t245=$.ix(LP,$.ix(LGE,c)),$t246=$.ix(cur,c);$.set($t245,$t246,$.iadd($.ix($t245,$t246),$.ix(pp,c)));}
}
if($.t($.ne($.ix($.ix(own,c),q),$.ix($.ix(RUL,c),0)))){$.set(RUL,c,[$.ix($.ix(own,c),q),y1]);
}
}
near=((c,k)=>$.b_mink((()=>{const $r=[];for(let $t247=$.it($.ix(spk,k)),$t248=0;$t248<$t247.length;$t248++){const j=$t247[$t248];if($.t($.ne(j,c))){$r.push(j);}}return $r;})(),((j)=>[km(c,j),j]),null));
TRD=[];
AR=[];
for(let $t249=0,$t250=n;$t249<$t250;$t249++){c=$t249;w=$.b_Counter();
for(let $t251=$.it($.add($.b_list($.m_items($.ix(adj,c))),(()=>{const $r=[];for(let $t253=$.it(sea),$t254=0;$t254<$t253.length;$t254++){const $t255=$.u($t253[$t254]);const a_=$t255[0];const b=$t255[1];if($.in(c,[a_,b])){$r.push([($.t($.eq(c,a_))?b:a_),0.8]);}}return $r;})())),$t252=0;$t252<$t251.length;$t252++){const $t256=$.u($t251[$t252]);j=$t256[0];e=$t256[1];{const $t257=w,$t258=$.ix(cur,j);$.set($t257,$t258,$.iadd($.ix($t257,$t258),grid($.mul($.mul($.pow($.max2(1,$.ix(pp,j)),0.72),e),(($.t($.ge($.ix(LGE,c),0))&&$.t($.eq($.ix(LGE,j),$.ix(LGE,c))))?1.6:1)))));}
}
{const $t259=w,$t260=$.ix(cur,c);$.set($t259,$t260,$.iadd($.ix($t259,$t260),grid($.pow($.max2(1,$.ix(pp,c)),0.72))));}
$.m_append(TRD,w);
a=null;
d0=$.div($.ix(pp,c),$.max2(1,$.gk($.ix(P,c),'km')));
for(let $t261=$.it($.ix(adj,c)),$t262=0;$t262<$t261.length;$t262++){j=$t261[$t262];if($.t($.eq($.ix(cur,j),$.ix(cur,c)))){continue;
}
r=$.div($.div($.ix(pp,j),$.max2(1,$.gk($.ix(P,j),'km'))),$.max2(1e-09,d0));
if(($.t($.ge(r,DL.v('cul.DENSE')))&&($.t($.eq($.ix($.ix(own,j),q),$.ix($.ix(own,c),q)))||!$.t($.ix($.ix(own,c),q))))){v=$.mul($.mul($.mul(DL.v('cul.LAND'),Math.log2(r)),($.t($.eq($.ix($.ix(own,j),q),$.ix($.ix(own,c),q)))?1:0.7)),($.t(used(3,j,y1))?1.5:1));
if(((a==null)||$.t($.gt(v,$.ix(a,0))))){a=[v,j];
}
}
}
$.m_append(AR,a);
}
ks=Math.max(1,Math.ceil($.div($.sub(y1,y0),$.gk(TG.P,'GEN'))));
for(let $t263=$.it($.sl($.gk(BT,'loss'),null,2,null)),$t264=0;$t264<$t263.length;$t264++){l=$t263[$t264];for(let $t265=$.it($.b_range(0,$.b_len($.gk(l,'c')),3)),$t266=0;$t266<$t265.length;$t266++){i=$t265[$t266];{const $t267=$.ix($.gk(l,'c'),i),$t268=$.ix($.gk(l,'c'),$.add(i,1));c=$t267;a=$t268;}
if(($.t($.lt(y0,a))&&$.t($.le(a,y1)))){for(let $t269=$.it($.ix(adj,c)),$t270=0;$t270<$t269.length;$t270++){j=$t269[$t270];if($.t($.ne($.ix(cur,j),$.ix(cur,c)))){come(j,$.ix(cur,c),$.min2(200,$.div($.mul(DL.v('cul.FLEE'),$.ix(pp,c)),$.max2(1,$.ix(pp,j)))),'flee',$.D([['via',c]]),y1);
}
}
}
}
}
for(let $t271=$.it(RUN),$t272=0;$t272<$t271.length;$t272++){const $t273=$.u($t271[$t272]);y=$t273[0];c=$t273[1];j=$t273[2];s=$t273[3];i=$t273[4];if((($.t($.lt(y0,y))&&$.t($.le(y,y1)))&&$.t($.ge(s,10))&&$.t($.ne($.ix(cur,j),$.ix(cur,c))))){come(j,$.ix(cur,c),$.min2(200,s),'flee',$.D([['via',c],['dis',i]]),y);
}
}
WANT=$.mul([null],n);
for(let $t274=0,$t275=n;$t274<$t275;$t274++){c=$t274;{const $t276=$.u($.ix(RUL,c));o=$t276[0];since=$t276[1];}
ck=($.t(o)?$.ix(cur,$.ix(cp,c)):(-1));
{const $t277=gro(c,$.sub(q,1)),$t278=gro(c,q);g0=$t277;g1=$t278;}
inc=$.mul($.max2(0,$.sub(1,$.div(g0,g1))),1000);
ot=$.b_sorted((()=>{const $r=[];for(let $t279=$.it($.m_items($.ix(TRD,c))),$t280=0;$t280<$t279.length;$t280++){const $t281=$.u($t279[$t280]);const k=$t281[0];const v=$t281[1];if($.t($.ne(k,$.ix(cur,c)))){$r.push([v,k]);}}return $r;})(),null,true);
tt=$.b_sum($.m_values($.ix(TRD,c)));
war=null;
if(($.t(o)&&$.t($.ne(ck,$.ix(cur,c))))){s=near(c,ck);
if((s!=null)){Ps=$.b_sum((()=>{const $r=[];for(let $t282=$.it($.ix(spk,ck)),$t283=0;$t283<$t282.length;$t283++){const j=$t282[$t283];if($.t($.eq($.ix($.ix(own,j),q),o))){$r.push($.ix(pp,j));}}return $r;})());
war=[$.min2(250,$.div($.mul($.mul(DL.v('cul.WAR'),Math.sqrt($.div(Ps,$.max2(1,$.ix(pp,c))))),1000),$.add(1000,km(c,s)))),s];
}
}
sc=schl(c,y1);
rp=($.t(o)?$.ix(RP,o):($.t($.ge($.ix(LGE,c),0))?$.ix(LP,$.ix(LGE,c)):null));
rt=($.t(rp)?$.b_sum($.m_values(rp)):0);
for(let $t284=1,$t285=$.add(ks,1);$t284<$t285;$t284++){g=$t284;y=$.add(y0,$.fd($.mul($.sub(y1,y0),g),ks));
if(($.t(war)&&$.t($.le($.sub(y,since),DL.v('cul.WARYEARS'))))){come(c,ck,$.ix(war,0),'war',$.D([['realm',o],['via',$.ix(war,1)]]),y);
}
if($.t($.ix(AR,c))){come(c,$.ix(cur,$.ix($.ix(AR,c),1)),$.ix($.ix(AR,c),0),'land',$.D([['via',$.ix($.ix(AR,c),1)]]),y);
}
if(($.t($.gt(inc,1))&&$.t(ot))){come(c,$.ix($.ix(ot,0),1),$.div($.mul($.div(inc,ks),$.ix($.ix(ot,0),0)),tt),'work',$.D([['via',near(c,$.ix($.ix(ot,0),1))]]),y);
}
if(($.t(o)&&$.t($.ne(ck,$.ix(cur,c)))&&$.t(war)&&$.t($.ge(sc,140)))){come(c,ck,$.fd(sc,DL.v('cul.SCHOOL')),'learn',$.D([['via',$.ix(cp,c)]]),y);
}else if(($.t($.ge($.ix(LGE,c),0))&&$.t(ot)&&$.t($.ge($.ix($.ix(ot,0),0),$.mul(0.25,tt)))&&$.t($.eq($.ix($.ix($.m_most_common(rp,1),0),0),$.ix($.ix(ot,0),1))))){come(c,$.ix($.ix(ot,0),1),DL.v('cul.LEAGUE'),'learn',$.D([['via',near(c,$.ix($.ix(ot,0),1))]]),y);
}

U_=$.D([]);
for(let $t286=$.it($.ix(MX,c)),$t287=0;$t287<$t286.length;$t287++){k=$t286[$t287];rv=$.in('rv',$.ix(lang,k));
$.set(U_,k,TG.use((($.t(o)&&$.t($.eq(k,ck)))?$.sub(y,since):($.t(rv)?120:0)),($.t(rt)?$.b_int($.div($.mul(1000,$.ix(rp,k)),rt)):$.b_int($.div($.mul(1000,$.ix($.ix(TRD,c),k)),tt))),$.b_int($.div($.mul(1000,$.ix($.ix(TRD,c),k)),tt)),$.in(k,written),((($.t(o)&&$.t($.eq(k,ck)))||$.t(rv))?sc:0)));
}
old=$.dm($.ix(MX,c));
$.set(MX,c,TG.settle($.ix(MX,c),$.ix(cur,c),U_,(($.t(o)||(()=>{for(let $t288=$.it($.ix(MX,c)),$t289=0;$t289<$t288.length;$t289++){const k=$t288[$t289];if($.in('rv',$.ix(lang,k)))return true;}return false;})())?sc:0),(()=>{const $r=$.b_set();for(let $t290=$.it($.ix(MX,c)),$t291=0;$t291<$t290.length;$t291++){const k=$t290[$t291];if($.t($.eq($.gk($.ix(lang,k),'f'),famc(c)))){$r.add(k);}}return $r;})()));
for(let $t292=$.it($.b_list($.ix(MX,c))),$t293=0;$t293<$t292.length;$t293++){k=$t292[$t293];if($.t($.eq(k,$.ix(cur,c)))){continue;
}
r=$.m_get($.ix(MR_,c),k);
if((r==null)){{const $t294=GID,$t295=0;$.set($t294,$t295,$.iadd($.ix($t294,$t295),1));}
{const $t296=$.D([['id',$.ix(GID,0)],['first',y],['peak',0],['by',$.b_Counter()],['ref',$.D([])],['said',true],['old',1]]);r=$t296;$.set($.ix(MR_,c),k,$t296);}
}
if((!$.in(k,spk)&&$.t($.gt($.ix($.ix(MX,c),k),450)))){$.set($.ix(MX,c),$.ix(cur,c),$.sub($.add($.m_get($.ix(MX,c),$.ix(cur,c),0),$.ix($.ix(MX,c),k)),450));
$.set($.ix(MX,c),k,450);
}
$.set(r,'peak',$.max2($.gk(r,'peak'),$.ix($.ix(MX,c),k)));
if((!$.t($.gk(r,'said'))&&$.t($.ge($.ix($.ix(MX,c),k),$.gk(TG.P,'FOUND'))))){$.set(r,'said',true);
z=lead(r);
$.m_append($.ix(MV,c),$.D([['kind','come'],['year',y],['q',q],['lang',$.gk(r,'id')],['l',k],['o',$.ix(cur,c)],['cause',z],['ref',$.ix($.gk(r,'ref'),z)],['share',$.ix($.ix(MX,c),k)],['since',$.gk(r,'first')]]));
}
}
for(let $t297=$.it((()=>{const $r=[];for(let $t299=$.it($.ix(MR_,c)),$t300=0;$t300<$t299.length;$t300++){const k=$t299[$t300];if(!$.in(k,$.ix(MX,c))){$r.push(k);}}return $r;})()),$t298=0;$t298<$t297.length;$t298++){k=$t297[$t298];r=$.m_pop($.ix(MR_,c),k);
if(($.t($.gk(r,'said'))&&!$.t($.m_get(r,'old')))){z=lead(r);
$.m_append($.ix(MV,c),$.D([['kind','melt'],['year',y],['q',q],['lang',$.gk(r,'id')],['l',k],['o',$.ix(cur,c)],['cause',z],['ref',$.ix($.gk(r,'ref'),z)],['share',$.gk(r,'peak')],['since',$.gk(r,'first')]]));
if(($.t($.ge($.gk(r,'peak'),$.gk(TG.P,'MARK')))&&!$.t(isH($.ix(W,c))))){$.m_append(LEAVE,[c,k,$.gk(r,'peak')]);
}
}
}
}
$.set(WANT,c,TG.chief($.ix(MX,c),$.ix(cur,c)));
}
mv=(()=>{const $r=[];for(let $t301=0,$t302=n;$t301<$t302;$t301++){const c=$t301;if($.t($.ne($.ix(WANT,c),$.ix(cur,c)))){$r.push(c);}}return $r;})();
ms=$.b_set(mv);
W0=(()=>{const $r=[];for(let $t303=$.it(W),$t304=0;$t304<$t303.length;$t304++){const w=$t303[$t304];$r.push($.sl(w,null,null,null));}return $r;})();
gave=$.b_set();
for(let $t305=$.it(mv),$t306=0;$t306<$t305.length;$t306++){c=$t305[$t306];k=$.ix(WANT,c);
s=$.b_mink((()=>{const $r=[];for(let $t307=$.it($.ix(spk,k)),$t308=0;$t308<$t307.length;$t308++){const j=$t307[$t308];if(!$.in(j,ms)){$r.push(j);}}return $r;})(),((j)=>[km(c,j),j]),null);
if((s==null)){continue;
}
r=$.m_get($.ix(MR_,c),k);
if((r==null)){continue;
}
z=($.t($.gk(r,'by'))?lead(r):'learn');
{const $t309=$.ix(W0,c),$t310=$.ix(cur,c);old=$t309;o_=$t310;}
if(!$.t($.gk(r,'said'))){$.m_append($.ix(MV,c),$.D([['kind','come'],['year',y1],['q',q],['lang',$.gk(r,'id')],['l',k],['o',o_],['cause',z],['ref',$.m_get($.gk(r,'ref'),z,$.D([['via',s]]))],['share',$.ix($.ix(MX,c),k)],['since',$.gk(r,'first')]]));
$.set(r,'said',true);
}
{const $t311=GID,$t312=0;$.set($t311,$t312,$.iadd($.ix($t311,$t312),1));}
me=$.ix(GID,0);
$.m_append($.ix(MV,c),$.D([['kind','shift'],['year',y1],['q',q],['lang',$.gk(r,'id')],['old',me],['l',k],['o',o_],['cause',z],['ref',$.m_get($.gk(r,'ref'),z,$.D([['via',s]]))],['share',$.ix($.ix(MX,c),k)],['since',$.gk(r,'first')]]));
$.m_add(gave,s);
$.set(W,c,$.sl($.ix(W0,s),null,null,null));
{const $t313=CH,$t314=c;$.set($t313,$t314,$.iadd($.ix($t313,$t314),[$.sub((-1),s),q]));}
$.set(cur,c,k);
{const $t315=L,$t316=c;$.set($t315,$t316,$.iadd($.ix($t315,$t316),[q,k]));}
$.m_pop($.ix(MR_,c),k);
$.set($.ix(MR_,c),o_,$.D([['id',me],['first',y1],['peak',$.m_get($.ix(MX,c),o_,0)],['by',$.b_Counter()],['ref',$.D([])],['said',true],['old',1]]));
note(c,q);
if(!$.t(isH($.ix(W,c)))){for(let $t317=$.it($.sl($.b_sorted($.b_range($.b_len(CON)),((i)=>hh('sub',c,q,i)),false),null,$.add(1,$.ge($.m_get($.ix(MX,c),o_,0),300)),null)),$t318=0;$t318<$t317.length;$t318++){i=$t317[$t318];f=($.t(isH(old))?adapt(spoken($.ix(old,$.add(3,i)),old)):$.ix(old,i));
if($.t($.ne(f,$.ix($.ix(W,c),i)))){$.m_append(LEX,[i,f]);
v=(99+$.b_len(LEX));
$.set(SUBS,($.b_len(LEX)-1),o_);
$.set(W,c,step($.ix(W,c),v));
{const $t319=CH,$t320=c;$.set($t319,$t320,$.iadd($.ix($t319,$t320),[v,q]));}
}
}
}
}
for(let $t321=$.it(LEAVE),$t322=0;$t322<$t321.length;$t322++){const $t323=$.u($t321[$t322]);c=$t323[0];k=$t323[1];pk=$t323[2];s=$.b_mink($.m_get(spk,k,[]),((j)=>[km(c,j),j]),null);
if(((s==null)||$.in(c,ms)||$.in(c,gave)||$.t(isH($.ix(W,c))))){continue;
}
for(let $t324=$.it($.sl($.b_sorted($.b_range($.b_len(CON)),((i)=>hh('sup',c,q,i)),false),null,$.add(1,$.ge(pk,250)),null)),$t325=0;$t325<$t324.length;$t325++){i=$t324[$t325];f=($.t(isH($.ix(W0,s)))?adapt(spoken($.ix($.ix(W0,s),$.add(3,i)),$.ix(W0,s))):$.ix($.ix(W0,s),i));
if($.t($.ne(f,$.ix($.ix(W,c),i)))){$.m_append(LEX,[i,f]);
v=(99+$.b_len(LEX));
$.set(BR,($.b_len(LEX)-1),s);
$.set(W,c,step($.ix(W,c),v));
{const $t326=CH,$t327=c;$.set($t326,$t327,$.iadd($.ix($t326,$t327),[v,q]));}
}
}
}
$.m_clear(LEAVE);
},['q','y1','y0'],false);
LEAVE=[];
for(let $t328=0,$t329=NQ;$t328<$t329;$t328++){q=$t328;y=$.ix(Y,q);
dt=($.t(q)?$.sub(y,$.ix(Y,$.sub(q,1))):0);
cw=crowds(q);
$.m_append(CR,cw);
PC_=(()=>{const $r=[];for(let $t330=$.it(cw),$t331=0;$t331<$t330.length;$t331++){const x=$t330[$t331];$r.push(SR.pace(x));}return $r;})();
N=($.t($.lt(y,1850))?$.b_round($.mul($.div(dt,SND),MU)):$.b_round($.mul($.div(dt,30),MU)));
NL=($.t($.lt(y,1850))?$.b_round($.mul($.div(dt,LX),MU)):$.b_round($.mul($.div($.div(dt,LX),5),MU)));
for(let $t332=0,$t333=(N+NL);$t332<$t333;$t332++){z=$t332;s=$.m_randrange(R,n);
if(($.t(isH($.ix(W,s)))||$.t($.ge($.m_randrange(R,$.gk(SR.P,'TOP')),$.ix(PC_,s))))){continue;
}
if($.t($.lt(z,N))){r=$.m_randrange(R,$.b_len(RULE));
}else {$.m_append(LEX,[$.m_randrange(R,$.b_len(CON)),coin()]);
r=(99+$.b_len(LEX));
}
$.m_append(ORG,[s,q]);
seen=$.b_set([s]);
fr=[[s,1.0]];
got=[];
while($.t(fr)){nx=[];
for(let $t334=$.it(fr),$t335=0;$t335<$t334.length;$t335++){const $t336=$.u($t334[$t335]);c=$t336[0];a=$t336[1];$.m_append(got,c);
nb=$.add($.b_list($.m_items($.ix(adj,c))),(()=>{const $r=[];for(let $t337=$.it(sea),$t338=0;$t338<$t337.length;$t338++){const $t339=$.u($t337[$t338]);const a_=$t339[0];const b=$t339[1];if(($.in(c,[a_,b])&&$.t(used(8,c,y)))){$r.push([($.t($.eq(c,a_))?b:a_),0.8]);}}return $r;})());
for(let $t340=$.it(nb),$t341=0;$t341<$t340.length;$t341++){const $t342=$.u($t340[$t341]);j=$t342[0];e=$t342[1];if(($.in(j,seen)||$.t(isH($.ix(W,j))))){continue;
}
p=$.mul($.mul($.mul($.mul($.mul(reach(c,y),e),($.t($.eq($.ix($.ix(own,c),q),$.ix($.ix(own,j),q)))?1:BORDER)),($.t($.eq($.ix(F0,c),$.ix(F0,j)))?1:KIN_)),a),CONTACT);
if($.t($.lt($.m_random(R),p))){$.m_add(seen,j);
$.m_append(nx,[j,$.mul(a,($.t($.lt(r,100))?0.95:0.93))]);
}
}
}
fr=nx;
}
for(let $t343=$.it(got),$t344=0;$t344<$t343.length;$t344++){c=$t343[$t344];v=step($.ix(W,c),r);
if($.t($.ne(v,$.ix(W,c)))){$.set(W,c,v);
{const $t345=CH,$t346=c;$.set($t345,$t346,$.iadd($.ix($t345,$t346),[r,q]));}
}
}
}
for(let $t347=0,$t348=($.t($.lt(y,1850))?$.b_round($.div(dt,LOST)):$.b_round($.div($.div(dt,LOST),3)));$t347<$t348;$t347++){z=$t347;s=$.m_randrange(R,n);
if(($.t(isH($.ix(W,s)))||$.t($.ge($.m_randrange(R,1610),SR.fade($.ix(cw,s)))))){continue;
}
k=$.m_randrange(R,$.b_len(CON));
o=(()=>{const $r=[];for(let $t349=$.it($.ix(adj,s)),$t350=0;$t350<$t349.length;$t350++){const j=$t349[$t350];if(($.t($.gt($.ix(cw,j),$.ix(cw,s)))&&$.t($.ne($.ix(cur,j),$.ix(cur,s))))){$r.push(j);}}return $r;})();
if(!$.t(o)){continue;
}
j=$.b_maxk(o,((j)=>$.ix(cw,j)));
f=($.t(isH($.ix(W,j)))?adapt(spoken($.ix($.ix(W,j),$.add(3,k)),$.ix(W,j))):$.ix($.ix(W,j),k));
if($.t($.eq(f,$.ix($.ix(W,s),k)))){continue;
}
$.m_append(LEX,[k,f]);
r=(99+$.b_len(LEX));
$.set(BR,($.b_len(LEX)-1),j);
for(let $t351=$.it($.add([s],(()=>{const $r=[];for(let $t353=$.it($.ix(adj,s)),$t354=0;$t354<$t353.length;$t354++){const c=$t353[$t354];if(($.t($.eq($.ix(cur,c),$.ix(cur,s)))&&$.t($.le($.ix(cw,c),$.mul($.ix(cw,s),2)))&&!$.t(isH($.ix(W,c)))&&$.t($.lt($.m_random(R),0.5)))){$r.push(c);}}return $r;})())),$t352=0;$t352<$t351.length;$t352++){c=$t351[$t352];v=step($.ix(W,c),r);
if($.t($.ne(v,$.ix(W,c)))){$.set(W,c,v);
{const $t355=CH,$t356=c;$.set($t355,$t356,$.iadd($.ix($t355,$t356),[r,q]));}
}
}
}
if($.t(q)){for(let $t357=$.it($.b_sorted(hstep(q,y,dt),null,false)),$t358=0;$t358<$t357.length;$t358++){c=$t357[$t358];note(c,q);
}
}else {for(let $t359=0,$t360=n;$t359<$t360;$t359++){c=$t359;note(c,q);
}
}
if($.t(q)){mix_step(q,y,$.ix(Y,$.sub(q,1)));
}
T=(()=>{const $r=[];for(let $t361=$.it(W),$t362=0;$t362<$t361.length;$t362++){const w=$t361[$t362];$r.push($.b_tuple(w));}return $r;})();
alive=(()=>{const $r=[];for(let $t363=$.it(lang),$t364=0;$t364<$t363.length;$t364++){const i=$t364;const l=$t363[$t364];if(($.gk(l,'q1')==null)){$r.push(i);}}return $r;})();
rep=(()=>{const $r=$.D();for(let $t365=$.it(alive),$t366=0;$t366<$t365.length;$t366++){const i=$t365[$t366];if((()=>{for(let $t367=0,$t368=n;$t367<$t368;$t367++){const c=$t367;if($.t($.eq($.ix(cur,c),i)))return true;}return false;})()){$r.set(i,$.ix($.ix($.m_most_common($.b_Counter((()=>{const $r=[];for(let $t369=0,$t370=n;$t369<$t370;$t369++){const c=$t369;if($.t($.eq($.ix(cur,c),i))){$r.push($.ix(T,c));}}return $r;})()),1),0),0));}}return $r;})();
new$=$.mul([(-1)],n);
for(let $t371=$.it($.b_sorted($.b_range(n),((c)=>{let $t373;return $.neg(($.t($t373=$.gk($.ix(P,c),'p'))?$t373:60))}),false)),$t372=0;$t372<$t371.length;$t372++){c=$t371[$t372];{const $t374=(-1),$t375=0;best=$t374;bs=$t375;}
for(let $t376=$.it($.m_items(rep)),$t377=0;$t377<$t376.length;$t377++){const $t378=$.u($t376[$t377]);i=$t378[0];t=$t378[1];if(($.t($.ne($.gk($.ix(lang,i),'f'),famc(c)))&&$.t($.ne($.ix(cur,c),i)))){continue;
}
s=$.add(sim($.ix(T,c),t),($.t($.eq($.ix(cur,c),i))?0.09:0));
if($.t($.gt(s,bs))){{const $t379=i,$t380=s;best=$t379;bs=$t380;}
}
}
if(($.t($.ge(bs,($.t(isH($.ix(W,c)))?THH:$.mul(TH,($.t($.lt(y,1850))?1:0.62)))))&&$.t($.ge(best,0)))){$.set(new$,c,best);
}else {par=$.ix(cur,c);
$.m_append(lang,$.D([['c',c],['f',famc(c)],['q0',q],['q1',null],['p',par]]));
$.set(rep,($.b_len(lang)-1),$.ix(T,c));
$.set(new$,c,($.b_len(lang)-1));
}
}
cnt=$.b_Counter(new$);
for(let $t381=0,$t382=n;$t381<$t382;$t381++){c=$t381;if(($.t($.lt($.ix(cnt,$.ix(new$,c)),5))&&($.t($.ge($.gk($.ix(lang,$.ix(new$,c)),'q0'),$.sub(q,3)))||$.t($.lt($.ix(cnt,$.ix(new$,c)),3))))){o=(()=>{const $r=[];for(let $t383=$.it($.ix(adj,c)),$t384=0;$t384<$t383.length;$t384++){const j=$t383[$t384];if(($.t($.ne($.ix(new$,j),$.ix(new$,c)))&&$.t($.gt($.ix(cnt,$.ix(new$,j)),$.ix(cnt,$.ix(new$,c))))&&$.t($.eq(famc(j),famc(c))))){$r.push([sim($.ix(T,c),$.ix(T,j)),j]);}}return $r;})();
if($.t(o)){j=$.ix($.b_max(o),1);
if($.t($.gt(sim($.ix(T,c),$.ix(T,j)),0.34))){$.set(new$,c,$.ix(new$,j));
}
}
}
}
for(let $t385=0,$t386=n;$t385<$t386;$t385++){c=$t385;if($.t($.ne($.ix(new$,c),$.ix(cur,c)))){{const $t387=L,$t388=c;$.set($t387,$t388,$.iadd($.ix($t387,$t388),[q,$.ix(new$,c)]));}
if($.t(q)){m=$.ix(MX,c);
v=$.m_pop(m,$.ix(cur,c),0);
$.set(m,$.ix(new$,c),$.add($.m_get(m,$.ix(new$,c),0),v));
$.m_pop($.ix(MR_,c),$.ix(new$,c),null);
}else {$.set(MX,c,$.D([[$.ix(new$,c),1000]]));
}
}
$.set(cur,c,$.ix(new$,c));
if($.t(kind(q,c))){$.m_add(written,$.ix(cur,c));
}
}
live=$.or($.b_set(cur),(()=>{const $r=$.b_set();for(let $t389=$.it(MX),$t390=0;$t390<$t389.length;$t390++){const m=$t389[$t390];for(let $t391=$.it(m),$t392=0;$t392<$t391.length;$t392++){const t=$t391[$t392];$r.add(t);}}return $r;})());
for(let $t393=$.it(lang),$t394=0;$t394<$t393.length;$t394++){i=$t394;l=$t393[$t394];if((($.gk(l,'q1')==null)&&!$.in(i,live))){$.set(l,'q1',q);
$.set(died,i,q);
if(($.in(i,written)&&$.t($.lt($.ix(Y,$.gk(l,'q0')),1900))&&($.t($.le(1900,y))&&$.t($.le(y,2170))))){$.m_append(rev,i);
}
}
}
if((y===2016||y===2063||y===2100||y===2167)){for(let $t395=$.it($.sl((()=>{const $r=[];for(let $t397=$.it($.fromkeys(rev)),$t398=0;$t398<$t397.length;$t398++){const i=$t397[$t398];if(!$.in('rv',$.ix(lang,i))){$r.push(i);}}return $r;})(),null,2,null)),$t396=0;$t396<$t395.length;$t396++){i=$t395[$t396];cs=$.sl((()=>{const $r=[];for(let $t399=0,$t400=n;$t399<$t400;$t399++){const c=$t399;if($.in(i,$.sl($.ix(L,c),1,null,2))){$r.push(c);}}return $r;})(),null,9,null);
for(let $t401=$.it(cs),$t402=0;$t402<$t401.length;$t402++){c=$t401[$t402];come(c,i,$.add(DL.v('cul.REVIVE'),$.m_randrange(R,200)),'revive',$.D([['via',c]]),y);
}
$.set($.ix(lang,i),'q1',null);
$.set($.ix(lang,i),'rv',q);
$.m_append(EVT,[y,i,'rev']);
}
rev=[];
}
for(let $t403=0,$t404=n;$t403<$t404;$t403++){c=$t403;o=$.b_sorted((()=>{const $r=[];for(let $t405=$.it($.m_items($.ix(MX,c))),$t406=0;$t406<$t405.length;$t406++){const $t407=$.u($t405[$t406]);const k=$t407[0];const v=$t407[1];if($.t($.ne(k,$.ix(cur,c)))){$r.push([v,k]);}}return $r;})(),null,true);
{const $t408=$.u(($.t(o)?$.ix(o,0):[0,(-1)]));v=$t408[0];k=$t408[1];}
s=($.b_round($.div(v,50))*5);
a=[($.t(s)?k:(-1)),s];
if($.t($.ne(($.t($.ix(B,c))?$.sl($.ix(B,c),(-2),null,null):[(-1),0]),a))){{const $t409=B,$t410=c;$.set($t409,$t410,$.iadd($.ix($t409,$t410),$.add([q],a)));}
}
}
for(let $t411=$.it(TW),$t412=0;$t412<$t411.length;$t412++){const $t413=$.u($t411[$t412]);t=$t413[0];_=$t413[1];todo=$.b_sorted((()=>{const $r=[];for(let $t414=0,$t415=n;$t414<$t415;$t414++){const c=$t414;if((($.ix($.ix(LOAN,t),c)==null)&&$.t($.le($.ix($.ix($.gk(H,'K'),t),c),y)))){$r.push(c);}}return $r;})(),((c)=>$.ix($.ix($.gk(H,'K'),t),c)),false);
for(let $t416=$.it(todo),$t417=0;$t417<$t416.length;$t417++){c=$t416[$t417];pr=(()=>{const $r=[];for(let $t418=$.it($.add($.b_list($.ix(adj,c)),(()=>{const $r=[];for(let $t420=$.it(sea),$t421=0;$t421<$t420.length;$t421++){const $t422=$.u($t420[$t421]);const a_=$t422[0];const b=$t422[1];if($.in(c,[a_,b])){$r.push(($.t($.eq(c,a_))?b:a_));}}return $r;})())),$t419=0;$t419<$t418.length;$t419++){const j=$t418[$t419];if(($.t($.ix($.ix(LOAN,t),j))&&$.t($.le($.ix($.ix($.gk(H,'K'),t),j),$.ix($.ix($.gk(H,'K'),t),c))))){$r.push(j);}}return $r;})();
if($.t(isH($.ix(W,c)))){j=$.b_mink((()=>{const $r=[];for(let $t423=$.it(pr),$t424=0;$t424<$t423.length;$t424++){const j=$t423[$t424];if($.t(isH($.ix(W,j)))){$r.push(j);}}return $r;})(),((j)=>$.ix($.ix($.gk(H,'K'),t),j)),null);
$.set($.ix(LOAN,t),c,['',q,((j!=null)?$.ix($.ix($.ix(LOAN,t),j),2):$.ix(cur,c)),((j!=null)?0:1)]);
}else if(($.t(pr)&&$.t($.gt($.m_random(R),0.02)))){j=$.b_mink(pr,((j)=>$.ix($.ix($.gk(H,'K'),t),j)));
{const $t425=$.u($.ix($.ix(LOAN,t),j));w0=$t425[0];q0=$t425[1];src=$t425[2];_=$t425[3];}
w=w0;
if(($.t(isH($.ix(W,j)))||!$.t(w))){w=adapt(spoken($.ix(TWC,t),($.t(isH($.ix(W,j)))?$.ix(W,j):H0)));
}else {for(let $t426=$.it($.b_range(0,$.b_len($.ix(CH,j)),2)),$t427=0;$t427<$t426.length;$t427++){k=$t426[$t427];if(($.t($.ge($.ix($.ix(CH,j),k),0))&&$.t($.gt($.ix($.ix(CH,j),$.add(k,1)),q0)))){w=app(w,$.ix($.ix(CH,j),k));
}
}
}
own_=($.t($t429=$.ne(src,$.ix(cur,c)))?($.t($t428=$.ne($.ix(cur,j),$.ix(cur,c)))?$.lt($.m_random(R),0.12):$t428):$t429);
$.set($.ix(LOAN,t),c,($.t(own_)?[coin(2),q,$.ix(cur,c),1]:[w,q,src,0]));
}else {$.set($.ix(LOAN,t),c,[coin(2),q,$.ix(cur,c),1]);
}

}
}
$.m_append(SN,(()=>{const $r=[];for(let $t430=0,$t431=n;$t430<$t431;$t430++){const c=$t430;$r.push((()=>{const $r=[];for(let $t432=0,$t433=12;$t432<$t433;$t432++){const k=$t432;$r.push([(!$.t(isH($.ix(W,c)))?$.ix(CON,k):$.ix($.ix(W,c),(3+k))),SR.segs(($.t(isH($.ix(W,c)))?adapt(spoken($.ix($.ix(W,c),(3+k)),$.ix(W,c))):$.ix($.ix(W,c),k)))]);}return $r;})());}return $r;})());
if((q===0||q===20||q===43||q===60||q===80)){$.set(SNAP,q,(()=>{const $r=[];for(let $t434=0,$t435=n;$t434<$t435;$t434++){const c=$t434;$r.push(($.t(isH($.ix(W,c)))?(()=>{const $r=[];for(let $t436=$.it($.sl($.ix(W,c),3,null,null)),$t437=0;$t437<$t436.length;$t437++){const x=$t436[$t437];$r.push(spoken(x,$.ix(W,c)));}return $r;})():$.b_list($.ix(W,c))));}return $r;})());
}
$.m_append(snapW,$.b_len($.b_set(cur)));
$.m_append(SHF,[$.b_sum((()=>{const $r=[];for(let $t438=0,$t439=n;$t438<$t439;$t438++){const c=$t438;for(let $t440=$.it($.b_range(0,$.b_len($.ix(CH,c)),2)),$t441=0;$t441<$t440.length;$t441++){const k=$t440[$t441];if($.t($.lt($.ix($.ix(CH,c),k),0))){$r.push(1);}}}return $r;})()),$.b_round($.div($.b_sum((()=>{const $r=[];for(let $t442=$.it(MX),$t443=0;$t443<$t442.length;$t443++){const c=$t443;const m=$t442[$t443];$r.push($.sub(1,$.div($.m_get(m,$.ix(cur,c),0),1000)));}return $r;})()),n),2)]);
}
undefined;
SF=$.D([[0,0],[1,0],[2,1],[3,2],[4,4],[5,3],[6,0]]);
SC=(()=>{const $r=[];for(let $t444=0,$t445=n;$t444<$t445;$t444++){const i=$t444;$r.push(($.in(i,hz)?4:$.ix(SF,$.gk($.ix(P,i),'y'))));}return $r;})();
HJ=(()=>{const $r=[];for(let $t446=0,$t447=n;$t446<$t447;$t446++){const i=$t446;if($.t($.eq($.gk($.ix(P,i),'y'),6))){$r.push(i);}}return $r;})();
STD=$.D([['y',(-225)],['id',16],['n','大衍統一字形']]);
std=(()=>{const $r=[];for(let $t448=0,$t449=n;$t448<$t449;$t448++){const c=$t448;if($.t($.eq($.ix($.ix(own,c),$.m_index(Y,(-140))),16))){$r.push(c);}}return $r;})();
HW=$.D([['y',1395],['n','扶嶼頒行環字'],['c',HJ]]);
UNIT=['word','abugida','phone','consonant','abugida','feature'];
RF=(()=>{const $r=[];for(let $t450=0,$t451=n;$t450<$t451;$t450++){const _=$t450;$r.push([]);}return $r;})();
GAP=[];
XS=scr.Scr($.D([['hw',HW],['sc',SC],['unit',UNIT]]),H,F0);
unit_=$.fn(function(c,y){return $.sl(XS.row(c,y),null,2,null);
},['c','y'],false);
school=$.fn(function(c,y){return $.add($.add($.add($.add(40,$.mul(100,used(6,c,y))),$.mul(250,used(9,c,y))),$.mul(300,used(11,c,y))),$.mul(200,used(13,c,y)));
},['c','y'],false);
refq=$.fn(function(c,q){let y,ad,pr,z;y=$.ix(Y,q);
ad=$.add(XS.adopts(c,y),(()=>{const $r=[];for(let $t452=$.it($.b_range(0,$.b_len($.ix(CH,c)),2)),$t453=0;$t453<$t452.length;$t453++){const k=$t452[$t453];if(($.t($.lt($.ix($.ix(CH,c),k),0))&&$.t($.le($.ix($.ix(CH,c),(k+1)),q)))){$r.push($.ix(Y,$.ix($.ix(CH,c),(k+1))));}}return $r;})());
pr=$.ix($.ix($.gk(H,'U'),6),c);
z=SR.ref_year(y,$.b_max(ad),($.t($.le(pr,y))?pr:null),$.ix(RF,c));
return $.b_maxk((()=>{const $r=[];for(let $t454=0,$t455=$.add(q,1);$t454<$t455;$t454++){const k=$t454;if($.t($.le($.ix(Y,k),z))){$r.push(k);}}return $r;})(),null,0);
},['c','q'],false);
for(let $t456=0,$t457=NQ;$t456<$t457;$t456++){q=$t456;y=$.ix(Y,q);
G=$.b_defaultdict($.b_list);
row=$.D([]);
for(let $t458=0,$t459=n;$t458<$t459;$t458++){c=$t458;if(!$.t(used(2,c,y))){continue;
}
{const $t460=$.u(unit_(c,y));f=$t460[0];u=$t460[1];}
g=SR.gap(u,$.ix($.ix(SN,refq(c,q)),c),$.ix($.ix(SN,q),c));
$.set(row,c,[u,g]);
$.m_append($.ixt(G,[($.t($t461=$.ix($.ix(own,c),q))?$t461:$.sub((-1),$.ix(cur,c))),f]),[c,g,used(6,c,y)]);
}
for(let $t462=$.it($.m_values(G)),$t463=0;$t463<$t462.length;$t463++){v=$t462[$t463];if(((()=>{for(let $t464=$.it(v),$t465=0;$t465<$t464.length;$t465++){const x=$t464[$t465];if(!$.t($.ix(x,2)))return false;}return true;})()&&$.t($.ge($.fd($.b_sum((()=>{const $r=[];for(let $t466=$.it(v),$t467=0;$t467<$t466.length;$t467++){const x=$t466[$t467];$r.push($.ix(x,1));}return $r;})()),$.b_len(v)),$.gk(SR.P,'REFORM')))&&$.t($.ge($.fd($.b_sum((()=>{const $r=[];for(let $t468=$.it(v),$t469=0;$t469<$t468.length;$t469++){const x=$t468[$t469];$r.push(school($.ix(x,0),y));}return $r;})()),$.b_len(v)),$.gk(SR.P,'SCHOOL'))))){for(let $t470=$.it(v),$t471=0;$t471<$t470.length;$t471++){x=$t470[$t471];$.m_append($.ix(RF,$.ix(x,0)),y);
$.set(row,$.ix(x,0),[$.ix($.ix(row,$.ix(x,0)),0),0]);
}
}
}
$.m_append(GAP,row);
}
_q=$.m_index(Y,1800);
_z=(()=>{const $r=[];for(let $t472=$.it(HN),$t473=0;$t473<$t472.length;$t473++){const c=$t472[$t473];if($.t(used(2,c,1800))){$r.push(c);}}return $r;})();
CF=$.add([$.b_len(_z)],(()=>{const $r=[];for(let $t474=$.it(['word','consonant','phone','syllable']),$t475=0;$t475<$t474.length;$t475++){const u=$t474[$t475];$r.push($.fd($.b_sum((()=>{const $r=[];for(let $t476=$.it(_z),$t477=0;$t477<$t476.length;$t477++){const c=$t476[$t477];$r.push(SR.gap(u,$.ix($.ix(SN,refq(c,_q)),c),$.ix($.ix(SN,_q),c)));}return $r;})()),$.b_len(_z)));}return $r;})());
MK_=$.b_list(TG.CAUSES);
REFM=[];
RIM=$.D([]);
refm=$.fn(function(d){let k;k=$.dumps(d,true);
if(!$.in(k,RIM)){$.set(RIM,k,$.b_len(REFM));
$.m_append(REFM,d);
}
return $.ix(RIM,k);
},['d'],false);
MVO=(()=>{const $r=[];for(let $t478=$.it(MV),$t479=0;$t479<$t478.length;$t479++){const m=$t478[$t479];$r.push((()=>{const $r=[];for(let $t480=$.it(m),$t481=0;$t481<$t480.length;$t481++){const e=$t480[$t481];$r.push([$.gk(e,'q'),$.gk(e,'year'),$.m_index(TG.KINDS,$.gk(e,'kind')),$.gk(e,'l'),$.gk(e,'o'),$.m_index(MK_,$.gk(e,'cause')),refm($.gk(e,'ref')),$.gk(e,'share'),$.gk(e,'since')]);}return $r;})());}return $r;})();
C=$.D([['cf',CF],['mv',MVO],['mc',(()=>{const $r=[];for(let $t482=$.it($.m_items(TG.CAUSES)),$t483=0;$t483<$t482.length;$t483++){const $t484=$.u($t482[$t483]);const k=$t484[0];const v=$t484[1];$r.push([k,$.ix(v,0)]);}return $r;})()],['mr',REFM],['sb',SUBS],['TP',TG.P],['pi',PI],['cr',(()=>{const $r=[];for(let $t485=0,$t486=n;$t485<$t486;$t485++){const c=$t485;$r.push($.m_join('',(()=>{const $r=[];for(let $t487=0,$t488=NQ;$t487<$t488;$t487++){const q=$t487;$r.push(String.fromCharCode((35+$.b_round((3*Math.log2($.max2(1,$.ix($.ix(CR,q),c))))))));}return $r;})()));}return $r;})()],['br',BR],['rf',RF],['unit',UNIT],['con',CON],['fam',FAMN],['proto',$.add([[]],$.sl(PROTO,1,null,null))],['F',F0],['rule',RULE],['lex',(()=>{const $r=[];for(let $t489=$.it(LEX),$t490=0;$t490<$t489.length;$t490++){const x=$t489[$t490];for(let $t491=$.it(x),$t492=0;$t492<$t491.length;$t492++){const v=$t491[$t492];$r.push(v);}}return $r;})()],['ch',CH],['lang',(()=>{const $r=[];for(let $t493=$.it(lang),$t494=0;$t494<$t493.length;$t494++){const l=$t493[$t494];$r.push($.dm($.dm($.D([['c',$.gk(l,'c')],['f',$.gk(l,'f')],['a',$.gk(l,'q0')],['b',$.gk(l,'q1')],['p',$.gk(l,'p')]]),($.in('rv',l)?$.D([['rv',$.gk(l,'rv')]]):$.D([])))));}return $r;})()],['L',L],['B',B],['tw',(()=>{const $r=[];for(let $t495=$.it(TW),$t496=0;$t496<$t495.length;$t496++){const $t497=$.u($t495[$t496]);const t=$t497[0];const w=$t497[1];$r.push([t,w]);}return $r;})()],['loan',(()=>{const $r=$.D();for(let $t498=$.it($.m_items(LOAN)),$t499=0;$t499<$t498.length;$t499++){const $t500=$.u($t498[$t499]);const t=$t500[0];const v=$t500[1];$r.set(t,$.D([['w',(()=>{const $r=[];for(let $t501=$.it(v),$t502=0;$t502<$t501.length;$t502++){const x=$t501[$t502];$r.push(($.t(x)?$.ix(x,0):''));}return $r;})()],['q',(()=>{const $r=[];for(let $t503=$.it(v),$t504=0;$t504<$t503.length;$t504++){const x=$t503[$t504];$r.push(($.t(x)?$.ix(x,1):0));}return $r;})()],['s',(()=>{const $r=[];for(let $t505=$.it(v),$t506=0;$t506<$t505.length;$t506++){const x=$t505[$t506];$r.push(($.t(x)?$.ix(x,2):(-1)));}return $r;})()],['o',(()=>{const $r=[];for(let $t507=$.it(v),$t508=0;$t508<$t507.length;$t508++){const x=$t507[$t508];$r.push(($.t(x)?$.ix(x,3):0));}return $r;})()]]));}return $r;})()],['sc',SC],['std',$.dm(STD,$.D([['c',std]]))],['hw',HW],['rev',(()=>{const $r=[];for(let $t509=$.it(EVT),$t510=0;$t510<$t509.length;$t510++){const $t511=$.u($t509[$t510]);const y=$t511[0];const i=$t511[1];const _=$t511[2];$r.push([y,i]);}return $r;})()],['written',$.b_sorted(written,null,false)]]);
if(((($X.main==='culture'?'__main__':'culture')==='__main__')&&!$.t($X.env.get('DRY')))){$X.jdump(C,$X.open($.add(P_,'culture.json'),'w'));
F_=(()=>{const $r=$.D();for(let $t512=$.it(HC),$t513=0;$t513<$t512.length;$t513++){const c=$t512[$t513];$r.set(c,[]);}return $r;})();
enc=((i)=>String.fromCharCode($.add($.add(40,i),($.t($.ge(i,52))?1:0))));
MX=[];
for(let $t514=$.it(STL),$t515=0;$t515<$t514.length;$t515++){const $t516=$.u($t514[$t515]);mask=$t516[0];X=$t516[1];row='';
for(let $t517=$.it(HC),$t518=0;$t518<$t517.length;$t518++){c=$t517[$t518];{const $t519=$.u(han.say($.ix(HK,c),mask,X));b=$t519[0];t=$t519[1];l=$t519[2];}
f=(''+$.fmt(l,'')+$.fmt(b,'')+'|'+$.fmt(t,''));
if(!$.in(f,$.ix(F_,c))){$.m_append($.ix(F_,c),f);
}
row=$.iadd(row,enc($.m_index($.ix(F_,c),f)));
}
$.m_append(MX,row);
}
J=$.D([['ch',$.m_join('',HC)],['f',(()=>{const $r=[];for(let $t520=$.it(HC),$t521=0;$t521<$t520.length;$t521++){const c=$t520[$t521];$r.push($.ix(F_,c));}return $r;})()],['m',MX],['st',(()=>{const $r=[];for(let $t522=$.it(STL),$t523=0;$t523<$t522.length;$t523++){const x=$t522[$t523];$r.push($.b_list(x));}return $r;})()],['s',HS],['lx',HLX],['oc',(()=>{const $r=[];for(let $t524=$.it(HC),$t525=0;$t525<$t524.length;$t525++){const c=$t524[$t525];$r.push(($.t($.at($.ix(HK,c),'o'))?$.gk($.at($.ix(HK,c),'o'),'raw'):''));}return $r;})()],['mc',(()=>{const $r=[];for(let $t526=$.it(HC),$t527=0;$t527<$t526.length;$t527++){const c=$t526[$t527];$r.push($.m_replace($.at($.ix(HK,c),'mraw'),'͡',''));}return $r;})()],['d',(()=>{const $r=[];for(let $t528=$.it(HC),$t529=0;$t529<$t528.length;$t529++){const c=$t528[$t529];$r.push((()=>{const $r=[];for(let $t530=$.it($.at($.ix(HK,c),'d')),$t531=0;$t531<$t530.length;$t531++){const x=$t530[$t531];$r.push(($.t(x)?$.ix(x,0):''));}return $r;})());}return $r;})()],['rule',(()=>{const $r=[];for(let $t532=$.it(han.RULES),$t533=0;$t533<$t532.length;$t533++){const x=$t532[$t533];$r.push($.b_list(x));}return $r;})()],['var',(()=>{const $r=[];for(let $t534=$.it(han.VAR),$t535=0;$t535<$t534.length;$t535++){const v=$t534[$t535];$r.push([$.ix(v,0),$.ix(v,1)]);}return $r;})()],['syn',(()=>{const $r=[];for(let $t536=$.it(han.SYN),$t537=0;$t537<$t536.length;$t537++){const x=$t536[$t537];$r.push($.ix(x,1));}return $r;})()],['ad',(()=>{const $r=[];for(let $t538=$.it(AD),$t539=0;$t539<$t538.length;$t539++){const x=$t538[$t539];$r.push($.b_list(x));}return $r;})()]]);
$X.jdump(J,$X.open($.add(P_,'han.json'),'w'));
undefined;
undefined;
}
say=$.fn(function(c,q){return $.ix($.ix(SNAP,q),c);
},['c','q'],false);
hat=$.fn(function(c,q){let v,i;v=(-1);
for(let $t540=$.it($.b_range(0,$.b_len($.ix(HS,c)),2)),$t541=0;$t541<$t540.length;$t541++){i=$t540[$t541];if($.t($.le($.ix($.ix(HS,c),i),q))){v=$.ix($.ix(HS,c),(i+1));
}
}
return v;
},['c','q'],false);
if((($X.main==='culture'?'__main__':'culture')==='__main__')){for(let $t542=$.it([500,1082,1500,1800,1914,2026,2100]),$t543=0;$t543<$t542.length;$t543++){y=$t542[$t543];q=$.b_max((()=>{const $r=[];for(let $t544=0,$t545=NQ;$t544<$t545;$t544++){const k=$t544;if($.t($.le($.ix(Y,k),y))){$r.push(k);}}return $r;})());
m=$.b_defaultdict($.b_list);
for(let $t546=$.it($.m_values($.ix(GAP,q))),$t547=0;$t547<$t546.length;$t547++){const $t548=$.u($t546[$t547]);u=$t548[0];g=$t548[1];$.m_append($.ix(m,u),g);
}
undefined;
}
undefined;
for(let $t549=$.it($.add([27,29,31,33,35],$.b_list($.b_range(38,101,6)))),$t550=0;$t550<$t549.length;$t550++){q=$t549[$t550];l=$.b_defaultdict($.b_int);
xs=$.b_Counter();
for(let $t551=$.it(HN),$t552=0;$t552<$t551.length;$t552++){c=$t551[$t552];v=(-1);
for(let $t553=$.it($.b_range(0,$.b_len($.ix(L,c)),2)),$t554=0;$t554<$t553.length;$t554++){i=$t553[$t554];if($.t($.le($.ix($.ix(L,c),i),q))){v=$.ix($.ix(L,c),$.add(i,1));
}
}
{const $t555=l,$t556=v;$.set($t555,$t556,$.iadd($.ix($t555,$t556),1));}
z=hat(c,q);
{const $t557=xs,$t558=($.t($.lt(z,0))?'外':($.t($.ge($.ix($.ix(STL,z),1),0))?$.ix($.ix(han.VAR,$.ix($.ix(STL,z),1)),0):('未'+$.b_str($.m_count($.b_bin($.and($.ix($.ix(STL,z),0),han.A_)),'1')))));$.set($t557,$t558,$.iadd($.ix($t557,$t558),1));}
}
undefined;
}
if($.t($X.env.get('DBG'))){for(let $t559=$.it(WAVE),$t560=0;$t560<$t559.length;$t560++){w=$t559[$t560];undefined;
}
}
for(let $t561=$.it([['瀾語系',HN],['其他語系',(()=>{const $r=[];for(let $t563=0,$t564=n;$t563<$t564;$t563++){const c=$t563;if($.t($.ix(F0,c))){$r.push(c);}}return $r;})()]]),$t562=0;$t562<$t561.length;$t562++){const $t565=$.u($t561[$t562]);nm=$t565[0];cs=$t565[1];for(let $t566=$.it([1082,1800]),$t567=0;$t567<$t566.length;$t567++){y=$t566[$t567];q=$.m_index(Y,y);
z=(()=>{const $r=[];for(let $t568=$.it(cs),$t569=0;$t569<$t568.length;$t569++){const c=$t568[$t569];if($.t(used(2,c,y))){$r.push(c);}}return $r;})();
undefined;
}
}
}
};
MODS['han']=($X,$)=>{'use strict';let HERE,SRC,RULES,RI,NA,A_,VAR,PROF,CON,SYN,FIX,clean_,norm,INI,cut,load,MCK,ocparse,Char,build,VOI,SON,isv,TN,asp,DV,initial,islab,coda,tone,old,say,n,cs,K,c,k,TT,BIG,x,v,a,b,t,bad,i,cd,I,C,eq,ok,ok2;let $t46,$t47,$t48;
$X.exp('han',{HERE:[()=>HERE,$v=>{HERE=$v}],SRC:[()=>SRC,$v=>{SRC=$v}],RULES:[()=>RULES,$v=>{RULES=$v}],RI:[()=>RI,$v=>{RI=$v}],NA:[()=>NA,$v=>{NA=$v}],A_:[()=>A_,$v=>{A_=$v}],VAR:[()=>VAR,$v=>{VAR=$v}],PROF:[()=>PROF,$v=>{PROF=$v}],CON:[()=>CON,$v=>{CON=$v}],SYN:[()=>SYN,$v=>{SYN=$v}],FIX:[()=>FIX,$v=>{FIX=$v}],clean_:[()=>clean_,$v=>{clean_=$v}],norm:[()=>norm,$v=>{norm=$v}],INI:[()=>INI,$v=>{INI=$v}],cut:[()=>cut,$v=>{cut=$v}],load:[()=>load,$v=>{load=$v}],MCK:[()=>MCK,$v=>{MCK=$v}],ocparse:[()=>ocparse,$v=>{ocparse=$v}],Char:[()=>Char,$v=>{Char=$v}],build:[()=>build,$v=>{build=$v}],VOI:[()=>VOI,$v=>{VOI=$v}],SON:[()=>SON,$v=>{SON=$v}],isv:[()=>isv,$v=>{isv=$v}],TN:[()=>TN,$v=>{TN=$v}],asp:[()=>asp,$v=>{asp=$v}],DV:[()=>DV,$v=>{DV=$v}],initial:[()=>initial,$v=>{initial=$v}],islab:[()=>islab,$v=>{islab=$v}],coda:[()=>coda,$v=>{coda=$v}],tone:[()=>tone,$v=>{tone=$v}],old:[()=>old,$v=>{old=$v}],say:[()=>say,$v=>{say=$v}],n:[()=>n,$v=>{n=$v}],cs:[()=>cs,$v=>{cs=$v}],K:[()=>K,$v=>{K=$v}],c:[()=>c,$v=>{c=$v}],k:[()=>k,$v=>{k=$v}],TT:[()=>TT,$v=>{TT=$v}],BIG:[()=>BIG,$v=>{BIG=$v}],x:[()=>x,$v=>{x=$v}],v:[()=>v,$v=>{v=$v}],a:[()=>a,$v=>{a=$v}],b:[()=>b,$v=>{b=$v}],t:[()=>t,$v=>{t=$v}],bad:[()=>bad,$v=>{bad=$v}],i:[()=>i,$v=>{i=$v}],cd:[()=>cd,$v=>{cd=$v}],I:[()=>I,$v=>{I=$v}],C:[()=>C,$v=>{C=$v}],eq:[()=>eq,$v=>{eq=$v}],ok:[()=>ok,$v=>{ok=$v}],ok2:[()=>ok2,$v=>{ok2=$v}]});

HERE=$X.dirname($X.abspath('/han.py'));
SRC=$.add(HERE,'/han_src/');
RULES=[['pre','前綴脫落',(-420),'字首的小音節和前置輔音掉了','上古'],['lat','邊音變塞音',(-300),'咽化的 l 變 d、清的 l 變 th；不咽化的 l 變 y','上古'],['uvu','小舌音前移',(-200),'q 變喉塞音，qh 變 h 類，ɢ 變濁擦音','上古'],['fr','韻尾 -r 消失',(-100),'多半變 -n，有的地方變 -j','上古'],['r','r 變 l',60,'單獨的 r 變成 l；夾在中間的 r 讓聲母捲起來','上古'],['pal','舌音顎化',120,'三等的 t、k 一類變成 tɕ 一類','上古'],['phar','咽化消失，韻母分家',200,'原本咽化的字元音變低，不咽化的字多出 j 介音','上古'],['tone','聲調出現',330,'喉塞尾變上聲，-s 尾變去聲，塞音尾成為入聲','上古'],['lab','輕唇化',760,'後面有 j 又帶圓唇的 p、ph、b、m 變成 f、v 一類','中古'],['split','平分陰陽',850,'聲母清濁把每個調分成兩個','中古'],['voi','濁音清化',930,'b、d、g 一類濁聲母變清；送不送氣各地不同','中古'],['zhi','知章莊合流',1000,'三組舌尖後和舌面塞擦音併成一組','中古'],['sq','濁上歸去',1010,'濁聲母的上聲字改讀去聲','中古'],['stop','入聲弱化',1080,'-p、-t、-k 三種尾併成喉塞音','近代'],['drop','入聲消失',1280,'喉塞尾也沒了，入聲字分到別的調','近代'],['ng','疑影母脫落',1320,'字首的 ŋ 和喉塞音沒了','近代'],['ri','日母捲舌',1400,'ɲ 變成 ʐ','近代'],['m','-m 併入 -n',1560,'閉口韻消失','近代'],['wei','微母變 w',1620,'由 m 變來的 v 變成 w','近代'],['ji','見系顎化',1700,'i、y 前的 k、kh、h 變成 tɕ 一類','近代']];
RI=(()=>{const $r=$.D();for(let $t1=$.it(RULES),$t2=0;$t2<$t1.length;$t2++){const i=$t2;const r=$t1[$t2];$r.set($.ix(r,0),i);}return $r;})();
NA=8;
A_=($.shl(1,NA)-1);
VAR=[['官','官話','Mandarin',1130,'n','split voi zhi sq lab stop drop ng ri m wei ji'],['晉','晉語','Jin',1250,'n','split voi zhi sq lab stop ri m wei ji'],['吳','吳語','Wu',980,'s','split zhi sq lab stop m ji'],['湘','湘語','Xiang',1020,'s','split voi zhi sq lab stop drop ri m wei ji'],['贛','贛語','Gan',1000,'s','split voi zhi sq lab stop m ji'],['客','客家話','Hakka',1100,'s','split voi zhi lab'],['粵','粵語','Cantonese',960,'s','split voi zhi lab ng'],['閩','閩語','Hokkien',560,'s','split voi']];
PROF=(()=>{const $r=[];for(let $t3=$.it(VAR),$t4=0;$t4<$t3.length;$t4++){const v=$t3[$t4];$r.push($.b_sum((()=>{const $r=[];for(let $t5=$.it($.m_split($.ix(v,5))),$t6=0;$t6<$t5.length;$t6++){const x=$t5[$t6];$r.push($.shl(1,$.ix(RI,x)));}return $r;})()));}return $r;})();
CON=['水','山','河','城','雨','人','田','日','火','雲','母','路'];
SYN=[[0,'川',(-700)],[1,'嶺',300],[2,'江',(-600)],[3,'邑',(-900)],[5,'儂',500],[7,'太陽',1200],[10,'娘',700],[11,'道',(-600)],[9,'霧',900]];
FIX=$.D([['望',['mjwaŋ³',null]],['車',['t͡ɕʰæ¹',null]],['出',['t͡ɕʰwit⁴',null]],['不',['pjut⁴',null]],['冷',['læŋ²',null]]]);
clean_=$.maketrans('','','̞̱̠̘̙͘͡');
norm=$.fn(function(s){s=$.ix($.m_split(s,'/'),0);
s=$.m_replace($.unicodedata.normalize('NFC',$.m_translate(s,clean_)),'̥','');
s=$.re.sub('([ptkc])ʰx','\\1ʰ',s);
s=$.m_replace($.m_replace(s,'ĩ̯','j'),'ũ̯','w');
s=$.re.sub('i̯(?=[^˥˦˧˨˩ⁿptkʔmnŋ]*[aeiouyɑɐəɛɔœɤøɵæɪʊʏɒɨɯ])','j',s);
s=$.re.sub('u̯(?=.*[aeiouyɑɐəɛɔœɤøɵæɪʊʏɒɨɯ])','w',s);
s=$.m_replace(s,'y̯','ɥ');
return $.m_replace($.m_replace($.m_replace(s,'i̯','i'),'u̯','u'),'ʷ̩','');
},['s'],false);
INI=['pʰ','p','b','mb','m','f','v','ɸ','ʋ','tɕʰ','tɕ','dʑ','ʈʂʰ','ʈʂ','ɖʐ','tsʰ','ts','dz','tʂʰ','tʂ','dʐ','tʃʰ','tʃ','dʒ','ʈʰ','ʈ','ɖ','ɳ','ɲ','tʰ','t','d','n','l','kʰ','k','ɡ','g','ŋ','ɕ','ʑ','ʂ','ʐ','ʃ','ʒ','s','z','x','ɣ','h','ɦ','ʔ'];
INI=$.b_sorted($.b_set(INI),$.b_len,true);
cut=$.fn(function(s,mc=false){let i,g;let $t9;i=(()=>{for(let $t7=$.it(INI),$t8=0;$t8<$t7.length;$t8++){const x=$t7[$t8];if(($.t($.m_startswith(s,x))&&!($.sl(s,$.b_len(x),($.b_len(x)+1),null)==='̩'))){return x;}}return '';})();
s=$.sl(s,$.b_len(i),null,null);
g=$.re.match('^(.*?)(ŋʷ|kʷ|[ptkmnŋɲʔ])?([¹²³⁴˥˦˧˨˩]*)$',s);
return [i,$.m_group(g,1),($.t($t9=$.m_group(g,2))?$t9:''),$.m_group(g,3)];
},['s','mc'],false);
load=$.fn(function(){let W,r,O;W=$.D([]);
for(let $t10=$.it($.csv.DictReader($X.open($.add(SRC,'wikihan-ipa.tsv'),'r'),'	')),$t11=0;$t11<$t10.length;$t11++){r=$t10[$t11];$.m_append($.m_setdefault(W,$.gk(r,'Character'),[]),r);
}
O=$.D([]);
for(let $t12=$.it($.csv.reader($X.open($.add(SRC,'BaxterSagartOC2015-10-13.tsv'),'r'),'	')),$t13=0;$t13<$t12.length;$t13++){r=$t12[$t13];$.m_append($.m_setdefault(O,$.ix(r,0),[]),r);
}
return [W,O];
},[],false);
MCK='Middle Chinese (Baxter and Sagart 2014)';
ocparse=$.fn(function(s){let raw,t,q,pre,g,c,p1,w,p2,r,v,cd;raw=$.ix($.m_split($.m_strip($.ix($.m_split(s,' ('),0)),' '),0);
t=$.m_replace($.m_replace($.m_replace($.re.sub('[\\[\\]*]','',raw),'(r)','r'),'(',''),')','');
q=$.m_endswith(t,'-s');
t=($.t(q)?$.sl(t,null,(-2),null):t);
pre='';
g=$.re.match('^(.*[.\\-])(.+)$',t);
if($.t(g)){{const $t14=$.m_group(g,1),$t15=$.m_group(g,2);pre=$t14;t=$t15;}
}
g=$.re.match('^([^aeiouəɨA]*?)(ˤ?)(ʷ?)(ˤ?)(r?)([aeiouəɨA]+)(.*)$',t);
if(!$.t(g)){return null;
}
{const $t16=$.u($.m_groups(g));c=$t16[0];p1=$t16[1];w=$t16[2];p2=$t16[3];r=$t16[4];v=$t16[5];cd=$t16[6];}
if(((c==='')&&$.t(r))){{const $t17='r',$t18='';c=$t17;r=$t18;}
}
if($.in($.m_rstrip(pre,'.-'),['C','Cə'])){pre='';
}
return $.D([['raw',$.add('*',$.m_lstrip(raw,'*'))],['pre',$.m_replace(pre,'-','.')],['c',c],['ph',($.t(p1)||$.t(p2))],['w',$.t(w)],['r',$.t(r)],['v',v],['cd',cd],['s',q]]);
},['s'],false);
{class Char$c{}Char=(...a)=>new Char$c(...a);}
build=$.fn(function(chars){let W,O,out,ch,k,ws,m,v,x,oc,mm;let $t24,$t25,$t27,$t28;{const $t19=$.u(load());W=$t19[0];O=$t19[1];}
out=$.D([]);
for(let $t20=$.it(chars),$t21=0;$t21<$t20.length;$t21++){ch=$t20[$t21];k=Char();
k.ch=ch;
ws=$.m_get(W,ch);
if(!$.t(ws)){continue;
}
ws=$.b_sorted(ws,((r)=>($.ix(r,MCK)==='-')),false);
if(($.ix($.ix(ws,0),MCK)==='-')){if(!(()=>{for(let $t22=$.it(ws),$t23=0;$t23<$t22.length;$t23++){const r=$t22[$t23];if(($.gk(r,'Mandarin')!=='-'))return true;}return false;})()){continue;
}
$.set(ws,0,$.dm($.ix(ws,0),$.D([[MCK,'?']])));
}
m=($.t($t24=($.t($t25=$.m_get(FIX,ch))?$.ix($.ix(FIX,ch),0):$t25))?$t24:$.ix($.ix(ws,0),MCK));
k.mraw=m;
m=$.m_replace(m,'͡','');
{const $t26=$.u(cut(m));k.mi=$t26[0];k.mf=$t26[1];k.mc=$t26[2];k.mt=$t26[3];}
k.mt=$.add($.m_index('¹²³⁴',$.at(k,'mt')),1);
k.mg=($.t($t27=($.t($t28=$.m_startswith($.at(k,'mf'),['j','w']))?$.in('j',$.sl($.at(k,'mf'),null,2,null)):$t28))?$t27:$.t($.re.match('^[jiɨ]',$.at(k,'mf'))));
k.d=[];
for(let $t29=$.it(VAR),$t30=0;$t30<$t29.length;$t30++){v=$t29[$t30];x=(()=>{for(let $t31=$.it(ws),$t32=0;$t32<$t31.length;$t32++){const r=$t31[$t32];if(($.ix(r,$.ix(v,2))!=='-')){return $.ix(r,$.ix(v,2));}}return null;})();
x=($.t(x)?norm(x):null);
$.m_append($.at(k,'d'),($.t(x)?$.add([x],cut(x)):null));
}
oc=(()=>{const $r=[];for(let $t33=$.it($.m_get(O,ch,[])),$t34=0;$t34<$t33.length;$t34++){const r=$t33[$t34];if($.t($.m_strip($.ix(r,4)))){$r.push(r);}}return $r;})();
mm=$.re.sub('[¹²³⁴]','',m);
k.o=($.t(oc)?ocparse($.ix($.ix(oc,0),4)):null);
$.set(out,ch,k);
}
return out;
},['chars'],false);
VOI=$.m_split('b d ɡ g ɖ ɳ dz dʑ ɖʐ dʐ dʒ z ʑ ʐ ʒ ɣ ɦ v');
SON=$.m_split('m n ŋ ɲ ɳ l j w ʋ');
isv=$.fn(function(k){return ($.in($.at(k,'mi'),VOI)||$.in($.at(k,'mi'),SON)||($.at(k,'mi')===''));
},['k'],false);
TN=['','平','上','去','入'];
asp=$.fn(function(k,X){X=($.t($.ge(X,0))?$.ix($.ix(VAR,X),0):'官');
if($.in(X,'客贛')){return true;
}
if($.in(X,'湘閩吳')){return false;
}
if((X==='粵')){return $.in($.at(k,'mt'),[1,2]);
}
return $.eq($.at(k,'mt'),1);
},['k','X'],false);
DV=$.D([['b','p'],['d','t'],['ɡ','k'],['g','k'],['ɖ','ʈ'],['dz','ts'],['dʑ','tɕ'],['ɖʐ','ʈʂ'],['dʐ','tʂ'],['dʒ','tʃ'],['v','f'],['z','s'],['ʑ','ɕ'],['ʐ','ʂ'],['ʒ','ʃ'],['ɣ','x']]);
initial=$.fn(function(k,mask,X,rh){let on,i,Xn,a,g;on=((n)=>$.and($.shr(mask,$.ix(RI,n)),1));
i=$.at(k,'mi');
Xn=($.t($.ge(X,0))?$.ix($.ix(VAR,X),0):'');
if(($.t(on('lab'))&&$.t(islab(k)))){i=$.ix($.D([['p','f'],['pʰ','f'],['b','v'],['m','ʋ']]),i);
}
if((i==='ʋ')){if($.t(on('wei'))){i='w';
}else if(((Xn==='吳'||Xn==='粵'||Xn==='客'||Xn==='贛')&&$.t($.ge(X,0)))){i=($.in(Xn,'吳粵')?'m':'v');
}

}
if(((i==='dʑ')&&$.t($.ne($.at(k,'mt'),1))&&$.t(on('zhi')))){i='ʑ';
}
if(($.t(on('voi'))&&$.in(i,DV))){a=(!(i==='v'||i==='z'||i==='ʑ'||i==='ʐ'||i==='ʒ'||i==='ɣ')?asp(k,X):false);
i=$.add($.ix(DV,i),($.t(a)?'ʰ':''));
}
if($.t(on('zhi'))){g=$.re.match('^(ʈʂ|ʈ|tɕ|tʃ|tʂ)(ʰ?)$',i);
if($.t(g)){i=$.add('tʂ',$.m_group(g,2));
}else if((i==='ɕ'||i==='ʃ')){i='ʂ';
}else if($.t($.re.match('^(ɖʐ|ɖ|dʑ|dʐ|dʒ)$',i))){i='dʐ';
}else if((i==='ʑ'||i==='ʒ')){i='ʐ';
}



if((i==='ɳ')){i='n';
}
if((Xn==='吳'||Xn==='粵'||Xn==='客'||Xn==='贛'||Xn==='晉')){i=$.m_replace($.m_replace(i,'ʂ','s'),'ʐ','z');
}
if(((Xn==='吳')&&(i==='dz'))){i='z';
}
}
if(((i==='ɲ')&&$.t(on('ri')))){i='ʐ';
}
if(($.t(on('ng'))&&(i==='ŋ'||i==='ʔ'))){i='';
}
if(($.t($.ge(X,0))&&(i==='ʔ'))){i='';
}
if((($.at(k,'mi')==='ɣ')&&$.t($.at(k,'mg'))&&($.t(on('voi'))||$.t(on('ng'))))){i=((Xn==='吳')?'ɦ':'');
}
if(($.t(on('ji'))&&$.t($.re.match('^[jiyɥɪ]',rh)))){i=$.m_get($.D([['k','tɕ'],['kʰ','tɕʰ'],['x','ɕ'],['ts','tɕ'],['tsʰ','tɕʰ'],['s','ɕ'],['ɡ','dʑ'],['g','dʑ'],['z','ʑ'],['dz','dʑ']]),i,i);
}
if(((Xn==='吳')&&(i==='ɣ'||i==='')&&$.t(isv(k)))){i='ɦ';
}
if(((Xn==='吳'||Xn==='湘'||Xn==='贛'||Xn==='客')&&(i==='ŋ'||i==='n')&&$.t($.re.match('^[jiyɥɪ]',rh)))){i='ɲ';
}
if(((Xn==='粵'||Xn==='客'||Xn==='閩')&&(i==='x'))){i='h';
}
if((Xn==='粵')){if(((i==='kʰ')&&($.at(k,'mi')==='kʰ'))){i='h';
}
if(((i==='ɲ')||((i==='ŋ')&&$.t($.re.match('^[jiyɥɪ]',rh))))){i='';
}
if(((i==='h')&&($.at(k,'mi')==='ɣ')&&$.t($.re.match('^[wujy]',rh)))){i='';
}
}
if(((Xn==='客')&&(i==='h')&&$.t($.m_startswith($.at(k,'mf'),'w')))){i='f';
}
if((Xn==='閩')){i=$.m_get($.D([['m','b'],['ɳ','l'],['n','l'],['ŋ','g'],['ɲ','dʑ']]),i,i);
i=$.m_replace($.m_replace($.m_replace($.m_replace(i,'ʈʂ','ts'),'ʈ','t'),'ʂ','s'),'tʃ','ts');
}
if((((Xn==='晉')&&(i==='ŋ'))||((Xn==='湘')&&(i==='ŋ')&&$.t($.re.match('^[jiyɥɪwu]',rh))))){i='';
}
return i;
},['k','mask','X','rh'],false);
islab=$.fn(function(k){return ($.in($.at(k,'mi'),['p','pʰ','b','m'])&&$.t($.re.match('^(jw|ju)',$.at(k,'mf')))&&!$.t($.re.search('[æeɛi]',$.at(k,'mf')))&&!(($.at(k,'mi')==='m')&&$.in($.at(k,'mc'),['ŋʷ','kʷ'])));
},['k'],false);
coda=$.fn(function(k,mask){let on,c;on=((n)=>$.and($.shr(mask,$.ix(RI,n)),1));
c=$.at(k,'mc');
if(((c==='p'||c==='t'||c==='k'||c==='kʷ')&&$.t(on('stop')))){c='ʔ';
}
if(((c==='ʔ')&&$.t(on('drop')))){c='';
}
if(((c==='m')&&$.t(on('m')))){c='n';
}
return ($.t($.and($.shr(mask,$.gk(RI,'split')),1))?$.m_replace(c,'ʷ',''):c);
},['k','mask'],false);
tone=$.fn(function(k,mask){let on,t,v;on=((n)=>$.and($.shr(mask,$.ix(RI,n)),1));
t=$.at(k,'mt');
v=isv(k);
if(($.t($.eq(t,2))&&$.t(on('sq'))&&$.in($.at(k,'mi'),VOI))){t=3;
}
return ($.t(on('split'))?$.add(($.t(v)?'陽':'陰'),$.ix(TN,t)):$.ix(TN,t));
},['k','mask'],false);
old=$.fn(function(k,mask){let o,on,rounded,c,need,pre,ph,r,i,ph_,v,cd,gl,rh,mc,body,tl;o=$.at(k,'o');
on=((n)=>$.and($.shr(mask,$.ix(RI,n)),1));
rounded=($.t($.gk(o,'w'))?'ʷ':'');
c=$.gk(o,'c');
need=[];
if($.t($.gk(o,'pre'))){$.m_append(need,'pre');
}
if($.t($.re.match('^l̥?$',c))){$.m_append(need,'lat');
}
if($.t($.re.match('^(q|ɢ)',c))){$.m_append(need,'uvu');
}
if(((c==='r'||c==='r̥')||$.t($.gk(o,'r')))){$.m_append(need,'r');
}
if((!$.t($.gk(o,'ph'))&&$.in($.at(k,'mi'),['tɕ','tɕʰ','dʑ','ɕ','ʑ','ɲ']))){$.m_append(need,'pal');
}
pre=($.t(on('pre'))?'':$.gk(o,'pre'));
ph=(($.t($.gk(o,'ph'))&&!$.t(on('phar')))?'ˤ':'');
r=(($.t($.gk(o,'r'))&&!$.t(on('r')))?'r':'');
if(((()=>{for(let $t35=$.it(need),$t36=0;$t36<$t35.length;$t36++){const n=$t35[$t36];if(!$.t(on(n)))return false;}return true;})()&&($.t(need)||$.t(on('phar'))))){i=$.at(k,'mi');
ph_=($.t(on('phar'))?'':ph);
i=$.add(i,ph_);
rounded=($.t(on('phar'))?'':rounded);
r='';
}else {i=c;
if($.t(on('lat'))){i=$.m_get($.D([['l̥',($.t($.gk(o,'ph'))?'tʰ':'ɕ')],['l',($.t($.gk(o,'ph'))?'d':'j')]]),i,i);
}
if($.t(on('uvu'))){i=$.m_get($.D([['q','ʔ'],['qʰ','x'],['ɢ','ɣ']]),i,i);
}
if($.t(on('r'))){i=$.m_get($.D([['r','l'],['r̥','x']]),i,i);
}
if(($.t(on('pal'))&&!$.t($.gk(o,'ph'))&&$.in($.at(k,'mi'),['tɕ','tɕʰ','dʑ','ɕ','ʑ','ɲ']))){i=$.at(k,'mi');
}
i=$.iadd(i,ph);
}
v=$.m_replace($.gk(o,'v'),'A','a');
cd=$.m_replace($.gk(o,'cd'),'ʔ','');
gl=($.in('ʔ',$.gk(o,'cd'))?'ʔ':'');
if(($.t($.m_endswith(cd,'r'))&&$.t(on('fr')))){cd=$.add($.sl(cd,null,(-1),null),(($.at(k,'mc')==='n')?'n':'j'));
}
if($.t(on('phar'))){rh=$.at(k,'mf');
mc=$.at(k,'mc');
if($.t($.m_endswith(cd,'r'))){mc='r';
}
body=$.add(rh,mc);
rounded='';
if(($.t(rounded)&&$.t($.m_startswith(rh,'w')))){body=$.add($.sl(rh,1,null,null),mc);
}
}else {body=$.add($.add(r,v),cd);
}
tl='';
if($.t(on('tone'))){tl=$.ix(TN,$.at(k,'mt'));
}else {body=$.iadd(body,$.add(gl,($.t($.gk(o,'s'))?'s':'')));
}
return [$.add($.add($.add(pre,i),rounded),body),tl];
},['k','mask'],false);
say=$.fn(function(k,mask,X){let b,t,full,rh,m,i,nas,cd;if(($.t($.lt(X,0))||(($.ix($.ix(VAR,X),0)==='閩')&&$.t($.ne($.and(mask,A_),A_))&&!$.t($.ix($.at(k,'d'),X))))){if($.t($.ne($.and(mask,A_),A_))){if(!$.t($.at(k,'o'))){return [$.add($.add($.at(k,'mi'),$.at(k,'mf')),$.at(k,'mc')),$.ix(TN,$.at(k,'mt')),9];
}
{const $t37=$.u(old(k,mask));b=$t37[0];t=$t37[1];}
return [b,t,0];
}
}
if(($.t($.ge(X,0))&&$.t($.ix($.at(k,'d'),X)))){full=$.ix(PROF,X);
if($.t($.eq($.and(mask,full),full))){return [$.ix($.ix($.at(k,'d'),X),0),'',3];
}
rh=$.ix($.ix($.at(k,'d'),X),2);
m=$.or(mask,A_);
i=initial(k,m,X,rh);
if((((i==='w'||i==='ʋ'||i==='v'||i==='m')&&$.t(islab(k))&&($.sl(rh,null,1,null)==='w'))||((i==='w')&&($.sl(rh,null,1,null)==='u')))){i=((i!=='w')?i:'');
rh=(!$.t(i)?rh:$.sl(rh,1,null,null));
}
nas=$.in('̃',$.unicodedata.normalize('NFD',rh));
cd=($.t($.at(k,'mc'))?coda(k,m):$.ix($.ix($.at(k,'d'),X),3));
return [$.add($.add(i,rh),(($.t(nas)&&(cd==='n'||cd==='ŋ'||cd==='m'))?'':cd)),tone(k,m),2];
}
rh=$.at(k,'mf');
i=initial(k,mask,(-1),rh);
if((i==='f'||i==='v'||i==='ʋ'||i==='w')){rh=$.re.sub('^jw?','',rh);
}
return [$.add($.add(i,rh),coda(k,mask)),tone(k,mask),1];
},['k','mask','X'],false);
if((($X.main==='han'?'__main__':'han')==='__main__')){n=$X.jload($X.open($.add(HERE,'/need.json'),'r'));
cs=$.b_sorted($.b_set(($.m_join('',$.m_values(n))+'川嶺江邑儂太陽娘道霧車')),null,false);
K=build(cs);
undefined;
for(let $t38=$.it('水山河城雨人田日火雲母路鐵紙藥電網車'),$t39=0;$t39<$t38.length;$t39++){c=$t38[$t39];k=$.ix(K,c);
undefined;
}
TT=[0,0,0];
BIG=$.D([]);
for(let $t40=$.it(VAR),$t41=0;$t41<$t40.length;$t41++){x=$t41;v=$t40[$t41];{const $t42=0;a=$t42;b=$t42;t=$t42;}
bad=[];
for(let $t43=$.it($.m_items(K)),$t44=0;$t44<$t43.length;$t44++){const $t45=$.u($t43[$t44]);c=$t45[0];k=$t45[1];if(!$.t($.ix($.at(k,'d'),x))){continue;
}
t=(t+1);
i=initial(k,$.or(A_,$.ix(PROF,x)),x,$.ix($.ix($.at(k,'d'),x),2));
cd=coda(k,$.or(A_,$.ix(PROF,x)));
I=$.ix($.ix($.at(k,'d'),x),1);
C=$.ix($.ix($.at(k,'d'),x),3);
eq=((p,q)=>$.eq($.m_replace($.m_replace($.m_replace($.m_replace(p,'ʈʂ','tʂ'),'h','x'),'w',''),'g','ɡ'),$.m_replace($.m_replace($.m_replace($.m_replace(q,'ʈʂ','tʂ'),'h','x'),'w',''),'g','ɡ')));
ok=eq(i,I);
a=$.iadd(a,ok);
ok2=($.t($t46=$.eq(cd,C))?$t46:($.in(cd,'nŋ')&&(C==='n'||C==='ŋ'||C==='ɲ'||C==='')));
b=$.iadd(b,ok2);
if(!$.t(ok)){$.m_append(bad,(''+$.fmt(c,'')+$.fmt(($.t($t47=i)?$t47:'∅'),'')+'≠'+$.fmt(($.t($t48=I)?$t48:'∅'),'')));
}
}
{const $t49=TT,$t50=0;$.set($t49,$t50,$.iadd($.ix($t49,$t50),a));}
{const $t51=TT,$t52=1;$.set($t51,$t52,$.iadd($.ix($t51,$t52),b));}
{const $t53=TT,$t54=2;$.set($t53,$t54,$.iadd($.ix($t53,$t54),t));}
undefined;
}
undefined;
bad=(()=>{const $r=[];for(let $t55=$.it($.m_items(K)),$t56=0;$t56<$t55.length;$t56++){const $t57=$.u($t55[$t56]);const c=$t57[0];const k=$t57[1];if(($.t($.at(k,'o'))&&$.t(($.m_join('',$.ix(say(k,A_,(-1)),0))!==$.add($.add($.at(k,'mi'),$.re.sub('^jw?','',$.at(k,'mf'))),$.at(k,'mc'))))&&$.t($.ne($.ix(say(k,A_,(-1)),0),$.add($.add($.at(k,'mi'),$.at(k,'mf')),$.at(k,'mc')))))){$r.push(c);}}return $r;})();
undefined;
}
};
MODS['scr']=($X,$)=>{'use strict';let HERE_,SR,P_,Scr;
$X.exp('scr',{HERE_:[()=>HERE_,$v=>{HERE_=$v}],SR:[()=>SR,$v=>{SR=$v}],P_:[()=>P_,$v=>{P_=$v}],Scr:[()=>Scr,$v=>{Scr=$v}]});

HERE_=$X.dirname($X.abspath('/scr.py'));

SR=$X.imp('script_rules_candidate');
P_=$X.env.get('PAGE','../page/');
{class Scr$c{constructor(C,H,F,turn=true){const s=this;let f;f=$.add(P_,'turn.json');
{const $t1=C,$t2=H,$t3=F;s.C=$t1;s.H=$t2;s.F=$t3;}
s.T=(($.t(turn)&&$.t($X.exists(f))&&!$.t($X.env.get('NOTURN')))?$X.jload($X.open(f,'r')):null);
s.hw=$.b_set($.gk($.gk(C,'hw'),'c'));
}
row(c,y){const s=this;let r,x,a,f;let $t6;if($.t(s.T)){r=null;
if(!$.t($.ix($.gk(s.T,'sw'),c))){return [$.ix($.gk($.at(s,'C'),'sc'),c),$.ix($.gk($.at(s,'C'),'unit'),$.ix($.gk($.at(s,'C'),'sc'),c)),9999];
}
for(let $t4=$.it($.ix($.gk(s.T,'sw'),c)),$t5=0;$t5<$t4.length;$t5++){x=$t4[$t5];if($.t($.le($.ix(x,0),y))){r=x;
}
}
r=($.t($t6=r)?$t6:$.ix($.ix($.gk(s.T,'sw'),c),0));
return [$.ix(r,1),$.ix($.gk(s.T,'unit'),$.ix(r,2)),$.ix(r,0)];
}
a=$.ix($.ix($.gk($.at(s,'H'),'U'),2),c);
f=($.in(c,$.at(s,'hw'))?($.t($.ge(y,$.gk($.gk($.at(s,'C'),'hw'),'y')))?5:0):$.ix($.gk($.at(s,'C'),'sc'),c));
return [f,($.t($.eq(f,0))?SR.adopt_unit('word',$.eq($.ix($.at(s,'F'),c),0),$.sub(y,a)):$.ix($.gk($.at(s,'C'),'unit'),f)),($.t($.eq(f,5))?$.gk($.gk($.at(s,'C'),'hw'),'y'):a)];
}
fam(c,y){const s=this;return $.ix(s.row(c,y),0);
}
unit(c,y){const s=this;return $.ix(s.row(c,y),1);
}
adopts(c,y){const s=this;let f,u,a,o;let $t7,$t10,$t14;if($.t(s.T)){return ($.t($t10=(()=>{const $r=[];for(let $t11=$.it($.ix($.gk(s.T,'sw'),c)),$t12=0;$t12<$t11.length;$t12++){const x=$t11[$t12];if($.t($.le($.ix(x,0),y))){$r.push($.ix(x,0));}}return $r;})())?$t10:($.t($t7=$.sl((()=>{const $r=[];for(let $t8=$.it($.ix($.gk(s.T,'sw'),c)),$t9=0;$t9<$t8.length;$t9++){const x=$t8[$t9];$r.push($.ix(x,0));}return $r;})(),null,1,null))?$t7:[9999]));
}
{const $t13=$.u(s.row(c,y));f=$t13[0];u=$t13[1];a=$t13[2];}
o=[$.ix($.ix($.gk($.at(s,'H'),'U'),2),c),a];
if((u==='syllable')){$.m_append(o,$.add($.ix($.ix($.gk($.at(s,'H'),'U'),2),c),$.gk(SR.P,'REBUS')));
}
return ($.t($t14=(()=>{const $r=[];for(let $t15=$.it(o),$t16=0;$t16<$t15.length;$t16++){const x=$t15[$t16];if($.t($.le(x,y))){$r.push(x);}}return $r;})())?$t14:$.sl(o,null,1,null));
}
}$.fn(Scr$c.prototype.row,['c','y'],false);$.fn(Scr$c.prototype.fam,['c','y'],false);$.fn(Scr$c.prototype.unit,['c','y'],false);$.fn(Scr$c.prototype.adopts,['c','y'],false);Scr=(...a)=>new Scr$c(...a);}
};
MODS['turn']=($X,$)=>{'use strict';let HERE_,FL,SR,TR,DL,P_,rd,D,H,C,G,L,P,n,Y,NQ,F,used,UN,STEP,own,c,o,v,j,cur,q,cap,rle,LG,FQ_,_e,EC,NOLEAGUE,lge,school,NF,ORI,SEAT,faith,U0,HWc,HWy,NOWAR,TECH,run,VCZ,VK,BORN,BOOK,RULED,books,LOG,SHARE,VL,bad,SW,K,RF,RI,ck,kd,ref,OUT,l,r,u,e,k,BO,z,a,BK,i,sty,top,LU,y0,cs,a_,b_,TM,at,y,m,sen,pp,CF,CJ;
$X.exp('turn',{HERE_:[()=>HERE_,$v=>{HERE_=$v}],FL:[()=>FL,$v=>{FL=$v}],SR:[()=>SR,$v=>{SR=$v}],TR:[()=>TR,$v=>{TR=$v}],DL:[()=>DL,$v=>{DL=$v}],P_:[()=>P_,$v=>{P_=$v}],rd:[()=>rd,$v=>{rd=$v}],D:[()=>D,$v=>{D=$v}],H:[()=>H,$v=>{H=$v}],C:[()=>C,$v=>{C=$v}],G:[()=>G,$v=>{G=$v}],L:[()=>L,$v=>{L=$v}],P:[()=>P,$v=>{P=$v}],n:[()=>n,$v=>{n=$v}],Y:[()=>Y,$v=>{Y=$v}],NQ:[()=>NQ,$v=>{NQ=$v}],F:[()=>F,$v=>{F=$v}],used:[()=>used,$v=>{used=$v}],UN:[()=>UN,$v=>{UN=$v}],STEP:[()=>STEP,$v=>{STEP=$v}],own:[()=>own,$v=>{own=$v}],c:[()=>c,$v=>{c=$v}],o:[()=>o,$v=>{o=$v}],v:[()=>v,$v=>{v=$v}],j:[()=>j,$v=>{j=$v}],cur:[()=>cur,$v=>{cur=$v}],q:[()=>q,$v=>{q=$v}],cap:[()=>cap,$v=>{cap=$v}],rle:[()=>rle,$v=>{rle=$v}],LG:[()=>LG,$v=>{LG=$v}],FQ_:[()=>FQ_,$v=>{FQ_=$v}],_e:[()=>_e,$v=>{_e=$v}],EC:[()=>EC,$v=>{EC=$v}],NOLEAGUE:[()=>NOLEAGUE,$v=>{NOLEAGUE=$v}],lge:[()=>lge,$v=>{lge=$v}],school:[()=>school,$v=>{school=$v}],NF:[()=>NF,$v=>{NF=$v}],ORI:[()=>ORI,$v=>{ORI=$v}],SEAT:[()=>SEAT,$v=>{SEAT=$v}],faith:[()=>faith,$v=>{faith=$v}],U0:[()=>U0,$v=>{U0=$v}],HWc:[()=>HWc,$v=>{HWc=$v}],HWy:[()=>HWy,$v=>{HWy=$v}],NOWAR:[()=>NOWAR,$v=>{NOWAR=$v}],TECH:[()=>TECH,$v=>{TECH=$v}],run:[()=>run,$v=>{run=$v}],VCZ:[()=>VCZ,$v=>{VCZ=$v}],VK:[()=>VK,$v=>{VK=$v}],BORN:[()=>BORN,$v=>{BORN=$v}],BOOK:[()=>BOOK,$v=>{BOOK=$v}],RULED:[()=>RULED,$v=>{RULED=$v}],books:[()=>books,$v=>{books=$v}],LOG:[()=>LOG,$v=>{LOG=$v}],SHARE:[()=>SHARE,$v=>{SHARE=$v}],VL:[()=>VL,$v=>{VL=$v}],bad:[()=>bad,$v=>{bad=$v}],SW:[()=>SW,$v=>{SW=$v}],K:[()=>K,$v=>{K=$v}],RF:[()=>RF,$v=>{RF=$v}],RI:[()=>RI,$v=>{RI=$v}],ck:[()=>ck,$v=>{ck=$v}],kd:[()=>kd,$v=>{kd=$v}],ref:[()=>ref,$v=>{ref=$v}],OUT:[()=>OUT,$v=>{OUT=$v}],l:[()=>l,$v=>{l=$v}],r:[()=>r,$v=>{r=$v}],u:[()=>u,$v=>{u=$v}],e:[()=>e,$v=>{e=$v}],k:[()=>k,$v=>{k=$v}],BO:[()=>BO,$v=>{BO=$v}],z:[()=>z,$v=>{z=$v}],a:[()=>a,$v=>{a=$v}],BK:[()=>BK,$v=>{BK=$v}],i:[()=>i,$v=>{i=$v}],sty:[()=>sty,$v=>{sty=$v}],top:[()=>top,$v=>{top=$v}],LU:[()=>LU,$v=>{LU=$v}],y0:[()=>y0,$v=>{y0=$v}],cs:[()=>cs,$v=>{cs=$v}],a_:[()=>a_,$v=>{a_=$v}],b_:[()=>b_,$v=>{b_=$v}],TM:[()=>TM,$v=>{TM=$v}],at:[()=>at,$v=>{at=$v}],y:[()=>y,$v=>{y=$v}],m:[()=>m,$v=>{m=$v}],sen:[()=>sen,$v=>{sen=$v}],pp:[()=>pp,$v=>{pp=$v}],CF:[()=>CF,$v=>{CF=$v}],CJ:[()=>CJ,$v=>{CJ=$v}]});


HERE_=$X.dirname($X.abspath('/turn.py'));


FL=$X.imp('flow');SR=$X.imp('script_rules_candidate');TR=$X.imp('turn_rules_candidate');DL=$X.imp('dials_candidate');
DL.use('script',SR);
DL.use('turn',TR);
P_=$X.env.get('PAGE','../page/');
rd=((f)=>$X.jload($X.open($.add(P_,f),'r')));
{const $t1=$.u($.b_map(rd,['world.json','history.json','culture.json','ledger.json','lore.json']));D=$t1[0];H=$t1[1];C=$t1[2];G=$t1[3];L=$t1[4];}
P=$.gk(D,'P');
n=$.b_len(P);
Y=$.gk(H,'Y');
NQ=$.b_len(Y);
F=$.gk(C,'F');
used=FL.used;
UN=$.add($.b_list($.gk(C,'unit')),['syllable']);
STEP=30;
own=[];
for(let $t2=0,$t3=n;$t2<$t3;$t2++){c=$t2;o=$.ix($.gk(H,'own'),c);
v=$.mul([0],NQ);
j=0;
cur=0;
for(let $t4=0,$t5=NQ;$t4<$t5;$t4++){q=$t4;while(((j<$.b_len(o))&&$.t($.le($.ix(o,j),q)))){cur=$.ix(o,(j+1));
j=(j+2);
}
$.set(v,q,cur);
}
$.m_append(own,v);
}
cap=(()=>{const $r=$.D();for(let $t6=$.it($.m_items($.gk(H,'pol'))),$t7=0;$t7<$t6.length;$t7++){const $t8=$.u($t6[$t7]);const k=$t8[0];const v=$t8[1];$r.set($.b_int(k),$.sub($.gk(v,'cap'),1));}return $r;})();
rle=$.fn(function(a,q){let r,i;r=(-1);
for(let $t9=$.it($.b_range(0,$.b_len(a),2)),$t10=0;$t10<$t9.length;$t10++){i=$t9[$t10];if($.t($.le($.ix(a,i),q))){r=$.ix(a,(i+1));
}
}
return r;
},['a','q'],false);
LG=(()=>{const $r=[];for(let $t11=0,$t12=n;$t11<$t12;$t11++){const c=$t11;$r.push((()=>{const $r=[];for(let $t13=0,$t14=NQ;$t13<$t14;$t13++){const q=$t13;$r.push(rle($.ix($.gk(C,'L'),c),q));}return $r;})());}return $r;})();
FQ_=((c,q)=>$.gk($.ix($.gk(C,'lang'),$.ix($.ix(LG,c),q)),'f'));
_e=$.add(P_,'econ.json');
EC=(($.t($X.exists(_e))&&!$.t($X.env.get('NOECON')))?$X.jload($X.open(_e,'r')):null);
NOLEAGUE=$X.env.get('NOLEAGUE');
lge=$.fn(function(c,y){let r,a,i;r=(-1);
if($.t(EC)){a=$.ix($.gk(EC,'lm'),c);
for(let $t15=$.it($.b_range(0,$.b_len(a),2)),$t16=0;$t16<$t15.length;$t16++){i=$t15[$t16];if($.t($.le($.ix(a,i),y))){r=$.ix(a,(i+1));
}
}
}
return r;
},['c','y'],false);
school=$.fn(function(c,y){return $.add($.add($.add($.add(40,$.mul(100,used(6,c,y))),$.mul(250,used(9,c,y))),$.mul(300,used(11,c,y))),$.mul(200,used(13,c,y)));
},['c','y'],false);
NF=7;
ORI=$.D([[7,$.gk(L,'fa')],[8,$.gk(L,'oa')]]);
SEAT=(()=>{const $r=$.D();for(let $t17=$.it($.m_items(ORI)),$t18=0;$t18<$t17.length;$t18++){const $t19=$.u($t17[$t18]);const k=$t19[0];const v=$t19[1];$r.set(k,$.b_mink((()=>{const $r=[];for(let $t20=0,$t21=n;$t20<$t21;$t20++){const c=$t20;if(($.t($.eq($.ix($.ix(v,c),1),(-1)))&&$.t($.lt($.ix($.ix(v,c),0),9000)))){$r.push(c);}}return $r;})(),((c)=>$.ix($.ix(v,c),0))));}return $r;})();
faith=$.fn(function(c,k,q){let s;s=$.m_get($.ix($.gk(L,'b'),c),$.b_str(k));
return ($.t(s)?(($.ix(s,q).charCodeAt(0)-35)*10):0);
},['c','k','q'],false);
U0=$.ix($.gk(H,'U'),2);
HWc=$.b_set($.gk($.gk(C,'hw'),'c'));
HWy=$.gk($.gk(C,'hw'),'y');
NOWAR=$X.env.get('NOWAR');
TECH=$.b_int($X.env.get('TECH','0'));
run=$.fn(function(){let ST,LOG,lit,gone,FQ,SHARE,VS,VL,own_unit,qa,y,q,T0_,f,_,S,T_,sch,lit1,rd_,LI,c,o_,talk,talks,new$,e,ck,r,s,o,via,k,j,z,st,cs,a,R_,ct,m,w,b,s0,v,dg,u,was,cz,lit2,GRP,hubL,nv,sc_,g,t,h;let $t40,$t95,$t102,$t106,$t107,$t110;ST=$.mul([null],n);
LOG=(()=>{const $r=[];for(let $t22=0,$t23=n;$t22<$t23;$t22++){const _=$t22;$r.push([]);}return $r;})();
lit=$.mul([0],n);
gone=$.mul([false],n);
FQ=$.D([]);
SHARE=(()=>{const $r=[];for(let $t24=0,$t25=n;$t24<$t25;$t24++){const _=$t24;$r.push([]);}return $r;})();
VS=$.mul([null],n);
VL=(()=>{const $r=[];for(let $t26=0,$t27=n;$t26<$t27;$t26++){const _=$t26;$r.push([]);}return $r;})();
own_unit=($.t(EC)?$.gk(EC,'u'):$.b_list($.b_range(n)));
qa=((y)=>$.b_max((()=>{const $r=[];for(let $t28=0,$t29=NQ;$t28<$t29;$t28++){const q=$t28;if($.t($.le($.ix(Y,q),y))){$r.push(q);}}return $r;})()));
y=$.mul($.fd($.b_min(U0),STEP),STEP);
while($.t($.le(y,3000))){q=qa(y);
if(!$.in(q,FQ)){$.m_clear(FQ);
{const $t30=$.u(FL.flows(q,0.3));T0_=$t30[0];f=$t30[1];_=$t30[2];_=$t30[3];}
$.set(FQ,q,[f,$.np.maximum($.m_sum(f,1),1e-09),T0_]);
}
{const $t31=$.u($.ix(FQ,q));f=$t31[0];S=$t31[1];T_=$t31[2];}
sch=(()=>{const $r=[];for(let $t32=0,$t33=n;$t32<$t33;$t32++){const c=$t32;$r.push(school(c,$.sub(y,TECH)));}return $r;})();
lit1=(()=>{const $r=[];for(let $t34=0,$t35=n;$t34<$t35;$t34++){const c=$t34;if(($.t($.ix(ST,c))&&$.t(used(2,c,y)))){$r.push(c);}}return $r;})();
rd_=$.b_defaultdict((()=>$.b_defaultdict($.b_int)));
LI=(()=>{const $r=[];for(let $t36=0,$t37=n;$t36<$t37;$t36++){const c=$t36;$r.push((($.t($.ix($.ix(own,c),q))||$.t(NOLEAGUE))?(-1):lge(c,y)));}return $r;})();
for(let $t38=$.it(lit1),$t39=0;$t39<$t38.length;$t39++){c=$t38[$t39];o_=($.t($t40=$.ix($.ix(own,c),q))?$t40:($.t($.ge($.ix(LI,c),0))?$.sub((-1),$.ix(LI,c)):0));
if($.t(o_)){{const $t41=$.ix(rd_,o_),$t42=$.gk($.ix(ST,c),'s');$.set($t41,$t42,$.iadd($.ix($t41,$t42),($.b_int($.div($.mul(FL.pop(c,q),$.ix(lit,c)),1000))+1)));}
}
}
talk=$.D([]);
talks=$.fn(function(o,s,c){let k,m,j,t;k=[o,s];
if(!$.in(k,talk)){m=$.b_Counter();
for(let $t43=$.it(lit1),$t44=0;$t44<$t43.length;$t44++){j=$t43[$t44];if(($.t($.eq($.ix($.ix(own,j),q),o))&&$.t($.eq($.gk($.ix(ST,j),'s'),s)))){{const $t45=m,$t46=$.ix($.ix(LG,j),q);$.set($t45,$t46,$.iadd($.ix($t45,$t46),FL.pop(j,q)));}
}
}
t=$.b_sum($.m_values(m));
$.set(talk,k,($.t(t)?$.b_int($.mul(1000,$.sub(1,$.b_sum((()=>{const $r=[];for(let $t47=$.it($.m_values(m)),$t48=0;$t48<$t47.length;$t48++){const x=$t47[$t48];$r.push($.pow($.div(x,t),2));}return $r;})())))):0));
}
return ($.t(o)?$.ix(talk,k):0);
},['o','s','c'],false);
new$=[];
for(let $t49=0,$t50=n;$t49<$t50;$t49++){c=$t49;if($.t($.lt(y,$.ix(U0,c)))){continue;
}
if(($.ix(ST,c)==null)){e=$.ix($.ix($.gk(G,'log'),c),(-1));
ck=$.ix($.ix($.gk(G,'cause'),$.ix(e,4)),0);
r=$.ix($.gk(G,'ref'),$.ix(e,5));
s=$.ix($.gk(C,'sc'),c);
o=$.ix($.ix(own,c),q);
via=null;
if(((ck==='rule')&&($.m_get(cap,o)!=null)&&$.t($.ix(ST,$.ix(cap,o))))){s=$.gk($.ix(ST,$.ix(cap,o)),'s');
via=$.ix(cap,o);
}else if(($.t($.ge($.ix(LI,c),0))&&!$.in(c,BORN)&&$.t($.ix(rd_,$.sub((-1),$.ix(LI,c)))))){k=$.b_maxk($.b_sorted($.ix(rd_,$.sub((-1),$.ix(LI,c))),null,false),((k)=>$.ix($.ix(rd_,$.sub((-1),$.ix(LI,c))),k)));
j=$.b_maxk((()=>{const $r=[];for(let $t51=$.it(lit1),$t52=0;$t52<$t51.length;$t52++){const j=$t51[$t52];if(($.t($.eq($.ix(LI,j),$.ix(LI,c)))&&$.t($.eq($.gk($.ix(ST,j),'s'),k)))){$r.push(j);}}return $r;})(),((j)=>$.ixt(f,[c,j])));
{const $t53=k,$t54=j;s=$t53;via=$t54;}
}

$.m_append(new$,[c,TR.fresh($.ix(U0,c),s,$.ix(UN,s),(((via==null)||$.t($.eq(FQ_(via,q),FQ_(c,q))))?0:1)),$.D([['kind','begin'],['year',$.ix(U0,c)],['old',null],['to',s],['cause','start'],['ref',((via!=null)?$.D([['via',via]]):$.D([]))],['since',$.ix(U0,c)],['unit',$.ix(UN,s)]])]);
continue;
}
if(!$.t(used(2,c,y))){$.set(gone,c,true);
$.set(lit,c,0);
continue;
}
if($.t($.ix(gone,c))){$.set(gone,c,false);
z=(()=>{const $r=[];for(let $t55=$.it(lit1),$t56=0;$t56<$t55.length;$t56++){const j=$t55[$t56];if(($.t($.ne(j,c))&&$.t($.gt($.ixt(f,[c,j]),0))&&!$.t($.ix(gone,j)))){$r.push(j);}}return $r;})();
j=$.b_maxk(z,((j)=>$.ixt(f,[c,j])),null);
if(((j!=null)&&$.t($.ne($.gk($.ix(ST,j),'s'),$.gk($.ix(ST,c),'s')))&&$.t($.gt($.sub(y,$.gk($.ix(ST,c),'at')),0)))){s=$.gk($.ix(ST,j),'s');
e=$.D([['kind','begin'],['year',y],['old',$.gk($.ix(ST,c),'s')],['to',s],['cause','again'],['ref',$.D([['via',j]])],['since',y],['unit',$.gk($.ix(ST,j),'unit')]]);
$.m_append(new$,[c,TR.fresh(y,s,$.gk($.ix(ST,j),'unit'),$.b_int($.ne(FQ_(j,q),FQ_(c,q)))),e]);
}else {$.m_append(new$,[c,$.dm($.ix(ST,c),$.D([['to',null],['wait',$.D([])]])),null]);
}
continue;
}
st=$.ix(ST,c);
o=$.ix($.ix(own,c),q);
cs=$.D([]);
for(let $t57=$.it($.ix($.np.nonzero($.ge($.ix(f,c),$.mul(0.004,$.ix(S,c)))),0)),$t58=0;$t58<$t57.length;$t58++){j=$t57[$t58];j=$.b_int(j);
if((($.ix(ST,j)==null)||!$.t(used(2,j,y)))){continue;
}
k=$.gk($.ix(ST,j),'s');
a=$.m_setdefault(cs,k,$.D([['unit',(($.gk($.ix(ST,j),'unit')!=='syllable')?$.gk($.ix(ST,j),'unit'):'word')],['w',0.0],['via',j],['best',0],['kin',false]]));
{const $t59=a,$t60='w';$.set($t59,$t60,$.iadd($.ix($t59,$t60),$.ixt(f,[c,j])));}
if($.t($.gt($.ixt(f,[c,j]),$.gk(a,'best')))){$.set(a,'best',$.ixt(f,[c,j]));
$.set(a,'via',j);
$.set(a,'kin',$.eq(FQ_(j,q),FQ_(c,q)));
}
}
for(let $t61=$.it($.m_values(cs)),$t62=0;$t62<$t61.length;$t62++){a=$t61[$t62];$.set(a,'trade',$.b_int($.div($.mul(1000,$.m_pop(a,'w')),$.ix(S,c))));
$.m_pop(a,'best');
}
if(($.t(o)&&!$.t(NOWAR))){R_=$.ix(rd_,o);
ct=$.m_get(cap,o);
ck=(((ct!=null)&&$.t($.eq($.ix($.ix(own,ct),q),o))&&$.t($.ix(ST,ct))&&$.t(used(2,ct,y)))?$.gk($.ix(ST,ct),'s'):null);
for(let $t63=$.it($.m_items(R_)),$t64=0;$t64<$t63.length;$t64++){const $t65=$.u($t63[$t64]);k=$t65[0];m=$t65[1];if($.t($.eq(k,$.gk(st,'s')))){continue;
}
if(($.t($.ne(k,ck))&&!$.in(k,cs))){continue;
}
a=$.m_setdefault(cs,k,$.D([['unit',$.ix(UN,k)],['kin',(()=>{for(let $t66=$.it(($.t($.eq(k,ck))?[ct]:[])),$t67=0;$t67<$t66.length;$t67++){const j=$t66[$t67];if($.t($.eq(FQ_(j,q),FQ_(c,q))))return true;}return false;})()]]));
$.m_update(a,$.D([['realm',o],['mine',m],['theirs',$.ix(R_,$.gk(st,'s'))]]));
if($.t($.eq(k,ck))){$.m_append($.ixt(RULED,[c,o,k]),[y,$.fd($.mul(1000,m),$.add(m,$.ix(R_,$.gk(st,'s'))))]);
$.m_update(a,$.D([['court',1],['kin',$.eq(FQ_(ct,q),FQ_(c,q))],['unit',(($.gk($.ix(ST,ct),'unit')!=='syllable')?$.gk($.ix(ST,ct),'unit'):'word')]]));
}
}
}
if($.t($.ge($.ix(LI,c),0))){R_=$.ix(rd_,$.sub((-1),$.ix(LI,c)));
w=$.b_int($.div($.mul(1000,$.b_sum((()=>{const $r=[];for(let $t68=0,$t69=n;$t68<$t69;$t68++){const j=$t68;if($.t($.eq($.ix(LI,j),$.ix(LI,c)))){$r.push($.ixt(f,[c,j]));}}return $r;})())),$.ix(S,c)));
for(let $t70=$.it($.m_items(R_)),$t71=0;$t71<$t70.length;$t71++){const $t72=$.u($t70[$t71]);k=$t72[0];m=$t72[1];if($.t($.ne(k,$.gk(st,'s')))){$.m_update($.m_setdefault(cs,k,$.D([['unit',$.ix(UN,k)],['kin',(()=>{for(let $t73=$.it(lit1),$t74=0;$t74<$t73.length;$t74++){const j=$t73[$t74];if(($.t($.eq($.ix(LI,j),$.ix(LI,c)))&&$.t($.eq($.gk($.ix(ST,j),'s'),k)))){if($.t($.eq(FQ_(j,q),FQ_(c,q))))return true;}}return false;})()]])),$.D([['league',w],['lid',$.ix(LI,c)],['mine',m],['theirs',$.ix(R_,$.gk(st,'s'))]]));
}
}
}
for(let $t75=$.it($.m_items(SEAT)),$t76=0;$t76<$t75.length;$t76++){const $t77=$.u($t75[$t76]);b=$t77[0];s0=$t77[1];v=faith(c,b,q);
if(($.t($.ge(v,80))&&$.t($.ix(ST,s0))&&$.t($.ne($.gk($.ix(ST,s0),'s'),$.gk(st,'s'))))){k=$.ix(BOOK,b);
if($.t($.eq(k,$.gk(st,'s')))){continue;
}
a=$.m_setdefault(cs,k,$.D([['unit',$.ix(UN,k)],['kin',$.eq(FQ_(s0,q),FQ_(c,q))]]));
$.set(a,'faith',v);
$.set(a,'book',b);
}
}
$.m_pop(cs,$.gk(st,'s'),null);
dg=used(13,c,y);
u=$.gk(st,'unit');
$.set(lit,c,SR.literacy($.max2(5,$.ix(lit,c)),u,20,5,$.ix(sch,c),STEP));
{const $t78=$.u($.kw(TR.step,[st,y,$.ix(lit,c),cs],$.D([['school',$.ix(sch,c)],['talks',talks(o,$.gk(st,'s'),c)],['digital',dg],['related',$.eq(FQ_(c,q),0)]])));z=$t78[0];e=$t78[1];}
if(($.in(c,HWc)&&$.t($.eq($.gk(st,'s'),0))&&$.t($.ge(y,HWy))&&$.t($.eq($.gk(z,'s'),0)))){e=$.D([['kind','begin'],['year',HWy],['old',0],['to',5],['cause','school'],['ref',$.D([['school',$.ix(sch,c)],['easier',TR.easier(u,'feature',$.ix(sch,c))]])],['since',$.max2($.gk(st,'at'),$.sub(HWy,90))],['unit','feature']]);
z=TR.fresh(HWy,5,'feature');
}
if(($.t(e)&&($.gk(e,'kind')==='done'))){$.set(e,'unit',$.gk(z,'unit'));
$.set(lit,c,$.max2(5,$.fd($.mul($.ix(lit,c),7),10)));
}
if($.t($.gk(z,'to'))){$.m_append($.ix(SHARE,c),[y,$.gk($.gk(z,'to'),'share')]);
}
$.m_append(new$,[c,z,e]);
}
for(let $t79=$.it(new$),$t80=0;$t80<$t79.length;$t80++){const $t81=$.u($t79[$t80]);c=$t81[0];z=$t81[1];e=$t81[2];was=($.t($.ix(ST,c))?$.gk($.ix(ST,c),'s'):null);
$.set(ST,c,z);
if($.t(e)){$.m_append($.ix(LOG,c),e);
}
if((($.ix(VS,c)==null)||$.t($.ne($.gk(z,'s'),was)))){o=$.ix($.ix(own,c),q);
ct=($.t(o)?$.m_get(cap,o):null);
w=((j)=>{let $t82,$t83,$t84;return ((j!=null)?($.t($t84=$.ne(j,c))?($.t($t83=$.ix(VS,j))?($.t($t82=$.ix(ST,j))?$.eq($.gk($.ix(ST,j),'s'),$.gk(z,'s')):$t82):$t83):$t84):false)});
j=(()=>{for(let $t85=$.it(lit1),$t86=0;$t86<$t85.length;$t86++){const j=$t85[$t86];if(($.t($.eq($.ix(own_unit,j),$.ix(own_unit,c)))&&$.t(w(j)))){return j;}}return null;})();
cz='kin';
if(((j==null)&&$.t(w(ct)))){{const $t87=ct,$t88='court';j=$t87;cz=$t88;}
}
if(((j==null)&&$.t($.ge($.ix(LI,c),0)))){j=$.b_maxk((()=>{const $r=[];for(let $t89=$.it(lit1),$t90=0;$t90<$t89.length;$t90++){const j=$t89[$t90];if(($.t($.eq($.ix(LI,j),$.ix(LI,c)))&&$.t(w(j)))){$r.push(j);}}return $r;})(),((j)=>$.ixt(f,[c,j])),null);
cz='league';
}
k=((j!=null)?$.gk($.ix(VS,j),'v'):$.ix(own_unit,c));
$.set(VS,c,$.D([['v',k],['at',y],['wait',$.D([])]]));
$.m_append($.ix(VL,c),$.D([['year',y],['old',null],['to',k],['cause',((j!=null)?cz:'own')],['ref',((j!=null)?$.D([['via',j]]):$.D([]))],['since',y]]));
}
}
lit2=(()=>{const $r=[];for(let $t91=0,$t92=n;$t91<$t92;$t91++){const c=$t91;if(($.t($.ix(VS,c))&&$.t($.ix(ST,c))&&$.t(used(2,c,y)))){$r.push(c);}}return $r;})();
GRP=$.b_defaultdict((()=>$.b_defaultdict($.b_int)));
for(let $t93=$.it(lit2),$t94=0;$t94<$t93.length;$t94++){c=$t93[$t94];o_=($.t($t95=$.ix($.ix(own,c),q))?$t95:($.t($.ge($.ix(LI,c),0))?$.sub((-1),$.ix(LI,c)):0));
if($.t(o_)){{const $t96=$.ixt(GRP,[o_,$.gk($.ix(ST,c),'s')]),$t97=$.gk($.ix(VS,c),'v');$.set($t96,$t97,$.iadd($.ix($t96,$t97),($.b_int($.div($.mul(FL.pop(c,q),$.ix(lit,c)),1000))+1)));}
}
}
hubL=$.D([]);
for(let $t98=$.it(lit2),$t99=0;$t99<$t98.length;$t99++){c=$t98[$t99];if(($.t($.ge($.ix(LI,c),0))&&(!$.in($.ix(LI,c),hubL)||$.t($.gt($.ix(T_,c),$.ix(T_,$.ix(hubL,$.ix(LI,c)))))))){$.set(hubL,$.ix(LI,c),c);
}
}
nv=[];
for(let $t100=$.it(lit2),$t101=0;$t101<$t100.length;$t101++){c=$t100[$t101];o=$.ix($.ix(own,c),q);
sc_=$.gk($.ix(ST,c),'s');
cs=$.D([[$.gk($.ix(VS,c),'v'),$.D([['ref',$.D([])]])]]);
g=$.m_get(GRP,[($.t($t102=o)?$t102:($.t($.ge($.ix(LI,c),0))?$.sub((-1),$.ix(LI,c)):0)),sc_],$.D([]));
t=$.b_sum($.m_values(g));
for(let $t103=$.it($.m_items(g)),$t104=0;$t104<$t103.length;$t104++){const $t105=$.u($t103[$t104]);k=$t105[0];m=$t105[1];a=$.m_setdefault(cs,k,$.D([['ref',$.D([])]]));
if($.t(o)){h=$.m_get(cap,o);
$.m_update(a,$.D([['court',$.fd($.mul(1000,m),t)],['head',$.b_int(((h!=null)?($.t($t107=$.eq($.ix($.ix(own,h),q),o))?(($.ix(VS,h)!=null)?($.t($t106=$.eq($.gk($.ix(ST,h),'s'),sc_))?$.eq($.gk($.ix(VS,h),'v'),k):$t106):false):$t107):false))]]));
$.set($.gk(a,'ref'),'court',$.D([['realm',o]]));
}else {h=$.ix(hubL,$.ix(LI,c));
$.m_update(a,$.D([['league',$.fd($.mul(1000,m),t)],['bind',$.b_int($.div($.mul(1000,$.b_sum((()=>{const $r=[];for(let $t108=$.it($.ix($.np.nonzero($.ix(f,c)),0)),$t109=0;$t109<$t108.length;$t109++){const j=$t108[$t109];if($.t($.eq($.ix(LI,j),$.ix(LI,c)))){$r.push($.ixt(f,[c,j]));}}return $r;})())),$.ix(S,c)))],['head',$.b_int(($.t($t110=$.eq($.gk($.ix(ST,h),'s'),sc_))?$.eq($.gk($.ix(VS,h),'v'),k):$t110))]]));
$.set($.gk(a,'ref'),'league',$.D([['league',$.ix(LI,c)]]));
}
}
for(let $t111=$.it($.ix($.np.nonzero($.ge($.ix(f,c),$.mul(0.02,$.ix(S,c)))),0)),$t112=0;$t112<$t111.length;$t112++){j=$t111[$t112];j=$.b_int(j);
if(($.t($.ix(VS,j))&&$.t($.ix(ST,j))&&$.t($.eq($.gk($.ix(ST,j),'s'),sc_)))){a=$.m_setdefault(cs,$.gk($.ix(VS,j),'v'),$.D([['ref',$.D([])]]));
$.set(a,'trade',$.add($.m_get(a,'trade',0),$.b_int($.div($.mul(1000,$.ixt(f,[c,j])),$.ix(S,c)))));
$.m_setdefault($.gk(a,'ref'),'trade',$.D([['via',j]]));
}
}
$.m_append(nv,$.add([c],TR.restyle($.ix(VS,c),y,$.ix(lit,c),cs)));
}
for(let $t113=$.it(nv),$t114=0;$t114<$t113.length;$t114++){const $t115=$.u($t113[$t114]);c=$t115[0];v=$t115[1];e=$t115[2];$.set(VS,c,v);
if($.t(e)){$.m_append($.ix(VL,c),e);
}
}
y=$.iadd(y,STEP);
}
return [LOG,SHARE,VL];
},[],false);
VCZ=[['own','自己寫成一種'],['kin','照同一個部落的寫法'],['league','照聯盟的寫法'],['court','照官府的寫法'],['trade','照做買賣的對方的寫法']];
VK=(()=>{const $r=[];for(let $t116=$.it(VCZ),$t117=0;$t117<$t116.length;$t117++){const $t118=$.u($t116[$t117]);const k=$t118[0];const _=$t118[1];$r.push(k);}return $r;})();
BORN=(()=>{const $r=$.b_set();for(let $t119=$.it($.m_values($.gk(G,'born'))),$t120=0;$t120<$t119.length;$t120++){const v=$t119[$t120];$r.add($.gk(v,'c'));}return $r;})();
BOOK=$.D([]);
RULED=$.b_defaultdict($.b_list);
books=$.fn(function(){let b,s0;for(let $t121=$.it($.m_items(SEAT)),$t122=0;$t122<$t121.length;$t122++){const $t123=$.u($t121[$t122]);b=$t123[0];s0=$t123[1];$.set(BOOK,b,$.ix($.gk(C,'sc'),s0));
}
},[],false);
if((($X.main==='turn'?'__main__':'turn')==='__main__')){books();
{const $t124=$.u(run());LOG=$t124[0];SHARE=$t124[1];VL=$t124[2];}
bad=(()=>{const $r=[];for(let $t125=$.it(LOG),$t126=0;$t126<$t125.length;$t126++){const c=$t126;const l=$t125[$t126];if($.t(TR.audit(l))){$r.push([c,TR.audit(l)]);}}return $r;})();
SW=[];
K=$.b_Counter();
RF=[];
RI=$.D([]);
ck=$.b_list(TR.CAUSES);
kd=$.b_list(TR.KINDS);
ref=$.fn(function(d){let k;k=$.dumps(d,true);
if(!$.in(k,RI)){$.set(RI,k,$.b_len(RF));
$.m_append(RF,d);
}
return $.ix(RI,k);
},['d'],false);
OUT=[];
for(let $t127=$.it(LOG),$t128=0;$t128<$t127.length;$t128++){c=$t128;l=$t127[$t128];r=[];
o=[];
u=null;
for(let $t129=$.it(l),$t130=0;$t130<$t129.length;$t130++){e=$t129[$t130];if($.in($.gk(e,'kind'),['begin','done'])){k=($.t(u)?TR.turned(u,$.gk(e,'unit')):'new');
u=$.gk(e,'unit');
$.m_append(r,[$.gk(e,'year'),$.gk(e,'to'),$.m_index(UN,u)]);
}else if(($.gk(e,'kind')==='unit')){k=TR.turned(u,$.gk(e,'unit'));
u=$.gk(e,'unit');
$.m_append(r,[$.gk(e,'year'),$.gk(e,'to'),$.m_index(UN,u)]);
}else {k=$.gk(e,'kind');
}

{const $t131=K,$t132=[k,$.gk(e,'cause')];$.sett($t131,$t132,$.iadd($.ixt($t131,$t132),1));}
$.m_append(o,[$.gk(e,'year'),$.m_index(kd,$.gk(e,'kind')),(($.gk(e,'old')==null)?(-1):$.gk(e,'old')),$.gk(e,'to'),$.m_index(ck,$.gk(e,'cause')),ref($.gk(e,'ref')),$.gk(e,'since'),$.m_get(e,'pull',0),$.m_get(e,'hold',0)]);
}
$.m_append(SW,r);
$.m_append(OUT,o);
}
BO=[];
for(let $t133=$.it(LOG),$t134=0;$t134<$t133.length;$t134++){l=$t133[$t134];z=[];
a=null;
for(let $t135=$.it(l),$t136=0;$t136<$t135.length;$t136++){e=$t135[$t136];if(($.gk(e,'kind')==='try')){a=e;
}else if(($.in($.gk(e,'kind'),['done','fail'])&&$.t(a))){$.m_append(z,[$.gk(a,'year'),$.gk(e,'year'),$.gk(e,'to'),$.b_int(($.gk(e,'kind')==='done'))]);
a=null;
}else if((($.gk(e,'kind')==='begin')&&$.t(a))){$.m_append(z,[$.gk(a,'year'),$.gk(e,'year'),$.gk(a,'to'),0]);
a=null;
}


}
if($.t(a)){$.m_append(z,[$.gk(a,'year'),3030,$.gk(a,'to'),0]);
}
$.m_append(BO,z);
}
BK=(()=>{const $r=[];for(let $t137=0,$t138=4;$t137<$t138;$t137++){const _=$t137;$r.push([0,0]);}return $r;})();
for(let $t139=$.it($.m_items(RULED)),$t140=0;$t140<$t139.length;$t140++){const $t141=$.u($t139[$t140]);const $t142=$.u($t141[0]);c=$t142[0];o=$t142[1];k=$t142[2];v=$t141[1];if($.t($.lt($.sub($.ix($.ix(v,(-1)),0),$.ix($.ix(v,0),0)),90))){continue;
}
i=$.min2(3,$.fd($.mul($.fd($.b_sum((()=>{const $r=[];for(let $t143=$.it(v),$t144=0;$t144<$t143.length;$t144++){const $t145=$.u($t143[$t144]);const _=$t145[0];const x=$t145[1];$r.push(x);}return $r;})()),$.b_len(v)),4),1000));
{const $t146=$.ix(BK,i),$t147=0;$.set($t146,$t147,$.iadd($.ix($t146,$t147),1));}
{const $t151=$.ix(BK,i),$t152=1;$.set($t151,$t152,$.iadd($.ix($t151,$t152),(()=>{for(let $t148=$.it($.ix(LOG,c)),$t149=0;$t149<$t148.length;$t149++){const e=$t148[$t149];let $t150;if((($.gk(e,'kind')==='done')&&$.t($.eq($.gk(e,'to'),k))&&($.t($.le($.ix($.ix(v,0),0),($t150=$.gk(e,'year'))))&&$.t($.le($t150,$.add($.ix($.ix(v,(-1)),0),60))))))return true;}return false;})()));}
}
sty=$.fn(function(c,y){let r,v,x;{const $t153=null;r=$t153;v=$t153;}
for(let $t154=$.it($.ix(SW,c)),$t155=0;$t155<$t154.length;$t155++){x=$t154[$t155];if($.t($.le($.ix(x,0),y))){r=$.ix(x,1);
}
}
for(let $t156=$.it($.ix(VL,c)),$t157=0;$t157<$t156.length;$t157++){x=$t156[$t157];if($.t($.le($.gk(x,'year'),y))){v=$.gk(x,'to');
}
}
return (((r!=null)&&$.t(used(2,c,y)))?[r,v]:null);
},['c','y'],false);
top=$.fn(function(cs,y){let m;m=$.b_Counter((()=>{const $r=[];for(let $t158=$.it((()=>{const $r=[];for(let $t160=$.it(cs),$t161=0;$t161<$t160.length;$t161++){const c=$t160[$t161];$r.push(sty(c,y));}return $r;})()),$t159=0;$t159<$t158.length;$t159++){const z=$t158[$t159];if($.t(z)){$r.push(z);}}return $r;})());
return ($.t($.gt($.b_sum($.m_values(m)),2))?$.div($.b_max($.m_values(m)),$.b_sum($.m_values(m))):null);
},['cs','y'],false);
LU=[[],[]];
if($.t(EC)){for(let $t162=$.it($.gk(EC,'lg')),$t163=0;$t163<$t162.length;$t163++){i=$t163;l=$t162[$t163];e=($.t($.gk(l,'end'))?$.ix($.gk(l,'end'),0):3000);
y0=(()=>{for(let $t164=$.it($.b_range($.gk(l,'y'),e,30)),$t165=0;$t165<$t164.length;$t165++){const y=$t164[$t165];if($.t(top((()=>{const $r=[];for(let $t166=0,$t167=n;$t166<$t167;$t166++){const c=$t166;if($.t($.eq(lge(c,y),i))){$r.push(c);}}return $r;})(),y))){return y;}}return null;})();
if(((y0==null)||$.t($.ge($.add(y0,150),e)))){continue;
}
cs=(()=>{const $r=[];for(let $t168=0,$t169=n;$t168<$t169;$t168++){const c=$t168;if(($.t($.eq(lge(c,y0),i))&&$.t($.eq(lge(c,$.add(y0,150)),i)))){$r.push(c);}}return $r;})();
{const $t170=top(cs,y0),$t171=top(cs,$.add(y0,150));a_=$t170;b_=$t171;}
if(($.t(a_)&&$.t(b_))){$.m_append($.ix(LU,0),a_);
$.m_append($.ix(LU,1),b_);
}
}
}
LU=$.add((()=>{const $r=[];for(let $t172=$.it(LU),$t173=0;$t173<$t172.length;$t173++){const x=$t172[$t173];$r.push($.b_round($.div($.mul(100,$.b_sum(x)),Math.max(1,$.b_len(x)))));}return $r;})(),[$.b_len($.ix(LU,0))]);
undefined;
undefined;
TM=[[],[],[]];
for(let $t174=$.it(LOG),$t175=0;$t175<$t174.length;$t175++){l=$t174[$t175];a=null;
for(let $t176=$.it(l),$t177=0;$t177<$t176.length;$t177++){e=$t176[$t177];if(($.gk(e,'kind')==='try')){a=$.gk(e,'year');
}else if((($.gk(e,'kind')==='done')&&$.t(a))){$.m_append($.ix(TM,($.t($.lt($.gk(e,'year'),1000))?0:($.t($.lt($.gk(e,'year'),1800))?1:2))),$.sub($.gk(e,'year'),a));
}

}
}
TM=(()=>{const $r=[];for(let $t178=$.it(TM),$t179=0;$t179<$t178.length;$t179++){const x=$t178[$t179];$r.push(($.t(x)?$.ix($.b_sorted(x,null,false),Math.floor($.b_len(x)/2)):0));}return $r;})();
undefined;
undefined;
for(let $t180=$.it($.b_sorted($.m_items(K),null,false)),$t181=0;$t181<$t180.length;$t181++){const $t182=$.u($t180[$t181]);k=$t182[0];v=$t182[1];undefined;
}
at=$.fn(function(c,y){let r,x;r=null;
for(let $t183=$.it($.ix(SW,c)),$t184=0;$t184<$t183.length;$t184++){x=$t183[$t184];if($.t($.le($.ix(x,0),y))){r=x;
}
}
return r;
},['c','y'],false);
for(let $t185=$.it([(-1000),(-500),0,300,600,900,1082,1300,1500,1700,1800,1900,2000,2026,2200,3000]),$t186=0;$t186<$t185.length;$t186++){y=$t185[$t186];m=$.b_Counter();
{const $t187=0;sen=$t187;pp=$t187;}
q=$.b_max((()=>{const $r=[];for(let $t188=0,$t189=NQ;$t188<$t189;$t188++){const q=$t188;if($.t($.le($.ix(Y,q),y))){$r.push(q);}}return $r;})());
for(let $t190=0,$t191=n;$t190<$t191;$t190++){c=$t190;r=at(c,y);
if(($.t(r)&&$.t(used(2,c,y)))){{const $t192=m,$t193=[$.ix(r,1),$.ix(UN,$.ix(r,2))];$.sett($t192,$t193,$.iadd($.ixt($t192,$t193),1));}
v=FL.pop(c,q);
pp=$.iadd(pp,v);
sen=$.iadd(sen,$.mul(v,($.ix(UN,$.ix(r,2))==='word')));
}
}
undefined;
}
CF=$.add(HERE_,'/turn_control.json');
CJ=($.t($X.exists(CF))?$X.jload($X.open(CF,'r')):$.D([]));
if($.t(NOWAR)){$.set(CJ,'nowar',(()=>{const $r=[];for(let $t194=$.it(['to_sound','to_sense']),$t195=0;$t195<$t194.length;$t195++){const d=$t194[$t195];$r.push($.b_sum((()=>{const $r=[];for(let $t196=$.it($.m_items(K)),$t197=0;$t197<$t196.length;$t197++){const $t198=$.u($t196[$t197]);const $t199=$.u($t198[0]);const k=$t199[0];const c=$t199[1];const v=$t198[1];if(($.t($.eq(k,d))&&!(c==='sound'||c==='spell'||c==='fossil'))){$r.push(v);}}return $r;})()));}return $r;})());
}
if($.t(NOLEAGUE)){$.set(CJ,'noleague',LU);
}
if(($.t(NOWAR)||$.t(NOLEAGUE))){$X.jdump(CJ,$X.open(CF,'w'));
}else if(!$.t($X.env.get('DRY'))){$X.jdump($.D([['sw',(()=>{const $r=[];for(let $t200=$.it(SW),$t201=0;$t201<$t200.length;$t201++){const c=$t201;const x=$t200[$t201];let $t202;$r.push(($.t($t202=x)?$t202:[[9999,$.ix($.gk(C,'sc'),c),$.m_index(UN,$.ix($.gk(C,'unit'),$.ix($.gk(C,'sc'),c)))]]));}return $r;})()],['log',OUT],['both',BO],['unit',UN],['cause',(()=>{const $r=[];for(let $t203=$.it($.m_items(TR.CAUSES)),$t204=0;$t204<$t203.length;$t204++){const $t205=$.u($t203[$t204]);const k=$t205[0];const v=$t205[1];$r.push([k,$.ix(v,0)]);}return $r;})()],['kind',kd],['ref',RF],['book',(()=>{const $r=$.D();for(let $t206=$.it($.m_items(BOOK)),$t207=0;$t207<$t206.length;$t207++){const $t208=$.u($t206[$t207]);const k=$t208[0];const v=$t208[1];$r.set($.b_str(k),v);}return $r;})()],['P',TR.P],['ruled',BK],['take',TM],['league',LU],['vc',VCZ],['vs',(()=>{const $r=[];for(let $t209=$.it(VL),$t210=0;$t210<$t209.length;$t210++){const l=$t209[$t210];$r.push((()=>{const $r=[];for(let $t211=$.it(l),$t212=0;$t212<$t211.length;$t212++){const e=$t211[$t212];$r.push([$.gk(e,'year'),$.gk(e,'to'),$.m_index(VK,$.gk(e,'cause')),ref($.gk(e,'ref')),$.gk(e,'since')]);}return $r;})());}return $r;})()],['nst',(()=>{const $r=[];for(let $t213=$.it([(-500),(-140),500,1082,1500,1800,2026]),$t214=0;$t214<$t213.length;$t214++){const y=$t213[$t214];$r.push([y,$.b_len((()=>{const $r=$.b_set();for(let $t215=$.it((()=>{const $r=[];for(let $t217=0,$t218=n;$t217<$t218;$t217++){const c=$t217;$r.push(sty(c,y));}return $r;})()),$t216=0;$t216<$t215.length;$t216++){const z=$t215[$t216];if($.t(z)){$r.add(z);}}return $r;})()),$.b_sum((()=>{const $r=[];for(let $t219=0,$t220=n;$t219<$t220;$t219++){const c=$t219;if($.t(sty(c,y))){$r.push(1);}}return $r;})())]);}return $r;})()],['stat',(()=>{const $r=$.D();for(let $t221=$.it($.m_items(K)),$t222=0;$t222<$t221.length;$t222++){const $t223=$.u($t221[$t222]);const k=$t223[0];const v=$t223[1];$r.set($.m_join('|',k),v);}return $r;})()]]),$X.open($.add(P_,'turn.json'),'w'));
undefined;
}

}
};
MODS['lore']=($X,$)=>{'use strict';let HERE_,fast,LR,SR,han,FX,FW,scr,DL,P_,rd,D,H,C,J,FIRST,I,SEED,NOLANG,P,n,Y,NQ,F,G,E,NE,_d,_k,e,k,a,b,i,BT,h01,lag,rle,own,LG,LOSS,l,t,used,U,lit,adj,c,r,NB,cap,hops,_e,GR_,gro,dent,DZ,_,pop,FQ,XS,fam,SF,CON,KI,LEX,RX,apm,app,app_,HC,HK,hv,hst,hsay,hword,AD,adm,adapt,adapt_,memo,words,sg,SN,UNIT,unit,gp,reads,hz,z,y,NB_,NF,ROOT,LAMP,OATH,NONE,T,NM,AT,LOGT,SINCE,FULL,LOOSE,XT,NR,GONE,BOOK,REF,RI,CI,tot,ref,S,_w,FA,OY,o0,OA,MEAN,name0,carry,sound,tell,opaque,heard,dm,wj_,wj,drift,shift,god,code,arrive,imgs,W_,MP,pct,Feat,rowof,CU,CS,CL,CORE,near2,twin,thin,CHK,cores,culture,om,open_,rate,WORTHY,SH,SHL,SEA,PORT,HADN,PN,PNL,PLL,DECREE,stats,tick,PLF,shrine,close,level_,seed,oc,hc,opq,hrd,SNAPT,SNAPB,SNAPC,lastc,run,save;
$X.exp('lore',{HERE_:[()=>HERE_,$v=>{HERE_=$v}],fast:[()=>fast,$v=>{fast=$v}],LR:[()=>LR,$v=>{LR=$v}],SR:[()=>SR,$v=>{SR=$v}],han:[()=>han,$v=>{han=$v}],FX:[()=>FX,$v=>{FX=$v}],FW:[()=>FW,$v=>{FW=$v}],scr:[()=>scr,$v=>{scr=$v}],DL:[()=>DL,$v=>{DL=$v}],P_:[()=>P_,$v=>{P_=$v}],rd:[()=>rd,$v=>{rd=$v}],D:[()=>D,$v=>{D=$v}],H:[()=>H,$v=>{H=$v}],C:[()=>C,$v=>{C=$v}],J:[()=>J,$v=>{J=$v}],FIRST:[()=>FIRST,$v=>{FIRST=$v}],I:[()=>I,$v=>{I=$v}],SEED:[()=>SEED,$v=>{SEED=$v}],NOLANG:[()=>NOLANG,$v=>{NOLANG=$v}],P:[()=>P,$v=>{P=$v}],n:[()=>n,$v=>{n=$v}],Y:[()=>Y,$v=>{Y=$v}],NQ:[()=>NQ,$v=>{NQ=$v}],F:[()=>F,$v=>{F=$v}],G:[()=>G,$v=>{G=$v}],E:[()=>E,$v=>{E=$v}],NE:[()=>NE,$v=>{NE=$v}],_d:[()=>_d,$v=>{_d=$v}],_k:[()=>_k,$v=>{_k=$v}],e:[()=>e,$v=>{e=$v}],k:[()=>k,$v=>{k=$v}],a:[()=>a,$v=>{a=$v}],b:[()=>b,$v=>{b=$v}],i:[()=>i,$v=>{i=$v}],BT:[()=>BT,$v=>{BT=$v}],h01:[()=>h01,$v=>{h01=$v}],lag:[()=>lag,$v=>{lag=$v}],rle:[()=>rle,$v=>{rle=$v}],own:[()=>own,$v=>{own=$v}],LG:[()=>LG,$v=>{LG=$v}],LOSS:[()=>LOSS,$v=>{LOSS=$v}],l:[()=>l,$v=>{l=$v}],t:[()=>t,$v=>{t=$v}],used:[()=>used,$v=>{used=$v}],U:[()=>U,$v=>{U=$v}],lit:[()=>lit,$v=>{lit=$v}],adj:[()=>adj,$v=>{adj=$v}],c:[()=>c,$v=>{c=$v}],r:[()=>r,$v=>{r=$v}],NB:[()=>NB,$v=>{NB=$v}],cap:[()=>cap,$v=>{cap=$v}],hops:[()=>hops,$v=>{hops=$v}],_e:[()=>_e,$v=>{_e=$v}],GR_:[()=>GR_,$v=>{GR_=$v}],gro:[()=>gro,$v=>{gro=$v}],dent:[()=>dent,$v=>{dent=$v}],DZ:[()=>DZ,$v=>{DZ=$v}],_:[()=>_,$v=>{_=$v}],pop:[()=>pop,$v=>{pop=$v}],FQ:[()=>FQ,$v=>{FQ=$v}],XS:[()=>XS,$v=>{XS=$v}],fam:[()=>fam,$v=>{fam=$v}],SF:[()=>SF,$v=>{SF=$v}],CON:[()=>CON,$v=>{CON=$v}],KI:[()=>KI,$v=>{KI=$v}],LEX:[()=>LEX,$v=>{LEX=$v}],RX:[()=>RX,$v=>{RX=$v}],apm:[()=>apm,$v=>{apm=$v}],app:[()=>app,$v=>{app=$v}],app_:[()=>app_,$v=>{app_=$v}],HC:[()=>HC,$v=>{HC=$v}],HK:[()=>HK,$v=>{HK=$v}],hv:[()=>hv,$v=>{hv=$v}],hst:[()=>hst,$v=>{hst=$v}],hsay:[()=>hsay,$v=>{hsay=$v}],hword:[()=>hword,$v=>{hword=$v}],AD:[()=>AD,$v=>{AD=$v}],adm:[()=>adm,$v=>{adm=$v}],adapt:[()=>adapt,$v=>{adapt=$v}],adapt_:[()=>adapt_,$v=>{adapt_=$v}],memo:[()=>memo,$v=>{memo=$v}],words:[()=>words,$v=>{words=$v}],sg:[()=>sg,$v=>{sg=$v}],SN:[()=>SN,$v=>{SN=$v}],UNIT:[()=>UNIT,$v=>{UNIT=$v}],unit:[()=>unit,$v=>{unit=$v}],gp:[()=>gp,$v=>{gp=$v}],reads:[()=>reads,$v=>{reads=$v}],hz:[()=>hz,$v=>{hz=$v}],z:[()=>z,$v=>{z=$v}],y:[()=>y,$v=>{y=$v}],NB_:[()=>NB_,$v=>{NB_=$v}],NF:[()=>NF,$v=>{NF=$v}],ROOT:[()=>ROOT,$v=>{ROOT=$v}],LAMP:[()=>LAMP,$v=>{LAMP=$v}],OATH:[()=>OATH,$v=>{OATH=$v}],NONE:[()=>NONE,$v=>{NONE=$v}],T:[()=>T,$v=>{T=$v}],NM:[()=>NM,$v=>{NM=$v}],AT:[()=>AT,$v=>{AT=$v}],LOGT:[()=>LOGT,$v=>{LOGT=$v}],SINCE:[()=>SINCE,$v=>{SINCE=$v}],FULL:[()=>FULL,$v=>{FULL=$v}],LOOSE:[()=>LOOSE,$v=>{LOOSE=$v}],XT:[()=>XT,$v=>{XT=$v}],NR:[()=>NR,$v=>{NR=$v}],GONE:[()=>GONE,$v=>{GONE=$v}],BOOK:[()=>BOOK,$v=>{BOOK=$v}],REF:[()=>REF,$v=>{REF=$v}],RI:[()=>RI,$v=>{RI=$v}],CI:[()=>CI,$v=>{CI=$v}],tot:[()=>tot,$v=>{tot=$v}],ref:[()=>ref,$v=>{ref=$v}],S:[()=>S,$v=>{S=$v}],_w:[()=>_w,$v=>{_w=$v}],FA:[()=>FA,$v=>{FA=$v}],OY:[()=>OY,$v=>{OY=$v}],o0:[()=>o0,$v=>{o0=$v}],OA:[()=>OA,$v=>{OA=$v}],MEAN:[()=>MEAN,$v=>{MEAN=$v}],name0:[()=>name0,$v=>{name0=$v}],carry:[()=>carry,$v=>{carry=$v}],sound:[()=>sound,$v=>{sound=$v}],tell:[()=>tell,$v=>{tell=$v}],opaque:[()=>opaque,$v=>{opaque=$v}],heard:[()=>heard,$v=>{heard=$v}],dm:[()=>dm,$v=>{dm=$v}],wj_:[()=>wj_,$v=>{wj_=$v}],wj:[()=>wj,$v=>{wj=$v}],drift:[()=>drift,$v=>{drift=$v}],shift:[()=>shift,$v=>{shift=$v}],god:[()=>god,$v=>{god=$v}],code:[()=>code,$v=>{code=$v}],arrive:[()=>arrive,$v=>{arrive=$v}],imgs:[()=>imgs,$v=>{imgs=$v}],W_:[()=>W_,$v=>{W_=$v}],MP:[()=>MP,$v=>{MP=$v}],pct:[()=>pct,$v=>{pct=$v}],Feat:[()=>Feat,$v=>{Feat=$v}],rowof:[()=>rowof,$v=>{rowof=$v}],CU:[()=>CU,$v=>{CU=$v}],CS:[()=>CS,$v=>{CS=$v}],CL:[()=>CL,$v=>{CL=$v}],CORE:[()=>CORE,$v=>{CORE=$v}],near2:[()=>near2,$v=>{near2=$v}],twin:[()=>twin,$v=>{twin=$v}],thin:[()=>thin,$v=>{thin=$v}],CHK:[()=>CHK,$v=>{CHK=$v}],cores:[()=>cores,$v=>{cores=$v}],culture:[()=>culture,$v=>{culture=$v}],om:[()=>om,$v=>{om=$v}],open_:[()=>open_,$v=>{open_=$v}],rate:[()=>rate,$v=>{rate=$v}],WORTHY:[()=>WORTHY,$v=>{WORTHY=$v}],SH:[()=>SH,$v=>{SH=$v}],SHL:[()=>SHL,$v=>{SHL=$v}],SEA:[()=>SEA,$v=>{SEA=$v}],PORT:[()=>PORT,$v=>{PORT=$v}],HADN:[()=>HADN,$v=>{HADN=$v}],PN:[()=>PN,$v=>{PN=$v}],PNL:[()=>PNL,$v=>{PNL=$v}],PLL:[()=>PLL,$v=>{PLL=$v}],DECREE:[()=>DECREE,$v=>{DECREE=$v}],stats:[()=>stats,$v=>{stats=$v}],tick:[()=>tick,$v=>{tick=$v}],PLF:[()=>PLF,$v=>{PLF=$v}],shrine:[()=>shrine,$v=>{shrine=$v}],close:[()=>close,$v=>{close=$v}],level_:[()=>level_,$v=>{level_=$v}],seed:[()=>seed,$v=>{seed=$v}],oc:[()=>oc,$v=>{oc=$v}],hc:[()=>hc,$v=>{hc=$v}],opq:[()=>opq,$v=>{opq=$v}],hrd:[()=>hrd,$v=>{hrd=$v}],SNAPT:[()=>SNAPT,$v=>{SNAPT=$v}],SNAPB:[()=>SNAPB,$v=>{SNAPB=$v}],SNAPC:[()=>SNAPC,$v=>{SNAPC=$v}],lastc:[()=>lastc,$v=>{lastc=$v}],run:[()=>run,$v=>{run=$v}],save:[()=>save,$v=>{save=$v}]});



HERE_=$X.dirname($X.abspath('/lore.py'));

fast=$X.imp('fast');
LR=$X.imp('lore_rules_candidate');SR=$X.imp('script_rules_candidate');han=$X.imp('han');FX=$X.imp('facts');FW=$X.imp('faith');scr=$X.imp('scr');DL=$X.imp('dials_candidate');
DL.use('lore',LR);
DL.use('script',SR);
P_=$X.env.get('PAGE','../page/');
rd=((f)=>$X.jload($X.open($.add(P_,f),'r')));
{const $t1=$.u($.b_map(rd,['world.json','history.json','culture.json','han.json']));D=$t1[0];H=$t1[1];C=$t1[2];J=$t1[3];}
FIRST=$.t($X.env.get('FIRST'));
I=($.t(FIRST)?null:rd('images.json'));
SEED=$.b_int($X.env.get('SEED','41'));
NOLANG=$X.env.get('NOLANG');
P=$.gk(D,'P');
n=$.b_len(P);
Y=$.gk(H,'Y');
NQ=$.b_len(Y);
F=$.gk(C,'F');
G=$.gk(LR.P,'GEN');
E=(()=>{const $r=[];for(let $t2=$.it(FX.FACT),$t3=0;$t3<$t2.length;$t3++){const f=$t2[$t3];$r.push($.dm(f));}return $r;})();
NE=$.b_len(E);
_d=$X.jload($X.open($.add(P_,'disaster.json'),'r'));
_k=(()=>{const $r=[];for(let $t4=$.it($.gk(_d,'kind')),$t5=0;$t5<$t4.length;$t5++){const k=$t4[$t5];$r.push($.ix(k,0));}return $r;})();
for(let $t6=$.it(E),$t7=0;$t7<$t6.length;$t7++){e=$t6[$t7];if($.in('pick',e)){{const $t8=$.u($.gk(e,'pick'));k=$t8[0];a=$t8[1];b=$t8[2];}
i=$.b_maxk((()=>{const $r=[];for(let $t9=$.it($.gk(_d,'ev')),$t10=0;$t10<$t9.length;$t10++){let $t11;const i=$t10;const v=$t9[$t10];if(($.t($.eq($.ix(_k,$.gk(v,'k')),k))&&($.t($.le(a,($t11=$.gk(v,'y'))))&&$.t($.lt($t11,b))))){$r.push(i);}}return $r;})(),((i)=>[$.gk($.ix($.gk(_d,'ev'),i),'d'),$.neg(i)]),null);
if((i==null)){$.m_update(e,$.D([['y',9999],['c',0],['dis',(-1)]]));
}else {$.m_update(e,$.D([['y',$.gk($.ix($.gk(_d,'ev'),i),'y')],['c',$.gk($.ix($.gk(_d,'ev'),i),'c')],['dis',i]]));
}
}else {$.set(e,'dis',(()=>{for(let $t12=$.it($.gk(_d,'ev')),$t13=0;$t13<$t12.length;$t13++){const i=$t13;const v=$t12[$t13];if($.t($.eq($.m_get(v,'p'),$.gk(e,'k')))){return i;}}return (-1);})());
}
if($.t($.eq($.gk(e,'c'),(-2)))){if($.t($.lt($.gk(e,'dis'),0))){$.m_update(e,$.D([['y',9999],['c',0]]));
}else {$.set(e,'c',$.gk($.ix($.gk(_d,'ev'),$.gk(e,'dis')),'c'));
}
}
}
BT=$X.jload($X.open((()=>{for(let $t14=$.it([$.add(HERE_,'/base_tech.json'),$.add(HERE_,'/base_tech.json')]),$t15=0;$t15<$t14.length;$t15++){const p=$t14[$t15];if($.t($X.exists(p))){return p;}}return $.stop();})(),'r'));
h01=$.fn(function(...a){return $.h1000($.add([SEED],a));
},[],false);
lag=$.fn(function(mean,...a){return $.b_int($.mul((-$.log($.div($.add(h01(...$.it(a)),1),1001))),mean));
},['mean'],false);
rle=$.fn(function(a,q,w=2){let v,i;v=null;
for(let $t16=$.it($.b_range(0,$.b_len(a),w)),$t17=0;$t17<$t16.length;$t17++){i=$t16[$t17];if($.t($.le($.ix(a,i),q))){v=$.sl(a,(i+1),$.add(i,w),null);
}else {break;
}
}
return v;
},['a','q','w'],false);
own=(()=>{const $r=[];for(let $t18=0,$t19=n;$t18<$t19;$t18++){const c=$t18;$r.push((()=>{const $r=[];for(let $t20=0,$t21=NQ;$t20<$t21;$t20++){const q=$t20;let $t22;$r.push($.ix(($.t($t22=rle($.ix($.gk(H,'own'),c),q))?$t22:[0]),0));}return $r;})());}return $r;})();
LG=(()=>{const $r=[];for(let $t23=0,$t24=n;$t23<$t24;$t23++){const c=$t23;$r.push((()=>{const $r=[];for(let $t25=0,$t26=NQ;$t25<$t26;$t25++){const q=$t25;$r.push($.ix(rle($.ix($.gk(C,'L'),c),q),0));}return $r;})());}return $r;})();
LOSS=(()=>{const $r=[];for(let $t27=0,$t28=17;$t27<$t28;$t27++){const _=$t27;$r.push((()=>{const $r=[];for(let $t29=0,$t30=n;$t29<$t30;$t29++){const _=$t29;$r.push([]);}return $r;})());}return $r;})();
for(let $t31=$.it($.gk(H,'loss')),$t32=0;$t32<$t31.length;$t32++){l=$t31[$t32];for(let $t33=$.it($.b_range(0,$.b_len($.gk(l,'c')),3)),$t34=0;$t34<$t33.length;$t34++){i=$t33[$t34];for(let $t35=$.it($.gk(l,'t')),$t36=0;$t36<$t35.length;$t36++){t=$t35[$t36];$.m_append($.ix($.ix(LOSS,t),$.ix($.gk(l,'c'),i)),[$.ix($.gk(l,'c'),$.add(i,1)),$.ix($.gk(l,'c'),$.add(i,2))]);
}
}
}
used=$.fn(function(t,c,y){let $t40;return ($.t($t40=$.ge(y,$.ix($.ix($.gk(H,'U'),t),c)))?(!(()=>{for(let $t37=$.it($.ix($.ix(LOSS,t),c)),$t38=0;$t38<$t37.length;$t38++){const $t39=$.u($t37[$t38]);const a=$t39[0];const b=$t39[1];if(($.t($.le(a,y))&&$.t($.lt(y,b))))return true;}return false;})()):$t40);
},['t','c','y'],false);
U=(()=>{const $r=$.D();for(let $t41=$.it([2,3,6,8,9,10,11,13,15]),$t42=0;$t42<$t41.length;$t42++){const t=$t41[$t42];$r.set(t,(()=>{const $r=[];for(let $t43=0,$t44=n;$t43<$t44;$t43++){const c=$t43;$r.push((()=>{const $r=[];for(let $t45=$.it(Y),$t46=0;$t46<$t45.length;$t46++){const y=$t45[$t46];$r.push(used(t,c,y));}return $r;})());}return $r;})());}return $r;})();
lit=$.ix(U,2);
adj=$.b_defaultdict($.b_dict);
for(let $t47=$.it($.gk(D,'C')),$t48=0;$t48<$t47.length;$t48++){c=$t47[$t48];if(($.t($.ix(c,0))&&$.t($.ix(c,1)))){{const $t49=620;$.set($.ix(adj,$.sub($.ix(c,0),1)),$.sub($.ix(c,1),1),$t49);$.set($.ix(adj,$.sub($.ix(c,1),1)),$.sub($.ix(c,0),1),$t49);}
}
}
for(let $t50=$.it($.gk(H,'road')),$t51=0;$t51<$t50.length;$t51++){r=$t50[$t51];{const $t52=1000;$.set($.ix(adj,$.ix(r,0)),$.ix(r,1),$t52);$.set($.ix(adj,$.ix(r,1)),$.ix(r,0),$t52);}
}
for(let $t53=$.it($.gk(D,'T')),$t54=0;$t54<$t53.length;$t54++){t=$t53[$t54];{const $t55=$.sub($.ix($.gk(t,'id'),0),1),$t56=$.sub($.ix($.gk(t,'id'),(-1)),1);a=$t55;b=$t56;}
if(($.t($.gk(t,'s'))&&$.t($.ne(a,b)))){$.m_setdefault($.ix(adj,a),b,500);
$.m_setdefault($.ix(adj,b),a,500);
}
}
NB=(()=>{const $r=[];for(let $t57=0,$t58=n;$t57<$t58;$t57++){const c=$t57;$r.push($.b_sorted($.m_items($.ix(adj,c)),null,false));}return $r;})();
cap=(()=>{const $r=$.D();for(let $t59=$.it($.m_items($.gk(H,'pol'))),$t60=0;$t60<$t59.length;$t60++){const $t61=$.u($t59[$t60]);const k=$t61[0];const v=$t61[1];$r.set($.b_int(k),$.sub($.gk(v,'cap'),1));}return $r;})();
hops=$.fn(function(o){let d,fr,nx,c,j,_;d=$.mul([99],n);
$.set(d,o,0);
fr=[o];
while($.t(fr)){nx=[];
for(let $t62=$.it(fr),$t63=0;$t63<$t62.length;$t63++){c=$t62[$t63];for(let $t64=$.it($.ix(NB,c)),$t65=0;$t65<$t64.length;$t65++){const $t66=$.u($t64[$t65]);j=$t66[0];_=$t66[1];if($.t($.gt($.ix(d,j),$.add($.ix(d,c),1)))){$.set(d,j,$.add($.ix(d,c),1));
$.m_append(nx,j);
}
}
}
fr=nx;
}
return d;
},['o'],false);
_e=$.add(P_,'econ.json');
GR_=(($.t($X.exists(_e))&&!$.t($X.env.get('NOECON')))?$.gk($X.jload($X.open(_e,'r')),'gr'):null);
gro=$.fn(function(c,q){return ($.t(GR_)?Math.pow(2,(($.ix($.ix(GR_,c),q).charCodeAt(0)-60)/24)):1.0);
},['c','q'],false);
dent=$X.imp('dent');
{const $t67=$.u(dent.load(P_));DZ=$t67[0];_=$t67[1];}
pop=$.fn(function(c,q){let $t68;return $.b_int($.mul($.mul($.mul(($.t($t68=$.gk($.ix(P,c),'p'))?$t68:60),$.ix($.ix($.gk(C,'pi'),$.ix(F,c)),q)),gro(c,q)),DZ(c,$.ix(Y,q))));
},['c','q'],false);
FQ=(()=>{const $r=[];for(let $t69=0,$t70=n;$t69<$t70;$t69++){const c=$t69;$r.push((()=>{const $r=[];for(let $t71=0,$t72=NQ;$t71<$t72;$t71++){const q=$t71;$r.push($.gk($.ix($.gk(C,'lang'),$.ix($.ix(LG,c),q)),'f'));}return $r;})());}return $r;})();
XS=scr.Scr(C,H,F);
fam=$.at(XS,'fam');
SF=(()=>{const $r=[];for(let $t73=0,$t74=n;$t73<$t74;$t73++){const c=$t73;$r.push((()=>{const $r=[];for(let $t75=0,$t76=NQ;$t75<$t76;$t75++){const q=$t75;$r.push(($.t($.ix($.ix(lit,c),q))?fam(c,$.ix(Y,q)):null));}return $r;})());}return $r;})();
CON=$.gk(C,'con');
KI=(()=>{const $r=$.D();for(let $t77=$.it(CON),$t78=0;$t78<$t77.length;$t78++){const i=$t78;const k=$t77[$t78];$r.set(k,i);}return $r;})();
LEX=(()=>{const $r=[];for(let $t79=$.it($.b_range(0,$.b_len($.gk(C,'lex')),2)),$t80=0;$t80<$t79.length;$t80++){const i=$t79[$t80];$r.push([$.ix($.gk(C,'lex'),i),$.ix($.gk(C,'lex'),(i+1))]);}return $r;})();
RX=(()=>{const $r=[];for(let $t81=$.it($.gk(C,'rule')),$t82=0;$t82<$t81.length;$t82++){const $t83=$.u($t81[$t82]);const a=$t83[0];const b=$t83[1];$r.push([$.re.compile(a),$.re.sub('\\$(\\d)','\\\\\\1',b),((a==='l'||a==='h')?0:1)]);}return $r;})();
apm=$.D([]);
app=$.fn(function(w,r,top=8){let k,v;k=(''+$.fmt(w,'')+$.fmt(r,'')+','+$.fmt(top,''));
v=$.m_get(apm,k);
if((v==null)){{const $t84=app_(w,r,top);v=$t84;$.set(apm,k,$t84);}
}
return v;
},['w','r','top'],false);
app_=$.fn(function(w,r,top){let a,b,k,v;{const $t85=$.u($.ix(RX,r));a=$t85[0];b=$t85[1];k=$t85[2];}
v=$.re.sub('([aiueo])\\1+','\\1',$.m_sub(a,b,w,k));
return ((($.b_len(v)<2)||!$.t($.re.search('[aiueo]',v))||$.t($.gt($.b_len(v),top)))?w:v);
},['w','r','top'],false);
HC=$.b_sorted($.or($.or($.or($.b_set($.m_join('',$.gk(J,'ch'))),$.b_set($.m_join('',$.m_values(FX.ALIKE_H)))),$.b_set(CON)),$.b_set('川嶺江邑儂太陽娘道霧')),null,false);
HK=han.build(HC);
hv=$.D([]);
hst=$.fn(function(c,q){let v;v=rle($.ix($.gk(J,'s'),c),q);
return ((v==null)?(-1):$.ix(v,0));
},['c','q'],false);
hsay=$.fn(function(x,s){let b,t,_;if(!$.in([x,s],hv)){{const $t86=$.u(han.say($.ix(HK,x),...$.it($.ix($.gk(J,'st'),s))));b=$t86[0];t=$t86[1];_=$t86[2];}
$.sett(hv,[x,s],[$.ix($.m_split(b,'/'),0),t]);
}
return $.ixt(hv,[x,s]);
},['x','s'],false);
hword=$.fn(function(c,q,k){let v,a,i;v=$.ix(CON,k);
a=$.ix($.gk(J,'lx'),c);
for(let $t87=$.it($.b_range(0,$.b_len(a),3)),$t88=0;$t88<$t87.length;$t88++){i=$t87[$t88];if(($.t($.le($.ix(a,i),q))&&$.t($.eq($.ix(a,(i+1)),k)))){v=$.ix(a,(i+2));
}
}
return v;
},['c','q','k'],false);
AD=(()=>{const $r=[];for(let $t89=$.it($.gk(J,'ad')),$t90=0;$t90<$t89.length;$t90++){const $t91=$.u($t89[$t90]);const a=$t91[0];const b=$t91[1];$r.push([$.re.compile(a),b]);}return $r;})();
adm=$.D([]);
adapt=$.fn(function(s){if(!$.in(s,adm)){$.set(adm,s,adapt_(s));
}
return $.ix(adm,s);
},['s'],false);
adapt_=$.fn(function(s){let a,b;for(let $t92=$.it(AD),$t93=0;$t93<$t92.length;$t93++){const $t94=$.u($t92[$t93]);a=$t94[0];b=$t94[1];s=$.m_sub(a,b,s);
}
s=$.re.sub('[^ptkbdgmnŋslrhwyaiueo]','',s);
s=$.re.sub('([aiueo])\\1+','\\1',s);
s=$.re.sub('^([^aiueo])[^aiueowy]+','\\1',s);
if(!$.t($.re.search('[aiueo]',s))){s=$.iadd(s,'i');
}
return $.sl((($.b_len(s)>1)?s:$.add('h',s)),null,8,null);
},['s'],false);
memo=$.D([]);
words=$.fn(function(c,q){let k,s,f,a,z,i,x;k=$.add($.mul(c,NQ),q);
if($.in(k,memo)){return $.ix(memo,k);
}
s=hst(c,q);
if($.t($.ge(s,0))){f=(()=>{const $r=[];for(let $t95=0,$t96=12;$t95<$t96;$t95++){const i=$t95;$r.push(adapt($.m_join('',(()=>{const $r=[];for(let $t97=$.it(hword(c,q,i)),$t98=0;$t98<$t97.length;$t98++){const x=$t97[$t98];$r.push($.ix(hsay(x,s),0));}return $r;})())));}return $r;})();
}else {f=($.t($.ix(F,c))?$.b_list($.ix($.gk(C,'proto'),$.ix(F,c))):null);
a=$.ix($.gk(C,'ch'),c);
z=0;
for(let $t99=$.it($.b_range(0,$.b_len(a),2)),$t100=0;$t100<$t99.length;$t100++){i=$t99[$t100];if(($.t($.le($.ix(a,(i+1)),q))&&$.t($.lt($.ix(a,i),0)))){z=i;
}
}
for(let $t101=$.it($.b_range(z,$.b_len(a),2)),$t102=0;$t102<$t101.length;$t102++){i=$t101[$t102];if($.t($.gt($.ix(a,(i+1)),q))){break;
}
x=$.ix(a,i);
if($.t($.lt(x,0))){f=$.b_list(words($.sub((-1),x),$.ix(a,(i+1))));
}else if($.t($.ge(x,100))){$.set(f,$.ix($.ix(LEX,$.sub(x,100)),0),$.ix($.ix(LEX,$.sub(x,100)),1));
}else {f=(()=>{const $r=[];for(let $t103=$.it(f),$t104=0;$t104<$t103.length;$t104++){const v=$t103[$t104];$r.push(app(v,x));}return $r;})();
}

}
}
$.set(memo,k,f);
return f;
},['c','q'],false);
sg=$.D([]);
SN=$.fn(function(c,q){if(!$.in($.add($.mul(c,NQ),q),sg)){$.set(sg,$.add($.mul(c,NQ),q),(()=>{const $r=[];for(let $t105=$.it(words(c,q)),$t106=0;$t106<$t105.length;$t106++){const i=$t106;const w=$t105[$t106];$r.push([($.t($.ge(hst(c,q),0))?hword(c,q,i):$.ix(CON,i)),SR.segs(w)]);}return $r;})());
}
return $.ix(sg,$.add($.mul(c,NQ),q));
},['c','q'],false);
UNIT=$.gk(C,'unit');
unit=$.fn(function(c,q){return XS.unit(c,$.ix(Y,q));
},['c','q'],false);
gp=$.D([]);
reads=$.fn(function(c,q,b){let k;if((!$.t(b)||!$.t($.ix($.ix(lit,c),q))||$.t($.ne($.ix($.ix(SF,c),q),$.gk(b,'f'))))){return false;
}
k=(''+$.fmt($.gk(b,'c'),'')+','+$.fmt($.gk(b,'q'),'')+','+$.fmt($.gk(b,'u'),'')+','+$.fmt(c,'')+','+$.fmt(q,''));
if(!$.in(k,gp)){$.set(gp,k,$.lt(SR.gap($.gk(b,'u'),SN($.gk(b,'c'),$.gk(b,'q')),SN(c,q)),$.gk(LR.P,'READ')));
}
return $.ix(gp,k);
},['c','q','b'],false);
hz=(()=>{const $r=[];for(let $t107=0,$t108=n;$t107<$t108;$t107++){const i=$t107;if((()=>{for(let $t109=0,$t110=NQ;$t109<$t110;$t109++){const q=$t109;if($.t($.eq($.ix($.ix(own,i),q),16)))return true;}return false;})()){$r.push(i);}}return $r;})();
for(let $t111=$.it(E),$t112=0;$t112<$t111.length;$t112++){e=$t111[$t112];if($.t($.eq($.gk(e,'c'),(-16)))){$.set(e,'c',$.ix(cap,16));
}
if($.t($.eq($.gk(e,'c'),(-1)))){z=(()=>{const $r=$.b_set();for(let $t113=$.it($.gk(BT,'loss')),$t114=0;$t114<$t113.length;$t114++){const l=$t113[$t114];if($.t($.m_startswith($.gk(l,'n'),'北境'))){for(let $t115=$.it($.b_range(0,$.b_len($.gk(l,'c')),3)),$t116=0;$t116<$t115.length;$t116++){const i=$t115[$t116];$r.add($.ix($.gk(l,'c'),i));}}}return $r;})();
$.set(e,'c',$.b_maxk((()=>{const $r=[];for(let $t117=0,$t118=n;$t117<$t118;$t117++){const c=$t117;if(($.t($.eq($.ix(F,c),0))&&!$.in(c,z)&&(()=>{for(let $t119=$.it($.ix(NB,c)),$t120=0;$t120<$t119.length;$t120++){const $t121=$.u($t119[$t120]);const j=$t121[0];const _=$t121[1];if($.in(j,z))return true;}return false;})())){$r.push(c);}}return $r;})(),((c)=>{let $t122;return ($.t($t122=$.gk($.ix(P,c),'p'))?$t122:0)})));
}
$.set(e,'q',(()=>{for(let $t123=0,$t124=NQ;$t123<$t124;$t123++){const q=$t123;if($.t($.ge($.ix(Y,q),$.gk(e,'y')))){return q;}}return (NQ-1);})());
$.set(e,'hop',hops($.gk(e,'c')));
y=$.add($.add($.ix($.ix($.gk(H,'U'),11),$.gk(e,'c')),20),lag(DL.v('lor.DIG'),'dig',$.gk(e,'k')));
$.set(e,'dig',$.max2(y,$.add($.gk(e,'y'),900)));
}
NB_=$.b_len(FX.FAITH);
NF=(NB_+NE);
ROOT=$.b_range(7);
{const $t125=7,$t126=8,$t127=9;LAMP=$t125;OATH=$t126;NONE=$t127;}
T=(()=>{const $r=[];for(let $t128=0,$t129=n;$t128<$t129;$t128++){const _=$t128;$r.push($.mul([null],NE));}return $r;})();
NM=(()=>{const $r=[];for(let $t130=0,$t131=n;$t130<$t131;$t130++){const _=$t130;$r.push($.mul([null],NE));}return $r;})();
AT=(()=>{const $r=[];for(let $t132=0,$t133=n;$t132<$t133;$t132++){const _=$t132;$r.push((()=>{const $r=[];for(let $t134=0,$t135=NE;$t134<$t135;$t134++){const _=$t134;$r.push([]);}return $r;})());}return $r;})();
LOGT=(()=>{const $r=[];for(let $t136=0,$t137=n;$t136<$t137;$t136++){const _=$t136;$r.push((()=>{const $r=[];for(let $t138=0,$t139=NE;$t138<$t139;$t138++){const _=$t138;$r.push([]);}return $r;})());}return $r;})();
SINCE=(()=>{const $r=[];for(let $t140=0,$t141=n;$t140<$t141;$t140++){const _=$t140;$r.push($.mul([0],NE));}return $r;})();
FULL=(()=>{const $r=[];for(let $t142=0,$t143=n;$t142<$t143;$t142++){const _=$t142;$r.push((()=>{const $r=[];for(let $t144=0,$t145=NE;$t144<$t145;$t144++){const _=$t144;$r.push([]);}return $r;})());}return $r;})();
LOOSE=(()=>{const $r=[];for(let $t146=0,$t147=n;$t146<$t147;$t146++){const _=$t146;$r.push($.mul([null],NE));}return $r;})();
XT=(()=>{const $r=[];for(let $t148=0,$t149=n;$t148<$t149;$t148++){const _=$t148;$r.push($.mul([null],NE));}return $r;})();
NR=(()=>{const $r=[];for(let $t150=0,$t151=n;$t150<$t151;$t150++){const _=$t150;$r.push((()=>{const $r=[];for(let $t152=0,$t153=NE;$t152<$t153;$t152++){const _=$t152;$r.push([]);}return $r;})());}return $r;})();
GONE=(()=>{const $r=[];for(let $t154=0,$t155=n;$t154<$t155;$t154++){const _=$t154;$r.push($.mul([null],NE));}return $r;})();
BOOK=$.mul([null],NE);
REF=[];
RI=$.D([]);
CI=(()=>{const $r=$.D();for(let $t156=$.it(LR.CAUSES),$t157=0;$t157<$t156.length;$t157++){const i=$t157;const k=$t156[$t157];$r.set(k,i);}return $r;})();
tot=$.b_Counter();
ref=$.fn(function(r){let k;k=$.dumps(r,true);
if(!$.in(k,RI)){$.set(RI,k,$.b_len(REF));
$.m_append(REF,r);
}
return $.ix(RI,k);
},['r'],false);
S=(()=>{const $r=[];for(let $t158=0,$t159=n;$t158<$t159;$t158++){const c=$t158;$r.push((()=>{const $r=[];for(let $t160=0,$t161=NF;$t160<$t161;$t160++){const b=$t160;$r.push(($.t($.eq(b,$.ix(F,c)))?LR.WHOLE:0));}return $r;})());}return $r;})();
_w=FW.wave(adj,F,P,h01);
FA=(()=>{const $r=[];for(let $t162=0,$t163=n;$t162<$t163;$t162++){const c=$t162;$r.push($.m_get(_w,c,[9999,(-1)]));}return $r;})();

FA=($.t(FIRST)?FA:(()=>{const $r=[];for(let $t164=$.it($.gk(I,'faith')),$t165=0;$t165<$t164.length;$t165++){const x=$t164[$t165];$r.push($.b_tuple(x));}return $r;})());
OY=780;
o0=$.b_maxk((()=>{const $r=[];for(let $t166=0,$t167=n;$t166<$t167;$t166++){const c=$t166;if($.t($.eq($.ix(F,c),4))){$r.push(c);}}return $r;})(),((c)=>{let $t168;return ($.t($t168=$.gk($.ix(P,c),'p'))?$t168:0)}));
OA=$.D([[o0,[OY,(-1)]]]);
MEAN=DL.table('lor.MEAN');
MEAN=(()=>{const $r=$.D();for(let $t169=$.it($.m_items(MEAN)),$t170=0;$t170<$t169.length;$t170++){const $t171=$.u($t169[$t170]);const k=$t171[0];const v=$t171[1];$r.set(k,$.b_int($.mul(v,DL.v('lor.SLOW'))));}return $r;})();
name0=$.fn(function(e,c,q){let a,b,w;{const $t174=$.u((()=>{const $r=[];for(let $t172=$.it($.gk(e,'name')),$t173=0;$t173<$t172.length;$t173++){const x=$t172[$t173];$r.push($.ix(KI,x));}return $r;})());a=$t174[0];b=$t174[1];}
if($.t($.ge(hst(c,q),0))){return ['H',$.gk(e,'name')];
}
w=words(c,q);
return ['S',$.add($.ix(w,a),$.ix(w,b)),$.b_len($.ix(w,a))];
},['e','c','q'],false);
carry=$.fn(function(m,j,c,q){let x,y;if((($.ix(m,0)==='H')&&$.t($.lt(hst(c,q),0)))){{const $t177=$.u((()=>{const $r=[];for(let $t175=$.it($.ix(m,1)),$t176=0;$t176<$t175.length;$t176++){const k=$t175[$t176];$r.push(($.t($.ge(hst(j,q),0))?adapt($.ix(hsay(k,hst(j,q)),0)):k));}return $r;})());x=$t177[0];y=$t177[1];}
return ['S',$.add(x,y),$.b_len(x)];
}
return m;
},['m','j','c','q'],false);
sound=$.fn(function(c,q0,q,m){let w,k,a,i,v;let $t182,$t183;if(($.ix(m,0)==='H')){return m;
}
{const $t178=$.ix(m,1),$t179=$.ix(m,2);w=$t178;k=$t179;}
a=$.ix($.gk(C,'ch'),c);
if($.t($.ge(hst(c,q),0))){return m;
}
for(let $t180=$.it($.b_range(0,$.b_len(a),2)),$t181=0;$t181<$t180.length;$t181++){i=$t180[$t181];if((($.t($.lt(q0,($t182=$.ix(a,(i+1)))))&&$.t($.le($t182,q)))&&($.t($.le(0,($t183=$.ix(a,i))))&&$.t($.lt($t183,100))))){v=app(w,$.ix(a,i),12);
k=$.max2(1,$.min2(($.b_len(v)-1),$.add(k,Math.floor(($.b_len(v)-$.b_len(w))/2))));
w=v;
}
}
return ['S',w,k];
},['c','q0','q','m'],false);
tell=$.fn(function(m,c,q){let s;if(($.ix(m,0)==='S')){return $.ix(m,1);
}
s=hst(c,q);
return ($.t($.lt(s,0))?$.ix(m,1):$.add($.add($.add($.ix(m,1),'（'),$.m_join(' ',(()=>{const $r=[];for(let $t184=$.it($.ix(m,1)),$t185=0;$t185<$t184.length;$t185++){const x=$t184[$t185];$r.push($.m_join('',hsay(x,s)));}return $r;})())),'）'));
},['m','c','q'],false);
opaque=$.fn(function(c,e,q){let m,w,ks,k,v,s,now,h,i;m=$.ix($.ix(NM,c),e);
w=words(c,q);
ks=(()=>{const $r=[];for(let $t186=$.it($.gk($.ix(E,e),'name')),$t187=0;$t187<$t186.length;$t187++){const x=$t186[$t187];$r.push($.ix(KI,x));}return $r;})();
if(($.ix(m,0)==='H')){for(let $t188=$.it(ks),$t189=0;$t189<$t188.length;$t189++){k=$t188[$t189];v=hword(c,q,k);
if($.t($.ne(v,$.ix(CON,k)))){s=hst(c,q);
return [$.ix(CON,k),$.add($.add($.ix(CON,k),' '),$.m_join('',hsay($.ix(CON,k),s))),$.add($.add(v,' '),$.m_join(' ',(()=>{const $r=[];for(let $t190=$.it(v),$t191=0;$t191<$t190.length;$t191++){const x=$t190[$t191];$r.push($.m_join('',hsay(x,s)));}return $r;})()))];
}
}
return null;
}
now=$.add($.ix(w,$.ix(ks,0)),$.ix(w,$.ix(ks,1)));
if($.t($.le(SR.dist(SR.segs($.ix(m,1)),SR.segs(now)),$.gk(LR.P,'WEAR')))){return null;
}
h=[$.sl($.ix(m,1),null,$.ix(m,2),null),$.sl($.ix(m,1),$.ix(m,2),null,null)];
i=$.b_maxk([0,1],((i)=>SR.dist(SR.segs($.ix(h,i)),SR.segs($.ix(w,$.ix(ks,i))))));
return [$.ix(CON,$.ix(ks,i)),$.ix(m,1),$.ix(w,$.ix(ks,i))];
},['c','e','q'],false);
heard=$.fn(function(c,e,q){let m,o,s,x,z,a,b,w,h,sn,nm,i,hs,k;m=$.ix($.ix(NM,c),e);
o=[];
s=hst(c,q);
if(($.ix(m,0)==='H')){for(let $t192=$.it($.ix(m,1)),$t193=0;$t193<$t192.length;$t193++){x=$t192[$t193];for(let $t194=$.it($.m_get(FX.ALIKE_H,x,'')),$t195=0;$t195<$t194.length;$t195++){z=$t194[$t195];{const $t196=hsay(x,s),$t197=hsay(z,s);a=$t196;b=$t197;}
if($.t($.eq(a,b))){$.m_append(o,[x,z,$.m_join('',a),$.m_join('',b)]);
}
}
}
}else {w=words(c,q);
h=[$.sl($.ix(m,1),null,$.ix(m,2),null),$.sl($.ix(m,1),$.ix(m,2),null,null)];
sn=SN(c,q);
nm=$.gk($.ix(E,e),'name');
for(let $t198=$.it(nm),$t199=0;$t199<$t198.length;$t199++){i=$t199;x=$t198[$t199];hs=SR.segs($.ix(h,i));
for(let $t200=0,$t201=12;$t200<$t201;$t200++){k=$t200;if(($.t($.le(SR.dist(hs,$.ix($.ix(sn,k),1)),$.gk(SR.P,'LOAN')))&&!$.in($.ix(CON,k),nm))){$.m_append(o,[x,$.ix(CON,k),$.ix(h,i),$.ix(w,k)]);
}
}
}
}
return ($.t(o)?$.ix(o,$.mod(h01('hd',$.fd(c,1),e),$.b_len(o))):null);
},['c','e','q'],false);
dm=$.D([]);
wj_=$.D([]);
wj=$.fn(function(c,q){let k;k=$.add($.mul(c,NQ),q);
if(!$.in(k,wj_)){$.set(wj_,k,$.m_join(' ',words(c,q)));
}
return $.ix(wj_,k);
},['c','q'],false);
drift=$.fn(function(c,e,q){let f,a,b,k;f=$.ix(E,e);
{const $t202=SN($.gk(f,'c'),$.gk(f,'q')),$t203=SN(c,q);a=$t202;b=$t203;}
k=$.add((''+$.fmt($.gk(f,'c'),'')+','+$.fmt($.gk(f,'q'),'')+','),wj(c,q));
if(!$.in(k,dm)){$.set(dm,k,SR.gap('phone',a,b));
}
return $.max2($.ix(dm,k),(($.t($.eq($.ix(F,$.gk(f,'c')),0))&&$.t($.lt($.gk(f,'y'),(-1000))))?$.fd($.sub($.min2($.ix(Y,q),(-1000)),$.gk(f,'y')),4):0));
},['c','e','q'],false);
shift=$.b_defaultdict($.b_set);
for(let $t204=0,$t205=n;$t204<$t205;$t204++){c=$t204;a=$.ix($.gk(C,'ch'),c);
for(let $t206=$.it($.b_range(0,$.b_len(a),2)),$t207=0;$t207<$t206.length;$t207++){i=$t206[$t207];if($.t($.lt($.ix(a,i),0))){$.m_add($.ix(shift,$.ix(a,$.add(i,1))),c);
}
}
}
god=$.fn(function(c){return $.b_maxk($.add($.b_list(ROOT),[LAMP,OATH]),((b)=>$.ix($.ix(S,c),b)));
},['c'],false);
code=$.fn(function(v){let r,x;r=0;
for(let $t208=$.it($.b_reversed(v)),$t209=0;$t209<$t208.length;$t209++){x=$t208[$t209];r=$.add($.mul(r,5),x);
}
return r;
},['v'],false);
arrive=$.fn(function(c,e,y,q,j){let v;v=($.t($.ge(j,0))?$.gk($.ix($.ix(T,j),e),'v'):$.mul([0],7));
$.set($.ix(T,c),e,LR.fresh(v,y));
$.set($.ix(NM,c),e,($.t($.ge(j,0))?carry($.ix($.ix(NM,j),e),j,c,q):name0($.ix(E,e),c,q)));
$.set($.ix(SINCE,c),e,y);
$.set($.ix(LOOSE,c),e,null);
$.set($.ix(XT,c),e,($.t($.ge(j,0))?$.b_list($.ix($.ix(XT,j),e)):[null,null,null]));
$.m_append($.ix($.ix(AT,c),e),[q,j,y,$.b_len($.ix($.ix(LOGT,c),e)),code(v)]);
$.m_append($.ix($.ix(FULL,c),e),[y,$.b_list(v),[]]);
},['c','e','y','q','j'],false);
imgs=(($t210)=>$.fn(function(q,memo_=$t210){let at;at=$.fn(function(c,m,q){let k,a,r,L,i,x;k=[c,m,q];
if($.in(k,memo_)){return $.ix(memo_,k);
}
a=$.ix($.ix($.gk(I,'at'),c),m);
if((!$.t(a)||$.t($.gt($.ix(a,0),q)))){r=null;
}else {r=$.b_list(($.t($.lt($.ix(a,1),0))?$.ix($.ix($.gk(I,'proto'),m),$.ix(F,c)):at($.ix(a,1),m,$.sub($.ix(a,0),1))));
L=$.ix($.ix($.gk(I,'log'),c),m);
for(let $t211=$.it($.b_range(0,$.b_len(L),6)),$t212=0;$t212<$t211.length;$t212++){i=$t211[$t212];if($.t($.gt($.ix(L,i),q))){break;
}
x=$.ix($.ix($.gk(I,'inv'),$.ix(L,(i+1))),1);
$.set(r,$.shr(x,3),$.and(x,7));
}
}
$.set(memo_,k,r);
return r;
},['c','m','q'],false);
return (()=>{const $r=[];for(let $t213=0,$t214=n;$t213<$t214;$t213++){const c=$t213;$r.push((()=>{const $r=[];for(let $t215=0,$t216=$.b_len($.gk(I,'motifs'));$t215<$t216;$t215++){const m=$t215;$r.push(at(c,m,q));}return $r;})());}return $r;})();
},['q','memo_'],false))($.D([]));
W_=LR.WEIGHT;
MP=($.t(I)?(()=>{const $r=[];for(let $t217=$.it($.gk(I,'motifs')),$t218=0;$t218<$t217.length;$t218++){const m=$t217[$t218];$r.push($.b_len($.gk(m,'parts')));}return $r;})():[]);
pct=$.fn(function(s){let o;o=(()=>{const $r=[];for(let $t219=$.it(s),$t220=0;$t220<$t219.length;$t220++){const x=$t219[$t220];$r.push($.fd(x,1000));}return $r;})();
{const $t221=o,$t222=$.m_index(o,$.b_max(o));$.set($t221,$t222,$.iadd($.ix($t221,$t222),$.sub(100,$.b_sum(o))));}
return o;
},['s'],false);
{class Feat$c{constructor(q){const s=this;let im;s.f=$.mul($.np.array((()=>{const $r=[];for(let $t223=$.it(S),$t224=0;$t224<$t223.length;$t224++){const x=$t223[$t224];$r.push(pct(x));}return $r;})(),$.np.int64),10);
s.t=$.np.array((()=>{const $r=[];for(let $t225=0,$t226=n;$t225<$t226;$t225++){const c=$t225;$r.push((()=>{const $r=[];for(let $t227=$.it($.ix(T,c)),$t228=0;$t228<$t227.length;$t228++){const x=$t227[$t228];$r.push(($.t(x)?$.gk(x,'v'):$.mul([9],7)));}return $r;})());}return $r;})(),$.np.int8);
s.th=$.np.array((()=>{const $r=[];for(let $t229=0,$t230=n;$t229<$t230;$t229++){const c=$t229;$r.push((()=>{const $r=[];for(let $t231=$.it($.ix(T,c)),$t232=0;$t232<$t231.length;$t232++){const x=$t231[$t232];$r.push((x!=null));}return $r;})());}return $r;})());
s.l=$.np.array((()=>{const $r=[];for(let $t233=0,$t234=n;$t233<$t234;$t233++){const c=$t233;$r.push($.ix($.ix(LG,c),q));}return $r;})());
s.fam=$.np.array(F);
im=imgs(q);
s.p=(()=>{const $r=[];for(let $t235=0,$t236=$.b_len(MP);$t235<$t236;$t235++){const m=$t235;$r.push($.np.array((()=>{const $r=[];for(let $t237=0,$t238=n;$t237<$t238;$t237++){const c=$t237;$r.push(($.t($.ix($.ix(im,c),m))?$.ix($.ix(im,c),m):$.mul([9],$.ix(MP,m))));}return $r;})()));}return $r;})();
s.ph=$.np.array((()=>{const $r=[];for(let $t239=0,$t240=n;$t239<$t240;$t239++){const c=$t239;$r.push((()=>{const $r=[];for(let $t241=0,$t242=$.b_len(MP);$t241<$t242;$t241++){const m=$t241;$r.push(($.ix($.ix(im,c),m)!=null));}return $r;})());}return $r;})());
s.s=$.np.array((()=>{const $r=[];for(let $t243=0,$t244=n;$t243<$t244;$t243++){const c=$t243;$r.push((($.ix($.ix(SF,c),q)==null)?(-1):$.ix($.ix(SF,c),q)));}return $r;})());
s.c=$.D([]);
}
bond(k){const s=this;let o,few;{const $t245=$.u(fast.alike([$.at(s,'f'),$.at(s,'t'),$.at(s,'th'),$.at(s,'l'),$.at(s,'fam'),$.at(s,'p'),$.at(s,'ph'),$.at(s,'s')],k,$.gk(LR.P,'TALES')));o=$t245[0];few=$t245[1];}
return [$.D([['faith',$.ix(o,0)],['tale',$.ix(o,1)],['lang',$.ix(o,2)],['pic',$.ix(o,3)],['script',$.ix(o,4)]]),few];
}
kin(k){const s=this;let o,few,g;if(!$.in(k,$.at(s,'c'))){{const $t246=$.u(s.bond(k));o=$t246[0];few=$t246[1];}
g=(()=>{const $r=$.D();for(let $t247=$.it(o),$t248=0;$t248<$t247.length;$t248++){const x=$t247[$t248];$r.set(x,$.mul($.mul($.ix(W_,x),((x==='tale')?few:$.gk(LR.P,'TALES'))),$.ge($.ix(o,x),0)));}return $r;})();
$.set($.at(s,'c'),k,[$.fd($.b_sum((()=>{const $r=[];for(let $t249=$.it(o),$t250=0;$t250<$t249.length;$t250++){const x=$t249[$t250];$r.push($.mul($.ix(g,x),$.ix(o,x)));}return $r;})()),$.np.maximum(1,$.b_sum($.m_values(g)))),o]);
}
return $.ix($.ix($.at(s,'c'),k),0);
}
}$.fn(Feat$c.prototype.bond,['k'],false);$.fn(Feat$c.prototype.kin,['k'],false);Feat=(...a)=>new Feat$c(...a);}
rowof=$.fn(function(c,q){let im;im=$.ix(imgs(q),c);
return $.D([['faith',(()=>{const $r=[];for(let $t251=$.it(pct($.ix(S,c))),$t252=0;$t252<$t251.length;$t252++){const x=$t251[$t252];$r.push($.mul(x,10));}return $r;})()],['tale',(()=>{const $r=[];for(let $t253=$.it($.ix(T,c)),$t254=0;$t254<$t253.length;$t254++){const x=$t253[$t254];$r.push(($.t(x)?$.gk(x,'v'):null));}return $r;})()],['lang',[$.ix($.ix(LG,c),q),$.ix($.ix(FQ,c),q)]],['pic',im],['script',$.ix($.ix(SF,c),q)]]);
},['c','q'],false);
CU=(()=>{const $r=[];for(let $t255=0,$t256=7;$t255<$t256;$t255++){const f=$t255;$r.push($.D([['c',$.b_maxk((()=>{const $r=[];for(let $t257=0,$t258=n;$t257<$t258;$t257++){const c=$t257;if($.t($.eq($.ix(F,c),f))){$r.push(c);}}return $r;})(),((c)=>{let $t259;return ($.t($t259=$.gk($.ix(P,c),'p'))?$t259:0)}))],['n',$.ix(['瀾川','朔野','椰海','恆原','沙洲','東嶼','雪原'],f)],['a',0],['b',null],['p',(-1)],['f',f]]));}return $r;})();
CS=(()=>{const $r=[];for(let $t260=0,$t261=n;$t260<$t261;$t260++){const c=$t260;$r.push($.D([['cur',$.ix(F,c)],['to',null],['since',null]]));}return $r;})();
CL=(()=>{const $r=[];for(let $t262=0,$t263=n;$t262<$t263;$t262++){const c=$t262;$r.push([0,$.ix(F,c),(-1)]);}return $r;})();
CORE=(()=>{const $r=[];for(let $t264=$.it(CU),$t265=0;$t265<$t264.length;$t265++){const _=$t264[$t265];$r.push([]);}return $r;})();
near2=(()=>{const $r=[];for(let $t266=0,$t267=n;$t266<$t267;$t266++){const _=$t266;$r.push([]);}return $r;})();
twin=$.D([]);
thin=$.D([]);
CHK=0;
cores=$.fn(function(k,q){let z;z=$.b_sorted((()=>{const $r=[];for(let $t268=0,$t269=n;$t268<$t269;$t268++){const c=$t268;if($.t($.eq($.gk($.ix(CS,c),'cur'),k))){$r.push(c);}}return $r;})(),((c)=>[$.neg(pop(c,q)),c]),false);
return $.sl(z,null,3,null);
},['k','q'],false);
culture=$.fn(function(y,q,log=true){let X,live,K,k,A,a,b,cnt,o,j,v,small,why,c,al,old,moved,new$,g,x,p,lone,s,fr,_,par,nm,gain,z,me,mine;let $t294,$t295;
X=Feat(q);
live=(()=>{const $r=[];for(let $t270=$.it(CU),$t271=0;$t271<$t270.length;$t271++){const k=$t271;const u=$t270[$t271];if(($.gk(u,'b')==null)){$r.push(k);}}return $r;})();
K=(()=>{const $r=$.D();for(let $t272=$.it(live),$t273=0;$t273<$t272.length;$t273++){const k=$t272[$t273];$r.set(k,cores(k,q));}return $r;})();
for(let $t274=$.it($.b_list(live)),$t275=0;$t275<$t274.length;$t275++){k=$t274[$t275];if(!$.t($.ix(K,k))){$.set($.ix(CU,k),'b',q);
$.m_remove(live,k);
}
}
A=(()=>{const $r=$.D();for(let $t276=$.it(live),$t277=0;$t277<$t276.length;$t277++){const k=$t276[$t277];$r.set(k,$.fd($.b_sum((()=>{const $r=[];for(let $t278=$.it($.ix(K,k)),$t279=0;$t279<$t278.length;$t279++){const c=$t278[$t279];$r.push(X.kin(c));}return $r;})()),$.b_len($.ix(K,k))));}return $r;})();
if($.t($.lt(CHK,40))){{const $t280=$.fd($.mul(h01('a',y),n),1000),$t281=$.fd($.mul(h01('b',y),n),1000);a=$t280;b=$t281;}

CHK=$.iadd(CHK,1);
}
cnt=$.b_Counter((()=>{const $r=[];for(let $t282=0,$t283=n;$t282<$t283;$t282++){const c=$t282;$r.push($.gk($.ix(CS,c),'cur'));}return $r;})());
for(let $t284=$.it($.b_sorted(live,((k)=>$.b_sum((()=>{const $r=[];for(let $t286=0,$t287=n;$t286<$t287;$t286++){const c=$t286;if($.t($.eq($.gk($.ix(CS,c),'cur'),k))){$r.push(pop(c,q));}}return $r;})())),false)),$t285=0;$t285<$t284.length;$t285++){k=$t284[$t285];o=(()=>{const $r=[];for(let $t288=$.it(live),$t289=0;$t289<$t288.length;$t289++){const j=$t288[$t289];if(($.t($.ne(j,k))&&($.gk($.ix(CU,j),'b')==null))){$r.push(j);}}return $r;})();
if((!$.t(o)||($.gk($.ix(CU,k),'b')!=null))){continue;
}
j=$.b_maxk(o,((j)=>[$.fd($.b_sum((()=>{const $r=[];for(let $t290=$.it($.ix(K,k)),$t291=0;$t291<$t290.length;$t291++){const c=$t290[$t291];$r.push($.b_int($.ix($.ix(A,j),c)));}return $r;})()),$.b_len($.ix(K,k))),$.neg(j)]));
v=$.fd($.b_sum((()=>{const $r=[];for(let $t292=$.it($.ix(K,k)),$t293=0;$t293<$t292.length;$t293++){const c=$t292[$t293];$r.push($.b_int($.ix($.ix(A,j),c)));}return $r;})()),$.b_len($.ix(K,k)));
small=$.lt($.ix(cnt,k),$.gk(LR.P,'BAND'));
why=($.t($t294=($.t($t295=$.ge(v,$.gk(LR.P,'FUSE')))?$.ge($.sub(y,$.ix(Y,$.gk($.ix(CU,k),'a'))),300):$t295))?$t294:small);
if(!$.t(why)){$.m_pop(twin,k,null);
continue;
}
if($.t($.ne($.ix($.m_setdefault(twin,k,[j,y]),0),j))){$.set(twin,k,[j,y]);
}
if($.t($.ge($.sub(y,$.ix($.ix(twin,k),1)),$.mul($.mul(G,$.gk(LR.P,'HOLD')),($.t(small)?1:2))))){for(let $t296=0,$t297=n;$t296<$t297;$t296++){c=$t296;if($.t($.eq($.gk($.ix(CS,c),'cur'),k))){$.set(CS,c,$.D([['cur',j],['to',null],['since',null]]));
{const $t298=CL,$t299=c;$.set($t298,$t299,$.iadd($.ix($t298,$t299),[q,j,6]));}
}
}
$.set($.ix(CU,k),'b',q);
$.set($.ix(CU,k),'m',j);
{const $t300=cnt,$t301=j;$.set($t300,$t301,$.iadd($.ix($t300,$t301),$.ix(cnt,k)));}
$.set(cnt,k,0);
}
}
live=(()=>{const $r=[];for(let $t302=$.it(live),$t303=0;$t303<$t302.length;$t303++){const k=$t302[$t303];if(($.gk($.ix(CU,k),'b')==null)){$r.push(k);}}return $r;})();
for(let $t304=0,$t305=n;$t304<$t305;$t304++){c=$t304;al=(()=>{const $r=$.D();for(let $t306=$.it(live),$t307=0;$t307<$t306.length;$t307++){const k=$t306[$t307];$r.set(k,$.b_int($.ix($.ix(A,k),c)));}return $r;})();
old=$.gk($.ix(CS,c),'cur');
{const $t308=$.u(LR.settle($.ix(CS,c),y,al));$.set(CS,c,$t308[0]);moved=$t308[1];}
if($.t(moved)){new$=$.gk($.ix(CS,c),'cur');
g=$.D([]);
for(let $t309=$.it(W_),$t310=0;$t310<$t309.length;$t310++){x=$t309[$t310];p=($.t($.m_get(K,old))?$.div($.b_sum((()=>{const $r=[];for(let $t311=$.it($.ix(K,old)),$t312=0;$t312<$t311.length;$t312++){const k=$t311[$t312];$r.push(Math.max(0,$.b_int($.ix($.ix($.ix($.ix($.at(X,'c'),k),1),x),c))));}return $r;})()),$.b_len($.ix(K,old))):0);
$.set(g,x,$.mul($.ix(W_,x),$.sub($.div($.b_sum((()=>{const $r=[];for(let $t313=$.it($.ix(K,new$)),$t314=0;$t314<$t313.length;$t314++){const k=$t313[$t314];$r.push(Math.max(0,$.b_int($.ix($.ix($.ix($.ix($.at(X,'c'),k),1),x),c))));}return $r;})()),$.b_len($.ix(K,new$))),p)));
}
{const $t315=CL,$t316=c;$.set($t315,$t316,$.iadd($.ix($t315,$t316),[q,new$,$.m_index($.b_list(W_),$.b_maxk(g,$.bm(g,'get')))]));}
}
}
lone=(()=>{const $r=$.b_set();for(let $t317=0,$t318=n;$t317<$t318;$t317++){const c=$t317;if((($.gk($.ix(CS,c),'to')==='new')&&$.t($.ge($.sub(y,$.gk($.ix(CS,c),'since')),$.mul(G,$.gk(LR.P,'HOLD')))))){$r.add(c);}}return $r;})();
while($.t(lone)){s=$.b_maxk(lone,((c)=>[pop(c,q),$.neg(c)]));
v=X.kin(s);
g=$.b_set([s]);
fr=[s];
while($.t(fr)){c=$.m_pop(fr);
for(let $t319=$.it($.ix(NB,c)),$t320=0;$t320<$t319.length;$t320++){const $t321=$.u($t319[$t320]);j=$t321[0];_=$t321[1];if(($.in(j,lone)&&!$.in(j,g)&&$.t($.ge($.ix(v,j),$.add($.gk(LR.P,'ALIKE'),$.gk(LR.P,'STAY')))))){$.m_add(g,j);
$.m_append(fr,j);
}
}
}
lone=$.isub(lone,g);
if($.t($.lt($.b_len(g),$.gk(LR.P,'BAND')))){continue;
}
par=$.ix($.ix($.m_most_common($.b_Counter((()=>{const $r=[];for(let $t322=$.it(g),$t323=0;$t323<$t322.length;$t323++){const c=$t322[$t323];$r.push($.gk($.ix(CS,c),'cur'));}return $r;})()),1),0),0);
nm=(()=>{for(let $t324=$.it($.b_sorted(g,((c)=>[$.neg(pop(c,q)),c]),false)),$t325=0;$t325<$t324.length;$t325++){const c=$t324[$t325];if((()=>{for(let $t326=$.it(CU),$t327=0;$t327<$t326.length;$t327++){const u=$t326[$t327];if(!$.t($.ne($.gk(u,'n'),$.gk($.ix(P,c),'n'))))return false;}return true;})()){return $.gk($.ix(P,c),'n');}}return $.gk($.ix(P,s),'n');})();
$.m_append(CU,$.D([['c',s],['n',nm],['a',q],['b',null],['p',par],['f',$.ix(F,s)]]));
$.m_append(CORE,[]);
k=($.b_len(CU)-1);
gain=(()=>{const $r=$.D();for(let $t328=$.it(W_),$t329=0;$t329<$t328.length;$t329++){const x=$t328[$t329];$r.set(x,($.t($.m_get(K,par))?$.mul($.ix(W_,x),$.sub(1000,$.div($.b_sum((()=>{const $r=[];for(let $t330=$.it($.ix(K,par)),$t331=0;$t331<$t330.length;$t331++){const z=$t330[$t331];$r.push(Math.max(0,$.b_int($.ix($.ix($.ix($.ix($.at(X,'c'),z),1),x),s))));}return $r;})()),$.b_len($.ix(K,par))))):0));}return $r;})();
for(let $t332=$.it(g),$t333=0;$t333<$t332.length;$t333++){c=$t332[$t333];$.set(CS,c,$.D([['cur',k],['to',null],['since',null]]));
{const $t334=CL,$t335=c;$.set($t334,$t335,$.iadd($.ix($t334,$t335),[q,k,$.m_index($.b_list(W_),$.b_maxk(gain,$.bm(gain,'get')))]));}
}
}
if($.t(log)){live=(()=>{const $r=[];for(let $t336=$.it(CU),$t337=0;$t337<$t336.length;$t337++){const k=$t337;const u=$t336[$t337];if(($.gk(u,'b')==null)){$r.push(k);}}return $r;})();
for(let $t338=$.it(live),$t339=0;$t339<$t338.length;$t339++){k=$t338[$t339];z=cores(k,q);
if($.t($.ne(($.t($.ix(CORE,k))?$.ix($.ix($.ix(CORE,k),(-1)),1):null),z))){$.m_append($.ix(CORE,k),[q,z]);
}
}
for(let $t340=0,$t341=n;$t340<$t341;$t340++){c=$t340;me=$.gk($.ix(CS,c),'cur');
o=(()=>{const $r=[];for(let $t342=$.it([]),$t343=0;$t343<$t342.length;$t343++){const z=$t342[$t343];$r.push(($.in(z,$.at(X,'c'))?$.b_int($.ix($.ix($.ix($.at(X,'c'),z),0),c)):0));}return $r;})();
al=(()=>{const $r=[];for(let $t344=$.it(live),$t345=0;$t345<$t344.length;$t345++){const k=$t344[$t345];if(($.in(k,K)&&$.t($.ix(K,k)))){$r.push([$.fd($.b_sum((()=>{const $r=[];for(let $t346=$.it($.ix(K,k)),$t347=0;$t347<$t346.length;$t347++){const z=$t346[$t347];$r.push($.b_int($.ix(X.kin(z),c)));}return $r;})()),$.b_len($.ix(K,k))),k]);}}return $r;})();
mine=(()=>{for(let $t348=$.it(al),$t349=0;$t349<$t348.length;$t349++){const $t350=$.u($t348[$t349]);const v=$t350[0];const k=$t350[1];if($.t($.eq(k,me))){return v;}}return null;})();
b=$.b_maxk((()=>{const $r=[];for(let $t351=$.it(al),$t352=0;$t352<$t351.length;$t352++){const $t353=$.u($t351[$t352]);const v=$t353[0];const k=$t353[1];if($.t($.ne(k,me))){$r.push([v,k]);}}return $r;})(),null,[0,(-1)]);
v=(((mine!=null)&&$.t($.ge($.ix(b,0),$.sub(mine,40)))&&$.t($.ge($.ix(b,0),$.sub($.gk(LR.P,'ALIKE'),60))))?$.ix(b,1):(-1));
if($.t($.ne(($.t($.ix(near2,c))?$.ix($.ix(near2,c),(-1)):(-1)),v))){{const $t354=near2,$t355=c;$.set($t354,$t355,$.iadd($.ix($t354,$t355),[q,v]));}
}
}
}
},['y','q','log'],false);
om=$.D([]);
open_=$.fn(function(k,c,q){let w,z;let $t356;w=($.t($t356=$.ix($.ix(own,c),q))?$t356:$.sub((-1),$.ix($.ix(LG,c),q)));
z=[k,w,$.fd($.ix(Y,q),300)];
if(!$.in(z,om)){$.set(om,z,$.add($.sub($.fd($.mul($.b_max((()=>{const $r=[];for(let $t357=Math.floor(((k==='L')?(-300):600)/300),$t358=$.add($.max2($.ix(z,2),Math.floor(((k==='L')?(-300):600)/300)),1);$t357<$t358;$t357++){const t=$t357;$r.push(h01('op',k,w,t));}return $r;})()),6),10),300),DL.v('lor.OPEN')));
}
return $.ix(om,z);
},['k','c','q'],false);
rate=$.fn(function(c,q){return ($.t($.ix($.ix($.ix(U,11),c),q))?12:($.t($.ix($.ix($.ix(U,6),c),q))?6:3));
},['c','q'],false);
WORTHY=['flood','fever','gate','lamp','unite','trek'];
SH=(()=>{const $r=[];for(let $t359=0,$t360=n;$t359<$t360;$t359++){const _=$t359;$r.push($.D([]));}return $r;})();
SHL=[];
SEA=(()=>{const $r=$.b_set();for(let $t361=$.it($.gk(D,'T')),$t362=0;$t362<$t361.length;$t362++){const t=$t361[$t362];if($.t($.gk(t,'s'))){$r.add([$.sub($.ix($.gk(t,'id'),0),1),$.sub($.ix($.gk(t,'id'),(-1)),1)]);}}return $r;})();
SEA=$.ior(SEA,(()=>{const $r=$.b_set();for(let $t363=$.it(SEA),$t364=0;$t364<$t363.length;$t364++){const $t365=$.u($t363[$t364]);const a=$t365[0];const b=$t365[1];$r.add([b,a]);}return $r;})());
PORT=$.b_defaultdict($.b_dict);
for(let $t366=0,$t367=n;$t366<$t367;$t366++){a=$t366;for(let $t368=0,$t369=n;$t368<$t369;$t368++){b=$t368;if(($.t($.ne(a,b))&&$.t($.m_get($.ix(P,a),'s'))&&$.t($.m_get($.ix(P,b),'s')))){r=$.dist($.gk($.ix(P,a),'s'),$.gk($.ix(P,b),'s'));
if($.t($.lt(r,760))){$.set($.ix(PORT,a),b,r);
}
}
}
}
HADN=(()=>{const $r=[];for(let $t370=0,$t371=n;$t370<$t371;$t370++){const _=$t370;$r.push($.b_set());}return $r;})();
PN=(()=>{const $r=[];for(let $t372=0,$t373=n;$t372<$t373;$t372++){const c=$t372;$r.push($.D([['name',$.gk($.ix(P,c),'n')],['last',null],['since',$.D([])]]));}return $r;})();
PNL=(()=>{const $r=[];for(let $t374=0,$t375=n;$t374<$t375;$t374++){const _=$t374;$r.push([]);}return $r;})();
PLL=(()=>{const $r=[];for(let $t376=0,$t377=n;$t376<$t377;$t376++){const _=$t376;$r.push([]);}return $r;})();
DECREE=[];
stats=$.D([['leg',$.D([])],['god',$.D([])]]);
tick=$.fn(function(y,q,dt,first){let e,f,b,c0,z,c,new$,j,w,kin_,age,snap,o,cp,pull,near_,x,sj,s,p,t,saint,snapT,gone,v,rdb,firm,dr,m,cs,hp,ad,mist,safe,g,k,who,to,lg,r,src,by,far,go,old,e0,held,slow,nm,k_,keep;let $t394,$t425,$t461,$t462,$t465,$t478,$t479,$t480,$t481,$t482;for(let $t378=$.it(E),$t379=0;$t379<$t378.length;$t379++){e=$t379;f=$t378[$t379];if($.t($.lt(y,$.gk(f,'y')))){continue;
}
if((($.ix($.ix(T,$.gk(f,'c')),e)==null)&&!$.t($.ix($.ix(AT,$.gk(f,'c')),e)))){arrive($.gk(f,'c'),e,y,q,(-1));
}
b=$.ix(BOOK,e);
c0=$.gk(f,'c');
if((b==null)){z=(()=>{const $r=[];for(let $t380=0,$t381=n;$t380<$t381;$t380++){const c=$t380;if(($.t($.ix($.ix(T,c),e))&&$.t($.ix($.ix(lit,c),q))&&$.t($.le($.ix($.gk(f,'hop'),c),6))&&$.t($.eq($.ix($.ix(LG,c),q),$.ix($.ix(LG,c0),q))))){$r.push(c);}}return $r;})();
if(($.t(z)&&$.t($.lt(h01('bk',e,y),$.fd($.mul($.mul((($.t($.lt($.sub(y,$.gk(f,'y')),90))||$.t($.ge(level_(c0,e),2)))?400:120),DL.v('lor.WRITE')),dt),30))))){c=$.b_mink(z,((c)=>[$.ix($.gk(f,'hop'),c),c]));
$.set(BOOK,e,$.D([['y',y],['c',c],['q',q],['f',$.ix($.ix(SF,c),q)],['u',unit(c,q)],['v',$.b_list($.gk($.ix($.ix(T,c),e),'v'))],['nm',tell($.ix($.ix(NM,c),e),c,q)]]));
}
}
new$=[];
for(let $t382=0,$t383=n;$t382<$t383;$t382++){c=$t382;if((($.ix($.ix(T,c),e)!=null)||($.t($.ix($.ix(GONE,c),e))&&$.t($.lt($.sub(y,$.ix($.ix(GONE,c),e)),600))))){continue;
}
for(let $t384=$.it($.ix(NB,c)),$t385=0;$t385<$t384.length;$t385++){const $t386=$.u($t384[$t385]);j=$t386[0];w=$t386[1];if(($.ix($.ix(T,j),e)==null)){continue;
}
kin_=($.t($.eq($.ix($.ix(LG,c),q),$.ix($.ix(LG,j),q)))?900:($.t($.eq($.ix($.ix(FQ,c),q),$.ix($.ix(FQ,j),q)))?620:100));
if(($.t($.ix($.ix(own,c),q))&&$.t($.eq($.ix($.ix(own,c),q),$.ix($.ix(own,j),q))))){kin_=Math.floor((kin_*115)/100);
}
age=$.sub(y,$.ix($.ix(SINCE,j),e));
if(($.t($.lt(h01('go',e,$.min2(c,j),$.max2(c,j)),$.fd($.mul($.fd($.mul(w,kin_),1000),($.t($.ix($.ix($.ix(U,6),c),q))?1100:($.t($.ix($.ix(lit,c),q))?1000:850))),1000)))&&$.t($.ge(age,($.t($.lt($.sub(y,$.gk(f,'y')),90))?20:$.add(60,$.fd(h01('w',e,c),5))))))){$.m_append(new$,[c,j]);
break;
}
}
}
for(let $t387=$.it(new$),$t388=0;$t388<$t387.length;$t388++){const $t389=$.u($t387[$t388]);c=$t389[0];j=$t389[1];arrive(c,e,y,q,j);
}
}
snap=(()=>{const $r=[];for(let $t390=$.it(S),$t391=0;$t391<$t390.length;$t391++){const x=$t390[$t391];$r.push($.b_list(x));}return $r;})();
for(let $t392=0,$t393=n;$t392<$t393;$t392++){c=$t392;if(($.t($.le($.ix($.ix(FA,c),0),y))&&$.t($.eq($.ix($.ix(S,c),LAMP),0))&&$.t($.ne($.ix($.ix(FA,c),1),(-2)))&&!$.t($.ix($.ix(snap,c),LAMP)))){seed(c,LAMP,600);
}
if(($.in(c,OA)&&$.t($.le($.ix($.ix(OA,c),0),y))&&$.t($.eq($.ix($.ix(S,c),OATH),0)))){seed(c,OATH,600);
}
if(($.t($.ix($.ix($.ix(U,11),c),q))&&$.t($.eq($.ix($.ix(S,c),NONE),0)))){seed(c,NONE,4000);
}
w=($.t($t394=$.b_sum((()=>{const $r=[];for(let $t395=$.it($.ix(NB,c)),$t396=0;$t396<$t395.length;$t396++){const $t397=$.u($t395[$t396]);const _=$t397[0];const x=$t397[1];$r.push(x);}return $r;})()))?$t394:1);
o=$.ix($.ix(own,c),q);
cp=($.t(o)?$.ix(snap,$.ix(cap,o)):null);
pull=[];
near_=$.mul([0],NF);
for(let $t398=$.it($.ix(NB,c)),$t399=0;$t399<$t398.length;$t399++){const $t400=$.u($t398[$t399]);j=$t400[0];x=$t400[1];sj=$.ix(snap,j);
for(let $t401=0,$t402=NF;$t401<$t402;$t401++){b=$t401;if($.t($.ix(sj,b))){{const $t403=near_,$t404=b;$.set($t403,$t404,$.iadd($.ix($t403,$t404),$.mul($.ix(sj,b),x)));}
}
}
}
for(let $t405=0,$t406=NF;$t405<$t406;$t405++){b=$t405;s=$.ix($.ix(S,c),b);
if(!$.t(s)){$.m_append(pull,0);
continue;
}
p=$.add($.add(300,$.fd($.fd($.ix(near_,b),w),500)),($.t(cp)?$.fd($.ix(cp,b),1000):0));
if($.t($.lt(b,7))){p=$.iadd(p,$.fd($.fd($.mul($.sub(LR.WHOLE,s),$.sub(LR.WHOLE,$.ix($.ix(S,c),OATH))),LR.WHOLE),450));
}else if($.t($.eq(b,LAMP))){p=$.iadd(p,$.sub($.add(DL.v('lor.LAMP'),open_('L',c,q)),$.fd(s,120)));
}else if($.t($.eq(b,OATH))){p=$.iadd(p,$.add(DL.v('lor.OATH'),open_('O',c,q)));
}else if($.t($.eq(b,NONE))){p=$.iadd(p,$.sub($.add($.add(($.t($.ix($.ix($.ix(U,9),c),q))?200:0),($.t($.ix($.ix($.ix(U,11),c),q))?DL.v('lor.NONE'):(-500))),($.t($.ix($.ix($.ix(U,13),c),q))?150:0)),$.fd(s,45)));
}else {e=$.sub(b,NB_);
t=$.ix($.ix(T,c),e);
p=$.iadd(p,$.sub((($.t(t)&&$.t($.eq($.ix($.gk(t,'v'),0),3)))?580:(($.t(t)&&$.t($.eq($.ix($.gk(t,'v'),0),4)))?420:($.in(e,$.ix(SH,c))?340:(-200)))),$.fd(s,60)));
}



$.m_append(pull,p);
}
$.set(S,c,LR.turn($.ix(S,c),pull,dt));
}
if(($.t($.ge(y,OY))&&$.t($.lt(y,1950)))){for(let $t407=$.it($.b_sorted(OA,null,false)),$t408=0;$t408<$t407.length;$t408++){c=$t407[$t408];for(let $t409=$.it($.ix(NB,c)),$t410=0;$t410<$t409.length;$t410++){const $t411=$.u($t409[$t410]);j=$t411[0];w=$t411[1];if((!$.in(j,OA)&&$.t($.ge($.sub(y,$.ix($.ix(OA,c),0)),30))&&$.t($.gt($.ix($.ix(S,c),OATH),2500))&&$.t($.lt(h01('oa',c,j,y),$.fd($.mul($.fd($.mul($.mul(w,($.t($.eq($.ix($.ix(LG,c),q),$.ix($.ix(LG,j),q)))?420:($.t($.eq($.ix($.ix(FQ,c),q),$.ix($.ix(FQ,j),q)))?330:240))),DL.v('lor.OATHGO')),1000),dt),30))))){$.set(OA,j,[y,c]);
}
}
}
}
saint=$.D([]);
if(($.t($.le((-600),y))&&$.t($.lt(y,1900)))){for(let $t412=$.it($.m_items(cap)),$t413=0;$t413<$t412.length;$t413++){const $t414=$.u($t412[$t413]);o=$t414[0];c0=$t414[1];if(($.t($.ne($.ix($.ix(own,c0),q),o))||!$.t($.ix($.ix(lit,c0),q)))){continue;
}
for(let $t415=0,$t416=NE;$t415<$t416;$t415++){e=$t415;t=$.ix($.ix(T,c0),e);
if(($.t(t)&&$.t($.lt($.ix($.gk(t,'v'),0),3))&&$.t($.ge(LR.level($.gk(t,'v')),2))&&$.in($.gk($.ix(E,e),'k'),WORTHY)&&$.t($.ge($.sub(y,$.gk($.ix(E,e),'y')),120))&&$.t($.lt($.ix($.ix(S,c0),OATH),50000))&&$.t($.lt(h01('st',o,e,y),$.fd($.mul(60,dt),30))))){$.sett(saint,[o,e],1);
$.m_append(DECREE,[y,o,e]);
}
}
}
}
snapT=(()=>{const $r=[];for(let $t417=0,$t418=n;$t417<$t418;$t417++){const c=$t417;$r.push((()=>{const $r=[];for(let $t419=$.it($.ix(T,c)),$t420=0;$t420<$t419.length;$t420++){const x=$t419[$t420];$r.push(($.t(x)?$.gk(x,'v'):null));}return $r;})());}return $r;})();
for(let $t421=$.it(E),$t422=0;$t422<$t421.length;$t422++){e=$t422;f=$t421[$t422];gone=$.sub(y,$.gk(f,'y'));
for(let $t423=0,$t424=n;$t423<$t424;$t423++){c=$t423;t=$.ix($.ix(T,c),e);
if(((t==null)||$.t($.lt(gone,$.mul(G,$.gk(LR.P,'LIVE')))))){continue;
}
v=$.gk(t,'v');
rdb=reads(c,q,$.ix(BOOK,e));
firm=($.t($t425=rdb)?$.ix($.ix($.ix(U,6),c),q):$t425);
dr=($.t(NOLANG)?0:drift(c,e,q));
m=($.t(rdb)?rate(c,q):1);
cs=[];
hp=$.ix($.gk(f,'hop'),c);
if(($.t($.ix($.ix($.ix(U,11),c),q))&&$.t($.ge($.gk(f,'y'),1700))&&!$.t(rdb)&&$.t($.ix($.ix(lit,c),q)))){m=12;
}
ad=$.fn((p,to,cause,mean)=>{const r=$.tk();return $.m_append(cs,$.D([['part',p],['to',to],['cause',cause],['ref',r],['more',$.b_int($.mul(lag($.ix(MEAN,mean),c,e,p,to,cause),m))]]));
},['p','to','cause','mean'],true);
mist=$.fn((p,to,cause,mean)=>{const r=$.tk();return ($.t($.ge(dr,$.gk(LR.P,'CLEAR')))?$.m_append(cs,$.D([['part',p],['to',to],['cause',cause],['ref',$.dm(r,$.D([['drift',dr]]))],['more',$.b_int($.mul(lag(LR.patience($.ix(MEAN,mean),dr),c,e,p,to,cause),m))]])):null);
},['p','to','cause','mean'],true);
if(($.t($.eq($.ix(v,5),0))&&!$.t(firm)&&$.t($.lt(y,$.gk(f,'dig'))))){$.kw(ad,[5,1,'dim','dim'],$.D([['gone',gone]]));
}
if($.t($.eq($.ix(v,0),0))){$.kw(ad,[0,1,'dim','who'],$.D([['gone',gone]]));
}
if(($.t($.lt($.ix(v,2),2))&&!$.t(firm))){$.kw(ad,[2,$.add($.ix(v,2),1),'grow',($.t($.eq($.ix(v,2),0))?'grow':'most')],$.D([['gone',gone]]));
}
if(($.t($.eq($.ix(v,6),0))&&!$.t(firm))){mist(6,1,'blur','alone');
}
if(!$.t(NOLANG)){safe=(($.ix($.ix($.ix(NM,c),e),0)==='H')?rdb:false);
if(($.t($.eq($.ix(v,1),0))&&!$.t(safe))){z=opq(c,e,q);
if($.t(z)){$.kw(ad,[1,1,'worn','worn'],$.D([['a',$.ix(z,0)],['x',$.ix(z,1)],['y',$.ix(z,2)]]));
}
}
if(($.t($.lt($.ix(v,1),2))&&!$.t(safe))){z=hrd(c,e,q);
if($.t(z)){$.kw(ad,[1,2,'heard','heard'],$.D([['a',$.ix(z,0)],['b',$.ix(z,1)],['x',$.ix(z,2)],['y',$.ix(z,3)]]));
}
}
}
if(($.t($.eq($.ix(v,4),0))&&$.t($.ge(hp,3))&&!$.t(firm)&&$.t($.lt(y,$.gk(f,'dig'))))){$.kw(ad,[4,1,'fit','fit'],$.D([['far',hp]]));
}
g=god(c);
if($.t($.eq($.ix(v,3),0))){$.kw(mist,[3,1,'awe','awe'],$.D([['god',g]]));
}
if(($.t($.eq($.ix(v,3),1))&&$.t($.lt($.ix($.ix(S,c),OATH),50000)))){$.kw(mist,[3,2,'awe','beast'],$.D([['god',g]]));
}
if(($.t($.eq($.ix(v,0),1))&&$.t($.eq($.ix(F,c),$.ix(F,$.gk(f,'c')))))){$.kw(mist,[0,2,'root','root'],$.D([['kin',$.gk(f,'c')]]));
}
if(($.t($.eq($.ix(v,0),1))&&$.t($.ne($.ix(F,c),$.ix(F,$.gk(f,'c')))))){mist(0,2,'blur','root');
}
if(($.t($.eq($.ix(v,0),2))&&($.t($.ix(v,3))||$.t($.ix(v,6)))&&$.t($.lt($.ix($.ix(S,c),OATH),50000))&&!$.t($.ix($.ix($.ix(U,11),c),q)))){$.kw(ad,[0,3,'pray','pray'],$.D([['since',(()=>{for(let $t426=$.it($.b_reversed($.ix($.ix(LOGT,c),e))),$t427=0;$t427<$t426.length;$t427++){const x=$t426[$t427];if($.t($.eq($.shr($.ix(x,1),3),0))){return $.ix(x,0);}}return y;})()]]));
}
if(($.in(e,$.ix(SH,c))&&$.t($.ge($.ix($.ix($.ix(SH,c),e),1),0))&&$.t($.lt($.ix(v,0),3)))){$.kw(ad,[0,$.add($.ix(v,0),1),'bring','bring'],$.D([['via',$.ix($.ix($.ix(SH,c),e),1)]]));
}
if(($.t($.eq($.ix(v,5),1))&&$.t($.ix(v,3))&&$.t($.ge(gone,600))&&!$.t(rdb)&&$.t($.lt(y,$.gk(f,'dig'))))){$.kw(ad,[5,2,'time','time'],$.D([['gone',gone]]));
}
if(($.t($.eq($.ix(v,6),1))&&$.t($.ix(v,0)))){z=(()=>{const $r=[];for(let $t428=0,$t429=NE;$t428<$t429;$t428++){const k=$t428;if(($.t($.ne(k,e))&&$.t($.ix($.ix(snapT,c),k))&&$.t($.ix($.ix($.ix(snapT,c),k),0))&&$.t($.ge(LR.level($.ix($.ix(snapT,c),k)),2))&&$.t($.gt($.sub(y,$.gk($.ix(E,k),'y')),300)))){$r.push(k);}}return $r;})();
if($.t(z)){k=$.b_mink(z,((k)=>[$.ne($.gk($.ix(E,k),'kin'),$.gk(f,'kin')),h01('jn',$.fd(c,1),e,k)]));
$.kw(ad,[6,2,'join','join'],$.dm($.D([['with',k]])));
}
}
for(let $t430=0,$t431=7;$t430<$t431;$t430++){p=$t430;o=$.b_Counter();
who=$.D([]);
for(let $t432=$.it($.ix(NB,c)),$t433=0;$t433<$t432.length;$t433++){const $t434=$.u($t432[$t433]);j=$t434[0];w=$t434[1];if($.t($.ix($.ix(snapT,j),e))){x=$.fd($.mul(w,($.t($.eq($.ix($.ix(LG,c),q),$.ix($.ix(LG,j),q)))?100:($.t($.eq($.ix($.ix(FQ,c),q),$.ix($.ix(FQ,j),q)))?45:15))),100);
{const $t435=o,$t436=$.ix($.ix($.ix(snapT,j),e),p);$.set($t435,$t436,$.iadd($.ix($t435,$t436),x));}
$.m_append($.m_setdefault(who,$.ix($.ix($.ix(snapT,j),e),p),[]),[x,$.neg(j)]);
}
}
if((!$.t(o)||((p===4||p===5)&&$.t($.ge(y,$.gk(f,'dig')))&&$.t($.ix($.ix($.ix(U,11),c),q))&&$.t($.eq($.ix($.ix(LG,c),q),$.ix($.ix(LG,$.gk(f,'c')),q)))))){continue;
}
{const $t437=$.u($.b_maxk($.m_items(o),((a)=>[$.ix(a,1),$.neg($.ix(a,0))])));to=$t437[0];x=$t437[1];}
if(($.t($.ne(to,$.ix(v,p)))&&$.t($.gt(x,$.add($.ix(o,$.ix(v,p)),700)))&&!($.in(p,LR.STAIR)&&$.t($.lt(to,$.ix(v,p))))&&!($.t($.eq(p,1))&&$.t($.eq(to,2)))&&!($.t(firm)&&($.t($.le(1,p))&&$.t($.le(p,5)))&&$.t($.ne(to,$.ix($.gk($.ix(BOOK,e),'v'),p)))))){$.kw(ad,[p,to,'learn','learn'],$.D([['via',$.neg($.ix($.b_max($.ix(who,to)),1))]]));
}
}
if(($.t(rdb)&&$.t($.ix($.ix($.ix(U,6),c),q)))){for(let $t438=$.it([1,2,3,4,5]),$t439=0;$t439<$t438.length;$t439++){p=$t438[$t439];if($.t($.ne($.ix(v,p),$.ix($.gk($.ix(BOOK,e),'v'),p)))){$.m_append(cs,$.D([['part',p],['to',$.ix($.gk($.ix(BOOK,e),'v'),p)],['cause','text'],['ref',$.D([['book',$.gk($.ix(BOOK,e),'y')]])],['more',lag($.gk(MEAN,'text'),c,e,p,'text')]]));
}
}
}
if(($.t(first)&&$.in(c,$.ix(shift,q))&&!$.t(NOLANG)&&$.t($.ne($.ix(v,1),1))&&!$.t(rdb))){$.m_append(cs,$.D([['part',1],['to',1],['cause','told'],['ref',$.D([['old',$.ix($.ix(LG,c),$.sub(q,1))],['new',$.ix($.ix(LG,c),q)]])]]));
}
if(($.in([$.ix($.ix(own,c),q),e],saint)&&$.t($.lt($.ix(v,0),3))&&$.t($.ge(LR.level(v),2)))){$.m_append(cs,$.D([['part',0],['to',($.t($.eq($.ix(v,0),2))?3:2)],['cause','saint'],['ref',$.D([['realm',$.ix($.ix(own,c),q)],['y',y]])]]));
}
if(($.t($.eq($.ix(v,0),3))&&$.t($.gt($.ix($.ix(S,c),LAMP),$.mul($.gk(LR.P,'FAITH'),100))))){$.m_append(cs,$.D([['part',0],['to',4],['cause','faith'],['ref',$.D([['god',LAMP]])]]));
}
if(($.t($.eq($.ix(v,0),3))&&$.t($.gt($.ix($.ix(S,c),OATH),50000)))){$.m_append(cs,$.D([['part',0],['to',2],['cause','faith'],['ref',$.D([['god',OATH]])]]));
}
if(($.t($.ge(y,$.gk(f,'dig')))&&$.t($.ix($.ix($.ix(U,11),c),q))&&$.t($.eq($.ix($.ix(LG,c),q),$.ix($.ix(LG,$.gk(f,'c')),q))))){for(let $t440=$.it([5,4]),$t441=0;$t441<$t440.length;$t441++){p=$t440[$t441];if($.t($.ix(v,p))){$.m_append(cs,$.D([['part',p],['to',0],['cause','dig'],['ref',$.D([['event',$.gk(f,'dig')]])]]));
}
}
}
{const $t442=$.u(LR.step(t,$.gk(f,'y'),y,cs));$.set($.ix(T,c),e,$t442[0]);lg=$t442[1];}
for(let $t443=$.it(lg),$t444=0;$t444<$t443.length;$t444++){x=$t443[$t444];k=$.gk(x,'cause');
{const $t445=tot,$t446=($.t($.ix($.ix(LR.CAUSES,k),1))?'big':'slow');$.set($t445,$t446,$.iadd($.ix($t445,$t446),1));}
{const $t447=tot,$t448=k;$.set($t447,$t448,$.iadd($.ix($t447,$t448),1));}
$.m_append($.ix($.ix(LOGT,c),e),[q,$.or($.shl($.gk(x,'part'),3),$.gk(x,'to')),$.ix(CI,k),ref($.gk(x,'ref')),$.gk(x,'since'),y]);
$.m_append($.ix($.ix($.ix($.ix(FULL,c),e),(-1)),2),x);
{const $t449=$.gk(x,'part'),$t450=$.gk(x,'ref');p=$t449;r=$t450;}
src=(((k==='learn')&&$.t($.ix($.ix(XT,$.gk(r,'via')),e)))?$.ix($.ix(XT,$.gk(r,'via')),e):$.mul([null],3));
if($.t($.eq(p,1))){$.set($.ix($.ix(XT,c),e),0,((k==='heard')?$.m_get(r,'b'):null));
}
if($.t($.eq(p,6))){$.set($.ix($.ix(XT,c),e),1,((k==='join')?$.gk(r,'with'):$.ix(src,1)));
}
if($.t($.eq(p,3))){$.set($.ix($.ix(XT,c),e),2,((k==='awe')?$.gk(r,'god'):(($.ix(src,2)!=null)?$.ix(src,2):god(c))));
}
if(($.t($.eq($.gk(x,'part'),0))&&$.t($.eq($.gk(x,'to'),3)))){if(!$.in(e,$.ix(SH,c))){shrine(c,e,y,q,(-1),'own');
}
if(!$.t($.ix($.ix(S,c),$.add(NB_,e)))){seed(c,$.add(NB_,e),1200);
}
}
}
}
}
for(let $t451=0,$t452=n;$t451<$t452;$t451++){c=$t451;for(let $t453=$.it($.b_list($.ix(SH,c))),$t454=0;$t454<$t453.length;$t454++){e=$t453[$t454];f=$.ix(E,e);
s=$.ix($.ix(S,c),$.add(NB_,e));
if($.t($.gt($.ix($.ix(S,c),OATH),60000))){close(c,e,y);
continue;
}
if($.t($.lt(s,3000))){continue;
}
for(let $t455=$.it($.add($.ix(NB,c),(()=>{const $r=[];for(let $t457=$.it($.b_sorted($.m_items($.ix(PORT,c)),null,false)),$t458=0;$t458<$t457.length;$t458++){const $t459=$.u($t457[$t458]);const j=$t459[0];const r=$t459[1];$r.push([j,$.neg(r)]);}return $r;})())),$t456=0;$t456<$t455.length;$t456++){const $t460=$.u($t455[$t456]);j=$t460[0];w=$t460[1];if(($.in(e,$.ix(SH,j))||$.t($.gt($.ix($.ix(S,j),OATH),50000))||$.t($.ge(y,2200)))){continue;
}
by=(($.t($.lt(w,0))||$.in([c,j],SEA))?'sea':($.t($.eq(w,1000))?'road':'near'));
far=($.t($t462=$.lt(w,0))?($.t($t461=$.lt(w,(-260)))?(!($.t($.ix($.ix($.ix(U,8),c),q))&&$.t($.ix($.ix($.ix(U,8),j),q)))):$t461):$t462);
if($.t(far)){continue;
}
go=((by==='near')?DL.v('lor.SHNEAR'):((by==='sea')?$.fd($.mul(((($.t($.ix($.ix($.ix(U,8),c),q))&&$.t($.ix($.ix($.ix(U,8),j),q)))?1000:200)*(($.gk(f,'kin')==='水')?3:1)),DL.v('lor.SHSEA')),1000):$.fd($.mul((($.t($.ix($.ix($.ix(U,6),c),q))||$.t($.ix($.ix($.ix(U,10),c),q)))?1000:($.t($.ix($.ix($.ix(U,3),c),q))?450:150)),DL.v('lor.SHROAD')),1000)));
go=$.fd($.mul(go,($.t($.eq($.ix($.ix(LG,c),q),$.ix($.ix(LG,j),q)))?1000:($.t($.eq($.ix($.ix(FQ,c),q),$.ix($.ix(FQ,j),q)))?520:200))),1000);
if($.t($.lt(h01('sh',e,c,j,y),$.max2(1,$.fd($.mul(go,dt),30))))){if(($.ix($.ix(T,j),e)==null)){arrive(j,e,y,q,c);
}
shrine(j,e,y,q,c,by);
seed(j,$.add(NB_,e),800);
}
}
}
}
for(let $t463=0,$t464=n;$t463<$t464;$t463++){c=$t463;old=$.gk($.ix(PN,c),'name');
g=$.ix($.gk($.ix(P,c),'n'),(-1));
cs=[];
e0=($.t($.ix(PNL,c))?$.ix($.ix(PNL,c),(-1)):null);
e0=($.t(e0)?$.m_get($.ix(REF,$.ix(e0,4)),'tale',(-1)):(-1));
held=($.t($t465=$.ge(e0,0))?($.ix($.ix(T,c),e0)!=null):$t465);
slow=($.t($.ix($.ix($.ix(U,11),c),q))?4:($.t($.ix($.ix($.ix(U,6),c),q))?2:1));
ad=$.fn((nm,cause,mean)=>{const r=$.tk();return (!$.in(nm,$.ix(HADN,c))?$.m_append(cs,$.D([['name',nm],['cause',cause],['ref',r],['more',$.mul(lag($.mul(mean,DL.v('lor.NAME')),'pn',c,nm,cause),slow)]])):null);
},['nm','cause','mean'],true);
for(let $t466=$.it(E),$t467=0;$t467<$t466.length;$t467++){e=$t467;f=$t466[$t467];t=$.ix($.ix(T,c),e);
if((!$.t(t)||$.t(held))){continue;
}
v=$.gk(t,'v');
nm=$.add($.gk(f,'name'),g);
k_=$.ix(FX.KEY,$.gk(f,'k'));
if(($.t($.ge(LR.level(v),2))&&($.t($.eq(c,$.gk(f,'c')))||($.t($.eq($.ix(v,4),1))&&$.t($.lt(h01('ho',c,e),60)))))){$.kw(ad,[nm,'home',900],$.D([['tale',e]]));
}
if(($.in(e,$.ix(SH,c))&&$.t($.ge($.ix($.ix(S,c),$.add(NB_,e)),11000))&&$.t($.lt(h01('ps',c,e),330)))){$.kw(ad,[$.add($.add(k_,(($.gk(f,'s')==='他')?'公':'娘')),g),'shrine',900],$.D([['tale',e],['since',$.ix($.ix($.ix(SH,c),e),0)]]));
}
if(($.in([$.ix($.ix(own,c),q),e],saint)&&($.t($.eq(c,$.gk(f,'c')))||($.in(e,$.ix(SH,c))&&$.t($.lt(h01('ct',c,e),160)))))){$.kw(ad,[$.add($.add($.ix('嘉安寧定',$.mod($.b_int($.fd($.mul(h01('cn',c,e),4),1000)),4)),k_),g),'court',0],$.D([['tale',e],['realm',$.ix($.ix(own,c),q)]]));
}
}
if(($.t($.ge($.ix($.ix(S,c),LAMP),42000))&&$.t($.lt(h01('tw',c),110))&&($.b_len(old)===2)&&$.t($.lt(e0,0)))){$.kw(ad,[$.add($.ix(old,0),'塔'),'tower',800],$.D([['god',LAMP]]));
}
if(($.t($.ge($.ix($.ix(S,c),OATH),60000))&&$.t($.lt(h01('st',c),160)))){$.kw(ad,[$.add('白石',g),'tower',500],$.D([['god',OATH]]));
}
z=hst(c,q);
if(($.t($.ge(z,0))&&$.in('路',$.sl(old,null,(-1),null))&&!($.t($.ix($.ix(lit,c),q))&&$.t($.ix($.ix($.ix(U,6),c),q))))){for(let $t468=$.it('鹿露鷺'),$t469=0;$t469<$t468.length;$t469++){x=$t468[$t469];if(($.t($.eq(hsay('路',z),hsay(x,z)))&&$.t($.lt(h01('rs',c,x),400)))){$.kw(ad,[$.add($.m_replace($.sl(old,null,(-1),null),'路',x),$.ix(old,(-1))),'respell',500],$.D([['a','路'],['b',x]]));
break;
}
}
}
{const $t470=$.u(LR.rename($.ix(PN,c),y,cs,$.gk($.ix(P,c),'v')));$.set(PN,c,$t470[0]);lg=$t470[1];}
if($.t(lg)){$.m_add($.ix(HADN,c),$.gk(lg,'old'));
e=$.m_get($.gk(lg,'ref'),'tale',(-1));
$.m_append($.ix(PNL,c),[q,y,$.gk(lg,'new'),$.m_index($.b_list(LR.TOPO),$.gk(lg,'cause')),ref((($.gk(lg,'cause')!=='respell')?(()=>{const $r=$.D();for(let $t471=$.it($.m_items($.gk(lg,'ref'))),$t472=0;$t472<$t471.length;$t472++){const $t473=$.u($t471[$t472]);const k=$t473[0];const v=$t473[1];if(!$.isi(v,['str'])){$r.set(k,v);}}return $r;})():$.gk(lg,'ref'))),$.gk(lg,'since')]);
if($.t($.lt(hst(c,q),0))){$.set(PLF,c,[(($.t($.ge(e,0))&&$.t($.ix($.ix(NM,c),e))&&($.ix($.ix($.ix(NM,c),e),0)==='S'))?$.ix($.ix($.ix(NM,c),e),1):''),q]);
}else {$.m_pop(PLF,c,null);
}
}
}
for(let $t474=$.it(E),$t475=0;$t475<$t474.length;$t475++){e=$t475;f=$t474[$t475];for(let $t476=0,$t477=n;$t476<$t477;$t476++){c=$t476;t=$.ix($.ix(T,c),e);
if((t==null)){continue;
}
v=$.gk(t,'v');
keep=($.t($t482=$.le($.ix($.gk(f,'hop'),c),3))?$t482:($.t($t481=$.ge($.ix(v,0),3))?$t481:($.t($t479=($.t($t480=$.eq($.ix(v,0),2))?$.eq($.ix(F,c),$.ix(F,$.gk(f,'c'))):$t480))?$t479:($.t($t478=reads(c,q,$.ix(BOOK,e)))?$t478:$.ix($.ix($.ix(U,6),c),q)))));
if(($.t(keep)||$.in(e,$.ix(SH,c)))){$.set($.ix(LOOSE,c),e,null);
}else if(($.ix($.ix(LOOSE,c),e)==null)){$.set($.ix(LOOSE,c),e,y);
}else if($.t($.ge($.sub(y,$.ix($.ix(LOOSE,c),e)),$.add(150,lag(DL.v('lor.FORGET'),'fg',c,e))))){$.set($.ix(T,c),e,null);
$.set($.ix(GONE,c),e,y);
$.m_append($.ix($.ix(AT,c),e),[q,(-2),y,$.b_len($.ix($.ix(LOGT,c),e)),0]);
$.set($.ix(LOOSE,c),e,null);
}


}
}
},['y','q','dt','first'],false);
PLF=$.D([]);
shrine=$.fn(function(c,e,y,q,via,by){$.set($.ix(SH,c),e,[y,via,by]);
$.m_append(SHL,[e,c,y,via,$.m_index(['own','road','sea','near'],by),null]);
},['c','e','y','q','via','by'],false);
close=$.fn(function(c,e,y){let x;$.del($.ix(SH,c),e);
for(let $t483=$.it($.b_reversed(SHL)),$t484=0;$t484<$t483.length;$t484++){x=$t483[$t484];if(($.t($.eq($.ix(x,0),e))&&$.t($.eq($.ix(x,1),c)))){$.set(x,5,y);
break;
}
}
},['c','e','y'],false);
level_=$.fn(function(c,e){return ($.t($.ix($.ix(T,c),e))?LR.level($.gk($.ix($.ix(T,c),e),'v')):0);
},['c','e'],false);
seed=$.fn(function(c,b,k){let m;m=$.b_maxk($.b_range(NF),((x)=>$.ix($.ix(S,c),x)));
if($.t($.gt($.ix($.ix(S,c),m),$.mul(k,2)))){{const $t485=$.ix(S,c),$t486=m;$.set($t485,$t486,$.isub($.ix($t485,$t486),k));}
{const $t487=$.ix(S,c),$t488=b;$.set($t487,$t488,$.iadd($.ix($t487,$t488),k));}
}
},['c','b','k'],false);
oc=(()=>{const $r=[];for(let $t489=0,$t490=n;$t489<$t490;$t489++){const _=$t489;$r.push($.mul([null],NE));}return $r;})();
hc=(()=>{const $r=[];for(let $t491=0,$t492=n;$t491<$t492;$t491++){const _=$t491;$r.push($.mul([null],NE));}return $r;})();
opq=$.fn(function(c,e,q){let z,m;z=$.ix($.ix(oc,c),e);
m=$.ix($.ix(NM,c),e);
if(((z==null)||$.t($.ne($.ix(z,0),q))||($.ix(z,1)!==m))){{const $t493=[q,m,opaque(c,e,q)];z=$t493;$.set($.ix(oc,c),e,$t493);}
}
return $.ix(z,2);
},['c','e','q'],false);
hrd=$.fn(function(c,e,q){let z,m;z=$.ix($.ix(hc,c),e);
m=$.ix($.ix(NM,c),e);
if(((z==null)||$.t($.ne($.ix(z,0),q))||($.ix(z,1)!==m))){{const $t494=[q,m,heard(c,e,q)];z=$t494;$.set($.ix(hc,c),e,$t494);}
}
return $.ix(z,2);
},['c','e','q'],false);
SNAPT=[];
SNAPB=[];
SNAPC=[];
lastc=null;
run=$.fn(function(){let q,y1,y0,c,e,k,i,y,dt,l,a,b,z,w,m,x;
for(let $t495=0,$t496=NQ;$t495<$t496;$t495++){q=$t495;y1=$.ix(Y,q);
y0=((q!==0)?$.ix(Y,(q-1)):y1);
if((q!==0)){for(let $t497=0,$t498=n;$t497<$t498;$t497++){c=$t497;for(let $t499=0,$t500=NE;$t499<$t500;$t499++){e=$t499;if($.t($.ix($.ix(T,c),e))){$.set($.ix(NM,c),e,sound(c,(q-1),q,$.ix($.ix(NM,c),e)));
}
}
}
}
k=Math.max(1,Math.ceil($.div($.sub(y1,y0),30)));
for(let $t501=1,$t502=$.add(k,1);$t501<$t502;$t501++){i=$t501;y=$.add(y0,$.fd($.mul($.sub(y1,y0),i),k));
dt=$.sub(y,$.add(y0,$.fd($.mul($.sub(y1,y0),(i-1)),k)));
tick(y,q,dt,(i===1));
if((!$.t(FIRST)&&((lastc==null)||$.t($.ge($.sub(y,lastc),30))||($.t($.eq(i,k))&&$.t($.ge($.sub(y,lastc),8)))))){culture(y,q,$.eq(i,k));
lastc=y;
}
}
for(let $t503=0,$t504=n;$t503<$t504;$t503++){c=$t503;for(let $t505=0,$t506=NE;$t505<$t506;$t505++){e=$t505;if($.t($.ix($.ix(T,c),e))){l=LR.level($.gk($.ix($.ix(T,c),e),'v'));
for(let $t507=$.it([['leg',2],['god',3]]),$t508=0;$t508<$t507.length;$t508++){const $t509=$.u($t507[$t508]);a=$t509[0];b=$t509[1];if($.t($.ge(l,b))){$.m_setdefault($.ix(stats,a),[c,e],$.sub(y1,$.gk($.ix(E,e),'y')));
}
}
}
}
}
for(let $t510=0,$t511=n;$t510<$t511;$t510++){c=$t510;for(let $t512=0,$t513=NE;$t512<$t513;$t512++){e=$t512;if($.t($.ix($.ix(T,c),e))){z=$.add([tell($.ix($.ix(NM,c),e),c,q)],$.ix($.ix(XT,c),e));
if((!$.t($.ix($.ix(NR,c),e))||$.t($.ne($.sl($.ix($.ix($.ix(NR,c),e),(-1)),1,null,null),z)))){$.m_append($.ix($.ix(NR,c),e),$.add([q],z));
}
}
}
}
for(let $t514=$.it($.m_items(PLF)),$t515=0;$t515<$t514.length;$t515++){const $t516=$.u($t514[$t515]);c=$t516[0];z=$t516[1];if($.t($.ix(z,0))){if($.t($.lt($.ix(z,1),q))){$.set(z,0,$.ix(sound(c,(q-1),q,['S',$.ix(z,0),Math.floor($.b_len($.ix(z,0))/2)]),1));
}
w=($.t($.lt(hst(c,q),0))?$.ix(words(c,q),3):'');
m=$.add($.sl($.re.findall('[^aiueo]*[aiueo]+',$.ix(z,0)),null,3,null),$.sl($.re.findall('[^aiueo]*[aiueo]+[^aiueo]*$',w),null,1,null));
x=$.m_join('',m);
if((!$.t($.ix(PLL,c))||$.t($.ne($.ix($.ix($.ix(PLL,c),(-1)),1),x)))){$.m_append($.ix(PLL,c),[q,x]);
}
}
}
$.m_append(SNAPT,(()=>{const $r=[];for(let $t517=0,$t518=n;$t517<$t518;$t517++){const c=$t517;$r.push((()=>{const $r=[];for(let $t519=$.it($.ix(T,c)),$t520=0;$t520<$t519.length;$t520++){const x=$t519[$t520];$r.push(($.t(x)?$.b_tuple($.gk(x,'v')):null));}return $r;})());}return $r;})());
$.m_append(SNAPB,(()=>{const $r=[];for(let $t521=0,$t522=n;$t521<$t522;$t521++){const c=$t521;$r.push(pct($.ix(S,c)));}return $r;})());
$.m_append(SNAPC,(()=>{const $r=[];for(let $t523=$.it(CS),$t524=0;$t524<$t523.length;$t524++){const s=$t523[$t524];$r.push($.gk(s,'cur'));}return $r;})());
if($.t($X.env.get('VERB'))){undefined;
}
}
},[],false);
save=$.fn(function(){let N,NI,nm,keys,O,s;N=[];
NI=$.D([]);
nm=$.fn(function(s){if(!$.in(s,NI)){$.set(NI,s,$.b_len(N));
$.m_append(N,s);
}
return $.ix(NI,s);
},['s'],false);
keys=['k','n','y','q','c','name','gloss','s','role','geo','at','ev','cause','deed','size','dig','dis'];
O=$.D([['fact',(()=>{const $r=[];for(let $t525=$.it(E),$t526=0;$t526<$t525.length;$t526++){const e=$t526;const f=$t525[$t526];$r.push($.dm((()=>{const $r=$.D();for(let $t527=$.it(keys),$t528=0;$t528<$t527.length;$t528++){const k=$t527[$t528];$r.set(k,$.ix(f,k));}return $r;})(),$.D([['book',$.ix(BOOK,e)],['key',$.ix(FX.KEY,$.gk(f,'k'))]])));}return $r;})()],['faith',(()=>{const $r=[];for(let $t529=$.it(FX.FAITH),$t530=0;$t530<$t529.length;$t530++){const x=$t529[$t530];$r.push($.b_list(x));}return $r;})()],['cause',(()=>{const $r=[];for(let $t531=$.it($.m_items(LR.CAUSES)),$t532=0;$t532<$t531.length;$t532++){const $t533=$.u($t531[$t532]);const k=$t533[0];const v=$t533[1];$r.push([k,$.ix(v,0),$.b_int($.ix(v,1))]);}return $r;})()],['part',LR.PARTS],['opts',LR.OPTS],['level',LR.LEVEL],['P',LR.P],['W',LR.WEIGHT],['heard',FX.HEARD],['alike',FX.ALIKE_H],['ref',REF],['at',(()=>{const $r=[];for(let $t534=0,$t535=n;$t534<$t535;$t534++){const c=$t534;$r.push((()=>{const $r=[];for(let $t536=0,$t537=NE;$t536<$t537;$t536++){const e=$t536;$r.push((()=>{const $r=[];for(let $t538=$.it($.ix($.ix(AT,c),e)),$t539=0;$t539<$t538.length;$t539++){const x=$t538[$t539];for(let $t540=$.it(x),$t541=0;$t541<$t540.length;$t541++){const z=$t540[$t541];$r.push(z);}}return $r;})());}return $r;})());}return $r;})()],['log',(()=>{const $r=[];for(let $t542=0,$t543=n;$t542<$t543;$t542++){const c=$t542;$r.push((()=>{const $r=[];for(let $t544=0,$t545=NE;$t544<$t545;$t544++){const e=$t544;$r.push((()=>{const $r=[];for(let $t546=$.it($.ix($.ix(LOGT,c),e)),$t547=0;$t547<$t546.length;$t547++){const x=$t546[$t547];for(let $t548=$.it(x),$t549=0;$t549<$t548.length;$t549++){const z=$t548[$t549];$r.push(z);}}return $r;})());}return $r;})());}return $r;})()],['nr',(()=>{const $r=[];for(let $t550=0,$t551=n;$t550<$t551;$t550++){const c=$t550;$r.push((()=>{const $r=[];for(let $t552=0,$t553=NE;$t552<$t553;$t552++){const e=$t552;$r.push((()=>{const $r=[];for(let $t554=$.it($.ix($.ix(NR,c),e)),$t555=0;$t555<$t554.length;$t555++){const x=$t554[$t555];let $t558;for(let $t556=$.it([$.ix(x,0),nm($.ix(x,1)),nm(($.t($t558=$.ix(x,2))?$t558:'')),(($.ix(x,3)==null)?(-1):$.ix(x,3)),(($.ix(x,4)==null)?(-1):$.ix(x,4))]),$t557=0;$t557<$t556.length;$t557++){const z=$t556[$t557];$r.push(z);}}return $r;})());}return $r;})());}return $r;})()],['names',N],['b',(()=>{const $r=[];for(let $t559=0,$t560=n;$t559<$t560;$t559++){const c=$t559;$r.push((()=>{const $r=$.D();for(let $t561=0,$t562=NF;$t561<$t562;$t561++){const b=$t561;if((()=>{for(let $t563=0,$t564=NQ;$t563<$t564;$t563++){const q=$t563;if($.t($.ix($.ix($.ix(SNAPB,q),c),b)))return true;}return false;})()){$r.set(b,$.m_join('',(()=>{const $r=[];for(let $t565=0,$t566=NQ;$t565<$t566;$t565++){const q=$t565;$r.push(String.fromCharCode($.add(35,$.ix($.ix($.ix(SNAPB,q),c),b))));}return $r;})()));}}return $r;})());}return $r;})()],['pn',PNL],['pl',PLL],['sh',SHL],['topo',(()=>{const $r=[];for(let $t567=$.it($.m_items(LR.TOPO)),$t568=0;$t568<$t567.length;$t568++){const $t569=$.u($t567[$t568]);const k=$t569[0];const v=$t569[1];$r.push([k,$.ix(v,0),$.b_int($.ix(v,1))]);}return $r;})()],['cu',(()=>{const $r=[];for(let $t570=$.it(CU),$t571=0;$t571<$t570.length;$t571++){const u=$t570[$t571];$r.push($.dm($.dm($.D([['c',$.gk(u,'c')],['n',$.gk(u,'n')],['a',$.gk(u,'a')],['b',$.gk(u,'b')],['p',$.gk(u,'p')],['f',$.gk(u,'f')]]),($.in('m',u)?$.D([['m',$.gk(u,'m')]]):$.D([])))));}return $r;})()],['cl',CL],['core',CORE],['near',near2],['fa',(()=>{const $r=[];for(let $t572=0,$t573=n;$t572<$t573;$t572++){const c=$t572;$r.push($.sl($.ix(FA,c),null,2,null));}return $r;})()],['oa',(()=>{const $r=[];for(let $t574=0,$t575=n;$t574<$t575;$t574++){const c=$t574;$r.push($.b_list($.m_get(OA,c,[9999,(-1)])));}return $r;})()],['dec',(()=>{const $r=[];for(let $t576=$.it(DECREE),$t577=0;$t577<$t576.length;$t577++){const x=$t576[$t577];$r.push($.b_list(x));}return $r;})()],['stat',$.D([['slow',$.gk(tot,'slow')],['big',$.gk(tot,'big')],['by',(()=>{const $r=$.D();for(let $t578=$.it(LR.CAUSES),$t579=0;$t579<$t578.length;$t579++){const k=$t578[$t579];if($.t($.ix(tot,k))){$r.set(k,$.ix(tot,k));}}return $r;})()]])]]);
s=$.dumps(O,false);
$.m_write($X.open($.add(P_,'lore.json'),'w'),s);
undefined;
},[],false);
if((($X.main==='lore'?'__main__':'lore')==='__main__')){run();
save();
}
};
MODS['facts']=($X,$)=>{'use strict';let FAITH,FACT,HEARD,ALIKE_H,KEY,_f,_k,_y,_c;
$X.exp('facts',{FAITH:[()=>FAITH,$v=>{FAITH=$v}],FACT:[()=>FACT,$v=>{FACT=$v}],HEARD:[()=>HEARD,$v=>{HEARD=$v}],ALIKE_H:[()=>ALIKE_H,$v=>{ALIKE_H=$v}],KEY:[()=>KEY,$v=>{KEY=$v}],_f:[()=>_f,$v=>{_f=$v}],_k:[()=>_k,$v=>{_k=$v}],_y:[()=>_y,$v=>{_y=$v}],_c:[()=>_c,$v=>{_c=$v}]});

FAITH=[['河社','河神','root'],['長天','長天','root'],['海祖','海祖','root'],['聖火','火神','root'],['星誓','星辰','root'],['山靈','山靈','root'],['雪峰','雪山神','root'],['蓮燈','蓮燈','open'],['白石誓','白石之主','only'],['不拜神','','none']];
FACT=[$.D([['k','flood'],['at','ev'],['n','大水'],['y',(-3200)],['c',198],['name','河路'],['gloss','開河路的人'],['s','他'],['role','工頭'],['kin','水'],['geo','河邊'],['ev','河堤垮了，大水淹掉村子'],['cause',['那年雪融得特別快','{g}發怒了','一條水獸在河底翻身']],['deed',['帶著大家挖一條水道，把水引走','一個人劈開山，把水放走']],['size',['淹了七個村','淹了七十個村','天下都泡在水裡']]]),$.D([['k','ash'],['at','ev'],['n','火山'],['y',(-2600)],['c',(-2)],['name','山人'],['gloss','住在山上的人'],['s','他'],['role','獵人'],['kin','火'],['geo','山上'],['ev','山頂炸開，灰像雪一樣落下來'],['cause',['山底的岩漿衝了上來','{g}發怒了','關在山裡的巨獸掙脫了']],['deed',['先看到冒煙，叫大家往海邊走','一個人堵住山口，讓大家逃走']],['size',['灰落了三天','灰落了三個月','灰落到看不見太陽']]]),$.D([['k','forge'],['at','deed'],['n','銅爐'],['y',(-2876)],['c',429],['name','火母'],['gloss','管火的母親'],['s','她'],['role','燒陶的女人'],['kin','火'],['geo','山腳下'],['ev','石頭在火裡化成紅色的水'],['cause',['有人把綠石頭放進燒陶的窯','{g}教的','一隻火鳥把火種叼了來']],['deed',['和村裡人一起試著燒','一個人守著爐子，一夜就成了']],['size',['試了四十次','試了四百次','燒了好幾輩子']]]),$.D([['k','trek'],['at','deed'],['n','南遷'],['y',(-1900)],['c',277],['name','日路'],['gloss','跟著太陽走的人'],['s','他'],['role','領路人'],['kin','人'],['geo','草原上'],['ev','草枯了，三個部落離開老家往南走'],['cause',['連著六年沒下雨','{g}要他們離開','一頭黑獸把雨水喝光了']],['deed',['沿著河一站一站探路','一箭射開擋路的山']],['size',['走了兩年','走了二十年','走了一輩子又一輩子']]]),$.D([['k','dark'],['at','ev'],['n','天黑'],['y',(-1400)],['c',150],['name','日人'],['gloss','看太陽的人'],['s','她'],['role','看星星的人'],['kin','天'],['geo','荒地上'],['ev','大白天忽然黑了，打仗的兩邊都停手'],['cause',['月亮剛好擋住太陽','{g}不准他們再打','一頭天獸把太陽咬住了']],['deed',['算到那天會變暗，先告訴了大家','對著天喊了一聲，把太陽喊回來']],['size',['黑了四分鐘','黑了一整天','黑了七天七夜']]]),$.D([['k','empty'],['at','ev'],['n','荒城'],['y',(-1270)],['c',295],['name','城水'],['gloss','城裡管水的人'],['s','他'],['role','管水渠的人'],['kin','水'],['geo','土丘上'],['ev','人走光了，大城空了下來'],['cause',['河改了道，水渠全乾了','{g}懲罰城裡的人','水底的獸把河拖走了']],['deed',['守到最後，帶剩下的人離開','一個人留下來，變成了石頭']],['size',['空了一座城','空了十座城','地上的城全空了']]]),$.D([['k','unite'],['at','ev'],['n','大衍'],['y',(-225)],['c',(-16)],['name','日城'],['gloss','太陽城的主人'],['s','他'],['role','國君'],['kin','人'],['geo','城外'],['ev','各國打完了仗，字也改成同一種寫法'],['cause',['打贏的國家要看得懂各地的公文','{g}選中了他','他是水獸的兒子']],['deed',['派人到各地修路、教新字','一個人一夜寫完所有的字']],['size',['打了九年','打了九十年','打過的仗數不清']]]),$.D([['k','fever'],['at','deed'],['n','醫女'],['y',180],['c',33],['name','雨母'],['gloss','接雨水的母親'],['s','她'],['role','藥鋪的女人'],['kin','水'],['geo','港口'],['ev','一場熱病傳遍港口'],['cause',['井水混進了髒水','{g}降下來的','海裡的巨獸吐出毒霧']],['deed',['要大家把雨水煮開再喝','一個人嘗遍所有的草，救活大家']],['size',['救了三百人','救了三萬人','救過的人數不清']]]),$.D([['k','gate'],['at','deed'],['n','守關'],['y',510],['c',(-1)],['name','山火'],['gloss','在山上點火的人'],['s','他'],['role','守將'],['kin','水'],['geo','關口'],['ev','北邊的軍隊打到關口，城守住了'],['cause',['烽火點得早，援軍趕上了','{g}站在守軍這邊','門前的石獸活了過來']],['deed',['帶著守軍撐到援軍來','一個人一把刀擋住整支軍隊']],['size',['守了四十天','守了四百天','守了一輩子']]]),$.D([['k','lamp'],['at','deed'],['n','燈塔'],['y',1014],['c',461],['name','火路'],['gloss','用火指路的人'],['s','她'],['role','看燈的女人'],['kin','水'],['geo','海邊'],['ev','大風的晚上，一隊船平安進了港'],['cause',['岬角上有人徹夜燒火','{g}讓風停了','海裡的大魚把船托了進來']],['deed',['把家裡的木頭都燒了，火沒有斷','一個人走在浪上，把船牽回來']],['size',['救回六艘船','救回六十艘船','救回的船數不清']]]),$.D([['k','steam'],['at','deed'],['n','蒸汽'],['y',1769],['c',196],['name','火水'],['gloss','用火燒水的人'],['s','他'],['role','修抽水機的工匠'],['kin','火'],['geo','老礦坑旁'],['ev','燒開的水推動了鐵輪'],['cause',['水變成汽會脹開','{g}給的力氣','鍋爐裡關著一頭獸']],['deed',['和鐵匠一起改了又改','一個人一夜就造出來']],['size',['改了二十六次','改了兩百多次','改了好幾輩子']]]),$.D([['k','shake'],['at','ev'],['n','地動'],['y',null],['c',null],['pick',['quake',(-2600),(-600)]],['name','田母'],['gloss','守田的母親'],['s','她'],['role','養牛的女人'],['kin','人'],['geo','井邊'],['ev','地忽然搖起來，房子倒了一片'],['cause',['地底的岩層忽然錯開了','{g}踩了一腳','地底的大牛翻了個身']],['deed',['看見井水冒泡，先叫大家出屋','一個人用背頂住地，讓大家逃出來']],['size',['倒了三座村','倒了三十座村','整塊地都翻了過來']]]),$.D([['k','wave'],['at','ev'],['n','海嘯'],['y',null],['c',null],['pick',['wave',(-3000),200]],['name','山水'],['gloss','帶人上山躲水的人'],['s','她'],['role','撿貝的女孩'],['kin','水'],['geo','海邊'],['ev','海水先退得老遠，再整片推上岸'],['cause',['海底震了一下','{g}把海推了過來','海底的大魚甩了尾巴']],['deed',['看見海水退走，叫大家往山上跑','一個人站在浪前，叫海退回去']],['size',['淹了一個海灣','淹了十個海灣','海漫過了山頂']]]),$.D([['k','cut'],['at','ev'],['n','斷電'],['y',2128],['c',238],['name','雲火'],['gloss','管雲裡的火的人'],['s','她'],['role','電網的值班員'],['kin','火'],['geo','山頂上'],['ev','電網斷了，整片平原暗下來'],['cause',['一場太陽風燒壞了變壓器','{g}把光收了回去','雲上的巨獸咬斷了線']],['deed',['把最後的電留給醫院','一個人用手接住閃電']],['size',['暗了三個月','暗了三十年','暗了好幾輩子']]])];
HEARD=$.D([['水','{s}能在水底走路'],['山','{s}站起來有山那麼高'],['河','河是{s}用腳劃出來的'],['城','{s}一夜就築好一座城'],['雨','{s}一哭就會下雨'],['人','{s}是第一個人'],['田','田是{s}教大家種的'],['日','{s}是太陽的孩子'],['火','{s}嘴裡會噴火'],['雲','{s}騎著雲來去'],['母','所有人都是{s}生的'],['路','{s}踩過的地方就變成路'],['三','其實有三個兄弟'],['鹿','{s}騎一頭白鹿'],['露','{s}只喝露水，不吃飯'],['鷺','{s}能變成一隻白鷺'],['荷','{s}是從荷葉裡生出來的'],['禾','第一把稻種是{s}帶來的'],['和','兩邊的仇是{s}勸好的'],['虎','{s}是老虎變的']]);
ALIKE_H=$.D([['山','三'],['路','鹿露鷺'],['河','荷禾和'],['火','虎']]);
KEY=$.D([['flood','路'],['ash','山'],['forge','火'],['trek','日'],['dark','日'],['empty','水'],['unite','城'],['fever','雨'],['gate','山'],['lamp','火'],['steam','水'],['cut','雲'],['shake','母'],['wave','山']]);

_f=(()=>{for(let $t1=$.it((()=>{const $r=[];for(let $t3=$.it(['/tech_first.json']),$t4=0;$t4<$t3.length;$t4++){const q=$t3[$t4];$r.push($.add($X.dirname($X.abspath('/facts.py')),q));}return $r;})()),$t2=0;$t2<$t1.length;$t2++){const p=$t1[$t2];if($.t($X.exists(p))){return p;}}return null;})();
if($.t(_f)){for(let $t5=$.it($.m_items($X.jload($X.open(_f,'r')))),$t6=0;$t6<$t5.length;$t6++){const $t7=$.u($t5[$t6]);_k=$t7[0];const $t8=$.u($t7[1]);_y=$t8[0];_c=$t8[1];$.m_update((()=>{for(let $t9=$.it(FACT),$t10=0;$t10<$t9.length;$t10++){const f=$t9[$t10];if($.t($.eq($.gk(f,'k'),_k))){return f;}}return $.stop();})(),$.D([['y',_y],['c',_c]]));
}
}
};
MODS['faith']=($X,$)=>{'use strict';let YEAR,wave;
$X.exp('faith',{YEAR:[()=>YEAR,$v=>{YEAR=$v}],wave:[()=>wave,$v=>{wave=$v}]});

YEAR=(-320);
wave=$.fn(function(adj,F,P,h01){let s,FA,fr,y,nx,c,j,w;s=$.b_maxk((()=>{const $r=[];for(let $t1=0,$t2=$.b_len(P);$t1<$t2;$t1++){const c=$t1;if($.t($.eq($.ix(F,c),3))){$r.push(c);}}return $r;})(),((c)=>{let $t3;return ($.t($t3=$.gk($.ix(P,c),'p'))?$t3:0)}));
{const $t4=$.D([[s,[YEAR,(-1)]]]),$t5=[s],$t6=YEAR;FA=$t4;fr=$t5;y=$t6;}
while((y<1500)){y=(y+20);
nx=[];
for(let $t7=$.it(fr),$t8=0;$t8<$t7.length;$t8++){c=$t7[$t8];for(let $t9=$.it($.b_sorted($.m_items($.ix(adj,c)),null,false)),$t10=0;$t10<$t9.length;$t10++){const $t11=$.u($t9[$t10]);j=$t11[0];w=$t11[1];if($.in(j,FA)){continue;
}
if($.t($.lt(h01('faith',c,j,y),$.fd($.mul(w,($.t($.eq($.ix(F,c),$.ix(F,j)))?330:210)),1000)))){$.set(FA,j,[y,c]);
$.m_append(nx,j);
}
}
}
fr=(()=>{const $r=[];for(let $t12=$.it($.add(fr,nx)),$t13=0;$t13<$t12.length;$t13++){const c=$t12[$t13];if((()=>{for(let $t14=$.it($.ix(adj,c)),$t15=0;$t15<$t14.length;$t15++){const j=$t14[$t15];if(!$.in(j,FA))return true;}return false;})()){$r.push(c);}}return $r;})();
}
return FA;
},['adj','F','P','h01'],false);
};
MODS['imagery']=($X,$)=>{'use strict';let HERE_,IR,SR,han,MO,scr,DL,P_,D,H,C,J,SEED,TL,ED,P,n,Y,NQ,F,G,M,K,MI,PI,h01,rle,tl,own,FQ,LOSS,l,i,t,used,adj,c,r,a,b,sea,SEA,cap,pn,stage,ST,HWS,XS,fam,SCO,lit,EX,R,RX,apm,app,app_,coin,PW,hst,memo,words,HK,hv,hsay,near,FW,FA,KN,swap,SHOW,o,y0,seenY,PHOTO,EMB,WK,hop,fr,nx,j,LO,FI,told,S,SRC,NODE,INV,LOG,FIRST,AT,HAD,CI,MIS,LOSTM,BOOK,SNAPV,SNAPS,FULL,litY,ONCE,DEC,tot,REF,RI_,ref,q,y,V,N0,S0,AGE,f,m,v,ps,my,ev,oc,L,hz,press,km,s,via,cs,z,bk,named,A,add,meaning,sg,p,x,e,w,k,kk,pp,to,u,a_,b_,mean,ch,i_,tk,cond,val,x1,x2,ka,kb,ia,ib,q0,js,nd,lg,inv,CIV,CK,J0,bad,gap,mn,nm;let $t204,$t209,$t215,$t216,$t239;
$X.exp('imagery',{HERE_:[()=>HERE_,$v=>{HERE_=$v}],IR:[()=>IR,$v=>{IR=$v}],SR:[()=>SR,$v=>{SR=$v}],han:[()=>han,$v=>{han=$v}],MO:[()=>MO,$v=>{MO=$v}],scr:[()=>scr,$v=>{scr=$v}],DL:[()=>DL,$v=>{DL=$v}],P_:[()=>P_,$v=>{P_=$v}],D:[()=>D,$v=>{D=$v}],H:[()=>H,$v=>{H=$v}],C:[()=>C,$v=>{C=$v}],J:[()=>J,$v=>{J=$v}],SEED:[()=>SEED,$v=>{SEED=$v}],TL:[()=>TL,$v=>{TL=$v}],ED:[()=>ED,$v=>{ED=$v}],P:[()=>P,$v=>{P=$v}],n:[()=>n,$v=>{n=$v}],Y:[()=>Y,$v=>{Y=$v}],NQ:[()=>NQ,$v=>{NQ=$v}],F:[()=>F,$v=>{F=$v}],G:[()=>G,$v=>{G=$v}],M:[()=>M,$v=>{M=$v}],K:[()=>K,$v=>{K=$v}],MI:[()=>MI,$v=>{MI=$v}],PI:[()=>PI,$v=>{PI=$v}],h01:[()=>h01,$v=>{h01=$v}],rle:[()=>rle,$v=>{rle=$v}],tl:[()=>tl,$v=>{tl=$v}],own:[()=>own,$v=>{own=$v}],FQ:[()=>FQ,$v=>{FQ=$v}],LOSS:[()=>LOSS,$v=>{LOSS=$v}],l:[()=>l,$v=>{l=$v}],i:[()=>i,$v=>{i=$v}],t:[()=>t,$v=>{t=$v}],used:[()=>used,$v=>{used=$v}],adj:[()=>adj,$v=>{adj=$v}],c:[()=>c,$v=>{c=$v}],r:[()=>r,$v=>{r=$v}],a:[()=>a,$v=>{a=$v}],b:[()=>b,$v=>{b=$v}],sea:[()=>sea,$v=>{sea=$v}],SEA:[()=>SEA,$v=>{SEA=$v}],cap:[()=>cap,$v=>{cap=$v}],pn:[()=>pn,$v=>{pn=$v}],stage:[()=>stage,$v=>{stage=$v}],ST:[()=>ST,$v=>{ST=$v}],HWS:[()=>HWS,$v=>{HWS=$v}],XS:[()=>XS,$v=>{XS=$v}],fam:[()=>fam,$v=>{fam=$v}],SCO:[()=>SCO,$v=>{SCO=$v}],lit:[()=>lit,$v=>{lit=$v}],EX:[()=>EX,$v=>{EX=$v}],R:[()=>R,$v=>{R=$v}],RX:[()=>RX,$v=>{RX=$v}],apm:[()=>apm,$v=>{apm=$v}],app:[()=>app,$v=>{app=$v}],app_:[()=>app_,$v=>{app_=$v}],coin:[()=>coin,$v=>{coin=$v}],PW:[()=>PW,$v=>{PW=$v}],hst:[()=>hst,$v=>{hst=$v}],memo:[()=>memo,$v=>{memo=$v}],words:[()=>words,$v=>{words=$v}],HK:[()=>HK,$v=>{HK=$v}],hv:[()=>hv,$v=>{hv=$v}],hsay:[()=>hsay,$v=>{hsay=$v}],near:[()=>near,$v=>{near=$v}],FW:[()=>FW,$v=>{FW=$v}],FA:[()=>FA,$v=>{FA=$v}],KN:[()=>KN,$v=>{KN=$v}],swap:[()=>swap,$v=>{swap=$v}],SHOW:[()=>SHOW,$v=>{SHOW=$v}],o:[()=>o,$v=>{o=$v}],y0:[()=>y0,$v=>{y0=$v}],seenY:[()=>seenY,$v=>{seenY=$v}],PHOTO:[()=>PHOTO,$v=>{PHOTO=$v}],EMB:[()=>EMB,$v=>{EMB=$v}],WK:[()=>WK,$v=>{WK=$v}],hop:[()=>hop,$v=>{hop=$v}],fr:[()=>fr,$v=>{fr=$v}],nx:[()=>nx,$v=>{nx=$v}],j:[()=>j,$v=>{j=$v}],LO:[()=>LO,$v=>{LO=$v}],FI:[()=>FI,$v=>{FI=$v}],told:[()=>told,$v=>{told=$v}],S:[()=>S,$v=>{S=$v}],SRC:[()=>SRC,$v=>{SRC=$v}],NODE:[()=>NODE,$v=>{NODE=$v}],INV:[()=>INV,$v=>{INV=$v}],LOG:[()=>LOG,$v=>{LOG=$v}],FIRST:[()=>FIRST,$v=>{FIRST=$v}],AT:[()=>AT,$v=>{AT=$v}],HAD:[()=>HAD,$v=>{HAD=$v}],CI:[()=>CI,$v=>{CI=$v}],MIS:[()=>MIS,$v=>{MIS=$v}],LOSTM:[()=>LOSTM,$v=>{LOSTM=$v}],BOOK:[()=>BOOK,$v=>{BOOK=$v}],SNAPV:[()=>SNAPV,$v=>{SNAPV=$v}],SNAPS:[()=>SNAPS,$v=>{SNAPS=$v}],FULL:[()=>FULL,$v=>{FULL=$v}],litY:[()=>litY,$v=>{litY=$v}],ONCE:[()=>ONCE,$v=>{ONCE=$v}],DEC:[()=>DEC,$v=>{DEC=$v}],tot:[()=>tot,$v=>{tot=$v}],REF:[()=>REF,$v=>{REF=$v}],RI_:[()=>RI_,$v=>{RI_=$v}],ref:[()=>ref,$v=>{ref=$v}],q:[()=>q,$v=>{q=$v}],y:[()=>y,$v=>{y=$v}],V:[()=>V,$v=>{V=$v}],N0:[()=>N0,$v=>{N0=$v}],S0:[()=>S0,$v=>{S0=$v}],AGE:[()=>AGE,$v=>{AGE=$v}],f:[()=>f,$v=>{f=$v}],m:[()=>m,$v=>{m=$v}],v:[()=>v,$v=>{v=$v}],ps:[()=>ps,$v=>{ps=$v}],my:[()=>my,$v=>{my=$v}],ev:[()=>ev,$v=>{ev=$v}],oc:[()=>oc,$v=>{oc=$v}],L:[()=>L,$v=>{L=$v}],hz:[()=>hz,$v=>{hz=$v}],press:[()=>press,$v=>{press=$v}],km:[()=>km,$v=>{km=$v}],s:[()=>s,$v=>{s=$v}],via:[()=>via,$v=>{via=$v}],cs:[()=>cs,$v=>{cs=$v}],z:[()=>z,$v=>{z=$v}],bk:[()=>bk,$v=>{bk=$v}],named:[()=>named,$v=>{named=$v}],A:[()=>A,$v=>{A=$v}],add:[()=>add,$v=>{add=$v}],meaning:[()=>meaning,$v=>{meaning=$v}],sg:[()=>sg,$v=>{sg=$v}],p:[()=>p,$v=>{p=$v}],x:[()=>x,$v=>{x=$v}],e:[()=>e,$v=>{e=$v}],w:[()=>w,$v=>{w=$v}],k:[()=>k,$v=>{k=$v}],kk:[()=>kk,$v=>{kk=$v}],pp:[()=>pp,$v=>{pp=$v}],to:[()=>to,$v=>{to=$v}],u:[()=>u,$v=>{u=$v}],a_:[()=>a_,$v=>{a_=$v}],b_:[()=>b_,$v=>{b_=$v}],mean:[()=>mean,$v=>{mean=$v}],ch:[()=>ch,$v=>{ch=$v}],i_:[()=>i_,$v=>{i_=$v}],tk:[()=>tk,$v=>{tk=$v}],cond:[()=>cond,$v=>{cond=$v}],val:[()=>val,$v=>{val=$v}],x1:[()=>x1,$v=>{x1=$v}],x2:[()=>x2,$v=>{x2=$v}],ka:[()=>ka,$v=>{ka=$v}],kb:[()=>kb,$v=>{kb=$v}],ia:[()=>ia,$v=>{ia=$v}],ib:[()=>ib,$v=>{ib=$v}],q0:[()=>q0,$v=>{q0=$v}],js:[()=>js,$v=>{js=$v}],nd:[()=>nd,$v=>{nd=$v}],lg:[()=>lg,$v=>{lg=$v}],inv:[()=>inv,$v=>{inv=$v}],CIV:[()=>CIV,$v=>{CIV=$v}],CK:[()=>CK,$v=>{CK=$v}],J0:[()=>J0,$v=>{J0=$v}],bad:[()=>bad,$v=>{bad=$v}],gap:[()=>gap,$v=>{gap=$v}],mn:[()=>mn,$v=>{mn=$v}],nm:[()=>nm,$v=>{nm=$v}]});


HERE_=$X.dirname($X.abspath('/imagery.py'));

IR=$X.imp('image_rules_candidate');SR=$X.imp('script_rules_candidate');han=$X.imp('han');MO=$X.imp('motifs');scr=$X.imp('scr');DL=$X.imp('dials_candidate');
DL.use('image',IR);
DL.use('script',SR);
P_=$X.env.get('PAGE','../page/');
D=$X.jload($X.open($.add(P_,'world.json'),'r'));
H=$X.jload($X.open($.add(P_,'history.json'),'r'));
C=$X.jload($X.open($.add(P_,'culture.json'),'r'));
J=$X.jload($X.open($.add(P_,'han.json'),'r'));
SEED=$.b_int($X.env.get('SEED','41'));
TL=DL.v('img.TOOL');
ED=DL.v('img.EDGE');
P=$.gk(D,'P');
n=$.b_len(P);
Y=$.gk(H,'Y');
NQ=$.b_len(Y);
F=$.gk(C,'F');
G=$.gk(IR.P,'GEN');
M=MO.M;
K=$.b_len(M);
MI=(()=>{const $r=$.D();for(let $t1=$.it(M),$t2=0;$t2<$t1.length;$t2++){const i=$t2;const m=$t1[$t2];$r.set($.gk(m,'k'),i);}return $r;})();
PI=(()=>{const $r=[];for(let $t3=$.it(M),$t4=0;$t4<$t3.length;$t4++){const m=$t3[$t4];$r.push((()=>{const $r=$.D();for(let $t5=$.it($.gk(m,'parts')),$t6=0;$t6<$t5.length;$t6++){const i=$t6;const p=$t5[$t6];$r.set($.gk(p,'k'),i);}return $r;})());}return $r;})();
h01=$.fn(function(...a){return $.h1000($.add([SEED],a));
},[],false);
rle=$.fn(function(a,q,w=2){let v,i;v=null;
for(let $t7=$.it($.b_range(0,$.b_len(a),w)),$t8=0;$t8<$t7.length;$t8++){i=$t7[$t8];if($.t($.le($.ix(a,i),q))){v=$.sl(a,(i+1),$.add(i,w),null);
}else {break;
}
}
return v;
},['a','q','w'],false);
tl=$.fn(function(a,w=2){return (()=>{const $r=[];for(let $t9=0,$t10=NQ;$t9<$t10;$t9++){const q=$t9;$r.push(rle(a,q,w));}return $r;})();
},['a','w'],false);
own=(()=>{const $r=[];for(let $t11=0,$t12=n;$t11<$t12;$t11++){const c=$t11;$r.push((()=>{const $r=[];for(let $t13=$.it(tl($.ix($.gk(H,'own'),c))),$t14=0;$t14<$t13.length;$t14++){const v=$t13[$t14];let $t15;$r.push($.ix(($.t($t15=v)?$t15:[0]),0));}return $r;})());}return $r;})();
FQ=(()=>{const $r=[];for(let $t16=0,$t17=n;$t16<$t17;$t16++){const c=$t16;$r.push((()=>{const $r=[];for(let $t18=$.it(tl($.ix($.gk(C,'L'),c))),$t19=0;$t19<$t18.length;$t19++){const v=$t18[$t19];$r.push($.gk($.ix($.gk(C,'lang'),$.ix(v,0)),'f'));}return $r;})());}return $r;})();
LOSS=(()=>{const $r=[];for(let $t20=0,$t21=17;$t20<$t21;$t20++){const _=$t20;$r.push((()=>{const $r=[];for(let $t22=0,$t23=n;$t22<$t23;$t22++){const _=$t22;$r.push([]);}return $r;})());}return $r;})();
for(let $t24=$.it($.gk(H,'loss')),$t25=0;$t25<$t24.length;$t25++){l=$t24[$t25];for(let $t26=$.it($.b_range(0,$.b_len($.gk(l,'c')),3)),$t27=0;$t27<$t26.length;$t27++){i=$t26[$t27];for(let $t28=$.it($.gk(l,'t')),$t29=0;$t29<$t28.length;$t29++){t=$t28[$t29];$.m_append($.ix($.ix(LOSS,t),$.ix($.gk(l,'c'),i)),[$.ix($.gk(l,'c'),$.add(i,1)),$.ix($.gk(l,'c'),$.add(i,2)),$.gk(l,'n')]);
}
}
}
used=$.fn(function(t,c,y){let $t33;return ($.t($t33=$.ge(y,$.ix($.ix($.gk(H,'U'),t),c)))?(!(()=>{for(let $t30=$.it($.ix($.ix(LOSS,t),c)),$t31=0;$t31<$t30.length;$t31++){const $t32=$.u($t30[$t31]);const a=$t32[0];const b=$t32[1];const _=$t32[2];if(($.t($.le(a,y))&&$.t($.lt(y,b))))return true;}return false;})()):$t33);
},['t','c','y'],false);
adj=$.b_defaultdict($.b_dict);
for(let $t34=$.it($.gk(D,'C')),$t35=0;$t35<$t34.length;$t35++){c=$t34[$t35];if(($.t($.ix(c,0))&&$.t($.ix(c,1)))){{const $t36=620;$.set($.ix(adj,$.sub($.ix(c,0),1)),$.sub($.ix(c,1),1),$t36);$.set($.ix(adj,$.sub($.ix(c,1),1)),$.sub($.ix(c,0),1),$t36);}
}
}
for(let $t37=$.it($.gk(H,'road')),$t38=0;$t38<$t37.length;$t38++){r=$t37[$t38];{const $t39=1000;$.set($.ix(adj,$.ix(r,0)),$.ix(r,1),$t39);$.set($.ix(adj,$.ix(r,1)),$.ix(r,0),$t39);}
}
for(let $t40=$.it($.gk(D,'T')),$t41=0;$t41<$t40.length;$t41++){t=$t40[$t41];if($.t($.gk(t,'s'))){{const $t42=$.sub($.ix($.gk(t,'id'),0),1),$t43=$.sub($.ix($.gk(t,'id'),(-1)),1);a=$t42;b=$t43;}
if($.t($.ne(a,b))){$.m_setdefault($.ix(adj,a),b,500);
$.m_setdefault($.ix(adj,b),a,500);
}
}
}
sea=(()=>{const $r=$.b_set();for(let $t44=$.it($.gk(D,'T')),$t45=0;$t45<$t44.length;$t45++){const t=$t44[$t45];if($.t($.gk(t,'s'))){$r.add([$.sub($.ix($.gk(t,'id'),0),1),$.sub($.ix($.gk(t,'id'),(-1)),1)]);}}return $r;})();
SEA=$.or(sea,(()=>{const $r=$.b_set();for(let $t46=$.it(sea),$t47=0;$t47<$t46.length;$t47++){const $t48=$.u($t46[$t47]);const a=$t48[0];const b=$t48[1];$r.add([b,a]);}return $r;})());
cap=(()=>{const $r=$.D();for(let $t49=$.it($.m_items($.gk(H,'pol'))),$t50=0;$t50<$t49.length;$t50++){const $t51=$.u($t49[$t50]);const k=$t51[0];const v=$t51[1];$r.set($.b_int(k),$.sub($.gk(v,'cap'),1));}return $r;})();
pn=$.fn(function(o,y){let r,a,b;r='';
for(let $t52=$.it($.gk($.ix($.gk(H,'pol'),$.b_str(o)),'n')),$t53=0;$t53<$t52.length;$t53++){const $t54=$.u($t52[$t53]);a=$t54[0];b=$t54[1];if($.t($.le(a,y))){r=b;
}
}
return r;
},['o','y'],false);
stage=$.fn(function(c,y){let u,z;u=((t)=>used(t,c,y));
z=$.ix($.ix($.gk(H,'U'),3),c);
if(($.t(u(15))||$.t(u(16)))){return 9;
}
if($.t(u(13))){return 8;
}
if($.t(u(9))){return 7;
}
if($.t(u(6))){return 6;
}
if(($.t($.ge(y,$.ix($.ix($.gk(H,'K'),6),c)))&&$.t(u(3)))){return 5;
}
if(($.t(u(3))&&(($.t(u(5))&&$.t($.ge(y,$.add(z,400))))||$.t($.ge(y,$.add(z,800)))))){return 4;
}
if(($.t(u(3))&&$.t($.ge(y,$.add(z,120))))){return 3;
}
if($.t(u(1))){return 2;
}
if(($.t(u(0))&&$.t($.ge(y,$.add($.ix($.ix($.gk(H,'U'),0),c),600))))){return 1;
}
return 0;
},['c','y'],false);
ST=(()=>{const $r=[];for(let $t55=0,$t56=n;$t55<$t56;$t55++){const c=$t55;$r.push((()=>{const $r=[];for(let $t57=$.it(Y),$t58=0;$t58<$t57.length;$t58++){const y=$t57[$t58];$r.push(stage(c,y));}return $r;})());}return $r;})();
HWS=$.b_set($.gk($.gk(C,'hw'),'c'));
XS=scr.Scr(C,H,F);
fam=$.at(XS,'fam');
SCO=[0,2,1,4,6,5];
lit=(()=>{const $r=[];for(let $t59=0,$t60=n;$t59<$t60;$t59++){const c=$t59;$r.push((()=>{const $r=[];for(let $t61=$.it(Y),$t62=0;$t62<$t61.length;$t62++){const y=$t61[$t62];$r.push(used(2,c,y));}return $r;})());}return $r;})();
EX=$.add(['日','鳥','獸','獅','樹','魚','富','貴','吉','王','雨'],$.b_list(MO.NOUN));
R=$.random.Random(((SEED*13)+1));
RX=(()=>{const $r=[];for(let $t63=$.it($.gk(C,'rule')),$t64=0;$t64<$t63.length;$t64++){const $t65=$.u($t63[$t64]);const a=$t65[0];const b=$t65[1];$r.push([$.re.compile(a),$.re.sub('\\$(\\d)','\\\\\\1',b),((a==='l'||a==='h')?0:1)]);}return $r;})();
apm=$.D([]);
app=$.fn(function(w,r){let k,v;k=$.add(w,$.b_str(r));
v=$.m_get(apm,k);
if((v==null)){{const $t66=app_(w,r);v=$t66;$.set(apm,k,$t66);}
}
return v;
},['w','r'],false);
app_=$.fn(function(w,r){let a,b,k,v;{const $t67=$.u($.ix(RX,r));a=$t67[0];b=$t67[1];k=$t67[2];}
v=$.re.sub('([aiueo])\\1+','\\1',$.m_sub(a,b,w,k));
return ((($.b_len(v)<2)||!$.t($.re.search('[aiueo]',v))||($.b_len(v)>8))?w:v);
},['w','r'],false);
coin=$.fn(function(k){return $.add($.m_join('',(()=>{const $r=[];for(let $t68=0,$t69=k;$t68<$t69;$t68++){const _=$t68;$r.push($.add($.m_choice(R,'ptkbdgmnslrhwy'),$.m_choice(R,'aaiiuueo')));}return $r;})()),($.t($.lt($.m_random(R),0.45))?$.m_choice(R,'nmtkslr'):''));
},['k'],false);
PW=$.add([null],(()=>{const $r=[];for(let $t70=0,$t71=6;$t70<$t71;$t70++){const _=$t70;$r.push((()=>{const $r=$.D();for(let $t72=$.it(EX),$t73=0;$t73<$t72.length;$t73++){const x=$t72[$t73];$r.set(x,coin($.m_choice(R,[1,2,2])));}return $r;})());}return $r;})());
hst=$.fn(function(c,q){let v;v=rle($.ix($.gk(J,'s'),c),q);
return ((v==null)?(-1):$.ix(v,0));
},['c','q'],false);
memo=$.D([]);
words=$.fn(function(c,q){let k,f,a,s,i,x;let $t78;if($.t($.ge(hst(c,q),0))){return null;
}
k=[c,q];
if($.in(k,memo)){return $.ix(memo,k);
}
f=$.ix(PW,$.ix(F,c));
a=$.ix($.gk(C,'ch'),c);
s=0;
for(let $t74=$.it($.b_range(0,$.b_len(a),2)),$t75=0;$t75<$t74.length;$t75++){i=$t74[$t75];if(($.t($.le($.ix(a,(i+1)),q))&&$.t($.lt($.ix(a,i),0)))){s=i;
}
}
for(let $t76=$.it($.b_range(s,$.b_len(a),2)),$t77=0;$t77<$t76.length;$t77++){i=$t76[$t77];if($.t($.gt($.ix(a,(i+1)),q))){break;
}
x=$.ix(a,i);
if($.t($.lt(x,0))){f=($.t($t78=words($.sub((-1),x),$.ix(a,(i+1))))?$t78:f);
}else if($.t($.lt(x,100))){f=($.t(f)?(()=>{const $r=$.D();for(let $t79=$.it($.m_items(f)),$t80=0;$t80<$t79.length;$t80++){const $t81=$.u($t79[$t80]);const w=$t81[0];const v=$t81[1];$r.set(w,app(v,x));}return $r;})():f);
}

}
$.set(memo,k,f);
return f;
},['c','q'],false);
HK=han.build($.b_sorted((()=>{const $r=$.b_set();for(let $t82=$.it(MO.PUN),$t83=0;$t83<$t82.length;$t83++){const p=$t82[$t83];for(let $t84=$.it($.sl(p,1,3,null)),$t85=0;$t85<$t84.length;$t85++){const x=$t84[$t85];$r.add(x);}}return $r;})(),null,false));
hv=$.D([]);
hsay=$.fn(function(x,s){let k,b,t,_;k=[x,s];
if(!$.in(k,hv)){{const $t86=$.u(han.say($.ix(HK,x),...$.it($.ix($.gk(J,'st'),s))));b=$t86[0];t=$t86[1];_=$t86[2];}
$.set(hv,k,[$.ix($.m_split(b,'/'),0),t]);
}
return $.ix(hv,k);
},['x','s'],false);
near=$.fn(function(a,b,c,q){let s,x,y,w;s=hst(c,q);
if($.t($.ge(s,0))){if((!$.in(a,HK)||!$.in(b,HK))){return null;
}
{const $t87=hsay(a,s),$t88=hsay(b,s);x=$t87;y=$t88;}
return ($.t($.eq(x,y))?[$.m_join('',x),$.m_join('',y)]:null);
}
w=words(c,q);
if((!$.t(w)||!$.in(a,w)||!$.in(b,w))){return null;
}
return ($.t($.le(SR.dist(SR.segs($.ix(w,a)),SR.segs($.ix(w,b))),$.gk(IR.P,'LOAN')))?[$.ix(w,a),$.ix(w,b)]:null);
},['a','b','c','q'],false);
FW=$X.imp('faith');
FA=FW.wave(adj,F,P,h01);
KN=((o,c)=>{let $t89;return (($.gk(o,'know')==null)?true:($.in($.gk($.ix(P,c),'y'),$.gk(o,'know'))?true:($.t($t89=($.in('恆',$.gk(o,'know'))?$.eq($.ix(F,c),3):false))?$t89:($.in('沙',$.gk(o,'know'))?$.eq($.ix(F,c),4):false))))});
swap=$.fn(function(o,c){return $.m_get($.gk(o,'swap'),$.b_str($.gk($.ix(P,c),'y')),$.m_get($.gk(o,'swap'),'*'));
},['o','c'],false);
SHOW=[];
for(let $t90=$.it([[17,640],[1,1130]]),$t91=0;$t91<$t90.length;$t91++){const $t92=$.u($t90[$t91]);o=$t92[0];y0=$t92[1];if($.in(o,cap)){c=$.ix(cap,o);
$.m_append(SHOW,[y0,c,'恆原送來活獅']);
}
}
seenY=(()=>{const $r=[];for(let $t93=0,$t94=n;$t93<$t94;$t93++){const c=$t93;$r.push($.b_min($.add((()=>{const $r=[];for(let $t95=$.it(SHOW),$t96=0;$t96<$t95.length;$t96++){const $t97=$.u($t95[$t96]);const a=$t97[0];const c0=$t97[1];const _=$t97[2];if($.t($.eq(c,c0))){$r.push(a);}}return $r;})(),[Math.pow(10,6)])));}return $r;})();
PHOTO=(()=>{const $r=[];for(let $t98=0,$t99=n;$t98<$t99;$t98++){const c=$t98;$r.push($.add($.ix($.ix($.gk(H,'U'),11),c),60));}return $r;})();
EMB=$.D([]);
for(let $t100=$.it(cap),$t101=0;$t101<$t100.length;$t101++){o=$t100[$t101];$.set(EMB,o,$.ix([$.gk(MI,'beast'),$.gk(MI,'bird'),$.gk(MI,'lion'),$.gk(MI,'sun'),$.gk(MI,'tree')],$.mod($.ix([2,1,3,0,4,0,1,3,2,1],$.mod($.mul(o,7),10)),5)));
}
for(let $t102=$.it([1,16,17]),$t103=0;$t103<$t102.length;$t103++){o=$t102[$t103];$.set(EMB,o,$.gk(MI,'beast'));
}
WK=(()=>{const $r=[];for(let $t104=0,$t105=n;$t104<$t105;$t104++){const c=$t104;$r.push($.ge($.gk($.ix(P,c),'v'),2));}return $r;})();
hop=$.mul([99],n);
fr=(()=>{const $r=[];for(let $t106=0,$t107=n;$t106<$t107;$t106++){const c=$t106;if($.t($.ix(WK,c))){$r.push(c);}}return $r;})();
for(let $t108=$.it(fr),$t109=0;$t109<$t108.length;$t109++){c=$t108[$t109];$.set(hop,c,0);
}
while($.t(fr)){nx=[];
for(let $t110=$.it(fr),$t111=0;$t111<$t110.length;$t111++){c=$t110[$t111];for(let $t112=$.it($.ix(adj,c)),$t113=0;$t113<$t112.length;$t113++){j=$t112[$t113];if($.t($.gt($.ix(hop,j),$.add($.ix(hop,c),1)))){$.set(hop,j,$.add($.ix(hop,c),1));
$.m_append(nx,j);
}
}
}
fr=nx;
}
LO=$X.jload($X.open($.add(P_,'lore.json'),'r'));
FI=(()=>{const $r=$.D();for(let $t114=$.it($.gk(LO,'fact')),$t115=0;$t115<$t114.length;$t115++){const i=$t115;const f=$t114[$t115];$r.set($.gk(f,'k'),i);}return $r;})();
told=$.fn(function(c,e,q){let a,k,i,x,v,L,z,b;a=$.ix($.ix($.gk(LO,'at'),c),e);
k=null;
for(let $t116=$.it($.b_range(0,$.b_len(a),5)),$t117=0;$t117<$t116.length;$t117++){i=$t116[$t117];if($.t($.le($.ix(a,i),q))){k=$.sl(a,i,(i+5),null);
}
}
if((!$.t(k)||$.t($.eq($.ix(k,1),(-2))))){return null;
}
x=$.ix(k,4);
v=(()=>{const $r=[];for(let $t118=0,$t119=7;$t118<$t119;$t118++){const i=$t118;$r.push($.mod($.fd(x,Math.pow(5,i)),5));}return $r;})();
L=$.ix($.ix($.gk(LO,'log'),c),e);
for(let $t120=$.it($.b_range($.mul($.ix(k,3),6),$.b_len(L),6)),$t121=0;$t121<$t120.length;$t121++){i=$t120[$t121];if($.t($.gt($.ix(L,i),q))){break;
}
$.set(v,$.shr($.ix(L,(i+1)),3),$.and($.ix(L,(i+1)),7));
}
z=$.ix($.ix($.gk(LO,'nr'),c),e);
b='';
for(let $t122=$.it($.b_range(0,$.b_len(z),5)),$t123=0;$t123<$t122.length;$t123++){i=$t122[$t123];if($.t($.le($.ix(z,i),q))){b=$.ix($.gk(LO,'names'),$.ix(z,(i+2)));
}
}
return [v,b];
},['c','e','q'],false);
S=(()=>{const $r=[];for(let $t124=0,$t125=n;$t124<$t125;$t124++){const c=$t124;$r.push((()=>{const $r=[];for(let $t126=$.it(M),$t127=0;$t127<$t126.length;$t127++){const m=$t126[$t127];$r.push(($.t($.ix($.ix(MO.PROTO,$.gk(m,'k')),$.ix(F,c)))?IR.fresh($.ix($.ix(MO.PROTO,$.gk(m,'k')),$.ix(F,c)),$.ix(Y,0)):null));}return $r;})());}return $r;})();
SRC=(()=>{const $r=[];for(let $t128=0,$t129=n;$t128<$t129;$t128++){const c=$t128;$r.push((()=>{const $r=[];for(let $t130=$.it(M),$t131=0;$t131<$t130.length;$t131++){const m=$t130[$t131];$r.push($.mul([$.ix(F,c)],$.b_len($.gk(m,'parts'))));}return $r;})());}return $r;})();
NODE=(()=>{const $r=[];for(let $t132=0,$t133=n;$t132<$t133;$t132++){const c=$t132;$r.push((()=>{const $r=[];for(let $t134=$.it(M),$t135=0;$t135<$t134.length;$t135++){const m=$t134[$t135];$r.push($.mul([(-1)],$.b_len($.gk(m,'parts'))));}return $r;})());}return $r;})();
INV=[];
LOG=(()=>{const $r=[];for(let $t136=0,$t137=n;$t136<$t137;$t136++){const _=$t136;$r.push((()=>{const $r=[];for(let $t138=$.it(M),$t139=0;$t139<$t138.length;$t139++){const _=$t138[$t139];$r.push([]);}return $r;})());}return $r;})();
FIRST=(()=>{const $r=[];for(let $t140=0,$t141=n;$t140<$t141;$t140++){const c=$t140;$r.push((()=>{const $r=[];for(let $t142=$.it(M),$t143=0;$t143<$t142.length;$t143++){const m=$t142[$t143];$r.push(($.t($.ix($.ix(MO.PROTO,$.gk(m,'k')),$.ix(F,c)))?$.b_list($.ix($.ix(MO.PROTO,$.gk(m,'k')),$.ix(F,c))):null));}return $r;})());}return $r;})();
AT=(()=>{const $r=[];for(let $t144=0,$t145=n;$t144<$t145;$t144++){const c=$t144;$r.push((()=>{const $r=[];for(let $t146=0,$t147=K;$t146<$t147;$t146++){const m=$t146;$r.push(($.t($.ix($.ix(FIRST,c),m))?[0,(-1)]:null));}return $r;})());}return $r;})();
HAD=$.D([]);
CI=(()=>{const $r=$.D();for(let $t148=$.it(IR.CAUSES),$t149=0;$t149<$t148.length;$t149++){const i=$t149;const k=$t148[$t149];$r.set(k,i);}return $r;})();
MIS=$.b_set();
LOSTM=$.b_set();
BOOK=$.D([]);
SNAPV=[];
SNAPS=[];
FULL=(()=>{const $r=[];for(let $t150=0,$t151=n;$t150<$t151;$t150++){const _=$t150;$r.push((()=>{const $r=[];for(let $t152=$.it(M),$t153=0;$t153<$t152.length;$t153++){const _=$t152[$t153];$r.push([]);}return $r;})());}return $r;})();
litY=(()=>{const $r=[];for(let $t154=0,$t155=n;$t154<$t155;$t154++){const c=$t154;$r.push($.ix($.ix($.gk(H,'U'),2),c));}return $r;})();
ONCE=$.D([]);
DEC=$.D([]);
tot=$.b_Counter();
REF=[];
RI_=$.D([]);
ref=$.fn(function(r){let k;k=$.dumps(r,true);
if(!$.in(k,RI_)){$.set(RI_,k,$.b_len(REF));
$.m_append(REF,r);
}
return $.ix(RI_,k);
},['r'],false);
for(let $t156=0,$t157=NQ;$t156<$t157;$t156++){q=$t156;y=$.ix(Y,q);
V=(()=>{const $r=[];for(let $t158=0,$t159=n;$t158<$t159;$t158++){const c=$t158;$r.push((()=>{const $r=[];for(let $t160=$.it($.ix(S,c)),$t161=0;$t161<$t160.length;$t161++){const s=$t160[$t161];$r.push(($.t(s)?$.b_tuple($.gk(s,'v')):null));}return $r;})());}return $r;})();
N0=(()=>{const $r=[];for(let $t162=0,$t163=n;$t162<$t163;$t162++){const c=$t162;$r.push((()=>{const $r=[];for(let $t164=$.it($.ix(NODE,c)),$t165=0;$t165<$t164.length;$t165++){const x=$t164[$t165];$r.push($.b_tuple(x));}return $r;})());}return $r;})();
S0=(()=>{const $r=[];for(let $t166=0,$t167=n;$t166<$t167;$t166++){const c=$t166;$r.push((()=>{const $r=[];for(let $t168=$.it($.ix(SRC,c)),$t169=0;$t169<$t168.length;$t169++){const x=$t168[$t169];$r.push($.b_tuple(x));}return $r;})());}return $r;})();
AGE=(()=>{const $r=[];for(let $t170=0,$t171=n;$t170<$t171;$t170++){const c=$t170;$r.push((()=>{const $r=[];for(let $t172=$.it($.ix(S,c)),$t173=0;$t173<$t172.length;$t173++){const s=$t172[$t173];$r.push(($.t(s)?$.gk(s,'last'):null));}return $r;})());}return $r;})();
for(let $t174=$.it($.b_sorted($.m_items(cap),null,false)),$t175=0;$t175<$t174.length;$t175++){const $t176=$.u($t174[$t175]);o=$t176[0];c=$t176[1];if(($.t($.ne($.ix($.ix(own,c),q),o))||!$.t($.ix($.ix(lit,c),q))||$.t($.lt(y,$.add($.ix(litY,c),90))))){continue;
}
f=fam(c,y);
for(let $t177=0,$t178=K;$t177<$t178;$t177++){m=$t177;if(($.in([f,m],BOOK)||!$.t($.ix($.ix(V,c),m))||$.t($.gt(h01('book',f,m,q),DL.v('img.BOOK'))))){continue;
}
v=$.b_list($.ix($.ix(V,c),m));
ps=$.gk($.ix(M,m),'parts');
my=[];
for(let $t179=$.it($.ix(MO.MYTH,$.gk($.ix(M,m),'k'))),$t180=0;$t180<$t179.length;$t180++){const $t181=$.u($t179[$t180]);a=$t181[0];b=$t181[1];i=$.ix($.ix(PI,m),a);
if(($.t($.ne($.ix(v,i),b))&&$.t(KN($.ix($.gk($.ix(ps,i),'o'),b),c))&&$.t($.lt(h01('myth',f,m,a,b),DL.v('img.MYTH'))))){if(((a==='leg')&&($.gk($.ix(M,m),'k')==='sun')&&$.t($.ne($.ix(v,$.gk($.ix(PI,m),'in')),1)))){continue;
}
$.m_append(my,i);
$.set(v,i,b);
if(($.b_len(my)===($.in($.gk($.ix(M,m),'k'),['sun','bird'])?2:1))){break;
}
}
}
$.sett(BOOK,[f,m],$.D([['y',y],['q',q],['c',c],['o',o],['f',f],['m',m],['v',(()=>{const $r=[];for(let $t182=$.it(v),$t183=0;$t183<$t182.length;$t183++){const i=$t183;const x=$t182[$t183];$r.push((($.t($.gk($.ix(ps,i),'name'))&&($.t(x)||$.in(i,my)))?x:null));}return $r;})()],['my',my]]));
}
}
for(let $t184=$.it($.m_items(cap)),$t185=0;$t185<$t184.length;$t185++){const $t186=$.u($t184[$t185]);o=$t186[0];c=$t186[1];if(($.t($.eq($.ix(EMB,o),$.gk(MI,'beast')))&&!$.in(o,DEC)&&$.t($.eq($.ix($.ix(own,c),q),o))&&$.t(used(6,c,y))&&$.t($.ge(y,$.add($.ix($.ix($.gk(H,'U'),6),c),90)))&&$.t($.ix($.ix(V,c),2))&&$.t($.ix($.ix($.ix(V,c),2),$.gk($.ix(PI,2),'leg'))))){$.set(DEC,o,q);
}
}
ev=[];
for(let $t187=0,$t188=n;$t187<$t188;$t187++){c=$t187;o=$.ix($.ix(own,c),q);
oc=$.m_get(cap,o);
oc=(((oc!=null)&&$.t($.eq($.ix($.ix(own,oc),q),o)))?oc:null);
f=fam(c,y);
L=$.ix($.ix(lit,c),q);
hz=$.ge(hst(c,q),0);
press=used(6,c,y);
for(let $t189=0,$t190=K;$t189<$t190;$t189++){m=$t189;ps=$.gk($.ix(M,m),'parts');
km=$.gk($.ix(M,m),'k');
s=$.ix($.ix(S,c),m);
if((s==null)){a=$.m_get(FA,c);
via=null;
cs='faith';
if(($.t(a)&&$.t($.le($.ix(a,0),y))&&(km==='lion'))){z=$.ix(a,1);
while(($.t($.ge(z,0))&&!$.t($.ix($.ix(V,z),m)))){z=$.ix($.ix(FA,z),1);
}
if($.t($.ge(z,0))){via=z;
}
}
if((via==null)){z=(()=>{const $r=[];for(let $t191=$.it($.b_sorted($.ix(adj,c),null,false)),$t192=0;$t192<$t191.length;$t192++){const j=$t191[$t192];if(($.t($.ix($.ix(V,j),m))&&$.t($.ix($.ix(AT,j),m))&&$.t($.le($.ix(Y,$.ix($.ix($.ix(AT,j),m),0)),$.sub(y,90))))){$r.push(j);}}return $r;})();
if(($.t(z)&&$.t($.lt(h01('new',c,m,q),DL.v('img.NEW'))))){via=$.ix(z,$.mod(h01('nw',c,m),$.b_len(z)));
cs='learn';
}
}
if((via==null)){continue;
}
$.set($.ix(S,c),m,IR.fresh($.ix($.ix(V,via),m),y));
$.set($.ix($.ix(S,c),m),'last',y);
$.set($.ix(SRC,c),m,$.b_list($.ix($.ix(S0,via),m)));
$.set($.ix(NODE,c),m,$.b_list($.ix($.ix(N0,via),m)));
$.set($.ix(AT,c),m,[q,via]);
$.set($.ix(FIRST,c),m,$.b_list($.ix($.ix(V,via),m)));
{const $t193=tot,$t194=$.add('new-',cs);$.set($t193,$t194,$.iadd($.ix($t193,$t194),1));}
continue;
}
v=$.gk(s,'v');
bk=(($.t(L)&&$.t($.ge(y,$.add($.ix(litY,c),90))))?$.m_get(BOOK,[f,m]):null);
named=($.t(bk)?(()=>{const $r=$.b_set();for(let $t195=$.it($.gk(bk,'v')),$t196=0;$t196<$t195.length;$t196++){const i=$t196;const x=$t195[$t196];if((x!=null)){$r.add(i);}}return $r;})():$.b_set());
A=[];
add=$.fn(function(i,to,cause,r,inv=null){$.m_append(A,$.D([['part',i],['to',to],['cause',cause],['ref',r],['inv',inv]]));
},['i','to','cause','r','inv'],false);
meaning=((i)=>(!((km==='sun')&&($.gk($.ix(ps,i),'k')==='leg')&&$.t($.ne($.ix(v,$.gk($.ix(PI,m),'in')),1)))&&!((km==='beast')&&($.gk($.ix(ps,i),'k')==='claw')&&!$.t($.ix(v,$.gk($.ix(PI,m),'leg'))))));
sg=$.ix($.ix(ST,c),q);
for(let $t197=$.it(ps),$t198=0;$t198<$t197.length;$t198++){i=$t198;p=$t197[$t198];x=$.ix($.gk(p,'o'),$.ix(v,i));
if(($.t($.gt($.gk(x,'need'),sg))&&($.gk(x,'down')!=null)&&$.t(q)&&$.t($.ge($.ix($.ix(ST,c),$.sub(q,1)),$.gk(x,'need'))))){e=(()=>{for(let $t199=0,$t200=17;$t199<$t200;$t199++){const t=$t199;for(let $t201=$.it($.ix($.ix(LOSS,t),c)),$t202=0;$t202<$t201.length;$t202++){const $t203=$.u($t201[$t202]);const a=$t203[0];const b=$t203[1];const nm=$t203[2];if(($.t($.le(a,y))&&$.t($.lt(y,b)))){return nm;}}}return null;})();
if($.t(e)){add(i,$.gk(x,'down'),'lost',$.D([['event',e]]));
}
}
}
if(((km==='beast')&&$.in(o,DEC)&&(oc!=null)&&$.t($.ix(v,$.gk($.ix(PI,m),'leg')))&&$.t($.le($.ix(Y,$.ix(DEC,o)),y))&&!$.t(used(11,oc,y)))){w=($.t($.eq(c,oc))?2:1);
if($.t($.ne($.ix(v,$.gk($.ix(PI,m),'claw')),w))){add($.gk($.ix(PI,m),'claw'),w,'decree',$.D([['realm',o],['y',$.ix(Y,$.ix(DEC,o))]]),['dec',o,w]);
}
}
if(($.t(q)&&($.t($.lt($.ix(Y,$.sub(q,1)),($t204=$.gk($.gk(C,'std'),'y'))))&&$.t($.le($t204,y)))&&$.in(c,$.gk($.gk(C,'std'),'c')))){k=$.ix(cap,16);
for(let $t205=$.it($.b_sorted($.b_range($.b_len(ps)),((i)=>h01('un',m,i)),false)),$t206=0;$t206<$t205.length;$t206++){i=$t205[$t206];if(($.t($.ix($.ix(V,k),m))&&$.t($.ge($.ix($.ix($.ix(N0,k),m),i),0))&&$.t($.ne($.ix($.ix($.ix(V,k),m),i),$.ix(v,i)))&&!$.in(i,[$.m_get($.ix(PI,m),'claw')])&&$.t($.le($.gk($.ix($.gk($.ix(ps,i),'o'),$.ix($.ix($.ix(V,k),m),i)),'need'),sg)))){add(i,$.ix($.ix($.ix(V,k),m),i),'unify',$.D([['event','大衍統一字形'],['y',$.gk($.gk(C,'std'),'y')],['via',k]]),$.ix($.ix($.ix(N0,k),m),i));
}
}
}
if(($.t(q)&&$.t(o)&&$.t($.ne($.ix($.ix(own,c),$.sub(q,1)),o))&&$.t($.ix($.ix(own,c),$.sub(q,1)))&&(oc!=null)&&$.t($.ne(oc,c))&&$.t($.eq($.ix(EMB,o),m))&&$.t($.ix($.ix(V,oc),m)))){for(let $t207=$.it($.b_sorted($.b_range($.b_len(ps)),((i)=>h01('rl',o,i)),false)),$t208=0;$t208<$t207.length;$t208++){i=$t207[$t208];if(($.t($.ge($.ix($.ix($.ix(N0,oc),m),i),0))&&$.t($.ne($.ix($.ix($.ix(V,oc),m),i),$.ix(v,i)))&&($.gk($.ix(ps,i),'k')!=='claw')&&$.t($.le($.gk($.ix($.gk($.ix(ps,i),'o'),$.ix($.ix($.ix(V,oc),m),i)),'need'),sg)))){add(i,$.ix($.ix($.ix(V,oc),m),i),'realm',$.D([['realm',o],['via',oc]]),$.ix($.ix($.ix(N0,oc),m),i));
}
}
}
a=$.m_get(FA,c);
if(($.t(a)&&($.t($.lt(($.t(q)?$.ix(Y,$.sub(q,1)):(-9999)),($t209=$.ix(a,0))))&&$.t($.le($t209,y)))&&$.t($.ge($.ix(a,1),0)))){for(let $t210=$.it([['sun','in',3],['beast','hold',1],['fish','with',2],['lion','foot',3],['lion','mane',1],['tree','foot',4]]),$t211=0;$t211<$t210.length;$t211++){const $t212=$.u($t210[$t211]);kk=$t212[0];pp=$t212[1];to=$t212[2];i=($.t($.eq(km,kk))?$.m_get($.ix(PI,m),pp):null);
if(((i!=null)&&$.t($.ne($.ix(v,i),to))&&$.t($.lt(h01('fa',c,kk,pp),DL.v('img.FAITH')))&&!$.in(i,named)&&$.t($.le($.gk($.ix($.gk($.ix(ps,i),'o'),to),'need'),sg)))){add(i,to,'faith',$.D([['via',$.ix(a,1)]]),['fa',m,i,to]);
}
}
}
for(let $t213=$.it(ps),$t214=0;$t214<$t213.length;$t214++){i=$t214;p=$t213[$t214];w=$.ix($.gk(p,'o'),$.ix(v,i));
if((($.gk(p,'k')==='head')&&(km==='lion')&&$.in($.ix(v,i),[1,2]))){if(($.t(q)&&($.t($.lt($.ix(Y,$.sub(q,1)),($t215=$.ix(seenY,c))))&&$.t($.le($t215,y))))){add(i,0,'seen',$.D([['event','恆原送來活獅']]));
}else if(($.t(q)&&($.t($.lt($.ix(Y,$.sub(q,1)),($t216=$.ix(PHOTO,c))))&&$.t($.le($t216,y)))&&$.t($.lt(h01('ph',c),360)))){add(i,0,'seen',$.D([['event','看到照片']]),['ph',m,i]);
}

}
}
for(let $t217=$.it(ps),$t218=0;$t218<$t217.length;$t218++){i=$t218;p=$t217[$t218];x=$.ix($.gk(p,'o'),$.ix(v,i));
if((!$.t(KN(x,c))&&(swap(x,c)!=null)&&$.t($.gt($.ix(seenY,c),y))&&$.t($.gt($.ix(PHOTO,c),y))&&$.t($.lt(h01('sw',c,m,i),DL.v('img.LOCAL'))))){add(i,swap(x,c),'local',$.D([['seen',$.ix(v,i)]]),['lo',m,i,$.ix(v,i),swap(x,c),$.ix(F,c)]);
}
u=$.gk(x,'up');
if(((u!=null)&&$.t($.ix(WK,c))&&$.t(meaning(i))&&$.t($.le($.gk($.ix($.gk(p,'o'),u),'need'),sg))&&$.t($.lt(h01('tool',c,m,i,u),TL)))){if(($.t($.gk($.ix($.gk(p,'o'),u),'need'))||$.t($.lt(h01('t0',c,m,i),500)))){add(i,u,'tool',$.D([['stage',sg]]));
}
}
if(($.t(bk)&&($.ix($.gk(bk,'v'),i)!=null)&&$.t($.ne($.ix($.gk(bk,'v'),i),$.ix(v,i)))&&$.t($.le($.gk($.ix($.gk(p,'o'),$.ix($.gk(bk,'v'),i)),'need'),sg))&&$.t($.lt(h01('bk',c,m,i),($.in(i,$.gk(bk,'my'))?820:420)))&&!($.in([c,m,i],MIS)&&!$.t(press)))){add(i,$.ix($.gk(bk,'v'),i),'text',$.D([['book',$.gk(bk,'y')],['at',$.gk(bk,'c')],['my',$.b_int($.in(i,$.gk(bk,'my')))]]),['b',f,m,i]);
}
if((($.gk(x,'down')!=null)&&!$.in($.gk(p,'k'),['body','pose','trunk','bough'])&&!$.in([c,m,i],LOSTM)&&!$.in(i,named)&&$.t($.ge($.ix(hop,c),2))&&!$.t($.ix(WK,c))&&$.t($.lt(h01('cp',c,m,i,$.ix(v,i)),DL.v('img.COPY'))))){add(i,$.gk(x,'down'),'copy',$.D([['far',$.ix(hop,c)],['lit',$.b_int(L)]]));
}
if((($.gk(x,'down')==null)&&$.t($.ix(v,i))&&!$.in(i,named)&&$.t($.ge($.ix(hop,c),2))&&$.t($.lt(h01('cp',c,m,i,$.ix(v,i)),$.add(DL.v('img.COPY'),4)))&&$.in($.gk(p,'k'),['head','num']))){add(i,0,'copy',$.D([['far',$.ix(hop,c)],['lit',$.b_int(L)]]));
}
}
for(let $t219=$.it(($.t(hz)?MO.PUN:MO.PUN2)),$t220=0;$t220<$t219.length;$t220++){const $t221=$.u($t219[$t220]);kk=$t221[0];a_=$t221[1];b_=$t221[2];pp=$t221[3];to=$t221[4];mean=$t221[5];if($.t($.ne(kk,km))){continue;
}
i=$.ix($.ix(PI,m),pp);
if(($.t($.eq($.ix(v,i),to))||($.in(i,named)&&$.t($.ne($.ix($.gk(bk,'v'),i),to)))||$.t($.gt($.gk($.ix($.gk($.ix(ps,i),'o'),to),'need'),sg)))){continue;
}
z=near(a_,b_,c,q);
if(($.t(z)&&$.t($.lt(h01('pun',c,kk,b_),($.t($.ix(WK,c))?DL.v('img.PUN'):$.fd($.mul(DL.v('img.PUN'),3),10)))))){add(i,to,'pun',$.D([['a',a_],['b',b_],['x',$.ix(z,0)],['y',$.ix(z,1)],['mean',mean]]));
}
}
if(($.t($.eq(f,0))&&$.t(L)&&$.t(hz)&&$.t($.ge(sg,5))&&($.t($.ix(WK,c))||$.t($.eq(c,oc))))){for(let $t222=$.it([['sun','in',4,'日'],['tree','top',3,'壽'],['fish','with',3,'餘']]),$t223=0;$t223<$t222.length;$t223++){const $t224=$.u($t222[$t223]);kk=$t224[0];pp=$t224[1];to=$t224[2];ch=$t224[3];if(($.t($.eq(kk,km))&&$.t($.ne($.ix(v,$.ix($.ix(PI,m),pp)),to))&&$.t($.lt(h01('sg',c,kk),170))&&((kk!=='fish')||$.t(near('魚','餘',c,q))))){add($.ix($.ix(PI,m),pp),to,'sign',$.D([['ch',ch]]),['sg',m]);
}
}
}
for(let $t225=$.it(MO.TALE),$t226=0;$t226<$t225.length;$t226++){i_=$t226;const $t227=$.u($t225[$t226]);tk=$t227[0];cond=$t227[1];val=$t227[2];kk=$t227[3];pp=$t227[4];to=$t227[5];if(($.t($.ne(kk,km))||$.t($.eq($.ix(v,$.ix($.ix(PI,m),pp)),to))||$.t($.gt($.gk($.ix($.gk($.ix(ps,$.ix($.ix(PI,m),pp)),'o'),to),'need'),sg))||!$.t(KN($.ix($.gk($.ix(ps,$.ix($.ix(PI,m),pp)),'o'),to),c))||($.in($.ix($.ix(PI,m),pp),named)&&$.t($.lt(h01('tb',c,i_),700))))){continue;
}
z=told(c,$.ix(FI,tk),q);
if(($.t(z)&&$.t(((cond==='b')?$.eq($.ix(z,1),val):$.ge($.ix($.ix(z,0),$.ix($.D([['who',0],['cause',3]]),cond)),val)))&&$.t($.lt(h01('tale',c,i_),DL.v('img.TALE'))))){add($.ix($.ix(PI,m),pp),to,'tale',$.D([['tale',$.ix(FI,tk)],['how',cond]]),['ta',i_,$.ix(F,c)]);
}
}
if($.t(bk)){if(($.t($.eq(f,0))&&$.t($.ge($.ix(hop,c),1))&&!$.t(press))){for(let $t228=$.it(((km==='sun'||km==='bird')?[['leg','三足','二足',1,0]]:[])),$t229=0;$t229<$t228.length;$t229++){const $t230=$.u($t228[$t229]);pp=$t230[0];a_=$t230[1];b_=$t230[2];x1=$t230[3];x2=$t230[4];i=$.ix($.ix(PI,m),pp);
if(($.t($.eq($.ix($.gk(bk,'v'),i),x1))&&$.t($.eq($.ix(v,i),x1))&&$.t($.lt(h01('mr',c,m),150))&&$.t($.ge(sg,4)))){add(i,x2,'misread',$.D([['a',a_],['b',b_],['how','sign']]));
}
}
}else if(($.t(f)&&$.t($.lt(h01('mr',c,m),420)))){for(let $t231=$.it($.m_items(MO.NOUN)),$t232=0;$t232<$t231.length;$t232++){const $t233=$.u($t231[$t232]);a_=$t233[0];ka=$t233[1];for(let $t234=$.it($.m_items(MO.NOUN)),$t235=0;$t235<$t234.length;$t235++){const $t236=$.u($t234[$t235]);b_=$t236[0];kb=$t236[1];if(($.t($.eq(ka,kb))||!$.in(ka,$.ix(PI,m))||!$.in(kb,$.ix(PI,m)))){continue;
}
{const $t237=$.ix($.ix(PI,m),ka),$t238=$.ix($.ix(PI,m),kb);ia=$t237;ib=$t238;}
if(($.t($.ix($.gk(bk,'v'),ia))&&!$.t($.ix(v,ib))&&$.t((z=near(a_,b_,c,q))))){t=($.t($t239=$.gk($.ix($.gk($.ix(ps,ib),'o'),0),'up'))?$t239:1);
if($.t($.le($.gk($.ix($.gk($.ix(ps,ib),'o'),t),'need'),sg))){add(ib,t,'misread',$.D([['a',a_],['b',b_],['x',$.ix(z,0)],['y',$.ix(z,1)],['how','sound']]));
}
}
}
}
}

}
if(($.t($.eq(c,oc))&&$.t(press)&&$.t($.ge(y,$.add($.ix($.ix($.gk(H,'U'),6),c),90)))&&$.t(L)&&!$.in([c,m],ONCE))){q0=(()=>{for(let $t240=$.it($.b_range($.sub(q,1),(-1),(-1))),$t241=0;$t241<$t240.length;$t241++){const k=$t240[$t241];if($.t($.le($.ix(Y,k),$.sub(y,1100)))){return k;}}return null;})();
if(((q0!=null)&&$.t($.ix($.ix($.ix(SNAPV,q0),c),m)))){z=(()=>{const $r=[];for(let $t242=$.it($.ix($.ix($.ix(SNAPV,q0),c),m)),$t243=0;$t243<$t242.length;$t243++){const i=$t243;const x=$t242[$t243];if(($.t($.ne(x,$.ix(v,i)))&&$.t(x)&&($.gk($.ix(ps,i),'k')!=='claw')&&$.t(meaning(i)))){$r.push(i);}}return $r;})();
if(($.t(z)&&$.t($.lt(h01('rv',c,m),600)))){i=$.ix(z,$.mod(h01('rv2',c,m),$.b_len(z)));
add(i,$.ix($.ix($.ix($.ix(SNAPV,q0),c),m),i),'revive',$.D([['old',$.ix(Y,q0)]]));
}
}
}
js=(()=>{const $r=[];for(let $t244=$.it($.m_items($.ix(adj,c))),$t245=0;$t245<$t244.length;$t245++){const $t246=$.u($t244[$t245]);const j=$t246[0];const w=$t246[1];$r.push([$.fd($.mul($.fd($.mul($.fd($.mul(w,($.t($.eq($.ix($.ix(own,j),q),o))?1000:860)),1000),($.t($.eq($.ix($.ix(FQ,j),q),$.ix($.ix(FQ,c),q)))?1000:550)),1000),(($.t($.eq(fam(j,y),f))&&$.t($.ix($.ix(lit,j),q))&&$.t(L))?1000:800)),1000),j]);}return $r;})();
if(((oc!=null)&&$.t($.ne(oc,c))&&!$.in(oc,$.ix(adj,c)))){$.m_append(js,[Math.floor((700*($.t($.eq($.ix($.ix(FQ,oc),q),$.ix($.ix(FQ,c),q)))?1000:550))/1000),oc]);
}
for(let $t247=$.it($.b_sorted(js,null,true)),$t248=0;$t248<$t247.length;$t248++){const $t249=$.u($t247[$t248]);w=$t249[0];j=$t249[1];if(!$.t($.ix($.ix(V,j),m))){continue;
}
for(let $t250=$.it(ps),$t251=0;$t251<$t250.length;$t251++){i=$t251;p=$t250[$t251];t=$.ix($.ix($.ix(V,j),m),i);
nd=$.ix($.ix($.ix(N0,j),m),i);
if(($.t($.eq(t,$.ix(v,i)))||$.t($.lt(nd,0))||$.t($.eq(nd,$.ix($.ix($.ix(NODE,c),m),i)))||$.t($.gt($.gk($.ix($.gk(p,'o'),t),'need'),sg)))){continue;
}
if($.t($.le($.gk($.ix(INV,nd),'q'),($.t($.ge($.ix($.ix($.ix(NODE,c),m),i),0))?$.gk($.ix(INV,$.ix($.ix($.ix(NODE,c),m),i)),'q'):(-1))))){continue;
}
if(($.t(bk)&&($.ix($.gk(bk,'v'),i)!=null))){continue;
}
if((($.gk(p,'k')==='claw')||(!$.t(meaning(i))&&!((km==='sun')&&($.gk(p,'k')==='leg'))))){continue;
}
if(($.in($.gk($.ix(INV,nd),'cause'),['copy','lost','misread','revive'])&&$.t($.lt(h01('ln2',nd,c),760)))){continue;
}
if($.t($.lt($.sub(y,$.m_get(HAD,[c,m,i,t],(-99999))),900))){continue;
}
if((($.gk($.ix(INV,nd),'cause')==='tale')&&!$.t(told(c,$.gk($.gk($.ix(INV,nd),'ref'),'tale'),q)))){continue;
}
if(($.in($.gk($.ix(INV,nd),'cause'),['pun','sign'])&&$.t(($.t($.m_get($.ix(INV,nd),'hz'))?(!$.t(hz)):$.ne($.ix($.ix(FQ,c),q),$.ix($.ix(FQ,j),q)))))){continue;
}
if((($.gk($.ix(INV,nd),'cause')==='pun')&&$.t(hz)&&!$.t(near($.gk($.gk($.ix(INV,nd),'ref'),'a'),$.gk($.gk($.ix(INV,nd),'ref'),'b'),c,q)))){continue;
}
if($.t($.ge(h01('edge',nd,$.min2(c,j),$.max2(c,j)),$.fd($.mul(w,ED),1000)))){continue;
}
if((!$.t(KN($.ix($.gk(p,'o'),t),c))&&$.t($.lt(h01('kn',c,m,i),500)))){continue;
}
add(i,t,'learn',$.D([['via',j],['inv',nd]]),nd);
}
}
{const $t252=$.u(IR.step(s,y,A,named,press));$.set($.ix(S,c),m,$t252[0]);lg=$t252[1];}
for(let $t253=$.it(lg),$t254=0;$t254<$t253.length;$t254++){x=$t253[$t254];$.sett(HAD,[c,m,$.gk(x,'part'),$.gk(x,'old')],y);
if(($.gk(x,'cause')==='copy')){$.m_add(LOSTM,[c,m,$.gk(x,'part')]);
}
if(($.gk(x,'cause')==='misread')){$.m_add(MIS,[c,m,$.gk(x,'part')]);
}else if(($.gk(x,'cause')==='text')){$.m_discard(MIS,[c,m,$.gk(x,'part')]);
}

a=(()=>{for(let $t255=$.it(A),$t256=0;$t256<$t255.length;$t256++){const z=$t255[$t256];if(($.t($.eq($.gk(z,'part'),$.gk(x,'part')))&&$.t($.eq($.gk(z,'to'),$.gk(x,'to')))&&$.t($.eq($.gk(z,'cause'),$.gk(x,'cause'))))){return z;}}return $.stop();})();
inv=$.gk(a,'inv');
r=$.gk(x,'ref');
{const $t257=tot,$t258=$.gk(x,'cause');$.set($t257,$t258,$.iadd($.ix($t257,$t258),1));}
via=$.m_get(r,'via',(-1));
if((($.gk(x,'cause')==='learn')||($.in($.gk(x,'cause'),['unify','realm'])&&$.isi(inv,['int'])&&$.t($.ge(inv,0))))){nd=inv;
}else if(($.isi(inv,['tuple'])&&$.in(inv,ONCE))){nd=$.ix(ONCE,inv);
}else {nd=$.b_len(INV);
$.m_append(INV,(($.gk(x,'cause')!=='faith')?$.D([['m',m],['part',$.gk(x,'part')],['to',$.gk(x,'to')],['q',q],['c',c],['cause',$.gk(x,'cause')],['ref',r],['hz',hz],['src',($.in($.gk(x,'cause'),['unify','realm'])?$.ix($.ix($.ix(S0,via),m),$.gk(x,'part')):(($.gk(x,'cause')==='text')?$.ix(F,$.gk(bk,'c')):$.ix(F,c)))]]):$.D([['m',m],['part',$.gk(x,'part')],['to',$.gk(x,'to')],['q',q],['c',c],['cause','faith'],['ref',r],['hz',hz],['src',3]])));
if($.isi(inv,['tuple'])){$.set(ONCE,inv,nd);
}
}

if(($.gk(x,'cause')==='revive')){$.sett(ONCE,[c,m],nd);
}
$.set($.ix($.ix(NODE,c),m),$.gk(x,'part'),nd);
$.set($.ix($.ix(SRC,c),m),$.gk(x,'part'),$.gk($.ix(INV,nd),'src'));
$.m_append($.ix($.ix(FULL,c),m),x);
{const $t264=$.ix(LOG,c),$t265=m;$.set($t264,$t265,$.iadd($.ix($t264,$t265),[q,nd,via,$.b_max((()=>{const $r=[];for(let $t259=0,$t260=NQ;$t259<$t260;$t259++){const k=$t259;if($.t($.le($.ix(Y,k),$.gk(x,'since')))){$r.push(k);}}return $r;})()),$.ix(CI,$.gk(x,'cause')),(($.gk(x,'cause')==='learn')?(-1):ref((()=>{const $r=$.D();for(let $t261=$.it($.m_items(r)),$t262=0;$t262<$t261.length;$t262++){const $t263=$.u($t261[$t262]);const k=$t263[0];const v_=$t263[1];if(!(k==='via'||k==='inv')){$r.set(k,v_);}}return $r;})()))]));}
}
}
}
$.m_append(SNAPV,(()=>{const $r=[];for(let $t266=0,$t267=n;$t266<$t267;$t266++){const c=$t266;$r.push((()=>{const $r=[];for(let $t268=$.it($.ix(S,c)),$t269=0;$t269<$t268.length;$t269++){const s=$t268[$t269];$r.push(($.t(s)?$.b_tuple($.gk(s,'v')):null));}return $r;})());}return $r;})());
$.m_append(SNAPS,(()=>{const $r=[];for(let $t270=0,$t271=n;$t270<$t271;$t270++){const c=$t270;$r.push((()=>{const $r=[];for(let $t272=$.it($.ix(SRC,c)),$t273=0;$t273<$t272.length;$t273++){const x=$t272[$t273];$r.push($.b_tuple(x));}return $r;})());}return $r;})());
}
CIV=$.fn(function(c,q){let y,t,z;y=$.ix(Y,q);
t=(()=>{const $r=[];for(let $t274=0,$t275=K;$t274<$t275;$t274++){const m=$t274;if($.t($.ix($.ix($.ix(SNAPV,q),c),m))){$r.push(IR.shares($.ix($.ix($.ix(SNAPS,q),c),m),7));}}return $r;})();
z=[];
if($.t($.ix($.ix(lit,c),q))){z=[$.ix(SCO,fam(c,y))];
if(($.in(c,HWS)&&$.t($.ge(y,$.gk($.gk(C,'hw'),'y')))&&!$.t(used(11,c,y)))){$.m_append(z,$.ix(SCO,0));
}
}
return IR.belongs(t,z);
},['c','q'],false);
if((($X.main==='imagery'?'__main__':'imagery')==='__main__')){CK=$.b_list(IR.CAUSES);
J0=$.D([['far',MO.FAR],['motifs',(()=>{const $r=[];for(let $t276=$.it(M),$t277=0;$t277<$t276.length;$t277++){const m=$t276[$t277];$r.push($.D([['k',$.gk(m,'k')],['n',$.gk(m,'n')],['parts',(()=>{const $r=[];for(let $t278=$.it($.gk(m,'parts')),$t279=0;$t279<$t278.length;$t279++){const p=$t278[$t279];$r.push($.D([['n',$.gk(p,'n')],['b',$.gk(p,'name')],['o',(()=>{const $r=[];for(let $t280=$.it($.gk(p,'o')),$t281=0;$t281<$t280.length;$t281++){const o=$t280[$t281];$r.push($.gk(o,'n'));}return $r;})()]]));}return $r;})()]]));}return $r;})()],['proto',(()=>{const $r=[];for(let $t282=$.it(M),$t283=0;$t283<$t282.length;$t283++){const m=$t282[$t283];$r.push($.ix(MO.PROTO,$.gk(m,'k')));}return $r;})()],['cause',(()=>{const $r=[];for(let $t284=$.it(CK),$t285=0;$t285<$t284.length;$t285++){const k=$t284[$t285];$r.push([k,$.ix($.ix(IR.CAUSES,k),0),$.b_int($.ix($.ix(IR.CAUSES,k),1))]);}return $r;})()],['inv',(()=>{const $r=[];for(let $t286=$.it(INV),$t287=0;$t287<$t286.length;$t287++){const x=$t286[$t287];$r.push([$.gk(x,'m'),$.add($.mul($.gk(x,'part'),8),$.gk(x,'to')),$.gk(x,'q'),$.gk(x,'c'),$.m_index(CK,$.gk(x,'cause')),ref((()=>{const $r=$.D();for(let $t288=$.it($.m_items($.gk(x,'ref'))),$t289=0;$t289<$t288.length;$t289++){const $t290=$.u($t288[$t289]);const k=$t290[0];const v=$t290[1];if((k!=='inv')){$r.set(k,v);}}return $r;})()),$.gk(x,'src')]);}return $r;})()],['ref',REF],['at',(()=>{const $r=[];for(let $t291=0,$t292=n;$t291<$t292;$t291++){const c=$t291;$r.push((()=>{const $r=[];for(let $t293=0,$t294=K;$t293<$t294;$t293++){const m=$t293;$r.push(($.t($.ix($.ix(AT,c),m))?$.b_list($.ix($.ix(AT,c),m)):0));}return $r;})());}return $r;})()],['log',(()=>{const $r=[];for(let $t295=0,$t296=n;$t295<$t296;$t295++){const c=$t295;$r.push((()=>{const $r=[];for(let $t297=0,$t298=K;$t297<$t298;$t297++){const m=$t297;$r.push($.ix($.ix(LOG,c),m));}return $r;})());}return $r;})()],['book',(()=>{const $r=[];for(let $t299=$.it($.b_sorted($.m_items(BOOK),null,false)),$t300=0;$t300<$t299.length;$t300++){const $t301=$.u($t299[$t300]);const $t302=$.u($t301[0]);const f=$t302[0];const m=$t302[1];const b=$t301[1];$r.push([$.gk(b,'y'),$.gk(b,'c'),f,m,$.gk(b,'v'),$.gk(b,'my')]);}return $r;})()],['stat',[$.b_sum((()=>{const $r=[];for(let $t303=$.it(FULL),$t304=0;$t304<$t303.length;$t304++){const a=$t303[$t304];for(let $t305=$.it(a),$t306=0;$t306<$t305.length;$t306++){const b=$t305[$t306];for(let $t307=$.it(b),$t308=0;$t308<$t307.length;$t308++){const x=$t307[$t308];$r.push((!$.t($.ix($.ix(IR.CAUSES,$.gk(x,'cause')),1))));}}}return $r;})()),$.b_sum((()=>{const $r=[];for(let $t309=$.it(FULL),$t310=0;$t310<$t309.length;$t310++){const a=$t309[$t310];for(let $t311=$.it(a),$t312=0;$t312<$t311.length;$t312++){const b=$t311[$t312];for(let $t313=$.it(b),$t314=0;$t314<$t313.length;$t314++){const x=$t313[$t314];$r.push($.ix($.ix(IR.CAUSES,$.gk(x,'cause')),1));}}}return $r;})())]],['faith',(()=>{const $r=[];for(let $t315=0,$t316=n;$t315<$t316;$t315++){const c=$t315;$r.push($.b_list($.m_get(FA,c,[9999,(-1)])));}return $r;})()],['emb',EMB],['dec',(()=>{const $r=$.D();for(let $t317=$.it($.m_items(DEC)),$t318=0;$t318<$t317.length;$t318++){const $t319=$.u($t317[$t318]);const o=$t319[0];const q=$t319[1];$r.set(o,$.ix(Y,q));}return $r;})()],['sco',SCO]]);
if(!$.t($X.env.get('DRY'))){$.m_write($X.open($.add(P_,'images.json'),'w'),$.dumps(J0,false));
}
bad=0;
gap=[];
for(let $t320=0,$t321=n;$t320<$t321;$t320++){c=$t320;for(let $t322=0,$t323=K;$t322<$t323;$t322++){m=$t322;if(!$.t($.ix($.ix(FIRST,c),m))){continue;
}
{const $t324=$.u(IR.audit($.ix($.ix(FIRST,c),m),$.ix($.ix(FULL,c),m)));e=$t324[0];v=$t324[1];}
bad=(bad+$.b_len(e));
if(($.t(e)&&(bad<9))){undefined;
}
if($.t($.ne(v,$.gk($.ix($.ix(S,c),m),'v')))){undefined;
}
}
}
undefined;
for(let $t325=$.it([(-3000),(-1000),(-230),500,1082,1800,2026]),$t326=0;$t326<$t325.length;$t326++){y=$t325[$t326];q=$.m_index(Y,y);
undefined;
}
undefined;
for(let $t327=$.it([(-600),500,1082,1800,2026]),$t328=0;$t328<$t327.length;$t328++){y=$t327[$t328];q=$.m_index(Y,y);
A=[];
for(let $t329=0,$t330=n;$t329<$t330;$t329++){c=$t329;$.m_append(A,CIV(c,q));
}
mn=(()=>{const $r=[];for(let $t331=$.it(A),$t332=0;$t332<$t331.length;$t332++){const a=$t331[$t332];$r.push($.m_index(a,$.b_max(a)));}return $r;})();
undefined;
}
for(let $t333=$.it([['兩尾','num',1],['餘字','with',3],['蓮花','with',2]]),$t334=0;$t334<$t333.length;$t334++){const $t335=$.u($t333[$t334]);nm=$t335[0];k=$t335[1];to=$t335[2];undefined;
}
}
};
MODS['motifs']=($X,$)=>{'use strict';let FAR,O,M,PROTO,PUN,PUN2,NOUN,MYTH,TALE;
$X.exp('motifs',{FAR:[()=>FAR,$v=>{FAR=$v}],O:[()=>O,$v=>{O=$v}],M:[()=>M,$v=>{M=$v}],PROTO:[()=>PROTO,$v=>{PROTO=$v}],PUN:[()=>PUN,$v=>{PUN=$v}],PUN2:[()=>PUN2,$v=>{PUN2=$v}],NOUN:[()=>NOUN,$v=>{NOUN=$v}],MYTH:[()=>MYTH,$v=>{MYTH=$v}],TALE:[()=>TALE,$v=>{TALE=$v}]});

FAR=['瀾川','朔野','椰海','恆原','沙洲','東嶼','雪原'];
O=$.fn((n,need=0,up=null,down=null,know=null,swap=null)=>{let $t1;return $.D([['n',n],['need',need],['up',up],['down',down],['know',know],['swap',($.t($t1=swap)?$t1:$.D([]))]])},['n','need','up','down','know','swap'],false);
M=[$.D([['k','sun'],['n','日'],['parts',[$.D([['k','disc'],['n','輪'],['name',1],['o',[O('實心圓'),O('圓心一點'),$.kw(O,['同心圓',2],$.D([['down',0]])),$.kw(O,['旋渦',1],$.D([['down',0]])),$.kw(O,['十字輪',0],$.D([['down',2]]))]]]),$.D([['k','ray'],['n','芒'],['name',1],['o',[$.kw(O,['沒有芒'],$.D([['up',1]])),$.kw(O,['短芒'],$.D([['up',2],['down',0]])),$.kw(O,['尖芒',2],$.D([['up',3],['down',1]])),$.kw(O,['火焰',4],$.D([['down',1]]))]]]),$.D([['k','in'],['n','輪中'],['name',1],['o',[O('空的'),$.kw(O,['一隻鳥',1],$.D([['down',0]])),$.kw(O,['一張臉',0],$.D([['down',0]])),$.kw(O,['蓮花',3],$.D([['down',0]])),$.kw(O,['日字',5],$.D([['down',0]]))]]]),$.D([['k','leg'],['n','鳥足'],['name',1],['o',[O('兩隻腳'),$.kw(O,['三隻腳'],$.D([['down',0]]))]]]),$.D([['k','wing'],['n','翼'],['name',1],['o',[O('沒有翼'),$.kw(O,['一對翼',1],$.D([['down',0]]))]]]),$.D([['k','base'],['n','下面'],['name',0],['o',[$.kw(O,['什麼都沒有'],$.D([['up',1]])),$.kw(O,['雲',3],$.D([['down',0]])),$.kw(O,['山',0],$.D([['down',0]])),$.kw(O,['船',0],$.D([['down',0],['know',[0,2,6]],['swap',$.D([['*',1]])]]))]]])]]]),$.D([['k','bird'],['n','鳥'],['parts',[$.D([['k','crest'],['n','冠'],['name',1],['o',[$.kw(O,['沒有冠'],$.D([['up',1]])),$.kw(O,['一撮翎'],$.D([['up',2],['down',0]])),$.kw(O,['三根翎',3],$.D([['down',1]])),$.kw(O,['肉冠',0],$.D([['down',0]])),$.kw(O,['花冠',5],$.D([['down',1]]))]]]),$.D([['k','beak'],['n','喙'],['name',0],['o',[O('短喙'),$.kw(O,['鉤喙'],$.D([['down',0]])),$.kw(O,['長喙'],$.D([['down',0]]))]]]),$.D([['k','neck'],['n','頸'],['name',0],['o',[O('短頸'),$.kw(O,['長頸'],$.D([['down',0]]))]]]),$.D([['k','wing'],['n','翼'],['name',1],['o',[O('收著翼'),$.kw(O,['張開翼'],$.D([['down',0]]))]]]),$.D([['k','tail'],['n','尾'],['name',1],['o',[$.kw(O,['短尾'],$.D([['up',1]])),$.kw(O,['一根長翎',0],$.D([['up',2],['down',0]])),$.kw(O,['三根長翎',3],$.D([['down',1]])),$.kw(O,['眼斑翎',2],$.D([['down',2],['know',[2,'恆']],['swap',$.D([['*',2]])]])),$.kw(O,['叉尾'],$.D([['down',0]]))]]]),$.D([['k','leg'],['n','足'],['name',1],['o',[O('兩隻腳'),$.kw(O,['三隻腳'],$.D([['down',0]])),$.kw(O,['一隻腳'],$.D([['down',0]]))]]]),$.D([['k','skin'],['n','身紋'],['name',0],['o',[$.kw(O,['素身'],$.D([['up',2]])),$.kw(O,['羽片',3],$.D([['down',0]])),$.kw(O,['旋紋',2],$.D([['up',1],['down',0]]))]]]),$.D([['k','hold'],['n','嘴裡'],['name',1],['o',[O('沒有銜東西'),$.kw(O,['銜枝',0],$.D([['down',0]])),$.kw(O,['銜珠',2],$.D([['down',0]])),$.kw(O,['銜方印',4],$.D([['down',0]]))]]])]]]),$.D([['k','beast'],['n','水獸'],['parts',[$.D([['k','head'],['n','頭'],['name',1],['o',[O('蛇頭'),$.kw(O,['鱷頭'],$.D([['know',[0,2,'恆']],['swap',$.D([['3',2],['4',2],['5',4],['*',2]])]])),O('馬頭'),$.kw(O,['象頭'],$.D([['know',[2,'恆']],['swap',$.D([['*',0]])]])),$.kw(O,['獅頭'],$.D([['know',['恆','沙']],['swap',$.D([['*',2]])]]))]]]),$.D([['k','horn'],['n','角'],['name',1],['o',[$.kw(O,['沒有角'],$.D([['up',1]])),$.kw(O,['短角',0],$.D([['up',2],['down',0]])),$.kw(O,['瓶形角',2],$.D([['up',3],['down',1]])),$.kw(O,['鹿角',3],$.D([['down',1]]))]]]),$.D([['k','body'],['n','身'],['name',0],['o',[$.kw(O,['蜷成一環'],$.D([['up',1]])),$.kw(O,['彎成 S 形',2],$.D([['up',2],['down',0]])),$.kw(O,['長身起伏',3],$.D([['down',1]])),O('走獸的身',0)]]]),$.D([['k','skin'],['n','身紋'],['name',1],['o',[$.kw(O,['素身'],$.D([['up',1]])),$.kw(O,['菱紋',2],$.D([['up',2],['down',0]])),$.kw(O,['魚鱗',3],$.D([['down',1]]))]]]),$.D([['k','leg'],['n','足'],['name',1],['o',[$.kw(O,['沒有腳'],$.D([['up',1]])),$.kw(O,['兩隻腳',2],$.D([['up',2],['down',0]])),$.kw(O,['四隻腳',3],$.D([['down',1]]))]]]),$.D([['k','claw'],['n','爪'],['name',1],['o',[O('三爪'),$.kw(O,['四爪',4],$.D([['down',0]])),$.kw(O,['五爪',4],$.D([['down',0]]))]]]),$.D([['k','mane'],['n','鬃鬚'],['name',0],['o',[$.kw(O,['沒有鬚'],$.D([['up',1]])),$.kw(O,['長鬚',3],$.D([['up',2],['down',0]])),$.kw(O,['火焰鬃',4],$.D([['down',1]]))]]]),$.D([['k','wing'],['n','翼'],['name',1],['o',[O('沒有翼'),$.kw(O,['有翼',1],$.D([['down',0]]))]]]),$.D([['k','tail'],['n','尾'],['name',0],['o',[$.kw(O,['尖尾'],$.D([['up',2]])),$.kw(O,['魚尾',0],$.D([['down',0]])),$.kw(O,['火焰尾',4],$.D([['down',0]]))]]]),$.D([['k','hold'],['n','身旁'],['name',1],['o',[O('沒有東西'),$.kw(O,['一顆珠',3],$.D([['down',0]])),$.kw(O,['雲',3],$.D([['down',0]]))]]])]]]),$.D([['k','lion'],['n','獅'],['parts',[$.D([['k','head'],['n','臉'],['name',0],['o',[$.kw(O,['獅臉'],$.D([['know',['恆','沙']],['swap',$.D([['2',2],['4',2],['3',2],['*',1]])]])),O('狗臉'),O('虎臉'),$.kw(O,['人臉',0],$.D([['down',1]]))]]]),$.D([['k','mane'],['n','鬃'],['name',1],['o',[$.kw(O,['放射的鬃'],$.D([['up',1]])),$.kw(O,['螺髮',2],$.D([['down',3]])),$.kw(O,['火焰鬃',4],$.D([['down',0]])),O('沒有鬃')]]]),$.D([['k','pose'],['n','姿勢'],['name',0],['o',[O('走著'),$.kw(O,['蹲坐'],$.D([['down',null]]))]]]),$.D([['k','wing'],['n','翼'],['name',1],['o',[O('沒有翼'),$.kw(O,['有翼',1],$.D([['down',0]]))]]]),$.D([['k','tail'],['n','尾'],['name',0],['o',[$.kw(O,['穗尾'],$.D([['up',1]])),$.kw(O,['花尾',4],$.D([['down',0]])),$.kw(O,['蛇尾',1],$.D([['down',0]]))]]]),$.D([['k','foot'],['n','腳下'],['name',1],['o',[$.kw(O,['沒有東西'],$.D([['up',1]])),$.kw(O,['踩球',5],$.D([['down',0]])),$.kw(O,['帶幼獸',4],$.D([['down',0]])),$.kw(O,['蓮座',3],$.D([['down',0]]))]]]),$.D([['k','bell'],['n','頸上'],['name',0],['o',[$.kw(O,['沒有東西'],$.D([['up',1]])),$.kw(O,['鈴帶',5],$.D([['down',0]]))]]])]]]),$.D([['k','tree'],['n','樹'],['parts',[$.D([['k','trunk'],['n','幹'],['name',0],['o',[O('直幹'),$.kw(O,['盤幹',3],$.D([['down',0]])),$.kw(O,['一節一節的柱',1],$.D([['down',0]]))]]]),$.D([['k','bough'],['n','枝'],['name',1],['o',[$.kw(O,['三枝'],$.D([['up',1]])),$.kw(O,['五枝',1],$.D([['down',0]])),$.kw(O,['七枝平列',1],$.D([['down',1]])),$.kw(O,['垂枝',0],$.D([['down',0]]))]]]),$.D([['k','leaf'],['n','葉'],['name',0],['o',[$.kw(O,['圓葉'],$.D([['up',2]])),$.kw(O,['尖葉'],$.D([['down',0]])),$.kw(O,['捲草',3],$.D([['down',0]])),$.kw(O,['掌葉'],$.D([['know',[2,5,'恆','沙']],['swap',$.D([['3',1],['4',1],['*',0]])]]))]]]),$.D([['k','fruit'],['n','果'],['name',1],['o',[$.kw(O,['沒有果'],$.D([['up',1]])),$.kw(O,['圓果',0],$.D([['down',0]])),$.kw(O,['太陽',2],$.D([['down',1]])),$.kw(O,['成簇的花',4],$.D([['down',1]]))]]]),$.D([['k','top'],['n','樹頂'],['name',1],['o',[O('沒有東西'),$.kw(O,['一隻鳥',1],$.D([['down',0]])),$.kw(O,['太陽',1],$.D([['down',0]])),$.kw(O,['壽字',5],$.D([['down',0]]))]]]),$.D([['k','foot'],['n','樹下'],['name',0],['o',[O('露出根'),$.kw(O,['山',0],$.D([['down',0]])),$.kw(O,['水',1],$.D([['down',0]])),$.kw(O,['一對獸',1],$.D([['down',0]])),$.kw(O,['花盆',5],$.D([['down',0]]))]]])]]]),$.D([['k','fish'],['n','魚'],['parts',[$.D([['k','num'],['n','幾尾'],['name',1],['o',[O('一尾'),$.kw(O,['兩尾'],$.D([['down',0]])),$.kw(O,['三魚共頭',1],$.D([['down',0]]))]]]),$.D([['k','skin'],['n','身紋'],['name',0],['o',[$.kw(O,['素身'],$.D([['up',1]])),$.kw(O,['網格'],$.D([['up',2],['down',0]])),$.kw(O,['魚鱗',3],$.D([['down',1]]))]]]),$.D([['k','tail'],['n','尾'],['name',0],['o',[$.kw(O,['叉尾'],$.D([['up',2]])),$.kw(O,['扇尾',0],$.D([['down',0]])),$.kw(O,['長飄尾',5],$.D([['down',0]]))]]]),$.D([['k','barb'],['n','鬚'],['name',1],['o',[O('沒有鬚'),$.kw(O,['有鬚',1],$.D([['down',0]]))]]]),$.D([['k','head'],['n','頭'],['name',1],['o',[O('魚頭'),$.kw(O,['人臉'],$.D([['down',0]]))]]]),$.D([['k','with'],['n','旁邊'],['name',1],['o',[$.kw(O,['沒有東西'],$.D([['up',1]])),$.kw(O,['水波',2],$.D([['down',0]])),$.kw(O,['蓮花',3],$.D([['down',0]])),$.kw(O,['餘字',5],$.D([['down',0]]))]]])]]])];
PROTO=$.D([['sun',[[1,0,0,0,0,0],[0,1,2,0,0,0],[0,2,0,0,0,3],[4,0,0,0,0,0],[0,1,0,0,1,0],[2,0,0,0,0,2],[3,1,0,0,0,0]]],['bird',[[1,0,0,0,1,0,2,0],[0,1,0,1,0,0,0,0],[1,2,1,1,0,0,0,0],[2,0,1,0,3,0,0,0],[0,1,1,1,0,0,0,0],[0,0,0,0,4,0,0,1],[3,1,0,1,4,0,0,0]]],['beast',[[0,0,0,0,0,0,0,0,0,0],[2,1,3,0,2,0,0,0,0,0],[0,0,1,1,0,0,0,0,1,0],[1,0,1,0,1,0,0,0,1,0],[4,0,3,0,2,0,0,1,0,0],[0,1,1,0,0,0,0,0,1,0],[2,1,0,0,0,0,0,0,0,0]]],['lion',[null,null,null,[0,0,1,0,0,0,0],[0,0,0,1,0,0,0],null,null]],['tree',[[0,0,1,0,0,0],[0,0,1,0,1,1],[0,1,3,1,0,2],[0,3,0,0,0,0],[2,2,1,1,0,3],[0,1,0,0,0,2],[0,0,1,0,2,1]]],['fish',[[0,1,0,0,1,0],[0,0,0,0,0,0],[1,1,0,0,0,1],[1,0,1,0,0,0],[2,0,0,0,0,0],[0,1,0,0,0,1],[1,0,1,1,0,0]]]]);
PUN=[['fish','魚','餘','num',1,'有餘'],['fish','蓮','連','with',2,'年年相連'],['bird','雀','爵','hold',3,'爵位'],['lion','獅','師','foot',2,'太師少師'],['tree','桂','貴','fruit',3,'富貴']];
PUN2=[['fish','魚','富','num',1,'富足'],['bird','鳥','貴','hold',2,'尊貴'],['sun','日','王','in',2,'君王'],['beast','獸','雨','hold',2,'下雨'],['tree','樹','吉','fruit',1,'吉祥'],['lion','獅','王','bell',1,'君王']];
NOUN=$.D([['角','horn'],['翼','wing'],['足','leg'],['冠','crest'],['尾','tail'],['枝','bough'],['果','fruit'],['鬃','mane']]);
MYTH=$.D([['sun',[['in',1],['leg',1],['wing',1],['in',2]]],['bird',[['leg',1],['hold',1],['leg',2],['crest',2]]],['beast',[['wing',1],['hold',1],['horn',3],['leg',2]]],['lion',[['wing',1],['mane',2]]],['tree',[['top',2],['fruit',2],['top',1]]],['fish',[['barb',1],['num',1]]]]);
TALE=[['flood','who',3,'fish','head',1],['flood','b','鹿','beast','horn',3],['flood','b','荷','fish','with',2],['ash','cause',2,'beast','mane',2],['forge','cause',2,'bird','hold',2],['trek','cause',2,'beast','hold',2],['dark','who',3,'sun','in',2],['empty','cause',2,'beast','tail',1],['unite','who',3,'bird','hold',3],['fever','who',3,'bird','hold',1],['gate','who',3,'lion','pose',1],['gate','cause',2,'lion','pose',1],['lamp','who',3,'sun','base',3],['lamp','cause',2,'fish','with',1]];
};
MODS['marks']=($X,$)=>{'use strict';let hung,HERE_,MR,SR,PX,scr,DL,P_,rd,D,H,C,J,PK,SEED,P,n,Y,NQ,F,LOOK,TAIL,XS,h01,lag,rle,own,LG,LOSS,l,i,t,used,adj,e,r,hops,NEAR,POP,big,STEM,TL,LAND,cap,capn,REF,RI,ref,tot,PM,PL_,NAME,note,c,places,REC,T,MB,ML,ANC,band,put,late,mem,close,near_same,first,tribes,JOIN,FOUND,run,poly,rs,dense,ln,fit,TURN,cham,strokes,between,PIL_,spell,roots,SRC,letters,pack_w,save,_b,f,O,bad,al,s,v;
$X.exp('marks',{hung:[()=>hung,$v=>{hung=$v}],HERE_:[()=>HERE_,$v=>{HERE_=$v}],MR:[()=>MR,$v=>{MR=$v}],SR:[()=>SR,$v=>{SR=$v}],PX:[()=>PX,$v=>{PX=$v}],scr:[()=>scr,$v=>{scr=$v}],DL:[()=>DL,$v=>{DL=$v}],P_:[()=>P_,$v=>{P_=$v}],rd:[()=>rd,$v=>{rd=$v}],D:[()=>D,$v=>{D=$v}],H:[()=>H,$v=>{H=$v}],C:[()=>C,$v=>{C=$v}],J:[()=>J,$v=>{J=$v}],PK:[()=>PK,$v=>{PK=$v}],SEED:[()=>SEED,$v=>{SEED=$v}],P:[()=>P,$v=>{P=$v}],n:[()=>n,$v=>{n=$v}],Y:[()=>Y,$v=>{Y=$v}],NQ:[()=>NQ,$v=>{NQ=$v}],F:[()=>F,$v=>{F=$v}],LOOK:[()=>LOOK,$v=>{LOOK=$v}],TAIL:[()=>TAIL,$v=>{TAIL=$v}],XS:[()=>XS,$v=>{XS=$v}],h01:[()=>h01,$v=>{h01=$v}],lag:[()=>lag,$v=>{lag=$v}],rle:[()=>rle,$v=>{rle=$v}],own:[()=>own,$v=>{own=$v}],LG:[()=>LG,$v=>{LG=$v}],LOSS:[()=>LOSS,$v=>{LOSS=$v}],l:[()=>l,$v=>{l=$v}],i:[()=>i,$v=>{i=$v}],t:[()=>t,$v=>{t=$v}],used:[()=>used,$v=>{used=$v}],adj:[()=>adj,$v=>{adj=$v}],e:[()=>e,$v=>{e=$v}],r:[()=>r,$v=>{r=$v}],hops:[()=>hops,$v=>{hops=$v}],NEAR:[()=>NEAR,$v=>{NEAR=$v}],POP:[()=>POP,$v=>{POP=$v}],big:[()=>big,$v=>{big=$v}],STEM:[()=>STEM,$v=>{STEM=$v}],TL:[()=>TL,$v=>{TL=$v}],LAND:[()=>LAND,$v=>{LAND=$v}],cap:[()=>cap,$v=>{cap=$v}],capn:[()=>capn,$v=>{capn=$v}],REF:[()=>REF,$v=>{REF=$v}],RI:[()=>RI,$v=>{RI=$v}],ref:[()=>ref,$v=>{ref=$v}],tot:[()=>tot,$v=>{tot=$v}],PM:[()=>PM,$v=>{PM=$v}],PL_:[()=>PL_,$v=>{PL_=$v}],NAME:[()=>NAME,$v=>{NAME=$v}],note:[()=>note,$v=>{note=$v}],c:[()=>c,$v=>{c=$v}],places:[()=>places,$v=>{places=$v}],REC:[()=>REC,$v=>{REC=$v}],T:[()=>T,$v=>{T=$v}],MB:[()=>MB,$v=>{MB=$v}],ML:[()=>ML,$v=>{ML=$v}],ANC:[()=>ANC,$v=>{ANC=$v}],band:[()=>band,$v=>{band=$v}],put:[()=>put,$v=>{put=$v}],late:[()=>late,$v=>{late=$v}],mem:[()=>mem,$v=>{mem=$v}],close:[()=>close,$v=>{close=$v}],near_same:[()=>near_same,$v=>{near_same=$v}],first:[()=>first,$v=>{first=$v}],tribes:[()=>tribes,$v=>{tribes=$v}],JOIN:[()=>JOIN,$v=>{JOIN=$v}],FOUND:[()=>FOUND,$v=>{FOUND=$v}],run:[()=>run,$v=>{run=$v}],poly:[()=>poly,$v=>{poly=$v}],rs:[()=>rs,$v=>{rs=$v}],dense:[()=>dense,$v=>{dense=$v}],ln:[()=>ln,$v=>{ln=$v}],fit:[()=>fit,$v=>{fit=$v}],TURN:[()=>TURN,$v=>{TURN=$v}],cham:[()=>cham,$v=>{cham=$v}],strokes:[()=>strokes,$v=>{strokes=$v}],between:[()=>between,$v=>{between=$v}],PIL_:[()=>PIL_,$v=>{PIL_=$v}],spell:[()=>spell,$v=>{spell=$v}],roots:[()=>roots,$v=>{roots=$v}],SRC:[()=>SRC,$v=>{SRC=$v}],letters:[()=>letters,$v=>{letters=$v}],pack_w:[()=>pack_w,$v=>{pack_w=$v}],save:[()=>save,$v=>{save=$v}],_b:[()=>_b,$v=>{_b=$v}],f:[()=>f,$v=>{f=$v}],O:[()=>O,$v=>{O=$v}],bad:[()=>bad,$v=>{bad=$v}],al:[()=>al,$v=>{al=$v}],s:[()=>s,$v=>{s=$v}],v:[()=>v,$v=>{v=$v}]});



hung=$.sp.linear_sum_assignment;
HERE_=$X.dirname($X.abspath('/marks.py'));

MR=$X.imp('mark_rules_candidate');SR=$X.imp('script_rules_candidate');PX=$X.imp('pics');scr=$X.imp('scr');DL=$X.imp('dials_candidate');
DL.use('mark',MR);
DL.use('script',SR);
P_=$X.env.get('PAGE','../page/');
rd=((f)=>$X.jload($X.open($.add(P_,f),'r')));
{const $t1=$.u($.b_map(rd,['world.json','history.json','culture.json','han.json','packs.json']));D=$t1[0];H=$t1[1];C=$t1[2];J=$t1[3];PK=$t1[4];}
SEED=$.b_int($X.env.get('SEED','41'));
P=$.gk(D,'P');
n=$.b_len(P);
Y=$.gk(H,'Y');
NQ=$.b_len(Y);
F=$.gk(C,'F');
LOOK=PX.LOOK;
TAIL=PX.TAIL;
XS=scr.Scr(C,H,F);
h01=$.fn(function(...a){return $.h1000($.add([SEED],a));
},[],false);
lag=$.fn(function(mean,...a){return $.b_int($.mul((-$.log($.div($.add(h01(...$.it(a)),1),1001))),mean));
},['mean'],false);
rle=$.fn(function(a,q,w=2){let v,i;v=null;
for(let $t2=$.it($.b_range(0,$.b_len(a),w)),$t3=0;$t3<$t2.length;$t3++){i=$t2[$t3];if($.t($.le($.ix(a,i),q))){v=$.sl(a,(i+1),$.add(i,w),null);
}else {break;
}
}
return v;
},['a','q','w'],false);
own=(()=>{const $r=[];for(let $t4=0,$t5=n;$t4<$t5;$t4++){const c=$t4;$r.push((()=>{const $r=[];for(let $t6=0,$t7=NQ;$t6<$t7;$t6++){const q=$t6;let $t8;$r.push($.ix(($.t($t8=rle($.ix($.gk(H,'own'),c),q))?$t8:[0]),0));}return $r;})());}return $r;})();
LG=(()=>{const $r=[];for(let $t9=0,$t10=n;$t9<$t10;$t9++){const c=$t9;$r.push((()=>{const $r=[];for(let $t11=0,$t12=NQ;$t11<$t12;$t11++){const q=$t11;$r.push($.ix(rle($.ix($.gk(C,'L'),c),q),0));}return $r;})());}return $r;})();
LOSS=(()=>{const $r=[];for(let $t13=0,$t14=17;$t13<$t14;$t13++){const _=$t13;$r.push((()=>{const $r=[];for(let $t15=0,$t16=n;$t15<$t16;$t15++){const _=$t15;$r.push([]);}return $r;})());}return $r;})();
for(let $t17=$.it($.gk(H,'loss')),$t18=0;$t18<$t17.length;$t18++){l=$t17[$t18];for(let $t19=$.it($.b_range(0,$.b_len($.gk(l,'c')),3)),$t20=0;$t20<$t19.length;$t20++){i=$t19[$t20];for(let $t21=$.it($.gk(l,'t')),$t22=0;$t22<$t21.length;$t22++){t=$t21[$t22];$.m_append($.ix($.ix(LOSS,t),$.ix($.gk(l,'c'),i)),[$.ix($.gk(l,'c'),(i+1)),$.ix($.gk(l,'c'),(i+2))]);
}
}
}
used=$.fn(function(t,c,y){let $t26;return ($.t($t26=$.ge(y,$.ix($.ix($.gk(H,'U'),t),c)))?(!(()=>{for(let $t23=$.it($.ix($.ix(LOSS,t),c)),$t24=0;$t24<$t23.length;$t24++){const $t25=$.u($t23[$t24]);const a=$t25[0];const b=$t25[1];if(($.t($.le(a,y))&&$.t($.lt(y,b))))return true;}return false;})()):$t26);
},['t','c','y'],false);
adj=$.b_defaultdict($.b_dict);
for(let $t27=$.it($.gk(D,'C')),$t28=0;$t28<$t27.length;$t28++){e=$t27[$t28];if(($.t($.ix(e,0))&&$.t($.ix(e,1)))){{const $t29=1.0;$.set($.ix(adj,$.sub($.ix(e,0),1)),$.sub($.ix(e,1),1),$t29);$.set($.ix(adj,$.sub($.ix(e,1),1)),$.sub($.ix(e,0),1),$t29);}
}
}
for(let $t30=$.it($.gk(H,'road')),$t31=0;$t31<$t30.length;$t31++){r=$t30[$t31];$.m_setdefault($.ix(adj,$.ix(r,0)),$.ix(r,1),0.7);
$.m_setdefault($.ix(adj,$.ix(r,1)),$.ix(r,0),0.7);
}
hops=$.fn(function(c,k){let d,f,x,j;d=$.D([[c,0]]);
f=$.b_deque([c]);
while($.t(f)){x=$.m_popleft(f);
if($.t($.eq($.ix(d,x),k))){continue;
}
for(let $t32=$.it($.ix(adj,x)),$t33=0;$t33<$t32.length;$t33++){j=$t32[$t33];if(!$.in(j,d)){$.set(d,j,$.add($.ix(d,x),1));
$.m_append(f,j);
}
}
}
return d;
},['c','k'],false);
NEAR=(()=>{const $r=[];for(let $t34=0,$t35=n;$t34<$t35;$t34++){const c=$t34;$r.push(hops(c,5));}return $r;})();
POP=(()=>{const $r=[];for(let $t36=0,$t37=n;$t36<$t37;$t36++){const c=$t36;let $t38;$r.push(($.t($t38=$.gk($.ix(P,c),'p'))?$t38:60));}return $r;})();
big=((a,b)=>$.gt([$.ix(POP,a),$.neg(a)],[$.ix(POP,b),$.neg(b)]));
STEM=(()=>{const $r=[];for(let $t39=$.it(P),$t40=0;$t40<$t39.length;$t40++){const p=$t39[$t40];$r.push($.ix($.gk(p,'n'),0));}return $r;})();
TL=(()=>{const $r=[];for(let $t41=$.it(P),$t42=0;$t42<$t41.length;$t42++){const p=$t41[$t42];$r.push($.sl($.gk(p,'n'),1,null,null));}return $r;})();
LAND=(()=>{const $r=[];for(let $t43=$.it(TL),$t44=0;$t44<$t43.length;$t44++){const c=$t44;const t=$t43[$t44];let $t45;let $t46;$r.push(($.t($t45=($.t($t46=$.m_get(TAIL,t))?t:$t46))?$t45:($.t($.lt(h01('ld',c),$.mul($.gk($.ix(P,c),'h'),700)))?'山':$.ix('川丘原澤',$.mod(h01('le',c),4)))));}return $r;})();
$.m_setdefault(TAIL,'山','山');
cap=(()=>{const $r=$.D();for(let $t47=$.it($.m_items($.gk(H,'pol'))),$t48=0;$t48<$t47.length;$t48++){const $t49=$.u($t47[$t48]);const k=$t49[0];const v=$t49[1];$r.set($.b_int(k),$.sub($.gk(v,'cap'),1));}return $r;})();
capn=(()=>{const $r=$.D();for(let $t50=$.it((()=>{const $r=[];for(let $t52=$.it($.m_items($.gk(H,'pol'))),$t53=0;$t53<$t52.length;$t53++){const $t54=$.u($t52[$t53]);const k=$t54[0];const v=$t54[1];$r.push([$.b_int(k),v]);}return $r;})()),$t51=0;$t51<$t50.length;$t51++){const $t55=$.u($t50[$t51]);const k=$t55[0];const v=$t55[1];$r.set(k,$.ix($.ix($.gk(v,'n'),0),1));}return $r;})();
REF=[];
RI=$.D([]);
ref=$.fn(function(d){let k;k=$.dumps(d,true);
if(!$.in(k,RI)){$.set(RI,k,$.b_len(REF));
$.m_append(REF,d);
}
return $.ix(RI,k);
},['d'],false);
tot=$.b_Counter();
PM=$.mul([null],n);
PL_=(()=>{const $r=[];for(let $t56=0,$t57=n;$t56<$t57;$t56++){const _=$t56;$r.push([]);}return $r;})();
NAME=$.mul([null],n);
note=$.fn(function(L,e){const x=$.tk();$.m_append(L,$.dm(e,$.dm(x)));
{const $t58=tot,$t59=$.gk(e,'cause');$.set($t58,$t59,$.iadd($.ix($t58,$t59),1));}
},['L','e'],true);
for(let $t60=0,$t61=n;$t60<$t61;$t60++){c=$t60;{const $t62=$.u(MR.fresh([$.ix($.ix(LOOK,$.ix(STEM,c)),0)],$.ix(Y,0),$.ix(STEM,c)));$.set(PM,c,$t62[0]);e=$t62[1];}
$.set(NAME,c,$.ix(STEM,c));
$.kw(note,[$.ix(PL_,c),e],$.D([['name',$.ix(NAME,c)],['q',0]]));
}
places=$.fn(function(y,q){let B,sig,c,s,L,k,ok,w,X,near,j,e;let $t69,$t70;B=(()=>{const $r=[];for(let $t63=0,$t64=n;$t63<$t64;$t63++){const c=$t63;$r.push(MR.reach(used(1,c,y),used(3,c,y)));}return $r;})();
sig=(()=>{const $r=[];for(let $t65=0,$t66=n;$t65<$t66;$t65++){const c=$t65;$r.push($.b_tuple($.gk($.ix(PM,c),'pics')));}return $r;})();
for(let $t67=0,$t68=n;$t67<$t68;$t67++){c=$t67;s=$.ix(PM,c);
if($.t($.gk(s,'done'))){L=$.ix(PL_,c);
if($.t($.ne($.ix(NAME,c),$.gk($.ix(P,c),'n')))){k=($.in($.ix(TL,c),PX.BUILT)?'town':'record');
ok=((k==='town')?($.t($t70=$.ix($.ix(own,c),q))?$t70:($.t($t69=used(6,c,y))?$t69:used(5,c,y))):true);
w=$.m_setdefault(REC,c,null);
if(!$.t(ok)){$.set(REC,c,null);
}else if((w==null)){$.set(REC,c,y);
}else if($.t($.ge($.sub(y,w),$.add(90,lag(DL.v('mrk.RECORD'),'rec',c))))){$.set(NAME,c,$.gk($.ix(P,c),'n'));
$.kw(note,[L,$.D([['year',y],['pics',$.b_list($.gk(s,'pics'))],['cause',k],['ref',((k==='town')?$.D([['realm',$.ix($.ix(own,c),q)],['unit',XS.unit(c,$.ix($.ix($.gk(H,'U'),2),c))]]):$.D([['unit',XS.unit(c,$.ix($.ix($.gk(H,'U'),2),c))]]))],['since',w]])],$.D([['name',$.ix(NAME,c)],['q',q]]));
}


}
continue;
}
X=[];
if(($.t($.ix($.ix(own,c),q))&&!$.t(used(2,c,y))&&$.t(used(2,$.ix(cap,$.ix($.ix(own,c),q)),y)))){if($.t($.ne($.ix(NAME,c),$.gk($.ix(P,c),'n')))){w=$.m_setdefault(REC,c,y);
if($.t($.ge($.sub(y,w),$.add(90,lag(DL.v('mrk.RECORD'),'rec',c))))){$.set(NAME,c,$.gk($.ix(P,c),'n'));
$.kw(note,[$.ix(PL_,c),$.D([['year',y],['pics',$.b_list($.gk(s,'pics'))],['cause','town'],['ref',$.D([['realm',$.ix($.ix(own,c),q)]])],['since',w]])],$.D([['name',$.ix(NAME,c)],['q',q]]));
}
}
continue;
}
if(($.t($.eq($.ix(NAME,c),$.gk($.ix(P,c),'n')))&&!$.t(used(2,c,y))&&($.gk($.ix($.ix(PL_,c),(-1)),'cause')==='town'))){continue;
}
if($.t(used(2,c,y))){$.m_append(X,$.D([['pics',$.gk(s,'pics')],['cause','sign'],['ref',$.D([['unit',XS.unit(c,$.ix($.ix($.gk(H,'U'),2),c))],['fam',XS.fam(c,$.ix($.ix($.gk(H,'U'),2),c))]])]]));
}else {near=(()=>{const $r=[];for(let $t71=$.it($.m_items($.ix(NEAR,c))),$t72=0;$t72<$t71.length;$t72++){const $t73=$.u($t71[$t72]);const j=$t73[0];const d=$t73[1];if(($.t($.lt(0,d))&&$.t($.le(d,$.ix(B,c))))){$r.push(j);}}return $r;})();
j=(()=>{for(let $t74=$.it(near),$t75=0;$t75<$t74.length;$t75++){const j=$t74[$t75];if(($.t($.eq($.ix(STEM,j),$.ix(STEM,c)))&&$.t($.eq($.ix(NAME,j),$.ix(NAME,c)))&&$.t(big(j,c)))){return j;}}return null;})();
if(((j!=null)&&($.b_len($.ix(NAME,c))===1))){$.m_append(X,$.D([['pics',MR.add($.gk(s,'pics'),[$.ix(TAIL,$.ix(LAND,c))])],['cause','same'],['ref',$.dm($.dm($.D([['land',$.ix(LAND,c)]]),$.D([['with',j]])))],['more',lag(DL.v('mrk.CLASH'),'sm',c)]]));
}
j=(()=>{for(let $t76=$.it(near),$t77=0;$t77<$t76.length;$t77++){const j=$t76[$t77];if(($.t($.ne($.ix(STEM,j),$.ix(STEM,c)))&&$.t($.eq($.ix(sig,j),$.ix(sig,c)))&&$.t(big(j,c)))){return j;}}return null;})();
if(((j!=null)&&($.b_len($.ix(LOOK,$.ix(STEM,c)))>1))){$.m_append(X,$.D([['pics',MR.add($.gk(s,'pics'),$.ix($.ix(LOOK,$.ix(STEM,c)),1))],['cause','clash'],['ref',$.D([['with',j]])],['more',lag(DL.v('mrk.CLASH'),'cl',c)]]));
}
}
{const $t78=$.u(MR.step(s,y,X));$.set(PM,c,$t78[0]);e=$t78[1];}
if($.t(e)){if(($.gk(e,'cause')==='same')){$.set(NAME,c,$.add($.ix(STEM,c),$.ix(LAND,c)));
}
$.kw(note,[$.ix(PL_,c),e],$.D([['name',$.ix(NAME,c)],['q',q]]));
}
}
},['y','q'],false);
REC=$.D([]);
T=[];
MB=$.mul([(-1)],n);
ML=(()=>{const $r=[];for(let $t79=0,$t80=n;$t79<$t80;$t79++){const _=$t79;$r.push([]);}return $r;})();
ANC=$.mul([(-1)],n);
band=$.fn(function(k,core,y,q,pics=null,cause='own',rf=null,pa=(-1)){let s,e,t;let $t81;{const $t82=$.u(MR.fresh(($.t($t81=pics)?$t81:[$.ix($.ix(LOOK,k),0)]),y,k));s=$t82[0];e=$t82[1];}
t=$.D([['k',k],['c',core],['y',y],['q',q],['pa',pa],['end',null],['st',s],['log',[]],['id',$.b_len(T)],['w',$.D([])],['f',$.ix(F,core)]]);
if((cause!=='own')){e=$.D([['year',y],['pics',$.b_list($.gk(s,'pics'))],['cause',cause],['ref',rf],['since',y]]);
}
$.kw(note,[$.gk(t,'log'),e],$.D([['q',q]]));
$.m_append(T,t);
return t;
},['k','core','y','q','pics','cause','rf','pa'],false);
put=$.fn(function(c,i,q){if($.t($.eq($.ix(MB,c),i))){return null;
}
$.set(MB,c,i);
if($.t($.ge(i,0))){$.set(ANC,c,i);
}
if(($.t($.ix(ML,c))&&$.t($.eq($.ix($.ix($.ix(ML,c),(-1)),0),q)))){$.set($.ix($.ix(ML,c),(-1)),1,i);
}else {$.m_append($.ix(ML,c),[q,i]);
}
},['c','i','q'],false);
late=$.fn(function(c,y){let $t83,$t84,$t85;return ($.t($t85=used(6,c,y))?$t85:($.t($t84=used(9,c,y))?$t84:($.t($t83=used(2,c,y))?$.gt(y,1000):$t83)));
},['c','y'],false);
mem=$.fn(function(){let m,c;m=$.b_defaultdict($.b_list);
for(let $t86=0,$t87=n;$t86<$t87;$t86++){c=$t86;if($.t($.ge($.ix(MB,c),0))){$.m_append($.ix(m,$.ix(MB,c)),c);
}
}
return m;
},[],false);
close=$.fn(function(t,y,q,why,rf=null){$.set(t,'end',[y,q,why,rf]);
},['t','y','q','why','rf'],false);
near_same=$.fn(function(k,c,d=4,skip=(-1)){return (()=>{for(let $t88=$.it(T),$t89=0;$t89<$t88.length;$t89++){const t=$t88[$t89];if((($.gk(t,'end')==null)&&$.t($.eq($.gk(t,'k'),k))&&$.t($.ne($.gk(t,'id'),skip))&&$.in($.gk(t,'c'),$.ix(NEAR,c))&&$.t($.le($.ix($.ix(NEAR,c),$.gk(t,'c')),d))))return true;}return false;})();
},['k','c','d','skip'],false);
first=$.fn(function(){let force,k,q,core,c,TT,heapq,best,h,d,r,i,j,w;force=$.D([]);
for(let $t90=$.it($.b_sorted(cap,null,false)),$t91=0;$t91<$t90.length;$t91++){k=$t90[$t91];q=(()=>{for(let $t92=0,$t93=NQ;$t92<$t93;$t92++){const q=$t92;if((()=>{for(let $t94=0,$t95=n;$t94<$t95;$t94++){const c=$t94;if($.t($.eq($.ix($.ix(own,c),q),k)))return true;}return false;})()){return q;}}return $.stop();})();
if((!$.in($.ix(cap,k),force)&&$.t($.lt($.ix(Y,q),900))&&$.in($.ix($.ix(capn,k),0),LOOK)&&$.t($.eq($.ix($.ix(own,$.ix(cap,k)),$.sub(q,1)),0)))){$.set(force,$.ix(cap,k),$.ix($.ix(capn,k),0));
}
}
core=$.b_list(force);
for(let $t96=$.it($.b_sorted($.b_range(n),((c)=>$.mul($.neg($.pow($.ix(POP,c),0.5)),$.add(300,h01('co',c)))),false)),$t97=0;$t97<$t96.length;$t97++){c=$t96[$t97];if((()=>{for(let $t98=$.it(core),$t99=0;$t99<$t98.length;$t99++){const j=$t98[$t99];if($.t($.le($.m_get($.ix(NEAR,c),j,9),1)))return true;}return false;})()){continue;
}
if((()=>{for(let $t100=$.it(core),$t101=0;$t101<$t100.length;$t101++){const j=$t100[$t101];if(($.t($.eq($.m_get(force,j,$.ix(STEM,j)),$.ix(STEM,c)))&&$.t($.le($.m_get($.ix(NEAR,c),j,9),5))))return true;}return false;})()){continue;
}
$.m_append(core,c);
}
core=($.t($.gt($.b_len(core),$.div(n,DL.v('mrk.SIZE'))))?$.sl(core,null,$.b_int($.div(n,DL.v('mrk.SIZE'))),null):core);
TT=(()=>{const $r=[];for(let $t102=$.it(core),$t103=0;$t103<$t102.length;$t103++){const c=$t102[$t103];$r.push(band($.m_get(force,c,$.ix(STEM,c)),c,$.ix(Y,0),0));}return $r;})();

best=$.D([]);
h=(()=>{const $r=[];for(let $t104=$.it(core),$t105=0;$t105<$t104.length;$t105++){const i=$t105;const c=$t104[$t105];$r.push([0,h01('b',c),c,i]);}return $r;})();
$.heapq.heapify(h);
while($.t(h)){{const $t106=$.u($.heapq.heappop(h));d=$t106[0];r=$t106[1];c=$t106[2];i=$t106[3];}
if($.in(c,best)){continue;
}
$.set(best,c,i);
for(let $t107=$.it($.m_items($.ix(adj,c))),$t108=0;$t108<$t107.length;$t108++){const $t109=$.u($t107[$t108]);j=$t109[0];w=$t109[1];if((!$.in(j,best)&&$.t($.eq($.ix(F,j),$.ix(F,$.ix(core,i)))))){$.heapq.heappush(h,[$.add($.add(d,$.div(1,w)),$.div(h01('e',c,j),900)),h01('b2',j),j,i]);
}
}
}
for(let $t110=0,$t111=n;$t110<$t111;$t110++){c=$t110;if(!$.in(c,best)){$.set(best,c,$.gk(band($.ix(STEM,c),c,$.ix(Y,0),0),'id'));
}
put(c,$.ix(best,c),0);
}
return force;
},[],false);
tribes=$.fn(function(y,q,dt){let m,t,L,lost,o,c,born,z,j,a,i,live,W,odd,go,far,comp,st,x,k,pair,seen,b,A,B,br,pa_,pb,share,pic,e,at,R,X;let $t120,$t123,$t188;m=mem();
for(let $t112=$.it(T),$t113=0;$t113<$t112.length;$t113++){t=$t112[$t113];if($.t($.gk(t,'end'))){continue;
}
L=$.m_get(m,$.gk(t,'id'),[]);
lost=(()=>{const $r=[];for(let $t114=$.it(L),$t115=0;$t115<$t114.length;$t115++){const c=$t114[$t115];if($.t($.ix($.ix(own,c),q))){$r.push(c);}}return $r;})();
if(!$.t(lost)){continue;
}
o=$.ix($.ix(own,$.gk(t,'c')),q);
for(let $t116=$.it(lost),$t117=0;$t117<$t116.length;$t117++){c=$t116[$t117];put(c,(-1),q);
}
L=(()=>{const $r=[];for(let $t118=$.it(L),$t119=0;$t119<$t118.length;$t119++){const c=$t118[$t119];if(!$.t($.ix($.ix(own,c),q))){$r.push(c);}}return $r;})();
if($.t(o)){born=($.t($t120=$.eq($.ix(cap,o),$.gk(t,'c')))?!$.in(o,FOUND):$t120);
if($.t(born)){$.set(FOUND,o,$.gk(t,'id'));
}
if(($.t(born)||!$.t(L))){close(t,y,q,($.t(born)?'found':'absorb'),ref($.D([['realm',o]])));
}
}
if(($.t(L)&&!$.t($.ix($.ix(own,$.gk(t,'c')),q)))){continue;
}
if($.t(L)){c=$.b_maxk(L,((c)=>$.ix(POP,c)));
if($.t($.gk(t,'end'))){z=band((!$.t($.kw(near_same,[$.gk(t,'k'),c],$.D([['skip',$.gk(t,'id')]])))?$.gk(t,'k'):$.ix(STEM,c)),c,y,q,$.sl(MR.add($.sl($.gk($.gk(t,'st'),'pics'),null,1,null),[$.ix($.ix(LOOK,$.ix(STEM,c)),0),...$.it($.sl($.ix(LOOK,$.gk(t,'k')),1,null,null))]),null,2,null),'split',$.D([['from',$.gk(t,'id')]]),$.gk(t,'id'));
for(let $t121=$.it(L),$t122=0;$t122<$t121.length;$t122++){j=$t121[$t122];put(j,$.gk(z,'id'),q);
}
}else {$.set(t,'c',c);
$.m_append($.m_setdefault(t,'mv',[]),[q,c]);
}
}else if(!$.t($.gk(t,'end'))){close(t,y,q,'absorb',ref($.D([['realm',($.t($t123=$.ix($.ix(own,$.gk(t,'c')),q))?$t123:o)]])));
}

}
for(let $t124=$.it(T),$t125=0;$t125<$t124.length;$t125++){t=$t124[$t125];if((($.gk(t,'end')==null)&&$.t(late($.gk(t,'c'),y)))){for(let $t126=$.it($.m_get(m,$.gk(t,'id'),[])),$t127=0;$t127<$t126.length;$t127++){c=$t126[$t127];put(c,(-1),q);
}
close(t,y,q,'settle');
}
}
for(let $t128=0,$t129=n;$t128<$t129;$t128++){c=$t128;if(($.t($.ix($.ix(own,c),q))||$.t($.ge($.ix(MB,c),0))||$.t(late(c,y)))){continue;
}
a=$.ix(ANC,c);
i=(($.t($.ge(a,0))&&($.gk($.ix(T,a),'end')==null))?a:(()=>{for(let $t130=$.it($.b_sorted($.ix(adj,c),((j)=>$.neg($.ix(POP,j))),false)),$t131=0;$t131<$t130.length;$t131++){const j=$t130[$t131];if(($.t($.ge($.ix(MB,j),0))&&$.t($.eq($.ix($.ix(LG,j),q),$.ix($.ix(LG,c),q))))){return $.ix(MB,j);}}return (-1);})());
if($.t($.lt(i,0))){i=$.gk($.kw(band,[$.ix(STEM,c),c,y,q],$.D([['pa',a]])),'id');
}
put(c,i,q);
}
m=mem();
live=(()=>{const $r=[];for(let $t132=$.it(T),$t133=0;$t133<$t132.length;$t133++){const t=$t132[$t133];if(($.gk(t,'end')==null)){$r.push(t);}}return $r;})();
for(let $t134=$.it(live),$t135=0;$t135<$t134.length;$t135++){t=$t134[$t135];if(!$.t($.m_get(m,$.gk(t,'id')))){close(t,y,q,'gone');
}
}
live=(()=>{const $r=[];for(let $t136=$.it(live),$t137=0;$t137<$t136.length;$t137++){const t=$t136[$t137];if(($.gk(t,'end')==null)){$r.push(t);}}return $r;})();
for(let $t138=$.it($.sl(live,null,null,null)),$t139=0;$t139<$t138.length;$t139++){t=$t138[$t139];L=$.ix(m,$.gk(t,'id'));
W=$.gk(t,'w');
odd=(()=>{const $r=[];for(let $t140=$.it(L),$t141=0;$t141<$t140.length;$t141++){const c=$t140[$t141];if($.t($.ne($.ix($.ix(LG,c),q),$.ix($.ix(LG,$.gk(t,'c')),q)))){$r.push(c);}}return $r;})();
go=null;
if($.t(odd)){$.m_setdefault(W,'odd',y);
if($.t($.ge($.sub(y,$.gk(W,'odd')),$.add(90,lag(DL.v('mrk.ODD'),'odd',$.gk(t,'id'),$.b_len(L)))))){go=odd;
}
}else {$.m_pop(W,'odd',null);
}
if((!$.t(go)&&$.t($.ge($.b_len(L),$.gk(MR.P,'BAND'))))){$.m_setdefault(W,'fat',y);
if($.t($.ge($.sub(y,$.gk(W,'fat')),$.add(90,lag(DL.v('mrk.FAT'),'fat',$.gk(t,'id'),$.b_len(L)))))){far=$.b_maxk(L,((c)=>[$.m_get($.ix(NEAR,$.gk(t,'c')),c,9),$.ix(POP,c)]));
go=(()=>{const $r=[];for(let $t142=$.it(L),$t143=0;$t143<$t142.length;$t143++){const c=$t142[$t143];if(($.t($.ne(c,$.gk(t,'c')))&&$.t($.lt($.m_get($.ix(NEAR,far),c,9),$.m_get($.ix(NEAR,$.gk(t,'c')),c,9))))){$r.push(c);}}return $r;})();
}
}else if($.t($.lt($.b_len(L),$.gk(MR.P,'BAND')))){$.m_pop(W,'fat',null);
}

if(($.t(go)&&($.b_len(go)<$.b_len(L)))){c=$.b_maxk(go,((c)=>$.ix(POP,c)));
comp=$.b_set([c]);
st=[c];
while($.t(st)){x=$.m_pop(st);
for(let $t144=$.it($.ix(adj,x)),$t145=0;$t145<$t144.length;$t145++){j=$t144[$t145];if(($.in(j,go)&&!$.in(j,comp))){$.m_add(comp,j);
$.m_append(st,j);
}
}
}
k=(()=>{for(let $t146=$.it($.b_sorted(comp,((x)=>$.neg($.ix(POP,x))),false)),$t147=0;$t147<$t146.length;$t147++){const x=$t146[$t147];if(!$.t(near_same($.ix(STEM,x),x))){return $.ix(STEM,x);}}return $.ix(STEM,c);})();
c=(()=>{for(let $t148=$.it($.b_sorted(comp,((x)=>$.neg($.ix(POP,x))),false)),$t149=0;$t149<$t148.length;$t149++){const x=$t148[$t149];if($.t($.eq($.ix(STEM,x),k))){return x;}}return $.stop();})();
z=band(k,c,y,q,$.sl(MR.add($.sl($.gk($.gk(t,'st'),'pics'),null,1,null),[...$.it($.ix(LOOK,k))]),null,2,null),'split',$.D([['from',$.gk(t,'id')]]),$.gk(t,'id'));
for(let $t150=$.it(comp),$t151=0;$t151<$t150.length;$t151++){j=$t150[$t151];put(j,$.gk(z,'id'),q);
}
$.set(t,'w',$.D([]));
m=mem();
$.m_append(live,z);
}
}
pair=$.b_Counter();
for(let $t152=0,$t153=n;$t152<$t153;$t152++){c=$t152;for(let $t154=$.it($.ix(adj,c)),$t155=0;$t155<$t154.length;$t155++){j=$t154[$t155];if(($.t($.lt(c,j))&&$.t($.ge($.ix(MB,c),0))&&$.t($.ge($.ix(MB,j),0))&&$.t($.ne($.ix(MB,c),$.ix(MB,j))))){{const $t156=pair,$t157=$.b_tuple($.b_sorted([$.ix(MB,c),$.ix(MB,j)],null,false));$.set($t156,$t157,$.iadd($.ix($t156,$t157),1));}
}
}
}
seen=$.b_set();
for(let $t158=$.it($.b_sorted($.m_items(pair),null,false)),$t159=0;$t159<$t158.length;$t159++){const $t160=$.u($t158[$t159]);const $t161=$.u($t160[0]);a=$t161[0];b=$t161[1];k=$t160[1];{const $t162=$.ix(T,a),$t163=$.ix(T,b);A=$t162;B=$t163;}
if(($.t($.gk(A,'end'))||$.t($.gk(B,'end'))||$.in(a,seen)||$.in(b,seen)||$.t($.ne($.ix($.ix(LG,$.gk(A,'c')),q),$.ix($.ix(LG,$.gk(B,'c')),q)))||$.t($.lt(k,2))||$.t($.gt(($.b_len($.ix(m,a))+$.b_len($.ix(m,b))),$.sub($.gk(MR.P,'BAND'),1))))){$.m_pop(JOIN,[a,b],null);
continue;
}
$.m_setdefault(JOIN,[a,b],y);
br=used(1,$.gk(A,'c'),y);
if($.t($.lt($.sub(y,$.ixt(JOIN,[a,b])),$.add(90,lag(($.t(br)?DL.v('mrk.JOINB'):DL.v('mrk.JOIN')),'jn',a,b))))){continue;
}
{const $t164=$.b_sum((()=>{const $r=[];for(let $t166=$.it($.ix(m,a)),$t167=0;$t167<$t166.length;$t167++){const c=$t166[$t167];$r.push($.ix(POP,c));}return $r;})()),$t165=$.b_sum((()=>{const $r=[];for(let $t168=$.it($.ix(m,b)),$t169=0;$t169<$t168.length;$t169++){const c=$t168[$t169];$r.push($.ix(POP,c));}return $r;})());pa_=$t164;pb=$t165;}
if($.t($.lt(pa_,pb))){{const $t170=B,$t171=A,$t172=pb,$t173=pa_;A=$t170;B=$t171;pa_=$t172;pb=$t173;}
}
share=$.fd($.mul(1000,pb),pa_);
pic=MR.merge($.gk($.gk(A,'st'),'pics'),$.gk($.gk(B,'st'),'pics'),share);
seen=$.ior(seen,$.b_set([a,b]));
if($.t($.ne(pic,$.gk($.gk(A,'st'),'pics')))){{const $t174=$.u(MR.step($.gk(A,'st'),y,[$.D([['pics',pic],['cause','ally'],['ref',$.D([['with',$.gk(B,'id')]])]])]));$.set(A,'st',$t174[0]);e=$t174[1];}
if($.t(e)){$.kw(note,[$.gk(A,'log'),e],$.D([['q',q]]));
}
}else {{const $t175=tot,$t176='ally0';$.set($t175,$t176,$.iadd($.ix($t175,$t176),1));}
}
for(let $t177=$.it($.ix(m,$.gk(B,'id'))),$t178=0;$t178<$t177.length;$t178++){c=$t177[$t178];put(c,$.gk(A,'id'),q);
}
close(B,y,q,'ally',ref($.D([['tribe',$.gk(A,'id')]])));
}
live=(()=>{const $r=[];for(let $t179=$.it(T),$t180=0;$t180<$t179.length;$t180++){const t=$t179[$t180];if(($.gk(t,'end')==null)){$r.push(t);}}return $r;})();
at=(()=>{const $r=$.D();for(let $t181=$.it(live),$t182=0;$t182<$t181.length;$t182++){const t=$t181[$t182];$r.set($.gk(t,'c'),t);}return $r;})();
for(let $t183=$.it(live),$t184=0;$t184<$t183.length;$t184++){t=$t183[$t184];if($.t($.gk($.gk(t,'st'),'done'))){continue;
}
c=$.gk(t,'c');
R=$.add(MR.reach(used(1,c,y),used(3,c,y)),1);
if($.t(used(2,c,y))){X=[$.D([['pics',$.gk($.gk(t,'st'),'pics')],['cause','sign'],['ref',$.D([['unit',XS.unit(c,$.ix($.ix($.gk(H,'U'),2),c))],['fam',XS.fam(c,$.ix($.ix($.gk(H,'U'),2),c))]])]])];
}else {j=(()=>{for(let $t185=$.it($.m_items($.ix(NEAR,c))),$t186=0;$t186<$t185.length;$t186++){const $t187=$.u($t185[$t186]);const j=$t187[0];const d=$t187[1];if((($.t($.lt(0,d))&&$.t($.le(d,$.min2(5,R))))&&$.in(j,at)&&$.t($.eq($.gk($.gk($.ix(at,j),'st'),'pics'),$.gk($.gk(t,'st'),'pics')))&&$.t(big(j,c)))){return $.ix(at,j);}}return null;})();
X=($.t(j)?[$.D([['pics',MR.add($.gk($.gk(t,'st'),'pics'),($.t($t188=$.sl($.ix(LOOK,$.gk(t,'k')),1,null,null))?$t188:[$.ix($.ix(LOOK,$.ix(STEM,c)),0)]))],['cause','clash'],['ref',$.D([['with',$.gk(j,'id')]])],['more',lag(300,'tc',$.gk(t,'id'))]])]:[]);
}
{const $t189=$.u(MR.step($.gk(t,'st'),y,X));$.set(t,'st',$t189[0]);e=$t189[1];}
if($.t(e)){$.kw(note,[$.gk(t,'log'),e],$.D([['q',q]]));
}
}
},['y','q','dt'],false);
JOIN=$.D([]);
FOUND=$.D([]);
run=$.fn(function(){let force,q,y1,y0,k,i,y;force=first();
for(let $t190=0,$t191=NQ;$t190<$t191;$t190++){q=$t190;y1=$.ix(Y,q);
y0=((q!==0)?$.ix(Y,(q-1)):y1);
k=Math.max(1,Math.ceil($.div($.sub(y1,y0),30)));
for(let $t192=1,$t193=$.add(k,1);$t192<$t193;$t192++){i=$t192;y=$.add(y0,$.fd($.mul($.sub(y1,y0),i),k));
tribes(y,q,0);
places(y,q);
}
}
return force;
},[],false);
poly=$.fn(function(prims){let o,k,w,v,p,a,cl,m,i,A,B,C_,D_,t;o=[];
for(let $t194=$.it(prims),$t195=0;$t195<$t194.length;$t195++){const $t196=$.u($t194[$t195]);k=$t196[0];w=$t196[1];v=$t196.slice(2);p=(()=>{const $r=[];for(let $t197=$.it($.b_range(0,($.b_len(v)-1),2)),$t198=0;$t198<$t197.length;$t198++){const i=$t197[$t198];$r.push($.b_tuple($.sl(v,i,(i+2),null)));}return $r;})();
if((k==='o')){a=(()=>{const $r=[];for(let $t199=0,$t200=13;$t199<$t200;$t199++){const t=$t199;$r.push([$.add($.ix(v,0),$.mul($.ix(v,2),Math.cos($.div($.mul(t,Math.PI),6)))),$.add($.ix(v,1),$.mul($.ix(v,3),Math.sin($.div($.mul(t,Math.PI),6))))]);}return $r;})();
}else if((k==='d')){a=(()=>{const $r=[];for(let $t201=0,$t202=7;$t201<$t202;$t201++){const t=$t201;$r.push([$.add($.ix(v,0),$.mul($.mul($.ix(v,2),0.6),Math.cos($.div($.mul(t,Math.PI),3)))),$.add($.ix(v,1),$.mul($.mul($.ix(v,2),0.6),Math.sin($.div($.mul(t,Math.PI),3))))]);}return $r;})();
}else if($.in(k,'lLp')){a=$.add(p,($.in(k,'Lp')?$.sl(p,null,1,null):[]));
}else {cl=$.in(k,'Sf');
m=$.b_len(p);
a=[];
for(let $t203=0,$t204=($.t(cl)?m:(m-1));$t203<$t204;$t203++){i=$t203;{const $t207=$.u((()=>{const $r=[];for(let $t205=$.it([(-1),0,1,2]),$t206=0;$t206<$t205.length;$t206++){const j=$t205[$t206];$r.push(($.t(cl)?$.ix(p,$.mod($.add(i,j),m)):$.ix(p,$.min2((m-1),$.max2(0,$.add(i,j))))));}return $r;})());A=$t207[0];B=$t207[1];C_=$t207[2];D_=$t207[3];}
for(let $t208=0,$t209=4;$t208<$t209;$t208++){t=$t208;t=(t/4);
$.m_append(a,$.b_tuple((()=>{const $r=[];for(let $t210=$.it([0,1]),$t211=0;$t211<$t210.length;$t211++){const z=$t210[$t211];$r.push($.mul(0.5,$.add($.add($.add($.mul(2,$.ix(B,z)),$.mul($.sub($.ix(C_,z),$.ix(A,z)),t)),$.mul($.mul($.sub($.add($.sub($.mul(2,$.ix(A,z)),$.mul(5,$.ix(B,z))),$.mul(4,$.ix(C_,z))),$.ix(D_,z)),t),t)),$.mul($.add($.sub($.sub($.mul(3,$.ix(B,z)),$.ix(A,z)),$.mul(3,$.ix(C_,z))),$.ix(D_,z)),Math.pow(t,3)))));}return $r;})()));
}
}
$.m_append(a,($.t(cl)?$.ix(p,0):$.ix(p,(-1))));
}


$.m_append(o,a);
}
return o;
},['prims'],false);
rs=$.fn(function(a,k=14){let d,t;a=$.np.array(a,$.b_float);
d=$.np.r_(0,$.np.cumsum($.np.hypot(...$.it($.np.diff(a,undefined,0).T))));
t=$.np.linspace(0,$.ix(d,(-1)),k);
return $.np.c_($.np.interp(t,d,$.nd(a,[$.S(null,null,null),0])),$.np.interp(t,d,$.nd(a,[$.S(null,null,null),1])));
},['a','k'],false);
dense=$.fn(function(L){return $.np.vstack((()=>{const $r=[];for(let $t212=$.it(L),$t213=0;$t213<$t212.length;$t213++){const a=$t212[$t213];$r.push(rs(a,Math.max(3,$.b_int($.div(ln(a),4)))));}return $r;})());
},['L'],false);
ln=$.fn(function(a){a=$.np.array(a,$.b_float);
return $.b_float($.m_sum($.np.hypot(...$.it($.np.diff(a,undefined,0).T))));
},['a'],false);
fit=$.fn(function(L,M){let a,b,k,c0,c1;a=$.np.vstack((()=>{const $r=[];for(let $t214=$.it(L),$t215=0;$t215<$t214.length;$t215++){const x=$t214[$t215];$r.push($.np.array(x,$.b_float));}return $r;})());
b=$.np.vstack((()=>{const $r=[];for(let $t216=$.it(M),$t217=0;$t217<$t216.length;$t217++){const x=$t216[$t217];$r.push($.np.array(x,$.b_float));}return $r;})());
k=$.div($.max2($.m_max($.np.ptp(b,0)),40),$.m_max($.np.ptp(a,0)));
c0=$.div($.add($.m_max(a,0),$.m_min(a,0)),2);
c1=$.div($.add($.m_max(b,0),$.m_min(b,0)),2);
return (()=>{const $r=[];for(let $t218=$.it(L),$t219=0;$t219<$t218.length;$t219++){const x=$t218[$t219];$r.push($.add($.mul($.sub($.np.array(x,$.b_float),c0),k),c1));}return $r;})();
},['L','M'],false);
TURN=[['',((a)=>a)],['轉向左',((a)=>$.np.c_($.nd(a,[$.S(null,null,null),1]),$.sub(100,$.nd(a,[$.S(null,null,null),0]))))],['倒過來',((a)=>$.sub(100,a))],['轉向右',((a)=>$.np.c_($.sub(100,$.nd(a,[$.S(null,null,null),1])),$.nd(a,[$.S(null,null,null),0])))],['左右相反',((a)=>$.np.c_($.sub(100,$.nd(a,[$.S(null,null,null),0])),$.nd(a,[$.S(null,null,null),1])))]];
cham=$.fn(function(A,B){let d;d=$.np.hypot($.sub($.nd(A,[$.S(null,null,null),null,0]),$.nd(B,[null,$.S(null,null,null),0])),$.sub($.nd(A,[$.S(null,null,null),null,1]),$.nd(B,[null,$.S(null,null,null),1])));
return $.add($.m_mean($.m_min(d,1)),$.mul(1.5,$.m_mean($.m_min(d,0))));
},['A','B'],false);
strokes=$.fn(function(sig){return (()=>{const $r=[];for(let $t220=$.it(sig),$t221=0;$t221<$t220.length;$t221++){const p=$t220[$t221];$r.push((()=>{const $r=[];for(let $t222=$.it($.b_range(0,$.b_len(p),2)),$t223=0;$t223<$t222.length;$t223++){const i=$t222[$t223];$r.push([$.ix(p,i),$.ix(p,(i+1))]);}return $r;})());}return $r;})();
},['sig'],false);
between=$.fn(function(L,M){let K,a,top,A,B,cost,i,j,o,t,f,x,y_,b,V;L=$.b_sorted(L,((a)=>(-$.b_round(ln(a),6))),false);
K=$.b_len(M);
while(($.b_len(L)<K)){a=rs($.ix(L,0),24);
L=$.add([$.sl(a,null,13,null),$.sl(a,12,null,null)],$.sl(L,1,null,null));
$.m_sort(L,((a)=>(-$.b_round(ln(a),6))));
}
top=$.sl(L,null,$.max2(K,Math.min($.b_len(L),6)),null);
A=(()=>{const $r=[];for(let $t224=$.it(top),$t225=0;$t225<$t224.length;$t225++){const a=$t224[$t225];$r.push(rs(a));}return $r;})();
B=(()=>{const $r=[];for(let $t226=$.it(M),$t227=0;$t227<$t226.length;$t227++){const b=$t226[$t227];$r.push(rs(b));}return $r;})();
cost=$.np.array((()=>{const $r=[];for(let $t228=$.it(A),$t229=0;$t229<$t228.length;$t229++){const a=$t228[$t229];$r.push((()=>{const $r=[];for(let $t230=$.it(B),$t231=0;$t231<$t230.length;$t231++){const b=$t230[$t231];$r.push($.b_round($.b_float($.min2($.m_mean($.np.hypot(...$.it($.sub(a,b).T))),$.m_mean($.np.hypot(...$.it($.sub($.sl(a,null,null,(-1)),b).T))))),6));}return $r;})());}return $r;})());
{const $t232=$.u(hung(cost));i=$t232[0];j=$t232[1];}
o=[];
for(let $t233=$.it([0.0,0.5]),$t234=0;$t234<$t233.length;$t234++){t=$t233[$t234];f=[];
for(let $t235=$.it($.b_zip(i,j)),$t236=0;$t236<$t235.length;$t236++){const $t237=$.u($t235[$t236]);x=$t237[0];y_=$t237[1];{const $t238=$.ix(A,x),$t239=$.ix(B,y_);a=$t238;b=$t239;}
V=[a,$.sl(a,null,null,(-1))];
if($.t($.lt($.np.hypot(...$.it($.sub($.ix(a,0),$.ix(a,(-1))))),6))){V=(()=>{const $r=[];for(let $t240=$.it(V),$t241=0;$t241<$t240.length;$t241++){const v=$t240[$t241];for(let $t242=0,$t243=($.b_len(a)-1);$t242<$t243;$t242++){const k=$t242;$r.push($.np.roll($.sl(v,null,(-1),null),(-k),0));}}return $r;})();
V=(()=>{const $r=[];for(let $t244=$.it(V),$t245=0;$t245<$t244.length;$t245++){const v=$t244[$t245];$r.push($.np.vstack([v,$.sl(v,null,1,null)]));}return $r;})();
}
a=$.b_mink(V,((v)=>$.b_round($.b_float($.m_mean($.np.hypot(...$.it($.sub(v,b).T)))),6)));
$.m_append(f,$.add($.mul(a,$.sub(1,t)),$.mul(b,t)));
}
if($.t($.eq(t,0))){f=$.iadd(f,(()=>{const $r=[];for(let $t246=0,$t247=$.b_len(A);$t246<$t247;$t246++){const x=$t246;if(!$.in(x,i)){$r.push($.ix(A,x));}}return $r;})());
}
$.m_append(o,(()=>{const $r=[];for(let $t248=$.it(f),$t249=0;$t249<$t248.length;$t249++){const a=$t248[$t249];$r.push(SR.thin((()=>{const $r=[];for(let $t250=$.it(a),$t251=0;$t251<$t250.length;$t251++){const p=$t250[$t251];for(let $t252=$.it(p),$t253=0;$t253<$t252.length;$t253++){const v=$t252[$t253];$r.push($.b_int($.b_round(v)));}}return $r;})(),3));}return $r;})());
}
return o;
},['L','M'],false);
PIL_=(()=>{const $r=$.D();for(let $t254=$.it($.m_items(PX.PIC)),$t255=0;$t255<$t254.length;$t255++){const $t256=$.u($t254[$t255]);const k=$t256[0];const v=$t256[1];$r.set(k,poly(PX.prim($.gk(v,'t'))));}return $r;})();
spell=$.fn(function(rng,first){let V,K,s,_;V='aaiiuueo';
K='ptkbdgmnslrhwy';
s=($.in(first,'aiueo')?'':first);
s=$.iadd(s,($.in(first,'aiueo')?first:$.m_choice(rng,V)));
for(let $t257=0,$t258=$.m_choice(rng,[1,1,2]);$t257<$t258;$t257++){_=$t257;s=$.iadd(s,$.add($.m_choice(rng,K),$.m_choice(rng,V)));
}
return $.add(s,($.t($.lt($.m_random(rng),0.4))?$.m_choice(rng,'nmtkslr'):''));
},['rng','first'],false);
roots=$.fn(function(give){let W,con,f,seen,k,rng,a,w;let $t265;W=(()=>{const $r=[];for(let $t259=0,$t260=7;$t259<$t260;$t259++){const _=$t259;$r.push($.D([]));}return $r;})();
con=$.gk(C,'con');
for(let $t261=1,$t262=7;$t261<$t262;$t261++){f=$t261;seen=$.b_set();
for(let $t263=$.it($.fromkeys([...$.it(LOOK),...$.it(PX.PIC)])),$t264=0;$t264<$t263.length;$t264++){k=$t263[$t264];if(($.in(k,con)&&$.t($.lt($.m_index(con,k),12))&&!$.in([f,k],give))){$.set($.ix(W,f),k,$.ix($.ix($.gk(C,'proto'),f),$.m_index(con,k)));
continue;
}
rng=$.random.Random((''+$.fmt(SEED,'')+'-'+$.fmt(f,'')+'-'+$.fmt(k,'')));
a=($.t($t265=$.m_get(give,[f,k]))?$t265:$.m_choice(rng,'ptkbdgmnslrhwyaiu'));
while(true){w=spell(rng,a);
if(!$.in(w,seen)){break;
}
}
$.m_add(seen,w);
$.set($.ix(W,f),k,w);
}
}
return W;
},['give'],false);
SRC=$.D([]);
letters=$.fn(function(){let give,out,s,L,b,y,f,q,near,sg,ks,cand,liv,t,i,c,k,PS,cost,tn,M,m,j,p,z,d,u,x,kind,_,fx,w,I,K_,R,LL;give=$.D([]);
out=$.D([]);
for(let $t266=$.it([1,2,3,4]),$t267=0;$t267<$t266.length;$t267++){s=$t266[$t267];L=(()=>{const $r=[];for(let $t268=0,$t269=n;$t268<$t269;$t268++){const c=$t268;if($.t($.eq(XS.fam(c,$.ix($.ix($.gk(H,'U'),2),c)),s))){$r.push(c);}}return $r;})();
b=$.b_mink(L,((c)=>$.ix($.ix($.gk(H,'U'),2),c)));
y=$.ix($.ix($.gk(H,'U'),2),b);
f=$.ix(F,b);
q=$.b_max((()=>{const $r=[];for(let $t270=0,$t271=NQ;$t270<$t271;$t270++){const i=$t270;if($.t($.le($.ix(Y,i),y))){$r.push(i);}}return $r;})());
near=$.b_sorted((()=>{const $r=[];for(let $t272=$.it(L),$t273=0;$t273<$t272.length;$t273++){const c=$t272[$t273];if($.t($.eq($.ix(F,c),f))){$r.push(c);}}return $r;})(),((c)=>$.add($.pow($.sub($.ix($.gk($.ix(P,c),'x'),0),$.ix($.gk($.ix(P,b),'x'),0)),2),$.pow($.sub($.ix($.gk($.ix(P,c),'x'),1),$.ix($.gk($.ix(P,b),'x'),1)),2))),false);
sg=($.isi(PK,['list'])?$.gk($.ix(PK,$.sub(s,1)),'signs'):$.gk($.ix(PK,$.b_str(s)),'signs'));
ks=(()=>{const $r=[];for(let $t274=$.it(sg),$t275=0;$t275<$t274.length;$t275++){const k=$t274[$t275];if((k!=='ŋ')){$r.push(k);}}return $r;})();
cand=$.D([]);
liv=(()=>{const $r=[];for(let $t276=$.it(T),$t277=0;$t277<$t276.length;$t277++){const t=$t276[$t277];if(($.t($.eq($.gk(t,'f'),f))&&$.t($.le($.gk(t,'y'),y))&&(($.gk(t,'end')==null)||$.t($.ge($.ix($.gk(t,'end'),0),$.sub(y,600)))))){$r.push(t);}}return $r;})();
for(let $t278=$.it(liv),$t279=0;$t279<$t278.length;$t279++){t=$t278[$t279];$.m_setdefault(cand,$.ix($.ix(LOOK,$.gk(t,'k')),0),[$.gk(t,'k'),'tribe',$.gk(t,'id')]);
}
for(let $t280=$.it(near),$t281=0;$t281<$t280.length;$t281++){i=$t281;c=$t280[$t281];$.m_setdefault(cand,$.ix($.ix(LOOK,$.ix(STEM,c)),0),[$.ix(STEM,c),'place',c]);
}
for(let $t282=$.it($.gk(C,'con')),$t283=0;$t283<$t282.length;$t283++){k=$t282[$t283];$.m_setdefault(cand,$.ix($.ix(LOOK,k),0),[k,'thing',(-1)]);
}
for(let $t284=$.it(PX.PIC),$t285=0;$t285<$t284.length;$t285++){k=$t284[$t285];if((k!=='點')){$.m_setdefault(cand,k,[k,'thing',(-1)]);
}
}
PS=$.b_list(cand);
cost=$.np.zeros([$.b_len(ks),$.b_len(PS)]);
tn=$.D([]);
for(let $t286=$.it(ks),$t287=0;$t287<$t286.length;$t287++){i=$t287;k=$t286[$t287];M=strokes($.ix(sg,k));
m=dense(M);
for(let $t288=$.it(PS),$t289=0;$t289<$t288.length;$t289++){j=$t289;p=$t288[$t289];z=(()=>{const $r=[];for(let $t290=$.it(TURN),$t291=0;$t291<$t290.length;$t291++){const u=$t291;const $t292=$.u($t290[$t291]);const _=$t292[0];const g=$t292[1];$r.push([($.b_round($.b_float(cham(dense(fit((()=>{const $r=[];for(let $t293=$.it($.ix(PIL_,p)),$t294=0;$t294<$t293.length;$t294++){const a=$t293[$t294];$r.push(g($.np.array(a,$.b_float)));}return $r;})(),M)),m)),6)+((u!==0)?4:0)),u]);}return $r;})();
{const $t295=$.u($.b_min(z));d=$t295[0];u=$t295[1];}
{const $t296=$.u($.ix(cand,p));x=$t296[0];kind=$t296[1];_=$t296[2];}
fx=($.in(x,$.gk(C,'con'))?$.ix($.ix($.ix($.gk(C,'proto'),f),$.m_index($.gk(C,'con'),x)),0):false);
w=(((k==='0')||!$.t(fx))?0:($.t($.eq(fx,$.m_strip(k,'+')))?0:60));
$.sett(cost,[i,j],$.add($.add(d,w),$.ix($.D([['tribe',0],['place',3],['thing',6]]),kind)));
$.sett(tn,[i,j],u);
}
}
{const $t297=$.u(hung(cost));I=$t297[0];K_=$t297[1];}
R=[];
for(let $t298=$.it($.b_zip(I,K_)),$t299=0;$t299<$t298.length;$t299++){const $t300=$.u($t298[$t299]);i=$t300[0];j=$t300[1];{const $t301=$.ix(ks,i),$t302=$.ix(PS,j);k=$t301;p=$t302;}
{const $t303=$.u($.ix(cand,p));x=$t303[0];kind=$t303[1];z=$t303[2];}
if((!$.in([f,x],give)&&(k!=='0')&&!($.in(x,$.gk(C,'con'))&&$.t($.eq($.ix($.ix($.ix($.gk(C,'proto'),f),$.m_index($.gk(C,'con'),x)),0),$.m_strip(k,'+')))))){$.sett(give,[f,x],$.m_strip(k,'+'));
}
if((k==='0')){$.m_setdefault(give,[f,x],'a');
}
M=strokes($.ix(sg,k));
LL=(()=>{const $r=[];for(let $t304=$.it(fit((()=>{const $r=[];for(let $t306=$.it($.ix(PIL_,p)),$t307=0;$t307<$t306.length;$t307++){const a=$t306[$t307];$r.push($.ix($.ix(TURN,$.ixt(tn,[i,j])),1)($.np.array(a,$.b_float)));}return $r;})(),M)),$t305=0;$t305<$t304.length;$t305++){const a=$t304[$t305];$r.push(a);}return $r;})();
$.m_append(R,$.D([['k',k],['x',x],['p',p],['t',kind],['i',z],['u',$.b_int($.ixt(tn,[i,j]))],['m',between(LL,M)],['d',$.b_round($.b_float($.ixt(cost,[i,j])),1)]]));
}
if($.in('ŋ',sg)){$.m_append(R,$.D([['k','ŋ'],['x',''],['p',''],['t','derive'],['i',(-1)],['u',0],['m',[]],['d',0]]));
}
$.set(out,s,$.D([['c',b],['y',y],['f',f],['s',R]]));
}
return [give,out];
},[],false);
pack_w=$.fn(function(W){return W;
},['W'],false);
save=$.fn(function(force){let give,LT,W,s,v,r,ck,O;{const $t308=$.u(letters());give=$t308[0];LT=$t308[1];}
W=roots(give);
for(let $t309=$.it($.m_items(LT)),$t310=0;$t310<$t309.length;$t310++){const $t311=$.u($t309[$t310]);s=$t311[0];v=$t311[1];for(let $t312=$.it($.gk(v,'s')),$t313=0;$t313<$t312.length;$t313++){r=$t312[$t313];if($.t($.gk(r,'x'))){$.set(r,'w',$.ix($.ix(W,$.gk(v,'f')),$.gk(r,'x')));
}
}
}
ck=$.b_list(MR.CAUSES);
O=$.D([['pic',(()=>{const $r=$.D();for(let $t314=$.it($.m_items(PX.PIC)),$t315=0;$t315<$t314.length;$t315++){const $t316=$.u($t314[$t315]);const k=$t316[0];const v=$t316[1];$r.set(k,[$.gk(v,'n'),PX.prim($.gk(v,'t'))]);}return $r;})()],['look',LOOK],['tail',TAIL],['cause',(()=>{const $r=[];for(let $t317=$.it($.m_items(MR.CAUSES)),$t318=0;$t318<$t317.length;$t318++){const $t319=$.u($t317[$t318]);const k=$t319[0];const v=$t319[1];$r.push([k,$.ix(v,0),$.b_int($.ix(v,1))]);}return $r;})()],['why',MR.WHY_END],['wear',$.gk(MR.P,'WEAR')],['turn',(()=>{const $r=[];for(let $t320=$.it(TURN),$t321=0;$t321<$t320.length;$t321++){const t=$t320[$t321];$r.push($.ix(t,0));}return $r;})()],['pm',(()=>{const $r=[];for(let $t322=$.it(PL_),$t323=0;$t323<$t322.length;$t323++){const L=$t322[$t323];$r.push((()=>{const $r=[];for(let $t324=$.it(L),$t325=0;$t325<$t324.length;$t325++){const e=$t324[$t325];$r.push([$.gk(e,'q'),$.gk(e,'year'),$.gk(e,'name'),$.m_join('',$.gk(e,'pics')),$.m_index(ck,$.gk(e,'cause')),ref($.gk(e,'ref')),$.gk(e,'since')]);}return $r;})());}return $r;})()],['tb',(()=>{const $r=[];for(let $t326=$.it(T),$t327=0;$t327<$t326.length;$t327++){const t=$t326[$t327];$r.push($.D([['k',$.gk(t,'k')],['c',$.gk(t,'c0')],['q',$.gk(t,'q')],['y',$.gk(t,'y')],['pa',$.gk(t,'pa')],['end',$.gk(t,'end')],['f',$.gk(t,'f')],['mv',$.m_get(t,'mv',[])],['log',(()=>{const $r=[];for(let $t328=$.it($.gk(t,'log')),$t329=0;$t329<$t328.length;$t329++){const e=$t328[$t329];$r.push([$.gk(e,'q'),$.gk(e,'year'),$.m_join('',$.gk(e,'pics')),$.m_index(ck,$.gk(e,'cause')),ref($.gk(e,'ref')),$.gk(e,'since')]);}return $r;})()]]));}return $r;})()],['mb',(()=>{const $r=[];for(let $t330=$.it(ML),$t331=0;$t331<$t330.length;$t331++){const L=$t330[$t331];$r.push((()=>{const $r=[];for(let $t332=$.it(L),$t333=0;$t333<$t332.length;$t333++){const x=$t332[$t333];for(let $t334=$.it(x),$t335=0;$t335<$t334.length;$t335++){const v=$t334[$t335];$r.push(v);}}return $r;})());}return $r;})()],['found',(()=>{const $r=$.D();for(let $t336=$.it($.m_items(FOUND)),$t337=0;$t337<$t336.length;$t337++){const $t338=$.u($t336[$t337]);const k=$t338[0];const v=$t338[1];$r.set($.b_str(k),v);}return $r;})()],['root',W],['script',LT],['ref',REF],['stat',$.dm(tot)]]);
s=$.dumps(O,false);
$.m_write($X.open($.add(P_,'marks.json'),'w'),s);
undefined;
return O;
},['force'],false);
_b=band;
band=$.fn(function(...a){const k=$.tk();let t;t=$.kw(_b,[...$.it(a)],$.dm(k));
$.set(t,'c0',$.gk(t,'c'));
return t;
},[],true);
if((($X.main==='marks'?'__main__':'marks')==='__main__')){f=run();
O=save(f);
undefined;
bad=$.add((()=>{const $r=[];for(let $t339=$.it(PL_),$t340=0;$t340<$t339.length;$t340++){const L=$t339[$t340];for(let $t341=$.it(MR.audit(L)),$t342=0;$t342<$t341.length;$t342++){const x=$t341[$t342];$r.push(x);}}return $r;})(),(()=>{const $r=[];for(let $t343=$.it(T),$t344=0;$t344<$t343.length;$t344++){const t=$t343[$t344];for(let $t345=$.it(MR.audit($.gk(t,'log'))),$t346=0;$t346<$t345.length;$t346++){const x=$t345[$t346];$r.push(x);}}return $r;})());
undefined;
al=((y)=>(()=>{const $r=[];for(let $t347=$.it(T),$t348=0;$t348<$t347.length;$t348++){const t=$t347[$t348];if(($.t($.le($.gk(t,'y'),y))&&(($.gk(t,'end')==null)||$.t($.gt($.ix($.gk(t,'end'),0),y))))){$r.push(t);}}return $r;})());
undefined;
undefined;
undefined;
undefined;
undefined;
undefined;
for(let $t349=$.it($.m_items($.gk(O,'script'))),$t350=0;$t350<$t349.length;$t350++){const $t351=$.u($t349[$t350]);s=$t351[0];v=$t351[1];undefined;
}
}
};
MODS['pics']=($X,$)=>{'use strict';let PIC,A,mir,LOOK,TAIL,BUILT,prim;
$X.exp('pics',{PIC:[()=>PIC,$v=>{PIC=$v}],A:[()=>A,$v=>{A=$v}],mir:[()=>mir,$v=>{mir=$v}],LOOK:[()=>LOOK,$v=>{LOOK=$v}],TAIL:[()=>TAIL,$v=>{TAIL=$v}],BUILT:[()=>BUILT,$v=>{BUILT=$v}],prim:[()=>prim,$v=>{prim=$v}]});
PIC=$.D([]);
A=$.fn(function(k,note,t){$.set(PIC,k,$.D([['n',note],['t',t]]));
},['k','note','t'],false);
mir=$.fn(function(t){let o,l,h,r;o=[];
for(let $t1=$.it($.m_split($.m_strip(t),'\n')),$t2=0;$t2<$t1.length;$t2++){l=$t1[$t2];{const $t3=$.u($.m_split(l));h=$t3[0];r=$t3.slice(1);}
$.m_append(o,$.m_join(' ',$.add([h],(()=>{const $r=[];for(let $t4=$.it(r),$t5=0;$t5<$t4.length;$t5++){const p=$t4[$t5];$r.push(($.in(',',p)?(''+$.fmt((100-$.b_float($.ix($.m_split(p,','),0))),(''+'g'))+','+$.fmt($.ix($.m_split(p,','),1),'')):p));}return $r;})())));
}
return $.add($.add($.m_strip(t),'\n'),$.m_join('\n',o));
},['t'],false);
A('鳥','鳥','f 32,38 46,35 64,44 88,66 70,64 52,66 38,58\nd 28,30 9.5\np 21,26 6,34 21,36\ns5 50,62 48,80 38,86\ns5 60,62 60,80 50,87\ns4 62,46 78,52 92,54');
A('鹿','鹿','f 34,54 50,49 70,50 80,57 74,67 56,65 42,68 34,62\ns8 40,58 33,46 30,36\nf 12,38 24,28 34,30 34,39 22,43\ns4 29,29 27,16 16,8\ns4 26,19 14,20\ns4 32,29 38,16 50,8\ns4 37,18 50,20\ns5 41,64 38,90\ns5 49,64 50,90\ns5 67,64 66,90\ns5 75,62 78,90\ns4 79,56 87,50');
A('犬','狗','f 30,48 48,46 68,48 74,56 66,64 48,61 34,64\ns8 36,54 28,42\nf 6,40 20,29 32,33 30,44 16,46\np 22,32 20,16 32,30\ns5 36,60 32,88\ns5 44,60 45,88\ns5 63,60 62,88\ns5 70,58 76,88\ns5 73,54 88,46 88,30 78,28');
A('羽','羽毛',mir('s5 32,94 28,64 32,14\ns4 29,74 12,62\ns4 28,60 10,46\ns4 29,46 12,30\ns4 31,32 18,16\ns4 29,74 44,64\ns4 28,60 44,48\ns4 29,46 44,34'));
A('木','樹','s8 50,95 50,14\ns6 50,48 33,40 24,18\ns6 50,48 67,40 76,18\ns6 50,74 36,80 24,94\ns6 50,74 64,80 76,94');
A('草','草','s6 29,90 29,40\ns5 29,66 16,54 10,30\ns5 29,66 42,54 47,30\ns6 71,90 71,40\ns5 71,66 58,54 53,30\ns5 71,66 84,54 90,30');
A('芽','剛冒出的芽','l7 10,86 90,86\ns7 50,86 50,44\nf 50,58 32,54 16,34 38,36\nf 50,48 64,42 84,16 62,20');
A('竹','竹子','l6 34,6 34,94\nl5 25,36 43,36\nl5 25,66 43,66\nl6 68,6 68,94\nl5 59,28 77,28\nl5 59,58 77,58\nf 33,20 18,20 4,36 22,32\nf 33,50 18,52 4,68 22,63\nf 69,14 84,14 97,28 80,26\nf 69,44 84,46 97,60 80,57');
A('雲','雲','l6 30,14 72,14\nl6 18,32 84,32\ns7 52,32 34,50 34,72 52,86 72,78 74,60 58,54 50,66');
A('雨','雨','l6 8,14 92,14\ns6 24,30 22,44\ns6 50,30 48,44\ns6 76,30 74,44\ns6 37,52 35,66\ns6 63,52 61,66\ns6 24,74 22,88\ns6 50,74 48,88\ns6 76,74 74,88');
A('水','水','s8 52,6 42,26 58,48 42,70 50,95\ns5 24,14 18,28 26,40\ns5 18,54 24,68 18,82\ns5 78,18 84,32 76,44\ns5 84,58 76,70 82,86');
A('川','三條流水','s7 24,8 16,34 30,62 22,94\ns7 50,8 42,34 56,62 48,94\ns7 76,8 68,34 82,62 74,94');
A('澤','長草的水','s5 6,70 20,63 34,70 48,63 62,70 76,63 94,70\ns5 6,88 20,81 34,88 48,81 62,88 76,81 94,88\ns4 28,60 26,30\ns4 50,58 52,24\ns4 72,60 77,32\nf 26,34 21,20 27,8 31,20\nf 52,28 47,14 53,2 57,14\nf 77,36 73,22 80,10 83,23');
A('洲','水中的島','f 38,48 50,26 62,46 60,68 48,78 38,66\ns6 20,8 12,34 22,62 14,94\ns6 80,8 88,34 78,62 86,94');
A('灣','河彎','s8 10,14 56,16 86,48 60,84 12,88\ns5 12,36 46,38 58,50 46,64 14,66');
A('山','山','p 4,86 24,42 36,62 50,14 64,62 76,42 96,86');
A('丘','小丘','s7 6,82 26,38 46,82\ns7 54,82 74,38 94,82\nl6 2,88 98,88');
A('谷','兩山夾一條水','s7 6,10 30,40 34,90\ns7 94,10 70,40 66,90\ns6 50,34 45,52 55,70 50,94');
A('崖','山崖','l7 6,18 58,18 58,58 74,62 74,90 96,90\ns4 18,20 8,36\ns4 34,20 24,36\ns4 50,20 40,36\ns4 56,42 46,56');
A('原','平野的田','L6 12,20 88,20 88,82 12,82\nl5 50,20 50,82\nl5 12,51 88,51');
A('平','平地','l7 4,74 96,74\ns5 20,72 13,50\ns5 20,72 27,50\ns5 50,72 43,50\ns5 50,72 57,50\ns5 80,72 73,50\ns5 80,72 87,50\nl5 14,88 86,88');
A('日','太陽','o7 50,50 22,22\nd 50,50 6\nl6 50,6 50,16\nl6 50,84 50,94\nl6 6,50 16,50\nl6 84,50 94,50\nl6 19,19 26,26\nl6 74,74 81,81\nl6 81,19 74,26\nl6 26,74 19,81');
A('月','月亮','f 62,6 34,18 20,48 32,80 62,94 50,76 44,50 49,26');
A('火','火','S6 50,6 62,34 74,28 86,58 72,86 50,94 28,86 14,58 26,30 38,40\nf 50,52 60,70 50,86 40,70');
A('石','崖下的石塊','l7 90,14 22,14 14,92\nf 42,56 58,46 80,52 86,74 70,88 46,86 36,72');
A('土','土堆','f 26,84 36,46 50,18 64,46 74,84\nl7 6,88 94,88');
A('人','站著的人','d 54,14 10\ns9 54,26 48,58\ns6 53,34 34,46 26,62\ns7 48,56 40,74 34,94\ns7 48,56 60,74 62,94');
A('女','跪坐的女子','d 48,14 10\ns9 48,26 44,50 52,66\ns6 46,34 28,48 42,56\ns6 48,34 66,46 56,56\ns7 52,66 78,68 68,90 34,90');
A('首','頭很大的人','o6 50,28 24,21\nd 42,30 4\nd 58,30 4\ns4 32,16 42,20 50,14 58,20 68,16\ns8 50,50 49,70\ns7 49,68 34,94\ns7 49,68 64,94');
A('長','長頭髮的人','d 40,18 10\ns5 42,8 62,8 82,30 86,70\ns5 48,12 64,20 74,44 74,76\ns8 40,28 40,60\ns6 40,38 20,50\ns7 40,58 28,94\ns7 40,58 54,94');
A('手','手','s9 50,95 50,64\ns7 50,66 26,54 12,36\ns6 50,64 36,40 32,14\ns6 50,62 50,36 50,6\ns6 50,64 64,40 69,14\ns6 50,68 74,54 86,34');
A('足','腳印','f 42,94 32,74 38,52 58,46 70,60 62,86 52,96\nd 26,42 5.5\nd 36,30 6\nd 49,23 6.5\nd 64,23 7\nd 79,33 8.5');
A('目','眼睛','S6 4,52 26,30 52,24 78,34 96,54 72,70 46,74 22,66\nd 50,49 13');
A('眉','眉和眼','S5 14,70 48,52 86,70 50,88\nd 50,70 9\ns6 12,46 48,26 88,46\ns4 24,36 16,20\ns4 42,28 38,8\ns4 60,28 64,8\ns4 77,36 86,20');
A('耳','耳朵','s7 66,20 44,8 24,24 24,52 40,66 42,86 60,90 66,74\ns6 58,34 44,28 38,42 52,52 50,64');
A('口','嘴','S7 6,42 34,32 50,38 66,32 94,42 70,68 50,74 30,68\nl5 22,48 78,48');
A('心','心','S7 50,28 36,10 14,20 16,50 50,92 84,50 86,20 64,10\ns5 50,28 42,44 54,56');
A('屋','屋子','l8 6,50 50,10 94,50\nl7 20,42 20,92\nl7 80,42 80,92');
A('倉','糧倉','p 6,42 50,8 94,42\nl6 22,42 22,82 78,82 78,42\nl5 22,62 78,62\nl6 32,82 32,95\nl6 68,82 68,95');
A('門','門','l6 10,6 10,95\nl6 90,6 90,95\nL6 10,14 45,14 45,62 10,62\nL6 55,14 90,14 90,62 55,62');
A('城','有門樓的城','L7 20,30 80,30 80,76 20,76\np 38,30 38,18 50,6 62,18 62,30\np 38,76 38,88 50,98 62,88 62,76');
A('圍','繞著城走','L6 34,34 66,34 66,66 34,66\nf 30,14 50,8 72,14 52,22\nf 88,30 94,50 86,72 79,52\nf 70,86 50,94 28,86 48,79\nf 12,70 6,50 14,28 21,48');
A('井','井','l7 35,8 33,94\nl7 65,8 67,94\nl7 8,35 94,33\nl7 6,66 92,66');
A('絲','一束絲','S6 50,4 32,20 50,36 68,20\nS6 50,36 28,54 50,72 72,54\ns5 50,72 50,96\ns5 50,74 34,82 28,96\ns5 50,74 66,82 72,96');
A('玄','擰在一起的線','s6 50,2 44,10 50,16\nS7 50,16 30,32 50,50 70,32\nS7 50,50 26,70 50,92 74,70');
A('帛','織好的布','L6 16,10 84,10 84,74 16,74\nl4 16,26 84,26\nl4 16,58 84,58\np 50,30 62,42 50,54 38,42\np 27,32 35,42 27,52 19,42\np 73,32 81,42 73,52 65,42\nl4 24,74 22,92\nl4 41,74 40,94\nl4 59,74 60,94\nl4 76,74 78,92');
A('衣','衣服','l7 50,10 24,24 4,52\nl7 50,10 76,24 96,52\nl7 26,26 26,92 74,92 74,26\ns6 50,12 46,40 64,56');
A('白','橡實','f 20,42 28,22 50,14 72,22 80,42 50,48\nS6 27,46 34,74 50,95 66,74 73,46\nl6 50,14 50,2');
A('玉','玉璧','o13 50,50 34,34');
A('陶','陶罐','S6 36,8 64,8 60,24 82,46 74,76 50,94 26,76 18,46 40,24\ns5 20,46 34,56 50,46 66,56 80,46\ns5 24,66 38,74 50,66 62,74 76,66');
A('罈','細口的罈','S6 40,28 60,28 80,54 70,90 30,90 20,54\nl7 32,20 68,20\nl6 50,20 50,6\ns5 24,60 50,66 76,60');
A('瓦','彎的瓦','S6 6,70 26,30 64,16 94,34 88,54 62,42 38,54 24,82\ns4 30,40 42,54\ns4 48,26 56,42\ns4 70,20 72,42');
A('瓮','大口甕','s7 18,24 18,60 36,86 64,86 82,60 82,24\nl7 8,22 92,22');
A('皿','高腳的碗','f 10,30 90,30 78,54 50,62 22,54\nl8 50,60 50,84\nl7 26,90 74,90');
A('箕','簸箕','l7 12,12 26,84 74,84 88,12\nl4 18,34 82,34\nl4 22,58 78,58\nl4 34,14 42,84\nl4 66,14 58,84');
A('琴','豎琴','s8 20,6 18,54 36,84 88,90\nl3 21,20 80,87\nl3 20,36 64,86\nl3 20,52 50,84');
A('鐘','鐘','S6 32,24 68,24 84,84 50,90 16,84\nl6 50,24 50,6\ns5 40,6 60,6\ns4 28,46 72,46\nd 50,66 6');
A('矛','矛','p 50,2 66,30 50,44 34,30\nl7 50,40 50,96\ns5 50,54 66,62 70,76');
A('杖','手杖','s7 36,24 40,8 60,8 64,24 50,34\nl7 50,34 50,96');
A('釘','釘子','p 18,10 82,10 74,30 26,30\np 42,30 58,30 51,96 49,96');
A('辛','鑿子','L6 26,8 74,8 50,46\nl8 50,46 50,96\nl6 30,66 70,66');
A('筒','竹筒','o5 50,16 20,9\nl6 30,16 30,86\nl6 70,16 70,86\ns6 30,86 50,95 70,86\ns5 30,48 50,56 70,48');
A('冠','羽冠','l7 14,88 86,88\ns6 22,86 16,40\ns6 40,86 38,20\ns6 60,86 62,20\ns6 78,86 84,40\nd 15,32 6\nd 38,12 6\nd 62,12 6\nd 85,32 6');
A('金','三塊銅料','p 34,10 72,6 78,30 40,34\np 6,56 40,50 46,76 12,82\np 56,58 92,52 97,78 62,84');
A('巢','樹上的巢','f 10,40 90,40 76,64 50,72 24,64\nl7 50,70 50,96\ns5 50,84 30,80 20,92\nd 42,26 9\np 35,22 20,28 35,32\ns5 56,38 64,24 76,18');
A('橋','橋','s8 4,62 50,24 96,62\nl5 24,50 24,84\nl5 50,30 50,84\nl5 76,50 76,84\ns4 2,92 26,86 50,92 74,86 98,92');
A('穗','穀穗','s6 46,96 48,60 58,26 78,10\nf 50,52 34,46 26,32 42,36\nf 54,40 40,28 38,14 52,24\nf 64,26 56,12 64,2 72,14\nf 50,58 66,56 76,44 60,46\nf 56,42 74,40 84,28 66,30\ns4 46,78 28,72 18,58');
A('魚','魚','S6 8,50 28,28 56,28 76,48 56,72 28,72\np 74,49 96,28 90,50 96,72\nd 24,46 5\ns4 40,34 46,50 40,66\ns4 54,34 60,50 54,66');
A('羊','羊','s8 18,14 6,30 14,48 30,44\ns8 82,14 94,30 86,48 70,44\ns7 18,14 34,12 44,26\ns7 82,14 66,12 56,26\np 36,26 64,26 58,70 50,90 42,70\ns4 50,90 50,97');
A('鹽','一袋鹽','S6 34,30 66,30 86,72 70,92 30,92 14,72\nl6 30,22 70,22\ns5 40,22 32,8 46,14\ns5 60,22 68,8 54,14\nd 40,60 5\nd 58,54 5\nd 52,74 5\nd 68,72 5');
A('點','一點','d 50,50 13');
A('沙','沙粒','d 24,26 7\nd 54,16 7\nd 80,34 7\nd 38,52 7\nd 68,62 7\nd 24,78 7\nd 54,88 7');
LOOK=$.D([['雁','鳥人'],['鶴','鳥冠'],['鷺','鳥足'],['翠','羽衣'],['鹿','鹿'],['雲','雲雨'],['露','雨足'],['霜','雨目'],['霧','雨矛'],['柏','木白'],['梓','木辛'],['桐','木筒'],['松','木瓮'],['朱','木點'],['椰','木耳'],['芷','草足'],['荻','草犬'],['葦','草圍'],['蘭','草門'],['蒼','草倉'],['青','芽井'],['簡','竹門'],['溪','水手'],['淇','水箕'],['沅','水首'],['洛','水足'],['潭','水罈'],['湄','水眉'],['漪','水犬'],['汀','水釘'],['瀾','水門'],['沙','水沙'],['渤','水草'],['河','水口'],['聽','耳口'],['望','目月'],['懷','心衣'],['長','長杖'],['扶','手人'],['安','屋女'],['寧','屋皿'],['定','屋足'],['錦','帛金'],['綾','絲丘'],['素','絲手'],['玄','玄'],['丹','井點'],['赤','火人'],['墨','火土'],['白','白日'],['碧','玉石'],['石','石口'],['砂','石沙'],['硯','石目'],['陶','陶丘'],['瓦','瓦陶'],['平','平日'],['琴','琴屋'],['崑','山日'],['恆','月丘'],['南','鐘'],['西','巢'],['路','足'],['人','人'],['公','瓮'],['娘','女'],['母','女'],['火','火'],['日','日'],['城','城'],['水','水'],['雨','雨'],['山','山'],['嘉','鐘手'],['塔','丘屋'],['田','原']]);
TAIL=$.D([['原','原'],['渚','洲'],['洲','洲'],['川','川'],['崖','崖'],['溪','川'],['汀','洲'],['灣','灣'],['丘','丘'],['嶺','山'],['澤','澤'],['谷','谷'],['岡','丘'],['浦','灣'],['陂','丘'],['磯','崖'],['陵','山'],['塘','澤']]);
BUILT='堡坊墟屯埠關橋城津渡';

prim=$.fn(function(t){let o,l,h,r,k,w,n;let $t9;o=[];
for(let $t6=$.it($.m_split($.m_strip(t),'\n')),$t7=0;$t7<$t6.length;$t7++){l=$t6[$t7];{const $t8=$.u($.m_split(l));h=$t8[0];r=$t8.slice(1);}
k=$.ix(h,0);
w=$.b_float(($.t($t9=$.sl(h,1,null,null))?$t9:0));
n=(()=>{const $r=[];for(let $t10=$.it(r),$t11=0;$t11<$t10.length;$t11++){const p=$t10[$t11];for(let $t12=$.it($.m_split(p,',')),$t13=0;$t13<$t12.length;$t13++){const x=$t12[$t13];$r.push($.b_float(x));}}return $r;})();
$.m_append(o,[k,w,...$.it(n)]);
}
return o;
},['t'],false);
};
MODS['verse']=($X,$)=>{'use strict';let WD,HERE_,han,SR,V,X,scr,DL,RCH,SPREAD,SEED,XS,LOSS,l,i,t,used,own,c,o,v,j,cur,q,rle,CROWD,PACE,adj,r,sea,a,b,reach,ALL,NEW,HK,AD,hv,hst,FM,_e,GR_,dent,DZ,_,pop,hsay,adm,adapt,adapt_,CT,m,k,flat,CON,LEXK,lm,lexed,sm,basic,home,replaced,gone,refq,forms,run,REP,OUT,ROWS,HOME,chk,f,q1,e,fam,ST,p,c0,q0,s0,u0,z,lv,y,n0,F_,enc,MX,mask,row,RL,KR,nm,fn,PL,g,h,BR,g_,out,P_,rd,D,H,C,J,M,P,n,Y,NQ,F,RX,memo,app,rt,rootw;
$X.exp('verse',{WD:[()=>WD,$v=>{WD=$v}],HERE_:[()=>HERE_,$v=>{HERE_=$v}],han:[()=>han,$v=>{han=$v}],SR:[()=>SR,$v=>{SR=$v}],V:[()=>V,$v=>{V=$v}],X:[()=>X,$v=>{X=$v}],scr:[()=>scr,$v=>{scr=$v}],DL:[()=>DL,$v=>{DL=$v}],RCH:[()=>RCH,$v=>{RCH=$v}],SPREAD:[()=>SPREAD,$v=>{SPREAD=$v}],SEED:[()=>SEED,$v=>{SEED=$v}],XS:[()=>XS,$v=>{XS=$v}],LOSS:[()=>LOSS,$v=>{LOSS=$v}],l:[()=>l,$v=>{l=$v}],i:[()=>i,$v=>{i=$v}],t:[()=>t,$v=>{t=$v}],used:[()=>used,$v=>{used=$v}],own:[()=>own,$v=>{own=$v}],c:[()=>c,$v=>{c=$v}],o:[()=>o,$v=>{o=$v}],v:[()=>v,$v=>{v=$v}],j:[()=>j,$v=>{j=$v}],cur:[()=>cur,$v=>{cur=$v}],q:[()=>q,$v=>{q=$v}],rle:[()=>rle,$v=>{rle=$v}],CROWD:[()=>CROWD,$v=>{CROWD=$v}],PACE:[()=>PACE,$v=>{PACE=$v}],adj:[()=>adj,$v=>{adj=$v}],r:[()=>r,$v=>{r=$v}],sea:[()=>sea,$v=>{sea=$v}],a:[()=>a,$v=>{a=$v}],b:[()=>b,$v=>{b=$v}],reach:[()=>reach,$v=>{reach=$v}],ALL:[()=>ALL,$v=>{ALL=$v}],NEW:[()=>NEW,$v=>{NEW=$v}],HK:[()=>HK,$v=>{HK=$v}],AD:[()=>AD,$v=>{AD=$v}],hv:[()=>hv,$v=>{hv=$v}],hst:[()=>hst,$v=>{hst=$v}],FM:[()=>FM,$v=>{FM=$v}],_e:[()=>_e,$v=>{_e=$v}],GR_:[()=>GR_,$v=>{GR_=$v}],dent:[()=>dent,$v=>{dent=$v}],DZ:[()=>DZ,$v=>{DZ=$v}],_:[()=>_,$v=>{_=$v}],pop:[()=>pop,$v=>{pop=$v}],hsay:[()=>hsay,$v=>{hsay=$v}],adm:[()=>adm,$v=>{adm=$v}],adapt:[()=>adapt,$v=>{adapt=$v}],adapt_:[()=>adapt_,$v=>{adapt_=$v}],CT:[()=>CT,$v=>{CT=$v}],m:[()=>m,$v=>{m=$v}],k:[()=>k,$v=>{k=$v}],flat:[()=>flat,$v=>{flat=$v}],CON:[()=>CON,$v=>{CON=$v}],LEXK:[()=>LEXK,$v=>{LEXK=$v}],lm:[()=>lm,$v=>{lm=$v}],lexed:[()=>lexed,$v=>{lexed=$v}],sm:[()=>sm,$v=>{sm=$v}],basic:[()=>basic,$v=>{basic=$v}],home:[()=>home,$v=>{home=$v}],replaced:[()=>replaced,$v=>{replaced=$v}],gone:[()=>gone,$v=>{gone=$v}],refq:[()=>refq,$v=>{refq=$v}],forms:[()=>forms,$v=>{forms=$v}],run:[()=>run,$v=>{run=$v}],REP:[()=>REP,$v=>{REP=$v}],OUT:[()=>OUT,$v=>{OUT=$v}],ROWS:[()=>ROWS,$v=>{ROWS=$v}],HOME:[()=>HOME,$v=>{HOME=$v}],chk:[()=>chk,$v=>{chk=$v}],f:[()=>f,$v=>{f=$v}],q1:[()=>q1,$v=>{q1=$v}],e:[()=>e,$v=>{e=$v}],fam:[()=>fam,$v=>{fam=$v}],ST:[()=>ST,$v=>{ST=$v}],p:[()=>p,$v=>{p=$v}],c0:[()=>c0,$v=>{c0=$v}],q0:[()=>q0,$v=>{q0=$v}],s0:[()=>s0,$v=>{s0=$v}],u0:[()=>u0,$v=>{u0=$v}],z:[()=>z,$v=>{z=$v}],lv:[()=>lv,$v=>{lv=$v}],y:[()=>y,$v=>{y=$v}],n0:[()=>n0,$v=>{n0=$v}],F_:[()=>F_,$v=>{F_=$v}],enc:[()=>enc,$v=>{enc=$v}],MX:[()=>MX,$v=>{MX=$v}],mask:[()=>mask,$v=>{mask=$v}],row:[()=>row,$v=>{row=$v}],RL:[()=>RL,$v=>{RL=$v}],KR:[()=>KR,$v=>{KR=$v}],nm:[()=>nm,$v=>{nm=$v}],fn:[()=>fn,$v=>{fn=$v}],PL:[()=>PL,$v=>{PL=$v}],g:[()=>g,$v=>{g=$v}],h:[()=>h,$v=>{h=$v}],BR:[()=>BR,$v=>{BR=$v}],g_:[()=>g_,$v=>{g_=$v}],out:[()=>out,$v=>{out=$v}],P_:[()=>P_,$v=>{P_=$v}],rd:[()=>rd,$v=>{rd=$v}],D:[()=>D,$v=>{D=$v}],H:[()=>H,$v=>{H=$v}],C:[()=>C,$v=>{C=$v}],J:[()=>J,$v=>{J=$v}],M:[()=>M,$v=>{M=$v}],P:[()=>P,$v=>{P=$v}],n:[()=>n,$v=>{n=$v}],Y:[()=>Y,$v=>{Y=$v}],NQ:[()=>NQ,$v=>{NQ=$v}],F:[()=>F,$v=>{F=$v}],RX:[()=>RX,$v=>{RX=$v}],memo:[()=>memo,$v=>{memo=$v}],app:[()=>app,$v=>{app=$v}],rt:[()=>rt,$v=>{rt=$v}],rootw:[()=>rootw,$v=>{rootw=$v}]});


{const $t1=$X.imp('words');HERE_=$t1.HERE_;P_=$t1.P_;rd=$t1.rd;D=$t1.D;H=$t1.H;C=$t1.C;J=$t1.J;M=$t1.M;P=$t1.P;n=$t1.n;Y=$t1.Y;NQ=$t1.NQ;F=$t1.F;RX=$t1.RX;memo=$t1.memo;app=$t1.app;rt=$t1.rt;rootw=$t1.rootw;}
WD=$X.imp('words');
HERE_=$X.dirname($X.abspath('/verse.py'));

han=$X.imp('han');SR=$X.imp('script_rules_candidate');V=$X.imp('verse_rules_candidate');X=$X.imp('poems');scr=$X.imp('scr');DL=$X.imp('dials_candidate');
DL.use('script',SR);
DL.use('verse',V);
RCH=(()=>{const $r=[];for(let $t2=0,$t3=6;$t2<$t3;$t2++){const i=$t2;$r.push(DL.v(('cul.RCH.'+$.b_str(i))));}return $r;})();
SPREAD=DL.v('ver.SPREAD');
SEED=$.b_int($X.env.get('SEED','41'));
XS=scr.Scr(C,H,F);
LOSS=(()=>{const $r=[];for(let $t4=0,$t5=17;$t4<$t5;$t4++){const _=$t4;$r.push((()=>{const $r=[];for(let $t6=0,$t7=n;$t6<$t7;$t6++){const _=$t6;$r.push([]);}return $r;})());}return $r;})();
for(let $t8=$.it($.gk(H,'loss')),$t9=0;$t9<$t8.length;$t9++){l=$t8[$t9];for(let $t10=$.it($.b_range(0,$.b_len($.gk(l,'c')),3)),$t11=0;$t11<$t10.length;$t11++){i=$t10[$t11];for(let $t12=$.it($.gk(l,'t')),$t13=0;$t13<$t12.length;$t13++){t=$t12[$t13];$.m_append($.ix($.ix(LOSS,t),$.ix($.gk(l,'c'),i)),[$.ix($.gk(l,'c'),(i+1)),$.ix($.gk(l,'c'),(i+2))]);
}
}
}
used=$.fn(function(t,c,y){let $t17;return ($.t($t17=$.ge(y,$.ix($.ix($.gk(H,'U'),t),c)))?(!(()=>{for(let $t14=$.it($.ix($.ix(LOSS,t),c)),$t15=0;$t15<$t14.length;$t15++){const $t16=$.u($t14[$t15]);const a=$t16[0];const b=$t16[1];if(($.t($.le(a,y))&&$.t($.lt(y,b))))return true;}return false;})()):$t17);
},['t','c','y'],false);
own=[];
for(let $t18=0,$t19=n;$t18<$t19;$t18++){c=$t18;o=$.ix($.gk(H,'own'),c);
v=$.mul([0],NQ);
j=0;
cur=0;
for(let $t20=0,$t21=NQ;$t20<$t21;$t20++){q=$t20;while(((j<$.b_len(o))&&$.t($.le($.ix(o,j),q)))){cur=$.ix(o,(j+1));
j=(j+2);
}
$.set(v,q,cur);
}
$.m_append(own,v);
}
rle=$.fn(function(a,q,w=2,d=(-1)){let r,i;r=d;
for(let $t22=$.it($.b_range(0,$.b_len(a),w)),$t23=0;$t23<$t22.length;$t23++){i=$t22[$t23];if($.t($.le($.ix(a,i),q))){r=$.ix(a,(i+1));
}
}
return r;
},['a','q','w','d'],false);
CROWD=(()=>{const $r=[];for(let $t24=$.it($.gk(C,'cr')),$t25=0;$t25<$t24.length;$t25++){const s=$t24[$t25];$r.push((()=>{const $r=[];for(let $t26=$.it(s),$t27=0;$t27<$t26.length;$t27++){const x=$t26[$t27];$r.push(Math.pow(2,((x.charCodeAt(0)-35)/3)));}return $r;})());}return $r;})();
PACE=(()=>{const $r=[];for(let $t28=$.it(CROWD),$t29=0;$t29<$t28.length;$t29++){const r=$t28[$t29];$r.push((()=>{const $r=[];for(let $t30=$.it(r),$t31=0;$t31<$t30.length;$t31++){const v=$t30[$t31];$r.push(SR.pace($.b_int(v)));}return $r;})());}return $r;})();
adj=$.b_defaultdict($.b_dict);
for(let $t32=$.it($.gk(D,'C')),$t33=0;$t33<$t32.length;$t33++){c=$t32[$t33];if(($.t($.ix(c,0))&&$.t($.ix(c,1)))){$.set($.ix(adj,$.sub($.ix(c,0),1)),$.sub($.ix(c,1),1),0.62);
$.set($.ix(adj,$.sub($.ix(c,1),1)),$.sub($.ix(c,0),1),0.62);
}
}
for(let $t34=$.it($.gk(H,'road')),$t35=0;$t35<$t34.length;$t35++){r=$t34[$t35];{const $t36=1.0;$.set($.ix(adj,$.ix(r,0)),$.ix(r,1),$t36);$.set($.ix(adj,$.ix(r,1)),$.ix(r,0),$t36);}
}
sea=(()=>{const $r=[];for(let $t37=$.it($.gk(D,'T')),$t38=0;$t38<$t37.length;$t38++){const t=$t37[$t38];if($.t($.gk(t,'s'))){$r.push([$.sub($.ix($.gk(t,'id'),0),1),$.sub($.ix($.gk(t,'id'),(-1)),1)]);}}return $r;})();
for(let $t39=$.it(sea),$t40=0;$t40<$t39.length;$t40++){const $t41=$.u($t39[$t40]);a=$t41[0];b=$t41[1];$.m_setdefault($.ix(adj,a),b,0.7);
$.m_setdefault($.ix(adj,b),a,0.7);
}
reach=$.fn(function(c,y){return ($.t(used(13,c,y))?$.ix(RCH,5):($.t(used(11,c,y))?$.ix(RCH,4):(($.t(used(10,c,y))||$.t(used(9,c,y)))?$.ix(RCH,3):($.t(used(6,c,y))?$.ix(RCH,2):($.t(used(3,c,y))?$.ix(RCH,1):$.ix(RCH,0))))));
},['c','y'],false);
ALL=$.b_sorted($.b_set(($.m_join('',(()=>{const $r=[];for(let $t42=$.it(X.POEM),$t43=0;$t43<$t42.length;$t43++){const p=$t42[$t43];if(!$.t($.gk(p,'f'))){for(let $t44=$.it($.gk(p,'lines')),$t45=0;$t45<$t44.length;$t45++){const l=$t44[$t45];for(let $t46=$.it(l),$t47=0;$t47<$t46.length;$t47++){const $t48=$.u($t46[$t47]);const a=$t48[0];const _=$t48[1];$r.push(a);}}}}return $r;})())+'憐思')),null,false);
NEW=(()=>{const $r=[];for(let $t49=$.it(ALL),$t50=0;$t50<$t49.length;$t50++){const c=$t49[$t50];if(!$.in(c,$.gk(J,'ch'))){$r.push(c);}}return $r;})();
HK=han.build($.b_sorted($.or($.b_set(ALL),$.b_set($.gk(J,'ch'))),null,false));
AD=(()=>{const $r=[];for(let $t51=$.it($.gk(J,'ad')),$t52=0;$t52<$t51.length;$t52++){const $t53=$.u($t51[$t52]);const a=$t53[0];const b=$t53[1];$r.push([$.re.compile(a),b]);}return $r;})();
hv=$.D([]);
hst=$.fn(function(c,q){return rle($.ix($.gk(J,'s'),c),q);
},['c','q'],false);
FM=(()=>{const $r=[];for(let $t54=0,$t55=n;$t54<$t55;$t54++){const c=$t54;$r.push((()=>{const $r=[];for(let $t56=0,$t57=NQ;$t56<$t57;$t56++){const q=$t56;$r.push($.gk($.ix($.gk(C,'lang'),rle($.ix($.gk(C,'L'),c),q)),'f'));}return $r;})());}return $r;})();
_e=$.add(P_,'econ.json');
GR_=(($.t($X.exists(_e))&&!$.t($X.env.get('NOECON')))?$.gk($X.jload($X.open(_e,'r')),'gr'):null);

dent=$X.imp('dent');
{const $t58=$.u(dent.load(P_));DZ=$t58[0];_=$t58[1];}
pop=$.fn(function(c,q){let $t59;return $.mul($.mul($.div($.mul(($.t($t59=$.gk($.ix(P,c),'p'))?$t59:60),$.ix($.ix($.gk(C,'pi'),$.ix(F,c)),q)),1000),($.t(GR_)?Math.pow(2,(($.ix($.ix(GR_,c),q).charCodeAt(0)-60)/24)):1.0)),DZ(c,$.ix(Y,q)));
},['c','q'],false);
hsay=$.fn(function(x,s){let b,t,l;if(!$.in([x,s],hv)){{const $t60=$.u(han.say($.ix(HK,x),...$.it($.ix($.gk(J,'st'),s))));b=$t60[0];t=$t60[1];l=$t60[2];}
$.sett(hv,[x,s],[$.ix($.m_split(b,'/'),0),t,l]);
}
return $.ixt(hv,[x,s]);
},['x','s'],false);
adm=$.D([]);
adapt=$.fn(function(s){if(!$.in(s,adm)){$.set(adm,s,adapt_(s));
}
return $.ix(adm,s);
},['s'],false);
adapt_=$.fn(function(s){let a,b;for(let $t61=$.it(AD),$t62=0;$t62<$t61.length;$t62++){const $t63=$.u($t61[$t62]);a=$t63[0];b=$t63[1];s=$.m_sub(a,b,s);
}
s=$.re.sub('[^ptkbdgmnŋslrhwyaiueo]','',s);
s=$.re.sub('([aiueo])\\1+','\\1',s);
s=$.re.sub('^([^aiueo])[^aiueowy]+','\\1',s);
if(!$.t($.re.search('[aiueo]',s))){s=$.iadd(s,'i');
}
return $.sl((($.b_len(s)>1)?s:$.add('h',s)),null,8,null);
},['s'],false);
CT=$.D([]);
for(let $t64=$.it(han.VAR),$t65=0;$t65<$t64.length;$t65++){i=$t65;_=$t64[$t65];m=$.b_defaultdict($.b_Counter);
for(let $t66=$.it($.m_values(HK)),$t67=0;$t67<$t66.length;$t67++){k=$t66[$t67];if(($.t($.ix($.at(k,'d'),i))&&$.t($.ix($.ix($.at(k,'d'),i),4)))){{const $t68=$.ix(m,$.ix($.ix($.at(k,'d'),i),4)),$t69=$.eq($.at(k,'mt'),1);$.set($t68,$t69,$.iadd($.ix($t68,$t69),1));}
}
}
$.set(CT,i,(()=>{const $r=$.D();for(let $t70=$.it($.m_items(m)),$t71=0;$t71<$t70.length;$t71++){const $t72=$.u($t70[$t71]);const t=$t72[0];const v=$t72[1];$r.set(t,$.ix($.ix($.m_most_common(v,1),0),0));}return $r;})());
}
flat=$.fn(function(x,s){let mask,v,b,t,l,d;{const $t73=$.u($.ix($.gk(J,'st'),s));mask=$t73[0];v=$t73[1];}
{const $t74=$.u(hsay(x,s));b=$t74[0];t=$t74[1];l=$t74[2];}
d=($.t($.ge(v,0))?$.ix($.at($.ix(HK,x),'d'),v):null);
if(($.t(d)&&($.t($.eq(l,3))||$.t($.and($.shr(mask,$.gk(han.RI,'drop')),1))))){return $.m_get($.ix(CT,v),$.ix(d,4),false);
}
return $.in('平',t);
},['x','s'],false);
CON=$.gk(C,'con');
LEXK=(()=>{const $r=$.D();for(let $t75=$.it($.b_range(0,$.b_len($.gk(C,'lex')),2)),$t76=0;$t76<$t75.length;$t76++){const i=$t75[$t76];$r.set(Math.floor(i/2),$.ix($.gk(C,'lex'),i));}return $r;})();
lm=$.D([]);
lexed=$.fn(function(c,q,k){let kk,v,a,i;kk=$.add($.mul($.add($.mul(c,NQ),q),12),k);
if($.in(kk,lm)){return $.ix(lm,kk);
}
v=[(-1),0];
if($.t($.ge(hst(c,q),0))){a=$.ix($.gk(J,'lx'),c);
for(let $t77=$.it($.b_range(0,$.b_len(a),3)),$t78=0;$t78<$t77.length;$t78++){i=$t77[$t78];if(($.t($.le($.ix(a,i),q))&&$.t($.eq($.ix(a,(i+1)),k)))){v=[$.ix(a,(i+2)),$.ix(a,i)];
}
}
}else {a=$.ix($.gk(C,'ch'),c);
for(let $t79=$.it($.b_range(0,$.b_len(a),2)),$t80=0;$t80<$t79.length;$t80++){i=$t79[$t80];if($.t($.gt($.ix(a,(i+1)),q))){break;
}
if($.t($.lt($.ix(a,i),0))){v=[$.ix(lexed($.sub((-1),$.ix(a,i)),$.ix(a,(i+1)),k),0),$.ix(a,(i+1))];
}else if(($.t($.ge($.ix(a,i),100))&&$.t($.eq($.ix(LEXK,$.sub($.ix(a,i),100)),k)))){v=[$.sub($.ix(a,i),100),$.ix(a,(i+1))];
}

}
}
$.set(lm,kk,v);
return v;
},['c','q','k'],false);
sm=$.D([]);
basic=$.fn(function(c,q){let kk,w,a,i,r;kk=$.add($.mul(c,NQ),q);
if($.in(kk,sm)){return $.ix(sm,kk);
}
w=($.t($.ix(F,c))?$.b_list($.ix($.gk(C,'proto'),$.ix(F,c))):null);
a=$.ix($.gk(C,'ch'),c);
for(let $t81=$.it($.b_range(0,$.b_len(a),2)),$t82=0;$t82<$t81.length;$t82++){i=$t81[$t82];if($.t($.gt($.ix(a,(i+1)),q))){break;
}
r=$.ix(a,i);
if($.t($.lt(r,0))){w=basic($.sub((-1),r),$.ix(a,(i+1)));
}else if(($.t(w)&&$.t($.ge(r,100)))){w=$.sl(w,null,null,null);
$.set(w,$.ix(LEXK,$.sub(r,100)),$.ix($.gk(C,'lex'),$.add($.mul(2,$.sub(r,100)),1)));
}else if($.t(w)){w=(()=>{const $r=[];for(let $t83=$.it(w),$t84=0;$t84<$t83.length;$t84++){const x=$t83[$t84];$r.push(app(x,r));}return $r;})();
}


}
$.set(sm,kk,w);
return w;
},['c','q'],false);
home=$.fn(function(p){let a,q,z,m,g,pp,c;let $t91,$t94,$t97;a=$.b_mink((()=>{const $r=[];for(let $t85=0,$t86=n;$t85<$t86;$t85++){const c=$t85;if($.t($.eq($.ix($.ix(FM,c),$.b_max((()=>{const $r=[];for(let $t87=0,$t88=NQ;$t87<$t88;$t87++){const q=$t87;if($.t($.le($.ix(Y,q),$.gk(p,'y')))){$r.push(q);}}return $r;})())),$.gk(p,'f')))){$r.push($.ix($.ix($.gk(H,'U'),2),c));}}return $r;})(),null,null);
if(((a!=null)&&$.t($.gt(a,$.gk(p,'y'))))){$.set(p,'y',$.min2(2990,$.mul($.neg($.fd($.neg($.add(a,60)),10)),10)));
}
q=$.b_max((()=>{const $r=[];for(let $t89=0,$t90=NQ;$t89<$t90;$t89++){const q=$t89;if($.t($.le($.ix(Y,q),$.gk(p,'y')))){$r.push(q);}}return $r;})());
z=($.t($t94=(()=>{const $r=[];for(let $t95=0,$t96=n;$t95<$t96;$t95++){const c=$t95;if(($.t($.eq($.ix($.ix(FM,c),q),$.gk(p,'f')))&&$.t(used(2,c,$.ix(Y,q))))){$r.push(c);}}return $r;})())?$t94:($.t($t91=(()=>{const $r=[];for(let $t92=0,$t93=n;$t92<$t93;$t92++){const c=$t92;if($.t($.eq($.ix($.ix(FM,c),q),$.gk(p,'f')))){$r.push(c);}}return $r;})())?$t91:$.b_list($.b_range(n))));
if(($.gk(p,'id')==='n')){return [$.b_mink(z,((c)=>$.ix($.ix($.gk(H,'U'),2),c))),q];
}
if($.in($.gk(p,'id'),'lh')){z=($.t($t97=(()=>{const $r=[];for(let $t98=$.it(z),$t99=0;$t99<$t98.length;$t99++){const c=$t98[$t99];if($.t($.eq($.gk($.ix(P,c),'y'),(($.gk(p,'id')==='h')?1:0)))){$r.push(c);}}return $r;})())?$t97:z);
return [$.b_maxk(z,((c)=>{let $t100;return ($.t($t100=$.gk($.ix(P,c),'p'))?$t100:0)})),q];
}
m=$.b_Counter();
g=((c)=>rle($.ix($.gk(C,'L'),c),q));
pp=((c)=>pop(c,q));
for(let $t101=0,$t102=n;$t101<$t102;$t101++){c=$t101;if($.t($.eq($.ix($.ix(FM,c),q),$.gk(p,'f')))){{const $t103=m,$t104=g(c);$.set($t103,$t104,$.iadd($.ix($t103,$t104),pp(c)));}
}
}
return [$.b_maxk(z,((c)=>[$.ix(m,g(c)),pp(c)])),q];
},['p'],false);
replaced=$.fn(function(R){let REP,size,p,q0,l,a,k,r,f,debt,goal,q,c,i,s,v,fam,dt,y,tries,seen,fr,got,nx,w,j,e,same;REP=$.D([]);
size=$.b_defaultdict($.b_list);
for(let $t105=$.it(X.POEM),$t106=0;$t106<$t105.length;$t106++){p=$t105[$t106];q0=$.ix(home(p),1);
for(let $t107=$.it($.gk(p,'lines')),$t108=0;$t108<$t107.length;$t108++){l=$t107[$t108];for(let $t109=$.it(l),$t110=0;$t110<$t109.length;$t110++){const $t111=$.u($t109[$t110]);a=$t111[0];k=$t111[1];r=$.m_setdefault(REP,[$.gk(p,'f'),a],$.D([['k',k],['q',q0],['m',$.D([])]]));
$.set(r,'q',$.min2($.gk(r,'q'),q0));
}
}
}
for(let $t112=$.it($.b_sorted($.m_items(REP),((x)=>[$.ix($.ix(x,0),0),$.ix($.ix(x,0),1)]),false)),$t113=0;$t113<$t112.length;$t113++){const $t114=$.u($t112[$t113]);const $t115=$.u($t114[0]);f=$t115[0];a=$t115[1];r=$t114[1];debt=0.0;
goal=$.mul($.m_uniform(R,0.05,0.5),$.b_sum((()=>{const $r=[];for(let $t116=0,$t117=n;$t116<$t117;$t116++){const c=$t116;$r.push($.eq($.ix(F,c),f));}return $r;})()));
if($.in(a,CON)){continue;
}
$.set(r,'h',$.b_defaultdict($.b_list));
for(let $t118=$.add($.gk(r,'q'),1),$t119=NQ;$t118<$t119;$t118++){q=$t118;for(let $t120=0,$t121=n;$t120<$t121;$t120++){c=$t120;for(let $t122=$.it($.b_range(0,$.b_len($.ix($.gk(C,'ch'),c)),2)),$t123=0;$t123<$t122.length;$t123++){i=$t122[$t123];if(($.t($.lt($.ix($.ix($.gk(C,'ch'),c),i),0))&&$.t($.eq($.ix($.ix($.gk(C,'ch'),c),(i+1)),q)))){s=$.sub((-1),$.ix($.ix($.gk(C,'ch'),c),i));
$.m_pop($.gk(r,'m'),c,null);
v=$.m_get($.gk(r,'m'),s);
if((v!=null)){$.set($.gk(r,'m'),c,v);
}
$.m_append($.ix($.gk(r,'h'),c),[q,v]);
}
}
}
fam=(()=>{const $r=[];for(let $t124=0,$t125=n;$t124<$t125;$t124++){const c=$t124;if($.t($.eq($.ix($.ix(FM,c),q),f))){$r.push(c);}}return $r;})();
if(!$.t(fam)){continue;
}
dt=$.sub($.ix(Y,q),$.ix(Y,(q-1)));
y=$.ix(Y,q);
debt=$.iadd(debt,$.div($.b_sum((()=>{const $r=[];for(let $t126=$.it(fam),$t127=0;$t127<$t126.length;$t127++){const c=$t126[$t127];if(!$.in(c,$.gk(r,'m'))){$r.push(V.odds($.gk(r,'k'),dt,$.ix($.ix(PACE,c),q)));}}return $r;})()),1000));
tries=0;
while(($.t($.ge(debt,goal))&&(tries<6)&&(()=>{for(let $t128=$.it(fam),$t129=0;$t129<$t128.length;$t129++){const c=$t128[$t129];if(!$.in(c,$.gk(r,'m')))return true;}return false;})())){tries=(tries+1);
s=$.m_choice(R,fam);
if($.t($.ge($.m_randrange(R,$.gk(SR.P,'TOP')),$.ix($.ix(PACE,s),q)))){continue;
}
seen=$.b_set([s]);
fr=[[s,1.0]];
got=[];
while($.t(fr)){nx=[];
for(let $t130=$.it(fr),$t131=0;$t131<$t130.length;$t131++){const $t132=$.u($t130[$t131]);c=$t132[0];w=$t132[1];$.m_append(got,c);
for(let $t133=$.it($.m_items($.ix(adj,c))),$t134=0;$t134<$t133.length;$t134++){const $t135=$.u($t133[$t134]);j=$t135[0];e=$t135[1];if(($.in(j,seen)||$.t($.ne($.ix($.ix(FM,j),q),f)))){continue;
}
same=$.eq(rle($.ix($.gk(C,'L'),c),q),rle($.ix($.gk(C,'L'),j),q));
if($.t($.lt($.m_random(R),$.mul($.mul($.mul($.min2(1.0,$.mul($.mul(reach(c,y),e),SPREAD)),($.t($.eq($.ix($.ix(own,c),q),$.ix($.ix(own,j),q)))?1:0.8)),($.t(same)?1:0.45)),w)))){$.m_add(seen,j);
$.m_append(nx,[j,$.mul(w,0.96)]);
}
}
}
fr=nx;
}
k=0;
for(let $t136=$.it(got),$t137=0;$t137<$t136.length;$t137++){c=$t136[$t137];if(!$.in(c,$.gk(r,'m'))){$.set($.gk(r,'m'),c,q);
$.m_append($.ix($.gk(r,'h'),c),[q,q]);
k=$.iadd(k,1);
}
}
debt=$.isub(debt,k);
goal=$.mul($.m_uniform(R,0.05,0.5),$.b_len(fam));
$.m_append($.ix(size,$.gk(r,'k')),k);
}
}
}
return REP;
},['R'],false);
gone=$.fn(function(REP,f,a,c,q,c0,q0){let k,v,w,x;if($.in(a,CON)){k=$.m_index(CON,a);
{const $t138=$.u(lexed(c,q,k));v=$t138[0];w=$t138[1];}
return ($.t($.eq(v,$.ix(lexed(c0,q0,k),0)))?null:$.max2(0,$.sub($.ix(Y,q),$.ix(Y,$.max2(w,q0)))));
}
x=null;
for(let $t139=$.it($.m_get($.gk($.ixt(REP,[f,a]),'h'),c,[])),$t140=0;$t140<$t139.length;$t140++){const $t141=$.u($t139[$t140]);k=$t141[0];v=$t141[1];if($.t($.le(k,q))){x=v;
}
}
return ((x!=null)?$.sub($.ix(Y,q),$.ix(Y,x)):null);
},['REP','f','a','c','q','c0','q0'],false);
refq=$.fn(function(c,q){let y,ch,ad,pr,z;y=$.ix(Y,q);
ch=$.ix($.gk(C,'ch'),c);
ad=$.add(XS.adopts(c,y),(()=>{const $r=[];for(let $t142=$.it($.b_range(0,$.b_len(ch),2)),$t143=0;$t143<$t142.length;$t143++){const k=$t142[$t143];if(($.t($.lt($.ix(ch,k),0))&&$.t($.le($.ix(ch,(k+1)),q)))){$r.push($.ix(Y,$.ix(ch,(k+1))));}}return $r;})());
pr=$.ix($.ix($.gk(H,'U'),6),c);
z=SR.ref_year(y,$.b_max(ad),($.t($.le(pr,y))?pr:null),$.ix($.gk(C,'rf'),c));
return $.b_maxk((()=>{const $r=[];for(let $t144=0,$t145=$.add(q,1);$t144<$t145;$t144++){const k=$t144;if($.t($.le($.ix(Y,k),z))){$r.push(k);}}return $r;})(),null,0);
},['c','q'],false);
forms=$.fn(function(p,c,q,c0,q0){let o,l,a,_,s,b,w,i,same,z;o=[];
for(let $t146=$.it($.gk(p,'lines')),$t147=0;$t147<$t146.length;$t147++){l=$t146[$t147];for(let $t148=$.it(l),$t149=0;$t149<$t148.length;$t149++){const $t150=$.u($t148[$t149]);a=$t150[0];_=$t150[1];if($.t($.eq($.gk(p,'f'),0))){s=hst(c,q);
if($.t($.lt(s,0))){return null;
}
b=$.ix(hsay(a,s),0);
$.m_append(o,[SR.segs(b),SR.segs(adapt(b))]);
}else {if($.in(a,X.SOUND)){w=rootw(c,q,$.add($.add(a,'~'),$.gk(p,'id')),[$.ix(X.SOUND,a),c0,q0]);
}else if($.in(a,CON)){i=$.m_index(CON,a);
same=$.eq($.ix(lexed(c,q,i),0),$.ix(lexed(c0,q0,i),0));
b=$.ix(basic(c0,q0),i);
z=basic(c,q);
w=($.t(z)?($.t(same)?$.ix(z,i):rootw(c,q,$.add($.add(a,'~'),$.gk(p,'id')),[b,c0,q0])):null);
}else {w=rootw(c,q,a);
}

if(!$.t(w)){return null;
}
$.m_append(o,$.mul([SR.segs(w)],2));
}
}
}
return o;
},['p','c','q','c0','q0'],false);
run=$.fn(function(REP){let ROWS,RI,OUT,HOME,p,c0,q0,f,W,old,s0,u0,_,nw,T,plan,i,b,j,l,cache,c,t,q,y,wr,s,u,a_,row,kin,now,v,lost,say,rq,then,ear,dr,ew,ep,rd_,k,ey,r0,fm,cr,z,d;let $t185;ROWS=[];
RI=$.D([]);
OUT=[];
HOME=[];
for(let $t151=$.it(X.POEM),$t152=0;$t152<$t151.length;$t152++){p=$t151[$t152];{const $t153=$.u(home(p));c0=$t153[0];q0=$t153[1];}
$.m_append(HOME,[c0,q0]);
f=$.gk(p,'f');
W=(()=>{const $r=[];for(let $t154=$.it($.gk(p,'lines')),$t155=0;$t155<$t154.length;$t155++){const l=$t154[$t155];for(let $t156=$.it(l),$t157=0;$t157<$t156.length;$t157++){const $t158=$.u($t156[$t157]);const a=$t158[0];const k=$t158[1];$r.push([a,k]);}}return $r;})();
old=forms(p,c0,q0,c0,q0);
{const $t159=$.u(XS.row(c0,$.ix(Y,q0)));s0=$t159[0];u0=$t159[1];_=$t159[2];}
nw=$.b_len(W);
T=[];
plan=$.m_get(p,$.gk(p,'kind'));
if(($.gk(p,'kind')==='beat')){i=0;
b=[];
for(let $t160=$.it($.gk(p,'lines')),$t161=0;$t161<$t160.length;$t161++){j=$t161;l=$t160[$t161];$.m_append(b,[$.b_list($.b_range(i,$.add(i,$.b_len(l)))),($.isi($.gk(p,'beat'),['int'])?$.gk(p,'beat'):$.ix($.gk(p,'beat'),j))]);
i=$.iadd(i,$.b_len(l));
}
plan=b;
}
if(($.gk(p,'kind')==='tone')){plan=(()=>{const $r=[];for(let $t162=$.it(W),$t163=0;$t163<$t162.length;$t163++){const i=$t163;const $t164=$.u($t162[$t163]);const a=$t164[0];const _=$t164[1];$r.push([i,$.eq($.at($.ix(HK,a),'mt'),1)]);}return $r;})();
}
if(($.gk(p,'kind')==='echo')){plan=(()=>{const $r=[];for(let $t165=$.it(W),$t166=0;$t166<$t165.length;$t166++){const i=$t166;const $t167=$.u($t165[$t166]);const a=$t167[0];const _=$t167[1];if($.in(a,X.SOUND)){$r.push(i);}}return $r;})();
}
if(($.gk(p,'kind')==='pun')){plan=(()=>{const $r=[];for(let $t168=$.it($.gk(p,'pun')),$t169=0;$t169<$t168.length;$t169++){const j=$t169;const $t170=$.u($t168[$t169]);const i=$t170[0];const _=$t170[1];$r.push([i,(nw+j)]);}return $r;})();
}
cache=$.D([]);
for(let $t171=0,$t172=n;$t171<$t172;$t171++){c=$t171;t=[];
for(let $t173=q0,$t174=NQ;$t173<$t174;$t173++){q=$t173;y=$.ix(Y,q);
wr=used(2,c,y);
{const $t175=$.u(XS.row(c,y));s=$t175[0];u=$t175[1];a_=$t175[2];}
row=null;
kin=$.eq($.ix($.ix(FM,c),q),f);
now=($.t(kin)?forms(p,c,q,c0,q0):null);
if((now==null)){if(((u0==='word')&&$.t(wr)&&$.t($.eq(s,s0))&&(u==='word'))){v=V.across('word');
row=$.add($.mul('1',nw),$.m_join('',(()=>{const $r=[];for(let $t176=$.it([0,$.fd(v,20),$.fd(v,20),0,0,0]),$t177=0;$t177<$t176.length;$t177++){const x=$t176[$t177];$r.push(String.fromCharCode($.add(40,x)));}return $r;})()));
}else if($.t(kin)){row=$.add($.mul('0',nw),$.m_join('',(()=>{const $r=[];for(let $t178=$.it([0,0,0,0,0,0]),$t179=0;$t179<$t178.length;$t179++){const x=$t178[$t179];$r.push(String.fromCharCode($.add(40,x)));}return $r;})()));
}else {row='';
}

}else {lost=(()=>{const $r=[];for(let $t180=$.it(W),$t181=0;$t181<$t180.length;$t181++){const $t182=$.u($t180[$t181]);const a=$t182[0];const _=$t182[1];$r.push(gone(REP,f,a,c,q,c0,q0));}return $r;})();
say=(()=>{const $r=[];for(let $t183=$.it(lost),$t184=0;$t184<$t183.length;$t184++){const x=$t183[$t184];$r.push((x==null));}return $r;})();
rq=($.t(wr)?refq(c,q):q);
then=($.t($t185=forms(p,c,rq,c0,q0))?$t185:now);
ear=(()=>{const $r=[];for(let $t186=0,$t187=nw;$t186<$t187;$t186++){const i=$t186;$r.push(V.hear($.ix($.ix(old,i),0),$.ix($.ix(now,i),0),$.ix(say,i)));}return $r;})();
dr=(()=>{const $r=[];for(let $t188=$.it(W),$t189=0;$t189<$t188.length;$t189++){const $t190=$.u($t188[$t189]);const a=$t190[0];const _=$t190[1];$r.push($.in(a,X.DRIFT));}return $r;})();
ew=(()=>{const $r=[];for(let $t191=$.it(W),$t192=0;$t192<$t191.length;$t192++){const i=$t192;const $t193=$.u($t191[$t192]);const a=$t193[0];const _=$t193[1];let $t194;$r.push(V.read('word',[a,$.ix($.ix(old,i),1)],[a,$.ix($.ix(then,i),1)],$.ix(say,i),$.ix(dr,i),($.t($t194=$.ix(lost,i))?$t194:0),$.ix($.ix(W,i),1)));}return $r;})();
ep=(()=>{const $r=[];for(let $t195=$.it(W),$t196=0;$t196<$t195.length;$t196++){const i=$t196;const $t197=$.u($t195[$t196]);const a=$t197[0];const _=$t197[1];$r.push(V.read('phone',[a,$.ix($.ix(old,i),1)],[a,$.ix($.ix(then,i),1)],$.ix(say,i)));}return $r;})();
rd_=((un)=>((un==='word')?ew:(()=>{const $r=[];for(let $t198=$.it(W),$t199=0;$t199<$t198.length;$t199++){const i=$t199;const $t200=$.u($t198[$t199]);const a=$t200[0];const _=$t200[1];$r.push(V.read(un,[a,$.ix($.ix(old,i),1)],[a,$.ix($.ix(then,i),1)],$.ix(say,i)));}return $r;})()));
k=1000;
ey=$.mul([0],nw);
if(($.t(wr)&&$.t($.eq(s,s0))&&$.eq((u0==='word'),(u==='word')))){ey=rd_(u0);
}else if(($.t(wr)&&$.t($.ne(s,s0)))){r0=($.t($.gt(a_,$.ix($.ix($.gk(H,'U'),2),c)))?XS.row(c,$.sub(a_,1)):null);
if(($.t(r0)&&$.t($.eq($.ix(r0,0),s0))&&$.t($.eq($.ix(r0,1),u0)))){ey=rd_(u0);
k=V.old_readers($.sub(y,a_));
}
}

fm=(()=>{const $r=[];for(let $t201=$.it(now),$t202=0;$t202<$t201.length;$t202++){const x=$t201[$t202];$r.push($.ix(x,0));}return $r;})();
if($.in($.gk(p,'kind'),['rhyme','head'])){cr=V.craft($.gk(p,'kind'),$.dm($.b_enumerate(fm)),plan);
}else if(($.gk(p,'kind')==='pun')){z=(()=>{const $r=$.D();for(let $t203=0,$t204=nw;$t203<$t204;$t203++){const i=$t203;$r.set(i,($.t($.ix(say,i))?$.ix(fm,i):null));}return $r;})();
for(let $t205=$.it($.gk(p,'pun')),$t206=0;$t206<$t205.length;$t206++){j=$t206;const $t207=$.u($t205[$t206]);i=$t207[0];b=$t207[1];$.set(z,(nw+j),SR.segs($.ix(hsay(b,hst(c,q)),0)));
}
cr=V.craft('pun',z,plan);
}else if(($.gk(p,'kind')==='beat')){cr=V.craft('beat',$.dm($.b_enumerate(fm)),plan);
}else if(($.gk(p,'kind')==='tone')){cr=V.craft('tone',(()=>{const $r=$.D();for(let $t208=$.it(W),$t209=0;$t209<$t208.length;$t209++){const i=$t209;const $t210=$.u($t208[$t209]);const a=$t210[0];const _=$t210[1];$r.set(i,flat(a,hst(c,q)));}return $r;})(),plan);
}else if(($.gk(p,'kind')==='pair')){cr=V.craft('pair',(()=>{const $r=$.D();for(let $t211=0,$t212=nw;$t211<$t212;$t211++){const i=$t211;$r.set(i,$.max2($.ix(ear,i),$.fd($.mul($.ix(ey,i),k),1000)));}return $r;})(),plan);
}else {cr=V.craft('echo',(()=>{const $r=$.D();for(let $t213=$.it(plan),$t214=0;$t214<$t213.length;$t214++){const i=$t213[$t214];$r.set(i,V.near($.ix($.ix(old,i),0),$.ix(fm,i)));}return $r;})(),plan);
}




d=((v)=>($.t($.ge(v,1000))?2:($.t(v)?1:0)));
row=($.m_join('',(()=>{const $r=[];for(let $t215=0,$t216=nw;$t215<$t216;$t215++){const i=$t215;$r.push(String.fromCharCode($.add($.add(48,($.t($.ix(say,i))?$.mul(d($.ix(ear,i)),4):12)),((!$.t($.ix(say,i))&&$.t($.ix(dr,i))&&(u0==='word')&&$.t($.eq(k,1000))&&$.t($.eq($.ix(ey,i),0))&&$.t(wr)&&$.t($.eq(s,s0)))?3:($.t(k)?d($.ix(ey,i)):0)))));}return $r;})())+$.m_join('',(()=>{const $r=[];for(let $t217=$.it([V.mean(ear),$.fd($.mul(V.mean(ey),k),1000),V.mean(ew),V.mean(ep),cr,($.t($.m_get(p,'rhyme'))?V.craft('rhyme',$.dm($.b_enumerate(fm)),$.gk(p,'rhyme')):0)]),$t218=0;$t218<$t217.length;$t218++){const x=$t217[$t218];$r.push(String.fromCharCode($.add(40,$.min2(50,$.fd(x,20)))));}return $r;})()));
}
if(!$.in(row,RI)){$.set(RI,row,$.b_len(ROWS));
$.m_append(ROWS,row);
}
if((!$.t(t)||$.t($.ne($.ix(t,(-1)),$.ix(RI,row))))){t=$.iadd(t,[q,$.ix(RI,row)]);
}
}
$.m_append(T,((()=>{for(let $t219=$.it($.sl(t,1,null,2)),$t220=0;$t220<$t219.length;$t220++){const i=$t219[$t220];if($.t($.ix(ROWS,i)))return true;}return false;})()?t:[]));
}
$.m_append(OUT,T);
}
return [OUT,ROWS,HOME];
},['REP'],false);
if((($X.main==='verse'?'__main__':'verse')==='__main__')){REP=replaced($.random.Random(((SEED*13)+5)));
{const $t221=$.u(run(REP));OUT=$t221[0];ROWS=$t221[1];HOME=$t221[2];}
chk=$.b_defaultdict($.b_list);
for(let $t222=$.it($.m_items(REP)),$t223=0;$t223<$t222.length;$t223++){const $t224=$.u($t222[$t223]);const $t225=$.u($t224[0]);f=$t225[0];a=$t225[1];r=$t224[1];if($.in(a,CON)){continue;
}
q1=$.b_max((()=>{const $r=[];for(let $t226=0,$t227=NQ;$t226<$t227;$t226++){const q=$t226;if($.t($.le($.ix(Y,q),$.min2(3000,$.add($.ix(Y,$.gk(r,'q')),1500))))){$r.push(q);}}return $r;})());
e=0;
fam=(()=>{const $r=[];for(let $t228=0,$t229=n;$t228<$t229;$t228++){const c=$t228;if(((()=>{for(let $t230=$.gk(r,'q'),$t231=$.add(q1,1);$t230<$t231;$t230++){const q=$t230;if(!$.t($.eq($.ix($.ix(FM,c),q),f)))return false;}return true;})()&&!(()=>{for(let $t232=$.it($.b_range(0,$.b_len($.ix($.gk(C,'ch'),c)),2)),$t233=0;$t233<$t232.length;$t233++){let $t234;const i=$t232[$t233];if(($.t($.le($.gk(r,'q'),($t234=$.ix($.ix($.gk(C,'ch'),c),(i+1)))))&&$.t($.le($t234,q1)))){if($.t($.lt($.ix($.ix($.gk(C,'ch'),c),i),0)))return true;}}return false;})())){$r.push(c);}}return $r;})();
if(!$.t(fam)){continue;
}
for(let $t235=$.it(fam),$t236=0;$t236<$t235.length;$t236++){c=$t235[$t236];k=1.0;
for(let $t237=$.add($.gk(r,'q'),1),$t238=$.add(q1,1);$t237<$t238;$t237++){q=$t237;k=$.imul(k,$.sub(1,$.div(V.odds($.gk(r,'k'),$.sub($.ix(Y,q),$.ix(Y,$.sub(q,1))),$.ix($.ix(PACE,c),q)),1000)));
}
e=$.iadd(e,$.sub(1,k));
}
$.m_append($.ix(chk,$.gk(r,'k')),[$.div(e,$.b_len(fam)),$.div($.b_sum((()=>{const $r=[];for(let $t239=$.it(fam),$t240=0;$t240<$t239.length;$t240++){const c=$t239[$t240];if($.t($.le($.m_get($.gk(r,'m'),c,999),q1))){$r.push(1);}}return $r;})()),$.b_len(fam))]);
}
undefined;
ST=[];
for(let $t241=$.it(X.POEM),$t242=0;$t242<$t241.length;$t242++){i=$t242;p=$t241[$t242];{const $t243=$.u($.ix(HOME,i));c0=$t243[0];q0=$t243[1];}
o=[];
{const $t244=$.u(XS.row(c0,$.ix(Y,q0)));s0=$t244[0];u0=$t244[1];_=$t244[2];}
undefined;
for(let $t245=q0,$t246=NQ;$t245<$t246;$t245++){q=$t245;z=(()=>{const $r=[];for(let $t247=0,$t248=n;$t247<$t248;$t247++){const c=$t247;if(($.t($.eq($.ix($.ix(FM,c),q),$.gk(p,'f')))&&$.t($.ix($.ix(OUT,i),c))&&$.t($.ge(rle($.ix($.ix(OUT,i),c),q),0))&&$.t($.ix(ROWS,rle($.ix($.ix(OUT,i),c),q))))){$r.push([pop(c,q),$.sl($.ix(ROWS,rle($.ix($.ix(OUT,i),c),q)),(-6),null,null)]);}}return $r;})();
t=$.b_sum((()=>{const $r=[];for(let $t249=$.it(z),$t250=0;$t250<$t249.length;$t250++){const $t251=$.u($t249[$t250]);const a=$t251[0];const _=$t251[1];$r.push(a);}return $r;})());
lv=((j,m)=>$.b_round($.div($.mul(100,$.b_sum((()=>{const $r=[];for(let $t252=$.it(z),$t253=0;$t253<$t252.length;$t253++){const $t254=$.u($t252[$t253]);const a=$t254[0];const r=$t254[1];if($.t($.ge((($.ix(r,j).charCodeAt(0)-40)*20),m))){$r.push(a);}}return $r;})())),t)));
$.m_append(o,[lv(0,500),lv(1,500),lv(2,500),lv(3,500),$.b_round($.div($.b_sum((()=>{const $r=[];for(let $t255=$.it(z),$t256=0;$t256<$t255.length;$t256++){const $t257=$.u($t255[$t256]);const a=$t257[0];const r=$t257[1];$r.push($.mul($.mul(a,($.ix(r,4).charCodeAt(0)-40)),2));}return $r;})()),t))]);
}
$.m_append(ST,o);
for(let $t258=$.it([0,300,600,1000,1500,2000,2500,3000]),$t259=0;$t259<$t258.length;$t259++){y=$t258[$t259];q=(()=>{for(let $t260=q0,$t261=NQ;$t260<$t261;$t260++){const q=$t260;if($.t($.ge($.ix(Y,q),$.add($.ix(Y,q0),y)))){return q;}}return null;})();
if(($.t(q)&&$.t($.le($.ix(Y,q),2030)))){undefined;
}
}
}
n0=$.b_len($.gk(J,'ch'));
F_=(()=>{const $r=$.D();for(let $t262=$.it(NEW),$t263=0;$t263<$t262.length;$t263++){const c=$t262[$t263];$r.set(c,[]);}return $r;})();
enc=((i)=>String.fromCharCode($.add($.add(40,i),($.t($.ge(i,52))?1:0))));
MX=[];
for(let $t264=$.it($.gk(J,'st')),$t265=0;$t265<$t264.length;$t265++){const $t266=$.u($t264[$t265]);mask=$t266[0];v=$t266[1];row='';
for(let $t267=$.it(NEW),$t268=0;$t268<$t267.length;$t268++){c=$t267[$t268];{const $t269=$.u(han.say($.ix(HK,c),mask,v));b=$t269[0];t=$t269[1];l=$t269[2];}
f=(''+$.fmt(l,'')+$.fmt(b,'')+'|'+$.fmt(t,''));
if(!$.in(f,$.ix(F_,c))){$.m_append($.ix(F_,c),f);
}
row=$.iadd(row,enc($.m_index($.ix(F_,c),f)));
}
$.m_append(MX,row);
}
RL=[];
KR=han.build($.b_sorted($.b_set($.m_join('',(()=>{const $r=[];for(let $t270=$.it(X.REAL),$t271=0;$t271<$t270.length;$t271++){const r=$t270[$t271];$r.push($.gk(r,'ch'));}return $r;})())),null,false));
for(let $t272=$.it(X.REAL),$t273=0;$t273<$t272.length;$t273++){r=$t272[$t273];o=[];
for(let $t274=$.it($.add($.add([['上古音',((k)=>($.t($.at(k,'o'))?$.add('*',$.ix(han.say(k,0,(-1)),0)):''))]],[['中古音',((k)=>$.add($.add($.at(k,'mi'),$.at(k,'mf')),$.at(k,'mc')))]]),(()=>{const $r=[];for(let $t276=$.it(han.VAR),$t277=0;$t277<$t276.length;$t277++){const i=$t277;const v=$t276[$t277];$r.push([$.ix(v,1),((i)=>((k)=>($.t($.ix($.at(k,'d'),i))?$.ix($.ix($.at(k,'d'),i),0):'')))(i)]);}return $r;})())),$t275=0;$t275<$t274.length;$t275++){const $t278=$.u($t274[$t275]);nm=$t278[0];fn=$t278[1];t=(()=>{const $r=[];for(let $t279=$.it($.gk(r,'ch')),$t280=0;$t280<$t279.length;$t280++){const c=$t279[$t280];$r.push($.m_replace(fn($.ix(KR,c)),'̯',''));}return $r;})();
if($.b_all(t)){$.m_append(o,[nm,t,$.b_int(($.b_len((()=>{const $r=$.b_set();for(let $t281=$.it(t),$t282=0;$t282<$t281.length;$t282++){const x=$t281[$t282];$r.add(V.tail(SR.segs(x)));}return $r;})())===1))]);
}
}
$.m_append(RL,$.D([['n',$.gk(r,'n')],['t',$.gk(r,'t')],['line',$.gk(r,'line')],['ch',$.gk(r,'ch')],['r',o]]));
undefined;
}
PL=[];
for(let $t283=$.it(X.POEM),$t284=0;$t284<$t283.length;$t284++){i=$t284;p=$t283[$t284];{const $t285=$.u($.ix(HOME,i));c0=$t285[0];q0=$t285[1];}
g=$.b_defaultdict($.b_list);
q1=$.b_max((()=>{const $r=[];for(let $t286=0,$t287=NQ;$t286<$t287;$t286++){const q=$t286;if($.t($.le($.ix(Y,q),($.t($.eq($.gk(p,'f'),0))?1825:1082)))){$r.push(q);}}return $r;})());
for(let $t288=0,$t289=n;$t288<$t289;$t288++){c=$t288;if(($.t($.ne($.ix($.ix(FM,c),q1),$.gk(p,'f')))||$.t($.eq(c,c0)))){continue;
}
if($.t($.eq($.gk(p,'f'),0))){h=hst(c,q1);
v=($.t($.ge(h,0))?$.ix($.ix($.gk(J,'st'),h),1):(-1));
if($.t($.ge(v,0))){$.m_append($.ix(g,$.ix($.ix(han.VAR,v),1)),[pop(c,q1),c]);
}
}else {$.m_append($.ix(g,rle($.ix($.gk(C,'L'),c),q1)),[pop(c,q1),c]);
}
}
z=(()=>{const $r=[];for(let $t290=$.it($.m_items(g)),$t291=0;$t291<$t290.length;$t291++){const $t292=$.u($t290[$t291]);const k=$t292[0];const v=$t292[1];$r.push([k,$.ix($.b_max(v),1),$.b_sum((()=>{const $r=[];for(let $t293=$.it(v),$t294=0;$t294<$t293.length;$t294++){const $t295=$.u($t293[$t294]);const a=$t295[0];const _=$t295[1];$r.push(a);}return $r;})())]);}return $r;})();
$.m_sort(z,((x)=>$.neg($.ix(x,2))));
$.m_append(PL,$.add([[c0,'寫詩的地方']],(()=>{const $r=[];for(let $t296=$.it($.sl(z,null,($.t($.eq($.gk(p,'f'),0))?7:4),null)),$t297=0;$t297<$t296.length;$t297++){const $t298=$.u($t296[$t297]);const k=$t298[0];const c=$t298[1];const _=$t298[2];$r.push([c,($.t($.eq($.gk(p,'f'),0))?$.add('後來說',k):'')]);}return $r;})()));
}
BR=[];
for(let $t299=$.it(X.POEM),$t300=0;$t300<$t299.length;$t300++){i=$t300;p=$t299[$t300];{const $t301=$.u($.ix(HOME,i));c0=$t301[0];q0=$t301[1];}
g_=((q)=>$.ix(ROWS,rle($.ix($.ix(OUT,i),c0),q)));
v=(()=>{const $r=[];for(let $t302=q0,$t303=NQ;$t302<$t303;$t302++){const q=$t302;if($.t($.le($.ix(Y,q),2026))){$r.push([$.ix(Y,q),($.t(g_(q))?(($.ix(g_(q),(-2)).charCodeAt(0)-40)*2):0)]);}}return $r;})();
$.m_append(BR,[(()=>{for(let $t304=$.it(v),$t305=0;$t305<$t304.length;$t305++){const $t306=$.u($t304[$t305]);const y=$t306[0];const x=$t306[1];if($.t($.lt(x,90))){return y;}}return null;})(),(()=>{for(let $t307=$.it(v),$t308=0;$t308<$t307.length;$t308++){const $t309=$.u($t307[$t308]);const y=$t309[0];const x=$t309[1];if($.t($.lt(x,40))){return y;}}return null;})()]);
undefined;
}
out=$.D([['place',PL],['broke',BR],['chk',(()=>{const $r=$.D();for(let $t310=$.it($.m_items(chk)),$t311=0;$t311<$t310.length;$t311++){const $t312=$.u($t310[$t311]);const k=$t312[0];const v=$t312[1];$r.set(k,[$.b_round($.div($.mul(100,$.b_sum((()=>{const $r=[];for(let $t313=$.it(v),$t314=0;$t314<$t313.length;$t314++){const $t315=$.u($t313[$t314]);const a=$t315[0];const _=$t315[1];$r.push(a);}return $r;})())),$.b_len(v))),$.b_round($.div($.mul(100,$.b_sum((()=>{const $r=[];for(let $t316=$.it(v),$t317=0;$t317<$t316.length;$t317++){const $t318=$.u($t316[$t317]);const _=$t318[0];const b=$t318[1];$r.push(b);}return $r;})())),$.b_len(v))),$.b_len(v)]);}return $r;})()],['h',$.D([['ch',$.m_join('',NEW)],['f',(()=>{const $r=[];for(let $t319=$.it(NEW),$t320=0;$t320<$t319.length;$t320++){const c=$t319[$t320];$r.push($.ix(F_,c));}return $r;})()],['m',MX],['oc',(()=>{const $r=[];for(let $t321=$.it(NEW),$t322=0;$t322<$t321.length;$t322++){const c=$t321[$t322];$r.push(($.t($.at($.ix(HK,c),'o'))?$.gk($.at($.ix(HK,c),'o'),'raw'):''));}return $r;})()],['mc',(()=>{const $r=[];for(let $t323=$.it(NEW),$t324=0;$t324<$t323.length;$t324++){const c=$t323[$t324];$r.push($.m_replace($.at($.ix(HK,c),'mraw'),'͡',''));}return $r;})()],['d',(()=>{const $r=[];for(let $t325=$.it(NEW),$t326=0;$t326<$t325.length;$t326++){const c=$t325[$t326];$r.push((()=>{const $r=[];for(let $t327=$.it($.at($.ix(HK,c),'d')),$t328=0;$t328<$t327.length;$t328++){const x=$t327[$t328];$r.push(($.t(x)?$.ix(x,0):''));}return $r;})());}return $r;})()]])],['poem',(()=>{const $r=[];for(let $t329=$.it(X.POEM),$t330=0;$t330<$t329.length;$t330++){const i=$t330;const p=$t329[$t330];$r.push($.D([['id',$.gk(p,'id')],['n',$.gk(p,'n')],['f',$.gk(p,'f')],['y',$.ix(Y,$.ix($.ix(HOME,i),1))],['c',$.ix($.ix(HOME,i),0)],['q',$.ix($.ix(HOME,i),1)],['k',$.gk(p,'kind')],['l',(()=>{const $r=[];for(let $t331=$.it($.gk(p,'lines')),$t332=0;$t332<$t331.length;$t332++){const l=$t331[$t332];$r.push($.b_len(l));}return $r;})()],['w',(()=>{const $r=[];for(let $t333=$.it($.gk(p,'lines')),$t334=0;$t334<$t333.length;$t334++){const l=$t333[$t334];for(let $t335=$.it(l),$t336=0;$t336<$t335.length;$t336++){const $t337=$.u($t335[$t336]);const a=$t337[0];const _=$t337[1];$r.push(a);}}return $r;})()],['t',(()=>{const $r=[];for(let $t338=$.it($.gk(p,'lines')),$t339=0;$t339<$t338.length;$t339++){const l=$t338[$t339];for(let $t340=$.it(l),$t341=0;$t341<$t340.length;$t341++){const $t342=$.u($t340[$t341]);const _=$t342[0];const k=$t342[1];$r.push(k);}}return $r;})()],['say',$.gk(p,'say')],['g',($.in($.gk(p,'kind'),['rhyme','head','pun','pair','beat'])?$.m_get(p,$.gk(p,'kind')):null)],['r',$.m_get(p,'rhyme')]]));}return $r;})()],['snd',X.SOUND],['syn',X.SYN],['drift',X.DRIFT],['row',ROWS],['at',OUT],['words',(()=>{const $r=$.D();for(let $t343=$.it($.m_items(V.WORDS)),$t344=0;$t344<$t343.length;$t344++){const $t345=$.u($t343[$t344]);const k=$t345[0];const v=$t345[1];$r.set(k,$.b_list(v));}return $r;})()],['kind',(()=>{const $r=$.D();for(let $t346=$.it($.m_items(V.VERSE)),$t347=0;$t347<$t346.length;$t347++){const $t348=$.u($t346[$t347]);const k=$t348[0];const v=$t348[1];$r.set(k,$.b_list(v));}return $r;})()],['lev',(()=>{const $r=[];for(let $t349=$.it(V.LEVELS),$t350=0;$t350<$t349.length;$t350++){const $t351=$.u($t349[$t350]);const _=$t351[0];const b=$t351[1];$r.push(b);}return $r;})()],['P',V.P],['stat',ST],['real',RL]]);
if(!$.t($X.env.get('DRY'))){$X.jdump(out,$X.open($.add(P_,'verse.json'),'w'));
undefined;
}
}
};
MODS['words']=($X,$)=>{'use strict';let HERE_,P_,rd,D,H,C,J,M,P,n,Y,NQ,F,RX,memo,app,rt,rootw;
$X.exp('words',{HERE_:[()=>HERE_,$v=>{HERE_=$v}],P_:[()=>P_,$v=>{P_=$v}],rd:[()=>rd,$v=>{rd=$v}],D:[()=>D,$v=>{D=$v}],H:[()=>H,$v=>{H=$v}],C:[()=>C,$v=>{C=$v}],J:[()=>J,$v=>{J=$v}],M:[()=>M,$v=>{M=$v}],P:[()=>P,$v=>{P=$v}],n:[()=>n,$v=>{n=$v}],Y:[()=>Y,$v=>{Y=$v}],NQ:[()=>NQ,$v=>{NQ=$v}],F:[()=>F,$v=>{F=$v}],RX:[()=>RX,$v=>{RX=$v}],memo:[()=>memo,$v=>{memo=$v}],app:[()=>app,$v=>{app=$v}],rt:[()=>rt,$v=>{rt=$v}],rootw:[()=>rootw,$v=>{rootw=$v}]});

HERE_=$X.dirname($X.abspath('/words.py'));

P_=$X.env.get('PAGE','../page/');
rd=((f)=>$X.jload($X.open($.add(P_,f),'r')));
{const $t1=$.u($.b_map(rd,['world.json','history.json','culture.json','han.json','marks.json']));D=$t1[0];H=$t1[1];C=$t1[2];J=$t1[3];M=$t1[4];}
P=$.gk(D,'P');
n=$.b_len(P);
Y=$.gk(H,'Y');
NQ=$.b_len(Y);
F=$.gk(C,'F');
RX=(()=>{const $r=[];for(let $t2=$.it($.gk(C,'rule')),$t3=0;$t3<$t2.length;$t3++){const $t4=$.u($t2[$t3]);const a=$t4[0];const b=$t4[1];$r.push([$.re.compile(a),$.re.sub('\\$(\\d)','\\\\\\1',b),((a==='l'||a==='h')?0:1)]);}return $r;})();
memo=$.D([]);
app=$.fn(function(w,r){let k,a,b,z,v;k=$.add(w,$.b_str(r));
if(!$.in(k,memo)){{const $t5=$.u($.ix(RX,r));a=$t5[0];b=$t5[1];z=$t5[2];}
v=$.re.sub('([aiueo])\\1+','\\1',$.m_sub(a,b,w,z));
$.set(memo,k,((($.b_len(v)<2)||!$.t($.re.search('[aiueo]',v))||($.b_len(v)>8))?w:v));
}
return $.ix(memo,k);
},['w','r'],false);
rt=$.D([]);
rootw=$.fn(function(c,q,k,base=null){let R_,key,v,q0,a,i;let $t6;R_=$.m_setdefault(rt,k,$.D([]));
key=$.add($.mul(c,NQ),q);
if($.in(key,R_)){return $.ix(R_,key);
}
v=($.t(base)?$.ix(base,0):($.t($t6=$.m_get($.ix($.gk(M,'root'),$.ix(F,c)),k))?$t6:null));
q0=($.t(base)?$.ix(base,2):(-1));
a=$.ix($.gk(C,'ch'),c);
for(let $t7=$.it($.b_range(0,$.b_len(a),2)),$t8=0;$t8<$t7.length;$t8++){i=$t7[$t8];if($.t($.gt($.ix(a,(i+1)),q))){break;
}
if($.t($.lt($.ix(a,i),0))){v=((!$.t(base)||$.t($.gt($.ix(a,(i+1)),q0)))?rootw($.sub((-1),$.ix(a,i)),$.ix(a,(i+1)),k,base):v);
}else if(($.t($.lt($.ix(a,i),100))&&$.t(v)&&$.t($.gt($.ix(a,(i+1)),q0)))){v=app(v,$.ix(a,i));
}

}
$.set(R_,key,v);
return v;
},['c','q','k','base'],false);
};
MODS['poems']=($X,$)=>{'use strict';let w,B,D,O,E,K,KIND,h,SOUND,POEM,SYN,DRIFT,REAL;
$X.exp('poems',{w:[()=>w,$v=>{w=$v}],B:[()=>B,$v=>{B=$v}],D:[()=>D,$v=>{D=$v}],O:[()=>O,$v=>{O=$v}],E:[()=>E,$v=>{E=$v}],K:[()=>K,$v=>{K=$v}],KIND:[()=>KIND,$v=>{KIND=$v}],h:[()=>h,$v=>{h=$v}],SOUND:[()=>SOUND,$v=>{SOUND=$v}],POEM:[()=>POEM,$v=>{POEM=$v}],SYN:[()=>SYN,$v=>{SYN=$v}],DRIFT:[()=>DRIFT,$v=>{DRIFT=$v}],REAL:[()=>REAL,$v=>{REAL=$v}]});
w=$.fn(function(s,k){return $.b_list($.b_zip(s,k));
},['s','k'],false);
{const $t1='base',$t2='daily',$t3='plain',$t4='echo',$t5='book';B=$t1;D=$t2;O=$t3;E=$t4;K=$t5;}
KIND=$.D([['b','base'],['d','daily'],['o','plain'],['e','echo'],['k','book']]);
h=$.fn(function(s,k){return (()=>{const $r=[];for(let $t6=$.it($.b_zip(s,k)),$t7=0;$t7<$t6.length;$t7++){const $t8=$.u($t6[$t7]);const a=$t8[0];const x=$t8[1];$r.push([a,$.ix(KIND,x)]);}return $r;})();
},['s','k'],false);
SOUND=$.D([['嘶','siriri'],['咕','kolkol'],['噹','dandan'],['咚','tutut']]);
POEM=[$.D([['id','n'],['n','南林'],['f',0],['y',(-800)],['kind','rhyme'],['lines',[h('日出于南','ddko'),h('鹿走高林','oddo'),h('河上有風','dbbd'),h('不知我心','bdbd')]],['rhyme',[[3,7,11,15]]],['say',['太陽從南邊升起，','鹿跑進高高的樹林。','河上起了風，','沒有人知道我的心。']]]),$.D([['id','l'],['n','採蓮'],['f',0],['y',480],['kind','pun'],['lines',[h('湖中採蓮去','obood'),h('手冷不言苦','dobko'),h('一絲長一里','bodbo'),h('都寄江南浦','oodok')]],['rhyme',[[9,19]]],['pun',[[3,'憐'],[11,'思']]],['say',['到湖裡採蓮（憐）去，','手凍了也不說苦。','一根絲（思）長一里，','都寄到江南的水邊。']]]),$.D([['id','h'],['n','寒江'],['f',0],['y',720],['kind','tone'],['lines',[h('月落寒江白','ddkdd'),h('舟橫沙上石','koobd'),h('山中無故人','dbkkd'),h('唯有東歸客','kbokk')]],['rhyme',[[4,9,19]]],['say',['月亮落下，冷冷的江水發白，','船橫在沙岸的石頭邊。','山裡沒有老朋友，','只有往東邊回家的旅人。']]]),$.D([['id','m'],['n','狗眼裡的火'],['f',1],['y',(-320)],['kind','head'],['lines',[h('火目犬','ddd'),h('草首鹿','doo'),h('雁河田','odd'),h('崖女城','odo')]],['head',[[0,1,2,3,4],[6,7,8,9,10,11]]],['say',['火映在狗的眼裡，','草高過鹿的頭。','雁飛過河邊的田，','崖上的女子望著城。']]]),$.D([['id','p'],['n','原上的巢'],['f',2],['y',620],['kind','rhyme'],['lines',[h('雲雨河','ddd'),h('橋人路','odd'),h('月母火','ddd'),h('鳥巢原','doo')]],['rhyme',[[2,8],[5,11]]],['say',['雲把雨帶到河，','橋上的人上了路。','月亮上來，母親點起火，','鳥的巢在遠遠的原上。']]]),$.D([['id','g'],['n','留一盞火'],['f',3],['y',(-50)],['kind','beat'],['lines',[h('日水河山','dddd'),h('月犬人門','dddo'),h('草羊手心','dodd'),h('母火路雲雨','ddddd')]],['beat',8],['say',['太陽從水裡起，照著河和山。','月亮下，狗和人都在門邊。','草裡有羊，手放在心上，','母親留一盞火，路上有雲有雨。']]]),$.D([['id','s'],['n','日在山上'],['f',4],['y',(-500)],['kind','pair'],['lines',[h('日山月水','dddd'),h('手穗足石','dodd'),h('火屋羊門','ddoo'),h('口人心母','dddd')]],['pair',[[0,2],[1,3],[4,6],[5,7],[8,10],[9,11],[12,14],[13,15]]],['say',['太陽在山上，月亮在水中。','手裡有穗，腳下有石。','屋裡有火，門外有羊。','話給人，心給母親。']]]),$.D([['id','t'],['n','月下的鹿'],['f',5],['y',670],['kind','beat'],['lines',[h('月鹿','do'),h('鳥木路雨','dddd'),h('口心','dd'),h('山犬水火','dddd'),h('母手穗','ddo')]],['beat',[5,7,5,7,7]],['say',['月下的鹿，','樹上的鳥看路上的雨。','話到了嘴邊，還在心裡。','山裡的狗守著水邊的火，','母親手裡有穗。']]]),$.D([['id','k'],['n','山上的風'],['f',6],['y',790],['kind','echo'],['lines',[h('嘶山雲','edd'),h('咕水石','edd'),h('噹鐘羊','eoo'),h('咚心母','edd')]],['say',['嘶哩哩，山上的雲。','咕嚕嚕，石頭間的水。','噹噹，羊身上的鈴。','咚咚，母親的心跳。']]])];
SYN=$.D([['出','出來'],['于','在'],['走','跑'],['林','樹林'],['知','曉得'],['月','月亮'],['落','掉'],['寒','冷'],['江','河'],['舟','船'],['石','石頭'],['中','裡面'],['無','沒有'],['故','舊'],['唯','只'],['東','東邊'],['南','南邊'],['歸','回'],['客','客人'],['採','摘'],['蓮','荷花'],['去','離開'],['言','說'],['浦','水邊'],['都','全'],['寄','送'],['我','儂']]);
DRIFT=$.D([['走','今天是慢慢走，當年是跑'],['去','今天是前往，當年是離開'],['故','今天多半當「所以」，這裡是「舊」']]);
REAL=[$.D([['n','《詩經．燕燕》'],['t','約前 700 年'],['line','下上其音…遠送于南…實勞我心'],['ch','音南心']]),$.D([['n','《詩經．關雎》'],['t','約前 700 年'],['line','左右采之…琴瑟友之'],['ch','采友']]),$.D([['n','李白〈玉階怨〉'],['t','約 740 年'],['line','夜久侵羅襪…玲瓏望秋月'],['ch','襪月']]),$.D([['n','杜牧〈山行〉'],['t','約 840 年'],['line','遠上寒山石徑斜…白雲生處有人家…霜葉紅於二月花'],['ch','斜家花']])];
};
MODS['dent']=($X,$)=>{'use strict';let X,d2,lift,Dent,moves,read,load,trade;
$X.exp('dent',{X:[()=>X,$v=>{X=$v}],d2:[()=>d2,$v=>{d2=$v}],lift:[()=>lift,$v=>{lift=$v}],Dent:[()=>Dent,$v=>{Dent=$v}],moves:[()=>moves,$v=>{moves=$v}],read:[()=>read,$v=>{read=$v}],load:[()=>load,$v=>{load=$v}],trade:[()=>trade,$v=>{trade=$v}]});
X=$X.imp('disaster_rules_candidate');
d2=((s,i)=>(((($.ix(s,i).charCodeAt(0)-35)*90)+$.ix(s,$.add(i,1)).charCodeAt(0))-35));
lift=$.fn(function(q,y){let n,lo,hi,m,a,u,b,v;n=Math.floor($.b_len(q)/4);
if(!(n!==0)){return 1000;
}
{const $t1=0,$t2=n;lo=$t1;hi=$t2;}
while((lo<hi)){m=Math.floor((lo+hi)/2);
if($.t($.le($.sub(d2(q,(4*m)),4000),y))){lo=(m+1);
}else {hi=m;
}
}
if(!(lo!==0)){return d2(q,2);
}
a=$.sub(d2(q,((4*lo)-4)),4000);
u=d2(q,((4*lo)-2));
if((lo===n)){return u;
}
b=$.sub(d2(q,(4*lo)),4000);
v=d2(q,((4*lo)+2));
return $.add(u,$.fd($.mul($.sub(v,u),$.sub(y,a)),$.sub(b,a)));
},['q','y'],false);
{class Dent$c{constructor(J){const s=this;let f;f=((A)=>(()=>{const $r=[];for(let $t3=$.it(A),$t4=0;$t4<$t3.length;$t4++){const a=$t3[$t4];$r.push((()=>{const $r=[];for(let $t5=$.it($.b_range(0,$.b_len(a),5)),$t6=0;$t6<$t5.length;$t6++){const i=$t5[$t6];$r.push([$.sub(d2(a,i),4000),d2(a,(i+2)),(($.ix(a,(i+4)).charCodeAt(0)-35)*100)]);}return $r;})());}return $r;})());
s.ms=f($.gk(J,'ms'));
s.ts=f($.m_get(J,'ts',[]));
s.cl=$.m_get(J,'cl');
}
_at(a,y,f){let lo,hi,m,y0,v,l;{const $t7=0,$t8=$.b_len(a);lo=$t7;hi=$t8;}
while((lo<hi)){m=Math.floor((lo+hi)/2);
if($.t($.le($.ix($.ix(a,m),0),y))){lo=(m+1);
}else {hi=m;
}
}
if(!(lo!==0)){return 1000;
}
{const $t9=$.u($.ix(a,(lo-1)));y0=$t9[0];v=$t9[1];l=$t9[2];}
return f(v,$.mul($.fd($.sub(y,y0),5),5),l);
}
at(c,y){const s=this;let v;v=s._at($.ix($.at(s,'ms'),c),y,X.heal);
return ($.t($.at(s,'cl'))?$.fd($.mul(v,lift($.ix($.at(s,'cl'),c),y)),1000):v);
}
trade(c,y){const s=this;return ($.t($.at(s,'ts'))?s._at($.ix($.at(s,'ts'),c),y,X.mend):1000);
}
}$.fn(Dent$c.prototype._at,['a','y','f'],false);$.fn(Dent$c.prototype.at,['c','y'],false);$.fn(Dent$c.prototype.trade,['c','y'],false);Dent=(...a)=>new Dent$c(...a);}
moves=$.fn(function(J){let a;a=$.gk(J,'mv');
return (()=>{const $r=[];for(let $t10=$.it($.b_range(0,$.b_len(a),10)),$t11=0;$t11<$t10.length;$t11++){const i=$t10[$t11];$r.push([$.sub(d2(a,i),4000),d2(a,(i+2)),d2(a,(i+4)),d2(a,(i+6)),d2(a,(i+8))]);}return $r;})();
},['J'],false);
read=$.fn(function(P_){let json,os,f;
f=$.add(P_,'disaster.json');
return (($.t($X.env.get('NODZ'))||!$.t($X.exists(f)))?null:$X.jload($X.open(f,'r')));
},['P_'],false);
load=$.fn(function(P_){let J,D;J=read(P_);
if(!$.t(J)){return [((c,y)=>1.0),[]];
}
D=Dent(J);
return [((c,y)=>$.div(D.at(c,y),1000)),moves(J)];
},['P_'],false);
trade=$.fn(function(P_){let J,D;J=read(P_);
if((!$.t(J)||!$.t($.m_get(J,'ts')))){return ((c,y)=>1.0);
}
D=Dent(J);
return ((c,y)=>$.div(D.trade(c,y),1000));
},['P_'],false);
};
MODS['disaster_rules_candidate']=($X,$)=>{'use strict';let P,KINDS,GUARDS,QUAKE_DEAD,DROWN,LAST,WORTH,lg,ramp,shake,rupture,runup,surge,ash,chill,dry,guard,crush,drown,gale,blaze,breach,sick,fade,store,haul,hunger,leads,follow,swarm,outage,damage,levee,toll,shelter,heal,CUT,cut,mend,income,purse,relief,anger,calm,topple,ruin,Book,audit;
$X.exp('disaster_rules_candidate',{P:[()=>P,$v=>{P=$v}],KINDS:[()=>KINDS,$v=>{KINDS=$v}],GUARDS:[()=>GUARDS,$v=>{GUARDS=$v}],QUAKE_DEAD:[()=>QUAKE_DEAD,$v=>{QUAKE_DEAD=$v}],DROWN:[()=>DROWN,$v=>{DROWN=$v}],LAST:[()=>LAST,$v=>{LAST=$v}],WORTH:[()=>WORTH,$v=>{WORTH=$v}],lg:[()=>lg,$v=>{lg=$v}],ramp:[()=>ramp,$v=>{ramp=$v}],shake:[()=>shake,$v=>{shake=$v}],rupture:[()=>rupture,$v=>{rupture=$v}],runup:[()=>runup,$v=>{runup=$v}],surge:[()=>surge,$v=>{surge=$v}],ash:[()=>ash,$v=>{ash=$v}],chill:[()=>chill,$v=>{chill=$v}],dry:[()=>dry,$v=>{dry=$v}],guard:[()=>guard,$v=>{guard=$v}],crush:[()=>crush,$v=>{crush=$v}],drown:[()=>drown,$v=>{drown=$v}],gale:[()=>gale,$v=>{gale=$v}],blaze:[()=>blaze,$v=>{blaze=$v}],breach:[()=>breach,$v=>{breach=$v}],sick:[()=>sick,$v=>{sick=$v}],fade:[()=>fade,$v=>{fade=$v}],store:[()=>store,$v=>{store=$v}],haul:[()=>haul,$v=>{haul=$v}],hunger:[()=>hunger,$v=>{hunger=$v}],leads:[()=>leads,$v=>{leads=$v}],follow:[()=>follow,$v=>{follow=$v}],swarm:[()=>swarm,$v=>{swarm=$v}],outage:[()=>outage,$v=>{outage=$v}],damage:[()=>damage,$v=>{damage=$v}],levee:[()=>levee,$v=>{levee=$v}],toll:[()=>toll,$v=>{toll=$v}],shelter:[()=>shelter,$v=>{shelter=$v}],heal:[()=>heal,$v=>{heal=$v}],CUT:[()=>CUT,$v=>{CUT=$v}],cut:[()=>cut,$v=>{cut=$v}],mend:[()=>mend,$v=>{mend=$v}],income:[()=>income,$v=>{income=$v}],purse:[()=>purse,$v=>{purse=$v}],relief:[()=>relief,$v=>{relief=$v}],anger:[()=>anger,$v=>{anger=$v}],calm:[()=>calm,$v=>{calm=$v}],topple:[()=>topple,$v=>{topple=$v}],ruin:[()=>ruin,$v=>{ruin=$v}],Book:[()=>Book,$v=>{Book=$v}],audit:[()=>audit,$v=>{audit=$v}]});

P=$.D([['GEN',30],['HEAL',90],['HEAL_HUB',45],['MOUTH',5],['RUSH',350],['STARVE',60],['LEAN',130],['EDGE',200],['WORST',220],['FLEE',90],['BACK',600],['ROOM',30],['IMMUNE',700],['FADE',60],['WARM',70],['COLD',1400],['PLOUGH',4000],['REBUILD',50],['KEEP',1000],['MEND',20],['MEND_HUB',8],['NEED',930],['POT',2500],['DEBT',1500],['GRAIN',5],['REACH',120],['NEGLECT',1500],['TRUST',860],['AGE',800],['SPARK',4000],['RUST',60],['ANGER',250]]);
KINDS=$.D([['quake',['地震','地底的岩層忽然錯開',['mag'],[]]],['wave',['海嘯','海底一震，海水整片推上岸',['mag'],['quake','erupt']]],['slide',['山崩堵河','山坡垮下來堵住河，水積滿以後一次衝開',['days'],['quake']]],['erupt',['火山','地底的岩漿衝了出來',['vei'],[]]],['cold',['寒年','火山灰遮住太陽，夏天不暖，雨也少',['years'],['erupt']]],['storm',['颱風','海上的大風雨撲上岸，海水跟著漲',['wind'],[]]],['flood',['洪水','河水漫過堤防',['size'],['slide','storm']]],['drought',['乾旱','該下的雨沒有下',['years'],[]]],['locust',['蝗災','乾掉的河灘孵出蝗蟲',['years'],['drought','flood']]],['plague',['瘟疫','病跟著人和貨走',['fresh'],['drought','flood','cold']]],['fire',['大火','房子連著燒',['share'],['quake']]],['solar',['太陽風暴','太陽噴出的氣流打亂了地球的磁場',['force'],[]]]]);
GUARDS=$.D([['hut',['茅屋和帳篷，倒了也壓不死多少人',null,$.D([['quake',200],['fire',500]])]],['brick',['磚瓦房，倒下來很要命','brick',$.D([['quake',1000],['fire',1000]])]],['earth',['夯土牆和窯洞，屋頂又厚又重，一塌就整個埋住','earth',$.D([['quake',4000],['fire',500]])]],['wood',['木頭和竹子的房子，搖了會晃，不容易整片壓下來','wood',$.D([['quake',200],['fire',1000]])]],['concrete',['鋼骨水泥，可是沒照耐震的規矩蓋','frame',$.D([['quake',60],['fire',350]])]],['code',['房子照耐震的規矩蓋','net',$.D([['quake',30],['fire',60]])]],['dyke',['修堤、挖水道','water',$.D([['flood',700],['storm',850]])]],['dam',['水庫和水文站','electric',$.D([['flood',100]])]],['radio',['廣播叫大家先走','electric',$.D([['storm',800],['wave',600],['erupt',100]])]],['alarm',['衛星看著，警報傳到每個人手上','net',$.D([['storm',40],['wave',150],['erupt',20],['flood',20],['fire',40]])]],['isolate',['外來的船和人先隔離四十天','ship',$.D([['plague',800]])]],['sewer',['自來水和下水道','steam',$.D([['plague',250]])]],['vaccine',['疫苗和抗生素','electric',$.D([['plague',25]])]],['gene',['幾週就做得出新疫苗','net',$.D([['plague',6]])]]]);
QUAKE_DEAD=[0,0,0,0,0,0,0,5,150,2200,10000,22000,32000];
DROWN=[0,0,0,60,160,400,1000,2500,6200,15600,30000,35000];
LAST=[0,1000,1800,2400,2800,3100,3300,3400];
WORTH=[[null,60],['brick',300],['ship',450],['steam',900],['electric',2600],['net',5200]];
lg=$.fn(function(n){let b,x,r,s,_;if($.t($.le(n,0))){throw new Error('要大於零');
}
b=$.sub(n.bit_length(),1);
x=$.shr($.shl(n,20),b);
{const $t1=$.mul($.mul(b,1000),1024),$t2=(512*1000);r=$t1;s=$t2;}
for(let $t3=0,$t4=10;$t3<$t4;$t3++){_=$t3;x=$.shr($.mul(x,x),20);
if($.t($.ge(x,$.shl(2,20)))){x=$.shr(x,1);
r=$.iadd(r,s);
}
s=Math.floor(s/2);
}
return $.fd(r,1024);
},['n'],false);
ramp=$.fn(function(t,x,unit=100){let i,f;if($.t($.le(x,0))){return $.ix(t,0);
}
{const $t5=$.u($.b_divmod(x,unit));i=$t5[0];f=$t5[1];}
return ($.t($.ge(i,($.b_len(t)-1)))?$.ix(t,(-1)):$.add($.ix(t,i),$.fd($.mul($.sub($.ix(t,$.add(i,1)),$.ix(t,i)),f),unit)));
},['t','x','unit'],false);
shake=$.fn(function(mag10,km){return $.max2(0,$.min2(1200,$.sub($.add($.mul(13,mag10),536),$.fd($.mul(6931,lg($.add($.mul(km,km),225))),100000))));
},['mag10','km'],false);
rupture=$.fn(function(mag10){let t,a,b;t=$.D([[60,12],[65,25],[70,49],[75,97],[80,190],[85,375],[90,740]]);
a=$.max2(60,$.min2(90,$.mul($.fd(mag10,5),5)));
b=$.min2(90,$.add(a,5));
return $.add($.ix(t,a),$.fd($.mul($.sub($.ix(t,b),$.ix(t,a)),$.max2(0,$.min2(5,$.sub(mag10,a)))),5));
},['mag10'],false);
runup=$.fn(function(mag10,km){let top;if($.t($.lt(mag10,75))){return 0;
}
top=$.add(300,$.mul($.sub(mag10,75),110));
return ($.t($.le(km,3000))?$.fd($.mul(top,250),$.add(250,$.max2(0,km))):0);
},['mag10','km'],false);
surge=$.fn(function(wind,shelf,tide=0){let a;a=$.fd($.mul($.max2(0,$.sub(wind,30)),$.add(1000,$.mul(2,shelf))),470);
return ($.t(a)?$.max2(0,$.add(a,tide)):0);
},['wind','shelf','tide'],false);
ash=$.fn(function(vei,km){let r;r=$.m_get($.D([[5,12],[6,30],[7,80]]),vei,0);
return ((!$.t(r)||$.t($.ge(km,$.mul(r,4))))?0:($.t($.le(km,$.fd(r,2)))?1000:$.fd($.mul(1000,$.pow($.sub($.mul(r,4),km),2)),$.pow($.sub($.mul(r,4),$.fd(r,2)),2))));
},['vei','km'],false);
chill=$.fn(function(vei,north){return $.fd($.mul($.m_get($.D([[6,100],[7,280]]),vei,0),$.add(300,north)),1000);
},['vei','north'],false);
dry=$.fn(function(size,core,rain){let weak;weak=($.t($.ge(rain,400))?$.sub(1000,rain):$.add(500,$.fd(rain,4)));
return $.min2(950,$.fd($.mul($.fd($.mul($.ix($.D([[1,640],[2,800],[3,930]]),size),core),1000),$.add(520,weak)),1000));
},['size','core','rain'],false);
guard=$.fn(function(kind,tech){let best,how,k,_,need,eff;{const $t6=1000,$t7=null;best=$t6;how=$t7;}
for(let $t8=$.it($.m_items(GUARDS)),$t9=0;$t9<$t8.length;$t9++){const $t10=$.u($t8[$t9]);k=$t10[0];const $t11=$.u($t10[1]);_=$t11[0];need=$t11[1];eff=$t11[2];if(($.in(kind,eff)&&((need==null)||$.in(need,tech)))){if(((kind==='quake'||kind==='fire')||$.t($.le($.ix(eff,kind),best)))){{const $t12=$.ix(eff,kind),$t13=k;best=$t12;how=$t13;}
}
}
}
return [best,how];
},['kind','tech'],false);
crush=$.fn(function(level,tech){return $.fd($.mul(ramp(QUAKE_DEAD,level),$.ix(guard('quake',tech),0)),1000);
},['level','tech'],false);
drown=$.fn(function(cm,low,tech,kind='storm'){let a;a=((kind==='wave')?$.fd($.max2(0,$.min2(40000,$.mul($.sub(cm,200),60))),14):ramp(DROWN,cm));
return $.fd($.mul($.fd($.mul(a,low),1000),$.ix(guard(kind,tech),0)),1000);
},['cm','low','tech','kind'],false);
gale=$.fn(function(wind,tech){return $.fd($.mul($.fd($.mul($.max2(0,$.sub(wind,50)),3),10),$.ix(guard('storm',tech),0)),1000);
},['wind','tech'],false);
blaze=$.fn(function(level,town,tech){return $.fd($.mul($.fd($.mul($.mul($.max2(0,$.sub(level,700)),30),town),1000),$.ix(guard('fire',tech),0)),1000);
},['level','town','tech'],false);
breach=$.fn(function(size,plain,tech){return $.fd($.mul($.fd($.mul($.ix($.D([[1,570],[2,2140],[3,12900]]),size),plain),1000),$.ix(guard('flood',tech),0)),1000);
},['size','plain','tech'],false);
sick=$.fn(function(fresh,luck,immune,tech){let base;base=($.t(fresh)?40000:4000);
return $.fd($.mul($.fd($.mul($.fd($.mul(base,luck),1000),$.sub(1000,immune)),1000),$.ix(guard('plague',tech),0)),1000);
},['fresh','luck','immune','tech'],false);
fade=$.fn(function(immune,years){return ($.t($.lt(years,$.gk(P,'FADE')))?$.fd($.mul(immune,1000),$.max2(1000,$.add(1000,$.fd($.mul(1000,years),$.gk(P,'FADE'))))):fade($.fd(immune,2),$.sub(years,$.gk(P,'FADE'))));
},['immune','years'],false);
store=$.fn(function(tech,state,league){let s,t,v;s=((50+($.in('water',tech)?30:0))+($.t(league)?30:0));
if(($.t(state)&&$.in('write',tech))){s=$.max2(s,(120+($.in('paper',tech)?40:0)));
}
for(let $t14=$.it([['steam',180],['electric',500],['net',1000]]),$t15=0;$t15<$t14.length;$t15++){const $t16=$.u($t14[$t15]);t=$t16[0];v=$t16[1];if($.in(t,tech)){s=v;
}
}
return s;
},['tech','state','league'],false);
haul=$.fn(function(loads,people,tech,safe,aid=0){let rush;rush=$.mul($.mul($.mul($.gk(P,'RUSH'),($.in('rail',tech)?2:1)),($.in('electric',tech)?8:1)),($.in('net',tech)?5:1));
return $.min2(1000,$.add($.fd($.mul($.fd($.fd($.mul($.mul(loads,rush),2),$.gk(P,'MOUTH')),$.max2(1,people)),safe),1000),aid));
},['loads','people','tech','safe','aid'],false);
hunger=$.fn(function(lost,years,kept,brought){let short$,dead;short$=$.max2(0,$.sub($.fd($.mul($.max2(0,$.sub(lost,brought)),$.ix(LAST,$.min2(7,years))),1000),kept));
dead=$.min2($.gk(P,'WORST'),$.add($.fd($.mul($.mul($.gk(P,'STARVE'),short$),short$),1000000),$.fd($.mul($.gk(P,'LEAN'),$.max2(0,$.sub(short$,$.gk(P,'EDGE')))),1000)));
return [short$,$.mul(dead,100),$.min2(300,$.fd($.mul($.gk(P,'FLEE'),short$),1000))];
},['lost','years','kept','brought'],false);
leads=$.fn(function(kind,cause){return ($.t(cause)?$.in(cause,$.ix($.ix(KINDS,kind),3)):(!$.t($.ix($.ix(KINDS,kind),3))||(kind==='flood'||kind==='plague')));
},['kind','cause'],false);
follow=$.fn(function(kind){const a=$.tk();let o;o=[];
if((kind==='quake')){if(($.t($.m_get(a,'sea'))&&$.t($.ge($.m_get(a,'mag',0),78))&&$.t($.le($.m_get(a,'depth',99),50)))){$.m_append(o,'wave');
}
if(($.t($.ge($.m_get(a,'mag',0),72))&&$.t($.ge($.m_get(a,'steep',0),10))&&$.t($.m_get(a,'river')))){$.m_append(o,'slide');
}
if(($.t($.ge($.m_get(a,'level',0),850))&&$.in('brick',$.m_get(a,'tech',[])))){$.m_append(o,'fire');
}
}else if((kind==='erupt')){if(($.t($.m_get(a,'sea'))&&$.t($.ge($.m_get(a,'vei',0),6)))){$.m_append(o,'wave');
}
if($.t($.ge($.m_get(a,'vei',0),6))){$.m_append(o,'cold');
}
}else if(((kind==='drought'||kind==='flood')&&$.t($.m_get(a,'marsh'))&&$.t($.ge($.m_get(a,'years',1),((kind==='drought')?2:1))))){$.m_append(o,'locust');
}


return o;
},['kind'],true);
swarm=$.fn(function(years){return $.min2(500,$.add(180,$.mul(110,years)));
},['years'],false);
outage=$.fn(function(level,tech){if(!$.in('electric',tech)){return 0;
}
return $.fd($.mul(level,($.in('net',tech)?20:45)),1000);
},['level','tech'],false);
damage=$.fn(function(level,tech){let w,t,v;w=60;
for(let $t17=$.it(WORTH),$t18=0;$t18<$t17.length;$t18++){const $t19=$.u($t17[$t18]);t=$t19[0];v=$t19[1];if(((t==null)||$.in(t,tech))){w=v;
}
}
return $.fd($.mul(w,level),1000);
},['level','tech'],false);
levee=$.fn(function(size,silt,plough,order=1000){let a;a=$.fd($.mul($.ix($.ix($.D([[1,[40,80,220]],[2,[2,4,9]],[3,[0,2,5]]]),size),$.sub(silt,1)),$.add(1000,$.fd($.mul($.fd($.mul($.gk(P,'PLOUGH'),plough),1000),silt),3))),1000);
return $.fd($.mul(a,$.add(1000,$.fd($.mul($.gk(P,'NEGLECT'),$.sub(1000,order)),1000))),1000);
},['size','silt','plough','order'],false);
toll=$.fn(function(people,parts){let left,o,k,v,d;{const $t20=people,$t21=$.D([]);left=$t20;o=$t21;}
for(let $t22=$.it(parts),$t23=0;$t23<$t22.length;$t23++){const $t24=$.u($t22[$t23]);k=$t24[0];v=$t24[1];d=$.min2(left,$.fd($.mul(left,v),100000));
$.set(o,k,$.add($.m_get(o,k,0),d));
left=$.isub(left,d);
}
return [left,o];
},['people','parts'],false);
shelter=$.fn(function(people,rooms){let o,left,k,r,t;{const $t25=$.D([]),$t26=people;o=$t25;left=$t26;}
for(let $t27=$.it(rooms),$t28=0;$t28<$t27.length;$t28++){const $t29=$.u($t27[$t28]);k=$t29[0];r=$t29[1];t=$.min2(left,$.max2(0,r));
if($.t(t)){$.set(o,k,$.add($.m_get(o,k,0),t));
left=$.isub(left,t);
}
}
return [o,left];
},['people','rooms'],false);
heal=$.fn(function(size,years,links,slow=null,fast=null){let tau,gap,_;let $t32,$t33;if(($.t($.eq(size,1000))||$.t($.le(years,0)))){return size;
}
{const $t30=($.t($t32=slow)?$t32:$.gk(P,'HEAL')),$t31=($.t($t33=fast)?$t33:$.gk(P,'HEAL_HUB'));slow=$t30;fast=$t31;}
tau=$.sub(slow,$.fd($.mul($.sub(slow,fast),$.min2(1000,links)),1000));
gap=$.sub(1000,size);
for(let $t34=0,$t35=$.fd(years,5);$t34<$t35;$t34++){_=$t34;gap=($.t($.gt(gap,0))?$.fd($.mul(gap,tau),$.add(tau,5)):$.neg($.fd($.mul($.neg(gap),tau),$.add(tau,5))));
}
return $.sub(1000,gap);
},['size','years','links','slow','fast'],false);
CUT=$.D([['quake',800],['wave',900],['slide',1000],['erupt',900],['cold',350],['storm',800],['flood',900],['drought',450],['locust',300],['plague',1000],['fire',700],['solar',800]]);
cut=$.fn(function(kind,hard){return $.min2(900,$.fd($.mul($.max2(0,hard),$.ix(CUT,kind)),1000));
},['kind','hard'],false);
mend=$.fn(function(size,years,links){return heal(size,years,links,$.gk(P,'MEND'),$.gk(P,'MEND_HUB'));
},['size','years','links'],false);
income=$.fn(function(people,usual,trade){return $.fd($.mul($.fd($.mul(1000,people),$.max2(1,usual)),$.add(600,$.fd($.mul(400,trade),1000))),1000);
},['people','usual','trade'],false);
purse=$.fn(function(pot,got,years){return $.max2($.neg($.gk(P,'DEBT')),$.min2($.gk(P,'POT'),$.add(pot,$.mul($.sub(got,$.gk(P,'NEED')),years))));
},['pot','got','years'],false);
relief=$.fn(function(pot,order,want){let cost,share;if(($.t($.le(want,0))||$.t($.le(pot,0))||$.t($.lt(order,300)))){return [0,0];
}
cost=$.mul(want,$.gk(P,'GRAIN'));
share=$.min2(1000,$.fd($.mul(pot,1000),cost));
return [share,$.fd($.mul(cost,share),1000)];
},['pot','order','want'],false);
anger=$.fn(function(dead,unfed){return $.min2(450,$.add($.mul(dead,3),$.fd(unfed,2)));
},['dead','unfed'],false);
calm=$.fn(function(order,age,pot,tax=1000){let aim,d;aim=$.sub($.sub($.sub($.gk(P,'TRUST'),$.min2(250,$.fd($.mul(age,$.gk(P,'AGE')),1000))),($.t($.lt(pot,0))?$.min2(200,$.fd($.neg(pot),5)):0)),$.fd($.sub(tax,1000),4));
d=$.sub($.max2(50,$.min2(1000,aim)),order);
return $.add(order,($.t($.ge(d,0))?$.fd(d,8):$.neg($.fd($.neg(d),8))));
},['order','age','pot','tax'],false);
topple=$.fn(function(order,age,modern=false){let a;a=$.add($.add($.gk(P,'SPARK'),$.mul($.gk(P,'RUST'),$.min2(400,age))),$.fd($.mul($.pow($.sub(1000,order),2),$.gk(P,'ANGER')),1000));
return ($.t(modern)?$.fd(a,2):a);
},['order','age','modern'],false);
ruin=$.fn(function(order,luck){let gap;if($.t($.ge(order,550))){return [$.mod(luck,4),$.mod(luck,20),850];
}
gap=$.sub(550,order);
return [$.add(5,$.mul($.fd($.mul(gap,$.add(200,luck)),30000),5)),$.add(30,$.fd($.mul(gap,$.add(300,luck)),2000)),$.sub(700,$.fd($.mul(gap,6),10))];
},['order','luck'],false);
{class Book$c{constructor(){const self=this;self.seen=$.D([]);
}
post(event,place,dead){const self=this;let k;k=[event,place];
if($.in(k,$.at(self,'seen'))){if($.t($.ne($.ix($.at(self,'seen'),k),dead))){throw new Error('同一場災害、同一個地方，人數對不上');
}
return 0;
}
$.set($.at(self,'seen'),k,dead);
return dead;
}
}$.fn(Book$c.prototype.post,['event','place','dead'],false);Book=(...a)=>new Book$c(...a);}
audit=$.fn(function(log){let bad,i,e,p,c,before,dead,gone,stay;bad=[];
for(let $t36=$.it(log),$t37=0;$t37<$t36.length;$t37++){i=$t37;e=$t36[$t37];if(!$.in($.gk(e,'kind'),KINDS)){$.m_append(bad,[i,'不認得的災害']);
continue;
}
if((()=>{for(let $t38=$.it($.ix($.ix(KINDS,$.gk(e,'kind')),2)),$t39=0;$t39<$t38.length;$t39++){const k=$t38[$t39];if(($.m_get($.m_get(e,'ref',$.D([])),k)==null))return true;}return false;})()){$.m_append(bad,[i,'沒有憑據']);
}
p=$.m_get(e,'from');
if((p!=null)){if((!($.t($.le(0,p))&&$.t($.lt(p,i)))||$.t($.gt($.gk($.ix(log,p),'year'),$.gk(e,'year'))))){$.m_append(bad,[i,'原因在後面']);
}else if(!$.t(leads($.gk(e,'kind'),$.gk($.ix(log,p),'kind')))){$.m_append(bad,[i,'這種災害不會引發它']);
}

}else if(!$.t(leads($.gk(e,'kind'),null))){$.m_append(bad,[i,'沒有原因']);
}

for(let $t40=$.it($.m_get(e,'hit',[])),$t41=0;$t41<$t40.length;$t41++){const $t42=$.u($t40[$t41]);c=$t42[0];before=$t42[1];dead=$t42[2];gone=$t42[3];stay=$t42[4];if(($.t($.ne(before,$.add($.add(dead,gone),stay)))||$.t($.lt($.b_min([dead,gone,stay]),0)))){$.m_append(bad,[i,'人數沒有對上']);
}
}
}
return bad;
},['log'],false);
};
MODS['script_rules_candidate']=($X,$)=>{'use strict';let FORMAT,UNITS,DIRS,P,VOW,MOD,AFF,SKIP,KINDS,spread,_scale,crowd,pace,fade,speak,segs,is_v,project,dist,gap,ref_year,readable,echo,ambiguity,CF,VF,near,_borrow,encode,_part,adopt_unit,signs_needed,learn_months,literacy,decipher,cells,apart,length,complexity,thin,compress,step,KEYS,LAYOUTS,_text,_optional,validate,digest,load_order,f,p,e,w,x;
$X.exp('script_rules_candidate',{FORMAT:[()=>FORMAT,$v=>{FORMAT=$v}],UNITS:[()=>UNITS,$v=>{UNITS=$v}],DIRS:[()=>DIRS,$v=>{DIRS=$v}],P:[()=>P,$v=>{P=$v}],VOW:[()=>VOW,$v=>{VOW=$v}],MOD:[()=>MOD,$v=>{MOD=$v}],AFF:[()=>AFF,$v=>{AFF=$v}],SKIP:[()=>SKIP,$v=>{SKIP=$v}],KINDS:[()=>KINDS,$v=>{KINDS=$v}],spread:[()=>spread,$v=>{spread=$v}],_scale:[()=>_scale,$v=>{_scale=$v}],crowd:[()=>crowd,$v=>{crowd=$v}],pace:[()=>pace,$v=>{pace=$v}],fade:[()=>fade,$v=>{fade=$v}],speak:[()=>speak,$v=>{speak=$v}],segs:[()=>segs,$v=>{segs=$v}],is_v:[()=>is_v,$v=>{is_v=$v}],project:[()=>project,$v=>{project=$v}],dist:[()=>dist,$v=>{dist=$v}],gap:[()=>gap,$v=>{gap=$v}],ref_year:[()=>ref_year,$v=>{ref_year=$v}],readable:[()=>readable,$v=>{readable=$v}],echo:[()=>echo,$v=>{echo=$v}],ambiguity:[()=>ambiguity,$v=>{ambiguity=$v}],CF:[()=>CF,$v=>{CF=$v}],VF:[()=>VF,$v=>{VF=$v}],near:[()=>near,$v=>{near=$v}],_borrow:[()=>_borrow,$v=>{_borrow=$v}],encode:[()=>encode,$v=>{encode=$v}],_part:[()=>_part,$v=>{_part=$v}],adopt_unit:[()=>adopt_unit,$v=>{adopt_unit=$v}],signs_needed:[()=>signs_needed,$v=>{signs_needed=$v}],learn_months:[()=>learn_months,$v=>{learn_months=$v}],literacy:[()=>literacy,$v=>{literacy=$v}],decipher:[()=>decipher,$v=>{decipher=$v}],cells:[()=>cells,$v=>{cells=$v}],apart:[()=>apart,$v=>{apart=$v}],length:[()=>length,$v=>{length=$v}],complexity:[()=>complexity,$v=>{complexity=$v}],thin:[()=>thin,$v=>{thin=$v}],compress:[()=>compress,$v=>{compress=$v}],step:[()=>step,$v=>{step=$v}],KEYS:[()=>KEYS,$v=>{KEYS=$v}],LAYOUTS:[()=>LAYOUTS,$v=>{LAYOUTS=$v}],_text:[()=>_text,$v=>{_text=$v}],_optional:[()=>_optional,$v=>{_optional=$v}],validate:[()=>validate,$v=>{validate=$v}],digest:[()=>digest,$v=>{digest=$v}],load_order:[()=>load_order,$v=>{load_order=$v}],f:[()=>f,$v=>{f=$v}],p:[()=>p,$v=>{p=$v}],e:[()=>e,$v=>{e=$v}],w:[()=>w,$v=>{w=$v}],x:[()=>x,$v=>{x=$v}]});




FORMAT='script-pack-v1';
UNITS=['word','syllable','abugida','consonant','phone','feature'];
DIRS=['ltr','rtl','ttb'];
P=$.D([['LAG',150],['REFORM',350],['SCHOOL',300],['LOAN',340],['COMPOUND',3],['REBUS',250],['AMBIG',100],['PRESS',170],['KEEP',4],['LOSS',30],['WORDS',2000],['CROWD',10000],['GROW',1223],['TOP',2830],['LOW',320],['FADE',920]]);
VOW='aiueoɑɐæəɛɪɨɯɔɒœøɤɵʊʌʏyɿʅãõĩũẽ';
MOD='ʰʷˤːˑ˞';
AFF=['tɕ','dʑ','ts','dz','tʃ','dʒ','ʈʂ','ɖʐ','tʂ','dʐ'];
SKIP='˥˦˧˨˩*?.- ';
KINDS=['弱化','強化','脫落','增音','合併','顎化','清濁','元音移動','聲調'];
spread=$.fn(function(reach,road,same_realm,same_speech){return $.fd($.mul($.fd($.mul($.fd($.mul($.add(reach,100),$.add(600,$.fd($.mul(road,4),10))),1000),($.t(same_realm)?1000:860)),1000),($.t(same_speech)?1000:550)),1000);
},['reach','road','same_realm','same_speech'],false);
_scale=$.fn(function(n,per){let b,r;{const $t1=$.gk(P,'CROWD'),$t2=1000;b=$t1;r=$t2;}
n=$.max2(1,n);
while($.t($.ge(n,$.mul(2,b)))){r=$.fd($.mul(r,per),1000);
n=$.fd(n,2);
}
while($.t($.lt(n,b))){n=$.imul(n,2);
r=$.fd($.mul(r,1000),per);
}
return $.add(r,$.fd($.mul($.mul(r,$.sub(per,1000)),$.sub(n,b)),$.mul(b,1000)));
},['n','per'],false);
crowd=$.fn(function(people){return $.b_sum((()=>{const $r=[];for(let $t3=$.it(people),$t4=0;$t4<$t3.length;$t4++){const $t5=$.u($t3[$t4]);const n=$t5[0];const w=$t5[1];$r.push($.fd($.mul(n,w),1000));}return $r;})());
},['people'],false);
pace=$.fn(function(n){return $.max2($.gk(P,'LOW'),$.min2($.gk(P,'TOP'),_scale(n,$.gk(P,'GROW'))));
},['n'],false);
fade=$.fn(function(n){return $.max2(620,$.min2(1610,_scale(n,$.gk(P,'FADE'))));
},['n'],false);
speak=$.fn(function(form,laws){let a,b,every,v;for(let $t6=$.it(laws),$t7=0;$t7<$t6.length;$t7++){const $t8=$.u($t6[$t7]);a=$t8[0];b=$t8[1];every=$t8[2];v=$.re.sub(a,$.re.sub('\\$(\\d)','\\\\\\1',b),form,($.t(every)?0:1));
form=($.t(v)?v:form);
}
return form;
},['form','laws'],false);
segs=$.fn(function(s){let out,i,c;{const $t9=[],$t10=0;out=$t9;i=$t10;}
while((i<$.b_len(s))){c=$.ix(s,i);
if(($.in(c,SKIP)||($.le('一',c)&&$.le(c,'鿿')))){i=(i+1);
continue;
}
if(((($.le('̀',c)&&$.le(c,'ͯ'))||$.in(c,MOD))&&$.t(out))){{const $t11=out,$t12=(-1);$.set($t11,$t12,$.iadd($.ix($t11,$t12),c));}
i=(i+1);
continue;
}
if($.in($.sl(s,i,(i+2),null),AFF)){$.m_append(out,$.sl(s,i,(i+2),null));
i=(i+2);
continue;
}
$.m_append(out,c);
i=(i+1);
}
return out;
},['s'],false);
is_v=$.fn(function(g){return (($.in($.ix(g,0),VOW)&&($.ix(g,0)!=='y'))||$.in('̩',g));
},['g'],false);
project=$.fn(function(unit,lex,gs){let out,c,g;if((unit==='word')){return [lex];
}
if((unit==='consonant')){return (()=>{const $r=[];for(let $t13=$.it(gs),$t14=0;$t14<$t13.length;$t14++){const g=$t13[$t14];if(!$.t(is_v(g))){$r.push(g);}}return $r;})();
}
if((unit==='syllable')){{const $t15=[],$t16='';out=$t15;c=$t16;}
for(let $t17=$.it(gs),$t18=0;$t18<$t17.length;$t18++){g=$t17[$t18];if($.t(is_v(g))){$.m_append(out,$.add(c,g));
c='';
}else {if($.t(c)){$.m_append(out,c);
}
c=g;
}
}
return $.add(out,($.t(c)?[c]:[]));
}
return $.b_list(gs);
},['unit','lex','gs'],false);
dist=$.fn(function(a,b){let p,i,x,q,j,y;if($.t($.eq(a,b))){return 0;
}
p=$.b_list($.b_range(($.b_len(b)+1)));
for(let $t19=$.it($.b_enumerate(a,1)),$t20=0;$t20<$t19.length;$t20++){const $t21=$.u($t19[$t20]);i=$t21[0];x=$t21[1];q=[i];
for(let $t22=$.it($.b_enumerate(b,1)),$t23=0;$t23<$t22.length;$t23++){const $t24=$.u($t22[$t23]);j=$t24[0];y=$t24[1];$.m_append(q,$.b_min([$.add($.ix(p,j),1),$.add($.ix(q,(j-1)),1),$.add($.ix(p,(j-1)),$.ne(x,y))]));
}
p=q;
}
return $.fd($.mul($.ix(p,(-1)),1000),Math.max($.b_len(a),$.b_len(b),1));
},['a','b'],false);
gap=$.fn(function(unit,old,new$){if(!$.t(new$)){return 0;
}
return $.fd($.b_sum((()=>{const $r=[];for(let $t25=$.it($.b_zip(old,new$)),$t26=0;$t26<$t25.length;$t26++){const $t27=$.u($t25[$t26]);const a=$t27[0];const b=$t27[1];$r.push(dist(project(unit,...$.it(a)),project(unit,...$.it(b))));}return $r;})()),$.b_len(new$));
},['unit','old','new'],false);
ref_year=(($t28)=>$.fn(function(year,adopt,press=null,reforms=$t28){let drift;drift=$.sub((((press==null)||$.t($.lt(year,press)))?year:press),$.gk(P,'LAG'));
return $.min2(year,$.b_max($.add([adopt,drift],(()=>{const $r=[];for(let $t29=$.it(reforms),$t30=0;$t30<$t29.length;$t30++){const r=$t29[$t30];if($.t($.le(r,year))){$r.push(r);}}return $r;})())));
},['year','adopt','press','reforms'],false))([]);
readable=$.fn(function(unit_a,unit_b,text,home){return ($.t($.eq(unit_a,unit_b))?$.sub(1000,gap(unit_a,text,home)):0);
},['unit_a','unit_b','text','home'],false);
echo=$.fn(function(pairs){return ($.t(pairs)?$.fd($.b_sum((()=>{const $r=[];for(let $t31=$.it(pairs),$t32=0;$t32<$t31.length;$t32++){const $t33=$.u($t31[$t32]);const a=$t33[0];const b=$t33[1];$r.push($.sub(1000,dist(a,b)));}return $r;})()),$.b_len(pairs)):0);
},['pairs'],false);
ambiguity=$.fn(function(unit,words){let a,b;a=(()=>{const $r=$.b_set();for(let $t34=$.it(words),$t35=0;$t35<$t34.length;$t35++){const $t36=$.u($t34[$t35]);const _=$t36[0];const g=$t36[1];$r.add($.m_join('|',g));}return $r;})();
b=(()=>{const $r=$.b_set();for(let $t37=$.it(words),$t38=0;$t38<$t37.length;$t38++){const $t39=$.u($t37[$t38]);const l=$t39[0];const g=$t39[1];$r.add($.m_join('|',project(unit,l,g)));}return $r;})();
return (($.t(a)&&(unit!=='word'))?Math.floor((($.b_len(a)-$.b_len(b))*1000)/$.b_len(a)):0);
},['unit','words'],false);
CF=$.D([['p',[0,0,0]],['b',[0,1,0]],['m',[0,1,2]],['w',[0,1,4]],['f',[0,0,1]],['v',[0,1,1]],['t',[1,0,0]],['d',[1,1,0]],['n',[1,1,2]],['s',[1,0,1]],['z',[1,1,1]],['l',[1,1,3]],['r',[1,1,3]],['y',[2,1,4]],['k',[3,0,0]],['g',[3,1,0]],['ŋ',[3,1,2]],['x',[3,0,1]],['h',[4,0,1]]]);
VF=$.D([['i',[0,0]],['e',[1,0]],['a',[2,1]],['o',[1,2]],['u',[0,2]]]);
near=$.fn(function(a,b){let x,y;if($.t($.eq(a,b))){return 0;
}
{const $t40=$.m_get(CF,$.ix(a,0)),$t41=$.m_get(CF,$.ix(b,0));x=$t40;y=$t41;}
if(($.t(x)&&$.t(y))){return $.add($.add($.add($.mul(2,$.b_abs($.sub($.ix(x,0),$.ix(y,0)))),($.t($.eq($.ix(x,2),$.ix(y,2)))?0:4)),$.b_abs($.sub($.ix(x,1),$.ix(y,1)))),1);
}
{const $t42=$.m_get(VF,$.ix(a,0)),$t43=$.m_get(VF,$.ix(b,0));x=$t42;y=$t43;}
if(($.t(x)&&$.t(y))){return $.add($.add($.mul(2,$.b_abs($.sub($.ix(x,0),$.ix(y,0)))),$.mul(2,$.b_abs($.sub($.ix(x,1),$.ix(y,1))))),1);
}
return 99;
},['a','b'],false);
_borrow=$.fn(function(want,have,need){let pick,k,rivals,clash;if($.in(want,have)){return [want,0];
}
if(!$.t(have)){return ['',0];
}
pick=((w)=>$.b_mink(have,((k)=>[near(w,k),k])));
k=pick(want);
if($.t($.gt(near(want,k),90))){return ['',0];
}
rivals=(()=>{const $r=[];for(let $t44=$.it(need),$t45=0;$t45<$t44.length;$t45++){const w=$t44[$t45];if((!$.in(w,have)&&$.t($.le(near(w,pick(w)),90))&&$.t($.eq(pick(w),k)))){$r.push(w);}}return $r;})();
clash=($.in(k,need)||($.b_len(rivals)>1));
return [k,($.t(clash)?($.in(want,rivals)?$.add($.m_index(rivals,want),1):1):0)];
},['want','have','need'],false);
encode=(($t46)=>$.fn(function(pack,words,need=$t46,stage=5){let u,S,out,lex,gs,cls,rd,c,snd,sem,C,V,_,_c,g,k,m,i,j,v,vm,y,A,far;let $t60;{const $t47=$.gk(pack,'unit'),$t48=$.gk(pack,'signs');u=$t47;S=$t48;}
need=((u!=='word')?$.b_sorted($.or($.b_set(need),(()=>{const $r=$.b_set();for(let $t49=$.it(words),$t50=0;$t50<$t49.length;$t50++){const w=$t49[$t50];for(let $t51=$.it($.ix(w,1)),$t52=0;$t52<$t51.length;$t52++){const g=$t51[$t52];$r.add(g);}}return $r;})()),null,false):[]);
out=[];
if((u==='word')){for(let $t53=$.it(words),$t54=0;$t54<$t53.length;$t54++){const $t55=$.u($t53[$t54]);lex=$t55[0];gs=$t55[1];cls=$t55[2];if($.in(lex,S)){$.m_append(out,[lex,0,'','',0]);
continue;
}
rd=$.m_get(pack,'reads',$.D([]));
c=($.t(gs)?$.b_sorted((()=>{const $r=[];for(let $t56=$.it(S),$t57=0;$t57<$t56.length;$t57++){const k=$t56[$t57];if($.in(k,rd)){$r.push([dist(segs($.ix(rd,k)),$.b_list(gs)),k]);}}return $r;})(),null,false):[]);
c=(()=>{const $r=[];for(let $t58=$.it(c),$t59=0;$t59<$t58.length;$t59++){const k=$t58[$t59];if($.t($.ne($.ix(k,1),cls))){$r.push(k);}}return $r;})();
snd=(($.t(c)&&($.t($.le($.ix($.ix(c,0),0),$.gk(P,'LOAN')))||$.t($.ge(stage,$.gk(P,'COMPOUND')))||!$.in(cls,S)))?$.ix($.ix(c,0),1):'');
sem=($.in(cls,S)?cls:'');
if(($.t($.lt(stage,$.gk(P,'COMPOUND')))&&$.t(snd))){$.m_append(out,[snd,0,'','',0]);
}else if(($.t(snd)&&$.t(sem))){$.m_append(out,[snd,0,'',sem,0]);
}else if(($.t(snd)||$.t(sem))){$.m_append(out,[($.t($t60=snd)?$t60:sem),1,'','',0]);
}else {$.m_append(out,['',0,'','',0]);
}


}
return out;
}
C=$.b_sorted((()=>{const $r=[];for(let $t61=$.it(S),$t62=0;$t62<$t61.length;$t62++){const k=$t61[$t62];if((!$.in($.ix(k,0),'+@')&&(k!=='0')&&($.b_len(segs(k))===1)&&!$.t(is_v(k)))){$r.push(k);}}return $r;})(),null,false);
V=$.b_sorted((()=>{const $r=[];for(let $t63=$.it(S),$t64=0;$t64<$t63.length;$t64++){const k=$t63[$t64];if((!$.in($.ix(k,0),'+@')&&($.b_len(segs(k))===1)&&$.t(is_v(k)))){$r.push(k);}}return $r;})(),null,false);
for(let $t65=$.it(words),$t66=0;$t66<$t65.length;$t66++){const $t67=$.u($t65[$t66]);_=$t67[0];gs=$t67[1];_c=$t67[2];gs=$.b_list(gs);
if((u==='phone')){for(let $t68=$.it(gs),$t69=0;$t69<$t68.length;$t69++){g=$t68[$t69];{const $t70=$.u(_borrow(g,($.t(is_v(g))?V:C),need));k=$t70[0];m=$t70[1];}
$.m_append(out,[k,m,'','',0]);
}
}else if((u==='consonant')){if(($.t(gs)&&$.t(is_v($.ix(gs,0)))&&$.in('0',S))){$.m_append(out,['0',0,'','',0]);
}
for(let $t71=$.it(gs),$t72=0;$t72<$t71.length;$t72++){g=$t71[$t72];if(!$.t(is_v(g))){{const $t73=$.u(_borrow(g,C,need));k=$t73[0];m=$t73[1];}
$.m_append(out,[k,m,'','',0]);
}
}
}else if((u==='feature')){for(let $t74=$.it(gs),$t75=0;$t75<$t74.length;$t75++){g=$t74[$t75];if($.t(is_v(g))){{const $t76=$.u(_borrow(g,V,need));k=$t76[0];m=$t76[1];}
$.m_append(out,[k,m,'','',0]);
}else {$.m_append(out,[($.in(g,S)?g:_part(g)),0,'','',0]);
}
}
}else {i=0;
while((i<$.b_len(gs))){c=($.t(is_v($.ix(gs,i)))?'':$.ix(gs,i));
j=(i+($.t(c)?1:0));
v=(((j<$.b_len(gs))&&$.t(is_v($.ix(gs,j))))?$.ix(gs,j):'');
i=(j+($.t(v)?1:0));
if((u==='abugida')){if($.t(c)){{const $t77=$.u(_borrow(c,C,need));k=$t77[0];m=$t77[1];}
}else {{const $t78=$.u(($.in('0',S)?['0',0]:_borrow(v,V,need)));k=$t78[0];m=$t78[1];}
}
vm=((!$.t(v)||($.t($.eq(v,$.m_get(pack,'inherent','a')))&&$.t(c)))?'':v);
if(($.t(vm)&&!$.t(c)&&!$.in('0',S))){vm='';
}
$.m_append(out,[k,m,($.t(v)?vm:'-'),'',0]);
}else {y=$.add(c,v);
if(($.t(v)&&$.in(y,S))){$.m_append(out,[y,0,'','',0]);
continue;
}
A=$.b_sorted((()=>{const $r=[];for(let $t79=$.it(S),$t80=0;$t80<$t79.length;$t80++){const k=$t79[$t80];if(!$.in($.ix(k,0),'+@0')){$r.push(k);}}return $r;})(),null,false);
far=$.fn(function(k){let z,kc,kv,a,b;z=segs(k);
kc=(!$.t(is_v($.ix(z,0)))?$.ix(z,0):'');
kv=($.t(is_v($.ix(z,(-1))))?$.ix(z,(-1)):'');
a=($.t($.eq(kc,c))?0:(($.t(c)&&$.t(kc))?near(c,kc):9));
b=(($.t($.eq(kv,v))||!$.t(v))?0:($.t(kv)?near(v,kv):9));
return $.add($.mul(a,3),b);
},['k'],false);
k=($.t(A)?$.b_mink(A,((k)=>[far(k),k])):'');
$.m_append(out,[k,(!$.t(v)?0:1),'','',($.t(v)?0:1)]);
}
}
}


}
return out;
},['pack','words','need','stage'],false))([]);
_part=$.fn(function(g){let f,base;f=$.m_get(CF,$.ix(g,0));
if(!$.t(f)){return '';
}
base=$.add('@',$.ix(['p','t','s','k','h'],$.ix(f,0)));
if(($.t($.eq($.ix(f,0),1))&&$.t($.eq($.ix(f,2),1)))){base='@s';
}
return $.add($.add(base,$.ix($.D([[0,''],[1,''],[2,'+n'],[3,'+l'],[4,'+w']]),$.ix(f,2))),(($.t($.ix(f,1))&&$.t($.lt($.ix(f,2),2)))?'+b':''));
},['g'],false);
adopt_unit=(($t81)=>$.fn(function(unit,related,years,words=$t81){if(((unit==='word')&&!$.t(related)&&$.t($.ge(years,$.gk(P,'REBUS'))))){return 'syllable';
}
if(((unit==='consonant')&&!$.t(related)&&$.t($.gt(ambiguity('consonant',words),$.gk(P,'AMBIG'))))){return 'phone';
}
return unit;
},['unit','related','years','words'],false))([]);
signs_needed=$.fn(function(unit,c,v){return $.ix($.D([['word',$.gk(P,'WORDS')],['syllable',$.add($.mul(c,v),v)],['abugida',$.add(c,v)],['consonant',c],['phone',$.add(c,v)],['feature',$.add((5+4),v)]]),unit);
},['unit','c','v'],false);
learn_months=$.fn(function(n){let k;k=0;
while($.t($.gt(n,8))){n=$.fd($.add(n,1),2);
k=(k+1);
}
return (6+(5*k));
},['n'],false);
literacy=$.fn(function(now,unit,c,v,school,years){let m,cap;m=learn_months(signs_needed(unit,c,v));
cap=$.fd($.mul(school,36),$.add(24,m));
cap=$.min2(980,cap);
while($.t($.ge(years,30))){now=$.iadd(now,$.fd($.sub(cap,now),2));
years=$.isub(years,30);
}
return $.add(now,$.fd($.mul($.sub(cap,now),years),60));
},['now','unit','c','v','school','years'],false);
decipher=$.fn(function(unit,descendant,bilingual,kin){let sound,sense;let $t82,$t83,$t84,$t85,$t86;sound=($.t($t83=((unit!=='word')?($.t($t84=kin)?$t84:bilingual):false))?$t83:((unit==='word')?($.t($t82=kin)?descendant:$t82):false));
sense=($.t($t86=bilingual)?$t86:($.t($t85=((unit==='word')?kin:false))?$t85:($.t(sound)?descendant:false)));
return $.D([['sound',$.t(sound)],['sense',$.t(sense)]]);
},['unit','descendant','bilingual','kin'],false);
cells=$.fn(function(st){let s,a,i,x,y,X,Y,n,k;s=$.b_set();
for(let $t87=$.it(st),$t88=0;$t88<$t87.length;$t88++){a=$t87[$t88];for(let $t89=$.it($.b_range(0,($.b_len(a)-2),2)),$t90=0;$t90<$t89.length;$t90++){i=$t89[$t90];{const $t91=$.u($.sl(a,i,(i+4),null));x=$t91[0];y=$t91[1];X=$t91[2];Y=$t91[3];}
n=$.add($.fd($.max2($.b_abs($.sub(X,x)),$.b_abs($.sub(Y,y))),4),1);
for(let $t92=0,$t93=$.add(n,1);$t92<$t93;$t92++){k=$t92;$.m_add(s,$.add($.fd($.mul($.min2(99,$.max2(0,$.add(x,$.fd($.mul($.sub(X,x),k),n)))),16),100),$.mul(16,$.fd($.mul($.min2(99,$.max2(0,$.add(y,$.fd($.mul($.sub(Y,y),k),n)))),16),100))));
}
}
}
return s;
},['st'],false);
apart=$.fn(function(a,b){return $.b_len($.xor(cells(a),cells(b)));
},['a','b'],false);
length=$.fn(function(p){return $.b_sum((()=>{const $r=[];for(let $t94=$.it($.b_range(0,($.b_len(p)-2),2)),$t95=0;$t95<$t94.length;$t95++){const i=$t94[$t95];$r.push($.add($.max2($.b_abs($.sub($.ix(p,(i+2)),$.ix(p,i))),$.b_abs($.sub($.ix(p,(i+3)),$.ix(p,(i+1))))),$.fd($.min2($.b_abs($.sub($.ix(p,(i+2)),$.ix(p,i))),$.b_abs($.sub($.ix(p,(i+3)),$.ix(p,(i+1))))),2)));}return $r;})());
},['p'],false);
complexity=$.fn(function(st){return $.b_sum((()=>{const $r=[];for(let $t96=$.it(st),$t97=0;$t97<$t96.length;$t97++){const p=$t96[$t97];$r.push($.add($.add($.fd(length(p),10),2),Math.floor($.b_len(p)/2)));}return $r;})());
},['st'],false);
thin=$.fn(function(p,e){let q,go;q=(()=>{const $r=[];for(let $t98=$.it($.b_range(0,$.b_len(p),2)),$t99=0;$t99<$t98.length;$t99++){const i=$t98[$t99];$r.push([$.ix(p,i),$.ix(p,(i+1))]);}return $r;})();
go=$.fn(function(q){let ax,ay,bx,by,L,best,k,i,c,d;let $t110;if(($.b_len(q)<3)){return q;
}
{const $t100=$.ix(q,0),$t101=$.ix(q,(-1));const $t102=$.u($t100);ax=$t102[0];ay=$t102[1];const $t103=$.u($t101);bx=$t103[0];by=$t103[1];}
L=$.add($.pow($.sub(bx,ax),2),$.pow($.sub(by,ay),2));
{const $t104=(-1),$t105=0;best=$t104;k=$t105;}
for(let $t106=1,$t107=($.b_len(q)-1);$t106<$t107;$t106++){i=$t106;c=$.sub($.mul($.sub(bx,ax),$.sub(ay,$.ix($.ix(q,i),1))),$.mul($.sub(ax,$.ix($.ix(q,i),0)),$.sub(by,ay)));
d=($.t(L)?$.mul(c,c):$.add($.pow($.sub($.ix($.ix(q,i),0),ax),2),$.pow($.sub($.ix($.ix(q,i),1),ay),2)));
if($.t($.gt(d,best))){{const $t108=d,$t109=i;best=$t108;k=$t109;}
}
}
if($.t($.gt(best,$.mul($.mul(e,e),($.t($t110=L)?$t110:1))))){return $.add($.sl(go($.sl(q,null,(k+1),null)),null,(-1),null),go($.sl(q,k,null,null)));
}
return [$.ix(q,0),$.ix(q,(-1))];
},['q'],false);
return (()=>{const $r=[];for(let $t111=$.it(go(q)),$t112=0;$t112<$t111.length;$t112++){const a=$t111[$t112];for(let $t113=$.it(a),$t114=0;$t114<$t113.length;$t114++){const v=$t113[$t114];$r.push(v);}}return $r;})();
},['p','e'],false);
compress=$.fn(function(signs,years){let a,ks,S,m0,keep,ok,k,t,p;let $t119;a=$.min2($.gk(P,'PRESS'),$.max2(0,years));
ks=$.b_sorted(signs,null,false);
S=(()=>{const $r=$.D();for(let $t115=$.it(ks),$t116=0;$t116<$t115.length;$t116++){const k=$t115[$t116];$r.set(k,(()=>{const $r=[];for(let $t117=$.it($.ix(signs,k)),$t118=0;$t118<$t117.length;$t118++){const p=$t117[$t118];$r.push($.b_list(p));}return $r;})());}return $r;})();
if(!$.t(a)){return S;
}
m0=$.b_min(($.t($t119=(()=>{const $r=[];for(let $t120=$.it(ks),$t121=0;$t121<$t120.length;$t121++){const i=$t121;const x=$t120[$t121];for(let $t122=$.it($.sl(ks,(i+1),null,null)),$t123=0;$t123<$t122.length;$t123++){const y=$t122[$t123];$r.push(apart($.ix(S,x),$.ix(S,y)));}}return $r;})())?$t119:[$.gk(P,'KEEP')]));
keep=$.min2($.gk(P,'KEEP'),m0);
ok=((k,st)=>{let $t126;return ($.t($t126=st)?(()=>{for(let $t124=$.it(ks),$t125=0;$t125<$t124.length;$t125++){const j=$t124[$t125];if($.t($.ne(j,k))){if(!$.t($.ge(apart(st,$.ix(S,j)),keep)))return false;}}return true;})():$t126)});
for(let $t127=$.it(ks),$t128=0;$t128<$t127.length;$t128++){k=$t127[$t128];t=(()=>{const $r=[];for(let $t129=$.it($.ix(S,k)),$t130=0;$t130<$t129.length;$t130++){const p=$t129[$t130];$r.push(thin(p,$.fd($.mul(a,5),$.gk(P,'PRESS'))));}return $r;})();
if($.t(ok(k,t))){$.set(S,k,t);
}
for(let $t131=$.it($.b_sorted($.ix(S,k),((p)=>[length(p),p]),false)),$t132=0;$t132<$t131.length;$t132++){p=$t131[$t132];if(($.t($.lt(length(p),$.fd($.mul(a,14),$.gk(P,'PRESS'))))&&($.b_len($.ix(S,k))>1))){t=(()=>{const $r=[];for(let $t133=$.it($.ix(S,k)),$t134=0;$t134<$t133.length;$t134++){const q=$t133[$t134];if((q!==p)){$r.push(q);}}return $r;})();
if($.t(ok(k,t))){$.set(S,k,t);
}
}
}
}
return S;
},['signs','years'],false);
step=$.fn(function(state,inp){let s,y,ev,log;s=$.dm(state,$.D([['reforms',$.b_list($.gk(state,'reforms'))]]));
{const $t135=$.add($.gk(state,'year'),$.gk(inp,'dt'));y=$t135;$.set(s,'year',$t135);}
ev=[];
log=((rule,what,cause)=>$.m_append(ev,$.D([['rule',rule],['year',y],['what',what],['cause',cause]])));
if($.t($.gk(s,'lost'))){if($.t($.gk(inp,'teach'))){{const $t136=false,$t137=y,$t138=$.gk(P,'LOSS');$.set(s,'lost',$t136);$.set(s,'adopt',$t137);$.set(s,'lit',$t138);}
log('L10','重新學回來','有留下的字書');
}
return [s,ev];
}
if(($.t($.gk(inp,'press'))&&($.gk(s,'press')==null))){$.set(s,'press',y);
log('L3','寫法停住','開始印刷');
}
if(($.gk(inp,'order')==='shape')){log('L9','統一字形','官府命令');
}
if((($.gk(inp,'order')==='spelling')||(($.gk(s,'press')!=null)&&$.t($.ge($.gk(inp,'gap'),$.gk(P,'REFORM')))&&$.t($.ge($.gk(inp,'school'),$.gk(P,'SCHOOL')))))){$.m_append($.gk(s,'reforms'),y);
log('L9','寫法追上口語',(($.gk(inp,'order')==='spelling')?'官府命令':'落差太大，學校推得動'));
}
$.set(s,'lit',literacy($.gk(s,'lit'),$.gk(s,'unit'),$.gk(inp,'c'),$.gk(inp,'v'),$.gk(inp,'school'),$.gk(inp,'dt')));
if(($.t($.gk(inp,'shock'))&&$.t($.lt($.gk(s,'lit'),$.gk(P,'LOSS'))))){{const $t139=true,$t140=0;$.set(s,'lost',$t139);$.set(s,'lit',$t140);}
log('L10','失傳','會讀的人太少，又遇上大亂');
}
return [s,ev];
},['state','inp'],false);
KEYS=$.b_set(['format','id','version','name','author','license','origin','unit','dir','layout','inherent','signs','reads','born','note','depends']);
LAYOUTS=['plain','round','bar','join','spine','block'];
_text=$.fn(function(v,n){let $t141;return ($.isi(v,['str'])&&((0<($t141=$.b_len(v)))&&$.t($.le($t141,n))));
},['v','n'],false);
_optional=$.fn(function(p,e){let b,v;if(($.in('layout',p)&&!$.in($.gk(p,'layout'),LAYOUTS))){$.m_append(e,(('layout 要是 '+$.m_join('、',LAYOUTS))+' 其中一個'));
}
if(($.in('inherent',p)&&!$.in($.gk(p,'inherent'),['a','e','i','o','u']))){$.m_append(e,'inherent 要是 a、e、i、o、u 其中一個');
}
b=$.m_get(p,'born',0);
if(($.isi(b,['bool'])||!$.isi(b,['int'])||!($.t($.le((-100000),b))&&$.t($.le(b,100000))))){$.m_append(e,'born 要是整數年份');
}
if(($.in('note',p)&&!$.t(_text($.gk(p,'note'),200)))){$.m_append(e,'note 要是 1 到 200 個字');
}
v=$.m_get(p,'reads',$.D([]));
if((!$.isi(v,['dict'])||(()=>{for(let $t142=$.it($.m_items(v)),$t143=0;$t143<$t142.length;$t143++){const $t144=$.u($t142[$t143]);const k=$t144[0];const x=$t144[1];if((!$.t(_text(k,8))||!$.t(_text(x,24))))return true;}return false;})())){$.m_append(e,'reads 要是「符號：讀音」，讀音 24 字以內');
}
v=$.m_get(p,'depends',[]);
if((!$.isi(v,['list'])||($.b_len(v)>32)||(()=>{for(let $t145=$.it(v),$t146=0;$t146<$t145.length;$t146++){const x=$t145[$t146];if((!$.isi(x,['str'])||!$.t($.re.fullmatch('[a-z0-9_-]{2,32}\\.[a-z0-9_-]{2,32}(@[0-9]{1,4}\\.[0-9]{1,4}\\.[0-9]{1,4})?',x))))return true;}return false;})())){$.m_append(e,'depends 要是「作者.名稱@版本」的清單');
}
},['p','e'],false);
validate=$.fn(function(p){let e,w,k,t,bad,S,st,ks,B,i,a,b,d;let $t152,$t153,$t156,$t157;{const $t147=[],$t148=[];e=$t147;w=$t148;}
if(!$.isi(p,['dict'])){return [['檔案不是文字包'],w];
}
if($.t($.ne($.m_get(p,'format'),FORMAT))){$.m_append(e,$.add('format 要寫 ',FORMAT));
}
if(!$.t($.re.fullmatch('[a-z0-9_-]{2,32}\\.[a-z0-9_-]{2,32}',$.b_str($.m_get(p,'id',''))))){$.m_append(e,'id 要寫成「作者.名稱」，只用小寫英文、數字、底線和減號');
}
if(!$.t($.re.fullmatch('[0-9]{1,4}\\.[0-9]{1,4}\\.[0-9]{1,4}',$.b_str($.m_get(p,'version',''))))){$.m_append(e,'version 要寫成 1.0.0 這樣');
}
for(let $t149=$.it([['name','名稱'],['author','作者'],['license','授權']]),$t150=0;$t150<$t149.length;$t150++){const $t151=$.u($t149[$t150]);k=$t151[0];t=$t151[1];if((!$.isi($.m_get(p,k),['str'])||!((0<($t152=$.b_len($.ix(p,k))))&&($t152<=60)))){$.m_append(e,$.add(t,'要填，60 字以內'));
}
}
if(!$.in($.m_get(p,'unit'),UNITS)){$.m_append(e,(('unit 要是 '+$.m_join('、',UNITS))+' 其中一個'));
}
if(!$.in($.m_get(p,'dir','ltr'),DIRS)){$.m_append(e,(('dir 要是 '+$.m_join('、',DIRS))+' 其中一個'));
}
bad=$.b_sorted($.sub($.b_set(p),KEYS),null,false);
if($.t(bad)){$.m_append(e,('文字包只能放資料，這些欄位不收：'+$.m_join('、',$.sl(bad,null,6,null))));
}
_optional(p,e);
S=$.m_get(p,'signs');
if((!$.isi(S,['dict'])||!((1<=($t153=$.b_len(S)))&&($t153<=600)))){$.m_append(e,'符號要有 1 到 600 個');
return [e,w];
}
for(let $t154=$.it($.b_sorted(S,null,false)),$t155=0;$t155<$t154.length;$t155++){k=$t154[$t155];st=$.ix(S,k);
if(!((0<($t156=$.b_len(k)))&&($t156<=8))){$.m_append(e,'符號的鍵要 1 到 8 個字');
}else if((!$.isi(st,['list'])||!((1<=($t157=$.b_len(st)))&&($t157<=24)))){$.m_append(e,(''+'「'+$.fmt(k,'')+'」要有 1 到 24 筆'));
}else if((()=>{for(let $t158=$.it(st),$t159=0;$t159<$t158.length;$t159++){const q=$t158[$t159];if((!$.isi(q,['list'])||($.b_len(q)<4)||($.b_len(q)>200)||($.mod($.b_len(q),2)!==0)||(()=>{for(let $t160=$.it(q),$t161=0;$t161<$t160.length;$t161++){const v=$t160[$t161];if((($.type(v)!==$.b_int)||!($.t($.le((-10),v))&&$.t($.le(v,110)))))return true;}return false;})()))return true;}return false;})()){$.m_append(e,(''+'「'+$.fmt(k,'')+'」的筆畫要是整數座標，範圍 −10 到 110'));
}


if(($.b_len(e)>12)){return [e,w];
}
}
if($.t(e)){return [e,w];
}
ks=(()=>{const $r=[];for(let $t162=$.it($.b_sorted(S,null,false)),$t163=0;$t163<$t162.length;$t163++){const k=$t162[$t163];if(($.ix(k,0)!=='+')){$r.push(k);}}return $r;})();
B=(()=>{const $r=$.D();for(let $t164=$.it(ks),$t165=0;$t165<$t164.length;$t165++){const k=$t164[$t165];$r.set(k,cells($.ix(S,k)));}return $r;})();
for(let $t166=$.it(ks),$t167=0;$t167<$t166.length;$t167++){i=$t167;a=$t166[$t167];for(let $t168=$.it($.sl(ks,(i+1),null,null)),$t169=0;$t169<$t168.length;$t169++){b=$t168[$t169];d=$.b_len($.xor($.ix(B,a),$.ix(B,b)));
if((d===0)){$.m_append(e,(''+'「'+$.fmt(a,'')+'」和「'+$.fmt(b,'')+'」畫得一樣'));
}else if($.t($.lt(d,$.gk(P,'KEEP')))){$.m_append(w,(''+'「'+$.fmt(a,'')+'」和「'+$.fmt(b,'')+'」很像，縮小會分不出來'));
}

}
}
if((($.gk(p,'unit')==='word')&&!$.t($.m_get(p,'reads')))){$.m_append(w,'沒有填讀音，缺字時只能用意符，不能借音');
}
return [$.sl(e,null,12,null),$.sl(w,null,12,null)];
},['p'],false);
digest=$.fn(function(p){return $.m_hexdigest($.hashlib.sha256($.m_encode($.dumps(p,true))));
},['p'],false);
load_order=$.fn(function(packs){let by,e,p,d,i,_,v,out,left,r;{const $t170=$.D([]),$t171=[];by=$t170;e=$t171;}
for(let $t172=$.it(packs),$t173=0;$t173<$t172.length;$t173++){p=$t172[$t173];if($.in($.gk(p,'id'),by)){$.m_append(e,$.add('編號重複：',$.gk(p,'id')));
}
$.set(by,$.gk(p,'id'),p);
}
for(let $t174=$.it(packs),$t175=0;$t175<$t174.length;$t175++){p=$t174[$t175];for(let $t176=$.it($.m_get(p,'depends',[])),$t177=0;$t177<$t176.length;$t177++){d=$t176[$t177];{const $t178=$.u($.m_partition(d,'@'));i=$t178[0];_=$t178[1];v=$t178[2];}
if(!$.in(i,by)){$.m_append(e,(''+$.fmt($.gk(p,'id'),'')+' 需要 '+$.fmt(i,'')));
}else if(($.t(v)&&$.t($.ne($.gk($.ix(by,i),'version'),v)))){$.m_append(e,(''+$.fmt($.gk(p,'id'),'')+' 需要 '+$.fmt(i,'')+' '+$.fmt(v,'')+'，現在是 '+$.fmt($.gk($.ix(by,i),'version'),'')));
}

}
}
{const $t179=[],$t180=$.dm($.b_sorted($.m_items(by),null,false));out=$t179;left=$t180;}
while(($.t(left)&&!$.t(e))){r=(()=>{const $r=[];for(let $t181=$.it($.m_items(left)),$t182=0;$t182<$t181.length;$t182++){const $t183=$.u($t181[$t182]);const i=$t183[0];const p=$t183[1];if((()=>{for(let $t184=$.it($.m_get(p,'depends',[])),$t185=0;$t185<$t184.length;$t185++){const d=$t184[$t185];if(!!$.in($.ix($.m_partition(d,'@'),0),left))return false;}return true;})()){$r.push(i);}}return $r;})();
if(!$.t(r)){$.m_append(e,('依賴繞成一圈：'+$.m_join('、',left)));
break;
}
for(let $t186=$.it(r),$t187=0;$t187<$t186.length;$t187++){i=$t186[$t187];$.m_append(out,i);
$.del(left,i);
}
}
return ($.t(e)?[[],e]:[out,e]);
},['packs'],false);
if((($X.main==='script_rules_candidate'?'__main__':'script_rules_candidate')==='__main__')){
for(let $t188=$.it($.sl($.sys.argv,1,null,null)),$t189=0;$t189<$t188.length;$t189++){f=$t188[$t189];p=$X.jload($X.open(f,'r'));
{const $t190=$.u(validate(p));e=$t190[0];w=$t190[1];}
undefined;
for(let $t191=$.it(e),$t192=0;$t192<$t191.length;$t192++){x=$t191[$t192];undefined;
}
for(let $t193=$.it(w),$t194=0;$t194<$t193.length;$t194++){x=$t193[$t194];undefined;
}
}
}
};
MODS['lore_rules_candidate']=($X,$)=>{'use strict';let P,PARTS,OPTS,WHO,NAME,SIZE,CAUSE,PLACE,WHEN,DEED,STAIR,CAUSES,MISTY,ORDER,LEVEL,level,fresh,proven,patience,climbs,step,audit,WHOLE,turn,BIGNESS,TOPO,rename,born_named,living_named,WEIGHT,same,bond,kin,settle;
$X.exp('lore_rules_candidate',{P:[()=>P,$v=>{P=$v}],PARTS:[()=>PARTS,$v=>{PARTS=$v}],OPTS:[()=>OPTS,$v=>{OPTS=$v}],WHO:[()=>WHO,$v=>{WHO=$v}],NAME:[()=>NAME,$v=>{NAME=$v}],SIZE:[()=>SIZE,$v=>{SIZE=$v}],CAUSE:[()=>CAUSE,$v=>{CAUSE=$v}],PLACE:[()=>PLACE,$v=>{PLACE=$v}],WHEN:[()=>WHEN,$v=>{WHEN=$v}],DEED:[()=>DEED,$v=>{DEED=$v}],STAIR:[()=>STAIR,$v=>{STAIR=$v}],CAUSES:[()=>CAUSES,$v=>{CAUSES=$v}],MISTY:[()=>MISTY,$v=>{MISTY=$v}],ORDER:[()=>ORDER,$v=>{ORDER=$v}],LEVEL:[()=>LEVEL,$v=>{LEVEL=$v}],level:[()=>level,$v=>{level=$v}],fresh:[()=>fresh,$v=>{fresh=$v}],proven:[()=>proven,$v=>{proven=$v}],patience:[()=>patience,$v=>{patience=$v}],climbs:[()=>climbs,$v=>{climbs=$v}],step:[()=>step,$v=>{step=$v}],audit:[()=>audit,$v=>{audit=$v}],WHOLE:[()=>WHOLE,$v=>{WHOLE=$v}],turn:[()=>turn,$v=>{turn=$v}],BIGNESS:[()=>BIGNESS,$v=>{BIGNESS=$v}],TOPO:[()=>TOPO,$v=>{TOPO=$v}],rename:[()=>rename,$v=>{rename=$v}],born_named:[()=>born_named,$v=>{born_named=$v}],living_named:[()=>living_named,$v=>{living_named=$v}],WEIGHT:[()=>WEIGHT,$v=>{WEIGHT=$v}],same:[()=>same,$v=>{same=$v}],bond:[()=>bond,$v=>{bond=$v}],kin:[()=>kin,$v=>{kin=$v}],settle:[()=>settle,$v=>{settle=$v}]});

P=$.D([['GEN',30],['LIVE',3],['HOLD',3],['BIG',2],['REST',2],['CLEAR',150],['READ',450],['WEAR',340],['MOVE',9000],['FAITH',300],['ALIKE',700],['STAY',60],['BAND',5],['TALES',2],['TOWN',6],['FIRM',10],['KIDS',500],['KEEP',600],['FUSE',830]]);
PARTS=['who','name','size','cause','place','when','deed'];
OPTS=[['真有其人','只剩名號','祖先或英雄','神','新信仰的護法'],['名字的意思還懂','名字聽不懂了','名字聽成別的詞'],['記得數目','數目變大','數不清'],['真正的原因','說成天意','說成怪物'],['在原來的地方','搬到身邊的山水'],['記得哪一年','很久以前','天地剛開的時候'],['照實的做法','一個人就做成了','併進別的故事']];
{const $t1=$.u($.b_range(7));WHO=$t1[0];NAME=$t1[1];SIZE=$t1[2];CAUSE=$t1[3];PLACE=$t1[4];WHEN=$t1[5];DEED=$t1[6];}
STAIR=$.b_set([WHO,SIZE,CAUSE,WHEN]);
CAUSES=$.D([['dim',['看過的人都不在了，細節記不住',false,['gone']]],['grow',['一代一代越講越大',false,['gone']]],['blur',['當年的話聽不太懂了，照自己的意思補',false,['drift']]],['worn',['名字裡的詞變了，聽不懂原意',false,['x','y']]],['heard',['名字聽起來像別的詞',false,['a','b','x','y']]],['fit',['沒去過那裡，換成身邊的山水',false,['far']]],['awe',['說不出原因，用當地的信仰解釋',false,['god','drift']]],['root',['當成自己的祖先',false,['kin','drift']]],['pray',['立祠祭拜，拜久了成神',false,['since']]],['time',['年代越推越早',false,['gone']]],['join',['和另一個故事併在一起',false,['with']]],['learn',['跟鄰縣的講法',false,['via']]],['text',['印刷普及，照書改回來',false,['book']]],['bring',['商人和船家分來一座祠',false,['via']]],['told',['改說別的話，故事跟著翻過去',true,['old','new']]],['saint',['朝廷追封',true,['realm']]],['faith',['新信仰把老故事收進去',true,['god']]],['dig',['挖到遺跡，年代和地點對上了',true,['event']]]]);
MISTY=['blur','awe','root'];
ORDER=['told','saint','faith','dig'];
LEVEL=['還記得的事','模糊的往事','傳說','神話'];
level=$.fn(function(v){if(($.t($.ge($.ix(v,WHO),3))||($.t($.eq($.ix(v,WHEN),2))&&$.t($.ix(v,CAUSE))))){return 3;
}
if(($.t($.eq($.ix(v,WHO),2))||$.t($.eq($.ix(v,NAME),2))||$.t($.ix(v,CAUSE))||$.t($.ix(v,DEED)))){return 2;
}
return ($.b_any(v)?1:0);
},['v'],false);
fresh=$.fn(function(v=null,year=0){let $t2;return $.D([['v',$.b_list(($.t($t2=v)?$t2:$.mul([0],$.b_len(PARTS))))],['last',null],['big',null],['since',$.D([])],['year',year]]);
},['v','year'],false);
proven=$.fn(function(c){let r;let $t3;r=($.t($t3=$.m_get(c,'ref'))?$t3:$.D([]));
return ($.in($.gk(c,'cause'),CAUSES)?((()=>{for(let $t4=$.it($.ix($.ix(CAUSES,$.gk(c,'cause')),2)),$t5=0;$t5<$t4.length;$t5++){const k=$t4[$t5];if(!($.m_get(r,k)!=null))return false;}return true;})()?(!$.in($.gk(c,'cause'),MISTY)?true:$.ge($.gk(r,'drift'),$.gk(P,'CLEAR'))):false):false);
},['c'],false);
patience=$.fn(function(mean,drift){return $.fd($.mul(mean,300),$.max2($.gk(P,'CLEAR'),drift));
},['mean','drift'],false);
climbs=$.fn(function(old,c){let $t6;return (!$.in($.gk(c,'part'),STAIR)?true:($.t($t6=$.le($.b_abs($.sub($.gk(c,'to'),old)),1))?$t6:($.in($.gk(c,'cause'),['text','dig','faith'])?true:(($.gk(c,'cause')==='saint')?$.eq($.gk(c,'to'),2):false))));
},['old','c'],false);
step=$.fn(function(state,born,year,cands){let s,log,ok,put,big,kind,seen,c,now,k,due,i,t,w,_;s=$.dm(state,$.D([['v',$.b_list($.gk(state,'v'))],['since',$.dm($.gk(state,'since'))],['year',year]]));
log=[];
if($.t($.lt($.sub(year,born),$.mul($.gk(P,'LIVE'),$.gk(P,'GEN'))))){return [s,log];
}
ok=(()=>{const $r=[];for(let $t7=$.it(cands),$t8=0;$t8<$t7.length;$t8++){const c=$t7[$t8];if(($.t(proven(c))&&$.t($.ne($.ix($.gk(s,'v'),$.gk(c,'part')),$.gk(c,'to')))&&$.t(climbs($.ix($.gk(s,'v'),$.gk(c,'part')),c)))){$r.push(c);}}return $r;})();
put=$.fn(function(c,since){$.m_append(log,$.D([['year',year],['part',$.gk(c,'part')],['old',$.ix($.gk(s,'v'),$.gk(c,'part'))],['to',$.gk(c,'to')],['cause',$.gk(c,'cause')],['ref',$.gk(c,'ref')],['since',since]]));
$.set($.gk(s,'v'),$.gk(c,'part'),$.gk(c,'to'));
$.set(s,'last',year);
$.set(s,'since',(()=>{const $r=$.D();for(let $t9=$.it($.m_items($.gk(s,'since'))),$t10=0;$t10<$t9.length;$t10++){const $t11=$.u($t9[$t10]);const k=$t11[0];const t=$t11[1];if($.t($.ne($.ix(k,0),$.gk(c,'part')))){$r.set(k,t);}}return $r;})());
},['c','since'],false);
big=$.b_sorted((()=>{const $r=[];for(let $t12=$.it(ok),$t13=0;$t13<$t12.length;$t13++){const c=$t12[$t13];if($.t($.ix($.ix(CAUSES,$.gk(c,'cause')),1))){$r.push(c);}}return $r;})(),((c)=>$.m_index(ORDER,$.gk(c,'cause'))),false);
if(($.t(big)&&(($.gk(s,'big')==null)||$.t($.ge($.sub(year,$.gk(s,'big')),$.mul($.gk(P,'REST'),$.gk(P,'GEN'))))))){{const $t14=$.gk($.ix(big,0),'cause'),$t15=$.b_set();kind=$t14;seen=$t15;}
for(let $t16=$.it(big),$t17=0;$t17<$t16.length;$t17++){c=$t16[$t17];if(($.t($.eq($.gk(c,'cause'),kind))&&!$.in($.gk(c,'part'),seen)&&$.t($.lt($.b_len(seen),$.gk(P,'BIG'))))){$.m_add(seen,$.gk(c,'part'));
put(c,year);
}
}
$.set(s,'big',year);
}
now=$.D([]);
for(let $t18=$.it(ok),$t19=0;$t19<$t18.length;$t19++){c=$t18[$t19];if((!$.t($.ix($.ix(CAUSES,$.gk(c,'cause')),1))&&$.t($.ne($.ix($.gk(s,'v'),$.gk(c,'part')),$.gk(c,'to'))))){k=[$.gk(c,'part'),$.gk(c,'to'),$.gk(c,'cause')];
$.m_setdefault(now,k,[$.m_get($.gk(s,'since'),k,year),c]);
}
}
$.set(s,'since',(()=>{const $r=$.D();for(let $t20=$.it($.m_items(now)),$t21=0;$t21<$t20.length;$t21++){const $t22=$.u($t20[$t21]);const k=$t22[0];const $t23=$.u($t22[1]);const t=$t23[0];const _=$t23[1];$r.set(k,t);}return $r;})());
if(($.t(log)||(($.gk(s,'last')!=null)&&$.t($.lt($.sub(year,$.gk(s,'last')),$.mul($.gk(P,'HOLD'),$.gk(P,'GEN'))))))){return [s,log];
}
due=[];
for(let $t24=$.it($.m_values(now)),$t25=0;$t25<$t24.length;$t25++){i=$t25;const $t26=$.u($t24[$t25]);t=$t26[0];c=$t26[1];w=$.add($.mul($.gk(P,'HOLD'),$.gk(P,'GEN')),$.max2(0,$.m_get(c,'more',0)));
if($.t($.ge($.sub(year,t),w))){$.m_append(due,[$.neg($.sub($.sub(year,t),w)),i,t,c]);
}
}
if($.t(due)){{const $t27=$.u($.b_mink(due,((d)=>$.sl(d,null,2,null))));_=$t27[0];_=$t27[1];t=$t27[2];c=$t27[3];}
put(c,t);
}
return [s,log];
},['state','born','year','cands'],false);
audit=$.fn(function(born,first,log){let e,v,last,big,y,L,kinds,x;{const $t28=[],$t29=$.b_list(first),$t30=null,$t31=null;e=$t28;v=$t29;last=$t30;big=$t31;}
for(let $t32=$.it($.b_sorted((()=>{const $r=$.b_set();for(let $t34=$.it(log),$t35=0;$t35<$t34.length;$t35++){const x=$t34[$t35];$r.add($.gk(x,'year'));}return $r;})(),null,false)),$t33=0;$t33<$t32.length;$t33++){y=$t32[$t33];L=(()=>{const $r=[];for(let $t36=$.it(log),$t37=0;$t37<$t36.length;$t37++){const x=$t36[$t37];if($.t($.eq($.gk(x,'year'),y))){$r.push(x);}}return $r;})();
kinds=(()=>{const $r=$.b_set();for(let $t38=$.it(L),$t39=0;$t39<$t38.length;$t39++){const x=$t38[$t39];$r.add($.ix($.m_get(CAUSES,$.gk(x,'cause'),[0,null]),1));}return $r;})();
if($.t($.lt($.sub(y,born),$.mul($.gk(P,'LIVE'),$.gk(P,'GEN'))))){$.m_append(e,[y,'還有人親眼看過就走樣']);
}
for(let $t40=$.it(L),$t41=0;$t41<$t40.length;$t41++){x=$t40[$t41];if(!$.t(proven(x))){$.m_append(e,[y,'沒有憑據']);
}
if($.t($.ne($.ix(v,$.gk(x,'part')),$.gk(x,'old')))){$.m_append(e,[y,'接不上前一個樣子']);
}
if(!$.t(climbs($.gk(x,'old'),x))){$.m_append(e,[y,'一步登天']);
}
$.set(v,$.gk(x,'part'),$.gk(x,'to'));
if(!$.t($.ix($.ix(CAUSES,$.gk(x,'cause')),1))){if($.t($.lt($.sub(y,$.gk(x,'since')),$.mul($.gk(P,'HOLD'),$.gk(P,'GEN'))))){$.m_append(e,[y,'壓力沒滿三代']);
}
if(((last!=null)&&$.t($.lt($.sub(y,last),$.mul($.gk(P,'HOLD'),$.gk(P,'GEN')))))){$.m_append(e,[y,'離上次改變太近']);
}
}
}
if($.t($.eq(kinds,$.b_set([true])))){if($.t($.gt($.b_len(L),$.gk(P,'BIG')))){$.m_append(e,[y,'一次改太多']);
}
if(((big!=null)&&$.t($.lt($.sub(y,big),$.mul($.gk(P,'REST'),$.gk(P,'GEN')))))){$.m_append(e,[y,'兩件大事太近']);
}
big=y;
}else if(($.b_len(L)>1)){$.m_append(e,[y,'慢的原因一次只能改一個']);
}

last=y;
}
return [e,v];
},['born','first','log'],false);
WHOLE=100000;
turn=$.fn(function(share,pull,years){let s,d,mean,g,up,cap;s=$.b_list(share);
while($.t($.gt(years,0))){d=$.min2($.gk(P,'GEN'),years);
years=$.isub(years,d);
mean=$.fd($.b_sum((()=>{const $r=[];for(let $t42=$.it($.b_zip(s,pull)),$t43=0;$t43<$t42.length;$t43++){const $t44=$.u($t42[$t43]);const a=$t44[0];const b=$t44[1];$r.push($.mul(a,b));}return $r;})()),WHOLE);
g=(()=>{const $r=[];for(let $t45=$.it($.b_zip(s,pull)),$t46=0;$t46<$t45.length;$t46++){const $t47=$.u($t45[$t46]);const a=$t47[0];const b=$t47[1];$r.push($.fd($.mul($.fd($.mul(a,$.sub(b,mean)),1000),d),$.gk(P,'GEN')));}return $r;})();
{const $t48=$.b_sum((()=>{const $r=[];for(let $t50=$.it(g),$t51=0;$t51<$t50.length;$t51++){const x=$t50[$t51];if($.t($.gt(x,0))){$r.push(x);}}return $r;})()),$t49=$.fd($.mul($.gk(P,'MOVE'),d),$.gk(P,'GEN'));up=$t48;cap=$t49;}
if($.t($.gt(up,cap))){g=(()=>{const $r=[];for(let $t52=$.it(g),$t53=0;$t53<$t52.length;$t53++){const x=$t52[$t53];$r.push($.fd($.mul(x,cap),up));}return $r;})();
}
s=(()=>{const $r=[];for(let $t54=$.it($.b_zip(s,g)),$t55=0;$t55<$t54.length;$t55++){const $t56=$.u($t54[$t55]);const a=$t56[0];const b=$t56[1];$r.push($.max2(0,$.add(a,b)));}return $r;})();
{const $t57=s,$t58=$.m_index(s,$.b_max(s));$.set($t57,$t58,$.iadd($.ix($t57,$t58),$.sub(WHOLE,$.b_sum(s))));}
}
return s;
},['share','pull','years'],false);
BIGNESS=[1000,1500,2500,4000];
TOPO=$.D([['home',['故事就在這裡發生，拿來叫地名',false,['tale']]],['shrine',['祠邊長出聚落，拿祠裡的神叫地名',false,['tale','since']]],['tower',['寺塔成了地標',false,['god']]],['court',['朝廷賜名',true,['tale','realm']]],['respell',['兩個字同音，寫著寫著換了字',false,['a','b']]]]);
rename=$.fn(function(state,year,cands,size=0){let s,ok,now,c,k,due,i,t,w,_,log;s=$.dm(state,$.D([['since',$.dm($.gk(state,'since'))]]));
ok=(()=>{const $r=[];for(let $t59=$.it(cands),$t60=0;$t60<$t59.length;$t60++){const c=$t59[$t60];if(($.t($.ne($.gk(c,'name'),$.gk(s,'name')))&&$.in($.gk(c,'cause'),TOPO)&&(()=>{for(let $t61=$.it($.ix($.ix(TOPO,$.gk(c,'cause')),2)),$t62=0;$t62<$t61.length;$t62++){const k=$t61[$t62];let $t63;if(!($.m_get(($.t($t63=$.m_get(c,'ref'))?$t63:$.D([])),k)!=null))return false;}return true;})())){$r.push(c);}}return $r;})();
now=$.D([]);
for(let $t64=$.it(ok),$t65=0;$t65<$t64.length;$t65++){c=$t64[$t65];k=[$.gk(c,'name'),$.gk(c,'cause')];
$.m_setdefault(now,k,[$.m_get($.gk(s,'since'),k,year),c]);
}
$.set(s,'since',(()=>{const $r=$.D();for(let $t66=$.it($.m_items(now)),$t67=0;$t67<$t66.length;$t67++){const $t68=$.u($t66[$t67]);const k=$t68[0];const $t69=$.u($t68[1]);const t=$t69[0];const _=$t69[1];$r.set(k,t);}return $r;})());
if((($.gk(s,'last')!=null)&&$.t($.lt($.sub(year,$.gk(s,'last')),$.mul($.gk(P,'FIRM'),$.gk(P,'GEN')))))){return [s,null];
}
due=[];
for(let $t70=$.it($.m_values(now)),$t71=0;$t71<$t70.length;$t71++){i=$t71;const $t72=$.u($t70[$t71]);t=$t72[0];c=$t72[1];w=($.t($.ix($.ix(TOPO,$.gk(c,'cause')),1))?0:$.add($.fd($.mul($.mul($.gk(P,'TOWN'),$.gk(P,'GEN')),$.ix(BIGNESS,size)),1000),$.max2(0,$.m_get(c,'more',0))));
if($.t($.ge($.sub(year,t),w))){$.m_append(due,[$.neg($.sub($.sub(year,t),w)),i,t,c]);
}
}
if(!$.t(due)){return [s,null];
}
{const $t73=$.u($.b_mink(due,((d)=>$.sl(d,null,2,null))));_=$t73[0];_=$t73[1];t=$t73[2];c=$t73[3];}
log=$.D([['year',year],['old',$.gk(s,'name')],['new',$.gk(c,'name')],['cause',$.gk(c,'cause')],['ref',$.gk(c,'ref')],['since',t]]);
return [$.D([['name',$.gk(c,'name')],['last',year],['since',$.D([])]]),log];
},['state','year','cands','size'],false);
born_named=$.fn(function(shares){let o,i,x;o=[];
for(let $t74=$.it(shares),$t75=0;$t75<$t74.length;$t75++){i=$t75;x=$t74[$t75];$.m_append(o,$.max2($.fd($.mul(x,$.gk(P,'KIDS')),1000),((i>1)?$.fd($.mul($.ix(o,(i-2)),$.gk(P,'KEEP')),1000):0)));
}
return o;
},['shares'],false);
living_named=$.fn(function(shares){let n,w;n=$.sl(born_named(shares),(-3),null,null);
w=$.sl([2,3,4],(-$.b_len(n)),null,null);
return ($.t(n)?$.fd($.b_sum((()=>{const $r=[];for(let $t76=$.it($.b_zip(n,w)),$t77=0;$t77<$t76.length;$t77++){const $t78=$.u($t76[$t77]);const a=$t78[0];const b=$t78[1];$r.push($.mul(a,b));}return $r;})()),$.b_sum(w)):0);
},['shares'],false);
WEIGHT=$.D([['faith',30],['tale',25],['lang',20],['pic',15],['script',10]]);
same=$.fn(function(a,b){return $.b_sum((()=>{const $r=[];for(let $t79=$.it($.b_zip(a,b)),$t80=0;$t80<$t79.length;$t80++){const $t81=$.u($t79[$t80]);const x=$t81[0];const y=$t81[1];$r.push($.min2(x,y));}return $r;})());
},['a','b'],false);
bond=$.fn(function(a,b){let o,n,t,x,y,few;o=$.D([['faith',same($.gk(a,'faith'),$.gk(b,'faith'))]]);
{const $t82=0;n=$t82;t=$t82;}
for(let $t83=$.it($.b_zip($.gk(a,'tale'),$.gk(b,'tale'))),$t84=0;$t84<$t83.length;$t84++){const $t85=$.u($t83[$t84]);x=$t85[0];y=$t85[1];if(($.t(x)||$.t(y))){n=(n+1);
if(($.t(x)&&$.t(y))){t=$.iadd(t,$.add(400,$.fd($.mul(600,$.b_sum((()=>{const $r=[];for(let $t86=$.it($.b_zip(x,y)),$t87=0;$t87<$t86.length;$t87++){const $t88=$.u($t86[$t87]);const i=$t88[0];const j=$t88[1];$r.push($.eq(i,j));}return $r;})())),$.b_len(x))));
}
}
}
$.set(o,'tale',((n!==0)?$.fd(t,n):null));
few=$.min2(n,$.gk(P,'TALES'));
$.set(o,'lang',($.t($.eq($.ix($.gk(a,'lang'),0),$.ix($.gk(b,'lang'),0)))?1000:($.t($.eq($.ix($.gk(a,'lang'),1),$.ix($.gk(b,'lang'),1)))?450:0)));
{const $t89=0;n=$t89;t=$t89;}
for(let $t90=$.it($.b_zip($.gk(a,'pic'),$.gk(b,'pic'))),$t91=0;$t91<$t90.length;$t91++){const $t92=$.u($t90[$t91]);x=$t92[0];y=$t92[1];if(($.t(x)||$.t(y))){n=(n+1);
if(($.t(x)&&$.t(y))){t=$.iadd(t,$.fd($.mul(1000,$.b_sum((()=>{const $r=[];for(let $t93=$.it($.b_zip(x,y)),$t94=0;$t94<$t93.length;$t94++){const $t95=$.u($t93[$t94]);const i=$t95[0];const j=$t95[1];$r.push($.eq(i,j));}return $r;})())),$.b_len(x)));
}
}
}
$.set(o,'pic',((n!==0)?$.fd(t,n):null));
$.set(o,'script',((($.gk(a,'script')==null)&&($.gk(b,'script')==null))?null:($.t($.eq($.gk(a,'script'),$.gk(b,'script')))?1000:0)));
$.set(o,'few',few);
return o;
},['a','b'],false);
kin=$.fn(function(o){let g;g=(()=>{const $r=$.D();for(let $t96=$.it($.m_items(WEIGHT)),$t97=0;$t97<$t96.length;$t97++){const $t98=$.u($t96[$t97]);const k=$t98[0];const w=$t98[1];if(($.ix(o,k)!=null)){$r.set(k,$.mul(w,((k==='tale')?$.gk(o,'few'):$.gk(P,'TALES'))));}}return $r;})();
return $.fd($.b_sum((()=>{const $r=[];for(let $t99=$.it($.m_items(g)),$t100=0;$t100<$t99.length;$t100++){const $t101=$.u($t99[$t100]);const k=$t101[0];const w=$t101[1];$r.push($.mul(w,$.ix(o,k)));}return $r;})()),$.max2(1,$.b_sum($.m_values(g))));
},['o'],false);
settle=$.fn(function(state,year,alike){let s,best,home,to;s=$.dm(state);
best=($.t(alike)?$.b_maxk($.b_sorted(alike,null,false),((k)=>$.ix(alike,k))):null);
home=(($.gk(s,'cur')!=null)?$.add($.m_get(alike,$.gk(s,'cur'),(-1)),$.gk(P,'STAY')):(-1));
if(((best==null)||$.t($.lt($.max2($.ix(alike,best),home),$.gk(P,'ALIKE'))))){to='new';
}else {to=($.t($.ge(home,$.ix(alike,best)))?$.gk(s,'cur'):best);
}
if($.t($.eq(to,$.gk(s,'cur')))){return [$.D([['cur',$.gk(s,'cur')],['to',null],['since',null]]),false];
}
if($.t($.ne($.gk(s,'to'),to))){return [$.D([['cur',$.gk(s,'cur')],['to',to],['since',year]]),false];
}
if(((to!=='new')&&$.t($.ge($.sub(year,$.gk(s,'since')),$.mul($.gk(P,'HOLD'),$.gk(P,'GEN')))))){return [$.D([['cur',to],['to',null],['since',null]]),true];
}
return [s,false];
},['state','year','alike'],false);
};
MODS['image_rules_candidate']=($X,$)=>{'use strict';let P,CAUSES,ORDER,wait,proven,fresh,step,alike,shares,belongs,audit;
$X.exp('image_rules_candidate',{P:[()=>P,$v=>{P=$v}],CAUSES:[()=>CAUSES,$v=>{CAUSES=$v}],ORDER:[()=>ORDER,$v=>{ORDER=$v}],wait:[()=>wait,$v=>{wait=$v}],proven:[()=>proven,$v=>{proven=$v}],fresh:[()=>fresh,$v=>{fresh=$v}],step:[()=>step,$v=>{step=$v}],alike:[()=>alike,$v=>{alike=$v}],shares:[()=>shares,$v=>{shares=$v}],belongs:[()=>belongs,$v=>{belongs=$v}],audit:[()=>audit,$v=>{audit=$v}]});

P=$.D([['GEN',30],['HOLD',3],['TEXT',2],['PRESS',2],['BIG',2],['REST',1],['LOAN',340]]);
CAUSES=$.D([['tool',['工具做得出來了',false,['stage']]],['copy',['說不出意思，抄著抄著省掉了',false,['far']]],['local',['沒見過實物，畫成身邊有的',false,['seen']]],['text',['照書上寫的改',false,['book']]],['misread',['把書讀錯了',false,['a','b']]],['pun',['兩個詞唸起來像',false,['a','b']]],['sign',['把字畫進圖裡',false,['ch']]],['revive',['照古物復原',false,['old']]],['learn',['跟鄰縣學',false,['via']]],['tale',['照傳說畫',false,['tale']]],['lost',['手藝失傳，做不出來了',true,['event']]],['decree',['官府規定',true,['realm']]],['unify',['統一字形，圖也照官樣',true,['event']]],['realm',['換了國家，改用新國的樣子',true,['realm']]],['faith',['新信仰帶來',true,['via']]],['seen',['見到實物',true,['event']]]]);
ORDER=['lost','decree','unify','realm','faith','seen'];
wait=$.fn(function(cause,named=false,press=false){let n;if($.t($.ix($.ix(CAUSES,cause),1))){return 0;
}
n=$.gk(P,'HOLD');
if(($.t(named)&&(cause==='copy'||cause==='local'||cause==='learn'||cause==='tool'))){n=$.iadd(n,$.add($.gk(P,'TEXT'),($.t(press)?$.gk(P,'PRESS'):0)));
}
return $.mul(n,$.gk(P,'GEN'));
},['cause','named','press'],false);
proven=$.fn(function(c){let r;let $t1;r=($.t($t1=$.m_get(c,'ref'))?$t1:$.D([]));
return ($.in($.gk(c,'cause'),CAUSES)&&(()=>{for(let $t2=$.it($.ix($.ix(CAUSES,$.gk(c,'cause')),2)),$t3=0;$t3<$t2.length;$t3++){const k=$t2[$t3];if(!($.m_get(r,k)!=null))return false;}return true;})());
},['c'],false);
fresh=$.fn(function(v,year){return $.D([['v',$.b_list(v)],['last',null],['big',null],['since',$.D([])],['year',year]]);
},['v','year'],false);
step=(($t4)=>$.fn(function(state,year,cands,named=$t4,press=false){let s,ok,log,put,big,kind,seen,c,now,k,due,i,t,w,_;s=$.dm(state,$.D([['v',$.b_list($.gk(state,'v'))],['since',$.dm($.gk(state,'since'))],['year',year]]));
ok=(()=>{const $r=[];for(let $t5=$.it(cands),$t6=0;$t6<$t5.length;$t6++){const c=$t5[$t6];if(($.t(proven(c))&&$.t($.ne($.ix($.gk(s,'v'),$.gk(c,'part')),$.gk(c,'to'))))){$r.push(c);}}return $r;})();
log=[];
put=$.fn(function(c,since){$.m_append(log,$.D([['year',year],['part',$.gk(c,'part')],['old',$.ix($.gk(s,'v'),$.gk(c,'part'))],['to',$.gk(c,'to')],['cause',$.gk(c,'cause')],['ref',$.gk(c,'ref')],['since',since]]));
$.set($.gk(s,'v'),$.gk(c,'part'),$.gk(c,'to'));
$.set(s,'last',year);
$.set(s,'since',(()=>{const $r=$.D();for(let $t7=$.it($.m_items($.gk(s,'since'))),$t8=0;$t8<$t7.length;$t8++){const $t9=$.u($t7[$t8]);const k=$t9[0];const t=$t9[1];if($.t($.ne($.ix(k,0),$.gk(c,'part')))){$r.set(k,t);}}return $r;})());
},['c','since'],false);
big=$.b_sorted((()=>{const $r=[];for(let $t10=$.it(ok),$t11=0;$t11<$t10.length;$t11++){const c=$t10[$t11];if($.t($.ix($.ix(CAUSES,$.gk(c,'cause')),1))){$r.push(c);}}return $r;})(),((c)=>$.m_index(ORDER,$.gk(c,'cause'))),false);
if(($.t(big)&&(($.gk(s,'big')==null)||$.t($.ge($.sub(year,$.gk(s,'big')),$.mul($.gk(P,'REST'),$.gk(P,'GEN'))))))){{const $t12=$.gk($.ix(big,0),'cause'),$t13=$.b_set();kind=$t12;seen=$t13;}
for(let $t14=$.it(big),$t15=0;$t15<$t14.length;$t15++){c=$t14[$t15];if(($.t($.eq($.gk(c,'cause'),kind))&&!$.in($.gk(c,'part'),seen)&&$.t($.lt($.b_len(seen),$.gk(P,'BIG'))))){$.m_add(seen,$.gk(c,'part'));
put(c,year);
}
}
$.set(s,'big',year);
}
now=$.D([]);
for(let $t16=$.it(ok),$t17=0;$t17<$t16.length;$t17++){c=$t16[$t17];if((!$.t($.ix($.ix(CAUSES,$.gk(c,'cause')),1))&&$.t($.ne($.ix($.gk(s,'v'),$.gk(c,'part')),$.gk(c,'to'))))){k=[$.gk(c,'part'),$.gk(c,'to'),$.gk(c,'cause')];
$.m_setdefault(now,k,[$.m_get($.gk(s,'since'),k,year),c]);
}
}
$.set(s,'since',(()=>{const $r=$.D();for(let $t18=$.it($.m_items(now)),$t19=0;$t19<$t18.length;$t19++){const $t20=$.u($t18[$t19]);const k=$t20[0];const $t21=$.u($t20[1]);const t=$t21[0];const _=$t21[1];$r.set(k,t);}return $r;})());
if(($.t(log)||(($.gk(s,'last')!=null)&&$.t($.lt($.sub(year,$.gk(s,'last')),$.mul($.gk(P,'HOLD'),$.gk(P,'GEN'))))))){return [s,log];
}
due=[];
for(let $t22=$.it($.m_items(now)),$t23=0;$t23<$t22.length;$t23++){i=$t23;const $t24=$.u($t22[$t23]);k=$t24[0];const $t25=$.u($t24[1]);t=$t25[0];c=$t25[1];w=wait($.gk(c,'cause'),$.in($.gk(c,'part'),named),press);
if($.t($.ge($.sub(year,t),w))){$.m_append(due,[$.neg($.sub($.sub(year,t),w)),i,t,c]);
}
}
if($.t(due)){{const $t26=$.u($.b_mink(due,((d)=>$.sl(d,null,2,null))));_=$t26[0];_=$t26[1];t=$t26[2];c=$t26[3];}
put(c,t);
}
return [s,log];
},['state','year','cands','named','press'],false))([]);
alike=$.fn(function(a,b){if((!$.t(a)||!$.t(b))){return 0;
}
return $.fd($.mul($.b_sum((()=>{const $r=[];for(let $t27=$.it($.b_zip(a,b)),$t28=0;$t28<$t27.length;$t28++){const $t29=$.u($t27[$t28]);const x=$t29[0];const y=$t29[1];$r.push($.eq(x,y));}return $r;})()),1000),$.b_len(a));
},['a','b'],false);
shares=$.fn(function(src,n){let out,x;out=$.mul([0],n);
for(let $t30=$.it(src),$t31=0;$t31<$t30.length;$t31++){x=$t30[$t31];{const $t32=out,$t33=x;$.set($t32,$t33,$.iadd($.ix($t32,$t33),1));}
}
return (()=>{const $r=[];for(let $t34=$.it(out),$t35=0;$t35<$t34.length;$t35++){const x=$t34[$t35];$r.push($.fd($.mul(x,1000),Math.max(1,$.b_len(src))));}return $r;})();
},['src','n'],false);
belongs=$.fn(function(pictures,scripts){let n,p;n=$.b_len($.ix(pictures,0));
p=(()=>{const $r=[];for(let $t36=0,$t37=n;$t36<$t37;$t36++){const i=$t36;$r.push($.fd($.b_sum((()=>{const $r=[];for(let $t38=$.it(pictures),$t39=0;$t39<$t38.length;$t39++){const x=$t38[$t39];$r.push($.ix(x,i));}return $r;})()),$.b_len(pictures)));}return $r;})();
return (!$.t(scripts)?p:(()=>{const $r=[];for(let $t40=0,$t41=n;$t40<$t41;$t40++){const i=$t40;$r.push($.fd($.add($.mul($.ix(p,i),6),$.fd($.mul(4000,$.m_count(scripts,i)),$.b_len(scripts))),10));}return $r;})());
},['pictures','scripts'],false);
audit=$.fn(function(first,log){let e,v,last,big,years,y,L,kinds,x;{const $t42=[],$t43=$.b_list(first),$t44=null,$t45=null;e=$t42;v=$t43;last=$t44;big=$t45;}
years=$.b_sorted((()=>{const $r=$.b_set();for(let $t46=$.it(log),$t47=0;$t47<$t46.length;$t47++){const x=$t46[$t47];$r.add($.gk(x,'year'));}return $r;})(),null,false);
for(let $t48=$.it(years),$t49=0;$t49<$t48.length;$t49++){y=$t48[$t49];L=(()=>{const $r=[];for(let $t50=$.it(log),$t51=0;$t51<$t50.length;$t51++){const x=$t50[$t51];if($.t($.eq($.gk(x,'year'),y))){$r.push(x);}}return $r;})();
kinds=(()=>{const $r=$.b_set();for(let $t52=$.it(L),$t53=0;$t53<$t52.length;$t53++){const x=$t52[$t53];$r.add($.ix($.m_get(CAUSES,$.gk(x,'cause'),[0,null]),1));}return $r;})();
for(let $t54=$.it(L),$t55=0;$t55<$t54.length;$t55++){x=$t54[$t55];if(!$.t(proven(x))){$.m_append(e,[y,'沒有憑據']);
}
if($.t($.ne($.ix(v,$.gk(x,'part')),$.gk(x,'old')))){$.m_append(e,[y,'接不上前一個樣子']);
}
$.set(v,$.gk(x,'part'),$.gk(x,'to'));
if(!$.t($.ix($.ix(CAUSES,$.gk(x,'cause')),1))){if($.t($.lt($.sub(y,$.gk(x,'since')),$.mul($.gk(P,'HOLD'),$.gk(P,'GEN'))))){$.m_append(e,[y,'壓力沒滿三代']);
}
if(((last!=null)&&$.t($.lt($.sub(y,last),$.mul($.gk(P,'HOLD'),$.gk(P,'GEN')))))){$.m_append(e,[y,'離上次改變太近']);
}
}
}
if($.t($.eq(kinds,$.b_set([true])))){if($.t($.gt($.b_len(L),$.gk(P,'BIG')))){$.m_append(e,[y,'一次改太多']);
}
if(((big!=null)&&$.t($.lt($.sub(y,big),$.mul($.gk(P,'REST'),$.gk(P,'GEN')))))){$.m_append(e,[y,'兩件大事太近']);
}
big=y;
}else if(($.b_len(L)>1)){$.m_append(e,[y,'慢的原因一次只能改一個']);
}

last=y;
}
return [e,v];
},['first','log'],false);
};
MODS['mark_rules_candidate']=($X,$)=>{'use strict';let P,CAUSES,KEEPS,WHY_END,fresh,step,reach,add,merge,worn,heir,audit;
$X.exp('mark_rules_candidate',{P:[()=>P,$v=>{P=$v}],CAUSES:[()=>CAUSES,$v=>{CAUSES=$v}],KEEPS:[()=>KEEPS,$v=>{KEEPS=$v}],WHY_END:[()=>WHY_END,$v=>{WHY_END=$v}],fresh:[()=>fresh,$v=>{fresh=$v}],step:[()=>step,$v=>{step=$v}],reach:[()=>reach,$v=>{reach=$v}],add:[()=>add,$v=>{add=$v}],merge:[()=>merge,$v=>{merge=$v}],worn:[()=>worn,$v=>{worn=$v}],heir:[()=>heir,$v=>{heir=$v}],audit:[()=>audit,$v=>{audit=$v}]});

P=$.D([['GEN',30],['HOLD',3],['MOST',3],['REACH',[2,3,5]],['BAND',8],['EVEN',600],['WEAR',[900,1900]]]);
CAUSES=$.D([['own',['拿身邊最要緊的東西當記號',true,['what']]],['clash',['附近有別人畫一樣的，分不清',false,['with']]],['same',['附近有同名的地方，加上地形',false,['with','land']]],['split',['分家，在老記號上加自己的',true,['from']]],['ally',['兩群人合成一群，記號並排',true,['with']]],['sign',['有了文字，記號變成字',true,['unit']]],['record',['寫進簿冊要分得清，單名變雙名',false,['unit']]],['town',['有了城、埠、關這些東西，名字跟著加',false,['realm']]]]);
KEEPS=$.D([['word',['shape','sense']],['syllable',['shape','sound']],['abugida',['shape','first']],['consonant',['shape','first']],['phone',['shape','first']],['feature',[]]]);
WHY_END=$.D([['found','建了國'],['absorb','併進別國'],['ally','併進別的部落'],['gone','沒有人了'],['settle','有了印刷和機器，改論地方，不再論部落']]);
fresh=$.fn(function(pics,year,what){let e;if((!$.t(pics)||$.t($.gt($.b_len(pics),$.gk(P,'MOST'))))){throw new Error('記號要有一到三張圖');
}
e=$.D([['year',year],['pics',$.b_list(pics)],['cause','own'],['ref',$.D([['what',what]])],['since',year]]);
return [$.D([['pics',$.b_list(pics)],['at',year],['wait',$.D([])],['done',false]]),e];
},['pics','year','what'],false);
step=$.fn(function(s,year,cands){let hold,ok,c,k,big,wait;if($.t($.gk(s,'done'))){return [s,null];
}
hold=$.mul($.gk(P,'GEN'),$.gk(P,'HOLD'));
ok=[];
for(let $t1=$.it(cands),$t2=0;$t2<$t1.length;$t2++){c=$t1[$t2];k=$.m_get(CAUSES,$.gk(c,'cause'));
if((!$.t(k)||($.gk(c,'cause')==='own')||(()=>{for(let $t3=$.it($.ix(k,2)),$t4=0;$t4<$t3.length;$t4++){const n=$t3[$t4];if(($.m_get($.gk(c,'ref'),n)==null))return true;}return false;})())){continue;
}
if((($.gk(c,'cause')!=='sign')&&($.t($.gt($.b_len($.gk(c,'pics')),$.gk(P,'MOST')))||($.t($.eq($.gk(c,'pics'),$.gk(s,'pics')))&&!$.in($.gk(c,'cause'),['record','town']))))){continue;
}
$.m_append(ok,c);
}
big=(()=>{for(let $t5=$.it(ok),$t6=0;$t6<$t5.length;$t6++){const c=$t5[$t6];if($.t($.ix($.ix(CAUSES,$.gk(c,'cause')),1))){return c;}}return null;})();
if($.t(big)){s=$.D([['pics',$.b_list($.gk(big,'pics'))],['at',year],['wait',$.D([])],['done',($.gk(big,'cause')==='sign')]]);
return [s,$.D([['year',year],['pics',$.b_list($.gk(big,'pics'))],['cause',$.gk(big,'cause')],['ref',$.dm($.gk(big,'ref'))],['since',year]])];
}
wait=$.D([]);
for(let $t7=$.it(ok),$t8=0;$t8<$t7.length;$t8++){c=$t7[$t8];k=[$.gk(c,'cause'),$.b_tuple($.gk(c,'pics'))];
$.set(wait,k,$.m_get($.gk(s,'wait'),k,year));
}
for(let $t9=$.it(ok),$t10=0;$t10<$t9.length;$t10++){c=$t9[$t10];k=[$.gk(c,'cause'),$.b_tuple($.gk(c,'pics'))];
if(($.t($.ge($.sub(year,$.ix(wait,k)),$.add(hold,$.m_get(c,'more',0))))&&$.t($.ge($.sub(year,$.gk(s,'at')),hold)))){return [$.D([['pics',$.b_list($.gk(c,'pics'))],['at',year],['wait',$.D([])],['done',false]]),$.D([['year',year],['pics',$.b_list($.gk(c,'pics'))],['cause',$.gk(c,'cause')],['ref',$.dm($.gk(c,'ref'))],['since',$.ix(wait,k)]])];
}
}
return [$.dm(s,$.D([['wait',wait]])),null];
},['s','year','cands'],false);
reach=$.fn(function(bronze,iron){return $.ix($.gk(P,'REACH'),($.t(iron)?2:($.t(bronze)?1:0)));
},['bronze','iron'],false);
add=$.fn(function(pics,more){let o,x;o=$.b_list(pics);
for(let $t11=$.it(more),$t12=0;$t12<$t11.length;$t12++){x=$t11[$t12];if((!$.in(x,o)&&$.t($.lt($.b_len(o),$.gk(P,'MOST'))))){$.m_append(o,x);
}
}
return o;
},['pics','more'],false);
merge=$.fn(function(big,small,share){return ($.t($.ge(share,$.gk(P,'EVEN')))?add(big,$.sl(small,null,1,null)):$.b_list(big));
},['big','small','share'],false);
worn=$.fn(function(years){return $.b_sum((()=>{const $r=[];for(let $t13=$.it($.gk(P,'WEAR')),$t14=0;$t14<$t13.length;$t14++){const w=$t13[$t14];$r.push($.ge(years,w));}return $r;})());
},['years'],false);
heir=$.fn(function(unit,first,word){let k;k=$.ix(KEEPS,unit);
if(!$.t(k)){return false;
}
if($.in('first',k)){return ($.t(word)?$.eq($.ix(word,0),first):false);
}
return true;
},['unit','first','word'],false);
audit=$.fn(function(log){let bad,hold,i,e,k;bad=[];
hold=$.mul($.gk(P,'GEN'),$.gk(P,'HOLD'));
for(let $t15=$.it(log),$t16=0;$t16<$t15.length;$t16++){i=$t16;e=$t15[$t16];k=$.m_get(CAUSES,$.gk(e,'cause'));
if(!$.t(k)){$.m_append(bad,[i,'不認得的原因']);
continue;
}
if((()=>{for(let $t17=$.it($.ix(k,2)),$t18=0;$t18<$t17.length;$t18++){const n=$t17[$t18];if(($.m_get($.gk(e,'ref'),n)==null))return true;}return false;})()){$.m_append(bad,[i,'沒有憑據']);
}
if((!$.t($.ix(k,1))&&$.t($.lt($.sub($.gk(e,'year'),$.gk(e,'since')),hold)))){$.m_append(bad,[i,'不滿三代']);
}
if($.t($.gt($.b_len($.gk(e,'pics')),$.gk(P,'MOST')))){$.m_append(bad,[i,'圖太多']);
}
if(((i!==0)&&$.t($.gt($.gk($.ix(log,(i-1)),'year'),$.gk(e,'year'))))){$.m_append(bad,[i,'時間倒退']);
}
if(((i!==0)&&!$.t($.ix(k,1))&&!$.in($.gk(e,'cause'),['record','town'])&&$.t($.lt($.sub($.gk(e,'year'),$.gk($.ix(log,(i-1)),'year')),hold)))){$.m_append(bad,[i,'改得太密']);
}
if(((()=>{for(let $t19=$.it($.sl(log,null,i,null)),$t20=0;$t20<$t19.length;$t20++){const p=$t19[$t20];if(($.gk(p,'cause')==='sign'))return true;}return false;})()&&!$.in($.gk(e,'cause'),['record','town']))){$.m_append(bad,[i,'變成字以後又改記號']);
}
}
return bad;
},['log'],false);
};
MODS['ledger_rules_candidate']=($X,$)=>{'use strict';let P,STAGES,CAUSES,ORDER,fresh,wants,coins,step,audit,numeral,value,ink;
$X.exp('ledger_rules_candidate',{P:[()=>P,$v=>{P=$v}],STAGES:[()=>STAGES,$v=>{STAGES=$v}],CAUSES:[()=>CAUSES,$v=>{CAUSES=$v}],ORDER:[()=>ORDER,$v=>{ORDER=$v}],fresh:[()=>fresh,$v=>{fresh=$v}],wants:[()=>wants,$v=>{wants=$v}],coins:[()=>coins,$v=>{coins=$v}],step:[()=>step,$v=>{step=$v}],audit:[()=>audit,$v=>{audit=$v}],numeral:[()=>numeral,$v=>{numeral=$v}],value:[()=>value,$v=>{value=$v}],ink:[()=>ink,$v=>{ink=$v}]});

P=$.D([['GEN',30],['HOLD',3],['BREW',8],['LOADS',[300,900,2000,4000]],['GOODS',3],['GROUPS',3],['TONGUE',150],['CROWD',8],['TITHE',4],['SHARE',60],['FADE',400]]);
STAGES=['記在心裡','刻痕計數','數字加貨物','再加徽記','有了文字'];
CAUSES=$.D([['many',['東西多到記不住',1,['loads']]],['kinds',['貨不只一種，光有數目不夠',2,['goods']]],['strangers',['和好幾群人來往，要分清是誰的',3,['groups']]],['copy',['跟做買賣的對方學記法',null,['via']]],['names',['徽記分不清是哪個人，外地的名字也畫不出來，只好照聲音寫',4,['tongue','groups','since']]],['learn',['做買賣的對方會寫，跟著學',4,['via']]],['idea',['看過別人寫字，照自己的話另造一套',4,['via']]],['rule',['管這裡的國家要寫簿冊',4,['realm']]],['faith',['經書跟著信仰來',4,['via']]],['school',['有了機器和學校才學寫字',4,['year']]],['fade',['往來少了，沒人再這樣記',0,['loads']]]]);
ORDER=['names','learn','idea','rule','faith','school','strangers','kinds','many','copy','fade'];
fresh=$.fn(function(year){return $.D([['stage',0],['at',year],['wait',$.D([])]]);
},['year'],false);
wants=$.fn(function(stage,loads,goods,groups){let L;L=$.gk(P,'LOADS');
if(($.t($.eq(stage,0))&&$.t($.ge(loads,$.ix(L,0))))){return 'many';
}
if(($.t($.eq(stage,1))&&$.t($.ge(loads,$.ix(L,1)))&&$.t($.ge(goods,$.gk(P,'GOODS'))))){return 'kinds';
}
if(($.t($.eq(stage,2))&&$.t($.ge(loads,$.ix(L,2)))&&$.t($.ge(groups,$.gk(P,'GROUPS'))))){return 'strangers';
}
return null;
},['stage','loads','goods','groups'],false);
coins=$.fn(function(stage,since,year,loads,tongue,groups,store){let $t1,$t2,$t3,$t4;return ($.t(store)?($.t($t4=$.eq(stage,3))?($.t($t3=$.ge($.sub(year,since),$.mul($.gk(P,'BREW'),$.gk(P,'GEN'))))?($.t($t2=$.ge(loads,$.ix($.gk(P,'LOADS'),3)))?($.t($t1=$.ge(tongue,$.gk(P,'TONGUE')))?$t1:$.ge(groups,$.gk(P,'CROWD'))):$t2):$t3):$t4):false);
},['stage','since','year','loads','tongue','groups','store'],false);
step=$.fn(function(s,year,cands){let hold,ok,c,k,to,wait,t;if($.t($.eq($.gk(s,'stage'),4))){return [s,null];
}
hold=$.mul($.gk(P,'GEN'),$.gk(P,'HOLD'));
ok=[];
for(let $t5=$.it(cands),$t6=0;$t6<$t5.length;$t6++){c=$t5[$t6];k=$.m_get(CAUSES,$.gk(c,'cause'));
if((!$.t(k)||(()=>{for(let $t7=$.it($.ix(k,2)),$t8=0;$t8<$t7.length;$t8++){const n=$t7[$t8];if(($.m_get($.gk(c,'ref'),n)==null))return true;}return false;})())){continue;
}
to=($.t($.eq($.ix(k,1),0))?$.sub($.gk(s,'stage'),1):(($.ix(k,1)==null)?$.add($.gk(s,'stage'),1):$.ix(k,1)));
if(($.t($.lt(to,0))||$.t($.eq(to,$.gk(s,'stage')))||(($.ix(k,1)==null)&&$.t($.gt(to,3)))||($.in($.ix(k,1),[1,2,3])&&$.t($.ne(to,$.add($.gk(s,'stage'),1)))))){continue;
}
$.m_append(ok,[c,to]);
}
wait=(()=>{const $r=$.D();for(let $t9=$.it(ok),$t10=0;$t10<$t9.length;$t10++){const $t11=$.u($t9[$t10]);const c=$t11[0];const _=$t11[1];$r.set($.gk(c,'cause'),$.m_get($.gk(s,'wait'),$.gk(c,'cause'),year));}return $r;})();
for(let $t12=$.it($.b_sorted(ok,((x)=>$.m_index(ORDER,$.gk($.ix(x,0),'cause'))),false)),$t13=0;$t13<$t12.length;$t13++){const $t14=$.u($t12[$t13]);c=$t14[0];to=$t14[1];t=$.ix(wait,$.gk(c,'cause'));
if(($.t($.ge($.sub(year,t),$.add(hold,$.m_get(c,'more',0))))&&$.t($.ge($.sub(year,$.gk(s,'at')),hold)))){return [$.D([['stage',to],['at',year],['wait',$.D([])]]),$.D([['year',year],['old',$.gk(s,'stage')],['to',to],['cause',$.gk(c,'cause')],['ref',$.dm($.gk(c,'ref'))],['since',t]])];
}
}
return [$.dm(s,$.D([['wait',wait]])),null];
},['s','year','cands'],false);
audit=$.fn(function(log){let bad,stage,at,i,e,k;{const $t15=[],$t16=0,$t17=null;bad=$t15;stage=$t16;at=$t17;}
for(let $t18=$.it(log),$t19=0;$t19<$t18.length;$t19++){i=$t19;e=$t18[$t19];k=$.m_get(CAUSES,$.gk(e,'cause'));
if(!$.t(k)){$.m_append(bad,[i,'不認得的原因']);
continue;
}
if((()=>{for(let $t20=$.it($.ix(k,2)),$t21=0;$t21<$t20.length;$t21++){const n=$t20[$t21];if(($.m_get($.gk(e,'ref'),n)==null))return true;}return false;})()){$.m_append(bad,[i,'沒有憑據']);
}
if($.t($.lt($.sub($.gk(e,'year'),$.gk(e,'since')),$.mul($.gk(P,'GEN'),$.gk(P,'HOLD'))))){$.m_append(bad,[i,'不滿三代']);
}
if(((at!=null)&&$.t($.lt($.sub($.gk(e,'year'),at),$.mul($.gk(P,'GEN'),$.gk(P,'HOLD')))))){$.m_append(bad,[i,'改得太密']);
}
if($.t($.ne($.gk(e,'old'),stage))){$.m_append(bad,[i,'接不上']);
}
if(($.t($.ne($.gk(e,'to'),4))&&$.t($.ne($.b_abs($.sub($.gk(e,'to'),$.gk(e,'old'))),1)))){$.m_append(bad,[i,'跳步']);
}
if($.t($.eq(stage,4))){$.m_append(bad,[i,'有了文字以後又變']);
}
{const $t22=$.gk(e,'to'),$t23=$.gk(e,'year');stage=$t22;at=$t23;}
}
return bad;
},['log'],false);
numeral=$.fn(function(n,sys){let out,v,g,b,ds,i;if($.t($.lt(n,1))){return ((($.gk(sys,'kind')==='place')&&$.t($.m_get(sys,'zero')))?[['0',1]]:[]);
}
out=[];
if(($.gk(sys,'kind')==='add')){for(let $t24=$.it($.b_sorted($.gk(sys,'signs'),null,true)),$t25=0;$t25<$t24.length;$t25++){const $t26=$.u($t24[$t25]);v=$t26[0];g=$t26[1];if($.t($.ge(n,v))){$.m_append(out,[g,$.fd(n,v)]);
n=$.mod(n,v);
}
}
return out;
}
b=$.gk(sys,'base');
ds=[];
while($.t(n)){$.m_append(ds,$.mod(n,b));
n=$.fd(n,b);
}
if(($.gk(sys,'kind')==='place')){return (()=>{const $r=[];for(let $t27=$.it($.b_reversed(ds)),$t28=0;$t28<$t27.length;$t28++){const d=$t27[$t28];$r.push(($.t($.m_get(sys,'digits'))?[$.b_str(d),1]:['k',d]));}return $r;})();
}
for(let $t29=$.it($.b_range(($.b_len(ds)-1),(-1),(-1))),$t30=0;$t30<$t29.length;$t30++){i=$t29[$t30];if($.t($.ix(ds,i))){if(!((i!==0)&&$.t($.eq($.ix(ds,i),1))&&!$.t(out)&&$.t($.m_get(sys,'bare')))){$.m_append(out,[$.pct('d%d',$.ix(ds,i)),1]);
}
if((i!==0)){$.m_append(out,[$.pct('u%d',i),1]);
}
}
}
return out;
},['n','sys'],false);
value=$.fn(function(t,sys){let v,b,n,g,k,d,_;let $t44;if(($.gk(sys,'kind')==='add')){v=(()=>{const $r=$.D();for(let $t31=$.it($.gk(sys,'signs')),$t32=0;$t32<$t31.length;$t32++){const $t33=$.u($t31[$t32]);const x=$t33[0];const g=$t33[1];$r.set(g,x);}return $r;})();
return $.b_sum((()=>{const $r=[];for(let $t34=$.it(t),$t35=0;$t35<$t34.length;$t35++){const $t36=$.u($t34[$t35]);const g=$t36[0];const k=$t36[1];$r.push($.mul($.ix(v,g),k));}return $r;})());
}
b=$.gk(sys,'base');
if(($.gk(sys,'kind')==='place')){n=0;
for(let $t37=$.it(t),$t38=0;$t38<$t37.length;$t38++){const $t39=$.u($t37[$t38]);g=$t39[0];k=$t39[1];n=$.add($.mul(n,b),(($.t($.m_get(sys,'digits'))||(g==='0'))?$.b_int(g):k));
}
return n;
}
{const $t40=0;n=$t40;d=$t40;}
for(let $t41=$.it(t),$t42=0;$t42<$t41.length;$t42++){const $t43=$.u($t41[$t42]);g=$t43[0];_=$t43[1];if(($.ix(g,0)==='d')){d=$.b_int($.sl(g,1,null,null));
}else {n=$.iadd(n,$.mul(($.t($t44=d)?$t44:1),$.pow(b,$.b_int($.sl(g,1,null,null)))));
d=0;
}
}
return $.add(n,d);
},['t','sys'],false);
ink=$.fn(function(t){return $.b_sum((()=>{const $r=[];for(let $t45=$.it(t),$t46=0;$t46<$t45.length;$t46++){const $t47=$.u($t45[$t46]);const _=$t47[0];const k=$t47[1];$r.push($.max2(1,k));}return $r;})());
},['t'],false);
};
MODS['verse_rules_candidate']=($X,$)=>{'use strict';let SR,P,WORDS,VERSE,LEVELS,GLIDE,level,tail,onset,beats,odds,near,hear,read,across,old_readers,mean,craft,state,verdict;
$X.exp('verse_rules_candidate',{SR:[()=>SR,$v=>{SR=$v}],P:[()=>P,$v=>{P=$v}],WORDS:[()=>WORDS,$v=>{WORDS=$v}],VERSE:[()=>VERSE,$v=>{VERSE=$v}],LEVELS:[()=>LEVELS,$v=>{LEVELS=$v}],GLIDE:[()=>GLIDE,$v=>{GLIDE=$v}],level:[()=>level,$v=>{level=$v}],tail:[()=>tail,$v=>{tail=$v}],onset:[()=>onset,$v=>{onset=$v}],beats:[()=>beats,$v=>{beats=$v}],odds:[()=>odds,$v=>{odds=$v}],near:[()=>near,$v=>{near=$v}],hear:[()=>hear,$v=>{hear=$v}],read:[()=>read,$v=>{read=$v}],across:[()=>across,$v=>{across=$v}],old_readers:[()=>old_readers,$v=>{old_readers=$v}],mean:[()=>mean,$v=>{mean=$v}],craft:[()=>craft,$v=>{craft=$v}],state:[()=>state,$v=>{state=$v}],verdict:[()=>verdict,$v=>{verdict=$v}]});


try{{const $t1=$X.imp('src');SR=$t1.script_rules_candidate;}
}catch($e){SR=$X.imp('script_rules_candidate');
}
P=$.D([['CLEAR',200],['BLUR',340],['HALF',500],['BRUSH',500],['PACE',1700],['WHOLE',900],['TORN',400],['KEPT',$.D([['base',4000],['daily',3000],['plain',1500],['echo',800],['book',800]])],['LEARN',30],['ALLOW',100]]);
WORDS=$.D([['base',['代詞和數目',10000,'我、有、不、一']],['daily',['天天說的',3500,'日、水、手、火']],['plain',['不常說的',1800,'林、鹿、絲、橋']],['echo',['學聲音的',1000,'風聲、水聲、鈴聲']],['book',['書上的雅詞',750,'于、舟、寒、故']]]);
VERSE=$.D([['rhyme',['押韻','每行最後一個音像不像']],['tone',['平仄','每個字是平還是仄']],['pun',['諧音','兩個詞同音，一個字面、一個心事']],['head',['頭韻','開頭的音一樣']],['beat',['數音節','每行有幾個音節']],['pair',['對句','兩句的意思對著走，不靠聲音']],['echo',['像聲音的詞','念起來像那個聲音']]]);
LEVELS=[[800,'懂'],[500,'懂大意'],[200,'只認得幾個詞'],[0,'不懂']];
GLIDE=$.b_set('iuyɪʊʏɨɯ');
level=$.fn(function(v){return (()=>{for(let $t2=$.it(LEVELS),$t3=0;$t3<$t2.length;$t3++){const i=$t3;const $t4=$.u($t2[$t3]);const a=$t4[0];const _=$t4[1];if($.t($.ge(v,a))){return i;}}return $.stop();})();
},['v'],false);
tail=$.fn(function(gs){let b,a;b=$.b_len(gs);
while(((b!==0)&&!$.t(SR.is_v($.ix(gs,(b-1)))))){b=(b-1);
}
a=b;
while(((a!==0)&&$.t(SR.is_v($.ix(gs,(a-1)))))){a=(a-1);
}
while((((b-a)>1)&&$.in($.ix($.ix(gs,a),0),GLIDE))){a=(a+1);
}
return ((b!==0)?$.b_tuple((()=>{const $r=[];for(let $t5=$.it($.sl(gs,a,null,null)),$t6=0;$t6<$t5.length;$t6++){const g=$t5[$t6];$r.push($.m_replace($.m_replace(g,'ː',''),'ʷ',''));}return $r;})()):[]);
},['gs'],false);
onset=$.fn(function(gs){return (($.t(gs)&&!$.t(SR.is_v($.ix(gs,0))))?$.ix($.ix(gs,0),0):'');
},['gs'],false);
beats=$.fn(function(gs){return $.b_sum((()=>{const $r=[];for(let $t7=$.it(gs),$t8=0;$t8<$t7.length;$t8++){const i=$t8;const g=$t7[$t8];if(($.t(SR.is_v(g))&&!((i!==0)&&$.t(SR.is_v($.ix(gs,(i-1))))))){$r.push(1);}}return $r;})());
},['gs'],false);
odds=$.fn(function(kind,years,pace){return $.b_round((1000*(1-Math.exp($.div($.mul($.div($.mul((-$.log(2)),years),$.ix($.ix(WORDS,kind),1)),pace),$.gk(P,'PACE'))))));
},['kind','years','pace'],false);
near=$.fn(function(a,b){let d;d=SR.dist(a,b);
return ($.t($.le(d,$.gk(P,'CLEAR')))?1000:($.t($.le(d,$.gk(P,'BLUR')))?$.gk(P,'HALF'):0));
},['a','b'],false);
hear=$.fn(function(old,new$,said){return ($.t(said)?near(old,new$):0);
},['old','new','said'],false);
read=$.fn(function(unit,old,new$,said,drift=false,lost=0,kind='daily'){if((unit==='word')){return ($.t(said)?1000:(($.t(drift)||$.t($.gt(lost,$.ix($.gk(P,'KEPT'),kind))))?0:$.gk(P,'HALF')));
}
return ($.t(said)?near(SR.project(unit,...$.it(old)),SR.project(unit,...$.it(new$))):0);
},['unit','old','new','said','drift','lost','kind'],false);
across=$.fn(function(unit){return ((unit==='word')?$.gk(P,'BRUSH'):0);
},['unit'],false);
old_readers=$.fn(function(years){return ($.t($.ge(years,$.mul($.gk(P,'LEARN'),10)))?0:$.b_round($.mul(1000,$.pow(0.5,$.div(years,$.gk(P,'LEARN'))))));
},['years'],false);
mean=$.fn(function(v){return ($.t(v)?$.fd($.b_sum(v),$.b_len(v)):0);
},['v'],false);
craft=$.fn(function(kind,now,plan){let f,ok,al,g,k,i,j,bad;if((kind==='rhyme'||kind==='head'||kind==='pun')){f=$.ix($.D([['rhyme',tail],['head',onset],['pun',$.b_tuple]]),kind);
{const $t9=0;ok=$t9;al=$t9;}
for(let $t10=$.it(plan),$t11=0;$t11<$t10.length;$t11++){g=$t10[$t11];k=(()=>{const $r=[];for(let $t12=$.it(g),$t13=0;$t13<$t12.length;$t13++){const i=$t12[$t13];$r.push(($.t($.m_get(now,i))?f($.ix(now,i)):[]));}return $r;})();
for(let $t14=0,$t15=$.b_len(k);$t14<$t15;$t14++){i=$t14;for(let $t16=0,$t17=i;$t16<$t17;$t16++){j=$t16;al=(al+1);
ok=$.iadd(ok,($.t($.ix(k,i))?$.eq($.ix(k,i),$.ix(k,j)):false));
}
}
}
return ((al!==0)?$.fd($.mul(ok,1000),al):0);
}
if((kind==='beat')){return $.fd($.mul($.b_sum((()=>{const $r=[];for(let $t18=$.it(plan),$t19=0;$t19<$t18.length;$t19++){const $t20=$.u($t18[$t19]);const g=$t20[0];const n=$t20[1];$r.push($.eq($.b_sum((()=>{const $r=[];for(let $t21=$.it(g),$t22=0;$t22<$t21.length;$t22++){const i=$t21[$t22];$r.push(beats($.ix(now,i)));}return $r;})()),n));}return $r;})()),1000),$.b_len(plan));
}
if((kind==='tone')){bad=$.fd($.mul($.b_sum((()=>{const $r=[];for(let $t23=$.it(plan),$t24=0;$t24<$t23.length;$t24++){const $t25=$.u($t23[$t24]);const i=$t25[0];const flat=$t25[1];$r.push($.ne($.ix(now,i),flat));}return $r;})()),1000),$.b_len(plan));
return $.max2(0,$.sub(1000,$.fd($.mul(bad,1000),$.mul($.gk(P,'ALLOW'),4))));
}
return ((kind==='pair')?mean((()=>{const $r=[];for(let $t26=$.it(plan),$t27=0;$t27<$t26.length;$t27++){const $t28=$.u($t26[$t27]);const i=$t28[0];const j=$t28[1];$r.push($.min2($.ix(now,i),$.ix(now,j)));}return $r;})()):mean((()=>{const $r=[];for(let $t29=$.it(plan),$t30=0;$t30<$t29.length;$t30++){const i=$t29[$t30];$r.push($.ix(now,i));}return $r;})()));
},['kind','now','plan'],false);
state=$.fn(function(v){return ($.t($.ge(v,$.gk(P,'WHOLE')))?0:($.t($.ge(v,$.gk(P,'TORN')))?1:2));
},['v'],false);
verdict=$.fn(function(ear,eye){let a,b;{const $t31=$.ge(ear,$.ix($.ix(LEVELS,1),0)),$t32=$.ge(eye,$.ix($.ix(LEVELS,1),0));a=$t31;b=$t32;}
return (($.t(a)&&$.t(b))?0:($.t(b)?1:($.t(a)?2:3)));
},['ear','eye'],false);
};
MODS['turn_rules_candidate']=($X,$)=>{'use strict';let SR,P,SENSE,CAUSES,KINDS,fresh,cap,pull,chief,easier,hold,grow,step,lean,restyle,turned,audit;
$X.exp('turn_rules_candidate',{SR:[()=>SR,$v=>{SR=$v}],P:[()=>P,$v=>{P=$v}],SENSE:[()=>SENSE,$v=>{SENSE=$v}],CAUSES:[()=>CAUSES,$v=>{CAUSES=$v}],KINDS:[()=>KINDS,$v=>{KINDS=$v}],fresh:[()=>fresh,$v=>{fresh=$v}],cap:[()=>cap,$v=>{cap=$v}],pull:[()=>pull,$v=>{pull=$v}],chief:[()=>chief,$v=>{chief=$v}],easier:[()=>easier,$v=>{easier=$v}],hold:[()=>hold,$v=>{hold=$v}],grow:[()=>grow,$v=>{grow=$v}],step:[()=>step,$v=>{step=$v}],lean:[()=>lean,$v=>{lean=$v}],restyle:[()=>restyle,$v=>{restyle=$v}],turned:[()=>turned,$v=>{turned=$v}],audit:[()=>audit,$v=>{audit=$v}]});

try{{const $t1=$X.imp('src');SR=$t1.script_rules_candidate;}
}catch($e){SR=$X.imp('script_rules_candidate');
}
P=$.D([['GEN',30],['HOLD',3],['COURT',420],['MASS',180],['LEAGUE',300],['TRADE',340],['FAITH',260],['EASE',250],['BASE',160],['READ',250],['BOOKS',120],['AGE',600],['TALKS',200],['TYPE',150],['PAPER',140],['SCHOOL',300],['NEAR',950],['CARRY',180],['DONE',850],['GONE',40],['FOSSIL',120],['SCRIBE',60],['STYLE',60],['HEAD',120],['RULER',300],['DEAL',180]]);
SENSE=['word'];
CAUSES=$.D([['start',['有了文字，一開始就用這套',[]]],['court',['換了統治的人，公文用他們的字',['realm','mine','theirs']]],['mass',['同一國裡多數讀書人用這套',['realm','mine','theirs']]],['league',['同一個聯盟做買賣，帳寫成一種字',['league','mine','theirs']]],['trade',['做買賣的對方都用這套',['via']]],['faith',['經書用這套寫',['faith']]],['school',['學校要教全部的人，挑好學的',['school','easier']]],['back',['換到一半沒人用，回到舊的',['pull','hold']]],['again',['文字失傳過，回來時學的是別人的',['via']]],['sound',['拿別人的字記自己的話，久了只取聲音',['years']]],['fossil',['寫的是別人的話，念的是自己的話，拼法變成記號',['years','readers']]],['spell',['讀書的人多了，重新照聲音拼',['readers']]]]);
KINDS=['begin','try','done','fail','unit'];
fresh=$.fn(function(year,script,unit,donor=0){return $.D([['s',script],['unit',unit],['at',year],['donor',donor],['to',null],['wait',$.D([])]]);
},['year','script','unit','donor'],false);
cap=$.fn(function(unit,school,c=20,v=5){return $.min2(980,$.fd($.mul(school,36),$.add(24,SR.learn_months(SR.signs_needed(unit,c,v)))));
},['unit','school','c','v'],false);
pull=$.fn(function(a){let o,m,t,r,e;o=$.D([]);
{const $t2=$.m_get(a,'mine'),$t3=$.m_get(a,'theirs');m=$t2;t=$t3;}
if(((m!=null)&&(t!=null)&&$.t($.gt($.add(m,t),0)))){r=$.fd($.mul(m,1000),$.add(m,t));
if($.t($.m_get(a,'court'))){$.set(o,'court',$.fd($.mul($.gk(P,'COURT'),$.add(400,$.fd($.mul(600,r),1000))),1000));
}
if(($.m_get(a,'league')!=null)){$.set(o,'league',$.fd($.mul($.fd($.mul($.gk(P,'LEAGUE'),r),1000),$.min2(1000,$.add(400,$.gk(a,'league')))),1000));
}else {$.set(o,'mass',$.fd($.mul($.gk(P,'MASS'),r),1000));
}
}
if($.t($.m_get(a,'trade'))){$.set(o,'trade',$.fd($.mul($.gk(P,'TRADE'),$.gk(a,'trade')),1000));
}
if($.t($.m_get(a,'faith'))){$.set(o,'faith',$.fd($.mul($.gk(P,'FAITH'),$.gk(a,'faith')),1000));
}
if(($.t($.ge($.m_get(a,'school',0),$.gk(P,'PAPER')))&&!$.t($.m_get(a,'digital'))&&$.t(o))){e=easier($.gk(a,'cur'),$.gk(a,'unit'),$.gk(a,'school'));
$.set(o,'school',$.max2($.fd($.neg($.gk(P,'EASE')),2),$.min2($.gk(P,'EASE'),$.fd(e,3))));
}
return o;
},['a'],false);
chief=$.fn(function(f){let x;x=$.b_maxk((()=>{const $r=[];for(let $t4=$.it(f),$t5=0;$t5<$t4.length;$t5++){const k=$t4[$t5];if((k!=='school')){$r.push(k);}}return $r;})(),((k)=>$.ix(f,k)),null);
return ((($.t(x)&&$.t($.ge($.mul($.ix(f,x),5),$.mul($.gk(P,'EASE'),2))))||$.t($.le($.m_get(f,'school',0),0)))?x:'school');
},['f'],false);
easier=$.fn(function(cur,unit,school){let a,b;{const $t6=cap(cur,school),$t7=cap(unit,school);a=$t6;b=$t7;}
return $.sub($.fd($.mul(b,1000),$.max2(a,1)),1000);
},['cur','unit','school'],false);
hold=$.fn(function(unit,readers,years,talks=0,digital=false){return $.add($.add($.add($.add($.gk(P,'BASE'),$.min2($.gk(P,'READ'),readers)),$.fd($.mul($.gk(P,'BOOKS'),$.min2($.gk(P,'AGE'),years)),$.gk(P,'AGE'))),($.in(unit,SENSE)?$.fd($.mul($.gk(P,'TALKS'),talks),1000):0)),($.t(digital)?$.gk(P,'TYPE'):0));
},['unit','readers','years','talks','digital'],false);
grow=$.fn(function(share,up,down,school){let d,k;d=$.sub(up,down);
if($.t($.le(d,0))){return $.max2(0,$.sub($.fd($.mul(share,$.add(500,$.max2((-300),d))),1000),5));
}
k=$.fd($.mul($.min2(900,$.mul(d,6)),$.add(300,$.min2(700,school))),1000);
return $.min2(1000,$.add($.add($.add(share,$.fd($.mul($.fd($.mul(share,$.sub(1000,share)),1000),k),1000)),20),$.fd(school,3)));
},['share','up','down','school'],false);
step=$.fn(function(st,year,readers,cands,school=0,talks=0,digital=false,related=true){let h,f,s,ev,k,up,x,t,new$,e,v,need,ripe,c,a,ref,n,old;st=$.dm(st,$.D([['wait',$.dm($.gk(st,'wait'))],['to',($.t($.gk(st,'to'))?$.dm($.gk(st,'to')):null)]]));
h=hold($.gk(st,'unit'),readers,$.sub(year,$.gk(st,'at')),talks,digital);
f=(()=>{const $r=$.D();for(let $t8=$.it($.m_items(cands)),$t9=0;$t9<$t8.length;$t9++){const $t10=$.u($t8[$t9]);const k=$t10[0];const a=$t10[1];if($.t($.ne(k,$.gk(st,'s')))){$r.set(k,pull($.dm(a,$.D([['cur',$.gk(st,'unit')],['school',school],['digital',digital]]))));}}return $r;})();
s=(()=>{const $r=$.D();for(let $t11=$.it($.m_items(f)),$t12=0;$t12<$t11.length;$t12++){const $t13=$.u($t11[$t12]);const k=$t13[0];const v=$t13[1];if($.t(v)){$r.set(k,$.b_sum($.m_values(v)));}}return $r;})();
ev=$.fn(function(kind,to,cause,ref,since){return $.D([['kind',kind],['year',year],['old',$.gk(st,'s')],['to',to],['cause',cause],['ref',ref],['since',since],['pull',$.m_get(s,to,0)],['hold',h]]);
},['kind','to','cause','ref','since'],false);
if($.t($.gk(st,'to'))){k=$.gk($.gk(st,'to'),'s');
up=$.m_get(s,k,0);
up=$.iadd(up,($.t(up)?$.fd($.mul($.gk(P,'CARRY'),$.gk($.gk(st,'to'),'share')),1000):0));
{const $t14=grow($.gk($.gk(st,'to'),'share'),up,h,school);$.set($.gk(st,'to'),'share',$t14);x=$t14;}
if($.t($.ge(x,$.gk(P,'DONE')))){t=$.gk(st,'to');
new$=$.D([['s',k],['unit',$.gk($.ix(cands,k),'unit')],['at',year],['donor',$.b_int((!$.t($.m_get($.ix(cands,k),'kin',true))))],['to',null],['wait',$.D([])]]);
return [new$,ev('done',k,$.gk(t,'cause'),$.gk(t,'ref'),$.gk(t,'since'))];
}
if(($.t($.le(x,$.gk(P,'GONE')))&&$.t($.ge($.sub(year,$.gk($.gk(st,'to'),'since')),$.mul($.gk(P,'GEN'),2))))){t=$.gk(st,'to');
e=ev('fail',k,'back',$.D([['pull',up],['hold',h]]),$.gk(t,'since'));
$.set(st,'to',null);
$.set(st,'wait',$.D([]));
return [st,e];
}
return [st,null];
}
for(let $t15=$.it($.b_list($.gk(st,'wait'))),$t16=0;$t16<$t15.length;$t16++){k=$t15[$t16];if($.t($.lt($.mul($.m_get(s,k,0),1000),$.mul(h,$.gk(P,'NEAR'))))){$.del($.gk(st,'wait'),k);
}
}
for(let $t17=$.it($.m_items(s)),$t18=0;$t18<$t17.length;$t18++){const $t19=$.u($t17[$t18]);k=$t19[0];v=$t19[1];if($.t($.ge($.mul(v,1000),$.mul(h,$.gk(P,'NEAR'))))){$.m_setdefault($.gk(st,'wait'),k,year);
}
}
need=$.mul($.gk(P,'GEN'),($.t($.ge(school,$.gk(P,'SCHOOL')))?1:$.gk(P,'HOLD')));
ripe=(()=>{const $r=[];for(let $t20=$.it($.m_items($.gk(st,'wait'))),$t21=0;$t21<$t20.length;$t21++){const $t22=$.u($t20[$t21]);const k=$t22[0];const y=$t22[1];if($.t($.ge($.sub(year,y),need))){$r.push(k);}}return $r;})();
if($.t(ripe)){k=$.b_maxk(ripe,((k)=>[$.ix(s,k),$.neg(k)]));
c=chief($.ix(f,k));
a=$.ix(cands,k);
ref=(()=>{const $r=$.D();for(let $t23=$.it($.m_items($.D([['realm',$.m_get(a,'realm')],['league',$.m_get(a,'lid')],['mine',$.m_get(a,'mine')],['theirs',$.m_get(a,'theirs')],['via',$.m_get(a,'via')],['faith',$.m_get(a,'book')],['school',school],['easier',easier($.gk(st,'unit'),$.gk(a,'unit'),school)]]))),$t24=0;$t24<$t23.length;$t24++){const $t25=$.u($t23[$t24]);const n=$t25[0];const v=$t25[1];if(($.in(n,$.ix($.ix(CAUSES,c),1))&&(v!=null))){$r.set(n,v);}}return $r;})();
if(($.b_len(ref)===$.b_len($.ix($.ix(CAUSES,c),1)))){$.set(st,'to',$.D([['s',k],['since',year],['share',60],['cause',c],['ref',ref]]));
e=ev('try',k,c,ref,$.ix($.gk(st,'wait'),k));
$.set(st,'wait',$.D([]));
return [st,e];
}
}
n=$.sub(year,$.gk(st,'at'));
if((($.gk(st,'unit')==='word')&&($.m_get(st,'sign')==null)&&!$.t(related)&&$.t($.ge(n,$.gk(SR.P,'REBUS'))))){old=$.gk(st,'unit');
$.m_update(st,$.D([['unit','syllable'],['sign','']]));
return [st,$.dm(ev('unit',$.gk(st,'s'),'sound',$.D([['years',n]]),$.gk(st,'at')),$.D([['was',old],['unit','syllable']]))];
}
if((!$.in($.gk(st,'unit'),SENSE)&&$.t($.gk(st,'donor'))&&$.t($.lt(readers,$.gk(P,'SCRIBE')))&&$.t($.ge(n,$.gk(P,'FOSSIL')))&&($.m_get(st,'sign')==null))){old=$.gk(st,'unit');
$.m_update(st,$.D([['unit','word'],['sign',old]]));
return [st,$.dm(ev('unit',$.gk(st,'s'),'fossil',$.D([['years',n],['readers',readers]]),$.gk(st,'at')),$.D([['was',old],['unit','word']]))];
}
if(($.t($.m_get(st,'sign'))&&$.t($.ge(readers,$.fd($.mul($.gk(P,'SCRIBE'),3),2))))){$.m_update(st,$.D([['unit',$.gk(st,'sign')],['sign',''],['donor',0]]));
return [st,$.dm(ev('unit',$.gk(st,'s'),'spell',$.D([['readers',readers]]),$.gk(st,'at')),$.D([['was','word'],['unit',$.gk(st,'unit')]]))];
}
return [st,null];
},['st','year','readers','cands','school','talks','digital','related'],false);
lean=$.fn(function(a){let o;o=$.D([]);
if(($.m_get(a,'league')!=null)){$.set(o,'league',$.add($.fd($.mul($.fd($.mul($.gk(P,'LEAGUE'),$.gk(a,'league')),1000),$.min2(1000,$.add(400,$.m_get(a,'bind',0)))),1000),($.t($.m_get(a,'head'))?$.gk(P,'HEAD'):0)));
}
if(($.m_get(a,'court')!=null)){$.set(o,'court',$.add($.fd($.mul($.gk(P,'RULER'),$.gk(a,'court')),1000),($.t($.m_get(a,'head'))?$.gk(P,'HEAD'):0)));
}
if($.t($.m_get(a,'trade'))){$.set(o,'trade',$.fd($.mul($.gk(P,'DEAL'),$.gk(a,'trade')),1000));
}
return o;
},['a'],false);
restyle=$.fn(function(st,year,readers,cands){let f,s,h,wait,ripe,k,c,ref;f=(()=>{const $r=$.D();for(let $t26=$.it($.m_items(cands)),$t27=0;$t27<$t26.length;$t27++){const $t28=$.u($t26[$t27]);const k=$t28[0];const a=$t28[1];$r.set(k,lean(a));}return $r;})();
s=(()=>{const $r=$.D();for(let $t29=$.it($.m_items(f)),$t30=0;$t30<$t29.length;$t30++){const $t31=$.u($t29[$t30]);const k=$t31[0];const v=$t31[1];$r.set(k,$.b_sum($.m_values(v)));}return $r;})();
h=$.add($.add($.m_get(s,$.gk(st,'v'),0),$.gk(P,'STYLE')),$.fd($.min2($.gk(P,'READ'),readers),3));
wait=(()=>{const $r=$.D();for(let $t32=$.it($.m_items(s)),$t33=0;$t33<$t32.length;$t33++){const $t34=$.u($t32[$t33]);const k=$t34[0];const v=$t34[1];if(($.t($.ne(k,$.gk(st,'v')))&&$.t($.gt(v,h)))){$r.set(k,$.m_get($.gk(st,'wait'),k,year));}}return $r;})();
ripe=(()=>{const $r=[];for(let $t35=$.it($.m_items(wait)),$t36=0;$t36<$t35.length;$t36++){const $t37=$.u($t35[$t36]);const k=$t37[0];const y=$t37[1];if($.t($.ge($.sub(year,y),$.mul($.gk(P,'GEN'),$.gk(P,'HOLD'))))){$r.push(k);}}return $r;})();
if(($.t(ripe)&&$.t($.ge($.sub(year,$.gk(st,'at')),$.mul($.gk(P,'GEN'),$.gk(P,'HOLD')))))){k=$.b_maxk(ripe,((k)=>[$.ix(s,k),$.neg(k)]));
c=$.b_maxk($.b_sorted($.ix(f,k),null,false),((x)=>$.ix($.ix(f,k),x)));
ref=$.dm($.ix($.gk($.ix(cands,k),'ref'),c));
return [$.D([['v',k],['at',year],['wait',$.D([])]]),$.D([['year',year],['old',$.gk(st,'v')],['to',k],['cause',c],['ref',ref],['since',$.ix(wait,k)],['pull',$.ix(s,k)],['hold',h]])];
}
return [$.dm(st,$.D([['wait',wait]])),null];
},['st','year','readers','cands'],false);
turned=$.fn(function(old,new$){let a,b;{const $t38=$.in(old,SENSE),$t39=$.in(new$,SENSE);a=$t38;b=$t39;}
return ($.t($.eq(a,b))?'same':($.t(a)?'to_sound':'to_sense'));
},['old','new'],false);
audit=$.fn(function(log){let bad,cur,trying,i,e;bad=[];
{const $t40=null,$t41=null;cur=$t40;trying=$t41;}
for(let $t42=$.it(log),$t43=0;$t43<$t42.length;$t43++){i=$t43;e=$t42[$t43];if(!$.in($.gk(e,'cause'),CAUSES)){$.m_append(bad,[i,'不認得的原因']);
continue;
}
if(!$.in($.gk(e,'kind'),KINDS)){$.m_append(bad,[i,'不認得的事件']);
}
if((()=>{for(let $t44=$.it($.ix($.ix(CAUSES,$.gk(e,'cause')),1)),$t45=0;$t45<$t44.length;$t45++){const k=$t44[$t45];if(!$.in(k,$.gk(e,'ref')))return true;}return false;})()){$.m_append(bad,[i,'沒有憑據']);
}
if(($.gk(e,'kind')==='begin')){{const $t46=$.gk(e,'to'),$t47=null;cur=$t46;trying=$t47;}
continue;
}
if($.t($.ne($.gk(e,'old'),cur))){$.m_append(bad,[i,'接不上']);
}
if(($.gk(e,'kind')==='try')){if((trying!=null)){$.m_append(bad,[i,'還沒換完又換']);
}
if($.t($.lt($.sub($.gk(e,'year'),$.gk(e,'since')),$.gk(P,'GEN')))){$.m_append(bad,[i,'理由撐得不夠久']);
}
trying=$.gk(e,'to');
}else if($.in($.gk(e,'kind'),['done','fail'])){if($.t($.ne(trying,$.gk(e,'to')))){$.m_append(bad,[i,'沒有開始就結束']);
}
if($.t($.le($.gk(e,'year'),$.gk(e,'since')))){$.m_append(bad,[i,'當天就換完']);
}
if(($.gk(e,'kind')==='done')){cur=$.gk(e,'to');
}
trying=null;
}

}
return bad;
},['log'],false);
};
MODS['econ_rules_candidate']=($X,$)=>{'use strict';let P,METALS,GOODS,STAGES,LOADS,CAUSES,ARMS,tradable,cost,worth,swap_rate,fit,clumsy,appeal,pick,reach,STEP,fresh,step,pay,room,binds,rivals,feud,strength,beats,stays,aim,grow,audit,closed;
$X.exp('econ_rules_candidate',{P:[()=>P,$v=>{P=$v}],METALS:[()=>METALS,$v=>{METALS=$v}],GOODS:[()=>GOODS,$v=>{GOODS=$v}],STAGES:[()=>STAGES,$v=>{STAGES=$v}],LOADS:[()=>LOADS,$v=>{LOADS=$v}],CAUSES:[()=>CAUSES,$v=>{CAUSES=$v}],ARMS:[()=>ARMS,$v=>{ARMS=$v}],tradable:[()=>tradable,$v=>{tradable=$v}],cost:[()=>cost,$v=>{cost=$v}],worth:[()=>worth,$v=>{worth=$v}],swap_rate:[()=>swap_rate,$v=>{swap_rate=$v}],fit:[()=>fit,$v=>{fit=$v}],clumsy:[()=>clumsy,$v=>{clumsy=$v}],appeal:[()=>appeal,$v=>{appeal=$v}],pick:[()=>pick,$v=>{pick=$v}],reach:[()=>reach,$v=>{reach=$v}],STEP:[()=>STEP,$v=>{STEP=$v}],fresh:[()=>fresh,$v=>{fresh=$v}],step:[()=>step,$v=>{step=$v}],pay:[()=>pay,$v=>{pay=$v}],room:[()=>room,$v=>{room=$v}],binds:[()=>binds,$v=>{binds=$v}],rivals:[()=>rivals,$v=>{rivals=$v}],feud:[()=>feud,$v=>{feud=$v}],strength:[()=>strength,$v=>{strength=$v}],beats:[()=>beats,$v=>{beats=$v}],stays:[()=>stays,$v=>{stays=$v}],aim:[()=>aim,$v=>{aim=$v}],grow:[()=>grow,$v=>{grow=$v}],audit:[()=>audit,$v=>{audit=$v}],closed:[()=>closed,$v=>{closed=$v}]});

P=$.D([['GEN',30],['HOLD',3],['PARTNER',20],['BIND',260],['GUARD',140],['LOOSE',130],['BEAT',3000],['KEEP',1500],['ROOM',[4,6,9,14]],['STANDARD',60],['RIVAL',850],['CROWDED',5],['FEUD',[20,8,40]],['TAKEN',800],['EDICT',500],['HOLDING',400],['HABIT',600],['SMALL',500000],['BIG',200000000],['COIN',10],['CLUMSY',100],['MARGIN',150],['BUDGET',350],['FAR',1000],['PULL',70],['LEAST',650],['MOST',3200],['RAIL',6000]]);
METALS=$.D([['金',$.D([['n','金'],['cost',[['',2000000000],['bronze',1450000000],['iron',1300000000],['steam',800000000],['electric',250000000],['net',50000000]]],['made','star'],['keep',250],['carry',250],['split',230],['rare',250]])],['銀',$.D([['n','銀'],['cost',[['bronze',145000000],['iron',125000000],['ship',90000000],['steam',40000000],['electric',5000000],['net',640000]]],['made','star'],['keep',250],['carry',240],['split',250],['rare',230]])],['銅',$.D([['n','銅'],['cost',[['',8000000],['bronze',1200000],['iron',1000000],['paper',800000],['steam',200000],['electric',40000],['net',4000]]],['made','electric'],['keep',240],['carry',150],['split',230],['rare',150]])],['錫',$.D([['n','錫'],['cost',[['bronze',12000000],['iron',8000000],['steam',1000000],['electric',200000],['net',12000]]],['made','electric'],['keep',200],['carry',200],['split',220],['rare',200]])],['鐵',$.D([['n','鐵'],['cost',[['',5800000000],['iron',600000],['paper',250000],['steam',15000],['electric',3000],['net',240]]],['made','steam'],['keep',150],['carry',120],['split',200],['rare',110]])],['鋁',$.D([['n','鋁'],['cost',[['steam',1500000000],['electric',50000],['net',1000]]],['made','electric'],['keep',230],['carry',240],['split',200],['rare',240]])]]);
GOODS=$.D([['貝',$.D([['n','貝'],['unit','串'],['keep',210],['carry',190],['split',230],['rare',150],['day',2000000]])],['鹽',$.D([['n','鹽'],['unit','塊'],['keep',160],['carry',150],['split',250],['rare',200],['day',1500000]])],['帛',$.D([['n','布'],['unit','匹'],['keep',170],['carry',180],['split',170],['rare',140],['day',12000000]])],['玉',$.D([['n','玉'],['unit','枚'],['keep',250],['carry',230],['split',40],['rare',230],['day',40000000]])],['羊',$.D([['n','羊'],['unit','隻'],['keep',150],['carry',190],['split',40],['rare',150],['day',20000000]])],['穗',$.D([['n','糧'],['unit','斗'],['keep',130],['carry',60],['split',250],['rare',60],['day',1000000]])],['石',$.D([['n','石斧'],['unit','把'],['keep',240],['carry',80],['split',30],['rare',90],['day',5000000]])],['陶',$.D([['n','陶罐'],['unit','個'],['keep',110],['carry',30],['split',20],['rare',50],['day',1000000]])],['魚',$.D([['n','魚乾'],['unit','條'],['keep',60],['carry',90],['split',150],['rare',60],['day',300000]])],['木',$.D([['n','木料'],['unit','根'],['keep',120],['carry',20],['split',60],['rare',30],['day',1500000]])]]);
STAGES=['各過各的','以物易物','串成一圈','秤金屬','鑄錢','寫票據','紙鈔和銀行','數字錢'];
LOADS=[0,60,600,2500,12000,80000,1500000,20000000];
CAUSES=$.D([['swap',['有了一直換東西的對象',['via','loads'],0]],['ring',['幾群人串在一起，換來的東西可以再拿去換',['groups','loads'],0]],['weigh',['和不熟的人做買賣，用金屬秤重',['metal','loads'],0]],['mint',['有人作保，金屬不用每次秤',['by','loads'],0]],['bill',['字和紙都有了，帳寫下來就能轉給別人',['loads'],0]],['bank',['官府和銀行發的紙也有人收',['by','loads'],0]],['net',['錢變成一筆數字',['loads'],0]],['fade',['往來少了，退回簡單的做法',['loads'],0]],['lost',['撐著它的東西沒了，退回一步',['need'],0]],['first',['身邊最多人肯收的東西',['share'],0]],['taken',['對方都收這種',['share'],0]],['edict',['官府或聯盟規定的',['by'],0]],['mass',['工廠做得出來，不值錢了',['metal'],0]],['trade',['往來綁在一起',['share','with'],0]],['guard',['一起擋外面的人',['share','foe'],0]],['war',['打下來的',['by','power'],1]],['merge',['兩個聯盟合起來',['share','with'],0]],['drift',['往來淡了，自己走了',['share'],0]],['revolt',['管不住了，脫離',['power'],1]],['split',['有兩個老大，拆成兩個',['from'],0]],['state',['歸了國家',['realm'],1]],['found',['聯盟變成國家',['realm'],1]],['feud',['談不攏，散了',['members'],1]],['empty',['只剩一個部落，散了',[],1]]]);
ARMS=$.D([['',1000],['bronze',1600],['iron',2300],['powder',4200],['steam',9000]]);
tradable=$.fn(function(metal,tech){let m;m=$.ix(METALS,metal);
if($.in($.gk(m,'made'),tech)){return 'made';
}
return ((()=>{for(let $t1=$.it($.gk(m,'cost')),$t2=0;$t2<$t1.length;$t2++){const $t3=$.u($t1[$t2]);const t=$t3[0];const _=$t3[1];if((!$.t(t)||$.in(t,tech)))return true;}return false;})()?'ok':null);
},['metal','tech'],false);
cost=$.fn(function(metal,tech){let v,t,c;v=null;
for(let $t4=$.it($.gk($.ix(METALS,metal),'cost')),$t5=0;$t5<$t4.length;$t5++){const $t6=$.u($t4[$t5]);t=$t6[0];c=$t6[1];if((!$.t(t)||$.in(t,tech))){v=c;
}
}
return v;
},['metal','tech'],false);
worth=$.fn(function(metal,tech,km,far=null){let c;c=cost(metal,tech);
return ((c==null)?null:$.add(c,$.fd($.mul($.fd($.mul(c,km),1000),((far==null)?$.gk(P,'FAR'):far)),1000)));
},['metal','tech','km','far'],false);
swap_rate=$.fn(function(n,a,b){return $.fd($.mul($.mul(n,a),1000),$.max2(1,b));
},['n','a','b'],false);
fit=$.fn(function(item,local=false){let g;let $t7;g=($.t($t7=$.m_get(GOODS,item))?$t7:$.ix(METALS,item));
return $.add($.add($.add($.gk(g,'keep'),$.gk(g,'carry')),$.gk(g,'split')),($.t(local)?$.fd($.gk(g,'rare'),2):$.gk(g,'rare')));
},['item','local'],false);
clumsy=$.fn(function(value,coin=false){let k,big;{const $t8=0,$t9=$.fd($.gk(P,'BIG'),($.t(coin)?$.gk(P,'COIN'):1));k=$t8;big=$t9;}
while($.t($.lt(value,$.gk(P,'SMALL')))){{const $t10=$.mul($.max2(1,value),2),$t11=(k+1);value=$t10;k=$t11;}
}
while($.t($.gt(value,big))){{const $t12=$.fd(value,2),$t13=(k+1);value=$t12;k=$t13;}
}
return $.mul(k,$.gk(P,'CLUMSY'));
},['value','coin'],false);
appeal=$.fn(function(item,share,local=false,edict=false,value=null,holding=0,habit=0,coin=false){return $.sub($.add($.add($.add($.add(fit(item,local),$.fd($.mul($.gk(P,'TAKEN'),share),1000)),($.t(edict)?$.gk(P,'EDICT'):0)),$.fd($.mul($.gk(P,'HOLDING'),holding),1000)),$.fd($.mul($.gk(P,'HABIT'),habit),1000)),((value!=null)?clumsy(value,coin):0));
},['item','share','local','edict','value','holding','habit','coin'],false);
pick=$.fn(function(cands,now=null){let b;if(!$.t(cands)){return now;
}
b=$.b_maxk($.b_sorted(cands,null,false),((k)=>$.ix(cands,k)));
return (($.in(now,cands)&&$.t($.lt($.ix(cands,b),$.add($.ix(cands,now),$.gk(P,'MARGIN')))))?now:b);
},['cands','now'],false);
reach=$.fn(function(loads,groups,metal=null,by=null,bronze=false,iron=false,script=false,paper=false,ship=false,net=false){let trust,need,i,ok,lack;let $t14,$t15,$t16,$t17,$t18,$t19,$t20,$t21,$t22;trust=($.t($t16=net)?$t16:((by!=null)?($.t($t15=script)?($.t($t14=paper)?ship:$t14):$t15):false));
need=[[$.ge(groups,1),'對象'],[$.ge(groups,3),'三群以上的對象'],[($.t($t18=trust)?$t18:($.t($t17=bronze)?(metal!=null):$t17)),'大家都收的金屬和會打銅的人'],[($.t($t19=net)?$t19:((by!=null)?iron:false)),'作保的國家或聯盟，和打錢用的鐵模'],[($.t($t20=script)?paper:$t20),'文字和紙'],[($.t($t22=net)?$t22:((by!=null)?($.t($t21=paper)?ship:$t21):false)),'國家、印刷和遠洋的買賣'],[net,'網路']];
for(let $t23=$.it(need),$t24=0;$t24<$t23.length;$t24++){i=$t24;const $t25=$.u($t23[$t24]);ok=$t25[0];lack=$t25[1];if(!$.t(ok)){return [i,lack];
}
if($.t($.lt(loads,$.ix(LOADS,(i+1))))){return [i,'貨不夠多'];
}
}
return [$.b_len(need),null];
},['loads','groups','metal','by','bronze','iron','script','paper','ship','net'],false);
STEP=['','swap','ring','weigh','mint','bill','bank','net'];
fresh=$.fn(function(year){return $.D([['stage',0],['at',year],['up',null],['down',null]]);
},['year'],false);
step=$.fn(function(s,year,can,loads,ref,lack=null){let hold,n,c;hold=$.mul($.gk(P,'GEN'),$.gk(P,'HOLD'));
n=$.dm(s);
if($.t($.gt(can,$.gk(s,'stage')))){$.set(n,'down',null);
$.set(n,'up',(($.gk(s,'up')!=null)?$.gk(s,'up'):year));
if(($.t($.ge($.sub(year,$.gk(n,'up')),hold))&&$.t($.ge($.sub(year,$.gk(s,'at')),hold)))){c=$.ix(STEP,$.add($.gk(s,'stage'),1));
if((()=>{for(let $t26=$.it($.ix($.ix(CAUSES,c),1)),$t27=0;$t27<$t26.length;$t27++){const k=$t26[$t27];if(!($.m_get(ref,k)!=null))return false;}return true;})()){return [$.D([['stage',$.add($.gk(s,'stage'),1)],['at',year],['up',year],['down',null]]),$.D([['year',year],['old',$.gk(s,'stage')],['to',$.add($.gk(s,'stage'),1)],['cause',c],['ref',(()=>{const $r=$.D();for(let $t28=$.it($.ix($.ix(CAUSES,c),1)),$t29=0;$t29<$t28.length;$t29++){const k=$t28[$t29];$r.set(k,$.ix(ref,k));}return $r;})()],['since',$.gk(n,'up')]])];
}
}
}else if(($.t($.lt(can,$.gk(s,'stage')))&&($.t($.lt(loads,$.fd($.mul($.ix(LOADS,$.gk(s,'stage')),4),10)))||!(lack===null||lack==='貨不夠多')))){$.set(n,'up',null);
$.set(n,'down',(($.gk(s,'down')!=null)?$.gk(s,'down'):year));
if(($.t($.ge($.sub(year,$.gk(n,'down')),hold))&&$.t($.ge($.sub(year,$.gk(s,'at')),hold)))){c=((lack==='貨不夠多')?'fade':'lost');
return [$.D([['stage',$.sub($.gk(s,'stage'),1)],['at',year],['up',null],['down',year]]),$.D([['year',year],['old',$.gk(s,'stage')],['to',$.sub($.gk(s,'stage'),1)],['cause',c],['ref',((c==='fade')?$.D([['loads',loads]]):$.D([['need',lack]]))],['since',$.gk(n,'down')]])];
}
}else {{const $t30=null;$.set(n,'up',$t30);$.set(n,'down',$t30);}
}

return [n,null];
},['s','year','can','loads','ref','lack'],false);
pay=$.fn(function(stock,owes,worths){let have,v,o,a,b,out,k,d;have=(()=>{const $r=$.D();for(let $t31=$.it($.m_items(stock)),$t32=0;$t32<$t31.length;$t32++){const $t33=$.u($t31[$t32]);const m=$t33[0];const q=$t33[1];if(($.t($.gt(q,0))&&$.t($.m_get(worths,m)))){$r.set(m,$.fd($.mul(q,$.gk(P,'BUDGET')),1000));}}return $r;})();
v=$.b_sum((()=>{const $r=[];for(let $t34=$.it($.m_items(have)),$t35=0;$t35<$t34.length;$t35++){const $t36=$.u($t34[$t35]);const m=$t36[0];const q=$t36[1];$r.push($.mul(q,$.ix(worths,m)));}return $r;})());
o=$.b_sum((()=>{const $r=[];for(let $t37=$.it($.m_values(owes)),$t38=0;$t38<$t37.length;$t38++){const x=$t37[$t38];if($.t($.gt(x,0))){$r.push(x);}}return $r;})());
if((!$.t(v)||!$.t(o))){return $.D([]);
}
{const $t39=$.u(($.t($.lt(o,v))?[o,v]:[1,1]));a=$t39[0];b=$t39[1];}
out=$.D([]);
for(let $t40=$.it($.b_sorted(owes,null,false)),$t41=0;$t41<$t40.length;$t41++){k=$t40[$t41];if($.t($.le($.ix(owes,k),0))){continue;
}
d=(()=>{const $r=$.D();for(let $t42=$.it($.m_items(have)),$t43=0;$t43<$t42.length;$t43++){const $t44=$.u($t42[$t43]);const m=$t44[0];const q=$t44[1];$r.set(m,$.fd($.mul($.mul(q,$.ix(owes,k)),a),$.mul(o,b)));}return $r;})();
d=(()=>{const $r=$.D();for(let $t45=$.it($.m_items(d)),$t46=0;$t46<$t45.length;$t46++){const $t47=$.u($t45[$t46]);const m=$t47[0];const q=$t47[1];if($.t(q)){$r.set(m,q);}}return $r;})();
if($.t(d)){$.set(out,k,d);
}
}
return out;
},['stock','owes','worths'],false);
room=$.fn(function(bronze=false,iron=false,script=false){return $.ix($.gk(P,'ROOM'),($.t(script)?3:($.t(iron)?2:($.t(bronze)?1:0))));
},['bronze','iron','script'],false);
binds=$.fn(function(share,threat=false){if($.t($.ge(share,$.gk(P,'BIND')))){return 'trade';
}
if(($.t(threat)&&$.t($.ge(share,$.gk(P,'GUARD'))))){return 'guard';
}
return null;
},['share','threat'],false);
rivals=$.fn(function(members,second,first){let $t48;return ($.t($t48=$.ge(members,$.gk(P,'CROWDED')))?$.ge($.mul(second,1000),$.mul(first,$.gk(P,'RIVAL'))):$t48);
},['members','second','first'],false);
feud=$.fn(function(years,members,families,draw){let a,b,c;let $t50;{const $t49=$.u($.gk(P,'FEUD'));a=$t49[0];b=$t49[1];c=$t49[2];}
return ($.t($t50=$.ge(years,$.mul($.gk(P,'GEN'),$.gk(P,'HOLD'))))?$.lt(draw,$.add($.add(a,$.mul(b,members)),($.t($.gt(families,1))?c:0))):$t50);
},['years','members','families','draw'],false);
strength=$.fn(function(people,tech){return $.fd($.mul(people,$.b_max((()=>{const $r=[];for(let $t51=$.it($.m_items(ARMS)),$t52=0;$t52<$t51.length;$t52++){const $t53=$.u($t51[$t52]);const k=$t53[0];const v=$t53[1];if((!$.t(k)||$.in(k,tech))){$r.push(v);}}return $r;})())),1000);
},['people','tech'],false);
beats=$.fn(function(a,b){return $.ge($.mul(a,1000),$.mul($.max2(1,b),$.gk(P,'BEAT')));
},['a','b'],false);
stays=$.fn(function(how,share,power){if(((how==='war')&&$.t($.lt(share,$.gk(P,'BIND'))))){return $.ge(power,$.gk(P,'KEEP'));
}
return $.ge(share,$.gk(P,'LOOSE'));
},['how','share','power'],false);
aim=$.fn(function(handy,stage,rail=false){let w,root,x;w=$.ix([0,80,200,350,500,650,800,900],stage);
root=1000;
x=$.mul($.max2(1,handy),1000);
while($.t($.gt($.b_abs($.sub(root,$.fd(x,root))),1))){root=$.fd($.add(root,$.fd(x,root)),2);
}
return $.max2($.gk(P,'LEAST'),$.min2(($.t(rail)?$.gk(P,'RAIL'):$.gk(P,'MOST')),$.add(1000,$.mul($.fd($.mul($.sub(root,1000),w),1000),($.t($.gt(root,1000))?3:1)))));
},['handy','stage','rail'],false);
grow=$.fn(function(g,goal){let d;d=$.mul($.sub(goal,g),$.gk(P,'PULL'));
return $.add(g,($.t($.ge(d,0))?$.fd(d,1000):$.neg($.fd($.neg(d),1000))));
},['g','goal'],false);
audit=$.fn(function(log,slow=true){let bad,stage,at,hold,i,e,k;{const $t54=[],$t55=0,$t56=null;bad=$t54;stage=$t55;at=$t56;}
hold=$.mul($.gk(P,'GEN'),$.gk(P,'HOLD'));
for(let $t57=$.it(log),$t58=0;$t58<$t57.length;$t58++){i=$t58;e=$t57[$t58];k=$.m_get(CAUSES,$.gk(e,'cause'));
if(!$.t(k)){$.m_append(bad,[i,'不認得的原因']);
continue;
}
if((()=>{for(let $t59=$.it($.ix(k,1)),$t60=0;$t60<$t59.length;$t60++){const n=$t59[$t60];if(($.m_get($.gk(e,'ref'),n)==null))return true;}return false;})()){$.m_append(bad,[i,'沒有憑據']);
}
if(($.t(slow)&&!$.t($.ix(k,2))&&$.t($.lt($.sub($.gk(e,'year'),$.gk(e,'since')),hold)))){$.m_append(bad,[i,'不滿三代']);
}
if(($.t(slow)&&(at!=null)&&$.t($.lt($.sub($.gk(e,'year'),at),hold)))){$.m_append(bad,[i,'改得太密']);
}
if(($.t(slow)&&($.t($.ne($.gk(e,'old'),stage))||$.t($.ne($.b_abs($.sub($.gk(e,'to'),$.gk(e,'old'))),1))))){$.m_append(bad,[i,'接不上']);
}
{const $t61=$.gk(e,'to'),$t62=$.gk(e,'year');stage=$t61;at=$t62;}
}
return bad;
},['log','slow'],false);
closed=$.fn(function(start,mined,worn,now){let ks;ks=$.or($.or($.or($.b_set(start),$.b_set(mined)),$.b_set(worn)),$.b_set(now));
return (()=>{for(let $t63=$.it(ks),$t64=0;$t64<$t63.length;$t64++){const m=$t63[$t64];if(!$.t($.eq($.add($.m_get(start,m,0),$.m_get(mined,m,0)),$.add($.m_get(now,m,0),$.m_get(worn,m,0)))))return false;}return true;})();
},['start','mined','worn','now'],false);
};
MODS['tongue_rules_candidate']=($X,$)=>{'use strict';let P,CAUSES,KINDS,root16,lure,use,status,tide,tip,arrive,settle,chief,audit;
$X.exp('tongue_rules_candidate',{P:[()=>P,$v=>{P=$v}],CAUSES:[()=>CAUSES,$v=>{CAUSES=$v}],KINDS:[()=>KINDS,$v=>{KINDS=$v}],root16:[()=>root16,$v=>{root16=$v}],lure:[()=>lure,$v=>{lure=$v}],use:[()=>use,$v=>{use=$v}],status:[()=>status,$v=>{status=$v}],tide:[()=>tide,$v=>{tide=$v}],tip:[()=>tip,$v=>{tip=$v}],arrive:[()=>arrive,$v=>{arrive=$v}],settle:[()=>settle,$v=>{settle=$v}],chief:[()=>chief,$v=>{chief=$v}],audit:[()=>audit,$v=>{audit=$v}]});


P=$.D([['GEN',30],['RATE',1100],['SCHOOLED',1500],['EVEN',300],['COURT',260],['REACH',240],['TRADE',260],['BOOK',120],['CLASS',400],['AKIN',450],['RAMP',120],['HALF',500],['FOUND',50],['GONE',15],['MARK',100],['CROWD',350]]);
CAUSES=$.D([['war',['打下這裡的人帶著家眷和駐軍搬來',['realm','via']]],['land',['隔壁人多地少，搬過來開墾',['via']]],['work',['這裡好做買賣，外地人搬來討生活',['via']]],['flee',['老家毀了，逃過來',['via']]],['learn',['沒有人搬來，是官府、學校或買賣讓人學的',['via']]],['revive',['照著舊書把不說的話學回來',['via']]]]);
KINDS=['come','shift','melt'];
root16=$.fn(function(x,k){let v,out,i;v=$.mul($.max2(0,$.min2(1000,x)),Math.pow(10,15));
out=Math.pow(10,9);
for(let $t1=0,$t2=4;$t1<$t2;$t1++){i=$t1;v=$.mul($.b_isqrt(v),Math.pow(10,9));
if($.t($.and($.shr(k,(3-i)),1))){out=$.fd($.mul(out,$.fd(v,Math.pow(10,9))),Math.pow(10,9));
}
}
return $.fd(out,Math.pow(10,6));
},['x','k'],false);
lure=$.fn(function(x,s){return $.fd($.mul($.fd($.mul(x,root16(x,5)),1000),s),1000);
},['x','s'],false);
use=$.fn(function(court=0,reach=0,trade=0,book=false,school=0){let p;p=P;
return $.add($.add($.add($.add($.add($.gk(p,'EVEN'),$.fd($.mul($.gk(p,'COURT'),$.min2($.gk(p,'RAMP'),$.max2(0,court))),$.gk(p,'RAMP'))),$.fd($.mul($.gk(p,'REACH'),reach),1000)),$.fd($.mul($.gk(p,'TRADE'),trade),1000)),($.t(book)?$.gk(p,'BOOK'):0)),$.fd($.mul($.gk(p,'CLASS'),school),1000));
},['court','reach','trade','book','school'],false);
status=$.fn(function(a,b){return $.fd($.mul(1000,a),$.max2(1,$.add(a,b)));
},['a','b'],false);
tide=$.fn(function(x,s,school=0,akin=false){let r,gain,lose;x=$.max2(0,$.min2(1000,x));
if((x===0||x===1000)){return x;
}
r=$.add($.gk(P,'RATE'),$.fd($.mul($.gk(P,'SCHOOLED'),school),1000));
r=($.t(akin)?$.fd($.mul(r,$.gk(P,'AKIN')),1000):r);
gain=$.fd($.mul($.sub(1000,x),lure(x,s)),1000);
lose=$.fd($.mul(x,lure($.sub(1000,x),$.sub(1000,s))),1000);
return $.max2(0,$.min2(1000,$.add(x,$.fd($.mul($.sub(gain,lose),r),1000))));
},['x','s','school','akin'],false);
tip=$.fn(function(s){let a,b,x;{const $t3=0,$t4=1000;a=$t3;b=$t4;}
while(((b-a)>1)){x=Math.floor((a+b)/2);
if($.t($.gt($.mul((1000-x),lure(x,s)),$.mul(x,lure((1000-x),$.sub(1000,s)))))){b=x;
}else {a=x;
}
}
return b;
},['s'],false);
arrive=$.fn(function(mix,lang,came){let out;came=$.max2(0,$.min2($.gk(P,'CROWD'),came));
out=(()=>{const $r=$.D();for(let $t5=$.it($.m_items(mix)),$t6=0;$t6<$t5.length;$t6++){const $t7=$.u($t5[$t6]);const k=$t7[0];const v=$t7[1];$r.set(k,$.fd($.mul(v,1000),$.add(1000,came)));}return $r;})();
$.set(out,lang,$.sub($.add($.m_get(out,lang,0),1000),$.b_sum($.m_values(out))));
return out;
},['mix','lang','came'],false);
settle=(($t8)=>$.fn(function(mix,main,use_of,school=0,akin=$t8){let out,k,t,x,n;out=$.dm(mix);
for(let $t9=$.it($.b_sorted(mix,null,false)),$t10=0;$t10<$t9.length;$t10++){k=$t9[$t10];if($.t($.eq(k,main))){continue;
}
t=$.add($.m_get(out,main,0),$.ix(out,k));
if((!$.t(t)||!$.t($.ix(out,k)))){continue;
}
x=tide($.fd($.mul(1000,$.ix(out,k)),t),status($.m_get(use_of,k,$.gk(P,'EVEN')),$.m_get(use_of,main,$.gk(P,'EVEN'))),school,$.in(k,akin));
n=$.fd($.mul(t,x),1000);
{const $t11=$.sub(t,n),$t12=n;$.set(out,main,$t11);$.set(out,k,$t12);}
}
for(let $t13=$.it((()=>{const $r=[];for(let $t15=$.it($.m_items(out)),$t16=0;$t16<$t15.length;$t16++){const $t17=$.u($t15[$t16]);const k=$t17[0];const v=$t17[1];if(($.t($.ne(k,main))&&$.t($.lt(v,$.gk(P,'GONE'))))){$r.push(k);}}return $r;})()),$t14=0;$t14<$t13.length;$t14++){k=$t13[$t14];$.set(out,main,$.add($.m_get(out,main,0),$.m_pop(out,k)));
}
return out;
},['mix','main','use_of','school','akin'],false))([]);
chief=$.fn(function(mix,main){let k;k=$.b_maxk($.b_sorted(mix,null,false),((k)=>$.ix(mix,k)));
return (($.t($.ne(k,main))&&$.t($.gt($.ix(mix,k),$.gk(P,'HALF'))))?k:main);
},['mix','main'],false);
audit=$.fn(function(log){let bad,seen,last,i,e,k;{const $t18=[],$t19=$.D([]),$t20=null;bad=$t18;seen=$t19;last=$t20;}
for(let $t21=$.it(log),$t22=0;$t22<$t21.length;$t22++){i=$t22;e=$t21[$t22];k=$.m_get(CAUSES,$.gk(e,'cause'));
if(!$.t(k)){$.m_append(bad,[i,'不認得的原因']);
continue;
}
if((()=>{for(let $t23=$.it($.ix(k,1)),$t24=0;$t24<$t23.length;$t24++){const n=$t23[$t24];if(($.m_get($.gk(e,'ref'),n)==null))return true;}return false;})()){$.m_append(bad,[i,'沒有憑據']);
}
if(((last!=null)&&$.t($.lt($.gk(e,'year'),last)))){$.m_append(bad,[i,'時間倒退']);
}
last=$.gk(e,'year');
if(($.gk(e,'kind')==='come')){$.set(seen,$.gk(e,'lang'),$.gk(e,'year'));
}else if(!$.in($.gk(e,'lang'),seen)){$.m_append(bad,[i,'沒來過']);
}

if((($.gk(e,'kind')==='shift')&&$.t($.le($.gk(e,'share'),$.gk(P,'HALF'))))){$.m_append(bad,[i,'沒有過半就改口']);
}
if(($.gk(e,'kind')==='shift')){if($.t($.gt($.gk(e,'since'),$.gk(e,'year')))){$.m_append(bad,[i,'改口早於來到']);
}
$.set(seen,$.m_get(e,'old'),$.gk(e,'year'));
}
if(($.gk(e,'kind')==='melt')){$.m_pop(seen,$.gk(e,'lang'),null);
}
}
return bad;
},['log'],false);
};
MODS.$gen={"cul.MU":[1300,1000],"cul.SND":[7,1],"cul.LX":[11,1],"cul.LOST":[9,1],"cul.CONTACT":[1000,1000],"cul.BORDER":[720,1000],"cul.KIN":[300,1000],"cul.TH":[420,1000],"cul.THH":[600,1000],"cul.HAN":[1000,1000],"cul.POPX":[1000,1000],"cul.RCH.0":[630,1000],"cul.RCH.1":[690,1000],"cul.RCH.2":[740,1000],"cul.RCH.3":[850,1000],"cul.RCH.4":[930,1000],"cul.RCH.5":[970,1000],"cul.WAR":[12,1],"cul.WARYEARS":[120,1],"cul.LAND":[7,1],"cul.DENSE":[3,1],"cul.FLEE":[90,1],"cul.LEAGUE":[12,1],"cul.SCHOOL":[30,1],"cul.REVIVE":[120,1],"flow.SCALE":[300,1000],"flow.GAP":[1500,1000],"flow.ROAD":[720,1000],"flow.CART":[700,1000],"flow.RAIL":[120,1000],"flow.SEA":[320,1000],"flow.FAR.0":[190,1],"flow.FAR.1":[300,1],"flow.FAR.2":[420,1],"flow.FAR.3":[620,1],"flow.FAR.4":[1400,1],"led.STEP":[140,1],"led.COPY":[200,1],"led.FADE":[150,1],"led.NAMES":[120,1],"led.LEARN":[260,1],"led.IDEA":[420,1],"led.RULE":[160,1],"led.FAITH":[420,1],"eco.YIELD.金":[16000,1],"eco.YIELD.銀":[170000,1],"eco.YIELD.銅":[3200000,1],"eco.YIELD.錫":[420000,1],"eco.YIELD.鐵":[9000000,1],"eco.YIELD.鋁":[300000,1],"eco.WEAR.金":[50,1],"eco.WEAR.銀":[110,1],"eco.WEAR.銅":[240,1],"eco.WEAR.錫":[300,1],"eco.WEAR.鐵":[430,1],"eco.WEAR.鋁":[300,1],"eco.PACT":[240,1],"eco.TWO":[420,1],"eco.TOLL":[250,1000],"eco.SAME":[100,1000],"lor.SLOW":[1000,1000],"lor.MEAN.dim":[70,1],"lor.MEAN.who":[300,1],"lor.MEAN.grow":[300,1],"lor.MEAN.most":[900,1],"lor.MEAN.alone":[500,1],"lor.MEAN.worn":[60,1],"lor.MEAN.heard":[250,1],"lor.MEAN.fit":[320,1],"lor.MEAN.awe":[350,1],"lor.MEAN.beast":[1500,1],"lor.MEAN.root":[500,1],"lor.MEAN.pray":[1100,1],"lor.MEAN.time":[3000,1],"lor.MEAN.join":[2600,1],"lor.MEAN.learn":[260,1],"lor.MEAN.text":[450,1],"lor.MEAN.bring":[150,1],"lor.WRITE":[1000,1000],"lor.DIG":[70,1],"lor.FORGET":[900,1],"lor.OPEN":[0,1],"lor.LAMP":[270,1],"lor.OATH":[600,1],"lor.NONE":[900,1],"lor.OATHGO":[1000,1000],"lor.SHROAD":[22,1],"lor.SHSEA":[18,1],"lor.SHNEAR":[3,1],"lor.NAME":[1000,1000],"img.TOOL":[40,1],"img.EDGE":[480,1],"img.PUN":[300,1],"img.TALE":[330,1],"img.MYTH":[560,1],"img.COPY":[26,1],"img.LOCAL":[620,1],"img.BOOK":[420,1],"img.FAITH":[430,1],"img.NEW":[70,1],"mrk.SIZE":[4100,1000],"mrk.CLASH":[900,1],"mrk.RECORD":[140,1],"mrk.ODD":[220,1],"mrk.FAT":[200,1],"mrk.JOIN":[2600,1],"mrk.JOINB":[900,1],"ver.SPREAD":[1250,1000]};MODS.$tab={"econ":["LOADS","ARMS","GOODS","METALS"],"lore":["WEIGHT","BIGNESS"],"verse":["WORDS"],"tech_":["LIT","COPY","WROTE","READ","GO"]};
// fast.py 的網頁版：同樣的名字、同樣的結果，用平的陣列寫，快很多
MODS['fast'] = ($X, $) => {
  const ND = $.ND,
    np = $.np,
    fl = Math.floor;
  const nums = (a) => (a instanceof ND ? a.d : Float64Array.from(a, Number));
  const KEEP = (MODS.$keep ??= new Map()); // 同樣的路網只算一次
  const paths = (I, J, W, n) => {
    let h = 7,
      g = 11;
    for (let i = 0; i < W.length; i++) {
      const v = W[i] * 1024;
      h = (Math.imul(h, 31) + (v | 0) + ((v * 4096) | 0)) | 0;
      g = (Math.imul(g, 1000003) ^ (v | 0)) | 0;
    }
    const k = h + '/' + g + '/' + W.length;
    let r = KEEP.get(k);
    if (!r) {
      r = $.sp.dijkstra($.sp.csr_matrix([W, [I, J]], [n, n]));
      const D = r[0].d,
        o = new Int16Array(n * n);
      // 遠的先算：每一列照距離排好
      const ix = Array.from({ length: n }, (_, i) => i);
      for (let i = 0; i < n; i++) {
        const b = i * n,
          z = ix.slice().sort((x, y) => (D[b + x] > D[b + y] ? -1 : D[b + x] < D[b + y] ? 1 : x - y));
        for (let j = 0; j < n; j++) o[b + j] = z[j];
      }
      r[1].order = o;
      if (KEEP.size < (MODS.$keepMax ?? 220)) KEEP.set(k, r);      // 記憶體小的手機不留，要用時再算一次
    }
    return r;
  };
  const gravity = (mm, dist, L, diff, lv, gap, tz, scale) => {
    const n = mm.length,
      a = Float64Array.from(mm, (v) => Math.pow(v, 0.72)),
      z = Float64Array.from(tz, Math.sqrt),
      D = dist.d,
      F = diff.d,
      o = new Float64Array(n * n);
    for (let i = 0; i < n; i++)
      for (let j = 0, k = i * n; j < n; j++, k++) {
        if (i === j) continue;
        const d = D[k],
          g = 1 + gap * Math.min(Math.abs(lv[i] - lv[j]), 2),
          x = a[i] * a[j] * F[k] * g;
        if (!((x / (1 + d / 60)) * 7 * scale * z[i] * z[j] >= 1.4999)) continue;
        const f = ((x * Math.exp(-d / Math.min(L[i], L[j]))) / (1 + d / 60)) * 7 * scale * (z[i] * z[j]);
        if (f >= 1.5) o[k] = fl(f * 1024) / 1024;
      }
    return new ND(o, [n, n], 'f');
  };
  const carry = (f, dist, pre, n, edges) => {
    const T = new Float64Array(n),
      E = edges ? new Map() : null,
      acc = new Float64Array(n),
      O = pre.order,
      P = pre.d;
    for (let i = 0; i < n; i++) {
      const b = i * n;
      acc.set(f.d.subarray(b, b + n));
      for (let z = 0; z < n; z++) {
        const j = O[b + z],
          v = acc[j];
        if (j === i || v <= 0) continue;
        const k = P[b + j];
        if (k < 0) continue;
        if (E) {
          const e = j < k ? j * 4096 + k : k * 4096 + j;
          E.set(e, (E.get(e) || 0) + v / 2);
        }
        if (k !== i) {
          T[k] += v / 2;
          acc[k] += v;
        }
      }
    }
    const D = $.D();
    if (E) for (const [e, v] of E) D.set([fl(e / 4096), e % 4096], v);
    return [new ND(T, [n], 'f'), D];
  };
  const favour = (f, lg, mi, toll = 0.25, same = 0.1) => {
    const n = lg.length,
      o = new Float64Array(n * n),
      s = new Float64Array(n),
      F = f.d;
    for (let i = 0; i < n; i++) {
      let t = 0;
      for (let j = 0, k = i * n; j < n; j++, k++) {
        const v = F[k];
        if (v) t += o[k] = fl(v * (1 + toll * (lg[i] >= 0 && lg[i] === lg[j] ? 1 : 0)) * (1 + same * (mi[i] >= 0 && mi[i] === mi[j] ? 1 : 0)) * 1024) / 1024;
      }
      s[i] = Math.max(t, 1e-9);
    }
    return [new ND(o, [n, n], 'f'), new ND(s, [n], 'f')];
  };
  const pool = (X, g, k) => {
    const [n, m] = X.shape,
      o = new Float64Array(n * k),
      d = X.d;
    for (let i = 0; i < n; i++)
      for (let j = 0, z = i * m; j < m; j++, z++) {
        const v = d[z];
        if (v && g[j] >= 0) o[i * k + g[j]] += v;
      }
    return new ND(o, [n, k], 'f');
  };
  const pool2 = (X, g, k, a, b) => {
    const [n, m] = X.shape,
      o = new Float64Array(k * k),
      d = X.d;
    for (let i = 0; i < n; i++) {
      if (!a[i] || g[i] < 0) continue;
      const r = g[i] * k;
      for (let j = 0, z = i * m; j < m; j++, z++) {
        const v = d[z];
        if (v && b[j] && g[j] >= 0) o[r + g[j]] += v;
      }
    }
    return new ND(o, [k, k], 'f');
  };
  const settle = (f1, S1, thru, v, stg, S, w0, budget) => {
    const n = stg.length,
      M = S.shape[1],
      F = f1.d,
      V = v.d,
      s1 = S1.d,
      W = w0.d,
      out = new Float64Array(S.d),
      net = new Float64Array(n),
      toll = Float64Array.from(thru.d, (t, i) => t * 0.04 * V[i] * 30 * 1e6),
      hv = Float64Array.from(S.d, (x) => fl((x * budget) / 1000)),
      row = new Float64Array(n),
      R = new Float64Array(n * n),
      out_ = new Float64Array(M * n),
      in_ = new Float64Array(M * n);
    for (let i = 0; i < n; i++) {
      let t = 0;
      for (let j = 0, k = i * n; j < n; j++, k++) {
        row[j] = 0;
        const f = F[k];
        if (!f || i === j) continue;
        const x = fl((Math.max(0, (f / 2) * (V[j] - V[i])) * 30 * 1e6 + (f / s1[j]) * toll[j]) / 1024) * 1024;
        if (stg[i] >= 6 && stg[j] >= 6) {
          net[j] += x;
          net[i] -= x;
        } else if (stg[j] >= 2) {
          row[j] = x;
          t += x;
        }
      }
      let h = 0;
      for (let m = 0; m < M; m++) h += hv[i * M + m] * W[i * M + m];
      const z = Math.max(Math.max(t, h), 1e-9);
      if (t > 0)
        for (let j = 0; j < n; j++) {
          const x = row[j];
          if (!x) continue;
          const r = x / z;
          for (let m = 0; m < M; m++) {
            const y = hv[i * M + m];
            if (!y) continue;
            const p = fl(y * r);
            out_[m * n + i] += p;
            in_[m * n + j] += p;
          }
        }
    }
    for (let m = 0; m < M; m++)
      for (let i = 0; i < n; i++) {
        const d = in_[m * n + i] - out_[m * n + i];
        out[i * M + m] += d;
        net[i] += d * W[i * M + m];
      }
    return [new ND(out, S.shape.slice(), 'f'), new ND(net, [n], 'f')];
  };
  const alike = (X, k, tales) => {
    const [f, t, th, l, fam, p, ph, s] = X,
      n = l.d.length,
      NF = f.shape[1],
      [, NE, NP] = t.shape,
      M = p.length,
      O = Array.from({ length: 5 }, () => new Float64Array(n)),
      few = new Float64Array(n),
      a = f.d,
      T = t.d,
      H = th.d,
      G = ph.d,
      kf = k * NF,
      kt = k * NE;
    for (let c = 0; c < n; c++) {
      let z = 0;
      for (let b = 0, i = c * NF; b < NF; b++, i++) z += a[i] < a[kf + b] ? a[i] : a[kf + b];
      O[0][c] = z;
      let any = 0;
      z = 0;
      for (let e = 0; e < NE; e++) {
        const u = H[c * NE + e],
          v = H[kt + e];
        if (u || v) any++;
        if (u && v) {
          let q = 0;
          const x = (c * NE + e) * NP,
            y = (kt + e) * NP;
          for (let i = 0; i < NP; i++) if (T[x + i] === T[y + i]) q++;
          z += 400 + fl((600 * q) / 7);
        }
      }
      O[1][c] = any ? fl(z / any) : -1;
      few[c] = Math.min(any, tales);
      O[2][c] = l.d[c] === l.d[k] ? 1000 : fam.d[c] === fam.d[k] ? 450 : 0;
      any = z = 0;
      for (let m = 0; m < M; m++) {
        const u = G[c * M + m],
          v = G[k * M + m];
        if (u || v) any++;
        if (u && v) {
          const d = p[m].d,
            w = p[m].shape[1];
          let q = 0;
          for (let i = 0; i < w; i++) if (d[c * w + i] === d[k * w + i]) q++;
          z += fl((1000 * q) / w);
        }
      }
      O[3][c] = any ? fl(z / any) : -1;
      O[4][c] = s.d[c] < 0 && s.d[k] < 0 ? -1 : s.d[c] === s.d[k] ? 1000 : 0;
    }
    return [O.map((d) => new ND(d, [n], 'f')), new ND(few, [n], 'f')];
  };
  $X.exp('fast', { paths: [() => paths], gravity: [() => gravity], carry: [() => carry], favour: [() => favour], pool: [() => pool], pool2: [() => pool2], settle: [() => settle], alike: [() => alike] });
};

// 幾個只看字串的小函式，改成手寫的
{
  const old = MODS['script_rules_candidate'];
  MODS['script_rules_candidate'] = ($X, $) => {
    old($X, $);
    const m = $X.mods['script_rules_candidate'],
      AF = new Set(m.AFF),
      SK = new Set(m.SKIP),
      MO = new Set(m.MOD),
      seen = new Map();
    m.segs = (s) => {
      let r = seen.get(s);
      if (r) return r;
      r = [];
      for (let i = 0; i < s.length; i++) {
        const c = s[i];
        if (SK.has(c) || (c >= '\u4e00' && c <= '\u9fff')) continue;
        if (((c >= '\u0300' && c <= '\u036f') || MO.has(c)) && r.length) {
          r[r.length - 1] += c;
          continue;
        }
        const t = s.slice(i, i + 2);
        if (AF.has(t)) {
          r.push(t);
          i++;
        } else r.push(c);
      }
      seen.set(s, r);
      return r;
    };
    m.dist = (a, b) => {
      const n = a.length,
        w = b.length;
      if (a === b) return 0;
      let i = 0;
      if (n === w) {
        while (i < n && a[i] === b[i]) i++;
        if (i === n) return 0;
      }
      const p = DP;
      for (let j = 0; j <= w; j++) p[j] = j;
      for (i = 1; i <= n; i++) {
        let d = p[0];
        p[0] = i;
        const x = a[i - 1];
        for (let j = 1; j <= w; j++) {
          const u = p[j],
            v = Math.min(u + 1, p[j - 1] + 1, d + (x === b[j - 1] ? 0 : 1));
          d = u;
          p[j] = v;
        }
      }
      return Math.floor((1000 * p[w]) / Math.max(n, w, 1));
    };
  };
  const DP = new Int32Array(256);
}

// 這一個在中間會算到十的十八次方，一般的數字放不下，改用大整數；結果只有一千零一種，記起來
{
  const old = MODS['tongue_rules_candidate'],
    isq = (n) => {
      let x = BigInt(Math.floor(Math.sqrt(Number(n))));
      while (x * x > n) x--;
      while ((x + 1n) * (x + 1n) <= n) x++;
      return x;
    },
    memo = new Map();
  MODS['tongue_rules_candidate'] = ($X, $) => {
    old($X, $);
    $X.mods['tongue_rules_candidate'].root16 = (x, k) => {
      x = Math.max(0, Math.min(1000, x));
      const id = x * 16 + k;
      let r = memo.get(id);
      if (r === undefined) {
        const G = 10n ** 9n;
        let v = BigInt(x) * 10n ** 15n,
          o = G;
        for (let i = 0; i < 4; i++) {
          v = isq(v) * G;
          if ((k >> (3 - i)) & 1) o = (o * (v / G)) / G;
        }
        memo.set(id, (r = Number(o / 10n ** 6n)));
      }
      return r;
    };
  };
}

// 規則台：dial/dials_candidate.py 的同一件事。改過的數字從 rules.json 讀
MODS['dials_candidate'] = ($X, $) => {
  const G = MODS.$gen,
    T = MODS.$tab,
    f = $X.env.get('RULES'),
    CFG = f ? $X.files.get('rules.json').set : {},
    v = (k) => {
      const [a, d] = G[k],
        x = CFG[k] ?? a;
      return d === 1 ? x : x / d;
    },
    table = (k) => $.D(Object.keys(G).filter((x) => x.startsWith(k + '.')).map((x) => [x.slice(k.length + 1), v(x)])),
    put = (t, p, x) => {
      const k = p[0];
      if (Array.isArray(t)) return t.map((a, i) => (i === +k ? (p.length > 1 ? put(a, p.slice(1), x) : x) : a));
      const q = t.has(k) ? k : +k;
      t.set(q, p.length > 1 ? put(t.at(q), p.slice(1), x) : x);
      return t;
    },
    use = (n, m) => {
      for (const k of Object.keys(CFG).sort()) {
        const p = k.split('.');
        if (p[0] !== n) continue;
        if ((T[n] || []).includes(p[1])) m[p[1]] = put(m[p[1]], p.slice(2), CFG[k]);
        else put(m.P, p.slice(1), CFG[k]);
      }
      return m;
    };
  $X.exp('dials_candidate', { v: [() => v], table: [() => table], use: [() => use] });
};

importScripts('pipe.js');
