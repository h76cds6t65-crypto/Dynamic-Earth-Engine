/* 人物這一層和地圖的連線。地圖那邊有世界，這邊有人；兩邊只用訊息往來，不共用記憶體。
   地圖給：在哪一縣、哪一年、那幾年的事實、地勢、縣名。這裡還：這個人現在幾歲、在哪一縣、過完的收據。
   這裡沒有寫入地圖的路。單獨打開這個檔案（不在地圖裡）時，一切照原來的樣子運作。 */
{
const D = window.VALLEY_DATA, inside = window.parent !== window && location.hash === '#map', F = new Map(), Rf = new Map(), wait = new Map(); let ctx = null, seq = 0, shown = '', told = '';
Fate.init(D.WD);
const post = m => { if (inside) window.parent.postMessage({ dee: 1, ...m }, '*'); }, $ = q => document.querySelector(q), esc = x => String(x).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const yname = y => y < 0 ? `前 ${-y} 年` : `${y} 年`, put = (M, c, l) => { const o = M.get(c) || {}; for (const f of l) o[f.y] = f; M.set(c, o); }, take = p => { for (const c in p.facts || {}) put(F, +c, p.facts[c]); if (p.realm) put(Rf, p.realm.c, p.realm.l); if (p.names) ctx && (ctx.names = p.names); };
/** 跟地圖要一段年份的事實 */
const want = (k, c, y0, y1) => { const key = [k, c, y0, y1].join(); if (!wait.has(key)) wait.set(key, new Promise(ok => { const id = ++seq; const f = e => { if (e.source !== window.parent || e.data?.dee !== 1 || e.data.op !== 'facts' || e.data.id !== id) return; removeEventListener('message', f); wait.delete(key); take(e.data); ok(); }; addEventListener('message', f); post({ op: 'need', id, k, c, y0, y1 }); })); return wait.get(key); };
/** 問得比較久才說一聲；平常一眨眼就回來了 */
const slow = f => setTimeout(() => { if (wait.size) f(); }, 900);
const later = (p, f) => { p.then(f); throw { code: 'NO_FACTS' }; };
/** 時間往前以前，先把那幾年的事實餵進規則。少一年就停下來等，不會默默跳過 */
const END = 3000, over = y => { if (y > END) throw { code: 'NO_MORE' }; };
function feed(g, n, again) { if (!g.s.w) return; let k = 0; while (!Fate.ready(g.s, n) && k++ < 40) { const w = g.s.w, y = w.fed + 1; over(y); const f = F.get(w.c)?.[y]; if (!f) later(want('life', w.c, y, y + 90), again); g.send('world', f); } ahead('life', F, g.s.w); }
function rule(g, again) { if (!g.s.w) return; let k = 0; while (!PolityCore.fed(g.s) && k++ < 4) { const w = g.s.w, y = w.fed + 1; over(y); const f = Rf.get(w.c)?.[y]; if (!f) later(want('realm', w.c, y, y + 40), again); g.send('world', f); } ahead('realm', Rf, g.s.w); }
/** 剩不到三十年就先去問，等走到了已經在手上。只放在這裡，不進存檔，也不進畫面 */
function ahead(k, M, w) { if (!M.get(w.c)?.[Math.min(END, w.fed + 30)]) want(k, w.c, w.fed + 1, w.fed + 90); }

// ---------- 介面顏色跟著那一縣的時代 ----------
const SKIN = [['#4d3524', '#35231a', '#e2a35e'], ['#22463c', '#163029', '#d3a24c'], ['#5a1f18', '#3b1310', '#e6b45c'], ['#2f4d47', '#1f3632', '#e0b04a'], ['#4b2f1d', '#301d11', '#e0ac52'], ['#2c3a40', '#1b2529', '#e08a4c'], ['#1f3a4a', '#132631', '#f0a13a'], ['#0f5c48', '#093d30', '#9fe0a8']];
const skin = k => { const r = document.documentElement.style, p = SKIN[Math.max(0, k)]; ['--river', '--deep', '--wheat'].forEach((n, i) => p ? r.setProperty(n, p[i]) : r.removeProperty(n)); };
/** 浮在地圖上的時候，紙、邊框、字的顏色都跟地圖那邊同一套 */
const DR = { '--panel': 'pn', '--ink': 'ink', '--mute': 'dim', '--line': 'line', '--soft': 'well', '--hot': 'acc', '--river': 'on', '--tx9': 'tx', '--fr9': 'fr', '--rd9': 'rd', '--onk9': 'onk', '--me9': 'me' };
const dress = k => { const r = document.documentElement.style; for (const n in DR) if (k) r.setProperty(n, k[DR[n]]); else if (!['--river'].includes(n)) r.removeProperty(n); };
/** 告訴地圖哪幾塊畫了東西；其他地方是透明的，點得到後面的地圖 */
/* 地圖把這一層整片遮住的時候，瀏覽器會停掉它的 requestAnimationFrame（放在別人網頁框裡一定會）。
   所以回報位置、回報好了沒有，都不能等下一格畫面。hid：地圖現在沒有露出過日子的視窗 */
let rT = 0, hid = 0; const rects = () => { clearTimeout(rT); rT = setTimeout(() => { if (!ctx?.o.win || hid) return; if (s9) unstage(); const l = [...document.querySelectorAll('.w9,#polity.on,#meet')].map(e => e.getBoundingClientRect()).filter(q => q.width > 4).map(q => [q.left - 14, q.top - 14, q.width + 28, q.height + 28].map(Math.round)); if (document.querySelector('.cmpbg')) l.push([0, 0, innerWidth, innerHeight]); post({ op: 'rects', l }); }); };
new MutationObserver(rects).observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] }); addEventListener('resize', rects);
document.addEventListener('pointerdown', () => { if (ctx?.o.win) post({ op: 'top' }); }, true);
const key = e => post({ op: 'key', code: e.code, shiftKey: e.shiftKey });
/** 兩個村子的名字：平常是 A 村、B 村，在地圖裡就用那一縣的字 */
const VN = window.VN = { A: 'A 村', B: 'B 村', sp: ' ' }, spots = []; const scan = (o, d = 0) => { for (const k in o) { const x = o[k]; if (typeof x === 'string') { if (/[AB] 村/.test(x)) spots.push([o, k, x]); } else if (x && typeof x === 'object' && d < 12) scan(x, d + 1); } }; for (const k of ['W', 'EV', 'BD', 'TX', 'GD', 'LF']) scan(D[k]);
const villages = (a, b) => { VN.A = a; VN.B = b; VN.sp = a === 'A 村' ? ' ' : ''; for (const [o, k, x] of spots) o[k] = VN.sp ? x : x.replace(/ ?A 村/g, a).replace(/ ?B 村/g, b); };

