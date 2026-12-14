'use strict'
const R=[2650,2650,2650,2700,3000],P=[[1,4],[2,5],[1,2]],K=5
const ok=(x,m)=>{if(!x)throw Error(m)},same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
const safe=x=>Number.isSafeInteger(x)&&x>=0
const sum=a=>{const s=a.reduce((x,y)=>x+y,0);ok(safe(s),'sum');return s}
const zero=()=>Array(K).fill(0)
const gcd=(a,b)=>{while(b){[a,b]=[b,a%b]}return a<0n?-a:a}
const F=(a,b=1n)=>{const g=gcd(a,b);return [a/g,b/g]}
const add=(a,b)=>F(a[0]*b[1]+b[0]*a[1],a[1]*b[1])
const sub=(a,b)=>add(a,[-b[0],b[1]])
const equal=(a,b)=>a[0]===b[0]&&a[1]===b[1]
const str=a=>a.map(String).join('/')
const lcm=(a,b)=>a/gcd(a,b)*b
const DEN=R.flatMap(r=>P.map(([p,q])=>BigInt(r)*1000000n*BigInt(q-p))).reduce(lcm,1n)
const weights=P.map(([p,q])=>R.map(r=>{const s=DEN/(BigInt(r)*1000000n),b=DEN*BigInt(q)/(BigInt(r)*1000000n*BigInt(q-p));return [s,b-s]}))
function packet(p,m){
 ok(safe(p)&&p<P.length&&m.length===K&&m.every(safe)&&sum(m)>0,'packet')
 return {p,m:m.slice()}
}
function mass(stack){return sum(stack.map(x=>sum(x.m)))}
function state(A,B,target,area,tick=0){
 ok(safe(target)&&safe(area)&&area>0&&safe(tick),'state')
 const s={A:A.map(x=>packet(x.p,x.m)),B:B.map(x=>packet(x.p,x.m)),target,area,tick}
 ok(mass(s.A)===Math.min(target,mass([...s.A,...s.B])),'active target')
 return s
}
function geometry(stack,area,indexed){
 let s=F(0n),p=F(0n)
 if(indexed){
  let x=0n,y=0n
  for(const l of stack)for(let k=0;k<K;k++){const m=BigInt(l.m[k]),w=weights[l.p][k];x+=m*w[0];y+=m*w[1]}
  s=F(x,DEN);p=F(y,DEN)
 }else for(const l of stack)for(let k=0;k<K;k++){
  const v=F(BigInt(l.m[k]),BigInt(R[k])*1000000n),[a,b]=P[l.p]
  s=add(s,v);p=add(p,F(v[0]*BigInt(a),v[1]*BigInt(b-a)))
 }
 const b=add(s,p),h=F(b[0],b[1]*BigInt(area))
 return [s,p,b,h]
}
function report(stack,area,indexed){return geometry(stack,area,indexed).map(str)}
function split(l,n){
 const m=sum(l.m);ok(safe(n)&&n>0&&n<=m,'split')
 const products=l.m.map(x=>x*n);ok(products.every(safe),'split overflow')
 const q=products.map(x=>Math.floor(x/m)),r=products.map(x=>x%m)
 const order=r.map((_,i)=>i).sort((i,j)=>r[j]-r[i]||i-j)
 const left=n-sum(q);for(let i=0;i<left;i++)q[order[i]]++
 ok(sum(q)===n,'split allocation')
 const rest=l.m.map((x,i)=>x-q[i])
 return [packet(l.p,q),sum(rest)?packet(l.p,rest):null]
}
function totals(stack){return R.map((_,k)=>sum(stack.map(l=>l.m[k])))}
function step(s,withdraw,deposit,phi,indexed){
 const before=state(s.A,s.B,s.target,s.area,s.tick),A=before.A,B=before.B
 ok(withdraw.length===K&&withdraw.every(safe)&&deposit.length===K&&deposit.every(safe)&&safe(phi)&&phi<P.length,'request')
 const prior=totals([...A,...B]),opening=totals(A)
 ok(withdraw.every((x,k)=>x<=opening[k]),'opening overdraw')
 const out=[]
 for(const l of A){
  const m=l.m.map((x,k)=>Math.min(x,withdraw[k]-sum(out.map(v=>v.m[k]))))
  if(sum(m)){out.push(packet(l.p,m));l.m=l.m.map((x,k)=>x-m[k])}
 }
 let a=A.filter(x=>sum(x.m)),b=B.slice()
 const incoming=sum(deposit)?[packet(phi,deposit)]:[]
 a=[...incoming,...a]
 const mid=[...a,...b],gmid=geometry(mid,s.area,indexed)
 // Input s remains unchanged; before.A was scratch debited above.
 const old=geometry([...s.A,...s.B],s.area,indexed),removed=geometry(out,s.area,indexed),added=geometry(incoming,s.area,indexed)
 for(let k=0;k<4;k++)ok(equal(gmid[k],add(sub(old[k],removed[k]),added[k])),'geometry delta')
 let fill=0,bury=0
 while(mass(a)<s.target&&b.length){
  const l=b.shift(),n=Math.min(s.target-mass(a),sum(l.m)),[x,y]=split(l,n)
  a.push(x);if(y)b.unshift(y);fill+=n
 }
 while(mass(a)>s.target){
  const l=a.pop(),n=Math.min(mass(a)+sum(l.m)-s.target,sum(l.m))
  // Top part remains active, bottom part buried; packet is homogeneous.
  const keep=sum(l.m)-n
  if(keep){const [x,y]=split(l,keep);a.push(x);b.unshift(y)}else b.unshift(l)
  bury+=n
 }
 const next=state(a,b,s.target,s.area,s.tick+1),after=totals([...a,...b]),g=geometry([...a,...b],s.area,indexed)
 ok(after.every((v,k)=>v===prior[k]-withdraw[k]+deposit[k]),'mass ledger')
 ok(g.every((x,k)=>equal(x,gmid[k])),'reclassification geometry')
 ok(same(g.map(str),report([...a,...b],s.area,!indexed)),'geometry reference')
 return {next,removed:out,fill,bury,geometry:g.map(str),delta:g.map((x,k)=>str(sub(x,old[k])))}
}
function history(N,seed,indexed){
 let x=seed;const r=m=>{x=(Math.imul(x,1664525)+1013904223)>>>0;return(x>>>8)%m}
 const make=()=>packet(r(3),R.map(()=>1+r(20)))
 let cells=Array.from({length:N},()=>{const a=[make(),make()];return state(a,[make(),make(),make()],mass(a),1+r(4))})
 let fill=0,bury=0,checks=0,withdrawn=zero(),deposited=zero(),peak=0,trace=[]
 for(let t=0;t<20;t++){
  cells=cells.map(s=>{const before=JSON.stringify(s),w=totals(s.A).map(v=>r(v+1)),d=R.map(()=>r(16)),p=r(3),q=step(s,w,d,p,indexed)
   ok(JSON.stringify(s)===before,'mutation');fill+=q.fill;bury+=q.bury;checks++;peak=Math.max(peak,q.next.A.length+q.next.B.length)
   withdrawn=withdrawn.map((v,k)=>v+w[k]);deposited=deposited.map((v,k)=>v+d[k]);trace.push(q);return q.next})
 }
 return {N,seed,fill,bury,checks,withdrawn,deposited,peak,trace}
}
function controls(){
 const a=packet(0,[10,0,0,0,0]),b=packet(1,[0,0,0,10,0]),c=packet(2,[0,0,0,0,10])
 const s=state([a],[b,c],10,1),r=step(s,[10,0,0,0,0],zero(),0,true)
 ok(same(r.next.A,[b])&&same(r.next.B,[c]),'top refill')
 const q=step(r.next,zero(),[10,0,0,0,0],2,true)
 ok(q.next.A[0].p===2&&same(q.next.B,[b,c]),'bottom burial order')
 const g=report([a],1,true),h=report([packet(2,a.m)],1,true)
 ok(g[0]===h[0]&&g[2]!==h[2],'porosity')
 ok(report([b],1,true)[0]!==report([a],1,true)[0],'density')
 const d=step(s,[10,0,0,0,0],[1,0,0,0,0],0,true)
 ok(d.next.A[0].m[0]===1,'deposit')
 const before=JSON.stringify(s);let rejects=0
 for(const f of [()=>step(s,[11,0,0,0,0],zero(),0,true),()=>step(s,zero(),zero(),3,true),()=>step(s,[-1,0,0,0,0],zero(),0,true),()=>state([a],[b],9,1),()=>state([a],[b],10,0)]){
  let hit=false;try{f()}catch(e){hit=true}ok(hit,'reject');rejects++
 }
 ok(JSON.stringify(s)===before,'immutable')
 return {rejects,refill:r.next,bury:q.next,porosity:[g,h],density:report([b],1,true)}
}
function science(){
 const rows=[];let checks=0,fill=0,bury=0,peak=0
 for(const N of [16,32,64])for(let i=0;i<8;i++){
  const a=history(N,17+31*i,false),b=history(N,17+31*i,true);ok(same(a,b),'history mismatch')
  const {trace,...s}=a;rows.push({...s,last:trace.at(-1)});checks+=s.checks;fill+=s.fill;bury+=s.bury;peak=Math.max(peak,s.peak)
 }
 return {rows,checks,fill,bury,peak,controls:controls(),denominator:String(DEN)}
}
function benchmark(now){
 const beds=Array.from({length:128},(_,i)=>Array.from({length:32},(_,j)=>packet(j%3,R.map((_,k)=>1+(i+j+k)%37))))
 const pairs=[]
 for(let i=0;i<5;i++){
  const t=[],r=[]
  for(const j of i%2?[1,0]:[0,1]){const a=now();for(let k=0;k<4;k++)r[j]=beds.map(b=>report(b,1,!!j));t[j]=now()-a}
  ok(same(r[0],r[1]),'cost equality');pairs.push(t)
 }
 return {pairs,ratio:pairs.map(([a,b])=>b/a).sort((a,b)=>a-b)[2],wins:pairs.filter(([a,b])=>b<a).length,memory:'NOT_RUN'}
}
if(require.main===module)console.log(JSON.stringify(process.argv.includes('--cost')?benchmark(()=>Number(process.hrtime.bigint())/1e6):science()))
module.exports={science,benchmark}
