// 給 test_world.py 用：讀進同樣的題目，印出網頁版接點的答案
const fs = require('fs'), path = require('path'), P = process.env.PAGE || path.join(__dirname, '../page'), J = require('../page/world_core.js');
const a = JSON.parse(fs.readFileSync(0, 'utf8')), W = new J.World(f => JSON.parse(fs.readFileSync(path.join(P, f), 'utf8')), a.keys, a.names), o = [];
for (const [f, ...x] of a.ask) o.push(f === 'born' ? W.born(...x, a.cls) : f === 'book' ? (() => { const b = new J.Book(), r = []; for (const z of x[0]) { try { r.push(b.add(z)); } catch (e) { r.push(e.code); } } return [r, b.r]; })() : W[f](...x));
process.stdout.write(J.canon(o));
