'use strict'
const K=5,zero=()=>Array(K).fill(0),ok=(x,m)=>{if(!x)throw Error(m)},same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
const safe=x=>Number.isSafeInteger(x)&&x>=0,sum=a=>{const n=a.reduce((x,y)=>x+y,0);ok(safe(n),'sum overflow');return n}
function state(A,S,tick=0){
 ok(A.length>0&&S.length===A.length&&safe(tick),'shape')
 ok([...A,...S].every(a=>a.length===K&&a.every(safe)),'stock')
 return {A:A.map(a=>a.slice()),S:S.map(a=>a.slice()),tick}
}
function allocate(stock,rows,reference=false){
 const demand=sum(rows.map(r=>r.w))
 if(demand<=stock)return rows.map(r=>r.w)
 const products=rows.map(r=>r.w*stock);ok(products.every(safe),'product overflow')
 const q=products.map(v=>Math.floor(v/demand)),rem=products.map(v=>v%demand)
 let left=stock-sum(q)
 if(reference){
  const used=new Set()
  while(left--){let best=-1;for(let i=0;i<rows.length;i++)if(!used.has(i)&&(best<0||rem[i]>rem[best]||rem[i]===rem[best]&&rows[i].id<rows[best].id))best=i
   ok(best>=0,'remainder');q[best]++;used.add(best)}
 }else{
  const order=rows.map((_,i)=>i).sort((a,b)=>rem[b]-rem[a]||rows[a].id-rows[b].id)
  for(let j=0;j<left;j++)q[order[j]]++
 }
 ok(sum(q)===stock&&q.every((x,i)=>x<=rows[i].w),'allocation')
 return q
}
function totals(A,S,E){return Array.from({length:K},(_,k)=>sum([...A.map(a=>a[k]),...S.map(s=>s[k]),E[k]]))}
function step(s,requests,indexed){
 const {A,S,tick}=state(s.A,s.S,s.tick),N=A.length,seen=new Set(),groups=Array.from({length:N*2*K},()=>[]),rows=requests.slice().sort((a,b)=>a.id-b.id)
 const key=r=>(r.a*2+(r.kind==='D'?1:0))*K+r.k
 for(const r of rows){
  ok(safe(r.id)&&!seen.has(r.id)&&r.tick===tick&&safe(r.a)&&r.a<N&&safe(r.k)&&r.k<K&&safe(r.w)&&r.w>0&&['E','D','B'].includes(r.kind),'request')
  ok(r.kind==='B'?Number.isSafeInteger(r.b)&&r.b>=-1&&r.b<N&&r.b!==r.a:r.b===r.a,'destination')
  seen.add(r.id);if(indexed)groups[key(r)].push(r)
 }
 const remainA=A.map(a=>a.slice()),remainS=S.map(s=>s.slice()),addA=A.map(zero),addS=S.map(zero),E=zero(),receipts=[];let limited=0,competition=0,inspections=0
 for(let a=0;a<N;a++)for(let p=0;p<2;p++)for(let k=0;k<K;k++){
  const id=(a*2+p)*K+k
  const r=indexed?groups[id]:rows.filter(x=>key(x)===id)
  inspections+=indexed?r.length:rows.length
  const stock=(p?S:A)[a][k],demand=sum(r.map(x=>x.w)),q=allocate(stock,r,!indexed)
  if(!p&&demand>stock&&r.some(x=>x.kind==='E')&&r.some(x=>x.kind==='B'))competition++
  r.forEach((x,i)=>{
   const w=q[i],rem=p?remainS:remainA;ok(w<=rem[a][k],'opening overdraw');rem[a][k]-=w
   if(x.kind==='E')addS[a][k]+=w
   else if(x.kind==='D')addA[a][k]+=w
   else if(x.b<0)E[k]+=w
   else addA[x.b][k]+=w
   limited+=w<x.w
   receipts.push({...x,paid:w})
  })
 }
 const out=state(remainA.map((r,i)=>r.map((v,k)=>sum([v,addA[i][k]]))),remainS.map((r,i)=>r.map((v,k)=>sum([v,addS[i][k]]))),tick+1)
 ok(same(totals(A,S,zero()),totals(out.A,out.S,E)),'mass ledger')
 return {out,E,receipts:receipts.sort((a,b)=>a.id-b.id),limited,competition,inspections}
}
function req(id,a,k,kind,w,b=a,tick=0){return {id,a,k,kind,w,b,tick}}
function compare(a,b){const {inspections:x,...u}=a,{inspections:y,...v}=b;ok(same(u,v),'indexed mismatch')}
function controls(){
 let small=0
 for(let stock=0;stock<=12;stock++)for(let a=1;a<=6;a++)for(let b=1;b<=6;b++)for(let c=1;c<=4;c++){
  const r=[{id:4,w:a},{id:1,w:b},{id:7,w:c}];ok(same(allocate(stock,r),allocate(stock,r,true)),'small allocation');small++
 }
 const z=zero(),s=state([[10,0,0,0,0],z,z],[z,z,z]),before=JSON.stringify(s)
 const r=step(s,[req(0,0,0,'E',8),req(1,0,0,'B',8,1),req(2,0,0,'D',5),req(3,1,0,'B',9,2)],true)
 ok(same(r.receipts.map(x=>x.paid),[5,5,0,0])&&r.out.A[1][0]===5&&r.out.S[0][0]===5,'competing hand case')
 ok(same(allocate(1,[{id:9,w:1},{id:2,w:1}]),[0,1]),'tie')
 const exportCase=step(s,[req(0,0,0,'B',20,-1)],true);ok(exportCase.E[0]===10,'export')
 let rejects=0
 for(const q of [[req(0,0,0,'E',1),req(0,0,0,'D',1)],[req(0,0,0,'E',1,0,1)],[req(0,0,5,'E',1)],[req(0,0,0,'E',-1)],[req(0,0,0,'B',1,0)]]){
  let hit=false;try{step(s,q,true)}catch(e){hit=true}ok(hit,'negative control');rejects++
 }
 ok(JSON.stringify(s)===before,'immutable')
 return {small,rejects,hand:r.receipts,export:exportCase.E}
}
function history(N,seed,indexed){
 let v=seed;const rng=m=>{v=(Math.imul(v,1664525)+1013904223)>>>0;return(v>>>8)%m}
 let s=state(Array.from({length:N},()=>Array.from({length:K},()=>rng(21))),Array.from({length:N},()=>Array.from({length:K},()=>rng(11))))
 const initial=totals(s.A,s.S,zero());let exports=zero(),limited=0,competition=0,inspections=0,count=0,trace=[]
 for(let t=0;t<20;t++){
  const before=JSON.stringify(s),requests=[];let id=0
  for(let a=0;a<N;a++)for(let k=0;k<K;k++){
   const e=rng(13),d=rng(9),b=rng(17)
   if(e)requests.push(req(id++,a,k,'E',e,a,t))
   if(d)requests.push(req(id++,a,k,'D',d,a,t))
   const dest=a===N-1?-1:a+1
   if(b)requests.push(req(id++,a,k,'B',b,dest,t))
  }
  const q=step(s,requests,indexed)
  if(t===0)ok(same(q,step(s,requests.slice().reverse(),indexed)),'permutation')
  ok(JSON.stringify(s)===before,'input mutated')
  s=q.out;exports=exports.map((v,k)=>sum([v,q.E[k]]));ok(same(totals(s.A,s.S,exports),initial),'cumulative ledger')
  limited+=q.limited;competition+=q.competition;count+=q.receipts.length;inspections+=q.inspections
  trace.push({s,receipts:q.receipts,exports})
 }
 return {N,seed,limited,competition,inspections,count,exports,trace}
}
function science(){
 const rows=[];let limited=0,competition=0,count=0,work=[0,0],exports=zero()
 for(const N of [32,64,128])for(let i=0;i<8;i++){
  const a=history(N,17+31*i,false),b=history(N,17+31*i,true)
  compare(a,b)
  const {trace,inspections,...s}=a;rows.push({...s,final:trace.at(-1).s});limited+=a.limited;competition+=a.competition;count+=a.count;work[0]+=a.inspections;work[1]+=b.inspections;exports=exports.map((v,k)=>v+a.exports[k])
 }
 return {rows,limited,competition,count,work,exports,controls:controls()}
}
function benchmark(now){
 const pairs=[]
 for(let i=0;i<5;i++){const t=[],r=[];for(const j of i%2?[1,0]:[0,1]){const start=now();r[j]=history(128,48,!!j);t[j]=now()-start}compare(r[0],r[1]);pairs.push(t)}
 return {pairs,ratio:pairs.map(([a,b])=>b/a).sort((a,b)=>a-b)[2],wins:pairs.filter(([a,b])=>b<a).length,memory:'NOT_RUN'}
}
if(require.main===module)console.log(JSON.stringify(process.argv.includes('--cost')?benchmark(()=>Number(process.hrtime.bigint())/1e6):science()))
module.exports={science,benchmark}
