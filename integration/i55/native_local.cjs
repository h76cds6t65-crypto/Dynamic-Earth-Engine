"use strict";
// Read pinned original material registry; reuse its material properties and E/D law.
const fs=require('node:fs'), crypto=require('node:crypto');
const raw=fs.readFileSync(process.argv[2]);
if(crypto.createHash('sha256').update(raw).digest('hex')!=='7a060081d86e8342acafc61514c7629406f6b679e67732e49a0b7d58a93a2c53')throw Error('kernel pin');
const source=raw.toString('utf8'), start=source.indexOf('function configurableFactory('), a=source.indexOf('for(let i=0;i<N;i++){let c=s[i];if(c.h){let tauMag',start), b=source.indexOf('\nfor(const [axis,a,b]',a);
if(start<0||a<0||b<0)throw Error('native local source identity');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const run=new Function(source.slice(0,source.indexOf('function legacyFactory()'))+`\nreturn function(config,s,dt,ocean){const ctx=materialContext(config,true),K=ctx.config.materials.length,N=s.length,G=9.81;const T=i=>{let c=s[i],u=c.q.map(v=>c.h?v/c.h:0),speed=Math.hypot(...u);return c.h?u.map(v=>v*(ctx.config.fluid.density*G*.025**2*speed/c.h**(1/3))):[0,0]};const A=i=>s[i].A;const rows=[];const request=(i,j,k,kind,v)=>{if(!Number.isFinite(v)||v<0)throw Error('demand');rows.push([i,kind,v])};`+source.slice(a,b).replace('if(c.h){','if(c.h&&!ocean[i]){')+`\nreturn rows}`)();
process.stdout.write(JSON.stringify(run(input.config,input.cells,input.dt,input.sea)));
