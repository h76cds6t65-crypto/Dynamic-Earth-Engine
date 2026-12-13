'use strict'
// Independent reimplementation of the pinned, synthetic M1e-alpha5 abrupt case.
// Only ASCII keys and integer values enter the Python-compatible receipt codec.
const {check} = require('./m0r268_audit.cjs')
const KG = 10n ** 12n
const NS = 10n ** 9n
const MAX = 2n ** 63n - 1n
const base = [
  [-1000,-1000,2000,3000,4000], [-1000,1000,2000,3000,4000],
  [3000,2000,-1000,2000,4000], [4000,3000,2000,3000,5000],
  [5000,4000,3000,4000,5000]
]
const sum = xs => xs.reduce((a,b) => a+b, 0n)
const lt = (a,b) => a < b ? -1 : a > b ? 1 : 0
const min = (a,b) => a < b ? a : b
const max = (a,b) => a > b ? a : b
function bounded(n) {
  check(typeof n === 'bigint' && n >= 0n && n <= MAX, 'ng out of range')
  return n
}

function canonical(x) {
  if (typeof x === 'bigint') return String(x)
  if (typeof x === 'string' || Number.isSafeInteger(x)) return JSON.stringify(x)
  if (Array.isArray(x)) return '[' + x.map(canonical).join(',') + ']'
  check(x !== null && typeof x === 'object', 'invalid record value')
  return '{' + Object.keys(x).sort().map(k => JSON.stringify(k) + ':' + canonical(x[k])).join(',') + '}'
}

function grid(f) {
  check([1,2,4].includes(f), 'registered factors only')
  const width = 5*f, size = width*width
  const ids = [], parents = [], z = [], boundary = [], faces = []
  const near = Array.from({length:size}, () => [])
  for (let i=0; i<size; i++) {
    const r = Math.floor(i/width), c = i%width
    const R = Math.floor(r/f), C = Math.floor(c/f)
    ids.push('r'+r+'c'+c)
    parents.push('r'+R+'c'+C)
    z.push(BigInt(base[R][C]))
    if (!r || !c || r===width-1 || c===width-1) boundary.push(i)
    for (const j of [c ? i-1 : -1, r ? i-width : -1]) {
      if (j<0) continue
      near[i].push(j)
      near[j].push(i)
      faces.push(ids[i]<ids[j] ? [i,j] : [j,i])
    }
  }
  const order = ([a,b],[c,d]) => lt(ids[a],ids[c]) || lt(ids[b],ids[d])
  faces.sort(order)
  const mask = (e,level) => {
    const q = boundary.filter(i => e[i]<=level), sea = new Set(q)
    for (let k=0; k<q.length; k++) {
      for (const j of near[q[k]]) {
        if (e[j]<=level && !sea.has(j)) { q.push(j); sea.add(j) }
      }
    }
    return sea
  }
  return {width,size,ids,parents,z,faces,order,mask}
}

