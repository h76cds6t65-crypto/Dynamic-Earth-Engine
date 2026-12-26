/* 權力交接：國家視窗的「交接」頁、歷代主君怎麼來的、試一次交接。規則在 heir_core.js，文字在 heir.json，這裡只負責說明和畫。 */
window.Succ = (() => {
  'use strict';
  const S = { r: null, F: null, wait: null, part: 'now', set: '', t: { n: 3, e: 22, named: 1, bro: 1, mom: 0, gen: 0, mood: 60 }, seed: 0, low: '' };
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; };
  const A = () => window.__map, J = () => window.Live?.J;
  function load() { return (S.wait ??= fetch('heir.json').then((r) => r.json()).then((F) => { S.F = F; window.Shell?.fresh?.(); A()?.redraw?.(); return F; }).catch((e) => { S.wait = null; throw e; })); }
  function core() { const j = J(); if (!j || !S.F) return null; if (S.r?.w !== j) S.r = new HeirCore.Heir(j, S.F); return S.r; }
  const line = (c) => core()?.chain(c) || null;
  /** 顏色：順的偏綠，亂的偏紅 */
  const HOW = { son: ['定好的孩子', '#2f6f5b'], any: ['挑一個孩子', '#5b9276'], bro: ['兄弟', '#8fae6d'], kin: ['旁支', '#c2b26a'], queen: ['太太或女兒', '#b48bb0'], pick: ['推舉', '#6d97a8'], lot: ['抽籤', '#8fb3bd'], vote: ['選舉', '#3f7591'], vice: ['副手', '#9aa8b8'], fight: ['爭位', '#d07a3a'], coup: ['手下換人', '#b23a26'], first: ['最早的一位', '#a59a80'], new: ['開了新的一家', '#7b5a3a'], war: ['搶來的', '#8f3a2a'], kid: ['小孩接位', '#d9a441'] };
  const END = { die: '在位子上過世', kill: '死於非命', out: '被趕下來', abd: '自己退下來', term: '任滿', fall: '這一家垮了', lost: '沒有搶贏', rise: '這裡有了國家' };
  const BY = { mom: '母親', unc: '叔叔', min: '老臣' }, CNF = { band: '遊群', nomad: '游牧聯盟', tribe: '部落', city: '城邦', kingdom: '王國', dynasty: '王朝', nation: '工業國家' }, CNE = { stone: '早期農村', iron: '古代', song: '近古', clean: '消毒之後', now: '現代' };
  const BOSS = { band: '大家會聽的那個人', tribe: '頭人', nomad: '可汗', city: '執政', kingdom: '國王', dynasty: '皇帝', nation: '總理' };
  /** 這一位和上一位是什麼關係：上一位怎麼叫他、他怎麼叫上一位 */
  function rel(p, q) {
    if (!q) return ['', '']; const f = p.sex, g = q.sex;
    if (p.rel === 'child') return q.root !== q.g ? [f ? '女兒' : '兒子', '母親'] : [f ? '女兒' : '兒子', g ? '母親' : '父親'];
    if (p.rel === 'bro') return p.born < q.born ? [f ? '姊姊' : '哥哥', g ? '妹妹' : '弟弟'] : [f ? '妹妹' : '弟弟', g ? '姊姊' : '哥哥'];
    if (p.rel === 'neph') return [f ? '姪女' : '姪子', g ? '姑姑' : '叔伯']; if (p.rel === 'wife') return ['太太', '丈夫']; return ['接手的人', '前任'];
  }
  /** 他是怎麼坐上去的，一句話 */
  function say(p, q) {
    const [r] = rel(p, q), a = p.a - p.born, n = p.f.kids.length, kid = p.reg ? `那年才 ${a} 歲，由${BY[p.by]}代管 ${p.reg} 年。` : '', bad = q && (q.end === 'kill' || q.end === 'out') ? `前一位${END[q.end]}。` : '';
    const t = { first: '有人記得的最早一位', new: q ? '前一家垮了以後，自己打出來，開了新的一家' : '這裡第一次有了國家', war: '沒有人管得住全國的那幾年，靠手上的兵佔住都城', son: `位子早就說好給他，是上一位的${r}`, any: `上一位沒有先定好，從 ${Math.max(1, n)} 個孩子裡挑出來的`, bro: `上一位的${r}。${n ? '孩子還小，或大家不放心' : '上一位沒有孩子'}`, kin: `上一位${n ? '的孩子接不了' : '沒有孩子'}，從旁支找來的${r}`, queen: p.rel === 'wife' ? '丈夫走了，她自己坐上去' : '沒有給兒子，給了女兒', pick: '大家推出來的', lot: '抽籤抽到的', vote: '選出來的', vice: '前一位走得突然，副手照規定接上去', fight: `和自己家的人爭贏了，是上一位的${r}`, coup: ['neph', 'bro', 'child'].includes(p.rel) ? `手下把上一位換掉，扶上一位的${r}坐上去` : '帶兵的人自己坐上去' }[p.how];
    return `${bad}${t}。${kid}`;
  }
  const tag = (p) => (p.reg && p.how !== 'coup' && p.how !== 'fight' ? '小孩接位' : HOW[p.how][0]);
  /** 給人物資料用：關係、怎麼來的 */
  const info = (c, g) => { const L = line(c); if (!L) return null; const p = L[g], q = L[g - 1], n = L[g + 1]; return { p, q, n, up: rel(p, q)[1], down: n ? rel(n, p)[0] : '', path: core().path(c, g), say: say(p, q), tag: tag(p), end: END[p.end] }; };

  /* ---------- 圖 ---------- */
  function bar(r) {
    const o = HeirCore.CODE.filter((k) => r[k] > 0).sort((a, b) => r[b] - r[a]); let x = 0; const g = o.map((k) => { const w = r[k] * 0.42, s = `<rect x="${x.toFixed(1)}" y="0" width="${Math.max(0.6, w - 1).toFixed(1)}" height="26" fill="${HOW[k][1]}"/>${w > 40 ? `<text x="${(x + w / 2).toFixed(1)}" y="17" text-anchor="middle">${Math.round(r[k] / 10)}%</text>` : ''}`; x += w; return s; });
    const d = el('div', 'hrb'); d.innerHTML = `<svg viewBox="0 0 420 26" role="img" aria-label="${o.map((k) => `${HOW[k][0]} 百分之 ${Math.round(r[k] / 10)}`).join('，')}">${g.join('')}</svg><p>${o.filter((k) => r[k] >= 5).map((k) => `<span><i style="background:${HOW[k][1]}"></i>${HOW[k][0]} ${r[k] < 10 ? '不到 1' : Math.round(r[k] / 10)}</span>`).join('')}</p>`; return d;
  }
  const MAN = (x, y, h, c, o = {}) => { const k = h / 40, w = o.w ? 'M-8 14 L8 14 L12 40 L-12 40Z' : 'M-9 14 Q0 9 9 14 L10 40 L-10 40Z'; return `<g transform="translate(${x} ${y - h}) scale(${k.toFixed(3)})"><circle cx="0" cy="6" r="6" fill="${o.s || '#e8c9a2'}" stroke="#5a3f22" stroke-width="1"/><path d="${w}" fill="${c}" stroke="#5a3f22" stroke-width="1"/>${o.crown ? '<path d="M-6.500 1.500 L-6.500 -4 L-3 -1 L0 -5 L3 -1 L6.500 -4 L6.500 1.500Z" fill="#dba636" stroke="#6b4a12" stroke-width=".8"/>' : ''}${o.hat ? '<path d="M-8 2 Q0 -9 8 2Z" fill="#6b4b3a" stroke="#3a2618" stroke-width=".8"/>' : ''}</g>`; };
  /** 他身邊有誰：孩子、兄弟、太后、將軍 */
  function court(f, home, sx, title) {
    const K = f.kids.slice(0, 7), W = 420, out = [`<rect width="${W}" height="118" fill="#dcd6bd"/><path d="M0 88h420v30H0z" fill="#b59a69"/>`], put = []; put.push(MAN(66, 92, 62, '#a3392b', { crown: 1, w: sx }), `<text x="66" y="110" text-anchor="middle">${title}</text>`);
    if (home) K.forEach((a, i) => { const x = 128 + i * 27, h = a >= 18 ? 50 : 18 + a * 1.7; put.push(MAN(x, 92, h, i === 0 && f.named ? '#d9a441' : '#6f8f7a', { crown: i === 0 && f.named })); put.push(`<text x="${x}" y="110" text-anchor="middle">${a}</text>`); });
    if (home && !K.length) put.push('<text x="190" y="78" text-anchor="middle" class="em">沒有孩子</text>');
    let x = 336; for (const [k, n, c, o] of [['bro', '兄弟', '#54758a', {}], ['mom', '太后', '#8a5a7a', { w: 1 }], ['gen', '將軍', '#5c5a4a', { hat: 1 }]]) if (f[k] && (home || k === 'gen')) { put.push(MAN(x, 92, 50, c, o), `<text x="${x}" y="110" text-anchor="middle">${n}</text>`); x += 32; }
    const d = el('div', 'hrc'); d.innerHTML = `<svg viewBox="0 0 ${W} 118" role="img" aria-label="${title}身邊的人：${home ? (K.length ? `孩子 ${K.join('、')} 歲` : '沒有孩子') : ''}">${out.concat(put).join('')}</svg>`; return d;
  }
  const kidsText = (f) => (f.kids.length ? `${f.kids.length} 個孩子，${f.kids.length > 1 ? `從 ${f.kids[f.kids.length - 1]} 歲到 ${f.kids[0]} 歲` : `${f.kids[0]} 歲`}` : '沒有孩子');
  const dayT = (d) => (d < 0 ? '走之前' : d === 0 ? '當天' : d >= 360 ? `${Math.round(d / 365)} 年後` : d >= 60 ? `第 ${Math.round(d / 30)} 個月` : `第 ${d + 1} 天`);
  function steps(R) { const l = el('ol', 'fstep'); let q = ''; for (const [d, n, t] of R.s) { const w = dayT(d), i = el('li'); i.append(el('i', '', w === q ? '' : w), el('b', '', n), el('span', '', t)); q = w; l.append(i); } return l; }
  function src(R, f) {
    const d = el('details', 'fsrc'), G = { h: '這一套的主要做法查到出處。', m: '這一套照一般歷史知識寫，這次沒有逐條查證。', g: '這一套是遊戲設計。' }; d.append(el('summary', '', `參考：${R.like}`), el('p', '', G[R.src] + '這個世界的人和國家都是虛構的。各種結果各占多少是設計值，只有「一半左右不得善終」這類大勢對過史料。'));
    const l = el('ul'); for (const k of R.ref) { const [n, h] = f.F.ref[k], i = el('li'); if (h) { const x = el('a', '', n); x.href = h; x.target = '_blank'; x.rel = 'noopener'; i.append(x); } else i.textContent = n; l.append(i); } d.append(l); return d;
  }

  /* ---------- 國家視窗的「交接」頁 ---------- */
  function tab(c, y, u) {
    const f = core(); if (!f) { load().then(u.redo, () => {}); return [el('p', '', '正在翻開這裡的規矩，等一下。')]; }
    const Y = Math.max(-4000, Math.min(2989, y)), k = f.key(c, Y), R = f.F.set[k], out = [], kn = u.role;
    out.push(u.pills([['now', '現在'], ['rule', '規矩'], ['low', '往下的位子'], ['try', '試一次'], ['past', '從前和以後']], S.part, (v) => { S.part = v; u.redo(); }));
    if (S.part === 'now') {
      const p = f.at(c, Y), q = f.chain(c)[p.g - 1], n = f.chain(c)[p.g + 1], o = f.facts(c, Y), home = f.home(k), w = window.__map.personAt(u.seat ?? c, 1, Y), title = BOSS[R.form];
      out.push(el('p', 'say', `${w.name}，${Y - p.born} 歲，${window.__map.yname(p.a)}坐上來。${say(p, q)}`)); if (p.reg && Y - p.a < p.reg) out.push(el('p', 'fturn', `還沒有滿十八歲，現在由${BY[p.by]}代管。`));
      out.push(u.h4('要是他今天就走了', '照現在的情況算'), court(o, home, p.sex, title)); const why = [];
      if (home) { why.push(kidsText(o)); if (o.kids.length) why.push(o.named ? '接班人已經定好' : '還沒有說要給誰'); if (o.kids.length && o.kids[0] < 18) why.push(R.kid ? '孩子還小，要有人代管' : '孩子還小，這裡不讓小孩接'); } if (o.gen) why.push('有一位功勞很大的將軍'); if (home && o.mom) why.push('太后說話很有分量'); why.push(o.mood > 64 ? '民心安穩' : o.mood > 44 ? '民心普通' : '民心不穩');
      out.push(el('p', 'hint', why.join('，') + '。'), bar(f.odds(k, o)), el('p', 'hint', `十年以後位子還安穩的機會，大約 ${f.hold(k, o)}%。`));
      if (!kn && n && p.b < 2990) { const m = window.__map.personAt(u.seat ?? c, 1, p.b); out.push(u.h4('後來', '全知才看得到'), el('p', '', `${window.__map.yname(p.b)}，${END[p.end]}，${p.b - p.born} 歲。接上來的是 ${m.name}：${say(n, p)}`), u.act([['看那一年', () => window.__map.jump(c, p.b + 0)]])); }
      out.push(src(R, f));
    } else if (S.part === 'rule') {
      out.push(el('p', 'say', `${CNF[R.form]}，「${CNE[f.w.era(c, Y)]}」的日子。這裡的規矩叫「${R.n}」。`), u.kv([['誰能接', R.t[0]], ['誰決定', R.t[1]], ['位子空多久', gap(R)], ['接的人還小', R.t[2]], ['沒接到的人', R.t[3]], ['母親、太太和女兒', R.t[4]]]), u.h4('一步一步', R.n), steps(R), u.h4('生前能準備什麼'), list(R.p), u.h4('怎麼會出事'), list(R.x), src(R, f));
    } else if (S.part === 'low') {
      out.push(el('p', 'hint', '最上面那個位子之外，每一層也都有人走，也都要有人接。')); const N = { gov: ['地方官', '#8a6a3a'], war: ['帶兵的', '#7a3a2a'], house: ['一家之主', '#4f7a5a'], dep: ['依附的人', '#6a6a72'] };
      for (const i of ['gov', 'war', 'house', 'dep']) { const [a, t, b] = R.l[i], d = el('div', 'hrl'), e = el('i'); e.style.background = N[i][1]; d.append(e, el('small', '', N[i][0]), el('b', '', a), el('span', '', t + '。' + (b === 'h' ? '' : b === 'm' ? '（一般歷史知識）' : '（遊戲設計）'))); out.push(d); } out.push(src(R, f));
    } else if (S.part === 'try') out.push(...trial(f, k, u)); else out.push(...past(f, c, Y, u));
    return out;
  }
  const gap = (R) => { const [a, b] = R.gap, t = (d) => (d < 1 ? '一刻也不空' : d < 60 ? `${d} 天` : d < 700 ? `${Math.round(d / 30)} 個月` : `${Math.round(d / 365)} 年`); return b < 1 ? '一刻也不空' : a < 1 ? `最多 ${t(b)}` : `${t(a)}到${t(b)}`; };
  const list = (L) => { const l = el('ul', 'hrx'); for (const [n, t] of L) { const i = el('li'); i.append(el('b', '', n), el('span', '', t)); l.append(i); } return l; };

  /* ---------- 試一次 ---------- */
  function trial(f, k0, u) {
    const T = S.t, k = f.F.set[S.set] ? S.set : k0, R = f.F.set[k], home = f.home(k) || R.w.son + R.w.any > 0, out = [], G = [];
    const sel = el('select', 'hrs'); for (const [i, r] of Object.entries(f.F.set)) { const o = el('option', '', `${CNF[r.form]}，${r.era.map((e) => CNE[e]).join('、')}：${r.n}`); o.value = i; o.selected = i === k; sel.append(o); } sel.setAttribute('aria-label', '哪一種政體'); sel.onchange = () => { S.set = sel.value; S.seed = 0; u.redo(); };
    out.push(el('p', 'hint', '換一種政體，再改一改他身邊的情況，看結果怎麼變。'), sel); let e = T.e; for (let i = 0; i < T.n; i++) { if (e > 0) G.push(e); e -= 3; } const o = { kids: G, named: T.named, bro: T.bro, mom: T.mom, gen: T.gen, mood: T.mood };
    const sl = (k, n, a, b, w) => { const l = el('label', 'rsl'), i = el('input'), v = el('output', '', w(T[k])); i.type = 'range'; i.min = a; i.max = b; i.value = T[k]; i.oninput = () => { v.textContent = w(+i.value); }; i.onchange = () => { T[k] = +i.value; S.seed = 0; u.redo(); }; l.append(el('span', '', n), i, v); return l; };
    const ck = (k, n) => { const b = el('button', '', n); b.type = 'button'; b.setAttribute('aria-pressed', !!T[k]); b.onclick = () => { T[k] = +!T[k]; S.seed = 0; u.redo(); }; return b; };
    if (home) out.push(sl('n', '孩子', 0, 7, (v) => v + ' 個'), sl('e', '最大的', 1, 45, (v) => v + ' 歲')); out.push(sl('mood', '民心', 5, 95, (v) => (v > 64 ? '安穩' : v > 44 ? '普通' : v > 25 ? '不穩' : '很亂')));
    const d = el('div', 'pills hrt'); d.append(...(home ? [ck('named', '定好接班人'), ck('bro', '有成年的兄弟'), ck('mom', '太后很強')] : []), ck('gen', '有功高的將軍')); out.push(d, court(o, home, 0, BOSS[R.form]));
    const r = f.odds(k, o), h = f.hold(k, o); out.push(bar(r), el('p', 'hint', `十年以後位子還安穩的機會，大約 ${h}%。`), u.act([[S.seed ? '再走一次' : '走一次看看', () => { S.seed = 1 + Math.floor(Math.random() * 1e6); u.redo(); }, 'on']]));
    if (S.seed) {
      let n = Join.h32('try', S.seed, k) % 1000, how = 'son'; for (const i of HeirCore.CODE) { n -= r[i]; if (n < 0) { how = i; break; } } const z = Join.h32('hold', S.seed, k) % 100 < Math.max(5, Math.min(97, HeirCore.HOLD[how] + ((T.mood - 60) / 4 | 0) - (G.length && G[0] < 18 && 'son any'.includes(how) ? 16 : 0))), g = R.gap, dd = g[0] + (Join.h32('gap', S.seed) % (g[1] - g[0] + 1)), who = { son: `最大的孩子，${G[0]} 歲`, any: `排第 ${1 + (Join.h32('i', S.seed) % Math.max(1, G.length))} 的孩子`, bro: '弟弟', kin: '旁支的姪子', queen: '太太', pick: '大家推出來的人', lot: '抽到籤的人', vote: '選上的人', vice: '副手', fight: '打贏的那一個', coup: home ? '被扶上去的孩子' : '帶兵的人' }[how], bad = R.x[Join.h32('x', S.seed) % R.x.length];
      const l = el('ol', 'fstep'), add = (a, b, t) => { const i = el('li'); i.append(el('i', '', a), el('b', '', b), el('span', '', t)); l.append(i); }; const st = R.s.filter((q) => q[0] >= 0); add('當天', st[0][1], st[0][2]); if (how === 'fight') add('三天內', '各自找人', '兩邊都說自己才是。城門關了，兵站在街口，沒有人敢開店'); else if (how === 'coup') add('那天晚上', '換了守門的兵', '早上起來，下命令的已經是別人');
      add(dayT(how === 'fight' ? Math.max(dd, 40) : dd), '坐上去', `是${who}。${{ son: '早就說好的，沒有人意外', any: '選的那幾天，大家都睡不好', bro: '他答應會照顧哥哥的孩子', kin: '他第一次進這個屋子', queen: '有人說沒有這個規矩，她說現在有了', fight: '死了多少人，後來寫的書說得不一樣', coup: '他不敢看扶他上來的那個人', vote: '輸的那邊隔天打電話來', vice: '誓詞唸得有點快', pick: '沒有人反對，就算是他', lot: '他自己也沒有想到' }[how]}`);
      if (G.length && G[0] < 18 && 'son any coup'.includes(how)) add('接下來', '有人代管', R.t[2]); add('十年後', z ? '還在' : '又換了', z ? '位子坐穩了。' : `${bad[0]}：${bad[1]}。`); out.push(u.h4('這一次', HOW[how][0]), l);
    }
    out.push(el('p', 'hint', '這裡只是試，不會改動世界。機會怎麼加減是設計值。')); return out;
  }

  /* ---------- 七千年 ---------- */
  function past(f, c, y, u) {
    const L = f.chain(c), out = [], P = []; let p = null; const own = f.dyn(c)[0]; for (let i = -4000; i < 2990; i += 10) { const w = f.w.own(c, i), k = w && w !== own ? '' : f.key(c, i); if (k !== p) P.push([i, k, w]); p = k; } const seg = P.map((q, i) => [q[0], q[1], P[i + 1]?.[0] ?? 2990, q[2]]).filter((q) => q[2] - q[0] >= 40);
    out.push(el('p', 'hint', `在這個位子上，七千年裡坐過 ${L.filter((q) => q.a < 2990 && [0, own].includes(f.w.own(c, Math.max(-4000, q.a)))).length} 個人。點年份，把整個世界轉過去。`)); const t = el('table', 'fcmp hrp'), hd = el('tr'); for (const x of ['從哪一年', '規矩', '幾位', '平均坐幾年', '出事']) hd.append(el('th', '', x)); const th = el('thead'); th.append(hd); const tb = el('tbody');
    seg.forEach(([a, k, b, o]) => { if (!k) { const w = el('tr'), n = el('td', '', `都城歸${window.__map.pname(o, a)}管`); n.colSpan = 4; w.append(el('td', '', window.__map.yname(a)), n); if (!u.role || a <= y) tb.append(w); return; } const T = f.tally(c, a, b - 1), w = el('tr'); if (!T.n || (u.role && a > y)) return; const bad = (T['h.fight'] || 0) + (T['h.coup'] || 0) + (T['h.war'] || 0), n = el('td'), g = el('button', 'ln', window.__map.yname(a)); g.type = 'button'; g.onclick = () => { S.part = 'rule'; window.__map.jump(c, Math.min(b - 5, a + 15)); }; if (y >= a && y < b) w.className = 'on'; n.append(g); w.append(n, el('td', '', `${CNF[f.F.set[k].form]}：${f.F.set[k].n}`), el('td', '', String(T.n)), el('td', '', String(Math.round(T.yr / T.n))), el('td', '', `${Math.round((bad * 100) / T.n)}%`)); tb.append(w); });
    t.append(th, tb); const sc = el('div', 'tw'); sc.append(t); out.push(sc, el('p', 'hint', '「出事」是爭位、手下換人，或朝代垮了以後大家搶的那幾次，占全部的多少。')); return out;
  }
  /** 大國爭位、換人的那幾次，列進「大事」。一國一國慢慢算，算完再通知 */
  let BIG = null, busy = 0;
  function big(done) {
    if (BIG) return BIG; const f = core(); if (!f || busy) return null; busy = 1; const O = [], R = Object.entries(f.w.H.pol), n9 = {}, n = (r, y) => (n9[f.w.q(y)] ??= (() => { const o = {}; for (let i = 0; i < f.w.n; i++) { const v = f.w.own(i, y); o[v] = (o[v] || 0) + 1; } return o; })())[r] || 0;
    const step = () => { const q = R.shift(); if (!q) { BIG = O.sort((a, b) => a.y - b.y); done?.(); return; } const r = +q[0], c = q[1].cap - 1; for (const p of f.chain(c)) if ((p.how === 'fight' || p.how === 'coup') && p.a > -3990 && p.a < 2990 && f.w.own(c, p.a) === r && n(r, p.a) >= 30) O.push({ y: p.a, r, c, t: `${window.__map.pname(r, p.a)}${p.how === 'fight' ? '爭位' : p.reg ? '換上一個小孩' : '主君被手下換掉'}` }); setTimeout(step, 90); };
    setTimeout(step, 2500); return null;
  }
  /** 縣視窗「生死」頁：這一家的位子和家當給誰 */
  function house(c, y, so, rank, form, era) { const f = core(); if (!f) { load().catch(() => {}); return null; } const k = f.by[form + '|' + era]; if (!k) return null; const R = f.F.set[k]; return { R, row: rank === 5 ? null : R.l[rank < 1 ? 'dep' : rank >= 4 && so !== 'tribe' ? 'gov' : 'house'], house: R.l.house }; }
  /** 給「活一輩子」：每一種社會、每一個時代，一家之主走了怎麼交 */
  function homes(c, y) {
    const f = core(), T = window.Fate?.core(); if (!f || !T) return null; const o = {}, F0 = f.w.form(c, Math.max(-4000, Math.min(2989, y))), O = ['stone', 'iron'];
    for (const so of ['forage', 'tribe', 'herd', 'farm', 'town']) for (const e of Object.keys(CNE)) { const form = { forage: 'band', tribe: 'tribe', herd: 'nomad' }[so] || (F0 === 'band' ? 'tribe' : F0 === 'nomad' ? (O.includes(e) ? 'tribe' : e === 'now' ? 'nation' : 'kingdom') : F0), R = f.F.set[f.by[form + '|' + e]]; (o[so] ??= {})[e] = { house: R.l.house, dep: R.l.dep }; }
    return o;
  }
  /** 給「誰說了算」和「活一輩子」：這裡的接班規矩 */
  const pack = (c, y) => { const f = core(); if (!f) return null; const k = f.key(c, Math.max(-4000, Math.min(2989, y))); return k; };
  return { S, load, core, line, info, tab, tag, say, rel, HOW, END, house, homes, big, pack, bar };
})();
