'use strict'
const {capture,account,split,validate} = require('./m0r268_outlet.cjs')
const {check} = require('./m0r268_audit.cjs')
const {paired} = require('./m0r268_pairs.cjs')

function tests(tracks) {
  const passed=[]
  function ok(name,v) {check(v,name);passed.push(name)}
  function reject(name,fn) {
    try {fn()} catch {passed.push(name);return}
    throw Error(name)
  }
  const same=(a,b)=>a[0]===b && a[1]===1n
  const rate=split([4n,8n],[6n,12n])
  ok('constant ratio',same(rate[0],4n) && same(rate[1],0n))
  const flow=split([8n,7n],[8n,2n])
  ok('constant water',same(flow[0],0n) && same(flow[1],-5n))
  ok('only fine',split([0n,0n],[2n,3n])[2]===3n)
  ok('only coarse',split([2n,3n],[0n,0n])[2]===-3n)
  ok('both dry',split([0n,0n],[0n,0n])[2]===0n)
  reject('dry sediment',()=>split([0n,2n],[1n,2n]))
  reject('swapped tracks',()=>account([...tracks].reverse(),true))
  const [track]=tracks, rows=track.rows
  const invalid=(name,items)=>reject(name,()=>validate({...track,rows:items}))
  invalid('missing',rows.slice(1))
  invalid('reordered',[rows[1],rows[0],...rows.slice(2)])
  invalid('duplicate',[rows[0],...rows.slice(0,-1)])
  invalid('clock',[{...rows[0],end:rows[0].end+1},...rows.slice(1)])
  const a=account(tracks,false),b=account(tracks,true)
  ok('all six exact ledgers',a.output.scales.length===6 &&
     JSON.stringify(a.output)===JSON.stringify(b.output))
  return passed
}

function chart(output) {
  const rows=output.scales.find(x=>x.pooled && x.windows===16).bins.slice()
  rows.sort((a,b)=>Number(a.key.slice(4))-Number(b.key.slice(4)))
  const series=name=>rows.map(r=>Number(BigInt(r[name+'4'])-BigInt(r[name+'2']))/1e12)
  const svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="705" viewBox="0 0 1100 705" role="img" aria-labelledby="title desc">',
    '<title id="title">Fine minus coarse outlet mass by common time window</title>',
    '<desc id="desc">Water turns negative in window 8. Sediment turns negative in window 12. The sediment gap peaks at 21.986 kg by 687.5 ms.</desc>',
    '<rect width="1100" height="705" fill="#f9faf7"/>',
    '<g font-family="system-ui, sans-serif" fill="#172e41">']
  function text(x,y,label,size=15,weight=400,anchor='start') {
    svg.push('<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+weight+
             '" text-anchor="'+anchor+'">'+label+'</text>')
  }
  text(50,42,'DYNAMIC EARTH ENGINE    /    M268    /    M1e-alpha5',15,650)
  text(50,82,'The water gap reverses before the sediment gap',30,700)
  text(50,110,'Exported mass in each 62.5 ms window. Fine (250 mm) minus coarse (500 mm), summed across four outlets.',16)
  function panel(key,label,base,k,ticks,digits) {
    text(50,base-151,label,19,650)
    for (const v of ticks) {
      const y=base-v*k
      svg.push('<path d="M106 '+y+' H1020" stroke="'+(v?'#d4dede':'#617681')+'"/>')
      text(95,y+5,String(v),13,400,'end')
    }
    series(key).forEach((value,i)=>{
      const x=116+i*56.5, y=base-value*k
      const fill=value>0?'#06776e':'#b14929'
      svg.push('<rect x="'+x+'" y="'+Math.min(y,base)+'" width="37" height="'+
          Math.abs(k*value)+'" fill="'+fill+'"><title>Window '+(i+1)+': '+value.toFixed(8)+' kg</title></rect>')
      text(x+18.5,y+(value<0?18:-7),value.toFixed(digits),12,500,'middle')
    })
  }
  panel('water','Water difference (kg)',310,0.38,[0,100,200,300],1)
  panel('sediment','Sediment difference (kg)',530,32,[-1,0,1,2,3],2)
  for (let i=0;i<=16;i+=2) text(106+i*56.5,595,String(i*62.5),14,450,'middle')
  text(558,624,'Elapsed time (ms)',15,550,'middle')
  const sed=series('sediment')
  const total=n=>sed.slice(0,n).reduce((a,b)=>a+b,0).toFixed(3)
  text(50,662,'Accumulated sediment gap     '+total(8)+' kg at 500 ms     /     '+total(11)+' kg at 687.5 ms     /     '+total(16)+' kg at 1 s',17,650)
  text(50,688,'Synthetic coupled trajectory. A sign change between intervals does not establish causal delay.',14)
  svg.push('</g></svg>')
  return svg.join('\n')+'\n'
}

function measure(tracks,now) {
  return paired(indexed=>{
    let result
    for(let i=0;i<8;i++) result=account(tracks,indexed)
    return {output:result.output,work:8*result.work}
  },now)
}

if (require.main===module) {
  const fs=require('node:fs'), crypto=require('node:crypto')
  const read=p=>fs.readFileSync(p,'utf8')
  const sha=s=>crypto.createHash('sha256').update(s,'utf8').digest('hex')
  const tracks=capture(read,sha)
  const checks=tests(tracks)
  const report=account(tracks,true).output
  check(JSON.stringify(report)===JSON.stringify(JSON.parse(read('validation/m0r268_outlets.json'))),
    'pinned bins')
  check(chart(report)===read('docs/m0r268_outlets.svg'),'chart changed')
  if (process.argv.includes('--svg')) process.stdout.write(chart(report))
  else if (process.argv.includes('--cost')) console.log(JSON.stringify(measure(tracks,()=>Number(process.hrtime.bigint())/1e6)))
  else console.log(JSON.stringify({checks,report},null,2))
}
module.exports={tests,chart,measure}