const map = () => post({ op: 'map' }), home = () => { ctx = null; post({ op: 'home' }); };

// ---------- 打開哪一個玩法 ----------
const shut = () => { for (const q of [window.Lifetime, window.Domain, window.Regime]) if (q && $({ Lifetime: '#saga', Domain: '#domain', Regime: '#polity' }[q === window.Lifetime ? 'Lifetime' : q === window.Domain ? 'Domain' : 'Regime']).classList.contains('on')) { q.back = null; q.close(); } $('#meet')?.remove(); Cast.stage()?.c.remove(); $('#start').classList.remove('on'); $('#start').innerHTML = ''; $('#maker').classList.remove('on'); $('#coach').classList.remove('on'); };
function open(m) {
  unstage(); shut(); hid = 0; let said = 0; const seen = () => { if (!said) { said = 1; setTimeout(() => post({ op: 'shown' }), 60); } }; requestAnimationFrame(seen); setTimeout(seen, 500); ctx = m.w ? { c: m.w.c, y: m.w.y, now: m.w.y, place: m.place, look: m.look, names: m.names || [], r: m.w.r, w: m.w, o: m } : null; F.clear(); Rf.clear(); take(m); document.body.classList.toggle('win', !!m.win); skin(m.look ?? -9); dress(m.win ? m.skin : null); document.documentElement.dataset.theme = m.theme || ''; if (!m.theme) delete document.documentElement.dataset.theme; villages(...(m.villages || ['A 村', 'B 村'])); const back = () => home();
  if (m.mode === 'saga') { Lifetime.back = back; Lifetime.open({ map: m }); } else if (m.mode === 'tile') { Domain.back = back; Domain.open({ map: m }); } else if (m.mode === 'polity') { Regime.back = back; Regime.open({ map: m }); } else if (m.mode === 'valley') window.Year.open({ map: m }); else if (m.mode === 'meet') meet(m); else { ctx = null; window.Year.start(); }
}
/** 地圖上那個人，換成有身體的樣子 */
function pal(p) { const sx = p.sex ? 'f' : 'm', dna = Fate.kin(p.c, p.role, p.g, p.elect ? 1 : 0, D.W.pool, p.path), L = SagaLooks.dress(p.so, p.era, p.cls, sx, p.age, p.g + p.c, []), w = Cast.who(`at${p.c}.${p.role}.${p.g}`, { dna, sex: sx, age: p.age, look: L, pose: p.role === 1 ? 'clasp' : p.role === 4 ? 'stand' : 'fold', mood: 'calm' }); w.key = `at${p.c}.${p.role}.${p.g}.${p.era}.${p.cls}`; for (const k of ['band', 'len', 'tieC']) if (L[k]) w.o[k] = L[k]; if (p.so === 'tribe' && p.age > 7) w.o.marks = p.age < 18 ? ['brow'] : ['brow', sx === 'm' ? 'chin' : 'cheek']; return w; }
function meet(m) {
  const p = m.who, e = document.createElement('section'); e.id = 'meet'; e.innerHTML = `<div class="stage" data-stage="meet">${Cast.ok ? '' : '<p class="flat">這台裝置畫不出 3D</p>'}</div><div class="mt"><p class="ro">${esc(p.title)}</p><h1>${esc(p.name)}</h1><p>${p.age} 歲，${p.sex ? '女' : '男'}。${esc(p.line || '')}</p><ul>${(p.traits || []).map(t => `<li>${esc(t)}</li>`).join('')}</ul><dl>${(p.rows || []).map(([a, b]) => `<dt>${esc(a)}</dt><dd>${esc(b)}</dd>`).join('')}</dl><div class="row"><button class="btn fire" data-mt="live">從${p.sex ? '她' : '他'}出生那年活起<small>${esc(yname(p.born))}，同一個地方、同樣的人家</small></button><button class="btn line" data-mt="map">回到地圖</button></div><p class="hint">身體和臉由 DNA 捏出來，同一條傳承線會一代像一代。從出生活起，遇到的事會和地圖上這個人不一樣，地圖的歷史不會改。</p></div>`; e.onclick = z => { const b = z.target.closest('[data-mt]'); if (!b) return; if (b.dataset.mt === 'map') { e.remove(); Cast.stage()?.c.remove(); home(); } else post({ op: 'liveas', who: p }); }; document.body.append(e);
  if (Cast.ok) Cast.mount(e.querySelector('.stage'), [{ ...pal(p), x: 0, ry: 0 }], { id: 'mt' + p.name + p.g, bg: SagaLooks.place(p.so, p.era, p.cls, 0), zoom: .12, wide: 5.6 });
}
/** 地圖的人物視窗裡留了一塊空位，把會動的 3D 本人放進去 */
let s9 = null; const unstage = () => { s9?.remove(); s9 = null; };
function stage9(m) { if (!m.who) { if (s9) { Cast.stage()?.stop(); unstage(); post({ op: 'rects', l: [] }); } return; } hid = 1; const p = m.who, k = [p.c, p.role, p.g, p.age, p.era].join(); if (!s9) { s9 = document.createElement('div'); s9.className = 's9'; document.body.append(s9); document.body.classList.add('win'); } const [x, y, w, h] = m.r; s9.style.cssText = `left:${x}px;top:${y}px;width:${w}px;height:${h}px`; if (s9.dataset.k !== k && Cast.ok) { s9.dataset.k = k; Cast.mount(s9, [{ ...pal(p), x: 0, ry: -.12 }], { id: 's9' + k, bg: SagaLooks.place(p.so, p.era, p.cls, 0), zoom: .34, wide: 5.6 }); } else if (m.sized) Cast.stage()?.size(); post({ op: 'rects', l: [m.v] }); }
/** 大頭照：地圖要一張，畫好了送回去 */
function snap(id, w, view) { const go = n => { const t = document.createElement('div'); t.innerHTML = Cast.faceOf(w, '', view); const src = t.querySelector('img')?.getAttribute('src') || ''; if (src.length > 400) post({ op: 'face', id, src }); else if (n < 60) setTimeout(() => go(n + 1), 250); }; if (Cast.ok) Cast.load(() => go(0)); }

