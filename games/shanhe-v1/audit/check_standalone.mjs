// Test the packaged rules, not the DOM or 3D renderer.
import {readFileSync} from 'node:fs';
import {createContext, Script} from 'node:vm';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const read = p => readFileSync(new URL('../'+p,import.meta.url),'utf8');
const html = read('page/human.html');
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const programs = scripts.map((s,i)=>new Script(s,{filename:'human.inline.'+i+'.js'}));
const ctx = createContext({TextEncoder,TextDecoder});
ctx.window=ctx;
const data = scripts.findIndex(s=>s.startsWith('window.VALLEY_DATA='));
assert.ok(data>=0);
programs[data].runInContext(ctx);
for(const name of ['life','core']){
  const content=read('web/'+name+'.js').trim();
  const i=scripts.findIndex(s=>s.trim()===content);
  assert.ok(i>=0,name);
  programs[i].runInContext(ctx);
}
const {W,EV,BD,LF}=ctx.VALLEY_DATA, V=ctx.Valley;
V.init(W,EV,BD,LF);
const clone=v=>JSON.parse(JSON.stringify(v));
let checks=0;
for(const role of ['shen-he','ye-lan','observer']){
  const left=new V.Game('river-valley-1',role);
  if(role==='ye-lan')left.send('policy',{kind:'MAINTAIN',v:'A',ex:'alice',lv:3});
  for(let i=0;i<18;i++)left.send('step');
  const save=clone(left.save());
  const right=V.Game.load(save);
  assert.equal(V.digest(left.s),V.digest(right.s)); checks++;
  const bad=clone(save);bad.cmds.pop();
  assert.throws(()=>V.Game.load(bad),e=>e.code==='SAVE_MISMATCH');
  for(let i=18;i<V.END;i++){
    left.send('step');right.send('step');
    assert.equal(V.digest(left.s),V.digest(right.s));checks++;
  }
  assert.equal(left.s.t,36);
}
console.log(JSON.stringify({html_sha256:createHash('sha256').update(html).digest('hex'),
  inline_scripts_parsed:scripts.length,roles:3,turns_per_role:V.END,reopen_at:18,
  state_comparisons:checks, differences:0, altered_saves_rejected:3,render:'NOT_RUN'},null,2));
