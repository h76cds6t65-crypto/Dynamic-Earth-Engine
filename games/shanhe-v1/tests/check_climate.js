// 讀 fuzz_climate.py 的結果，用網頁那一份再算一次，每一個數字都要相同。
const fs = require('fs'), path = require('path'), K = require('../page/climate_core.js'), g = f => JSON.parse(fs.readFileSync(path.join(__dirname, '../page', f))), J = g('climate.json'), H = g('history.json'), Z = g('haz_world.json'); let bad = 0, n = 0;
for (const r of JSON.parse(fs.readFileSync(0))) {
  const C = K.make(J, H, Z, r.L); for (const q of r.q) { const [c, y, d, s] = q, [T, R] = C.year(c, y), [a, w, v] = C.crop(c, T, R), o = [c, y, d, s, T, R, a, w, v, C.ratio(c, y), C.dry(c, y), C.wet(c, y), C.world(y), +C.cold(y), ...C.day(c, y, d, s), +C.ice(c, y, d % 12, s & 1), C.kind(T, R), C.harvest(a, w), C.food(c, y), C.wont(c, y)]; n++; if (JSON.stringify(o) !== JSON.stringify(q) && bad++ < 5) console.log('DIFF', JSON.stringify(q), JSON.stringify(o)); }
  if (r.u) { const u = C.out(); if (u.join('') !== r.u[0] && bad++ < 5) console.log('OUT', r.L); const l = Array.from({ length: 60 }, (_, k) => K.lift(u[k * 7 % 573], -4000 + k * 97 % 7000)); if (JSON.stringify(l) !== JSON.stringify(r.u[1]) && bad++ < 5) console.log('LIFT', l, r.u[1]); }
}
console.log(JSON.stringify({ 題: n, bad })); process.exit(bad ? 1 : 0);
