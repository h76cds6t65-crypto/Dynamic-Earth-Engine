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
