"use strict";
const data={
  "devSettling": [
    {
      "id": 11,
      "d": 0.45,
      "w": 56,
      "rho": 2650
    },
    {
      "id": 13,
      "d": 0.33,
      "w": 37,
      "rho": 2650
    },
    {
      "id": 14,
      "d": 0.29,
      "w": 30.3,
      "rho": 2650
    }
  ],
  "devBed": [
    [
      1,
      0.043,
      0.000178,
      0.0414
    ],
    [
      2,
      0.101,
      0.00042,
      0.0446
    ],
    [
      3,
      0.364,
      0.00151,
      0.0504
    ],
    [
      4,
      0.413,
      0.00171,
      0.051
    ],
    [
      5,
      0.529,
      0.00219,
      0.0523
    ],
    [
      6,
      1.307,
      0.00542,
      0.0579
    ],
    [
      7,
      1.794,
      0.00744,
      0.06
    ],
    [
      8,
      2.438,
      0.0101,
      0.0624
    ]
  ],
  "indSettling": [
    {
      "id": "Koomans T2.3 quartz",
      "d": 0.129,
      "w": 12,
      "rho": 2430
    },
    {
      "id": "Koomans T2.3 zircon",
      "d": 0.115,
      "w": 27,
      "rho": 4400
    },
    {
      "id": "Koomans T2.6 quartz",
      "d": 0.28,
      "w": 41,
      "rho": 2650
    }
  ],
  "indMotion": [
    0.021,
    0.029,
    0.032,
    0.035,
    0.042
  ],
  "sources": {
    "settling": "https://geoweb.uwyo.edu/geol5330/FergusonChurch_GrainSettling_JSR04.pdf p934",
    "indSettling": "https://pure.rug.nl/ws/portalfiles/portal/3122144/c2.pdf pp23,32",
    "bedload": "https://personalpages.manchester.ac.uk/staff/david.d.apsley/hydraulics/bedload.pdf",
    "factor": "https://ponce.sdsu.edu/onlineeinsteinbrown.php",
    "motion": "https://doi.org/10.1029/2019JF005140",
    "alternativeArchive": "https://doi.org/10.5061/dryad.34tmpg4nk"
  }
};
function experiment(data){
const G=9.81,nu=1e-6,check=(x,m)=>{if(!x)throw Error(m)},mean=a=>a.reduce((x,y)=>x+y,0)/a.length,settle=(d,r,c1,c2)=>{check(d>0&&r>0&&c1>0&&c2>0,"invalid settling");return r*G*d*d/(c1*nu+Math.sqrt(.75*c2*r*G*d**3))},props=(d,r=1.65)=>{check(d>0&&r>0,"diameter");let B=36*nu**2/(r*G*d**3),ds=d*Math.cbrt(r*G/nu**2),critical=ds<=4?.24/ds:ds<=10?.14*ds**(-.64):ds<=20?.04*ds**(-.1):ds<=150?.013*ds**.29:.056;return {d,ds,K:(2/3)/(Math.sqrt(2/3+B)+Math.sqrt(B)),critical,scale:Math.sqrt(r*G*d**3)}},laws={WP:(t,p)=>3.97*Math.max(0,t-.0495)**1.5,EB:(t,p)=>t===0?0:t<.182?p.K*Math.exp(-.391/t)/.465:40*p.K*t**3,VR:(t,p)=>.053/p.ds**.3*Math.max(0,t/p.critical-1)**2.1};
function settling(rows,c1,c2){let a=rows.map(v=>({...v,pred:1000*settle(v.d/1000,v.rho/1000-1,c1,c2)})).map(v=>({...v,rel:(v.pred-v.w)/v.w}));let MAPE=mean(a.map(v=>Math.abs(v.rel))),max=Math.max(...a.map(v=>Math.abs(v.rel)));return {rows:a,MAPE,max,pass:MAPE<=.2&&max<=.3}}
let settlingResults=[[18,1],[20,1.1],[24,1.2]].map(([c1,c2])=>({c1,c2,development:settling(data.devSettling,c1,c2),independent:settling(data.indSettling,c1,c2)}));let bed=Object.entries(laws).map(([name,law])=>{let p=props(.0008),rows=data.devBed.map(([id,gm,obs,t])=>{let pred=law(t,p);return {id,t,obs,pred,ratio:pred/obs,rel:(pred-obs)/obs,pass:pred/obs>=.5&&pred/obs<=2}}),motion=data.indMotion.map(t=>({t,pred:law(t,props(.0011))}));let prev=0;for(let i=0;i<=1000;i++){let v=law(i*.0001,p);check(Number.isFinite(v)&&v>=prev-1e-15&&v>=0,"monotonic");prev=v}check(law(0,p)===0,"zero");return {name,rows,MAPE:mean(rows.map(v=>Math.abs(v.rel))),passed:rows.filter(v=>v.pass).length,zero:rows.filter(v=>v.pred===0).length,developmentPass:rows.every(v=>v.pass),motion,motionPass:motion.every(v=>v.pred>0),independentQuantitative:"NOT_RUN"}});
let interpolation=Object.entries(laws).map(([name,law])=>{let d=.0008,l=.0005,h=.001,weights=[(d-l)/(h-l),Math.log(d/l)/Math.log(h/l)],rows=data.devBed.map(([id,gm,obs,t])=>{let mass=dd=>{let p=props(dd);return law(t*d/dd,p)*p.scale*2650*1000},exact=mass(d),nearest=mass(h),mixed=weights.map(w=>{check(w>=0&&w<=1&&1-w+w===1,"weights");return (1-w)*mass(l)+w*mass(h)});return {id,measured:gm,exact,nearest,linear:mixed[0],log:mixed[1]}});return {name,weights,rows,MAE_to_continuous:Object.fromEntries(["nearest","linear","log"].map(key=>[key,mean(rows.map(v=>Math.abs(v[key]-v.exact)))]))}});
function cacheRun(cache){let m=new Map(),calls=0,out=[];for(let i=0;i<100;i++)for(let d of [.0005,.0008,.001,.0008]){let p;if(cache&&m.has(d))p=m.get(d);else{p=props(d);m.set(d,p);calls++}out.push(Object.values(laws).map(l=>l(.001*(i+1),p)))}return {out,calls}}let a=cacheRun(false),b=cacheRun(true);check(JSON.stringify(a.out)===JSON.stringify(b.out),"cache");return {settlingResults,bed,interpolation,cache:{direct:a.calls,cached:b.calls,equal:true},status:"RESEARCH_CANDIDATES_NOT_ADOPTED",transient:"NOT_RUN"}}
if(typeof module!=="undefined")module.exports=()=>experiment(data);
if(typeof require!=="undefined"&&require.main===module)console.log(JSON.stringify(experiment(data)));
