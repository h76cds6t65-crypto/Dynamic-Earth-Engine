// 讀取 fuzz_polity.py 的指令串，在 JavaScript 核心重跑：錯誤碼、狀態雜湊、給畫面看的數字、存檔都要相同，存檔要讀得回來。
const { V, P } = require('./polity_node.js'), runs = JSON.parse(require('fs').readFileSync(0)); let n = 0, bad = 0; const codes = {}, forms = {}, says = {};
for (const run of runs) {
  const g = new P.Polity(run.o); let j = 0; for (const [i, [op, a, code, d]] of run.rows.entries()) { let c = ''; try { g.send(op, a); } catch (e) { if (!e.code) throw e; c = e.code; } n++; codes[c] = (codes[c] || 0) + 1; if (c !== code || d && V.digest(g.s).slice(0, 16) !== d) { if (bad++ < 5) console.log('DIFF', JSON.stringify(run.o), i, op, JSON.stringify(a), code, c, g.s.form, g.s.t); break; }
    if (run.views && i % 9 === 0) { const b = Object.keys(g.s.bk).reduce((x, y) => g.s.bk[y] > g.s.bk[x] || g.s.bk[y] === g.s.bk[x] && y > x ? y : x); if (V.digest([P.view(g.s), P.fix(g.s, b)]).slice(0, 16) !== run.views[j++]) { if (bad++ < 5) console.log('VIEW', JSON.stringify(run.o), i); break; } } }
  const sv = g.save(); if (V.digest(g.s) !== run.end || V.digest(sv) !== run.save) { if (bad++ < 5) console.log('END', run.o); } else if (V.digest(P.Polity.load(sv).s) !== run.end) { bad++; console.log('LOAD', run.o); } forms[run.o.form + '→' + g.s.form] = (forms[run.o.form + '→' + g.s.form] || 0) + 1; for (const z of g.s.log) says[z[1]] = (says[z[1]] || 0) + 1;
}
console.log(JSON.stringify({ runs: runs.length, commands: n, bad, codes, forms, says })); process.exit(bad ? 1 : 0);
