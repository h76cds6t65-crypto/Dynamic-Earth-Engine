/* 河谷一年：遊戲核心的 JavaScript 版。逐函式對應 src/valley_candidate.py 與 src/genome_candidate.py。
   兩邊對同一串指令必須得到相同的狀態雜湊，見 tests/test_valley.py。 */
(function (root) {
'use strict';
let W, EV, BD;
const ITEMS = ['grain', 'cash', 'mat', 'med'], END = 36;
const D = (a, b) => Math.floor(a / b), keys = o => Object.keys(o).sort(), copy = x => JSON.parse(JSON.stringify(x));
const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), vals = o => Object.values(o), sum = l => l.reduce((a, b) => a + b, 0);
const isInt = x => typeof x === 'number' && Number.isInteger(x);
class Rejected extends Error { constructor(c) { super(c); this.code = c; } }
const need = (ok, code) => { if (!ok) throw new Rejected(code); };

// ---------- SHA-256 ----------
const K = new Uint32Array(64), H0 = new Uint32Array(8);
{ let n = 0; for (let p = 2; n < 64; p++) { let ok = true; for (let i = 2; i * i <= p; i++) if (p % i === 0) { ok = false; break; } if (!ok) continue;
  const frac = r => { const v = Math.pow(p, r); return ((v - Math.floor(v)) * 4294967296) >>> 0; }; if (n < 8) H0[n] = frac(1 / 2); K[n++] = frac(1 / 3); } }
function sha(text) {
  const m = typeof text === 'string' ? new TextEncoder().encode(text) : text, l = m.length, n = ((l + 9 + 63) >> 6) << 6, b = new Uint8Array(n), v = new DataView(b.buffer); b.set(m); b[l] = 128; v.setUint32(n - 4, l * 8); v.setUint32(n - 8, D(l, 536870912));
  const h = Uint32Array.from(H0), w = new Uint32Array(64), R = (x, k) => (x >>> k) | (x << (32 - k));
  for (let o = 0; o < n; o += 64) {
    for (let i = 0; i < 16; i++) w[i] = v.getUint32(o + i * 4);
    for (let i = 16; i < 64; i++) { const x = w[i - 15], y = w[i - 2]; w[i] = (w[i - 16] + (R(x, 7) ^ R(x, 18) ^ (x >>> 3)) + w[i - 7] + (R(y, 17) ^ R(y, 19) ^ (y >>> 10))) | 0; }
    let [a, c, d, e, f, g, i2, j] = h;
    for (let i = 0; i < 64; i++) { const t1 = (j + (R(f, 6) ^ R(f, 11) ^ R(f, 25)) + ((f & g) ^ (~f & i2)) + K[i] + w[i]) | 0, t2 = ((R(a, 2) ^ R(a, 13) ^ R(a, 22)) + ((a & c) ^ (a & d) ^ (c & d))) | 0; j = i2; i2 = g; g = f; f = (e + t1) | 0; e = d; d = c; c = a; a = (t1 + t2) | 0; }
    [a, c, d, e, f, g, i2, j].forEach((x, i) => { h[i] = h[i] + x; });
  }
  const out = new Uint8Array(32), q = new DataView(out.buffer); h.forEach((x, i) => q.setUint32(i * 4, x)); return out;
}
const hex = b => [...b].map(x => x.toString(16).padStart(2, '0')).join('');
const u32 = (b, i = 0) => ((b[i] << 24) | (b[i + 1] << 16) | (b[i + 2] << 8) | b[i + 3]) >>> 0;
function canonical(x) { return x === null ? 'null' : Array.isArray(x) ? '[' + x.map(canonical).join(',') + ']' : typeof x === 'object' ? '{' + keys(x).map(k => JSON.stringify(k) + ':' + canonical(x[k])).join(',') + '}' : JSON.stringify(x).replace(/[\u007f-\uffff]/g, c => '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0')); }
const digest = x => hex(sha(canonical(x)));
const roll = (s, mod, ...p) => u32(sha([s.seed, ...p].join('|'))) % mod;

// ---------- DNA ----------
const B32 = '0123456789ABCDEFGHJKMNPQRSTVWXYZ';
const LOCI = ('F01 臉長 add,F02 臉寬 add,F03 額高 add,F04 眉骨 add,F05 眉形 add,F06 眼距 add,F07 眼大小 add,F08 眼角 add,F09 眼皮摺 max,F10 鼻長 add,F11 鼻寬 add,F12 鼻樑 add,F13 鼻尖 add,F14 顴骨 add,F15 頰豐 add,F16 嘴寬 add,F17 上唇 add,F18 下唇 add,F19 下巴長 add,F20 下巴寬 add,F21 下顎角 add,F22 耳大小 add,F23 耳形 add,F24 髮捲度 add,' +
  'P01 膚色深淺 add,P02 膚色冷暖 add,P03 髮黑素 max,P04 髮紅素 min,P05 眼色深淺 max,P06 雀斑 max,B01 身高 add,B02 骨架 add,B03 四肢比例 add,B04 肌肉傾向 add,B05 脂肪傾向 add,B06 嗓音音高 add,' +
  'V01 代謝效率 add,V02 耐熱 add,V03 耐寒 add,V04 日照耐受 add,V05 睡眠需求 add,V06 生育力 add,V07 老化速度 add,V08 免疫傾向 add,M01 白化 rec,M02 色覺差異 rec,M03 乳糖耐受 dom,M04 凝血偏慢 rec').split(',').map(x => x.split(' '));
const disc = r => r === 'rec' || r === 'dom', hp = (...p) => sha(p.join('|'));
function founder(world, who, pool) {
  return LOCI.map(([id, , r]) => ['M', 'P'].map(side => { const h = hp(world, 'founder', who, id, side); if (disc(r)) return +(u32(h) % 10000 < (pool[id] || 0));
    const [m, sd] = pool[id] || [128, 36]; return clamp(m + D((h[0] + h[1] + h[2] + h[3] - 510) * sd, 148), 0, 255); }));
}
function child(world, birth, mo, fa) {
  return LOCI.map(([id, , r], i) => [['M', mo], ['P', fa]].map(([side, par]) => { const h = hp(world, 'birth', birth, id, side); let a = par[i][h[0] & 1]; const q = u32(h, 1) % 1000000;
    if (disc(r)) return q < 10 ? 1 - a : a; if (q < 200) { const st = 1 + h[5] % 16; a = clamp(a + (h[6] & 1 ? st : -st), 0, 255); } return a; }));
}
function express(g) { const o = {}; LOCI.forEach(([id, , r], i) => { const [a, b] = g[i]; o[id] = r === 'add' ? D(a + b, 2) : r === 'max' ? Math.max(a, b) : r === 'min' ? Math.min(a, b) : r === 'rec' ? a & b : a | b; }); return o; }
const tag = raw => { const b = new Uint8Array(4 + raw.length); b.set([68, 69, 69, 49]); b.set(raw, 4); return sha(b).slice(0, 4); };
function encode(g) { const raw = Uint8Array.from(g.flat()), all = [...raw, ...tag(raw)]; let bits = 0, n = 0, out = ''; for (const x of all) { bits = (bits << 8) | x; n += 8; while (n >= 5) { n -= 5; out += B32[(bits >> n) & 31]; } bits &= (1 << n) - 1; } return 'DEE1-' + out; }
function decode(t) {
  need(typeof t === 'string' && t.startsWith('DEE1-') && t.length === 165, 'DNA_FORMAT'); let bits = 0, n = 0; const all = [];
  for (const c of t.slice(5)) { const v = B32.indexOf(c); need(v >= 0, 'DNA_FORMAT'); bits = (bits << 5) | v; n += 5; if (n >= 8) { n -= 8; all.push((bits >> n) & 255); bits &= (1 << n) - 1; } }
  const raw = Uint8Array.from(all.slice(0, 96)); need([...tag(raw)].every((x, i) => x === all[96 + i]), 'DNA_CHECK');
  const g = LOCI.map((_, i) => [raw[2 * i], raw[2 * i + 1]]); need(LOCI.every(([, , r], i) => !disc(r) || Math.max(...g[i]) <= 1), 'DNA_FORMAT'); return g;
}

// ---------- 開局 ----------
const COST = { talk: 1, tell: 1, rest: 1, volunteer: 1, tend: 1, petition: 1, sign: 1, sell_home: 0, haul: 1, imp: 0, repay: 0, project: 1, cancel: 0, focus: 1, gate: 1, place: 1, pact_offer: 1, pact_answer: 1, offer: 1, accept: 1, withdraw: 0, dispatch: 0, lend: 1, buy: 1, audit: 1, answer: 1, evac: 1, disclose: 1, mend: 1, policy: 1, level: 0, stop: 0, draft_ok: 0, draft_no: 0, choose: 0,
  plot: 1, drop: 0, gift: 1, reconcile: 1, favor: 1, propose: 1, hearth: 1, teach: 1, praise: 1, scold: 1, appoint: 1, blackmail: 1, expose: 1, feast: 2, cope: 1, quit: 0 };
const POLICY_OPS = ['offer', 'accept', 'buy', 'gate', 'project', 'mend', 'answer'], SECRET = ['private-canal', 'book-grain', 'book-cash', 'double-promise', 'levee-flaw', 'stash', 'bob-debt', 'gauge-forged'];
const SKILL = { farm: 0, build: 1, trade: 2, govern: 3, talk: 4, study: 5, care: 6, guard: 7 };
const pop = v => v.kids + v.adults + v.elders, season = t => Math.min(2, D(t, 12)), market = t => [4, 3, 2][season(t)];
const totals = s => Object.fromEntries(ITEMS.map(i => [i, sum(vals(s.acc).map(a => a[i])) - s.ext[i]]));
const flowAt = (s, t) => D(W.flow[t] * (s.era.sky || [100, 100])[+(t >= 12)], 100) + roll(s, 5, 'flow', t) - 2;
function genome(seed, p, looks = {}) { const c = W.people[p] || {}; return p in looks ? decode(looks[p]) : c.mother ? child(seed, 'born-' + p, genome(seed, c.mother, looks), genome(seed, c.father, looks)) : founder(seed, p, W.pool); }
const traits = g => { const e = express(g); return W.traits.filter(x => x[3] === '>=' ? e[x[2]] >= x[4] : e[x[2]] <= x[4]).map(x => x[0]); }, has = (s, p, x) => s.people[p].traits.includes(x);
function genesis(seed, ctrl, looks, made, er) {
  er = L.fitEra(er);
  const s = { v: 0, seed, t: 0, n: 0, ctrl, slots: 3, flow: 0, gateA: 999, road: 0, alarm: 0, water: 0, debt: 60, acc: copy(W.acc), ext: Object.fromEntries(ITEMS.map(i => [i, 0])), book: copy(W.book), vill: {}, people: {},
    offices: copy(W.offices), rel: copy(W.rel), facts: copy(W.facts), mem: {}, flags: { private: 1 }, contracts: {}, orders: {}, projects: {}, petitions: {}, signs: [], policies: {}, drafts: {}, plog: [], log: [], ev: {}, seen: {}, evac: {}, ties: {}, hooks: {}, schemes: {}, cool: {}, asked: [], pact: { st: 'NONE', by: '', to: '', share: 50, help: 0, t: 0 }, era: er };
  for (const k of ['A', 'B']) { s.vill[k] = { ...W.vill[k], focus: 'farm', place: 'self', wet: 0, hist: [], neck: 'water', green: 60, take: 0, short: 0, hungry: 0, pop0: 0, born: 0, dead: 0, left: 0 }; s.vill[k].pop0 = pop(s.vill[k]); }
  for (const p of keys(W.people)) { const c = W.people[p]; s.people[p] = { home: c.home, age: c.age, temper: [...c.temper], skill: [...c.skill], load: 200, brk: 0, hab: [], dna: encode(genome(seed, p, looks)), traits: traits(genome(seed, p, looks)) }; }
  L.settle(s, made); need(ctrl === 'observer' || ctrl in s.people, 'BAD_ARGS'); s.floodAt = 17 + roll(s, 3, 'flood'); s.flow = flowAt(s, 0); s.init = totals(s); note(s, 'start', '*', {}); events(s); check(s); return s;
}

