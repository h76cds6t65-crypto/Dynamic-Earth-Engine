/* 一生：從出生到老。逐函式對應 src/saga_candidate.py，兩邊狀態雜湊必須相同。生產沿用 life.js。 */
(function (root) {
'use strict';
const V = root.Valley || require('./core.js'), L = V.life, F9 = root.Fate || require('./fate_core.js'); let B = null, EV = {}, ORD = [], POOL = null, W = null, R = null;
const SK = ['food', 'craft', 'lore', 'talk', 'fight', 'care'], LUCK = [35, 72, 100, 126], LAB = { forage: { stone: 'stone', iron: 'stone', song: 'stone', clean: 'stone' }, tribe: { stone: 'stone', iron: 'iron', song: 'iron', clean: 'clean' }, herd: { iron: 'iron', song: 'iron', clean: 'clean' } };
const D = (a, b) => Math.floor(a / b), clamp = (x, a, b) => Math.max(a, Math.min(b, x)), keys = o => Object.keys(o).sort(), sum = l => l.reduce((a, b) => a + b, 0), str = x => typeof x === 'string', int = x => typeof x === 'number' && Number.isInteger(x), own = (o, k) => Object.prototype.hasOwnProperty.call(o, k), copy = x => JSON.parse(JSON.stringify(x)), mod4 = t => ((t % 4) + 4) % 4;
const need = (ok, c) => { if (!ok) throw new V.Rejected(c); }, roll = (s, m, ...p) => V.u32(V.shaRaw([s.seed, ...p].join('|'))) % m;

// ---------- 人 ----------
const soc = s => B.soc[s.so], cl = s => B.cls[s.so][s.era][s.cls], qa = (s, p) => (s.p[p].at === 'dead' ? s.p[p].dt : s.t) - s.p[p].b, yr = (s, p) => D(qa(s, p), 4), order = s => Object.keys(s.p), home = s => order(s).filter(p => s.p[p].at === 'home');
const poorHome = s => ['tenant', 'labor', 'hand', 'low', 'bond'].includes(s.cls), grown = s => B.grn[s.era] === undefined ? soc(s).grown : B.grn[s.era], inks = s => s.so === 'tribe' && ['stone', 'iron', 'song'].includes(s.era);
/** 這個時代、這種人家，幾歲開始有人來說親。時代越晚越往後退，最早也要滿十八歲 */
function ripe(s, sx) { let v = B.ripe[s.era][+(sx === 'm')]; if (s.era === 'clean' || s.era === 'now') v += (s.cls === 'official' ? 1 : s.era === 'now' && poorHome(s) ? -2 : 0) - (['forage', 'tribe', 'herd'].includes(s.so) ? s.era === 'now' ? 3 : 1 : 0); return Math.max(18, v); }
const alive = (s, p) => p in s.p && s.p[p].at !== 'dead', here = (s, p) => p in s.p && s.p[p].at === 'home', kids = (s, p) => order(s).filter(q => s.p[q].ma === p || s.p[q].pa === p);
const sibs = (s, p) => { const a = s.p[p]; return order(s).filter(q => q !== p && (a.ma && a.ma === s.p[q].ma || a.pa && a.pa === s.p[q].pa)); };
function person(s, sx, b, dna) { const i = 'p' + s.n; s.n += 1; const g = s.cls ? cl(s).gr : 60; s.p[i] = { nm: '', nd: 0, sx, b, dna, ma: '', pa: '', sp: '', at: 'home', dt: -9999, why: '', hp: 80, gr: g, st: 20, sk: Object.fromEntries(SK.map(k => [k, 0])), tr: [], mk: [], sc: [], im: 0, wn: 0, jb: '', ed: 0, nx: -1, pg: -1, w: 3200, hist: [], bed: 0, ht: 0, hg: 0, zi: 0, hh: [] }; return i; }
function pickName(s, i) { const q = s.p[i], l = B.names[s.so][q.sx], used = new Set(Object.keys(s.p).filter(p => s.p[p].at !== 'dead').map(p => s.p[p].nm)), k = roll(s, l.length, 'nm', i); for (let j = 0; j < l.length; j++) if (!used.has(l[(k + j) % l.length])) return l[(k + j) % l.length]; return l[k]; }
function adult(s, i, y) {
  const q = s.p[i]; q.nm = q.nm || pickName(s, i); q.nd = 1; q.wn = 1; q.im = +(roll(s, 100, 'im', i) < Math.min(80, soc(s).sick[0]) && s.era !== 'stone' && s.era !== 'now');
  for (const k of SK) q.sk[k] = clamp(12 + roll(s, 30, 'sk', i, k) + D(Math.min(y, 40), 2) + (k === 'food' ? 12 : 0) - (k === 'lore' && !['lord', 'official'].includes(s.cls) ? 14 : 0), 0, 80);
  q.tr = [keys(B.trait)[roll(s, 8, 'tr', i)]]; q.hp = clamp(92 - Math.max(0, y - 35), 40, 90); if (inks(s) || s.so === 'tribe' && s.era === 'clean' && y >= 40) q.mk = ['brow', q.sx === 'm' ? 'chin' : 'cheek'];
  if (s.era === 'song' && q.sx === 'f' && ['lord', 'official', 'merchant'].includes(s.cls)) q.sc = ['feet']; R.tall(s, i); return i;
}
const founder = (s, t) => V.founder(s.seed, t, POOL), note = (s, what, p = '', d = {}) => { s.log.push([s.t, what, p, d]); }, hist = (s, p, what, d = {}) => { s.p[p].hist.push([s.t, what, d]); }, up = (s, p, k, d) => { s.p[p][k] = clamp(s.p[p][k] + d, 0, 100); };
const learn = (s, p, k, d) => { const q = s.p[p]; q.sk[k] = clamp(q.sk[k] + (d > 0 && q.tr.includes('curi') ? d + D(d, 3) : d), 0, 100); };

// ---------- 開始 ----------
function genesis(o) {
  need(o && typeof o === 'object' && ['seed', 'so', 'era', 'cls', 'sex'].every(k => str(o[k])), 'BAD_ARGS'); const die = o.die === undefined ? 1 : o.die; need([...o.seed].length >= 1 && [...o.seed].length <= 40 && own(B.soc, o.so) && own(B.cls[o.so], o.era) && own(B.cls[o.so][o.era], o.cls) && ['f', 'm', ''].includes(o.sex) && (die === 0 || die === 1), 'BAD_ARGS');
  const s = { schema: 1, seed: o.seed, so: o.so, era: o.era, cls: o.cls, die, t: 0, v: 0, who: '', n: 1, p: {}, food: 0, goods: 0, name: 0, want: 1, luck: 2, aim: '', ev: [], en: 0, lab: {}, wd: {}, mr: {}, nat: {}, dwx: 0, over: 0, end: 0, gen: 1, flag: {}, seen: {}, buf: [], log: [], past: [], sex: o.sex };
  const c = cl(s); s.food = c.food; s.goods = c.goods; if (own(o, 'w')) s.w = F9.begin(o.w); if (own(o, 'rt')) { need(o.rt === 1, 'BAD_ARGS'); s.rt = 1; } if (own(o, 'hr')) { need(o.hr === 1, 'BAD_ARGS'); s.hr = 1; } const rf = ripe(s, 'f'), ya = ripe(s, 'm') + 3 + roll(s, 10, 'pa'), yb = rf + 1 + roll(s, 8, 'ma'), gp = ['gf', 'gm', 'mo'].map(x => founder(s, x)); let g = '';
  if (roll(s, 100, 'gm') < 58) { const y = Math.min(64, ya + 18 + roll(s, 12, 'gmy')); g = adult(s, person(s, 'f', -4 * y, V.encode(gp[1])), y); }
  const pa = adult(s, person(s, 'm', -4 * ya - roll(s, 4, 'paq'), V.encode(V.child(s.seed, 'pa', gp[1], gp[0]))), ya); s.p[pa].ma = g; const ma = adult(s, person(s, 'f', -4 * yb - roll(s, 4, 'maq'), V.encode(gp[2])), yb); s.p[pa].sp = ma; s.p[ma].sp = pa; const ob = (B.osb[s.era] || {})[s.so]; let t = s.p[ma].b + rf * 4 + 3 + roll(s, 6, 'b0'), j = 0;
  while (t < -soc(s).gap + 4) { if (ob && roll(s, 100, 'omore', j) >= (j < ob.length ? ob[j] : 0)) break;
    const i = `${s.seed}|old${j}`, k = person(s, 'fm'[roll(s, 2, 'osx', j)], t, V.encode(V.child(s.seed, 'born-' + i, V.decode(s.p[ma].dna), V.decode(s.p[pa].dna)))), q = s.p[k]; q.ma = ma; q.pa = pa; let dead = 0;
    for (let y = 0; y < D(-t, 4) + 1; y++) if (roll(s, 100000, 'odie', j, y) < hazy(s, y)) { dead = y ? y * 4 + 1 + roll(s, 3, 'oq', j) : 1 + roll(s, 3, 'oq', j); break; }
    if (dead && t + dead < 0) { Object.assign(q, { at: 'dead', dt: t + dead, why: weighted(s, mix(s, D(dead, 4)), 'owhy', j) }); q.nd = +(dead > 3); q.nm = q.nd ? pickName(s, k) : ''; } else { q.nd = 1; q.nm = pickName(s, k); q.wn = +(-t > soc(s).wean); q.sk.care = 5; R.past(s, k); }
    t += (!dead || dead > 6 ? soc(s).gap : D(soc(s).gap, 2) + 2) + roll(s, 4, 'ogap', j); j++;
  }
  s.p[ma].nx = 99; labour(s, ma, 1); note(s, 'begin', ma); return s;
}
const hazy = (s, y) => D(B.haz[s.so][s.era][Math.min(y, 100)] * cl(s).haz[y < 1 ? 0 : y < 15 ? 1 : 2], 100), mix = (s, y) => B.mix[s.so][y < 1 ? 0 : y < 5 ? 1 : y < 15 ? 2 : y < 60 ? 3 : 4];
function weighted(s, d, ...k) { const ks = keys(d); let n = roll(s, Math.max(1, sum(ks.map(x => d[x]))), ...k); for (const x of ks) { n -= d[x]; if (n < 0) return x; } return ks[ks.length - 1]; }

// ---------- 生產 ----------
const tends = s => clamp(soc(s).care + (['lord', 'official', 'chief', 'head'].includes(s.cls) ? 8 : ['bond', 'low', 'hand', 'labor'].includes(s.cls) ? -6 : 0) + { stone: 0, iron: 0, song: 4, clean: s.so === 'town' ? 14 : 6, now: 32 }[s.era], 20, 80);
/** 這一次誰在場：熟手、家裡有經驗的老人、鄰居，或沒有人 */
function helper(s, i) { const r = roll(s, 100, 'by', i), [a, b, c] = s.era === 'now' ? s.so === 'forage' ? [72, 92, 98] : [97, 99, 100] : ['lord', 'official', 'merchant', 'chief', 'head'].includes(s.cls) ? [34, 82, 97] : ['bond', 'low', 'hand', 'labor', 'tenant'].includes(s.cls) ? [7, 46, 82] : [15, 55, 88], v = tends(s); return r < a ? ['skill', Math.min(84, v + 18)] : r < b ? ['old', v] : r < c ? ['near', 26] : ['alone', 8]; }
function labour(s, m, me = 0) {
  const q = s.p[m], f = q.sp || q.co || q.last || q.ex || '', i = `b${s.t}-${m}`, A = V.decode(q.dna), F = f ? V.decode(s.p[f].dna) : founder(s, i), kid = V.child(s.seed, 'born-' + i, A, F), le = (LAB[s.so] || {})[s.era] || s.era, ES = L.T().eras, ei = ES.findIndex(e => e.k === le), E = ES[ei], [by, care] = helper(s, i);
  const sx = me && s.sex && s.t === 0 ? s.sex : roll(s, 1000, 'sx', i) < 512 ? 'm' : 'f', z = roll(s, 1000, 'pos', i), w = roll(s, 1000, 'wk', i), par = kids(s, m).length, y = yr(s, m), hard = roll(s, 1000, 'tox', i) < (par ? 24 : 58) + (y >= 35 ? 22 : 0), gone = +(s.die && roll(s, 1000, 'womb', i) < (s.era === 'now' ? 3 : 14) + D(Math.max(0, 50 - q.gr), 3) ? 1 : 0);
  const kit = [...soc(s).kit.filter(k => E.tools.includes(k)), ...L.bag(E, care), ...(le === 'clean' && (s.so === 'town' || roll(s, 100, 'boil', i) < 45) ? ['boil'] : []), ...(le === 'clean' && care >= 62 ? ['ergot'] : [])], M = V.express(A);
  const x = L.labNew(s.seed + '|lab|' + i, V.express(kid), M, sx, w < 45 ? 22 + w % 4 : w < 90 ? 25 : 26 + w % 3, clamp(30 + D(q.gr * 9, 10), 30, 110), z < 846 ? 'ok' : z < 956 ? 'back' : z < 992 ? 'breech' : 'trans', Math.min(par, 2), clamp(q.hp - 30, 20, 80), q.st * 10, y, care, +(by !== 'alone'), M.M04, ei, kit, s.die, +hard, gone);
  if (gone) x.desc = x.stuck = x.cord = 0; s.lab = { x, m, f, i, me, by, dna: V.encode(kid) }; q.pg = -1;
}
function labStep(s, k) { const x = s.lab.x; for (const [op] of L.labAct(x, k)) { if (op === 'grain') s.food = Math.max(0, s.food - 4); else if (op === 'load') up(s, s.lab.m, 'st', -3); else if (op === 'med') s.goods = Math.max(0, s.goods - 1); } if (x.st === 'name') settle(s); }
function settle(s) {
  const z = s.lab, x = z.x, m = z.m, q = s.p[m], i = person(s, x.sex, s.t, z.dna), c = s.p[i]; Object.assign(c, { ma: m, pa: z.f, w: x.w, gr: clamp(cl(s).gr + D(x.w - 3200, 60), 20, 90), hp: x.dead ? 0 : clamp(40 + x.c5 * 5, 10, 90), st: 0, ht: x.len }); s.lab = {}; const E = L.T().eras[x.era];
  hist(s, i, 'born', { w: x.w, len: x.len, h: (x.h0 + x.hrs) % 24, hrs: x.hrs, c1: x.c1, c5: x.c5, pos: x.pos0, cut: x.cut, mom: x.mom, g: x.g }); hist(s, m, 'bore', { x: i }); if (z.f in s.p) hist(s, z.f, 'father', { x: i });
  if (x.dead) { Object.assign(c, { at: 'dead', dt: s.t, why: x.why || 'still' }); note(s, 'stillborn', i, { by: m }); grieve(s, i); } else { c.tet = x.tet; note(s, 'born', i, { by: m }); W.bore(s, m, i); }
  if (z.me) { s.who = i; s.aim = ''; s.flag = 'debt' in s.flag ? { debt: s.flag.debt } : {}; } q.nx = s.t + (x.dead ? 2 : soc(s).gap - 5);
  if (x.mom === 'dead') kill(s, m, x.mwhy); else { if (x.mom === 'crit') up(s, m, 'hp', -38); else if (x.mom === 'weak') up(s, m, 'hp', -16); if (roll(s, 1000, 'fev', i) < x.fever) { if (s.die && roll(s, 100, 'fev2', i) < E.fever) kill(s, m, 'fever'); else { up(s, m, 'hp', -18); note(s, 'fever', m); } } }
  if (z.me && x.dead) { s.over = 1; close(s); }
}

// ---------- 過世 ----------
function grieve(s, p) { const a = s.p[p], N = {}; for (const q of [a.ma, a.pa]) N[q] = 22; for (const q of kids(s, p)) N[q] = 20; for (const q of sibs(s, p)) N[q] = 10; N[a.sp] = 26; const soft = qa(s, p) < 4 ? 60 : 100; for (const q of keys(N)) if (q in s.p && s.p[q].at !== 'dead') up(s, q, 'st', D(D(N[q] * soft, 100) * (s.p[q].tr.includes('merry') ? 55 : 100), 100)); }
function kill(s, p, why) { const a = s.p[p]; if (a.at === 'dead') return; const near = a.at === 'home'; s.ev = s.ev.filter(e => e.x !== p); Object.assign(a, { at: 'dead', dt: s.t, why, hp: 0 }); a.pg = -1; hist(s, p, 'dead', { why }); if (s.rt && near && yr(s, p) >= 8) a.lay = 1; if (a.sp && a.sp in s.p) { const q = s.p[a.sp]; q.sp = ''; q.last = p; hist(s, a.sp, 'lost', { x: p }); } W.died(s, p); grieve(s, p); note(s, 'dead', p, { why, y: yr(s, p), far: +!near }); if (p === s.who) { s.over = 1; close(s); } }
function close(s) { W.unpawn(s, 0); const p = s.who, a = s.p[p], k = kids(s, p); s.past.push({ p, q: qa(s, p), why: a.why, so: s.so, era: s.era, cls: s.cls, gen: s.gen, kids: k.length, left: k.filter(q => s.p[q].at !== 'dead').length, mk: [...a.mk], name: s.name, ...(own(s, 'w') ? { c: s.w.c, y: F9.year(s) } : {}) }); F9.leave(s); s.ev = []; }
const immune = new Map(), v08 = d => { let v = immune.get(d); if (v === undefined) { v = V.express(V.decode(d)).V08; immune.set(d, v); } return v; };
function causes(s, p, seas) {
  const a = s.p[p], q = qa(s, p), y = D(q, 4), W = mix(s, y), v = 118 - D(v08(a.dna) * 36, 256), S = B.season[seas], nf = clamp(165 - a.gr, 70, 165), out = {}, H = hazy(s, y) * (q < 4 ? [46, 20, 18, 16][q] : 25); let allm = 100;
  if (a.at === 'home' && y < 10) { if (a.ma && !alive(s, a.ma)) allm = D(allm * (y < 3 ? 165 : 118), 100); if (a.pa && !alive(s, a.pa)) allm = D(allm * 108, 100); } if (a.hp < 40) allm = D(allm * (a.hp < 20 ? 170 : 135), 100); if (y >= 15 && a.st > 80) allm = D(allm * 110, 100);
  for (const c of keys(W)) { let m = 100;
    if (c === 'gut') m = D(D(S[1] * (!a.wn && y < 4 ? 72 : 100), 100) * v, 100); else if (c === 'lung') m = D(S[2] * v, 100); else if (c === 'heat') m = v; else if (c === 'hun') m = a.gr < 30 ? 700 : a.gr < 42 ? 300 : a.gr < 52 ? 130 : 60;
    else if (c === 'acc') m = D((a.sx === 'm' ? 115 : 85) * (a.tr.includes('bold') ? 125 : a.tr.includes('wary') ? 78 : 100), 100); else if (c === 'vio') m = y < 15 ? 100 : a.sx === 'm' ? 160 : 40; else if (c === 'small') m = a.w < 2500 ? 260 : a.w < 3000 ? 130 : 70;
    if (!['acc', 'vio', 'hun', 'small', 'old'].includes(c)) m = D(m * nf, 100); if (!['small', 'old'].includes(c)) m = D(m * allm, 100); for (const z of s.buf) if (z[0] === p && z[1] === c && z[3] > s.t) m = D(m * z[2], 100); out[c] = D(H * W[c] * Math.min(m, 1200), 100000); }
  return out;
}
function hazards(s) { const seas = mod4(s.t); for (const p of home(s)) { const a = s.p[p]; if (a.at !== 'home' || !s.die && qa(s, p) < 4) continue; const tet = a.tet || 0; delete a.tet; if (tet && s.die) { kill(s, p, 'tet'); continue; } const c = causes(s, p, seas), t = Math.min(8000000, sum(Object.values(c))); if (roll(s, 10000000, 'die', p, s.t) < t) kill(s, p, weighted(s, c, 'why', p, s.t)); } }

// ---------- 一家人吃什麼 ----------
const eats = y => y < 1 ? 6 : y < 4 ? 14 : y < 10 ? 20 : y < 14 ? 26 : 30;
function works(s, p) {
  const a = s.p[p], y = yr(s, p), _k = 0; let c = y < 4 ? 0 : y < 18 ? D(Math.min(100, R.hours(s, p)[0] * 10) * [25, 45, 65, 90][R.band(y)], 100) : y < 56 ? 100 : y < 66 ? 60 : 25; if (!c) return 0; c = D(D(c * (60 + D(a.hp * 4, 10)), 100) * (85 + D(a.sk.food, 3)), 100); for (const [z, m] of [['feet', 75], ['limp', 82], ['hand', 88]]) if (a.sc.includes(z)) c = D(c * m, 100);
  const b = home(s).find(q => s.p[q].ma === p && qa(s, q) < 4) || ''; if (b) c = D(c * (b === s.who ? { carry: 70, share: 86, field: 95 }[s.aim] || 80 : 80), 100); if (a.pg >= 0 && a.pg - s.t <= 1) c = D(c * 70, 100); if (a.sx === 'm' && a.sp && s.mr[a.sp] && s.mr[a.sp].sv > 0) c = D(c * 62, 100);
  if (s.flag.pawn && p === s.who && a.sx === 'f') c = 0; if (p === s.who && stage(s, p) !== 'child' && y >= 7) c = D(c * ({ work: 126, food: 120, craft: 80, lore: 70, care: 80, play: 50, talk: 82, fight: 85, home: 88, rest: 60, tell: 80, light: 100 }[s.aim] || 100), 100); return c;
}
function economy(s) {
  const c = cl(s), H = home(s), n = sum(H.map(p => eats(yr(s, p)))); let f = LUCK[s.luck]; if (['forage', 'tribe'].includes(s.so) && f < 100) f = D(f * 2 + 100, 3); s.food += D(sum(H.map(p => works(s, p))) * c.yield * f, 10000) - n;
  if (s.food < 0) { const pr = s.luck ? 60 : 26; while (s.food < 0 && s.goods > 0) { s.goods -= 1; s.food += pr; } }
  if (s.food < 0) { const r = D(-s.food * 100, Math.max(1, n)); s.food = 0; for (const p of H) up(s, p, 'gr', -(D(r * (yr(s, p) < 10 || yr(s, p) >= 60 ? 18 : 13), 100) + 1)); if (!s.flag.hungry) { s.flag.hungry = 1; note(s, 'hungry'); } } else for (const p of H) up(s, p, 'gr', clamp(c.gr - s.p[p].gr, -3, 4));
  const cap = soc(s).cap * (s.cls === 'lord' ? 2 : 1) * n; if (s.food > cap) { s.goods += D(s.food - cap, 90); s.food = cap; }
}
function newyear(s) {
  F9.turn(s); const c = cl(s), L4 = [...soc(s).luck], hungry = s.flag.hungry; delete s.flag.hungry; if (hungry && s.who && ['farm', 'town', 'herd'].includes(s.so) && !s.flag.debt && roll(s, 100, 'debt', s.t) < (s.era === 'now' ? 25 : 62)) { s.flag.debt = 1; s.food += 60; note(s, 'debt'); } if (s.era === 'clean') { L4[0] = D(L4[0], 2); L4[2] += soc(s).luck[0] - L4[0]; } if (s.era === 'now') { L4[0] = D(L4[0], 3); L4[2] += soc(s).luck[0] - L4[0]; } const z = roll(s, 100, 'luck', s.t); s.luck = F9.luck(s, [0, 1, 2, 3].find(i => z < sum(L4.slice(0, i + 1)))); const hands = home(s).filter(p => yr(s, p) >= 15).length;
  s.goods += D(c.cash * hands, 2) + (c.cash * hands % 2 && roll(s, 2, 'cash', s.t) ? 1 : 0); s.goods -= D(Math.max(0, s.goods - c.goods * 2 - 12), 5); if (s.luck < 2) note(s, s.luck ? 'bad' : 'famine');
  for (const p of order(s)) { const a = s.p[p], y = yr(s, p);
    if (a.at === 'away' && s.die && roll(s, 100000, 'far', p, s.t) < D(hazy(s, y) * 85, 100)) { const m = { ...mix(s, y) }; delete m.small; kill(s, p, weighted(s, m, 'fwhy', p, s.t)); } if (a.at !== 'home') continue;
    up(s, p, 'hp', clamp(90 - Math.max(0, y - 45) - a.hp, -4, 7)); up(s, p, 'st', clamp(25 - a.st, -(a.tr.includes('merry') ? 12 : a.tr.includes('quiet') ? 5 : 8), 3)); if (y > 5 && y < 31) learn(s, p, 'food', 1); if (p !== s.who && y > 6 && y < 18) learn(s, p, SK[roll(s, 6, 'lr', p, s.t)], 3);
    if (p !== s.who && inks(s) && a.pa) { if (y === 6 && !a.mk.includes('brow')) a.mk.push('brow'); if (y === 17) a.mk.push(a.sx === 'm' ? 'chin' : 'cheek'); }
    if (p !== s.who && !a.nd && qa(s, p) >= 1) { a.nd = 1; a.nm = pickName(s, p); } if (p !== s.who && qa(s, p) >= soc(s).wean) a.wn = 1; }
  s.buf = s.buf.filter(z2 => z2[3] > s.t); R.year(s); W.year(s); leave(s);
  if (s.era !== 'stone' && s.era !== 'now' && s.who && !s.over && roll(s, 1000, 'pox', s.t) < D(soc(s).sick[0] * (s.era === 'clean' ? 30 : 100), 100) && home(s).some(p => !s.p[p].im)) s.flag.pox = 1;
}

// ---------- 成家、離家、生孩子 ----------
function leave(s) {
  const w = s.who; if (!w) return; for (const p of home(s)) { const a = s.p[p], y = yr(s, p), r = ripe(s, a.sx); if (p === w || a.sp || y < r || y > r + 22 || !(kids(s, w).includes(p) || sibs(s, w).includes(p)) || kids(s, w).includes(p) && y <= r + 16 && yr(s, w) < 75 || roll(s, 100, 'go', p, s.t) >= 32) continue;
    const stay = kids(s, w).includes(p) && yr(s, w) >= 40 && !kids(s, w).some(q => here(s, q) && s.p[q].sp) && (soc(s).ways !== 'pa' || a.sx === 'm');
    if (stay) { const i = bring(s, mate(s, a.sx, y, 'in' + s.t)); W.link(s, p, i, { way: W.wayOf(s, p) }); note(s, 'joined', p, { x: i }); hist(s, p, 'wed', { x: i }); } else { a.at = 'away'; note(s, 'wedout', p); hist(s, p, 'wedout'); } }
}
function mate(s, sx, y, tag, skip = []) {
  const o = sx === 'f' ? 'm' : 'f', cs = Object.keys(B.cls[s.so][s.era]), i = cs.indexOf(s.cls); let j = clamp(i + [0, 0, 0, 0, 1, -1][roll(s, 6, 'mc', tag)], 0, cs.length - 1); if (cs[j] === 'bond' && s.cls !== 'bond' || s.cls === 'bond') j = i;
  const used = new Set([...Object.values(s.p).map(q => q.nm), ...skip]); let ls = B.names[s.so][o].filter(n => !used.has(n)); if (!ls.length) ls = B.names[s.so][o]; const sk = SK[roll(s, 6, 'ms', tag)], yy = clamp(y + (roll(s, 7, 'my', tag) - (sx === 'f' ? 1 : 5)), 18, 60);
  return { sx: o, y: yy, nm: ls[roll(s, ls.length, 'mn', tag)], dna: V.encode(founder(s, 'mate-' + tag)), sk, v: 34 + roll(s, 36, 'mv', tag), tr: keys(B.trait)[roll(s, 8, 'mt', tag)], cls: cs[j], old: roll(s, 3, 'mo', tag) };
}
function bring(s, q) { const i = person(s, q.sx, s.t - 4 * q.y, q.dna), a = s.p[i]; a.nm = q.nm; adult(s, i, q.y); a.sk[q.sk] = Math.max(a.sk[q.sk], q.v); a.tr = [q.tr]; a.nx = s.t + 1; return i; }
const fertile = (s, p) => { const a = s.p[p], h = a.sp || a.co || ''; return a.at === 'home' && a.sx === 'f' && yr(s, p) >= 18 && yr(s, p) < 45 && !!h && here(s, h) && !s.flag.pawn; }, going = s => !!s.lab.x;
function births(s, me = '') {
  for (const p of home(s)) { const a = s.p[p]; if (a.at !== 'home' || a.sx !== 'f' || going(s)) continue;
    if (a.pg >= 0 && a.pg <= s.t) { labour(s, p, +(p === me)); if (me === p || s.who && [p, a.sp || a.co || a.last || ''].includes(s.who) && !s.over) return; while (going(s)) labStep(s, L.labAuto(s.lab.x)); continue; }
    if (a.pg >= 0 || !fertile(s, p) || s.t < a.nx) continue; const y = yr(s, p), mine = [p, a.sp, a.co || ''].includes(s.who); let c = y < 30 ? 26 : y < 35 ? 22 : y < 40 ? 14 : 5; c = D(D(c * (mine && !s.want ? 45 : 100), 100) * (a.gr < 35 ? 40 : 100), 100); const bg = (B.big[s.era] || {})[s.so]; if (bg) c = D(c * bg[Math.min(kids(s, p).length, bg.length - 1)], 100); if (roll(s, 100, 'con', p, s.t) < c) { a.pg = s.t + 3; if (mine) note(s, 'pregnant', p); } }
}

// ---------- 這一年的心思 ----------
const stage = (s, p) => { const y = yr(s, p); return y < 3 ? 'baby' : y < 7 ? 'small' : y < grown(s) ? 'child' : y < 60 ? 'grown' : 'old'; };
function aim0(s) { const w = s.who, a = s.p[w]; return { baby: s.so === 'forage' ? 'carry' : 'share', small: 'play', child: s.flag.school || s.era === 'now' ? 'lore' : a.sx === 'f' && s.so !== 'forage' ? (['tribe', 'town'].includes(s.so) || yr(s, w) % 3 === 0 ? 'craft' : 'care') : s.so === 'town' ? 'craft' : 'food', grown: a.st >= 72 || a.hp < 40 ? 'rest' : 'work', old: 'light' }[stage(s, w)]; }
const buf = (s, p, c, pct, n) => { s.buf.push([p, c, pct, s.t + n]); };
function aims(s, n) {
  const w = s.who, a = s.p[w], k = s.aim, st = stage(s, w), H = home(s), mk = H.filter(p => kids(s, w).includes(p) && yr(s, p) < 15);
  if (st === 'baby') { buf(s, w, 'acc', { carry: 60, share: 85, field: 140 }[k], n + 1); buf(s, w, 'lung', { carry: 95, share: 112, field: 105 }[k], n + 1); return; } if (n < 4) return;
  if (st === 'small') { if (k === 'play') { learn(s, w, SK[roll(s, 6, 'pl', s.t)], 4); up(s, w, 'st', -4); buf(s, w, 'acc', 118, 5); } else if (k === 'near') { learn(s, w, 'lore', 4); buf(s, w, 'acc', 75, 5); } else learn(s, w, 'care', 5); }
  else if (st === 'child') { if (k === 'play') { up(s, w, 'st', -12); learn(s, w, 'talk', 3); buf(s, w, 'acc', 115, 5); } else learn(s, w, k, 6); }
  else if (st === 'grown') {
    if (k === 'work') { up(s, w, 'st', 4); up(s, w, 'hp', -3); } else if (k === 'craft') { learn(s, w, 'craft', 3); s.goods += 1 + (a.sk.craft >= 50) + (a.sk.craft >= 75); } else if (k === 'lore') learn(s, w, 'lore', 3); else if (k === 'talk') { learn(s, w, 'talk', 3); s.name = clamp(s.name + 1, -50, 100); s.goods += +(s.so === 'town'); }
    else if (k === 'fight') { learn(s, w, 'fight', 3); for (const p of H) buf(s, p, 'vio', 80, 5); } else if (k === 'home') { for (const p of H) up(s, p, 'st', -5); for (const p of mk) { up(s, p, 'gr', 2); buf(s, p, 'acc', 80, 5); } } else if (k === 'rest') { up(s, w, 'hp', 10); up(s, w, 'st', -14); }
  } else if (k === 'tell') { up(s, w, 'st', -6); const b = SK.reduce((x, y) => a.sk[y] > a.sk[x] || a.sk[y] === a.sk[x] && y > x ? y : x); for (const p of H) if (yr(s, p) >= 5 && yr(s, p) < 18) learn(s, p, b, 3); } else if (k === 'rest') { up(s, w, 'hp', 6); up(s, w, 'st', -6); }
}

// ---------- 時間往前 ----------
function tick(s, me = '') { s.t += 1; if (mod4(s.t) === 0) newyear(s); if (s.over && !me) return; economy(s); hazards(s); if (s.over && !me) return; F9.due(s); if (s.over && !me) return; births(s, me); }
const span = s => { const q = qa(s, s.who); return q < 4 ? 1 : 4 - mod4(q); };
function go(s) { const w = s.who, n = span(s); const st = stage(s, w), pick = own(B.aims[st], s.aim) ? s.aim : ''; s.aim = pick || aim0(s); aims(s, n); for (let i = 0; i < n; i++) { tick(s); if (s.over || going(s)) break; } s.aim = !s.over && stage(s, w) === st ? pick : ''; if (!s.over && !going(s)) gen(s); }
function bind(s, x, tag) {
  if (!x) return ''; const w = s.who, k = x[0], lo = x.length > 1 ? x[1] : 0, hi = x.length > 2 ? x[2] : 99, me = s.p[w], dd = p => s.p[p].at === 'dead' && s.t - s.p[p].dt <= lo && s.p[p].dt >= me.b, inn = p => yr(s, p) >= lo && yr(s, p) <= hi;
  let l = { sib: () => sibs(s, w).filter(p => here(s, p) && inn(p) && (tag !== 'sibs' || s.p[p].b > me.b)), kid: () => kids(s, w).filter(p => here(s, p) && inn(p)), kidany: () => { const K = kids(s, w), S = sibs(s, w); return home(s).filter(p => p !== w && (K.includes(p) || S.includes(p)) && inn(p)); }, kidun: () => kids(s, w).filter(p => here(s, p) && inn(p) && yr(s, p) >= ripe(s, s.p[p].sx) && !s.p[p].sp).slice(0, 1), dead: () => sibs(s, w).filter(dd), deadkid: () => kids(s, w).filter(dd), deadsp: () => [me.last || ''].filter(p => p && !me.sp && dd(p)), elder: () => home(s).filter(p => p !== w && yr(s, p) >= 58 && p !== me.sp), lay: () => order(s).filter(p => p !== w && s.p[p].lay && dd(p)), est: () => [[me.pa, me.ma], [me.ma, me.pa]].filter(([p, q]) => p && dd(p) && !s.p[p].lay && !(q && alive(s, q))).map(z => z[0]).slice(0, 1) }[k]();
  if (['dead', 'deadkid', 'deadsp', 'lay', 'est'].includes(k) || tag === 'newsib') l = l.filter(p => !(`${tag}.${p}` in s.seen)); return l.length ? l[roll(s, l.length, 'x', tag, s.t)] : '';
}
const cmp = (a, op, b) => op === '>=' ? a >= b : op === '<=' ? a <= b : op === '<' ? a < b : op === '>' ? a > b : a === b;
function test(s, c, x = '') {
  const w = s.who, a = s.p[w], k = c[0]; if (['goods', 'food', 'name'].includes(k)) return cmp(s[k], c[1], c[2]); if (k === 'luck') return cmp(LUCK[s.luck], c[1], c[2]); if (['st', 'ed', 'hp'].includes(k)) return cmp(a[k], c[1], c[2]); if (k === 'sk') return cmp(c[1] === 'fof' ? Math.max(a.sk.food, a.sk.fight) : a.sk[c[1]], c[2], c[3]); if (k === 'flag') return cmp(s.flag[c[1]] || 0, c[2], c[3]);
  if (k === 'alive' || k === 'gone') { const q = a[c[1]]; return !!q && alive(s, q) === (k === 'alive'); } if (k === 'mk') return a.mk.length > 0; if (k === 'wed') return +!!a.sp === c[1]; if (k === 'x') return !!x; if (k === 'xage') return !!x && cmp(yr(s, x), c[1], c[2]); if (k === 'so') return c.slice(1).includes(s.so); if (k === 'era') return c.slice(1).includes(s.era); if (k === 'cls') return c.slice(1).includes(s.cls); if (k === 'grown') return yr(s, w) >= grown(s); if (k === 'zi') return cmp(a.zi, c[1], c[2]);
  if (k === 'elder') return home(s).some(p => yr(s, p) >= 40 && p !== a.pa && p !== a.ma); if (k === 'family') return home(s).some(p => p !== w); if (k === 'sibs') return cmp(shares(s).length, c[1], c[2]); if (k === 'bury' || k === 'bury0') return (s.goods >= rites(s)[0] && s.food >= rites(s)[1]) === (k === 'bury'); return W.test(s, c);
}
const fits = (s, e) => { const a = s.p[s.who]; return (!e.rt || !!s.rt) && (!e.hr || !!s.hr) && (!e.so || e.so.includes(s.so)) && (!e.era || e.era.includes(s.era)) && (!e.cls || e.cls.includes(s.cls)) && (!e.sex || e.sex === a.sx) && (e.k !== 'nurse' || !!a.ma && alive(s, a.ma)); };
function gen(s) {
  const w = s.who, a = s.p[w], q = qa(s, w), y = D(q, 4), fresh = [], add = (k, x = '', d = {}) => { s.en += 1; fresh.push(k); s.ev.push({ i: s.en, k, x, ...d }); s.seen[`${w}.${k}`] = s.t; s.seen[`${k}.${x}`] = x ? s.t : 0; }, all = (e, x) => (e.if || []).every(c => test(s, c, x));
  const px = s.flag.pox; delete s.flag.pox; if (px) add('pox');
  for (const k of ORD) { const e = EV[k], key = `${w}.${k}`; if (e.kind !== 'rite' || fresh.length >= 2 || q < e.at[0] || q > e.at[1] || key in s.seen && !(e.rep && s.t - s.seen[key] >= e.rep) || !fits(s, e)) continue; const x = bind(s, e.x, k); if (e.x && !x || !all(e, x)) continue; if ((k.startsWith('adult') || k === 'init_f' || k === 'cap_a') && s.flag.grown) continue; add(k, x); }
  if (y >= 18 && !a.sp && !s.flag.alone && y < 48 && !fresh.length && roll(s, 100, 'mch', s.t) < W.sure(s, w)) W.start(s, w);
  if (y >= 15 && s.so === 'tribe' && !s.flag.grown && y > 22) s.flag.grown = 1;
  let want = fresh.length >= 2 ? 0 : +(roll(s, 100, 'cnt', s.t) < (y < 3 ? 45 : 82)) + +(y >= 3 && !fresh.length && roll(s, 100, 'cnt2', s.t) < 24); if (fresh.length && want) want = roll(s, 100, 'cnt3', s.t) < 45 ? 1 : 0; let pool = {}; const xs = {};
  for (const k of ORD) { const e = EV[k]; if (e.kind !== 'event' || y < e.age[0] || y > e.age[1] || !fits(s, e)) continue; const l = s.seen[`${w}.${k}`]; if (l !== undefined && (e.once || s.t - l < (e.cd === undefined ? 1 : e.cd) * 4) || e.nt !== undefined && a.tr.length >= e.nt) continue; const x = bind(s, e.x || e.xo, k); if (e.x && !x || !all(e, x)) continue; pool[k] = e.w; xs[k] = x; }
  for (const k of keys(pool)) if (pool[k] >= 40 && fresh.length < 3) { add(k, xs[k]); pool[k] = 0; } pool = Object.fromEntries(Object.entries(pool).filter(([, v]) => v > 0 && v < 40));
  for (let j = 0; j < want; j++) { if (!Object.keys(pool).length || fresh.length >= 2) break; const k = weighted(s, pool, 'ev', s.t, j); add(k, xs[k]); delete pool[k]; }
}

// ---------- 選了以後 ----------
function whoOf(s, k, x) { const w = s.who, a = s.p[w], H = home(s); if (k === 'me') return [w]; if (k === 'sub') return W.on(s) ? [s.wd.p] : [w]; if (k === 'x') return x in s.p ? [x] : []; if (['ma', 'pa', 'sp'].includes(k)) return a[k] && here(s, a[k]) ? [a[k]] : []; if (k === 'all') return H; return H.filter(p => p !== w && yr(s, p) < 15); }
const CHAIN = { farm: ['lord', 'owner', 'tenant', 'bond'], town: ['official', 'merchant', 'artisan', 'labor', 'bond'], herd: ['chief', 'common', 'hand'], tribe: ['head', 'common', 'low'], forage: ['common'] };
function shift(s, d) { const l = CHAIN[s.so].filter(c => own(B.cls[s.so][s.era], c)), i = l.indexOf(s.cls), j = clamp(i + d, 0, l.length - 1); if (j !== i) { s.cls = l[j]; note(s, d > 0 ? 'fell' : 'rose', s.who, { cls: l[j] }); hist(s, s.who, 'cls', { cls: l[j] }); } }
function apply(s, l, x, key) {
  const w = s.who; l.forEach((z, j) => { const op = z[0], T = () => whoOf(s, z[1], x);
    if (op === 'food' || op === 'goods') s[op] = Math.max(0, s[op] + z[1]); else if (op === 'name') s.name = clamp(s.name + z[1], -50, 100); else if (['hp', 'gr', 'st'].includes(op)) { for (const p of T()) if (alive(s, p)) up(s, p, op, z[2]); } else if (op === 'sk') for (const p of T()) learn(s, p, z[2], z[3]);
    else if (op === 'nm') for (const p of T()) { const a = s.p[p]; a.nd = 1; a.nm = a.nm || pickName(s, p); hist(s, p, 'named'); } else if (op === 'tr') for (const p of T()) { const a = s.p[p]; if (!a.tr.includes(z[2]) && a.tr.length < 3) a.tr.push(z[2]); }
    else if (op === 'mk') for (const p of T()) { const a = s.p[p], k = z[2] === 'grown' ? (a.sx === 'm' ? 'chin' : 'cheek') : z[2]; if (!a.mk.includes(k)) { a.mk.push(k); hist(s, p, 'mark', { k }); } } else if (op === 'sc') for (const p of T()) { if (!s.p[p].sc.includes(z[2])) { s.p[p].sc.push(z[2]); hist(s, p, 'scar', { k: z[2] }); } }
    else if (op === 'im') for (const p of T()) s.p[p].im = 1; else if (op === 'job') for (const p of T()) s.p[p].jb = z[2]; else if (op === 'ed') up(s, w, 'ed', z[2]); else if (op === 'zi') for (const p of T()) s.p[p].zi = clamp(s.p[p].zi + z[2], 0, 5200); else if (op === 'wean') for (const p of T()) s.p[p].wn = 1; else if (op === 'nx') for (const p of T()) { if (s.p[p].nx >= 0) s.p[p].nx = Math.max(s.t, s.p[p].nx + z[2]); } else if (op === 'haz') for (const p of T()) buf(s, p, z[2], z[3], z[4]);
    else if (op === 'die') { for (const p of T()) if (s.die && alive(s, p) && roll(s, 1000, 'evd', key, j, p) < (s.era === 'now' ? Math.floor((z[3] + 4) / 8) : z[3])) kill(s, p, z[2]); } else if (op === 'flag') s.flag[z[1]] = z[2] === 'add' ? Math.min(9, (s.flag[z[1]] || 0) + 1) : z.length > 2 ? z[2] : 1; else if (op === 'want') s.want = z[1]; else if (op === 'away') for (const p of T()) { s.p[p].at = 'away'; hist(s, p, 'sold'); }
    else if (op === 'gone') { s.p[w].nx = s.p[w].sx === 'f' ? s.t + z[2] * 4 : -1; const sp = s.p[w].sp; if (sp) s.p[sp].nx = s.t + z[2] * 4; s.food = D(s.food * 6, 10); hist(s, w, 'away', { y: z[2] }); } else if (op === 'pox') smallpox(s, z[1], key); else if (op === 'fall') shift(s, 1); else if (op === 'rise') shift(s, -1);
    else if (op === 'official') { s.cls = s.so === 'town' ? 'official' : 'lord'; note(s, 'rose', w, { cls: s.cls }); hist(s, w, 'cls', { cls: s.cls }); } else if (op === 'free') { if (s.cls === 'bond') shift(s, -1); } else if (op === 'brandx') { if (s.era === 'song' && s.so !== 'herd' && !s.p[w].mk.includes('brand')) { s.p[w].mk.push('brand'); hist(s, w, 'mark', { k: 'brand' }); } }
    else if (op === 'guard') { if (!home(s).some(p => yr(s, p) >= 18)) { const y = 28 + roll(s, 14, 'gdy', key), g = adult(s, person(s, 'fm'[roll(s, 2, 'gd', key)], s.t - 4 * y, V.encode(founder(s, 'guard-' + key))), y); note(s, 'guard', g); } }
    else if (op === 'stepma') { const f = s.p[w].pa; if (f && here(s, f) && !s.p[f].sp) { const i = bring(s, mate(s, 'm', yr(s, f), 'step-' + key)); s.p[f].sp = i; s.p[i].sp = f; note(s, 'stepma', i); } }
    else if (op === 'foster') { const i = person(s, 'fm'[roll(s, 2, 'fsx', key)], s.t - 1, V.encode(founder(s, 'foster-' + key))), f = s.p[w].sx === 'f'; Object.assign(s.p[i], { ma: f ? w : s.p[w].sp, pa: f ? s.p[w].sp : w, ad: 1 }); note(s, 'foster', i); } else if (op === 'bury') bury(s, z[1], x); else if (op === 'heir') inherit(s, z[1], key); else if (F9.op(s, z)) ; else W.op(s, z, key, x); });
}
const REST = { head: 4, lord: 4, chief: 4, official: 4, merchant: 3, owner: 2, artisan: 2, common: 2, tenant: 1, labor: 1, low: 1, hand: 1, bond: 0 };
/** 照規矩送一個人要多少：[家當, 糧] */
function rites(s) { const r = REST[s.cls], g = [1, 2, 5, 12, 24][r], f = [3, 8, 16, 28, 44][r]; return s.era === 'clean' || s.era === 'now' ? [g + D(g, 2), D(f, 2)] : [g, f]; }
const shares = s => { const w = s.who, sons = ['farm', 'town', 'herd'].includes(s.so) && s.era !== 'now'; return [w, ...sibs(s, w).filter(q => alive(s, q))].sort((a, b) => s.p[a].b - s.p[b].b || (a < b ? -1 : a > b ? 1 : 0)).filter(p => !sons || s.p[p].sx === 'm' || p === w); };
function inherit(s, how, key) { const w = s.who, L = shares(s), n = L.length, g = s.goods, r = roll(s, 3, 'will', key); s.goods = { split: g - D(g * (n - 1), 2 * n), one: L[0] === w ? g : D(g * 4, 10), young: L[n - 1] === w ? g : D(g * 6, 10), will: n > 1 ? D(g * [10, 8, 5][r], 10) : g, stay: g, owner: D(g, 2), share: D(g * 7, 10) }[how]; if (how === 'stay') s.food += 6; if (how === 'one' && L[0] === w) { up(s, w, 'st', 8); s.name = clamp(s.name + 3, -50, 100); } hist(s, w, 'heir', { k: how, a: g, b: s.goods, n }); }
function bury(s, how, x) { const [g, f] = rites(s), c = { full: [g, f], plain: [0, D(f, 4)], kin: [0, D(f, 3)], own: [D(g, 2), D(f, 4)], debt: [s.goods, D(f, 2)] }[how]; s.goods = Math.max(0, s.goods - c[0]); s.food = Math.max(0, s.food - c[1]); if (x in s.p) { Object.assign(s.p[x], { lay: 0, bur: how }); hist(s, x, 'bury', { k: how }); } }
function smallpox(s, pct, key) { const k = soc(s).sick[1]; for (const p of home(s)) { const a = s.p[p], y = yr(s, p); if (a.im || roll(s, 100, 'pxi', key, p) >= pct) continue; note(s, 'pox', p); if (s.die && roll(s, 100, 'pxd', key, p) < k + (y < 2 ? 8 : y < 15 ? -4 : 2)) { kill(s, p, 'pox'); continue; } a.im = 1; up(s, p, 'hp', -20); if (roll(s, 100, 'pxs', key, p) < 60 && !a.sc.includes('pox')) a.sc.push('pox'); } }
function odds(s, o) { const a = s.p[s.who], z = [...o.e, ...(o.ok || [])].find(q => q[0] === 'sk' && q[1] === 'me'), g = o.g || ''; return clamp(o.p + (z && yr(s, s.who) >= 8 ? clamp(D(a.sk[z[2]] - 30, 4), -8, 15) : 0) + (g === 'r' && a.tr.includes('bold') || g === 's' && a.tr.includes('wary') ? 6 : 0) + (a.tr.includes('curi') ? 3 : 0), 3, 97); }
const opts = (s, e) => EV[e.k].opts.filter(o => (o.if || []).every(c => test(s, c, e.x)) && !(o.to && e.h.to < 0));
function choose(s, i, k) {
  const e = s.ev.find(z => z.i === i); need(e, 'STALE'); const o = opts(s, e).find(z => z.k === k); need(o, 'BAD_ARGS'); s.ev.splice(s.ev.indexOf(e), 1); const w = s.who, key = `${i}.${k}`; let r = 1; if (own(e, 'h')) s.w.cur = e.h;
  apply(s, o.e, e.x, key); if (own(o, 'p') && alive(s, w)) { r = +(roll(s, 100, 'odds', key) < odds(s, o)); apply(s, r ? o.ok : o.no, e.x, key + 'z'); }
  if (own(s, 'w')) delete s.w.cur; const d = { e: e.k, o: k, r, x: e.x }; s.log.push([s.t, 'did', w, d]); return { ...d };
}
function prefer(s, e, pol) { const l = opts(s, e); if (e.k.startsWith('tr_') || e.k === 'grab') return l[roll(s, l.length, 'pf', e.i)].k; for (const o of l) if (pol === 'c' && o.e.some(z => z[0] === 'conc') && roll(s, 100, 'pc', e.i) < 16) return o.k; for (const g of [pol, 'c', 's']) for (const o of l) if (o.g === g) return o.k; return l[0].k; }

// ---------- 換一個人 ----------
function heirs(s) { if (!s.over) return []; const w = s.who, H = home(s), K = kids(s, w), S = sibs(s, w), l = [...K.filter(p => H.includes(p)), ...S.filter(p => H.includes(p)), ...H.filter(p => !K.includes(p) && !S.includes(p))]; let out = l.filter(p => yr(s, p) < 60); if (!out.length) out = l; return [...out, ...[...K, ...S].filter(p => s.p[p].at === 'away'), ...(H.some(p => fertile(s, p) && yr(s, p) < 42) ? ['next'] : [])]; }
function follow(s, to) {
  need(s.over && !going(s), 'STALE'); need(heirs(s).includes(to), 'BAD_ARGS'); const old = s.who; s.ev = []; s.aim = '';
  if (to === 'next') { need(F9.ready(s, 24), 'NO_FACTS'); const m = home(s).find(p => fertile(s, p) && yr(s, p) < 42); s.p[m].nx = Math.min(s.p[m].nx, s.t + 3); s.who = ''; for (let i = 0; i < 24; i++) { tick(s, m); if (going(s) || !here(s, m) || !fertile(s, m) && s.p[m].pg < 0) break; }
    if (!going(s)) { s.who = old; s.over = 1; note(s, 'nonext', m); if (!heirs(s).length) s.end = 1; return; } s.over = 0; s.gen += +(s.p[m].ma === old || old === m || old === s.p[m].sp); return; }
  s.gen += +(old === s.p[to].ma || old === s.p[to].pa); s.who = to; s.nat = {}; s.dwx = 0; s.over = 0; s.flag = 'debt' in s.flag ? { debt: s.flag.debt } : {}; if (s.p[to].at === 'away') { for (const p of home(s)) s.p[p].at = 'away'; s.p[to].at = 'home'; s.food = D(cl(s).food * 7, 10); s.goods = D(cl(s).goods, 2); } if (yr(s, to) >= grown(s)) s.flag.grown = 1; W.ensure(s, to); note(s, 'follow', to);
}

// ---------- 對外 ----------
function risk(s, p) { const c = {}, q = qa(s, p); for (let j = 0; j < (q < 4 ? 1 : 4); j++) for (const [k, v] of Object.entries(causes(s, p, mod4(s.t + 1 + j)))) c[k] = (c[k] || 0) + v; return { m: Math.min(999, D(sum(Object.values(c)), 10000)), top: Object.keys(c).filter(k => c[k]).sort((a, b) => c[b] - c[a] || (a < b ? -1 : 1)).slice(0, 3) }; }
function view(s) {
  const w = s.who, H = home(s), n = H.length ? sum(H.map(p => eats(yr(s, p)))) : 1, ok = !!w && !s.over && !going(s);
  return { t: s.t, who: w, q: w ? qa(s, w) : -1, stage: w ? stage(s, w) : '', self: +(!!w && yr(s, w) >= grown(s)), months: D(s.food * 3, Math.max(1, n)), home: H, risk: ok ? risk(s, w) : {}, heirs: heirs(s), aim: ok ? (own(B.aims[stage(s, w)], s.aim) ? s.aim : aim0(s)) : '', aims: ok ? Object.keys(B.aims[stage(s, w)]) : [], ev: s.ev.map(e => ({ i: e.i, k: e.k, x: e.x, o: opts(s, e).map(o => [o.k, own(o, 'p') ? odds(s, o) : -1]) })), lab: going(s) ? L.labOpts(s.lab.x) : [], wd: W.on(s) ? W.view(s) : {}, seek: +(ok && !W.on(s) && may(s)) };
}
const may = s => { const w = s.who, a = s.p[w], l = s.seen[`${w}.wd`]; return yr(s, w) >= 18 && yr(s, w) < 60 && !a.sp && l !== s.t; };
function act(s, op, a) {
  need(!s.end, 'OVER'); a = a || {}; if (op === 'world') return F9.feed(s, a); if (op === 'lab') { need(going(s) && str(a.k) && L.labOpts(s.lab.x).includes(a.k), 'BAD_ARGS'); labStep(s, a.k); return {}; } if (op === 'labauto') { need(going(s), 'STALE'); while (going(s)) labStep(s, L.labAuto(s.lab.x)); return {}; }
  need(!going(s), 'LAB'); if (op === 'wed') { need(W.on(s) && str(a.k), 'BAD_ARGS'); return W.choose(s, a.k); } if (op === 'wedauto') { need(W.on(s), 'STALE'); const by = a.by === undefined ? 'c' : a.by; need(['c', 's', 'r'].includes(by), 'BAD_ARGS'); W.auto(s, by); return {}; } need(!W.on(s), 'WED'); if (op === 'seek') { need(!s.over, 'GONE'); need(may(s), 'BAD_ARGS'); W.start(s, s.who); return {}; }
  if (op === 'follow') { need(str(a.to), 'BAD_ARGS'); follow(s, a.to); return {}; } need(!s.over, 'GONE'); if (op === 'choose') { need(int(a.i) && str(a.k), 'BAD_ARGS'); return choose(s, a.i, a.k); } if (op === 'aim') { need(str(a.k) && own(B.aims[stage(s, s.who)], a.k), 'BAD_ARGS'); s.aim = a.k; return {}; }
  if (op === 'name') { const q = s.p[s.who]; need(L.nameOk(a.nm) && q.nd, 'BAD_ARGS'); q.nm = a.nm; return {}; }
  if (op === 'pass') { const by = a.by === undefined ? '' : a.by; need(['', 'c', 's', 'r'].includes(by), 'BAD_ARGS'); need(!s.ev.length || by, 'WAIT'); const n = s.ev.length; while (s.ev.length && !s.over) { choose(s, s.ev[0].i, prefer(s, s.ev[0], by)); if (W.on(s)) W.auto(s, by); } if (!s.over && !F9.ready(s, span(s))) { need(n > 0, 'NO_FACTS'); return { wait: 1 }; } if (!s.over) go(s); return {}; } need(false, 'BAD_OP');
}
class Life {
  constructor(o, cmds = []) { this.o = { ...o }; this.s = genesis(this.o); this.cmds = []; for (const c of cmds) this.send(...c); }
  send(op, a) { const s = copy(this.s), r = act(s, op, a); s.v += 1; this.s = s; this.cmds.push([op, a ? copy(a) : {}]); return r; }
  save() { return { schema: 1, o: { ...this.o }, cmds: copy(this.cmds), digest: V.digest(this.s) }; }
  static load(d) { const g = new Life(d.o, d.cmds); need(V.digest(g.s) === d.digest, 'SAVE_MISMATCH'); return g; }
}
function auto(o, by = 'c', stop = 9999) { const s = genesis(o); for (let i = 0; i < 400; i++) { if (going(s)) act(s, 'labauto', {}); else if (W.on(s)) act(s, 'wedauto', { by }); else if (s.over || qa(s, s.who) >= stop) break; else act(s, 'pass', { by }); } return s; }
W = (root.WedCore || require('./wed_core.js'))({ roll, need, clamp, note, hist, up, yr, here, alive, kids, sibs, home, cl, soc, person, adult, bring, mate, founder, cmp, own, CHAIN, test, apply, odds, pickName, ripe, inks, get B() { return B; } }, V);
R = (root.GrowCore || require('./grow_core.js'))({ roll, yr, home, stage, cl, up, learn, poorHome, base: () => B }, V);
F9.bind({ get W() { return W; }, get B() { return B; }, going, note, hist, home, up, buf, yr, qa, poorHome, kill, shift });
root.Saga = { burial: rites, shares, span, year: s => F9.year(s), fits, W, R, ripe, grown, inks, may, act, genesis2: genesis, rites: () => ORD.map(k => EV[k]).filter(e => e.kind === 'rite'), init(b, e, pool, w, g, f) { B = b; if (f) { F9.init(f); Object.assign(b.cause, f.cause); } W.init(w); R.init(g); EV = Object.fromEntries(e.list.map(x => [x.k, x])); ORD = e.list.map(x => x.k); if (f) for (const x of f.list) EV[x.k] = x; POOL = { ...pool, ...b.pool }; }, Life, auto, view, risk, opts, odds, qa, yr, kids, sibs, home, order, alive, here, stage, heirs, going, soc, cl, tends, causes, LAB, midDna: (s, t) => V.encode(V.founder(s.seed, 'mid-' + t, POOL)), kidDna: seed => V.encode(V.child(seed, 'k', V.founder(seed, 'mid-m', POOL), V.founder(seed, 'mid-f', POOL))), get B() { return B; }, get EV() { return EV; }, SK };
if (typeof module !== 'undefined') module.exports = root.Saga;
})(typeof globalThis !== 'undefined' ? globalThis : this);
