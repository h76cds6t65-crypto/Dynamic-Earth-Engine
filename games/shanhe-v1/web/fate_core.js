/* 世界落到一個人身上：地圖上這一年的事，怎麼進到「一輩子」「誰說了算」「河谷一年」。逐函式對應 src/fate_candidate.py，兩邊狀態雜湊必須相同。說明寫在 Python 那一份。 */
(function (root) {
'use strict';
const V = root.Valley || require('./core.js'), KINDS = ['quake', 'wave', 'slide', 'erupt', 'cold', 'storm', 'flood', 'drought', 'locust', 'plague', 'fire', 'solar'], NEWS = ['realm', 'lang', 'fall', 'rise', 'script', 'place', 'coin', 'come', 'tech', 'lost'], ERAS = ['stone', 'iron', 'song', 'clean', 'now'], RICH = ['lord', 'official', 'chief', 'head', 'merchant'], AHEAD = 7;
let C = null, CARD = {}, S = null;
const D = (a, b) => Math.floor(a / b), clamp = (x, a, b) => Math.max(a, Math.min(b, x)), need = (ok, c) => { if (!ok) throw new V.Rejected(c); }, roll = (s, m, ...p) => V.u32(V.shaRaw([s.seed, ...p].join('|'))) % m, int = (x, a, b) => typeof x === 'number' && Number.isInteger(x) && x >= a && x <= b, str = (x, n) => typeof x === 'string' && [...x].length <= n, own = (o, k) => Object.prototype.hasOwnProperty.call(o, k), obj = x => !!x && typeof x === 'object' && !Array.isArray(x), keyset = (o, l) => obj(o) && Object.keys(o).length === l.length && l.every(k => own(o, k));
const init = c => { C = c; CARD = Object.fromEntries(c.list.map(x => [x.k.slice(2), x])); }, bind = s => { S = s; };
function begin(o) { need(keyset(o, ['c', 'y', 'r']) && int(o.c, 0, 572) && int(o.y, -4000, 2990) && str(o.r, 40), 'BAD_ARGS'); return { c: o.c, c0: o.c, y0: o.y, r: o.r, fed: o.y - 1, lk: {}, er: {}, q: [], got: [], hit: [], at: -1 }; }
const year = s => s.w.y0 + D(s.t, 4);
function shape(a) {
  need(keyset(a, ['y', 'c', 'era', 'luck', 'hits', 'news']) && int(a.y, -4000, 3000) && int(a.c, 0, 572) && ERAS.includes(a.era) && int(a.luck, -1, 1) && Array.isArray(a.hits) && Array.isArray(a.news) && a.hits.length <= 12 && a.news.length <= 3, 'BAD_ARGS');
  for (const h of a.hits) need(keyset(h, ['i', 'k', 'd', 'f', 'b', 'q', 'to']) && int(h.i, 0, 99999) && KINDS.includes(h.k) && int(h.d, 0, 60000) && int(h.f, 0, 400) && int(h.b, 0, 900) && int(h.q, 0, 3) && int(h.to, -1, 572), 'BAD_ARGS');
  for (const n of a.news) need(keyset(n, ['k', 'i', 'a', 'b']) && NEWS.includes(n.k) && str(n.i, 40) && str(n.a, 24) && str(n.b, 24), 'BAD_ARGS');
}

// ---------- 一輩子 ----------
const cmp = (a, b) => { for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return a[i] < b[i] ? -1 : 1; return 0; };
function feed(s, a) {
  need(own(s, 'w'), 'NO_WORLD'); const w = s.w; shape(a); const h = V.digest(a).slice(0, 12), old = w.got.find(z => z[0] === a.y && z[1] === a.c); if (old) { need(old[2] === h, 'CONFLICT'); return {}; }
  need(a.c === w.c && a.y === w.fed + 1, 'STALE'); need(a.y <= year(s) + AHEAD, 'TOO_SOON'); w.fed = a.y; w.got = [...w.got, [a.y, a.c, h]].slice(-10); const y = String(a.y), t0 = (a.y - w.y0) * 4; if (a.luck >= 0) w.lk[y] = a.luck; w.er[y] = a.era;
  for (const z of a.hits) if (!w.hit.includes(z.i) && t0 + z.q > w.at) w.q.push([Math.max(s.t + 1, t0 + z.q), 0, { ...z }]); a.news.forEach((z, i) => w.q.push([Math.max(s.t + 1, t0 + i + 1), 1, { ...z }])); w.q.sort((p, q) => cmp([p[0], p[1], String(p[2].i)], [q[0], q[1], String(q[2].i)])); return {};
}
const ready = (s, n) => !own(s, 'w') || s.w.fed >= s.w.y0 + D(s.t + n, 4);
function luck(s, z) { if (!own(s, 'w')) return z; const y = String(year(s)), l = own(s.w.lk, y) ? s.w.lk[y] : -1; delete s.w.lk[y]; z = Math.max(1, z); return l < 0 ? z : Math.min(z, l); }
function turn(s) {
  if (!own(s, 'w')) return; const w = s.w, y = year(s), e = own(w.er, String(y)) ? w.er[String(y)] : ''; w.er = Object.fromEntries(Object.entries(w.er).filter(([k]) => +k > y)); w.lk = Object.fromEntries(Object.entries(w.lk).filter(([k]) => +k >= y)); if (!e || e === s.era) return;
  if (S.going(s) || S.W.on(s)) { const k = String(y + 1); if (!own(w.er, k)) w.er[k] = e; return; } if (!own(S.B.cls[s.so], e)) return; const L = Object.keys(S.B.cls[s.so][e]), O = Object.keys(S.B.cls[s.so][s.era]), o = s.era; s.era = e; if (!L.includes(s.cls)) s.cls = L[Math.min(O.indexOf(s.cls), L.length - 1)];
  S.note(s, 'era', '', { a: o, b: e }); if (s.who) S.hist(s, s.who, 'era', { a: o, b: e });
}
function due(s) { if (!own(s, 'w')) return; const w = s.w; while (w.q.length && w.q[0][0] <= s.t) { const [, k, z] = w.q.shift(); if (k) news(s, z); else strike(s, z); if (s.w !== w) break; } }
function news(s, n) { S.note(s, 'news', '', { ...n }); if (n.k === 'fall') for (const p of S.home(s)) { S.up(s, p, 'st', 8); S.buf(s, p, 'vio', 170, 8); } }
const big = h => h.d >= 20 || h.b >= 12 || h.f >= 40;
function strike(s, h) {
  s.w.hit = [...s.w.hit, h.i].slice(-12); const c = CARD[h.k]; S.note(s, 'hit', '', { i: h.i, k: h.k, c: s.w.c }); const who = !!s.who && !s.over && !S.going(s); if (c.when === 'after' || !who || !big(h) || h.now) { toll(s, h, 100); loss(s, h, 100); }
  if (who && !s.over && big(h) && !h.now) { s.en += 1; s.ev.push({ i: s.en, k: 'w_' + h.k, x: '', h }); s.seen[`${s.who}.w_${h.k}`] = s.t; }
}
function toll(s, h, pct) {
  const cls = RICH.includes(s.cls) ? 75 : S.poorHome(s) ? 120 : 100;
  for (const p of [...S.home(s)]) { if (s.p[p].at !== 'home' || !s.die && S.qa(s, p) < 4) continue; const y = S.yr(s, p), n = D(D(D(h.d * 10 * (y < 5 ? 145 : y < 15 ? 100 : y < 60 ? 85 : 150), 100) * cls, 100) * pct, 100); if (roll(s, 1000000, 'wtoll', h.i, p) < Math.min(900000, n)) S.kill(s, p, 'w_' + h.k); }
}
function loss(s, h, pct) { const n = S.home(s).filter(p => S.yr(s, p) >= 15).length, v = D(h.b * n * pct, 300), f = Math.min(D(s.food * 6, 10), v); s.food -= f; s.goods -= Math.min(D(s.goods * 6, 10), D(v - f, 60)); }
function op(s, z) { const h = own(s, 'w') ? s.w.cur : null, k = z[0]; if (!['wtoll', 'wloss', 'wmove'].includes(k)) return false; need(!!h, 'STALE'); if (k === 'wtoll') toll(s, h, z[1]); else if (k === 'wloss') loss(s, h, z[1]); else if (!s.over) move(s, h.to); return true; }
function move(s, to) {
  const w = s.w, o = w.c; need(to >= 0 && to < 573 && to !== o, 'BAD_ARGS'); const y = year(s); Object.assign(w, { c: to, q: [], lk: {}, er: {}, fed: y - 1, got: [], at: s.t }); s.food = D(s.food, 2); s.goods = D(s.goods * 6, 10); s.name = s.name >= 0 ? D(s.name, 2) : -D(-s.name, 2) || 0; delete s.flag.debt;
  if (['lord', 'owner', 'official', 'merchant', 'chief', 'head'].includes(s.cls)) S.shift(s, 1); S.note(s, 'moved', s.who, { a: o, b: to }); S.hist(s, s.who, 'moved', { a: o, b: to });
}
function leave(s) { if (own(s, 'w')) s.w.q.unshift(...s.ev.filter(e => own(e, 'h') && CARD[e.h.k].when === 'before').map(e => [s.t + 1, 0, { ...e.h, now: 1 }])); }

// ---------- 誰說了算 ----------
function realm(s, a) {
  need(keyset(a, ['y', 'food', 'ppl', 'i', 'k', 'n']) && int(a.y, -4000, 3000) && int(a.food, 0, 60) && int(a.ppl, 0, 300) && int(a.i, -1, 99999) && (a.k === '' || KINDS.includes(a.k)) && int(a.n, 1, 573), 'BAD_ARGS');
  const y = s.w.y0 + D(s.t, 4), h = V.digest(a).slice(0, 12); if (s.w.fed === a.y) { need(s.w.got === h, 'CONFLICT'); return null; } need(a.y === s.w.fed + 1 && a.y <= y + 1, 'STALE'); Object.assign(s.w, { fed: a.y, got: h }); s.food = Math.max(0, s.food - a.food); s.ppl = Math.max(12, s.ppl - D(s.ppl * a.ppl, 1000));
  if (['flood', 'storm', 'slide', 'wave', 'quake'].includes(a.k) && a.ppl + a.food > 0) s.dam = Math.max(0, s.dam - 6 - D(a.food, 4)); return a.i >= 0 && (a.food >= 4 || a.ppl >= 1) ? a : null;
}

// ---------- 河谷一年 ----------
function sky(o) { need(Array.isArray(o) && o.length === 2 && o.every(x => int(x, 50, 150)), 'BAD_ARGS'); return [...o]; }

/** 地圖上那個人的 DNA。同一條傳承線一代傳一代；選出來的人不是一家人。對應 world_candidate.kin() */
function kin(c, role, g, elect, pool, path) { const f = t => V.founder('atlas', t, pool); if (path && path.length) { let x = f(`${c}|${role}|${path[0]}`); for (const i of path.slice(1)) x = V.child('atlas', `${c}|${role}|${i}`, x, f(`${c}|${role}|${i}|m`)); return V.encode(x); } if (elect) return V.encode(f(`${c}|${role}|${g}|e`)); const a = Math.max(0, g - 5); let x = f(`${c}|${role}|${a}`); for (let i = a + 1; i <= g; i++) x = V.child('atlas', `${c}|${role}|${i}`, x, f(`${c}|${role}|${i}|m`)); return V.encode(x); }
const api = { init, bind, begin, year, feed, ready, luck, turn, due, op, leave, realm, sky, kin, big, get C() { return C; }, get CARD() { return CARD; } };
root.Fate = api; if (typeof module !== 'undefined') module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
