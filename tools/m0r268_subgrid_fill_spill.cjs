'use strict'
const ok=(x,m)=>{if(!x)throw Error(m)}
const sum=a=>a.reduce((s,x)=>s+x,0),pos=x=>Math.max(0,x)
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
class Basin{
 constructor(bed){
  ok(Array.isArray(bed)&&bed.length>0&&bed.every(z=>Number.isSafeInteger(z)&&Math.abs(z)<=1000),'bed')
  this.bed=Object.freeze(bed.slice());this.z=bed.slice().sort((a,b)=>a-b)
  this.prefix=[0];for(const z of this.z)this.prefix.push(this.prefix.at(-1)+z)
  this.breaks=this.z.map((z,i)=>i*z-this.prefix[i])
 }
 volume(H){return sum(this.bed.map(z=>pos(H-z)))}
 head(V,cached){
  ok(Number.isFinite(V)&&V>=0,'volume')
  if(V===0)return this.z[0]
  let n=1
  if(cached){let a=1,b=this.z.length;while(a<b){const m=(a+b)>>1;if(this.breaks[m]<=V)a=m+1;else b=m}n=a}
  else while(n<this.z.length&&this.volume(this.z[n])<=V)n++
  return (V+this.prefix[n])/n
 }
 energy(H){return sum(this.bed.map(z=>H>z?.5*(H*H-z*z):0))}
}
function network(beds,edges){
 const b=beds.map(z=>new Basin(z)),degree=b.map(()=>0),seen=new Set()
 for(const [i,j,s,k] of edges){
  ok(Number.isInteger(i)&&Number.isInteger(j)&&i>=0&&j>i&&j<b.length&&Number.isFinite(s)&&Number.isFinite(k)&&k>0,'edge')
  const key=i*b.length+j;ok(!seen.has(key),'duplicate');seen.add(key);degree[i]+=k;degree[j]+=k
 }
 return {b,edges:edges.map(e=>e.slice()),limit:1/(2*Math.max(...degree))}
}
function step(g,V,S,dt,cached){
 ok(dt>0&&dt<=g.limit&&V.length===g.b.length&&S.length===V.length,'dt/shape')
 ok(V.every((v,i)=>Number.isFinite(v)&&v>=0&&Number.isFinite(S[i])&&S[i]>=0&&S[i]<=v),'stock')
 const H=V.map((v,i)=>g.b[i].head(v,cached))
 const outgoing=V.map(()=>0),cap=V.slice(),raw=[]
 for(const [i,j,s,k] of g.edges){
  const q=dt*k*(pos(H[i]-s)-pos(H[j]-s));if(!q)continue
  const a=q>0?i:j,b=q>0?j:i,w=Math.abs(q)
  // Each outgoing face requires donor water above its own crest.
  const available=pos(V[a]-g.b[a].volume(s))
  cap[a]=Math.min(cap[a],available);outgoing[a]+=w;raw.push([a,b,w])
 }
 const scale=cap.map((x,i)=>outgoing[i]>x?x/outgoing[i]:1)
 const W=V.slice(),M=S.slice(),receipts=[]
 for(const [a,b,w] of raw){
  const q=w*scale[a],m=q*(S[a]/V[a])
  W[a]-=q;W[b]+=q;M[a]-=m;M[b]+=m;receipts.push([a,b,q,m])
 }
 ok(W.every((v,i)=>Number.isFinite(v)&&v>=0&&M[i]>=0&&M[i]<=v+1e-12&& (v>0||M[i]===0)),'poststock')
 const h=W.map((v,i)=>g.b[i].head(v,cached))
 const E=sum(H.map((x,i)=>g.b[i].energy(x))),F=sum(h.map((x,i)=>g.b[i].energy(x)))
 ok(F<=E+1e-10*Math.max(1,Math.abs(E)),'energy')
 return {W,M,h,receipts,capped:scale.filter(x=>x<1).length,energy:F}
}
function run(g,H,C,T,n,cached,trace=true){
 let V=H.map((h,i)=>g.b[i].volume(h)),S=V.map((v,i)=>v*C[i])
 const init=[sum(V),sum(S)],maxC=Math.max(...C),minC=Math.min(...C),uniform=C.every(x=>x===C[0])
 let waterResidual=0,tracerResidual=0,uniformResidual=0,energyIncrease=0,capped=0,transfers=0
 let E=sum(H.map((h,i)=>g.b[i].energy(h))),history=[]
 for(let k=0;k<n;k++){
  const a=step(g,V,S,T/n,cached);V=a.W;S=a.M
  waterResidual=Math.max(waterResidual,Math.abs(sum(V)-init[0]))
  tracerResidual=Math.max(tracerResidual,Math.abs(sum(S)-init[1]))
  ok(waterResidual<=1e-10*Math.max(1,init[0])&&tracerResidual<=1e-10*Math.max(1,init[1]),'ledger')
  ok(V.every((v,i)=>S[i]<=maxC*v+1e-10&&S[i]>=minC*v-1e-10),'concentration bounds')
  if(uniform){uniformResidual=Math.max(uniformResidual,...V.map((v,i)=>Math.abs(S[i]-C[0]*v)));ok(uniformResidual<=1e-10*Math.max(1,init[1]),'uniform')}
  energyIncrease=Math.max(energyIncrease,a.energy-E);E=a.energy;capped+=a.capped;transfers+=a.receipts.length
  if(trace)history.push([V,S,a.h,a.receipts])
 }
 return {H:V.map((v,i)=>g.b[i].head(v,cached)),V,S,init,waterResidual,tracerResidual,uniformResidual,energyIncrease,capped,transfers,history}
}
function cases(){
 const t=2,tc=Math.log(4/3)
 const d=3*Math.exp(-2*(t-tc))
 return [
 {name:'equal-area',g:network([[0,0],[0,0]],[[0,1,1,1]]),H:[4,2],C:[.25,.25],expected:[3+Math.exp(-t),3-Math.exp(-t)]},
 {name:'perched',g:network([[0],[0]],[[0,1,2,1]]),H:[3,0],C:[.5,0],expected:[2+Math.exp(-t),1-Math.exp(-t)]},
 {name:'crest-crossing',g:network([[0],[0]],[[0,1,1,1]]),H:[5,0],C:[.5,0],expected:[2.5+d/2,2.5-d/2]}
 ]
}
function summary(a){const {history,...r}=a;return r}
function controls(){
 const rest=network([[0,1,3],[0,2,4]],[[0,1,1,1]])
 const isolated=network([[0,1],[0,2]],[[0,1,5,1]])
 const a=run(rest,[3,3],[.2,.8],2,64,true),b=run(isolated,[3,4],[.2,.8],2,64,true)
 ok(a.transfers===0&&b.transfers===0&&same(a.H,[3,3])&&same(b.H,[3,4]),'rest')
 const g=network([[0],[0]],[[0,1,1,1]]),r=step(g,[1,3],[0,1],.125,true)
 ok(r.receipts[0][0]===1&&r.receipts[0][1]===0,'reverse')
 let rejects=0;const reject=f=>{let hit=false;try{f()}catch(e){hit=true}ok(hit,'invalid accepted');rejects++}
 reject(()=>network([[]],[]));reject(()=>network([[0],[0]],[[0,1,1,1],[0,1,2,1]]))
 const V=[1,3],S=[0,1],before=JSON.stringify([V,S])
 reject(()=>step(g,V,S,1,true));reject(()=>step(g,V,[2,1],.125,true))
 ok(JSON.stringify([V,S])===before,'rejected mutation')
 return {rest:summary(a),isolated:summary(b),reverse:r.receipts,rejects}
}
function science(){
 const rows=[]
 for(const c of cases()){
  const runs=[]
  for(const n of [64,128,256,512]){
   const a=run(c.g,c.H,c.C,2,n,false),b=run(c.g,c.H,c.C,2,n,true);ok(same(a,b),'cache mismatch')
   const err=Math.max(...a.H.map((h,i)=>Math.abs(h-c.expected[i])))
   runs.push({n,err,...summary(a)})
  }
  ok(runs.slice(1).every((r,i)=>r.err<runs[i].err)&&runs.at(-1).err<=.005,'analytic screen')
  rows.push({name:c.name,expected:c.expected,runs})
 }
 const g=network([[0,1,3],[0,2,4],[1,2,2],[0,0,5]],[[0,1,2,1],[0,2,3,.5],[1,3,1,.75],[2,3,2,.5]])
 const networkRows=[]
 for(const C of [[.25,.25,.25,.25],[.9,0,.3,.7]]){
  const a=run(g,[6,2,3,0],C,2,512,false),b=run(g,[6,2,3,0],C,2,512,true);ok(same(a,b),'network equality');networkRows.push(summary(a))
 }
 return {rows,network:networkRows,controls:controls(),passed:true}
}
function benchmark(now){
 const beds=Array.from({length:16},(_,i)=>Array.from({length:64},(_,j)=>(j*7+i*3)%19))
 const edges=Array.from({length:15},(_,i)=>[i,i+1,5+i%4,1]),H=beds.map((_,i)=>i%2?6:15),C=H.map((_,i)=>(i%7)/7)
 function work(cached){const g=network(beds,edges);return run(g,H,C,2,128,cached)}
 const pairs=[]
 for(let i=0;i<5;i++){const t=[],r=[];for(const j of i%2?[1,0]:[0,1]){const start=now();r[j]=work(!!j);t[j]=now()-start}ok(same(r[0],r[1]),'cost equality');pairs.push(t)}
 return {pairs,medianRatio:pairs.map(([a,b])=>b/a).sort((a,b)=>a-b)[2],wins:pairs.filter(([a,b])=>b<a).length,memory:'NOT_RUN'}
}
if(require.main===module)console.log(JSON.stringify(process.argv.includes('--cost')?benchmark(()=>Number(process.hrtime.bigint())/1e6):science()))
module.exports={science,benchmark}
