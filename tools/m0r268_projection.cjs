'use strict'
const {abrupt,KG}=require('./m0r268_coast.cjs')
const check=(v,m)=>{if(!v)throw Error(m)}
const sum=a=>a.reduce((x,y)=>x+y,0n)
const zero=n=>Array(n).fill(0n)
const abs=x=>x<0n?-x:x
const same=(a,b)=>a.length===b.length&&a.every((v,i)=>v===b[i])
const maskEq=(a,b)=>a.size===b.size&&[...a].every(i=>b.has(i))
const parent=i=>Math.floor(Math.floor(i/20)/2)*10+Math.floor(i%20/2)
const aggregate=a=>{const b=zero(100);a.forEach((v,i)=>b[parent(i)]+=v);return b}
function validate(frame,n){
 const {before,after,sea,postsea,edges}=frame
 check(maskEq(sea,postsea),'changing mask')
 check(before.length===n&&after.length===n,'size')
 const delta=zero(n),drain=zero(n)
 for(const [i,j,q] of edges){
  check(i>=0&&i<n&&j>=0&&j<n&&i!==j&&q>0n&&!(sea.has(i)&&sea.has(j)),'edge')
  if(!sea.has(i)){delta[i]-=q;drain[i]+=q}
  if(!sea.has(j))delta[j]+=q
 }
 for(let i=0;i<n;i++)if(!sea.has(i)){
  check(before[i]>=0n&&after[i]>=0n&&drain[i]<=before[i],'excess drain')
  check(before[i]+delta[i]===after[i],'water closure')
 }
}
function project(frame){
 validate(frame,400)
 const counts=zero(100)
 for(const i of frame.sea)counts[parent(i)]++
 check(counts.every(v=>v===0n||v===4n),'mixed sea')
 const sea=new Set(counts.flatMap((v,i)=>v===4n?[i]:[]))
 const map=new Map()
 for(const [i,j,q] of frame.edges){
  const a=parent(i),b=parent(j)
  if(a===b)continue
  const key=a*100+b
  map.set(key,(map.get(key)||0n)+q)
 }
 const edges=[...map].sort((a,b)=>a[0]-b[0]).map(([k,q])=>[Math.floor(k/100),k%100,q])
 const p={before:aggregate(frame.before),after:aggregate(frame.after),sea,postsea:sea,edges}
 validate(p,100)
 return p
}
function plans(frames,n,indexed){
 let work=0
 const p=frames.map((f,k)=>{
  validate(f,n)
  const rain=zero(n)
  if(k)for(let i=0;i<n;i++)if(!f.sea.has(i)){
   check(maskEq(frames[k-1].sea,f.sea),'changing interstep mask')
   rain[i]=f.before[i]-frames[k-1].after[i]
   check(rain[i]>=0n,'negative rain')
  }
  const by=new Map()
  if(indexed)for(const e of f.edges){
   work++
   if(!by.has(e[0]))by.set(e[0],[])
   by.get(e[0]).push(e)
  }
  return {f,rain,by}
 })
 return {p,work}
}
function trace(plan,n,initial,indexed,uniform=false){
 let s=initial.slice(),out=0n,work=0,checks=0,input=sum(s)
 for(const {f,rain,by} of plan){
  if(uniform)for(let i=0;i<n;i++){s[i]+=rain[i];input+=rain[i]}
  check(s.every((v,i)=>v>=0n&&(!v||(!f.sea.has(i)&&f.before[i]>0n))&&(!uniform||v<=f.before[i])),'incompatible stock')
  const next=s.slice()
  const send=([i,j,q])=>{
   work++
   if(f.sea.has(i)){
    if(uniform){next[j]+=q;input+=q}
    return
   }
   if(!s[i])return
   const v=s[i]*q/f.before[i]
   next[i]-=v
   if(f.sea.has(j))out+=v
   else next[j]+=v
  }
  if(indexed){
   for(let i=0;i<n;i++)if(s[i]||(uniform&&f.sea.has(i)))for(const e of by.get(i)||[])send(e)
  }else for(const e of f.edges)send(e)
  s=next
  check(s.every((v,i)=>v>=0n&&(!v||(!f.sea.has(i)&&f.after[i]>0n))&&(!uniform||v<=f.after[i])),'nonnegative or concentration')
  check(sum(s)+out===input,'tracer ledger')
  if(uniform)check(s.every((v,i)=>v===(f.sea.has(i)?0n:f.after[i])),'constant concentration')
  checks+=n
 }
 return {s,out,work,checks}
}
function dataset(sha){
 const fine=abrupt(4,sha),coarse=abrupt(2,sha)
 check(fine.report.export_ng==='127874548313755'&&coarse.report.export_ng==='107766397529105','historical export')
 const projected=fine.frames.map(project)
 check(maskEq(projected[0].sea,coarse.frames[0].sea),'coarse mask')
 return {fine,coarse,projected}
}
function run(data,indexed){
 const {fine,coarse,projected}=data
 const cases=[[fine.frames,400],[projected,100],[coarse.frames,100]]
 const pp=cases.map(([f,n])=>plans(f,n,indexed))
 let work=pp.reduce((s,x)=>s+x.work,0),checks=0
 for(let k=0;k<3;k++){
  const [f,n]=cases[k]
  const init=f[0].before.map((v,i)=>f[0].sea.has(i)?0n:v)
  const r=trace(pp[k].p,n,init,indexed,true);work+=r.work;checks+=r.checks
 }
 const rows=[]
 for(let i=0;i<100;i++)if(!projected[0].sea.has(i)){
  const a=zero(400),b=zero(100);b[i]=KG
  for(let j=0;j<400;j++)if(parent(j)===i)a[j]=KG/4n
  const rr=[a,b,b].map((x,k)=>trace(pp[k].p,cases[k][1],x,indexed))
  for(const r of rr){work+=r.work;checks+=r.checks}
  const stocks=[aggregate(rr[0].s),rr[1].s,rr[2].s]
  const l1=k=>sum(stocks[0].map((v,j)=>abs(v-stocks[k][j])))+abs(rr[0].out-rr[k].out)
  rows.push({source:i,out:rr.map(r=>String(r.out)),l1:[String(l1(1)),String(l1(2))],stocks:stocks.map(x=>x.map(String))})
 }
 check(rows.length===88,'source count')
 const total=k=>String(sum(rows.map(r=>BigInt(r.out[k]))))
 const l1=k=>String(sum(rows.map(r=>BigInt(r.l1[k]))))
 const absoluteOut=k=>String(sum(rows.map(r=>abs(BigInt(r.out[0])-BigInt(r.out[k])))))
 return {science:{sources:rows.length,exports:[0,1,2].map(total),distributionL1:[0,1].map(l1),absoluteOut:[1,2].map(absoluteOut),checks,rows},work}
}
function grouped(data){
 const f=data.projected;let rejected=0,violations=0,maximum=0n
 for(let k=0;k<f.length;k+=4){
  const a=f.slice(k,k+4),out=zero(100),rain=zero(100)
  for(let j=0;j<4;j++){
   for(const [i,,q] of a[j].edges)if(!a[j].sea.has(i))out[i]+=q
   if(j)for(let i=0;i<100;i++)if(!a[j].sea.has(i))rain[i]+=a[j].before[i]-a[j-1].after[i]
  }
  let bad=0
  for(let i=0;i<100;i++)if(!a[0].sea.has(i)){
   const extra=out[i]-a[0].before[i]-rain[i]
   if(extra>0n){bad++;if(extra>maximum)maximum=extra}
  }
  if(bad)rejected++
  violations+=bad
 }
 return {windows:f.length/4,rejected,violations,maximum_ng:String(maximum)}
}
function controls(data){
 const f=data.fine.frames[0],p=data.projected[0];let passed=0
 const reject=fn=>{let failed=false;try{fn()}catch(e){failed=true}check(failed,'negative accepted');passed++}
 reject(()=>validate({...p,edges:p.edges.slice(1)},100))
 reject(()=>project({...f,sea:new Set([...f.sea].slice(1)),postsea:new Set([...f.sea].slice(1))}))
 reject(()=>validate({...f,postsea:new Set()},400))
 const e=p.edges.find(e=>!p.sea.has(e[0]))
 reject(()=>validate({...p,edges:[...p.edges,[e[0],e[1],p.before[e[0]]+1n]]},100))
 reject(()=>trace(plans([p],100,true).p,100,p.before.map(v=>v+1n),true,true))
 return passed
}
function science(sha){
 const data=dataset(sha),a=run(data,false),b=run(data,true)
 check(JSON.stringify(a.science)===JSON.stringify(b.science),'indexed mismatch')
 return {coast:[data.coarse.report,data.fine.report],...b.science,grouped:grouped(data),negativeControls:controls(data),work:[a.work,b.work]}
}
function benchmark(sha,now){
 const data=dataset(sha),pairs=[]
 for(let k=0;k<5;k++){
  const t=[],r=[]
  for(const i of k%2?[1,0]:[0,1]){
   const start=now();r[i]=run(data,!!i);t[i]=now()-start
  }
  check(JSON.stringify(r[0].science)===JSON.stringify(r[1].science),'cost output')
  pairs.push(t)
 }
 return {pairs,medianRatio:pairs.map(([a,b])=>b/a).sort((a,b)=>a-b)[2],wins:pairs.filter(([a,b])=>b<a).length,memory:'NOT_RUN'}
}
if(require.main===module){
 const crypto=require('node:crypto')
 const sha=s=>crypto.createHash('sha256').update(s).digest('hex')
 console.log(JSON.stringify(process.argv.includes('--cost')?benchmark(sha,()=>Number(process.hrtime.bigint())/1e6):science(sha)))
}
module.exports={science,benchmark}
