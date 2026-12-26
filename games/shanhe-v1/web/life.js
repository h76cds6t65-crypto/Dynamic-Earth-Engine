/* 人的來處：備孕、孕期、生產、新生兒、創建人物。逐函式對應 src/life_candidate.py，兩邊狀態雜湊必須相同。
   core.js 載入時把內部函式交給 ValleyLife(V)，拿回這一組。 */
(function (root) {
'use strict';
root.ValleyLife = V => {
const { D, keys, clamp, need, u32, sha, child, express, encode, decode, rel, relAdd, loadAdd, learn, note, move, flag, bump, nid, roll, temper, skill, holder, remember, pop, season, tie, setTie, grown, purse, traits, person, W: WW, BD: BB } = V, sum = l => l.reduce((a, b) => a + b, 0);
let T = null; const AXN = 8, isInt = x => typeof x === 'number' && Number.isInteger(x), AX = a => WW().axes.indexOf(a), str = x => typeof x === 'string', own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
const COST = { family: 1, family_off: 0, tell_preg: 0, prenatal: 1, nourish: 0, ease: 0, plan_birth: 0, labor: 0, hold: 1, care_plan: 0, visit: 1, prepare: 0, tend_ill: 1, bury: 1 };
const rr = (key, mod, ...p) => u32(sha([key, ...p].join('|'))) % mod, meta = (s, p) => s.who[p] || WW().people[p] || {}, sex = (s, p) => meta(s, p).sex || '', likes = (s, p) => s.who[p] ? s.who[p].likes || '' : BB().likes[p] || '';
const tiny = (s, p) => s.people[p].age < 3, job = (s, p) => T.jobs[(s.who[p] || {}).jk || ''] || {}, parents = (s, p) => { const m = meta(s, p); return [m.mother || '', m.father || ''].filter(Boolean); };
function kin(s, a, b) { if ((BB().kin[a] || []).includes(b)) return true; const x = parents(s, a), y = parents(s, b); if (x.includes(b) || y.includes(a) || x.some(q => y.includes(q))) return true; return x.some(q => parents(s, q).includes(b)) || y.some(q => parents(s, q).includes(a)); }
const EK = () => T.eras.map(e => e.k), era = s => T.eras[EK().indexOf(s.era.k)], fitEra = e => { e = e || { k: T.era0, die: 1 }; need(typeof e === 'object' && !Array.isArray(e) && str(e.k) && EK().includes(e.k) && (e.die === 0 || e.die === 1), 'BAD_ARGS'); const o = { k: e.k, die: e.die }; if ('sky' in e) { need(Array.isArray(e.sky) && e.sky.length === 2 && e.sky.every(x => Number.isInteger(x) && x >= 50 && x <= 150), 'BAD_ARGS'); o.sky = [...e.sky]; } return o; };
const bag = (E, care) => { const l = E.bag[care >= 60 ? '60' : care >= 40 ? '40' : ''] || []; return l.length ? l : care >= 60 ? E.bag['40'] || [] : []; };
const weeks = k => 2 + D(k * 10, 7), house = (s, v) => ['me', 'mate'].filter(p => p in s.people && s.people[p].home === v).length;
const nameOk = x => str(x) && [...x].length >= 1 && [...x].length <= 8 && x === x.trim() && [...x].every(c => /\p{L}/u.test(c) || c === ' ' || c === '·');

// ---------- 身體的底子 ----------
function weight(e, em, sx, k, nt, key) { const w = 3250 + (e.B01 - 128) * 2 + (e.B02 - 128) + (e.B05 - 128) * 2 + (em.B01 - 128) * 2 + (sx === 'm' ? 100 : 0) + rr(key, 401, 'w') - 200; return clamp(D(D(w * T.ga[String(clamp(k, 21, 28))], 1000) * (780 + D(220 * clamp(nt, 0, 110), 100)), 1000), 1100, 5200); }

// ---------- 生產 ----------
function labNew(key, e, em, sx, k, nt, pos, par, vig, load, age, care, mate, clot, er = 1, kit = [], die = 1, tox = 0, dead = 0) {
  const w = weight(e, em, sx, k, nt, key), g = weeks(k); care = Math.min(care, T.eras[er].cap); const tight = 17 + D(Math.max(0, w - 3300), 16) + D(Math.max(0, 120 - em.B01), 4) + D(Math.max(0, 120 - em.B02), 4) + (pos === 'back' ? 14 : 0) + (par ? -8 : 6);
  return { key, st: 'open', n: 0, r: 0, hrs: 0, h0: rr(key, 24, 'h0'), dil: 0, desc: 0, pw: clamp(62 + D(vig - 60, 3) + D(nt - 80, 4) - D(load, 40) - Math.max(0, age - 37) * 2, 20, 95),
    baby: clamp(92 - Math.max(0, 37 - g) * 6 - D(100 - nt, 5) - (pos === 'breech' ? 10 : 0), 30, 95), pos, pos0: pos, seen: 0, water: 0, tear: 0, bleed: 0, b: 0, c1: -1, c5: -1, soup: 0, care, mate, par, clot, load, w, len: 350 + D(w * 45, 1000), g, sex: sx, mom: '', log: [[0, 'begin', { g }]],
    era: er, kit: [...new Set(kit)].sort(), die, tox, quiet: 0, dead, why: dead ? 'still' : '', stuck: +(rr(key, 1000, 'stuck') < tight), hard: 0, cord: +(rr(key, 1000, 'cord') < 24), hands: 0, held: +(rr(key, 1000, 'held') < 24 + (g < 36 ? 16 : 0)), soft: 0, cut: '', tet: 0, fever: 0, worn: 0, inside: 0, mwhy: '' };
}
function labOpts(x) {
  const st = x.st, E = T.eras[x.era], kit = x.kit, has = k => kit.includes(k), on = (c, ...k) => c ? k : []; if (st === 'open') return ['walk', 'lie', ...on(x.soup < 2, 'soup'), ...on(x.mate, 'hold'), ...on(x.care >= 30, 'feel'), 'early'];
  if (st === 'push') return ['push', 'rest', ...on(has('rope') || has('pole'), 'rope'), 'squat', ...on(x.care >= 30 && x.pos !== 'trans', 'guide'), ...on(x.care >= 40 && x.pos === 'trans', 'turn'), ...on(has('forceps') && x.care >= 55 && x.stuck && x.hard && !x.dead && x.pos !== 'trans', 'forceps'), ...on(x.dead && x.care >= 30 && x.hard, 'take'), ...on(x.mate, 'press'), ...on(x.era >= 4 && x.r && !x.dead && (x.hard || x.pos !== 'ok' || x.baby < 58 || x.tox || x.r > 4), 'csec')];
  if (st === 'first') return ['dry', 'clear', 'blow', 'wash', 'wait']; if (st === 'cut') return E.cuts.filter(k => !['flint', 'burn', 'boil'].includes(k) || has({ flint: 'flint', burn: 'moxa', boil: 'boil' }[k]));
  if (st === 'after') return [...on(!x.dead, 'nurse'), 'rub', 'med', ...on(x.held && x.r && x.care >= 40 && x.era, 'lower'), 'pull', 'wait']; return [];
}
const cry = b => clamp(D(b * 10, 95), 0, 10), cryWord = z => z <= 2 ? 0 : z <= 5 ? 1 : z <= 7 ? 2 : 3;
function labOver(x, why, say) { if (!x.die) { x.mom = 'crit'; return false; } say('dead-' + why); x.mom = 'dead'; x.mwhy = why; if (x.st === 'open' || x.st === 'push') { x.dead = 1; x.inside = 1; x.why = 'still'; } x.st = 'name'; x.r = 0; return true; }
function labFit(x, n, say) { say('fit'); x.baby -= 25; x.pw = Math.max(0, x.pw - 25); x.tox = 2; if (rr(x.key, 100, 'fit-end', n) < T.eras[x.era].fit && labOver(x, 'fit', say)) return true; say('fit-over'); return false; }
function labBlood(x) { const a = rr(x.key, 1000, 'atony'); x.soft = +(a < 26); x.bleed = clamp(x.bleed + 14 + rr(x.key, 22, 'bleed') + (a < 90 ? 24 : 0) + (a < 26 ? 22 : 0) + (x.w > 4000 ? 10 : 0) + (x.hrs > 16 ? 8 : 0) + 15 * x.clot, 0, 91); }
function labAct(x, k) {
  need(labOpts(x).includes(k), 'BAD_ARGS'); const eff = [], n = x.n; x.n += 1; x.r += 1; const hd = x.care, bad = x.pos !== 'ok', E = T.eras[x.era], kit = x.kit, has = q => kit.includes(q), soft = +(has('cloth') || has('hide')), say = (c, d = {}) => { x.log.push([x.hrs, c, d]); };
  const silent = () => { if (x.baby > 0 || x.dead) return; if (x.die) { x.dead = 1; x.why = 'still'; if (x.seen) say('silent'); } else x.baby = 8; };
  if (x.st === 'open') {
    x.hrs += 3; let p = 22 + Math.min(14, x.par * 14) + D(x.pw - 50, 6) - (bad ? 6 : 0) - D(Math.max(0, x.load - 600), 60) + D(hd, 14) + rr(x.key, 9, 'open', n) - 4;
    if (k === 'walk') { p += 9; x.pw -= 8; } else if (k === 'lie') { p -= 4; x.pw += 9; x.quiet = 1; } else if (k === 'soup') { x.pw += 13; x.soup += 1; eff.push(['grain', 1]); } else if (k === 'hold') { p += 3; x.pw += 2; x.load = Math.max(0, x.load - 80); eff.push(['load', -25]); } else if (k === 'early') { p += 1; x.pw -= 20; x.baby -= 6; x.tear += 1; }
    if (k !== 'feel') say(k); else { x.seen = 1; x.hands += 1; say('feel-' + x.pos); if (x.dead) say('silent'); if (bad && !x.dead) { const ok = rr(x.key, 100, 'turn', n) < (x.pos === 'back' ? hd - 10 : x.pos === 'breech' ? hd - 45 : hd - 58) + E.turn; say(ok ? 'turn' : 'noturn'); if (ok) x.pos = 'ok'; } }
    x.pw = clamp(x.pw - 6, 0, 100); x.baby = Math.min(100, x.baby - (x.pos !== 'ok' ? 5 : 3)); x.dil = Math.min(100, x.dil + Math.max(4, p));
    if (x.tox === 1 && (x.r === 2 && rr(x.key, 100, 'fit', 1) < (x.quiet ? 14 : 26) || x.r === 4 && !x.quiet && rr(x.key, 100, 'fit', 2) < 14) && labFit(x, n, say)) return eff;
    silent(); if (!x.water && x.dil >= 45) { x.water = 1; say('water'); } if (x.r >= 9) x.dil = 100; if (x.dil >= 100) { x.st = 'push'; x.r = 0; say('full'); }
  } else if (x.st === 'push') {
    let trans = x.pos === 'trans', hold = !!(x.stuck && !x.dead || trans), ok = false, ease = 6; const slow = x.hard > 0; x.hrs += slow ? 3 : 1;
    let p = 22 + Math.min(20, x.par * 20) + D(x.pw - 40, 4) - D(Math.max(0, x.w - 3400), 100) - (x.pos === 'breech' ? 10 : bad ? 4 : 0) - x.tear * 3 + rr(x.key, 9, 'push', n) - 4;
    if (k === 'push') { p += 12; x.pw -= 9; } else if (k === 'rest') { p -= 8; x.pw += 12; x.baby += 3; ease = 3; } else if (k === 'squat') { p += 8; x.pw -= 3; ease = 11; } else if (k === 'rope') { p += 12; x.pw -= 4; ease = 14; } else if (k === 'guide') { p += 2; x.bleed -= 8; x.hands += 1; } else if (k === 'press') { p += 24; x.baby -= 14; x.bleed += 24; ease = 16; }
    else if (k === 'csec') { hold = trans = false; x.stuck = 0; x.pos = 'ok'; x.cord = 0; p = 100; x.baby += 8; x.tear += 1; x.bleed += 8; x.pw = Math.max(20, x.pw); }
    else if (k === 'turn') { ok = rr(x.key, 100, 'arm', n) < clamp(hd - 24 + E.turn, 4, 85); x.hands += 2; x.pw -= 8; x.baby -= 6; p = 0; if (ok) { x.pos = 'ok'; trans = false; hold = false; x.stuck = 0; x.hard = 0; } }
    else if (k === 'forceps') { ok = rr(x.key, 100, 'forceps', n) < clamp(30 + D(hd * 7, 10), 10, 92); x.hands += 1; x.tear += 1; x.bleed += 10; x.baby -= 6; if (ok) { hold = false; x.stuck = 0; p = 100; } }
    else if (k === 'take') { ok = rr(x.key, 100, 'take', n) < clamp(38 + D(hd, 2) + E.turn, 15, 92); x.hands += 2; x.tear += 2; x.bleed += 8; x.pw -= 6; p = 0; if (ok) { hold = false; trans = false; x.stuck = 0; x.desc = 100; } }
    if (has('tub') && (k === 'push' || k === 'squat')) x.pw += 3; say(!['turn', 'forceps', 'take'].includes(k) ? k : k === 'turn' ? (ok ? 'turned' : 'noturned') : ok ? k : 'no' + k);
    if (hold && !trans && x.desc >= 55 && rr(x.key, 100, 'free', n) < ease) { x.stuck = 0; hold = false; say('free'); }
    x.pw = clamp(x.pw - 6, 0, 100); x.baby = Math.min(100, x.baby - (x.pos === 'breech' ? 8 : 5) - (slow ? 6 : 0) - (x.cord ? 13 : 0)); if (x.cord && x.r === 1 && x.seen && !x.dead) say('slow'); x.desc = Math.min(trans ? 20 : hold ? 65 : 100, x.desc + Math.max(3, p));
    if (x.tox === 1 && x.r === 1 && rr(x.key, 100, 'fit', 3) < (x.quiet ? 5 : 12) && labFit(x, n, say)) return eff;
    if (hold && x.desc >= (trans ? 20 : 65)) { if (!x.hard) { say(trans ? 'arm' : 'stuck'); x.seen = 1; } x.hard += 1; } silent(); if (hold && x.dead && !trans) { hold = false; x.stuck = 0; }
    if (x.hard && x.dead && x.desc < 100) { x.worn += 1; x.bleed += 3; if (rr(x.key, 100, 'pass', n) < (trans ? 6 : 30)) x.desc = 100; else if (x.worn >= 4 && rr(x.key, 100, 'worn', n) < 22 + x.worn * 6 - D(x.pw, 5) && labOver(x, 'worn', say)) return eff; else if (x.worn >= 9) x.desc = 100; }
    else if (!hold && x.desc < 100 && (x.r >= 7 || x.pw <= 0) && !trans) { x.desc = 100; x.bleed += 12; x.baby -= 8; silent(); say('spent'); } else if (x.desc < 100 && x.hard >= 14) { x.desc = 100; x.baby = Math.min(x.baby, 12); silent(); }
    if (x.desc >= 100) {
      x.stuck = 0; x.r = 0; if (x.dead) { x.st = 'after'; x.c1 = x.c5 = 0; say('still', { sex: x.sex, w: x.w }); labBlood(x); }
      else { x.b = clamp(x.baby + rr(x.key, 21, 'breath') - 10 - (x.w < 2000 ? 15 : x.w < 2500 ? 6 : 0) - (x.pos === 'breech' ? 8 : 0), 3, 100); x.st = 'first'; x.c1 = cry(x.b); say('born', { sex: x.sex, w: x.w, len: x.len }); say('cry1', { t: cryWord(x.c1) }); }
    }
  } else if (x.st === 'first') {
    const b = x.b, d = { dry: 14 + 3 * soft + (has('straw') ? 2 : 0), clear: b < 65 ? 10 : 2, blow: b < 45 ? 10 + D(hd, 3) : -4, wash: -8, wait: -2 }[k]; say(k); x.b = clamp(b + 6 + d - (b < 22 ? 6 : 0), 3, 100);
    if (x.r >= 2) { x.c5 = cry(x.b); say('cry5', { t: cryWord(x.c5) }); x.r = 0; if (x.era >= 4 && x.b < 32 && rr(x.key, 100, 'nicu') < 90) { x.b = 45; say('nicu'); } if (x.b < 32 && rr(x.key, 32, 'air') >= x.b && x.die) { x.dead = 1; x.why = 'breath'; say('lost'); x.st = 'after'; labBlood(x); } else x.st = 'cut'; }
  } else if (x.st === 'cut') { x.cut = k; say('cut-' + k); x.tet = +(rr(x.key, 1000, 'tet') < D(T.cut[k][2] * (soft ? 80 : 100), 100)); x.st = 'after'; x.r = 0; labBlood(x); }
  else if (x.st === 'after') {
    const h = E.herb; let d = { nurse: x.b >= 40 ? -12 : -4, rub: -14, med: -(has('ergot') ? 30 : h), pull: 16, wait: 4, lower: 0 }[k]; if (k !== 'lower') say(k); if (k === 'med' && !has('herb') && !has('ergot')) eff.push(['med', 1]);
    if (x.held) { if (k === 'lower') { x.hands += 3; const ok = rr(x.key, 100, 'lower', n) < clamp(42 + D(hd, 2), 20, 95); say(ok ? 'lowered' : 'nolower'); x.held = +!ok; d = ok ? -4 : 8; } else if (rr(x.key, 100, 'loose', n) < { nurse: 22, rub: 20, med: 20, pull: 38, wait: 8 }[k]) { x.held = 0; say('placenta'); } if (x.held) { d += 13; if (x.r === 1) say('held'); } } else if (x.r === 1) say('placenta');
    if (k === 'pull' && rr(x.key, 100, 'torn', n) < 14) { d += 34; say('torn'); }
    if (x.soft) { if (rr(x.key, 100, 'firm', n) < { nurse: 18, rub: 14 + D(hd, 5) + h, med: 14 + h * 2, pull: 0, wait: 5, lower: 10 }[k]) { x.soft = 0; say('firm'); } else { d += 17; if (x.r <= 2) say('soft'); } }
    x.bleed = clamp(x.bleed - 3 + d, 0, 100); if (x.era >= 4 && x.bleed >= 70 && rr(x.key, 100, 'drip') < 98) { x.bleed = 40; x.soft = 0; say('blood'); } if (x.bleed >= 92 && labOver(x, 'blood', say)) return eff;
    if (x.r >= 2 && !x.held && !(x.soft && x.bleed >= 28) || x.r >= 6) {
      if (x.held) { x.hands += 14; say('left'); } x.mom = x.bleed >= 55 ? 'crit' : x.bleed >= 28 ? 'weak' : 'ok'; say(x.mom); x.st = 'name'; x.r = 0;
      x.fever = D(D(D((6 + x.hands * 4 + x.tear * 4 + (x.hrs > 26 ? 12 : 0) + { ok: 0, weak: 6, crit: 16 }[x.mom]) * (100 - (has('straw') ? 14 : 0) - (soft ? 14 : 0)), 100) * E.clean, 100) * (has('boil') ? 50 : 100), 100);
    }
  } return eff;
}
const own2 = x => x.kit.includes('herb') || x.kit.includes('ergot');
function labBest(x, soup = 1, med = 1) {
  const o = labOpts(x), h = k => o.includes(k), grab = h('rope') ? 'rope' : 'squat'; if (x.st === 'open') { if (h('feel') && !x.seen) return 'feel'; if (x.tox === 1 && x.care >= 40 && !x.quiet) return 'lie'; if (x.pw < 38) return h('soup') && soup ? 'soup' : 'lie'; if (x.load > 450 && h('hold')) return 'hold'; return x.pw > 55 ? 'walk' : h('hold') ? 'hold' : 'lie'; }
  if (x.st === 'push') { if (h('csec')) return 'csec'; for (const k of ['take', 'turn', 'forceps']) if (h(k)) return k; if (x.pw < 22) return 'rest'; if (x.hard) return grab; if (h('guide') && x.desc >= 60) return 'guide'; return x.pw > 45 ? 'push' : grab; }
  if (x.st === 'first') return x.b < 45 && x.r ? (x.care >= 40 ? 'blow' : 'clear') : x.b >= 30 || x.r === 0 && x.care < 40 ? 'dry' : 'blow'; if (x.st === 'cut') return o.find(k => k !== 'bite' || x.care >= 55 || !h('knife')); if (h('lower')) return 'lower';
  if (x.bleed >= 45 && (med || own2(x))) return 'med'; return x.r === 0 && x.b >= 40 && h('nurse') ? 'nurse' : 'rub';
}
function labAuto(x, soup = 1, med = 1) { const o = labOpts(x).filter(k => (k !== 'soup' || soup) && (k !== 'med' || med || own2(x)) && !['take', 'forceps', 'turn', 'lower', 'csec'].includes(k)); return rr(x.key, 100, 'auto', x.n) < clamp(45 + x.care + T.eras[x.era].know, 40, 98) ? labBest(x, soup, med) : o[rr(x.key, o.length, 'pick', x.n)]; }
const vigor = (x, e) => clamp(24 + x.c5 * 4 + D(x.w - 2500, 60) - Math.max(0, 37 - x.g) * 3 + D(e.V08 - 128, 12), 8, 95);
const record = (x, t, place, by, wth, syn, more = {}) => ({ t, h: (x.h0 + x.hrs) % 24, hrs: x.hrs, g: x.g, w: x.w, len: x.len, pos: x.pos0, turned: +(x.pos0 !== x.pos), c1: x.c1, c5: x.c5, mom: x.mom, cut: x.cut, place, by, wth, syn, ...more });
function past(seed, p, dna, mdna, sx, age, opt, er = 1, die = 1, alive = 0) {
  const key = [seed, 'past', p].join('|'), B = T.born, o = opt || {}, E = T.eras[er], kind = o.kind || ['easy', 'back', 'breech', 'early'][rr(key, 100, 'kind') < 72 ? 0 : 1 + rr(key, 3, 'kind2')], year = o.year || ['plenty', 'fair', 'hunger'][Math.min(2, D(rr(key, 5, 'year'), 2))], by = o.by || ['gran', 'gran', 'neigh', 'healer', 'alone'][rr(key, 5, 'by')], place = o.place || ['home', 'home', 'home', 'field', 'boat', 'high'][rr(key, 6, 'place')];
  const e = express(dna), em = express(mdna), g = B.kind[kind], k = { 40: 27, 39: 26, 35: 23 }[g[1]], care = B.by[by][1], kit = [...bag(E, care), ...(E.tools.includes('straw') && by !== 'alone' ? ['straw'] : [])]; let x = null;
  for (let n = 0; n < 60; n++) { x = labNew(key + (n ? '|' + n : ''), e, em, sx, k, B.year[year][1], g[2], rr(key, 3, 'par'), 60, 260, 27, care, +(by !== 'alone'), e.M04, er, kit, n < 59 ? die : 0); if (kind === 'stuck') x.stuck = 1; while (x.st !== 'name') labAct(x, labAuto(x)); if (!x.dead && !x.tet && (x.mom !== 'dead' || !alive)) break; }
  const se = 'se' in o ? o.se : rr(key, 3, 'se'), v = vigor(x, e); return [record(x, -36 * age, place, by, [], 1, { kind, year, se }), clamp(50 + D(v - 50, 2), 15, 90)];
}

// ---------- 懷孕 ----------
function conceive(s, m, f, t0, par) { const i = nid(s, 'k'), A = decode(s.people[m].dna), B = decode(s.people[f].dna), z = roll(s, 1000, 'pos', i), q = Math.max(0, s.t - t0); s.preg[i] = { m, f, t0, due: t0 + T.term + roll(s, 3, 'due', i) - 1, dna: encode(child(s.seed, 'born-' + i, A, B)), sex: roll(s, 1000, 'sex', i) < 512 ? 'm' : 'f', n: D(q * 9, 5), q, strain: 10, know: [], plan: '', chk: 0, pos: z < 846 ? 'ok' : z < 956 ? 'back' : z < 992 ? 'breech' : 'trans', ease: 0, fed: -1, work: 0, par, kit: [], did: [-1, 0], dead: -1, tox: +(roll(s, 1000, 'tox', i) < (par ? 24 : 58) + (s.people[m].age >= 35 ? 22 : 0)) }; return i; }
const bearing = (s, p) => keys(s.preg).find(i => s.preg[i].m === p) || '', newborn = (s, p) => keys(s.people).find(c => s.people[c].baby && s.people[c].baby.m === p) || '', births = (s, p) => keys(s.people).filter(c => parents(s, c).includes(p)).length;
function fare(s, p) { if (p === 'me' || p === 'mate') return flag(s, 'me_empty') ? 0 : 2; const x = s.vill[s.people[p].home]; return x.short * 5 > pop(x) ? 0 : x.short ? 1 : 2; }
const shenN = s => ['shen-he', 'shen-miao', 'shen-po'].filter(p => p in s.people).length, uniq = l => [...new Set(l)].sort();
const nut = P => Math.min(110, D(P.n * 50, Math.max(1, P.q))), reach = (s, a, b) => s.people[a].home === s.people[b].home || !s.road;
const helpers = (s, m) => keys(s.people).filter(p => p !== m && grown(s, p) && reach(s, p, m) && skill(s, p, 'care') >= 25).sort((a, b) => skill(s, b, 'care') - skill(s, a, 'care') || (a < b ? -1 : 1));
const elder = (s, m) => keys(s.people).find(p => p !== m && s.people[p].age >= 50 && s.people[p].home === s.people[m].home && (kin(s, m, p) || rel(s, m, p)[0] >= 60)) || '';
const know = (s, P, p) => { if (!P.know.includes(p)) P.know = [...P.know, p].sort(); }, life = (s, p, code, d = {}) => { if (p in s.people) s.people[p].life.push([s.t, code, d]); }, best = (l, f) => l.reduce((a, b) => { const x = f(a), y = f(b); return y > x || y === x && b > a ? b : a; });
function lose(s, i, k) {
  const P = s.preg[i], { m, f } = P, old = s.people[m].age >= 35, t = s.t; if (!s.era.die || P.dead >= 0) return false;
  if (k > 3 && k < 13) { if (roll(s, 1000, 'lose', i, t) >= 7 + D(P.strain, 6) + (nut(P) < 60 ? 6 : 0) + (old ? 8 : 0)) return false; delete s.preg[i]; note(s, 'miscarry', uniq([m, ...P.know]), { who: m }); loadAdd(s, m, 130); s.people[m].weak = Math.max(s.people[m].weak, t + 2); life(s, m, 'miscarry'); mourn(s, m, '', 6, 8); if (P.know.includes(f) && f in s.people) loadAdd(s, f, 70); return true; }
  if (k >= 14 && roll(s, 1000, 'lose', i, t) < 1 + D(P.strain, 28) + (nut(P) < 60 ? 2 : 0) + (P.tox ? 5 : 0) + (old ? 1 : 0)) { P.dead = t; note(s, 'no-move', [m], { who: m }); loadAdd(s, m, 80); } return false;
}
function carry(s) {
  const t = s.t; for (const i of keys(s.preg)) {
    const P = s.preg[i], m = P.m, f = P.f, k = t - P.t0, z = fare(s, m), q = s.people[m], x = s.vill[q.home]; if (P.f !== s.ctrl && P.m !== s.ctrl && z === 2 && k % 2 === 0) P.fed = t;
    P.n += Math.min(3, z + +(P.fed === t)); P.q += 1; P.strain = clamp(P.strain + (z === 0 ? 6 : z === 1 ? 3 : 0) + (q.load >= 700 ? 8 : q.load >= 400 ? 4 : 0) + (P.ease ? 0 : 3) + 7 * P.work + (x.wet ? 14 : 0) + (keys(s.evac).length && q.home === 'B' ? 8 : 0) - 6, 0, 100); P.work = 0;
    if (lose(s, i, k)) continue; if (k === 20) P.kit = uniq([...P.kit, ...era(s).tools.filter(z => ![m, f].includes(s.ctrl) && roll(s, 100, 'kit', i, z) < 58 - 9 * sum(Object.values(T.tools[z][2])))]); if (k === 18 && P.tox) note(s, 'swell', [...P.know], { who: m });
    if (k === 3) { know(s, P, m); note(s, 'preg', [m], { who: m }); } if (k >= 4 && m !== s.ctrl && f in s.people && !P.know.includes(f)) { know(s, P, f); note(s, 'preg-told', [f], { who: m, by: m }); }
    if (k === 12) { loadAdd(s, m, -20); note(s, 'quick', [...P.know], { who: m }); life(s, m, 'quick'); } if (k === 14) note(s, 'preg-seen', '*', { who: m });
    if (k >= 20 && !P.plan && ![m, f].includes(s.ctrl)) { const h = helpers(s, m); if (h.length) { P.plan = best(h.slice(0, 4), p => skill(s, p, 'care') + D(rel(s, m, p)[0], 2)); note(s, 'plan', [m, f, P.plan], { who: P.plan, by: m }); } }
  }
}
function tries(s) { if (s.t % 3 !== 2) return; for (const z of [...s.try]) { const [a, b] = z.split('|'), m = sex(s, a) === 'f' ? a : b, f = m === a ? b : a, off = () => { s.try = s.try.filter(q => q !== z); }; if (!['lover', 'spouse'].includes(tie(s, a, b)) || bearing(s, m)) { off(); continue; } if (roll(s, 100, 'try', z, s.t) < odds(s, m, f)) { off(); conceive(s, m, f, s.t, births(s, m)); } } }
function odds(s, m, f) { const a = s.people[m].age, c = a <= 29 ? 26 : a <= 34 ? 21 : a <= 37 ? 14 : a <= 40 ? 8 : a <= 44 ? 3 : 0, v = D(express(decode(s.people[m].dna)).V06 + express(decode(s.people[f].dna)).V06, 2); return D(D(D(c * (64 + D(v, 2)), 128) * [100, 60, 20][2 - fare(s, m)], 100) * (s.people[m].load >= 700 ? 60 : 100), 100); }

// ---------- 開始生 ----------
function begin(s) {
  const t = s.t; for (const i of keys(s.preg)) {
    const P = s.preg[i], m = P.m, k = t - P.t0; if (i in s.labor) continue; const early = clamp(2 + D(Math.max(0, P.strain - 35), 2) + (nut(P) < 60 ? 15 : 0) + (s.water === 2 && s.vill[s.people[m].home].wet ? 25 : 0), 0, 45);
    if (P.dead < 0 && t < P.due && !(k >= 21 && roll(s, 100, 'early', i, t) < early)) continue; const h = helpers(s, m), by = P.plan in s.people && reach(s, P.plan, m) ? P.plan : h[0] || '', home = s.people[m].home;
    const wth = keys(s.people).filter(p => p !== m && p !== by && grown(s, p) && reach(s, p, m) && (p === P.f || s.people[p].home === home && (kin(s, m, p) || p === s.ctrl && rel(s, m, p)[0] >= 40))), A = express(decode(P.dna)), M = express(decode(s.people[m].dna)), q = s.people[m];
    const care = by ? skill(s, by, 'care') : 8, x = labNew([s.seed, 'lab', i].join('|'), A, M, P.sex, clamp(k, P.dead >= 0 ? 16 : 21, 28), nut(P), P.pos, P.par, q.vig, q.load, q.age, care, +(!!by || wth.length > 0), M.M04, EK().indexOf(s.era.k), [...P.kit, ...bag(era(s), care)], s.era.die, P.tox, +(P.dead >= 0)); s.labor[i] = { x, m, f: P.f, by, wth, t }; if (P.dead >= 0) { x.desc = 0; x.stuck = 0; x.cord = 0; }
    if (there(s, i, s.ctrl)) note(s, 'labor', [m, P.f, by, ...wth], { who: m }); else auto(s, i);
  }
}
const there = (s, i, p) => { const z = s.labor[i]; return p in s.people && (p === z.m || p === z.by || z.wth.includes(p)); }, waiting = (s, p) => keys(s.labor).find(i => there(s, i, p)) || '', store = (s, m) => ['me', 'mate', 'shen-he'].includes(m) ? purse(m) : s.people[m].home;
function turn(s, i, k) { const z = s.labor[i], c = store(s, z.m), v = s.people[z.m].home; if (k === 'soup') need(s.acc[c].grain >= 1, 'LACK'); if (k === 'med' && !own2(z.x)) need(s.acc[v].med >= 1, 'LACK'); for (const [a, n] of labAct(z.x, k)) { if (a === 'grain') move(s, c, '#eat', 'grain', n); else if (a === 'med') move(s, v, '#use', 'med', n); else if (a === 'load') loadAdd(s, z.m, n); } }
const advice = (s, i, b = 0) => { const z = s.labor[i]; return (b ? labBest : labAuto)(z.x, +(s.acc[store(s, z.m)].grain >= 1), +(s.acc[s.people[z.m].home].med >= 1)); };
const fresh = (s, i) => { let l = T.names[s.labor[i].x.sex]; const used = Object.values(s.who).map(w => w.name), z = l.filter(n => !used.includes(n)); if (z.length) l = z; return l[roll(s, l.length, 'name', i)]; };
function auto(s, i) { while (s.labor[i].x.st !== 'name') turn(s, i, advice(s, i)); return deliver(s, i, s.labor[i].x.dead ? '' : fresh(s, i)); }
function deliver(s, i, name) {
  const z = s.labor[i], P = s.preg[i]; delete s.labor[i]; delete s.preg[i]; const x = z.x, { m, f, by } = z, q = s.people[m], e = express(decode(P.dna)), t = s.t, home = q.home, pa = f in s.people, gone = x.mom === 'dead', near = [by, ...z.wth].filter(Boolean); let c = '';
  const rec = record(x, z.t, keys(s.evac).length && home === 'B' ? 'high' : 'home', by, z.wth, 0, { se: season(z.t), nut: nut(P), log: [...x.log, ...(x.inside ? [] : [[x.hrs, name ? 'name' : 'name0', name ? { name } : {}]])] });
  if (!x.inside) { c = nid(s, 'b'); s.who[c] = { name, sex: P.sex, job: '孩子', mother: m, father: f, likes: '' }; }
  if (c && !x.dead) {
    const calm = clamp(roll(s, 61, 'calm', c) + 30 - D(P.strain, 4) - (x.c5 < 6 ? 10 : 0), 0, 100); s.vill[home].kids += 1; s.vill[home].born += 1; bump(s, 'named_births');
    s.people[c] = { home, age: 0, temper: Array.from({ length: AXN }, (_, j) => D(roll(s, 201, 'temper', c, j) - 100, 2)), skill: Array(8).fill(0), load: 0, brk: 0, hab: [], dna: P.dna, traits: traits(decode(P.dna)), vig: vigor(x, e), born: rec, life: [], weak: 0,
      baby: { m, f, t, g: x.g, w: x.w, wl: [x.w], feed: 'milk', night: pa && s.people[f].home === home ? 'turns' : 'mother', ill: 0, tet: x.tet, wrap: +(x.kit.includes('cloth') || x.kit.includes('hide')), bond: { [m]: 30, ...(pa ? { [f]: 15 } : {}) }, mile: [], nat: [roll(s, 101, 'act', c), calm, roll(s, 101, 'keen', c)] } };
    s.rel[m + '>' + c] = [90, 90]; s.rel[c + '>' + m] = [80, 90]; life(s, c, 'born'); note(s, 'birth', '*', { who: c, by: m, v: home, sex: P.sex, w: x.w }); if (m === 'me' || f === 'me') bump(s, 'me_child');
  } else if (c) { if (x.why === 'breath') { s.vill[home].born += 1; s.vill[home].dead += 1; } s.gone[c] = { t, why: x.why, age: 0, home, dna: P.dna, born: rec, life: [], days: 0, m, f, by: '', bury: '', near: uniq([m, f, ...near]) }; note(s, 'stillborn', uniq([m, f, ...near]), { who: c, by: m, why: x.why }); }
  if (!gone) { q.weak = t + { ok: 3, weak: 5, crit: 9 }[x.mom]; loadAdd(s, m, { ok: -50, weak: -10, crit: 60 }[x.mom]); s.bed[m] = { t, risk: x.fever, crit: +(x.mom === 'crit'), fever: 0, cared: -1 }; life(s, m, x.dead ? 'lost' : 'child', { who: c }); }
  if (pa) { if (!x.dead) { loadAdd(s, f, -60); s.rel[f + '>' + c] = [80, 90]; s.rel[c + '>' + f] = [60, 90]; } life(s, f, x.dead ? 'lost' : 'child', { who: c }); }
  if (by) { if (!gone) { relAdd(s, m, by, x.dead ? 2 : 12, x.dead ? 4 : 12); remember(s, m, by, 'birth'); } learn(s, by, 'care'); life(s, by, x.dead ? 'tried' : 'caught', { who: c, m }); if (gone || x.dead) loadAdd(s, by, gone ? 90 : 45); } for (const p of z.wth) if (!gone) relAdd(s, m, p, 6, 8);
  if (s.ctrl === m) s.slots = 0; else if (near.includes(s.ctrl)) s.slots = Math.max(0, s.slots - 1); if (x.dead && c) grieve(s, c, [[m, 210, 12], [f, 140, 10]]); if (gone) passOn(s, m, x.mwhy, c); return c;
}

// ---------- 離開 ----------
function mourn(s, p, who, n, k) { if (p in s.people && !tiny(s, p)) s.mourn[p] = { who, till: s.t + n, n: k }; }
function grieve(s, g, l) { for (const [p, a, k] of l) if (p in s.people && !tiny(s, p)) { loadAdd(s, p, a + D(temper(s, p, 'care'), 2)); mourn(s, p, g, a >= 140 ? 12 : 6, k); } }
function passOn(s, p, why, c = '') {
  const t = s.t, q = s.people[p], w = meta(s, p), home = q.home, baby = q.baby, mate = V.spouse(s, p), l = [];
  for (const o of keys(s.people)) { if (o === p || tiny(s, o)) continue; const r = rel(s, o, p)[0], z = tie(s, o, p); if (baby && (o === baby.m || o === baby.f)) l.push([o, o === baby.m ? 240 : 180, 12]); else if (z === 'spouse') l.push([o, 320, 14]); else if (parents(s, o).includes(p) || parents(s, p).includes(o)) l.push([o, 260, 12]); else if (kin(s, o, p)) l.push([o, 150, 8]); else if (z === 'friend' || z === 'lover') l.push([o, 140, 8]); else if (r >= 60) l.push([o, 70, 4]); else if (!baby && s.people[o].home === home) loadAdd(s, o, 12); }
  const near = uniq(l.map(x => x[0])); s.gone[p] = { t, why, age: q.age, home, dna: q.dna, born: q.born, life: q.life, days: baby ? t - baby.t + 1 : 0, m: w.mother || '', f: w.father || '', by: ['', 'gone'].includes(mate) ? '' : mate, bury: '', near };
  delete s.people[p]; const x = s.vill[home]; x[q.age < 15 ? 'kids' : q.age >= 60 ? 'elders' : 'adults'] -= 1; x.dead += 1; bump(s, 'named_deaths');
  for (const i of keys(s.policies)) { const z = s.policies[i]; if (z.ex === p && z.lv) { z.lv = 0; z.code = 'EXECUTOR_GONE'; note(s, 'ex-gone', [z.owner], { pid: i, who: p }); } }
  for (const [k, f] of [['drafts', z => z.who === p], ['ev', z => z.who === p || z.by === p], ['schemes', z => z.who === p || z.to === p]]) for (const i of keys(s[k])) if (f(s[k][i])) delete s[k][i];
  for (const [k, d] of [['hooks', '>'], ['ties', '|']]) for (const i of keys(s[k])) if (i.split(d).includes(p)) delete s[k][i];
  s.try = s.try.filter(z => !z.split('|').includes(p)); delete s.mourn[p]; delete s.bed[p]; for (const i of keys(s.preg)) if (s.preg[i].m === p) delete s.preg[i];
  for (const i of keys(s.preg)) { const P = s.preg[i]; P.know = P.know.filter(o => o !== p); if (P.plan === p) P.plan = ''; } for (const i of keys(s.labor)) { const z = s.labor[i]; if (z.by === p) z.by = ''; z.wth = z.wth.filter(o => o !== p); }
  for (const o of keys(s.offices)) if (s.offices[o] === p) V.replace(s, o, ''); note(s, 'dead', '*', { who: p, why, c }); grieve(s, p, l); if (p === s.ctrl) { s.ctrl = 'observer'; s.over = p; s.slots = 0; }
}
const heirs = s => s.over ? ['mate', 'me', 'shen-he', 'ye-lan', 'lu-yuan'].filter(p => p in s.people && p !== s.over) : [];
function childbed(s) {
  const t = s.t, E = era(s); for (const m of keys(s.bed)) {
    const z = s.bed[m], q = s.people[m], i = t - z.t, f = keys(s.people).filter(p => p !== m && grown(s, p) && s.people[p].home === q.home && (kin(s, m, p) || ['spouse', 'lover'].includes(tie(s, m, p))));
    if (z.fever) {
      if (z.cared < t && f.some(p => p !== s.ctrl) && roll(s, 100, 'watch', m, t) < 70) z.cared = t; if (roll(s, 100, 'fever', m, t) < clamp((z.fever === 1 ? E.fever : D(E.fever, 3)) - (z.cared === t ? 9 : 0) - D(q.vig - 50, 5) + (z.crit ? 8 : 0), 3, 80) && s.era.die) { passOn(s, m, 'fever'); continue; }
      z.fever += 1; if (z.fever > 2) { delete s.bed[m]; q.weak = Math.max(q.weak, t + 4); note(s, 'fever-well', uniq([m, ...f]), { who: m }); }
    } else if (i === 0 && roll(s, 1000, 'bed', m, t) < z.risk) { z.fever = 1; loadAdd(s, m, 60); note(s, 'fever', uniq([m, ...f]), { who: m }); } else if (z.crit && i === 0 && roll(s, 100, 'pale', m, t) < 7 && s.era.die) passOn(s, m, 'weak'); else if (i >= 1) delete s.bed[m];
  }
}
function farewells(s) { for (const g of keys(s.gone)) { const z = s.gone[g]; if (!z.bury && s.t - z.t >= 2) restIn(s, g, 'plain', ''); } for (const p of keys(s.mourn)) if (s.mourn[p].till <= s.t) delete s.mourn[p]; }
function restIn(s, g, k, by) { const z = s.gone[g]; z.bury = k; for (const p of keys(s.mourn)) if (s.mourn[p].who === g) { s.mourn[p].n = D(s.mourn[p].n * (k === 'full' ? 45 : 75), 100); loadAdd(s, p, k === 'full' ? -90 : -40); if (by && p !== by) relAdd(s, p, by, 6, 8); } note(s, 'buried', g in WW().people || g === 'me' || g === 'mate' ? '*' : z.near, { who: g, by, how: k }); }

// ---------- 新生兒 ----------
function guard(s, c) { const b = s.people[c].baby, home = s.people[c].home; for (const p of [b.m, b.f]) if (p in s.people) return p; const l = keys(s.people).filter(p => grown(s, p) && s.people[p].home === home), a = l.filter(p => kin(s, p, c)); return best(a.length ? a : l, p => skill(s, p, 'care') + temper(s, p, 'care')); }
function riskOf(s, c, i, feed) {
  const q = s.people[c], b = q.baby, E = era(s), cold = b.wrap ? 0 : [4, 6, 12][season(s.t)], thin = D(Math.max(0, 2500 - b.w), 14) + Math.max(0, 37 - b.g) * 9 + Math.max(0, 42 - q.vig), hand = feed === 'gruel' ? 30 : feed === 'aunt' ? 6 : 0, why = feed === 'gruel' ? 'milk' : 'ill';
  if (i <= 3) return [D((D(20 + thin + cold + hand, i) + (b.ill ? 40 : 0)) * E.sick, 100), thin >= 30 ? 'small' : 'ill']; if (b.ill) return [D((26 + Math.max(0, 55 - q.vig) + hand * 2) * E.sick, 100), why]; return [D((1 + D(hand, 5) + D(Math.max(0, 30 - q.vig), 2)) * E.sick, 100), why];
}
function infants(s) {
  const t = s.t, away = keys(s.evac).length > 0, E = era(s); for (const c of keys(s.people)) {
    const q = s.people[c]; if (!q || !q.baby) continue; const b = q.baby, m = guard(s, c), f = b.f, M = s.people[m], i = t - b.t + 1, ow = store(s, m), home = q.home, x = s.vill[home], e = express(decode(q.dna)), mine = [b.m, f, m].includes(s.ctrl), mum = b.m in s.people, pa = f in s.people, dad = pa && s.people[f].home === home && f !== m, us = uniq([m, ...(pa ? [f] : [])]);
    if (!mum && b.feed === 'milk') b.feed = 'aunt'; if (b.night === 'turns' && !dad) b.night = 'mother'; if (!mine) { b.feed = mum ? 'milk' : 'aunt'; b.night = dad ? 'turns' : elder(s, m) ? 'elder' : 'mother'; } let feed = b.feed; if (feed === 'aunt' && !move(s, ow, '#wage', 'cash', 1)) feed = 'gruel'; if (feed === 'gruel') move(s, ow, '#eat', 'grain', 1);
    const milk = feed === 'milk' ? clamp(100 - [35, 15, 0][fare(s, m)] - (M.load >= 700 ? 20 : M.load >= 400 ? 8 : 0) - (M.weak - t > 4 ? 15 : 0) - (m in s.bed && s.bed[m].fever ? 20 : 0), 30, 100) : feed === 'aunt' ? 88 : 55; if (i === 1) b.w = D(b.w * (98 + D(milk - 70, 10)), 100); else { const g = T.grow.find(z => i <= z[0])[1]; b.w += D(D(D(g * milk, 100) * (80 + D(q.vig, 4)), 100) * (b.ill || b.tet === 2 ? 3 : 10), 10); }
    b.wl.push(b.w); const topOf = () => best(keys(b.bond), p => b.bond[p]); let top = topOf(); q.vig = clamp(q.vig + (milk >= 60 ? (milk >= 80 && q.vig < 80 ? 2 : 0) : -3) + (b.bond[top] >= 40 && q.vig < 88 ? 1 : 0) - (b.ill ? 6 : 0), 5, 98);
    if (s.era.die) { if (b.tet === 2) { if (roll(s, 100, 'tet', c, t) < E.tet) { passOn(s, c, 'tet'); continue; } b.tet = 0; note(s, 'baby-well', us, { who: c }); } const [z, why] = riskOf(s, c, i, feed); if (roll(s, 1000, 'last', c, t) < z) { passOn(s, c, why); continue; } }
    if (b.tet === 1) { b.tet = s.era.die ? 2 : 0; if (b.tet) note(s, 'baby-tet', us, { who: c }); }
    if (b.ill) { b.ill -= 1; if (!mine && s.acc[home].med && roll(s, 100, 'cure', c, t) < 60) { move(s, home, '#use', 'med', 1); b.ill = 0; } if (!b.ill) note(s, 'baby-well', [m, f], { who: c }); }
    else { const risk = clamp(12 - D(q.vig, 10) + [0, 3, 4][season(t)] + (x.health < 50 ? 5 : 0) + (x.wet || away && home === 'B' ? 8 : 0) + (feed === 'gruel' ? 10 : feed === 'milk' ? -3 : 0) - D(e.V08 - 128, 25), 1, 45); if (i > 1 && b.tet !== 2 && roll(s, 100, 'ill', c, t) < risk) { b.ill = 3; note(s, 'baby-ill', [m, f], { who: c }); life(s, c, 'ill'); } }
    const n = Math.max(0, 28 - D(i * 2, 3)) + D(50 - b.nat[1], 10) + (b.ill ? 5 : 0), old = b.night === 'elder' ? elder(s, m) : '', two = b.night === 'turns' && dad; loadAdd(s, m, old ? D(n, 3) : two ? D(n, 2) : n); if (old) { loadAdd(s, old, D(n, 4)); b.bond[old] = Math.min(100, (b.bond[old] || 0) + 4); } if (two) { loadAdd(s, f, D(n, 2)); b.bond[f] = Math.min(100, (b.bond[f] || 0) + 4); }
    b.bond[m] = Math.min(100, (b.bond[m] || 0) + (feed === 'milk' || m !== b.m ? 6 : 3)); for (const p of keys(b.bond)) if (!(p in s.people)) delete b.bond[p]; top = topOf(); const late = D(Math.max(0, 40 - b.g) * 7, 10) + (q.vig < 35 ? 2 : 0);
    for (const [code, at] of T.mile) if (!b.mile.includes(code) && i >= Math.max(1, at + late + (at > 3 && code !== 'hundred' ? roll(s, 3, 'mile', c, code) - 1 : 0))) { b.mile.push(code); life(s, c, code, { who: top }); note(s, 'mile', [m, f, old].filter(Boolean), { who: c, code, by: top }); loadAdd(s, m, -15); if (pa && f !== m) loadAdd(s, f, -10); }
    const j = i % AXN, G = keys(b.bond).filter(p => grown(s, p)), tot = sum(G.map(p => b.bond[p])), aim = D(sum(G.map(p => s.people[p].temper[j] * b.bond[p])), Math.max(1, tot)); q.temper[j] += clamp(aim - q.temper[j], -2, 2);
  }
}

// ---------- 自己家 ----------
const two = s => ['me', 'mate'].filter(p => p in s.people);
function eatMe(s) { const l = two(s), n = l.length; if (!n) return; s.flags.me_empty = +(move(s, 'me', '#eat', 'grain', n) < n); if (s.flags.me_empty) { bump(s, 'me_hungry'); note(s, 'hungry', l, {}); for (const p of l) loadAdd(s, p, 60); } }
function earn(s, v, got) { let cut = 0; for (const p of two(s)) { if (s.people[p].home !== v) continue; const j = job(s, p); move(s, v, 'me', 'grain', j.grain || 0); move(s, '#craft', 'me', 'cash', j.cash || 0); if (j.plot) { const n = D(D(got, s.vill[v].plots) * 6, 10); cut += n; move(s, '#harvest', 'me', 'grain', n + (p === ('me' in s.people ? 'me' : 'mate') && flag(s, 'tend_me') && got ? 3 : 0)); } } if (two(s).some(p => s.people[p].home === v)) s.flags.tend_me = 0; return cut; }
function tally(s) { const a = two(s)[0]; if (!a) return; const l = keys(s.people).map(p => tie(s, a, p)), q = s.people[a], F = s.flags; F.me_friend = l.filter(k => ['friend', 'lover', 'spouse'].includes(k)).length; F.me_wed = +l.includes('spouse'); F.me_best = Math.max(...q.skill); if (q.load >= 700) F.me_broke = 1; }
function slots(s) { const p = s.ctrl, n = 3; if (!(p in s.people)) return n; if (s.people[p].weak > s.t) return s.people[p].weak - s.t > 2 ? 1 : 2; const i = bearing(s, p); if (i) { const k = s.t - s.preg[i].t0; if (k >= 3 && k <= 8 && roll(s, 100, 'sick', i, s.t) < 40) { note(s, 'sick', [p], { who: p }); return 2; } if (k >= 22) return 2; } return n; }

// ---------- 開局與創建 ----------
function fit(m) {
  const ok = x => need(x, 'MADE'), obj = q => q && typeof q === 'object' && !Array.isArray(q), num = (x, a, b) => isInt(x) && a <= x && x <= b; ok(obj(m));
  const body = q => { ok(obj(q) && nameOk(q.name) && ['f', 'm'].includes(q.sex) && num(q.age, 18, 80) && str(q.job) && own(T.jobs, q.job)); for (const [k, a] of [['temper', -100], ['skill', 0]]) ok(Array.isArray(q[k]) && q[k].length === 8 && q[k].every(x => num(x, a, 100))); let g = 0; try { decode(q.dna); g = 1; } catch { g = 0; } ok(g); };
  body(m); ok(['A', 'B'].includes(m.home) && ['', 'f', 'm', 'mf'].includes(m.likes)); ok(Array.isArray(m.path) && m.path.length === 3 && m.path.every((k, i) => str(k) && own(T.path[i], k))); const b = m.born; ok(obj(b) && ['year', 'kind', 'by', 'place'].every(k => str(b[k]) && own(T.born[k], b[k])) && num(b.se, 0, 2));
  const w = m.wish; ok(Array.isArray(w) && w.length >= 1 && w.length <= 4 && new Set(w.map(String)).size === w.length && w.every(x => str(x) && own(T.wish, x))); const k = m.mate; if (k != null) { body(k); ok(num(k.preg, 0, 23) && (!k.preg || k.sex !== m.sex) && m.likes.includes(k.sex)); }
}
function grow(m) { const te = [...m.temper], sk = [...m.skill]; let vig = 0; m.path.forEach((k, i) => { const z = T.path[i][k]; vig += z.vig || 0; for (const a of keys(z.temper)) te[AX(a)] = clamp(te[AX(a)] + z.temper[a], -100, 100); for (const a of keys(z.skill)) { const j = V.SKILL[a]; sk[j] = clamp(sk[j] + z.skill[a], 0, 100); } }); return [te, sk, vig]; }
function settle(s, made) {
  s.who = {}; s.preg = {}; s.labor = {}; s.try = []; s.gone = {}; s.mourn = {}; s.bed = {}; s.over = ''; const ei = EK().indexOf(s.era.k), die = s.era.die; setTie(s, 'bob', 'luo-zhi', 'spouse'); const P = WW().people;
  for (const p of keys(P)) { const c = P[p], q = s.people[p], mo = c.mother; [q.born, q.vig] = past(s.seed, p, decode(q.dna), decode(mo in s.people ? s.people[mo].dna : q.dna), c.sex, c.age, null, ei, die, +(mo in s.people)); q.life = []; q.weak = 0; }
  if (made) {
    fit(made); s.acc.me = { grain: 22 + (made.mate ? 8 : 0), cash: 10, mat: 0, med: 0 };
    for (const [p, m] of [['me', made], ['mate', made.mate]]) { if (!m) continue; const [te, sk, dv] = p === 'me' ? grow(made) : [[...m.temper], [...m.skill], 0], g = decode(m.dna), [b, v] = past(s.seed, p, g, g, m.sex, m.age, p === 'me' ? made.born : null, ei, die); s.people[p] = { home: made.home, age: m.age, temper: te, skill: sk, load: 200, brk: 0, hab: [], dna: m.dna, traits: traits(g), born: b, vig: clamp(v + dv, 10, 95), life: p === 'me' ? made.path.map((k, n) => [0, 'path', { n, k }]) : [], weak: 0 }; s.who[p] = { name: m.name, sex: m.sex, job: T.jobs[m.job].name, jk: m.job, mother: '', father: '', likes: p === 'me' ? made.likes : made.sex, playable: +(p === 'me'), ...(p === 'me' ? { wish: [...m.wish] } : {}) }; }
    for (const p of keys(P)) if (s.people[p].home === made.home && s.people[p].age >= 3) { s.rel[p + '>me'] = [25, 45]; s.rel['me>' + p] = [25, 45]; }
    if (made.mate) { setTie(s, 'me', 'mate', 'spouse'); s.rel['me>mate'] = [85, 80]; s.rel['mate>me'] = [85, 80]; if (made.mate.preg) { const m = made.sex === 'f' ? 'me' : 'mate', i = conceive(s, m, m === 'me' ? 'mate' : 'me', -made.mate.preg, 0); s.preg[i].know = made.mate.preg >= 3 ? ['mate', 'me'] : []; } }
  }
  for (const z of T.start) { const i = conceive(s, z.m, z.f, z.t0, z.par); s.preg[i].know = [z.m, z.f, 'he-an'].sort(); }
}

// ---------- 指令 ----------
const childOf = (s, a) => { const c = a.to; need(str(c) && c in s.people && !!s.people[c].baby, 'BAD_ARGS'); return c; }, carried = (s, a) => { need(str(a.id) && a.id in s.preg, 'STALE'); return s.preg[a.id]; }, pk = (a, b) => [a, b].sort().join('|');
function pair(s, me, p) {
  if (!(p in s.people) || p === me || !['lover', 'spouse'].includes(tie(s, me, p))) return 'NOT_CLOSE'; if (!(grown(s, me) && grown(s, p))) return 'UNDERAGE'; if ([sex(s, me), sex(s, p)].sort().join('') !== 'fm') return 'NO_PAIR'; const m = sex(s, me) === 'f' ? me : p; if (s.people[m].age > 44) return 'TOO_OLD'; if (bearing(s, m) || s.try.includes(pk(me, p))) return 'GOAL_MET';
  const c = newborn(s, m); if (c && s.t - s.people[c].baby.t < 9) return 'TOO_SOON'; if (s.t - (s.cool['family:' + pk(me, p)] ?? -9) < 4) return 'TOO_SOON'; return '';
}
const willing = (s, me, p) => clamp(45 + D(temper(s, p, 'care'), 3) + D(rel(s, p, me)[1] - 50, 2) - D(s.people[p].load, 20) - [30, 12, 0][fare(s, p)], 5, 95);
const OPS = {
  family(s, me, a) { const p = a.to; need(str(p), 'BAD_ARGS'); const e = pair(s, me, p); need(!e, e); const z = pk(me, p), ok = roll(s, 100, 'family', z, s.t) < willing(s, me, p); if (ok) s.try = [...s.try, z].sort(); else s.cool['family:' + z] = s.t; note(s, ok ? 'family' : 'family-no', [me, p], { who: p, by: me }); return { ok: +ok }; },
  family_off(s, me, a) { const z = pk(me, String(a.to)); need(s.try.includes(z), 'STALE'); s.try = s.try.filter(q => q !== z); return {}; },
  tell_preg(s, me, a) { const P = carried(s, a), p = person(s, a.to, me); need(P.m === me && P.know.includes(me), 'NO_AUTHORITY'); need(!P.know.includes(p), 'STALE'); know(s, P, p); relAdd(s, p, me, 4, 6); loadAdd(s, me, p === P.f || rel(s, me, p)[0] >= 50 ? -25 : -5); note(s, 'preg-told', [me, p], { who: p, by: me }); return {}; },
  prenatal(s, me, a) {
    const P = carried(s, a), m = P.m; need(P.know.includes(me), 'STALE'); const h = helpers(s, m).filter(p => skill(s, p, 'care') >= 40); need(h.length, 'NO_HELPER'); need((s.cool['chk:' + a.id] ?? -9) < s.t - 1, 'TOO_SOON'); s.cool['chk:' + a.id] = s.t; const by = h[0]; P.chk += 1; know(s, P, by); loadAdd(s, m, -25); let ok = 0;
    if (s.t - P.t0 >= 20 && P.pos !== 'ok') { ok = +(roll(s, 100, 'turn', a.id, s.t) < (P.pos === 'back' ? skill(s, by, 'care') : skill(s, by, 'care') - 25)); if (ok) P.pos = 'ok'; } note(s, 'prenatal', [me, m, by], { who: by, by: m, turned: ok }); return {};
  },
  nourish(s, me, a) { const P = carried(s, a); need(P.know.includes(me), 'STALE'); need(P.fed !== s.t, 'TOO_SOON'); const c = purse(me) || (holder(s, s.people[me].home) === me ? s.people[me].home : ''); need(c && s.acc[c].grain >= 2, 'LACK'); move(s, c, '#eat', 'grain', 2); P.fed = s.t; if (me !== P.m) relAdd(s, P.m, me, 3, 4); note(s, 'nourish', [me, P.m], { who: P.m, by: me }); return {}; },
  ease(s, me, a) { const P = carried(s, a); need([P.m, P.f].includes(me) && P.know.includes(me), 'NO_AUTHORITY'); need(a.on === 0 || a.on === 1, 'BAD_ARGS'); P.ease = a.on; return {}; },
  plan_birth(s, me, a) { const P = carried(s, a); need([P.m, P.f].includes(me) && P.know.includes(me), 'NO_AUTHORITY'); const p = a.by; need(str(p) && helpers(s, P.m).includes(p), 'NO_HELPER'); need(rel(s, p, me)[1] >= 25 || p === me, 'TOO_FAR'); P.plan = p; know(s, P, p); note(s, 'plan', [me, P.m, p], { who: p, by: me }); return {}; },
  labor(s, me, a) { const i = a.id; need(str(i) && i in s.labor && there(s, i, me), 'STALE'); let k = a.k; const x = s.labor[i].x; if (k === 'name') { need(x.st === 'name', 'BAD_ARGS'); let n = a.name; const free = x.dead || x.mom === 'dead' && me === s.labor[i].m; need(nameOk(n) || free && n === '', 'BAD_NAME'); if (!n && !x.dead) n = fresh(s, i); return { child: deliver(s, i, n) }; } need(str(k) && x.st !== 'name', 'BAD_ARGS'); if (k === 'auto') k = advice(s, i); turn(s, i, k); return { k }; },
  prepare(s, me, a) { const P = carried(s, a), k = a.k; need([P.m, P.f].includes(me) && P.know.includes(me), 'NO_AUTHORITY'); need(str(k) && era(s).tools.includes(k), 'BAD_ARGS'); need(!P.kit.includes(k), 'STALE'); const n = P.did[0] === s.t ? P.did[1] : 0; need(n < 2, 'TOO_SOON'); const c = purse(me), cost = T.tools[k][2].cash || 0; if (cost) { need(c && s.acc[c].cash >= cost, 'LACK'); move(s, c, '#kit', 'cash', cost); } P.kit = [...P.kit, k].sort(); P.did = [s.t, n + 1]; note(s, 'prepare', uniq([me, P.m]), { tool: k, by: me }); return {}; },
  tend_ill(s, me, a) { const m = person(s, a.to, me); need(m in s.bed && s.bed[m].fever, 'NOT_NEEDED'); need(reach(s, me, m) && (kin(s, me, m) || tie(s, me, m) || rel(s, m, me)[0] >= 30 || skill(s, me, 'care') >= 50), 'TOO_FAR'); const z = s.bed[m]; need(z.cared < s.t, 'TOO_SOON'); z.cared = s.t; const h = s.people[m].home; if (s.acc[h].med && move(s, h, '#use', 'med', 1)) s.people[m].vig = Math.min(95, s.people[m].vig + D(era(s).herb, 3)); relAdd(s, m, me, 8, 10); learn(s, me, 'care'); note(s, 'tended', [me, m], { who: m, by: me }); return {}; },
  bury(s, me, a) { const g = a.id, k = a.k; need(str(g) && g in s.gone && str(k) && own(T.bury, k), 'BAD_ARGS'); const z = s.gone[g]; need(z.near.includes(me), 'NO_AUTHORITY'); need(!z.bury, 'STALE'); const c = purse(me), K = T.bury[k][2]; need(!keys(K).length || c && keys(K).every(i => s.acc[c][i] >= K[i]), 'LACK'); for (const i of keys(K)) move(s, c, i === 'grain' ? '#eat' : '#craft', i, K[i]); restIn(s, g, k, me); return {}; },
  hold(s, me, a) { const c = childOf(s, a), b = s.people[c].baby, ow = [b.m, b.f].includes(me), key = `hold:${me}:${c}`; need(ow || kin(s, me, c) || rel(s, guard(s, c), me)[0] >= 30, 'TOO_FAR'); need((s.cool[key] ?? -9) < s.t, 'TOO_SOON'); s.cool[key] = s.t; b.bond[me] = Math.min(100, (b.bond[me] || 0) + (ow ? 12 : 8)); b.nat[1] = Math.min(100, b.nat[1] + 1); loadAdd(s, me, -26); const r = rel(s, me, c); s.rel[me + '>' + c] = [Math.min(100, r[0] + 6), Math.min(100, r[1] + 2)]; learn(s, me, 'care'); note(s, 'hold', [me], { who: c }); return {}; },
  care_plan(s, me, a) { const c = childOf(s, a), b = s.people[c].baby; need([b.m, b.f, guard(s, c)].includes(me), 'NO_AUTHORITY'); const f = a.feed === undefined ? b.feed : a.feed, n = a.night === undefined ? b.night : a.night; need(str(f) && str(n) && own(T.feed, f) && own(T.night, n), 'BAD_ARGS'); need(f !== 'milk' || b.m in s.people, 'NO_MILK'); need(n !== 'turns' || b.m in s.people && b.f in s.people && s.people[b.f].home === s.people[c].home, 'NO_ELDER'); need(n !== 'elder' || elder(s, guard(s, c)), 'NO_ELDER'); b.feed = f; b.night = n; return {}; },
  visit(s, me, a) { const c = childOf(s, a), q = s.people[c], b = q.baby; need([b.m, b.f].includes(me) || me === guard(s, c) || kin(s, me, c) || skill(s, me, 'care') >= 50, 'NO_AUTHORITY'); need(b.tet !== 2, 'NO_CURE'); need(b.ill, 'NOT_NEEDED'); need(helpers(s, guard(s, c)).some(p => skill(s, p, 'care') >= 40), 'NO_HELPER'); need(s.acc[q.home].med >= 1, 'LACK'); move(s, q.home, '#use', 'med', 1); b.ill = 0; q.vig = Math.min(98, q.vig + 5); note(s, 'baby-well', [me, b.m, b.f], { who: c }); return {}; }
};

// ---------- 看得到的 ----------
const level = (x, ...c) => c.filter(z => x >= z).length, cp = x => JSON.parse(JSON.stringify(x));
function look(s, who, out) {
  const t = s.t, obs = !(who in s.people), T10 = x => D(x, 10) * 10; out.folk = Object.fromEntries(keys(s.who).map(p => { const z = s.who[p]; return [p, { name: z.name, sex: z.sex, job: z.job, mother: z.mother, father: z.father }]; })); out.preg = {}; out.labor = {}; out.era = { ...s.era }; out.bed = {}; out.mourn = {}; out.over = s.over; out.heirs = heirs(s);
  out.gone = {}; for (const g of keys(s.gone)) { const z = s.gone[g], nr = z.near.includes(who); if (['still', 'breath'].includes(z.why) && !nr && !z.near.includes(s.over)) continue; const d = cp(z); if (!nr && s.over !== g) { delete d.born; delete d.life; delete d.near; } out.gone[g] = d; } if (obs) return;
  for (const i of keys(s.preg)) {
    const P = s.preg[i], k = t - P.t0; if (i in s.labor) continue; if (!P.know.includes(who)) { if (k >= 14) out.preg[i] = { m: P.m, big: level(k, 14, 20, 24) }; continue; } const a = [roll(s, 5, 'guess', i) - 2, roll(s, 3, 'guess', i) - 1, 0][Math.min(2, P.chk)], ow = [P.m, P.f].includes(who);
    out.preg[i] = { m: P.m, f: P.f, g: weeks(k) + a, left: Math.max(0, T.term - k - a), big: level(k, 14, 20, 24), chk: P.chk, sure: +(P.chk >= 2), own: +ow, fed: +(P.fed === t), ease: P.ease, plan: P.plan, know: [...P.know], nut: level(nut(P), 70, 90), strain: level(P.strain, 30, 60), quick: +(k >= 12), pos: P.chk && k >= 20 ? P.pos : '', helpers: ow ? helpers(s, P.m).slice(0, 5).map(p => [p, T10(skill(s, p, 'care'))]) : [], swell: +(P.tox && k >= 18), still: +(P.dead >= 0), kit: [...P.kit], left2: 2 - (P.did[0] === t ? P.did[1] : 0) };
  }
  const i = waiting(s, who); if (i) {
    const z = s.labor[i], x = z.x, c = x.care, late = ['first', 'cut', 'after', 'name'].includes(x.st) && !x.inside;
    out.labor = { id: i, m: z.m, f: z.f, by: z.by, wth: [...z.wth], st: x.st, hrs: x.hrs, h: (x.h0 + x.hrs) % 24, opts: labOpts(x), seen: x.seen, dil: c >= 50 || x.seen ? T10(x.dil) : -1, desc: D(x.desc, 20) * 20, pw: level(x.pw, 20, 40, 60, 80), baby: x.seen ? level(x.baby, 40, 65) : -1, bleed: ['after', 'name'].includes(x.st) ? level(x.bleed, 28, 55) : -1, pos: x.seen ? x.pos : '', breath: late ? (x.dead ? 0 : cryWord(cry(x.b))) : -1, water: x.water, g: x.g, log: cp(x.log), names: x.st === 'name' && late ? [...T.names[x.sex]] : [], sex: late ? x.sex : '', w: late ? x.w : 0, kit: [...x.kit], hard: x.hard, held: +(x.held && x.st === 'after' && x.r > 0), dead: +(x.dead && (x.seen || late || x.mom === 'dead')), mom: x.mom, cut: x.cut, swell: +(x.tox > 0), inside: x.inside,
      care: T10(c), soup: +(s.acc[store(s, z.m)].grain >= 1), med: +(s.acc[s.people[z.m].home].med >= 1 || own2(x)), dna: late ? s.preg[i].dna : '' };
  }
  for (const p of Object.keys(out.people)) {
    const d = out.people[p], q = s.people[p], near = p === who || kin(s, who, p) || rel(s, who, p)[0] >= 40; if (near) { d.born = cp(q.born); d.life = cp(q.life); d.vig = p === who ? q.vig : T10(q.vig); } if (q.weak > t && (near || q.home === s.people[who].home)) d.weak = q.weak - t; if (p in s.bed && (near || q.home === s.people[who].home)) d.bed = { fever: s.bed[p].fever, cared: +(s.bed[p].cared === t) }; if (p in s.mourn && (near || q.home === s.people[who].home)) d.mourn = s.mourn[p].who;
    if (q.baby) { const b = q.baby, g = guard(s, p); d.young = t - b.t; for (const k of ['temper', 'skill', 'load', 'trust', 'back', 'mem']) delete d[k]; if ([b.m, b.f].includes(who) || near || rel(s, g, who)[1] >= 40) d.baby = { w: b.w, wl: [...b.wl], feed: b.feed, night: b.night, ill: b.ill, mile: [...b.mile], nat: b.nat.map(z => level(z, 34, 67)), bond: { ...b.bond }, mine: +[b.m, b.f, g].includes(who), elder: elder(s, g), guard: g, tet: +(b.tet === 2), mum: +(b.m in s.people), vig: level(q.vig, 30, 60) }; }
  }
  const p = keys(s.people).find(q => ['spouse', 'lover'].includes(tie(s, who, q))) || ''; out.fam = p ? { to: p, no: pair(s, who, p), pct: willing(s, who, p), on: +s.try.includes(pk(who, p)) } : {};
}
return { init: t => { T = t; }, T: () => T, COST, OPS, settle, house, eatMe, earn, tally, slots, carry, tries, infants, begin, auto, waiting, look, meta, sex, likes, tiny, job, kin, bearing, fit, grow, past, weeks, nameOk, labNew, labAct, labAuto, labOpts, labBest, era, fitEra, shenN, childbed, farewells, bag, passOn };
};
if (typeof module !== 'undefined') module.exports = root.ValleyLife;
})(typeof globalThis !== 'undefined' ? globalThis : this);
