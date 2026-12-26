// 網頁版和 Python 版的天災機制比對：同一個小世界、七組數字，結果的 SHA-256 要一樣。用法：node check_engine.mjs（haz_rules.js、haz_engine.js 在同一個資料夾或 ../page/）
import fs from 'fs';import vm from 'vm';import path from 'path';import crypto from 'crypto';import {fileURLToPath} from 'url';
const D=path.dirname(fileURLToPath(import.meta.url))+'/',rd=f=>fs.readFileSync([D+f,D+'../page/'+f,D+'../tests/'+f].find(p=>fs.existsSync(p)),'utf8');for(const f of['haz_rules.js','haz_tech.js','haz_engine.js'])vm.runInThisContext(rd(f));
const W=JSON.parse(rd('disaster_mini_world.json')),V=JSON.parse(rd('disaster_vectors.json')),C=JSON.parse(rd('disaster_configs.json'));const w=new HazEngine.World(W);let bad=0;
C.forEach((c,i)=>{const h=crypto.createHash('sha256').update(JSON.stringify(new HazEngine.Run(w,c).run())).digest('hex');if(h!==V[i])bad++;console.log(i,h===V[i]?'相同':'不同',JSON.stringify(c).slice(0,80))});process.exit(bad?1:0);
