'use strict'
const G=9.81, C=Math.sqrt(G), T=.4, threshold=.001
const ok=(v,m)=>{if(!v)throw Error(m)}
const sum=a=>a.reduce((x,y)=>x+y,0)
const abs=Math.abs
function wave(h,q){
 ok(Number.isFinite(h)&&Number.isFinite(q)&&h>=0&&(h>0||q===0),'invalid state')
 return h===0?[0,0]:[q/h,Math.sqrt(G*h)]
}
function face(h,q,H,Q){
 const [u,c]=wave(h,q),[v,d]=wave(H,Q)
 // Suppress unresolvable floating-point tail at the FACE, not in cell stocks.
 if(h<1e-280&&H<1e-280)return [0,0,Math.max(abs(u)+2*c,abs(v)+2*d)]
 const sl=!h?v-2*d:!H?u-c:Math.min(u-c,v-d)
 const sr=!h?v+d:!H?u+2*c:Math.max(u+c,v+d)
 const fl=q*u+.5*G*h*h,fr=Q*v+.5*G*H*H
 if(sl>=0)return [q,fl,Math.max(abs(sl),abs(sr))]
 if(sr<=0)return [Q,fr,Math.max(abs(sl),abs(sr))]
 return [(sr*q-sl*Q+sl*sr*(H-h))/(sr-sl),(sr*fl-sl*fr+sl*sr*(Q-q))/(sr-sl),Math.max(-sl,sr)]
}
function avg(a,b,t){
 const l=-C*t,r=2*C*t
 let h=Math.max(0,Math.min(b,l)-a),q=0
 const x=Math.max(a,l),y=Math.min(b,r)
 if(y>x){
  // h=(2C-x/t)^2/(9G); q=h*2(C+x/t)/3.
  // Integrate using y'=2C-x/t, q=2 y'^2(3C-y')/(27G)
  const A=2*C-x/t,B=2*C-y/t
  h+=t*(A**3-B**3)/(27*G)
  q+=2*t*(C*(A**3-B**3)-(A**4-B**4)/4)/(27*G)
 }
 return [h/(b-a),q/(b-a)]
}
function run(n,shared){
 ok([100,200,400,800].includes(n),'grid')
 const dx=10/n
 let h=Array.from({length:n},(_,i)=>i<n*0.4?1:0),q=Array(n).fill(0),s=h.map(x=>x*.25)
 let t=0,steps=0,evals=0,res=[0,0,0],maxC=0,minH=1,wet=0,bd=[0,0,0]
 const init=[sum(h)*dx,sum(q)*dx,sum(s)*dx]
 function flux(i){
  const a=Math.max(0,i-1),b=Math.min(n-1,i)
  const [w,p,speed]=face(h[a],q[a],h[b],q[b]);evals++
  const j=w>=0?a:b
  ok(h[j]>0||w===0,'dry donor')
  return [w,p,h[j]>0?w*(s[j]/h[j]):0,speed]
 }
 while(t<T){
  let f, left,right
  if(shared){f=Array.from({length:n+1},(_,i)=>flux(i));left=f.slice(0,n);right=f.slice(1)}
  else {left=Array.from({length:n},(_,i)=>flux(i));right=Array.from({length:n},(_,i)=>flux(i+1))}
  let speed=0
  for(let i=0;i<n;i++)speed=Math.max(speed,left[i][3],right[i][3])
  ok(speed>0,'zero speed')
  const dt=Math.min(.35*dx/speed,T-t),k=dt/dx
  const H=[],Q=[],S=[]
  for(let i=0;i<n;i++){
   const a=h[i]-k*(right[i][0]-left[i][0]),b=q[i]-k*(right[i][1]-left[i][1]),c=s[i]-k*(right[i][2]-left[i][2])
   ok(Number.isFinite(a)&&Number.isFinite(b)&&Number.isFinite(c)&&a>=0&&c>=0,'positivity')
   ok(a!==0||(b===0&&c===0),'dry residue')
   if(!h[i]&&a>0)wet++
   minH=Math.min(minH,a);maxC=Math.max(maxC,abs(c-.25*a))
   H.push(a);Q.push(b);S.push(c)
  }
  h=H;q=Q;s=S
  for(let j=0;j<3;j++)bd[j]+=dt*(left[0][j]-right[n-1][j])
  const totals=[sum(h)*dx,sum(q)*dx,sum(s)*dx]
  for(let j=0;j<3;j++){const e=abs(totals[j]-init[j]-bd[j]);res[j]=Math.max(res[j],e);ok(e<=1e-10,'ledger')}
  ok(maxC<=1e-12,'constant concentration')
  t+=dt;steps++;ok(steps<100000,'step limit')
 }
 const exact=h.map((_,i)=>avg(-4+i*dx,-4+(i+1)*dx,T))
 const errH=sum(h.map((v,i)=>abs(v-exact[i][0])))/sum(exact.map(v=>v[0]))
 const errQ=sum(q.map((v,i)=>abs(v-exact[i][1])))/sum(exact.map(v=>abs(v[1])))
 const vel=h.flatMap((v,i)=>v>=.05&&exact[i][0]>=.05?[abs(q[i]/v-exact[i][1]/exact[i][0])]:[])
 const last=h.reduce((a,v,i)=>v>=threshold?i:a,-1)
 const front=-4+(last+.5)*dx,analyticFront=T*(2*C-3*Math.sqrt(G*threshold))
 return {n,steps,t,dx,wet,minH,maxC,res,boundary:bd,depthL1:errH,dischargeL1:errQ,velocityMAE:sum(vel)/vel.length,velocityCells:vel.length,front,analyticFront,frontError:abs(front-analyticFront),h,q,s,evals}
}
function scientific(r){const {evals,...v}=r;return v}
function controls(){
 const a=avg(-4,6,T)
 ok(abs(a[0]*10-4)<1e-12,'analytic volume')
 ok(abs(a[1]*10-.5*G*T)<1e-12,'analytic momentum')
 const eps=1e-7
 ok(abs(avg(-C*T-eps,-C*T,T)[0]-1)<1e-10,'head continuity')
 ok(avg(2*C*T,2*C*T+eps,T)[0]===0,'dry front')
 const f=face(1,.2,1,.2),z=face(0,0,0,0)
 ok(abs(f[0]-.2)<1e-15&&abs(f[1]-(.04+.5*G))<1e-14&&z.every(v=>v===0),'constant flux')
 const p=face(1,.4,.2,-.1),r=face(.2,.1,1,-.4)
 ok(abs(p[0]+r[0])<1e-14&&abs(p[1]-r[1])<1e-14,'reflection')
 let rejects=0
 for(const args of [[-1,0,0,0],[0,1,1,0],[NaN,0,1,0]]){
  try{face(...args)}catch(e){rejects++}
 }
 ok(rejects===3,'negative controls')
 return {analyticVolume:a[0]*10,analyticMomentum:a[1]*10,checks:6,rejects}
}
function science(){
 const cases=[100,200,400,800].map(n=>{
  const a=run(n,false),b=run(n,true)
  ok(JSON.stringify(scientific(a))===JSON.stringify(scientific(b)),'face reuse mismatch')
  return {...scientific(b),evals:[a.evals,b.evals]}
 })
 const last=cases.at(-1)
 const monotone=['depthL1','dischargeL1'].every(key=>cases.slice(1).every((r,i)=>r[key]<cases[i][key]))
 const screen={monotone,depth:last.depthL1<=.03,discharge:last.dischargeL1<=.10,front:last.frontError<=.15,velocity:last.velocityMAE<=.35}
 return {controls:controls(),cases,screen,passed:Object.values(screen).every(Boolean)}
}
function benchmark(now){
 let pairs=[]
 for(let i=0;i<5;i++){
  const t=[],r=[]
  for(const j of i%2?[1,0]:[0,1]){
   const start=now();r[j]=run(400,!!j);t[j]=now()-start
  }
  ok(JSON.stringify(scientific(r[0]))===JSON.stringify(scientific(r[1])),'cost mismatch')
  pairs.push(t)
 }
 return {pairs,medianRatio:pairs.map(([a,b])=>b/a).sort((a,b)=>a-b)[2],wins:pairs.filter(([a,b])=>b<a).length,memory:'NOT_RUN'}
}
if(require.main===module)console.log(JSON.stringify(process.argv.includes('--cost')?benchmark(()=>Number(process.hrtime.bigint())/1e6):science()))
module.exports={science,benchmark}