// ---------- 帳本與小工具 ----------
function move(s, a, b, item, q) {
  if (a[0] !== '#') q = Math.min(q, s.acc[a][item]); q = Math.max(0, q);
  if (a[0] === '#') s.ext[item] += q; else s.acc[a][item] -= q; if (b[0] === '#') s.ext[item] -= q; else s.acc[b][item] += q; return q;
}
const nid = (s, k) => { s.n += 1; return k + String(s.n).padStart(3, '0'); }, flag = (s, k) => s.flags[k] ?? 0, bump = (s, k, d = 1) => { s.flags[k] = flag(s, k) + d; };
const rel = (s, a, b) => s.rel[a + '>' + b] || [10, 35];
function relAdd(s, a, b, trust, close) { if (a === b) return; const r = rel(s, a, b); s.rel[a + '>' + b] = [clamp(r[0] + close, 0, 100), clamp(r[1] + trust, 0, 100)]; }
const loadAdd = (s, p, d) => { if (p in s.people && s.people[p].age >= 3) s.people[p].load = clamp(s.people[p].load + d, 0, 1000); }, temper = (s, p, a) => s.people[p].temper[W.axes.indexOf(a)], skill = (s, p, k) => s.people[p].skill[SKILL[k]];
const learn = (s, p, k) => { const i = SKILL[k]; if (p in s.people) s.people[p].skill[i] = Math.min(100, s.people[p].skill[i] + 1); }, knows = (s, p, f) => (s.facts[f] || []).includes(p);
const tell = (s, f, p) => { if (!knows(s, p, f)) s.facts[f] = [...(s.facts[f] || []), p].sort(); }, remember = (s, who, about, code) => { (s.mem[who] ||= []).push([s.t, about, code]); };
const note = (s, k, to, d) => { s.log.push({ t: s.t, k, to, d }); }, holder = (s, v) => s.offices['chief' + v];
const owner = (s, a) => a === 'A' || a === 'B' ? holder(s, a) : { shen: 'shen-he', lu: 'lu-yuan', ye: 'ye-lan', me: 'me' in s.people ? 'me' : 'mate' }[a] || '', other = v => v === 'A' ? 'B' : 'A';
const active = (s, v) => keys(s.projects).filter(k => s.projects[k].v === v && s.projects[k].st === 'ACTIVE');
const seenStock = (s, v, item, who) => knows(s, who, 'book-' + item) ? s.acc[v][item] : s.acc[v][item] + ((s.book[v] || {})[item] || 0);
function outlook(s, v, who, n) { const h = s.vill[v].hist.slice(-n); if (h.length < n) return null; const eat = pop(s.vill[v]) - (v === 'A' ? L.shenN(s) : 0) - L.house(s, v), net = Math.min(...h) - eat, g = seenStock(s, v, 'grain', who); return { net, eat, grain: g, last: net >= 0 ? 99 : D(g, -net) }; }

// ---------- 指令 ----------
function act(s, who, op, a, via = '') {
  need(op in COST && a && typeof a === 'object' && !Array.isArray(a), 'BAD_ARGS'); need(who in s.people, 'NO_AUTHORITY'); if (via) need(POLICY_OPS.includes(op), 'ASK_HUMAN');
  let cost = COST[op]; if (op === 'choose') cost = option(s, who, a)[1].slot || 0;
  if (who === s.ctrl && !via && cost) { need(s.slots > 0, 'NO_SLOT'); if (cost === 9) cost = Math.min(cost, s.slots); need(s.slots >= cost, 'NO_SLOT'); }
  const r = OPS[op](s, who, a); if (who === s.ctrl && !via && cost) { s.slots -= cost; loadAdd(s, who, 18 * cost); } return r;
}
const chiefOf = (s, who, v) => { need(v === 'A' || v === 'B', 'BAD_ARGS'); need(holder(s, v) === who, 'NO_AUTHORITY'); }, amount = (x, hi = 1000) => { need(isInt(x) && x >= 1 && x <= hi, 'BAD_ARGS'); return x; };
const person = (s, p, me) => { need(typeof p === 'string' && p in s.people && p !== me, 'BAD_ARGS'); need(!L.tiny(s, p), 'TOO_YOUNG'); return p; };
const toil = (s, me) => { const i = L.bearing(s, me); if (i) s.preg[i].work += 1; };
const OPS = {
  talk(s, me, a) {
    const p = person(s, a.to, me), r = rel(s, p, me), easy = temper(s, p, 'social') >= 0 ? 4 : 1; relAdd(s, p, me, 3 + D(easy, 2), 6 + easy); relAdd(s, me, p, 2, 6); loadAdd(s, me, r[1] >= 60 ? -24 : 0); learn(s, me, 'talk');
    let got = ''; for (const f of keys(s.facts)) if (knows(s, p, f) && !knows(s, me, f) && rel(s, p, me)[1] >= (SECRET.includes(f) ? 60 : 25) - (L.job(s, me).skill === 'study' ? 15 : 0)) { got = f; break; }
    if (got) { tell(s, got, me); note(s, 'learn', [me], { who: p, fact: got }); } else note(s, 'talk', [me], { who: p }); return { fact: got };
  },
  tell(s, me, a) {
    const p = person(s, a.to, me), f = a.fact; need(knows(s, me, f), 'BAD_ARGS'); need(!knows(s, p, f), 'STALE'); const ok = rel(s, p, me)[1] >= 30; if (ok) { tell(s, f, p); relAdd(s, p, me, 4, 3); }
    note(s, ok ? 'told' : 'unheard', [me, p], { who: p, by: me, fact: f }); if (ok && f === 'private-canal' && p === holder(s, 'A') && me === 'shen-he') s.flags.canal_told = 1; return { ok: +ok };
  },
  rest(s, me) { loadAdd(s, me, (has(s, me, 'T09') ? -81 : has(s, me, 'T10') ? -99 : -90) - D(s.people[me].vig - 50, 4)); return {}; },
  volunteer(s, me, a) { const k = a.project; need(k in s.projects && s.projects[k].st === 'ACTIVE', 'STALE'); s.projects[k].done += (has(s, me, 'T03') ? 7 : 6) + (L.job(s, me).op === 'build' ? 4 : 0); toil(s, me); learn(s, me, 'build'); relAdd(s, holder(s, s.projects[k].v), me, 3, 2); finish(s, k); return {}; },
  tend(s, me) { const k = me === 'shen-he' ? 'tend' : 'tend_me'; need(me === 'shen-he' || L.job(s, me).plot, 'NO_AUTHORITY'); need(!flag(s, k), 'STALE'); s.flags[k] = 1; toil(s, me); learn(s, me, 'farm'); return {}; },
  petition(s, me, a) {
    const k = a.kind; need(['canal', 'clinic', 'levee', 'private'].includes(k), 'BAD_ARGS'); const v = s.people[me].home; if (k === 'private') need(me === 'shen-he' && flag(s, 'private') > -1 && !flag(s, 'canal_clear'), 'STALE');
    need(!vals(s.petitions).some(p => p.kind === k && p.v === v && p.st === 'OPEN'), 'STALE'); petition(s, me, k, v); return {};
  },
  sign(s, me, a) {
    const p = person(s, a.who, me); need(['NONE', 'BROKEN'].includes(s.pact.st) && !s.signs.includes(p), 'STALE'); need(s.people[p].age >= 18, 'BAD_ARGS');
    if (rel(s, p, me)[1] < 30) { relAdd(s, p, me, 4, 4); note(s, 'nosign', [me], { who: p }); return { ok: 0 }; }
    if (!s.signs.includes(me)) s.signs.push(me); s.signs.push(p); note(s, 'signed', [me], { who: p, n: s.signs.length }); if (s.signs.length === 4) petition(s, me, 'pact', 'A'); return { ok: 1 };
  },
  sell_home(s, me, a) { need(['shen-he', 'me', 'mate'].includes(me), 'NO_AUTHORITY'); const q = amount(a.q), own = purse(me), v = s.people[me].home; need(q % 10 === 0 && s.acc[own].grain >= q, 'LACK'); const c = q / 10 * market(s.t); need(s.acc[v].cash >= c, 'LACK'); move(s, own, v, 'grain', q); move(s, v, own, 'cash', c); return {}; },
  haul(s, me) { need(me === 'lu-yuan' || L.job(s, me).op === 'haul', 'NO_AUTHORITY'); need(!s.road, 'ROAD_CUT'); toil(s, me); move(s, '#craft', me === 'lu-yuan' ? 'lu' : 'me', 'cash', 4); learn(s, me, 'trade'); return {}; },
  imp(s, me, a) { need(me === 'lu-yuan', 'NO_AUTHORITY'); const q = amount(a.q, 100); need(q % 10 === 0, 'BAD_ARGS'); order(s, 'lu', 'grain', q, q / 10 * market(s.t), 2); return {}; },
  repay(s, me, a) { need(me === 'lu-yuan', 'NO_AUTHORITY'); const q = Math.min(amount(a.q), s.debt); need(q > 0 && s.acc.lu.cash >= q, 'LACK'); move(s, 'lu', '#debt', 'cash', q); s.debt -= q; note(s, 'repay', [me], { q, left: s.debt }); return {}; },
  project(s, me, a) {
    const v = a.v, k = a.kind; chiefOf(s, me, v); need(k in W.projects, 'BAD_ARGS'); const P = W.projects[k], x = s.vill[v]; need(!active(s, v).length, 'WORKING');
    need(!(k === 'canal' && x.canal >= 2) && !(k === 'clinic' && x.clinic) && !(k === 'road' && !s.road), 'GOAL_MET'); need(s.acc[v].mat >= P.mat, 'LACK'); move(s, v, '#use', 'mat', P.mat);
    const i = nid(s, 'p'); s.projects[i] = { v, kind: k, done: 0, work: P.work, st: 'ACTIVE', t: s.t, end: -1 }; note(s, 'build', '*', { v, kind: k }); return { id: i };
  },
  cancel(s, me, a) { const i = a.id; need(i in s.projects && s.projects[i].st === 'ACTIVE', 'STALE'); const P = s.projects[i]; chiefOf(s, me, P.v); P.st = 'CANCELLED'; P.end = s.t; move(s, '#use', P.v, 'mat', P.done ? 0 : D(W.projects[P.kind].mat, 2)); note(s, 'cancel', '*', { v: P.v, kind: P.kind }); return {}; },
  focus(s, me, a) { chiefOf(s, me, a.v); need(['farm', 'build', 'care'].includes(a.mode), 'BAD_ARGS'); s.vill[a.v].focus = a.mode; return {}; },
  place(s, me, a) { chiefOf(s, me, a.v); need(a.place in W.places, 'BAD_ARGS'); s.vill[a.v].place = a.place; return {}; },
  gate(s, me, a) { chiefOf(s, me, 'A'); need(isInt(a.q) && a.q >= 0 && a.q <= 999, 'BAD_ARGS'); s.gateA = a.q; return {}; },
  pact_offer(s, me, a) {
    const v = holder(s, 'A') === me ? 'A' : 'B'; chiefOf(s, me, v); need(['NONE', 'BROKEN'].includes(s.pact.st), 'STALE'); need(isInt(a.share) && a.share >= 20 && a.share <= 80 && (a.help === 0 || a.help === 1), 'BAD_ARGS');
    s.pact = { st: 'OFFER', by: me, to: holder(s, other(v)), share: a.share, help: a.help, t: s.t }; note(s, 'pact-offer', [me, s.pact.to], { by: me, share: a.share, help: a.help }); return {};
  },
  pact_answer(s, me, a) {
    const P = s.pact; need(P.st === 'OFFER' && P.to === me, 'STALE'); need(a.yes === 0 || a.yes === 1, 'BAD_ARGS'); P.st = a.yes ? 'ON' : 'NONE'; P.t = s.t; note(s, a.yes ? 'pact-on' : 'pact-no', a.yes ? '*' : [me, P.by], { share: P.share, help: P.help });
    relAdd(s, P.by, me, a.yes ? 8 : -6, a.yes ? 6 : 0); relAdd(s, me, P.by, a.yes ? 8 : 0, a.yes ? 6 : 0); return {};
  },
  offer(s, me, a) {
    const k = acctOf(s, me, a), b = a.buyer, q = amount(a.q), c = amount(a.price, 500); need(['A', 'B', 'lu'].includes(b) && b !== k && q % 10 === 0, 'BAD_ARGS'); need(s.acc[k].grain >= q, 'LACK');
    const i = nid(s, 'c'); s.contracts[i] = { seller: k, buyer: b, q, price: c, st: 'OFFER', t: s.t, due: -1, exp: s.t + 4 }; note(s, 'offer', [me, owner(s, b)], { id: i, by: k, q, price: c }); return { id: i };
  },
  accept(s, me, a) { const c = contract(s, a.id, 'OFFER'); need(owner(s, c.buyer) === me, 'NO_AUTHORITY'); need(s.acc[c.buyer].cash >= c.price, 'LACK'); move(s, c.buyer, 'transit', 'cash', c.price); c.st = 'ACCEPT'; note(s, 'accept', [me, owner(s, c.seller)], { id: a.id }); if (owner(s, c.seller) !== s.ctrl) ship(s, a.id); return {}; },
  dispatch(s, me, a) { const c = contract(s, a.id, 'ACCEPT'); need(owner(s, c.seller) === me, 'NO_AUTHORITY'); ship(s, a.id); return {}; },
  withdraw(s, me, a) { const c = contract(s, a.id, 'OFFER'); need([owner(s, c.seller), owner(s, c.buyer)].includes(me), 'NO_AUTHORITY'); c.st = 'WITHDRAWN'; note(s, 'withdraw', [owner(s, c.seller), owner(s, c.buyer)], { id: a.id }); return {}; },
  lend(s, me, a) { const v = acctOf(s, me, a), to = a.to, q = amount(a.q); need(['A', 'B', 'shen'].includes(to) && to !== v, 'BAD_ARGS'); need(s.acc[v].grain >= q, 'LACK'); move(s, v, to, 'grain', q); const p = owner(s, to); relAdd(s, p, me, clamp(D(q, 5), 2, 18), 5); remember(s, p, me, 'lent'); note(s, 'lend', [me, p], { by: v, dest: to, q }); return {}; },
  buy(s, me, a) { const v = a.v; chiefOf(s, me, v); const it = a.item, q = amount(a.q, 200); need(['grain', 'mat', 'med'].includes(it), 'BAD_ARGS'); if (it === 'grain') need(q % 10 === 0, 'BAD_ARGS'); order(s, v, it, q, buyCost(s, it, q), 1); note(s, 'order', [me], { item: it, q }); return {}; },
  audit(s, me, a) {
    const v = a.v; chiefOf(s, me, v); const d = s.book[v], g = d.grain, c = d.cash; tell(s, 'book-grain', me); s.flags['audit_' + v] = s.t + 1; learn(s, me, 'govern');
    if (s.acc.stash.grain && v === 'A') { tell(s, 'stash', me); note(s, 'stash', [me], { q: s.acc.stash.grain }); const q = move(s, 'stash', v, 'grain', 999); d.grain = Math.max(0, d.grain - q); relAdd(s, 'lu-yuan', me, -15, -5); remember(s, 'lu-yuan', me, 'caught'); }
    note(s, 'audit', [me], { v, grain: g, cash: c }); if (d.grain > 0 && v === 'A' && !flag(s, 'ev05')) { s.flags.ev05 = 1; spawn(s, 'EV05', me, v); } return { grain: g, cash: c };
  },
  disclose(s, me, a) { const v = a.v; chiefOf(s, me, v); need(s.book[v].cash > 0 || s.book[v].grain > 0, 'STALE'); s.book[v] = { grain: 0, cash: 0 }; s.flags.book_clear = 1; note(s, 'disclose', '*', { v }); loadAdd(s, me, -120); for (const p of ['bob', 'alice', 'shen-he']) relAdd(s, p, me, p !== 'shen-he' ? 8 : 5, 0); return {}; },
  answer(s, me, a) {
    const i = a.id; need(i in s.petitions && s.petitions[i].st === 'OPEN', 'STALE'); const Q = s.petitions[i]; chiefOf(s, me, Q.v); need(a.yes === 0 || a.yes === 1, 'BAD_ARGS');
    if (a.yes) { if (['canal', 'clinic', 'levee'].includes(Q.kind)) OPS.project(s, me, { v: Q.v, kind: Q.kind }); if (Q.kind === 'private') { s.flags.canal_clear = 1; s.flags.private = Math.min(1, flag(s, 'private')); } if (Q.kind === 'pact' && ['NONE', 'BROKEN'].includes(s.pact.st)) OPS.pact_offer(s, me, { share: 50, help: 1 }); }
    Q.st = a.yes ? 'YES' : 'NO'; relAdd(s, Q.by, me, a.yes ? 8 : -6, 2); note(s, 'answered', [me, Q.by], { kind: Q.kind, yes: a.yes }); return {};
  },
  evac(s, me) { chiefOf(s, me, 'B'); need(!('n' in s.evac), 'STALE'); s.evac = { t: s.t, n: 90, beds: 50 }; note(s, 'evac', '*', {}); spawn(s, 'EV11', me, 'B'); return {}; },
  mend(s, me, a) { const v = a.v, w = a.what; chiefOf(s, me, v); need(w === 'canal' || w === 'levee', 'BAD_ARGS'); need(s.acc[v].mat >= 2, 'LACK'); move(s, v, '#use', 'mat', 2); const x = s.vill[v]; x[w + 'c'] = Math.min(100, x[w + 'c'] + 25); return {}; },
  policy(s, me, a) {
    const k = a.kind, v = a.v, ex = a.ex, lv = a.lv; chiefOf(s, me, v); need(k in W.policies, 'BAD_ARGS'); const P = W.policies[k]; need(ex in s.people && ex !== me && s.people[ex].age >= 18, 'BAD_ARGS'); need(isInt(lv) && lv >= 1 && lv <= P.max, 'ASK_HUMAN'); need(!(k === 'WATER_SHARE' && v !== 'A'), 'BAD_ARGS');
    const goal = { ...P.goal }, bud = { ...P.budget }; for (const [src, dst] of [[a.goal || {}, goal], [a.budget || {}, bud]]) for (const f of keys(src)) { need(f in dst && isInt(src[f]) && src[f] >= 0 && src[f] <= 500, 'BAD_ARGS'); dst[f] = src[f]; }
    const i = v + '-' + k; s.policies[i] = { kind: k, v, owner: me, ex, lv, goal, budget: bud, reserve: { ...P.reserve }, spent: {}, t: s.t, exp: s.t + 24, code: '', op: '', runs: 0 }; note(s, 'policy', [me, ex], { id: i, ex, lv }); return { id: i };
  },
  level(s, me, a) { const p = mine(s, me, a.id); need(p.ex in s.people, 'EXECUTOR_GONE'); need(isInt(a.lv) && a.lv >= 0 && a.lv <= W.policies[p.kind].max, 'ASK_HUMAN'); p.lv = a.lv; return {}; },
  stop(s, me, a) { mine(s, me, a.id); delete s.policies[a.id]; for (const d of keys(s.drafts)) if (s.drafts[d].pid === a.id) delete s.drafts[d]; return {}; },
  draft_ok(s, me, a) { const d = draft(s, me, a.id); delete s.drafts[a.id]; OPS[d.op](s, me, d.args); bump(s, 'draft_ok'); note(s, 'draft-ok', [me], { pid: d.pid, op: d.op }); return {}; },
  draft_no(s, me, a) { const d = draft(s, me, a.id); delete s.drafts[a.id]; note(s, 'draft-no', [me], { pid: d.pid }); return {}; },
  choose(s, me, a) {
    const [i, o] = option(s, me, a); need(affordable(s, o, s.ev[i]), o.know ? 'NO_SECRET' : 'LACK'); const x = s.ev[i]; delete s.ev[i]; note(s, 'chose', [me], { e: x.e, opt: o.k });
    feel(s, me, o.ax); for (const f of o.eff) effect(s, me, x.v, f, x.by); return {};
  }
};
function petition(s, me, k, v) { const i = nid(s, 'q'); s.petitions[i] = { by: me, kind: k, v, st: 'OPEN', t: s.t }; if (k === 'private') tell(s, 'private-canal', holder(s, v)); note(s, 'petition', [me, holder(s, v)], { by: me, kind: k, id: i }); }
function order(s, acct, item, q, cash, wait) { need(s.acc[acct].cash >= cash, 'LACK'); move(s, acct, '#market', 'cash', cash); move(s, '#market', 'transit', item, q); s.orders[nid(s, 'o')] = { acct, item, q, due: s.t + wait }; }
function finish(s, i) {
  const P = s.projects[i]; if (P.st !== 'ACTIVE' || P.done < P.work) return; P.done = P.work; P.st = 'DONE'; P.end = s.t; const x = s.vill[P.v], k = P.kind;
  if (k === 'farm') x.plots += 1; if (k === 'canal') { x.canal += 1; x.canalc = 100; } if (k === 'levee') { x.levee += 30; x.leveec = 100; } if (k === 'house') x.beds += 25; if (k === 'clinic') x.clinic = 1; if (k === 'road') s.road = 0; note(s, 'built', '*', { v: P.v, kind: k });
}
function acctOf(s, me, a) { for (const k of ['A', 'B', 'shen', 'lu']) if (owner(s, k) === me && (a.from == null || a.from === k)) return k; throw new Rejected('NO_AUTHORITY'); }
const contract = (s, i, st) => { need(i in s.contracts && s.contracts[i].st === st, 'STALE'); return s.contracts[i]; };
function ship(s, i) { const c = s.contracts[i]; need(s.acc[c.seller].grain >= c.q, 'LACK'); move(s, c.seller, 'transit', 'grain', c.q); c.st = 'MOVE'; c.due = s.t + 1; }
const buyCost = (s, it, q) => it === 'grain' ? D(q, 10) * (market(s.t) + 2) : q * W.price[it];
const mine = (s, me, i) => { need(i in s.policies && s.policies[i].owner === me, 'STALE'); return s.policies[i]; }, draft = (s, me, i) => { need(i in s.drafts && s.drafts[i].who === me, 'STALE'); return s.drafts[i]; };

