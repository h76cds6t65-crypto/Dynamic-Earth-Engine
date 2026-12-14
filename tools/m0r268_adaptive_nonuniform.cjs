'use strict'
const ok=(x,m)=>{if(!x)throw Error(m)}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
const sum=a=>a.reduce((s,x)=>s+x,0)
const safe=Number.isSafeInteger
// Each patch stores [water, signed momentum, tracer, solid]. No independent coarse stock.
function validate(v){ok(v.length===4&&v.every(safe)&&v[0]>=0&&v[2]>=0&&v[2]<=v[0]&&v[3]>=0&&(v[0]>0||(v[1]===0&&v[2]===0)),'stock')}
function layout(labels,groups){
 let next=0
 for(const [a,b] of groups){
  const w=b-a;ok(a===next&&[1,2,4,8].includes(w)&&a%w===0&&b<=labels.length,'layout')
  ok(labels.slice(a,b).every(v=>v===labels[a]),'compartment merge');next=b
 }
 ok(next===labels.length,'coverage')
}
function state(labels,groups,patches,tick){
 layout(labels,groups);ok(safe(tick)&&tick>=0&&patches.length===labels.length,'state shape')
 patches.forEach(validate)
 return {tick,owners:groups.map(([a,b])=>({a,b,p:patches.slice(a,b).map(v=>v.slice())}))}
}
function flat(labels,S,indexed){
 const groups=S.owners.map(o=>[o.a,o.b]);layout(labels,groups)
 ok(safe(S.tick)&&S.tick>=0,'tick')
 for(const o of S.owners)ok(o.p.length===o.b-o.a,'payload')
 const p=indexed?S.owners.flatMap(o=>o.p):labels.map((_,i)=>{const o=S.owners.find(o=>o.a<=i&&i<o.b);return o.p[i-o.a]})
 p.forEach(validate);return p
}
function totals(labels,p){
 const m=new Map()
 p.forEach((v,i)=>{const l=labels[i];if(!m.has(l))m.set(l,[0,0,0,0]);const t=m.get(l);v.forEach((x,k)=>t[k]+=x)})
 return [...m].sort((a,b)=>a[0]-b[0])
}
function remap(labels,S,target,indexed){
 const p=flat(labels,S,indexed),out=state(labels,target,p,S.tick)
 ok(same(flat(labels,out,indexed),p),'remap patch identity')
 return out
}
// Integer largest remainder across outgoing demands plus retained stock.
// Stable order is ascending destination; retained slot is last. Exact safe integer products.
function divide(total,weights,W){
 if(W===0){ok(total===0&&sum(weights)===0,'dry allocation');return weights.map(()=>0)}
 const a=Math.abs(total),products=weights.map(w=>a*w);ok(products.every(safe),'allocation overflow')
 const q=products.map(x=>Math.floor(x/W)),r=products.map(x=>x%W)
 const left=a-sum(q),order=r.map((_,i)=>i).sort((i,j)=>r[j]-r[i]||i-j)
 ok(left>=0&&left<=q.length,'remainder')
 for(let j=0;j<left;j++)q[order[j]]++
 return q.map(x=>total<0?-x:x)
}
function transfers(labels,S,requests,indexed){
 const p=flat(labels,S,indexed),N=p.length,seen=new Set(),groups=Array.from({length:N},()=>[])
 for(const r of requests){
  const [tick,a,b,w]=r
  ok(tick===S.tick&&safe(a)&&safe(b)&&safe(w)&&w>0&&a>=0&&b>=0&&a<N&&b<N&&Math.abs(a-b)===1&&labels[a]===labels[b],'request')
  const id=Math.min(a,b);ok(!seen.has(id),'duplicate face');seen.add(id)
  if(indexed)groups[a].push([b,w])
 }
 const out=p.map(v=>v.slice()),receipts=[]
 for(let a=0;a<N;a++){
  const rows=(indexed?groups[a]:requests.filter(r=>r[1]===a).map(r=>[r[2],r[3]])).sort((x,y)=>x[0]-y[0])
  const [W,P,M]=p[a],sent=sum(rows.map(r=>r[1]));ok(sent<=W,'opening overdraw')
  if(!rows.length)continue
  const weights=[...rows.map(r=>r[1]),W-sent],mom=divide(P,weights,W),tr=divide(M,weights,W)
  rows.forEach(([b,w],i)=>{
   const v=[w,mom[i],tr[i]]
   for(let k=0;k<3;k++){out[a][k]-=v[k];out[b][k]+=v[k]}
   receipts.push([S.tick,a,b,...v])
  })
 }
 out.forEach(validate);ok(same(totals(labels,p),totals(labels,out)),'compartment ledger')
 return {S:state(labels,S.owners.map(o=>[o.a,o.b]),out,S.tick+1),receipts}
}
function rng(seed){let s=seed;return m=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return (s>>>8)%m}}
function target(labels,r){
 const g=[];let a=0
 while(a<labels.length){
  const widths=[1,2,4,8].filter(w=>a%w===0&&a+w<=labels.length&&labels.slice(a,a+w).every(l=>l===labels[a]))
  const w=widths[r(widths.length)];g.push([a,a+w]);a+=w
 }
 return g
}
function history(N,seed,indexed,uniform){
 const r=rng(seed),labels=Array.from({length:N},(_,i)=>Math.floor(i/8))
 const initial=labels.map(()=>{const w=4*r(41);return [w,w?r(81)-40:0,uniform?w/4:r(w+1),r(100)]})
 let S=state(labels,labels.map((_,i)=>[i,i+1]),initial,0)
 let split=0,merge=0,changed=0,faces=0,checks=0,peak=0,min= N,rounding=0
 const trace=[]
 for(let t=0;t<24;t++){
  const g=target(labels,r),old=S.owners.map(o=>[o.a,o.b]),before=flat(labels,S,indexed)
  for(const [a,b] of old)if(g.some(([x,y])=>x>=a&&y<=b&&(x!==a||y!==b)))split++
  for(const [a,b] of g)if(old.some(([x,y])=>x>=a&&y<=b&&(x!==a||y!==b)))merge++
  changed+=!same(g,old);S=remap(labels,S,g,indexed);checks+=N
  peak=Math.max(peak,g.length);min=Math.min(min,g.length)
  const requests=[],available=before.map(v=>v[0])
  for(let i=0;i<N-1;i++)if(labels[i]===labels[i+1]){
   const a=r(2)?i:i+1,b=a===i?i+1:i
   const w=4*Math.min(Math.floor(available[a]/4),r(12))
   if(w){requests.push([t,a,b,w]);available[a]-=w;if(before[a][2]*w%before[a][0])rounding++}
  }
  const z=transfers(labels,S,requests,indexed);S=z.S;faces+=z.receipts.length
  const after=flat(labels,S,indexed)
  ok(same(totals(labels,initial),totals(labels,after)),'history ledger')
  if(uniform)ok(after.every(v=>4*v[2]===v[0]),'uniform')
  checks+=N;trace.push({groups:g,receipts:z.receipts,patches:after})
 }
 return {N,seed,uniform,split,merge,changed,faces,checks,peak,min,rounding,trace}
}
function controls(){
 const l=[0,0,1,1],p=[[8,4,0,3],[8,-3,8,9],[0,0,0,2],[4,2,1,5]],fine=l.map((_,i)=>[i,i+1])
 const S=state(l,fine,p,0),coarse=remap(l,S,[[0,2],[2,4]],true)
 ok(same(flat(l,remap(l,coarse,fine,true),true),p),'roundtrip')
 const average=[4,4];ok(average[0]!==p[0][2]&&average[1]!==p[1][2],'uniform loses contrast')
 let rejects=0;const original=JSON.stringify(S)
 const reject=f=>{let hit=false;try{f()}catch(e){hit=true}ok(hit,'negative accepted');rejects++}
 reject(()=>remap(l,S,[[0,4]],true))
 reject(()=>remap(l,S,[[0,2],[1,2],[2,4]],true))
 reject(()=>remap(l,S,[[0,2]],true))
 reject(()=>remap(l,S,[[0,1],[1,3],[3,4]],true))
 reject(()=>state(l,fine,[[0,0,1,0],...p.slice(1)],0))
 reject(()=>transfers(l,S,[[0,1,2,4]],true))
 reject(()=>transfers(l,S,[[0,0,1,12]],true))
 reject(()=>transfers(l,S,[[0,0,1,4],[0,1,0,4]],true))
 reject(()=>transfers(l,S,[[1,0,1,4]],true))
 const labels=[0,0,0,0],v=[[8,4,4,0],[0,0,0,0],[4,-2,1,0],[0,0,0,0]],a=state(labels,fine,v,0)
 reject(()=>transfers(labels,a,[[0,0,1,8],[0,1,2,4]],true))
 const b=transfers(labels,a,[[0,0,1,8],[0,2,3,4]],true)
 ok(same(flat(labels,b.S,true),[[0,0,0,0],[8,4,4,0],[0,0,0,0],[4,-2,1,0]])&&JSON.stringify(S)===original,'drain/immutable')
 return {rejects,roundtrip:p,homogeneousAlternative:average,drain:flat(labels,b.S,true)}
}
function science(){
 const rows=[];let changed=0,split=0,merge=0,faces=0,checks=0,rounding=0
 for(const N of [32,64,128])for(let k=0;k<8;k++){
  const a=history(N,17+k*31,false,k%2===0),b=history(N,17+k*31,true,k%2===0)
  ok(same(a,b),'adaptive trace mismatch')
  const {trace,...s}=a;rows.push({...s,final:trace.at(-1)})
  changed+=s.changed;split+=s.split;merge+=s.merge;faces+=s.faces;checks+=s.checks;rounding+=s.rounding
 }
 return {rows,changed,split,merge,faces,checks,rounding,controls:controls(),passed:true}
}
function benchmark(now){
 const pairs=[]
 for(let i=0;i<5;i++){const t=[],v=[];for(const j of i%2?[1,0]:[0,1]){const start=now();for(let k=0;k<4;k++)v[j]=history(128,48,!!j,false);t[j]=now()-start}ok(same(v[0],v[1]),'cost equality');pairs.push(t)}
 return {pairs,medianRatio:pairs.map(([a,b])=>b/a).sort((a,b)=>a-b)[2],wins:pairs.filter(([a,b])=>b<a).length,memory:'NOT_RUN'}
}
if(require.main===module)console.log(JSON.stringify(process.argv.includes('--cost')?benchmark(()=>Number(process.hrtime.bigint())/1e6):science()))
module.exports={science,benchmark}
