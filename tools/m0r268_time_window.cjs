'use strict'
const {abrupt,KG}=require('./m0r268_coast.cjs')
const ok=(v,m)=>{if(!v)throw Error(m)}
const N=100,zero=()=>Array(N).fill(0n),sum=a=>a.reduce((x,y)=>x+y,0n),abs=x=>x<0n?-x:x
const par=i=>Math.floor(Math.floor(i/20)/2)*10+Math.floor(i%20/2)
const maskEq=(a,b)=>a.size===b.size&&[...a].every(i=>b.has(i))
function stock(v){const a=zero();v.forEach((x,i)=>a[par(i)]+=x);return a}
function validate(f){
 const d=zero(),q=zero()
 ok(maskEq(f.sea,f.postsea),'mask')
 for(const [i,j,x] of f.edges){
  ok(i>=0&&j>=0&&i<N&&j<N&&i!==j&&x>0n&&!(f.sea.has(i)&&f.sea.has(j)),'edge')
  if(!f.sea.has(i)){d[i]-=x;q[i]+=x}
  if(!f.sea.has(j))d[j]+=x
 }
 for(let i=0;i<N;i++)if(!f.sea.has(i)){
  ok(f.before[i]>=0n&&f.after[i]>=0n,'water sign')
  ok(q[i]<=f.before[i],'overdraw')
  ok(f.before[i]+d[i]===f.after[i],'water ledger')
 }
}
function edges(frames,project){
 const m=new Map()
 for(const f of frames)for(const [i,j,q] of f.edges){
  const a=project?par(i):i,b=project?par(j):j
  if(a===b)continue
  const k=a*N+b;m.set(k,(m.get(k)||0n)+q)
 }
 return [...m].sort((a,b)=>a[0]-b[0]).map(([k,q])=>[Math.floor(k/N),k%N,q])
}
function project(f){
 ok(maskEq(f.sea,f.postsea),'fine mask')
 const c=zero();for(const i of f.sea)c[par(i)]++
 ok(c.every(x=>x===0n||x===4n),'mixed sea')
 const sea=new Set(c.flatMap((x,i)=>x?[i]:[]))
 const p={before:stock(f.before),after:stock(f.after),sea,postsea:sea,edges:edges([f],true)}
 validate(p);return p
}
function group(frames,k){
 ok(frames.length%k===0&&k>0,'group size')
 const g=[]
 for(let start=0;start<frames.length;start+=k){
  const a=frames.slice(start,start+k),before=a[0].before.slice(),sea=a[0].sea
  for(let j=0;j<k;j++){
   ok(maskEq(sea,a[j].sea)&&maskEq(sea,a[j].postsea),'group mask')
   if(j)for(let i=0;i<N;i++)if(!sea.has(i)){
    const r=a[j].before[i]-a[j-1].after[i];ok(r>=0n,'negative rain');before[i]+=r
   }
  }
  const f={before,after:a[k-1].after.slice(),sea,postsea:sea,edges:edges(a,false)}
  validate(f);g.push(f)
 }
 return g
}
function prepare(g,indexed){
 let work=0
 const p=g.map((f,k)=>{
  const rain=zero(),by=new Map()
  if(k)for(let i=0;i<N;i++)if(!f.sea.has(i)){
   rain[i]=f.before[i]-g[k-1].after[i];ok(rain[i]>=0n,'rain')
  }
  if(indexed)for(const e of f.edges){
   work++;if(!by.has(e[0]))by.set(e[0],[]);by.get(e[0]).push(e)
  }
  return {f,rain,by}
 })
 return {p,work}
}
function trace(p,initial,indexed,uniform=false){
 let s=initial.slice(),out=0n,input=sum(s),work=0,checks=0
 for(const {f,rain,by} of p){
  if(uniform)for(let i=0;i<N;i++){s[i]+=rain[i];input+=rain[i]}
  ok(s.every((x,i)=>x>=0n&&(!x||(!f.sea.has(i)&&f.before[i]>0n))),'opening tracer')
  const next=s.slice()
  function send([i,j,q]){
   work++
   if(f.sea.has(i)){if(uniform){next[j]+=q;input+=q}return}
   if(!s[i])return
   const x=s[i]*q/f.before[i];next[i]-=x
   if(f.sea.has(j))out+=x;else next[j]+=x
  }
  if(indexed){for(let i=0;i<N;i++)if(s[i]||(uniform&&f.sea.has(i)))for(const e of by.get(i)||[])send(e)}
  else for(const e of f.edges)send(e)
  s=next
  ok(s.every((x,i)=>x>=0n&&(!x||(!f.sea.has(i)&&f.after[i]>0n))),'closing tracer')
  ok(sum(s)+out===input,'tracer ledger')
  if(uniform)ok(s.every((x,i)=>x===(f.sea.has(i)?0n:f.after[i])),'C=1')
  checks+=N
 }
 return {s,out,work,checks}
}
function run(g,indexed){
 const {p,work:w}=prepare(g,indexed),f=g[0]
 const u=trace(p,f.before.map((v,i)=>f.sea.has(i)?0n:v),indexed,true)
 let work=w+u.work,checks=u.checks
 const rows=[]
 for(let i=0;i<N;i++)if(!f.sea.has(i)){
  const init=zero();init[i]=KG
  const r=trace(p,init,indexed);work+=r.work;checks+=r.checks
  rows.push({source:i,out:String(r.out),stocks:r.s.map(String)})
 }
 ok(rows.length===88,'source count')
 return {rows,work,checks}
}
function metrics(rows,ref){
 let l1=0n,max=0n,absOut=0n,out=0n,base=0n
 const per=rows.map((r,i)=>{
  const a=ref[i];ok(a.source===r.source,'source id')
  const d=abs(BigInt(r.out)-BigInt(a.out))
  const l=sum(r.stocks.map((v,j)=>abs(BigInt(v)-BigInt(a.stocks[j]))))+d
  l1+=l;if(l>max)max=l;absOut+=d;out+=BigInt(r.out);base+=BigInt(a.out)
  return {source:r.source,l1:String(l),absOut:String(d)}
 })
 return {totalL1:String(l1),maxL1:String(max),absOut:String(absOut),out:String(out),netOutDifference:String(out-base),screen:l1*100n<=88n*KG&&max*20n<=KG&&absOut*100n<=base,per}
}
function controls(g){
 let passed=0
 function reject(fn){let failed=false;try{fn()}catch(e){failed=true}ok(failed,'negative control');passed++}
 const f=g[0],e=f.edges.find(e=>!f.sea.has(e[0]))
 reject(()=>validate({...f,edges:f.edges.slice(1)}))
 reject(()=>validate({...f,postsea:new Set()}))
 reject(()=>validate({...f,edges:[...f.edges,[e[0],e[1],f.before[e[0]]+1n]]}))
 // Exact three-cell counterexample: both group and fine water are valid.
 const a=zero();a[0]=10n;a[1]=10n;a[2]=10n;const b=a.slice();b[0]-=5n;b[1]+=5n
 const c=b.slice();c[1]-=5n;c[2]+=5n;const sea=new Set()
 const ff=[{before:a,after:b,sea,postsea:sea,edges:[[0,1,5n]]},{before:b,after:c,sea,postsea:sea,edges:[[1,2,5n]]}]
 ff.forEach(validate);const start=zero();start[0]=30n
 const x=trace(prepare(ff,true).p,start,true),y=trace(prepare(group(ff,2),true).p,start,true)
 ok(x.s[2]===5n&&y.s[2]===0n,'chronological counterexample');passed++
 return {passed,counterexample:{fine:x.s.slice(0,3).map(String),grouped:y.s.slice(0,3).map(String)}}
}
function science(sha,prior){
 const fine=abrupt(4,sha);ok(fine.report.export_ng===prior.coast[1].export_ng,'coast export')
 ok(fine.report.trajectory_sha256===prior.coast[1].trajectory_sha256,'coast trajectory')
 const frames=fine.frames.map(project),ref=prior.rows.map(r=>({source:r.source,out:r.out[1],stocks:r.stocks[1]}))
 const results=[]
 for(const k of [1,2,4,8,16]){
  let g;try{g=group(frames,k)}catch(e){results.push({k,status:'REJECTED_GROUP',reason:e.message});continue}
  const r=run(g,true),scan=run(g,false)
  ok(JSON.stringify(r.rows)===JSON.stringify(scan.rows),'index mismatch')
  if(k===1)ok(JSON.stringify(r.rows)===JSON.stringify(ref),'archived source stocks')
  const m=metrics(r.rows,ref)
  results.push({k,steps:g.length,status:m.screen?'PASS_DIAGNOSTIC':'FAIL_DIAGNOSTIC',...m,checks:r.checks,work:[scan.work,r.work],rows:r.rows})
 }
 return {coast:fine.report,controls:controls(frames),results}
}
function benchmark(sha,k,now){
 const frames=abrupt(4,sha).frames.map(project),g=group(frames,k),pairs=[]
 for(let i=0;i<5;i++){
  const t=[],r=[]
  for(const j of i%2?[1,0]:[0,1]){
   const a=now();r[j]=run(g,!!j);t[j]=now()-a
  }
  ok(JSON.stringify(r[0].rows)===JSON.stringify(r[1].rows),'benchmark equality');pairs.push(t)
 }
 return {k,pairs,medianRatio:pairs.map(([a,b])=>b/a).sort((a,b)=>a-b)[2],wins:pairs.filter(([a,b])=>b<a).length,memory:'NOT_RUN'}
}
if(require.main===module){
 const fs=require('node:fs'),crypto=require('node:crypto'),sha=s=>crypto.createHash('sha256').update(s).digest('hex')
 const prior=JSON.parse(fs.readFileSync('validation/m0r268_projection_science.json','utf8'))
 const result=science(sha,prior)
 if(process.argv.includes('--cost')){
  const k=result.results.filter(r=>r.status==='PASS_DIAGNOSTIC').at(-1).k
  console.log(JSON.stringify(benchmark(sha,k,()=>Number(process.hrtime.bigint())/1e6)))
 }else console.log(JSON.stringify(result))
}
module.exports={science,benchmark}
