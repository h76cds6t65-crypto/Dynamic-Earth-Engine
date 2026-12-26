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
