/* 操作介面：把地圖變成一個可以點來點去的遊戲畫面。
   視窗能拖、能拉大、能收起來；每個名字都點得進去；原本的長文章拆成一頁一頁，住在「百科」和各自的視窗裡。
   這個檔只管怎麼看，不改任何規則和歷史（v0.11 的 E037、E301）。 */
window.Shell = (() => {
  const $ = (q, e = document) => e.querySelector(q),
    $$ = (q, e = document) => [...e.querySelectorAll(q)],
    el = (t, c, x) => {
      const e = document.createElement(t);
      if (c) e.className = c;
      if (x !== undefined) e.textContent = x;
      return e;
    },
    btn = (t, f, c = '') => {
      const b = el('button', c, t);
      b.type = 'button';
      b.onclick = f;
      return b;
    },
    svg = (d) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`,
    P2 = Math.min(2, devicePixelRatio || 1),
    ERA = { stone: '早期農村', iron: '古代', song: '近古', clean: '消毒之後', now: '現代' },
    FORM = { band: '遊群', tribe: '部落', nomad: '游牧聯盟', city: '城邦', kingdom: '王國', dynasty: '王朝', nation: '工業國家' };
  let A = null,
    app = null,
    zi = 20;

  /* ================= 視窗 ================= */
  const W = new Map(),
    POS = (() => {
      try {
        return JSON.parse(localStorage.getItem('dee.win.v1')) || {};
      } catch (e) {
        return {};
      }
    })(),
    keepPos = () => {
      try {
        localStorage.setItem('dee.win.v1', JSON.stringify(POS));
      } catch (e) {}
    },
    BOT = 200; // 下面留給人像、時間軸和地圖模式
  /** 下面被時間軸和它上面的按鈕占掉多高 */
  const low = () => innerHeight < 621 ? 12 : Math.max(BOT, innerHeight - $('#mid').getBoundingClientRect().top + 8);
  const shown = () => [...W.values()].filter((w) => !w.e.hidden);
  function raise(w) {
    if (w.e.style.zIndex != zi) w.e.style.zIndex = zi += 2;
    shown().forEach((x) => x.e.classList.toggle('top', x === w));
  }
  /** 找一個不擋住別人的位置：左邊的排左邊，右邊的靠主選單 */
  function place(w) {
    const vw = innerWidth,
      vh = innerHeight,
      o = w.o,
      p = POS[w.id],
      W_ = Math.min(p?.w || o.w, vw - 24),
      top = 68,
      H_ = Math.min(p?.h || o.h || 9e3, vh - top - (o.side === 'mid' ? 24 : o.side === 'right' ? BOT : low()));
    let x, y;
    if (p && p.x < vw - 80 && p.y < vh - 60) [x, y] = [p.x, p.y];
    else if (o.side === 'right') [x, y] = [vw - 76 - W_, top];
    else if (o.side === 'mid') [x, y] = [(vw - W_) / 2 - 20, Math.max(top, (vh - BOT - H_) / 2)];
    else {
      const L = shown().filter((v) => v !== w && v.o.side === 'left'),
        r = Math.max(12, ...L.map((v) => v.e.offsetLeft + v.e.offsetWidth + 10));
      [x, y] = r + W_ < vw - 70 ? [r, top] : [12 + L.length * 30, top + L.length * 30];
    }
    Object.assign(w.e.style, { left: Math.round(x) + 'px', top: Math.round(y) + 'px', width: W_ + 'px', height: o.fit && !p?.h ? 'auto' : H_ + 'px', maxHeight: vh - y - 8 + 'px' });
  }
  function drag(h, start, move, end) {
    h.addEventListener('pointerdown', (e) => {
      if (e.button || e.target.closest('button,input,select')) return;
      h.setPointerCapture(e.pointerId);
      const s = start(),
        x = e.clientX,
        y = e.clientY,
        m = (v) => move(s, v.clientX - x, v.clientY - y),
        u = () => {
          h.removeEventListener('pointermove', m);
          h.removeEventListener('pointerup', u);
          h.removeEventListener('pointercancel', u);
          end?.();
        };
      h.addEventListener('pointermove', m);
      h.addEventListener('pointerup', u);
      h.addEventListener('pointercancel', u);
    });
  }
  /** 開一個視窗。同一個 id 只有一個；已經開著就拿到最前面 */
  function win(id, o = {}) {
    let w = W.get(id);
    if (!w) {
      const e = el('section', 'win pl');
      e.id = 'w-' + id;
      e.hidden = true;
      e.setAttribute('role', 'dialog');
      e.innerHTML = '<header class="wt"><h2></h2></header><div class="wb" tabindex="-1"></div><i class="wz" aria-hidden="true"></i>';
      const t = $('.wt', e);
      w = { id, e, o, b: $('.wb', e), t: $('h2', e), hist: [] };
      const back = btn('‹', () => w.back?.());
      back.hidden = true;
      back.setAttribute('aria-label', '上一個');
      w.bk = back;
      t.prepend(back);
      const m = btn('–', () => fold(id)),
        x = btn('×', () => close(id));
      m.setAttribute('aria-label', '收起來');
      x.setAttribute('aria-label', '關閉');
      t.append(m, x);
      e.addEventListener('pointerdown', () => raise(w), true);
      const save = () => {
        POS[id] = { x: e.offsetLeft, y: e.offsetTop, ...(w.sized || POS[id]?.w ? { w: e.offsetWidth, h: e.offsetHeight } : {}) };
        keepPos();
      };
      drag(
        t,
        () => [e.offsetLeft, e.offsetTop],
        (s, dx, dy) => {
          e.style.left = Math.max(60 - e.offsetWidth, Math.min(innerWidth - 60, s[0] + dx)) + 'px';
          e.style.top = Math.max(0, Math.min(innerHeight - 44, s[1] + dy)) + 'px';
          e.style.maxHeight = 'calc(100vh - 20px)';
        },
        save,
      );
      drag(
        $('.wz', e),
        () => [e.offsetWidth, e.offsetHeight],
        (s, dx, dy) => {
          w.sized = 1;
          e.style.width = Math.max(300, s[0] + dx) + 'px';
          e.style.height = Math.max(160, s[1] + dy) + 'px';
          e.style.maxHeight = 'none';
        },
        () => (save(), w.o.size?.()),
      );
      W.set(id, w);
      app.append(e);
    }
    w.o = { side: 'left', w: 460, ...w.o, ...o };
    if (o.title !== undefined) title(w, o.title);
    if (w.e.hidden) {
      w.e.hidden = false;
      untray(id);
      place(w);
      raise(w);
    } else if (o.front) raise(w);
    return w;
  }
  const title = (w, t) => {
    if (w.t.textContent !== t) w.t.textContent = t;
    w.e.setAttribute('aria-label', t);
  };
  function close(id) {
    const w = W.get(id);
    if (!w || w.e.hidden) return;
    w.e.hidden = true;
    w.hist.length = 0;
    w.o.off?.();
    rail();
    shown()
      .sort((a, b) => b.e.style.zIndex - a.e.style.zIndex)
      .slice(0, 1)
      .forEach((x) => x.e.classList.add('top'));
  }
  /** 收成上面的一張小牌，點了再開 */
  function fold(id) {
    const w = W.get(id);
    if (!w || w.e.hidden) return;
    w.e.hidden = true;
    const b = btn(w.t.textContent, () => {
      b.remove();
      w.e.hidden = false;
      raise(w);
      w.o.size?.();
      rail();
    });
    b.dataset.w = id;
    b.title = '再打開';
    $('#tray').append(b);
    rail();
  }
  const untray = (id) => $(`#tray [data-w="${id}"]`)?.remove(),
    isOn = (id) => !!W.get(id) && !W.get(id).e.hidden;
  /** 文章裡按了「在地圖上看」：書先收起來，讓出地圖 */
  function toMap() {
    shown()
      .filter((w) => w.o.side !== 'left')
      .forEach((w) => fold(w.id));
  }
  /** 原本自己會開關的板子（來歷、科技樹、人物），住進視窗：它說要開就開、說要關就關 */
  function adopt(q, id, o) {
    const x = $(q),
      w = win(id, { ...o, title: o.title || '' });
    w.e.hidden = true;
    w.b.append(x);
    if (o.nop) w.b.classList.add('nop');
    w.o.off = () => {
      if (!x.hidden) o.shut ? o.shut() : (x.hidden = true);
    };
    const see = () => {
      const h = x.querySelector('.hd h2, .thd h2');
      if (o.named && h) title(w, h.textContent);
      if (x.hidden) close(id);
      else {
        win(id);
        rail();
      }
    };
    new MutationObserver(see).observe(x, { attributes: true, attributeFilter: ['hidden'], childList: true });
    return w;
  }

  /* ================= 小零件 ================= */
  const shot = (p, s, h = s) => {
      const c = el('canvas');
      c.width = s * P2;
      c.height = h * P2;
      People.draw(c.getContext('2d'), p, s * P2);
      return c;
    },
    round = (p, s) => {
      const c = el('canvas'),
        x = c.getContext('2d');
      c.width = c.height = s * P2;
      x.beginPath();
      x.arc((s * P2) / 2, (s * P2) / 2, (s * P2) / 2, 0, 7);
      x.clip();
      People.draw(x, p, s * P2);
      return c;
    },
    crest = (c, o, s = 28) => {
      const v = el('canvas');
      A.crest(v, c, o, s);
      return v;
    },
    kv = (rows) => {
      const d = el('dl', 'kv');
      for (const [a, b] of rows) {
        const t = el('dt', '', a);
        const g = GLO[a] || TERM[a];
        if (g) t.dataset.g = TERM[a] || a;
        const v = el('dd');
        b instanceof Node ? v.append(b) : (v.textContent = b);
        d.append(t, v);
      }
      return d;
    },
    ln = (t, f) => btn(t, f, 'ln'),
    h4 = (t, s) => {
      const e = el('h4', '', t);
      if (s) e.append(el('small', '', s));
      return e;
    },
    tabs = (list, on, f) => {
      const e = el('div', 'tabs');
      e.setAttribute('role', 'tablist');
      for (const [k, n, c] of list) {
        const b = btn(n, () => f(k), c || '');
        b.setAttribute('role', 'tab');
        b.setAttribute('aria-selected', k === on);
        e.append(b);
      }
      return e;
    },
    pills = (list, on, f) => {
      const e = el('div', 'pills');
      for (const [k, n, c] of list) {
        const b = btn(n, () => f(k), c || '');
        b.setAttribute('aria-pressed', k === on);
        e.append(b);
      }
      return e;
    },
    act = (list, ft) => {
      const e = el('div', ft ? 'act ft' : 'act');
      for (const [n, f, c, g] of list.filter(Boolean)) {
        const b = btn(n, f, c || '');
        if (g) b.dataset.t = g;
        e.append(b);
      }
      return e;
    },
    folkBtn = (p, sub, f, me) => {
      const b = btn('', f, me ? 'me' : '');
      b.append(round(p, 62), el('b', '', p.name), el('span', '', sub));
      return b;
    },
    mix = (list, all) => {
      // [名稱, 數量, 顏色]
      const d = el('div'),
        m = el('div', 'mix'),
        k = el('div', 'mk');
      for (const [n, v, c] of list) {
        const i = el('i');
        i.style.cssText = `flex:${v};background:${c}`;
        m.append(i);
        const s = el('span');
        s.innerHTML = `<i style="background:${c}"></i>`;
        s.append(`${n} ${v / all < 0.01 ? '不到 1' : Math.round((v * 100) / all)}%`);
        k.append(s);
      }
      d.append(m, k);
      return d;
    },
    count = (a) => {
      const m = new Map();
      for (const v of a) m.set(v, (m.get(v) || 0) + 1);
      return [...m].sort((x, y) => y[1] - x[1]);
    },
    fill = (w, ...x) => {
      const y = w.b.scrollTop;
      w.b.replaceChildren(...x.filter(Boolean));
      w.b.scrollTop = y;
    },
    /** 分頁列放在標題下面，不跟著內容捲 */
    head = (w, t) => {
      $(':scope>.tabs', w.e)?.remove();
      if (t) w.b.before(t);
    };
  const kit = { el, btn, kv, ln, h4, tabs, pills, act, fill, head };
  let wait = 0,
    last = 0;
  const late = (f) => {
    // 播放時間的時候不用每一格都重排
    const n = performance.now(),
      gap = A.st.play ? 420 : 0;
    clearTimeout(wait);
    wait = setTimeout(
      () => {
        last = performance.now();
        f();
      },
      Math.max(0, gap - (n - last)),
    );
  };

  /* ================= 縣 ================= */
  const C = { c: -1, tab: 'sum', sub: {} },
    CT = [
      ['sum', '概況'],
      ['live', '過日子', 'gd'],
      ['tech', '科技'],
      ['road', '道路'],
      ['clim', '氣候'],
      ['fate', '生死'],
      ['trade', '買賣'],
      ['haz', '天災'],
      ['say', '口語'],
      ['word', '文字'],
      ['cul', '文化'],
      ['pic', '圖像'],
      ['name', '地名'],
    ],
    LENS_OF = { sum: 'realm', road: 'road', clim: 'clim', fate: 'people', tech: 'tech', trade: 'trade', haz: 'alarm', say: 'word', word: 'word', cul: 'word', pic: 'word', name: 'word' };
  /** 地圖上選了東西（由 app.js 的 card() 呼叫） */
  function pick(sel) {
    if (!A) return;
    if (sel?.k === 'p') {
      if (window.Army?.take(sel.id - 1)) {
        // 正在替軍隊選地方：地圖上選的不換
        A.st.sel = C.c >= 0 ? { k: 'p', id: C.c + 1 } : null;
        A.paint();
        return;
      }
      if (window.Roadway?.S.pick && C.c >= 0 && sel.id - 1 !== C.c) {
        // 正在選目的地：選到的是終點，視窗還是原來那一縣
        const d = sel.id - 1;
        A.st.sel = { k: 'p', id: C.c + 1 };
        A.paint();
        return Roadway.take(d);
      }
      if (C.c !== sel.id - 1) C.sub = {};
      C.c = sel.id - 1;
      late(county);
    } else if (C.c >= 0) {
      C.c = -1;
      clearTimeout(wait);
      close('county');
    }
  }
  /** 進到這一縣的 3D 地形 */
  function into3(c, lot = -1) {
    if (!A.known(c)) return A.toast('消息還沒傳到，進不去。');
    untip();
    Live.go('tile', { c, lot, y: C.c === c && C.y?.[0] === A.q() ? C.y[1] : A.year() });
  }
  // 滾輪放大到底，再往前滾就進 3D；先說一聲，免得滾過頭
  let d3 = 0,
    d3c = -1;
  function deeper(c, lot = -1) {
    const n = performance.now();
    if (d3c !== c || n - d3 > 4000) {
      d3 = n;
      d3c = c;
      A.toast(`再往前滾，就進到${A.cn(c)}的 3D 地形。`, '現在就進去', () => into3(c, lot));
    } else if (n - d3 > 650) {
      d3 = 0;
      $('#toast').hidden = true;
      into3(c, lot);
    }
  }
  /** 直接翻到「過日子」。年份可以指定，不必剛好是快照的那一年 */
  function live(c, y) {
    C.tab = 'live';
    A.goP(c, 5);
    C.y = [A.q(), y];
  }
  const subs = () => {
    const S = A.snapS(),
      q = S.q,
      f = A.lo().fact.map((v, i) => ['e' + i, v.n]).filter((_, i) => A.told(C.c, i, q));
    return {
      trade: [
        ['s', '買賣'],
        ['m', '錢'],
        ['l', '聯盟'],
        ['b', '帳'],
      ],
      haz: [
        ['n', '遭過的災'],
        ['k', '歷來的朝代'],
        ['t', '買賣斷過'],
      ],
      say: [
        ['y', '說過的話'],
        ['a', '口音'],
        ...A.vs().poem.map((p, i) => ['p' + i, p.n]),
      ],
      word: [
        ['w', '寫法'],
        ['x', '換過的字'],
        ...['水', '山', '河', '城', '雨', '人', '田', '日', '火', '雲', '母', '路', '鐵', '紙', '火藥', '汽', '電', '網'].map((c, i) => ['w' + i, c, 'w']),
      ],
      cul: [['f', '信仰'], ['k', '文化'], ...f],
      pic: [['c', '文明'], ['v', '變得多快'], ...A.im().motifs.map((m, i) => ['m' + i, m.n])],
      name: [
        ['n', '地名'],
        ['o', '部落徽記'],
      ],
    };
  };
  /** 每一頁要看哪一種卡、接哪一份來歷 */
  function spec(tab, k) {
    const w = (img, m = img) => [{ lens: 'word', img, word: null, read: false }, m];
    if (tab === 'tech') return [{ lens: 'tech', tk: 'm', nd: null }, 't'];
    if (tab === 'trade') return k === 'b' ? w(-7) : [{ lens: 'trade', ec: k }, 'e' + k];
    if (tab === 'haz') return [{ lens: 'alarm', dz: k }, 'z' + k];
    if (tab === 'say') return k === 'y' ? w(-10) : k === 'a' ? w(-9, null) : w(-20 - +k.slice(1));
    if (tab === 'word') return k === 'x' ? w(-8) : [{ lens: 'word', img: null, word: k === 'w' ? null : +k.slice(1), read: false }, null];
    if (tab === 'cul') return k === 'f' ? w(-3, null) : k === 'k' ? w(-4) : w(20 + +k.slice(1));
    if (tab === 'pic') return k === 'c' ? w(-1, null) : k === 'v' ? w(-2, null) : w(+k.slice(1));
    return k === 'n' ? w(-5) : w(-6);
  }
  function county() {
    const c = C.c;
    if (c < 0) return;
    const S = A.snapS(),
      y = A.year(),
      kn = A.known(c),
      w = win('county', {
        side: 'left',
        w: 470,
        title: kn ? A.cn(c) : '未知縣',
        off: () => {
          C.c = -1;
          A.st.sel = null;
          A.paint();
        },
      }),
      o = S.own[c];
    w.b.classList.add('cty');
    if (!kn) {
      head(w, null);
      fill(w, el('p', '', A.rows(c, { lens: 'realm' }).rows[0][1] + '。'), act([['切到全知', () => A.setRole(0)]]));
      return;
    }
    const go = (t) => {
      C.tab = t;
      w.b.scrollTop = 0;
      county();
    };
    const tb = tabs(CT, C.tab, go);
    tb.classList.add('two');
    head(w, tb);
    const box = [];
    if (C.tab === 'sum') {
      const v = el('div', 'vs'),
        cv = el('canvas');
      const d = el('div');
      d.append(crest(c, o, 34), el('b', '', A.cn(c)), el('span', '', `${o ? A.pname(o) : A.tbi(c, S.q) >= 0 ? A.tbN(A.tbi(c, S.q)) : '沒有國家'}，P-${String(c + 1).padStart(3, '0')}`));
      v.append(cv, d);
      box.push(v);
      setTimeout(() => cv.isConnected && A.vista(cv, c));
      const seen = new Set(),
        R = [];
      for (const l of ['realm', 'people', 'land', 'tech'])
        for (const [a, b] of A.rows(c, { lens: l, tk: '', nd: null, ec: null }).rows) if (!seen.has(a) && a !== '歸屬') (seen.add(a), R.push([a, b]));
      const i = R.findIndex((r) => r[0] === '實際控制');
      if (o) {
        const b = ln(A.pname(o), () => realm(o));
        i >= 0 ? (R[i][1] = b) : R.splice(1, 0, ['實際控制', b]);
      }
      R.push(...A.fortRows(c, y));
      box.push(kv(R));
      box.push(h4('這裡的人', '點開看'));
      const f = el('div', 'folk');
      for (let r = 1; r < 5; r++) {
        const p = A.personAt(c, r, y);
        f.append(folkBtn(p, `${p.title}，${p.age} 歲`, () => person({ c, r, y }), A.st.role === r && A.st.at === p.c));
      }
      box.push(f);
      box.push(
        act([
          ['在這裡過日子', () => go('live'), 'hot', '從出生活到老，或走進這塊地'],
          c !== A.st.at || !A.st.role ? ['換人看', () => A.setRole(A.st.role || 2, c), '', '用這裡的人的眼睛看。只看得到消息傳得到的地方'] : null,
          ['進到 3D 地形', () => into3(c), 'on', '照這裡真實的高低堆出來的立體地形，還能走進去'],
          [PIN.has('p' + c) ? '不盯了' : '盯著', () => (pin('p' + c), county()), '', '放到右邊的清單，隨時點得到'],
        ], 1),
      );
    } else if (C.tab === 'live') {
      const b = el('div');
      b.id = 'life';
      box.push(b);
      setTimeout(() => b.isConnected && Live.panel(b, c, C.y?.[0] === S.q ? C.y[1] : y));
    } else if (C.tab === 'clim') {
      const r = el('div', 'road');
      r.append(...Clim.tab(c, y, { ...kit, redo: county }));
      box.push(r);
    } else if (C.tab === 'road') {
      const r = el('div', 'road');
      r.append(...Roadway.tab(c, y, { kv, h4, btn, pills, act, ln, redo: county }));
      box.push(r);
    } else if (C.tab === 'fate') {
      const r = el('div', 'fate');
      r.append(...Fate.tab(c, y, { kv, h4, btn, pills, act, ln, redo: county }));
      box.push(r);
    } else {
      const L = subs()[C.tab];
      let k = C.sub[C.tab];
      if (L && !L.some((v) => v[0] === k)) k = L[0][0];
      if (L)
        box.push(
          pills(L, k, (v) => {
            C.sub[C.tab] = v;
            w.b.scrollTop = 0;
            county();
          }),
        );
      const [st, m] = spec(C.tab, k),
        a = el('div', 'cardlet'),
        t = el('div', 'trc');
      box.push(a);
      if (C.tab === 'tech') box.push(act([['打開這裡的科技樹', () => A.treeOpen(c), 'on']]));
      box.push(
        act([
          [
            '在地圖上看這一種',
            () => {
              Object.assign(A.st, st, { mode: 'year' });
              A.chips();
              A.sync();
            },
            '',
            '把地圖換成這個顏色',
          ],
        ]),
        m === null ? null : t,
      );
      setTimeout(() => {
        if (!a.isConnected) return;
        try {
          A.cardlet(a, c, st);
        } catch (e) {
          a.textContent = '這時候還沒有這一項。';
        }
        if (m !== null)
          try {
            A.traceIn(t, c, m, st);
          } catch (e) {
            t.replaceChildren(el('p', '', '這時候還沒有來歷可以看。'));
          }
      });
    }
    fill(w, ...box);
  }

  /* ================= 國 ================= */
  const R = { o: 0, tab: 'sum', sort: 'pop' };
  function realm(o, back) {
    if (typeof back === 'string') ((R.tab = back), (back = 0)); // 直接翻到某一頁
    if (!back && R.o && R.o !== o && isOn('realm')) W.get('realm').hist.push(R.o);
    R.o = o;
    const w = win('realm', { side: 'left', w: 480, front: 1, off: () => (R.o = 0) });
    w.back = () => w.hist.length && realm(w.hist.pop(), 1);
    drawRealm();
    rail();
  }
  function drawRealm() {
    const o = R.o,
      w = W.get('realm');
    if (!w || w.e.hidden) return;
    w.bk.hidden = !w.hist.length;
    const S = A.snapS(),
      y = S.y,
      cs = [];
    S.own.forEach((v, i) => v === o && cs.push(i));
    if (!o || !cs.length) {
      title(w, o ? A.pname(o) : '這裡沒有國家');
      head(w, null);
      const T = A.tribes(S).L.slice(0, 40);
      fill(
        w,
        el('p', '', o ? `${A.yname(y)}，這一國不在地圖上。拉動下面的時間軸，回到有它的時候。` : `${A.yname(y)}，這裡還沒有國家。人照部落過日子。`),
        T.length ? h4('這時候的部落', `${A.tribes(S).L.length} 個`) : null,
        T.length
          ? table(
              [
                ['n', '部落'],
                ['v', '縣', 1],
              ],
              T.map(([t, l]) => ({ n: A.tbN(t), v: l.length, go: () => A.goP(l[0], 4.4) })),
              'v',
            )
          : null,
      );
      return;
    }
    const cap = A.hist().pol[o].cap - 1,
      seat = S.own[cap] === o ? cap : cs[0],
      pop = cs.reduce((a, i) => a + A.folks(i, y), 0),
      kn = !A.st.role || A.known(seat),
      p = A.personAt(seat, 1, y),
      Z = Live.J ? Live.seat(seat, Math.min(y, 2990)) : null,
      dy = A.dz() ? A.dynZ(o, y) : null,
      mood = A.dz() ? A.moodZ(o, S.q) : null;
    title(w, A.pname(o));
    const go = (t) => {
      R.tab = t;
      w.b.scrollTop = 0;
      drawRealm();
    };
    head(
      w,
      tabs(
        [
          ['sum', '概況'],
          ['land', '領地'],
          ['line', '歷代主君'],
          ['heir', '交接'],
          ['dyn', '朝代'],
          ['work', '工程'],
          ['near', '鄰國'],
        ],
        R.tab,
        go,
      ),
    );
    const box = [];
    if (!kn) box.push(el('p', '', '消息還沒傳到，只知道有這一國。'));
    else if (R.tab === 'sum') {
      const r = el('div', 'rul'),
        a = btn('', () => person({ c: seat, r: 1, y }));
      a.append(shot(p, 86, 103));
      const d = btn('', () => person({ c: seat, r: 1, y }));
      d.append(el('b', '', p.name), el('span', '', `${p.title}，${p.age} 歲，在位第 ${Math.max(1, y - p.since + 1)} 年`), el('span', '', p.traits.join('、')));
      r.append(a, d);
      box.push(r, el('h4', '', '這一國'));
      const food = cs.map((i) => S.f[i]).filter((v) => v !== null),
        cu = A.cult(S);
      box.push(
        kv([
          ['社會', Z ? `${FORM[Z.form]}，「${ERA[Z.era]}」的日子` : ''],
          ['都城', ln(A.cn(seat), () => A.goP(seat))],
          ['縣', `${cs.length} 個`],
          ['人口', A.big(pop) + '人'],
          ['存糧', food.length ? `平均 ${Math.round(food.reduce((a, b) => a + b, 0) / food.length)} 日` : '未知'],
          ...(mood ? [['民心', mood[0] > 700 ? '很安穩' : mood[0] > 550 ? '安穩' : mood[0] > 400 ? '普通' : mood[0] > 250 ? '不太安穩' : '散了，隨時會亂']] : []),
          ...(dy ? [['朝代', `${A.dyn(dy)}，${A.yname(dy[2])}起`]] : []),
        ].filter((r) => r[1])),
      );
      box.push(h4('面貌'), mix(count(cs.map((i) => S.k[i])).map(([k, n]) => [A.lookOf(k)[0], n, A.lookOf(k)[1]]), cs.length));
      const la = count(cs.map((i) => cu.l[i]));
      box.push(h4('說的話'), mix(la.slice(0, 5).map(([k, n], i) => [A.lname(k), n, ['#3f7f86', '#c9973a', '#8a5a7a', '#6d8a4a', '#9a8f78'][i]]), cs.length));
      box.push(
        act([
          ['坐上這個位子', () => Live.go('polity', { c: seat, y }), 'hot', '管這一國：位子怎麼分、怎麼裁，每年的災照地圖來'],
          ['用主君的眼睛看', () => A.setRole(1, seat)],
          ['出兵', () => Army.open({ a: seat }), '', '從都城出兵打別的地方，看隊伍怎麼走、糧怎麼來'],
          [PIN.has('r' + o) ? '不盯了' : '盯著', () => (pin('r' + o), drawRealm())],
        ], 1),
      );
    } else if (R.tab === 'land')
      box.push(
        table(
          [
            ['n', '縣'],
            ['pop', '人口', 1, A.big],
            ['food', '存糧', 1, (v) => (v < 0 ? '未知' : v + ' 日')],
            ['look', '面貌'],
            ['say', '口語'],
          ],
          cs.map((i) => ({ n: A.cn(i), pop: Math.round(A.folks(i, y)), food: S.f[i] ?? -1, look: A.lookOf(S.k[i])[0], say: A.lname(A.cult(S).l[i]), go: () => A.goP(i) })),
          'pop',
        ),
      );
    else if (R.tab === 'line') {
      const f = el('div', 'folk');
      let q = p,
        n = 0;
      while (q && n++ < 24) {
        const z = q,
          at = Math.min(y, z.until - 1);
        f.append(folkBtn({ ...z, age: Math.max(z.heir ? 4 : 18, Math.round((z.since + Math.min(y, z.until)) / 2 - z.born)) }, `${sy(z.since)}${n === 1 ? ' 年起' : ` 到 ${sy(z.until)}`}${z.heir ? `，${z.heir.tag}` : ''}`, () => person({ c: seat, r: 1, y: Math.max(z.since, at) }), n === 1));
        const b = z.since - 1;
        if (b < -3990 || !own(seat, b)) break;
        q = A.personAt(seat, 1, b);
      }
      const cr = el('div', 'fate');
      cr.append(...Fate.crown(seat, y, { h4, redo: drawRealm }));
      box.push(el('p', '', '由新到舊。點開看那個人，和他那時候的世界。'), f, cr);
    } else if (R.tab === 'heir') {
      const r = el('div', 'fate heir');
      r.append(...Succ.tab(cap, y, { kv, h4, btn, pills, act, ln, seat, role: A.st.role, redo: drawRealm }));
      box.push(r);
    } else if (R.tab === 'dyn') {
      const t = el('div', 'trc');
      box.push(t);
      setTimeout(() => t.isConnected && A.traceIn(t, seat, 'zk', { lens: 'alarm', dz: 'k' }));
    } else if (R.tab === 'work') {
      const r = el('div', 'road');
      r.append(...Roadway.works(o, y, { kv, h4, btn, pills, act, ln }));
      box.push(r);
    } else {
      const m = new Map();
      for (const i of cs) for (const j of A.adj(i)) if (S.own[j] !== o) m.set(S.own[j], (m.get(S.own[j]) || 0) + 1);
      box.push(
        table(
          [
            ['n', '鄰居'],
            ['v', '接壤', 1, (v) => v + ' 處'],
            ['k', '縣', 1],
            ['pop', '人口', 1, A.big],
          ],
          [...m].map(([i, v]) => {
            const l = [];
            S.own.forEach((x, j) => x === i && l.push(j));
            return { n: i ? A.pname(i) : '沒有國家的地方', c: i ? A.color(i) : '#8c8468', v, k: l.length, pop: Math.round(l.reduce((a, j) => a + A.folks(j, y), 0)), go: () => (i ? realm(i) : A.goP(l[0], 4.2)) };
          }),
          'v',
        ),
      );
    }
    fill(w, ...box);
  }
  const sy = (y) => (y < 0 ? '前 ' + -y : String(y));
  /** 某縣某年歸哪一國 */
  const own = (c, y) => {
    const q = A.qOf(y),
      o = A.hist().own[c];
    let w = 0;
    for (let j = 0; j < o.length && o[j] <= q; j += 2) w = o[j + 1];
    return w;
  };

  /* ================= 人 ================= */
  let PT = null;
  function person(T, back) {
    const w0 = W.get('person');
    if (!back && PT && w0 && !w0.e.hidden) w0.hist.push(PT);
    PT = { ...T, y: Math.max(-3999, Math.min(2999, Math.round(T.y))) };
    const w = win('person', { side: 'left', w: 450, front: 1, off: () => (PT = null) });
    w.back = () => w.hist.length && person(w.hist.pop(), 1);
    w.bk.hidden = !w.hist.length;
    let b = $('.pp', w.b);
    if (!b) {
      b = el('section', 'pp');
      w.b.replaceChildren(b);
    }
    w.b.scrollTop = 0;
    A.who(b, PT);
    rail();
  }
  /** 人物面板畫好以後，補上家族和去處（由 app.js 的 who() 呼叫） */
  function who(e, r, p, T) {
    if (!A) return;
    const w = W.get(T ? 'person' : 'me');
    if (w) title(w, r ? p.name : '全知');
    e.classList.toggle('pp3', !!r);
    if (!r) return Live.stage(null);
    if (w && (T ? !w.e.hidden : !$('#pp').hidden)) {
      // 最上面是會動的 3D 本人；拍不出來就先看照片
      const s = el('div', 'st3'),
        d = el('div', 'cp');
      d.append(el('b', '', p.name), el('span', '', `${p.title}${p.life ? '' : '，' + A.cn(p.c)}，${p.age} 歲`));
      s.append(shot(p, 265, 318), d);
      e.prepend(s);
      if (!p.life) Live.stage(s, p, w);
    }
    if (p.life) return;
    const y = T ? T.y : A.year(),
      c = p.c,
      o = own(c, y),
      line = el('div', 'folk'),
      add = (q, rel) => q && line.append(folkBtn(q, rel, () => person({ c, r, y: Math.min(q.until - 1, Math.max(q.since, Math.round((q.since + q.until) / 2))) })));
    const L = [];
    let q = p;
    for (let i = 0; i < 3 && q.since - 1 > -3990; i++) {
      q = A.personAt(c, r, q.since - 1);
      if (q.c !== c || q.g === undefined) break;
      L.unshift([q, i ? (p.elect ? '再前任' : i === 1 ? '祖輩' : '曾祖輩') : p.elect ? '前任' : q.sex ? '母親' : '父親']);
    }
    L.forEach(([a, b]) => add(a, `${b}，${A.yname(a.since)}`));
    line.append(folkBtn(p, `本人，${A.yname(p.since)}`, () => {}, 1));
    if (!A.st.role && p.until < 2990) {
      const n = A.personAt(c, r, p.until + 1);
      if (n.c === c) add(n, `${p.elect ? '下一任' : n.sex ? '女兒' : '兒子'}，${A.yname(n.since)}`);
    }
    const f = $('.f', e),
      H = h4(p.elect ? '前後任' : '一代一代', '點開看');
    f.before(H, line);
    f.before(act([[`看${A.cn(c)}`, () => A.goP(c)], o ? [`看${A.pname(o, y)}`, () => realm(o)] : null]));
  }

  /* ================= 名冊：國、縣、人、大事 ================= */
  const N = { tab: 'realm', q: '', far: 'near' };
  /** 可以按欄位排序的表 */
  const SORT = {};
  function table(cols, rows, by, max = 160) {
    const key = cols.map((c) => c[0]).join(),
      t = el('table', 'tb'),
      S = (SORT[key] ??= { k: by, d: -1 }),
      draw = () => {
        const num = cols.find((c) => c[0] === S.k)?.[2];
        rows.sort((a, b) => (num ? a[S.k] - b[S.k] : String(a[S.k]).localeCompare(String(b[S.k]), 'zh-Hant')) * S.d);
        t.innerHTML = `<thead><tr>${cols.map(([k, n]) => `<th data-k="${k}"${S.k === k ? ` aria-sort="${S.d < 0 ? 'descending' : 'ascending'}"` : ''}>${n}${S.k === k ? (S.d < 0 ? ' ▾' : ' ▴') : ''}</th>`).join('')}</tr></thead>`;
        const b = el('tbody');
        for (const r of rows.slice(0, max)) {
          const tr = el('tr');
          cols.forEach(([k, , , f], i) => {
            const d = el('td');
            if (!i && r.c) {
              const s = el('i');
              s.style.background = r.c;
              d.append(s);
            }
            d.append(f ? f(r[k]) : r[k]);
            tr.append(d);
          });
          tr.tabIndex = 0;
          tr.onclick = r.go;
          tr.onkeydown = (e) => e.key === 'Enter' && r.go();
          b.append(tr);
        }
        t.append(b);
        t.querySelectorAll('th').forEach(
          (h) =>
            (h.onclick = () => {
              S.d = S.k === h.dataset.k ? -S.d : cols.find((c) => c[0] === h.dataset.k)[2] ? -1 : 1;
              S.k = h.dataset.k;
              draw();
            }),
        );
      };
    draw();
    return t;
  }
  /** 七千年的大事，由早到晚：[年, 說法, 種類, 去看] */
  let EVS = null;
  function events() {
    if (EVS) return EVS;
    const L = [],
      seen = new Set(),
      add = (y, t, k, go) => {
        const key = y + t;
        if (!seen.has(key)) (seen.add(key), L.push([y, t, k, go]));
      },
      at = (y) => () => {
        Object.assign(A.st, { mode: 'year', play: false });
        A.setP(A.qat(y));
        A.sync();
      };
    if (A.dz()) for (const e of A.zTop('n')) add(e.y, `${A.zK(e)}，死了 ${A.zN(e.d)}`, '天災', () => A.zGo(e));
    if (A.tn()) for (const w of A.tn().W) add(w[0], A.tkEvT(w), w[2] ? '失傳' : '科技', () => A.tkGo(w));
    for (const [y, t] of A.ev()) add(y, t, '歷史', at(y));
    const H = window.Succ?.big(() => ((EVS = null), (outK = '')));
    for (const h of H || []) add(h.y, h.t, '交接', () => (at(h.y)(), (window.Succ.S.part = 'now'), realm(h.r, 'heir')));
    return (EVS = L.sort((a, b) => a[0] - b[0]));
  }
  function finder(tab) {
    if (tab) N.tab = tab;
    const w = win('find', { side: 'right', w: 560, title: '名冊', front: 1 });
    head(
      w,
      tabs(
        [
          ['realm', '國家'],
          ['cty', '縣'],
          ['man', '人'],
          ['ev', '大事'],
        ],
        N.tab,
        (t) => ((N.q = ''), (N.tab = t), finder()),
      ),
    );
    const S = A.snapS(),
      y = S.y,
      bar = el('div', 'fnd'),
      i = el('input'),
      out = el('div');
    i.type = 'search';
    i.placeholder = { realm: '找國名', cty: '找縣名', man: '找人名、縣名', ev: '找大事' }[N.tab];
    i.value = N.q;
    bar.append(i);
    if (N.tab === 'ev') {
      const s = el('select');
      s.innerHTML = '<option value="near">這時候前後</option><option value="all">七千年全部</option>';
      s.value = N.far;
      s.onchange = () => ((N.far = s.value), draw());
      bar.append(s);
    }
    const draw = () => {
      const has = (t) => !N.q || t.includes(N.q);
      let t;
      if (N.tab === 'realm') {
        const m = new Map();
        S.own.forEach((o, c) => o && (m.get(o) || m.set(o, []).get(o)).push(c));
        t = table(
          [
            ['n', '國家'],
            ['k', '縣', 1],
            ['pop', '人口', 1, A.big],
            ['who', '主君'],
            ['look', '面貌'],
          ],
          [...m]
            .map(([o, l]) => {
              const s = A.hist().pol[o].cap - 1,
                p = A.personAt(S.own[s] === o ? s : l[0], 1, y);
              return { n: A.pname(o), c: A.color(o), k: l.length, pop: Math.round(l.reduce((a, c) => a + A.folks(c, y), 0)), who: p.name, look: A.lookOf(+count(l.map((c) => S.k[c]))[0][0])[0], go: () => (realm(o), A.goP(s, 4.3), C.c >= 0 && raise(W.get('realm'))) };
            })
            .filter((r) => has(r.n + r.who)),
          'pop',
        );
        if (!m.size) t = el('p', '', `${A.yname(y)}，還沒有國家。`);
      } else if (N.tab === 'cty')
        t = table(
          [
            ['n', '縣'],
            ['own', '歸屬'],
            ['pop', '人口', 1, A.big],
            ['look', '面貌'],
          ],
          S.own.length &&
            [...S.own.keys()]
              .filter((c) => A.known(c))
              .map((c) => ({ n: A.cn(c), own: S.own[c] ? A.pname(S.own[c]) : '沒有國家', pop: Math.round(A.folks(c, y)), look: A.lookOf(S.k[c])[0], go: () => A.goP(c) }))
              .filter((r) => has(r.n + r.own)),
          'pop',
        );
      else if (N.tab === 'man') {
        const L = [];
        for (let c = 0; c < S.own.length; c++) {
          if (!A.known(c)) continue;
          for (const r of N.q ? [1, 2, 3, 4] : [1, 2]) {
            const p = A.personAt(c, r, y);
            if (r === 1 && p.c !== c && !(S.own[c] && A.hist().pol[S.own[c]].cap - 1 === c)) continue;
            if (r === 1 && S.own[c] && A.hist().pol[S.own[c]].cap - 1 !== c) continue;
            const n = A.cn(c);
            if (has(p.name + n)) L.push({ n: p.name, t: p.title, a: p.age, at: n, go: () => person({ c, r, y }) });
          }
        }
        t = table(
          [
            ['n', '姓名'],
            ['t', '身分'],
            ['a', '歲', 1],
            ['at', '在哪裡'],
          ],
          L,
          't',
        );
      } else {
        const E = events().filter(([a, b, k]) => has(b + k) && (N.far === 'all' || Math.abs(a - y) <= (y < -500 ? 500 : y < 1500 ? 200 : 90)) && (!A.st.role || a <= y));
        t = table(
          [
            ['y', '年', 1, A.yname],
            ['k', '哪一種'],
            ['n', '發生了什麼'],
          ],
          E.map(([a, b, k, go]) => ({ y: a, k, n: b, go })),
          'y',
          400,
        );
      }
      out.replaceChildren(t);
    };
    i.oninput = () => ((N.q = i.value.trim()), draw());
    draw();
    fill(w, bar, out);
    if (N.q) i.focus();
    rail();
  }

  /* ================= 書 ================= */
  const BOOKS = {
      // 視窗：[標題, 書…]
      talk: ['語言和文字', ['mk', 'vo', 'tu', 'mvs', 'wr', 'ru', 'lab']],
      money: ['買賣、帳和聯盟', ['eco', 'ld']],
      haz: ['天災', ['haz']],
      tale: ['傳說、信仰和圖像', ['lf', 'im']],
      know: ['科技怎麼來、怎麼沒', ['tech']],
      desk: ['規則台', ['desk']],
      wiki: ['百科', ['hu', 'tm', 'mo', 'sc', 'len', 'bkroad', 'bkclim', 'bkarmy', 'bkfate', 'bkheir', 'bksize', 'kn', 'ui', 'bd', 'ea', 'src', 'real', 'v11', 'gap', 'ho']],
    },
    BN = {
      hu: '走進去，成為一個人', tm: '時間與科技的六條規則', mo: '過渡的四條規則', sc: '八層尺度', len: '十種地圖模式', bkroad: '道路和水路', bkclim: '冷暖和雨', bkarmy: '行軍和糧道', bkheir: '權力怎麼交接', bksize: '城其實很小', bkfate: '出生和死亡', kn: '四種不知道', ui: '介面跟著時代換', bd: '城池和縣卡', ea: '什麼是真的，什麼是示範', src: '各家取一個強項', real: '引擎的真實輸出', v11: '對照 v0.11', gap: '還沒做的事', ho: '交給 GPT 的包',
      mk: '字從部落的記號長出來', vo: '口音變了，詩還懂嗎', tu: '文字也會整套換掉', mvs: '征服和移民換掉口語', wr: '字照出土的寫', ru: '一套規則：符號記什麼', lab: '做一套自己的文字', eco: '從換東西到部落聯盟', ld: '字也從帳裡長出來', haz: '天災隔幾代就來一次', lf: '事實不變，講法會變', im: '圖慢慢變', tech: '突破和忘記', desk: '自己調規則',
    },
    /** 第一頁的名字：開頭那一段在做什麼 */
    FIRST = { hu: '先試這幾個', desk: '總覽', vo: '挑一首詩', lf: '挑一件事', im: '挑一張圖', wr: '九種寫法', ru: '總覽', sc: '八層', ui: '八種材質', real: '微型世界', v11: '逐條對照', len: '十種', kn: '四種', lab: '造字' },
    bookOf = (id) => Object.keys(BOOKS).find((k) => k === id || BOOKS[k][1].includes(id)),
    PG = {}; // 每本書翻到哪一頁
  /** 把一篇長文照小標題拆成一頁一頁。內容一個字都不動，只是分開顯示 */
  function cut(sec) {
    if (sec._pg) return sec._pg;
    const L = [],
      box = $('.in', sec);
    let n = 0;
    for (const x of [...box.children]) {
      if (x.tagName === 'H3') {
        n++;
        L[n] = x.textContent.replace(/　/g, ' ').trim();
      }
      x.dataset.pg = n;
    }
    const rest = [...box.children].filter((x) => x.dataset.pg === '0' && x.tagName !== 'H2');
    if (rest.length) L[0] = FIRST[sec.id] || '這在說什麼';
    else {
      // 開頭只有標題，併進第一頁
      box.children[0].dataset.pg = 1;
    }
    return (sec._pg = L);
  }
  /** 打開時先翻到能動手的那一頁 */
  const DEF = { haz: 1, desk: 2, tech: 1, eco: 1, ld: 1, mk: 1, tu: 1, mvs: 1 };
  function book(id, page) {
    const g = bookOf(id);
    if (!g) return;
    const [T, L] = BOOKS[g],
      b = L.includes(id) ? id : PG['@' + g] || L[0];
    PG['@' + g] = b;
    const w = win('book-' + g, { side: 'right', w: g === 'wiki' ? 1010 : 980, title: T, front: 1, size: () => dispatchEvent(new Event('resize')) });
    w.b.classList.add('nop');
    if (!w.nav) {
      const d = el('div', 'book');
      w.nav = el('nav');
      w.pg = el('div', 'page');
      d.append(w.nav, w.pg);
      w.b.replaceChildren(d);
    }
    const sec = document.getElementById(b),
      pg = cut(sec),
      k = page ?? PG[b] ?? DEF[b] ?? pg.findIndex((x) => x !== undefined);
    PG[b] = k;
    if (sec.parentNode !== w.pg) {
      for (const x of [...w.pg.children]) $('#shelf').append(x);
      w.pg.append(sec);
    }
    for (const x of $('.in', sec).children) x.classList.toggle('sh', +x.dataset.pg === k || ['dkbar', 'dkres', 'dknow'].includes(x.id));
    w.pg.scrollTop = 0;
    const nav = [];
    for (const i of L) {
      const e = btn(BN[i], () => book(i), 'bk1');
      e.setAttribute('aria-current', i === b);
      if (L.length > 1) nav.push(e);
      if (i === b && pg.filter((x) => x !== undefined).length > 1)
        pg.forEach((t, j) => {
          if (t === undefined) return;
          const q = btn(t, () => book(b, j), 'pg');
          q.setAttribute('aria-current', j === k);
          nav.push(q);
        });
    }
    if (g === 'wiki') {
      nav.push(el('h5', '', '別的視窗'));
      for (const x in BOOKS) if (x !== 'wiki') nav.push(btn(BOOKS[x][0], () => book(x), 'bk1'));
      nav.push(el('h5', '', '名詞'));
      nav.push(btn('名詞一覽', () => glossary(), 'bk1'));
    }
    const y = w.nav.scrollTop;
    w.nav.replaceChildren(...nav);
    w.nav.scrollTop = y;
    dispatchEvent(new Event('resize'));
    rail();
  }
  function glossary() {
    const w = win('glo', { side: 'right', w: 520, title: '名詞一覽', front: 1 }),
      d = el('dl', 'kv');
    for (const k in GLO) {
      const v = el('dd');
      v.style.fontWeight = 400;
      v.append(rich(GLO[k]));
      d.append(el('dt', '', k), v);
    }
    fill(w, d);
  }

  /* ================= 右邊主選單 ================= */
  // 字母照鍵盤最上面一排，由左到右就是由上到下
  const RAIL = [
    ['Q', '國家', 'M4 20V9l8-5 8 5v11M4 20h16M9 20v-6h6v6M12 4V1.500M12 1.500l4 1.200-4 1.300', () => (isOn('realm') ? close('realm') : realm(A.st.sel?.k === 'p' ? A.snapS().own[A.st.sel.id - 1] : A.snapS().own[A.st.at] || 0)), () => isOn('realm'), '這一國的主君、領地、歷代和鄰國'],
    ['W', '人物', 'M12 12a4.200 4.200 0 1 0 0-8.400 4.200 4.200 0 0 0 0 8.400zM4 21c.5-4.500 3.500-6.700 8-6.700s7.500 2.200 8 6.700', () => $('#pp').hidden ? (($('#pp').hidden = false), A.who()) : ($('#pp').hidden = true), () => isOn('me'), '你現在用誰的眼睛看。可以換人'],
    ['E', '科技', 'M12 21v-8M12 13c-5 0-7-2.500-7-6 0-2 1.500-4 7-4s7 2 7 4c0 3.500-2 6-7 6zM8 21h8', () => (isOn('tree') ? A.treeShut() : A.treeOpen(-1)), () => isOn('tree'), '326 樣科技。誰會、誰忘了、要先會什麼'],
    ['R', '買賣和帳', 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM9.500 9.500h5v5h-5z', () => tog('money'), () => isOn('book-money'), '錢、聯盟、帳怎麼長出來'],
    ['T', '天災', 'M12 3 2.500 20h19zM12 9v5M12 17v.5', () => tog('haz'), () => isOn('book-haz'), '調數字、指定一場災、重算七千年'],
    ['Y', '語言和文字', 'M4 5h16v11h-9l-4 4v-4H4zM8 9h8M8 12.500h5', () => tog('talk'), () => isOn('book-talk'), '口音、換字、詩，還能自己造字'],
    ['U', '傳說和圖像', 'M5 4c3-1.500 5-1 7 .5 2-1.500 4-2 7-.5v15c-3-1.300-5-1-7 .5-2-1.500-4-1.800-7-.5zM12 4.500v15', () => tog('tale'), () => isOn('book-tale'), '事實不變，講法會變'],
    ['I', '名冊', 'M4 6h2M9 6h11M4 12h2M9 12h11M4 18h2M9 18h11', () => (isOn('find') ? close('find') : finder()), () => isOn('find'), '找國家、縣、人、大事'],
    ['O', '規則台', 'M5 4v6M5 14v6M12 4v2M12 10v10M19 4v9M19 17v3M3 12h4M10 8h4M17 15h4', () => tog('desk'), () => isOn('book-desk'), '533 個數字都能改，再重算歷史'],
    ['A', '氣候', 'M7 15.500a4 4 0 1 1 .9-7.900A5.200 5.200 0 0 1 18 9a3.300 3.300 0 0 1-.4 6.500zM8.500 18.500l-1 2.500M12.500 18.500l-1 2.500M16.500 18.500l-1 2.500', () => (isOn('clim') ? close('clim') : Clim.open()), () => isOn('clim'), '改哪幾年、哪裡、冷多少、雨多少，再看田和歷史會怎樣'],
    ['S', '軍隊', 'M5 21V3M5 4h11l-2.500 3.500L16 11H5M9 21h11M11 17.500h2M15 17.500h2M19 17.500h1.500', () => (isOn('army') ? close('army') : Army.open()), () => isOn('army'), '出一次兵：縱隊排多長、一天走幾里、糧從哪裡來'],
    ['P', '百科', 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM9.500 9.500a2.500 2.500 0 1 1 3.500 2.300c-.8.4-1 .9-1 1.700M12 16.800v.2', () => tog('wiki'), () => isOn('book-wiki'), '規則、來源、v0.11 對照、名詞'],
  ];
  const tog = (g) => (isOn('book-' + g) ? close('book-' + g) : book(g));
  function rail() {
    const r = $('#rail');
    if (!r.children.length) {
      const m = btn('', () => mainMenu());
      m.innerHTML = svg('M4 6h16M4 12h16M4 18h16') + '<i>Esc</i>';
      m.dataset.h = '主選單';
      m.setAttribute('aria-label', '主選單');
      r.append(m, el('hr'));
      for (const [k, n, d, f, , t] of RAIL) {
        const b = btn('', f);
        b.innerHTML = svg(d) + `<i>${k}</i>`;
        b.dataset.h = n;
        b.dataset.k = k;
        b.dataset.t = t;
        b.setAttribute('aria-label', n);
        r.append(b);
      }
    }
    $$('button[data-k]', r).forEach((b, i) => b.setAttribute('aria-pressed', !!RAIL[i][4]()));
  }

  /* ================= 盯著的事 ================= */
  const PIN = new Set(
    (() => {
      try {
        return JSON.parse(localStorage.getItem('dee.pin.v1')) || ['r1', 'p176'];
      } catch (e) {
        return ['r1', 'p176'];
      }
    })(),
  );
  function pin(k) {
    PIN.has(k) ? PIN.delete(k) : PIN.add(k);
    try {
      localStorage.setItem('dee.pin.v1', JSON.stringify([...PIN]));
    } catch (e) {}
    outline();
  }
  let outK = '';
  function outline(force = 1) {
    const e = $('#out'),
      S = A.snapS(),
      y = S.y,
      L = window.Live?.L,
      key = [S.q, A.st.role, [...PIN], L && [L.name, L.age, L.year, L.alive, !!L.img]].join();
    if (!force && key === outK) return;
    outK = key;
    const box = [];
    if (L) {
      box.push(el('h3', '', '正在過的人'));
      const b = btn('', () => Live.back(), 'r'),
        c = el('canvas', 'f'),
        d = el('div');
      c.width = c.height = 36 * P2;
      const i = Live.face();
      if (i) {
        const x = c.getContext('2d');
        x.beginPath();
        x.arc(18 * P2, 18 * P2, 18 * P2, 0, 7);
        x.clip();
        x.drawImage(i, 0, 0, 36 * P2, (36 * P2 * i.height) / i.width);
      }
      d.append(el('b', '', L.name || '還沒有名字'), el('span', '', `${L.alive ? L.age + ' 歲' : '走了'}，${Live.place(L.c, L.year)}`));
      b.append(c, d, el('time', '', A.yname(L.year)));
      box.push(b);
    }
    box.push(el('h3', '', '盯著的'));
    for (const k of PIN) {
      const n = +k.slice(1),
        r = k[0] === 'r',
        l = [];
      if (r) S.own.forEach((v, c) => v === n && l.push(c));
      const c = r ? A.hist().pol[n].cap - 1 : n,
        b = btn('', () => (r ? (realm(n), A.goP(c, 4.3), raise(W.get('realm'))) : A.goP(c)), 'r'),
        d = el('div');
      d.append(el('b', '', r ? A.pname(n) : A.cn(c)), el('span', '', r ? (l.length ? `${l.length} 縣，${A.big(l.reduce((a, i) => a + A.folks(i, y), 0))}人` : '這時候還沒有') : `${A.big(A.folks(c, y))}人${S.f[c] !== null ? `，糧 ${S.f[c]} 日` : ''}`));
      const u = el('u', '', '×');
      u.onclick = (e) => (e.stopPropagation(), pin(k));
      u.dataset.t = '不盯了';
      b.append(crest(r ? -1 : c, r ? n : S.own[c], 30), d, u);
      box.push(b);
    }
    if (!PIN.size) box.push(el('p', '', '在縣或國家的視窗按「盯著」，會列在這裡。'));
    box.push(el('h3', '', A.st.role ? '聽說的大事' : '這時候前後'));
    const E = events(),
      i = E.findLastIndex((v) => v[0] <= y),
      s = E.slice(Math.max(0, i - 3), A.st.role ? i + 1 : i + 3);
    for (const v of s) {
      const b = btn('', v[3], 'r e' + (v === E[i] ? ' now' : ''));
      b.append(el('time', '', v[0] < 0 ? '前' + -v[0] : String(v[0])), el('b', '', v[1]));
      box.push(b);
    }
    box.push(btn('全部大事', () => ((N.far = 'all'), finder('ev')), 'ln'));
    e.replaceChildren(...box);
  }

  /* ================= 說明小窗：停一下就鎖住，裡面的名詞還能再看 ================= */
  const GLO = {
    縣: '地圖上最小的一塊，全天下 573 縣。每一縣有自己的[[人口]]、[[存糧]]、[[口語]]、[[文字]]和會的[[科技]]。點它就會打開。',
    實際控制: '現在真的歸誰管。和[[主張]]分開記：兩家都說是自己的，地圖上會畫斜紋。',
    主張: '說這塊地是自己的，不一定管得到。',
    部落: '還沒有[[國家]]的時候，人照部落過日子。部落有自己的徽記，後來會變成地名和字。',
    國家: '條件夠了才會有，不會時間到了就自動建國。會垮，也會改名。',
    聯盟: '部落為了買賣或打仗結在一起，有一個盟主。不是[[國家]]。',
    面貌: '房子和城長什麼樣，看當地會什麼，不看是哪一年。同一年不同[[縣]]可能差很多。',
    存糧: '照平常吃法，倉裡的糧還能撐幾天。少於 34 日會跳出警訊。',
    人口: '1880 年以前有些地方沒有資料，會寫未知，不會當成零。',
    民心: '還願不願意讓這一國管。大災、缺糧會往下掉，掉光就會垮。',
    口語: '人嘴上說的話。口音自己會變，征服和移民也會換掉它。和[[文字]]是兩回事。',
    文字: '寫下來的那一套。會失傳，也會整套換掉。寫法變得比[[口語]]慢。',
    科技: '一共 326 樣。要底子、材料和想法才做得出來。沒有人會、書也讀不到，就是忘了。',
    知道但造不出: '聽過、懂道理，但缺材料或缺會做的人。',
    失傳: '以前會，現在沒有人會了。',
    全知: '看得到全部的地方和年代，但不能替任何人下令。',
    用他的眼睛看: '只看得到消息傳得到的地方，看不到還沒過的年。消息走多快，看當地會什麼。',
    收據: '你在地圖上活過的事，記在歷史旁邊。地圖的歷史一個字都不改。',
    地圖模式: '同一張地圖換一種顏色看：疆域、地形、水文、民生、商路、災害、科技、文字、道路。',
    直道: '花大錢修的大路，路基又寬又厚。沒有人養，路面會長草，路基撐得過一千年。',
    養護: '每年補路要出的工。沒有國家、兩國交界、剛受過大災的地方，常常湊不齊。',
    面貌並存: '新的和舊的會同時存在，不是一次全換。',
    消息: '走路、騎馬、船、電報，走得越快，看得到的地方越多。',
    高程: '海平面以上多少公尺。地形是真的，國界和數值是示範。',
    交接: '當家的人走了，位子給誰。看政體和時代，一共十九套規矩。國家視窗有一頁專門講。',
    朝代: '同一國裡換一家人管。前一朝是怎麼垮的，朝代那一頁會寫。',
    社會: '遊群、部落、游牧聯盟、城邦、王國、王朝、工業國家。照當地的條件決定。',
  };
  const TERM = { 平均高程: '高程', 最近學會: '科技', 說的話: '口語', 讀的字: '文字', 看得到: '用他的眼睛看', 國: '國家' };
  const RES = { 部落: '部落', 國家: '國家', 口語: '口語', 有文字: '文字', 面貌: '面貌', 縣: '縣', 人口: '人口', 存糧: '存糧', 識字縣: '文字', 通消息: '消息', 走得到: '消息', 會的事: '科技' };
  /** 把 [[名詞]] 變成可以再停上去看的字 */
  function rich(t) {
    const f = document.createDocumentFragment();
    t.split(/\[\[|\]\]/).forEach((x, i) => {
      if (!(i % 2)) return f.append(x);
      const s = el('span', 'gl', x);
      s.dataset.g = x;
      f.append(s);
    });
    return f;
  }
  let tipT = 0,
    tipE = null,
    lockT = 0,
    mapT = 0;
  function tip(node, x, y, lock = 1) {
    const t = $('#tip');
    t.className = 'pl';
    t.replaceChildren(...node);
    if (lock) t.append(el('div', 'bar'));
    t.hidden = false;
    const r = t.getBoundingClientRect();
    t.style.left = Math.max(6, Math.min(innerWidth - r.width - 8, x + 16)) + 'px';
    t.style.top = (y + 20 + r.height > innerHeight ? Math.max(6, y - r.height - 14) : y + 20) + 'px';
    clearTimeout(lockT);
    if (lock) lockT = setTimeout(() => t.classList.add('lk'), 700);
  }
  const untip = () => {
    clearTimeout(tipT);
    clearTimeout(lockT);
    $('#tip').hidden = true;
    $('#tip').classList.remove('lk');
    tipE = null;
  };
  function tipFor(e) {
    const d = e.dataset,
      out = [],
      hd = (a, k) => {
        const h = el('h6', '', a);
        if (k) h.append(el('kbd', '', k));
        out.push(h);
      },
      p = (x) => {
        const q = el('p');
        q.append(typeof x === 'string' ? rich(x) : x);
        out.push(q);
      };
    if (d.g && GLO[d.g]) (hd(d.g), p(GLO[d.g]));
    else if (d.h) (hd(d.h, d.k), d.t && p(d.t));
    else if (d.t) p(d.t);
    else if (e.closest('#res')) {
      const n = $('i', e)?.textContent;
      hd(n);
      p(A.st.role ? `現在 ${e.getAttribute('aria-label').replace(n, '').trim()}。` : '');
      if (GLO[RES[n]]) p(GLO[RES[n]]);
    } else if (e.closest('#al')) {
      const a = e.classList.contains('ev') ? { n: '有事要決定', d: '點這裡打開。' } : A.issues()[+d.i];
      if (!a) return null;
      hd(a.n);
      p(a.d);
    } else if (e.closest('#lens')) (hd(e.textContent + '的地圖', 'Shift ' + ([...$('#lens').children].indexOf(e) + 1)), p(LT[d.k]));
    else if (e.closest('#stops')) (hd(e.textContent), p(`滑鼠滾輪也可以一路放大到這裡。`));
    else if (e.id === 'hp') (hd(A.st.play ? '暫停' : '讓時間走', '空白鍵'), p('數字鍵 1 到 5 換速度。拖下面的時間軸可以直接跳到那一年。'));
    else if (e.closest('#hv')) (hd(e.getAttribute('aria-label'), e.getAttribute('aria-label').slice(-1)));
    else if (e.id === 'dive') (hd('一鏡到底'), p('從星域一路放大到田塊，中間不換畫面。'));
    else if (e.id === 't3') (hd('3D 地形'), p('進到選到的那一縣，看照真實高低堆出來的立體地形，再走進場景。在縣上按兩下，或滾輪放大到底再往前滾，也會進去。'));
    else if (e.id === 'man') (hd('人'), p('在選到的縣裡，成為一個人。'));
    else if (e.id === 'hx') (hd('遇大事停'), p('播放時間的時候，碰到大事自己停下來。'));
    else return null;
    return out.filter((x) => x.textContent);
  }
  const LT = { realm: '誰實際控制、誰在主張。', land: '真實的高低。', water: '河、流向、水情。', people: '[[人口]]和[[存糧]]。', trade: '商路、買賣、錢、[[聯盟]]。', road: '每一條路是什麼路、壞了沒有、走幾天、運糧划不划算。', clim: '每個月多熱、下多少雨、哪裡積雪、一年種幾次。可以改。', alarm: '天災、少掉的人、[[朝代]]。', tech: '誰會什麼，誰忘了什麼。', word: '[[口語]]、[[文字]]、詩、傳說、信仰、圖像、地名。' };
  function tips() {
    document.addEventListener('pointerover', (v) => {
      if (v.pointerType === 'touch') return;
      const t = $('#tip'),
        e = v.target.closest?.('[data-g],[data-h],[data-t],#res>div,#al button,#lens button,#stops button,#hv button,#hp,#dive,#t3,#man,#hx');
      if (t.contains(v.target) && !e) return clearTimeout(tipT);
      if (e === tipE && e) return;
      if (!e) {
        if (tipE) {
          clearTimeout(tipT);
          tipT = setTimeout(untip, t.classList.contains('lk') ? 260 : 40);
        }
        return;
      }
      clearTimeout(tipT);
      tipT = setTimeout(
        () => {
          const n = tipFor(e);
          if (!n?.length) return;
          tipE = e;
          const r = e.getBoundingClientRect();
          tip(n, e.closest('#rail') ? r.left - 340 : Math.min(v.clientX, r.right), Math.max(r.top, r.bottom - 14));
          if (e.closest('#rail')) {
            const q = t.getBoundingClientRect();
            t.style.left = r.left - q.width - 10 + 'px';
            t.style.top = Math.min(innerHeight - q.height - 8, r.top) + 'px';
          }
        },
        t.contains(e) ? 420 : 260,
      );
    });
    // 地圖：停在哪一縣就說哪一縣
    const o = $('#ov');
    o.addEventListener('pointermove', (v) => {
      if (v.pointerType === 'touch') return;
      if (tipE === o) untip();
      clearTimeout(mapT);
      if (v.buttons) return;
      mapT = setTimeout(() => {
        if (!$('#menu').hidden) return;
        const c = A.provAt(v.offsetX, v.offsetY);
        if (c < 0) return;
        const S = A.snapS(),
          h = el('h6');
        if (!A.known(c)) return (tip([el('h6', '', '未知縣'), el('p', '', '消息還沒傳到。')], v.clientX, v.clientY, 0), (tipE = o));
        const ow = S.own[c];
        h.append(A.cn(c), el('small', '', ow ? A.pname(ow) : A.tbi(c, S.q) >= 0 ? A.tbN(A.tbi(c, S.q)) : '沒有國家'));
        const d = el('dl');
        for (const [a, b] of A.rows(c, {}).rows.slice(0, 5)) d.append(el('dt', '', a), el('dd', '', b.length > 46 ? b.slice(0, 44) + '…' : b));
        tip([h, d, el('small', '', '左鍵打開，右鍵選單，滾輪放大')], v.clientX, v.clientY, 0);
        tipE = o;
      }, 380);
    });
    o.addEventListener('pointerleave', () => (clearTimeout(mapT), tipE === o && untip()));
    addEventListener('pointerdown', (e) => {
      if (!$('#tip').contains(e.target)) untip();
      clearTimeout(mapT);
    }, true);
  }

  /* ================= 右鍵選單 ================= */
  function menu(x, y, name, list) {
    untip();
    const m = $('#menu');
    m.replaceChildren(
      el('b', '', name),
      ...list.filter(Boolean).map(([t, f]) => {
        const b = btn(t, () => {
          m.hidden = true;
          f();
        });
        b.setAttribute('role', 'menuitem');
        return b;
      }),
    );
    m.hidden = false;
    const r = m.getBoundingClientRect();
    m.style.left = Math.min(x, innerWidth - r.width - 8) + 'px';
    m.style.top = Math.min(y, innerHeight - r.height - 8) + 'px';
  }
  function menus() {
    $('#ov').addEventListener('contextmenu', (e) => {
      e.preventDefault();
      const c = A.provAt(e.offsetX, e.offsetY),
        lot = A.lotAt(e.offsetX, e.offsetY);
      if (lot >= 0) A.pickLot(lot);
      if (c < 0)
        return menu(e.clientX, e.clientY, '地圖', [
          ['回到所在地', () => A.home()],
          ['拉遠', () => A.nudge(-0.9)],
          ['名冊', () => finder()],
          ['主選單', () => mainMenu()],
        ]);
      const o = A.snapS().own[c],
        k = A.known(c);
      menu(e.clientX, e.clientY, k ? (lot >= 0 ? A.lotName(lot) : A.cn(c)) : '未知縣', [
        k && lot >= 0 && [`在 3D 地形看這塊地`, () => into3(c, lot)],
        ['打開這一縣', () => A.goP(c, A.cam.s)],
        k && ['在這裡過日子', () => ((C.tab = 'live'), A.goP(c))],
        k && ['進到 3D 地形', () => into3(c)],
        k && o && [`看${A.pname(o)}`, () => realm(o)],
        k && ['看這裡管事的人', () => person({ c, r: 2, y: A.year() })],
        k && ['這裡的科技樹', () => A.treeOpen(c)],
        k && ['從這裡出兵', () => Army.open({ a: c })],
        k && ['出兵打這裡', () => Army.open({ b: c })],
        k && ['改這一帶的氣候', () => Clim.open({ at: c })],
        k && ['換成這裡的人看', () => A.setRole(A.st.role || 2, c)],
        k && [PIN.has('p' + c) ? '不盯了' : '盯著', () => pin('p' + c)],
        ['放大到這裡', () => A.goP(c, 5)],
      ]);
    });
    $('#face').addEventListener('contextmenu', (e) => {
      e.preventDefault();
      menu(e.clientX, e.clientY, '用誰的眼睛看', People.ROLE.map((q, i) => [q.n || People.TITLE[q.id][3], () => A.setRole(i)]));
    });
    addEventListener('pointerdown', (e) => !$('#menu').contains(e.target) && ($('#menu').hidden = true), true);
  }

  /* ================= 開始畫面和主選單 ================= */
  let veil = null;
  const unveil = () => {
    veil?.remove();
    veil = null;
  };
  function modal(cls, ...x) {
    unveil();
    veil = el('div', 'veil');
    const b = el('div', 'pl ' + cls);
    b.append(...x);
    veil.append(b);
    veil.onpointerdown = (e) => e.target === veil && unveil();
    app.append(veil);
    return b;
  }
  const PICK = [
    [445, 408, 4, '再過十七年，一場瘟疫會帶走這裡將近一半的人。你在地圖上看得到，他不知道。'],
    [176, 1082, 3, '印刷和市鎮都有了。每十個人有一個在城裡，河邊剛漲過大水。'],
    [127, 1082, 1, '瀾南的主君。二十幾個縣聽他的，兩家鄰國說邊境是他們的。'],
    [7, 760, 4, '會打鐵的人越來越少。再過一代，這裡的日子會退回從前。'],
    [554, 225, 4, '海邊的小地方。大風雨來的那一年，三分之一的人沒能活下來。'],
  ];
  function start() {
    let on = 0;
    const L = window.Live?.L,
      cs = el('div', 'cs'),
      ft = el('div', 'ft'),
      P = PICK.map(([c, y, r]) => A.personAt(c, r, y)),
      foot = () => {
        const [c, y, r] = PICK[on],
          p = P[on];
        ft.replaceChildren(
          ...[
            btn(r === 1 ? '坐上這個位子' : `生在${Live.place(c, y)}`, () => (unveil(), r === 1 ? Live.go('polity', { c, y }) : Live.go('saga', { c, y })), 'hot'),
            btn(`用${p.sex ? '她' : '他'}的眼睛看`, () => {
              unveil();
              A.jump(c, y);
              A.setRole(r, c);
            }),
            el('s'),
            L && btn(`接著過${L.name ? '：' + L.name : '上次那個人'}`, () => (unveil(), Live.back()), 'on'),
            btn('隨便挑一個人', () => {
              const c = Math.floor(Math.random() * 573),
                y = [-1500, -400, 300, 900, 1300, 1700, 1900, 2010][Math.floor(Math.random() * 8)];
              unveil();
              A.jump(c, y);
              setTimeout(() => person({ c, r: 1 + Math.floor(Math.random() * 4), y }), 200);
            }),
            btn('帶我走一遍', () => (unveil(), A.guideOpen())),
            document.querySelector('meta[name="dee-water-view"]') &&
              btn('河谷水情簿', () => window.open('river.html', '_blank', 'noopener,noreferrer')),
            btn('只看地圖', unveil),
          ].filter(Boolean),
        );
      },
      draw = () => {
        [...cs.children].forEach((b, i) => b.setAttribute('aria-pressed', i === on));
        foot();
      };
    PICK.forEach(([c, y, r, t], i) => {
      const b = btn('', () => ((on = i), draw()));
      b.ondblclick = () => $('.hot', ft).click();
      b.append(shot(P[i], 210, 221), el('b', '', `${P[i].title}${P[i].name}`), el('span', '', `${Live.place(c, y)}，${A.yname(y)}`), el('p', '', t));
      cs.append(b);
    });
    const h = el('h2', '', '山河與人');
    modal('start9', h, el('p', '', '每一縣、每一年都住得了人。挑一個開始，或直接在地圖上點。'), cs, ft);
    draw();
  }
  function mainMenu() {
    if (veil) return unveil();
    const go = (f) => () => (unveil(), f());
    modal(
      'mm',
      el('h2', '', '山河與人'),
      btn('繼續', unveil),
      btn('挑一個人開始', go(start)),
      btn('帶我走一遍', go(() => A.guideOpen())),
      btn('自己選社會和時代', go(() => Live.go('free'))),
      btn('名冊', go(() => finder())),
      btn('百科', go(() => book('wiki'))),
      btn('按鍵一覽', go(keysHelp)),
      btn('視窗排回原位', go(() => {
        for (const k in POS) delete POS[k];
        keepPos();
        shown().forEach((w) => ((w.sized = 0), place(w)));
      })),
    );
  }
  function keysHelp() {
    const d = el('div', 'keys'),
      K = [
        ['空白鍵', '讓時間走或停；過一輩子時是過一年'],
        ['1 到 5', '速度'],
        ['Q 到 P', '右邊主選單，由上到下'],
        ['A、S', '氣候、軍隊'],
        ['Shift 加 1 到 0', '地圖模式'],
        ['方向鍵', '移動地圖'],
        ['＋ －', '放大、縮小'],
        ['Esc', '關掉最上面的視窗；沒有視窗就開主選單'],
        ['Tab', '全部視窗收起來'],
        ['右鍵', '這一縣能做的事'],
        ['縣上按兩下', '進到 3D 地形'],
        ['停在名詞上', '跳出說明，停久一點會鎖住，裡面還能再點'],
      ];
    for (const [a, b] of K) d.append(el('kbd', '', a), el('span', '', b));
    const w = win('keys', { side: 'mid', w: 720, fit: 1, title: '按鍵一覽', front: 1 });
    fill(w, d);
  }

  /* ================= 快捷鍵 ================= */
  function key(k, e) {
    const code = k.code;
    if (code === 'Escape') {
      if (!$('#menu').hidden) return ($('#menu').hidden = true);
      if (veil) return unveil();
      if (!$('#tip').hidden) untip();
      if (!$('#toast').hidden) return ($('#toast').hidden = true);
      const t = shown().sort((a, b) => b.e.style.zIndex - a.e.style.zIndex)[0];
      if (t && !(Live.layerTop?.() > t.e.style.zIndex)) return close(t.id);
      if (Live.esc?.()) return;
      if (!$('#guide').hidden) return $('#gt2').click();
      return mainMenu();
    }
    if (veil) return;
    if (code === 'Space') {
      e?.preventDefault();
      return Live.living() ? Live.act('pass') : $('#hp').click();
    }
    if (code === 'Tab') {
      e?.preventDefault();
      const L = shown();
      return L.length ? L.forEach((w) => fold(w.id)) : $$('#tray button').forEach((b) => b.click());
    }
    if (k.shiftKey && /^Digit[0-9]$/.test(code)) return $$('#lens button')[(+code[5] + 9) % 10]?.click();
    if (/^Digit[1-5]$/.test(code)) return $$('#hv button')[+code[5] - 1]?.click();
    const r = RAIL.find((x) => 'Key' + x[0] === code);
    if (r) return (r[3](), rail());
  }
  function keys() {
    document.addEventListener('keydown', (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey || document.documentElement.classList.contains('inlayer')) return;
      if (/INPUT|SELECT|TEXTAREA/.test(e.target.tagName) && e.target.type !== 'range') {
        if (e.code === 'Escape') e.target.blur();
        return;
      }
      if (e.code === 'Space' && e.target.closest?.('.win button,.veil button')) return;
      key(e, e);
    });
  }

  /* ================= 過一輩子時的右下角 ================= */
  let LB = '';
  function lifebar(L) {
    const b = $('#lifebar'),
      on = !!L;
    app.classList.toggle('living', on);
    b.hidden = !on;
    const ev = $('#al .ev');
    if (!on) {
      ev?.remove();
      LB = '';
      return;
    }
    if (L.wait && !ev) {
      const x = btn('', () => Live.act('event'), 'ev');
      x.innerHTML = svg('M12 4v10M12 18.500v.5');
      $('#al').prepend(x);
    } else if (!L.wait) ev?.remove();
    const k = JSON.stringify([L.lab, L.year, L.sea, L.name, L.age, L.wait, L.run, L.done, L.inf, L.alive]);
    if (k === LB) return;
    LB = k;
    const d = el('div'),
      t = el('div', 'bt'),
      a = btn(L.lab ? '看出生的經過' : L.done ? '看看接下來是誰' : L.wait ? '先決定眼前的事' : L.inf ? '過一季' : '過一年', () => Live.act(L.wait || L.done ? 'event' : 'pass'), 'go' + (L.wait || L.done ? ' w' : '')),
      f = btn('快轉到有事', () => Live.act('fast')),
      r = btn(L.run ? '停' : '一直過下去', () => Live.act('run'));
    d.append(el('b', '', `${A.yname(L.year)}${L.sea ? ' ' + L.sea : ''}`), el('span', '', L.p ? `${L.name || '還沒有名字'}，${L.alive ? L.age + ' 歲' : '走了'}` : '正要出生'));
    a.dataset.h = a.textContent;
    a.dataset.k = '空白鍵';
    f.disabled = !!L.done;
    r.disabled = !!L.done && !L.run;
    t.append(a, f, r);
    const o = btn('換回全知', () => A.setRole(0), 'out');
    o.dataset.t = '人先停在這裡。按左邊的「回到他身邊」再接著過。';
    b.replaceChildren(d, o, t);
  }

  /* ================= 開機 ================= */
  /** 時間、角色一變就叫一次（由 app.js 的 syncTime 呼叫） */
  function tick() {
    if (!A) return;
    late2();
  }
  let t2 = 0,
    SK = '';
  const late2 = () => {
    clearTimeout(t2);
    t2 = setTimeout(
      () => {
        outline(0);
        if (app.dataset.era !== SK) ((SK = app.dataset.era), Live.skin());
        if (isOn('realm')) drawRealm();
        window.Clim?.draw();
        window.Army?.year();
        if (isOn('find') && !A.st.play && document.activeElement?.type !== 'search') finder();
        rail();
        lifebar(Live.living() ? Live.L : null);
      },
      A.st.play ? 420 : 30,
    );
  };
  function init() {
    A = window.__map;
    app = $('#app');
    for (const q of ['#syn']) $('#ctl').prepend($(q));
    adopt('#pp', 'me', { side: 'left', w: 450, title: '人物' });
    adopt('#tr', 'trace', { side: 'left', w: 470, title: '來歷', named: 1 });
    adopt('#tree', 'tree', { side: 'right', w: Math.min(1120, innerWidth - 110), h: 760, title: '科技樹', nop: 1, shut: () => A.treeShut() });
    // 科技樹旁邊放一本書：怎麼突破、怎麼忘
    const kb = btn('怎麼突破、怎麼忘', () => book('tech'));
    kb.style.cssText = 'width:auto;padding:0 12px;font-size:14px;font-weight:600';
    $('#w-tree .wt h2').after(kb);
    rail();
    tips();
    menus();
    keys();
    // 時間軸上面多一排按鈕時，左邊沒拖過的視窗跟著縮短，不壓在上面
    new ResizeObserver(() => {
      for (const w of shown()) if (w.o.side !== 'right' && w.o.side !== 'mid' && !w.o.fit && !POS[w.id]) w.e.style.height = Math.min(w.o.h || 9e3, innerHeight - w.e.offsetTop - low()) + 'px';
    }).observe($('#mid'));
    addEventListener('resize', (e) => {
      if (!e.isTrusted) return;
      for (const w of shown()) if (w.e.offsetLeft > innerWidth - 80 || w.e.offsetTop > innerHeight - 60) place(w);
    });
  }
  /** 地圖和人都接上了 */
  function ready() {
    if (!A) init();
    outline();
    start();
    setTimeout(() => Live.warm(), 1200); // 人物那一層先在後面準備好，點下去不用等
    $('#t3').onclick = () => A.here() >= 0 ? into3(A.here(), ['v', 'l'].includes(A.st.sel?.k) ? A.st.sel.id : -1) : into3(A.st.sel?.k === 'p' ? A.st.sel.id - 1 : Math.max(A.provAt(innerWidth / 2, innerHeight / 2), -1) < 0 ? A.st.at : A.provAt(innerWidth / 2, innerHeight / 2));
  }
  /** 清出地圖：視窗全部關掉，牌子也收走 */
  const clear = () => {
    shown().forEach((w) => close(w.id));
    $('#tray').replaceChildren();
  };
  return { fresh: () => ((EVS = null), (outK = '')), init, ready, live, clear, into3, deeper, pick, person, realm, county: (c) => A.goP(c), who, book, finder, toMap, tick, win, close, fold, lifebar, start, menu: mainMenu, key, raise: () => (zi += 2), unveil, get z() { return zi; }, isOn, kit, rail, tip: untip, W, BOOKS, cut };
})();
