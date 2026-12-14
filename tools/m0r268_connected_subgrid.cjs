'use strict'
const ok=(v,m)=>{if(!v)throw Error(m)}
const sum=a=>a.reduce((a,b)=>a+b,0)
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
const safe=Number.isSafeInteger
function geometry(n,z,links){
 ok(safe(n)&&n>0&&n<=64&&z.length===n*n&&z.every(x=>safe(x)&&Math.abs(x)<=1000),'geometry')
 const seen=new Set(),edges=[]
 for(const [i,j,s] of links){
  ok(safe(i)&&safe(j)&&i>=0&&j>i&&j<z.length&&safe(s)&&Math.abs(s)<=1000,'edge')
  ok(j===i+n||(j===i+1&&Math.floor(i/n)===Math.floor(j/n)),'adjacency')
  const k=i*z.length+j;ok(!seen.has(k),'duplicate edge');seen.add(k)
  edges.push(Object.freeze([i,j,Math.max(z[i],z[j],s)]))
 }
 return Object.freeze({n,z:Object.freeze(z.slice()),edges:Object.freeze(edges)})
}
function fixture(n,seed){
 let s=seed;const r=m=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s%m}
 const z=Array.from({length:n*n},()=>r(11)-3),edges=[]
 for(let i=0;i<z.length;i++){
  if(i%n<n-1)edges.push([i,i+1,r(15)-2])
  if(i+n<z.length)edges.push([i,i+n,r(15)-2])
 }
 return geometry(n,z,edges)
}
function stage(H){ok(safe(H)&&Math.abs(H)<=10000,'stage')}
function bfs(g,H,tile=0){
 stage(H);const {n,z,edges}=g,N=z.length,adj=Array.from({length:N},()=>[]),seen=new Set(),rows=[]
 const tileId=i=>Math.floor(Math.floor(i/n)/tile)*(n/tile)+Math.floor(i%n/tile)
 for(const [i,j,b] of edges)if(b<H&&(!tile||tileId(i)===tileId(j))){adj[i].push(j);adj[j].push(i)}
 for(let i=0;i<N;i++)if(z[i]<H&&!seen.has(i)){
  const a=[i];seen.add(i)
  for(let k=0;k<a.length;k++)for(const j of adj[a[k]])if(!seen.has(j)){seen.add(j);a.push(j)}
  a.sort((a,b)=>a-b);rows.push(a)
 }
 return rows
}
function material(g,H,groups){
 const owner=Array(g.z.length).fill(-1)
 const components=groups.map(a=>{
  a.forEach(i=>owner[i]=a[0])
  return {id:a[0],cells:a,area:a.length,volume:sum(a.map(i=>H-g.z[i]))}
 })
 const apertures=g.edges.filter(e=>e[2]<H).map(([i,j,b])=>[i,j,H-b])
 return {components,apertures,volume:sum(components.map(c=>c.volume)),wetArea:sum(components.map(c=>c.area))}
}
function reference(g,H){return material(g,H,bfs(g,H))}
function uf(N){
 const p=Array.from({length:N},(_,i)=>i)
 const find=i=>{while(p[i]!==i){p[i]=p[p[i]];i=p[i]}return i}
 const join=(i,j)=>{i=find(i);j=find(j);if(i!==j)p[Math.max(i,j)]=Math.min(i,j)}
 return {find,join}
}
function topology(g,H){
 const U=uf(g.z.length)
 for(const [i,j,b] of g.edges)if(b<H)U.join(i,j)
 const m=new Map()
 for(let i=0;i<g.z.length;i++)if(g.z[i]<H){
  const k=U.find(i);if(!m.has(k))m.set(k,[]);m.get(k).push(i)
 }
 return [...m.values()].map(cells=>{
  const heights=cells.map(i=>g.z[i]).sort((a,b)=>a-b)
  return {id:cells[0],cells,area:cells.length,bedSum:sum(heights),min:heights[0],max:heights.at(-1)}
 })
}
class Cache{
 constructor(g){this.g=g;this.levels=[...new Set([...g.z,...g.edges.map(e=>e[2])])].sort((a,b)=>a-b);this.map=new Map()}
 key(H){let a=0,b=this.levels.length;while(a<b){const m=(a+b)>>1;if(this.levels[m]<H)a=m+1;else b=m}return a}
 query(H){
  stage(H);const k=this.key(H)
  if(!this.map.has(k)){
   this.map.set(k,{groups:topology(this.g,H),faces:this.g.edges.filter(e=>e[2]<H)})
  }
  const {groups,faces}=this.map.get(k),components=groups.map(({id,cells,area,bedSum})=>({id,cells,area,volume:area*H-bedSum}))
  return {components,apertures:faces.map(([i,j,b])=>[i,j,H-b]),volume:sum(components.map(c=>c.volume)),wetArea:sum(components.map(c=>c.area))}
 }
 // Exact rational inversion of storage on one fixed connected support.
 invert(H,id,V2){
  stage(H);ok(safe(V2)&&V2>0,'volume')
  const k=this.key(H);this.query(H);const c=this.map.get(k).groups.find(c=>c.id===id);ok(c,'owner')
  const num=V2+2*c.bedSum,den=2*c.area
  // Strictly above lower critical level, at or below next level.
  ok(k>0&&num>den*this.levels[k-1]&&(k===this.levels.length||num<=den*this.levels[k]),'outside fixed topology')
  return [num,den]
 }
}
function adaptive(g,H,tile,ref){
 ok(safe(tile)&&tile>0&&g.n%tile===0&&(tile&(tile-1))===0,'tile')
 const N=g.z.length,groups=bfs(g,H,tile),owners=Array(N).fill(-1),global=Array(N).fill(-1),labels=new Map()
 for(const c of ref.components){const concentration=1+(c.id%7);labels.set(c.id,concentration);for(const i of c.cells)global[i]=c.id}
 const states=groups.map((a,k)=>{
  a.forEach(i=>owners[i]=k)
  const id=global[a[0]];ok(a.every(i=>global[i]===id),'mixed disconnected owner')
  const volume=sum(a.map(i=>H-g.z[i])),tracer=volume*labels.get(id)
  return {id,cells:a,area:a.length,volume,tracer}
 })
 const u=uf(groups.length),cross=[]
 for(const [i,j,b] of g.edges)if(b<H&&owners[i]!==owners[j]){
  ok(owners[i]>=0&&owners[j]>=0,'dry crossface');u.join(owners[i],owners[j]);cross.push([i,j,H-b])
 }
 const totals=new Map()
 for(let k=0;k<states.length;k++){
  const s=states[k],root=u.find(k)
  if(!totals.has(root))totals.set(root,{id:s.id,area:0,volume:0,tracer:0})
  const d=totals.get(root);ok(d.id===s.id,'disconnected mixing');for(const key of ['area','volume','tracer'])d[key]+=s[key]
 }
 const result=[...totals.values()].sort((a,b)=>a.id-b.id),expected=ref.components.map(c=>({id:c.id,area:c.area,volume:c.volume,tracer:c.volume*labels.get(c.id)}))
 ok(same(result,expected),'remap ledger')
 // Split each owner using its known uniform concentration, then rebuild same owner.
 for(const s of states){
  const mass=s.cells.map(i=>(H-g.z[i])*labels.get(s.id))
  ok(sum(mass)===s.tracer,'split ledger')
 }
 return {owners:states.length,cross:cross.length,totals:result}
}
function controls(){
 const mk=(z)=>geometry(2,z,[[0,1,-3],[0,2,-3],[1,3,-3],[2,3,-3]])
 const a=mk([0,0,5,5]),b=mk([0,5,5,0])
 const A=reference(a,2),B=reference(b,2)
 ok(A.volume===B.volume&&A.wetArea===B.wetArea&&A.components.length===1&&B.components.length===2,'histogram topology')
 const ridge=geometry(2,[0,0,9,9],[[0,1,3]])
 ok(reference(ridge,3).components.length===2&&reference(ridge,4).components.length===1,'sill equality')
 ok(reference(ridge,0).volume===0,'dry')
 let rejected=0;const reject=f=>{let hit=false;try{f()}catch(e){hit=true}ok(hit,'negative accepted');rejected++}
 reject(()=>geometry(2,[0,0,0],[]));reject(()=>geometry(2,[0,0,0,0],[[0,1,0],[0,1,1]]))
 reject(()=>reference(a,NaN));reject(()=>adaptive(a,2,3,A));reject(()=>new Cache(a).invert(2,0,1000))
 const c=new Cache(a),old=c.query(2);try{a.z[0]=99}catch(e){rejected++}
 const edited=mk([9,0,5,5]);ok(same(c.query(2),old)&&new Cache(edited).query(2).volume!==old.volume,'immutable edit')
 ok(rejected===6,'immutable reject')
 return {sameHistogram:{volume:A.volume,components:[A.components.length,B.components.length]},sill:[2,1],rejected}
}
function science(){
 const rows=[];let queries=0,components=0,adaptiveChecks=0,inversions=0,owners=0,cross=0
 for(const n of [8,16,32])for(const seed of [3,17,53,101]){
  const g=fixture(n,seed),c=new Cache(g),stages=[]
  for(let H=-1;H<=17;H++){
   const a=reference(g,H),b=c.query(H);ok(same(a,b),'cached geometry');queries++;components+=a.components.length
   for(const v of a.components){
    const V2=2*v.volume-v.area;const [num,den]=c.invert(H,v.id,V2)
    ok(2*num===(2*H-1)*den,'inverse head')
    ok(2*sum(v.cells.map(i=>num-g.z[i]*den))===V2*den,'inverse direct volume');inversions++
   }
   const tiles=[1,2,4,8].map(tile=>{const r=adaptive(g,H,tile,a);adaptiveChecks++;owners+=r.owners;cross+=r.cross;return [tile,r.owners,r.cross]})
   stages.push({H,volume:a.volume,wetArea:a.wetArea,components:a.components.length,faces:a.apertures.length,tiles})
  }
  rows.push({n,seed,cacheEntries:c.map.size,stages})
 }
 return {controls:controls(),queries,components,inversions,adaptiveChecks,owners,cross,rows}
}
function benchmark(now){
 const g=fixture(32,53),levels=Array.from({length:19},(_,i)=>i-1),pairs=[]
 function run(cached){const c=new Cache(g),out=[];for(let rep=0;rep<8;rep++)for(const H of levels)out.push(cached?c.query(H):reference(g,H));return out}
 for(let k=0;k<5;k++){const t=[],r=[];for(const i of k%2?[1,0]:[0,1]){const start=now();r[i]=run(!!i);t[i]=now()-start}ok(same(r[0],r[1]),'benchmark mismatch');pairs.push(t)}
 const c=new Cache(g);levels.forEach(H=>c.query(H))
 return {pairs,medianRatio:pairs.map(([a,b])=>b/a).sort((a,b)=>a-b)[2],wins:pairs.filter(([a,b])=>b<a).length,queriesPerMode:8*levels.length,cacheEntries:c.map.size,memory:'NOT_RUN'}
}
if(require.main===module)console.log(JSON.stringify(process.argv.includes('--cost')?benchmark(()=>Number(process.hrtime.bigint())/1e6):science()))
module.exports={science,benchmark}
