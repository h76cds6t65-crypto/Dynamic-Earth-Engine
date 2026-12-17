"use strict";
const fs=require('node:fs'),crypto=require('node:crypto');
const raw=fs.readFileSync(process.argv[2]);
if(crypto.createHash('sha256').update(raw).digest('hex')!=='7a060081d86e8342acafc61514c7629406f6b679e67732e49a0b7d58a93a2c53')throw Error('kernel pin');
const expression='v?1/(1+dt*G*.025**2*Math.hypot(...q)/(v/area)**(7/3)):0';
if(raw.toString('utf8').split(expression).length!==3)throw Error('native friction expression');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const G=9.81,dt=input.dt;
if(!Number.isFinite(dt)||dt<=0||!Array.isArray(input.rows))throw Error('friction input');
const result=input.rows.map(([v,area,q])=>{
    if(!Number.isFinite(v)||v<0||!Number.isFinite(area)||area<=0||!Array.isArray(q)||q.length!==2||!q.every(Number.isFinite)||(!v&&q.some(Boolean)))throw Error('stock');
    const friction=v?1/(1+dt*G*.025**2*Math.hypot(...q)/(v/area)**(7/3)):0;
    if(!Number.isFinite(friction)||friction<0||friction>1)throw Error('factor');
    return friction;
});
process.stdout.write(JSON.stringify(result));
