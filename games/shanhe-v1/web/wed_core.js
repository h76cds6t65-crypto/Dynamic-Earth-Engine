/* 婚姻：說親、議聘、成禮、婚後、分開、守寡。逐函式對應 src/wed_candidate.py，兩邊狀態雜湊必須相同。 */
(function (root) {
'use strict';
root.WedCore = function (S, V) {
const { roll, need, clamp, note, hist, up, yr, here, alive, kids, sibs, home, cl, soc, person, adult, bring, mate, founder, cmp, own } = S, D = (a, b) => Math.floor(a / b), keys = Object.keys; let X = null;
const RICH = ['lord', 'official', 'merchant', 'chief', 'head'], POOR = ['tenant', 'labor', 'hand', 'low', 'bond'], PAIR = { 'hard.kind': -8, 'hard.stub': -8, 'bold.wary': -5, 'merry.quiet': 5, 'curi.quiet': 4, 'bold.curi': 5, 'kind.merry': 6, 'kind.quiet': 5, 'kind.wary': 4 }, best = a => Math.max(...Object.values(a.sk));

// ---------- 說親 ----------
const rank = (s, c) => S.CHAIN[s.so].indexOf(c), on = s => !!s.wd.way, suits = (x, y) => x === y ? 6 : PAIR[[x, y].sort().join('.')] || 0;
function wayOf(s, p) { const a = s.p[p], k = X.map[s.so][s.era][s.cls]; if ((a.last || a.ex) && ['farm', 'town'].includes(s.so) && s.era !== 'stone' && s.era !== 'now' && k !== 'given') return 'again'; if (k === 'trade' && s.so === 'farm' && (a.ed >= 1 || p !== s.who && roll(s, 100, 'mod', p) < 40)) return 'civil'; return k; }
function cand(s, p, tag, skip = []) {
  const c = mate(s, s.p[p].sx, yr(s, p), tag, skip), r = roll(s, 100, 'mhid', tag); let h = r < 58 ? '' : r < 66 ? 'ill' : r < 74 ? 'owe' : r < 83 ? 'heart' : r < 92 ? 'temper' : 'age'; if (h === 'age' && c.y > 56) h = '';
  Object.assign(c, { hid: h, bro: +(roll(s, 100, 'mbro', tag) < 60), say: Math.min(95, c.v + roll(s, 15, 'msay', tag)), ts: c.tr }); if (h === 'temper') { c.tr = 'hard'; c.ts = 'stub'; } return c;
}
function start(s, p) {
  const me = +(p === s.who), k = wayOf(s, p), w = X.way[k], c = []; for (let j = 0; j < w.n; j++) c.push(cand(s, p, `${s.t}-${p}-${j}`, c.map(z => z.nm)));
  s.wd = { p, me, way: k, steps: [...(me ? w.steps : w.sub)], n: 0, c, q: -1, off: [], a: 60, h: 0, o: 0, f: 50, s: 45, ml: 50, ask: 0, paid: 0, dw: 0, land: 0, owe: 0, sv: k === 'camp' && s.p[p].sx === 'f' ? 0 : w.sv, live: w.live, met: w.own, tru: 0, dig: 0, mo: 0, keep: 0, kid: 0, lent: 0 }; s.seen[`${p}.wd`] = s.t; if (me) delete s.flag.alone;
  note(s, 'wdgo', p, { way: k }); if (k === 'given') pick(s, 0);
}
const step = s => s.wd.steps[s.wd.n];
function price(s, c) { const z = s.wd, W = X.way[z.way].price, a = s.p[z.p], girl = a.sx === 'f', k = girl ? s.cls : c.cls, b = own(W, k) ? W[k] : Math.max(...Object.values(W)); if (!b) return 0; const v = girl ? best(a) : c.say, y = girl ? yr(s, z.p) : c.y; return Math.max(1, D(D(b * (100 + D(v - 55, 2) - (y >= (s.era === 'now' ? 40 : 28) ? 15 : 0)), 100) * [72, 86, 100, 106][s.luck], 100)); }
function pick(s, j) {
  const z = s.wd, c = z.c[j], a = s.p[z.p], g = `${s.t}-${z.p}-${j}`, t = a.tr[0] || 'kind', o = z.met ? 14 : 0; z.q = j;
  let v = 52 + (rank(s, c.cls) - rank(s, s.cls)) * 11 + clamp(D(s.name, 3), -12, 12) + D(best(a) - 45, 5) + roll(s, 11, 'ma', g) - 5; if (S.inks(s) && a.mk.length < 2) v -= 18; if (a.mk.includes('brand')) v -= 12; if (yr(s, z.p) >= (s.era === 'now' ? 40 : 30)) v -= 8; if (s.era === 'song' && a.sx === 'f' && RICH.includes(s.cls) && !a.sc.includes('feet')) v -= 8;
  z.a = z.way === 'given' ? 70 : clamp(v, 5, 95); z.h = clamp(30 + roll(s, 31, 'mh', g) + suits(t, c.tr) + o, 0, 100); z.o = clamp(30 + roll(s, 31, 'mo2', g) + suits(t, c.tr) + o - (c.hid === 'heart' ? 24 : 0), 0, 100); z.ask = price(s, c);
}
function end(s, how) { const z = s.wd; note(s, 'wdend', z.p, { how, x: z.q >= 0 ? z.c[z.q].nm : '', me: z.me, way: z.way }); s.wd = {}; }
function back(s, how) {
  const z = s.wd, nm = z.c[z.q].nm; z.off.push(z.q); if (z.way === 'given') { z.c.push(cand(s, z.p, `${s.t}-${z.p}-g${z.c.length}`, z.c.map(c => c.nm))); note(s, 'wdback', z.p, { how, x: nm }); pick(s, z.c.length - 1); z.n = 0; return; }
  if (z.off.length >= z.c.length || z.paid) { end(s, how); return; } note(s, 'wdback', z.p, { how, x: nm }); Object.assign(z, { n: 0, q: -1, a: 60, h: 0, o: 0, ask: 0, met: X.way[z.way].own, tru: 0 });
}

// ---------- 一步一步 ----------
const sis = s => { const p = s.wd.p; return sibs(s, p).find(q => here(s, q) && s.p[q].sx === 'f' && yr(s, q) >= 18 && !s.p[q].sp) || ''; };
function test(s, c) {
  const k = c[0], z = s.wd; if (k === 'ws') return s.p[z.p].sx === c[1]; if (k === 'wsub') return z.me === 1 - c[1]; if (k === 'afford') return s.goods >= z.ask; if (k === 'short') return s.goods < z.ask; if (k === 'half') return s.goods * 2 >= z.ask; if (k === 'nobro') return !z.c[z.q].bro; if (k === 'sis') return !!sis(s); if (k === 'dower' || k === 'nodower') return (['farm', 'town'].includes(s.so) && s.era !== 'stone') === (k === 'dower'); if (k === 'rich') return RICH.includes(s.cls) || s.goods >= z.ask;
  const w = s.who, a = s.p[w], m = cur(s); if (k === 'haskid') return kids(s, w).some(q => here(s, q)); if (k === 'hasgirl') return kids(s, w).some(q => here(s, q) && s.p[q].sx === 'f'); if (k === 'son') return cmp(kids(s, w).filter(q => alive(s, q) && s.p[q].sx === 'm').length, c[1], c[2]); if (k === 'homekin') return natal(s, w).length > 0; if (k === 'dwx') return cmp(s.dwx, c[1], c[2]); if (k === 'nat') return +!!s.nat.cls === c[1]; if (k === 'kidself') return ['forage', 'tribe', 'herd'].includes(s.so) || s.era === 'clean' || s.era === 'now';
  if (k === 'widowed') { const l = a.last || ''; return !!l && !a.sp && s.p[l].at === 'dead' && s.t - s.p[l].dt <= c[1]; } if (!m) return false; if (k === 'wseize') return m.way === 'seize'; if (k === 'oweok') return s.goods >= m.owe; if (['lv', 'rs', 'ml', 'dw', 'owe', 'sv'].includes(k)) return cmp(m[k], c[1], c[2]); if (k === 'wyrs') return cmp(D(s.t - m.t, 4), c[1], c[2]); if (k === 'inlaw') { const h = s.p[hus(s, w)]; return !!h.ma && here(s, h.ma); } if (k === 'moved') return a.sx === 'f' && m.live === 'his' && !!s.nat.cls; if (k === 'live') return c.slice(1).includes(m.live); if (k === 'safe') return +!!safe(s) === c[1];
  if (k === 'conc') return +keys(s.p).some(q => (s.p[q].co || null) === hus(s, w) && here(s, q)) === c[1]; if (k === 'due') return m.due === 1; if (k === 'up0') return S.CHAIN[s.so].includes(m.c0) && rank(s, s.cls) < rank(s, m.c0); if (k === 'hid') return m.hid === c[1]; if (k === 'keep') return m.keep === c[1]; throw new Error(k);
}
function opts(s) { const z = s.wd, k = step(s); if (k === 'pick') return [...z.c.map((_, j) => j).filter(j => !z.off.includes(j)).map(j => ({ k: String(j), t: '', e: [] })), ...(z.dig ? [] : [{ k: 'dig', t: '', e: [], g: 's' }]), { k: 'no', t: '', e: [] }]; return X.step[k].opts.filter(o => (o.if || []).every(c => S.test(s, c))); }
function choose(s, k) {
  const z = s.wd, o = opts(s).find(q => q.k === k); need(o, 'BAD_ARGS'); const st = step(s), p = z.p, key = `w${s.t}.${p}.${st}.${z.off.length}`, q = z.q; let r = 1;
  if (st === 'pick') {
    if (k === 'no') { end(s, 'no'); return { st, o: k, r: 1, x: p, q: -1 }; } if (k === 'dig') { z.dig = 1; s.food = Math.max(0, s.food - 6); r = +(roll(s, 100, 'dig', key) < clamp(56 + D(s.p[s.who].sk.talk - 30, 3), 30, 92)); z.tru = r; return { st, o: k, r, x: p, q: -1 }; }
    const tru = z.tru; pick(s, +k); z.tru = tru; z.mo += X.step[st].mo; z.n += 1; s.log.push([s.t, 'wdid', p, { st, o: k, r: 1, x: z.c[+k].nm }]); return { st, o: k, r: 1, x: p, q: +k };
  }
  const rec = { st, o: k, r: 1, x: z.c[q].nm }; s.log.push([s.t, 'wdid', p, rec]); z.mo += X.step[st].mo; z.go = ''; S.apply(s, o.e, '', key); if (own(o, 'p')) { r = +(roll(s, 100, 'wodds', key) < S.odds(s, o)); rec.r = r; S.apply(s, r ? o.ok : o.no, '', key + 'z'); }
  const how = z.go || ''; delete z.go; if (how === 'end') end(s, 'quit'); else if (how === 'back') back(s, 'self'); else if (z.a < 24 && z.way !== 'given' && !z.paid) back(s, 'they');
  if (on(s) && s.wd === z && how !== 'back' && z.q === q) { z.n += 1; if (z.n >= z.steps.length) marry(s); else if (step(s) === 'price' && z.a < 42 && !X.way[z.way].own) back(s, 'they'); } return { st, o: k, r, x: p, q };
}
function prefer(s, pol) {
  const z = s.wd, l = opts(s); if (step(s) === 'pick') { if (pol === 's' && !z.dig) return 'dig'; const f = o => { const c = z.c[+o.k]; return c.say + (c.cls === s.cls ? 14 : 0) - rank(s, c.cls) * (pol === 'r' ? 10 : 0) - (z.tru && c.hid ? 30 : 0); }; return l.filter(o => /^\d+$/.test(o.k)).reduce((a, b) => f(b) > f(a) ? b : a).k; }
  if (step(s) === 'price' && pol === 'c' && l.some(o => o.k === 'join') && roll(s, 100, 'pj', s.t, z.p) < 45) return 'join'; for (const g of [pol, 'c', 's', 'r']) for (const o of l) if (o.g === g) return o.k; return l[0].k;
}
function auto(s, pol = 'c') { let n = 0; while (on(s) && n < 60) { choose(s, prefer(s, pol)); n++; } if (on(s)) end(s, 'no'); }

// ---------- 效果 ----------
function op(s, z, key, x = '') {
  const k = z[0], n = z[z.length - 1], w = s.wd, W = s.who;
  if (k === 'w') { const f = z[1]; w[f] = f === 'dw' || f === 'mo' ? Math.max(0, w[f] + n) : clamp(w[f] + n, 0, 100); } else if (k === 'wmet') w.met = 1; else if (k === 'wtruth') w.tru = 1; else if (k === 'wback' || k === 'wend') w.go = k.slice(1);
  else if (['wpay', 'wloan', 'wpart', 'wkin'].includes(k)) { if (s.p[w.p].sx === 'm' && ['farm', 'town'].includes(s.so) && s.era !== 'stone') { const c = w.c[w.q].cls; w.dw += D(w.ask * (RICH.includes(c) ? 120 : POOR.includes(c) ? 25 : 60), 100); }
    if (k === 'wpay') { w.paid = D(w.ask * n, 100); s.goods = Math.max(0, s.goods - w.paid); } else if (k === 'wloan') { w.lent = Math.max(0, w.ask - s.goods); s.goods = 0; w.paid = w.ask; s.flag.debt = Math.min(9, (s.flag.debt || 0) + 2); } else if (k === 'wpart') { const h = D(w.ask + 1, 2); w.paid = h; w.owe = w.ask - h; s.goods = Math.max(0, s.goods - h); } else if (k === 'wkin') { w.paid = w.ask; s.goods = Math.max(0, s.goods - w.ask); } }
  else if (k === 'wwork') w.sv = clamp(D(w.ask + 4, 5), 1, 5); else if (k === 'wjoin') { w.live = 'hers'; w.ask = 0; w.steps = [...w.steps.slice(0, w.n + 1), 'enter']; } else if (k === 'wswap') { const q = sis(s); s.p[q].at = 'away'; hist(s, q, 'wedout', { way: 'swap' }); note(s, 'wedout', q); }
  else if (k === 'wtake') s.goods += D(w.ask * n, 100); else if (k === 'wdow') w.dw += D(w.ask * n, 100); else if (k === 'wadd') s.goods = Math.max(0, s.goods - D(w.ask * n, 100)); else if (k === 'wland') w.land = 1; else if (k === 'wkeep') w.keep = 1; else if (k === 'wkid') w.kid = 1;
  else if (k === 'wlove') { const c = cand(s, w.p, `${s.t}-${w.p}-love`, w.c.map(q => q.nm)); c.hid = ''; w.c[w.q] = c; Object.assign(w, { h: 78, o: 78, met: 1, tru: 1 }); }
  else { const m = cur(s); if (['lv', 'rs', 'ml'].includes(k)) { if (m) m[k] = clamp(m[k] + n, 0, 100); } else if (k === 'dw' || k === 'owe') { if (m) m[k] = Math.max(0, m[k] + n); } else if (k === 'oweall') { if (m) { s.goods = Math.max(0, s.goods - m.owe); m.owe = 0; } }
    else if (k === 'part') part(s, z[1]); else if (k === 'svend') svend(s, z[1]); else if (k === 'seek') { delete s.flag.alone; if (!s.p[W].sp && !s.over) start(s, W); } else if (k === 'conc') concubine(s, key); else if (k === 'adopt') adopt(s, key); else if (k === 'levir') levir(s, key); else if (k === 'zhao') zhao(s, key); else if (k === 'kidgo') { if (x in s.p && !s.p[x].sp) start(s, x); } else if (k === 'kidfree') free(s, x); else if (k === 'pawn') pawn(s, n); else if (k === 'seize') seize(s, key); else if (k === 'unseize') { part(s, 'back'); kidsIn(s); } else if (k === 'kidsin') kidsIn(s); else throw new Error(k); }
}

// ---------- 成家 ----------
const hus = (s, p) => s.p[p].sx === 'm' ? p : s.p[p].sp, wife = (s, p) => s.p[p].sx === 'f' ? p : s.p[p].sp, of = (s, p) => s.p[p].sp ? s.mr[wife(s, p)] || null : null, cur = s => s.who ? of(s, s.who) : null;
const record = (s, h, w, d) => s.mr[w] = { way: 'plain', t: s.t, lv: 50, rs: 50, ml: 50, dw: 0, land: 0, bp: 0, owe: 0, sv: 0, due: 0, live: 'his', c0: s.cls, keep: 0, mourn: 0, hid: '', old: 1, end: '', te: 0, ...d };
const link = (s, a, b, d) => { s.p[a].sp = b; s.p[b].sp = a; const [h, w] = s.p[a].sx === 'm' ? [a, b] : [b, a]; return record(s, h, w, d); };
function natal(s, p) { const a = s.p[p]; if (![a.ma, a.pa].some(x => x && alive(s, x))) return []; const S2 = sibs(s, p); return keys(s.p).filter(q => s.p[q].at === 'away' && (q === a.ma || q === a.pa || S2.includes(q) && !s.p[q].sp && yr(s, q) < 18)); }
function leaveHome(s, p, cls, kid = 1) { s.nat = { cls: s.cls }; const K = kid ? kids(s, p) : []; for (const x of home(s)) if (x !== p && !K.includes(x)) s.p[x].at = 'away'; s.cls = cls; const c = cl(s); s.food = D(c.food * 7, 10); s.goods = D(c.goods * 7, 10); }
function elders(s, i, y, n, tag) { for (let j = 0; j < n; j++) { const v = clamp(y + 20 + roll(s, 9, 'iny', tag, j), 40, 68), g = adult(s, person(s, 'fm'[j], s.t - 4 * v, V.encode(founder(s, `inlaw-${tag}-${j}`))), v); s.p[i][j ? 'pa' : 'ma'] = g; } }
function marry(s) {
  const z = s.wd; s.wd = {}; const p = z.p, q = { ...z.c[z.q] }, a = s.p[p], h = q.hid; if (h === 'age') q.y += 3; const girl = a.sx === 'f', live = z.live; let move = 0;
  const info = { way: z.way, lv: clamp(D(z.h + z.o, 2) + 6 - (h === 'heart' || h === 'temper' ? 12 : 0), 8, 92), rs: clamp(z.s + Math.min(20, D(z.dw, 3)), 5, 95), ml: clamp(z.ml + D(z.a - 50, 5), 5, 95), dw: z.dw, land: z.land, bp: z.paid, owe: z.owe, sv: z.sv, live, keep: z.keep, hid: h, old: q.old };
  if (!z.me) {
    const first = !kids(s, s.who).some(x => here(s, x) && s.p[x].sp), stay = first && (!girl || live === 'hers' || soc(s).ways !== 'pa') && yr(s, s.who) >= 36;
    if (stay) { const i = bring(s, q); link(s, p, i, { ...info, c0: s.cls }); hist(s, p, 'wed', { x: i, move: 0, way: z.way }); note(s, 'joined', p, { x: i, way: z.way }); } else { a.at = 'away'; a.out = q.nm; hist(s, p, 'wedout', { way: z.way }); note(s, 'wedout', p, { way: z.way, y: q.nm }); }
    up(s, p, 'st', -8); s.name = clamp(s.name + D(z.f - 50, 8), -50, 100); return;
  }
  if (girl && live === 'his' || !girl && live === 'hers') { move = 1; leaveHome(s, p, q.cls, !girl || z.way !== 'again' || z.kid); }
  else if (live === 'own') { const o = sibs(s, p).filter(x => here(s, x) && yr(s, x) >= 10); if (o.length) { const K = kids(s, p); for (const x of home(s)) if (x !== p && !K.includes(x)) s.p[x].at = 'away'; s.food = Math.max(20, D(s.food, 2)); s.goods = D(s.goods * 2, 3); } if (girl && s.so === 'town') s.cls = q.cls; }
  const i = bring(s, q); link(s, p, i, { ...info, c0: s.cls }); a.nx = s.t + 1; hist(s, p, 'wed', { x: i, move, way: z.way }); note(s, 'wed', p, { x: i, move, way: z.way, mo: z.mo }); up(s, p, 'st', -12); delete s.flag.alone;
  if (h === 'ill') up(s, i, 'hp', -28); else if (h === 'owe') s.goods = Math.max(0, s.goods - 5); if (h && !z.tru) note(s, 'truth', i, { h }); if (move) { s.name = D(s.name, 2); elders(s, i, q.y, live === 'hers' ? Math.max(1, q.old) : q.old, i); } s.name = clamp(s.name + D(z.f - 50, 6), -50, 100);
}

// ---------- 婚後 ----------
function safe(s) { const w = s.who, m = cur(s); if (!m) return ''; if (m.mourn) return 'mourn'; if (S.CHAIN[s.so].includes(m.c0) && rank(s, s.cls) < rank(s, m.c0)) return 'poor'; if (s.p[w].sx === 'f' && s.nat.cls && !natal(s, w).length) return 'none'; if (s.p[w].sx === 'm' && !m.old) return 'none'; return ''; }
function year(s) {
  if (s.flag.pawn) { s.flag.pawn -= 1; if (!s.flag.pawn) unpawn(s, 1); } const m = cur(s); if (!m) return; const w = s.who, a = s.p[w], b = s.p[a.sp], t = suits(a.tr[0] || 'kind', b.tr[0] || 'kind'), base = 40 + roll(s, 37, 'fit', hus(s, w), wife(s, w)) + t * 2 - (m.hid === 'heart' || m.hid === 'temper' ? 14 : 0), d = roll(s, 11, 'lvy', s.t) - 5 + D(base - m.lv, 6) - (a.st >= 75 ? 3 : 0); m.lv = clamp(m.lv + d, 0, 100); m.rs = clamp(m.rs + (m.rs < 62 ? 2 : m.rs > 86 ? -1 : 0), 0, 100);
  if (m.lv >= 70) { up(s, w, 'st', -4); up(s, a.sp, 'st', -4); } else if (m.lv < 28) { up(s, w, 'st', 5); up(s, a.sp, 'st', 5); } if (m.land) s.food += 8; if (m.sv > 0) { m.sv -= 1; if (!m.sv) m.due = 1; }
}
function died(s, p) { for (const k of keys(s.mr)) { const m = s.mr[k]; if (m.end) continue; if (k === p || (s.p[k].last || null) === p && !s.p[k].sp) { m.end = 'dead'; m.te = s.t; if (s.who === k) s.dwx = m.dw; } const h = s.p[k].sp; if (h && (p === s.p[h].ma || p === s.p[h].pa) && s.p[p].at === 'dead' && here(s, k)) m.mourn = 1; } }
function bore(s, m, kid) { const r = s.mr[m]; if (r && !r.end) { const boy = s.p[kid].sx === 'm' && ['farm', 'town'].includes(s.so); r.rs = clamp(r.rs + (boy ? 10 : 4), 0, 100); r.lv = clamp(r.lv + 3, 0, 100); } }
function goNatal(s, p) { const N = natal(s, p), c = s.nat.cls || s.cls; for (const x of home(s)) if (x !== p) s.p[x].at = 'away'; for (const x of N) s.p[x].at = 'home'; if (own(S.B.cls[s.so][s.era], c)) s.cls = c; const q = cl(s); s.food = D(q.food * 6, 10); s.goods = D(q.goods * 3, 10); s.nat = {}; }
function part(s, how) {
  const w = s.who, a = s.p[w], o = a.sp; if (how === 'dead') { const dw = s.dwx; goNatal(s, w); s.goods += dw; s.dwx = 0; note(s, 'gohome', w); return; } if (!o) return;
  const m = cur(s), b = s.p[o], moved = !!s.nat.cls; a.sp = b.sp = ''; a.ex = o; b.ex = w; if (m) { m.end = how; m.te = s.t; } hist(s, w, 'part', { x: o, how }); note(s, 'parted', w, { x: o, how }); const dw = m ? m.dw : 0;
  if (how !== 'sold' && moved && (m ? (a.sx === 'f') === (m.live === 'his') : true)) { goNatal(s, w); if (a.sx === 'f') s.goods += dw; }
  else { b.at = 'away'; b.pg = -1; for (const q of kids(s, w)) if (s.so === 'forage' && a.sx === 'm' && here(s, q) && yr(s, q) < 6) s.p[q].at = 'away'; if (b.ma && here(s, b.ma) && b.ma !== a.ma && b.ma !== a.pa && a.sx === 'f' && !moved) for (const q of [b.ma, b.pa]) if (q && here(s, q)) s.p[q].at = 'away'; }
  up(s, w, 'st', 10); s.seen[`${w}.wd`] = s.t;
}
function svend(s, to) {
  const m = cur(s), w = s.who, a = s.p[w]; if (!m) return; m.due = 0; m.sv = 0; const gift = Math.max(2, D(cl(s).goods, 4)); if (to === 'stay' || m.way !== 'elope') { m.lv = clamp(m.lv + 4, 0, 100); return; }
  if (a.sx === 'm') { const keep = [...kids(s, w), w, a.sp], N = natal(s, w); for (const x of home(s)) if (!keep.includes(x)) s.p[x].at = 'away'; for (const x of N) s.p[x].at = 'home'; s.cls = s.nat.cls || s.cls; s.nat = {}; } else { leaveHome(s, w, s.cls); s.p[a.sp].at = 'home'; elders(s, a.sp, yr(s, a.sp), m.old, a.sp); }
  s.goods += gift; m.dw += gift; m.live = 'his'; note(s, 'sentoff', w, { n: gift });
}
function concubine(s, key) { const h = hus(s, s.who); if (!h) return; const i = bring(s, mate(s, 'm', Math.min(30, yr(s, h)), 'co-' + key)), a = s.p[i]; a.b = Math.max(a.b, s.t - 4 * 28); a.co = h; a.nx = s.t + 1; note(s, 'conc', i); }
function adopt(s, key) { const w = s.who, h = hus(s, w), f = wife(s, w), i = person(s, 'm', s.t - 8 - roll(s, 16, 'ady', key), V.encode(founder(s, 'adopt-' + key))); Object.assign(s.p[i], { ma: f, pa: h, ad: 1, nd: 1, wn: 1 }); s.p[i].nm = S.pickName(s, i); note(s, 'adopt', i); }
function levir(s, key) {
  const w = s.who, a = s.p[w]; if (a.sp || a.sx !== 'f') return; const y = clamp(yr(s, w) - 6 + roll(s, 10, 'lvr', key), 18, 60), q = mate(s, 'f', y, 'lev-' + key); q.y = y; const old = s.mr[w] || {}, i = bring(s, q), f = a.last || '', g = (k, d) => old[k] === undefined ? d : old[k]; if (f in s.p) { s.p[i].ma = s.p[f].ma; s.p[i].pa = s.p[f].pa; }
  link(s, w, i, { way: 'levir', lv: 30 + roll(s, 24, 'lvl', key), rs: clamp(g('rs', 50), 30, 95), ml: g('ml', 50), dw: g('dw', 0), c0: s.cls, live: 'his' }); s.goods += 4; a.nx = s.t + 2; hist(s, w, 'wed', { x: i, move: 0, way: 'levir' }); note(s, 'wed', w, { x: i, move: 0, way: 'levir', mo: 0 });
}
function pawn(s, n) { const w = s.who, a = s.p[w]; if (!a.sp) return; s.flag.pawn = n; const f = wife(s, w); hist(s, f, 'pawn', { y: n }); note(s, 'pawn', f, { y: n }); s.p[f].pg = -1; if (f !== w) s.p[f].at = 'away'; }
function unpawn(s, back) { if (!('pawn' in s.flag)) return; delete s.flag.pawn; const w = s.who, a = s.p[w], f = a.sx === 'm' ? a.sp : w; if (f && f in s.p && s.p[f].at === 'away') s.p[f].at = 'home'; if (back && a.sp) { s.flag.pawnb = 1; note(s, 'pawnback', f); s.p[f].nx = s.t + 4; } }
function kidsIn(s) { for (const q of kids(s, s.who)) if (s.p[q].at === 'away' && !s.p[q].sp && yr(s, q) < 18) s.p[q].at = 'home'; }
function seize(s, key) { const w = s.who, a = s.p[w]; if (a.sp) return; const q = mate(s, a.sx, yr(s, w) + 6, 'sz-' + key); leaveHome(s, w, s.so === 'farm' ? 'tenant' : s.cls, 0); const i = bring(s, q); link(s, w, i, { way: 'seize', lv: 8 + roll(s, 10, 'szl', key), rs: 18, ml: 30, c0: s.cls, live: 'his' }); a.nx = s.t + 6; hist(s, w, 'wed', { x: i, move: 1, way: 'seize' }); note(s, 'wed', w, { x: i, move: 1, way: 'seize', mo: 0 }); }
function zhao(s, key) { const w = s.who, a = s.p[w]; if (a.sp) return; const i = bring(s, mate(s, a.sx, yr(s, w), 'zh-' + key)), old = s.mr[w] || {}; link(s, w, i, { way: 'door', lv: 34 + roll(s, 26, 'zhl', key), rs: 70, dw: old.dw || 0, c0: s.cls, live: 'hers' }); a.nx = s.t + 1; hist(s, w, 'wed', { x: i, move: 0, way: 'door' }); note(s, 'wed', w, { x: i, move: 0, way: 'door', mo: 0 }); }
function free(s, x) { if (!(x in s.p) || s.p[x].sp) return; start(s, x); const z = s.wd, t = s.p[x].tr[0] || 'kind'; if (z.q < 0) pick(s, z.c.map((_, j) => j).reduce((a, b) => suits(t, z.c[b].tr) > suits(t, z.c[a].tr) ? b : a)); Object.assign(z, { h: 76, o: 76, met: 1, paid: Math.min(s.goods, D(z.ask, 3)) }); if (s.p[x].sx === 'm') s.goods -= z.paid; marry(s); }
function ensure(s, p) { const a = s.p[p]; if (a.sp && a.sp in s.p && !of(s, p)) link(s, p, a.sp, { way: X.map[s.so][s.era][s.cls], t: s.t - 8, live: soc(s).ways === 'pa' ? 'his' : 'own' }); }
function sure(s, p) {
  const a = s.p[p], y = yr(s, p), m = a.sx === 'm', now = s.era === 'now'; if (y < S.ripe(s, a.sx)) return 0; const [c0, k0] = now ? m && POOR.includes(s.cls) ? [13, 26] : [18, 15] : POOR.includes(s.cls) ? [27, 27] : RICH.includes(s.cls) ? [46, 7] : [33, 14]; let c = m ? c0 : now ? 21 : 56; if ((m || now) && roll(s, 100, 'lot', p) < k0 && s.so !== 'forage') c = D(c * 14, 100);
  if (m && ['farm', 'town', 'herd'].includes(s.so)) { if (![a.ma, a.pa].some(x => x && alive(s, x))) c = D(c * 70, 100); if (a.sc.includes('limp') || a.sc.includes('hand') || a.mk.includes('brand')) c = D(c * 60, 100); }
  if (y >= (now ? 39 : 30)) c = D(c * (m && POOR.includes(s.cls) ? 45 : 65), 100); if ((a.last || a.ex) && !m && ['farm', 'town'].includes(s.so)) c = D(c * (RICH.includes(s.cls) && s.era === 'song' ? 30 : 60), 100); if (S.inks(s) && a.mk.length < 2) c = D(c, 3); return c;
}
function view(s) { const z = s.wd, k = step(s), c = z.q >= 0 ? z.c[z.q] : null; return { k, p: z.p, o: opts(s).map(o => [o.k, own(o, 'p') ? S.odds(s, o) : -1]), h: z.met && c ? z.h : -1, w: z.met && c ? z.o : -1, hid: z.tru && c ? c.hid || 'ok' : '', sis: sis(s) }; }
return { init(x) { X = x; }, get X() { return X; }, on, start, choose, auto, opts, step, prefer, test, op, link, wayOf, sure, year, unpawn, died, bore, ensure, view, cur, of, hus, wife, natal, safe, rank, sis, RICH, POOR };
};
if (typeof module !== 'undefined') module.exports = root.WedCore;
})(typeof globalThis !== 'undefined' ? globalThis : this);
