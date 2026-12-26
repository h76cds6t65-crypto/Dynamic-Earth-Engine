// disaster.py 的快版：用網頁那份機制跑，寫出一樣的檔（Python 版跑一次要好幾分鐘）。用法：PAGE=資料夾/ [CTRL=1] node disaster.mjs
import fs from 'node:fs';import path from 'node:path';import vm from 'node:vm';import {fileURLToPath} from 'node:url';
const D=path.dirname(fileURLToPath(import.meta.url))+'/',P=process.env.PAGE||D+'../page/',at=(...a)=>a.find(p=>fs.existsSync(p)),run=f=>vm.runInThisContext(fs.readFileSync(f,'utf8'),{filename:path.basename(f)}),rd=f=>JSON.parse(fs.readFileSync(f,'utf8')),wr=(f,x)=>fs.writeFileSync(f,JSON.stringify(x));
globalThis.window=globalThis;for(const f of['haz_rules.js','haz_tech.js','haz_engine.js'])run(at(D+f,D+'../page/'+f));
const PIPE=vm.runInThisContext(fs.readFileSync(at(D+'../port/pipe.js',D+'../page/pipe.js'),'utf8')+'\n;PIPE',{filename:'pipe.js'});
const F=new Map(['haz_world.json','history.json','disaster.json','tech.json'].map(f=>[f,fs.existsSync(P+f)?rd(P+f):null])),ctl=D+'disaster_control.json',cmp=D+'tech_compare.json';
if(process.env.CTRL){const W=new HazEngine.World(F.get('haz_world.json')),calm=Object.fromEntries(['quake','erupt','storm','flood','drought','plague','solar'].map(k=>[k,0])),o={};
 for(const[k,c]of Object.entries({noguard:{off:['guard']},nochain:{off:['chain']},nostate:{off:['state']},calm:{dial:calm,off:['cast']}})){const S=new HazEngine.Run(W,c).run().stat;o[k]={era:S.era,life:S.life,n:S.n,now:S.now,why:S.why};console.log(k)}
 fs.writeFileSync(ctl,JSON.stringify(o))}
F.get('disaster.json').stat.ctrl=fs.existsSync(ctl)?rd(ctl):{};F.set('tech.json',{cmp:fs.existsSync(cmp)?rd(cmp):null});
PIPE.step('haz',F,{set:{}},null,globalThis);
for(const f of['disaster.json','tech.json','history.json'])wr(P+f,F.get(f));for(const f of['tech_first.json','tech_years.json'])wr(D+f,F.get(f));
const t=F.get('tech.json'),T=HazTech;console.log('天下的事',t.world.filter(w=>w[2]).map(w=>[w[0],T.NODES[T.KEYS[w[1]]].name,['初','失傳','復得'][w[2]],w[4]].join(' ')).join('；'),'縣裡忘掉',t.lost.reduce((a,b)=>a+b,0));
