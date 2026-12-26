// 讀 fuzz_road.py 的結果，用網頁那一份再算一次。
const fs = require('fs'), P = process.env.PAGE || __dirname + '/../page', J = require('../page/world_core.js'), R = require('../page/road_core.js'), crypto = require('crypto'), z = JSON.parse(fs.readFileSync(0)), W = new J.World(f => JSON.parse(fs.readFileSync(P + '/' + f, 'utf8')), z.keys, z.names);
const sort = v => Array.isArray(v) ? v.map(sort) : v && typeof v === 'object' ? Object.fromEntries(Object.keys(v).sort().map(k => [k, sort(v[k])])) : v, dig = v => crypto.createHash('sha256').update(JSON.stringify(sort(v))).digest('hex').slice(0, 20); let bad = 0; const t0 = Date.now(), r = new R.Roads(W, JSON.parse(fs.readFileSync(P + '/way.json', 'utf8')).l), ms = Date.now() - t0;
const say = (n, a, b) => { if (a !== b) { bad++; console.log('BAD', n); } };
say('E', dig(r.E), z.E); say('RV', dig([r.RV, r.SEA, r.order, r.adj]), z.W); r.S.forEach((x, i) => { if (dig(x) !== z.S[i] && bad++ < 4) console.log('STEP', r.T[i]); }); say('log', dig(r.log), z.log); say('big', dig([r.big, r.CN]), z.big);
z.q.forEach(([k, a, d]) => { if (dig(r[k](...a)) !== d && bad++ < 9) console.log(k, a); });
console.log(JSON.stringify({ 步: r.S.length, 問: z.q.length, ms, bad })); process.exit(bad ? 1 : 0);
