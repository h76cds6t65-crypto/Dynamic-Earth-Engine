"use strict";
// Trusted fixed-source bridge; no arbitrary caller code or module selection.
const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
const raw=fs.readFileSync(path.join(__dirname,"m0r268_material_registry.js"));
if(crypto.createHash("sha256").update(raw).digest("hex")!=="7a060081d86e8342acafc61514c7629406f6b679e67732e49a0b7d58a93a2c53")throw Error("kernel pin");
let source=raw.toString("utf8"),start=source.indexOf("function configurableFactory(config,cached=true){"),end=source.indexOf("function science()",start);
if(start<0||end<0)throw Error("kernel structure");
let body=source.slice(start,end);
function replace(a,b){if(body.split(a).length!==2)throw Error("kernel transform");body=body.replace(a,b)}
replace("function configurableFactory(config,cached=true){","function configurableFactory(config,cached=true,dx=.25,initialPorosity=.25){");
replace("const DX=.25,area=DX*DX,vec=","const DX=dx,area=DX*DX,vec=");
replace("phi=[.25,.4,.5]","phi=[initialPorosity,.4,.5]");
source=source.slice(0,start)+body+source.slice(end);
const factory=new Function(source+"\nreturn configurableFactory;")();
const input=JSON.parse(fs.readFileSync(0,"utf8"));
if(input.n!==10||input.dx!==.5||input.initialPorosity!==1-1600/2650||!Number.isSafeInteger(input.dt_ns)||input.dt_ns<=0||!Number.isSafeInteger(input.epoch))throw Error("bridge support");
const engine=factory(input.config,input.cached,input.dx,input.initialPorosity);
const result=engine.step2(input.cells,input.n,input.dt_ns/1e9,input.epoch,input.cached,input.inject===true);
process.stdout.write(JSON.stringify({result,propertyCalls:engine.ctx.calls()}));