// ---------- 告訴地圖這個人現在怎樣 ----------
/** p：這個人；只送過去發生的、他自己知道的 */
function tell(x) { if (!ctx) return; ctx.now = x.year; ctx.c = x.c; if (ctx.names[x.c]) ctx.place = ctx.names[x.c]; const k = JSON.stringify(x); if (k === told) return; told = k; post({ op: 'life', ...x }); }
const receipt = x => { const k = JSON.stringify(x); if (ctx && k !== shown) { shown = k; post({ op: 'receipt', x }); } };
addEventListener('message', e => { if (e.source !== window.parent || e.data?.dee !== 1) return; const m = e.data; if (m.op === 'open') open(m); else if (m.op === 'face') snap(m.id, pal(m.who), { bg: SagaLooks.place(m.who.so, m.who.era, m.who.cls, 0) }); else if (m.op === 'stage') stage9(m); else if (m.op === 'skin') { if (ctx?.o.win) dress(m.skin); } else if (m.op === 'act') dispatchEvent(new CustomEvent('saga-act', { detail: m.k })); else if (m.op === 'pause') { hid = 1; window.Lifetime?.stop?.(); Cast.stage()?.stop(); } else if (m.op === 'leave') { shut(); ctx = null; } else if (m.op === 'show') { hid = 0; if (s9) unstage(); dispatchEvent(new Event('saga-show')); dispatchEvent(new Event('resize')); rects(); } });
window.World = { inside, /** 換過規則的歷史，存檔分開放 */ get sfx() { return !ctx || ctx.r === 'base' ? '' : '.' + ctx.r; }, get on() { return !!ctx; }, get ctx() { return ctx; }, get win() { return !!ctx?.o.win; }, rects, key, toast: t => post({ op: 'toast', t }), yname, feed, rule, want, slow, map, home, tell, receipt, snap, nm: c => ctx?.names[c] || '別的縣', w: () => ({ c: ctx.w.c, y: ctx.w.y, r: ctx.w.r }), hello: () => { const cls = {}, C = D.SG.base.cls; for (const so in C) { cls[so] = {}; for (const e in C[so]) cls[so][e] = Object.fromEntries(Object.keys(C[so][e]).map(k => [k, 1])); } post({ op: 'cls', cls }); post({ op: 'ready' }); }, C: D.WD, liveas: x => post({ op: 'liveas', who: x }) };
}
