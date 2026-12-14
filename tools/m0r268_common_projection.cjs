'use strict'
const {check}=require('./m0r268_audit.cjs')
const {abrupt,sum}=require('./m0r268_coast.cjs')
const {pulses}=require('./m0r268_pulses.cjs')
const enc=x=>JSON.stringify(x,(_k,v)=>typeof v==='bigint'?String(v):v instanceof Set?[...v]:v)
function project(fine,coarse,index=true){
 const fw=fine.geom.width,cw=coarse.geom.width,n=coarse.geom.size
 check(fw===2*cw,'ratio')
 const map=Array.from({length:fine.geom.size},(_,i)=>Math.floor(Math.floor(i/fw)/2)*cw+Math.floor(i%fw/2))
 let checks=0,internal=0,cross=0,opposed=0
 const frames=fine.frames.map(fr=>{
  const before=Array(n).fill(0n),after=Array(n).fill(0n),sc=Array(n).fill(0),pc=Array(n).fill(0)
  function add(i,j){before[j]+=fr.before[i];after[j]+=fr.after[i];sc[j]+=Number(fr.sea.has(i));pc[j]+=Number(fr.postsea.has(i))}
  if(index){for(let i=0;i<map.length;i++)add(i,map[i])}
  else{for(let j=0;j<n;j++)for(let i=0;i<map.length;i++)if(map[i]===j)add(i,j)}
  const sea=new Set(),postsea=new Set(),d=new Map()
  for(let j=0;j<n;j++){check([0,4].includes(sc[j])&&[0,4].includes(pc[j]),'mixed sea parent');if(sc[j])sea.add(j);if(pc[j])postsea.add(j)}
  for(const [a,b,q] of fr.edges){const i=map[a],j=map[b];if(i===j){internal++;continue}cross++;const k=i*n+j;d.set(k,(d.get(k)||0n)+q)}
  const edges=[...d].sort((a,b)=>a[0]-b[0]).map(([k,q])=>[Math.floor(k/n),k%n,q])
  const delta=Array(n).fill(0n),drain=Array(n).fill(0n)
  for(const [i,j,q] of edges){if(i<j&&d.has(j*n+i))opposed++;check(q>0n,'positive flux');if(!sea.has(i)){delta[i]-=q;drain[i]+=q}if(!sea.has(j))delta[j]+=q}
  for(let i=0;i<n;i++){check(before[i]>=0n&&after[i]>=0n,'stock');if(!sea.has(i)){check(drain[i]<=before[i]&&before[i]+delta[i]===after[i],'water continuity');checks++}else check(before[i]===after[i],'sea reservoir')}
  return {before,after,sea,postsea,edges}
 })
 return {run:{f:coarse.f,geom:coarse.geom,frames},checks,internal,cross,opposed}
}
function uniform(frames){
 let stock=null,inputs=0n,outputs=0n,checks=0,dry=0,wet=0,reset=0,newLand=0
 for(const f of frames){
  if(!stock)stock=Array(f.before.length).fill(0n)
  for(let i=0;i<stock.length;i++){const t=f.sea.has(i)?0n:f.before[i],d=t-stock[i];if(d>=0n)inputs+=d;else outputs-=d;stock[i]=t}
  check(sum(stock)+outputs===inputs,'opening ledger')
  const next=stock.slice(),drain=stock.map(()=>0n)
  for(const [i,j,q] of f.edges){if(!f.sea.has(i)){check(f.before[i]>0n,'dry donor');drain[i]+=q;next[i]-=q}else if(!f.sea.has(j))inputs+=q;if(!f.sea.has(j))next[j]+=q;else if(!f.sea.has(i))outputs+=q}
  for(let i=0;i<stock.length;i++){
   check(drain[i]<=f.before[i]&&next[i]>=0n&&next[i]===(f.sea.has(i)?0n:f.after[i]),'unit concentration')
   checks++
   if(!f.sea.has(i)&&f.before[i]>0n&&!f.after[i])dry++
   if(!f.sea.has(i)&&!f.before[i]&&f.after[i]>0n)wet++
   if(!f.sea.has(i)&&f.postsea.has(i)){outputs+=next[i];next[i]=0n;reset++}
   if(f.sea.has(i)&&!f.postsea.has(i))newLand++
  }
  stock=next;check(sum(stock)+outputs===inputs,'closing ledger')
 }
 return {checks,dry,wet,reset,newLand,inputs:String(inputs),outputs:String(outputs),final:String(sum(stock))}
}
function controls(){
 const F=(b,a,s,p,e)=>({before:b.map(BigInt),after:a.map(BigInt),sea:new Set(s),postsea:new Set(p),edges:e.map(([i,j,q])=>[i,j,BigInt(q)])})
 const u=uniform([F([10,0,10],[0,10,10],[2],[1],[[0,1,10]]),F([0,20,10],[5,20,10],[1],[1],[[1,0,5]])])
 check(u.dry===1&&u.wet===2&&u.reset===1&&u.newLand===1,'synthetic coverage')
 let rejected=0
 for(const x of [F([0,1],[0,1],[],[],[[0,1,1]]),F([2,0],[2,0],[],[],[[0,1,1]])]){try{uniform([x])}catch(e){rejected++}}
 check(rejected===2,'negative controls');return {u,rejected}
}
function science(sha,ref){
 const c=abrupt(2,sha),f=abrupt(4,sha)
 for(const [r,p] of [[c,ref.coast[1]],[f,ref.coast[2]]])for(const k of Object.keys(p))check(r.report[k]===p[k],'pin '+k)
 const a=project(f,c),b=project(f,c,false);check(enc(a)===enc(b),'projection equivalence')
 const ca=pulses(c,true).output,fa=pulses(f,true).output,pa=pulses(a.run,true).output
 check(enc(pa)===enc(pulses(a.run,false).output),'sparse equality')
 const keys=Object.keys(ca.sources);check(keys.length===22&&enc(keys)===enc(Object.keys(fa.sources))&&enc(keys)===enc(Object.keys(pa.sources)),'source support')
 const u=[uniform(f.frames),uniform(a.run.frames)]
 for(const k of ['inputs','outputs','final'])check(u[0][k]===u[1][k],'unit support '+k)
 return {original:[c.report,f.report],projection:{checks:a.checks,internal:a.internal,cross:a.cross,opposed:a.opposed,frames:a.run.frames.length},uniform:u,controls:controls(),passive:{coarse_ng:ca.export_ng,fine_ng:fa.export_ng,projected_ng:pa.export_ng,sources:keys.map(k=>({id:k,coarse:ca.sources[k].export_ng,fine:fa.sources[k].export_ng,projected:pa.sources[k].export_ng}))}}
}
function cost(sha,now){
 const f=abrupt(4,sha),c=abrupt(2,sha),pairs=[]
 for(let k=0;k<5;k++){const t={},o={};for(const flag of k%2?[true,false]:[false,true]){const start=now();for(let j=0;j<3;j++)o[flag]=project(f,c,flag);t[flag]=now()-start}check(enc(o.true)===enc(o.false),'cost equality');pairs.push([t.false,t.true])}
 return {pairs_ms:pairs,projections_per_sample:3,median_ratio:pairs.map(([a,b])=>b/a).sort((a,b)=>a-b)[2],wins:pairs.filter(([a,b])=>b<a).length,memory:'NOT_RUN'}
}
if(require.main===module){const fs=require('node:fs'),crypto=require('node:crypto'),sha=s=>crypto.createHash('sha256').update(s).digest('hex');console.log(JSON.stringify(process.argv.includes('--cost')?cost(sha,()=>Number(process.hrtime.bigint())/1e6):science(sha,JSON.parse(fs.readFileSync('validation/m0r268_science.json','utf8'))),null,2))}
module.exports={science,cost,project,uniform,controls}