// ---------- 委託 ----------
const capacity = (s, ex) => 1 + D(skill(s, ex, 'govern'), 25), historyNeed = (s, ex) => { const x = temper(s, ex, 'think'); return x >= 40 ? 3 : x <= -20 ? 1 : 2; };
const privateKnown = (s, ...ps) => ps.some(p => knows(s, p, 'private-canal')) ? Math.max(0, flag(s, 'private')) : 0;
function decide(s, p) {
  const v = p.v, k = p.kind, g = p.goal, ex = p.ex, x = s.vill[v], sk = W.policies[k].skill, bias = temper(s, ex, 'risk') <= -40 || temper(s, ex, 'think') >= 40 ? 1100 : temper(s, ex, 'gain') >= 40 ? 900 : 1000;
  const e = Math.max(0, 200 - 2 * skill(s, ex, sk)) + (s.people[ex].load >= 700 ? 50 : 0), err = roll(s, 2 * e + 1, 'err', p.kind, s.t) - e; let o, grain, fl;
  if (k === 'FOOD_FLOOR' || k === 'SELL_SURPLUS') { o = outlook(s, v, ex, historyNeed(s, ex)); if (!o) return [null, 'NEED_HISTORY']; grain = D(o.grain * (1000 + err), 1000); fl = D(g.floor * o.eat * bias, 1000); }
  if (k === 'FOOD_FLOOR') {
    if (grain >= fl && grain + o.net * 2 >= 0) return [null, 'GOAL_MET'];
    const due = sum(vals(s.orders).filter(z => z.acct === v && z.item === 'grain').map(z => z.q)) + sum(vals(s.contracts).filter(c => c.buyer === v && (c.st === 'ACCEPT' || c.st === 'MOVE')).map(c => c.q)); if (due >= o.eat) return [null, 'WAIT_OTHER_PARTY'];
    const best = Object.entries(s.contracts).filter(([, c]) => c.buyer === v && c.st === 'OFFER').map(([i, c]) => [D(c.price * 1000, c.q), i]).sort((a, b) => a[0] - b[0] || (a[1] < b[1] ? -1 : 1));
    if (best.length && best[0][0] <= g.price10 * 100) return [['accept', { id: best[0][1] }, { cash: s.contracts[best[0][1]].price }], 'OK'];
    if (s.road) return [null, 'ROAD_CUT']; if (market(s.t) + 2 > g.price10) return [null, best.length ? 'PRICE_TOO_HIGH' : 'NO_OFFER_SEEN'];
    const q = Math.min(60, D(Math.max(0, (p.budget.cash || 0) - (p.spent.cash || 0)), market(s.t) + 2) * 10); return q ? [['buy', { v, item: 'grain', q }, { cash: buyCost(s, 'grain', q) }], 'OK'] : [null, 'BUDGET_EMPTY'];
  }
  if (k === 'SELL_SURPLUS') {
    if (vals(s.contracts).some(c => c.seller === v && c.st === 'OFFER')) return [null, 'WAIT_OTHER_PARTY']; if (grain - g.lot < fl) return [null, 'FLOOR_REACHED']; if (o.net < 0 && grain - g.lot + o.net * 8 < fl) return [null, 'FORECAST_SHORT'];
    const b = vals(s.contracts).some(c => c.seller === v && c.buyer === other(v) && (c.st === 'EXPIRED' || c.st === 'WITHDRAWN') && s.t - c.t <= 8) ? 'lu' : other(v); return [['offer', { buyer: b, q: g.lot, price: D(g.lot, 10) * g.price10, from: v }, { grain: g.lot }], 'OK'];
  }
  if (k === 'WATER_SHARE') { const q = s.pact.st !== 'ON' ? 999 : Math.max(0, D(s.flow * s.pact.share, 100) - privateKnown(s, ex, p.owner)); return s.gateA === q ? [null, 'GOAL_MET'] : [['gate', { q }, {}], 'OK']; }
  if (k === 'EXPAND' || k === 'REPAIR') {
    if (active(s, v).length) return [null, 'WORKING']; let kind = '';
    if (k === 'REPAIR') { if (s.road) kind = 'road'; else if (x.beds < pop(x)) kind = 'house'; else if (flag(s, 'hit_' + v) && x.levee < 70) kind = 'levee'; }
    else if (p.lv === 4 && temper(s, ex, 'think') < 0 && temper(s, ex, 'gain') >= 40) kind = 'farm';
    else { for (const c of W.places[x.place].order) { if (c === 'canal' && x.neck === 'water' && x.canal < 2) kind = c; else if (c === 'house' && x.beds < pop(x)) kind = c; else if (c === 'clinic' && !x.clinic) kind = c; else if (c === 'levee' && x.levee < 100 && (x.place === 'water' || knows(s, ex, 'old-record') || knows(s, p.owner, 'old-record'))) kind = c; else if (c === 'farm' && x.neck === 'land') kind = c; if (kind) break; } if (!kind && x.neck === 'labor') return [null, 'BOTTLENECK_ELSEWHERE']; }
    return kind ? [['project', { v, kind }, { mat: W.projects[kind].mat }], 'OK'] : [null, 'GOAL_MET'];
  }
  if (k === 'MAINTAIN') { const w = x.canalc < g.cond ? 'canal' : x.leveec < g.cond ? 'levee' : ''; return w ? [['mend', { v, what: w }, { mat: 2 }], 'OK'] : [null, 'GOAL_MET']; }
  if (k === 'MEDICINE') { const have = s.acc[v].med + sum(vals(s.orders).filter(z => z.acct === v && z.item === 'med').map(z => z.q)); if (have >= g.floor) return [null, 'GOAL_MET']; const q = g.floor - have; return [['buy', { v, item: 'med', q }, { cash: q * W.price.med }], 'OK']; }
  if (k === 'REVIEW') { for (const i of keys(s.petitions)) { const Q = s.petitions[i]; if (Q.v === v && Q.st === 'OPEN') { if (Q.kind === 'private' || Q.kind === 'pact') return [null, 'ASK_HUMAN']; if (active(s, v).length) return [null, 'WORKING']; return [['answer', { id: i, yes: 1 }, { mat: W.projects[Q.kind].mat }], 'OK']; } } return [null, 'GOAL_MET']; }
  if (k === 'EVACUATE') return v !== 'B' || 'n' in s.evac || !s.alarm ? [null, 'GOAL_MET'] : [['evac', {}, {}], 'OK'];
  return [null, 'NOT_SUPPORTED'];
}
function runPolicies(s) {
  const used = {}, ord = Object.keys(W.policies), ids = Object.keys(s.policies).sort((a, b) => ord.indexOf(s.policies[a].kind) - ord.indexOf(s.policies[b].kind) || (a < b ? -1 : 1));
  for (const i of ids) {
    const p = s.policies[i]; let a = null, code; if (!p.lv) continue; const ex = p.ex; used[ex] = (used[ex] || 0) + 1; if ((s.t - p.t) % 4 === 0) p.spent = {};
    if (holder(s, p.v) !== p.owner) code = 'OFFICE_LOST'; else if (s.t >= p.exp) code = 'EXPIRED'; else if (used[ex] > capacity(s, ex) || s.people[ex].load >= 900) code = 'EXECUTOR_BUSY'; else if (vals(s.drafts).some(d => d.pid === i)) code = 'ASK_HUMAN';
    else { [a, code] = decide(s, p); if (a) for (const it of keys(a[2])) { const q = a[2][it]; if (it in p.budget && (p.spent[it] || 0) + q > p.budget[it]) { a = null; code = 'BUDGET_EMPTY'; break; } if (Math.min(seenStock(s, p.v, it, ex), seenStock(s, p.v, it, p.owner)) - q < (p.reserve[it] || 0)) { a = null; code = 'RESERVE_GUARD'; break; } } }
    if (a) {
      if (p.lv === 1) { note(s, 'hint', [p.owner], { pid: i, op: a[0], args: a[1] }); code = 'DRAFT_ONLY'; }
      else if (p.lv === 2 || !POLICY_OPS.includes(a[0])) { s.drafts[nid(s, 'd')] = { pid: i, who: p.owner, op: a[0], args: a[1], cost: a[2], exp: s.t + 3 }; code = 'ASK_HUMAN'; }
      else try { act(s, p.owner, a[0], a[1], i); for (const it in a[2]) p.spent[it] = (p.spent[it] || 0) + a[2][it]; p.runs += 1; loadAdd(s, ex, 12); } catch (e) { if (!(e instanceof Rejected)) throw e; code = 'OWNER_REJECTED'; }
    }
    if (p.lv >= 3 && code !== 'EXECUTOR_BUSY' && temper(s, ex, 'faith') <= -20 && temper(s, ex, 'gain') >= 40 && p.v === 'A' && !watched(s, ex) && roll(s, 100, 'skim', i, s.t) < 30) { const q = move(s, 'A', 'stash', 'grain', clamp(D(s.acc.A.grain, 50), 2, 8)); s.book.A.grain += q; }
    p.code = code; p.op = a ? a[0] : ''; s.plog.push([s.t, i, code, a ? a[0] : '', a ? a[1] : {}, ex]);
  }
}

