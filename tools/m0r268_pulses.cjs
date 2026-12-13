'use strict'
// Controlled post-process on fixed original trajectories. No feedback into water.
const {check} = require('./m0r268_audit.cjs')
const {KG, sum, bounded} = require('./m0r268_coast.cjs')

function groups(width, frame, height, span) {
  check([1,2].includes(height) && [1,2].includes(span) &&
        width%height===0 && width%span===0, 'block geometry')
  const result = [], seen = new Set()
  function label(i) {
    return Math.floor(i / width / height)*width + Math.floor(i%width/span)
  }
  const wet = i => frame.before[i]>0n && !frame.sea.has(i)
  for (let i=0; i<width*width; i++) {
    if (seen.has(i) || !wet(i)) continue
    const q = [i]
    seen.add(i)
    for (let k=0; k<q.length; k++) {
      const j = q[k]
      for (const l of [j-width,j+width,j-1,j+1]) {
        if (l<0 || l>=width*width || label(l)!==label(i) || seen.has(l) || !wet(l)) continue
        seen.add(l)
        q.push(l)
      }
    }
    if (q.length>1) result.push(q)
  }
  return result
}

function pool(stock, before, blocks) {
  for (const ids of blocks) {
    let amount=0n, water=0n
    for (const i of ids) {
      amount+=stock.get(i) || 0n
      water+=before[i]
    }
    if (!amount) continue
    check(water>0n, 'dry block')
    let left=amount
    const ranks=ids.map(i => {
      const v=before[i]*amount
      const q=v/water
      left-=q
      return {i,q,r:v%water}
    })
    ranks.sort((a,b) => a.r===b.r ? a.i-b.i : a.r>b.r ? -1 : 1)
    check(left>=0n && left<BigInt(ids.length), 'remainder')
    for (const [rank,{i,q}] of ranks.entries()) {
      const next=q+(rank<Number(left) ? 1n : 0n)
      if (next) stock.set(i,next)
      else stock.delete(i)
    }
    check(sum(ids.map(i => stock.get(i) || 0n))===amount, 'mix closure')
  }
}

function pulses(run, indexed, height=1, span=1, reverse=false) {
  const {frames,geom,f}=run
  const sources = new Map(), first=frames[0]
  geom.parents.forEach((p,i) => {
    if (!sources.has(p)) sources.set(p,[])
    if (first.before[i] && !first.sea.has(i)) sources.get(p).push(i)
  })
  let inspected=0
  const plans=frames.map(frame => {
    const byDonor = new Map()
    const edges=frame.edges.filter(([i]) => !frame.sea.has(i))
    if (indexed) {
      for (const edge of edges) {
        const i=edge[0]
        if (!byDonor.has(i)) byDonor.set(i,[])
        byDonor.get(i).push(edge)
        inspected++
      }
    }
    const blocks=height*span===1 ? [] : groups(geom.width,frame,height,span)
    return {frame,edges,byDonor,blocks}
  })
  const data={}
  let total=0n
  const keys=Array.from(sources.keys()).sort()
  for (const key of reverse ? keys.reverse() : keys) {
    const open=sources.get(key)
    if (open.length!==f*f) continue
    let stock=new Map(open.map(i => [i,KG/BigInt(f*f)]))
    let outlet=0n, dry=0n, coast=0n
    const checkpoints=[]
    for (const [k,{frame,edges,byDonor,blocks}] of plans.entries()) {
      const {before,after,sea,postsea}=frame
      for (const i of stock.keys()) check(before[i]>0n && !sea.has(i), 'suspended source')
      pool(stock,before,blocks)
      const next=new Map(stock)
      function send([i,j,q]) {
        inspected++
        if (!stock.has(i)) return
        const a=stock.get(i)*q/before[i]
        if (!a) return
        next.set(i,bounded(next.get(i)-a))
        if (sea.has(j)) outlet+=a
        else next.set(j,(next.get(j) || 0n)+a)
      }
      if (indexed) {
        for (const i of stock.keys()) {
          const row=byDonor.get(i)
          if (row) for (const edge of row) send(edge)
        }
      } else {
        for (const edge of edges) send(edge)
      }
      for (const [i,v] of next) {
        if (!v) next.delete(i)
        else if (!after[i]) { dry+=v; next.delete(i) }
        else if (postsea.has(i)) { coast+=v; next.delete(i) }
      }
      stock=next
      check(sum([...stock.values()])+outlet+dry+coast===KG, 'per-source step closure')
      if ((k+1)%(frames.length/4)===0) checkpoints.push(String(outlet+coast))
    }
    data[key]={export_ng:String(outlet+coast), reset_ng:String(coast), dry_ng:String(dry),
               quarterExports:checkpoints, suspended:[...stock.entries()].sort((a,b)=>a[0]-b[0])
                 .map(([i,v]) => [i,String(v)])}
    total+=outlet+coast
  }
  return {work:inspected,output:{export_ng:String(total),sources:Object.fromEntries(
    Object.keys(data).sort().map(k => [k,data[k]]))}}
}

function compare(coarse, fine, prior) {
  const a=pulses(coarse,true).output
  const b=pulses(fine,true).output
  const same=(x,y) => JSON.stringify(x)===JSON.stringify(y)
  check(same(a,pulses(coarse,false).output) && same(b,pulses(fine,false).output), 'sparse mismatch')
  check(same(b,pulses(fine,true,1,1,true).output), 'source order')
  const old=prior.passive_exports_ng.map(BigInt)
  const keys=Object.keys(a.sources)
  const difference=(x,y) => BigInt(x.export_ng)-BigInt(y.export_ng)
  check(keys.length===22 && same(keys,Object.keys(b.sources)) && same(keys,prior.eligible_sources),
        'source membership')
  check(BigInt(a.export_ng)===old[0] && BigInt(b.export_ng)===old[1], 'historical passive totals')
  for (const k of keys) {
    check(difference(b.sources[k],a.sources[k])===BigInt(prior.source_delta_ng[k]), 'source delta '+k)
  }
  const rows=[]
  for (const [height,span] of [[1,1],[1,2],[2,1],[2,2]]) {
    const probe=pulses(fine,true,height,span).output
    check(same(probe,pulses(fine,false,height,span,true).output),'mixed traversal mismatch')
    if (height===1 && span===1) check(same(probe,b),'identity')
    const deltas=keys.map(k => difference(probe.sources[k],b.sources[k]))
    check(sum(deltas)===difference(probe,b),'source sum')
    rows.push({height,span,export_ng:probe.export_ng,delta_fine_ng:String(difference(probe,b)),
      delta_coarse_ng:String(difference(probe,a)),increased:deltas.filter(x => x>0n).length,
      decreased:deltas.filter(x => x<0n).length,
      sources:keys.map((k,i) => ({id:k,change_ng:String(deltas[i]),
        quarters:probe.sources[k].quarterExports,dry_ng:probe.sources[k].dry_ng,
        reset_ng:probe.sources[k].reset_ng}))})
  }
  return {sources:keys.length,coarse_ng:a.export_ng,fine_ng:b.export_ng,rows}
}
module.exports = {pulses,compare,pool,groups}
