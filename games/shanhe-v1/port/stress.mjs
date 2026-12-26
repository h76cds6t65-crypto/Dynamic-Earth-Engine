// 把數字隨機推到兩端，看重算會不會壞掉。用法：node stress.mjs 翻好的檔 資料夾 dials.json 步驟,步驟 起 迄   每一輪各組數字有一半的機會被推到最低或最高
import fs from 'node:fs';
const [mods,dir,dj,steps,a,b]=process.argv.slice(2);const {files}=await import('./chain.mjs');const J=JSON.parse(fs.readFileSync(dj)),F0=files(dir);
const bad=(x,p,o)=>{if(o.length>4)return o;if(typeof x==='number'){if(!Number.isFinite(x))o.push(p)}else if(x===undefined)o.push(p+' 空的');else if(x&&typeof x==='object')for(const k in x)bad(x[k],p+'/'+k,o);return o};
const fix=(S,D)=>{const v=k=>S[k]??D[k][3];for(const p of J.rise){const L=J.dials.filter(d=>d[0].startsWith(p+'.')).map(d=>d[0]);for(let i=1;i<L.length;i++)if(v(L[i-1])>v(L[i]))for(const k of L)delete S[k]}for(const[x,y]of J.less)if(v(x)>=v(y)){delete S[x];delete S[y]}return S};
const D=Object.fromEntries(J.dials.map(d=>[d[0],d]));
for(const s of steps.split(','))for(let r=+a;r<=+b;r++){let h=r*7919+s.length*31+s.charCodeAt(0);const u=()=>(h=(Math.imul(h,1103515245)+12345)&0x7fffffff)/0x7fffffff,S={};
 const pr=r%3===0?.12:.5;for(const d of J.dials)if(PIPE.STEPS[s][3].includes(d[0].split('.')[0])&&u()<pr){const v=u()<.5?d[4]:d[5];if(v!==d[3])S[d[0]]=v}fix(S,D);
 const F=new Map(F0),t=Date.now();let m='好';try{PIPE.step(s,F,{set:S},MODS,globalThis);const o=[];for(const f of PIPE.STEPS[s][2])bad(F.get(f),f,o);if(o.length)m='壞值 '+o.join(' ');JSON.stringify([...PIPE.STEPS[s][2]].map(f=>F.get(f)));PIPE.brief(F,HazTech)}catch(e){m='錯誤 '+e.message+' '+(e.stack||'').split('\n').slice(1,4).map(x=>x.trim()).join(' < ');fs.appendFileSync('stress_bad.jsonl',JSON.stringify({s,r,S})+'\n')}
 console.log(s,r,Object.keys(S).length,'個',((Date.now()-t)/1000).toFixed(0)+'s',m.slice(0,330))}