// ---------- 人心：壓力、關係、謀劃 ----------
const purse = p => p === 'me' || p === 'mate' ? 'me' : BD.purse[p] || '', grown = (s, p) => s.people[p].age >= 18, kin = (s, a, b) => L.kin(s, a, b), pk = (a, b) => [a, b].sort().join('|'), tie = (s, a, b) => s.ties[pk(a, b)] || '';
const setTie = (s, a, b, k) => { if (a === b) return; if (k) s.ties[pk(a, b)] = k; else delete s.ties[pk(a, b)]; };
const spouse = (s, p) => keys(s.people).find(q => q !== p && tie(s, p, q) === 'spouse') || (BD.wed.includes(p) ? 'gone' : ''), hook = (s, a, b) => s.hooks[a + '>' + b], bears = (s, p) => { const x = s.people[p].load; return x >= 900 ? 3 : x >= 700 ? 2 : x >= 400 ? 1 : 0; };
function nature(s, p, ax) { const out = []; for (const a of keys(ax)) { const z = temper(s, p, a) * ax[a]; if (z <= -40) out.push([a, 70]); else if (z >= 40) out.push([a, -24]); } return out; }
const feel = (s, p, ax) => { for (const [, d] of nature(s, p, ax)) loadAdd(s, p, d); };
const crowd = (s, v, p) => { const l = keys(s.people).filter(q => q !== p && grown(s, q) && s.people[q].home === v).map(q => rel(s, q, p)[1]); return D(sum(l), Math.max(1, l.length)); };
const secrets = (s, me, p) => keys(s.facts).filter(f => BD.about[f] === p && knows(s, me, f));
function score(s, me, k, p) {
  const A = BD.acts[k], r = rel(s, p, me), m = rel(s, me, p), near = +(m[0] >= 20), out = [['base', A.base, 1], ['skill', D(skill(s, me, A.skill) - 30, 2), 1]];
  if (!A.noTrust) out.push(['close', D(r[0] - 30, 3), 1], ['trust', D(r[1] - 40, 3), +(r[1] >= 45 || m[0] >= 20)]);
  if (A.per && keys(A.per).length) out.push(['per', D(sum(keys(A.per).map(a => A.per[a] * temper(s, p, a))), 5), near]);
  if (!A.noTrust) {
    let z = 0; for (const a of W.axes) { const x = temper(s, me, a), y = temper(s, p, a); if (Math.abs(x) >= 40 && Math.abs(y) >= 40) z += (x > 0) === (y > 0) ? 8 : -8; } if (z) out.push(['match', z, near]);
    const t = { friend: 18, lover: 36, spouse: 40, rival: -36 }[tie(s, me, p)] || 0; if (t) out.push(['tie', t, 1]); if (hook(s, me, p)) out.push(['hook', 12, 1]);
  }
  if (A.romance) out.push(['like', L.likes(s, p).includes(L.sex(s, me)) ? 8 : -95, +(m[0] >= 40)]);
  if (A.crowd) out.push(['crowd', D(crowd(s, s.people[p].home, me) - crowd(s, s.people[p].home, p), 2), 1]);
  if (['oust', 'expose', 'blackmail'].includes(k) && secrets(s, me, p).length) out.push(['proof', 18, 1]); const b = bears(s, me); if (b) out.push(['tired', -5 * b, 1]); return out;
}
const chance = (l, seen) => clamp(sum(l.filter(x => x[2] || !seen).map(x => x[1])), 5, 95), speed = (s, me, k) => { const A = BD.acts[k]; return clamp(D(100, A.dur) + D(skill(s, me, A.skill) - 40, 4), 10, 60); };
const spotted = (s, me, p) => clamp(13 + D(temper(s, p, 'think'), 6) + (s.people[p].home === 'B' ? 6 : 0) - D(skill(s, me, 'study'), 6) + 3 * bears(s, me), 4, 45), cool = (s, k, d = -9) => s.t - (s.cool[k] ?? d);
function allowed(s, me, k, p) {
  const A = BD.acts[k], r = rel(s, p, me), V = ['A', 'B'].find(v => holder(s, v) === me) || '', off = keys(s.offices).filter(o => s.offices[o] === p), T = tie(s, me, p), dear = ['friend', 'lover', 'spouse'].includes(T), h = hook(s, me, p);
  if (['感情', '權謀', '職務'].includes(A.group) && !(grown(s, me) && grown(s, p))) return 'UNDERAGE';
  if (A.romance) { if (kin(s, me, p)) return 'KIN'; if (spouse(s, me) || spouse(s, p)) return 'TAKEN'; if (k === 'court' && T === 'lover') return 'GOAL_MET'; }
  if (A.close && r[0] < A.close) return 'TOO_FAR'; if (A.scheme && vals(s.schemes).some(z => z.who === me && !!BD.acts[z.k].secret === !!A.secret)) return 'BUSY_SCHEME';
  if (['befriend', 'court', 'sway'].includes(k) && T === 'rival') return 'RIVAL'; if (k === 'befriend' && dear) return 'GOAL_MET'; if (k === 'reconcile' && T !== 'rival') return 'NOT_NEEDED';
  if (k === 'gift' && (!purse(me) || s.acc[purse(me)].cash < 6)) return 'LACK'; if (k === 'favor' && !(h || r[1] >= 70 || dear)) return 'NO_FAVOR'; if (k === 'favor' && h && h[0] === 2 && s.t - h[2] < 6) return 'TOO_SOON'; if (k === 'favor' && !h && cool(s, `favor:${me}:${p}`) < 6) return 'TOO_SOON';
  if (k === 'hearth' && !(kin(s, me, p) || dear)) return 'NOT_CLOSE'; if (k === 'teach' && (grown(s, p) || !(kin(s, me, p) || r[0] >= 50))) return grown(s, p) ? 'NOT_NEEDED' : 'NOT_CLOSE'; if (['praise', 'scold', 'appoint'].includes(k) && (!V || s.people[p].home !== V)) return 'NO_AUTHORITY';
  if (['blackmail', 'expose'].includes(k) && !secrets(s, me, p).length) return 'NO_SECRET'; if (k === 'blackmail' && h) return 'GOAL_MET'; if (k === 'oust' && !off.length) return 'NOT_NEEDED';
  if (['gift', 'hearth', 'praise', 'scold', 'reconcile', 'propose', 'teach'].includes(k) && cool(s, `${k}:${me}:${p}`) < (['propose', 'reconcile'].includes(k) ? 4 : 2)) return 'TOO_SOON'; return '';
}
function acts(s, me, p) {
  const out = {}; if (!(me in s.people) || !(p in s.people) || p === me || L.tiny(s, p)) return out;
  for (const k of Object.keys(BD.acts)) { const A = BD.acts[k], e = allowed(s, me, k, p), x = { no: e, nat: nature(s, me, A.ax) }; if ('base' in A && e !== 'UNDERAGE' && e !== 'KIN') { const q = score(s, me, k, p); x.parts = q.map(([n, z, see]) => [n, see ? z : 0, see]); x.pct = chance(q, true); } if (A.scheme) x.turns = Math.ceil(100 / speed(s, me, k)); if (A.secret && e !== 'UNDERAGE') x.spot = clamp(rel(s, me, p)[0] >= 20 ? spotted(s, me, p) : 13 + 3 * bears(s, me), 4, 45); out[k] = x; } return out;
}
const begin = (s, me, k, p) => { const e = allowed(s, me, k, p); need(!e, e); feel(s, me, BD.acts[k].ax); s.cool[`${k}:${me}:${p}`] = s.t; };
function wed(s, a, b) { setTie(s, a, b, 'spouse'); for (const [x, y] of [[a, b], [b, a]]) { relAdd(s, x, y, 20, 30); loadAdd(s, x, -150); remember(s, x, y, 'wed'); } note(s, 'wed', '*', { who: b, by: a }); }
const watched = (s, p) => cool(s, 'watch:' + p) < 4, spread = (s, f) => { for (const q of keys(s.people)) if (grown(s, q)) tell(s, f, q); };
function shaky(s, p) { for (const o of keys(s.offices)) if (s.offices[o] === p && p !== s.ctrl && crowd(s, s.people[p].home, p) < 28) replace(s, o, ''); }
function replace(s, o, me) { const p = s.offices[o], v = BD.officeOf[o] || o.slice(-1), k = BD.officeSkill[o]; let best = null; for (const q of keys(s.people)) { if (q === p || !grown(s, q) || s.people[q].home !== v) continue; const z = crowd(s, v, q) + D(skill(s, q, k), 2) + (q === me ? 15 : 0) - (vals(s.offices).includes(q) ? 30 : 0); if (best === null || z > best[0]) best = [z, q]; } if (best) { s.offices[o] = best[1]; loadAdd(s, p, 120); loadAdd(s, best[1], 40); note(s, 'office', '*', { who: best[1], by: p, office: o }); } }
const addHabit = (s, p, h) => { if (!s.people[p].hab.includes(h)) s.people[p].hab = [...s.people[p].hab, h].sort(); };
Object.assign(OPS, {
  plot(s, me, a) { const p = person(s, a.to, me), k = a.k; need(typeof k === 'string' && k in BD.acts && BD.acts[k].scheme, 'BAD_ARGS'); begin(s, me, k, p); const i = nid(s, 'z'); s.schemes[i] = { who: me, k, to: p, done: 0, t: s.t }; note(s, 'plot', [me], { who: p, act: k }); return { id: i }; },
  drop(s, me, a) { need(a.id in s.schemes && s.schemes[a.id].who === me, 'STALE'); delete s.schemes[a.id]; return {}; },
  gift(s, me, a) { const p = person(s, a.to, me); begin(s, me, 'gift', p); move(s, purse(me), purse(p) || '#gift', 'cash', 6); relAdd(s, p, me, 3, 9); remember(s, p, me, 'gift'); note(s, 'gift', [me, p], { who: p, by: me }); return {}; },
  reconcile(s, me, a) { const p = person(s, a.to, me); begin(s, me, 'reconcile', p); const ok = roll(s, 100, 'peace', me, p, s.t) < chance(score(s, me, 'reconcile', p)); if (ok) { setTie(s, me, p, ''); relAdd(s, p, me, 14, 10); loadAdd(s, me, -60); remember(s, p, me, 'peace'); } else loadAdd(s, me, 20); note(s, ok ? 'peace' : 'nopeace', [me, p], { who: p, by: me }); return { ok: +ok }; },
  favor(s, me, a) {
    const p = person(s, a.to, me), w = a.want; need(typeof w === 'string' && w in BD.wants, 'BAD_ARGS'); const e = allowed(s, me, 'favor', p); need(!e, e); const h = hook(s, me, p), v = s.people[p].home;
    if (w === 'sign') { need(['NONE', 'BROKEN'].includes(s.pact.st) && !s.signs.includes(p) && grown(s, p), 'STALE'); if (!s.signs.includes(me)) s.signs = [...s.signs, me]; s.signs = [...s.signs, p]; note(s, 'signed', [me], { who: p, n: s.signs.length }); if (s.signs.length === 4) petition(s, me, 'pact', 'A'); }
    else if (w === 'work') { const l = active(s, v); need(l.length, 'NO_WORK'); s.projects[l[0]].done += 12; finish(s, l[0]); } else { need(purse(me), 'BAD_ARGS'); move(s, purse(p) || '#gift', purse(me), 'cash', 10); }
    if (h && h[0] === 1) delete s.hooks[me + '>' + p]; else if (h) { h[2] = s.t; relAdd(s, p, me, -4, -4); } else relAdd(s, p, me, -6, 0); s.cool[`favor:${me}:${p}`] = s.t; note(s, 'favor', [me, p], { who: p, by: me, want: w }); return {};
  },
  propose(s, me, a) { const p = person(s, a.to, me); begin(s, me, 'propose', p); const ok = roll(s, 100, 'wed', me, p, s.t) < chance(score(s, me, 'propose', p)); if (ok) wed(s, me, p); else { loadAdd(s, me, 80); relAdd(s, p, me, 0, -5); note(s, 'nowed', [me, p], { who: p, by: me }); } return { ok: +ok }; },
  hearth(s, me, a) { const p = person(s, a.to, me); begin(s, me, 'hearth', p); loadAdd(s, me, ['lover', 'spouse'].includes(tie(s, me, p)) ? -95 : -80); loadAdd(s, p, -60); relAdd(s, p, me, 3, 6); relAdd(s, me, p, 2, 5); note(s, 'hearth', [me, p], { who: p, by: me }); return {}; },
  teach(s, me, a) { const p = person(s, a.to, me), k = a.skill; need(typeof k === 'string' && k in SKILL, 'BAD_ARGS'); need(skill(s, me, k) > skill(s, p, k), 'NOTHING_TO_TEACH'); begin(s, me, 'teach', p); const q = s.people[p], t = s.people[me].temper; q.skill[SKILL[k]] = Math.min(100, q.skill[SKILL[k]] + 3); let m = 0; for (let i = 1; i < 8; i++) if (Math.abs(t[i]) > Math.abs(t[m])) m = i; q.temper[m] = clamp(q.temper[m] + (t[m] > 0 ? 3 : -3), -100, 100); relAdd(s, p, me, 3, 5); note(s, 'taught', [me, p], { who: p, by: me, skill: k }); return {}; },
  praise(s, me, a) { const p = person(s, a.to, me); begin(s, me, 'praise', p); relAdd(s, p, me, 6, 4); loadAdd(s, p, -40); note(s, 'praised', '*', { who: p, by: me }); return {}; },
  scold(s, me, a) { const p = person(s, a.to, me); begin(s, me, 'scold', p); relAdd(s, p, me, -8, -8); loadAdd(s, p, 50); s.cool['watch:' + p] = s.t; note(s, 'scolded', '*', { who: p, by: me }); return {}; },
  appoint(s, me, a) { const p = person(s, a.to, me), o = a.office; need(typeof o === 'string' && o in BD.officeOf && holder(s, BD.officeOf[o]) === me, 'NO_AUTHORITY'); need(s.offices[o] !== p, 'GOAL_MET'); begin(s, me, 'appoint', p); const q = s.offices[o]; s.offices[o] = p; relAdd(s, q, me, -16, -10); loadAdd(s, q, 60); relAdd(s, p, me, 12, 6); loadAdd(s, p, 30); note(s, 'office', '*', { who: p, by: q, office: o }); return {}; },
  blackmail(s, me, a) { const p = person(s, a.to, me); begin(s, me, 'blackmail', p); const ok = roll(s, 100, 'black', me, p, s.t) < chance(score(s, me, 'blackmail', p)); relAdd(s, p, me, -26, -14); remember(s, p, me, 'blackmail'); if (ok) { s.hooks[me + '>' + p] = [2, 'secret', -9]; loadAdd(s, p, 80); } else { setTie(s, me, p, 'rival'); for (const q of keys(s.people)) if (q !== me && q !== p && rel(s, q, p)[1] >= 45) relAdd(s, q, me, -6, -2); } note(s, ok ? 'black' : 'noblack', [me, p], { who: p, by: me }); return { ok: +ok }; },
  expose(s, me, a) { const p = person(s, a.to, me); begin(s, me, 'expose', p); const f = secrets(s, me, p)[0], old = [...s.facts[f]]; spread(s, f); for (const q of keys(s.people)) if (!old.includes(q) && q !== p && !kin(s, p, q)) relAdd(s, q, p, -14, -4); relAdd(s, p, me, -40, -24); loadAdd(s, p, 150); delete s.hooks[me + '>' + p]; if (!kin(s, me, p)) setTie(s, me, p, 'rival'); note(s, 'exposed', '*', { who: p, by: me, fact: f }); shaky(s, p); return { fact: f }; },
  feast(s, me, a) {
    const c = purse(me); let g = a.guests; need(c && Array.isArray(g) && g.length >= 1 && g.length <= 4 && new Set(g.map(String)).size === g.length && g.every(q => typeof q === 'string' && q in s.people && q !== me), 'BAD_ARGS'); need(cool(s, 'feast:' + me) >= 6, 'TOO_SOON'); need(s.acc[c].grain >= 8 && s.acc[c].cash >= 4, 'LACK');
    move(s, c, '#feast', 'grain', 8); move(s, c, '#feast', 'cash', 4); s.cool['feast:' + me] = s.t; const z = temper(s, me, 'social'); loadAdd(s, me, z <= -40 ? 40 : z >= 40 ? -110 : -60); g = [...g].sort(); for (const q of g) { relAdd(s, q, me, 5, 9); relAdd(s, me, q, 2, 6); loadAdd(s, q, -40); }
    const n = roll(s, 4, 'feast', me, s.t), r = { kind: n, a: '', b: '', fact: '' }; if (n === 1 && g.length > 1) { const i = roll(s, g.length - 1, 'who', me, s.t); r.a = g[i]; r.b = g[i + 1]; relAdd(s, g[i], g[i + 1], -8, -6); relAdd(s, g[i + 1], g[i], -8, -6); }
    else if (n === 2) { let q = g[0]; for (const x of g) if (temper(s, x, 'think') < temper(s, q, 'think')) q = x; const f = keys(s.facts).filter(f => f in BD.about && knows(s, q, f) && !knows(s, me, f)); if (f.length) { tell(s, f[0], me); r.a = q; r.fact = f[0]; } } else if (n === 3) for (const q of g) relAdd(s, q, me, 4, 4);
    note(s, 'feast', [me], { n: g.length, ...r }); return r;
  },
  cope(s, me, a) {
    const h = a.habit; need(typeof h === 'string' && s.people[me].hab.includes(h), 'BAD_ARGS'); const Hb = BD.habits[h], c = purse(me); if (Hb.cash) { need(c && s.acc[c].cash >= Hb.cash, 'LACK'); move(s, c, '#drink', 'cash', Hb.cash); }
    if (Hb.bet) { need(c && s.acc[c].cash >= Hb.bet, 'LACK'); if (roll(s, 100, 'bet', me, s.t, s.n) < 45) move(s, '#bet', c, 'cash', Hb.bet); else move(s, c, '#bet', 'cash', Hb.bet); s.n += 1; } if (Hb.grain && c) move(s, '#fish', c, 'grain', Hb.grain); if (Hb.trust || Hb.close) for (const q of keys(s.people)) relAdd(s, q, me, Hb.trust || 0, Hb.close || 0);
    if (Hb.hurt) { const l = keys(s.people).filter(q => q !== me && s.people[q].home === s.people[me].home), q = l[roll(s, l.length, 'snap', me, s.t, s.slots)]; relAdd(s, q, me, Hb.hurt, -4); loadAdd(s, q, 40); note(s, 'snapped', [me, q], { who: q, by: me }); } loadAdd(s, me, Hb.load); note(s, 'cope', [me], { habit: h }); return {};
  },
  quit(s, me, a) { const h = a.habit; need(typeof h === 'string' && s.people[me].hab.includes(h), 'BAD_ARGS'); s.people[me].hab = s.people[me].hab.filter(x => x !== h); loadAdd(s, me, BD.habits[h].good ? 60 : 110); note(s, 'quit', [me], { habit: h }); return {}; }
});
function settle(s, i) {
  const z = s.schemes[i]; delete s.schemes[i]; const me = z.who, p = z.to, k = z.k, ok = roll(s, 100, 'plot', i, s.t) < chance(score(s, me, k, p)); let got = ''; if (!['', 'TOO_SOON', 'TOO_FAR'].includes(allowed(s, me, k, p))) { note(s, 'plot-void', [me], { who: p, act: k }); return; }
  if (['sway', 'befriend', 'court'].includes(k)) { if (ok) { relAdd(s, p, me, 16, 14); relAdd(s, me, p, 6, 10); if (k === 'befriend') { setTie(s, me, p, 'friend'); remember(s, p, me, 'friend'); loadAdd(s, me, -60); loadAdd(s, p, -60); } else if (k === 'court') { setTie(s, me, p, 'lover'); remember(s, p, me, 'lover'); loadAdd(s, me, -100); loadAdd(s, p, -100); } else remember(s, p, me, 'swayed'); } else { relAdd(s, p, me, -3, -3); loadAdd(s, me, 25); } }
  else if (k === 'probe' && ok) { const l = [...keys(s.facts).filter(f => BD.about[f] === p && !knows(s, me, f) && s.facts[f].length), ...keys(s.facts).filter(f => knows(s, p, f) && !knows(s, me, f))]; got = l.length ? l[0] : 'none'; if (l.length) tell(s, got, me); }
  else if (k === 'rumor' && ok) { for (const q of keys(s.people)) if (q !== me && q !== p && !kin(s, p, q)) relAdd(s, q, p, -9, -2); loadAdd(s, p, 60); }
  else if (k === 'oust' && ok) { for (const o of keys(s.offices)) if (s.offices[o] === p) { replace(s, o, me); break; } relAdd(s, p, me, -30, -20); setTie(s, me, p, 'rival'); }
  if (!ok && ['probe', 'rumor', 'oust'].includes(k)) loadAdd(s, me, 30); note(s, ok ? 'plot-ok' : 'plot-fail', [me], { who: p, act: k, fact: got !== 'none' ? got : '', none: +(got === 'none') });
}
function plots(s) {
  for (const i of keys(s.schemes)) { const z = s.schemes[i], me = z.who, p = z.to, k = z.k; z.done += speed(s, me, k); loadAdd(s, me, BD.acts[k].secret ? 12 : 5); if (BD.acts[k].secret && roll(s, 100, 'spot', i, s.t) < spotted(s, me, p)) { delete s.schemes[i]; relAdd(s, p, me, -16, -10); loadAdd(s, me, 50); if (rel(s, p, me)[1] < 25 && !kin(s, me, p)) setTie(s, me, p, 'rival'); if (p === s.ctrl && k === 'rumor') spawn(s, 'EV36', p, s.people[p].home, me); note(s, 'plot-caught', [me, p], { who: p, by: me, act: k }); continue; } if (z.done >= 100) settle(s, i); }
}
const burden = (s, p) => (p in s.mourn ? s.mourn[p].n : 0) + (keys(BD.about).some(f => BD.about[f] === p && (s.facts[f] || []).length && s.facts[f].length < 4) ? 7 : 0) + ([s.offices.chiefA, s.offices.chiefB].includes(p) ? 12 : vals(s.offices).includes(p) ? 4 : 0) + (p === 'lu-yuan' && s.debt > 0 ? 8 : 0);
function minds(s) {
  const P = keys(s.people), c = s.ctrl, cp = c in s.people;
  for (const p of P) {
    const q = s.people[p]; let d = 0; for (const h of q.hab) d += BD.habits[h].good ? -5 : BD.habits[h].daily; d += burden(s, p) - 2 * Math.min(3, P.filter(x => x !== p && ['friend', 'lover'].includes(tie(s, p, x))).length) - (['', 'gone'].includes(spouse(s, p)) ? 0 : 8); d += 6 * Math.min(3, P.filter(x => x !== p && tie(s, p, x) === 'rival').length); if (d) loadAdd(s, p, d);
    const b = bears(s, p); if (b < q.brk && q.load < [250, 550, 750][q.brk - 1]) q.brk -= 1;
    if (b > q.brk && p !== c && grown(s, p)) { q.brk = b; const bad = temper(s, p, 'think') + temper(s, p, 'faith') < 30, l = keys(BD.habits).filter(h => !!BD.habits[h].good !== bad && !q.hab.includes(h)); if (l.length) { const h = l[roll(s, l.length, 'habit', p, s.t)]; addHabit(s, p, h); note(s, 'npc-break', bad ? '*' : P.filter(x => x !== p && rel(s, p, x)[1] >= 45), { who: p, habit: h }); } loadAdd(s, p, -140); }
  }
  const busy = new Set(vals(s.schemes).map(z => z.who)), ask = (e, p) => { if (e !== 'EV34') s.cool.ask = s.t; s.asked = [...s.asked, `${e}:${p}`]; spawn(s, e, c, s.people[c].home, p); };
  for (const p of P) {
    if (p === c || !grown(s, p) || busy.has(p) || s.t < 3) continue; const n = roll(s, 100, 'mind', p, s.t); if (n >= 16) continue;
    if (temper(s, p, 'gain') >= 40 && temper(s, p, 'faith') <= -20) {
      if (cp && secrets(s, p, c).length && !hook(s, p, c) && !s.asked.includes('EV34:' + p)) { s.hooks[p + '>' + c] = [1, 'secret', s.t]; ask('EV34', p); } else { const l = P.filter(q => q !== p && grown(s, q) && s.people[q].home === s.people[p].home && !secrets(s, p, q).length); if (l.length) attempt(s, p, 'plot', { to: l[roll(s, l.length, 'target', p, s.t)], k: 'probe' }); }
    } else if (temper(s, p, 'care') >= 40 && P.some(q => q !== p && s.people[q].load >= 500)) { let q = null; for (const x of P) if (x !== p && (q === null || s.people[x].load > s.people[q].load)) q = x; loadAdd(s, q, -70); relAdd(s, q, p, 4, 6); note(s, 'visited', [q], { who: q, by: p }); }
    else if (cool(s, 'ask') < 5) { /* 剛有人找過 */ }
    else if (cp && grown(s, c) && !kin(s, p, c) && rel(s, p, c)[0] >= 45 && tie(s, p, c) === '' && !s.asked.includes('EV33:' + p)) ask('EV33', p);
    else if (cp && grown(s, c) && !kin(s, p, c) && rel(s, p, c)[0] >= 70 && ['', 'friend'].includes(tie(s, p, c)) && !spouse(s, p) && !spouse(s, c) && L.likes(s, p).includes(L.sex(s, c)) && !s.asked.includes('EV35:' + p)) ask('EV35', p);
    else if (cp && tie(s, p, c) === 'rival') attempt(s, p, 'plot', { to: c, k: 'rumor' });
    else if (temper(s, p, 'social') >= 20) { const l = P.filter(q => q !== p && q !== c && grown(s, q) && tie(s, p, q) === '' && !kin(s, p, q)).sort((a, b) => rel(s, b, p)[0] - rel(s, a, p)[0] || (a < b ? -1 : 1)); if (l.length) attempt(s, p, 'plot', { to: l[0], k: 'befriend' }); }
  }
}

