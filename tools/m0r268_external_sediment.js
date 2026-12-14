"use strict";
const fixture={
  "settling": {
    "doi": "10.1002/2016WR020024",
    "table": 2,
    "rows": [
      [
        10,
        0.45,
        56
      ],
      [
        11,
        0.45,
        56
      ],
      [
        12,
        0.33,
        37
      ],
      [
        13,
        0.33,
        37
      ],
      [
        14,
        0.29,
        30.3
      ]
    ],
    "units": [
      "EXP",
      "mm",
      "mm/s"
    ],
    "note": "Quartz only; repeated grain classes share settling observations."
  },
  "bedload": {
    "doi": "10.1002/rvr2.90",
    "table": 1,
    "d50mm": 0.8,
    "widthM": 1,
    "units": [
      "group",
      "g/s",
      "dimensionless intensity",
      "dimensionless Shields"
    ],
    "rows": [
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
    "note": "Reported intensity derived from mass rate; Shields calculated, not independent direct shear measurement."
  },
  "transientTargets": {
    "doi": "10.1002/2022WR031934",
    "archive": "10.13020/cqtn-mw22",
    "status": "RAW_NOT_ACQUIRED",
    "table": 1,
    "d50mm": 0.42,
    "widthM": 2.75,
    "units": [
      "case",
      "Q m3/s",
      "h m",
      "U m/s",
      "Shields",
      "reported bedload m2/s",
      "bedform length m",
      "bedform height m",
      "migration m/s"
    ],
    "rows": [
      [
        "T23",
        1.26,
        0.81,
        0.57,
        0.23,
        0.00000105,
        0.59,
        0.036,
        0.00019
      ],
      [
        "T39",
        1.43,
        0.77,
        0.68,
        0.39,
        0.00000353,
        0.63,
        0.039,
        0.00037
      ],
      [
        "T48",
        1.57,
        0.79,
        0.72,
        0.48,
        0.00000739,
        0.92,
        0.055,
        0.0005
      ],
      [
        "T59",
        1.68,
        0.8,
        0.76,
        0.59,
        0.00001036,
        1.17,
        0.076,
        0.00057
      ]
    ],
    "note": "Reported volume convention and form drag require verification before direct comparison; raw temporal archive not acquired."
  }
};
function experiment(data){
const G=9.81,R=1.65,rho=2650,nu=1e-6,D=[.063,.125,.25,.5,1].map(v=>v/1000),check=(x,m)=>{if(!x)throw Error(m)},w=d=>R*G*d*d/(18*nu+Math.sqrt(.75*R*G*d**3)),phi=t=>3.97*Math.max(0,t-.0495)**1.5,scale=d=>Math.sqrt(R*G*d**3),nearest=d=>D.reduce((a,b)=>Math.abs(a-d)<=Math.abs(b-d)?a:b);
let native=D.map(d=>w(d)),old=D.map(d=>1.65*G*d*d/(18e-6+Math.sqrt(.75*1.65*G*d**3)));check(JSON.stringify(native)===JSON.stringify(old),"native settling");
let equivalence=[];for(let d of D.slice(3))for(let tau of [.2,.8,1.2,3]){let a=rho*phi(tau/(1650*G*d))*scale(d),b=2650*3.97*Math.max(0,tau/(1650*G*d)-.0495)**1.5*Math.sqrt(1.65*G*d**3);check(Math.abs(a-b)<1e-14,"capacity equivalence");equivalence.push({d,tau,a,b})}
function settle(cache){let memo=new Map(),calls=0;let rows=data.settling.rows.map(([id,mm,obs])=>{check(mm>0&&obs>0,"settling units");let d=mm/1000,pred;if(cache&&memo.has(d))pred=memo.get(d);else{pred=w(d)*1000;memo.set(d,pred);calls++}return {id,mm,obs,pred,relative:(pred-obs)/obs,nearestMM:nearest(d)*1000,nearestPred:w(nearest(d))*1000}});return {rows,calls}}
let a=settle(false),b=settle(true);check(JSON.stringify(a.rows)===JSON.stringify(b.rows),"cache equivalence");let unique=Array.from(new Map(b.rows.map(v=>[v.mm,v])).values()),mean=a=>a.reduce((x,y)=>x+y,0)/a.length,ss={rows:b.rows,unique,MAPE:mean(unique.map(v=>Math.abs(v.relative))),MAE_mm_s:mean(unique.map(v=>Math.abs(v.pred-v.obs))),maxRelative:Math.max(...unique.map(v=>Math.abs(v.relative))),calls:[a.calls,b.calls]};ss.pass=ss.MAPE<=.2&&ss.maxRelative<=.3;
let d=data.bedload.d50mm/1000,width=data.bedload.widthM;let br=data.bedload.rows.map(([id,gm,obs,theta])=>{check(gm>0&&obs>0&&theta>0&&d>0&&width>0,"bedload units");let pred=phi(theta),tau=1650*G*d*theta,nd=nearest(d),nativeTheta=tau/(1650*G*nd),nativeMass=phi(nativeTheta)*scale(nd)*rho*width*1000;return {id,theta,gm,obs,pred,relative:(pred-obs)/obs,ratio:pred/obs,pred_g_s:pred*scale(d)*rho*width*1000,tableIntensityFromMass:gm/1000/(rho*width*scale(d)),nearestMM:nd*1000,nativeTheta,nativeMass_g_s:nativeMass,pass:pred/obs>=.5&&pred/obs<=2}});let bs={rows:br,MAPE:mean(br.map(v=>Math.abs(v.relative))),MAE:mean(br.map(v=>Math.abs(v.pred-v.obs))),passed:br.filter(v=>v.pass).length,zero:br.filter(v=>v.pred===0).length,pass:br.every(v=>v.pass)};
return {settling:ss,bedload:bs,native,capacityEquivalence:equivalence,transientStatus:data.transientTargets.status,overall:ss.pass&&bs.pass?"LOCAL_CONSTITUTIVE_SCREEN_PASS":"EXTERNAL_CONSTITUTIVE_SCREEN_FAIL",scope:"Continuous diameter constitutive relation only, not coupled solver or transient calibration"}
}
if(typeof module!=="undefined")module.exports=()=>experiment(fixture);
if(typeof require!=="undefined"&&require.main===module)console.log(JSON.stringify(experiment(fixture)));
