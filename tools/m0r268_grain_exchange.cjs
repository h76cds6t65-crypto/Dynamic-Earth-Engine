'use strict'
const G=9.81,R=1.65,NU=1e-6,D=[.063,.125,.25,.5,1].map(x=>x/1000)
const ok=(x,m)=>{if(!x)throw Error(m)}
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
function grain(d){
 ok(Number.isFinite(d)&&d>0,'diameter')
 return {d,w:R*G*d*d/(18*NU+Math.sqrt(.75*R*G*d*d*d)),tc:.045*1650*G*d}
}
function rates(g,h,tau){
 ok(Number.isFinite(h)&&h>0&&Number.isFinite(tau)&&tau>=0,'hydraulic state')
 return [.1*Math.max(0,tau/g.tc-1),g.w/h]
}
function factor(a,b,dt){
 ok([a,b,dt].every(Number.isFinite)&&a>=0&&b>=0&&dt>0,'rate')
 const k=a+b,f=k?-Math.expm1(-k*dt)/k:0
 return [a*f,b*f]
}
function step(B,S,f){
 ok([B,S,...f].every(Number.isFinite)&&B>=0&&S>=0&&f.every(x=>x>=0&&x<=1),'stock/factor')
 const e=B*f[0],d=S*f[1],x=B-e+d,y=S-d+e
 ok(x>=0&&y>=0&&Math.abs(x+y-B-S)<=1e-10,'ledger')
 return [x,y]
}
function exact(B,S,a,b,t){
 const k=a+b;if(!k)return [B,S]
 const total=B+S,eq=total*a/k,s=eq+(S-eq)*Math.exp(-k*t)
 return [total-s,s]
}
function evolve(B,S,a,b,T,n,method){
 let e=0,initial=B+S
 const dt=T/n,f=factor(a,b,dt)
 for(let i=0;i<n;i++){
  if(method==='euler'){const q=dt*(a*B-b*S);B-=q;S+=q;ok(B>=0&&S>=0,'Euler stock')}
  else [B,S]=step(B,S,f)
  e=Math.max(e,Math.abs(B+S-initial));ok(e<=1e-10,'step ledger')
 }
 return {B,S,residual:e}
}
function science(){
 const grains=D.map(grain),rows=[];let maxExact=0,maxLedger=0,eulerCurves=0,zeroCurves=0
 ok(grains.slice(1).every((g,i)=>g.w>grains[i].w),'settling order')
 const tiny=grain(1e-8),stokes=R*G*tiny.d*tiny.d/(18*NU),stokesRelative=Math.abs(tiny.w/stokes-1)
 ok(stokesRelative<1e-5,'Stokes limit')
 for(const g of grains)for(const ratio of [0,.5,1,3])for(const start of [[1,0],[0,1]]){
  const [a,b]=rates(g,.5,ratio*g.tc),ref=exact(...start,a,b,2),runs=[]
  if(ratio<=1)ok(a===0,'threshold')
  for(const n of [16,32,64,128,256]){
   const x=evolve(...start,a,b,2,n,'exact'),y=evolve(...start,a,b,2,n,'euler')
   const error=Math.max(Math.abs(x.B-ref[0]),Math.abs(x.S-ref[1])),euler=Math.max(Math.abs(y.B-ref[0]),Math.abs(y.S-ref[1]))
   ok(error<=1e-10,'analytic error');maxExact=Math.max(maxExact,error);maxLedger=Math.max(maxLedger,x.residual,y.residual)
   if(ratio<=1&&start[1]===0)ok(x.S===0&&y.S===0,'inactive bed')
   runs.push({n,error,euler,exact:[x.B,x.S],eulerState:[y.B,y.S]})
  }
  const errors=runs.map(r=>r.euler)
  if(errors[0]<=1e-14) {ok(errors.every(v=>v<=1e-14),'zero curve');zeroCurves++}
  else {ok(errors.slice(1).every((v,i)=>v<errors[i]),'Euler refinement');eulerCurves++}
  rows.push({d:g.d,ratio,start,a,b,ref,runs})
 }
 const variable=[]
 for(const g of grains){
  let B=.6,S=.4,ref=[B,S];const stages=[]
  for(const [h,ratio,T] of [[.5,0,.5],[.2,3,.5],[1,1,.5],[.1,.5,.5]]){
   const [a,b]=rates(g,h,ratio*g.tc),x=evolve(B,S,a,b,T,32,'exact')
   B=x.B;S=x.S;ref=exact(...ref,a,b,T)
   const e=Math.max(Math.abs(B-ref[0]),Math.abs(S-ref[1]));ok(e<=1e-10,'variable stage')
   maxExact=Math.max(maxExact,e);maxLedger=Math.max(maxLedger,x.residual)
   stages.push({h,ratio,B,S,ref,error:e})
  }
  // Prescribed complete loss of carrier water; deposit all remaining stock, no export in this fixture.
  const dry=[B+S,0];ok(Math.abs(dry[0]-1)<=1e-10,'dry event')
  variable.push({d:g.d,stages,dry})
 }
 let rejects=0
 const reject=f=>{let hit=false;try{f()}catch(e){hit=true}ok(hit,'bad accepted');rejects++}
 reject(()=>grain(0));reject(()=>rates(grains[0],0,1));reject(()=>rates(grains[0],1,-1));reject(()=>factor(1,1,0));reject(()=>step(-1,1,[.1,.2]))
 return {grains,rows,variable,maxExact,maxLedger,eulerCurves,zeroCurves,stokesRelative,rejects}
}
function benchmark(now){
 const g=D.map(grain),r=g.map(x=>rates(x,.5,2*x.tc)),dt=.01,pairs=[]
 function work(cached){
  const f=cached?r.map(([a,b])=>factor(a,b,dt)):null
  const x=Array.from({length:256},()=>g.map(()=>[.6,.4]))
  for(let k=0;k<64;k++)for(let i=0;i<x.length;i++)for(let j=0;j<g.length;j++)x[i][j]=step(...x[i][j],cached?f[j]:factor(...r[j],dt))
  return x
 }
 for(let i=0;i<5;i++){const t=[],v=[];for(const j of i%2?[1,0]:[0,1]){const start=now();for(let k=0;k<4;k++)v[j]=work(!!j);t[j]=now()-start}ok(same(v[0],v[1]),'cost equality');pairs.push(t)}
 return {pairs,medianRatio:pairs.map(([a,b])=>b/a).sort((a,b)=>a-b)[2],wins:pairs.filter(([a,b])=>b<a).length,memory:'NOT_RUN',factorCallsPerWork:[81920,5]}
}
if(require.main===module)console.log(JSON.stringify(process.argv.includes('--cost')?benchmark(()=>Number(process.hrtime.bigint())/1e6):science()))
module.exports={science,benchmark}
