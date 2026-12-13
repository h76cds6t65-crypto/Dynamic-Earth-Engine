'use strict'
// Separate ledger on M268's exact water histories. Signs are fine minus coarse.
const {check} = require('./m0r268_audit.cjs')
const {abrupt,sum,bounded} = require('./m0r268_coast.cjs')
const SECOND = 1000000000

function fraction(n,d=1n) {
  check(d>0n,'positive denominator')
  let a=n<0n ? -n : n, b=d
  while (b) [a,b]=[b,a%b]
  return [n/a,d/a]
}
const add=([a,b],[c,d])=>fraction(a*d+c*b,b*d)
const round=([a,b])=>(a<0n?-1n:1n)*((2n*(a<0n?-a:a)+b)/(2n*b))

function split([w0,s0],[w1,s1]) {
  for (const [w,s] of [[w0,s0],[w1,s1]]) {
    bounded(w)
    bounded(s)
    check(w>0n || s===0n,'sediment without water')
  }
  const delta=s1-s0
  if (w0===0n || w1===0n) return [fraction(0n),fraction(0n),delta]
  const a=s0*w1, b=s1*w0, d=2n*w0*w1
  const volume=fraction((w1-w0)*(a+b),d)
  const concentration=fraction((b-a)*(w0+w1),d)
  const [n,den]=add(volume,concentration)
  check(n===den*delta,'per-bin identity')
  return [volume,concentration,0n]
}

function trace(run,expected,old) {
  const {report,geom,frames,f}=run
  const {size,parents}=geom
  const dt=report.dt_ns
  check([2,4].includes(f) && f===expected.factor && frames.length===expected.steps &&
        report.steps===frames.length && dt===expected.dt_ns && dt*frames.length===SECOND &&
        report.receipt_hash===expected.receipt_hash && report.state_hash===expected.state_hash &&
        report.trajectory_sha256===old.trajectory_sha256,'original controls')
  const side=BigInt(1000/f), mass=side*side*1000000n
  const initial=500n*mass*8n/5n
  const bed=Array(size).fill(initial), stock=Array(size).fill(0n)
  const rows=[]
  let totalW=0n, totalS=0n
  for (const [t,x] of frames.entries()) {
    const {before,after,edges,sea,postsea}=x
    check(sea.size===postsea.size && [...sea].every(i=>postsea.has(i)), 'mask change')
    const water=before.slice(), out=Array(size).fill(0n), next=stock.slice()
    const seen=new Set(), faces=[]
    for (const [i,j,q] of edges) {
      const key=Math.min(i,j)*size+Math.max(i,j)
      check(!seen.has(key) && i!==j && q>0n && !(sea.has(i)&&sea.has(j)), 'edge')
      seen.add(key)
      if (!sea.has(i)) { water[i]-=q; out[i]+=q }
      if (!sea.has(j)) water[j]+=q
    }
    for (let i=0; i<size; i++) {
      check(water[i]===after[i] && out[i]<=before[i],'water path')
      const loss=out[i]*side/10000n
      const erosion=loss<bed[i] ? loss : bed[i]
      bed[i]-=erosion
      next[i]+=erosion
      stock[i]=next[i]
    }
    for (const [i,j,q] of edges) {
      if (sea.has(i)) continue
      const solid=stock[i]*q/before[i]
      next[i]-=solid
      if (sea.has(j)) {
        check(parents[i]!==parents[j],'shore inside parent')
        faces.push([parents[i]+'>'+parents[j],q,solid])
        totalW+=q
        totalS+=solid
      } else next[j]+=solid
    }
    for (let i=0; i<size; i++) {
      const suspended=bounded(next[i])
      const full=after[i]*1000000000n
      const settling=10n*mass*BigInt(dt)
      const deposit=settling>=full ? suspended : suspended*settling/full
      bed[i]=bounded(bed[i]+deposit)
      stock[i]=suspended-deposit
      check(!postsea.has(i) || stock[i]===0n,'unaccounted reset')
    }
    check(sum(bed)+sum(stock)+totalS===initial*BigInt(size),'per-step ledger')
    rows.push({start:t*dt,end:(t+1)*dt,faces})
  }
  check(String(totalW)===report.water_out_ng && String(totalS)===report.export_ng &&
    totalS===BigInt(old.export_ng) && sum(stock)===BigInt(old.final_suspension_ng),'endpoint')
  return {factor:f,rows}
}

