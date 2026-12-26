// 用翻好的 JS 跑幾步，和資料夾裡的檔比對。用法：node chain.mjs 翻好的檔 資料夾 步驟,步驟… [設定.json] [寫到哪個資料夾]
import fs from 'node:fs';import path from 'node:path';import vm from 'node:vm';import {fileURLToPath} from 'node:url';
const [mods,dir,steps,cf,out]=process.argv.slice(2),D=path.dirname(fileURLToPath(import.meta.url))+'/',W=D+'../';
const at=f=>[W+'haz/'+f,W+'page/'+f].find(p=>fs.existsSync(p)),run=f=>vm.runInThisContext(fs.readFileSync(f,'utf8'),{filename:path.basename(f)});
globalThis.window=globalThis;for(const f of ['climate_core.js','march_core.js','haz_rules.js','haz_tech.js','haz_engine.js'])run(at(f));
const S=fs.readFileSync(D+'pyrt.js','utf8')+'\n'+fs.readFileSync(mods,'utf8')+'\n'+fs.readFileSync(D+'pipe.js','utf8')+'\n;globalThis.PIPE=PIPE;globalThis.MODS=MODS;';vm.runInThisContext(S,{filename:'sim.js'});
if(process.env.KEEP)MODS.$keepMax=+process.env.KEEP;
export function files(dir){const F=new Map();for(const f of fs.readdirSync(dir))if(f.endsWith('.json'))F.set(f,JSON.parse(fs.readFileSync(path.join(dir,f),'utf8')));
 for(const f of['haz/base_tech.json','ledger/base_writing.json','haz/tech_years.json','haz/tech_first.json','haz/base_own.json','ledger/ledger_control.json','econ/econ_control.json','voice/turn_control.json','haz/disaster_control.json','cul/need.json']){const p=[W+f,W+'generators/'+path.basename(f)].find(p=>fs.existsSync(p));if(p&&!F.has(path.basename(f)))F.set(path.basename(f),JSON.parse(fs.readFileSync(p,'utf8')))}
 for(const f of['cul/hyde_pop.csv','cul/han_src/wikihan-ipa.tsv','cul/han_src/BaxterSagartOC2015-10-13.tsv']){const p=[W+f,W+'generators/'+f.slice(4)].find(p=>fs.existsSync(p));F.set(path.basename(f),fs.readFileSync(p,'utf8'))}return F}
export const diff=(a,b,p='',o=[])=>{if(o.length>6)return o;if(typeof a==='number'&&typeof b==='number'?a===b||Math.abs(a-b)<=1e-9*Math.max(1,Math.abs(a)):a===b)return o;if(a&&b&&typeof a==='object'&&typeof b==='object'){for(const k of new Set([...Object.keys(a),...Object.keys(b)]))diff(a[k],b[k],p+'/'+k,o);return o}o.push([p,JSON.stringify(a)?.slice(0,90),JSON.stringify(b)?.slice(0,90)]);return o};
if(process.argv[1]===fileURLToPath(import.meta.url)){
 const F=files(dir),F0=files(dir),cfg=cf&&cf!=='-'?JSON.parse(fs.readFileSync(cf,'utf8')):{set:{}};
 for(const s of(steps==='all'?PIPE.ORDER:steps.split(','))){const t=Date.now();PIPE.step(s,F,cfg,MODS,globalThis);const r=PIPE.STEPS[s][2].map(f=>{if(s==='haz'&&f==='history.json'&&(steps==='all'||steps.includes('ledger')))return f+' 等帳那一步補完再比';const d=diff(F.get(f),F0.get(f));return f+(d.length?' 不同 '+JSON.stringify(d.slice(0,3)):' 相同')});console.log(s,((Date.now()-t)/1000).toFixed(1)+' 秒',r.join(' | '),Math.round(process.memoryUsage().heapUsed/1e6)+' MB')}
 if(out){fs.mkdirSync(out,{recursive:true});for(const s of PIPE.ORDER)for(const f of PIPE.STEPS[s][2])fs.writeFileSync(path.join(out,f),JSON.stringify(F.get(f)));for(const f of['tech_first.json','tech_years.json'])fs.writeFileSync(path.join(out,f),JSON.stringify(F.get(f)))}}
