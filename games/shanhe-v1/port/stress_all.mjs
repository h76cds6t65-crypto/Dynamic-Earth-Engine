// 每一組都隨機推到兩端，九步從頭跑到尾，看會不會壞。用法：node stress_all.mjs 翻好的檔 資料夾 dials.json 起 迄 [輸出資料夾]
import fs from 'node:fs';import path from 'node:path';
const [mods,dir,dj,a,b,out]=process.argv.slice(2);const {files}=await import('./chain.mjs');const J=JSON.parse(fs.readFileSync(dj)),F0=files(dir),D=Object.fromEntries(J.dials.map(d=>[d[0],d]));MODS.$keepMax=110;
const fix=S=>{const v=k=>S[k]??D[k][3];for(const p of J.rise){const L=J.dials.filter(d=>d[0].startsWith(p+'.')).map(d=>d[0]);for(let i=1;i<L.length;i++)if(v(L[i-1])>v(L[i]))for(const k of L)delete S[k]}for(const[x,y]of J.less)if(v(x)>=v(y)){delete S[x];delete S[y]}return S};
for(let r=+a;r<=+b;r++){let h=r*7919+17;const u=()=>(h=(Math.imul(h,1103515245)+12345)&0x7fffffff)/0x7fffffff,S={},pr=[.04,.15,.5][r%3];for(const d of J.dials)if(u()<pr){const v=u()<.5?d[4]:d[5];if(v!==d[3])S[d[0]]=v}fix(S);
 const F=new Map(F0),t=Date.now();let m='好',at='';for(const s of PIPE.ORDER)try{at=s;PIPE.step(s,F,{set:S},MODS,globalThis);JSON.stringify(PIPE.STEPS[s][2].map(f=>F.get(f)))}catch(e){m='錯誤 '+s+' '+e.message+' '+(e.stack||'').split('\n').slice(1,5).map(x=>x.trim()).join(' < ');break}
 try{if(m==='好')m+=' '+PIPE.brief(F,HazTech).map(x=>x[2]).join(' ')}catch(e){m='摘要錯 '+e.message}
 console.log(r,Object.keys(S).length,'個',((Date.now()-t)/1000).toFixed(0)+'s',m.slice(0,420));if(out||!m.startsWith('好')){fs.mkdirSync(out||'.',{recursive:true});fs.writeFileSync(path.join(out||'.','set'+r+'.json'),JSON.stringify({format:'rules-dials-v1',set:S}))}
 if(out&&m.startsWith('好')){const o=out+'/'+r;fs.mkdirSync(o,{recursive:true});for(const s of PIPE.ORDER)for(const f of PIPE.STEPS[s][2])fs.writeFileSync(path.join(o,f),JSON.stringify(F.get(f)))}}
