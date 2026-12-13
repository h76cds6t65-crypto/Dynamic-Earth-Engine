'use strict'
// Split a long M265 invocation at world boundaries. No changed model or skipped event.
// Each process calls the original exercise() in a fresh temporary world.
const {check} = require('./m0r268_audit.cjs')
const stages = ['none','fixed','moving','demand','negative']
const refPath = 'validation/m0r265_e016_local_run.json'
const expectedRef = '35976bd24b9fff3e11af77cef8c6bdf3e567047329e2e519be916acecf5c0d13'
const source = 'b4905990479daaa9ba10f69b101ebb6ccb9580ab470a7ca836a49acac7727d93'
const pins = {
  "tools/experiment_m0r265_e016.py": "ff0899bc2202dfbad88b98e549b975c758f1c5c7896015ee1be2507405f09d72",
  "tools/experiment_m0r251_e047.py": "3b34ffb58efc6b26fe54dc712fd03d80c7bccb35e0f9ccdc9c9cc66d33a7e4e7",
  "src/e016_camera_observer.py": "ddea01dbfca7959fe3f8bfe665e144d75a5631541659415aada47f975303859d",
  "src/e015_selection.py": "ad3c3c0f7a400a2c6e426f3fe776361a100bd533a06c9deb01f5e1de1231c00c",
  "src/m0_v19.py": "4e20e09df4374601eb04a5de4f57bec9c940c3fe29ca414aa81f9bd2efd7148c",
  "src/globe_local_candidate.py": "8c2bb007578d157b6df8de3de086ad4dc293a7cfeca4ba839603f5ade5b38df2",
  "tools/experiment_m0r79_global_local.py": "990a86700d46e04887bb712e4bd80faebf03861d431eae796dd783a3bc284b20",
  "src/terrain_bundle_candidate.py": "2b0e119451940f82e9201d001453d9d4d96b7b5369cc152300b05afe3cf209ba",
  "src/m0.py": "de9e79dbc43ea770ac112e441d06ad873f8696efaf884335ada7d9154264a0f0"
}

const worker = `
import json, sys, tempfile
from hashlib import sha256
from tools.experiment_m0r265_e016 import exercise, SOURCE
from src.m0 import digest
if not __debug__:
    raise RuntimeError("assertions required")
stage=sys.argv[1]
raw_pin=sha256(SOURCE.read_bytes()).hexdigest()
if raw_pin!=sys.argv[2]:
    raise ValueError("source SHA")
negative=stage=='negative'
with tempfile.TemporaryDirectory() as d:
    row,_=exercise(d,'none' if negative else stage,drop=negative)
a=row['authority']
print(json.dumps(dict(stage=stage,source=raw_pin,authority_hash=digest(a),
    final=digest(a['final']),view_hash=digest(row['views']),
    boundaries=len(a['boundaries']),commits=len(a['receipts']),views=len(row['views']),
    publications=row['publications'],rejections=row['rejections'],residuals=row['residuals']),
    sort_keys=True))
`

function checkedRef(read,sha) {
  const ref=read(refPath)
  check(sha(ref)===expectedRef,'M265 evidence pin')
  for (const [name,hash] of Object.entries(pins)) check(sha(read(name))===hash,name)
  return JSON.parse(ref)
}

function join(records,ref) {
  const byStage = new Map(records.map(x=>[x.stage,x]))
  check(records.length===5 && byStage.size===5 && stages.every(k=>byStage.has(k)), 'stage roster')
  const hash=x=>typeof x==='string' && /^[a-f0-9]{64}$/.test(x)
  for (const [key,r] of byStage) {
    check(r.source===source && [r.final,r.view_hash,r.authority_hash].every(hash),'missing pin')
    const drop=key==='negative'
    check(r.boundaries===(drop ? 11 : 12) && r.commits===r.boundaries-1,'incomplete interval')
    if (drop) {
      check(r.publications===0 && r.views===0 && r.rejections===0 &&
            r.final!==byStage.get('none').final,'negative control')
      continue
    }
    for (const [k,v] of Object.entries(ref.modes[key])) check(r[k]===v,key+' '+k)
    check(r.final===byStage.get('none').final,'final authority')
    if (key==='moving' || key==='demand') check(r.view_hash===ref.moving_view_hash,'moving view')
  }
  return {result:'SEGMENTED_DIGEST_MATCH',authority:byStage.get('none').authority_hash,
          stages,original_repeat:ref.full_science_repeat,formal:'NOT_RUN'}
}

function runPart(mode,read,sha,spawn) {
  check(stages.includes(mode), 'unknown stage')
  checkedRef(read,sha)
  const row=JSON.parse(spawn(['-B','-c',worker,mode,source]))
  check(row.stage===mode && row.source===source, 'wrong world')
  return row
}

if (require.main===module) {
  const fs=require('node:fs'), crypto=require('node:crypto'), path=require('node:path')
  const {execFileSync}=require('node:child_process')
  const read=p=>fs.readFileSync(p,'utf8')
  const sha=s=>crypto.createHash('sha256').update(s,'utf8').digest('hex')
  const [op,value]=process.argv.slice(2)
  if (op==='--part') {
    const spawn=args=>execFileSync('python',args,{encoding:'utf8',env:{
      ...process.env,PYTHONHASHSEED:'0',PYTHONOPTIMIZE:'0',PYTHONDONTWRITEBYTECODE:'1',PROJ_NETWORK:'OFF'
    }})
    console.log(JSON.stringify(runPart(value,read,sha,spawn)))
  } else if (op==='--join') {
    const ref=checkedRef(read,sha)
    const records=stages.map(k=>JSON.parse(read(path.join(value,k+'.json'))))
    console.log(JSON.stringify(join(records,ref)))
  } else throw Error('--part none|fixed|moving|demand|negative or --join directory')
}
module.exports={join,checkedRef,runPart,stages,source}
