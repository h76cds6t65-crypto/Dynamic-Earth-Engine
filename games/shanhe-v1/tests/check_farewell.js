// 讀 fuzz_farewell.py 的結果，用網頁那一份再算一次。
const fs = require('fs'), P = process.env.PAGE || __dirname + '/../page', J = require('../page/world_core.js'), F = require('../page/farewell_core.js'), crypto = require('crypto'), z = JSON.parse(fs.readFileSync(0)), W = new J.World(f => JSON.parse(fs.readFileSync(P + '/' + f, 'utf8')), z.keys, z.names);
const sort = v => Array.isArray(v) ? v.map(sort) : v && typeof v === 'object' ? Object.fromEntries(Object.keys(v).sort().map(k => [k, sort(v[k])])) : v, dig = v => crypto.createHash('sha256').update(JSON.stringify(sort(v))).digest('hex').slice(0, 20);
const f = new F.Farewell(W, JSON.parse(fs.readFileSync(P + '/farewell.json', 'utf8'))); let bad = 0;
z.q.forEach(([k, a, d]) => { if (dig(f[k](...a)) !== d && bad++ < 9) console.log('BAD', k, JSON.stringify(a)); });
console.log(JSON.stringify({ 問: z.q.length, bad })); process.exit(bad ? 1 : 0);
