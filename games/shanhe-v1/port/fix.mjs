// 一直重跑到不再變：每一步記下讀了哪些檔，讀的都沒變就跳過。用法：node fix.mjs 翻好的檔 資料夾 [最多幾輪]   結果寫回同一個資料夾
import fs from 'node:fs';import path from 'node:path';import crypto from 'node:crypto';
const [mods,dir,max='12']=process.argv.slice(2);const {files}=await import('./chain.mjs');
const H=x=>crypto.createHash('md5').update(typeof x==='string'?x:JSON.stringify(x)).digest('hex').slice(0,12);
class Fs extends Map{constructor(m){super(m);this.r=new Set()}get(k){this.r?.add(k);return super.get(k)}has(k){this.r?.add(k);return super.has(k)}}
const F=new Fs(files(dir)),sig=new Map(),h=new Map(),hs=k=>{if(!Map.prototype.has.call(F,k))return'-';if(!h.has(k))h.set(k,H(Map.prototype.get.call(F,k)));return h.get(k)};
const steps=PIPE.ORDER.filter(s=>s!=='haz');let quiet=0;
for(let r=1;r<=+max;r++){let ch=0;for(const s of steps){const old=sig.get(s);if(old&&old.every(([k,v])=>hs(k)===v)){continue}
  const was=PIPE.STEPS[s][2].map(hs);F.r=new Set();const t=Date.now();PIPE.step(s,F,{set:{}},MODS,globalThis);const out=PIPE.STEPS[s][2];F.r.delete('rules.json');
  const rd=[...F.r];for(const f of out)h.delete(f);const now=out.map(hs),d=out.filter((f,i)=>now[i]!==was[i]);ch+=d.length;
  sig.set(s,rd.map(k=>[k,hs(k)]));console.log('第',r,'輪',s,((Date.now()-t)/1000).toFixed(1)+' 秒',d.length?'變了：'+d.join(' '):'沒變');}
 for(const s of steps)for(const f of PIPE.STEPS[s][2])fs.writeFileSync(path.join(dir,f),JSON.stringify(Map.prototype.get.call(F,f)));
 if(!ch){console.log('穩定了，共',r,'輪');break}}
