'use strict'
const G=9.81,C=Math.sqrt(G),T=.4
const ok=(v,m)=>{if(!v)throw Error(m)}
const sum=a=>a.reduce((s,x)=>s+x,0),abs=Math.abs
function wave(h,q){ok(Number.isFinite(h)&&Number.isFinite(q)&&h>=0&&(h>0||q===0),'state');return h?[q/h,Math.sqrt(G*h)]:[0,0]}
function face(h,q,H,Q){
 const [u,c]=wave(h,q),[v,d]=wave(H,Q)
 if(h<1e-280&&H<1e-280)return [0,0,Math.max(abs(u)+2*c,abs(v)+2*d)]
 const sl=!h?v-2*d:!H?u-c:Math.min(u-c,v-d),sr=!h?v+d:!H?u+2*c:Math.max(u+c,v+d)
 const fl=q*u+.5*G*h*h,fr=Q*v+.5*G*H*H
 if(sl>=0)return [q,fl,Math.max(abs(sl),abs(sr))]
 if(sr<=0)return [Q,fr,Math.max(abs(sl),abs(sr))]
 return [(sr*q-sl*Q+sl*sr*(H-h))/(sr-sl),(sr*fl-sl*fr+sl*sr*(Q-q))/(sr-sl),Math.max(-sl,sr)]
}
function mm(a,b){return a>0&&b>0?Math.min(a,b):a<0&&b<0?Math.max(a,b):0}
function avg(a,b,t){
 const l=-C*t,r=2*C*t
 let h=Math.max(0,Math.min(b,l)-a),q=0
 const x=Math.max(a,l),y=Math.min(b,r)
 if(y>x){const A=2*C-x/t,B=2*C-y/t;h+=t*(A**3-B**3)/(27*G);q+=2*t*(C*(A**3-B**3)-(A**4-B**4)/4)/(27*G)}
 return [h/(b-a),q/(b-a)]
}
function build(U,shared){
 const [h,q,s]=U,n=h.length,dh=[],dq=[]
 for(let i=0;i<n;i++){
  const a=Math.max(0,i-1),b=Math.min(n-1,i+1),wet=Math.min(h[a],h[i],h[b])>=1e-12
  dh[i]=wet?mm(h[i]-h[a],h[b]-h[i])/2:0
  dq[i]=wet?mm(q[i]-q[a],q[b]-q[i])/2:0
 }
 let evals=0
 function f(i){
  const a=Math.max(0,i-1),b=Math.min(n-1,i)
  const [w,p,speed]=face(h[a]+dh[a],q[a]+dq[a],h[b]-dh[b],q[b]-dq[b])
  const j=w>=0?a:b;ok(h[j]>0||w===0,'donor')
  evals++
  return [w,p,h[j]?w*(s[j]/h[j]):0,speed]
 }
 let left,right
 if(shared){const fs=Array.from({length:n+1},(_,i)=>f(i));left=fs.slice(0,n);right=fs.slice(1)}
 else {left=Array.from({length:n},(_,i)=>f(i));right=Array.from({length:n},(_,i)=>f(i+1))}
 let speed=0
 for(let i=0;i<n;i++)speed=Math.max(speed,left[i][3],right[i][3])
 return {left,right,speed,evals}
}
function euler(U,F,dt,dx,cfl){
 if(dt*F.speed>cfl*dx*(1+1e-12))return null
 const [h,q,s]=U,n=h.length,k=dt/dx,V=[[],[],[]]
 for(let i=0;i<n;i++){
  const v=U.map((a,j)=>a[i]-k*(F.right[i][j]-F.left[i][j]))
  if(!v.every(Number.isFinite)||v[0]<0||v[2]<0||(!v[0]&&(v[1]!==0||v[2]!==0)))return null
  for(let j=0;j<3;j++)V[j].push(v[j])
 }
 return {V,bd:[0,1,2].map(j=>dt*(F.left[0][j]-F.right[n-1][j]))}
}
function run(n,cfl,shared){
 const dx=10/n
 let U=[Array.from({length:n},(_,i)=>i<n*.4?1:0),Array(n).fill(0),Array.from({length:n},(_,i)=>i<n*.4?.25:0)]
 let t=0,steps=0,evals=0,retries=0,bd=[0,0,0],res=[0,0,0],maxC=0,wet=0
 const init=U.map(a=>sum(a)*dx)
 while(t<T){
  const f=build(U,shared);evals+=f.evals;let dt=Math.min(cfl*dx/f.speed,T-t),accepted=false
  for(let r=0;r<=20;r++){
   const a=euler(U,f,dt,dx,cfl)
   let b=null
   if(a){const g=build(a.V,shared);evals+=g.evals;b=euler(a.V,g,dt,dx,cfl)}
   if(a&&b){
    const V=U.map((a,j)=>a.map((v,i)=>.5*v+.5*b.V[j][i]))
    if(V[0].every((v,i)=>v>0||(V[1][i]===0&&V[2][i]===0))){
     for(let i=0;i<n;i++){if(!U[0][i]&&V[0][i]>0)wet++;maxC=Math.max(maxC,abs(V[2][i]-.25*V[0][i]))}
     U=V;for(let j=0;j<3;j++)bd[j]+=.5*(a.bd[j]+b.bd[j])
     accepted=true;break
    }
   }
   dt*=.5;retries++
  }
  ok(accepted,'retry limit');t+=dt;steps++;ok(steps<100000,'step limit')
  const total=U.map(a=>sum(a)*dx)
  for(let j=0;j<3;j++){const e=abs(total[j]-init[j]-bd[j]);res[j]=Math.max(res[j],e);ok(e<=1e-10,'ledger')}
  ok(maxC<=1e-12,'uniform concentration')
 }
 const [h,q,s]=U,exact=h.map((_,i)=>avg(-4+i*dx,-4+(i+1)*dx,T))
 const depthL1=sum(h.map((x,i)=>abs(x-exact[i][0])))/sum(exact.map(x=>x[0]))
 const dischargeL1=sum(q.map((x,i)=>abs(x-exact[i][1])))/sum(exact.map(x=>abs(x[1])))
 const vel=h.flatMap((v,i)=>v>=.05&&exact[i][0]>=.05?[abs(q[i]/v-exact[i][1]/exact[i][0])]:[])
 const front=-4+(h.reduce((j,v,i)=>v>=.001?i:j,-1)+.5)*dx,analyticFront=T*(2*C-3*Math.sqrt(G*.001))
 return {n,cfl,steps,retries,wet,t,depthL1,dischargeL1,velocityMAE:sum(vel)/vel.length,front,analyticFront,frontError:abs(front-analyticFront),res,maxC,bd,h,q,s,evals}
}
function physical(r){const {evals,...v}=r;return v}
function controls(){
 ok(mm(1,2)===1&&mm(-1,-2)===-1&&mm(1,-1)===0&&mm(0,2)===0,'minmod')
 for(const h of [0,1]){
  const U=[[h,h,h],[0,0,0],[.25*h,.25*h,.25*h]],F=build(U,true)
  const a=euler(U,F,.01,1,.25)
  ok(a&&JSON.stringify(U)===JSON.stringify(a.V),'constant')
 }
 const U=[[1,0],[0,0],[.25,0]],before=JSON.stringify(U)
 ok(euler(U,build(U,true),10,1,.25)===null&&JSON.stringify(U)===before,'reject unchanged')
 const a=face(1,.4,.2,-.1),b=face(.2,.1,1,-.4)
 ok(abs(a[0]+b[0])<1e-14&&abs(a[1]-b[1])<1e-14,'reflection')
 return {passed:5}
}
function science(){
 const cases=[100,200,400,800].map(n=>{
  const a=run(n,.25,false),b=run(n,.25,true)
  ok(JSON.stringify(physical(a))===JSON.stringify(physical(b)),'shared equality')
  return {...physical(b),evals:[a.evals,b.evals]}
 })
 const temporal=[.125,.0625].map(cfl=>run(400,cfl,true)),last=cases.at(-1)
 const screen={monotone:['depthL1','dischargeL1'].every(k=>cases.slice(1).every((r,i)=>r[k]<cases[i][k])),depth:last.depthL1<=.03,discharge:last.dischargeL1<=.10,velocity:last.velocityMAE<=.35,front:last.frontError<=.15}
 return {controls:controls(),cases,temporal,screen,passed:Object.values(screen).every(Boolean)}
}
function benchmark(now){
 const pairs=[]
 for(let i=0;i<5;i++){const t=[],r=[];for(const j of i%2?[1,0]:[0,1]){const start=now();r[j]=run(400,.25,!!j);t[j]=now()-start}ok(JSON.stringify(physical(r[0]))===JSON.stringify(physical(r[1])),'cost equality');pairs.push(t)}
 return {pairs,medianRatio:pairs.map(([a,b])=>b/a).sort((a,b)=>a-b)[2],wins:pairs.filter(([a,b])=>b<a).length,memory:'NOT_RUN'}
}
if(require.main===module)console.log(JSON.stringify(process.argv.includes('--cost')?benchmark(()=>Number(process.hrtime.bigint())/1e6):science()))
module.exports={science,benchmark}