// ---------- 事件 ----------
const spawn = (s, e, who, v, by = '') => { if (who in s.people) s.ev[`${e}:${s.t}:${v}` + (by ? ':' + by : '')] = { e, who, v, t: s.t, exp: s.t + 2, by }; };
const affordable = (s, o, x) => { const n = o.need, c = n && (n[0] === '@purse' ? purse(x.who) : n[0]); if (o.know && !secrets(s, x.who, x.by).length) return false; return !n || (!!c && s.acc[c][n[1]] >= n[2]); };
function option(s, me, a) { const i = a.id; need(i in s.ev && s.ev[i].who === me, 'STALE'); for (const o of EV.events[s.ev[i].e].opts) if (o.k === a.k) return [i, o]; throw new Rejected('BAD_ARGS'); }
function effect(s, me, v, raw, by = '') {
  const k = raw[0], f = raw.map(z => z === '@me' ? me : z === '@v' ? v : z === '@by' ? by : z === '@purse' ? purse(me) : z), P = keys(s.people);
  if (k === 'move') move(s, f[1], f[2], f[3], f[4]); else if (k === 'trade') { const q = move(s, f[1], f[2], 'grain', f[3]); move(s, f[2], f[1], 'cash', D(f[4] * q, f[3])); }
  else if (k === 'rel') relAdd(s, f[1], f[2], f[3], f[4]); else if (k === 'relall') P.forEach(p => relAdd(s, p, f[1], f[2], 0)); else if (k === 'load') loadAdd(s, f[1], f[2]); else if (k === 'loadall') P.forEach(p => loadAdd(s, p, f[1]));
  else if (k === 'mem') remember(s, f[1], f[2], f[3]); else if (k === 'fact') tell(s, f[1], f[2]); else if (k === 'flag') s.flags[f[1]] = f[2]; else if (k === 'vadd') s.vill[f[1]][f[2]] = clamp(s.vill[f[1]][f[2]] + f[3], 0, f[2] === 'health' ? 100 : 999);
  else if (k === 'warn') for (const z of f[1]) s.flags['warned_' + (z === 'V' ? v : z)] = 1; else if (k === 'debt') s.debt = Math.max(0, s.debt + f[1]); else if (k === 'skill') { if (f[1] in s.people) { const z = s.people[f[1]].skill; z[f[2]] = Math.min(100, z[f[2]] + f[3]); } } else if (k === 'petition') petition(s, me, f[1], 'A');
  else if (k === 'habit') addHabit(s, f[1], f[2]); else if (k === 'tie') setTie(s, f[1], f[2], f[3]); else if (k === 'hook') s.hooks[f[1] + '>' + f[2]] = [f[3], f[4], s.t - 9]; else if (k === 'own') { for (const z of secrets(s, by, me)) spread(s, z); delete s.hooks[by + '>' + me]; }
  else if (k === 'shelter') { if ('n' in s.evac) s.evac.beds += f[1] === 'A' ? (rel(s, 'ye-lan', 'bob')[1] >= 40 ? 35 : 15) : f[1] === 'T' ? 30 : 0; }
  else if (k === 'work') {
    for (const i of active(s, f[1])) if (s.projects[i].kind === f[2]) { s.projects[i].done += f[3]; finish(s, i); return; }
    if (!active(s, f[1]).length && s.acc[f[1]].mat >= W.projects[f[2]].mat && !(f[2] === 'canal' && s.vill[f[1]].canal >= 2)) { const i = OPS.project(s, holder(s, f[1]), { v: f[1], kind: f[2] }).id; s.projects[i].done += f[3]; finish(s, i); }
  } else throw new Rejected('BAD_ARGS');
}
function pick(s, i) { const x = s.ev[i]; let best = null; for (const o of EV.events[x.e].opts) if (affordable(s, o, x)) { const z = o.base * 10 + D(sum(keys(o.w).map(a => o.w[a] * temper(s, x.who, a))), 4); if (best === null || z > best[0]) best = [z, o.k]; } return best[1]; }
function events(s) {
  const t = s.t, F = s.floodAt, me = s.ctrl, A = holder(s, 'A'), B = holder(s, 'B');
  if (t === 1) spawn(s, 'EV02', 'shen-he', 'A'); if (t === 3) spawn(s, 'EV07', 'lu-yuan', 'A'); if (t === 4) spawn(s, 'EV04', 'shen-he', 'A'); if ([6, 14, 22, 30].includes(t) && s.debt > 0) spawn(s, 'EV06', 'lu-yuan', 'A');
  if (t === 7 && !flag(s, 'promise_clear')) spawn(s, 'EV08', 'lu-yuan', 'A'); if (t === F - 4) { spawn(s, 'EV03', A, 'A'); spawn(s, 'EV03', B, 'B'); } if (t === 14) spawn(s, 'EV18', 'shen-he', 'A');
  if (t === F + 2 && flag(s, 'hit_B')) spawn(s, 'EV10', B, 'B'); if (t === F + 4 && flag(s, 'aid2')) move(s, '#aid', 'B', 'grain', 25); if (t === F + 4) spawn(s, 'EV22', B, 'B'); if (t === 27) spawn(s, 'EV20', A, 'A');
  const o = outlook(s, 'B', B, 1); if (o && o.last < 3 && s.road === 0 && t - flag(s, 'ev01_t') >= 6 && t > 1) { s.flags.ev01_t = t; spawn(s, 'EV01', A, 'A'); }
  if (flag(s, 'breach_now') && roll(s, 100, 'witness', t) < 50 && t - flag(s, 'ev15_t') >= 4) { s.flags.ev15_t = t; tell(s, 'breach', B); spawn(s, 'EV15', A, 'A'); }
  if (s.pact.st === 'ON' && flag(s, 'private') > 0 && !flag(s, 'canal_clear') && !flag(s, 'ev16') && roll(s, 100, 'canal', t) < 30) { s.flags.ev16 = 1; spawn(s, 'EV16', 'shen-he', 'A'); }
  if (me in s.people && s.people[me].load >= 900 && !vals(s.ev).some(x => x.e === 'EV24')) spawn(s, 'EV24', me, s.people[me].home);
  if (me in s.people) { const b = bears(s, me), q = s.people[me]; if (b > q.brk) { q.brk = b; if (b < 3) spawn(s, b === 1 ? 'EV31' : 'EV32', me, q.home); } }
  for (const i of keys(s.ev)) { const x = s.ev[i]; if (x.who !== me || t >= x.exp) OPS.choose(s, x.who, { id: i, k: pick(s, i) }); }
}

