/* 規則示範與自創文字工坊。規則全部呼叫 rules.js，畫法全部呼叫 glyph.js，這裡只有介面 */
(() => {
  const $ = (q) => document.querySelector(q),
    el = (t, a = {}, ...c) => {
      const e = document.createElement(t);
      for (const k in a) k === 'text' ? (e.textContent = a[k]) : k.startsWith('on') ? (e[k] = a[k]) : e.setAttribute(k, a[k]);
      e.append(...c);
      return e;
    },
    ink = () => getComputedStyle(document.body).color,
    fit = (c, h) => {
      const q = Math.min(2, devicePixelRatio || 1),
        w = c.clientWidth || 200;
      c.style.height = h + 'px';
      c.width = w * q;
      c.height = h * q;
      const x = c.getContext('2d');
      x.scale(q, q);
      return [x, w];
    };
  // 點多的筆畫走平滑曲線，直筆照原樣
  const trace = (x, p) => {
    x.beginPath();
    if (p.length < 14) for (let i = 0; i < p.length; i += 2) x.lineTo(p[i], p[i + 1]);
    else {
      x.moveTo(p[0], p[1]);
      for (let i = 2; i < p.length - 2; i += 2) x.quadraticCurveTo(p[i], p[i + 1], (p[i] + p[i + 2]) / 2, (p[i + 1] + p[i + 3]) / 2);
      x.lineTo(p.at(-2), p.at(-1));
    }
    x.stroke();
  };
  const UN = [
    ['word', '表意', '一字記一詞'],
    ['syllable', '音節', '一字記一個音節'],
    ['abugida', '附標', '輔音帶元音記號'],
    ['consonant', '輔音', '只寫輔音'],
    ['phone', '音素', '一字記一個音'],
    ['feature', '特徵', '拆成發音部位'],
  ];

  function start() {
    const M = window.__map;
    demo(M);
    lab(M);
  }

  /* ---------- 同一個詞、同一串音變，不同文字的反應 ---------- */
  function demo() {
    const LAW = [
        [150, '([aeiou])p([aeiou])', '$1b$2', 'p 夾在元音之間變濁'],
        [330, 't(i)', 's$1', 't 在 i 前面變成 s'],
        [520, 'b([aeiou])', 'w$1', 'b 變弱成 w'],
        [700, 'i$', 'e', '詞尾 i 變成 e'],
        [900, '([aeiou].*[^aeiou])[aeiou]$', '$1', '詞尾元音掉了'],
        [1080, 'k', 'h', 'k 變成 h'],
      ],
      A = 'kapati',
      at = (y) => Rules.speak(A, LAW.filter((l) => l[0] <= y).map((l) => [l[1], l[2], false])),
      ROW = [
        [0, 'word', '方字', '表意'],
        [3, 'consonant', '砂文', '只寫輔音'],
        [0, 'syllable', '方字借音', '音節'],
        [4, 'abugida', '雪頂文', '輔音加記號'],
        [2, 'phone', '鞍文', '音素'],
        [5, 'feature', '環字', '特徵'],
      ],
      B = $('#rud'),
      R = $('#rur'),
      F = $('#ruf');
    let fix = 0;
    B.append(...ROW.map(([, , n, u]) => el('div', {}, el('b', { text: n }), el('small', { text: u }), el('canvas', { 'aria-hidden': 'true' }), el('p', {}), el('s', { 'aria-hidden': 'true' }))));
    const draw = () => {
      const y = +R.value,
        now = at(y),
        old = at(fix),
        last = LAW.filter((l) => l[0] <= y).at(-1);
      $('#ruy').textContent = `過了 ${y} 年，大家都說 ${now}` + (last ? `。最近一次音變：${last[3]}` : '');
      ROW.forEach(([f, u], i) => {
        const d = B.children[i],
          c = d.querySelector('canvas'),
          g = Math.round(Rules.gap(u, [['水', Rules.segs(old)]], [['水', Rules.segs(now)]]) / 10),
          [x, w] = fit(c, 58),
          o = { c: ink() };
        if (u === 'word') Glyph.text(x, '水', w / 2, 29, 46, 5, o);
        else if (!f) {
          const s = window.__map.borrowed(old);
          Glyph.text(x, s, w / 2, 29, Math.min(40, w / s.length - 2), 5, o);
        } else if (Glyph.pack(f).dir === 'ttb') {
          const z = Glyph.size(old, f),
            k = Math.min(30, (w - 8) / z[1]);
          x.translate(w / 2, 29);
          x.rotate(-Math.PI / 2);
          Glyph.script(x, old, f, 0, 0, k, 5, o);
        } else {
          const z = Glyph.size(old, f);
          Glyph.script(x, old, f, w / 2, 29, Math.min(38, (w - 8) / z[0]), 5, o);
        }
        const seen = Rules.project(u, '水', Rules.segs(old)).join(u === 'syllable' ? '·' : '');
        d.querySelector('p').textContent = u === 'word' ? `寫「水」，唸 ${now}` : `寫 ${seen}，唸 ${now}`;
        d.querySelector('s').style.setProperty('--w', g + '%');
        d.dataset.g = g;
      });
      F.disabled = fix === y;
    };
    R.oninput = () => {
      if (+R.value < fix) fix = 0;
      draw();
    };
    F.onclick = () => {
      fix = +R.value;
      draw();
    };
    draw();
    new ResizeObserver(draw).observe(B);
    document.addEventListener('relics', draw);
  }

  /* ---------- 工坊 ---------- */
  const C = [...'ptkbdgmnŋslrhwy'],
    V = [...'aiueo'],
    KEYS = {
      word: [...'水山木火石土田日人城路雨草鳥金絲'],
      syllable: [...V, ...C.map((c) => c + 'a')],
      abugida: [...C, '0', '+i', '+u', '+e', '+o'],
      consonant: [...C, '0'],
      phone: [...C, ...V],
      feature: ['@p', '@t', '@s', '@k', '@h', '+b', '+n', '+l', '+w', ...V],
    },
    NAME = { '@p': '唇', '@t': '舌尖', '@s': '齒', '@k': '舌根', '@h': '喉', '+b': '濁', '+n': '鼻', '+l': '邊', '+w': '滑', 0: '無聲母', '+i': 'i 記號', '+u': 'u 記號', '+e': 'e 記號', '+o': 'o 記號' },
    MARKS = ['+b', '+n', '+l', '+w', '+i', '+u', '+e', '+o'],
    READ = { 土: 'tʰu', 草: 'tsʰaw', 鳥: 'tew', 金: 'kim', 絲: 'si' },
    PLACE = [['方字的地方', 0], ['藤書的地方', 1], ['鞍文的地方', 2], ['砂文的地方', 3], ['雪頂文的地方', 4], ['環字的地方', 5]];
  function rng(s) {
    return () => {
      s = (s * 1664525 + 1013904223) >>> 0;
      return s / 4294967296;
    };
  }
  // 幫忙起頭：同一套筆形隨機組合，彼此一定分得出來
  function invent(unit, seed) {
    const r = rng(seed * 7919 + UN.findIndex((u) => u[0] === unit) * 131),
      pick = (a) => a[Math.floor(r() * a.length)],
      G = [16, 50, 84],
      style = pick(['直', '彎', '折']),
      S = {},
      arc = (x, y, a, b, k) => {
        const o = [];
        for (let i = 0; i <= 14; i++) {
          const t = ((k + (b * i) / 14) * Math.PI) / 180;
          o.push(Math.round(x + a * Math.cos(t)), Math.round(y + a * Math.sin(t)));
        }
        return o;
      },
      one = (mark) => {
        if (mark) return [pick([[38, 4, 62, 4], [44, -4, 56, 10], arc(50, 4, 8, 360, 0), [40, 8, 50, -4, 60, 8], [40, 2, 46, 8, 54, 0, 60, 6], [50, -6, 50, 12]])];
        const n = 2 + Math.floor(r() * 2),
          o = [];
        for (let i = 0; i < n; i++) {
          const k = r();
          if (style === '彎' ? k < 0.65 : k < 0.2) o.push(arc(pick([34, 50, 66]), pick([34, 50, 66]), pick([16, 24, 32]), pick([180, 230, 360]), pick([0, 90, 180, 270])));
          else {
            const p = [pick(G), pick(G)];
            for (let j = 0; j < (style === '折' ? 2 : 1) + (r() < 0.3 ? 1 : 0); j++) {
              let q;
              do q = [pick(G), pick(G)];
              while (q[0] === p.at(-2) && q[1] === p.at(-1));
              p.push(...q);
            }
            o.push(p);
          }
        }
        return o;
      };
    for (const k of KEYS[unit]) {
      const m = MARKS.includes(k),
        near = Object.keys(S).filter((j) => MARKS.includes(j) === m);
      let g,
        t = 0;
      do g = one(m);
      while (++t < 80 && near.some((j) => Rules.apart(S[j], g) < (m ? 3 : 14)));
      S[k] = g;
    }
    return S;
  }

  function lab(M) {
    const KEY = 'script-pack-draft',
      L = { unit: 'phone', signs: {}, name: '我的文字', author: '我', license: 'CC-BY-4.0', dir: 'ltr', seed: 1, src: null, on: -1 };
    try {
      const d = JSON.parse(localStorage.getItem(KEY) || 'null');
      if (d && UN.some((u) => u[0] === d.unit) && d.signs && typeof d.signs === 'object') Object.assign(L, d, { on: -1 });
    } catch {}
    if (!Object.keys(L.signs).length) L.signs = invent(L.unit, L.seed);
    let cur = KEYS[L.unit][0];
    const save = () => {
      try {
        localStorage.setItem(KEY, JSON.stringify({ unit: L.unit, signs: L.signs, name: L.name, author: L.author, license: L.license, dir: L.dir, seed: L.seed, src: L.src }));
      } catch {}
    };
    let prev = null;
    const bak = $('#lbh'),
      stash = () => {
        prev = JSON.stringify({ unit: L.unit, signs: L.signs, src: L.src, name: L.name, author: L.author, license: L.license, dir: L.dir });
        bak.hidden = false;
      },
      fields = () => {
        for (const [id, k] of [['#lbn', 'name'], ['#lba', 'author'], ['#lbl', 'license'], ['#lbd', 'dir']]) $(id).value = L[k];
      };
    bak.onclick = () => {
      if (!prev) return;
      off();
      Object.assign(L, JSON.parse(prev));
      prev = null;
      bak.hidden = true;
      cur = KEYS[L.unit].find((k) => L.signs[k]) || KEYS[L.unit][0];
      fields();
      all();
      say('剛才那一套拿回來了。');
    };
    const slug = () => (L.name.toLowerCase().replace(/[^a-z0-9_-]+/g, '') || 'script').padEnd(2, 'x').slice(0, 24);
    function pack() {
      // 讀進來的文字包：沒改過就原樣交還；改過就換成自己的編號，並記下改自哪一套
      const o = L.src;
      if (o && Rules.canon({ ...o, signs: L.signs, name: L.name, author: L.author, license: L.license, dir: L.dir }) === Rules.canon(o)) return o;
      const p = { format: Rules.FORMAT, id: 'mine.' + slug(), version: '1.0.0', name: L.name, author: L.author, license: L.license, origin: 'invented', unit: L.unit, dir: L.dir, signs: L.signs };
      if (L.unit === 'abugida') p.inherent = 'a';
      if (o) {
        for (const k of ['layout', 'inherent', 'born']) if (k in o) p[k] = o[k];
        p.note = `改自 ${o.id}@${o.version}，原作者 ${o.author}`;
      }
      if (L.unit === 'word') {
        const h = M.han(),
          cs = [...h.ch];
        p.reads = Object.fromEntries(Object.keys(L.signs).map((k) => [k, o?.reads?.[k] || READ[k] || (h.mc[cs.indexOf(k)] || '').replace(/[¹²³⁴?]/g, '')]).filter((v) => v[1]));
      }
      return p;
    }
    // 單位
    $('#lbu').append(
      ...UN.map(([k, a, b]) =>
        el('button', {
          'data-u': k,
          onclick: () => {
            if (k === L.unit) return;
            stash();
            L.unit = k;
            L.src = null;
            L.signs = invent(k, L.seed);
            cur = KEYS[k][0];
            off();
            all();
          },
        }, el('b', { text: a }), el('small', { text: b })),
      ),
    );
    const tiles = $('#lbg');
    const mini = (c, st, s = 50) => {
      const q = Math.min(2, devicePixelRatio || 1);
      c.width = c.height = s * q;
      const x = c.getContext('2d');
      x.scale((s * q) / 124, (s * q) / 124);
      x.translate(12, 14);
      x.strokeStyle = ink();
      x.lineWidth = 9;
      x.lineCap = x.lineJoin = 'round';
      for (const p of st || []) {
        trace(x, p);
      }
    };
    function grid() {
      tiles.replaceChildren(
        ...KEYS[L.unit].map((k) => {
          const c = el('canvas', { 'aria-hidden': 'true' }),
            b = el('button', {
              'aria-pressed': k === cur,
              'aria-label': (NAME[k] || k) + (L.signs[k] ? '' : '，還沒畫'),
              onclick: () => {
                cur = k;
                grid();
                pad();
              },
            }, c, el('span', { text: NAME[k] || k }));
          if (!L.signs[k]) b.classList.add('no');
          mini(c, L.signs[k]);
          return b;
        }),
      );
    }
    // 手寫板
    const pc = $('#lbp');
    let live = null;
    const mark = () => MARKS.includes(cur) || cur[0] === '+';
    function pad() {
      const s = pc.clientWidth || 280,
        q = Math.min(2, devicePixelRatio || 1);
      pc.width = pc.height = s * q;
      const x = pc.getContext('2d');
      x.scale((s * q) / 124, (s * q) / 124);
      x.translate(12, 12);
      x.strokeStyle = ink();
      x.globalAlpha = 0.22;
      x.lineWidth = 0.6;
      x.strokeRect(0, 0, 100, 100);
      x.beginPath();
      x.moveTo(50, 0);
      x.lineTo(50, 100);
      x.moveTo(0, 50);
      x.lineTo(100, 50);
      x.stroke();
      if (mark()) {
        // 記號畫在別的符號上，先襯一個淡的
        const k = KEYS[L.unit].find((j) => !MARKS.includes(j) && L.signs[j]);
        x.globalAlpha = 0.16;
        x.lineWidth = 6;
        for (const p of (k && L.signs[k]) || []) {
          trace(x, p);
        }
      }
      x.globalAlpha = 1;
      x.lineWidth = 6;
      x.lineCap = x.lineJoin = 'round';
      for (const p of [...(L.signs[cur] || []), ...(live ? [live] : [])]) {
        trace(x, p);
      }
      $('#lbc').textContent = '正在畫：' + (NAME[cur] || cur) + (mark() ? '（記號，會加在別的符號上）' : '');
    }
    const pos = (e) => {
      const b = pc.getBoundingClientRect(),
        k = 124 / b.width,
        cl = (v) => Math.max(-10, Math.min(110, Math.round(v)));
      return [cl((e.clientX - b.left) * k - 12), cl((e.clientY - b.top) * k - 12)];
    };
    pc.onpointerdown = (e) => {
      if ((L.signs[cur] || []).length >= 24) return say('一個符號最多 24 筆。');
      pc.setPointerCapture(e.pointerId);
      live = pos(e);
      e.preventDefault();
    };
    pc.onpointermove = (e) => {
      if (!live) return;
      const p = pos(e);
      if (Math.abs(p[0] - live.at(-2)) + Math.abs(p[1] - live.at(-1)) > 2 && live.length < 2000) live.push(...p);
      pad();
    };
    pc.onpointerup = pc.onpointercancel = () => {
      if (!live) return;
      let p = live.length < 4 ? [...live, live[0] + 6, live[1] + 6] : live;
      for (let e = 2; e < 9 && (e === 2 || p.length > 160); e++) p = Rules.thin(p, e);
      live = null;
      (L.signs[cur] ??= []).push(p.slice(0, 200));
      dirty();
    };
    const dirty = () => {
      save();
      grid();
      pad();
      show();
      if (L.on >= 0) apply(L.on, false);
    };
    $('#lbz').onclick = () => {
      const s = L.signs[cur];
      if (!s) return;
      s.pop();
      if (!s.length) delete L.signs[cur];
      dirty();
    };
    $('#lbx').onclick = () => {
      delete L.signs[cur];
      dirty();
    };
    $('#lbr').onclick = () => {
      stash();
      L.seed++;
      L.src = null;
      L.signs = invent(L.unit, L.seed);
      dirty();
    };
    $('#lbe').onclick = () => {
      stash();
      L.src = null;
      L.signs = {};
      dirty();
    };
    for (const [id, k] of [['#lbn', 'name'], ['#lba', 'author'], ['#lbl', 'license'], ['#lbd', 'dir']]) {
      $(id).value = L[k];
      $(id).oninput = (e) => {
        L[k] = e.target.value;
        save();
        show();
        if (k === 'dir' && L.on >= 0) apply(L.on, false);
      };
    }
    // 預覽：同一個地名，六種工具
    const pv = $('#lbv');
    function show() {
      const p = pack(),
        [e, w] = Rules.validate(p),
        n = KEYS[L.unit].filter((k) => !L.signs[k]),
        U = { word: 0, syllable: 1 }[L.unit];
      $('#lbs').replaceChildren(
        ...e.slice(0, 3).map((t) => el('li', { class: 'e', text: t })),
        ...(n.length ? [el('li', { text: `還有 ${n.length} 個沒畫，會照規則借最近的來用` })] : []),
        ...w.slice(0, 2).map((t) => el('li', { text: t })),
      );
      const ks = Object.keys(L.signs),
        cx = ks.length ? Math.round(ks.reduce((s, k) => s + Rules.complexity(L.signs[k]), 0) / ks.length) : 0,
        need = Rules.signsNeeded(L.unit, 15, 5),
        mo = Rules.learnMonths(need);
      $('#lbk').textContent = `要學約 ${need.toLocaleString()} 個符號，照設計值要 ${mo} 個月。平均複雜度 ${cx}，五套示範字母是 22 到 38。`;
      const [x, W] = fit(pv, 276),
        ok = !e.length;
      x.textAlign = 'center';
      if (!ok) return void ((x.fillStyle = ink()), (x.font = '16px "Noto Sans TC",sans-serif'), x.fillText('先把上面的問題修好，才看得到預覽', W / 2, 138));
      const keep = Glyph.pack(6);
      Glyph.mine({ ...p, born: null });
      const wd = U === 0 ? M.mean('雲丘', -1, 0) : 'kurima',
        z = Glyph.size(wd, 6),
        cw = W / 2;
      [1, 2, 4, 5, 7, 9].forEach((s, i) => {
        const X = cw * ((i % 2) + 0.5),
          Y = 36 + 92 * Math.floor(i / 2);
        x.fillStyle = ink();
        x.globalAlpha = 0.75;
        x.font = '13px "Noto Sans TC",sans-serif';
        x.fillText(['刀刻', '銅鑄', '扁筆', '正寫', '鉛字', '光字'][i], X, Y + 44);
        x.globalAlpha = 1;
        Glyph.script(x, wd, 6, X, Y, Math.min(46, (cw - 14) / z[0], 66 / z[1]), s, { c: ink() });
      });
      Glyph.mine(keep || null);
      $('#lbw').textContent = U === 0 ? '寫的是「雲丘」。沒有這兩個字的符號，所以用意符加上讀音相近的字造出來。' : '寫的是 kurima。';
    }
    // 放上地圖
    const sel = $('#lbo'),
      go = $('#lbm'),
      un = $('#lbq');
    sel.append(...PLACE.map(([t, v]) => el('option', { value: v, text: t })));
    sel.value = 1;
    function apply(on, move = true) {
      const p = pack(),
        [e] = Rules.validate(p);
      if (e.length) return say(e[0]);
      L.on = on;
      M.setMine(p, on);
      un.hidden = false;
      if (!move) return;
      const c = M.cu(),
        st = M.st;
      st.mode = 'year';
      let q = 60,
        b = -1;
      const S = () => M.cult().sc;
      M.hist2(q);
      S().forEach((v, i) => {
        if (v.fam === 6 && v.st && (b < 0 || (M.D.P[i].p || 0) > (M.D.P[b].p || 0))) b = i;
      });
      st.lens = 'word';
      st.word = null;
      st.read = false;
      st.img = null;
      M.chips();
      st.sel = null;
      M.sync();
      $('#card').hidden = true;
      if (b >= 0) {
        const s = M.hist().site[b];
        M.fly({ s: 4.8, u: s[0] / 32768, v: (s[1] / 32768) * 2 });
      }
      Shell.toMap();
      say(`「${L.name}」已經用在${PLACE[on][0]}。`);
    }
    function off() {
      if (L.on < 0) return;
      L.on = -1;
      M.setMine(null, -1);
      un.hidden = true;
    }
    go.onclick = () => apply(+sel.value);
    un.onclick = () => {
      off();
      say('已經換回原來的文字。');
    };
    // 匯出、匯入
    const io = $('#lbt'),
      say = (t) => ($('#lbi').textContent = t);
    $('#lby').onclick = async () => {
      io.value = JSON.stringify(pack());
      try {
        await navigator.clipboard.writeText(io.value);
        say('已經複製。貼給別人，對方讀進來就能用。');
      } catch {
        io.select();
        say('文字包在下面的框裡，請自己選取複製。');
      }
    };
    $('#lbj').onclick = () => {
      let p;
      if (io.value.length > 400000) return say('檔案太大，上限 400 KB。');
      try {
        p = JSON.parse(io.value);
      } catch {
        return say('讀不懂：這不是完整的文字包。');
      }
      const [e] = Rules.validate(p);
      if (e.length) return say('不能用：' + e.slice(0, 3).join('；'));
      off();
      stash();
      Object.assign(L, { unit: p.unit, signs: p.signs, name: p.name, author: p.author, license: p.license, dir: p.dir || 'ltr', src: JSON.parse(JSON.stringify(p)) });
      for (const k of Object.keys(p.signs)) if (!KEYS[p.unit].includes(k) && KEYS[p.unit].length < 120) KEYS[p.unit].push(k);
      cur = KEYS[p.unit].find((k) => L.signs[k]) || KEYS[p.unit][0];
      fields();
      all();
      say(`讀進「${p.name}」，作者 ${p.author}。`);
    };
    function all() {
      document.querySelectorAll('#lbu button').forEach((b) => b.setAttribute('aria-pressed', b.dataset.u === L.unit));
      save();
      grid();
      pad();
      show();
    }
    all();
    new ResizeObserver(() => {
      pad();
      show();
    }).observe($('#lab'));
    window.__lab = { L, pack, invent, KEYS, apply, off, all };
  }
  const t = setInterval(() => {
    if (window.__map?.han?.() && document.querySelector('#load').hidden) {
      clearInterval(t);
      start();
    }
  }, 120);
})();
