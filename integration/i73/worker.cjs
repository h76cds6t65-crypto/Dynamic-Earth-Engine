'use strict';
// A process-local runner for exactly three pinned kernels. Never execute
// supplied code or use a message as a filename. Environment is the same
// Node executable and registry as the original I62 scripts.
const fs = require('node:fs');
const crypto = require('node:crypto');
const path = require('node:path');
const readline = require('node:readline');
const dir = process.argv[2], file = process.argv[3];
function checked(p, hash) {
  const raw = fs.readFileSync(p);
  if (crypto.createHash('sha256').update(raw).digest('hex') !== hash)
    throw Error('dependency digest');
  return raw;
}
const registry = checked(file, '7a060081d86e8342acafc61514c7629406f6b679e67732e49a0b7d58a93a2c53');
const kernels = new Map();
for (const [name, hash] of [
  ['native_b.cjs','5fcca5aa820ae1d43d48fda83673c3296c78ef02872de6e37df1281801aad5cc'],
  ['native_friction.cjs','4a001f1a39c837f79775bd8af59467ab7d84965c12ae26d795d8a84bc019757f'],
  ['native_local.cjs','bff8685cd4808204e21b09af67e08c31d1a24127033572ecfc0d3c31acdc57b0']
]) {
  const src = checked(path.join(dir,name),hash).toString('utf8');
  kernels.set(name, new Function('require','process',src));
}
const reader = readline.createInterface({input:process.stdin, crlfDelay:Infinity});
let last = 0;
reader.on('line', line => {
  const [id,name,input] = JSON.parse(line);
  if (id!==++last || !kernels.has(name) || typeof input!=='string') throw Error('request');
  let out;
  function localRequire(dep) {
    if (dep==='node:crypto') return crypto;
    if (dep!=='node:fs') throw Error('dependency');
    return {readFileSync(p,enc) {
      if (p===0 && enc==='utf8') return input;
      if (p===file && enc===undefined) return registry;
      throw Error('read request');
    }};
  }
  const proc = {argv:[process.execPath,name,file],stdout:{write(text) {
    if (out!==undefined || typeof text!=='string') throw Error('output');
    out = text;
  }}};
  kernels.get(name)(localRequire,proc);
  if (out===undefined) throw Error('missing result');
  process.stdout.write(JSON.stringify([id,out])+'\n');
});