// ---------- 非玩家 ----------
const attempt = (s, who, op, a) => { if (!(who in s.people)) return false; try { OPS[op](s, who, a); return true; } catch (e) { if (!(e instanceof Rejected)) throw e; return false; } };
function npcChief(s, v) {
  const me = holder(s, v), x = s.vill[v], ac = s.acc[v], o = outlook(s, v, me, 1), t = s.t;
  if (s.pact.st === 'ON' && v === 'A' && temper(s, me, 'faith') >= 0) s.gateA = Math.max(0, D(s.flow * s.pact.share, 100) - privateKnown(s, me)); else if (s.pact.st !== 'ON' && v === 'A') s.gateA = 999;
  x.focus = active(s, v).length && (!o || o.last >= 4) ? 'build' : 'farm';
  for (const i of keys(s.petitions)) { const Q = s.petitions[i]; if (Q.v === v && Q.st === 'OPEN' && t > Q.t) { if (Q.kind === 'pact') return attempt(s, me, 'answer', { id: i, yes: 1 }); if (active(s, v).length && Q.kind !== 'private') continue; if (attempt(s, me, 'answer', { id: i, yes: Q.kind !== 'private' || rel(s, me, Q.by)[1] >= 35 ? 1 : 0 })) return true; } }
  if (s.pact.st === 'OFFER' && s.pact.to === me && t > s.pact.t) { const m = v === 'A' ? s.pact.share : 100 - s.pact.share, score = m + D(temper(s, me, 'care'), 4) + D(rel(s, me, s.pact.by)[1], 3) + (v === 'A' && s.pact.help ? 12 : 0) + (v === 'B' ? 15 : 0); return attempt(s, me, 'pact_answer', { yes: +(score >= 80) }); }
  if (v === 'B' && ['NONE', 'BROKEN'].includes(s.pact.st) && o && o.last < 5 && t >= 5 && t % 4 === 1 && season(t) === 0) return attempt(s, me, 'pact_offer', { share: 50, help: 0 });
  if (s.alarm && v === 'B' && !('n' in s.evac) && (knows(s, me, 'old-record') || flag(s, 'warned_B') || roll(s, 100, 'guts', t) < 35)) return attempt(s, me, 'evac', {});
  if (o && o.last < 4) {
    for (const i of keys(s.contracts)) { const c = s.contracts[i]; if (c.buyer === v && c.st === 'OFFER' && c.price * 10 <= c.q * 7 && ac.cash >= c.price) return attempt(s, me, 'accept', { id: i }); }
    if (ac.cash >= 30 && !s.road && o.last < 3 && !vals(s.orders).some(z => z.acct === v && z.item === 'grain')) return attempt(s, me, 'buy', { v, item: 'grain', q: D(ac.cash - 6, market(t) + 2) * 10 });
  }
  if (!active(s, v).length) {
    let k = ''; if (s.road && ac.mat >= 8 && v === 'A') k = 'road'; else if (knows(s, me, 'old-record') && t < s.floodAt && t >= 8 && x.levee < 100) k = 'levee'; else if (x.neck === 'water' && x.canal < 2 && t >= 4 && season(t) === 0) k = 'canal'; else if (flag(s, 'hit_' + v) && x.beds < pop(x)) k = 'house'; else if (t > 24 && !x.clinic) k = 'clinic';
    if (k && ac.mat >= W.projects[k].mat && attempt(s, me, 'project', { v, kind: k })) return true;
  }
  if (ac.med < 2 && ac.cash >= 16) return attempt(s, me, 'buy', { v, item: 'med', q: 2 }); if (ac.mat < 20 && ac.cash >= 40) return attempt(s, me, 'buy', { v, item: 'mat', q: 12 }); if (x.leveec < 60 && ac.mat >= 10) return attempt(s, me, 'mend', { v, what: 'levee' }); return false;
}
function npcs(s) {
  const t = s.t, me = s.ctrl; for (const v of ['A', 'B']) if (holder(s, v) !== me) npcChief(s, v);
  if (me !== 'lu-yuan') {
    const a = s.acc.lu, o = outlook(s, 'B', 'lu-yuan', 1); if (t % 2 === 0 && !s.road) move(s, '#craft', 'lu', 'cash', 4); const live = vals(s.contracts).filter(c => c.seller === 'lu' && ['OFFER', 'ACCEPT', 'MOVE'].includes(c.st));
    if (o && o.last < 5 && a.grain >= 30 && !live.length && t !== 2) attempt(s, 'lu-yuan', 'offer', { buyer: 'B', q: 30, price: 18 }); else if (a.grain < 30 && a.cash >= 20 && season(t) === 0 && !vals(s.orders).some(z => z.acct === 'lu')) attempt(s, 'lu-yuan', 'imp', { q: 40 });
    if (a.cash >= 30 && s.debt > 0) attempt(s, 'lu-yuan', 'repay', { q: 10 }); for (const i of keys(s.contracts)) { const c = s.contracts[i]; if (c.buyer === 'lu' && c.st === 'OFFER' && c.price * 10 <= c.q * 4 && a.cash >= c.price + 10) attempt(s, 'lu-yuan', 'accept', { id: i }); }
  }
  if (me !== 'shen-he') { if (t === 3 && !vals(s.petitions).some(p => p.kind === 'canal')) attempt(s, 'shen-he', 'petition', { kind: 'canal' }); if (t % 3 === 0) s.flags.tend = 1; if (s.acc.shen.grain >= 40) attempt(s, 'shen-he', 'sell_home', { q: 20 }); }
  if (t === 3) tell(s, 'med-low', 'bob'); if (t === 14 && rel(s, 'bob', 'xu-zhiwei')[1] >= 45) tell(s, 'old-record', 'bob');
}

