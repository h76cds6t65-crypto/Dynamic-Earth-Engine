// 讀取 fuzz_saga.py 的指令串，在 JavaScript 核心重跑，比對錯誤碼、狀態雜湊與視圖雜湊。
const { V, S } = require('./saga_node.js'), runs = JSON.parse(require('fs').readFileSync(0)); let n = 0, bad = 0; const codes = {};
for (const run of runs) { const g = new S.Life(run.o); for (const [i, [op, a, code, d]] of run.rows.entries()) { let c = ''; try { g.send(op, a); } catch (e) { if (!e.code) throw e; c = e.code; } n++; codes[c] = (codes[c] || 0) + 1; if (c !== code || d && V.digest(g.s).slice(0, 16) !== d) { if (bad++ < 5) console.log('DIFF', run.o, i, op, a, code, c); break; } } if (V.digest(g.s) !== run.end || V.digest(S.view(g.s)) !== run.view) { if (bad++ < 5) console.log('END', run.o); } }
console.log(JSON.stringify({ runs: runs.length, commands: n, bad, codes })); process.exit(bad ? 1 : 0);