function validate(track) {
  const count=track.factor===2 ? 16 : track.factor===4 ? 64 : 0
  check(count>0 && track.rows.length===count,'step count')
  const dt=SECOND/count
  for (const [i,r] of track.rows.entries()) {
    check(r.start===i*dt && r.end===(i+1)*dt,'noncontiguous clock')
    for (const [edge,w,s] of r.faces) {
      check(/^r[0-4]c[0-4]>r[0-4]c[0-4]$/.test(edge) && bounded(w)>0n,'face record')
      bounded(s)
    }
  }
}

function ledger(track,n,pooled,indexed) {
  const span=SECOND/n
  const labels=pooled ? ['all'] : [...new Set(track.rows.flatMap(r=>r.faces.map(x=>x[0])))].sort()
  const bins=new Map()
  const key=(label,k)=>label+'@'+k
  for (const label of labels) for(let k=0;k<n;k++) bins.set(key(label,k),[0n,0n])
  let visits=0
  if (indexed) {
    for (const r of track.rows) {
      const k=Math.floor(r.start/span)
      check(r.end<=(k+1)*span,'split interval')
      for (const [label,w,s] of r.faces) {
        visits++
        const pair=bins.get(key(pooled?'all':label,k))
        pair[0]+=w
        pair[1]+=s
      }
    }
  } else {
    for (const label of labels) for(let k=0;k<n;k++) {
      const pair=bins.get(key(label,k))
      for (const r of track.rows) {
        if (r.start<k*span || r.end>(k+1)*span) continue
        for (const [l,w,s] of r.faces) {
          visits++
          if (pooled || label===l) {pair[0]+=w;pair[1]+=s}
        }
      }
    }
  }
  return {bins,visits}
}

function account(tracks,indexed) {
  check(tracks.length===2 && tracks[0].factor===2 && tracks[1].factor===4,'factor order')
  tracks.forEach(validate)
  const arrivals=tracks.map(t=>{
    const seen={}
    for (const r of t.rows) for (const [edge,w,s] of r.faces) {
      if (!seen[edge]) seen[edge]={water_ns:[r.start,r.end]}
      if (s && !seen[edge].sediment_ns) seen[edge].sediment_ns=[r.start,r.end]
    }
    return {factor:t.factor,events:t.rows.reduce((a,r)=>a+r.faces.length,0),first:seen}
  })
  let work=0
  const scales=[]
  for (const pooled of [true,false]) for (const n of [1,4,16]) {
    const [a,b]=tracks.map(t=>ledger(t,n,pooled,indexed))
    work+=a.visits+b.visits
    const keys=[...new Set([...a.bins.keys(),...b.bins.keys()])].sort()
    let v=fraction(0n), c=fraction(0n), other=0n, gap=0n, matched=0, onlyOne=0
    const bins=[]
    for (const k of keys) {
      const left=a.bins.get(k) || [0n,0n], right=b.bins.get(k) || [0n,0n]
      const [u,w,d]=split(left,right)
      if (left[0] && right[0]) matched++
      else if (left[0] || right[0]) onlyOne++
      v=add(v,u)
      c=add(c,w)
      other+=d
      gap+=right[1]-left[1]
      bins.push({key:k,water2:String(left[0]),sediment2:String(left[1]),
                 water4:String(right[0]),sediment4:String(right[1])})
    }
    const [num,den]=add(v,c)
    check(num===(gap-other)*den && gap===20108150784650n,'total identity')
    scales.push({pooled,windows:n,matched,onlyOne,waterTerm_ng:String(round(v)),
      ratioTerm_ng:String(round(c)),unmatched_ng:String(other),gap_ng:String(gap),
      rounding_ng:String(gap-other-round(v)-round(c)),bins})
  }
  return {work,output:{arrivals,scales}}
}

function capture(read,sha) {
  const pins={
  "evidence/M1e-alpha5-experiment-run01.json": "219cfe483d111494d94ac39ab9e50822414dd43dcbf2fea65522218f1244c8de",
  "evidence/M0R261-transport-summary.json": "0e4045adbc99fdb8c464902d90dc7f513d8577995917425239c3a506d7ae5bb7"
}
  const [initial,prior]=Object.entries(pins).map(([p,h])=>{
    const data=read(p)
    check(sha(data)===h,'reference hash')
    return JSON.parse(data)
  })
  return [2,4].map((f,i)=>trace(abrupt(f,sha),initial.refinement[i+1],prior.replay[i]))
}
module.exports={capture,account,split,validate,trace}