function abrupt(f, sha, divisor=4) {
  check([4,8].includes(divisor), 'time divisor')
  const geom = grid(f)
  const {z,ids,parents,faces,order,mask,size} = geom
  const side = 1000n/BigInt(f), mass = side*side*1000000n
  const solid = mass*8n/5n, cap = NS*side*side/1000000n, dt = cap/BigInt(divisor)
  const rain = 10n*dt*side*side/1000000n
  const zero = () => Array(size).fill(0n)
  const dict = xs => Object.fromEntries(ids.map((k,i) => [k,xs[i]]))
  const names = sea => Array.from(sea,i => ids[i]).sort()
  const digest = value => sha(canonical(value))
  let e = z.slice(), sea = mask(e,0n), bed = Array(size).fill(solid*500n)
  let suspended = zero(), water = z.map((h,i) => sea.has(i) ? -h*mass :
    parents[i]==='r1c1' ? 100n*NS/BigInt(f*f) : 0n)
  const initialWater = sum(water), initialSolid = sum(bed)
  let seaIn=0n, seaOut=0n, exported=0n, rainfall=0n, gross=0n
  const frames=[], trajectory=[], receipts=[]

  function reconcile(level) {
    const old = sea
    sea = mask(e,level)
    let add=0n, out=0n, sed=0n
    for (const i of sea) {
      const target=(level-e[i])*mass
      add+=max(0n,target-water[i])
      out+=max(0n,water[i]-target)
      water[i]=bounded(target)
      sed+=suspended[i]
      suspended[i]=0n
    }
    seaIn+=add
    seaOut+=out
    exported+=sed
    return {inundated:names([...sea].filter(i => !old.has(i))),
            disconnected:names([...old].filter(i => !sea.has(i))),
            sea_in_ng:add,sea_out_ng:out,sediment_out_ng:sed}
  }

  reconcile(5000n)
  reconcile(0n)
  const out0=seaOut, sed0=exported
  const steps=Number(NS/dt)
  for (let t=0; t<steps; t++) {
    const before=water.map((v,i) => bounded(sea.has(i) ? v : v+rain))
    rainfall+=rain*BigInt(size-sea.size)
    const head=e.map((h,i) => h*mass+before[i])
    const delta=zero(), drains=zero(), moves=[], edges=[]
    let rounding=0
    for (const [a,b] of faces) {
      if ((sea.has(a) && sea.has(b)) || head[a]===head[b]) continue
      const [i,j]=head[a]>head[b] ? [a,b] : [b,a]
      const room=max(0n,head[i]-max(e[i],e[j])*mass)
      const flux=min(head[i]-head[j],room)*dt*(sea.has(i)!==sea.has(j) ? 2n : 1n)
      const q=flux/(8n*cap)
      if (flux%(8n*cap)) rounding++
      if (!q) continue
      if (sea.has(i)) seaIn+=q
      else { delta[i]-=q; drains[i]+=q }
      if (sea.has(j)) seaOut+=q
      else delta[j]+=q
      edges.push([i,j,q])
      const mode=sea.has(i) ? 'sea-in' : sea.has(j) ? 'sea-out' : 'internal'
      moves.push({source:ids[i],destination:ids[j],amount_ng:q,mode})
    }
    water=before.map((v,i) => {
      check(drains[i]<=v && (!suspended[i] || (v>0n && !sea.has(i))), 'donor')
      return bounded(v+delta[i])
    })
    const eroded=drains.map((q,i) => min(bed[i],q*side/10000n))
    const avail=eroded.map((v,i) => bounded(suspended[i]+v))
    gross+=sum(eroded)
    const sd=zero(), transfers=[]
    let outlet=0n
    for (const [i,j,q] of edges.slice().sort(order)) {
      if (sea.has(i)) continue
      const sent=avail[i]*q/before[i]
      sd[i]-=sent
      if (sea.has(j)) outlet+=sent
      else sd[j]+=sent
      if (sent) transfers.push({source:ids[i],destination:ids[j],amount_ng:sent})
    }
    const held=avail.map((v,i) => bounded(v+sd[i]))
    const deposit=held.map((v,i) => water[i] ? min(v,v*10n*dt*mass/(NS*water[i])) : v)
    bed=bed.map((v,i) => bounded(v-eroded[i]+deposit[i]))
    suspended=held.map((v,i) => bounded(v-deposit[i]))
    e=z.map((h,i) => h-500n+bed[i]/solid)
    exported+=outlet
    const rec={eroded_ng:dict(eroded),deposited_ng:dict(deposit),
               sediment_out_ng:outlet,sediment_transfers:transfers}
    const after=water.slice(), opening=sea
    const coast=reconcile(0n)
    check(sum(water)===initialWater+rainfall+seaIn-seaOut,'water closure')
    check(sum(bed)+sum(suspended)+exported===initialSolid,'solid closure')
    receipts.push(digest([moves,rec,coast,rounding]))
    frames.push({before,after,sea:opening,postsea:sea,edges})
    trajectory.push([dict(before),dict(after),moves,names(opening),names(sea),dict(water)])
  }
  const final={water_ng:dict(water),suspended_ng:dict(suspended),sea:names(sea),
    sea_in_ng:seaIn,sea_out_ng:seaOut,sediment_out_ng:exported,elevation_mm:dict(e),sea_level_mm:0}
  const report={factor:f,steps,side_mm:Number(side),dt_ns:Number(dt),divisor,
    state_hash:digest([final,dict(bed)]),receipt_hash:digest(receipts),
    trajectory_sha256:digest(trajectory),export_ng:String(exported-sed0),
    gross_erosion_ng:String(gross),water_out_ng:String(seaOut-out0),
    water_residual_ng:'0',solid_residual_ng:'0'}
  return {f,geom,frames,report}
}
module.exports = {grid, abrupt, canonical, KG, sum, bounded}
