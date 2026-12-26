/* 長大的規則：一天的時間、身高、認得的字。和 src/grow_candidate.py 逐函式對應。 */
(function (root) {
root.GrowCore = function (S, V) {
let X = null; const EQ = { stone: 98, iron: 96, song: 96, clean: 97, now: 100 }; const D = Math.floor, clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const band = y => y < 7 ? 0 : y < 10 ? 1 : y < 13 ? 2 : 3, way = s => X.way[s.so][s.era][s.cls], ref = (sx, y) => X.ht[sx][clamp(y, 0, 18)];
function gene(s, p) { const a = s.p[p]; if (!a.hg) a.hg = 1000 + D(clamp(V.express(V.decode(a.dna)).B01 - 128, -70, 70) * 9 / 10); return a.hg; }
function tall(s, p) { const a = s.p[p], q = clamp(1000 - D(Math.max(0, 80 - S.cl(s).gr) * 15 / 10) - (100 - EQ[s.era]) * 7 + S.roll(s, 21, 'ht', p) - 10, 860, 1020); a.ht = D(D(ref(a.sx, 18) * gene(s, p) / 1000) * q / 1000); }
function past(s, p) { const a = s.p[p], y = S.yr(s, p), q = clamp(60 + D(S.cl(s).gr * 50 / 100), 86, 101); a.ht = D(D(ref(a.sx, y) * gene(s, p) / 1000) * q / 100); if (y > 6) a.zi = Math.min(3000, D(way(s)[a.sx][band(y)][1] * (X.read[s.era] || 0) * (Math.min(y, 18) - 6) * 7 / 10)); }
function hours(s, p) {
  const a = s.p[p], y = S.yr(s, p); if (y < 4) return [0, 0, 0, 12]; const h = [...way(s)[a.sx][band(y)]], me = p === s.who;
  if (me && s.flag.school && h[1] < 4) { const d = 4 - h[1]; h[1] = 4; h[0] = Math.max(0, h[0] - d); } if (me && s.flag.noschool) { h[0] = Math.min(12, h[0] + h[1]); h[1] = 0; } if (me && s.flag.job) { h[0] = Math.max(h[0], 8); h[1] = Math.min(h[1], 1); h[2] = 0; }
  let pl = 12 - h[0] - h[1] - h[2]; if (pl < 0) { h[0] = Math.max(0, h[0] + pl); pl = 12 - h[0] - h[1] - h[2]; } const k = me && S.stage(s, p) === 'child' ? s.aim : ''; let t = { food: 0, craft: 0, lore: 1, care: 2, play: 3 }[k] ?? -1; h.push(pl); if (t === 1 && h[1] === 0) t = -1;
  for (let n = 0; n < 2; n++) { if (t < 0) break; let j = -1; for (let i = 0; i < 4; i++) if (i !== t && (j < 0 || h[i] >= h[j])) j = i; if (h[j] <= (j === 0 && S.poorHome(s) ? 2 : 0)) break; h[j] -= 1; h[t] += 1; } return h;
}
function year(s) {
  for (const p of S.home(s)) { const a = s.p[p], y = S.yr(s, p); if (y > 19 || y < 1) continue; const g = gene(s, p), h = hours(s, p), lim = [2, 4, 6, 8][band(y)], over = Math.max(0, h[0] + D(h[2] / 2) - lim), q = Math.max(74, D(clamp(86 + D(a.gr * 17 / 100), 88, 100) * EQ[s.era] / 100) - D(over / 2));
    if (!a.ht) a.ht = D(D(ref(a.sx, y) * g / 1000) * clamp(60 + D(a.gr * 55 / 100), 86, 102) / 100);
    else if (y <= 18) { const full = D(D(ref(a.sx, y) * g / 1000) * EQ[s.era] / 100); let inc = D(D(Math.max(0, ref(a.sx, y) - ref(a.sx, y - 1)) * g / 1000) * q / 100); if (a.gr >= 74 && a.ht < D(full * 97 / 100)) inc += D((full - a.ht) / 14); a.ht = Math.min(a.ht + inc, D(full * 101 / 100)); }
    if (y < 19) a.hh.push(y * 10000 + a.ht); if (y < 4 || y > 17) continue; if (h[1]) a.zi = Math.min(5200, a.zi + D(D(h[1] * (X.read[s.era] || 0) * (a.tr.includes('curi') ? 118 : 100) / 100) * (100 - Math.min(88, D(a.zi / 48))) / 100)); else if (a.zi && y > 9) a.zi = D(a.zi * 96 / 100); if (a.zi >= 900 && a.ed < 1) a.ed = 1;
    if (over >= 2) { S.up(s, p, 'st', over); S.up(s, p, 'hp', -1); } if (p === s.who && y >= 4 && y < 18) { S.learn(s, p, s.so === 'town' ? 'craft' : 'food', D(h[0] / 4)); S.learn(s, p, 'lore', D(h[1] / 3)); S.learn(s, p, 'care', D(h[2] / 3)); } }
}
/** 只給畫面用：這樣的家裡，一個普通的孩子每一歲多高、認得多少字 */
const TY = {}; function typical(so, era, cls, sx) { const k = [so, era, cls, sx].join(); if (TY[k]) return TY[k]; const gr = S.base().cls[so][era][cls].gr, w = X.way[so][era][cls][sx], ht = [ref(sx, 0)], zi = [0]; let h = ht[0], z = 0; for (let y = 1; y <= 18; y++) { const b = w[band(y)], over = y < 4 ? 0 : Math.max(0, b[0] + D(b[2] / 2) - [2, 4, 6, 8][band(y)]), q = Math.max(74, D(clamp(80 + 6 + D(gr * 17 / 100), 88, 100) * EQ[era] / 100) - D(over / 2)); h += D((ref(sx, y) - ref(sx, y - 1)) * q / 100); if (y >= 4 && y < 18 && b[1]) z = Math.min(5200, z + D(b[1] * (X.read[era] || 0) * (100 - Math.min(88, D(z / 48))) / 100)); ht.push(h); zi.push(z); } return TY[k] = { ht, zi, w }; }
function view(s, p) { const a = s.p[p], y = S.yr(s, p); return { h: hours(s, p), ht: a.ht, ref: ref(a.sx, y), zi: a.zi, band: band(y) }; }
return { init(x) { X = x; }, get X() { return X; }, band, way, ref, gene, tall, past, hours, year, typical, view, EQ };
};
if (typeof module !== 'undefined') module.exports = root.GrowCore;
})(typeof globalThis !== 'undefined' ? globalThis : this);