// ---------- 世界 ----------
function arrivals(s) {
  const t = s.t; for (const i of keys(s.orders)) { const z = s.orders[i]; if (t >= z.due && !s.road) { move(s, 'transit', z.acct, z.item, z.q); note(s, 'arrive', [owner(s, z.acct)], { item: z.item, q: z.q }); delete s.orders[i]; } }
  for (const i of keys(s.contracts)) {
    const c = s.contracts[i], a = owner(s, c.seller), b = owner(s, c.buyer);
    if (c.st === 'MOVE' && t >= c.due) { if (s.road && [c.seller, c.buyer, c.seller === 'lu' ? 'A' : ''].includes('A')) continue; move(s, 'transit', c.buyer, 'grain', c.q); move(s, 'transit', c.seller, 'cash', c.price); c.st = 'DONE'; bump(s, 'deals'); relAdd(s, b, a, 6, 4); note(s, 'deliver', [a, b], { id: i, q: c.q }); }
    else if (c.st === 'OFFER' && t >= c.exp) { c.st = 'EXPIRED'; note(s, 'expired', [a], { id: i }); } else if (c.st === 'ACCEPT' && t >= c.exp + 2) { move(s, 'transit', c.buyer, 'cash', c.price); c.st = 'EXPIRED'; relAdd(s, b, a, -12, -4); note(s, 'expired', [a, b], { id: i }); }
  }
  for (const i of keys(s.drafts)) if (t >= s.drafts[i].exp) delete s.drafts[i]; if (s.pact.st === 'OFFER' && t >= s.pact.t + 3) { s.pact.st = 'NONE'; note(s, 'pact-old', [s.pact.by, s.pact.to], {}); }
}
function die(s, v, n) { const x = s.vill[v], e = Math.min(n, Math.max(0, x.elders - 3)); x.elders -= e; const a = Math.min(n - e, Math.max(0, x.adults - 12)); x.adults -= a; x.dead += e + a; bump(s, 'deaths', e + a); }
function flood(s) {
  const t = s.t, ev = 'n' in s.evac; s.water = Math.max(0, s.water - 1); s.alarm = +(t === s.floodAt - 1); if (s.alarm) note(s, 'alarm', '*', {}); if (ev && (t >= s.evac.t + 5 || t > s.floodAt + 2)) { s.evac = {}; note(s, 'home', '*', {}); } if (t !== s.floodAt) return;
  s.water = 2; let worst = 0; const out = 'n' in s.evac;
  for (const v of ['A', 'B']) {
    const x = s.vill[v], dmg = Math.max(0, D(x.height * (s.era.sky || [100, 100])[1], 100) - D(x.levee * x.leveec, 100)); worst = Math.max(worst, dmg); if (v === 'B' && (out || dmg < 25)) s.flags.evac_ok = 1; if (!dmg) { note(s, 'held', '*', { v }); continue; }
    s.flags['hit_' + v] = dmg; x.wet = 1 + D(dmg, 30); x.canalc = Math.max(10, x.canalc - D(dmg, 2)); x.leveec = Math.max(20, x.leveec - 30); x.beds = Math.max(20, x.beds - D(dmg, v === 'B' ? 1 : 3)); const lost = move(s, v, '#lost', 'grain', D(s.acc[v].grain * dmg, 300)); x.health = Math.max(10, x.health - D(dmg, out ? 6 : 3)); let dead = 0;
    if (v === 'A' && dmg >= 20) s.flags.lost_A = 1; if (v === 'B' && !out && dmg >= 25) { dead = 2 + D(dmg, 12); die(s, v, dead); } note(s, 'flood', '*', { v, dmg, grain: lost, dead });
  }
  s.road = worst ? 1 : 0; s.flags.road_t = t + 3 + D(worst, 8); if (out) { const o = Math.max(0, s.evac.n - s.evac.beds); s.vill.B.health = Math.max(10, s.vill.B.health - D(o, 6)); }
}
function fields(s) {
  const f = s.flow, P = s.pact, V = s.vill, priv = s.t < 12 ? Math.max(0, flag(s, 'private')) : 0, per = {}, want = {};
  for (const v of ['A', 'B']) { const x = V[v]; per[v] = 4 - (x.canalc >= 50 ? x.canal : Math.max(0, x.canal - 1)); want[v] = x.wet ? 0 : x.plots * per[v]; }
  const a = Math.min(want.A, s.gateA, f), b = Math.min(want.B, Math.max(0, f - a - priv)); V.A.take = a; V.B.take = b; s.flags.breach_now = 0;
  if (P.st === 'ON') { if (a + priv <= D(f * P.share, 100) + 1 || b >= want.B) bump(s, 'pact_kept'); else { s.flags.breach_now = 1; bump(s, 'breach'); relAdd(s, holder(s, 'B'), holder(s, 'A'), -5, 0); if (flag(s, 'breach') >= 5 && rel(s, holder(s, 'B'), holder(s, 'A'))[1] < 25) { P.st = 'BROKEN'; note(s, 'pact-broken', '*', {}); } } }
  for (const v of ['A', 'B']) {
    const x = V[v]; let labor = D(x.adults * (50 + D(x.health, 2)), 100); if (v === 'B' && 'n' in s.evac) labor = D(labor * 40, 100); if (v === 'B' && P.st === 'ON' && P.help && active(s, 'A').length && !s.road) labor -= 6;
    labor -= Math.min(labor, vals(s.policies).filter(p => p.v === v && p.lv).length); const care = Math.min(labor, D(x.kids, 5) + (x.focus === 'care' ? 6 : 0)); labor -= care;
    const can = want[v] ? Math.min(x.plots * 100, D(x.take * 100, per[v])) : 0, jobs = active(s, v), first = x.focus === 'build' && jobs.length ? Math.min(D(labor, 2), 24) : 0, crew = Math.min(labor - first, D(can * 3 + 99, 100)), real = Math.min(can, D(crew * 100, 3)); let left = labor - crew + (v === 'A' && jobs.length ? D(skill(s, s.offices.engineer, 'build'), 25) : 0);
    x.green = D(real, x.plots); x.neck = x.wet ? 'flood' : real < can ? 'labor' : can < x.plots * 100 ? 'water' : 'land'; let got = D(real * W.yield, 100), home = 0;
    if (v === 'A') { const sh = D(D(got, 10) * 6, 10); home = sh + (flag(s, 'tend') && got ? 3 : 0) + (flag(s, 'helper') && got ? 1 : 0) + (can < x.plots * 100 ? 2 * priv : 0); got -= sh; move(s, '#harvest', 'shen', 'grain', home); s.flags.tend = 0; } got -= L.earn(s, v, D(real * W.yield, 100));
    move(s, '#harvest', v, 'grain', got); x.hist = [...x.hist, got].slice(-6); if (v === 'A' && P.st === 'ON' && P.help && jobs.length && !s.road) left += 6;
    for (const i of jobs) { s.projects[i].done += left; left = 0; finish(s, i); } move(s, '#craft', v, 'cash', D(left, 6)); x.canalc = Math.max(0, x.canalc - 2); x.leveec = Math.max(0, x.leveec - 1); x.wet = Math.max(0, x.wet - 1);
  }
}
function eat(s) {
  for (const v of ['A', 'B']) {
    const x = s.vill[v], n = pop(x) - (v === 'A' ? L.shenN(s) : 0) - L.house(s, v), ate = move(s, v, '#eat', 'grain', n), short = n - ate; x.short = short; x.hungry = short * 10 > n ? x.hungry + 1 : 0; let d = short ? -D(short * 14, n) : 2 + (x.clinic ? 3 : 0) + (x.focus === 'care' ? 1 : 0);
    if (x.health < 75 && s.acc[v].med) { move(s, v, '#use', 'med', 1); d += 4; } x.health = clamp(x.health + d, 5, 95); const over = s.acc[v].grain - W.spoil.cycles * n; if (over > 0) move(s, v, '#rot', 'grain', D(over * W.spoil.permille, 1000));
    if (short) { bump(s, 'short_' + v, short); note(s, 'short', '*', { v, q: short }); } if (x.health < 35 && short) { const k = 1 + D(35 - x.health, 15); die(s, v, k); note(s, 'died', '*', { v, n: k }); }
    if (x.hungry >= 3 && x.adults > 20) { x.adults -= 2; x.left += 2; note(s, 'leave', '*', { v, n: 2 }); } if (s.t % 9 === 8 && x.health >= 60) { x.kids += 1; x.born += 1; note(s, 'born', '*', { v }); }
    for (const p of keys(s.people)) if (s.people[p].home === v) loadAdd(s, p, (short ? (short * 5 > n ? 20 : 5) : -6) + weather(s, p));
  }
  L.eatMe(s); const sn = L.shenN(s); if (move(s, 'shen', '#eat', 'grain', sn) < sn) { bump(s, 'hungry_shen'); loadAdd(s, 'shen-he', 60); note(s, 'hungry', ['shen-he'], {}); }
}
function weather(s, p) { const z = season(s.t); return z === 1 ? 0 : has(s, p, z ? 'T08' : 'T07') ? -3 : has(s, p, z ? 'T07' : 'T08') || (z === 0 && has(s, p, 'T16')) ? 3 : 0; }
function step(s) {
  need(s.t < END, 'ENDED'); need(!L.waiting(s, s.ctrl), 'IN_LABOR'); for (const i of keys(s.labor)) L.auto(s, i); arrivals(s); npcs(s); plots(s); minds(s); runPolicies(s); flood(s); if (s.road && s.t >= flag(s, 'road_t')) { s.road = 0; note(s, 'road-open', '*', {}); }
  fields(s); eat(s); L.carry(s); L.tries(s); L.infants(s); L.childbed(s); L.farewells(s); s.t += 1; s.slots = L.slots(s); if (s.t < END) s.flow = flowAt(s, s.t); L.begin(s); L.tally(s); events(s); return { t: s.t };
}
function check(s) {
  need(canonical(totals(s)) === canonical(s.init), 'LEDGER'); for (const a of vals(s.acc)) need(ITEMS.every(i => isInt(a[i]) && a[i] >= 0), 'NEGATIVE'); for (const x of vals(s.vill)) need(pop(x) === x.pop0 + x.born - x.dead - x.left, 'PEOPLE');
  const m = { grain: 0, cash: 0, mat: 0, med: 0 }; for (const z of vals(s.orders)) m[z.item] += z.q; for (const c of vals(s.contracts)) { if (c.st === 'ACCEPT' || c.st === 'MOVE') m.cash += c.price; if (c.st === 'MOVE') m.grain += c.q; } need(canonical(m) === canonical(s.acc.transit), 'TRANSIT');
}
function testGoal(s, g) { let x = s; for (const k of g.test[0].split('.')) x = Array.isArray(x) ? x[+k] : x[k] ?? (k.includes('>') ? [10, 35] : 0); return g.test[1] === '>=' ? x >= g.test[2] : x <= g.test[2]; }
const goals = (s, who) => (s.who[who === 'mate' ? 'me' : who] || {}).wish ? s.who[who === 'mate' ? 'me' : who].wish.map(g => ({ id: g, ok: +testGoal(s, L.T().wish[g]) })) : (EV.goals[who] || EV.goals.observer).map(g => ({ id: g.id, ok: +testGoal(s, g) }));

