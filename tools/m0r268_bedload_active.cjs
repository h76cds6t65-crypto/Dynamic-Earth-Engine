'use strict'
const G=9.81,R=1.65,RHO=2650,D=[.063,.125,.25,.5,1].map(x=>x/1000),K=D.length
const ok=(x,m)=>{if(!x)throw Error(m)}
const sum=a=>a.reduce((x,y)=>x+y,0),same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
const nz=()=>Array(K).fill(0)
const valid=x=>Number.isFinite(x)&&x>=0
function capacity(tau,d,width){
 return RHO*width*3.97*Math.pow(Math.max(0,Math.abs(tau)/(1650*G*d)-.0495),1.5)*Math.sqrt(R*G*d**3)
}
function state(A,B,target,tick=0){
 ok(A.length>0&&A.length===B.length&&A.length===target.length&&Number.isSafeInteger(tick)&&tick>=0,'state')
 ok([...A,...B].every(a=>a.length===K&&a.every(valid))&&target.every(valid),'stock')
 return {A:A.map(a=>a.slice()),B:B.map(a=>a.slice()),target:target.slice(),tick}
}
function total(s,e=nz()){
 return D.map((_,k)=>sum(s.A.map((a,i)=>a[k]+s.B[i][k]))+e[k])
}
function step(s,faces,dt,indexed){
 const {A,B,target,tick}=s,N=A.length
 state(A,B,target,tick);ok(valid(dt)&&dt>0,'dt')
 const seen=new Set(),rows=[],by=Array.from({length:N},()=>[]),mass=A.map(sum)
 let capCalls=0
 for(const f of faces.slice().sort((a,b)=>a.id-b.id)){
  const {id,i,j,tau,width,epoch}=f
  ok(Number.isSafeInteger(id)&&!seen.has(id)&&epoch===tick&&Number.isSafeInteger(i)&&i>=0&&i<N&&Number.isSafeInteger(j)&&j>=-1&&j<N&&i!==j&&Number.isFinite(tau)&&valid(width)&&width>0&&(j>=0||tau>=0),'face')
  seen.add(id);const a=tau>=0?i:j,b=tau>=0?j:i
  const req=D.map((d,k)=>{capCalls++;return mass[a]?dt*capacity(tau,d,width)*(A[a][k]/mass[a]):0})
  const row={id,a,b,req};rows.push(row);if(indexed)by[a].push(row)
 }
 const remaining=A.map(a=>a.slice()),incoming=A.map(()=>nz()),sub=B.map(a=>a.slice()),exported=nz(),receipts=[],limits=[]
 for(let a=0;a<N;a++){
  const r=indexed?by[a]:rows.filter(x=>x.a===a)
  const requested=D.map((_,k)=>sum(r.map(x=>x.req[k])))
  const f=requested.map((x,k)=>x>A[a][k]?A[a][k]/x:1)
  const spent=nz()
  for(const x of r){
   const m=x.req.map((v,k)=>Math.min(v*f[k],remaining[a][k]))
   for(let k=0;k<K;k++){spent[k]+=m[k];remaining[a][k]-=m[k];if(x.b>=0)incoming[x.b][k]+=m[k];else exported[k]+=m[k]}
   receipts.push({id:x.id,a,b:x.b,m})
  }
  for(let k=0;k<K;k++){ok(spent[k]<=A[a][k]+1e-12&&remaining[a][k]>=0,'opening stock')}
  limits.push(f.filter(x=>x<1).length)
 }
 // Sync-only mixing; no second spending of received or replenished stock.
 const next=remaining.map((a,i)=>a.map((v,k)=>v+incoming[i][k]))
 let fill=0,bury=0
 for(let i=0;i<N;i++){
  const m=sum(next[i]),b=sum(sub[i]),delta=target[i]-m
  if(delta>0&&b>0){
   const f=Math.min(1,delta/b)
   for(let k=0;k<K;k++){const x=sub[i][k]*f;sub[i][k]-=x;next[i][k]+=x;fill+=x}
  }else if(delta<0&&m>0){
   const f=Math.min(1,-delta/m)
   for(let k=0;k<K;k++){const x=next[i][k]*f;next[i][k]-=x;sub[i][k]+=x;bury+=x}
  }
  ok(Math.abs(sum(next[i])-Math.min(target[i],sum(next[i])+sum(sub[i])))<=1e-9*Math.max(1,target[i]),'active target')
 }
 const S=state(next,sub,target,tick+1),before=total(s),after=total(S,exported)
 const residual=Math.max(...before.map((x,k)=>Math.abs(x-after[k])/Math.max(1,x)))
 ok(residual<=1e-9,'class ledger')
 return {S,exported,receipts:receipts.sort((a,b)=>a.id-b.id),limits:sum(limits),fill,bury,residual,capCalls}
}
function face(id,i,j,tau,epoch=0,width=1){return {id,i,j,tau,epoch,width}}
function single(k,v){return D.map((_,j)=>j===k?v:0)}
function controls(){
 const tau=2,k=4,rate=capacity(tau,D[k],1),stock=rate*2.5
 let s=state([single(k,stock)],[nz()],[stock]),ex=0
 for(let i=0;i<8;i++){const a=step(s,[face(0,0,-1,tau,i)],.5,true);s=a.S;ex+=a.exported[k];ok(Math.abs(ex-Math.min(stock,rate*(i+1)*.5))<1e-10,'analytic depletion')}
 const u=state(Array.from({length:4},()=>[1,1,1,1,1]),Array.from({length:4},nz),Array(4).fill(5))
 const ring=[0,1,2,3].map(i=>face(i,i,(i+1)%4,2));const eq=step(u,ring,.01,true);ok(eq.S.A.every(a=>a.every(x=>Math.abs(x-1)<1e-12)),'periodic')
 const t=1650*G*D[4]*.0495;ok(capacity(t,D[4],1)<=1e-15&&capacity(t*.5,D[4],1)===0,'threshold')
 const sort=step(state([[1,0,0,0,1]],[nz()],[2]),[face(0,0,-1,t*.5)],.1,true)
 ok(sort.exported[0]>0&&sort.exported[4]===0&&sort.S.A[0][4]===1,'sorting')
 const fill=step(state([single(4,0)],[single(3,2)],[1]),[],1,true);ok(fill.S.A[0][3]===1&&fill.S.B[0][3]===1,'fill')
 const bury=step(state([single(4,2)],[nz()],[1]),[],1,true);ok(bury.S.A[0][4]===1&&bury.S.B[0][4]===1,'bury')
 const multi=state([single(4,.001),nz(),nz()],[single(4,1),nz(),nz()],[.001,1,1])
 const r=step(multi,[face(0,0,1,100),face(1,0,2,100)],1,true)
 ok(Math.abs(r.receipts[0].m[4]-.0005)<1e-12&&Math.abs(r.receipts[1].m[4]-.0005)<1e-12&&r.limits===1,'multi limit')
 const credit=step(state([single(4,1),nz(),nz()],[nz(),nz(),nz()],[1,1,1]),[face(0,0,1,100),face(1,1,2,100)],1,true)
 ok(credit.receipts[1].m[4]===0,'incoming credit')
 const mirror=step(state([nz(),single(4,1)],[nz(),nz()],[1,1]),[face(0,0,1,-2)],.1,true)
 const direct=step(state([single(4,1),nz()],[nz(),nz()],[1,1]),[face(0,0,1,2)],.1,true)
 ok(same(mirror.S.A.reverse(),direct.S.A),'mirror')
 let rejects=0;const before=JSON.stringify(multi),reject=f=>{let hit=false;try{f()}catch(e){hit=true}ok(hit,'invalid accepted');rejects++}
 reject(()=>step(multi,[face(0,0,1,1),face(0,0,2,1)],1,true))
 reject(()=>step(multi,[face(0,0,1,1,1)],1,true))
 reject(()=>step(multi,[face(0,0,-1,-1)],1,true))
 reject(()=>step(multi,[],0,true))
 reject(()=>state([single(4,-1)],[nz()],[1]))
 ok(JSON.stringify(multi)===before,'immutable')
 return {rate,stock,exported:ex,sorting:sort.exported,multi:r.receipts,fill:fill.S,bury:bury.S,rejects}
}
function history(N,seed,indexed){
 let v=seed;const r=m=>{v=(Math.imul(v,1664525)+1013904223)>>>0;return (v>>>8)%m}
 const A=Array.from({length:N},()=>D.map(()=>r(8)/1000)),B=Array.from({length:N},()=>D.map(()=>r(20)/1000)),target=A.map(sum)
 let s=state(A,B,target),exported=nz(),lim=0,fill=0,bury=0,res=0,count=0,trace=[]
 const initial=total(s)
 for(let t=0;t<20;t++){
  const faces=Array.from({length:N-1},(_,i)=>face(i,i,i+1,(r(101)-50)/10,t,.5+r(4)*.5))
  faces.push(face(N-1,N-1,-1,r(51)/10,t))
  const x=step(s,faces,.1,indexed)
  // permutation invariance is checked independently of indexed vs scan
  if(t===0)ok(same(x,step(s,faces.slice().reverse(),.1,indexed)),'permutation')
  s=x.S;exported=exported.map((v,k)=>v+x.exported[k]);lim+=x.limits;fill+=x.fill;bury+=x.bury;count+=x.receipts.length
  res=Math.max(res,...total(s,exported).map((v,k)=>Math.abs(v-initial[k])/Math.max(1,initial[k])))
  ok(res<=1e-9,'history ledger');trace.push({s,receipts:x.receipts,exported})
 }
 return {N,seed,limits:lim,fill,bury,res,count,exported,trace}
}
function science(){
 const rows=[];let limits=0,fill=0,bury=0,res=0,count=0
 for(const N of [32,64,128])for(let k=0;k<8;k++){
  const a=history(N,17+31*k,false),b=history(N,17+31*k,true);ok(same(a,b),'indexed equality')
  const {trace,...s}=a;rows.push({...s,final:trace.at(-1)});limits+=s.limits;fill+=s.fill;bury+=s.bury;res=Math.max(res,s.res);count+=s.count
 }
 return {controls:controls(),rows,limits,fill,bury,res,count}
}
function benchmark(now){
 const pairs=[]
 for(let i=0;i<5;i++){const t=[],v=[];for(const j of i%2?[1,0]:[0,1]){const start=now();for(let k=0;k<4;k++)v[j]=history(128,48,!!j);t[j]=now()-start}ok(same(v[0],v[1]),'benchmark equality');pairs.push(t)}
 return {pairs,ratio:pairs.map(([a,b])=>b/a).sort((a,b)=>a-b)[2],wins:pairs.filter(([a,b])=>b<a).length,memory:'NOT_RUN'}
}
if(require.main===module)console.log(JSON.stringify(process.argv.includes('--cost')?benchmark(()=>Number(process.hrtime.bigint())/1e6):science()))
module.exports={science,benchmark}
