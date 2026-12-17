"use strict";
// Same native material capacity and shear, projected on actual polygon faces.
const fs=require('node:fs'), crypto=require('node:crypto');
const raw=fs.readFileSync(process.argv[2]);
if(crypto.createHash('sha256').update(raw).digest('hex')!=='7a060081d86e8342acafc61514c7629406f6b679e67732e49a0b7d58a93a2c53')throw Error('kernel pin');
const source=raw.toString('utf8');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const ctx=new Function(source.slice(0,source.indexOf('function legacyFactory()'))+'\nreturn materialContext')()(input.config,true);
if(ctx.config.materials.length!==1||!ctx.config.materials[0].bedload)throw Error('single bedload material required');
const G=9.81,s=input.cells,dt=input.dt,ocean=input.sea;
const tau=s.map(c=>{let u=c.q.map(v=>c.h?v/c.h:0);return c.h?u.map(v=>v*(ctx.config.fluid.density*G*.025**2*Math.hypot(...u)/c.h**(1/3))):[0,0]});
const rows=[];
for(const [fi,a,b,L,nx,ny] of input.faces){
    if(b===null||ocean[a]||ocean[b])continue;
    const t=tau[a].map((v,k)=>(v+tau[b][k])*.5),mag=Math.hypot(...t),normal=t[0]*nx+t[1]*ny;
    const i=normal>=0?a:b,j=normal>=0?b:a;
    if(!s[i].A[0]||!s[i].h||!mag)continue;
    const v=dt*L*ctx.capacity(0,mag)*Math.abs(normal)/mag;
    if(!Number.isFinite(v)||v<0)throw Error('bedload demand');
    rows.push([fi,i,j,v]);
}
process.stdout.write(JSON.stringify(rows));
