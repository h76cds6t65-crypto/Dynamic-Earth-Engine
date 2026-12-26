// Offline probe of v1's storage adapter. No browser profile, network or actual player data.
import {readFileSync} from 'node:fs';
import {createContext,runInContext} from 'node:vm';
import assert from 'node:assert/strict';
const root = new URL('../page/', import.meta.url);
const load = file => readFileSync(new URL(file, root), 'utf8');
const storage = new Map();
async function open(config) {
  let key;
  const ctx = createContext({
    localStorage: {getItem(k){key=k; return storage.get(k) ?? null},setItem(k,v){storage.set(k,v)}},
    fetch: async () => ({ok:false}), TextEncoder,
    RuleStore: {now: () => config}, __map: {paint(){},hud(){}}, Shell:{ready(){},tick(){}},
    HazTech:{KEYS:[]}, document:{querySelector: q => q === '#mine' ? {} : null}
  });
  ctx.window = ctx;
  runInContext(load('world_core.js'), ctx);
  ctx.Join.World = class {}; // No simulation needed to identify or reload a save.
  runInContext(load('live.js'), ctx);
  await ctx.Live.load({});
  return {live:ctx.Live, key};
}
const ice = {set:{},clim:[{a:1300,b:1850,t:-20}],war:[]};
const rain = {set:{},clim:[{a:1300,b:1850,p:150}],war:[]};
const war = {set:{},clim:[],war:[{y:1500,to:1,c:[127]}]};
const receipt = i => ({id:'mock-'+i,k:'life',c:127,y0:1500,y1:1501,who:'甲',sx:'f',rev:1,end:1,tx:'測試'});
const first = await open(ice);
const send = (client,i) => client.live.hear({op:'receipt',x:receipt(i)});
send(first,0);
const second = await open(rain);
const third = await open(war);
const original = await open(null);
assert.equal(original.live.book.r.length,0);
const keys=[first,second,third].map(c=>c.key);
const result = {keys, unique:new Set(keys).size, cross_history_receipts:[second,third].map(c=>c.live.book.r.length)};
for (let i=1;i<=240;i++) send(first,i);
const reopened = await open(ice);
result.in_memory=first.live.book.r.length;
result.after_reopen=reopened.live.book.r.length;
result.earliest_record_accepted_again=reopened.live.book.add(receipt(0))===1;
console.log(JSON.stringify(result,null,2));
// Exit 1 signals a failed integration gate. Preserve this result until fixed.
if(result.unique!==3 || result.cross_history_receipts.some(Boolean) ||
   result.in_memory!==result.after_reopen || result.earliest_record_accepted_again)process.exitCode=1;
