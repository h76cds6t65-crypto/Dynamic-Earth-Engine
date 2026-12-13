'use strict'
const {audit,check,csv,unique} = require('../tools/m0r268_audit.cjs')
const {grid,canonical,bounded} = require('../tools/m0r268_coast.cjs')
const {pool,groups} = require('../tools/m0r268_pulses.cjs')
const {science,INDEX_PATH,screen,asNG} = require('../tools/replay_m0r268.cjs')
const camera = require('../tools/m0r268_camera.cjs')

function tests(read,sha) {
  const good=[]
  function test(name,fn) { fn(); good.push(name) }
  function reject(fn) {
    let refused=false
    try {fn()} catch {refused=true}
    check(refused,'accepted a negative control')
  }
  const eq=(a,b)=>check(JSON.stringify(a)===JSON.stringify(b),'equality')
  const index=read(INDEX_PATH)
  test('quoted fields and CRLF',()=>eq(csv('a,b\r\n1,"a,""b""\r\nc"\r\n'),[{a:'1',b:'a,"b"\nc'}]))
  test('malformed table',()=>{
    for (const x of ['id,id\na,b','id\n"x','id\n"y"x','a,b\n1']) reject(()=>csv(x))
  })
  test('duplicate or absent identity',()=>{
    reject(()=>unique([{id:'x'},{id:'x'}],'id'))
    reject(()=>unique([{id:'z'}],'id',['x']))
  })
  test('changed registry',()=>reject(()=>audit(k=>read(k)+' ',sha,index)))
  test('missing registry',()=>reject(()=>audit(()=>undefined,sha,index)))
  test('altered external index',()=>reject(()=>audit(read,sha,index+' ')))
  test('conflicting digest on cached path',()=>{
    // A synthetic pinned input lets us reach the cache-hit guard itself.
    const doc=JSON.parse(index)
    const tab=doc.tableNames[0]
    const key='validation/m0r219_evidence_index.json'
    const refs=JSON.parse(read(key))
    refs[0].references[0]={path:tab,sha256:'0'.repeat(64)}
    const raw=JSON.stringify(refs)
    doc.files[key]=sha(raw)
    const altered=JSON.stringify(doc)
    let code=''
    try {audit(p=>p===key ? raw : read(p),s=>s===altered ? sha(index) : sha(s),altered)}
    catch (e) {code=e.message}
    check(code==='conflicting evidence: '+tab,'conflict was not checked')
  })
  test('convergence threshold equality and strict shrink',()=>{
    check(screen([0n,9n,10n]).passed,'threshold equality')
    check(!screen([8n,9n,10n]).passed,'equal differences')
    check(!screen([0n,89n,100n]).passed,'over threshold')
    reject(()=>screen([10n,2n,0n]))
  })
  test('exact kg to ng',()=>{
    check(asNG(127.874548313755)===127874548313755n,'ng conversion')
    reject(()=>asNG('0.0000000000001'))
  })
  test('canonical integer ledger',()=>{
    eq(canonical([{z:3,a:9007199254740993n}]),'[{"a":9007199254740993,"z":3}]')
    reject(()=>canonical(1.5))
    for (const n of [-1n,2n**63n,0,false]) reject(()=>bounded(n))
  })
  test('fixture bounds',()=>{for (const n of [true,0,3,8,'2']) reject(()=>grid(n))})
  test('uniform tracer concentration',()=>{
    const q=new Map([[0,6n],[1,2n],[2,4n]])
    pool(q,[3n,1n,2n],[[1,2,0]])
    eq([...q.values()].map(String),['6','2','4'])
  })
  test('deterministic ng ties',()=>{
    const q=new Map([[3,2n]])
    pool(q,[1n,1n,1n,1n],[[3,2,0,1]])
    eq([...q.keys()],[0,1])
  })
  test('no mixing across dry or marine diagonal',()=>{
    const before=[1n,1n,0n,1n]
    eq(groups(2,{before,sea:new Set([1])},2,2),[])
    eq(groups(2,{before,sea:new Set()},1,1),[])
    eq(groups(2,{before,sea:new Set()},1,2),[[0,1]])
  })
  const ref=camera.checkedRef(read,sha)
  // These synthetic records exercise joining, never substitute for running Python.
  const rows=camera.stages.map(stage=>{
    const neg=stage==='negative'
    return {stage,source:camera.source,boundaries:neg?11:12,commits:neg?10:11,
      ...ref.modes[neg?'none':stage],final:(neg?'d':'b').repeat(64),view_hash:ref.moving_view_hash}
  })
  test('synthetic camera join out of order',()=>check(
    camera.join([...rows].reverse(),ref).formal==='NOT_RUN','camera scope'))
  test('camera missing or duplicate',()=>{
    reject(()=>camera.join(rows.slice(1),ref))
    reject(()=>camera.join([rows[0],...rows.slice(0,4)],ref))
  })
  test('camera controls',()=>{
    for (const [pos,change] of [[4,{final:rows[0].final}],[0,{boundaries:2}],
        [1,{authority_hash:'f'.repeat(64)}],[3,{publications:12}],[2,{view_hash:'f'.repeat(64)}],
        [4,{source:'bogus'}]]) {
      const bad=rows.slice()
      bad[pos]={...bad[pos],...change}
      reject(()=>camera.join(bad,ref))
    }
  })
  test('camera dispatch and argument rejection',()=>{
    const invoke=(key,fn)=>camera.runPart(key,read,sha,fn)
    eq(invoke('moving',args=>{eq(args.slice(-2),['moving',camera.source]);return JSON.stringify(rows[2])}),rows[2])
    reject(()=>invoke('none',()=>JSON.stringify(rows[1])))
    let called=false
    reject(()=>invoke('unexpected',()=>{called=true}))
    check(!called,'unknown mode dispatched')
  })
  test('indexed and scanned audit',()=>{
    const fast=audit(read,sha,index), slow=audit(read,sha,index,false)
    eq(fast.result,slow.result)
    check(fast.reads===183 && fast.reads<slow.reads,'read count')
  })
  test('reproduce all pinned outputs including negative screen',()=>{
    const actual=science(read,sha)
    eq(actual,JSON.parse(read('validation/m0r268_science.json')))
    check(!actual.gate.passed && actual.audit.admission==='BLOCKED' && actual.audit.matrix.length===26,
          'retained gate')
  })
  return {passed:good.length,checks:good,camera:'synthetic join controls only'}
}

if (require.main===module) {
  const fs=require('node:fs'), crypto=require('node:crypto')
  const read=p=>fs.readFileSync(p,'utf8')
  const sha=s=>crypto.createHash('sha256').update(s,'utf8').digest('hex')
  console.log(JSON.stringify(tests(read,sha),null,2))
}
module.exports={tests}
