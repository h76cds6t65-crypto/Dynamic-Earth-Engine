/* 縣視窗的「生死」頁、國家視窗的國喪。規則在 farewell_core.js，文字在 farewell.json，這裡只負責說明和畫。 */
window.Fate = (() => {
  'use strict';
  const S = { r: null, F: null, wait: null, so: null, cls: '', part: 'send', y: 0 };
  const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; };
  const A = () => window.__map, J = () => window.Live?.J;
  const big = (v) => (v >= 1e8 ? +(v / 1e8).toPrecision(2) + ' 億' : v >= 1e4 ? +(v / 1e4).toPrecision(2) + ' 萬' : v >= 1000 ? (Math.round(v / 100) * 100).toLocaleString('en-US') : String(Math.round(v)));
  const nu = (v, u) => { const t = big(v); return /[萬億]$/.test(t) ? t + u : `${t} ${u}`; };
  /** 規矩的文字要用到才讀 */
  function load() { return (S.wait ??= fetch('farewell.json').then((r) => r.json()).then((F) => (S.F = F)).catch((e) => { S.wait = null; throw e; })); }
  function core() { const j = J(); if (!j || !S.F) return null; if (S.r?.w !== j) S.r = new FarewellCore.Farewell(j, S.F); return S.r; }
  const SO = { '': '當家的', town: '城裡', farm: '種田的', herd: '放牧的', tribe: '部落', forage: '採集的' }, SOK = ['', 'town', 'farm', 'herd', 'tribe', 'forage'];

  /* ---------- 圖：葬在哪裡 ---------- */
  const ART = {
    cairn: (g) => `${g(0)}<g fill="#a59c8c" stroke="#5e564a">${[[196, 74, 15], [220, 76, 13], [178, 78, 11], [206, 64, 12], [240, 80, 9]].map(([x, y, r]) => `<ellipse cx="${x}" cy="${y}" rx="${r}" ry="${r * 0.7}"/>`).join('')}</g><path d="M300 78l22-34 22 34M322 44l-5-8m5 8 5-8" fill="#9a7448" stroke="#5a3f22"/>`,
    house: (g) => `${g(0)}<path d="M150 50 210 20l60 30v34H150z" fill="#c79d62" stroke="#5a3f22"/><path d="M142 53 210 18l68 35" fill="none" stroke="#6b4a26" stroke-width="5"/><path d="M194 84V60h30v24" fill="#4a3018"/><rect x="176" y="88" width="68" height="16" fill="#8d8a80" stroke="#4d4a42"/><path d="M190 100q18-10 40 0" stroke="#e9dcc0" fill="none" stroke-width="3"/>`,
    jar: (g) => `${g(0)}<g fill="#b0683a" stroke="#5e2f14">${[170, 205, 240].map((x) => `<path d="M${x - 9} 60q-8 12 1 24h16q9-12 1-24z"/><path d="M${x - 11} 59h22" stroke-width="4"/>`).join('')}</g><path d="M270 84l30-26 34 26" fill="#8aa06a" stroke="none"/>`,
    row: (g) => `${g(0)}<g fill="#c9bfa6" stroke="#6b6350">${[0, 1, 2, 3, 4, 5, 6, 7].map((i) => `<rect x="${112 + i * 28}" y="${62}" width="13" height="20" rx="1"/>`).join('')}</g>`,
    tower: (g) => `${g(0)}<path d="M186 84V34l24-16 24 16v50z" fill="#e4d9c2" stroke="#6b6350"/><g fill="#9b8f78">${[0, 1, 2].flatMap((r) => [0, 1, 2].map((c) => `<rect x="${193 + c * 12}" y="${40 + r * 14}" width="9" height="10"/>`)).join('')}</g><path d="M130 84q6-26 18-26t18 26" fill="#7f9a5c"/><path d="M256 84q6-30 20-30t20 30" fill="#7f9a5c"/>`,
    mound: (g) => `${g(0)}<path d="M138 84q18-44 72-44t72 44z" fill="#93a062" stroke="#5c6a36"/><path d="M200 84V66h20v18" fill="#d8ccb0" stroke="#6b6350"/><path d="M310 84V56m0 0q-16-4-12-18 12-10 24 0 4 14-12 18" fill="#5f7d42" stroke="#4a3a20"/>`,
    none: (g) => `${g(0)}<g stroke="#8a9a52" stroke-width="2" fill="none">${Array.from({ length: 26 }, (_, i) => `<path d="M${96 + i * 9} 84q${(i % 3) - 1} -8 ${(i % 5) - 2} -${9 + (i % 4) * 3}"/>`).join('')}</g><g fill="#6b4a2c"><path d="M250 80v-9q0-5 6-5h16l6-6 6 3-3 4-4 1v12h-3v-8h-14v8h-3v-8l-4-2v10z"/></g>`,
    church: (g) => `${g(0)}<path d="M196 84V52l22-14 22 14v32z" fill="#d9cdb2" stroke="#6b6350"/><path d="M170 84V30l12-18 12 18v54z" fill="#cfc2a4" stroke="#6b6350"/><path d="M213 84V68q5-7 10 0v16" fill="#5a4a34"/><g fill="#b9ae96" stroke="#6b6350">${[262, 282, 302, 130, 148].map((x) => `<path d="M${x} 84V72q5-6 10 0v12z"/>`).join('')}</g>`,
    stele: (g) => `${g(0)}<path d="M60 92h300" stroke="#b59c68" stroke-width="6"/><g fill="#ddd2ba" stroke="#6b6350"><path d="M190 84V38q15-12 30 0v46z"/><path d="M250 84V54h16v30zM150 84V56l9-6 9 6v28z"/></g><g stroke="#8a7f68"><path d="M196 52h18M196 60h18M196 68h12"/></g>`,
    stone: (g) => `${g(0)}<g fill="#f2efe6" stroke="#8b8676">${[140, 176, 212, 248, 284].map((x) => `<path d="M${x} 84v-13q6-6 12 0v13z"/>`).join('')}</g>`,
    sky: (g) => `<path d="M0 100 90 58l50 18 62-46 70 40 60-22 88 52v20H0z" fill="#8f8a78"/><path d="M172 46h60l6 8h-72z" fill="#cbbfa3" stroke="#6b6350"/><path d="M240 50V26m0 2 34 10m-34-6 30 16" stroke="#7a5230" fill="none"/><g fill="#c8443a"><path d="M248 30l8 2-3 6z"/></g><g fill="#3d7fa6"><path d="M260 34l8 2-3 6z"/></g><path d="M300 20q6-6 12 0 6-6 12 0M330 34q5-5 10 0 5-5 10 0" stroke="#3a342a" fill="none"/>`,
    cliff: (g) => `<path d="M120 0h190l-14 24 10 26-16 24 6 36H120z" fill="#a59678" stroke="#6b6350"/><path d="M0 98h420v14H0z" fill="#7fb2c0"/><g stroke="#4a3018"><path d="M150 40h50M170 66h50" stroke-width="3"/><path d="M146 32q29 14 58 0l-6 8h-46zM166 58q29 14 58 0l-6 8h-46z" fill="#8b5a2c"/></g>`,
    tree: (g) => `${g(0)}<g>${[150, 210, 276].map((x, i) => `<path d="M${x} 84V52" stroke="#6b4a2c" stroke-width="5"/><circle cx="${x}" cy="${42 - i * 2}" r="${18 + i * 2}" fill="#6f9152"/>`).join('')}</g><rect x="222" y="74" width="12" height="7" fill="#e9dfc6" stroke="#6b6350"/>`,
  };
  const art = (k) => `<svg class="fart" viewBox="0 0 420 112" role="img" aria-label="葬的地方">${`<rect width="420" height="112" fill="#d9e2d6"/><path d="M0 62q70-22 140-6t150-6 130 4v60H0z" fill="#b9c6a4"/>`}${(ART[k] || ART.mound)(() => '<path d="M0 84h420v28H0z" fill="#a98d5c"/><path d="M0 84h420" stroke="#6d7f43" stroke-width="3"/>')}</svg>`;

  /* ---------- 一百個出生的孩子 ---------- */
  function hundred(L) {
    const a = Math.round(L[0] / 10), b = Math.round(L[1] / 10) - a, s = [], one = (x, y, k) => `<g transform="translate(${x} ${y})" class="h${k}"><circle cx="5" cy="${k ? 5 : 8}" r="${k ? 2.6 : 2.2}"/><path d="${k === 2 ? 'M1.500 9h7l1 7H7l-.5 6h-3L3 16H.5z' : k === 1 ? 'M2 9h6l.8 5H6.800l-.4 5H3.600l-.4-5H1.200z' : 'M2 11.500q3-1.500 6 0l-.8 5q-2.200 1.500-4.400 0z'}"/></g>`;
    for (let i = 0; i < 100; i++) s.push(one((i % 25) * 16.600 + 4, Math.floor(i / 25) * 26 + 3, i < a ? 0 : i < a + b ? 1 : 2));
    const d = el('div', 'hund'); d.innerHTML = `<svg viewBox="0 0 420 108" role="img" aria-label="一百個孩子裡，${a} 個不滿一歲就走，${b} 個沒長到十五歲，${100 - a - b} 個長大">${s.join('')}</svg><p><span class="h0"><i></i>不滿一歲就走 ${a}</span><span class="h1"><i></i>沒長到十五歲 ${b}</span><span class="h2"><i></i>長大 ${100 - a - b}</span></p>`; return d;
  }
  const long = (d) => (d >= 700 ? `${+(d / 365).toFixed(1)} 年` : d >= 360 ? '一年' : d >= 60 ? `${Math.round(d / 30)} 個月` : `${d} 天`), work = (g) => (g >= 3e5 ? `${nu(g, '個工')}，等於 ${nu(Math.ceil(g / 300), '人')}做一年` : g > 600 ? `${nu(g, '個工')}，一個大人要做 ${big(g / 300)} 年` : `${g} 個工，一個大人做 ${g} 天`);
  const USE = { '-1': ['反而害命', 'bad'], 0: ['沒有用', 'no'], 1: ['有一點用', 'u1'], 2: ['有用', 'u2'], 3: ['很有用', 'u3'] }, CN = { baby: '不滿一歲', child: '孩子', birth: '生孩子的媽媽', plague: '瘟疫', war: '打仗', away: '死在外地', flood: '水災地震', old: '老了' };
  const when = (d, r) => (d < 0 ? '走之前' : d === 0 ? '當天' : d >= 360 ? `${Math.round(d / 365)} 年後` : `第 ${d} 天`);

  function tab(c, y, u) {
    const f = core(); if (!f) { load().then(u.redo, () => {}); return [el('p', '', '正在翻開這裡的規矩，等一下。')]; }
    const a = A(), Y = Math.max(-4000, Math.min(2989, y)), H = f.houses(c, Y), w = f.w, box = [], T = f.toll(c, Y, Math.round(a.folks(c, Y)), Math.round(a.folks(c, Math.min(2989, Y + 10)))), e = w.era(c, Y);
    const pc = (v) => Math.round((v * 100) / Math.max(1, T.dead));
    box.push(el('p', 'say', `${a.yname(Y)}，這裡一年大約出生 ${nu(T.born, '人')}，過世 ${nu(T.dead, '人')}。${pc(T.baby + T.kid) >= 3 ? `過世的人裡，每 100 個有 ${pc(T.baby)} 個不滿一歲，${pc(T.kid)} 個還沒長大。` : '孩子過世已經很少見，走的多半是老人。'}`));
    // 哪一種人家
    const so = SOK.filter((k) => H.some((h) => h[0] === k)); if (!so.includes(S.so) || (!S.cls && S.so)) { const m = H.filter((h) => h[0]).sort((p, q) => q[4] - p[4])[0]; S.so = m[0]; S.cls = m[1]; }
    let h = H.find((x) => x[0] === S.so && x[1] === S.cls) || H.filter((x) => x[0] === S.so).sort((p, q) => q[4] - p[4])[0]; S.cls = h[1];
    box.push(u.h4('生在哪一種人家', '點了換一家'), u.pills(so.map((k) => [k, SO[k]]), S.so, (k) => { S.so = k; S.cls = (H.filter((x) => x[0] === k).sort((p, q) => q[4] - p[4])[0] || [])[1] ?? ''; u.redo(); }));
    const cl = H.filter((x) => x[0] === S.so).sort((p, q) => q[3] - p[3]); if (cl.length > 1) box.push(u.pills(cl.map((x) => [x[1], x[2]]), S.cls, (k) => { S.cls = k; u.redo(); }));
    const L = f.life(h[0], e, h[1]); box.push(hundred(L), el('p', 'hint', `長大的人，十五歲以後平均再活 ${Math.round(L[2] / 10)} 年。${L[3] >= 5 ? `媽媽每生 1,000 次，大約有 ${Math.round(L[3] / 10)} 次沒有走出產房。` : '生產過世的媽媽已經非常少。'}`));
    box.push(u.pills([['born', '出生'], ['keep', '怎麼防'], ['send', '怎麼送'], ['heir', '留給誰'], ['how', '走法不同時'], ['past', '從前和以後']], S.part, (k) => { S.part = k; u.redo(); }));
    const r = f.rite(c, Y, h[0], h[3]);
    if (S.part === 'born') box.push(u.kv([['誰來接生', r.birth[0]], ['什麼時候取名', r.birth[1]], ['怎麼慶祝', r.birth[2]]]), el('p', 'hint', '出生和過世的規矩是一對的：取名越晚的地方，多半是孩子越難留住的地方。'));
    else if (S.part === 'keep') box.push(...keep(f, c, Y, h, u));
    else if (S.part === 'send') box.push(...send(f, c, Y, h, r, H, u));
    else if (S.part === 'heir') box.push(...heir(f, c, Y, h, u));
    else if (S.part === 'how') { const l = el('dl', 'kv fhow'); for (const [k, t] of f.causes(c, Y, h[0])) l.append(el('dt', '', CN[k]), el('dd', '', t)); box.push(l); }
    else box.push(...past(f, c, Y, h, u));
    box.push(source(f, r)); return box;
  }
  /** 走了以後，位子和家當給誰。規矩和國家視窗的「交接」同一份 */
  function heir(f, c, y, h, u) {
    const e = f.w.era(c, y), H = window.Succ?.core(); if (!H) { window.Succ?.load().then(u.redo, () => {}); return [el('p', '', '正在翻開這裡的規矩，等一下。')]; }
    const form = h[0] ? f.form(c, y, h[0]) : f.w.form(c, y), R = H.F.set[H.by[form + '|' + e]], out = [], o = f.w.own(c, y), card = ([a, t]) => { const d = el('div', 'hrl'), i = el('i'); i.style.background = '#4f7a5a'; d.append(i, el('small', '', '怎麼交'), el('b', '', a), el('span', '', t + '。')); return d; };
    if (!h[0]) out.push(el('p', 'say', `這裡的規矩叫「${R.n}」。能接的是：${R.t[0]}。`), u.kv([['誰決定', R.t[1]], ['接的人還小', R.t[2]], ['沒接到的人', R.t[3]]]), ...(o ? [u.act([['看這一國怎麼交接', () => { window.Succ.S.part = 'now'; window.Shell.realm(o, 'heir'); }, 'on']])] : []));
    else { const k = h[3] < 1 ? 'dep' : 'house'; out.push(el('p', 'say', h[3] < 1 ? '自己沒有家當可以留。主人走了，換的是主人。' : '一家之主走了，屋子、田、牲口和祖先的牌位，要有人接。'), card(R.l[k])); if (h[1] === 'official') out.push(el('p', 'hint', '他的官位不在家當裡，傳不下去：'), card(R.l.gov)); if (['lord', 'chief', 'head'].includes(h[1]) && form !== 'dynasty' && form !== 'nation') out.push(el('p', 'hint', '他管的地方和人，照這一條：'), card(R.l.gov)); if (h[3] > 0 && R.l.dep && ['lord', 'owner', 'merchant', 'official', 'chief'].includes(h[1])) out.push(el('p', 'hint', '跟著他的人：'), card(R.l.dep)); }
    out.push(el('p', 'hint', `交接的規矩參考${R.like}。`)); return out;
  }
  function source(f, r) {
    const d = el('details', 'fsrc'), G = { h: '這一家的做法查到出處。', m: '這一家的做法照一般歷史知識寫，這次沒有逐條查證。', g: '這一家的做法是遊戲設計。' }; d.append(el('summary', '', `參考：${r.like}`)); const p = el('p', '', G[r.src] + '這個世界的人和國家都是虛構的。'); d.append(p);
    const l = el('ul'); for (const k of r.ref) { const [n, h] = f.F.ref[k], i = el('li'); if (h) { const x = el('a', '', n); x.href = h; x.target = '_blank'; x.rel = 'noopener'; i.append(x); } else i.textContent = n; l.append(i); } d.append(l); return d;
  }
  function keep(f, c, y, h, u) {
    const G = Object.fromEntries(f.F.guard.map((g) => [g.k, g])), O = f.guards(c, y, h[0], h[3]).map(([k, v]) => [G[k], v]).sort((p, q) => q[0].v - p[0].v), out = [], list = (L) => { const l = el('ul', 'fgd'); for (const [g] of L) { const i = el('li'), [n, k] = USE[g.v]; i.append(el('b', '', g.n), el('em', k, n), el('span', '', `防${g.of}，靠${g.by}`), el('p', '', g.t)); l.append(i); } return l; };
    const ok = O.filter((x) => x[1] === 2), no = O.filter((x) => x[1] === 1), poor = O.filter((x) => !x[1]);
    out.push(u.h4('這一家用得到的', `${ok.length} 樣`), list(ok)); if (no.length) out.push(u.h4('這裡有，可是輪不到這一家', `${no.length} 樣`), list(no)); if (poor.length) out.push(el('p', 'hint', `給更窮的人家準備的：${poor.map((x) => x[0].n).join('、')}。`));
    const R = window.Roadway?.core?.(); if (R) { const q = R.county(c, y).l, g = q.filter((x) => (x.k > 1 && x.st >= 2) || x.r || x.cn >= 200); out.push(el('p', 'hint', g.length ? `荒年的時候，外地的糧進得來：有 ${g.length} 條路或水路還通。` : q.some((x) => x.k > 1) ? '荒年的時候，外地的糧進不來：通到外面的路都壞了。' : '荒年的時候，外地的糧進不來：這裡還沒有車走得了的路。')); }
    return out;
  }
  function send(f, c, y, h, r, H, u) {
    const out = [], a = el('div'); a.innerHTML = art(r.yard); out.push(a.firstChild, el('p', 'say', r.tale + '。')); if (r.turn) out.push(el('p', 'fturn', r.turn + '。'));
    out.push(['house', 'none'].includes(r.yard) ? el('p', 'hint', r.yard === 'house' ? '葬在屋裡，外面看不到墓地。' : '沒有留下記號，沒有人找得到。') : u.act([['走進 3D，跟著送一程', () => window.Live.go('tile', { c, y, fate: [h[0], h[1]] }), 'on']])); out.push(u.kv([['第幾天下葬', `第 ${r.day} 天`], ['守喪', r.mourn ? long(r.mourn) : '沒有守喪的日子'], ['花費', work(r.cost)], ['來送的人', nu(r.men, '人')], ['怎麼整理', r.body], ['葬在哪裡', r.at], ['留下記號', r.mark], ['帶什麼走', r.bring]]));
    out.push(u.h4('一步一步', r.n)); const l = el('ol', 'fstep'); let p = null; for (const [d, n, t] of r.steps) { const i = el('li'); const w = when(d, r); i.append(el('i', '', w === p ? '' : w), el('b', '', n), el('span', '', t)); p = w; l.append(i); } out.push(l);
    // 同一個時候，別的人家
    out.push(u.h4('同一個時候，別的人家')); const t = el('table', 'fcmp'), hd = el('tr'); for (const x of ['人家', '下葬', '守喪', '花費', '葬在哪裡']) hd.append(el('th', '', x)); const th = el('thead'); th.append(hd); const tb = el('tbody'); const seen = new Set();
    for (const x of [...H].sort((p, q) => q[3] - p[3])) { const v = f.rite(c, y, x[0], x[3]), k = v.k + x[3]; if (seen.has(k)) continue; seen.add(k); const w = el('tr'); if (x[0] === h[0] && x[1] === h[1]) w.className = 'on'; const n = el('td'), b = el('button', 'ln', x[0] ? x[2] : '當家的'); b.type = 'button'; b.onclick = () => { S.so = x[0]; S.cls = x[1]; u.redo(); }; n.append(b, el('small', '', SO[x[0]] === '當家的' ? '' : SO[x[0]])); w.append(n, el('td', '', `第 ${v.day} 天`), el('td', '', v.mourn ? long(v.mourn) : '沒有'), el('td', '', nu(v.cost, '工')), el('td', '', v.at)); tb.append(w); } t.append(th, tb); out.push(t); return out;
  }
  /** 同一種人家，七千年裡怎麼變 */
  function past(f, c, y, h, u) {
    const out = [], L = []; let p = null;
    for (let i = -3990; i < 2990; i += 30) { const H = f.houses(c, i), m = H.filter((x) => (h[0] ? x[0] === h[0] : !x[0]) && x[3] === h[3])[0] || (h[0] ? H.filter((x) => x[0] && Math.abs(x[3] - h[3]) < 2).sort((x, z) => (x[0] === h[0] ? -1 : 0) - (z[0] === h[0] ? -1 : 0) || Math.abs(x[3] - h[3]) - Math.abs(z[3] - h[3]) || z[4] - x[4])[0] : null); if (!m) { if (p) { p = null; L.push([i, null]); } continue; } const v = f.rite(c, i, m[0], m[3]), k = v.k + v.at; if (p !== k) { p = k; L.push([i, v, m]); } }
    out.push(el('p', 'hint', `同樣是${h[0] ? `「${h[2]}」這樣的人家` : '當家的那一家'}，在這裡，七千年換過 ${L.filter((x) => x[1]).length} 次送人的規矩。點年份，把整個世界轉過去。`)); const l = el('ol', 'fpast');
    for (let i = 0; i < L.length; i++) { const [Y, v, m] = L[i], n = L[i + 1]?.[0] ?? 2990, w = el('li', y >= Y && y < n ? 'on' : ''), b = el('button', 'ln', A().yname(Y)); b.type = 'button'; b.onclick = () => { S.part = 'send'; if (m) { S.so = m[0]; S.cls = m[1]; } A().jump(c, Y + 15); A().goP(c, A().cam.s); }; w.append(b); if (v) w.append(el('b', '', v.n), el('span', '', `第 ${v.day} 天下葬。${v.at}`)); else w.append(el('b', '', '沒有當家的'), el('span', '', '這時候不屬於哪一國。')); l.append(w); } out.push(l); return out;
  }
  /* ---------- 國家視窗 ---------- */
  function crown(c, y, u) {
    const f = core(); if (!f) { load().then(u.redo, () => {}); return []; } const Y = Math.max(-4000, Math.min(2989, y)); if (!f.w.own(c, Y)) return []; const r = f.rite(c, Y, '', 5);
    return [u.h4('當家的人走了以後', r.n), el('p', 'say', `第 ${r.day} 天下葬，守喪${r.mourn ? long(r.mourn) : '沒有定'}。${r.at}。${r.tale}。`), el('p', 'hint', `花費 ${work(r.cost)}。`)];
  }
  /** 給 3D：這種人家的一場送葬長什麼樣子。so 不給就用這裡最多的那一種 */
  function scene(c, y, so, cls) {
    const f = core(); if (!f) return null; const Y = Math.max(-4000, Math.min(2989, y)), H = f.houses(c, Y), h = H.find((x) => x[0] === so && x[1] === cls) || H.filter((x) => x[0]).sort((p, q) => q[4] - p[4])[0], r = f.rite(c, Y, h[0], h[3]), [form, era] = r.k.split('.'), k = h[3], late = era === 'now' || era === 'clean', cloth = ['stone', 'sky'].includes(r.yard);
    const robe = r.k === 'band.old' || r.k === 'nomad.old' || r.k === 'tribe.stone' ? 'hide' : era === 'now' || (late && ['city', 'kingdom', 'nation'].includes(form)) ? 'black' : form === 'tribe' || form === 'band' || (era === 'song' && ['city', 'kingdom'].includes(form)) ? 'plain' : 'white';
    const cof = cloth ? 'mat' : era === 'now' && ['tower', 'tree'].includes(r.yard) ? 'urn' : late ? (k > 2 ? 'lacq' : 'box') : k < 2 || ['cairn', 'house'].includes(r.yard) || r.k === 'nomad.old' || r.k === 'tribe.iron' ? 'mat' : k > 2 ? 'lacq' : 'box', c1 = { mat: cloth ? '#ebe6d9' : robe === 'hide' ? '#7f6240' : '#b99f6c', box: '#7d5735', lacq: form === 'dynasty' || form === 'kingdom' ? '#5e2018' : '#2f211a', urn: '#dcd6c6' }[cof];
    return { so: h[0], cls: h[1], who: h[0] ? h[2] : '當家的人', line: `${h[0] ? h[2] : '當家的人'}，第 ${r.day} 天下葬。${r.at}。`, men: r.men, cof, c: c1, top: !late && !cloth && k > 2 && ['dynasty', 'kingdom'].includes(form) ? (k > 4 ? '#c2932f' : '#2f5d6b') : null, car: cof === 'urn' || cloth ? '' : era === 'now' ? 'hearse' : era === 'clean' && k > 2 && ['city', 'kingdom', 'nation'].includes(form) ? 'wagon' : '', robe, bow: (form === 'dynasty' || (form === 'kingdom' && !late && era !== 'song')) && !cloth, yard: r.yard, say: [`${h[0] ? h[2] : '當家的人'}走了，今天是第 ${r.day} 天。送的人從大路過來。`, r.tale + '。', `到了。葬在：${r.at}。`, `${/^沒有/.test(r.mark) ? '不留記號' : `留下：${r.mark}`}。${/^沒有/.test(r.bring) ? '' : `帶走：${r.bring}。`}`, r.mourn ? `大家往回走。接下來守喪 ${long(r.mourn)}。` : '大家往回走。明天照常上工。'] };
  }
  /** 給「活一輩子」：這裡每一種人家怎麼送人。步驟只留幾個，畫面放得下 */
  function pack(c, y) {
    const f = core(); if (!f) return null; const Y = Math.max(-4000, Math.min(2989, y)), o = {}, few = (l) => (l.length <= 6 ? l : [...l.filter((x) => x[0] >= 0).slice(0, 4), ...l.filter((x) => x[0] >= 0).slice(4).filter((x, i, a) => i === a.length - 1 || /下葬|火化|入土|出殯|告別/.test(x[1]))].slice(0, 6));
    for (const [so, cls, , r] of f.houses(c, Y)) if (so) { const v = f.rite(c, Y, so, r); o[`${so}.${cls}`] = { n: v.n, day: v.day, mourn: v.mourn, men: v.men, body: v.body, at: v.at, mark: v.mark, bring: v.bring, turn: v.turn, steps: few(v.steps), cs: Object.fromEntries(f.causes(c, Y, so).map((x) => [x[0], x[1]])) }; }
    return o;
  }
  return { S, load, core, tab, crown, art, long, nu, pack, scene };
})();
