'use strict'
// Run from the repository root. Exit 2 is a successful reproduction of a blocked gate.
const {audit,check} = require('./m0r268_audit.cjs')
const {abrupt,KG} = require('./m0r268_coast.cjs')
const {compare,pulses} = require('./m0r268_pulses.cjs')
const {paired} = require('./m0r268_pairs.cjs')
const INDEX_PATH = 'validation/m0r268_pins.json'

function asNG(value) {
  const [i,f=''] = String(value).split('.')
  check(/^\d+$/.test(i) && /^\d{0,12}$/.test(f), 'kg format')
  return BigInt(i)*KG+BigInt(f.padEnd(12,'0'))
}

function screen(masses) {
  const abs = n => n<0n ? -n : n
  check(masses.length===3 && masses.every(x => typeof x==='bigint' && x>=0n) &&
        masses[2]>0n,'three positive-control exports')
  const [a,b,c]=masses, gap=abs(c-b), previous=abs(b-a)
  return {gap_ng:String(gap),previous_ng:String(previous),denominator_ng:String(c),
    threshold:'1/10',strictShrink:gap<previous,passed:gap<previous && gap*10n<=c}
}

function science(read,sha) {
  const pins=read(INDEX_PATH)
  const {result}=audit(read,sha,pins)
  const files=JSON.parse(pins).files
  function reference(path) {
    const s=read(path)
    check(sha(s)===files[path], 'reference changed')
    return JSON.parse(s)
  }
  const legacy=reference('evidence/M1e-alpha5-experiment-run01.json')
  const r260=reference('evidence/M0R260-e005-e006-summary.json')
  const r261=reference('evidence/M0R261-transport-summary.json')
  const runs=[1,2,4].map(f => abrupt(f,sha))
  const masses=[]
  for (const [i,{report:r}] of runs.entries()) {
    const ref=legacy.refinement[i]
    for (const k of ['factor','steps','side_mm','dt_ns','divisor','state_hash','receipt_hash']) {
      check(r[k]===ref[k], k+' mismatch at '+r.factor)
    }
    for (const [k,value] of [['water_out',r.water_out_ng],['sediment_out',r.export_ng],
                              ['gross_erosion',r.gross_erosion_ng]]) {
      check(asNG(ref[k+'_kg'])===BigInt(value),'archived ng: '+k)
    }
    check(asNG(r260.original_exports_kg[i])===BigInt(r.export_ng),'M260')
    if (i) check(r.trajectory_sha256===r261.replay[i-1].trajectory_sha256 &&
      BigInt(r.export_ng)===BigInt(r261.replay[i-1].export_ng),'M261 trajectory')
    masses.push(BigInt(r.export_ng))
  }
  const gate=screen(masses)
  check(gate.passed===legacy.original_2_to_4_pass && !gate.passed &&
    BigInt(gate.gap_ng)===BigInt(r260.delta_ng.transport_export),'historical blocker')
  return {audit:result,coast:runs.map(r=>r.report),gate,
          passive:compare(runs[1],runs[2],r261)}
}

function benchmark(read,sha,now) {
  const index=read(INDEX_PATH)
  const verification=paired(indexed => {
    const {reads,result}=audit(read,sha,index,indexed)
    return {output:result,work:reads}
  },now)
  const fixed=abrupt(4,sha)
  const passive=paired(indexed=>pulses(fixed,indexed),now)
  return {verification,passive}
}

if (require.main===module) {
  const fs=require('node:fs'), crypto=require('node:crypto')
  const read=p=>fs.readFileSync(p,'utf8')
  const sha=s=>crypto.createHash('sha256').update(s,'utf8').digest('hex')
  const report=science(read,sha)
  if (process.argv.includes('--cost')) {
    const now=()=>Number(process.hrtime.bigint())/1e6
    report.cost=benchmark(read,sha,now)
  }
  console.log(JSON.stringify(report,null,2))
  if (!report.gate.passed || report.audit.admission!=='PASS') process.exitCode=2
}
module.exports={science,benchmark,screen,asNG,INDEX_PATH}
