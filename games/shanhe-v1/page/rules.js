/* 文字與口音的共用規則。和 engine/src/script_rules_candidate.py 是同一套，輸出逐字相同。
   表意和表音走同一組函式，差別只有文字包的 unit：一個符號記什麼。全部用整數，比例是千分比。 */
const Rules = (() => {
  const FORMAT = 'script-pack-v1',
    UNITS = ['word', 'syllable', 'abugida', 'consonant', 'phone', 'feature'],
    DIRS = ['ltr', 'rtl', 'ttb'],
    P = { LAG: 150, REFORM: 350, SCHOOL: 300, LOAN: 340, COMPOUND: 3, REBUS: 250, AMBIG: 100, PRESS: 170, KEEP: 4, LOSS: 30, WORDS: 2000, CROWD: 10000, GROW: 1223, TOP: 2830, LOW: 320, FADE: 920 },
    KINDS = ['弱化', '強化', '脫落', '增音', '合併', '顎化', '清濁', '元音移動', '聲調'];
  const VOW = 'aiueoɑɐæəɛɪɨɯɔɒœøɤɵʊʌʏyɿʅãõĩũẽ',
    MOD = 'ʰʷˤːˑ˞',
    AFF = ['tɕ', 'dʑ', 'ts', 'dz', 'tʃ', 'dʒ', 'ʈʂ', 'ɖʐ', 'tʂ', 'dʐ'],
    SKIP = '˥˦˧˨˩*?.- ';
  const div = (a, b) => Math.floor(a / b);
  // 依字碼排序，和 Python 相同
  const cmp = (a, b) => {
    const x = [...a],
      y = [...b];
    for (let i = 0; i < x.length && i < y.length; i++) if (x[i] !== y[i]) return x[i].codePointAt(0) - y[i].codePointAt(0);
    return x.length - y.length;
  };
  const srt = (a) => [...a].sort(cmp);

  const spread = (reach, road, realm, speech) => div(div(div((reach + 100) * (600 + div(road * 4, 10)), 1000) * (realm ? 1000 : 860), 1000) * (speech ? 1000 : 550), 1000);
  // 人數每多一倍乘上 per（千分比），中間直線內插
  function scale(n, per) {
    const b = P.CROWD;
    let r = 1000;
    n = Math.max(1, n);
    while (n >= 2 * b) ((r = div(r * per, 1000)), (n = div(n, 2)));
    while (n < b) ((n *= 2), (r = div(r * 1000, per)));
    return r + div(r * (per - 1000) * (n - b), b * 1000);
  }
  const crowd = (people) => people.reduce((s, [n, w]) => s + div(n * w, 1000), 0),
    pace = (n) => Math.max(P.LOW, Math.min(P.TOP, scale(n, P.GROW))),
    fade = (n) => Math.max(620, Math.min(1610, scale(n, P.FADE)));
  function speak(form, laws) {
    for (const [a, b, every] of laws) form = form.replace(new RegExp(a, every ? 'gu' : 'u'), b) || form;
    return form;
  }
  function segs(s) {
    const o = [];
    for (let i = 0; i < s.length; ) {
      const c = s[i];
      if (SKIP.includes(c) || (c >= '\u4e00' && c <= '\u9fff')) {
        i++;
        continue;
      }
      if (((c >= '\u0300' && c <= '\u036f') || MOD.includes(c)) && o.length) {
        o[o.length - 1] += c;
        i++;
        continue;
      }
      if (AFF.includes(s.slice(i, i + 2))) {
        o.push(s.slice(i, i + 2));
        i += 2;
        continue;
      }
      o.push(c);
      i++;
    }
    return o;
  }
  const isV = (g) => (VOW.includes(g[0]) && g[0] !== 'y') || g.includes('\u0329');
  function project(unit, lex, gs) {
    if (unit === 'word') return [lex];
    if (unit === 'consonant') return gs.filter((g) => !isV(g));
    if (unit === 'syllable') {
      const o = [];
      let c = '';
      for (const g of gs)
        if (isV(g)) {
          o.push(c + g);
          c = '';
        } else {
          if (c) o.push(c);
          c = g;
        }
      return c ? [...o, c] : o;
    }
    return [...gs];
  }
  function dist(a, b) {
    if (a.length === b.length && a.every((x, i) => x === b[i])) return 0;
    let p = Array.from({ length: b.length + 1 }, (_, i) => i);
    for (let i = 1; i <= a.length; i++) {
      const q = [i];
      for (let j = 1; j <= b.length; j++) q.push(Math.min(p[j] + 1, q[j - 1] + 1, p[j - 1] + (a[i - 1] !== b[j - 1] ? 1 : 0)));
      p = q;
    }
    return div(p.at(-1) * 1000, Math.max(a.length, b.length, 1));
  }
  const gap = (unit, old, now) => (now.length ? div(old.reduce((s, a, i) => (i < now.length ? s + dist(project(unit, ...a), project(unit, ...now[i])) : s), 0), now.length) : 0);
  function refYear(year, adopt, press = null, reforms = []) {
    const drift = (press === null || year < press ? year : press) - P.LAG;
    return Math.min(year, Math.max(adopt, drift, ...reforms.filter((r) => r <= year)));
  }
  const readable = (ua, ub, text, home) => (ua === ub ? 1000 - gap(ua, text, home) : 0);
  const echo = (pairs) => (pairs.length ? div(pairs.reduce((s, [a, b]) => s + 1000 - dist(a, b), 0), pairs.length) : 0);
  function ambiguity(unit, words) {
    const a = new Set(words.map(([, g]) => g.join('|'))),
      b = new Set(words.map(([l, g]) => project(unit, l, g).join('|')));
    return a.size && unit !== 'word' ? div((a.size - b.size) * 1000, a.size) : 0;
  }

  /* ---------- 缺了就借最近的，會混就加記號 ---------- */
  const CF = { p: [0, 0, 0], b: [0, 1, 0], m: [0, 1, 2], w: [0, 1, 4], f: [0, 0, 1], v: [0, 1, 1], t: [1, 0, 0], d: [1, 1, 0], n: [1, 1, 2], s: [1, 0, 1], z: [1, 1, 1], l: [1, 1, 3], r: [1, 1, 3], y: [2, 1, 4], k: [3, 0, 0], g: [3, 1, 0], ŋ: [3, 1, 2], x: [3, 0, 1], h: [4, 0, 1] },
    VF = { i: [0, 0], e: [1, 0], a: [2, 1], o: [1, 2], u: [0, 2] };
  function near(a, b) {
    if (a === b) return 0;
    let x = CF[a[0]],
      y = CF[b[0]];
    if (x && y) return 2 * Math.abs(x[0] - y[0]) + (x[2] === y[2] ? 0 : 4) + Math.abs(x[1] - y[1]) + 1;
    x = VF[a[0]];
    y = VF[b[0]];
    if (x && y) return 2 * Math.abs(x[0] - y[0]) + 2 * Math.abs(x[1] - y[1]) + 1;
    return 99;
  }
  // 最小的一個；同分取字碼小的
  const least = (L, f) => {
    let b,
      v = Infinity;
    for (const k of L) {
      const d = f(k);
      if (d < v || (d === v && cmp(k, b) < 0)) {
        v = d;
        b = k;
      }
    }
    return b;
  };
  function borrow(want, have, need) {
    if (have.includes(want)) return [want, 0];
    if (!have.length) return ['', 0];
    const pick = (w) => least(have, (k) => near(w, k)),
      k = pick(want);
    if (near(want, k) > 90) return ['', 0];
    const rivals = need.filter((w) => !have.includes(w) && near(w, pick(w)) <= 90 && pick(w) === k),
      clash = need.includes(k) || rivals.length > 1;
    return [k, clash ? (rivals.includes(want) ? rivals.indexOf(want) + 1 : 1) : 0];
  }
  const part = (g) => {
    const f = CF[g[0]];
    if (!f) return '';
    const base = f[0] === 1 && f[2] === 1 ? '@s' : '@' + 'ptskh'[f[0]];
    return base + ['', '', '+n', '+l', '+w'][f[2]] + (f[1] && f[2] < 2 ? '+b' : '');
  };
  function encode(pack, words, need = [], stage = 5) {
    const u = pack.unit,
      S = pack.signs,
      out = [];
    if (u === 'word') {
      const rd = pack.reads || {};
      for (const [lex, gs, cls] of words) {
        if (S[lex]) {
          out.push([lex, 0, '', '', 0]);
          continue;
        }
        const L = gs.length ? Object.keys(S).filter((k) => k in rd && k !== cls) : [],
          D = Object.fromEntries(L.map((k) => [k, dist(segs(rd[k]), gs)])),
          b = L.length ? least(L, (k) => D[k]) : '',
          snd = b && (D[b] <= P.LOAN || stage >= P.COMPOUND || !S[cls]) ? b : '',
          sem = S[cls] ? cls : '';
        if (stage < P.COMPOUND && snd) out.push([snd, 0, '', '', 0]);
        else if (snd && sem) out.push([snd, 0, '', sem, 0]);
        else if (snd || sem) out.push([snd || sem, 1, '', '', 0]);
        else out.push(['', 0, '', '', 0]);
      }
      return out;
    }
    need = srt(new Set([...need, ...words.flatMap((w) => w[1])]));
    const one = Object.keys(S).filter((k) => !'+@'.includes(k[0]) && segs(k).length === 1),
      C = srt(one.filter((k) => k !== '0' && !isV(k))),
      V = srt(one.filter((k) => isV(k)));
    for (const [, gs] of words) {
      if (u === 'phone')
        for (const g of gs) {
          const [k, m] = borrow(g, isV(g) ? V : C, need);
          out.push([k, m, '', '', 0]);
        }
      else if (u === 'consonant') {
        if (gs.length && isV(gs[0]) && S['0']) out.push(['0', 0, '', '', 0]);
        for (const g of gs)
          if (!isV(g)) {
            const [k, m] = borrow(g, C, need);
            out.push([k, m, '', '', 0]);
          }
      } else if (u === 'feature')
        for (const g of gs) {
          if (isV(g)) {
            const [k, m] = borrow(g, V, need);
            out.push([k, m, '', '', 0]);
          } else out.push([S[g] ? g : part(g), 0, '', '', 0]);
        }
      else
        for (let i = 0; i < gs.length; ) {
          const c = isV(gs[i]) ? '' : gs[i],
            j = i + (c ? 1 : 0),
            v = j < gs.length && isV(gs[j]) ? gs[j] : '';
          i = j + (v ? 1 : 0);
          if (u === 'abugida') {
            const [k, m] = c ? borrow(c, C, need) : S['0'] ? ['0', 0] : V.length ? borrow(v, V, need) : ['', 0];
            let vm = !v || (v === (pack.inherent ?? 'a') && c) ? '' : v;
            if (vm && !c && !S['0']) vm = '';
            out.push([k, m, v ? vm : '-', '', 0]);
          } else {
            const y = c + v;
            if (v && S[y]) {
              out.push([y, 0, '', '', 0]);
              continue;
            }
            const A = Object.keys(S).filter((k) => !'+@0'.includes(k[0])),
              far = (k) => {
                const z = segs(k),
                  kc = isV(z[0]) ? '' : z[0],
                  kv = isV(z.at(-1)) ? z.at(-1) : '';
                return (kc === c ? 0 : c && kc ? near(c, kc) : 9) * 3 + (kv === v || !v ? 0 : kv ? near(v, kv) : 9);
              };
            out.push([A.length ? least(A, far) : '', v ? 1 : 0, '', '', v ? 0 : 1]);
          }
        }
    }
    return out;
  }

  /* ---------- 借給別的語言、學習、失傳 ---------- */
  function adoptUnit(unit, related, years, words = []) {
    if (unit === 'word' && !related && years >= P.REBUS) return 'syllable';
    if (unit === 'consonant' && !related && ambiguity('consonant', words) > P.AMBIG) return 'phone';
    return unit;
  }
  const signsNeeded = (unit, c, v) => ({ word: P.WORDS, syllable: c * v + v, abugida: c + v, consonant: c, phone: c + v, feature: 9 + v })[unit];
  function learnMonths(n) {
    let k = 0;
    for (; n > 8; k++) n = (n + 1) >> 1;
    return 6 + 5 * k;
  }
  function literacy(now, unit, c, v, school, years) {
    const cap = Math.min(980, div(school * 36, 24 + learnMonths(signsNeeded(unit, c, v))));
    for (; years >= 30; years -= 30) now += div(cap - now, 2);
    return now + div((cap - now) * years, 60);
  }
  function decipher(unit, descendant, bilingual, kin) {
    const sound = (unit !== 'word' && (kin || bilingual)) || (unit === 'word' && kin && descendant);
    return { sound: !!sound, sense: !!(bilingual || (unit === 'word' && kin) || (sound && descendant)) };
  }

  /* ---------- 字形 ---------- */
  function cells(st) {
    const s = new Set(),
      cl = (v) => Math.min(99, Math.max(0, v));
    for (const a of st)
      for (let i = 0; i < a.length - 2; i += 2) {
        const [x, y, X, Y] = a.slice(i, i + 4),
          n = div(Math.max(Math.abs(X - x), Math.abs(Y - y)), 4) + 1;
        for (let k = 0; k <= n; k++) s.add(div(cl(x + div((X - x) * k, n)) * 16, 100) + 16 * div(cl(y + div((Y - y) * k, n)) * 16, 100));
      }
    return s;
  }
  const diff = (a, b) => {
    let n = 0;
    for (const v of a) if (!b.has(v)) n++;
    for (const v of b) if (!a.has(v)) n++;
    return n;
  };
  const apart = (a, b) => diff(cells(a), cells(b));
  function length(p) {
    let s = 0;
    for (let i = 0; i < p.length - 2; i += 2) {
      const x = Math.abs(p[i + 2] - p[i]),
        y = Math.abs(p[i + 3] - p[i + 1]);
      s += Math.max(x, y) + div(Math.min(x, y), 2);
    }
    return s;
  }
  const complexity = (st) => st.reduce((s, p) => s + div(length(p), 10) + 2 + div(p.length, 2), 0);
  function thin(p, e) {
    const q = [];
    for (let i = 0; i < p.length; i += 2) q.push([p[i], p[i + 1]]);
    const go = (q) => {
      if (q.length < 3) return q;
      const [ax, ay] = q[0],
        [bx, by] = q.at(-1),
        L = (bx - ax) ** 2 + (by - ay) ** 2;
      let best = -1,
        k = 0;
      for (let i = 1; i < q.length - 1; i++) {
        const c = (bx - ax) * (ay - q[i][1]) - (ax - q[i][0]) * (by - ay),
          d = L ? c * c : (q[i][0] - ax) ** 2 + (q[i][1] - ay) ** 2;
        if (d > best) {
          best = d;
          k = i;
        }
      }
      return best > e * e * (L || 1) ? [...go(q.slice(0, k + 1)).slice(0, -1), ...go(q.slice(k))] : [q[0], q.at(-1)];
    };
    return go(q).flat();
  }
  const cmpA = (a, b) => {
    for (let i = 0; i < a.length && i < b.length; i++) if (a[i] !== b[i]) return a[i] - b[i];
    return a.length - b.length;
  };
  function compress(signs, years) {
    const a = Math.min(P.PRESS, Math.max(0, years)),
      ks = srt(Object.keys(signs)),
      S = Object.fromEntries(ks.map((k) => [k, signs[k].map((p) => [...p])]));
    if (!a) return S;
    const B = Object.fromEntries(ks.map((k) => [k, cells(S[k])]));
    let m0 = Infinity;
    ks.forEach((x, i) => ks.slice(i + 1).forEach((y) => (m0 = Math.min(m0, diff(B[x], B[y])))));
    const keep = Math.min(P.KEEP, m0),
      ok = (k, st) => {
        if (!st.length) return false;
        const b = cells(st);
        return ks.every((j) => j === k || diff(b, B[j]) >= keep);
      },
      put = (k, st) => {
        S[k] = st;
        B[k] = cells(st);
      };
    for (const k of ks) {
      const t = S[k].map((p) => thin(p, div(a * 5, P.PRESS)));
      if (ok(k, t)) put(k, t);
      for (const p of [...S[k]].sort((x, y) => length(x) - length(y) || cmpA(x, y)))
        if (length(p) < div(a * 14, P.PRESS) && S[k].length > 1) {
          const t = S[k].filter((q) => q !== p);
          if (ok(k, t)) put(k, t);
        }
    }
    return S;
  }

  /* ---------- 一步 ---------- */
  function step(state, inp) {
    const s = { ...state, reforms: [...state.reforms] },
      ev = [],
      y = (s.year = state.year + inp.dt),
      log = (rule, what, cause) => ev.push({ rule, year: y, what, cause });
    if (s.lost) {
      if (inp.teach) {
        s.lost = false;
        s.adopt = y;
        s.lit = P.LOSS;
        log('L10', '重新學回來', '有留下的字書');
      }
      return [s, ev];
    }
    if (inp.press && s.press === null) {
      s.press = y;
      log('L3', '寫法停住', '開始印刷');
    }
    if (inp.order === 'shape') log('L9', '統一字形', '官府命令');
    if (inp.order === 'spelling' || (s.press !== null && inp.gap >= P.REFORM && inp.school >= P.SCHOOL)) {
      s.reforms.push(y);
      log('L9', '寫法追上口語', inp.order === 'spelling' ? '官府命令' : '落差太大，學校推得動');
    }
    s.lit = literacy(s.lit, s.unit, inp.c, inp.v, inp.school, inp.dt);
    if (inp.shock && s.lit < P.LOSS) {
      s.lost = true;
      s.lit = 0;
      log('L10', '失傳', '會讀的人太少，又遇上大亂');
    }
    return [s, ev];
  }

  /* ---------- 文字包 ---------- */
  const KEYS = ['format', 'id', 'version', 'name', 'author', 'license', 'origin', 'unit', 'dir', 'layout', 'inherent', 'signs', 'reads', 'born', 'note', 'depends'];
  const LAYOUTS = ['plain', 'round', 'bar', 'join', 'spine', 'block'];
  const text = (v, n) => typeof v === 'string' && v.length > 0 && [...v].length <= n;
  // 選填欄位的格式。空著不填可以，填錯不行
  function optional(p, e) {
    const obj = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
    if ('layout' in p && !LAYOUTS.includes(p.layout)) e.push('layout 要是 ' + LAYOUTS.join('、') + ' 其中一個');
    if ('inherent' in p && !['a', 'e', 'i', 'o', 'u'].includes(p.inherent)) e.push('inherent 要是 a、e、i、o、u 其中一個');
    const b = 'born' in p ? p.born : 0;
    if (!Number.isInteger(b) || b < -100000 || b > 100000) e.push('born 要是整數年份');
    if ('note' in p && !text(p.note, 200)) e.push('note 要是 1 到 200 個字');
    const r = 'reads' in p ? p.reads : {};
    if (!obj(r) || Object.entries(r).some(([k, x]) => !text(k, 8) || !text(x, 24))) e.push('reads 要是「符號：讀音」，讀音 24 字以內');
    const d = 'depends' in p ? p.depends : [];
    if (!Array.isArray(d) || d.length > 32 || d.some((x) => typeof x !== 'string' || !/^[a-z0-9_-]{2,32}\.[a-z0-9_-]{2,32}(@[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4})?$/.test(x))) e.push('depends 要是「作者.名稱@版本」的清單');
  }
  // 鍵排序後的固定寫法，用來比兩個文字包是不是同一份
  const canon = (v) => (Array.isArray(v) ? '[' + v.map(canon).join(',') + ']' : v && typeof v === 'object' ? '{' + srt(Object.keys(v)).map((k) => JSON.stringify(k) + ':' + canon(v[k])).join(',') + '}' : JSON.stringify(v));
  function validate(p) {
    const e = [],
      w = [],
      obj = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
    if (!obj(p)) return [['檔案不是文字包'], w];
    if (p.format !== FORMAT) e.push('format 要寫 ' + FORMAT);
    if (!/^[a-z0-9_-]{2,32}\.[a-z0-9_-]{2,32}$/.test(String(p.id ?? ''))) e.push('id 要寫成「作者.名稱」，只用小寫英文、數字、底線和減號');
    if (!/^[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}$/.test(String(p.version ?? ''))) e.push('version 要寫成 1.0.0 這樣');
    for (const [k, t] of [['name', '名稱'], ['author', '作者'], ['license', '授權']]) if (typeof p[k] !== 'string' || !p[k].length || [...p[k]].length > 60) e.push(t + '要填，60 字以內');
    if (!UNITS.includes(p.unit)) e.push('unit 要是 ' + UNITS.join('、') + ' 其中一個');
    if (!DIRS.includes('dir' in p ? p.dir : 'ltr')) e.push('dir 要是 ' + DIRS.join('、') + ' 其中一個');
    const bad = srt(Object.keys(p).filter((k) => !KEYS.includes(k)));
    if (bad.length) e.push('文字包只能放資料，這些欄位不收：' + bad.slice(0, 6).join('、'));
    optional(p, e);
    const S = p.signs,
      n = obj(S) ? Object.keys(S).length : 0;
    if (n < 1 || n > 600) {
      e.push('符號要有 1 到 600 個');
      return [e, w];
    }
    const ka = srt(Object.keys(S));
    for (const k of ka) {
      const st = S[k];
      if (!k.length || [...k].length > 8) e.push('符號的鍵要 1 到 8 個字');
      else if (!Array.isArray(st) || st.length < 1 || st.length > 24) e.push(`「${k}」要有 1 到 24 筆`);
      else if (st.some((q) => !Array.isArray(q) || q.length < 4 || q.length > 200 || q.length % 2 || q.some((v) => !Number.isInteger(v) || v < -10 || v > 110))) e.push(`「${k}」的筆畫要是整數座標，範圍 −10 到 110`);
      if (e.length > 12) return [e, w];
    }
    if (e.length) return [e, w];
    const ks = ka.filter((k) => k[0] !== '+'),
      B = Object.fromEntries(ks.map((k) => [k, cells(S[k])]));
    ks.forEach((a, i) =>
      ks.slice(i + 1).forEach((b) => {
        const d = diff(B[a], B[b]);
        if (d === 0) e.push(`「${a}」和「${b}」畫得一樣`);
        else if (d < P.KEEP) w.push(`「${a}」和「${b}」很像，縮小會分不出來`);
      }),
    );
    if (p.unit === 'word' && !(p.reads && Object.keys(p.reads).length)) w.push('沒有填讀音，缺字時只能用意符，不能借音');
    return [e.slice(0, 12), w.slice(0, 12)];
  }
  return { FORMAT, UNITS, DIRS, P, KINDS, spread, crowd, pace, fade, speak, segs, isV, project, dist, gap, refYear, readable, echo, ambiguity, near, encode, adoptUnit, signsNeeded, learnMonths, literacy, decipher, cells, apart, length, complexity, thin, compress, step, validate, canon };
})();
if (typeof module !== 'undefined') module.exports = Rules;