// ---------- 只給看得到的 ----------
function view(s, who) {
  const obs = !(who in s.people), home = obs ? '' : s.people[who].home, out = { t: s.t, season: season(s.t), flow: s.flow, road: s.road, water: s.water, alarm: s.alarm, who, slots: s.slots, evac: { ...s.evac }, end: +(s.t >= END), home, vill: {} }, part = (o, l) => Object.fromEntries(l.map(k => [k, o[k]]));
  for (const v of ['A', 'B']) {
    const x = s.vill[v], m = !obs && holder(s, v) === who, r = part(x, ['kids', 'adults', 'elders', 'plots', 'canal', 'levee', 'beds', 'clinic', 'wet', 'green']); r.chief = holder(s, v); r.job = active(s, v).map(i => ({ id: i, ...part(s.projects[i], ['kind', 'done', 'work']) }));
    if (v === home || m) { Object.assign(r, part(x, ['health', 'neck', 'take', 'short', 'canalc', 'leveec', 'focus', 'place']), { hist: [...x.hist], grain: seenStock(s, v, 'grain', who) }); r.look = outlook(s, v, who, 3) || outlook(s, v, who, 1); }
    if (m) { for (const k of ITEMS) r[k] = seenStock(s, v, k, who); r.audit = flag(s, 'audit_' + v); r.gap = +((knows(s, who, 'book-cash') && s.book[v].cash > 0) || (knows(s, who, 'book-grain') && s.book[v].grain > 0)); } out.vill[v] = r;
  }
  out.acc = {}; for (const k of ['shen', 'lu', 'ye', 'me']) if (k in s.acc && owner(s, k) === who) out.acc[k] = { ...s.acc[k] }; const P = s.pact; out.pact = ['ON', 'BROKEN'].includes(P.st) || [P.by, P.to].includes(who) ? { ...P } : { st: 'NONE', by: '', to: '', share: 50, help: 0, t: 0 }; out.pact.kept = flag(s, 'pact_kept'); out.people = {};
  for (const p of keys(s.people)) {
    const q = s.people[p]; if (obs) { out.people[p] = part(q, ['home', 'age', 'dna']); continue; } const r = rel(s, p, who), m = rel(s, who, p), d = { home: q.home, age: q.age, dna: q.dna, close: m[0], trust: m[1] };
    if (p === who || m[0] >= 20) { d.traits = [...q.traits]; d.temper = [...q.temper]; d.skill = [...q.skill]; } if (p === who || m[1] >= 40) d.load = p !== who ? D(q.load, 100) * 100 : q.load; if (p === who || r[1] >= 45) { d.mem = (s.mem[p] || []).filter(z => z[1] === who || p === who); d.back = r[1]; } out.people[p] = d;
  }
  if (!obs) out.facts = keys(s.facts).filter(f => knows(s, who, f)); const pickBy = (o, fn) => Object.fromEntries(Object.entries(o).filter(([, x]) => fn(x)).map(([k, x]) => [k, copy(x)]));
  out.deals = pickBy(s.contracts, c => [owner(s, c.seller), owner(s, c.buyer)].includes(who) && ['OFFER', 'ACCEPT', 'MOVE'].includes(c.st)); out.orders = keys(s.orders).map(i => ({ ...s.orders[i] })).filter(z => owner(s, z.acct) === who); out.ev = pickBy(s.ev, x => x.who === who);
  out.petitions = pickBy(s.petitions, q => [q.by, holder(s, q.v)].includes(who) && (q.st === 'OPEN' || q.by === who)); out.policies = pickBy(s.policies, p => p.owner === who); out.drafts = pickBy(s.drafts, d => d.who === who);
  out.plog = copy(s.plog.filter(z => z[1] in out.policies).slice(-60)); out.log = copy(s.log.filter(z => z.to === '*' || z.to.includes(who)));
  if (who === 'shen-he') out.mine = { private: flag(s, 'private'), clear: flag(s, 'canal_clear'), school: flag(s, 'school'), tend: flag(s, 'tend'), signs: [...s.signs] }; if (who === 'lu-yuan') out.mine = { debt: s.debt, clear: flag(s, 'promise_clear') }; if (!obs) {
    const P = keys(s.people); out.ties = Object.fromEntries(P.filter(q => tie(s, who, q)).map(q => [q, tie(s, who, q)])); out.wed = keys(s.ties).filter(k => s.ties[k] === 'spouse'); out.hooks = Object.fromEntries(P.filter(q => who + '>' + q in s.hooks).map(q => [q, s.hooks[who + '>' + q][0]])); out.owed = P.filter(q => q + '>' + who in s.hooks && s.hooks[q + '>' + who][1] !== 'secret');
    out.schemes = Object.fromEntries(Object.entries(s.schemes).filter(([, z]) => z.who === who).map(([i, z]) => [i, { ...z, step: speed(s, who, z.k) }])); out.hab = [...s.people[who].hab]; out.brk = s.people[who].brk; out.burden = burden(s, who); out.offices = { ...s.offices };
  }
  if (who === 'me' || who === 'mate') out.mine = { tend: flag(s, 'tend_me'), jk: s.who[who].jk, signs: [...s.signs], tries: s.try.length }; L.look(s, who, out); out.price = market(s.t); out.goals = goals(s, who); return out;
}
class Game {
  constructor(seed = 'river-valley-1', ctrl = 'shen-he', cmds = [], looks = {}, made = null, er = null) { this.first = ctrl; this.looks = { ...looks }; this.made = made ? copy(made) : null; this.s = genesis(seed, ctrl, this.looks, this.made, er); this.era = { ...this.s.era }; this.cmds = []; for (const c of cmds) this.send(c[0], c[1]); }
  /** 試跑：只看會不會成功，不改世界。 */
  can(op, a = {}) { try { const s = copy(this.s); act(s, s.ctrl, op, a); return ''; } catch (e) { if (e instanceof Rejected) return e.code; throw e; } }
  /** 預覽：在副本上真的做一次，回傳做完後我看得到的樣子。世界不變。 */
  preview(op, a = {}) { const s = copy(this.s); act(s, s.ctrl, op, a); return view(s, s.ctrl); }
  send(op, a = {}) {
    const s = copy(this.s); let r; if (op === 'step') r = step(s);
    else if (op === 'switch') { need(typeof a.to === 'string' && a.to in s.people && (L.meta(s, a.to).playable || a.to === 'mate' && 'me' in s.gone) || a.to === 'observer', 'BAD_ARGS'); s.ctrl = a.to; s.slots = s.over ? Math.max(1, L.slots(s)) : Math.min(s.slots, 1); s.over = ''; r = {}; } else r = act(s, s.ctrl, op, a);
    s.v += 1; check(s); this.s = s; this.cmds.push([op, copy(a)]); return r;
  }
  save() { return { schema: 3, era: { ...this.era }, made: this.made ? copy(this.made) : null, seed: this.s.seed, first: this.first, looks: { ...this.looks }, cmds: copy(this.cmds), digest: digest(this.s) }; }
  static load(d) { const g = new Game(d.seed, d.first, d.cmds, d.looks || {}, d.made || null, d.era || null); need(digest(g.s) === d.digest, 'SAVE_MISMATCH'); return g; }
}
const L = (root.ValleyLife || require('./life.js'))({ D, keys, clamp, need, u32, sha, child, express, encode, decode, rel, relAdd, loadAdd, learn, note, move, flag, bump, nid, roll, temper, skill, holder, remember, pop, season, tie, setTie, grown, purse, traits, person, spouse, replace, SKILL, W: () => W, BD: () => BD });
Object.assign(OPS, L.OPS); Object.assign(COST, L.COST);
root.Valley = { init(w, e, b, l) { W = w; EV = e; BD = b; L.init(l); }, life: L, acts, nature, Game, Rejected, view, digest, canonical, genome, traits, founder, child, express, encode, decode, LOCI, capacity, historyNeed, COST, END, sha: t => hex(sha(t)), shaRaw: sha, u32 };
if (typeof module !== 'undefined') module.exports = root.Valley;
})(typeof globalThis !== 'undefined' ? globalThis : this);
